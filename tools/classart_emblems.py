"""(Noah, Dec 18: "Class picture touch-ups" - the Alchemist's picture carried Skyrim's dragon emblem on her shoulder plate and on two
banners) each emblem taken out and our own winged dragon - the Echo Altar heart stone's, as on the Ward-Shield - laid in its place in
the emblem's own colour, at 2x (the size the class card ships at).
    python3 tools/classart_emblems.py   -> assets/ui/class_alchemist.jpg (+ /tmp/ae/before_after.png)"""
import pathlib, cv2, numpy as np
ROOT = pathlib.Path(__file__).resolve().parent.parent
S = 2
src0 = cv2.imread(str(ROOT / 'references/classart/alchemist.png'))
# (Dec 20: from the upscale every UI picture now has - tools/upscale_ui.py: the network's 4x with the original's fine detail laid back on)
import sys; sys.path.insert(0, str(ROOT / 'tools')); import upscale_ui
up = upscale_ui.hybrid(str(ROOT / 'references/classart/alchemist.png'), upscale_ui.up(str(ROOT / 'references/classart/alchemist.png'), 'class_alchemist'), src0.shape[1] * S, src0.shape[0] * S).astype(np.float32)
hs = cv2.imread(str(ROOT / 'references/eleven2/altar_heartstone.png')).astype(np.float32)

# our dragon's mask off the heart stone (as tools/shielddragon.py)
cx, cy, R = 635, 372, 93
yy, xx = np.mgrid[0:hs.shape[0], 0:hs.shape[1]]
blv = cv2.GaussianBlur(np.clip((hs[..., 0] - hs[..., 2] - 18) / 30.0, 0, 1), (0, 0), 1.2)
bl = ((blv > 0.5) & ((np.hypot(xx - cx, yy - cy) < R) | ((np.abs(xx - cx - 3) < 16) & (yy > cy) & (yy < cy + 122)))).astype(np.uint8)
bl = cv2.morphologyEx(bl, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
n, lab, st, _ = cv2.connectedComponentsWithStats(bl); big = 1 + st[1:, 4].argmax()
keep = np.isin(lab, [big] + [i for i in range(1, n) if st[i, 4] > 120 and np.hypot(st[i, 0] + st[i, 2] / 2 - cx, st[i, 1] + st[i, 3] / 2 - cy) < R * 0.75])
dm = keep.astype(np.uint8)
n2, lab2, st2, _ = cv2.connectedComponentsWithStats(1 - dm)
for i in range(1, n2):
    if st2[i, 4] < 60: dm[lab2 == i] = 1
ys, xs = np.nonzero(dm)
DRAGON = dm[ys.min():ys.max() + 1, xs.min():xs.max() + 1].astype(np.float32)
SHADE = hs[ys.min():ys.max() + 1, xs.min():xs.max() + 1, 0] / 255.0

# the three emblems (x0, y0, x1, y1 in the 1280 x 720 picture) and how each is made: 'metal' raised on the plate, 'cloth' woven pale
REGIONS = [((444, 262, 490, 314), "metal"), ((917, 155, 947, 209), "cloth"), ((1225, 116, 1266, 185), "cloth")]
out = up.copy()
before = up.copy()
for (x0, y0, x1, y1), kind in REGIONS:
    X0, Y0, X1, Y1 = x0 * S, y0 * S, x1 * S, y1 * S
    pad = 10 * S
    a, b = max(0, X0 - pad), max(0, Y0 - pad)
    reg = out[b:Y1 + pad, a:X1 + pad]
    lum = reg.mean(2); bg = cv2.GaussianBlur(lum, (0, 0), 6 * S)
    box = np.zeros(lum.shape, np.uint8)
    w, h = X1 - X0, Y1 - Y0; mx, my = X0 - a + w / 2, Y0 - b + h / 2
    box[Y0 - b:Y1 - b, X0 - a:X1 - a] = 1
    logo = ((lum - bg > 6) & (box > 0)).astype(np.uint8)
    logo = cv2.morphologyEx(logo, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    col = np.percentile(reg[logo > 0], 70, axis=0) if logo.sum() > 20 else np.array([180, 180, 190.0])
    hole = cv2.dilate(logo, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (4 * S, 4 * S)))
    if kind == 'cloth':
        hole = cv2.dilate(box, np.ones((3 * S, 3 * S), np.uint8))   # (the whole emblem: the cloth refilled from above and below, its folds kept)
        fill = reg.copy()
        for x in range(reg.shape[1]):
            r = np.nonzero(hole[:, x])[0]
            if not len(r): continue
            t0, t1 = max(0, r.min() - 1), min(reg.shape[0] - 1, r.max() + 1)
            for yv in r:
                f = (yv - t0) / max(1, t1 - t0)
                fill[yv, x] = reg[t0, x] * (1 - f) + reg[t1, x] * f
        fill = np.where(hole[..., None] > 0, cv2.GaussianBlur(fill, (0, 0), 1.2), fill)
    else:
        fill = cv2.inpaint(np.clip(reg, 0, 255).astype(np.uint8), hole, 6 * S, cv2.INPAINT_NS).astype(np.float32)
        fill = np.where(hole[..., None] > 0, cv2.GaussianBlur(fill, (0, 0), 2.0 * S), fill)
    # its own grain back over the filled hole
    rng = np.random.default_rng(x0)
    sd = float(np.std((reg - cv2.GaussianBlur(reg, (0, 0), 3)).mean(2)[hole == 0])) if (hole == 0).any() else 4
    nz = cv2.GaussianBlur(rng.standard_normal(lum.shape).astype(np.float32), (0, 0), 0.9)
    nz = nz / max(1e-3, nz.std()) * sd * (0.35 if kind == 'metal' else 0.0)
    hb = cv2.GaussianBlur(hole.astype(np.float32), (0, 0), 2)[..., None]
    fill = fill + nz[..., None] * hb
    # our dragon, as tall as the emblem was (a little smaller: it has no diamond round it)
    th = int(h * (0.80 if kind == 'metal' else 0.70)); tw = int(DRAGON.shape[1] * th / DRAGON.shape[0])
    cm = cv2.resize(cv2.GaussianBlur(DRAGON, (0, 0), 0.8), (tw, th), interpolation=cv2.INTER_AREA)
    cm = np.clip((cm - 0.5) * 2.2 + 0.5, 0, 1)
    sh = cv2.resize(SHADE, (tw, th), interpolation=cv2.INTER_AREA)
    A = np.zeros(lum.shape, np.float32); Sh = np.zeros(lum.shape, np.float32)
    oy, ox = int(my - th / 2), int(mx - tw / 2)
    A[oy:oy + th, ox:ox + tw] = cm; Sh[oy:oy + th, ox:ox + tw] = sh
    shn = np.clip(cv2.GaussianBlur(Sh, (0, 0), 1.5 * S) / max(1e-3, np.percentile(Sh[A > 0.5], 90)), 0, 1.2)
    if kind == 'metal':
        # raised metal: lit on its upper-left edge, shadowed below-right, the plate's own tone under it
        e = cv2.GaussianBlur(A, (0, 0), 0.8 * S)
        light = np.clip(e - np.roll(np.roll(e, S, 0), S, 1), 0, 1)
        dark = np.clip(np.roll(np.roll(e, -S, 0), -S, 1) - e, 0, 1)
        c = col[None, None, :] * (0.78 + 0.22 * shn)[..., None]
        res = fill * (1 - A[..., None]) + c * A[..., None]
        res = res + light[..., None] * 70 - dark[..., None] * 0.5 * res
    else:
        # woven into the cloth: the banner's own folds kept running through it
        fold = (cv2.GaussianBlur(fill, (0, 0), 2.5 * S).mean(2) / max(1.0, np.median(fill.mean(2))))[..., None]
        c = col[None, None, :] * np.clip(fold, 0.7, 1.2) * (0.85 + 0.15 * shn)[..., None]
        res = fill * (1 - A[..., None]) + c * A[..., None]
    out[b:Y1 + pad, a:X1 + pad] = res
out = np.clip(out, 0, 255).astype(np.uint8)
cv2.imwrite(str(ROOT / 'assets/ui/class_alchemist.jpg'), out, [cv2.IMWRITE_JPEG_QUALITY, 94])
pathlib.Path('/tmp/ae').mkdir(exist_ok=True)
tiles = []
for (x0, y0, x1, y1), _ in REGIONS:
    s = lambda im: cv2.resize(im[(y0 - 12) * S:(y1 + 12) * S, (x0 - 12) * S:(x1 + 12) * S], None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)
    t = np.hstack([s(np.clip(before, 0, 255).astype(np.uint8)), s(out)])
    tiles.append(cv2.copyMakeBorder(t, 0, 600 - t.shape[0], 0, 0, cv2.BORDER_CONSTANT, value=(12, 10, 10)) if t.shape[0] < 600 else t[:600])
W = max(t.shape[1] for t in tiles)
cv2.imwrite('/tmp/ae/before_after.png', np.vstack([cv2.copyMakeBorder(t, 0, 0, 0, W - t.shape[1], cv2.BORDER_CONSTANT, value=(12, 10, 10)) for t in tiles]))
