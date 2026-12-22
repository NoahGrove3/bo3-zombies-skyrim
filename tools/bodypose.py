"""(Dec 22) the player's own body in the class's robes, posed by the game's skeleton - for previews of Shadow Twin and Black Wings only (the meshes stay in ~/pvbody: other
authors' and Skyrim's files, never committed; in the game the shadow is made from whatever the player wears).
    pose(turns, hands) -> [(V, N, UV, T, name)]; turns {bone: (rx, ry, rz) degrees, world axes about the joint}; hands: where each hand goes, by two-bone reach"""
import json, os, numpy as np
P = os.path.expanduser('/home/claude/pvbody/'); _c = {}
PARTS = ['blackmage_male_jmrobes_1', 'blackmage_male_archboots_1', 'blackmage_male_armwraps_1', 'blackmage_male_hoodscarf_1']
def mat(m): M = np.eye(4); M[:3, :3] = np.array(m[1:10]).reshape(3, 3) * m[0]; M[:3, 3] = m[10:]; return M
def load():
    if _c: return _c
    k = json.load(open(P + 'skeleton.json'))['nodes']; _c['G'] = {n: mat(q['g']) for n, q in k.items()}; _c['p'] = {n: q['p'] for n, q in k.items()}; S = []
    for f in PARTS:
        for s in json.load(open(P + f + '.json'))['shapes']:
            v = np.array(s['v']); W = np.zeros((len(v), len(s['bones'])))
            for b, q in enumerate(s['bones']):
                if q['w']: a = np.array(q['w']); W[a[:, 0].astype(int), b] = a[:, 1]
            S.append((s['name'], v, np.array(s['uv']), np.array(s['t']), [q['n'] for q in s['bones']], [mat(q['m']) for q in s['bones']], W / np.maximum(W.sum(1, keepdims=True), 1e-6)))
    _c['S'] = S; return _c
def axis(u, a): u = np.asarray(u, float); u = u / (np.linalg.norm(u) + 1e-9); K = np.array([[0, -u[2], u[1]], [u[2], 0, -u[0]], [-u[1], u[0], 0]]); return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K
def between(a, b): a, b = a / np.linalg.norm(a), b / np.linalg.norm(b); c = np.cross(a, b); return axis(c, np.arctan2(np.linalg.norm(c), a @ b)) if np.linalg.norm(c) > 1e-6 else np.eye(3)
def kids(p, n):
    o = [n]
    for q in o: o += [c for c, r in p.items() if r == q]
    return o
def pose(turns=(), hands=None, move=(0, 0, 0), grip=None):
    c = load(); G = {n: m.copy() for n, m in c['G'].items()}; p = c['p']
    if 'kids' not in c: c['kids'] = {}
    def turn(n, R):
        if n not in c['kids']: c['kids'][n] = kids(p, n)
        o = G[n][:3, 3].copy(); T = np.eye(4); T[:3, :3] = R; T[:3, 3] = o - R @ o
        for q in c['kids'][n]: G[q] = T @ G[q]
    for n, (a, b, g) in (turns.items() if turns else ()): r = np.radians; turn(n, axis([0, 0, 1], r(g)) @ axis([0, 1, 0], r(b)) @ axis([1, 0, 0], r(a)))
    for sd, at in (hands or {}).items():      # (two bones reach: the elbow bends out and down)
        up, lo, hd = f'NPC {sd} UpperArm [{sd}Uar]', f'NPC {sd} Forearm [{sd}Lar]', f'NPC {sd} Hand [{sd}Hnd]'; at = np.asarray(at, float); s, e, h = (G[q][:3, 3].copy() for q in (up, lo, hd)); l1, l2 = np.linalg.norm(e - s), np.linalg.norm(h - e); d = at - s; L = min(np.linalg.norm(d), (l1 + l2) * .995); d = d / np.linalg.norm(d); x = (l1 * l1 - l2 * l2 + L * L) / (2 * L); y = np.sqrt(max(0, l1 * l1 - x * x)); b = np.array([.55 if sd == 'R' else -.55, -.35, -1.]); b -= d * (b @ d); b /= np.linalg.norm(b); el = s + d * x + b * y
        turn(up, between(e - s, el - s)); e, h = G[lo][:3, 3].copy(), G[hd][:3, 3].copy(); turn(lo, between(h - e, s + d * L - e))
        if grip is not None:                  # (the fingers wrap the hilt: the fist's own line laid along it)
            f = G[f'NPC {sd} Finger10 [{sd}F10]'][:3, 3] - G[f'NPC {sd} Finger40 [{sd}F40]'][:3, 3]; turn(hd, between(f, np.asarray(grip, float)))
        for q in range(5):
            for j in range(3):
                n = f'NPC {sd} Finger{q}{j} [{sd}F{q}{j}]'
                if n in G and q: w = G[f'NPC {sd} Finger10 [{sd}F10]'][:3, 3] - G[f'NPC {sd} Finger40 [{sd}F40]'][:3, 3]; turn(n, axis(w, np.radians((58 if j < 2 else 35) * (-1 if sd == 'R' else 1) * CURL)))
    o = []
    for name, v, uv, t, bn, B, W in c['S']:
        H = np.c_[v, np.ones(len(v))]; V = np.zeros((len(v), 3))
        for b, n in enumerate(bn):
            if W[:, b].any(): V += W[:, b:b + 1] * (H @ (G.get(n, c['G'].get(n, np.eye(4))) @ B[b]).T)[:, :3]
        V = V + np.asarray(move); fn = np.cross(V[t[:, 1]] - V[t[:, 0]], V[t[:, 2]] - V[t[:, 0]]); N = np.zeros_like(V); [np.add.at(N, t[:, i], fn) for i in range(3)]
        q = np.round(v, 2); _, inv = np.unique(q, axis=0, return_inverse=True); inv = inv.ravel(); A = np.zeros((inv.max() + 1, 3)); np.add.at(A, inv, N); N = A[inv]; N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9; o.append((V, N, uv, t, name))
    return o, G
CURL = 1.0
if __name__ == '__main__':
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    fig = plt.figure(figsize=(16, 9))
    for k, (tr, hd, gr) in enumerate((({}, None, None), ({'NPC Spine1 [Spn1]': (-6, 0, 18), 'NPC R Thigh [RThg]': (-18, 0, -8), 'NPC L Thigh [LThg]': (14, 0, 8)}, {'R': (12, 26, 84), 'L': (8, 24, 76)}, (.3, .35, 1)))):
        S, G = pose(tr, hd, grip=gr)
        for j, (a, b, z) in enumerate(((0, 2, 1), (1, 2, 0))):
            ax = fig.add_subplot(1, 4, k * 2 + j + 1); ax.set_aspect('equal'); ax.axis('off')
            for V, N, uv, t, n in S:
                q = np.argsort(V[t][:, :, z].mean(1) * (-1 if z == 1 else 1)); sh = np.clip(N[t].mean(1) @ np.array([.4, .6, .7]) * .5 + .5, 0, 1); from matplotlib.collections import PolyCollection as PC; ax.add_collection(PC(V[t[q]][:, :, [a, b]], facecolors=[(s, s, s) for s in sh[q]], edgecolors='none'))
            ax.autoscale()
    plt.savefig('/tmp/body.png', dpi=70); print(len(S))
