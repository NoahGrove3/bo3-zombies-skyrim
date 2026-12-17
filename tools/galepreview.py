"""(Noah, Dec 16, 20:01: "show me a preview of the wind magic for the touch spells") Gale Touch's wind, drawn frame by frame with the
numbers the game uses:
  left   the imbued blade - a touch of wind beside a blade: gusts run along it from guard to point and fine motes (tools/imbuefx.py 'gale',
         on the Dragon Slayer's model), calm 2 s, then a swing so they trail
  right  the palm strike - a gust rushing out of the palm 2 m (3 m at Legendary): streaks of air curling forward, dust motes kicked up,
         the struck thrown back

    python3 tools/galepreview.py <out.mp4>
"""
import math, pathlib, subprocess, sys, tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import emitpreview as ep

TMP = pathlib.Path(tempfile.gettempdir())
W = H = 560
FPS = 30
SECS = 6.0
rng = np.random.default_rng(11)
try:
    FONT = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 18)
except Exception:
    FONT = None


def streaks(layer, parts, to_px, k, stretch=0.07):
    """each gust a soft streak along its own motion, brightest at its head (the air's light added)"""
    for q in parts:
        t = q['age'] / q['life']
        a = q['alpha'] * (t / 0.2 if t < 0.2 else (1 - t) / 0.8)
        if a <= 0.01: continue
        h = q['at']; tail = h - q['v'] * stretch * (1 + 2 * q['curl'])
        x0, y0 = to_px(h[0], h[2]); x1, y1 = to_px(tail[0], tail[2])
        w = float(max(1.0, float(np.mean(q['size'])) * float(np.mean(k)) * (0.4 + 0.6 * t)))
        img = Image.new('L', (layer.shape[1], layer.shape[0]), 0)
        d = ImageDraw.Draw(img)
        n = 6
        for i in range(n):   # (a tapering stroke: thick head, thin tail)
            f0, f1 = i / n, (i + 1) / n
            d.line([(x0 + (x1 - x0) * f0, y0 + (y1 - y0) * f0), (x0 + (x1 - x0) * f1, y0 + (y1 - y0) * f1)],
                   fill=int(255 * a * (1 - f0) ** 1.4), width=max(1, int(w * (1 - 0.7 * f0))))
        img = img.filter(ImageFilter.GaussianBlur(max(0.6, w * 0.35)))
        layer += np.asarray(img, np.float32)[..., None] / 255 * np.array(q['col'])


def motes(layer, parts, to_px, k):
    for q in parts:
        t = q['age'] / q['life']
        a = q['alpha'] * (1 if t < 0.6 else (1 - t) / 0.4)
        x, y = to_px(q['at'][0], q['at'][2])
        r = max(0.8, q['size'] * k * (1 - 0.5 * t))
        xi, yi = int(x), int(y)
        R = int(r * 3) + 2
        ya, yb, xa, xb = max(0, yi - R), min(layer.shape[0], yi + R), max(0, xi - R), min(layer.shape[1], xi + R)
        if yb <= ya or xb <= xa: continue
        yy, xx = np.mgrid[ya:yb, xa:xb]
        g = np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / (2 * r * r)) * a
        layer[ya:yb, xa:xb] += g[..., None] * np.array(q['col'])


def step(parts, dt, drag=1.5, lift=0.0, swirl=0.0):
    for q in parts:
        q['age'] += dt
        ph = q['seed'] + q['age'] * 4.0
        if swirl: q['v'][0] += math.sin(ph) * swirl * dt; q['v'][2] += math.cos(ph) * swirl * dt * q['curl']
        q['v'][2] += lift * dt
        q['v'] *= math.exp(-drag * dt)
        q['at'] = q['at'] + q['v'] * dt
    return [q for q in parts if q['age'] < q['life']]


def blade_panel():
    base, to_px, k = ep.render(TMP / 'dragonslayer_outline.npz', ROOT / 'assets/fx/Textures/CurseOfAlduin/blank_black.png', W) \
        if (ROOT / 'assets/fx/Textures/CurseOfAlduin/blank_black.png').exists() else ep.render(TMP / 'dragonslayer_outline.npz', make_black(), W)
    parts = ep.tt.load(TMP / 'dragonslayer_outline.npz')
    A = np.concatenate([p['V'][np.unique(p['F'])] for p in parts])
    y0, y1 = A[:, 1].min(), A[:, 1].max()   # (the model stands up the picture: +Y along the blade)
    L = y1 - y0
    pivot = to_px(0.0, 0.0)
    fill = tuple(int(c) for c in (np.clip(base[3, 3], 0, 1) * 255))
    gusts, dots = [], []
    owe = [0.0, 0.0]
    frames = []
    dt = 1 / FPS
    for fi in range(int(SECS * FPS)):
        t = fi * dt
        sw = min(1.0, max(0.0, (t - 3.0) / 0.35)); sw2 = min(1.0, max(0.0, (t - 3.6) / 0.35))
        ang = math.radians(-55) * (math.sin(sw * math.pi / 2) - math.sin(sw2 * math.pi / 2))
        swing = 3.0 < t < 4.0
        ca, sa = math.cos(ang), math.sin(ang)
        rot = lambda p: np.array([p[0] * ca - p[2] * sa, p[1], p[0] * sa + p[2] * ca])
        # (imbuefx 'gale': mist gusts 22/s, life 0.45, fast along; motes 14/s) along the blade from 22% to its point
        for si, rate in enumerate((22, 14)):
            owe[si] += rate * (1.6 if swing else 1.0) * dt
            while owe[si] >= 1:
                owe[si] -= 1
                along = y0 + L * rng.uniform(0.22, 1.0)
                at = rot(np.array([rng.uniform(-1.2, 1.2), 0.0, along]))
                tipdir = rot(np.array([0.0, 0.0, 1.0]))
                if si == 0:
                    v = tipdir * rng.uniform(26, 42) + np.array([rng.uniform(-6, 6), 0, rng.uniform(-4, 4)])
                    gusts.append(dict(at=at, v=v, age=0.0, life=rng.uniform(0.33, 0.57), size=rng.uniform(1.4, 2.4), alpha=0.9,
                                      col=(0.86, 0.92, 1.0), seed=rng.uniform(0, 100), curl=rng.uniform(0.3, 1.0)))
                else:
                    a = rng.uniform(0, 6.283)
                    v = tipdir * rng.uniform(22, 46) + np.array([math.cos(a) * 8, 0, math.sin(a) * 8])
                    dots.append(dict(at=at, v=v, age=0.0, life=rng.uniform(0.28, 0.52), size=rng.uniform(0.25, 0.42), alpha=0.85,
                                     col=(0.95, 0.98, 1.0), seed=rng.uniform(0, 100), curl=0.0))
        gusts = step(gusts, dt, drag=1.2, swirl=40.0); dots = step(dots, dt, drag=1.0, lift=2.0)
        frame = np.asarray(Image.fromarray((np.clip(base, 0, 1) * 255).astype(np.uint8)).rotate(math.degrees(ang), resample=Image.BICUBIC, center=pivot, fillcolor=fill), np.float32) / 255
        to_xz = lambda x, z: to_px(x, z)
        glow = np.zeros_like(frame)
        streaks(glow, gusts, to_xz, k, 0.16)
        motes(glow, dots, to_xz, k)
        frames.append(label(np.clip(frame + glow * 0.9, 0, 1), 'Imbued blade (Gale Touch in the other hand)' + ('  -  swing' if swing else '')))
    return frames


def make_black():
    p = TMP / 'black_glow.png'
    Image.new('RGB', (8, 8), (0, 0, 0)).save(p)
    return p


def palm_panel():
    """a side view at chest height: the palm at the left, one of the dead 2 m out; the strike at 1.0 s and again at 3.5 s (Legendary 3 m)"""
    bgtop, bgbot = np.array([0.20, 0.23, 0.28]), np.array([0.09, 0.10, 0.12])
    ys = np.linspace(0, 1, H)[:, None, None]
    bg = (bgtop * (1 - ys) + bgbot * ys) * np.ones((H, W, 3))
    bg[int(H * 0.78):] = np.array([0.13, 0.14, 0.11])   # (the ground)
    k = W / 420.0   # (420 units across: about 6 m)
    to_px = lambda x, z: (40 + x * k, H * 0.78 - z * k)
    gusts, dots, ring = [], [], []
    zx, zv = 200.0, 0.0
    frames = []
    dt = 1 / FPS
    strikes = [(1.0, 200.0, 0), (3.5, 300.0, 3)]
    for fi in range(int(SECS * FPS)):
        t = fi * dt
        for (ts, reach, tier) in strikes:
            if abs(t - ts) < dt / 2:   # the strike: a burst of gusts out of the palm in a cone, dust kicked up along the ground
                for _ in range(40 + 12 * tier):
                    a = rng.normal(0, 0.22)
                    sp = rng.uniform(reach * 1.6, reach * 2.4)
                    gusts.append(dict(at=np.array([20.0, 0, 110.0 + rng.uniform(-10, 10)]), v=np.array([math.cos(a) * sp, 0, math.sin(a) * sp]),
                                      age=0.0, life=rng.uniform(0.35, 0.6), size=rng.uniform(1.6, 3.2), alpha=0.5, col=(0.88, 0.93, 1.0),
                                      seed=rng.uniform(0, 100), curl=rng.uniform(0.2, 1.0)))
                for _ in range(60 + 20 * tier):
                    x = rng.uniform(40, reach)
                    dots.append(dict(at=np.array([x, 0, rng.uniform(0, 8)]), v=np.array([rng.uniform(40, 160), 0, rng.uniform(20, 90)]),
                                     age=-((x - 40) / (reach * 2.6)), life=rng.uniform(0.5, 0.9), size=rng.uniform(0.6, 1.1), alpha=0.6,
                                     col=(0.75, 0.72, 0.62), seed=rng.uniform(0, 100), curl=0.0))
                ring.append(dict(age=0.0, reach=reach))
                if zx < reach + 40: zv = 420.0 * (2.0 if tier >= 3 else 1.0)
        gusts = step(gusts, dt, drag=1.4, swirl=90.0)
        live = [q for q in dots if q['age'] >= 0]
        for q in dots:
            if q['age'] < 0: q['age'] += dt
        step(live, dt, drag=2.0, lift=-160.0)
        dots = [q for q in dots if q['age'] < q['life']]
        zx += zv * dt; zv *= math.exp(-4.0 * dt)
        if zx > 330 and zv < 30: zx -= 60 * dt   # (it walks back in)
        frame = bg.copy()
        img = Image.fromarray((np.clip(frame, 0, 1) * 255).astype(np.uint8))
        d = ImageDraw.Draw(img)
        # the hand at the left (a dark gauntlet, palm out) and the dead one standing
        hx, hy = to_px(10, 110)
        d.polygon([(hx - 30, hy - 14), (hx + 6, hy - 20), (hx + 16, hy - 8), (hx + 16, hy + 10), (hx + 4, hy + 18), (hx - 30, hy + 12)], fill=(46, 42, 38))
        zxp, zg = to_px(zx, 0)
        d.ellipse([zxp - 11, zg - 170, zxp + 11, zg - 146], fill=(58, 60, 52))
        d.rounded_rectangle([zxp - 16, zg - 146, zxp + 16, zg - 70], radius=8, fill=(52, 54, 46))
        d.rectangle([zxp - 13, zg - 70, zxp - 3, zg], fill=(48, 50, 42)); d.rectangle([zxp + 3, zg - 70, zxp + 13, zg], fill=(48, 50, 42))
        frame = np.asarray(img, np.float32) / 255
        glow = np.zeros_like(frame)
        for r in ring:   # a thin ripple along the ground where the gust passes
            r['age'] += dt
            x = 40 + r['reach'] * min(1.0, r['age'] / 0.35)
            a = max(0.0, 1 - r['age'] / 0.6)
            xp, yp = to_px(x, 2)
            yy, xx = np.mgrid[0:H, 0:W]
            glow += (np.exp(-((xx - xp) ** 2) / (2 * 6 ** 2) - ((yy - yp) ** 2) / (2 * 3 ** 2)) * 0.5 * a)[..., None] * np.array([0.85, 0.9, 1.0])
        ring = [r for r in ring if r['age'] < 0.6]
        streaks(glow, gusts, to_px, k, 0.11)
        motes(glow, [q for q in dots if q['age'] >= 0], to_px, k)
        tag = 'Palm strike, Base (2 m)' if t < 3.0 else 'Palm strike, Legendary (3 m, thrown twice as far)'
        frames.append(label(np.clip(frame + glow, 0, 1), tag))
    return frames


def label(arr, text):
    im = Image.fromarray((arr * 255).astype(np.uint8))
    ImageDraw.Draw(im).text((14, 10), text, fill=(235, 225, 205), font=FONT)
    return np.asarray(im)


def main(out):
    a, b = blade_panel(), palm_panel()
    work = ROOT / 'build' / 'galepreview'; work.mkdir(parents=True, exist_ok=True)
    for f in work.glob('*.jpg'): f.unlink()
    for i, (x, y) in enumerate(zip(a, b)):
        h = min(x.shape[0], y.shape[0])
        Image.fromarray(np.concatenate([x[:h], y[:h]], 1)).save(work / f'{i:04d}.jpg', quality=92)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', str(work / '%04d.jpg'), '-c:v', 'libx264', '-preset', 'veryfast',
                    '-pix_fmt', 'yuv420p', '-crf', '20', '-vf', 'scale=trunc(iw/2)*2:trunc(ih/2)*2', str(out)], check=True)
    print(out)


if __name__ == '__main__':
    main(sys.argv[1])
