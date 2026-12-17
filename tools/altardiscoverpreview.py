"""(Noah, Dec 17, 09:30-10:00) "show me a preview of first discovering a cursed echo alter" - his pick of three ideas: the stones assemble,
"and include the center stone in the animation along with the small ones". With the ElevenLabs sounds he asked for (tools/altarsounds.py).

   the altar stands dark, its seven stones lying fallen on its platform. As you come near, they lift one by one (a little dust off each),
   float up to their places over the pillars, and each lights a sickly green as it locks in - the heart stone last, rising to its place
   in the middle; then the platform's runes catch the green and the curse's idle settles: fine green motes, the stones turning.

The camera pushes in slowly, as a player walking up would see it. Each lock-in is timed to a thud in the discovery sound (its onsets).
    python3 tools/altardiscoverpreview.py <out.mp4> [--audio <discover.wav>] [--frame <seconds>]"""
import math, os, pathlib, subprocess, sys
import numpy as np
import cv2
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import altarpreview as AP
import altarfreepreview as A
import altarsound as SND
CURSED = SND.Env('cursed', loop=True)
IDLE_T = 4.4                                 # the cursed hum fades in (as the discovery sound dies away)

FPS, SECS = 30, 11.0
GREEN = A.GREEN
TOP = 64.0                                   # the platform's top
rng = np.random.default_rng(91)

# where each stone lies fallen on the platform (x, y, yaw), its place when assembled (A.COLS, the heart in the middle)
FALLEN = [(62, -10, 40), (30, -70, 120), (-38, -66, 200), (-72, 6, 280), (-30, 70, 15), (36, 66, 95)]
HEART_FALLEN = (4, 2, 70)
LIFT = 1.05                                  # seconds from leaving the ground to locking in


def lock_times(audio=None):
    """the seven lock-ins on the discovery sound: the heart at its hit (where it first climbs past 70% of its loudest), the six
    stones on the strongest thuds before it (at least 0.3 s apart), any missing filled in evenly"""
    e = SND.Env('discover')
    heart = e.attack
    fl = e.flux.copy()
    lo, hi = int(0.9 * SND.RATE), int((heart - 0.3) * SND.RATE)
    picks = []
    for i in np.argsort(-fl[lo:hi]):
        t = (i + lo) / SND.RATE
        if all(abs(t - p) >= 0.3 for p in picks): picks.append(t)
        if len(picks) == 6: break
    picks = sorted(picks)
    while len(picks) < 6:      # (fill the widest gap)
        pts = [0.9] + picks + [heart - 0.3]
        g = max(range(len(pts) - 1), key=lambda k: pts[k + 1] - pts[k])
        picks = sorted(picks + [(pts[g] + pts[g + 1]) / 2])
    return picks + [heart]


def rot(yaw, pitch):
    cy, sy, cp, sp = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch)
    Rx = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]], np.float32)
    Rz = np.array([[cy, -sy, 0], [sy, cy, 0], [0, 0, 1]], np.float32)
    return Rz @ Rx


def ease(u): return u * u * (3 - 2 * u)


_OBJ = {}


def piece(name, mtl, matid, t, t_lock, fallen, target_xyz, target_yaw, half_h, half_t):
    """one stone through its flight: lying on its back on the platform, lifted, carried up turning upright, locked in its place"""
    if name not in _OBJ: _OBJ[name] = AP.read_obj(STONES / f'{name}.obj')
    V, T, F = _OBJ[name]
    Vc = V - np.array([0, 0, half_h], np.float32)            # (turned about its middle)
    u = np.clip((t - (t_lock - LIFT)) / LIFT, 0, 1)
    fx, fy, fyaw = fallen
    lying = np.array([fx, fy, TOP + half_t], np.float32)
    up = np.array(target_xyz, np.float32)
    e = ease(u)
    pos = lying * (1 - e) + up * e + np.array([0, 0, 40 * math.sin(math.pi * u)], np.float32)
    # (a small jolt before it lifts)
    if 0 < u < 0.12: pos = pos + np.array([0, 0, 2.5 * math.sin(u * 80)], np.float32)
    pitch = -math.pi / 2 * (1 - e)                           # on its back -> upright
    yaw = math.radians(fyaw) * (1 - e) + target_yaw * e
    if u >= 1: pitch, yaw = 0.0, target_yaw
    R = rot(yaw, pitch)
    W = Vc @ R.T + pos
    return (W.astype(np.float32), T, [(f'{mtl}_side' if m.endswith('_side') else mtl, a, b, c) for m, a, b, c in F], matid)


STONES = A.STONES


def frame_G(S, t, locks):
    meshes = []
    # the heart: lies in the middle, rises last to its place (its middle 187), then turns slowly
    hl = locks[6]
    hy = (t - hl) * math.radians(5) if t > hl else 0.0
    meshes.append(piece('heartstone', 'heart', 1, t, hl, HEART_FALLEN, (0, 0, 187 + 3 * math.sin(max(0, t - hl) * 0.8)), hy, 75, 21))
    for i in range(6):
        x, y, z = A.COLS[i]
        spin = (t - locks[i]) * math.radians(A.IDLE[i]) if t > locks[i] else 0.0
        bob = 2.2 * math.sin(max(0, t - locks[i]) * 1.1 + i * 1.7)
        meshes.append(piece(f'runestone{i + 1}', f'rs{i}', 2 + i, t, locks[i], FALLEN[i], (x, y, z + 6 + 25.5 + bob), math.radians(20 + 55 * i) + spin, 25.5, 6))
    Gs = AP.gbuffer(S.cam, [A.EMPTY] + meshes, S.texs)
    fr = Gs[0] < S.G[0]
    G = [np.where(fr[..., None] if a.ndim == 3 else fr, b, a) for a, b in zip(S.G, Gs)]
    P = np.where(fr[..., None], A.world_pos(S.cam, Gs[0]), S.P)
    return G, P


def strength(t, mat, locks):
    """each piece dark until it locks in, then a flash of green settling to the curse's steady flicker; the platform last"""
    s = np.zeros(mat.shape, np.float32)
    flick = 0.78 + 0.44 * CURSED(t - IDLE_T) if t > IDLE_T else 1.0    # (the glow swells and ebbs with the cursed hum)
    for m in range(1, 8):
        tl = locks[6] if m == 1 else locks[m - 2]
        if t >= tl:
            k = t - tl
            s[mat == m] = flick * (1 + 2.2 * math.exp(-k / 0.35)) * min(1.0, k / 0.06)
    tp = locks[6] + 0.25                                           # the platform's runes catch it from the heart
    if t >= tp: s[mat == 0] = flick * min(1.0, (t - tp) / 1.2)
    return s


def shade(S, G, P, t, locks):
    Z, alb, nrm, spec, glow, mat = G
    L = np.array([0.35, -0.5, 0.8], np.float32); L /= np.linalg.norm(L)
    moon = np.array([0.50, 0.56, 0.70], np.float32); sky = np.array([0.045, 0.055, 0.085], np.float32)
    nd = np.clip((nrm * L).sum(-1), 0, 1)[..., None]
    col = alb * (moon * nd + sky * (0.6 + 0.4 * nrm[..., 2:3]))
    em = ((glow.max(-1) * strength(t, mat, locks))[..., None] * GREEN).astype(np.float32)
    em[np.isinf(Z)] = 0
    spill = cv2.GaussianBlur(em, (0, 0), 5 * A.SS)
    col = col + em + spill * alb * 2.2 + cv2.GaussianBlur(em, (0, 0), 14 * A.SS) * 0.35 + cv2.GaussianBlur(em, (0, 0), 3 * A.SS) * 0.25
    return np.where(np.isinf(Z)[..., None], S.bg, col).astype(np.float32)


def simulate(locks):
    """dust off each stone as it leaves the ground, a crackle of fine green sparks as it locks in, then the curse's motes"""
    parts, frames = [], []
    dt = 1 / FPS
    def add(p, v, life, col, lift=0.0, drag=0.6, wander=0.0):
        parts.append(dict(p=np.array(p, np.float32), v=np.array(v, np.float32), age=0.0, life=life, col=np.array(col, np.float32),
                          lift=lift, drag=drag, wander=wander, seed=rng.uniform(0, 9)))
    dust = np.array([0.20, 0.18, 0.15], np.float32)
    homes = [(A.COLS[i][0], A.COLS[i][1], A.COLS[i][2] + 31.5) for i in range(6)] + [(0, 0, 187)]
    falls = [(f[0], f[1]) for f in FALLEN] + [HEART_FALLEN[:2]]
    for n in range(int(SECS * FPS)):
        t = n * dt
        for j in range(7):
            tl = locks[6] if j == 6 else locks[j]
            if abs(t - (tl - LIFT)) < dt / 2:                       # it leaves the ground: a puff of fine dust
                for _ in range(70 if j == 6 else 40):
                    a = rng.uniform(0, 2 * math.pi); r = rng.uniform(0, 30 if j == 6 else 16)
                    add((falls[j][0] + math.cos(a) * r, falls[j][1] + math.sin(a) * r, TOP + 2), (math.cos(a) * rng.uniform(20, 60), math.sin(a) * rng.uniform(20, 60), rng.uniform(10, 40)),
                        rng.uniform(0.8, 1.6), dust, lift=-8, drag=1.6, wander=10)
            if abs(t - tl) < dt / 2:                                # it locks in: a crackle of fine green sparks
                for _ in range(90 if j == 6 else 50):
                    a = rng.uniform(0, 2 * math.pi); el = rng.uniform(-0.6, 1.0); sp = rng.uniform(60, 220)
                    add(np.array(homes[j]) + rng.normal(0, 8, 3), (math.cos(a) * math.cos(el) * sp, math.sin(a) * math.cos(el) * sp, math.sin(el) * sp),
                        rng.uniform(0.3, 0.8), GREEN * 2.0 + 0.2, lift=-40, drag=2.4, wander=20)
        if t > locks[6] + 0.5:                                       # the cursed idle: fine green motes drifting low round the platform
            for _ in range(rng.poisson(5)):
                a = rng.uniform(0, 2 * math.pi); r = rng.uniform(150, 380)
                add((math.cos(a) * r, math.sin(a) * r, rng.uniform(40, 70)), (rng.normal(0, 6), rng.normal(0, 6), rng.uniform(2, 8)), rng.uniform(2.5, 4.5),
                    GREEN * 0.5, lift=1, wander=8, drag=0.2)
        for q in parts:
            q['prev'] = q['p'].copy(); q['age'] += dt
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


def render(S, parts, locks, i, out):
    t = i / FPS
    G, P = frame_G(S, t, locks)
    img = shade(S, G, P, t, locks) + A.splat(S, G[0], parts[i])
    img = np.clip(img / (1 + 0.10 * img), 0, 1) ** (1 / 1.05)
    # (the slow push-in of a player walking up: a crop growing tighter)
    z = 1.0 + 0.08 * ease(min(1.0, t / 6.0))
    h, w = img.shape[:2]
    ch, cw = int(h / z), int(w / z)
    y0, x0 = int((h - ch) * 0.3), (w - cw) // 2
    img = cv2.resize(img[y0:y0 + ch, x0:x0 + cw], (A.W, A.H), interpolation=cv2.INTER_AREA)
    im = np.ascontiguousarray((img * 255).astype(np.uint8))
    Image.fromarray(im).save(out, quality=95)


class Scene(A.Scene):
    def __init__(self):
        super().__init__()


def main(out, audio=None, only=None):
    locks = lock_times(audio)
    print('lock-ins', [round(x, 2) for x in locks])
    S = Scene()
    parts = simulate(locks)
    fr = ROOT / 'build' / 'altardiscover'; fr.mkdir(parents=True, exist_ok=True)
    if only is not None:
        render(S, parts, locks, int(only * FPS), out); print(out); return
    for f in fr.glob('*.jpg'): f.unlink()
    n = int(SECS * FPS)
    pids = []
    for w in range(2):
        pid = os.fork()
        if pid == 0:
            for i in range(w, n, 2): render(S, parts, locks, i, fr / f'{i:04d}.jpg')
            os._exit(0)
        pids.append(pid)
    for p in pids: os.waitpid(p, 0)
    tmp = str(out)[:-4] + '.part.mp4'
    wav = SND.mix([('discover', 0.0, 1.0, 0, None, 0, False), ('cursed', IDLE_T, 0.9, 1.5, None, 0, True)], SECS, fr / 'mix.wav')
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', str(fr / '%04d.jpg'), '-i', str(wav), '-c:a', 'aac', '-b:a', '192k', '-shortest']
    cmd += ['-c:v', 'libx264', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-crf', '16', tmp]
    subprocess.run(cmd, check=True)
    os.replace(tmp, out)
    print(out)


if __name__ == '__main__':
    a = sys.argv[1:]
    audio = a[a.index('--audio') + 1] if '--audio' in a else None
    only = float(a[a.index('--frame') + 1]) if '--frame' in a else None
    main(a[0], audio, only)
