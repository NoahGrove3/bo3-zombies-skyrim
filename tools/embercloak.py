"""embercloak.py - the Dragonborn Cloak (Noah, Dec 22, 21:53: "I like the current Dragonborn cloak with the embers instead of the dragon souls, but just enhance the current one. So make it 4K,
nothing blurry. And it should look really high quality. It shouldn't be distracting or get in the way of seeing what's going on"). Every ember is a real thing with a hard edge, never a
soft card: 46 curled flakes of burning char (a 4096 sheet of black crust and glowing cracks laid over them) and 26 thin bright splinters, each on a node of its own (e00_bb .. e71_bb),
flown one by one by src/Gun.cpp TickLightOrb: born round you, rising slowly, turning over as they go, cooling away. In first person none is born in front of your eyes.
    python3 tools/embercloak.py make | preview"""
import sys, numpy as np, cv2
import voidlook as V, necrolook as NL
from voidlook import fx, f2, WHITE
N, NF = 72, 46; TEX = 'textures\\CurseOfAlduin\\fx\\ember_char4k.dds'


def sheet():
    """black crust broken into plates, fire showing down in every crack, the finer cracks cooler; ash bloom on the plates"""
    n = 4096; r = np.random.default_rng(12); W = np.zeros((n, n), np.float32)
    def noise(k, s): return cv2.resize(r.random((k, k)).astype(np.float32), (s, s), interpolation=cv2.INTER_CUBIC)
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32); wx, wy = (noise(40, n) - .5) * 90 + (noise(220, n) - .5) * 22, (noise(40, n) - .5) * 90 + (noise(220, n) - .5) * 22
    for m, a, w in ((420, 1., 17), (2600, .62, 7), (14000, .30, 3.2)):
        g = np.ones((n, n), np.uint8); p = r.integers(0, n, (m, 2)); g[p[:, 1], p[:, 0]] = 0; d, lab = cv2.distanceTransformWithLabels(g, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); e = ((lab != np.roll(lab, 2, 0)) | (lab != np.roll(lab, 2, 1))).astype(np.uint8); d2 = cv2.distanceTransform(1 - e, cv2.DIST_L2, 5); W = np.maximum(W, a * np.exp(-(cv2.remap(d2, xx + wx, yy + wy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP) / w) ** 1.3))
    heat = np.clip(W * (.35 + 1.0 * np.clip(noise(14, n), 0, 1)) + .10 * noise(500, n) * noise(30, n), 0, 1); ash = np.clip(noise(900, n) * .5 + noise(3000, n) * .5, 0, 1); x = [0, .10, .28, .52, .78, 1]
    c = np.dstack([np.interp(heat, x, q) for q in ([.030, .10, .55, 1., 1., 1.], [.022, .025, .10, .34, .66, .92], [.020, .012, .010, .035, .16, .55])]).astype(np.float32); c += (ash * .035 * (1 - np.clip(heat * 5, 0, 1)))[..., None]; w, NL.WORK = NL.WORK, V.WORK; NL.dds(c, V.FXT / 'ember_char4k.dds', mips=13); NL.WORK = w
    cv2.imwrite('/tmp/ember4k.jpg', (np.clip(c[1200:1900, 1200:2200, ::-1], 0, 1) * 255).astype(np.uint8))


def flake(L, k, r):
    """a chip of char, its outline torn, curled along its length and thick enough to see edge on: 1 unit = its half length"""
    L.append(f'shape Flake{k} tex={TEX} color=1,1,1,1 scale={r.uniform(1.5, 2.1):.2f} blend=opaque parent=e{k:02d}_bb pulse={r.uniform(.5, 1.1):.2f},0.72,1.15'); m = 11; a = np.linspace(0, 2 * np.pi, m, endpoint=False) + r.uniform(-.2, .2, m); R = r.uniform(.55, 1.05, m); asp = r.uniform(.45, .8); cu = r.uniform(.3, .8) * r.choice([-1, 1]); u0 = r.random(2); P = [np.zeros(3)] + [np.array([R[i] * np.cos(a[i]), R[i] * np.sin(a[i]) * asp, 0]) for i in range(m)]
    P = [p + [0, 0, cu * p[0] ** 2 + .12 * r.normal()] for p in P]; b = 0
    def tri(q, uv):
        nonlocal b
        n = np.cross(q[1] - q[0], q[2] - q[0]); n /= np.linalg.norm(n) + 1e-9
        for p, w in zip(q, uv): L.extend(['v %.4f %.4f %.4f %.4f %.4f 1 1 1 1' % (*p, *w), 'n %.3f %.3f %.3f' % tuple(n)])
        L.append(f't {b} {b + 1} {b + 2}'); b += 3
    th = .10; uv = [u0 + p[:2] * .035 for p in P]
    for i in range(m):
        j = 1 + (i + 1) % m; i += 1; up = np.array([0, 0, th]); tri([P[0] + up, P[i] + up * .3, P[j] + up * .3], [uv[0], uv[i], uv[j]]); tri([P[0] - up, P[j] - up * .3, P[i] - up * .3], [uv[0] + .3, uv[j] + .3, uv[i] + .3])
        tri([P[i] + up * .3, P[i] - up * .3, P[j] - up * .3], [uv[i]] * 3); tri([P[i] + up * .3, P[j] - up * .3, P[j] + up * .3], [uv[j]] * 3)


def splinter(L, k, r):
    """a thin sliver burning right through, along +y"""
    c = [(1., .60, .20), (1., .46, .11), (1., .34, .06)][k % 3]; L.append(f'shape Splinter{k} tex={WHITE} color={f2(c)},1 scale={r.uniform(1.6, 2.2):.2f} blend=opaque parent=e{k:02d}_bb pulse={r.uniform(.35, .8):.2f},0.6,1.2'); q = [np.array([.075 * np.cos(i * 2.094), -.1, .075 * np.sin(i * 2.094)]) for i in range(3)]; A, B = np.array([0, 1., 0]), np.array([0, -1., 0]); b = 0
    for i in range(3):
        for t in ((A, q[(i + 1) % 3], q[i]), (B, q[i], q[(i + 1) % 3])):
            n = np.cross(t[1] - t[0], t[2] - t[0]); n /= np.linalg.norm(n); [L.extend(['v %.4f %.4f %.4f .5 .5 1 1 1 1' % tuple(p), 'n %.3f %.3f %.3f' % tuple(n)]) for p in t]; L.append(f't {b} {b + 1} {b + 2}'); b += 3


def make():
    r = np.random.default_rng(5); sheet(); L = []; [(flake if k < NF else splinter)(L, k, r) for k in range(N)]; fx('embercloak', L, [(f'e{k:02d}_bb', 0, 0, 0) for k in range(N)])


class Embers:
    """the flight, number for number what src/Gun.cpp TickLightOrb does"""
    def __init__(s, seed=2, fp=False): s.r = np.random.default_rng(seed); s.fp = fp; s.e = None; s.t = 0
    def born(s, here, any_=False):
        r = s.r; a = r.uniform(0, 6.283); q = (38 + 24 * np.sqrt(r.random())) if s.fp else (20 + 26 * np.sqrt(r.random())); life = r.uniform(2.6, 4.6); u = r.normal(0, 1, 3)
        return dict(p=here + [np.cos(a) * q, np.sin(a) * q, 4 + r.random() * (66 if s.fp else 90)], v=r.uniform(9, 19), sw=r.uniform(-9, 9), ph=r.uniform(0, 6.283), life=life, age=r.random() * life if any_ else 0., k=r.random(), ax=u / np.linalg.norm(u), w=r.uniform(.7, 2.1) * r.choice([-1, 1]))
    def step(s, here, dt, speed=0.):
        s.t += dt; run = np.clip((speed - 60) / 300, 0, 1)
        if s.e is None: s.e = [s.born(here, True) for _ in range(N)]
        for i, e in enumerate(s.e):
            if e['age'] >= e['life']: e = s.e[i] = s.born(here); e['life'] *= 1 - .5 * run
            e['age'] += dt; o = e['p'] - here; f = np.hypot(o[0], o[1]) + 1e-6; e['vel'] = np.array([-o[1] / f * e['sw'] + 5 * np.sin(s.t * 1.1 + e['ph']), o[0] / f * e['sw'] + 5 * np.cos(s.t * .9 + e['ph'] * 1.7), e['v'] * (1 + .25 * np.sin(s.t * 1.6 + e['ph']))]); e['p'] = e['p'] + e['vel'] * dt
            if f > 110: e['age'] = e['life']
    def nodes(s, here, face=None):
        import doommoves as M; o = {}
        for i, e in enumerate(s.e):
            k = np.clip(e['age'] / e['life'], 0, 1); d = e['p'] - here; f = np.hypot(d[0], d[1]); near = np.clip(1 - (f - 60) / 50, 0, 1); size = (.85 + .85 * e['k'] if i < NF else 1.1 + .9 * e['k']) * min(1, k * 7) * (1 - k ** 3) * near
            if i < NF: R = M.spin(e['ax'], s.t * e['w'] + e['ph'])
            else: import glpreview as G; v = e['vel'] / np.linalg.norm(e['vel']); R = G.facing(v)
            m = np.eye(4); m[:3, :3] = R * max(.001, size); m[:3, 3] = e['p']; o[f'e{i:02d}_bb'] = m
        return o


def preview():
    import doomshouts as D, bodypose as B
    R = D.Run('embercloak'); G = R.G; M_ = G.Model('embercloak'); st = dict(x=0.); sc = G.Scene((0, 0, 0), (0, 1, 0), 36); LAMP = np.array([1., .55, .24])
    def speed(t): return 0 if t < 3.4 else 330 * np.clip((t - 3.4) / .5, 0, 1) if t < 6.2 else 330 * np.clip(1 - (t - 6.2) / .45, 0, 1)
    S = Embers()
    def step(t, dt): st['x'] += speed(t) * dt; S.step(np.array([0, st['x'], 0]), dt, speed(t))
    def draw(t, so, fx_, li, sh):
        g = speed(t) / 330; w = t * 8.5; a = np.sin(w) * 42 * g; kn = lambda q: -18 * g - 48 * g * max(0, np.sin(q)); sw = np.sin(w)
        P = {'NPC R Thigh [RThg]': (a - 3, 0, -5), 'NPC L Thigh [LThg]': (-a + 3, 0, 5), 'NPC R Calf [RClf]': (kn(w + 2.2), 0, 0), 'NPC L Calf [LClf]': (kn(w + 2.2 + np.pi), 0, 0), 'NPC Spine1 [Spn1]': (-7 * g, 0, 3 * sw * g)}
        SK, GG = B.pose(P, {'R': np.array([24., 3 - 16 * sw * g, 66 + 5 * g]), 'L': np.array([-24., 3 + 16 * sw * g, 66 + 5 * g])}, (0, 0, -5), np.array([0, 1., 0])); T = G.trs((0, st['x'], 1.2 * np.sin(t * 1.6) * .3 + abs(sw) * 4 * g))
        so.extend([(va, tx, ti, T, ro, R.cloth[1]) for va, tx, ti, _, ro in D.lit_body(R, SK)]); sh.append((0, st['x'], 32, .75)); fx_.append((M_, np.eye(4), t, 1., S.nodes(np.array([0, st['x'], 0])))); fl = .92 + .08 * np.sin(t * 5.1) * np.sin(t * 3.3); li.append((np.array([0, st['x'] - 30, 60]), LAMP * 1.7 * fl)); li.append((np.array([0, st['x'] + 40, 70]), LAMP * .8 * fl))
        an = np.interp(t, [0, 3.2, 4.4, 6.4, 8.6], [-2.35, -1.75, -1.15, -1.0, -2.1]); foc = np.array([0, st['x'] - 14 * g, 78.]); r = np.interp(t, [0, 3, 4.2, 6.4, 8], [190, 205, 270, 270, 120]); sc.look(foc + [r * np.cos(an), r * np.sin(an), 34.], foc)
    R.start(sc, 0., 3); S.step(np.zeros(3), .01); R.play('The Dragonborn Cloak', 'real embers: char flakes and splinters, slow and calm', 1, 8.4, step, draw)
    sw, look = R.sw, R.look; import doommoves as M; Z = [G.zombie(35, 1), G.zombie(20, 2)]; S2 = Embers(7, True); eye = (0, 0, 128); sc2 = G.Scene(eye, (0, 200, 92), 66); R.start(sc2, 0., 4)
    def draw2(t, so, fx_, li, sh):
        m = D.HOLD(t); R.me(so, m); fx_.extend(look.fx(m, t)); fx_.append((M_, np.eye(4), t, 1., S2.nodes(np.zeros(3)))); fl = .92 + .08 * np.sin(t * 5.1) * np.sin(t * 3.3); li.append((np.array([0, 10, 60]), LAMP * 2. * fl))
        for i, (z, p) in enumerate(zip(Z, ([-20, 210 - 22 * t, 0], [80, 320 - 22 * t, 0]))): y, l = R.wander(i, t); R.zed(so, sh, z, np.array(p) + [y, 0, 0], np.pi, None, None, 0, 0, l, t)
    S2.step(np.zeros(3), .01); R.play('The Dragonborn Cloak - first person', 'nothing drifts in front of your eyes', 1, 4., lambda t, dt: S2.step(np.zeros(3), dt), draw2); R.reel.end()
if __name__ == '__main__': [globals()[a]() for a in sys.argv[1:]]
