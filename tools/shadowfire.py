"""(Noah, Dec 6: "the scythe abilities need a rework ... the light attack should shoot the Shadowflame fireball with or without contact
on an enemy and heavy attack should be the shadowflame pillars but that pillar effect needs to be hyper realistic and look like purple
fire not blurry purple colored textures") the Shadowflame Scythe's two moves, made of Skyrim's own fire (its flame flipbooks, through
tools/realfire.py, on the violet ramp - Ultimate HD Fire Effects on his PC):

  shadowfireball.nif   a ball of violet fire flying nose first (+Y): a dense knot of flame cards round its heart, a white-violet core,
                       tongues of flame streaming back behind it and embers shed off the tail; its light on what it passes
  shadowpillar.nif     a column of violet fire standing out of the ground (z 0 up): rings of tall flame sheets, the lowest the widest,
                       climbing to ~320; embers lifting off it and the ground round its foot lit violet

    python3 tools/shadowfire.py  ->  assets/fx/Meshes/CurseOfAlduin/fx/shadowfireball.nif, shadowpillar.nif"""
import math, pathlib, random, subprocess
import realfire

ROOT = pathlib.Path(__file__).resolve().parent.parent
MESH = ROOT / 'assets' / 'fx' / 'Meshes' / 'CurseOfAlduin' / 'fx'
WORK = ROOT / 'build' / 'shadowfire'
FX = 'CurseOfAlduin\\fx\\'
VIOLET = ('1,0.92,1', '0.95,0.85,1', '0.9,0.8,1')


def card(L, name, tex, col, sc, w, h0, h1, at, flip=None, fps=60, phase=0.0, bb=2):
    L.append(f'shape {name} tex={tex} color={col},1 scale={sc} blend=add billboard={bb} ' + (f'flip={flip[0]}x{flip[1]} fps={fps} phase={phase:.2f} ' if flip else '') + f'at={at[0]:.1f},{at[1]:.1f},{at[2]:.1f}')
    cu, cv = (1 / flip[0], 1 / flip[1]) if flip else (1, 1)
    for X, Y, u, v in ((-w, h1, 0, 0), (w, h1, cu, 0), (w, h0, cu, cv), (-w, h0, 0, cv)):
        L.append(f'v {X:.2f} {Y:.2f} 0 {u} {v} 1 1 1 1')
    L += ['t 0 1 2', 't 0 2 3']


def write(L, name):
    WORK.mkdir(parents=True, exist_ok=True); MESH.mkdir(parents=True, exist_ok=True)
    out = MESH / name
    jf = WORK / (out.stem + '.job'); jf.write_text('\n'.join([f'out {out}'] + realfire.fix(L, 'violet')) + '\n')
    r = subprocess.run(['/home/claude/tools/fxwrite', str(jf)], capture_output=True, text=True)
    print(name, r.stdout.strip()[-200:], r.stderr.strip()[-300:])
    if r.returncode: raise SystemExit('fxwrite failed')


# (Dec 6, seen in the game: many additive flame cards over one another burned the screen white - each a little under half as bright)
def fireball():
    random.seed(31)
    L = []
    global card
    plain = card
    card = lambda *a, **k: plain(*a, **{**k, 'bb': 1})   # (flying, every card faces you from any side)
    # the knot of flame round its heart (each card a living flame, rigid billboards so they stand up on screen)
    for i in range(9):
        a = 2 * math.pi * i / 9
        r = random.uniform(2, 7)
        card(L, f'f{i}', FX + 'alch_fire.dds', random.choice(VIOLET), 0.7, random.uniform(16, 21), -16, 26,
             (r * math.cos(a), random.uniform(-4, 4), r * math.sin(a)), (16, 8), random.uniform(54, 66), random.uniform(0, 2.1))
    # the tongues streaming back behind it (the ball flies along +Y: the tail toward -Y), thinning
    for i in range(7):
        y = -10 - 11 * i
        w = 15 - 1.6 * i
        card(L, f't{i}', FX + 'alch_fire.dds', random.choice(VIOLET), 0.6 - 0.05 * i, w, -w * 0.9, w * 1.4,
             (random.uniform(-3, 3), y, random.uniform(-3, 3)), (16, 8), random.uniform(54, 66), random.uniform(0, 2.1))
    # its white-violet heart and the glow round it
    card(L, 'core', FX + 'glow_disc.dds', '0.85,0.6,1', 1.0, 18, -18, 18, (0, 4, 0))
    card(L, 'halo', FX + 'glow_disc.dds', '0.45,0.12,0.8', 0.5, 46, -46, 46, (0, 0, 0))
    # embers shed off the tail
    for i in range(4):
        card(L, f'e{i}', FX + 'motes_rise.dds', '0.75,0.4,1', 0.9, 14, -6, 40, (random.uniform(-6, 6), -30 - 18 * i, 0), (16, 16), random.uniform(54, 66), i * 0.5)
    write(L, 'shadowfireball.nif')
    card = plain


def pillar():
    random.seed(77)
    L = []
    k = 0
    for ring, (z0, R, n, w) in enumerate(((0.0, 30.0, 9, 40.0), (85.0, 24.0, 8, 33.0), (165.0, 18.0, 7, 26.0), (235.0, 12.0, 5, 19.0))):
        for i in range(n):
            a = 2 * math.pi * (i + random.uniform(-0.2, 0.2)) / n + ring * 0.45
            r = R * random.uniform(0.85, 1.1)
            card(L, f'f{k}', FX + 'pillar_flame_violet.dds', random.choice(VIOLET), 0.55, w * random.uniform(0.9, 1.15), -w * 0.1, w * 3.6,
                 (r * math.cos(a), r * math.sin(a), z0 + random.uniform(-6, 6)), (16, 8), random.uniform(52, 64), random.uniform(0, 2.1))
            k += 1
    for i in range(6):   # embers lifting off it
        a = 2 * math.pi * i / 6
        card(L, f'e{i}', FX + 'motes_rise.dds', '0.7,0.35,1', 0.9, 30, 0, 200, (36 * math.cos(a), 36 * math.sin(a), 40 + 50 * (i % 3)), (16, 16), random.uniform(54, 66), i * 0.6)
    card(L, 'foot', FX + 'glow_disc.dds', '0.35,0.08,0.6', 0.5, 150, -60, 120, (0, 0, 20))
    write(L, 'shadowpillar.nif')


if __name__ == '__main__':
    fireball()
    pillar()
