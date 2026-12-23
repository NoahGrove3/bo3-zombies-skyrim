"""doomcape.py - the Doomcaller's cloak on real cloth physics (Noah, Dec 22: "make the cape on the doomcaller armor have real physics when the player is
moving around"). Its hanging part is laid on a grid of bones (CAPE_C<c>_R<r>, each column a chain under the upper back) that FSMP swings; hidden shapes on the
back, hips, legs and feet keep it out of the body. The same numbers go to three places: the physics file FSMP reads (xml()), the meshes' bones and weights
(tools/doomarmour.py nif), and a test on the Bullet engine FSMP itself runs on (tools/capesim.cpp, `python3 tools/doomcape.py sim`), so what is seen in the
preview is what the file says. Without FSMP the plugin wears the plain meshes (Skyrim's skirt bones), so it is no new requirement."""
import numpy as np
C, R = 7, 8
ZT, DZ = 94., 10.
XMLPATH = 'SKSE\\Plugins\\hdtSkinnedMeshConfigs\\CurseOfAlduin\\DoomcallerCloak.xml'
SPINE = 'NPC Spine2 [Spn2]'
I = lambda z, *k: np.interp(z, *zip(*sorted(k)))
halfw = lambda z: I(z, (116, 12), (108, 14), (100, 15.4), (88, 16.8), (74, 20.4), (60, 23.6), (50, 26.4), (40, 28.6), (30, 30.6), (15, 31))
backy = lambda z: I(z, (116, -11.5), (110, -14), (104, -15.2), (90, -16.4), (74, -18), (60, -20), (44, -22.4), (30, -24.4), (15, -26))
at = lambda u, z: np.stack([halfw(z) * u, backy(z) + 5 * np.abs(u) ** 2.4, z * np.ones_like(u)], -1)
name = lambda c, r: f'CAPE_C{c}_R{r}'
NAMES = [name(c, r) for r in range(R) for c in range(C)]                      # row by row
GRID = np.array([at(np.float64(-1 + 2 * c / (C - 1)) * .97, np.float64(ZT - DZ * r)) for r in range(R) for c in range(C)])
# the cloth, row by row: mass, how the air holds it (linear damping: at a run it streams behind you), how far each joint may swing
MASS = [2.2 - .12 * r for r in range(R)]
LIND = [.75 + .015 * r for r in range(R)]
ANGD = [.93 - .005 * r for r in range(R)]
BACK = [.03, .07, .09, .10, .11, .11, .12, .13]                               # (back, a joint: the hem can stream out level at a sprint, never over your head)
FWD = [.0, .015, .025, .03, .035, .04, .045, .05]
SIDE = [.02, .04, .05, .055, .06, .065, .07, .075]                            # (Dec 22, his game: a quick turn threw it out sideways, level with the ground)
TWIST = [.02, .05, .07, .08, .09, .10, .11, .12]
JD = 1500.                                                                    # (the cloth's own stiffness to bending: it settles instead of swinging like a bell)
PAD = 1.5                                                                     # (the body's hidden shapes a little fuller than it is)
COM = -5.
INERTIA = (34., 34., 16.)
ACROSS, DIAG = (.90, 1.03), (.82, 1.08)
# what it lies against: (bone, its middle, radius) in the standing pose; mirrored for the pairs
BODY = [('NPC Spine2 [Spn2]', (x, -7.4, z), 6.) for z in (96, 90) for x in (-6, 0, 6)] + [('NPC Spine1 [Spn1]', (x, -5.6, z), 6.) for z in (84, 78) for x in (-6, 0, 6)] + \
       [('NPC Pelvis [Pelv]', (x, -6.4, z), 7.) for z in (72, 66) for x in (-7.5, 0, 7.5)]
def _limb(S, bone, a, b, n, r0, r1): return [(f'NPC {S} {bone}', tuple(np.array(a) + (np.array(b) - a) * t), r0 + (r1 - r0) * t) for t in np.linspace(0, 1, n)]
for S, k in (('R', 1), ('L', -1)):
    BODY += _limb(S, f'Thigh [{S}Thg]', (7.2 * k, -2.5, 62), (9.6 * k, -2.4, 38), 6, 8.2, 7.2) + _limb(S, f'Calf [{S}Clf]', (10.2 * k, -3.4, 32), (12.3 * k, -6.4, 9), 6, 7., 5.2) + _limb(S, f'Foot [{S}ft ]', (12.6 * k, -8.5, 4), (13.4 * k, -4, 3), 2, 4.2, 4.2)
def grid_weights(V):
    """each point's share on the four grid bones round it -> (index [n,4], weight [n,4]); the part above the top row is not the grid's (share())"""
    fr = np.clip((ZT - V[:, 2]) / DZ, 0, R - 1); r0 = np.minimum(fr.astype(int), R - 2); tr = fr - r0; u = np.clip(V[:, 0] / (halfw(V[:, 2]) * .97), -1, 1); fc = (u + 1) / 2 * (C - 1); c0 = np.minimum(fc.astype(int), C - 2); tc = fc - c0
    return np.stack([r0 * C + c0, r0 * C + c0 + 1, (r0 + 1) * C + c0, (r0 + 1) * C + c0 + 1], 1), np.stack([(1 - tc) * (1 - tr), tc * (1 - tr), (1 - tc) * tr, tc * tr], 1)
share = lambda z: np.clip((ZT + 7 - z) / 7, 0, 1) ** 1.0
def hidden_cloth(nu=13, nv=15):
    """the cloak's own hidden cloth for touching the body with: few points, so it costs next to nothing"""
    z = np.linspace(86, 16, nv); u = np.linspace(-.92, .92, nu); P = np.stack([at(u, np.float64(q)) for q in z]).reshape(-1, 3); a = np.arange(nu * nv).reshape(nv, nu); q = np.stack([a[:-1, :-1], a[1:, :-1], a[1:, 1:], a[:-1, 1:]], -1).reshape(-1, 4)
    return P, np.vstack([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
def hidden_body():
    """one small cross of points at every ball, a shape per radius -> {name: (points, triangles, bone names, radius)}"""
    o = {}
    for b, p, r in BODY:
        n = f'CC_Doom_{int(round(r * 10))}'; V, F, B, _ = o.setdefault(n, ([], [], [], r)); k = len(V); V += [np.array(p) + d for d in np.array([(.5, 0, -.3), (-.25, .43, -.3), (-.25, -.43, -.3), (0, 0, .5)])]; F += [[k, k + 1, k + 2], [k, k + 1, k + 3], [k + 1, k + 2, k + 3], [k + 2, k, k + 3]]; B += [b] * 4
    return o
GROUPS = ('Cloak',)
def parents(): return [(r - 1) * C + c if r else SPINE for r in range(R) for c in range(C)]
def kin(): return list(dict.fromkeys([SPINE] + [b for b, _, _ in BODY]))
def cloth(name, V): return (share(V[:, 2]), *grid_weights(V)) if name.lower() == 'cloak' else None
def hidden_shapes(): return [('CC_DoomCloth', 1, *hidden_cloth())]
def hidden_weights(nm, V): return grid_weights(V)
def xml(extra_bones):
    v3 = lambda t, x, y=None, z=None: f'<{t} x="{x:g}" y="{(x if y is None else y):g}" z="{(x if z is None else z):g}"/>'
    com = lambda z: f'<centerOfMassTransform><basis x="0" y="0" z="0" w="1"/><origin x="0" y="0" z="{z:g}"/></centerOfMassTransform>'
    o = ['<?xml version="1.0" encoding="UTF-8"?>', f'<!-- The Curse of Alduin: the Doomcaller\'s cloak, {C} columns x {R} rows of cloth (tools/doomcape.py) -->', '<system xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:noNamespaceSchemaLocation="definitions.xsd">',
         '  <bone-default><mass>0</mass><inertia x="0" y="0" z="0"/>' + com(0) + '<linearDamping>0</linearDamping><angularDamping>0</angularDamping><friction>0</friction><rollingFriction>0</rollingFriction><restitution>0</restitution><margin-multiplier>1</margin-multiplier></bone-default>']
    o += [f'  <bone name="{b}"/>' for b in dict.fromkeys([SPINE] + [b for b, _, _ in BODY] + list(extra_bones))]
    for r in range(R):
        o.append(f'  <bone-default><mass>{MASS[r]:.2f}</mass>{v3("inertia", *INERTIA)}{com(COM)}<linearDamping>{LIND[r]:.2f}</linearDamping><angularDamping>{ANGD[r]:.2f}</angularDamping><friction>0</friction><rollingFriction>0</rollingFriction><restitution>0</restitution><margin-multiplier>1</margin-multiplier></bone-default>')
        o += [f'  <bone name="{name(c, r)}"/>' for c in range(C)]
    for r in range(R):
        o += ['  <generic-constraint-default>', '    <frameInA><basis x="0" y="0" z="0" w="1"/><origin x="0" y="0" z="0"/></frameInA>', '    <useLinearReferenceFrameA>false</useLinearReferenceFrameA>', '    ' + v3('linearLowerLimit', 0), '    ' + v3('linearUpperLimit', 0),
              '    ' + v3('angularLowerLimit', -FWD[r], -SIDE[r], -TWIST[r]), '    ' + v3('angularUpperLimit', BACK[r], SIDE[r], TWIST[r]), '    ' + v3('linearStiffness', 0), '    ' + v3('angularStiffness', 0), '    ' + v3('linearDamping', 0), '    ' + v3('angularDamping', JD),
              '    ' + v3('linearEquilibrium', 0), '    ' + v3('angularEquilibrium', 0), '    ' + v3('linearBounce', 0), '    ' + v3('angularBounce', 0), '  </generic-constraint-default>']
        o += [f'  <generic-constraint bodyA="{name(c, r)}" bodyB="{name(c, r - 1) if r else SPINE}"/>' for c in range(C)]
    for (lo, hi), prs in ((ACROSS, LINKS[0]), (DIAG, LINKS[1])):
        o.append(f'  <stiffspring-constraint-default><minDistanceFactor>{lo}</minDistanceFactor><maxDistanceFactor>{hi}</maxDistanceFactor><stiffness>90</stiffness><damping>0.9</damping><equilibrium>0.5</equilibrium></stiffspring-constraint-default>')
        o += [f'  <stiffspring-constraint bodyA="{NAMES[a]}" bodyB="{NAMES[b]}"/>' for a, b in prs]
    o.append('  <per-vertex-shape name="CC_DoomCloth"><margin>1.2</margin><shared>private</shared><tag>doom_cape</tag><can-collide-with-tag>doom_body</can-collide-with-tag></per-vertex-shape>')
    for n, (_, _, _, r) in hidden_body().items(): o.append(f'  <per-vertex-shape name="{n}"><margin>{r - .4 + PAD:.2f}</margin><shared>private</shared><tag>doom_body</tag><can-collide-with-tag>doom_cape</can-collide-with-tag></per-vertex-shape>')
    return '\r\n'.join(o + ['</system>', ''])
LINKS = ([(r * C + c, r * C + c + 1) for r in range(1, R) for c in range(C - 1)], [q for r in range(1, R) for c in range(C - 1) for q in ((r * C + c, (r - 1) * C + c + 1), (r * C + c + 1, (r - 1) * C + c))])
# ---------------------------------------------------------------- the test: a body that stands, runs, sprints, turns, stops and jumps (the preview's own moves, not Skyrim's clips)
FPS = 60
def rot(ax, a):
    c, s = np.cos(a), np.sin(a); M = np.eye(3); i, j = {'x': (1, 2), 'y': (2, 0), 'z': (0, 1)}[ax]; M[i, i] = M[j, j] = c; M[i, j] = -s; M[j, i] = s; return M
def turnat(R3, p): M = np.eye(4); M[:3, :3] = R3; M[:3, 3] = np.array(p) - R3 @ np.array(p); return M
smooth = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
MOVES = [(0, 1.6, 'STANDING'), (1.6, 4.6, 'RUN'), (4.6, 7.4, 'SPRINT'), (7.4, 9.6, 'TURNING AT A RUN'), (9.6, 11.4, 'STOP'), (11.4, 13.2, 'TURN ON THE SPOT'), (13.2, 15., 'JUMP')]
def motion(T=15.):
    """-> per frame: speed blend, heading, place, phase"""
    n = int(T * FPS); t = np.arange(n) / FPS; sp = np.interp(t, [1.6, 1.95, 4.6, 5.0, 7.4, 7.8, 9.6, 9.95], [0, 370, 370, 555, 555, 370, 370, 0]); hd = np.interp(t, [7.6, 9.4], [0, 1]); hd = smooth(hd) * np.radians(170) - smooth((t - 11.6) / .55) * np.radians(180) + smooth((t - 12.4) / .5) * np.radians(90)
    v = np.stack([-np.sin(hd) * sp, np.cos(hd) * sp], 1); p = np.cumsum(v, 0) / FPS; ph = np.cumsum(sp / 265.) / FPS; j = np.clip(t - 13.7, 0, .68); up = np.maximum(0, 260 * j - .5 * 765 * j * j); return t, sp, hd, p, ph, up
def pose(names, parent, J, t, sp, hd, p, ph, up):
    """one frame's move of every bone from the standing pose, in the world"""
    k = np.clip(sp / 370, 0, 1.5); a = 2 * np.pi * ph; R_, D = {}, {}; air = np.clip(up / 25, 0, 1); br = np.sin(t * 1.7) * (1 - min(k, 1))
    for S, o in (('R', 0.), ('L', np.pi)):
        th = np.radians(34 * k) * np.sin(a + o) * (1 - air) + np.radians(9 * k); kn = -np.radians(12 * min(k, 1) + 62 * min(k, 1.3) * max(0., np.cos(a + o)) ** 1.3) * (1 - air) - air * np.radians(38); th += air * np.radians(24 if S == 'R' else 6)
        s = 1 if S == 'R' else -1; R_[f'NPC {S} Thigh [{S}Thg]'] = rot('x', th); R_[f'NPC {S} Calf [{S}Clf]'] = rot('x', kn); R_[f'NPC {S} Foot [{S}ft ]'] = rot('x', -.35 * (th + kn))
        R_[f'NPC {S} UpperArm [{S}Uar]'] = rot('x', -np.radians(30 * min(k, 1.3)) * np.sin(a + o)) @ rot('y', s * np.radians(8)); R_[f'NPC {S} Forearm [{S}Lar]'] = rot('x', np.radians(48 * min(k, 1)))
    lean = -np.radians(7 * min(k, 1) + 8 * max(0, k - 1) * 2); R_['NPC Spine [Spn0]'] = rot('x', lean * .5) @ rot('z', np.radians(4 * k) * np.sin(a)); R_['NPC Spine1 [Spn1]'] = rot('x', lean * .5 + br * .008); R_['NPC Spine2 [Spn2]'] = rot('z', -np.radians(8 * k) * np.sin(a)); R_['NPC Head [Head]'] = rot('x', -lean * .7)
    root = np.eye(4); root[:3, :3] = rot('z', hd); root[:3, 3] = [p[0], p[1], up + 2.4 * min(k, 1.3) * np.cos(2 * a) - 1.6 * k]
    def get(b):
        if b not in D: q = parent.get(b); base = get(q) if q in J else root; D[b] = base @ turnat(R_[b], J[b]) if b in R_ else base
        return D[b]
    return np.stack([get(b) for b in names])
def simulate(nodes, T=15.):
    """nodes: the skeleton ({name: {p, g}}) -> t, names, body moves [frame, bone, 4, 4], cloth [frame, grid, 4, 4] as moves from the standing pose"""
    import subprocess
    J = {n: np.array(q['g'][10:13]) for n, q in nodes.items()}; par = {n: q['p'] for n, q in nodes.items()}; names = list(J); t, sp, hd, p, ph, up = motion(T); warm = 60
    M = np.stack([pose(names, par, J, *a) for a in zip(t, sp, hd, p, ph, up)]); ix = {n: i for i, n in enumerate(names)}; kb = list(dict.fromkeys([SPINE] + [b for b, _, _ in BODY])); fr = np.concatenate([np.repeat(M[:1], warm, 0), M]); hp, hf = hidden_cloth(); gi, gw = grid_weights(hp); own = gi[np.arange(len(hp)), gw.argmax(1)]
    L = [f'{len(kb)} {C * R} {len(LINKS[0]) + len(LINKS[1])} {len(BODY)} {len(hp)} {len(fr)} {1 / FPS:.8f} {COM} {JD} {INERTIA[0]} {INERTIA[1]} {INERTIA[2]}']
    for r in range(R):
        for c in range(C): L.append(' '.join(f'{x:.5f}' for x in [*GRID[r * C + c], (r - 1) * C + c if r else -1, MASS[r], LIND[r], ANGD[r], -FWD[r], -SIDE[r], -TWIST[r], BACK[r], SIDE[r], TWIST[r]]))
    L += [f'{a} {b} {l} {h}' for (l, h), q in ((ACROSS, LINKS[0]), (DIAG, LINKS[1])) for a, b in q]
    L += [f'{kb.index(b)} {q[0]:.4f} {q[1]:.4f} {q[2]:.4f} {r + PAD:.3f}' for b, q, r in ((b, np.array(q) - J[b], r) for b, q, r in BODY)]; L += [f'{k} ' + ' '.join(f'{x:.4f}' for x in q - GRID[k]) for k, q in zip(own, hp)]
    bt = [turnat(np.eye(3), (0, 0, 0)) for _ in kb]
    for m, b in zip(bt, kb): m[:3, 3] = J[b]
    row = lambda m: ' '.join(f'{x:.5f}' for x in m[:3].ravel()); L += [row(m) for m in bt]; Bt = np.stack(bt); L += [row(m) for a in fr for m in a[[ix[b] for b in kb]] @ Bt]
    open('/tmp/cape.in', 'w').write('\n'.join(L) + '\n'); subprocess.run(['/home/claude/tools/capesim', '/tmp/cape.in', '/tmp/cape.out'], check=True); q = np.fromfile('/tmp/cape.out', 'f4').reshape(len(fr), C * R, 3, 4)[warm:].astype(float); G = np.zeros((len(M), C * R, 4, 4)); G[..., :3, :] = q; G[..., 3, 3] = 1; G[..., :3, 3] -= np.einsum('fgij,gj->fgi', G[..., :3, :3], GRID)
    return dict(t=t, sp=sp, hd=hd, p=p, up=up, names=names, M=M, G=G, J=J)
if __name__ == '__main__':
    import json, sys; JD = float(sys.argv[1]) if len(sys.argv) > 1 else JD; S = simulate(json.load(open('build/doomarmour/skel_m.json'))['nodes']); V, _ = hidden_cloth(); gi, gw = grid_weights(V); ix = {n: i for i, n in enumerate(S['names'])}; hem = V[:, 2] < 22; Vh = np.c_[V, np.ones(len(V))]
    for a, b, nm in MOVES:
        i = np.arange(int((a + .8) * FPS), int(b * FPS)); up, pen, sd, who = [], 99., [], ''
        for f in i:
            P = np.einsum('ni,nijk,nk->nj', gw, S['G'][f][gi][..., :3, :], Vh); top = S['M'][f, ix[SPINE]] @ np.r_[GRID[3], 1]; d = P[hem].mean(0) - top[:3]; h = S['hd'][f]; bk = d @ [np.sin(h), -np.cos(h), 0]; up.append(np.degrees(np.arctan2(bk, -d[2]))); sd.append(d @ [np.cos(h), np.sin(h), 0])
            for bn, q, r in BODY: w = S['M'][f, ix[bn]] @ np.r_[q, 1]; q_ = np.linalg.norm(P - w[:3], axis=1).min() - r; pen, who = (q_, (bn, round(f / FPS, 2))) if q_ < pen else (pen, who)
        print(f'{nm:18s} hem back {np.mean(up):5.1f} deg (from {min(up):5.1f} to {max(up):5.1f}), aside {min(sd):6.1f}..{max(sd):5.1f}, nearest the body {pen:5.2f} {who}, frame to frame {np.abs(np.diff(up)).max():.2f} deg')
