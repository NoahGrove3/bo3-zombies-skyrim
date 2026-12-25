"""what was done to the risen: open wounds with depth (flesh, ribs, bone), torn cloth, old blood that ran; and the burnt one. All of it worked out in the
body's own space, so a wound under a tear lines up through cloth and skin. LOOKS[name] = [wound...]; a wound = a -> b, how wide, how deep, what shows"""
import numpy as np, cv2
from scipy.ndimage import map_coordinates
_g = {}
def noise(P, f, seed=0):
    if seed not in _g: _g[seed] = np.random.default_rng(900 + seed).random((48, 48, 48)).astype('f4')
    return map_coordinates(_g[seed], (P * f).T % 48, order=1, mode='grid-wrap') * 2 - 1
def fbm(P, f, seed=0, n=4): return sum(noise(P + 7.3 * i, f * 2.1 ** i, seed + i) * .55 ** i for i in range(n))
W = lambda a, b, r, d, kind='flesh', cloth=1.3, run=6., t=(1., .35): dict(a=np.array(a, float), b=np.array(b, float), r=r, d=d, kind=kind, cloth=cloth, run=run, t=t)
def claws(a, b, off, n=3, r=.55, d=.45, **k): a, b, off = map(np.array, (a, b, off)); return [W(a + off * i, b + off * i, r * (1 - .12 * abs(i - 1)), d, **k) for i in range(n)]
LOOKS = dict(
    none=[], torn=[*claws((-7, 9, 113), (5, 9.5, 101), (1.9, 0, 1.9), r=.8, d=.5, run=9), W((1.2, 8, 141.6), (4.2, 6.2, 140), .55, .25, run=5, cloth=0), W((26, 0, 92), (30, 6, 85), .8, .5, 'tendon', 0, 3), W((-3.9, 6.4, 134.6), (-4.6, 5., 131.8), .6, .3, run=2, cloth=0), *claws((-9.5, 4, 58), (-7, 7, 47), (2., .6, .3), n=3, r=.55, d=.35, run=7)],
    gutted=[W((5.2, 8, 108.5), (8.5, 6.5, 101.5), 4.6, 1.5, 'ribs', 1.22, 16, (1, .8)), W((-4.4, 5.4, 133.6), (-4.3, 5.2, 131.6), 1.35, .3, 'cheek', 0, 6, (1, .8)), W((-27.0, 1.2, 90.8), (-31, 7.6, 82.6), 2.2, 1.1, 'bone', 0, 2, (1, .7)), W((6.0, 1.0, 121.5), (9.5, -.5, 118.8), 1.9, .9, 'flesh', 1.25, 12, (1, .6)), W((2.6, 2.6, 144.6), (4.6, -1.5, 143.4), 1.9, .12, 'skull', 0, 7, (1, .7)), *claws((-8.5, 6, 86), (3, 9, 75), (1.2, 0, 2.6), r=.9, d=.5, run=8), W((10.5, 5, 57), (8.5, 6.5, 48), 1.5, .8, 'flesh', 1.25, 12)],
    mauled=[W((-7.0, 7.5, 106), (-3.5, 9, 97), 3.2, 1.1, 'ribs', 1.2, 14, (1, .6)), W((-3.2, 7.4, 139.8), (-4.9, 5.2, 135.2), 1.0, .4, 'flesh', 0, 6), W((27, 1.2, 90.8), (31, 7.6, 82.6), 1.8, .9, 'bone', 0, 2, (1, .6)), *claws((9, 7, 90), (-4, 9.5, 82), (.8, 0, -2.4), r=.8, d=.5, run=8), W((3.2, 7, 131.8), (4.8, 4.6, 129.6), 1.05, .4, 'flesh', 0, 5)])
LOOKS['ember'] = []; LOOKS['bloat'] = []
LOOKS['woman'] = [W((5.4, 3.2, 121.6), (3.2, 5.4, 116.4), 1.7, .75, 'tendon', 0, 9, (1, .6)), *claws((-9.5, 6.5, 109), (1.5, 9.4, 100), (1.6, 0, 2.0), r=.85, d=.5, run=12), W((26.8, 1.0, 88.8), (30.6, 7.2, 81.6), 1.7, .8, 'bone', 0, 2, (1, .6)), W((-4.2, 5.7, 134.0), (-4.5, 4.6, 131.2), 1.0, .3, 'cheek', 0, 5, (1, .7)), W((-24.6, -1., 93.), (-28.5, 3.2, 86.), .9, .45, 'flesh', 0, 4)]
def field(P, w, f=.55):
    """-> how far into the wound (1 at its heart, 0 at its lip, below 0 outside), along it"""
    ab = w['b'] - w['a']; t = np.clip((P - w['a']) @ ab / (ab @ ab), 0, 1); d = np.linalg.norm(P - (w['a'] + t[:, None] * ab), axis=1); r = w['r'] * (w['t'][0] * np.sin(np.pi * np.clip(t * .8 + .1, 0, 1)) ** .5 * (1 - t) + w['t'][1] * t + .25 * np.sin(np.pi * t)) + 1e-3
    return 1 - d / r * (1 + .30 * fbm(P, f / max(w['r'], .7) ** .4, 3, 3)), t
def dig(V, N, look):
    """the flesh gone: the body's own surface pushed in"""
    V = V.copy()
    for w in LOOKS[look]:
        s, _ = field(V, w); k = np.clip(s * 1.6, 0, 1); V -= (w['d'] * k * k * (3 - 2 * k))[:, None] * N
    return V
def near(P, look):
    if look == 'bloat': import enemyspecial as Z; return Z.opening(P) > -.16
    return np.any([np.linalg.norm(P - (w['a'] + w['b']) / 2, axis=1) < np.linalg.norm(w['b'] - w['a']) / 2 + 2.6 * w['r'] for w in LOOKS[look]] or [np.zeros(len(P), bool)], axis=0)
def mix(a, b, k): return a + (b - a) * k[:, None]
C_ = lambda *a: np.array(a, 'f4')      # (BGR)
DRY, WET, DEEP, FIB, FAT, BONE = C_(15, 19, 46), C_(20, 22, 92), C_(9, 9, 34), C_(52, 56, 142), C_(92, 132, 158), C_(120, 156, 176)
def blood(P, look, cloth):
    """old blood: soaked round each wound, run down from it -> 0..1"""
    o = np.zeros(len(P), 'f4'); u = P[:, 0] + .8 * P[:, 1]; n = fbm(P, .55, 11); th = np.abs(noise(np.c_[u * 1.0, np.zeros(len(P)), P[:, 2] * .05], 1.1, 5))
    for w in LOOKS[look]:
        s, t = field(P, w, .4); o = np.maximum(o, np.clip(1.15 + s * (.75 if cloth else 1.25) / 1. + .5 * n, 0, 1) ** 2 * (.95 if cloth else .8)); c = w['a'] + t[:, None] * (w['b'] - w['a']); dz = c[:, 2] - P[:, 2]; side = np.linalg.norm((P - c)[:, :2], axis=1); ln = w['run'] * (.35 + 1.1 * np.clip(noise(np.c_[u, u * 0, u * 0], .75, 9) + .4, 0, 1))
        o = np.maximum(o, np.clip(1.5 - side / (w['r'] * 1.1 + .4), 0, 1) * np.clip(dz * 2, 0, 1) * np.clip((ln - dz) / 1.6, 0, 1) * np.clip((.42 - th) * 5, 0, 1) * .95)
    if look in ('torn', 'gutted', 'mauled', 'woman'):      # round the mouth, down the chin, over the hands
        m = np.clip(1.25 - np.linalg.norm((P - [0, 8.3, 131.2]) / [3.0, 4.5, 2.6], axis=1) + .55 * n, 0, 1) * (P[:, 2] > 122); o = np.maximum(o, m * .85); hz = np.clip((84 - P[:, 2]) / 9 + .5 * n, 0, 1) * (np.abs(P[:, 0]) > 24); o = np.maximum(o, hz * (.75 if look not in ('torn', 'woman') else .5)); o = np.maximum(o, np.clip(1.2 - np.linalg.norm((P - [0, 9, 117]) / [6, 9, 7], axis=1) + .6 * n, 0, 1) * .7)
    return o
def dress(P, N, col, look, part):
    """on the paint of one part (points, their colour BGR): -> colour, height, gloss 0..1, kept 0..1"""
    n_ = len(P); h, gl, keep = np.zeros(n_, 'f4'), np.zeros(n_, 'f4'), np.ones(n_, 'f4'); cloth = part in ('tunic', 'trousers')
    if look == 'none' or part in ('eyes', 'hair', 'mouth') and look not in ('bloat', 'woman'): return col, h, gl, keep
    if look == 'ember': return burn(P, N, col, part)
    if look == 'bloat': import enemyspecial as Z; return Z.paint(P, N, col, part)
    if look == 'woman':
        import enemywoman as Y; col, h, gl, keep = Y.paint(P, N, col, part)
        if part == 'eyes': return col, h, gl, keep
    b = blood(P, look, cloth); fine = fbm(P, 2.2, 20)
    lum = col.mean(1, keepdims=True) / 255; bc = DRY * (.8 + 1.5 * lum) * (1 + .25 * fine[:, None]); edge = np.clip(1 - np.abs(b - .35) / .16, 0, 1); col = mix(col, bc, np.clip(b * 1.5 - .25, 0, .93)); col = col * (1 - .22 * edge * (b > .05))[:, None]; gl = np.maximum(gl, .35 * np.clip(b * 1.4 - .6, 0, 1) * (0 if cloth else 1)); h += .10 * b * (1 - cloth)
    for w in LOOKS[look]:
        if cloth:
            if not w['cloth']: continue
            s, t = field(P, {**w, 'r': w['r'] * w['cloth']}, .7); u = P[:, 0] * 1. + P[:, 1] * .83; th = np.random.default_rng(6).random(4096)[np.floor((u + P[:, 2] * .13) * 7.5).astype(int) % 4096]; keep = np.where(s > .02 + .30 * th ** 2, 0, keep); col = col * (1 - .35 * np.clip(1 + s * 6, 0, 1) * (s < .3))[:, None]; h += .5 * np.clip(1 - np.abs(s + .10) / .10, 0, 1); continue
        s, t = field(P, w); k = s > -.35
        if not k.any(): continue
        p, s_, t_ = P[k], s[k], t[k]; ax = (w['b'] - w['a']) / np.linalg.norm(w['b'] - w['a']); al = p @ ax; q = np.c_[(p - al[:, None] * ax) * 1.0, al * .16]; fib = fbm(np.c_[q[:, 0] + q[:, 3], q[:, 1], q[:, 2]], 3.2 / max(w['r'], .8) ** .5, 31, 4); f2 = fbm(p, 1.6, 40, 4)
        op = np.clip(s_ * 7, 0, 1); core = np.clip(s_ * 2.2 - .25, 0, 1); c = mix(mix(np.repeat(WET[None], len(p), 0), np.repeat(FIB[None], len(p), 0), np.clip(fib * .9 + .35, 0, 1)), np.repeat(DEEP[None], len(p), 0), np.clip(core * .75 - f2 * .5, 0, .9)); hh = -.55 * w['d'] * np.clip(s_ * 2, 0, 1) + .16 * fib * op; g = .85 * op
        fat = np.clip(1 - np.abs(s_ - .13) / .10 + .4 * f2, 0, 1) * op; c = mix(c, np.repeat(FAT[None], len(p), 0) * (.75 + .3 * f2[:, None]), fat * .55)
        if w['kind'] == 'ribs':
            rb = (p[:, 2] + .42 * np.abs(p[:, 0]) - .15 * p[:, 1] + .35 * noise(p, .35, 50)) / 3.1; d_ = np.abs(rb % 1 - .5) * 2; r_ = np.clip((.50 - d_) / .16, 0, 1) * np.clip(s_ * 4 - .75 - .8 * f2 * .5, 0, 1); rd = np.sqrt(np.clip(1 - (d_ / .5) ** 2, 0, 1)); c = mix(mix(c, np.repeat(DEEP[None] * .55, len(p), 0), np.clip((d_ - .55) * 3, 0, 1) * np.clip(s_ * 4 - 1, 0, 1)), BONE * (.45 + .55 * rd[:, None]) * (.86 + .22 * fbm(p, 3., 60)[:, None]), r_ * .93); c = mix(c, np.repeat(WET[None], len(p), 0), r_ * np.clip(f2 * 1.6 - .35, 0, .7)); hh += .95 * rd * r_; g = g * (1 - .4 * r_)
        if w['kind'] in ('bone', 'skull'):
            r_ = np.clip((s_ - (.34 if w['kind'] == 'bone' else .20)) * 7 - .9 * f2, 0, 1); c = mix(c, BONE * (.72 + .22 * fbm(np.c_[p[:, 0], p[:, 1], p[:, 2]], 2.5, 61)[:, None]), r_ * .95); cr = np.abs(noise(p, .9, 62)); c = c * (1 - .6 * r_ * np.clip((.045 - cr) / .045, 0, 1))[:, None]; hh += .45 * r_; g = g * (1 - .5 * r_)
        if w['kind'] in ('bone', 'tendon'): te = np.clip((np.abs(noise(np.c_[q[:, 0], q[:, 1], q[:, 2] * 1.0 + 9], 1.7, 63)) - .5) * 5, 0, 1) * np.clip(s_ * 4, 0, 1); c = mix(c, np.repeat(FAT[None] * 1.02, len(p), 0), te * .6); hh += .3 * te
        lip = np.clip(1 - np.abs(s_ + .06) / .09, 0, 1); c = mix(np.where(s_[:, None] > 0, c, col[k]), col[k] * [.62, .62, .9] + C_(6, 6, 18), lip * .75); hh += .34 * lip
        bruise = np.clip(1 + s_ / .35, 0, 1) * (s_ <= 0); base = col[k] * (1 - bruise[:, None] * C_(.30, .42, .22)); m = np.maximum(op, lip * .8)[:, None]; col[k] = base * (1 - m) + c * m; h[k] += hh * np.maximum(op, lip); gl[k] = np.maximum(gl[k], g * op)
        if w['kind'] == 'cheek': keep = np.where((s > .30 + .12 * fbm(P, 1.4, 70)) , 0, keep)
    return np.clip(col, 0, 255), h, gl, keep
def cracks(P, f=.30):
    """the seams of a cooling crust, in the round -> 1 on a seam"""
    q = P + 1.1 * np.c_[noise(P, .5, 80), noise(P, .5, 81), noise(P, .5, 82)]; g = np.floor(q * f).astype(int); H = np.random.default_rng(8).random((32, 32, 32, 3)).astype('f4'); d1 = np.full(len(P), 9., 'f4'); d2 = d1.copy()
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            for k in (-1, 0, 1):
                c = g + [i, j, k]; e = np.linalg.norm(q * f - c - H[c[:, 0] % 32, c[:, 1] % 32, c[:, 2] % 32], axis=1); d2 = np.minimum(d2, np.maximum(d1, e)); d1 = np.minimum(d1, e)
    return d2 - d1
HEAT = []
def burn(P, N, col, part):
    lum = (col.mean(1) / 255); cl = part in ('tunic', 'trousers'); e1, e2 = cracks(P, .34), cracks(P + 40, .95); f = fbm(P, .22, 90); f2 = fbm(P, 1.7, 91); hot = np.clip(.62 + 1.1 * f + (.35 if part == 'head' else 0) + .35 * np.clip((116 - np.abs(P[:, 2] - 108)) / 116, 0, 1), 0, 1.2) * (.35 if cl else 1)
    s1, s2 = np.exp(-(e1 / .060) ** 1.3), np.exp(-(e2 / .05) ** 1.4) * np.clip(hot * 1.2 - .4, 0, 1); heat = np.clip((s1 * 1.0 + s2 * .55) * hot + .22 * np.exp(-e1 / .16) * hot, 0, 1)
    ch = np.repeat(C_(17, 18, 20)[None], len(P), 0) * (.55 + 1.5 * lum[:, None]) * (1 + .5 * f2[:, None]); ash = np.clip(fbm(P, .9, 92) * 1.6 - .55 + .4 * N[:, 2], 0, 1); ch = mix(ch, np.repeat(C_(88, 90, 92)[None], len(P), 0) * (.6 + .5 * lum[:, None]), ash * .42); ch = mix(ch, np.repeat(C_(10, 22, 96)[None], len(P), 0), np.clip(1 - e1 / .20, 0, 1) * hot * .8)
    keep = np.ones(len(P), 'f4'); h = -.55 * s1 + .22 * f2 - .25 * s2 + .5 * np.clip(e1, 0, .3)
    if cl: hole = fbm(P, .16, 95) + .55 * fbm(P, .8, 96) + np.clip((80 - P[:, 2]) / 40, 0, .5) * (part == 'tunic') + np.clip((34 - P[:, 2]) / 22, 0, .6) * (part == 'trousers') + .25 * (np.abs(P[:, 0]) > 17); e = hole - .62; keep = (e < 0).astype('f4'); heat = np.maximum(heat, np.clip(1 + e / .055, 0, 1) * (e < 0) * .95); ch = ch * .8
    global LAST_HEAT; LAST_HEAT = heat; return np.clip(ch, 0, 255), h, .12 * (1 - ash) * (not cl), keep
def heatcol(t):
    k = np.array([0, .22, .45, .68, .86, 1.0]); C = np.array([[0, 0, 0], [.22, .018, .002], [.78, .13, .012], [1., .42, .06], [1., .70, .20], [1., .86, .5]]); return np.stack([np.interp(t, k, C[:, i]) for i in (2, 1, 0)], -1)
