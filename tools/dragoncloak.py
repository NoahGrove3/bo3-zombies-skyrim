"""(Noah, Nov 29: "For the player light source I want to make a player aura of light embers of fire not dense enough to blind
vision titled "Dragonborn Cloak" as an equipable and unequipable item in the players inventory") the Dragonborn Cloak: fire
embers drifting up all round you - each a camera-facing card of the looping rising-mote flipbook in the fire palette, so they read
the same from every side - sparse, kept out from your body, and none above your shoulders, so the first-person view stays clear.
Hung on you by src/Gun.cpp (TickLightOrb, the light the old Light Orb carried, now ember-warm).

    python3 tools/dragoncloak.py  ->  assets/fx/Meshes/CurseOfAlduin/fx/dragoncloak.nif"""
import math, pathlib, random, subprocess

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / 'assets' / 'fx' / 'Meshes' / 'CurseOfAlduin' / 'fx' / 'dragoncloak.nif'
WORK = ROOT / 'build' / 'dragoncloak'
TOOLS = pathlib.Path('/home/claude/tools')
N = 26                  # embers round you (sparse: a cloak of sparks, not a wall)
R0, R1 = 30.0, 52.0     # their distance from your middle
H0, H1 = 6.0, 112.0     # feet to shoulders (the eyes are at ~120: nothing drifts across them)


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    rows = [f'out {OUT}']
    rnd = random.Random(1129)
    for i in range(N):
        a = (i + rnd.random() * 0.8) / N * 2 * math.pi
        r = R0 + (R1 - R0) * rnd.random()
        z = H0 + (H1 - H0) * rnd.random()
        k = (z - H0) / (H1 - H0)
        al = max(0.12, math.sin(math.pi * (0.15 + 0.85 * k)) ** 1.3) * 0.75   # (fainter at the feet and the shoulders)
        h = 18.0 * (0.75 + 0.5 * rnd.random())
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
    print(OUT.name, 'written', OUT.stat().st_size, 'bytes')


if __name__ == '__main__':
    main()
