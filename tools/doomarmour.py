"""The Doomcaller Set (Noah, Dec 22: Skyrim's Nightingale armour "reshaped and retextured" to his approved pictures, references/doomcaller/armor_*.png; "a truer
black like the sword", no belt charms). His pictures stand in Skyrim's own bind pose - elbows, wrists, knees and eyes land on the skeleton - so every layer is a
real surface built on the pictures' outlines at the body's own size: sleeves, three shoulder plates, tunic, belt and buckle, torn skirt (two layers), mantle and
collar, brooches, cloak, hood, vambraces, greaves and boots; each painted from the front, side and back pictures by the way it faces, its relief from their depth.
The rig (bones, weights) is the Nightingale suit's own. The meshes hold only our shapes; the weights and the hands are read from the player's Skyrim files.

    python3 tools/doomarmour.py prep | bake | look [f|m] | nif"""
import json, pathlib, sys
import numpy as np, cv2
from scipy.spatial import cKDTree
ROOT = pathlib.Path(__file__).resolve().parent.parent; W = ROOT / 'build/doomarmour'; REF = ROOT / 'references/doomcaller'
CAL = {'front': (9.069, 356.5, 1237), 'side': (8.98, 300, 1228), 'back': (9.039, 357.5, 1231)}      # px a unit, the middle, the ground
I = lambda z, *t: np.interp(z, *zip(*sorted(t)))
rng = np.random.default_rng(22)

# ---------------------------------------------------------------- the pictures
_v = {}
def views():
    if _v: return _v
    for n in CAL:
        a = cv2.imread(str(W / f'{n}4.png')); s, cx, b = CAL[n]
        def clone(x0, x1, z0, z1, dx, dz):          # (a charm painted out with the cloth beside it)
            X0, X1, Y0, Y1 = int((cx + x0 * s) * 4), int((cx + x1 * s) * 4), int((b - z1 * s) * 4), int((b - z0 * s) * 4); ox, oy = int(dx * s * 4), int(-dz * s * 4)
            src = a[Y0 + oy:Y1 + oy, X0 + ox:X1 + ox].copy(); m = np.full(src.shape[:2], 255, np.uint8); m[:3] = m[-3:] = 0; m[:, :3] = m[:, -3:] = 0
            a[:] = cv2.seamlessClone(src, a, m, ((X0 + X1) // 2, (Y0 + Y1) // 2), cv2.NORMAL_CLONE)
        if n == 'front': clone(8.6, 12.8, 65.8, 75., 3.6, -7.); clone(-11.6, -7.6, 59.6, 67.6, -3.6, -1.5); clone(-6.4, -2.8, 67.2, 71.6, -.2, 4.6); clone(-7.6, -4.4, 60.8, 65., -4.6, -3.5)
        if n == 'side': clone(-3.2, .5, 66., 75.8, 3.4, -7.)
        d = np.load(W / f'{n}_depth.npy').astype(np.float32); hp = cv2.GaussianBlur(d, (0, 0), 1.2) - cv2.GaussianBlur(d, (0, 0), 11)
        _v[n] = dict(run=runes(n, a), trm=runes(n, a, TRIM), img=a.astype(np.float32) / 255, d=np.clip(hp, -.03, .03))
    return _v
# the runes and the bright-edged metal, by where they stand in each picture (h, z)
RUNE = dict(front=[[(-7.9, 105), (-5.8, 105), (-5.6, 92.9), (-7.8, 92.9)], [(-7.7, 80.2), (-6.75, 80.2), (-8.85, 68.4), (-9.7, 68.4)], [(6.9, 73), (8.3, 73), (9.3, 57.6), (7.5, 57.6)], [(-1.6, 57), (1.8, 57), (1.8, 61.4), (-1.6, 61.4)], [(2.5, 51.2), (5, 51.2), (5, 54.8), (2.5, 54.8)], [(14, 39.6), (16.4, 36.6), (16.4, 31), (15.5, 23.6), (14.9, 27), (12.7, 32.6), (12, 36.9)]],
            side=[[(3.8, 107.6), (5.5, 107.6), (5.5, 109.7), (3.8, 109.7)], [(11.8, 107.9), (13.7, 107.9), (13.7, 109.9), (11.8, 109.9)], [(5.9, 101.7), (7.8, 101.7), (7.8, 106.8), (5.9, 106.8)], [(12.6, 101.9), (14.4, 101.9), (14.4, 105.2), (12.6, 105.2)], [(12.6, 96.9), (14.4, 96.9), (14.4, 98.7), (12.6, 98.7)], [(11.4, 84), (13.7, 84), (13.7, 88.2), (11.4, 88.2)], [(10.2, 78.6), (12.4, 78.6), (12.4, 81.2), (10.2, 81.2)], [(-4.2, 57.4), (-2.5, 57.4), (-2.4, 69.4), (-3.9, 69.4)], [(10.6, 55), (12.4, 55), (11.6, 65), (10, 65)]], back=[])
TRIM = dict(front=[[(8.6, 37.6), (14, 41.4), (18.4, 37.6), (17.6, 31), (15.6, 21.4), (13.6, 26), (9.6, 32)]], side=[[(5.4, 72), (11.8, 72), (15.4, 86), (14, 92.6), (7.6, 88.6), (6.4, 78)], [(2.4, 104.6), (17.8, 104.6), (17.8, 108.2), (2.4, 108.2)], [(4.6, 99.6), (17.6, 99.6), (17.6, 102.2), (4.6, 102.2)], [(6.4, 94.8), (17.2, 94.8), (17.2, 97.4), (6.4, 97.4)]], back=[])
def runes(n, a, which=None):
    L = cv2.cvtColor(a, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255; ln = np.clip((cv2.GaussianBlur(L, (0, 0), 1.) - cv2.GaussianBlur(L, (0, 0), 13) - .05) / .11, 0, 1); m = np.zeros(L.shape, np.uint8); s, cx, b = CAL[n]
    for q in (which or RUNE)[n]: cv2.fillPoly(m, [np.array([((cx + h * s) * 4, (b - z * s) * 4) for h, z in q], np.int32)], 255)
    if which:
        r = np.zeros_like(m); [cv2.fillPoly(r, [np.array([((cx + h * s) * 4, (b - z * s) * 4) for h, z in q], np.int32)], 255) for q in RUNE[n]]; m[r > 0] = 0
    return ln * cv2.GaussianBlur(m, (0, 0), 3).astype(np.float32) / 255
def tap(n, h, z, what='img'):
    s, cx, b = CAL[n]; k = 4 if what != 'd' else 1; A = views()[n][what]
    return cv2.remap(A, ((cx + h * s) * k).astype(np.float32), ((b - z * s) * k).astype(np.float32), cv2.INTER_CUBIC if what == 'img' else cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

# ---------------------------------------------------------------- surfaces
sp = lambda x, e: np.sign(x) * np.abs(x) ** e
def loft(z, xc, yc, a, bf, bb, nt=96, e=.92, shear=0., t0=-np.pi, t1=np.pi, dz=None):
    """rings: t=0 faces forward (+y), t>0 toward +x; seam at the back"""
    z = np.asarray(z, float); f = lambda q: np.broadcast_to(np.asarray(q, float), z.shape)[:, None]; t = np.linspace(t0, t1, nt)[None]
    c, s = sp(np.cos(t), e), sp(np.sin(t), e); y = np.where(c > 0, f(bf) * c, f(bb) * c)
    P = np.dstack([f(xc) + f(a) * s + f(shear) * y, f(yc) + y, np.broadcast_to(z[:, None], c.shape if c.shape[0] > 1 else (len(z), nt)).copy()])
    if dz is not None: P[..., 2] += dz(t, np.arange(len(z))[:, None])
    return P
def gnorm(P):
    du, dv = np.gradient(P, axis=1), np.gradient(P, axis=0)
    if np.allclose(P[:, 0], P[:, -1], atol=1e-6): q = (P[:, 1] - P[:, -2]) / 2; du[:, 0] = du[:, -1] = q
    n = np.cross(du, dv); return n / (np.linalg.norm(n, axis=2, keepdims=True) + 1e-9)
def rag(n, amp, seed, pitch=9):
    """a torn edge: n steps of shreds, each a slanted tongue of its own length, with fine frays between"""
    r = np.random.default_rng(seed); o = np.zeros(n); i = 0
    while i < n:
        w = int(pitch * r.uniform(.45, 1.8)) + 2; k = np.linspace(0, 1, w); pk = r.uniform(.25, .75); h = r.uniform(.25, 1.) ** 1.4
        o[i:i + w] = (h * np.where(k < pk, k / pk, (1 - k) / (1 - pk)) ** 1.2)[:max(0, min(w, n - i))]; i += w
    f = np.interp(np.arange(n), np.arange(0, n, 2), r.random(len(np.arange(0, n, 2)))); return amp * (o + .16 * f)
def poly_y(x, pts): return np.interp(x, *zip(*sorted(pts)))

# measured off the pictures (h = across the picture, z = up)
ARM_OUT = [(114, 19), (112, 20.6), (108, 20.8), (104, 21.6), (99, 22), (95, 22.6), (93.6, 23.1), (92, 24.2), (90, 25), (88, 25.6), (86, 26), (84, 26.6), (80, 27.6), (76, 28.6), (73, 29)]
ARM_IN = [(114, 9.5), (108, 11.5), (105, 12.5), (100, 13.6), (97, 14), (95, 14.8), (92, 15.5), (90, 16.5), (87, 18), (85, 18.8), (82, 20.2), (80, 21.5), (78, 23), (76, 24.2), (73, 24.9)]
ARM_HF = [(114, 5), (106, 5), (101, 5.6), (95, 6.4), (92, 6.1), (90, 6), (87, 6.4), (80, 6.7), (77, 6.2), (73, 5.8)]
ARM_HB = [(114, 15), (106, 16), (101, 16), (95, 16), (92, 15.9), (88, 15.3), (83, 14.5), (80, 13.7), (77, 12.4), (73, 10.9)]
SHIFT = [(114, 5.2), (86, 5.5), (73, 10.)]                       # the side picture's arm hangs a little behind Skyrim's
VAM_OUT = [(91.5, 26.2), (90, 26.4), (88.5, 27.4), (86, 27.8), (84, 28.2), (80, 29), (77, 29.5), (76.2, 29.8), (74, 30.2), (72.3, 30.4)]
VAM_IN = [(91.5, 16.3), (88.5, 17.3), (86, 18), (84, 18.9), (82, 20), (80, 21.2), (78, 22.7), (76.2, 23.6), (74, 24.4), (72.3, 25)]
VAM_HF = [(91.5, 6.4), (89, 6), (87, 5.8), (83, 6), (80, 6.2), (77, 5.6), (75, 5.1), (72.3, 5.3)]
VAM_HB = [(91.5, 15), (89, 15.6), (86, 15.5), (83, 15), (80, 14), (77, 12.6), (75, 11.6), (72.3, 11)]
LEG_OUT = [(41, 17.4), (39, 17.8), (37, 18.6), (35, 17.8), (32.5, 19), (30, 18.8), (27, 18.6), (24, 18.6), (21, 17.8), (19.4, 18.5), (17, 18.4), (15, 18), (13, 18.4), (11, 18.9), (9, 19.6)]
LEG_IN = [(41, 6.6), (39, 7), (37, 7.4), (35, 7.8), (32.5, 8), (30, 8.3), (27, 8.8), (24, 9.6), (21, 10.5), (19.4, 10.9), (17, 11.2), (15, 11.6), (13, 11.6), (11, 11.7), (9, 11.5)]
LEG_HF = [(41, -2.6), (38, -1.6), (35, -.8), (32, 0), (29, .7), (26, 1.4), (23, 1.9), (20, 2.1), (17, 2.4), (14, 2.2), (12, 1.2), (10.5, .5), (9, -.2)]
LEG_HB = [(41, 11), (38, 11.6), (35, 12), (32, 12.8), (29, 12.7), (26, 12.4), (23, 11.8), (20, 11.2), (17, 11.2), (14, 10.5), (11, 10.7), (9, 11)]

def arm_ring(z, O, N, F, B, k=1.):
    s = I(z, *SHIFT); o, n, f, b = I(z, *O), I(z, *N), s - I(z, *F), s - I(z, *B); return (o + n) / 2, (f + b) / 2, (o - n) / 2 * k, (f - b) / 2 * k
SEX = 'm'
def body(z):
    """the tunic's rings: half width, front, back (a woman's: narrower shoulders and waist, her chest)"""
    a = I(z, (118, 9), (114, 12.5), (110, 14.3), (104, 14), (100, 13.2), (96, 12.4), (93, 11.7), (90, 11.1), (88, 11), (82, 11.6), (79, 12.4)); f = I(z, (118, 5), (114, 7), (110, 8.6), (104, 9.6), (100, 10.1), (96, 10.3), (92, 10), (89, 9.9), (84, 10), (79, 11)); b = I(z, (118, -7), (114, -9.5), (110, -10.8), (104, -11.2), (96, -10), (90, -8.8), (84, -9.2), (79, -10.4))
    return a, f, b

def pieces():
    """-> [part]; part: name, piece, P grid, view masks, tile, and what it is"""
    o = []
    def add(name, piece, P, size, masks, mir=False, tile='leather', alpha=None, thick=0., relief=1., src=None, two=False, prim=None, shift=None):
        n = gnorm(P); out = np.array([0, -1., 0]) if name == 'cloak' else np.array([0, 1., 0]) if name in ('buckle', 'brooch') else (P - P.reshape(-1, 3).mean(0)) * [1, 1, 0]
        if (n * out).sum() < 0: P = P[:, ::-1]
        o.append(dict(name=name, piece=piece, P=P, size=size, masks=masks, mir=mir, tile=tile, alpha=alpha, thick=thick, relief=relief, src=src or piece, two=two, prim=prim, shift=shift))
    box = lambda x0=-99, x1=99, z0=-99, z1=199: (lambda h, z: (h > x0) & (h < x1) & (z > z0) & (z < z1))
    none = lambda h, z: np.zeros(np.broadcast(h, z).shape, bool)
    arm_s = lambda z: I(z, *SHIFT)
    # --- the arms (one side, mirrored)
    z = np.linspace(113, 73.2, 96); xc, yc, a, b = arm_ring(z, ARM_OUT, ARM_IN, ARM_HF, ARM_HB); k = I(z, (113, .92), (97, .93), (94.5, 1), (91.5, 1), (89.5, .9), (73, .86))
    add('sleeve', 'cuirass', loft(z, xc, yc, a * k, b * k, b * k, 56, 1.), (1100, 1100), dict(front=lambda h, z: (z < 98.6) & (z > 89.5) & (h > 14.8), back=lambda h, z: (z < 98.6) & (z > 89.5) & (np.abs(h) > 15.5), side=box(6.2, 15.4, 89.8, 94.6)), mir=True, shift=arm_s)
    #        top z, rim z by angle, out at top, out at rim, fore/aft at the rim (side picture), the half-turn it wraps
    for i, (zt, rim, xt, xr, hf, hb, tf, tb, xc0) in enumerate([
        (113.6, [(-1.9, 105.9), (-1.2, 105.4), (0, 103.6), (1.2, 105.8), (1.9, 106.3)], 19.6, 23.1, 2.5, 17.7, 1.85, 1.8, 16.2),
        (106.5, [(-1.9, 99.6), (-1.2, 99.6), (0, 98.4), (1.2, 100.2), (1.9, 100.6)], 21.2, 24.1, 5.2, 17.4, 1.45, 1.5, 17.2),
        (101, [(-1.9, 95.4), (-1.2, 95.3), (0, 94.5), (1.2, 95.4), (1.9, 95.7)], 21.8, 24.1, 7., 16.9, 1.2, 1.25, 18.)]):
        t = np.linspace(-tb, tf, 49)[None]; v = np.linspace(0, 1, 26)[:, None]; zb = np.interp(t, *zip(*rim)); Z = zt + (zb - zt) * v; q = v ** (.55 if i == 0 else .8)
        sh = arm_s(zb); yf, yb = sh - hf, sh - hb; ym = (yf + yb) / 2; r = (yf - yb) / 2
        lip = .5 * np.clip((v - .9) / .1, 0, 1) ** 2; A = (xt - xc0) + (xr - xt) * q; grow = I(v, (0, .80 if i else .62), (.35, .93), (1, 1.))
        P = np.dstack([xc0 + (A * grow + lip) * sp(np.cos(t), .9), ym + (r * grow + lip) * sp(np.sin(t), .9), np.broadcast_to(Z, (26, 49))]); P = P[:, ::-1]
        add(f'plate{i + 1}', 'cuirass', P, (760, 420), dict(front=lambda h, z, i=i: h > (13.4, 15.6, 17.4)[i], back=lambda h, z, i=i: np.abs(h) > (13.6, 16, 18.4)[i], side=lambda h, z, i=i: (h > (2.4, 4.6, 6.4)[i]) & (h < 17.3) & (z < (112, 199, 199)[i])), mir=True, tile='plate', thick=.45, relief=.2, prim='side', shift=arm_s)
    z = np.linspace(91.6, 72.3, 90); xc, yc, a, b = arm_ring(z, VAM_OUT, VAM_IN, VAM_HF, VAM_HB)
    P = loft(z, xc, yc, a, b, b, 72, 1.); t = np.linspace(-np.pi, np.pi, 72); w = np.clip(1 - np.arange(90)[:, None] / 14, 0, 1); P[..., 2] += w * (I(np.abs(t - 1.35), (0, .4), (.5, -1.4), (1.2, -2.8), (2, -4.8), (4.6, -6)))[None]    # (its cuff rises to a point outside the elbow)
    add('vambrace', 'gauntlets', P, (1300, 1500), dict(front=lambda h, z: (h > 17) & (h < 24.1 + (87.5 - z) * .2), back=lambda h, z: (np.abs(h) > 17) & (np.abs(h) < 24.1 + (87.5 - z) * .2), side=box(5.4, 15.3, 72, 91.2)), mir=True, thick=.35, relief=.9, prim='side', shift=arm_s)
    # --- the tunic, belt and buckle
    z = np.linspace(116, 79, 86); a, f, bk = body(z); P = loft(z, 0, 0, a, f, -bk, 128, .86); bl = np.clip(np.minimum(z - 83.3, 87.2 - z) / .25, 0, 1)[:, None]; n = gnorm(P); P = P + n * bl[..., None] * .55
    add('tunic', 'cuirass', P, (1500, 1200), dict(front=lambda h, z: (np.abs(h) < 12.6) & ((z < 107) | (np.abs(h) < 5)) & ~((np.abs(h) > 10.4) & (z > 88)), back=none, side=box(-9, 5.2, 79, 107)), relief=1.6)
    def disc(c, R, n, up=(0, 0, 1), rings=14, nt=56, h=.7):
        n = np.array(n, float); n /= np.linalg.norm(n); x = np.cross(up, n); x /= np.linalg.norm(x); y = np.cross(n, x); r = np.linspace(0, 1, rings)[:, None]; t = np.linspace(-np.pi, np.pi, nt)[None]; e = np.where(r > .86, 1 - ((r - .86) / .14) ** 2, 1.) * h
        return np.array(c) + (r * R * np.cos(t))[..., None] * x + (r * R * np.sin(t))[..., None] * y + e[..., None] * np.ones_like(t)[..., None] * n
    add('buckle', 'cuirass', disc((0, 10.9, 85.1), 2.85, (0, 1, 0))[:, ::-1], (512, 256), dict(front=box(), back=none, side=none), tile='metal', relief=1.5, src='tunic')
    add('brooch', 'cuirass', disc((-7.1, 9.4, 110.5), 1.95, (-.3, 1, .12))[:, ::-1], (420, 220), dict(front=box(), back=none, side=none), mir=True, tile='metal', relief=1.5, src='mantle')
    # --- the skirt, torn, and a darker torn layer under it
    SK_A = [(82.5, 11.9), (80, 13), (76, 14.8), (72, 16), (68, 17), (64, 17.9), (60, 18.7), (56, 19.5), (52, 20), (40, 21)]; SK_F = [(82.5, 10.4), (80, 11.2), (76, 12), (70, 13), (64, 13.6), (56, 13.8), (40, 14)]; SK_B = [(82.5, -9.6), (76, -11), (66, -12), (50, -13), (40, -13.4)]
    EDGE = [(-20, 48), (-18.6, 45), (-17.4, 41.5), (-16, 47), (-14.4, 49.5), (-12, 51), (-10.4, 54), (-9, 57), (-7.8, 52), (-6.4, 46.2), (-5, 52), (-4, 56), (-2.6, 63), (-1.6, 62), (-.8, 54), (0, 49.6), (1, 54), (2.4, 50.5), (3.4, 43), (4.6, 45), (5.4, 42.5), (6.4, 50), (7.2, 54), (8.6, 48), (9.8, 51.5), (11.4, 52), (13, 49.5), (14.8, 47.6), (17, 49), (19, 44.5), (20, 41.5)]
    for nm, k, sd in (('skirt', 1., 0), ('skirt_under', .9, 5)):
        z = np.linspace(82.6, 40, 88); P = loft(z, 0, 0, I(z, *SK_A) * k, I(z, *SK_F) * k, -I(z, *SK_B) * k, 168, .9); t = np.linspace(-np.pi, np.pi, 168)
        fold = np.clip((82 - z) / 30, 0, 1)[:, None] * (.55 * np.sin(t * 17 + 1.3 * np.sin(t * 5 + sd)) + .35 * np.sin(t * 29 + sd))[None]; P = P + gnorm(P) * fold[..., None]
        def al(u, v, P, sd=sd, k=k):
            n = P.shape[1]; x = -P[0, :, 0]; fr = P[0, :, 1] > 0; xx = -P[-1, :, 0] / k; e = np.where(fr, poly_y(xx if sd == 0 else -xx * .97, EDGE), 47 + 3 * np.sin(np.arange(n) / n * 40)); e = cv2.GaussianBlur(e[None].astype(np.float32), (0, 0), n / 900)[0]
            return P[..., 2] > (e - rag(n, 2.6, 40 + sd, n / 70) + (0 if sd == 0 else -1.5))[None]
        add(nm, 'cuirass', P, (2048, 1000) if sd == 0 else (1024, 450), dict(front=(lambda h, z: np.abs(h) < 19.6) if sd == 0 else none, back=none, side=box(-9.2, 4.6, 40, 79) if sd == 0 else none), tile='cloth', alpha=al, two=True, relief=1.8, src='skirt')
    # --- the cloak
    z = np.linspace(116, 15.6, 150); u = np.linspace(-1, 1, 150); hw = I(z, (116, 12), (108, 14), (100, 15.4), (88, 16.8), (74, 20.4), (60, 23.6), (50, 26.4), (40, 28.6), (30, 30.6), (15, 31))
    back = I(z, (116, -11.5), (110, -14), (104, -15.2), (90, -16.4), (74, -18), (60, -20), (44, -22.4), (30, -24.4), (15, -26)); X = hw[:, None] * u[None]; Y = back[:, None] + I(z, (116, 4.5), (100, 4.5), (70, 5), (15, 5))[:, None] * np.abs(u[None]) ** 2.4
    dd = cv2.GaussianBlur(np.load(W / 'back_depth.npy').astype(np.float32), (0, 0), 3); s, cx, b = CAL['back']; D = cv2.remap(dd, (cx + X * s).astype(np.float32), (b - np.repeat(z[:, None], 150, 1) * s).astype(np.float32), 1); mask = (np.repeat(z[:, None], 150, 1) < 98)
    det = D - cv2.GaussianBlur(D, (0, 0), 22); Y = Y - np.clip(det, -.09, .09) * np.clip((1 - np.abs(u[None])) * 3, 0, 1) ** 1.5 * I(z, (116, 0), (100, 0), (88, 22), (40, 34), (15, 20))[:, None]
    def ac(u_, v_, P):
        h, zz = P[..., 0], P[..., 2]; s, cx, b = CAL['back']; m = bgmatte('back'); M = cv2.remap(m, (cx + h * s).astype(np.float32), (b - zz * s).astype(np.float32), 1) > .5; ah = np.abs(h)
        legs = (zz < 40) & (ah > 7.6) & (ah < 19) & (zz < poly_y(ah, [(7.6, 30), (9.4, 28.5), (10.6, 33), (11.6, 26), (12.6, 22), (13.6, 27), (14.8, 31), (16, 33), (17, 28), (17.8, 31), (19, 26)]) - .8 + rag(P.shape[1], 1.6, 3, P.shape[1] / 90)[None] * -1)
        arms = (zz > 60) & (ah > I(zz, (116, 13), (100, 15.4), (90, 16), (84, 17.6), (78, 19.2), (72, 21.4), (60, 24)))
        return M & ~legs & ~arms
    add('cloak', 'cuirass', np.dstack([X, Y, np.repeat(z[:, None], 150, 1)])[:, ::-1], (1500, 2400), dict(front=none, side=none, back=lambda h, z: z < 104), tile='cloth', alpha=ac, two=True, relief=.8, src='cape')
    # --- the mantle: up out of the collar, over the shoulders, torn
    R = np.array([(109.5, 5., 5.4, -5.5), (113, 5.6, 6.0, -6.4), (116, 6.6, 6.9, -8), (117.2, 8, 7.3, -10), (117.2, 10.4, 7.5, -12.4), (116.4, 13.4, 7.7, -13.8), (115, 16.6, 7.9, -14.6), (113.2, 19.3, 8.3, -15.4), (111, 21, 8.9, -16), (108, 21.9, 9.7, -16.6), (103, 22, 10.3, -17), (96, 21.6, 10.6, -17.4), (87, 21, 10.8, -17.9)])
    i = np.linspace(0, len(R) - 1, 110); R = np.stack([np.interp(i, np.arange(len(R)), cv2.GaussianBlur(R.astype(np.float32), (1, 3), .5)[:, c]) for c in range(4)], 1); t = np.linspace(-np.pi, np.pi, 176)
    fd = np.clip(i / 3, 0, 1) * np.clip((13 - i) / 4, 0, 1); front = np.clip(np.cos(t), 0, 1) ** 2
    P = loft(R[:, 0], 0, 0, R[:, 1], R[:, 2], -R[:, 3], 176, .94); P[..., 2] -= (np.clip(1 - np.abs(i - 2.6) / 4.2, 0, 1)[:, None] * front[None]) * 3.6
    P = P + gnorm(P) * (fd[:, None] * (.42 * np.sin(i[:, None] * 3.1 + 1.6 * np.cos(t[None] * 2) + .8 * np.sin(t[None] * 7)) + .2 * np.sin(i[:, None] * 6.3 + 2.2 * np.cos(t[None] * 3))))[..., None]
    FE = [(-23, 110), (-20, 109.6), (-17, 110.4), (-14, 109), (-11.5, 108.6), (-9, 109), (-6, 108.4), (-3, 107.4), (0, 107), (3, 107.4), (6, 108.4), (9, 109), (11.5, 108.6), (14, 109), (17, 110.4), (20, 109.6), (23, 110)]
    BE = [(0, 101), (1.4, 99.6), (2.6, 96.4), (3.6, 99), (5, 97), (7, 94), (9, 90.4), (10.3, 87.4), (11, 95), (12, 97.6), (13, 105), (14.4, 106.4), (15.6, 109), (18, 110), (20, 109), (23, 110)]
    def am(u_, v_, P):
        n = P.shape[1]; q = P[int(P.shape[0] * .8)]; x = np.abs(q[:, 0]); e = np.where(q[:, 1] > -2, poly_y(-q[:, 0], FE), poly_y(x, BE)); e = cv2.GaussianBlur(e[None].astype(np.float32), (0, 0), n / 700)[0] - rag(n, 1.7, 9, n / 90) + .5
        return (P[..., 2] > e[None]) | (np.arange(P.shape[0])[:, None] < P.shape[0] * .5)
    add('mantle', 'cuirass', P, (2048, 1300), dict(front=lambda h, z: (z < 116.4) & ~((np.abs(h) > 5.4) & (np.abs(h) < 10) & (z > 112.6)) & ~((np.abs(h) < 5.6) & (z > 113.4 + .1 * h * h)), back=lambda h, z: z < 118.4, side=lambda h, z: (h > 3.6) & (z < 117.8) & (z > 105)), tile='cloth', alpha=am, two=True, relief=1., src='mantle')
    # --- the hood: its opening's edge round to the other edge, by the back
    z = np.concatenate([np.linspace(134.2, 126.6, 34), np.linspace(126.3, 112.6, 52)]); aw = I(z, (134.3, .5), (133.6, 2), (132, 4.1), (130, 5.3), (128, 6), (126, 6.7), (124, 7.4), (122, 8.3), (120, 9.3), (118, 10), (116, 9.6), (112, 8.6))
    HF = I(z, (134.3, 1.6), (133.4, 3.4), (132, 5.8), (130, 8.6), (128, 10.8), (126.6, 12.2), (124, 11.2), (120, 9.6), (112, 8.4)); HB = I(z, (134.3, -.8), (133.4, -3.4), (132, -5), (130, -6.2), (128, -7), (126, -7.6), (124, -8.2), (122, -9.2), (120, -10.7), (118.4, -11), (116, -10.4), (112, -9.4))
    rx = I(z, (126.6, 0), (126, 2.2), (124, 3.9), (122, 5.2), (120, 6.4), (118, 7.6), (116, 8.6), (114, 8.6), (112, 8)); ry = I(z, (126.6, 12.2), (126, 10.6), (124.8, 8.8), (124, 7.2), (122, 5.6), (120.5, 4.4), (118.8, 2.8), (117, 1.6), (114, 2.4), (112, 4))
    rows = []; nt = 96; yc = (HF + HB) / 2 * .4
    for q in range(len(z)):
        t = np.linspace(-np.pi, np.pi, 721); c, s_ = sp(np.cos(t), .95), sp(np.sin(t), .95); pt = np.stack([aw[q] * s_, yc[q] + np.where(c > 0, (HF[q] - yc[q]) * c, (yc[q] - HB[q]) * c)], 1)   # t=0 front
        if z[q] < 126.5:                                                            # cut back to the opening's edge
            side = pt[360:]; j = int(np.argmin(np.hypot(side[:, 0] - rx[q], (side[:, 1] - ry[q]) * .8))); arc = side[j:].copy(); w = np.clip(1 - np.arange(len(arc)) / 90, 0, 1)[:, None] ** 2; arc = arc + w * (np.array([rx[q], ry[q]]) - arc[0])
        else: arc = pt[360:].copy()
        d = np.r_[0, np.cumsum(np.hypot(*np.diff(arc, axis=0).T))]; g = np.linspace(0, d[-1], nt // 2); arc = np.stack([np.interp(g, d, arc[:, c]) for c in (0, 1)], 1); full = np.vstack([arc * [1, 1], (arc * [-1, 1])[::-1][1:]]); rows.append(np.c_[full, np.full(len(full), z[q])])
    P = np.array(rows)[:, ::-1]; n = gnorm(P); vv = np.linspace(0, 1, len(z))[:, None]; g = np.linspace(-1, 1, P.shape[1])[None]
    P = P + n * (np.clip((vv - .1) * 3, 0, 1) * (.22 * np.sin(g * 9 + vv * 14) + .16 * np.sin(vv * 30 + 5 * np.abs(g))) * np.clip((1 - np.abs(g)) * 5, 0, 1))[..., None]
    def ah(u_, v_, P): m, n = P.shape[:2]; e = np.arange(n); d = np.minimum(e, n - 1 - e)[None]; r = np.interp(np.arange(m), np.arange(m), rag(m, n * .016, 77, m / 40))[:, None]; return (d >= r) | (P[..., 2] > 126.9)
    add('hood', 'hood', P, (1700, 1100), dict(front=lambda h, z: (z > 117.6) | (np.abs(h) > 5), back=lambda h, z: z > 118.6, side=lambda h, z: (z > 117.8) | (h < 6)), tile='cloth', alpha=ah, two=True, thick=.3, relief=1.2)
    # --- the legs, the boots and their greaves
    z = np.linspace(80, 9, 98); f = np.clip((80 - z) / 40, 0, 1); P = loft(z, I(z, (80, 5.6), (69, 7.4), (50, 11), (45, 12), (40, 12.2), (30, 13.4), (17, 14.6), (9, 15.2)), I(z, (80, 0), (69, -.6), (50, -.6), (40, -3.4), (30, -5.6), (17, -6.8)), I(z, (80, 6), (69, 7.4), (55, 7), (48, 6.6), (45, 6.2), (42, 5.6), (38, 4.6), (30, 4.3), (17, 3.2)), I(z, (80, 7), (69, 7.8), (50, 7.6), (45, 7.2), (40, 6.4), (30, 5), (17, 3.6)), I(z, (80, 8), (69, 8.6), (50, 7.8), (40, 7.2), (30, 6), (17, 3.8)), 56, 1.)
    add('legs', 'cuirass', P, (900, 1100), dict(front=lambda h, z: (z < 48.5) & (z > 38.5) & (h > 6) & (h < 17), back=none, side=box(-1.6, 11, 39, 47)), mir=True, relief=2., src='legs')
    z = np.linspace(41.4, 8.4, 128); o_, n_ = I(z, *LEG_OUT), I(z, *LEG_IN); y0 = I(z, (41, 3.2), (30, 1.2), (20, .2), (8, 0)); yf, yb = y0 - I(z, *LEG_HF), y0 - I(z, *LEG_HB)
    zf = np.linspace(8.1, 0, 34); ze = I(zf, (8.4, 0), (0, 1)); z2 = np.r_[z, zf]; full = lambda q, *t: np.r_[q, I(zf, *t)]
    A = full((o_ - n_) / 2, (8.4, 4.05), (6, 4.2), (4.2, 4.6), (3.6, 4.7), (3.4, 5.1), (0, 5.2)); C = full((o_ + n_) / 2, (8.4, 15.6), (6, 16), (3, 16.4), (0, 16.5)); F_ = full(yf, (8.4, .8), (7, 3.4), (6, 5.8), (5, 7.7), (4, 8.5), (3.4, 8.6), (3.2, 9.1), (0, 9)); B_ = full(yb, (8.4, -11), (5, -11.4), (4.2, -11.4), (4, -11.8), (0, -11.8)); S = full(np.zeros_like(z), (8.4, .02), (6, .14), (3, .2), (0, .2)); yc = np.r_[(yf + yb) / 2, I(zf, (8.4, -5), (4, -2.6), (0, -2))]
    P = loft(z2, C - S * 0, yc, A, F_ - yc, yc - B_, 88, .94, S); t = np.linspace(-np.pi, np.pi, 88); w = np.clip(1 - np.arange(len(z2))[:, None] / 22, 0, 1); a_ = np.abs(t - .28); P[..., 2] += w * I(a_, (0, 0), (.9, -3.8), (1.3, -5), (2, -5.4), (4, -5.4))[None]
    add('boots', 'boots', P, (1500, 2300), dict(front=lambda h, z: h > 6, back=lambda h, z: (z < 25) & (np.abs(h) > 8), side=lambda h, z: (h < 12.4) & (h > -9.4) & ((z < 20) | (h > 7.4 - np.clip(29 - z, 0, 9) * .35))), mir=True, thick=.35, relief=1.3, prim='front', src='boots', shift=lambda z: I(z, (41, 3.2), (30, 1.2), (20, .2), (8, 0)))
    return o

_m = {}
def bgmatte(n):
    if n not in _m:
        a = cv2.imread(str(REF / f'armor_{n}.png')).astype(np.float32); bg = np.median(a[:, :36], axis=1)[:, None] * (1 - np.linspace(0, 1, 720)[None, :, None]) + np.median(a[:, -36:], axis=1)[:, None] * np.linspace(0, 1, 720)[None, :, None]
        _m[n] = cv2.GaussianBlur(np.clip((np.abs(a - cv2.GaussianBlur(bg.astype(np.float32), (0, 0), 6)).max(2) - 18) / 24, 0, 1).astype(np.float32), (0, 0), .6)
    return _m[n]

# ---------------------------------------------------------------- paint
TILES = dict(leather=('side', (6.4, 10.8, 26., 29.4)), cloth=('back', (-3.4, 3.2, 54, 84)), plate=('side', (8.2, 15.8, 101.9, 104.8)), metal=('side', (8.2, 15.8, 101.9, 104.8)))
def grade(c):
    """black leather and dark iron, as the sword: the pictures' brown taken out, the worn edges kept as pale iron"""
    L = c @ np.array([.114, .587, .299], np.float32); q = np.clip(L, 0, 1); hi = np.clip((q - .34) / .4, 0, 1); q2 = q * (.62 + .30 * hi); base = np.dstack([q2 * 1.05, q2 * .99, q2 * .955]); return np.clip(base + (c - L[..., None]) * .10 * hi[..., None], 0, 1)
def up(P, w, h): return cv2.resize(P.astype(np.float32), None, fx=1, fy=1) if P.shape[:2] == (h, w) else cv2.remap(P.astype(np.float32), *np.meshgrid(np.linspace(0, P.shape[1] - 1, w, dtype=np.float32), np.linspace(0, P.shape[0] - 1, h, dtype=np.float32)), cv2.INTER_LINEAR)
YS = lambda z: I(z, (134, 4.5), (50, 4.5), (20, 1.5), (0, 0))
def paint(p):
    w, h = p['size']; P = up(p['P'], w, h); N = up(gnorm(p['P']), w, h); N /= np.linalg.norm(N, axis=2, keepdims=True) + 1e-6; x, y, z = P[..., 0], P[..., 1], P[..., 2]
    if p['mir'] and p['name'] == 'brooch': x = -x; N = N * np.array([-1, 1, 1], np.float32)
    if p['mir']: hF, hB = np.abs(x), -np.abs(x)
    else: hF, hB = -x, x
    if p['name'] == 'boots':
        xc, a, yf, yb = (I(z, *LEG_OUT) + I(z, *LEG_IN)) / 2, (I(z, *LEG_OUT) - I(z, *LEG_IN)) / 2, p['shift'](z) - I(z, *LEG_HF), p['shift'](z) - I(z, *LEG_HB); ph = np.arctan2((np.abs(x) - xc) / a, (y - (yf + yb) / 2) / (yf - yb) * 2); k = np.clip((z - 18) / 4, 0, 1); fr = np.clip((1.45 - np.abs(ph)) * 5, 0, 1)
        hF = (hF * (1 - k) + (xc + a * .97 * np.clip(ph / 1.4, -1, 1)) * k).astype(np.float32); N = N.copy(); N[..., 1] = np.where((ph > -1.6) & (ph < 1.6), N[..., 1] * (1 - k) + (.3 + .7 * fr) * k, N[..., 1]); hold = 1 - fr * k
    hS = (p['shift'] or YS)(z) - y; V = [('front', hF, np.clip(N[..., 1], 0, 1)), ('back', hB, np.clip(-N[..., 1], 0, 1)), ('side', hS, np.abs(N[..., 0]))]
    C = np.zeros((h, w, 3), np.float32); S = np.zeros((h, w), np.float32); D = np.zeros((h, w), np.float32); Rn = np.zeros((h, w), np.float32); Tr = np.zeros((h, w), np.float32)
    for n, a, f in V:
        m = np.broadcast_to(p['masks'][n](a, z), a.shape).astype(np.float32)
        if n != 'side' or p['name'] not in ('cloak',): m = m * (cv2.erode(cv2.remap(bgmatte(n), (CAL[n][1] + a * CAL[n][0]).astype(np.float32), (CAL[n][2] - z * CAL[n][0]).astype(np.float32), 1), np.ones((5, 5))) > .92)
        m = cv2.GaussianBlur(cv2.erode(m, np.ones((9, 9))), (0, 0), 4); m = m * hold if p['name'] == 'boots' and n == 'side' else m; k = m * (np.clip(f, .02, 1) ** (5 if n != 'side' else 4) if n != p['prim'] and p['name'] != 'cloak' else np.clip(f - .3, 0, 1) * (4 if p['name'] != 'boots' else np.clip((z - 8) / 6, .25, 4))); C += tap(n, a, z) * k[..., None]; D += tap(n, a, z, 'd') * k; Rn += tap(n, a, z, 'run') * k; Tr += tap(n, a, z, 'trm') * k; S += k
    n, (x0, x1, z0, z1) = TILES[p['tile']]; pw = np.linalg.norm(np.gradient(P, axis=1), axis=2); ph = np.linalg.norm(np.gradient(P, axis=0), axis=2); U = np.cumsum(np.broadcast_to(pw.mean(0)[None], (h, w)), 1); Vv = np.cumsum(np.broadcast_to(ph.mean(1)[:, None], (h, w)), 0)
    tri = lambda q, L: np.abs((q % (2 * L)) - L); T = tap(n, (x0 + tri(U * .83 + 3 * np.sin(Vv * .11), x1 - x0)).astype(np.float32), (z0 + tri(Vv * .9 + 2 * np.sin(U * .13), z1 - z0)).astype(np.float32)); T2 = T
    if S.max() > 0:
        ok = S > .02; T2 = T * (np.median(C[ok] / S[ok][:, None]) / max(np.median(T), 1e-3)) ** .8 if ok.any() else T
    g = np.clip(S / .012, 0, 1)[..., None]; g = g * g * (3 - 2 * g); col = C / np.maximum(S, 1e-5)[..., None] * g + T2 * (1 - g)
    if p['name'] == 'skirt_under': col = col * .6
    A = np.ones((h, w), np.float32)
    if p['alpha']: A = np.broadcast_to(p['alpha'](None, None, P), (h, w)).astype(np.float32)
    Rn, Tr = [np.clip(q / np.maximum(S, 1e-5) * g[..., 0], 0, 1) for q in (Rn, Tr)]
    if p['alpha']:                                     # (the torn edges: a hair of light along the shreds, fraying inward)
        d = cv2.distanceTransform((A > .5).astype(np.uint8), cv2.DIST_L2, 5) * float(np.median(pw)); e = np.exp(-(d / .15) ** 1.3) * (A > .5); Tr = np.maximum(Tr, e * (.55 + .45 * np.clip(L_(col) * 5, 0, 1)) * (0 if p['name'] == 'skirt_under' else 1) * (np.clip((1 - np.abs(np.linspace(-1, 1, w)))[None] * 14, .25, 1) if p['name'] == 'cloak' else 1))
    if p['name'] == 'vambrace': Tr = Tr * .5
    return col, D / np.maximum(S, 1e-5) * g[..., 0], A, Rn, Tr
L_ = lambda c: c @ np.array([.114, .587, .299], np.float32)
def nmap(L, k):
    a = cv2.GaussianBlur(L, (0, 0), 1.); gx, gy = cv2.Sobel(a, cv2.CV_32F, 1, 0) * k, cv2.Sobel(a, cv2.CV_32F, 0, 1) * k; n = np.dstack([-gx, -gy, np.ones_like(a)]); return n / np.linalg.norm(n, axis=2, keepdims=True)
SHEETS = {'cuirass': (4096, 4096), 'hood': (2048, 2048), 'gauntlets': (2048, 2048), 'boots': (2048, 2560)}
PLACE = dict(cloak=(4, 4), mantle=(1516, 4), skirt=(1516, 1316), buckle=(3576, 4), brooch=(3576, 276), tunic=(4, 2416), sleeve=(1516, 2416), legs=(2628, 2416), skirt_under=(4, 3636), plate1=(1516, 3528), plate2=(2288, 3528), plate3=(3060, 3528))
def pack(ps):
    """each piece's parts laid in its sheet, row by row"""
    for pc in SHEETS:
        W_, H_ = SHEETS[pc]; x = y = rh = 0
        for p in ps:
            if p['name'] in PLACE: p['at'] = PLACE[p['name']]
        for p in sorted([p for p in ps if p['piece'] == pc and p['name'] not in PLACE], key=lambda p: -p['size'][1]):
            w, h = p['size']
            if x + w + 8 > W_: x, y, rh = 0, y + rh + 8, 0
            p['at'] = (x + 4, y + 4); x += w + 8; rh = max(rh, h)
            assert y + h + 8 <= H_, (pc, p['name'], y + h)
def bake(only=None):
    ps = pieces(); pack(ps); gl = {pc: [np.zeros((h, w), np.uint8) for _ in 'ab'] for pc, (w, h) in SHEETS.items()}; out = {pc: (np.zeros((h, w, 3), np.uint8), np.zeros((h, w), np.uint8), np.full((h, w, 3), (128, 128, 255), np.uint8)) for pc, (w, h) in SHEETS.items()}
    for p in ps:
        col, D, A, Rn, Tr = paint(p); L = col @ np.array([.114, .587, .299], np.float32); n = nmap(np.clip(L, 0, 1) - .6 * cv2.GaussianBlur(L, (0, 0), 7), 1.5) + nmap(cv2.GaussianBlur(D, (0, 0), 2.) * 30, 1.6) * [1, 1, .6]; n /= np.linalg.norm(n, axis=2, keepdims=True)
        x, y = p['at']; w, h = p['size']; c, a, m = out[p['piece']]; E = 4
        ex = lambda q: cv2.copyMakeBorder(q, E, E, E, E, cv2.BORDER_REPLICATE); sl = np.s_[y - E:y + h + E, x - E:x + w + E]
        c[sl] = ex((grade(np.clip(col, 0, 1)) * 255).astype(np.uint8)); [g_.__setitem__(sl, ex((q * 255).astype(np.uint8))) for g_, q in zip(gl[p['piece']], (Rn, Tr))]; a[sl] = ex((A * 255).astype(np.uint8)); m[sl] = ex(((n * .5 + .5) * 255).astype(np.uint8)); np.save(W / f"rel_{p['name']}.npy", cv2.resize(D, p['P'].shape[1::-1], interpolation=cv2.INTER_AREA)); print(p['name'], 'painted', flush=True)
    [cv2.imwrite(str(W / f'{pc}_{k}.png'), q) for pc in SHEETS for k, q in zip(('rune', 'edge'), gl[pc])]
    g = paint_glove(); L = g @ np.array([.114, .587, .299], np.float32); x, y = GLOVE['at']; w, h = GLOVE['size']; c, a, m = out['gauntlets']; n = nmap(L - .6 * cv2.GaussianBlur(L, (0, 0), 7), 1.5); c[y:y + h, x:x + w] = (grade(np.clip(g, 0, 1)) * 255).astype(np.uint8); a[y:y + h, x:x + w] = 255; m[y:y + h, x:x + w] = ((n * .5 + .5) * 255).astype(np.uint8)
    for pc, (c, a, m) in out.items(): cv2.imwrite(str(W / f'{pc}_d.png'), np.dstack([c, a])); cv2.imwrite(str(W / f'{pc}_n.png'), m[..., ::-1])

def shape(name, V, sex='m', wt=1.):
    """the man's full-weight armour brought to a woman's figure and a light one's: every layer round its own limb's middle"""
    V = V.copy(); x, y, z = V.T; f = sex == 'f'; t = 1. - (0 if wt else .07); X = np.abs(x); sg = np.sign(x)
    base = name.replace('_r', '')
    if base in ('sleeve', 'vambrace') or base.startswith('plate'):
        O, N_, F_, B_ = (ARM_OUT, ARM_IN, ARM_HF, ARM_HB) if base != 'vambrace' else (VAM_OUT, VAM_IN, VAM_HF, VAM_HB); zz = np.clip(z, 73, 113); xc, yc, _, _ = arm_ring(zz, O, N_, F_, B_); k = t * ((.86 if base in ('sleeve', 'vambrace') else .88) if f else 1.)
        k = np.where(z < 76, np.interp(z, [72, 76], [max(k, .9), k]), k); V[:, 0] = sg * (xc + (X - xc) * k - (1.0 if f and not base == 'vambrace' else 0) * np.clip((z - 88) / 14, 0, 1)); V[:, 1] = yc + (y - yc) * k
    elif base in ('legs', 'boots'):
        xc = np.interp(z, [0, 17, 30, 45, 50, 69, 80], [15.5, 14.8, 13.5, 12, 11, 7.4, 5.6]); yc = np.interp(z, [0, 17, 30, 40, 50, 80], [-3, -5.5, -5, -3, -.6, 0]); k = np.interp(z, [0, 9, 14, 41, 80], [.95, .93, .87, .87, .92]) if f else 1.; k = k * np.where(z < 10, 1, t); V[:, 0] = sg * (xc + (X - xc) * k); V[:, 1] = yc + (y - yc) * k
    else:
        k = np.interp(z, [40, 60, 78, 85, 90, 96, 102, 110, 118], [.98, .97, .95, .87, .84, .88, .91, .93, .97]) if f else 1.; q = k * (t if base != 'hood' else 1.)
        if base == 'cloak': q = np.interp(z, [20, 70, 110], [1., .97, .93]) if f else 1.
        if base in ('buckle', 'brooch', 'brooch_r'): zc, xm = (85.1, 0) if base == 'buckle' else (110.5, 7.1); kk = float(np.interp(zc, [85.1, 110.5], [.87, .93])) * t if f else t; V[:, 0] = x - sg * (xm - xm * kk) if xm else x * .94; V[:, 1] = y * (np.interp(zc, [85, 110], [.9, .95]) if f else 1.) * (1 - (1 - t) * .8); return V
        V[:, 0] = x * q
        if base not in ('cloak', 'hood'):
            V[:, 1] = y * ((np.interp(z, [40, 78, 85, 92, 110, 118], [.98, .95, .9, .9, .95, .98]) if f else 1.) * (1 - (1 - t) * .8))
            if f and base == 'tunic': V[:, 1] += np.clip(y / 5, 0, 1) * 2.2 * np.exp(-((z - 99.5) / 5.2) ** 2) * np.clip(1.25 - (np.abs(np.abs(x) - 5.) / 6.5) ** 2, 0, 1)
            if f and base == 'mantle': V[:, 1] += np.clip(y / 5, 0, 1) * .9 * np.clip((112 - z) / 5, 0, 1)
    return V
LIGHT = .64; FLIP = True
def geometry(sex='m', wt=1., light=True):
    """-> {part: V, F, UV, N...} with the pictures' relief raised, plates given their edge, the other arm and leg mirrored"""
    ps = pieces(); pack(ps); o = []
    for p in ps:
        P0 = p['P'].astype(float); closed_ = np.allclose(P0[:, 0], P0[:, -1], atol=1e-6); H0, W0 = P0.shape[:2]; P = up(P0, max(8, int(W0 * LIGHT)), max(8, int(H0 * LIGHT))).astype(float) if light else P0; n = gnorm(P); rel = cv2.resize(np.load(W / f"rel_{p['name']}.npy"), P.shape[1::-1], interpolation=cv2.INTER_AREA) * 26 * p['relief']; rel = rel * np.clip(P[..., 2] / 9, .35, 1) if p['name'] == 'boots' else rel; P = P + n * np.clip(rel, -.6, .8)[..., None]
        if np.allclose(p['P'][:, 0], p['P'][:, -1], atol=1e-6): P[:, -1] = P[:, 0]
        h, w = P.shape[:2]; x, y = p['at']; sw, sh = SHEETS[p['piece']]; u, v = np.meshgrid((x + .5 + np.linspace(0, 1, w) * (p['size'][0] - 1)) / sw, (y + .5 + np.linspace(0, 1, h) * (p['size'][1] - 1)) / sh)
        i = np.arange(h * w).reshape(h, w); q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); F = np.vstack([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]); V, UV, N = P.reshape(-1, 3), np.dstack([u, v]).reshape(-1, 2), gnorm(P).reshape(-1, 3)
        gn = None
        if p['alpha']:
            A = p['alpha'](None, None, up(P, w * 4, h * 4)); A = cv2.dilate(np.broadcast_to(A, (h * 4, w * 4)).astype(np.uint8), np.ones((9, 9))); keep = A[::4, ::4].reshape(-1) > 0; F = F[keep[F].any(1)]
        if p['thick']:
            ring = i[:, 0] if False else None; closed = np.allclose(p['P'][:, 0], p['P'][:, -1], atol=1e-6)
            loops = [i[0], i[-1]] + ([] if closed else [i[:, 0], i[:, -1]])
            for L in loops:
                b = len(V); V = np.vstack([V, V[L], V[L] - N[L] * p['thick']]); UV = np.vstack([UV, UV[L], UV[L]]); N = np.vstack([N, N[L], N[L]]); k = len(L); a_ = np.arange(k - 1); F = np.vstack([F, np.c_[b + a_, b + a_ + 1, b + k + a_ + 1], np.c_[b + a_, b + k + a_ + 1, b + k + a_]])
        if p['name'] == 'boots': L = i[-1]; b = len(V); c_ = V[L].mean(0); V = np.vstack([V, V[L], c_]); UV = np.vstack([UV, UV[i[-3]], UV[i[-3]].mean(0)]); N = np.vstack([N, np.repeat([[0, 0, -1.]], len(L) + 1, 0)]); a_ = np.arange(len(L) - 1); q_ = np.c_[b + a_, b + a_ + 1, np.full(len(a_), b + len(L))]; q_ = q_ if np.cross(V[q_[0, 1]] - V[q_[0, 0]], V[q_[0, 2]] - V[q_[0, 0]])[2] < 0 else q_[:, ::-1]; F = np.vstack([F, q_])
        gn = N; V = shape(p['name'], V, sex, wt); N = N if sex == 'm' and wt == 1 else None
        if N is None:
            k = np.unique(np.round(V, 2), axis=0, return_inverse=True)[1].ravel(); fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); S_ = np.zeros((k.max() + 1, 3)); [np.add.at(S_, k[F[:, c]], fn) for c in range(3)]; N = S_[k]; N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
            if (N * gn).sum() < 0: N = -N
        fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
        if (fn * N[F[:, 0]]).sum() < 0: F = F[:, ::-1]
        use = np.zeros(len(V), bool); use[F.ravel()] = True; re_ = np.cumsum(use) - 1; V, UV, N, F = V[use], UV[use], N[use], re_[F]
        o.append(dict(name=p['name'], piece=p['piece'], V=V, F=F, UV=UV, N=N, src=p['src'], two=p['two'], alpha=p['alpha'] is not None))
        if p['mir']: o.append(dict(o[-1], name=p['name'] + '_r', V=V * [-1, 1, 1], N=N * [-1, 1, 1], F=F[:, ::-1]))
    return o
def skin_shapes(nif, names=None):
    import os, subprocess, armview
    subprocess.run(['/home/claude/tools/shapeobj', str(nif), str(W / f'x{os.getpid()}.obj')], check=True, capture_output=True); return {k: v for k, v in armview.obj(W / f'x{os.getpid()}.obj').items() if names is None or k in names}
def hands(sex='m', wt=1, fp=False):
    """Skyrim's own hands made gloves: a little fuller, painted from the pictures' - the back of the hand off the side picture, the rest plain leather"""
    g = '' if sex == 'm' else 'fe'; f = f"{'1stperson' if fp else ''}{g}malehands_{wt}.nif"; A_ = 'build/vanilla/meshes/actors/character/character assets/'; (V, F, _), = skin_shapes(ROOT / (A_ + f)).values(); (V1, F, _), = skin_shapes(ROOT / (A_ + f.replace('_0.nif', '_1.nif'))).values()     # (both weights cut alike, point for point)
    n = np.zeros_like(V); fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    for c in range(3): np.add.at(n, F[:, c], fn)
    k = np.round(V, 3); _, inv = np.unique(k, axis=0, return_inverse=True); s = np.zeros((inv.max() + 1, 3)); np.add.at(s, inv.ravel(), n); n = s[inv.ravel()]; n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
    cz = np.array([[29.2, 5.0]]) ; q = np.clip((V[:, 2] - 70.5) / 3, 0, 1)[:, None]; F = F[V1[F, 2].max(1) < 75.5] if not fp else F; f1 = np.cross(V1[F[:, 1]] - V1[F[:, 0]], V1[F[:, 2]] - V1[F[:, 0]]); fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    P = V + n * (.16 - .9 * q); fn /= np.linalg.norm(fn, axis=1, keepdims=True) + 1e-9; f1 /= np.linalg.norm(f1, axis=1, keepdims=True) + 1e-9; out = (f1[:, 0] * np.sign(V1[F[:, 0], 0])) > .05; (x, y), (w, h), (sw, sh) = GLOVE['at'], GLOVE['size'], SHEETS['gauntlets']
    z0, z1, y0, y1 = 59.5, 76, V[:, 1].min(), 11.5; ua = np.c_[(y1 - V[:, 1]) / (y1 - y0) * .5, (z1 - V[:, 2]) / (z1 - z0)]; ub = np.c_[.5 + np.clip((V[:, 1] - y0) / (y1 - y0), 0, 1) * .5, (z1 - V[:, 2]) / (z1 - z0)]
    U = np.vstack([ua, ub]); U = np.clip(U, .003, .997) * [w - 1, h - 1] + [x + .5, y + .5]; return np.vstack([P, P]), np.where(out[:, None], F, F + len(V)), U / [sw, sh], np.vstack([n, n]), np.r_[np.arange(len(V)), np.arange(len(V))]
GLOVE = dict(at=(1316, 4), size=(720, 720))
def paint_glove():
    w, h = GLOVE['size']; q = np.linspace(0, 1, w // 2)[None]; z = 74.2 - np.linspace(0, 1, h)[:, None] * 13.4; a = tap('side', np.broadcast_to(2.6 + q * 8.9, (h, w // 2)).astype(np.float32), np.broadcast_to(z, (h, w // 2)).astype(np.float32))
    tri = lambda x, L: np.abs((x % (2 * L)) - L); X = q * 8.9; Z = np.linspace(0, 1, h)[:, None] * 16; b = tap('side', np.broadcast_to(6.6 + tri(X * .9, 4), (h, w // 2)).astype(np.float32), np.broadcast_to(26.2 + tri(Z * .9, 3), (h, w // 2)).astype(np.float32)); m = bgmatte('side'); s, cx, g = CAL['side']
    hand = np.clip(cv2.GaussianBlur(a.mean(2), (0, 0), 9) * 6, 0, 1)[..., None]; return np.hstack([a * hand + b * (1 - hand), b * .9])
# ---------------------------------------------------------------- the rig and the game's files
def nightingale(sex):
    """the Nightingale suit's own weights, by what they hold: the body, its cape, its arms, its hood, boots and gloves"""
    import subprocess; out = {}; T = '/home/claude/tools/'
    for f in ('torso', 'cowl', 'boots', 'gauntlets'):
        j = W / f'ng_{f}_{sex}.json'; subprocess.run([T + 'skindump', str(ROOT / f'build/vanilla/meshes/armor/nightingale/{sex}/{f}_1.nif'), str(j)], check=True); g = skin_shapes(ROOT / f'build/vanilla/meshes/armor/nightingale/{sex}/{f}_1.nif')
        for s in json.loads(j.read_text())['shapes']:
            if s['name'] == 'EyeCover': continue
            V = g[s['name']][0]; Wt = np.zeros((len(V), len(s['bones']))); nm = [b['n'] for b in s['bones']]
            for k, b in enumerate(s['bones']):
                if b['w']: a = np.array(b['w']); Wt[a[:, 0].astype(int), k] = a[:, 1]
            out.setdefault(f, []).append((V, Wt / np.maximum(Wt.sum(1, keepdims=True), 1e-6), nm))
    return out
def hand_weights(sex, wt, fp=False):
    import subprocess; j = W / 'hw.json'; f = f"{'1stperson' if fp else ''}{'' if sex == 'm' else 'fe'}malehands_{wt}.nif"; subprocess.run(['/home/claude/tools/skindump', str(ROOT / f'build/vanilla/meshes/actors/character/character assets/{f}'), str(j)], check=True); s = json.loads(j.read_text())['shapes'][0]
    Wt = np.zeros((len(s['v']), len(s['bones'])))
    for k, b in enumerate(s['bones']):
        if b['w']: a = np.array(b['w']); Wt[a[:, 0].astype(int), k] = a[:, 1]
    return Wt, [b['n'] for b in s['bones']]
class Rig:
    def __init__(s, sex):
        import subprocess; k = W / f'skel_{sex}.json'; subprocess.run(['/home/claude/tools/skindump', str(ROOT / ('build/vanilla/meshes/actors/character/character assets' + ('/skeleton.nif' if sex == 'm' else ' female/skeleton_female.nif'))), str(k)], check=True); s.nodes = json.loads(k.read_text())['nodes']; s.names = [n for n in s.nodes if n.startswith(('NPC ', 'Skirt'))]; s.ix = {n: i for i, n in enumerate(s.names)}
        ng = nightingale(sex); s.src = {}
        def full(L):
            Vs, Ws = [], []
            for V, Wt, nm in L: q = np.zeros((len(V), len(s.names))); [q.__setitem__((slice(None), s.ix[n]), q[:, s.ix[n]] + Wt[:, i]) for i, n in enumerate(nm)]; Vs.append(V); Ws.append(q)
            return np.vstack(Vs), np.vstack(Ws)
        V, Q = full(ng['torso']); back = Q[:, [s.ix[f'SkirtBBone0{i}'] for i in (1, 2, 3)]].sum(1) > .02; arm = sum(Q[:, s.ix[n]] for n in s.names if any(k in n for k in ('UpperArm', 'Upperarm', 'Forearm', 'Hand'))) ; leg = sum(Q[:, s.ix[n]] for n in s.names if any(k in n for k in ('Thigh', 'Calf', 'Foot')))
        cape = back | ((V[:, 1] < -9.5) & (V[:, 2] > 60) & (np.abs(V[:, 0]) < 17) & (arm < .1)); G = full(ng['gauntlets'][:1]); B = full(ng['boots']); H = full(ng['cowl'])
        s.src = dict(arms=(np.vstack([V[arm > .25], G[0]]), np.vstack([Q[arm > .25], G[1]])), tunic=(V[(arm < .05) & ~back & (leg < .3)], Q[(arm < .05) & ~back & (leg < .3)]), cape=(V[cape], Q[cape]), mantle=(V[~back & (V[:, 2] > 88)], Q[~back & (V[:, 2] > 88)]), hood=(np.vstack([H[0]]), H[1]), legs=(np.vstack([V[leg > .3], B[0]]), np.vstack([Q[leg > .3], B[1]])), boots=(np.vstack([B[0], V[(leg > .5) & (V[:, 2] > 26)]]), np.vstack([B[1], Q[(leg > .5) & (V[:, 2] > 26)]])))
    def weigh(s, part, V):
        k = part['src']; name = part['name']; n = len(s.names); one = lambda b: np.eye(n)[s.ix[b]]
        if k == 'skirt':                                  # (Skyrim's own skirt bones, front, back and sides, with the thighs' pull so no knee comes through)
            x, y, z = V.T; t = np.arctan2(x / 1.25, y); dirs = dict(F=0, R=np.pi / 2, L=-np.pi / 2, B=np.pi); q = np.zeros((len(V), n)); w = {d: np.clip(np.cos(np.angle(np.exp(1j * (t - a)))), 0, 1) ** 2 for d, a in dirs.items()}; tot = sum(w.values()); h = np.clip((76 - z) / 12.8, 0, 2); c = [np.clip(1 - h, 0, 1), np.clip(1 - np.abs(h - 1), 0, 1), np.clip(h - 1, 0, 1)]
            for d in dirs:
                for i in range(3): q[:, s.ix[f'Skirt{d}Bone0{i + 1}']] += w[d] / tot * c[i]
            sd = np.clip(.5 + x / 9, 0, 1); th = sd[:, None] * one('NPC R Thigh [RThg]') + (1 - sd[:, None]) * one('NPC L Thigh [LThg]'); m = (.42 * np.clip((78 - z) / 14, 0, 1) * np.clip(.65 + .35 * np.cos(t), 0, 1))[:, None]; q = q * (1 - m) + th * m; top = np.clip((z - 74) / 7, 0, 1)[:, None]; return q * (1 - top) + top * (one('NPC Pelvis [Pelv]') * .6 + one('NPC Spine [Spn0]') * .4)
        S, Q = s.src['arms' if name.startswith(('sleeve', 'vambrace', 'plate')) else 'tunic' if k == 'cuirass' else k]; m = np.array([1, .35, 1.]) if k == 'cape' else np.ones(3); d, i = cKDTree(S * m).query(V * m, k=min(14, len(S))); w = 1 / np.maximum(d, .6) ** 2; w /= w.sum(1, keepdims=True); q = (Q[i] * w[..., None]).sum(1)
        if k == 'cape':                                   # (the cloak: down the back's own bones, then Skyrim's back-skirt chain)
            kn = [(112, 'NPC Spine2 [Spn2]'), (92, 'NPC Spine2 [Spn2]'), (83, 'NPC Spine1 [Spn1]'), (76, 'SkirtBBone01'), (64, 'SkirtBBone02'), (51, 'SkirtBBone03'), (0, 'SkirtBBone03')]; zt = np.arange(0, 125, .5); q = np.zeros((len(zt), n)); [q.__setitem__((slice(None), s.ix[b]), q[:, s.ix[b]] + np.clip(np.interp(zt, sorted(k_ for k_, _ in kn), [1. if (k_, b) in kn else 0. for k_ in sorted(k_ for k_, _ in kn)]), 0, 1)) for b in dict.fromkeys(b for _, b in kn)]
            q = cv2.GaussianBlur(q.astype(np.float32), (1, 0) if 0 else (1, 81), 0, sigmaY=16, borderType=cv2.BORDER_REPLICATE); q = q / q.sum(1, keepdims=True); f = np.clip(V[:, 2] / .5, 0, len(zt) - 1.01); i0 = f.astype(int); u = (f - i0)[:, None]; q = q[i0] * (1 - u) + q[i0 + 1] * u
        if name.startswith('plate'):                      # (a plate moves whole: the shoulder's own bone for the top one, the arm's for the lower)
            sd = 'R' if V[:, 0].mean() > 0 else 'L'; a, u = one(f'NPC {sd} Pauldron'), one(f'NPC {sd} UpperArm [{sd}Uar]'); r = {'1': .55, '2': .15, '3': 0.}[name[5]]; q = np.repeat((a * r + u * (1 - r))[None], len(V), 0)
        if name in ('buckle',): q = np.repeat((one('NPC Spine [Spn0]') * .5 + one('NPC Spine1 [Spn1]') * .5)[None], len(V), 0)
        if name.startswith('brooch'): q = np.repeat(q.mean(0)[None], len(V), 0)
        if k == 'hood': up_ = np.clip((V[:, 2] - 113) / 7, 0, 1)[:, None]; q = q * (1 - up_) + one('NPC Head [Head]') * up_
        return q
import doomcape as CLOTH                                         # (which cloth: another set gives its own - tools/robecloth.py)
EMIT, PALE = '0.80,0.92,1.0', (196, 214, 232)                     # its light, and the pale paint under it
MATTE = None                                                      # (a set's own: how much of the shine each colour keeps)
SETNAME = 'doomcaller'; CLOTHXML = 'DoomcallerCloak.xml'
TXD = 'textures\\CurseOfAlduin\\armour\\doomcaller\\'
TONE = None                                                # (a set's own last word on its colours, by sheet: tools/necroarmour.py)
def textures():
    from PIL import Image; sys.argv = sys.argv[:1]; sys.path.insert(0, str(ROOT / 'tools')); from assets import write_dds_mips
    D = ROOT / 'assets/fx/Textures/CurseOfAlduin/armour' / SETNAME; D.mkdir(parents=True, exist_ok=True)
    for pc in SHEETS:
        c = cv2.cvtColor(cv2.imread(str(W / f'{pc}_d.png'), -1), cv2.COLOR_BGRA2RGBA); c = TONE(pc, c) if TONE else c; n = cv2.cvtColor(cv2.imread(str(W / f'{pc}_n.png')), cv2.COLOR_BGR2RGB); L = cv2.GaussianBlur(c[..., :3].mean(2).astype(np.float32) / 255, (0, 0), 1); sp_ = np.clip(.12 + 1.15 * L, 0, .9); q_ = cv2.GaussianBlur(c[..., :3].astype(np.float32), (0, 0), 2); sp_ = sp_ * (1 - .88 * np.clip((q_[..., 2] - q_[..., 0] * 1.25 - 2) / 10, 0, 1)) if SETNAME == 'battlemage' else sp_ * MATTE(q_, pc) if MATTE else sp_; sp_ = (sp_ * 255).astype(np.uint8);   # (Dec 22, his game: the blue wool shone grey like wet leather)
        cut = pc in ('cuirass', 'hood')
        write_dds_mips(Image.fromarray(c if cut else c[..., :3]), D / f'{pc}_d.dds', 'DXT5' if cut else 'DXT1'); write_dds_mips(Image.fromarray(np.dstack([n, sp_])), D / f'{pc}_n.dds', 'DXT5')
        r, e = [cv2.resize(cv2.imread(str(W / f'{pc}_{k}.png'), 0), None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA) for k in ('rune', 'edge')]
        for k, q in (('g1', r), ('g3', cv2.max(r, (e * .75).astype(np.uint8)))): write_dds_mips(Image.fromarray(np.repeat(q[..., None], 3, 2)), D / f'{pc}_{k}.dds', 'DXT1')
        # (Dec 22, his game: Skyrim multiplies a glow by the paint under it, and this leather is nearly black - on the tiers that light them the strokes are painted pale)
        for k, q in (('d1', r), ('d3', cv2.max(r, (e * .75).astype(np.uint8)))):
            m = np.clip(cv2.resize(q, (c.shape[1], c.shape[0]), interpolation=cv2.INTER_LINEAR).astype(np.float32) / 255 * 1.25, 0, 1)[..., None]; q2 = c.copy(); q2[..., :3] = c[..., :3] * (1 - m) + np.array(PALE, np.float32) * m
            write_dds_mips(Image.fromarray(q2 if cut else q2[..., :3]), D / f'{pc}_{k}.dds', 'DXT5' if cut else 'DXT1')
def write(path, rig, shapes, tier, part, cape=False):
    import subprocess; K = CLOTH; path.parent.mkdir(parents=True, exist_ok=True); L = [f'template x', f'out {path}']; used = sorted({b for s in shapes for b in np.unique(s['bi']) if b < len(rig.names)} | ({rig.ix[b] for b in K.kin()} if cape else set())); re_ = {b: i for i, b in enumerate(used)}
    for b in used: g = rig.nodes[rig.names[b]]['g']; L.append(f'bone {rig.names[b]}| ' + ' '.join(f'{x:.6f}' for x in g[10:] + g[1:10]))
    if cape:                                              # (Dec 22: the cloak's own cloth bones, each column a chain under the upper back; the file FSMP reads)
        nb = len(used); L += [f'bone {n}| ' + ' '.join(f'{x:.6f}' for x in (*p, 1, 0, 0, 0, 1, 0, 0, 0, 1)) for n, p in zip(K.NAMES, K.GRID)] + [f'under {nb + i} {re_[rig.ix[p]] if isinstance(p, str) else nb + p}' for i, p in enumerate(K.parents())] + ['compact', f'extra HDT Skinned Mesh Physics Object|{K.XMLPATH}']; re_.update({len(rig.names) + i: nb + i for i in range(len(K.NAMES))})
    for s in [y for x in shapes for y in split(x)]:
        gl = f" glow={TXD}{s['sheet']}_g{3 if tier == 3 else 1}.dds emit={EMIT} emitmult=1.7" if tier else ''; L.append(f"shape {s['name']} diffuse={TXD}{s['sheet']}_d{(0, 1, 1, 3)[tier] or ''}.dds normal={TXD}{s['sheet']}_n.dds{gl} spec=.5 gloss=42" + (' alpha=test' if s['cut'] else ''))
        w = s['bw']; L += [' '.join([f'v {a[0]:.4f} {a[1]:.4f} {a[2]:.4f} {t[0]:.6f} {t[1]:.6f} {n[0]:.4f} {n[1]:.4f} {n[2]:.4f}'] + [f'{re_[b]} {x:.4f}' for b, x in zip(bi, bw) if x > 0]) for a, t, n, bi, bw in zip(s['V'], s['UV'], s['N'], s['bi'], w)]; L += [f't {a} {b} {c}' for a, b, c in s['F']]
    j = W / 'rig.job'; j.write_text('\n'.join(L) + '\n'); r = subprocess.run(['/home/claude/tools/rigwrite', str(j)], capture_output=True, text=True); assert r.returncode == 0, r.stderr
    t = path.with_suffix('.part.nif'); subprocess.run(['/home/claude/tools/setpart', str(path), str(t), str(part)], check=True, capture_output=True); t.replace(path); subprocess.run(['/home/claude/tools/zerobounds', str(path)], check=True, capture_output=True)
def capeshapes(rig, geo, L_):
    """the cuirass's shapes again, the cloak's hanging part on the cloth's bones, and the hidden shapes that keep it off the body"""
    K = CLOTH; o = []; n = len(rig.names)
    for s in L_:
        if s['name'] in K.GROUPS:
            h, gi, gw = K.cloth(s['name'], s['V']); h = h[:, None]; bi, bw = np.hstack([s['bi'], gi + n]), np.hstack([s['bw'] * (1 - h), gw * h]); k = np.argsort(-bw, 1)[:, :4]; bi, bw = np.take_along_axis(bi, k, 1), np.take_along_axis(bw, k, 1); bw = np.where(bw < .004, 0, bw); s = dict(s, bi=bi, bw=bw / bw.sum(1, keepdims=True))
        o.append(s)
    hid = lambda nm, V, F, bi, bw: dict(name=nm, sheet='cuirass', cut=False, V=np.asarray(V, float), UV=np.zeros((len(V), 2)), N=np.tile([0, -1., 0], (len(V), 1)), F=np.asarray(F), bi=np.asarray(bi), bw=np.asarray(bw, float))
    for nm, _, V, F in K.hidden_shapes(): gi, gw = K.hidden_weights(nm, V); o.append(hid(nm, V, F, gi + n, gw))
    for nm, (V, F, B, *_) in K.hidden_body().items(): o.append(hid(nm, V, F, [[rig.ix[b]] for b in B], [[1.]] * len(B)))
    return o
MAXB = 76
def split(s):
    """(Dec 22, 20:45: his game crashed drawing the Battle-mage's robe - 84 bones on one shape; Skyrim's buffer holds 80) a shape on too many bones cut in two, front and back or side from side,
    its vertices along the cut in both with the same normals and weights, so nothing shows"""
    if len(np.unique(s['bi'][s['bw'] > 0])) <= MAXB: return [s]
    best = None; c = s['V'][s['F']].mean(1)
    for ax in (0, 1):
        for q in (.35, .4, .45, .5, .55, .6, .65):
            m = c[:, ax] > np.quantile(c[:, ax], q); k = [len(np.unique(s['bi'][u][s['bw'][u] > 0])) for u in (np.unique(s['F'][m]), np.unique(s['F'][~m]))]
            if best is None or max(k) < best[0]: best = (max(k), m, k)
    o = []
    for i, m in enumerate((best[1], ~best[1])): f = s['F'][m]; u = np.unique(f); r = np.zeros(len(s['V']), int); r[u] = np.arange(len(u)); o += split(dict(s, name=s['name'] + ('' if i == 0 else 'B'), F=r[f], **{k: s[k][u] for k in ('V', 'UV', 'N', 'bi', 'bw')}))
    return o
GROUP = dict(cloak='Cloak', skirt='Cloth', skirt_under='Cloth', mantle='Cloth', hood='Hood')
def nifs():
    OUT = ROOT / 'assets/fx/Meshes/CurseOfAlduin/armour' / SETNAME; PART = dict(cuirass=32, gauntlets=33, boots=37)
    for sex in 'mf':
        rig = Rig(sex)
        for wt in (1, 0):
            geo = geometry(sex, wt); ref = geometry(sex, 1) if not wt else geo; grp = {}
            for g, g1 in zip(geo, ref):
                q = rig.weigh(g1, g1['V']); bi = np.argsort(-q, 1)[:, :4]; bw = np.take_along_axis(q, bi, 1); bw[bw < .012] = 0; bw /= bw.sum(1, keepdims=True); pc = g.get('nif') or ('cuirass' if g['piece'] in ('hood', 'bone') else g['piece']); key = (pc, GROUP.get(g['name'], 'Bone' if g['piece'] == 'bone' else 'Armour'), g['piece']); grp.setdefault(key, []).append((g, bi, bw))
                if g['name'] in ('sleeve', 'sleeve_r'): k = g['V'][:, 2] < 101; keep = k[g['F']].all(1); f = g['F'][keep]; u = np.unique(f); r = np.zeros(len(k), int); r[u] = np.arange(len(u)); grp.setdefault(('1p', 'Armour', 'cuirass'), []).append((dict(g, V=g['V'][u], UV=g['UV'][u], N=g['N'][u], F=r[f]), bi[u], bw[u]))
            for fp in (0, 1):
                hv, hf, hu, hn, hi = hands(sex, wt, bool(fp)); Wt, nm = hand_weights(sex, wt, bool(fp)); q = np.zeros((len(hv), len(rig.names)));
                for k, n in enumerate(nm): q[:, rig.ix[n]] += Wt[hi, k]
                bi = np.argsort(-q, 1)[:, :4]; bw = np.take_along_axis(q, bi, 1); bw /= np.maximum(bw.sum(1, keepdims=True), 1e-6); u = np.unique(hf); r = np.zeros(len(hv), int); r[u] = np.arange(len(u)); H = (dict(V=hv[u], F=r[hf], UV=hu[u], N=hn[u]), bi[u], bw[u])
                if fp: grp[('g1p', 'Armour', 'gauntlets')] = [x for x in grp[('gauntlets', 'Armour', 'gauntlets')][:-1]] + [H]; grp.update({('g1p', *k[1:]): L for k, L in list(grp.items()) if k[0] == 'gauntlets' and k[2] != 'gauntlets'})
                else: grp[('gauntlets', 'Armour', 'gauntlets')].append(H)
            for pc in ('cuirass', 'gauntlets', 'boots', '1p', 'g1p'):
                shapes = []
                for (p, name, sheet), L in grp.items():
                    if p != pc: continue
                    b = np.cumsum([0] + [len(x[0]['V']) for x in L]); shapes.append(dict(name=name, sheet=sheet, cut=name != 'Armour', V=np.vstack([x[0]['V'] for x in L]), UV=np.vstack([x[0]['UV'] for x in L]), N=np.vstack([x[0]['N'] for x in L]), F=np.vstack([x[0]['F'] + o for x, o in zip(L, b)]), bi=np.vstack([x[1] for x in L]), bw=np.vstack([x[2] for x in L])))
                    assert b[-1] < 65000, (pc, name, b[-1])
                nm_ = {'1p': f'cuirass_{sex}_1p', 'g1p': f'gauntlets_{sex}_1p'}.get(pc, f'{pc}_{sex}')
                if 'cloth' not in sys.argv:
                    for t in range(4): write(OUT / f'{nm_}_t{t}_{wt}.nif', rig, shapes, t, PART.get(pc, 32 if pc == '1p' else 33))
                if pc == 'cuirass':
                    K = CLOTH; X = capeshapes(rig, geo, shapes); ex = sorted({rig.names[b] for s in X if s['name'] in K.GROUPS for b in np.unique(s['bi'][s['bw'] > 0]) if b < len(rig.names)}); D = ROOT / 'assets/fx/SKSE/Plugins/hdtSkinnedMeshConfigs/CurseOfAlduin'; D.mkdir(parents=True, exist_ok=True); (D / CLOTHXML).write_bytes(K.xml(ex).encode()); print('cloak bones', ex)
                    for t in range(4): write(OUT / 'cloth' / f'{nm_}_t{t}_{wt}.nif', rig, X, t, 32, cape=True)
                print(nm_, wt, [(s['name'], len(s['V']), len(s['F']), len(np.unique(s['bi']))) for s in shapes], flush=True)
def gnd(set_='doomcaller'):
    """(Noah, Dec 22, 19:23: "their own unique 3D model to preview in the Skyrim inventory") the pieces as the inventory and the ground show them: the set's own armour standing on its own,
    unskinned, turned to face you, its middle at the origin (before: Skyrim's Nightingale pieces)"""
    import subprocess; OUT = ROOT / f'assets/fx/Meshes/CurseOfAlduin/armour/{set_}'; OUT.mkdir(parents=True, exist_ok=True); geo = geometry('m', 1); hv, hf, hu, hn, _ = hands(); geo.append(dict(name='hands', piece='gauntlets', V=hv, F=hf, UV=hu, N=hn))
    for pc in ('cuirass', 'gauntlets', 'boots'):
        G = [g for g in geo if (g.get('nif') or ('cuirass' if g['piece'] in ('hood', 'bone') else g['piece'])) == pc]; used = np.vstack([g['V'][np.unique(g['F'])] for g in G]); mid = (used.min(0) + used.max(0)) / 2; L = [f"out {OUT / f'{pc}_gnd.nif'}"]; grp = {}
        for g in G: grp.setdefault((GROUP.get(g['name'], 'Bone' if g['piece'] == 'bone' else 'Armour'), g['piece']), []).append(g)
        for (nm, sheet), gs in grp.items():
            L.append(f'shape {nm} tex={TXD}{sheet}_d.dds ntex={TXD}{sheet}_n.dds blend=lit spec=.5 gloss=42' + (' cut=1' if nm != 'Armour' else '')); b = 0
            for g in gs:
                u = np.unique(g['F']); r = np.zeros(len(g['V']), int); r[u] = np.arange(len(u)) + b; V = (g['V'][u] - mid) * [-1, -1, 1]; N = g['N'][u] * [-1, -1, 1]; b += len(u)
                for v, n, t in zip(V, N, g['UV'][u]): L.append('v %.4f %.4f %.4f %.6f %.6f 1 1 1 1' % (*v, *t)); L.append('n %.4f %.4f %.4f' % tuple(n))
                L += ['t %d %d %d' % tuple(x) for x in r[g['F']]]
            assert b < 65000, (pc, nm, b)
        j = W / 'gnd.job'; j.write_text('\n'.join(L) + '\n'); print(subprocess.run(['/home/claude/tools/fxwrite', str(j)], capture_output=True, text=True, check=True).stdout.strip())
def cape():
    # (Dec 22: the cloak's physics, seen on the suit before it goes in the game - tools/doomcape.py)
    import armview as A, subprocess, os; from PIL import Image; K = CLOTH; OUTN = os.environ.get('CAPEOUT', 'cape')
    T = {pc: (cv2.cvtColor(cv2.imread(str(W / f'{pc}_d.png'), -1), cv2.COLOR_BGRA2RGBA), cv2.imread(str(W / f'{pc}_n.png'))[..., ::-1].copy()) for pc in SHEETS}
    rig = Rig('m'); geo = geometry('m', 1); Q = K.simulate(rig.nodes); ix = {n: i for i, n in enumerate(Q['names'])}; col = np.array([ix[n] for n in rig.names]); O = []
    def put(V, F, UV, N, tex, nrm, q, grid=None, **k): s = A.Shape(V, F, UV, tex, nrm, N=N, **k); b = np.argsort(-q, 1)[:, :4]; w = np.take_along_axis(q, b, 1); O.append((s, np.c_[V, np.ones(len(V))], N, UV, b, w / w.sum(1, keepdims=True), grid))
    for g in geo:
        q = rig.weigh(g, g['V']); gr = None
        cw = K.cloth(g['name'], g['V'])
        if cw: gr = (cw[1], cw[2], cw[0])
        put(g['V'], g['F'], g['UV'], g['N'], *T[g['piece']], q, gr)
    hv, hf, hu, hn, hi = hands('m'); Wt, nm = hand_weights('m', 1); q = np.zeros((len(hv), len(rig.names))); [q.__setitem__((slice(None), rig.ix[n]), q[:, rig.ix[n]] + Wt[hi, k]) for k, n in enumerate(nm)]; put(hv, hf, hu, hn, *T['gauntlets'], q)
    for V, F, UV in skin_shapes(ROOT / 'build/vanilla/meshes/actors/character/character assets/malehead.nif').values(): q = np.zeros((len(V), len(rig.names))); q[:, rig.ix['NPC Head [Head]']] = 1; put(V, F, UV, A.normals(V, F), np.asarray(Image.open(ROOT / 'build/ngt/g/MaleHead.dds').convert('RGB')), None, q, rough=.15)
    n_ = 64; gx = np.linspace(-1500, 1500, n_ + 1); gv = np.array([(x, y, 0) for y in gx for x in gx], float); a = np.arange((n_ + 1) ** 2).reshape(n_ + 1, -1); f_ = np.stack([a[:-1, :-1], a[:-1, 1:], a[1:, 1:], a[1:, :-1]], -1).reshape(-1, 4); f_ = np.vstack([f_[:, [0, 1, 2]], f_[:, [0, 2, 3]]])
    c_ = cv2.GaussianBlur(np.random.default_rng(2).normal(0, 1, (512, 512)).astype(np.float32), (0, 0), 3); t_ = np.clip(92 + 60 * c_ / c_.std() * .22, 0, 255); t_[:3] = t_[:, :3] = 62; gt = np.repeat(t_[..., None], 3, 2).astype(np.uint8); floor = A.Shape(gv, f_, gv[:, :2] / 100, gt, rough=.05, N=np.tile([0, 0, 1.], (len(gv), 1)))
    floor.t.repeat_x = floor.t.repeat_y = True
    def frame(f, yaw=None, res=(1920, 1080)):
        M = Q['M'][f].copy(); G = Q['G'][f].copy(); o = np.array([*Q['p'][f], 0]); M[:, :3, 3] -= o; G[:, :3, 3] -= o
        for s, V, N, UV, b, w, gr in O:
            m = M[col[b]]; X = np.einsum('ni,nijk,nk->nj', w, m[..., :3, :], V); Y = np.einsum('ni,nijk,nk->nj', w, m[..., :3, :3], N)
            if gr: gi, gw, h = gr; mg = G[gi]; X = X * (1 - h[:, None]) + np.einsum('ni,nijk,nk->nj', gw, mg[..., :3, :], V) * h[:, None]; Y = Y * (1 - h[:, None]) + np.einsum('ni,nijk,nk->nj', gw, mg[..., :3, :3], N) * h[:, None]
            s.b.write(np.hstack([X, Y / (np.linalg.norm(Y, axis=1, keepdims=True) + 1e-9), UV]).astype('f4').tobytes())
        q = o[:2] % 100; v = gv - [*q, 0]; floor.b.write(np.hstack([v, np.tile([0, 0, 1.], (len(v), 1)), gv[:, :2] / 100]).astype('f4').tobytes()); t = Q['t'][f]
        y = 180 - (28 + 30 * np.sin(t * .42)) if yaw is None else yaw; h = np.degrees(CAMH[f]); im = A.view([x[0] for x in O] + [floor], y - h, res, at=(0, 0, 66 + Q['up'][f] * .5), dist=400., fov=30., pitch=7., bg=(112, 117, 124), expo=1.75)
        im = im.copy(); k = next((n for a, b, n in K.MOVES if a <= t < b), ''); cv2.putText(im, k, (54, 84), cv2.FONT_HERSHEY_TRIPLEX, 1.4, (240, 242, 244), 2, cv2.LINE_AA); return im
    CAMH = cv2.GaussianBlur(Q['hd'].astype(np.float64)[:, None], (1, 181), 0, sigmaY=34, borderType=cv2.BORDER_REPLICATE)[:, 0]
    if 'front' in sys.argv: cv2.imwrite(str(W / (OUTN + '_front.png')), np.vstack([np.hstack([frame(int(x * 60), yaw=y_, res=(640, 720)) for x in (1.9, 2.05, 6.2, 6.35)]) for y_ in (25, 80)]))
    elif 'shots' in sys.argv: cv2.imwrite(str(W / (OUTN + '.png')), np.vstack([np.hstack([frame(int(x * 60), res=(640, 720)) for x in r_]) for r_ in ((1., 1.9, 2.6), (3.6, 6.2, 8.6), (10., 12., 14.1))]))
    else:
        pr = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '1920x1080', '-r', '60', '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(W / (OUTN + '.t.mp4'))], stdin=subprocess.PIPE)
        for f in range(len(Q['t'])): pr.stdin.write(frame(f).tobytes())
        pr.stdin.close(); pr.wait(); os.replace(W / (OUTN + '.t.mp4'), W / (OUTN + '.mp4'))
if __name__ == '__main__':
    if 'gnd' in sys.argv: gnd()
    if 'textures' in sys.argv: textures()
    if 'nif' in sys.argv: nifs()
    if 'bake' in sys.argv: bake()
    if 'look' in sys.argv:
        import armview as A
        T = {pc: (cv2.cvtColor(cv2.imread(str(W / f'{pc}_d.png'), -1), cv2.COLOR_BGRA2RGBA), cv2.imread(str(W / f'{pc}_n.png'))[..., ::-1]) for pc in SHEETS}; G = geometry(); print({g['name']: len(g['F']) for g in G}, sum(len(g['F']) for g in G))
        S = [A.Shape(g['V'], g['F'], g['UV'], T[g['piece']][0], T[g['piece']][1], N=g['N']) for g in G]
        from PIL import Image
        head = skin_shapes(ROOT / 'build/vanilla/meshes/actors/character/character assets/malehead.nif'); tx = np.asarray(Image.open(ROOT / 'build/ngt/g/MaleHead.dds').convert('RGB')) if (ROOT / 'build/ngt/g/MaleHead.dds').exists() else np.full((8, 8, 3), 120, np.uint8)
        for k, (V, F, UV) in head.items(): print('head', k, V.min(0).round(1), V.max(0).round(1)); S.append(A.Shape(V, F, UV, tx, rough=.2))
        hv, hf, hu, hn, _ = hands(); S.append(A.Shape(hv, hf, hu, *T['gauntlets'], N=hn))
        for k, (V, F, UV) in skin_shapes(ROOT / 'build/vanilla/meshes/actors/character/character assets/eyesmale.nif').items(): S.append(A.Shape(V + [0, -1.5, 120.3], F, UV, np.asarray(Image.open(ROOT / 'build/vanilla/textures/actors/character/eyes/eyegrey.dds').convert('RGB')), rough=.8))
        cv2.imwrite(str(W / 'look.png'), np.hstack([A.view(S, y, (760, 1400)) for y in (0, 45, -90, 180)]))
    if 'reel' in sys.argv or 'still' in sys.argv:
        import armview as A, subprocess, os; from PIL import Image
        T = {pc: (cv2.cvtColor(cv2.imread(str(W / f'{pc}_d.png'), -1), cv2.COLOR_BGRA2RGBA), cv2.imread(str(W / f'{pc}_n.png'))[..., ::-1].copy()) for pc in SHEETS}; three = lambda q: np.repeat(q[..., None], 3, 2)
        Gr = {pc: three(cv2.imread(str(W / f'{pc}_rune.png'), 0)) for pc in SHEETS}; Ge = {pc: three(cv2.imread(str(W / f'{pc}_edge.png'), 0)) for pc in SHEETS}; sheet = np.asarray(Image.open(ROOT / 'build/doomsword/smoke_sheet.png').convert('RGBA')); who = {}
        for sx in 'mf':
            geo = geometry(sx); S, E = [], []
            for g in geo: a = A.Shape(g['V'], g['F'], g['UV'], *T[g['piece']], N=g['N'], glow=Gr[g['piece']]); S.append(a); e = A.Shape(g['V'], g['F'], g['UV'], *T[g['piece']], N=g['N'], glow=Ge[g['piece']]); E.append(e)
            hv, hf, hu, hn, _ = hands(sx); S.append(A.Shape(hv, hf, hu, *T['gauntlets'], N=hn)); fe = '' if sx == 'm' else 'fe'
            for f, t, o in ((f'{fe}malehead', 'build/ngt/g/' + ('MaleHead.dds' if sx == 'm' else 'femalehead.dds'), 0), (f'eyes{fe}male', 'build/vanilla/textures/actors/character/eyes/eyegrey.dds', 1)):
                for V, F, UV in skin_shapes(ROOT / f'build/vanilla/meshes/actors/character/character assets/{f}.nif').values(): S.append(A.Shape(V + np.array([0, -1.5, 120.3]) * o, F, [1, 0] * UV + [0, 1] - [0, 1] * UV if FLIP else UV, np.asarray(Image.open(ROOT / t).convert('RGB')), rough=.15))
            c = next(g for g in geo if g['name'] == 'cloak'); q = c['V']; low = q[(q[:, 2] < 62)]; m = next(g for g in geo if g['name'] == 'mantle')['V']; m = m[(m[:, 2] < 112) & (m[:, 1] < 2)]; who[sx] = (S, E, low, m)
        R_ = (960, 1080); y, x = np.mgrid[0:R_[1], 0:R_[0]].astype(np.float32); SEC = 6; FPS = 60; names = ('BASE', 'TIER I', 'TIER II', 'LEGENDARY'); subs = ('Plain black leather and dark iron', 'The runes glow cold white', 'Black smoke rolls off the cloak', 'The torn edges and metal rims light up too')
        r = np.random.default_rng(5); parts = {sx: [] for sx in 'mf'}
        def step(sx, tier, dt):
            L, M = who[sx][2:]
            if tier >= 2:
                for src, rate in ((L, 64), (M, 16)):
                    for _ in range(r.poisson(rate * dt)): parts[sx].append([src[r.integers(len(src))] + r.normal(0, .6, 3), np.array([r.normal(0, 2), -r.uniform(1, 5), r.uniform(3, 9)]), 0., r.uniform(1.8, 3.4), r.uniform(2.8, 6.2), r.uniform(0, 16), r.uniform(0, 6.3)])
            for q in parts[sx]: q[2] += dt; q[0] = q[0] + q[1] * dt; q[1] = q[1] * (1 - .35 * dt)
            parts[sx] = [q for q in parts[sx] if q[2] < q[3]] if tier >= 2 else []
        def frame(t):
            tier = min(3, int(t / SEC)); u = t - tier * SEC; ims = []; yaw = 30 - 360 * u / SEC
            for sx in 'mf':
                step(sx, tier, 1 / FPS); S, E, _, _ = who[sx]; kw = dict(yaw=yaw, res=R_, at=(0, -4, 67), dist=336., fov=25, pitch=4., bg=(112, 117, 124), expo=1.55); VP, e = A.view(S, cam=True, **kw)
                sm = None
                if parts[sx]: sm = np.array([[*q[0], q[4] * (.5 + 1.3 * q[2] / q[3]), .5 * min(1, q[2] / .5) * min(1, (q[3] - q[2]) / 1.2), q[5] + q[2] * 5, q[6] + q[2] * .15] for q in parts[sx]]); sm = sm[np.argsort(-np.linalg.norm(sm[:, :3] - e, axis=1))]
                pul = .72 + .28 * np.sin(t * 2.2); im, g = A.over(S, VP, e, R_, (.80 * pul, .92 * pul, 1. * pul) if tier else (0, 0, 0), sm, sheet)
                if tier == 3: g2 = A.over(E, VP, e, R_, (.62, .72, .8))[1]; g = cv2.max(g, g2)
                im = im.astype(np.float32) / 255
                if g is not None: g = g.astype(np.float32) / 255; add = g * 2.4 + cv2.GaussianBlur(g, (0, 0), 2.5) * .9 + cv2.resize(cv2.GaussianBlur(cv2.resize(g, None, fx=.25, fy=.25, interpolation=3), (0, 0), 4), R_) * .8; im = 1 - (1 - im) * np.exp(-add)
                ims.append(im)
            im = (np.clip(np.hstack(ims), 0, 1) * 255).astype(np.uint8).copy(); cv2.putText(im, names[tier], (44, 76), cv2.FONT_HERSHEY_TRIPLEX, 1.5, (235, 238, 240), 2, cv2.LINE_AA); cv2.putText(im, subs[tier], (46, 116), cv2.FONT_HERSHEY_DUPLEX, .8, (205, 208, 212), 1, cv2.LINE_AA); return im
        if 'still' in sys.argv:
            o = []
            for k in range(4):
                for sx in 'mf': [step(sx, k, 1 / 30) for _ in range(90)]
                o.append(frame(k * SEC + (.5, .5, 3.3, 5.6)[k]))
            cv2.imwrite(str(W / 'still.png'), np.vstack([np.hstack(o[:2]), np.hstack(o[2:])]))
        else:
            out = W / 'reel.mp4'; pr = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '1920x1080', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(W / 'reel.t.mp4')], stdin=subprocess.PIPE)
            for i in range(4 * SEC * FPS): pr.stdin.write(frame(i / FPS).tobytes())
            pr.stdin.close(); pr.wait(); os.replace(W / 'reel.t.mp4', out)
    if 'cape' in sys.argv: cape()
