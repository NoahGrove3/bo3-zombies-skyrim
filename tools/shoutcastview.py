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
        if not first:                                     # the mouth: how far each point of the face goes with the jaw (settled over the skin, so it parts at the lips and nowhere else)
            import scipy.sparse as sp, scipy.sparse.linalg as sl; V, F, UV = list(D.skin_shapes(ROOT / 'build/vanilla/meshes/actors/character/character assets/malehead.nif').values())[0]; u, inv = np.unique(V.round(3), axis=0, return_inverse=True); f = inv[F]; f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]; e = np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); m = len(u); L = sp.coo_matrix((1 / np.linalg.norm(u[e[:, 0]] - u[e[:, 1]], axis=1), (e[:, 0], e[:, 1])), (m, m)).tocsr(); L = L + L.T
            x, y, z = u.T; one = (z < 118.35) & (z > 115.5) & (y > 5.6); nil = (z > 119.55) | (y < .8) | (z < 113.2); fx = one | nil; Lp = sp.diags(np.asarray(L.sum(1)).ravel()) - L; w = one.astype(float); w[~fx] = sl.spsolve(Lp[~fx][:, ~fx].tocsc(), -(Lp[~fx][:, fx] @ w[fx])); s.jw = np.clip(w, 0, 1)[inv]; s.face = next(k for k, o in enumerate(s.O) if len(o[1]) == len(V)); s.skin = (V.copy(), F); s.weld = inv
            h = s.rig.ix['NPC Head [Head]']; one_ = lambda n_: (lambda q: (q.__setitem__((slice(None), h), 1), q)[1])(np.zeros((n_, n))); th = np.linspace(0, np.pi, 13); ph = np.linspace(0, 2 * np.pi, 25); C = np.array([[1.55 * np.sin(a) * np.cos(b), 5.9 + 1.75 * np.cos(a), 118.3 + 1.7 * np.sin(a) * np.sin(b)] for a in th for b in ph]); a = np.arange(13 * 25).reshape(13, 25); fc = np.stack([a[:-1, :-1], a[:-1, 1:], a[1:, 1:], a[1:, :-1]], -1).reshape(-1, 4); fc = np.vstack([fc[:, [0, 1, 2]], fc[:, [0, 2, 3]]]); put(C, fc, C[:, :2], A.normals(C, fc), np.full((8, 8, 3), (9, 3, 3), np.uint8), None, one_(len(C)), rough=.3)      # (the dark of the throat)
            s.teeth = []
            for up in (1, 0):
                b = np.linspace(-1.15, 1.15, 57); r = []; g_ = np.abs(np.sin((b + 1.15) / 2.3 * np.pi * 8)) ** .25
                for dz, dy in ((.0, -.16), (.0, .0), (.17, .05), (.34, .04), (.50, -.05)): zz = 119.62 - (.50 - dz) * (.75 + .25 * g_) - .28 if up else 118.42 + (.50 - dz) * (.72 + .22 * g_) - .16; r.append(np.c_[1.18 * np.sin(b), 6.55 + 1.12 * np.cos(b) + dy + .03 * g_, zz])
                P = np.vstack(r); a = np.arange(5 * 57).reshape(5, 57); q_ = np.stack([a[:-1, :-1], a[:-1, 1:], a[1:, 1:], a[1:, :-1]], -1).reshape(-1, 4); q_ = np.vstack([q_[:, [0, 1, 2]], q_[:, [0, 2, 3]]]); tc = np.zeros((8, 256, 3), np.uint8); tc[:] = (np.array([214, 204, 182]) * (.45 + .55 * np.abs(np.sin(np.linspace(0, np.pi * 8, 256))) ** .3)[:, None]).astype(np.uint8); put(P, q_, np.c_[np.tile((b + 1.15) / 2.3, 5), np.repeat(np.linspace(.1, .9, 5), 57)], A.normals(P, q_), tc, None, one_(len(P)), rough=.35); s.teeth.append((len(s.O) - 1, P.copy(), up))
        s.map = [next((i for i, b in enumerate(s.B.B) if b == n), None) for n in s.rig.names]; s.par = [nd[n]['p'] for n in s.rig.names]
    def even(s, P, F): n = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); w = np.zeros((s.weld.max() + 1, 3)); [np.add.at(w, s.weld[F[:, k]], n) for k in range(3)]; q = w[s.weld]; return q / (np.linalg.norm(q, axis=1, keepdims=True) + 1e-9)      # (one light across the face's seams)
    def jaw(s, k):                                     # the jaw dropped on its hinge, the lips drawn back off the teeth
        if s.first: return
        a = np.radians(-25 * k); c, n = np.cos(a), np.sin(a); H = np.array([0, 1.2, 120.6]); tn = lambda P: (P - H) @ np.array([[1, 0, 0], [0, c, -n], [0, n, c]]).T + H; V, F = s.skin; P = V + (tn(V) - V) * s.jw[:, None]; d = np.exp(-(((V[:, 2] - 119.2) / 1.1) ** 2 + (V[:, 0] / 2.6) ** 2)) * (V[:, 1] > 6.5) * (1 - s.jw); P[:, 2] += .30 * k * d; P[:, 1] += .12 * k * d; br = np.exp(-(((V[:, 2] - 123.9) / .8) ** 2 + ((np.abs(V[:, 0]) - 1.2) / 1.2) ** 2)) * (V[:, 1] > 6); P[:, 2] -= .34 * k * br
        o = s.O[s.face]; s.O[s.face] = (o[0], np.c_[P, np.ones(len(P))], s.even(P, F), *o[3:])
        for i, P, up in s.teeth: o = s.O[i]; s.O[i] = (o[0], np.c_[P if up else tn(P), np.ones(len(P))], *o[2:])
    def pose(s, T, Q):
        R, X = s.B.fk(T, Q); s.R, s.X = R, X; G = np.zeros((len(s.rig.names), 4, 4)); mv = {}
        for k, (n, i) in enumerate(zip(s.rig.names, s.map)):
            if i is None: mv[n] = mv.get(s.par[k], np.eye(4)); continue
            m = np.eye(4); m[:3, :3], m[:3, 3] = R[i], X[i]; mv[n] = m @ np.linalg.inv(s.bind[k])
        M = np.stack([mv[n] for n in s.rig.names])
        for sh, V, N, UV, b, w in s.O:
            m = np.einsum('ni,nijk->njk', w, M[b]); Xx = np.einsum('njk,nk->nj', m[:, :3, :], V); Y = np.einsum('njk,nk->nj', m[:, :3, :3], N); sh.b.write(np.hstack([Xx, Y / (np.linalg.norm(Y, axis=1, keepdims=True) + 1e-9), UV]).astype('f4').tobytes())
        for sh, V, N, UV in s.sw: sh.b.write(np.hstack([V @ R[s.B.wp].T + X[s.B.wp], N @ R[s.B.wp].T, UV]).astype('f4').tobytes())
        s.palm = X[s.B.L[2]] + .6 * (X[s.B.b('NPC L Finger20')] - X[s.B.L[2]]); 
        if s.first: c = X[s.B.cam]; s.mouth, s.way = c + [0, 7, -9], np.array([0, 1., 0])
        else: M_ = mv['NPC Head [Head]']; s.mouth = (M_ @ np.array([0, 9.2, 118.2, 1]))[:3]; s.way = SC.unit(M_[:3, :3] @ np.array([0, 1, -.12]))
    def eye(s, res=(1920, 1080), smoke=None, glow=(.5, .58, .64), fov=52.):
        c = s.X[s.B.cam]; import armview as A; old = A.look; A.look = lambda e, a, up=(0, 0, 1): old(c, c + [0, 100, 0], up) if fix[0] else old(e, a, up); fix = [True]
        try: return s.draw(180, res, smoke, glow, at=tuple(c + [0, 100, 0]), dist=100., fov=fov, pitch=0.)
        finally: A.look = old
    def draw(s, yaw, res=(960, 1080), smoke=None, glow=(.5, .58, .64), **k):
        kw = dict(at=(4, 8, 62), dist=330., fov=28., pitch=6., bg=(104, 109, 116), expo=1.7); kw.update(k); S = [o[0] for o in s.O] + [x[0] for x in s.sw]; VP, e = s.A.view(S + [s.floor], yaw, res, cam=True, **kw); s.VP = VP
        sm_ = None
        if smoke is not None and len(smoke): sm_ = smoke[np.argsort(-np.linalg.norm(smoke[:, :3] - e, axis=1))]
        im, gl = s.A.over(S, VP, e, res, glow, sm_, s.sheet); im = im.astype(np.float32)
        if gl is not None: gl = gl.astype(np.float32); im = np.clip(im + gl * 1.2 + cv2.GaussianBlur(gl, (0, 0), 5) * .7, 0, 255)
        return im.astype(np.uint8)


class Yell:
    """no smoke: the air itself struck by the voice - two thin rings of pressure racing out of the mouth, bending what is behind them, a puff of cold breath and a few flecks of spit and frost"""
    def __init__(s, mv): s.mv = mv; s.r = np.random.default_rng(3); s.q = []; s.rings = []; s.done = 0
    def step(s, t, dt, man):
        r = s.r; near = .5 if man.first else 1.
        for k, a in enumerate((SC.HIT, SC.HIT + .07)):
            if t >= a and s.done == k: s.done += 1; s.rings.append([man.mouth.copy(), man.way.copy(), 0., 1. - .35 * k])
        for g in s.rings: g[2] += dt
        s.rings = [g for g in s.rings if g[2] < .34]
    def arr(s): return None
    def bend(s, im, VP, res):
        """the rings on the picture: what is behind them shifted, their near edge a little light"""
        H, W_ = im.shape[:2]; q = 2; m = np.zeros((H // q, W_ // q), np.float32); th = np.linspace(0, 2 * np.pi, 97)
        for c, w, a, k in s.rings:
            f = a / .34; d = 230 * (1 - (1 - f) ** 1.7); rad = 5 + 62 * f ** .8; u = SC.unit(np.cross(w, (0, 0, 1))); v = np.cross(u, w); P = c + w * d + rad * (np.cos(th)[:, None] * u + np.sin(th)[:, None] * v); h = np.c_[P, np.ones(97)] @ VP.T
            if (h[:, 3] <= 1).any(): continue
            xy = np.c_[(h[:, 0] / h[:, 3] * .5 + .5) * W_, (.5 - h[:, 1] / h[:, 3] * .5) * H] / q; l = np.zeros_like(m); r = np.ptp(xy[:, 0]) + np.ptp(xy[:, 1]); cv2.polylines(l, [np.round(xy * 8).astype(np.int32)], True, 1., max(1, int(r * .030)), cv2.LINE_AA, 3); m += cv2.GaussianBlur(l, (0, 0), max(1.2, r * .014)) * k * (1 - f) ** .8 * min(1, a / .02)
        if m.max() < 1e-3: return im
        m = cv2.resize(m, (W_, H), interpolation=cv2.INTER_LINEAR); gx, gy = cv2.Sobel(m, cv2.CV_32F, 1, 0, ksize=5) / 32, cv2.Sobel(m, cv2.CV_32F, 0, 1, ksize=5) / 32; yy, xx = np.mgrid[0:H, 0:W_].astype(np.float32); o = cv2.remap(im, xx - gx * 150, yy - gy * 150, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype(np.float32); li = (gx * -.5 + gy * -.8) * 330; return np.clip(o + np.clip(li, -5, 7)[..., None] * (.94, 1., 1.) , 0, 255).astype(np.uint8)


def main(a):
    m = Man('first' in a); out = W
    if a[0] == 'pose':
        rows = []
        for mv in ('cast', 'raise_'):
            for yaw in [float(x) for x in a[2].split(',')]:
                r = []
                for t in [float(x) for x in a[1].split(',')]: m.jaw(SC.jaw(mv, t)); m.pose(*m.B.at(mv, t)); r.append(m.eye((800, 450)) if m.first else m.draw(yaw, (480, 640)))
                rows.append(np.hstack(r))
        cv2.imwrite(str(W / 'pose.jpg'), np.vstack(rows))
    if a[0] in ('reel', 'still'):
        clips = []; V = [('cast', 58, 'The Roar: Creeping Dark, Black Wings, Raven Storm', 1.), ('cast', 205, 'The Roar, from behind', 1.), ('cast', None, 'The Roar, first person', 1.), ('cast', None, 'The Roar, first person - slowed to a third', 1 / 3), ('raise_', 58, 'The Howl: Nightfall, Maw, Shadow Twin', 1.), ('raise_', 205, 'The Howl, from behind', 1.), ('raise_', None, 'The Howl, first person', 1.), ('raise_', None, 'The Howl, first person - slowed to a third', 1 / 3)]
        one = a[1] if len(a) > 1 else ''; V = [V[int(one)]] if one else V; body = Man() if any(v[1] is not None for v in V) else None; arms = Man(True) if any(v[1] is None for v in V) else None; fps = 60; pr = None; f_ = str(W / f'reel{one}.mp4')
        if a[0] == 'reel': pr = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '1920x1080', '-r', str(fps), '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', f_], stdin=subprocess.PIPE)
        grab = []
        for mv, yaw, name, sp in V:
            dk = Yell(mv); mn = body if yaw is not None else arms; n = int((.45 / (1 if sp == 1 else 3) + SC.LEN / sp + .5) * fps); t = -.45 / (1 if sp == 1 else 3 / sp); t = round(t * fps / sp) * sp / fps
            clips.append((mv, sp, sum(c[3] for c in clips), n, -t / sp)) 
            for i in range(n):
                live = pr is not None or (sp == 1 and abs(t - .20) < .5 / fps) or (sp == 1 and abs(t - .08) < .5 / fps)
                mn.jaw(SC.jaw(mv, float(np.clip(t, 0, SC.LEN)))); mn.pose(*mn.B.at(mv, float(np.clip(t, 0, SC.LEN)), int((t + 1) * 30) % 200)); dk.step(t, sp / fps, mn)
                if live:
                    q = dk.arr(); im = mn.eye((1920, 1080), smoke=q, fov=52. + 4.5 * float(np.exp(-max(0, t - SC.HIT) * 9)) * (t > SC.HIT - .02)) if yaw is None else mn.draw(yaw + 6 * np.sin(t), (1920, 1080), q, at=(0, 16, 88 if yaw < 90 else 72), dist=185. if yaw < 90 else 270.); im = dk.bend(im.copy(), mn.VP, None); cv2.putText(im, name, (54, 84), cv2.FONT_HERSHEY_DUPLEX, 1.2, (240, 242, 244), 2, cv2.LINE_AA); (pr.stdin.write(im.tobytes()) if pr else grab.append(cv2.resize(im, (960, 540), interpolation=3)))
                t += sp / fps
        if pr:
            pr.stdin.close(); pr.wait(); import voidsounds as VS, wave; T_ = np.zeros(int(sum(c[3] for c in clips) / fps * 44100) + 44100)
            for j, (mv, sp, at, n, lead) in enumerate(clips):          # (the yell and its sound on one frame; slowed, the sound stays off)
                if sp != 1: continue
                w = wave.open(str(ROOT / f"assets/sound/v2/30_Dec24/yell_{'roar' if mv == 'cast' else 'howl'}_{1 + j % 2}.wav")); a_ = np.frombuffer(w.readframes(w.getnframes()), '<i2') / 32768.; k = int((at / fps + lead + SC.HIT - .02) * 44100); a_ = a_[:len(T_) - k]; T_[k:k + len(a_)] += a_
            with wave.open('/tmp/im/yell.wav', 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(44100); w.writeframes((np.clip(T_, -1, 1) * 32767).astype('<i2').tobytes())
            os.replace(f_, f_ + '.v.mp4'); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f_ + '.v.mp4', '-i', '/tmp/im/yell.wav', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', f_], check=True); os.remove(f_ + '.v.mp4')
        else: cv2.imwrite(str(W / 'still.jpg'), np.vstack([np.hstack(grab[i:i + 2]) for i in range(0, len(grab), 2)]))
