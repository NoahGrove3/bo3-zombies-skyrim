"""(Noah, Dec 16, his pick "Build it as previewed" - tools/galepreview.py) Gale Touch's own wind, made of real Skyrim particle systems
(the effect library's kits, tools/fxlib.py):
  gale_gust.nif   flown forward from the palm by src/SwordSpells.inl SwordPalm: pale air streaks left behind as it rushes 2 m (3 m at
                  Legendary) and fine motes, its trail the streaks of the preview
  gale_hand.nif   the casting hand's art (tools/gen_esp.py SWORD_SPELLS): thin air and motes swirling round the palm

    python3 tools/galefx.py
"""
import math, os, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fxlib import KIT, VFX, TOOL, ROOT

OUT = os.path.join(ROOT, 'assets/fx/Meshes/CurseOfAlduin/fx')
SPARK, MIST = 0, 3
PALE, WHITE = (0.88, 0.93, 1.0), (0.95, 0.98, 1.0)


def build(name, points, styles):
    lines = [f"point edge {x:.1f} {y:.1f} {z:.1f}" for x, y, z in points]
    for i, (kit, rate, life, lv, size, sv, speed, spv, rise, end, col, alpha) in enumerate(styles):
        donor, idx, tint = KIT[kit]
        lines += [f"sys {name}{i} {VFX}{donor} {idx} edge", f"set rate {rate}", f"set life {life} {lv}", f"set size {size} {sv}",
                  f"set speed {speed} {spv}", f"set grav {rise}", f"set scale 1.0 {end}"]
        if tint:
            lines += [f"set c1 {col[0]} {col[1]} {col[2]} 0", f"set c2 {col[0]} {col[1]} {col[2]} {alpha}", f"set c3 {col[0]} {col[1]} {col[2]} 0",
                      "set fade 0.15 0.5"]
    spec = os.path.join(ROOT, 'build', f'{name}.psys.txt')
    os.makedirs(os.path.dirname(spec), exist_ok=True)
    open(spec, 'w').write('\n'.join(lines) + '\n')
    r = subprocess.run([TOOL, 'NEW', os.path.join(OUT, name + '.nif'), spec], capture_output=True, text=True)
    print(name, '->', r.stdout.strip().splitlines()[-1] if r.returncode == 0 and r.stdout.strip() else 'FAILED ' + r.stderr.strip())


if __name__ == '__main__':
    # the gust's face: a spread of points across the way it flies (+Y), 30 wide and 20 high - its streaks the trail it leaves
    gust = [(x, 0.0, z) for x in range(-15, 16, 5) for z in (-10, -3, 4, 10)]
    # (Dec 17, his game: "the gale touch has no visual, but it has sound effects" - its streaks were a third of a metre and pale, its
    # motes a centimetre: unseen in the game) the gust's air three times the size and stronger, its motes big enough to read
    build('gale_gust', gust, [(MIST, 260, 0.45, 0.1, 8.5, 2.4, 8, 6, 0, 6.5, PALE, 0.6),
                              (SPARK, 110, 0.5, 0.12, 1.2, 0.3, 22, 10, -4, 1.0, WHITE, 0.95)])
    ring = [(5 * math.cos(a), 5 * math.sin(a), 0.0) for a in [i * math.pi / 6 for i in range(12)]]
    build('gale_hand', ring, [(MIST, 34, 0.6, 0.15, 3.2, 0.8, 6, 3, 3, 3.8, PALE, 0.45),
                              (SPARK, 26, 0.5, 0.15, 0.8, 0.2, 9, 4, 4, 0.9, WHITE, 0.9)])
