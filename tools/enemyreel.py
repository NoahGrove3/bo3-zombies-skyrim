"""the Risen's reel, shot by shot: python3 tools/enemyreel.py <shot> [still t1,t2,..]   -> build/enemy/s_<shot>.mp4 (TEX=1024 for quick looks)"""
import sys, numpy as np, cv2, json
import enemyfilm as FF, enemycut as K, enemystage as ST
from enemyfilm import A, M, BG
from enemy import W as WK, ROOT
FF.A.P['fog'] = (*[c / 255 for c in BG], 560.)
sm = lambda u: (lambda u: u * u * (3 - 2 * u))(np.clip(u, 0, 1)); mix = lambda a, b, k: np.asarray(a, float) * (1 - k) + np.asarray(b, float) * k
class Dead:
    def __init__(s, who, fn, off=(0, 0, 0), t0=0., k=None): s.k = k or dict(ironbound=1.2, bloated=1.06).get(who, 1.); s.rig, s.S, s.sk = FF.load(who); [setattr(x, 'tint', (.62, .60, .60)) for x in s.S if who == 'ember']; s.who, s.fn, s.off, s.t0 = who, fn(s.rig), np.array(off, float), t0; s.t = None
    def at(s, t, dt=1 / 60.):
        W = s.rig.pose(s.fn(t + s.t0)); W[:, :3] *= s.k; s.sk.put(W, None if s.t is None or abs(t - s.t) > .2 else max(dt, 1e-3), s.off); s.t = t; W = W.copy(); W[:, :3, 3] += s.off; s.W = W; return s.S
    def bone(s, k): return s.W[next(i for i, n in enumerate(s.rig.names) if k in n)][:3, 3]
WALK = lambda seed=0, up=0, T=3.1, v=54.: lambda r: M.Motion(r, lambda t: M.shamble(t, T, v, seed, up), T, v=v)
SPRINT = lambda r: M.Motion(r, M.sprint, 1.16, hand=(4.2, .5), head=(4., .5), v=285.)
ONCE = lambda f, T: lambda r: M.Motion(r, f, T, False, hand=(7.5, .62), head=(4.5, .5))
EMBER = lambda r: M.Motion(r, M.ember, 3.8, v=34.)
def sword():
    import sicklelook as L; D = ROOT / 'build/doomsword'; V_, T_, N_, Gr = L.load_obj(D / 'doom.obj'); o = []; T = {n: [cv2.resize(cv2.imread(str(D / f'{n}_{x}.png'))[..., :3], (2048, 2048), interpolation=cv2.INTER_AREA)[..., ::-1].copy() for x in 'dn'] for n in ('blade', 'hilt')}
    for k, f in Gr.items():
        if not k.startswith('DB_'): continue
        I = f.reshape(-1, 3); n = 'blade' if 'blade' in k else 'hilt'; V, UV, N = V_[I[:, 0]], np.c_[T_[I[:, 1]][:, 0], 1 - T_[I[:, 1]][:, 1]], N_[I[:, 2]]; s = A.Shape(V, np.arange(len(V)).reshape(-1, 3), UV, *T[n], rough=1.3, N=N); s.tint = (1.6, 1.6, 1.7); s.V0, s.N0, s.UV0 = V * 1.25, N, UV; o.append(s)
    return o
def place(sw, axis, lead, at):
    a = axis / np.linalg.norm(axis); l = lead - a * (lead @ a); l /= np.linalg.norm(l); R = np.c_[l, a, np.cross(l, a)]
    for s in sw: s.b.write(np.hstack([s.V0 @ R.T + at, s.N0 @ R.T, s.UV0]).astype('f4').tobytes())
def shapes(c, d, char=0.):
    par = {p['name']: s for p, s in zip(d.sk.parts, d.S)}; sh = []
    for q in c.out:
        if q['name'] == 'cap': sh.append(A.Shape(q['V'], q['F'], q['UV'], q['tex'][..., [2, 1, 0, 3]], q['nrm'], rough=.35)); continue
        s = par[q['name']]; b = A.Shape(q['V'], q['F'], q['UV'], np.full((2, 2, 4), 255, np.uint8)); b.t, b.n, b.g, b.rough, b.tint = s.t, s.n, s.g, s.rough, s.tint; sh.append(b)
    return sh
def run(name, N, draw, stills=None, cap='', sub=''):
    ov = ST.caption(cap, sub=sub)
    if stills is not None:
        o = []; st = sorted(int(x * 60) for x in stills)
        for i in range(st[-1] + 1):
            im = draw(i, i in st)
            if i in st: o.append(cv2.resize(im, (960, 540), interpolation=cv2.INTER_AREA))
        while len(o) % 3: o.append(o[-1] * 0)
        cv2.imwrite(f'/tmp/im/{name}.jpg', np.vstack([np.hstack(o[i:i + 3]) for i in range(0, len(o), 3)])); return
    f = ST.Film(WK / f's_{name}.mp4')
    for i in range(N): f.put(draw(i, True), min(1, (i + 1) / 10, (N - i) / 10), ov)
    f.end(); print(name, 'filmed', flush=True)
RES = (1920, 1080); view = lambda S, cam, **k: ST.frame(S, cam, RES, BG, **{**dict(expo=.93), **k})
def face(who, cap, sub, yaw=(-34, 30)):
    def go(st):
        d = Dead(who, WALK(2, 0) if who != 'ember' else EMBER); fl = ST.Floor(); B = Burning(d) if who == 'ember' else None; ST.lights([])
        def draw(i, real):
            t = i / 60; S = d.at(t); d.sk.t = t; h = d.bone('Head [Head]'); u = sm(t / 3.4); cam = dict(yaw=yaw[0] + (yaw[1] - yaw[0]) * u, at=tuple(np.array([d.bone('Spn2')[0] * .5, 6, 0]) + [0, 0, 118 - 6 * (1 - u)]), dist=126 - 16 * u, fov=30, pitch=2); FF.roll(fl.S, (34 if B else 54) * t); kw = {}
            if B: kw = B.step(1 / 60., t)
            return view(S + fl.shapes(), cam, **kw) if real else None
        run('face_' + who, int(3.2 * 60), draw, st, cap, sub)
    return go
class Burning:
    """fire that lives on him: licks off his shoulders, arms and back, smoke over them, sparks, his own light"""
    def __init__(s, d): s.d = d; s.f, s.m, s.k = ST.Bits(1), ST.Bits(2), ST.Bits(3); s.r = np.random.default_rng(5); s.gain = 1.
    def step(s, dt, t, src=None, amount=1.):
        P, N = src if src is not None else (np.vstack([s.d.sk.now[i][0] for i, p in enumerate(s.d.sk.parts) if p['name'] in ('head', 'limbs', 'tunic')]), np.vstack([s.d.sk.now[i][1] for i, p in enumerate(s.d.sk.parts) if p['name'] in ('head', 'limbs', 'tunic')])); g = s.gain * amount
        # tongues rooted in him: each keeps its place on his body, burns up and dies down on its own beat, and leans back as he moves
        if not hasattr(s, 'a') or len(P) != s.np: s.np = len(P); w = np.clip(.30 + N[:, 2] * .8 - .25 * N[:, 1], .04, 1) * np.clip((P[:, 2] - 46) / 60, .06, 1) * np.where(P[:, 2] > 124, .22, 1); s.a = s.r.choice(len(P), 330, p=w / w.sum()); s.ph = s.r.uniform(0, 32, 330); s.sz = s.r.uniform(2.4, 6.6, 330) * (1 + .15 * (P[s.a, 2] > 112)); s.bt = s.r.uniform(.5, 1.5, 330); s.old = P[s.a].copy(); s.lean = np.zeros((330, 3))
        q = P[s.a]; s.lean += ((q - s.old) / dt * -.05 - s.lean) * .12; s.old = q.copy(); on = np.clip(.62 + .55 * np.sin(t * 2.6 * s.bt + s.ph), 0, 1); hs = s.sz * (.55 + .6 * on) * (.65 + .35 * min(g, 2.6)); top = q + N[s.a] * .4 + np.c_[s.lean[:, :2] * .5, hs * 1.32]; s.tg = np.c_[top, np.ones((330, 3)) * (.50 + .20 * (g - 1)), hs, on * min(g, 1.5), s.ph + t * 26 * (.8 + .3 * s.bt), .10 * np.sin(t * 5 * s.bt + s.ph), np.full(330, 1.55)]
        n = s.r.poisson(26 * dt * g); j = s.r.integers(0, len(P), 6 * n + 1); w = np.clip(.35 + N[j, 2], .05, 1) * np.clip((P[j, 2] - 60) / 60, .05, 1); j = j[s.r.random(len(j)) < w][:n]; n = len(j)
        if n: s.f.add(P[j] - N[j] * .5, N[j] * 4 + np.c_[s.r.normal(0, 4, (n, 2)), s.r.uniform(16, 34, n)], (1., .92, .85), s.r.uniform(2.6, 5.2, n), s.r.uniform(.28, .5, n), tall=1.7)
        n = s.r.poisson(46 * dt * g); j = s.r.integers(0, len(P), n)
        if n: s.m.add(P[j], N[j] * 14 + np.c_[s.r.normal(0, 14, (n, 2)), s.r.uniform(25, 80, n)], (1., .42, .08), s.r.uniform(.16, .42, n), s.r.uniform(.7, 1.9, n))
        n = s.r.poisson(9 * dt * g); j = s.r.integers(0, len(P), n)
        if n: s.k.add(P[j] * [1, 1, 0] + [0, -4, 1] * np.c_[P[j, 2] * 0 + 1, P[j, 2] * 0 + 1, np.maximum(P[j, 2], 104)], np.c_[s.r.normal(0, 5, (n, 2)), s.r.uniform(28, 46, n)], (.030, .028, .028), s.r.uniform(9, 15, n), s.r.uniform(1.6, 2.6, n), spin=s.r.uniform(-.4, .4, n))
        s.f.step(dt, 55, .8, 14); s.m.step(dt, -12, .7, 46); s.k.step(dt, 6, .3, 8); fk = 1 + .16 * np.sin(t * 17) + .12 * np.sin(t * 29 + 1) + .08 * np.sin(t * 47); c = P[::997].mean(0)
        ST.lights([(c + [0, 26, 0], np.array([2.6, .95, .22]) * fk * g), (c * [1, 1, 0] + [0, 30, 26], np.array([2.2, .8, .18]) * fk * g), (c + [0, -30, 10], np.array([1.4, .5, .12]) * fk * g)])
        for S in s.d.S: S.gc = (1.5 * fk * s.gain,) * 3
        return dict(tongues=s.tg, smoke=s.k.arr((.8, 2.6), 3., .13, .25, .6), fire=s.f.arr((.55, 1.15), 26., .6, .12, .55), motes=s.m.arr((1, .4), 0, 1.4, .05, .5), bloom=.5)
def hands(st):
    d = Dead('farmer', WALK(3, 1)); fl = ST.Floor(); ST.lights([])
    def draw(i, real):
        t = i / 60; S = d.at(t); h = d.bone('R Finger20'); FF.roll(fl.S, 54 * t); return view(S + fl.shapes(), dict(yaw=58 - 26 * sm(t / 3.4), at=tuple(h * .9 + [0, 0, 1]), dist=112, fov=24, pitch=6)) if real else None
    run('hands', int(3.4 * 60), draw, st, 'The hands', 'closing toward the palm')
def horde(st):
    ds = [Dead('farmer', WALK(0, 0), (-50, 10, 0)), Dead('guard', WALK(3, 1), (2, 26, 0), 1.1), Dead('miner', WALK(7, 2), (52, -2, 0), 2.0)]; fl = ST.Floor(); ST.lights([])
    def draw(i, real):
        t = i / 60; S = sum((d.at(t) for d in ds), []); FF.roll(fl.S, 54 * t); u = sm((t - 2.5) / 3); return view(S + fl.shapes(), dict(yaw=-14 + 62 * u, at=(0, 14, 64), dist=325 - 10 * u, fov=27, pitch=4)) if real else None
    run('horde', int(6.4 * 60), draw, st, 'Shamble', 'each to his own step')
def sprint(st):
    d = Dead('miner', SPRINT); fl = ST.Floor(); ST.lights([])
    def draw(i, real):
        t = i / 60; S = d.at(t); FF.roll(fl.S, 285 * t); u = sm((t - 1.3) / 2); return view(S + fl.shapes(), dict(yaw=10 + 80 * u, at=(0, 14, 66), dist=330, fov=27, pitch=3)) if real else None
    run('sprint', int(4.2 * 60), draw, st, 'Sprint')
def strikes(st):
    d = Dead('guard', ONCE(M.swipe, .95)); b = ONCE(M.flurry, 1.4)(d.rig); a = d.fn; fl = ST.Floor(); ST.lights([]); L = [(a, 1.15, 1., 58), (a, 1.15, 1., 3), (b, 1.6, 1., 60), (b, 1.6, 1., 3), (b, 3.6, .42, 32)]; E = np.cumsum([0] + [x[1] for x in L])
    def draw(i, real):
        t = i / 60; k = min(int(np.searchsorted(E, t, 'right')) - 1, len(L) - 1); d.fn = L[k][0]; S = d.at((t - E[k]) * L[k][2], L[k][2] / 60); y = L[k][3]; cam = dict(yaw=y, at=(0, 34, 98), dist=150, fov=55, pitch=6) if y == 3 else dict(yaw=y, at=(0, 22, 70), dist=330 if y > 40 else 270, fov=27, pitch=4); return view(S + fl.shapes(), cam) if real else None
    run('strikes', int(E[-1] * 60), draw, st, 'Swipe, then both hands', 'side, your eyes, slowed down')
def kill(name, who, fn, plane, cap, sub, yaw=(28, 62), pre=.9, push=95., close=None, turn=1., sync=0.):
    """walks in, is cut through, falls; then the same again slowly, closer"""
    def go(st):
        d = Dead(who, fn); fl = ST.Floor(); ST.lights([]); d.at(pre - .03 + sync); d.at(pre + sync); W = d.W.copy(); o, n, al = plane(d); n = n / np.linalg.norm(n); c = K.Cut(d.rig, d.sk, W, [(o, n, al)]); face_ = np.array([0, 1., 0]); ax0 = -face_ + n * (face_ @ n); ax0 /= np.linalg.norm(ax0); ld = np.cross(n, ax0) * turn; W2 = d.rig.pose(d.fn(pre + sync + .02)); main = [k for k in c.nodes if k[1] == 0]
        def vel(nd, ctr):
            b = np.array([0, 30., 0]); up = nd[1] == 0; return np.r_[b * .6 + (ld * push + n * push * .42 if up else ld * 16 - n * 5), (n * turn * 1.7 + ax0 * .7) if up else -n * turn * .12]
        FPS = 240; X = c.fall(vel, 3.4, fps=FPS, tone=.30, hold=.06); sh = shapes(c, d); sw = sword(); T1, T2 = pre + 3.1, 4.3; sl = .20; st0 = -.07; state = {}
        def world(tau, dt, key):
            if state.get('k') != key: state.update(k=key, B=ST.Blood(fl, 3), done=False); fl.a[:] = 0; fl.c[:] = 0; fl.dirty = True
            B = state['B']
            if tau >= 0:
                i = int(tau * FPS); c.put(i, sh); q = c.capat(i)
                if not state['done']:
                    state['done'] = True
                    for ctr, out, ar, r in q: m = int(np.clip(ar * 1.5, 30, 330)); r_ = r * .75; pts = ctr + B.r.normal(0, .5, (60, 3)) * r_; pts -= np.outer((pts - ctr) @ out, out); B.spray(pts, ld * 210 + out * 50 + np.array([0, 0, 60]), m, (.05, .36), .34); B.spray(pts, out * 120 + ld * 60, m // 2, (.05, .28), .5)
                for ctr, out, ar, r in q:
                    m = B.r.poisson(min(ar, 240) * 2.2 * np.exp(-tau / .55) * dt * (1 if ar > 60 else 1.6))
                    if m: pts = ctr + B.r.normal(0, .42, (m, 3)) * r; pts -= np.outer((pts - ctr) @ out, out); B.spray(pts, out * 34 * np.exp(-tau) + np.array([0, 0, -8.]), m, (.05, .24), .5)
                    if ctr[2] < 13 and tau > .7 and B.r.random() < dt * 9: fl.pool(ctr[0] + out[0] * 3 + B.r.normal(0, 1.5), ctr[1] + out[1] * 3 + B.r.normal(0, 1.5), min(r, 7) * (.35 + .40 * min(tau - .7, 2.2)))
                B.step(dt); S = sh
            else: S = d.at(pre + tau + sync, dt); B.step(dt)
            B.draw(); S = S + [B.S]
            u = tau / .20
            if -1.1 < u < 1.5: a = np.radians(-2 + 118 * (u if u < .6 else .6 + (u - .6) * .55)); ax = ax0 * np.cos(a) + ld * np.sin(a); hnd = o - ax0 * 92; S = S + sw; place(sw, ax, -ax0 * np.sin(a) + ld * np.cos(a), hnd + ax * 24)
            return S
        def follow(tau, c0, dt_):
            if tau < 0: g = o + [0, 0, 2]
            else: q = [x for x in c.capat(int(tau * FPS)) if x[2] > 60] or c.capat(int(tau * FPS)); g = np.mean([x[0] for x in q], 0)
            f = state.setdefault('f', np.array(g, float)); f += (g - f) * .07; return f + np.array([0, 0, 3.])
        def draw(i, real):
            t = i / 60
            if t < T1: tau = t - pre; S = world(tau, 1 / 60., 0); cam = dict(yaw=yaw[0], at=(6 * sm(tau), 6, 62 - 20 * sm((tau - .3) / 1.1)), dist=345, fov=27, pitch=5 + 5 * sm(tau / 1.5))
            else: tau = st0 + (t - T1) * sl; S = world(tau, sl / 60., 1); c0, c1, ds = close; u = sm((tau - .02) / .6); cam = dict(yaw=yaw[1] - 9 * (t - T1) / T2, at=tuple(follow(tau, c0, dt_=sl / 60.)), dist=ds, fov=27, pitch=13)
            return view(S + fl.shapes(), cam) if real else None
        run('kill_' + name, int((T1 + T2) * 60), draw, st, cap, sub)
    return go
BLAST = lambda b: [(b('[Neck]') * .7 + b('Head [Head]') * .3, np.array([.15, .1, 1.]), ('hd',)), (b('L UpperArm') * .65 + b('L Forearm [') * .35, b('L Forearm [') - b('L UpperArm'), ('Lua', 'Lfa', 'Lhd')), (b('R UpperArm') * .6 + b('R Forearm [') * .4, b('R Forearm [') - b('R UpperArm'), ('Rua', 'Rfa', 'Rhd')), (b('Spn1') + [0, 4, 1], np.array([-.32, .18, 1.]), None), (b('R Thigh') * .5 + b('R Calf') * .5, b('R Calf') - b('R Thigh'), ('Rth', 'Rcf', 'Rft'))]
def blast(name, who, fn, cap, sub, pre, walkv, own):
    """own: he bursts by himself; else a fireball does it"""
    def go(st):
        d = Dead(who, fn); fl = ST.Floor(); ST.lights([]); d.at(pre - .02); d.at(pre); c = K.Cut(d.rig, d.sk, d.W.copy(), BLAST(d.bone), char=1.); src = d.bone('Spn1') + np.array([0, 2., 0] if own else [4, 26., -4]); r = np.random.default_rng(3)
        def vel(nd, ctr): v = ctr - src; L = np.linalg.norm(v); k = (250 if own else 205) / (1 + L / 60); q = v / (L + 1e-6) * k + np.array([0, 0 if own else -80, 105.]); return np.r_[q * (.45 if nd[0] in ('pel', 'Lth', 'Rth', 'Lcf', 'Rcf', 'Lft', 'Rft') and nd[1] == 31 - 0 * 1 else 1), r.normal(0, 4.5, 3)]
        X = c.fall(vel, 3.6, tone=.05, hold=0.); sh = shapes(c, d); BN = Burning(d); f, m, k = ST.Bits(7), ST.Bits(8), ST.Bits(9); B = ST.Blood(fl, 5); s8 = {'b': False}
        for s in sh: s.tint = (.45, .42, .40) if not own else (.62, .60, .60)
        def draw(i, real):
            t = i / 60; tau = t - pre; dt = 1 / 60.; kw = {}
            if tau < 0:
                S = d.at(t); FF.roll(fl.S, walkv * t)
                if own: BN.gain = 1 + 1.6 * sm((t - pre + 1.1) / 1.1); kw = BN.step(dt, t)
                elif tau > -.42: p = src + np.array([10, 330., 26]) * (-tau / .42) ** 1.05; n = 5; f.add(p + r.normal(0, 2, (n, 3)), np.array([0, -300., 0]) + r.normal(0, 18, (n, 3)), (1, .95, .9), r.uniform(6, 11, n), r.uniform(.10, .26, n), tall=1.); m.add(p + r.normal(0, 3, (4, 3)), np.array([0, -200., 0]) + r.normal(0, 60, (4, 3)), (1, .5, .12), .4, .5); ST.lights([(p, (3.2, 1.25, .3))])
            else:
                if not s8['b']:
                    s8['b'] = True; n = 74 if own else 54; v = r.normal(0, 1, (n, 3)); v /= np.linalg.norm(v, axis=1, keepdims=True); v[:, 2] = np.abs(v[:, 2]) * .9 + .1; f.add(src + v * 8, v * r.uniform(60, 330, (n, 1)), (.42, .40, .38), r.uniform(14, 34, n), r.uniform(.30, .95, n), tall=1.); n = 420; v = r.normal(0, 1, (n, 3)); v /= np.linalg.norm(v, axis=1, keepdims=True); v[:, 2] += .35; m.add(src + v * 6, v * r.uniform(80, 520, (n, 1)), (1., .46, .10), r.uniform(.22, .7, n), r.uniform(.5, 2.4, n)); n = 34; v = r.normal(0, 1, (n, 3)); k.add(src + v * 12, v * 42 + [0, 0, 40], (.035, .031, .030), r.uniform(20, 34, n), r.uniform(1.6, 3.2, n), spin=r.uniform(-.4, .4, n)); fl.char(src[0], src[1], 62 if own else 48); B.spray(src + r.normal(0, 6, (40, 3)), np.array([0, 0, 120.]), 420, (.06, .4), 1.7)
                c.put(int(tau * 60), sh); S = sh; now = [(o['V'], o['N']) for o in c.out]; q = c.capat(int(tau * 60)); g = np.exp(-tau / 1.2)
                for ctr, out, ar, rr in q[::1]:
                    if r.random() < dt * 11 * g: f.add(ctr[None] + r.normal(0, rr * .3, (1, 3)), np.array([[0, 0, 34.]]) + r.normal(0, 5, (1, 3)), (.8, .72, .66), r.uniform(2.2, 4.4), r.uniform(.22, .40), tall=1.6)
                    if r.random() < dt * 5: k.add(ctr[None], np.array([[0, 0, 26.]]) + r.normal(0, 4, (1, 3)), (.032, .030, .030), r.uniform(5, 9), r.uniform(1.4, 2.4))
                    if r.random() < dt * 16 * g: m.add(ctr[None], r.normal(0, 18, (1, 3)) + [0, 0, 30], (1, .42, .08), .28, r.uniform(.6, 1.6))
                L = 9. * np.exp(-tau / .10) + 2.2 * np.exp(-tau / .5) + .5 * g; ST.lights([(src + [0, 0, 20], np.array([1., .42, .10]) * L), (src * [1, 1, 0] + [0, 20, 18], np.array([1., .40, .09]) * L * .7)])
                for s in sh: s.gc = (1.5 * np.exp(-tau / 1.6),) * 3
            f.step(dt, 60, 3.4, 20); m.step(dt, -150 if tau > 0 else -20, 1.1, 40); k.step(dt, 8, 1.1, 10); B.step(dt); B.draw(); q = lambda x, y: x if y is None or not len(y) else np.vstack([y, x]) if len(x) else y; kw = dict(tongues=kw.get('tongues'), smoke=q(k.arr((.8, 2.9), 5., .30, .15, .75), kw.get('smoke')), fire=q(f.arr((.6, 1.9), 30., 1., .06, .7), kw.get('fire')), motes=q(m.arr((1, .3), 0, 1.7, .02, .5), kw.get('motes')), bloom=.6)
            sk_ = 5.5 * np.exp(-tau * 7) * np.sin(tau * 70) if tau > 0 else 0; cam = dict(yaw=34 + 5 * t / 3, at=(0 + sk_ * .4, 8, 62 - 14 * sm((tau - .4) / 1.4) + sk_), dist=360 + 60 * sm(tau * 3), fov=27, pitch=5 + 3 * sm(tau)); return view(S + [B.S] + fl.shapes(), cam, **kw) if real else None
        run(name, int((pre + 3.3) * 60), draw, st, cap, sub)
    return go
SHOTS = dict(face_farmer=face('farmer', 'The Farmer', 'heavy wounds'), face_guard=face('guard', 'The Guard', 'torn skin, old blood', (30, -32)), face_miner=face('miner', 'The Miner', 'heavy wounds'), face_ember=face('ember', 'The Burning One', 'slow; bursts when he dies', (28, -28)), hands=hands, horde=horde, sprint=sprint, strikes=strikes,
    kill_diag=kill('diag', 'guard', WALK(3, 1), lambda d: (d.bone('Spn2') + [0, 3, 3], np.array([.66, .10, 1.]), None), 'Down through the shoulder', 'the cut follows the blade', close=((4, 6, 98), (18, 4, 72), 185)),
    kill_waist=kill('waist', 'farmer', WALK(0, 0), lambda d: (d.bone('Spn0') + [0, 2, 7], np.array([-.13, .05, 1.]), None), 'Across the waist', 'the cut follows the blade', (-30, -58), push=80., close=((0, 6, 88), (-14, 2, 62), 190), turn=-1.),
    kill_head=kill('head', 'miner', WALK(7, 2), lambda d: (d.bone('[Neck]') * .60 + d.bone('Head [Head]') * .40 + [0, -1.5, -1.5], (lambda v: v / np.linalg.norm(v) + np.array([.24, -.05, .25]))(d.bone('Head [Head]') - d.bone('[Neck]')), ('hd',)), 'Through the neck', 'the cut follows the blade', (24, 50), push=120., close=((4, 14, 112), (10, 8, 92), 165)),
    kill_fire=blast('kill_fire', 'farmer', WALK(3, 1), 'Fireball', 'spells break them their own way', 1.3, 54., False), kill_ember=blast('kill_ember', 'ember', EMBER, 'The Burning One dies', '', 3.4, 34., True))
if __name__ == '__main__':
    st = [float(x) for x in sys.argv[3].split(',')] if len(sys.argv) > 3 else None
    for s in sys.argv[1].split(','): SHOTS[s](st)
