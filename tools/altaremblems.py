#!/usr/bin/env python3
"""(Noah, Dec 14: "In the echo alter UI the item logos don't make sense ... it should be a sickle emblem centered with the circle"; then 02:29:
"make the emblems a lot higher quality with color instead of black and white? And some of the shapes don't attach properly ... The tab icons
should also have color") one painted emblem for each kind of thing the altar lists, and for each of its tabs: every shape one connected
piece, filled with its own colours (a light-to-dark gradient), bevelled so it reads as raised metal, bone, glass or flame, with a dark
outline round the whole. Drawn at 1024 px and brought down to 256 px cells, 8 x 4. src/HudTally.inl centres each in its circle (Emblem(),
EmblemIcon(), TallyTabIcon()).

    python3 tools/altaremblems.py [preview.png]   -> assets/ui/itememblems.png

Cells: 0 sickle, 1 scythe, 2 greatsword, 3 wand, 4 javelin, 5 sword, 6 robe (a set), 7 skull (a summons), 8 flame, 9 ice, 10 lightning,
11 arcane stars, 12 sun, 13 void, 14 nightshade, 15 spores, 16 blood, 17 wind, 18 dragon, 19 flask; the tabs: 20 Your Kit (a shield),
21 Armory (crossed swords), 22 Thu'um (a dragon's voice), 23 Trials (an hourglass), 24 Talk (a word), 25 Whispers (a spiral of light).
"""
import math, pathlib, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / 'assets' / 'ui' / 'itememblems.png'
S = 1024
COLS, ROWS, CELL = 8, 4, 256

# palettes: (light, dark)
STEEL = ((236, 242, 250), (104, 116, 134))
GOLD = ((255, 226, 140), (150, 96, 30))
WOOD = ((168, 116, 72), (72, 44, 26))
BONE = ((246, 236, 214), (150, 128, 98))
ACID = ((206, 255, 150), (52, 128, 40))
VIOLET = ((214, 186, 255), (92, 52, 168))
SPECTRAL = ((232, 248, 255), (110, 170, 226))
FIRE = ((255, 236, 130), (226, 64, 18))
ICE = ((236, 252, 255), (78, 160, 236))
SHOCK = ((240, 250, 255), (80, 140, 255))
ARCANE = ((222, 214, 255), (118, 96, 240))
SUN = ((255, 248, 180), (250, 158, 30))
VOID = ((214, 246, 255), (58, 160, 222))
LEAF = ((170, 232, 120), (44, 110, 36))
BERRY = ((176, 132, 226), (52, 24, 92))
SPORE = ((214, 172, 248), (94, 52, 146))
BLOOD = ((255, 120, 116), (130, 8, 20))
WIND = ((246, 252, 255), (150, 196, 222))
DRAGON = ((206, 228, 255), (62, 100, 166))
GLASS = ((228, 244, 255), (128, 168, 200))
BREW = ((255, 170, 100), (196, 50, 34))
CLOTH = ((190, 132, 246), (70, 30, 112))
RED = ((236, 92, 70), (112, 22, 16))
SAND = ((255, 232, 170), (196, 140, 60))
PARCH = ((250, 240, 214), (176, 150, 110))


def canvas():
    im = Image.new('L', (S, S), 0)
    return im, ImageDraw.Draw(im)


def poly_arc(cx, cy, r, a0, a1, n=64):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy - r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def crescent(d, cx, cy, r, a0, a1, w0, w1=0.0):
    """a blade: the outer arc a0 -> a1, the inner edge closing in from width w0 at a0 to w1 at a1 (a point)"""
    outer, inner = [], []
    n = 72
    for i in range(n + 1):
        f = i / n
        a = math.radians(a0 + (a1 - a0) * f)
        w = w0 + (w1 - w0) * f ** 0.8
        outer.append((cx + r * math.cos(a), cy - r * math.sin(a)))
        inner.append((cx + (r - w) * math.cos(a), cy - (r - w) * math.sin(a)))
    d.polygon(outer + inner[::-1], fill=255)


def rod(d, x0, y0, x1, y1, w):
    d.line([(x0, y0), (x1, y1)], fill=255, width=int(w))
    for (x, y) in ((x0, y0), (x1, y1)):
        d.ellipse((x - w / 2, y - w / 2, x + w / 2, y + w / 2), fill=255)


# ---- each emblem: its layers, back to front, as (mask, palette) ----
def sickle():
    blade, d = canvas()
    crescent(d, 560, 600, 400, 182, 8, 130, 0)   # (starts at the grip's head, curls up and over to the point)
    grip, g = canvas(); rod(g, 170, 600, 170, 990, 74)
    band, b = canvas()
    for y in (590, 650, 960):
        b.rounded_rectangle((120, y - 22, 220, y + 22), radius=12, fill=255)
    return [(blade, ACID), (grip, WOOD), (band, GOLD)]


def scythe():
    shaft, d = canvas(); rod(d, 720, 70, 720, 990, 54)
    blade, b = canvas(); crescent(b, 760, 700, 640, 86, 162, 180, 0)   # (its heel round the shaft's top, sweeping out and down to the point)
    band, g = canvas()
    for y in (360, 900):
        g.rounded_rectangle((680, y - 22, 760, y + 22), radius=12, fill=255)
    return [(shaft, WOOD), (blade, VIOLET), (band, GOLD)]


def greatsword():
    blade, d = canvas(); d.polygon([(512, 20), (590, 150), (580, 700), (444, 700), (434, 150)], fill=255)
    guard, g = canvas(); g.rounded_rectangle((290, 680, 734, 750), radius=30, fill=255)
    grip, h = canvas(); rod(h, 512, 740, 512, 930, 64); h.ellipse((462, 900, 562, 1000), fill=255)
    return [(blade, BONE), (grip, WOOD), (guard, VIOLET)]


def wand():
    shaft, d = canvas(); rod(d, 512, 300, 512, 980, 54)
    claws, c = canvas()
    for sx in (1, -1):
        c.polygon([(512 + sx * 14, 330), (512 + sx * 110, 230), (512 + sx * 100, 140), (512 + sx * 70, 220), (512, 300)], fill=255)
    c.rounded_rectangle((462, 290, 562, 350), radius=14, fill=255)
    ball, b = canvas(); b.ellipse((402, 60, 622, 280), fill=255)
    band, g = canvas()
    for y in (560, 930):
        g.rounded_rectangle((470, y - 20, 554, y + 20), radius=10, fill=255)
    return [(shaft, WOOD), (band, GOLD), (claws, GOLD), (ball, VIOLET)]


def javelin():
    shaft, d = canvas(); rod(d, 512, 300, 512, 950, 40)
    head, h = canvas()
    h.polygon([(512, 20), (580, 170), (586, 270), (540, 340), (484, 340), (438, 270), (444, 170)], fill=255)
    for sx in (1, -1):
        h.polygon([(512 + sx * 30, 270), (512 + sx * 160, 210), (512 + sx * 120, 300), (512 + sx * 170, 390), (512 + sx * 30, 350)], fill=255)
    butt, b = canvas(); b.polygon([(484, 930), (540, 930), (512, 1010)], fill=255)
    return [(shaft, WOOD), (head, SPECTRAL), (butt, SPECTRAL)]


def sword():
    blade, d = canvas(); d.polygon([(512, 30), (560, 150), (554, 700), (470, 700), (464, 150)], fill=255)
    guard, g = canvas(); g.rounded_rectangle((330, 684, 694, 740), radius=24, fill=255)
    grip, h = canvas(); rod(h, 512, 730, 512, 920, 54); h.ellipse((468, 890, 556, 978), fill=255)
    return [(blade, STEEL), (grip, WOOD), (guard, GOLD)]


def robe():
    body, d = canvas()
    d.polygon([(392, 120), (632, 120), (850, 300), (770, 390), (706, 340), (760, 960), (264, 960), (318, 340), (254, 390), (174, 300)], fill=255)
    d.ellipse((432, 70, 592, 200), fill=0)
    trim, t = canvas(); t.polygon([(492, 200), (532, 200), (548, 960), (476, 960)], fill=255)
    return [(body, CLOTH), (trim, GOLD)]


def skull():
    m, d = canvas()
    d.ellipse((212, 90, 812, 690), fill=255)
    d.rounded_rectangle((332, 560, 692, 880), radius=70, fill=255)
    for sx in (-1, 1):
        d.ellipse((512 + sx * 150 - 100, 330, 512 + sx * 150 + 100, 530), fill=0)
    d.polygon([(512, 560), (462, 660), (562, 660)], fill=0)
    for k in range(-2, 3):
        d.line([(512 + k * 62, 760), (512 + k * 62, 880)], fill=0, width=20)
    return [(m, BONE)]


def flame():
    m, d = canvas()
    d.ellipse((262, 470, 762, 980), fill=255)   # its body
    d.polygon([(268, 720), (380, 430), (520, 40), (600, 330), (760, 720)], fill=255)   # the main tongue, rising off the body
    d.polygon([(300, 640), (200, 330), (410, 520)], fill=255)   # the side tongues, each grown out of the body
    d.polygon([(720, 640), (840, 380), (640, 520)], fill=255)
    core, c = canvas()
    c.ellipse((392, 700, 632, 950), fill=255); c.polygon([(400, 800), (512, 520), (624, 800)], fill=255)
    return [(m, FIRE), (core, ((255, 252, 220), (255, 190, 70)))]


def ice():
    m, d = canvas()
    for a in range(6):
        t = a * math.pi / 3
        dx, dy = math.sin(t), -math.cos(t)
        rod(d, 512, 512, 512 + dx * 420, 512 + dy * 420, 64)
        for f in (0.5, 0.78):
            px, py = 512 + dx * 420 * f, 512 + dy * 420 * f
            for s in (-1, 1):
                t2 = t + s * 0.75
                rod(d, px, py, px + math.sin(t2) * 120, py - math.cos(t2) * 120, 40)
    d.ellipse((432, 432, 592, 592), fill=255)
    return [(m, ICE)]


def lightning():
    m, d = canvas()
    d.polygon([(640, 20), (300, 540), (500, 540), (370, 1004), (780, 420), (560, 420), (760, 20)], fill=255)
    return [(m, SHOCK)]


def stars():
    m, d = canvas()
    def star(cx, cy, r):
        pts = []
        for i in range(8):
            rr = r if i % 2 == 0 else r * 0.3
            t = i * math.pi / 4
            pts.append((cx + rr * math.sin(t), cy - rr * math.cos(t)))
        d.polygon(pts, fill=255)
    star(440, 560, 420); star(800, 230, 200); star(810, 830, 150)
    return [(m, ARCANE)]


def sun():
    m, d = canvas()
    d.ellipse((292, 292, 732, 732), fill=255)
    for i in range(12):
        t = i * math.pi / 6
        r0, r1, w = 250, (480 if i % 2 == 0 else 400), 0.14
        d.polygon([(512 + r0 * math.sin(t - w), 512 - r0 * math.cos(t - w)), (512 + r1 * math.sin(t), 512 - r1 * math.cos(t)),
                   (512 + r0 * math.sin(t + w), 512 - r0 * math.cos(t + w))], fill=255)
    return [(m, SUN)]


def void():
    m, d = canvas()
    for arm in range(3):
        pts = []
        for i in range(80):
            f = i / 79
            t = arm * 2 * math.pi / 3 + f * 3.4
            r = 60 + 400 * f
            pts.append((512 + r * math.cos(t), 512 + r * math.sin(t), 110 * (1 - f) + 30))
        for (x0, y0, w0), (x1, y1, w1) in zip(pts, pts[1:]):
            rod(d, x0, y0, x1, y1, w0)
    d.ellipse((392, 392, 632, 632), fill=255)
    core, c = canvas(); c.ellipse((452, 452, 572, 572), fill=255)
    return [(m, VOID), (core, ((20, 30, 60), (4, 8, 20)))]


def nightshade():
    stem, s = canvas()
    rod(s, 512, 140, 512, 470, 34); rod(s, 512, 470, 330, 610, 30); rod(s, 512, 470, 650, 590, 30); rod(s, 512, 470, 470, 820, 30)
    leaf, l = canvas(); l.polygon([(500, 170), (600, 80), (760, 70), (880, 140), (790, 240), (630, 260)], fill=255)
    berries, b = canvas()
    for (x, y) in ((330, 650), (650, 630), (470, 840)):
        b.ellipse((x - 150, y - 150, x + 150, y + 150), fill=255)
    return [(stem, LEAF), (leaf, LEAF), (berries, BERRY)]


def spores():
    m, d = canvas()
    for (x, y, r) in ((512, 520, 220), (212, 320, 110), (812, 290, 130), (232, 770, 130), (802, 770, 105), (512, 140, 90), (512, 910, 90)):
        d.ellipse((x - r, y - r, x + r, y + r), fill=255)
        d.ellipse((x - r * 0.42, y - r * 0.42, x + r * 0.42, y + r * 0.42), fill=0)
    return [(m, SPORE)]


def blood():
    m, d = canvas()
    d.ellipse((222, 400, 802, 980), fill=255)
    d.polygon([(512, 30), (790, 600), (234, 600)], fill=255)
    return [(m, BLOOD)]


def wind():
    m, d = canvas()
    for (y, x0, x1, r) in ((330, 90, 640, 120), (580, 60, 800, 140), (820, 150, 600, 100)):
        rod(d, x0, y, x1, y, 74)
        # the curl: a half-circle up from the line's end, then back in - all one stroke
        pts = [(x1 + r * math.sin(math.radians(a)), y - r + r * math.cos(math.radians(a))) for a in range(0, 271, 10)]
        for p0, p1 in zip(pts, pts[1:]):
            rod(d, p0[0], p0[1], p1[0], p1[1], 74)
    return [(m, WIND)]


def dragon():
    m, d = canvas()
    for s in (-1, 1):
        d.polygon([(512, 420), (512 + s * 480, 150), (512 + s * 420, 360), (512 + s * 490, 420), (512 + s * 380, 520), (512 + s * 420, 620), (512, 580)], fill=255)
    d.polygon([(450, 300), (574, 300), (554, 840), (512, 1000), (470, 840)], fill=255)
    d.polygon([(468, 310), (512, 130), (556, 310)], fill=255)
    return [(m, DRAGON)]


def flask():
    glass, d = canvas()
    d.rounded_rectangle((452, 60, 572, 420), radius=24, fill=255)
    d.ellipse((212, 330, 812, 980), fill=255)
    liquid, l = canvas(); l.chord((262, 380, 762, 930), 10, 170, fill=255)
    cork, c = canvas(); c.rounded_rectangle((442, 30, 582, 130), radius=20, fill=255)
    return [(glass, GLASS), (liquid, BREW), (cork, WOOD)]


def tab_kit():
    shield, d = canvas()
    d.polygon([(512, 40), (870, 170), (840, 560), (512, 990), (184, 560), (154, 170)], fill=255)
    field, f = canvas()
    f.polygon([(512, 120), (790, 220), (766, 540), (512, 880), (258, 540), (234, 220)], fill=255)
    cross, c = canvas()
    c.rectangle((482, 200, 542, 800), fill=255); c.rectangle((300, 390, 724, 450), fill=255)
    return [(shield, GOLD), (field, RED), (cross, GOLD)]


def tab_armory():
    a, d = canvas()
    for s in (1, -1):
        cx = 512
        x0, y0, x1, y1 = cx - s * 380, 960, cx + s * 360, 80
        rod(d, x0, y0, x1, y1, 70)
    hilt, h = canvas()
    for s in (1, -1):
        h.line([(512 - s * 380 + s * 40, 960 - 160), (512 - s * 380 + s * 240, 960 - 10)], fill=255, width=60)
    return [(a, STEEL), (hilt, GOLD)]


def tab_thuum():
    m, d = canvas()
    d.ellipse((90, 380, 350, 640), fill=255)   # the voice's mouth
    for k, r in enumerate((300, 430, 560)):
        w = 74 - k * 10
        pts = poly_arc(220, 512, r, -38, 38, 40)
        for p0, p1 in zip(pts, pts[1:]):
            rod(d, p0[0], p0[1], p1[0], p1[1], w)
    return [(m, SPECTRAL)]


def tab_trials():
    frame, d = canvas()
    d.rounded_rectangle((212, 40, 812, 130), radius=30, fill=255)
    d.rounded_rectangle((212, 894, 812, 984), radius=30, fill=255)
    rod(d, 250, 130, 250, 894, 40); rod(d, 774, 130, 774, 894, 40)
    glass, g = canvas(); g.polygon([(300, 130), (724, 130), (540, 512), (724, 894), (300, 894), (484, 512)], fill=255)
    sand, s = canvas(); s.polygon([(370, 894), (654, 894), (512, 700)], fill=255); s.polygon([(410, 280), (614, 280), (512, 470)], fill=255)
    return [(glass, GLASS), (sand, SAND), (frame, GOLD)]


def tab_talk():
    m, d = canvas()
    d.rounded_rectangle((90, 130, 934, 720), radius=140, fill=255)
    d.polygon([(240, 680), (420, 680), (180, 960)], fill=255)
    lines, l = canvas()
    for y, w in ((320, 560), (440, 640), (560, 420)):
        l.rounded_rectangle((512 - w / 2, y - 26, 512 + w / 2, y + 26), radius=26, fill=255)
    return [(m, PARCH), (lines, ((120, 90, 60), (70, 50, 30)))]


def tab_whispers():
    m, d = canvas()
    pts = []
    for i in range(160):
        f = i / 159
        t = f * 4.2 * math.pi
        r = 40 + 420 * f
        pts.append((512 + r * math.cos(t), 512 + r * math.sin(t)))
    for p0, p1 in zip(pts, pts[1:]):
        rod(d, p0[0], p0[1], p1[0], p1[1], 60)
    return [(m, VIOLET)]


CELLS = [sickle, scythe, greatsword, wand, javelin, sword, robe, skull,
         flame, ice, lightning, stars, sun, void, nightshade, spores, blood, wind, dragon, flask,
         tab_kit, tab_armory, tab_thuum, tab_trials, tab_talk, tab_whispers]
ANGLED = {sickle, scythe, greatsword, wand, javelin, sword}   # (the weapons laid corner to corner, as their inventory icons)


def blur(a, r):
    return np.asarray(Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)), dtype=np.float32) / 255.0


def paint(layers):
    """the layers painted over one another: each its gradient, its bevel and a fine dark edge; a dark outline round them all"""
    H = S
    ys = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
    union = np.zeros((H, H), np.float32)
    for m, _ in layers: union = np.maximum(union, np.asarray(m, np.float32) / 255.0)
    rgb = np.zeros((H, H, 3), np.float32)
    alpha = np.zeros((H, H), np.float32)
    # the outline: the whole shape grown by a few pixels, near-black brown
    grown = np.asarray(Image.fromarray((union * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(29)), np.float32) / 255.0
    grown = blur(grown, 2)
    rgb[:] = np.array([22, 15, 12], np.float32)
    alpha = grown
    for m, (light, dark) in layers:
        a = np.asarray(m, np.float32) / 255.0
        a = blur(a, 1.2)
        # its own extent, for the gradient: from its top to its bottom
        rows = np.where(a.max(axis=1) > 0.5)[0]
        y0, y1 = (rows.min() / H, rows.max() / H) if len(rows) else (0.0, 1.0)
        t = np.clip((ys - y0) / max(1e-3, y1 - y0), 0, 1)
        base = np.array(light, np.float32)[None, None, :] * (1 - t[..., None]) + np.array(dark, np.float32)[None, None, :] * t[..., None]
        base = np.broadcast_to(base, (H, H, 3)).copy()
        # the bevel: the light from the upper left on its rounded edges
        h = blur(a, 14)
        gy, gx = np.gradient(h)
        shade = np.clip((gx + gy) * -26.0, -1.0, 1.0)
        base *= (1.0 + 0.45 * shade)[..., None]
        # a soft gloss across its upper part
        gloss = np.clip(1.0 - np.abs(t - 0.22) * 4.0, 0, 1) * 0.18
        base += 255.0 * gloss[..., None]
        # a fine dark edge where it meets what's behind it
        edge = np.clip(a - blur(a, 3) * 0.0, 0, 1)
        inner = np.asarray(Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(9)), np.float32) / 255.0
        rim = np.clip(a - blur(inner, 1.5), 0, 1)
        base = base * (1 - 0.55 * rim[..., None]) + np.array([30, 20, 16], np.float32) * (0.55 * rim[..., None])
        rgb = rgb * (1 - a[..., None]) + np.clip(base, 0, 255) * a[..., None]
        alpha = np.maximum(alpha, a)
    return Image.fromarray(np.dstack([rgb, alpha * 255]).clip(0, 255).astype(np.uint8), 'RGBA')


def cell(fn):
    layers = fn()
    im = paint(layers)
    if fn in ANGLED:
        big = Image.new('RGBA', (S * 2, S * 2), (0, 0, 0, 0)); big.paste(im, (S // 2, S // 2))
        im = big.rotate(-45, resample=Image.BICUBIC)
    box = im.getchannel('A').point(lambda v: 255 if v > 8 else 0).getbbox()
    side = max(box[2] - box[0], box[3] - box[1])
    cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    sq = Image.new('RGBA', (side, side), (0, 0, 0, 0))
    sq.paste(im.crop((int(cx - side / 2), int(cy - side / 2), int(cx + side / 2), int(cy + side / 2))), (0, 0))
    out = Image.new('RGBA', (CELL, CELL), (0, 0, 0, 0))
    out.paste(sq.resize((CELL - 16, CELL - 16), Image.LANCZOS), (8, 8))
    return out


def build(preview=None):
    sheet = Image.new('RGBA', (COLS * CELL, ROWS * CELL), (0, 0, 0, 0))
    for i, fn in enumerate(CELLS):
        sheet.paste(cell(fn), ((i % COLS) * CELL, (i // COLS) * CELL))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(OUT)
    if preview:
        bg = Image.new('RGBA', sheet.size, (40, 30, 24, 255)); bg.alpha_composite(sheet); bg.convert('RGB').save(preview)
    print(OUT)


if __name__ == '__main__':
    build(sys.argv[1] if len(sys.argv) > 1 else None)
