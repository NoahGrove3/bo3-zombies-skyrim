"""leafcloth.py - the Alchemist's embroidered cloths on real cloth physics (Noah, Dec 22: "Make sure the cloths like robes or capes have physics on all the class armor sets"): the front one, the split
one behind and one at each hip, every column a chain under the hips; tools/shroudcloth.py's machinery with this set's own chains. `python3 tools/leafcloth.py` tests it on Bullet."""
import importlib.util, pathlib, sys, numpy as np, doomcape as K0
_s = importlib.util.spec_from_file_location('leafcloth_base', pathlib.Path(__file__).with_name('shroudcloth.py')); B = importlib.util.module_from_spec(_s); _s.loader.exec_module(B)
I = K0.I; HIP = B.HIP
fhalf = lambda z: I(z, (81, 7.6), (74, 7.9), (60, 8.3), (40, 8.7), (14, 9.)); fronty = lambda z: I(z, (81, 11.6), (77, 12.4), (70, 13.), (60, 13.5), (40, 13.9), (14, 14.3)); fwrap = lambda z: I(z, (81, 1.6), (60, 1.3), (14, 1.2))
bhalf = lambda z: I(z, (81, 8.), (74, 8.6), (60, 9.5), (40, 10.4), (14, 10.9)); backy = lambda z: I(z, (81, -10.4), (77, -11.6), (70, -13.), (60, -14.4), (40, -15.8), (14, -17)); bwrap = lambda z: I(z, (81, 1.8), (60, 1.5), (14, 1.4))
sout = lambda z: I(z, (81, 12.6), (76, 14.), (70, 15.4), (60, 18.4), (50, 20.4), (36, 22.8)); smid = lambda z: I(z, (81, -.4), (60, -.6), (36, -1.2)); shalf = lambda z: I(z, (81, 6.), (70, 6.8), (60, 7.4), (45, 8.), (36, 8.3)); swrap = lambda z: I(z, (81, 1.8), (60, 1.7), (36, 1.5))
atf = lambda u, z: np.stack(np.broadcast_arrays(fhalf(z) * u, fronty(z) - fwrap(z) * np.abs(u) ** 2.2, z), -1)
atb = lambda u, z: np.stack(np.broadcast_arrays(bhalf(z) * u, backy(z) + bwrap(z) * np.abs(u) ** 2.2, z), -1)
ats = lambda u, z: np.stack(np.broadcast_arrays(sout(z) - swrap(z) * np.abs(u) ** 2.2, smid(z) + shalf(z) * u, z), -1)
atl = lambda u, z: ats(u, z) * [-1, 1, 1]
PAN = [dict(k='Front', f=atf, us=np.array([-.86, -.30, .30, .86]), n=5, zt=73., dz=12., g=2, yaw=lambda u: B._yaw(np.array([u * .2, 1.])), zs=(70, 20)), dict(k='Back', f=atb, us=np.array([-.90, -.50, -.10, .10, .50, .90]), n=5, zt=73., dz=12., g=1, yaw=lambda u: 0., zs=(70, 20)),
       dict(k='Side', f=ats, us=np.array([-.85, 0, .85]), n=4, zt=73., dz=10., g=1, yaw=lambda u: B._yaw(np.array([1., 0.])), zs=(68, 42)), dict(k='SideR', f=atl, us=np.array([-.85, 0, .85]), n=4, zt=73., dz=10., g=1, yaw=lambda u: B._yaw(np.array([-1., 0.])), zs=(68, 42))]
# (Dec 23: "make sure all of the clothing parts that would make sense to have real physics") the torn shawl: hung round the right shoulder and across the back, its own short chains
_TA = np.array([.03, .75, 1.35, 1.75, 2.30, 2.95, 3.55, 4.10]); _TT = np.array([(6.4, 9.6, 107.6), (10.6, 8.6, 109.), (15.2, 4.4, 110.8), (17.2, -3., 111.6), (15.4, -10., 110.8), (9., -13.4, 109.8), (0, -14.2, 109.2), (-8.6, -13., 108.2)]); _TB = np.array([(8.6, 11.6, 103.4), (15., 11.2, 100.4), (22., 6.4, 97.), (25.6, -3.4, 94.4), (24., -13., 94.4), (14.4, -17.6, 95.4), (3.4, -16.8, 97.6), (-9., -14.2, 102.6)])
_ang = lambda V: (lambda a: np.where(a < -.7, a + 2 * np.pi, a))(np.arctan2(V[..., 0] - 6, V[..., 1] + 3)); _ta = _ang(_TB)
_cu = lambda T, a: np.stack([np.interp(a, _ta, T[:, c]) for c in range(3)], -1)
def shp(a, v): T, Bt = _cu(_TT, a), _cu(_TB, a); M = np.concatenate([Bt[..., :2] * .97 + T[..., :2] * .03, T[..., 2:] - 1.4], -1); v = np.asarray(v, float)[..., None]; return (1 - v) ** 2 * T + 2 * v * (1 - v) * M + v ** 2 * Bt
SA = np.array([.12, .62, 1.08, 1.52, 1.98, 2.50, 3.10, 3.70]); SV = np.array([.42, .68, .94]); SPAR = ['NPC Spine2 [Spn2]'] * 2 + ['NPC R UpperArm [RUar]'] * 3 + ['NPC Spine2 [Spn2]'] * 3
PAN.append(dict(k='Shawl', us=SA, n=3))
BONES = []; LINKS_ = [[], []]; LS = []; o0 = 0
for p in PAN:
    m = len(p['us']); p['o'] = o0; p['r'] = lambda r, c, o=o0, m=m: o + r * m + c
    if p['k'] == 'Shawl':
        for r in range(3):
            for c in range(m): BONES.append(dict(n=f'LEAF_SHAWL_C{c}_R{r}', p=shp(SA[c], SV[r]).astype(float), par=o0 + (r - 1) * m + c if r else SPAR[c], m=.7 - .1 * r, ld=.82 + .02 * r, ad=.94, lim=((0, .015, .03)[r], (.03, .05, .07)[r], (.03, .05, .06)[r], (.16, .26, .30)[r]), yaw=B._yaw(np.array([np.sin(SA[c]), np.cos(SA[c])])), g=3))
            LS += [(o0 + r * m + c, o0 + r * m + c + 1) for c in range(m - 1)] if r else []
        o0 += 3 * m; continue
    for r in range(p['n']):
        for c in range(m): BONES.append(dict(n=f"LEAF_{p['k'].upper()}_C{c}_R{r}", p=p['f'](p['us'][c], p['zt'] - p['dz'] * r).astype(float), par=o0 + (r - 1) * m + c if r else HIP, m=1.3 - .1 * r, ld=.80 + .012 * r, ad=.94 - .005 * r, lim=((0, .006, .010, .012, .014)[r], (.012, .02, .028, .034, .04)[r], (.02, .04, .05, .06, .07)[r], (.20, .23, .21, .15, .13)[r]), yaw=p['yaw'](p['us'][c]), g=p['g']))
    for r in range(1, p['n']):
        for c in range(m - 1):
            if p['k'] == 'Back' and c == 2 and r > 1: continue                  # (split up the middle)
            LINKS_[0].append((p['r'](r, c), p['r'](r, c + 1))); LINKS_[1] += [(p['r'](r, c), p['r'](r - 1, c + 1)), (p['r'](r, c + 1), p['r'](r - 1, c))]
    o0 += p['n'] * m
NAMES = [b['n'] for b in BONES]; GRID = np.array([b['p'] for b in BONES]); GROUPS = ('Front', 'Back', 'Side', 'SideR', 'Quilt', 'Shawl'); HID = 'CC_Leaf'; XMLPATH = 'SKSE\\Plugins\\hdtSkinnedMeshConfigs\\CurseOfAlduin\\AlchemistLeaf.xml'
LINKS = [((.86, 1.03), LINKS_[0]), ((.80, 1.08), LINKS_[1]), ((.55, 1.45), LS)]; BODY = list(B.LEGS); ARMS = list(B.LEGS)
def _w(p, V):
    z = V[:, 2]; u = V[:, 0] / fhalf(z) if p['k'] == 'Front' else V[:, 0] / bhalf(z) if p['k'] == 'Back' else (V[:, 1] - smid(z)) / shalf(z); m = len(p['us']); i, w = B._gw(V, np.clip(u, p['us'][0], p['us'][-1]), p['us'], p['n'], m, p['zt'], p['dz'], p['r'])
    if p['k'] == 'Back':                                                     # (below the split each half hangs on its own chains)
        lo = z < 47.5; mid = (u > p['us'][2]) & (u < p['us'][3]) & lo; i, w = i.copy(), w.copy(); rt = u > .033
        for a, b in ((0, 1), (2, 3)): s = w[:, a] + w[:, b]; w[:, a] = np.where(mid, np.where(rt, 0, s), w[:, a]); w[:, b] = np.where(mid, np.where(rt, s, 0), w[:, b])
    return i, w
by = {p['k']: p for p in PAN}
# (the quilted skirt under them hangs on the same chains, taken round the hips: every column of the four cloths in one ring)
_ring = sorted([(float(np.arctan2(*p['f'](u, 60.)[:2])), p, c) for p in PAN if p['k'] != 'Shawl' for c, u in enumerate(p['us'])], key=lambda q: q[0]); _rt = np.array([q[0] for q in _ring])
def _quilt(V):
    a = np.arctan2(V[:, 0], V[:, 1]); n = len(_ring); e = np.r_[_rt[-1] - 2 * np.pi, _rt, _rt[0] + 2 * np.pi]; k = np.clip(np.searchsorted(e, a) - 1, 0, n); t = (a - e[k]) / (e[k + 1] - e[k]); t = t * t * (3 - 2 * t); I_, W_ = np.zeros((len(V), 4), int), np.zeros((len(V), 4))
    for j, (c, w) in enumerate((((k - 1) % n, 1 - t), (k % n, t))):
        for q, (_, p, col) in enumerate(_ring): m = c == q; r = np.clip((p['zt'] - V[m, 2]) / p['dz'], 0, p['n'] - 1.001); r0 = r.astype(int); I_[m, j * 2], I_[m, j * 2 + 1] = p['r'](r0, col), p['r'](r0 + 1, col); W_[m, j * 2], W_[m, j * 2 + 1] = w[m] * (1 - (r - r0)), w[m] * (r - r0)
    return I_, W_
def lap(V):
    """(how much of the quilted skirt lies over a thigh, and is carried by it - or the knee comes through at a run)"""
    a = np.abs(np.degrees(np.arctan2(V[:, 0], V[:, 1]))); q = np.clip(a / 16, 0, 1) * np.clip((112 - a) / 38, 0, 1); return q * q * (3 - 2 * q)
def _shawl(V):
    a = _ang(V); T, Bt = _cu(_TT, a), _cu(_TB, a); s = np.clip((T[:, 2] - V[:, 2]) / (T[:, 2] - Bt[:, 2]), 0, 1); v = np.interp(s, *(lambda q: (2 * q * (1 - q) * 1.4 / 11 + q ** 2, q))(np.linspace(0, 1, 40))); f = np.clip((v - SV[0]) / (SV[1] - SV[0]), 0, 1.999); r = f.astype(int); c = np.clip(np.interp(a, SA, np.arange(len(SA))), 0, len(SA) - 1.001); c0 = c.astype(int); tr, tc = f - r, c - c0; q = by['Shawl']['o'] + r * len(SA) + c0
    return np.clip((v - .30) / .28, 0, 1), np.stack([q, q + 1, q + len(SA), q + len(SA) + 1], 1), np.stack([(1 - tc) * (1 - tr), tc * (1 - tr), (1 - tc) * tr, tc * tr], 1)
_NM = dict(cloakb='Back', skirtf='Front', sidec='Side', sidec_r='SideR', gamb='Quilt', shawl='Shawl')
def cloth(name, V):
    name = _NM.get(name, name)
    if name == 'Quilt': return np.clip((77 - V[:, 2]) / 9, 0, 1) * (1 - lap(V)), *_quilt(V)
    if name == 'Shawl': return _shawl(V)
    if name not in by: return None
    p = by[name]; return np.clip((p['zt'] + 5 - V[:, 2]) / 5, 0, 1), *_w(p, V)
def hidden_cloth():
    o = []
    for p in PAN[:4]: us = np.linspace(-.92, .92, 9 if p['n'] == 5 else 7); zs = np.linspace(*p['zs'], 10 if p['n'] == 5 else 6); o.append((HID + p['k'], p['g'], *B._sheet(lambda a, b, f=p['f']: f(a, b).astype(float), us, zs)))
    return o
def hidden_weights(nm, P): return _w(by[nm[len(HID):]], P)
for k in ('BONES', 'NAMES', 'GRID', 'GROUPS', 'HID', 'XMLPATH', 'LINKS', 'BODY', 'ARMS', 'cloth', 'hidden_cloth', 'hidden_weights'): setattr(B, k, globals()[k])
def xml(extra): return B.xml(extra).replace("the Necromancer's shroud (tools/shroudcloth.py)", "the Alchemist's cloths (tools/leafcloth.py)").replace('necro_', 'leaf_')
hidden_shapes = hidden_cloth; parents, kin, hidden_body, simulate = B.parents, B.kin, B.hidden_body, B.simulate; MOVES, FPS = B.MOVES, B.FPS
if __name__ == '__main__':
    import json; S = simulate(json.load(open(pathlib.Path(__file__).parent.parent / 'build/doomarmour/skel_m.json'))['nodes']); ix = {n: i for i, n in enumerate(S['names'])}
    for a, b, nm in MOVES:
        i = np.arange(int((a + .6) * FPS), int(b * FPS), 2); o = []
        for hn, g, V, _ in hidden_cloth():
            gi, gw = hidden_weights(hn, V); Vh = np.c_[V, np.ones(len(V))]; pen, mv, prev, far = 99., 0., None, 0.
            for f in i:
                P = np.einsum('ni,nijk,nk->nj', gw, S['G'][f][gi][..., :3, :], Vh); hp = (S['M'][f, ix[HIP]] @ np.r_[S['J'][HIP], 1])[:3]; L = P - hp; mv = mv if prev is None else max(mv, np.abs(L - prev).max()); prev = L; far = max(far, np.hypot(L[:, 0], L[:, 1]).max())
                for bn, q, r in BODY: w = S['M'][f, ix[bn]] @ np.r_[q, 1]; pen = min(pen, np.linalg.norm(P - w[:3], axis=1).min() - r)
            o.append(f'{hn[7:]}: near {pen:5.2f} jump {mv:4.1f} out {far:.0f}')
        print(f'{nm:18s}', ' | '.join(o))
