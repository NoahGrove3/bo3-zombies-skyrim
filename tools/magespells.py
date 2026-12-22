"""(Noah, Dec 22, 14:27: "1. A") the Battle-mage's spells remade to the Doomcaller's standard - each keeps its idea, its damage and its cooldown; its look and its sound are
new, solid from every side, and hit with weight (tools/voidlook.py's kit).

  fireball   fx/fire_ball.nif     a lump of rock burning through its cracks, wrapped in flame torn back by its own speed, sparks and black smoke behind it
             fx/fire_cast.nif     the flame whipping off the palm as it goes
             fx/fire_flash, fire_bloom, fire_ring .nif, fire_burst (particles)   the blast: tongues of fire thrown up and out, a wave of it along the ground, rolling
                                  billows going to black smoke; the earth split and glowing (fire_ground), stone thrown
             fx/fire_patch.nif    (Legendary) the ground left burning 3 s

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


if __name__ == '__main__':
    if sys.argv[1] == 'reel': [globals()['reel_' + a]() for a in sys.argv[2:]]
    else: [globals()[a]() for a in sys.argv[1:]]
