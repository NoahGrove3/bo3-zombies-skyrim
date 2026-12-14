#!/usr/bin/env python3
"""(Noah, Dec 14: "In the echo alter UI the item logos don't make sense for example the herbalist sickle logo for the alchemist class has a
flame emblem in its picture when it should be a sickle emblem centered with the circle") one emblem for each kind of thing the altar lists:
the weapons drawn as our inventory icons are (tools/weaponicons.py), the spells by what they do. White on clear, 8 x 3 cells of 256 px;
src/HudTally.inl tints each and centres it in its row's circle (Emblem()).

    python3 tools/altaremblems.py [preview.png]   -> assets/ui/itememblems.png

Cells: 0 sickle, 1 scythe, 2 greatsword, 3 wand, 4 javelin, 5 sword, 6 robe (a set), 7 skull (a summons), 8 flame, 9 ice, 10 lightning,
11 arcane stars, 12 sun, 13 void, 14 nightshade, 15 spores, 16 blood, 17 wind, 18 dragon, 19 flask.
"""
import math, pathlib, sys
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import weaponicons as wi

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / 'assets' / 'ui' / 'itememblems.png'
S, W = wi.S, wi.W


def greatsword():
    im, d = wi.canvas(); c = S / 2
    d.polygon([(c, 20), (c + 62, 130), (c + 56, 690), (c - 56, 690), (c - 62, 130)], fill=W)   # the broad blade, its point up
    wi.cut(d, [(c, 120), (c, 640)])
    d.rounded_rectangle((c - 210, 690, c + 210, 740), radius=20, fill=W)   # the crossguard
    wi.shaft(d, c, 740, 930, 54)
    d.ellipse((c - 46, 920, c + 46, 1000), fill=W)
    return im


def sword():
    im, d = wi.canvas(); c = S / 2
    d.polygon([(c, 40), (c + 40, 150), (c + 36, 700), (c - 36, 700), (c - 40, 150)], fill=W)
    wi.cut(d, [(c, 140), (c, 660)])
    d.rounded_rectangle((c - 160, 700, c + 160, 744), radius=18, fill=W)
    wi.shaft(d, c, 744, 920, 46)
    d.ellipse((c - 40, 910, c + 40, 990), fill=W)
    return im


def robe():
    im, d = wi.canvas(); c = S / 2
    d.polygon([(c - 120, 120), (c + 120, 120), (c + 330, 300), (c + 250, 380), (c + 190, 330), (c + 240, 950), (c - 240, 950),
               (c - 190, 330), (c - 250, 380), (c - 330, 300)], fill=W)
    d.ellipse((c - 90, 80, c + 90, 220), fill=0)   # the neck
    d.line([(c, 230), (c, 940)], fill=0, width=14)
    return im


def skull():
    im, d = wi.canvas(); c = S / 2
    d.ellipse((c - 300, 100, c + 300, 680), fill=W)
    d.rounded_rectangle((c - 180, 560, c + 180, 860), radius=60, fill=W)
    for sx in (-1, 1):
        d.ellipse((c + sx * 150 - 95, 330, c + sx * 150 + 95, 520), fill=0)   # the eyes
    d.polygon([(c, 560), (c - 50, 660), (c + 50, 660)], fill=0)   # the nose
    for k in range(-2, 3):
        d.line([(c + k * 60, 740), (c + k * 60, 860)], fill=0, width=18)   # the teeth
    return im


def flame():
    im, d = wi.canvas(); c = S / 2
    d.ellipse((c - 250, 500, c + 250, 980), fill=W)   # the body of the flame
    d.polygon([(c - 245, 720), (c - 120, 380), (c + 30, 40), (c + 60, 300), (c + 245, 720)], fill=W)   # its rising tip
    d.polygon([(c - 230, 620), (c - 330, 300), (c - 120, 520)], fill=W)   # a tongue off its left
    d.polygon([(c + 230, 640), (c + 330, 360), (c + 140, 520)], fill=W)   # and its right
    d.ellipse((c - 120, 700, c + 120, 930), fill=0)   # the hollow heart
    d.polygon([(c - 90, 860), (c, 640), (c + 90, 860)], fill=W)   # the inner tongue
    return im


def ice():
    im, d = wi.canvas(); c = S / 2
    for a in range(6):
        t = a * math.pi / 3
        dx, dy = math.sin(t), -math.cos(t)
        d.line([(c, c), (c + dx * 420, c + dy * 420)], fill=W, width=70)
        for f in (0.55, 0.8):
            px, py = c + dx * 420 * f, c + dy * 420 * f
            for s in (-1, 1):
                t2 = t + s * 0.8
                d.line([(px, py), (px + math.sin(t2) * 110, py - math.cos(t2) * 110)], fill=W, width=46)
    return im


def lightning():
    im, d = wi.canvas()
    d.polygon([(600, 30), (300, 520), (500, 520), (380, 990), (760, 420), (550, 420), (720, 30)], fill=W)
    return im


def stars():
    im, d = wi.canvas()
    def star(cx, cy, r):
        pts = []
        for i in range(8):
            rr = r if i % 2 == 0 else r * 0.28
            t = i * math.pi / 4
            pts.append((cx + rr * math.sin(t), cy - rr * math.cos(t)))
        d.polygon(pts, fill=W)
    star(450, 560, 400); star(800, 240, 190); star(820, 820, 140)
    return im


def sun():
    im, d = wi.canvas(); c = S / 2
    d.ellipse((c - 220, c - 220, c + 220, c + 220), fill=W)
    for i in range(12):
        t = i * math.pi / 6
        r0, r1 = 290, 470 if i % 2 == 0 else 400
        w = 0.12
        d.polygon([(c + r0 * math.sin(t - w), c - r0 * math.cos(t - w)), (c + r1 * math.sin(t), c - r1 * math.cos(t)),
                   (c + r0 * math.sin(t + w), c - r0 * math.cos(t + w))], fill=W)
    return im


def void():
    im, d = wi.canvas(); c = S / 2
    for arm in range(3):
        pts = []
        for i in range(60):
            f = i / 59
            t = arm * 2 * math.pi / 3 + f * 3.2
            r = 90 + 380 * f
            pts.append((c + r * math.cos(t), c + r * math.sin(t)))
        d.line(pts, fill=W, width=int(80))
    d.ellipse((c - 110, c - 110, c + 110, c + 110), fill=W)
    d.ellipse((c - 60, c - 60, c + 60, c + 60), fill=0)
    return im


def nightshade():
    im, d = wi.canvas(); c = S / 2
    d.polygon([(c - 40, 80), (c + 360, 200), (c + 120, 420), (c - 20, 340)], fill=W)   # the leaf
    d.line([(c - 30, 120), (c - 60, 520)], fill=W, width=40)   # the stem
    for (x, y) in ((c - 210, 640), (c + 90, 600), (c - 60, 860)):   # three berries
        d.ellipse((x - 150, y - 150, x + 150, y + 150), fill=W)
        d.ellipse((x - 80, y - 90, x - 30, y - 40), fill=0)
    return im


def spores():
    im, d = wi.canvas(); c = S / 2
    for (x, y, r) in ((c, 520, 210), (c - 300, 330, 100), (c + 300, 300, 120), (c - 280, 760, 120), (c + 290, 760, 95), (c, 150, 80), (c, 900, 80)):
        d.ellipse((x - r, y - r, x + r, y + r), fill=W)
        d.ellipse((x - r * 0.45, y - r * 0.45, x + r * 0.45, y + r * 0.45), fill=0)
    return im


def blood():
    im, d = wi.canvas(); c = S / 2
    d.polygon([(c, 40), (c + 300, 520), (c + 320, 700), (c + 220, 880), (c, 960), (c - 220, 880), (c - 320, 700), (c - 300, 520)], fill=W)
    d.ellipse((c - 200, 560, c - 90, 720), fill=0)   # its glint
    return im


def wind():
    im, d = wi.canvas()
    for (y, x0, x1, r) in ((260, 100, 700, 150), (520, 60, 860, 170), (780, 160, 640, 120)):
        d.line([(x0, y), (x1, y)], fill=W, width=70)
        d.arc((x1 - r, y - 2 * r, x1 + r, y), 270, 180 + 359, fill=W, width=70)   # the curl over its end
    return im


def dragon():
    im, d = wi.canvas(); c = S / 2
    for s in (-1, 1):   # the wings
        d.polygon([(c, 420), (c + s * 470, 160), (c + s * 420, 360), (c + s * 480, 420), (c + s * 380, 520), (c + s * 420, 620), (c, 560)], fill=W)
    d.polygon([(c - 60, 300), (c + 60, 300), (c + 40, 840), (c, 990), (c - 40, 840)], fill=W)   # the body and tail
    d.polygon([(c - 40, 300), (c, 150), (c + 40, 300)], fill=W)   # the head
    return im


def flask():
    im, d = wi.canvas(); c = S / 2
    d.rounded_rectangle((c - 60, 60, c + 60, 380), radius=20, fill=W)
    d.ellipse((c - 300, 330, c + 300, 960), fill=W)
    d.line([(c - 220, 640), (c + 220, 640)], fill=0, width=22)
    return im


CELLS = [wi.sickle, wi.scythe, greatsword, wi.wand, wi.javelin, sword, robe, skull,
         flame, ice, lightning, stars, sun, void, nightshade, spores, blood, wind, dragon, flask]
COLS, ROWS, CELL = 8, 3, 256


def cell(fn):
    im = fn().filter(ImageFilter.MaxFilter(15))
    if fn in (wi.sickle, wi.scythe, greatsword, wi.wand, wi.javelin, sword):
        im = im.rotate(-45, resample=Image.BICUBIC, center=(S / 2, S / 2))   # (the weapons laid corner to corner, as their inventory icons)
    box = im.getbbox()
    side = max(box[2] - box[0], box[3] - box[1])
    cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    sq = im.crop((int(cx - side / 2), int(cy - side / 2), int(cx + side / 2), int(cy + side / 2)))
    a = sq.resize((CELL - 24, CELL - 24), Image.LANCZOS)
    out = Image.new('L', (CELL, CELL), 0); out.paste(a, (12, 12))
    return out


def build(preview=None):
    sheet = Image.new('RGBA', (COLS * CELL, ROWS * CELL), (255, 255, 255, 0))
    for i, fn in enumerate(CELLS):
        a = cell(fn)
        tile = Image.new('RGBA', (CELL, CELL), (255, 255, 255, 255)); tile.putalpha(a)
        sheet.paste(tile, ((i % COLS) * CELL, (i // COLS) * CELL))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(OUT)
    if preview:
        bg = Image.new('RGBA', sheet.size, (30, 22, 16, 255)); bg.alpha_composite(sheet); bg.convert('RGB').save(preview)
    print(OUT)


if __name__ == '__main__':
    build(sys.argv[1] if len(sys.argv) > 1 else None)
