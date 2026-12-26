"""(Noah, Dec 25, 2 A C) two pieces of the wonders' quests carved as solids, held up from every side: the bone urn the Soul Harvest's souls are carried to, and the brazier each of
the six shouts lights. Distance fields -> marching cubes -> unwrapped, painted texel by texel (tools/bonekit.py's own bone).

    python3 tools/boneurn.py urn | brazier [sheet size]      build/urn/<name>.npz (V F UV N, d n g) and <name>.jpg"""
import sys, pathlib, numpy as np, cv2, math
import bonekit as B
from bonekit import noise, smin, smax, ell, cone, path, grad
W = pathlib.Path(__file__).resolve().parent.parent / 'build/urn'
def fold(P, n, off=0.):
    a = np.arctan2(P[..., 1], P[..., 0]) - off; w = 2 * np.pi / n; k = np.round(a / w); b = a - k * w; k = k % n; r = np.hypot(P[..., 0], P[..., 1]); return np.stack([r * np.cos(b), r * np.sin(b), P[..., 2]], -1), k
def fine_(pts, rs, m=15): q = np.linspace(0, 1, m); return list(B.spline(pts, m)), list(np.interp(q, np.linspace(0, 1, len(rs)), rs))
def prof(z, Z, R): from scipy.interpolate import PchipInterpolator as PC; return PC(Z, R)(np.clip(z, Z[0], Z[-1]))
# ---------------------------------------------------------------- the urn: a dark clay belly caged in ribs, three skulls at its shoulder, vertebrae round its lip, standing on three bone claws
UZ, UR = [6, 10, 20, 32, 42, 49, 54, 58], [7.5, 9.5, 15.5, 18.2, 16.2, 11.2, 10.6, 13.0]
def clay(P):
    z = P[..., 2]; r = np.hypot(P[..., 0], P[..., 1]); R = prof(z, UZ, UR); d = (r - R) * .86; d = smax(d, 6 - z, 1.2); d = smax(d, z - 58, .8); inn = (r - (R - 2.0)) * .86; return smax(d, -smax(inn, 9 - z, 2.), .5)
RIB = [(np.array([prof(z, UZ, UR) + o, 0, z]), w) for z, o, w in zip(np.linspace(7, 49.5, 15), *[np.interp(np.linspace(7, 49.5, 15), [7, 9, 13, 21, 30, 39, 45, 49.5], q) for q in ([.9, 1.4, 1.4, 1.6, 1.6, 1.3, .9, .2], [1.75, 1.5, 1.15, 1.25, 1.3, 1.15, .95, .55])])]
def sk(P):   # a man's skull looking out along +x, about 9 high
    x, y, z = P[..., 0], P[..., 1], P[..., 2]; Q = np.stack([x, np.abs(y), z], -1); d = ell(Q, (-1.2, 0, 1.6), (4.3, 3.5, 3.6)); d = smin(d, ell(Q, (1.6, 0, -1.6), (2.0, 2.0, 2.6)), 1.1); d = smin(d, path(Q, [(3.1, .2, 1.05), (2.8, 1.7, 1.45), (1.2, 3.0, .9)], [.55, .6, .5]), .5)
    d = smin(d, path(Q, [(2.7, 1.8, -1.15), (1.6, 2.95, -1.0), (-.6, 3.3, -.5)], [.55, .5, .4]), .45); d = smax(d, -ell(Q, (3.1, 1.45, .1), (1.7, 1.12, 1.05)), .25); nz = np.stack([x - 3.3, np.abs(y) - .28 * (z + 2.1), z + 1.5], -1); d = smax(d, -ell(Q, (3.6, .30, -1.45), (1.5, .52, .85)), .15)
    f = np.round(np.clip(np.abs(y), 0, 1.9) / .55) * .55; t = np.linalg.norm(np.stack([(x - 3.15 + .28 * f ** 2 * .5) * .9, np.abs(y) - f, np.clip(z + 3.9, -9, 0) + np.clip(z + 3.2, 0, 9)], -1), axis=-1) - .30; d = smin(d, t, .10); return smax(d, -(np.abs(z + 2.75) - .05 + .0 * y) * 1. - 99, .1)
def urnparts(P):
    c = clay(P); A, k = fold(P, 14, .0); rb = path(A + np.stack([0 * A[..., 0], .55 * np.sin(P[..., 2] * .16 + k * 1.7), 0 * A[..., 0]], -1), [p for p, _ in RIB], [w for _, w in RIB]) * .92
    S, _ = fold(P, 3, -np.pi / 2); a = -.22; X, Z = S[..., 0] - 17.4, S[..., 2] - 44.5; s = sk(np.stack([X * math.cos(a) - Z * math.sin(a), S[..., 1], X * math.sin(a) + Z * math.cos(a)], -1) / 1.28) * 1.28
    L, _ = fold(P, 16, .1); v = path(L, *fine_([(11.6, 0, 54.6), (13.8, 0, 56.6), (16.4, 0, 60.0), (16.6, 0, 64.2)], [1.05, 1.25, .85, .05], 9))
    F, _ = fold(P, 3, np.pi / 6); f = path(F, *fine_([(8, 0, 10), (13, 0, 8.6), (17.5, 0, 4.4), (19.2, 0, 1.2)], [2.2, 1.5, 1.35, 1.3], 9))
    for s_ in (-1, 0, 1): f = smin(f, path(F, [(18.0, s_ * .8, 2.2), (21.4, s_ * 2.7, 2.6), (23.6, s_ * 3.6, .3)], [1.1, .85, .10]), .5)
    f = smin(f, ell(F, (13.0, 0, 8.6), (2.6, 2.3, 2.2)), .6); return c, np.minimum.reduce([rb, s, v, f]), s
def urn(P): c, b, _ = urnparts(P); return smin(c, b, .35) + .10 * noise(P, .5, 33)
def urnfine(P):
    c, b, _ = urnparts(P); isb = np.clip((c - b) * 1.5 + .5, 0, 1); wp = P + .4 * np.stack([noise(P, 1.6, 38), noise(P, 1.6, 39), noise(P, 1.6, 40)], -1); n1 = noise(wp, .34, 41) + .25 * noise(P, 1.9, 42); cr = np.exp(-(n1 / .020) ** 2) * np.clip(noise(P, .6, 45) * 1.7 - .1, 0, 1); gr = noise(P * [1, 1, .3], 4.2, 47) * .5 + noise(P * [1, 1, .35], 9., 48) * .5; po = np.clip(noise(P, 4.4, 49) - 1., 0, 1)
    z = P[..., 2]; band = np.exp(-(((z - 33) % 100) / .5) ** 2) * 0; return smin(c + .10 * cr + .05 * noise(P, 3.3, 50) + band, b + .12 * cr + .022 * gr + .10 * po, .35) + .10 * noise(P, .5, 33), cr, gr, isb
def urnpaint(P, N, ao, X):
    cr, gr, isb = X; m = noise(P, .28, 60) * .5 + noise(P, .8, 61) * .35 + noise(P, 2.2, 66) * .2; c = np.array([.70, .635, .515])[None] * (1 + .12 * gr + .15 * m)[:, None]; st = np.clip(1.35 - ao * 1.35 + .5 * m, 0, 1)[:, None]; c = c * (1 - st) + np.array([.215, .145, .09]) * st; c *= (1 - .8 * cr)[:, None]
    k = np.array([.115, .098, .088])[None] * (1 + .5 * noise(P, .5, 62) + .3 * noise(P, 2.4, 63))[:, None] + np.array([.10, .06, .035]) * np.clip(noise(P, .35, 64) - .2, 0, 1)[:, None]; k *= (1 - .6 * cr)[:, None]; c = c * isb[:, None] + k * (1 - isb)[:, None]; c *= (.32 + .68 * np.clip(ao * 1.25, 0, 1))[:, None]
    # (its light: the clay's cracks and the gaps between the ribs, the skulls' sockets, the well inside)
    r = np.hypot(P[:, 0], P[:, 1]); R = prof(P[:, 2], UZ, UR); inside = np.clip((R - 1.0 - r) / .6, 0, 1); veins = np.exp(-((noise(P, .16, 70) + .35 * noise(P, .45, 71)) / .075) ** 2) * .9 + .16; g = (1 - isb) * np.clip(1.25 - ao * .9, .25, 1) * veins * (1 - inside) + inside * .8
    S, _ = fold(P, 3, -np.pi / 2); q = np.stack([S[:, 0] - 17.4, np.abs(S[:, 1]), S[:, 2] - 44.5], 1); so = np.clip(1.15 - np.hypot((q[:, 1] - 1.85) / 1.35, (q[:, 2] + .9) / 1.35), 0, 1) * np.clip((4.6 - q[:, 0]) / .6, 0, 1) * (q[:, 0] > -1); return np.clip(c, 0, 1), np.clip(np.maximum(g, so * 1.3), 0, 1)
# ---------------------------------------------------------------- the brazier: a bowl of black iron held up by six dragon's horns, on a drum of the altar's stone
def brzparts(P):
    x, y, z = P[..., 0], P[..., 1], P[..., 2]; r = np.hypot(x, y); A, _ = fold(P, 6, 0.)
    R = np.sqrt(np.clip(24. ** 2 - np.clip(56 - z, 0, 23.9) ** 2, 0, None)); q = np.stack([x, y, z - 56], -1); sp = np.linalg.norm(q, axis=-1); bowl = np.abs(sp - 23.0) - 1.1; bowl = smax(bowl, z - 56, .6); rim = np.hypot(r - 23.6, z - 56) - 2.0; band = np.hypot(r - 21.4, (z - 46.5) * .8) - 1.3; iron = smin(smin(bowl, rim, .7), band, .5)
    st, _ = fold(P, 12, .26); iron = smin(iron, ell(st, (25.3, 0, 56), (1.1, 1.3, 1.3)), .3)
    horn = path(A, *fine_([(10.5, 0, 18), (17.5, 0, 26), (24.0, 0, 38), (28.0, 0, 52), (29.0, 0, 64), (26.4, 0, 75), (21.6, 0, 82)], [3.0, 3.0, 2.8, 2.4, 1.9, 1.15, .08], 22)); L = np.clip((z - 18) / 64, 0, 1); f = (z * .42) % 1; horn = horn - np.where(f < .78, (f / .78) ** 4, .5 + .5 * np.cos((f - .78) / .22 * np.pi)) * .16 * np.clip(1 - L * .8, 0, 1)
    D, _ = fold(P, 6, np.pi / 6); ap = D[..., 0]; drum = smax(np.maximum(ap - 14.5 - 5.5 * np.clip((9 - z) / 9, 0, 1) ** 2, np.abs(z - 10) - 10), ell(P, (0, 0, 8), (60, 60, 60)), .1); cap = smax(ap - 17.0, np.abs(z - 21) - 1.8, .5); drum = smin(drum, cap, .6); drum = smax(drum, -(np.hypot(ap - 16.4, z - 13.5) - 1.0), .3)
    stem = smax(r - 7.5, np.abs(z - 28) - 7, .8); return np.minimum(iron, stem), horn, drum
def brz(P): a, b, c = brzparts(P); return smin(smin(a, b, .5), c, .4) + .09 * noise(P, .45, 33)
def brzfine(P):
    a, b, c = brzparts(P); cr = np.exp(-((noise(P, .22, 41) + .3 * noise(P, 1.1, 42)) / .022) ** 2) * np.clip(noise(P, .4, 45) * 1.7, 0, 1); ham = np.clip(noise(P, .75, 46), -1, 1) * .10; gr = noise(P, 5., 47); w = np.stack([a, b, c], -1).argmin(-1)
    return smin(smin(a + ham + .03 * gr, b + .10 * cr + .05 * noise(P * [2.4, 2.4, .5], 2.2, 48), .5), c + .20 * cr + .05 * gr + .06 * noise(P, 1.6, 49), .4) + .09 * noise(P, .45, 33), cr, gr, w
def brzpaint(P, N, ao, X):
    cr, gr, w = X; m = noise(P, .3, 60) * .5 + noise(P, 1., 61) * .4; ir = np.array([.105, .098, .095])[None] * (1 + .35 * m + .12 * gr)[:, None] + np.array([.15, .070, .030]) * np.clip(noise(P, .5, 62) + .6 * noise(P, 1.7, 63) - .45, 0, 1)[:, None]; ir += np.array([.20, .19, .185]) * (np.clip(ao - .92, 0, .08) / .08)[:, None] * .35
    f = (P[:, 2] * .42) % 1; rg = np.exp(-((f - .78) / .13) ** 2); hn = np.array([.15, .118, .095])[None] * (1 + .5 * m)[:, None] + np.array([.30, .21, .13]) * (rg * .6 * np.clip(1 - P[:, 2] / 90, .2, 1))[:, None]; sn = np.array([.255, .25, .25])[None] * (1 + .35 * m + .15 * gr)[:, None] + np.array([.05, .075, .03]) * np.clip(noise(P, .25, 64) - .2, 0, 1)[:, None]
    c = np.choose(w[:, None], [ir, hn, sn]) * (1 - .6 * cr)[:, None] * (.30 + .70 * np.clip(ao * 1.25, 0, 1))[:, None]; r = np.hypot(P[:, 0], P[:, 1]); ins = np.clip((21.8 - r) / 2, 0, 1) * (P[:, 2] > 32.5) * (np.linalg.norm(P - [0, 0, 56], axis=1) < 23.2); c = c * (1 - .55 * ins)[:, None]; g = ins * np.clip(.35 + .8 * noise(P, .5, 70) + .6 * noise(P, 1.4, 71), 0, 1); return np.clip(c, 0, 1), np.clip(g, 0, 1)
KIND = dict(urn=(urn, urnfine, urnpaint, [-26, -26, -1.5], [26, 26, 66], .45, 36000), brazier=(brz, brzfine, brzpaint, [-33, -33, -1.5], [33, 33, 84], .55, 30000))
def unwrap(V, F, res):
    """Blender's own unwrap -> points split at the seams, triangles, uv"""
    import bpy; bpy.ops.wm.read_factory_settings(use_empty=True); me = bpy.data.meshes.new('m'); me.from_pydata(V.tolist(), [], F.tolist()); ob = bpy.data.objects.new('m', me); bpy.context.collection.objects.link(ob); bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=3. / res, area_weight=.3); bpy.ops.object.mode_set(mode='OBJECT')
    n = len(me.loops); uv = np.empty(n * 2, np.float32); me.uv_layers.active.data.foreach_get('uv', uv); vi = np.empty(n, np.int32); me.loops.foreach_get('vertex_index', vi); K, inv = np.unique(np.c_[vi, np.round(uv.reshape(-1, 2) * 65536)].astype(np.int64), axis=0, return_inverse=True); return V[K[:, 0]], inv.reshape(-1, 3).astype(int), K[:, 1:] / 65536.
def bake(name, res=2048):
    from skimage.measure import marching_cubes; import trimesh, fast_simplification as fs
    from scipy.ndimage import distance_transform_edt
    from concurrent.futures import ThreadPoolExecutor as TP
    solid, fine, paint, lo, hi, step, tris = KIND[name]; lo, hi = np.array(lo, float), np.array(hi, float); n = np.ceil((hi - lo) / step).astype(int); ax = [lo[c] + step * np.arange(n[c]) for c in range(3)]; solid(np.zeros((2, 3))); fine(np.zeros((2, 3)))
    sl = lambda f, A, k=16: (lambda o: tuple(np.concatenate(q) for q in zip(*o)) if isinstance(o[0], tuple) else np.concatenate(o))(list(TP(k).map(f, np.array_split(A, k * 3))))
    d = sl(lambda xs: solid(np.stack(np.meshgrid(xs, ax[1], ax[2], indexing='ij'), -1)), ax[0]); V, F, _, _ = marching_cubes(d.astype(np.float32), 0); V = V * step + lo; g_ = lambda f, e: (lambda A: sl(lambda q: grad(f, q, e), A)); gs = g_(solid, .05)
    for _ in range(3): g = gs(V); V = V - g / (np.linalg.norm(g, axis=1, keepdims=True) + 1e-9) * np.clip(sl(solid, V), -.2, .2)[:, None]
    T = trimesh.Trimesh(V, F, process=True); C = [c for c in T.split(only_watertight=False) if len(c.faces) > 400]; T = trimesh.util.concatenate(C); V, F = fs.simplify(np.array(T.vertices, np.float32), np.array(T.faces, np.int32), target_count=tris); V = V.astype(float); F = F.astype(int); g = gs(V); fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    if (fn * g[F[:, 0]]).sum() < 0: F = F[:, ::-1]
    V2, F2, UV = unwrap(V, F, res); g = gs(V2); N = g / np.linalg.norm(g, axis=1, keepdims=True)
    px = UV * res; ID = np.full((res, res), -1); 
    Pm, Tm, Bm, Nm = [np.zeros((res, res, 3), np.float32) for _ in range(4)]; cov = np.zeros((res, res), bool)
    for f in F2:
        p = px[f]; x0, y0 = np.floor(p.min(0)).astype(int) - 1; x1, y1 = np.ceil(p.max(0)).astype(int) + 2; x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, res), min(y1, res); M = np.array([p[1] - p[0], p[2] - p[0]]).T; dt = M[0, 0] * M[1, 1] - M[0, 1] * M[1, 0]
        if abs(dt) < 1e-9 or x1 <= x0 or y1 <= y0: continue
        Mi = np.array([[M[1, 1], -M[0, 1]], [-M[1, 0], M[0, 0]]]) / dt; X, Y = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5); X, Y = X.ravel(), Y.ravel(); b1 = Mi[0, 0] * (X - p[0, 0]) + Mi[0, 1] * (Y - p[0, 1]); b2 = Mi[1, 0] * (X - p[0, 0]) + Mi[1, 1] * (Y - p[0, 1]); eps = .6 / max(math.sqrt(abs(dt)), 1); i = (b1 > -eps) & (b2 > -eps) & (b1 + b2 < 1 + eps)
        if not i.any(): continue
        yy, xx = Y[i].astype(int), X[i].astype(int); w = np.c_[1 - b1 - b2, b1, b2][i]; Pm[yy, xx] = w @ V2[f]; Nm[yy, xx] = w @ N[f]; E = np.array([V2[f[1]] - V2[f[0]], V2[f[2]] - V2[f[0]]]).T @ Mi; Tm[yy, xx] = E[:, 0]; Bm[yy, xx] = E[:, 1]; cov[yy, xx] = True
    P, N0 = Pm[cov].astype(float), Nm[cov].astype(float); N0 /= np.linalg.norm(N0, axis=1, keepdims=True); P = P - N0 * np.clip(sl(solid, P), -.2, .2)[:, None]; g = g_(lambda q: fine(q)[0], .035)(P); Nh = g / (np.linalg.norm(g, axis=1, keepdims=True) + 1e-9); _, *X = sl(fine, P); ao = np.mean([np.clip(sl(solid, P + N0 * a) / a, 0, 1) for a in (.6, 1.4, 3., 6.)], 0)
    T = Tm[cov]; B_ = Bm[cov]; T = T - N0 * (T * N0).sum(1, keepdims=True); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9; B_ = B_ - N0 * (B_ * N0).sum(1, keepdims=True) - T * (B_ * T).sum(1, keepdims=True); B_ /= np.linalg.norm(B_, axis=1, keepdims=True) + 1e-9
    nt = np.stack([(Nh * T).sum(1), (Nh * B_).sum(1), np.clip((Nh * N0).sum(1), .15, 1)], 1); nt /= np.linalg.norm(nt, axis=1, keepdims=True); col, gl = paint(P, N0, ao, X); D, NM, L = np.zeros((res, res, 3), np.float32), np.tile(np.float32([0, 0, 1]), (res, res, 1)), np.zeros((res, res), np.float32); D[cov] = col; NM[cov] = nt; L[cov] = gl
    i = distance_transform_edt(~cov, return_distances=False, return_indices=True); D, NM, L = D[tuple(i)], NM[tuple(i)], L[tuple(i)]; W.mkdir(parents=True, exist_ok=True); np.savez(W / f'{name}.npz', V=V2, F=F2, UV=UV, N=N); G = lambda a: cv2.GaussianBlur((np.clip(a, 0, 1) * 255).astype(np.uint8), (0, 0), .6)
    cv2.imwrite(str(W / f'{name}_d.png'), G(D)[..., ::-1]); cv2.imwrite(str(W / f'{name}_n.png'), ((NM * .5 + .5) * 255).astype(np.uint8)[..., ::-1]); cv2.imwrite(str(W / f'{name}_g.png'), np.dstack([G(L)] * 3)); print(name, len(V2), 'points', len(F2), 'triangles, sheet filled', cov.mean().round(2))
def show(name):
    import armview as A; K = np.load(W / f'{name}.npz'); d, nn, g = [cv2.imread(str(W / f'{name}_{k}.png'))[..., ::-1].copy() for k in 'dng']; s = A.Shape(K['V'], K['F'], K['UV'], d, nn, N=K['N'], rough=.35); z = K['V'][:, 2].max() / 2
    cv2.imwrite(str(W / f'{name}.jpg'), np.hstack([A.view([s], y, (620, 820), at=(0, 0, z), dist=z * 7.4, fov=22, pitch=p, expo=1.5) for y, p in ((0, 6), (55, 18), (180, 45))]))
if __name__ == '__main__': bake(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 2048); show(sys.argv[1])
