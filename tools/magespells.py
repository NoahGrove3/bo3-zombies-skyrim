"""(Noah, Dec 22, 14:27: "1. A") the Battle-mage's spells remade to the Doomcaller's standard - each keeps its idea, its damage and its cooldown; its look and its sound are
new, solid from every side, and hit with weight (tools/voidlook.py's kit).

  fireball   fx/fire_ball.nif     a lump of rock burning through its cracks, wrapped in flame torn back by its own speed, sparks and black smoke behind it
             fx/fire_cast.nif     the flame whipping off the palm as it goes
             fx/fire_flash, fire_bloom, fire_ring .nif, fire_burst (particles)   the blast: tongues of fire thrown up and out, a wave of it along the ground, rolling
                                  billows going to black smoke; the earth split and glowing (fire_ground), stone thrown
             fx/fire_patch.nif    (Legendary) the ground left burning 3 s
  icelance   fx/ice_lance.nif     a spear of real ice, six-sided and cracked through, a crown of broken shards at its butt, frost streaming off it
             fx/ice_cast, ice_flash, ice_hit (particles), ice_burst (14 splinters thrown), ice_rime (crystals bristling out of the ground where it struck)
             fx/ice_tomb.nif      (Legendary) the slowed frozen solid in a cluster of crystal; the next hit breaks it: ice_shatter

    python3 tools/magespells.py fireball            the models
    python3 tools/magespells.py reel fireball       build/blendlook/fireball_reel.mp4 (STILL=t1,t2 for frames)
"""
import sys, math
import numpy as np
import voidlook as V, necrolook as NL, weaponvfx as WV
from voidlook import sysd, f2, tube, ribbon, ring, core, fx, psys, graft, WHITE, WISP, ROCK
P_ = 'textures\\CurseOfAlduin\\fx\\'; FLAME, SEAM = P_ + 'mage_flame.dds', P_ + 'mage_seam.dds'
WV.BLSHEET = {'flame': P_ + 'mage_billow.dds', 'smoke': P_ + 'doom_smoke.dds'}
HOTC, PALE, SOOT = (1., .46, .12), (1., .84, .56), (.060, .052, .048)


def hull(L, name, r, n, size, tex_, opts, col, k=1.0, uv=60., lightdir=(.2, .3, .9), amb=.45, flat=(1, 1, 1), node=''):
    """a broken lump: many hard faces, each its own"""
    from scipy.spatial import ConvexHull
    q = r.normal(0, 1, (n, 3)); q /= np.linalg.norm(q, axis=1, keepdims=True); q *= size * r.uniform(.80, 1.08, (n, 1)) * np.array(flat); L.append(f'shape {name} tex={tex_} {opts}' + (f' parent={node}' if node else '')); b = 0; ld = np.array(lightdir) / np.linalg.norm(lightdir)
    for f in ConvexHull(q).simplices:
        m = np.cross(q[f[1]] - q[f[0]], q[f[2]] - q[f[0]]); m /= np.linalg.norm(m); f = f if m @ q[f].mean(0) > 0 else f[::-1]; m = m * np.sign(m @ q[f].mean(0)); c = np.clip(np.array(col) * (amb + (1 - amb) * max(0, m @ ld)), 0, 1); ax = np.argsort(np.abs(m))[:2]
        for v in f: L += ['v %.3f %.3f %.3f %.4f %.4f %.3f %.3f %.3f 1' % (*(q[v] * k), *(q[v][ax] / uv), *c), 'n %.3f %.3f %.3f' % tuple(m)]
        L.append(f't {b} {b + 1} {b + 2}'); b += 3
    return q


def tongue(L, C, R, al, u0, vs, lump=.45, seed=0, sides=10, usp=.22, scale=None):
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; tube(L, C, R, al, lambda i_, q: (u0 + usp * q, -s[i_] / 190), sides, lump, seed)


def fireball():
    r = np.random.default_rng(1222); L = []
    hull(L, 'Rock', r, 46, 9.5, ROCK, 'color=1,1,1,1 scale=1.0 blend=opaque', (.16, .115, .10), flat=(1, 1.18, .95)); r2 = np.random.default_rng(1222); hull(L, 'Seams', r2, 46, 9.5, SEAM, f'color=1,1,1,1 scale=2.3 blend=add pulse=0.37,0.8,1.25', (1, 1, 1), 1.035, 46., amb=1., flat=(1, 1.18, .95))
    # the fire it wears: three skins of flame, each torn back further and faster than the one inside it
    for k, (R0, y1, sc, vs, lm) in enumerate(((12.5, -58, .62, .34, .5), (15.5, -92, .42, .27, .7), (9., -120, .50, .22, .8))):
        t = np.linspace(0, 1, 26); y = 13 + (y1 - 13) * t; prof = np.interp(t, [0, .05, .16, .34, .62, 1], [.05, .62, 1, .93, .55, .04]); wv = np.sin(t * 7 + k * 2.1) * 5 * t; C = np.c_[wv, y, np.cos(t * 6 + k) * 4 * t + 2 * t]
        L.append(f'shape Skin{k} tex={FLAME} color=1,1,1,1 scale={sc} blend=add falloff=1 vscroll={vs}'); tongue(L, C, R0 * prof, np.interp(t, [0, .08, .5, 1], [.0, 1, .8, 0]), .13 + .31 * k, vs, lm, k + 3, 16, .62)
    L.append(f'shape Tongues tex={FLAME} color=1,1,1,1 scale=.95 blend=add falloff=1 vscroll=0.25')
    for k in range(17):   # (licks tearing off it all round, each curling its own way)
        a = k * 2.399 + r.uniform(-.2, .2); y0 = r.uniform(-14, 9); ln = r.uniform(34, 82); t = np.linspace(0, 1, 14); R = 8.5 + (5 + 9 * r.random()) * np.sin(np.pi * np.clip(t * .8 + .06, 0, 1)); aa = a + r.uniform(-1.2, 1.2) * t ** 1.4; C = np.c_[R * np.cos(aa), y0 - ln * t ** 1.05, R * np.sin(aa) + 5 * t]
        tongue(L, C, r.uniform(3.2, 5.6) * np.sin(np.pi * (.16 + .84 * t)) ** .8 * (1 - t) ** .35 + .08, np.clip(t * 7, 0, 1) * (1 - t) ** .55, r.random(), .25, .5, k, 9, .16)
    fx('fire_ball', L); P = r.normal(0, 1, (300, 3)); P = P / np.linalg.norm(P, axis=1, keepdims=True) * 9
    graft('fire_ball', [sysd('PSYS_burn', 'flame', P, 40, (.36, .1), (17, 5), (250, 70), 26, (1, 1, 1), .42, 1.0, (0, -1, 0), (.22, .1), (.12, .6), (.95, .45)),
                        sysd('PSYS_soot', 'smoke', P - [0, 30, 0], 30, (.75, .2), (12, 4), (330, 90), 60, SOOT, .55, 1.0, (0, -1, 0), (.12, .1), (.25, .65), (.6, 2.1)),
                        sysd('PSYS_spark', 'streak', P, 34, (.5, .2), (.42, .18), (330, 130), -260, HOTC, 1.0, 2.4, (0, -1, 0), (.5, .3), (.03, .5), (1, .3))])
    # leaving the palm: a few whips of flame thrown forward round it, gone at once
    L = [f'shape Whips tex={FLAME} color=1,1,1,1 scale=2.4 blend=add falloff=1 vscroll=0.3']
    for k in range(11):
        a = k * .5712 + r.uniform(-.15, .15); t = np.linspace(0, 1, 14); ln = r.uniform(26, 52); R = 5 + 20 * t ** .8 * r.uniform(.6, 1.1); aa = a + 1.1 * t; C = np.c_[R * np.cos(aa), ln * np.sin(t * 2.1) - 6, R * np.sin(aa)]; tongue(L, C, 3.6 * np.sin(np.pi * (.12 + .88 * t)) ** .7 + .06, np.clip(t * 6, 0, 1) * (1 - t) ** .6, r.random(), .3, .4, k, 8, .15)
    fx('fire_cast', L)
    # ---- the blast
    L = []; core(L, 'Flash_core', PALE, 105, 1.5); L.append(f'shape Flash_fire tex={FLAME} color=1,1,1,1 scale=1.5 blend=add')
    for k in range(26): v = r.normal(0, 1, 3) * [1, 1, .85] + [0, 0, .3]; v /= np.linalg.norm(v); ln = r.uniform(70, 190); t = np.linspace(0, 1, 10); [ribbon(L, v * ln * t[:, None], np.tile(np.cross(v, w) / np.linalg.norm(np.cross(v, w)), (10, 1)), 11 * (1 - t) ** .8 + .1, np.clip(t * 9, 0, 1) * (1 - t) ** .8, lambda i_, p, u=r.random(): (u + .12 * p, -t[i_] * ln / 170), pw=.9) for w in (r.normal(0, 1, 3), r.normal(0, 1, 3))]
    fx('fire_flash', L)
    L = [f'shape Bloom tex={FLAME} color=1,1,1,1 scale=.70 blend=add falloff=1 vscroll=0.42']; hot = [f'shape Bloom_hot tex={FLAME} color=1,.9,.7,1 scale=.65 blend=add falloff=1 vscroll=0.33']
    for k in range(34):   # (tongues thrown up and out, bending over as they slow, torn thin at their ends)
        a = k * 2.399 + r.uniform(-.2, .2); el = r.uniform(.12, 1.25) ** 1.0; ln = r.uniform(120, 215) * (1.12 - .28 * abs(el - .7)); t = np.linspace(0, 1, 22); d = np.array([np.cos(a) * np.cos(el), np.sin(a) * np.cos(el), np.sin(el)]); s1 = np.array([-np.sin(a), np.cos(a), 0]); C = d * (ln * (1 - (1 - t) ** 1.7))[:, None] + s1 * (np.sin(t * 4.2 + k) * 13 * t)[:, None] + np.array([0, 0, 1.]) * (34 * t ** 2 * (1 - el / 1.6) - 6 * t)[:, None]; C[:, 2] = np.maximum(C[:, 2], 2) + 8
        w = r.uniform(13, 24) * np.interp(t, [0, .12, .45, .78, 1], [.35, .8, 1, .55, .02]); al = np.clip(t * 7, 0, 1) * (1 - t) ** .55; tongue(L, C, w, al, r.random(), .42, .75, k, 13, .30)
        if k % 2 == 0: tongue(hot, C * .92 + [0, 0, 1], w * .42, al, r.random(), .33, .5, k + 90, 9, .12)
    fx('fire_bloom', L + hot)
    # the wave of it along the ground: a low torn rim of flame running out to three metres
    L = [f'shape Wave tex={FLAME} color=1,1,1,1 scale=1.05 blend=add falloff=1 vscroll=0.35']
    for k in range(40): a = k * .15708 + r.uniform(-.05, .05); t = np.linspace(0, 1, 12); d = np.array([np.cos(a), np.sin(a), 0]); s1 = np.array([-d[1], d[0], 0]); h = r.uniform(20, 46); C = d * (182 + r.uniform(-14, 14) + 26 * t ** 1.4)[:, None] + s1 * (np.sin(t * 3 + k * 1.7) * 9 * t)[:, None] + np.array([0, 0, 1.]) * (h * t)[:, None]; tongue(L, C, r.uniform(8, 14) * np.interp(t, [0, .2, .6, 1], [.7, 1, .6, .02]), np.clip(t * 5, .15, 1) * (1 - t) ** .6, r.random(), .35, .6, k, 9, .2)
    fx('fire_ring', L)
    V.ground('fire_ground', (1., .36, .07), (1., .80, .45), 205, 21)
    B = r.normal(0, 1, (260, 3)); B = B / np.linalg.norm(B, axis=1, keepdims=True) * r.uniform(8, 34, (260, 1)) + [0, 0, 44]
    dust = []
    for q in range(10): a = q * .6283 + .1; d = np.array([np.cos(a), np.sin(a), .12]); dust.append(sysd(f'PSYS_ring{q}', 'smoke', d * 34 + r.normal(0, 1, (50, 3)) * [7, 7, 2.5] + [0, 0, 9], 130, (1.3, .4), (31, 10), (760, 320), 12, (.21, .175, .15), .58, 1.0, tuple(d), (.34, .2), fade=(.05, .8), scale=(.45, 2.3), once=.08))
    psys('fire_burst', [sysd('PSYS_billow', 'flame', B, 520, (.66, .2), (62, 18), (640, 280), 150, (1, 1, 1), .62, 1.0, fade=(.03, .62), scale=(.45, 1.5), once=.07),
                        sysd('PSYS_soot', 'smoke', B + [0, 0, 24], 420, (1.9, .5), (50, 16), (420, 200), 74, SOOT, .66, 1.0, fade=(.22, .7), scale=(.5, 2.0), once=.12),
                        sysd('PSYS_hot', 'streak', B, 2800, (.85, .35), (.75, .3), (560, 260), -520, HOTC, 1.0, 2.6, fade=(.02, .45), scale=(1, .3), once=.07),
                        sysd('PSYS_ember', 'mote', B, 700, (1.7, .5), (.14, .05), (240, 120), -36, HOTC, 1.0, 2.2, fade=(.04, .5), scale=(1, .3), once=.09)] + dust)
    # (Legendary) the ground goes on burning
    a = r.uniform(0, 6.283, 420); q = 185 * np.sqrt(r.random(420)); G = np.c_[q * np.cos(a), q * np.sin(a), r.uniform(4, 10, 420)]
    L = []
    for m, (n0, vs, sc) in enumerate(((34, .55, 1.15), (34, .72, 1.0), (30, .47, 1.25))):   # (three sets, each burning at its own pace, so it never moves as one)
        L.append(f'shape Fire{m} tex={FLAME} color=1,1,1,1 scale={sc} blend=add falloff=1 vscroll={vs} pulse={.31 + .11 * m},.72,1.12')
        for k in range(n0):
            a = r.uniform(0, 6.283); q = 178 * np.sqrt(r.random()); h = r.uniform(24, 62) * (1.15 - .55 * q / 178); t = np.linspace(0, 1, 13); ph = r.uniform(0, 6.28); C = np.c_[q * np.cos(a) + np.sin(t * 5 + ph) * 6 * t, q * np.sin(a) + np.cos(t * 4 + ph) * 6 * t, h * t - 2]
            tongue(L, C, h * .17 * np.interp(t, [0, .12, .35, .7, 1], [.55, .95, 1, .5, .02]), np.interp(t, [0, .1, .4, 1], [.15, .9, 1, 0]), r.random(), vs, .55, k + 50 * m, 10, .2)
    fx('fire_patch', L)
    graft('fire_patch', [sysd('PSYS_smk', 'smoke', G + [0, 0, 26], 16, (1.6, .4), (26, 8), (40, 16), 34, SOOT, .34, 1.0, (0, 0, 1), (.3, .2), (.3, .65), (.6, 1.9)), sysd('PSYS_em', 'mote', G, 34, (1.3, .5), (.11, .04), (60, 30), 26, HOTC, 1.0, 2.2, (0, 0, 1), (.5, .3), (.1, .5), (1, .3))])


# ------------------------------------------------------------------ Ice Lance
ICE = P_ + 'mage_ice.dds'; ICEC, ICEP = (.36, .66, 1.), (.80, .93, 1.)
def ice_tile():
    """ice seen into: deep blue, white fracture planes, frost at the breaks, fine bubbles"""
    import cv2
    from PIL import Image
    n = 1024; r = np.random.default_rng(77); yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    def noise(f, seed): a = np.random.default_rng(seed).normal(0, 1, (f, f)).astype(np.float32); a = np.tile(a, (3, 3)); a = cv2.resize(a, (3 * n, 3 * n), interpolation=cv2.INTER_CUBIC)[n:2 * n, n:2 * n]; return a / a.std()
    big = noise(5, 1) * .6 + noise(11, 2) * .4; P_t = r.uniform(0, n, (46, 2)); P_t = np.concatenate([P_t + [i * n, j * n] for i in (-1, 0, 1) for j in (-1, 0, 1)]); wx, wy = xx + noise(9, 3) * 22, yy + noise(9, 4) * 22
    d1 = np.full((n, n), 1e9, np.float32); d2 = d1.copy()
    for q in P_t: d = np.hypot((wx - q[0]) * 1.5, wy - q[1]); m = d < d1; d2 = np.where(m, d1, np.minimum(d2, d)); d1 = np.where(m, d, d1)
    e = d2 - d1; crack = np.exp(-e / 2.2) + .40 * np.exp(-e / 16) * (.5 + .5 * np.clip(noise(40, 5), -1, 1)); plane = np.clip(.5 + .5 * np.sin(d1 * .09 + big * 2), 0, 1) ** 3 * .25; bub = np.clip(noise(260, 6) - 2.4, 0, 1) * .9; frost = np.clip(noise(90, 7) * .5 + noise(230, 8) * .5 - .5, 0, 1) * np.exp(-e / 34) * .7
    v = np.clip(.20 + .10 * big + crack * .85 + plane + bub + frost, 0, 1.2)[..., None]; C = np.array([.030, .072, .118]) * (1 - np.clip(v, 0, 1)) + np.array([.24, .43, .58]) * np.clip(v, 0, 1) + np.array([.95, .80, .62]) * np.clip(v - .42, 0, 1)
    im = (np.clip(C, 0, 1) * 255).astype(np.uint8); Image.fromarray(im).save(V.WORK / 'mage_ice.png'); return im


def crystal(L, base, ax, ln, w, r, sides=6, tip=.30, blunt=False, node=None, light=(.25, .35, .9), k=1.):
    """one crystal: an uneven prism running to a point off its middle, every face its own light"""
    ax = np.array(ax, float); ax /= np.linalg.norm(ax); s1 = np.cross(ax, [.3, .9, .2]); s1 /= np.linalg.norm(s1); s2 = np.cross(ax, s1); base = np.array(base, float); A = np.sort(np.linspace(0, 2 * np.pi, sides, endpoint=False) + r.uniform(-.22, .22, sides)); rad = w * r.uniform(.78, 1.12, sides); ld = np.array(light) / np.linalg.norm(light)
    ring_ = lambda t, m, j=0.: np.array([base + ax * ln * (t + j * r.uniform(-1, 1)) + (s1 * np.cos(a) + s2 * np.sin(a)) * q * m for a, q in zip(A, rad)]); R0, R1, R2 = ring_(0, .72), ring_(.10, 1.), ring_(1 - tip, .80, .05); top = base + ax * ln + s1 * w * r.uniform(-.3, .3); b = sum(x.startswith('v ') for x in L[max([i for i, x in enumerate(L) if x.startswith('shape')]):]); u0 = r.random(2)
    F = []
    for i in range(sides): j = (i + 1) % sides; F += [(R0[i], R0[j], R1[j]), (R0[i], R1[j], R1[i]), (R1[i], R1[j], R2[j]), (R1[i], R2[j], R2[i]), (R2[i], R2[j], top)]
    for f in F:
        f = np.array(f); m = np.cross(f[1] - f[0], f[2] - f[0]); m /= np.linalg.norm(m) + 1e-9; mid = f.mean(0) - (base + ax * ((f.mean(0) - base) @ ax)); m *= np.sign(m @ mid + 1e-9); lt = k * (.24 + .80 * max(0, m @ ld) + 1.1 * max(0, m @ ld) ** 12 + .16 * max(0, m[2]))
        for v in f: h = (v - base) @ ax / ln; q = lt * (.72 + .55 * h); o = v - base; L += ['v %.3f %.3f %.3f %.4f %.4f %.3f %.3f %.3f 1' % (*v, u0[0] + (o @ s1 * .6 + o @ s2 * .8) / 70, u0[1] + (o @ ax) / 95, *np.clip([q * .92, q * .98, q * 1.05], 0, 1)), 'n %.3f %.3f %.3f' % tuple(m)]
        L.append(f't {b} {b + 1} {b + 2}'); b += 3


def shine(L, name, items, col, scale, node=None):
    """the light caught in the edges of crystals: a soft shell brightest at their rims"""
    L.append(f'shape {name} tex={WHITE} color={f2(col)},1 scale={scale} blend=add rim=1' + (f' parent={node}' if node else ''))
    for base, ax, ln, w in items: ax = np.array(ax, float) / np.linalg.norm(ax); t = np.linspace(0, 1, 8); C = np.array(base, float) + ax * (ln * 1.01 * t)[:, None]; tube(L, C, np.interp(t, [0, .1, .7, 1], [.75, 1.06, .86, .04]) * w, np.interp(t, [0, .15, 1], [.2, .7, 1]), lambda i_, q: (.5, .5), 12)


def frost(name, P, rate, life, size, sp, g, al=.5, once=None, d=None, spread=(3.1, .3), scale=(.4, 2.3), col=(.62, .78, .96)): return sysd(name, 'smoke', P, rate, life, size, sp, g, col, al, 1.0, d, spread, (.12, .62), scale, **({'once': once} if once else {}))


def icelance():
    ice_dds(); r = np.random.default_rng(12)
    L = [f'shape Lance tex={ICE} color=1,1,1,1 scale=1.35 blend=opaque']; it = [((0, -52, 0), (0, 1, 0), 118, 6.6)]
    crystal(L, *it[0], r, 6, .52, k=1.15)
    for k in range(9): a = k * 2.399; ax = np.array([np.cos(a) * .42, 1, np.sin(a) * .42]) * [1, 1, 1]; b = np.array([np.cos(a) * 4.2, -50 + 3.3 * k, np.sin(a) * 4.2]); c = (b, ax, r.uniform(20, 40), r.uniform(1.7, 3.1)); it.append(c); crystal(L, *c, r, 5, .5, k=1.1)
    for k in range(5): a = k * 1.257 + .4; c = (np.array([np.cos(a) * 3, -46, np.sin(a) * 3]), (np.cos(a) * .7, -1, np.sin(a) * .7), r.uniform(12, 24), r.uniform(1.6, 2.6)); it.append(c); crystal(L, *c, r, 5, .5)
    shine(L, 'Edge', it, ICEC, .55); L.append(f'shape Slip tex={V.WISP} color={f2(ICEC)},1 scale=1.1 blend=add falloff=1 vscroll=.35')   # (the air it tears: a thin cone of cold wrapped back off its point)
    for k in range(5): a0 = k * 1.257; t = np.linspace(0, 1, 26); a = a0 + 3.4 * t; R = 3 + 15 * t ** .7; tongue(L, np.c_[np.cos(a) * R, 62 - 190 * t, np.sin(a) * R], 2.7 * np.sin(np.pi * (.1 + .9 * t)) + .1, np.clip(t * 6, 0, 1) * (1 - t) ** .8 * .8, k * .2, .3, .4, k, 8, .3)
    fx('ice_lance', L); P = np.c_[r.normal(0, 4, 240), r.uniform(-60, 40, 240), r.normal(0, 4, 240)]
    graft('ice_lance', [frost('PSYS_trail', P, 44, (.50, .15), (7, 2.5), (120, 60), 0, .26, d=(0, -1, 0), spread=(.25, .2)), sysd('PSYS_snow', 'mote', P, 90, (.7, .25), (.11, .04), (160, 90), -50, ICEP, 1.0, 2.0, (0, -1, 0), (.5, .4), (.05, .5), (1, .4)), sysd('PSYS_chip', 'streak', P, 26, (.4, .15), (.32, .12), (260, 110), -220, ICEP, .9, 1.8, (0, -1, 0), (.5, .3), (.03, .5), (1, .3))])
    L = [f'shape Fan tex={ICE} color=1,1,1,1 scale=1.4 blend=opaque']; it = []
    for k in range(24): v = r.normal(0, 1, 3) * [1, .6, 1] + [0, .9, 0]; v /= np.linalg.norm(v); c = (v * r.uniform(3, 26), v + r.normal(0, .5, 3), r.uniform(4, 13), r.uniform(.5, 1.4)); it.append(c); crystal(L, *c, r, 4, .6, k=1.1)
    shine(L, 'Fan_edge', it, ICEC, .5); fx('ice_cast', L)
    L = []; core(L, 'Flash_core', ICEP, 74, 1.6); L.append(f'shape Needles tex={ICE} color=1,1,1,1 scale=1.6 blend=opaque'); it = []
    for k in range(30): v = r.normal(0, 1, 3); v[1] += .5; v /= np.linalg.norm(v); c = (v * r.uniform(6, 22), v, r.uniform(26, 74), r.uniform(1.1, 2.5)); it.append(c); crystal(L, *c, r, 4, .8, k=1.2)
    shine(L, 'Needle_edge', it, ICEC, .7); fx('ice_flash', L)
    # fourteen splinters thrown out of it (Gun::ThrowStones with ice in place of rock)
    L = []; [(L.append(f'shape Ice{k} tex={ICE} color=1,1,1,1 scale=1.45 blend=opaque parent=Deb{k}'), crystal(L, np.array(v := r.normal(0, 1, 3)) / np.linalg.norm(v) * -5, v, r.uniform(8, 21), r.uniform(1.6, 3.9), r, 5, .45, k=1.1)) for k in range(14)]; fx('ice_burst', L, [(f'Deb{k}', 0, 0, 0) for k in range(14)])
    # rime bristling out of the ground where it struck, leaning away from the blow
    for q in range(3):
        L = [f'shape Rime tex={ICE} color=1,1,1,1 scale=1.35 blend=opaque']; it = []
        for k in range(26): a = r.uniform(0, 6.283); d = 6 + 50 * r.random() ** .8; lean = .25 + d / 62; c = (np.array([np.cos(a) * d, np.sin(a) * d, -3]), (np.cos(a) * lean, np.sin(a) * lean + .35, 1), (1.25 - d / 70) * r.uniform(14, 40), r.uniform(1.7, 4.2)); it.append(c); crystal(L, *c, r, 6, .42)
        shine(L, 'Rime_edge', it, ICEC, .28); fx(f'ice_rime{q}', L)
    # (Legendary) frozen solid where it stands
    L = [f'shape Tomb tex={ICE} color=1,1,1,1 scale=1.35 blend=opaque']; it = []
    for k in range(38):   # (tall ones close in, up to its chest; short ones leaning out round their feet)
        a = k * 2.399; hi = k < 15; d = r.uniform(12, 18) if hi else r.uniform(20, 32); out = r.uniform(-.02, .13) if hi else r.uniform(.25, .8); c = (np.array([np.cos(a) * d, np.sin(a) * d * .8, -4]), (np.cos(a) * out, np.sin(a) * out, 1), r.uniform(66, 116) if hi else r.uniform(18, 52), r.uniform(5.2, 9.2) if hi else r.uniform(2.6, 6.)); it.append(c); crystal(L, *c, r, 6, .40)
    shine(L, 'Tomb_edge', it, ICEC, .30); fx('ice_tomb', L)
    B = r.normal(0, 1, (240, 3)); B = B / np.linalg.norm(B, axis=1, keepdims=True) * r.uniform(4, 16, (240, 1)); Z_ = np.c_[r.normal(0, 13, 300), r.normal(0, 10, 300), r.uniform(8, 118, 300)]
    psys('ice_hit', [frost('PSYS_puff', B, 190, (.6, .2), (17, 5), (260, 130), 0, .27, .06), sysd('PSYS_snow', 'mote', B, 2400, (1.1, .4), (.13, .05), (330, 200), -150, ICEP, 1.0, 2.0, fade=(.03, .5), scale=(1, .4), once=.06), sysd('PSYS_chip', 'streak', B, 1500, (.55, .2), (.45, .2), (560, 260), -520, ICEP, 1.0, 2.2, fade=(.02, .5), scale=(1, .3), once=.05)])
    psys('ice_shatter', [frost('PSYS_puff', Z_, 150, (.85, .3), (27, 9), (260, 130), -30, .26, .07), frost('PSYS_low', Z_ * [1, 1, .1], 110, (1.3, .4), (26, 8), (330, 130), -8, .24, .08, d=(0, 0, .15), spread=(1.5, .1)), sysd('PSYS_snow', 'mote', Z_, 5200, (1.6, .5), (.15, .06), (320, 190), -190, ICEP, 1.0, 2.0, fade=(.03, .5), scale=(1, .4), once=.07), sysd('PSYS_chip', 'streak', Z_, 2800, (.7, .25), (.6, .25), (620, 280), -560, ICEP, 1.0, 2.2, fade=(.02, .5), scale=(1, .3), once=.06)])
    psys('ice_chill', [frost('PSYS_cold', Z_ * [1, 1, .55], 16, (1.5, .4), (13, 4), (16, 8), -14, .30), sysd('PSYS_snow', 'mote', Z_, 26, (1.4, .4), (.10, .03), (14, 9), -24, ICEP, 1.0, 1.6, fade=(.2, .5), scale=(1, .5))])


def ice_dds(): NL.dds(ice_tile().astype(np.float32) / 255, V.FXT / 'mage_ice.dds')


# ------------------------------------------------------------------ Chain Lightning
BOLTC, BOLTP = (.24, .46, 1.), (.80, .90, 1.)
def jag(a, b, r, amp, n=5):
    """a lightning path: halved and thrown aside again and again, each time by less"""
    P = [np.array(a, float), np.array(b, float)]
    for _ in range(n):
        Q = [P[0]]
        for u, v in zip(P[:-1], P[1:]): L_ = np.linalg.norm(v - u); d = r.normal(0, 1, 3); ax = (v - u) / (L_ + 1e-6); d -= ax * (d @ ax); Q += [(u + v) / 2 + d * amp * L_, v]
        P = Q
    return np.array(P)


def zap(hot, glow, C, w, r, al=1., taper=True, sides=6):
    t = np.linspace(0, 1, len(C)); k = (1 - t) ** .75 if taper else np.interp(t, [0, .10, .45, .92, 1], [.16, .26, 1, 1, .5]); fl = r.uniform(.72, 1.25, len(C)); tube(hot, C, w * k * fl + .06, al * (.55 + .45 * k), lambda i_, q: (.5, .5), sides); tube(glow, C, w * (3.1 * k + .6), al * .85 * (.3 + .7 * k), lambda i_, q: (.5, .5), 10)


def chainlightning():
    r = np.random.default_rng(404)
    for v in range(6):      # (six bolts 256 long; one is struck, then another in its place, twenty times a second)
        hot, glow = [f'shape Hot tex={WHITE} color={f2(BOLTP)},1 scale=2.6 blend=add'], [f'shape Glow tex={WHITE} color={f2(BOLTC)},1 scale=.85 blend=add falloff=1']
        C = jag((0, 0, 0), (0, 256, 0), r, .092); C[:, [0, 2]] *= np.interp(C[:, 1], [0, 90, 200, 256], [.25, 1, 1, .4])[:, None]; zap(hot, glow, C, 1.25, r, 1., False); C2 = jag(C[6], C[26], r, .17, 4); zap(hot, glow, C2, .5, r, .8, False)
        for k in range(8):
            i = int(r.integers(2, 29)); d = r.normal(0, 1, 3); d[1] = abs(d[1]) + .35; d /= np.linalg.norm(d); nr = np.interp(C[i][1], [0, 110], [.35, 1]); e = C[i] + d * r.uniform(24, 62) * nr; F = jag(C[i], e, r, .16, 4); zap(hot, glow, F, r.uniform(.35, .62) * nr, r, .85)
            if k % 2: j = int(r.integers(4, 12)); d2 = d + r.normal(0, .8, 3); zap(hot, glow, jag(F[j], F[j] + d2 / np.linalg.norm(d2) * r.uniform(10, 24), r, .18, 3), .24, r, .7)
        fx(f'chain_bolt{v}', hot + glow)
    for v in range(4):      # (crawling over the struck one: arcs leaping from place to place on it, earthing at its feet)
        hot, glow = [f'shape Hot tex={WHITE} color={f2(BOLTP)},1 scale=2.6 blend=add'], [f'shape Glow tex={WHITE} color={f2(BOLTC)},1 scale=.9 blend=add falloff=1']
        body_ = lambda a, z: np.array([np.cos(a) * (9 + 7 * np.sin(np.clip(z / 118, 0, 1) * np.pi) ** .6), np.sin(a) * (8 + 5 * np.sin(np.clip(z / 118, 0, 1) * np.pi)), z])
        for k in range(12):
            a, z = r.uniform(0, 6.28), r.uniform(14, 112); a1, z1 = a + r.uniform(-1.3, 1.3), np.clip(z + r.uniform(-44, 44), 4, 120); A_, B_ = body_(a, z), body_(a1, z1); mid = body_((a + a1) / 2, (z + z1) / 2) * [1.45, 1.45, 1]; C = np.concatenate([jag(A_, mid, r, .20, 3), jag(mid, B_, r, .20, 3)[1:]]); zap(hot, glow, C, .55, r, .9)
        for k in range(6): a = r.uniform(0, 6.28); d = r.uniform(26, 74); zap(hot, glow, jag((np.cos(a) * 8, np.sin(a) * 8, r.uniform(4, 30)), (np.cos(a) * d, np.sin(a) * d, 1.5), r, .16, 4), .5, r, .85)
        fx(f'chain_crawl{v}', hot + glow)
    for v in range(3):      # (in the palm: a fist of short arcs)
        hot, glow = [f'shape Hot tex={WHITE} color={f2(BOLTP)},1 scale=2.4 blend=add'], [f'shape Glow tex={WHITE} color={f2(BOLTC)},1 scale=.9 blend=add falloff=1']
        for k in range(11): d = r.normal(0, 1, 3) + [0, .5, 0]; d /= np.linalg.norm(d); zap(hot, glow, jag((0, 0, 0), d * r.uniform(7, 19), r, .22, 3), .28, r, .9)
        fx(f'chain_palm{v}', hot + glow)
    L = []; core(L, 'Flash_core', BOLTP, 58, 1.5); V.star(L, 'Flash_arcs', BOLTC, 20, 40, 105, 9, r, 2.2); fx('chain_flash', L); V.ground('chain_ground', BOLTC, BOLTP, 92, 31)
    B = r.normal(0, 1, (240, 3)); B = B / np.linalg.norm(B, axis=1, keepdims=True) * r.uniform(3, 13, (240, 1)); Z_ = np.c_[r.normal(0, 9, 240), r.normal(0, 8, 240), r.uniform(20, 116, 240)]
    psys('chain_spark', [sysd('PSYS_spark', 'streak', B, 1300, (.5, .2), (.46, .2), (480, 230), -620, BOLTP, 1.0, 2.8, fade=(.02, .5), scale=(1, .3), once=.05), sysd('PSYS_mote', 'mote', B, 700, (.8, .3), (.12, .04), (210, 130), -120, BOLTC, 1.0, 2.6, fade=(.03, .5), scale=(1, .3), once=.05)])
    psys('chain_burn', [sysd('PSYS_smk', 'smoke', Z_, 26, (1.3, .4), (11, 4), (26, 12), 36, (.10, .10, .115), .42, 1.0, (0, 0, 1), (.5, .3), (.2, .65), (.5, 2.2)), sysd('PSYS_spit', 'streak', Z_, 60, (.45, .2), (.34, .14), (260, 130), -560, BOLTP, 1.0, 2.6, fade=(.02, .5), scale=(1, .3))])


# ------------------------------------------------------------------ the Sunbeam
SUNC, SUNP = (1., .50, .13), (1., .86, .58)
def sunbeam():
    r = np.random.default_rng(88); n = 40; t = np.linspace(0, 1, n); Y = 256 * t; O = np.zeros(n)
    for nm_, g, ga in (('sun_beam', O + 1, O + 1), ('sun_beam0', np.interp(t, [0, .04, .42, .85], [.10, .20, .72, 1]), np.interp(t, [0, .02, .30], [0, .35, 1]))):   # (the first length leaves the palm thin and faint, and swells to the full shaft: no edge anywhere)
        L = [f'shape Core tex={WHITE} color={f2(SUNP)},1 scale=2.5 blend=add falloff=1']; tube(L, np.c_[O, Y, O], (2.5 + .35 * np.sin(12.566 * t)) * g, np.sqrt(ga), lambda i_, q: (.5, .5), 12)
        L.append(f'shape Fire tex={FLAME} color=1,.86,.60,1 scale=1.25 blend=add falloff=1 vscroll=1.5'); tube(L, np.c_[O, Y, O], 6.6 * g, ga, lambda i_, q: (q * .5, -t[i_] * 2), 16, .22, 3)
        L.append(f'shape Veil tex={V.WISP} color={f2(SUNC)},1 scale=1.35 blend=add falloff=1 vscroll=1.0'); tube(L, np.c_[O, Y, O], 12.5 * g, ga * .85, lambda i_, q: (q * 2, -t[i_] * 2), 18, .18, 5)
        L.append(f'shape Rays tex={V.FIL} color={f2(SUNC)},1 scale=1.5 blend=add falloff=1 vscroll=1.25')   # (shafts of light wound round it, breaking away and coming back)
        for k in range(5): a = k * 1.2566 + 12.566 / 2 * t * (1 if k % 2 else -1); R = (9 + 3.4 * np.sin(6.283 * t * 2 + k * 2)) * g; tube(L, np.c_[np.cos(a) * R, Y, np.sin(a) * R], (.95 + .5 * np.sin(6.283 * t * 3 + k)) * (.4 + .6 * g), (.55 + .45 * np.sin(6.283 * t * 2 + k * 1.7)) * ga, lambda i_, q, k=k: (.2 * k + .1 * q, -t[i_] * 2), 8)
        fx(nm_, L); P = np.c_[r.normal(0, 5, 300), r.uniform(4, 252, 300), r.normal(0, 5, 300)]
        graft(nm_, [sysd('PSYS_mote', 'mote', P, 44, (.8, .3), (.12, .04), (46, 26), 18, SUNC, 1.0, 2.4, (0, 1, 0), (.9, .5), (.1, .5), (1, .3))])
    def blades(L, nm, m, r0, r1, w, up, sc):
        L.append(f'shape {nm} tex={FLAME} color=1,.88,.62,1 scale={sc} blend=add vscroll=.5')
        for k in range(m):
            v = r.normal(0, 1, 3) + up; v /= np.linalg.norm(v); ln = r.uniform(r0, r1); u = np.linspace(0, 1, 10)
            for q in range(2): sd = np.cross(v, r.normal(0, 1, 3)); sd /= np.linalg.norm(sd); ribbon(L, v * ln * u[:, None], np.tile(sd, (10, 1)), w * (1 - u) ** .8 + .05, np.clip(u * 9, 0, 1) * (1 - u) ** 1.1, lambda i_, p, c=r.random(): (c + .12 * p, -u[i_] * ln / 150), pw=.8)
    L = []; core(L, 'Palm_core', SUNP, 17, 1.6); blades(L, 'Palm_rays', 18, 9, 24, 1.7, np.array([0, .5, 0]), 1.5); fx('sun_palm', L)
    L = []; core(L, 'Hit_core', SUNP, 40, 1.8); blades(L, 'Hit_rays', 30, 26, 74, 5, np.array([0, -.35, .25]), 1.35)
    L.append(f'shape Lick tex={FLAME} color=1,.84,.55,1 scale=1.1 blend=add falloff=1 vscroll=.4')
    for k in range(14): a = k * 2.399; u = np.linspace(0, 1, 14); R = 5 + 36 * u ** .8 * r.uniform(.6, 1.1); aa = a + 1.3 * u; tongue(L, np.c_[np.cos(aa) * R, -10 * u - 3, np.sin(aa) * R + 16 * u * u], 4.8 * np.sin(np.pi * (.12 + .88 * u)) ** .8 + .06, np.clip(u * 7, 0, 1) * (1 - u) ** .6, r.random(), .4, .5, k, 9, .18)
    fx('sun_hit', L)
    V.ground('sun_scorch', (1., .46, .09), (1., .84, .50), 78, 55)
    L = []
    for m, (vs, sc) in enumerate(((.62, 1.05), (.80, .95))):
        L.append(f'shape Fire{m} tex={FLAME} color=1,.90,.66,1 scale={sc} blend=add falloff=1 vscroll={vs} pulse={.29 + .1 * m},.72,1.12')
        for k in range(15): a = r.uniform(0, 6.283); q = 58 * np.sqrt(r.random()); h = r.uniform(16, 42) * (1.1 - .5 * q / 58); u = np.linspace(0, 1, 12); ph = r.uniform(0, 6); tongue(L, np.c_[q * np.cos(a) + np.sin(u * 5 + ph) * 4 * u, q * np.sin(a) + np.cos(u * 4 + ph) * 4 * u, h * u - 2], h * .17 * np.interp(u, [0, .12, .35, .7, 1], [.55, .95, 1, .5, .02]), np.interp(u, [0, .1, .4, 1], [.15, .9, 1, 0]), r.random(), vs, .55, k + 40 * m, 9, .2)
    fx('sun_flames', L)
    B = r.normal(0, 1, (240, 3)); B = B / np.linalg.norm(B, axis=1, keepdims=True) * r.uniform(2, 11, (240, 1)); Z_ = np.c_[r.normal(0, 10, 240), r.normal(0, 8, 240), r.uniform(12, 116, 240)]
    psys('sun_spray', [sysd('PSYS_spray', 'streak', B, 210, (.65, .25), (.44, .18), (330, 170), -560, SUNC, 1.0, 2.6, (0, -.7, .7), (1.0, .4), (.02, .5), (1, .3)), sysd('PSYS_mote', 'mote', B, 90, (1.2, .4), (.14, .05), (110, 70), 20, SUNC, 1.0, 2.4, fade=(.04, .5), scale=(1, .3)), sysd('PSYS_smk', 'smoke', B, 16, (1.4, .4), (14, 5), (60, 30), 40, (.15, .12, .09), .34, 1.0, (0, 0, 1), (.7, .4), (.2, .65), (.5, 2.3))])
    psys('sun_burn', [sysd('PSYS_em', 'mote', Z_, 90, (1.3, .4), (.13, .05), (34, 20), 52, SUNC, 1.0, 2.4, (0, 0, 1), (.7, .5), (.05, .5), (1, .3)), sysd('PSYS_smk', 'smoke', Z_, 14, (1.4, .4), (12, 4), (24, 10), 34, (.12, .10, .085), .36, 1.0, (0, 0, 1), (.5, .3), (.2, .65), (.5, 2.2))])


# ------------------------------------------------------------------ Overcharge: two different spells, one in each hand, made one
ELEM = dict(fire=((1., .40, .09), (1., .82, .5), FLAME), frost=(ICEC, ICEP, V.WISP), arcane=(V.ARC, V.ARCP, V.FIL), void=(V.VIO, V.VPALE, V.WISP))
def overcharge():
    r = np.random.default_rng(66)
    for n, (c, pale, tx) in ELEM.items():
        col = '1,1,1' if tx == FLAME else f2(c); sc = 1.0 if tx == FLAME else 1.7
        # (in the palms) its strands drawn out of the hand (0,0,0) and wound into the knot 1 unit off along +y (stretched to where the knot is)
        L = [f'shape Draw tex={tx} color={col},1 scale={sc} blend=add falloff=1 vscroll=1.1']
        for k in range(5):
            t = np.linspace(0, 1, 40); a = k * 1.2566 + 7.5 * t; R = 9 * np.sin(np.pi * np.clip(t * .94 + .04, 0, 1)) ** .7 * r.uniform(.6, 1.2); C = np.c_[np.cos(a) * R, 100 * t, np.sin(a) * R]; tube(L, C, 1.9 * np.sin(np.pi * (.08 + .88 * t)) ** .6, np.clip(t * 6, 0, 1) * np.clip((1 - t) * 8, 0, 1), lambda i_, q, k=k: (.19 * k + .25 * q, -t[i_] * 1.3), 9, .4, k)
        A_, Gl = [f'shape Arc tex={WHITE} color={f2(pale)},1 scale=2.0 blend=add pulse=.17,.15,1.2'], [f'shape Arc_glow tex={WHITE} color={f2(c)},1 scale=.7 blend=add falloff=1 pulse=.17,.15,1.2']
        for k in range(4): e = np.array([r.normal(0, 4), r.uniform(40, 104), r.normal(0, 4)]); zap(A_, Gl, jag((r.normal(0, 3), r.uniform(0, 30), r.normal(0, 3)), e, r, .17, 4), .30, r, .9)
        L += A_ + Gl
        fx(f'over_draw_{n}', L)
        # (in flight) half of the double helix: its strands winding round the line of flight, torn thin behind
        L = [f'shape Helix tex={tx} color={col},1 scale={sc * 1.05} blend=add falloff=1 vscroll=.8']; TH = [f'shape Hot tex={WHITE} color={f2(pale)},1 scale=1.9 blend=add pulse=.13,.2,1.2']
        for k in range(4):
            t = np.linspace(0, 1, 60); a = (k - 1.5) * .34 + 11.5 * t; R = 15 * (1 - .55 * t) + 2.5 * np.sin(t * 9 + k); C = np.c_[np.cos(a) * R, 8 - 215 * t, np.sin(a) * R]; tube(L, C, 4.6 * (1 - t) ** .7 * np.clip(t * 9 + .15, 0, 1) + .1, np.clip(t * 9, 0, 1) * (1 - t) ** .7, lambda i_, q, k=k: (.21 * k + .28 * q, -t[i_] * 2.1), 10, .4, k)
            if k in (1, 2): q0 = jag(C[4 + 6 * k], C[34 + 5 * k], r, .15, 4); tube(TH, q0, .34 * np.linspace(1, .2, len(q0)), np.linspace(1, 0, len(q0)) ** .6, lambda i_, q: (.5, .5), 6)
        fx(f'over_helix_{n}', L + TH)
        # (the blow) its half of the shock: a torn wave of it thrown out in a standing wheel
        L = [f'shape Wheel tex={tx} color={col},1 scale={sc * .85} blend=add falloff=1 vscroll=.9']
        for k in range(34): a0 = r.uniform(0, 6.283); t = np.linspace(0, 1, 24); a = a0 + r.uniform(.5, 1.5) * t + .10 * np.sin(t * 9 + k); R = r.uniform(30, 95) + r.uniform(50, 125) * t; C = np.c_[np.cos(a) * R, r.uniform(-60, 60) * t, np.sin(a) * R]; tube(L, C, r.uniform(2.2, 6.5) * np.sin(np.pi * (.06 + .92 * t)) ** .8 + .1, np.clip(t * 4, 0, 1) * (1 - t) ** .9 * r.uniform(.4, .9), lambda i_, q, k=k: (.13 * k + .4 * q, -t[i_] * 1.2), 11, .5, k)
        fx(f'over_wheel_{n}', L)
    L = []; core(L, 'Knot_core', (1., .96, .9), 24, 1.7); fx('over_knot', L); L = []; core(L, 'Fuse_core', (1., .97, .92), 150, 1.6); fx('over_flash', L)
    B = r.normal(0, 1, (240, 3)); B = B / np.linalg.norm(B, axis=1, keepdims=True) * r.uniform(8, 40, (240, 1)) + [0, 0, 60]
    psys('over_steam', [sysd('PSYS_steam', 'smoke', B, 190, (1.4, .4), (38, 12), (460, 210), 60, (.60, .64, .70), .25, 1.0, fade=(.06, .7), scale=(.45, 2.3), once=.08)])   # (fire and frost together: a burst of steam)


# ------------------------------------------------------------------ the clips
def once(R, n, M, k=1.):
    import json; R.P.emit([dict(q, once=None, rate=q['rate'] * k * q['once'] / .02) for q in json.loads((R.G.W / f'{n}_psys.json').read_text())], M, 0, .02)
FIRE = np.array([1., .42, .12])
def reel_fireball():
    import doomshouts as D
    R = D.Run('fireball'); G = R.G; ball, cast, fl, bl, rg, gd, pt = (G.Model(n) for n in ('fire_ball', 'fire_cast', 'fire_flash', 'fire_bloom', 'fire_ring', 'fire_ground', 'fire_patch')); Z = [G.zombie(a, i + 1) for i, a in enumerate((35, 20, 50, 30))]
    st = [np.array(p, float) for p in ([0, 560, 0], [-135, 600, 0], [128, 640, 0], [-30, 720, 0])]; hand = np.array([24., 34, 96]); hit = st[0] + [0, -16, 72]; d = (hit - hand) / np.linalg.norm(hit - hand); SP = 1500.; T0 = .45; TH = T0 + np.linalg.norm(hit - hand) / SP
    for tier, cam, speed, cap in (('Base', 0, 1., 'full speed, your view'), ('Legendary - the ground burns 3 s', 0, 1., 'full speed, your view'), ('Legendary', 1, .35, 'slowed down, from the side')):
        sc = (G.Scene((-34, -74, 136), (16, 560, 76), 42), G.Scene((-560, 150, 170), (0, 520, 84), 42))[cam]; R.start(sc, 0., 7 + cam); leg = tier != 'Base'; s = dict(M=None)
        def step(t, dt):
            if R.at('c', T0 - .12): R.reel.snd('fire_cast_1' if cam or tier == 'Base' else 'fire_cast_2', 1.)
            if T0 <= t < TH: p = hand + d * SP * (t - T0); a = t * 9; s['M'] = G.trs(p, G.facing(d) @ np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]]) @ np.eye(3), .9 + .35 * min(1, (t - T0) / .12)); R.P.emit(ball.ps, s['M'], 0, dt, attach=lambda: s['M'])
            if R.at('f', T0): R.ev.append((t, .008, 9)); R.reel.snd('fire_fly', .7)
            if R.at('h', TH): R.P.b = [b for b in R.P.b if b[6]['name'] not in ('PSYS_burn', 'PSYS_soot', 'PSYS_spark')]; once(R, 'fire_burst', G.trs(hit * [1, 1, 0])); R.S.append(G.Stones(hit * [1, 1, 0], 330, 5)); R.ev += [(t, .050, 5)]; R.reel.snd('fire_blast_1' if cam or tier == 'Base' else 'fire_blast_2', 1.)
            if leg and TH + .1 < t < TH + 3.1: R.P.emit(pt.ps, G.trs(hit * [1, 1, 0]), 0, dt)
            if leg and R.at('p', TH + .25): R.reel.snd('fire_loop', .5, 0, 2.9)
        def draw(t, so, fx_, li, sh):
            a = t - TH; q = G.grown(t, T0 - .03, .22, .4, 1.15)
            if q: fx_.append((cast, G.trs(hand, G.facing(d), q[0]), t, q[1], None)); li.append((hand, FIRE * 5 * q[1]))
            if T0 <= t < TH: fx_.append((ball, s['M'], t, 1., None)); li.append((s['M'][:3, 3], FIRE * 5.5 * (.85 + .15 * np.sin(t * 60))))
            g0 = hit * [1, 1, 0]
            if a >= 0:
                q = G.grown(a, 0, .20, .30, 1.15)
                if q: fx_.append((fl, G.trs(hit, None, q[0]), t, q[1], None)); li.append((hit + [0, -60, 30], FIRE * 11 * q[1]))
                q = G.grown(a, 0, .62, .22, 1.12)
                if q: fx_.append((bl, G.trs(g0, None, q[0]), t, min(1, q[1] * 1.5) ** 1.2, None)); li.append((hit + [0, -40, 60], FIRE * 5 * q[1]))
                q = G.grown(a, .03, .55, .16, 1.10)
                if q: fx_.append((rg, G.trs(g0, G.rotz(.4), q[0]), t, min(1, q[1] * 1.8), None))
                e = 1 - (1 - np.clip(a / .13, 0, 1)) ** 3; end = 3.1 if leg else 1.5; c = np.clip((a - end) / .6, 0, 1); hot = max(np.exp(-a * 1.3), .55 if leg else 0)
                if c < 1: fx_.append((gd, G.trs(g0, None, (.05 + .95 * e) * (1 - c * c * .98)), t, hot * (1 - c), None)); li.append((g0 + [0, 0, 26], FIRE * (3.4 if leg else 2.) * hot * (1 - c) * (.85 + .15 * np.sin(t * 23) * np.sin(t * 13.7))))
            if leg and .1 < a < 3.7: b = min(1, (a - .1) / .3) * min(1, max(0, (3.7 - a) / .6)); fx_.append((pt, G.trs(g0) @ np.diag([1, 1, .05 + .95 * b, 1.]), t, b, None))
            for i, (z, p) in enumerate(zip(Z, st)):
                dd = p - hit; dd = dd if i else np.array([.1, 1, 0]); y, ln = R.wander(i, t); R.zed(so, sh, z, p + [y, 0, 0], np.pi + .2 * np.sin(i * 2.), TH + .015 * i, dd, (300, 210, 200, 150)[i], (330, 270, 280, 240)[i], ln, t)
                if a > .05: li.append((p + [0, -20, 60], FIRE * .7 * max(0, 1 - a / 2.2)))
        R.play(f'Fireball - {tier}', cap, speed, TH + ((3.6 if leg else 2.2) if speed == 1 else 1.05), step, draw)
    R.reel.end()


FROST = np.array([.34, .66, 1.])
def reel_icelance():
    import doomshouts as D
    R = D.Run('icelance'); G = R.G; R.stn = G.Model('ice_burst'); ln, cast, fl, tomb = (G.Model(n) for n in ('ice_lance', 'ice_cast', 'ice_flash', 'ice_tomb')); rm = [G.Model(f'ice_rime{q}') for q in range(3)]; Z = [G.zombie(a, i + 1) for i, a in enumerate((35, 20, 50, 30))]; ch = D.G_PS(R, 'ice_chill')
    st = [np.array(p, float) for p in ([0, 430, 0], [10, 600, 0], [-6, 780, 0], [120, 640, 0])]; hand = np.array([24., 34, 96]); aim = np.array([2., 900, 70]); d = (aim - hand) / np.linalg.norm(aim - hand); SP = 1750.
    def hits(T0): return [T0 + (st[i][1] - 14 - hand[1]) / d[1] / SP for i in range(3)]
    for tier, cam, speed, cap in (('Base', 0, 1., 'full speed, your view'), ('Legendary - frozen solid, the next hit shatters them', 0, 1., 'full speed, your view'), ('Legendary', 1, .35, 'slowed down, from the side')):
        sc = (G.Scene((-34, -74, 136), (12, 600, 76), 42), G.Scene((-600, 250, 170), (0, 580, 76), 46))[cam]; leg = tier != 'Base'; shots = [.45] + ([2.35] if leg else []); shots = shots if speed == 1 else [2.35]; R.start(sc, 0. if speed == 1 else 2.05, 7 + cam); s = dict(M=None); FZ = hits(.45)[2] + .12; BR = hits(2.35)
        def step(t, dt):
            for n, T0 in enumerate(shots):
                H = hits(T0); END = T0 + 960 / SP
                if R.at(('c', n), T0 - .10): R.reel.snd('ice_cast_1' if n == 0 else 'ice_cast_2', 1.)
                if R.at(('f', n), T0): R.ev.append((t, .008, 9))
                if T0 <= t < END: p = hand + d * SP * (t - T0); a = t * 7; s['M'] = G.trs(p, G.facing(d) @ np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]]), .75 + .45 * min(1, (t - T0) / .10)); R.P.emit(ln.ps, s['M'], 0, dt)
                for i in range(3):
                    if R.at(('h', n, i), H[i]):
                        q = st[i] + [0, -14, 74]; brk = leg and T0 > 2; R.ev.append((t, (.030, .022, .018)[i] * (1.7 if brk else 1), 7)); once(R, 'ice_shatter' if brk else 'ice_hit', G.trs(st[i] if brk else q, None if brk else G.facing(d))); R.S.append(G.Stones(q - [0, 0, 60] if not brk else st[i] + [0, 0, 40], 240 if not brk else 330, 3 + i + 10 * n)); (R.S.append(G.Stones(st[i] + [0, 0, 70], 260, 30 + i)) if brk else None)
                        R.reel.snd(('ice_shatter_1', 'ice_shatter_2')[i % 2] if brk else ('ice_hit_1', 'ice_hit_2')[i % 2], (1., .8, .65)[i])
            if leg and speed == 1 and R.at('fz', FZ): R.reel.snd('ice_freeze', .9)
            for i in range(3):
                if t > hits(.45)[i] and not (leg and t > BR[i]) and t < 4: R.P.emit(ch, G.trs(st[i]), 0, dt)
        def draw(t, so, fx_, li, sh):
            for n, T0 in enumerate(shots):
                H = hits(T0); q = G.grown(t, T0 - .02, .20, .5, 1.35)
                if q: fx_.append((cast, G.trs(hand, G.facing(d), q[0]), t, q[1], None)); li.append((hand, FROST * 3 * q[1]))
                if T0 <= t < T0 + 960 / SP and s['M'] is not None: fx_.append((ln, s['M'], t, 1., None)); li.append((s['M'][:3, 3], FROST * 3.))
                for i in range(3):
                    g = G.grown(t, H[i], .16, .35, 1.1 if n == 0 else 1.7)
                    if g: fx_.append((fl, G.trs(st[i] + [0, -14, 74], G.facing(d), g[0]), t, g[1], None)); li.append((st[i] + [0, -60, 80], FROST * 7 * g[1]))
            for i in range(3):
                h = hits(.45)[i]; a = t - h
                if a > 0: e = 1 - (1 - np.clip(a / .16, 0, 1)) ** 3; c = np.clip((t - (BR[i] if leg else h + 2.3)) / .4, 0, 1); (fx_.append((rm[i], G.trs(st[i] + [0, 6, -34 * (1 - e) - 60 * c], G.rotz(i * .4 - .2), 1.), t, 1., None)) if c < 1 else None)
            for i, (z, p) in enumerate(zip(Z, st)):
                y, lean = R.wander(i, t); yaw = np.pi + .2 * np.sin(i * 2.); h = hits(.45)[i] if i < 3 else 1e9
                if i == 3 or not leg:                                          # (struck: rocked back, then slow under the frost)
                    a = t - h; k = np.exp(-a * 3.5) * min(1, a * 22) if a > 0 else 0; R.zed(so, sh, z, p + [y, 26 * k + (9 * min(1, a * 4) if a > 0 else 0), 0], yaw, None, None, 0, 0, lean * (1 if a < 0 else .3) - .42 * k, t)
                elif t < BR[i]:
                    a = t - h; k = np.exp(-a * 3.5) * min(1, a * 22) if a > 0 else 0; fr = np.clip((t - FZ) / .22, 0, 1); R.zed(so, sh, z, p + [y * (1 - fr), 26 * k * (1 - fr), 0], yaw, None, None, 0, 0, lean * (1 - fr) - .42 * k, t)
                    if fr > 0: e = 1 - (1 - fr) ** 3; fx_.append((tomb, G.trs(p + [0, 0, -84 * (1 - e)], G.rotz(i * 1.9), .72 + .28 * e), t, 1. + 1.5 * np.exp(-(t - FZ) * 5), None)); li.append((p + [0, -46, 60], FROST * (.5 + 2.2 * np.exp(-(t - FZ) * 5))))
        R.play(f'Ice Lance - {tier}', cap, speed, (2.6 if not leg else 4.2) if speed == 1 else 3.4, step, draw)
    R.reel.end()


def along(G, a, b, w=1.):
    """a 256-long piece stretched from a to b"""
    a, b = np.array(a, float), np.array(b, float); d = b - a; n = np.linalg.norm(d); M = G.trs(a, G.facing(d / (n + 1e-6))); return M @ np.diag([w, n / 256, w, 1.])
SHOCK, SUNL = np.array([.36, .56, 1.]), np.array([1., .66, .26])


def reel_chain():
    import doomshouts as D
    R = D.Run('chain'); G = R.G; bo = [G.Model(f'chain_bolt{k}') for k in range(6)]; cr = [G.Model(f'chain_crawl{k}') for k in range(4)]; pa = [G.Model(f'chain_palm{k}') for k in range(3)]; fl, gd = G.Model('chain_flash'), G.Model('chain_ground'); Z = [G.zombie(a, i + 1) for i, a in enumerate((35, 20, 50, 30, 42))]; bn = D.G_PS(R, 'chain_burn')
    st = [np.array(p, float) for p in ([0, 430, 0], [-150, 520, 0], [120, 585, 0], [-60, 690, 0], [230, 720, 0])]; hand = np.array([24., 34, 96]); chest = lambda i, y=0: st[i] + [y, -8, 84]; T0 = .45
    for tier, cam, speed, cap in (('Base - arcs to 2 more', 0, 1., 'full speed, your view'), ('Legendary - arcs to 4', 0, 1., 'full speed, your view'), ('Legendary', 1, .35, 'slowed down, from the side')):
        leg = 'Leg' in tier; sc = (G.Scene((-34, -74, 136), (20, 600, 76), 44), G.Scene((-560, 40, 210), (10, 540, 70), 50))[cam]; R.start(sc, 0. if speed == 1 else .2, 7 + cam); links = [(0, 1), (0, 2)] + ([(1, 3), (2, 4)] if leg else []); born = {0: T0 + .03, 1: T0 + .11, 2: T0 + .15, 3: T0 + .24, 4: T0 + .28}; on = [0, 1, 2] + ([3, 4] if leg else []); OFF = T0 + (2.0 if speed == 1 else .62); die = {i: OFF - .30 + .05 * i for i in on} if speed == 1 else {}
        def step(t, dt):
            if R.at('c', T0): R.reel.snd('chain_strike_1' if not leg or cam else 'chain_strike_2', 1.); R.reel.snd('chain_loop', .62, .10, OFF - T0 - .05); R.ev.append((t, .030, 6))
            for i in on:
                if R.at(('h', i), born[i]): once(R, 'chain_spark', G.trs(chest(i))); R.ev.append((t, .014, 8)); (R.reel.snd(f'chain_arc_{i % 2 + 1}', .7 - .08 * i) if i else None)
                if born[i] < t < OFF: R.P.emit(bn, G.trs(st[i]), 0, dt); (once(R, 'chain_spark', G.trs(chest(i)), .22) if R.at(('p', i, int((t - born[i]) / .16)), 0) else None)
                if i in die and R.at(('d', i), die[i]): once(R, 'chain_spark', G.trs(chest(i)), 1.); R.reel.snd('chain_arc_1', .5)
            if T0 < t < OFF and R.at(('s', int((t - T0) / .35)), 0): R.ev.append((t, .010, 9))
        def draw(t, so, fx_, li, sh):
            k = int(t * 20); rr = np.random.default_rng(k); live = T0 <= t < OFF; pu = .72 + .5 * rr.random()
            q = G.grown(t, T0 - .16, .16, .3, 1.)
            if live or q: fx_.append((pa[k % 3], G.trs(hand, G.rotz(rr.uniform(0, 6))), t, pu if live else .7, None)); li.append((hand, SHOCK * 2 * pu))
            if live:
                fx_.append((bo[k % 6], along(G, hand, chest(0), 1.0 + .3 * rr.random()) @ roll(rr.uniform(0, 6.28)), t, pu, None)); li.append(((hand + chest(0)) / 2 + [0, 0, 20], SHOCK * 5 * pu))
                for n, (a, b) in enumerate(links):
                    if t > born[b]: fx_.append((bo[(k + 1 + 2 * n) % 6], along(G, chest(a), chest(b), .72) @ roll(rr.uniform(0, 6.28)), t, pu * .9, None))
            for i, (z, p) in enumerate(zip(Z, st)):
                y, lean = R.wander(i, t); yaw = np.pi - np.arctan2(p[0], p[1]) * .6; hit = i in on and t > born[i]; sz = hit and t < min(OFF, die.get(i, 9))
                if i in die and t > die[i]: R.zed(so, sh, z, p, yaw, die[i], p - hand + rr.normal(0, 0, 3), 90 + 20 * i, 210, 0, t)
                else: jt = np.random.default_rng(int(t * 30) * 7 + i); R.zed(so, sh, z, p + ([jt.normal(0, 1.5), jt.normal(0, 1.5), 0] if sz else [y, 0, 0]), yaw + (jt.normal(0, .07) if sz else 0), None, None, 0, 0, (-.16 + jt.normal(0, .06)) if sz else lean, t)
                if i in on:
                    a = t - born[i]
                    if sz: fx_.append((cr[(k + i) % 4], G.trs(p, G.rotz(rr.uniform(0, 6)), 1.), t, pu, None)); li.append((p + [0, -46, 88], SHOCK * 4.2 * pu))
                    g = G.grown(t, born[i], .16, .35, 1.1); (fx_.append((fl, G.trs(chest(i), None, g[0]), t, g[1], None)) if g else None)
                    if a > 0: fx_.append((gd, G.trs(p, G.rotz(i * 1.3), min(1, a * 9)), t, (.55 * pu if t < OFF else .55 * np.exp(-(t - OFF) * 2.4)), None))
        R.play(f'Chain Lightning - {tier}', cap, speed, OFF + (1.25 if speed == 1 else .35), step, draw)
    R.reel.end()
def roll(a): M = np.eye(4); c, s_ = np.cos(a), np.sin(a); M[0, 0], M[0, 2], M[2, 0], M[2, 2] = c, s_, -s_, c; return M


def reel_sunbeam():
    import doomshouts as D
    R = D.Run('sunbeam'); G = R.G; bm, bm0, pm, ht, sc_, fm = (G.Model(n) for n in ('sun_beam', 'sun_beam0', 'sun_palm', 'sun_hit', 'sun_scorch', 'sun_flames')); sp, bn = D.G_PS(R, 'sun_spray'), D.G_PS(R, 'sun_burn'); Z = [G.zombie(a, i + 1) for i, a in enumerate((35, 20, 50))]
    st = [np.array(p, float) for p in ([-135, 500, 0], [5, 520, 0], [140, 495, 0])]; hand = np.array([24., 34, 96]); T0, UP, DN = .55, .30, .30
    for tier, cam, speed, cap in (('Base', 0, 1., 'full speed, your view'), ('Legendary - scorches the ground where it ends', 0, 1., 'full speed, your view'), ('Legendary', 1, .35, 'slowed down, from the side')):
        leg = 'Leg' in tier; sc = (G.Scene((-34, -74, 136), (12, 560, 70), 44), G.Scene((-520, 60, 230), (0, 430, 60), 50))[cam]; R.start(sc, 0. if speed == 1 else 1.2, 7 + cam); OFF = T0 + 2.75; pat = []
        def aim(t): u = np.clip((t - T0 - .15) / 2.35, 0, 1); u = u * u * (3 - 2 * u); x = -175 + 360 * u; return np.array([x, 505 + 18 * np.sin(u * 3.14), 74.])
        hitT = [next(t for t in np.arange(T0, OFF, .01) if aim(t)[0] >= p[0] - 16) for p in st]
        def ends(t):      # (where the shaft runs to: into the one it is on, or past them into the ground)
            a = aim(t); on = next((i for i, p in enumerate(st) if hitT[i] <= t < hitT[i] + .42), None)
            if on is not None: return st[on] + [np.clip(a[0] - st[on][0], -9, 9), -12, 78], on
            d = a + [0, 0, -34] - hand; k = (hand[2] - 2) / -d[2]; return hand + d * k, None
        def reach(t): return 1 - (1 - np.clip((t - T0) / UP, 0, 1)) ** 2 if t < OFF else 1.
        def step(t, dt):
            if R.at('c', T0 - .28): R.reel.snd('sun_start', 1.); R.reel.snd('sun_loop', .72, .30, OFF - T0 + .15)
            if R.at('k', T0 + UP * .8): R.ev.append((t, .022, 6))
            if T0 + UP * .8 < t < OFF:
                e, on = ends(t); R.P.emit(sp, G.trs(e, G.facing((e - hand) / np.linalg.norm(e - hand))), 0, dt)
                if R.at(('s', int(t / .22)), 0): R.ev.append((t, .006, 9))
                if leg and on is None and R.at(('g', int(e[0] / 46)), 0): pat.append((t, e * [1, 1, 0])); R.reel.snd('fire_cast_2', .22)
            for i in range(3):
                if R.at(('h', i), hitT[i] + .30): R.reel.snd('sun_sear', .75); R.ev.append((t, .018, 8))
                if hitT[i] < t < hitT[i] + 2.2: R.P.emit(bn, G.trs(st[i] * 1. if t < hitT[i] + .34 else st[i] + [(i - 1) * 40, 90, -40]), 0, dt)
        def draw(t, so, fx_, li, sh):
            on = None; live = T0 <= t < OFF + DN; q = np.clip((t - T0 + .28) / .28, 0, 1) if t < T0 else 1 - np.clip((t - OFF - DN) / .15, 0, 1); fk = 1 + .10 * np.sin(t * 61) * np.sin(t * 37)
            if q > 0: fx_.append((pm, G.trs(hand, G.rotz(t * 1.3), .5 + .5 * q), t, q * fk * (1 if t < OFF else max(0, 1 - (t - OFF) / DN)), None)); li.append((hand, SUNL * 2.6 * q))
            if live:
                e, on = ends(min(t, OFF)); d = e - hand; a = np.clip((t - OFF) / DN, 0, 1); p0, p1 = hand + d * a, hand + d * reach(t); n = np.linalg.norm(p1 - p0); m = max(1, int(np.ceil(n / 256)))
                if n > 6: [fx_.append((bm if k or a > 0 else bm0, along(G, p0 + (p1 - p0) * k / m, p0 + (p1 - p0) * (k + 1) / m, (.55 + .45 * min(1, reach(t))) * fk), t, 1., None)) for k in range(m)]
                li.append(((p0 + p1) / 2 + [0, 0, 30], SUNL * 5)); 
                if t < OFF and reach(t) > .8: fx_.append((ht, G.trs(e, G.facing(d / np.linalg.norm(d)) @ roll(t * 2.2)[:3, :3], (.85 if on is not None else .62) * fk), t, 1., None)); li.append((e + [0, -40, 26], SUNL * 8))
            for t1, p in pat:
                b = min(1, (t - t1) / .22) * min(1, max(0, (t1 + 2.0 - t) / .4))
                if b > 0: fx_.append((sc_, G.trs(p, G.rotz(p[0]), .35 + .65 * min(1, (t - t1) / .12)), t, .7 * b, None)); fx_.append((fm, G.trs(p, G.rotz(p[0] * 2)) @ np.diag([1, 1, .05 + .95 * b, 1.]), t, b, None))
            [li.append((p + [0, -10, 40], SUNL * .9)) for t1, p in pat[::3] if t < t1 + 2]
            for i, (z, p) in enumerate(zip(Z, st)):
                y, lean = R.wander(i, t); h = hitT[i]; a = t - h; yaw = np.pi - np.arctan2(p[0], p[1]) * .6
                if a > .34: R.zed(so, sh, z, p + [0, 10, 0], yaw, h + .34, p - hand, 170, 190, 0, t)
                else: k = np.clip(a / .34, 0, 1); R.zed(so, sh, z, p + [y, 12 * k, 0], yaw, None, None, 0, 0, lean - .30 * k + (.03 * np.sin(t * 60) if 0 < a else 0), t)
        R.play(f'Sunbeam - {tier}', cap, speed, OFF + (1.4 if speed == 1 else -.4), step, draw)
    R.reel.end()


def reel_overcharge():
    """Fireball in one hand, Ice Lance in the other"""
    import doomshouts as D
    R = D.Run('overcharge'); G = R.G; g_ = lambda *n: [G.Model(x) for x in n]; dA, dB, hA, hB, wA, wB = g_('over_draw_fire', 'over_draw_frost', 'over_helix_fire', 'over_helix_frost', 'over_wheel_fire', 'over_wheel_frost'); kn, of_, ball, ln, fl, bl, rg, gd, ifl = g_('over_knot', 'over_flash', 'fire_ball', 'ice_lance', 'fire_flash', 'fire_bloom', 'fire_ring', 'fire_ground', 'ice_flash'); rm = g_('ice_rime0', 'ice_rime1', 'ice_rime2')
    Z = [G.zombie(a, i + 1) for i, a in enumerate((35, 20, 50, 30, 44, 26))]; st = [np.array(p, float) for p in ([0, 600, 0], [-150, 640, 0], [140, 660, 0], [-50, 770, 0], [95, 800, 0], [-230, 760, 0])]
    HL, HR = np.array([-26., 34, 94]), np.array([26., 34, 94]); KN = np.array([2., 66, 100]); hit = st[0] + [0, -16, 74]; d = (hit - KN) / np.linalg.norm(hit - KN); SP = 1500.; T0, TF = .40, 1.05; TH = TF + np.linalg.norm(hit - KN) / SP
    for cam, speed, cap in ((0, 1., 'Fireball + Ice Lance - full speed, your view'), (1, .35, 'slowed down, from the side')):
        sc = (G.Scene((0, -74, 138), (4, 600, 80), 46), G.Scene((-690, 190, 200), (0, 470, 90), 54))[cam]; R.start(sc, 0. if speed == 1 else .75, 9 + cam); s = dict(M=None)
        def step(t, dt):
            if R.at('c', T0): R.reel.snd('over_charge', 1.)
            if R.at('f', TF): R.reel.snd('over_loose', 1.); R.ev.append((t, .030, 7))
            if T0 < t < TF: R.sc and R.ev.append((t, .0016, 30))
            if TF <= t < TH:
                p = KN + d * SP * (t - TF); s['M'] = G.trs(p, G.facing(d)); a = t * 15
                for m, w in ((ball, 0.), (ln, np.pi)): o = G.facing(d) @ np.array([np.cos(a + w) * 13, 0, np.sin(a + w) * 13]); R.P.emit(m.ps, G.trs(p + o, G.facing(d), 1.), 0, dt * .8)
            if R.at('h', TH):
                g0 = hit * [1, 1, 0]; R.P.b = [b for b in R.P.b if b[6]['name'] not in ('PSYS_burn', 'PSYS_soot', 'PSYS_spark', 'PSYS_trail')]; once(R, 'fire_burst', G.trs(g0, None, 1.15), .8); once(R, 'ice_shatter', G.trs(g0, None, 1.3), .8); once(R, 'over_steam', G.trs(g0)); R.S += [G.Stones(g0, 360, 5), G.Stones(g0, 460, 6)]; R.ev += [(t, .070, 4)]; R.reel.snd('over_blast', 1.)
        def draw(t, so, fx_, li, sh):
            u = np.clip((t - T0) / (TF - T0), 0, 1); a = t - TH; rv = np.exp(-max(0, t - TF) * 12)
            if T0 - .1 < t < TF + .12:
                q = min(1, (t - T0 + .1) / .25) * (1 if t < TF else rv); k = KN - [0, 8 * np.sin(u * np.pi), 0]
                for m, h, c in ((dA, HL, FIRE), (dB, HR, FROST)): M = G.trs(h, G.facing((k - h) / np.linalg.norm(k - h))) @ np.diag([1, np.linalg.norm(k - h) / 100, 1, 1.]) @ roll(t * 7 * (1 if h[0] < 0 else -1)); fx_.append((m, M, t * (1 + 2 * u), q, None)); li.append((h, c * 3 * q))
                for m, w in ((ball, 0.), (ln, np.pi)): rr = 20 * (1 - u) ** .7 + 9; an = t * (9 + 16 * u) + w; o = np.array([np.cos(an) * rr, 0, np.sin(an) * rr]); (fx_.append((m, G.trs(k + o, G.facing(d), (.18 + .32 * u)), t, .9 * q, None)) if t < TF else None)
                fx_.append((kn, G.trs(k, G.rotz(t * 5), .2 + .8 * u ** 2), t, q * (.4 + u), None)); li.append((k, (FIRE + FROST) * 4 * u * q))
            if TF <= t < TH and s['M'] is not None:
                an = t * 15; gr = min(1, (t - TF) / .12)
                for m, hx, w in ((ball, hA, 0.), (ln, hB, np.pi)): o = np.array([np.cos(an + w) * 13, 0, np.sin(an + w) * 13]); fx_.append((m, s['M'] @ G.trs(o, None, .62 + .3 * gr), t, .9, None)); fx_.append((hx, s['M'] @ roll(-(an + w)) @ np.diag([1, .2 + .8 * gr, 1, 1.]), t, 1., None))
                li.append((s['M'][:3, 3], (FIRE + FROST) * 4.5))
            g0 = hit * [1, 1, 0]
            if a >= 0:
                for m, t0, life, b, e_, at, R_ in ((of_, 0, .14, 1.0, 1.4, hit, None), (fl, 0, .2, 1.4, 1., hit, None), (ifl, .01, .24, 2.1, 1.2, hit, G.facing(d)), (wA, .0, .34, 1.35, 1.1, hit, G.facing(d)), (wB, .04, .38, 1.5, 1.2, hit, G.facing(d) @ G.rotz(0)), (bl, .02, .66, 1.32, 1., g0, None), (rg, .05, .6, 1.38, 1., g0, None)):
                    q = G.grown(a, t0, life, .16, b)
                    if q: fx_.append((m, G.trs(at, R_, q[0]), t, min(1, q[1] * 1.5) ** 1.2 * e_, None))
                li.append((hit + [0, -80, 60], (FIRE * 14 + FROST * 9) * np.exp(-a * 6))); li.append((hit + [0, -40, 70], FIRE * 5 * max(0, 1 - a / .7)))
                e = 1 - (1 - np.clip(a / .13, 0, 1)) ** 3; c = np.clip((a - 1.7) / .5, 0, 1)
                if c < 1:
                    fx_.append((gd, G.trs(g0, None, (.05 + 1.2 * e) * (1 - c)), t, max(np.exp(-a * 1.2), .15) * (1 - c), None))
                    for k in range(7): an = k * .8976; rr = 205 * (1 + .1 * np.sin(k * 5)); f = 1 - (1 - np.clip((a - .05) / .18, 0, 1)) ** 3; (fx_.append((rm[k % 3], G.trs(g0 + [np.cos(an) * rr, np.sin(an) * rr, -44 * (1 - f) - 60 * c], G.rotz(an - np.pi / 2), 1.05), t, 1., None)) if f > 0 else None)
            for i, (z, p) in enumerate(zip(Z, st)):
                dd = p - hit; dd = dd if i else np.array([.1, 1, 0]); y, ln_ = R.wander(i, t); R.zed(so, sh, z, p + [y, 0, 0], np.pi - np.arctan2(p[0], p[1]) * .6, TH + .015 * i, dd, (330, 260, 250, 210, 200, 170)[i], (380, 330, 340, 300, 290, 240)[i], ln_, t)
        R.play('Overcharge - both hands\' spells made one', cap, speed, TH + (2.5 if speed == 1 else 1.0), step, draw)
    R.reel.end()


if __name__ == '__main__':
    if sys.argv[1] == 'reel': [globals()['reel_' + a]() for a in sys.argv[2:]]
    else: [globals()[a]() for a in sys.argv[1:]]
