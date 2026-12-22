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

    python3 tools/voidlook.py [serpent rift burst tiles]
"""
import pathlib, sys
import numpy as np, cv2

import necrolook as K
from necrolook import S, T, MESH, dds, f2, sysd
WORK = K.ROOT / 'build/voidlook'; WORK.mkdir(parents=True, exist_ok=True)
FXT = K.ROOT / 'assets/fx/Textures/CurseOfAlduin/fx'
FIL, STARS, WHITE = (f'textures\\CurseOfAlduin\\fx\\{n}.dds' for n in ('void_filament', 'void_stars', 'void_white'))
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


def ribbon(L, C, side, width, al, uv, rows=4, pw=1.3):
    """C: n points; side: n unit vectors; width, al: n; uv(i, t) - soft to nothing at both long sides"""
    b = sum(1 for l in L[max(i for i, l in enumerate(L) if l.startswith('shape')):] if l.startswith('v ')); n = len(C)
    for i in range(n):
        for j in range(rows + 1):
            x = 2 * j / rows - 1; q = C[i] + side[i] * x * width[i]; u, v = uv(i, j / rows); L.append('v %.3f %.3f %.3f %.4f %.4f 1 1 1 %.3f' % (*q, u, v, al[i] * (1 - x * x) ** pw))
    for i in range(n - 1):
        for j in range(rows): a = b + i * (rows + 1) + j; c = a + rows + 1; L += [f't {a} {c} {c + 1}', f't {a} {c + 1} {a + 1}']


def fx(name, L, nodes=()): (WORK / f'{name}.job').write_text(f'out {MESH / f"fx/{name}.nif"}\n' + ''.join(f'node {n} FX {x:.2f} {y:.2f} {z:.2f}\n' for n, x, y, z in nodes) + '\n'.join(L) + '\n'); print(S.run(T / 'fxwrite', WORK / f'{name}.job').strip())
def psys(name, sy): K.WORK = WORK; K._new(MESH / f'fx/{name}.nif', sy, name)
def graft(name, sy): K.WORK = WORK; K.graft(MESH / f'fx/{name}.nif', sy, name)


def serpent():
    L = []; ex, ez = np.array([1., 0, 0]), np.array([0, 0, 1.])
    prof = lambda s: np.interp(s, [0, .05, .16, .5, 1], [.55, 1.0, .82, .72, .04])                       # (its body: the neck, then a long taper)
    for i in range(SEG):
        y = np.linspace(-GAP, GAP, 9); s = np.clip((i * GAP - y) / (SEG * GAP), 0, 1); w = prof(s); a = (1 - np.abs(y) / GAP) * (1 if i < SEG - 1 else .7); C = np.c_[y * 0, y, y * 0]
        V = lambda i_, t: (.10 + .16 * t, -(i * GAP - y[i_]) / 130)
        L.append(f'shape body{i} tex={FIL} color={f2(ARC)},1 scale=1.55 blend=add parent=S{i} vscroll=1.1 clamp=3')
        for sd in (ex, ez): ribbon(L, C, np.tile(sd, (9, 1)), 9.0 * w, a, V)
        L.append(f'shape glow{i} tex={WHITE} color={f2(ARC)},1 scale=0.26 blend=add parent=S{i}')
        for sd in (ex, ez): ribbon(L, C, np.tile(sd, (9, 1)), 6.2 * w, a, lambda i_, t: (.5, .5), pw=2.0)
        L.append(f'shape core{i} tex={WHITE} color={f2((.45,.60,1.0))},1 scale=0.85 blend=add parent=S{i}')
        for sd in (ex, ez): ribbon(L, C, np.tile(sd, (9, 1)), .9 * w, a, lambda i_, t: (.5, .5), rows=2)
    # its head: a keen faceted wedge, bright only where it turns from you, two thin horns swept back along the neck
    L.append(f'shape head tex={WHITE} color={f2((.40,.55,1.0))},1 scale=0.85 blend=add parent=S0 falloff=1'); ring = [(4.0, -4.0), (6.4, 3.0), (3.8, 14.0), (0.0, 28.0)]; b = 0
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
        L.append(f'shape coil{k} tex={FIL} color={f2(ARC)},1 scale=1.9 blend=add vscroll=0.5')
        for sd in (up, rad): ribbon(L, C, sd, w * (.4 + .6 * al), al, lambda i_, q: (.3 * k + .16 * q, t[i_] * 4.4))
        L.append(f'shape coilglow{k} tex={WHITE} color={f2(ARC)},1 scale=0.5 blend=add')
        for sd in (up, rad): ribbon(L, C, sd, .7 * w * (.4 + .6 * al), al, lambda i_, q: (.5, .5), pw=2.0)
        L.append(f'shape coilcore{k} tex={WHITE} color={f2(ARCP)},1 scale=0.7 blend=add')
        for sd in (up, rad): ribbon(L, C, sd, .14 * w * (.4 + .6 * al), al, lambda i_, q: (.5, .5), rows=2)
    fx('serpent_bite', L)
    psys('serpent_motes', [sysd('PSYS_bite', 'mote', rng.normal(0, 7, (80, 3)), 260, (.55, .2), (.09, .03), (75, 40), -40, ARC, 1.0, 1.8, fade=(.03, .5), scale=(1, .3), once=.05)])


def outline():
    """the tear: a crooked line through the air, 190 tall, its two lips jagged each their own way, both ends a point"""
    r = np.random.default_rng(77); z = np.array([-95, -84, -70, -61, -47, -33, -22, -8, 5, 17, 31, 42, 56, 68, 81, 95.]); n = len(z); mid = np.array([0, 5, 1, 9, 3, 8, -1, 4, -5, 2, -7, -2, -10, -5, -11, -8.]); env = np.sin(np.pi * np.linspace(0, 1, n)) ** .75
    w = 27 * env * r.uniform(.62, 1.12, (2, n)); w[:, 0] = w[:, -1] = 0; w[0, 2::4] *= 1.35; w[1, 3::4] *= 1.4
    # (each straight run broken once more, so no edge reads as drawn with a ruler)
    zz = np.sort(np.r_[z, (z[1:] + z[:-1]) / 2 + r.uniform(-2.5, 2.5, n - 1)]); f = lambda a: np.interp(zz, z, a) + np.where(np.isin(zz, z), 0, r.uniform(-2.6, 2.6, len(zz)))
    m = f(mid); l, q = m - np.maximum(f(w[0]), .2), m + np.maximum(f(w[1]), .2); l[0] = q[0] = mid[0]; l[-1] = q[-1] = mid[-1]; return zz, l, q


ZC = 108.0
def rift():
    zz, l, r = outline(); n = len(zz); L = []
    # inside: solid black, stars far back in it, drifting
    L.append(f'shape Tear_void tex={STARS} color=1,1,1,1 scale=1.25 blend=opaque vscroll=38 uscroll=90')
    for i in range(n):
        for x in (l[i], r[i]): L.append('v %.3f %.3f %.3f %.4f %.4f 1 1 1 1' % (x, 0, ZC + zz[i], x / 105, zz[i] / 105))
    for i in range(n - 1): a = 2 * i; L += [f't {a} {a + 2} {a + 3}', f't {a} {a + 3} {a + 1}']
    # its lips: a hair of hot violet on the very edge, and the edge burning - filaments of violet licking outward, and a little light falling inside
    loop = np.r_[np.c_[l, zz], np.c_[r, zz][::-1][1:-1]]; N = len(loop); d = np.roll(loop, -1, 0) - np.roll(loop, 1, 0); nm = np.c_[-d[:, 1], d[:, 0]]; nm /= np.linalg.norm(nm, axis=1, keepdims=True); nm *= -1 if (nm[n // 2] @ (loop[n // 2] - loop.mean(0))) < 0 else 1
    s = np.r_[0, np.cumsum(np.linalg.norm(np.roll(loop, -1, 0) - loop, axis=1))]; rr = np.random.default_rng(5)
    def band(name, tex, col, scale, rows, extra='', k=1.0, y=.4):
        L.append(f'shape {name} tex={tex} color={f2(col)},1 scale={scale} blend=add {extra}'); lick = rr.uniform(.55, 1.45, N) if len(rows) > 3 else np.ones(N)
        for i in range(N + 1):
            j = i % N
            for o, a in rows: p = loop[j] + nm[j] * o * (lick[j] if o > 2 else 1) + (np.array([0, o * .35 * lick[j]]) if o > 2 else 0); L.append('v %.3f %.3f %.3f %.4f %.4f 1 1 1 %.3f' % (p[0], -y, ZC + p[1], s[i] / 70 * k, -o / 62, a))
        m = len(rows)
        for i in range(N):
            for q in range(m - 1): a = i * m + q; L.extend([f't {a} {a + m} {a + m + 1}', f't {a} {a + m + 1} {a + 1}'])
    band('Tear_burn', FIL, VIO, 3.6, ((-7, 0), (-2, .55), (0, 1), (5, .75), (13, .32), (26, 0)), 'vscroll=1.5')
    band('Tear_lip', WHITE, VPALE, 1.7, ((-1.3, 0), (0, 1), (1.3, 0)), y=.8)
    # the air round it cracked like glass: fine lines run out from the jags, forking, fading to nothing
    L.append(f'shape Tear_cracks tex={WHITE} color={f2(VIO)},1 scale=1.7 blend=add pulse=1.7,0.55,1.2')
    def crack(p, a, ln, w, al, deep):
        k = 5; pts = [np.array(p)]
        for _ in range(k): a += rr.normal(0, .38); pts.append(pts[-1] + np.array([np.cos(a), np.sin(a)]) * ln / k * rr.uniform(.7, 1.3))
        q = np.array(pts); C = np.c_[q[:, 0], np.full(k + 1, -.6), ZC + q[:, 1]]; g = np.gradient(q, axis=0); sd = np.c_[-g[:, 1], g[:, 0] * 0, g[:, 0]]; sd /= np.linalg.norm(sd, axis=1, keepdims=True); t = np.linspace(0, 1, k + 1)
        ribbon(L, C, sd, w * (1 - t) + .12, al * (1 - t) ** .8, lambda i_, t_: (.5, .5), rows=2)
        if deep: [crack(pts[j], a + rr.choice([-1, 1]) * rr.uniform(.5, 1.0), ln * .5, w * .6, al * .6, deep - 1) for j in (2, 3) if rr.random() < .7]
    for j in range(1, N, 4): crack(loop[j], np.arctan2(nm[j, 1], nm[j, 0]) + rr.normal(0, .3), rr.uniform(26, 62), .75, .9, 1)
    # what it drags in: five streams of torn violet light winding into it from all round, in depth
    L.append(f'shape Tear_streams tex={FIL} color={f2(VDEEP)},1 scale=2.5 blend=add vscroll=0.75')
    for k in range(6):
        t = np.linspace(0, 1, 34); a = k * np.pi / 3 + .4 + t * 1.7 * (1 if k % 2 else -1); R = 165 * (1 - t) ** 1.25 + 3; dep = (np.sin(k * 2.1) * 80 - 25) * (1 - t) ** 1.4; C = np.c_[R * np.cos(a) * .92, dep - 1.5, ZC + R * np.sin(a) * .62 + (k - 2.5) * 13 * t]; g = np.gradient(C, axis=0); g /= np.linalg.norm(g, axis=1, keepdims=True)
        al = np.clip(t * 3, 0, 1) * np.clip((1 - t) * 7, 0, 1) * .8
        for v in ([0, 1., 0], [0, 0, 1.]): sd = np.cross(g, v); ribbon(L, C, sd / (np.linalg.norm(sd, axis=1, keepdims=True) + 1e-6), (5.5 + 2.5 * np.sin(k * 2.3)) * (1 - t) ** .8 * (.65 + .35 * np.sin(t * 9 + k)) + 1.0, al * (.7 + .3 * np.sin(t * 13 + k * 2)), lambda i_, q: (.13 * k + .3 * q, t[i_] * 2.6))
    # broken stone, black with a violet light on the side toward the tear
    for k in range(10):
        q = rr.normal(0, 1, (7, 3)); q /= np.linalg.norm(q, axis=1, keepdims=True); q *= rr.uniform(5, 10) * rr.uniform(.6, 1.2, (7, 1)) * [1, .7, .85]
        from scipy.spatial import ConvexHull
        L.append(f'shape Stone{k} tex={WHITE} color=1,1,1,1 scale=1.0 blend=opaque parent=Deb{k}'); b = 0
        for f in ConvexHull(q).simplices:
            m = np.cross(q[f[1]] - q[f[0]], q[f[2]] - q[f[0]]); m /= np.linalg.norm(m); m *= np.sign(m @ q[f].mean(0)); c = np.array([.055, .048, .066]) * (1.25 + m[2]) + np.array(VIO) * .10 * max(0, m[0]) ** 2
            for v in f: L.append('v %.3f %.3f %.3f .5 .5 %.3f %.3f %.3f 1' % (*q[v], *c))
            L.append(f't {b} {b + 1} {b + 2}'); b += 3
    fx('rift_tear', L, [(f'Deb{k}', 0, 0, ZC) for k in range(10)])
    v = rng.normal(0, 1, (900, 3)); v /= np.linalg.norm(v, axis=1, keepdims=True); P = v * rng.uniform(95, 160, (900, 1)) * [1, .8, .62] + [0, 0, ZC + 4]
    s_ = sysd('PSYS_in', 'mote', P, 60, (.95, .25), (.10, .035), (6, 4), 330, VIO, 1.0, 1.8, fade=(.2, .3), scale=(1, .4)); graft('rift_tear', [s_])
    # (graft's own list has no `attract`: written in, and the system laid again)
    q = (WORK / 'rift_tear_psys.txt').read_text().split('\n'); i = next(i for i, l_ in enumerate(q) if l_.startswith('sys PSYS_in')); q.insert(i + 1, f'set attract 0 0 {ZC}'); (WORK / 'rift_tear_psys.txt').write_text('\n'.join(q))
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
    L.append(f'shape Shard_fire tex={FIL} color={f2(VIO)},1 scale=3.2 blend=add vscroll=0.45')
    for k, C in enumerate(ed):
        t = np.linspace(0, 1, 16); a = A[k] + t * 1.5; R = 5.5 * np.sin(np.pi * (.25 + .6 * t)); C = np.c_[R * np.cos(a), 16 - 78 * t, R * np.sin(a)]; rd = np.c_[np.cos(a), a * 0, np.sin(a)]; ribbon(L, C, rd, 5.5 * (1 - t) ** .6 + .3, np.clip(t * 6, 0, 1) * (1 - t) ** .9, lambda i_, q: (.21 * k + .16 * q, t[i_] * 1.3))
    fx('rift_shard', L); graft('rift_shard', [sysd('PSYS_shed', 'mote', np.c_[rng.normal(0, 3, 200), rng.uniform(-20, 10, 200), rng.normal(0, 3, 200)], 22, (.5, .15), (.09, .03), (110, 40), 0, VIO, 1.0, 1.7, (0, -1, 0), (.2, .1), (.05, .5), (1, .3))])
    # it snaps shut: one hard line of light where it was, and the cracked air flying off as splinters
    L = [f'shape Snap_line tex={WHITE} color={f2(VPALE)},1 scale=2.0 blend=add']; t = np.linspace(0, 1, 30); C = np.c_[np.interp(t, np.linspace(0, 1, n), (l + r) / 2), t * 0, ZC + -100 + 200 * t]
    for sd in ([1., 0, 0], [0, 1., 0]): ribbon(L, C, np.tile(sd, (30, 1)), 2.0 * np.sin(np.pi * t) ** .7, np.sin(np.pi * t) ** .5, lambda i_, q: (.5, .5), rows=2)
    L.append(f'shape Snap_glass tex={FIL} color={f2(VIO)},1 scale=3.0 blend=add')
    for k in range(46):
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
        L.append(f'shape wraith{k} tex={FIL} color={f2(GH)},1 scale=1.9 blend=add vscroll=1.3')
        for o in (0, np.pi / 2): ribbon(L, C, s1 * np.cos(th + o)[:, None] + s2 * np.sin(th + o)[:, None], w * (1 if o == 0 else .6), al, lambda i_, q: (.17 * k + .22 * q, t[i_] * 1.25), rows=6)
        L.append(f'shape soul{k} tex={WHITE} color={f2(GH)},1 scale=0.34 blend=add'); ribbon(L, C, s1 * np.cos(th)[:, None] + s2 * np.sin(th)[:, None], w * .85, al, lambda i_, q: (.5, .5), rows=6, pw=2.2)
        L.append(f'shape spine{k} tex={FIL} color={f2(GHP)},1 scale=2.2 blend=add vscroll=0.9'); ribbon(L, C, s1 * np.cos(th)[:, None] + s2 * np.sin(th)[:, None], w * .2, al * .8, lambda i_, q: (.31 * k + .06 * q, t[i_] * 1.6), rows=2)
    fx('javelin_wraith', L)
    # the veil: a low uneven ring of ghost-mist (the game grows it out to the blast's edge), torn along its top
    L = []; n = 128
    for k, (h, sc, u, lean) in enumerate(((27, .95, 5, .9), (13, .8, 7, .5))):
        L.append(f'shape veil{k} tex={FIL} color={f2(GH)},1 scale={sc} blend=add uscroll={7 if k else -9} vscroll=2.6'); ph = r.uniform(0, 6.28, 5); fr = np.array([3, 5, 8, 13, 21])
        for i in range(n + 1):
            a = 2 * np.pi * i / n; wob = 1 + .30 * (np.sin(fr * a + ph) / np.array([1.2, 1.5, 2, 2.6, 3.2])).sum()
            for j in range(9): q = j / 8; R = 100 + lean * h * q * 1.2; L.append('v %.3f %.3f %.3f %.4f %.4f 1 1 1 %.3f' % (R * np.cos(a), R * np.sin(a), 1 + h * wob * q, u * i / n, .55 * q + .4 * k, np.sin(np.pi * q ** .8) ** 1.5 * (1 - q) ** .4 * 1.1))
        for i in range(n):
            for j in range(8): a = i * 9 + j; L += [f't {a} {a + 9} {a + 10}', f't {a} {a + 10} {a + 1}']
    fx('javelin_veil', L)
    psys('javelin_burst', [sysd('jav_burst', 'mote', rng.normal(0, 8, (80, 3)) + [0, 0, 24], 330, (1.2, .4), (.10, .035), (120, 70), -14, GHP, 1.0, 1.7, fade=(.04, .5), scale=(1, .3), once=.1)])


if __name__ == '__main__':
    for a in sys.argv[1:] or ('tiles', 'serpent', 'rift', 'burst'): {'tiles': tiles, 'serpent': serpent, 'rift': rift, 'burst': burst}[a]()
