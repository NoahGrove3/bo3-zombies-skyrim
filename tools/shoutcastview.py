"""the Doomcaller's shout casts seen on the Doomcaller himself: his armour, his sword, the dark he calls (tools/shoutcast.py)"""
import json, subprocess, sys, os
import numpy as np, cv2
import shoutcast as SC
from shoutcast import W, ROOT, sm, FPS
SH = 1 / 60


class Man:
    def __init__(s, first=False):
        import doomarmour as D, armview as A; from PIL import Image; s.A = A; s.D = D; s.rig = D.Rig('m'); s.first = first; s.B = SC.Arms() if first else SC.Body(); s.O = []; nd = s.rig.nodes
        s.bind = np.array([np.r_[np.c_[np.array(nd[n]['g'][1:10]).reshape(3, 3), nd[n]['g'][10:13]], [[0, 0, 0, 1]]] for n in s.rig.names]); T = {pc: (cv2.cvtColor(cv2.imread(str(D.W / f'{pc}_d.png'), -1), cv2.COLOR_BGRA2RGBA), cv2.imread(str(D.W / f'{pc}_n.png'))[..., ::-1].copy()) for pc in D.SHEETS}; three = lambda q: np.repeat(q[..., None], 3, 2); Gl = {pc: three(cv2.imread(str(D.W / f'{pc}_rune.png'), 0)) for pc in D.SHEETS}
        def put(V, F, UV, N, tex, nrm, q, **k): b = np.argsort(-q, 1)[:, :4]; w = np.take_along_axis(q, b, 1); s.O.append((A.Shape(V, F, UV, tex, nrm, N=N, **k), np.c_[V, np.ones(len(V))], N, UV, b, (w / w.sum(1, keepdims=True)).astype(np.float32)))
        n = len(s.rig.names); full = lambda V, P: (np.zeros((len(V), n)))
        for g in D.geometry('m', 1):
            if first and not g['name'].startswith(('sleeve', 'vambrace')): continue
            put(g['V'], g['F'], g['UV'], g['N'], *T[g['piece']], s.rig.weigh(g, g['V']), glow=Gl[g['piece']])
        hv, hf, hu, hn, hi = D.hands('m'); Wt, nm = D.hand_weights('m', 1); q = np.zeros((len(hv), n)); [q.__setitem__((slice(None), s.rig.ix[m]), q[:, s.rig.ix[m]] + Wt[hi, k]) for k, m in enumerate(nm)]; put(hv, hf, hu, hn, *T['gauntlets'], q)
        for f, t, o in () if first else (('malehead', 'build/ngt/g/MaleHead.dds', 0), ('eyesmale', 'build/vanilla/textures/actors/character/eyes/eyegrey.dds', 1)):
            for V, F, UV in D.skin_shapes(ROOT / f'build/vanilla/meshes/actors/character/character assets/{f}.nif').values(): V = V + np.array([0, -1.5, 120.3]) * o; q = np.zeros((len(V), n)); q[:, s.rig.ix['NPC Head [Head]']] = 1; put(V, F, UV, A.normals(V, F), np.asarray(Image.open(ROOT / t).convert('RGB')), None, q, rough=.15)
        # the sword, whole, on its bone
        V, U, N, G = [], [], [], {}; cur = None
        for l in open(ROOT / 'build/doomsword/doom.obj'):
            k = l[:2]
            if k == 'v ': V.append(l.split()[1:4])
            elif k == 'vt': U.append(l.split()[1:3])
            elif k == 'vn': N.append(l.split()[1:4])
            elif k == 'g ': cur = l.split()[1]; G[cur] = []
            elif k == 'f ' and cur.startswith('DB_'): G[cur].append([[int(x) for x in p.split('/')] for p in l.split()[1:4]])
        V, U, N = [np.array(x, float) for x in (V, U, N)]; s.sw = []; sc = 'build/doomsword'
        for part in ('blade', 'hilt'):
            fs = np.concatenate([np.array(v) for g, v in G.items() if v and (('blade' in g) == (part == 'blade'))]) - 1; u, inv = np.unique(fs.reshape(-1, 3), axis=0, return_inverse=True); P, Tx, Nn = V[u[:, 0]], U[u[:, 1]], N[u[:, 2]]; Tx = np.c_[Tx[:, 0], 1 - Tx[:, 1]]; d = cv2.cvtColor(cv2.resize(cv2.imread(str(ROOT / f'{sc}/{part}_d.png')), None, fx=.5, fy=.5, interpolation=3), cv2.COLOR_BGR2RGB); nn = cv2.resize(cv2.imread(str(ROOT / f'{sc}/{part}_n.png')), None, fx=.5, fy=.5, interpolation=3)[..., ::-1].copy(); s.sw.append((A.Shape(P, inv.reshape(-1, 3), Tx, d, nn, N=Nn), P, Nn, Tx))
        n_ = 24; gx = np.linspace(-900, 900, n_ + 1); gv = np.array([(x, y, 0) for y in gx for x in gx], float); a = np.arange((n_ + 1) ** 2).reshape(n_ + 1, -1); f_ = np.stack([a[:-1, :-1], a[:-1, 1:], a[1:, 1:], a[1:, :-1]], -1).reshape(-1, 4); f_ = np.vstack([f_[:, [0, 1, 2]], f_[:, [0, 2, 3]]])
        c_ = cv2.GaussianBlur(np.random.default_rng(2).normal(0, 1, (512, 512)).astype(np.float32), (0, 0), 3); t_ = np.clip(60 + 3 * cv2.GaussianBlur(c_, (0, 0), 6) / cv2.GaussianBlur(c_, (0, 0), 6).std() + 2.5 * c_ / c_.std(), 0, 255); s.floor = A.Shape(gv, f_, gv[:, :2] / 420, np.repeat(t_[..., None], 3, 2).astype(np.uint8), rough=.05, N=np.tile([0, 0, 1.], (len(gv), 1))); s.floor.t.repeat_x = s.floor.t.repeat_y = True; s.sheet = np.asarray(Image.open(ROOT / 'build/doomsword/smoke_sheet.png').convert('RGBA'))
        s.map = [next((i for i, b in enumerate(s.B.B) if b == n), None) for n in s.rig.names]; s.par = [nd[n]['p'] for n in s.rig.names]
    def pose(s, T, Q):
        R, X = s.B.fk(T, Q); s.R, s.X = R, X; G = np.zeros((len(s.rig.names), 4, 4)); mv = {}
        for k, (n, i) in enumerate(zip(s.rig.names, s.map)):
            if i is None: mv[n] = mv.get(s.par[k], np.eye(4)); continue
            m = np.eye(4); m[:3, :3], m[:3, 3] = R[i], X[i]; mv[n] = m @ np.linalg.inv(s.bind[k])
        M = np.stack([mv[n] for n in s.rig.names])
        for sh, V, N, UV, b, w in s.O:
            m = np.einsum('ni,nijk->njk', w, M[b]); Xx = np.einsum('njk,nk->nj', m[:, :3, :], V); Y = np.einsum('njk,nk->nj', m[:, :3, :3], N); sh.b.write(np.hstack([Xx, Y / (np.linalg.norm(Y, axis=1, keepdims=True) + 1e-9), UV]).astype('f4').tobytes())
        for sh, V, N, UV in s.sw: sh.b.write(np.hstack([V @ R[s.B.wp].T + X[s.B.wp], N @ R[s.B.wp].T, UV]).astype('f4').tobytes())
        s.palm = X[s.B.L[2]] + .6 * (X[s.B.b('NPC L Finger20')] - X[s.B.L[2]]); s.mouth = X[s.B.head] + R[s.B.head] @ s.mo if hasattr(s, 'mo') else X[s.B.head]
    def eye(s, res=(1920, 1080), smoke=None, glow=(.5, .58, .64), fov=52.):
        c = s.X[s.B.cam]; import armview as A; old = A.look; A.look = lambda e, a, up=(0, 0, 1): old(c, c + [0, 100, 0], up) if fix[0] else old(e, a, up); fix = [True]
        try: return s.draw(180, res, smoke, glow, at=tuple(c + [0, 100, 0]), dist=100., fov=fov, pitch=0.)
        finally: A.look = old
    def draw(s, yaw, res=(960, 1080), smoke=None, glow=(.5, .58, .64), **k):
        kw = dict(at=(4, 8, 62), dist=330., fov=28., pitch=6., bg=(104, 109, 116), expo=1.7); kw.update(k); S = [o[0] for o in s.O] + [x[0] for x in s.sw]; VP, e = s.A.view(S + [s.floor], yaw, res, cam=True, **kw)
        sm_ = None
        if smoke is not None and len(smoke): sm_ = smoke[np.argsort(-np.linalg.norm(smoke[:, :3] - e, axis=1))]
        im, gl = s.A.over(S, VP, e, res, glow, sm_, s.sheet); im = im.astype(np.float32)
        if gl is not None: gl = gl.astype(np.float32); im = np.clip(im + gl * 1.2 + cv2.GaussianBlur(gl, (0, 0), 5) * .7, 0, 255)
        return im.astype(np.uint8)


class Dark:
    """the black smoke of it: drawn in to the hand, then thrown"""
    def __init__(s, mv): s.mv = mv; s.r = np.random.default_rng(3); s.q = []
    def step(s, t, dt, man):
        r, q = s.r, s.q; palm, mouth = man.palm, man.mouth; f = man.R[man.B.L[2]]; fd = SC.unit(man.X[man.B.b('NPC L Finger20')] - man.X[man.B.L[2]])
        def add(p, v, life, size, al, draw=0): q.append([np.array(p, float), np.array(v, float), 0., life, size, al, r.uniform(0, 16), r.uniform(0, 6.3), draw])
        if .06 < t < .27:
            for _ in range(r.poisson(330 * dt)): d = SC.unit(r.normal(0, 1, 3) * [1, 1, .8]); src = palm if s.mv == 'cast' else palm * [1, 1, .2]; add(src + d * r.uniform(14, 34), -d * 40, .30, r.uniform(1.6, 3.6), .55, 1)
        if s.mv == 'cast' and .29 < t < .62:
            for _ in range(r.poisson((900 if t < .40 else 260) * dt)): add(palm + r.normal(0, 1.6, 3), np.array([0, 1., .06]) * r.uniform(160, 520) + r.normal(0, 26, 3), r.uniform(.35, .75), r.uniform(3, 7), .62)
        if s.mv != 'cast' and .16 < t < .8:
            for _ in range(r.poisson((1500 if t < .5 else 700) * dt)): a = r.uniform(0, 6.283); g = r.uniform(26, 60); add([g * np.cos(a), g * np.sin(a) + 6, 1], [-24 * np.sin(a) - 12 * np.cos(a), 24 * np.cos(a) - 12 * np.sin(a), r.uniform(60, 210)], r.uniform(.6, 1.1), r.uniform(5, 11), .6)
            for _ in range(r.poisson(240 * dt)): add(palm + r.normal(0, 1.2, 3), r.normal(0, 16, 3) + [0, 0, 30], r.uniform(.3, .6), r.uniform(1.8, 4), .55)
        for o in q:
            o[2] += dt
            if o[8]: o[1] += (palm - o[0]) * 28 * dt * 8; o[1] *= 1 - 5 * dt
            o[0] = o[0] + o[1] * dt; o[1] = o[1] * (1 - 3.2 * dt)
        s.q = [o for o in q if o[2] < o[3]]
    def arr(s): return np.array([[*o[0], o[4] * (.5 + 1.5 * o[2] / o[3]), o[5] * min(1, o[2] / .06) * min(1, (o[3] - o[2]) / .22), o[6] + o[2] * 9, o[7]] for o in s.q]) if s.q else None


def main(a):
    m = Man('first' in a); out = W
    if a[0] == 'pose':
        rows = []
        for mv in ('cast', 'raise_'):
            for yaw in [float(x) for x in a[2].split(',')]:
                r = []
                for t in [float(x) for x in a[1].split(',')]: m.pose(*m.B.at(mv, t)); r.append(m.eye((800, 450)) if m.first else m.draw(yaw, (480, 640)))
                rows.append(np.hstack(r))
        cv2.imwrite(str(W / 'pose.jpg'), np.vstack(rows))
    if a[0] in ('reel', 'still'):
        V = [('cast', 58, 'The Call: Creeping Dark, Black Wings, Raven Storm', 1.), ('cast', 205, 'The Call, from behind', 1.), ('cast', None, 'The Call, first person', 1.), ('cast', None, 'The Call, first person - slowed to a third', 1 / 3), ('raise_', 58, 'The Raising: Nightfall, Maw, Shadow Twin', 1.), ('raise_', 205, 'The Raising, from behind', 1.), ('raise_', None, 'The Raising, first person', 1.), ('raise_', None, 'The Raising, first person - slowed to a third', 1 / 3)]
        one = a[1] if len(a) > 1 else ''; V = [V[int(one)]] if one else V; body = Man() if any(v[1] is not None for v in V) else None; arms = Man(True) if any(v[1] is None for v in V) else None; fps = 60; pr = None; f_ = str(W / f'reel{one}.mp4')
        if a[0] == 'reel': pr = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '1280x720', '-r', str(fps), '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', f_], stdin=subprocess.PIPE)
        grab = []
        for mv, yaw, name, sp in V:
            dk = Dark(mv); mn = body if yaw is not None else arms; n = int((.45 / (1 if sp == 1 else 3) + SC.LEN / sp + .5) * fps); t = -.45 / (1 if sp == 1 else 3 / sp)
            for i in range(n):
                live = pr is not None or (sp == 1 and abs(t - .40) < .5 / fps) or (sp == 1 and abs(t - .22) < .5 / fps)
                mn.pose(*mn.B.at(mv, float(np.clip(t, 0, SC.LEN)), int((t + 1) * 30) % 200)); dk.step(t, sp / fps, mn)
                if live:
                    q = dk.arr(); im = mn.eye((1280, 720), smoke=q) if yaw is None else mn.draw(yaw + 6 * np.sin(t), (1280, 720), q, at=(0, 14, 64), dist=300.); cv2.putText(im, name, (36, 56), cv2.FONT_HERSHEY_DUPLEX, .85, (240, 242, 244), 2, cv2.LINE_AA); (pr.stdin.write(im.tobytes()) if pr else grab.append(cv2.resize(im, (960, 540), interpolation=3)))
                t += sp / fps
        if pr: pr.stdin.close(); pr.wait()
        else: cv2.imwrite(str(W / 'still.jpg'), np.vstack([np.hstack(grab[i:i + 2]) for i in range(0, len(grab), 2)]))
