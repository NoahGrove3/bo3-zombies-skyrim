"""(Dec 8, Noah's pick: "Build from Skyrim parts") a class weapon assembled from Skyrim's own models (read on his PC by
tools/vanillanif.py, never committed): parts cut, placed, bent to the reference's shape and tinted.

    python3 tools/kitbash.py sickle <a|b|c> <out.npz>     the Herbalist's Sickle's candidates, for their turntables
"""
import sys, pathlib
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from vanillanif import shapes

ROOT = pathlib.Path(__file__).resolve().parent.parent
VAN = ROOT / 'build' / 'vanilla' / 'meshes'


def part(path, name):
    for s in shapes(VAN / path):
        if s['name'] == name: return {k: (v.copy() if hasattr(v, 'copy') else v) for k, v in s.items()}
    raise KeyError(name)


def keep(s, mask_fn):
    """only the triangles whose middle passes"""
    c = s['V'][s['F']].mean(1)
    s['F'] = s['F'][mask_fn(c)]
    return s


def biggest(s):
    """the largest joined piece (by position-welded vertices)"""
    key = {}
    ids = np.array([key.setdefault(tuple(np.round(v, 2)), len(key)) for v in s['V']])
    par = list(range(len(key)))
    def find(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    for f in ids[s['F']]:
        a, b, c = find(f[0]), find(f[1]), find(f[2]); par[b] = a; par[c] = a
    lab = np.array([find(a) for a in ids[s['F'][:, 0]]])
    u, n = np.unique(lab, return_counts=True)
    s['F'] = s['F'][lab == u[n.argmax()]]
    return s


def renormal(s):
    V, F = s['V'], s['F']
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    key = {}
    ids = np.array([key.setdefault(tuple(np.round(v, 3)), len(key)) for v in V])
    # (smooth across welded positions only where the old normals agreed - the model's own hard edges stay hard)
    N = np.zeros_like(V)
    for k in range(3): np.add.at(N, F[:, k], fn)
    l = np.linalg.norm(N, axis=1, keepdims=True); l[l == 0] = 1
    s['N'] = N / l
    return s


def bend(s, C, HW, zs=1.0):
    """a straight blade (long on y, across on x) laid along the curve C (points) with half-widths HW; thinned to the point"""
    V = s['V']; used = np.unique(s['F'])
    y0, y1 = V[used, 1].min(), V[used, 1].max(); xw = np.abs(V[used, 0]).max()
    C = np.array(C, float); HW = np.array(HW, float)
    seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; seg /= seg[-1]
    t = np.clip((V[:, 1] - y0) / (y1 - y0), 0, 1)
    # a smooth curve through the points (Catmull-Rom by arc length)
    fine = np.linspace(0, 1, 400)
    def cr(P, u):
        from numpy import interp
        out = []
        for d in range(P.shape[1] if P.ndim > 1 else 1):
            col = P[:, d] if P.ndim > 1 else P
            # cubic through the knots (numpy only: a least-squares free spline is overkill - piecewise Hermite)
            m = np.gradient(col, seg)
            i = np.clip(np.searchsorted(seg, u) - 1, 0, len(seg) - 2)
            h = seg[i + 1] - seg[i]; w = (u - seg[i]) / h
            h00 = 2 * w**3 - 3 * w**2 + 1; h10 = w**3 - 2 * w**2 + w; h01 = -2 * w**3 + 3 * w**2; h11 = w**3 - w**2
            out.append(h00 * col[i] + h10 * h * m[i] + h01 * col[i + 1] + h11 * h * m[i + 1])
        return np.stack(out, 1) if P.ndim > 1 else out[0]
    P = cr(C, t); P2 = cr(C, np.clip(t + 1e-3, 0, 1)); P1 = cr(C, np.clip(t - 1e-3, 0, 1))
    T = P2 - P1; T /= np.linalg.norm(T, axis=1, keepdims=True)
    Nn = np.stack([T[:, 1], -T[:, 0]], 1)          # (the blade's +x: the curve's right hand)
    hw = cr(HW, t)
    out = V.copy()
    out[:, 0] = P[:, 0] + Nn[:, 0] * (V[:, 0] / xw) * hw
    out[:, 1] = P[:, 1] + Nn[:, 1] * (V[:, 0] / xw) * hw
    out[:, 2] = V[:, 2] * zs * (1 - 0.65 * t**2)
    s['V'] = out
    return renormal(s)


def place(s, scale=1.0, move=(0, 0, 0), rot=0.0, mirror=False, about=(0, 0)):
    V = s['V'].copy()
    if mirror: V[:, 0] = -V[:, 0]; s['F'] = s['F'][:, ::-1]; s['N'] = s['N'] * [-1, 1, 1]
    c, sn = np.cos(np.radians(rot)), np.sin(np.radians(rot))
    x, y = V[:, 0] - about[0], V[:, 1] - about[1]
    V[:, 0], V[:, 1] = (c * x - sn * y) * scale + about[0], (sn * x + c * y) * scale + about[1]; V[:, 2] *= scale
    n = s['N'].copy(); s['N'] = np.stack([c * n[:, 0] - sn * n[:, 1], sn * n[:, 0] + c * n[:, 1], n[:, 2]], 1)
    s['V'] = V + np.array(move, float)
    return s


def turn3(s, R):
    s['V'] = s['V'] @ np.array(R, float).T; s['N'] = s['N'] @ np.array(R, float).T
    return s


# the Herbalist's Sickle's crescent, in the held weapon's side view (the haft upright at x 0, the head at the top, the point out
# to the left and down): its middle line from the head to the point, and its half-width along it (his reference's shape,
# tools/sickle_outline.json)
SICKLE_C = [(-2.2, 28.0), (-6.0, 29.9), (-10.5, 29.9), (-15.5, 28.2), (-19.6, 25.3), (-22.6, 21.5), (-24.6, 17.2), (-25.9, 13.0), (-26.6, 9.6)]
SICKLE_HW = [3.2, 3.3, 3.0, 2.5, 2.1, 1.7, 1.25, 0.75, 0.25]
GLASS = (0.45, 1.0, 0.5)          # (the green glass brought up to acid green)
DARK = (0.34, 0.40, 0.36)
SKULL = (0.20, 0.25, 0.22)        # ("Second skull, darker": dark metal, not bone)         # (the haft and head: near-black green, as his reference)


def crescent(move=(0, 0), scale=1.0, hw=None, cut=0.2):
    b = biggest(part('weapons/glass/glassgreatsword.nif', '1stPersonGlassGreatSword01:1'))
    # (the sword's stepped shoulder by its guard is left off: the sickle's glass runs clean out of the head)
    u = np.unique(b['F']); y0, y1 = b['V'][u, 1].min(), b['V'][u, 1].max()
    b = keep(b, lambda c: c[:, 1] > y0 + cut * (y1 - y0))
    C = (np.array(SICKLE_C) - SICKLE_C[0]) * scale + SICKLE_C[0] + np.array(move)
    b = bend(b, C, np.array(hw if hw is not None else SICKLE_HW) * scale, zs=1.25)
    b['tint'] = GLASS; b['glow'] = 0.10; b['name'] = 'Blade'
    return b


def skull(at, scale=0.2, tint=(0.30, 0.37, 0.33)):
    at = (at[0], at[1], at[2])
    out = []
    for face in (1, -1):
        s = part('clutter/bones/humanskullfullstatic.nif', 'Skull:0')
        # (the skull faces +y in its own model, crown up on z) turned to look out of the head's flat (+z, then -z), crown up (+y)
        s = turn3(s, [[-1, 0, 0], [0, 0, 1], [0, 1, 0]])
        s = renormal(s)
        if face < 0: s = turn3(s, [[-1, 0, 0], [0, 1, 0], [0, 0, -1]])
        s['V'] = s['V'] * scale * [1, 1, 0.55] + [at[0], at[1], face * at[2]]
        s['tint'] = tint; s['name'] = 'Skull'
        out.append(s)
    return out


def sickle(v):
    P = []
    if v == 'a':     # Glass (his pick, Dec 8): the glass war axe's own frame (its horned crest, scaled haft), darkened; its blades gone
        f = part('weapons/glass/glasswaraxe.nif', 'GlassWarAxe:0')
        f = place(f, scale=64 / 50.0, move=(0, -8.9, 0)); f['tint'] = DARK; f['name'] = 'Haft'; P.append(f)
        # ("Second skull, darker") two skulls in dark metal: one in the crest, a smaller one below it on the haft
        P += skull((0, 25.0, 2.7), 0.26, SKULL) + skull((0, 13.4, 2.3), 0.19, SKULL)
        # ("Wider, smoother blade") the crescent broad where it leaves the head's left wing, no shoulder
        P.append(crescent((-3.4, -1.4), 0.95, hw=(4.7, 4.5, 4.1, 3.6, 3.0, 2.4, 1.7, 0.95, 0.25), cut=0.3))
        # ("Bat-wing back spikes") the glass war axe's own back blade, where its frame holds it, in the head's dark metal
        w = part('weapons/glass/glasswaraxe.nif', 'GlassWarAxe:1')
        w = keep(w, lambda c: c[:, 0] > 0.8); w = biggest(w)
        w = place(w, scale=64 / 50.0, move=(0, -8.9, 0)); w = place(w, scale=0.56, move=(1.6, -1.5, 0), about=(3.0, 27.0)); w['tint'] = (0.30, 0.36, 0.33); w['name'] = 'Wing'; P.append(w)
        # ("Longer spear pommel") a straight spear point under the haft's foot: the glass greatsword's own point, darkened
        e = biggest(part('weapons/glass/glassgreatsword.nif', '1stPersonGlassGreatSword01:1'))
        u = np.unique(e['F']); y0, y1 = e['V'][u, 1].min(), e['V'][u, 1].max()
        e = keep(e, lambda c: c[:, 1] > y0 + 0.72 * (y1 - y0))
        u = np.unique(e['F']); base = e['V'][u, 1].min()
        e['V'] = (e['V'] - [0, base, 0]) * [0.62, -0.52, 1.5] + [0, -24.5, 0]; e['F'] = e['F'][:, ::-1]; e = renormal(e)
        e['tint'] = (0.24, 0.33, 0.28); e['name'] = 'Pommel'; P.append(e)
    if v == 'b':     # Daedric: the Daedric war axe, its axe blade cut away - the barbed black head and haft
        f = part('weapons/daedric/daedricwaraxe.nif', 'DaedricWarAxe:0')
        f = place(f, scale=64 / 67.7, move=(0, -9.2, 0)); f['tint'] = (0.8, 0.9, 0.82); f['name'] = 'Haft'
        f = keep(f, lambda c: ~((c[:, 0] < -2.6) & (c[:, 1] > 10.0))); P.append(f)
        P += skull((0.3, 26.6, 1.3), 0.26); P.append(crescent((2.0, -0.6)))
    if v == 'c':     # Ebony: the ebony war axe, its swirl-engraved head and spike
        f = part('weapons/ebony/ebonywaraxe.nif', 'EbonyWarAxe:0')
        f = place(f, scale=64 / 65.9, move=(0, -5.9, 0)); f['tint'] = (0.75, 0.9, 0.8); f['name'] = 'Haft'
        f = keep(f, lambda c: ~((c[:, 0] < -2.2) & (c[:, 1] > 12.0))); P.append(f)
        P += skull((0.3, 27.3, 1.0), 0.25); P.append(crescent((2.2, -0.9)))
    return P


if __name__ == '__main__':
    key, v, out = sys.argv[1:4]
    P = sickle(v)
    np.savez(out, n=len(P), **{f'{k}{i}': (np.array(p[k]) if k != 'tex0' else np.array(p['tex'][0])) for i, p in enumerate(P) for k in ('V', 'N', 'UV', 'F')},
             **{f'tex{i}': np.array(p['tex'][:2]) for i, p in enumerate(P)}, **{f'tint{i}': np.array(p.get('tint', (1, 1, 1))) for i, p in enumerate(P)},
             **{f'glow{i}': np.array(p.get('glow', 0.0)) for i, p in enumerate(P)})
    for p in P: print(p['name'], len(p['F']), np.round(p['V'][np.unique(p['F'])].min(0), 1), np.round(p['V'][np.unique(p['F'])].max(0), 1))
