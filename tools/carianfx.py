"""(Noah, Dec 12: the Carian Wand's powers remade - his picks "Spectral greatsword" (Tier II) and "Star swarm" (Legendary)) our own models
for the two, from Skyrim's own effect textures. (Seen in game: Skyrim's bound sword, placed in the world, never showed - its look is the
bound weapon's magic shader, laid only on a summoned weapon; Aura Whisper's projectile read as a soft blob.)

  carian_greatsword.nif   a long sword of cold light, 3.4 m from hilt to point along +Y: its blade a flat, double-faced sheet of
                          Effects\\CloudTileLight.dds in the frost-enchantment gradient, light flowing up it toward the point; its
                          two edges and its ridge razor lines of Effects\\fxglowspotlinear.dds; a short cross-guard and grip of the same
  carian_star.nif         a small star: a four-pointed glint of thin rays round a tiny bright core (no ball), and a streak of light 60
                          units behind it along its flight (-Y)

    python3 tools/carianfx.py"""
import math, pathlib, subprocess

ROOT = pathlib.Path(__file__).resolve().parent.parent
MESH = ROOT / 'assets' / 'fx' / 'Meshes' / 'CurseOfAlduin' / 'fx'
WORK = ROOT / 'build' / 'carianfx'
MOON, LINE, GRAD = 'Effects\\CloudTileLight.dds', 'Effects\\fxglowspotlinear.dds', 'Effects\\Gradients\\GradFrostEnch.dds'
RIM = '0.72,0.86,1'


def strip(L, pts, width, alpha, u0=0.0, u1=1.0, plane='xy', vmode='line'):
    """a ribbon along a polyline (points in the X-Y plane, or X-Z), width(s) and alpha(s) per point; vmode 'line': the texture sampled
    across (0..1), the line's bright middle on the path"""
    base = len([l for l in L if l.startswith('v ')]) - _shape_start(L)
    n = len(pts)
    for i, (x, y) in enumerate(pts):
        if i < n - 1: dx, dy = pts[i + 1][0] - x, pts[i + 1][1] - y
        else: dx, dy = x - pts[i - 1][0], y - pts[i - 1][1]
        l = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / l, dx / l
        w, a = width[i], alpha[i]
        for s in (-1, 1):
            px, py = x + nx * w * s, y + ny * w * s
            v = u0 + (u1 - u0) * i / (n - 1)
            if plane == 'xy': L.append(f'v {px:.3f} {py:.3f} 0 {(s + 1) / 2:.3f} {v:.4f} 1 1 1 {a:.3f}')
            else: L.append(f'v {px:.3f} 0 {py:.3f} {(s + 1) / 2:.3f} {v:.4f} 1 1 1 {a:.3f}')
    for i in range(n - 1):
        a0 = base + 2 * i
        L += [f't {a0} {a0 + 1} {a0 + 3}', f't {a0} {a0 + 3} {a0 + 2}']


def _shape_start(L):
    # (vertex indices count from the start of the current shape)
    idx = max(i for i, l in enumerate(L) if l.startswith('shape '))
    return len([l for l in L[:idx] if l.startswith('v ')])


def job(name, L):
    WORK.mkdir(parents=True, exist_ok=True)
    jf = WORK / f'{name}.job'; jf.write_text('\n'.join(L) + '\n')
    r = subprocess.run(['/home/claude/tools/fxwrite', str(jf)], capture_output=True, text=True)
    print(name, r.stdout.strip()[-160:], r.stderr.strip()[-300:])
    if r.returncode: raise SystemExit('fxwrite failed')


def greatsword():
    L = [f'out {MESH / "carian_greatsword.nif"}']
    G, P = 40.0, 340.0                        # (the guard's place along +Y, the point's)
    def half(y):                              # (the blade's half width: 11 at the guard, a long taper, a keen point)
        s = (y - G) / (P - G)
        return 11.0 * (1 - s ** 3) ** 0.5 * (1 - 0.25 * s)
    ys = [G + (P - G) * k / 40 for k in range(41)]
    # the blade: a flat sheet, both faces, light flowing toward the point
    L.append(f'shape blade tex={MOON} palette={GRAD} color=1,1,1,1 scale=1.6 blend=add single=0 falloff=0 vscroll=-0.8')
    for k, y in enumerate(ys):
        h = half(y)
        a = 0.85 * min(1.0, (y - G) / 70.0)   # (fading in from nothing over its first 70 units, near you)
        for s in (-1, 0, 1):
            L.append(f'v {s * h:.3f} {y:.3f} 0 {(s + 1) / 2:.3f} {k / 40 * 2:.4f} 1 1 1 {a * (0.75 if s == 0 else 0.45):.3f}')
    for k in range(40):
        a0 = 3 * k
        for c in range(2):
            L += [f't {a0 + c} {a0 + c + 3} {a0 + c + 4}', f't {a0 + c} {a0 + c + 4} {a0 + c + 1}']
    # its two edges and its ridge: razor lines of light, meeting at the point
    L.append(f'shape edges tex={LINE} color={RIM},1 scale=2.6 blend=add single=0 falloff=0')
    for side in (-1, 1):
        pts = [(side * half(y), y) for y in ys[:-1]] + [(0.0, P)]
        fade = [0.95 * min(1.0, (p[1] - G) / 70.0) for p in pts]
        strip(L, pts, [1.1] * len(pts), fade)
    strip(L, [(0.0, y) for y in ys], [0.8] * len(ys), [0.6 * min(1.0, (y - G) / 70.0) for y in ys])
    # (no guard or grip: seen in game, swept from your waist they passed right under your eyes as thick white bars)
    job('carian_greatsword', L)


def star():
    L = [f'out {MESH / "carian_star.nif"}']
    # the glint: four thin rays, two long (across its flight, up and down) two short, crossing at its heart; in two planes so it reads
    # from any side
    L.append(f'shape glint tex={LINE} color={RIM},1 scale=3.0 blend=add single=0 falloff=0')
    for plane in ('xy', 'xz'):
        for (dx, dy, ln) in ((1, 0, 6.0), (0, 1, 6.0)):   # (an even four-pointed glint)
            pts = [(-dx * ln, -dy * ln), (0.0, 0.0), (dx * ln, dy * ln)]
            strip(L, pts, [0.05, 1.0, 0.05], [0.0, 1.0, 0.0], plane=plane)
    # its streak: two crossed thin ribbons of light 60 units back along -Y, fading out
    L.append(f'shape streak tex={LINE} color={RIM},1 scale=2.0 blend=add single=0 falloff=0')
    base = 0
    for plane in (0, 1):
        for k in range(9):
            t = k / 8
            y, w, al = -1.0 - 45.0 * t, 0.7 * (1 - t) ** 0.6, 0.7 * (1 - t) ** 1.6
            for sg in (-1, 1):
                x, z = (sg * w, 0.0) if plane == 0 else (0.0, sg * w)
                L.append(f'v {x:.3f} {y:.3f} {z:.3f} {(sg + 1) / 2:.3f} 0.5 1 1 1 {al:.3f}')
        for k in range(8):
            a0 = base + 2 * k
            L += [f't {a0} {a0 + 1} {a0 + 3}', f't {a0} {a0 + 3} {a0 + 2}']
        base += 18
    job('carian_star', L)


if __name__ == '__main__':
    greatsword(); star()
