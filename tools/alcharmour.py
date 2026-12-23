"""The Alchemist Set (Noah, Dec 23: "I like B for the alchemist armor set", its views "Yes looks good", tiers "follow the other classes", bonuses "Yes correct"): references/alchemist/armor_*.png
made the Doomcaller's way (tools/doomarmour.py) with the Necromancer's pieces to build on (tools/necroarmour.py): leaf-bronze plate grown green with age, a serpent's head on the left shoulder
(tools/serpenthead.py, carved solid), a torn green hood, scarf and shawl, a bandolier of corked vials, quilted sleeves and skirt, embroidered cloths on real cloth physics (tools/leafcloth.py).

    python3 tools/alcharmour.py bake | look [both] [close] | reel | textures | nif | cape"""
import sys, pathlib
import numpy as np, cv2
import necroarmour as A, doomarmour as D, bonekit as K
from doomarmour import I, loft, gnorm, rag, up, nmap, L_, arm_ring, body, sp
ROOT = D.ROOT; A.W = D.W = K.W = W = ROOT / 'build/alcharmour'; D.REF = ROOT / 'references/alchemist'
D.TXD = 'textures\\CurseOfAlduin\\armour\\alchemist\\'
A.CAL.clear(); A.CAL.update(front=(11.38, 507.5, 1475), side=(11.62, 498, 1500), back=(11.42, 511, 1474)); CAL = A.CAL
A._v.clear(); A._m.clear(); A.clothmask.clear(); DS = 2.; sg = np.sign; box = A.box
A.RUNE = dict(front=[box(-10.6, 10.6, 79, 103), [(-12.6, 83), (0, 78.2), (10.6, 83), (10.8, 80), (0, 74), (-12.4, 80)], box(-3.4, 4., 25, 67), box(-7.6, -3.4, 33, 77), box(3.8, 7., 33, 77), [(18, 84), (24, 88), (26.4, 82), (27, 72), (21, 72)], [(9, 45), (18, 45), (18.6, 12), (10, 12)], [(9.4, 113), (22, 109), (22, 100), (12, 99)]],
              side=[[(-11, 87), (-2.4, 85), (-1.6, 72), (-8, 71)], box(-7, 1, 62, 70), box(-1, 9, 72, 83), [(-12.4, 110), (0, 110), (1, 102), (-7, 96), (-12, 100)], box(0, 5, 45, 66), [(-6, 34), (7, 45), (3, 10), (-6, 9)]],
              back=[box(-8, -3, 28, 77), box(3, 8, 28, 77), box(-11, 11, 79, 83), [(-26, 86), (-19, 83), (-22, 71), (-28, 72)], box(-19, -11, 11, 34)])
A.TRIM = dict(front=[box(-12, 12, 73, 104), [(15, 84), (24, 89), (28, 82), (28, 70), (20, 70)], [(8, 47), (19, 47), (20, 8), (8, 8)], [(8, 116), (24, 110), (24, 94), (10, 98)], box(-16, -8, 96, 106), box(8, 16, 63, 79)],
              side=[[(-13, 89), (-1.4, 86), (-1, 62), (-10, 62)], box(-2, 11, 66, 84), box(-13, 2, 95, 112), [(-9, 35), (8, 47), (5, 8), (-7, 7)]], back=[box(-12, 12, 78, 84), box(-23, -9, 97, 116), [(-28, 88), (-17, 84), (-20, 70), (-29, 70)], box(-20, -9, 7, 36)])
_str = A.strokes
def strokes(n, a, which):
    """only the bronze lines: warm and bright against the green"""
    m = _str(n, a, which); b, g, r = [cv2.GaussianBlur(a[..., c].astype(np.float32), (0, 0), 1.2) for c in range(3)]; return m * np.clip((r - b - 14) / 30, 0, 1)
A.strokes = strokes
def leaf(base, tip, w, out, cup=.35, n=26, m=15, side=None, bend=0.):
    """a bronze leaf: a midrib raised, its blade cupped, from its stem to its point"""
    b, e = np.array(base, float), np.array(tip, float); out = np.array(out, float); out /= np.linalg.norm(out); t = np.linspace(0, 1, n)[:, None]; s = np.linspace(-1, 1, m)[None]; d = e - b; L = np.linalg.norm(d); c = np.cross(d, out) if side is None else np.array(side, float); c /= np.linalg.norm(c)
    hw = w * np.interp(t, [0, .06, .22, .45, .70, .88, 1], [.10, .30, .80, 1., .74, .34, .02]); C = b + d * t + out * (bend * np.sin(np.pi * t)); return C[:, None, :].reshape(n, 1, 3) + c * (s * hw)[..., None] + out * ((.42 * np.exp(-(s / .10) ** 2) + cup * (1 - np.abs(s) ** 1.6) * hw / w) * np.clip(t * 6, 0, 1))[..., None]
def onbody(x, z, off, front=True):
    a, f, bk = body(z); a, f, bk = a * I(z, (107, .60), (104.5, .82), (102, .94), (98, .99), (88, .98), (78, 1)), f, bk; q = np.clip(1 - np.abs(x / (a * 1.03)) ** 2.4, 0, 1) ** (1 / 2.4); y = f * q if front else bk * q
    return y + (off if front else -off)
SPINE_ = {}
VF = [((-13.2, 89.6), (-11.5, 84.4)), ((-11.3, 91), (-8.8, 86)), ((-8.7, 92.8), (-6, 88)), ((-5.5, 94.8), (-2.8, 90.2)), ((-2.6, 97.2), (.5, 92.7)), ((.1, 99.6), (3.1, 95.2)), ((2.7, 101.8), (5.8, 97.5)), ((5.1, 104.1), (8., 100.1)), ((7.3, 106.1), (9.9, 102.4))]
VB = [((11.2, 91), (8.7, 86)), ((8.3, 93), (5.6, 88.4)), ((5.5, 95.2), (2.8, 90.6)), ((2.3, 97.6), (0, 93)), ((-.7, 99.9), (-3.4, 95.2)), ((-4., 102.1), (-6.8, 98)), ((-7., 104.2), (-9.5, 100.6))]
def strapline(n=200):
    """the bandolier's middle: up the chest from under the right arm, over the left shoulder, down the back, round under the arm again"""
    P = [(12.6, 3.6, 86.6)] + [(-h, onbody(-h, z, .75), z) for h, z in ((-10.6, 88.1), (-8, 89.9), (-4, 92.4), (0, 95.2), (4, 98.5), (7.6, 102.2))] + [(-10.2, 6.4, 106.2), (-11.2, .6, 110.4), (-10.6, -7., 108.2)] + [(h, onbody(h, z, .75, False), z) for h, z in ((-8, 103.4), (-4, 100), (0, 96.6), (4, 93.2), (8, 89.8), (11., 87.6))] + [(12.9, -2.6, 86.4)]
    from scipy.interpolate import CubicSpline; P = np.array(P + P[:1], float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; return CubicSpline(d, P, bc_type='periodic')(np.linspace(0, d[-1], n))
_p = []
_gy = {}
def clean(n, h, z):
    """(between the shreds the picture's own grey floor shows: never painted on the cloth)"""
    if n not in _gy: a = cv2.imread(str(D.REF / f'armor_{n}.png')).astype(np.float32); _gy[n] = cv2.dilate(((a.max(2) - a.min(2) < 16) & (a.mean(2) > 78)).astype(np.float32), np.ones((3, 3)))
    return (z > 34) | (A.pick(_gy[n], n, np.asarray(h, np.float32), np.asarray(z, np.float32)) < .3)
def pieces():
    if _p: return [dict(p) for p in _p]
    o = []
    def add(name, piece, P, size, masks, mir=False, tile='cloth', alpha=None, thick=0., relief=1., src=None, two=False, prim=None, warp=None, out=None, par=None, quad=None, every=False, sharp=None):
        n = gnorm(P); w = np.array([0, 1., 0]) if name in ('skirtf',) else np.array([0, -1., 0]) if name.startswith('cloak') else (P - P.reshape(-1, 3).mean(0)) * [1, 1, 0]
        if (n * (w if out is None else np.array(out, float))).sum() < 0: P = P[:, ::-1]; par = None if par is None else par[:, ::-1]
        d = dict(name=name, piece=piece, P=P, size=size, masks=masks, mir=mir, tile=tile, alpha=alpha, thick=thick, relief=relief, src=src or piece, two=two, prim=prim, warp=warp or {}, shift=None, par=par, quad=quad)
        if every: d['every'] = True
        o.append(d)
    none = lambda h, z: np.zeros(np.broadcast(h, z).shape, bool); yes = lambda h, z: np.ones(np.broadcast(h, z).shape, bool)
    # --- the arms: a quilted sleeve with its leather band, creased cloth at the elbow; the bracer
    z = np.r_[np.linspace(110.6, 104, 22)[:-1], np.linspace(104, 73.2, 89)]; xc, yc, a, b = arm_ring(z, D.ARM_OUT, D.ARM_IN, D.ARM_HF, D.ARM_HB); dm = np.sqrt(np.clip(1 - (np.clip(z - 103.4, 0, 9) / 7.3) ** 2, .0005, 1)); xc = xc - 2.2 * (1 - dm); k = dm * I(z, (113, .94), (97, .97), (94.2, 1.04), (91.6, 1.05), (91., .95), (89.5, .93), (86, .97), (73, .86)); P = loft(z, xc, yc, a * k, b * k, b * k, 64, 1.); t = np.linspace(-np.pi, np.pi, 64)[None]
    P = P + gnorm(P) * ((.34 * np.sin(z[:, None] * 1.7 + 2.2 * np.sin(t)) + .18 * np.sin(z[:, None] * 3.3 + 3 * np.cos(t))) * np.clip((90.6 - z) / 1.5, 0, 1)[:, None] * np.clip((z - 80) / 4, 0, 1)[:, None])[..., None]
    qz, qt = z[:, None] / 2.35, t * 4.1; P = P + gnorm(P) * (.17 * (np.abs(np.sin(np.pi * (qz + qt / np.pi))) ** .5 * np.abs(np.sin(np.pi * (qz - qt / np.pi))) ** .5 - .5) * np.clip((z - 94.6) / .6, 0, 1)[:, None])[..., None]
    ring = lambda z: arm_ring(np.clip(z, 80, 113), D.ARM_OUT, D.ARM_IN, D.ARM_HF, D.ARM_HB)
    def sf(h, z): xc, yc, a, b = ring(z); p = I(z, (112, 110), (100, 97.4), (94, 93.6), (86, 86), (80, 84)); c, w = I(p, (98, 16.8), (94, 16.9), (90, 17.2), (87, 18.4), (84, 19.)), I(p, (98, 4.), (92, 4.1), (88, 3.7), (84, 3.)); return sg(h) * (c + np.clip((np.abs(h) - xc) / a, -.92, .92) * w), p
    def sbk(h, z): xc, yc, a, b = ring(z); p = I(z, (112, 110), (100, 97), (94, 93.2), (86, 86), (80, 84)); c, w = I(p, (98, 17), (94, 17.8), (90, 18.), (87, 18.4), (84, 19.6)), I(p, (98, 4.), (92, 4.1), (88, 3.7), (84, 3.)); return sg(h) * (c + np.clip((np.abs(h) - xc) / a, -.92, .92) * w), p
    def ss(h, z): xc, yc, a, b = ring(z); p = I(z, (112, 108), (100, 95.6), (96, 95), (94, 93.6), (90, 89.8), (86, 88.6)); y = h + DS; return -6.8 + np.clip((y - yc) / b, -.9, .9) * 4.6, p
    add('sleeve', 'cuirass', P, (900, 860), dict(front=lambda h, z: (z < 97.8) & (z > 84.6), back=lambda h, z: (z < 96.4) & (z > 84.6), side=lambda h, z: (z < 95.4) & (z > 88.4)), mir=True, tile='trouser', relief=1.1, warp=dict(front=sf, side=ss, back=sbk))
    z = np.linspace(91.6, 72.3, 110); xc, yc, a, b = arm_ring(z, D.VAM_OUT, D.VAM_IN, D.VAM_HF, D.VAM_HB); P = loft(z, xc, yc, a, b, b, 88, 1.); t = np.linspace(-np.pi, np.pi, 88); w = np.clip(1 - np.arange(110)[:, None] / 18, 0, 1); out_ = np.clip(1.45 - np.abs(t - 1.45), 0, 1.45) / 1.45; P[..., 2] += w * (.8 * out_ - 5.6 * (1 - out_) ** 1.5)[None]
    P = P + gnorm(P) * [1, 1, 0] * (np.exp(-((np.arange(110)[:, None]) / 2.2) ** 2) * .30 + np.exp(-((109 - np.arange(110)[:, None]) / 2.4) ** 2) * .34 + .55 * np.exp(-((t - 1.5) / .16) ** 2)[None] * np.clip(np.arange(110)[:, None] / 8., 0, 1))[..., None]      # (its rolled rims; the ridge down its outside)
    VX = lambda z: arm_ring(z, D.VAM_OUT, D.VAM_IN, D.VAM_HF, D.VAM_HB); bz = lambda z: I(z, (92.8, 88.6), (89, 85.8), (84, 81.6), (76, 74.8), (72.3, 71.4))
    def bf(h, z): xc, yc, a, b = VX(np.clip(z, 72.3, 91.6)); p = bz(z); o_, n_ = I(p, (88, 24.6), (85, 25.8), (82, 26.4), (76, 26.6), (71, 27.2)), I(p, (88, 23.4), (86, 21.8), (83.6, 17.2), (81, 16.4), (78, 18.2), (74, 20.6), (71, 21.8)); return sg(h) * ((o_ + n_) / 2 + np.clip((np.abs(h) - xc) / a, -1, 1) * (o_ - n_) / 2 * .95), p
    def bb(h, z): xc, yc, a, b = VX(np.clip(z, 72.3, 91.6)); p = bz(z) - .4; o_, n_ = I(p, (87, 25.6), (84, 26.8), (80, 27.4), (76, 27.8), (71, 28.2)), I(p, (87, 24.4), (85, 21.4), (82.6, 18), (79, 18.4), (76, 20.), (71, 22.6)); return sg(h) * ((o_ + n_) / 2 + np.clip((np.abs(h) - xc) / a, -1, 1) * (o_ - n_) / 2 * .95), p
    def bs(h, z): xc, yc, a, b = VX(np.clip(z, 72.3, 91.6)); p = bz(z) + .3 * np.clip((z - 80) / 10, 0, 1); f_, b_ = I(p, (88.4, -8.2), (86, -4.8), (84, -3.), (82, -2.2), (78, -2.), (74, -1.8), (71, -1.4)), I(p, (88.4, -9.4), (86, -11.), (83, -12), (79, -11.2), (75, -9.6), (71, -7.8)); return (f_ + b_) / 2 + np.clip((h + DS - yc) / b, -1, 1) * (f_ - b_) / 2 * .95, p
    add('vambrace', 'gauntlets', P, (1300, 1500), dict(front=yes, back=yes, side=yes), mir=True, tile='steel', thick=.35, relief=1.1, prim='side', warp=dict(front=bf, back=bb, side=bs))
    # --- the serpent's shoulder: two bronze leaves hang under the head (the head itself: serpenthead.py)
    def worn(name, old, w, out, view, warp, P, thick, new_out):
        """(Dec 23: "a bunch of floating parts") a leaf seated on what is under it, its paint still read from its own place in the picture"""
        Q = leaf(*old, w, out, bend=.5); h = dict(front=-Q[..., 0], side=Q[..., 1] - DS, back=Q[..., 0])[view]; a_, z_ = [np.broadcast_to(q, h.shape).astype(np.float32) for q in warp(h, Q[..., 2])]; n_, m_ = a_.shape
        qm = lambda s_, v: tuple(cv2.remap(q, (np.asarray(s_) * (m_ - 1)).astype(np.float32), (np.asarray(v) * (n_ - 1)).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) for q in (a_, z_)); g = np.dstack(np.meshgrid(np.linspace(0, 1, P.shape[1]), np.linspace(0, 1, P.shape[0])))
        add(name, 'cuirass', P, (260, 460), dict(front=none, side=none, back=none) | {view: yes}, tile='steel', thick=thick, relief=.9, src='cuirass', out=new_out, par=g, every=True); o[-1]['qn'], o[-1]['qmap'] = view, qm
    for i, (b_, e_, w, out, view, wp, ph) in enumerate([((-14.6, 3.2, 102.4), (-19.4, 4.6, 96.6), 2.5, (-.55, 1, .15), 'front', lambda h, z: (14.4 + (h - 14.6) * 1.05, 102 + (z - 102.4) * .95), 74), ((-14.6, 3.2, 102.4), (-19.4, 4.6, 96.6), 2.5, (-.55, 1, .15), 'front', lambda h, z: (14.4 + (h - 14.6) * 1.05, 102 + (z - 102.4) * .95), 36),
            ((-19., -4.6, 102.6), (-24.2, -5.4, 95.2), 3.1, (-1, 0, .2), 'side', lambda h, z: (-2.2 + (h + 7.) * .62, 101.8 + (z - 102.6) * .88), 0), ((-18.4, -9.4, 103.), (-22.8, -12.4, 96), 3., (-.8, -.6, .2), 'back', lambda h, z: (-15.2 + (h + 19.4) * .9, 104.5 + (z - 103) * 1.02), -38), ((-14.6, -12., 104.), (-17.4, -15.4, 97.6), 3., (-.2, -1, .2), 'back', lambda h, z: (-13.6 + (h + 15.) * .9, 105.4 + (z - 104) * .98), -76)]):
        c_, s_ = np.cos(np.radians(ph)), np.sin(np.radians(ph)); at_ = lambda z, k: (lambda q: np.array([-(q[0] + c_ * (q[2] + k)), q[1] + s_ * (q[3] + k), z]))([float(x) for x in arm_ring(z, D.ARM_OUT, D.ARM_IN, D.ARM_HF, D.ARM_HB)]); n_ = np.array([-c_, s_, .12]); lay = .22 * (i % 2)
        worn(f'sleaf{i + 1}', (b_, e_), w, out, view, wp, leaf(at_(102.4, -.5 + lay), at_((94.6, 93.6, 93.2, 93.6, 94.6)[i], .5 + lay), 2.6, n_, cup=-.30, bend=.45), .22, n_)
    # --- the plate: leaf-bronze over the chest, quilted cloth at the back
    z = np.linspace(107, 76.8, 118); a, f, bk = body(z); nk = I(z, (107, .56), (104.5, .80), (102, .93), (98, .99), (88, .97), (78, 1)); P = loft(z, 0, 0, a * nk, f * I(z, (107, .74), (104, .93), (101, 1), (78, 1)), -bk * I(z, (107, .74), (102, 1), (78, 1)), 160, .88); th = np.linspace(-np.pi, np.pi, 160)[None]
    P[..., 1] += (.9 * np.exp(-(P[..., 0] / .8) ** 2) * np.clip((103 - z[:, None]) / 3, 0, 1)) * (P[..., 1] > 0); arch = 84.6 + 5.6 * np.clip(1 - np.abs(P[..., 0]) / 9, 0, 1); qq = (np.cos(th) < -.35) & (P[..., 2] < 92.5)
    P = P + gnorm(P) * ((np.abs(np.sin(np.pi * (P[..., 2] / 2.5 + P[..., 0] / 3.4))) ** .5 * np.abs(np.sin(np.pi * (P[..., 2] / 2.5 - P[..., 0] / 3.4))) ** .5 - .4) * .3 * qq)[..., None]
    tw = lambda h, z: (h * I(z, (107, .84), (100, .90), (90, .93), (80, .96)) - .3, I(np.minimum(z, 103.4), (76.8, 79.9), (82, 82.6), (86, 86), (104, 104))); tb = lambda h, z: (h * .95, I(z, (107, 98), (98, 96.6), (92, 91.4), (84, 84.4), (79, 83.6)))
    tun = P.copy()
    add('tunic', 'cuirass', P, (1600, 1150), dict(front=lambda h, z: (np.abs(h) < 10.6) & (z < 102.6) & (z > 80.2 + .40 * np.abs(h)) & (np.abs((h + 11.5) * .625 - (z - 87.)) > 4.4), back=lambda h, z: (np.abs(h) < 11.) & (z < 97) & (z > 83.4) & (np.abs((h - 9.9) * -.773 - (z - 88.6)) > 4.6), side=none), tile='veins', relief=1.5, warp=dict(front=tw, back=tb, side=lambda h, z: ((h + DS) * .82 - 1.2, z)))
    # --- the belt: a broad band that dips to a point in front, a plaque behind
    t = np.linspace(-np.pi, np.pi, 176); fr = np.clip(np.cos(t), 0, 1); X_ = 11.6 * np.sin(t); dip = np.clip(1 - np.abs(X_) / 11.6, 0, 1) * (np.cos(t) > 0); top = 83.4 - 5.2 * dip - .5 * (np.cos(t) < 0); bot = 80. - 6.4 * dip - .9 * (np.cos(t) < 0) - 1.0 * np.exp(-(np.angle(np.exp(1j * (t - np.pi))) / .16) ** 2); v = np.linspace(0, 1, 26)[:, None]; Z = top + (bot - top) * v; a, f, bk = body(np.clip(Z, 79, 110)); fl = 1 + .035 * np.clip((79 - Z) / 5, 0, 1); lip = .95 + .42 * np.maximum(np.exp(-(v / .10) ** 2), np.exp(-((1 - v) / .10) ** 2)) + .5 * np.exp(-(np.angle(np.exp(1j * (t - np.pi))) / .22) ** 2)[None]
    c, s_ = sp(np.cos(t), .9)[None], sp(np.sin(t), .9)[None]; P = np.dstack([a * fl * s_, np.where(c > 0, f * fl * c, -bk * c), Z]); nn = np.dstack([np.broadcast_to(s_, Z.shape), np.broadcast_to(c, Z.shape), 0 * Z]); nn /= np.linalg.norm(nn, axis=2, keepdims=True); P = P + nn * lip[..., None]; P[..., 1] += .75 * dip[None] * np.clip(P[..., 1] / 6, 0, 1)
    add('belt', 'cuirass', P, (2000, 330), dict(front=yes, back=lambda h, z: np.abs(h) < 11.4, side=yes), tile='trouser', thick=.6, relief=1.6, src='cuirass', warp=dict(front=lambda h, z: (h * .93 - .35, z + .1), back=lambda h, z: (h * .93, z + .1), side=lambda h, z: ((h + DS) * .86 - 1.2, z + .25)))
    # --- the bandolier, a leather strap with a rolled edge; its vials are their own solid pieces (alchparts.py)
    C = strapline(240); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); O = C * [1, 1, 0] - np.array([0, -.4, 0]); O[(C[:, 2] > 107)] += [0, 0, 14]; O /= np.linalg.norm(O, axis=1, keepdims=True); O = cv2.GaussianBlur(np.vstack([O, O, O]).astype(np.float32), (1, 31), 0, sigmaY=6)[240:480]; S = np.cross(T, O); S /= np.linalg.norm(S, axis=1, keepdims=True); O = np.cross(S, T); v = np.linspace(-1, 1, 15)
    prof = .28 * np.exp(-((np.abs(v) - .93) / .06) ** 2) - .10 * v ** 2; P = (C[None] + S[None] * (v * 2.75)[:, None, None] + O[None] * prof[:, None, None]); P[:, -1] = P[:, 0]
    ph_ = np.arctan2(tun[..., 0], tun[..., 1]); zt_ = tun[:, 0, 2]; gr_ = np.linspace(-np.pi, np.pi, 361); RT = np.stack([np.interp(gr_, *(lambda k, q: (np.r_[q[k][-1] - 2 * np.pi, q[k], q[k][0] + 2 * np.pi], np.r_[r_[k][-1], r_[k], r_[k][0]]))(np.argsort(q), q)) for q, r_ in zip(ph_, np.hypot(tun[..., 0], tun[..., 1]))]).astype(np.float32); RT = cv2.GaussianBlur(cv2.dilate(RT, np.ones((3, 9))), (0, 0), 2.5)
    r0 = np.hypot(P[..., 0], P[..., 1]); rw = cv2.remap(RT, ((np.arctan2(P[..., 0], P[..., 1]) + np.pi) / (2 * np.pi) * 360).astype(np.float32), np.interp(P[..., 2], zt_[::-1], np.arange(len(zt_))[::-1]).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) + .50 + prof[:, None]; k_ = np.clip((104.5 - P[..., 2]) / 3.5, 0, 1); P[..., :2] *= (1 - k_ + k_ * rw / r0)[..., None]
    add('strap', 'cuirass', P, (2400, 220), dict(front=none, back=none, side=none), tile='trouser', thick=.45, relief=.9, src='cuirass', out=np.repeat(O[None], 15, 0), every=False, warp=dict(front=lambda h, z: (h, z), side=lambda h, z: (h + 1.4, z)))
    # --- the shawl: torn cloth over the right shoulder and across the back
    from scipy.interpolate import PchipInterpolator as PC
    top = np.array([(6.4, 9.6, 107.6), (10.6, 8.6, 109.), (15.2, 4.4, 110.8), (17.2, -3., 111.6), (15.4, -10., 110.8), (9., -13.4, 109.8), (0, -14.2, 109.2), (-8.6, -13., 108.2)], float); bt = np.array([(8.6, 11.6, 103.4), (15., 11.2, 100.4), (22., 6.4, 97.), (25.6, -3.4, 94.4), (24., -13., 94.4), (14.4, -17.6, 95.4), (3.4, -16.8, 97.6), (-9., -14.2, 102.6)], float); q = np.linspace(0, 1, 8); u = np.linspace(0, 1, 190); Tp, Bt = PC(q, top)(u), PC(q, bt)(u)
    v = np.linspace(0, 1, 60)[:, None, None]; M = np.concatenate([Bt[:, :2] * .97 + Tp[:, :2] * .03, Tp[:, 2:] - 1.4], 1); P = (1 - v) ** 2 * Tp + 2 * v * (1 - v) * M + v ** 2 * Bt; fo = np.sin(u * 47 + 2.2 * np.sin(u * 13))[None] * .55 * v[..., 0] ** .8 + .3 * np.sin(u * 91 + 3 * v[..., 0])[None][0] * v[..., 0]; P = P + gnorm(P) * fo[..., None] * np.sign((gnorm(P) * (P - [0, -3, 100]))[..., :2].sum())
    def asw(_, __, P):
        n = P.shape[1]; m = P.shape[0]; v = np.linspace(0, 1, m)[:, None]; g = np.linspace(0, 1, n); e = 1 - rag(n, .34, 61, n / 26)[None] - .12 * rag(n, 1, 7, n / 90)[None] - .10 * np.exp(-((g - .02) / .03) ** 2)[None]; r = np.random.default_rng(12); h = np.zeros((m, n), bool)
        for _ in range(11): cx, cy, a_, b_ = r.uniform(.05, .95), r.uniform(.45, .85), r.uniform(.004, .010), r.uniform(.02, .06); h |= ((g[None] - cx) / a_) ** 2 + ((v - cy) / b_) ** 2 < 1
        return (v < e) & ~h
    add('shawl', 'hood', P, (1900, 640), dict(front=lambda h, z: (h < -11.) & (z > I(h, (-25, 100), (-20, 99), (-16, 103), (-11, 105.6))) & (z < 109.6), back=lambda h, z: (h > -9.4) & (z > I(h, (-9, 104.6), (0, 101), (8, 97), (22, 98))) & (z < 108.6), side=lambda h, z: none(h, z)), alpha=asw, two=True, relief=1.5, src='mantle', out=P - [2, -2, 96], warp=dict(front=lambda h, z: (h * .93, z - .6), back=lambda h, z: (h * .90, z - .8)))
    for i, (b_, e_, w, nb, ne) in enumerate([((9., 11.4, 105.6), (8.3, 12., 100.4), 1.15, (8.2, 105.), (7.4, 98.8)), ((10.6, 11.6, 105.4), (12.3, 12.6, 97.2), 1.75, (9.6, 104.6), (9.7, 95.6)), ((12.2, 11.6, 105.), (15.4, 12.4, 97.8), 1.75, (11., 103.8), (11.3, 96.4))]):
        y_ = lambda x, z: float(onbody(x, z, .55 + .22 * i)); B_, E_ = np.array([nb[0], y_(*nb), nb[1]]), np.array([ne[0], y_(*ne), ne[1]]); m_ = (B_ + E_) / 2; n_ = np.array([.10 + .34 * i, 1, .05]); worn(f'cleaf{i + 1}', (b_, e_), w, (.12, 1, .05), 'front', lambda h, z: (h + .1, z), leaf(B_, E_, w, n_, cup=.2, bend=max(0., y_(m_[0], m_[2]) - m_[1]) + .1), .2, n_)
    # --- the scarf: thick folds round the neck, lying on collar and shoulders
    sm = lambda q, s=7: cv2.GaussianBlur(q[None].astype(np.float32), (0, 0), s, borderType=cv2.BORDER_REPLICATE)[0].astype(float)
    PRS = np.array([(6.6, 113.8), (8.2, 113.2), (10., 111.8), (12., 110.6), (14.2, 109.6), (16., 108.), (16.6, 106.2)]); PRB = np.array([(9.4, 114.6), (10.4, 113.), (12., 111.6), (13.6, 110.), (14.6, 108.4), (15., 106.8), (14.6, 105.4)]); PRF = np.array([(6.6, 111.6), (7.8, 111.2), (9.2, 109.8), (10.6, 108.2), (11.6, 106.4), (11.8, 104.6), (11., 102.9)])
    q = np.linspace(0, 6, 84); C_ = lambda A_: np.stack([sm(np.interp(q, np.arange(7), A_[:, c]), 4) for c in (0, 1)], 1); s_, b_, f_ = map(C_, (PRS, PRB, PRF)); t = np.linspace(0, 2 * np.pi, 176)[None]; cb, cf = np.clip(-np.cos(t), 0, 1) ** 1.2, np.clip(np.cos(t), 0, 1) ** 1.2; cs = 1 - cb - cf; mix = lambda c: s_[:, None, c] * cs + b_[:, None, c] * cb + f_[:, None, c] * cf; R_, Z_ = mix(0), mix(1)
    P = np.dstack([R_ * np.sin(t), R_ * np.cos(t) - .6, Z_]); P[..., 0] = np.where(P[..., 0] < -9.2, -9.2 + (P[..., 0] + 9.2) * .14, P[..., 0]); nn = gnorm(P); nn = nn * np.where((nn * [0, 0, 1]).sum() > 0, 1, -1); ph = q[:, None] * 1.55 * np.pi + .55 * np.sin(t) + .5 * np.sin(2 * t + 1) + .28 * np.sin(5 * t); P = P + nn * ((.78 * (np.abs(np.sin(ph)) ** .7 - .5) + .2 * np.sin(q[:, None] * 13 + 2 * np.sin(t * 3))) * np.clip(q * 2, 0, 1)[:, None] * np.clip((6 - q) * 2.5, .25, 1)[:, None])[..., None]; P[:, -1] = P[:, 0]
    add('cowl', 'hood', P, (1700, 560), dict(front=lambda h, z: (np.abs(h) < 11.4) & (z > I(np.abs(h), (0, 103.4), (6, 105), (10, 107), (12, 109))) & (z < I(np.abs(h), (0, 109.6), (4, 110.4), (8, 110.8), (12, 111.6))), back=lambda h, z: (np.abs(h) < 11) & (z > 107) & (z < 113), side=lambda h, z: (z > I(h, (-14, 109), (-8, 111.8), (0, 111), (6, 106.4))) & (h > -11) & (z < I(h, (-10, 113.6), (0, 113), (6, 109)))), relief=1.2, two=True, thick=.0, src='mantle', out=[0, 0, 1.], warp=dict(front=lambda h, z: (h * .90 - .3, z), back=lambda h, z: (h * .86, z - .4), side=lambda h, z: ((h + DS) * .86 - 1.4, z)))
    # --- the hood
    z, aw, HF, HB, rx, ry = A.hoodrows(); rows = []; nt = 120; yc = (HF + HB) / 2 * .4
    for j_ in range(len(z)):
        t = np.linspace(-np.pi, np.pi, 721); c, s1 = sp(np.cos(t), .95), sp(np.sin(t), .95); pt = np.stack([aw[j_] * s1, yc[j_] + np.where(c > 0, (HF[j_] - yc[j_]) * c, (yc[j_] - HB[j_]) * c)], 1)
        if z[j_] < 126.5: side = pt[360:]; j = int(np.argmin(np.hypot(side[:, 0] - rx[j_], (side[:, 1] - ry[j_]) * .8))); arc = side[j:].copy(); w = np.clip(1 - np.arange(len(arc)) / 90, 0, 1)[:, None] ** 2; arc = arc + w * (np.array([rx[j_], ry[j_]]) - arc[0])
        else: arc = pt[360:].copy()
        d = np.r_[0, np.cumsum(np.hypot(*np.diff(arc, axis=0).T))]; g = np.linspace(0, d[-1], nt // 2); arc = np.stack([np.interp(g, d, arc[:, c]) for c in (0, 1)], 1); full = np.vstack([arc, (arc * [-1, 1])[::-1][1:]]); rows.append(np.c_[full, np.full(len(full), z[j_])])
    P = np.array(rows)[:, ::-1]; n = gnorm(P); vv = np.linspace(0, 1, len(z))[:, None]; g = np.linspace(-1, 1, P.shape[1])[None]; P = P + n * (np.clip((vv - .1) * 3, 0, 1) * (.26 * np.sin(g * 9 + vv * 14) + .20 * np.sin(vv * 30 + 5 * np.abs(g))) * np.clip((1 - np.abs(g)) * 5, 0, 1) + .22 * np.exp(-(g / .02) ** 2) * (vv > .08))[..., None]
    def ah(_, __, P): m, n = P.shape[:2]; e = np.arange(n); d = np.minimum(e, n - 1 - e)[None]; r = rag(m, n * .008, 77, m / 40)[:, None]; return (d >= r) | (P[..., 2] > 126.9)
    hz = lambda z: I(z, (134.3, 128.4), (130, 126.6), (126.8, 124.6), (122, 120.6), (118, 117.2), (112, 111.8)); aw_ = lambda q, z=z, aw=aw: np.interp(q, z[::-1], aw[::-1]); hs = lambda q, z=z, HF=HF, HB=HB: (np.interp(q, z[::-1], HF[::-1]), np.interp(q, z[::-1], HB[::-1]))
    hw_ = lambda h, q: (h / aw_(q) * I(hz(q), (128.4, .8), (127.6, 2.6), (125, 5.0), (122, 6.4), (118, 7.8), (114, 9.), (111, 9.)) - .35, hz(q)); hb_ = lambda h, q: (h / aw_(q) * I(hz(q), (128, .8), (126.6, 3.), (124, 4.8), (120, 6.4), (116, 7.8), (113, 8.4)), hz(q) - .6)
    def hsd(h, q): f1, b1 = hs(q); p = hz(q) - .6; pf, pb = I(p, (127.6, 1.2), (126, 5.6), (123.8, 9.), (121, 5.8), (118, 4), (114, 1.6), (111, 1.6)), I(p, (127.6, -2.4), (126, -5.0), (123, -6.4), (120, -7.), (116, -8.2), (111, -10.)); u = (h + DS - b1) / (f1 - b1); return pb + u * (pf - pb), p
    add('hood', 'hood', P, (1900, 1080), dict(front=lambda h, z: (np.abs(h + .35) < 8.6) & (np.abs(h + .35) > I(z, (124.6, 0), (123.6, 1.8), (120, 4.6), (116, 7.2), (113, 8.8))) & (z > 113.6), back=lambda h, z: (z > 114.6), side=lambda h, z: (z > I(h, (-9, 115.6), (-4, 115.2), (0, 113.4))) & (h < I(z, (124, 8.2), (121, 5.2), (118, 3.6), (114, 1.2)))), alpha=ah, two=True, thick=.3, relief=1.2, src='hood', warp=dict(front=hw_, back=hb_, side=hsd))
    # --- the skirt: quilted cloth to the thighs with a studded hem; the embroidered cloths over it
    import leafcloth as LC
    z = np.linspace(81.5, 50.4, 110); t = np.linspace(-np.pi, np.pi, 176); P = loft(z, 0, 0, I(z, (81.5, 11.6), (76, 13.2), (66, 16.1), (50, 17.7)), I(z, (81.5, 10.4), (76, 11.), (66, 11.9), (50, 12.5)), I(z, (81.5, 9.6), (76, 10.6), (66, 12.2), (50, 13.)), 176, .76); qz, qx = z[:, None] / 4.3, t[None] * 3.6
    band = np.clip((53.4 - z) / .3, 0, 1)[:, None]; P = P + gnorm(P) * (.42 * (np.abs(np.sin(np.pi * (qz + qx / np.pi * 1.6))) ** .5 * np.abs(np.sin(np.pi * (qz - qx / np.pi * 1.6))) ** .5 - .4) * (1 - band) + .35 * band)[..., None]; P[..., 2] -= 1.6 * np.clip(np.abs(np.sin(t)) - .3, 0, 1)[None] * np.clip((60 - z) / 9, 0, 1)[:, None]
    refl = lambda q, a, b: a + np.abs((q - a) % (2 * (b - a)) - 0 - (b - a)) * -1 + (b - a)
    add('gamb', 'cuirass', P, (1700, 760), dict(front=lambda h, z: (np.abs(h) > 8.8) & (np.abs(h) < 12.6) & (z < 53.6) & (z > 50.6), back=none, side=none), tile='quilt', relief=1.4, src='skirt', two=True, warp=dict(front=lambda h, z: (sg(h) * refl(np.abs(h) * .95, 9., 12.4), z)))
    EF = [(-9, 31.8), (-8, 31.4), (-7.2, 26.5), (-6.4, 22), (-5.4, 27), (-4, 26), (-3, 19.8), (-2, 21), (-.6, 15.6), (.8, 19), (2, 21.4), (3.2, 24), (4.6, 21.2), (5.8, 25.6), (6.8, 27), (7.4, 31), (9, 31.8)]
    z = np.linspace(79.6, 14.6, 150); u = np.linspace(-1, 1, 110); hw, fy = LC.fhalf(z), LC.fronty(z); X = hw[:, None] * u[None]; Y = fy[:, None] - LC.fwrap(z)[:, None] * np.abs(u[None]) ** 2.2; fall = np.clip((76 - z) / 30, 0, 1)[:, None]; Y = Y + fall * (.30 * np.sin(u * 7.5 + 1) + .16 * np.sin(u * 17))[None]; fw = lambda h, z: (h / LC.fhalf(z) * I(z, (80, 7.4), (60, 7.9), (31, 8.4), (14, 8.6)) - .4, z)
    def af(_, __, P): h, zz = fw(-P[..., 0], P[..., 2]); n = P.shape[1]; e = np.interp(h[-1], *zip(*EF)) - rag(n, 1.5, 9, n / 60); return (zz > e[None]) & (zz < 74.4 + 6.4 * np.abs(P[..., 0]) / 11.6)
    add('skirtf', 'cuirass', np.dstack([X, Y, np.repeat(z[:, None], 110, 1)]), (900, 2700), dict(front=lambda h, z: (z < I(np.abs(h), (0, 73.4), (8, 77.4))) & (z > 20) & clean('front', h, z), back=none, side=none), alpha=af, two=True, relief=.9, src='skirt', warp=dict(front=fw), every=True)
    EB = [(-11, 28), (-9.6, 27), (-8, 23.6), (-6, 24), (-4.4, 20), (-3, 17.4), (-1.8, 15.2), (-.6, 22), (-.2, 26), (0, 47.5), (.6, 34), (1.0, 26.6), (2, 22), (3.4, 18), (4.8, 21.6), (6.4, 22), (8, 25), (10, 27.4), (11, 28)]
    z = np.linspace(79.4, 14, 150); u = np.linspace(-1, 1, 130); X = LC.bhalf(z)[:, None] * u[None]; Y = LC.backy(z)[:, None] + LC.bwrap(z)[:, None] * np.abs(u[None]) ** 2.2; fall = np.clip((76 - z) / 30, 0, 1)[:, None]; Y = Y + fall * (.34 * np.sin(u * 9 + 1) + .2 * np.sin(u * 21))[None]; bw = lambda h, z: (h / LC.bhalf(z) * I(z, (80, 7.6), (60, 8.9), (30, 10.2), (14, 10.4)) + .2, z)
    def ab(_, __, P): h, zz = bw(P[..., 0], P[..., 2]); n = P.shape[1]; e = np.interp(h[-1], *zip(*EB)) - rag(n, 1.5, 19, n / 60); return (zz > e[None]) & (zz < 79.) & ~((np.abs(h - .35) < np.clip((47.5 - zz) / 30, 0, 1) * .9) & (zz < 47.5))
    add('cloakb', 'cuirass', np.dstack([X, Y, np.repeat(z[:, None], 130, 1)]), (1050, 2700), dict(front=none, side=none, back=lambda h, z: (z < 77.6) & (z > 20) & clean('back', h, z)), alpha=ab, two=True, relief=.9, src='skirt', warp=dict(back=bw), every=True)
    z = np.linspace(79.4, 36, 110); u = np.linspace(-1, 1, 90); P = np.stack([LC.ats(a_, z) for a_ in u], 1); fall = np.clip((76 - z) / 26, 0, 1)[:, None]; P = P + gnorm(P) * (fall * (.42 * np.sin(u * 11 + .8) + .22 * np.sin(u * 23))[None])[..., None]
    sdw = lambda h, z: (I(z, (80, -3), (60, -2.2), (40, -2.2)) + (h + DS - LC.smid(z)) / LC.shalf(z) * I(z, (80, 3.4), (60, 5.8), (45, 7.), (36, 7.4)) * .96, np.where(z > 54, 54 - (11 - np.abs((z - 54) % 22 - 11)), z))
    def aa(_, __, P): n = P.shape[1]; g = np.linspace(-1, 1, n); e = np.interp(g, [-1, -.6, -.2, .2, .7, 1], [38.6, 41, 40.4, 42.6, 45.4, 44.6] if P[0, 0, 1] < P[0, -1, 1] else [44.6, 45.4, 42.6, 40.4, 41, 38.6]) - rag(n, 2.4, 29, n / 40); return (P[..., 2] > e[None]) & (P[..., 2] < 72.5)
    add('sidec', 'cuirass', P, (900, 1250), dict(front=lambda h, z: (np.abs(h) > 12.4) & (z < 62), back=none, side=lambda h, z: (h < 4.8) & (h > -8.6) & (z < 54.5) & (z > 41)), mir=True, alpha=aa, two=True, relief=1., src='skirt', out=[1, 0, 0], prim=None, warp=dict(side=sdw, front=lambda h, z: (sg(h) * I(np.abs(h) - LC.sout(z), (-8, 12.8), (0, 15.4)) * I(z, (62, 1.), (40, 1.24)), z)))
    # --- the hips: leaf plates one over another
    lm = lambda q: (lambda s_, v: (np.interp(v, q[0], q[1]) * (1 - s_) + np.interp(v, q[0], q[2]) * s_, q[3] + (q[4] - q[3]) * v))
    LF = lm(([0, .35, .62, .86, 1], [8.4, 9.5, 11.6, 14.2, 15.6], [12.2, 13.9, 15.4, 16.1, 15.9], 79.2, 64.8)); LS = lm(([0, .4, .74, .9, 1], [5.2, 6.6, 6.0, 4.6, 3.2], [-1.0, -1.2, .9, 2.0, 2.8], 79., 68.2))
    for i, (z0, z1, r0, r1, c0, w0) in enumerate([(82.2, 68.6, 12.1, 16.7, 1.90, .35), (82.2, 64.6, 12.1, 16.9, .98, .36), (82.4, 66., 12.4, 17.3, 1.42, .36), (82.2, 65.4, 12.1, 17., 2.36, .36)]):
        s = np.linspace(-1, 1, 33)[None]; v = np.linspace(0, 1, 44)[:, None]; t = c0 + s * w0 * np.interp(v, [0, .35, .6, .85, 1], [.86, 1., .84, .42, .03]); Z = z0 + (z1 - z0) * v; R = r0 + (r1 - r0) * v ** .80 + .30 * np.exp(-(s / .08) ** 2) + .5 * (1 - np.abs(s) ** 2) * np.clip(v * 5, 0, 1); P = np.dstack([R * np.sin(t), R * .82 * np.cos(t) - .6, np.broadcast_to(Z, t.shape)])
        add(f'tasset{i + 1}', 'cuirass', P, (330, 560), dict(front=yes, back=none, side=yes), mir=True, tile='steel', thick=.4, relief=1., src='skirtp', par=np.dstack([np.broadcast_to((s + 1) / 2, t.shape), np.broadcast_to(v, t.shape)])); o[-1]['qn'], o[-1]['qmap'] = ('side', LS)      # (each hip plate one clean leaf: the front's picture has two layers of them)
    # --- the legs, the greaves and boots, a leaf over each knee
    z = np.linspace(80, 9, 98); P = loft(z, I(z, (80, 5.6), (69, 7.4), (50, 11), (45, 12), (40, 12.2), (30, 13.4), (17, 14.6), (9, 15.2)), I(z, (80, 0), (69, -.6), (50, -.6), (40, -3.4), (30, -5.6), (17, -6.8)), I(z, (80, 6), (69, 7.4), (55, 7), (48, 6.6), (45, 6.2), (42, 5.6), (38, 4.6), (30, 4.3), (17, 3.2)), I(z, (80, 7), (69, 7.8), (50, 7.6), (45, 7.2), (40, 6.4), (30, 5), (17, 3.6)), I(z, (80, 8), (69, 8.), (56, 6.8), (47, 5.6), (41, 4.0), (30, 3.8), (17, 3.8)), 56, 1.); t = np.linspace(-np.pi, np.pi, 56)[None]; P = P + gnorm(P) * (.22 * np.sin(z[:, None] * 1.5 + 2 * np.sin(t)) * np.clip((49 - z) / 4, 0, 1)[:, None])[..., None]
    add('legs', 'cuirass', P, (700, 850), dict(front=none, back=none, side=none), mir=True, tile='trouser', relief=1.4, src='legs')
    z = np.linspace(41.4, 8.4, 128); o_, n_ = I(z, *D.LEG_OUT), I(z, *D.LEG_IN); y0 = I(z, (41, 3.2), (30, 1.2), (20, .2), (8, 0)); yf, yb = y0 - I(z, *D.LEG_HF), y0 - I(z, *D.LEG_HB); zf = np.linspace(8.1, 0, 34); z2 = np.r_[z, zf]; full = lambda q, *t: np.r_[q, I(zf, *t)]
    A_ = full((o_ - n_) / 2, (8.4, 4.05), (6, 4.2), (4.2, 4.6), (3.6, 4.7), (3.4, 5.1), (0, 5.2)); C = full((o_ + n_) / 2, (8.4, 15.6), (6, 16), (3, 16.4), (0, 16.5)); F_ = full(yf, (8.4, .8), (7, 3.4), (6, 5.8), (5, 7.7), (4, 8.5), (3.4, 8.6), (3.2, 9.1), (0, 9)); B_ = full(yb, (8.4, -11), (5, -11.4), (4.2, -11.4), (4, -11.8), (0, -11.8)); S_ = full(np.zeros_like(z), (8.4, .02), (6, .14), (3, .2), (0, .2)); yc = np.r_[(yf + yb) / 2, I(zf, (8.4, -5), (4, -2.6), (0, -2))]
    P = loft(z2, C, yc, A_, F_ - yc, yc - B_, 104, .94, S_); t = np.linspace(-np.pi, np.pi, 104); w = np.clip(1 - np.arange(len(z2))[:, None] / 22, 0, 1); a_ = np.abs(t - .1); P[..., 2] += w * I(a_, (0, 0), (.9, -1.2), (1.4, -2.4), (4, -3.2))[None]; P = P + gnorm(P) * (.5 * np.exp(-((t - .1) / .10) ** 2)[None] * np.clip((z2[:, None] - 12) / 2, 0, 1))[..., None]
    lx = lambda z: ((I(z, *D.LEG_OUT) + I(z, *D.LEG_IN)) / 2, (I(z, *D.LEG_OUT) - I(z, *D.LEG_IN)) / 2)
    def gf(h, z): c, a = lx(np.maximum(z, 9)); p = I(z, (0, .3), (9, 9.8), (20, 20), (30, 29), (41, 36)); u = np.clip((np.abs(h) - c) / a, -.97, .97); hc, w_ = I(p, (9, 14.8), (14, 15), (20, 14.9), (28, 14), (34, 13.8), (40, 13.4)), I(p, (9, 3.8), (14, 3.4), (20, 3.6), (26, 4.4), (34, 4.4), (40, 4.2)); leg = hc + u * w_; ft = 15.4 + (np.abs(h) - 15.8) * .98; k = np.clip((z - 8.6) / 1.6, 0, 1); return sg(h) * (leg * k + ft * (1 - k)) - .3, p
    def gs(h, z): yf, yb = I(z, (41, 5.8), (30, .9), (20, -1.9), (9, .2)), I(z, (41, -8), (30, -11.4), (20, -11.), (9, -11)); y_ = h + DS; ft = I(y_, (0, 1), (2, .86), (3.4, .72), (5.8, .60), (7.7, .56), (9, .5)); p = I(z, (0, .4), (8.4, 8.4), (20, 20), (30, 29), (41, 34)); p = np.where(z < 8.4, p * ft, p); pf, pb = I(p, (34, 1.4), (30, 2.4), (25, 2.), (20, 1.2), (15, .4), (10, .4)), I(p, (34, -8.4), (30, -8.8), (25, -8.4), (20, -7.6), (15, -7.2), (10, -7.4)); u = np.clip((h + DS - yb) / (yf - yb), -.02, 1.02); leg = pb + u * (pf - pb); fo = -8.6 + (y_ + 11) * .94; k = np.clip((z - 8.) / 1.6, 0, 1); return leg * k + fo * (1 - k), p
    gb = lambda h, z: (lambda c: (sg(h) * (I(z, (0, 15), (8, 15), (14, 14.4), (30, 14.8)) + (np.abs(h) - c[0]) / c[1] * I(z, (0, 3.8), (12, 3.4), (28, 4.2))), I(z, (0, .4), (9, 9.6), (20, 19), (41, 33.4))))(lx(np.maximum(z, 9)))
    add('boots', 'boots', P, (1500, 2300), dict(front=lambda h, z: (np.abs(h) > 9.6) & (np.abs(h) < I(z, (0, 20.4), (24, 20.4), (28, 17.6), (36, 17.6))) & (z < 35), back=lambda h, z: (np.abs(h) > 11) & (np.abs(h) < 19.4) & (z > .4), side=lambda h, z: (z > .15) & (h < 7.6)), mir=True, tile='trouser', thick=.35, relief=1.3, src='boots', warp=dict(front=gf, side=gs, back=gb))
    s = np.linspace(-1, 1, 45)[None]; v = np.linspace(0, 1, 50)[:, None]; hw = np.interp(v, [0, .06, .2, .4, .62, .84, 1], [.05, .42, .86, 1., .80, .34, .03]); Z = 48.6 - 15.4 * v; cx, a = I(Z, (49, 11.4), (41, 12.2), (33, 13.2)), I(Z, (49, 6.4), (41, 6.), (33, 5.2)); y0 = I(Z, (49, -.4), (41, -1.), (33, -3.8)); R_ = I(Z, (49, 7.6), (45, 8.2), (40, 8.), (33, 6.4)); t = s * hw * 1.12 + .08
    P = np.dstack([cx + a * np.sin(t), y0 + R_ * np.cos(t) + .75 * np.exp(-(s / .07) ** 2) * (1 - v) ** .3 + .4 * (1 - np.abs(s) ** 3), np.broadcast_to(Z, t.shape)]); add('knee', 'cuirass', P, (560, 720), dict(front=lambda h, z: np.abs(h) < I(z, (33, 17.4), (46, 18.2)), back=none, side=none), mir=True, tile='steel', thick=.45, relief=1.1, src='legs', out=(0, 1, 0), warp=dict(front=lambda h, z: (sg(h) * (13.7 + np.clip((np.abs(h) - I(z, (49, 11.8), (33, 13.6))) * .60, -2.7, 3.6) + I(z, (46, -.1), (34, .4))) - .3, 45.8 + (z - 48.6) * .80)), every=True)
    _p.extend(o); return [dict(p) for p in o]
A.pieces = D.pieces = pieces
A.TILES.clear(); A.TILES.update(cloth=('back', (-2.6, 2.6, 52, 74)), steel=('front', (2.6, 8., 82, 87)), trouser=('side', (-4.6, .6, 43.6, 51)), quilt=('front', (9.3, 11.5, 56.5, 66.5)), veins=('front', (1.2, 9.6, 80.8, 85.6)))
_made = A.made
def made(kind, w, h, U, Vv, sd):
    """bronze gone green, made: verdigris over warm metal, scratches worn bright; or dark leather"""
    P = np.dstack([U, Vv, np.full_like(U, sd * 3.7)]); q = lambda f, s, a=(1, 1, 1): K.noise(P * np.array(a), f, s)
    if kind != 'steel': c = _made(kind, w, h, U, Vv, sd); L = L_(c)[..., None]; return (L * .9 + c * .1) * [1.02, .98, .98] * .92
    wear = q(.22, 80) * .5 + q(.6, 81) * .35 + q(1.7, 82) * .25; fine = q(5.5, 83) * .5 + q(11, 84) * .5; g = np.clip(.62 + .35 * wear + .10 * fine, 0, 1)[..., None]; green = np.array([.185, .215, .150]); warm = np.array([.105, .165, .215]); c = (green * g + warm * (1 - g)) * (1 + .22 * fine + .16 * wear)[..., None]; pit = np.clip(q(4.2, 89) - 1.05, 0, 1)[..., None]; return c * (1 - .5 * pit)
A.made = made
_paint = A.paint
def paint(p):
    c, dp, a, rn, tr = _paint(p)
    if p['name'] == 'strap':                                                   # (brown harness leather, its edges rubbed pale, a line of stitches along each)
        h, w = c.shape[:2]; e = np.minimum(np.arange(h), h - 1 - np.arange(h))[:, None]; st = np.exp(-((e - 24) / 2.2) ** 2) * (np.arange(w)[None] % 22 < 14); c = c * [1.35, 1.75, 2.15] + (np.exp(-((e - 7) / 6.) ** 2) * .10)[..., None] * [.6, .85, 1.1] + st[..., None] * [.10, .16, .20]; dp = dp + .008 * st + .010 * np.exp(-((e - 7) / 7.) ** 2); return [np.ascontiguousarray(q, np.float32) for q in (c, dp, a, rn, tr)]
    if p['name'] == 'belt' or p['name'][:5] in ('tasse', 'sleaf', 'cleaf', 'vambr', 'knee'):   # (its rim one colour along: the walls of its thickness are cut from it)
        k = 7
        for ax in ((0,) if p['name'] in ("belt", "vambrace") else (0, 1)):
            for e in (slice(0, k), slice(-k, None)): sl = (e, slice(None)) if ax == 0 else (slice(None), e); q = c[sl].mean(ax, keepdims=True).astype(np.float32); q = cv2.GaussianBlur(q, (0, 0), 24, borderType=cv2.BORDER_REPLICATE).reshape(q.shape); c[sl] = q
    if p['name'] in ('boots', 'vambrace', 'knee'): rn = rn * dict(boots=.5, vambrace=.7, knee=.5)[p['name']]      # (or the whole greave lights)
    return c, dp, a, rn, tr
A.paint = D.paint = paint
D.PALE = (96, 232, 118); D.EMIT = '0.30,1.0,0.36'                                # (Tier I: "the engravings glow green")
def grade(c): c = np.clip(c, 0, 1); L = L_(c)[..., None]; return np.clip((L + (c - L) * 1.12) * (.90 + .12 * np.clip(L * 1.5, 0, 1)), 0, 1)
A.grade = D.grade = grade; A.tone = D.TONE = None
D.SHEETS.clear(); D.SHEETS.update({'cuirass': (4096, 6144), 'hood': (2048, 2560), 'bone': (2048, 1024), 'gauntlets': (2048, 2048), 'boots': (2048, 2560)})
D.MATTE = lambda q, pc: np.clip(.10 + np.abs(q[..., 0].astype(np.float32) - q[..., 2]) / 26 + (q[..., 1].astype(np.float32) - np.minimum(q[..., 0], q[..., 2])) / 60, .10, 1) if pc not in ('hood',) else np.full(q.shape[:2], .12, np.float32)
D.GROUP = dict(cloakb='Back', skirtf='Front', sidec='Side', sidec_r='SideR', hood='Hood', cowl='Hood', shawl='Shawl', gamb='Quilt')
_shape = A._shape
def shape(name, V, sex='m', wt=1.):
    b = name.replace('_r', ''); f = sex == 'f'; t = 1. - (0 if wt else .07); base = lambda n: _shape(n, V, sex, wt)
    if b in ('serpent',) or b.startswith('sleaf'): return V + (np.array([1.6, 0, -.4]) if f else 0)
    if b.startswith('vial') or b.startswith('cleaf'):
        c = V.mean(0); m = np.interp(c[2], [85, 92, 100, 106], [.86, .86, .90, .92]) if f else 1.; dy = 1.8 * np.exp(-((c[2] - 99.5) / 6) ** 2) * (c[1] > 4) * np.clip(1.25 - (abs(abs(c[0]) - 5) / 6.5) ** 2, 0, 1) if f else 0; return V + np.r_[c[:2] * (m * t - 1) + [0, dy], 0]
    if b in ('strap', 'belt', 'tunic'): return base('tunic')
    if b in ('cowl', 'shawl'):
        V = V.copy(); k = np.interp(V[:, 2], [92, 100, 106, 112, 118], [.90, .91, .92, .95, .97]) if f else np.ones(len(V)); V[:, 0] *= k; V[:, 1] *= k
        if f: V[:, 1] += np.clip(V[:, 1] / 5, 0, 1) * 1.2 * np.clip((108 - V[:, 2]) / 5, 0, 1)
        return V
    if b.startswith('tasset') or b in ('skirtf', 'cloakb', 'sidec', 'gamb'): V = V.copy(); k = (.95 if f else 1.) * np.interp(V[:, 2], [50, 80], [1., t]); V[:, 0] *= k; V[:, 1] *= k; return V
    if b == 'knee': return base('legs')
    return base(name)
A.shape = D.shape = shape
_weigh = A._weigh
def weigh(s, part, V):
    n = part['name'].replace('_r', ''); as_ = lambda src, nm='x': _weigh(s, dict(part, src=src, name=nm), V); rep = lambda q: np.repeat(q.mean(0)[None], len(V), 0)
    if part.get('bone'): q = np.zeros((len(V), len(s.names))); q[:, s.ix[part['bone']]] = 1; return q
    if n == 'serpent' or n.startswith('sleaf'): return _weigh(s, dict(part, src='cuirass', name='plate1' if n == 'serpent' else 'plate2'), V)
    if n in ('strap', 'belt', 'tunic'): return as_('cuirass')
    if n.startswith('vial') or n.startswith('cleaf'): return rep(as_('cuirass'))
    if n == 'cowl': return as_('mantle')
    if n == 'shawl': q = as_('mantle'); k = (np.clip((V[:, 0] - 13) / 7, 0, 1) * np.clip((109 - V[:, 2]) / 7, 0, 1) * .7)[:, None]; e = np.zeros_like(q); e[:, s.ix['NPC R UpperArm [RUar]']] = 1; return q * (1 - k) + e * k
    if n == 'gamb':
        q = as_('skirt'); k = leafcloth.lap(V) * np.clip((79 - V[:, 2]) / 11, 0, 1); e = np.zeros_like(q); r = np.clip(V[:, 0] / 5 + .5, 0, 1); e[:, s.ix['NPC R Thigh [RThg]']] = r; e[:, s.ix['NPC L Thigh [LThg]']] = 1 - r; return q * (1 - k[:, None]) + e * k[:, None]
    if n in ('skirtf', 'cloakb', 'sidec', 'gamb'): return as_('skirt')
    if n.startswith('tasset'): sd = 'R' if V[:, 0].mean() > 0 else 'L'; q = np.zeros((len(V), len(s.names))); k = .16; q[:, s.ix['NPC Pelvis [Pelv]']] = 1 - k; q[:, s.ix[f'NPC {sd} Thigh [{sd}Thg]']] = k; return q
    if n == 'knee': return rep(as_('legs'))
    return _weigh(s, part, V)
D.Rig.weigh = weigh
def paint_glove(): w, h = D.GLOVE['size']; U, V = np.meshgrid(np.linspace(0, 16, w), np.linspace(0, 16, h)); return made('trouser', w, h, U, V, 3).astype(np.float32)
D.paint_glove = paint_glove
import leafcloth; D.CLOTH, D.SETNAME, D.CLOTHXML = leafcloth, 'alchemist', 'AlchemistLeaf.xml'
sys.modules.setdefault('alcharmour', sys.modules[__name__])
import alchparts
if __name__ == '__main__':
    if 'bake' in sys.argv: A._bake(); alchparts.sheet()
    if 'textures' in sys.argv: D.textures()
    if 'nif' in sys.argv: D.nifs()
    if 'gnd' in sys.argv: D.gnd('alchemist')
    if 'mist' in sys.argv:                                                      # (Tier II) feet at the origin, facing +y; pushed along by src/DoomFx.inl SetMist
        from doommoves import sysd, psys; r = np.random.default_rng(29); z_ = 16 + 58 * r.random(700) ** 1.4; u_ = r.uniform(-1, 1, 700); P_ = np.array([(leafcloth.atb if i % 5 < 3 else leafcloth.ats if i % 5 == 3 else leafcloth.atl)(a, b if i % 5 < 3 else max(b, 38)) for i, (a, b) in enumerate(zip(u_, z_))], float)
        psys('leaf_mist', [sysd('PSYS_mist', 'mist', P_, 28, (2.4, .5), (7., 2.4), (5, 3), 5., (.05, .30, .09), .34, 1.0, (0, 0, 1), None, (.3, .5), (.5, 1.9)), sysd('PSYS_mote', 'mote', P_, 36, (1.8, .5), (.28, .10), (8, 5), 9., (.34, 1., .42), .9, 1.6, None, None, (.2, .5), (1, .4))])
    if 'cape' in sys.argv: D.cape()
    if 'look' in sys.argv: alchparts.look()
    if 'reel' in sys.argv or 'still' in sys.argv: alchparts.reel()
