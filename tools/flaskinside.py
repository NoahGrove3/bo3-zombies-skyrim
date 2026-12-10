"""(Noah, Dec 9, after the Legendary particle clips: "Make the inside of the bottle have the cool animations" - his picks: "Each element
alive", "Nothing outside and the [cork] wisp should be gone", "Grows each tier")

Each flask's element moving inside its glass, drawn here as a 64-frame flipbook (8x8 cells of 512, a 4096 atlas) and laid over the
liquid's near side (tools/flaskref.py): each third of the belly shows one cell, so every frame joins itself round the bottle (all of
it periodic across), and fades out at the liquid's level and its foot.

  fin_dragonfire   flames licking up through the ember liquid, sparks of it rising
  fin_storm        small lightning bolts forking through the cloud, each a flicker of 2-4 frames
  fin_draugr       frost crystals growing out over the glass and mist drifting low round the gravestones
  fin_aetherium    fine golden sparks circling the crystal with short trails
  fin_gravewell    the void's arms turning in to a dark core, motes drawn down into it
  fin_thuum        dragon-script runes lighting one after another, the shout's wind streaming round

Every motion is a whole number of turns over the loop, so it never jumps when it starts again.

    python3 tools/flaskinside.py [keys] [--sheet out.jpg]
"""
import math, pathlib, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import flaskvessels as fv

C = 512               # one cell
N = 8                 # 8x8 cells, 64 frames
FR = N * N
ROOT = fv.ROOT
SHEETS = ROOT / 'build' / 'flaskinside'

yy, xx = np.mgrid[0:C, 0:C].astype(np.float32)
X = (xx + 0.5) / C           # 0..1 across (round the bottle: periodic)
Y = (yy + 0.5) / C           # 0 at the liquid's level, 1 at the foot


def fourier(seed, n, kx, ky, kt, amp_fall=1.0, int_y=False):
    """a field periodic in x (and in time), smooth in y: n random waves with whole-number x and time frequencies"""
    r = np.random.default_rng(seed)
    comps = []
    for i in range(n):
        fx = int(r.integers(1, kx + 1)) * (1 if r.random() < 0.5 else -1)
        fy = float(r.integers(1, int(ky) + 1)) if int_y else r.uniform(0.5, ky)
        ft = int(r.integers(-kt, kt + 1))
        ph = r.uniform(0, 2 * np.pi)
        a = (1.0 / (abs(fx) + fy)) ** amp_fall
        comps.append((fx, fy, ft, ph, a))
    tot = sum(c[4] for c in comps)

    def at(t, x=X, y=Y):
        f = np.zeros_like(x)
        for fx, fy, ft, ph, a in comps:
            f += a * np.cos(2 * np.pi * (fx * x + fy * y + ft * t) + ph)
        return f / tot
    return at


def ramp(v, stops):
    """a colour ramp: stops [(value, (r, g, b)), ...]"""
    v = np.clip(v, 0, 1); out = np.zeros(v.shape + (3,), np.float32)
    xs = [s[0] for s in stops]
    for c in range(3): out[..., c] = np.interp(v, xs, [s[1][c] for s in stops])
    return out


def edge(level_fade=0.10, foot_fade=0.18):
    """faded at the liquid's level (top) and its foot (bottom)"""
    return np.clip(Y / level_fade, 0, 1) * np.clip((1 - Y) / foot_fade, 0, 1)


_LINES = []


def glow_line(img, pts, core, halo, width=1.6, glow=7.0):
    """a crisp line (its core) with a soft light round it, periodic across - gathered, and drawn all at once by flush(img)"""
    _LINES.append((pts, core, halo, width, glow))


def flush(img):
    """every gathered line drawn into the float image: the cores crisp, each glow's halo blurred once"""
    if not _LINES: return img
    cores = Image.new('RGB', (C * 3, C)); dc = ImageDraw.Draw(cores)
    halos = {}
    for pts, core, halo, width, glow in _LINES:
        sh = [(x * C + C, y * C) for x, y in pts]
        hc = tuple(int(min(255, v)) for v in halo)
        if glow not in halos: halos[glow] = Image.new('RGB', (C * 3, C))
        dh = ImageDraw.Draw(halos[glow])
        for off in (-C, 0, C):
            seg = [(x + off, y) for x, y in sh]
            if max(hc) > 0: dh.line(seg, fill=hc, width=max(1, int(round(width))) + 1)
            dc.line(seg, fill=tuple(int(min(255, v)) for v in core), width=max(1, int(round(width))))
    img += np.asarray(cores, np.float32)[:, C:2 * C]
    for glow, h in halos.items():
        img += np.asarray(h.filter(ImageFilter.GaussianBlur(glow)), np.float32)[:, C:2 * C] * 2.2
    _LINES.clear()
    return img


def dot(img, x, y, rad, col):
    """a fine spark (a pinpoint, not a ball): a sharp core a few pixels across"""
    d = np.minimum(np.abs(X - x), 1 - np.abs(X - x)) * C; e = (Y - y) * C
    r2 = (d * d + e * e) / (rad * rad)
    img += np.exp(-r2)[..., None] * np.array(col)


# ------------------------------------------------------------------ each element
def dragonfire(f):
    t = f / FR
    warp = fourier(11, 18, 5, 3, 2)
    n1 = fourier(12, 28, 9, 6, 0, 1.2, int_y=True)
    # (rising: the field scrolls up a whole number of its own periods each loop - its y waves re-drawn periodic in y for that)
    ys = (Y + t * 2.0) % 1.0
    w = warp(t) * 0.12
    n2 = fourier(14, 40, 26, 14, 0, 0.8, int_y=True)
    n = (n1(0, X + w, ys) * 0.62 + n2(0, X + w * 1.6, (Y + t * 4.0) % 1.0) * 0.38) * 0.5 + 0.5
    base = np.clip(1.25 - (1 - Y) * 0.95, 0, 1) ** 1.3                 # (the flames rooted low, licking up)
    heat = np.clip((n - 0.5) * 3.2 * base + base * 0.55 - 0.05, 0, 1) ** 1.25
    img = ramp(heat, [(0, (0, 0, 0)), (0.2, (90, 10, 0)), (0.45, (230, 70, 5)), (0.7, (255, 150, 30)), (1, (255, 225, 140))])
    r = np.random.default_rng(13)
    for i in range(26):                                           # (embers rising: one lap of the height each loop, or two)
        x0, y0, laps = r.uniform(0, 1), r.uniform(0, 1), int(r.integers(1, 3))
        y = 1 - ((y0 + t * laps) % 1.0); x = (x0 + 0.03 * math.sin(2 * math.pi * (t * 2 + y0))) % 1
        dot(img, x, y, r.uniform(1.2, 2.0), (255, 190, 90))
    return img * edge()[..., None]


def bolt(r, x0, y0, x1, y1, depth=5, rough=0.22):
    pts = [(x0, y0), (x1, y1)]
    for _ in range(depth):
        out = [pts[0]]
        for (a, b), (c, d) in zip(pts, pts[1:]):
            L = math.hypot(c - a, d - b); mx, my = (a + c) / 2, (b + d) / 2
            nx, ny = -(d - b) / (L + 1e-9), (c - a) / (L + 1e-9); o = r.normal(0, rough) * L
            out += [(mx + nx * o, my + ny * o), (c, d)]
        pts = out
    return pts


def storm(f):
    t = f / FR
    cloud = fourier(21, 22, 6, 4, 1)
    img = ramp(np.clip(cloud(t) * 0.5 + 0.5, 0, 1) ** 2, [(0, (0, 0, 0)), (1, (30, 45, 90))])   # (the cloud's faint light)
    r = np.random.default_rng(1000 + f // 3)                         # (each bolt lives 3 frames: a flicker)
    for k in range(int(r.integers(1, 4))):
        x0 = r.uniform(0, 1); y0 = r.uniform(0.05, 0.3); L = r.uniform(0.35, 0.7); ang = r.uniform(-0.5, 0.5)
        main = bolt(r, x0, y0, x0 + math.sin(ang) * L * 0.6, y0 + math.cos(ang) * L)
        fl = 1.0 if f % 3 != 2 else 0.45
        glow_line(img, main, (235 * fl, 240 * fl, 255 * fl), (70 * fl, 110 * fl, 255 * fl), 1.8, 6.0)
        for _ in range(int(r.integers(1, 4))):                       # (its forks)
            a, b = main[int(r.integers(4, len(main) - 4))]
            br = bolt(r, a, b, a + r.uniform(-0.15, 0.15), b + r.uniform(0.08, 0.2), 4)
            glow_line(img, br, (190 * fl, 205 * fl, 255 * fl), (50 * fl, 80 * fl, 220 * fl), 1.0, 4.0)
    return flush(img) * edge(0.08, 0.12)[..., None]


def fern(r, x, y, ang, L, depth, g, out):
    """a frost fern: a stem with needles at 60 degrees, each needle a smaller fern - grown to g (0..1) of its length"""
    if depth < 0 or L < 0.006: return
    l = L * g
    x1, y1 = x + math.cos(ang) * l, y + math.sin(ang) * l
    out.append(((x, y), (x1, y1), depth))
    n = 4 if depth >= 2 else 3
    for i in range(1, n + 1):
        s_ = i / (n + 1)
        if s_ * L > l: break
        bx, by = x + math.cos(ang) * L * s_, y + math.sin(ang) * L * s_
        gg = min(1.0, (l - s_ * L) / (L * 0.5))
        for side in (-1, 1):
            fern(r, bx, by, ang + side * (math.pi / 3 + r.uniform(-0.08, 0.08)), L * 0.42 * (1 - s_ * 0.5), depth - 1, gg, out)


def draugr(f):
    t = f / FR
    mist = fourier(31, 26, 6, 9, 1)
    m = np.clip(mist(t, (X + t) % 1.0, Y * 2.5) * 0.5 + 0.5, 0, 1) ** 1.5
    low = np.clip((Y - 0.4) / 0.45, 0, 1)                            # (mist drifting low, round the stones)
    img = ramp(m * low * 1.3, [(0, (0, 0, 0)), (0.5, (35, 60, 100)), (1, (140, 190, 245))])
    # frost ferns growing up the glass from its foot over the loop, then thawing back (grow 0..0.6, hold, fade)
    g = min(1.0, t / 0.6); fade = 1.0 if t < 0.82 else max(0.0, 1 - (t - 0.82) / 0.18)
    r = np.random.default_rng(33)
    segs = []
    for i in range(7):
        fern(r, r.uniform(0, 1), 1.0, -math.pi / 2 + r.uniform(-0.5, 0.5), r.uniform(0.28, 0.45), 3, g, segs)
    for (a_, b_), (c_, d_), dp in segs:
        k = fade * (0.6 + 0.13 * dp)
        glow_line(img, [(a_, b_), (c_, d_)], (205 * k, 230 * k, 255 * k), (30 * k, 60 * k, 120 * k), 1.0 + 0.4 * dp, 2.0)
    return flush(img) * edge(0.08, 0.04)[..., None]


def aetherium(f):
    t = f / FR
    img = np.zeros((C, C, 3), np.float32)
    r = np.random.default_rng(41)
    for i in range(34):                                               # (sparks circling: whole laps round each loop)
        x0, laps = r.uniform(0, 1), int(r.integers(1, 3)) * (1 if i % 2 else -1)
        yc, amp, ph = r.uniform(0.25, 0.8), r.uniform(0.02, 0.08), r.uniform(0, 2 * np.pi)
        pos = lambda tt: ((x0 + tt * laps) % 1.0, yc + amp * math.sin(2 * math.pi * 2 * tt + ph))
        for k in range(8):                                            # (its trail: one unbroken streak, fading behind it)
            p0, p1 = pos(t - k * 0.004 * abs(laps)), pos(t - (k + 1) * 0.004 * abs(laps))
            if abs(p0[0] - p1[0]) > 0.5: continue
            w = (1 - k / 8) ** 1.5
            glow_line(img, [p0, p1], (255 * w, 210 * w, 120 * w), (60 * w, 40 * w, 5 * w), 1.4, 1.5)
        dot(img, *pos(t), 1.5, (255, 240, 190))
    shim = fourier(42, 14, 6, 2, 1)
    s = np.clip(shim(t) * 0.5 + 0.5, 0, 1) ** 3
    img += ramp(s, [(0, (0, 0, 0)), (1, (90, 70, 25))])
    return flush(img) * edge(0.12, 0.15)[..., None]


def gravewell(f):
    t = f / FR
    dx = X - 0.5; dy = (Y - 0.55) * 1.0
    rr = np.hypot(dx, dy) + 1e-4; th = np.arctan2(dy, dx)
    # (three arms on a log spiral turning in: one whole turn each loop)
    arms = np.cos(3 * (th + 2 * np.pi * t) + 9.0 * np.log(rr))
    turb = fourier(51, 16, 6, 4, 1)(t) * 0.35
    v = np.clip((arms * 0.5 + 0.5 + turb) * np.clip(1.4 - rr * 3.0, 0, 1), 0, 1) ** 1.6
    core = np.clip(1 - rr / 0.07, 0, 1)                               # (the dark core: no light at the middle)
    img = ramp(v * (1 - core), [(0, (0, 0, 0)), (0.4, (70, 10, 120)), (0.8, (170, 70, 255)), (1, (235, 200, 255))])
    r = np.random.default_rng(53)
    for i in range(18):                                               # (motes drawn down into it)
        a0, laps = r.uniform(0, 2 * np.pi), int(r.integers(1, 3))
        ph = (r.uniform(0, 1) + t * laps) % 1.0
        rad = 0.42 * (1 - ph); a = a0 + 2 * np.pi * ph * 1.5
        dot(img, 0.5 + math.cos(a) * rad, 0.55 + math.sin(a) * rad, 1.4, (210 * (1 - ph), 160 * (1 - ph), 255 * (1 - ph)))
    return img * edge(0.08, 0.1)[..., None]


RUNES = [  # (dragon-script-like glyphs: claw-strokes, in a 1x1 box)
    [((0.2, 0.1), (0.5, 0.9)), ((0.8, 0.1), (0.5, 0.9)), ((0.35, 0.5), (0.65, 0.5))],
    [((0.5, 0.05), (0.5, 0.95)), ((0.2, 0.3), (0.5, 0.55)), ((0.8, 0.3), (0.5, 0.55))],
    [((0.2, 0.9), (0.5, 0.1)), ((0.5, 0.1), (0.8, 0.9)), ((0.3, 0.7), (0.7, 0.7)), ((0.5, 0.45), (0.5, 0.6))],
    [((0.25, 0.1), (0.75, 0.1)), ((0.5, 0.1), (0.3, 0.9)), ((0.5, 0.1), (0.7, 0.9))],
    [((0.2, 0.2), (0.8, 0.8)), ((0.8, 0.2), (0.2, 0.8)), ((0.5, 0.05), (0.5, 0.3))],
    [((0.3, 0.1), (0.3, 0.9)), ((0.3, 0.5), (0.8, 0.2)), ((0.3, 0.5), (0.8, 0.8))],
]


def thuum(f):
    t = f / FR
    wind = fourier(61, 24, 3, 3, 2)
    s = np.clip(wind(t, (X + t * 2) % 1.0, Y * 7.0) * 0.5 + 0.5, 0, 1) ** 4   # (streaming round: two laps a loop)
    img = ramp(s, [(0, (0, 0, 0)), (1, (120, 140, 170))])
    # the runes round the belly, lighting one after another (each in turn, then dimming)
    for i, glyph in enumerate(RUNES):
        cx = (i + 0.5) / len(RUNES); cy = 0.5; sz = 0.15
        on = (t * len(RUNES) - i) % len(RUNES); k = max(0.0, 1 - on / 2.0) if on < 2 else 0.0
        k = 0.18 + 0.82 * k
        for (a, b), (c, d) in glyph:
            glow_line(img, [(cx + (a - 0.5) * sz, cy + (b - 0.5) * sz * 1.6), (cx + (c - 0.5) * sz, cy + (d - 0.5) * sz * 1.6)],
                      (230 * k, 240 * k, 255 * k), (90 * k, 130 * k, 220 * k), 2.2, 5.0)
    return flush(img) * edge(0.1, 0.12)[..., None]


def TEXREL(key):
    return fv.fl.TEXREL + f'fin_{key}.dds'


MAKE = dict(dragonfire=dragonfire, storm=storm, draugr=draugr, aetherium=aetherium, gravewell=gravewell, thuum=thuum)


def atlas(key):
    A = np.zeros((C * N, C * N, 3), np.float32)
    for f in range(FR):
        r, c = divmod(f, N)
        A[r * C:(r + 1) * C, c * C:(c + 1) * C] = MAKE[key](f)
    return np.clip(A, 0, 255)


def make(key):
    A = atlas(key)
    SHEETS.mkdir(parents=True, exist_ok=True)
    Image.fromarray(A.astype(np.uint8)).resize((1024, 1024)).save(SHEETS / f'fin_{key}_sheet.jpg')
    return fv.dds(A, f'fin_{key}.dds', False)


if __name__ == '__main__':
    keys = [a for a in sys.argv[1:] if a in MAKE] or list(MAKE)
    for k in keys: print(make(k))
