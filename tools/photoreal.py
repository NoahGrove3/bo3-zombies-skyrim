"""(Noah, Nov 29: "The models need to be 4k hyper realistic textures so they look like real Skyrim weapons" - his answer "Both": our
own textures remade photo-real for the models with no Skyrim original) the Tablet's own models' 4K sheets taken from flat colour to
real surfaces, keeping each sheet's own design (its etched lattice, its carving, its colour):

  metal   - the pepper of dots taken out; tarnish in broad blooms and finger-greasy smudges; fine brushing and scratches catching the
            light; bronze greening in its recesses, iron rusting in its pits, gold dulled with grime where it's handled least
  wood    - real grain: long fibres, growth rings drifting across, a knot or two, dark dirt down the grain and pale wear on the high
            places
  cloth   - a woven weave, frayed and darkened with use
  leather - grain and creases, rubbed shiny where it's held
  egg     - a frostbite spider's egg: mottled, veined, wet

Each sheet's normal map gets the same detail (its slopes added to the sheet's own) and its shine (alpha) follows the wear.

    python3 tools/photoreal.py [sheets...]   (then python3 tools/tabletfinish.py masks - the metals' reflection masks)"""
import io, pathlib, struct, sys
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, median_filter

ROOT = pathlib.Path(__file__).resolve().parent.parent
TEX = ROOT / 'assets' / 'fx' / 'Textures' / 'CurseOfAlduin' / 'tablet'

SHEETS = {
    'w_gravebell_bronze': 'bronze', 'w_gravebell_bronze_base': 'bronze', 'w_gravebell_iron': 'iron', 'w_gravebell_knot': 'iron',
    'w_lanternwick_iron': 'iron', 'w_eclipse_gold': 'gold', 'w_eclipse_dark': 'iron', 'w_eclipse_base': 'steel', 'w_eclipse_blade': 'gold',
    'w_lanternwick_wood': 'wood', 'w_lanternwick_carved': 'wood', 'w_lanternwick_carved_base': 'wood', 'w_spriggan_wood': 'wood',
    'w_gravebell_cloth': 'cloth', 'w_lanternwick_rag': 'cloth', 'w_gravebell_leather': 'leather', 'w_eclipse_leather': 'leather',
    'w_eggsac_egg': 'egg',
}


# ================================================================== noise that tiles (the sheets tile)
def tnoise(n, cells, seed, aniso=(1.0, 1.0)):
    """smooth noise that wraps exactly: white noise filtered in frequency (made at up to 2K, then sized up)"""
    m = min(n, 2048)
    g = np.random.default_rng(seed).random((m, m)).astype(np.float32)
    fy = np.fft.fftfreq(m)[:, None]; fx = np.fft.fftfreq(m)[None, :]
    sx, sy = m / cells * 0.42 * aniso[0], m / cells * 0.42 * aniso[1]
    f = np.real(np.fft.ifft2(np.fft.fft2(g) * np.exp(-2 * np.pi ** 2 * ((fx * sx) ** 2 + (fy * sy) ** 2)))).astype(np.float32)
    f = (f - f.mean()) / max(f.std(), 1e-6)
    if m != n:
        f = np.asarray(Image.fromarray(f, 'F').resize((n, n), Image.BICUBIC), np.float32)
    return f


def fbm(n, cells, seed, octaves=5, aniso=(1.0, 1.0)):
    out = np.zeros((n, n), np.float32); a = 1.0; tot = 0.0
    for o in range(octaves):
        c = cells * 2 ** o
        if c > n // 3: break
        out += tnoise(n, c, seed + 17 * o, aniso) * a; tot += a; a *= 0.55
    return out / tot


def scratches(n, count, seed, maxlen=0.12, angle=None, width=1):
    """fine scratches: short straight strokes, most along one way if angle is given (brushing), wrapping"""
    from PIL import ImageDraw
    im = Image.new('L', (n, n), 0); d = ImageDraw.Draw(im)
    r = np.random.default_rng(seed)
    for _ in range(count):
        x, y = r.random(2) * n
        a = (angle + r.normal(0, 0.08)) if angle is not None else r.random() * np.pi
        L = (0.01 + r.random() ** 3 * maxlen) * n
        dx, dy = np.cos(a) * L, np.sin(a) * L
        v = int(60 + 195 * r.random())
        for ox in (-n, 0, n):
            for oy in (-n, 0, n):
                d.line([(x + ox, y + oy), (x + ox + dx, y + oy + dy)], fill=v, width=width)
    return np.asarray(im, np.float32) / 255


def undot(col):
    """the pepper of dark dots taken out: small dark blobs (not the design's long lines) found and filled from round them"""
    from scipy.ndimage import label
    lum = col.mean(-1)
    bg = gaussian_filter(lum, 10, mode='wrap')
    dark = lum < bg * 0.94
    lab, k = label(dark)
    area = np.bincount(lab.ravel())
    small = (area < 1600); small[0] = False
    m = gaussian_filter(small[lab].astype(np.float32), 3.0, mode='wrap')
    m = np.clip(m * 4.0, 0, 1)
    w = 1 - m
    fill = np.dstack([gaussian_filter(col[..., c] * w, 8, mode='wrap') / np.maximum(gaussian_filter(w, 8, mode='wrap'), 1e-3) for c in range(3)])
    return col * w[..., None] + fill * m[..., None]


def normal_from(h, strength):
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 0.5 * strength
    gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 0.5 * strength
    nz = 1.0 / np.sqrt(gx * gx + gy * gy + 1)
    return np.dstack([-gx * nz, gy * nz, nz])


def add_normals(base, detail, k=1.0):
    """the sheet's own slopes plus the detail's"""
    a = base * 2 - 1
    nx = a[..., 0] + detail[..., 0] * k; ny = a[..., 1] + detail[..., 1] * k; nz = np.maximum(a[..., 2], 0.25)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    return np.dstack([nx / ln, ny / ln, nz / ln]) * 0.5 + 0.5


def write_dds(arr, path, fmt):
    """a DDS with its full mip chain (as tools/assets.py)"""
    im = Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8), 'RGBA')
    if fmt == 'DXT1': im = im.convert('RGB').convert('RGBA')
    levels, cur = [], im
    while True:
        levels.append(cur)
        if min(cur.size) <= 4: break
        cur = cur.resize((max(4, cur.size[0] // 2), max(4, cur.size[1] // 2)), Image.BOX)
    payload = b''
    for lv in levels:
        b = io.BytesIO(); lv.save(b, format='DDS', pixel_format=fmt); payload += b.getvalue()[128:]
    b = io.BytesIO(); levels[0].save(b, format='DDS', pixel_format=fmt); head = bytearray(b.getvalue()[:128])
    struct.pack_into('<I', head, 8, struct.unpack_from('<I', head, 8)[0] | 0x20000)
    struct.pack_into('<I', head, 28, len(levels))
    struct.pack_into('<I', head, 108, struct.unpack_from('<I', head, 108)[0] | 0x400008)
    path.write_bytes(bytes(head) + payload)


def remake(name, kind, seed):
    dp, np_ = TEX / f'{name}_d.dds', TEX / f'{name}_n.dds'
    D = np.asarray(Image.open(dp).convert('RGBA'), np.float32) / 255
    has_n = np_.exists()
    n = D.shape[0]
    N = np.asarray(Image.open(np_).convert('RGBA').resize((n, n), Image.LANCZOS), np.float32) / 255 if has_n else None   # (a 2K normal map under a 4K colour map: brought up to it)
    col = D[..., :3]
    lum = col.mean(-1)
    spec = N[..., 3] if has_n else np.full((n, n), 0.3, np.float32)
    if kind in ('bronze', 'iron', 'gold', 'steel'):
        # the pepper of dots out (a median keeps the lattice's lines and edges), the sheet's own design kept
        col = undot(col)
        lum = col.mean(-1)
        recess = np.clip((gaussian_filter(lum, 12, mode='wrap') - lum) * 6 + 0.5 * (1 - lum / max(lum.mean(), 1e-3)), 0, 1)   # (the low, dark places of its design)
        bloom = fbm(n, 3, seed, 4)                      # (tarnish in broad blooms)
        smudge = fbm(n, 10, seed + 1, 3)
        brush = scratches(n, 9000, seed + 2, 0.05, angle=0.0)
        scr = scratches(n, 1400, seed + 3, 0.12)
        pits = np.clip(fbm(n, 90, seed + 4, 2) - 1.6, 0, 1) * 1.5
        k = 1 + 0.12 * bloom + 0.05 * smudge - 0.25 * pits[..., None][..., 0]
        col = col * k[..., None]
        if kind == 'bronze':
            verd = np.clip(recess * 1.4 + np.clip(bloom - 0.6, 0, 1) * 0.6, 0, 1) * 0.75
            col = col * (1 - verd[..., None]) + np.array([0.24, 0.42, 0.36]) * (0.8 + 0.3 * smudge[..., None]) * verd[..., None]
        elif kind == 'iron':
            rust = np.clip(pits * 1.2 + np.clip(fbm(n, 6, seed + 5, 4) - 1.0, 0, 1) * recess, 0, 1) * 0.7
            col = col * (1 - rust[..., None]) + np.array([0.36, 0.19, 0.1]) * (0.8 + 0.3 * smudge[..., None]) * rust[..., None]
        elif kind == 'gold':
            grime = np.clip(recess * 1.2, 0, 1) * 0.3
            col = col * (1 - grime[..., None]) + np.array([0.18, 0.13, 0.07]) * grime[..., None]
        else:
            col = col * (1 - recess[..., None] * 0.35)
        col = col + (brush * 0.05 + scr * 0.12)[..., None] * (1 - recess[..., None])
        h = 0.35 * fbm(n, 24, seed + 6, 3) - 1.6 * scr - 0.5 * brush - 2.5 * pits
        det = normal_from(gaussian_filter(h, 0.7, mode='wrap'), 2.2)
        spec = np.clip(spec * (0.85 + 0.15 * bloom) + 0.25 * scr + 0.08 * brush - 0.3 * recess - 0.3 * pits, 0, 1)
    elif kind == 'wood':
        base = col.reshape(-1, 3).mean(0)
        fib = fbm(n, 24, seed, 4, aniso=(1.0, 20.0))                # (long fibres along v)
        warp = fbm(n, 2, seed + 1, 3) * 0.08
        yy, xx = np.mgrid[0:n, 0:n].astype(np.float32) / n
        ph = (xx + warp + 0.03 * fbm(n, 4, seed + 2, 3)) * 2 * np.pi * 70
        rings = 1 - np.abs(np.sin(ph)) ** 0.35 * 0.0 - (np.abs(np.cos(ph)) ** 10) * 0.8   # (growth rings: thin dark late-wood lines drifting across)
        knots = np.zeros((n, n), np.float32)
        r = np.random.default_rng(seed + 3)
        for _ in range(3):
            cx, cy, s = r.random(), r.random(), 0.01 + 0.015 * r.random()
            dx = np.minimum(np.abs(xx - cx), 1 - np.abs(xx - cx)); dy = np.minimum(np.abs(yy - cy), 1 - np.abs(yy - cy))
            knots += np.exp(-(dx * dx / s ** 2 + dy * dy / (s * 2.2) ** 2))
        cracks = scratches(n, 500, seed + 4, 0.15, angle=np.pi / 2)
        g = 0.45 * rings + 0.45 * np.clip(fib * 0.5 + 0.5, 0, 1) - 0.6 * knots
        # keep the sheet's own carving/shading as light and shade over the new grain
        own = lum / max(lum.mean(), 1e-3)
        col = base[None, None, :] * (0.72 + 0.5 * g[..., None]) * own[..., None] ** 0.8
        col = col * (1 - 0.45 * cracks[..., None]) - 0.06 * knots[..., None]
        col = col * (1 + 0.08 * fbm(n, 3, seed + 5, 3))[..., None]
        h = 0.6 * g + 0.25 * fib - 1.5 * cracks
        det = normal_from(gaussian_filter(h, 0.8, mode='wrap'), 3.0)
        spec = np.clip(0.12 + 0.12 * g - 0.1 * cracks, 0, 1)
    elif kind == 'cloth':
        base = col.reshape(-1, 3).mean(0)
        yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
        p = 12.0   # (a thread every 12 px of the 4K sheet)
        wx = np.sin(xx * 2 * np.pi / p) * 0.5 + 0.5; wy = np.sin(yy * 2 * np.pi / p) * 0.5 + 0.5
        over = ((np.floor(xx / p) + np.floor(yy / p)) % 2).astype(np.float32)
        weave = over * wx + (1 - over) * wy
        dirt = fbm(n, 4, seed, 4)
        fray = np.clip(fbm(n, 60, seed + 1, 2) - 2.0, 0, 1) * 0.5
        own = lum / max(lum.mean(), 1e-3)
        col = base[None, None, :] * own[..., None] * (0.78 + 0.32 * weave[..., None]) * (1 - 0.18 * np.clip(dirt, 0, 2)[..., None]) * (1 - 0.3 * fray[..., None])
        h = weave * 0.8 - fray
        det = normal_from(gaussian_filter(h, 0.6, mode='wrap'), 2.0)
        spec = np.clip(0.05 + 0.05 * weave, 0, 1)
    elif kind == 'leather':
        own = lum / max(lum.mean(), 1e-3)
        grain = fbm(n, 120, seed, 2)
        crease = np.abs(fbm(n, 8, seed + 1, 4)) < 0.06
        rub = np.clip(fbm(n, 3, seed + 2, 3), 0, 1)
        col = col * (0.92 + 0.1 * grain[..., None]) * (1 - 0.3 * crease[..., None]) * (1 + 0.12 * rub[..., None])
        h = 0.4 * grain - 1.2 * crease
        det = normal_from(gaussian_filter(h, 0.7, mode='wrap'), 2.5)
        spec = np.clip(0.12 + 0.25 * rub - 0.08 * crease, 0, 1)
    else:   # egg: a frostbite spider's egg, mottled and veined and wet
        base = col.reshape(-1, 3).mean(0)
        mott = fbm(n, 6, seed, 5)
        vein = np.exp(-np.abs(fbm(n, 3, seed + 1, 3)) * 9) * np.clip(fbm(n, 2, seed + 7, 2) + 0.6, 0, 1)   # (soft veins under the skin, here and there)
        vein2 = np.exp(-np.abs(fbm(n, 7, seed + 2, 3)) * 14) * 0.4
        col = base[None, None, :] * (0.86 + 0.12 * mott[..., None])
        col = col * (1 - 0.35 * vein[..., None]) + np.array([0.45, 0.55, 0.62]) * 0.35 * vein[..., None]
        col = col * (1 - 0.2 * vein2[..., None])
        h = 0.4 * mott + 0.8 * vein + 0.4 * vein2
        det = normal_from(gaussian_filter(h, 1.2, mode='wrap'), 2.0)
        spec = np.clip(0.55 + 0.25 * mott * 0.2, 0, 1)
    col = np.clip(col, 0, 1)
    write_dds(np.dstack([col, np.ones((n, n), np.float32)]), dp, 'DXT1')
    if has_n:
        nn = add_normals(N[..., :3], det, 1.0)
        write_dds(np.dstack([nn, spec]), np_, 'DXT5')
    print(name, kind, 'remade')


if __name__ == '__main__':
    names = sys.argv[1:] or list(SHEETS)
    for i, nm in enumerate(names):
        if (TEX / f'{nm}_d.dds').exists(): remake(nm, SHEETS[nm], 4100 + 37 * i)
        else: print(nm, 'no sheet')
