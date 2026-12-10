"""(Dec 8, Noah's pick: "Reference outline, Skyrim metal") a weapon cut as ONE continuous piece on his reference picture's exact
outline - head, blade and handle flowing together - with clean edges: a rounded body, the blade a thin wedge to one sharp edge,
the picture's designs raised on it; covered in the picture's colours sharpened with Skyrim's own metal and glass grain, and real
Skyrim skulls set into it (tools/kitbash.py). Drawn by tools/turntable.py for his approval before anything goes in game.

    python3 tools/outlineweapon.py sickle <picture.png> <out.npz>
"""
import sys, pathlib
import numpy as np, cv2
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import kitbash

ROOT = pathlib.Path(__file__).resolve().parent.parent
VAN = ROOT / 'build' / 'vanilla' / 'textures'
OUT = ROOT / 'build' / 'outline'

# key: (length in units, the grip's height from the foot (of the length), skulls [(picture x, y, width in picture pixels)],
#       body half-thickness, blade half-thickness, metal grain, glass grain)
W = {
     # (Noah, Dec 9, 15:40: "Use this model for the sickle. Make it 99% identical. including all the detail and engravings, the wear
     # on the blade, and the skulls.") his ElevenLabs picture (references/sickle_eleven.png), upscaled 4x (build/flaskref/up/sickle.png,
     # its crop x 0..1280, y 20..660) and turned so the handle hangs down; its own colours as they are (no grain over them), its three
     # skulls raised as domes, its engravings raised from the picture's own light
     'sickle': dict(length=52.0, foot=-11.5, skulls=[], body=1.45, blade=0.8, metal=None, glass=None, black=True, rot=-1,
                    src='build/flaskref/up/sickle.png', src_crop=(0, 20), src_scale=2.0,
                    domes=[(663, 205, 34, 2.2), (622, 243, 21, 1.5), (712, 238, 21, 1.5)], relief=0.32,
                    smooth=3.0, sdf_blur=2.5, geo_relief=0.0, grip=(785, 1262),   # (Dec 9: "too rough", "the handle looks broken and really sharp and pointy" - his picks "Smooth shape, detail in texture", "Round grip")
                    clean_edge={}, drips=[]),   # (Dec 9, 18:40: "Remove the dripping from the blade please it's not falling the right way and looks wrong")
     'sickle_dec8': dict(length=64.0, foot=-27.0, skulls=[(660, 178, 47), (647, 367, 32)], body=1.45, blade=0.8,
                    metal='weapons/daedric/daedricaxe.dds', glass='weapons/glass/glassgreatsword.dds')}
UP = 2          # the picture worked at twice its size (smoother outline)
STEP = 4        # the mesh's grid, in worked pixels


def rm1(img, xs, ys):
    """cv2.remap of a list of points, in pieces (it takes at most 32,767 at once)"""
    xs = np.asarray(xs, np.float32); ys = np.asarray(ys, np.float32); out = np.empty(len(xs), np.float32)
    for i in range(0, len(xs), 30000):
        out[i:i + 30000] = cv2.remap(np.asarray(img, np.float32), xs[None, i:i + 30000], ys[None, i:i + 30000], cv2.INTER_LINEAR)[0]
    return out


def grain(rel, size, crop=(700, 700, 512)):
    """a Skyrim texture's fine grain alone (its detail over its own blur), tiled to size: multiplies our colours"""
    from PIL import Image
    t = np.asarray(Image.open(VAN / rel).convert('L'), np.float32)
    x, y, n = crop; t = t[y:y + n, x:x + n]
    g = t / (cv2.GaussianBlur(t, (0, 0), 9) + 1.0)
    g = np.concatenate([g, g[:, ::-1]], 1); g = np.concatenate([g, g[::-1]], 0)      # (mirrored: tiles without seams)
    reps = (size[0] // g.shape[0] + 1, size[1] // g.shape[1] + 1)
    return np.clip(np.tile(g, reps)[:size[0], :size[1]], 0.78, 1.22)


def clean_edge(mask, big, k=25, tip=(66, 93), zone=130, sig=9.0):
    """the picture's hanging acid drops cut off the blade's edge, and its point brought to one sharp tip (no drop on it)"""
    r, g, b = big[..., 0], big[..., 1], big[..., 2]
    gr = ((g > r * 1.35) & (g > b * 1.2) & (g > 55)).astype(np.uint8)
    near = cv2.dilate(gr, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31))) > 0
    op = cv2.morphologyEx(mask, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    H, W = mask.shape; yy, xx = np.mgrid[0:H, 0:W]
    d = np.hypot(xx - tip[0], yy - tip[1])
    sm = (cv2.GaussianBlur(mask.astype(np.float32), (0, 0), sig) > 0.5).astype(np.uint8)
    out = np.where(near, sm & op | sm & (cv2.GaussianBlur(op.astype(np.float32), (0, 0), sig) > 0.5), mask).astype(np.uint8)
    out[d < zone] = op[d < zone]
    ring = (op > 0) & (d >= zone - 12) & (d < zone)
    ys, xs = np.where(ring)
    if len(xs):
        a = np.arctan2(ys - tip[1], xs - tip[0]); i, j = a.argmin(), a.argmax()
        tri = np.array([[tip[0], tip[1]], [xs[i], ys[i]], [xs[j], ys[j]]], np.int32)
        cv2.fillPoly(out, [tri], 1)
    n, lab, st, _ = cv2.connectedComponentsWithStats(out); out = (lab == 1 + st[1:, 4].argmax()).astype(np.uint8)
    return out


def build(key, picture, out):
    w = W[key]
    if w.get('src'):   # (the picture at 2x its own pixels, from its 4x upscale; turned so the handle hangs down)
        src = cv2.imread(str(ROOT / w['src']))[..., ::-1]
        big = cv2.resize(src, None, fx=w['src_scale'] / 4, fy=w['src_scale'] / 4, interpolation=cv2.INTER_AREA)
        big = np.ascontiguousarray(np.rot90(big, w['rot'])).astype(np.float32)
    else:
        pic = cv2.imread(str(picture))[..., ::-1]
        big = cv2.resize(pic, None, fx=UP, fy=UP, interpolation=cv2.INTER_CUBIC).astype(np.float32)
    if w.get('black'):   # (on black: the weapon where the picture has any light; the dark seams in it closed, its small dark gaps filled)
        mask = (cv2.GaussianBlur(big.max(2), (0, 0), 1.2) > 18).astype(np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
        n_, lab_, st_, _ = cv2.connectedComponentsWithStats(1 - mask)
        for i in range(1, n_):
            if st_[i, 4] < 3000 and st_[i, 0] > 0 and st_[i, 1] > 0: mask[lab_ == i] = 1
    else: mask = (cv2.GaussianBlur(big.min(2), (0, 0), 1.2) < 205).astype(np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(mask); mask = (lab == 1 + st[1:, 4].argmax()).astype(np.uint8)
    if w.get('smooth'):   # (Noah, Dec 9: "it looks too rough. I need it to look smoother") the outline itself smoothed: no teeth or spikes
        mask = (cv2.GaussianBlur(mask.astype(np.float32), (0, 0), w['smooth']) > 0.5).astype(np.uint8)
        n, lab, st, _ = cv2.connectedComponentsWithStats(mask); mask = (lab == 1 + st[1:, 4].argmax()).astype(np.uint8)
    if w.get('clean_edge') is not None:   # (Noah, Dec 9, 19:47: "make the sickle blade a clean and sharp blade without the droplet parts on the model")
        mask = clean_edge(mask, big, **w['clean_edge'])
    ys, xs = np.where(mask); x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    k = w['length'] / (y1 - y0)                                     # units per worked pixel
    cx = np.median(xs[ys > y0 + 0.7 * (y1 - y0)])                    # the handle's axis
    full = mask.copy()
    gcut = None
    if w.get('grip'):   # (his pick "Round grip": the handle turned round on a lathe below; the flat cut-out stops at the ferrule)
        gcut = int(round((w['grip'][0] - w['src_crop'][0]) * w['src_scale']))
        mask[gcut:, :] = 0
        n, lab, st, _ = cv2.connectedComponentsWithStats(mask); mask = (lab == 1 + st[1:, 4].argmax()).astype(np.uint8)
    sdf = cv2.distanceTransform(mask, cv2.DIST_L2, 5) - cv2.distanceTransform(1 - mask, cv2.DIST_L2, 5)
    sdf = cv2.GaussianBlur(sdf, (0, 0), w.get('sdf_blur', 1.0))
    # the blade: where the picture is green glass
    r, g, b = big[..., 0], big[..., 1], big[..., 2]
    green = ((g > r * 1.35) & (g > b * 1.2) & (g > 55) & (mask > 0)).astype(np.uint8)
    green = cv2.morphologyEx(green, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (41, 41)))
    n, lab, st, _ = cv2.connectedComponentsWithStats(green); green = (lab == 1 + st[1:, 4].argmax()).astype(np.float32)
    wb = cv2.GaussianBlur(green, (0, 0), 14) / np.maximum(cv2.GaussianBlur(mask.astype(np.float32), (0, 0), 14), 0.05)   # (whole to the very rim and point)
    wb = np.clip(wb, 0, 1)
    # the height of one face over the picture
    d = np.maximum(sdf, 0) * k
    Rc = w['body']; zc = Rc * np.sqrt(np.clip(1 - (1 - np.minimum(d, Rc) / Rc) ** 2, 0, 1))
    zb = w['blade'] * (1 - np.exp(-d / 1.1))
    lum = cv2.GaussianBlur(big.max(2), (0, 0), 1.6)
    hp = (cv2.GaussianBlur(lum, (0, 0), 2.0) - cv2.GaussianBlur(lum, (0, 0), 11)) / 22.0
    relief = np.clip(hp, -1, 1) * w.get('relief', 0.20) * np.clip((d - 0.25) / 0.8, 0, 1) * (1 - 0.75 * wb)
    geo = w.get('geo_relief', 1.0)    # (his pick "Smooth shape, detail in texture": the designs in the normal map only, the shape smooth)
    Z = zc * (1 - wb) + zb * wb + relief * geo
    if w.get('domes'):   # (the skulls raised: a dome under each, in the picture's own skull)
        H_, W_ = mask.shape
        gy_, gx_ = np.mgrid[0:H_, 0:W_].astype(np.float32)
        for sx, sy, sr, sh in w['domes']:
            qx, qy = sx - w['src_crop'][0], sy - w['src_crop'][1]
            sc_ = w['src_scale']
            if w['rot'] == -1: px_, py_ = (big.shape[1] - 1) - qy * sc_, qx * sc_       # (turned a quarter clockwise)
            else: px_, py_ = qy * sc_, (big.shape[0] - 1) - qx * sc_
            rr = np.hypot(gx_ - px_, gy_ - py_) / (sr * sc_)
            dome = sh * np.sqrt(np.clip(1 - rr ** 2, 0, 1)) * (mask > 0)
            Z = Z + dome * geo; relief = relief + dome * 0.12 * (1 - geo)
    # the mesh: a grid over the shape, its rim pulled exactly onto the outline
    H, Wd = mask.shape
    gy, gx = np.mgrid[max(0, y0 - 2 * STEP):min(H, y1 + 2 * STEP):STEP, max(0, x0 - 2 * STEP):min(Wd, x1 + 2 * STEP):STEP]
    s = sdf[gy, gx]
    inc = s > -STEP * 0.95
    gyy, gxx = np.gradient(sdf)
    px = gx.astype(np.float32).copy(); py = gy.astype(np.float32).copy()
    out_ = inc & (s < 0.6)
    for _ in range(3):                                              # (onto the zero line)
        sv = cv2.remap(sdf, px, py, cv2.INTER_LINEAR); ax = cv2.remap(gxx.astype(np.float32), px, py, cv2.INTER_LINEAR); ay = cv2.remap(gyy.astype(np.float32), px, py, cv2.INTER_LINEAR)
        l = np.maximum(np.hypot(ax, ay), 1e-3)
        px = np.where(out_, px - sv * ax / l, px); py = np.where(out_, py - sv * ay / l, py)
    zz = cv2.remap(Z.astype(np.float32), px, py, cv2.INTER_LINEAR); zz = np.where(out_, 0.0, zz)
    idx = -np.ones(inc.shape, int); idx[inc] = np.arange(inc.sum())
    q = inc[:-1, :-1] & inc[1:, :-1] & inc[:-1, 1:] & inc[1:, 1:] & (sdf[gy[:-1, :-1] + STEP // 2, gx[:-1, :-1] + STEP // 2] > -STEP * 0.35)
    a, b_, c, e = idx[:-1, :-1][q], idx[:-1, 1:][q], idx[1:, 1:][q], idx[1:, :-1][q]
    F = np.concatenate([np.stack([a, e, c], 1), np.stack([a, c, b_], 1)])
    # (the rim seen in the first turntable was saw-toothed: grid corners left standing inside the outline) every vertex on the
    # mesh's own open edge is pulled onto the outline and closed to the other face there
    E = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1)
    ue, cnt = np.unique(E, axis=0, return_counts=True); rim = np.unique(ue[cnt == 1])
    fx = px[inc].copy(); fy = py[inc].copy(); fz = zz[inc].copy()
    for _ in range(4):
        sv = rm1(sdf, fx[rim], fy[rim]); ax = rm1(gxx.astype(np.float32), fx[rim], fy[rim])
        ay = rm1(gyy.astype(np.float32), fx[rim], fy[rim]); l = np.maximum(np.hypot(ax, ay), 1e-3)
        fx[rim] -= sv * ax / l; fy[rim] -= sv * ay / l
    fz[rim] = 0.0
    X = (fx - cx) * k; Y = (y1 - fy) * k + w['foot']; Zv = fz
    pad = 8
    # (Noah, Dec 8, in game: "The models textures look stretched in between the faces of each side of the model") the picture
    # was laid straight through the body, so its rounded sides took a sliver of it pulled long. Each point now takes the picture
    # as far in from the outline as it lies ALONG the surface (the side's own arc), easing back to straight-through further in.
    dpx = np.maximum(rm1(sdf, fx, fy), 0); dU = dpx * k
    wbl = rm1(wb, fx, fy)
    arc_body = np.where(dU < Rc, Rc * np.arccos(np.clip(1 - dU / Rc, -1, 1)), dU + (np.pi / 2 - 1) * Rc * np.exp(-(dU - Rc) / (1.5 * Rc)))
    arc_blade = np.hypot(dU, w['blade'] * (1 - np.exp(-dU / 1.1)))
    extra = ((arc_body * (1 - wbl) + arc_blade * wbl) - dU) / k                 # (worked pixels further in)
    gxv = rm1(gxx.astype(np.float32), fx, fy); gyv = rm1(gyy.astype(np.float32), fx, fy)
    gl = np.maximum(np.hypot(gxv, gyv), 1e-3)
    tx = fx + gxv / gl * extra; ty = fy + gyv / gl * extra
    U = (tx - (x0 - pad)) / (x1 - x0 + 2 * pad); Vv = (ty - (y0 - pad)) / (y1 - y0 + 2 * pad)
    nv = len(X)
    V = np.concatenate([np.stack([X, Y, Zv], 1), np.stack([X, Y, -Zv], 1)])
    UV = np.concatenate([np.stack([U, Vv], 1)] * 2)
    F = np.concatenate([F, F[:, ::-1] + nv])
    part = kitbash.renormal(dict(V=V, UV=UV, F=F, N=np.zeros_like(V)))
    # (in game the rim sparkled in teeth seen edge-on) each face keeps its own rim vertices (their texture runs mirrored), but the
    # two share one outward normal there
    nr = part['N'][rim] + part['N'][rim + nv]; nr /= np.maximum(np.linalg.norm(nr, axis=1, keepdims=True), 1e-6)
    part['N'][rim] = nr; part['N'][rim + nv] = nr
    # the colours: the picture, its white surround filled from its own rim, sharpened with Skyrim's grain
    OUT.mkdir(parents=True, exist_ok=True)
    crop = big[y0 - pad:y1 + pad, x0 - pad:x1 + pad]; cm = mask[y0 - pad:y1 + pad, x0 - pad:x1 + pad]; cw = wb[y0 - pad:y1 + pad, x0 - pad:x1 + pad]
    inner = cv2.erode(cm, np.ones((11, 11), np.uint8))
    fill = cv2.inpaint(np.clip(crop, 0, 255).astype(np.uint8), (1 - inner).astype(np.uint8), 5, cv2.INPAINT_TELEA).astype(np.float32)
    TH = 4096 if w.get('src') else 2048; TW = int(round(TH * crop.shape[1] / crop.shape[0] / 4)) * 4
    col = cv2.resize(fill, (TW, TH), interpolation=cv2.INTER_LANCZOS4); wbt = cv2.resize(cw, (TW, TH))[..., None]
    if w.get('metal'):
        gm = grain(w['metal'], (TH, TW))[..., None]; gg = grain(w['glass'], (TH, TW), (900, 300, 256))[..., None]
        col = col * ((gm ** 0.9) * 0.8 * (1 - wbt) + (gg ** 0.5) * wbt)   # (his note: "Darker, near black")
    else: gm = np.ones((TH, TW, 1), np.float32)
    col = np.clip(col, 0, 255).astype(np.uint8)
    tex = OUT / f'{key}_d.png'; cv2.imwrite(str(tex), col[..., ::-1])
    part.update(tex=np.array([str(tex), '']), tint=(1.0, 1.0, 1.0), glow=0.0, name='Body')
    P = [part]
    for sx, sy, sw in w['skulls']:
        ux = (sx * UP - cx) * k; uy = (y1 - sy * UP) * k + w['foot']; sc = sw * UP * k / 12.4
        zf = float(cv2.remap(Z.astype(np.float32), np.float32([[sx * UP]]), np.float32([[sy * UP]]), cv2.INTER_LINEAR)[0, 0])
        P += kitbash.skull((ux, uy + 0.1 * sc * 12, zf - 0.075 * sc * 9), sc, (0.12, 0.15, 0.135))
    wbv = rm1(wb, fx, fy); dv = np.maximum(rm1(sdf, fx, fy), 0) * k
    # (in game the rim sparkled in white teeth: the body's whole rounded height was in the normal map too, a cliff at the outline)
    # the map carries only the fine designs; the body's shape is in its mesh
    hcrop = (relief * (mask > 0))[y0 - pad:y1 + pad, x0 - pad:x1 + pad]
    if gcut is not None:   # the round grip: its outline read row by row off the picture's handle, smoothed round, turned on a lathe
        import flasks as fl_
        rows = np.arange(gcut - 6, y1 + 1)
        cen, rad = [], []
        for wy in rows:
            c_ = np.nonzero(full[wy])[0]
            if len(c_) < 3: cen.append(np.nan); rad.append(0.0); continue
            cen.append((c_[0] + c_[-1]) / 2); rad.append((c_[-1] - c_[0]) / 2)
        cen = np.array(cen, float); rad = np.array(rad, float)
        ok = ~np.isnan(cen); cen[~ok] = np.interp(np.nonzero(~ok)[0], np.nonzero(ok)[0], cen[ok])
        from scipy.ndimage import median_filter, gaussian_filter1d; rad = gaussian_filter1d(median_filter(rad, 9), 4.0)
        cax = float(np.median(cen))
        Yv = (y1 - rows) * k + w['foot']
        pick = list(range(len(rows) - 1, -1, -3)) + ([0] if (len(rows) - 1) % 3 else [])   # (every third row: a vertex ring 0.1 units apart)
        prof = [(Yv[-1], 0.0)] + [(Yv[i], max(rad[i], 2.0) * k) for i in pick] + [(Yv[0] + 0.01, 0.0)]
        Vg, Ng, UVg, Fg = fl_.lathe(prof, 72)
        Vg = Vg + [(cax - cx) * k, 0, 0]
        UVg = np.stack([UVg[:, 0], (Yv[0] - Vg[:, 1]) / (Yv[0] - Yv[-1])], 1)
        # its texture: the picture's handle laid round it (each row its own width: the front as pictured, the back its mirror)
        TWg, THg = 1024, 2048
        th = np.linspace(0, 2 * np.pi, TWg, endpoint=False)
        ri = np.interp(np.linspace(0, len(rows) - 1, THg), np.arange(len(rows)), rad)
        ci = np.interp(np.linspace(0, len(rows) - 1, THg), np.arange(len(rows)), np.full(len(rows), cax))
        wyi = np.linspace(rows[0], rows[-1], THg)
        mx = (ci[:, None] + ri[:, None] * np.cos(th)[None, :]).astype(np.float32); my = np.repeat(wyi[:, None], TWg, 1).astype(np.float32)
        gtex = cv2.remap(np.clip(big, 0, 255).astype(np.float32), mx, my, cv2.INTER_LINEAR)
        gtex = np.clip(gtex, 0, 255).astype(np.uint8)
        gpath = OUT / f'{key}_grip_d.png'; cv2.imwrite(str(gpath), gtex[..., ::-1])
        lg = cv2.GaussianBlur(gtex.max(2).astype(np.float32), (0, 0), 1.4)
        ghp = (cv2.GaussianBlur(lg, (0, 0), 1.5) - cv2.GaussianBlur(lg, (0, 0), 9)) / 22.0
        P.append(dict(V=Vg, N=Ng, UV=UVg, F=np.asarray(Fg), tex=np.array([str(gpath), '']), tint=(1.0, 1.0, 1.0), glow=0.0, name='Grip',
                      gtex=gtex, gheight=np.clip(ghp, -1, 1) * 0.3))
    np.savez(out, n=len(P), **{f'{kk}{i}': np.array(p[kk]) for i, p in enumerate(P) for kk in ('V', 'N', 'UV', 'F')},
             **{f'tex{i}': np.array(p['tex'][:2]) for i, p in enumerate(P)}, **{f'tint{i}': np.array(p.get('tint', (1, 1, 1))) for i, p in enumerate(P)},
             **{f'glow{i}': np.array(p.get('glow', 0.0)) for i, p in enumerate(P)})
    print(key, len(V), 'vertices', len(F), 'triangles', np.round(V.min(0), 1), np.round(V.max(0), 1), 'texture', col.shape)
    def tf(ox, oy):   # (a point of the original picture to the model: X across, Y up, as the mesh)
        if w.get('src'):
            qx, qy = (ox - w['src_crop'][0]) * w['src_scale'], (oy - w['src_crop'][1]) * w['src_scale']
            wx, wy = ((big.shape[1] - 1) - qy, qx) if w['rot'] == -1 else (qy, (big.shape[0] - 1) - qx)
        else: wx, wy = ox * UP, oy * UP
        return (wx - cx) * k, (y1 - wy) * k + w['foot']
    return dict(tf=tf, P=P, col=col, wbt=wbt[..., 0], height=cv2.resize(hcrop.astype(np.float32), (TW, TH)), grain=gm[..., 0], X=X, Y=Y, Z=Zv, wb=wbv, d=dv, F0=F[:len(F) // 2], UV0=np.stack([U, Vv], 1))


def game(key, picture):
    """(his approval, Dec 8: "Approved, put it in game ... Looks very well done") the approved model as the game's: its colour,
    normal and shine maps, the blade's glow, the skulls in dark metal - and the acid as the blade's own surface (his pick "On the
    blade itself"): the blade's very triangles again, a hair above them, in flowing liquid acid, more of the blade each tier"""
    import shutil, tempfile
    import priestweapons as pw, gauntlet as g, acidlook2
    from throwdagger import Mesh, height_to_normal
    from PIL import Image
    B = build(key, picture, pathlib.Path(tempfile.gettempdir()) / f'{key}_outline.npz')
    g.TEXDIR = ROOT / 'assets' / 'fx' / 'Textures' / 'CurseOfAlduin' / 'ref'; g.TEXREL = 'CurseOfAlduin\\ref\\'
    pw.MESHDIR = ROOT / 'assets' / 'fx' / 'Meshes' / 'CurseOfAlduin' / 'ref'
    kit = lambda A: np.stack([A[:, 0], A[:, 2], A[:, 1]], 1)        # (the kit's frame: across, through, up)
    M = Mesh(); body = B['P'][0]
    # (in game the rim showed gaps like teeth: one shape holds 65,535 triangles at most, and the body's 78,004 were cut off) the
    # two faces are a shape each
    nv = len(body['V']) // 2; nf = len(body['F']) // 2
    # (Noah, Dec 8: "make it easy to use Skyrims effects") the green blade is a shape of its own, so the game can lay Skyrim's own
    # effect shaders on the blade alone (src/Gun.cpp SickleLook)
    isb = (np.r_[B['wb'], B['wb']][body['F']].mean(1) > 0.5)
    def group(name, mat, sel):
        F = body['F'][sel]; ids = np.unique(F); re = -np.ones(len(body['V']), int); re[ids] = np.arange(len(ids))
        M.add(name, mat, kit(body['V'][ids]), kit(body['N'][ids]), body['UV'][ids], re[F])
    front = np.arange(len(body['F'])) < nf
    group(f'{key}_front', 'm0', front & ~isb); group(f'{key}_back', 'm2', ~front & ~isb); group(f'{key}_blade', 'm3', isb)
    grip = None
    for i, sk in enumerate(B['P'][1:]):
        if sk.get('name') == 'Grip': grip = sk; M.add(f'{key}_grip', 'm4', kit(sk['V']), kit(sk['N']), sk['UV'], sk['F']); continue
        M.add(f'{key}_skull{i}', 'm1', kit(sk['V']), kit(sk['N']), sk['UV'], sk['F'])
    TH, TW = 2048, 1024
    rs = lambda A, i=cv2.INTER_AREA: cv2.resize(A, (TW, TH), interpolation=i)
    col = rs(B['col']).astype(np.float32); wbt = rs(B['wbt']); hgt = rs(B['height']); gr = rs(B['grain'])
    nrm = height_to_normal(hgt * 110 + (gr - 1) * 5 * (1 - wbt), 1.0)
    # (Dec 7: "the handle and designs shouldnt be shiny but the blade of the weapons should be shiny")
    spec = 30 + 225 * np.clip(wbt * 1.2, 0, 1) + 40 * (1 - wbt) * np.clip(col.mean(-1) / 90, 0, 1)
    D = g.save(col, f'{key}_0_d.dds'); Nn = g.save(np.dstack([nrm, np.clip(spec, 0, 255)]), f'{key}_0_n.dds', True)
    f = col / 255.0; bright = np.clip((f.max(-1) - f.min(-1) - 0.25) / 0.35, 0, 1) * np.clip((f.max(-1) - 0.25) / 0.3, 0, 1)
    G = g.save(col * bright[..., None], f'{key}_0_g.dds')
    mats = {'m0': f'diffuse={D} normal={Nn} spec=1.6 gloss=90 alpha=0 doublesided=0 glow={G} emit=0.15,1.0,0.3 emitmult=1.2'}
    # the skulls: Skyrim's own skull, its texture darkened to the head's metal (made on his PC from his game's files, not committed)
    sk = np.asarray(Image.open(VAN / 'actors/skeleton/skeleton.dds').convert('RGB').resize((1024, 1024)), np.float32)
    skn = np.asarray(Image.open(VAN / 'actors/skeleton/skeleton_n.dds').convert('RGBA').resize((1024, 1024)), np.float32)
    skn[..., 3] = 70
    SD = g.save(sk * [0.16, 0.20, 0.18], f'{key}_1_d.dds'); SN = g.save(skn, f'{key}_1_n.dds', True)
    mats['m1'] = f'diffuse={SD} normal={SN} spec=0.8 gloss=60 alpha=0 doublesided=0'
    mats['m2'] = mats['m0']; mats['m3'] = mats['m0']
    if grip is not None:   # (the round grip: the picture's handle laid round it; matte - "the handle ... shouldnt be shiny")
        gt = grip['gtex'].astype(np.float32); gn = height_to_normal(cv2.resize(grip['gheight'], (gt.shape[1], gt.shape[0])) * 110, 1.0)
        GD = g.save(gt, f'{key}_grip_d.dds'); GN = g.save(np.dstack([gn, np.full(gt.shape[:2], 40.0)]), f'{key}_grip_n.dds', True)
        mats['m4'] = f'diffuse={GD} normal={GN} spec=0.5 gloss=30 alpha=0 doublesided=0'
    for m in ('m0', 'm1', 'm2', 'm3', 'm4'): pw.ROUGH.pop(m, None)
    # (Dec 8, in game: Skyrim's effect shaders laid by the game reached the whole body - "attach to" places only their particles; the
    # membrane covers the actor) the tier layers are the blade's own triangles again, a hair above them, in Skyrim's own effect
    # textures: the enchantment glow (EnchGreenFXShader's own fill, Effects\EnchFlameProject01.dds) and the poison mist
    # (ChaurusPoisonFXShader's own fill, Effects\CloudTileFrostSmall.dds), flowing along the blade. The game shows each from its
    # tier (src/Gun.cpp SickleLook): they can never leave the blade's shape
    Vb = kit(body['V']); Nb = kit(body['N']); Fb = body['F'][isb]; used = np.unique(Fb)
    re_ = -np.ones(len(Vb), int); re_[used] = np.arange(len(used)); TT = re_[Fb]
    P = Vb[used]; Nv = Nb[used] / (np.linalg.norm(Nb[used], axis=1, keepdims=True) + 1e-9)
    span = float(np.ptp(P, axis=0).max())
    fx = pw.Fx()
    for nm, tex, col, off, sc, flow, uvk in (('glow', 'Effects\\EnchFlameProject01.dds', '0.25,1,0.3,1', 0.035, 1.25, 3.0, 2.0),
                                              ('mist', 'Effects\\CloudTileFrostSmall.dds', '0.3,0.85,0.25,1', 0.11, 0.55, 7.0, 1.2)):
        Q = P + Nv * off
        UV = np.stack([(Q[:, 0] + Q[:, 2]) / span * uvk, Q[:, 1] / span * uvk * 2.0], 1)
        fx.mesh(f'{key}_fx_{nm} tex={tex} color={col} scale={sc} blend=add vscroll={flow}', Q, Nv, UV, TT)
    # (Noah, Dec 9: the drips "Yes, and falling") the picture's acid drops hang modelled on the edge; from the drip points along it a
    # drop swells, lets go and falls away (a crisp green glass drop, 8 frames)
    if W[key].get('drips'):
        H_, W_ = 128, 128
        fr = []
        for i in range(8):
            t_ = i / 7.0
            yy, xx = np.mgrid[0:H_, 0:W_].astype(np.float32); cxp = W_ / 2
            r = 7 + 5 * min(1, t_ * 2.2)
            cy = 18 + (0 if t_ < 0.45 else (t_ - 0.45) ** 1.6 * 240)
            neck = (t_ < 0.5) * np.clip(1 - np.abs(xx - cxp) / (3 + 4 * (0.5 - t_)), 0, 1) * (yy < cy) * (yy > 4)
            dd = np.hypot((xx - cxp) / r, (yy - cy) / (r * (1.25 if t_ > 0.45 else 1.0)))
            body = np.clip((1 - dd) * 6, 0, 1)
            rim = np.exp(-((dd - 0.85) / 0.08) ** 2) * (dd < 1.05)
            hi = np.exp(-(((xx - cxp + r * 0.35) / 2.2) ** 2 + ((yy - cy + r * 0.4) / 2.6) ** 2))
            fade = 1.0 if t_ < 0.75 else (1 - (t_ - 0.75) / 0.25)
            a = np.clip(np.maximum(body * 0.45 + rim * 0.9 + hi, neck * 0.6), 0, 1) * fade
            fr.append(np.dstack([a * 120, a * 255, a * 60]))
        sheet = np.concatenate(fr, 1)
        DT = g.save(sheet, f'{key}_drip.dds')
        for i, (ox, oy, ph) in enumerate(W[key]['drips']):
            X_, Y_ = B['tf'](ox, oy)
            at = kit(np.array([[X_, Y_ - 2.4, 0.0]]))[0]
            fx.card(f'{key}_drip{i}', DT, at, 2.6, '0.6,1,0.3,1', 1.4, flip=(8, 1, 5, ph))
    pw.finish(M, key, mats, fx.L, 'WeaponAxe')
    MD = ROOT / 'assets' / 'fx' / 'Meshes' / 'CurseOfAlduin'
    shutil.copyfile(MD / 'ref' / f'{key}.nif', MD / 'classweap' / f'{key}.nif')     # (the file the game holds: src/Classes.cpp OurLook)
    # (Dec 8: the acid film and its drop are gone - "the dripping effect on the weapon tip doesn't look right"; the blade's look is
    # Skyrim's own effect shaders now, laid on the blade's shape by the game)


if __name__ == '__main__':
    if sys.argv[1] == 'game': game(sys.argv[2], sys.argv[3])
    else: build(sys.argv[1], sys.argv[2], sys.argv[3])
