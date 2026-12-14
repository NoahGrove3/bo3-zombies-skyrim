#!/usr/bin/env python3
"""(Noah, Dec 11, 12:14: "can you also update the inventory icons for all of our modded weapons so it actually shows what the weapon is?
So, for example, the javelin inventory icon should be a javelin, not a staff. And the wand icon should look like a wand, and vice versa for
the rest of them.") our own inventory icons, in SkyUI's way: one SWF whose frames are labelled, each frame a white glyph on a 128 px
square (SkyUI tints it), the weapon laid corner to corner as SkyUI's own are. Inventory Interface Information Injector points each of our
weapons at its frame (tools/gen.py).

    python3 tools/weaponicons.py [preview.png]   -> assets/fx/Interface/CurseOfAlduin/weaponicons.swf

Kinds: javelin, wand, sickle, scythe, quarterstaff, claws, pike, halberd, rapier, maul. Drawn here from simple shapes (nothing copied).
"""
import math, pathlib, struct, sys, zlib
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / 'assets' / 'fx' / 'Interface' / 'CurseOfAlduin' / 'weaponicons.swf'
S = 1024   # drawn at 8x, upright (the point at the top), then laid corner to corner
W = 255


def canvas():
    im = Image.new('L', (S, S), 0)
    return im, ImageDraw.Draw(im)


def shaft(d, x, y0, y1, w):
    d.rounded_rectangle((x - w / 2, y0, x + w / 2, y1), radius=w / 2, fill=W)


def bands(d, x, ys, w, h=16):
    for y in ys:
        d.rounded_rectangle((x - w / 2, y - h / 2, x + w / 2, y + h / 2), radius=5, fill=W)


def cut(d, pts):   # a gap cut back out of the glyph (its detail lines)
    d.line(pts, fill=0, width=10)


def javelin():
    im, d = canvas(); c = S / 2
    shaft(d, c, 300, 930, 30)
    # the leaf-shaped head, its point to the top, a swept wing each side at its foot
    d.polygon([(c, 30), (c + 60, 160), (c + 66, 250), (c + 24, 330), (c - 24, 330), (c - 66, 250), (c - 60, 160)], fill=W)
    for sx in (1, -1):
        d.polygon([(c + sx * 40, 270), (c + sx * 140, 220), (c + sx * 110, 300), (c + sx * 150, 380), (c + sx * 40, 340)], fill=W)
    cut(d, [(c, 100), (c, 280)])
    bands(d, c, [350, 600, 860], 46)
    d.polygon([(c - 22, 920), (c + 22, 920), (c, 1000)], fill=W)   # the butt spike
    return im


def wand():
    im, d = canvas(); c = S / 2
    shaft(d, c, 260, 900, 40)
    d.polygon([(c - 26, 860), (c + 26, 860), (c + 16, 950), (c - 16, 950)], fill=W)
    bands(d, c, [300, 640], 64, 22)
    for sx in (1, -1):   # the brass claws cupping the glass ball
        d.polygon([(c + sx * 18, 280), (c + sx * 84, 190), (c + sx * 74, 130), (c + sx * 52, 200), (c + sx * 10, 250)], fill=W)
    d.ellipse((c - 92, 70, c + 92, 254), fill=W)
    d.ellipse((c - 52, 104, c - 16, 140), fill=0)   # the glint on the glass
    return im


def sickle():
    im, d = canvas(); c = S / 2
    # the crescent: one disc less another set off from it, the hook opening to the lower right; the grip below it
    d.ellipse((c - 330, 60, c + 270, 660), fill=W)
    d.ellipse((c - 230, 130, c + 330, 690), fill=0)
    d.rectangle((c + 20, 560, c + 400, 760), fill=0)
    d.rectangle((c - 400, 600, c + 400, 760), fill=0)   # (the crescent ends where the grip takes it)
    shaft(d, c - 255, 560, 960, 60)
    bands(d, c - 255, [610, 920], 86, 26)
    return im


def scythe():
    im, d = canvas(); c = S / 2 + 140
    shaft(d, c, 110, 990, 34)
    bands(d, c, [620, 900], 50)
    blade = [(c, 120), (c - 140, 110), (c - 300, 150), (c - 430, 230), (c - 520, 360), (c - 450, 300), (c - 330, 240), (c - 180, 215), (c, 230)]
    d.polygon(blade, fill=W)
    return im


def quarterstaff():
    im, d = canvas(); c = S / 2
    shaft(d, c, 60, 964, 36)
    for y0, y1 in ((60, 200), (824, 964)):
        d.rounded_rectangle((c - 30, y0, c + 30, y1), radius=26, fill=W)
    bands(d, c, [240, 784], 60)
    return im


def claws():
    im, d = canvas(); c = S / 2
    d.rounded_rectangle((c - 160, 620, c + 160, 760), radius=40, fill=W)   # the knuckle plate
    shaft(d, c, 740, 960, 70)
    for k in (-1, 0, 1):
        bx = c + k * 105
        d.polygon([(bx - 36, 630), (bx + 36, 630), (bx + 50 + k * 40, 330), (bx + k * 70 + 70, 70), (bx + k * 40, 330)], fill=W)
    return im


def pike():
    im, d = canvas(); c = S / 2
    shaft(d, c, 240, 990, 30)
    d.polygon([(c, 20), (c + 44, 160), (c + 30, 250), (c - 30, 250), (c - 44, 160)], fill=W)
    bands(d, c, [262, 600], 52)
    return im


def halberd():
    im, d = canvas(); c = S / 2 - 40
    shaft(d, c, 120, 990, 32)
    d.polygon([(c, 20), (c + 30, 130), (c - 30, 130)], fill=W)   # the spike
    d.polygon([(c + 10, 170), (c + 230, 120), (c + 290, 240), (c + 250, 380), (c + 10, 330)], fill=W)   # the axe blade
    d.polygon([(c - 10, 200), (c - 150, 250), (c - 10, 290)], fill=W)   # the back hook
    bands(d, c, [360, 880], 50)
    return im


def rapier():
    im, d = canvas(); c = S / 2
    d.polygon([(c, 30), (c + 16, 640), (c - 16, 640)], fill=W)   # the long thin blade
    d.ellipse((c - 110, 600, c + 110, 720), outline=W, width=26)   # the swept cup guard
    d.rounded_rectangle((c - 140, 650, c + 140, 680), radius=14, fill=W)
    shaft(d, c, 690, 900, 44)
    d.ellipse((c - 40, 890, c + 40, 970), fill=W)
    return im


def maul():
    im, d = canvas(); c = S / 2
    shaft(d, c, 300, 980, 40)
    d.rounded_rectangle((c - 200, 120, c + 200, 340), radius=30, fill=W)
    bands(d, c, [400, 900], 60)
    return im


KINDS = {'javelin': javelin, 'wand': wand, 'sickle': sickle, 'scythe': scythe, 'quarterstaff': quarterstaff, 'claws': claws,
         'pike': pike, 'halberd': halberd, 'rapier': rapier, 'maul': maul}


def glyph(fn):
    im = fn().filter(ImageFilter.MaxFilter(23))   # (in game, the first try read thin beside SkyUI's own: every stroke thickened)
    im = im.rotate(-45, resample=Image.BICUBIC, center=(S / 2, S / 2))   # (the point to the upper right, as SkyUI's lie)
    box = im.getbbox()
    side = max(box[2] - box[0], box[3] - box[1])
    cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    sq = im.crop((int(cx - side / 2), int(cy - side / 2), int(cx + side / 2), int(cy + side / 2)))
    a = sq.resize((120, 120), Image.LANCZOS)
    out = Image.new('L', (128, 128), 0); out.paste(a, (4, 4))
    return out


# ---- a plain SWF: each frame one bitmap glyph, labelled ----
def tag(t, body):
    return struct.pack('<H', (t << 6) | 0x3F) + struct.pack('<I', len(body)) + body


def rect(xmin, xmax, ymin, ymax):
    vals = [xmin, xmax, ymin, ymax]
    nb = max(max(abs(v).bit_length() for v in vals) + 1, 2)
    bits = f'{nb:05b}' + ''.join(format(v & ((1 << nb) - 1), f'0{nb}b') for v in vals)
    bits += '0' * (-len(bits) % 8)
    return bytes(int(bits[i:i + 8], 2) for i in range(0, len(bits), 8))


def bitbytes(bits):
    bits += '0' * (-len(bits) % 8)
    return bytes(int(bits[i:i + 8], 2) for i in range(0, len(bits), 8))


def sb(v, n): return format(v & ((1 << n) - 1), f'0{n}b')


def shape(cid, bid, px):
    tw = px * 20
    body = struct.pack('<H', cid) + rect(0, tw, 0, tw)
    # one fill: the bitmap, clipped, scaled 20 twips a pixel (16.16 fixed)
    sc = 20 << 16
    nb = sc.bit_length() + 1
    m = '1' + f'{nb:05b}' + sb(sc, nb) + sb(sc, nb) + '0' + '00000'
    body += bytes([1, 0x41]) + struct.pack('<H', bid) + bitbytes(m)
    body += bytes([0])   # no line styles
    body += bytes([0x10])   # 1 fill bit, 0 line bits
    nbm = max(tw.bit_length() + 1, 2)
    recs = '0' + '00101'   # style change: fill style 1 (inside a clockwise square, y down), move to
    recs += f'{nbm:05b}' + sb(0, nbm) + sb(0, nbm) + '1'
    def line(dx, dy):
        n = max(abs(dx).bit_length() + 1, abs(dy).bit_length() + 1, 2)
        if dx == 0: return '11' + f'{n - 2:04b}' + '0' + '1' + sb(dy, n)
        return '11' + f'{n - 2:04b}' + '0' + '0' + sb(dx, n)
    recs += line(tw, 0) + line(0, tw) + line(-tw, 0) + line(0, -tw) + '000000'
    return tag(2, body + bitbytes(recs))


TIER_PIPS = (0, 1, 2, 3)


def tiered(g, t):
    """(Noah, Dec 14, B9: his pick "Ring + pips icon" - Base grey, Tier I green, Tier II blue, Legendary gold, tinted by the rule) the glyph
    drawn smaller inside a ring, and under it a pip for each tier"""
    big = Image.new('L', (512, 512), 0); d = ImageDraw.Draw(big)
    d.ellipse((14, 14, 498, 498), outline=W, width=26)
    inner = g.resize((300, 300), Image.LANCZOS)
    big.paste(inner, (106, 78), inner)
    n = TIER_PIPS[t]
    for k in range(n):
        x = 256 + (k - (n - 1) / 2) * 62
        d.ellipse((x - 21, 400 - 21, x + 21, 400 + 21), fill=W)
    return big.resize((128, 128), Image.LANCZOS)


def build(preview=None):
    names = list(KINDS) + [f'{k}_t{t}' for k in KINDS for t in range(4)]
    tags = [tag(69, struct.pack('<I', 0)), tag(9, bytes([0, 0, 0]))]
    frames = []
    cid = 1
    pv = Image.new('L', (128 * len(names), 128), 0)
    for i, n in enumerate(names):
        g = glyph(KINDS[n]) if n in KINDS else tiered(glyph(KINDS[n.rsplit('_t', 1)[0]]), int(n.rsplit('_t', 1)[1]))
        pv.paste(g, (128 * i, 0))
        a = np.asarray(g, np.uint8)
        argb = np.zeros((128, 128, 4), np.uint8); argb[..., 0] = a; argb[..., 1] = a; argb[..., 2] = a; argb[..., 3] = a   # (premultiplied white)
        bm = struct.pack('<HBHH', cid, 5, 128, 128) + zlib.compress(argb.tobytes(), 9)
        tags.append(tag(36, bm)); tags.append(shape(cid + 1, cid, 128))
        frames.append((n, cid + 1)); cid += 2
    for i, (n, sid) in enumerate(frames):
        if i: tags.append(tag(28, struct.pack('<H', 1)))
        tags.append(tag(26, bytes([0x02]) + struct.pack('<HH', 1, sid)))
        tags.append(tag(43, n.encode() + b'\0'))
        tags.append(struct.pack('<H', 1 << 6))
    tags.append(struct.pack('<H', 0))
    body = rect(0, 2560, 0, 2560) + struct.pack('<HH', 24 << 8, len(frames)) + b''.join(tags)
    data = b'FWS' + bytes([10]) + struct.pack('<I', 8 + len(body)) + body
    OUT.parent.mkdir(parents=True, exist_ok=True); OUT.write_bytes(data)
    if preview: pv.save(preview)
    print(OUT.relative_to(ROOT), len(data), 'bytes,', len(frames), 'icons:', ', '.join(names))


if __name__ == '__main__':
    build(sys.argv[1] if len(sys.argv) > 1 else None)
