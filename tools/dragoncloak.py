"""(Noah, Nov 29: "For the player light source I want to make a player aura of light embers of fire not dense enough to blind
vision titled "Dragonborn Cloak" as an equipable and unequipable item in the players inventory") the Dragonborn Cloak.

(Noah, Dec 5: "The Dragonborn cloak looks like a cylinder of low quality blurry particles when it should look like fire embers
around the player that move based on the direction the player moves like a soft attach") remade as single embers: EMBERS small
camera-facing sparks, each its own node (e00_bb .. e47_bb) - src/Gun.cpp TickLightOrb flies every one of them in the world:
born round you between your feet and your head, rising and drifting, fading in and out as they live; they keep only part of
your movement, so they stream back behind you as you walk or run and close round you again when you stop. Each spark is a
hot white-gold core in a soft orange glow (uncompressed, every mip, so it stays round and sharp).

    python3 tools/dragoncloak.py  ->  assets/fx/Meshes/CurseOfAlduin/fx/dragoncloak.nif
                                      assets/fx/Textures/CurseOfAlduin/fx/cloak_ember.dds"""
import io, math, pathlib, random, struct, subprocess
import numpy as np
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / 'assets' / 'fx' / 'Meshes' / 'CurseOfAlduin' / 'fx' / 'dragoncloak.nif'
TEXOUT = ROOT / 'assets' / 'fx' / 'Textures' / 'CurseOfAlduin' / 'fx' / 'cloak_ember.dds'
TEX = 'CurseOfAlduin\\fx\\cloak_ember.dds'
EMBERS = 48               # (src/Gun.cpp kCloakEmbers: the same count)
SPRITE = 64               # the spark's texture, square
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
    """One spark: a hot white-gold core in a soft orange glow, fading to nothing at the edge (additive: black is clear)."""
    n = SPRITE
    yy, xx = (np.mgrid[0:n, 0:n].astype(np.float32) + 0.5 - n / 2) / (n / 2)
    d = np.sqrt(xx * xx + yy * yy)
    # (Noah, Dec 6: "very small particle effects instead of those colored orbs" - the soft glow round each spark read as an orb) a hot
    # point with only a thin warm fringe: a real ember, not a ball of light
    core = np.exp(-(d / 0.30) ** 2)
    glow = np.exp(-(d / 0.55) ** 2) * 0.18
    edge = np.clip((1.0 - d) / 0.12, 0, 1)
    hot, warm = np.array([1.0, 0.93, 0.72]), np.array([1.0, 0.48, 0.14])
    img = (core[..., None] * hot + glow[..., None] * warm) * edge[..., None]
    img = np.clip(img, 0, 1)
    im = Image.fromarray((img * 255).astype(np.uint8), 'RGB').convert('RGBA')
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


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    ember_tile()
    rows = [f'out {OUT}']
    # every spark the same unit card (1 across: the game sizes each by its node's scale), facing you, a touch warmer or hotter
    rnd = random.Random(1205)
    for i in range(EMBERS):
        k = 0.85 + 0.3 * rnd.random()
        rows.append(f'shape e{i:02d} tex={TEX} color=1,{0.86 + 0.14 * rnd.random():.2f},{0.7 + 0.3 * rnd.random():.2f},1 scale={1.6 * k:.2f} blend=add billboard=1 at=0,0,{20 + i:.1f}')
        for X, Y, u, v in ((-0.5, 0.5, 0, 0), (0.5, 0.5, 1, 0), (0.5, -0.5, 1, 1), (-0.5, -0.5, 0, 1)):
            rows.append(f'v {X:.2f} {Y:.2f} 0 {u} {v}')
        rows += ['t 0 1 2', 't 0 2 3']
    jf = WORK / 'cloak.job'
    jf.write_text('\n'.join(rows) + '\n')
    r = subprocess.run([str(TOOLS / 'fxwrite'), str(jf)], capture_output=True, text=True)
    if r.returncode: raise SystemExit(f'fxwrite failed: {r.stderr[-400:]}')
    print(OUT.name, 'written', OUT.stat().st_size, 'bytes;', TEXOUT.name, TEXOUT.stat().st_size, 'bytes')


if __name__ == '__main__':
    main()
