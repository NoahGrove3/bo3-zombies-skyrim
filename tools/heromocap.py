"""the player's own body moved by recorded people (tools/enemymocap.py's way, on Skyrim's human skeleton): HERO() -> Actor; path(actor) -> a run about, every kind of move a cape has to live through"""
import json, pathlib, numpy as np, enemymocap as E
from enemymocap import HZ, loop, roll, warp, Zr, turn, qblend, sm, Seq
from enemyanim import Rig
ROOT = pathlib.Path(__file__).resolve().parent.parent
def human(sex='m'):
    nd = json.load(open(ROOT / f'build/doomarmour/skel_{sex}.json'))['nodes']; names = list(nd); ix = {n: i for i, n in enumerate(names)}; par = [ix.get(nd[n]['p'], -1) for n in names]; par = [p if p != i else -1 for i, p in enumerate(par)]; G = np.tile(np.eye(4), (len(names), 1, 1))
    for i, n in enumerate(names): g = nd[n]['g']; G[i, :3, :3] = np.array(g[1:10]).reshape(3, 3); G[i, :3, 3] = g[10:13]
    order, seen = [], set()
    def go(i):
        if i in seen: return
        if par[i] >= 0: go(par[i])
        seen.add(i); order.append(i)
    for i in range(len(names)): go(i)
    back = {o: k for k, o in enumerate(order)}; nm = [names[i] for i in order]; al = ['x[Jaw]' if n == 'NPCEyeBone' else n for n in nm]; r = Rig(al, [back[par[i]] if par[i] >= 0 else -1 for i in order], G[order]); r.pose({}); r.names = nm; return r
def HERO(sex='m'): return E.Actor(human(sex))
yaw = lambda q, i: (lambda f: np.arctan2(f[0], f[1]))(E.Ro.from_quat(q.Q[i, 0]).as_matrix()[:, 1])
def head(q, i, k=14): a = q.root[min(i + k, q.T - 1)] - q.root[max(i - k, 0)]; return np.arctan2(a[0], a[1])
def then(a, b, fade, at=None, by='way'):
    """b goes on from a, turned to go the way a is going (or facing the way a faces)"""
    n = int(fade * HZ); i = int(at * HZ) if at is not None else a.T - n; i = min(i, a.T - n); d = head(a, i + n // 2) - head(b, n // 2) if by == 'way' else yaw(a, i + n // 2) - yaw(b, n // 2); R = Zr(-d); b = b.copy(); o = b.root[0] * [1, 1, 0]; b.root = (b.root - o) @ R.T; b.Q = turn(b.Q, R); return E.join(a, b, fade, at)
def path(a):
    """-> Seq, [(from, to, what)]"""
    M = []; t = lambda q: q.T / HZ
    idle = a.seq('Neutral_ID.npz', 2., 9.); run = a.seq('127_06.bvh', 0, 1.44); run = loop(run, .55, .9); R = lambda s, k=0: roll(run, int(s * HZ), k)
    q = Seq(idle.Q[:int(1.7 * HZ)], idle.root[:int(1.7 * HZ)]); t0 = 0
    def add(x, fade, what, by='way'):
        nonlocal q; s = t(q) - fade; q = then(q, x, fade, by=by); M.append((s, t(q), what))
    M.append((0, 1.4, 'STANDING')); add(a.seq('127_17.bvh', 1.95, 3.15), .35, 'SETTING OFF', 'face'); add(R(2.6), .16, 'RUNNING'); add(a.seq('16_41.bvh', .1, 1.3, 1.1), .16, 'A SHARP TURN'); add(R(1.3, 30), .16, 'RUNNING'); add(a.seq('16_41.bvh', .1, 1.3, 1.1), .16, 'A SHARP TURN'); add(R(1.6, 30), .16, 'RUNNING'); add(a.seq('127_05.bvh', .02, 3.1), .12, 'A QUICK STOP'); add(a.seq('16_05.bvh', .1, 2.45), .4, 'A JUMP', 'face'); add(Seq(idle.Q[60:60 + int(1.6 * HZ)], idle.root[60:60 + int(1.6 * HZ)]), .5, 'STANDING', 'face')
    M = [(x[0], (M[i + 1][0] if i + 1 < len(M) else x[1]), x[2]) for i, x in enumerate(M)]; return q, M
