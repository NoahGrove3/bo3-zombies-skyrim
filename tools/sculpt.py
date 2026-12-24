"""(Noah, Dec 24: "The weapon remake: the same designs, rebuilt at the Doomcaller sword's quality") one sculptor for every remade weapon. It works from a clean
4K front view and an edge-on side view of the same design (references/remake/<key>_front.png, _side.png: bare, even light, plain grey):

  the outline off the front view; the thickness along the weapon off the side view; every carving, skull and band raised from a depth map read off the 4K
  picture in overlapping tiles; blades a ground section to one keen edge; grips, collars and pommels round; both faces meeting in one rounded rim, no side
  walls; the picture itself at its own 4K as the paint, drawn round the rim so nothing smears.

A weapon is a dict (see tools/remake.py). Out: the parts as arrays (for its tier looks) and the NIF's shapes."""
import pathlib, subprocess, sys
import numpy as np, cv2
from PIL import Image
from scipy.spatial import Delaunay
from scipy.ndimage import map_coordinates, distance_transform_edt, gaussian_filter1d, median_filter
from skimage.measure import find_contours
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT / 'tools'))
T = pathlib.Path('/home/claude/tools'); REF = ROOT / 'references/remake'; MESH = ROOT / 'assets/fx/Meshes/CurseOfAlduin'; TEX = ROOT / 'assets/fx/Textures/CurseOfAlduin'
g = lambda a, s: cv2.GaussianBlur(a.astype(np.float32), (0, 0), s)
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, np.float32) - a) / (b - a), 0, 1))
dome = lambda q: np.sqrt(np.clip(1 - (1 - np.clip(q, 0, 1)) ** 2, 0, 1))
rng = np.random.default_rng(2412)


def run(*a):
    r = subprocess.run([str(x) for x in a], capture_output=True, text=True)
    if r.returncode: raise SystemExit(f'{a[0]} failed: {r.stdout[-400:]} {r.stderr[-400:]}')
    return r.stdout


def outline(U, thr=50, close=0):
    bg = np.median(np.concatenate([U[:40].reshape(-1, 3), U[-40:].reshape(-1, 3)]), 0); d = np.abs(cv2.GaussianBlur(U.astype(np.float32), (0, 0), 1.4) - bg).sum(2)
    M = (d > thr).astype(np.uint8)
    if close: M = cv2.morphologyEx(M, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (close, close)))
    n, l, st, _ = cv2.connectedComponentsWithStats(M, 8); M = l == 1 + np.argmax(st[1:, 4])
    n, l, st, _ = cv2.connectedComponentsWithStats((~M).astype(np.uint8), 4)
    for i in range(1, n):
        if st[i, 4] < 9000 and np.median(d[l == i]) > thr * .3 or st[i, 4] < 900: M[l == i] = True        # (pin-holes filled, the design's real openings kept)
    return M


def deep(U, M, work, tile=1000, over=360):
    """the depth of the whole picture, tile by tile, each tile laid on the whole's own depth: 1 nearest"""
    f = work / 'depth.npy'
    if f.exists(): return np.load(f).astype(np.float32)
    import depthmap
    y, x = np.nonzero(M); x0, x1, y0, y1 = max(x.min() - 60, 0), min(x.max() + 60, U.shape[1]), max(y.min() - 60, 0), min(y.max() + 60, U.shape[0])
    a, b = sorted((y1 - y0, x1 - x0)); A = depthmap.depth(np.ascontiguousarray(U[y0:y1, x0:x1]), tile=int(1022 * (a / b) ** .5) // 14 * 14); acc = np.zeros(M.shape, np.float32); ws = acc.copy(); W = np.zeros(M.shape, np.float32); W[y0:y1, x0:x1] = A
    step = tile - over; ys = sorted({min(v, max(y0, y1 - tile)) for v in range(y0, y1, step)}); xs = sorted({min(v, max(x0, x1 - tile)) for v in range(x0, x1, step)})
    for b in ys:
        for a in xs:
            m = M[b:b + tile, a:a + tile]
            if m.mean() < .02: continue
            t = np.ascontiguousarray(U[b:b + tile, a:a + tile]); D = depthmap.depth(t, tile=max(min(t.shape[:2]), int(1022 * min(t.shape[:2]) / max(t.shape[:2]))) // 14 * 14); q = cv2.erode(m.astype(np.uint8), np.ones((9, 9))) > 0
            if q.sum() < 2000: q = m
            w = W[b:b + tile, a:a + tile]; k, c = np.polyfit(D[q], w[q], 1); k = max(k, .15); c = np.median(w[q] - k * D[q])
            h, l = t.shape[:2]; fy, fx = [np.minimum(1, np.minimum(np.arange(n) + 1, n - np.arange(n)) / over) for n in (h, l)]; f_ = np.outer(fy, fx).astype(np.float32) + 1e-3
            acc[b:b + h, a:a + l] += f_ * (k * D + c); ws[b:b + h, a:a + l] += f_
            print('  tile', a, b, 'k %.2f' % k, flush=True)
    D = np.where(ws > 0, acc / np.maximum(ws, 1e-6), W); np.save(f, D.astype(np.float16)); return D


def clean(U, M, D, reach):
    """pale metal on a grey backdrop loses its own edge: near the rim the depth says what is weapon and what is wall, then the picture's own line decides"""
    el = lambda n: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n)); m = M.astype(np.uint8); big = cv2.resize(cv2.morphologyEx(np.pad(cv2.resize(m, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA), 60), cv2.MORPH_CLOSE, el(reach // 4 | 1))[60:-60, 60:-60], (M.shape[1], M.shape[0]), interpolation=cv2.INTER_NEAREST)
    core = cv2.erode(m, el(25)); inn = mblur(np.where(core > 0, D, 0), core > 0, 60); out = mblur(np.where(cv2.dilate(big, el(41)) > 0, 0, D), cv2.dilate(big, el(41)) == 0, 60); w = g(core, 60)
    fg = (D > .5 * (inn + out)) & (w > .002); lab = np.full(M.shape, cv2.GC_PR_BGD, np.uint8); band = cv2.dilate(big, el(9)) > 0; lab[~band] = cv2.GC_BGD; lab[band & (fg | M)] = cv2.GC_PR_FGD; lab[(core > 0) | (cv2.erode((fg & band).astype(np.uint8), el(9)) > 0)] = cv2.GC_FGD
    R = np.where(band[..., None], np.where((lab == cv2.GC_FGD)[..., None] | fg[..., None] | M[..., None], 1, 0), 0)[..., 0].astype(np.float32); R = g(R, 2.2) > .5
    n, l, st, _ = cv2.connectedComponentsWithStats(R.astype(np.uint8), 8); R = l == 1 + np.argmax(st[1:, 4]); n, l, st, _ = cv2.connectedComponentsWithStats((~R).astype(np.uint8), 4)
    for i in range(1, n):
        if st[i, 4] < 2500: R[l == i] = True
    return R


def thick(side, ax, thr=40):
    """half thickness along the weapon (units), off the edge-on view; ax: (px of y=0, px a unit, sign)"""
    S = cv2.imread(str(side))[:, :, ::-1].astype(np.float32); bg = np.median(S[:20].reshape(-1, 3), 0); m = np.abs(S - bg).sum(2) > thr
    n, l, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8), 8); m = l == 1 + np.argmax(st[1:, 4])
    k = m.any(0); h = np.where(k, m.sum(0), 0) / 2.0; px = np.arange(S.shape[1]); y = (px - ax[0]) * ax[2] / ax[1]; o = np.argsort(y); h = median_filter(h, 5)
    return lambda q: np.interp(q, y[o], (h / ax[1])[o])


def mblur(A, M, s):
    w = g(M, s); return g(np.where(M, A, 0), s) / np.maximum(w, 1e-4)


class Piece:
    """the front view as a field of cells: X across, Y along (units), M the shape, d in from its rim, R its half width, D depth, pic the paint"""
    def __init__(s, key, spec):
        s.key, s.spec = key, spec; s.work = ROOT / 'build/remake' / key; s.work.mkdir(parents=True, exist_ok=True)
        s.U = cv2.imread(str(spec.get('front') or REF / f'{key}_front.png'))[:, :, ::-1]; s.K = K = spec.get('K', 36)
        s.Mp = outline(s.U, spec.get('thr', 50), spec.get('close', 0))
        if 'mask' in spec: s.Mp = spec['mask'](s.U, s.Mp)
        if (z_ := spec.get('dscale', 1)) < 1:                 # (the depth read at a smaller size: the finest lines come off the picture itself)
            f_ = s.work / 'depth.npy'
            if not f_.exists(): q_ = deep(cv2.resize(s.U, None, fx=z_, fy=z_, interpolation=cv2.INTER_AREA), cv2.resize(s.Mp.astype(np.uint8), None, fx=z_, fy=z_, interpolation=cv2.INTER_NEAREST) > 0, s.work)
            s.Dp = cv2.resize(np.load(f_).astype(np.float32), s.U.shape[1::-1], interpolation=cv2.INTER_CUBIC)
        else: s.Dp = deep(s.U, s.Mp, s.work)
        if spec.get('edge', True): s.Mp = clean(s.U, s.Mp, s.Dp, spec.get('reach', 71)); cv2.imwrite(str(s.work / 'outline.jpg'), np.where(s.Mp[..., None], s.U, 255 - s.U // 4)[::2, ::2, ::-1])
        # picture -> model: px = cx - Y*sc (its length lies across the picture, blade to the left), py = cy - X*sc
        s.sc, s.cx, s.cy, s.sg = spec['scale'], spec['origin'][0], spec['origin'][1], spec.get('flip', 1)
        y, x = np.nonzero(s.Mp); Ys = s.sg * (s.cx - np.array([x.min(), x.max()])) / s.sc; Xs = (s.cy - np.array([y.min(), y.max()])) / s.sc
        s.x0, s.x1, s.y0, s.y1 = Xs.min() - .4, Xs.max() + .4, Ys.min() - .4, Ys.max() + .4; H, W = int((s.y1 - s.y0) * K), int((s.x1 - s.x0) * K)
        yy, xx = np.mgrid[0:H, 0:W]; s.X, s.Y = ((xx + .5) / K + s.x0).astype(np.float32), (s.y1 - (yy + .5) / K).astype(np.float32)
        s.px, s.py = s.topic(s.X, s.Y); q = lambda A, f=cv2.INTER_AREA: cv2.remap(A.astype(np.float32), s.px, s.py, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        pre = max(.6, s.sc / K * .5); s.M = q(g(s.Mp, 1.6)) > .5; s.D = q(g(s.Dp, pre)); s.pic = np.dstack([q(g(s.U[..., i], pre)) for i in range(3)])
        s.d = np.maximum(0, distance_transform_edt(np.pad(s.M, 1))[1:-1, 1:-1] / K - .5 / K); s.d = np.where(s.M, np.maximum(g(s.d, 1.6) - .010, 0), 0).astype(np.float32)
        if spec.get('fineline'):                                # (the rim told between the cells: a long shallow edge is one line, never steps)
            from scipy.special import erfinv
            sg_ = (2.0 ** 2 + (1.6 * K / s.sc) ** 2 + .3) ** .5; S_ = g(q(g(s.Mp, 1.6)), 2.0); f_ = np.clip(sg_ * 2 ** .5 * erfinv(np.clip(2 * S_ - 1, -.9999, .9999)), 0, None) / K; t_ = np.clip((s.d * K - 1.5) / 3.0, 0, 1); s.M = S_ > .5; s.d = np.where(s.M, np.maximum(f_ * (1 - t_) + s.d * t_, 0), 0).astype(np.float32)
        R = np.zeros_like(s.d)      # (the cells' stairs taken off the rim)
        for r in (.12, .25, .5, .8, 1.2, 1.7, 2.3, 3.0, 4.0, 5.5):
            core = s.d >= r * .96
            if core.any(): R = np.maximum(R, np.where(distance_transform_edt(~core) / K <= r * 1.06, r, 0))
        s.R = np.maximum(g(np.maximum(R, s.d), 5), .08); s.lum = s.pic @ np.array([.3, .59, .11]) / 255
        # each row's own middle and half width (the turned parts)
        n = s.M.shape[0]; any_ = s.M.any(1); a = np.where(any_, s.M.argmax(1), 0); b = np.where(any_, s.M.shape[1] - 1 - s.M[:, ::-1].argmax(1), 0)
        s.mid, s.half = ((a + b) / 2 + .5) / K + s.x0, (b - a + 1) / 2 / K

    def topic(s, X, Y): return (s.cx - s.sg * Y * s.sc).astype(np.float32), (s.cy - X * s.sc).astype(np.float32)

    def turned(s, k=1.0):
        """a round section on the outline, k as deep as it is wide"""
        r = s.half[:, None]; return k * np.sqrt(np.clip(r ** 2 - (s.X - s.mid[:, None]) ** 2, 0, None)).astype(np.float32)

    def region(s, pts, off=(0, 0), soft=0):
        """a shape drawn on the picture (its pixels), as cells"""
        m = np.zeros(s.Mp.shape, np.uint8); cv2.fillPoly(m, [np.round(np.array(pts, np.float32) + off).astype(np.int32)], 1); m = cv2.remap(m.astype(np.float32), s.px, s.py, cv2.INTER_LINEAR); return g(m, soft * s.K) if soft else m > .5

    def shaft(s, win=2.5, k=.95, q=40):
        """a round shaft where straps and bones stand past it: its radius the usual one near by, what stands out rounded on its own"""
        w = int(win * s.K) | 1; h = np.lib.stride_tricks.sliding_window_view(np.pad(s.half, w // 2, mode='edge')[::1], w)[::1]; r = np.percentile(h[:, ::max(1, w // 40)], q, axis=1); c = np.median(np.lib.stride_tricks.sliding_window_view(np.pad(s.mid, w // 2, mode='edge'), w)[:, ::max(1, w // 40)], axis=1)
        r, c = [gaussian_filter1d(v, .35 * s.K).astype(np.float32)[:, None] for v in (r, c)]; H = k * np.sqrt(np.clip(r ** 2 - (s.X - c) ** 2, 0, None)); rr = np.minimum(s.R, .75); return np.maximum(H, rr * dome(s.d / rr) * .95).astype(np.float32)

    def relief(s, sig, k, lo=-.8, hi=2.5):
        """what stands out of or sinks into its surroundings within sig units"""
        return np.clip(k * (s.D - mblur(s.D, s.M, sig * s.K)), lo, hi)

    def wrap(s, amount=.65, lim=3.0, keep=0, H=None, lathe=None):
        """where on the picture each spot takes its paint: drawn in from a round rim so it wraps round instead of smearing; keep 1: no wrap there"""
        gx, gy = cv2.Sobel(g(s.d, 3), cv2.CV_32F, 1, 0), cv2.Sobel(g(s.d, 3), cv2.CV_32F, 0, 1); l = np.hypot(gx, gy) + 1e-6
        r = np.minimum(s.R, lim); t = np.clip(s.d / r, 0, 1); sh = amount * r * (np.arccos(1 - t) * 2 / np.pi - t) * (1 - keep) + np.minimum(.10, .3 * r) * (1 - np.clip(s.d / .5, 0, 1))
        if H is not None:                                   # (a blade's back and fittings: the paint climbs the wall as the surface does, one unit of picture a unit of steel)
            h = g(H, 1.0); sh = sh + keep * .85 * (np.hypot(s.d, h) - s.d) * (1 - sm(.45, 1.5, s.d))
        s.WX, s.WY = s.X + g(gx / l * sh, 1.2), s.Y - g(gy / l * sh, 1.2)
        if lathe is not None:                               # (a turned part: its paint goes round it, never along it - a ring stays a ring)
            r = np.maximum(s.half[:, None], .05); q = np.clip((s.X - s.mid[:, None]) / r, -1, 1); w = s.mid[:, None] + r * ((1 - amount) * q + amount * np.arcsin(q) * 2 / np.pi) * .94; k = np.asarray(lathe, np.float32); s.WX = (s.WX * (1 - k) + w * k).astype(np.float32); s.WY = (s.WY * (1 - k) + s.Y * k).astype(np.float32)

    def mesh(s, H, fine=.115, coarse=.24, ring=.14):
        """rings that follow the outline, then an even fill, closer where the surface turns; both faces share the rim"""
        K = s.K; H = np.where(s.M, g(H, .8), 0) * np.clip(s.d / .05, 0, 1) ** .5; s.H = H; ds = g(s.d, .7); pts = []; lv = (.02, .06, .14, .27, .45)
        for l in lv:
            for q in find_contours(np.pad(ds, 1), l):
                q = q - 1; a = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))] / K
                if a[-1] < .3: continue
                if len(q) > 40: u = np.linspace(0, a[-1], len(q)); q = np.c_[np.interp(u, a, q[:, 0]), np.interp(u, a, q[:, 1])]; q[:-1] = gaussian_filter1d(q[:-1], 3.2, axis=0, mode='wrap'); q[-1] = q[0]; a = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))] / K       # (the cells' stairs smoothed out of the line)
                u = np.linspace(0, a[-1], max(6, int(a[-1] / (ring * (.5 if l < .1 and s.spec.get('fineline') else 1)))))[:-1]; pts.append(np.c_[np.interp(u, a, q[:, 1]), np.interp(u, a, q[:, 0]), np.full(len(u), l)])
        h2 = g(H, 1.5); bend = np.abs(cv2.Laplacian(h2, cv2.CV_32F)) * K; bend = cv2.dilate(bend, np.ones((5, 5)))
        for st, keep in ((coarse, None), (fine, .035)):
            gx, gy = np.meshgrid(np.arange(0, H.shape[1], st * K), np.arange(0, H.shape[0], st * K * .87)); gx = gx + (np.arange(gx.shape[0]) % 2)[:, None] * st * K / 2; p = np.c_[gx.ravel(), gy.ravel()]
            at = lambda A: map_coordinates(A, [p[:, 1], p[:, 0]], order=1, mode='nearest'); k = at(ds) > .53
            if keep is not None: k &= at(bend) > keep
            pts.append(np.c_[p[k], np.ones(k.sum())])
        P = np.concatenate(pts); at = lambda A: map_coordinates(A, [P[:, 1], P[:, 0]], order=1, mode='nearest'); tri = Delaunay(P[:, :2] + rng.normal(0, 1e-4, (len(P), 2))).simplices
        cen = P[tri][:, :, :2].mean(1); tri = tri[map_coordinates(ds, [cen[:, 1], cen[:, 0]], order=1) > .006]; tri = tri[~(P[tri][:, :, 2] == lv[0]).all(1)]
        z = at(H); rim = P[:, 2] == lv[0]; z[rim] = 0; V = np.c_[(P[:, 0] + .5) / K + s.x0, s.y1 - (P[:, 1] + .5) / K, z]
        a = V[tri]; e1, e2 = a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]; c = e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]; tri = np.where((c < 0)[:, None], tri[:, ::-1], tri)
        q = V[tri]; fn = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); N = np.zeros_like(V)
        for i in range(3): np.add.at(N, tri[:, i], fn)
        N[rim, 2] = 0; N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
        s.V, s.N, s.F = V, N, tri; u, v = s.sheetuv(at(s.WX), at(s.WY)); s.UV = np.c_[u, v]; s.at = at
        print(f'{s.key}: {len(V)} points, {len(tri)} triangles a face, thickest {2 * z.max():.2f}'); return s

    # ---- the sheet: the picture itself, a window of it as large as the sheet
    def sheetuv(s, X, Y):
        px, py = s.topic(np.asarray(X), np.asarray(Y)); a = s.spec['sheet']; return (px + .5 - a['at'][0]) * a.get('k', 1) / a['size'][0], (py + .5 - a['at'][1]) * a.get('k', 1) / a['size'][1]

    def sheet(s, metal, name, dark=(1.0, 1.0), sharp=.35, grain=.03, nk=1.3, paint=None):
        a = s.spec['sheet']; W, H = a['size']; k = a.get('k', 1); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); mx, my = xx / k + a['at'][0], yy / k + a['at'][1]
        inn = cv2.erode(s.Mp.astype(np.uint8), np.ones((7, 7))) > 0; _, (iy, ix) = distance_transform_edt(~inn, return_indices=True); I = s.U[iy, ix].astype(np.float32)         # (the backdrop never bleeds in at the rim)
        I = np.dstack([cv2.remap(I[..., i], mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE) for i in range(3)]); I = I + sharp * (I - np.dstack([g(I[..., i], 1.3) for i in range(3)]))
        n_ = cv2.GaussianBlur(rng.random((H, W)).astype(np.float32), (0, 0), .8); I = I * (1 + grain * ((n_ - n_.mean()) / n_.std())[..., None])
        if paint is not None: I = paint(I, mx, my)
        L = I @ np.array([.3, .59, .11], np.float32) / 255; b = g(L, .8) - g(L, 7); nn = nk(mx, my) if callable(nk) else nk; N = np.dstack([-cv2.Sobel(b, cv2.CV_32F, 1, 0) * nn, -cv2.Sobel(b, cv2.CV_32F, 0, 1) * nn, np.ones_like(b)]); N /= np.linalg.norm(N, axis=2, keepdims=True)
        X, Y = (s.cy - my) / s.sc, s.sg * (s.cx - mx) / s.sc; S = np.clip(metal(I / 255, L, X, Y), 0, 1); I = 255 * np.clip(I / 255, 0, 1) ** dark[0] * dark[1]
        Image.fromarray(np.clip(I, 0, 255).astype(np.uint8)).save(s.work / 'd.png'); Image.fromarray(np.dstack([(N * .5 + .5) * 255, S * 255]).clip(0, 255).astype(np.uint8), 'RGBA').save(s.work / 'n.png'); s.name = name
        for q, c in (('d', 'dxt1'), ('n', 'dxt5')): (TEX / name).parent.mkdir(parents=True, exist_ok=True); run('convert', s.work / f'{q}.png', '-define', f'dds:compression={c}', '-define', 'dds:mipmaps=12', TEX / f'{name}_{q}.dds')
        run('convert', '-size', '32x32', 'xc:black', '-define', 'dds:compression=dxt1', TEX / f'{name}_g.dds'); return I

    def add(s, nif, like, prefix, cuts=()):
        """its faces as the NIF's shapes, split along the weapon at cuts so none passes 65,535"""
        cy = s.V[s.F][:, :, 1].mean(1); e = [-1e9, *sorted(cuts), 1e9]; names = []; f = s.work / 'mesh.txt'
        for i in range(len(e) - 1):
            F = s.F[(cy >= e[i]) & (cy < e[i + 1])]
            if not len(F): continue
            u, inv = np.unique(F, return_inverse=True); F = inv.reshape(-1, 3); assert len(F) < 65535 and len(u) < 65535, len(F)
            for sg, t in ((1, 'F'), (-1, 'B')):
                n = f'{prefix}_{i}{t}'; fc = F if sg > 0 else F[:, ::-1]
                f.write_text(''.join('v %.4f %.4f %.4f %.4f %.4f %.4f %.6f %.6f\n' % (p[0], p[1], p[2] * sg, m[0], m[1], m[2] * sg, *t_) for p, m, t_ in zip(s.V[u], s.N[u], s.UV[u])) + ''.join('t %d %d %d\n' % tuple(t_) for t_ in fc))
                run(T / 'nifaddmesh', nif, nif, like, n, f); names.append(n)
                run(T / 'settex', nif, n, *[f'textures\\CurseOfAlduin\\{s.name}_{q}.dds'.replace('/', '\\') for q in ('d', 'n', 'g')])
        for i, (V, N, UV, F, *own) in enumerate(getattr(s, 'extra', ())):      # (a part of its own, whole all round; its own sheet, its own shader's twin)
            n = f'{prefix}_x{i}'; f.write_text(''.join('v %.4f %.4f %.4f %.4f %.4f %.4f %.6f %.6f\n' % (*a, *b, *c) for a, b, c in zip(V, N, UV)) + ''.join('t %d %d %d\n' % tuple(q) for q in F)); run(T / 'nifaddmesh', nif, nif, own[1] if len(own) > 1 else like, n, f); names.append(n); run(T / 'settex', nif, n, *[f'textures\\CurseOfAlduin\\{own[0] if own else s.name}_{q}.dds'.replace('/', '\\') for q in ('d', 'n', 'g')])
        return names
