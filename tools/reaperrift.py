"""(Noah, Dec 10, 17:33: the tornado "looks bad" - his pick for the Shadowflame Scythe's heavy: "Reaper's rift", its cooldown 5 s) the
heavy swing tears a rift in the air ahead: a tall jagged slit of black void, its lips burning in shadowflame, fine violet embers drawn
into it from all round; the dead within 5 m are dragged in for 5 s, then it snaps shut in a violet burst (src/ClassMoves.inl).

Every layer faces the camera upright (billboard 2, rigid face-camera - mode 1 turned it about the up axis and laid it flat), so the tear reads the same from any side. Built from Skyrim's own effect textures and one
of ours:
  CurseOfAlduin\\fx\\rift_void.dds             ours: the tear's black void, a jagged lens, a faint violet swirl deep in it (alpha)
  textures\\effects\\fxfirescrolltilegrey.dds  Skyrim's scrolling fire, violet: burning along both lips of the tear
  textures\\effects\\fxglowysparksmoving.dds   Skyrim's fine glints: embers spiralling in from all round

    python3 tools/reaperrift.py  ->  assets/fx/Meshes/CurseOfAlduin/fx/reaper_rift.nif, reaper_cut.nif (+ assets/fx/Textures/CurseOfAlduin/fx/rift_void.dds)"""
import math, pathlib, subprocess
import numpy as np
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
MESH = ROOT / 'assets' / 'fx' / 'Meshes' / 'CurseOfAlduin' / 'fx'
TEX = ROOT / 'assets' / 'fx' / 'Textures' / 'CurseOfAlduin' / 'fx'
WORK = ROOT / 'build' / 'reaperrift'
FIRE, GLINT = 'Effects\\fxfirescrolltilegrey.dds', 'Effects\\fxglowysparksmoving.dds'
VIOLET, HOT, SHADE, MOTE = '0.62,0.22,1.0', '0.85,0.55,1.0', '0.22,0.06,0.36', '0.80,0.35,1.0'
SWIRL, SPARKS = 'Effects\\swirltile.dds', 'Effects\\fxsparkfieldparticles.dds'
HALF_H, HALF_W, MID = 150.0, 34.0, 170.0     # (about 4.3 m tall, 1 m across at its widest, its middle 2.4 m up)


def edge(t, seed=3):
    """the tear's half-width at height t (0 bottom .. 1 top): a lens, a little jagged, pointed at both ends"""
    base = math.sin(math.pi * t) ** 0.9
    jag = 0.07 * math.sin(t * 61 + seed) + 0.05 * math.sin(t * 131 + 2 * seed)
    return HALF_W * base * (1 + jag * base)


def void_tex():
    W, H = 256, 1024
    y = np.linspace(1, 0, H)[:, None]; x = np.linspace(-1, 1, W)[None, :]
    half = np.array([edge(t) / HALF_W for t in y[:, 0]])[:, None] * 0.92
    d = np.abs(x) / np.maximum(half, 1e-3)
    a = np.clip((1 - d) * 18, 0, 1)                                   # (clean edges, anti-aliased)
    rng = np.random.default_rng(5)
    sw = np.asarray(Image.fromarray((rng.random((64, 16)) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)) / 255.0
    glow = np.clip(1 - d, 0, 1) ** 3 * (0.4 + 0.6 * sw)
    r, g, b = 0.10 * glow, 0.02 * glow, 0.22 * glow                   # (almost black: a faint violet deep inside)
    img = np.dstack([r, g, b, a * 0.97]) * 255
    TEX.mkdir(parents=True, exist_ok=True); WORK.mkdir(parents=True, exist_ok=True)
    tmp = WORK / 'rift_void.png'; Image.fromarray(img.astype(np.uint8), 'RGBA').save(tmp)
    subprocess.run(['convert', str(tmp), '-define', 'dds:compression=dxt5', '-define', 'dds:mipmaps=8', str(TEX / 'rift_void.dds')], check=True)
    return 'CurseOfAlduin\\fx\\rift_void.dds'


ROT = [0.0]   # (the tear's turn in the screen's plane, radians from upright: the swing's own angle)


def V(x, y, z, *rest):
    c, s_ = math.cos(ROT[0]), math.sin(ROT[0])
    return f'v {x * c - y * s_:.2f} {x * s_ + y * c:.2f} {z}' + ''.join(f' {r}' for r in rest)


def head(L, name, tex, col, scale, blend='add', extra=''):
    L.append(f'shape {name} tex={tex} color={col},1 scale={scale} blend={blend} billboard=2 single=0 falloff=0 at=0,0,{MID}{extra}')


def build():
    # (Noah, Dec 10, 20:07: "Instead of making it the angle of the blade make it vertical and visibly sucking in particles and enemies
    # within 10m of the rift") one upright tear, with streams of fine embers drawn into it from all round
    ROT[0] = 0.0
    k = 0
    L = [f'out {MESH / "reaper_rift.nif"}']
    void = void_tex()
    # the void: one card over the tear
    head(L, 'void', void, '1,1,1', 1.0, 'alpha')
    L += [V(-HALF_W, -HALF_H, 0, 0, 1), V(HALF_W, -HALF_H, 0, 1, 1), V(HALF_W, HALF_H, 0, 1, 0), V(-HALF_W, HALF_H, 0, 0, 0),
          't 0 1 2', 't 0 2 3']
    # its lips: shadowflame burning along both edges, licking outward, scrolling up; thin at the ends (it comes to a point)
    for side in (-1, 1):
        head(L, f'lip{"lr"[side > 0]}', FIRE, VIOLET, 2.0, extra=' vscroll=-1.2')
        segs, rows = 48, 3
        for i in range(segs + 1):
            t = i / segs
            y = -HALF_H + 2 * HALF_H * t
            w0 = edge(t) * 0.85
            reach = 24 + 34 * math.sin(math.pi * t) ** 0.8          # (how far the flames lick out)
            for j in range(rows + 1):
                k = j / rows
                x = side * (w0 + reach * k)
                al = math.sin(math.pi * t) ** 0.6 * (1 - k) ** 1.3
                L.append(V(x, y, 0, f'{k:.3f}', f'{t * 2.5:.3f}', 1, 1, 1, f'{al:.3f}'))
        for i in range(segs):
            for j in range(rows):
                a0 = i * (rows + 1) + j; b0 = a0 + rows + 1
                L += [f't {a0} {b0} {a0 + 1}', f't {a0 + 1} {b0} {b0 + 1}']
    # streams drawn in: fine glints carried along curving paths from up to ~7 m out into the tear, each its own angle, length and
    # curl (seen in game, one even ring of embers read as a dashed outline - these are scattered, never a ring), scrolling inward,
    # fading in far out and out as they reach the void
    # (Noah, Dec 10, 20:35: "For the rift sucking animations make it like a black hole so wind effects and individual purple glowing
    # particles getting sucked through the rift portal") round the tear, facing you like the tear:
    #   the wind - Skyrim's dark swirl smoke (textures\effects\swirltile.dds) on a disc round it, turning and flowing inward, faint at
    #              its rim, thick near the tear, so the air itself is seen pouring in;
    #   the particles - single violet sparks (textures\effects\fxsparkfieldparticles.dds, a field of separate points) carried along
    #              thin spiral lanes into the void, each lane its own speed, so every spark is seen travelling in and vanishing.
    import random
    rnd = random.Random(11)
    nu, nv, R0, R1 = 64, 10, HALF_W * 1.3, 560.0
    head(L, 'wind', SWIRL, SHADE, 1.0, blend='alpha', extra=' uscroll=0.35 vscroll=0.9')
    for j in range(nv + 1):
        s_ = j / nv                                              # (0 at the tear .. 1 the rim)
        for i in range(nu + 1):
            th = 2 * math.pi * i / nu
            r = R0 + (R1 - R0) * s_ ** 1.4
            al = (1 - s_) ** 1.2 * min(1.0, s_ / 0.08)   # (seen in game at 0.7 it hardly showed)
            L.append(V(r * math.cos(th), r * math.sin(th) * 0.85, 0, f'{i / nu * 3:.3f}', f'{s_ * 2.2 + 0.6 * i / nu:.3f}', 1, 1, 1, f'{al:.3f}'))
    for j in range(nv):
        for i in range(nu):
            a0 = j * (nu + 1) + i; b0 = a0 + nu + 1
            L.extend([f't {a0} {a0 + 1} {b0}', f't {a0 + 1} {b0 + 1} {b0}'])
    for n in range(36):
        th0 = rnd.uniform(0, 2 * math.pi)
        r0 = rnd.uniform(250.0, 680.0)
        curl = rnd.uniform(1.2, 2.4)                             # (all turning the same way, as round a hole)
        wid = rnd.uniform(7.0, 12.0)   # (seen in game thinner lanes vanished; the spark field is sparse points, so wide lanes still read as single sparks)
        head(L, f'motes{n}', SPARKS, MOTE, rnd.uniform(3.0, 4.2), extra=f' uscroll={rnd.uniform(-2.6, -1.2):.2f}')
        segs = 30
        for i in range(segs + 1):
            s_ = i / segs
            r = r0 * (1 - s_) ** 1.5 + HALF_W * 0.5 * s_
            th = th0 + curl * s_ ** 1.6
            cx, cy = r * math.cos(th), r * math.sin(th) * 0.85
            tx, ty = -math.sin(th), math.cos(th) * 0.85
            nrm = math.hypot(tx, ty) or 1.0
            w = wid * (0.5 + 0.5 * (1 - s_))
            al = min(1.0, s_ / 0.15) * min(1.0, (1 - s_) / 0.12)
            for jj, side in enumerate((-1, 1)):
                L.append(V(cx + side * w * tx / nrm, cy + side * w * ty / nrm, 0, f'{s_ * r0 / 60:.3f}', f'{0.3 + 0.4 * jj:.2f}', 1, 1, 1, f'{al:.3f}'))
        for i in range(segs):
            a0 = 2 * i
            L.extend([f't {a0} {a0 + 2} {a0 + 1}', f't {a0 + 1} {a0 + 2} {a0 + 3}'])
    WORK.mkdir(parents=True, exist_ok=True)
    jf = WORK / 'reaper_rift.job'; jf.write_text('\n'.join(L) + '\n')
    r = subprocess.run(['/home/claude/tools/fxwrite', str(jf)], capture_output=True, text=True)
    print(r.stdout.strip()[-200:], r.stderr.strip()[-300:])
    if r.returncode: raise SystemExit('fxwrite failed')


def cut():
    """the cut the scythe flings to open it: a thin crescent of shadowflame flying out at the swing's angle (src/Gun.cpp Slash's
    frame: +Y the flight, X across, the cut in the X-Y plane) - a razor line of violet light with Skyrim's scrolling fire streaming
    back off it"""
    import acidslash as a_
    L = [f'out {MESH / "reaper_cut.nif"}']
    R, half = 110.0, 56.0
    a_.arc_band(L, 'edge', a_.LINE, HOT, 3.4, R=R, half=half, w_out=1.8, w_in=1.8, uv=lambda s, t: (t, 0.5), rows=2)
    a_.arc_band(L, 'body', FIRE, VIOLET, 1.8, R=R, half=half, w_out=0.5, w_in=26.0, uv=lambda s, t: (s * 2.0, 0.1 + t * 0.8), alpha_in=0.0, uscroll=-1.2)
    a_.arc_band(L, 'core', FIRE, VIOLET, 2.2, R=R, half=half, w_out=18.0, w_in=18.0, uv=lambda s, t: (s * 2.0, 0.2 + t * 0.6), uscroll=-1.4, stand=True, rows=6)
    a_.job('reaper_cut', L)


if __name__ == '__main__':
    build()
    cut()
