"""serpenthead.py - the bronze serpent on the Alchemist's left shoulder, carved solid (a distance field: skull, snout, open jaws, fangs, brows, the crested collar behind it, the cap under it) and
painted from his picture's front, side and back by the way each part faces. `python3 tools/serpenthead.py` carves it into build/alcharmour/serpent.npz and shows it."""
import numpy as np, cv2, sys
import bonekit as K
from bonekit import smin, smax, ell, cone, path, noise, grad
Y0 = -5.
def loc(P): return np.stack([-P[..., 0], P[..., 1] - Y0, P[..., 2]], -1)          # (out from the shoulder, forward, up)
FANGS = [((19.8, 1.6, 107.0), (20.75, 1.7, 105.3), (20.1, 1.55, 102.7), .40), ((20.9, .5, 106.8), (21.2, .5, 105.8), (21.0, .5, 104.9), .16), ((18.7, 2.0, 106.7), (18.95, 2.1, 105.6), (18.75, 2.05, 104.5), .20), ((17.4, 2.35, 106.5), (17.6, 2.4, 105.6), (17.45, 2.4, 104.7), .18),
         ((19.4, .85, 101.0), (19.95, .85, 102.4), (19.6, .8, 103.9), .28), ((18.4, 1.75, 101.7), (18.65, 1.8, 102.8), (18.55, 1.8, 103.7), .18), ((17.2, 2.1, 102.2), (17.35, 2.15, 103.2), (17.3, 2.1, 103.9), .17)]      # (Dec 23: "make its fangs sharper because they look really thick right now")
def solid(P):
    p = loc(P); u, v, z = p[..., 0], p[..., 1], p[..., 2]; Q = np.stack([u, np.abs(v), z], -1); q = np.stack([u, v * .92, 108 + (z - 108) * 1.12], -1)
    d = ell(Q, (13.6, 0, 107.4), (4.4, 4.7, 4.3)); d = smin(d, path(q, [(14, 0, 109.), (17.4, 0, 108.9), (20.4, 0, 108.1), (21., 0, 107.6)], [3.5, 2.75, 1.95, 1.3]), 1.0)
    jaw = path(np.stack([u, v * .95, z], -1), [(13., 0, 103.6), (16.4, 0, 101.7), (18.8, 0, 100.7), (20.4, 0, 100.9)], [3.2, 2.35, 1.6, 1.05]); d = smin(d, jaw, 1.1)
    d = smin(d, path(Q, [(12.6, 3.2, 111.0), (14.8, 3.0, 111.1), (17., 2.35, 110.4), (18.8, 1.5, 109.6)], [.45, .75, .72, .35]), .5)                          # brows
    d = smin(d, path(Q, [(14.4, 4.4, 106.6), (17., 3.05, 106.7), (19.4, 2.05, 106.9), (21.2, .9, 106.8), (21.5, 0, 106.9)], [.5, .5, .45, .4, .4]), .4)        # the upper lip
    d = smin(d, path(Q, [(14.6, 4.1, 103.9), (16.8, 2.8, 102.3), (19., 1.9, 101.4), (20.8, .8, 101.5), (21., 0, 101.5)], [.45, .45, .4, .36, .36]), .4)      # the lower
    d = smin(d, ell(Q, (20.7, .95, 108.7), (.95, .75, .65)), .4)
    d = smax(d, -np.minimum(ell(Q, (19.2, 0, 104.2), (4.9, 2.25, 2.0)), ell(Q, (16.2, 0, 104.4), (2.6, 2.7, 1.35))), .35)
    d = smax(d, -ell(Q, (16.4, 3.0, 109.15), (1.05, .8, .72)), .2); d = smin(d, ell(Q, (16.35, 2.45, 109.1), (.72, .62, .6)), .06)
    d = smin(d, path(np.stack([u, v * .55, z], -1), [(15., 0, 103.0), (17.8, 0, 102.6), (19.4, 0, 103.1)], [.6, .5, .15]), .25)                                # tongue
    for a, b, c, r in FANGS: d = smin(d, path(Q, [a, b, c], [r, r * .55, .008]), .07)
    # the collar: a great scalloped leaf behind the head, coming up to a point
    bow = .030 * (z - 107) ** 2 + .035 * v ** 2; c_ = u - (9.7 + bow * .55); r_ = np.hypot(v / 7.3, (z - 106.6) / 6.9); rim = .16 * np.cos(np.arctan2(v, z - 106.6) * 7); col = smax(np.abs(c_) - (.42 + .30 * np.exp(-((r_ - .95) / .06) ** 2)), (r_ - 1 - .06 * rim) * 6.6, .3); d = smin(d, col, .9)
    sp = path(np.stack([(u - (10.2 + .10 * (z - 110))) * 2.2, v, z], -1) , [(0, 0, 110.4), (0, 0, 112.6), (0, -.2, 115.6)], [2.7, 1.5, .03]) * .55; d = smin(d, sp, .7)
    # the cap over the shoulder itself, its hem scalloped like leaves
    hem = 100.4 + 1.1 * np.abs(np.sin(np.arctan2(v, u - 13) * 3.2)); cap = np.abs(ell(Q, (12.4, -1.4, 102.6), (6.1, 7.2, 6.2))) - .42; cap = smax(cap, hem - z, .3); cap = smax(cap, v - 2.6 + .5 * np.abs(z - 104), .4); cap = smax(cap, 9.2 - u, .3); d = smin(d, cap, .5)
    # scales and veins, raised
    f = np.clip((z - 100) / 3, 0, 1) * np.clip((19 - u) / 3, 0, 1); a_ = np.arctan2(np.abs(v), z - 104.4) * 6.4; b_ = (u - 9) * .92; return d - .11 * f * (np.abs(np.sin(np.pi * (a_ + b_) * .5)) ** .5 * np.abs(np.sin(np.pi * (a_ - b_) * .5)) ** .5 - .4)
def carve(res=1024, step=.15):
    from skimage.measure import marching_cubes; import xatlas, trimesh, alcharmour as A, doomarmour as D
    lo, hi = np.array([-23.4, Y0 - 8.4, 97.6]), np.array([-7.6, Y0 + 8.4, 116.4]); n = np.ceil((hi - lo) / step).astype(int); ax = [lo[c] + step * np.arange(n[c]) for c in range(3)]; d = np.stack([solid(np.stack(np.meshgrid([x], ax[1], ax[2], indexing='ij'), -1))[0] for x in ax[0]]); V, F, _, _ = marching_cubes(d.astype(np.float32), 0); V = V * step + lo
    for _ in range(3): g = grad(solid, V); V = V - g / (np.linalg.norm(g, axis=1, keepdims=True) + 1e-9) * np.clip(solid(V), -.1, .1)[:, None]
    T = trimesh.Trimesh(V, F, process=True); T = max(T.split(only_watertight=False), key=lambda c: len(c.faces)); V, F = np.array(T.vertices), np.array(T.faces); import fast_simplification as fs; V, F = fs.simplify(V.astype(np.float32), F.astype(np.int32), target_count=30000); V = V.astype(float)
    if (np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]) * grad(solid, V)[F[:, 0]]).sum() < 0: F = F[:, ::-1]
    at = xatlas.Atlas(); at.add_mesh(V.astype(np.float32), F.astype(np.uint32)); co, po = xatlas.ChartOptions(), xatlas.PackOptions(); co.max_iterations = 3; po.resolution = res; po.padding = 5; po.bilinear = True; at.generate(co, po); vm, F2, UV = at[0]; V2 = V[vm]; F2 = F2.astype(int); g = grad(solid, V2); N = g / (np.linalg.norm(g, axis=1, keepdims=True) + 1e-9)
    px = UV * res; Pm, Tm, Bm, Nm = [np.zeros((res, res, 3)) for _ in range(4)]; cov = np.zeros((res, res), bool)
    for f in F2:
        p = px[f]; x0, y0 = np.maximum(np.floor(p.min(0)).astype(int) - 1, 0); x1, y1 = np.minimum(np.ceil(p.max(0)).astype(int) + 2, res); M = np.array([p[1] - p[0], p[2] - p[0]]).T; dt = np.linalg.det(M)
        if abs(dt) < 1e-9 or x1 <= x0 or y1 <= y0: continue
        X, Y = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5); b1, b2 = np.linalg.inv(M) @ np.stack([X.ravel() - p[0, 0], Y.ravel() - p[0, 1]]); eps = .6 / max(np.sqrt(abs(dt)), 1); ins = (b1 > -eps) & (b2 > -eps) & (b1 + b2 < 1 + eps)
        if not ins.any(): continue
        yy, xx = Y.ravel()[ins].astype(int), X.ravel()[ins].astype(int); w = np.c_[1 - b1 - b2, b1, b2][ins]; Pm[yy, xx] = w @ V2[f]; Nm[yy, xx] = w @ N[f]; E = np.array([V2[f[1]] - V2[f[0]], V2[f[2]] - V2[f[0]]]).T @ np.linalg.inv(M); Tm[yy, xx] = E[:, 0]; Bm[yy, xx] = E[:, 1]; cov[yy, xx] = True
    P, N0 = Pm[cov], Nm[cov]; N0 /= np.linalg.norm(N0, axis=1, keepdims=True) + 1e-9; P = P - N0 * np.clip(solid(P), -.12, .12)[:, None]; g = grad(solid, P, .03); Nh = g / (np.linalg.norm(g, axis=1, keepdims=True) + 1e-9); ao = np.mean([np.clip(solid(P + N0 * a) / a, 0, 1) for a in (.35, .8, 1.6, 3.)], 0)
    # --- the paint: his picture's front, side and back, each where the bronze faces it; what none of them sees is the same metal, made
    u, v, z = loc(P).T; un = -N0[:, 0]; fr = np.clip(N0[:, 1], 0, 1) ** 2.2 * (u < 21.6) * (z > 99.6) * np.clip((u - 10.4) / .8, 0, 1); bk = np.clip(-N0[:, 1], 0, 1) ** 2.2 * (z > 100.4) * (u < 21.4); sd = np.clip(un, 0, 1) ** 2.2 * (np.abs(v) < 6.8) * (z > 100.2) * (z < 111.6)
    r1 = lambda q: np.pad(q, (0, -len(q) % 1024), mode='edge').astype(np.float32).reshape(-1, 1024); tap = lambda n, h, zz, w='img': (lambda t: t.reshape(-1, *t.shape[2:])[:len(h)])(np.asarray(D.tap(n, r1(h), r1(zz), w))); q3 = lambda n, h, zz: (tap(n, h, zz), tap(n, h, zz, 'run'), tap(n, h, zz, 'trm'))
    # (the side picture sees the head a little turned: its nose at -8, its cheeks -12.4 and .6)
    hs = -7. + v * np.interp(np.abs(v), [0, 3, 7], [1.05, .95, .93]); F_, S_, B_ = q3('front', u, z), q3('side', hs, z - .3), q3('back', -u * 1.0 - .2, z - .6); ero = {n: cv2.GaussianBlur(cv2.erode(D.bgmatte(n), np.ones((7, 7))), (0, 0), 1.2) for n in ('front', 'side', 'back')}; mt = lambda n, h, zz: np.clip(tapm(ero[n], n, h, zz) * 1.6 - .6, 0, 1); tapm = lambda M, n, h, zz: (lambda c: cv2.remap(M, r1(c[1] + h * c[0]), r1(c[2] - zz * c[0]), cv2.INTER_LINEAR).reshape(-1)[:len(h)])(A.CAL[n]); fr = fr * mt('front', u, z); sd = sd * mt('side', hs, z - .3); bk = bk * mt('back', -u * 1.0 - .2, z - .6) * (u > 10.6); W_ = np.stack([fr, sd * 1.15, bk]); s = W_.sum(0) + 1e-6
    m = noise(P, .5, 60) * .5 + noise(P, 1.3, 61) * .35 + noise(P, 4., 62) * .2; gm = np.clip(.62 + .35 * m, 0, 1)[:, None]; mk = (np.array([.185, .215, .150]) * gm + np.array([.105, .165, .215]) * (1 - gm)) * (1 + .2 * m)[:, None]
    seen = np.clip(s * 3.2, 0, 1)[:, None]; mix = lambda i: sum((W_[k][:, None] if i == 0 else W_[k]) * q[i] for k, q in enumerate((F_, S_, B_))) / (s[:, None] if i == 0 else s); c = mix(0) * seen + mk * (1 - seen)
    fang = np.min([path(np.stack([u, np.abs(v), z], -1), [a, b, e], [r, r * .55, .008]) for a, b, e, r in FANGS], 0); fk = np.clip(1 - fang / .12, 0, 1)[:, None]; c = c * (1 - fk) + np.array([.42, .62, .74]) * (.75 + .25 * noise(P, 2., 64))[:, None] * fk
    eye = np.clip(1.25 - np.sqrt(((u - 16.35) / .72) ** 2 + ((np.abs(v) - 2.6) / .7) ** 2 + ((z - 109.1) / .6) ** 2), 0, .35)[:, None] / .35; slit = np.exp(-((u - 16.45) / .10) ** 2)[:, None]; c = c * (1 - eye) + (np.array([.08, .46, .80]) * (1 - .9 * slit)) * eye
    hole = np.clip(.62 - ao, 0, .62)[:, None] / .62; c = c * (1 - .72 * hole ** 1.5) * (.75 + .25 * ao)[:, None]; run, trm = mix(1) * seen[:, 0], mix(2) * seen[:, 0]; run = np.maximum(run * (1 - fk[:, 0]), eye[:, 0] * (1 - .8 * slit[:, 0]))
    L = np.zeros((res, res), np.float32); D_, NM, R, E_ = np.zeros((res, res, 3), np.float32), np.tile(np.float32([0, 0, 1]), (res, res, 1)), np.zeros((res, res), np.float32), np.zeros((res, res), np.float32); D_[cov] = np.clip(c, 0, 1); R[cov] = np.clip(run, 0, 1); E_[cov] = np.clip(trm, 0, 1)
    T = Tm[cov]; B = Bm[cov]; T = T - N0 * (T * N0).sum(1, keepdims=True); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9; B = B - N0 * (B * N0).sum(1, keepdims=True) - T * (B * T).sum(1, keepdims=True); B /= np.linalg.norm(B, axis=1, keepdims=True) + 1e-9; nt = np.stack([(Nh * T).sum(1), (Nh * B).sum(1), np.clip((Nh * N0).sum(1), .15, 1)], 1); NM[cov] = nt
    from scipy.ndimage import distance_transform_edt; i = tuple(distance_transform_edt(~cov, return_distances=False, return_indices=True)); D_, NM, R, E_ = D_[i], NM[i], R[i], E_[i]; L = D.L_(D_); nb = D.nmap(L - .6 * cv2.GaussianBlur(L, (0, 0), 7), 1.3); NM = NM * [1, 1, 1] + nb * [1, 1, 0]; NM /= np.linalg.norm(NM, axis=2, keepdims=True)
    np.savez(D.W / 'serpent.npz', V=V2, F=F2, UV=UV, N=N, d=(D.grade(D_) * 255).astype(np.uint8), n=((NM * .5 + .5) * 255).astype(np.uint8), r=(R * 255).astype(np.uint8), e=(E_ * 255).astype(np.uint8)); print('serpent', len(V2), len(F2), 'sheet filled', cov.mean().round(2))
if __name__ == '__main__':
    import armview as AV, alcharmour, doomarmour as D; carve(); Z = np.load(D.W / 'serpent.npz'); s = AV.Shape(Z['V'], Z['F'], Z['UV'], Z['d'][..., ::-1].copy(), Z['n'].copy(), N=Z['N'], rough=.5)
    cv2.imwrite('/tmp/serpent.jpg', np.vstack([np.hstack([AV.view([s], y, (620, 640), at=(-15, Y0, 107), dist=75, fov=20, pitch=p, expo=1.5) for y, p in r]) for r in (((0, 0), (-45, 5), (-90, 0)), ((180, 0), (-20, 35), (-120, 15)))]))
