"""(Noah, Dec 24, 10:51: "Looks great use those") the sickle's twelve abilities, one pair for each poison on the blade, in the Acid Ball's and Acid Shockwave's places while it lasts.
Light from Tier II (2 s) / heavy at Legendary (5 s):

  Bleed      Blood Crescent  a heavy sickle-shaped cut of blood, 8 m through a line      / Open Veins   veins crawl out over the ground 8 m; every bleeding one they reach bursts
  Weakness   Blight Flies    a swarm that settles on one, then two more                  / Rot Cloud    5 m of ground gone rotten for 5 s, blisters swelling and popping under low bad air
  Fire Oil   Oil Splash      a lash of black oil that takes light, 8 m, 4 s              / Ring of Fire the oil flung out 5 m and standing as a wall of flame, 5 s
  Drain      Leech Lash      three toothed tendrils out of the blade; what they drink runs back up them  / Blood Feast  6 m: the blood of all of them drawn up through the air into you
  Paralysis  Stinger         a chitin barb that locks one rigid                          / Lockdown     5 m: a ring of stinger-tails closing in, everything inside seized for 2 s
  Frenzy     Mad Spore       a fat spiked pod that bursts among them                     / Riot         6 m: fungus breaks up out of the ground; six seconds later the maddened burst

    python3 tools/coatspells.py models [name ..] | reel [name ..]        -> assets/fx/.../fx/pz_*.nif, build/blendlook/pz_<name>_reel.mp4"""
import sys, json, numpy as np, voidlook as V, necrolook as NL, magespells as M, acidspells as A
from voidlook import sysd, f2, tube, fx, psys, graft, WHITE, WISP, ROCK
from acidspells import solid, rope, glob, bead
P_ = M.P_; FLAME = M.FLAME
T = {k: P_ + f'pz_{k}.dds' for k in ('blood', 'rot', 'oil', 'chitin', 'spore', 'venom')}; FOAM = A.FOAM
Z3 = np.array([0, 0, 1.])
def rot(v, ax, a): ax = np.asarray(ax, float); ax = ax / np.linalg.norm(ax); return v * np.cos(a) + np.cross(ax, v) * np.sin(a) + np.outer(v @ ax, ax).reshape(v.shape) * (1 - np.cos(a))
OP = lambda s=4.6, x='': f'color=1,1,1,1 scale={s} {x}'.strip()

# ------------------------------------------------------------------ what they are made of
def tiles():
    """each its own stuff, painted through the acid's approved wet surface: how light sits on thick liquid, in that liquid's colours"""
    import cv2
    a = cv2.imread(str(V.WORK / 'acid_liquid.png'))[..., ::-1].astype(np.float32) / 255; g = a[..., 1]; g = np.clip(g / np.percentile(g, 99.6), 0, 1); n = 1024
    def noise(f, s): q = np.random.default_rng(s).normal(0, 1, (f, f)).astype(np.float32); q = cv2.resize(np.tile(q, (3, 3)), (3 * n, 3 * n), interpolation=cv2.INTER_CUBIC)[n:2 * n, n:2 * n]; return q / q.std()
    def ramp(x, *st): x = np.clip(x, 0, 1); return np.dstack([np.interp(x, [s[0] for s in st], [s[1][i] for s in st]) for i in range(3)])
    def put(nm, q): q = np.clip(q, 0, 1).astype(np.float32); NL.dds(q, V.FXT / f'pz_{nm}.dds'); cv2.imwrite(str(V.WORK / f'pz_{nm}.png'), (q[..., ::-1] * 255).astype(np.uint8)); cv2.imwrite(f'/tmp/im/pz_{nm}.jpg', cv2.resize((q[..., ::-1] * 255).astype(np.uint8), (384, 384)))
    clot = noise(13, 5) * .5 + noise(31, 6) * .5
    put('blood', ramp(g + .05 * clot, (0, (.010, .0006, .0006)), (.12, (.024, .0011, .0009)), (.34, (.056, .0026, .0020)), (.62, (.130, .012, .009)), (1, (.95, .66, .58))))
    lum = noise(9, 7) * .5 + noise(40, 8) * .4 + noise(90, 9) * .3
    put('rot', ramp(g * .85 + .10 * lum + .06, (0, (.010, .009, .003)), (.16, (.022, .020, .007)), (.38, (.052, .046, .017)), (.64, (.105, .098, .042)), (1, (.80, .78, .60))) * (1 - .35 * np.clip(noise(22, 10) - .9, 0, 1))[..., None])
    put('oil', ramp(g, (0, (.004, .003, .002)), (.22, (.008, .006, .004)), (.45, (.022, .015, .009)), (.7, (.085, .056, .030)), (1, (.95, .84, .68))))
    put('venom', ramp(g, (0, (.002, .010, .013)), (.2, (.006, .034, .042)), (.45, (.018, .095, .115)), (.7, (.07, .27, .31)), (1, (.80, 1., 1.))))
    # chitin: hard plate, dark teal-black, its growth rings and pits, a dull sheen along it
    yy = np.arange(n)[:, None] / n; w = noise(6, 11) * .05; rg = np.abs(np.sin((yy + w) * np.pi * 14)) ** .35; pit = np.clip(noise(110, 12) - 1.1, 0, 1); st = noise(5, 13) * .3 + cv2.resize(np.random.default_rng(14).normal(0, 1, (8, n)).astype(np.float32), (n, n), interpolation=cv2.INTER_CUBIC) * .5
    k = np.clip(.30 + .42 * rg + .10 * st - .22 * pit, 0, 1); put('chitin', ramp(k, (0, (.006, .012, .014)), (.4, (.022, .050, .056)), (.75, (.075, .150, .160)), (1, (.24, .42, .44))) + (np.clip(rg - .93, 0, 1) * 1.6)[..., None] * np.array([.10, .22, .24]))
    fib = cv2.GaussianBlur(np.random.default_rng(15).normal(0, 1, (n, n)).astype(np.float32), (0, 0), sigmaX=1.2, sigmaY=26); fib /= fib.std(); spot = np.clip(noise(26, 16) - .7, 0, 1.4)
    put('spore', ramp(.34 + .10 * fib + .13 * noise(7, 17) + .20 * g + .28 * spot, (0, (.010, .002, .007)), (.25, (.034, .005, .021)), (.5, (.105, .014, .062)), (.75, (.25, .055, .16)), (1, (1., .74, .90))))

def throw(name, tex, seed, n, far, high, R, k=1.0, tail=.5, drops=1.):
    """liquid flung up and outward, all solid: necks at the root stretching thin, breaking into drops of every size"""
    r = np.random.default_rng(seed); L = []; o = OP(4.6)
    for i in range(n):
        a = i * 2.399 + r.uniform(-.3, .3); up = r.uniform(.25, 1.2); d = np.array([np.cos(a), np.sin(a), 0]); s1 = np.array([-d[1], d[0], 0]); f = r.uniform(.4, 1.) * far * (1.2 - .5 * up); h = high * up * r.uniform(.6, 1.1); w1 = r.uniform(-.08, .08) * far
        P = lambda t: d * (4 + f * t)[:, None] + s1 * (w1 * t * t)[:, None] + Z3 * (4 * h * t * (1 - t * .7))[:, None]; cu = r.uniform(.2, .5) * tail * 2; t = np.linspace(0, cu, 13); u = t / cu; rope(L, 'Necks', P(t), R * r.uniform(.6, 1.2) * (1 - u) ** .8 * (1 + .3 * np.sin(u * 9 + i)) + .06, i, 9, .9 * k, tex=tex, opt=o)
        t = cu + .02
        while t < 1.0: q = P(np.array([t, t + .01])); b = R * r.uniform(.16, .62) * r.random() ** .6 + .3; bead(L, 'Necks', q[0] + r.normal(0, 1 + far * .02 * t, 3), b, q[1] - q[0], int(r.integers(1, 999)), r.uniform(1.1, 2.1)); t += r.uniform(.05, .16) / drops
    fx(name, L)

def puddle(name, tex, R, seed, mask, glow=None, froth=None, k=1.0, domes=60, n=211, scale=4.6, ext=None, uv=118., blobs=None, bub=(1.6, 7.5)):
    """liquid lying on the ground: thick at its middle, thinning to fingers and lone drops, domes swelling in it. mask(X, Y) adds or takes away"""
    r = np.random.default_rng(seed); ex, ey = ext or ((-R, R), (-R, R)); m = int(n * (ey[1] - ey[0]) / (ex[1] - ex[0])); X, Y = np.meshgrid(np.linspace(*ex, n), np.linspace(*ey, m)); H = mask(X, Y, r); keep = H > -.10; dg = X[0, 1] - X[0, 0]; gy, gx = np.gradient(H, dg); m2 = gx ** 2 + gy ** 2 + 1e-7
    pd = np.pad(keep, 1); edge = keep & ~(pd[:-2, 1:-1] & pd[2:, 1:-1] & pd[1:-1, :-2] & pd[1:-1, 2:] & pd[:-2, :-2] & pd[2:, 2:] & pd[:-2, 2:] & pd[2:, :-2]); st = np.where(edge, -(H + .10) / m2, 0); ln = np.abs(st) * np.sqrt(m2); st *= np.minimum(1, 1.1 * dg / (ln + 1e-6)); X2, Y2 = X + gx * st, Y + gy * st; H = np.where(edge, -.10, H)
    z = 1.0 + 3.6 * np.tanh(np.clip(H, -.1, 3) * 2.2) + .30 * np.sin(X2 / 13 + np.sin(Y2 / 17) * 2) * np.sin(Y2 / 11) * np.clip(H * 3, 0, 1) - 2.4 * edge; P = np.dstack([X2, Y2, z]); u = (X2 / uv, Y2 / uv); L = []
    solid(L, 'Pool', P, u, k, closed=False, keep=keep, opt=OP(scale, 'uscroll=23 vscroll=31'), tex=tex)
    if froth is not None: rim = np.clip(1 - np.abs(H - .10) / .30, 0, 1); solid(L, 'Froth', P + [0, 0, .5], (X2 / 95, Y2 / 95), closed=False, keep=keep, alpha=rim * .9 + .08, blend='add', opt=f'color={f2(froth)},1 scale=.7 uscroll=23 vscroll=31', tex=FOAM)
    if glow is not None: solid(L, 'Glow', P + [0, 0, .8], (X2 / 240, Y2 / 240), closed=False, keep=keep, alpha=np.clip(H * 1.4, 0, 1), blend='add', opt=f'color={f2(glow)},1 scale=.42 uscroll=9 vscroll=-7 pulse=1.7,.6,1.2', tex=WISP)
    ok = np.argwhere(H > .22)
    for q in range(domes if len(ok) else 0): i, j = ok[r.integers(len(ok))]; s = bub[0] + bub[1] * r.random() ** 2.6; Q, uq = glob((s, s, s), 60 + q, .03, 9, 14); solid(L, 'Domes', Q[..., [0, 2, 1]] * [1, 1, .72] + [X[i, j], Y[i, j], z[i, j] - s * .12], (uq[0] * .2 + q * .1, uq[1] * .2), k, flip=False, tex=tex, opt=OP(scale))
    fx(name, L); ok = np.argwhere(H > .1); return np.array([[X[i, j], Y[i, j], z[i, j] + 2] for i, j in ok[r.integers(0, len(ok), 500)]])
def blots(n, R, s0, s1, pw=.62, thr=.62, rim=.995, hole=0.):
    def f(X, Y, r):
        H = np.zeros_like(X); q = np.hypot(X, Y) / R
        for _ in range(n): a = r.uniform(0, 6.283); d = R * (hole + (.96 - hole) * r.random() ** pw); s = r.uniform(s0, s1) * (1.12 - .6 * d / R); el = r.uniform(1, 2.6); c, s_ = np.cos(a), np.sin(a); x, y = (X - d * c) * c + (Y - d * s_) * s_, -(X - d * c) * s_ + (Y - d * s_) * c; H += np.exp(-((x / (s * el)) ** 2 + (y / s) ** 2) * 1.5)
        H -= thr + 1.2 * np.clip(q - .6, 0, 1) ** 2; return np.where(q > rim, -1, H)
    return f
def rolls(name, kit, n, R0, size, sp, tint, al, rate, life=(1.5, .4), z=10, sc=(.45, 2.2), once=.09): return [sysd(f'{name}{q}', kit, np.array([np.cos(a), np.sin(a), 0]) * R0 + np.random.default_rng(q).normal(0, 1, (50, 3)) * [7, 7, 3] + [0, 0, z], rate, life, size, sp, 10, tint, al, 1., (np.cos(a), np.sin(a), .07), (.30, .18), (.06, .8), sc, once=once) for q in range(n) for a in (q * 2 * np.pi / n + .1,)]

# ------------------------------------------------------------------ Bleed
BL = (.26, .010, .007)
def crescent():
    """one thick sickle of blood, its front keen, its body heavy, its back torn away in strings and drops; it lies in its own plane and flies along y"""
    r = np.random.default_rng(2401); L = []; a = np.linspace(-1.28, 1.28, 121); u = a / 1.28; R0 = 78.; w = 22 * (1 - np.abs(u) ** 2.2) ** .75 + .3; th = 6.2 * (1 - np.abs(u) ** 2.4) ** .7 + .12
    pr = np.array([(1, 0), (.80, .30), (.45, .72), (0, 1.), (-.5, .92), (-.88, .50), (-1, 0), (-.88, -.50), (-.5, -.92), (0, -1.), (.45, -.72), (.80, -.30), (1, 0)]); q = np.linspace(0, 1, 13); pr = np.c_[np.interp(np.linspace(0, 1, 25), q, pr[:, 0]), np.interp(np.linspace(0, 1, 25), q, pr[:, 1])]
    rag = 1 + .16 * np.sin(a * 11 + 1) + .12 * np.sin(a * 23 + 2) + .09 * np.sin(a * 41); P = np.zeros((121, 25, 3))
    for i in range(121):
        d = np.array([np.sin(a[i]), np.cos(a[i]), 0]); back = np.where(pr[:, 0] < 0, rag[i], 1.); P[i] = d * (R0 + pr[:, 0] * w[i] * back)[:, None] + Z3 * (pr[:, 1] * th[i] * (1 + .12 * np.sin(a[i] * 17 + pr[:, 0] * 5)))[:, None] - [0, R0, 0]
    solid(L, 'Cut', P, (np.linspace(0, .7, 25)[None], a[:, None] * 1.05), 1.1, tex=T['blood'], opt=OP(5.4, 'vscroll=1.3'))
    solid(L, 'Edge', P * [1.004, 1.004, 1.03], (np.linspace(0, 2, 25)[None], a[:, None] * 3), alpha=np.clip(pr[:, 0], 0, 1)[None] ** 2 * .8 * (1 - np.abs(u) ** 4)[:, None], blend='add', opt=f'color=1.,.16,.09,1 scale=.8 vscroll=0.9', tex=FOAM)
    for k in range(44):
        i = int(np.clip(r.normal(60, 28), 6, 114)); d = np.array([np.sin(a[i]), np.cos(a[i]), 0]); p0 = d * (R0 - w[i] * .8) - [0, R0, 0]; ln = r.uniform(22, 78) * (1 - .4 * abs(u[i])); t = np.linspace(0, 1, 13); sd = np.array([np.cos(a[i]), -np.sin(a[i]), 0]); C = p0 + np.array([0, -1., 0]) * (ln * t)[:, None] + sd * (np.sin(t * 4 + k) * 5 * t)[:, None] + Z3 * (r.uniform(-7, 7) * t + np.sin(t * 5 + k * 2) * 2.5 * t)[:, None]
        rope(L, 'Torn', C, r.uniform(1.4, 4.0) * (1 - t) ** .7 * (1 + .35 * np.sin(t * 13 + k)) + .06, k, 8, 1., tex=T['blood'], opt=OP(5.0))
        for m in range(4): bead(L, 'Torn', C[-1] + r.normal(0, 3.5, 3) + [0, -r.uniform(2, 34), 0], .4 + 1.9 * r.random() ** 2, np.array([0, 1., 0]), k * 5 + m, r.uniform(1.3, 2.4))
    fx('pz_crescent', L); B = P[8:-8, 12] * .98
    graft('pz_crescent', [sysd('PSYS_drop', 'mote', B, 60, (.5, .2), (.22, .10), (90, 50), -520, BL, 1., .95, (0, -1, 0), (.7, .4), (.02, .3), (1, .5)), sysd('PSYS_mist', 'smoke', B, 34, (.55, .2), (9, 3), (120, 40), 6, (.17, .016, .010), .40, 1., (0, -1, 0), (.25, .1), (.15, .65), (.5, 2.1))])
    r = np.random.default_rng(2402); B = r.normal(0, 1, (240, 3)) * [7, 5, 12]
    throw('pz_blood_hit', T['blood'], 2403, 24, 74, 34, 3.0); psys('pz_blood_spray', [sysd('PSYS_drops', 'mote', B, 1300, (.75, .25), (.26, .11), (260, 130), -820, BL, 1., .9, fade=(.02, .3), scale=(1, .6), once=.06), sysd('PSYS_mist', 'smoke', B, 130, (.8, .25), (13, 4), (90, 40), -14, (.20, .018, .012), .50, 1., fade=(.08, .7), scale=(.5, 2.1), once=.07)])
    puddle('pz_blood_pool', T['blood'], 70, 2404, blots(38, 70, 5, 17, thr=.5), domes=0, n=101, scale=5.2, uv=80)
def veins():
    """what Open Veins does: veins as thick as a wrist crawl out over the ground to eight metres, forking, beating; and the burst on each bleeding one"""
    r = np.random.default_rng(2411); L = []; R8 = 560.
    def go(p, a, ln, w, deep, d0):
        m = max(6, int(ln / 13)); q = [np.array(p, float)]
        for _ in range(m): a += r.normal(0, .20) + .10 * np.sin(np.arctan2(q[-1][1], q[-1][0]) - a) * (deep < 3); q.append(q[-1] + np.array([np.cos(a), np.sin(a)]) * ln / m)
        q = np.array(q); q = q[np.hypot(*q.T) < R8]
        if len(q) < 5: return
        t = np.linspace(0, 1, len(q)); wd = w * (1 - .72 * t) * (1 + .22 * np.sin(np.arange(len(q)) * .9 + a * 5)); wd[-1] = .1; C = np.c_[q, wd * .35 + .4 + 1.6 * np.abs(np.sin(np.arange(len(q)) * .5)) * (deep > 0)]
        rope(L, 'Veins', C, wd, int(a * 9) % 97, 8, 1., tex=T['blood'], opt=OP(5.0, 'vscroll=.8'))
        for j in range(len(q)): L_[0].append([*C[j], d0 + j])
        if deep: [go(q[j], a + r.choice([-1, 1]) * r.uniform(.35, .8), ln * r.uniform(.42, .62) * (1 - j / len(q)) * 1.7, wd[j] * .72, deep - 1, d0 + j) for j in range(3, len(q) - 2, max(3, len(q) // 6)) if r.random() < .8]
    L_ = [[]]
    for k in range(11): go((np.cos(k * .571) * 14, np.sin(k * .571) * 14), k * .571 + r.normal(0, .12), 540, r.uniform(4.6, 6.6), 2, 0)
    Lg = np.array(L_[0]); fx('pz_veins', L); print('veins', len(L)); G = Lg[r.integers(0, len(Lg), 600), :3]
    graft('pz_veins', [sysd('PSYS_seep', 'smoke', G + [0, 0, 3], 60, (.9, .3), (13, 4), (26, 12), 6, (.17, .014, .010), .34, 1., (0, 0, 1), (.4, .2), (.2, .65), (.5, 1.9))])
    throw('pz_vein_burst', T['blood'], 2412, 40, 150, 74, 5.2, tail=.42, drops=1.2); B = r.normal(0, 1, (260, 3)) * [9, 8, 22]
    psys('pz_vein_spray', [sysd('PSYS_drops', 'mote', B, 2600, (1.0, .3), (.30, .12), (430, 210), -900, BL, 1., .9, fade=(.02, .3), scale=(1, .6), once=.07), sysd('PSYS_fine', 'streak', B, 500, (.5, .2), (.36, .12), (520, 200), -800, BL, .8, .9, fade=(.02, .4), scale=(1, .4), once=.05), sysd('PSYS_mist', 'smoke', B, 260, (1.2, .3), (24, 8), (170, 80), -10, (.21, .018, .012), .50, 1., fade=(.08, .7), scale=(.5, 2.1), once=.09)])
# ------------------------------------------------------------------ Weakness
YE = (.62, .54, .13)
def flies():
    """a swarm of real flies, each on a node of its own (src/CoatFx.inl flies them)"""
    r = np.random.default_rng(2421); L = []; N = 18
    for k in range(N):
        s = r.uniform(.95, 1.45); o = f'color=1.,.72,.55,1 scale=.62 parent=F{k}'
        for c, rr in (((0, -2.4, 0), (1.25, 2.3, 1.15)), ((0, .6, .25), (1.15, 1.35, 1.15)), ((0, 2.35, .05), (.95, .75, .85))): Q, uq = glob(tuple(x * s for x in rr), k + 1, .03, 9, 12); solid(L, f'Fly{k}', Q + np.array(c) * s, (uq[0] * .22 + k * .13, uq[1] * .15), 1., flip=True, tex=T['chitin'], opt=o)
        for q in range(6): sx = 1 if q % 2 else -1; j = q // 2; t = np.linspace(0, 1, 6); rope(L, f'Fly{k}', np.c_[sx * (.6 + 2.1 * np.sin(t * 2.0)), (1. - j) * .9 + (1 - j) * 1.1 * t, -.6 - 2.2 * t ** 1.5] * s, np.full(6, .13 * s), q, 4, .8, tex=T['chitin'], opt=o)
        for sx in (-1, 1):   # (wings, bent and lifted, seen from both sides)
            t = np.linspace(0, 1, 8); w = np.linspace(-1, 1, 5); P = np.array([[(sx * (.5 + 4.9 * a), -.6 - 2.3 * a + b * 1.35 * np.sin(np.pi * min(1, a * .85 + .1)), 1.0 + 1.5 * a + .3 * b * b) for b in w] for a in t]) * s; solid(L, f'Wing{k}', P, (w[None] * .2 + k * .1, t[:, None] * .4), closed=False, blend='add', alpha=.55, tex=WISP, opt=f'color=.60,.62,.42,1 scale=.55 parent=F{k} pulse=.05,.35,1.')
    fx('pz_flies', L, [(f'F{k}', 0, 0, 0) for k in range(N)]); B = r.normal(0, 13, (200, 3))
    graft('pz_flies', [sysd('PSYS_sick', 'smoke', B, 16, (.9, .2), (12, 4), (16, 8), 6, (.20, .175, .045), .26, 1., None, None, (.25, .6), (.6, 1.8)), sysd('PSYS_gnat', 'mote', B, 26, (.5, .2), (.07, .02), (120, 60), 0, YE, .9, .8, None, None, (.05, .3), (1, .7))])
    throw('pz_rot_hit', T['rot'], 2422, 14, 52, 26, 2.2)
def rotcloud():
    r = np.random.default_rng(2431); G = puddle('pz_rot_ground', T['rot'], 350, 2432, blots(150, 350, 12, 46), glow=(.30, .26, .05), froth=(.55, .50, .20), domes=110, bub=(2., 12.))
    # blisters: skins swollen up out of it, wrinkled at the foot, a dark mouth where some have split (B0..B11 swell and burst one after another)
    L = []; nodes = []
    for k in range(12):
        a = k * 2.399; d = 70 + 235 * ((k + .5) / 12) ** .6; s = r.uniform(15, 27); nodes.append((f'B{k}', d * np.cos(a), d * np.sin(a), 0)); t = np.linspace(0, np.pi * .62, 24)[:, None]; b = np.linspace(0, 2 * np.pi, 33)[None]; w = 1 + .05 * np.sin(b * 5 + k) + .035 * np.sin(b * 9 + t * 4) * t; P = np.dstack([np.sin(t) * np.cos(b) * w, np.sin(t) * np.sin(b) * w, (np.cos(t) * np.ones_like(b) + .28) * .82]) * s
        solid(L, f'Skin{k}', P, (b / 6.283 * 1.0 + k * .2, t * .5), 1.1, tex=T['rot'], opt=OP(5.6) + f' parent=B{k}', flip=False); solid(L, f'Lit{k}', P * 1.01, (b / 6.283 * 2, t), blend='add', alpha=np.broadcast_to(np.clip(1 - t / 1.2, 0, 1), P.shape[:2]), tex=WISP, opt=f'color=.62,.56,.16,1 scale=.55 rim=1 parent=B{k} pulse={1.1 + .13 * k:.2f},.4,1.2')
    fx('pz_rot_blisters', L, nodes); q = 330 * np.sqrt(r.random(500)); a = r.uniform(0, 6.283, 500); B = np.c_[q * np.cos(a), q * np.sin(a), r.uniform(4, 30, 500)]
    psys('pz_rot_air', [sysd('PSYS_low', 'smoke', B, 46, (2.2, .5), (46, 14), (26, 14), 5, (.215, .190, .055), .30, 1., None, None, (.3, .6), (.6, 1.6)), sysd('PSYS_curl', 'smoke', B + [0, 0, 14], 24, (1.6, .4), (22, 7), (40, 18), 16, (.32, .285, .085), .28, 1., (0, 0, 1), (.7, .3), (.25, .6), (.5, 1.9)), sysd('PSYS_gnat', 'mote', B + [0, 0, 26], 34, (.9, .3), (.075, .02), (130, 60), 0, YE, .9, .7, None, None, (.05, .3), (1, .7))])
    throw('pz_rot_pop', T['rot'], 2433, 16, 74, 22, 4.2, tail=.36, drops=1.3); psys('pz_rot_burst', rolls('PSYS_roll', 'smoke', 12, 40, (32, 10), (620, 180), (.215, .19, .055), .46, 80))
# ------------------------------------------------------------------ Fire Oil
SOOT = (.045, .036, .030)
def flames(L, spots, nm, hk, seed, par=None, nk=3):
    r = np.random.default_rng(seed)
    for k, (x, y, h) in enumerate(spots):
        m = k % nk; vs, sc = ((.55, 1.15), (.72, 1.0), (.47, 1.25))[m]; name = f'{nm}{m}'
        if not any(l.startswith(f'shape {name} ') for l in L): L.append(f'shape {name} tex={FLAME} color=1,1,1,1 scale={sc} blend=add falloff=1 vscroll={vs} pulse={.31 + .11 * m},.72,1.12' + (f' parent={par}' if par else ''))
    order = {}
    for k, s in enumerate(spots): order.setdefault(k % nk, []).append(s)
    out = []; heads = [l for l in L if l.startswith(f'shape {nm}')]; [L.remove(h) for h in heads]
    for m, sp in order.items():
        L.append(heads[m]); vs = (.55, .72, .47)[m]
        for k, (x, y, h) in enumerate(sp): h = h * hk; t = np.linspace(0, 1, 14); ph = r.uniform(0, 6.28); C = np.c_[x + np.sin(t * 5 + ph) * .10 * h * t, y + np.cos(t * 4 + ph) * .10 * h * t, h * t - 2]; M.tongue(L, C, h * .17 * np.interp(t, [0, .12, .35, .7, 1], [.55, .95, 1, .5, .02]), np.interp(t, [0, .1, .4, 1], [.15, .9, 1, 0]), r.random(), vs, .55, k + 50 * m, 10, .2)
def oilsplash():
    r = np.random.default_rng(2441); L = []
    for k in range(9):   # (the lash of it off the blade, black and whole)
        t = np.linspace(0, 1, 22); a = r.uniform(-.13, .13); ln = r.uniform(150, 260); C = np.c_[np.sin(a) * ln * t + np.sin(t * 7 + k) * 5, ln * t, 14 * np.sin(np.pi * t) + r.uniform(-7, 7) + np.cos(t * 6 + k) * 4]; rope(L, 'Lash', C, r.uniform(3.4, 7.5) * np.sin(np.pi * (.08 + .92 * t)) ** .7 * (1 + .35 * np.sin(t * 17 + k * 2)) + .1, k, 10, 1., tex=T['oil'], opt=OP(5.6))
        for m in range(14): j = r.random(); bead(L, 'Lash', np.array([np.interp(j, t, C[:, i]) for i in range(3)]) + r.normal(0, 8, 3), .5 + 2.6 * r.random() ** 2, np.array([0, 1., .1]), k * 14 + m, r.uniform(1.2, 2.4))
    fx('pz_oil_lash', L); LN = 560.
    def line(X, Y, r):
        H = np.zeros_like(X)
        for _ in range(120): y = r.uniform(18, 545); s = r.uniform(9, 26); x = r.normal(0, 17) ; el = r.uniform(1, 2.4); H += np.exp(-(((Y - y) / (s * el)) ** 2 + ((X - x) / s) ** 2) * 1.5)
        return np.where((np.abs(X) > 78) | (Y < 4) | (Y > 566), -1, H - .60)
    G = puddle('pz_oil_line', T['oil'], 0, 2442, line, domes=30, n=61, ext=((-80, 80), (0, 570)), scale=5.6, uv=90, froth=(.9, .42, .10)); L = []; nd = []
    for q in range(8): sp = [(float(np.clip(r.normal(0, 19), -36, 36)), r.uniform(-36, 36), r.uniform(26, 66) * (.62 + .05 * q)) for _ in range(22)]; nd.append((f'S{q}', 0, 35 + 70 * q, 0)); flames(L, sp, f'Fire{q}_', 1., 2443 + q, f'S{q}', 2)
    fx('pz_oil_fire', L, nd); graft('pz_oil_fire', [sysd('PSYS_smk', 'smoke', G + [0, 0, 44], 26, (1.5, .4), (22, 7), (50, 18), 44, SOOT, .40, 1., (0, 0, 1), (.3, .2), (.3, .65), (.6, 2.0)), sysd('PSYS_em', 'mote', G, 46, (1.2, .5), (.11, .04), (80, 34), 30, M.HOTC, 1., 2.2, (0, 0, 1), (.5, .3), (.1, .5), (1, .3))])
def ringfire():
    r = np.random.default_rng(2451); L = []; G = puddle('pz_oil_ring', T['oil'], 352, 2452, lambda X, Y, r: np.where(np.hypot(X, Y) > 350, -1, blots(170, 340, 10, 26, pw=1., hole=.86, thr=.45)(X, Y, r)), domes=40, scale=5.6, uv=90, froth=(.9, .42, .10), n=241)
    sp = [((330 + r.normal(0, 9)) * np.cos(a), (330 + r.normal(0, 9)) * np.sin(a), r.uniform(46, 118)) for a in np.arange(200) * 2 * np.pi / 200 + r.uniform(-.015, .015, 200)]; flames(L, sp, 'Wall', 1., 2453); fx('pz_ring_fire', L); a = r.uniform(0, 6.283, 500); B = np.c_[330 * np.cos(a), 330 * np.sin(a), r.uniform(4, 60, 500)]
    graft('pz_ring_fire', [sysd('PSYS_smk', 'smoke', B + [0, 0, 60], 44, (1.6, .4), (28, 9), (56, 20), 48, SOOT, .38, 1., (0, 0, 1), (.3, .2), (.3, .65), (.6, 2.0)), sysd('PSYS_em', 'mote', B, 90, (1.4, .5), (.12, .04), (90, 40), 34, M.HOTC, 1., 2.2, (0, 0, 1), (.5, .3), (.1, .5), (1, .3))])
    # the flash of it rolling out from the blade to where it stands
    L = []; sp = [((322 + r.normal(0, 8)) * np.cos(a), (322 + r.normal(0, 8)) * np.sin(a), r.uniform(24, 58)) for a in np.arange(96) * 2 * np.pi / 96]; flames(L, sp, 'Roll', 1., 2454); fx('pz_ring_roll', L); psys('pz_ring_burst', rolls('PSYS_roll', 'smoke', 14, 40, (30, 10), (720, 180), (.16, .13, .11), .5, 80) + [sysd('PSYS_hot', 'streak', r.normal(0, 14, (200, 3)) + [0, 0, 24], 1500, (.7, .3), (.6, .25), (560, 220), -520, M.HOTC, 1., 2.4, fade=(.02, .45), scale=(1, .3), once=.07)])
# ------------------------------------------------------------------ Drain
CR = (.62, .05, .26)
def lash():
    """a tendril in 26 links, thick at the blade and thin at its end, ridged, toothed; the last link is a mouth. Each link on its node, laid along the lash's own curve; what it drinks swells each link in turn"""
    r = np.random.default_rng(2461); N = 26; G_ = 18.; L = []
    for i in range(N - 1):
        k = (1 - .62 * i / N) * .74 * np.interp(i, [0, 1, 2, 3, 4], [.16, .42, .68, .88, 1.]); y = np.linspace(-G_ * .82, G_ * .82, 15); R = 4.6 * k * (1 + .20 * np.cos(y / G_ * np.pi * 2) - .10 * np.abs(y / G_) ** 3); C = np.c_[y * 0, y, y * 0]; rope(L, f'Link{i}', C, np.maximum(R, .2), i, 14, 1., tex=T['blood'], opt=OP(4.6) + f' parent=S{i}')
        for q in range(5): a = q * 1.2566 + i * .7; d = np.array([np.cos(a), 0, np.sin(a)]); t = np.linspace(0, 1, 7); c0 = d * R[7] * .8 + [0, r.uniform(-6, 6), 0]; rope(L, f'Tooth{i}', c0 + d * (5.4 * k * t)[:, None] + np.array([0, -1., 0]) * (6.0 * k * t ** 2)[:, None], 1.15 * k * (1 - t) + .04, q, 6, 1.2, tex=T['chitin'], opt=OP(2.2) + f' parent=S{i}')
        solid_tube(L, f'Vein{i}', C, R * 1.05, f'color={f2(CR)},1 scale=.9 rim=1 vscroll=.7 parent=S{i}')
    m = N - 1; t = np.linspace(0, 1, 16)   # (the mouth: four hooked fangs round a dark throat)
    for q in range(4): a = q * np.pi / 2 + .4; d = np.array([np.cos(a), 0, np.sin(a)]); rope(L, 'Fang', d * (2.4 + 7 * np.sin(t * 2.5))[:, None] + np.array([0, 1., 0]) * (17 * t - 5)[:, None], 2.3 * (1 - t) ** .8 + .05, q, 9, 1.2, tex=T['chitin'], opt=OP(2.6) + f' parent=S{m}')
    rope(L, 'Head', np.c_[t * 0, 12 * t - 12, t * 0], 1.6 + 3.0 * np.sin(np.pi * (.15 + .7 * t)), 3, 14, 1., tex=T['blood'], opt=OP(4.6) + f' parent=S{m}'); fx('pz_lash', L, [(f'S{i}', 0, i * G_, 0) for i in range(N)])
    B = r.normal(0, 1, (160, 3)) * [6, 6, 8]; psys('pz_lash_bite', [sysd('PSYS_drops', 'mote', B, 900, (.6, .2), (.22, .09), (190, 90), -620, CR, 1., 1., fade=(.02, .3), scale=(1, .5), once=.06), sysd('PSYS_mist', 'smoke', B, 90, (.8, .2), (12, 4), (70, 30), 4, (.20, .016, .075), .44, 1., fade=(.1, .7), scale=(.5, 2.0), once=.07)])
def solid_tube(L, name, C, R, opt, tex=WISP, al=.8):
    L.append(f'shape {name} tex={tex} {opt} blend=add'); t = np.linspace(0, 1, len(C)); tube(L, C, R, np.sin(np.pi * t) ** .5 * al, lambda i_, q: (q, t[i_] * .6), 12)
def feast():
    """Blood Feast: the blood of each drawn up out of it - a stream of 24 lengths, each on its node, that src/CoatFx.inl runs from its chest up and round into you; and the tide of it drawn in along the ground from six metres"""
    r = np.random.default_rng(2471); N = 24; L = []
    for i in range(N):
        for q in range(3): t = np.linspace(-1, 1, 13); a = q * 2.094 + i * .5; o = 2.6; C = np.c_[np.cos(a + t * 1.6) * o, t * 19, np.sin(a + t * 1.6) * o]; rope(L, f'Str{i}', C, 1.9 * (1 - t ** 2) ** .6 * (1 + .3 * np.sin(t * 6 + i + q)) + .05, i + q, 8, 1.1, tex=T['blood'], opt=OP(5.4) + f' parent=S{i}')
        for m in range(4): bead(L, f'Str{i}', np.array([r.normal(0, 6), r.uniform(-14, 14), r.normal(0, 6)]), .5 + 1.6 * r.random() ** 2, np.array([0, 1., 0]), i * 4 + m, r.uniform(1.4, 2.4))
        solid_tube(L, f'Glo{i}', np.c_[np.zeros(9), np.linspace(-20, 20, 9), np.zeros(9)], np.full(9, 5.5), f'color={f2(CR)},1 scale=.75 falloff=1 vscroll=.5 parent=S{i}', al=.7)
    fx('pz_stream', L, [(f'S{i}', 0, 0, 0) for i in range(N)])
    a = np.linspace(0, 2 * np.pi, 433)[None]; am = 1 + .22 * np.sin(a * 7 + 1) + .15 * np.sin(a * 13 + .3) + .12 * np.sin(a * 29); pr = np.array([(46, 0), (34, 3), (20, 8), (8, 13), (-2, 14.5), (-8, 12), (-9, 7), (-5, 2), (-3, 0)]); s = np.linspace(0, 1, 9); u = np.linspace(0, 1, 30); x, z = np.interp(u, s, pr[:, 0])[:, None], np.interp(u, s, pr[:, 1])[:, None]
    R_ = 420 - 12 + x * am + 5 * np.sin(a * 11); P = np.dstack([R_ * np.cos(a), R_ * np.sin(a), z * am]); L = []; solid(L, 'Tide', P, (a / 6.2832 * 24, u[:, None] * .7), 1., opt=OP(5.0, 'vscroll=-.8'), tex=T['blood'], flip=False); solid(L, 'Tide_net', P * [1, 1, 1.02] + [0, 0, .5], (a / 6.2832 * 24, u[:, None]), blend='add', alpha=np.broadcast_to(np.clip(z / 14, 0, 1) ** 2 * .7, P.shape[:2]), opt=f'color={f2(CR)},1 scale=.8 vscroll=-.7', tex=FOAM); fx('pz_tide', L)
    B = r.normal(0, 1, (200, 3)) * [16, 16, 34]; psys('pz_drink', [sysd('PSYS_mist', 'smoke', B, 120, (.9, .3), (17, 5), (60, 30), 8, (.20, .016, .075), .40, 1., fade=(.1, .7), scale=(.6, 1.8), once=.3), sysd('PSYS_drops', 'mote', B, 400, (.7, .2), (.13, .05), (90, 40), 40, CR, 1., 1.4, fade=(.05, .4), scale=(1, .3), once=.35)])
# ------------------------------------------------------------------ Paralysis
CY = (.22, .78, .86); CYP = (.72, .98, 1.)
def barb(L, C, R, seed, name='Barb', o=None, thorns=7):
    """a stinger along C: banded plates overlapping, thorns down its back, needle-ended"""
    r = np.random.default_rng(seed); n = len(C); t = np.linspace(0, 1, n); g = np.gradient(C, axis=0); g /= np.linalg.norm(g, axis=1, keepdims=True); bands = 1 + .16 * ((t * 7.0) % 1) ** 1.5 * (t < .8); rope(L, name, C, R * bands, seed, 14, 1.2, tex=T['chitin'], opt=o)
    bk = np.gradient(g, axis=0); bk = -bk / (np.linalg.norm(bk, axis=1, keepdims=True) + 1e-9)
    for k in range(thorns): i = int((.10 + .62 * k / thorns) * n); u = np.linspace(0, 1, 7); d = bk[i] * .85 - g[i] * .1 if np.linalg.norm(bk[i]) > .5 else np.cross(g[i], [1, .2, .1]); rope(L, name, C[i] + d * (R[i] * (.6 + 2.6 * u))[:, None] + g[i] * (R[i] * 1.5 * u ** 2)[:, None], R[i] * .42 * (1 - u) + .04, k, 6, 1.2, tex=T['chitin'], opt=o)
def stinger():
    r = np.random.default_rng(2481); L = []; t = np.linspace(0, 1, 40); C = np.c_[t * 0, -22 + 50 * t, 5 * np.sin(np.pi * t) - 2.5]; barb(L, C, 5.4 * np.interp(t, [0, .07, .22, .45, .62, 1], [.25, .85, 1, .72, .34, .015]), 4, o=OP(1.7))
    for k in range(5): u = np.linspace(0, 1, 9); a = k * 1.2566; rope(L, 'Gland', np.c_[np.cos(a) * 3.0 * np.sin(np.pi * u), -30 + 13 * u, np.sin(a) * 3.0 * np.sin(np.pi * u) - 2], 2.3 * np.sin(np.pi * (.1 + .85 * u)), k, 9, 1.2, tex=T['venom'], opt=OP(4.6))
    solid_tube(L, 'Venom', np.c_[C[14:, 0], C[14:, 1], C[14:, 2]], 5.8 * np.interp(t[14:], [.35, .45, .62, 1], [.7, .72, .36, .05]), f'color={f2(CY)},1 scale=1.2 rim=1 vscroll=.6'); fx('pz_stinger', L); B = np.c_[r.normal(0, 2, 160), r.uniform(-26, 18, 160), r.normal(0, 2, 160)]
    graft('pz_stinger', [sysd('PSYS_drip', 'mote', B, 26, (.45, .15), (.13, .05), (70, 40), -300, CY, 1., 1.5, (0, -1, 0), (.6, .3), (.02, .35), (1, .4)), sysd('PSYS_vap', 'smoke', B, 14, (.5, .1), (6, 2), (90, 30), 6, (.075, .16, .17), .30, 1., (0, -1, 0), (.2, .1), (.2, .6), (.5, 1.9))])
    lock()
def lock():
    """one seized: its nerves standing out on it - bright branching threads wound up its body from the feet, hard knots where they cross; and what holds its feet, a crust of set venom"""
    r = np.random.default_rng(2482); hot, glow = [f'shape Nerve tex={WHITE} color={f2(CYP)},1 scale=.55 blend=add pulse=.13,.45,1.2'], [f'shape Nerve_glow tex={WISP} color={f2(CY)},1 scale=.9 blend=add falloff=1 vscroll=.35']
    def skin(a, z, sd):   # (round each leg to the hip, then round the trunk)
        h = np.clip((z - 46) / 16, 0, 1); rl = np.interp(z, [0, 8, 26, 50], [7.5, 5.2, 6.4, 8.2]); rt = np.interp(z, [50, 66, 92, 112, 120], [12.5, 11.5, 16.5, 15.5, 9]); q = rl * (1 - h) + rt * h; return np.c_[sd * 8.8 * (1 - h) + np.cos(a) * q, np.sin(a) * q * (.95 - .25 * h) - 1, z]
    for k in range(16):
        sd = 1 if k % 2 else -1; z = np.linspace(0, r.uniform(78, 118), 30); a = k * .785 + r.uniform(-.3, .3) + np.cumsum(r.normal(0, .17, 30)); M.zap(hot, glow, skin(a, z, sd), .23, r, .9)
        for _ in range(3): i = r.integers(4, 23); zz = z[i] + np.linspace(0, 1, 9) * r.uniform(6, 20); M.zap(hot, glow, skin(a[i] + np.cumsum(r.normal(r.choice([-1, 1]) * .2, .1, 9)), zz, sd), .17, r, .8)
    L = [f'shape Crust tex={T['venom']} color=1,1,1,1 scale=3.4 blend=opaque']
    for k in range(26): a = r.uniform(0, 6.283); q = r.uniform(6, 26); M.crystal(L, np.array([np.cos(a) * q, np.sin(a) * q, -3.]), np.array([np.cos(a) * .45, np.sin(a) * .45, 1.]), r.uniform(7, 25) * (1.15 - q / 40), r.uniform(1.6, 3.6), r)
    fx('pz_lock', L + hot + glow)
def lockdown():
    """a ring of eighteen stinger-tails, taller than a man's chest, breaking out of the ground at five metres and curling in over everything there; the seizure running out along the ground between"""
    r = np.random.default_rng(2491); L = []; nd = []; N = 18
    for k in range(N):
        t = np.linspace(0, 1, 46); h = r.uniform(108, 146); C = np.c_[r.normal(0, 4) * t + np.sin(t * 3 + k) * 5 * t, -(h * .82) * t ** 2.0 + 13 * np.sin(np.pi * t), h * np.sin(t * 1.95) / np.sin(1.95 * .8)]; C[:, 2] = np.where(t > .8, C[:, 2] - 16 * ((t - .8) / .2) ** 1.6, C[:, 2]) - 14; barb(L, C, r.uniform(10.5, 13.) * np.interp(t, [0, .3, .60, .72, .80, 1], [1, .74, .44, .66, .42, .012]), k + 11, f'Tail{k % 3}_{k}', OP(.95) + f' parent=T{k}', 8); a = k * 2 * np.pi / N; nd.append((f'T{k}', 335 * np.sin(a), 335 * np.cos(a), 0))
        solid_tube(L, f'Ven{k}', C[32:], 10 * np.interp(t[32:], [.7, .74, .82, 1], [.60, .72, .48, .05]), f'color={f2(CY)},1 scale=1.1 rim=1 vscroll=.6 parent=T{k}')
    fx('pz_tails', L, nd); hot, glow = [f'shape Web tex={WHITE} color={f2(CYP)},1 scale=.55 blend=add pulse=.17,.35,1.2'], [f'shape Web_glow tex={WISP} color={f2(CY)},1 scale=.8 blend=add falloff=1 vscroll=.35']
    def go(p, a, ln, w, deep):
        n = max(6, int(ln / 16)); q = [np.array(p, float)]
        for _ in range(n): a += r.normal(0, .30); q.append(q[-1] + np.array([np.cos(a), np.sin(a)]) * ln / n)
        q = np.array(q); q = q[np.hypot(*q.T) < 345]
        if len(q) < 4: return
        M.zap(hot, glow, np.c_[q, 2.2 + r.uniform(0, 1.6, len(q))], w, r, .9)
        if deep: [go(q[j], a + r.choice([-1, 1]) * r.uniform(.4, 1.), ln * r.uniform(.4, .6), w * .7, deep - 1) for j in range(2, len(q) - 1, 4)]
    [go((0, 0), k * .4833 + r.normal(0, .1), 345, .95, 2) for k in range(13)]; fx('pz_web', hot + glow); psys('pz_lock_burst', rolls('PSYS_roll', 'smoke', 12, 40, (26, 8), (640, 170), (.075, .16, .17), .44, 70))
# ------------------------------------------------------------------ Frenzy
MG = (1., .16, .58); MGP = (1., .62, .86)
def pod(L, s, seed, name='Pod', o=None, spikes=46, c=(0, 0, 0)):
    """a fat ribbed fungus pod, bristling"""
    r = np.random.default_rng(seed); t = np.linspace(.02, np.pi - .02, 34)[:, None]; b = np.linspace(0, 2 * np.pi, 57)[None]; w = (1 + .10 * np.abs(np.sin(b * 4 + .4 * np.sin(t * 3))) - .06) * (1 + .05 * np.sin(t * 7 + b * 2)); P = np.dstack([np.sin(t) * np.cos(b) * w, np.cos(t) * np.ones_like(b) * 1.12, np.sin(t) * np.sin(b) * w]) * s + c; solid(L, name, P, (b / 6.283 * 2, t / np.pi * 1.2), 1.1, flip=True, tex=T['spore'], opt=o)
    for k in range(spikes): z = 1 - 2 * (k + .5) / spikes; a = k * 2.399; d = np.array([np.sqrt(1 - z * z) * np.cos(a), z, np.sqrt(1 - z * z) * np.sin(a)]); u = np.linspace(0, 1, 8); q = np.cross(d, [.3, .1, .9]); rope(L, name, np.array(c) + d * (s * (.93 + .42 * u))[:, None] + q * (s * .12 * u ** 2)[:, None], s * .055 * (1 - u) + .05 + (.05 * s * np.exp(-((u - 1) / .12) ** 2)), k, 7, 1.1, tex=T['spore'], opt=o)
    return P
def madspore():
    r = np.random.default_rng(2501); L = []; P = pod(L, 9.5, 5, o=OP(3.0)); solid(L, 'Seams', P * 1.012, (np.linspace(0, 4, 57)[None], np.linspace(0, 1, 34)[:, None]), blend='add', alpha=(np.clip(1 - np.abs(np.sin(np.linspace(0, 2 * np.pi, 57) * 4)) * 2.4, 0, 1)[None] * np.ones((34, 1))), opt=f'color={f2(MG)},1 scale=1.8 vscroll=.8 pulse=.42,.5,1.3', tex=WISP); fx('pz_pod', L); B = r.normal(0, 1, (200, 3)); B = B / np.linalg.norm(B, axis=1, keepdims=True) * 9
    graft('pz_pod', [sysd('PSYS_dust', 'smoke', B, 26, (.6, .2), (8, 3), (110, 40), 8, (.26, .045, .155), .34, 1., (0, -1, 0), (.25, .1), (.15, .6), (.5, 2.1)), sysd('PSYS_sp', 'mote', B, 40, (.7, .3), (.10, .04), (90, 40), -20, MG, 1., 1.6, (0, -1, 0), (.6, .3), (.03, .5), (1, .4))])
    L = []   # (its husk torn open in petals, thrown wide)
    for k in range(15):
        a = k * 2.399; e = np.arcsin(1 - 2 * (k + .5) / 15); d = np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)]); s1 = np.cross(d, [.2, .3, .9]); s1 /= np.linalg.norm(s1); s2 = np.cross(d, s1); t = np.linspace(0, 1, 12)[:, None]; b = np.linspace(-1, 1, 9)[None]; w = 6.5 * np.sin(np.pi * (t * .85 + .1)); q = (13 + 17 * t); cu = 7 * b ** 2 * np.sin(np.pi * t); P = d * (q - cu)[..., None] + s1 * (b * w)[..., None] + s2 * (9 * t ** 2 * np.ones_like(b))[..., None]
        solid(L, 'Husk', P, (b * .3 + k * .2, t * .8), 1.1, closed=False, tex=T['spore'], opt=OP(3.0)); solid(L, 'Husk', P - d * .7, (b * .3 + k * .2, t * .8), .7, closed=False, flip=True, tex=T['spore'], opt=OP(3.0))
    fx('pz_husk', L); B = r.normal(0, 7, (240, 3)); psys('pz_spores', [sysd('PSYS_puff', 'smoke', B, 420, (1.3, .4), (22, 7), (230, 100), 6, (.30, .050, .175), .50, 1., fade=(.05, .75), scale=(.45, 2.1), once=.08), sysd('PSYS_sp', 'mote', B, 1500, (1.5, .5), (.11, .04), (230, 120), -26, MG, 1., 1.7, fade=(.03, .5), scale=(1, .4), once=.08), sysd('PSYS_pale', 'mote', B, 400, (1.8, .5), (.08, .03), (120, 60), 10, MGP, 1., 1.6, fade=(.05, .5), scale=(1, .4), once=.1)])
    B = np.c_[r.normal(0, 7, 200), r.normal(0, 7, 200), r.uniform(-4, 14, 200)]; psys('pz_mad', [sysd('PSYS_fume', 'smoke', B, 26, (.8, .2), (8, 3), (46, 18), 40, (.30, .045, .175), .42, 1., (0, 0, 1), (.4, .2), (.15, .65), (.5, 1.9)), sysd('PSYS_sp', 'mote', B, 44, (.8, .3), (.095, .035), (70, 40), 46, MG, 1., 1.8, (0, 0, 1), (.7, .3), (.05, .5), (1, .4))])
def riot():
    """six metres of ground broken open by it: caps and stalks shouldering up, ringed out from your feet; and, when their madness is spent, the growth that bursts out of each of them"""
    r = np.random.default_rng(2511); L = []; nd = []; N = 30
    for k in range(N):
        a = k * 2.399; d = 60 + 340 * ((k + .5) / N) ** .62; nd.append((f'C{k}', d * np.cos(a), d * np.sin(a), 0)); o = OP(1.15) + f' parent=C{k}'
        for q in range(int(r.integers(2, 5))):
            s = r.uniform(7, 19); h = r.uniform(14, 46) * (.6 + s / 26); p = r.normal(0, 11, 2) * (q > 0); ln = r.normal(0, .22, 2); t = np.linspace(0, 1, 14); C = np.c_[p[0] + ln[0] * h * t ** 1.6, p[1] + ln[1] * h * t ** 1.6, h * t - 3]; rope(L, f'Cap{k}', C, s * .20 * (1.25 - .5 * t + .5 * np.exp(-((t - 0) / .12) ** 2)), q + k, 10, .95, tex=T['spore'], opt=o)
            v = np.linspace(0, 1, 26)[:, None]; b = np.linspace(0, 2 * np.pi, 37)[None]; x = np.where(v < .62, np.sin(v / .62 * np.pi / 2) ** .85, np.interp(v, [.62, .70, 1], [1, .93, .16])); z = np.where(v < .62, .62 * np.cos(v / .62 * np.pi / 2), np.interp(v, [.62, .70, 1], [0, -.10, .10])); w = 1 + .07 * np.sin(b * 5 + k) * x + .03 * np.sin(b * 17) * (v > .62); solid(L, f'Cap{k}', np.dstack([x * np.cos(b) * w, x * np.sin(b) * w, z * np.ones_like(b)]) * s + C[-1], (b / 6.283 * 2, v * 1.1), 1.15, tex=T['spore'], opt=o)
        solid_tube(L, f'Lit{k}', np.c_[np.zeros(9), np.zeros(9), np.linspace(0, 40, 9)], np.linspace(15, 5, 9), f'color={f2(MG)},1 scale=.30 falloff=1 vscroll=1.1 parent=C{k} pulse={.9 + .05 * (k % 7):.2f},.35,1.1', al=.6)
    fx('pz_riot', L, nd); q = 410 * np.sqrt(r.random(500)); a = r.uniform(0, 6.283, 500); B = np.c_[q * np.cos(a), q * np.sin(a), r.uniform(6, 40, 500)]
    psys('pz_riot_air', [sysd('PSYS_low', 'smoke', B, 46, (1.8, .5), (34, 11), (34, 16), 8, (.24, .040, .140), .26, 1., None, None, (.25, .6), (.6, 1.7)), sysd('PSYS_sp', 'mote', B, 170, (1.8, .6), (.10, .035), (46, 26), 22, MG, 1., 1.6, (0, 0, 1), (.8, .3), (.08, .5), (1, .4))]); psys('pz_riot_burst', rolls('PSYS_roll', 'smoke', 14, 44, (30, 9), (760, 190), (.28, .046, .165), .48, 80))
    throw('pz_riot_pop', T['spore'], 2512, 34, 120, 66, 5.0, 1.15)
NAMES = ('tiles', 'crescent', 'veins', 'flies', 'rotcloud', 'oilsplash', 'ringfire', 'lash', 'feast', 'stinger', 'lockdown', 'madspore', 'riot')
if __name__ == '__main__':
    if sys.argv[1] == 'reel': import coatreel; [getattr(coatreel, a)() for a in sys.argv[2:]]
    else:
        for a in sys.argv[2:] or NAMES: globals()[a](); print('--', a, flush=True)
