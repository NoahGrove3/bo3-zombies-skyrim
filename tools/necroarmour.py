"""The Necromancer Set (Noah, Dec 22: "3. B", its views "Yes looks good", tiers "like the others", bonuses "those are good"): references/necromancer/armor_*.png made the Doomcaller's way
(tools/doomarmour.py): blackened iron with burial knotwork, a torn violet shroud - hood, sash, strips, a tabard, a ragged cloak -, a collar of rib bones, a horned skull on the right shoulder,
layered hip plates, bracers, finger bones over the gloves, greaves with skulls. The bones are carved solid (tools/bonekit.py). No belt charms or straps.

    python3 tools/necroarmour.py bake | look [both] [close] | reel | gnd | textures | nif | cape"""
import sys, pathlib
import numpy as np, cv2
import doomarmour as D, bonekit as K
from doomarmour import I, loft, gnorm, rag, up, nmap, L_, arm_ring, body, sp
ROOT = D.ROOT; D.W = K.W = ROOT / 'build/necroarmour'; D.REF = ROOT / 'references/necromancer'; W = D.W
D.TXD = 'textures\\CurseOfAlduin\\armour\\necromancer\\'
D.CAL = CAL = {'front': (11.29, 512, 1465), 'side': (11.29, 515, 1462), 'back': (11.29, 508, 1455)}      # (px a unit, the middle, the ground; the side picture faces right: h = y - 2)
_v, _m = {}, {}
def bgmatte(n):
    if n not in _m:
        a = cv2.imread(str(D.REF / f'armor_{n}.png')).astype(np.float32); w = a.shape[1]; k = np.linspace(0, 1, w)[None, :, None]; bg = np.median(a[:, :50], axis=1)[:, None] * (1 - k) + np.median(a[:, -50:], axis=1)[:, None] * k
        q = cv2.morphologyEx((np.abs(a - cv2.GaussianBlur(bg.astype(np.float32), (0, 0), 6)).max(2) > 15).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)); q = cv2.copyMakeBorder(q, 1, 1, 1, 1, cv2.BORDER_CONSTANT, value=0); q[-1] = 0; f = q.copy(); cv2.floodFill(f, None, (0, 0), 2)
        _m[n] = cv2.GaussianBlur((f != 2)[1:-1, 1:-1].astype(np.float32), (0, 0), .6)
    return _m[n]
D.bgmatte = bgmatte
def rawmatte(n):
    """the same with the holes in the cloth left open"""
    k = 'raw' + n
    if k not in _m:
        a = cv2.imread(str(D.REF / f'armor_{n}.png')).astype(np.float32); w = a.shape[1]; q = np.linspace(0, 1, w)[None, :, None]; bg = np.median(a[:, :50], axis=1)[:, None] * (1 - q) + np.median(a[:, -50:], axis=1)[:, None] * q; bg = cv2.GaussianBlur(bg.astype(np.float32), (0, 0), 6); g = a.max(2) - a.min(2); m = ((np.abs(a - bg).max(2) > 22) & ~((g < 9) & (a.mean(2) > bg.mean(2) - 38))).astype(np.uint8)
        _m[k] = cv2.GaussianBlur(cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8)).astype(np.float32), (0, 0), .7)
    return _m[k]
box = lambda x0, x1, z0, z1: [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
# the knotwork that lights (Tier I), the trims that light at Legendary, by where they stand in each picture (h, z)
RUNE = dict(front=[box(-3.6, 3.4, 84.8, 95.8), box(-3.6, 3.6, 103.4, 109.4), box(-2.6, 3.0, 33.4, 77), box(8, 9.9, 94.4, 101.4), [(10, 106), (17.4, 104.4), (18.4, 107), (13, 111)], [(12.6, 104), (19, 101), (19.6, 103.6), (13, 105.6)], [(15.6, 99.4), (19.4, 96.4), (20, 100), (16, 100.4)], [(20.8, 86), (24, 84), (24.6, 73), (20.6, 76)], box(10.8, 16.6, 19.6, 27.6)],
            side=[box(5.4, 8.2, 86, 96.6), [(-10.6, 79.4), (-4.4, 79.4), (-3.4, 73.4), (-8, 72.6)], box(-7, -1.6, 17, 27.4), box(5.8, 9.8, 36, 77.6)],
            back=[[(-10.8, 105), (-18, 104), (-18, 107), (-13, 110.6)], [(-12, 100), (-19, 100), (-19, 103), (-12.6, 104.4)], [(-21, 86), (-24.4, 84), (-24.6, 74), (-20.6, 76)], box(-8.6, 8, 81, 82.6)])
TRIM = dict(front=[box(-11, 11, 84.4, 94), [(9.4, 105.4), (20.4, 102.4), (21.4, 93.6), (15, 97), (10.4, 101)], [(20.6, 82), (23, 88), (24.8, 82), (25.8, 70), (19.6, 71.4)], [(8.6, 78), (17.6, 54), (12, 57.4), (9.4, 70)], box(10.4, 17.4, 9, 40.6), box(-3.2, 3.4, 76.4, 83.4), box(6.6, 10.8, 101.4, 105.4)],
            side=[box(-3.6, 8.4, 84.4, 95), [(-12.8, 84), (-10.2, 90.4), (-3.4, 84.4), (-2.6, 71), (-8.4, 71)], [(-10.4, 73), (-.6, 60), (-10, 54.6)], box(-10.2, 1.8, 9.4, 42)],
            back=[[(-9.8, 112), (-20.8, 102.6), (-22, 93.6), (-13.6, 98.4), (-9.8, 104)], [(-20, 82), (-23.4, 88), (-25.4, 82), (-25.8, 70), (-19.6, 72)], box(-9.4, 8.8, 79.4, 84.6)])
def strokes(n, a, which):
    L = cv2.cvtColor(a, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255; ln = np.clip((cv2.GaussianBlur(L, (0, 0), 1.3) - cv2.GaussianBlur(L, (0, 0), 17) - .045) / .11, 0, 1); m = np.zeros(L.shape, np.uint8); s, cx, b = CAL[n]
    for q in which[n]: cv2.fillPoly(m, [np.array([((cx + h * s) * 4, (b - z * s) * 4) for h, z in q], np.int32)], 255)
    return ln * cv2.GaussianBlur(m, (0, 0), 4).astype(np.float32) / 255
def views():
    if _v: return _v
    for n in CAL:
        a = cv2.imread(str(W / f'{n}4.png')); d = np.load(W / f'{n}_depth.npy').astype(np.float32); hp = cv2.GaussianBlur(d, (0, 0), 1.3) - cv2.GaussianBlur(d, (0, 0), 13); r = strokes(n, a, RUNE); t = strokes(n, a, TRIM)
        _v[n] = dict(run=r, trm=np.clip(t - r, 0, 1), img=a.astype(np.float32) / 255, d=np.clip(hp, -.03, .03))
    return _v
D.views = views
DS = 2.                                                                      # (side picture h = y - DS)
clothmask = {}
def cloth_alpha():
    """what of the front picture is torn cloth hanging from the belt: violet and lit, or the tabard, not the dark between and behind -> mask at the picture's size"""
    if 'f' not in clothmask:
        a = cv2.GaussianBlur(cv2.imread(str(D.REF / 'armor_front.png')).astype(np.float32), (0, 0), .8); s, cx, b = CAL['front']; H, W_ = a.shape[:2]; z = (b - np.arange(H)[:, None]) / s; h = (np.arange(W_)[None] - cx) / s; v = np.minimum(a[..., 0], a[..., 2]) - a[..., 1]; L = a.mean(2)
        m = (v > 7.5) & (L > 47) & (np.abs(h) < 12.8) & (z < 79)
        m &= ~((h < -9.6) & (z < 50)) | (h > -9.2); tab = (np.abs(h - .3) < 3.3) & (z > 36.4) | ((np.abs(h - .3) < (z - 33.2) * 1.05) & (z <= 36.6) & (z > 33.2)); gz = 53 + 2.6 * np.sin(h * 5.1) * np.sin(h * 11.7 + 1) + 1.4 * np.sin(h * 23); grey = (np.abs(h - 6.8) < 2.4) & (z > gz) | ((np.abs(h) < 9) & (z > 70)); m = (m | tab | grey).astype(np.uint8)
        el = lambda k: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)); m = cv2.morphologyEx(cv2.morphologyEx(m, cv2.MORPH_CLOSE, el(9)), cv2.MORPH_OPEN, el(5)); n_, lab, st, _ = cv2.connectedComponentsWithStats(1 - m); m = (m | np.isin(lab, 1 + np.nonzero(st[1:, 4] < 70)[0])).astype(np.uint8); n_, lab, st, _ = cv2.connectedComponentsWithStats(m); keep = np.zeros(n_, bool); keep[1:] = st[1:, 4] > 500; f = keep[lab].astype(np.float32); f = cv2.GaussianBlur(cv2.resize(f, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC), (0, 0), 2.2); clothmask['f'] = cv2.resize(f, (W_, H), interpolation=cv2.INTER_AREA)
    return clothmask['f']
def purple_alpha():
    """the violet rag hanging under the left shoulder's plates"""
    if 'r' not in clothmask:
        a = cv2.GaussianBlur(cv2.imread(str(D.REF / 'armor_front.png')).astype(np.float32), (0, 0), .8); v = np.minimum(a[..., 0], a[..., 2]) - a[..., 1]; m = ((v > 8) & (a.mean(2) > 40)).astype(np.uint8); el = lambda k: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)); m = cv2.morphologyEx(cv2.morphologyEx(m, cv2.MORPH_CLOSE, el(9)), cv2.MORPH_OPEN, el(5)); clothmask['r'] = cv2.GaussianBlur(m.astype(np.float32), (0, 0), .7)
    return clothmask['r']
def pick(M, n, h, z): s, cx, b = CAL[n]; return cv2.remap(M, (cx + h * s).astype(np.float32), (b - z * s).astype(np.float32), 1, borderMode=cv2.BORDER_REPLICATE)

# ---------------------------------------------------------------- the shapes
SK = dict(o=(17.4, -5.2, 112.8), ax=(.80, .0, -.60), k=1.24)                   # (the skull's seat on the right shoulder)
def skullworld(V, d=False):
    x = np.array(SK['ax']); y = np.array([0, 1., 0]); z = np.cross(x, y); M = np.stack([x, y, z]); return V @ M if d else np.array(SK['o']) + V * SK['k'] @ M
HZ = [(134.3, 128.6), (130, 127), (126.8, 125.2), (122, 120.8), (118, 117.), (112, 110.6)]            # (the hood fits Skyrim's own head, a little taller than his picture's)
def hoodrows():
    z = np.concatenate([np.linspace(134.6, 126.6, 34), np.linspace(126.3, 111.6, 54)]); aw = I(z, (134.6, .5), (133.8, 2.1), (132.2, 4.3), (130, 5.7), (128, 6.6), (126, 7.2), (124, 7.7), (122, 8.3), (120, 8.8), (118, 9.2), (116, 9.4), (112, 9.6))
    HF = I(z, (134.6, 1.6), (133.6, 3.4), (132, 6.2), (130, 9.), (128, 11.2), (126.6, 12.5), (124, 11.4), (120, 9.8), (112, 8.6)); HB = I(z, (134.6, -.8), (133.6, -3.4), (132, -5.4), (130, -7.), (128, -8.2), (126, -8.8), (124, -9.2), (122, -9.7), (120, -10.2), (118, -10.4), (115, -10.2), (112, -10.4))
    rx = I(z, (126.6, 0), (126, 1.6), (124, 3.4), (122, 4.6), (120, 5.5), (118, 6.2), (116, 6.5), (114, 6.4), (112, 5.8)); ry = I(z, (126.6, 12.5), (126, 11.6), (124.8, 10.2), (123.4, 8.9), (122, 7.9), (120, 6.6), (118, 5.6), (116, 5.2), (114, 5.6), (112, 6.4)); return z, aw, HF, HB, rx, ry
_p = []
def ribs():
    """the collar: long bones standing round the neck, knuckles down on the cloth, tips leaning in and up"""
    o = []; r = np.random.default_rng(4); n = 20
    for i in range(n):
        t = -np.pi + (i + .5) / n * 2 * np.pi; f = np.cos(t); at_ = abs(t)
        if at_ < .30: continue                                                   # (open at the throat)
        sm = .60 if at_ < .52 else 1.                                            # (the two by the throat are short)
        ra, rf = 11.7, 10.2 if f > 0 else 12.8; zb = 105.4 + 3.6 * (1 - f) / 2 + 1.5 * abs(np.sin(t)); L = (7.0 + .5 * r.normal()) * sm; b = np.array([ra * np.sin(t), rf * f - .6, zb]); e = np.array([(ra - 1.6 * sm) * np.sin(t), (rf - 1.3 * sm) * f - .6, zb + L]); m = b + (e - b) * .55 + np.array([np.sin(t), f, 0]) * .75 * sm; b = b + np.array([np.sin(t), f, 0]) * -.2
        q = np.linspace(0, 1, 9)[:, None]; C = (1 - q) ** 2 * e + 2 * q * (1 - q) * m + q ** 2 * b; o.append(K.longbone(C, .58 * (.85 if sm < 1 else 1), .94 * (.82 if sm < 1 else 1), .42, side=(np.cos(t), -np.sin(t), 0)))
    return o
def pieces():
    if _p: return [dict(p) for p in _p]
    o = []
    def add(name, piece, P, size, masks, mir=False, tile='cloth', alpha=None, thick=0., relief=1., src=None, two=False, prim=None, warp=None, soft=None, out=None, par=None, quad=None):
        n = gnorm(P); w = np.array([0, 1., 0]) if name in ('buckle', 'brooch', 'strap', 'skirtf') else np.array([0, -1., 0]) if name == 'cloak' else (P - P.reshape(-1, 3).mean(0)) * [1, 1, 0]
        if (n * (w if out is None else out)).sum() < 0: P = P[:, ::-1]; par = None if par is None else par[:, ::-1]
        if alpha == 'rag': q0, q1 = quad; alpha = lambda _, __, X, par=par: pick(purple_alpha(), 'front', 11.2 + up(par, X.shape[1], X.shape[0])[..., 0] * 10.4, 101.4 - up(par, X.shape[1], X.shape[0])[..., 1] * 15.) > .5
        d = dict(name=name, piece=piece, P=P, size=size, masks=masks, mir=mir, tile=tile, alpha=alpha, thick=thick, relief=relief, src=src or piece, two=two, prim=prim, warp=warp or {}, shift=None, par=par, quad=quad); o.append(d)
        if soft: d['soft'] = soft
    B = lambda x0=-99, x1=99, z0=-99, z1=199: (lambda h, z: (h > x0) & (h < x1) & (z > z0) & (z < z1)); none = lambda h, z: np.zeros(np.broadcast(h, z).shape, bool); yes = B()
    sg = np.sign
    # --- the arms: sleeve, three plates a shoulder, bracer
    z = np.linspace(113, 73.2, 96); xc, yc, a, b = arm_ring(z, D.ARM_OUT, D.ARM_IN, D.ARM_HF, D.ARM_HB); k = I(z, (113, .92), (97, .93), (94.5, 1), (91.5, 1), (89.5, .9), (73, .86)); P = loft(z, xc, yc, a * k, b * k, b * k, 56, 1.); t = np.linspace(-np.pi, np.pi, 56)[None]
    P = P + gnorm(P) * ((.30 * np.sin(z[:, None] * 1.7 + 2.2 * np.sin(t)) + .16 * np.sin(z[:, None] * 3.3 + 3 * np.cos(t))) * np.clip((101 - z) / 5, 0, 1)[:, None] * np.clip((z - 87) / 4, 0, 1)[:, None])[..., None]      # (creased leather at the elbow)
    ax = lambda z, N=(D.ARM_OUT, D.ARM_IN, D.ARM_HF, D.ARM_HB): arm_ring(z, *N)
    def sw(h, z): xc, yc, a, b = ax(np.clip(z, 80, 113)); p = I(z, (99, 91.6), (93.5, 90.4), (86, 84.4), (80, 83.4)); c, w = I(p, (92, 16.6), (90, 17.), (88, 17.6), (84, 19.)), I(p, (92, 3.7), (88, 3.5), (84, 3.)); return sg(h) * (c + np.clip((np.abs(h) - xc) / a, -.9, .9) * w), p
    def ss(h, z): xc, yc, a, b = ax(np.clip(z, 80, 113)); p = I(z, (99, 90.4), (90, 88.4), (86, 86.8)); y = h + DS; return -7.6 + np.clip((y - yc) / b, -.8, .8) * 3.4, p
    add('sleeve', 'cuirass', P, (800, 750), dict(front=none, back=none, side=none), mir=True, tile='trouser', relief=.8, warp=dict(front=lambda h, z: (lambda q: (-q[0], q[1]))(sw(h, z)), side=ss))
    for i, (zt, rim, xt, xr, hf, hb, tf, tb, xc0) in enumerate([
        (113.6, [(-1.9, 105.4), (-1.2, 104.4), (0, 102.6), (1.0, 104.2), (1.9, 105.6)], 19.4, 23.0, 1.9, 17.7, 2.05, 1.8, 15.8),
        (106.5, [(-1.9, 100.4), (-1.2, 99.2), (0, 97.4), (1.2, 99.6), (1.9, 100.8)], 21.6, 24.5, 4.2, 17.4, 1.5, 1.5, 17.),
        (101.4, [(-1.9, 95.8), (-1.2, 94.6), (0, 92.6), (1.2, 94.8), (1.9, 96)], 22.4, 25.4, 5.8, 17.2, 1.25, 1.3, 17.8)]):
        t = np.linspace(-tb, tf, 57)[None]; v = np.linspace(0, 1, 30)[:, None]; zb = np.interp(t, *zip(*rim)); Z = zt + (zb - zt) * v; q = v ** (.55 if i == 0 else .8); sh = I(zb, *D.SHIFT); yf, yb = sh - hf, sh - hb; ym = (yf + yb) / 2; r = (yf - yb) / 2; lip = .6 * np.clip((v - .9) / .1, 0, 1) ** 2; A = (xt - xc0) + (xr - xt) * q; grow = I(v, (0, .80 if i else .60), (.35, .93), (1, 1.))
        P = np.dstack([xc0 + (A * grow + lip) * sp(np.cos(t), .9), ym + (r * grow + lip) * sp(np.sin(t), .9), np.broadcast_to(Z, (30, 57))])
        Q = [([(9.6, 105.95), (12.2, 105.65), (15.3, 104.05), (18.5, 104.15), (20.0, 103.45)], [(11.65, 112.4), (13.2, 110.4), (15.4, 108.6), (18, 106.9), (19.5, 104.7)]), ([(12.75, 102.2), (15.5, 100.85), (18.4, 100.75), (20.35, 98.9)], [(11.6, 104.9), (14.9, 103.45), (17.6, 103.7), (19.2, 102.6)]), ([(16.9, 97.2), (18.9, 96.65), (20.95, 94.7)], [(15.35, 100.1), (17.6, 99.9), (19.9, 98.4)])][i]
        add(f'plate{i + 1}', 'cuirass', P, (840, 480), dict(front=yes, back=none, side=none), mir=True, tile='steel', thick=.5, relief=.7, src='cuirass', par=np.dstack([np.broadcast_to(np.where(t > 0, 1 - t / tf, 1 + t / tb), (30, 57)), np.broadcast_to(v, (30, 57))]), quad=Q)
    z = np.linspace(91.6, 72.3, 100); xc, yc, a, b = arm_ring(z, D.VAM_OUT, D.VAM_IN, D.VAM_HF, D.VAM_HB); P = loft(z, xc, yc, a, b, b, 80, 1.); t = np.linspace(-np.pi, np.pi, 80); w = np.clip(1 - np.arange(100)[:, None] / 16, 0, 1); out_ = np.clip(1.45 - np.abs(t - 1.45), 0, 1.45) / 1.45; P[..., 2] += w * (.1 * out_ ** .7 - 5.0 * (1 - out_) ** .8)[None]
    lift = np.clip((out_ - .18) / .10, 0, 1)[None] * np.clip((np.arange(100)[:, None]) / 3., 0, 1) * np.clip((96 - np.arange(100)[:, None]) / 3., 0, 1); P = P + gnorm(P) * [1, 1, 0] * (.45 * lift)[..., None]             # (the plate stands off the leather under it)
    VX = lambda z: arm_ring(z, D.VAM_OUT, D.VAM_IN, D.VAM_HF, D.VAM_HB)
    def bz(z): return I(z, (92.8, 88.8), (89, 86.), (84, 81.6), (76, 74.6), (72.3, 71.2))
    def bf(h, z): xc, yc, a, b = VX(np.clip(z, 72.3, 91.6)); p = bz(z); o_, n_ = I(p, (88, 22.8), (85, 23.7), (80, 24.2), (75, 24.6), (71, 25.4)), I(p, (88, 21.4), (86, 19.2), (82, 16.2), (78, 17.2), (74, 18.8), (71, 19.6)); return sg(h) * ((o_ + n_) / 2 + np.clip((np.abs(h) - xc) / a, -1, 1) * (o_ - n_) / 2 * .96), p
    def bs(h, z): xc, yc, a, b = VX(np.clip(z, 72.3, 91.6)); p = bz(z) + 1.2 * np.clip((z - 80) / 10, 0, 1); f_, b_ = I(p, (90, -9.4), (86, -5.2), (84, -3.5), (76, -2.9), (71, -2.5)), I(p, (90, -10.8), (85, -12.5), (80, -11.4), (75, -9.4), (71, -8.1)); return (f_ + b_) / 2 + np.clip((h + DS - yc) / b, -1, 1) * (f_ - b_) / 2 * .95, p
    add('vambrace', 'gauntlets', P, (1300, 1500), dict(front=yes, back=yes, side=yes), mir=True, tile='trouser', thick=.35, relief=.9, prim='side', warp=dict(front=bf, back=lambda h, z: (lambda q: (q[0] * 1.0, q[1] + .2))(bf(h, z)), side=bs))
    z = np.linspace(103, 84.6, 60); t = np.linspace(.0, 2.1, 50)[None]; xc, yc, a, b = [q[:, None] for q in arm_ring(z, D.ARM_OUT, D.ARM_IN, D.ARM_HF, D.ARM_HB)]; off = .9 + .35 * np.sin(t * 9 + z[:, None] * .12); P = np.dstack([-(xc + (a + off) * np.sin(t)), yc + (b + off) * np.cos(t), np.broadcast_to(z[:, None], (60, 50))]); rg = lambda x, y, z: None
    par = np.dstack([np.broadcast_to(t / 2.1, (60, 50)), np.broadcast_to(np.linspace(0, 1, 60)[:, None], (60, 50))])
    add('rag', 'cuirass', P, (560, 640), dict(front=yes, back=none, side=none), alpha='rag', two=True, relief=1.2, src='cuirass', par=par, quad=([(11.2, 86.4), (21.6, 86.4)], [(11.2, 101.4), (21.6, 101.4)]))
    # --- the breastplate, the waist's cloth, the belt; the gorget
    z = np.linspace(110, 78.4, 104); a, f, bk = body(z); z = np.linspace(107, 78.4, 104); a, f, bk = body(z); nk = I(z, (107, .56), (104.5, .80), (102, .93), (98, .99), (88, .97), (78, 1)); P = loft(z, 0, 0, a * nk, f * I(z, (107, .74), (104, .93), (101, 1), (78, 1)), -bk * I(z, (107, .74), (102, 1), (78, 1)), 144, .88); wa = np.clip(np.minimum(z - 82.4, 85.2 - z) / .35, 0, 1); be = np.clip(np.minimum(z - 78.6, 82.6 - z) / .22, 0, 1); rimz = np.exp(-((z - 85.7) / .35) ** 2); th = np.linspace(-np.pi, np.pi, 144)
    P = P + gnorm(P) * [1, 1, 0] * (wa * .35 + be * .75 + rimz * .45)[:, None, None] + gnorm(P) * (wa[:, None] * .16 * np.sin(z[:, None] * 5.5 + 1.4 * np.sin(th * 3)[None]))[..., None]
    P[..., 1] += (.8 * np.exp(-(P[..., 0] / 1.1) ** 2) * np.clip((z[:, None] - 86) / 3, 0, 1) * np.clip((100 - z[:, None]) / 6, 0, 1)) * (P[..., 1] > 0)      # (the plate's keel)
    tw = lambda h, z: (h * I(z, (110, .80), (100, .86), (90, .905), (84, .93), (78, .955)), np.where(z > 85.2, z, np.where(z > 82.5, 82.7 + (z - 82.5) * .85, 78.2 + (z - 78.4) * 1.05)))
    ts = lambda h, z: ((h + DS) * .84 - 1.4, tw(h, z)[1] + np.where(z > 85.2, .4, 1.4))
    add('tunic', 'cuirass', P, (1500, 1150), dict(front=lambda h, z: (np.abs(h) < 10.2) & (z < 103.) & ~((h > 7.2) & (h < 10.6) & (z > 93.8)), back=lambda h, z: (np.abs(h) < 8.6) & (z < 85.6) & (z > 79.6), side=lambda h, z: (h > -2.8) & (h < 7.6) & (z < 98) & (z < 91 + h * 1.0)), tile='steel', relief=1.4, src='cuirass', warp=dict(front=tw, side=ts, back=lambda h, z: (h * .72, I(z, (78.4, 79.7), (82.6, 82.7), (85.2, 84.6), (90, 88)))))
    z = np.linspace(113.4, 100.6, 46); t = np.linspace(-1.5, 1.5, 74); rr = I(z, (113.4, 5.7), (111, 5.9), (108, 6.8), (104, 8.4), (100.6, 9.6)); fy = I(z, (113.4, 5.4), (111, 5.9), (108, 7.1), (104, 9.3), (100.6, 10.7)); P = np.dstack([rr[:, None] * np.sin(t)[None], -.8 + (fy + .8)[:, None] * np.cos(t)[None], np.repeat(z[:, None], 74, 1) - .9 * np.exp(-(t / .28) ** 2)[None] * np.clip((z[:, None] - 109) / 4, 0, 1)]); P[..., 1] += .35 * np.exp(-(P[..., 0] / .5) ** 2)
    gw = lambda h, z: (h * I(z, (113, .86), (104, .72)), 103.6 + (z - 100.6) * .625)
    add('gorget', 'cuirass', P, (700, 560), dict(front=lambda h, z: (np.abs(h) < I(z, (103.6, 1.6), (105, 3.2), (107, 4.2), (109, 4.4), (112, 4.2))), back=none, side=none), tile='steel', thick=.35, relief=1.5, src='mantle', warp=dict(front=gw))
    def disc(c, R, n, rings=16, nt=64, h=.7, dome=.0):
        n = np.array(n, float); n /= np.linalg.norm(n); x = np.cross((0, 0, 1), n); x /= np.linalg.norm(x); y = np.cross(n, x); r = np.linspace(0, 1, rings)[:, None]; t = np.linspace(-np.pi, np.pi, nt)[None]; e = np.where(r > .86, 1 - ((r - .86) / .14) ** 2, 1.) * h + dome * np.clip(1 - (r / .62) ** 2, 0, 1)
        return np.array(c) + (r * R * np.cos(t))[..., None] * x + (r * R * np.sin(t))[..., None] * y + e[..., None] * np.ones_like(t)[..., None] * n
    c2 = lambda cx, cz, px, pz, k: (lambda h, z: (px + (h - cx) * k, pz + (z - cz) * k))
    add('buckle', 'cuirass', disc((0, 11.9, 80.4), 3.35, (0, 1, 0), dome=.5), (560, 300), dict(front=yes, back=none, side=none), tile='steel', thick=1.3, relief=2.6, src='cuirass', warp=dict(front=c2(0, 80.4, .1, 80., .96)))
    add('hipdisc', 'cuirass', disc((11.9, 4.6, 80.3), 2.1, (.93, .37, 0), h=.45, dome=.25), (420, 240), dict(front=none, back=none, side=yes), mir=True, tile='steel', thick=1., relief=2.4, src='cuirass', warp=dict(side=lambda h, z: (7.75 + (h + DS - 4.6) * 1.15, 80.6 + (z - 80.3) * 1.28)), prim='side')
    # --- the shroud across the chest: a wrap of folded cloth from the brooch down under the right arm
    u = np.linspace(0, 1, 120); v = np.linspace(-1, 1, 34); hx = I(u, (0, 9.2), (.2, 5.), (.45, -1.5), (.7, -7.6), (.84, -10.6), (1, -11.6)); up_ = I(u, (0, 104.6), (.2, 104.2), (.45, 102.9), (.7, 101.6), (.84, 98.6), (1, 92.4)); lo_ = I(u, (0, 101.8), (.2, 99.4), (.45, 96.2), (.7, 91.4), (.84, 87.8), (1, 85.6)); sm = lambda q, s=7: cv2.GaussianBlur(q[None].astype(np.float32), (0, 0), s, borderType=cv2.BORDER_REPLICATE)[0].astype(float); up_, lo_ = sm(up_), sm(lo_)
    zz = (up_[None] + lo_[None]) / 2 + v[:, None] * (up_ - lo_)[None] / 2; ang = I(u, (0, -.92), (.2, -.46), (.45, .13), (.7, .80), (.84, 1.30), (1, 1.95)); ang = sm(ang); a_, f_, b_ = body(zz); a_ = a_ * I(zz, (110, .86), (104, .94), (98, .99), (88, .98)); s_, c_ = np.sin(ang)[None], np.cos(ang)[None]; bulge = 1.15 * np.clip(1 - np.abs(v) ** 3.2, 0, 1)[:, None] + .1; fo = np.clip(1 - v[:, None] ** 6, 0, 1) * (.34 * np.sin(v[:, None] * 10 + 1.8 * np.sin(u[None] * 5)) + .2 * np.sin(v[:, None] * 19 + 2.4 * np.cos(u[None] * 7)))
    X = -sp(s_, .88) * -1 * a_; Y = np.where(c_ > 0, f_, -b_) * sp(c_, .88); P = np.dstack([X, Y, zz]); nn = np.dstack([s_ * np.ones_like(zz), c_ * np.ones_like(zz) * 1.1, 0 * zz]); nn /= np.linalg.norm(nn, axis=2, keepdims=True); P = P + nn * (bulge + fo)[..., None]
    add('sash', 'hood', P, (1500, 500), dict(front=lambda h, z: h > -11.2, back=none, side=lambda h, z: (h > -3.2) & (h < 7.4) & (z > 90)), relief=1.7, two=True, src='mantle', warp=dict(front=lambda h, z: (h * I(z, (106, .80), (98, .86), (88, .92)), z), side=lambda h, z: ((h + DS) * .84 - 1.6, z + .3)))
    add('brooch', 'cuirass', disc((-9.4, 10.0, 103.6), 2.15, (-.34, 1, .10), dome=.3), (440, 240), dict(front=yes, back=none, side=none), tile='steel', thick=1.2, relief=2.4, src='cuirass', warp=dict(front=c2(9.4, 103.6, 8.75, 103.65, .97)))
    zt = np.linspace(102.2, 93.7, 44); x = np.linspace(-1, 1, 13)[None]; hw = I(zt, (102.2, .95), (95.4, .98), (93.7, .06))[:, None]; a_, f_, _ = body(zt); X = -9.3 + x * hw; P = np.dstack([X, f_[:, None] * (1 - (np.abs(X) / (a_[:, None] * 1.02)) ** 2.4) ** (1 / 2.4) + .55 - .12 * x ** 2, np.repeat(zt[:, None], 13, 1)])
    add('strap', 'cuirass', P, (170, 640), dict(front=yes, back=none, side=none), tile='steel', thick=.35, relief=1.5, src='cuirass', warp=dict(front=lambda h, z: (8.95 + (h - 9.3) * .94, z + .1)))
    # --- the cowl: the hood's cloth down over the collar and shoulders, under the bones; open at the throat in a V
    PRS = np.array([(7.4, 112.8), (8.2, 111.), (9.4, 109.2), (11.2, 107.8), (13.2, 107.), (15.2, 106.2), (16.6, 104.8)]); PRB = np.array([(9.6, 113.6), (10.2, 111.), (11.4, 108.6), (12.8, 106.4), (14., 103.8), (14.6, 101.), (14.8, 98.)]); PRF = np.array([(6.6, 111.4), (7.2, 109.8), (8.2, 108.), (9.3, 106.2), (10.3, 104.6), (11., 103.2), (11.4, 101.8)])
    q = np.linspace(0, 6, 60); C_ = lambda A: np.stack([sm(np.interp(q, np.arange(7), A[:, c]), 3) for c in (0, 1)], 1); s_, b_, f_ = map(C_, (PRS, PRB, PRF)); t0 = I(q, (0, .62), (1, .52), (2, .40), (3, .26), (4, .12), (4.6, .0), (6, 0)); w_ = np.linspace(0, 1, 170); t = t0[:, None] + (2 * np.pi - 2 * t0)[:, None] * w_[None]; cb, cf = np.clip(-np.cos(t), 0, 1) ** 1.2, np.clip(np.cos(t), 0, 1) ** 1.2; cs = 1 - cb - cf; mix = lambda c: s_[:, None, c] * cs + b_[:, None, c] * cb + f_[:, None, c] * cf; R_, Z_ = mix(0), mix(1)
    P = np.dstack([R_ * np.sin(t), R_ * np.cos(t) - .6, Z_]); P = P + gnorm(P) * np.where((gnorm(P) * [0, 0, 1]).sum() > 0, 1, -1) * ((.30 * np.sin(q[:, None] * 5.2 + 1.5 * np.cos(t * 2)) + .18 * np.sin(q[:, None] * 9 + 2 * np.sin(t * 3))) * np.clip(q / 1., 0, 1)[:, None])[..., None]
    def ak(_, __, P): n = P.shape[1]; q = np.linspace(0, 6, P.shape[0])[:, None]; return q < 5.7 - rag(n, .9, 12, n / 60)[None]
    add('cowl', 'hood', P, (1500, 500), dict(front=none, back=lambda h, z: (np.abs(h) < 9) & (z < 107.6) & (z > 96) & (z < 104.4 + np.abs(h) * .25), side=none), alpha=ak, relief=1.1, two=True, src='mantle', out=np.array([0, 0, 1.]), warp=dict(front=lambda h, z: (h * .86, z), back=lambda h, z: (h * .74, z - 1.)))
    for i, G in enumerate(ribs()): add(f'rib{i:02d}', 'bone', G, (200, 512), dict(front=none, back=none, side=none), tile='bone', relief=0., src='mantle', out=G - G.mean(1, keepdims=True))
    # --- the hood
    z, aw, HF, HB, rx, ry = hoodrows(); rows = []; nt = 112; yc = (HF + HB) / 2 * .4
    for q in range(len(z)):
        t = np.linspace(-np.pi, np.pi, 721); c, s_ = sp(np.cos(t), .95), sp(np.sin(t), .95); pt = np.stack([aw[q] * s_, yc[q] + np.where(c > 0, (HF[q] - yc[q]) * c, (yc[q] - HB[q]) * c)], 1)
        if z[q] < 126.5: side = pt[360:]; j = int(np.argmin(np.hypot(side[:, 0] - rx[q], (side[:, 1] - ry[q]) * .8))); arc = side[j:].copy(); w = np.clip(1 - np.arange(len(arc)) / 90, 0, 1)[:, None] ** 2; arc = arc + w * (np.array([rx[q], ry[q]]) - arc[0])
        else: arc = pt[360:].copy()
        d = np.r_[0, np.cumsum(np.hypot(*np.diff(arc, axis=0).T))]; g = np.linspace(0, d[-1], nt // 2); arc = np.stack([np.interp(g, d, arc[:, c]) for c in (0, 1)], 1); full = np.vstack([arc, (arc * [-1, 1])[::-1][1:]]); rows.append(np.c_[full, np.full(len(full), z[q])])
    P = np.array(rows)[:, ::-1]; n = gnorm(P); vv = np.linspace(0, 1, len(z))[:, None]; g = np.linspace(-1, 1, P.shape[1])[None]; P = P + n * (np.clip((vv - .1) * 3, 0, 1) * (.24 * np.sin(g * 9 + vv * 14) + .18 * np.sin(vv * 30 + 5 * np.abs(g))) * np.clip((1 - np.abs(g)) * 5, 0, 1))[..., None]
    def ah(_, __, P): m, n = P.shape[:2]; e = np.arange(n); d = np.minimum(e, n - 1 - e)[None]; r = rag(m, n * .013, 77, m / 40)[:, None]; return (d >= r) | (P[..., 2] > 126.9)
    hz = lambda z: I(z, *HZ); aw_ = lambda q, z=z, aw=aw: np.interp(q, z[::-1], aw[::-1]); hs = lambda q, z=z, HF=HF, HB=HB: (np.interp(q, z[::-1], HF[::-1]), np.interp(q, z[::-1], HB[::-1]))
    hw_ = lambda h, q: (h / aw_(q) * I(hz(q), (128.6, .6), (127.6, 2.4), (125, 4.9), (122, 6.), (118, 6.8), (114, 7.5), (110.6, 6.8)), hz(q))
    def hsd(h, q): f_, b_ = hs(q); p = hz(q); pf, pb = I(p, (128.4, 1.6), (126.6, 4.6), (124.6, 7.2), (122, 5.4), (118, 2.4), (114, .6), (110.6, 1.4)), I(p, (128.4, -2.4), (126.6, -5.4), (124.6, -6.8), (120, -8.2), (116, -8.6), (110.6, -7.6)); u = (h + DS - b_) / (f_ - b_); return pb + u * (pf - pb), p
    add('hood', 'hood', P, (1700, 960), dict(front=lambda h, z: (np.abs(h) < 7.2) & (np.abs(h) > I(z, (125.4, 0), (124, 1.6), (120, 3.9), (114, 5.4), (110, 5.6))) & (z > 112), back=lambda h, z: (z > 115.2), side=lambda h, z: (z > I(h, (-8, 118), (-4, 115.6), (0, 112.6))) & (h < I(z, (125, 7), (123, 5.4), (119, 2.4), (114, .4)))), alpha=ah, two=True, thick=.3, relief=1.1, src='hood', warp=dict(front=hw_, back=hw_, side=hsd))
    # --- the cloak, down the back from the shoulders to the heels, torn to strips
    z = np.linspace(110, 5.4, 160); u = np.linspace(-1, 1, 162); import shroudcloth as SC; hw = SC.halfw(z); bk = SC.backy(z); X = hw[:, None] * u[None]; Y = bk[:, None] + SC.wrap(z)[:, None] * np.abs(u[None]) ** 2.4
    fall = np.clip((100 - z) / 45, 0, 1)[:, None]; Y = Y + fall * (.62 * np.sin(u * 27 + 1.2 * np.sin(u * 9))[None] + .4 * np.sin(u * 49 + 2)[None]) * np.clip((1 - np.abs(u)) * 8, 0, 1)[None]
    PWB = lambda z: I(z, (110, 8.9), (104, 9.4), (99, 10.6), (94, 12.2), (88, 13.6), (80, 15.2), (70, 16.9), (60, 18.6), (50, 20.6), (40, 22.2), (30, 23.3), (20, 24.2), (9, 24.8))
    dd = cv2.GaussianBlur(np.load(W / 'back_depth.npy').astype(np.float32), (0, 0), 4); ph = u[None] * PWB(z)[:, None]; pz = np.repeat(z[:, None], 162, 1); Q = pick(dd, 'back', ph, np.minimum(pz, 107)); det = Q - cv2.GaussianBlur(Q, (0, 0), 20); Y = Y - np.clip(det, -.08, .08) * np.clip((1 - np.abs(u[None])) * 4, 0, 1) * I(z, (110, 0), (98, 8), (84, 22), (30, 28), (10, 14))[:, None]
    def cw(h, z): q = h / SC.halfw(z) * PWB(z); z = np.where(z > 97, 97 + (z - 97) * .69, z); return q, np.where((np.abs(q) < 9.2) & (z > 78.6) & (z < 85.2 - 2.6 * np.exp(-((q - .2) / 1.5) ** 2) + .6 * np.sin(q * 3.1) + .5 * np.sin(q * 7.7 + 1) + .35 * np.sin(q * 17)), 78.6 - (z - 78.6) * 1.1, z)   # (the belt drawn over it taken out: the folds under it carried up)
    def ac(_, __, P):
        h, zz = cw(P[..., 0], P[..., 2]); M = pick(rawmatte('back'), 'back', np.clip(h, -24.6, 24.6), zz) > .5; ah = np.abs(h); n = P.shape[1]; r = rag(n, 3.4, 3, n / 70)[None]; e = np.interp(ah, [0, 4, 8, 10.5, 12, 14, 16, 17.5, 19, 24.6], [5, 7, 9.5, 12.5, 17, 19.5, 19, 16.5, 12, 11]); arm = (zz < 90) & (zz > 60) & (ah > PWB(zz) * .985)
        return (M | (zz > 62)) & (zz > np.where(ah < 9, e - 1., e + 1.2) - r * np.where(ah < 9, .8, 1)) & ~arm
    add('cloak', 'cuirass', np.dstack([X, Y, pz]), (1900, 2150), dict(front=none, side=none, back=lambda h, z: (z < 106.4) & ~((np.abs(h) > 9.4) & (np.abs(h) < 19) & (z < 13))), alpha=ac, two=True, relief=.9, src='cape', warp=dict(back=cw)); o[-1]['every'] = True
    # --- the front: strips and the tabard from the belt
    z = np.linspace(79.2, 11, 132); u = np.linspace(-1, 1, 138); hw, fy = SC.fhalf(z), SC.fronty(z); X = hw[:, None] * u[None]; Y = fy[:, None] - SC.fwrap(z)[:, None] * np.abs(u[None]) ** 2.2; fw = lambda h, z: (h / SC.fhalf(z) * I(z, (80, 11.4), (60, 12.2), (40, 12.6), (11, 12.8)), z - .6); ph, pz = fw(-X, np.repeat(z[:, None], 138, 1)); fall = np.clip((78 - z) / 30, 0, 1)[:, None]; tab = np.clip((3.6 - np.abs(ph - .3)) * 3, 0, 1) * np.clip((pz - 33) / 1.5, 0, 1)
    Y = Y + fall * (.42 * np.sin(ph * 2.3 + 1.) + .25 * np.sin(ph * 4.7)) * (1 - tab) + .55 * tab
    def af(_, __, P): h, zz = fw(-P[..., 0], P[..., 2]); return (pick(cloth_alpha(), 'front', h, zz) > .5) | (zz > 77.4)
    add('skirtf', 'cuirass', np.dstack([X, Y, np.repeat(z[:, None], 138, 1)]), (1300, 1750), dict(front=lambda h, z: (z < 77.2), back=none, side=none), alpha=af, two=True, relief=1.3, src='skirt', warp=dict(front=fw)); o[-1]['every'] = True
    # --- the hips: a torn grey underskirt round the sides, four plates over it
    z = np.linspace(80, 43, 60)
    for sd in (1,):
        t = np.linspace(.62, 2.55, 74); P = np.dstack([I(z, (80, 12.2), (70, 14.6), (60, 16.6), (43, 18.4))[:, None] * np.sin(t)[None], I(z, (80, 10.4), (60, 12.4), (43, 13))[:, None] * np.cos(t)[None] - 1., np.repeat(z[:, None], 74, 1)]); P = P + gnorm(P) * (np.clip((80 - z) / 20, 0, 1)[:, None] * (.45 * np.sin(t * 19)[None] + .25 * np.sin(t * 31 + 1)[None]))[..., None]
        def au(_, __, P): n = P.shape[1]; q = np.linspace(0, 1, n); return P[..., 2] > (51.5 - 4.5 * np.sin(q * np.pi) - rag(n, 5.2, 31, n / 14))[None]
        add('hipcloth', 'cuirass', P, (760, 640), dict(front=none, back=none, side=none), mir=True, tile='ragged', alpha=au, two=True, relief=1.4, src='skirt', warp=dict(side=lambda h, z: (-5.4 + (h + 3.) * .42, 50.4 + np.abs(((z - 43) % 11) - 5.5))))
        for i, (z0, z1, r0, r1) in enumerate([(79.4, 71.4, 12.6, 15.0), (75., 65.4, 13.5, 16.6), (69.4, 59.6, 14.8, 18.0), (63.6, 53.2, 16.1, 19.6)]):
            t = np.linspace(.70 + .045 * i, 2.42 - .03 * i, 58)[None]; v = np.linspace(0, 1, 26)[:, None]; m = (t - t.min()) / np.ptp(t); drop = 2.9 * np.abs(m - .42) ** 1.3 * 2 - 1.7 * np.exp(-((m - .42) / .10) ** 2); zb = z1 + drop * .9; Z = z0 + (zb - z0) * v; lip = .5 * np.clip((v - .88) / .12, 0, 1) ** 2; R = r0 + (r1 - r0) * v ** 1.15 + lip + .25 * np.sin(v * np.pi)
            P = np.dstack([R * np.sin(t), (R * .80) * np.cos(t) - 1.2, np.broadcast_to(Z, (26, 58))]); Q = [([(10, 76.2), (12.2, 73.95), (14.7, 70.9)], [(9.45, 77.8), (11.4, 77.), (13.2, 75.)]), ([(10.55, 70.6), (13.2, 68.45), (16.3, 62.8)], [(9.95, 73.6), (12.4, 72.7), (14.8, 69.4)]), ([(12.45, 64.4), (14.8, 62.45), (16.5, 59.7)], [(11.15, 69.3), (13.2, 67.7), (15.3, 65.4)]), ([(13.75, 58.6), (15.4, 57.35), (17.1, 55.0)], [(12.7, 63.4), (14.4, 61.9), (16.1, 60.2)])][i]
            add(f'tasset{i + 1}', 'cuirass', P, (800, 360), dict(front=yes, back=none, side=none), mir=True, tile='steel', thick=.5, relief=.8, src='skirtp', par=np.dstack([np.broadcast_to(1 - np.abs(m - .45) / np.where(m < .45, .45, .55), (26, 58)), np.broadcast_to(v, (26, 58))]), quad=Q)
    # --- the legs, the boots and greaves
    z = np.linspace(80, 9, 98); P = loft(z, I(z, (80, 5.6), (69, 7.4), (50, 11), (45, 12), (40, 12.2), (30, 13.4), (17, 14.6), (9, 15.2)), I(z, (80, 0), (69, -.6), (50, -.6), (40, -3.4), (30, -5.6), (17, -6.8)), I(z, (80, 6), (69, 7.4), (55, 7), (48, 6.6), (45, 6.2), (42, 5.6), (38, 4.6), (30, 4.3), (17, 3.2)), I(z, (80, 7), (69, 7.8), (50, 7.6), (45, 7.2), (40, 6.4), (30, 5), (17, 3.6)), I(z, (80, 8), (69, 8.6), (50, 7.8), (40, 7.2), (30, 6), (17, 3.8)), 56, 1.)
    tr = lambda q, a, L: a + np.abs(((q - a) % (2 * L)) - L) * -1 + L
    add('legs', 'cuirass', P, (700, 850), dict(front=none, back=none, side=none), mir=True, tile='trouser', relief=1.6, src='legs', warp=dict(side=lambda h, z: (np.clip(h * .5 - 1., -4.6, 1.), tr(z, 42.6, 9.4))))
    z = np.linspace(41.4, 8.4, 128); o_, n_ = I(z, *D.LEG_OUT), I(z, *D.LEG_IN); y0 = I(z, (41, 3.2), (30, 1.2), (20, .2), (8, 0)); yf, yb = y0 - I(z, *D.LEG_HF), y0 - I(z, *D.LEG_HB); zf = np.linspace(8.1, 0, 34); z2 = np.r_[z, zf]; full = lambda q, *t: np.r_[q, I(zf, *t)]
    A = full((o_ - n_) / 2, (8.4, 4.05), (6, 4.2), (4.2, 4.6), (3.6, 4.7), (3.4, 5.1), (0, 5.2)); C = full((o_ + n_) / 2, (8.4, 15.6), (6, 16), (3, 16.4), (0, 16.5)); F_ = full(yf, (8.4, .8), (7, 3.4), (6, 5.8), (5, 7.7), (4, 8.5), (3.4, 8.6), (3.2, 9.1), (0, 9)); B_ = full(yb, (8.4, -11), (5, -11.4), (4.2, -11.4), (4, -11.8), (0, -11.8)); S = full(np.zeros_like(z), (8.4, .02), (6, .14), (3, .2), (0, .2)); yc = np.r_[(yf + yb) / 2, I(zf, (8.4, -5), (4, -2.6), (0, -2))]
    P = loft(z2, C, yc, A, F_ - yc, yc - B_, 96, .94, S); t = np.linspace(-np.pi, np.pi, 96); w = np.clip(1 - np.arange(len(z2))[:, None] / 22, 0, 1); a_ = np.abs(t - .1); P[..., 2] += w * I(a_, (0, 0), (.9, -1.2), (1.4, -2.4), (4, -3.2))[None]
    lx = lambda z: ((I(z, *D.LEG_OUT) + I(z, *D.LEG_IN)) / 2, (I(z, *D.LEG_OUT) - I(z, *D.LEG_IN)) / 2)
    def gf(h, z):                                                                  # (the cloth hides the greave's inner side in his picture: mirrored about its ridge)
        c, a = lx(np.maximum(z, 9)); p = I(z, (0, .3), (9, 9.6), (20, 20), (30, 29.6), (41, 40.2)); u = np.clip((np.abs(h) - c) / a, -.97, .97); hc = I(p, (10, 14.), (20, 13.4), (30, 13.4), (40, 13)); w_ = I(p, (10, 3.1), (20, 3.05), (30, 3.4), (40, 2.6)); leg = hc + np.where(p > 14, np.abs(u), u) * w_; ft = 15.2 + (np.abs(h) - 15.8) * .98; k = np.clip((z - 8.6) / 1.6, 0, 1); return sg(h) * (leg * k + ft * (1 - k)), p
    def gs(h, z): yf, yb = I(z, (41, 5.8), (30, .9), (20, -1.9), (9, .2)), I(z, (41, -8), (30, -11.4), (20, -11.), (9, -11)); y_ = h + DS; ft = I(y_, (0, 1), (2, .86), (3.4, .72), (5.8, .60), (7.7, .56), (9, .5)); p = I(z, (0, .4), (8.4, 9.4), (20, 20), (30, 30), (41, 41.4)); p = np.where(z < 8.4, p * ft, p); pf, pb = I(p, (41, 1.2), (36, .5), (30, -.1), (25, -.7), (20, -1.4), (15, -1.7), (10, -.6)), I(p, (41, -6.8), (36, -9.4), (30, -10), (20, -9.5), (15, -9.2), (10, -8.4)); u = np.clip((h + DS - yb) / (yf - yb), .02, .98); up_ = pb + u * (pf - pb); lo = -9.4 + (h + DS + 11.4) / 20.4 * 17.4; k = np.clip((z - 7.4) / 3, 0, 1); hh = up_ * k + lo * (1 - k); return hh, np.where(z < 9.4, np.minimum(p, I(hh, (-1.2, 9.2), (1, 6.4), (3, 4.7), (5, 2.8), (7, 1.5), (8.2, .5))), p)
    gb = lambda h, z: (lambda c: (sg(h) * (c[2] + (np.abs(h) - c[0]) / c[1] * 3.1), np.where(z > 18, 18 - (z - 18) * .5, z) + .4))((*lx(np.maximum(z, 9)), 14.2))
    add('boots', 'boots', P, (1500, 2300), dict(front=lambda h, z: (np.abs(h) > I(z, (0, 11.4), (3, 10.2), (9, 10.4), (14, 10.4), (40, 11.6))) & (np.abs(h) < I(z, (0, 20.4), (3, 20), (5, 18.4), (8, 17), (12, 17.2), (40, 17))) & (z > 10.4), back=lambda h, z: (np.abs(h) > 10) & (z < 17) & (z > .4), side=lambda h, z: (z > .15) & (h < 8.3)), mir=True, tile='trouser', thick=.35, relief=1.2, src='boots', warp=dict(front=gf, side=gs, back=gb))
    _p.extend(o); return [dict(p) for p in o]
D.pieces = pieces
# (straight copies of the raw picture: the sheet rows of the two torn cloths carry the picture's own tears, no fringe light)

# ---------------------------------------------------------------- paint
TILES = dict(cloth=('back', (-3, 3, 38, 58)), steel=('front', (4.6, 8.6, 87, 92.)), trouser=('side', (-4.6, .6, 43.6, 51)), ragged=('back', (-3, 3, 38, 58)))
_tile = {}
def made(kind, w, h, U, Vv, sd):
    """dark iron or leather, made: grain, wear, scratches; creases -> colour at about the picture's own tone"""
    P = np.dstack([U, Vv, np.full_like(U, sd * 3.7)]); q = lambda f, s, a=(1, 1, 1): K.noise(P * np.array(a), f, s)
    if kind == 'steel':
        wear = q(.22, 80) * .5 + q(.6, 81) * .35 + q(1.7, 82) * .25; fine = q(5.5, 83) * .5 + q(11, 84) * .5; L = .165 * (1 + .34 * wear + .13 * fine); wv = P + .8 * np.dstack([q(.5, 85), q(.5, 86), 0 * U]); ln = lambda f, s, a, t: np.exp(-(K.noise(wv * np.array(a), f, s) / t) ** 2) * np.clip(q(.35, s + 9) * 1.5 - .25, 0, 1)
        sc = ln(.55, 87, (1, .3, 1), .020) + .8 * ln(.8, 88, (.35, 1, 1), .017); pit = np.clip(q(4.2, 89) - 1.05, 0, 1); L = L * (1 - .55 * pit) + .16 * np.clip(sc, 0, 1); c = np.dstack([L * .985, L * .985, L * 1.02]); return c + np.clip(sc, 0, 1)[..., None] * np.array([-.03, .0, .035])
    cr = np.abs(q(.42, 90, (.45, 1.5, 1)) + .4 * q(1.1, 91, (.6, 1.6, 1))); L = .118 * (1 + .38 * q(.5, 92) + .16 * q(6, 93) + .12 * q(12, 94)) * (.55 + .75 * np.clip(cr * 1.6, 0, 1)); wr = np.clip(q(1.3, 95, (.6, 1.4, 1)) - .8, 0, 1); L = L + .06 * wr; return np.dstack([L * .88, L * .96, L * 1.10])
def paint(p):
    w, h = p['size']
    if p['tile'] == 'bone':
        if 'bone' not in _tile: _tile['bone'] = [K.bonetile(200, 512, s) for s in (3, 21, 57)]
        c, H = _tile['bone'][int(p['name'][3:]) % 3]; z0 = np.zeros((h, w), np.float32); return c.copy(), H * .004, np.ones((h, w), np.float32), z0, z0
    P = up(p['P'], w, h); N = up(gnorm(p['P']), w, h); N /= np.linalg.norm(N, axis=2, keepdims=True) + 1e-6; x, y, z = P[..., 0], P[..., 1], P[..., 2]
    hF, hB = (np.abs(x), -np.abs(x)) if p['mir'] else (-x, x); hS = y - DS; right = np.clip(x / 2 + .2, 0, 1) if not p['mir'] else 1.
    V = [('front', hF, np.clip(N[..., 1], 0, 1)), ('back', hB, np.clip(-N[..., 1], 0, 1)), ('side', hS, np.abs(N[..., 0]) * right)]
    if not p['mir']: V.append(('side', hS, np.abs(N[..., 0]) * np.clip(-x / 2 + .2, 0, 1) * (np.clip((87 - z) / 1.5, 0, 1) if p['name'] == 'tunic' else 1)))                              # (his left side has no picture of its own: the right's again)
    if p.get('every'):                                                          # (a plate that wraps from front to back: one picture up to its ridge, the other beyond)
        f = N[..., 1] / (np.hypot(N[..., 0], N[..., 1]) + 1e-6); V[0] = ('front', hF, np.clip(.5 + f * 1.6, 0, 1)); V[1] = ('back', hB, np.clip(.5 - f * 1.6, 0, 1))
        if p['name'] in ('cloak', 'skirtf') or p['name'].startswith('tasset'): V = [(n, a, np.ones_like(f)) for n, a, _ in V[:2]]
    if p['quad'] is not None:
        G = up(p['par'], w, h); s_ = np.clip(.02 + G[..., 0] * .95, 0, 1); v_ = np.clip(G[..., 1], .05, .985); ln = lambda q: [np.interp(s_, np.linspace(0, 1, len(q)), [k[c] for k in q]) for c in (0, 1)]; (bh, bz_), (th_, tz) = ln(p['quad'][0]), ln(p['quad'][1]); V = [(p.get('qn', 'front'), th_ + (bh - th_) * v_, np.ones((h, w), np.float32))]; zq = tz + (bz_ - tz) * v_
    if p.get('qmap'): G = up(p['par'], w, h); a_, zq = p['qmap'](np.clip(G[..., 0], .01, .99), np.clip(G[..., 1], .01, .99)); V = [(p.get('qn', 'front'), a_, np.ones((h, w), np.float32))]
    C = np.zeros((h, w, 3), np.float32); S = np.zeros((h, w), np.float32); Dp, Rn, Tr = [np.zeros((h, w), np.float32) for _ in range(3)]
    for n, a, f in V:
        a, zp = p['warp'][n](a, z) if n in p['warp'] else (a, z if p['quad'] is None and not p.get('qmap') else zq); a, zp = np.broadcast_to(a, z.shape).astype(np.float32), np.broadcast_to(zp, z.shape).astype(np.float32); m = np.broadcast_to(p['masks'][n](a, zp), a.shape).astype(np.float32)
        if not m.any(): continue
        m = m * (cv2.erode(pick(bgmatte(n), n, a, zp), np.ones((5, 5))) > .9); m = cv2.GaussianBlur(cv2.erode(m, np.ones((7, 7))), (0, 0), 3.5); k = m * (np.clip(f, .02, 1) ** (5 if not p.get('every') else 2) if n != p['prim'] else np.clip(f - .25, 0, 1) * 4) + (m * .05 * np.clip((9.5 - z) / 1.5, 0, 1) * np.clip((np.abs(N[..., 0]) - .42) / .3, 0, 1) if p['name'] == 'boots' and n == 'side' else 0)
        C += D.tap(n, a, zp) * k[..., None]; Dp += D.tap(n, a, zp, 'd') * k; Rn += D.tap(n, a, zp, 'run') * k; Tr += D.tap(n, a, zp, 'trm') * k; S += k
    C, S, Dp = C.astype(np.float32), S.astype(np.float32), Dp.astype(np.float32); n, (x0, x1, z0, z1) = TILES[p['tile']]; pw = np.linalg.norm(np.gradient(P, axis=1), axis=2); ph = np.linalg.norm(np.gradient(P, axis=0), axis=2); U = np.cumsum(np.broadcast_to(pw.mean(0)[None], (h, w)), 1); Vv = np.cumsum(np.broadcast_to(ph.mean(1)[:, None], (h, w)), 0)
    tri = lambda q, L: np.abs((q % (2 * L)) - L); T = D.tap(n, (x0 + tri(U * .86 + 1.6 * np.sin(Vv * .11), x1 - x0)).astype(np.float32), (z0 + tri(Vv * .9 + 1.6 * np.sin(U * .13), z1 - z0)).astype(np.float32))
    T = made(p['tile'], w, h, U, Vv, len(p['name']) + sum(map(ord, p['name'])) % 17) if p['tile'] in ('steel', 'trouser') else T
    if p['tile'] == 'ragged': T = (L_(T)[..., None] * np.array([1.0, .96, 1.0]) * .62)
    T = T.astype(np.float32); Lm = L_(T).astype(np.float32); T = T * (np.median(Lm) / np.maximum(cv2.GaussianBlur(Lm, (0, 0), 60), .02))[..., None] ** .8
    ok = S > .02; g = np.clip(S / .012, 0, 1)[..., None]; g = g * g * (3 - 2 * g); T2 = T * (np.median(L_(C[ok] / S[ok][:, None])) / max(np.median(L_(T)), 1e-3)) ** .7 if ok.any() else T; col = C / np.maximum(S, 1e-5)[..., None] * g + T2 * (1 - g)
    if p['name'] == 'vambrace': col = col * .74
    if p['name'] in ('vambrace', 'boots'): Tr = np.clip(Tr * 1.5 - .62, 0, .6)                       # (only the brightest rims, or the whole leg lights)
    A = np.ones((h, w), np.float32)
    if p['alpha']: A = np.broadcast_to(p['alpha'](None, None, P), (h, w)).astype(np.float32)
    Rn, Tr = [np.clip(q / np.maximum(S, 1e-5) * g[..., 0], 0, 1) for q in (Rn, Tr)]
    if p.get('trimrow') or p['name'].startswith('plate') or p['name'] == 'vambrace':
        L = L_(col).astype(np.float32); Tr = np.maximum(Tr, np.clip((cv2.GaussianBlur(L, (0, 0), 1.2) - cv2.GaussianBlur(L, (0, 0), 15) - .07) / .13, 0, 1) * .5 * (1 - np.clip(Rn * 2, 0, 1)))
    if p.get('trimrow'):                                                        # (the plate's own rolled rim, riveted, all the way round it)
        v = np.linspace(0, 1, h, dtype=np.float32)[:, None]; u = np.linspace(0, 1, w, dtype=np.float32)[None]; e = np.minimum((1 - v) * h, np.minimum(u, 1 - u) * w); band = np.clip((26 - e) / 2, 0, 1); line = np.exp(-((e - 5) / 2.6) ** 2) + .7 * np.exp(-((e - 25) / 2.) ** 2); tone = L_(T2)[..., None] * np.array([.86, .98, 1.10]) * 1.05; nz = .75 + .5 * L_(T2) / max(np.median(L_(T2)), 1e-3); col = col * (1 - band[..., None]) + tone * band[..., None]; col = col + (np.array([.23, .30, .36]) * (line * nz * .55)[..., None]); s_ = (u * w) % 74; riv = np.clip(5.5 - np.hypot(s_ - 37, (1 - v) * h - 15), 0, 1); col = col * (1 - .6 * np.clip(8 - np.hypot(s_ - 37, (1 - v) * h - 15), 0, 1) * (1 - riv))[..., None] + (riv * .16)[..., None]; Dp = Dp + (.010 * line + .012 * riv + .004 * band) * np.maximum(S, 1e-5); S = np.maximum(S, 1e-5); g = np.maximum(g, band[..., None]); Tr = np.maximum(Tr, np.clip(line, 0, 1) * .55)
    if p['alpha']:                                                               # (the shreds' very edges, for Legendary)
        d = cv2.distanceTransform((A > .5).astype(np.uint8), cv2.DIST_L2, 5) * float(np.median(pw)); Tr = np.maximum(Tr, np.exp(-(d / .13) ** 1.3) * (A > .5) * (.6 if p['name'] != 'hipcloth' else .25))
    return col, Dp / np.maximum(S, 1e-5) * g[..., 0], A, Rn, Tr
_paint = paint
def paint(p): return tuple(np.ascontiguousarray(q, np.float32) for q in _paint(p))
D.paint = paint
def grade(c):
    """his picture's colours - violet shroud, blackened iron, old bone - the cloth kept a violet you can see"""
    c = np.clip(c, 0, 1); L = L_(c)[..., None]; v = np.clip((np.minimum(c[..., :1], c[..., 2:3]) - c[..., 1:2]) / .035, 0, 1); o = c * (.80 + .22 * np.clip(L * 1.6, 0, 1)); return np.clip(o * .84 * (1 - v) + (o * [1.08, 1.02, 1.08] + [.006, .003, .005]) * v, 0, 1)
D.grade = grade
D.SHEETS = {'cuirass': (4096, 4096), 'hood': (2048, 2048), 'bone': (2048, 1024), 'gauntlets': (2048, 2048), 'boots': (2048, 2560)}
D.PLACE = {}
_at = {}
def tone(pc, c):
    """(Dec 23, his game: in the sun the shroud paled to a dusty mauve, the hood lighter than the cloak) every violet cloth deeper and truer, the hood brought down to the cloak"""
    if pc not in ('cuirass', 'hood'): return c
    q = c[..., :3].astype(np.float32); L = q.mean(2, keepdims=True); v = np.clip((np.minimum(q[..., 0], q[..., 2]) - q[..., 1] - 2) / 6, 0, 1)[..., None]
    d = (L + (q - L) * 1.45) * [.80, .84, 1.10] * (.62 if pc == 'hood' else .78); o = c.copy(); o[..., :3] = np.clip(q * (1 - v) + d * v, 0, 255); return o
D.TONE = tone
def pack(ps):
    """every part laid in its sheet, tallest first, each in the lowest place it fits (a skyline)"""
    for pc, (W_, H_) in D.SHEETS.items():
        if pc == 'bone':
            for p in ps:
                if p['piece'] == pc: p['at'] = necroparts.TILE[int(p['name'][3:]) % 3]
            continue
        key = (pc, tuple((p['name'], p['size']) for p in ps if p['piece'] == pc))
        if key in _at: [p.__setitem__('at', _at[key][p['name']]) for p in ps if p['piece'] == pc]; continue
        base = sorted([p for p in ps if p['piece'] == pc], key=lambda p: -p['size'][1] * 10000 - p['size'][0]); r = np.random.default_rng(7)
        for k in range(4000):
            sky = np.zeros(W_ // 4, int); L = sorted(base, key=lambda p: -p['size'][1] * r.uniform(.55, 1.45)) if k else base; at = []
            if pc == 'gauntlets': sky[(D.GLOVE['at'][0] - 4) // 4:(D.GLOVE['at'][0] + D.GLOVE['size'][0] + 8) // 4] = D.GLOVE['at'][1] + D.GLOVE['size'][1] + 8
            for p in L:
                w, h = p['size']; n = (w + 12 + 3) // 4; W2 = np.lib.stride_tricks.sliding_window_view(sky, n).max(1); i = int(W2.argmin()); y = int(W2[i]); at.append((p, (i * 4 + 6, y + 6))); sky[i:i + n] = y + h + 12
                if y + h + 12 > H_: break
            else: break
        else: raise AssertionError((pc, 'does not fit'))
        for p, a in at: p['at'] = a
        _at[key] = {p['name']: a for p, a in at}
D.pack = pack
D.GLOVE = dict(at=(1316, 4), size=(720, 720))
def paint_glove():
    """the glove itself: his dark leather, stitched along the back; the bones lie over it"""
    w, h = D.GLOVE['size']; q = np.linspace(0, 1, w // 2)[None]; X = q * 9; Z = np.linspace(0, 1, h)[:, None] * 16; tri = lambda x, L: np.abs((x % (2 * L)) - L); b = D.tap('side', np.broadcast_to(-4.6 + tri(X * .9, 5.), (h, w // 2)).astype(np.float32), np.broadcast_to(43.8 + tri(Z * .9, 7.), (h, w // 2)).astype(np.float32)); Lm = L_(b).astype(np.float32); b = b * (np.median(Lm) / np.maximum(cv2.GaussianBlur(Lm, (0, 0), 40), .02))[..., None] * .92; return np.hstack([b, b * .92])
D.paint_glove = paint_glove
_bake = D.bake
def bake():
    # (the bones' own sheet: the ribs and fingers, and the carved skull beside them)
    _bake(); necroparts.sheet()
# (violet wool and bone keep little shine; iron keeps it)
D.MATTE = lambda q, pc: 1 - .86 * np.clip((np.minimum(q[..., 0], q[..., 2]) - q[..., 1] - 2) / 7, 0, 1) if pc != 'bone' else np.full(q.shape[:2], .45, np.float32)
D.EMIT, D.PALE = '0.62,0.30,1.0', (150, 84, 224)                             # (Tier I: "runes glow violet")
D.GROUP = dict(cloak='Cloak', skirtf='Front', hood='Hood', cowl='Hood', sash='Hood', hipcloth='Cloth', hipcloth_r='Cloth', rag='Cloth')
_shape = D.shape
def shape(name, V, sex='m', wt=1.):
    b = name.replace('_r', ''); f = sex == 'f'; t = 1. - (0 if wt else .07)
    if b.startswith('rib') or b in ('skull', 'gorget', 'cowl', 'brooch', 'strap'):
        V = V.copy(); x, y, z = V.T; k = np.interp(z, [92, 100, 106, 112, 118], [.87, .90, .92, .95, .97]) if f else np.ones(len(z))
        if b.startswith('rib') or b in ('brooch', 'strap'): c = V.mean(0); m = np.interp(c[2], [92, 100, 106, 112, 118], [.87, .90, .92, .95, .97]) if f else 1.; dy = 1.6 * np.exp(-((c[2] - 99.5) / 7) ** 2) * (c[1] > 4) if f else 0; return V + np.r_[c[:2] * (m * (t if b[:3] != 'rib' else 1) - 1) + [0, dy], 0]
        if b == 'skull': return V + (np.array([-1.7, 0, -.3]) if f else 0)
        V[:, 0] *= k; V[:, 1] *= k
        if f and b == 'cowl': V[:, 1] += np.clip(y / 5, 0, 1) * 1.2 * np.clip((108 - z) / 5, 0, 1)
        return V
    if b == 'hipdisc': c = V.mean(0); m = .93 if f else 1.; return V + np.r_[c[:2] * (m * t - 1), 0]
    if b.startswith('tasset') or b in ('hipcloth', 'skirtf'): V = V.copy(); k = (.95 if f else 1.) * np.interp(V[:, 2], [50, 80], [1., t]); V[:, 0] *= k; V[:, 1] *= k; return V
    if b == 'rag': c = np.array([-18., -4.]); V = V.copy(); V[:, :2] = c + (V[:, :2] - c) * ((.88 if f else 1.) * t) + ([1., 0] if f else [0, 0]); return V
    if b == 'sash': return _shape('tunic', V, sex, wt)
    return _shape(name, V, sex, wt)
D.shape = shape
_weigh = D.Rig.weigh
def weigh(s, part, V):
    n = part['name'].replace('_r', ''); as_ = lambda src, nm='x': _weigh(s, dict(part, src=src, name=nm), V); rep = lambda q: np.repeat(q.mean(0)[None], len(V), 0)
    if n == 'skull': return _weigh(s, dict(part, src='cuirass', name='plate1'), V)
    if n.startswith('rib') : q = np.zeros((len(V), len(s.names))); q[:, s.ix['NPC Spine2 [Spn2]']] = 1; return q
    if n in ('gorget', 'cowl'): return as_('mantle')
    if n in ('brooch', 'strap', 'hipdisc'): return rep(as_('cuirass'))
    if n == 'sash': return as_('cuirass')
    if n == 'rag': q = np.zeros((len(V), len(s.names))); k = np.clip((102 - V[:, 2]) / 8, 0, 1) * .75 + .25; q[:, s.ix['NPC L UpperArm [LUar]']] = k; q[:, s.ix['NPC L Pauldron']] = 1 - k; return q
    if n == 'skirtf' or n == 'hipcloth': return as_('skirt')
    if n.startswith('tasset'):                                                   # (each plate moves whole: the hips, and a little more of the thigh the lower it hangs)
        i = int(n[6]); sd = 'R' if V[:, 0].mean() > 0 else 'L'; q = np.zeros((len(V), len(s.names))); k = (.10, .22, .34, .46)[i - 1]; q[:, s.ix['NPC Pelvis [Pelv]']] = 1 - k; q[:, s.ix[f'NPC {sd} Thigh [{sd}Thg]']] = k; return q
    return _weigh(s, part, V)
D.Rig.weigh = weigh
import shroudcloth; D.CLOTH, D.SETNAME, D.CLOTHXML = shroudcloth, 'necromancer', 'NecromancerShroud.xml'
import necroparts
if __name__ == '__main__':
    sys.modules['necroarmour'] = sys.modules['__main__']
    if 'bake' in sys.argv: bake(); import necrobracer; necrobracer.run(W)
    if 'textures' in sys.argv: D.textures()
    if 'nif' in sys.argv: D.nifs()
    if 'gnd' in sys.argv: D.gnd('necromancer')
    if 'mist' in sys.argv:                                                      # (Tier II) feet at the origin, facing +y; pushed along by src/DoomFx.inl SetMist
        from doommoves import sysd, psys; r = np.random.default_rng(23); z_ = 12 + 90 * r.random(700) ** 1.7; u_ = r.uniform(-1, 1, 700); P_ = np.array([shroudcloth.at(a, b) for a, b in zip(u_, z_)]); P_[:, 1] -= 1.
        psys('shroud_mist', [sysd('PSYS_mist', 'mist', P_, 30, (2.4, .5), (7.5, 2.4), (5, 3), 5., (.25, .06, .46), .36, 1.0, (0, 0, 1), None, (.3, .5), (.5, 1.9)), sysd('PSYS_mote', 'mote', P_, 36, (1.8, .5), (.28, .10), (8, 5), 9., (.62, .34, 1.), .9, 1.7, None, None, (.2, .5), (1, .4))])
    if 'cape' in sys.argv: D.cape()
    if 'look' in sys.argv: necroparts.look()
    if 'reel' in sys.argv or 'still' in sys.argv: necroparts.reel()
