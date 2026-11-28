"""(Noah, Nov 28: "the icons for the kit, weapons, the armory, and the brews, as well as the trial icons, need to be enhanced and
polished") the Echo Altar's icons drawn properly: filled, carved-looking glyphs (a light face, a dark engraved line inside, a soft
edge), each drawn at 4x and brought down so the edges are clean. White, tinted in the game (src/HudTally.inl AltarIcon).

    python3 tools/altaricons.py   -> assets/ui/altaricons.png (8 x 2 cells of 128 px)

    0 Your Kit (a shield, a cross on it)   1 Armory (crossed swords)   2 Brews (a stoppered flask)   3 Thu'um (a voice's three waves)
    4 Trials (a seal, four notches)        5 Talk (a word-box)          6 Whispers (a spiral of three)  7 a weapon (a sword)
    8 a spell (a flame)                    9 a conjuring (a rune ring)  10 an armour set (a helm)       11 a flask (filled)
    12 trial I, Slay the Undead (a skull)  13 trial II, the Stone's Whisper (a standing stone, an eye)
    14 trial III, Hold the Light (a lantern)  15 trial IV, Break the Priest's Seals (a cracked seal)"""
import math, pathlib
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = pathlib.Path(__file__).resolve().parent.parent / 'assets' / 'ui' / 'altaricons.png'
C, SS = 128, 4
S = C * SS


def canvas():
    return Image.new('L', (S, S), 0)


def P(pts):
    return [(x * S, y * S) for x, y in pts]


def ring(d, cx, cy, r, w):
    d.ellipse([(cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S], outline=255, width=int(w * S))


def finish(face, carve=None):
    """face: the glyph's filled shape (L); carve: lines cut into it (L) - returns RGBA white with a carved, bevelled look"""
    f = np.asarray(face).astype(np.float32) / 255
    if carve is not None:
        c = np.asarray(carve).astype(np.float32) / 255
        f = np.clip(f - c * 0.62, 0, 1)
    # a light from the top left: a touch brighter there, darker at the bottom right (the edge's own slope)
    a = Image.fromarray((f * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(SS * 1.2))
    g = np.asarray(a).astype(np.float32) / 255
    gy, gx = np.gradient(g)
    shade = np.clip(1.0 + (-gx - gy) * 6.0, 0.72, 1.12)
    lum = np.clip(shade, 0, 1)
    rgba = np.dstack([lum * 255, lum * 252, lum * 246, f * 255]).astype(np.uint8)
    im = Image.fromarray(rgba, 'RGBA').resize((C, C), Image.LANCZOS)
    return im


def shield():
    im, cv = canvas(), canvas()
    d = ImageDraw.Draw(im)
    pts = [(0.5, 0.1), (0.84, 0.2), (0.82, 0.52)] + [(0.5 + 0.32 * math.cos(t), 0.52 + 0.4 * math.sin(t)) for t in np.linspace(0.0, math.pi, 20)] + [(0.18, 0.52), (0.16, 0.2)]
    d.polygon(P(pts), fill=255)
    c = ImageDraw.Draw(cv)
    c.rectangle(P([(0.46, 0.25), (0.54, 0.78)]), fill=255)
    c.rectangle(P([(0.3, 0.4), (0.7, 0.48)]), fill=255)
    inner = [(0.5, 0.16), (0.78, 0.24), (0.76, 0.52)] + [(0.5 + 0.26 * math.cos(t), 0.52 + 0.34 * math.sin(t)) for t in np.linspace(0.0, math.pi, 20)] + [(0.24, 0.52), (0.22, 0.24)]
    c.line(P(inner + inner[:1]), fill=255, width=int(0.025 * S))
    return finish(im, cv)


def sword_shape(d, ang, cx=0.5, cy=0.5, L=0.78, w=0.06):
    ca, sa = math.cos(ang), math.sin(ang)
    def T(x, y):   # (along, across) -> picture
        return (cx + x * ca - y * sa, cy + x * sa + y * ca)
    blade = [T(-0.12, -w), T(L * 0.5 - 0.06, -w), T(L * 0.5, 0), T(L * 0.5 - 0.06, w), T(-0.12, w)]
    guard = [T(-0.12, -w * 3.2), T(-0.08, -w * 3.2), T(-0.08, w * 3.2), T(-0.12, w * 3.2)]
    grip = [T(-0.12, -w * 0.6), T(-L * 0.5 + 0.06, -w * 0.6), T(-L * 0.5 + 0.06, w * 0.6), T(-0.12, w * 0.6)]
    d.polygon(P(blade), fill=255)
    d.polygon(P(guard), fill=255)
    d.polygon(P(grip), fill=255)
    px, py = T(-L * 0.5 + 0.03, 0)
    d.ellipse([(px - 0.045) * S, (py - 0.045) * S, (px + 0.045) * S, (py + 0.045) * S], fill=255)
    return T


def swords():
    im, cv = canvas(), canvas()
    d, c = ImageDraw.Draw(im), ImageDraw.Draw(cv)
    for a in (-math.pi / 4, -3 * math.pi / 4):
        sword_shape(d, a + math.pi, L=0.86, w=0.055)
    return finish(im, cv)


def flask(filled=False):
    im, cv = canvas(), canvas()
    d, c = ImageDraw.Draw(im), ImageDraw.Draw(cv)
    d.rectangle(P([(0.42, 0.12), (0.58, 0.2)]), fill=255)   # the stopper
    d.polygon(P([(0.44, 0.2), (0.56, 0.2), (0.56, 0.38), (0.8, 0.78), (0.74, 0.88), (0.26, 0.88), (0.2, 0.78), (0.44, 0.38)]), fill=255)
    if filled:
        c.polygon(P([(0.32, 0.62), (0.68, 0.62), (0.76, 0.78), (0.72, 0.84), (0.28, 0.84), (0.24, 0.78)]), fill=150)
        for bx, by, r in ((0.45, 0.72, 0.03), (0.56, 0.68, 0.02), (0.52, 0.77, 0.022)):
            c.ellipse(P([(bx - r, by - r), (bx + r, by + r)]), fill=255)
    else:
        c.line(P([(0.33, 0.62), (0.67, 0.62)]), fill=255, width=int(0.03 * S))
    c.line(P([(0.5, 0.42), (0.5, 0.5)]), fill=255, width=int(0.02 * S))
    return finish(im, cv)


def waves():
    im = canvas()
    d = ImageDraw.Draw(im)
    for k, (r, w) in enumerate(((0.22, 0.1), (0.42, 0.09), (0.62, 0.08))):
        box = P([(0.16 - r, 0.5 - r), (0.16 + r, 0.5 + r)])
        d.arc(box, -42, 42, fill=255, width=int(w * S))
    d.polygon(P([(0.1, 0.4), (0.2, 0.5), (0.1, 0.6)]), fill=255)
    return finish(im)


def seal():
    im, cv = canvas(), canvas()
    d, c = ImageDraw.Draw(im), ImageDraw.Draw(cv)
    d.ellipse(P([(0.14, 0.14), (0.86, 0.86)]), fill=255)
    for q in range(4):
        a = q * math.pi / 2 + math.pi / 4
        x, y = 0.5 + math.cos(a) * 0.4, 0.5 + math.sin(a) * 0.4
        d.polygon(P([(x + math.cos(a) * 0.08, y + math.sin(a) * 0.08), (x + math.cos(a + 1.6) * 0.07, y + math.sin(a + 1.6) * 0.07), (x - math.cos(a) * 0.05, y - math.sin(a) * 0.05), (x + math.cos(a - 1.6) * 0.07, y + math.sin(a - 1.6) * 0.07)]), fill=255)
    ring(c, 0.5, 0.5, 0.27, 0.025)
    c.line(P([(0.5, 0.5), (0.5, 0.33)]), fill=255, width=int(0.035 * S))
    c.line(P([(0.5, 0.5), (0.62, 0.57)]), fill=255, width=int(0.035 * S))
    return finish(im, cv)


def talk():
    im, cv = canvas(), canvas()
    d, c = ImageDraw.Draw(im), ImageDraw.Draw(cv)
    d.rounded_rectangle(P([(0.12, 0.18), (0.88, 0.66)]), radius=int(0.1 * S), fill=255)
    d.polygon(P([(0.26, 0.6), (0.44, 0.62), (0.22, 0.86)]), fill=255)
    for yy, x1 in ((0.34, 0.74), (0.48, 0.6)):
        c.line(P([(0.26, yy), (x1, yy)]), fill=255, width=int(0.045 * S))
    return finish(im, cv)


def spiral():
    im = canvas()
    d = ImageDraw.Draw(im)
    for q in range(3):
        a0 = q * 2 * math.pi / 3
        pts = [(0.5 + math.cos(a0 + t) * (0.05 + t * 0.12), 0.5 + math.sin(a0 + t) * (0.05 + t * 0.12)) for t in np.linspace(0, 3.0, 50)]
        d.line(P(pts), fill=255, width=int(0.06 * S), joint='curve')
        ex, ey = pts[-1]
        d.ellipse(P([(ex - 0.045, ey - 0.045), (ex + 0.045, ey + 0.045)]), fill=255)
    return finish(im)


def sword():
    im, cv = canvas(), canvas()
    d, c = ImageDraw.Draw(im), ImageDraw.Draw(cv)
    T = sword_shape(d, -math.pi / 2, L=0.9, w=0.07)
    c.line(P([T(-0.05, 0), T(0.38, 0)]), fill=255, width=int(0.02 * S))
    return finish(im, cv)


def flame():
    im, cv = canvas(), canvas()
    d, c = ImageDraw.Draw(im), ImageDraw.Draw(cv)
    out = []
    for t in np.linspace(0, 1, 60):   # (a teardrop that licks up to a point, its right side curling)
        a = t * 2 * math.pi
        r = 0.3 * (1 - 0.55 * max(0.0, math.sin(a - math.pi / 2)) ** 3)
        out.append((0.5 + math.cos(a) * r * 0.85, 0.6 + math.sin(a) * r))
    pts = [(0.5, 0.06)] + [p for p in out if p[1] > 0.42] + [(0.5, 0.06)]
    pts = [(0.5, 0.06), (0.66, 0.3), (0.78, 0.52), (0.78, 0.68), (0.68, 0.84), (0.5, 0.9), (0.32, 0.84), (0.22, 0.68), (0.24, 0.5), (0.34, 0.36), (0.4, 0.46), (0.44, 0.3)]
    d.polygon(P(pts), fill=255)
    c.polygon(P([(0.5, 0.42), (0.6, 0.6), (0.6, 0.72), (0.5, 0.8), (0.4, 0.72), (0.42, 0.58)]), fill=255)
    return finish(im, cv)


def runes():
    im, cv = canvas(), canvas()
    d, c = ImageDraw.Draw(im), ImageDraw.Draw(cv)
    ring(d, 0.5, 0.5, 0.38, 0.09)
    for q in range(6):
        a = q * math.pi / 3
        x, y = 0.5 + math.cos(a) * 0.38, 0.5 + math.sin(a) * 0.38
        c.line(P([(x - 0.03, y - 0.04), (x + 0.03, y + 0.04)]), fill=255, width=int(0.025 * S))
    d.polygon(P([(0.5, 0.26), (0.7, 0.62), (0.3, 0.62)]), fill=255)
    c.polygon(P([(0.5, 0.36), (0.62, 0.57), (0.38, 0.57)]), fill=255)
    return finish(im, cv)


def helm():
    im, cv = canvas(), canvas()
    d, c = ImageDraw.Draw(im), ImageDraw.Draw(cv)
    d.chord(P([(0.2, 0.12), (0.8, 0.72)]), 180, 360, fill=255)
    d.polygon(P([(0.2, 0.42), (0.8, 0.42), (0.78, 0.74), (0.6, 0.88), (0.4, 0.88), (0.22, 0.74)]), fill=255)
    c.polygon(P([(0.28, 0.46), (0.45, 0.47), (0.45, 0.55), (0.3, 0.53)]), fill=255)   # the eye slits either side of the nose guard
    c.polygon(P([(0.72, 0.46), (0.55, 0.47), (0.55, 0.55), (0.7, 0.53)]), fill=255)
    c.line(P([(0.38, 0.66), (0.4, 0.8)]), fill=255, width=int(0.02 * S))
    c.line(P([(0.62, 0.66), (0.6, 0.8)]), fill=255, width=int(0.02 * S))
    c.arc(P([(0.26, 0.18), (0.74, 0.66)]), 200, 340, fill=255, width=int(0.02 * S))
    return finish(im, cv)


def skull():
    im, cv = canvas(), canvas()
    d, c = ImageDraw.Draw(im), ImageDraw.Draw(cv)
    d.ellipse(P([(0.18, 0.1), (0.82, 0.7)]), fill=255)
    d.rounded_rectangle(P([(0.32, 0.56), (0.68, 0.86)]), radius=int(0.05 * S), fill=255)
    for ex in (0.36, 0.64):
        c.ellipse(P([(ex - 0.1, 0.36), (ex + 0.1, 0.54)]), fill=255)
    c.polygon(P([(0.5, 0.56), (0.55, 0.66), (0.45, 0.66)]), fill=255)
    for tx in (0.42, 0.5, 0.58):
        c.line(P([(tx, 0.72), (tx, 0.84)]), fill=255, width=int(0.022 * S))
    return finish(im, cv)


def stone():
    im, cv = canvas(), canvas()
    d, c = ImageDraw.Draw(im), ImageDraw.Draw(cv)
    d.polygon(P([(0.34, 0.9), (0.3, 0.3), (0.38, 0.12), (0.62, 0.1), (0.7, 0.28), (0.68, 0.9)]), fill=255)
    c.ellipse(P([(0.37, 0.38), (0.63, 0.54)]), fill=255)
    c.ellipse(P([(0.455, 0.41), (0.545, 0.51)]), fill=0)   # (the eye's pupil, left standing)
    c.line(P([(0.4, 0.68), (0.6, 0.66)]), fill=255, width=int(0.02 * S))
    c.line(P([(0.42, 0.76), (0.56, 0.78)]), fill=255, width=int(0.02 * S))
    return finish(im, cv)


def lantern():
    im, cv = canvas(), canvas()
    d, c = ImageDraw.Draw(im), ImageDraw.Draw(cv)
    ring(d, 0.5, 0.1, 0.06, 0.035)
    d.polygon(P([(0.34, 0.24), (0.66, 0.24), (0.58, 0.16), (0.42, 0.16)]), fill=255)
    d.rectangle(P([(0.3, 0.24), (0.7, 0.8)]), fill=255)
    d.polygon(P([(0.3, 0.8), (0.7, 0.8), (0.62, 0.9), (0.38, 0.9)]), fill=255)
    c.rectangle(P([(0.37, 0.3), (0.63, 0.74)]), fill=230)
    c.polygon(P([(0.5, 0.34), (0.58, 0.55), (0.5, 0.7), (0.42, 0.55)]), fill=0)   # (the flame inside, left standing)
    return finish(im, cv)


def cracked():
    im, cv = canvas(), canvas()
    d, c = ImageDraw.Draw(im), ImageDraw.Draw(cv)
    d.ellipse(P([(0.14, 0.14), (0.86, 0.86)]), fill=255)
    ring(c, 0.5, 0.5, 0.28, 0.025)
    c.line(P([(0.54, 0.12), (0.46, 0.34), (0.56, 0.46), (0.44, 0.62), (0.52, 0.88)]), fill=255, width=int(0.05 * S))
    c.line(P([(0.56, 0.46), (0.76, 0.5)]), fill=255, width=int(0.03 * S))
    return finish(im, cv)


def main():
    icons = [shield(), swords(), flask(), waves(), seal(), talk(), spiral(), sword(),
             flame(), runes(), helm(), flask(True), skull(), stone(), lantern(), cracked()]
    atlas = Image.new('RGBA', (8 * C, 2 * C), (0, 0, 0, 0))
    for i, im in enumerate(icons):
        atlas.paste(im, ((i % 8) * C, (i // 8) * C))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    atlas.save(OUT)
    print(OUT, atlas.size)


if __name__ == '__main__':
    main()
