"""(Noah, Dec 16, 22:53-23:22) the Echo Altar's freeing, as the game would play it, on his approved altar with his new heart stone and his
six floating rune stones (tools/altarstones.py, from references/eleven2/altar_heartstone.png and altar_runestone_1..6.png), at night.
His words: "make the new freeing preview higher quality and make the floating stones rotate faster during the animation the speed up and
slow down to the idle should be smooth. the color change needs to look smoother with smaller higher quality particles and visual effects
so it feels magical."

   0 - 3.2 s  cursed: every rune and crack a sickly dark green, flickering faintly; fine green motes drifting low round the platform; the
              six stones turning slowly over their columns
   3.2 - 6.2  awakening: a soft front of light climbs the altar from the ground to the stones - behind it the green has become deep
              blue; tiny green embers lift off the runes it passes and fade; the stones' turning eases faster and faster
   5.0 - 6.4  fine blue motes stream from the six stones, spiralling into the heart stone
   6.4 - 8    the freeing: the heart flares, a burst of fine blue sparks, a thin ring of light with sparkles riding it rolls out over the
              ground; the stones at their fastest, then easing back
   8 - 12     freed: the runes a steady deep blue breathing slowly, a few blue motes rising, the stones back to their slow idle turn

The light is drawn from each model's own glow map (greyscale) times the altar's colour - as the game will set it.
    python3 tools/altarfreepreview.py <out.mp4> [--frame <seconds>]"""
import math, os, pathlib, subprocess, sys
import numpy as np
import cv2
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import altarpreview as AP
import altarsound as SND

FPS, SECS = 30, 14.0
W, H = 1920, 1080
SS = 1.5                                        # supersampled, then filtered down
RW, RH = int(W * SS), int(H * SS)
GREEN = np.array([0.16, 0.80, 0.26], np.float32)
BLUE = np.array([0.10, 0.36, 1.00], np.float32)
STONES = ROOT / 'build' / 'altarstones'
HEART_BASE = 112.0                              # (floating: 150 tall, its foot ~28 over the platform's middle)
HEART_IDLE, HEART_PEAK = 5.0, 150.0
COLS = [(194, 0, 204.6), (96.5, -168, 231.6), (-96.6, -167.5, 282.0), (-193.4, 0, 231.6), (-96.6, 167.5, 282.0), (97.6, 168, 282.0)]
IDLE = [6, 7, 8, 9, 10, 11]                     # deg/s, as sheets/dressing.json spins them
PEAK = 240.0                                    # deg/s at the freeing
T0 = 3.2                                        # the awakening begins (the freeing sound starts)
# (Noah, Dec 17: "the audio to match the visuals") the glow pulses with the idle loops, the flare lands on the freeing sound's burst
CURSED, FREED, FREEING = SND.Env('cursed', loop=True), SND.Env('freed', loop=True), SND.Env('freeing')
BURST = T0 + FREEING.attack
FREED_T = BURST + 1.6                           # the freed loop fades in


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def spin_boost(t):
    """0 at idle, 1 at the peak: eased up through the awakening, held a moment at the freeing, eased back down"""
    return float(ss(T0, BURST - 0.1, t) * (1 - ss(BURST + 0.4, BURST + 4.0, t)))


def stone_angles():
    n = int(SECS * FPS) + 1
    ang = np.zeros((n, 7)); a = np.array([20.0, 75, 140, 200, 260, 320, 0.0])
    idle = np.array(IDLE + [HEART_IDLE], float); peak = np.array([PEAK] * 6 + [HEART_PEAK])
    for i in range(n):
        t = i / FPS
        ang[i] = a
        a = a + (idle + (peak - idle) * spin_boost(t)) / FPS
    return ang


def load_tex(name):
    d = np.asarray(Image.open(STONES / f'{name}_d.png').convert('RGBA'))
    n = np.asarray(Image.open(STONES / f'{name}_n.png').convert('RGBA'))
    g = np.asarray(Image.open(STONES / f'{name}_g.png').convert('RGB'))
    return d, n, g


_RS = {}


def stone_mesh(i, ang, t):
    if i not in _RS: _RS[i] = AP.read_obj(STONES / f'runestone{i + 1}.obj')
    V, T, F = _RS[i]
    x, y, z = COLS[i]
    a = math.radians(ang)
    R = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]], np.float32)
    bob = 2.2 * math.sin(t * 1.1 + i * 1.7)
    V = V @ R.T + np.array([x, y, z + 6 + bob], np.float32)
    F = [(f'rs{i}_side' if m.endswith('_side') else f'rs{i}', a_, b_, c_) for m, a_, b_, c_ in F]
    return (V, T, F, 2 + i)


_HS = None


def heart_mesh(ang, t):
    global _HS
    if _HS is None: _HS = AP.read_obj(STONES / 'heartstone.obj')
    V, T, F = _HS
    a = math.radians(ang)
    R = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]], np.float32)
    V = V @ R.T + np.array([0, 0, HEART_BASE + 3.0 * math.sin(t * 0.8)], np.float32)
    return (V, T, [('heart_side' if m.endswith('_side') else 'heart', a_, b_, c_) for m, a_, b_, c_ in F], 1)


def world_pos(cam, Z):
    ys, xs = np.mgrid[0:Z.shape[0], 0:Z.shape[1]].astype(np.float32)
    q = np.stack([(xs - cam.W / 2) / cam.k, -(ys - cam.H / 2) / cam.k, np.ones_like(xs)], -1) * np.where(np.isinf(Z), 0, Z)[..., None]
    return (cam.e + q @ cam.R).astype(np.float32)


class Scene:
    def __init__(self):
        tmp = ROOT / 'build' / 'altarpreview'; tmp.mkdir(parents=True, exist_ok=True)
        AP.WORK_OBJ['shrine'] = tmp / 'shrine.obj'
        if not AP.WORK_OBJ['shrine'].exists():
            subprocess.run([str(AP.TOOLS / 'nifobj'), str(AP.MESH / 'shrine.nif'), str(AP.WORK_OBJ['shrine'])], check=True, capture_output=True)
        sV, sT, sF = AP.read_obj(AP.WORK_OBJ['shrine'])
        pl = 'textures\\CurseOfAlduin\\shrine\\altar_platform_d.dds'
        pi = 'textures\\CurseOfAlduin\\shrine\\altar_pillars_d.dds'
        self.texs = {pl: (AP.tex_new('altar_platform_d'), AP.tex_new('altar_platform_n'), AP.tex_new('altar_platform_g')),
                     pi: (AP.tex_new('altar_pillars_d'), AP.tex_new('altar_pillars_n'), None),
                     'heart': load_tex('heartstone'), 'heart_side': load_tex('heartstone_side')}
        for i in range(6): self.texs[f'rs{i}'], self.texs[f'rs{i}_side'] = load_tex(f'runestone{i + 1}'), load_tex(f'runestone{i + 1}_side')
        self.cam = AP.Cam((120, -560, 250), (0, 0, 180), 44, RW, RH)
        self.G = AP.gbuffer(self.cam, [(sV, sT, sF, 0)], self.texs)
        self.P = world_pos(self.cam, self.G[0])
        yy = np.linspace(0, 1, RH)[:, None, None]
        self.bg = (np.array([0.012, 0.016, 0.034]) * (1 - yy) + np.array([0.030, 0.034, 0.046]) * yy).astype(np.float32) * np.ones((1, RW, 1), np.float32)
        G, P = frame_G(self, stone_angles()[0], 0.0)
        k = (G[4].max(-1) > 0.45) & ~np.isinf(G[0])
        self.glowpts = P[k][::7]


EMPTY = (np.zeros((0, 3), np.float32), np.zeros((0, 2), np.float32), [], 0)


def frame_G(S, angs, t):
    meshes = [heart_mesh(angs[6], t)] + [stone_mesh(i, angs[i], t) for i in range(6)]
    Gs = AP.gbuffer(S.cam, [EMPTY] + meshes, S.texs)
    fr = Gs[0] < S.G[0]
    G = [np.where(fr[..., None] if a.ndim == 3 else fr, b, a) for a, b in zip(S.G, Gs)]
    P = np.where(fr[..., None], world_pos(S.cam, Gs[0]), S.P)
    return G, P


def light(t, P, mat):
    """per pixel: the altar's colour and strength - a soft front climbing from the ground to the stones"""
    h = np.clip((P[..., 2] - 40) / 260, 0, 1)
    d = h * 1.9 + np.where(mat >= 2, 0.10 * (mat - 2), 0.0)      # (the stones wake one after another round the ring)
    x = t - T0 - d
    k = ss(0.0, 1.1, x)[..., None]
    col = GREEN * (1 - k) + BLUE * k
    flick = 0.78 + 0.44 * CURSED(t)                                  # (the cursed glow swells and ebbs with its hum)
    base = 1.0 * flick * (1 - k[..., 0]) + 1.55 * k[..., 0]
    front = np.exp(-((x - 0.5) / 0.22) ** 2) * 1.1                # the shimmer at the front of the change
    blaze = (ss(BURST - 0.12, BURST, t) * math.exp(-max(0.0, t - BURST) / 0.9)) * 1.6
    breathe = 1.0 + ((0.72 + 0.5 * FREED(t - FREED_T)) - 1.0) * ss(FREED_T, FREED_T + 1.5, t) if t > FREED_T else 1.0   # (the freed glow breathes with its hum)
    s = (base + front) * breathe + blaze * (0.5 + 0.5 * (mat == 1))
    whiten = front[..., None] * 0.35
    return col * (1 - whiten) + whiten, s


def shade(S, G, P, t):
    Z, alb, nrm, spec, glow, mat = G
    L = np.array([0.35, -0.5, 0.8], np.float32); L /= np.linalg.norm(L)
    moon = np.array([0.50, 0.56, 0.70], np.float32); sky = np.array([0.045, 0.055, 0.085], np.float32)
    nd = np.clip((nrm * L).sum(-1), 0, 1)[..., None]
    col = alb * (moon * nd + sky * (0.6 + 0.4 * nrm[..., 2:3]))
    c, s = light(t, P, mat)
    em = ((glow.max(-1) * s)[..., None] * c).astype(np.float32)
    em[np.isinf(Z)] = 0
    spill = cv2.GaussianBlur(em, (0, 0), 5 * SS)                  # the runes light the stone round them a little
    col = col + em + spill * alb * 2.2
    col = col + cv2.GaussianBlur(em, (0, 0), 14 * SS) * 0.35 + cv2.GaussianBlur(em, (0, 0), 3 * SS) * 0.25
    return np.where(np.isinf(Z)[..., None], S.bg, col).astype(np.float32)


def simulate(S):
    """the particles, simulated once for every frame (then drawn per frame)"""
    rng = np.random.default_rng(1216)
    parts, frames = [], []
    dt = 1 / FPS
    def add(p, v, life, size, col, lift=0.0, drag=0.4, wander=0.0, swirl=None):
        parts.append(dict(p=np.array(p, np.float32), v=np.array(v, np.float32), age=0.0, life=life, size=size, col=np.array(col, np.float32),
                          lift=lift, drag=drag, wander=wander, seed=rng.uniform(0, 9), swirl=swirl))
    heart = np.array([0, 0, HEART_BASE + 75], np.float32)
    for i in range(int(SECS * FPS)):
        t = i * dt
        k = 1 - ss(4.0, 6.5, t)                     # cursed: fine green motes drifting low round the platform
        for _ in range(rng.poisson(5 * k)):
            a = rng.uniform(0, 2 * math.pi); r = rng.uniform(150, 380)
            add((math.cos(a) * r, math.sin(a) * r, rng.uniform(40, 70)), (rng.normal(0, 6), rng.normal(0, 6), rng.uniform(2, 8)), rng.uniform(2.5, 4.5),
                0.45, GREEN * 0.5, lift=1, wander=8, drag=0.2)
        if T0 < t < BURST:                            # tiny green embers lifting off the runes as the front passes them
            for _ in range(rng.poisson(40)):
                p = S.glowpts[rng.integers(len(S.glowpts))]
                h = np.clip((p[2] - 40) / 260, 0, 1) * 1.9
                if abs((t - T0 - h) - 0.45) > 0.35: continue
                add(p + rng.normal(0, 1.5, 3), (rng.normal(0, 8), rng.normal(0, 8), rng.uniform(18, 40)), rng.uniform(0.9, 1.8), 0.4,
                    GREEN * 1.6, lift=12, wander=30, drag=0.6)
                if rng.random() < 0.5:
                    add(p + rng.normal(0, 1.5, 3), (rng.normal(0, 14), rng.normal(0, 14), rng.uniform(10, 30)), rng.uniform(0.5, 1.0), 0.32,
                        BLUE * 1.8 + 0.25, lift=4, wander=20, drag=1.0)
        if BURST - 1.5 < t < BURST - 0.05:                           # the six stones pour fine blue motes spiralling into the heart
            rate = 8 * ss(BURST - 1.5, BURST - 0.9, t)
            for j in range(6):
                x, y, z = COLS[j]
                for _ in range(rng.poisson(rate)):
                    add((x + rng.normal(0, 5), y + rng.normal(0, 5), z + 30 + rng.normal(0, 6)), (0, 0, 0), rng.uniform(0.9, 1.3), 0.38,
                        BLUE * 1.7 + 0.2, drag=0, swirl=(heart, rng.uniform(0.8, 1.1)))
        if abs(t - BURST) < dt / 2:                  # the freeing: a burst of fine sparks, a ring of sparkles riding out over the ground
            for _ in range(520):
                a = rng.uniform(0, 2 * math.pi); el = rng.uniform(-0.2, 1.35); sp = rng.uniform(110, 380)
                add(heart + rng.normal(0, 18, 3), (math.cos(a) * math.cos(el) * sp, math.sin(a) * math.cos(el) * sp, math.sin(el) * sp),
                    rng.uniform(0.8, 2.2), 0.4, BLUE * 1.9 + 0.3, lift=-60, drag=1.7, wander=25)
            for _ in range(700):
                a = rng.uniform(0, 2 * math.pi); sp = rng.uniform(330, 380)
                add((math.cos(a) * 150, math.sin(a) * 150, 44 + rng.uniform(0, 6)), (math.cos(a) * sp, math.sin(a) * sp, rng.uniform(0, 30)),
                    rng.uniform(0.9, 1.4), 0.35, BLUE * 1.6 + 0.2, lift=-10, drag=0.9, wander=10)
        if t > BURST + 0.35:                                 # freed: a few blue motes rising slowly off the runes
            for _ in range(rng.poisson(2.5 if t > 8.5 else 6)):
                p = S.glowpts[rng.integers(len(S.glowpts))]
                add(p + rng.normal(0, 2, 3), (rng.normal(0, 4), rng.normal(0, 4), rng.uniform(10, 22)), rng.uniform(2.5, 4.0), 0.38,
                    BLUE * 1.3 + 0.1, lift=2, wander=10, drag=0.2)
        for q in parts:
            q['prev'] = q['p'].copy()
            q['age'] += dt
            if q['swirl'] is not None:
                c, sp = q['swirl']
                d = c - q['p']; dist = float(np.linalg.norm(d)) + 1e-3
                tang = np.cross(d / dist, [0, 0, 1.0]).astype(np.float32)
                q['v'] = d / dist * (60 + 900 * min(1, q['age'] / q['life'])) * sp + tang * 160 * (dist / 200)
                if dist < 14: q['age'] = q['life']
            else:
                q['v'] = q['v'] * math.exp(-q['drag'] * dt) + np.array([0, 0, q['lift']], np.float32) * dt
                q['v'][:2] += np.array([math.sin(q['seed'] + q['age'] * 2.1), math.cos(q['seed'] * 1.3 + q['age'] * 1.7)], np.float32) * q['wander'] * dt
            q['p'] = q['p'] + q['v'] * dt
        parts = [q for q in parts if q['age'] < q['life']]
        if parts:
            fa = np.array([q['age'] / q['life'] for q in parts])
            alpha = np.minimum(1, fa / 0.12) * (1 - fa) ** 1.3
            frames.append(dict(p=np.array([q['p'] for q in parts], np.float32), prev=np.array([q['prev'] for q in parts], np.float32),
                               col=np.array([q['col'] for q in parts], np.float32) * alpha[:, None].astype(np.float32)))
        else:
            frames.append(None)
    return frames


def splat(S, Z, fr):
    """each particle a fine point of light with a short motion streak (8 samples over half a frame), hidden behind the altar"""
    acc = np.zeros((RH, RW, 3), np.float32)
    if fr is None: return acc
    for k in range(8):
        f = k / 7
        P = fr['prev'] + (fr['p'] - fr['prev']) * (0.7 + 0.3 * f)
        Q = S.cam.proj(P)
        ok = (Q[:, 2] > 1) & (Q[:, 0] >= 1) & (Q[:, 0] < RW - 2) & (Q[:, 1] >= 1) & (Q[:, 1] < RH - 2)
        Q, col = Q[ok], fr['col'][ok] / 8
        xi, yi = Q[:, 0].astype(int), Q[:, 1].astype(int)
        vis = Z[yi, xi] > Q[:, 2] - 6
        Q, col, xi, yi = Q[vis], col[vis], xi[vis], yi[vis]
        fx, fy = (Q[:, 0] - xi)[:, None], (Q[:, 1] - yi)[:, None]
        for dx, dy, w in ((0, 0, (1 - fx) * (1 - fy)), (1, 0, fx * (1 - fy)), (0, 1, (1 - fx) * fy), (1, 1, fx * fy)):
            np.add.at(acc, (yi + dy, xi + dx), col * w)
    return cv2.GaussianBlur(acc, (0, 0), 0.7 * SS) * 9.0 + cv2.GaussianBlur(acc, (0, 0), 3.5 * SS) * 2.5


def ring(S, t):
    """the thin ring of light rolling out over the ground at the freeing"""
    if not (BURST <= t < BURST + 1.5): return 0
    k = (t - BURST) / 1.5
    R = 150 + 560 * (1 - (1 - k) ** 2)
    pts = np.array([[math.cos(a) * R, math.sin(a) * R, 44.0] for a in np.linspace(0, 2 * math.pi, 720)], np.float32)
    Q = S.cam.proj(pts)
    lay = np.zeros((RH, RW), np.float32)
    cv2.polylines(lay, [np.round(Q[:, :2] * 4).astype(np.int32)], True, 1.0, thickness=max(1, int(1.2 * SS)), lineType=cv2.LINE_AA, shift=2)
    lay = cv2.GaussianBlur(lay, (0, 0), 0.7 * SS) + cv2.GaussianBlur(lay, (0, 0), 6 * SS) * 0.5
    return lay[..., None] * BLUE * 1.4 * (1 - k) ** 1.6


def mist(S, t):
    """the curse's faint green haze lying low on the ground round the platform"""
    k = 1 - ss(4.0, 6.8, t)
    if k <= 0.01: return 0
    P = S.P
    r = np.hypot(P[..., 0], P[..., 1])
    hz = np.exp(-np.clip(P[..., 2] - 40, 0, None) / 14) * ss(130, 230, r) * (1 - ss(380, 520, r))
    hz = np.where(np.isinf(S.G[0]), 0, hz) * (0.7 + 0.3 * np.sin(np.arctan2(P[..., 1], P[..., 0]) * 5 + t * 0.6))
    return (cv2.GaussianBlur(hz.astype(np.float32), (0, 0), 10 * SS) * k * 0.05)[..., None] * GREEN


def render(S, angs, parts, i, out):
    t = i / FPS
    G, P = frame_G(S, angs[i], t)
    img = shade(S, G, P, t) + mist(S, t) + splat(S, G[0], parts[i]) + ring(S, t)
    img = np.clip(img / (1 + 0.10 * img), 0, 1) ** (1 / 1.05)
    img = cv2.resize(img, (W, H), interpolation=cv2.INTER_AREA)
    lab = 'cursed' if t < T0 else 'awakening' if t < BURST else 'freed' if t < FREED_T else 'freed idle'
    im = np.ascontiguousarray((img * 255).astype(np.uint8))
    cv2.putText(im, f'{t:4.1f} s  {lab}', (24, 44), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (225, 220, 210), 2, cv2.LINE_AA)
    Image.fromarray(im).save(out, quality=95)


def main(out, only=None):
    S = Scene()
    angs = stone_angles()
    parts = simulate(S)
    fr = ROOT / 'build' / 'altarfree'; fr.mkdir(parents=True, exist_ok=True)
    if only is not None:
        render(S, angs, parts, int(only * FPS), out); print(out); return
    if not os.environ.get('RESUME'):
        for f in fr.glob('*.jpg'): f.unlink()
    n = int(SECS * FPS)
    jobs = int(os.environ.get('JOBS', '2'))
    pids = []
    for w in range(jobs):
        pid = os.fork()
        if pid == 0:
            for i in range(w, n, jobs):
                f = fr / f'{i:04d}.jpg'
                if f.exists() and f.stat().st_size > 1000: continue
                render(S, angs, parts, i, f)
            os._exit(0)
        pids.append(pid)
    for p in pids: os.waitpid(p, 0)
    tmp = str(out)[:-4] + '.part.mp4'
    wav = SND.mix([('cursed', 0.0, 0.9, 0.5, T0 + 0.3, 1.2, True), ('freeing', T0, 1.0, 0, None, 0, False),
                   ('freed', FREED_T, 0.9, 1.5, None, 0, True)], SECS, fr / 'mix.wav')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', str(fr / '%04d.jpg'), '-i', str(wav), '-c:v', 'libx264', '-preset', 'veryfast',
                    '-pix_fmt', 'yuv420p', '-crf', '16', '-c:a', 'aac', '-b:a', '192k', '-shortest', tmp], check=True)
    os.replace(tmp, out)
    print(out)


if __name__ == '__main__':
    if '--frame' in sys.argv:
        main(sys.argv[1], float(sys.argv[sys.argv.index('--frame') + 1]))
    else:
        main(sys.argv[1])
