"""(Noah, Dec 8: the sickle's acid splash - "Fine acid droplets", over the flask's gas burst that filled the screen with green haze)
three candidates for him to pick from clips, each a splash of small acid droplets thrown off where the blade strikes and falling
back to the ground - no cloud, no haze, nothing bigger than the hit (CLAUDE.md 1: small particles, never screen-filling):

  a  spray   many fine droplets flung out in a fan, streaking and arcing down
  b  beads   fewer, larger beads of acid with short tails, a few breaking into specks as they fall
  c  fizz    a fine spray, and tiny bright specks fizzing up off the struck spot as the acid eats

Our own droplet simulation, drawn frame by frame into a flipbook (8 x 4 frames, played once at 40 fps - 0.8 s), shown on a few
camera-facing cards round the point so it reads from every side.

  python3 tools/acidsplash.py  ->  assets/fx/Textures/CurseOfAlduin/fx/acidsplash_<v>.dds (1024 x 512)
                                   assets/fx/Meshes/CurseOfAlduin/fx/acidsplash_<v>.nif
Set off by src/ClassMoves.inl (the sickle's Hooking Slash, Reaping Spin and Melt); the look picked by the dev command acidsplash."""
import math, pathlib, random, subprocess
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

ROOT = pathlib.Path(__file__).resolve().parent.parent
MESH = ROOT / 'assets' / 'fx' / 'Meshes' / 'CurseOfAlduin' / 'fx'
TEX = ROOT / 'assets' / 'fx' / 'Textures' / 'CurseOfAlduin' / 'fx'
WORK = ROOT / 'build' / 'acidsplash'
FX = 'CurseOfAlduin\\fx\\'
COLS, ROWS, F = 8, 4, 128          # (32 frames of 128 x 128)
FPS = 40.0


def splat(img, x, y, r, a):
    """a droplet: a soft round body with a bright core (a bead of liquid catching light, not a glowing ball - tiny)"""
    x0, x1 = int(x - r * 3 - 1), int(x + r * 3 + 2)
    y0, y1 = int(y - r * 3 - 1), int(y + r * 3 + 2)
    x0c, x1c, y0c, y1c = max(0, x0), min(F, x1), max(0, y0), min(F, y1)
    if x0c >= x1c or y0c >= y1c: return
    ys, xs = np.mgrid[y0c:y1c, x0c:x1c]
    d = np.hypot(xs - x, ys - y) / max(r, 0.3)
    img[y0c:y1c, x0c:x1c] = np.maximum(img[y0c:y1c, x0c:x1c], a * np.clip(1.15 - d, 0, 1) ** 1.6)


def streak(img, x0, y0, x1, y1, r, a):
    n = max(2, int(math.hypot(x1 - x0, y1 - y0) / 0.7))
    for k in range(n):
        f = k / (n - 1)
        splat(img, x0 + (x1 - x0) * f, y0 + (y1 - y0) * f, r * (0.55 + 0.45 * f), a * (0.25 + 0.75 * f))


def simulate(v, seed):
    """each droplet: (x, y, vx, vy, r, life, kind) in frame pixels, y down; the splash springs from the struck point"""
    rnd = random.Random(seed)
    ox, oy = F * 0.5, F * 0.58
    P = []
    if v in ('a', 'c'):
        for _ in range(70 if v == 'a' else 46):
            ang = math.radians(rnd.uniform(-80, 80)) - math.pi / 2       # (a fan, upward and out)
            sp = rnd.uniform(70, 190)
            P.append([ox + rnd.uniform(-3, 3), oy + rnd.uniform(-3, 3), math.cos(ang) * sp, math.sin(ang) * sp, rnd.uniform(0.8, 1.5), rnd.uniform(0.5, 0.8), 'd'])
    if v == 'b':
        for _ in range(22):
            ang = math.radians(rnd.uniform(-70, 70)) - math.pi / 2
            sp = rnd.uniform(60, 150)
            P.append([ox + rnd.uniform(-3, 3), oy + rnd.uniform(-3, 3), math.cos(ang) * sp, math.sin(ang) * sp, rnd.uniform(1.4, 2.3), rnd.uniform(0.55, 0.8), 'b'])
    if v == 'c':
        for _ in range(34):   # the fizz: tiny bright specks lifting slowly off the struck spot, flickering
            P.append([ox + rnd.uniform(-14, 14), oy + rnd.uniform(-4, 6), rnd.uniform(-8, 8), rnd.uniform(-45, -15), rnd.uniform(0.4, 0.7), rnd.uniform(0.35, 0.8), 'f'])
    return P


def frames(v, seed):
    """(seen in game, Dec 8: nothing showed - the game starts a model's flipbook at whatever point its clock is at, so a one-shot
    splash mostly played its empty end) a seamless loop instead: droplets thrown out all through the loop, each its own moment,
    so whatever frame it starts on there is a spray, for the 0.8 s it is in the world"""
    P = simulate(v, seed)
    rnd = random.Random(seed + 1)
    G = 420.0       # (gravity, pixels a second squared)
    dt = 1.0 / FPS
    n = COLS * ROWS
    T = n * dt
    born = [rnd.uniform(0, T) for _ in P]
    out = []
    for i in range(n):
        img = np.zeros((F, F), np.float32)
        for p, b in zip(P, born):
            x, y, vx, vy, r, life, kind = p
            t = (i * dt - b) % T
            if t > life: continue
            fade = (1 - t / life) ** 0.5
            g = G * (0.25 if kind == 'f' else 1.0)
            def at(tt):
                return x + vx * tt, y + vy * tt + 0.5 * (g if kind != 'f' else -G * 0.05) * tt * tt
            px, py = at(t)
            qx, qy = at(max(0.0, t - (0.022 if kind == 'd' else 0.03)))
            if kind == 'f':
                splat(img, px, py, r, fade * (0.55 + 0.45 * rnd.random()))
            elif kind == 'b':
                streak(img, qx, qy, px, py, r * 0.8, fade * 0.95)
                splat(img, px, py, r, fade)
            else:
                streak(img, qx, qy, px, py, r, fade * 0.9)
        out.append(gaussian_filter(img, 0.45))
    return out


def sheet(v):
    fr = frames(v, 41 + ord(v))
    W, H = COLS * F, ROWS * F
    a = np.zeros((H, W), np.float32)
    for i, f in enumerate(fr):
        c, r = i % COLS, i // COLS
        a[r * F:(r + 1) * F, c * F:(c + 1) * F] = f
    a = np.clip(a * 2.4, 0, 1)   # (seen in a preview: the fine drops all but vanished - brighter, still tiny)
    # the colour: the sickle's acid green, its brightest points paler (light caught on the liquid)
    # (seen in game, Dec 8: added light vanished against the daylit sky and grass) liquid, drawn over what is behind it: a
    # deep acid green body, its cores catching light pale - and the glass-green glow of the sickle's edge in it
    rgb = np.stack([40 + 170 * a ** 3, 150 + 105 * a ** 1.5, 20 + 110 * a ** 3], -1)
    rgba = np.dstack([rgb, np.clip(a * 1.4, 0, 1) * 255])
    WORK.mkdir(parents=True, exist_ok=True); TEX.mkdir(parents=True, exist_ok=True)
    png = WORK / f'acidsplash_{v}.png'
    Image.fromarray(np.clip(rgba, 0, 255).astype(np.uint8), 'RGBA').save(png)
    subprocess.run(['convert', str(png), '-define', 'dds:compression=dxt5', '-define', 'dds:mipmaps=1', str(TEX / f'acidsplash_{v}.dds')], check=True)
    return png


def nif(v):
    """three camera-facing cards at the struck point, each a little turned and offset, their flipbooks started together
    (the splash happens once); 40 units across - the size of the blow, never more"""
    rnd = random.Random(7 + ord(v))
    L = [f'out {MESH / f"acidsplash_{v}.nif"}']
    for k in range(3):
        w = 30.0 * rnd.uniform(0.85, 1.1)   # (60 units across: seen in game the 40 read as nothing)
        at = (rnd.uniform(-4, 4), rnd.uniform(-4, 4), 8.0 + rnd.uniform(-2, 2))
        L.append(f'shape s{k} tex={FX}acidsplash_{v}.dds color=1,1,1,1 scale=1.0 blend=alpha billboard=2 flip={COLS}x{ROWS} fps={FPS:.0f} phase={k * 0.0:.2f} at={at[0]:.1f},{at[1]:.1f},{at[2]:.1f}')
        flipx = k == 1   # (the middle card mirrored, so the three never line up)
        cu, cv = 1 / COLS, 1 / ROWS
        for X, Y, u, vv in ((-w, w, 0, 0), (w, w, cu, 0), (w, -w, cu, cv), (-w, -w, 0, cv)):
            L.append(f'v {(-X if flipx else X):.2f} {Y:.2f} 0 {u} {vv} 1 1 1 1')
        L += ['t 0 1 2', 't 0 2 3']
    jf = WORK / f'acidsplash_{v}.job'; jf.write_text('\n'.join(L) + '\n')
    r = subprocess.run(['/home/claude/tools/fxwrite', str(jf)], capture_output=True, text=True)
    print(v, r.stdout.strip()[-60:], r.stderr.strip()[-200:])
    if r.returncode: raise SystemExit('fxwrite failed')


if __name__ == '__main__':
    MESH.mkdir(parents=True, exist_ok=True)
    for v in 'abc':
        sheet(v); nif(v)
