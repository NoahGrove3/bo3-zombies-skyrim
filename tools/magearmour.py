"""The Battle-mage Set (Noah, Dec 22: "2. B", its side, back and woman views "Yes those look right"): references/battlemage/armor_*.png made the way the Doomcaller's was (tools/doomarmour.py):
a midnight robe open down the front, gold knotwork down its edges, its back, its cuffs and hem; an engraved steel breastplate with crossed straps and star discs, a tasset, split leather panels;
three star-carved plates a shoulder; a thrown-back hood; bracers and gloves; greaves and boots. Every layer a real surface at the body's own size, painted from the front, side and back
pictures by the way it faces, the picture's relief raised.

    python3 tools/magearmour.py bake | look | reel | gnd | textures | nif"""
import sys, pathlib
import numpy as np, cv2
import doomarmour as D
from doomarmour import I, loft, gnorm, rag, poly_y, up, nmap, L_, arm_ring, body
ROOT = D.ROOT; D.W = ROOT / 'build/magearmour'; D.REF = ROOT / 'references/battlemage'; W = D.W
D.TXD = 'textures\\CurseOfAlduin\\armour\\battlemage\\'
D.CAL = CAL = {'front': (9.09, 360, 1205), 'side': (9.09, 345, 1205), 'back': (9.09, 354, 1203)}
IMG = dict(front='front_b', side='side', back='back')
_v, _m = {}, {}
def bgmatte(n):
    if n not in _m:
        a = cv2.imread(str(D.REF / f'armor_{IMG[n]}.png')).astype(np.float32); bg = np.median(a[:, :36], axis=1)[:, None] * (1 - np.linspace(0, 1, 720)[None, :, None]) + np.median(a[:, -36:], axis=1)[:, None] * np.linspace(0, 1, 720)[None, :, None]
        # (gold and steel are near the backdrop's own grey: only what the backdrop reaches from outside is backdrop)
        q = cv2.morphologyEx((np.abs(a - cv2.GaussianBlur(bg.astype(np.float32), (0, 0), 6)).max(2) > 17).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)); q = cv2.copyMakeBorder(q, 1, 1, 1, 1, cv2.BORDER_CONSTANT, value=0); q[-1] = 0; f = q.copy(); cv2.floodFill(f, None, (0, 0), 2)
        _m[n] = cv2.GaussianBlur((f != 2)[1:-1, 1:-1].astype(np.float32), (0, 0), .6)
    return _m[n]
D.bgmatte = bgmatte
# the stars, runes and engraved strokes that light (Tier I), and the gold knotwork and steel rims (Legendary), by where they stand in each picture (h, z)
box = lambda x0, x1, z0, z1: [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
RUNE = dict(front=[box(-6.2, 6.2, 84, 108), box(-3.6, 3.6, 61.5, 77.4), box(-2.8, 2.8, 77, 82.7), [(-17, 105), (-14, 110.4), (-10.6, 107), (-14, 102.6)], [(17, 105), (14, 110.4), (10.6, 107), (14, 102.6)], box(-27.5, -22.6, 69, 79.6), box(22.6, 27.5, 69, 79.6), box(-15, -11.2, 21.2, 27), box(11.2, 15, 21.2, 27), box(8.6, 14.6, 10, 20), box(-14.6, -8.6, 10, 20), box(6.6, 9.8, 21, 33.5), box(-9.8, -6.6, 21, 33.5)],
            side=[box(1.4, 6.2, 105.4, 110.8), box(1.2, 6.2, 68.4, 79.6), box(.2, 4.8, 62.6, 66.6), box(-3.9, .6, 21.4, 27), box(-1, 3.2, 9, 20), box(4, 12.6, 100, 111)],
            back=[box(-3.1, 3.1, 90.4, 96.4), [(-17.4, 106), (-14.4, 110.4), (-11.4, 107), (-14, 103)], [(17.4, 106), (14.4, 110.4), (11.4, 107), (14, 103)], box(-27.5, -22.6, 69, 79.6), box(22.6, 27.5, 69, 79.6)])
TRIM = dict(front=[[(-10.4, 107), (-6, 107), (-7.4, 85), (-8.9, 65), (-9.6, 45), (-10.8, 21.2), (-15.4, 21.2), (-14.2, 45), (-13.1, 65), (-11.4, 85)], [(10.4, 107), (6, 107), (7.4, 85), (8.9, 65), (9.6, 45), (10.8, 21.2), (15.4, 21.2), (14.2, 45), (13.1, 65), (11.4, 85)], box(15.2, 24, 21.2, 27.4), box(-25.4, -15.2, 21.2, 27.4), [(-27.4, 82.6), (-25.4, 87), (-20, 85.4), (-15.2, 80), (-16, 76), (-20, 80.4)], [(27.4, 82.6), (25.4, 87), (20, 85.4), (15.2, 80), (16, 76), (20, 80.4)], box(-4.8, -1, 109, 114), box(1, 4.8, 109, 114)],
            side=[box(-4, .9, 21.2, 104), box(.8, 11.4, 21.2, 27.4), [(-.2, 80.6), (2, 86.4), (6, 87.6), (11, 85.6), (14.2, 80), (13.6, 77), (9, 82.6), (4, 83.6)], box(-10.6, -7.6, 22, 60)],
            back=[box(-2.6, 2.6, 21, 90), box(-2.4, 2.4, 96.8, 103), box(-25.8, 25.4, 21.2, 27.4), [(-27.4, 82.6), (-25.4, 87), (-20, 85.4), (-15.2, 80), (-16, 76), (-20, 80.4)], [(27.4, 82.6), (25.4, 87), (20, 85.4), (15.2, 80), (16, 76), (20, 80.4)]])
def strokes(n, a, which):
    L = cv2.cvtColor(a, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255; ln = np.clip((cv2.GaussianBlur(L, (0, 0), 1.2) - cv2.GaussianBlur(L, (0, 0), 15) - .055) / .12, 0, 1); m = np.zeros(L.shape, np.uint8); s, cx, b = CAL[n]
    for q in which[n]: cv2.fillPoly(m, [np.array([((cx + h * s) * 4, (b - z * s) * 4) for h, z in q], np.int32)], 255)
    return ln * cv2.GaussianBlur(m, (0, 0), 4).astype(np.float32) / 255
def views():
    if _v: return _v
    for n in CAL:
        a = cv2.imread(str(W / f'{n}4.png')); d = np.load(W / f'{n}_depth.npy').astype(np.float32); hp = cv2.GaussianBlur(d, (0, 0), 1.2) - cv2.GaussianBlur(d, (0, 0), 11)
        # (gold thread is warm: the knotwork lights where it is gold, the steel's own strokes by their brightness)
        _v[n] = dict(run=strokes(n, a, RUNE), trm=strokes(n, a, TRIM), img=a.astype(np.float32) / 255, d=np.clip(hp, -.03, .03))
    return _v
D.views = views

# ---------------------------------------------------------------- the shapes
YS = lambda z: I(z, (134, 2.8), (40, 2.8), (12, -1.), (0, -2.3))                     # (side picture h = YS - y)
sup = lambda x, y, a, f, b, e=.86: (np.abs(x) / a) ** (2 / e) + (np.abs(y) / np.where(y > 0, f, b)) ** (2 / e)
# half the robe's ring at each height: its front edge, the inner edge of the knotwork behind it, the side, the back's shoulder, the middle of the back
RING = [(112, (6.4, 4.4), (9.6, 3.4), (13.4, -1.8), (9, -10.4), -11.8), (106, (6.0, 9.6), (10.0, 7.6), (14.3, -1.8), (9.6, -11.6), -13.), (100, (6.5, 10.6), (10.6, 8.2), (14.7, -2), (10, -12.4), -13.8), (90, (7.1, 10.6), (11.3, 7.6), (14.9, -3), (10.5, -13.2), -14.6), (80, (7.8, 10.8), (11.9, 7.8), (16.4, -4), (11, -14.2), -15.5), (70, (8.7, 10.4), (12.8, 7.6), (19.4, -4.6), (12.5, -15.2), -16.5),
        (60, (9.3, 10.), (13.4, 7.4), (22.2, -5.4), (14.5, -16.2), -17.5), (50, (9.7, 9.6), (13.9, 7.4), (24.7, -6.4), (16.4, -17.6), -19.), (40, (10.1, 9.2), (14.5, 7.), (27.2, -7.4), (18, -19.2), -20.6), (30, (10.6, 8.6), (14.9, 6.4), (29.6, -8.4), (19.6, -20.8), -22.2), (17, (11.1, 8.), (15.3, 5.8), (31.6, -9.4), (21, -22.4), -23.8)]
NU = 233
def robe_at(z):
    """rings of the robe from its right front edge round the back to its left -> P [len z, NU, 3]; the knotwork always on the same columns"""
    z = np.asarray(z, float); zs = np.array([r[0] for r in RING])[::-1]; g = lambda k, c: np.interp(z, zs, np.array([r[k][c] for r in RING])[::-1]); yc = np.interp(z, zs, np.array([r[5] for r in RING])[::-1])
    K = np.stack([np.stack([g(1, 0), g(1, 1)], 1), np.stack([g(2, 0), g(2, 1)], 1), np.stack([g(3, 0), g(3, 1)], 1), np.stack([g(4, 0), g(4, 1)], 1), np.stack([yc * 0, yc], 1)], 1)
    kn = np.array([0, .115, .42, .78, 1.]); u = np.linspace(0, 1, NU // 2 + 1); from_ = []
    from scipy.interpolate import PchipInterpolator as PC
    X = PC(kn, K[..., 0], axis=1)(u); Y = PC(kn, K[..., 1], axis=1)(u)
    # (the side rounds out between its points as cloth does)
    X = X + np.sin(np.pi * np.clip((u - .115) / .305, 0, 1))[None] * .8 * np.clip((100 - z) / 30, 0, 1)[:, None]
    return np.concatenate([np.stack([X, Y, np.repeat(z[:, None], X.shape[1], 1)], -1), (np.stack([X, Y, np.repeat(z[:, None], X.shape[1], 1)], -1) * [-1, 1, 1])[:, ::-1][:, 1:]], 1)
def side_uv(P): return YS(P[..., 2]) - P[..., 1]
SL = [  # the sleeve: height at its middle, the arm's middle there, half width, half depth, middle of the depth, tilt out / in / front / back
    (113, 14.6, 4.9, 5.0, -5.2), (108, 16.0, 5.0, 5.3, -5.4), (102, 17.2, 5.1, 5.4, -5.4), (96, 18.8, 5.5, 5.7, -5.2), (91, 20.4, 6.1, 6.2, -5.0), (86, 22.2, 6.8, 6.9, -5.0), (82, 23.6, 7.3, 7.4, -5.0), (79, 24.6, 7.6, 7.7, -5.0)]
arm_s = lambda z: I(z, *D.SHIFT)
def pieces():
    o = []
    def add(name, piece, P, size, masks, mir=False, tile='cloth', alpha=None, thick=0., relief=1., src=None, two=False, prim=None, warp=None, zmap=None):
        n = gnorm(P); out = np.array([0, 1., 0]) if name in ('buckle', 'brooch', 'tasset', 'panel') else (P - P.reshape(-1, 3).mean(0)) * [1, 1, 0]
        if name == 'star': out = np.array([0, -1., 0])
        if (n * out).sum() < 0: P = P[:, ::-1]
        o.append(dict(name=name, piece=piece, P=P, size=size, masks=masks, mir=mir, tile=tile, alpha=alpha, thick=thick, relief=relief, src=src or piece, two=two, prim=prim, warp=warp or {}, shift=None))
    def cw(h, z): a_ = np.abs(h); lim = 4.45; q = a_ * 4.7 / 6.9; q = lim - np.abs((q % (2 * lim)) - lim) if False else np.where(q > lim, np.abs(((q - lim) % (2 * 3.2)) - 3.2) * -1 + lim, q); return np.sign(h) * np.maximum(q, 1.25), (109.2 + .25 * q) + np.clip((z - 109.) / 5.6, 0, 1) * (2.75 + .28 * q)
    B = lambda x0=-99, x1=99, z0=-99, z1=199: (lambda h, z: (h > x0) & (h < x1) & (z > z0) & (z < z1)); none = lambda h, z: np.zeros(np.broadcast(h, z).shape, bool)
    # --- the robe
    z = np.linspace(112, 17.2, 150); P = robe_at(z); u = np.linspace(-1, 1, NU)[None]; au = 1 - np.abs(u)                 # au 0 at the front edges, 1 at the middle of the back
    fall = np.clip((96 - z) / 60, 0, 1)[:, None]; r = np.clip((au - .13) / .1, 0, 1) * np.clip(1.12 - np.exp(-((au - 1) / .10) ** 2), 0, 1)
    fold = (np.sin(u * 33 + 1.1 * np.sin(u * 11)) * .62 + np.sin(u * 19 + 2) * .5) * r * fall * 1.5
    dd = cv2.GaussianBlur(np.load(W / 'back_depth.npy').astype(np.float32), (0, 0), 3); s, cx, b = CAL['back']; Q = cv2.remap(dd, (cx + P[..., 0] * s).astype(np.float32), (b - P[..., 2] * s).astype(np.float32), 1); det = np.clip(Q - cv2.GaussianBlur(Q, (0, 0), 22), -.09, .09) * np.clip((au - .62) * 5, 0, 1) * I(z, (112, 0), (98, 0), (88, 18), (40, 26), (17, 18))[:, None]
    P = P + gnorm(P)[..., :] * [1, 1, 0] * np.where((gnorm(P) * [1, 1, 0] * (P - [0, -4, 0])).sum(-1, keepdims=True) > 0, 1, -1) * (fold + det)[..., None]
    def ar(_, __, P):
        n = P.shape[1]; q = np.linspace(-1, 1, n); a = 1 - np.abs(q); hem = 20.2 - 1.2 * np.clip((a - .3) / .3, 0, 1) + rag(n, 1., 3, n / 200) + rag(n, 4.6, 8, n / 80) * np.exp(-((a - .52) / .13) ** 2)
        return P[..., 2] > hem[None]
    arms_f = lambda h, z: (np.abs(h) < I(z, (112, 9.6), (104, 10.2), (100, 13), (90, 13.4), (84, 14), (80, 14.6), (76, 16.2), (73, 16.8), (70, 19.2), (60, 20.2), (55, 21), (50, 27), (20, 40)))
    arms_b = lambda h, z: (np.abs(h) < I(z, (103, 8.), (98, 11.4), (90, 12.4), (84, 13.6), (80, 14.4), (76, 15.6), (70, 18), (62, 20.), (55, 21), (50, 27), (20, 40)))
    E0 = lambda z: np.interp(z, [r_[0] for r_ in RING][::-1], [r_[1][0] for r_ in RING][::-1])
    def rw(h, z): z2 = np.where(z > 100, 200 - z, z); return np.where((z > 100) & (np.abs(h) < 11.4), np.sign(h) * (np.abs(h) - E0(z) + E0(z2)), h), np.where(np.abs(h) < 11.4, z2, z)
    add('robe', 'cuirass', P, (2800, 2300), dict(front=lambda h, z: arms_f(h, z) & (z < 106.6), back=lambda h, z: arms_b(h, z) & (z < 97) & ~((np.abs(h) < 3.4) & (z > 90)), side=lambda h, z: (h > 1.2) & (z < 55.6)), alpha=ar, two=True, relief=.9, src='robe', warp=dict(front=rw))
    o[-1]['soft'] = dict(back=lambda h, z: np.maximum(I(z, (86, 1), (96, 0)), np.abs(h) < 3.4), side=lambda h, z: I(z, (40, 1), (52, 0)), front=lambda h, z: np.where(np.abs(h) < 12, 1, I(z, (92, 1), (104, 0))))
    # --- the breastplate (what shows between the robe's edges), belt and buckle, the disc over the straps
    z = np.linspace(110.4, 77.6, 96); a, f, bk = body(z); q_ = np.clip((z - 107.4) / 3., 0, 1) ** 2; mx = lambda u, v: u * (1 - q_) + v * q_; P = loft(z, 0, 0, mx(a * I(z, (114, .78), (104, .80), (98, .88), (90, .97), (78, .985)), 6.7), mx(f * I(z, (114, .9), (104, .985), (78, 1)), 4.7), mx(-bk * .92, -7.6), 128, .86); bl = np.clip(np.minimum(z - 78.1, 82.2 - z) / .25, 0, 1)[:, None]; P = P + gnorm(P) * bl[..., None] * .6
    add('tunic', 'cuirass', P, (1264, 1090), dict(front=lambda h, z: (z < 108.8) & (np.abs(h) < I(z, (112, 4.6), (109, 5.2), (107, 5.4), (100, 5.8), (92, 6.5), (80, 7.2), (70, 8))), back=none, side=none), tile='steel', relief=1.7, src='cuirass', warp=dict(front=lambda h, z: (np.sign(h) * np.minimum(np.abs(h), 2 * I(z, (112, 4.3), (107, 5.3), (100, 5.8), (92, 6.4), (80, 7.0), (70, 7.6)) - np.abs(h)), z)))
    def disc(c, R, n, rings=14, nt=56, h=.7):
        n = np.array(n, float); n /= np.linalg.norm(n); x = np.cross((0, 0, 1), n); x /= np.linalg.norm(x); y = np.cross(n, x); r = np.linspace(0, 1, rings)[:, None]; t = np.linspace(-np.pi, np.pi, nt)[None]; e = np.where(r > .86, 1 - ((r - .86) / .14) ** 2, 1.) * h
        return np.array(c) + (r * R * np.cos(t))[..., None] * x + (r * R * np.sin(t))[..., None] * y + e[..., None] * np.ones_like(t)[..., None] * n
    add('buckle', 'cuirass', disc((0, 11.6, 79.8), 2.75, (0, 1, 0)), (500, 250), dict(front=B(), back=none, side=none), tile='steel', relief=1.6, src='cuirass')
    add('brooch', 'cuirass', disc((0, 10.6, 102.4), 2.12, (0, 1, .10)), (420, 210), dict(front=B(), back=none, side=none), tile='steel', relief=1.6, src='cuirass')
    add('star', 'cuirass', disc((0, -15.4, 93.4), 3.0, (0, -1, .04)), (500, 250), dict(front=none, back=B(), side=none), tile='steel', relief=1.6, src='robe')
    # --- the collar, open at the throat
    t = np.linspace(.16, 2 * np.pi - .16, 120)[None]; v = np.linspace(0, 1, 26)[:, None]; zz = 109.0 + v * (5.6 + .9 * (1 - np.cos(t)) / 2) - .9 * np.exp(-((t - np.pi) ** 2 - np.pi ** 2) ** 2 / 3) * v; a = 6.9 + .25 * v; fy = 6.6 + .45 * v; by = 6.4 + .5 * v
    P = np.dstack([a * np.sin(t), np.where(np.cos(t) > 0, fy, by) * np.cos(t) - 1.5, zz + 0 * t]); add('collar', 'cuirass', P, (1000, 250), dict(front=lambda h, z: np.abs(h) < 4.7, back=none, side=none), thick=.35, relief=1.2, src='mantle', warp=dict(front=cw))
    # --- the tasset, plate over plate, and the leather panels beside it
    zt = np.linspace(79, 60.9, 60); x = np.linspace(-1, 1, 25)[None]; hw = I(zt, (79, 3.5), (66, 3.75), (63.2, 3.9), (60.9, 3.9))[:, None]; X = x * hw; P = np.dstack([X, 12.1 - .035 * X ** 2 - .012 * (79 - zt)[:, None] + .28 * np.interp(zt, [60.9, 63.2, 63.4, 69.3, 69.5, 73.6, 73.8, 79], [.2, 0, 1, .55, 1.4, 1, 1.8, 1.5])[:, None], np.repeat(zt[:, None], 25, 1)])
    add('tasset', 'cuirass', P, (420, 960), dict(front=B(-3.75, 3.75, 61.1, 77.4), back=none, side=none), tile='steel', thick=.4, relief=1.7, src='panel')
    zt = np.linspace(79, 46.4, 70); x = np.linspace(0, 1, 22)[None]; x0, x1 = I(zt, (79, 3.6), (46, 5.1))[:, None], I(zt, (79, 9.2), (46, 10.6))[:, None]; X = x0 + (x1 - x0) * x; P = np.dstack([X, 11.2 - .03 * (X - 3) ** 2 + .25 * np.sin(X * 1.7) * np.clip((79 - zt) / 20, 0, 1)[:, None] - .035 * (79 - zt)[:, None], np.repeat(zt[:, None], 22, 1)])
    add('panel', 'cuirass', P, (420, 1200), dict(front=lambda h, z: (h > 4.0) & (h < I(z, (79, 7.2), (60, 8.9), (46, 9.2))), back=none, side=none), mir=True, tile='hide', relief=1.6, two=True, src='panel')
    # --- the sleeves, their knotwork cuffs flaring open
    k = np.linspace(0, len(SL) - 1, 92); S = np.array(SL, float); S = np.stack([np.interp(k, np.arange(len(S)), cv2.GaussianBlur(S[:, c:c + 1], (1, 3), .6)[:, 0]) for c in range(5)], 1); t = np.linspace(-np.pi, np.pi, 72)[None]; q = np.clip((100 - S[:, 0]) / 21, 0, 1)[:, None] ** 1.2
    P = np.dstack([S[:, 1:2] + S[:, 2:3] * np.sin(t), S[:, 4:5] + S[:, 3:4] * np.cos(t), S[:, 0:1] + q * (2.6 * np.sin(t) + 1.4 * np.cos(t) - .4 + .5 * np.cos(2 * t))]); P = P + gnorm(P) * ((.28 * np.sin(k[:, None] * 2.6 + 3 * np.sin(t)) + .3 * np.sin(5 * t + k[:, None] * .4)) * np.clip((87 - S[:, 0:1]) / -8 + 1, 0, 1) * .8)[..., None]
    pc = lambda z: I(z, (113, 14.4), (100, 17), (95, 17.9), (90, 19.4), (86, 20.5), (80, 21.8), (75, 22.)); pa = lambda z: I(z, (113, 5), (100, 4.6), (95, 4.8), (90, 5.4), (86, 6.1), (80, 6.8), (75, 6.6))
    sx = lambda z: I(z, *[(a_, b_) for a_, b_, *_ in SL]); sa = lambda z: I(z, *[(q_[0], q_[2]) for q_ in SL])
    wf = lambda h, z: (np.sign(h) * (pc(z) + (np.abs(h) - sx(z)) / sa(z) * pa(z)), z)
    cuff = lambda h, z: (np.abs(h) > 14.6) & (z < 95.5 + (np.abs(h) - 20) * -.2) & (z > 80.9 - (28 - np.abs(h)) * .47)
    add('sleeve', 'cuirass', P, (1200, 900), dict(front=cuff, back=lambda h, z: cuff(h * .99, z + .4), side=lambda h, z: (h > .3) & (h < 13.8) & (z < 97.4) & (z > I(h, (0, 81.2), (3, 82.8), (7, 81.8), (10, 79.6), (12.4, 76.6), (14, 75.4)))), mir=True, two=True, thick=.35, relief=1.1, src='cuirass', warp=dict(front=wf, back=wf, side=lambda h, z: (7. + (h - 7.8) * I(z, (97, 1.1), (86, 1.), (76, .94)), z)))
    sf = lambda h, z: I(z, (86.5, 1), (95, 0)); o[-1]['soft'] = dict(front=sf, back=sf, side=sf)
    # --- three plates a shoulder
    for i, (zt, rim, xt, xr, hf, hb, tf, tb, xc0, (p0, p1), zb_) in enumerate([
        (113.2, [(-2.1, 107.4), (-1.75, 106.2), (-1.15, 103.4), (0, 105.4), (1.05, 102.9), (1.7, 106.2), (2.1, 107.6)], 19.6, 23.2, 1.9, 17.7, 2.1, 1.85, 15.4, (9.6, 20.7), 0),
        (106.6, [(-1.9, 101.2), (-1.2, 99.4), (0, 100.4), (1.2, 100.6), (1.9, 101.6)], 21.8, 24.6, 3.3, 17.6, 1.45, 1.5, 17.0, (15.2, 21.4), 1),
        (102.2, [(-1.9, 97.4), (-1.2, 95.8), (0, 96.4), (1.2, 97.), (1.9, 97.8)], 23.0, 25.7, 4.0, 17.8, 1.2, 1.25, 17.9, (16.8, 22.2), 2)]):
        t = np.linspace(-tb, tf, 53)[None]; v = np.linspace(0, 1, 28)[:, None]; zb = np.interp(t, *zip(*rim)); Z = zt + (zb - zt) * v; q = v ** (.55 if i == 0 else .8)
        yf, yb = 5.0 - hf, 5.0 - hb; ym = (yf + yb) / 2; r = (yf - yb) / 2; lip = .5 * np.clip((v - .9) / .1, 0, 1) ** 2; A = (xt - xc0) + (xr - xt) * q; grow = I(v, (0, .80 if i else .58), (.35, .93), (1, 1.))
        P = np.dstack([xc0 + (A * grow + lip) * D.sp(np.cos(t), .9), ym + (r * grow + lip) * D.sp(np.sin(t), .9), np.broadcast_to(Z, (28, 53))]); x0_ = P[..., 0].min(); x1_ = xr
        w_ = lambda h, z, i=i, a=p0, b=p1, c=max(x0_, 13. if i == 0 else 16.), d=x1_: (np.sign(h) * (a + (np.abs(h) - c) / (d - c) * (b - a)), (np.where(z > 108, 108 + (z - 108) * .45, z), 99.8 + (z - 100) * .74, 95.9 + (z - 96.2) * .75)[i])
        add(f'plate{i + 1}', 'cuirass', P, (760, 420), dict(front=lambda h, z, a=p0: np.abs(h) > a + .1, back=lambda h, z, a=p0: np.abs(h) > a + (1.4 if a < 10 else .3), side=lambda h, z, i=i: (h > (.6, 2.3, 3.4)[i]) & (h < (13.7, 13.4, 13)[i]) & (z < (110.8, 199, 199)[i])), mir=True, tile='steel', thick=.45, relief=.35, prim='side', src='cuirass', warp=dict(front=w_, back=w_, side=lambda h, z, y0=5.0, i=i: ((h - 2.8 + y0) * .84 - 1.4, (np.where(z > 108, 108 + (z - 108) * .6, z), 100.7 + (z - 100) * .66, 97.6 + (z - 96.2) * .62)[i])))
    # --- the hood thrown back: a deep roll of cloth round the neck, hanging to a point between the shoulders
    PR_S = np.array([(6.4, 109.6), (6.9, 112.4), (8.4, 114.), (10.6, 114.2), (13., 113.4), (15., 111.4), (15.9, 109.), (15.6, 107.2), (14.4, 106.6), (13., 107.2)]); PR_B = np.array([(6.6, 108.6), (7.6, 112.), (9.6, 113.8), (12.4, 113.), (15.4, 109.6), (17.4, 105.), (18.2, 100.6), (17.6, 97.6), (15.6, 96.4), (14.2, 97.4)]); PR_F = np.array([(6.4, 108.2), (6.9, 109.8), (7.7, 110.7), (8.9, 110.8), (10., 110.2), (10.8, 109.2), (11.2, 108.2), (11., 107.4), (10.4, 107.2), (9.8, 107.6)])
    v = np.linspace(0, 9, 90); C_ = lambda A: np.stack([np.interp(v, np.arange(10), cv2.GaussianBlur(A[:, c:c + 1].copy(), (1, 3), .5)[:, 0]) for c in (0, 1)], 1); s_, b_, f_ = map(C_, (PR_S, PR_B, PR_F)); t = np.linspace(.74, 2 * np.pi - .74, 190); tp = np.clip(np.minimum(t - .74, 2 * np.pi - .74 - t) / .75, 0, 1); tp = np.sin(tp * np.pi / 2) ** .8; wb = np.clip(-np.cos(t), 0, 1) ** 1.15; wf_ = np.clip(np.cos(t), 0, 1) ** 1.1; ws = 1 - wb - wf_
    c0 = np.array([9.2, 107.6]); f_ = f_ - [.2, .9]
    Rr = s_[:, None, 0] * ws + b_[:, None, 0] * wb + f_[:, None, 0] * wf_; Zz = s_[:, None, 1] * ws + b_[:, None, 1] * wb + f_[:, None, 1] * wf_; Rr = c0[0] + (Rr - c0[0]) * (.12 + .88 * tp); Zz = c0[1] + (Zz - c0[1]) * (.05 + .95 * tp) - 1.6 * (1 - tp); P = np.dstack([Rr * np.sin(t)[None] * 1.0, Rr * np.cos(t)[None] * I(np.cos(t), (-1, 1), (0, .92), (1, .95))[None], Zz]); P = P + gnorm(P) * ((.42 * np.sin(v[:, None] * 3.3 + 1.2 * np.cos(t)[None] * 2) + .25 * np.sin(v[:, None] * 6.1 + 2 * np.sin(t)[None] * 2)) * np.clip(v / 1.5, 0, 1)[:, None] * np.clip((9 - v) / 1.5, 0, 1)[:, None])[..., None]
    add('cowl', 'cuirass', P, (1264, 700), dict(front=none, back=lambda h, z: ((np.abs(h) > 8.6) | (z < 102.6)) & (np.abs(h) < I(z, (97, 8.4), (100, 9.6), (104, 10.8), (108, 12), (113, 13.2))) & (z < 113), side=none), two=True, relief=1.2, src='mantle')
    # --- the legs, the bracers and gloves, the boots and greaves
    z = np.linspace(80, 9, 98); P = loft(z, I(z, (80, 5.6), (69, 7.4), (50, 11), (45, 12), (40, 12.2), (30, 13.4), (17, 14.6), (9, 15.2)), I(z, (80, 0), (69, -.6), (50, -.6), (40, -3.4), (30, -5.6), (17, -6.8)), I(z, (80, 6), (69, 7.4), (55, 7), (48, 6.6), (45, 6.2), (42, 5.6), (38, 4.6), (30, 4.3), (17, 3.2)), I(z, (80, 7), (69, 7.8), (50, 7.6), (45, 7.2), (40, 6.4), (30, 5), (17, 3.6)), I(z, (80, 8), (69, 8.6), (50, 7.8), (40, 7.2), (30, 6), (17, 3.8)), 56, 1.)
    add('legs', 'cuirass', P, (700, 900), dict(front=lambda h, z: (z < 45) & (z > 35.6) & (h > 3.6) & (h < 9.4), back=none, side=none), mir=True, tile='trouser', relief=1.6, src='legs', warp=dict(front=lambda h, z: (h - I(z, (45, 5.2), (36, 5.4)), z)))
    z = np.linspace(91.6, 72.3, 90); xc, yc, a, b = arm_ring(z, D.VAM_OUT, D.VAM_IN, D.VAM_HF, D.VAM_HB); P = loft(z, xc, yc, a, b, b, 72, 1.); t = np.linspace(-np.pi, np.pi, 72); w = np.clip(1 - np.arange(90)[:, None] / 14, 0, 1); P[..., 2] += w * (I(np.abs(t - 1.35), (0, 0), (1.2, -1.6), (2, -2.6), (4.6, -3)))[None]
    zz = lambda z: 67.7 + (z - 72.3) * 1.0; ax = lambda z: arm_ring(z, D.VAM_OUT, D.VAM_IN, D.VAM_HF, D.VAM_HB)
    def wv(h, z): z = np.clip(z, 72.3, 91); xc, yc, a, b = ax(z); p = zz(z); o_, n_ = I(p, (82, 26), (79.4, 26.6), (74, 27.3), (67.6, 27.9)), I(p, (82, 18.6), (78, 19.2), (74, 20.6), (70, 21.9), (67.6, 22.6)); return np.sign(h) * ((o_ + n_) / 2 + (np.abs(h) - xc) / a * (o_ - n_) / 2), p
    def ws_(h, z): z = np.clip(z, 72.3, 91); xc, yc, a, b = ax(z); p = zz(z); f_, b2 = I(p, (82, 2.4), (78, 2.4), (72, 1.5), (67.6, .8)), I(p, (82, 9.8), (76, 8.8), (72, 7.4), (67.6, 6)); y = 2.8 - h; k = (yc - y) / b; return (f_ + b2) / 2 + k * (b2 - f_) / 2, p
    mk = lambda h, z: (z < 79.8) & (z > 67.9)
    add('vambrace', 'gauntlets', P, (1300, 1500), dict(front=mk, back=mk, side=mk), mir=True, tile='hide', thick=.35, relief=1.1, prim='side', warp=dict(front=wv, back=wv, side=ws_))
    G = {}; G = dict(np=np, I=I, loft=loft, D=D); exec(BOOT, G); P = G['P']; hc = lambda z: I(z, (6, 13), (10, 12.6), (15, 12.4), (20, 12.), (25, 10.8), (34, 9.6)); lx = lambda z: ((I(z, *D.LEG_OUT) + I(z, *D.LEG_IN)) / 2, (I(z, *D.LEG_OUT) - I(z, *D.LEG_IN)) / 2)
    tri = lambda q, a, L: a + np.abs(((q - a) % (2 * L)) - L) * -1 + L
    def wb_(h, z):                                                                 # (above the hem only the greave's inner half shows: mirrored about its ridge)
        c, a = lx(np.maximum(z, 9)); p = I(z, (0, 0), (9, 9.4), (20, 20), (36, 33)); q = (np.abs(h) - c) / a; low = z < 9.5; x = np.where(p > 20.5, hc(p) - np.abs(q) * 3.6, hc(p) + q * 3.5); return np.sign(h) * np.where(low, 13.1 + (np.abs(h) - 15.4) * .98, x), p
    def wbs(h, z): y = YS(z) - h; f_, b_ = I(z, (41, 5.8), (30, .9), (20, -1.9), (9, .2)), I(z, (41, -8), (30, -11.4), (20, -11.), (9, -11)); p = np.where(z > 19.5, 19.5 - np.abs(((z - 19.5) % 19) - 9.5) * 1. , z); p = np.where(z > 19.5, 10.4 + np.abs(((z - 19.5 + 9.1) % 18.2) - 9.1), z); up_ = -1. + (f_ - y) / (f_ - b_) * 8.4; lo = -11.2 + (9. - y) / 20.8 * 18.5; k = np.clip((z - 7.5) / 3, 0, 1); return up_ * k + lo * (1 - k), p
    zb = P[..., 2:3]; kb = 1 - .13 * np.clip((zb - 25) / 8, 0, 1); cb = P.mean(1, keepdims=True); P = np.concatenate([cb[..., :2] + (P[..., :2] - cb[..., :2]) * kb, zb], -1)   # (Dec 22, his game: the knee's plate came through the robe's front)
    add('boots', 'boots', P, (1500, 2300), dict(front=lambda h, z: (np.abs(h) > I(z, (0, 11.4), (3, 9.8), (9, 9.2), (12, 8.6), (22, 6.8))) & (np.abs(h) < I(z, (.4, 18.2), (2, 17.8), (5, 15.4), (8, 14.6), (12, 14.8), (20, 15.6))) & (z < 33.4) & (z > .3), back=lambda h, z: (np.abs(h) > 8) & (z < 19), side=lambda h, z: (h > I(z, (.2, -10.9), (2, -10.6), (3.6, -9.2), (5.6, -5.4), (8, -1.9), (10, -.9), (20, -1.1))) & (h < 7.3) & (z < 20.2) & (z > .2)), mir=True, tile='hide', thick=.35, relief=1.3, src='boots', warp=dict(front=wb_, back=lambda h, z: (np.sign(h) * (13.4 + (np.abs(h) - lx(np.maximum(z, 9))[0]) / lx(np.maximum(z, 9))[1] * 3.6), z), side=wbs))
    return o
# (the Doomcaller's own boot form: tools/doomarmour.py, the shaft cut lower)
BOOT = '''
z = np.linspace(38, 8.4, 118); o_, n_ = I(z, *D.LEG_OUT), I(z, *D.LEG_IN); y0 = I(z, (41, 3.2), (30, 1.2), (20, .2), (8, 0)); yf, yb = y0 - I(z, *D.LEG_HF), y0 - I(z, *D.LEG_HB)
zf = np.linspace(8.1, 0, 34); z2 = np.r_[z, zf]; full = lambda q, *t: np.r_[q, I(zf, *t)]
A = full((o_ - n_) / 2, (8.4, 4.05), (6, 4.2), (4.2, 4.6), (3.6, 4.7), (3.4, 5.1), (0, 5.2)); C = full((o_ + n_) / 2, (8.4, 15.6), (6, 16), (3, 16.4), (0, 16.5)); F_ = full(yf, (8.4, .8), (7, 3.4), (6, 5.8), (5, 7.7), (4, 8.5), (3.4, 8.6), (3.2, 9.1), (0, 9)); B_ = full(yb, (8.4, -11), (5, -11.4), (4.2, -11.4), (4, -11.8), (0, -11.8)); S = full(np.zeros_like(z), (8.4, .02), (6, .14), (3, .2), (0, .2)); yc = np.r_[(yf + yb) / 2, I(zf, (8.4, -5), (4, -2.6), (0, -2))]
P = loft(z2, C, yc, A, F_ - yc, yc - B_, 88, .94, S); t = np.linspace(-np.pi, np.pi, 88); w = np.clip(1 - np.arange(len(z2))[:, None] / 18, 0, 1); a_ = np.abs(t - .1); P[..., 2] += w * I(a_, (0, 0), (.9, -1.4), (1.3, -2.4), (4, -3))[None]
'''
D.pieces = pieces

# ---------------------------------------------------------------- paint
TILES = dict(cloth=('back', (4.6, 11.6, 50, 88)), steel=('front', (-3.2, 3.2, 86, 93.4)), hide=('side', (6.2, 8.6, 70, 79)), trouser=('front', (3.8, 8.6, 37, 45)))
def paint(p):
    w, h = p['size']; P = up(p['P'], w, h); N = up(gnorm(p['P']), w, h); N /= np.linalg.norm(N, axis=2, keepdims=True) + 1e-6; x, y, z = P[..., 0], P[..., 1], P[..., 2]
    hF, hB = (np.abs(x), -np.abs(x)) if p['mir'] else (-x, x); hS = YS(z) - y
    V = [('front', hF, np.clip(N[..., 1], 0, 1)), ('back', hB, np.clip(-N[..., 1], 0, 1)), ('side', hS, np.abs(N[..., 0]))]
    C = np.zeros((h, w, 3), np.float32); S = np.zeros((h, w), np.float32); Dp, Rn, Tr = [np.zeros((h, w), np.float32) for _ in range(3)]
    G2 = np.zeros((h, w), np.float32)
    for n, a, f in V:
        a, zp = p['warp'][n](a, z) if n in p['warp'] else (a, z); a, zp = np.broadcast_to(a, z.shape).astype(np.float32), np.broadcast_to(zp, z.shape).astype(np.float32)
        m = np.broadcast_to(p['masks'][n](a, zp), a.shape).astype(np.float32)
        if not m.any(): continue
        m = m * (cv2.erode(cv2.remap(bgmatte(n), CAL[n][1] + a * CAL[n][0], CAL[n][2] - zp * CAL[n][0], 1), np.ones((5, 5))) > .9); m = cv2.GaussianBlur(cv2.erode(m, np.ones((7, 7))), (0, 0), 3.5)
        k = m * (np.clip(f, .02, 1) ** 5 if n != p['prim'] else np.clip(f - .25, 0, 1) * 4)
        if p['name'] == 'robe': k = k * (np.clip((hS - 1.) / 4 + (n == 'front') * 0, 0, 1) if n == 'side' else 1)
        for q, src in ((C, 'img'),): q += D.tap(n, a, zp) * k[..., None]
        Dp += D.tap(n, a, zp, 'd') * k; Rn += D.tap(n, a, zp, 'run') * k; Tr += D.tap(n, a, zp, 'trm') * k; S += k
        if 'soft' in p: G2 += k * np.broadcast_to(p['soft'][n](a, zp), k.shape).astype(np.float32)
    n, (x0, x1, z0, z1) = TILES[p['tile']]; pw = np.linalg.norm(np.gradient(P, axis=1), axis=2); ph = np.linalg.norm(np.gradient(P, axis=0), axis=2); U = np.cumsum(np.broadcast_to(pw.mean(0)[None], (h, w)), 1); Vv = np.cumsum(np.broadcast_to(ph.mean(1)[:, None], (h, w)), 0)
    tri = lambda q, L: np.abs((q % (2 * L)) - L); at = lambda n_, a_, b_: D.tap(n_, a_.astype(np.float32), b_.astype(np.float32)); T = at(n, x0 + tri(U * .83 + 2 * np.sin(Vv * .11), x1 - x0), z0 + tri(Vv * .9 + 2 * np.sin(U * .13), z1 - z0))
    if p['tile'] == 'cloth':                                              # (the weave only: the picture's own folds taken out of it, the shape has its own)
        Lm = L_(T); T = T * (np.median(Lm) / np.maximum(cv2.GaussianBlur(Lm, (0, 0), 45), .02))[..., None]
    ok = S > .02; T2 = T * (np.median(C[ok] / S[ok][:, None]) / max(np.median(T), 1e-3)) ** (.7 if p['tile'] != 'cloth' else .9) if ok.any() else T
    g = np.clip(S / .012, 0, 1)[..., None]; g = g * g * (3 - 2 * g) * ((G2 / np.maximum(S, 1e-5))[..., None] if 'soft' in p else 1); col = C / np.maximum(S, 1e-5)[..., None] * g + T2 * (1 - g)
    A = np.ones((h, w), np.float32)
    if p['alpha']: A = np.broadcast_to(p['alpha'](None, None, P), (h, w)).astype(np.float32)
    Rn, Tr = [np.clip(q / np.maximum(S, 1e-5) * g[..., 0], 0, 1) for q in (Rn, Tr)]
    if p['name'].startswith('plate') or p['name'] in ('tasset', 'buckle', 'brooch', 'star', 'vambrace'):     # (the steel's own bright rims light at Legendary)
        L = L_(col); Tr = np.maximum(Tr, np.clip((cv2.GaussianBlur(L, (0, 0), 1.2) - cv2.GaussianBlur(L, (0, 0), 15) - .07) / .13, 0, 1) * .55)
    return col, Dp / np.maximum(S, 1e-5) * g[..., 0], A, Rn, Tr
D.paint = paint
def grade(c):
    """his colours kept - midnight blue, old gold, dark steel - a little deeper, since Skyrim lights them brighter than the pictures were"""
    c = np.clip(c, 0, 1); L = L_(c)[..., None]; o = np.clip(c * (.74 + .24 * np.clip(L * 1.6, 0, 1)), 0, 1)
    # (Dec 22, his game: the robe read as plain black) the blue cloth, and only that, lifted to a midnight blue you can see by day and by torchlight (c is blue first)
    b = np.clip((c[..., :1] - c[..., 2:3] * 1.12) / .03, 0, 1) * np.clip((.30 - L) / .10, 0, 1); return np.clip(o * (1 - b) + (o * [1.50, 1.28, 1.12] + [.010, .005, .002]) * b, 0, 1)
D.grade = grade
D.SHEETS = {'cuirass': (4096, 4096), 'gauntlets': (2048, 2048), 'boots': (2048, 2560)}
D.PLACE = dict(robe=(4, 4), cowl=(2816, 4), tunic=(2816, 716), collar=(2816, 1818), buckle=(2816, 2080), star=(3328, 2080), brooch=(2816, 2342), sleeve=(4, 2316), legs=(1216, 2316), tasset=(1928, 2316), panel=(2360, 2602), plate1=(4, 3228), plate2=(776, 3228), plate3=(1548, 3360))
def paint_glove():
    w, h = D.GLOVE['size']; q = np.linspace(0, 1, w // 2)[None]; z = 68.4 - np.linspace(0, 1, h)[:, None] * 11.6; f = lambda a, b: D.tap('side', np.broadcast_to(a, (h, w // 2)).astype(np.float32), np.broadcast_to(b, (h, w // 2)).astype(np.float32)); a = f(-.5 + q * 6.4, z)
    tri = lambda x, L: np.abs((x % (2 * L)) - L); b = f(.8 + tri(q * 8, 3.6), 61.9 + tri(np.linspace(0, 1, h)[:, None] * 12, 1.2)); b = b * np.median(L_(a)) / max(np.median(L_(b)), 1e-3) ; Lq = L_(a); hand = np.clip((cv2.GaussianBlur((np.abs(a - np.array([.46, .46, .46])).max(2) > .12).astype(np.float32), (0, 0), 7) - .6) * 5, 0, 1)[..., None]; return np.hstack([a * hand + b * (1 - hand), b * .9])
D.paint_glove = paint_glove
_shape = D.shape
def shape(name, V, sex='m', wt=1.):
    b = name.replace('_r', ''); V = V.copy(); f = sex == 'f'; t = 1. - (0 if wt else .07)
    if b in ('robe', 'star', 'cowl', 'collar', 'tasset', 'panel', 'brooch', 'buckle'):
        x, y, z = V.T; k = np.interp(z, [18, 50, 66, 78, 85, 92, 100, 110, 118], [1., .98, .97, .93, .89, .88, .90, .92, .95]) if f else 1.; e = np.interp(z, [18, 60, 80], [1., .985, t]); V[:, 0] = x * k * e; V[:, 1] = y * (np.interp(z, [18, 60, 85, 100, 118], [1., .97, .91, .93, .96]) if f else 1.) * e
        if f and b in ('robe', 'brooch'): V[:, 1] += np.clip(y / 5, 0, 1) * 2.0 * np.exp(-((z - 99.5) / 7) ** 2) * np.clip(1.25 - ((np.abs(x) - 5.) / 8) ** 2, 0, 1)
        if f and b == 'collar': V[:, 0] *= .80; V[:, 1] = (V[:, 1] + 1.3) * .82 - 1.5
        return V
    return _shape(name, V, sex, wt)
D.shape = shape
D.GROUP = dict(robe='Robe', star='Star', cowl='Cloth', collar='Cloth', sleeve='Sleeve', sleeve_r='Sleeve', panel='Panel', panel_r='Panel')
import robecloth; D.CLOTH, D.SETNAME, D.CLOTHXML = robecloth, 'battlemage', 'BattlemageRobe.xml'
D.EMIT, D.PALE = '0.34,0.62,1.0', (84, 142, 232)                          # (Tier I: "its runes and stars glow blue")
_weigh = D.Rig.weigh
def weigh(s, part, V):
    n = part['name'].replace('_r', ''); as_ = lambda src, nm='x': _weigh(s, dict(part, src=src, name=nm), V)
    if n == 'robe':                                                              # (over the shoulders with the back and chest; below the belt Skyrim's own skirt bones where there is no cloth physics)
        b = as_('mantle') ; c = as_('cuirass'); u = np.clip((V[:, 2] - 92) / 8, 0, 1)[:, None]; b = b * u + c * (1 - u); k = np.clip((V[:, 2] - 72) / 12, 0, 1)[:, None]; return b * k + as_('skirt') * (1 - k)
    if n == 'panel': k = np.clip((V[:, 2] - 70) / 8, 0, 1)[:, None]; return as_('cuirass') * k + as_('skirt') * (1 - k)
    if n == 'tasset': q = as_('cuirass'); q = np.repeat(q[V[:, 2] > 74].mean(0)[None], len(V), 0); k = np.clip((V[:, 2] - 66) / 10, 0, 1)[:, None]; return q * k + as_('skirt') * (1 - k) * .5 + q * (1 - k) * .5
    if n == 'star': return np.repeat(as_('cuirass').mean(0)[None], len(V), 0)
    if n in ('cowl', 'collar'): return as_('mantle')
    return _weigh(s, part, V)
D.Rig.weigh = weigh
if __name__ == '__main__':
    if 'bake' in sys.argv: D.bake(); import magebracer; magebracer.run(W)
    if 'gnd' in sys.argv: D.gnd('battlemage')
    if 'mist' in sys.argv:                                                      # (Tier II: "blue mist + fine sparks off the robe") feet at the origin, facing +y; pushed along by src/DoomFx.inl SetMist
        import robecloth as K_; from doommoves import sysd, psys; r = np.random.default_rng(21); z_ = 18 + 84 * r.random(700) ** 1.5; q_ = r.uniform(-1, 1, 700); P_ = np.array([K_.at(a, b) for a, b in zip(q_, z_)]); P_[:, :2] *= 1.05
        BL, DP = (.46, .68, 1.), (.16, .34, .92)
        psys('robe_mist', [sysd('PSYS_mist', 'mist', P_, 26, (2.2, .5), (7.5, 2.4), (5, 3), 5., DP, .34, 1.1, (0, 0, 1), None, (.3, .5), (.5, 1.9)), sysd('PSYS_mote', 'mote', P_, 60, (1.7, .5), (.30, .10), (9, 5), 9., BL, 1.0, 1.9, None, None, (.2, .5), (1, .4))])
    if 'textures' in sys.argv: D.textures()
    if 'nif' in sys.argv: D.nifs()
    if 'cape' in sys.argv: D.cape()
    if 'look' in sys.argv or 'close' in sys.argv:
        import armview as A; from PIL import Image; import json
        T = {pc: (cv2.cvtColor(cv2.imread(str(W / f'{pc}_d.png'), -1), cv2.COLOR_BGRA2RGBA), cv2.imread(str(W / f'{pc}_n.png'))[..., ::-1].copy()) for pc in D.SHEETS}; V_ = ROOT / 'build/vanilla/meshes/actors/character/character assets'
        for sx in ('m', 'f') if 'both' in sys.argv else ('m',):
            G = D.geometry(sx); print(sum(len(g['F']) for g in G)); S = [A.Shape(g['V'], g['F'], g['UV'], *T[g['piece']], N=g['N'], rough=.12 if g['name'].replace('_r', '') in ('robe', 'cowl', 'sleeve', 'legs') else .6) for g in G]; hv, hf, hu, hn, _ = D.hands(sx); S.append(A.Shape(hv, hf, hu, *T['gauntlets'], N=hn)); fe = '' if sx == 'm' else 'fe'
            for f, t, o in ((f'{fe}malehead', 'build/ngt/g/' + ('MaleHead.dds' if sx == 'm' else 'femalehead.dds'), 0), (f'eyes{fe}male', 'build/vanilla/textures/actors/character/eyes/eyegrey.dds', 1)):
                for V, F, UV in D.skin_shapes(V_ / f'{f}.nif').values(): S.append(A.Shape(V + np.array([0, -1.5, 120.3]) * o, F, [1, 0] * UV + [0, 1] - [0, 1] * UV, np.asarray(Image.open(ROOT / t).convert('RGB')), rough=.15))
            if 'zoom' in sys.argv: cv2.imwrite(str(W / f'zoom_{sx}.png'), np.vstack([np.hstack([A.view(S, y, (860, 700), at=c, dist=75, expo=1.25) for y, c in ((0, (0, 0, 106)), (50, (0, 0, 104)), (-70, (0, 0, 104)))]), np.hstack([A.view(S, y, (860, 700), at=c, dist=75, expo=1.25) for y, c in ((180, (0, 0, 102)), (20, (0, 0, 10)), (0, (22, 0, 76)))])]))
            if 'close' in sys.argv: cv2.imwrite(str(W / f'close_{sx}.png'), np.vstack([np.hstack([A.view(S, y, (860, 760), at=(0, 0, 100), dist=150, expo=1.25) for y in (0, 50, 180)]), np.hstack([A.view(S, y, (860, 760), at=(0, 0, 24), dist=150, expo=1.25) for y in (0, 50, -90)])])); continue
            cv2.imwrite(str(W / f'look_{sx}.png'), np.hstack([A.view(S, y, (680, 1300), expo=1.25) for y in (0, 40, -90, 180)]))
