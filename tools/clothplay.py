"""our own cloth (src/ClothSim.h) on every set, worn by a real person's run (tools/heromocap.py).  PYTHONPATH=tools python3 tools/clothplay.py <doom|mage|necro|alch> [cape|cape shots|test]
Each set keeps its own numbers (its chains, links and body shapes: doomcape, robecloth, shroudcloth, leafcloth); only what moves them is ours now, in place of FSMP."""
import sys, subprocess, importlib, numpy as np
import enemymocap as E, heromocap as HM
FPS = 60; SETS = dict(doom='doomarmour', mage='magearmour', necro='necroarmour', alch='alcharmour')
def desc(K):
    """the set's cloth as plain numbers: bones (place, parent, group), links, balls"""
    if hasattr(K, 'BONES'): B = [(b['p'], b['par'], b['g']) for b in K.BONES]; L = [(a, b, lo, hi) for (lo, hi), q in K.LINKS for a, b in q]; S = [(b, p, r, 1) for b, p, r in K.BODY] + [(b, p, r, 2) for b, p, r in K.ARMS]
    else: B = [(p, q, 1) for p, q in zip(K.GRID, K.parents())]; L = [(a, b, *m) for m, q in ((K.ACROSS, K.LINKS[0]), (K.DIAG, K.LINKS[1])) for a, b in q]; S = [(b, p, r, 1) for b, p, r in K.BODY]
    kb = list(dict.fromkeys([q for _, q, _ in B if isinstance(q, str)] + [b for b, *_ in S])); return B, L, S, kb
def moves(sex='m', src=None):
    a = HM.HERO(sex); q, mv = HM.path(a) if src is None else src(a); p = E.Play(a, q, curl=26, flex=(8, 8), v0=60, lock=True); W = p.W[::E.HZ // FPS]; G = a.rig.inv; return a.rig.names, np.einsum('fnij,njk->fnik', W, G), mv
def run(K, names, M, wind=(0, 0, 0), warm=90, tag='x'):
    B, L, S, kb = desc(K); ix = {n: i for i, n in enumerate(names)}; F = np.concatenate([np.repeat(M[:1], warm, 0), M]); pad = getattr(K, 'PAD', 1.5) - .2; o = [np.array([len(kb), len(B), len(L), len(S), len(F), 1 / FPS], 'f4')]
    o.append(np.array([[*p, q if not isinstance(q, str) else -1 - kb.index(q), g] for p, q, g in B], 'f4').ravel()); o.append(np.array(L, 'f4').ravel()); o.append(np.array([[kb.index(b), *p, r + (pad if g == 1 else 0), g] for b, p, r, g in S], 'f4').ravel())
    k = F[:, [ix[b] for b in kb], :3].reshape(len(F), -1); o.append(np.hstack([k, np.tile(np.array(wind, float), (len(F), 1))]).astype('f4').ravel()); np.concatenate(o).tofile(f'/tmp/cl_{tag}.in'); print(subprocess.run(['/home/claude/tools/clothsim', f'/tmp/cl_{tag}.in', f'/tmp/cl_{tag}.out'], check=True, capture_output=True, text=True).stdout.strip())
    G = np.zeros((len(F), len(B), 4, 4)); G[..., :3, :] = np.fromfile(f'/tmp/cl_{tag}.out', 'f4').reshape(len(F), len(B), 3, 4); G[..., 3, 3] = 1; return G[warm:]
def simulate(K, wind=(0, 0, 0)):
    def go(nodes, T=None):
        names, M, mv = moves(); G = run(K, names, M, wind, tag=K.__name__); n = len(M); ip = names.index('NPC COM [COM ]'); c = M[:, ip, :3, :3] @ HM.human().G[ip][:3, 3] + M[:, ip, :3, 3]; f = M[:, ip, :3, :3] @ [0, 1., 0]; hd = np.unwrap(np.arctan2(-f[:, 0], f[:, 1])); K.MOVES = mv; from scipy.ndimage import gaussian_filter1d as gf
        p = gf(c[:, :2], 5, axis=0); return dict(t=np.arange(n) / FPS, sp=np.linalg.norm(np.gradient(p, axis=0), axis=1) * FPS, hd=hd, p=p, up=np.maximum(0, gf(c[:, 2] - np.median(c[:, 2]), 6)) * .5, names=names, M=M, G=G, J=None)
    return go
def test(K, S):
    """numbers: how far the hem streams, whether anything goes into the body, jumps frame to frame"""
    B, L, Bl, kb = desc(K); ix = {n: i for i, n in enumerate(S['names'])}; P0 = np.array([b[0] for b in B]); X = np.einsum('fnij,nj->fni', S['G'][..., :3, :3], P0) + S['G'][..., :3, 3]; g = np.array([b[2] for b in B]); par = [b[1] for b in B]; free = np.array([not isinstance(q, str) for q in par]); LL = np.array([np.linalg.norm(P0[i] - P0[q]) if free[i] else 1 for i, q in enumerate(par)]); D = np.array([np.linalg.norm(X[:, i] - X[:, q], axis=1) / LL[i] if free[i] else np.ones(len(X)) for i, q in enumerate(par)])
    for a, b, nm in K.MOVES:
        i = np.arange(int(a * FPS), min(int(b * FPS), len(X))); pen, who = 99, ''
        for bn, p, r, gg in Bl:
            m = S['M'][i, ix[bn]]; c = m[:, :3, :3] @ np.array(p) + m[:, :3, 3]; d = np.linalg.norm(X[i][:, free & (g == gg)] - c[:, None], axis=2).min() - r
            if d < pen: pen, who = d, bn
        h = S['hd'][i]; q = X[i] - np.c_[S['p'][i], 0 * i][:, None]; bk = (q * np.stack([np.sin(h), -np.cos(h), 0 * h], 1)[:, None]).sum(2); rel = np.diff(X[i] - X[i][:, :1], axis=0); jt = np.linalg.norm(np.diff(rel, axis=0), axis=2); print(f'{nm:14s} speed {S["sp"][i].mean():4.0f} back {bk.max():4.0f} low {X[i][:, :, 2].min():4.0f} into body {pen:5.2f} {who[4:16]} stretch {D[:, i].max():.2f}/{D[:, i].min():.2f} jump {np.linalg.norm(rel, axis=2).max():.1f} jitter {np.median(jt.max(1)):.2f}/{jt.max():.1f}')
if __name__ == '__main__':
    s = sys.argv.pop(1); importlib.import_module(SETS[s]); import doomarmour as D; K = D.CLOTH; K.simulate = simulate(K, (0, 0, 0))
    if sys.argv[1:2] == ['test']: test(K, K.simulate(None))
    else: D.cape()
