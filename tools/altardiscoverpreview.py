"""(Noah, Dec 17, 09:30-10:00) "show me a preview of first discovering a cursed echo alter" - his pick of three ideas: the stones assemble,
"and include the center stone in the animation along with the small ones". With the ElevenLabs sounds he asked for (tools/altarsounds.py).

   the altar stands dark, its seven stones lying fallen on its platform. As you come near, they lift one by one (a little dust off each),
   float up to their places over the pillars, and each lights a sickly green as it locks in - the heart stone last, rising to its place
   in the middle; then the platform's runes catch the green and the curse's idle settles: fine green motes, the stones turning.

(Dec 17, 10:29) "add something to the start before that animation kind of like the rising out of the ground but cleaner and higher quality
particles and effects also make the stones glow green as they travel through the air and glow brightest when set on in their place also make
the movement for the stones as smooth and clean as possible and make them have a green trail" - his picks: the platform first, then the
pillars out of it one by one, about 4 s, to a new ElevenLabs sound (rise_a). Each lands on a thump in it.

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
RISE = 4.0                                   # the rise out of the ground comes first; the discovery sound starts here
IDLE_T = RISE + 4.4                          # the cursed hum fades in (as the discovery sound dies away)
GROUND = 35.5                                # the earth (the platform's foot is at 36)
PLAT_DROP, PILLAR_DROP = 34.0, 186.0         # how deep each lies before it rises

FPS, SECS = 30, RISE + 11.0
GREEN = A.GREEN
TOP = 64.0                                   # the platform's top
rng = np.random.default_rng(91)

# where each stone lies fallen on the platform (x, y, yaw), its place when assembled (A.COLS, the heart in the middle)
FALLEN = [(62, -10, 40), (30, -70, 120), (-38, -66, 200), (-72, 6, 280), (-30, 70, 15), (36, 66, 95)]
HEART_FALLEN = (4, 2, 70)
LIFT = 1.05                                  # seconds from leaving the ground to locking in


def smoother(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * u * (u * (u * 6 - 15) + 10)


def peaks(e, lo, hi, n, gap):
    fl = e.flux
    a, b = int(lo * SND.RATE), int(hi * SND.RATE)
    picks = []
    for i in np.argsort(-fl[a:b]):
        t = (i + a) / SND.RATE
        if all(abs(t - p) >= gap for p in picks): picks.append(t)
        if len(picks) == n: break
    picks = sorted(picks)
    while len(picks) < n:
        pts = [lo] + picks + [hi]
        g = max(range(len(pts) - 1), key=lambda k: pts[k + 1] - pts[k])
        picks = sorted(picks + [(pts[g] + pts[g + 1]) / 2])
    return picks


def rise_times():
    """the platform lands on the rise sound's strongest thump in its first half; the six pillars on the strongest after it"""
    e = SND.Env('rise')
    plat = peaks(e, 1.2, 2.2, 1, 0.3)[0]
    return plat, peaks(e, plat + 0.3, RISE - 0.15, 6, 0.26)


PLAT_T, PILLAR_T = None, None


def plat_off(t):
    return -PLAT_DROP * (1 - smoother((t - 0.25) / (PLAT_T - 0.25)))


def pillar_off(i, t):
    return -PILLAR_DROP * (1 - smoother((t - (PILLAR_T[i] - 0.55)) / 0.55))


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
    return [p + RISE for p in picks] + [heart + RISE]


def rot(yaw, pitch):
    cy, sy, cp, sp = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch)
    Rx = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]], np.float32)
    Rz = np.array([[cy, -sy, 0], [sy, cy, 0], [0, 0, 1]], np.float32)
    return Rz @ Rx


def ease(u): return u * u * (3 - 2 * u)


def flight(t, t_lock):
    return min(max((t - (t_lock - LIFT)) / LIFT, 0.0), 1.0)


_OBJ = {}


def piece(name, mtl, matid, t, t_lock, fallen, target_xyz, target_yaw, half_h, half_t):
    """one stone through its flight: lying on its back on the platform, lifted, carried up turning upright, locked in its place"""
    if name not in _OBJ: _OBJ[name] = AP.read_obj(STONES / f'{name}.obj')
    V, T, F = _OBJ[name]
    Vc = V - np.array([0, 0, half_h], np.float32)            # (turned about its middle)
    u = flight(t, t_lock)
    e = smoother(u)
    pos = stone_pos(t, t_lock, fallen, target_xyz, half_t)
    pitch = -math.pi / 2 * (1 - e)                           # on its back -> upright
    yaw = math.radians(fallen[2]) * (1 - e) + target_yaw * e
    if u >= 1: pitch, yaw = 0.0, target_yaw
    R = rot(yaw, pitch)
    W = Vc @ R.T + pos
    return (W.astype(np.float32), T, [(f'{mtl}_side' if m.endswith('_side') else mtl, a, b, c) for m, a, b, c in F], matid)


STONES = A.STONES


def stone_pos(t, t_lock, fallen, target_xyz, half_t):
    """one clean curve: eased out of rest and into its place (no snap at either end), a gentle arc between"""
    u = flight(t, t_lock)
    e = smoother(u)
    fx, fy, _ = fallen
    lying = np.array([fx, fy, TOP + half_t + plat_off(t)], np.float32)
    up = np.array(target_xyz, np.float32)
    return lying * (1 - e) + up * e + np.array([0, 0, 40 * math.sin(math.pi * e)], np.float32)


def homes(t, locks):
    """each stone's resting place, as frame_G sets it (index 6 the heart)"""
    out = []
    for i in range(6):
        x, y, z = A.COLS[i]
        out.append((x, y, z + 6 + 25.5 + 2.2 * math.sin(max(0, t - locks[i]) * 1.1 + i * 1.7)))
    out.append((0, 0, 187 + 3 * math.sin(max(0, t - locks[6]) * 0.8)))
    return out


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
    if t < PILLAR_T[-1] + 0.05:                                   # still rising: the platform and pillars drawn where they are now
        bG = AP.gbuffer(S.cam, S.shrine_at(t), S.texs)
        bP = A.world_pos(S.cam, bG[0])
    else:
        bG, bP = S.G, S.P
    Gs = AP.gbuffer(S.cam, [A.EMPTY] + meshes, S.texs)
    fr = Gs[0] < bG[0]
    G = [np.where(fr[..., None] if a.ndim == 3 else fr, b, a) for a, b in zip(bG, Gs)]
    P = np.where(fr[..., None], A.world_pos(S.cam, Gs[0]), bP)
    return G, P


def strength(t, mat, locks):
    """each piece dark until it locks in, then a flash of green settling to the curse's steady flicker; the platform last"""
    s = np.zeros(mat.shape, np.float32)
    flick = 0.78 + 0.44 * CURSED(t - IDLE_T) if t > IDLE_T else 1.0    # (the glow swells and ebbs with the cursed hum)
    for m in range(1, 8):
        tl = locks[6] if m == 1 else locks[m - 2]
        if t >= tl:                                                # locked in: brightest, settling to the curse's flicker
            k = t - tl
            s[mat == m] = flick * (1 + 2.6 * math.exp(-k / 0.4)) * min(1.0, 0.9 + k / 0.06)
        elif t > tl - LIFT:                                        # in the air: a steady green, swelling as it nears its place
            u = flight(t, tl)
            s[mat == m] = 0.9 * smoother(u / 0.25) * (0.75 + 0.35 * u)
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
    fog = np.clip((np.where(np.isinf(Z), 1e9, Z) - 1100) / 2200, 0, 1)[..., None] ** 1.5   # the earth fades into the night, no edge
    return (col * (1 - fog) + S.bg * fog).astype(np.float32)


def simulate(locks):
    """dust off each stone as it leaves the ground, a crackle of fine green sparks as it locks in, then the curse's motes"""
    parts, frames = [], []
    dt = 1 / FPS
    def add(p, v, life, col, lift=0.0, drag=0.6, wander=0.0):
        parts.append(dict(p=np.array(p, np.float32), v=np.array(v, np.float32), age=0.0, life=life, col=np.array(col, np.float32),
                          lift=lift, drag=drag, wander=wander, seed=rng.uniform(0, 9)))
    dust = np.array([0.20, 0.18, 0.15], np.float32)
    home0 = [(A.COLS[i][0], A.COLS[i][1], A.COLS[i][2] + 31.5) for i in range(6)] + [(0, 0, 187)]
    falls = [(f[0], f[1]) for f in FALLEN] + [HEART_FALLEN[:2]]
    grit = np.array([0.11, 0.10, 0.09], np.float32)
    def rim(r, z, k, spd):                                          # fine dust rolling off a rising edge
        for _ in range(k):
            a = rng.uniform(0, 2 * math.pi); rr = r + rng.uniform(-4, 10)
            add((math.cos(a) * rr, math.sin(a) * rr, z), (math.cos(a) * rng.uniform(10, spd), math.sin(a) * rng.uniform(10, spd), rng.uniform(4, 30)),
                rng.uniform(0.9, 2.0), dust * rng.uniform(0.6, 1.1), lift=-14, drag=1.4, wander=12)
    pillar_r = 18.0
    for n in range(int(SECS * FPS)):
        t = n * dt
        # the rise: dust rolling off the platform's rim as it pushes up, a ring of it when it lands; then each pillar's socket
        if 0.25 < t < PLAT_T:
            rim(205, GROUND + 1, 26, 50)
            for _ in range(5):                                       # grit sliding off its top as it breaks the earth
                a = rng.uniform(0, 2 * math.pi); rr = rng.uniform(120, 205)
                add((math.cos(a) * rr, math.sin(a) * rr, TOP + plat_off(t) + 2), (rng.normal(0, 8), rng.normal(0, 8), rng.uniform(-6, 10)),
                    rng.uniform(0.5, 1.0), grit, lift=-260, drag=0.4)
            if rng.random() < 0.6:                                   # a few faint green motes escaping the cracks
                a = rng.uniform(0, 2 * math.pi); rr = rng.uniform(150, 230)
                add((math.cos(a) * rr, math.sin(a) * rr, GROUND + 2), (rng.normal(0, 4), rng.normal(0, 4), rng.uniform(14, 30)), rng.uniform(1.4, 2.4),
                    GREEN * 0.35, lift=2, drag=0.3, wander=6)
        if abs(t - PLAT_T) < dt / 2: rim(208, GROUND + 2, 420, 140)
        for i in range(6):
            t0, t1 = PILLAR_T[i] - 0.55, PILLAR_T[i]
            x, y, _ = A.COLS[i]
            if t0 < t < t1:
                for _ in range(10):
                    a = rng.uniform(0, 2 * math.pi)
                    add((x + math.cos(a) * pillar_r, y + math.sin(a) * pillar_r, TOP + 1), (math.cos(a) * rng.uniform(8, 40), math.sin(a) * rng.uniform(8, 40), rng.uniform(4, 26)),
                        rng.uniform(0.7, 1.5), dust * rng.uniform(0.6, 1.1), lift=-12, drag=1.6, wander=10)
            if abs(t - t1) < dt / 2:
                for _ in range(90):
                    a = rng.uniform(0, 2 * math.pi)
                    add((x + math.cos(a) * pillar_r, y + math.sin(a) * pillar_r, TOP + 1), (math.cos(a) * rng.uniform(30, 110), math.sin(a) * rng.uniform(30, 110), rng.uniform(5, 40)),
                        rng.uniform(0.8, 1.6), dust, lift=-14, drag=1.8, wander=10)
        # the stones' green trails: fine sparks shed from each stone along its path, hanging and fading behind it
        hm = homes(t, locks)
        for j in range(7):
            tl = locks[6] if j == 6 else locks[j]
            u = flight(t, tl)
            if 0.03 < u < 1.0:
                fal = HEART_FALLEN if j == 6 else FALLEN[j]
                ht = 21 if j == 6 else 6
                p1 = stone_pos(t, tl, fal, hm[j], ht)
                p0 = stone_pos(t - dt, tl, fal, hm[j], ht)
                k = 60 if j == 6 else 40
                for q in range(k):                                   # laid evenly along this frame's stretch of path: one unbroken ribbon
                    f = rng.random()
                    pp = p0 * (1 - f) + p1 * f
                    add(pp + rng.normal(0, 5 if j == 6 else 3, 3), rng.normal(0, 4, 3), rng.uniform(0.18, 0.42) * (0.6 + 0.4 * f),
                        GREEN * (0.38 + 0.22 * u), lift=4, drag=1.2, wander=3)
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
                    add(np.array(home0[j]) + rng.normal(0, 8, 3), (math.cos(a) * math.cos(el) * sp, math.sin(a) * math.cos(el) * sp, math.sin(el) * sp),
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
    z = 1.0 + 0.08 * ease(min(1.0, t / 10.0))
    h, w = img.shape[:2]
    ch, cw = int(h / z), int(w / z)
    y0, x0 = int((h - ch) * 0.3), (w - cw) // 2
    img = cv2.resize(img[y0:y0 + ch, x0:x0 + cw], (A.W, A.H), interpolation=cv2.INTER_AREA)
    im = np.ascontiguousarray((img * 255).astype(np.uint8))
    Image.fromarray(im).save(out, quality=95)


def ground_tex(n=1024, seed=5):
    """dark packed earth with fine grit, tiling"""
    r = np.random.default_rng(seed)
    h = np.zeros((n, n), np.float32)
    for oct_, amp in ((8, 1.0), (32, 0.5), (128, 0.25), (512, 0.12)):
        g = r.normal(0, 1, (oct_, oct_)).astype(np.float32)
        h += amp * cv2.resize(np.tile(g, (3, 3)), (3 * n, 3 * n), interpolation=cv2.INTER_CUBIC)[n:2 * n, n:2 * n]
    peb = (r.random((n, n)) > 0.996).astype(np.float32)
    peb = cv2.GaussianBlur(cv2.dilate(peb, np.ones((3, 3))), (0, 0), 1.2)
    h = (h - h.min()) / (h.max() - h.min()) + peb * 0.6
    col = np.array([0.105, 0.098, 0.088], np.float32) * (0.75 + 0.5 * h[..., None]) + peb[..., None] * 0.05
    d = np.dstack([np.clip(col * 255, 0, 255), np.full((n, n, 1), 255)]).astype(np.uint8)
    gx = np.roll(h, -1, 1) - np.roll(h, 1, 1); gy = np.roll(h, -1, 0) - np.roll(h, 1, 0)
    nv = np.dstack([-gx * 2.5, gy * 2.5, np.ones_like(h)]); nv /= np.linalg.norm(nv, axis=-1, keepdims=True)
    nm = np.dstack([(nv * 0.5 + 0.5) * 255, np.full((n, n, 1), 20)]).astype(np.uint8)
    return d, nm, None


def ground_mesh():
    xs = np.linspace(-4200, 4200, 71)
    X, Y = np.meshgrid(xs, xs)
    V = np.stack([X.ravel(), Y.ravel(), np.full(X.size, GROUND)], -1).astype(np.float32)
    T = (V[:, :2] / 260.0).astype(np.float32)
    F, m = [], len(xs)
    for j in range(m - 1):
        for i in range(m - 1):
            a, b, c, d = j * m + i, j * m + i + 1, (j + 1) * m + i + 1, (j + 1) * m + i
            F += [('ground', (a, a), (b, b), (c, c)), ('ground', (a, a), (c, c), (d, d))]
    return V, T, F, 0


class Scene(A.Scene):
    def __init__(self):
        super().__init__()
        self.texs['ground'] = ground_tex()
        sV, sT, sF = AP.read_obj(AP.WORK_OBJ['shrine'])
        plat = [f for f in sF if 'platform' in f[0]]
        cols = np.array([c[:2] for c in A.COLS], np.float32)
        pil = [[] for _ in range(6)]
        for f in sF:
            if 'platform' in f[0]: continue
            c = sV[[f[1][0], f[2][0], f[3][0]], :2].mean(0)
            pil[int(np.argmin(((cols - c) ** 2).sum(1)))].append(f)
        self._parts = (sV, sT, plat, pil)
        self._ground = ground_mesh()
        self.G = AP.gbuffer(self.cam, self.shrine_at(1e9), self.texs)
        self.P = A.world_pos(self.cam, self.G[0])

    def shrine_at(self, t):
        sV, sT, plat, pil = self._parts
        po = plat_off(t)
        out = [(sV + np.array([0, 0, po], np.float32), sT, plat, 0)]
        for i in range(6):
            out.append((sV + np.array([0, 0, po + pillar_off(i, t)], np.float32), sT, pil[i], 0))
        return out + [self._ground]


def main(out, audio=None, only=None):
    global PLAT_T, PILLAR_T
    PLAT_T, PILLAR_T = rise_times()
    locks = lock_times(audio)
    print('rise', round(PLAT_T, 2), [round(x, 2) for x in PILLAR_T], 'lock-ins', [round(x, 2) for x in locks])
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
    wav = SND.mix([('rise', 0.0, 1.0, 0, None, 0, False), ('discover', RISE, 1.0, 0, None, 0, False), ('cursed', IDLE_T, 0.9, 1.5, None, 0, True)], SECS, fr / 'mix.wav')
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
