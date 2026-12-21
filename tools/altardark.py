"""(Noah, Dec 21: "I want the alters pillar and platform as well as the stones to be dark not white") the altar's stone colour maps
darkened to his approved preview's charcoal: mid-grey (~90) read near-white under Skyrim's night light. Each colour map is taken from its
undarkened copy (build/altar_dark_backup, saved on the first run) and made x^1.35 * 0.72 - the glow maps untouched, so the runes stand out.
Run after tools/echoaltar4k.py or tools/altarstones.py rebuild any of them.
    python3 tools/altardark.py"""
import os, shutil, pathlib
import numpy as np
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
D = ROOT / 'assets/fx/Textures/CurseOfAlduin/shrine'
B = ROOT / 'build/altar_dark_backup'
NAMES = ['altar_pillars_d', 'altar_platform_d', 'heartstone_d', 'heartstone_side_d', 'runerock_d'] + \
        [f'runestone{i}_d' for i in range(1, 7)] + [f'runestone{i}_side_d' for i in range(1, 7)]

# (Dec 21, seen in his game at Riverwood by night: the pillars and platform still read light grey at x^1.35*0.72 - the stones read dark)
STRONG = {'altar_pillars_d': (1.6, 0.52), 'altar_platform_d': (1.6, 0.52)}

if __name__ == '__main__':
    B.mkdir(parents=True, exist_ok=True)
    for n in NAMES:
        p, b = D / f'{n}.dds', B / f'{n}.dds'
        if not b.exists(): shutil.copy(p, b)
        a = np.asarray(Image.open(b).convert('RGB'), np.float32) / 255
        g, k = STRONG.get(n, (1.35, 0.72))
        o = np.clip(np.power(a, g) * k * 255 + 0.5, 0, 255).astype(np.uint8)
        Image.fromarray(o).save(p, pixel_format='DXT1')
        print(n, round(float(o.mean()), 1))
