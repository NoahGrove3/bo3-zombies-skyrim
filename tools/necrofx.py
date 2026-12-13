"""(Dec 13, the Necromancer's scythe - his picks: Soul Rip "tears the soul from every marked one within 8 m as a shadow wisp that heals you")
the shadow wisp, from Skyrim's own necromancy smoke (Effects\\fxsmokenecroanim.dds, 16x8 frames, in its dark smoke ramp
Effects\\Gradients\\gradsmokedark.dds) - never a glowing ball:

  necro_wisp.nif       three small curls of the smoke riding together, a little apart, each its own frame (flown from the ripped one to you)
  necro_wisptrail.nif  one curl, left hanging where it passed and faded (src/Gun.cpp Slash's trail)

    python3 tools/necrofx.py"""
import pathlib, random, subprocess

ROOT = pathlib.Path(__file__).resolve().parent.parent
MESH = ROOT / 'assets' / 'fx' / 'Meshes' / 'CurseOfAlduin' / 'fx'
WORK = ROOT / 'build' / 'necrofx'
# (Dec 13 in game: the necromancy sheet's curls stand a quarter of each cell, faint - the wisp could not be seen) Skyrim's inky smoke
# (Effects\\smokeinky01.dds, four swirls of fine dark strands), one swirl to a card
SMOKE = 'tex=Effects\\smokeinky01.dds blend=alpha billboard=1'


def curl(L, name, at, hs, col, fps, phase, a=0.9):
    L.append(f'shape {name} {SMOKE} color={col},1 scale=1.0 at={at[0]:.2f},{at[1]:.2f},{at[2]:.2f}')
    q = int(phase * 7) % 4; u0, v0 = 0.5 * (q % 2), 0.5 * (q // 2)
    for X, Y, u, v in ((-hs, hs, u0, v0), (hs, hs, u0 + 0.5, v0), (hs, -hs, u0 + 0.5, v0 + 0.5), (-hs, -hs, u0, v0 + 0.5)):
        L.append(f'v {X:.2f} {Y:.2f} 0 {u} {v} 1 1 1 {a}')
    L += ['t 0 1 2', 't 0 2 3']


def write(L, out):
    WORK.mkdir(parents=True, exist_ok=True)
    jf = WORK / (out.stem + '.job'); jf.write_text('\n'.join([f'out {out}'] + L) + '\n')
    r = subprocess.run(['/home/claude/tools/fxwrite', str(jf)], capture_output=True, text=True)
    print(out.name, r.stdout.strip(), r.stderr.strip())
    if r.returncode: raise SystemExit('fxwrite failed')


if __name__ == '__main__':
    random.seed(7)
    L = []
    for i, (x, y, z, hs) in enumerate(((0, 0, 0, 9.0), (-3, -7, 2, 7.0), (3, -13, -2, 5.5))):
        curl(L, f'w{i}', (x, y, z), hs, '0.22,0.12,0.3', random.uniform(34, 42), random.uniform(0, 4))
    write(L, MESH / 'necro_wisp.nif')
    L = []
    curl(L, 't0', (0, 0, 0), 6.0, '0.18,0.1,0.24', 30, 0.0, 0.7)
    write(L, MESH / 'necro_wisptrail.nif')
