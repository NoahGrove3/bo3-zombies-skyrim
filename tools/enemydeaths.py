"""each weapon and spell breaks them its own way (Noah, Dec 25): crushed, frozen and shattered, burst by lightning, eaten by acid.
TEX=2048 PYTHONPATH=tools:tools/hkx MALLOC_ARENA_MAX=2 python3 tools/enemydeaths.py <crush|frost|shock|acid> [still t1,t2..]"""
import sys, subprocess, numpy as np, cv2, enemyreel as R, enemystage as ST, enemycut as K, enemymocap as E, enemymoves as MV
from enemyreel import Dead, view, run, FF, sm, A, ROOT, sword, place, shapes
mv = lambda n: lambda rig: MV.make(E.Actor(rig), n); nz = E.nz; rot = lambda v: cv2.Rodrigues(np.asarray(v, float))[0]
def weapon(key):
    """a weapon as it is in the game"""
    from PIL import Image
    o = f'/tmp/{key}.obj'; subprocess.run(['/home/claude/tools/nifobj', str(ROOT / f'build/remake/{key}/game.nif'), o], capture_output=True); V, T, G, cur = [], [], {}, None
    for l in open(o):
        w = l.split()
        if not w: continue
        if w[0] == 'v': V.append(w[1:4])
        elif w[0] == 'vt': T.append(w[1:3])
        elif w[0] == 'usemtl': cur = l[7:].strip().split('\\')[-1]
        elif w[0] == 'f': G.setdefault(cur, []).append([(int(x.split('/')[0]), int((x.split('/') + ['0'])[1] or 0)) for x in w[1:4]])
    V, T = np.array(V, float), np.array(T, float); out = []
    for k, f in G.items():
        f = np.array(f) - 1; I = f.reshape(-1, 2); im = lambda n: np.array(Image.open(ROOT / 'assets/fx/Textures/CurseOfAlduin/remake' / n).convert('RGB').resize((2048, 2048) if '4k' in k else (1024, 1024)))
        v, uv = V[I[:, 0]], T[I[:, 1]]; u, r = np.unique(np.c_[v, uv].round(4), axis=0, return_inverse=True); v, uv = u[:, :3], u[:, 3:]; F = r.reshape(-1, 3); N = A.normals(v, F); s = A.Shape(v, F, uv, im(k), im(k.replace('_d', '_n')), rough=.8, N=N); s.tint = (1.3, 1.3, 1.35); s.V0, s.N0, s.UV0 = v, N, uv; out.append(s)
    return out
def rock(r, n=9, long=1.):
    from scipy.spatial import ConvexHull
    p = nz(r.normal(size=(n, 3))) * r.uniform(.55, 1., (n, 1)) * [1, r.uniform(.5, 1), long]; h = ConvexHull(p); F = h.simplices.copy(); s = np.einsum('ij,ij->i', np.cross(p[F[:, 1]] - p[F[:, 0]], p[F[:, 2]] - p[F[:, 0]]), p[F].mean(1) - p.mean(0)); F[s < 0] = F[s < 0][:, ::-1]; v = p[F].reshape(-1, 3); return v, np.repeat(nz(np.cross(v[1::3] - v[::3], v[2::3] - v[::3])), 3, 0)
class Chips:
    """real little pieces - bone, flesh, ice, cinder - that fly, tumble, bounce and lie where they stop"""
    def __init__(s, n, tex, seed=1, long=1.3, rough=.5, size=(.25, 1.1), pw=2.2, tint=(1, 1, 1)):
        s.r = r = np.random.default_rng(seed); s.n = n; g = [rock(r, 9, long * r.uniform(.7, 1.3)) for _ in range(n)]; s.k = np.repeat(np.arange(n), [len(x[0]) for x in g]); s.V, s.N = np.vstack([x[0] for x in g]), np.vstack([x[1] for x in g]); uv = r.uniform(.1, .9, (n, 2))[s.k] + (s.V[:, :2] + s.V[:, 2:]) * .05; s.UV = uv; s.sz = size[0] + (size[1] - size[0]) * r.random(n) ** pw; s.S = A.Shape(s.V - 999, np.arange(len(s.V)).reshape(-1, 3), uv, tex, rough=rough, N=s.N); s.S.tint = tint; s.clear()
    def clear(s): s.p = np.full((s.n, 3), -999.); s.v = np.zeros((s.n, 3)); s.w = np.zeros((s.n, 3)); s.R = np.tile(np.eye(3), (s.n, 1, 1)); s.i = 0
    def add(s, p, v, spin=9.):
        n = min(len(p), s.n - s.i); j = slice(s.i, s.i + n); s.p[j] = p[:n]; s.v[j] = v[:n]; s.w[j] = s.r.normal(0, spin, (n, 3)); s.R[j] = E.Ro.random(n, random_state=3).as_matrix() if n else 0; s.i += n
    def step(s, dt):
        a = s.p[:, 2] > -500; s.v[a, 2] -= 690 * dt; s.p[a] += s.v[a] * dt; h = a & (s.p[:, 2] < s.sz * .5); s.p[h, 2] = s.sz[h] * .5; s.v[h] *= [.55, .55, -.24]; s.w[h] *= .55; sl = h & (np.linalg.norm(s.v, axis=1) < 16); s.v[sl] = 0; s.w[sl] = 0
        m = np.linalg.norm(s.w, axis=1) > .01
        if m.any(): s.R[m] = E.Ro.from_rotvec(s.w[m] * dt).as_matrix() @ s.R[m]
        v = np.einsum('nij,nj->ni', s.R[s.k], s.V) * s.sz[s.k][:, None] + s.p[s.k]; n = np.einsum('nij,nj->ni', s.R[s.k], s.N); s.S.b.write(np.hstack([v, n, s.UV]).astype('f4').tobytes())
def flecks(cols, n=256, seed=1): r = np.random.default_rng(seed); g = cv2.resize(r.random((32, 32)).astype('f4'), (n, n), interpolation=2); c = np.array(cols, float); i = np.clip(g * len(c), 0, len(c) - 1.001); a = i.astype(int); return np.clip((c[a] * (1 - (i - a))[..., None] + c[np.minimum(a + 1, len(c) - 1)] * (i - a)[..., None]) * r.uniform(.8, 1.2, (n, n, 1)), 0, 255).astype(np.uint8)
def bolt(p, q, r, amp=.16, lv=6, fork=.0):
    """a forked line of light -> [(points)...]"""
    P = np.array([p, q], float)
    for i in range(lv): m = (P[1:] + P[:-1]) / 2; L = np.linalg.norm(P[1:] - P[:-1], axis=1, keepdims=True); m = m + r.normal(0, amp, m.shape) * L; Q = np.empty((len(P) + len(m), 3)); Q[::2], Q[1::2] = P, m; P = Q
    o = [P]
    if fork:
        for i in r.choice(len(P) - 2, r.poisson(fork) if fork > 1 else int(r.random() < fork), replace=False): d = P[min(i + 6, len(P) - 1)] - P[i]; o += bolt(P[i], P[i] + d * r.uniform(1., 3.) + r.normal(0, np.linalg.norm(q - p) * .10, 3), r, amp * 1.2, max(lv - 2, 3), 0)
    return o
def glowline(Ps, col, w, k=1.):
    """drawn as light: a hot thread and its halo"""
    o = []
    for P in Ps:
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; n = max(int(d[-1] / (w * .55)), 2); t = np.linspace(0, d[-1], n); q = np.stack([np.interp(t, d, P[:, i]) for i in range(3)], 1); e = 1 - .6 * t / d[-1]
        o.append(np.c_[q, np.tile(np.array(col) * .9 + .25, (n, 1)), w * e, np.full(n, .55 * k), np.zeros((n, 2)), np.ones(n)]); o.append(np.c_[q, np.tile(col, (n, 1)), 4.5 * w * e, np.full(n, .045 * k), np.zeros((n, 2)), np.ones(n)])
    return np.vstack(o) if o else np.zeros((0, 11))
def stk(*a): a = [x for x in a if x is not None and len(x)]; return np.vstack(a) if a else None
def death(name, who, move, pre, T1, cap, sub, planes, vel, H, low=None, own=None, yaw=(30, 56), dur=3.4, tone=.3, hold=0., slow=.22, back=.12, T2=3.6, close=230., sync=0., shake=0., aim=(62, 40)):
    """once as you'd see it, once slowed down. H(d) -> hooks: start(), before(tau), hit(c, sh), after(tau, dt, c, sh) -> (shapes, light)"""
    def go(st):
        d = Dead(who, mv(move)); fl = ST.Floor(); ST.lights([]); h = H(d, fl); fr = h.freeze if hasattr(h, 'freeze') else (lambda tau: tau); at = lambda tau: pre + sync + fr(tau); d.at(at(-.02)); d.at(at(0)); W = d.W.copy(); c = K.Cut(d.rig, d.sk, W, planes(d), char=getattr(h, 'char', 0.)); h.src = getattr(h, 'src', d.bone('Spn2')); FPS = 240; c.fall(lambda nd, ctr: vel(nd, ctr, d), dur, fps=FPS, tone=tone, hold=hold); sh = shapes(c, d); state = {'k': None}
        tints = [s.tint for s in d.S]
        def world(tau, dt, key):
            if state['k'] != key: state.update(k=key, hit=False); fl.a[:] = 0; fl.c[:] = 0; fl.dirty = True; h.start(key); [setattr(s, 'tint', t) for s, t in zip(d.S, tints)]
            kw = {}
            if tau < 0: S = d.at(at(tau), dt); FF.roll(fl.S, d.fn.y(at(tau))); S, kw = h.before(tau, dt, S)
            else:
                i = int(tau * FPS); c.put(i, sh)
                if not state['hit']: state['hit'] = True; h.hit(c, sh)
                S, kw = h.after(tau, dt, c, list(sh), i)
            return S, kw
        def draw(i, real):
            t = i / 60
            if t < T1: tau = t - pre; S, kw = world(tau, 1 / 60., 0); u = sm((tau - .2) / 1.1); j = shake * np.exp(-tau * 7) * np.sin(tau * 70) if tau > 0 else 0; cam = dict(yaw=yaw[0], at=(j * .4, 6, aim[0] + (aim[1] - aim[0]) * u + j), dist=345, fov=27, pitch=4 + 5 * u)
            else: tau = -back + (t - T1) * slow; S, kw = world(tau, slow / 60., 1); u = sm(tau / .6); cam = dict(yaw=yaw[1] - 7 * (t - T1) / T2, at=(0, 8, aim[0] + 26 - 34 * u if low is None else 88 + (low - 88) * sm(tau / 1.2)), dist=close, fov=27, pitch=7 + 4 * u)
            return view(S + fl.shapes(), cam, **kw) if real else None
        run('death_' + name, int((T1 + T2) * 60), draw, st, cap, sub)
    return go
# ---- crushed: a hammer from over the head
class Crush:
    def __init__(s, d, fl): s.d, s.fl = d, fl; s.top = None; s.w = weapon('fushammer'); s.b = Chips(150, flecks([(176, 158, 124), (120, 84, 62), (196, 180, 148)]), 2, 1.5, .4, (.22, .95)); s.f = Chips(230, flecks([(70, 12, 12), (112, 26, 24), (44, 8, 8)]), 3, 1.2, 2.2, (.2, 1.3), 2.6)
    def start(s, k): s.B = ST.Blood(s.fl, 5 + k); s.b.clear(); s.f.clear(); s.k = ST.Bits(3); s.r = np.random.default_rng(9)
    def ham(s, tau):
        h = s.d.bone('Head [Head]') if s.top is None else s.top
        if tau < 0: a = -78 + 82 * np.clip((tau + .20) / .20, 0, 1) ** 1.7; dz = 0.
        else: k = min(tau / .13, 1); a = 4 + 16 * sm(k) - 44 * sm((tau - .26) / .42); dz = -40 * (1 - (1 - k) ** 2) + 66 * sm((tau - .26) / .42)
        a = np.radians(a); piv = h + np.array([-1., 80, 41. + dz]); ax = nz(np.array([.03, -np.cos(a), -np.sin(a)])); ld = nz(np.array([0, np.sin(a), -np.cos(a)])); place(s.w, ax, ld, piv + ax * 26); return s.w
    def before(s, tau, dt, S): s.top = None; return S + (s.ham(tau) if tau > -.24 else []), {}
    def hit(s, c, sh):
        s.top = s.d.bone('Head [Head]').copy(); h = s.top + [0, 1, 6]; r = s.r; n = 70; u = nz(r.normal(size=(n, 3))) * [1, 1, .6]; s.b.add(h + u * 3, u * r.uniform(40, 260, (n, 1)) + [0, 0, 60]); n = 150; u = nz(r.normal(size=(n, 3))) * [1, 1, .55]; s.f.add(h + u * 3, u * r.uniform(30, 300, (n, 1)) + [0, 0, 70]); s.B.spray(h + r.normal(0, 3, (60, 3)), np.array([0, 0, 90.]), 620, (.05, .42), 2.2); s.k.add(h + r.normal(0, 3, (16, 3)), r.normal(0, 40, (16, 3)) + [0, 0, 20], (.22, .02, .018), r.uniform(4, 9, 16), r.uniform(.25, .6, 16))
    def after(s, tau, dt, c, S, i):
        for ctr, out, ar, r in c.capat(i):
            m = s.B.r.poisson(min(ar, 160) * 2.6 * np.exp(-tau / .5) * dt)
            if m: s.B.spray(ctr + s.B.r.normal(0, r * .4, (m, 3)), out * 40 * np.exp(-tau) + [0, 0, 10.], m, (.05, .26), .6)
            if ctr[2] < 12 and tau > .8 and s.B.r.random() < dt * 8: s.fl.pool(ctr[0] + s.B.r.normal(0, 2), ctr[1] + s.B.r.normal(0, 2), min(r, 6) * (.4 + .4 * min(tau - .8, 2)))
        [x.step(dt) for x in (s.B, s.b, s.f)]; s.k.step(dt, -40, 2., 20); s.B.draw(); return S + [s.B.S, s.b.S, s.f.S] + (s.ham(tau) if tau < .62 else []), dict(smoke=s.k.arr((.8, 2.4), 3., .35, .05, .8))
def crush_planes(d): h, n = d.bone('Head [Head]') + [0, 2, 3], d.bone('[Neck]'); return [(n * .35 + d.bone('Head [Head]') * .65 + [0, 0, 1.], np.array([.05, .1, 1.]), ('hd',)), (h, np.array([1., .15, .2]), ('hd',)), (h + [0, 0, 1], np.array([.2, 1., .25]), ('hd',)), (h + [0, 1, 3], np.array([-.4, .1, 1.]), ('hd',))]
def crush_vel(nd, ctr, d):
    if nd[0] == 'hd' and nd[1] & 1 == 0: h = d.bone('Head [Head]') + [0, 2, 2]; v = nz(ctr - h + 1e-3); return np.r_[v * [150, 150, 40] + [0, -20, 50], v * 9]
    k = nd[0]; return np.r_[[0, 34. if 'th' in k or 'cf' in k else -30 if k == 'chs' else 0, -190. if k in ('chs', 'spn', 'hd', 'pel') else -60], [0, 0, 0]]
# ---- frozen, then struck: he shatters
ICE = lambda: flecks([(150, 196, 222), (96, 150, 190), (206, 232, 244), (120, 172, 206)], seed=4)
class Spread:
    """a change that runs over his skin and clothes from the blow: when each texel's turn comes, 0..1"""
    def __init__(s, d, at, n=1024, jag=.34, seed=3):
        import enemybake as BK
        r = np.random.default_rng(seed); z = sum(cv2.resize(r.random((k, k)).astype('f4'), (n, n), interpolation=2) * w for k, w in ((22, .4), (60, .3), (150, .2), (420, .1))); s.z = (z - z.min()) / np.ptp(z); s.p = []
        for a, x in zip(d.sk.parts, d.S):
            if a['name'] in ('mouth',): continue
            N = a.get('N') if a.get('N') is not None else A.normals(a['V'], a['F']); P, _, ok = BK.sheet(a['V'], N, a['UV'], a['F'], n); q = np.linalg.norm((P - at) * [1.25, .8, 1.], axis=2) / 128; q = np.where(ok, q, 0); q = cv2.dilate(q.astype('f4'), np.ones((9, 9))) * ~ok + q * ok
            lv = int(np.log2(max(x.t.width, x.t.height) / n)) if max(x.t.width, x.t.height) > n else 0; w, hh = x.t.width >> lv, x.t.height >> lv; im = np.frombuffer(x.t.read(level=lv), np.uint8).reshape(hh, w, 4).copy(); s.p.append((x, im, cv2.resize(np.clip(q * (1 - jag) + s.z * jag, 0, 1).astype('f4'), (w, hh)), C_tex(im), x.t))
        s.k = -1
    def wear(s, on=True, S=None):
        for x, _, _, t, t0 in s.p:
            for y in ([x] if S is None else S):
                if y is x or y.t in (t, t0): y.t = t if on else t0
    def put(s, u, fn, step=80):
        k = int(u * step)
        if k == s.k: return
        s.k = k
        for x, im, q, t, _ in s.p: t.write(np.clip(fn(im, q, cv2.resize(s.z, q.shape[::-1])), 0, 255).astype(np.uint8).tobytes()); t.build_mipmaps()
def iced(u):
    def f(im, q, z):
        e = u * 1.35 - q; k = np.clip(e / .16, 0, 1)[..., None]; g = im[..., :3].astype('f4').mean(2, keepdims=True) / 255; c = np.array([176, 206, 226.]) * (.34 + .95 * g ** .75) * (.86 + .28 * z[..., None]); rim = np.clip(1 - np.abs(e - .03) / .05, 0, 1)[..., None]; c = c * (1 - rim) + np.array([228, 242, 250]) * rim; return np.dstack([im[..., :3] * (1 - k * .82) + c * k * .82, np.where(im[..., 3] < 128, 0, 255 - 100 * k[..., 0])])
    return f
class Frost:
    char = 0.
    def __init__(s, d, fl):
        s.d, s.fl = d, fl; s.sw = sword(); s.ic = Chips(420, ICE(), 5, 2.1, 3., (.18, 1.7), 2.4, (1.25, 1.3, 1.35)); r = np.random.default_rng(8); s.par = [i for i, p in enumerate(d.sk.parts) if p['name'] in ('head', 'limbs', 'tunic', 'trousers')]; s.sp = []; g = []; uv = []
        for q in range(300):
            i = s.par[r.integers(len(s.par))]; j = r.integers(len(d.sk.parts[i]['V'])); v, n = [], []
            for _ in range(r.integers(3, 8)): L, w = .5 + 3.2 * r.random() ** 2.4, r.uniform(.12, .40); a = np.linspace(0, 6.2832, 7)[:-1] + r.uniform(0, 1); ring = np.c_[np.cos(a) * w, np.sin(a) * w, 0 * a]; lean = r.normal(0, .8, 2); top = np.array([lean[0] * L, lean[1] * L, L]); md = ring * .85 + top * .72; nx = np.roll(np.arange(6), -1); tri = np.concatenate([np.stack([ring, ring[nx], md[nx]], 1), np.stack([ring, md[nx], md], 1), np.stack([md, md[nx], np.tile(top, (6, 1))], 1)]).reshape(-1, 3); v.append(tri); n.append(np.repeat(nz(np.cross(tri[1::3] - tri[::3], tri[2::3] - tri[::3])), 3, 0))
            s.sp.append((i, j, r.uniform(0, 1))); g.append((np.vstack(v), np.vstack(n)))
        s.k = np.repeat(np.arange(len(g)), [len(x[0]) for x in g]); s.V, s.N = np.vstack([x[0] for x in g]), np.vstack([x[1] for x in g]); s.UV = r.uniform(0, 1, (len(g), 2))[s.k] + s.V[:, :2] * .03; s.C = A.Shape(s.V, np.arange(len(s.V)).reshape(-1, 3), s.UV, ICE(), rough=4., N=s.N); s.C.tint = (1.3, 1.35, 1.4); s.sp_ = Spread(d, np.array([4., 8, 104])); s.vert = r.random(len(s.sp)) < .6
    freeze = staticmethod(lambda tau: -1.02 + .52 * (1 - np.exp(-(tau + 1.75) / .52)) - .52 if tau > -1.75 else tau + .73)
    def start(s, k): s.sp_.k = -1; s.ic.clear(); s.m = ST.Bits(4); s.s = ST.Bits(6); s.r = np.random.default_rng(12)
    def spikes(s, g):
        P = np.array([s.d.sk.now[i][0][j] for i, j, _ in s.sp]); N = np.array([s.d.sk.now[i][1][j] for i, j, _ in s.sp]); N = np.where(s.vert[:, None], nz(N * .5 + [0, 0, -.8]), N); u = nz(np.cross(N, [.3, .5, .8])); M = np.stack([u, np.cross(N, u), N], 2); gr = np.clip((g - np.array([x[2] for x in s.sp]) * .5) * 2, 0, 1); v = np.einsum('nij,nj->ni', M[s.k], s.V) * gr[s.k][:, None] + P[s.k]; s.C.b.write(np.hstack([v, np.einsum('nij,nj->ni', M[s.k], s.N), s.UV]).astype('f4').tobytes()); s.last = P; return s.C
    def before(s, tau, dt, S):
        g = sm((tau + 1.75) / 1.0); S2 = list(S)
        s.sp_.wear(True); s.sp_.put(g, iced(g))
        for x in S: x.tint = tuple((1 - g) + np.array([.92, 1.02, 1.10]) * g)
        if g > 0:
            S2.append(s.spikes(g)); n = s.r.poisson(70 * dt * g)
            if n: j = s.r.integers(0, len(s.last), n); s.m.add(s.last[j] + s.r.normal(0, 2, (n, 3)), s.r.normal(0, 5, (n, 3)) + [0, 0, -9], (.55, .8, 1.), s.r.uniform(.12, .34, n), s.r.uniform(.6, 1.5, n)); s.s.add(s.last[j[:max(n // 5, 1)]], s.r.normal(0, 4, (max(n // 5, 1), 3)) + [0, 0, -10], (.34, .42, .50), 7., 1.3)
        if tau < -1.2 and tau > -1.95: n = 5; p = s.d.bone('Spn2') + s.r.normal(0, 9, (n, 3)) + [0, 40, 0]; s.s.add(p, np.array([0, -90., 0]) + s.r.normal(0, 12, (n, 3)), (.36, .46, .56), s.r.uniform(5, 9, n), .6); s.m.add(p, np.array([0, -150., 0]) + s.r.normal(0, 40, (n, 3)), (.6, .85, 1.), .3, .5)
        s.m.step(dt, -10, .5, 14); s.s.step(dt, -4, .5, 5)
        if tau > -.11: s.blade(tau); S2 += s.sw
        return S2, dict(smoke=s.s.arr((.8, 2.6), 3., .22, .2, .6), motes=s.m.arr((1, .5), 0, 1., .1, .5))
    def blade(s, tau): o = s.d.bone('Spn2') + [0, 2, 2] if tau < 0 else s.o; s.o = o; n = nz(np.array([.55, .10, 1.])); f = np.array([0, 1., 0]); a0 = nz(-f + n * (f @ n)); ld = np.cross(n, a0); a = np.radians(-2 + 118 * ((tau + .11) / .20)); place(s.sw, a0 * np.cos(a) + ld * np.sin(a), -a0 * np.sin(a) + ld * np.cos(a), o - a0 * 92 + (a0 * np.cos(a) + ld * np.sin(a)) * 24)
    def hit(s, c, sh):
        r = s.r; par = {p['name']: x for p, x in zip(s.d.sk.parts, s.d.S)}
        for q, x in zip(c.out, sh):
            if q['name'] == 'cap':
                if not hasattr(x, 'iced'): t = q['tex'][..., :3].astype('f4'); g = t.mean(2, keepdims=True) / 255; ice = np.array([236, 214, 178.]) * (.55 + .75 * g); t2 = np.clip(t * .16 + ice * .84, 0, 255).astype(np.uint8); x.t = A._tx(np.dstack([t2, np.full(t2.shape[:2], 190, np.uint8)])[..., [2, 1, 0, 3]]); x.iced = True
                x.tint = (1.05, 1.15, 1.25); x.rough = 1.6
            else: x.t = par[q['name']].t; x.tint, x.rough = par[q['name']].tint, par[q['name']].rough
        P = s.last; n = 400; j = r.integers(0, len(P), n); o = s.d.bone('Spn2'); d = P[j] - o; L = np.linalg.norm(d, axis=1, keepdims=True); s.ic.add(P[j] * .85 + o * .15, d / (L + 1) * r.uniform(20, 190, (n, 1)) + np.array([-70., -25, 40]) + r.normal(0, 30, (n, 3))); n = 260; j = r.integers(0, len(P), n); s.m.add(P[j], r.normal(0, 70, (n, 3)) + [-30, 0, 30], (.6, .86, 1.), r.uniform(.10, .38, n), r.uniform(.5, 1.8, n)); n = 34; j = r.integers(0, len(P), n); s.s.add(P[j], r.normal(0, 26, (n, 3)), (.40, .48, .56), r.uniform(9, 16, n), r.uniform(.8, 1.8, n))
    def after(s, tau, dt, c, S, i):
        s.ic.step(dt); s.m.step(dt, -120, 1.4, 20); s.s.step(dt, -10, 1.6, 8); S = S + [s.ic.S]
        if tau < .12: s.blade(tau); S = S + s.sw
        return S, dict(smoke=s.s.arr((.8, 2.8), 3., .30, .06, .8), motes=s.m.arr((1, .5), 0, 1., .02, .5))
def frost_planes(d):
    b = d.bone; m = lambda x, y, k: b(x) * (1 - k) + b(y) * k; return [(b('Spn2') + [0, 2, 2], np.array([.55, .10, 1.]), None), (b('Spn0') + [0, 2, 3], np.array([-.35, .2, 1.]), None), (m('L UpperArm', 'L Forearm [', .55), b('L Forearm [') - b('L UpperArm'), ('Lua', 'Lfa', 'Lhd')), (m('R UpperArm', 'R Forearm [', .4), b('R Forearm [') - b('R UpperArm') + [2, 3, 0], ('Rua', 'Rfa', 'Rhd')), (m('R Forearm [', 'R Hand', .6), b('R Hand') - b('R Forearm [') + [0, 3, 2], ('Rfa', 'Rhd')), (m('[Neck]', 'Head [Head]', .5), np.array([.2, .1, 1.]), ('hd',)), (m('L Thigh', 'L Calf', .6), b('L Calf') - b('L Thigh') + [3, 0, 0], ('Lth', 'Lcf', 'Lft')), (m('R Thigh', 'R Calf', .45), b('R Calf') - b('R Thigh') + [-3, 4, 0], ('Rth', 'Rcf', 'Rft')), (m('R Calf', 'R Foot', .5), b('R Foot') - b('R Calf') + [0, 9, 0], ('Rcf', 'Rft')), (b('Spn1') + [1, 0, 0], np.array([1., .2, .15]), ('spn', 'chs', 'pel'))]
def frost_vel(nd, ctr, d): o = d.bone('Spn2'); v = ctr - o; L = np.linalg.norm(v); r = np.random.default_rng(int(abs(ctr.sum()) * 10) % 9999); return np.r_[v / (L + 8) * 70 + np.array([-45., -14, 26]) + r.normal(0, 14, 3), r.normal(0, 3.2, 3)]
# ---- lightning: seized, lit from inside, burst
class Shock:
    char = .75
    def __init__(s, d, fl):
        s.d, s.fl = d, fl; fn = d.fn; s.fn = fn; s.r0 = np.random.default_rng(7); s.on = 0.; rig = d.rig; b = rig.b; s.tau = -9
        class P:
            v = getattr(fn, 'v', 0); T = fn.T
            def y(_, t): return fn.y(t)
            def __call__(_, t):
                W = fn(t); k = s.on
                if k <= 0: return W
                r = np.random.default_rng(int(max(s.tau + 5, 0) * 26)); M = W @ rig.inv; par = rig.par; out = W.copy(); J = {}
                for q, a in ((b['s1'], 9), (b['s2'], 8), (b['neck'], 12), (b['head'], 14), (b['Lua'], 24), (b['Rua'], 24), (b['Lfa'], 30), (b['Rfa'], 30), (b['Lhd'], 26), (b['Rhd'], 26), (b['jaw'], 9)): J[q] = rot(np.radians(r.normal(0, a, 3)) * k + np.radians([(-14 if q in (b['s2'], b['neck']) else 0) * -k, 0, 0]))
                L = np.array([W[i] if p < 0 else np.linalg.inv(W[p]) @ W[i] for i, p in enumerate(par)])
                for i, p in enumerate(par):
                    out[i] = W[i] if p < 0 else out[p] @ L[i]
                    if i in J: out[i][:3, :3] = J[i] @ out[i][:3, :3]
                return out
        d.fn = P(); s.c = Chips(230, flecks([(26, 25, 27), (48, 45, 44), (14, 13, 14)]), 6, 1.4, .4, (.2, 1.2), 2.4)
    freeze = staticmethod(lambda tau: tau + .9 if tau < -1.15 else -.25 + .12 * sm((tau + 1.15) / .5))
    def start(s, k): s.c.clear(); s.m, s.k, s.f = ST.Bits(3), ST.Bits(4), ST.Bits(5); s.r = np.random.default_rng(21); s.B = ST.Blood(s.fl, 6); s.on = 0.; s.key = None; s.t = 0.
    def arcs(s, P, n, w=.16, k=1., reach=60, ground=.3):
        """a new set of bolts every 1/22 s, crawling between points of him"""
        key = int(s.t * 22)
        if key != s.key:
            s.key = key; r = s.r; L = []
            for _ in range(n):
                a = P[r.integers(len(P))]; q = P[r.integers(0, len(P), 40)]; dd = np.linalg.norm(q - a, axis=1); q = q[(dd < reach) & (dd > 9)]; e = q[r.integers(len(q))] if len(q) and r.random() > ground else a * [1, 1, 0] + np.r_[r.normal(0, 30, 2), 0]; o = nz(a - s.src) * 3.; L += bolt(a + o * .3, e, r, .14, 5, .5)
            s.L = L
        return glowline(s.L, (.30, .52, 1.), w, k * (.75 + .25 * np.sin(s.t * 260)))
    def before(s, tau, dt, S):
        s.t += dt; s.tau = tau + dt; g = sm((tau + 1.15) / .08); s.on = g * (.55 + .45 * sm((tau + .6) / .6)); mo = None; s.src = s.d.bone('Spn2')
        if g > 0:
            P = np.vstack([s.d.sk.now[i][0][::37] for i, p in enumerate(s.d.sk.parts) if p['name'] in ('head', 'limbs', 'tunic', 'trousers')]); mo = s.arcs(P, 9 + int(8 * sm((tau + .6) / .6)))
            if tau < -.55 or tau > -.10: hand = s.src + np.array([30., 260, 40]); mo = stk(mo, glowline(bolt(hand, s.src + [0, 5, 4], np.random.default_rng(int(s.t * 26) + 5), .10, 8, 3.), (.32, .55, 1.), .34))
            n = s.r.poisson(120 * dt * g); j = s.r.integers(0, len(P), n); s.m.add(P[j], s.r.normal(0, 60, (n, 3)) + [0, 0, 30], (.5, .7, 1.), s.r.uniform(.10, .26, n), s.r.uniform(.15, .5, n)); n = s.r.poisson(12 * dt * g); j = s.r.integers(0, len(P), n); s.k.add(P[j], s.r.normal(0, 4, (n, 3)) + [0, 0, 22], (.05, .05, .055), 6., 1.6); fl_ = 1 + .5 * np.sin(s.t * 170) * np.sin(s.t * 61); ST.lights([(s.src + [0, 24, 6], np.array([.55, .85, 1.9]) * 2.0 * fl_ * g), (s.src * [1, 1, 0] + [0, 26, 14], np.array([.4, .65, 1.6]) * 1.1 * fl_ * g)])
            for x in S: x.tint = tuple(np.ones(3) * (1 - .45 * sm((tau + .9) / .9)))
        else: ST.lights([])
        s.m.step(dt, -320, .8, 30); s.k.step(dt, 5, .4, 8); return S, dict(motes=stk(mo, s.m.arr((1, .4), 0, 1.5, .02, .5)), smoke=s.k.arr((.8, 2.4), 4., .22, .2, .6), bloom=.55)
    def hit(s, c, sh):
        r = s.r; s.src = o = s.d.bone('Spn2').copy(); n = 220; v = nz(r.normal(size=(n, 3))); v[:, 2] = v[:, 2] * .7 + .25; s.c.add(o + v * 8 + r.normal(0, 7, (n, 3)) * [1, .6, 2.2], v * r.uniform(60, 420, (n, 1))); n = 520; v = nz(r.normal(size=(n, 3))) + [0, 0, .3]; s.m.add(o + v * 6, v * r.uniform(90, 620, (n, 1)), (.45, .68, 1.), r.uniform(.12, .42, n), r.uniform(.25, 1.3, n)); n = 30; v = r.normal(0, 1, (n, 3)); s.k.add(o + v * 10, v * 40 + [0, 0, 34], (.045, .045, .05), r.uniform(14, 26, n), r.uniform(1.2, 2.6, n)); s.fl.char(o[0], o[1], 40); s.B.spray(o + r.normal(0, 6, (40, 3)), np.array([0, 0, 110.]), 380, (.05, .34), 1.8); s.key = None
        for x in sh: x.tint = (.30, .30, .32)
    def after(s, tau, dt, c, S, i):
        s.t += dt; C = np.array([x[0] for x in c.capat(i)]); g = np.exp(-tau / .40); mo = None
        if tau < 1.1 and len(C) > 1: X = c.X[min(i, len(c.X) - 1)]; P = np.vstack([C, *[C + np.random.default_rng(q).normal(0, 5, C.shape) for q in range(4)]]); P[:, 2] = np.maximum(P[:, 2], .5); mo = s.arcs(P, int(3 + 15 * g), .15, .35 + g, 95, .35)
        if tau < .07: q = np.random.default_rng(int(s.t * 40)); mo = stk(mo, *[glowline(bolt(s.src, s.src + nz(q.normal(size=3)) * q.uniform(70, 150), q, .13, 6, 1.5), (.35, .58, 1.), .30) for _ in range(9)])
        L = 9 * np.exp(-tau / .07) + 2.2 * g * (1 + .5 * np.sin(s.t * 150)); ST.lights([(s.src + [0, 0, 14], np.array([.5, .8, 1.9]) * L), (s.src * [1, 1, 0] + [0, 20, 16], np.array([.4, .65, 1.6]) * L * .6)])
        for ctr, out, ar, rr in c.capat(i):
            if s.r.random() < dt * 5: s.k.add(ctr[None], np.array([[0, 0, 22.]]) + s.r.normal(0, 4, (1, 3)), (.05, .05, .055), s.r.uniform(5, 8), s.r.uniform(1.2, 2.2))
        s.c.step(dt); s.m.step(dt, -520, .9, 30); s.k.step(dt, 7, 1.1, 9); s.B.step(dt); s.B.draw(); return S + [s.c.S, s.B.S], dict(motes=stk(mo, s.m.arr((1, .3), 0, 1.7, .01, .5)), smoke=s.k.arr((.8, 2.8), 4., .28, .12, .7), bloom=.6)
def shock_vel(nd, ctr, d): o = d.bone('Spn2') - [0, 0, 6]; v = ctr - o; L = np.linalg.norm(v); r = np.random.default_rng(int(abs(ctr.sum()) * 10) % 9999); return np.r_[v / (L + 1e-6) * 235 / (1 + L / 60) + [0, -20, 90.], r.normal(0, 5, 3)]
# ---- acid: he sinks, runs, and is gone
class Acid:
    def __init__(s, d, fl):
        s.d, s.fl = d, fl; s.g = Chips(150, flecks([(96, 150, 22), (56, 96, 12), (150, 200, 46)]), 7, 1., 5., (.2, .9), 2., (1.2, 1.3, 1.)); s.b = Chips(46, flecks([(150, 140, 96), (104, 100, 62), (176, 166, 120)]), 8, 2.6, .7, (.5, 1.9), 1.6)
        s.G = ST.Blood(fl, 9); s.G.S.t = A._tx(np.dstack([np.full((4, 4), c, np.uint8) for c in (92, 146, 18, 150)])); r = np.random.default_rng(3); s.gq = nz(r.normal(size=(70, 3))) * r.uniform(.2, 2.6, (70, 1)); s.gr = r.uniform(.5, 1.7, 70); s.sp_ = Spread(d, np.array([3., 9, 106]), jag=.42)
    def start(s, k):
        s.fl.tone = (30, 44, 9); s.G.p = s.G.p[:0]; s.sp_.wear(False); s.sp_.k = -1; s.g.clear(); s.b.clear(); s.B = ST.Blood(s.fl, 4); s.m, s.k = ST.Bits(3), ST.Bits(4); s.r = np.random.default_rng(5); s.B.S.t = A._tx(np.dstack([np.full((4, 4), c, np.uint8) for c in (98, 150, 20, 160)])); s.done = -1; s.key = k
    def before(s, tau, dt, S):
        if tau > -.30:       # the glob comes in
            p = s.d.bone('Spn2') + np.array([4., 6, 2]) + np.array([16, 300., 10]) * (-tau / .30); s.G.p = np.c_[p + s.gq * (1 + .3 * np.sin(tau * 45 + np.arange(70)))[:, None], np.tile([0, -60., 0], (70, 1)), s.gr, np.zeros(70)]; s.G.draw(); s.B.spray(p + s.r.normal(0, 1, (9, 3)), np.array([0, -40., 0]), 3, (.08, .3), .5); s.B.step(dt); s.B.draw(); return S + [s.G.S, s.B.S], {}
        return S, {}
    def hit(s, c, sh):
        s.g.clear(); r = s.r; p = s.d.bone('Spn2') + [4, 8, 2]; n = 90; v = nz(r.normal(size=(n, 3)) + [0, .5, .3]); s.g.add(p + v * 3, v * r.uniform(30, 210, (n, 1))); s.B.spray(p + r.normal(0, 4, (60, 3)), np.array([0, 60., 60]), 460, (.06, .4), 1.6)
        s.sp_.k = -1; s.sp_.wear(True, sh)
    def eat(s, u, sh):
        """u 0..1: the skin goes in patches, wet and green at the edge, raw under it, and then that goes too"""
        def f(im, q, z):
            o = im.astype('f4'); e = u * 1.85 - q * .95; L = o[..., :3].mean(2, keepdims=True) / 255; raw = np.clip((e - .10) / .14, 0, 1)[..., None]; g = np.clip(1 - np.abs(e - .05) / .09, 0, 1)[..., None]; deep = np.clip((e - .24) / .34, 0, 1)[..., None]
            zf = np.clip((z - .5) * 2.6 + .5, 0, 1)[..., None]; vein = np.clip(1 - np.abs(((z * 9) % 1) - .5) * 5, 0, 1)[..., None]; fib = np.clip(1 - np.abs(((z * 31) % 1) - .5) * 3.2, 0, 1)[..., None]; fat = np.clip((z - .62) * 7, 0, 1)[..., None]; c = np.array([92, 24, 20.]) * (.18 + 1.0 * L) * (.35 + 1.0 * zf) * (1 - .6 * fib) * (1 - .5 * vein) + np.array([26, 30, 12.]) * vein * .6; c = c * (1 - .75 * fat) + np.array([128, 118, 62.]) * (.3 + L) * fat * .75; c = c * (1 - deep) + np.array([66, 74, 24.]) * (.4 + .9 * z[..., None]) * deep; c = o[..., :3] * (1 - raw) + c * raw; c = c * (1 - g * .6) + np.array([84, 124, 26.]) * (.15 + 1.2 * zf) * g * .8; wet = np.clip((e + .10) * 4, 0, 1)
            return np.dstack([c, np.where(im[..., 3] < 128, 0, np.where(e > .44 + .62 * z, 0, 255 - 105 * wet))])
        s.sp_.put(u, f, 70)
    def after(s, tau, dt, c, S, i):
        u = np.clip((tau - .05) / 2.5, 0, 1); s.eat(u, S); X = c.X[min(i, len(c.X) - 1)].astype('f4'); m = sm((tau - .55) / 2.0); r = s.r; P = []
        for o, x in zip(c.out, S):
            T = (o['Q'] @ X[:, :3].reshape(len(X), 12)).reshape(-1, 3, 4); v = np.einsum('nij,nj->ni', T[:, :, :3], o['V'].astype('f4')) + T[:, :, 3]; n = np.einsum('nij,nj->ni', T[:, :, :3], o['N'].astype('f4')); w = .5 + .5 * np.sin(v[:, 0] * .17 + v[:, 1] * .11 + 1) * np.sin(v[:, 1] * .19 - v[:, 0] * .07 + 2); sag = np.clip(m * 1.16 - .16 * w, 0, 1); ctr = np.array([0, 6.]); v[:, :2] = ctr + (v[:, :2] - ctr) * (1 + .22 * sag * (1 - np.clip(v[:, 2] / 60, 0, 1)))[:, None]; v[:, 2] = v[:, 2] * (1 - .93 * sag) - 1.2 * sag * sag;  n[:, 2] += sag * 1.2; x.b.write(np.hstack([v, nz(n), o['UV']]).astype('f4').tobytes()); P.append(v[::61])
        P = np.vstack(P); hi = P[P[:, 2] > 2.]; g = np.clip(u * 6, 0, 1) * np.clip((1.05 - u) * 4, 0, 1)
        if len(hi):
            n = r.poisson(150 * dt * g)
            if n: s.B.spray(hi[r.integers(0, len(hi), n)], np.array([0, 0, -12.]), n, (.07, .34), .5)
        n = r.poisson(130 * dt * g); q = P[r.integers(0, len(P), n)]; s.m.add(q, r.normal(0, 5, (n, 3)) + [0, 0, 26], (.30, .62, .08), r.uniform(.08, .22, n), r.uniform(.4, 1.3, n)); n = r.poisson(26 * dt * g); q = P[r.integers(0, len(P), n)]; s.k.add(q, r.normal(0, 4, (n, 3)) + [0, 0, 24], (.20, .27, .09), r.uniform(6, 11, n), r.uniform(1.2, 2.2, n))
        if tau > .5 and r.random() < dt * 26: a = r.uniform(0, 6.28); L = r.uniform(0, 1) ** .5 * 24 * min(tau - .3, 1.6); q = P[r.integers(len(P))]; s.fl.pool(q[0] * .8 + L * .3 * np.cos(a), q[1] * .8 + L * .3 * np.sin(a), r.uniform(2.5, 5.) * (.5 + .5 * min(tau, 2)))
        if u > .55 and s.b.i < 40 and r.random() < dt * 34: q = P[r.integers(len(P))]; s.b.add(q[None] * [1, 1, 0] + [0, 0, 1.2 + q[2] * .5], r.normal(0, 8, (1, 3)))
        [x.step(dt) for x in (s.B, s.g, s.b)]; s.m.step(dt, 4, .8, 12); s.k.step(dt, 6, .4, 8); s.B.draw(); return S + [s.B.S, s.g.S, s.b.S], dict(smoke=s.k.arr((.7, 2.4), 4., .26, .2, .6), motes=s.m.arr((1, .5), 0, .9, .1, .5))
def C_tex(im): t = A.C.texture(im.shape[1::-1], 4, im.tobytes()); t.build_mipmaps(); t.filter = (9987, 9729); t.anisotropy = 8.; return t
def acid_vel(nd, ctr, d): return np.r_[[0, -30. if nd[0] in ('chs', 'hd') else -8, -30], [0, 0, 0]]
SHOTS = dict(
    crush=death('crush', 'guard', 'stagger', 1.0, 3.7, 'Crushed', 'maces and hammers', crush_planes, crush_vel, Crush, tone=.34, hold=.04, shake=4., aim=(62, 36), yaw=(48, 62), sync=.4, low=62., T2=3.4),
    frost=death('frost', 'farmer', 'reach', 2.5, 5.0, 'Frozen, then shattered', 'frost', frost_planes, frost_vel, Frost, tone=.02, shake=1.5, yaw=(28, 44), sync=1.),
    shock=death('shock', 'miner', 'lurch', 2.0, 4.6, 'Burst by lightning', 'shock', lambda d: R.BLAST(d.bone), shock_vel, Shock, tone=.05, shake=4., yaw=(32, 50), close=270., sync=1.),
    acid=death('acid', 'guard', 'drag', .9, 4.7, 'Eaten by acid', 'the sickle, poisons', lambda d: [], acid_vel, Acid, dur=4.6, tone=.55, hold=.1, slow=.45, T2=6., back=.2, yaw=(26, 44), aim=(62, 26), close=250., low=20.))
if __name__ == '__main__':
    st = [float(x) for x in sys.argv[3].split(',')] if len(sys.argv) > 3 else None
    for s in sys.argv[1].split(','): SHOTS[s](st)
