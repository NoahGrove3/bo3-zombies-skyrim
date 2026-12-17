"""(Noah, Dec 16, 23:10-23:19: "write me a prompt for a new center stone ... that matches the rest of the alter better also for the smaller
floating rune stones above the pillars" - his pictures references/eleven2/altar_heartstone.png and altar_runestone_1..6.png; backs his pick
"Same carving, mirrored")

Each stone cut on his picture's outline (rembg), its front his picture at full detail, the back the same picture seen through the stone
(so the carving reads mirrored from behind), the sides walls joining the two. The shape a rounded slab: thickest in the middle, easing to
the rim, the rock's lumps raised from the picture's light and the carved runes sunk as grooves (the normal map carries the fine detail).
His blue light taken out of the paint: the grooves painted dark stone and the light kept as a greyscale glow map, so the game (and the
preview) colours it - dark green while the altar is cursed, dark blue once freed.

    python3 tools/altarstones.py            -> build/altarstones/<name>.obj, <name>_d.png, <name>_n.png, <name>_g.png"""
import pathlib, sys
import numpy as np
import cv2
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
REF = ROOT / 'references' / 'eleven2'
OUT = ROOT / 'build' / 'altarstones'
OUT.mkdir(parents=True, exist_ok=True)

# name, picture, height in game units, thickness at the middle (fraction of the width), texture height, grid cells down
STONES = [('heartstone', 'altar_heartstone.png', 181.0, 0.40, 4096, 120)] + \
         [(f"runestone{i}", f"altar_runestone_{i}.png", 52.0, 0.42, 2048, 40) for i in range(1, 7)]


_SESSION = None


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


def build(name, pic, height, thick, texh, cells):
    img, m = cutout(REF / pic)
    ys, xs = np.nonzero(m)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    pad = 6
    y0, x0 = max(0, y0 - pad), max(0, x0 - pad); y1, x1 = min(img.shape[0], y1 + pad), min(img.shape[1], x1 + pad)
    img, m = img[y0:y1, x0:x1], m[y0:y1, x0:x1]
    h0, w0 = m.shape
    texw = int(round(texh * w0 / h0 / 4)) * 4
    big = cv2.resize(img, (texw, texh), interpolation=cv2.INTER_LANCZOS4).astype(np.float32) / 255
    # (a gentle unsharp so the upscale stays crisp)
    big = np.clip(big + 0.6 * (big - cv2.GaussianBlur(big, (0, 0), 1.6)), 0, 1)
    mb = cv2.resize(m.astype(np.float32), (texw, texh), interpolation=cv2.INTER_LINEAR)
    mb = (cv2.GaussianBlur(mb, (0, 0), 1.5) > 0.5).astype(np.uint8)

    # his light out of the paint: how blue each texel is
    r, g, b = big[..., 0], big[..., 1], big[..., 2]
    blue = b - np.maximum(r, g)
    gl = np.clip((blue - 0.09) / 0.28, 0, 1)
    keepm = cv2.morphologyEx((gl > 0.15).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n_, lab_, st_, _ = cv2.connectedComponentsWithStats(keepm)
    big_ = np.zeros(n_, bool); big_[1:] = st_[1:, 4] >= texh / 160
    gl = gl * cv2.dilate(big_[lab_].astype(np.uint8), np.ones((5, 5), np.uint8))
    gl = cv2.GaussianBlur(gl, (0, 0), 0.8) * mb
    lum = (0.3 * r + 0.59 * g + 0.11 * b)
    # the grooves painted dark slate (as the stone deep in a cut); a faint cool tint kept at their lips
    groove = np.stack([lum * 0.35 + 0.05, lum * 0.35 + 0.05, lum * 0.37 + 0.06], -1)
    gd = cv2.GaussianBlur(np.clip(blue / 0.12, 0, 1), (0, 0), 1.0)[..., None]   # (any blue cast out of the paint, not only the bright light)
    diff = big * (1 - gd) + groove * gd
    # the glow map: the light's own strength (greyscale), so the game picks its colour
    glow = np.clip(gl * (0.55 + 0.6 * b), 0, 1)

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
    hz = hgt * T + fine * 0.10 - cv2.GaussianBlur(gl, (0, 0), 2.0) * 0.5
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
            d = 0.18 * T if k < nr else depth(px, py)
            V.append(((px / texw - 0.5) * W, -d if side == 0 else d, (1 - py / texh) * height))
            UV.append((px / texw, 1 - py / texh))
    # front faces toward -y: wind each triangle so its normal points out
    for a_, b_, c_ in tri:
        P0, P1, P2 = (np.array(V[i]) for i in (a_, b_, c_))
        n = np.cross(P1 - P0, P2 - P0)
        if n[1] > 0: b_, c_ = c_, b_
        F.append((a_, b_, c_)); F.append((a_ + nv, c_ + nv, b_ + nv))
    # the wall round the rim (rim points are 0..nr-1 in order)
    sgn = 1 if cv2.contourArea(rim.astype(np.float32)) > 0 else -1
    for k in range(nr):
        k2 = (k + 1) % nr
        a0, a1, b0, b1 = k, k2, k + nv, k2 + nv
        P0, P1, P2 = np.array(V[a0]), np.array(V[a1]), np.array(V[b0])
        n = np.cross(P1 - P0, P2 - P0)
        mid = (P0 + P1) / 2; out = np.array([mid[0], 0, mid[2] - height / 2])
        if np.dot(n, out) < 0: F.extend([(a0, b0, a1), (a1, b0, b1)])
        else: F.extend([(a0, a1, b0), (a1, b1, b0)])
    with open(OUT / f'{name}.obj', 'w') as f:
        f.write(f'mtllib none\no {name}\n')
        for x, y, z in V: f.write(f'v {x:.3f} {y:.3f} {z:.3f}\n')
        for u, v in UV: f.write(f'vt {u:.5f} {v:.5f}\n')
        f.write(f'usemtl {name}\n')
        for a, b, c in F: f.write(f'f {a + 1}/{a + 1} {b + 1}/{b + 1} {c + 1}/{c + 1}\n')
    print(name, f'{len(V)} verts {len(F)} tris  tex {texw}x{texh}  size {W:.1f} x {2 * T:.1f} x {height:.0f}')


if __name__ == '__main__':
    only = sys.argv[1:]
    for s in STONES:
        if not only or s[0] in only: build(*s)
