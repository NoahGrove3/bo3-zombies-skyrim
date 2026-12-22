"""(Noah, Dec 21, 22:35-22:55) the Doomcaller's greatsword from his three ElevenLabs views (references/doomcaller/sword_{front,back,side}.png): a black
stone blade in a dark iron frame with claw-cut runes, a tattered-wing guard, a stone mask on BOTH sides (his pick), a black leather grip with three
silver bands, a clawed stone pommel. Sculpted, not cut out: every part's thickness is read off his side view and the relief off a depth map.

  DB_blade_F/B  the blade: iron bevels down to one keen edge, the stone face set a little into its frame, runes and cracks cut in; each face its own view
  DB_guard_F/B  the wings, horns and collar plates (rim shared, no side walls)
  DB_mask       the two faces: round heads, the front of each from the front view, its cheeks from the side view
  DB_hilt       grip, bands, pommel and claws: turned from the front and side outlines, each quarter painted from its own view

    python3 tools/doomsword.py      -> assets .../classweap/doomblade.nif, doomblade_{blade,hilt}_{d,n}.dds; masks for the tier looks in build/doomsword
"""
import pathlib, subprocess, sys
import numpy as np, cv2
from PIL import Image
from scipy.spatial import Delaunay
from scipy.ndimage import map_coordinates, distance_transform_edt, gaussian_filter1d, median_filter
from skimage.measure import find_contours
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT / 'tools'))
WORK = ROOT / 'build/doomsword'; T = pathlib.Path('/home/claude/tools')
MESH = ROOT / 'assets/fx/Meshes/CurseOfAlduin/classweap'; TEX = ROOT / 'assets/fx/Textures/CurseOfAlduin/classweap'
S = 13.0; CX = 1023.5; X0 = 790; SX0 = 950; YG = 770.0; Y_G = 7.5              # (picture pixels a unit; its middle; the crops' left edges; the first band's row and its height)
Yof = lambda r: Y_G + (YG - r) / S; ROW = lambda y: YG - (y - Y_G) * S
g = lambda a, s: cv2.GaussianBlur(a.astype(np.float32), (0, 0), s)
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)); rng = np.random.default_rng(66)
U = {n: cv2.imread(str(WORK / f'up_{n}.png'))[:, :, ::-1] for n in ('front', 'back', 'side')}
lum = lambda I: (I.astype(np.float32) @ np.array([.3, .59, .11], np.float32)) / 255


def tap(name, px, r, m=cv2.INTER_CUBIC):
    """the view's colour at picture column px, row r"""
    return cv2.remap(U[name], ((px - (SX0 if name == 'side' else X0)) * 4 + 1.5).astype(np.float32), (r * 4 + 1.5).astype(np.float32), m, borderMode=cv2.BORDER_REPLICATE)


def fg(name):
    I = U[name].astype(np.float32); bg = np.median(I[:, :12].reshape(-1, 3), 0); return np.abs(g(I, 1.0) - bg).sum(2) > 66


def widths(name):
    """left and right half widths, a value per picture row / 4"""
    M = fg(name); c = (CX - (SX0 if name == 'side' else X0)) * 4 + 1.5; L = np.zeros(M.shape[0]); R = L.copy()
    for i in range(len(L)):
        j = np.nonzero(M[i])[0]
        if len(j): L[i], R[i] = (c - j[0]) / 4, (j[-1] - c) / 4
    return L, R


def noise(h, w, sx, sy):
    n = cv2.GaussianBlur(rng.random((h, w)).astype(np.float32), (0, 0), sigmaX=sx, sigmaY=sy); return (n - n.mean()) / n.std()


def finish(I, stone):
    """crisper, with a fine grain of its own where the picture has none left"""
    I = I.astype(np.float32); I = I + .45 * (I - g(I, 1.4)); h, w = I.shape[:2]; n = .55 * noise(h, w, .8, .8) + .45 * noise(h, w, 2.4, 2.4); return np.clip(I * (1 + (.055 * stone * n)[..., None]), 0, 255)


def nmap(L, k):
    b = g(L, .8) - g(L, 7); q = np.dstack([-cv2.Sobel(b, cv2.CV_32F, 1, 0) * k, -cv2.Sobel(b, cv2.CV_32F, 0, 1) * k, np.ones_like(b)]); return q / np.linalg.norm(q, axis=2, keepdims=True)


def add(nif, name, like, V, N, UV, F):
    f = WORK / 'mesh.txt'; f.write_text(''.join('v %.4f %.4f %.4f %.4f %.4f %.4f %.6f %.6f\n' % (*p, *n, *t) for p, n, t in zip(V, N, UV)) + ''.join('t %d %d %d\n' % tuple(t) for t in F))
    print(subprocess.run([T / 'nifaddmesh', nif, nif, like, name, f], check=True, capture_output=True, text=True).stdout.strip(), len(F))


def grid_faces(n, m, flip=False):
    a = (np.arange(n - 1)[:, None] * m + np.arange(m - 1)).ravel(); f = np.concatenate([np.c_[a, a + m, a + 1], np.c_[a + 1, a + m, a + m + 1]]); return f[:, ::-1] if flip else f


def normals(P, F):
    q = P[F]; fn = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); n = np.zeros_like(P)
    for i in range(3): np.add.at(n, F[:, i], fn)
    return n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-12)


# ------------------------------------------------------------------ the blade
BR0, BR1 = 13.4, 704.0                                       # (its point's row; its foot, inside the guard)
def blade_lines():
    """half width and the frame's inner line, down the rows: one clean curve each"""
    L, R = widths('front'); r = np.linspace(BR0, BR1, 900); rows = (np.arange(len(L)) - 1.5) / 4; w = (L + R) / 2; k = (rows > 16) & (rows < 604)
    q = np.interp(r, rows[k], median_filter(w[k], 41)); q = np.where(r > 600, np.interp(r, [560, 600], np.interp([560, 600], rows[k], median_filter(w[k], 41))) + (r - 600) * .025, q); q = gaussian_filter1d(q, 9, mode='nearest')
    q = np.where(r < 40, np.interp(r, [BR0, 40], [0.02, np.interp(40, r, q)]), q); q = gaussian_filter1d(q, 3, mode='nearest'); q[0] = .02; q = q - .6 * sm(BR0, 60, r)
    side = np.interp(r, [13.4, 20, 50, 80, 110, 160, 260, 704], [.02, 2.4, 6.4, 8.3, 9.3, 9.8, 10.0, 10.2])   # (half thickness off the side view, a shade slimmer: a blade)
    return r, q, side


def blade(nif):
    r, w, th = blade_lines(); at = lambda q: lambda R: np.interp(R, r, q); W, H_ = at(w), at(th); H, Wd = 4096, 1024; UX = 88.0            # (texels a unit across; the length fills the sheet)
    paint = np.zeros((H, 2 * Wd, 3), np.float32); nor = np.zeros((H, 2 * Wd, 3), np.float32); spec = np.zeros((H, 2 * Wd), np.float32); rel = {}
    rr = BR0 - 3 + (np.arange(H) + .5) / H * (BR1 - BR0 + 6); xx = (np.arange(Wd) + .5 - Wd / 2) / UX * S; X, R = np.meshgrid(xx, rr); Wm = W(rr)[:, None]
    for i, v in enumerate(('front', 'back')):
        lim = np.maximum(Wm - 1.3, 0); I = tap(v, CX + np.clip(X, -lim, lim), R); I = finish(I, .85 * (np.abs(X) < Wm - 13) + .15); L = lum(I)
        low = g(L, 34); cut = np.clip((low * .62 - L) / .10, 0, 1) * (np.abs(X) < Wm - 9); cut = g(cut, 1.0)           # (what is far darker than the stone round it: runes and cracks)
        D = g((cut > .5).astype(np.float32), 5.0); deep = np.clip(D * 1.5, 0, 1)
        rel[v] = (cut, deep); n = nmap(L * .8 - .25 * g(cut, 1.6), 1.5); a = i * Wd; paint[:, a:a + Wd] = I; nor[:, a:a + Wd] = n; fr = sm(-14.5, -12, np.abs(X) - Wm); spec[:, a:a + Wd] = .10 + fr * (.22 + .75 * np.clip(L, 0, .75)) * (1 - .8 * cut)
    np.savez_compressed(WORK / 'blade_masks.npz', cut=np.hstack([rel['front'][0], rel['back'][0]]).astype(np.float16), rows=rr, w=W(rr), ux=UX)
    # the mesh: rows down the blade, columns packed at the edge, the frame's step and the cuts between
    ry = np.unique(np.concatenate([BR0 + (BR1 - BR0) * np.linspace(0, 1, 385), BR0 + np.linspace(0, 1, 40) ** 2 * 40])); t = np.r_[-1, -.985, -.95, -.9, -.84]; m = 66
    for i, v in enumerate(('front', 'back')):
        w1 = W(ry)[:, None]; hh = H_(ry)[:, None]; fw = np.minimum(13.0, .34 * w1)                       # (the iron frame's width, picture pixels)
        inner = np.linspace(-1, 1, m); cols = [-w1, -w1 + fw * .06, -w1 + fw * .3, -w1 + fw * .65, -w1 + fw * .97, -w1 + fw * 1.10]; left = np.hstack(cols); a = w1 - fw * 1.10
        Xm = np.hstack([left, a * inner[None, 1:-1], -left[:, ::-1]]); d = w1 - np.abs(Xm); z = hh * np.clip(d / fw, 0, 1) ** .93; step = sm(1.0, 1.10, d / fw); z = z - .10 * hh * step + .05 * hh * step * (1 - (Xm / np.maximum(a, 1e-3)) ** 2)
        s_ = 1 if v == 'front' else -1; tx = (Xm / S * UX + Wd / 2); ty = (ry[:, None] - (BR0 - 3)) / (BR1 - BR0 + 6) * H + 0 * Xm
        dp = map_coordinates(rel[v][1], [ty, tx], order=1, mode='nearest'); z = z - 2.6 * dp * sm(1.15, 1.6, d / fw) * np.clip(hh / 8, 0, 1)
        P = np.stack([s_ * Xm / S, np.repeat(Yof(ry)[:, None], Xm.shape[1], 1), s_ * np.maximum(z, 0) / S], -1); F = grid_faces(*Xm.shape); V = P.reshape(-1, 3); N = normals(V, F)
        if N.reshape(P.shape)[200, 30, 2] * s_ < 0: F = F[:, ::-1]; N = -N
        uv = np.stack([(tx + i * Wd) / (2 * Wd), ty / H], -1).reshape(-1, 2); add(nif, f'DB_blade_{v[0].upper()}', 'M2:1', V, N, uv, F)
    return paint, nor, spec


# ------------------------------------------------------------------ the guard: a height field on his front view, both faces the same
K = 24; WIN = (-17.4, 17.4, 5.2, 20.6)                       # (field cells a unit; its window)
def guard(nif, sheet):
    import depthmap
    x0, x1, y0, y1 = WIN; H, Wd = int((y1 - y0) * K), int((x1 - x0) * K); yy, xx = np.mgrid[0:H, 0:Wd]; X, Y = (xx + .5) / K + x0, y1 - (yy + .5) / K; px, r = CX + X * S, ROW(Y); ax = np.abs(X * S)
    c = np.ascontiguousarray(U['front'][2400:3200]); D0 = depthmap.depth(c, tile=770); q = lambda A, off=2400: cv2.remap(A.astype(np.float32), ((px - X0) * 4 + 1.5).astype(np.float32), (r * 4 + 1.5 - off).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    D = q(D0); M = q(g(fg('front').astype(np.float32), 1.2), 0) > .5
    top = np.interp(ax, [0, 35, 47, 55, 67.5, 70], [648, 650, 657, 661.5, 662, 600]); Lq = q(g(lum(U['front']), 1.0), 0); M &= ~((Lq > .60) & (ax > 70) & (r > 692)); M &= (r > top); M &= ~((ax < 42) & (r > 735.5)); M |= (ax < 26) & (r > 655) & (r < 733)
    M |= (cv2.morphologyEx(np.pad(M, 12).astype(np.uint8), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))[12:-12, 12:-12] > 0) & (r < 698) & (ax > 66)
    n, lab, st, _ = cv2.connectedComponentsWithStats(M.astype(np.uint8), 8); M = lab == 1 + np.argmax(st[1:, 4])
    n, lab, st, _ = cv2.connectedComponentsWithStats((~M).astype(np.uint8), 4)                 # (only the feathers' real holes kept)
    for i in range(1, n):
        if st[i, 4] < (.06 if ROW(y1 - (st[i, 1] + st[i, 3] / 2) / K) > 704 else 1.5) * K * K: M[lab == i] = True
    d = np.maximum(0, distance_transform_edt(np.pad(M, 1))[1:-1, 1:-1] / K - .5 / K); R = np.zeros_like(d)
    for rr in (.15, .3, .5, .7, .9, 1.2):
        core = d >= rr * .96
        if core.any(): R = np.maximum(R, np.where(distance_transform_edt(~core) / K <= rr * 1.06, rr, 0))
    R = np.maximum(g(np.maximum(R, d), 5), .10); T0 = np.interp(ax, [0, 30, 48, 70, 120, 170, 216], [19, 18, 13.5, 9.5, 8.0, 6.2, 4.2]) / S; T0 = T0 * (1 - .35 * sm(700, 775, r) * sm(60, 90, ax))
    dome = lambda a: np.sqrt(np.clip(1 - (1 - np.clip(a, 0, 1)) ** 2, 0, 1)); H0 = np.minimum(T0, 1.15 * R + .02) * dome(d / np.minimum(R, .55))
    det = 5.2 * (D - g(np.where(M, D, np.nan_to_num(D[M].mean())), 2.0 * K)); det = det * sm(31, 50, ax); Lp = q(g(lum(U['front']), 1.0), 0); det = np.clip(det, -.45, .8) + .16 * np.clip(Lp - g(Lp, 5), -.25, .25)
    Z = np.maximum(H0 + det * sm(0, .30, d) * np.clip(H0 / .4, 0, 1), np.minimum(H0, .06)); Z = np.where(M, g(Z, .8), 0) * np.clip(d / .05, 0, 1) ** .5
    ds = g(d, .7); lv = (.02, .06, .14, .26); pts = []; step = .155
    for l in lv:
        for q_ in find_contours(np.pad(ds, 1), l):
            q_ = q_ - 1; s = np.r_[0, np.cumsum(np.hypot(*np.diff(q_, axis=0).T))] / K
            if s[-1] < .25: continue
            u = np.linspace(0, s[-1], max(6, int(s[-1] / .13)))[:-1]; pts.append(np.c_[np.interp(u, s, q_[:, 1]), np.interp(u, s, q_[:, 0]), np.full(len(u), l)])
    gx, gy = np.meshgrid(np.arange(0, Wd, step * K), np.arange(0, H, step * K * .87)); gx = gx + (np.arange(gx.shape[0]) % 2)[:, None] * step * K / 2; p = np.c_[gx.ravel(), gy.ravel()]; k = map_coordinates(ds, [p[:, 1], p[:, 0]], order=1, mode='nearest') > .32
    k &= ~((np.abs((p[:, 0] + .5) / K + x0) < 1.6) & (ROW(y1 - p[:, 1] / K) > 665) & (ROW(y1 - p[:, 1] / K) < 730)); pts.append(np.c_[p[k], np.ones(k.sum())])
    P = np.concatenate(pts); at = lambda A: map_coordinates(A, [P[:, 1], P[:, 0]], order=1, mode='nearest'); tri = Delaunay(P[:, :2]).simplices; cen = P[tri][:, :, :2].mean(1); tri = tri[(map_coordinates(ds, [cen[:, 1], cen[:, 0]], order=1) > .021)]; tri = tri[~(P[tri][:, :, 2] == lv[0]).all(1)]
    x, y, z = (P[:, 0] + .5) / K + x0, y1 - (P[:, 1] + .5) / K, at(Z); rim = P[:, 2] == lv[0]; z[rim] = 0; V = np.c_[x, y, z]
    if np.median(normals(V, tri)[~rim][:, 2]) < 0: tri = tri[:, ::-1]
    a = np.cross(np.c_[V[tri[:, 1], :2] - V[tri[:, 0], :2], np.zeros(len(tri))], np.c_[V[tri[:, 2], :2] - V[tri[:, 0], :2], np.zeros(len(tri))])[:, 2]; tri = np.where((a < 0)[:, None], tri[:, ::-1], tri); N = normals(V, tri); N[rim, 2] = 0; N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
    # its paint: the picture, laid at 58 texels a unit; near the rim drawn in so the picture's outline and backdrop never show
    hx, hy = cv2.Sobel(g(d, 2), cv2.CV_32F, 1, 0), cv2.Sobel(g(d, 2), cv2.CV_32F, 0, 1); l = np.hypot(hx, hy) + 1e-6; sh = .11 * (1 - np.clip(d / .4, 0, 1)); WX, WY = X + hx / l * sh, Y - hy / l * sh
    tw = 58.0; sx = lambda q_: 14 + (q_ - x0) * tw; sy = lambda q_: 2 + (y1 - q_) * tw; h, w = int((y1 - y0) * tw), int((x1 - x0) * tw); vv, uu = np.mgrid[0:h, 0:w]; Xs, Ys = (uu + .5) / tw + x0, y1 - (vv + .5) / tw
    I = tap('front', CX + Xs * S, ROW(Ys)); m = cv2.remap(M.astype(np.float32), ((Xs - x0) * K).astype(np.float32), ((y1 - Ys) * K).astype(np.float32), cv2.INTER_LINEAR); inn = cv2.erode((m > .9).astype(np.uint8), np.ones((5, 5))); _, (iy, ix) = distance_transform_edt(inn == 0, return_indices=True)
    I = finish(I[iy, ix], .8); L = lum(I); s_ = np.s_[2:2 + h, 14:14 + w]; sheet[0][s_] = I; sheet[1][s_] = nmap(L, 1.3); sheet[2][s_] = .12 + .55 * np.clip(L - .12, 0, .6)
    uv = np.c_[sx(at(WX)) / 2048, sy(at(WY)) / 4096]
    for s in (1, -1): add(nif, 'DB_guard_' + ('F' if s > 0 else 'B'), 'M2:1', V * [1, 1, s], N * [1, 1, s], uv, tri if s > 0 else tri[:, ::-1])
    return h + 4


# ------------------------------------------------------------------ the round parts: mask and hilt
def mask(nif, sheet, v0):
    """two faces on one head. Half width from the front view, depth from the side view's silhouette; brow, eyes, lips off the depth map"""
    import depthmap
    L, R = widths('side'); rows = (np.arange(len(L)) - 1.5) / 4; prof = median_filter((L + R) / 2, 9); r = np.linspace(617.5, 747.5, 212); nz = np.interp(r, rows, prof)
    a = np.interp(r, [617.5, 622, 630, 634.5, 638, 644, 652, 662, 674, 690, 702, 714, 724, 733, 741, 747.5], [.4, 2.6, 6.5, 9, 14.5, 21.5, 27.5, 32, 34.5, 34.8, 33, 28.5, 23, 17, 10, 2]); a = gaussian_filter1d(a, 4)
    base = np.interp(r, [617.5, 626, 640, 655, 670, 684, 700, 716, 730, 740, 747.5], [15, 23, 33, 40.5, 43.0, 42.5, 41, 39, 35.5, 26, 12]); nose = np.clip(nz - base, 0, 9) * sm(676, 682, r) * (1 - sm(699, 703, r)); nose = gaussian_filter1d(nose, 1.5)
    n = 151; s = np.linspace(-1, 1, n); th = (.82 * s + .18 * s ** 3) * np.pi / 2; A = a[:, None]; B = base[:, None]; e = 2.25; sn, cs = np.sin(th)[None], np.cos(th)[None]; q = (np.abs(sn / A) ** e + np.abs(cs / B) ** e) ** (-1 / e); X, Z = q * sn, q * cs
    D0 = depthmap.depth(np.ascontiguousarray(U['front'][2440:3040, 640:1240]), tile=602); f = lambda I, x, r_, off=(640, 2440): cv2.remap(I.astype(np.float32), ((x + CX - X0) * 4 + 1.5 - off[0]).astype(np.float32), (r_ * 4 + 1.5 - off[1]).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    Rr = np.repeat(r[:, None], n, 1); dd = D0 - g(D0, 26); front = np.clip(cs, 0, 1) ** 1.2; hx = f(dd, X, Rr) * 30; Lf = lum(U['front'][2440:3040, 640:1240]); eye = f(g((g(Lf, 2) < .10).astype(np.float32), 3), X, Rr) * sm(664, 669, Rr) * (1 - sm(684, 689, Rr)) * (np.abs(X) > 7) * (np.abs(X) < 29)
    Z = Z + front * np.clip(hx, -5, 3.5) + nose[:, None] * np.exp(-(np.abs(X) / (4.2 + 2.6 * sm(684, 695, Rr))) ** 2.4) - 6.5 * eye; crease = f(Lf - g(Lf, 10), X, Rr); Z = Z + 2.4 * front * np.clip(crease, -.3, .15); Z = np.maximum(Z, .0)
    P = np.stack([X / S, Yof(Rr), Z / S], -1); F = grid_faces(*Rr.shape); V = P.reshape(-1, 3); N = normals(V, F)
    if N.reshape(P.shape)[100, 75, 2] < 0: F = F[:, ::-1]; N = -N
    # its sheet: s across, the rows down; the front's paint to the cheekbone, the side view's beyond
    H, Wd = 1180, 2032; ss = (np.arange(Wd) + .5) / Wd * 2 - 1; ts = (.82 * ss + .18 * ss ** 3) * np.pi / 2; rs = r[0] + (np.arange(H) + .5) / H * (r[-1] - r[0]); ii = np.interp(rs, r, np.arange(len(r))); jj = (ss + 1) / 2 * (n - 1); G = np.meshgrid(jj, ii); up = lambda q_: map_coordinates(q_, [G[1], G[0]], order=1); Xs, Zs = up(X), up(Z); Rs = np.repeat(rs[:, None], Wd, 1)
    If = tap('front', CX + Xs * .95, Rs).astype(np.float32); Zc = np.interp(rs, r, np.maximum(base + nose, 1))[:, None]; pr = np.interp(rs, rows, prof)[:, None]; Is = tap('side', CX + np.clip(Zs, np.minimum(28, pr - 1.6), pr - 1.6), Rs).astype(np.float32)
    Lx, Ly = g(lum(If), 60), g(lum(Is), 60); Is = Is * np.clip(Lx / np.maximum(Ly, .03), .6, 1.5)[..., None]; k = sm(np.radians(42), np.radians(54), np.abs(np.repeat(ts[None], H, 0)))[..., None]; k = k * (1 - sm(-4, 1.5, -(np.interp(rs, r, a)[:, None] - np.abs(Xs)) - 0)[..., None] * 0)
    I = finish(If * (1 - k) + Is * k, .8); L = lum(I); s_ = np.s_[v0:v0 + H, 8:8 + Wd]; sheet[0][s_] = I; sheet[1][s_] = nmap(L, 1.2); sheet[2][s_] = .12 + .45 * np.clip(L - .12, 0, .6)
    uv = np.stack([np.repeat((8 + (s + 1) / 2 * Wd)[None] / 2048, len(r), 0), np.repeat((v0 + np.linspace(.5, H - .5, len(r)))[:, None] / 4096, n, 1)], -1).reshape(-1, 2)
    add(nif, 'DB_mask_F', 'M2:1', V, N, uv, F); add(nif, 'DB_mask_B', 'M2:1', V * [1, 1, -1], N * [1, 1, -1], uv, F[:, ::-1]); np.savez_compressed(WORK / 'mask_eyes.npz', eye=up(eye).astype(np.float16), v0=v0)
    return v0 + H + 4


def hilt(nif, sheet, v0):
    """grip, bands, pommel and claws in one turned piece; each quarter from the view that faces it"""
    import depthmap
    rows = (np.arange(4608) - 1.5) / 4; r = np.linspace(728, 1141.6, 336); half = lambda n, lo: (lambda LR: np.interp(r, rows, median_filter((LR[0] + LR[1]) / 2, 5)))(widths(n)); a, c = half('front', 0), half('side', 0)
    a = np.where(r < 792, np.where((r > 770) & (r < 788), 28.4, np.minimum(a, 26.0)), a); c = np.where(r < 768, 23.2, c); a, c = [gaussian_filter1d(q, .7) for q in (a, c)]
    sc = .66 + .14 * sm(1030, 1062, r) + .30 * (1 - sm(742, 767, r)); end = np.clip((r - 1133.0) / 8.6, 0, 1); a, c = a * (.05 + .95 * np.sqrt(np.clip(1 - end ** 2, 0, 1))), c * (.05 + .95 * np.sqrt(np.clip(1 - end ** 2, 0, 1)))
    n = 193; th = np.linspace(-np.pi, np.pi, n); H, Wd = 1400, 2040                              # (on the sheet: the length across, round it down)
    rs = r[0] + (np.arange(Wd) + .5) / Wd * (r[-1] - r[0]); ts = (np.arange(H) + .5) / H * 2 * np.pi - np.pi; Tt, Rs = np.meshgrid(ts, rs, indexing='ij'); As, Cs = np.interp(rs, r, a), np.interp(rs, r, c); q = 1 / np.sqrt((np.sin(Tt) / As) ** 2 + (np.cos(Tt) / Cs) ** 2); X, Z = q * np.sin(Tt), q * np.cos(Tt)
    I = np.zeros((H, Wd, 3), np.float32); wt = np.zeros((H, Wd), np.float32); dep = wt.copy(); dm = {}
    for v in ('front', 'back', 'side'):
        c0 = 600 if v != 'side' else 0; J = np.ascontiguousarray(U[v][4060:4608, c0:c0 + 592]); dm[v] = (depthmap.depth(J, tile=546), c0)
    mean = None
    for v, dirn, u in (('front', np.cos(Tt), X), ('back', -np.cos(Tt), -X), ('side', np.sin(Tt), -Z), ('side', -np.sin(Tt), Z)):
        w = sm(np.cos(np.radians(52)), np.cos(np.radians(38)), dirn); lim = (As if v != 'side' else Cs) - 1.2; J = tap(v, CX + np.clip(u, -lim, lim), np.where(Rs < 795, Rs + 104.6, Rs) if v == 'side' else Rs).astype(np.float32); l = g(lum(J), 1)
        if mean is None: mean = np.median(gaussian_filter1d(l[H // 2 - 80:H // 2 + 80].mean(0), 40)); mrow = gaussian_filter1d(l[H // 2 - 120:H // 2 + 120].mean(0), 25)
        m_ = gaussian_filter1d(np.average(l, axis=0, weights=np.where(dirn[:, 0] > .75, 1.0, 1e-9)), 25); J = J * np.clip(mrow / m_, .7, 1.4)[None, :, None]
        I += J * w[..., None]; wt += w; A, c0 = dm[v]; dd = A - g(A, 40); dep += w * cv2.remap(dd.astype(np.float32), ((u + CX - (SX0 if v == 'side' else X0)) * 4 + 1.5 - c0).astype(np.float32), (Rs * 4 + 1.5 - 4060).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    I /= wt[..., None]; dep /= wt; pom = sm(1040, 1052, rs)[None]; I = finish(I, .6); L = lum(I); sat = (I.max(2) - I.min(2)) / (I.max(2) + 1)
    band = np.zeros(Wd); 
    for b0, b1 in ((770.5, 787.5), (875.5, 891.5), (986.5, 1002.5)): band = np.maximum(band, sm(b0 - 1, b0 + .5, rs) * (1 - sm(b1 - .5, b1 + 1, rs)))
    dl = g(L, 2) - g(L, 16); disp = pom * np.clip(dep * 26, -4, 6) + (1 - pom) * (1 - band) * np.clip(dl * 9, -1.2, 1.4) + pom * np.clip(dl * 5, -1, .5)
    s_ = np.s_[v0:v0 + H, 4:4 + Wd]; sheet[0][s_] = I; sheet[1][s_] = nmap(L, 1.2); claw = pom * sm(.02, .07, dep); sheet[2][s_] = .07 + .75 * band[None] * np.clip(L * 1.2, .2, 1) + claw * .45 * np.clip(L * 1.5, 0, 1) + pom * .06
    jj = (r - r[0]) / (r[-1] - r[0]) * (Wd - 1); ii = (th + np.pi) / (2 * np.pi) * (H - 1); G = np.meshgrid(jj, ii); dv = map_coordinates(g(disp, 2), [G[1], G[0]], order=1, mode='nearest'); dv[-1] = dv[0]; edge = 1 - end
    q = 1 / np.sqrt((np.sin(th)[:, None] / a) ** 2 + (np.cos(th)[:, None] / c) ** 2) + dv * edge; q = np.maximum(q, .05) * sc / S; P = np.stack([q * np.sin(th)[:, None], np.repeat(Yof(r)[None], n, 0), q * np.cos(th)[:, None]], -1); F = grid_faces(n, len(r)); V = P.reshape(-1, 3); N = normals(V, F).reshape(P.shape); m_ = N[0] + N[-1]; m_ /= np.linalg.norm(m_, axis=1, keepdims=True) + 1e-9; N[0] = N[-1] = m_; N = N.reshape(-1, 3)
    if (N * V * [1, 0, 1]).sum(1).mean() < 0: F = F[:, ::-1]; N = -N
    uv = np.stack([np.repeat((4 + np.linspace(.5, Wd - .5, len(r)))[None] / 2048, n, 0), np.repeat((v0 + np.linspace(.5, H - .5, n))[:, None] / 4096, len(r), 1)], -1).reshape(-1, 2)
    k = 96 * len(r)          # (two halves: a shape holds 65,535 triangles)
    for nm, lo, hi in (('A', 0, 97), ('B', 96, 193)):
        i0, i1 = lo * len(r), hi * len(r); f = F[((F >= i0) & (F < i1)).all(1)] - i0; add(nif, 'DB_hilt_' + nm, 'M4:4', V[i0:i1], N[i0:i1], uv[i0:i1], f)
    print('hilt radius', (q[:, 300].min(), q[:, 300].max()), 'sheet ends', v0 + H); return v0 + H


def save(sh, name):
    # (Dec 22, his game: Skyrim's noon sun lit this grey stone as white as bone - the paint is laid far darker, so it reads the approved black there)
    d, n, s = sh; d = 255 * np.clip(d / 255, 0, 1) ** 1.35 * .42; s = np.clip(s, 0, 1) * .45; Image.fromarray(np.clip(d, 0, 255).astype(np.uint8)).save(WORK / f'{name}_d.png'); Image.fromarray(np.dstack([(n * .5 + .5) * 255, np.clip(s, 0, 1) * 255]).clip(0, 255).astype(np.uint8), 'RGBA').save(WORK / f'{name}_n.png')
    for k, c in (('d', 'dxt1'), ('n', 'dxt5')): subprocess.run(['convert', WORK / f'{name}_{k}.png', '-define', f'dds:compression={c}', '-define', 'dds:mipmaps=12', TEX / f'doomblade_{name}_{k}.dds'], check=True)


def main():
    base = WORK / 'base.nif'; nif = WORK / 'new.nif'
    names = [l.split("'")[1] for l in subprocess.run([T / 'nifdump', base], capture_output=True, text=True).stdout.splitlines() if l.strip().startswith('shape ')]
    keep = {'M2:1', 'M4:4'}; subprocess.run([T / 'nifdrop', base, nif, *[n for n in names if n not in keep], 'PSYS'], check=True, capture_output=True)
    sheet = [np.full((4096, 2048, 3), 40, np.float32), np.dstack([np.zeros((4096, 2048, 2), np.float32), np.ones((4096, 2048), np.float32)]), np.full((4096, 2048), .1, np.float32)]
    save(blade(nif), 'blade'); v = guard(nif, sheet); v = mask(nif, sheet, v); hilt(nif, sheet, v); save(sheet, 'hilt')
    subprocess.run([T / 'nifdrop', nif, nif, *keep], check=True, capture_output=True); t = 'textures\\CurseOfAlduin\\classweap\\doomblade_'
    subprocess.run(['convert', '-size', '32x32', 'xc:black', '-define', 'dds:compression=dxt1', TEX / 'doomblade_g.dds'], check=True)
    for s in ('DB_blade_F', 'DB_blade_B', 'DB_guard_F', 'DB_guard_B', 'DB_mask_F', 'DB_mask_B', 'DB_hilt_A', 'DB_hilt_B'):
        k = 'blade' if 'blade' in s else 'hilt'; subprocess.run([T / 'settex', nif, s, f'{t}{k}_d.dds', f'{t}{k}_n.dds', f'{t}g.dds'], check=True)
    subprocess.run([T / 'nifprune', nif, 'PSYS', 'EmitBox', 'EME_', 'EMC_'], check=True)   # (the greatblade's old souls)
    subprocess.run(['cp', nif, MESH / 'doomblade.nif'], check=True)


if __name__ == '__main__': main()
