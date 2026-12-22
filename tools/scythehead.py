"""(Noah, Dec 21, ~20:35, of the scythe's reel) "The effects are perfect. Keep it like that. But can you make the scythe's model not so
blocky and flat? Because around the skull, in between the handle and the blade, it looks blocky. Can you round the edges?"

The head was the picture's outline cut out as a slab 5 units thick with straight walls (tools/outlineweapon.py), the skull only paint.
Here it is sculpted: every point's thickness from the shape itself (a round cranium and jaw, a round-backed spine, thin round spikes, a
plate that runs down to the blade's keen edge) and from the depth read off his picture (sockets, teeth, vertebrae, rivets, cracks). The
two faces meet in one rounded rim, no walls. The outline comes from the picture again (the old one had lost the vertebrae's spikes and the
skull's crown); its paint the picture itself at 4x, on a sheet of its own. The pommel's skull the same way. The turned grip is unchanged.

    python3 tools/scythehead.py      build/necrolook/staff_round.nif, staff_d_round.png, staff_n_round.png, round.npz (for necrolook.py)
"""
import pathlib, subprocess, sys
import numpy as np, cv2
from scipy.spatial import Delaunay
from scipy.ndimage import map_coordinates, distance_transform_edt, maximum_filter
from skimage.measure import find_contours
from PIL import Image
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT / 'tools'))
import sicklelook as S
WORK = ROOT / 'build/necrolook'; T = pathlib.Path('/home/claude/tools')
K = 24                                                     # (field cells a unit)
PX = (759.0507, 9.8290, 177.5643, 9.9471)                  # (model -> his picture, fitted outline on outline: px = a - Y*b, py = c - X*d)
SW, SH = 2048, 2048
PARTS = {   # model window x0, x1, y0, y1; its place on the sheet (u0, v0, u per unit, v per unit); where it runs on into the grip
    'head': dict(win=(-44.0, 19.0, 34.0, 76.0), at=(8, 8, 32.2, 39.5), cut=('low', 35.7)),
    'pommel': dict(win=(-6.4, 6.0, -53.4, -36.0), at=(8, 1690, 34.0, 20.0), cut=('high', -36.6)),
}
g = lambda a, s: cv2.GaussianBlur(a.astype(np.float32), (0, 0), s)
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


def topic(X, Y): return (PX[0] - Y * PX[1]), (PX[2] - X * PX[3])


def window(p):
    x0, x1, y0, y1 = p['win']; W, H = int((x1 - x0) * K), int((y1 - y0) * K)
    yy, xx = np.mgrid[0:H, 0:W]; return xx / K + x0, y1 - yy / K


def sample(I, X, Y, s=1.0, mode=cv2.INTER_LINEAR):
    px, py = topic(X, Y); return cv2.remap(I, (px * s).astype(np.float32), (py * s).astype(np.float32), mode, borderMode=cv2.BORDER_REPLICATE)


def fields(name):
    import depthmap
    p = PARTS[name]; X, Y = window(p); U = cv2.imread(str(ROOT / 'build/necroscythe/up4.png'))[:, :, ::-1]
    pic = sample(cv2.GaussianBlur(U, (0, 0), 0.8), X, Y, 4.0)
    D = depthmap.depth(np.ascontiguousarray(pic), tile=1022)
    old = sample(cv2.imread(str(ROOT / 'references/necroscythe/outline.png'), 0), X, Y) / 255.0
    # the outline: cut again from the picture where the smoke doesn't lie on it, the hand-traced blade beyond
    m = np.full(D.shape, cv2.GC_PR_BGD, np.uint8)
    far = np.percentile(D, 8); lvl = np.percentile(D[old > .5], 6)
    m[D > (far + lvl) / 2] = cv2.GC_PR_FGD; m[g(D, 3) > lvl + 0.02] = cv2.GC_FGD; m[D < far + 0.35 * (lvl - far)] = cv2.GC_BGD
    b, f = np.zeros((1, 65)), np.zeros((1, 65)); cv2.grabCut(np.ascontiguousarray(pic), m, None, b, f, 4, cv2.GC_INIT_WITH_MASK)
    M = ((m == 1) | (m == 3)).astype(np.float32)
    if name == 'head':
        # the blade: the picture's own two curves, its tip brought in to where he had it shortened (Dec 13: "Make the blade tip shorter")
        M = cv2.morphologyEx(M, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))); H = M.shape[0]
        n, lab, st, _ = cv2.connectedComponentsWithStats((M > .5).astype(np.uint8), 8); M = (lab == 1 + np.argmax(st[1:, 4])).astype(np.float32)
        c = np.arange(int((-42.2 + 44) * K), int((-13.0 + 44) * K)); x = c / K - 44.0
        top = M[:, c].argmax(0).astype(np.float32); bot = H - 1 - M[::-1, c].argmax(0).astype(np.float32)
        soft = lambda a, w: cv2.GaussianBlur(cv2.medianBlur(a.reshape(1, -1), 5), (0, 0), w, borderType=cv2.BORDER_REPLICATE).ravel()
        kb = sm(-24, -20, x)                                    # (the back: smooth steel to where its bone spikes begin)
        top = top * kb + soft(top, 14) * (1 - kb); bot = soft(bot, 10) * (1 - sm(-16, -13, x)) + bot * sm(-16, -13, x)
        w = (bot - top) * np.clip((x + 42.2) / 15.0, 0, 1) ** 0.72
        yy = np.arange(H)[:, None]; M[:, :c[-1] + 1] = 0; M[:, c] = (yy >= top) & (yy <= top + w)
    if name == 'head': M = np.where((Y < 37.4) & (np.abs(X) > 3.5 + 1.9 * sm(36.55, 37.4, Y)) & (X < 5.5), 0, M).astype(np.float32); M[(Y < 36.6) & (X > 3.5)] = 0     # (drawn in to the grip it sits on)
    if name == 'head': M[(Y < 36.75) & (np.abs(X) < 3.5)] = 1
    if name == 'pommel': M = np.where(Y > -37.5, (np.abs(X - 0.1) < 3.3).astype(np.float32), M)      # (its collar's neck inside the grip's end)
    M = (g(M, 1.4) > 0.5)
    n, lab, st, _ = cv2.connectedComponentsWithStats(M.astype(np.uint8), 8); M = lab == 1 + np.argmax(st[1:, 4])
    n, lab, st, _ = cv2.connectedComponentsWithStats((~M).astype(np.uint8), 4)      # (pin-holes filled)
    for i in range(1, n):
        if st[i, 4] < 1.2 * K * K: M[lab == i] = True
    cv2.imwrite(str(WORK / f'round_{name}.jpg'), np.vstack([np.hstack([pic[:, :, ::-1], np.dstack([(D * 255).astype(np.uint8)] * 3)]), np.hstack([np.dstack([M.astype(np.uint8) * 255] * 3), np.where(M[..., None], pic, 90)[:, :, ::-1]])]))
    return X, Y, pic, D, M



def sculpt(name, X, Y, pic, D, M):
    """half thickness everywhere (units), rounded to nothing at the outline; and the sheet point each spot wears (its own place, eased
    inward near a round rim so the paint wraps round it instead of smearing)"""
    import depthmap
    p = PARTS[name]; side, lim = p['cut']
    Mx = M.copy(); beyond = (Y < lim + 1.2) if side == 'low' else (Y > lim - 1.2)      # (runs on into the grip: no rim there)
    row = np.nonzero(~beyond.any(1))[0]; rr = row[-1] if side == 'low' else row[0]
    neck = X[0] < 4.95                                     # (only the grip runs on: the skull beside it closes under itself)
    if side == 'low': Mx[rr:, neck] = Mx[rr, neck]; Mx = np.vstack([Mx, np.repeat(Mx[-1:], 8 * K, 0)]); off = 0
    else: Mx[:rr] = Mx[rr]; Mx = np.vstack([np.repeat(Mx[:1], 8 * K, 0), Mx]); off = 8 * K
    if name == 'head':                                     # (the armour's crest over the crown: a thin fin of its own behind the skull)
        fin = np.zeros(M.shape, np.uint8); q = [(12.1, 49.2), (12.9, 50.8), (13.9, 48.8), (14.9, 46.2), (15.7, 43.3), (15.1, 43.5), (14.75, 44.4), (14.15, 45.7), (13.3, 46.9), (12.2, 47.7), (10.6, 47.95), (10.3, 49.0)]
        cv2.fillPoly(fin, [np.round([((a - p['win'][0]) * K, (p['win'][3] - b) * K) for a, b in q]).astype(np.int32)], 1); fin = (fin > 0) & M
        dfin = np.maximum(0, distance_transform_edt(M) / K - .5 / K); Mx[:M.shape[0]][fin] = False
    d = distance_transform_edt(np.pad(Mx, 1))[1:-1, 1:-1] / K; d = np.maximum(0, d - 0.5 / K)
    # the local half width: the largest inscribed distance near by, spread out from the middle lines
    R = np.zeros_like(d)
    for r in (0.25, 0.5, 0.8, 1.2, 1.8, 2.6, 3.6, 5.0, 7.0):
        core = d >= r * 0.96
        if core.any(): R = np.maximum(R, np.where(distance_transform_edt(~core) / K <= r * 1.06, r, 0))
    R = np.maximum(g(np.maximum(R, d), 6), 0.12)
    cut = lambda a: a[off:off + X.shape[0]]
    d, R = np.where(M, cut(d), 0), np.maximum(cut(R), cut(d)); dome = lambda q: np.sqrt(np.clip(1 - (1 - np.clip(q, 0, 1)) ** 2, 0, 1))
    if name == 'head':
        ell = lambda cx, cy, a, b, h, rot=0: (lambda u, v: h * np.sqrt(np.clip(1 - (u / a) ** 2 - (v / b) ** 2, 0, 1)))(
            (X - cx) * np.cos(rot) + (Y - cy) * np.sin(rot), -(X - cx) * np.sin(rot) + (Y - cy) * np.cos(rot))
        # how thick the shape is under each spot: blade, plate, spine, jaw, collar
        T_ = 1.05 + 0.75 * sm(-14, -3, X)
        bone = sm(0.0, 1.2, X + 0.62 * (Y - 62.5) - 1.2) * sm(47, 50, Y) * (1 - sm(66, 70, Y))            # (the spine and its frame)
        T_ = T_ + 0.75 * bone
        jaw = 1 - sm(46.5, 51.5, Y); T_ = T_ * (1 - jaw) + 3.35 * jaw
        body = T_ * dome(d / np.minimum(R, 0.75 + 2.6 * jaw + 0.9 * bone))
        body = np.minimum(body, 0.95 * R + 0.55 * d + 0.0)                                                   # (a thin spike is as round as it is wide)
        # the blade itself: a ground section, thickest near its back, straight down to a keen edge
        cols = np.arange(X.shape[1]); any_ = M.any(0); bot = np.where(any_, M.shape[0] - 1 - M[::-1].argmax(0), 0); top = np.where(any_, M.argmax(0), 0)
        yy = np.arange(X.shape[0])[:, None]; w = np.maximum(bot - top, 1)
        q = np.clip((bot - yy) / w, 0, 1); de = np.clip((bot - yy) / K, 0, None) * 0.86
        sect = np.minimum(np.minimum(0.055 + 0.30 * de, 0.16 + 0.17 * de), 1.0) * np.clip(de / 0.03, 0, 1)
        sect = np.minimum(sect, 1.0 * dome((1 - q) * w / K / 0.55)); blade = 1 - sm(-14.5, -9.5, X)
        body = body * (1 - blade) + sect * blade
        skull = np.maximum(ell(10.0, 42.5, 5.5, 6.1, 4.75), ell(6.1, 43.2, 3.9, 4.8, 4.05))
        k = 0.9; a = np.clip(0.5 + (skull - body) / (2 * k), 0, 1); H = body * (1 - a) + skull * a + k * a * (1 - a) * (skull > 0)
        rimmed = np.minimum(R, 5.0); H = np.minimum(H, 4.85 * dome(d / np.where(jaw > .5, np.maximum(rimmed, 3.2), 1e-3 + rimmed)) ** (1 + 0.28 * sm(5, 8, X) * jaw) + 9 * (blade > .01))
        c = np.s_[int((76 - 53) * K):int((76 - 34) * K), int((-5 + 44) * K):]; D2 = depthmap.depth(np.ascontiguousarray(pic[c]), tile=770)
        det = 6.0 * (D - g(D, 1.5 * K)) * (1 - blade) + 1.2 * (D - g(D, .5 * K)) * blade
        d2 = 5.5 * (D2 - g(D2, 1.3 * K)); f = np.zeros_like(D); f[c] = 1; f = sm(0, 1, np.clip(distance_transform_edt(np.pad(f, ((1, 0), (1, 0)))[1:, 1:]) / (2 * K), 0, 1))
        full = np.zeros_like(D); full[c] = d2; det = det * (1 - f) + full * f
    else:
        rowR = np.zeros(X.shape[0], np.float32); cx = rowR.copy()
        for i in range(len(rowR)):
            j = np.nonzero(M[i])[0]
            if len(j): rowR[i] = (j[-1] - j[0] + 1) / 2 / K; cx[i] = (j[-1] + j[0]) / 2 / K - 6.4
        turned = np.sqrt(np.clip(rowR[:, None] ** 2 - (X - cx[:, None]) ** 2, 0, None))                         # (collar and spike: turned round)
        sk = sm(-47.2, -45.9, Y) * (1 - sm(-40.8, -39.6, Y))
        r2 = np.minimum(np.maximum(R, 1.0), 3.0); skull = np.minimum(3.3, 1.15 * r2) * dome(d / r2)
        H = turned * (1 - sk) + skull * sk
        det = 3.2 * (D - g(D, 0.9 * K))
    fine = cv2.cvtColor(pic, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255; fine = g(fine, 1.0) - g(fine, 5)
    det = np.clip(det, -1.5, 0.8) + 0.22 * np.clip(fine, -.3, .3)
    H = np.maximum(H + det * sm(0.0, 0.55, d) * np.clip(H / 1.4, 0, 1), np.minimum(H, 0.10))
    if name == 'head': H = np.where(fin, np.minimum(0.10 + 0.55 * dfin, 0.42), np.where(M, H, 0)); d = np.where(fin, dfin, d)
    H = np.where(M, g(H, 1.1), 0) * np.clip(d / 0.06, 0, 1) ** 0.5
    # the paint's wrap: distance in from the rim, half way to an even wrap round a quarter circle
    gx, gy = cv2.Sobel(g(d, 3), cv2.CV_32F, 1, 0), cv2.Sobel(g(d, 3), cv2.CV_32F, 0, 1); l = np.hypot(gx, gy) + 1e-6
    r = np.minimum(R, 3.4); t = np.clip(d / r, 0, 1); shift = 0.65 * r * (np.arccos(1 - t) * 2 / np.pi - t) + np.minimum(0.16, 0.3 * r) * (1 - np.clip(d / 0.8, 0, 1))      # (never the picture's own bright outline)
    if name == 'head': shift = shift * (1 - blade)
    WX, WY = X + g(gx / l * shift, 2), Y - g(gy / l * shift, 2)
    return d, H, WX, WY


def mesh(name, X, Y, d, H, WX, WY, M):
    """rings that follow the outline (close together at the rim, where the surface turns), then an even fill; both faces share the rim"""
    p = PARTS[name]; x0, x1, y0, y1 = p['win']; side, lim = p['cut']; pts = []; ds = g(d, 0.8); step = 0.24
    lvls = [0.02, 0.07, 0.16, 0.30, 0.50]
    for lv in lvls:
        for c in find_contours(np.pad(ds, 1), lv):
            c = c - 1; s = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))] / K
            if s[-1] < 0.5: continue
            u = np.linspace(0, s[-1], max(6, int(s[-1] / 0.17)))[:-1]; q = np.c_[np.interp(u, s, c[:, 1]), np.interp(u, s, c[:, 0])]
            pts.append(np.c_[q, np.full(len(q), lv)])
    xs, ys = np.meshgrid(np.arange(x0, x1, step), np.arange(y0, y1, step * .87)); xs = xs + (np.arange(xs.shape[0]) % 2)[:, None] * step / 2
    q = np.c_[(xs.ravel() - x0) * K, (y1 - ys.ravel()) * K]; dq = map_coordinates(ds, [q[:, 1], q[:, 0]], order=1, mode='nearest'); q = q[dq > 0.62]; pts.append(np.c_[q, np.full(len(q), 1.0)])
    P = np.concatenate(pts); at = lambda A: map_coordinates(A, [P[:, 1], P[:, 0]], order=1, mode='nearest')
    x, y = P[:, 0] / K + x0, y1 - P[:, 1] / K
    keep = ((y > lim - 0.02) | (x > 4.95)) if side == 'low' else (y < lim + 0.02); P = P[keep]; x, y = x[keep], y[keep]
    tri = Delaunay(P[:, :2]).simplices
    cen = P[tri][:, :, :2].mean(1); ok = map_coordinates(ds, [cen[:, 1], cen[:, 0]], order=1) > 0.021
    e = np.stack([np.hypot(*(P[tri[:, i], :2] - P[tri[:, (i + 1) % 3], :2]).T) for i in range(3)], 1).max(1) / K; tri = tri[ok & (e < 1.0)]
    z = at(H); z[P[:, 2] == lvls[0]] = 0; tri = tri[~(P[tri][:, :, 2] == lvls[0]).all(1)]
    Hs = g(H, 1.0); gx, gy = cv2.Sobel(Hs, cv2.CV_32F, 1, 0) / 8 * K, -cv2.Sobel(Hs, cv2.CV_32F, 0, 1) / 8 * K
    n = np.stack([-at(gx), -at(gy), np.ones(len(P))], -1); n /= np.linalg.norm(n, axis=1, keepdims=True)
    rim = P[:, 2] == lvls[0]; n[rim, 2] *= 0.0 if name else 1; n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
    # (near the rim the surface turns too fast for the field's slope: the mesh's own normals there, the rim's shared by both faces)
    Q = np.c_[x, y, z]; q = Q[tri]; fn = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); fn *= np.where(fn[:, 2:] < 0, -1, 1); gn = np.zeros_like(Q)
    for i in range(3): np.add.at(gn, tri[:, i], fn)
    gn[rim, 2] = 0; gn /= np.linalg.norm(gn, axis=1, keepdims=True) + 1e-9; k = (1 - sm(0.35, 1.1, at(ds)))[:, None]; n = n * (1 - k) + gn * k; n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
    a = p['at']; X_, Y_ = at(WX), at(WY)
    uv = np.stack([(a[0] + (X_ - x0) * a[2]) / SW, (a[1] + (y1 - Y_) * a[3]) / SH], -1)
    q = np.c_[x, y][tri]; a_, b_ = q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]; c = a_[:, 0] * b_[:, 1] - a_[:, 1] * b_[:, 0]; tri = np.where(c[:, None] > 0, tri, tri[:, ::-1])
    return x, y, z, n, uv, tri


def sheet(paint, normal, spec, name, X, Y, pic, M, H):
    """the picture laid on this part's place on the sheet, its colours run on past the outline; its fine grain in the normal map"""
    p = PARTS[name]; x0, x1, y0, y1 = p['win']; a = p['at']; w, h = int((x1 - x0) * a[2]), int((y1 - y0) * a[3]); u, v = a[0], a[1]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); X2, Y2 = (xx + .5) / a[2] + x0, y1 - (yy + .5) / a[3]
    U = cv2.imread(str(ROOT / 'build/necroscythe/up4.png'))[:, :, ::-1]; I = sample(U, X2, Y2, 4.0, cv2.INTER_CUBIC)
    m = cv2.remap(M.astype(np.float32), (X2 - x0) * K, (y1 - Y2) * K, cv2.INTER_LINEAR)
    inn = cv2.erode((m > .9).astype(np.uint8), np.ones((5, 5)))
    _, (iy, ix) = distance_transform_edt(inn == 0, return_indices=True); I = I[iy, ix]
    I = np.clip(I.astype(np.float32) * 1.35 - 0.35 * cv2.GaussianBlur(I, (0, 0), 2.0).astype(np.float32), 0, 255)
    paint[v:v + h, u:u + w] = I[:min(h, SH - v)]
    L = cv2.cvtColor(I.astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32) / 255; b = g(L, 0.8) - g(L, 6)
    nx, ny = -cv2.Sobel(b, cv2.CV_32F, 1, 0), -cv2.Sobel(b, cv2.CV_32F, 0, 1); q = np.dstack([nx * .55, ny * .55, np.ones_like(nx)]); q /= np.linalg.norm(q, axis=2, keepdims=True)
    normal[v:v + h, u:u + w] = q[:min(h, SH - v)]
    hsv = cv2.cvtColor(I.astype(np.uint8), cv2.COLOR_RGB2HSV).astype(np.float32)
    steel = (1 - sm(-11, -4, X2)) * (1 - sm(60, 110, hsv[..., 1])) if name == 'head' else 1 - sm(-47.5, -46, Y2)              # (only the blade's steel and the spike shine)
    spec[v:v + h, u:u + w] = (0.12 + 0.55 * steel * np.clip(L * 1.3, 0.3, 1))[:min(h, SH - v)]


if __name__ == '__main__':
    paint, normal, spec = np.full((SH, SW, 3), 40, np.float32), np.dstack([np.zeros((SH, SW)), np.zeros((SH, SW)), np.ones((SH, SW))]), np.full((SH, SW), .1, np.float32)
    V, Tc, N, G = S.load_obj(WORK / 'staff.obj'); nif = WORK / 'staff_src.nif'; out = WORK / 'staff_round.nif'; keepz = {}
    subprocess.run([T / 'nifdrop', nif, out, 'M2:1', 'M3:2', 'M5:3'], check=True); first = True
    for name in PARTS:
        X, Y, pic, D, M = fields(name); d, H, WX, WY = sculpt(name, X, Y, pic, D, M); x, y, z, n, uv, tri = mesh(name, X, Y, d, H, WX, WY, M)
        sheet(paint, normal, spec, name, X, Y, pic, M, H); keepz[name] = H; keepz[name + '_M'] = M
        for s, tag in ((1, 'F'), (-1, 'B')):
            f = WORK / 'mesh.txt'; t = tri if s > 0 else tri[:, ::-1]
            f.write_text(''.join('v %.4f %.4f %.4f %.4f %.4f %.4f %.6f %.6f\n' % q for q in zip(x, y, z * s, n[:, 0], n[:, 1], n[:, 2] * s, uv[:, 0], uv[:, 1])) + ''.join('t %d %d %d\n' % tuple(q) for q in t))
            print(subprocess.run([T / 'nifaddmesh', out, out, 'M0:0', f'MH_{name}{tag}', f], check=True, capture_output=True, text=True).stdout.strip(), 'thick %.2f' % (z.max() * 2))
    subprocess.run([T / 'nifdrop', out, out, 'M0:0'], check=True)
    Image.fromarray(np.clip(paint, 0, 255).astype(np.uint8)).save(WORK / 'staff_d_round.png')
    Image.fromarray(np.dstack([(normal * .5 + .5) * 255, spec * 255]).clip(0, 255).astype(np.uint8), 'RGBA').save(WORK / 'staff_n_round.png')
    np.savez_compressed(WORK / 'round.npz', **keepz)
