"""(Noah, Dec 16, 22:53-23:05: "remake the echo alter free animation to something that matches its new look" - his picks: from his four
pictures (references/eleven2/altar_free_1..4), light only on the approved 4K altar, all new, about 10 s, the freed idle the runes glowing a
steady blue and breathing; "before the echo alter is freed make the color of the echo alter dark green to make it look cursed") the
freeing as the game would play it, drawn on the altar's own model and textures (tools/altarpreview.py's renderer), at night:

   0 - 3 s   cursed: the runes and cracks a sickly dark green, green mist creeping low round the platform (picture 1)
   3 - 6 s   awakening: from the base up to the heart the green gives way to deep blue - the platform's runes first, the heart stone
             last; the green breaks into fine embers that drift off and fade (picture 2)
   6 - 8 s   the freeing: the heart blazes blue through every rune and crack, a thin ring of blue light rolls out over the ground,
             fine blue sparks and motes lift into the night, the last green wisps torn upward and gone (picture 3)
   8 - 10 s  freed: calm, the runes a steady deep blue breathing slowly, a few blue motes drifting up (picture 4) - its idle from then on

    python3 tools/altarfreepreview.py <out.mp4>"""
import math, pathlib, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import altarpreview as AP

FPS, SECS = 24, 12.0
W, H = 1280, 800
GREEN = np.array([0.22, 0.95, 0.30])
BLUE = np.array([0.20, 0.52, 1.00])
rng = np.random.default_rng(31)


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def colours(t):
    """(platform colour, its strength), (heart colour, its strength) at time t - the climb from the base to the heart"""
    kp = smooth(3.0, 4.6, t)                     # the platform's runes turn first
    kh = smooth(4.4, 6.0, t)                     # then the heart stone
    flick = 1.0 + 0.12 * math.sin(t * 9.0) * (1 - kp)   # (the curse's light flickers)
    blaze = math.exp(-((t - 6.6) / 0.7) ** 2) * 2.2     # the freeing
    breathe = 0.85 + 0.25 * (0.5 - 0.5 * math.cos(2 * math.pi * max(0.0, t - 8.0) / 4.0)) if t > 8 else 1.0
    cp = GREEN * (1 - kp) + BLUE * kp; ch = GREEN * (1 - kh) + BLUE * kh
    sp = (1.0 * flick * (1 - kp) + 1.4 * kp) * (breathe if t > 8 else 1.0) + blaze * 0.6
    sh = (1.2 * flick * (1 - kh) + 1.8 * kh) * (breathe if t > 8 else 1.0) + blaze
    return (cp, sp), (ch, sh)


def shade_night(cam, G, emit, bg):
    Z, alb, nrm, spec, glow, mat = G
    L = np.array([0.35, -0.5, 0.8], np.float32); L /= np.linalg.norm(L)
    moon = np.array([0.30, 0.36, 0.48])
    sky = np.array([0.08, 0.10, 0.15])
    nd = np.clip((nrm * L).sum(-1), 0, 1)[..., None]
    col = alb * (moon * nd + sky)
    em = np.zeros_like(col)
    for mi, (c, m) in emit.items():
        k = mat == mi
        lum = glow[k].max(-1, keepdims=True)   # (the glow map's own strength; its colour set by the game, as here)
        em[k] = lum * np.array(c) * m
    # the runes light the stone round them a little (a soft spill, not a haze)
    spill = np.asarray(Image.fromarray((np.clip(em, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(6)), np.float32) / 255
    col = col + em + spill * alb * 1.5
    bl = np.asarray(Image.fromarray((np.clip(em, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(H / 110)), np.float32) / 255
    col = col + bl * 0.45
    return np.where(np.isinf(Z)[..., None], bg, col)


class Parts:
    def __init__(self): self.p = []
    def add(self, **k): self.p.append(dict(age=0.0, **k))
    def step(self, dt):
        for q in self.p:
            q['age'] += dt
            q['v'] = q['v'] * math.exp(-q.get('drag', 0.5) * dt) + np.array([0, 0, q.get('lift', 0.0)]) * dt
            q['v'][:2] += np.array([math.sin(q['seed'] + q['age'] * 2.1), math.cos(q['seed'] * 1.3 + q['age'] * 1.7)]) * q.get('wander', 0.0) * dt
            q['at'] = q['at'] + q['v'] * dt
        self.p = [q for q in self.p if q['age'] < q['life']]


def draw(img, cam, parts, Z):
    """each particle a fine soft point (a mote, an ember, a spark) - or a short streak along its motion - hidden behind the altar"""
    lay = np.zeros((H, W, 3), np.float32)
    for q in parts:
        t = q['age'] / q['life']
        a = q['a'] * min(1.0, t / 0.15) * (1 - t) ** 1.2
        if a < 0.01: continue
        P = cam.proj(np.array([q['at']], np.float32))[0]
        if P[2] < 1: continue
        x, y = P[0], P[1]
        if not (0 <= x < W and 0 <= y < H): continue
        if Z[int(y), int(x)] < P[2] - 8: continue
        r = max(0.7, q['size'] * cam.k / P[2])
        R = int(r * 3) + 2
        ya, yb, xa, xb = max(0, int(y) - R), min(H, int(y) + R), max(0, int(x) - R), min(W, int(x) + R)
        yy, xx = np.mgrid[ya:yb, xa:xb]
        lay[ya:yb, xa:xb] += (np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / (2 * r * r)) * a)[..., None] * np.array(q['col'])
    return img + lay


def mist(img, cam, t, Z):
    """the curse's green mist creeping low round the platform (fades out through the awakening)"""
    k = 1 - smooth(4.0, 7.0, t)
    if k <= 0.01: return img
    lay = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(lay)
    r2 = np.random.default_rng(7)
    for i in range(70):
        ang = r2.uniform(0, 2 * math.pi) + t * r2.uniform(0.03, 0.08) * (1 if i % 2 else -1)
        rad = r2.uniform(170, 360)
        p = np.array([[math.cos(ang) * rad, math.sin(ang) * rad, 48 + r2.uniform(0, 22)]], np.float32)
        P = cam.proj(p)[0]
        if P[2] < 1: continue
        s = r2.uniform(35, 70) * cam.k / P[2]
        d.ellipse([P[0] - s, P[1] - s * 0.28, P[0] + s, P[1] + s * 0.28], fill=int(22 * k))
    m = np.asarray(lay.filter(ImageFilter.GaussianBlur(18)), np.float32)[..., None] / 255
    return img + m * np.array([0.25, 0.75, 0.32])


def main(out):
    tmp = ROOT / 'build' / 'altarpreview'; tmp.mkdir(parents=True, exist_ok=True)
    AP.WORK_OBJ['shrine'] = tmp / 'shrine.obj'; AP.WORK_OBJ['stone'] = tmp / 'stone.obj'; AP.WORK_OBJ['stone_old'] = tmp / 'stone_old.obj'
    for k, n in (('shrine', 'shrine.nif'), ('stone', 'heartstone.nif')):
        subprocess.run([str(AP.TOOLS / 'nifobj'), str(AP.MESH / n), str(AP.WORK_OBJ[k])], check=True, capture_output=True)
    meshes, texs = AP.scene(False)
    meshes = meshes[:2]   # (no ground disc: its edge read as a plate)
    cam = AP.Cam((330, -480, 250), (0, 0, 135), 48, W, H)
    G = AP.gbuffer(cam, meshes, texs)
    Z = G[0]
    yy = np.linspace(0, 1, H)[:, None, None]
    bg = np.broadcast_to(np.array([0.025, 0.03, 0.06]) * (1 - yy) + np.array([0.05, 0.055, 0.07]) * yy, (H, W, 3)).copy()
    fr = ROOT / 'build' / 'altarfree'; fr.mkdir(parents=True, exist_ok=True)
    for f in fr.glob('*.jpg'): f.unlink()
    P = Parts()
    dt = 1 / FPS
    ring_t = None
    for i in range(int(SECS * FPS)):
        t = i * dt
        (cp, sp), (ch, sh) = colours(t)
        # the particles: green embers breaking off through the awakening; at the freeing a burst of blue sparks and motes lifting and
        # the last green wisps torn up; after it a few blue motes drifting up from the heart
        if 3.0 < t < 6.2:
            for _ in range(3):
                a = rng.uniform(0, 2 * math.pi); r = rng.uniform(80, 300)
                P.add(at=np.array([math.cos(a) * r, math.sin(a) * r, rng.uniform(60, 220)]), v=np.array([0, 0, rng.uniform(20, 60)]), life=rng.uniform(1.2, 2.2),
                      size=rng.uniform(1.0, 1.8), a=0.9, col=GREEN * 1.2, lift=10, wander=40, drag=0.3, seed=rng.uniform(0, 9))
        if 6.3 < t < 6.3 + dt * 1.5:
            ring_t = t
            for _ in range(220):
                a = rng.uniform(0, 2 * math.pi); el = rng.uniform(0.2, 1.3); sp_ = rng.uniform(120, 420)
                P.add(at=np.array([0, 0, 180.0]) + rng.normal(0, 25, 3), v=np.array([math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el)]) * sp_,
                      life=rng.uniform(1.0, 2.4), size=rng.uniform(0.9, 1.6), a=1.0, col=BLUE * 1.3 + 0.15, lift=-30, drag=1.4, wander=20, seed=rng.uniform(0, 9))
            for _ in range(40):
                a = rng.uniform(0, 2 * math.pi); r = rng.uniform(100, 400)
                P.add(at=np.array([math.cos(a) * r, math.sin(a) * r, 60.0]), v=np.array([0, 0, rng.uniform(300, 520)]), life=rng.uniform(0.6, 1.0),
                      size=rng.uniform(2.0, 3.0), a=0.5, col=GREEN, lift=0, drag=0.4, wander=60, seed=rng.uniform(0, 9))
        if t > 6.8 and rng.random() < (0.9 if t < 8.5 else 0.35):
            a = rng.uniform(0, 2 * math.pi); r = rng.uniform(0, 160)
            P.add(at=np.array([math.cos(a) * r, math.sin(a) * r, rng.uniform(120, 240)]), v=np.array([0, 0, rng.uniform(25, 55)]), life=rng.uniform(2.5, 4.0),
                  size=rng.uniform(0.8, 1.3), a=0.8, col=BLUE * 1.2 + 0.1, lift=4, wander=25, drag=0.2, seed=rng.uniform(0, 9))
        P.step(dt)
        img = shade_night(cam, G, {0: (cp, sp), 1: (ch, sh)}, bg)
        img = mist(img, cam, t, Z)
        img = draw(img, cam, P.p, Z)
        if ring_t is not None and t - ring_t < 1.4:   # the ring of blue light rolling out over the ground: a thin line, fading
            k = (t - ring_t) / 1.4
            R = 120 + 520 * (1 - (1 - k) ** 2)
            pts = np.array([[math.cos(a) * R, math.sin(a) * R, 44.0] for a in np.linspace(0, 2 * math.pi, 180)], np.float32)
            S = cam.proj(pts)
            lay = Image.new('L', (W, H), 0)
            ImageDraw.Draw(lay).line([(s[0], s[1]) for s in S if s[2] > 1], fill=int(255 * (1 - k) ** 1.5), width=3)
            l = np.asarray(lay.filter(ImageFilter.GaussianBlur(2.5)), np.float32)[..., None] / 255
            img = img + l * BLUE * 1.6
        img = np.clip(img / (1 + 0.12 * img), 0, 1) ** (1 / 1.05)
        im = Image.fromarray((img * 255).astype(np.uint8))
        lab = 'cursed' if t < 3 else 'awakening' if t < 6.2 else 'freed!' if t < 8 else 'freed idle'
        ImageDraw.Draw(im).text((16, 12), f'{t:4.1f} s  -  {lab}', fill=(230, 225, 210))
        im.save(fr / f'{i:04d}.jpg', quality=92)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', str(fr / '%04d.jpg'), '-c:v', 'libx264', '-preset', 'veryfast',
                    '-pix_fmt', 'yuv420p', '-crf', '19', str(out)], check=True)
    print(out)


if __name__ == '__main__':
    main(sys.argv[1])
