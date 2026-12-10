"""(Noah, Dec 9, 13:59: "Each of the bottles in game look hyper realistic with 4K textures, viewable from any angle without it looking
distorted, and make the particle effects and visual effects of the flasks hyper realistic, no blurry lights or anything") the flask
bottles' own 4K textures, made here from scratch (nothing of the game's in them): tileable all round, so the bottles' even-scaled
wrap-round UVs (tools/flaskvessels.py) never stretch or seam.

    import flasktex; flasktex.make()  ->  assets/fx/Textures/CurseOfAlduin/alchemist/fl4k_*.dds
"""
import math, pathlib, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = pathlib.Path(__file__).resolve().parent.parent
TEXDIR = ROOT / 'assets' / 'fx' / 'Textures' / 'CurseOfAlduin' / 'alchemist'
TEXREL = 'CurseOfAlduin\\alchemist\\'
WORK = ROOT / 'build' / 'flasktex'
S = 4096


def noise(n, beta, seed, aniso=(1.0, 1.0)):
    r = np.random.default_rng(seed)
    fx = np.fft.fftfreq(n)[None, :] * aniso[0]; fy = np.fft.fftfreq(n)[:, None] * aniso[1]
    rad = np.sqrt(fx ** 2 + fy ** 2); rad[0, 0] = 1
    sp = (r.normal(size=(n, n)) + 1j * r.normal(size=(n, n))) / rad ** beta; sp[0, 0] = 0
    o = np.real(np.fft.ifft2(sp)).astype(np.float32)
    return (o - o.min()) / (o.max() - o.min())


def up(a, n=S):
    """a tileable map brought up to 4K (wrapped, so its edges still meet)"""
    if a.shape[0] == n: return a
    k = n // a.shape[0]
    p = np.pad(a, 2, mode='wrap')
    im = Image.fromarray(p.astype(np.float32), 'F').resize(((a.shape[1] + 4) * k, (a.shape[0] + 4) * k), Image.BICUBIC)
    return np.asarray(im, np.float32)[2 * k:2 * k + n, 2 * k:2 * k + n]


def fine(seed, beta=0.6):
    """fine detail at full 4K: a 1K tileable noise tiled 4x4 (seamless)"""
    return np.tile(noise(1024, beta, seed), (S // 1024, S // 1024))


def multi(seed, betas=(1.4, 1.0, 0.6), w=(0.55, 0.3, 0.15)):
    out = np.zeros((S, S), np.float32)
    for i, (b, ww) in enumerate(zip(betas, w)):
        out += ww * (up(noise(1024, b, seed + i)) if b > 0.8 else fine(seed + i, b))
    return (out - out.min()) / (out.max() - out.min())


def normal(h, k):
    gy, gx = np.gradient(h)
    n = np.stack([-gx * k, gy * k, np.ones_like(h)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return (n * 0.5 + 0.5) * 255


def save(arr, name, alpha):
    TEXDIR.mkdir(parents=True, exist_ok=True); WORK.mkdir(parents=True, exist_ok=True)
    a = np.clip(arr, 0, 255).astype(np.uint8)
    tmp = WORK / (name + '.png'); Image.fromarray(a, 'RGBA' if alpha else 'RGB').save(tmp)
    subprocess.run(['convert', str(tmp), '-define', f'dds:compression={"dxt5" if alpha else "dxt1"}', '-define', 'dds:mipmaps=12', str(TEXDIR / name)], check=True)
    tmp.unlink()
    return TEXREL + name


def draw_mask(fn, blur=0.0):
    im = Image.new('L', (S, S), 0); fn(ImageDraw.Draw(im))
    if blur: im = im.filter(ImageFilter.GaussianBlur(blur))
    return np.asarray(im, np.float32) / 255


# ---------------------------------------------------------------- the materials
def glass(name, tint, alpha0, seed):
    """blown glass: near clear, faint draw streaks running round it, seed bubbles, a little thicker in spots"""
    streak = up(noise(1024, 1.4, seed, aniso=(0.08, 1.0)))
    f = fine(seed + 1, 0.7)
    r = np.random.default_rng(seed)
    def bub(d):
        for _ in range(260):
            x, y, rr = r.uniform(0, S), r.uniform(0, S), r.uniform(4, 14)
            for ox in (-S, 0, S):
                d.ellipse([x + ox - rr, y - rr, x + ox + rr, y + rr], outline=255, width=2)
    b = draw_mask(bub, 0.6)
    a = np.clip(alpha0 + 0.07 * (streak - 0.5) + 0.25 * b, 0, 1)
    col = np.array(tint)[None, None] * 255 * (0.9 + 0.14 * f[..., None]) + 28 * b[..., None]
    return save(np.dstack([col, a * 255]), f'fl4k_glass_{name}_d.dds', True)


def white():
    """a plain light (the glass's edge catching the light: tools/flaskref.py rim)"""
    return save(np.full((64, 64, 3), 255.0), 'fl4k_white.dds', False)


def glass_n():
    streak = up(noise(1024, 1.4, 501, aniso=(0.08, 1.0)))
    return save(normal(streak * 2.0 + fine(502, 0.7) * 0.15, 3.0), 'fl4k_glass_n.dds', False)


def cork():
    n = multi(511); p = fine(514, 0.5)
    pores = np.clip((0.4 - p) * 5, 0, 1)
    lum = (0.7 + 0.5 * (n - 0.5) + 0.25 * (fine(516, 0.9) - 0.5)) * (1 - 0.6 * pores)
    col = np.dstack([170 * lum, 124 * lum, 80 * lum])
    return save(col, 'fl4k_cork_d.dds', False), save(normal(n * 1.5 - pores * 2.0, 4.0), 'fl4k_cork_n.dds', False)


def bone():
    """dragon bone: old ivory, grain running along it, fine crazing cracks, darker pits"""
    grain = up(noise(1024, 1.3, 521, aniso=(1.0, 0.12)))
    n = multi(522); f = fine(525, 0.55)
    crk = np.exp(-((np.abs(np.sin(up(noise(512, 2.0, 526)) * 30.0))) / 0.05) ** 2) * np.clip((n - 0.35) * 3, 0, 1)
    pits = np.clip((0.25 - f) * 6, 0, 1)
    grain2 = fine(527, 0.9)
    crk = np.clip(crk * 1.6, 0, 1)
    lum = 0.5 + 0.35 * grain + 0.2 * (n - 0.5) + 0.15 * (grain2 - 0.5) - 0.45 * crk - 0.35 * pits
    col = np.dstack([232 * lum, 214 * lum, 178 * lum])
    h = grain * 1.2 + n - crk * 2.0 - pits * 1.5
    return save(col, 'fl4k_bone_d.dds', False), save(normal(h, 5.0), 'fl4k_bone_n.dds', False)


def iron():
    """wrought iron bands: dark, hammer-dimpled, a bloom of rust in the low spots"""
    n = multi(531); f = fine(534, 0.6)
    dimple = up(noise(1024, 1.6, 535))
    rust = np.clip((n - 0.62) * 3.5, 0, 1)
    lum = 0.3 + 0.15 * dimple + 0.06 * f
    col = np.dstack([lum * 150, lum * 148, lum * 152]) * (1 - rust[..., None]) + np.dstack([120 + 40 * f, 62 + 20 * f, 30 + 10 * f]) * rust[..., None]
    return save(col, 'fl4k_iron_d.dds', False), save(normal(dimple * 1.5 + f * 0.4 - rust * 0.5, 4.0), 'fl4k_iron_n.dds', False)


def knot():
    """the Nordic knot-work band (Draugr's Breath): an interlaced braid running round, carved in pale glazed clay, ice-blue in its
    grooves"""
    u, v = np.meshgrid(np.arange(S, dtype=np.float32) / S, np.arange(S, dtype=np.float32) / S)
    k = 2
    ph = 2 * np.pi * u * k
    aa = 2.5 / S                                              # (edges a few texels wide: crisp, never soft)
    def strand(sign):
        c = 0.5 + sign * 0.27 * np.sin(ph)
        slope = np.abs(sign * 0.27 * np.cos(ph) * 2 * np.pi * k) + 1e-6
        d = np.abs(v - c) / np.sqrt(1 + slope ** 2)          # (true distance across the strand)
        body = np.clip((0.05 - d) / aa, 0, 1)
        rim_ = np.clip((0.075 - np.abs(d - 0.075)) / aa, 0, 1) * 0 + np.clip(1 - np.abs(d - 0.04) / (2 * aa), 0, 1)
        return body, rim_, d
    b1, r1, d1 = strand(1); b2, r2, d2 = strand(-1)
    over = (np.cos(ph) > 0)                                   # (which strand passes over at each crossing)
    top1 = np.where(over, b1, b1 * (1 - b2)); top2 = np.where(over, b2 * (1 - b1), b2)
    strand_ = np.clip(top1 + top2, 0, 1)
    rimline = np.clip(np.where(top1 > 0.5, r1, 0) + np.where(top2 > 0.5, r2, 0), 0, 1)
    edge = np.clip((0.035 - np.abs(v - 0.035)) / aa, 0, 1) + np.clip((0.035 - np.abs(v - 0.965)) / aa, 0, 1)
    n = multi(541); f = fine(543, 0.6)
    h = np.clip(strand_ + edge, 0, 1) - rimline * 0.35
    craze = np.exp(-((np.abs(np.sin(up(noise(512, 2.0, 544)) * 30.0))) / 0.03) ** 2) * 0.5
    base = np.array([214, 222, 224]) * (0.85 + 0.15 * n[..., None]) - craze[..., None] * 60
    groove = np.array([70, 128, 150])
    col = base * np.clip(h, 0, 1)[..., None] + groove * (1 - np.clip(h, 0, 1)[..., None]) * (0.8 + 0.3 * f[..., None]) - rimline[..., None] * 45
    return save(col, 'fl4k_knot_d.dds', False), save(normal(h * 2.0 + f * 0.2 - craze, 6.0), 'fl4k_knot_n.dds', False)


def brass():
    """Dwemer brass: warm gold-bronze, brushed, its engraved key-pattern lines, dark in the cuts"""
    u, v = np.meshgrid(np.arange(S) / S, np.arange(S) / S)
    br = up(noise(1024, 1.3, 551, aniso=(1.0, 0.06)))
    n = multi(552); f = fine(554, 0.6)
    # the Dwemer key pattern: stepped lines round and round
    k = 4
    gu = (u * k) % 1; gv = (v * 2) % 1
    cut = ((np.abs(gv - 0.5) < 0.04) | ((np.abs(gu - 0.5) < 0.035) & (np.abs(gv - 0.5) > 0.18)) | ((np.abs(gv - 0.2) < 0.03) & (gu > 0.5))).astype(np.float32)
    cut = np.asarray(Image.fromarray((cut * 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(1.2)), np.float32) / 255
    lum = 0.75 + 0.2 * br + 0.08 * n
    col = np.dstack([215 * lum, 160 * lum, 82 * lum]) * (1 - 0.7 * cut[..., None])
    patina = np.clip((n - 0.7) * 3, 0, 1)[..., None]
    col = col * (1 - patina * 0.4) + np.array([70, 110, 80]) * patina * 0.4
    return save(col, 'fl4k_brass_d.dds', False), save(normal(br * 0.6 - cut * 2.5 + f * 0.2, 5.0), 'fl4k_brass_n.dds', False)


def stone():
    """word-wall stone (the Thu'um band): grey granite, chisel marks, lichen in the low spots"""
    n = multi(561); f = fine(563, 0.55)
    chisel = up(noise(1024, 1.0, 564, aniso=(1.0, 0.3)))
    lichen = np.clip((n - 0.68) * 3.0, 0, 1)
    sp_ = fine(566, 0.3)
    specks = np.clip((sp_ - 0.62) * 6, 0, 1) - np.clip((0.35 - sp_) * 6, 0, 1)
    lum = 0.4 + 0.3 * (n - 0.5) + 0.12 * f + 0.18 * specks + 0.1 * (chisel - 0.5)
    col = np.dstack([lum * 205, lum * 205, lum * 200]) * (1 - lichen[..., None] * 0.5) + np.array([90, 100, 60]) * lichen[..., None] * 0.5
    return save(col, 'fl4k_stone_d.dds', False), save(normal(n * 1.2 + chisel * 0.6 + f * 0.4, 5.0), 'fl4k_stone_n.dds', False)


def rime():
    """frost crust: feathered rime crystals spreading over the glass, thick in drifts, clear between (alpha)"""
    n = multi(571); f = fine(573, 0.5)
    feather = np.clip((up(noise(1024, 0.9, 574)) - 0.45) * 3.0, 0, 1)
    # needle crystals: fine bright strokes in many directions
    r = np.random.default_rng(575)
    def needles(d):
        for _ in range(9000):
            x, y = r.uniform(0, S), r.uniform(0, S); a = r.uniform(0, np.pi); L = r.uniform(6, 26)
            d.line([x, y, x + L * math.cos(a), y + L * math.sin(a)], fill=int(r.uniform(140, 255)), width=1)
    nd = draw_mask(needles)
    cover = np.clip((n - 0.38) * 2.4, 0, 1) * (0.55 + 0.45 * feather)
    a = np.clip(cover * 0.85 + nd * cover * 0.6, 0, 1)
    col = np.dstack([np.full((S, S), 218), np.full((S, S), 234), np.full((S, S), 250)]) * (0.85 + 0.15 * f[..., None]) + nd[..., None] * 25
    return save(np.dstack([col, a * 235]), 'fl4k_rime_d.dds', True), save(normal(feather * 0.8 + nd * 0.6 + f * 0.3, 4.0), 'fl4k_rime_n.dds', False)


def crystal():
    """Aetherium: deep blue crystal, gold veins of light running through it (its glow the same, brighter)"""
    n = up(noise(512, 2.0, 581)); m = fine(582, 0.7)
    vein = np.exp(-((np.abs(np.sin(n * 10 * np.pi))) / 0.1) ** 2)
    base = np.dstack([60 + 45 * m, 110 + 50 * m, 175 + 55 * m])
    col = base * (1 - vein[..., None]) + np.array([240, 190, 100]) * vein[..., None]
    return (save(col, 'fl4k_crystal_d.dds', False), save(col * (0.3 + 0.4 * vein[..., None] + 0.2 * m[..., None]), 'fl4k_crystal_g.dds', False),
            save(normal(m * 0.5 + vein * 0.4, 2.5), 'fl4k_crystal_n.dds', False))


def embers():
    """the Dragonfire's liquid: dark molten red, bright ember cracks and fine sparks in it (its glow the cracks)"""
    n = up(noise(512, 2.0, 591)); m = fine(592, 0.6)
    warp = up(noise(512, 1.8, 593))
    crack = np.exp(-((np.abs(np.sin((n + 0.3 * warp) * 10 * np.pi))) / 0.12) ** 2)
    r = np.random.default_rng(594)
    sp = draw_mask(lambda d: [d.ellipse([x - s_, y - s_, x + s_, y + s_], fill=255) for x, y, s_ in zip(r.uniform(0, S, 700), r.uniform(0, S, 700), r.uniform(1.0, 3.0, 700))], 0.6)
    hot = np.clip(crack * 0.9 + sp, 0, 1)
    D = np.dstack([70 + 40 * m, 18 + 10 * m, 8 + 4 * m]) * (1 - hot[..., None]) + np.array([150, 70, 30]) * hot[..., None]   # (unlit it is dark molten; its glow lights the cracks)
    G = np.dstack([255 * hot, 150 * hot + 40 * hot ** 2, 50 * hot ** 3]) + np.dstack([70 * m, 18 * m, 0 * m])
    return save(D, 'fl4k_embers_d.dds', False), save(G, 'fl4k_embers_g.dds', False)


def runes():
    """the Thu'um's etching: dragon-script - claw-strike glyphs (slashes, hooks and dots, the word walls' own kind of writing) cut in
    rows round the glass. White on black: its light where the script is"""
    r = np.random.default_rng(601)
    def write(d):
        rows, cols = 4, 8
        for i in range(rows):
            for j in range(cols):
                cx, cy = (j + 0.5) * S / cols, (i + 0.5) * S / rows
                sz = S / cols * 0.36
                for _ in range(int(r.integers(2, 5))):     # (each glyph two to four claw strikes)
                    a = r.choice([math.pi / 4, -math.pi / 4, math.pi / 2, math.pi / 3, -math.pi / 3])
                    ox, oy = r.uniform(-0.5, 0.5) * sz, r.uniform(-0.6, 0.6) * sz
                    L = r.uniform(0.6, 1.3) * sz
                    x0, y0 = cx + ox - math.cos(a) * L / 2, cy + oy - math.sin(a) * L / 2
                    d.line([x0, y0, x0 + math.cos(a) * L, y0 + math.sin(a) * L], fill=255, width=int(sz * 0.14))
                if r.random() < 0.6:
                    dx, dy = r.uniform(-0.5, 0.5) * sz, r.uniform(-0.9, -0.6) * sz
                    d.ellipse([cx + dx - sz * 0.1, cy + dy - sz * 0.1, cx + dx + sz * 0.1, cy + dy + sz * 0.1], fill=255)
    m = draw_mask(write, 1.0)
    return save(np.dstack([m * 255, m * 255, m * 255]), 'fl4k_runes_g.dds', False)


def glints():
    """the glass alight (Tier II on): no soft glow - fine bright glints and caustic threads over the glass (additive, its alpha)"""
    n = 2048
    r = np.random.default_rng(611)
    im = Image.new('L', (n, n), 0); d = ImageDraw.Draw(im)
    for _ in range(1600):
        x, y, s_ = r.uniform(0, n), r.uniform(0, n), r.uniform(0.8, 2.2)
        d.ellipse([x - s_, y - s_, x + s_, y + s_], fill=int(r.uniform(150, 255)))
    g = np.asarray(im, np.float32) / 255
    ca = noise(512, 2.0, 612); ca = np.tile(ca, (4, 4))
    thread = np.exp(-((np.abs(np.sin(ca * 18 * np.pi))) / 0.025) ** 2) * 0.55
    a = np.clip(g + thread, 0, 1)
    TEXDIR.mkdir(parents=True, exist_ok=True)
    return save(np.dstack([np.full((n, n, 3), 255), a * 255]), 'fl4k_glints.dds', True)


def arcs():
    """the Stormcaller's light inside: thin forking arcs of lightning (sharp contour lines of a smooth field, branching), white-blue"""
    n = up(noise(512, 2.1, 621)); m = up(noise(512, 1.6, 622))
    line = np.exp(-((np.abs(np.sin(n * 9 * np.pi))) / 0.06) ** 2) * np.clip((m - 0.25) * 3, 0, 1)
    core = np.exp(-((np.abs(np.sin(n * 9 * np.pi))) / 0.015) ** 2) * np.clip((m - 0.4) * 3, 0, 1)
    return save(np.dstack([180 * line + 75 * core, 200 * line + 55 * core, 255 * line]), 'fl4k_arcs_g.dds', False)


def wind():
    """the Thu'um's shout-wind: thin pale streamlines flowing round (sharp, never a haze)"""
    n = up(noise(512, 2.2, 631))
    sl = np.exp(-((np.abs(np.sin((n * 5 + np.arange(S)[None, :] / S * 2) * np.pi * 2))) / 0.05) ** 2)
    m = up(noise(512, 1.5, 632))
    a = sl * np.clip((m - 0.15) * 2.0, 0, 1)
    return save(np.dstack([235 * a, 242 * a, 255 * a]), 'fl4k_wind_g.dds', False)


def void():
    """the Gravewell's rift inside: a sharp spiral of dark arms drawing in (alpha), violet light along their edges (glow)"""
    n = 2048
    u, v = np.meshgrid((np.arange(n) + 0.5) / n - 0.5, (np.arange(n) + 0.5) / n - 0.5)
    r = np.hypot(u, v) * 2; th = np.arctan2(v, u)
    w = noise(512, 2.0, 641); w = np.asarray(Image.fromarray(w, 'F').resize((n, n), Image.BICUBIC), np.float32)
    arm = np.sin(3 * th + 8.0 * np.log(r + 0.04) + w * 2.0)
    dark = np.clip((arm + 0.2) * 4, 0, 1) * np.clip((1.0 - r) * 5, 0, 1)
    edge = np.exp(-(arm / 0.06) ** 2) * np.clip((1.0 - r) * 5, 0, 1) * np.clip(r * 6, 0, 1)
    a = np.clip(dark + np.clip((0.18 - r) * 12, 0, 1), 0, 1)
    D = save(np.dstack([np.full((n, n, 3), 5), a * 255]), 'fl4k_void_d.dds', True)
    G = save(np.dstack([150 * edge, 70 * edge, 255 * edge]), 'fl4k_void_g.dds', False)
    return D, G


def cloud():
    """the Stormcaller's storm cloud: billowing cauliflower lobes with defined edges, lit on top, dark beneath (alpha its body)"""
    n = 2048
    u, v = np.meshgrid((np.arange(n) + 0.5) / n - 0.5, (np.arange(n) + 0.5) / n - 0.5)
    b = noise(512, 1.6, 651); b = np.asarray(Image.fromarray(b, 'F').resize((n, n), Image.BICUBIC), np.float32)
    f = noise(1024, 1.0, 652); f = np.tile(f, (2, 2))
    shape = (1.0 - np.hypot(u * 1.1, v * 1.9) * 2.4) + (b - 0.5) * 0.9 + (f - 0.5) * 0.18
    a = np.clip(shape * 9, 0, 1)
    lit = np.clip(0.35 + (-v) * 1.2 + (b - 0.5) * 0.8 + (f - 0.5) * 0.35, 0.12, 1.0)
    col = np.dstack([lit * 200, lit * 206, lit * 222])
    return save(np.dstack([col, a * 245]), 'fl4k_cloud_d.dds', True)


def cloth():
    """coarse linen rag: a plain weave at full resolution (every thread), frayed tones, soot and oil stains"""
    u, v = np.meshgrid(np.arange(S, dtype=np.float32) / S, np.arange(S, dtype=np.float32) / S)
    f = 160
    wu = np.sin(2 * np.pi * u * f); wv = np.sin(2 * np.pi * v * f)
    weave = 0.5 + 0.25 * wu * np.sign(np.sin(np.pi * v * f)) + 0.25 * wv * np.sign(np.sin(np.pi * u * f))
    st = multi(661); g = fine(663, 0.7)
    lum = (0.7 + 0.3 * weave) * (0.85 + 0.25 * g)
    col = np.dstack([200 * lum, 183 * lum, 148 * lum])
    stain = np.clip((st - 0.55) * 3, 0, 1)[..., None]
    col = col * (1 - 0.5 * stain) + np.array([60, 44, 28]) * 0.5 * stain
    return save(col, 'fl4k_cloth_d.dds', False), save(normal(weave * 1.0 + g * 0.3, 3.5), 'fl4k_cloth_n.dds', False)


def liquid():
    """(Noah, Dec 9: "make them in the actual bottle where the liquid is ... The swirling liquid ... Make the liquid glow") the swirling
    liquid: _d its body (light-grey flowing bands, tinted per flask in game; alpha a deep translucent fill), _g its glow - thin bright
    filaments of the swirl, sharp (never a soft blob)"""
    v = np.arange(S, dtype=np.float32)[:, None] / S + np.zeros((1, S), np.float32)
    def smooth(seed):
        a = up(noise(512, 2.4, seed)); return (a - a.min()) / (a.max() - a.min())
    n1 = smooth(711); n2 = smooth(713)
    ph = v * 6 + n1 * 2.6 + n2 * 1.1
    band = 0.5 + 0.5 * np.sin(2 * np.pi * ph)
    lum = 0.55 + 0.35 * band
    D = save(np.dstack([lum * 235, lum * 235, lum * 235, np.full((S, S), 205)]), 'fl4k_liquid_d.dds', True)
    f = np.abs(np.sin(np.pi * (ph * 1.5 + n2 * 0.7)))
    fil = np.clip(1 - f / 0.3, 0, 1) ** 1.3 + 0.35 * np.clip(1 - np.abs(np.sin(np.pi * (ph * 3.0 + 0.5))) / 0.15, 0, 1)
    g = np.clip(fil * (0.45 + 0.55 * smooth(719)), 0, 1) * 255
    G = save(np.dstack([g, g, g]), 'fl4k_liquid_g.dds', False)
    return D, G


def make():
    out = {}
    out['glass_n'] = glass_n()
    for key, tint, al in (('dragonfire', (1.0, 0.7, 0.42), 0.3), ('storm', (0.82, 0.88, 0.95), 0.1), ('draugr', (0.78, 0.9, 1.0), 0.28),
                          ('aetherium', (0.85, 0.92, 0.95), 0.14), ('gravewell', (0.06, 0.05, 0.08), 0.78), ('thuum', (0.4, 0.42, 0.46), 0.38)):
        out['glass_' + key] = glass(key, tint, al, 400 + len(key))
    out['cork'] = cork(); out['bone'] = bone(); out['iron'] = iron(); out['knot'] = knot(); out['brass'] = brass(); out['stone'] = stone()
    out['rime'] = rime(); out['crystal'] = crystal(); out['embers'] = embers(); out['runes'] = runes(); out['glints'] = glints()
    out['cloth'] = cloth(); out['liquid'] = liquid(); out['arcs'] = arcs(); out['wind'] = wind(); out['void'] = void(); out['cloud'] = cloud()
    return out


if __name__ == '__main__':
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == 'glass_thick':   # (Noah, Dec 9, 19:47: "make the flasks glass not as transparent it's literally invisible" - "Like real thick glass")
        print(glass('thick', (0.86, 0.9, 0.93), 0.2, 431), glass('draugr', (0.78, 0.9, 1.0), 0.32, 400 + 6), white()); sys.exit()
    if len(sys.argv) > 1 and sys.argv[1] == 'glass_thuum': print(glass('thuum', (0.4, 0.42, 0.46), 0.38, 400 + 5)); sys.exit()
    print(make() if len(sys.argv) < 2 else {k: globals()[k]() for k in sys.argv[1:]})
