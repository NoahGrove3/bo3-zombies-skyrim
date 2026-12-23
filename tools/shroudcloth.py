"""shroudcloth.py - the Necromancer's ragged cloak and the torn strips and tabard at the front on real cloth physics (Noah, Dec 22: "Make sure the cloths like robes or capes have physics on all
the class armor sets"), the Doomcaller cloak's way (tools/doomcape.py) and the robe's (tools/robecloth.py): the cloak seven chains under the upper back, the front four chains under the hips.
The same numbers go to FSMP's file (xml()), the meshes and the test on Bullet (tools/capesim2.cpp). `python3 tools/shroudcloth.py` tests it."""
import numpy as np, doomcape as K0
from doomcape import rot, turnat, smooth, MOVES, motion, pose, FPS, I
XMLPATH = 'SKSE\\Plugins\\hdtSkinnedMeshConfigs\\CurseOfAlduin\\NecromancerShroud.xml'
SPINE = 'NPC Spine2 [Spn2]'; HIP = 'NPC Pelvis [Pelv]'; GROUPS = ('Cloak', 'Front'); HID = 'CC_Necro'
halfw = lambda z: I(z, (116, 12), (110, 12.6), (104, 14.6), (98, 15.8), (88, 16.8), (74, 20.), (60, 23.), (50, 25.6), (40, 27.6), (30, 29.4), (20, 30.4), (9, 31)); backy = lambda z: I(z, (116, -11.5), (110, -13.6), (104, -15.6), (98, -16.2), (90, -16.6), (74, -18), (60, -20), (44, -22.4), (30, -24.4), (9, -26.4)); wrap = lambda z: I(z, (110, 7.), (100, 5.6), (80, 5), (9, 5.4))
fhalf = lambda z: I(z, (81, 10.6), (74, 11.6), (60, 12.6), (40, 13.3), (9, 13.8)); fronty = lambda z: I(z, (81, 10.4), (78, 11.2), (74, 12.6), (60, 13.7), (40, 14.2), (9, 14.6)); fwrap = lambda z: I(z, (81, 5.4), (74, 4.6), (60, 4.), (9, 3.4))
C, R, ZT, DZ = 7, 8, 94., 10.; FC, FR, FZT, FDZ = 4, 6, 73., 11.; UC, UF = np.linspace(-.97, .97, C), np.array([-.86, -.30, .30, .86]); COM = -5.; JD = 1500.; PAD = 1.6; INERTIA = (34., 34., 16.)
at = lambda u, z: np.array([halfw(z) * u, backy(z) + wrap(z) * abs(u) ** 2.4, z]); atf = lambda u, z: np.array([fhalf(z) * u, fronty(z) - fwrap(z) * abs(u) ** 2.2, z])
BONES = []
def _yaw(n): return float(np.arctan2(n[0], -n[1]))
def _build():
    for r in range(R):
        for c in range(C): BONES.append(dict(n=f'SHROUD_C{c}_R{r}', p=at(UC[c], ZT - DZ * r), par=(r - 1) * C + c if r else SPINE, m=2.1 - .12 * r, ld=.76 + .015 * r, ad=.93 - .005 * r, lim=(K0.FWD[r], K0.SIDE[r], K0.TWIST[r], K0.BACK[r]), yaw=0., g=1))
    for r in range(FR):
        for c in range(FC): BONES.append(dict(n=f'STRIP_C{c}_R{r}', p=atf(UF[c], FZT - FDZ * r), par=C * R + (r - 1) * FC + c if r else HIP, m=1.3 - .1 * r, ld=.80 + .012 * r, ad=.94 - .005 * r, lim=((0, .006, .010, .012, .014, .016)[r], (.012, .02, .028, .034, .04, .045)[r], (.02, .04, .05, .06, .07, .08)[r], (.20, .23, .21, .15, .13, .12)[r]), yaw=_yaw(np.array([UF[c] * .55, 1.])), g=2))
_build(); NAMES = [b['n'] for b in BONES]; GRID = np.array([b['p'] for b in BONES])
def parents(): return [b['par'] for b in BONES]
rb = lambda r, c: r * C + c
rf = lambda r, c: C * R + r * FC + c
_pr = lambda f, n, m: ([(f(r, c), f(r, c + 1)) for r in range(1, n) for c in range(m - 1)], [q for r in range(1, n) for c in range(m - 1) for q in ((f(r, c), f(r - 1, c + 1)), (f(r, c + 1), f(r - 1, c)))])
LINKS = [((.90, 1.03), _pr(rb, R, C)[0]), ((.82, 1.08), _pr(rb, R, C)[1]), ((.80, 1.05), _pr(rf, FR, FC)[0]), ((.78, 1.08), _pr(rf, FR, FC)[1])]
_limb = K0._limb
BODY = list(K0.BODY); LEGS = [(b, p, r) for b, p, r in K0.BODY if 'Foot' not in b and 'Spine' not in b] + [('NPC Pelvis [Pelv]', (x, 2.4, z), 7.) for z in (74, 67) for x in (-5, 5)]
ARMS = LEGS                                                                    # (the second body, the one the front strips lie against)
def _gw(V, u, us, n, m, zt, dz, f):
    fr = np.clip((zt - V[:, 2]) / dz, 0, n - 1); r0 = np.minimum(fr.astype(int), n - 2); tr = fr - r0; fc = np.interp(u, us, np.arange(m)); c0 = np.minimum(fc.astype(int), m - 2); tc = fc - c0
    return np.stack([f(r0, c0), f(r0, c0 + 1), f(r0 + 1, c0), f(r0 + 1, c0 + 1)], 1), np.stack([(1 - tc) * (1 - tr), tc * (1 - tr), (1 - tc) * tr, tc * tr], 1)
def grid_weights(V): return _gw(V, V[:, 0] / halfw(V[:, 2]), UC, R, C, ZT, DZ, rb)
def cuff_weights(V): return _gw(V, V[:, 0] / fhalf(V[:, 2]), UF, FR, FC, FZT, FDZ, rf)
def cloth(name, V):
    n = name.lower()
    if n == 'cloak': return np.clip((ZT + 7 - V[:, 2]) / 7, 0, 1), *grid_weights(V)
    if n in ('front', 'skirtf'): return np.clip((FZT + 6 - V[:, 2]) / 6, 0, 1), *cuff_weights(V)
def _sheet(f, us, zs): P = np.array([f(a, b) for b in zs for a in us]); nu, nv = len(us), len(zs); a = np.arange(nu * nv).reshape(nv, nu); q = np.stack([a[:-1, :-1], a[1:, :-1], a[1:, 1:], a[:-1, 1:]], -1).reshape(-1, 4); return P, np.vstack([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
def hidden_cloth(): return [(HID + 'Cloak', 1, *_sheet(at, np.linspace(-.92, .92, 13), np.linspace(86, 16, 15))), (HID + 'Front', 2, *_sheet(atf, np.linspace(-.9, .9, 9), np.linspace(70, 18, 11)))]
hidden_shapes = hidden_cloth
def hidden_weights(nm, P): return grid_weights(P) if nm.endswith('Cloak') else cuff_weights(P)
def hidden_body():
    o = {}
    for L, tag in ((BODY, 'B'), (ARMS, 'A')):
        for b, p, r in L:
            V, F, B, _, _ = o.setdefault(f'{HID}{tag}{int(round(r * 10))}', ([], [], [], r, 1 if tag == 'B' else 2)); k = len(V); V += [np.array(p) + d for d in np.array([(.5, 0, -.3), (-.25, .43, -.3), (-.25, -.43, -.3), (0, 0, .5)])]; F += [[k, k + 1, k + 2], [k, k + 1, k + 3], [k + 1, k + 2, k + 3], [k + 2, k, k + 3]]; B += [b] * 4
    return o
kin = lambda: list(dict.fromkeys([SPINE, HIP] + [b['par'] for b in BONES if isinstance(b['par'], str)] + [b for b, _, _ in BODY + ARMS]))
def xml(extra):
    v3 = lambda t, x, y=None, z=None: f'<{t} x="{x:g}" y="{(x if y is None else y):g}" z="{(x if z is None else z):g}"/>'
    com = lambda z: f'<centerOfMassTransform><basis x="0" y="0" z="0" w="1"/><origin x="0" y="0" z="{z:g}"/></centerOfMassTransform>'
    tail = '<friction>0</friction><rollingFriction>0</rollingFriction><restitution>0</restitution><margin-multiplier>1</margin-multiplier></bone-default>'
    o = ['<?xml version="1.0" encoding="UTF-8"?>', '<!-- The Curse of Alduin: the Necromancer\'s shroud (tools/shroudcloth.py) -->', '<system xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:noNamespaceSchemaLocation="definitions.xsd">',
         '  <bone-default><mass>0</mass><inertia x="0" y="0" z="0"/>' + com(0) + '<linearDamping>0</linearDamping><angularDamping>0</angularDamping>' + tail]
    o += [f'  <bone name="{b}"/>' for b in dict.fromkeys(kin() + list(extra))]
    for b in BONES: o += [f'  <bone-default><mass>{b["m"]:.2f}</mass>{v3("inertia", *INERTIA)}{com(COM)}<linearDamping>{b["ld"]:.2f}</linearDamping><angularDamping>{b["ad"]:.2f}</angularDamping>' + tail, f'  <bone name="{b["n"]}"/>']
    for b in BONES:
        i, s, t, u = b['lim']; h = b['yaw'] / 2
        o += ['  <generic-constraint-default>', f'    <frameInA><basis x="0" y="0" z="{np.sin(h):.6f}" w="{np.cos(h):.6f}"/><origin x="0" y="0" z="0"/></frameInA>', '    <useLinearReferenceFrameA>false</useLinearReferenceFrameA>', '    ' + v3('linearLowerLimit', 0), '    ' + v3('linearUpperLimit', 0),
              '    ' + v3('angularLowerLimit', -u, -s, -t), '    ' + v3('angularUpperLimit', i, s, t), '    ' + v3('linearStiffness', 0), '    ' + v3('angularStiffness', 0), '    ' + v3('linearDamping', 0), '    ' + v3('angularDamping', JD),
              '    ' + v3('linearEquilibrium', 0), '    ' + v3('angularEquilibrium', 0), '    ' + v3('linearBounce', 0), '    ' + v3('angularBounce', 0), '  </generic-constraint-default>', f'  <generic-constraint bodyA="{b["n"]}" bodyB="{b["par"] if isinstance(b["par"], str) else NAMES[b["par"]]}"/>']
    for (lo, hi), prs in LINKS:
        o.append(f'  <stiffspring-constraint-default><minDistanceFactor>{lo}</minDistanceFactor><maxDistanceFactor>{hi}</maxDistanceFactor><stiffness>90</stiffness><damping>0.9</damping><equilibrium>0.5</equilibrium></stiffspring-constraint-default>'); o += [f'  <stiffspring-constraint bodyA="{NAMES[a]}" bodyB="{NAMES[b]}"/>' for a, b in prs]
    tag = {1: ('necro_cloak', 'necro_body'), 2: ('necro_front', 'necro_legs')}
    o += [f'  <per-vertex-shape name="{n}"><margin>1</margin><shared>private</shared><tag>{tag[g][0]}</tag><can-collide-with-tag>{tag[g][1]}</can-collide-with-tag></per-vertex-shape>' for n, g, _, _ in hidden_cloth()]
    o += [f'  <per-vertex-shape name="{n}"><margin>{r - .4 + PAD:.2f}</margin><shared>private</shared><tag>{tag[g][1]}</tag><can-collide-with-tag>{tag[g][0]}</can-collide-with-tag></per-vertex-shape>' for n, (_, _, _, r, g) in hidden_body().items()]
    return '\r\n'.join(o + ['</system>', ''])
def simulate(nodes, T=15.):
    import subprocess
    J = {n: np.array(q['g'][10:13]) for n, q in nodes.items()}; par = {n: q['p'] for n, q in nodes.items()}; names = list(J); t, sp, hd, p, ph, up = motion(T); warm = 60; N = len(BONES)
    M = np.stack([pose(names, par, J, *a) for a in zip(t, sp, hd, p, ph, up)]); ix = {n: i for i, n in enumerate(names)}; kb = kin(); fr = np.concatenate([np.repeat(M[:1], warm, 0), M]); H = []
    for nm, g, P, _ in hidden_cloth(): gi, gw = hidden_weights(nm, P); H += list(zip(gi[np.arange(len(P)), gw.argmax(1)], P))
    L = [f'{len(kb)} {N} {sum(len(q) for _, q in LINKS)} {len(BODY + ARMS)} {len(H)} {len(fr)} {1 / FPS:.8f} {COM} {JD} {INERTIA[0]} {INERTIA[1]} {INERTIA[2]}']
    for b in BONES: i, s, tw, u = b['lim']; L.append(' '.join(f'{x:.5f}' for x in [*b['p'], b['par'] if not isinstance(b['par'], str) else -1 - kb.index(b['par']), b['m'], b['ld'], b['ad'], -u, -s, -tw, i, s, tw, b['yaw'], b['g']]))
    L += [f'{a} {b} {l} {h}' for (l, h), q in LINKS for a, b in q]
    L += [f'{kb.index(b)} {q[0]:.4f} {q[1]:.4f} {q[2]:.4f} {r + PAD:.3f} {g}' for b, q, r, g in ((b, np.array(q) - J[b], r, 1 + (k >= len(BODY))) for k, (b, q, r) in enumerate(BODY + ARMS))]; L += [f'{k} ' + ' '.join(f'{x:.4f}' for x in q - GRID[k]) for k, q in H]
    bt = [turnat(np.eye(3), (0, 0, 0)) for _ in kb]
    for m, b in zip(bt, kb): m[:3, 3] = J[b]
    row = lambda m: ' '.join(f'{x:.5f}' for x in m[:3].ravel()); L += [row(m) for m in bt]; Bt = np.stack(bt); L += [row(m) for a in fr for m in a[[ix[b] for b in kb]] @ Bt]
    open('/tmp/shroud.in', 'w').write('\n'.join(L) + '\n'); subprocess.run(['/home/claude/tools/capesim2', '/tmp/shroud.in', '/tmp/shroud.out'], check=True); q = np.fromfile('/tmp/shroud.out', 'f4').reshape(len(fr), N, 3, 4)[warm:].astype(float); G = np.zeros((len(M), N, 4, 4)); G[..., :3, :] = q; G[..., 3, 3] = 1; G[..., :3, 3] -= np.einsum('fgij,gj->fgi', G[..., :3, :3], GRID)
    return dict(t=t, sp=sp, hd=hd, p=p, up=up, names=names, M=M, G=G, J=J)
if __name__ == '__main__':
    import json; S = simulate(json.load(open('../build/doomarmour/skel_m.json'))['nodes']); ix = {n: i for i, n in enumerate(S['names'])}
    for a, b, nm in MOVES:
        i = np.arange(int((a + .6) * FPS), int(b * FPS), 2); o = []
        for hn, g, V, _ in hidden_cloth():
            gi, gw = hidden_weights(hn, V); Vh = np.c_[V, np.ones(len(V))]; pen, who, mv, prev, wd, lo = 99., '', 0., None, [], 99.
            for f in i:
                P = np.einsum('ni,nijk,nk->nj', gw, S['G'][f][gi][..., :3, :], Vh); sp_ = SPINE if g == 1 else HIP; L = P - (S['M'][f, ix[sp_]] @ np.r_[S['J'][sp_], 1])[:3]; mv = mv if prev is None else max(mv, np.abs(L - prev).max()); prev = L; h = S['hd'][f]; q = P - np.r_[S['p'][f], 0]; wd.append(((q @ [np.cos(h), np.sin(h), 0]).max(), (q @ [-np.sin(h), np.cos(h), 0]).max(), (q @ [np.sin(h), -np.cos(h), 0]).max())); lo = min(lo, P[:, 2].min())
                for bn, q, r in (BODY if g == 1 else LEGS): w = S['M'][f, ix[bn]] @ np.r_[q, 1]; d = np.linalg.norm(P - w[:3], axis=1).min() - r; pen, who = (d, (bn, round(f / FPS, 2))) if d < pen else (pen, who)
            wd = np.array(wd).max(0); o.append(f'{hn[8:]}: nearest {pen:5.2f} {who[0][4:16] if who else ""} jump {mv:4.1f} aside {wd[0]:.0f} forward {wd[1]:.0f} back {wd[2]:.0f} low {lo:.0f}')
        print(f'{nm:18s}', ' | '.join(o))
