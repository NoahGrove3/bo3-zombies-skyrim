"""(Noah, Dec 16, 17:34-17:39: "for some reason the echo alters model textures look blurry can you make them 4k hyper realistic and show
me a preview of it to approve" ... "for the echo alter tablet in the center of the alter make the inscribed runes engraved in the stone
that pulse dark blue. also make the cracks glow slightly. this could look REALLY good if you cook hard on it")

The Echo Altar's textures remade at 4K, over the meshes tools/echoaltar.py built (they are not rebuilt here):
  - the platform and the columns: the download's 2K sheets taken to 4K, with a fine stone grain and pitting of our own in the colour
    and the normal map, so up close it reads as cut rock rather than a smooth smear
  - the column rune rocks: the download's own 4K sheets at full size
  - the heart stone (the tablet at the altar's middle): its own stone - dark slate of our own making, laid flat over its two broad faces
    - with the runes, the sigil and the border cut into it as real V-grooves with chipped lips (in its own normal map), and a web of
    fine cracks; the runes lit deep blue at the bottom of their cuts and the cracks lit faintly (its glow map), the light breathing in
    and out over 4 s (tools/modelconv/fxbreathe on heartstone.nif / heartstone_lit.nif)
Sources (not in git): assets/models/echoaltar/altar, assets/models/echoaltar/runestone (his downloads runestone.zip and
low-poly-fantasy-rune-stone.zip).
    python3 tools/echoaltar4k.py [--preview]"""
import math, pathlib, subprocess, sys
import numpy as np
import cv2
from PIL import Image, ImageDraw

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
SRC = ROOT / 'assets' / 'models' / 'echoaltar'
OUT = ROOT / 'assets' / 'fx' / 'Textures' / 'CurseOfAlduin' / 'shrine'
MESH = ROOT / 'assets' / 'fx' / 'Meshes' / 'CurseOfAlduin' / 'shrine'
WORK = ROOT / 'build' / 'echoaltar4k'
WORK.mkdir(parents=True, exist_ok=True)
TOOLS = pathlib.Path('/home/claude/tools')
N = 4096
RNG = np.random.default_rng(1216)


def load(p, size=N, mode='RGB'):
    im = Image.open(p).convert(mode)
    if im.size[0] != size: im = im.resize((size, size), Image.LANCZOS)
    return np.asarray(im, np.float32) / 255


def save(a, name, alpha=False):
    a = np.clip(a, 0, 1)
    im = Image.fromarray((a * 255 + 0.5).astype(np.uint8), 'RGBA' if alpha else 'RGB')
    im.save(OUT / name, pixel_format='DXT5' if alpha else 'DXT1')
    im.save(WORK / (name[:-4] + '.png'))
    return 'textures\\CurseOfAlduin\\shrine\\' + name


def fbm(shape, beta=2.0, lo=2.0, seed=0):
    """spectral noise, 0 mean 1 std: power falling as 1/f^beta, nothing coarser than lo cycles"""
    h, w = shape
    r = np.random.default_rng(seed)
    fy = np.fft.fftfreq(h)[:, None] * h
    fx = np.fft.rfftfreq(w)[None, :] * w
    f = np.sqrt(fx * fx + fy * fy)
    amp = np.where(f < lo, 0.0, 1.0 / np.maximum(f, 1e-6) ** (beta / 2))
    spec = amp * (r.normal(size=f.shape) + 1j * r.normal(size=f.shape))
    n = np.fft.irfft2(spec, s=(h, w)).astype(np.float32)
    return (n - n.mean()) / (n.std() + 1e-9)


def unsharp(a, sigma, amt):
    b = cv2.GaussianBlur(a, (0, 0), sigma)
    return a + (a - b) * amt


def normal_from_height(h, k):
    gy, gx = np.gradient(h)
    n = np.dstack([-gx * k, -gy * k, np.ones_like(h)])   # (DirectX's: green toward the bottom of the sheet)
    return n / np.linalg.norm(n, axis=-1, keepdims=True)


def pack_normal(n, spec):
    return np.dstack([n[..., 0] * 0.5 + 0.5, n[..., 1] * 0.5 + 0.5, n[..., 2] * 0.5 + 0.5, spec])


def src_normal(p):
    n = load(p) * 2 - 1
    n[..., 1] = -n[..., 1]   # (OpenGL normal maps: Skyrim's are DirectX)
    return n


def blend_normals(a, b):
    """detail b laid over base a (both unit, tangent space)"""
    n = np.dstack([a[..., 0] + b[..., 0], a[..., 1] + b[..., 1], a[..., 2] * b[..., 2]])
    return n / np.linalg.norm(n, axis=-1, keepdims=True)


# ---------------------------------------------------------------- the platform, the columns and the rune rocks
def stone_grain(seed):
    """our own stone grain at texel scale: a fine mottle, mineral flecks and small pits - a height and a colour shift"""
    g1 = fbm((N, N), 1.6, 60, seed)            # fine mottle
    g2 = fbm((N, N), 1.0, 400, seed + 1)       # grain
    fl = fbm((N, N), 0.6, 900, seed + 2)       # flecks
    pits = np.clip(fbm((N, N), 1.2, 250, seed + 3) - 2.2, 0, None)
    h = g1 * 0.5 + g2 * 0.35 - pits * 1.6
    col = 1 + 0.045 * g1 + 0.03 * g2 + 0.05 * np.clip(fl - 1.8, 0, 2) - 0.08 * np.clip(pits, 0, 1)
    return h, col


def sheet(base, nrm, rough, emis, name, seed, glow_name=None):
    d = load(base)
    d = np.clip(unsharp(d, 2.0, 0.6), 0, 1)
    h, col = stone_grain(seed)
    d = d * col[..., None]
    save(d, f'{name}_d.dds')
    n = src_normal(nrm)
    n = blend_normals(n, normal_from_height(h, 0.9))
    spec = (1 - load(rough, mode='L')) * 0.5 if rough else np.full((N, N), 0.2, np.float32)
    spec = spec * np.clip(1 + 0.25 * fbm((N, N), 1.2, 200, seed + 9), 0.5, 1.5)
    save(pack_normal(n, spec), f'{name}_n.dds', alpha=True)
    if emis:
        # (Dec 17, his game: the runes read teal while cursed - a coloured glow map tints the altar's own colour) grey: the light
        # takes exactly the colour src/Shops.cpp AltarLook sets (dark green cursed, deep blue freed)
        g = load(emis, 2048).max(-1, keepdims=True) * np.ones(3, np.float32)
        save(np.clip(g * 1.15, 0, 1), glow_name or f'{name}_g.dds')


def altar_sheets():
    A = SRC / 'altar' / 'textures'
    sheet(A / 'runestone_lp1_platform_BaseColor.png', A / 'runestone_lp1_platform_Normal.png', A / 'runestone_lp1_platform_Roughness.png',
          A / 'runestone_lp1_platform_Emissive.png', 'altar_platform', 11)
    sheet(A / 'runestone_lp1_pillars_BaseColor.png', A / 'runestone_lp1_pillars_Normal.png', A / 'runestone_lp1_pillars_Roughness.png',
          None, 'altar_pillars', 21)
    R = SRC / 'runestone' / 'textures'
    d = np.clip(unsharp(load(R / 'rune_stone_low_DefaultMaterial_BaseColor.jpg'), 1.5, 0.4), 0, 1)
    save(d, 'runerock_d.dds')
    n = src_normal(R / 'rune_stone_low_DefaultMaterial_Normal.jpg')
    save(pack_normal(n, (1 - load(R / 'rune_stone_low_DefaultMaterial_Roughness.jpg', mode='L')) * 0.5), 'runerock_n.dds', alpha=True)
    save(np.clip(load(R / 'rune_stone_low_DefaultMaterial_Emissive.jpg') * 1.3, 0, 1), 'runerock_g.dds')


# ---------------------------------------------------------------- the heart stone
RUNES = [
    [(0.5, 0, 0.5, 1), (0.5, 0.2, 0.85, 0), (0.5, 0.45, 0.85, 0.25)],
    [(0.3, 0, 0.3, 1), (0.3, 0, 0.75, 0.3), (0.75, 0.3, 0.3, 0.6)],
    [(0.5, 0, 0.5, 1), (0.15, 0.25, 0.85, 0.75), (0.85, 0.25, 0.15, 0.75)],
    [(0.3, 0, 0.3, 1), (0.7, 0, 0.7, 1), (0.3, 0.35, 0.7, 0.65)],
    [(0.5, 0, 0.5, 1), (0.5, 0.5, 0.15, 0.15), (0.5, 0.5, 0.85, 0.15)],
    [(0.3, 0, 0.3, 1), (0.3, 0.1, 0.75, 0.35), (0.75, 0.35, 0.3, 0.55), (0.3, 0.55, 0.75, 0.8), (0.75, 0.8, 0.3, 1)],
    [(0.2, 0, 0.8, 1), (0.8, 0, 0.2, 1)],
    [(0.5, 0, 0.5, 1), (0.5, 0.3, 0.2, 0.0), (0.5, 0.3, 0.8, 0.0), (0.5, 0.7, 0.2, 1.0), (0.5, 0.7, 0.8, 1.0)],
    [(0.5, 0, 0.15, 0.5), (0.15, 0.5, 0.5, 1), (0.5, 1, 0.85, 0.5), (0.85, 0.5, 0.5, 0)],
    [(0.3, 0, 0.3, 1), (0.3, 0, 0.75, 0.25), (0.75, 0.25, 0.3, 0.5), (0.3, 0.5, 0.75, 1)],
    [(0.5, 1, 0.5, 0), (0.5, 0, 0.2, 0.3)],
    [(0.2, 0, 0.2, 1), (0.8, 0, 0.8, 1), (0.2, 0, 0.8, 1), (0.8, 0, 0.2, 1)],
]
PW, PH = 4096, 3768   # the planar sheet: left half the front face, right half the back (each 80 x 181 units)


def carving():
    """the runes, the sigil and the border as strokes (0/1), and the cracks (0/1), on the planar sheet"""
    rune = Image.new('L', (PW, PH), 0)
    d = ImageDraw.Draw(rune)
    rng = np.random.default_rng(5)
    for half in (0, 1):
        x0, bw = half * PW / 2, PW / 2
        lw = int(PW / 150)
        d.rectangle([x0 + bw * 0.12, PH * 0.08, x0 + bw * 0.88, PH * 0.92], outline=255, width=lw - 3)
        d.rectangle([x0 + bw * 0.155, PH * 0.095, x0 + bw * 0.845, PH * 0.905], outline=255, width=max(3, lw // 3))
        cx, cy, r = x0 + bw * 0.5, PH * 0.19, bw * 0.22
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=255, width=lw + 2)
        d.ellipse([cx - r * 0.55, cy - r * 0.55, cx + r * 0.55, cy + r * 0.55], outline=255, width=lw)
        d.ellipse([cx - r * 0.12, cy - r * 0.12, cx + r * 0.12, cy + r * 0.12], outline=255, width=lw)
        for a in range(0, 360, 45):
            t = math.radians(a)
            d.line([cx + math.cos(t) * r * 0.55, cy + math.sin(t) * r * 0.55, cx + math.cos(t) * r * 1.18, cy + math.sin(t) * r * 1.18], fill=255, width=lw)
        for a in range(22, 360, 45):   # small ticks between the spokes
            t = math.radians(a)
            d.line([cx + math.cos(t) * r * 0.78, cy + math.sin(t) * r * 0.78, cx + math.cos(t) * r * 0.92, cy + math.sin(t) * r * 0.92], fill=255, width=max(4, lw // 2))
        cell = bw * 0.24
        for col in (0, 1):
            ccx = x0 + bw * (0.33 if col == 0 else 0.67)
            y = PH * 0.34
            while y + cell * 1.3 < PH * 0.88:
                rn = RUNES[int(rng.integers(len(RUNES)))]
                rw, rh = cell * 0.6, cell * 1.1
                for (a, b, c, e) in rn:
                    d.line([ccx - rw / 2 + a * rw, y + b * rh, ccx - rw / 2 + c * rw, y + e * rh], fill=255, width=lw + 4)
                y += rh * 1.35
    m = np.asarray(rune, np.float32) / 255
    # chipped lips: the stroke edges eaten in and out by fine noise
    edge = fbm((PH, PW), 1.0, 300, 77)
    blur = cv2.GaussianBlur(m, (0, 0), 3.0)
    m = (blur + 0.11 * edge > 0.5).astype(np.float32)
    # the cracks: branching walks across each face, thin and jagged
    crack = Image.new('L', (PW, PH), 0)
    dc = ImageDraw.Draw(crack)

    def walk(x, y, ang, length, width, depth):
        pts = [(x, y)]
        for _ in range(int(length)):
            ang += rng.normal(0, 0.35)
            step = rng.uniform(10, 24)
            x, y = x + math.cos(ang) * step, y + math.sin(ang) * step
            pts.append((x, y))
            if depth < 2 and rng.random() < 0.035:
                walk(x, y, ang + rng.choice([-1, 1]) * rng.uniform(0.5, 1.1), length * 0.45, max(2, width - 2), depth + 1)
        dc.line(pts, fill=255, width=int(width), joint='curve')

    for half in (0, 1):
        x0 = half * PW / 2
        for _ in range(7):
            side = rng.integers(4)
            if side == 0: x, y, a = x0 + rng.uniform(0.1, 0.9) * PW / 2, 0, math.pi / 2
            elif side == 1: x, y, a = x0 + rng.uniform(0.1, 0.9) * PW / 2, PH, -math.pi / 2
            elif side == 2: x, y, a = x0, rng.uniform(0.1, 0.9) * PH, 0
            else: x, y, a = x0 + PW / 2, rng.uniform(0.1, 0.9) * PH, math.pi
            walk(x, y, a + rng.normal(0, 0.4), rng.uniform(60, 140), rng.uniform(5, 9), 0)
    c = np.asarray(crack, np.float32) / 255
    return m, c


def groove(mask, depth, soft):
    """a V-cut: deepest down the middle of each stroke, rising to its lip"""
    dist = cv2.distanceTransform((mask > 0.5).astype(np.uint8), cv2.DIST_L2, 5)
    half = max(1.0, float(np.percentile(dist[dist > 0], 97)) if (dist > 0).any() else 1.0)
    v = np.clip(dist / half, 0, 1) ** 0.8
    return -depth * cv2.GaussianBlur(v, (0, 0), soft)


def slate(shape, seed):
    """our own dark slate: cool grey, banded faintly along its grain, mottled, flecked with mica"""
    h, w = shape
    yy = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    warp = fbm(shape, 2.6, 2, seed) * 0.04
    bands = np.sin((yy + warp) * 2 * math.pi * 9 + fbm(shape, 2.2, 3, seed + 1) * 0.8)
    mott = fbm(shape, 2.0, 6, seed + 2)
    fine = fbm(shape, 1.2, 150, seed + 3)
    mica = np.clip(fbm(shape, 0.4, 1200, seed + 4) - 2.6, 0, 1)
    lum = 0.30 + 0.01 * bands + 0.06 * mott + 0.035 * fine + 0.22 * mica
    rgb = np.dstack([lum * 0.92, lum * 0.97, lum * 1.06])
    height = 0.6 * mott + 0.35 * fine + 0.04 * bands - 1.2 * np.clip(fbm(shape, 1.2, 260, seed + 5) - 2.1, 0, None)
    return rgb, height


def read_obj(p):
    V, T, F = [], [], []
    for l in open(p):
        if l.startswith('v '): V.append(list(map(float, l.split()[1:4])))
        elif l.startswith('vt '): T.append(list(map(float, l.split()[1:3])))
        elif l.startswith('f '): F.append([tuple(int(x) - 1 for x in c.split('/')[:2]) for c in l.split()[1:]])
    return np.array(V), np.array(T), F


def bake(planar_imgs, V, T, F):
    """images on the planar sheet carried into the stone's own UV space (N x N): each a float array (h, w) or (h, w, c)"""
    lo, hi = V.min(0), V.max(0)
    outs = [np.zeros((N, N) + im.shape[2:], np.float32) for im in planar_imgs]
    filled = np.zeros((N, N), bool)
    for f in F:
        P = np.array([V[v] for v, _ in f]); U = np.array([T[t] for _, t in f])
        nrm = np.cross(P[1] - P[0], P[2] - P[0]); nrm /= np.linalg.norm(nrm) + 1e-9
        Q = []
        for p in P:
            ux = (p[0] - lo[0]) / (hi[0] - lo[0])
            vz = 1 - (p[2] - lo[2]) / (hi[2] - lo[2])
            if abs(nrm[1]) > 0.4:
                u = ux * 0.5 if p[1] < 0 or nrm[1] < 0 else 0.5 + (1 - ux) * 0.5
            else:   # the thin edges: a narrow strip of rock beside the faces (no carving reaches them)
                u = 0.005 + 0.01 * (p[1] - lo[1]) / (hi[1] - lo[1])
            Q.append((u, vz))
        Q = np.array(Q)
        A = U * N; A[:, 1] = N - A[:, 1]
        x0, y0 = np.floor(A.min(0)).astype(int) - 1; x1, y1 = np.ceil(A.max(0)).astype(int) + 1
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, N - 1), min(y1, N - 1)
        if x1 < x0 or y1 < y0: continue
        yy, xx = np.mgrid[y0:y1 + 1, x0:x1 + 1].astype(np.float32) + 0.5
        (ax, ay), (bx, by), (cx, cy) = A
        den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(den) < 1e-9: continue
        l0 = ((by - cy) * (xx - cx) + (cx - bx) * (yy - cy)) / den
        l1 = ((cy - ay) * (xx - cx) + (ax - cx) * (yy - cy)) / den
        l2 = 1 - l0 - l1
        ins = (l0 >= -0.03) & (l1 >= -0.03) & (l2 >= -0.03)
        pu = np.clip(l0 * Q[0, 0] + l1 * Q[1, 0] + l2 * Q[2, 0], 0, 0.9999)
        pv = np.clip(l0 * Q[0, 1] + l1 * Q[1, 1] + l2 * Q[2, 1], 0, 0.9999)
        for im, out in zip(planar_imgs, outs):
            ih, iw = im.shape[:2]
            fx, fy = pu * iw - 0.5, pv * ih - 0.5
            ix, iy = np.clip(fx.astype(int), 0, iw - 2), np.clip(fy.astype(int), 0, ih - 2)
            tx, ty = np.clip(fx - ix, 0, 1), np.clip(fy - iy, 0, 1)
            if im.ndim == 3: tx, ty = tx[..., None], ty[..., None]
            val = (im[iy, ix] * (1 - tx) * (1 - ty) + im[iy, ix + 1] * tx * (1 - ty) + im[iy + 1, ix] * (1 - tx) * ty + im[iy + 1, ix + 1] * tx * ty)
            sub = out[y0:y1 + 1, x0:x1 + 1]
            sub[ins] = val[ins]
        filled[y0:y1 + 1, x0:x1 + 1] |= ins
    # (bleed past the islands' edges, so mips never pull in black)
    for i, out in enumerate(outs):
        mask = filled.copy()
        for _ in range(12):
            grown = cv2.dilate(out, np.ones((3, 3), np.uint8))
            mgrown = cv2.dilate(mask.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
            new = mgrown & ~mask
            out[new] = grown[new] if out.ndim == 2 else grown.reshape(out.shape)[new]
            mask = mgrown
    return outs


FACE_V = 0.92   # the two broad faces take the sheet down to here; the stone's thin edges a strip below


def restone_obj(src_nif, out_obj):
    """the stone re-laid on its sheet: its front face the left half, its back the right half (mirrored, so both read the same way
    round), each filling its half from top to FACE_V; its thin edges a strip under them - every texel of the 4K sheet on the stone
    (the download's UVs used about a fifth of it)"""
    tmp = WORK / 'stone_src.obj'
    subprocess.run([str(TOOLS / 'nifobj'), str(src_nif), str(tmp)], check=True, capture_output=True)
    V, _T, F = read_obj(tmp)
    lo, hi = V.min(0), V.max(0)
    lines = ['mtllib heartstone.mtl', 'usemtl heartstone'] + [f'v {x:.5f} {y:.5f} {z:.5f}' for x, y, z in V]
    vts, fl = [], []
    for f in F:
        P = np.array([V[v] for v, _ in f])
        n = np.cross(P[1] - P[0], P[2] - P[0]); n /= np.linalg.norm(n) + 1e-9
        cs = []
        for (vi, _), p in zip(f, P):
            ux = (p[0] - lo[0]) / (hi[0] - lo[0]); vz = (p[2] - lo[2]) / (hi[2] - lo[2])
            if abs(n[1]) > 0.45:
                u = ux * 0.5 if n[1] < 0 else 0.5 + (1 - ux) * 0.5
                v = 1 - FACE_V * (1 - vz)          # (OBJ's v runs up: the top of the stone at the top of the sheet)
            elif abs(n[2]) > 0.7:                  # top and foot
                u = ux; v = (1 - FACE_V) * (0.75 + 0.2 * (p[1] - lo[1]) / (hi[1] - lo[1]))
            else:                                  # the sides
                u = vz; v = (1 - FACE_V) * (0.05 + 0.6 * (p[1] - lo[1]) / (hi[1] - lo[1]))
            vts.append(f'vt {u:.5f} {v:.5f}')
            cs.append(f'{vi + 1}/{len(vts)}')
        fl.append('f ' + ' '.join(cs))
    out_obj.write_text('\n'.join(lines + vts + fl) + '\n')
    (out_obj.parent / 'heartstone.mtl').write_text('newmtl heartstone\nKd 0.8 0.8 0.8\n')
    return lo, hi


def heartstone():
    # (the stone's geometry from the model as tools/echoaltar.py made it - kept in build/ before it is rebuilt here)
    src = ROOT / 'build' / 'heartstone_before.nif'
    if not src.exists(): src.write_bytes((MESH / 'heartstone.nif').read_bytes())
    obj = WORK / 'heartstone.obj'
    restone_obj(src, obj)
    # the carving drawn on one face's half, and laid on both halves; the edge strip below plain rock
    runes, cracks = carving()          # (PH x PW: two faces side by side, the right one the back - drawn mirrored there already)
    fh = int(N * FACE_V)
    runes = cv2.resize(runes, (N, fh), interpolation=cv2.INTER_AREA); cracks = cv2.resize(cracks, (N, fh), interpolation=cv2.INTER_AREA)
    pad = lambda a: np.concatenate([a, np.zeros((N - fh,) + a.shape[1:], np.float32)], 0)
    runes, cracks = pad(runes), pad(cracks)
    rgb, h0 = slate((N, N), 41)
    hr = groove(runes, 1.0, 1.5)
    hc = groove(cracks, 0.5, 1.0)
    height = h0 * 0.35 + hr * 5.0 + hc * 3.0
    lip = np.clip(cv2.GaussianBlur(runes, (0, 0), 7) - runes, 0, 1) * 1.4
    deep_r = np.clip(-hr, 0, 1)
    deep_c = np.clip(-hc / 0.5, 0, 1)
    col = rgb * (1 + 0.22 * lip[..., None]) * (1 - 0.6 * deep_r[..., None]) * (1 - 0.45 * deep_c[..., None])
    col = col + np.array([0.01, 0.035, 0.11]) * deep_r[..., None] ** 1.5
    n = normal_from_height(height, 1.6)
    spec = np.clip(0.16 + 0.3 * deep_r + 0.05 * np.clip(h0, 0, 2), 0, 1)
    save(pack_normal(n, spec), 'heartstone_n.dds', alpha=True)
    save(col, 'heartstone_d.dds')
    glow_r = deep_r ** 1.2
    glow_c = deep_c ** 1.1 * 0.3
    g = np.maximum(glow_r, glow_c)[..., None] * np.array([0.10, 0.28, 1.0], np.float32)
    g = np.clip(g + cv2.GaussianBlur(g, (0, 0), 8) * 0.35, 0, 1)
    save(cv2.resize(g, (2048, 2048), interpolation=cv2.INTER_AREA), 'heartstone_g.dds')
    lum = col.mean(-1, keepdims=True)
    blue = lum * np.array([0.35, 0.6, 1.0]) * 1.5 + np.array([0.03, 0.10, 0.30])
    blue = blue * (1 - deep_r[..., None]) + np.array([0.7, 0.85, 1.0]) * deep_r[..., None]
    save(blue, 'heartstone_lit_d.dds')
    g2 = np.clip(lum * np.array([0.25, 0.55, 1.0]) * 1.1 + np.maximum(glow_r, glow_c * 2)[..., None] * np.array([0.55, 0.8, 1.0]), 0, 1)
    save(cv2.resize(g2, (2048, 2048), interpolation=cv2.INTER_AREA), 'heartstone_lit_g.dds')
    # the stone rebuilt on its new sheet, its own normal map, its solid box, and the light breathing over 4 s
    T = 'CurseOfAlduin\\shrine\\'
    for nif, dif, glo, emit, mult, sp, gl in (('heartstone.nif', 'heartstone_d.dds', 'heartstone_g.dds', '0.3,0.7,1.0', 2.2, 0.35, 40),
                                               ('heartstone_lit.nif', 'heartstone_lit_d.dds', 'heartstone_lit_g.dds', '0.45,0.8,1.0', 2.0, 0.6, 60)):
        job = WORK / (nif + '.job')
        job.write_text('\n'.join([f'in {obj}', 'scale 1', 'ground 0', f'out {MESH / nif}',
                                   f'mat heartstone diffuse={T}{dif} normal={T}heartstone_n.dds glow={T}{glo} emit={emit} emitmult={mult} spec={sp} gloss={gl}']) + '\n')
        r = subprocess.run([str(TOOLS / 'modelconv'), str(job)], capture_output=True, text=True)
        print(nif, (r.stdout or r.stderr).strip()[-200:])
        if r.returncode: raise SystemExit('modelconv failed')
        subprocess.run([str(TOOLS / 'nifcollide'), str(MESH / nif), str(MESH / nif), '-34', '-13', '-85', '34', '13', '86'], check=True)
        subprocess.run([str(TOOLS / 'fxbreathe'), str(MESH / nif), '4'], check=True)
    Image.fromarray((np.clip(runes + cracks * 0.5, 0, 1) * 255).astype(np.uint8)).resize((1024, 1024)).save(WORK / 'carving.png')


if __name__ == '__main__':
    if '--stone' not in sys.argv: altar_sheets()
    heartstone()
    print('done')
