"""(Noah, Dec 16, 23:10-23:19: "write me a prompt for a new center stone ... that matches the rest of the alter better also for the smaller
floating rune stones above the pillars" - his pictures references/eleven2/altar_heartstone.png and altar_runestone_1..6.png; backs his pick
"Same carving, mirrored")

Each stone cut on his picture's outline (rembg), its front his picture at full detail, the back the same picture seen through the stone
(so the carving reads mirrored from behind), the sides walls joining the two. The shape a rounded slab: thickest in the middle, easing to
the rim, the rock's lumps raised from the picture's light and the carved runes sunk as grooves (the normal map carries the fine detail).
His blue light taken out of the paint: the grooves painted dark stone and the light kept as a greyscale glow map, so the game (and the
preview) colours it - dark green while the altar is cursed, dark blue once freed.

    python3 tools/altarstones.py            -> build/altarstones/<name>.obj, <name>_d.png, <name>_n.png, <name>_g.png"""
import pathlib, subprocess, sys
import numpy as np
import cv2
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
REF = ROOT / 'references' / 'eleven2'
OUT = ROOT / 'build' / 'altarstones'
OUT.mkdir(parents=True, exist_ok=True)

# name, picture, height in game units, thickness at the middle (fraction of the width), texture height, grid cells down
STONES = [(f"runestone{i}", f"altar_runestone_{i}.png", 52.0, 0.42, 2048, 40) for i in range(1, 7)] + [('heartstone', 'altar_heartstone.png', 150.0, 0.40, 4096, 80)]


_SESSION = None
RIM = 0.5          # the rim's half-thickness (of the middle's): a real side wall, not a knife edge


def cutout(path):
    global _SESSION
    from rembg import remove, new_session
    if _SESSION is None: _SESSION = new_session('isnet-general-use')
    im = Image.open(path).convert('RGB')
    a = np.asarray(remove(im, session=_SESSION, post_process_mask=True))[..., 3]
    m = (a > 127).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    m = (lab == 1 + st[1:, 4].argmax()).astype(np.uint8)
    inv = 1 - m
    n2, lab2, st2, _ = cv2.connectedComponentsWithStats(inv)
    for i in range(1, n2):
        x, y, w, h, area = st2[i]
        if x > 0 and y > 0 and x + w < m.shape[1] and y + h < m.shape[0]: m[lab2 == i] = 1
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    return np.asarray(im), m


def hue_of(big, hue):
    r, g, b = big[..., 0], big[..., 1], big[..., 2]
    if hue == 'violet': return np.minimum(r * 1.1, b) - g
    if hue == 'red': return r - np.maximum(g, b) * 1.15
    if hue == 'green': return g - np.maximum(r, b)
    if hue == 'gold': return np.minimum(r, g * 1.25) - b * 1.2   # (Dec 17, batch B: gold and orange fire)
    return b - np.maximum(r, g)


def build(name, pic, height, thick, texh, cells, hue='blue', OUT=OUT, REF=REF, mask=None, glowcut=0.09, glowmode='hue', nscale=1.0,
          paint='hue', fxcut=None, clean=None, glowimg=None):
    """(Dec 17: also the trial pieces - tools/trialpieces.py: any hue of light, any picture, a mask given or cut)"""
    if mask is None: img, m = cutout(REF / pic)
    else: img, m = mask
    ys, xs = np.nonzero(m)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    pad = 6
    y0, x0 = max(0, y0 - pad), max(0, x0 - pad); y1, x1 = min(img.shape[0], y1 + pad), min(img.shape[1], x1 + pad)
    img, m = img[y0:y1, x0:x1], m[y0:y1, x0:x1]
    if glowimg is not None: glowimg = glowimg[y0:y1, x0:x1]
    h0, w0 = m.shape
    texw = int(round(texh * w0 / h0 / 4)) * 4
    big = cv2.resize(img, (texw, texh), interpolation=cv2.INTER_LANCZOS4).astype(np.float32) / 255
    # (a gentle unsharp so the upscale stays crisp)
    big = np.clip(big + 0.6 * (big - cv2.GaussianBlur(big, (0, 0), 1.6)), 0, 1)
    mb = cv2.resize(m.astype(np.float32), (texw, texh), interpolation=cv2.INTER_LINEAR)
    mb = (cv2.GaussianBlur(mb, (0, 0), 1.5) > 0.5).astype(np.uint8)

    # (round 2) the magic drawn round it (fire at a stone's foot, mist) taken out of the paint and out of the outline - it is particles now
    if fxcut is not None:
        hb = cv2.GaussianBlur(hue_of(big, hue), (0, 0), texh / 400)
        dtm = cv2.distanceTransform(mb, cv2.DIST_L2, 5)
        fxm = ((hb > fxcut) & (dtm < texh * 0.06)).astype(np.uint8)
        fxm = cv2.dilate(fxm, np.ones((9, 9), np.uint8))
        mb = (mb & (1 - cv2.morphologyEx(fxm, cv2.MORPH_OPEN, np.ones((15, 15), np.uint8)))).astype(np.uint8)
        n_m, lab_m, st_m, _ = cv2.connectedComponentsWithStats(mb)
        mb = (lab_m == 1 + st_m[1:, 4].argmax()).astype(np.uint8)
        b8 = (big * 255).astype(np.uint8)
        b8 = cv2.inpaint(b8, (fxm & mb).astype(np.uint8), 9, cv2.INPAINT_TELEA)
        big = b8.astype(np.float32) / 255
        inner_m = (mb > 0) & (fxm == 0)
        tint = np.median(big[inner_m], 0); tl = float(tint @ np.array([0.3, 0.59, 0.11]))
        grey = (big @ np.array([0.3, 0.59, 0.11], np.float32))[..., None] / max(tl, 1e-3) * tint
        wf = cv2.GaussianBlur(fxm.astype(np.float32), (0, 0), 6)[..., None]
        big = big * (1 - wf) + np.clip(grey, 0, 1) * wf
    # (Dec 17, 16:51: "it should be the clean stone and then the visual effects on top") the picture's drawn magic taken out of the
    # stone entirely: the outline made one smooth solid (wisps of flame and mist cut off), its foot cut level where the fire begins,
    # and every glowing or hazy texel near its edge and through its foot painted back as the stone round it
    if clean is not None:
        from scipy import ndimage as _nd
        m_orig = mb.copy()
        k = max(5, int(texh * clean.get('open', 0.03)) | 1)
        mb = cv2.morphologyEx(mb, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
        n_m, lab_m, st_m, _ = cv2.connectedComponentsWithStats(mb)
        mb = (lab_m == 1 + st_m[1:, 4].argmax()).astype(np.uint8)
        ys_, xs_ = np.nonzero(mb)
        if clean.get('foot'):   # (cut level a little above where the drawn fire licks up round the foot)
            cut = int(ys_.min() + (ys_.max() - ys_.min()) * (1 - clean['foot']))
            mb[cut:] = 0
        mb = ((cv2.GaussianBlur(mb.astype(np.float32), (0, 0), texh / 250) > 0.5) & (m_orig > 0)).astype(np.uint8)
        if clean.get('fill'):   # (a dark notch along its edge filled out to its hull, with the stone's own nearest texels)
            cs, _ = cv2.findContours(mb, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
            hull = cv2.convexHull(max(cs, key=cv2.contourArea))
            hm = np.zeros_like(mb); cv2.fillPoly(hm, [hull], 1)
            e = max(3, int(texh * clean['fill']))
            mb = np.maximum(mb, cv2.erode(hm, np.ones((e, e), np.uint8)))
        dtm = cv2.distanceTransform(mb, cv2.DIST_L2, 5)
        lum0 = big @ np.array([0.3, 0.59, 0.11], np.float32)
        band = texh * clean.get('band', 0.08)
        inner = (mb > 0) & (dtm > band)
        med, sd = np.median(lum0[inner]), lum0[inner].std()
        cast = hue_of(big, hue)
        # (how much of each texel near its edge is the drawn haze: its colour cast and its glare over the stone's own tone)
        hz = np.clip((cast - clean.get('cast', 0.04)) / 0.08, 0, 1) + np.clip((lum0 - (med + 1.0 * sd)) / (sd + 1e-3), 0, 1) \
            + np.clip(((med - clean.get('dark', 2.0) * sd) - lum0) / (sd + 1e-3), 0, 1)
        edgew = np.clip(1 - dtm / band, 0, 1) ** 0.7 * (mb > 0)
        if clean.get('foot'):
            ysm = np.nonzero(mb)[0]; yy_ = np.arange(texh)[:, None]
            edgew = np.maximum(edgew, np.clip((yy_ - (ysm.max() - (ysm.max() - ysm.min()) * 0.22)) / ((ysm.max() - ysm.min()) * 0.1), 0, 1) * (mb > 0))
        w = np.clip(cv2.GaussianBlur((np.clip(hz, 0, 1) * edgew).astype(np.float32), (0, 0), 3), 0, 1)[..., None]
        stone = np.median(big[inner], 0); tl = float(stone @ np.array([0.3, 0.59, 0.11]))
        lumc = np.clip(lum0, med - 1.2 * sd, med + 0.8 * sd)
        grey = np.clip(lumc[..., None] / max(tl, 1e-3) * stone, 0, 1)
        big = big * (1 - w) + grey * w
        # (beyond the outline (and in a filled notch): the stone's own nearest texel, so nothing of the backdrop is ever sampled)
        idx = _nd.distance_transform_edt((m_orig == 0) | (mb == 0), return_distances=False, return_indices=True)
        fillm = ((mb == 0) | (m_orig == 0))
        big = np.where(fillm[..., None], big[idx[0], idx[1]], big)
        clean_fx = (w[..., 0] > 0.3).astype(np.uint8)
    # his light out of the paint: how blue each texel is
    r, g, b = big[..., 0], big[..., 1], big[..., 2]
    blue = hue_of(big, hue)
    gl = np.clip((blue - glowcut) / 0.28, 0, 1)
    if glowmode == 'bright':   # (pale runes: lines brighter than the stone round them, with a cool cast)
        lum0 = 0.3 * r + 0.59 * g + 0.11 * b
        hp = lum0 - cv2.GaussianBlur(lum0, (0, 0), texh / 120)
        gl = np.clip((lum0 - glowcut) / 0.12, 0, 1) * np.clip((b - r + 0.02) / 0.06, 0, 1) * np.clip(hp / 0.05, 0, 1)
    keepm = cv2.morphologyEx((gl > 0.15).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n_, lab_, st_, _ = cv2.connectedComponentsWithStats(keepm)
    big_ = np.zeros(n_, bool); big_[1:] = st_[1:, 4] >= texh / 160
    gl = gl * cv2.dilate(big_[lab_].astype(np.uint8), np.ones((5, 5), np.uint8))
    gl = cv2.GaussianBlur(gl, (0, 0), 0.8) * mb
    gcol = None
    if glowimg is not None:   # (Dec 17, batch B: the picture is clean - the light comes from his original, aligned, in its own colours)
        gcol = cv2.resize(glowimg.astype(np.float32), (texw, texh), interpolation=cv2.INTER_LINEAR) * mb[..., None]
        gl = gcol.max(-1)
    if clean is not None:   # (no light left where the drawn haze was, nor in a band along its edge)
        gl = gl * (1 - cv2.GaussianBlur(clean_fx.astype(np.float32), (0, 0), 4)) * np.clip((cv2.distanceTransform(mb, cv2.DIST_L2, 5) - texh * 0.012) / (texh * 0.01), 0, 1)
    lum = (0.3 * r + 0.59 * g + 0.11 * b)
    # the grooves painted dark slate (as the stone deep in a cut); a faint cool tint kept at their lips
    groove = np.stack([lum * 0.35 + 0.05, lum * 0.35 + 0.05, lum * 0.37 + 0.06], -1)
    gd = cv2.GaussianBlur(np.clip(blue / 0.12, 0, 1), (0, 0), 1.0)[..., None]   # (any blue cast out of the paint, not only the bright light)
    if paint == 'glow': gd = cv2.GaussianBlur(np.clip(gl * 1.5, 0, 1), (0, 0), 1.2)[..., None] * 0.85
    if gcol is not None: gd = gd * 0.0     # (a clean picture's own paint is already right: its light only adds on top)
    diff = big * (1 - gd) + groove * gd
    # the glow map: the light's own strength (greyscale), so the game picks its colour
    glow = np.clip(gl * (0.55 + 0.6 * (b if hue == 'blue' else np.maximum(np.maximum(r, g), b))), 0, 1)
    if gcol is not None: glow = np.clip(gcol, 0, 1)

    # the height: a rounded slab (distance to the rim), the rock's lumps from the light, the grooves sunk
    dt = cv2.distanceTransform(mb, cv2.DIST_L2, 5)
    rim = texw * 0.22
    dome = np.sqrt(np.clip(dt / rim, 0, 1))
    lumb = cv2.GaussianBlur(lum, (0, 0), texh / 512)
    lumps = lumb - cv2.GaussianBlur(lumb, (0, 0), texh / 40)
    hgt = 0.55 + 0.45 * dome + lumps * 1.6 - cv2.GaussianBlur(gl, (0, 0), texh / 900) * 0.10
    hgt = cv2.GaussianBlur(hgt, (0, 0), 0.7) * mb

    # the normal map (DirectX: green down the sheet), from the height plus the fine grain of the picture
    fine = lum - cv2.GaussianBlur(lum, (0, 0), 3)
    units_per_tex = height / texh
    T = thick * (texw * units_per_tex) / 2          # half-thickness at the middle, in game units
    hz = (hgt * T + fine * 0.10 - cv2.GaussianBlur(gl, (0, 0), 2.0) * 0.5) * nscale
    gx = cv2.Sobel(hz, cv2.CV_32F, 1, 0, ksize=3) / (8 * units_per_tex)
    gy = cv2.Sobel(hz, cv2.CV_32F, 0, 1, ksize=3) / (8 * units_per_tex)
    n = np.stack([-gx, -gy, np.ones_like(gx)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    spec = np.clip(0.18 + (lum - 0.4) * 0.4 + gl * 0.2, 0.05, 0.5)
    nrm = np.concatenate([(n * 0.5 + 0.5), spec[..., None]], -1)

    # the texture's outside filled from its rim (no grey halo where the mesh edge samples)
    inv = (1 - mb).astype(np.uint8)
    diff8 = (np.clip(diff, 0, 1) * 255).astype(np.uint8)
    diff8 = cv2.inpaint(diff8, inv, 5, cv2.INPAINT_TELEA)
    Image.fromarray(diff8).save(OUT / f'{name}_d.png')
    Image.fromarray((nrm * 255).astype(np.uint8), 'RGBA').save(OUT / f'{name}_n.png')
    Image.fromarray((glow * 255).astype(np.uint8)).save(OUT / f'{name}_g.png')
    if glow.ndim == 3: glow = glow.max(-1)

    # the mesh: the outline traced smooth (its own contour, not grid steps), points inside it, triangulated; front and back, and a wall
    # round the rim joining them
    from scipy.spatial import Delaunay
    W = texw * units_per_tex
    step = texh / cells
    cs, _ = cv2.findContours(mb, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    c = max(cs, key=cv2.contourArea)[:, 0, :].astype(np.float32)
    c = cv2.GaussianBlur(c[None], (0, 0), sigmaX=0, sigmaY=0, ksize=(1, 1))[0] if False else c
    # resample the rim evenly at half the inner spacing, lightly smoothed
    seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([c, c[:1]]), axis=0), axis=1))]
    nr = max(24, int(seg[-1] / (step * 0.5)))
    at = np.linspace(0, seg[-1], nr, endpoint=False)
    cc = np.vstack([c, c[:1]])
    rim = np.stack([np.interp(at, seg, cc[:, 0]), np.interp(at, seg, cc[:, 1])], 1)
    for _ in range(3): rim = (np.roll(rim, 1, 0) + rim * 2 + np.roll(rim, -1, 0)) / 4
    inner = cv2.erode(mb, np.ones((3, 3), np.uint8), iterations=max(1, int(step * 0.6)))
    gy, gx = np.mgrid[step / 2:texh:step, step / 2:texw:step]
    gy = gy + (np.arange(gy.shape[1])[None] % 2) * step / 2 * 0     # (a plain grid inside)
    pts = np.stack([gx.ravel(), gy.ravel()], 1)
    pts = pts[inner[np.clip(pts[:, 1].astype(int), 0, texh - 1), np.clip(pts[:, 0].astype(int), 0, texw - 1)] > 0]
    allp = np.vstack([rim, pts])
    tri = Delaunay(allp).simplices
    cen = allp[tri].mean(1)
    keep = cv2.pointPolygonTest  # (centroid inside the traced rim)
    poly = rim.astype(np.float32).reshape(-1, 1, 2)
    tri = tri[np.array([cv2.pointPolygonTest(poly, (float(x), float(y)), False) >= 0 for x, y in cen])]
    hsm = cv2.GaussianBlur((0.55 + 0.45 * dome) * mb, (0, 0), step * 0.5)   # (the shape smooth; the rock's lumps live in the normal map)
    def depth(px, py):
        return max(0.18, float(hsm[min(texh - 1, max(0, int(py))), min(texw - 1, max(0, int(px)))])) * T
    nv = len(allp)
    V, UV, F = [], [], []
    for side in (0, 1):
        for k, (px, py) in enumerate(allp):
            d = RIM * T if k < nr else max(RIM * T, depth(px, py))
            V.append(((px / texw - 0.5) * W, -d if side == 0 else d, (1 - py / texh) * height))
            UV.append((px / texw, 1 - py / texh))
    # front faces toward -y: wind each triangle so its normal points out
    for a_, b_, c_ in tri:
        P0, P1, P2 = (np.array(V[i]) for i in (a_, b_, c_))
        n = np.cross(P1 - P0, P2 - P0)
        if n[1] > 0: b_, c_ = c_, b_
        F.append((a_, b_, c_)); F.append((a_ + nv, c_ + nv, b_ + nv))
    # the wall round the rim: its own vertices and its own texture strip - along the rim the stone's own rock (a clean patch of it,
    # tinted to the rim's colour there), and at the front and back edges blended into the face's own edge pixels, so nothing stretches
    perim = float(np.sum(np.linalg.norm(np.diff(np.vstack([rim, rim[:1]]), axis=0), axis=1)))     # in texels
    dens = 0.5                                                     # wall texels per face texel
    sw = int(min(4096, max(512, perim * dens)) // 4 * 4)
    sh = int(min(1024, max(64, 2 * RIM * T / units_per_tex * dens)) // 4 * 4)
    # a clean patch of rock (no glow, inside the outline) for the wall's middle
    P = int(min(texw, texh) * 0.22)
    best, bp = 1e9, (texw // 2 - P // 2, texh // 2 - P // 2)
    glb = cv2.blur(glow, (P, P)); mbb = cv2.blur(mb.astype(np.float32), (P, P))
    for yy in range(P // 2, texh - P // 2, max(8, P // 6)):
        for xx in range(P // 2, texw - P // 2, max(8, P // 6)):
            if mbb[yy, xx] > 0.999 and glb[yy, xx] < best: best, bp = glb[yy, xx], (xx - P // 2, yy - P // 2)
    patch = cv2.cvtColor(diff8, cv2.COLOR_RGB2BGR)[bp[1]:bp[1] + P, bp[0]:bp[0] + P].astype(np.float32) / 255
    patch = patch[..., ::-1]
    # (the heart stone is carved nearly all over: its sides take the rune stones' plain rock, the same stone)
    if name == 'heartstone' and (OUT / 'rock_patch.png').exists():
        patch = np.asarray(Image.open(OUT / 'rock_patch.png').convert('RGB'), np.float32) / 255
        patch = cv2.resize(patch, (P, P), interpolation=cv2.INTER_LANCZOS4)
    elif name == 'runestone1':
        Image.fromarray((patch * 255).astype(np.uint8)).save(OUT / 'rock_patch.png')
    tile = np.concatenate([np.concatenate([patch, patch[:, ::-1]], 1), np.concatenate([patch[::-1], patch[::-1, ::-1]], 1)], 0)  # mirror-tiled: seamless
    th, tw = tile.shape[:2]
    # the rim's colour all round (the face's edge pixels, a little inside), smoothed along it
    col_at = np.linspace(0, nr, sw, endpoint=False)
    rx = np.interp(col_at, np.arange(nr + 1), np.r_[rim[:, 0], rim[0, 0]])
    ry = np.interp(col_at, np.arange(nr + 1), np.r_[rim[:, 1], rim[0, 1]])
    cxy = np.array([texw / 2, texh / 2])
    inw = np.stack([cxy[0] - rx, cxy[1] - ry], 1); inw /= np.linalg.norm(inw, axis=1, keepdims=True) + 1e-6
    ex, ey = np.clip(rx + inw[:, 0] * 4, 0, texw - 1).astype(int), np.clip(ry + inw[:, 1] * 4, 0, texh - 1).astype(int)
    diff_f = diff8.astype(np.float32) / 255
    edge = diff_f[ey, ex]                                           # (sw, 3)
    edge_s = cv2.GaussianBlur(edge[None], (0, 0), sigmaX=sw / 60, sigmaY=0.1)[0]
    # the strip: the rock tile at the face's own texel scale, shifted to the rim's colour, blended to the exact edge pixels at both edges
    ys_, xs_ = np.mgrid[0:sh, 0:sw]
    # two samplings of the tile at different scales and offsets, mixed by a soft noise, so no repeat reads along the wall
    ra = tile[((ys_ / dens) % th).astype(int), ((xs_ / dens) % tw).astype(int)]
    rb = tile[((ys_ / dens * 0.71 + th * 0.37) % th).astype(int), ((xs_ / dens * 0.71 + tw * 0.53) % tw).astype(int)]
    nz = cv2.resize(np.random.default_rng(7).random((max(2, sh // 48), max(2, sw // 48))).astype(np.float32), (sw, sh), interpolation=cv2.INTER_CUBIC)
    nz = np.clip((nz - 0.5) * 2.2 + 0.5, 0, 1)[..., None]
    rock = ra * nz + rb * (1 - nz)
    rock = rock - tile.mean((0, 1)) + edge_s[None]
    r = (ys_ + 0.5) / sh
    wgt = (np.clip(r / 0.28, 0, 1) * np.clip((1 - r) / 0.28, 0, 1))[..., None]
    wgt = wgt * wgt * (3 - 2 * wgt)
    strip = np.clip(edge[None] * (1 - wgt) + rock * wgt, 0, 1)
    Image.fromarray((strip * 255).astype(np.uint8)).save(OUT / f'{name}_side_d.png')
    sl = strip.mean(-1).astype(np.float32)
    sx = cv2.Sobel(sl, cv2.CV_32F, 1, 0, ksize=3) / 8 * 3; sy = cv2.Sobel(sl, cv2.CV_32F, 0, 1, ksize=3) / 8 * 3
    sn = np.stack([-sx, -sy, np.ones_like(sx)], -1); sn /= np.linalg.norm(sn, axis=-1, keepdims=True)
    Image.fromarray((np.concatenate([sn * 0.5 + 0.5, np.full(sl.shape + (1,), 0.2)], -1) * 255).astype(np.uint8), 'RGBA').save(OUT / f'{name}_side_n.png')
    Image.fromarray(np.zeros((8, 8), np.uint8)).save(OUT / f'{name}_side_g.png')
    UVs = []
    w0 = len(V)
    for k in range(nr + 1):
        px, py = rim[k % nr]
        for side in (0, 1):
            d = RIM * T
            V.append(((px / texw - 0.5) * W, -d if side == 0 else d, (1 - py / texh) * height))
            UVs.append((k / nr, 1 - side))
    Fs = []
    for k in range(nr):
        a0, b0, a1, b1 = w0 + 2 * k, w0 + 2 * k + 1, w0 + 2 * k + 2, w0 + 2 * k + 3
        P0, P1, P2 = np.array(V[a0]), np.array(V[a1]), np.array(V[b0])
        n = np.cross(P1 - P0, P2 - P0)
        mid = (P0 + P1) / 2; out = np.array([mid[0], 0, mid[2] - height / 2])
        if np.dot(n, out) < 0: Fs.extend([(a0, b0, a1), (a1, b0, b1)])
        else: Fs.extend([(a0, a1, b0), (a1, b1, b0)])
    UV = UV + UVs
    with open(OUT / f'{name}.obj', 'w') as f:
        f.write(f'mtllib none\no {name}\n')
        for x, y, z in V: f.write(f'v {x:.3f} {y:.3f} {z:.3f}\n')
        for u, v in UV: f.write(f'vt {u:.5f} {v:.5f}\n')
        f.write(f'usemtl {name}\n')
        for a, b, c in F: f.write(f'f {a + 1}/{a + 1} {b + 1}/{b + 1} {c + 1}/{c + 1}\n')
        f.write(f'usemtl {name}_side\n')
        for a, b, c in Fs: f.write(f'f {a + 1}/{a + 1} {b + 1}/{b + 1} {c + 1}/{c + 1}\n')
    F = F + Fs
    print(name, f'{len(V)} verts {len(F)} tris  tex {texw}x{texh}  size {W:.1f} x {2 * T:.1f} x {height:.0f}')
    Image.fromarray(mb * 255).save(OUT / f'{name}_m.png')
    return dict(texw=texw, texh=texh, W=W, T=T, height=height, upt=units_per_tex, nr=nr, rim=rim, glow=glow, lum=lum, hgt=hgt)




# ---------------------------------------------------------------- into the game (Noah, Dec 17, 01:31: "Perfect that's done and approved")
FXOUT = ROOT / 'assets' / 'fx'
TOOLS = pathlib.Path('/home/claude/tools')


def game():
    """the seven stones as the game's models: shrine/heartstone.nif and shrine/runestone1..6.nif, each centred on its middle (the
    dressing sheet stands it there and src/Shops.cpp turns and bobs it), its face's glow map greyscale - the altar's colour (green
    cursed, blue freed) set on it at run time"""
    texdir = FXOUT / 'Textures' / 'CurseOfAlduin' / 'shrine'
    meshdir = FXOUT / 'Meshes' / 'CurseOfAlduin' / 'shrine'
    texdir.mkdir(parents=True, exist_ok=True); meshdir.mkdir(parents=True, exist_ok=True)
    work = ROOT / 'build' / 'altarstones' / 'game'; work.mkdir(parents=True, exist_ok=True)
    def dds(src, name, alpha=False, size=None):
        im = Image.open(src).convert('RGBA' if alpha else 'RGB')
        if size and max(im.size) > size:
            k = size / max(im.size); im = im.resize((max(4, int(im.width * k) // 4 * 4), max(4, int(im.height * k) // 4 * 4)), Image.LANCZOS)
        im.save(texdir / name, pixel_format='DXT5' if alpha else 'DXT1')
        return 'CurseOfAlduin\\shrine\\' + name
    for name, _, height, *_ in STONES:
        cap = 4096 if name == 'heartstone' else 2048
        d, n, g = dds(OUT / f'{name}_d.png', f'{name}_d.dds', size=cap), dds(OUT / f'{name}_n.png', f'{name}_n.dds', True, cap), dds(OUT / f'{name}_g.png', f'{name}_g.dds', size=cap)
        lines = [f'in {OUT / (name + ".obj")}', f'out {meshdir / (name + ".nif")}', 'scale 1', 'ground 0',
                 f'mat {name} diffuse={d} normal={n} glow={g} emit=0.16,0.80,0.26 emitmult=1.0 spec=0.25 gloss=28']
        if name != 'heartstone':   # (the heart stone a closed solid since Dec 17 - heart_solid(): no side wall)
            sd, sn = dds(OUT / f'{name}_side_d.png', f'{name}_side_d.dds', size=cap), dds(OUT / f'{name}_side_n.png', f'{name}_side_n.dds', True, cap)
            lines.append(f'mat {name}_side diffuse={sd} normal={sn} spec=0.2 gloss=24')
        jf = work / f'{name}.job'; jf.write_text('\n'.join(lines) + '\n')
        r = subprocess.run([str(TOOLS / 'modelconv'), str(jf)], capture_output=True, text=True)
        print(name, '|', (r.stdout.strip() or r.stderr.strip())[-200:])
        if r.returncode: raise SystemExit('modelconv failed: ' + name)
        if name == 'heartstone':   # (a solid in it, as the old stone had: nobody walks through the heart)
            subprocess.run([str(TOOLS / 'nifcollide'), str(meshdir / 'heartstone.nif'), str(meshdir / 'heartstone.nif'), '-30', '-18', '-72', '30', '18', '72'], check=True, capture_output=True)


if __name__ == '__main__':
    if sys.argv[1:] == ['game']:
        game()
    elif sys.argv[1:] == ['heart']:
        heart_solid()
    else:
        only = sys.argv[1:]
        for s in STONES:
            if not only or s[0] in only: build(*s)


def heart_solid():
    """(Dec 17, his game: "the center stone ... in-between the two faces are too thick, and it looks like the textures are smeared a
    little bit. They need to be 4K") the heart stone as one closed solid the batch-B way (tools/eggrelief.py): its carved face in front,
    mirrored behind, the two meeting at its outline in a rounded edge - no side wall, no stretched band; its face's carving raised from
    the picture's depth; the 4K paint and greyscale light of the approved build kept"""
    import eggrelief as ER, depthmap as D
    img, m = cutout(REF / 'altar_heartstone.png')
    ys, xs = np.nonzero(m); pad = 6
    y0, x0 = max(0, ys.min() - pad), max(0, xs.min() - pad); y1, x1 = min(img.shape[0], ys.max() + 1 + pad), min(img.shape[1], xs.max() + 1 + pad)
    d = np.asarray(Image.open(OUT / 'heartstone_d.png').convert('RGB'))
    g = np.asarray(Image.open(OUT / 'heartstone_g.png').convert('L')).astype(np.float32) / 255
    mm = cv2.resize(m[y0:y1, x0:x1].astype(np.float32), (d.shape[1], d.shape[0]), interpolation=cv2.INTER_LINEAR)
    mm = (cv2.GaussianBlur(mm, (0, 0), 2) > 0.5).astype(np.uint8)
    small = cv2.resize(d, (d.shape[1] // 3, d.shape[0] // 3), interpolation=cv2.INTER_AREA)
    dp = cv2.resize(D.depth(small, tile=644).astype(np.float32), (d.shape[1], d.shape[0]), interpolation=cv2.INTER_CUBIC)
    ER.OUT = OUT
    ER.build('heartstone', d, mm, dp, np.dstack([g, g, g]), 150.0, texh=4096, profile='round', kz=0.22, detail=0.025, pad=4)
    Image.open(OUT / 'heartstone_g.png').convert('L').save(OUT / 'heartstone_g.png')   # (greyscale: the altar picks its colour)
