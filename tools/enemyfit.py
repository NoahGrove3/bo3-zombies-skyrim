"""Skyrim's human body stood on the draugr's skeleton, one smooth welded skin with its weights: what our risen are sculpted from (tools/enemy.py).
fit() -> dict(V, F, Q (vertex x bone), names, part (0 body, 1 hands, 2 feet, 3 head), G (bone rest, 4x4))"""
import json, subprocess, pathlib, sys
import numpy as np
from enemy import ROOT, W, DR
import skeleton
HC = 'build/vanilla/meshes/actors/character/character assets/'
def dump(p):
    o = W / (pathlib.Path(p).stem + '_h.json')
    if not o.exists(): subprocess.run(['/home/claude/tools/skindump', str(ROOT / p), str(o)], check=True, capture_output=True)
    return json.loads(o.read_text())
def m4(g): M = np.eye(4); M[:3, :3] = np.array(g[1:10]).reshape(3, 3) * g[0]; M[:3, 3] = g[10:]; return M
def rest():
    s = skeleton.read(DR / 'character assets/skeleton.hkx')[0]; G = []
    for p, r in zip(s['parents'], s['rest']):
        x, y, z, w = np.array(r['q']) / np.linalg.norm(r['q']); L = np.eye(4); L[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) * r['s'][0]; L[:3, 3] = r['t']; G.append(L if p < 0 else G[p] @ L)
    return s['bones'], s['parents'], np.array(G)
def bones():
    names, par, G = rest(); d = json.loads((W / 'draugrmale.json').read_text())['nodes']
    return names, par, np.array([m4(d[n]['g']) if n in d else g for n, g in zip(names, G)])
ALIAS = {'NPC L RearThigh [LrThigh]': 'NPC L Thigh [LThg]', 'NPC R RearThigh [RrThigh]': 'NPC R Thigh [RThg]'}
def fit(sex='male'):
    H = {n: m4(v['g']) for n, v in dump(HC + 'skeleton.nif')['nodes'].items()}
    names, par, G = bones(); ix = {n: i for i, n in enumerate(names)}; out = []; miss = set()
    for k, (f, keep) in enumerate(((HC + f'{sex}body_0.nif', 'Body'), (HC + f'{sex}hands_0.nif', 'Hand'), ('build/enemy/h/meshes/actors/character/character assets/malefeet_0.nif', ''), (HC + f'{sex}head.nif', 'Head'))):
        for s in dump(f)['shapes']:
            if keep not in s['name'] and not (sex == 'female' and k == 0) or 'Underwear_' in s['name']: continue
            V = np.c_[np.array(s['v'], float), np.ones(len(s['v']))]; P = np.zeros((len(V), 3)); Q = np.zeros((len(V), len(names))); B = np.zeros((len(V), 3))
            for b in s['bones']:
                if not b['w']: continue
                n = b['n']
                if n not in ix:
                    t = next((q for q in names if q.split('[')[0].strip() == n.split('[')[0].strip()), None) or ALIAS.get(n); miss.add((n, t)); n = t or 'NPC Spine1 [Spn1]'
                i, w = np.array(b['w']).T; i = i.astype(int); P[i] += w[:, None] * (V[i] @ (G[ix[n]] @ m4(b['m'])).T)[:, :3]; Q[i, ix[n]] += w; B[i] += w[:, None] * (V[i] @ (H[b['n']] @ m4(b['m'])).T)[:, :3]
            t = Q.sum(1, keepdims=True); out.append((P / t, np.array(s['t']), Q / t, k, np.array(s['uv']), B / t))
    o = np.cumsum([0] + [len(x[0]) for x in out]); V, F, Q, B = np.vstack([x[0] for x in out]), np.vstack([x[1] + a for x, a in zip(out, o)]), np.vstack([x[2] for x in out]), np.vstack([x[5] for x in out]); part = np.concatenate([np.full(len(x[0]), x[3]) for x in out])
    # one skin: the points that meet on Skyrim's own body are one point here, and what each part had to move to meet is eased out along it
    from scipy.spatial import cKDTree; import scipy.sparse as sp; from scipy.sparse.csgraph import connected_components
    hr, br = (part == 3) & (B[:, 2] < 115.2), (part == 0) & (B[:, 2] > 109.2) & (np.abs(B[:, 0]) < 5.2)   # (the neck: the thin body's opening is narrower than the head's - each point of the one to its own on the other)
    bnd = lambda m_: (lambda u, c_: np.isin(np.arange(len(V)), u[c_ == 1]))(*(lambda q: (lambda e, c_: (e.ravel(), np.repeat(c_, 2)))(*np.unique(q, axis=0, return_counts=True)))(np.sort(np.vstack([F_[:, [0, 1]], F_[:, [1, 2]], F_[:, [2, 0]]]), 1))) & m_
    _, rep = np.unique(np.c_[B.round(2), part], axis=0, return_inverse=True); rep = rep.ravel(); first = np.full(rep.max() + 1, len(V)); np.minimum.at(first, rep, np.arange(len(V))); F_ = first[rep][F]; hb, bb = bnd(hr), bnd(br); unit = lambda P: (P - P.min(0)) / (P.max(0) - P.min(0)); j = cKDTree(unit(B[bb])).query(unit(B[hb]))[1]; to = B[bb][j]; at = B[hb].copy()
    for p_, t_ in zip(at, to): B[(part == 3) & (np.linalg.norm(B - p_, axis=1) < .02)] = t_
    pr = np.array(list(cKDTree(B).query_pairs(.12))); n = len(V); c = connected_components(sp.coo_matrix((np.ones(len(pr)), pr.T), (n, n)), False)[1]; k = c.max() + 1; cnt = np.bincount(c, minlength=k)[:, None]
    P = np.stack([np.bincount(c, V[:, a], k) for a in range(3)], 1) / cnt; D = P[c] - V; many = np.zeros(k, bool); lo, hi = np.full(k, 9), np.full(k, -1); np.minimum.at(lo, c, part); np.maximum.at(hi, c, part); seam = (hi > lo)[c]
    for p in range(4):
        m = part == p; a = m & seam
        if a.any(): d, i = cKDTree(B[a]).query(B[m]); V[m] += D[a][i] * (np.clip(1 - d / (13. if p == 3 else 7.), 0, 1) ** 2)[:, None] * ~seam[m][:, None]
    V = np.stack([np.bincount(c, V[:, a] + D[:, a] * seam, k) for a in range(3)], 1) / cnt; q = np.zeros((k, Q.shape[1])); np.add.at(q, c, Q); q /= q.sum(1, keepdims=True); F = c[F]; F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]; F = F[np.unique(np.sort(F, 1), axis=0, return_index=True)[1]]
    pt = np.full(k, 9); np.minimum.at(pt, c, part); pt[(lo != hi)] = 0; h = np.zeros((k, 3)); np.add.at(h, c, B); fit.src = (c, out, o); return dict(V=V, F=F, Q=q, part=np.where(lo == hi, lo, 0), H=h / cnt, names=names, par=par, G=G)
def smooth(m, n=1, keep=None):
    """each triangle cut in four and eased (Loop's rule), weights and all"""
    import scipy.sparse as sp
    V, F, Q = m['V'], m['F'], m['Q']; more = {k: m[k] for k in ('H',) if k in m}; part = m['part'].astype(float)
    for _ in range(n):
        e = np.sort(np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); op = np.r_[F[:, 2], F[:, 0], F[:, 1]]; u, i, cn = np.unique(e, axis=0, return_inverse=True, return_counts=True); i = i.ravel(); nv, ne = len(V), len(u); both = cn == 2
        r = np.arange(ne); w = np.where(both, .375, .5); M = sp.coo_matrix((np.r_[w, w], (np.r_[r, r], np.r_[u[:, 0], u[:, 1]])), (ne, nv)) + sp.coo_matrix((np.where(both[i], .125, 0.), (i, op)), (ne, nv))
        bd = np.zeros(nv, bool); bd[u[~both].ravel()] = True; A = sp.coo_matrix((np.ones(2 * ne), (np.r_[u[:, 0], u[:, 1]], np.r_[u[:, 1], u[:, 0]])), (nv, nv)).tocsr(); dg = np.asarray(A.sum(1)).ravel(); b = np.where(dg == 3, 3 / 16, 3 / (8 * np.maximum(dg, 1)))
        ub = u[~both]; Ab = sp.coo_matrix((np.ones(2 * len(ub)), (np.r_[ub[:, 0], ub[:, 1]], np.r_[ub[:, 1], ub[:, 0]])), (nv, nv)).tocsr(); S = sp.diags(np.where(bd, .75, 1 - dg * b)) + sp.diags(np.where(bd, 0, b)) @ A + sp.diags(np.where(bd, .25, 0.) / np.maximum(np.asarray(Ab.sum(1)).ravel(), 1)) @ Ab
        T = sp.vstack([S, M]).tocsr(); i = i.reshape(3, -1) + nv; F = np.vstack([np.c_[F[:, 0], i[0], i[2]], np.c_[F[:, 1], i[1], i[0]], np.c_[F[:, 2], i[2], i[1]], np.c_[i[0], i[1], i[2]]]); V, Q, part = T @ V, T @ Q, T @ part; more = {k: T @ v for k, v in more.items()}
    return {**m, **more, 'V': V, 'F': F, 'Q': Q / Q.sum(1, keepdims=True), 'part': part}
if __name__ == '__main__':
    import armview as A, cv2
    m = fit(); print(len(m['V'])); m = smooth(m, 2); m['UV'] = np.zeros((len(m['V']), 2)); print(len(m['F']), m['V'].min(0), m['V'].max(0)); g = np.full((8, 8, 3), 150, np.uint8); S = [A.Shape(m['V'], m['F'], m['UV'], g, rough=.15)]
    cv2.imwrite('/tmp/im/c1.jpg', cv2.resize(np.hstack([A.view(S, y, (1000, 1500), at=(0, 6, 72), orth=77., bg=(120, 120, 120)) for y in (0, 90, 180)] + [A.view(S, 25, (1000, 1500), at=(0, 6, 128), orth=22., bg=(120, 120, 120))]), None, fx=.45, fy=.45))
