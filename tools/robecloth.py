"""robecloth.py - robes and wide sleeves on real cloth physics (Noah, Dec 22: "Make sure the cloths like robes or capes have physics on all the class armor sets"),
the Doomcaller cloak's way (tools/doomcape.py) for cloth that goes all the way round: the robe a sheet of bones from one front edge round the back to the other, each
column swinging out from the body and a little in; each cuff a ring of its own under the forearm. The Battle-mage's shapes are read from tools/magearmour.py.
The same numbers go to FSMP's file (xml()), the meshes and the test on Bullet (tools/capesim.cpp). `python3 tools/robecloth.py` tests it."""
import numpy as np, doomcape as K0
from doomcape import rot, turnat, smooth, MOVES, motion, pose, FPS, I
XMLPATH = 'SKSE\\Plugins\\hdtSkinnedMeshConfigs\\CurseOfAlduin\\BattlemageRobe.xml'
SPINE = 'NPC Spine1 [Spn1]'; GROUPS = ('Robe', 'Sleeve'); HID = 'CC_Mage'
C, R, ZT, DZ = 10, 7, 88., 11.; U = np.array([.04, .2, .42, .66, .9]); Q_ = np.r_[-(1 - U), (1 - U)[::-1]]                 # (robe columns by where they stand along the sheet: -1 one front edge, 0 the middle of the back, 1 the other)
SC, SZ = 6, (91., 84.5); COM = -5.; JD = 1500.; PAD = 2.; INERTIA = (34., 34., 16.)
# (a joint turned to face out swings away from the body on its negative side: tried on Bullet, column by column)
OUT, IN, SIDE, TWIST = [.03, .07, .10, .12, .13, .14, .15], [0, .008, .012, .015, .02, .02, .02], [.015, .03, .045, .055, .06, .065, .07], [.02, .05, .07, .08, .09, .10, .11]
FS, FO = .35, 1.1                                                              # (the front flaps: hardly any sideways swing, so none can slip round behind a leg; more forward, over a raised knee)
_r = {}
def ring():
    """the robe's sheet without its folds: heights, points [z, NU, 3], and where along it each point stands (-1..1)"""
    if not _r: import magearmour as M; z = np.arange(112, 14, -1.); _r['z'] = z; _r['P'] = M.robe_at(z); _r['q'] = np.linspace(-1, 1, M.NU)
    return _r['z'], _r['P'], _r['q']
def at(q, z):
    zz, P, qq = ring(); k = int(np.argmin(np.abs(zz - z))); return np.array([np.interp(q, qq, P[k, :, c]) for c in range(3)])
def sl(z):
    import magearmour as M; S = np.array(M.SL)[::-1]; return [np.interp(z, S[:, 0], S[:, c]) for c in (1, 2, 3, 4)]
BONES = []                                                                    # name, place, parent (a cloth bone's number, or a bone's name), mass, linear and angular damping, limits (in, side, twist, out), yaw, group
def _yaw(n): return float(np.arctan2(n[0], -n[1]))
def _build():
    for r in range(R):
        for c in range(C):
            p = at(Q_[c], ZT - DZ * r); d = at(min(Q_[c] + .03, 1), ZT - DZ * r) - at(max(Q_[c] - .03, -1), ZT - DZ * r); n = np.array([d[1], -d[0]]); n = n if n @ (p[:2] - [0, -4]) > 0 else -n
            BONES.append(dict(n=f'ROBE_C{c}_R{r}', p=p, par=(r - 1) * C + c if r else SPINE, m=1.5 - .1 * r, ld=.80 + .012 * r, ad=.94 - .005 * r, lim=(IN[r], SIDE[r] * (FS if n[1] / np.hypot(*n) > .2 else 1), TWIST[r] * (FS if n[1] / np.hypot(*n) > .2 else 1), OUT[r] * (1 + FO * (n[1] / np.hypot(*n) > .2) * (r in (1, 2, 3)))), yaw=_yaw(n), g=1))
    for S, k in (('R', 1), ('L', -1)):
        b0 = len(BONES)
        for r, z in enumerate(SZ):
            xc, a, b, yc = sl(z)
            for c in range(SC): t = 2 * np.pi * c / SC; BONES.append(dict(n=f'CUFF_{S}_C{c}_R{r}', p=np.array([k * (xc + a * np.sin(t)), yc + b * np.cos(t), z]), par=b0 + c if r else f'NPC {S} Forearm [{S}Lar]', m=.5, ld=.82, ad=.93, lim=(.16, .06, .08, .22) if r else (.10, .05, .05, .14), yaw=_yaw(np.array([k * np.sin(t), np.cos(t)])), g=2))
_build(); NAMES = [b['n'] for b in BONES]; GRID = np.array([b['p'] for b in BONES])
def parents(): return [b['par'] for b in BONES]
rb = lambda r, c: r * C + c
LINKS = [((.93, 1.04), [(rb(r, c), rb(r, c + 1)) for r in range(1, R) for c in range(C - 1)]), ((.84, 1.08), [q for r in range(1, R) for c in range(C - 1) for q in ((rb(r, c), rb(r - 1, c + 1)), (rb(r, c + 1), rb(r - 1, c)))]),
         ((.55, 1.06), [(C * R + 2 * SC * s + SC + c, C * R + 2 * SC * s + SC + (c + 1) % SC) for s in (0, 1) for c in range(SC)])]
_limb = K0._limb
BODY = [(b, p, r) for b, p, r in K0.BODY if 'Foot' not in b] + [('NPC Spine1 [Spn1]', (x, 2.6, z), 6.2) for z in (84,) for x in (-4.5, 4.5)] + [('NPC Pelvis [Pelv]', (x, 1.8, z), 6.6) for z in (74, 67) for x in (-5, 5)]
ARMS = [q for S, k in (('R', 1), ('L', -1)) for q in _limb(S, f'Forearm [{S}Lar]', (20.4 * k, -5., 90), (25.6 * k, -2.6, 73), 5, 3.6, 2.9)]
def stand(V):
    """where along the robe's sheet each point stands (-1..1)"""
    zz, P, qq = ring(); k = np.clip(np.round(zz[0] - V[:, 2]).astype(int), 0, len(zz) - 1); o = np.zeros(len(V))
    for j in np.unique(k): i = np.nonzero(k == j)[0]; d = ((V[i, None, :2] - P[j][None, :, :2]) ** 2).sum(2); o[i] = qq[d.argmin(1)]
    return o
def grid_weights(V):
    fr = np.clip((ZT - V[:, 2]) / DZ, 0, R - 1); r0 = np.minimum(fr.astype(int), R - 2); tr = fr - r0; fc = np.interp(stand(V), Q_, np.arange(C)); c0 = np.minimum(fc.astype(int), C - 2); tc = fc - c0
    return np.stack([rb(r0, c0), rb(r0, c0 + 1), rb(r0 + 1, c0), rb(r0 + 1, c0 + 1)], 1), np.stack([(1 - tc) * (1 - tr), tc * (1 - tr), (1 - tc) * tr, tc * tr], 1)
def cuff_weights(V):
    z = V[:, 2]; s = (V[:, 0] < 0).astype(int); xc, a, b, yc = sl(np.clip(z, 79, 113)); t = np.arctan2((np.abs(V[:, 0]) - xc) / a, (V[:, 1] - yc) / b) % (2 * np.pi); f = t / (2 * np.pi) * SC; c0 = f.astype(int) % SC; tc = f - np.floor(f); tr = np.clip((SZ[0] - z) / (SZ[0] - SZ[1]), 0, 1); o = C * R + 2 * SC * s; c1 = (c0 + 1) % SC
    return np.stack([o + c0, o + c1, o + SC + c0, o + SC + c1], 1), np.stack([(1 - tc) * (1 - tr), tc * (1 - tr), (1 - tc) * tr, tc * tr], 1)
def cloth(name, V):
    """a shape's (or a piece's) share on the cloth -> None, or (share, bones, weights)"""
    n = name.lower().replace('_r', '')
    if n == 'robe': return np.clip((ZT + 8 - V[:, 2]) / 8, 0, 1), *grid_weights(V)
    if n == 'sleeve': return np.clip((SZ[0] + 4 - V[:, 2]) / 6, 0, 1), *cuff_weights(V)
def hidden_cloth():
    """what of the cloth touches the body: few points -> [(name, group, points, triangles)]"""
    q = np.linspace(-.96, .96, 19); z = np.linspace(80, 21, 11); P = np.array([at(a, b) for b in z for a in q]); nu, nv = len(q), len(z); a = np.arange(nu * nv).reshape(nv, nu); f = np.stack([a[:-1, :-1], a[1:, :-1], a[1:, 1:], a[:-1, 1:]], -1).reshape(-1, 4); o = [(HID + 'Robe', 1, P, np.vstack([f[:, [0, 1, 2]], f[:, [0, 2, 3]]]))]; V, F = [], []
    for k in (1, -1):
        b = len(V)
        for z in (86., 82., 79.):
            xc, a_, b_, yc = sl(z); V += [(k * (xc + a_ * np.sin(t)), yc + b_ * np.cos(t), z) for t in np.arange(8) * np.pi / 4]
        for i in range(2):
            for c in range(8): p, q_ = b + i * 8 + c, b + i * 8 + (c + 1) % 8; F += [[p, p + 8, q_ + 8], [p, q_ + 8, q_]]
    return o + [(HID + 'Cuff', 2, np.array(V), np.array(F))]
hidden_shapes = hidden_cloth
def hidden_weights(nm, P): return grid_weights(P) if nm.endswith('Robe') else cuff_weights(P)
def hidden_body():
    o = {}
    for L, tag in ((BODY, 'B'), (ARMS, 'A')):
        for b, p, r in L:
            V, F, B, _, _ = o.setdefault(f'{HID}{tag}{int(round(r * 10))}', ([], [], [], r, 1 if tag == 'B' else 2)); k = len(V); V += [np.array(p) + d for d in np.array([(.5, 0, -.3), (-.25, .43, -.3), (-.25, -.43, -.3), (0, 0, .5)])]; F += [[k, k + 1, k + 2], [k, k + 1, k + 3], [k + 1, k + 2, k + 3], [k + 2, k, k + 3]]; B += [b] * 4
    return o
kin = lambda: list(dict.fromkeys([SPINE] + [b['par'] for b in BONES if isinstance(b['par'], str)] + [b for b, _, _ in BODY + ARMS]))
def xml(extra):
    v3 = lambda t, x, y=None, z=None: f'<{t} x="{x:g}" y="{(x if y is None else y):g}" z="{(x if z is None else z):g}"/>'
    com = lambda z: f'<centerOfMassTransform><basis x="0" y="0" z="0" w="1"/><origin x="0" y="0" z="{z:g}"/></centerOfMassTransform>'
    tail = '<friction>0</friction><rollingFriction>0</rollingFriction><restitution>0</restitution><margin-multiplier>1</margin-multiplier></bone-default>'
    o = ['<?xml version="1.0" encoding="UTF-8"?>', '<!-- The Curse of Alduin: the Battle-mage\'s robe and cuffs (tools/robecloth.py) -->', '<system xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:noNamespaceSchemaLocation="definitions.xsd">',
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
    tag = {1: ('mage_robe', 'mage_body'), 2: ('mage_cuff', 'mage_arm')}
    o += [f'  <per-vertex-shape name="{n}"><margin>1</margin><shared>private</shared><tag>{tag[g][0]}</tag><can-collide-with-tag>{tag[g][1]}</can-collide-with-tag></per-vertex-shape>' for n, g, _, _ in hidden_cloth()]
    o += [f'  <per-vertex-shape name="{n}"><margin>{r - .4 + PAD * (g == 1):.2f}</margin><shared>private</shared><tag>{tag[g][1]}</tag><can-collide-with-tag>{tag[g][0]}</can-collide-with-tag></per-vertex-shape>' for n, (_, _, _, r, g) in hidden_body().items()]
    return '\r\n'.join(o + ['</system>', ''])
def simulate(nodes, T=15.):
    import subprocess
    J = {n: np.array(q['g'][10:13]) for n, q in nodes.items()}; par = {n: q['p'] for n, q in nodes.items()}; names = list(J); t, sp, hd, p, ph, up = motion(T); warm = 60; N = len(BONES)
    M = np.stack([pose(names, par, J, *a) for a in zip(t, sp, hd, p, ph, up)]); ix = {n: i for i, n in enumerate(names)}; kb = kin(); fr = np.concatenate([np.repeat(M[:1], warm, 0), M]); H = []
    for nm, g, P, _ in hidden_cloth(): gi, gw = hidden_weights(nm, P); H += list(zip(gi[np.arange(len(P)), gw.argmax(1)], P))
    L = [f'{len(kb)} {N} {sum(len(q) for _, q in LINKS)} {len(BODY + ARMS)} {len(H)} {len(fr)} {1 / FPS:.8f} {COM} {JD} {INERTIA[0]} {INERTIA[1]} {INERTIA[2]}']
    for b in BONES: i, s, tw, u = b['lim']; L.append(' '.join(f'{x:.5f}' for x in [*b['p'], b['par'] if not isinstance(b['par'], str) else -1 - kb.index(b['par']), b['m'], b['ld'], b['ad'], -u, -s, -tw, i, s, tw, b['yaw'], b['g']]))
    L += [f'{a} {b} {l} {h}' for (l, h), q in LINKS for a, b in q]
    L += [f'{kb.index(b)} {q[0]:.4f} {q[1]:.4f} {q[2]:.4f} {r + PAD * (g == 1):.3f} {g}' for b, q, r, g in ((b, np.array(q) - J[b], r, 1 + (k >= len(BODY))) for k, (b, q, r) in enumerate(BODY + ARMS))]; L += [f'{k} ' + ' '.join(f'{x:.4f}' for x in q - GRID[k]) for k, q in H]
    bt = [turnat(np.eye(3), (0, 0, 0)) for _ in kb]
    for m, b in zip(bt, kb): m[:3, 3] = J[b]
    row = lambda m: ' '.join(f'{x:.5f}' for x in m[:3].ravel()); L += [row(m) for m in bt]; Bt = np.stack(bt); L += [row(m) for a in fr for m in a[[ix[b] for b in kb]] @ Bt]
    open('/tmp/robe.in', 'w').write('\n'.join(L) + '\n'); subprocess.run(['/home/claude/tools/capesim2', '/tmp/robe.in', '/tmp/robe.out'], check=True); q = np.fromfile('/tmp/robe.out', 'f4').reshape(len(fr), N, 3, 4)[warm:].astype(float); G = np.zeros((len(M), N, 4, 4)); G[..., :3, :] = q; G[..., 3, 3] = 1; G[..., :3, 3] -= np.einsum('fgij,gj->fgi', G[..., :3, :3], GRID)
    return dict(t=t, sp=sp, hd=hd, p=p, up=up, names=names, M=M, G=G, J=J)
if __name__ == '__main__':
    import json; S = simulate(json.load(open('../build/doomarmour/skel_m.json'))['nodes']); ix = {n: i for i, n in enumerate(S['names'])}
    f = int(11.2 * FPS); h = S['hd'][f]; Rz = rot('z', -h); P = np.einsum('gij,gj->gi', S['G'][f][:, :3, :3], GRID) + S['G'][f][:, :3, 3] - np.r_[S['p'][f], 0]; print('after the stop, off its rest place:', np.linalg.norm(P @ Rz.T - GRID, axis=1)[:C * R].reshape(R, C).round(0).astype(int).tolist()); print('faces', [round(np.degrees(b['yaw'])) for b in BONES[:C]])
    for a, b, nm in MOVES:
        i = np.arange(int((a + .6) * FPS), int(b * FPS), 2); o = []
        for hn, g, V, _ in hidden_cloth():
            gi, gw = hidden_weights(hn, V); Vh = np.c_[V, np.ones(len(V))]; pen, who, mv, prev = 99., '', 0., None
            for f in i:
                P = np.einsum('ni,nijk,nk->nj', gw, S['G'][f][gi][..., :3, :], Vh); L = P - (S['M'][f, ix[SPINE]] @ np.r_[S['J'][SPINE], 1])[:3]; mv = mv if prev is None else max(mv, np.abs(L - prev).max()); prev = L
                for bn, q, r in (BODY if g == 1 else ARMS): w = S['M'][f, ix[bn]] @ np.r_[q, 1]; d = np.linalg.norm(P - w[:3], axis=1).min() - r; pen, who = (d, (bn, round(f / FPS, 2))) if d < pen else (pen, who)
            if g == 1: h = S['hd'][f]; low = P[:, 2].min(); hem = P[-19:] - np.r_[S['p'][f], 0]; w_ = hem @ [np.cos(h), np.sin(h), 0]; dp = hem @ [np.sin(h), -np.cos(h), 0]
            o.append(f'{hn[7:]}: nearest {pen:5.2f} {who[0][4:16] if who else ""} jump {mv:4.1f}')
        print(f'{nm:18s}', ' | '.join(o), f'| hem {w_.min():.0f}..{w_.max():.0f} wide, {dp.min():.0f}..{dp.max():.0f} deep, lowest {low:.0f}')
