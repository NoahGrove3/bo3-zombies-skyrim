"""(Noah, Nov 29: "For the player light source I want to make a player aura of light embers of fire not dense enough to blind
vision titled "Dragonborn Cloak" as an equipable and unequipable item in the players inventory") the Dragonborn Cloak.

(Noah, Dec 3: "the Dragonborn cloak does not look how it does in the preview on the workshop" - "What the preview shows in the
workshop should be exactly what I see in game, if not better") rebuilt to the preview (docs/workshop/v2/ideas.js, lightView
'cloak'): about 140 small warm embers, born round you from your feet to your waist, rising steadily past your head and fading
in and out as they go. In the game they ride three thin rings round you (radius ~30-42, the preview's 30-46 in its units), each
a band of loose sparks that slides upward without end at its own pace (a looping texture scroll, so the rise is smooth and
never repeats in step); each band fades in near your feet and out above your head, as each of the preview's embers fades.
A few of the old flickering flipbook embers stay among them for life. The cloak rides your third-person body (src/Gun.cpp
TickLightOrb), so in first person it is not in your view; its warm light (the preview's #ff9a4a) stays.

    python3 tools/dragoncloak.py  ->  assets/fx/Meshes/CurseOfAlduin/fx/dragoncloak.nif
                                      assets/fx/Textures/CurseOfAlduin/fx/cloak_embers.dds"""
import io, math, pathlib, random, struct, subprocess
import numpy as np
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / 'assets' / 'fx' / 'Meshes' / 'CurseOfAlduin' / 'fx' / 'dragoncloak.nif'
TEXOUT = ROOT / 'assets' / 'fx' / 'Textures' / 'CurseOfAlduin' / 'fx' / 'cloak_embers.dds'
TEX = 'CurseOfAlduin\\fx\\cloak_embers.dds'
WORK = ROOT / 'build' / 'dragoncloak'
TOOLS = pathlib.Path('/home/claude/tools')
TW, TH = 256, 512          # one tile of the ember band (it repeats round each ring)
DOTS = 22                  # embers in a tile
SEG = 24                   # sides of each ring
Z0, Z1 = 2.0, 168.0        # the band's foot and top (the head is at ~128)
# (radius, tiles round, scroll seconds for one tile's height): three rings at their own speeds - the preview's embers rise
# 38 of its units a second (about 34 of the game's), each ring a little faster or slower
RINGS = ((30.0, 2, 5.5), (36.0, 2, 6.6), (42.0, 3, 5.2))
FLICKER = 0                # (Dec 3 play-test: the flipbook embers read as long streaks beside the preview's round sparks - none)


def ember_tile():
    """A tileable band of soft warm sparks on black: each a hot core in a small glow, drawn a touch taller than wide (it moves)."""
    rnd = random.Random(1203)
    img = np.zeros((TH, TW, 3), np.float32)
    yy, xx = np.mgrid[0:TH, 0:TW].astype(np.float32)
    hot, warm = np.array([1.0, 0.82, 0.48]), np.array([1.0, 0.54, 0.24])   # (#ffd27a, #ff8a3c: the preview's two)
    for _ in range(DOTS):
        cx, cy = rnd.uniform(0, TW), rnd.uniform(0, TH)
        r = rnd.uniform(1.8, 3.2)
        col = hot if rnd.random() < 0.45 else warm
        k = rnd.uniform(0.7, 1.0)
        for ox in (-TW, 0, TW):          # (drawn across the edges too, so the tile wraps)
            for oy in (-TH, 0, TH):
                dx, dy = (xx - cx - ox), (yy - cy - oy) / 1.35
                d2 = dx * dx + dy * dy
                core = np.exp(-d2 / (2 * (r * 0.45) ** 2))
                glow = np.exp(-d2 / (2 * (r * 1.6) ** 2)) * 0.35
                img += (core + glow)[..., None] * col * k
    img = np.clip(img, 0, 1)
    im = Image.fromarray((img * 255).astype(np.uint8), 'RGB').convert('RGBA')
    # uncompressed, with every mip level: block compression smears small bright sparks into squares
    levels, cur = [], im
    while True:
        levels.append(cur)
        if min(cur.size) <= 4: break
        cur = cur.resize((max(4, cur.size[0] // 2), max(4, cur.size[1] // 2)), Image.BOX)
    payload = b''
    for lv in levels:
        b = io.BytesIO(); lv.save(b, format='DDS'); payload += b.getvalue()[128:]
    b = io.BytesIO(); im.save(b, format='DDS'); hdr = bytearray(b.getvalue()[:128])
    struct.pack_into('<I', hdr, 8, struct.unpack_from('<I', hdr, 8)[0] | 0x20000)
    struct.pack_into('<I', hdr, 28, len(levels))
    struct.pack_into('<I', hdr, 108, struct.unpack_from('<I', hdr, 108)[0] | 0x8 | 0x400000)
    TEXOUT.parent.mkdir(parents=True, exist_ok=True)
    TEXOUT.write_bytes(bytes(hdr) + payload)


def fade(z):
    """the band's brightness up its height: in from the feet, full through the body, out above the head (the preview's
    sin(pi * age / life) as the embers rise)"""
    k = (z - Z0) / (Z1 - Z0)
    return max(0.0, math.sin(math.pi * min(1.0, k * 1.08))) ** 0.8


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    ember_tile()
    rows = [f'out {OUT}']
    levels = [Z0, 22.0, 50.0, 85.0, 120.0, 148.0, Z1]
    for n, (R, tiles, period) in enumerate(RINGS):
        rows.append(f'shape ring{n} tex={TEX} color=1,1,1,1 scale=0.6 blend=add vscroll={period:.2f}')
        rnd = random.Random(31 + n)
        u0 = rnd.random()   # (each ring's sparks set off from their own place)
        for i in range(SEG + 1):
            a = i / SEG * 2 * math.pi
            for z in levels:
                v = 1.0 - (z - Z0) / (Z1 - Z0) * ((Z1 - Z0) / (2.0 * math.pi * R / tiles) * TW / TH)   # (sparks kept round, not stretched)
                rows.append(f'v {math.cos(a) * R:.2f} {math.sin(a) * R:.2f} {z:.1f} {u0 + i / SEG * tiles:.4f} {v:.4f} 1 1 1 {fade(z):.3f}')
        L = len(levels)
        for i in range(SEG):
            for j in range(L - 1):
                a, b, c, d = i * L + j, (i + 1) * L + j, (i + 1) * L + j + 1, i * L + j + 1
                rows += [f't {a} {b} {c}', f't {a} {c} {d}']
    # the old flipbook embers, a few, for flicker among the rising sparks
    rnd = random.Random(1129)
    for i in range(FLICKER):
        a = (i + rnd.random() * 0.8) / FLICKER * 2 * math.pi
        r = 32.0 + 14.0 * rnd.random()
        z = 10.0 + 120.0 * rnd.random()
        al = fade(z) * 0.6
        h = 12.0 * (0.75 + 0.5 * rnd.random())
        rows.append(f'shape ember{i} tex=CurseOfAlduin\\wfx\\aura_motes_rise.dds color=1,1,1,1 scale=1.4 blend=add '
                    f'palette=CurseOfAlduin\\fx\\pal_fire.dds billboard=2 flip=8x8 fps={20 + rnd.random() * 10:.1f} phase={rnd.random() * 2.4:.2f} '
                    f'at={math.cos(a) * r:.2f},{math.sin(a) * r:.2f},{z:.2f}')
        for X, Y, u, v in ((-h / 2, h / 2, 0, 0), (h / 2, h / 2, 1 / 8, 0), (h / 2, -h / 2, 1 / 8, 1 / 8), (-h / 2, -h / 2, 0, 1 / 8)):
            rows.append(f'v {X:.2f} {Y + h * 0.3:.2f} 0 {u} {v} 1 1 1 {al:.3f}')
        rows += ['t 0 1 2', 't 0 2 3']
    jf = WORK / 'cloak.job'
    jf.write_text('\n'.join(rows) + '\n')
    r = subprocess.run([str(TOOLS / 'fxwrite'), str(jf)], capture_output=True, text=True)
    if r.returncode: raise SystemExit(f'fxwrite failed: {r.stderr[-400:]}')
    print(OUT.name, 'written', OUT.stat().st_size, 'bytes;', TEXOUT.name, TEXOUT.stat().st_size, 'bytes')


if __name__ == '__main__':
    main()
