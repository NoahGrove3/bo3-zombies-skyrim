"""(Dec 19) The nine city symbols of the main story egg, from his sheet references/mainegg/city_symbols.png (3x3 carved rune discs; his
pick "New ElevenLabs sheet"). Each disc a real round stone - front carved as pictured, back the same mirrored, a rim of its own stone -
its grooves lit by its glow map:
  mainegg/sym_<i>.nif    freed-altar blue (burned over a freed altar's heart stone once its Simon-says is won)
  mainegg/glyph_<i>.nif  the curse's green (his pick for the five night glyphs: "A city symbol, glowing green")
Symbol order (his sheet, left to right, top to bottom): 0 Whiterun .. 8 Winterhold (Riverwood has none - his pick "Riverwood starts it").
  python3 tools/citysymbols.py"""
import math, pathlib, subprocess, sys
import numpy as np, cv2
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import mainegg as M

OUT = ROOT / 'build' / 'mainegg' / 'sym'
SRC = ROOT / 'references' / 'mainegg' / 'city_symbols.png'
# the discs on his sheet (Hough circles: centre x, y, radius in his sheet's pixels), in his order
DISCS = [(358, 121, 118), (638, 124, 118), (916, 124, 114), (359, 355, 120), (637, 361, 116), (925, 361, 114), (357, 599, 115), (638, 595, 119), (919, 598, 115)]
BLUE, GREEN = (0.10, 0.36, 1.00), (0.16, 0.80, 0.26)
R, T, N = 20.0, 4.0, 96        # radius and thickness in game units, segments round


def cell(up, cx, cy, r, size=1024):
    """the disc cut square from the 4x sheet, its outside filled from its own rim"""
    x0, y0, rr = (cx - r) * 4, (cy - r) * 4, r * 4
    c = up[y0:y0 + 2 * rr, x0:x0 + 2 * rr]
    c = cv2.resize(c, (size, size), interpolation=cv2.INTER_AREA)
    yy, xx = np.mgrid[:size, :size]
    rho = np.hypot(xx - size / 2 + 0.5, yy - size / 2 + 0.5) / (size / 2)
    # beyond 0.97 of the radius the backdrop shows: fill it from the stone just inside (pulled inward along the radius)
    k = np.clip(0.96 / np.maximum(rho, 1e-3), 0, 1)
    mx = (xx - size / 2) * np.where(rho > 0.96, k, 1) + size / 2
    my = (yy - size / 2) * np.where(rho > 0.96, k, 1) + size / 2
    return cv2.remap(c, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_LINEAR), rho


def grooves(c, rho):
    """the rune's carved strokes: darker than the stone round them (a wide local mean), the specks of grain dropped, then grown out
    over the groove's lit face and closed into whole strokes"""
    el = lambda n: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n))
    lum = cv2.cvtColor(c, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
    s = (cv2.GaussianBlur(lum, (0, 0), 45) - cv2.GaussianBlur(lum, (0, 0), 4)) * (rho < 0.82)
    b = cv2.morphologyEx((s > 0.045).astype(np.uint8), cv2.MORPH_OPEN, el(9))
    n, lab, st, _ = cv2.connectedComponentsWithStats(b)
    keep = np.zeros_like(b)
    big = 1 + int(np.argmax(st[1:, 4]))
    for j in range(1, n):
        if st[j][4] > 0.12 * st[big][4]: keep[lab == j] = 1
    keep = cv2.morphologyEx(cv2.dilate(keep, el(13)), cv2.MORPH_CLOSE, el(25))
    # the light deepest in the groove's middle, fading to its walls (never a flat painted fill)
    dist = cv2.distanceTransform(keep, cv2.DIST_L2, 5)
    return cv2.GaussianBlur(np.clip(dist / max(1.0, float(dist.max())) * 1.6, 0, 1) ** 0.8, (0, 0), 2.0)


def mesh(path, name):
    V, UV, F = [], [], []
    def v(p, uv):
        V.append(p); UV.append(uv); return len(V) - 1
    for side, y in ((1, T / 2), (-1, -T / 2)):
        c = v((0, y, 0), (0.5, 0.5))
        ring = []
        for i in range(N):
            a = 2 * math.pi * i / N
            x, z = R * math.cos(a), R * math.sin(a)
            u = 0.5 + 0.5 * math.cos(a) * (1 if side > 0 else -1)   # (the back reads the picture mirrored)
            ring.append(v((x * side, y, z), (u * 0.999 + 0.0005, 0.5 - 0.5 * math.sin(a))))
        for i in range(N):
            a, b = ring[i], ring[(i + 1) % N]
            F.append((c, b, a) if side > 0 else (c, a, b))
    # the rim: the stone just inside the edge, laid round
    top, bot = [], []
    for i in range(N + 1):
        a = 2 * math.pi * i / N
        x, z = R * math.cos(a), R * math.sin(a)
        uv = (0.5 + 0.47 * math.cos(a), 0.5 - 0.47 * math.sin(a))
        uv2 = (0.5 + 0.44 * math.cos(a), 0.5 - 0.44 * math.sin(a))
        top.append(v((x, T / 2, z), uv)); bot.append(v((x, -T / 2, z), uv2))
    for i in range(N):
        F.append((top[i], top[i + 1], bot[i + 1])); F.append((top[i], bot[i + 1], bot[i]))
    with open(path, 'w') as f:
        for p in V: f.write('v %.4f %.4f %.4f\n' % (-p[0], p[1], p[2]))   # (seen from +Y, +X is on the left: mirrored so the picture reads true)
        for t in UV: f.write('vt %.5f %.5f\n' % (t[0], 1 - t[1]))
        f.write(f'usemtl {name}\n')
        for a, b, c in F: f.write(f'f {a+1}/{a+1} {c+1}/{c+1} {b+1}/{b+1}\n')


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    upf = OUT / 'up4.png'
    if not upf.exists():
        import refbuild as RB
        cv2.imwrite(str(upf), RB.up4s(cv2.imread(str(SRC)), strip=120))
    up = cv2.imread(str(upf))
    for i, (cx, cy, r) in enumerate(DISCS):
        c, rho = cell(up, cx, cy, r)
        g = grooves(c, rho)
        np.save(OUT / f'mask_{i}.npy', (g > 0.02).astype(np.uint8)); cv2.imwrite(str(OUT / f'cell_{i}.png'), c)
        rgb = c[..., ::-1].copy()
        for kind, col in (('sym', BLUE), ('glyph', GREEN)):
            name = f'{kind}_{i}'
            Image.fromarray(rgb).save(M.OUT / f'{name}_bake.png')
            gl = (np.clip(g[..., None] * np.array(col, np.float32), 0, 1) * 255).astype(np.uint8)
            Image.fromarray(gl).save(M.OUT / f'{name}_bake_1.png')
            M.maps(name, 0.15)
            mesh(M.OUT / f'{name}.obj', name)
            M.nif(name, 1024, 0.15, 14, 2.2)
        print('symbol', i)


if __name__ == '__main__':
    main()
