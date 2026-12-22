"""(Noah, Dec 21, 20:52) the Carian Wand's model made again from his picture (references/eleven/01.png, at 4x: build/carianwand/up4.png) before
its tier looks go on: on the old one the turned shaft was dented and its picture stretched, the crystal lopsided, and the picture's four
silver claws missing.

  MW_shaft  the shaft, bands, medallion, bell and pommel turned on one clean profile, the picture's front laid round it and mirrored behind
  MW_gem    the crystal: the picture's own cut - six sides, a long point, its back tapering into the bell - each facet flat
  MW_claw   four silver claws round it, off the bell's lip, each a ridged horn curling in to a point

    python3 tools/wandmodel.py      -> build/magelook/wand_new.nif, wand_grip_{d,n}.png, wand_{d,n}.png
"""
import pathlib, subprocess
import numpy as np, cv2
from PIL import Image
from scipy.ndimage import median_filter, gaussian_filter1d
ROOT = pathlib.Path(__file__).resolve().parent.parent; T = pathlib.Path('/home/claude/tools')
WORK = ROOT / 'build/magelook'; WORK.mkdir(parents=True, exist_ok=True)
S_ = 88.07                                            # the picture's pixels a unit
row = lambda y: 35 + (39.5 - y) * S_                  # a height on the wand -> the picture's row
yof = lambda r: 39.5 - (r - 35) / S_
CX = 244.0; LIP = 32.45                               # the shaft's middle column; where the bell ends
SW, SH = 2048, 4096                                   # the shaft's sheet; the head's is 1024 x 1024 (the gem above, the claws below)
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
rng = np.random.default_rng(5)


def profile():
    """the shaft's radius down its length, off the picture's own outline"""
    U = cv2.imread(str(ROOT / 'build/carianwand/up4.png')).astype(np.float32)
    bg = np.median(U[:, :8].reshape(-1, 3), axis=0); L = cv2.cvtColor(U.astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32)
    bgc = cv2.GaussianBlur(U, (0, 0), 1.5); dif = np.abs(bgc - bg).sum(2); R = np.zeros(U.shape[0], np.float32)
    # (the wood's shade is near the backdrop's: from each side in, the first place that stays different, or the outline's own dark line)
    e = np.abs(cv2.Sobel(cv2.GaussianBlur(L, (0, 0), 2), cv2.CV_32F, 1, 0)); hit = (dif > 34) | (e > 26)
    hit = cv2.morphologyEx(hit.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 5))) > 0
    A, B = R.copy(), R.copy()
    for r in range(U.shape[0]):
        a = np.nonzero(hit[r, 40:452])[0] + 40
        if len(a): A[r], B[r] = CX - a[0], a[-1] - CX
    A, B = median_filter(A, 41), median_filter(B, 41); R = (A + B) / 2; side = [gaussian_filter1d(np.where(q < 20, R, np.minimum(q, R * 1.03)), 2) for q in (A, B)]     # (either side's own edge: the paint never runs on into the backdrop)
    w = (np.arange(len(R)) > row(27.0)) & (np.arange(len(R)) < row(-9.6)); mid = (np.arange(len(R)) > row(18.2)) & (np.arange(len(R)) < row(3.6))
    plain = w & ~mid; base = np.median(R[plain]); print('shaft radius %.3f units' % (base / S_)); R[plain] = base
    R[mid] = np.maximum(gaussian_filter1d(R, 40)[mid], base)
    R[mid] = np.maximum(gaussian_filter1d(R, 22)[mid], base)
    return U[:, :, ::-1], gaussian_filter1d(R, 2.5) / S_, side


def out(name, V, N, UV, F, like, src, dst):
    f = WORK / 'mesh.txt'
    f.write_text(''.join('v %.4f %.4f %.4f %.4f %.4f %.4f %.6f %.6f\n' % (*p, *n, *t) for p, n, t in zip(V, N, UV)) + ''.join('t %d %d %d\n' % tuple(t) for t in F))
    print(subprocess.run([T / 'nifaddmesh', src, dst, like, name, f], check=True, capture_output=True, text=True).stdout.strip())


def nmap(L, k, a=0.8, b=6):
    d = cv2.GaussianBlur(L, (0, 0), a) - cv2.GaussianBlur(L, (0, 0), b)
    q = np.dstack([-cv2.Sobel(d, cv2.CV_32F, 1, 0) * k, -cv2.Sobel(d, cv2.CV_32F, 0, 1) * k, np.ones_like(d)]); return q / np.linalg.norm(q, axis=2, keepdims=True)


def shaft(nif):
    U, R, side = profile(); y1, y0 = LIP, yof(4923.0)
    # the sheet: down it the wand's length, across it once round; the picture's front over each half
    v = (np.arange(SH) + .5) / SH; y = y1 + (y0 - y1) * v; r = np.interp(row(y), np.arange(len(R)), R)
    a = ((np.arange(SW) + .5) / SW * 4 - 1) ; a = np.where(a > 1, 2 - a, a); th = a * np.pi / 2             # (-90..90 across the front, back again behind)
    f = 0.42 * np.sin(th) + 0.58 * a                                                                          # (half way between flat on and even round)
    sd = [np.interp(row(y), np.arange(len(R)), q)[:, None] for q in side]; X = CX + np.where(f[None] < 0, sd[0], sd[1]) * 0.90 * f[None]; Y = np.repeat(row(y)[:, None], SW, 1)
    I = cv2.remap(U, X.astype(np.float32), Y.astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).clip(0, 255)
    # the wood's painted shade at the sides taken off (the game lights it): each stretch of it even all round
    L = I @ np.array([.3, .59, .11], np.float32); wood = ((y < 26.6) & (y > -9.4)).astype(np.float32); wood = gaussian_filter1d(wood, 20)
    low = cv2.GaussianBlur(L, (0, 0), 90); ref = low[:, SW // 4][:, None]; g = np.clip(ref / np.maximum(low, 20), 0.75, 1.9); I = I * (1 + (g - 1) * (0.35 + 0.65 * wood)[:, None])[..., None]
    I = np.clip(I * 1.3 - 0.3 * cv2.GaussianBlur(I, (0, 0), 1.6), 0, 255); L = I @ np.array([.3, .59, .11], np.float32) / 255
    Image.fromarray(I.astype(np.uint8)).save(WORK / 'wand_grip_d.png')
    hsv = cv2.cvtColor(I.astype(np.uint8), cv2.COLOR_RGB2HSV).astype(np.float32); blue = (np.abs(hsv[..., 0] - 110) < 14) * sm(70, 130, hsv[..., 1])
    spec = np.where((wood[:, None] > .5) & (hsv[..., 1] < 70) & (L > .35), 0.05, 0.42 * np.clip(L * 1.4, .25, 1)); spec = np.maximum(spec, blue * .35)
    q = nmap(L, 1.6); Image.fromarray(np.dstack([(q * .5 + .5) * 255, cv2.GaussianBlur(spec.astype(np.float32), (0, 0), 1.5) * 255]).clip(0, 255).astype(np.uint8), 'RGBA').save(WORK / 'wand_grip_n.png')
    # the lathe: rows close where the profile turns, far apart on the plain wood
    ys = np.linspace(y1, y0, 4000); rs = np.interp(row(ys), np.arange(len(R)), R); c = np.abs(np.gradient(np.gradient(rs))) ** .5; c = gaussian_filter1d(c, 3); c = c / c.max() + 0.045; s = np.r_[0, np.cumsum((c[1:] + c[:-1]) / 2)]
    k = np.interp(np.linspace(0, s[-1], 380), s, np.arange(4000)); yy = np.interp(k, np.arange(4000), ys); rr = np.interp(row(yy), np.arange(len(R)), R)
    rr[-1] = 0.02; rr[-2] = min(rr[-2], .45); n = 56; V, N, UV, F = [], [], [], []; dr = np.gradient(gaussian_filter1d(rr, .7), yy)
    for i, (h, q) in enumerate(zip(yy, rr)):
        for j in range(n + 1):
            t = j / n * 2 * np.pi - np.pi / 2; d = np.array([np.sin(t), np.cos(t)]); V.append((q * d[0], h, q * d[1])); m = np.array([d[0], -dr[i], d[1]]); N.append(m / np.linalg.norm(m)); UV.append((j / n, (y1 - h) / (y1 - y0)))
    F = [t for i in range(len(yy) - 1) for j in range(n) for a in [i * (n + 1) + j] for t in ((a, a + n + 1, a + 1), (a + 1, a + n + 1, a + n + 2))]
    # the bell's mouth: its lip turned in and down, a dark cup the crystal sits in
    b = len(V); lip = [(rr[0], y1), (rr[0] - .1, y1 + .07), (rr[0] - .22, y1), (rr[0] - .34, y1 - .5), (.2, y1 - .9)]; uvv = [(0, 0), (0, .006), (0, .012), (0, .02), (0, .03)]
    for i, (q, h) in enumerate(lip):
        for j in range(n + 1):
            t = j / n * 2 * np.pi - np.pi / 2; d = np.array([np.sin(t), np.cos(t)]); up = (0.2, .9, .9, .5, .9)[i]; m = np.array([d[0] * (1 - up) * (1 if i < 2 else -1), up, d[1] * (1 - up) * (1 if i < 2 else -1)]); V.append((q * d[0], h, q * d[1])); N.append(m / np.linalg.norm(m)); UV.append((j / n, uvv[i][1]))
    F += [t for i in range(len(lip) - 1) for j in range(n) for a in [b + i * (n + 1) + j] for t in ((a, a + 1, a + n + 1), (a + 1, a + n + 2, a + n + 1))]
    out('MW_shaft', V, N, UV, F, 'M4:2', nif, nif); return rr[0]


RING = [(LIP - .55, 0.95), (34.22, 1.40), (36.63, 1.40), (39.5, 0.0)]     # (the crystal's cut, read off the picture)
def gem_points():
    a = np.arange(6) * np.pi / 3 + np.pi / 2; return [np.c_[r * np.sin(a), np.full(6, y), r * np.cos(a)] for y, r in RING]


def gem(nif):
    """each facet its own patch of the sheet: deep blue glass, clouded, with the picture's tiny stars; its cut edges pale"""
    P = gem_points(); V, N, UV, F = [], [], [], []; sheet = np.zeros((512, 1024, 3), np.float32); w = 1024 // 6
    yy, xx = np.mgrid[0:512, 0:1024].astype(np.float32); cloud = sum(cv2.resize(rng.random((4 * 2 ** o, 8 * 2 ** o)).astype(np.float32), (1024, 512), interpolation=cv2.INTER_CUBIC) / 2 ** o for o in range(6)); cloud = (cloud - cloud.min()) / np.ptp(cloud)
    h = yy / 512; deep, mid, pale = np.array([.035, .07, .21]), np.array([.10, .19, .50]), np.array([.40, .54, .88])
    k = np.clip(0.15 + 0.95 * cloud ** 1.6, 0, 1); sheet = deep + (mid - deep) * k[..., None]; sheet += (pale - mid) * (0.35 * sm(.45, 0, h))[..., None] * k[..., None]
    for f in range(6):          # (facets catch the light differently, as cut glass does)
        for b0, b1 in ((0, 210), (210, 400), (400, 512)): sheet[b0:b1, f * w:(f + 1) * w] *= 0.8 + .5 * rng.random()
    ed = np.zeros((512, 1024), np.float32)
    ytex = lambda y: (39.5 - y) / (39.5 - RING[0][0]) * 511
    def tx(f, u, y): return ((f + .5 + (u - .5) * .985) * w, ytex(y))
    for f in range(6):
        g = (f + 1) % 6
        for i in range(3):
            q = [P[i][f], P[i][g], P[i + 1][g], P[i + 1][f]]; hw = [RING[i][1] / 1.4, RING[i + 1][1] / 1.4]
            t = [tx(f, .5 - hw[0] / 2, RING[i][0]), tx(f, .5 + hw[0] / 2, RING[i][0]), tx(f, .5 + hw[1] / 2, RING[i + 1][0]), tx(f, .5 - hw[1] / 2, RING[i + 1][0])]
            if i == 2: q, t = q[:3], t[:3]
            m = np.cross(np.subtract(q[1], q[0]), np.subtract(q[2], q[0])); m /= np.linalg.norm(m); m *= np.sign(m[0] * q[0][0] + m[2] * q[0][2] + 1e-9 + (m[0] * q[1][0] + m[2] * q[1][2])); b = len(V)
            V += [tuple(x) for x in q]; N += [tuple(m)] * len(q); UV += [(x / 1024, y / 1024) for x, y in t]
            tri = [(0, 1, 2)] + ([(0, 2, 3)] if len(q) == 4 else [])
            for a in tri:
                c = np.cross(np.subtract(q[a[1]], q[a[0]]), np.subtract(q[a[2]], q[a[0]])); F.append(tuple(b + z for z in (a if c @ m > 0 else a[::-1])))
            cv2.polylines(ed, [np.round(np.array(t) * 8).astype(np.int32)], True, 1.0, 2, cv2.LINE_AA, 3)
    for _ in range(150): cv2.circle(sheet, (int(rng.integers(1024)), int(rng.integers(120, 500))), 0 if rng.random() < .7 else 1, (.45, .62, 1.0), -1, cv2.LINE_AA)
    e = np.clip(cv2.GaussianBlur(ed, (0, 0), .9) * 1.5, 0, 1); e2 = cv2.GaussianBlur(ed, (0, 0), 7) * 2.2
    sheet = sheet * (1 + e2[..., None] * .35) + (np.array([.55, .68, .96]) - sheet) * (e * .34)[..., None]
    out('MW_gem', V, N, UV, F, 'M3:0', nif, nif); return np.clip(sheet, 0, 1), cloud


# a claw's middle line (distance from the wand's middle, height), its half width across and half thickness, all off the picture's outline
CLAW = np.array([(1.22, 31.75, .10, .08), (1.52, 32.12, .36, .16), (1.74, 32.5, .50, .20), (2.0, 33.2, .47, .22), (2.24, 34.0, .38, .20), (2.33, 34.75, .27, .17), (2.24, 35.45, .16, .12), (2.02, 36.0, .07, .06), (1.80, 36.33, .004, .004)])
def claw(nif):
    s = np.linspace(0, 1, len(CLAW)); u = np.linspace(0, 1, 40)
    from scipy.interpolate import PchipInterpolator as Pi
    q = np.stack([Pi(s, CLAW[:, i])(u) for i in range(4)], 1); t = np.gradient(q[:, :2], axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); o = np.stack([t[:, 1], -t[:, 0]], 1)      # (outward)
    # the section: a ridge down its outside, keen sides, a shallow inside
    sec = [(-1, 0, 0), (-.72, .40, .13), (-.36, .74, .3), (0, 1.0, .5), (.36, .74, .7), (.72, .40, .87), (1, 0, 1.0), (.5, -.55, .72), (0, -.72, .5), (-.5, -.55, .28), (-1, 0, 0)]
    V, UV, F = [], [], []
    for i in range(len(u)):
        for j, (a, b, c) in enumerate(sec): V.append((a * q[i, 2], q[i, 1] + o[i, 1] * b * q[i, 3], q[i, 0] + o[i, 0] * b * q[i, 3])); UV.append(((c * .5 if j < 7 else .5 + c * .5) * .98 + .005, .51 + .48 * u[i]))
    m = len(sec); F = [z for i in range(len(u) - 1) for j in range(m - 1) for a in [i * m + j] for z in ((a, a + m, a + 1), (a + 1, a + m, a + m + 1))]
    V = np.array(V); F = np.array(F); fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); c = V[F].mean(1); i = np.clip(((F[:, 0]) // m), 0, len(u) - 1); mid = np.c_[np.zeros(len(F)), q[i, 1], q[i, 0]]
    if ((c - mid) * fn).sum() < 0: F = F[:, ::-1]; fn = -fn
    N = np.zeros_like(V); [np.add.at(N, F[:, i], fn) for i in range(3)]
    for i in range(len(u)): z = N[i * m] + N[i * m + m - 1]; N[i * m] = N[i * m + m - 1] = z
    N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9; VV, NN, TT, FF = [], [], [], []
    for k in range(4):
        a = k * np.pi / 2; M = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]]); FF.append(F + len(V) * k); VV.append(V @ M.T); NN.append(N @ M.T); TT += UV
    out('MW_claw', np.concatenate(VV), np.concatenate(NN), TT, np.concatenate(FF), 'M3:0', nif, nif)
    # its silver: brushed along its length, dark in the hollows beside the ridge, worn bright on the ridge and the keen sides
    x = np.linspace(0, 1, 512)[None]; y = np.linspace(0, 1, 512)[:, None]; br = cv2.GaussianBlur(rng.random((512, 512)).astype(np.float32), (0, 0), sigmaX=1.1, sigmaY=26); br = (br - br.mean()) / br.std()
    f = np.abs(x - .5) * 2; g = .40 + .30 * np.exp(-(f / .07) ** 2) - .17 * np.exp(-((f - .30) / .09) ** 2) + .16 * np.exp(-((f - .62) / .10) ** 2) - .20 * np.exp(-((f - .80) / .05) ** 2) + .34 * sm(.90, .99, f)
    L = np.clip(1.3 * (np.repeat(g, 512, 0) + .035 * br) * (0.62 + .38 * sm(0, .2, y)), 0.05, .95); out_ = L[..., None] * np.array([1.0, .985, .97]); inn = out_ * .55
    return np.concatenate([cv2.resize(out_, (512, 512), interpolation=cv2.INTER_AREA), cv2.resize(inn, (512, 512))], 1), None


if __name__ == '__main__':
    nif = WORK / 'wand_new.nif'; subprocess.run(['cp', WORK / 'wand_src.nif', nif], check=True)
    rim = shaft(nif); print('bell lip radius %.2f' % rim); g, cloud = gem(nif); c, _ = claw(nif)
    D = np.concatenate([g.astype(np.float32), c.astype(np.float32)]); D = cv2.resize(D, (2048, 2048), interpolation=cv2.INTER_CUBIC).clip(0, 1); Image.fromarray((D * 255).astype(np.uint8)).save(WORK / 'wand_d.png')
    L = D @ np.array([.3, .59, .11], np.float32); q = nmap(L, 1.0); q[:1024] = q[:1024] * .15 + np.array([0, 0, .85]); sp = np.concatenate([np.full((1024, 2048), .75), .25 + .6 * L[1024:]])
    Image.fromarray(np.dstack([(q * .5 + .5) * 255, sp * 255]).clip(0, 255).astype(np.uint8), 'RGBA').save(WORK / 'wand_n.png')
    subprocess.run([T / 'nifdrop', nif, nif, 'M3:0', 'M5:1', 'M4:2'], check=True)
