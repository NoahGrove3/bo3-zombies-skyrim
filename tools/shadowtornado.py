"""(Noah, Dec 10, 15:48: "purple hyper realistic tornado that sucks zombies and lasts for 10s roaming towards the nearest zombie") the
Shadowflame Scythe's heavy: a funnel of shadowflame. Seen in game, Skyrim's Cyclone shout tinted violet read as a thin light beam from
afar (flat wind cards plus the fire pillar's column), so the funnel is made here from Skyrim's own effect textures:

  textures\\effects\\fxfirescrolltilegrey.dds   the scrolling fire (the scythe's own shadowflame): strands winding up the funnel
  textures\\effects\\fxglowysparksmoving.dds    its sheet of fine glints: embers carried round and up

Narrow at the ground, opening upward, every strand coming to nothing at its ends (no hard cut-offs); the game spins it
(src/Gun.cpp TickCyclones) and the fire scrolls up its strands. About 7 m tall, 7 m across at the top - its pull reaches 6 m.

    python3 tools/shadowtornado.py  ->  assets/fx/Meshes/CurseOfAlduin/fx/shadowtornado.nif"""
import math, subprocess, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
MESH = ROOT / 'assets' / 'fx' / 'Meshes' / 'CurseOfAlduin' / 'fx'
WORK = ROOT / 'build' / 'shadowtornado'
FIRE, GLINT = 'Effects\\fxfirescrolltilegrey.dds', 'Effects\\fxglowysparksmoving.dds'
VIOLET, HOT, SHADE = '0.62,0.22,1.0', '0.85,0.55,1.0', '0.16,0.03,0.28'
H = 500.0


def radius(z):
    f = z / H
    return 26.0 + 215.0 * f ** 1.7 + 8.0 * math.sin(f * 7.0)


def strand(L, name, tex, col, scale, *, phase, turns, width, lean=0.0, uscroll=-1.2, vrep=3.0, z0=0.0, z1=H, rin=1.0, segs=120, rows=4,
           flip=None, alpha=1.0, blend='add'):
    """a ribbon winding up the funnel's wall: its width across the wall (tilted a little inward), fading at both ends and both edges"""
    head = f'shape {name} tex={tex} color={col},1 scale={scale} blend={blend} single=0 falloff=0 uscroll={uscroll}'
    if flip: head += f' flip={flip[0]}x{flip[1]} fps={flip[2]}'
    L.append(head)
    for i in range(segs + 1):
        s = i / segs
        z = z0 + (z1 - z0) * s
        a = phase + 2 * math.pi * turns * s
        r = radius(z) * rin
        end = math.sin(math.pi * s) ** 0.7                     # (nothing at its foot or its top)
        w = width * (0.45 + 0.75 * z / H)
        for j in range(rows + 1):
            t = j / rows
            o = (t - 0.5) * w
            rr = r + o * lean
            x, y, zz = rr * math.cos(a), rr * math.sin(a), z + o
            edge = math.sin(math.pi * t) ** 1.4
            L.append(f'v {x:.3f} {y:.3f} {zz:.3f} {s * vrep:.4f} {0.1 + t * 0.8:.4f} 1 1 1 {alpha * end * edge:.3f}')
    for i in range(segs):
        for j in range(rows):
            a0 = i * (rows + 1) + j; b0 = a0 + rows + 1
            L += [f't {a0} {b0} {a0 + 1}', f't {a0 + 1} {b0} {b0 + 1}']


def build():
    L = [f'out {MESH / "shadowtornado.nif"}']
    # the wall: shadowflame strands winding up, each its own turn and width, so it reads as one twisting funnel from every side
    # (seen in game: added light vanished against the bright sky and only a glowing column showed - the wall is the shadowflame's
    # dark violet-black fire laid over what's behind it, the glow only in its core and embers)
    for k in range(6):
        strand(L, f'wall{k}', FIRE, SHADE, 1.0, phase=k * 2 * math.pi / 6, turns=1.5 + 0.2 * (k % 3),
               width=90.0, lean=0.35, uscroll=-1.0 - 0.15 * (k % 3), vrep=3.0 + k % 2, alpha=0.85, blend='alpha')
    # its core near the ground: tighter, hotter strands where the dead are pulled in
    for k in range(3):
        strand(L, f'core{k}', FIRE, VIOLET, 0.6, phase=k * 2.1, turns=2.2, width=60.0, rin=0.55, z1=H * 0.55, uscroll=-1.6, vrep=2.0)
    # embers: fine glints carried round and up the wall
    for k in range(2):
        strand(L, f'embers{k}', GLINT, HOT, 1.1, phase=1.0 + k * math.pi, turns=2.6, width=160.0, rin=1.08, uscroll=-1.4, vrep=8.0,
               flip=(4, 4, 18), alpha=0.9)
    WORK.mkdir(parents=True, exist_ok=True)
    jf = WORK / 'shadowtornado.job'; jf.write_text('\n'.join(L) + '\n')
    r = subprocess.run(['/home/claude/tools/fxwrite', str(jf)], capture_output=True, text=True)
    print(r.stdout.strip()[-200:], r.stderr.strip()[-300:])
    if r.returncode: raise SystemExit('fxwrite failed')


if __name__ == '__main__':
    build()
