"""(Noah, Dec 7: the Herbalist's Sickle - "green-glass edge dripping acid"; his picks: "Show me 3 to pick", "Base none, grows I
to III") three acid looks for the sickle's blade, each one effect running along the blade's own edges (tools/sickle_outline.json,
traced off the model: CLAUDE.md 1, "a weapon's effect takes the weapon's shape"), fine detail - never orbs:

  a  drips    thin runs of acid sliding down off the cutting edge, beading and falling
  b  bubbles  the edge fizzing: tiny bubbles boiling up off the glass and bursting
  c  vapor    toxic green fumes curling up off the edge

  python3 tools/acidfx.py   -> assets/fx/Meshes/CurseOfAlduin/fx/sickleacid_<a|b|c>_<1..3>.nif (Tier I, II, Legendary)
                               assets/fx/Textures/CurseOfAlduin/fx/acid_<drips|bubbles|vapor>.dds (our own, 512 x 2048)
Hung on the sickle in your hand by Gun.cpp (TickWeaponFlame), its look picked by the dev command acidlook <a|b|c>."""
import json, math, pathlib, random, subprocess, sys
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

ROOT = pathlib.Path(__file__).resolve().parent.parent
MESH = ROOT / 'assets' / 'fx' / 'Meshes' / 'CurseOfAlduin' / 'fx'
TEX = ROOT / 'assets' / 'fx' / 'Textures' / 'CurseOfAlduin' / 'fx'
WORK = ROOT / 'build' / 'acidfx'
FX = 'CurseOfAlduin\\fx\\'
ACID = (0.42, 1.0, 0.22)     # (the sickle's own green, from its glowing edge)


def save_dds(rgba, name):
    WORK.mkdir(parents=True, exist_ok=True); TEX.mkdir(parents=True, exist_ok=True)
    png = WORK / (name + '.png'); Image.fromarray(np.clip(rgba, 0, 255).astype(np.uint8), 'RGBA').save(png)
    subprocess.run(['convert', str(png), '-define', 'dds:compression=dxt5', '-define', 'dds:mipmaps=12', str(TEX / (name + '.dds'))], check=True)


def wrap_blur(a, s):
    return gaussian_filter(a, s, mode='wrap')


def tex_drips(W=512, H=2048, seed=3):
    """runs of acid, tiling top to bottom: thin trails with beads swelling along them and a drop at each end"""
    r = np.random.default_rng(seed)
    a = np.zeros((H, W), np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    for _ in range(9):
        x0 = r.uniform(40, W - 40); y0 = r.uniform(0, H); ln = r.uniform(300, 900); wob = r.uniform(4, 12)
        for k in range(int(ln)):
            y = (y0 + k) % H; x = x0 + wob * math.sin(k / 90.0 + x0)
            w = 1.6 + 1.2 * (0.5 + 0.5 * math.sin(k / 37.0 + y0))
            xi = int(x); yi = int(y)
            a[yi, max(0, xi - 6):xi + 7] = np.maximum(a[yi, max(0, xi - 6):xi + 7], np.exp(-((np.arange(max(0, xi - 6), min(W, xi + 7)) - x) ** 2) / (2 * w * w)) * 0.7)
        # the bead at its foot: a teardrop, bright rim, clear middle (a drop of liquid, not a glowing ball)
        cy = (y0 + ln) % H; R = r.uniform(7, 12)
        d = np.sqrt(((xx - x0) / R) ** 2 + (((yy - cy + H / 2) % H - H / 2) / (R * 1.5)) ** 2)
        a = np.maximum(a, np.clip(1 - np.abs(d - 0.78) / 0.22, 0, 1) * 0.95 + np.clip(1 - d, 0, 1) * 0.25)
    a = wrap_blur(a, 0.8)
    a /= a.max() + 1e-6
    lum = 0.55 + 0.45 * a
    rgb = np.stack([lum * 180, lum * 255, lum * 120], -1)
    save_dds(np.dstack([rgb, a * 255]), 'acid_drips')


def tex_bubbles(W=512, H=2048, seed=5):
    """the edge fizzing: hundreds of tiny bubbles - thin bright rims, a fleck of light on each - tiling top to bottom"""
    r = np.random.default_rng(seed)
    a = np.zeros((H, W), np.float32)
    for _ in range(420):
        cx, cy, R = r.uniform(0, W), r.uniform(0, H), r.uniform(3, 14)
        x0, x1 = int(cx - R - 3), int(cx + R + 4); y0, y1 = int(cy - R - 3), int(cy + R + 4)
        ys, xs = np.mgrid[y0:y1, x0:x1]
        d = np.hypot(xs - cx, ys - cy) / R
        ring = np.clip(1 - np.abs(d - 0.9) / 0.14, 0, 1) * 0.9
        fleck = np.clip(1 - np.hypot(xs - (cx - R * 0.35), ys - (cy - R * 0.35)) / (R * 0.22), 0, 1)
        a[ys % H, xs % W] = np.maximum(a[ys % H, xs % W], np.maximum(ring, fleck))
    a = wrap_blur(a, 0.6); a /= a.max() + 1e-6
    lum = 0.6 + 0.4 * a
    rgb = np.stack([lum * 190, lum * 255, lum * 140], -1)
    save_dds(np.dstack([rgb, a * 255]), 'acid_bubbles')


def tex_vapor(W=512, H=2048, seed=7):
    """toxic fumes: soft curling wisps, tiling top to bottom - long thin tendrils of noise drawn upward and swayed"""
    r = np.random.default_rng(seed)
    a = np.zeros((H, W), np.float32)
    for s, wgt in ((40, 1.0), (16, 0.5), (6, 0.22)):
        n = wrap_blur(r.standard_normal((H, W)).astype(np.float32), (s * 3.0, s * 0.8))
        a += wgt * n / (n.std() + 1e-6)
    # (tendrils: the noise's thin crests, a sway across them)
    ridge = 1 - np.clip(np.abs(a) / 0.9, 0, 1)
    a = ridge ** 3
    sway = (8 * np.sin(np.arange(H) / 140.0))[:, None]
    a = np.stack([np.roll(a[i], int(sway[i, 0])) for i in range(H)])
    a = wrap_blur(a, 1.4)
    xs = np.linspace(-1, 1, W)[None, :]
    a *= np.clip(1 - np.abs(xs) ** 2.0, 0, 1)
    a /= a.max() + 1e-6
    lum = 0.55 + 0.45 * a
    rgb = np.stack([lum * 150, lum * 255, lum * 110], -1)
    save_dds(np.dstack([rgb, a * 190]), 'acid_vapor')


def outline():
    return json.load(open(pathlib.Path(__file__).with_name('sickle_outline.json')))['lines']


def write(L, name):
    WORK.mkdir(parents=True, exist_ok=True); MESH.mkdir(parents=True, exist_ok=True)
    out = MESH / name
    jf = WORK / (out.stem + '.job'); jf.write_text('\n'.join([f'out {out}'] + L) + '\n')
    r = subprocess.run(['/home/claude/tools/fxwrite', str(jf)], capture_output=True, text=True)
    print(name, r.stdout.strip()[-80:], r.stderr.strip()[-200:])
    if r.returncode: raise SystemExit('fxwrite failed')


def strips(L, tex, groups, quads, scroll, bright, blend='add'):
    """quads in `groups` shapes (each its own scroll speed, so nothing moves in lockstep); quad: (root, dir, side, length,
    width, lean, fade): a strip from the edge out along dir, across it along side, its texture flowing along it.
    (Noah, Dec 8: "it looks like a hard cut - it needs to come from the blade and gradually fade out so no hard lines") each strip
    is a soft grid, not one hard-edged card: across it, nothing at its two sides rising to its middle; along it, strongest just
    off the blade and thinning to nothing at its tip - so no strip ever shows an edge or an end"""
    ACROSS = ((-1.0, 0.0), (-0.5, 0.55), (0.0, 1.0), (0.5, 0.55), (1.0, 0.0))
    ALONG = ((0.0, 0.7), (0.12, 1.0), (0.35, 0.7), (0.65, 0.28), (1.0, 0.0))
    for g in range(groups):
        sp = scroll * random.uniform(0.75, 1.3)
        L.append(f'shape {tex.split(".")[0]}{g} tex={FX}{tex} color={ACID[0] * bright:.3f},{ACID[1] * bright:.3f},{ACID[2] * bright:.3f},1 scale=1.0 blend={blend} single=0 vscroll={sp:.3f} at=0,0,0')
        vi = 0
        for (rx, ry, rz), (dx, dy, dz), (sx, sy, sz), ln, w, lean, fade in quads[g::groups]:
            u0 = random.uniform(0, 1); v0 = random.uniform(0, 1)
            vlen = ln / 40.0     # (the texture's own scale: 40 units of it a strip's height)
            for a, fa in ALONG:
                for c_, fc in ACROSS:
                    along, across = a * ln, c_ * w
                    X = rx + dx * along + sx * across; Y = ry + dy * along + sy * across; Z = rz + dz * along + sz * across + lean * along
                    f = fade * fa * fc
                    c = f if blend == 'add' else 1.0   # (additive fades by its colour, alpha-blended by its alpha)
                    L.append(f'v {X:.3f} {Y:.3f} {Z:.3f} {u0 + 0.5 * (c_ + 1) * 0.5:.4f} {v0 + a * vlen:.4f} {c:.3f} {c:.3f} {c:.3f} {f:.3f}')
            n = len(ACROSS)
            for i in range(len(ALONG) - 1):
                for j in range(n - 1):
                    p0 = vi + i * n + j
                    L += [f't {p0} {p0 + 1} {p0 + n + 1}', f't {p0} {p0 + n + 1} {p0 + n}']
            vi += len(ALONG) * n


def points(step):
    out = []
    for line in outline():
        n = len(line)
        for k in range(0, n, step):
            a, b = line[max(0, k - 1)], line[min(n - 1, k + 1)]
            tx, ty = b[0] - a[0], b[1] - a[1]; l = math.hypot(tx, ty) or 1
            f = k / max(1, n - 1)
            taper = math.sin(math.pi * min(1.0, 0.06 + f * 0.94)) ** 0.6    # (to a point at both ends: no hard cut-offs)
            out.append((line[k][0], line[k][1], tx / l, ty / l, line[k][2], line[k][3], taper))
    return out


def look(v, t):
    random.seed(900 + t * 7 + ord(v))
    # (Dec 7, first look in the game: all three barely showed - additive green on the bright green glass - so bigger,
    # the drips a real liquid laid over what's behind it)
    k = [0, 1.0, 1.45, 2.0][t]           # (Tier I a little, Tier II more, Legendary the most)
    L, quads = [], []
    if v == 'a':   # drips: hanging from the edge, down the weapon (-y), a run every point, longer each tier
        for x, y, tx, ty, nx, ny, tp in points(1 if t >= 2 else 2):
            if tp < 0.2: continue
            for side in (-1, 1):
                ln = random.uniform(5, 11) * k * tp
                quads.append(((x + nx * 0.2, y + ny * 0.2, side * 0.5), (nx * 0.35, -1.0, 0), (1, 0, 0), ln, random.uniform(0.8, 1.3), side * 0.05, 1.0))
        strips(L, 'acid_drips.dds', 4, quads, -0.35, 1.0, 'alpha')
    elif v == 'b':   # bubbles: a band standing off the edge, fizzing outward
        for x, y, tx, ty, nx, ny, tp in points(1):
            for side in (-1, 1):
                ln = random.uniform(4, 7) * k * (0.4 + 0.6 * tp)   # (Dec 7: in the game the fizz barely showed - a taller band, brighter)
                quads.append(((x - nx * 0.3, y - ny * 0.3, side * 0.3), (nx, ny * 0.6 + 0.4, 0), (tx, ty, 0), ln, 2.6, side * 0.3, tp))
        strips(L, 'acid_bubbles.dds', 4, quads, 0.55, 4.0)
    else:
        # (Noah, Dec 7, his pick: C vapor - "Smaller at Legendary", "Make the effect more in the shape of the blade with particle
        # effects and green acid mist coming off of it") a low mist hugging both edges of the blade the whole way to its point,
        # short and dense so it reads as the blade's own outline; fine acid particles rising off the edge through it
        kk = [0, 1.0, 1.2, 1.4][t]
        for x, y, tx, ty, nx, ny, tp in points(1):
            for side in (-1, 1):
                ln = random.uniform(2.5, 5.0) * kk * (0.3 + 0.7 * tp)
                d = np.array([nx * 0.85, ny * 0.85 + 0.25, side * 0.35]); d /= np.linalg.norm(d)
                quads.append(((x - nx * 0.4, y - ny * 0.4, side * 0.2), tuple(d), (tx, ty, 0), ln, 1.7, 0.0, 0.85 * tp))
        strips(L, 'acid_vapor.dds', 4, quads, 0.22, 1.9)   # (a touch brighter: the soft grid loses its hard-edged corners' light)
        # the particles: motes of acid lifting off the edge (Skyrim-style rising motes, our flipbook), a few more each tier
        pts = points(1)
        step = [0, 3, 2, 2][t]
        for i, (x, y, tx, ty, nx, ny, tp) in enumerate(pts[::step]):
            if tp < 0.25: continue
            h = random.uniform(3, 5.5) * kk * tp; w = 0.9 + 0.3 * kk
            L.append(f'shape mote{i} tex={FX}motes_rise.dds color=0.5,1.0,0.3,1 scale=1.4 blend=add single=0 flip=16x16 fps={random.uniform(50, 66):.1f} phase={random.uniform(0, 4):.2f} at=0,0,0')
            ux, uy = nx * 0.6, ny * 0.6 + 0.8; n = math.hypot(ux, uy); ux, uy = ux / n, uy / n
            cu, cv = 1 / 16, 1 / 16
            for along, across, u, vv in ((h, -w, 0, 0), (h, w, cu, 0), (0, w, cu, cv), (0, -w, 0, cv)):
                X = x + ux * along + tx * across; Y = y + uy * along + ty * across
                f = 0.85 if along > 0 else 0.35   # (softer where it leaves the blade)
                L.append(f'v {X:.3f} {Y:.3f} {random.uniform(-0.3, 0.3):.3f} {u:.5f} {vv:.5f} {f} {f} {f} {f}')
            L += ['t 0 1 2', 't 0 2 3']
    write(L, f'sickleacid_{v}_{t}.nif')


if __name__ == '__main__':
    tex_drips(); tex_bubbles(); tex_vapor()
    for v in 'abc':
        for t in (1, 2, 3):
            look(v, t)
