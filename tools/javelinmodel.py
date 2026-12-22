"""(Noah, Dec 21, 20:52, the Spectral Javelin: "come up with something that you think makes the most sense and looks the best") the javelin's
paint made clean first, so its engravings can glow: his picture had its light, its streaks and its blurred, half-mirrored runes painted
into the metal. The approved shape stays (the head and butt are the same meshes); every rune is cut again from clean strokes, the enamel
down the blade is a dark window of night sky (his picture's own stars), the blade's edge ground gold, the shaft weathered wood between the
picture's two wraps.

    python3 tools/javelinmodel.py      -> build/magelook/jav_new.nif, jav_{d,n}.png (head, butt), jav_grip_{d,n}.png, jav_*glow/sky masks
"""
import pathlib, subprocess
import numpy as np, cv2
from PIL import Image
from scipy.ndimage import gaussian_filter1d, distance_transform_edt
import wandmodel as W
from wandmodel import ROOT, T, WORK, sm, out, nmap
K = 43.85                                              # the picture's pixels a unit; its head crop (c1) and butt crop (c2) as read
rng = np.random.default_rng(77)
A = lambda *p: np.array(p, np.float32)
RUNES = dict(fehu=[[(-.35, -1), (-.35, 1)], [(-.35, .15), (.45, .62)], [(-.35, .55), (.45, 1.0)]], ansuz=[[(-.35, -1), (-.35, 1)], [(-.35, 1), (.42, .55)], [(-.35, .45), (.42, 0)]], tiwaz=[[(0, -1), (0, 1)], [(-.5, .45), (0, 1), (.5, .45)]],
    dagaz=[[(-.5, -1), (-.5, 1), (.5, -1), (.5, 1), (-.5, -1)]], algiz=[[(0, -1), (0, 1)], [(-.52, .95), (0, .15), (.52, .95)]], sowilo=[[(.35, 1), (-.32, .38), (.32, -.22), (-.35, -1)]], raido=[[(-.35, -1), (-.35, 1), (.38, .55), (-.35, .08), (.45, -1)]],
    wunjo=[[(-.3, -1), (-.3, 1), (.42, .55), (-.3, .1)]], othala=[[(-.5, -1), (.4, .35), (0, 1), (-.4, .35), (.5, -1)]], mannaz=[[(-.45, -1), (-.45, 1), (.45, .2)], [(.45, -1), (.45, 1), (-.45, .2)]], gebo=[[(-.48, -.9), (.48, .9)], [(-.48, .9), (.48, -.9)]],
    eihwaz=[[(.45, .62), (0, 1), (0, -1), (-.45, -.62)]], jera=[[(.05, 1), (-.45, .4), (.05, -.15)], [(-.05, .15), (.45, -.4), (-.05, -1)]], kenaz=[[(.38, .9), (-.35, 0), (.38, -.9)]], hagalaz=[[(-.4, -1), (-.4, 1)], [(.4, -1), (.4, 1)], [(-.4, .3), (.4, -.3)]])


def rune(img, name, c, h, w, wd, up=(1, 0), v=1.0):
    """one rune's strokes, its middle at c, half height h along `up` (sheet x, y), half width w"""
    up = A(*up); rt = A(-up[1], up[0])
    for st in RUNES[name]:
        p = np.array([c + rt * x * w + up * y * h for x, y in st]); cv2.polylines(img, [np.round(p * 16).astype(np.int32)], False, v, wd, cv2.LINE_AA, 4)


def noise(h, w, sx, sy, seed=0):
    r = np.random.default_rng(seed).random((h, w)).astype(np.float32); n = cv2.GaussianBlur(r, (0, 0), sigmaX=sx, sigmaY=sy); return (n - n.mean()) / (n.std() + 1e-9)


def sky(h, w, seed):
    """the window of night: near-black teal, faint folds of nebula, pin-sharp stars"""
    n = sum(noise(h, w, s, s, seed + i) * a for i, (s, a) in enumerate(((60, 1.0), (25, .6), (9, .3)))); k = np.clip(.5 + .28 * n, 0, 1)[..., None]
    I = A(.010, .045, .075) + (A(.03, .17, .22) - A(.010, .045, .075)) * k ** 1.7; r = np.random.default_rng(seed + 9)
    for _ in range(h * w // 2600): cv2.circle(I, (int(r.integers(w)), int(r.integers(h))), int(r.random() < .12), tuple(float(q) for q in A(.32, .62, .70) * r.uniform(.35, 1)), -1, cv2.LINE_AA)
    return I


def poly(sh, pts, soft=1.2, up=4):
    m = np.zeros((sh[0], sh[1]), np.float32); p = np.round(np.array(pts, np.float32) * 16).astype(np.int32); cv2.fillPoly(m, [p], 1.0, cv2.LINE_AA, 4); return cv2.GaussianBlur(m, (0, 0), soft)


def ungild(I, keep):
    """light spilled on the gold taken back: the flat blown patches given metal again, the cyan spill turned to gold"""
    hsv = cv2.cvtColor((I * 255).astype(np.uint8), cv2.COLOR_RGB2HSV); L = I @ A(.3, .59, .11); h, w = L.shape
    cy = cv2.GaussianBlur((((hsv[..., 0] > 60) & (hsv[..., 0] < 125) & (hsv[..., 1] > 40)) * 1.0).astype(np.float32), (0, 0), 3); cy = np.clip(cy * 1.8, 0, 1)[..., None] * (1 - keep[..., None])
    gold = np.clip(L[..., None] * A(.95, .72, .38) * 1.0, 0, 1); I = I * (1 - cy) + gold * cy
    flat = (np.abs(I - A(.97, .75, .42)).max(2) < .085).astype(np.float32); flat = np.clip(cv2.GaussianBlur(flat, (0, 0), 4) * 1.4, 0, 1)[..., None]
    br = np.clip(.56 + .055 * noise(h, w, 22, 1.0, 3) + .07 * noise(h, w, 30, 9, 4), .25, .9)[..., None]; I = I * (1 - flat) + br * A(1.0, .77, .42) * flat
    # the rest a shade deeper, so lit gold has room to shine
    return np.clip(I, 0, 1) ** 1.18


def head():
    U = cv2.rotate(cv2.imread(str(ROOT / 'build/javelin/up_sym.png')), 0)[:, :, ::-1]; I = U[1232:1923, 3345:5038].astype(np.float32) / 255; h, w = I.shape[:2]; cy = 345.0; glow = np.zeros((h, w), np.float32); win = glow.copy(); rel = glow.copy()
    mir = lambda p: list(p) + [(x, 2 * cy - y) for x, y in reversed(p)]
    chan = poly((h, w), mir([(652, cy), (700, 318), (742, 296), (800, 300), (1195, 300), (1262, 322), (1300, cy)]), 1.0)
    dia = poly((h, w), mir([(168, cy), (250, 296), (345, 326), (425, 326), (515, 296), (606, cy)]), 1.0); keep = np.maximum(chan, dia); I = ungild(I, np.zeros((h, w), np.float32))
    # the frame's gold point laid over the window's foot again, clean
    S_ = sky(h, w, 31); win = keep
    I = I * (1 - keep[..., None]) + S_ * keep[..., None]
    rim = np.clip(cv2.GaussianBlur(keep, (0, 0), 5) * 2, 0, 1) * (1 - keep); I = I * (1 - .55 * rim[..., None])               # (sunk into the gold)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); ay = np.abs(yy - cy)
    # the ground edge: from the bevel's line to the keen rim, brushed along the blade
    ln = lambda P: np.interp(xx, *np.array(P, float).T); inner = ln([(700, 185), (724, 172), (800, 145), (900, 120), (1100, 104), (1250, 80), (1400, 45), (1530, 12), (1560, 3)]); outer = ln([(700, 240), (712, 227), (740, 200), (800, 184), (1000, 158), (1200, 150), (1300, 145), (1400, 120), (1500, 84), (1600, 36), (1662, 0)])
    t = np.clip((ay - inner) / np.maximum(outer - inner, 6), 0, 1.3); m = poly((h, w), [(712, 118), (724, 173), (800, 200), (900, 225), (1100, 241), (1250, 265), (1400, 300), (1530, 333), (1560, 342), (1692, 345), (1692, 100), (712, 60)], 1.4); m = np.maximum(m, m[::-1])
    br = .43 + .28 * t ** 1.4 + .036 * noise(h, w, 26, .8, 11) + .045 * noise(h, w, 60, 5, 12) + .22 * sm(.86, 1.0, t) - .16 * np.exp(-(t / .06) ** 2); br = (br + br[::-1]) / 2
    ed = np.clip(br, 0, 1)[..., None] * (A(1.0, .80, .47) * (1 - .35 * sm(.8, 1, t))[..., None] + A(1, .95, .84) * (.35 * sm(.8, 1, t))[..., None]); I = I * (1 - m[..., None]) + ed * m[..., None]
    # the rune band either side: dark bronze between its rims, small runes cut down it
    q = [(664, 232), (716, 180), (800, 207), (900, 232), (1100, 247), (1250, 271), (1400, 306), (1512, 334), (1400, 322), (1240, 300), (1180, 277), (880, 268), (770, 266), (722, 250)]; b = poly((h, w), q, 1.2); b = np.maximum(b, b[::-1])
    bz = (np.clip(.17 + .035 * noise(h, w, 2.2, 2.2, 21) + .03 * noise(h, w, 14, 5, 22), .05, .4))[..., None] * A(1.0, .72, .42); I = I * (1 - b[..., None]) + bz * b[..., None]
    names = list(RUNES); band = np.array([(742, 226, 15), (790, 234, 15), (838, 242, 14.5), (886, 247, 14), (934, 250, 13.5), (980, 253, 13), (1025, 256, 13), (1070, 259, 12.5), (1114, 262, 12.5), (1157, 266, 12), (1199, 273, 12), (1240, 281, 11.5), (1280, 289, 11), (1318, 297, 10), (1354, 305, 9)])
    for i, (x, y, s) in enumerate(band):
        for yy_ in (y, 2 * cy - y): rune(rel, names[(i * 4 + 2) % len(names)], A(x, yy_), s * .95, s * 1.15, 3)
    big = np.zeros_like(rel)
    for i, n in enumerate(('gebo', 'raido', 'algiz', 'othala', 'tiwaz')): rune(big, n, A(842 + i * 86, cy), 26, 33, 6)
    for x, n in ((262, 'dagaz'), (508, 'ansuz')): rune(big, n, A(x, cy), 19, 22, 5)
    glow = np.maximum(rel * .85, big); cut = np.clip(cv2.GaussianBlur(np.maximum(rel, big), (0, 0), .8), 0, 1); I = I * (1 - .72 * (cut * np.maximum(b, 0))[..., None]); I = I + (A(.16, .36, .40) - I) * (cut * keep)[..., None]
    hgt = -np.maximum(rel, big)
    return np.clip(I, 0, 1), glow, win, hgt


def butt():
    U = cv2.rotate(cv2.imread(str(ROOT / 'build/javelin/up_sym.png')), 0)[:, :, ::-1]; I = U[1435:1720, 67:767].astype(np.float32) / 255; h, w = I.shape[:2]; cy = 143.0
    mir = lambda p: list(p) + [(x, 2 * cy - y) for x, y in reversed(p)]
    g = poly((h, w), mir([(196, cy), (264, 98), (326, cy)]), 1.0); I = ungild(I, np.zeros((h, w), np.float32))
    # the light streak that crossed it taken out: nothing brighter than worn gold, its lost detail beaten back in
    L = I @ A(.3, .59, .11); lim = .44; k = np.clip(lim / np.maximum(L, 1e-3), 0, 1) ** .8; xx = np.arange(w)[None]; z = sm(330, 380, xx); I = I * (1 - z[..., None] + z[..., None] * k[..., None]); I = I * (1 + .10 * noise(h, w, 2.4, 2.4, 41) * z)[..., None]
    I = I * (1 - g[..., None]) + sky(h, w, 35) * g[..., None]; rim = np.clip(cv2.GaussianBlur(g, (0, 0), 4) * 2, 0, 1) * (1 - g); I = I * (1 - .5 * rim[..., None])
    r = np.zeros((h, w), np.float32); rune(r, 'algiz', A(262, cy), 20, 21, 5); I = I + (A(.16, .36, .40) - I) * r[..., None]; return np.clip(I, 0, 1), r, g, -r


HS = (2048, 1024)      # the head and butt's sheet: the head's crop across its upper 836 rows, the butt's and the side walls' gold below
def metal(nif, V, Tc, N, G):
    """the approved head, blade and butt, laid flat on the new sheet; their side walls on a strip of plain worn gold"""
    k = 2048 / 1693
    # the blade itself lofted new: its old outline had been traced in steps, its rim folded over them. Its carved faces kept (their heights
    # read off the old ones), its outline one clean line to the point, both faces ground down to meet in one keen edge
    from scipy.ndimage import gaussian_filter1d as gf, gaussian_filter
    from scipy.interpolate import LinearNDInterpolator, NearestNDInterpolator
    Fb = G[next(q for q in G if q.startswith('M3'))].reshape(-1, 3); vb = np.unique(Fb[:, 0]); B = V[vb]; ye = np.r_[np.linspace(39.55, 58.5, 90), np.linspace(58.7, 60.68, 16)]
    outer = lambda y: np.interp(2.709 * (35 + (y + 51.3) / 112.0 * 1813) - 3345, [700, 712, 740, 800, 1000, 1200, 1300, 1400, 1500, 1600, 1662], [240, 227, 200, 184, 158, 150, 145, 120, 84, 36, 0]) / K
    old = np.array([np.abs(B[np.abs(B[:, 1] - q) < .5, 0]).max() for q in ye]); xs = gf(old, 7, mode='nearest'); xs = np.where(ye > 56, np.minimum(xs, np.interp(ye, [56, 60.68], [np.interp(56, ye, xs), .0])), xs); xs[-1] = .004
    f = B[B[:, 2] > .02]; Zi, Zn = LinearNDInterpolator(f[:, :2], f[:, 2]), NearestNDInterpolator(f[:, :2], f[:, 2]); u = np.sin(np.linspace(-1, 1, 61) * np.pi / 2) * .35 + np.linspace(-1, 1, 61) * .65
    X = xs[:, None] * u[None]; Y = np.repeat(ye[:, None], 61, 1); Z = Zi(X * .985, Y); Z = np.where(np.isnan(Z), Zn(X * .985, Y), Z); d = xs[:, None] - np.abs(X); Z = gaussian_filter((Z + Z[:, ::-1]) / 2, (1.2, .5)); sl = .60 + 2.6 * (1 - sm(39.9, 42.6, Y)); Z = np.minimum(Z, .012 + d * sl + .5 * (1 - sm(39.75, 40.6, Y)))          # (at its foot as thick as the shoulders it grows from)
    vs, ns, uv, fs = [], [], [], []; k = 2048 / 1693
    for sz in (1, -1):
        P = np.stack([X, Y, sz * Z], -1); m = np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)); m *= np.sign(m[..., 2:] * sz + 1e-12); m /= np.linalg.norm(m, axis=2, keepdims=True) + 1e-9; b = len(vs)
        vs += list(P.reshape(-1, 3)); ns += list(m.reshape(-1, 3)); px = 2.709 * (35 + (Y + 51.3) / 112.0 * 1813); lim = np.minimum(np.abs(X), outer(Y) * .995) * np.sign(X); uv += list(np.stack([(px - 3345) * k / 2048, (345 + sz * lim * K) * k / 1024], -1).reshape(-1, 2))
        for i in range(len(ye) - 1):
            for j in range(60): c = b + i * 61 + j; q = [(c, c + 61, c + 1), (c + 1, c + 61, c + 62)]; fs += [t[::-1] for t in q] if sz > 0 else q
    out('JM_blade', vs, ns, uv, fs, 'M3:1', nif, nif); np.save(WORK / 'jav_edge.npy', np.c_[ye, xs])
    for g in ('M0:0',):
        F = G[next(q for q in G if q.startswith(g[:2]))]; p = V[F[:, :, 0]]; fn = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); fn /= np.linalg.norm(fn, axis=1, keepdims=True) + 1e-12; side = (np.abs(fn[:, 2]) < .30) & (p[:, :, 1].mean(1) < 37.5)
        vs, ns, uv, fs, ix = [], [], [], [], {}
        for f, s_ in zip(F, side):
            t = []
            for v, _, n in f:
                key = (v, n, bool(s_))
                if key not in ix:
                    x, y, z = V[v]; ix[key] = len(vs); vs.append(V[v]); ns.append(N[n])
                    px = 2.709 * (35 + (y + 51.3) / 112.0 * 1813)     # (the picture, tip to the right)
                    if s_: uv.append(((y + 51.3) / 112.0, (975 + z * 30) / 1024))
                    elif y > 0: uv.append(((px - 3345) * k / 2048, (345 + (1 if z > 0 else -1) * x * K) * k / 1024))
                    else: uv.append(((px - 67) / 2048, (838 + 143 * .5 + (1 if z > 0 else -1) * x * K * .5) / 1024))
                t.append(ix[key])
            fs.append(t)
        if g == 'M0:0':          # (a pinhole through the lower window, left by its old outline, closed on both faces)
            for z in (.91, -.91):
                b = len(vs); c = (-.92, 28.56)
                for j in range(17):
                    x, y = (c[0] + .46 * np.cos(j * np.pi / 8) * (j < 16), c[1] + .50 * np.sin(j * np.pi / 8) * (j < 16)); px = 2.709 * (35 + (y + 51.3) / 112.0 * 1813)
                    vs.append((x, y, z)); ns.append((0, 0, np.sign(z))); uv.append(((px - 3345) * k / 2048, (345 + np.sign(z) * x * K) * k / 1024))
                fs += [(b + 16, b + j, b + (j + 1) % 16) if z > 0 else (b + 16, b + (j + 1) % 16, b + j) for j in range(16)]
        out(g[:2].replace('M', 'JM_') , vs, ns, uv, fs, g, nif, nif)
    return V, N


def shaft(nif, V, G):
    F = G[next(q for q in G if q.startswith('M4'))]; P = V[np.unique(F[:, :, 0])]; ys = np.linspace(P[:, 1].min(), P[:, 1].max(), 900); R = np.hypot(P[:, 0], P[:, 2]); b = np.clip(((P[:, 1] - ys[0]) / (ys[-1] - ys[0]) * 899).round().astype(int), 0, 899); rr = np.zeros(900); np.maximum.at(rr, b, R)
    k = rr > 0; rr = np.interp(np.arange(900), np.nonzero(k)[0], rr[k]); y0, y1 = ys[0], ys[-1]; print('shaft', y0, y1, 'r', rr[::90].round(2))
    H, Wd = 4096, 2048; y = y1 + (y0 - y1) * (np.arange(H) + .5) / H; U = cv2.rotate(cv2.imread(str(ROOT / 'build/javelin/up_sym.png')), 0)[:, :, ::-1]
    px = 2.709 * (35 + (y + 51.3) / 112.0 * 1813)
    # weathered wood all round: long grain, splits, worn paler on the high grain
    g = .33 + .045 * noise(H, Wd, 1.6, 90, 51) + .05 * noise(H, Wd, 6, 260, 52) + .025 * noise(H, Wd, 40, 300, 53); I = np.clip(g, .05, .5)[..., None] * A(1.0, .93, .86)
    cr = noise(H, Wd, 2.2, 130, 54); crk = np.clip((cr - 1.9) / .5, 0, 1); hgt = -crk; I = I * (1 - .75 * crk[..., None])
    a = (np.arange(Wd) + .5) / Wd * 4 - 1; a = np.where(a > 1, 2 - a, a); f = .42 * np.sin(a * np.pi / 2) + .58 * a; wrap = lambda s0, s1: (px >= s0) & (px <= s1); wood = np.ones(H, bool)
    for s0, s1, flip in ((865, 1511, 0), (2682, 3352, 1)):                    # (the picture's clean wrap, on both places)
        r = np.nonzero(wrap(s0, s1))[0]; wood[r] = False; q = (px[r] - s0) / (s1 - s0); q = 1 - q if flip else q; X = np.repeat((867 + q * 640)[:, None], Wd, 1); Y = np.repeat((1578 + 80 * f)[None], len(r), 0)
        c = cv2.remap(U, X.astype(np.float32), Y.astype(np.float32), cv2.INTER_CUBIC).astype(np.float32).clip(0, 255) / 255; low = cv2.GaussianBlur(c @ A(.3, .59, .11), (0, 0), 70); c = c * np.clip(low.mean() * 1.15 / np.maximum(low, .05), .8, 1.7)[..., None]; cm = gaussian_filter1d(c.mean(0), 30, axis=0, mode='wrap'); c = c * np.clip(cm[Wd // 4 - 200:Wd // 4 + 200].mean(0) / np.maximum(cm, .02), .45, 2.2)[None]; I[r] = c          # (the picture's blue backlight off its sides: the middle's own colour all round)
    # eight runes down the front, eight down the back (the picture's row), cut into the wood
    glow = np.zeros((H, Wd), np.float32); row = lambda yy_: (y1 - yy_) / (y1 - y0) * H; w0, w1 = [(p / 2.709 - 35) / 1813 * 112 - 51.3 for p in (1512, 2682)]
    for j, c in enumerate((Wd // 4, 3 * Wd // 4)):
        for i, n in enumerate(('fehu', 'ansuz', 'tiwaz', 'dagaz', 'algiz', 'sowilo', 'raido', 'wunjo')):
            yc = w1 - (i + .75) * (w1 - w0) / 8.5; t = np.zeros((560, 560), np.float32); rune(t, n, A(280, 280), 224, 128, 26, up=(0, -1))            # (drawn square, 200 to the unit, then laid on the sheet's own stretch)
            hh, ww = int(2.8 * H / (y1 - y0)), int(2.8 / (2 * np.pi * .82) * Wd); t = cv2.resize(t, (ww, hh), interpolation=cv2.INTER_AREA); y_, x_ = int(row(yc)) - hh // 2, c - ww // 2; x_ = max(x_, 0); t = t[:, :Wd - x_]
            glow[y_:y_ + hh, x_:x_ + t.shape[1]] = np.maximum(glow[y_:y_ + hh, x_:x_ + t.shape[1]], t)
    cut = cv2.GaussianBlur(glow, (0, 0), 1.5); I = I * (1 - .80 * cut[..., None]); hgt = hgt - cut * 1.4; worn = np.clip(cv2.GaussianBlur(glow, (0, 0), 9) * 1.6 - cut, 0, 1); I = I * (1 + .35 * worn[..., None])
    n_ = 48; V2, N2, UV, F2 = [], [], [], []; yy = np.linspace(y1, y0, 260); r2 = np.interp(yy, ys, gaussian_filter1d(rr, 1.5)); dr = np.gradient(r2, yy)
    for i, (h, q) in enumerate(zip(yy, r2)):
        for j in range(n_ + 1):
            t = j / n_ * 2 * np.pi - np.pi / 2; d = (np.sin(t), np.cos(t)); m = A(d[0], -dr[i], d[1]); V2.append((q * d[0], h, q * d[1])); N2.append(m / np.linalg.norm(m)); UV.append((j / n_, (y1 - h) / (y1 - y0)))
    F2 = [t for i in range(len(yy) - 1) for j in range(n_) for a_ in [i * (n_ + 1) + j] for t in ((a_, a_ + n_ + 1, a_ + 1), (a_ + 1, a_ + n_ + 1, a_ + n_ + 2))]; out('JM_shaft', V2, N2, UV, F2, 'M4:2', nif, nif)
    return I, glow, hgt, wood


def save(name, I, H_, spec, k):
    Image.fromarray((np.clip(I, 0, 1) * 255).astype(np.uint8)).save(WORK / f'{name}_d.png'); L = (I @ A(.3, .59, .11)).astype(np.float32); q = nmap(L + H_ * .5, k)
    Image.fromarray(np.dstack([(q * .5 + .5) * 255, np.clip(spec, 0, 1) * 255]).clip(0, 255).astype(np.uint8), 'RGBA').save(WORK / f'{name}_n.png')


if __name__ == '__main__':
    import necrolook as NL
    from necrolook import S
    src = WORK / 'jav_src.nif'
    if not src.exists(): subprocess.run(['cp', ROOT / 'assets/fx/Meshes/CurseOfAlduin/wyrmspine/wyrmspine.nif', src], check=True)
    nif = WORK / 'jav_new.nif'; subprocess.run(['cp', src, nif], check=True); subprocess.run([T / 'nifobj', src, WORK / 'jav_src.obj'], check=True, capture_output=True); V, Tc, N, G = S.load_obj(WORK / 'jav_src.obj')
    V, N = metal(nif, V, Tc, N, G); I, g, hg, wood = shaft(nif, V, G); subprocess.run([T / 'nifdrop', nif, nif, 'M0:0', 'M3:1', 'M4:2'], check=True)
    L = I @ A(.3, .59, .11); save('jav_grip', I, hg, np.where(wood[:, None], .06, .15 + .5 * np.clip(L * 1.4, 0, 1)), 1.6); np.savez_compressed(WORK / 'jav_shaft.npz', glow=g.astype(np.float16))
    h, hgw, hw, hr = head(); b, bg, bw, br = butt(); D = np.zeros((1024, 2048, 3), np.float32); M = {n: np.zeros((1024, 2048), np.float32) for n in ('glow', 'win', 'rel')}
    k = 2048 / 1693; R_ = lambda a: cv2.resize(a.astype(np.float32), (2048, 836), interpolation=cv2.INTER_CUBIC); D[:836] = R_(h); M['glow'][:836] = R_(hgw); M['win'][:836] = R_(hw); M['rel'][:836] = R_(hr)
    R2 = lambda a: cv2.resize(a.astype(np.float32), (700, 142), interpolation=cv2.INTER_AREA); D[838:980, :700] = R2(b); M['glow'][838:980, :700] = R2(bg); M['win'][838:980, :700] = R2(bw); M['rel'][838:980, :700] = R2(br)
    st = np.clip(.40 + .04 * noise(90, 2048, 30, 1, 61) + .06 * noise(90, 2048, 70, 12, 62), .1, .8)[..., None] * A(1.0, .76, .42); D[934:, 700:] = st[:, 700:]; D[980:] = st[46:]; D[934:980, :700] = np.where(np.arange(700)[None, :, None] < 0, 0, D[934:980, :700])
    L = D @ A(.3, .59, .11); save('jav', D, M['rel'], np.clip(.22 + .6 * L, 0, .8), 1.5); np.savez_compressed(WORK / 'jav_head.npz', **{q: M[q].astype(np.float16) for q in M})
