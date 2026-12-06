"""(Noah, Dec 6: "remake the icons for the class kits, the armory and the Dragon Glider" - his pick: painted, like the menu art)
full-colour painted icons for the Echo Altar's kit and Armory rows, its Kit and Armory tabs and the Dragon Glider row: each a
small still life - a lit, shaded object with a painter's brush grain, a warm rim of light, a dark outline and a soft shadow -
drawn at 4x and brought down. Drawn untinted in the game (src/HudTally.inl PaintedIcon).

    python3 tools/paintedicons.py   -> assets/ui/paintedicons.png (8 x 1 cells of 256 px)

    0 Your Kit (a heater shield, iron rim, a red field, a silver cross)   1 the Armory (two crossed swords over a round shield)
    2 a weapon (a sword, point up)   3 a spell (a flame in the hand's light)   4 a conjuring (a glowing rune ring)
    5 an armour set (a steel helm)   6 a flask (green glass, a cork)   7 the Dragon Glider (a dragon's wing spread)"""
import math, pathlib
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = pathlib.Path(__file__).resolve().parent.parent / 'assets' / 'ui' / 'paintedicons.png'
C, SS = 256, 3
S = C * SS
RNG = np.random.default_rng(6)


def mask(draw_fn):
    im = Image.new('L', (S, S), 0)
    draw_fn(ImageDraw.Draw(im))
    return im


def P(pts):
    return [(x * S, y * S) for x, y in pts]


def arr(im):
    return np.asarray(im).astype(np.float32) / 255.0


def blur(a, r):
    return arr(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)))


def grain(angle, scale=4.0, length=22.0):
    """a painter's brush grain: noise smeared along one direction"""
    n = RNG.random((S // 14, S // 14)).astype(np.float32)
    im = Image.fromarray((n * 255).astype(np.uint8)).resize((S, S), Image.BICUBIC)
    im = im.rotate(-angle, resample=Image.BICUBIC)
    # smear along x (then the stroke direction is the rotation's)
    a = np.asarray(im).astype(np.float32) / 255
    k = int(length * SS)
    a = np.cumsum(a, axis=1)
    a = (a[:, k:] - a[:, :-k]) / k
    a = np.pad(a, ((0, 0), (k // 2, k - k // 2)), mode='edge')
    im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).rotate(angle, resample=Image.BICUBIC)
    g = np.asarray(im).astype(np.float32) / 255
    return (g - g.mean()) * scale


def shade(m, base, hi, lo, height=10.0, spec=0.5, shininess=18, light=(-0.55, -0.65, 0.55), grain_amt=0.07, angle=35, edge=0.0):
    """a material lit from the top left: m the coverage, base/hi/lo its mid, lit and shadow colours"""
    h = blur(m, SS * height)
    gy, gx = np.gradient(h)
    k = S / 14.0
    nx, ny, nz = -gx * k, -gy * k, np.ones_like(h)
    ln = math.sqrt(sum(c * c for c in light))
    L = [c / ln for c in light]
    nl = np.sqrt(nx * nx + ny * ny + nz * nz)
    nx, ny, nz = nx / nl, ny / nl, nz / nl
    lam = np.clip(nx * L[0] + ny * L[1] + nz * L[2], 0, 1)
    # the half vector toward a viewer straight in front
    hx, hy, hz = L[0], L[1], L[2] + 1
    hl = math.sqrt(hx * hx + hy * hy + hz * hz)
    sp = np.clip(nx * hx / hl + ny * hy / hl + nz * hz / hl, 0, 1) ** shininess
    g = grain(angle) * grain_amt
    t = np.clip(lam + g, 0, 1)[..., None]
    base, hi, lo = (np.array(c, np.float32) / 255 for c in (base, hi, lo))
    col = np.where(t < 0.5, lo + (base - lo) * (t / 0.5), base + (hi - base) * ((t - 0.5) / 0.5))
    col = col + sp[..., None] * spec
    if edge:
        rim = np.clip(m - blur(m, SS * 2.5), 0, 1)[..., None]
        col = col + rim * edge * np.array([1.0, 0.85, 0.6])
    return np.clip(col, 0, 1)


class Icon:
    def __init__(self):
        self.rgb = np.zeros((S, S, 3), np.float32)
        self.a = np.zeros((S, S), np.float32)
        self.glow = np.zeros((S, S, 3), np.float32)

    def layer(self, m, col):
        m = arr(m) if isinstance(m, Image.Image) else m
        self.rgb = self.rgb * (1 - m[..., None]) + col * m[..., None]
        self.a = np.maximum(self.a, m)

    def add_glow(self, m, colour, r, k=1.0):
        m = arr(m) if isinstance(m, Image.Image) else m
        self.glow += blur(m, SS * r)[..., None] * np.array(colour, np.float32) / 255 * k

    def done(self):
        a = self.a
        # a dark painted outline round the whole and a soft shadow down and to the right
        out = np.clip(blur(a, SS * 1.6) * 1.6, 0, 1)
        sh = np.roll(np.roll(blur(a, SS * 5), int(5 * SS), 0), int(4 * SS), 1) * 0.65
        ink = np.array([0.07, 0.05, 0.035], np.float32)
        rgb = self.rgb * a[..., None] + ink * (1 - a[..., None])
        alpha = np.maximum(np.maximum(a, out), sh)
        # the glow over all, additively (fire, runes)
        gl = np.clip(self.glow, 0, 1.5)
        ga = np.clip(gl.max(axis=2), 0, 1)
        rgb = np.where(alpha[..., None] > 0, rgb, 0)
        rgb = rgb * (alpha[..., None] > 0.001) + gl
        alpha = np.clip(np.maximum(alpha, ga * 0.85), 0, 1)
        img = np.dstack([np.clip(rgb, 0, 1), alpha])
        im = Image.fromarray((img * 255).astype(np.uint8), 'RGBA').resize((C, C), Image.LANCZOS)
        return im


STEEL = dict(base=(150, 158, 168), hi=(236, 240, 246), lo=(38, 42, 52), spec=0.55, shininess=28)
IRON = dict(base=(92, 88, 86), hi=(186, 178, 168), lo=(24, 20, 20), spec=0.35, shininess=16)
GOLD = dict(base=(196, 146, 52), hi=(255, 226, 140), lo=(70, 40, 10), spec=0.5, shininess=22)
LEATHER = dict(base=(104, 62, 34), hi=(176, 118, 70), lo=(36, 18, 10), spec=0.12, shininess=8)
WOOD = dict(base=(118, 76, 40), hi=(190, 136, 80), lo=(40, 22, 10), spec=0.08, shininess=6)
RED = dict(base=(140, 26, 24), hi=(214, 70, 52), lo=(46, 6, 8), spec=0.18, shininess=10)


def sword(d, cx, cy, ang, L, w):
    """a sword's parts as polygons (blade, guard, grip, pommel) about (cx, cy), pointing at ang (radians, 0 = up)"""
    ux, uy = math.sin(ang), -math.cos(ang)
    px, py = -uy, ux
    def at(a, b):   # a along the blade (up from the guard), b across
        return (cx + ux * a + px * b, cy + uy * a + py * b)
    blade = [at(0, -w), at(L * 0.86, -w * 0.8), at(L, 0), at(L * 0.86, w * 0.8), at(0, w)]
    guard = [at(-0.02, -w * 3.4), at(0.03, -w * 3.4), at(0.03, w * 3.4), at(-0.02, w * 3.4)]
    grip = [at(-0.02, -w * 0.7), at(-0.02, w * 0.7), at(-L * 0.3, w * 0.7), at(-L * 0.3, -w * 0.7)]
    pc = at(-L * 0.34, 0)
    return blade, guard, grip, pc


def draw_sword(ic, cx, cy, ang, L, w):
    blade, guard, grip, pc = sword(None, cx, cy, ang, L, w)
    m = mask(lambda d: d.polygon(P(blade), fill=255)); ic.layer(shade(arr(m), angle=math.degrees(ang) + 90, height=3, **STEEL), arr(m)) if False else None
    mb = arr(m)
    ic.layer(mb, shade(mb, height=3, angle=math.degrees(ang) + 90, edge=0.25, **STEEL))
    # the fuller: a dark groove down the blade's middle
    bx = sword(None, cx, cy, ang, L * 0.75, w * 0.22)[0]
    mf = arr(mask(lambda d: d.polygon(P(bx), fill=255)))
    ic.layer(mf * 0.55, np.full((S, S, 3), (0.18, 0.2, 0.24), np.float32))
    mg = arr(mask(lambda d: d.polygon(P(grip), fill=255)))
    ic.layer(mg, shade(mg, height=2, angle=math.degrees(ang), **LEATHER))
    mgu = arr(mask(lambda d: d.polygon(P(guard), fill=255)))
    ic.layer(mgu, shade(mgu, height=2.5, **GOLD))
    r = w * 1.5
    mp = arr(mask(lambda d: d.ellipse([(pc[0] - r) * S, (pc[1] - r) * S, (pc[0] + r) * S, (pc[1] + r) * S], fill=255)))
    ic.layer(mp, shade(mp, height=3, **GOLD))


def kit():
    ic = Icon()
    shield = [(0.5, 0.12), (0.82, 0.2), (0.80, 0.52), (0.5, 0.9), (0.20, 0.52), (0.18, 0.2)]
    m = arr(mask(lambda d: d.polygon(P(shield), fill=255)))
    ic.layer(m, shade(m, height=7, edge=0.2, **IRON))
    inner = [(0.5, 0.18), (0.76, 0.245), (0.745, 0.5), (0.5, 0.82), (0.255, 0.5), (0.24, 0.245)]
    mi = arr(mask(lambda d: d.polygon(P(inner), fill=255)))
    ic.layer(mi, shade(mi, height=9, angle=80, grain_amt=0.08, **RED))
    cross = mask(lambda d: (d.rectangle(P([(0.455, 0.24), (0.545, 0.74)]), fill=255), d.rectangle(P([(0.31, 0.37), (0.69, 0.455)]), fill=255)))
    mc = arr(cross)
    ic.layer(mc, shade(mc, height=2.5, **STEEL))
    return ic.done()


def armory():
    ic = Icon()
    r = 0.25
    m = arr(mask(lambda d: d.ellipse(P([(0.5 - r, 0.5 - r), (0.5 + r, 0.5 + r)]), fill=255)))
    ic.layer(m, shade(m, height=10, angle=10, grain_amt=0.12, **WOOD))
    rim = arr(mask(lambda d: d.ellipse(P([(0.5 - r, 0.5 - r), (0.5 + r, 0.5 + r)]), outline=255, width=int(0.035 * S))))
    ic.layer(rim, shade(rim, height=2, **IRON))
    rb = 0.06
    mb = arr(mask(lambda d: d.ellipse(P([(0.5 - rb, 0.5 - rb), (0.5 + rb, 0.5 + rb)]), fill=255)))
    ic.layer(mb, shade(mb, height=4, **IRON))
    draw_sword(ic, 0.62, 0.66, math.radians(-40), 0.56, 0.028)
    draw_sword(ic, 0.38, 0.66, math.radians(40), 0.56, 0.028)
    return ic.done()


def weapon():
    ic = Icon()
    draw_sword(ic, 0.42, 0.66, math.radians(35), 0.62, 0.036)
    return ic.done()


def flame_shape(cx, cy, h, w, phase=0.0):
    pts = []
    for i in range(64):
        t = i / 63
        a = t * 2 * math.pi
        # a teardrop: round below, drawn to a flicking point above
        x = math.sin(a) * w * (0.55 + 0.45 * math.cos(a * 0.5) ** 2)
        y = -math.cos(a) * h * 0.5
        if y < 0:   # the upper half pinched to a point, leaning
            k = -y / (h * 0.5)
            x *= (1 - k) ** 1.4
            x += math.sin(k * 2.6 + phase) * w * 0.35 * k
            y *= 1.45
        pts.append((cx + x, cy + y))
    return pts


def spell():
    ic = Icon()
    outer = flame_shape(0.5, 0.6, 0.62, 0.26)
    mid = flame_shape(0.5, 0.64, 0.44, 0.17, 0.6)
    core = flame_shape(0.5, 0.68, 0.26, 0.09, 1.1)
    for pts, col in ((outer, (226, 72, 24)), (mid, (255, 160, 46)), (core, (255, 236, 170))):
        m = blur(arr(mask(lambda d, p=pts: d.polygon(P(p), fill=255))), SS * 1.2)
        ic.layer(m, shade(m, base=col, hi=tuple(min(255, c + 50) for c in col), lo=tuple(c // 3 for c in col), height=6, spec=0.1, shininess=6, grain_amt=0.22, angle=90))
        ic.add_glow(m, col, 10, 0.35)
    return ic.done()


def conjuring():
    ic = Icon()
    col = (150, 110, 255)
    r0, r1 = 0.34, 0.27
    ring = arr(mask(lambda d: (d.ellipse(P([(0.5 - r0, 0.5 - r0), (0.5 + r0, 0.5 + r0)]), fill=255), d.ellipse(P([(0.5 - r1, 0.5 - r1), (0.5 + r1, 0.5 + r1)]), fill=0))))
    ic.layer(ring, shade(ring, height=3, **IRON))
    # runes cut round the ring, lit
    def runes(d):
        for i in range(12):
            a = i / 12 * 2 * math.pi
            rr = (r0 + r1) / 2
            x, y = 0.5 + math.cos(a) * rr, 0.5 + math.sin(a) * rr
            s = 0.022
            if i % 3 == 0: d.line(P([(x - s, y - s), (x + s, y + s)]), fill=255, width=int(0.012 * S)); d.line(P([(x - s, y + s), (x, y)]), fill=255, width=int(0.012 * S))
            elif i % 3 == 1: d.line(P([(x, y - s), (x, y + s)]), fill=255, width=int(0.012 * S)); d.line(P([(x, y), (x + s, y - s)]), fill=255, width=int(0.012 * S))
            else: d.line(P([(x - s, y), (x + s, y)]), fill=255, width=int(0.012 * S)); d.line(P([(x, y - s), (x, y + s)]), fill=255, width=int(0.012 * S))
    mr = arr(mask(runes))
    ic.layer(mr, np.full((S, S, 3), (0.86, 0.8, 1.0), np.float32))
    ic.add_glow(mr, col, 4, 0.9)
    tri = [(0.5, 0.33), (0.65, 0.6), (0.35, 0.6)]
    mt = arr(mask(lambda d: d.polygon(P(tri), outline=255, width=int(0.022 * S))))
    ic.layer(mt, np.full((S, S, 3), (0.9, 0.85, 1.0), np.float32))
    ic.add_glow(mt, col, 6, 1.1)
    ic.add_glow(blur(arr(mask(lambda d: d.ellipse(P([(0.36, 0.36), (0.64, 0.64)]), fill=255))), SS * 6), col, 12, 0.35)
    return ic.done()


def helm():
    ic = Icon()
    dome = [(0.5, 0.14)]
    for i in range(1, 32):
        a = math.pi * i / 32
        dome.append((0.5 - math.cos(a) * 0.29 * -1, 0.14))
    pts = []
    for i in range(33):
        a = math.pi + math.pi * i / 32
        pts.append((0.5 + math.cos(a) * 0.29, 0.45 + math.sin(a) * 0.31))
    pts += [(0.79, 0.45), (0.78, 0.78), (0.6, 0.86), (0.4, 0.86), (0.22, 0.78), (0.21, 0.45)]
    m = arr(mask(lambda d: d.polygon(P(pts), fill=255)))
    ic.layer(m, shade(m, height=11, edge=0.25, **STEEL))
    # the eye slit and the nose guard
    slit = arr(mask(lambda d: (d.polygon(P([(0.27, 0.47), (0.47, 0.49), (0.47, 0.54), (0.29, 0.53)]), fill=255), d.polygon(P([(0.73, 0.47), (0.53, 0.49), (0.53, 0.54), (0.71, 0.53)]), fill=255))))
    ic.layer(slit, np.full((S, S, 3), (0.04, 0.03, 0.03), np.float32))
    nose = arr(mask(lambda d: d.polygon(P([(0.48, 0.43), (0.52, 0.43), (0.525, 0.7), (0.5, 0.74), (0.475, 0.7)]), fill=255)))
    ic.layer(nose, shade(nose, height=2, **GOLD))
    crest = arr(mask(lambda d: d.rectangle(P([(0.485, 0.14), (0.515, 0.4)]), fill=255))) * m
    ic.layer(crest, shade(crest, height=2, **GOLD))
    band = arr(mask(lambda d: d.rectangle(P([(0.21, 0.4), (0.79, 0.445)]), fill=255))) * m
    ic.layer(band, shade(band, height=2, **GOLD))
    return ic.done()


def flask():
    ic = Icon()
    body = arr(mask(lambda d: (d.ellipse(P([(0.24, 0.36), (0.76, 0.88)]), fill=255), d.rectangle(P([(0.43, 0.2), (0.57, 0.42)]), fill=255))))
    ic.layer(body, shade(body, base=(40, 70, 60), hi=(150, 200, 180), lo=(8, 16, 14), height=12, spec=0.9, shininess=40, grain_amt=0.05))
    liquid = arr(mask(lambda d: d.chord(P([(0.27, 0.39), (0.73, 0.85)]), 340, 200, fill=255)))
    ic.layer(liquid * 0.92, shade(liquid, base=(70, 190, 70), hi=(190, 255, 150), lo=(14, 60, 18), height=10, spec=0.6, shininess=30, grain_amt=0.08))
    ic.add_glow(liquid, (90, 230, 90), 8, 0.35)
    # bubbles, and the glass's bright highlight on the left
    def hl(d):
        d.ellipse(P([(0.31, 0.47), (0.36, 0.66)]), fill=255)
        for x, y, r in ((0.55, 0.62, 0.02), (0.6, 0.7, 0.014), (0.48, 0.74, 0.011)):
            d.ellipse(P([(x - r, y - r), (x + r, y + r)]), outline=255, width=int(0.006 * S))
    mh = blur(arr(mask(hl)), SS * 0.8)
    ic.layer(mh * 0.85, np.full((S, S, 3), (0.95, 1.0, 0.95), np.float32))
    cork = arr(mask(lambda d: d.rounded_rectangle(P([(0.415, 0.1), (0.585, 0.23)]), radius=int(0.02 * S), fill=255)))
    ic.layer(cork, shade(cork, height=3, angle=0, grain_amt=0.25, **WOOD))
    return ic.done()


def glider():
    ic = Icon()
    # a dragon's wing spread: the arm from the shoulder (left) up to the wrist, four long fingers fanning from it to the right and
    # down, the membrane between them scalloped in toward the wrist, a claw on the wrist's thumb
    sh, elbow, wrist = (0.12, 0.62), (0.3, 0.4), (0.46, 0.22)
    tips = [(0.92, 0.18), (0.94, 0.42), (0.84, 0.66), (0.62, 0.84)]
    root = (0.2, 0.74)
    def scallop(a, b, depth, n=14):
        out = []
        for i in range(1, n + 1):
            t = i / n
            x = a[0] + (b[0] - a[0]) * t
            y = a[1] + (b[1] - a[1]) * t
            k = math.sin(t * math.pi) * depth
            x += (wrist[0] - x) * k
            y += (wrist[1] - y) * k
            out.append((x, y))
        return out
    mem = [sh, elbow, wrist, tips[0]]
    for a, b in zip(tips, tips[1:] + [root]):
        mem += scallop(a, b, 0.2)
    mm = arr(mask(lambda d: d.polygon(P(mem), fill=255)))
    ic.layer(mm, shade(mm, base=(122, 34, 28), hi=(214, 96, 66), lo=(34, 6, 6), height=5, spec=0.15, shininess=8, grain_amt=0.07, angle=60, edge=0.15))
    def bones(d):
        wd = int(0.032 * S)
        d.line(P([sh, elbow, wrist]), fill=255, width=wd, joint='curve')
        for t in tips:
            d.line(P([wrist, t]), fill=255, width=int(wd * 0.55))
    mb = arr(mask(bones))
    ic.layer(mb, shade(mb, base=(96, 70, 54), hi=(196, 166, 132), lo=(26, 16, 12), height=2, spec=0.25, shininess=12))
    claw = arr(mask(lambda d: d.polygon(P([(0.45, 0.24), (0.38, 0.09), (0.5, 0.2)]), fill=255)))
    ic.layer(claw, shade(claw, height=1.5, base=(220, 210, 190), hi=(255, 250, 235), lo=(90, 80, 70), spec=0.3, shininess=16))
    return ic.done()


if __name__ == '__main__':
    atlas = Image.new('RGBA', (C * 8, C), (0, 0, 0, 0))
    for i, fn in enumerate((kit, armory, weapon, spell, conjuring, helm, flask, glider)):
        atlas.paste(fn(), (i * C, 0))
        print(fn.__name__, 'painted')
    atlas.save(OUT)
    print(OUT)
