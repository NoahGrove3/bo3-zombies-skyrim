"""(Noah, Dec 12: the Carian Wand's Base power - his pick "Magic pebble": one fast, small glowing crystal that hits hard, no homing) the
pebble in flight: a small faceted crystal of cold starlight and a short streak of light behind it, from Skyrim's own effect textures
(Effects\\CloudTileLight.dds in its frost-enchantment gradient for the crystal's body; Effects\\fxglowspotlinear.dds sampled across its
middle for the streak's thin bright line). (Seen in game: Skyrim's own crystals - Azura's Star's, the soul gem shards - carried a light
that bloomed into a sunburst, or were lost in flight.) Flies along +Y.

    python3 tools/carianpebble.py  ->  assets/fx/Meshes/CurseOfAlduin/fx/carian_pebble.nif"""
import math, pathlib, subprocess

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / 'assets' / 'fx' / 'Meshes' / 'CurseOfAlduin' / 'fx' / 'carian_pebble.nif'
WORK = ROOT / 'build' / 'carianpebble'
MOON, LINE, GRAD = 'Effects\\CloudTileLight.dds', 'Effects\\fxglowspotlinear.dds', 'Effects\\Gradients\\GradFrostEnch.dds'


def main():
    L = [f'out {OUT}']
    # the crystal: a long eight-sided bipyramid, 9 units long and 4 across, its facets turned a little so they catch the light
    L.append(f'shape crystal tex={MOON} palette={GRAD} color=1,1,1,1 scale=2.4 blend=add single=0 falloff=0 uscroll=0.6')
    n, r = 8, 2.0
    L.append('v 0 6 0 0.5 0 1 1 1 1')            # (its point, ahead)
    L.append('v 0 -3 0 0.5 1 1 1 1 1')           # (its back point)
    for i in range(n):
        a = 2 * math.pi * i / n + 0.2
        L.append(f'v {r * math.cos(a):.3f} 0.8 {r * math.sin(a):.3f} {i / n:.3f} 0.5 1 1 1 1')
    for i in range(n):
        j = (i + 1) % n
        L += [f't 0 {2 + i} {2 + j}', f't 1 {2 + j} {2 + i}']
    # the streak: two thin crossed ribbons of light 70 units back along its flight, fading to nothing
    L.append(f'shape streak tex={LINE} color=0.7,0.86,1,1 scale=2.2 blend=add single=0 falloff=0')
    base = 0
    for plane in (0, 1):
        for k in range(9):
            t = k / 8
            y = -2.0 - 70.0 * t
            w = 1.6 * (1 - t) ** 0.6
            al = (1 - t) ** 1.4
            for s in (-1, 1):
                x, z = (s * w, 0.0) if plane == 0 else (0.0, s * w)
                L.append(f'v {x:.3f} {y:.3f} {z:.3f} {(s + 1) / 2:.3f} 0.5 1 1 1 {al:.3f}')
        for k in range(8):
            a0 = base + 2 * k
            L += [f't {a0} {a0 + 1} {a0 + 3}', f't {a0} {a0 + 3} {a0 + 2}']
        base += 18
    WORK.mkdir(parents=True, exist_ok=True)
    jf = WORK / 'carian_pebble.job'; jf.write_text('\n'.join(L) + '\n')
    r = subprocess.run(['/home/claude/tools/fxwrite', str(jf)], capture_output=True, text=True)
    print(r.stdout.strip()[-200:], r.stderr.strip()[-300:])
    if r.returncode: raise SystemExit('fxwrite failed')


if __name__ == '__main__':
    main()
