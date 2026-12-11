"""(Noah, Dec 10, 17:33: the tornado "looks bad" - his pick for the Shadowflame Scythe's heavy: "Reaper's rift", its cooldown 5 s) the
heavy swing tears a rift in the air ahead: a tall jagged slit of black void, its lips burning in shadowflame, fine violet embers drawn
into it from all round; the dead within 5 m are dragged in for 5 s, then it snaps shut in a violet burst (src/ClassMoves.inl).

Every layer faces the camera upright (billboard 2, rigid face-camera - mode 1 turned it about the up axis and laid it flat), so the tear reads the same from any side. Built from Skyrim's own effect textures and one
of ours:
  CurseOfAlduin\\fx\\rift_void.dds             ours: the tear's black void, a jagged lens, a faint violet swirl deep in it (alpha)
  textures\\effects\\fxfirescrolltilegrey.dds  Skyrim's scrolling fire, violet: burning along both lips of the tear
  textures\\effects\\fxglowysparksmoving.dds   Skyrim's fine glints: embers spiralling in from all round

    python3 tools/reaperrift.py  ->  assets/fx/Meshes/CurseOfAlduin/fx/reaper_rift.nif, reaper_cut.nif (+ assets/fx/Textures/CurseOfAlduin/fx/rift_void.dds)"""
import math, pathlib, subprocess, sys
import numpy as np
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
MESH = ROOT / 'assets' / 'fx' / 'Meshes' / 'CurseOfAlduin' / 'fx'
TEX = ROOT / 'assets' / 'fx' / 'Textures' / 'CurseOfAlduin' / 'fx'
WORK = ROOT / 'build' / 'reaperrift'
FIRE, GLINT = 'Effects\\fxfirescrolltilegrey.dds', 'Effects\\fxglowysparksmoving.dds'
VIOLET, HOT, SHADE, MOTE = '0.62,0.22,1.0', '0.85,0.55,1.0', '0.22,0.06,0.36', '0.80,0.35,1.0'
SWIRL, SPARKS = 'Effects\\swirltile.dds', 'Effects\\fxsparkfieldparticles.dds'
HALF_H, HALF_W, MID = 150.0, 34.0, 170.0     # (the old tear's measure)
CORE = 62.0                                   # (Dec 10, 21:23: the black hole's void, about 1.8 m across)


def edge(t, seed=3):
    """the tear's half-width at height t (0 bottom .. 1 top): a lens, a little jagged, pointed at both ends"""
    base = math.sin(math.pi * t) ** 0.9
    jag = 0.07 * math.sin(t * 61 + seed) + 0.05 * math.sin(t * 131 + 2 * seed)
    return HALF_W * base * (1 + jag * base)


def void_tex():
    """the black hole's void: a round disc of black, its edge clean and anti-aliased, a faint violet swirl deep in it"""
    W = 512
    y, x = np.mgrid[-1:1:W * 1j, -1:1:W * 1j]
    d = np.hypot(x, y)
    a = np.clip((1 - d) * 30, 0, 1)
    th = np.arctan2(y, x)
    sw = 0.5 + 0.5 * np.sin(th * 3 + d * 14)
    glow = np.clip(1 - d, 0, 1) ** 2 * (0.3 + 0.7 * sw) * np.clip(d * 3, 0, 1)
    r, g, b = 0.12 * glow, 0.02 * glow, 0.26 * glow
    img = np.dstack([r, g, b, a]) * 255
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
    # (Noah, Dec 10, 21:23: "Make the rift a black hole of shadow flame that sucks in all enemies within 10m then explodes with shadow
    # flame") a round hole of black void, a corona of shadowflame burning round its rim and falling into it, three arms of shadowflame
    # spiralling in from round it, and the single sparks drawn in along their lanes
    void = void_tex()
    head(L, 'void', void, '1,1,1', 1.0, 'alpha')
    L += [V(-CORE, -CORE, 0, 0, 1), V(CORE, -CORE, 0, 1, 1), V(CORE, CORE, 0, 1, 0), V(-CORE, CORE, 0, 0, 0), 't 0 1 2', 't 0 2 3']

    def ring(name, col, scale, r_in, r_out, extra, a_in, a_out, nu=72, nv=4, urep=6.0, twist=0.0):
        head(L, name, FIRE, col, scale, extra=extra)
        for j in range(nv + 1):
            t = j / nv
            r = r_in + (r_out - r_in) * t
            for i in range(nu + 1):
                th = 2 * math.pi * i / nu + twist * t
                al = (a_in + (a_out - a_in) * t) * math.sin(math.pi * min(1.0, t * 1.0 + 0.0001)) ** 0.0
                L.append(V(r * math.cos(th), r * math.sin(th), 0, f'{i / nu * urep:.3f}', f'{1 - t:.3f}', 1, 1, 1, f'{al:.3f}'))
        for j in range(nv):
            for i in range(nu):
                a0 = j * (nu + 1) + i; b0 = a0 + nu + 1
                L.extend([f't {a0} {a0 + 1} {b0}', f't {a0 + 1} {b0 + 1} {b0}'])
    # the corona: flames standing off the rim, their fire running inward into the hole (scrolled toward it), fading out at their tips
    ring('corona', VIOLET, 2.2, CORE * 0.82, CORE + 70.0, ' vscroll=1.1', 1.0, 0.0, twist=0.5)
    # the arms: three bands of shadowflame wound round it and pouring in
    for k in range(3):
        head(L, f'arm{k}', FIRE, VIOLET, 1.8, extra=' vscroll=1.4')
        segs, rows = 48, 3
        th0 = k * 2 * math.pi / 3
        for i in range(segs + 1):
            s_ = i / segs                                     # (0 far out .. 1 at the rim)
            r = 330.0 * (1 - s_) ** 1.2 + CORE * 0.9 * s_
            th = th0 + 2.6 * s_ ** 1.3
            nx, ny = math.cos(th), math.sin(th)
            w = 14.0 + 34.0 * (1 - s_)
            al = min(1.0, s_ / 0.25) * 0.9
            for j in range(rows + 1):
                q = j / rows - 0.5
                L.append(V((r + q * w) * nx, (r + q * w) * ny, 0, f'{j / rows:.3f}', f'{(1 - s_) * 3:.3f}', 1, 1, 1,
                           f'{al * math.cos(q * math.pi) ** 1.5:.3f}'))
        for i in range(segs):
            for j in range(rows):
                a0 = i * (rows + 1) + j; b0 = a0 + rows + 1
                L.extend([f't {a0} {b0} {a0 + 1}', f't {a0 + 1} {b0} {b0 + 1}'])
    import random
    rnd = random.Random(11)
    for n in range(36):
        th0 = rnd.uniform(0, 2 * math.pi)
        r0 = rnd.uniform(250.0, 680.0)
        curl = rnd.uniform(1.2, 2.4)                             # (all turning the same way, as round a hole)
        wid = rnd.uniform(7.0, 12.0)   # (seen in game thinner lanes vanished; the spark field is sparse points, so wide lanes still read as single sparks)
        head(L, f'motes{n}', SPARKS, MOTE, rnd.uniform(3.0, 4.2), extra=f' uscroll={rnd.uniform(-2.6, -1.2):.2f}')
        segs = 30
        for i in range(segs + 1):
            s_ = i / segs
            r = r0 * (1 - s_) ** 1.5 + CORE * 0.6 * s_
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
    # (Dec 10, 21:43: the black hole remade like his picture - tools/reapervortex.py writes reaper_rift.nif now; only the cut here)
    if 'old' in sys.argv: build()
    cut()
