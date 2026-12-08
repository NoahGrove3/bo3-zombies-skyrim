"""(Noah, Dec 8) the sickle's second pass, after he saw it in the game:
  - the blade look: "Liquid acid coating" (in place of the vapor) - a wet green film on the cutting edge, drops gathering at the
    tip and falling. Three to film for his pick:
      d  film      a glossy liquid film along the whole edge, a drop gathering and falling at the point
      e  runs      the film, and thin runs of acid sliding along the edge to the point, beading as they go
      f  sheen     only a thin wet line on the very edge, and the drop at the point
    Base has none; it grows Tier I (the half nearest the point) -> Tier II -> Legendary (the whole edge).
  - the moves: "Sizzle on the zombie" ("Looks cheap or flat", "Wrong idea for acid", "I don't like the big splash droplet
    effect") - where the acid is on one of the dead, it hisses and smokes, eating in. Three to film:
      1  fizz+smoke   tiny bubbles boiling up on the body, thin wisps of acrid smoke rising off it
      2  smoke        the smoke alone, a few more wisps
      3  fizz+smoke+drips   as 1, and drops of acid running down the body
    Hung on the struck as an art object (src/ClassMoves.inl), for as long as the acid burns.

  python3 tools/acidlook2.py  ->  assets/fx/Meshes/CurseOfAlduin/fx/sickleacid_<d|e|f>_<1..3>.nif, acid_sizzle_<1..3>.nif,
                                  acid_sizzle_<1..3>_big.nif (the Melt), and our own textures acid_<film|drip|fizz|smoke>.dds"""
import json, math, pathlib, random, subprocess
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

ROOT = pathlib.Path(__file__).resolve().parent.parent
MESH = ROOT / 'assets' / 'fx' / 'Meshes' / 'CurseOfAlduin' / 'fx'
TEX = ROOT / 'assets' / 'fx' / 'Textures' / 'CurseOfAlduin' / 'fx'
WORK = ROOT / 'build' / 'acidlook2'
FX = 'CurseOfAlduin\\fx\\'


def save_dds(rgba, name, mips=10):
    WORK.mkdir(parents=True, exist_ok=True); TEX.mkdir(parents=True, exist_ok=True)
    png = WORK / (name + '.png'); Image.fromarray(np.clip(rgba, 0, 255).astype(np.uint8), 'RGBA').save(png)
    subprocess.run(['convert', str(png), '-define', 'dds:compression=dxt5', '-define', f'dds:mipmaps={mips}', str(TEX / (name + '.dds'))], check=True)


def write(L, name):
    WORK.mkdir(parents=True, exist_ok=True); MESH.mkdir(parents=True, exist_ok=True)
    out = MESH / name
    jf = WORK / (out.stem + '.job'); jf.write_text('\n'.join([f'out {out}'] + L) + '\n')
    r = subprocess.run(['/home/claude/tools/fxwrite', str(jf)], capture_output=True, text=True)
    print(name, r.stdout.strip()[-60:], r.stderr.strip()[-200:])
    if r.returncode: raise SystemExit('fxwrite failed')


# ---------------------------------------------------------------- textures (ours)
def tex_film(W=256, H=1024, seed=11):
    """liquid acid, tiling along its length (it flows along the edge): a deep glassy green body, thicker and thinner in slow
    swells, with long bright streaks of light running in it - wet, not glowing"""
    r = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    thick = np.zeros((H, W), np.float32)
    for _ in range(14):   # (swells of the film, long along the flow)
        cx, cy = r.uniform(0, W), r.uniform(0, H); sx, sy = r.uniform(30, 80), r.uniform(120, 300)
        dy = (yy - cy + H / 2) % H - H / 2
        thick += np.exp(-((xx - cx) ** 2) / (2 * sx * sx) - dy ** 2 / (2 * sy * sy))
    thick = gaussian_filter(thick, 4, mode='wrap'); thick = (thick - thick.min()) / (np.ptp(thick) + 1e-6)
    hi = np.zeros((H, W), np.float32)
    for _ in range(26):   # (light caught along the liquid: thin streaks with the flow)
        cx = r.uniform(0, W); cy = r.uniform(0, H); ln = r.uniform(60, 260); wd = r.uniform(1.0, 2.4)
        dy = (yy - cy + H / 2) % H - H / 2
        hi = np.maximum(hi, np.exp(-((xx - cx - 6 * np.sin(dy / 70)) ** 2) / (2 * wd * wd)) * np.clip(1 - np.abs(dy) / ln, 0, 1) ** 1.5)
    hi = gaussian_filter(hi, 0.7, mode='wrap')
    a = 0.55 + 0.35 * thick + 0.25 * hi
    rgb = np.stack([20 + 40 * thick + 200 * hi, 110 + 90 * thick + 145 * hi, 15 + 20 * thick + 160 * hi], -1)
    save_dds(np.dstack([rgb, np.clip(a, 0, 1) * 255]), 'acid_film')


def tex_drip(cols=8, rows=4, F=(64, 128)):
    """a drop of acid gathering at the point, swelling, stretching and falling away - one loop (seamless: the next drop has begun
    to gather as the last one falls). Liquid: a bright rim, a clear middle, a fleck of light"""
    fw, fh = F
    n = cols * rows
    sheet = np.zeros((rows * fh, cols * fw, 4), np.float32)
    yy, xx = np.mgrid[0:fh, 0:fw].astype(np.float32)
    def bead(img_a, cx, cy, rx, ry, al):
        d = np.sqrt(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2)
        img_a[:] = np.maximum(img_a, al * (np.clip(1 - np.abs(d - 0.8) / 0.25, 0, 1) * 0.9 + np.clip(1 - d, 0, 1) * 0.45))
        return d
    for i in range(n):
        t = i / n
        a = np.zeros((fh, fw), np.float32); hl = np.zeros((fh, fw), np.float32)
        top = 6.0
        g = min(1.0, t / 0.7)                   # (gathering: 0 .. 0.7 of the loop)
        r_ = 3 + 6 * g
        cy = top + r_ * (1 + 0.9 * g)
        if t < 0.78:
            bead(a, fw / 2, cy, r_, r_ * (1 + 0.5 * g), 1.0)
            # the neck to the point, thinning as it stretches
            neck = np.clip(1 - np.abs(xx - fw / 2) / (1.2 + 1.6 * (1 - g)), 0, 1) * (yy > top - 2) * (yy < cy)
            a = np.maximum(a, neck * 0.8)
            hl = np.maximum(hl, np.exp(-((xx - fw / 2 + r_ * 0.35) ** 2 + (yy - cy + r_ * 0.4) ** 2) / 3.0))
        else:                                  # (falling: free, gone out of the frame by the loop's end)
            f = (t - 0.78) / 0.22
            fy = cy + f * f * (fh + 20)
            bead(a, fw / 2, fy, 7, 10 + 8 * f, 1.0 - 0.3 * f)
            hl = np.maximum(hl, np.exp(-((xx - fw / 2 + 2.5) ** 2 + (yy - fy + 3) ** 2) / 3.0))
            g2 = (t - 0.78) / 0.22                # (the next beginning to gather at the point)
            bead(a, fw / 2, top + 3, 2 + 2 * g2, 2 + 2 * g2, 0.8)
        a = gaussian_filter(a, 0.6)
        rgb = np.stack([40 + 215 * hl, 170 + 85 * hl, 30 + 200 * hl], -1)
        c, rr = i % cols, i // cols
        sheet[rr * fh:(rr + 1) * fh, c * fw:(c + 1) * fw] = np.dstack([rgb, np.clip(a + hl * 0.5, 0, 1) * 255])
    save_dds(sheet, 'acid_drip', mips=6)


def cyc_sheet(draw, name, cols=8, rows=4, F=(128, 128), seed=1, mips=6):
    fw, fh = F
    n = cols * rows
    sheet = np.zeros((rows * fh, cols * fw, 4), np.float32)
    for i in range(n):
        rgba = draw(i / n, fw, fh, random.Random(seed))
        c, rr = i % cols, i // cols
        sheet[rr * fh:(rr + 1) * fh, c * fw:(c + 1) * fw] = rgba
    save_dds(sheet, name, mips=mips)


def draw_fizz(t, fw, fh, rnd):
    """acid boiling on flesh: tiny bubbles rising up out of the surface, swelling and bursting - each its own moment in the loop
    (seamless), with a pale fleck on each; seen face-on"""
    yy, xx = np.mgrid[0:fh, 0:fw].astype(np.float32)
    a = np.zeros((fh, fw), np.float32); hl = np.zeros((fh, fw), np.float32)
    for k in range(46):
        bx, by = rnd.uniform(12, fw - 12), rnd.uniform(14, fh - 10)
        b0 = rnd.uniform(0, 1); life = rnd.uniform(0.25, 0.5); R = rnd.uniform(1.6, 4.2)
        u = (t - b0) % 1.0
        if u > life: continue
        f = u / life
        r_ = R * (0.3 + 0.7 * f)
        pop = f > 0.85
        d = np.hypot(xx - bx, yy - by + 6 * f) / max(r_, 0.5)
        if pop:   # (bursting: a broken ring flung a little wider, fading)
            a = np.maximum(a, np.clip(1 - np.abs(d - 1.2) / 0.3, 0, 1) * 0.6 * (1 - (f - 0.85) / 0.15))
        else:
            a = np.maximum(a, np.clip(1 - np.abs(d - 0.85) / 0.25, 0, 1) * 0.95 + np.clip(1 - d, 0, 1) * 0.2)
            hl = np.maximum(hl, np.exp(-((xx - bx + r_ * 0.35) ** 2 + (yy - by + 6 * f + r_ * 0.35) ** 2) / 1.2) * 0.9)
    a = gaussian_filter(a, 0.5)
    rgb = np.stack([90 + 165 * hl, 220 + 35 * hl, 40 + 200 * hl], -1)
    return np.dstack([rgb, np.clip(a + hl * 0.4, 0, 1) * 255])


def draw_smoke(t, fw, fh, rnd):
    """a thin wisp of acrid smoke curling up off the burn: soft puffs born all through the loop (seamless), rising, swaying,
    spreading and thinning to nothing - pale, grey-green, never a cloud"""
    yy, xx = np.mgrid[0:fh, 0:fw].astype(np.float32)
    a = np.zeros((fh, fw), np.float32)
    for k in range(40):
        b0 = k / 40 + rnd.uniform(-0.01, 0.01); life = 0.9
        u = (t - b0) % 1.0
        if u > life: continue
        f = u / life
        py = fh - 6 - f * (fh - 14)
        px = fw / 2 + 5 * math.sin(f * 5.5 + k * 0.7) * f + 3 * math.sin(k * 1.3)
        s = 2.0 + 7.0 * f
        a += np.exp(-(((xx - px) / (s * 0.8)) ** 2 + ((yy - py) / s) ** 2) / 2) * (0.22 * (1 - f) ** 1.3) * min(1, f * 6)
    a = np.clip(gaussian_filter(a, 1.0), 0, 0.75)
    rgb = np.stack([170 + 0 * a, 190 + 0 * a, 150 + 0 * a], -1)
    return np.dstack([rgb, a * 255])


# ---------------------------------------------------------------- the blade
def outline():
    return json.load(open(ROOT / 'tools' / 'sickle_outline.json'))['lines']


_SURF = None
def surface_z(X, Y):
    """the blade's own face height at a point (the model built unposed, posed as the hand holds it): the film lies just on it,
    so it never sinks into the glass (flicker) or floats off it (a sheet)"""
    global _SURF
    if _SURF is None:
        import sys; sys.path.insert(0, str(ROOT / 'tools'))
        from bladeoutline import pose_xy
        V = np.array([[float(x) for x in l.split()[1:4]] for l in open(ROOT / 'build' / 'priests' / 'sickle_unposed.obj') if l.startswith('v ')])
        _SURF = (pose_xy(V[:, :2], (6.4, 0.0, 0.0)), np.abs(V[:, 2]))
    P, Z = _SURF
    d = np.hypot(P[:, 0] - X, P[:, 1] - Y)
    m = d < 0.7
    return float(Z[m].max()) if m.any() else 0.2


def blade(v, t):
    """the film laid on both faces of the blade along its edge, as one soft ribbon (no cards, no ends: it thins to nothing at
    both ends and on both sides); its liquid flows slowly toward the point"""
    random.seed(700 + t * 13 + ord(v))
    L = []
    line = outline()[0]
    n = len(line)
    tip = min(range(n), key=lambda i: line[i][1])            # (the point: the crescent's lowest end)
    # how far along the edge, from the point, the film reaches: Tier I the half by the point, Tier II most, Legendary all of it
    reach = [0, 0.5, 0.8, 1.0][t]
    wid = {'d': [0, 0.55, 0.75, 0.95], 'e': [0, 0.55, 0.75, 0.95], 'f': [0, 0.28, 0.34, 0.4]}[v][t]
    def weight(i):
        d = abs(i - tip) / max(tip, n - 1 - tip)           # (0 at the point, 1 at the far ends)
        if d > reach: return 0.0
        e = 1 - d / max(reach, 1e-3)
        near = min(1.0, abs(i - tip) / 3.0)                  # (Dec 8, in game: the film's end at the point cut off flat - it thins
        return min(1.0, e * 3.0) * min(1.0, (1 - d) * 4) * near   #  away to nothing before the point; the drop hangs there)
    # (Dec 8, in game: it flickered against the blade's faces, and hung off the edge like a band) held clear of the faces, and kept
    # on the glass: from a little in from the edge out to the very edge, never past it
    for face, zf in (('a', 1.0), ('b', -1.0)):
        L.append(f'shape film{face} tex={FX}acid_film.dds color=1,1,1,1 scale=1.0 blend=alpha single=0 vscroll={-0.06:.3f} at=0,0,0')
        ACROSS = ((-1.0, 0.0), (-0.65, 0.7), (-0.3, 1.0), (-0.08, 0.7), (0.0, 0.0))   # (in on the glass .. the very edge)
        s = 0.0
        rows = []
        for i in range(n):
            x, y, nx, ny = line[i]
            if i: s += math.hypot(x - line[i - 1][0], y - line[i - 1][1])
            w = weight(i)
            rows.append([(x + nx * (c * wid * 1.6), y + ny * (c * wid * 1.6), zf * (surface_z(x + nx * (c * wid * 1.6), y + ny * (c * wid * 1.6)) + 0.06), 0.5 + 0.5 * c, s / 30.0, w * fa) for c, fa in ACROSS])
        k = 0
        for r_ in rows:
            for X, Y, Z, u, vv, al in r_:
                L.append(f'v {X:.3f} {Y:.3f} {Z:.3f} {u:.4f} {vv:.4f} 1 1 1 {al:.3f}')
        m = len(ACROSS)
        for i in range(n - 1):
            for j in range(m - 1):
                p0 = i * m + j
                L += [f't {p0} {p0 + 1} {p0 + m + 1}', f't {p0} {p0 + m + 1} {p0 + m}']
    # (Dec 8, in game: the runs sat flat at one depth and cut through the curved blade in a hard line) they lie on each face
    for face, zf in ((('a', 1.0), ('b', -1.0)) if v == 'e' else ()):   # runs: thin beads of acid sliding along the edge to the point
        L.append(f'shape runs{face} tex={FX}acid_drip.dds color=1,1,1,1 scale=1.0 blend=alpha single=0 flip=8x4 fps=14 phase=0.4 at=0,0,0')
        vi = 0
        for i in range(2, n - 2, 4 if t < 3 else 3):
            if weight(i) < 0.3: continue
            x, y, nx, ny = line[i]
            ax, ay = line[i + 1][0] - line[i - 1][0], line[i + 1][1] - line[i - 1][1]; al_ = math.hypot(ax, ay) or 1
            ax, ay = ax / al_, ay / al_
            if (i < tip): ax, ay = -ax, -ay      # (toward the point)
            ax, ay = (ax, ay) if i > tip else (-ax, -ay)
            h, w = 3.2, 0.9
            for X0, Y0, u, vv in ((0, w, 0, 0), (0, -w, 1 / 8, 0), (h, -w, 1 / 8, 1 / 4), (h, w, 0, 1 / 4)):
                X = x - nx * 0.2 + ax * X0 + nx * Y0 * 0.2; Y = y - ny * 0.2 + ay * X0 + ny * Y0 * 0.2
                L.append(f'v {X:.3f} {Y:.3f} {zf * (surface_z(X, Y) + 0.09):.3f} {u:.4f} {vv:.4f} 1 1 1 {0.9 * weight(i):.3f}')
            L += [f't {vi} {vi + 1} {vi + 2}', f't {vi} {vi + 2} {vi + 3}']
            vi += 4
    # the drop at the point: gathering on it and falling (a camera-facing card hung under the point - small, liquid)
    if t >= 1:
        x, y = line[tip][0] - 0.48, line[tip][1] - 1.52   # (the point as sharpened, tools/hyweapons.py TIPS: 1.6 further on)
        for k, (ox, ph) in enumerate([(0.0, 0.0)] + ([(1.6, 1.1)] if t == 3 else [])):
            L.append(f'shape drop{k} tex={FX}acid_drip.dds color=1,1,1,1 scale=1.0 blend=alpha billboard=2 single=0 flip=8x4 fps={13 + 2 * k} phase={ph:.2f} at={x + ox:.2f},{y - 3.2:.2f},0')
            w, h = 1.6, 3.4
            for X, Y, u, vv in ((-w, h, 0, 0), (w, h, 1 / 8, 0), (w, -h, 1 / 8, 1 / 4), (-w, -h, 0, 1 / 4)):
                L.append(f'v {X:.2f} {Y:.2f} 0 {u} {vv} 1 1 1 1')
            L += ['t 0 1 2', 't 0 2 3']
    write(L, f'sickleacid_{v}_{t}.nif')


# ---------------------------------------------------------------- the sizzle on the dead
def sizzle(kind, big=False):
    """hung on one of the dead at its feet (the art's root): burns scattered over the body between knee and shoulder, each a
    patch of boiling fizz and/or a thin wisp of smoke rising off it; the Melt's the same, thicker and lower down the body too"""
    rnd = random.Random(31 + kind * 5 + big)
    L = []
    nf = {1: 7, 2: 0, 3: 7}[kind] * (2 if big else 1)
    ns = {1: 5, 2: 8, 3: 5}[kind] * (2 if big else 1)
    nd = {1: 0, 2: 0, 3: 4}[kind] * (2 if big else 1)
    def on_body(zlo=55, zhi=135):
        a = rnd.uniform(-1.9, 1.9)                # (mostly the front and sides - what's seen)
        r = rnd.uniform(8, 13)
        return (r * math.sin(a), r * math.cos(a) * 0.7, rnd.uniform(zlo, zhi))
    for i in range(nf):
        x, y, z = on_body(30 if big else 55)
        s = rnd.uniform(4.5, 7.0)
        L.append(f'shape fz{i} tex={FX}acid_fizz.dds color=1,1,1,1 scale=1.0 blend=alpha billboard=2 single=0 flip=8x4 fps={rnd.uniform(18, 24):.1f} phase={rnd.uniform(0, 2):.2f} at={x:.1f},{y:.1f},{z:.1f}')
        for X, Y, u, vv in ((-s, s, 0, 0), (s, s, 1 / 8, 0), (s, -s, 1 / 8, 1 / 4), (-s, -s, 0, 1 / 4)):
            L.append(f'v {X:.2f} {Y:.2f} 0 {u} {vv} 1 1 1 1')
        L += ['t 0 1 2', 't 0 2 3']
    for i in range(ns):
        x, y, z = on_body(40 if big else 60)
        w, h = rnd.uniform(3.5, 5.0), rnd.uniform(14, 20)
        L.append(f'shape sm{i} tex={FX}acid_smoke.dds color=1,1,1,1 scale=1.0 blend=alpha billboard=2 single=0 flip=8x4 fps={rnd.uniform(14, 18):.1f} phase={rnd.uniform(0, 2):.2f} at={x:.1f},{y:.1f},{z + h:.1f}')
        for X, Y, u, vv in ((-w, h, 0, 0), (w, h, 1 / 8, 0), (w, -h, 1 / 8, 1 / 4), (-w, -h, 0, 1 / 4)):
            L.append(f'v {X:.2f} {Y:.2f} 0 {u} {vv} 1 1 1 1')
        L += ['t 0 1 2', 't 0 2 3']
    for i in range(nd):
        x, y, z = on_body(50 if big else 70, 120)
        w, h = 1.4, 3.0
        L.append(f'shape dr{i} tex={FX}acid_drip.dds color=1,1,1,1 scale=1.0 blend=alpha billboard=2 single=0 flip=8x4 fps={rnd.uniform(11, 15):.1f} phase={rnd.uniform(0, 2):.2f} at={x:.1f},{y:.1f},{z - h:.1f}')
        for X, Y, u, vv in ((-w, h, 0, 0), (w, h, 1 / 8, 0), (w, -h, 1 / 8, 1 / 4), (-w, -h, 0, 1 / 4)):
            L.append(f'v {X:.2f} {Y:.2f} 0 {u} {vv} 1 1 1 1')
        L += ['t 0 1 2', 't 0 2 3']
    write(L, f'acid_sizzle_{kind}{"_big" if big else ""}.nif')


if __name__ == '__main__':
    tex_film(); tex_drip()
    cyc_sheet(draw_fizz, 'acid_fizz', seed=5); cyc_sheet(draw_smoke, 'acid_smoke', F=(64, 128), seed=9)
    for v in 'def':
        for t in (1, 2, 3):
            blade(v, t)
    for k in (1, 2, 3):
        sizzle(k); sizzle(k, True)
