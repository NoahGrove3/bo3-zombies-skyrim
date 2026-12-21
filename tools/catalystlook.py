"""(Noah, Dec 21, 16:48) the Catalyst Wand: "should feel like a very powerful magic wand that gives the debuffs from all of the 6 poisons in the
alchemist class and is a constant beam of energy mixing and intertwining all of the poison [coats]. So on the Catalyst['s] model inside of the
glass ball at the head of the wand, it should have the 6 poison liquids mixing together, and they should mix faster and bubble when it's being
casted. And I also think the particle effects should surround the outside of the glass ball in all 6 of the colors."

On the game's own wand model (assets/fx/Meshes/CurseOfAlduin/alchemist/catalystwand.nif):
  - inside the glass ball: three nested shells of liquid swirl, each in the six poisons' colours round it, turning against one another so the
    colours run through each other (Flpswirl0..2 - src/WonderProps.inl speeds their turning while it casts)
  - Flpbubbles: fine bubbles rising inside the ball, only while it casts (WonderProps fades them in and out)
  - PSYS_t0_<i|f>_<poison>: fine motes of each poison's colour drifting out round the ball, calm at rest, more in a fight
And the beam (fx/catalyst_beam_*.nif, tools/catalystbeam.py's braid): its six strands the six poisons, each in its own colour.

    python3 tools/catalystlook.py
"""
import math, pathlib, shutil, subprocess, sys
import numpy as np
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import weaponvfx as W
W.BLSHEET = {}
TOOLS = pathlib.Path('/home/claude/tools')
NIF = ROOT / 'assets/fx/Meshes/CurseOfAlduin/alchemist/catalystwand.nif'
FXTEX = ROOT / 'assets/fx/Textures/CurseOfAlduin/fx'
WORK = ROOT / 'build' / 'catalystlook'; WORK.mkdir(parents=True, exist_ok=True)
SRC = WORK / 'src.nif'
CEN = np.array([0.0, 14.85, 0.0]); R = 2.38     # (the glass ball: its liquid swirl's own middle and the ball's radius)
POISONS = [('bleed', (0.9, 0.06, 0.05)), ('weakness', (0.95, 0.85, 0.25)), ('fireoil', (1.0, 0.5, 0.12)),
           ('drain', (0.8, 0.1, 0.45)), ('paralysis', (0.5, 0.92, 1.0)), ('frenzy', (1.0, 0.18, 0.85))]
COLS = np.array([c for _, c in POISONS])


def run(*a):
    r = subprocess.run([str(x) for x in a], capture_output=True, text=True)
    if r.returncode: raise SystemExit(f'{a[0]} failed: {r.stdout[-300:]} {r.stderr[-300:]}')
    return r.stdout


def mix(a):
    x = (a % 1.0) * 6; i0 = int(x) % 6; w = x - int(x); w = w * w * (3 - 2 * w)
    return COLS[i0] * (1 - w) + COLS[(i0 + 1) % 6] * w


def sphere(L, name, tex, r, sc, us, vs, alpha, twist, turn, nu=40, nv=20):
    L.append(f'shape {name} tex={tex} color=1,1,1,1 scale={sc} blend=add falloff=1 single=0 uscroll={us} vscroll={vs}')
    for j in range(nv + 1):
        ph = math.pi * j / nv
        for i in range(nu + 1):
            th = 2 * math.pi * i / nu
            d = np.array([math.sin(ph) * math.cos(th), math.cos(ph), math.sin(ph) * math.sin(th)])
            P = CEN + r * d
            c = mix(i / nu + turn + 0.25 * j / nv)
            L.append(f'v {P[0]:.4f} {P[1]:.4f} {P[2]:.4f} {i / nu * 2 + twist * j / nv:.4f} {j / nv:.4f} {c[0]:.3f} {c[1]:.3f} {c[2]:.3f} {alpha:.2f}')
            L.append(f'n {d[0]:.4f} {d[1]:.4f} {d[2]:.4f}')
    for j in range(nv):
        for i in range(nu):
            a = j * (nu + 1) + i; b = a + nu + 1
            L.extend([f't {a} {b} {a + 1}', f't {a + 1} {b} {b + 1}'])


def ball_points(r0, r1, n=300, seed=3):
    rng = np.random.default_rng(seed)
    d = rng.normal(size=(n, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True)
    return CEN + d * rng.uniform(r0, r1, (n, 1))


def wand():
    if not SRC.exists(): shutil.copy(NIF, SRC)
    tmp = WORK / 'stage.nif'
    job = WORK / 'drop.job'
    job.write_text(f'base {SRC}\nout {tmp}\n' + ''.join(f'drop {d}\n' for d in ('Flpswirl', 'Flpcast', 'Emit_', 'PSYS')))
    run(TOOLS / 'fxwrite', job)
    # the six liquids mixing inside the ball
    L = []
    sphere(L, 'Flpswirl0', 'Effects\\swirltile.dds', R * 0.86, 0.75, 2.6, 4.0, 0.85, 1.0, 0.0)
    sphere(L, 'Flpswirl1', 'Effects\\swirltile.dds', R * 0.68, 0.65, -3.4, 5.5, 0.80, -1.4, 0.33)
    sphere(L, 'Flpswirl2', 'Effects\\MagicCausticTile.dds', R * 0.48, 0.55, 1.8, -3.0, 0.75, 2.2, 0.66)
    j = WORK / 'ball.job'; j.write_text(f'base {tmp}\nout {tmp}\n' + '\n'.join(L) + '\n')
    run(TOOLS / 'fxwrite', j)
    # the poisons' motes round the ball (always: a calm drift; more in a fight), and the bubbles inside it (only while casting)
    sys_ = []
    out_pts = ball_points(R * 1.0, R * 1.35)
    for k, (nm, col) in enumerate(POISONS):
        for when, rate in (('i', 14.0), ('f', 22.0)):
            sys_.append(dict(kit='mote', P=out_pts, rate=rate, life=(1.3, 0.4), size=(0.11, 0.04), speed=(1.1, 0.6), grav=0.6, col=col,
                             alpha=1.0, hot=1.6, world=False, axis=None, decl=None, fade=(0.25, 0.5), scale=(1.0, 0.4),
                             name=f'PSYS_t0_{when}_{nm}'))
    sys_.append(dict(kit='mote', P=ball_points(0.0, R * 0.7, seed=5), rate=60.0, life=(0.7, 0.2), size=(0.07, 0.03), speed=(0.4, 0.2),
                     grav=6.0, col=(0.95, 0.95, 0.9), alpha=0.9, hot=1.2, world=False, axis=(0, 1, 0), decl=(0.3, 0.2), fade=(0.1, 0.4),
                     scale=(0.6, 1.2), name='PSYS_cast_bubbles'))
    (WORK / 'psys.txt').write_text('\n'.join(W.spec_lines(sys_)) + '\n')
    print(run(TOOLS / 'psysgraft', tmp, tmp, WORK / 'psys.txt').strip().splitlines()[-1])
    shutil.copy(tmp, NIF)
    run(TOOLS / 'glassz', NIF)   # (its glass ball: no depth write, as before)
    print('wrote', NIF)


def grad(name, col):
    """a palette strip for Skyrim's greyscale effect tiles: dark at the low end, the poison's colour, a hot pale core at the top"""
    x = np.linspace(0, 1, 256)[:, None]
    c = np.array(col)[None]
    rgb = np.where(x < 0.7, c * (x / 0.7) ** 1.3, c + (np.minimum(1, c * 0.4 + 0.75) - c) * ((x - 0.7) / 0.3))
    img = (np.clip(np.repeat(rgb[None], 8, 0), 0, 1) * 255).astype(np.uint8)
    png = WORK / f'grad_{name}.png'; Image.fromarray(img).save(png)
    FXTEX.mkdir(parents=True, exist_ok=True)
    run('convert', png, '-define', 'dds:compression=none', '-define', 'dds:mipmaps=1', FXTEX / f'grad_{name}.dds')
    return f'CurseOfAlduin\\fx\\grad_{name}.dds'


def beam():
    import catalystbeam as CB
    tex = {'bleed': 'Effects\\CloudTileLight.dds', 'weakness': 'Effects\\FXpuffsTile.dds', 'fireoil': 'Effects\\FXFireScrollTileGrey.dds',
           'drain': 'Effects\\CloudTileLight.dds', 'paralysis': 'Effects\\ShockTile01.dds', 'frenzy': 'Effects\\FXpuffsTile.dds'}
    # name, texture, gradient, strand radius, alpha, brightness, scroll
    # ("mixing and intertwining": five turns of the braid a piece, the strands thinner and wound closer - one piece is 256 units)
    CB.TWIST = 5.0; CB.BRAID_R = 2.6
    CB.STRANDS = tuple((f'Cat{nm.capitalize()}', tex[nm], grad(nm, col), 0.9, 0.95, 1.8, 0.4 + 0.15 * k) for k, (nm, col) in enumerate(POISONS))
    CB.main()


if __name__ == '__main__':
    wand(); beam()
