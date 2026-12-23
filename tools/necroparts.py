"""necroparts.py - what the Necromancer Set wears besides its cloth and plates: the carved skull and the finger bones as parts of the armour (tools/necroarmour.py), the bones' own sheet, and the
set seen worn (look, reel)."""
import sys, json, subprocess, pathlib
import numpy as np, cv2, doomarmour as D, bonekit as K
ROOT = D.ROOT; W = ROOT / 'build/necroarmour'
TILE = [(1036, 8), (1248, 8), (1460, 8)]                                       # (the three long bones' places in the sheet; the skull's own 1024 beside them)
_g = D.geometry
_sk = {}
def nodes(sex):
    if sex not in _sk: k = W / f'skel_{sex}.json'; subprocess.run(['/home/claude/tools/skindump', str(ROOT / ('build/vanilla/meshes/actors/character/character assets' + ('/skeleton.nif' if sex == 'm' else ' female/skeleton_female.nif'))), str(k)], check=True); _sk[sex] = json.loads(k.read_text())['nodes']
    return _sk[sex]
def tri(P, tile, name, bone=None, **k):
    """a grid part made triangles on one of the long bones' sheets"""
    h, w = P.shape[:2]; n = D.gnorm(P)
    if (n * (P - P.mean(1, keepdims=True))).sum() < 0: P = P[:, ::-1]; n = D.gnorm(P)
    x, y = TILE[tile]; sw, sh = D.SHEETS['bone']; u, v = np.meshgrid((x + .5 + np.linspace(0, 1, w) * 199) / sw, (y + .5 + np.linspace(0, 1, h) * 511) / sh); i = np.arange(h * w).reshape(h, w); q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); F = np.vstack([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]); V, N = P.reshape(-1, 3), n.reshape(-1, 3)
    if (np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]) * N[F[:, 0]]).sum() < 0: F = F[:, ::-1]
    return dict(name=name, piece='bone', V=V, F=F, UV=np.dstack([u, v]).reshape(-1, 2), N=N, src='cuirass', two=False, alpha=False, bone=bone, **k)
def fingers(sex):
    """over each finger two bones: from the back of the hand to the knuckle, from the knuckle to the next joint - each on its own finger bone, so they move as a hand does"""
    n = nodes(sex); o = []; at = lambda b: np.array(n[b]['g'][10:13]); k_ = 1. if sex == 'm' else .88; j = 0; HV = D.hands(sex, 1)[0]
    def rest(C, u, r):                                                         # (each bone laid on the glove it is worn over, whoever's hand it is)
        o_ = []
        for p in C: d = HV - p; a_ = d @ u; l = np.linalg.norm(d - a_[:, None] * u, axis=1); m = (l < .70) & (np.abs(a_) < 2.2); o_.append(p + u * ((a_[m].max() if m.any() else .85) + r * .42))
        o_ = np.array(o_); o_[1] = o_[1] if (o_[1] - (o_[0] + o_[2]) / 2) @ u > -.1 else (o_[0] + o_[2]) / 2 - u * .1; return o_
    for S, sg in (('R', 1), ('L', -1)):
        hand = at(f'NPC {S} Hand [{S}Hnd]')
        mid = np.mean([at(f'NPC {S} Finger{f}0 [{S}F{f}0]') for f in (1, 2, 3, 4)], 0); along = mid - hand; along /= np.linalg.norm(along); across = at(f'NPC {S} Finger10 [{S}F10]') - at(f'NPC {S} Finger40 [{S}F40]'); up = np.cross(along, across); up *= np.sign(up[0] * sg); up /= np.linalg.norm(up)
        for f in (1, 2, 3, 4):
            a, b, c = [at(f'NPC {S} Finger{f}{i} [{S}F{f}{i}]') for i in (0, 1, 2)]; w0 = a + (hand - a) * .60 + (a - mid) * .16; lift = (1.02, 1.06, 1.02, .92)[f - 1] * k_
            C = rest(np.array([w0, (w0 + a) / 2, a - (a - w0) * .06]), up, .5 * k_); P = K.longbone(C, .42 * k_, .66 * k_, .42 * k_, nu=10, nv=20, side=np.cross(up, a - w0)); o.append(tri(P, j % 3, f'finger{S}{f}0', f'NPC {S} Hand [{S}Hnd]', nif='gauntlets')); j += 1
            u2 = np.cross(np.cross(b - a, up), b - a); u2 /= np.linalg.norm(u2); C = rest(np.array([a + (b - a) * .16, (a + b) / 2, b - (b - a) * .04]), u2, .42 * k_); P = K.longbone(C, .36 * k_, .56 * k_, .38 * k_, nu=10, nv=18, side=np.cross(u2, b - a)); o.append(tri(P, j % 3, f'finger{S}{f}1', f'NPC {S} Finger{f}0 [{S}F{f}0]', nif='gauntlets')); j += 1
        a, b, c = [at(f'NPC {S} Finger0{i} [{S}F0{i}]') for i in (0, 1, 2)]
        for p, q, bn in ((a, b, 0), (b, c, 1)): u2 = up - (b - a) * (up @ (b - a)) / ((b - a) @ (b - a)); u2 = u2 + np.array([0, .9, 0]); u2 -= (q - p) * (u2 @ (q - p)) / ((q - p) @ (q - p)); u2 /= np.linalg.norm(u2); C = rest(np.array([p + (q - p) * .12, (p + q) / 2, q]), u2, .42 * k_); o.append(tri(K.longbone(C, .36 * k_, .55 * k_, .38 * k_, nu=10, nv=18, side=np.cross(u2, q - p)), j % 3, f'finger{S}0{bn}', f'NPC {S} Finger0{bn} [{S}F0{bn}]', nif='gauntlets')); j += 1
    return o
def skullpart(sex, wt):
    import necroarmour as A; Z = np.load(W / 'skull.npz'); V, N = A.skullworld(Z['V'].astype(float)), A.skullworld(Z['N'].astype(float), True); F = Z['F'].astype(int); sw, sh = D.SHEETS['bone']
    if (np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]) * N[F[:, 0]]).sum() < 0: F = F[:, ::-1]
    return dict(name='skull', piece='bone', V=A.shape('skull', V, sex, wt), F=F, UV=Z['UV'] * [1024 / sw, 1024 / sh], N=N, src='cuirass', two=False, alpha=False)
def geometry(sex='m', wt=1., light=True):
    G = _g(sex, wt, light)
    for g in G:                                                                # (the plates under the skull sit in a little, so it rests on them)
        if g['name'] in ('plate1',): c = np.array([15., -5.2, 103.]); g['V'] = c + (g['V'] - c) * [.93, .74, .80]
    return G + [skullpart(sex, wt)] + fingers(sex)
D.geometry = geometry
_weigh = None
def hook():
    """(after necroarmour's own weights) a finger bone on its one bone"""
    global _weigh; _weigh = D.Rig.weigh
    def weigh(s, part, V):
        if part.get('bone'): q = np.zeros((len(V), len(s.names))); q[:, s.ix[part['bone']]] = 1; return q
        return _weigh(s, part, V)
    D.Rig.weigh = weigh
hook(); D.SHEETS['bone'] = (2048, 1024)
def sheet():
    import necroarmour as A; Z = np.load(W / 'skull.npz'); d, n, r, e = [cv2.imread(str(W / f'bone_{k}.png'), -1) for k in ('d', 'n', 'rune', 'edge')]; g = lambda c: (np.clip(A.grade(c.astype(np.float32) / 255), 0, 1) * 255).astype(np.uint8); d[:1024, :1024, :3] = g(Z['d']); d[..., 3] = 255; n[:1024, :1024] = Z['n'][..., ::-1]; r[:] = 0; r[:1024, :1024] = Z['r']; e[:] = 0
    for (x, y), s in zip(TILE, (3, 21, 57)): c, H = K.bonetile(200, 512, s); m = D.nmap(H, .55); d[y:y + 512, x:x + 200, :3] = (np.clip(A.grade(c), 0, 1) * 255).astype(np.uint8); n[y:y + 512, x:x + 200] = ((m * .5 + .5) * 255).astype(np.uint8)[..., ::-1]; [q.__setitem__(np.s_[y - 4:y + 516, x - 4:x + 204], cv2.copyMakeBorder(q[y:y + 512, x:x + 200], 4, 4, 4, 4, cv2.BORDER_REPLICATE)) for q in (d, n)]
    for k, q in (('d', d), ('n', n), ('rune', r), ('edge', e)): cv2.imwrite(str(W / f'bone_{k}.png'), q)
def sheets(): return {pc: (cv2.cvtColor(cv2.imread(str(W / f'{pc}_d.png'), -1), cv2.COLOR_BGRA2RGBA), cv2.imread(str(W / f'{pc}_n.png'))[..., ::-1].copy()) for pc in D.SHEETS}
SOFT = ('hood', 'cowl', 'sash', 'cloak', 'skirtf', 'hipcloth', 'sleeve', 'legs')
def body(sx, T, glow=None):
    import armview as A; from PIL import Image; V_ = ROOT / 'build/vanilla/meshes/actors/character/character assets'; G = geometry(sx); print(sx, sum(len(g['F']) for g in G), 'triangles'); three = lambda q: np.repeat(q[..., None], 3, 2)
    gl = {pc: three(cv2.imread(str(W / f'{pc}_{glow}.png'), 0)) for pc in D.SHEETS} if glow else {}
    S = [A.Shape(g['V'], g['F'], g['UV'], *T[g['piece']], N=g['N'], glow=gl.get(g['piece']), rough=.10 if g['name'].replace('_r', '') in SOFT else .25 if g['piece'] == 'bone' else .6) for g in G]; hv, hf, hu, hn, _ = D.hands(sx); S.append(A.Shape(hv, hf, hu, *T['gauntlets'], N=hn, rough=.25)); fe = '' if sx == 'm' else 'fe'
    for f, t, o in ((f'{fe}malehead', 'build/ngt/g/' + ('MaleHead.dds' if sx == 'm' else 'femalehead.dds'), 0), (f'eyes{fe}male', 'build/vanilla/textures/actors/character/eyes/eyegrey.dds', 1)):
        for V, F, UV in D.skin_shapes(V_ / f'{f}.nif').values(): S.append(A.Shape(V + np.array([0, -1.5, 120.3]) * o, F, [1, 0] * UV + [0, 1] - [0, 1] * UV, np.asarray(Image.open(ROOT / t).convert('RGB')), rough=.15))
    return G, S
def look():
    import armview as A; T = sheets()
    for sx in ('m', 'f') if 'both' in sys.argv else ('f',) if 'f' in sys.argv else ('m',):
        G, S = body(sx, T)
        cv2.imwrite(str(W / f'look_{sx}.jpg'), np.hstack([A.view(S, y, (680, 1300), expo=1.45) for y in (0, 40, 90, 180)]), [1, 92])
        if 'close' in sys.argv: cv2.imwrite(str(W / f'close_{sx}.jpg'), np.vstack([np.hstack([A.view(S, y, (860, 760), at=(0, 0, 104), dist=150, expo=1.45) for y in (0, 50, 180)]), np.hstack([A.view(S, y, (860, 760), at=c, dist=d, expo=1.45) for y, c, d in ((0, (0, 0, 68), 150), (70, (0, 0, 68), 150), (30, (0, 0, 24), 150))])]), [1, 92])
        if 'zoom' in sys.argv: cv2.imwrite(str(W / f'zoom_{sx}.jpg'), np.hstack([A.view(S, y, (860, 900), at=c, dist=d, expo=1.45) for y, c, d in ((20, (12, 0, 108), 75), (90, (28, 0, 72), 60), (-30, (-8, 5, 100), 75))]), [1, 92])
SMOKE, GLOW, EDGE, OVER = (104, 52, 150), (.62, .26, 1.), (.50, .22, .80), (.17, .075, .27)                  # (its mist, its light: another set gives its own)
SUBS = ('Blackened iron, torn violet shroud, old bone', 'The knotwork and the skull\'s eyes glow violet', 'Violet mist drifts off the cloak', 'The torn hems and iron rims light up too')
LOW, HIGH = ('cloak',), ('cowl', 'skull')
def reel():
    """a man and a woman in it, one turn each tier"""
    import armview as A, os; from PIL import Image; T = sheets(); sh = np.asarray(Image.open(ROOT / 'build/doomsword/smoke_sheet.png').convert('RGBA')).copy(); L_ = sh[..., :3].max(2).astype(np.float32) / 255; sh[..., :3] = np.clip((L_[..., None] * .5 + .5) * np.array(SMOKE), 0, 255); who = {}
    for sx in 'mf':
        G, S = body(sx, T, 'rune'); _, E = body(sx, T, 'edge'); q = lambda n: next(g for g in G if g['name'] == n)['V']; c = np.vstack([q(k) for k in LOW]); low = c[c[:, 2] < 66]; m = np.vstack([q(k) for k in HIGH] + [c[c[:, 2] > 92]]); who[sx] = (S, E, low, m)
    R_ = (960, 1080); SEC, FPS = 6, 60; names = ('BASE', 'TIER I', 'TIER II', 'LEGENDARY'); subs = SUBS; r = np.random.default_rng(5); parts = {sx: [] for sx in 'mf'}
    def step(sx, tier, dt):
        L, M = who[sx][2:]
        if tier >= 2:
            for src, rate in ((L, 60), (M, 14)):
                for _ in range(r.poisson(rate * dt)): parts[sx].append([src[r.integers(len(src))] + r.normal(0, .6, 3), np.array([r.normal(0, 2), -r.uniform(1, 5), r.uniform(3, 8)]), 0., r.uniform(1.8, 3.4), r.uniform(2.6, 5.8), r.uniform(0, 16), r.uniform(0, 6.3)])
        for q in parts[sx]: q[2] += dt; q[0] = q[0] + q[1] * dt; q[1] = q[1] * (1 - .35 * dt)
        parts[sx] = [q for q in parts[sx] if q[2] < q[3]] if tier >= 2 else []
    def frame(t):
        tier = min(3, int(t / SEC)); u = t - tier * SEC; ims = []; yaw = 30 - 360 * u / SEC
        for sx in 'mf':
            step(sx, tier, 1 / FPS); S, E, _, _ = who[sx]; kw = dict(yaw=yaw, res=R_, at=(0, -4, 68), dist=344., fov=25, pitch=4., bg=(112, 117, 124), expo=1.7); VP, e = A.view(S, cam=True, **kw); sm = None
            if parts[sx]: sm = np.array([[*q[0], q[4] * (.5 + 1.3 * q[2] / q[3]), .42 * min(1, q[2] / .5) * min(1, (q[3] - q[2]) / 1.2), q[5] + q[2] * 5, q[6] + q[2] * .15] for q in parts[sx]]); sm = sm[np.argsort(-np.linalg.norm(sm[:, :3] - e, axis=1))]
            pul = .72 + .28 * np.sin(t * 2.2); im, g = A.over(S, VP, e, R_, tuple(k * pul for k in GLOW) if tier else (0, 0, 0), sm, sh, col=OVER)
            if tier == 3: g = cv2.max(g, A.over(E, VP, e, R_, EDGE)[1])
            im = im.astype(np.float32) / 255
            if g is not None: g = g.astype(np.float32) / 255; add = g * 2.2 + cv2.GaussianBlur(g, (0, 0), 2.5) * .8 + cv2.resize(cv2.GaussianBlur(cv2.resize(g, None, fx=.25, fy=.25, interpolation=3), (0, 0), 4), R_) * .7; im = 1 - (1 - im) * np.exp(-add)
            ims.append(im)
        im = (np.clip(np.hstack(ims), 0, 1) * 255).astype(np.uint8).copy(); cv2.putText(im, names[tier], (44, 76), cv2.FONT_HERSHEY_TRIPLEX, 1.5, (235, 238, 240), 2, cv2.LINE_AA); cv2.putText(im, subs[tier], (46, 1044), cv2.FONT_HERSHEY_DUPLEX, .8, (205, 208, 212), 1, cv2.LINE_AA); return im
    if 'still' in sys.argv:
        o = []
        for k in range(4):
            for sx in 'mf': [step(sx, k, 1 / 30) for _ in range(90)]
            o.append(frame(k * SEC + (.5, .5, 3.3, 5.6)[k]))
        cv2.imwrite(str(W / 'still.jpg'), np.vstack([np.hstack(o[:2]), np.hstack(o[2:])]), [1, 92]); return
    pr = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '1920x1080', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(W / 'reel.t.mp4')], stdin=subprocess.PIPE)
    for i in range(4 * SEC * FPS): pr.stdin.write(frame(i / FPS).tobytes())
    pr.stdin.close(); pr.wait(); os.replace(W / 'reel.t.mp4', W / 'reel.mp4')
