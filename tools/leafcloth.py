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
BONES = []; LINKS_ = [[], []]; o0 = 0
for p in PAN:
    m = len(p['us']); p['o'] = o0; p['r'] = lambda r, c, o=o0, m=m: o + r * m + c
    for r in range(p['n']):
        for c in range(m): BONES.append(dict(n=f"LEAF_{p['k'].upper()}_C{c}_R{r}", p=p['f'](p['us'][c], p['zt'] - p['dz'] * r).astype(float), par=o0 + (r - 1) * m + c if r else HIP, m=1.3 - .1 * r, ld=.80 + .012 * r, ad=.94 - .005 * r, lim=((0, .006, .010, .012, .014)[r], (.012, .02, .028, .034, .04)[r], (.02, .04, .05, .06, .07)[r], (.20, .23, .21, .15, .13)[r]), yaw=p['yaw'](p['us'][c]), g=p['g']))
    for r in range(1, p['n']):
        for c in range(m - 1):
            if p['k'] == 'Back' and c == 2 and r > 1: continue                  # (split up the middle)
            LINKS_[0].append((p['r'](r, c), p['r'](r, c + 1))); LINKS_[1] += [(p['r'](r, c), p['r'](r - 1, c + 1)), (p['r'](r, c + 1), p['r'](r - 1, c))]
    o0 += p['n'] * m
NAMES = [b['n'] for b in BONES]; GRID = np.array([b['p'] for b in BONES]); GROUPS = ('Front', 'Back', 'Side', 'SideR'); HID = 'CC_Leaf'; XMLPATH = 'SKSE\\Plugins\\hdtSkinnedMeshConfigs\\CurseOfAlduin\\AlchemistLeaf.xml'
LINKS = [((.86, 1.03), LINKS_[0]), ((.80, 1.08), LINKS_[1])]; BODY = list(B.LEGS); ARMS = list(B.LEGS)
def _w(p, V):
    z = V[:, 2]; u = V[:, 0] / fhalf(z) if p['k'] == 'Front' else V[:, 0] / bhalf(z) if p['k'] == 'Back' else (V[:, 1] - smid(z)) / shalf(z); m = len(p['us']); i, w = B._gw(V, np.clip(u, p['us'][0], p['us'][-1]), p['us'], p['n'], m, p['zt'], p['dz'], p['r'])
    if p['k'] == 'Back':                                                     # (below the split each half hangs on its own chains)
        lo = z < 47.5; mid = (u > p['us'][2]) & (u < p['us'][3]) & lo; i, w = i.copy(), w.copy(); rt = u > .033
        for a, b in ((0, 1), (2, 3)): s = w[:, a] + w[:, b]; w[:, a] = np.where(mid, np.where(rt, 0, s), w[:, a]); w[:, b] = np.where(mid, np.where(rt, s, 0), w[:, b])
    return i, w
by = {p['k']: p for p in PAN}
def cloth(name, V): p = by[name]; return np.clip((p['zt'] + 5 - V[:, 2]) / 5, 0, 1), *_w(p, V)
def hidden_cloth():
    o = []
    for p in PAN: us = np.linspace(-.92, .92, 9 if p['n'] == 5 else 7); zs = np.linspace(*p['zs'], 10 if p['n'] == 5 else 6); o.append((HID + p['k'], p['g'], *B._sheet(lambda a, b, f=p['f']: f(a, b).astype(float), us, zs)))
    return o
def hidden_weights(nm, P): return _w(by[nm[len(HID):]], P)
for k in ('BONES', 'NAMES', 'GRID', 'GROUPS', 'HID', 'XMLPATH', 'LINKS', 'BODY', 'ARMS', 'cloth', 'hidden_cloth', 'hidden_weights'): setattr(B, k, globals()[k])
def xml(extra): return B.xml(extra).replace("the Necromancer's shroud (tools/shroudcloth.py)", "the Alchemist's cloths (tools/leafcloth.py)").replace('necro_', 'leaf_')
hidden_shapes, parents, kin, hidden_body, simulate = B.hidden_shapes, B.parents, B.kin, B.hidden_body, B.simulate; MOVES, FPS = B.MOVES, B.FPS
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
