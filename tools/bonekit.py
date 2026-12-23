"""bonekit.py - the Necromancer Set's real bones (Noah, Dec 22: armour picture B, references/necromancer/armor_*.png): the horned skull on the right shoulder carved as a solid (a distance
field: cranium, brow, cheek arches, sockets, nose, fangs, three ringed horns), the ribs of the collar and the finger bones, all with their own painted bone - grain, cracks, stains, worn light
edges - so they hold up from every side. `python3 tools/bonekit.py` carves the skull into build/necroarmour/skull.npz and shows it."""
import numpy as np, cv2, pathlib
from scipy.ndimage import map_coordinates as MC
W = pathlib.Path(__file__).resolve().parent.parent / 'build/necroarmour'
_n = {}
def noise(P, f, sd):
    """smooth noise in space, about -1..1, f = how many to a unit"""
    if sd not in _n: _n[sd] = np.random.default_rng(sd).normal(0, 1, (32, 32, 32)).astype(np.float32)
    return MC(_n[sd], [(P[..., c] * f) % 32 for c in range(3)], order=1, mode='grid-wrap') * .9
def grain(P, sd): return noise(P, 1.3, sd) * .5 + noise(P, 3.1, sd + 1) * .3 + noise(P, 7.3, sd + 2) * .2
smin = lambda a, b, k: (lambda h: b * (1 - h) + a * h - k * h * (1 - h))(np.clip(.5 + .5 * (b - a) / k, 0, 1))
smax = lambda a, b, k: -smin(-a, -b, k)
def ell(P, c, r): q = (P - np.array(c)) / np.array(r); k = np.linalg.norm(q, axis=-1); return (k - 1) * k / (np.linalg.norm(q / np.array(r), axis=-1) + 1e-6)
def cone(P, a, b, ra, rb):
    a, b = np.array(a, float), np.array(b, float); d = b - a; t = np.clip(((P - a) @ d) / (d @ d), 0, 1); return np.linalg.norm(P - a - t[..., None] * d, axis=-1) - (ra + (rb - ra) * t)
def path(P, pts, rs): return np.minimum.reduce([cone(P, a, b, r, q) for a, b, r, q in zip(pts[:-1], pts[1:], rs[:-1], rs[1:])])
# ---------------------------------------------------------------- the skull, in its own frame: x along the snout, y across, z up
TEETH = [(4.6, 2.55, 1.5, .36), (5.7, 2.45, 2.4, .46), (6.8, 2.25, 1.5, .36), (7.8, 2.1, 3.3, .56), (9.0, 1.85, 2.3, .42), (9.9, 1.4, 3.6, .56), (10.5, .55, 2.4, .4)]
def skull(P):
    x, y, z = P[..., 0], P[..., 1], P[..., 2]; Q = np.stack([x, np.abs(y), z], -1); ay = Q[..., 1]
    d = ell(Q, (-.6, 0, .2), (4.6, 4.1, 3.5))
    t = np.clip((x - 1) / 9.6, 0, 1); w, h, zc = 3.1 - 1.95 * t ** .75, 2.6 - 1.55 * t, -.1 - 1.55 * t ** 1.2                   # (the snout: a rounded box that narrows and dips)
    rd = np.minimum(.95, h * .85); q = np.stack([np.abs(ay) + .22 * (z - zc) - (w - rd), np.abs(z - zc) - (h - rd)], -1); bx = np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - rd; sn = smax(bx, np.abs(x - 5.5) - 5.3, .9); d = smin(d, sn, 1.3)
    d = smin(d, path(Q, [(-.2, 3.5, 1.7), (1.4, 3.75, 2.15), (3.2, 3.35, 2.0), (5.0, 2.1, 1.3)], [.62, .72, .7, .4]), .4)                                 # brow
    d = smin(d, path(Q, [(5.6, 2.5, -1.5), (3.2, 3.9, -1.7), (.4, 4.75, -1.6), (-2.6, 4.2, -.9), (-4., 2.9, 0)], [.55, .72, .72, .66, .5]), .4)  # cheek arch
    d = smin(d, path(Q, [(-3.4, 0, 3.1), (1.5, 0, 3.55), (5.5, 0, 1.9)], [.45, .5, .3]), .8)                                   # crest
    d = smin(d, path(Q, [(4.8, 1.0, 1.8), (10.2, .75, -.55)], [.45, .5]), .5)                                                  # nose bridge, either side
    for a, b, r in (((3.0, 4.0, -1.9), (3.3, 4.6, -4.2), .55), ((.4, 4.7, -1.9), (.2, 5.3, -4.8), .62), ((-2.4, 4.2, -1.2), (-3.4, 5.0, -3.9), .55), ((-4., 2.8, .2), (-6.2, 3.7, -.6), .5), ((.2, 3.6, 2.2), (-1.6, 5.1, 3.6), .5)): d = smin(d, cone(Q, a, b, r, .05), .35)
    d = smax(d, -ell(Q, (2.55, 4.1, .25), (1.62, 3.3, 1.42)), .22)                                                              # the sockets, what is behind them, the holes by the nose
    d = smax(d, -ell(Q, (-1.25, 4.6, .55), (1.2, 3.1, 1.35)), .2); d = smax(d, -ell(Q, (5.5, 2.9, -.55), (.95, 1.8, .5)), .15)
    a = .32; X, Z = (x - 8.75) * np.cos(a) - (z + .95) * np.sin(a), (x - 8.75) * np.sin(a) + (z + .95) * np.cos(a); d = smax(d, -ell(np.stack([X, ay - 1.75, Z], -1), (0, 0, 0), (1.5, 1.7, .74)), .15)
    d = smax(d, -ell(Q, (4., 0, -4.3), (8.2, 1.75, 2.6)), .5)                                                                  # hollow under the palate
    for s, yy, L, r in TEETH:
        t_ = (s - 1) / 9.6; z0 = -.1 - 1.5 * t_ ** 1.3 - (2.7 - 1.35 * t_) + .5; d = smin(d, path(Q, [(s, yy, z0 + .4), (s + .14, yy + .16, z0 - L * .32), (s + .10, yy + .14, z0 - L * .66), (s - .14, yy - .06, z0 - L)], [r * 1.25, r * .84, r * .5, .02]), .2)
    # (weathered: dents, chips along the ridges, a dry flaked skin)
    wx = P + .5 * np.stack([noise(P, .5, 30), noise(P, .5, 31), noise(P, .5, 32)], -1); return d + .13 * noise(P, .55, 33) + .075 * noise(wx, 1.5, 34) + .10 * np.clip(np.abs(noise(wx, .8, 35)) - .55, 0, 1)
HORNS = [([(.2, -.5, 2.6), (.6, -.9, 5.4), (1.4, -1.5, 8.6), (1.2, -2.0, 11.6), (.1, -2.2, 14.2), (-1.4, -2.0, 16.2)], [1.75, 1.5, 1.15, .82, .46, .02]),
         ([(5.2, -.3, 1.3), (6.0, -.6, 3.4), (6.5, -1., 5.6), (6.1, -1.2, 7.8), (5.2, -1.2, 9.4)], [1.1, .88, .62, .34, .02]),
         ([(-3.2, .2, 2.2), (-3.7, .3, 4.3), (-3.6, .1, 6.2), (-2.9, -.3, 8.1)], [1.0, .76, .44, .02])]
def spline(pts, n):
    from scipy.interpolate import CubicSpline; p = np.array(pts, float); return CubicSpline(np.linspace(0, 1, len(p)), p)(np.linspace(0, 1, n))
def horns(P):
    """-> distance, and how far up its horn each point is (for the rings)"""
    d, u = np.full(P.shape[:-1], 99.), np.zeros(P.shape[:-1])
    for pts, rs in HORNS:
        m = 34; c = spline(pts, m); r = np.interp(np.linspace(0, 1, m), np.linspace(0, 1, len(rs)), rs); k = np.full(d.shape, 99.); v = np.zeros(d.shape); L = np.linalg.norm(np.diff(c, axis=0), axis=1).sum(); near = np.linalg.norm(P - c.mean(0), axis=-1) < L
        Pn = P[near]; dn = np.full(len(Pn), 99.); vn = np.zeros(len(Pn))
        for i in range(m - 1): a, b = c[i], c[i + 1]; e = b - a; t = np.clip((Pn - a) @ e / (e @ e), 0, 1); q = np.linalg.norm(Pn - a - t[:, None] * e, axis=1) - (r[i] + (r[i + 1] - r[i]) * t); j = q < dn; dn[j] = q[j]; vn[j] = (i + t[j]) / (m - 1)
        k[near], v[near] = dn, vn * L; j = k < d; d[j] = k[j]; u[j] = v[j]
    # (rings every 1.4 units, sharp above and sloping below, and grooves along it)
    f = (u / 1.35) % 1; ring = np.where(f < .78, (f / .78) ** 4, .5 + .5 * np.cos((f - .78) / .22 * np.pi)) * .10; return d - ring * np.clip(u / 1.2, 0, 1) + .05 * noise(P * [2., 2., .5], 1.1, 36), u
def solid(P): return smin(skull(P), horns(P)[0], .45)
def fine(P):
    """the same with its cracks and pores: what the light sees"""
    s, (h, u) = skull(P), horns(P); isb = np.clip((h - s) * 2 + .5, 0, 1); wp = P + .35 * np.stack([noise(P, 2.2, 38), noise(P, 2.2, 39), noise(P, 2.2, 40)], -1); n1 = noise(wp * [.35, 1, 1], .42, 41) + .25 * noise(P, 2.6, 42); n2 = noise(wp * [1, .5, .8], .37, 43) + .25 * noise(P, 3.1, 44)
    br = np.clip(noise(P, .9, 45) * 1.6 + .1, 0, 1); crack = np.maximum(np.exp(-(n1 / .022) ** 2) * br, np.exp(-(n2 / .018) ** 2) * np.clip(noise(P, .8, 46) * 1.8 - .5, 0, 1)); gr = noise(P * [.22, 1, 1], 5.5, 47) * .5 + noise(P * [.25, 1, 1], 12, 48) * .5; pores = np.clip(noise(P, 6., 49) - 1.0, 0, 1) + .8 * np.clip(noise(P, 2.6, 51) - 1.25, 0, 1); fl = np.clip((noise(wp * [.5, 1, 1], 1.9, 52) - .15) * 9, 0, 1) * np.clip(noise(P, .7, 53) + .55, 0, 1)
    return smin(s + (.12 * crack + .020 * gr + .12 * pores - .030 * fl) , h + .02 * noise(P * [2.4, 2.4, .4], 3.2, 50), .45), crack, gr, isb, u
def paintbone(P, N, ao, crack, gr, isb, u):
    """ivory where it is worn, brown in the hollows and cracks; the horns nearly black with tan rings"""
    m = noise(P, .45, 60) * .5 + noise(P, 1.2, 61) * .35 + noise(P, 3., 66) * .2; c = np.array([.70, .645, .54])[None] * (1 + .13 * gr + .16 * m)[:, None]; st = np.clip(1.42 - ao * 1.35 + .50 * m, 0, 1)[:, None]; c = c * (1 - st) + np.array([.225, .155, .095]) * st; dk = np.clip(1.15 - ao * 2.6, 0, 1)[:, None]; c = c * (1 - .85 * dk); c *= (1 - .85 * crack)[:, None]; c *= (.35 + .65 * np.clip(ao * 1.25, 0, 1))[:, None]
    A_ = np.c_[P[:, 0], np.abs(P[:, 1]), P[:, 2]]; hole = np.zeros(len(P))                                                      # (the holes go dark inside, as bone does)
    for c0, r0, y0 in (((2.55, .25), (1.62, 1.42), 3.55), ((-1.25, .55), (1.2, 1.35), 3.75), ((5.5, -.55), (.95, .5), 2.1), ((8.75, -.95), (1.45, .72), 1.35)): q = np.hypot((A_[:, 0] - c0[0]) / r0[0], (A_[:, 2] - c0[1]) / r0[1]); hole = np.maximum(hole, np.clip((1.02 - q) / .22, 0, 1) * np.clip((y0 - A_[:, 1]) / .8, 0, 1))
    c = c * (1 - .86 * hole[:, None])
    f = (u / 1.35) % 1; rg = np.exp(-((f - .78) / .13) ** 2); tip = np.clip(u / 14, 0, 1); hc = np.array([.135, .105, .085])[None] * (1 + .5 * noise(P * [2.5, 2.5, .35], 2.4, 62) + .2 * gr)[:, None]; hc = hc + np.array([.30, .205, .125]) * (rg * np.clip(.45 + .5 * noise(P, 1.5, 63), 0, 1) * (1 - tip))[:, None] + np.array([.22, .145, .085]) * (np.clip(noise(P * [2.2, 2.2, .25], 1.5, 64) - .3, 0, 1) * (1 - .5 * tip))[:, None]; hc *= (.4 + .6 * np.clip(ao * 1.2, 0, 1))[:, None]
    k = isb[:, None]; return np.clip(c * k + hc * (1 - k), 0, 1)
def grad(f, P, e=.03): return np.stack([f(P + np.eye(3)[c] * e) - f(P - np.eye(3)[c] * e) for c in range(3)], -1)
def carve(res=1024, step=.23):
    from skimage.measure import marching_cubes; import xatlas
    lo, hi = np.array([-7.6, -6.6, -9.2]), np.array([12.6, 6.6, 17.2]); n = np.ceil((hi - lo) / step).astype(int); ax = [lo[c] + step * np.arange(n[c]) for c in range(3)]; G = np.stack(np.meshgrid(*ax, indexing='ij'), -1); d = solid(G); V, F, _, _ = marching_cubes(d.astype(np.float32), 0); V = V * step + lo
    for _ in range(3): g = grad(solid, V); s = solid(V); V = V - g / (np.linalg.norm(g, axis=1, keepdims=True) + 1e-9) * np.clip(s, -.1, .1)[:, None]
    import trimesh; T = trimesh.Trimesh(V, F, process=True); C = T.split(only_watertight=False); T = max(C, key=lambda c: len(c.faces)); V, F = np.array(T.vertices), np.array(T.faces)
    try:
        import fast_simplification as fs; V, F = fs.simplify(V.astype(np.float32), F.astype(np.int32), target_count=26000); V = V.astype(float)
    except ImportError: pass
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); g = grad(solid, V)
    if (fn * g[F[:, 0]]).sum() < 0: F = F[:, ::-1]
    at = xatlas.Atlas(); at.add_mesh(V.astype(np.float32), F.astype(np.uint32)); co, po = xatlas.ChartOptions(), xatlas.PackOptions(); co.max_iterations = 3; po.resolution = res; po.padding = 5; po.bilinear = True; at.generate(co, po); vm, F2, UV = at[0]; V2 = V[vm]; F2 = F2.astype(int); g = grad(solid, V2); N = g / np.linalg.norm(g, axis=1, keepdims=True)
    # --- the sheet, texel by texel
    px = UV * res; Pm, Tm, Bm, Nm = [np.zeros((res, res, 3)) for _ in range(4)]; cov = np.zeros((res, res), bool)
    for f in F2:
        p = px[f]; x0, y0 = np.floor(p.min(0)).astype(int) - 1; x1, y1 = np.ceil(p.max(0)).astype(int) + 2; x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, res), min(y1, res); M = np.array([p[1] - p[0], p[2] - p[0]]).T; dt = np.linalg.det(M)
        if abs(dt) < 1e-9 or x1 <= x0 or y1 <= y0: continue
        X, Y = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5); b = np.linalg.inv(M) @ np.stack([X.ravel() - p[0, 0], Y.ravel() - p[0, 1]]); b1, b2 = b; eps = .6 / max(np.sqrt(abs(dt)), 1); ins = (b1 > -eps) & (b2 > -eps) & (b1 + b2 < 1 + eps)
        if not ins.any(): continue
        yy, xx = Y.ravel()[ins].astype(int), X.ravel()[ins].astype(int); w = np.c_[1 - b1 - b2, b1, b2][ins]; Pm[yy, xx] = w @ V2[f]; Nm[yy, xx] = w @ N[f]; E = np.array([V2[f[1]] - V2[f[0]], V2[f[2]] - V2[f[0]]]).T @ np.linalg.inv(M); Tm[yy, xx] = E[:, 0]; Bm[yy, xx] = E[:, 1]; cov[yy, xx] = True
    P, N0 = Pm[cov], Nm[cov]; N0 /= np.linalg.norm(N0, axis=1, keepdims=True); s = solid(P); P = P - N0 * np.clip(s, -.12, .12)[:, None]
    g = grad(lambda q: fine(q)[0], P, .022); Nh = g / (np.linalg.norm(g, axis=1, keepdims=True) + 1e-9); _, crack, gr, isb, u = fine(P); ao = np.mean([np.clip(solid(P + N0 * a) / a, 0, 1) for a in (.35, .8, 1.6, 3.)], 0)
    T = Tm[cov]; B = Bm[cov]; T = T - N0 * (T * N0).sum(1, keepdims=True); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9; B = B - N0 * (B * N0).sum(1, keepdims=True) - T * (B * T).sum(1, keepdims=True); B /= np.linalg.norm(B, axis=1, keepdims=True) + 1e-9
    nt = np.stack([(Nh * T).sum(1), (Nh * B).sum(1), np.clip((Nh * N0).sum(1), .15, 1)], 1); nt /= np.linalg.norm(nt, axis=1, keepdims=True); col = paintbone(P, N0, ao, crack, gr, isb, u)
    D, NM = np.zeros((res, res, 3), np.float32), np.tile(np.float32([0, 0, 1]), (res, res, 1)); D[cov] = col[:, ::-1]; NM[cov] = nt
    # the eye sockets' light (Tier I): deep in the two sockets
    ay = np.abs(P[:, 1]); q = np.hypot((P[:, 0] - 2.55) / 1.62, (P[:, 2] - .25) / 1.42); R = np.zeros((res, res), np.float32); R[cov] = np.clip(1.12 - q, 0, 1) ** .8 * np.clip((3.3 - ay) / .7, 0, 1) * np.clip((ay - .8) / .5, 0, 1) * (.75 + .35 * noise(P, 1.6, 70))
    from scipy.ndimage import distance_transform_edt; i = distance_transform_edt(~cov, return_distances=False, return_indices=True); D, NM, R = D[tuple(i)], NM[tuple(i)], R[tuple(i)]
    np.savez(W / 'skull.npz', V=V2, F=F2, UV=UV, N=N, d=(D * 255).astype(np.uint8), n=((NM * .5 + .5) * 255).astype(np.uint8), r=(R * 255).astype(np.uint8)); print('skull', len(V2), len(F2), 'sheet filled', cov.mean().round(2))
# ---------------------------------------------------------------- long bones: ribs of the collar, the backs of the fingers
def bonetile(w=256, h=1024, sd=3):
    """one long bone's own sheet, round it across and down its length -> colour (b, g, r), height"""
    y, x = np.mgrid[0:h, 0:w].astype(np.float32); u = x / w * 2 * np.pi; v = y / h; P = np.stack([np.cos(u) * 1.1, np.sin(u) * 1.1, v * 7], -1); g = noise(P * [1, 1, .22], 4.5, sd) * .5 + noise(P * [1, 1, .3], 9.5, sd + 1) * .5; m = noise(P, .8, sd + 2); n1 = noise(P * [1, 1, .35], 1.1, sd + 3) + .4 * noise(P, 2.6, sd + 4); cr = np.exp(-(n1 / .016) ** 2) * np.clip(noise(P, .9, sd + 5) * 2 - .7, 0, 1); po = np.clip(noise(P, 6.5, sd + 6) - 1.1, 0, 1)
    kn = np.clip((v - .72) / .2, 0, 1); c = np.array([.69, .635, .53]) * (1 + .16 * g + .17 * m)[..., None]; st = np.clip(.15 + .65 * kn + .35 * m * (v > .3) - .9 * np.clip((v - .93) / .05, 0, 1) * 0, 0, .85)[..., None]; c = c * (1 - st) + np.array([.50, .315, .15]) * st; c *= (1 - .6 * cr - .4 * po)[..., None]; c *= (1 - .55 * np.clip((v - .95) / .05, 0, 1) - .35 * np.clip((.04 - v) / .04, 0, 1))[..., None]
    return np.clip(c, 0, 1)[..., ::-1].astype(np.float32), (.5 * g - 1.5 * cr - 1.4 * po).astype(np.float32)
def longbone(c, r0=.62, knuckle=1.12, tip=.30, nu=14, nv=30, side=(0, 1, 0)):
    """a bone along the line c (tip first, knuckle last): two rounded condyles at the knuckle, a waist, a worn tip -> grid P [nv, nu, 3]"""
    k_ = np.linspace(0, 1, nv); t = .5 - .5 * np.cos(np.pi * k_); t = .7 * t + .3 * k_; q = np.linspace(0, 1, len(c)); from scipy.interpolate import PchipInterpolator as PC; C = PC(q, np.array(c, float), axis=0)(t); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)
    S = np.array(side, float); S = S - T * (T @ S)[:, None]; S /= np.linalg.norm(S, axis=1, keepdims=True); U = np.cross(T, S); r = np.interp(t, [0, .012, .03, .06, .16, .45, .70, .80, .90, .97, 1], [tip * .04, tip * .55, tip * .85, tip * 1.02, r0 * .86, r0 * .84, r0 * .95, knuckle * .86, knuckle, knuckle * .72, knuckle * .1]); a = np.linspace(0, 2 * np.pi, nu); cond = np.exp(-((t - .91) / .085) ** 2)[:, None] * (.30 * np.cos(2 * a)[None] - .16 * np.exp(-(np.sin(a) ** 2 - 1) ** 2 / .05)[None])
    R = r[:, None] * (1 + cond); return C[:, None] + R[..., None] * (np.cos(a)[None, :, None] * S[:, None] + np.sin(a)[None, :, None] * U[:, None])
if __name__ == '__main__':
    import armview as A; carve(); K = np.load(W / 'skull.npz'); s = A.Shape(K['V'], K['F'], K['UV'], K['d'][..., ::-1].copy(), K['n'].copy(), N=K['N'], rough=.3)
    cv2.imwrite(str(W / 'skull.jpg'), np.vstack([np.hstack([A.view([s], y, (620, 640), at=(2, 0, 2.5), dist=62, fov=26, pitch=p, expo=1.4) for y, p in ((90 - 90, 5), (45, 5), (90, 5))]), np.hstack([A.view([s], y, (620, 640), at=(2, 0, 2.5), dist=62, fov=26, pitch=p, expo=1.4) for y, p in ((0, -35), (135, 20), (30, 45))])]))
