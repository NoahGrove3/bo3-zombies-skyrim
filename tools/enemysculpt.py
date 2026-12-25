"""the risen's flesh, wasted: gaunt(m) hollows the cheeks, temples, sockets, neck, forearms and hands of enemyfit's body"""
import numpy as np
def normals(V, F):
    n = np.zeros_like(V); f = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    for a in range(3): np.add.at(n, F[:, a], f)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
def calm(N, F, n):
    import scipy.sparse as sp
    e = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); A = sp.coo_matrix((np.ones(len(e)), e.T), (len(N),) * 2).tocsr(); A = ((A + A.T) > 0).astype(float); A = sp.diags(1 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A
    for _ in range(n): N = A @ N
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
# (x, y or None, z), radii, how far along the skin (+ out), along y
HEAD = [((3.9, None, 133.2), (1.5, 2.6, 2.1), -.72, 0), ((5.0, None, 140.6), (1.6, 2.4, 1.9), -.42, 0), ((2.45, None, 137.75), (1.75, 9, 1.05), 0, -.42), ((4.35, None, 136.1), (1.1, 1.8, .7), .26, 0),
        ((2.4, None, 139.75), (1.9, 9, .5), 0, .24), ((1.75, None, 133.6), (.45, 3, 1.3), -.14, 0), ((3.4, None, 130.6), (.9, 2.5, .7), .16, 0), ((2.6, None, 128.2), (1.3, 3, 1.6), -.35, 0)]
def gaunt(m, k=1.):
    V = m['V'].copy(); N = calm(normals(V, m['F']), m['F'], 14); st = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1)); face = st(V[:, 1], .2, 4.2); hd = st(V[:, 2], 122, 127)
    for (x, _, z), (rx, ry, rz), out, fwd in HEAD:
        w = np.exp(-(((np.abs(V[:, 0]) - x) / rx) ** 2 + ((V[:, 2] - z) / rz) ** 2)) * face * hd; V += k * w[:, None] * (N * out + np.array([0, fwd, 0]))
    nk = np.exp(-(np.maximum(np.abs(V[:, 2] - 125.) - 2., 0) / 3.4) ** 2) * (1 - st(np.abs(V[:, 0]), 5.5, 10)) * (1 - st(V[:, 1], 3.5, 6.5) * st(V[:, 2], 125, 128)); V[:, 0] -= k * nk * V[:, 0] * .2; V[:, 1] -= k * nk * (V[:, 1] + .5) * .1
    names = m['names']; arm = m['Q'][:, [i for i, n in enumerate(names) if 'Forearm' in n or 'Hand' in n]].sum(1); V -= k * .28 * arm[:, None] * N
    return {**m, 'V': V}
