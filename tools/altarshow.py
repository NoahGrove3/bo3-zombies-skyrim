"""(Noah, Dec 24, 00:05: cursed idle C "but make the lightning strike slower", freed idle B, discovery C, freeing C) what the Echo Altar's picked moments are made of, in the
altar's own frame. How they move is src/AltarShow.inl and src/Shops.cpp, number for number tools/altaropts.py (cC, fB, dC, rC).

  fx/altar_arc0-3      a forked bolt between a stone and the heart, 200 long, white with its light its own colour (green cursed)
  fx/altar_sky0-3      the bolt out of the sky, 760 long; altar_skyb0-3 the blue one that leaves the heart
  fx/altar_beam        a stone's blue light driven into the heart, two threads wound round it, 200 long
  fx/altar_runering    the ring burnt round the ground (48 lengths, each its own node Seg0-47); altar_ringhead the light that runs it, throwing sparks
  fx/altar_runes       the base's runes laid again as ten rings of light (Ring0-9) and six sectors (Sec0-5): the light that rolls out over it
  fx/altar_strike, altar_heartin, altar_rimdust, altar_blueburst, altar_bluerain, altar_beamhit, altar_arcspark   the sparks and the dust

    python3 tools/altarshow.py            the models        python3 tools/altarshow.py sound      the two sounds, baked as the clips had them"""
import math, sys
import numpy as np, cv2
from PIL import Image
import voidlook as V, magespells as MS
from voidlook import sysd, f2, tube, fx, psys, graft, WHITE, dds
ROOT = V.K.ROOT; GC, GP = (.16, .86, .28), (.72, 1., .78); BC, BP = (.10, .36, 1.), (.70, .84, 1.); DUST = (.27, .245, .22)


def bolts(name, ln, w, col, pale, seeds, amp, forks, sleeve=.85):
    for v, sd in enumerate(seeds):
        r = np.random.default_rng(sd); hot, glow = [f'shape Hot tex={WHITE} color={f2(pale)},1 scale=2.3 blend=add'], [f'shape Glow tex={WHITE} color={f2(col)},1 scale={sleeve} blend=add falloff=1']
        C = MS.jag((0, 0, 0), (0, ln, 0), r, amp, 6 if ln > 400 else 5); MS.zap(hot, glow, C, w, r, 1., False)
        for k in range(forks):
            i = int(r.integers(len(C) // 7, len(C) * 5 // 6)); d = r.normal(0, .6, 3) + [0, 1, 0]; d /= np.linalg.norm(d); F = MS.jag(C[i], C[i] + d * ln * r.uniform(.10, .26), r, .13, 4); MS.zap(hot, glow, F, w * r.uniform(.35, .55), r, .85)
            j = int(r.integers(4, 11)); d2 = d + r.normal(0, .8, 3); MS.zap(hot, glow, MS.jag(F[j], F[j] + d2 / np.linalg.norm(d2) * ln * r.uniform(.04, .09), r, .16, 3), w * .22, r, .7)
        fx(f'{name}{v}', hot + glow)


def beam():
    r = np.random.default_rng(5); u = np.linspace(0, 1, 60); y = u * 200; e = np.interp(u, [0, .03, .97, 1], [.4, 1, 1, .7]); o = u * 0
    core, thr, sl = [f'shape Core tex={WHITE} color={f2(BP)},1 scale=2.2 blend=add'], [f'shape Thread tex={WHITE} color={f2(BC)},1 scale=2.6 blend=add'], [f'shape Sleeve tex={V.WISP} color={f2(BC)},1 scale=1.5 blend=add falloff=1 vscroll=-0.35']
    wob = np.c_[np.sin(u * 20) * 1.1, y, np.cos(u * 23) * 1.1]; tube(core, wob, .55 * e, o + 1, lambda i, q: (.5, .5), 7); tube(sl, wob, 2.0 * e * (1 + .25 * np.sin(u * 40)), o + .9, lambda i, q: (q * 2, y[i] / 60), 12)
    for s in (0, math.pi): tube(thr, wob + np.c_[np.cos(u * 26 + s) * 2.6, o, np.sin(u * 26 + s) * 2.6], .42 * e, o + .95, lambda i, q: (.5, .5), 6)
    fx('altar_beam', core + thr + sl)


def runering():
    n = 48; hot, glow = [], []
    for k in range(n):
        a = np.linspace(k / n, (k + 1.04) / n, 5) * 2 * math.pi - math.pi / 2; q = np.random.default_rng(k).uniform(.8, 1.2)
        hot.append(f'shape Hot{k} tex={WHITE} color={f2(GP)},1 scale=1.5 blend=add parent=Seg{k}'); glow.append(f'shape Glow{k} tex={WHITE} color={f2(GC)},1 scale=1.6 blend=add falloff=1 parent=Seg{k}')
        for R, w in ((160, 1.9), (128, 1.3)): P = np.c_[np.cos(a) * R, np.sin(a) * R, a * 0]; tube(hot, P, a * 0 + w * .35 * q, a * 0 + .8, lambda i, u: (.5, .5), 5); tube(glow, P, a * 0 + w * 1.5 * q, a * 0 + 1, lambda i, u: (.5, .5), 8)
    # (each shape's own lines must follow its own header: laid out one after another)
    L, cur = [], None
    fx('altar_runering', hot + glow, [(f'Seg{k}', 0, 0, 0) for k in range(n)])
    L = []; V.star(L, 'Head_arcs', GC, 14, 7, 22, 1.6, np.random.default_rng(3), 2.6, [1, 1, .8]); V.core(L, 'Head_core', GP, 9, 1.8); fx('altar_ringhead', L)
    P = np.random.default_rng(4).normal(0, 6, (80, 3)); P[:, 2] = np.abs(P[:, 2]); graft('altar_ringhead', [sysd('PSYS_sp', 'streak', P, 260, (.6, .25), (.42, .16), (170, 80), -300, GP, 1.0, 2.0, (0, 0, 1), (.7, .3), fade=(.02, .5), scale=(1, .3)), sysd('PSYS_mo', 'mote', P, 160, (.9, .3), (.13, .04), (80, 40), -70, GC, 1.0, 2.2, (0, 0, 1), (.9, .4), fade=(.03, .5), scale=(1, .3))])


def runes():
    G = cv2.imread(str(ROOT / 'build/altaropt/altar_platform_g_2048.png'), 0).astype(np.float32) / 255; t = dds(np.clip((G - .17) / .83, 0, 1), V.FXT / 'altar_runes.dds')
    P, U, S, g = [np.zeros(3)], [np.zeros(2)], {}, None
    for l in open(ROOT / 'build/altaropt/shrine.obj'):
        q = l.split()
        if not q: continue
        if q[0] == 'v': P.append(np.array([float(x) for x in q[1:4]]))
        elif q[0] == 'vt': U.append(np.array([float(q[1]), 1 - float(q[2])]))
        elif q[0] == 'g': g = q[1]; S[g] = []
        elif q[0] == 'f' and g.startswith('plate'): S[g].append([[int(z or 0) for z in x.split('/')[:2]] for x in q[1:4]])
    P, U = np.array(P), np.array(U); T = []
    for k, z in (('plate_small:0', 1), ('plate_large:13', 0)):
        f = np.array(S[k]); p, u = P[f[:, :, 0]], U[f[:, :, 1]]; n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); m = n[:, 2] / (np.linalg.norm(n, axis=1) + 1e-9) > .9; Q = np.dstack([p[m], u[m]])
        while True:   # (cut fine, so a ring's edge is soft)
            e = np.linalg.norm(Q[:, [1, 2, 0], :2] - Q[:, :, :2], axis=2); big = e.max(1) > 9
            if not big.any(): break
            B = Q[big]; i = e[big].argmax(1); r = np.arange(len(B)); a, b, c = B[r, i], B[r, (i + 1) % 3], B[r, (i + 2) % 3]; h = (a + b) / 2; Q = np.concatenate([Q[~big], np.stack([a, h, c], 1), np.stack([h, b, c], 1)])
        T.append(Q if z else Q[np.hypot(*Q.mean(1)[:, :2].T) > 74])
    T = np.concatenate(T); T[:, :, 2] += .45; R = np.hypot(T[:, :, 0], T[:, :, 1]); A = np.arctan2(T[:, :, 1], T[:, :, 0]); L = []; pa = [math.atan2(y, x) for x, y in ((194, 0), (96.5, -168), (-96.6, -167.5), (-193.4, 0), (-96.6, 167.5), (97.6, 168))]
    def lay(name, w):
        m = w.max(1) > .004; L.append(f'shape {name} tex={t} color=1,1,1,1 scale=1.0 blend=add'); i = 0; key = {}
        for tr, wt in zip(T[m], w[m]):
            ix = []
            for v, a in zip(tr, wt):
                k = tuple(np.round(v, 3))
                if k not in key: key[k] = len(key); L.append('v %.3f %.3f %.3f %.5f %.5f 1 1 1 %.3f' % (*v, a))
                ix.append(key[k])
            L.append('t %d %d %d' % tuple(ix))
        print(name, m.sum(), 'triangles')
    for j in range(10): lay(f'Ring{j}', np.clip(1 - np.abs(R - (8 + 17 * j)) / 17, 0, 1))
    for k in range(6): d = np.abs((A - pa[k] + math.pi) % (2 * math.pi) - math.pi); lay(f'Sec{k}', np.exp(-(d / .628) ** 2) * (R > 74))
    fx('altar_runes', L)


def sparks():
    r = np.random.default_rng(12); ball = lambda n, s: r.normal(0, 1, (n, 3)) * s; ALL = dict(axis=(0, 0, 1), decl=(3.1, .3))
    def burst(tag, B, n, sp, hot, soft, life=(.8, .4), size=(.46, .2), grav=-300): return [sysd(f'PSYS_sp{tag}', 'streak', B, n * .4 / .05, life, size, sp, grav, hot, 1.0, 2.2, fade=(.02, .5), scale=(1, .3), once=.05, **ALL), sysd(f'PSYS_mo{tag}', 'mote', B, n * .6 / .05, (life[0] * 1.4, life[1]), (.14, .05), (sp[0] * .7, sp[1] * .7), grav * .3, soft, 1.0, 2.4, fade=(.03, .5), scale=(1, .3), once=.05, **ALL)]
    def fans(tag, R, n, sp, size, life, kit='smoke', col=DUST, al=.5, up=.2, grav=10, hot=1., once=.08, m=10):
        o = []
        for q in range(m): a = q * 2 * math.pi / m + .2; d = np.array([np.cos(a), np.sin(a), up]); P = d * [R, R, 0] + ball(40, [R * .22, R * .22, 2.5]) * 1. + [0, 0, 8]; o.append(sysd(f'PSYS_{tag}{q}', kit, P, n / m / once, life, size, sp, grav, col, al, hot, tuple(d / np.linalg.norm(d)), (.35, .2), fade=(.05, .8), scale=(.45, 2.2) if kit == 'smoke' else (1, .3), once=once))
        return o
    psys('altar_arcspark', burst('', ball(60, 3), 26, (150, 80), GP, GC, (.45, .2)))
    psys('altar_strike', burst('', ball(100, [9, 9, 4]), 190, (400, 190), GP, GC) + [sysd('PSYS_du', 'smoke', ball(60, [14, 14, 3]) + [0, 0, 6], 22 / .08, (1.3, .5), (34, 10), (110, 60), 14, DUST, .48, 1.0, (0, 0, 1), (.9, .3), fade=(.05, .8), scale=(.45, 2.), once=.08)])
    psys('altar_heartin', burst('', ball(120, 8), 260, (430, 200), GP, GC) + fans('rs', 60, 300, (440, 200), (.40, .16), (.9, .4), 'streak', GP, 1.0, .12, -170, 2.0, .06))
    psys('altar_surgein', burst('', ball(100, 8), 160, (400, 190), GP, GC, (.75, .3)) + fans('rs', 60, 190, (300, 140), (.36, .14), (.7, .3), 'streak', GP, 1.0, .12, -170, 2.0, .06))       # (the cursed idle's surge, Dec 24)
    psys('altar_surgedust', fans('du', 205, 54, (190, 70), (32, 11), (1.2, .4), al=.30))
    psys('altar_heartdust', fans('du', 205, 90, (190, 80), (40, 14), (1.4, .5), al=.36))
    psys('altar_rimdust', fans('du', 212, 60, (12, 8), (26, 9), (1.4, .5), al=.36, up=1.6, grav=8, once=1.6, m=12))
    psys('altar_blueburst', burst('', ball(160, 9), 620, (560, 270), BP, BC, (1.4, .7), (.42, .18), -70) + fans('rs', 100, 460, (440, 180), (.38, .15), (1.1, .4), 'streak', BP, 1.0, .12, -130, 2.0, .06))
    a, q = r.uniform(0, 6.283, 400), 330 * np.sqrt(r.random(400)); psys('altar_bluerain', [sysd('PSYS_rn', 'mote', np.c_[np.cos(a) * q, np.sin(a) * q, r.normal(330, 14, 400)], 75, (3.6, .5), (.14, .05), (70, 22), -4, BC, 1.0, 2.4, (0, 0, -1), (.16, .1), fade=(.08, .4), scale=(1, .6), once=3.6)])
    psys('altar_beamhit', [sysd('PSYS_bh', 'streak', ball(60, 4), 150, (.4, .15), (.40, .16), (230, 90), -120, BP, 1.0, 2.0, fade=(.02, .5), scale=(1, .3), **ALL)])
    psys('altar_beamin', burst('b', ball(60, 4), 70, (290, 120), BP, BC, (.5, .25)) + burst('g', ball(60, 4), 40, (250, 110), GP, GC, (.45, .2)))


def sound():
    import altaropts as A, wave, os
    os.chdir(ROOT)
    def bake(kind, dur, drop, out):
        [A.load.c.__setitem__(n, np.zeros(8)) for n in drop]
        a = A.audio(kind, 2, dur); A.load.c.clear(); a = np.tanh(a * 1.05) * .92; k = int(.9 * 44100); a[-k:] *= np.cos(np.linspace(0, math.pi / 2, k)); a[:300] *= np.linspace(0, 1, 300); a *= .89 / max(.89, np.abs(a).max())
        w = wave.open(str(ROOT / out), 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(44100); w.writeframes((a * 32767).astype('<i2').tobytes()); w.close(); print(out, round(len(a) / 44100, 2), 's peak', round(float(np.abs(a).max()), 2))
    (ROOT / 'assets/sound/v2/30_Dec24').mkdir(exist_ok=True)
    bake('discover', 8.4, ('cursed_a',), 'assets/sound/v2/30_Dec24/altar_rise_2.wav'); bake('freeing', 8.6, ('freed_a',), 'assets/sound/v2/30_Dec24/altar_freeing_2.wav')


if __name__ == '__main__':
    if sys.argv[1:] == ['sound']: sound()
    else:
        for f in sys.argv[1:] or ['arcs', 'beam', 'runering', 'runes', 'sparks']:
            if f == 'arcs': bolts('altar_arc', 200, .95, GC, GP, (21, 22, 23, 24), .095, 5); bolts('altar_sky', 760, 2.6, GC, GP, (31, 32, 33, 34), .085, 7); bolts('altar_skyb', 760, 3.4, BC, BP, (41, 42, 43, 44), .06, 7)
            else: globals()[f]()
