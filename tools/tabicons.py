"""(Noah, Nov 30, the Tab menu: "the animations for the icons should be very high quality with 4k effects and 60fps so it's smooth
and has a clean loop of the animation") the four medallions' signs - Skills, Items, Map, Magic - drawn ahead as flipbooks: 120 frames,
a 2 s loop at 60 fps (every motion in them turns a whole number of times in the loop, so its last frame runs on into its first),
each frame 256 px (crisp on a 4K screen, where a medallion's sign is under 200 px), drawn at twice that from distance fields - every
edge anti-aliased, every light a real falloff - and brought down.

    python3 tools/tabicons.py          -> assets/fx/Textures/CurseOfAlduin/ui/tabicon_<name>.dds (12 x 10 frames, DXT5)
                                          build/preview/live/tabicons.webp (the four at 128 px, for the workshop doc)

src/HudMenus.inl (TallyTween) shows frame floor(t * 60) % 120 of each."""
import io, math, pathlib, struct, sys
import numpy as np
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / 'assets' / 'fx' / 'Textures' / 'CurseOfAlduin' / 'ui'
DOC = ROOT / 'build' / 'preview' / 'live' / 'tabicons.webp'
COLS, ROWS, FPS = 12, 10, 60
N = COLS * ROWS            # (2 s)
F = 256                    # a frame
SS = 2                     # drawn at twice
R = F * SS
TAU = 2 * math.pi

# the canvas: x, y over [-1.15, 1.15], y down
_ax = (np.arange(R) + 0.5) / R * 2.3 - 1.15
X, Y = np.meshgrid(_ax, _ax)
PX = 2.3 / R               # a pixel


def rgb(h):
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (1, 3, 5)], np.float32)


GOLD, EMBER, INK, ACC = rgb('#e8c27a'), rgb('#ff7a3c'), rgb('#f4e6c8'), rgb('#ff9a52')


class Canvas:
    """premultiplied colour and coverage; solid shapes laid over, light added"""
    def __init__(self):
        self.c = np.zeros((R, R, 3), np.float32); self.a = np.zeros((R, R), np.float32)

    def over(self, cov, col):
        col = np.asarray(col, np.float32)
        if col.ndim == 1: col = col[None, None, :]
        self.c = self.c * (1 - cov[..., None]) + col * cov[..., None]
        self.a = self.a * (1 - cov) + cov

    def light(self, amt, col):
        col = np.asarray(col, np.float32)
        if col.ndim == 1: col = col[None, None, :]
        self.c += col * amt[..., None]
        self.a = np.clip(self.a + amt * 0.85, 0, 1)

    def frame(self):
        """down to the frame (a box average of SS x SS), straight alpha, the light's overbright folded to white"""
        c = self.c.reshape(F, SS, F, SS, 3).mean((1, 3)); a = self.a.reshape(F, SS, F, SS).mean((1, 3))
        hot = np.clip(c.max(-1) - 1.0, 0, None)[..., None]
        c = np.clip(c + hot * 0.6, 0, None)
        s = np.where(a[..., None] > 1e-4, c / np.maximum(a[..., None], 1e-4), 0)
        s = s / np.maximum(1.0, s.max(-1, keepdims=True))
        return np.dstack([np.clip(s, 0, 1), np.clip(a, 0, 1)])


# ---------------------------------------------------------------- distances
def d_seg(ax, ay, bx, by):
    vx, vy = bx - ax, by - ay
    t = np.clip(((X - ax) * vx + (Y - ay) * vy) / max(vx * vx + vy * vy, 1e-9), 0, 1)
    return np.hypot(X - ax - vx * t, Y - ay - vy * t)


def d_circle(cx, cy, r):
    return np.hypot(X - cx, Y - cy) - r


def d_poly(pts):
    """signed: inside negative"""
    d = np.full(X.shape, 1e9, np.float32); inside = np.zeros(X.shape, bool)
    n = len(pts)
    for i in range(n):
        (ax, ay), (bx, by) = pts[i], pts[(i + 1) % n]
        d = np.minimum(d, d_seg(ax, ay, bx, by))
        cond = ((ay > Y) != (by > Y)) & (X < (bx - ax) * (Y - ay) / ((by - ay) + 1e-12) + ax)
        inside ^= cond
    return np.where(inside, -d, d)


def d_polyline(pts):
    d = np.full(X.shape, 1e9, np.float32)
    for (ax, ay), (bx, by) in zip(pts, pts[1:]): d = np.minimum(d, d_seg(ax, ay, bx, by))
    return d


def fill(d, soft=1.0):
    return np.clip(0.5 - d / (PX * soft), 0, 1)


def stroke(d, w):
    return fill(np.abs(d) - w / 2)


def glow(d, g, k=1.0):
    """a light's falloff from a shape: a bright gaussian body and a short soft tail (no long tails summing to a haze)"""
    q = np.maximum(d, 0) / g
    return k * (0.8 * np.exp(-q * q) + 0.2 * np.exp(-q / 2.5))


def rot(pts, an, cx=0.0, cy=0.0):
    c, s = math.cos(an), math.sin(an)
    return [(cx + (x - cx) * c - (y - cy) * s, cy + (x - cx) * s + (y - cy) * c) for x, y in pts]


def ss(a, b, x):
    t = min(max((x - a) / (b - a), 0.0), 1.0); return t * t * (3 - 2 * t)


def back_glow(cv, t, col, k=0.28, r=0.95):
    """the light the sign stands in, breathing once a loop"""
    cv.light(np.exp(-((X ** 2 + Y ** 2) / (r * r)) * 2.2) * k * (0.85 + 0.15 * math.cos(TAU * t)), col)


# ---------------------------------------------------------------- the four signs (t: 0..1 over the loop)
def skills(t):
    """three bars rising in turn like a skill climbing, each crowned with a spark as it peaks; embers drifting up off them"""
    cv = Canvas(); back_glow(cv, t, EMBER, 0.22)
    base = 0.62
    cv.over(stroke(d_seg(-0.82, base + 0.06, 0.82, base + 0.06), 0.05) * 0.8, GOLD * 0.8)
    for q in range(3):
        x = -0.5 + q * 0.5
        ph = 0.5 - 0.5 * math.cos(TAU * (t - q / 3.0))
        top = base - (0.42 + 0.22 * q) - 0.36 * ph
        d = d_seg(x, base, x, top) - 0.105
        grad = np.clip((base - Y) / (base - top + 1e-6), 0, 1)[..., None]
        col = EMBER * (1 - grad) * 0.75 + rgb('#ffd27a') * grad
        cv.over(fill(d), col)
        cv.over(stroke(d, 0.03) * 0.9, rgb('#3a1a08'))
        cv.over(fill(d_seg(x - 0.045, base - 0.03, x - 0.045, top + 0.03) - 0.02) * 0.35, rgb('#fff2d0'))   # (its sheen)
        cv.light(glow(d_circle(x, top - 0.02, 0.0), 0.05, 0.35 + 1.1 * ph ** 3), rgb('#ffd27a'))
        cv.light(glow(d_circle(x, top - 0.02, 0.0), 0.16, 0.25 * ph ** 2), EMBER)
    rng = np.random.default_rng(3)
    for i in range(22):   # the embers: each rises k times a loop
        k = int(rng.integers(1, 3)); ph0 = rng.random(); x0 = rng.uniform(-0.75, 0.75)
        u = (t * k + ph0) % 1.0
        y = base - 0.1 - u * 1.55
        x = x0 + 0.08 * math.sin(TAU * (u * 2 + ph0))
        a = math.sin(math.pi * u) ** 1.5
        cv.light(glow(d_circle(x, y, 0.0), 0.012, 1.4 * a), rgb('#ffd9a0'))
        cv.light(glow(d_circle(x, y, 0.0), 0.05, 0.25 * a), EMBER)
    return cv.frame()


def magic(t):
    """an arcane circle turning round a living flame: the rune ring one way, the star the other, sparks orbiting with their trails"""
    cv = Canvas(); back_glow(cv, t, rgb('#6a7dff'), 0.35, 1.05)
    blue, violet, white = rgb('#96beff'), rgb('#be96ff'), rgb('#f6f2ff')
    a1 = TAU / 8 * t           # (the rune ring: an eighth of a turn a loop, its eight runes alike)
    ring = np.abs(d_circle(0, 0, 0.86))
    cv.light(glow(ring, 0.012, 0.9) + glow(ring, 0.07, 0.18), blue)
    cv.light(glow(np.abs(d_circle(0, 0, 0.72)), 0.008, 0.55), blue)
    for q in range(8):
        an = a1 + q * TAU / 8
        cx, cy = math.cos(an) * 0.79, math.sin(an) * 0.79
        g = [(-0.05, -0.045), (0.0, 0.05), (0.05, -0.045)] if q % 2 else [(-0.045, 0.0), (0.0, -0.055), (0.045, 0.0), (0.0, 0.055)]
        g = rot([(cx + x, cy + y) for x, y in g], an + math.pi / 2, cx, cy)
        cv.light(glow(d_polyline(g + ([g[0]] if q % 2 == 0 else [])), 0.008, 0.95), white * 0.8 + blue * 0.4)
    for q in range(16):        # (the dashed inner ring the other way: a sixteenth a loop)
        an = -TAU / 16 * t + q * TAU / 16
        cv.light(glow(d_seg(math.cos(an) * 0.66, math.sin(an) * 0.66, math.cos(an + 0.22) * 0.66, math.sin(an + 0.22) * 0.66), 0.007, 0.6), violet)
    a2 = -TAU / 6 * t          # (the star: a sixth a loop)
    for k in range(2):
        tri = [(math.cos(a2 + k * math.pi + v * TAU / 3 - math.pi / 2) * 0.6, math.sin(a2 + k * math.pi + v * TAU / 3 - math.pi / 2) * 0.6) for v in range(3)]
        dd = d_polyline(tri + [tri[0]])
        cv.light(glow(dd, 0.008, 0.85) + glow(dd, 0.05, 0.12), violet)
    # the flame: a teardrop whose edge breathes with waves that turn whole times a loop
    sv = np.clip((0.3 - Y) / 0.95, 0, None)            # (0 at its foot, 1 at its tip)
    sway = (0.06 * np.sin(TAU * 2 * t + sv * 5.0) + 0.03 * np.sin(TAU * 3 * t - sv * 9.0)) * sv
    w = 0.27 * np.clip(1 - sv, 0, 1) ** 0.85 * (1 + 0.1 * math.sin(TAU * 4 * t) * 0)
    w = w * (1 + 0.07 * np.sin(TAU * 4 * t + sv * 3.0))
    dflame = np.where(sv >= 1, 1.0, np.abs(X - sway) - w)
    dflame = np.where(Y > 0.3, 1.0, dflame)
    dflame = np.minimum(dflame, np.hypot(X, (Y - 0.2) * 1.25) - 0.25)
    tongue = np.exp(-np.maximum(dflame, 0) / 0.03) * np.clip(1 - np.maximum(-dflame, 0) * 0, 0, 1)
    core = np.exp(-((X - sway * 0.3) ** 2 / 0.012 + (Y - 0.16) ** 2 / 0.05))
    cv.light(tongue * 0.55, rgb('#6a7dff')); cv.light(np.clip(-dflame / 0.18, 0, 1) * 0.8, violet); cv.light(core * 1.5, white)
    for k, (h, ww, f, col) in enumerate(((0.75, 0.15, 3, rgb('#c9b8ff')), (0.55, 0.09, 5, white))):   # (tongues within it, flickering)
        sk = np.clip((0.28 - Y) / h, 0, None)
        sw2 = (0.05 * np.sin(TAU * f * t + sk * 6.0 + k) + 0.02 * np.sin(TAU * (f + 1) * t - sk * 11.0)) * sk
        wk = ww * np.clip(1 - sk, 0, 1) ** 0.9 * (1 + 0.12 * np.sin(TAU * 2 * f * t + k))
        dk = np.where((sk >= 1) | (Y > 0.28), 1.0, np.abs(X - sw2) - wk)
        dk = np.minimum(dk, np.hypot(X, (Y - 0.2) * 1.3) - ww * 0.9)
        cv.light(np.clip(-dk / 0.06, 0, 1) * (0.5 + 0.2 * k) + glow(dk, 0.02, 0.25), col)
    for q in range(6):         # the sparks: once or twice round a loop, a trail behind each
        k = 1 + q % 2; ph0 = q / 6.0; ry = 0.9 + 0.04 * (q % 3)
        for j in range(9):
            u = t - j * 0.006
            an = TAU * (k * u + ph0)
            x, y = math.cos(an) * 1.0, math.sin(an) * ry * 0.92
            fade = (1 - j / 9) ** 2 * (0.55 + 0.45 * math.sin(TAU * (k * u + ph0) * 2) ** 2)
            cv.light(glow(d_circle(x, y, 0.0), 0.014 if j == 0 else 0.01, 1.3 * fade), white * 0.7 + blue * 0.5)
    return cv.frame()


def items(t):
    """the pack swaying on its strap, a gold coin flipping up out of it and back in, a glint running over the buckle (Nov 30: the
    pack drawn a little higher, so the whole sign sits on its medallion's centre)"""
    global Y
    Y0 = Y; Y = Y0 + 0.16
    try:
        return _items(t)
    finally:
        Y = Y0


def _items(t):
    cv = Canvas(); back_glow(cv, t, rgb('#ffcd5a'), 0.2)
    sw = 0.07 * math.sin(TAU * t)
    piv = (0.0, -0.55)
    body = rot([(-0.72, -0.18), (0.72, -0.18), (0.6, 0.78), (-0.6, 0.78)], sw, *piv)
    flap = rot([(-0.74, -0.2), (0.74, -0.2), (0.62, 0.22), (0.0, 0.32), (-0.62, 0.22)], sw, *piv)
    strap = rot([(math.cos(a) * 0.46, -0.18 - math.sin(a) * 0.58) for a in np.linspace(0, math.pi, 24)], sw, *piv)   # (its handle, a smooth arc)
    # (the coin behind the flap while it's in the pack: drawn first when low)
    u = (t * 1.0) % 1.0
    up = u < 0.55
    cu = u / 0.55
    cy = -0.1 - math.sin(math.pi * cu) * 0.66
    cx = 0.18 + 0.15 * cu
    spin = abs(math.cos(TAU * 2 * cu))

    def coin():
        if not up: return
        d = np.hypot((X - cx) / max(spin, 0.08), Y - cy) - 0.17
        cv.over(fill(d), rgb('#c8901e'))
        cv.over(fill(d + 0.035), rgb('#ffd35a') * (0.8 + 0.2 * spin))
        cv.over(stroke(d, 0.02), rgb('#6a4208'))
        cv.light(glow(d_circle(cx - 0.05 * spin, cy - 0.06, 0.0), 0.03, 0.9 * spin), rgb('#fff6d0'))
        if cu > 0.35 and cu < 0.65:   # (at the top of its flight: a star of light)
            k = math.sin(math.pi * (cu - 0.35) / 0.3)
            for an in (0.0, math.pi / 2):
                cv.light(glow(d_seg(cx + math.cos(an) * -0.3 * k, cy + math.sin(an) * -0.3 * k, cx + math.cos(an) * 0.3 * k, cy + math.sin(an) * 0.3 * k), 0.008, 1.2 * k), rgb('#fff2c0'))
    if up and cy > -0.2: coin()
    cv.over(stroke(d_polyline(strap), 0.075), rgb('#5a3418'))
    cv.over(stroke(d_polyline(strap), 0.02) * 0.6, GOLD * 0.7)
    db = d_poly(body)
    shade = np.clip((Y - (-0.2)) / 1.0, 0, 1)[..., None]
    cv.over(fill(db), rgb('#8a5426') * (1 - shade * 0.45))
    cv.over(stroke(db + 0.06, 0.018) * 0.55, GOLD)   # (its stitching line)
    cv.over(stroke(db, 0.035), rgb('#2a1608'))
    df = d_poly(flap)
    cv.over(fill(df), rgb('#a8682e'))
    cv.over(stroke(df, 0.035), rgb('#2a1608'))
    bx, by = rot([(0.0, 0.2)], sw, *piv)[0]
    dbk = np.maximum(np.abs(X - bx) - 0.11, np.abs(Y - by) - 0.09)
    cv.over(fill(dbk), GOLD); cv.over(stroke(dbk, 0.025), rgb('#5a3a08'))
    g = (t * 1.0) % 1.0   # (the glint across the buckle, once a loop)
    if 0.6 < g < 0.9:
        k = math.sin(math.pi * (g - 0.6) / 0.3)
        gx = bx - 0.12 + 0.24 * (g - 0.6) / 0.3
        cv.light(fill(dbk) * glow(d_seg(gx - 0.05, by + 0.1, gx + 0.05, by - 0.1), 0.01, 1.0) * k, rgb('#fffbe8'))
    if up and cy <= -0.2: coin()
    return cv.frame()


def mapsign(t):
    """the folded map, its route drawing itself dash by dash to the mark, the mark flaring, the needle swinging over it"""
    cv = Canvas(); back_glow(cv, t, EMBER, 0.18)
    xs = [-0.92, -0.31, 0.31, 0.92]
    top = [-0.62, -0.8, -0.62, -0.8]; bot = [0.72, 0.56, 0.72, 0.56]
    for i in range(3):
        pane = [(xs[i], top[i]), (xs[i + 1], top[i + 1]), (xs[i + 1], bot[i + 1]), (xs[i], bot[i])]
        tone = [0.92, 0.78, 0.9][i]
        cv.over(fill(d_poly(pane)), rgb('#d9c49a') * tone)
    outline = [(xs[0], top[0]), (xs[1], top[1]), (xs[2], top[2]), (xs[3], top[3]), (xs[3], bot[3]), (xs[2], bot[2]), (xs[1], bot[1]), (xs[0], bot[0])]
    cv.over(stroke(d_poly(outline), 0.04), rgb('#3a2412'))
    for i in (1, 2): cv.over(stroke(d_seg(xs[i], top[i], xs[i], bot[i]), 0.02) * 0.6, rgb('#3a2412'))
    for hx, hy, s in ((-0.62, -0.3, 0.16), (0.55, 0.3, 0.13)):   # (a few mountains, inked)
        cv.over(stroke(d_polyline([(hx - s, hy + s * 0.6), (hx, hy - s * 0.6), (hx + s, hy + s * 0.6)]), 0.022) * 0.7, rgb('#5a3a1c'))
    # the route: a curve from the left foot to the mark
    P = [(-0.68, 0.45), (-0.35, -0.55), (0.25, 0.55), (0.52, -0.28)]
    def bez(s):
        a = 1 - s
        return (a ** 3 * P[0][0] + 3 * a * a * s * P[1][0] + 3 * a * s * s * P[2][0] + s ** 3 * P[3][0],
                a ** 3 * P[0][1] + 3 * a * a * s * P[1][1] + 3 * a * s * s * P[2][1] + s ** 3 * P[3][1])
    draw = ss(0.0, 0.62, t)
    fade = 1 - ss(0.88, 1.0, t)
    n = 22
    for i in range(n):
        s0 = i / n
        if s0 > draw: break
        s1 = min(s0 + 0.55 / n, draw)
        a, b = bez(s0), bez(s1)
        cv.over(stroke(d_seg(*a, *b), 0.045) * fade, rgb('#c0301c'))
    if draw < 1:
        hx, hy = bez(draw)
        cv.light(glow(d_circle(hx, hy, 0.0), 0.04, 0.9 * fade), ACC)
    mx, my = P[3]
    if t > 0.6:
        k = ss(0.6, 0.7, t) * fade
        pop = 1 + 0.35 * math.sin(math.pi * ss(0.6, 0.72, t))
        s = 0.11 * pop
        dx = np.minimum(d_seg(mx - s, my - s, mx + s, my + s), d_seg(mx - s, my + s, mx + s, my - s))
        cv.over(stroke(dx, 0.06) * k, rgb('#d8341c'))
        cv.light(glow(d_circle(mx, my, 0.0), 0.12, 0.6 * k * (0.7 + 0.3 * math.cos(TAU * 3 * t))), ACC)
    # the compass over the corner, its needle swinging
    cx, cy, cr = -0.6, -0.55, 0.26
    dc = d_circle(cx, cy, cr)
    cv.over(fill(dc), rgb('#2a1a0e')); cv.over(stroke(dc, 0.035), GOLD)
    for q in range(4):
        an = q * math.pi / 2
        cv.over(stroke(d_seg(cx + math.cos(an) * cr * 0.7, cy + math.sin(an) * cr * 0.7, cx + math.cos(an) * cr * 0.9, cy + math.sin(an) * cr * 0.9), 0.02), GOLD)
    nd = 0.55 * math.sin(TAU * t) + 0.12 * math.sin(TAU * 3 * t)
    tip = (cx + math.sin(nd) * cr * 0.8, cy - math.cos(nd) * cr * 0.8)
    tail = (cx - math.sin(nd) * cr * 0.8, cy + math.cos(nd) * cr * 0.8)
    cv.over(stroke(d_seg(cx, cy, *tip), 0.045), rgb('#e04a2a')); cv.over(stroke(d_seg(cx, cy, *tail), 0.045), rgb('#e8e0d0'))
    cv.over(fill(d_circle(cx, cy, 0.03)), GOLD)
    return cv.frame()


SIGNS = {'skills': skills, 'items': items, 'map': mapsign, 'magic': magic}


def write_dds(img, path):
    """DXT5 with no mips (a UI sheet, drawn at its own size)"""
    path.parent.mkdir(parents=True, exist_ok=True)
    b = io.BytesIO(); img.save(b, format='DDS', pixel_format='DXT5'); path.write_bytes(b.getvalue())


def sheet(name):
    fn = SIGNS[name]
    atlas = np.zeros((ROWS * F, COLS * F, 4), np.float32)
    for i in range(N):
        r, c = divmod(i, COLS)
        atlas[r * F:(r + 1) * F, c * F:(c + 1) * F] = fn(i / N)
    return Image.fromarray((atlas * 255 + 0.5).astype(np.uint8), 'RGBA')


if __name__ == '__main__':
    names = sys.argv[1:] or list(SIGNS)
    small = []
    for nm in names:
        im = sheet(nm)
        write_dds(im, OUT / f'tabicon_{nm}.dds')
        small.append(im.resize((COLS * 128, ROWS * 128), Image.LANCZOS))
        print(nm, '->', OUT / f'tabicon_{nm}.dds')
    if not sys.argv[1:]:
        doc = Image.new('RGBA', (COLS * 128, ROWS * 128 * len(small)))
        for i, s in enumerate(small): doc.paste(s, (0, i * ROWS * 128))
        DOC.parent.mkdir(parents=True, exist_ok=True)
        doc.save(DOC, 'WEBP', quality=88, method=4)
        print('doc ->', DOC, DOC.stat().st_size // 1024, 'KB')
