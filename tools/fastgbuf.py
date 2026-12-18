"""(Dec 18) tools/altarpreview.py gbuffer, the same per-pixel result, with the triangle loop in C (tools/c/raster.c -> raster.so, built on
first use): a turning weapon of 50k triangles was ~20 s a frame in the python loop. Use: import fastgbuf; fastgbuf.install()"""
import ctypes, pathlib, subprocess
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent / 'c'
_lib = None
_cache = {}


def lib():
    global _lib
    if _lib is None:
        so = HERE / 'raster.so'
        if not so.exists():
            subprocess.run(['gcc', '-O3', '-march=native', '-ffast-math', '-shared', '-fPIC', str(HERE / 'raster.c'), '-o', str(so)], check=True)
        _lib = ctypes.CDLL(str(so))
        P = ctypes.POINTER
        _lib.raster.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_int, P(ctypes.c_float), P(ctypes.c_float), P(ctypes.c_int), P(ctypes.c_float)]
    return _lib


def prep(V, T, tris, texs):
    """per triangle (fixed for the mesh): its vertex and uv indices, material, face normal and tangent frame"""
    key = (id(V), id(tris))
    if key in _cache: return _cache[key]
    mats = sorted({m for m, *_ in tris})
    mid = {m: i for i, m in enumerate(mats)}
    VI = np.array([[a[0], b[0], c[0]] for _, a, b, c in tris], np.int64)
    TI = np.array([[a[1], b[1], c[1]] for _, a, b, c in tris], np.int64)
    MI = np.array([mid[m] for m, *_ in tris], np.int32)
    P0, P1, P2 = V[VI[:, 0]], V[VI[:, 1]], V[VI[:, 2]]
    U0, U1, U2 = T[TI[:, 0]], T[TI[:, 1]], T[TI[:, 2]]
    N = np.cross(P1 - P0, P2 - P0); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
    e1, e2 = P1 - P0, P2 - P0
    du1, du2 = U1[:, 0] - U0[:, 0], U2[:, 0] - U0[:, 0]
    dr1, dr2 = -(U1[:, 1] - U0[:, 1]), -(U2[:, 1] - U0[:, 1])
    r = du1 * dr2 - du2 * dr1
    ok = np.abs(r) > 1e-12; rr = np.where(ok, r, 1.0)
    Tg = (e1 * dr2[:, None] - e2 * dr1[:, None]) / rr[:, None]; Bg = (e2 * du1[:, None] - e1 * du2[:, None]) / rr[:, None]
    zt = np.cross(N, [0, 0, 1.0]); Tg = np.where(ok[:, None], Tg, zt); Bg = np.where(ok[:, None], Bg, np.array([0, 0, -1.0]))
    Tg = Tg - N * (N * Tg).sum(1, keepdims=True); Tg /= np.linalg.norm(Tg, axis=1, keepdims=True) + 1e-9
    Bg = Bg - N * (N * Bg).sum(1, keepdims=True) - Tg * (Tg * Bg).sum(1, keepdims=True); Bg /= np.linalg.norm(Bg, axis=1, keepdims=True) + 1e-9
    out = dict(VI=VI, TI=TI, MI=MI, mats=mats, N=N.astype(np.float32), Tg=Tg.astype(np.float32), Bg=Bg.astype(np.float32))
    _cache[key] = out
    return out


def gbuffer(cam, meshes, texs):
    W, H = cam.W, cam.H
    Z = np.full((H, W), np.inf, np.float32)
    alb = np.zeros((H, W, 3), np.float32); nrm = np.zeros((H, W, 3), np.float32); spec = np.zeros((H, W), np.float32)
    glow = np.zeros((H, W, 3), np.float32); mat = np.full((H, W), -1, np.int16)
    for mi, (V, T, tris, kind) in enumerate(meshes):
        if not len(tris): continue
        pr = prep(V, T, tris, texs)
        S = cam.proj(V).astype(np.float32)
        St = np.ascontiguousarray(S[pr['VI']].reshape(-1), np.float32)
        Zm = np.full(H * W, np.inf, np.float32); tid = np.full(H * W, -1, np.int32); bw = np.zeros(H * W * 3, np.float32)
        lib().raster(W, H, len(pr['VI']), St.ctypes.data_as(ctypes.POINTER(ctypes.c_float)), Zm.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
                     tid.ctypes.data_as(ctypes.POINTER(ctypes.c_int)), bw.ctypes.data_as(ctypes.POINTER(ctypes.c_float)))
        Zm = Zm.reshape(H, W); tid = tid.reshape(H, W); bw = bw.reshape(H, W, 3)
        cov = (tid >= 0) & (Zm < Z)
        if not cov.any(): continue
        ys, xs = np.nonzero(cov); t = tid[ys, xs]; w = bw[ys, xs]
        UVt = T[pr['TI'][t]]                     # (k, 3, 2)
        u = (w * UVt[:, :, 0]).sum(1); v = (w * UVt[:, :, 1]).sum(1)
        m = pr['MI'][t]
        for j, mtl in enumerate(pr['mats']):
            s = m == j
            if not s.any(): continue
            d, n_, g_ = texs[mtl]
            hh, ww = d.shape[:2]
            tx = np.clip(((u[s] % 1) * ww).astype(int), 0, ww - 1); ty = np.clip(((1 - v[s] % 1) * hh).astype(int), 0, hh - 1)
            yy, xx = ys[s], xs[s]
            alb[yy, xx] = d[ty, tx, :3] / 255.0
            nm = n_[np.clip(ty * n_.shape[0] // hh, 0, n_.shape[0] - 1), np.clip(tx * n_.shape[1] // ww, 0, n_.shape[1] - 1)] / 255.0
            tn = nm[:, :3] * 2 - 1
            ts = t[s]
            wn = tn[:, 0:1] * pr['Tg'][ts] + tn[:, 1:2] * pr['Bg'][ts] + tn[:, 2:3] * pr['N'][ts]
            wn /= np.linalg.norm(wn, axis=-1, keepdims=True) + 1e-9
            nrm[yy, xx] = wn
            spec[yy, xx] = nm[:, 3] if nm.shape[1] > 3 else 0.2
            if g_ is not None:
                gy = np.clip(ty * g_.shape[0] // hh, 0, g_.shape[0] - 1); gx = np.clip(tx * g_.shape[1] // ww, 0, g_.shape[1] - 1)
                glow[yy, xx] = g_[gy, gx, :3] / 255.0
            else:
                glow[yy, xx] = 0
        Z[ys, xs] = Zm[ys, xs]; mat[ys, xs] = mi
    return Z, alb, nrm, spec, glow, mat


def install():
    import altarpreview as AP
    AP.gbuffer = gbuffer
