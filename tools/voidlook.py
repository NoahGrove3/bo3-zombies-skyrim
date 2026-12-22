"""(Noah, Dec 21, ~22:05) the Battle-mage's last three looks, his picks.

  serpent   Arcane Missiles **Arcane serpents**: thin ribbons of energy weaving through the air to each zombie
              fx/arcane_serpent.nif   a keen head and 14 lengths of ribbon, each on its own node (S0..S13): src/Gun.cpp TickSlashes lays every node on the
                                      path the head has flown, so the body follows its weave like a snake's
              fx/serpent_bite.nif     where it strikes: a coil of the same ribbon tightening round the struck one;  serpent_motes.nif its few sparks
  rift      Void Rift **Torn reality**, **Black and violet**
              fx/rift_tear.nif        a jagged crack in the air: solid black inside with stars deep in it, its lips burning violet, hairline cracks run out into
                                      the air round it, streams of violet drawn in, broken stone (Deb0..9) tumbling in (src/Gun.cpp RiftLook opens it,
                                      turns it to you, flies the stones and snaps it shut)
              fx/rift_shard.nif       its bolt: a sliver of that black with burning edges;  rift_snap.nif, rift_snap_motes.nif  its snapping shut
  burst     the Spectral Javelin's burst "more spectral/ghostly and not as many particles":
              fx/javelin_wraith.nif   ghostly wisps curling up and out;  javelin_veil.nif  a low veil of ghost-mist rolling out;  javelin_burst.nif  a few motes

  round 2 (Dec 21, 22:51, "hyper realistic and feel like it packs more of a punch"): real lightning (void_arc) and real smoke (void_wisp, noise carried
  through a turning flow) on all of them, and what each does to the world round it:
              serpent_cast  the flash at the hand;  serpent_hit  the lightning thrown off a bite
              rift_open     the crack of light as it tears;  rift_ground  the earth split and lit under it;  rift_snap  a real blast
              jav_hit       the strike's flash;  jav_dust, rift_dust  a wall of dust blown outward;  jav_ground  the earth cracked round it
              stone_burst   broken stone on nodes Deb0..13, thrown by src/Gun.cpp ThrowStones (Skyrim's own rock on it)

    python3 tools/voidlook.py [serpent rift burst punch tiles]
"""
import pathlib, sys
import numpy as np, cv2

import necrolook as K
from necrolook import S, T, MESH, dds, f2, sysd
WORK = K.ROOT / 'build/voidlook'; WORK.mkdir(parents=True, exist_ok=True)
FXT = K.ROOT / 'assets/fx/Textures/CurseOfAlduin/fx'
FIL, STARS, WHITE, ARCT, WISP = (f'textures\\CurseOfAlduin\\fx\\{n}.dds' for n in ('void_filament', 'void_stars', 'void_white', 'void_arc', 'void_wisp'))
ROCK = 'textures\\landscape\\mountains\\mountainslab01.dds'   # (the game's own)
ARC, ARCP = (0.26, 0.40, 1.0), (0.62, 0.72, 1.0)
VIO, VDEEP, VPALE = (0.62, 0.20, 1.0), (0.34, 0.07, 0.85), (0.86, 0.66, 1.0)
GH, GHP = (0.30, 0.66, 0.92), (0.66, 0.88, 1.0)
rng = np.random.default_rng(2205)
SEG, GAP = 14, 15.0


def tiles():
    K.WORK = WORK; n = 1024; r = np.random.default_rng(4)
    def noise(p, sx=1, sy=1):
        f = np.fft.fft2(r.random((n, n))); fy, fx = np.fft.fftfreq(n)[:, None] * n, np.fft.fftfreq(n)[None] * n; q = np.hypot(fx * sx, fy * sy)
        o = np.real(np.fft.ifft2(f * (q > 0) / np.maximum(q, 1) ** p)); return ((o - o.mean()) / o.std()).astype(np.float32)
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32); wx, wy = noise(2.1) * 34, noise(2.1) * 34
    def warp(a): return cv2.remap(np.tile(a, (3, 3)), xx + wx + n, yy + wy + n, cv2.INTER_LINEAR)
    # fine filaments along V: ridges of a stretched noise, folded over themselves
    o = np.zeros((n, n), np.float32)
    for k, (p, w) in enumerate(((1.35, .16), (1.15, .10), (1.0, .07))): o = np.maximum(o, np.exp(-(warp(noise(p, 1, 4.5)) / w) ** 2) * (1.0, .7, .5)[k])
    m = np.clip(warp(noise(1.7, 1, 2.0)) * .45 + .5, 0, 1); I = np.clip(o * (.25 + .75 * m ** 1.1) + .20 * m, 0, 1); dds(I, FXT / 'void_filament.dds')
    # what is behind the tear: black, a breath of deep violet, and fine stars at every depth
    neb = np.clip(noise(1.9) * .5, 0, 2)[..., None] ** 1.6 * .11 * np.array([.55, .16, 1.0]); st = np.zeros((n, n, 3), np.float32)
    for _ in range(1500):
        x, y, a = r.integers(n), r.integers(n), r.random() ** 3; c = np.array([.86, .76, 1.0]) if r.random() < .75 else np.array([.70, .86, 1.0]); q = 1 if a < .5 else 2
        for dy in range(-q, q + 1):
            for dx in range(-q, q + 1): st[(y + dy) % n, (x + dx) % n] += c * (.18 + a) * np.exp(-(dx * dx + dy * dy) / (.4 * q))
    dds(np.clip(neb + st, 0, 1), FXT / 'void_stars.dds'); dds(np.ones((32, 32), np.float32), FXT / 'void_white.dds', mips=1)
    # lightning along V, eight bolts side by side (each an eighth of U): broken again and again at ever smaller steps, forking, a hair of hot core in a thin glow
    A = np.zeros((n * 2, n * 2), np.float32); r = np.random.default_rng(31)
    def bolt(y0, y1, x0, x1, amp, w, a, deep):
        q = np.array([x0, x1])
        for _ in range(7): m = (q[1:] + q[:-1]) / 2 + r.normal(0, amp, len(q) - 1); amp *= .68; o = np.empty(len(q) * 2 - 1); o[::2], o[1::2] = q, m; q = o
        y = np.linspace(y0, y1, len(q))
        for i in range(len(q) - 1): cv2.line(A, (int(q[i] * 8), int(y[i] * 8)), (int(q[i + 1] * 8), int(y[i + 1] * 8)), a * r.uniform(.6, 1), w + int(deep and np.sin(i * .13 + x0) > .2), cv2.LINE_AA, 3)
        if deep:
            for _ in range(5): i = r.integers(8, len(q) - 30); ln = r.uniform(120, 330); bolt(y[i], y[i] + ln, q[i], q[i] + r.choice([-1, 1]) * r.uniform(30, 85), 16, 1, a * .55, 0)
    for k in range(8): x = (k + .5) * 256; bolt(0, 2048, x, x, 60, 2, 1.0, 1)
    A = cv2.resize(A, (n, n), interpolation=cv2.INTER_AREA); A = np.clip(A * 1.25 + cv2.GaussianBlur(A, (0, 0), 3) * .55 + cv2.GaussianBlur(A, (0, 0), 9) * .35, 0, 1); dds(A, FXT / 'void_arc.dds')
    # smoke: noise carried a long way through a turning flow, as ink is through water - folded into thin sheets and curls
    gx = lambda a: (np.roll(a, -1, 1) - np.roll(a, 1, 1)) / 2; gy = lambda a: (np.roll(a, -1, 0) - np.roll(a, 1, 0)) / 2; psi = cv2.GaussianBlur(np.tile(noise(2.4) + noise(1.9) * .45, (3, 3)).astype(np.float32), (0, 0), 9)[n:2 * n, n:2 * n]; vx, vy = gy(psi), -gx(psi); k = 2.4 / np.hypot(vx, vy).std(); vx, vy = (vx * k).astype(np.float32), (vy * k).astype(np.float32)
    ys, xs = np.mgrid[0:n, 0:n].astype(np.float32); d = np.clip(.5 + .5 * noise(1.5), 0, 2).astype(np.float32); f = d.copy()
    for i in range(60): f = cv2.remap(f, xs - vx, ys - vy, cv2.INTER_CUBIC, borderMode=cv2.BORDER_WRAP)
    f = np.clip(f, 0, 2.2) / 2.2; f = f - cv2.GaussianBlur(np.tile(f, (3, 3)), (0, 0), 46)[n:2 * n, n:2 * n] * .55; f = np.clip((f - f.min()) / (np.percentile(f, 99.6) - f.min()), 0, 1) ** 1.9; dds(f, FXT / 'void_wisp.dds')


def ribbon(L, C, side, width, al, uv, rows=4, pw=1.3):
    """C: n points; side: n unit vectors; width, al: n; uv(i, t) - soft to nothing at both long sides"""
    b = sum(1 for l in L[max(i for i, l in enumerate(L) if l.startswith('shape')):] if l.startswith('v ')); n = len(C)
    for i in range(n):
        for j in range(rows + 1):
            x = 2 * j / rows - 1; q = C[i] + side[i] * x * width[i]; u, v = uv(i, j / rows); L.append('v %.3f %.3f %.3f %.4f %.4f 1 1 1 %.3f' % (*q, u, v, al[i] * (1 - x * x) ** pw))
    for i in range(n - 1):
        for j in range(rows): a = b + i * (rows + 1) + j; c = a + rows + 1; L += [f't {a} {c} {c + 1}', f't {a} {c + 1} {a + 1}']


def tube(L, C, R, al, uv, sides=10, lump=0., seed=0, frame=None):
    """(Noah, Dec 21, 23:04: "the visual effects need to be 3D no paper thin visuals") a round body along the line C, R thick, lumpy if asked: with `falloff`
    it is dense where you look through its middle and thins to nothing at its sides, from wherever you stand"""
    b = sum(1 for l in L[max(i for i, l in enumerate(L) if l.startswith('shape')):] if l.startswith('v ')); n = len(C); g = np.gradient(C, axis=0); g /= np.linalg.norm(g, axis=1, keepdims=True) + 1e-9
    u = np.array(frame if frame is not None else np.cross(g[0], [.31, .17, .93])); u = u - g[0] * (u @ g[0]); u /= np.linalg.norm(u); r = np.random.default_rng(seed); ph = r.uniform(0, 6.28, 4)
    for i in range(n):
        u = u - g[i] * (u @ g[i]); u /= np.linalg.norm(u) + 1e-9; w = np.cross(g[i], u); t = i / (n - 1)
        for k in range(sides + 1):
            a = 2 * np.pi * k / sides; m = 1 + lump * (np.sin(a * 2 + t * 11 + ph[0]) * .5 + np.sin(a * 3 - t * 17 + ph[1]) * .35 + np.sin(t * 23 + ph[2]) * .4); d = u * np.cos(a) + w * np.sin(a); q = C[i] + d * R[i] * m; U, V = uv(i, k / sides); L += ['v %.3f %.3f %.3f %.4f %.4f 1 1 1 %.3f' % (*q, U, V, al[i]), 'n %.3f %.3f %.3f' % tuple(d)]
    for i in range(n - 1):
        for k in range(sides): a = b + i * (sides + 1) + k; c = a + sides + 1; L += [f't {a} {c} {c + 1}', f't {a} {c + 1} {a + 1}']


def fx(name, L, nodes=()): (WORK / f'{name}.job').write_text(f'out {MESH / f"fx/{name}.nif"}\n' + ''.join(f'node {n} FX {x:.2f} {y:.2f} {z:.2f}\n' for n, x, y, z in nodes) + '\n'.join(L) + '\n'); print(S.run(T / 'fxwrite', WORK / f'{name}.job').strip())
def psys(name, sy): K.WORK = WORK; K._new(MESH / f'fx/{name}.nif', sy, name)
def graft(name, sy): K.WORK = WORK; K.graft(MESH / f'fx/{name}.nif', sy, name)


def serpent():
    L = []; ex, ez = np.array([1., 0, 0]), np.array([0, 0, 1.])
    prof = lambda s: np.interp(s, [0, .05, .16, .5, 1], [.55, 1.0, .82, .72, .04])                       # (its body: the neck, then a long taper)
    for i in range(SEG):
        y = np.linspace(-GAP, GAP, 9); s = np.clip((i * GAP - y) / (SEG * GAP), 0, 1); w = prof(s); a = (1 - np.abs(y) / GAP) * (1 if i < SEG - 1 else .7); C = np.c_[y * 0, y, y * 0]
        L.append(f'shape body{i} tex={FIL} color={f2(ARC)},1 scale=1.35 blend=add parent=S{i} vscroll=1.1 falloff=1'); tube(L, C, 6.6 * w, a, lambda i_, t: (.10 + .5 * t, -(i * GAP - y[i_]) / 130), 12, frame=ex)
        L.append(f'shape glow{i} tex={WISP} color={f2(ARC)},1 scale=0.8 blend=add parent=S{i} vscroll=-0.9 falloff=1'); tube(L, C, 4.2 * w, a, lambda i_, t: (.55 + t, -(i * GAP - y[i_]) / 170), 10, frame=ex)
        L.append(f'shape core{i} tex={WHITE} color={f2((.45,.60,1.0))},1 scale=0.62 blend=add parent=S{i} falloff=1'); tube(L, C, 1.5 * w, a, lambda i_, t: (.5, .5), 8, frame=ex)
        if i % 2 == 0 and i < 12:   # (lightning crawling round it, each length on a beat of its own)
            L.append(f'shape arc{i} tex={ARCT} color={f2((.42,.58,1.0))},1 scale=2.6 blend=add parent=S{i} vscroll=0.31 pulse={.09 + .017 * (i % 5):.3f},0.0,1.5'); y2 = np.linspace(-GAP * 1.6, GAP * 1.6, 11); C2 = np.c_[y2 * 0, y2, y2 * 0]; a2 = 1 - np.abs(y2 / (GAP * 1.6)) ** 2
            for q, sd in enumerate((ex, ez)): ribbon(L, C2, np.tile(sd, (11, 1)), np.full(11, 13.5 * prof(i / SEG) + 3), a2, lambda i_, t, q=q: ((i + q * 3) % 8 / 8 + t / 8, y2[i_] / 120), pw=.5)
    # its head: a keen faceted wedge, bright only where it turns from you, two thin horns swept back along the neck
    L.append(f'shape head tex={FIL} color={f2((.34,.50,1.0))},1 scale=1.7 blend=add parent=S0 rim=1'); ring = [(4.0, -4.0), (6.4, 3.0), (3.8, 14.0), (0.0, 28.0)]; b = 0
    for (r0, y0), (r1, y1) in zip(ring, ring[1:]):
        for k in range(6):
            p = [np.array([np.cos(a) * r * 1.15, y, np.sin(a) * r * .62]) for r, y, a in ((r0, y0, k * np.pi / 3), (r0, y0, (k + 1) * np.pi / 3), (r1, y1, (k + 1) * np.pi / 3), (r1, y1, k * np.pi / 3))]; n = np.cross(p[1] - p[0], p[2] - p[0] + 1e-6); n /= np.linalg.norm(n) + 1e-9; n *= np.sign(n @ (p[0] + p[2]) * 1 + 1e-9)
            for q in p: L += ['v %.3f %.3f %.3f .5 .5 1 1 1 1' % tuple(q), 'n %.3f %.3f %.3f' % tuple(n)]
            L += [f't {b} {b + 1} {b + 2}', f't {b} {b + 2} {b + 3}']; b += 4
    L.append(f'shape horns tex={WHITE} color={f2(ARC)},1 scale=2.0 blend=add parent=S0')
    for sx in (-1, 1):
        t = np.linspace(0, 1, 14); C = np.c_[sx * (4.6 + 8 * np.sin(t * 2.2)), 3 - 36 * t, 2 + 9 * t ** 1.4]; tg = np.gradient(C, axis=0); tg /= np.linalg.norm(tg, axis=1, keepdims=True)
        for sd in (np.cross(tg, ez), np.cross(tg, ex)): ribbon(L, C, sd / np.linalg.norm(sd, axis=1, keepdims=True), 1.0 * (1 - t) ** .7 + .05, (1 - t) ** .8, lambda i_, q: (.5, .5), rows=2)
    fx('arcane_serpent', L, [(f'S{i}', 0, -i * GAP, 0) for i in range(SEG)])
    P = np.c_[rng.normal(0, 1.6, 200), rng.uniform(-8, 6, 200), rng.normal(0, 1.2, 200)]
    graft('arcane_serpent', [sysd('PSYS_shed', 'mote', P, 16, (.5, .15), (.085, .03), (150, 50), -6, ARC, 1.0, 1.7, (0, -1, 0), (.16, .1), (.05, .5), (1, .3))])
    # the bite: the ribbon wound two and a half turns up the struck one, tightening (the game grows it from 1.35 down to 0.8)
    L = []; t = np.linspace(0, 1, 110)
    for k, (tn, r0, w, ph) in enumerate(((2.4, 34, 5.6, 0), (2.0, 30, 3.6, 2.4))):
        a = ph + t * tn * 2 * np.pi; r = r0 * (1.05 - .25 * t); C = np.c_[r * np.cos(a), r * np.sin(a), -46 + 92 * t]; rad = np.c_[np.cos(a), np.sin(a), a * 0]; al = np.clip(t * 9, 0, 1) * np.clip((1 - t) * 6, 0, 1); up = np.tile(ez, (110, 1))
        for nm_, tx, cl, sc, R_, vs in (('coil', FIL, ARC, 1.6, .70, .5), ('coilglow', WISP, ARC, .8, .45, -.6), ('coilcore', WHITE, ARCP, .5, .11, 0)):
            L.append(f'shape {nm_}{k} tex={tx} color={f2(cl)},1 scale={sc} blend=add falloff=1' + (f' vscroll={vs}' if vs else '')); tube(L, C, R_ * w * (.4 + .6 * al), al, lambda i_, q: (.3 * k + .5 * q, t[i_] * 4.4), 10)
    fx('serpent_bite', L)
    psys('serpent_motes', [sysd('PSYS_bite', 'mote', rng.normal(0, 7, (80, 3)), 260, (.55, .2), (.09, .03), (75, 40), -40, ARC, 1.0, 1.8, fade=(.03, .5), scale=(1, .3), once=.05)])


def stone(L, name, node, r, size, light):
    """one broken stone: many small faces, Skyrim's own rock laid over it, lit from above and faintly by the magic"""
    from scipy.spatial import ConvexHull
    q = r.normal(0, 1, (26, 3)); q /= np.linalg.norm(q, axis=1, keepdims=True); q *= size * r.uniform(.72, 1.0, (26, 1)) * r.uniform([.7, .55, .5], [1.2, .9, .8]); L.append(f'shape {name} tex={ROCK} color=1,1,1,1 scale=1.0 blend=opaque parent={node}'); b = 0; u0 = r.random(2)
    for f in ConvexHull(q).simplices:
        m = np.cross(q[f[1]] - q[f[0]], q[f[2]] - q[f[0]]); m /= np.linalg.norm(m); m *= np.sign(m @ q[f].mean(0)); c = np.array([.40, .43, .52]) * (.62 + .55 * m[2] + .2 * m[1]) + np.array(light) * .22 * max(0, m[0]) ** 2; ax = np.argsort(np.abs(m))[:2]
        for v in f: L.append('v %.3f %.3f %.3f %.4f %.4f %.3f %.3f %.3f 1' % (*q[v], *(u0 + q[v][ax] / 60), *np.clip(c, .05, 1)))
        L.append(f't {b} {b + 1} {b + 2}'); b += 3


def star(L, name, col, n, r0, r1, w, r, scale, flat=None, tex=None):
    """n bolts of lightning thrown out from the middle"""
    L.append(f'shape {name} tex={tex or ARCT} color={f2(col)},1 scale={scale} blend=add')
    for k in range(n):
        v = r.normal(0, 1, 3) * (flat if flat is not None else [1, 1, 1]); v /= np.linalg.norm(v); ln = r.uniform(r0, r1); t = np.linspace(0, 1, 14); C = v * ln * t[:, None] + np.sin(np.pi * t)[:, None] * r.normal(0, ln * .07, 3)
        for q in range(2): sd = np.cross(v, r.normal(0, 1, 3)); sd /= np.linalg.norm(sd); ribbon(L, C, np.tile(sd, (14, 1)), w * (1 - .55 * t), np.clip(t * 12, 0, 1) * (1 - t) ** .6, lambda i_, p: (((k + 3 * q) % 8 + p) / 8, k * .37 + t[i_] * ln / 170), pw=.5)


def ring(L, name, col, R, w, scale, up=False, z=0., tex=None, turns=9, h=0., n=96):
    """a shock ring: hard at its front, trailing off behind it; up: standing (facing along y)"""
    L.append(f'shape {name} tex={tex or FIL} color={f2(col)},1 scale={scale} blend=add'); m = 10
    for i in range(n + 1):
        a = 2 * np.pi * i / n; d = np.array([np.cos(a), 0, np.sin(a)]) if up else np.array([np.cos(a), np.sin(a), 0]); wob = 1 + .03 * np.sin(5 * a) + .02 * np.sin(11 * a + 2)
        for j in range(m + 1): q = j / m; p = d * (R * wob - w * (1 - q)) + np.array([0, 0, z + h * np.sin(np.pi * q)]); L.append('v %.3f %.3f %.3f %.4f %.4f 1 1 1 %.3f' % (*p, turns * i / n, turns * w / (6.28 * R) * q, (np.sin(np.pi * q ** 1.7) ** 1.3) * (.72 + .28 * np.sin(3 * a + 1) * np.sin(7 * a))))
    for i in range(n):
        for j in range(m): a = i * (m + 1) + j; b = a + m + 1; L += [f't {a} {b} {b + 1}', f't {a} {b + 1} {a + 1}']


def core(L, name, col, r_, scale):
    """the flash's hard middle: a small star of thin blades, never a ball"""
    L.append(f'shape {name} tex={WHITE} color={f2(col)},1 scale={scale} blend=add'); r = np.random.default_rng(int(r_ * 7))
    for k in range(14): v = r.normal(0, 1, 3); v /= np.linalg.norm(v); sd = np.cross(v, r.normal(0, 1, 3)); sd /= np.linalg.norm(sd); t = np.linspace(0, 1, 8); ribbon(L, v * r_ * r.uniform(.5, 1) * t[:, None], np.tile(sd, (8, 1)), r_ * .055 * (1 - t) + .05, (1 - t) ** 1.4, lambda i_, q: (.5, .5), rows=2)


def ground(name, col, pale, R, seed):
    """the earth split: jagged cracks out from the middle, forking - dark in themselves, light welling in them"""
    r = np.random.default_rng(seed); dark, lit, hot = ['shape Crack_dark tex=%s color=.012,.010,.016,1 scale=1.0 blend=opaque' % WHITE], [f'shape Crack_light tex={WISP} color={f2(col)},1 scale=2.4 blend=add uscroll=9'], [f'shape Crack_hot tex={WHITE} color={f2(pale)},1 scale=0.7 blend=add pulse=0.9,0.65,1.1']
    def go(p, a, ln, w, deep):
        k = 9; q = [np.array(p, float)]
        for _ in range(k): a += r.normal(0, .42); q.append(q[-1] + np.array([np.cos(a), np.sin(a)]) * ln / k * r.uniform(.6, 1.4))
        q = np.array(q); g = np.gradient(q, axis=0); g /= np.linalg.norm(g, axis=1, keepdims=True); sd = np.c_[-g[:, 1], g[:, 0], g[:, 0] * 0]; t = np.linspace(0, 1, k + 1); wd = w * (1 - t) ** .7 * r.uniform(.7, 1.3, k + 1) + .1; s_ = np.cumsum(np.r_[0, np.linalg.norm(np.diff(q, axis=0), axis=1)])
        ribbon(dark, np.c_[q, q[:, :1] * 0 + 1.6], sd, wd, t * 0 + 1, lambda i_, u: (.5, .5), rows=2); ribbon(lit, np.c_[q, q[:, :1] * 0 + 2.2], sd, wd * 4.5 + 5, (1 - t) ** .8, lambda i_, u: (s_[i_] / 90, .3 * u), rows=4); ribbon(hot, np.c_[q, q[:, :1] * 0 + 2.4], sd, wd * .85 + .7, (1 - t) ** .5, lambda i_, u: (.5, .5), rows=2)
        if deep: [go(q[j], a + r.choice([-1, 1]) * r.uniform(.5, 1.1), ln * .5, w * .6, deep - 1) for j in (3, 5, 7) if r.random() < .75]
    for k in range(9): go((0, 0), k * 2 * np.pi / 9 + r.normal(0, .2), R * r.uniform(.65, 1.05), 5.0, 2)
    fx(name, dark + lit + hot)


def punch():
    r = np.random.default_rng(90)
    L = []; star(L, 'Flash_arcs', ARCP, 16, 22, 54, 9, r, 3.0, [.8, 1.4, .8]); core(L, 'Flash_core', ARCP, 26, 1.8); fx('serpent_cast', L)
    L = []; star(L, 'Hit_arcs', ARCP, 24, 45, 105, 15, r, 3.4); core(L, 'Hit_core', ARCP, 46, 2.2); fx('serpent_hit', L)
    psys('serpent_sparks', [sysd('PSYS_hot', 'streak', r.normal(0, 5, (80, 3)), 900, (.55, .25), (.55, .2), (330, 150), -620, ARCP, 1.0, 2.2, fade=(.02, .45), scale=(1, .3), once=.06),
                            sysd('PSYS_smoke', 'smoke', r.normal(0, 8, (80, 3)), 90, (.8, .2), (15, 5), (46, 20), 22, (.30, .34, .46), .32, 1.0, fade=(.1, .7), scale=(.6, 2.0), once=.08)])
    L = []; star(L, 'Open_arcs', VPALE, 26, 70, 190, 20, r, 3.4, [1, .5, 1.1]); core(L, 'Open_core', VPALE, 70, 2.2); fx('rift_open', L)
    ground('rift_ground', VIO, VPALE, 190, 6); ground('jav_ground', GH, GHP, 150, 15)
    L = []; star(L, 'Blast_arcs', VPALE, 34, 110, 280, 26, r, 3.6, [1, 1, .8]); core(L, 'Blast_core', VPALE, 120, 2.6); fx('rift_blast', L)
    def dust(R, k, tint, sp, size=30):   # (a wall of dust driven outward: ten fans round the ring, each blown its own way - the game's emitter is a box, it can't blow a ring by itself)
        o = []
        for q in range(10):
            a = q * .6283 + .2; d = np.array([np.cos(a), np.sin(a), .10]); P = d * R + r.normal(0, 1, (50, 3)) * [7, 7, 2.5] + [0, 0, 9]
            o.append(sysd(f'PSYS_ring{q}', 'smoke', P, k / 10, (1.35, .4), (size, size * .3), sp, 12, tint, .60, 1.0, tuple(d), (.34, .2), fade=(.05, .8), scale=(.45, 2.3), once=.08))
        return o
    psys('rift_dust', dust(34, 1700, (.27, .235, .25), (780, 330), 34) + [sysd('PSYS_hot', 'streak', np.c_[r.normal(0, 9, (160, 2)), r.uniform(50, 160, 160)], 2600, (.8, .3), (.7, .25), (470, 220), -560, VPALE, 1.0, 2.2, fade=(.02, .45), scale=(1, .3), once=.07)])
    L = []; star(L, 'Jhit_arcs', GHP, 12, 50, 120, 13, r, 2.4, [1, 1, .7]); core(L, 'Jhit_core', GHP, 80, 2.6); fx('jav_hit', L)
    psys('jav_dust', dust(26, 1200, (.30, .28, .25), (560, 240), 26))
    L = []
    for k in range(14): stone(L, f'Chip{k}', f'Deb{k}', r, r.uniform(3.5, 11), (.2, .2, .25))
    fx('stone_burst', L, [(f'Deb{k}', 0, 0, 0) for k in range(14)])


def outline():
    """the tear: a crooked line through the air, 190 tall, its two lips jagged each their own way, both ends a point"""
    r = np.random.default_rng(77); z = np.array([-95, -84, -70, -61, -47, -33, -22, -8, 5, 17, 31, 42, 56, 68, 81, 95.]); n = len(z); mid = np.array([0, 5, 1, 9, 3, 8, -1, 4, -5, 2, -7, -2, -10, -5, -11, -8.]); env = np.sin(np.pi * np.linspace(0, 1, n)) ** .75
    w = 27 * env * r.uniform(.62, 1.12, (2, n)); w[:, 0] = w[:, -1] = 0; w[0, 2::4] *= 1.35; w[1, 3::4] *= 1.4
    # (each straight run broken once more, so no edge reads as drawn with a ruler)
    zz = np.sort(np.r_[z, (z[1:] + z[:-1]) / 2 + r.uniform(-2.5, 2.5, n - 1)]); f = lambda a: np.interp(zz, z, a) + np.where(np.isin(zz, z), 0, r.uniform(-2.6, 2.6, len(zz)))
    m = f(mid); l, q = m - np.maximum(f(w[0]), .2), m + np.maximum(f(w[1]), .2); l[0] = q[0] = mid[0]; l[-1] = q[-1] = mid[-1]; return zz, l, q


ZC = 108.0
def rift():
    zz, l, r = outline(); n = len(zz); L = []; m_ = (l + r) / 2; l, r = m_ + (l - m_) * 1.4, m_ + (r - m_) * 1.4
    # a wound with depth, not a cut-out: four crooked ridges running top to bottom (right, near, left, far), the black folded in between them - the same torn thing
    # from every side. solid black, stars far back in it, drifting
    r2 = np.random.default_rng(41); wd = (r - l) / 2; dep = [np.clip(np.interp(zz, zz[::2], (wd * r2.uniform(.55, 1.05, n))[::2]) + r2.uniform(-2, 2, n), .2, 40) for _ in range(2)]; dep[0][0] = dep[1][0] = dep[0][-1] = dep[1][-1] = .1; mid = (l + r) / 2; my = np.interp(zz, np.linspace(-95, 95, 9), r2.uniform(-6, 6, 9)); my[0] = my[-1] = 0
    def ringat(i, grow=0.):   # eight points: ridge, fold, ridge, ..
        q = [np.array([r[i], my[i]]), np.array([mid[i], my[i] + dep[0][i]]), np.array([l[i], my[i]]), np.array([mid[i], my[i] - dep[1][i]])]; c = np.array([mid[i], my[i]]); o = []
        for k in range(4): o += [q[k], c + ((q[k] + q[(k + 1) % 4]) / 2 - c) * .84]
        e = np.sin(np.pi * i / (n - 1)) ** .4; return [c + (p - c) * (1 + grow * e / max(4., np.linalg.norm(p - c))) for p in o]
    def shell(name, opts, grow, uv):
        L.append(f'shape {name} {opts}')
        for i in range(n):
            q = ringat(i, grow); c = np.array([mid[i], my[i]])
            for k in range(9): p = q[k % 8]; d = p - c; d = d / (np.linalg.norm(d) + 1e-6); L.extend(['v %.3f %.3f %.3f %.4f %.4f 1 1 1 1' % (p[0], p[1], ZC + zz[i] * (1 + grow / 190), *uv(i, k)), 'n %.3f %.3f 0' % (d[0], d[1])])
        for i in range(n - 1):
            for k in range(8): a = i * 9 + k; L.extend([f't {a} {a + 9} {a + 10}', f't {a} {a + 10} {a + 1}'])
    shell('Tear_void', f'tex={STARS} color=1,1,1,1 scale=.8 blend=opaque vscroll=38 uscroll=90', 0, lambda i, k: (k / 8 * 1.6, zz[i] / 105))
    shell('Tear_skin', f'tex={FIL} color={f2(VIO)},1 scale=.75 blend=add rim=1 vscroll=1.5', 1.5, lambda i, k: (k / 8 * 2, zz[i] / 120)); shell('Tear_haze', f'tex={WISP} color={f2(VIO)},1 scale=.07 blend=add falloff=1 vscroll=1.9 uscroll=7', 26, lambda i, k: (k / 8 * 2, zz[i] / 150))
    rr = np.random.default_rng(5); ridge = [np.array([[*ringat(i)[2 * k], ZC + zz[i]] for i in range(n)]) for k in range(4)]; cen = np.c_[mid, my, ZC + zz]
    L.append(f'shape Tear_lip tex={WHITE} color={f2(VPALE)},1 scale=1.0 blend=add falloff=1')
    for k in range(4): tube(L, ridge[k], np.full(n, .9), np.ones(n), lambda i_, q: (.5, .5), 6)
    # the edge burning: tongues of violet curling off every ridge, each a round lick of flame coming to a point
    L.append(f'shape Tear_burn tex={FIL} color={f2(VIO)},1 scale=1.35 blend=add vscroll=0.8 falloff=1')
    for k in range(4):
        for i in range(1, n - 1):
            for _ in range(1 + i % 2):
                f = rr.random(); p = ridge[k][i] * (1 - f) + ridge[k][min(n - 1, i + 1)] * f; o = p - cen[i]; o[2] = 0; o /= np.linalg.norm(o) + 1e-6; ln = rr.uniform(13, 34); t = np.linspace(0, 1, 9); side = np.cross(o, [0, 0, 1.]); C = p + o * (ln * .62 * t ** .8)[:, None] + np.array([0, 0, 1.]) * (ln * .75 * t ** 1.5)[:, None] + side * (np.sin(t * 3 + rr.uniform(0, 6)) - np.sin(rr.uniform(0, 6)) * 0)[:, None] * ln * .09
                tube(L, C - o * 2, rr.uniform(2.6, 4.6) * (1 - t) ** .75 * (.55 + .9 * t * (1 - t) * 4) + .1, (1 - t) ** .7, lambda i_, q, u=rr.random(): (u + .35 * q, t[i_] * ln / 62), 7)
    loop = np.r_[np.c_[l, zz], np.c_[r, zz][::-1][1:-1]]; N = len(loop); d = np.roll(loop, -1, 0) - np.roll(loop, 1, 0); nm = np.c_[-d[:, 1], d[:, 0]]; nm /= np.linalg.norm(nm, axis=1, keepdims=True); nm *= -1 if (nm[n // 2] @ (loop[n // 2] - loop.mean(0))) < 0 else 1
    # the air round it cracked like glass: fine lines run out from the jags, forking, fading to nothing
    L.append(f'shape Tear_cracks tex={WHITE} color={f2(VIO)},1 scale=1.7 blend=add pulse=1.7,0.55,1.2')
    def crack(p, v, ln, w, al, deep):
        k = 5; pts = [np.array(p, float)]
        for _ in range(k): v = v + rr.normal(0, .36, 3); v /= np.linalg.norm(v); pts.append(pts[-1] + v * ln / k * rr.uniform(.7, 1.3))
        C = np.array(pts); t = np.linspace(0, 1, k + 1); tube(L, C, w * (1 - t) + .10, al * (1 - t) ** .8, lambda i_, t_: (.5, .5), 5)
        if deep: [crack(pts[j], v + rr.normal(0, .8, 3), ln * .5, w * .6, al * .6, deep - 1) for j in (2, 3) if rr.random() < .7]
    for k in range(4):
        for i in range(2, n - 2, 5): o = ridge[k][i] - cen[i]; crack(ridge[k][i], o / (np.linalg.norm(o) + 1e-6) + rr.normal(0, .3, 3), rr.uniform(26, 62), .8, 1.0, 1)
    # what it drags in: five streams of torn violet light winding into it from all round, in depth
    L.append(f'shape Tear_streams tex={WISP} color={f2((.42,.14,.85))},1 scale=1.7 blend=add vscroll=0.8 falloff=1')
    for k in range(6):
        t = np.linspace(0, 1, 34); a = k * np.pi / 3 + .4 + t * 1.7 * (1 if k % 2 else -1); R = 165 * (1 - t) ** 1.25 + 3; dep = (np.sin(k * 2.1) * 80 - 25) * (1 - t) ** 1.4; C = np.c_[R * np.cos(a) * .92, dep - 1.5, ZC + R * np.sin(a) * .62 + (k - 2.5) * 13 * t]; g = np.gradient(C, axis=0); g /= np.linalg.norm(g, axis=1, keepdims=True)
        al = np.clip(t * 3, 0, 1) * np.clip((1 - t) * 7, 0, 1) * .8
        tube(L, C, (12 + 4 * np.sin(k * 2.3)) * (1 - t) ** .7 + 1.5, al * (.75 + .25 * np.sin(t * 13 + k * 2)), lambda i_, q: (.17 * k + .8 * q, t[i_] * 1.7), 12, .5, k)
    # lightning off its lips, into the ground and the air
    for k in range(9):
        j = (k * N) // 9; j = 3 + (k * 7) % (n - 6); p = ridge[k % 4][j]; dn = k % 3 != 2; o = p - cen[j]; o /= np.linalg.norm(o) + 1e-6; e = p + o * rr.uniform(40, 120) + rr.normal(0, 26, 3); e[2] = 2.0 if dn else p[2] + rr.uniform(-20, 80); t = np.linspace(0, 1, 16); C = p + (e - p) * t[:, None] + np.sin(np.pi * t)[:, None] * rr.normal(0, 14, 3); g = np.gradient(C, axis=0)
        L.append(f'shape Tear_arc{k} tex={ARCT} color={f2(VPALE)},1 scale=2.6 blend=add vscroll=0.37 pulse={rr.uniform(.13, .47):.3f},0.0,1.6'); ln = np.linalg.norm(e - p)
        for q, v in enumerate(([0, 1., 0], [0, 0, 1.])): sd = np.cross(g, v); ribbon(L, C, sd / (np.linalg.norm(sd, axis=1, keepdims=True) + 1e-6), np.full(16, 15.), np.clip(t * 9, 0, 1) * np.clip((1 - t) * 9, .0, 1), lambda i_, w: ((k + 4 * q) % 8 / 8 + w / 8, t[i_] * ln / 190), pw=.5)
    # broken stone, Skyrim's own rock on it, a violet light on the side toward the tear
    for k in range(10):
        stone(L, f'Stone{k}', f'Deb{k}', rr, rr.uniform(6, 13), VIO)
    fx('rift_tear', L, [(f'Deb{k}', 0, 0, ZC) for k in range(10)])
    v = rng.normal(0, 1, (900, 3)); v /= np.linalg.norm(v, axis=1, keepdims=True); P = v * rng.uniform(95, 160, (900, 1)) * [1, .8, .62] + [0, 0, ZC + 4]
    s_ = sysd('PSYS_in', 'mote', P, 60, (.95, .25), (.10, .035), (6, 4), 330, VIO, 1.0, 1.8, fade=(.2, .3), scale=(1, .4)); dq = sysd('PSYS_indust', 'smoke', np.c_[(v * 1.0)[:, 0] * 185, v[:, 1] * 150, np.abs(v[:, 2]) * 30 + 6], 30, (1.1, .3), (22, 7), (10, 6), 270, (.17, .13, .21), .42, 1.0, fade=(.25, .35), scale=(1.3, .35)); graft('rift_tear', [s_, dq])
    # (graft's own list has no `attract`: written in, and the system laid again)
    q = (WORK / 'rift_tear_psys.txt').read_text().split('\n'); q = [m for l_ in q for m in ([l_, f'set attract 0 0 {ZC}'] if l_.startswith('sys PSYS_in') else [l_])]; (WORK / 'rift_tear_psys.txt').write_text('\n'.join(q))
    nif = MESH / 'fx/rift_tear.nif'; K.write([], nif, nif, ('Emit_', 'PSYS')); print(S.run(T / 'psysgraft', nif, nif, WORK / 'rift_tear_psys.txt').strip().splitlines()[-1])
    # the bolt: a long sliver of the same black, its edges burning, a short torn tail
    L = [f'shape Shard tex={STARS} color=1,1,1,1 scale=1.0 blend=opaque']; pr = [(-26, 0), (-12, 3.4), (4, 5.2), (30, 0)]; b = 0; A = [0, 1.9, 3.5, 5.0]
    for (y0, r0), (y1, r1) in zip(pr, pr[1:]):
        for k in range(4):
            a0, a1 = A[k], A[(k + 1) % 4] + (2 * np.pi if k == 3 else 0)
            for y, r_, a in ((y0, r0, a0), (y0, r0, a1), (y1, r1, a1), (y1, r1, a0)): L.append('v %.3f %.3f %.3f %.3f %.3f 1 1 1 1' % (r_ * np.cos(a) * .7, y, r_ * np.sin(a) * 1.25, y / 80, a / 9))
            L += [f't {b} {b + 1} {b + 2}', f't {b} {b + 2} {b + 3}']; b += 4
    ed = []
    for a in A: ed.append(np.array([[r_ * np.cos(a) * .7, y, r_ * np.sin(a) * 1.25] for y, r_ in pr]))
    L.append(f'shape Shard_edge tex={WHITE} color={f2(VPALE)},1 scale=1.6 blend=add')
    for C in ed:
        t = np.linspace(0, 3, 13); C = np.c_[[np.interp(t, range(4), C[:, k]) for k in range(3)]].T * 1.03; o = C * [1, 0, 1]; o /= np.linalg.norm(o, axis=1, keepdims=True) + 1e-6
        for sd in (np.cross(o, [0, 1., 0]), o): ribbon(L, C, sd, np.full(13, .7), np.sin(np.pi * np.linspace(0.04, .96, 13)) ** .4, lambda i_, q: (.5, .5), rows=2)
    L.append(f'shape Shard_fire tex={FIL} color={f2(VIO)},1 scale=3.6 falloff=1 blend=add vscroll=0.45')
    for k, C in enumerate(ed):
        t = np.linspace(0, 1, 16); a = A[k] + t * 1.5; R = 5.5 * np.sin(np.pi * (.25 + .6 * t)); C = np.c_[R * np.cos(a), 16 - 78 * t, R * np.sin(a)]; rd = np.c_[np.cos(a), a * 0, np.sin(a)]; tube(L, C, 5.0 * (1 - t) ** .7 + .2, np.clip(t * 6, 0, 1) * (1 - t) ** .9, lambda i_, q: (.21 * k + .4 * q, t[i_] * 1.3), 9)
    fx('rift_shard', L); graft('rift_shard', [sysd('PSYS_shed', 'mote', np.c_[rng.normal(0, 3, 200), rng.uniform(-20, 10, 200), rng.normal(0, 3, 200)], 22, (.5, .15), (.09, .03), (110, 40), 0, VIO, 1.0, 1.7, (0, -1, 0), (.2, .1), (.05, .5), (1, .3))])
    # it snaps shut: one hard line of light where it was, and the cracked air flying off as splinters
    L = [f'shape Snap_line tex={WHITE} color={f2(VPALE)},1 scale=2.0 blend=add']; t = np.linspace(0, 1, 30); C = np.c_[np.interp(t, np.linspace(0, 1, n), (l + r) / 2), t * 0, ZC + -100 + 200 * t]
    for sd in ([1., 0, 0], [0, 1., 0]): ribbon(L, C, np.tile(sd, (30, 1)), 2.0 * np.sin(np.pi * t) ** .7, np.sin(np.pi * t) ** .5, lambda i_, q: (.5, .5), rows=2)
    L.append(f'shape Snap_glass tex={FIL} color={f2(VIO)},1 scale=3.0 blend=add')
    for k in range(60):
        v = rr.normal(0, 1, 3) * [1, 1, .9]; v /= np.linalg.norm(v); c = v * rr.uniform(34, 105) + [0, 0, ZC]; ln, w = rr.uniform(12, 30), rr.uniform(1.0, 2.6); sd = np.cross(v, rr.normal(0, 1, 3)); sd /= np.linalg.norm(sd); t = np.linspace(-1, 1, 7); C = c + v * ln * t[:, None]
        ribbon(L, C, np.tile(sd, (7, 1)), w * (1 - np.abs(t)) + .05, (1 - t ** 2), lambda i_, q: (.07 * k + .05 * q, .11 * k + .1 * t[i_]), rows=2, pw=.6)
    fx('rift_snap', L)
    psys('rift_snap_motes', [sysd('PSYS_snap', 'mote', np.c_[rng.normal(0, 9, 200), rng.normal(0, 9, 200), ZC + rng.uniform(-75, 75, 200)], 1100, (.8, .3), (.10, .035), (190, 100), -50, VIO, 1.0, 1.8, fade=(.03, .5), scale=(1, .3), once=.06)])


def burst():
    r = np.random.default_rng(12); L = []; up = np.array([0, 0, 1.])
    # the wraiths: each a ghost's trail - narrow where it tears loose, wide and thin where it drifts apart - curling up and out
    for k in range(9):
        a0 = k * 2 * np.pi / 9 + r.uniform(-.25, .25); el = r.uniform(.25, 1.15) if k % 3 else 1.35; ln = r.uniform(105, 165) * (1 if k % 3 else 1.2); n = 44; t = np.linspace(0, 1, n); tw = r.choice([-1, 1]) * r.uniform(.7, 1.5)
        a = a0 + tw * t ** 1.5; rad = ln * np.cos(el) * t ** .8; z = 8 + ln * np.sin(el) * t ** 1.15 + 9 * np.sin(t * 5 + k); C = np.c_[rad * np.cos(a), rad * np.sin(a), z]; g = np.gradient(C, axis=0); g /= np.linalg.norm(g, axis=1, keepdims=True)
        s1 = np.cross(g, up); s1 /= np.linalg.norm(s1, axis=1, keepdims=True) + 1e-6; th = t * 2.2 * tw + k; s2 = np.cross(g, s1); w = r.uniform(15, 22) * np.sin(np.pi * np.clip(t * .82 + .09, 0, 1)) ** .8; al = np.clip(t * 6, 0, 1) * (1 - t) ** .75
        for nm_, tx, cl, sc, R_, lm, vs, ar in (('wraith', WISP, GH, 1.15, .85, .6, 1.3, .8), ('soul', WISP, GH, 1.0, .46, .5, .8, .9), ('spine', FIL, GHP, 1.1, .15, .3, .7, .7)):
            L.append(f'shape {nm_}{k} tex={tx} color={f2(cl)},1 scale={sc} blend=add vscroll={vs} falloff=1'); tube(L, C + (s1 * np.cos(th * 2)[:, None] + s2 * np.sin(th * 2)[:, None]) * (w * .22 * (R_ < .5))[:, None], w * R_ + .1, al * ar, lambda i_, q: (.17 * k + R_ + .9 * q, t[i_] * 1.0), 14, lm, k)
    fx('javelin_wraith', L)
    # the veil: a low uneven ring of ghost-mist (the game grows it out to the blast's edge), torn along its top
    L = []; n = 128
    for k in range(11):   # (rolls of mist tumbling outward, each its own length and thickness, none closing the ring)
        a0, sp, R0, th = k * .571 + r.uniform(-.2, .2), r.uniform(.45, 1.0), r.uniform(74, 106), r.uniform(11, 21); m = 26; q = np.linspace(0, 1, m); a = a0 + sp * q; e = np.sin(np.pi * q) ** .7; ph = r.uniform(0, 6.28); C = np.c_[(R0 + 7 * np.sin(q * 6 + ph)) * np.cos(a), (R0 + 7 * np.sin(q * 6 + ph)) * np.sin(a), th * .7 + 7 * np.sin(q * 5 + ph)]
        for h, sc in ((1.0, .95), (.6, .75)): L.append(f'shape veil{k}_{int(h * 10)} tex={WISP} color={f2(GH)},1 scale={sc} blend=add falloff=1 uscroll={r.uniform(2.5, 4):.2f} vscroll={r.uniform(5, 9):.2f}'); tube(L, C, th * h * (.1 + .9 * e), e ** 1.9, lambda i_, u: (1.3 * u + .2 * k, q[i_] * sp * R0 / 170), 16, .2, k + 20)
    fx('javelin_veil', L)
    psys('javelin_burst', [sysd('jav_burst', 'mote', rng.normal(0, 8, (80, 3)) + [0, 0, 24], 330, (1.2, .4), (.10, .035), (120, 70), -14, GHP, 1.0, 1.7, fade=(.04, .5), scale=(1, .3), once=.1)])


if __name__ == '__main__':
    for a in sys.argv[1:] or ('tiles', 'serpent', 'rift', 'burst', 'punch'): {'tiles': tiles, 'punch': punch, 'serpent': serpent, 'rift': rift, 'burst': burst}[a]()
