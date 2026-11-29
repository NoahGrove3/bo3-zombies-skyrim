"""(Noah, Nov 29: "Our model looks see through make sure every weapon model we make are solid objects not hollow half made
designs") a cut mesh closed: every hole left where a part was cut (a haft's end, a shortened grip) found - its rim the edges only
one triangle uses, counted by position so a texture seam is not a hole - and filled with a fan from its middle, facing out."""
import numpy as np
from collections import defaultdict


def loops(V, T, tol=1e-3):
    key = {}
    pid = np.empty(len(V), int)
    for i, v in enumerate(np.round(np.asarray(V) / tol).astype(np.int64)):
        pid[i] = key.setdefault(tuple(v), len(key))
    use = defaultdict(int); dirn = {}
    for t in T:
        for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
            pa, pb = pid[a], pid[b]
            use[frozenset((pa, pb))] += 1
            dirn[(pa, pb)] = (a, b)
    nxt = {}
    for (pa, pb), (a, b) in dirn.items():
        if use[frozenset((pa, pb))] == 1: nxt[pa] = (pb, a, b)
    out, seen = [], set()
    for start in list(nxt):
        if start in seen: continue
        loop, cur = [], start
        while cur in nxt and cur not in seen:
            seen.add(cur); pb, a, b = nxt[cur]; loop.append(a); cur = pb
        if cur == start and len(loop) >= 3: out.append(loop)
    return out


def cap(p, max_len=60.0):
    """p: dict(V, T, UV, ...) -> the same with its holes filled (loops longer than max_len round are left: an open seam, not a cut)"""
    V, T, UV = np.asarray(p['V'], float), [list(t) for t in np.asarray(p['T'])], np.asarray(p['UV'], float)
    addV, addUV, n = [], [], 0
    for lp in loops(V, T):
        P = V[lp]
        per = np.linalg.norm(np.roll(P, -1, 0) - P, axis=1).sum()
        if per > max_len: continue
        c = len(V) + len(addV); addV.append(P.mean(0)); addUV.append(UV[lp].mean(0))
        for i in range(len(lp)):
            a, b = lp[i], lp[(i + 1) % len(lp)]
            T.append([b, a, c])
        n += 1
    if not addV: return p, 0
    q = dict(p)
    q['V'] = np.vstack([V, addV]); q['UV'] = np.vstack([UV, addUV]); q['T'] = np.asarray(T)
    return q, n
