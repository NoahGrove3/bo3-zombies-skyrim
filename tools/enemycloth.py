"""clothes for our enemies: a shell stood off the body (its distance field, marched), eased, with the body's own weights: shell(m, inside, r, cell)"""
import numpy as np
from scipy.spatial import cKDTree
def fill(m, skirt=0):
    """points of the body's skin, thick enough to measure from, with the waist's gap bridged"""
    V, F = m['V'], m['F']; P = [V, V[F].mean(1)]; Q = [m['Q'], m['Q'][F].mean(1)]
    t = np.linspace(0, 2 * np.pi, 160, endpoint=False); body = m['part'] < .5
    def ring(z): a = V[body & (np.abs(V[:, 2] - z) < 1.) & (np.abs(V[:, 0]) < 12.5)]; c = np.array([0, a[:, 1].mean()]); g = np.arctan2(a[:, 0], a[:, 1] - c[1]); r = np.hypot(a[:, 0], a[:, 1] - c[1]); return c, np.array([np.max(r[np.abs(np.angle(np.exp(1j * (g - x)))) < .22], initial=6) for x in t])
    (c0, r0), (c1, r1) = ring(78.), ring(91.5); q0, q1 = [m['Q'][body & (np.abs(V[:, 2] - z) < 1.5) & (np.abs(V[:, 0]) < 6)].mean(0) for z in (79., 91.5)]
    for z in np.arange(78.5, 91.5, .5): k = (z - 78) / 13.5; c = c0 + (c1 - c0) * k; r = r0 + (r1 - r0) * k; P.append(np.c_[c[0] + r * np.sin(t), c[1] + r * np.cos(t), np.full(160, z)]); Q.append(np.repeat((q0 * (1 - k) + q1 * k)[None], 160, 0))
    if skirt:
        c, r = ring(79.); pel, lt, rt = [bone(m, k)[0] for k in ('Pelvis [Pelv]', 'L Thigh [LThg]', 'R Thigh [RThg]')]
        r = np.maximum(r, .93 * r.max() * np.hypot(np.sin(t), .72 * np.cos(t)) + 0)
        for z in np.arange(59.5, 80, .5): k = np.clip((80 - z) / 16, 0, 1); f = .92 * np.clip((81 - z) / 11, 0, 1); e = 1 / (1 + np.exp(-np.sin(t) * 5)); q = np.zeros((160, m['Q'].shape[1])); q[:, pel] = 1 - f; q[:, rt] = f * e; q[:, lt] = f * (1 - e); fold = 1 + .035 * k * np.sin(9 * t + 1.3 * np.sin(3 * t)); P.append(np.c_[c[0] + r * fold * (1 + .05 * k) * np.sin(t), c[1] + r * fold * (1 + .07 * k) * np.cos(t), np.full(160, z)]); Q.append(q)
    return np.vstack(P), np.vstack(Q)
def shell(m, inside, r, cell=.7, ease=12, skirt=0):
    """the outer skin of everything within r (one number, or one for each point) of the points for which inside(P) holds"""
    from skimage.measure import marching_cubes; from scipy.sparse.csgraph import connected_components; import scipy.sparse as sp
    P, Q = fill(m, skirt); k = inside(P, m); P, Q = P[k], Q[k]; r_ = np.broadcast_to(r(P) if callable(r) else r, len(P)); lo = P.min(0) - 5; n = np.ceil((P.max(0) + 5 - lo) / cell).astype(int); g = np.stack(np.meshgrid(*[np.arange(a) for a in n], indexing='ij'), -1).reshape(-1, 3) * cell + lo; T = cKDTree(P); d, i = T.query(g, distance_upper_bound=4.5)
    f = np.where(np.isfinite(d), d - r_[np.minimum(i, len(P) - 1)], 3.).reshape(n); V, F, _, _ = marching_cubes(f, 0., spacing=(cell,) * 3); V += lo
    nv = len(V); A = sp.coo_matrix((np.ones(3 * len(F)), (np.r_[F[:, 0], F[:, 1], F[:, 2]], np.r_[F[:, 1], F[:, 2], F[:, 0]])), (nv, nv)).tocsr(); A = ((A + A.T) > 0).astype(float); c = connected_components(A, False)[1]
    vol = lambda j: np.einsum('ij,ij->', V[F[c[F[:, 0]] == j][:, 0]], np.cross(V[F[c[F[:, 0]] == j][:, 1]], V[F[c[F[:, 0]] == j][:, 2]])) / 6; j = max(range(c.max() + 1), key=lambda j: abs(vol(j))); s = np.sign(vol(j)); keep = c == j; F = F[keep[F[:, 0]]]; F = F if s > 0 else F[:, ::-1]; ren = np.cumsum(keep) - 1; V, F = V[keep], ren[F]; A = A[keep][:, keep]; D = sp.diags(1 / np.asarray(A.sum(1)).ravel()) @ A
    for _ in range(ease): V = V + .55 * (D @ V - V); V = V - .57 * (D @ V - V)
    d, i = T.query(V, k=8); w = 1 / np.maximum(d, .3) ** 2; q = (Q[i] * w[..., None]).sum(1) / w.sum(1)[:, None]
    for _ in range(3): q = D @ q
    return dict(V=V, F=F, Q=q / q.sum(1, keepdims=True))
def bone(m, *ks): return [i for i, n in enumerate(m['names']) if any(k in n for k in ks)]
def outer(o):
    """only the outside: once cut, the shell's inner wall hangs free of it"""
    import scipy.sparse as sp; from scipy.sparse.csgraph import connected_components
    V, F = o['V'], o['F']; n = len(V); c = connected_components(sp.coo_matrix((np.ones(2 * len(F)), (np.r_[F[:, 0], F[:, 1]], np.r_[F[:, 1], F[:, 2]])), (n, n)), False)[1]; a = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1); j = np.bincount(c[F[:, 0]], a).argmax(); k = c == j; r = np.cumsum(k) - 1; return dict(V=V[k], F=r[F[k[F[:, 0]]]], Q=o['Q'][k])
def cut(o, keep, m=None):
    o = cut_(o, keep)
    if m is None: return outer(o)
    V, F = m['V'], m['F']; N = __import__('enemysculpt').normals(V, F); c = o['V'][o['F']].mean(1); d, i = cKDTree(V).query(c, 5); s = ((c[:, None] - V[i]) * N[i]).sum(2).mean(1); return outer(cut_({**o, 'F': o['F'][(s > -.15) | ((c[:, 2] > 74) & (c[:, 2] < 95) & (np.abs(c[:, 0]) < 14))]}, lambda V_: np.ones(len(V_), bool)))
def cut_(o, keep):
    k = keep(o['V']); F = o['F'][k[o['F']].all(1)]; u = np.unique(F); ren = np.full(len(k), -1); ren[u] = np.arange(len(u)); return dict(V=o['V'][u], F=ren[F], Q=o['Q'][u])
def tunic(m):
    arm = bone(m, 'Forearm', 'Hand', 'Finger'); head = bone(m, 'Head'); leg = lambda P: P[:, 2] > 60
    o = shell(m, lambda P, m_: (P[:, 2] > 60) & (P[:, 2] < 123.5) & ~((np.abs(P[:, 0]) > 15.5) & (P[:, 2] < 92)), lambda P: 1.15 + .9 * np.clip((92 - P[:, 2]) / 22, 0, 1) + .5 * np.clip((np.abs(P[:, 0]) - 15) / 8, 0, 1), skirt=1)
    return cut(o, lambda V: (V[:, 2] > 64.6) & ~((V[:, 2] > 121.2 - .10 * (V[:, 1] + 6)) & (np.hypot(V[:, 0], V[:, 1] + 1.) < 7.6)) & ~((np.abs(V[:, 0]) > 18.5) & (V[:, 2] < 95.5)), m)
def trousers(m): return cut(shell(m, lambda P, m_: (P[:, 2] > 12) & (P[:, 2] < 92) & (np.abs(P[:, 0]) < 13.5 + 1.0 * (P[:, 2] < 70)) & (P[:, 1] < 13), lambda P: .75 + .75 * np.clip((60 - P[:, 2]) / 30, 0, 1)), lambda V: (V[:, 2] > 16.4) & (V[:, 2] < 90), m)
if __name__ == '__main__':
    import armview as A, cv2, enemyfit as E, pickle
    import enemysculpt as U; m = U.gaunt(E.smooth(E.fit(), 2)); t, p = tunic(m), trousers(m); pickle.dump((m, t, p), open(E.W / 'base.pkl', 'wb')); print(len(t['F']), len(p['F'])); z = lambda o: np.zeros((len(o['V']), 2)); g = lambda c: np.full((8, 8, 3), c, np.uint8)
    S = [A.Shape(m['V'], m['F'], z(m), g(165), rough=.15), A.Shape(t['V'], t['F'], z(t), g(120), rough=.1), A.Shape(p['V'], p['F'], z(p), g(95), rough=.1)]
    im = np.hstack([A.view(S, y, (1000, 1500), at=(0, 6, 72), orth=77., bg=(120, 120, 120)) for y in (0, 180, 90, -90)]); cv2.imwrite(str(E.W / 'clay_body.png'), im); cv2.imwrite('/tmp/im/c1.jpg', cv2.resize(im, None, fx=.45, fy=.45))
