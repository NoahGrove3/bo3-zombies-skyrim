#!/usr/bin/env python3
"""(Noah, Dec 14, D1/D2: "our own per spell make them hyper realistic and take form of what the spell does with animations and 4k
textures and no large orbs or poorly done models"; the Battle-mage's were "far too big") each of the Alchemist's and the Battle-mage's
twelve spells its own animated model in the Magic menu, shaped as what the spell does - a comet of fire, a lance of ice, lightning
leaping between three points, three seeking missiles, a shaft of sunlight, a tear of the void; nightshade spray, burning salt
crystals, frost salts in their mist, void salt crystals arcing, a cloud of deathbell spores, vampire dust spiralling into a drop.

No glow cards and no balls: every part is the thing itself, a few units across (the old models' glow ran 60 units wide). The
flipbooks are 120 frames at 60 fps (a 2 s loop), 12 x 10 cells of 256 px (3072 x 2560); the lance's and crystals' surfaces are the
4K element surfaces of tools/spellmenu.py.

    python3 tools/classspellmodels.py atlases   -> assets/fx/Textures/CurseOfAlduin/spellmenu/cs_*.dds
    python3 tools/classspellmodels.py models    -> assets/fx/Meshes/CurseOfAlduin/spellmenu/{destruction,alchemist}_<key>_1.nif
"""
import math, pathlib, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import spellmenu as sm   # (Job, write_dds, the noise, the 4K surfaces and the rising flipbooks)

COLS, ROWS, FRAMES = sm.COLS, sm.ROWS, sm.FRAMES
CELL = 256
TEX, MESH = sm.TEX, sm.MESH
tex = sm.tex
MOTES, SWIRL = sm.MOTES, sm.SWIRL


# ================================================================== the new flipbooks
def bolt_frames():
    """lightning from the cell's left middle to its right middle: a jagged white-hot core, forks, a blue glow round it; a new
    bolt every 3 frames, each lit bright then fading over its 3 (grey-blue: the shape's colour tints it)"""
    rng = np.random.default_rng(5)
    seeds = [int(rng.integers(1 << 30)) for _ in range(FRAMES // 3 + 1)]
    n = CELL * 2

    def frame(i):
        ar = np.random.default_rng(seeds[i // 3])
        age = i % 3
        im = Image.new('L', (n, n), 0); dr = ImageDraw.Draw(im)
        def path(x0, y0, x1, y1, rough, depth):
            pts = [(x0, y0), (x1, y1)]
            for _ in range(7):   # (midpoint displacement: a real bolt's jag at every scale)
                out = [pts[0]]
                for a, b in zip(pts, pts[1:]):
                    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
                    L = math.hypot(b[0] - a[0], b[1] - a[1])
                    nx, ny = -(b[1] - a[1]) / (L + 1e-6), (b[0] - a[0]) / (L + 1e-6)
                    o = (ar.random() - 0.5) * L * rough
                    out += [(mx + nx * o, my + ny * o), b]
                pts = out
            dr.line(pts, fill=255 if depth == 0 else 150, width=max(1, 5 - 2 * depth))
            if depth < 2:
                for _ in range(int(ar.integers(1, 4))):
                    k = int(ar.integers(len(pts) // 5, len(pts) * 4 // 5))
                    px, py = pts[k]
                    a = math.atan2(y1 - y0, x1 - x0) + (ar.random() - 0.5) * 1.6
                    L = (0.12 + 0.25 * ar.random()) * n
                    path(px, py, px + math.cos(a) * L, py + math.sin(a) * L, rough * 1.1, depth + 1)
        path(n * 0.02, n * 0.5, n * 0.98, n * 0.5 + (ar.random() - 0.5) * n * 0.08, 0.32, 0)
        a = np.asarray(im, np.float32) / 255
        h = np.clip(a * 1.2 + gaussian_filter(a, 3) * 1.6 + gaussian_filter(a, 10) * 1.1, 0, 1.5) * (1.0, 0.7, 0.45)[age]
        col = np.stack([np.clip(h * 0.75 + a * 0.4, 0, 1), np.clip(h * 0.85 + a * 0.4, 0, 1), np.clip(h * 1.0 + a * 0.2, 0, 1)], -1)
        col *= sm.sstep(0.0, 0.06, np.linspace(0, 1, n))[None, :, None] * sm.sstep(1.0, 0.94, np.linspace(0, 1, n))[None, :, None]
        return np.asarray(Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).resize((CELL, CELL), Image.LANCZOS), np.float32) / 255
    return frame


def spore_frames(kind='spore'):
    """drifting particles that loop (each its whole turns per loop): spore - dark violet spores, alpha, each with a faint violet rim
    lit; drop - fine glowing droplets (additive, grey: tinted per spell)"""
    rng = np.random.default_rng(9 if kind == 'spore' else 10)
    P = rng.random((150 if kind == 'spore' else 120, 6))
    n = CELL * 2
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32) / n

    def frame(i):
        t = i / FRAMES
        out = np.zeros((n, n, 4 if kind == 'spore' else 3), np.float32)
        for x0, y0, sp, sz, ph, wob in P:
            # (drift up and round, whole cycles per loop so frame 120 is frame 0)
            y = (y0 - t * (1 + int(sp * 2))) % 1.0
            x = (x0 + 0.03 * math.sin(2 * math.pi * (t * (1 + int(wob * 3)) + ph))) % 1.0
            r = (0.006 + 0.012 * sz) if kind == 'spore' else (0.003 + 0.006 * sz)
            d2 = ((xx - x) ** 2 + (yy - y) ** 2) / (r * r)
            if kind == 'spore':
                body = np.clip(1.4 - d2 ** 0.8, 0, 1)
                rim = np.exp(-((np.sqrt(d2) - 1.0) / 0.25) ** 2) * 0.5
                a = np.maximum(out[..., 3], body * 0.85)
                c = np.array([0.08, 0.03, 0.12]) * body[..., None] + np.array([0.55, 0.3, 0.85]) * rim[..., None]
                out[..., :3] = np.maximum(out[..., :3], c)
                out[..., 3] = np.maximum(a, rim * 0.6)
            else:
                g = np.exp(-d2) + 0.25 * np.exp(-d2 / 6)
                out += g[..., None] * (0.8 + 0.2 * math.sin(2 * math.pi * (t * 3 + ph)))
        fade = (np.sin(math.pi * xx) * np.sin(math.pi * yy)) ** 0.6
        out[..., :3 if kind != 'spore' else 4] *= fade[..., None]
        return np.asarray(Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8)).resize((CELL, CELL), Image.LANCZOS), np.float32) / 255
    return frame


def tile(kind, n=1024):
    """a seamless still tile of particles (it wraps both ways), animated in game by sliding it: drops - fine glowing droplets,
    soft-edged, of many sizes (grey: tinted per spell); spores - dark spores with a faint violet rim (alpha)"""
    rng = np.random.default_rng(21 if kind == 'drops' else 22)
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    out = np.zeros((n, n, 4), np.float32)
    cnt = 420 if kind == 'drops' else 260
    for _ in range(cnt):
        cx, cy = rng.random() * n, rng.random() * n
        r = (1.2 + 4.0 * rng.random() ** 2.5) if kind == 'drops' else (3 + 9 * rng.random() ** 2)
        x0, x1, y0, y1 = int(cx - r * 4), int(cx + r * 4) + 1, int(cy - r * 4), int(cy + r * 4) + 1
        for ox in (-n, 0, n):
            for oy in (-n, 0, n):
                xa, xb, ya, yb = max(0, x0 + ox), min(n, x1 + ox), max(0, y0 + oy), min(n, y1 + oy)
                if xa >= xb or ya >= yb: continue
                d2 = ((xx[ya:yb, xa:xb] - cx - ox) ** 2 + (yy[ya:yb, xa:xb] - cy - oy) ** 2) / (r * r)
                if kind == 'drops':
                    g = np.exp(-d2) * (0.6 + 0.4 * rng.random()) + 0.18 * np.exp(-d2 / 5)
                    out[ya:yb, xa:xb, :3] = np.maximum(out[ya:yb, xa:xb, :3], g[..., None])
                    out[ya:yb, xa:xb, 3] = np.maximum(out[ya:yb, xa:xb, 3], np.clip(g * 1.5, 0, 1))
                else:
                    body = np.clip(1.3 - d2 ** 0.8, 0, 1)
                    rim = np.exp(-((np.sqrt(d2) - 1.0) / 0.3) ** 2)
                    out[ya:yb, xa:xb, :3] = np.maximum(out[ya:yb, xa:xb, :3], (np.array([0.10, 0.04, 0.14]) * body[..., None] + np.array([0.6, 0.32, 0.9]) * rim[..., None] * 0.7))
                    out[ya:yb, xa:xb, 3] = np.maximum(out[ya:yb, xa:xb, 3], np.clip(body * 0.85 + rim * 0.5, 0, 1))
    return out


TILES = {'cs_motes': lambda: tile('drops'), 'cs_sporetile': lambda: tile('spores')}


ATLASES = {'cs_bolt': bolt_frames, 'cs_spores': lambda: spore_frames('spore'), 'cs_drops': lambda: spore_frames('drop')}


def atlas(name):
    f = ATLASES[name]()
    A = None
    for i in range(FRAMES):
        fr = f(i)
        if A is None: A = np.zeros((ROWS * CELL, COLS * CELL, fr.shape[-1]), np.float32)
        r, c = divmod(i, COLS)
        A[r * CELL:(r + 1) * CELL, c * CELL:(c + 1) * CELL] = fr
    sm.write_dds(A, TEX / f'{name}.dds')
    sm.WORK.mkdir(parents=True, exist_ok=True)
    Image.fromarray((np.clip(A[..., :3], 0, 1) * 255).astype(np.uint8)).resize((COLS * 64, ROWS * 64)).save(sm.WORK / f'{name}.png')
    print(name, A.shape)


# ================================================================== geometry
def unit(v):
    v = np.asarray(v, float); L = np.linalg.norm(v)
    return v / L if L > 1e-9 else v


def frame_of(axis):
    a = unit(axis)
    up = np.array([0, 0, 1.0]) if abs(a[2]) < 0.9 else np.array([1.0, 0, 0])
    s = unit(np.cross(a, up)); u = np.cross(s, a)
    return a, s, u


def strip(J, name, pts, width, t, col, sc, flip=True, crossed=True, fade=0.18, uscroll=0.0, alpha=False, wfn=None):
    """a ribbon along a path (two crossed sheets, so it reads from every side): its texture runs along it, faded at both ends"""
    pts = [np.asarray(p, float) for p in pts]
    n = len(pts)
    V, UV, F, A = [], [], [], []
    cu, cv = (1 / COLS, 1 / ROWS) if flip else (1.0, 1.0)
    for sheet in ((0, 1) if crossed else (0,)):
        base = len(V)
        for i, p in enumerate(pts):
            q = i / (n - 1)
            d = unit(pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)])
            _, s, u = frame_of(d)
            side = s if sheet == 0 else u
            w = width * (wfn(q) if wfn else 1.0)
            al = min(1.0, q / fade, (1 - q) / fade) if fade > 0 else 1.0
            for k, sg in ((0, -1), (1, 1)):
                P = p + side * w * sg
                V.append(tuple(P)); UV.append((q * cu, k * cv)); A.append(max(0.0, al))
        for i in range(n - 1):
            a = base + 2 * i
            F += [(a, a + 2, a + 1), (a + 1, a + 2, a + 3)]
    opt = f'tex={t} color={col[0]:.3f},{col[1]:.3f},{col[2]:.3f},1 scale={sc:.3f} blend={"alpha" if alpha else "add"}'
    if flip: opt += f' flip={COLS}x{ROWS} fps={sm.FPS} phase=0'
    if uscroll: opt += f' uscroll={uscroll}'
    J.mesh(name, opt, V, UV, F, A)


def lance(J, name, el, col, sc, L, R, sides=6, at=(0, 0, 0), axis=(0, 1, 0), tipk=0.32, tail=0.12, mode='rim', us=0.0):
    """a crystal spear: a faceted prism along axis, drawn to a long point ahead and a short one behind; its 4K surface laid on it"""
    a, s, u = frame_of(axis)
    at = np.asarray(at, float)
    rings = [(-L * 0.5, 0.0), (-L * 0.5 + L * tail, R * 0.9), (L * 0.5 - L * tipk, R), (L * 0.5, 0.0)]
    V, UV, F, N = [], [], [], []
    for ri, (z, r) in enumerate(rings):
        for j in range(sides + 1):
            th = 2 * math.pi * j / sides
            nrm = s * math.cos(th) + u * math.sin(th)
            p = at + a * z + nrm * r
            V.append(tuple(p)); N.append(tuple(nrm)); UV.append((j / sides, (z / L + 0.5) * 2.0))
    for ri in range(len(rings) - 1):
        for j in range(sides):
            p = ri * (sides + 1) + j; q = p + sides + 1
            F += [(p, q, p + 1), (p + 1, q, q + 1)]
    opt = f'tex={tex("surf_" + el)} color={col[0]:.3f},{col[1]:.3f},{col[2]:.3f},1 scale={sc:.3f} blend=add {mode}=1' + (f' uscroll={us}' if us else '')
    J.mesh(name, opt, V, UV, F, None, None, N)


def crystal(J, name, el, col, sc, at, R, rng, stretch=1.6):
    """a salt crystal: a jagged double point (an octahedron drawn long and knocked about), its facets lit at their edges"""
    at = np.asarray(at, float)
    ax = unit(rng.normal(size=3) * np.array([0.5, 0.5, 1.0]) + np.array([0, 0, 1.0]))
    lance(J, name, el, col, sc, R * 2 * stretch, R, sides=int(rng.integers(4, 7)), at=at, axis=ax, tipk=0.45, tail=0.4)


def lens(J, name, t, col, sc, H, W, at=(0, 0, 0), flip=True, n=24, alpha=False):
    """an upright tear: a lens shape (two arcs meeting top and bottom), its texture wound inside it, soft at its edge"""
    at = np.asarray(at, float)
    V, UV, F, A = [], [], [], []
    cu, cv = (1 / COLS, 1 / ROWS) if flip else (1.0, 1.0)
    V.append(tuple(at)); UV.append((0.5 * cu, 0.5 * cv)); A.append(1.0)
    for j in range(n):
        th = 2 * math.pi * j / n
        z = math.cos(th) * H; x = math.sin(th) * W * math.sin(math.acos(max(-1, min(1, math.cos(th))))) ** 0.6
        V.append(tuple(at + np.array([x, 0, z]))); UV.append(((0.5 + 0.5 * math.sin(th)) * cu, (0.5 - 0.5 * math.cos(th)) * cv)); A.append(0.0)
    for j in range(n):
        F.append((0, 1 + j, 1 + (j + 1) % n))
    opt = f'tex={t} color={col[0]:.3f},{col[1]:.3f},{col[2]:.3f},1 scale={sc:.3f} blend={"alpha" if alpha else "add"}'
    if flip: opt += f' flip={COLS}x{ROWS} fps={sm.FPS} phase=0'
    J.mesh(name, opt, V, UV, F, A)


def card(J, name, t, hs, col, sc, at=(0, 0, 0), flip=True, alpha=False, phase=0.0):
    J.card(name, t, hs, col, sc, flip=flip, at=at, alpha=alpha, phase=phase)


def arc_pts(a, b, bow, n=16):
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a; _, s, u = frame_of(d)
    return [a + d * (i / (n - 1)) + u * bow * math.sin(math.pi * i / (n - 1)) for i in range(n)]


# ================================================================== the twelve
FIRE, FROST, SHOCK, ARC, SUN = (1, 1, 1), (0.8, 0.92, 1.0), (0.7, 0.78, 1.0), (0.55, 0.75, 1.0), (1.0, 0.86, 0.6)
MOTE, SPORE = tex('cs_motes'), tex('cs_sporetile')


def flame(J, name, at, h, w, t=None, col=FIRE, sc=1.0, phase=0.0):
    """a flame standing up off a point: two crossed sheets of the rising flipbook, its foot narrow"""
    t = t or tex('rise_fire')
    at = np.asarray(at, float)
    V, UV, F, A = [], [], [], []
    n = 10
    for plane in (0, 1):
        base = len(V)
        for i in range(n + 1):
            q = i / n
            hw = w * (0.45 + 0.55 * math.sin(math.pi * min(1.0, q * 1.4)) ** 0.7) * (1 - q * 0.35)
            for sd, uu in ((-1, 0.0), (1, 1 / COLS)):
                off = np.array([sd * hw, 0, q * h]) if plane == 0 else np.array([0, sd * hw, q * h])
                V.append(tuple(at + off)); UV.append((uu, (1 - q) / ROWS)); A.append(min(1.0, q / 0.12))
        for i in range(n):
            k = base + 2 * i; F += [(k, k + 2, k + 1), (k + 1, k + 2, k + 3)]
    J.mesh(name, f'tex={t} color={col[0]:.3f},{col[1]:.3f},{col[2]:.3f},1 scale={sc:.3f} blend=add flip={COLS}x{ROWS} fps={sm.FPS} phase={phase:.2f}', V, UV, F, A)


def spiral(J, name, t, col, sc, R0, R1, z0, z1, turns, phase, width, flip=False, us=0.0, alpha=False):
    pts = []
    for i in range(28):
        q = i / 27
        a = phase + 2 * math.pi * turns * q
        r = R0 + (R1 - R0) * q
        pts.append((r * math.cos(a), r * math.sin(a), z0 + (z1 - z0) * q))
    strip(J, name, pts, width, t, col, sc, flip=flip, uscroll=us, alpha=alpha, wfn=lambda q: 0.35 + 0.65 * q, fade=0.2)


def fireball(J):
    # a comet of fire: a fist of boiling flame, a long tail of fire licking back off it, embers shed behind
    J.sphere('Core', 'fire', (1, 0.95, 0.85), 0.95, 2.2, (0, 4.5, 0), 'falloff', us=-3, vs=-9, single=True, nu=28, nv=18)
    tail = [(0, 4.5 - 1.3 * i, 0.012 * i * i) for i in range(12)]
    strip(J, 'Tail', tail, 2.8, tex('surf_fire'), FIRE, 1.1, flip=False, uscroll=0.8, wfn=lambda q: (1 - q) ** 0.6 + 0.08, fade=0.06)
    strip(J, 'Lick', [(0.3, 4.2 - 1.1 * i, 0.4 + 0.03 * i) for i in range(11)], 1.8, tex('surf_fire'), (1, 0.75, 0.5), 0.8, flip=False, uscroll=0.55, wfn=lambda q: (1 - q) ** 0.8, fade=0.08)
    for k in range(3):
        flame(J, f'Tongue{k}', (0.6 * math.cos(k * 2.1), 4.3, 0.6 * math.sin(k * 2.1)), 3.2, 1.3, sc=0.8, phase=0.3 * k)
    strip(J, 'Embers', [(0, 3.5 - 1.3 * i, 0.15) for i in range(11)], 3.0, MOTE, (1.0, 0.5, 0.15), 1.1, flip=False, uscroll=0.6, fade=0.15)


def icelance(J):
    # a spear of clear blue ice, faceted, cold light running along its edges, frost smoking off it
    lance(J, 'Lance', 'frost', (0.85, 0.95, 1.0), 0.95, 16.0, 1.2, sides=6, axis=(0, 1, 0.15), us=-6)
    lance(J, 'Core', 'frost', (0.5, 0.8, 1.0), 0.6, 14.0, 0.6, sides=6, axis=(0, 1, 0.15), mode='falloff', us=4)
    strip(J, 'Rime', [(0, -7 + 1.4 * i, -1.0 + 0.21 * i) for i in range(11)], 2.4, MOTE, (0.65, 0.85, 1.0), 0.8, flip=False, uscroll=-1.2)


def chainlightning(J):
    # lightning leaping between three points: a strike, then arcs jumping on to two more, sparks where it touches
    P = [(-6, 0, 4), (2, 0, -2), (7, 0, 5)]
    for nm, a, b, bow, w in (('Bolt0', (-9, 0, 9), P[0], 0.4, 3.0), ('Bolt1', P[0], P[1], 0.6, 3.4), ('Bolt2', P[1], P[2], -0.8, 3.2)):
        strip(J, nm, arc_pts(a, b, bow), w, tex('cs_bolt'), SHOCK, 1.5, fade=0.0)
    for k, p in enumerate(P):
        J.sphere(f'Spark{k}', 'shock', (0.8, 0.85, 1.0), 0.9, 0.55, p, 'falloff', us=-1, vs=-2, single=True, nu=12, nv=8)


def arcanemissiles(J):
    # three small missiles of arcane magicka in a tight bundle, breaking off and bending to seek; each trails a streak of blue light
    for k, (dx, dz, bend) in enumerate(((-1.2, 0.6, -3.5), (0.2, -0.4, 0.5), (1.4, 0.8, 3.0))):
        pts = [(dx + bend * (i / 11) ** 2, -7 + 1.3 * i, dz + 0.6 * math.sin(i * 0.5 + k)) for i in range(12)]
        strip(J, f'Trail{k}', pts, 0.9, tex('surf_arcane'), ARC, 0.9, flip=False, uscroll=-1.5, wfn=lambda q: 0.2 + 0.8 * q, fade=0.25)
        J.sphere(f'Head{k}', 'arcane', (0.75, 0.85, 1.0), 1.0, 0.7, pts[-1], 'falloff', us=-2, vs=-5, single=True, nu=16, nv=10)


def sunbeam(J):
    # a shaft of sunlight pouring down, motes of light turning in it, a bright patch where it lands
    J.sleeve('Shaft', tex('surf_sun'), SUN, 0.45, -8, 10, 0.9, 1.5, 2.5, -1.5, nu=24, nv=12)
    J.sleeve('Inner', tex('surf_sun'), (1, 0.95, 0.85), 0.35, -8, 10, 0.4, 0.6, -3, -2.2, nu=16, nv=10)
    J.sleeve('Motes', MOTE, SUN, 1.2, -7, 9, 1.0, 1.8, 3, 2.0, nu=16, nv=8)
    J.band('Pool', 'sun', SUN, 0.7, 2.2, 0.8, 0.0, at=(0, 0, -8), us=5)


def voidrift(J):
    # an upright tear of the void, light blue at its torn lips, the void turning inside it, motes drawn in
    lens(J, 'Void', tex('vortex'), (0.45, 0.75, 1.0), 1.3, 9.0, 3.2)
    for k, sg in enumerate((-1, 1)):
        pts = [(sg * 3.2 * math.sin(math.pi * i / 15) ** 0.8, 0, -9 + 18 * i / 15) for i in range(16)]
        strip(J, f'Lip{k}', pts, 0.9, tex('cs_bolt'), (0.65, 0.88, 1.0), 1.4, fade=0.1)
    for k in range(3):
        spiral(J, f'Drawn{k}', MOTE, (0.6, 0.88, 1.0), 1.0, 7.0, 0.8, -3 + 3 * k, 0, 0.9, k * 2.1, 2.0, us=-0.8)


def nightshade(J):
    # a spray of poison from three nightshade berries: fine green droplets fanning out in jets, a drifting green mist
    rng = np.random.default_rng(3)
    for k in range(3):
        J.sphere(f'Berry{k}', 'soul', (0.42, 0.12, 0.5), 0.9, 1.0, (math.cos(k * 2.1) * 0.9, math.sin(k * 2.1) * 0.9, -7.0), 'falloff', us=6, vs=0, nu=16, nv=10, single=True)
    for k in range(5):
        a = k * 1.256 + rng.random() * 0.4
        pts = [(math.cos(a) * 3.8 * q ** 1.1, math.sin(a) * 3.8 * q ** 1.1, -6 + 15 * q) for q in np.linspace(0, 1, 14)]
        strip(J, f'Jet{k}', pts, 1.6, MOTE, (0.5, 1.0, 0.35), 1.3, flip=False, uscroll=-0.5 - 0.1 * k, wfn=lambda q: 0.3 + 0.7 * q, fade=0.15)
    J.sleeve('Mist', SWIRL, (0.3, 0.8, 0.25), 0.3, -5, 9, 0.6, 4.2, -2, -2.5, nu=16, nv=8)


def salts(J, el, col, seed, fire=False):
    rng = np.random.default_rng(seed)
    P = []
    for k in range(6):
        a = k * 1.047 + rng.random() * 0.4; r = 2.2 + rng.random() * 1.4
        at = (math.cos(a) * r, math.sin(a) * r, -3 + rng.random() * 1.2)
        P.append(at)
        crystal(J, f'Salt{k}', el, col, 0.95, at, 0.8 + rng.random() * 0.5, rng)
    return P


def firesalts(J):
    # a handful of fire salt crystals, each burning: a flame standing off each one, embers rising
    for k, at in enumerate(salts(J, 'fire', (1.0, 0.6, 0.3), 1)):
        flame(J, f'Flame{k}', (at[0], at[1], at[2] + 0.6), 4.5, 1.2, sc=0.9, phase=0.27 * k)
    J.sleeve('Embers', MOTE, (1.0, 0.5, 0.15), 1.2, -3, 8, 1.8, 3.2, 1, -2, nu=14, nv=8)


def frostsalts(J):
    # frost salt crystals breathing cold: pale blue crystals, rime glittering round them, a freezing mist rolling off low
    salts(J, 'frost', (0.8, 0.92, 1.0), 2)
    J.sleeve('Mist', SWIRL, (0.6, 0.8, 1.0), 0.22, -4, 1, 3.5, 5.5, -1.5, -1.8, nu=18, nv=8)
    J.sleeve('Rime', MOTE, FROST, 1.2, -4, 5, 2.0, 4.5, 2, 1.5, nu=14, nv=8)


def voidsalts(J):
    # void salt crystals, violet-blue, lightning leaping from one to the next
    rng = np.random.default_rng(4)
    P = []
    for k in range(4):
        at = (-5 + k * 3.3 + rng.normal() * 0.4, rng.normal() * 0.5, -1 + rng.normal() * 1.4)
        P.append(at)
        crystal(J, f'Salt{k}', 'shock', (0.65, 0.6, 1.0), 0.95, at, 1.0 + rng.random() * 0.4, rng)
    for k in range(3):
        strip(J, f'Arc{k}', arc_pts(P[k], P[k + 1], 1.2 * (-1) ** k, 12), 2.6, tex('cs_bolt'), (0.72, 0.68, 1.0), 1.5, fade=0.0)


def deathbell(J):
    # a low cloud of dark deathbell spores drifting and turning, thin enough to see through, a faint violet light in it
    J.sleeve('Spores', SPORE, (1, 1, 1), 1.0, -4, 3, 4.0, 5.5, 4, -6, nu=20, nv=8)
    J.sleeve('Spores2', SPORE, (1, 1, 1), 1.0, -3.5, 4, 2.0, 3.0, -5, -7, nu=16, nv=8)
    J.sleeve('Glow', MOTE, (0.6, 0.3, 0.95), 2.2, -4, 4, 3.0, 4.5, 3, -5, nu=16, nv=8)
    J.sleeve('Glow2', MOTE, (0.5, 0.25, 0.8), 1.6, -3, 3, 1.5, 2.5, -4, -6, nu=16, nv=8)
    J.sleeve('Haze', SWIRL, (0.4, 0.18, 0.6), 0.55, -4, 3, 2.5, 5.0, 4, -3, nu=16, nv=8)


def vampiredust(J):
    # vampire dust: fine red motes spiralling in, gathering into a single drop of blood
    for k in range(4):
        spiral(J, f'Dust{k}', MOTE, (1.0, 0.2, 0.15), 1.2, 7.0, 1.0, -5 + 2 * k, 0, 1.1, k * 1.57, 2.4, us=-0.7)
    J.sphere('Drop', 'fire', (1.0, 0.15, 0.12), 0.9, 1.2, (0, 0, 0.3), 'falloff', us=4, vs=3, tip=1.2, nu=20, nv=14, single=True)
    J.sphere('DropRim', 'fire', (1.0, 0.25, 0.2), 0.5, 1.25, (0, 0, 0.3), 'rim', us=4, vs=3, tip=1.2, nu=20, nv=14)


DESIGNS = {
    'destruction_fireball_1': fireball, 'destruction_icelance_1': icelance, 'destruction_chainlightning_1': chainlightning,
    'destruction_arcanemissiles_1': arcanemissiles, 'destruction_sunbeam_1': sunbeam, 'destruction_voidrift_1': voidrift,
    'alchemist_nightshade_1': nightshade, 'alchemist_firesalts_1': firesalts, 'alchemist_frostsalts_1': frostsalts,
    'alchemist_voidsalts_1': voidsalts, 'alchemist_deathbell_1': deathbell, 'alchemist_vampiredust_1': vampiredust,
}


def models(names=None):
    for name, fn in DESIGNS.items():
        if names and name not in names: continue
        J = sm.Job()
        fn(J)
        if name == 'alchemist_deathbell_1':   # (the spores: alpha, not added light - dark spores can't be drawn in light)
            J.L = [l.replace('blend=add', 'blend=alpha') if l.startswith('shape Spores') else l for l in J.L]
        sm.build(name, J)
        print(name)


if __name__ == '__main__':
    what = sys.argv[1] if len(sys.argv) > 1 else 'models'
    if what == 'tiles':
        for nm, f in TILES.items():
            A = f(); sm.write_dds(A if nm == 'cs_sporetile' else A[..., :3], TEX / f'{nm}.dds'); print(nm)
    elif what == 'atlases':
        for nm in (sys.argv[2:] or list(ATLASES)): atlas(nm)
    else:
        models(sys.argv[2:])
