#!/usr/bin/env python3
"""(Noah, Dec 14: the spells' Magic-menu models "Like Skyrim's Fire Bolt" - one compact, solid, animated object of the element - from
the twelve ElevenLabs pictures he approved, "they look fantastic": references/spells/<menu name>.png) each spell's model made from its
picture, as near identical as it can be:

- the picture itself is its surface: cut to the object (the black round it adds no light), squared, 4x4 frames of 512 px (a 2K
  sheet), each frame the picture gently alive - fire and sunlight shimmering upward, the void, poison and spores turning round their
  middle, lightning flickering, crystals and blood glinting - looped so frame 16 runs into frame 1;
- its shape is a solid relief of the picture: the front pushed out where the picture is bright and full, the back the same mirrored
  (Noah, Dec 13: "Mirror the front with the back and blend the sides"), the two meeting at the outline, so it has depth as it turns;
- about 12 units tall (the Battle-mage's were "far too big"), on the effect shader, added light like Skyrim's own spell art.

    python3 tools/spellrefmodels.py [name ...]   -> textures spellmenu/ref_<name>.dds, meshes spellmenu/<name>_1.nif
"""
import math, pathlib, sys
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import spellmenu as sm

ROOT = pathlib.Path(__file__).resolve().parent.parent
REFS = ROOT / 'references' / 'spells'
CELL, GRID, FPS = 512, 4, 12   # (a 2K sheet - CLAUDE.md: 2K for all but the wonders; the pictured object is ~350 px across)
SIZE = 12.0   # (its height in game units)

# how each one moves: shimmer (rising heat), swirl (turning round its middle), flicker (lightning), glint (crystal / liquid)
MOTION = {
    'destruction_fireball': 'shimmer', 'destruction_icelance': 'glint', 'destruction_chainlightning': 'flicker',
    'destruction_arcanemissiles': 'swirl', 'destruction_sunbeam': 'shimmer', 'destruction_voidrift': 'swirl',
    'alchemist_nightshade': 'swirl', 'alchemist_firesalts': 'shimmer', 'alchemist_frostsalts': 'glint',
    'alchemist_voidsalts': 'flicker', 'alchemist_deathbell': 'swirl', 'alchemist_vampiredust': 'swirl',
    # (Dec 16, his pick: the Spellsword's six touches and the Necromancer's six summons "built like tools/spellrefmodels.py", from his
    # pictures references/eleven2/spellsword_<key>.png and necro_<key>.png)
    'spellsword_touch_flame': 'shimmer', 'spellsword_touch_frost': 'glint', 'spellsword_touch_shock': 'flicker',
    'spellsword_touch_sun': 'shimmer', 'spellsword_touch_arcane': 'swirl', 'spellsword_touch_gale': 'swirl',
    'summoner_undead_wolves': 'swirl', 'summoner_undead_draugr': 'swirl', 'summoner_undead_ghost': 'swirl',
    'summoner_undead_wrathman': 'shimmer', 'summoner_undead_bonelord': 'swirl', 'summoner_undead_dragonpriest': 'swirl',
}
PICS = {f'spellsword_touch_{k}': ROOT / 'references/eleven2' / f'spellsword_{k}.png' for k in ('flame', 'frost', 'shock', 'sun', 'arcane', 'gale')}
PICS.update({f'summoner_undead_{k}': ROOT / 'references/eleven2' / f'necro_{p}.png' for k, p in
             (('wolves', 'wolf'), ('draugr', 'draugr'), ('ghost', 'ghost'), ('wrathman', 'wrathman'), ('bonelord', 'bonelord'), ('dragonpriest', 'priest'))})


def cut(name):
    """the object out of its picture: the bounding box of everything lit, squared and padded, at 1024"""
    im = np.asarray(Image.open(PICS.get(name, REFS / f'{name}.png')).convert('RGB'), np.float32) / 255
    lum = im.max(-1)
    ys, xs = np.where(gaussian_filter(lum, 2) > 0.035)
    cy, cx = (ys.min() + ys.max()) / 2, (xs.min() + xs.max()) / 2
    half = max(ys.max() - ys.min(), xs.max() - xs.min()) / 2 * 1.08
    box = (int(cx - half), int(cy - half), int(cx + half), int(cy + half))
    sq = Image.fromarray((im * 255).astype(np.uint8)).crop(box).resize((CELL, CELL), Image.LANCZOS)
    a = np.asarray(sq, np.float32) / 255
    # the edge of the square faded to black (no hard cut where the crop met a wisp)
    yy, xx = np.mgrid[0:CELL, 0:CELL] / (CELL - 1)
    edge = np.clip(np.minimum.reduce([xx, 1 - xx, yy, 1 - yy]) / 0.06, 0, 1)
    return a * edge[..., None]


def animate(a, kind, t):
    """one frame of the loop at t in [0, 1): the picture moved by a small, looping warp - never a new picture"""
    n = a.shape[0]
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    c = (n - 1) / 2
    w = 2 * math.pi * t
    dx = np.zeros_like(xx); dy = np.zeros_like(yy); gain = np.ones_like(xx)
    if kind == 'shimmer':
        # heat rising: a ripple running upward through it, and the light breathing
        dx = 3.5 * np.sin(yy / n * 14 * math.pi + w * 2 + xx / n * 3)
        dy = 4.0 * np.sin(xx / n * 10 * math.pi - w) + 3.0 * np.sin(w)
        gain = 0.93 + 0.07 * np.sin(w * 2 + yy / n * 6)
    elif kind == 'swirl':
        # turning round its middle: the inside further than the edge, there and back over the loop
        r = np.hypot(xx - c, yy - c) / c
        ang = 0.10 * np.sin(w) * np.clip(1.15 - r, 0, 1)
        s, co = np.sin(ang), np.cos(ang)
        sx, sy = xx - c, yy - c
        dx = (co * sx - s * sy + c) - xx; dy = (s * sx + co * sy + c) - yy
        gain = 0.94 + 0.06 * np.sin(w * 2)
    elif kind == 'flicker':
        # lightning: the bright arcs flaring and dimming at uneven times, a twitch in them
        f = 0.75 + 0.25 * (0.5 + 0.5 * np.sin(w * 3)) * (0.6 + 0.4 * np.sin(w * 7 + 1.3))
        dx = 1.8 * np.sin(yy / n * 40 + w * 4); dy = 1.8 * np.sin(xx / n * 40 - w * 4)
        gain = np.full_like(xx, f)
    elif kind == 'glint':
        # a crystal turning in light: a soft band of brightness sweeping across, the mist stirring a little
        band = np.exp(-(((xx + yy) / (2 * n) - t * 1.6 + 0.3) / 0.08) ** 2)
        dx = 1.5 * np.sin(yy / n * 8 * math.pi + w); dy = 1.5 * np.cos(xx / n * 8 * math.pi + w)
        gain = 1.0 + 0.35 * band
    out = np.stack([map_coordinates(a[..., k], [yy + dy, xx + dx], order=1, mode='constant') for k in range(3)], -1)
    return np.clip(out * gain[..., None], 0, 1)


def sheet(name):
    a = cut(name)
    S = np.zeros((GRID * CELL, GRID * CELL, 3), np.float32)
    for i in range(GRID * GRID):
        r, cc = divmod(i, GRID)
        S[r * CELL:(r + 1) * CELL, cc * CELL:(cc + 1) * CELL] = animate(a, MOTION[name], i / (GRID * GRID))
    sm.write_dds(S, sm.TEX / f'ref_{name}.dds')
    return a


def relief(a, N=72):
    """the solid: a grid over the square, its front pushed out by how full the picture is there, the back the mirror of it"""
    lum = a.max(-1)
    fill = gaussian_filter((lum > 0.06).astype(np.float32), CELL / 40)   # (how deep inside the object this point is)
    body = gaussian_filter(lum, CELL / 60)
    depth = np.clip(0.65 * fill + 0.6 * body / max(1e-3, body.max()), 0, 1) ** 0.8
    V, UV, F, A = [], [], [], []
    half = SIZE / 2
    for side in (1,):   # (one sheet, seen from both sides - two sheets ghosted the picture as it turned)
        base = len(V)
        for i in range(N + 1):
            for j in range(N + 1):
                u, v = j / N, i / N
                d = depth[min(CELL - 1, int(v * (CELL - 1))), min(CELL - 1, int(u * (CELL - 1)))]
                x, z = (u - 0.5) * SIZE, (0.5 - v) * SIZE
                y = -side * d * half * 0.4          # (front toward -y; the back the same, pushed the other way)
                V.append((x, y, z)); UV.append((u / GRID, v / GRID)); A.append(1.0)
        for i in range(N):
            for j in range(N):
                p = base + i * (N + 1) + j; q = p + N + 1
                F += [(p, q, p + 1), (p + 1, q, q + 1)] if side == 1 else [(p, p + 1, q), (p + 1, q + 1, q)]
    return V, UV, F, A


def build(name):
    a = sheet(name)
    J = sm.Job()
    V, UV, F, A = relief(a)
    J.mesh('Spell', f'tex={sm.tex("ref_" + name)} color=1,1,1,1 scale=1.0 blend=add flip={GRID}x{GRID} fps={FPS} phase=0', V, UV, F, A)
    sm.build(f'{name}_1', J)
    print(name)


if __name__ == '__main__':
    for nm in (sys.argv[1:] or list(MOTION)): build(nm)
