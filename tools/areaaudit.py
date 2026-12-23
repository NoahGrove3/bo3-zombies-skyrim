"""areaaudit.py - how far each effect is drawn, to set what it hurts by (Noah, Dec 22, 19:30: "make sure the area of damage on spells and abilities is the size of the
visual animation of it"). Reads the effects' own job files (build/voidlook/*.job), takes what is plainly seen of each - its vertices by their light - and prints the radius
it covers across the ground at its scale, plus how far its particles reach. `python3 tools/areaaudit.py name[*scale] ...`"""
import sys, json, pathlib, numpy as np
W = pathlib.Path(__file__).resolve().parents[1] / 'build/voidlook'
def seen(name):
    """-> (radius across the ground holding 85% of its light, the outermost lit point, height)"""
    P, A = [], []; nodes = {}; cur = None
    f = W / f'{name}.job'
    if not f.exists(): return None
    for ln in open(f):
        q = ln.split()
        if not q: continue
        if q[0] == 'node': nodes[q[1]] = np.array([float(x) for x in q[3:6]])
        elif q[0] == 'shape': o = dict(x.split('=', 1) for x in q[2:] if '=' in x); cur = nodes.get(o.get('parent'), np.zeros(3)); col = [float(x) for x in o.get('color', '1,1,1,1').split(',')]
        elif q[0] == 'v': v = [float(x) for x in q[1:]]; P.append(np.array(v[:3]) + cur); A.append(v[8] * col[3] * max(v[5:8]) if len(v) > 8 else 1)
    if not P: return None
    P, A = np.array(P), np.array(A); r = np.hypot(P[:, 0], P[:, 1]); k = A > .12 * A.max(); i = np.argsort(r[k]); w = np.cumsum(A[k][i]); return r[k][i][np.searchsorted(w, .85 * w[-1])], r[k].max(), P[k, 2].min(), P[k, 2].max()
def motes(name):
    f = W / f'{name}_psys.json'
    if not f.exists(): return None
    o = 0
    for q in json.loads(f.read_text()): g = lambda k: float(np.mean(np.atleast_1d(q.get(k) or 0))); o = max(o, g('speed') * g('life') * .6 + g('radius'))
    return o
if __name__ == '__main__':
    for a in sys.argv[1:]:
        n, k = (a.split('*') + ['1'])[:2]; k = float(k); s = seen(n); m = motes(n); print(f'{a:22s}', 'no job' if s is None else f'most {s[0] * k:4.0f}  outermost {s[1] * k:4.0f}  z {s[2] * k:.0f}..{s[3] * k:.0f}', f'motes to {m * k:.0f}' if m else '')
