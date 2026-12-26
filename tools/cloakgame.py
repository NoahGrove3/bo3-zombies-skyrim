"""(Dec 25) the Dragonborn Cloak in the game, from the very cloth he approved (tools/itembake.py cloak keeps it): laid on a grid of cloth bones for our own cloth (src/ClothSim.h), cut to whatever is worn
(src/ClothFit.h), its clasp at the throat.      python3 tools/cloakgame.py nif | card | header | test | film <armour>"""
import json, os, pathlib, subprocess, sys
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parent.parent; W = ROOT / 'build/inv/bake'; T = '/home/claude/tools/'; PID = os.getpid()
C = 13; TR = np.array([.012, .105, .20, .31, .43, .56, .69, .82, .955]); R = len(TR)      # (row 0 the collar, held; row 1 the shoulders' edge, held; the rest hangs)
SP2, SP1, PEL = 'NPC Spine2 [Spn2]', 'NPC Spine1 [Spn1]', 'NPC Pelvis [Pelv]'
name = lambda c, r: f'CLK_C{c}_R{r}'; UP = 41.; BACK = -4.5
def load():
    """the hung cloth in Skyrim's standing pose: V [ny, nx, 3] from the collar down, and the clasp"""
    q = np.load(W / 'cloak.npz'); i = q['i']; V = q['V'][i] * [-1, -1, 1] + [0, BACK, UP]; V[..., 2] = np.where(V[..., 2] < 100, 100 - (100 - V[..., 2]) * .87, V[..., 2])   # (its hem over the ground, not under it)
    return V, q['cv'] * [-1, -1, 1] + [0, BACK, UP], q['cn'] * [-1, -1, 1], q['cu'], q['cf']
def grid(V):
    ny, nx = V.shape[:2]; o = []
    for t in TR:
        for c in range(C):
            y, x = t * (ny - 1), c / (C - 1) * (nx - 1); ys, xs = np.arange(ny), np.arange(nx); w = np.exp(-((ys - y) / (.022 * ny)) ** 2)[:, None] * np.exp(-((xs - x) / (.022 * nx)) ** 2)[None]; o.append((V * w[..., None]).sum((0, 1)) / w.sum())
    return np.array(o)
def _limb(S, bone, a, b, n, r0, r1): return [(f'NPC {S} {bone}', tuple(np.array(a) + (np.array(b) - a) * t), r0 + (r1 - r0) * t) for t in np.linspace(0, 1, n)]
BODY = [(SP2, (x, -2.5, z), r) for x, z, r in ((-7, 98, 10.), (7, 98, 10.), (0, 95, 10.5), (-10, 103, 7.), (10, 103, 7.))] + [(SP1, (x, -2., 84), 10.) for x in (-5, 5)] + [(PEL, (x, -1., 71), 10.5) for x in (-6, 6)] + [(SP1, (0, -2.5, 86), 11.), (SP1, (0, -2.5, 79), 11.5), (PEL, (0, -2.5, 73), 12.), (PEL, (0, -2.5, 65), 11.), (PEL, (0, -2., 56), 9.)]   # (the middle too: the cloth slipped in between the hips)
TRUNK = len(BODY)
for S, k in (('R', 1), ('L', -1)):
    BODY += _limb(S, f'UpperArm [{S}Uar]', (13.5 * k, -5.2, 105.5), (22.0 * k, -5.1, 87), 4, 6., 4.8) + _limb(S, f'Forearm [{S}Lar]', (22.6 * k, -5., 85), (28. * k, .6, 75), 4, 4.6, 3.8) + _limb(S, f'Hand [{S}Hnd]', (29.2 * k, 2.2, 71.5), (30.4 * k, 4., 67.), 2, 4., 3.6)
    BODY += _limb(S, f'Thigh [{S}Thg]', (7.2 * k, -.8, 62), (9.6 * k, -1.2, 38), 5, 8.6, 7.) + _limb(S, f'Calf [{S}Clf]', (10.2 * k, -2.4, 32), (12.3 * k, -5.4, 9), 5, 6.6, 5.2)
ARMS = []; PAD = float(os.environ.get('CPAD', .2)); GROUPS = ('Cape',)
V0, CV, CN, CU, CF = load() if (W / 'cloak.npz').exists() else (None,) * 5
if V0 is not None:
    P0 = grid(V0); NAMES = [name(c, r) for r in range(R) for c in range(C)]
    holder = lambda c, r: SP2 if r == 0 or abs(P0[r * C + c][0]) < 11 else f"NPC {'R' if P0[r * C + c][0] > 0 else 'L'} Clavicle [{'R' if P0[r * C + c][0] > 0 else 'L'}Clv]"
    # what our cloth moves: rows 1.. ; row 0 rides the body alone
    N1 = C * (R - 1); GRID = P0[C:]; parents = lambda: [holder(c, 1) if r == 1 else (r - 2) * C + c for r in range(1, R) for c in range(C)]
    ACROSS, DIAG = (.55, 1.06), (.55, 1.12); at = lambda c, r: (r - 1) * C + c
    LINKS = ([(at(c, r), at(c + 1, r)) for r in range(1, R) for c in range(C - 1)], [(at(c + a, r), at(c + 1 - a, r + 1)) for r in range(1, R - 1) for c in range(C - 1) for a in (0, 1)])
def mesh():
    """every other thread of the picture's cloth, its lining a hand's thickness of wool inside it -> per half: V N UV F, bones, weights (over all C*R)"""
    V = V0; ny, nx = V.shape[:2]; du = np.gradient(V, axis=1); dv = np.gradient(V, axis=0); N = np.cross(du, dv); N /= np.linalg.norm(N, axis=2, keepdims=True) + 1e-9
    mid = V.mean((0, 1)); N *= np.sign(((V - mid) * [1, 1, 0] * N).sum()); ys, xs = [np.unique(np.r_[0:k:2, k - 1]) for k in (ny, nx)]; V, N = V[np.ix_(ys, xs)], N[np.ix_(ys, xs)]; m, n = V.shape[:2]
    U = np.stack(np.meshgrid(xs / (nx - 1.), 1 - ys / (ny - 1.)), -1); t = ys / (ny - 1.); fr = np.interp(t, TR, np.arange(R)); r0 = np.minimum(fr.astype(int), R - 2); tr = fr - r0; fc = xs / (nx - 1.) * (C - 1); c0 = np.minimum(fc.astype(int), C - 2); tc = fc - c0; k = np.abs(fc - (C - 1) / 2).argmin(); c0[k], tc[k] = (C - 1) // 2, 0.
    B = np.stack([(r0[:, None] + a) * C + c0[None] + b for a in (0, 1) for b in (0, 1)], -1); Q = np.stack([np.abs(1 - a - tr)[:, None] * np.abs(1 - b - tc)[None] for a in (0, 1) for b in (0, 1)], -1)
    out = []; half = k
    for s in (slice(0, half + 1), slice(half, n)):
        v, nn, u, b, q = (a[:, s].reshape(-1, a.shape[-1]) for a in (V, N, np.broadcast_to(U, (*V.shape[:2], 2)), B, Q)); k = n if False else V[:, s].shape[1]; i = np.arange(m * k).reshape(m, k)
        f = np.r_[np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:]], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 3)]; fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
        if (fn * nn[f[:, 0]]).sum() < 0: f = f[:, ::-1]
        out.append((np.r_[v, v - nn * .4], np.r_[nn, -nn], np.r_[u, u], np.r_[f, f[:, ::-1] + len(v)], np.r_[b, b], np.r_[q, q]))
    return out
def nifs():
    X = 'textures\\CurseOfAlduin\\items\\'; o = ROOT / 'assets/fx/Meshes/CurseOfAlduin/items/cloak_worn.nif'; L = [f'out {o}', 'compact']; P = np.r_[P0, [CV.mean(0)]]
    for nm, p in zip(NAMES + ['CLK_CLASP'], P): L.append('bone %s|%.5f %.5f %.5f 1 0 0 0 1 0 0 0 1' % (nm, *p))
    for k, (v, n, u, f, b, q) in enumerate(mesh()):
        assert len(v) < 65000 and len(f) < 65000 and len(np.unique(b[q > .003])) <= 78, (len(v), len(f), len(np.unique(b))); L.append(f"shape Cape{'B' * k} diffuse={X}cloak_d.dds normal={X}cloak_n.dds glow={X}cloak_glow.dds emit=1,1,1 emitmult=2.2 alpha=test spec=.25 gloss=20")
        for a in range(len(v)): L.append('v %.4f %.4f %.4f %.6f %.6f %.4f %.4f %.4f ' % (*v[a], *u[a], *n[a]) + ' '.join(f'{x} {y:.4f}' for x, y in zip(b[a], q[a]) if y > .003))
        L += ['t %d %d %d' % tuple(x) for x in f]
    L.append(f'shape Clasp diffuse={X}clasp_d.dds normal={X}clasp_n.dds spec=1.0 gloss=70')
    for v, n, u in zip(CV, CN, CU): L.append('v %.4f %.4f %.4f %.6f %.6f %.4f %.4f %.4f %d 1' % (*v, *u, *n, C * R))
    L += ['t %d %d %d' % tuple(x) for x in CF]; j = W / 'cloak.job'; j.write_text('\n'.join(L) + '\n'); print(subprocess.run([T + 'rigwrite', str(j)], capture_output=True, text=True, check=True).stdout)
    subprocess.run([T + 'envnif', str(o), str(o), 'clasp_d', 'cubemaps\\ore_steel_e.dds', X + 'clasp_m.dds', '0.55'], check=True); print(subprocess.run([T + 'meshaudit', str(o)], capture_output=True, text=True).stdout[-300:])
_bare = None
def bare():
    """how far bare skin reaches round each round shape"""
    global _bare
    if _bare is None: _bare = fit(*skinpoints([s for f, _ in WORN['bare'] for s in dump(f)]), raw=True)[1]
    return _bare
def card():
    """the same cloak standing over its card, turned a little so its open front and its clasp face you"""
    X = 'textures\\CurseOfAlduin\\items\\'; o = ROOT / 'assets/fx/Meshes/CurseOfAlduin/items/cloak.nif'; a = np.radians(180 - 14); Q = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]]); H = mesh(); mid = (V0.reshape(-1, 3).min(0) + V0.reshape(-1, 3).max(0)) / 2; L = [f'out {o}']; glow = []
    row = lambda v, n, u: [x for p, q, t in zip((v - mid) @ Q.T, n @ Q.T, u) for x in ('v %.4f %.4f %.4f %.6f %.6f' % (*p, *t), 'n %.4f %.4f %.4f' % tuple(q))]
    for k, (v, n, u, f, _, _) in enumerate(H):
        L += [f"shape Cape{'B' * k} tex={X}cloak_d.dds ntex={X}cloak_n.dds blend=lit spec=.25 gloss=20 cut=1"] + row(v, n, u) + ['t %d %d %d' % tuple(x) for x in f]; h = len(v) // 2; g = f[f.max(1) < h]
        glow += [f"shape Glow{'B' * k} tex={X}cloak_glow.dds color=1,1,1,1 scale=1.6 blend=add"] + [x for x in row(v[:h] + n[:h] * .06, n[:h], u[:h]) if x[0] == 'v'] + ['t %d %d %d' % tuple(x) for x in g]
    L += glow + [f'shape Clasp tex={X}clasp_d.dds ntex={X}clasp_n.dds blend=lit spec=1.0 gloss=70'] + row(CV, CN, CU) + ['t %d %d %d' % tuple(x) for x in CF]; j = W / 'cloakcard.job'; j.write_text('\n'.join(L) + '\n'); print(subprocess.run([T + 'fxwrite', str(j)], capture_output=True, text=True, check=True).stdout.strip()[-200:])
    subprocess.run([T + 'envnif', str(o), str(o), 'clasp_d', 'cubemaps\\ore_steel_e.dds', X + 'clasp_m.dds', '0.55'], check=True); subprocess.run([T + 'invfit', '1.5', str(o)], check=True); print(subprocess.run([T + 'meshaudit', str(o)], capture_output=True, text=True).stdout.strip()[-200:])
def fit(skin, bones, raw=False):
    """skin [n, 3] in the standing pose, bones: the name that moves each most -> how far each point of the grid moves, each ball's size"""
    kb = list(dict.fromkeys(b for b, _, _ in BODY)); ix = {b: i for i, b in enumerate(kb)}
    a = np.concatenate([[C, len(P0), len(BODY), len(skin), 0 if raw else 1], [] if raw else bare(), P0.ravel(), np.array([[ix[b], *p, r] for b, p, r in BODY]).ravel(), np.c_[skin, [ix.get(b, -1) for b in bones]].ravel()]).astype('f4'); a.tofile(f'/tmp/fit{PID}.in'); subprocess.run([T + 'clothfit', f'/tmp/fit{PID}.in', f'/tmp/fit{PID}.out'], check=True); o = np.fromfile(f'/tmp/fit{PID}.out', 'f4'); return o[:len(P0) * 3].reshape(-1, 3), o[len(P0) * 3:]
# ---------------------------------------------------------------- the tests: worn by a real person's run and a sword arm's swings, over bare skin and Skyrim's own armours (read from his game, never in the mod)
ARM = pathlib.Path('/mnt/d/un_tmp/cloakarm'); BD = ROOT / 'build/vanilla/meshes/actors/character/character assets'
WORN = dict(bare=[(BD / 'malebody_1.nif', 'actors/character/male/malebody_1'), (BD / 'malehands_1.nif', 'actors/character/male/malehands_1')],
            ebony=[(ARM / f'meshes/armor/ebony/m/{a}_1.nif', f'armor/ebonyarmor/m/ebonyarmor{b}m') for a, b in (('cuirass', 'body'), ('boots', 'boots'), ('gauntlets', 'gloves'))],
            daedric=[(ARM / f'meshes/armor/daedric/daedric{a}_1.nif', f'armor/daedric/daedric{b}') for a, b in (('cuirass', 'armor'), ('boots', 'boots'), ('gauntlets', 'gloves'), ('helmet', 'helmet'))])
_sk = {}
def _skel():
    if not _sk: _sk.update(json.load(open(ROOT / 'build/doomarmour/skel_m.json'))['nodes'])
    return _sk
def dump(nif):
    import os; j = f'/tmp/sd_{os.getpid()}_{nif.parent.name}_{nif.stem}.json'; subprocess.run([T + 'skindump', str(nif), j], check=True); o = []
    for s in json.load(open(j))['shapes']:
        if not s['v'] or not s['bones'] or 'effect' in s['name'].lower(): continue
        q = np.zeros((len(s['v']), len(s['bones'])))
        for k, b in enumerate(s['bones']):
            if b['w']: a = np.array(b['w']); q[a[:, 0].astype(int), k] = a[:, 1]
        S = _skel(); k = next((b for b in s['bones'] if b['n'] in S), None)
        if k is None: continue
        A = lambda m: np.r_[np.c_[np.array(m[1:10]).reshape(3, 3) * m[0], m[10:13]], [[0, 0, 0, 1]]]; X = A(S[k['n']]['g']) @ A(k['m']); V = np.array(s['v']) @ X[:3, :3].T + X[:3, 3]   # (its own space to the standing pose)
        o.append((s['name'], V, np.array(s['uv']), np.array(s['t']), q / np.maximum(q.sum(1, keepdims=True), 1e-6), [b['n'] for b in s['bones']]))
    return o
_arm = lambda n: f'NPC {n[4]} UpperArm [{n[4]}Uar]' if 'UpperarmTwist' in n else f'NPC {n[4]} Forearm [{n[4]}Lar]' if 'ForearmTwist' in n else n
def skinpoints(L): return np.vstack([s[1] for s in L]), [_arm(s[5][k]) for s in L for k in s[4].argmax(1)]
def swings(a):
    """the run-about, then stood fighting: the sword arm thrown across and back, the other hand out before him"""
    import heromocap as HM, enemymocap as E
    from scipy.spatial.transform import Rotation as Ro
    q, mv = HM.path(a); return q, mv
def fight(names, M):
    """a stretch of standing frames whose arms are swung by hand: turns about the shoulder and the elbow laid over the standing pose"""
    import heromocap as HM
    from scipy.spatial.transform import Rotation as Ro
    H = HM.human(); ix = {n: i for i, n in enumerate(names)}; J = H.G[:, :3, 3]; F = np.repeat(M[60:61], 330, 0).copy(); par = H.parent if hasattr(H, 'parent') else H.par
    kids = lambda b: [i for i in range(len(names)) if _under(i, b, par)]; t = np.arange(330) / 60; e = lambda *k: np.interp(t, *zip(*k)); sm = lambda x: np.convolve(np.pad(x, 6, 'edge'), np.ones(13) / 13, 'valid')
    for S, k in (('R', 1), ('L', -1)):
        ua, fa = ix[f'NPC {S} UpperArm [{S}Uar]'], ix[f'NPC {S} Forearm [{S}Lar]']; up = sm(e((0, 0), (.5, 55), (.9, 100), (1.1, 35), (1.5, 60), (1.9, 95), (2.15, 20), (2.7, 70), (3.1, 120), (3.35, 25), (4.3, 45), (5., 0)) if S == 'R' else e((0, 0), (.6, 55), (4.4, 55), (5., 0)))
        ac = sm(e((0, 0), (.9, -45), (1.1, 60), (1.5, 50), (1.9, 40), (2.15, -40), (3.1, 0), (3.35, 15), (5., 0)) if S == 'R' else e((0, 0), (.6, 15), (4.4, 15), (5., 0))); el = sm(e((0, 0), (.5, 50), (.9, 70), (1.1, 12), (1.5, 45), (1.9, 60), (2.15, 10), (2.7, 60), (3.1, 80), (3.35, 12), (4.3, 45), (5., 0)) if S == 'R' else e((0, 0), (.6, 60), (4.4, 60), (5., 0)))
        for f in range(330):
            for b, R_ in ((fa, Ro.from_euler('x', el[f], degrees=True)), (ua, Ro.from_euler('z', ac[f] * k, degrees=True) * Ro.from_euler('x', up[f], degrees=True))):
                p = F[f, b, :3, :3] @ J[b] + F[f, b, :3, 3]; X = R_.as_matrix()
                for i in kids(b): F[f, i, :3, :3] = X @ F[f, i, :3, :3]; F[f, i, :3, 3] = X @ (F[f, i, :3, 3] - p) + p
    return F
def _under(i, b, par):
    while i >= 0:
        if i == b: return True
        i = par[i]
    return False
def play(outfit, who='run', wind=(0, 0, 0)):
    import clothplay as CP, types
    L = [s for f, _ in WORN[outfit] for s in dump(f)]; P, bn = skinpoints(L); off, rad = fit(P, bn); names, M, mv = CP.moves()
    if who == 'fight': M = fight(names, M); mv = [(0, 5.5, 'FIGHTING')]
    K = types.SimpleNamespace(GRID=GRID + off[C:], parents=parents, ACROSS=ACROSS, DIAG=DIAG, LINKS=LINKS, BODY=[(b, p, r) for (b, p, _), r in zip(BODY, rad)], PAD=PAD, MOVES=mv, __name__='cloak'); os.environ.update(TRUNK=str(TRUNK), SWEEP='1' if who == 'fight' else '0'); kb = CP.desc(K)[3]; wf = f'/tmp/worn{PID}.f4'; np.concatenate([[len(P)], [('Forearm' in b) or ('Hand' in b) for b in kb], np.c_[P, [kb.index(b) if b in kb else -1 for b in bn]].ravel()]).astype('f4').tofile(wf); os.environ['WORN'] = '' if os.environ.get('NOWORN') else wf; G = CP.run(K, names, M, wind, tag=f'{outfit}_{who}')
    # every bone of the mesh: the collar's own row, then the cloth's; each first moved to where it was cut to
    ix = {n: i for i, n in enumerate(names)}; A = np.zeros((len(M), C * R + 1, 4, 4)); S = M[:, ix[SP2]]; D = lambda o: np.array([[1, 0, 0, o[0]], [0, 1, 0, o[1]], [0, 0, 1, o[2]], [0, 0, 0, 1.]])
    for i in range(C): A[:, i] = S @ D(off[i])
    for i in range(C, C * R): A[:, i] = G[:, i - C] @ D(off[i])
    A[:, C * R] = S @ D((off[0] + off[C - 1]) / 2); return K, names, M, A, off, rad
def test(*who):
    import clothplay as CP
    for o in who or WORN:
        for w in ('run', 'fight'):
            K, names, M, A, off, rad = play(o, w); ix = {n: i for i, n in enumerate(names)}; X = np.einsum('fnij,nj->fni', A[:, C:C * R, :3, :3], GRID) + A[:, C:C * R, :3, 3]; pen = {}
            for b, p, r in K.BODY:
                m = M[:, ix[b]]; c = m[:, :3, :3] @ np.array(p) + m[:, :3, 3]; d = np.linalg.norm(X[:, C:] - c[:, None], axis=2).min(1) - r; pen[b] = min(pen.get(b, 9), d.min())
            j = np.linalg.norm(np.diff(X - X[:, :1], n=2, axis=0), axis=2); bad = sorted(pen.items(), key=lambda q: q[1])[:3]; print(f'{o:8s}{w:6s} let out {np.linalg.norm(off, axis=1).mean():.1f} (most {np.linalg.norm(off, axis=1).max():.1f}), balls +{(rad - [r for *_, r in BODY]).max():.1f}, deepest in {bad}, jerk 99% {np.quantile(j, .99):.2f} most {j.max():.2f}, finite {np.isfinite(X).all()}', flush=True)
def film(outfit, who='run', shots=''):
    import cv2, armview as A; from PIL import Image
    K, names, M, G, off, _ = play(outfit, who); ix = {n: i for i, n in enumerate(names)}; import heromocap as HM; H = HM.human().G; O = []; png = lambda f: np.asarray(Image.open(f).convert('RGBA')); X = ROOT / 'assets/fx/Textures/CurseOfAlduin/items'
    for f, t in WORN[outfit]:
        d = ARM / 'textures' / f'{t}.dds'; n = ARM / 'textures' / f'{t}_n.dds'
        for nm, V, U, F, q, bn in dump(f):
            tt, nn = (ARM / 'textures/actors/character/male/malebody_1.dds', None) if ('body' in nm.lower() and 'male' in nm.lower()) else (d, n if n.exists() else None); s = A.Shape(V, F, U, png(tt)[..., :3], None if nn is None else png(nn)[..., :3], rough=.4); N = A.normals(V, F); b = np.argsort(-q, 1)[:, :4]; w = np.take_along_axis(q, b, 1); O.append((s, np.c_[V, np.ones(len(V))], N, U, np.array([ix.get(x, 0) for x in bn])[b], w, 0))
    if outfit != 'daedric':
        import doomarmour as DA
        for V, F, U in DA.skin_shapes(BD / 'malehead.nif').values(): O.append((A.Shape(V, F, U, np.asarray(Image.open(ROOT / 'build/ngt/g/MaleHead.dds').convert('RGB')), rough=.15), np.c_[V, np.ones(len(V))], A.normals(V, F), U, np.full((len(V), 1), ix['NPC Head [Head]']), np.ones((len(V), 1)), 0))
    ct, cn, cg = png(X / 'cloak_d.dds'), png(X / 'cloak_n.dds')[..., :3], png(X / 'cloak_glow.dds')[..., :3]
    for v, n, u, f, b, q in mesh(): s = A.Shape(v, f, u, ct, cn, cg, rough=.1, N=n); s.gc = (2.2,) * 3; O.append((s, np.c_[v, np.ones(len(v))], n, u, b, q, 1))
    O.append((A.Shape(CV, CF, CU, png(X / 'clasp_d.dds')[..., :3], png(X / 'clasp_n.dds')[..., :3], rough=.8, N=CN), np.c_[CV, np.ones(len(CV))], CN, CU, np.full((len(CV), 1), C * R), np.ones((len(CV), 1)), 1))
    ip = ix['NPC COM [COM ]']; c0 = M[:, ip, :3, :3] @ H[ip][:3, 3] + M[:, ip, :3, 3]; import scipy.ndimage as sn; p = sn.gaussian_filter1d(c0[:, :2], 6, axis=0); fw = M[:, ip, :3, :3] @ [0, 1., 0]; hd = sn.gaussian_filter1d(np.unwrap(np.arctan2(-fw[:, 0], fw[:, 1])), 40)
    gx = np.linspace(-1200, 1200, 49); gv = np.array([(x, y, 0) for y in gx for x in gx], float); a = np.arange(49 * 49).reshape(49, 49); f_ = np.stack([a[:-1, :-1], a[:-1, 1:], a[1:, 1:], a[1:, :-1]], -1).reshape(-1, 4); nz = cv2.GaussianBlur(np.random.default_rng(2).normal(0, 1, (512, 512)).astype(np.float32), (0, 0), 3); g_ = np.clip(78 + 14 * nz / nz.std(), 0, 255); g_[:3] = g_[:, :3] = 52; fl = A.Shape(gv, np.r_[f_[:, [0, 1, 2]], f_[:, [0, 2, 3]]], gv[:, :2] / 100, np.repeat(g_[..., None], 3, 2).astype(np.uint8), rough=.05, N=np.tile([0, 0, 1.], (len(gv), 1))); fl.t.repeat_x = fl.t.repeat_y = True
    def frame(i, yaw=None, res=(1280, 720)):
        o = np.array([*p[i], 0]); Ms = (M[i].copy(), G[i].copy()); Ms[0][:, :3, 3] -= o; Ms[1][:, :3, 3] -= o
        for s, V, N, U, b, w, k in O:
            m = Ms[k][b]; x = np.einsum('ni,nijk,nk->nj', w, m[..., :3, :], V); y = np.einsum('ni,nijk,nk->nj', w, m[..., :3, :3], N); s.b.write(np.hstack([x, y / (np.linalg.norm(y, axis=1, keepdims=True) + 1e-9), U]).astype('f4').tobytes())
        q = o[:2] % 100; v = gv - [*q, 0]; fl.b.write(np.hstack([v, np.tile([0, 0, 1.], (len(v), 1)), gv[:, :2] / 100]).astype('f4').tobytes()); t = i / 60; y = 180 - (40 + 55 * np.sin(t * .5)) if yaw is None else yaw
        return A.view([x[0] for x in O] + [fl], y - np.degrees(hd[i]), res, at=(0, 0, 64), dist=390., fov=26., pitch=6., bg=(84, 90, 98), expo=1.7).copy()
    if shots:
        t = [float(x) for x in shots.split(',')]; cv2.imwrite(str(W / f'cloak_{outfit}_{who}.jpg'), np.vstack([np.hstack([frame(int(x * 60), yw, (480, 640)) for x in t]) for yw in (20, 160, 90)])); return
    pr = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '1280x720', '-r', '60', '-i', '-', '-c:v', 'libx264', '-preset', 'fast', '-crf', '19', '-pix_fmt', 'yuv420p', str(W / f'cloak_{outfit}_{who}.mp4')], stdin=subprocess.PIPE)
    for i in range(len(M)): pr.stdin.write(frame(i).tobytes())
    pr.stdin.close(); pr.wait()
def header():
    """src/CapeSet.h: the same grid, links and round shapes for the plugin"""
    S = json.load(open(ROOT / 'build/doomarmour/skel_m.json'))['nodes']; kb = list(dict.fromkeys([SP2] + [holder(c, 1) for c in range(C)] + [b for b, _, _ in BODY])); f = lambda v: (lambda t: t + ('f' if '.' in t else '.f'))(('%.4f' % v).rstrip('0')); q = lambda t: '"' + t + '"'; pt = lambda p: '{ ' + ', '.join(f(x) for x in p) + ' }'; par = parents()
    L = [(a, b, *m) for m, w in ((ACROSS, LINKS[0]), (DIAG, LINKS[1])) for a, b in w]
    o = ['// (made by tools/cloakgame.py header, the Dragonborn Cloak as he approved it - do not edit)', '#pragma once', '#include "ClothSets.h"', 'namespace Cloth', '{', f'\tinline constexpr int kCapeCols = {C}, kCapeRows = {R}, kCapeTrunk = {TRUNK};      // (row 0 the collar, held by the back; row 1 the shoulders\' edge, held too; the rest hangs)',
         '\tinline const Set kCape{ "cape", { "Cape", "Clasp" }, { ' + ', '.join(q(n) for n in NAMES + ['CLK_CLASP']) + ' }, { ' + ', '.join(q(b) for b in kb) + ' },', '\t\t{ ' + ', '.join('{ %s, %d, 1 }' % (pt(p), (-1 - kb.index(r)) if isinstance(r, str) else r) for p, r in zip(GRID, par)) + ' },',
         '\t\t{ ' + ', '.join('{ %d, %d, %s, %s }' % (a, b, f(l), f(h)) for a, b, l, h in L) + ' },', '\t\t{ ' + ', '.join('{ %d, %s, %s, 1 }' % (kb.index(b), pt(p), f(r)) for b, p, r in BODY) + ' } };',
         '\tinline const std::vector<V> kCapeAt{ ' + ', '.join(pt(p) for p in P0) + ' };', '\tinline constexpr float kCapeClasp[3] = { ' + ', '.join(f(x) for x in CV.mean(0)) + ' };',
         '\tinline const std::vector<float> kCapeBare{ ' + ', '.join(f(x) for x in bare()) + ' };', f'\tinline constexpr float kCapeKin[{len(kb)}][12] = {{   // (each carrying bone in the standing pose: its turn, its place)'] + ['\t\t{ ' + ', '.join('%.6ff' % x for x in S[b]['g'][1:13]) + ' },' for b in kb] + ['\t};', '}', '']
    (ROOT / 'src/CapeSet.h').write_text('\n'.join(o)); print('src/CapeSet.h', len(kb), 'bones carry it')
if __name__ == '__main__': {'header': header, 'nif': nifs, 'card': card, 'test': test, 'film': film}[sys.argv[1]](*sys.argv[2:])
