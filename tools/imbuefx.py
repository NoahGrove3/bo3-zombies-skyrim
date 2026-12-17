"""The Spellsword's imbued blade (Noah, Dec 16, his pick "Element along the edge": any weapon carries the touch's element on its blade,
as the Spellbound Rapier does). One small effect model per element, made of real Skyrim particle systems (the effect library's kits,
tools/fxlib.py) emitted from a line of points along +Y from 0 to 100 - a blade's length. src/SwordSpells.inl TickImbueLook hangs it on
the hand's weapon node, set at the blade's guard and scaled to the blade's length, while a touch is in the other hand.

    python3 tools/imbuefx.py        -> assets/fx/Meshes/CurseOfAlduin/fx/imbue_<element>.nif
"""
import os, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fxlib import KIT, VFX, TOOL, ROOT

OUT = os.path.join(ROOT, 'assets/fx/Meshes/CurseOfAlduin/fx')
SPARK, FLAME, SMOKE, MIST, SHARD, GLINT = range(6)

# element -> styles: (kit, births/s, life, life var, size, size var, speed, speed var, rise, end scale, colour at birth, alpha, colour at end)
STYLES = {
    'flame':  [(FLAME, 70, 0.32, 0.08, 2.6, 0.7, 5, 3, 35, 0.35, None, 1.0, None),
               (SPARK, 16, 0.65, 0.2, 0.55, 0.15, 9, 5, 45, 0.3, (1.0, 0.55, 0.16), 0.9, (1.0, 0.18, 0.02))],
    'frost':  [(MIST, 16, 0.95, 0.25, 2.8, 0.8, 3, 2, -10, 1.6, (0.72, 0.86, 1.0), 0.32, (0.55, 0.72, 1.0)),
               (SPARK, 26, 0.55, 0.2, 0.42, 0.12, 4, 3, -6, 0.4, (0.85, 0.95, 1.0), 0.95, (0.45, 0.7, 1.0))],
    'shock':  [(SPARK, 48, 0.12, 0.05, 0.48, 0.15, 42, 25, 0, 0.2, (0.62, 0.82, 1.0), 1.0, (0.35, 0.5, 1.0)),
               (GLINT, 12, 0.18, 0.06, 1.1, 0.3, 2, 2, 0, 0.3, (0.85, 0.93, 1.0), 0.9, (0.4, 0.55, 1.0))],
    'sun':    [(SPARK, 30, 0.7, 0.2, 0.52, 0.14, 6, 3, 16, 0.3, (1.0, 0.86, 0.46), 0.9, (1.0, 0.62, 0.2)),
               (GLINT, 10, 0.3, 0.1, 1.3, 0.3, 1, 1, 4, 0.3, (1.0, 0.94, 0.7), 0.85, (1.0, 0.75, 0.3))],
    'arcane': [(SPARK, 30, 0.8, 0.25, 0.38, 0.1, 8, 4, 6, 0.3, (0.58, 0.48, 1.0), 0.9, (0.35, 0.3, 1.0)),
               (MIST, 9, 1.0, 0.3, 2.4, 0.6, 2, 1, 4, 1.5, (0.5, 0.4, 1.0), 0.26, (0.3, 0.25, 0.8))],
    'gale':   [(MIST, 22, 0.45, 0.12, 2.0, 0.5, 30, 10, 0, 1.8, (0.9, 0.95, 1.0), 0.22, (0.8, 0.88, 1.0)),
               (SPARK, 14, 0.4, 0.12, 0.32, 0.08, 34, 12, 2, 0.3, (0.95, 0.98, 1.0), 0.7, (0.8, 0.9, 1.0))],
}


def build(el, styles):
    lines = [f"point edge 0 {y:.1f} 0" for y in range(0, 101, 5)]
    for i, (kit, rate, life, lv, size, sv, speed, spv, rise, end, c0, alpha, c1) in enumerate(styles):
        donor, idx, tint = KIT[kit]
        lines += [f"sys imbue_{el}{i} {VFX}{donor} {idx} edge",
                  f"set rate {rate}", f"set life {life} {lv}", f"set size {size} {sv}", f"set speed {speed} {spv}",
                  f"set grav {rise}", f"set scale 1.0 {end}"]
        if tint and c0:
            lines += [f"set c1 {c0[0]} {c0[1]} {c0[2]} 0", f"set c2 {c0[0]} {c0[1]} {c0[2]} {alpha}",
                      f"set c3 {c1[0]} {c1[1]} {c1[2]} 0", "set fade 0.12 0.55"]
    spec = os.path.join(ROOT, 'build', f'imbue_{el}.psys.txt')
    os.makedirs(os.path.dirname(spec), exist_ok=True)
    open(spec, 'w').write('\n'.join(lines) + '\n')
    out = os.path.join(OUT, f'imbue_{el}.nif')
    r = subprocess.run([TOOL, 'NEW', out, spec], capture_output=True, text=True)
    print(el, '->', r.stdout.strip().splitlines()[-1] if r.returncode == 0 and r.stdout.strip() else 'FAILED ' + r.stderr.strip())


if __name__ == '__main__':
    for el, st in STYLES.items():
        if len(sys.argv) > 1 and el not in sys.argv[1:]: continue
        build(el, st)
