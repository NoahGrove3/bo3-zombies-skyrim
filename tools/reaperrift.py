"""(Noah, Dec 10, 17:33: the tornado "looks bad" - his pick for the Shadowflame Scythe's heavy: "Reaper's rift", its cooldown 5 s) the
heavy swing tears a rift in the air ahead: a tall jagged slit of black void, its lips burning in shadowflame, fine violet embers drawn
into it from all round; the dead within 5 m are dragged in for 5 s, then it snaps shut in a violet burst (src/ClassMoves.inl).

Every layer faces the camera (billboard), so the tear reads the same from any side. Built from Skyrim's own effect textures and one
of ours:
  CurseOfAlduin\\fx\\rift_void.dds             ours: the tear's black void, a jagged lens, a faint violet swirl deep in it (alpha)
  textures\\effects\\fxfirescrolltilegrey.dds  Skyrim's scrolling fire, violet: burning along both lips of the tear
  textures\\effects\\fxglowysparksmoving.dds   Skyrim's fine glints: embers spiralling in from all round

    python3 tools/reaperrift.py  ->  assets/fx/Meshes/CurseOfAlduin/fx/reaper_rift.nif (+ assets/fx/Textures/CurseOfAlduin/fx/rift_void.dds)"""
import math, pathlib, subprocess
import numpy as np
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
MESH = ROOT / 'assets' / 'fx' / 'Meshes' / 'CurseOfAlduin' / 'fx'
TEX = ROOT / 'assets' / 'fx' / 'Textures' / 'CurseOfAlduin' / 'fx'
WORK = ROOT / 'build' / 'reaperrift'
FIRE, GLINT = 'Effects\\fxfirescrolltilegrey.dds', 'Effects\\fxglowysparksmoving.dds'
VIOLET, HOT = '0.62,0.22,1.0', '0.85,0.55,1.0'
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


def head(L, name, tex, col, scale, blend='add', extra=''):
    L.append(f'shape {name} tex={tex} color={col},1 scale={scale} blend={blend} billboard=1 single=0 falloff=0 at=0,0,{MID}{extra}')


def build():
    L = [f'out {MESH / "reaper_rift.nif"}']
    void = void_tex()
    # the void: one card over the tear
    head(L, 'void', void, '1,1,1', 1.0, 'alpha')
    L += [f'v {-HALF_W} {-HALF_H} 0 0 1', f'v {HALF_W} {-HALF_H} 0 1 1', f'v {HALF_W} {HALF_H} 0 1 0', f'v {-HALF_W} {HALF_H} 0 0 0',
          't 0 1 2', 't 0 2 3']
    # its lips: shadowflame burning along both edges, licking outward, scrolling up; thin at the ends (it comes to a point)
    for side in (-1, 1):
        head(L, f'lip{"lr"[side > 0]}', FIRE, VIOLET, 1.6, extra=' vscroll=-1.2')
        segs, rows = 48, 3
        for i in range(segs + 1):
            t = i / segs
            y = -HALF_H + 2 * HALF_H * t
            w0 = edge(t) * 0.85
            reach = 16 + 22 * math.sin(math.pi * t) ** 0.8          # (how far the flames lick out)
            for j in range(rows + 1):
                k = j / rows
                x = side * (w0 + reach * k)
                al = math.sin(math.pi * t) ** 0.6 * (1 - k) ** 1.3
                L.append(f'v {x:.2f} {y:.2f} 0 {k:.3f} {t * 2.5:.3f} 1 1 1 {al:.3f}')
        for i in range(segs):
            for j in range(rows):
                a0 = i * (rows + 1) + j; b0 = a0 + rows + 1
                L += [f't {a0} {b0} {a0 + 1}', f't {a0 + 1} {b0} {b0 + 1}']
    # embers drawn in: fine glints on a wide ring round the tear, scrolling inward (toward it), faded at the ring's rim and heart
    head(L, 'embers', GLINT, HOT, 1.5, extra=' flip=4x4 fps=16 uscroll=0 vscroll=1.3')
    nu, nv = 40, 6
    for j in range(nv + 1):
        s = j / nv                                                   # (0 at the tear, 1 far out)
        for i in range(nu + 1):
            th = 2 * math.pi * i / nu
            rx = HALF_W * 1.4 + 180 * s; ry = HALF_H * 0.9 + 110 * s
            x, y = rx * math.cos(th) * (1 + 0.15 * s * math.sin(th * 3)), ry * math.sin(th)
            al = math.sin(math.pi * s) ** 1.2 * 0.8
            L.append(f'v {x:.2f} {y:.2f} 0 {i / nu * 6:.3f} {s * 2:.3f} 1 1 1 {al:.3f}')
    for j in range(nv):
        for i in range(nu):
            a0 = j * (nu + 1) + i; b0 = a0 + nu + 1
            L += [f't {a0} {b0} {a0 + 1}', f't {a0 + 1} {b0} {b0 + 1}']
    WORK.mkdir(parents=True, exist_ok=True)
    jf = WORK / 'reaper_rift.job'; jf.write_text('\n'.join(L) + '\n')
    r = subprocess.run(['/home/claude/tools/fxwrite', str(jf)], capture_output=True, text=True)
    print(r.stdout.strip()[-200:], r.stderr.strip()[-300:])
    if r.returncode: raise SystemExit('fxwrite failed')


if __name__ == '__main__':
    build()
