"""(Dec 22, approved: "I approve all of it") the Doomcaller's shouts brought into the game: their solid pieces (tools/shoutkit.py) as lit NIFs with a node for every
part that moves, their textures, and the numbers src/DoomFx.inl moves them by (src/DoomShapes.h) - the very same the preview used (tools/doomshouts.py).
    python3 tools/doomexport.py"""
import sys, subprocess, pathlib, numpy as np, cv2
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import shoutkit as K, doomshouts as D
from doommoves import COLD, PALE, WHITE, WISP, tube, f2
from PIL import Image
ROOT = K.ROOT; W = K.W; MESH = ROOT / 'assets/fx/Meshes/CurseOfAlduin/fx'; TEX = ROOT / 'assets/fx/Textures/CurseOfAlduin/fx'; P_ = 'textures\\CurseOfAlduin\\fx\\'; ODD = []
# (Dec 22, his game: by day Skyrim lights these far brighter than the clips did - each darker, its colour drawn back toward the cold black he approved)
DAY = {'feather': 1.0, 'raven_top': 1.0, 'raven_front': 1.0, 'maw_fang': .62, 'maw_gum': .62}; GREY = {'thorn': .95, 'maw_rock': 1.0, 'maw_fang': .72, 'maw_pit': .5, 'feather': .6}
def dds(n, size=None, cut=False):
    from assets import write_dds_mips
    a = cv2.imread(str(W / f'{n}_d.png'), -1); y = a[..., :3].astype(np.float32); a[..., :3] = y + (y.mean(2, keepdims=True) - y) * GREY.get(n, 0); b = cv2.imread(str(W / f'{n}_n.png'))
    pw = lambda x: 2 ** int(round(np.log2(x))); w, h = size or (min(2048, pw(a.shape[1])), min(2048, pw(a.shape[0]))); a = cv2.resize(a, (w, h), interpolation=cv2.INTER_AREA); b = cv2.resize(b, (w, h), interpolation=cv2.INTER_AREA)
    L = a[..., :3].mean(2); write_dds_mips(Image.fromarray(cv2.cvtColor(a, cv2.COLOR_BGRA2RGBA) if a.shape[2] == 4 else a[..., ::-1].copy()), TEX / f'sh_{n}.dds', 'DXT5' if a.shape[2] == 4 else 'DXT1'); write_dds_mips(Image.fromarray(np.dstack([b[..., ::-1], np.clip(40 + L * 1.1, 0, 255).astype(np.uint8)])), TEX / f'sh_{n}_n.dds', 'DXT5')
def lit(L, name, tex, tint, V, N, U, T, parent='', cut=False, spec=.6, gloss=40, k=1.9):
    c = np.clip(np.array(tint) * k * DAY.get(tex, .5), 0, 1); L.append(f"shape {name} tex={P_}sh_{tex}.dds ntex={P_}sh_{tex}_n.dds blend=lit spec={spec} gloss={gloss}{' cut=1' if cut else ''}{f' parent={parent}' if parent else ''}")
    use = np.unique(T); r = np.zeros(len(V), int); r[use] = np.arange(len(use)); T = r[T]; V, N, U = V[use], N[use], U[use]; assert len(V) < 65000
    for p, n, u in zip(V, N, U): L.append('v %.4f %.4f %.4f %.5f %.5f %.3f %.3f %.3f 1' % (*p, *u, *c)); L.append('n %.4f %.4f %.4f' % tuple(n))
    L += ['t %d %d %d' % tuple(t) for t in T]
def write(name, L, nodes=()):
    j = W / f'{name}.job'; j.write_text(f'out {MESH / f"{name}.nif"}\n' + ''.join(f'node {n} {p} {x:.4f} {y:.4f} {z:.4f}\n' for n, p, x, y, z in nodes) + '\n'.join(L) + '\n'); print(subprocess.run(['/home/claude/tools/fxwrite', str(j)], capture_output=True, text=True, check=True).stdout.strip())
def rot(u, a): u = np.array(u, float); u /= np.linalg.norm(u) + 1e-12; k = np.array([[0, -u[2], u[1]], [u[2], 0, -u[0]], [-u[1], u[0], 0]]); return np.eye(3) + np.sin(a) * k + (1 - np.cos(a)) * k @ k
H = ['// written by tools/doomexport.py - how the shouts\' pieces stand and move (tools/doomshouts.py\'s own numbers)', '#pragma once', 'namespace doom', '{']


def thorns():
    H.append('\tstruct Thorn { float ax, ay, az, h, dl; };'); rows, mid = [], []
    for k, c in enumerate(D.CL):
        L, nodes, o = [], [], np.array([c[0][0][0], D.TY[k], 0]); r = []
        for j, (p, HH, R, lx, ly, dl, sd) in enumerate(c):
            ax = np.array([lx, ly, 1.]); ax /= np.linalg.norm(ax); Rm = rot([-ax[1], ax[0], 1e-6], np.arccos(ax[2])); (V, N, U, T), E = K.thorn(sd, HH, R); q = p - o; nodes.append((f'T{j}', 'FX', *([0, 0, 0]))); lit(L, f'Thorn{j}', 'thorn', (.115, .122, .145), V @ Rm.T + q, N @ Rm.T, U, T, f'T{j}', spec=.32, gloss=60)
            for nm, tx, cl, sc, w0, w1, a0 in (('Rg', WHITE, PALE, .95, .10, .34, .22), ('Rs', WISP, COLD, .7, .8, 2.6, .30)):
                L.append(f'shape {nm}{j} tex={tx} color={f2(cl)},1 scale={sc} blend=add falloff=1 parent=T{j}')
                for e in E[:2 if nm == 'Rg' else 1]: Q = np.array([e[0] + (e[1] - e[0]) * .4, *e[1:]]); z = np.clip(Q[:, 2] / HH, 0, 1); tube(L, Q @ Rm.T + q, (w0 + (w1 - w0) * z) * (1 - .7 * (z > .99)), np.clip((z - a0) / (1 - a0), 0, 1) ** 1.3, lambda i, u: (u * .8, z[i] * 2), 6)
            r.append('{ %.4ff, %.4ff, %.4ff, %.2ff, %.4ff }' % (*ax, HH, dl))
        write(f'thorn_c{k}', L, nodes); rows.append('{ ' + ', '.join(r) + ' }'); mid.append('{ %.2ff, %.2ff }' % (o[0], o[1]))
    H.append(f'\tinline constexpr Thorn kThorns[{len(rows)}][{len(D.CL[0])}] = {{'); H.extend('\t\t' + r + ',' for r in rows); H.append('\t};'); H.append(f'\tinline constexpr float kThornAt[{len(mid)}][2] = {{ ' + ', '.join(mid) + ' };')


def maw():
    L, nodes = [], [('Lip', 'FX', 0, 0, 0), ('Pit', 'FX', 0, 0, 0)]
    for (V, N, U, T), nm, ti in zip(K.maw_body(), ('maw_rock', 'maw_gum', 'maw_pit'), ((.25, .245, .26), (.34, .25, .25), (.30, .36, .48))):
        # (Dec 22, his game: no hole can be cut in Skyrim's ground - its grass stood in the throat and the lip's outside read as a drum's wall: the lip slopes out into the ground, the floor lies above the grass)
        V = V.copy()
        if nm == 'maw_rock':
            f = 1 + .46 * np.clip(1 - V[:, 2] / K.HGT, 0, 1) ** 1.35; V[:, :2] *= f[:, None]; e1, e2 = V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]; fn = np.cross(e1, e2); N2 = np.zeros_like(V)
            for c in range(3): np.add.at(N2, T[:, c], fn)
            N2 /= np.linalg.norm(N2, axis=1, keepdims=True) + 1e-9; N = N2 * np.sign((N2 * N).sum(1, keepdims=True))
        if nm == 'maw_pit': V[:, :2] *= 1.25; V[:, 2] += 30
        V[:, 2] -= 9; lit(L, nm, nm, ti, V, N, U, T, 'Pit' if nm == 'maw_pit' else 'Lip', spec=.16)
    fg = K.maw_fangs(); H.append('\tstruct Fang { float a, r, z, lean; };'); q = []
    for i, (a, rr, z, ln_, R, lean, bend) in enumerate(fg): nodes.append((f'F{i}', 'Lip', 0, 0, 0)); lit(L, f'Fang{i}', 'maw_fang', (.62, .53, .43), *K.fang(ln_, R, bend, i), parent=f'F{i}', spec=.38, k=1.5); q.append('{ %.4ff, %.2ff, %.2ff, %.3ff }' % (a, rr, z - 9, lean))
    write('maw_body', L, nodes); H.append(f'\tinline constexpr Fang kFangs[{len(q)}] = {{ ' + ', '.join(q) + ' };'); H.append(f'\tinline constexpr float kMawLip = {K.LIP:.1f}f, kMawHigh = {K.HGT:.1f}f;')


def raven():
    """the bird laid out flat, cut at its shoulders and its wrists: five parts on their own joints"""
    L, nodes = [], [('Body', 'FX', 0, 0, 0), ('InR', 'Body', 5, 0, 0), ('InL', 'Body', -5, 0, 0), ('OutR', 'InR', 25, 0, 0), ('OutL', 'InL', -25, 0, 0)]
    for V, N, U, T, n in K.raven(0., 0.):
        x = V[T].mean(1)[:, 0]; d = np.abs(x); ob = np.array([0, 0, 0.])
        # (flat(0) still droops its outer wing a little - taken back out so the joints start level)
        for nm, m, o in (('Body', d <= 6.5, 0.), ('InR', (d > 5) & (d <= 31.5) & (x > 0), 5.), ('InL', (d > 5) & (d <= 31.5) & (x < 0), -5.), ('OutR', (d > 30) & (x > 0), 30.), ('OutL', (d > 30) & (x < 0), -30.)):
            if m.any(): lit(L, f'{nm}_{n[-3:]}', n, (.34, .345, .38), V - [o, 0, 0], N, U, T[m], nm, cut=True, spec=1.2)
    a, b = np.linspace(0, np.pi, 6), np.linspace(0, 2 * np.pi, 9); EV = np.array([[np.sin(x) * np.cos(y), np.sin(x) * np.sin(y), np.cos(x)] for x in a for y in b]) * .75; ET = K.grid(6, 9)
    L.append(f'shape Eyes tex={WHITE} color={f2(PALE)},1 scale=1.6 blend=add parent=Body')
    for s in (-1, 1): L += ['v %.3f %.3f %.3f .5 .5' % tuple(v + [s * 2.6, 29.5, 2.2]) for v in EV]
    L += ['t %d %d %d' % tuple(t) for t in np.r_[ET, ET + len(EV)]]; write('raven_bird', L, nodes)


NW = 6
def wings():
    """each wing six lengths jointed end to end, every feather whole on the length it grows from"""
    for nm, sg in (('R', 1), ('L', -1)):
        V, N, U, T = K.wing(sg, lambda s: 0., 1.); nf = 0; L = []; ed = np.linspace(0, 190, NW + 1); nodes = [('W0', 'FX', 0, 0, 0)] + [(f'W{i}', f'W{i - 1}', sg * 190 / NW, 0, 0) for i in range(1, NW)]
        n = np.arange(len(V)); comp = np.full(len(V), -1); f = [(p, 9 * 5 * 2) for p, *_ in K._feathers()]; b = 0
        for p, c in f: comp[b:b + c] = min(NW - 1, int(np.clip(p[0], 0, 189) / 190 * NW)); b += c
        comp[b:] = np.clip(np.abs(V[b:, 0]) / 190 * NW, 0, NW - 1).astype(int); tc = comp[T].min(1)
        for i in range(NW):
            m = tc == i
            if m.any(): lit(L, f'Feathers{i}', 'feather', (.150, .158, .175), V - [sg * i * 190 / NW, 0, 0], N, U, T[m], f'W{i}', cut=True, spec=.55, gloss=30, k=1.35)   # (Dec 22, his game: by day the old paint read as gold)
        write(f'wing_{nm}', L, nodes)
    H.append(f'\tinline constexpr int kWingParts = {NW};')


if __name__ == '__main__' and sys.argv[1:] != ['grasp']:
    for n in ('thorn', 'maw_rock', 'maw_gum', 'maw_pit', 'maw_fang', 'raven_top', 'raven_front', 'feather'): dds(n)
    thorns(); maw(); raven(); wings(); H.append('}'); (ROOT / 'src/DoomShapes.h').write_text('\n'.join(H) + '\n')


def cloak():
    """(Tier II of the Doomcaller Set, his pick) black smoke coming off the cloak: born along its hem and torn edges, feet at the origin, facing +y"""
    from doommoves import smoke, psys
    r = np.random.default_rng(12); u = r.random(500); z = 8 + 92 * u ** 1.6; P = np.c_[r.normal(0, 1, 500).clip(-1.6, 1.6) * (19 - .10 * z), -13 - (100 - z) * .13 + r.normal(0, 2.2, 500), z]
    psys('cloak_smoke', [smoke('PSYS_cloak', P, 70, (1.5, .4), (6.5, 2.2), (13, 7), 11, al=.55, scale=(.45, 2.4))])
def grasp():
    """(Dec 24, approved) Grasping Dead's hand: every bone solid on its own node, as tools/doomgrasp.py moves them (src/DoomFx.inl DoomGrasp)"""
    import doomgrasp as Q; L, nodes = [], []
    for k in Q.KEYS: V, N, U, T = Q.BONES[k]; nodes.append((k, 'FX', 0, 0, 0)); lit(L, f'Bone_{k}', 'thorn', (.185, .19, .205), V, N, U, T, k, spec=.32, gloss=60)
    write('grasp_hand', L, nodes)
if __name__ == '__main__': grasp() if sys.argv[1:] == ['grasp'] else cloak()
