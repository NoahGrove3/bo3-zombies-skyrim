"""(Noah, Dec 18: the five touch palm strikes "preview first") each element drawn frame by frame from tools/touchfx.py STYLES - the
numbers its game particles use: left the palm strike from the side (the gust flown out 2 m, then 3 m at Legendary, one of the dead
in front), right the casting hand close up while the spell is held.

    python3 tools/touchpreview.py <out.mp4> [elem ...]
"""
import math, pathlib, subprocess, sys
import numpy as np, cv2

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import touchfx as T

W = H = 560
FPS, SECS = 30, 6.0
STREAKY = {T.FLAME, T.MIST, T.SMOKE}   # (soft long shapes drawn as streaks along their motion; the rest as fine points)
LABEL = {'flame': 'Flame Touch - Flame jet + embers', 'frost': 'Frost Touch - Rime shards', 'shock': 'Shock Touch - Thunderclap',
         'sun': 'Sun Touch - Sunflare rays', 'arcane': 'Arcane Touch - Arcane filaments'}
SPREAD = {'flame': 0.18, 'frost': 0.26, 'shock': 0.3, 'sun': 0.42, 'arcane': 0.22}   # (the cone each throws, radians)
rng = np.random.default_rng(1218)


def spawn(layer, at, d, sp, spread, k):
    kit, rate, life, lv, size, sv, speed, spv, rise, end, col, alpha = layer
    a = d + rng.normal(0, spread)
    s = sp * rng.uniform(0.7, 1.3)
    flame_col = np.array([1.0, 0.62, 0.22]) if kit == T.FLAME else np.array(col)
    return dict(at=np.array(at, float), v=np.array([math.cos(a) * s, math.sin(a) * s]), age=0.0, life=max(0.08, rng.normal(life, lv)),
                size=max(0.3, rng.normal(size, sv)) * k, alpha=alpha, col=flame_col, kit=kit, rise=rise * 6, end=end / max(0.3, size))


def draw(img, P, to_px):
    for q in P:
        t = q['age'] / q['life']
        a = q['alpha'] * (t / 0.15 if t < 0.15 else (1 - t) / 0.85)
        if a <= 0.01: continue
        x, y = to_px(*q['at'])
        r = 4 * q['size'] * (1 + (q['end'] - 1) * t)   # (drawn on a canvas 4x the frame)
        c = tuple(float(v) * a for v in q['col'][::-1])
        if q['kit'] in STREAKY or q['kit'] == T.SPARK:
            # (a tapering stroke along its motion, thick at the head - flame tongues and mist wisps long and thin, never round blobs)
            stretch = 0.05 if q['kit'] == T.SPARK else 0.16
            sp = float(np.linalg.norm(q['v'])) + 1e-3
            L = max(sp * stretch, (0 if q['kit'] == T.SPARK else 3.0) * q['size'] / 1.2)   # (a flame tongue as long as it is big)
            dirv = q['v'] / sp
            if q['kit'] == T.FLAME: dirv = dirv * 0.5 + np.array([0.0, -1.0]) * 0.5   # (flame licks up: its tail hangs below)
            tail = q['at'] - dirv * L
            x1, y1 = to_px(*tail)
            wid = r * (0.9 if q['kit'] == T.SPARK else 0.3)
            for i in range(5):
                f0, f1 = i / 5, (i + 1) / 5
                p0 = (int((x + (x1 - x) * f0) * 4), int((y + (y1 - y) * f0) * 4)); p1 = (int((x + (x1 - x) * f1) * 4), int((y + (y1 - y) * f1) * 4))
                cv2.line(img, p0, p1, tuple(v * (1 - f0) ** 1.3 for v in c), max(1, int(wid * (1 - 0.7 * f0))), cv2.LINE_AA, 0)
        else:
            cv2.circle(img, (int(x * 4), int(y * 4)), max(1, int(r * 0.6)), c, -1, cv2.LINE_AA, 0)


def bolt(img, p0, p1, a):
    pts = [np.array(p0, float)]
    n = 14
    for i in range(1, n):
        f = i / n
        q = np.array(p0) * (1 - f) + np.array(p1) * f
        q[1] += rng.normal(0, 9) * math.sin(f * math.pi)
        pts.append(q)
    pts.append(np.array(p1, float))
    P = np.int32([[p[0] * 4, p[1] * 4] for p in pts])
    cv2.polylines(img, [P], False, tuple(v * a for v in (1.0, 0.75, 0.5)), 12, cv2.LINE_AA, 0)
    cv2.polylines(img, [P], False, tuple(v * a for v in (1.0, 0.95, 0.9)), 4, cv2.LINE_AA, 0)


def backdrop():
    ys = np.linspace(0, 1, H)[:, None, None]
    bg = (np.array([0.28, 0.23, 0.20]) * (1 - ys) + np.array([0.12, 0.10, 0.09]) * ys) * np.ones((H, W, 3))
    bg[int(H * 0.78):] = np.array([0.11, 0.14, 0.13])
    return bg.astype(np.float32)


def palm_panel(e):
    S = T.STYLES[e]
    k = W / 420.0
    to_px = lambda x, z: (40 + x * k, H * 0.78 - z * k)
    P, frames, dt = [], [], 1 / FPS
    strikes = [(1.0, 200.0), (3.5, 300.0)]
    flash = []
    bg = backdrop()
    for fi in range(int(SECS * FPS)):
        t = fi * dt
        for ts, reach in strikes:
            if ts <= t < ts + 0.28:   # (the gust flown out of the palm: it sheds its layers as it goes)
                f0, f1 = (t - ts) / 0.28, min(1.0, (t + dt - ts) / 0.28)
                for L in S['gust']:
                    for _ in range(int(L[1] * dt * 1.6)):   # (born along the stretch the gust crossed this frame, not in clumps)
                        at = (20 + reach * rng.uniform(f0, f1), 110 + rng.normal(0, 6))
                        P.append(spawn(L, at, 0.0, L[6] * 3.0, SPREAD[e], k * 0.9))
            if abs(t - ts) < dt / 2:
                flash.append((t, reach))
        for q in P:
            q['age'] += dt; q['v'] *= math.exp(-1.6 * dt); q['v'][1] += q['rise'] * dt; q['at'] = q['at'] + q['v'] * dt
        P = [q for q in P if q['age'] < q['life']]
        img = np.zeros((H * 4, W * 4, 3), np.float32)
        draw(img, P, to_px)
        for (tf, reach) in flash:
            age = t - tf
            if e == 'shock' and age < 0.22:
                bolt(img, (to_px(20, 110)[0], to_px(20, 110)[1]), to_px(reach, 105), 1 - age / 0.22)
        glow = cv2.resize(img, (W, H), interpolation=cv2.INTER_AREA)
        glow = glow + cv2.GaussianBlur(glow, (0, 0), 6) * 0.8
        fr = bg.copy()
        hx, hy = to_px(10, 110)
        cv2.fillPoly(fr, [np.int32([(hx - 30, hy - 14), (hx + 6, hy - 20), (hx + 16, hy - 8), (hx + 16, hy + 10), (hx + 4, hy + 18), (hx - 30, hy + 12)])], (0.15, 0.16, 0.18))
        zx, zg = to_px(200, 0)
        cv2.ellipse(fr, (int(zx), int(zg - 158)), (11, 12), 0, 0, 360, (0.20, 0.23, 0.22), -1, cv2.LINE_AA)
        cv2.rectangle(fr, (int(zx - 16), int(zg - 146)), (int(zx + 16), int(zg - 70)), (0.18, 0.21, 0.20), -1)
        cv2.rectangle(fr, (int(zx - 12), int(zg - 70)), (int(zx + 12), int(zg)), (0.16, 0.18, 0.17), -1)
        out = np.clip(fr + glow, 0, 1)
        frames.append((out, 'palm strike - 2 m' if t < 3.4 else 'palm strike - Legendary 3 m'))
    return frames


def hand_panel(e):
    S = T.STYLES[e]
    k = W / 70.0
    c = (W / 2, H / 2)
    to_px = lambda x, z: (c[0] + x * k, c[1] - z * k)
    P, frames, dt = [], [], 1 / FPS
    owe = [0.0] * len(S['hand'])
    for fi in range(int(SECS * FPS)):
        for i, L in enumerate(S['hand']):
            owe[i] += L[1] * dt
            while owe[i] >= 1:
                owe[i] -= 1
                a = rng.uniform(0, 2 * math.pi)
                q = spawn(L, (5 * math.cos(a), 5 * math.sin(a) * 0.6 - 40 / k), a, L[6] * 1.0, 0.6, k * 0.45)
                P.append(q)
        for q in P:
            q['age'] += dt; q['v'] *= math.exp(-1.2 * dt); q['v'][1] += q['rise'] * dt; q['at'] = q['at'] + q['v'] * dt
        P = [q for q in P if q['age'] < q['life']]
        img = np.zeros((H * 4, W * 4, 3), np.float32)
        draw(img, P, to_px)
        glow = cv2.resize(img, (W, H), interpolation=cv2.INTER_AREA)
        glow = glow + cv2.GaussianBlur(glow, (0, 0), 5) * 0.7
        fr = np.full((H, W, 3), 0.07, np.float32)
        cv2.ellipse(fr, (int(c[0]), int(c[1] + 40)), (70, 95), 0, 0, 360, (0.20, 0.17, 0.15), -1, cv2.LINE_AA)   # (the palm, open)
        for j, dx in enumerate((-48, -18, 12, 42)):
            cv2.ellipse(fr, (int(c[0] + dx), int(c[1] - 70 - (j % 2) * 10)), (13, 42), 0, 0, 360, (0.19, 0.16, 0.14), -1, cv2.LINE_AA)
        out = np.clip(fr + glow, 0, 1)
        frames.append((out, 'the casting hand, held'))
    return frames


def main(out, elems):
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W * 2}x{H + 60}', '-r', str(FPS), '-i', '-',
                           '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    for n, e in enumerate(elems, 1):
        A, B = palm_panel(e), hand_panel(e)
        for (a, ta), (b, tb) in zip(A, B):
            fr = np.zeros((H + 60, W * 2, 3), np.uint8)
            fr[:H] = (np.hstack([a, b]) * 255).astype(np.uint8)
            cv2.putText(fr, ta, (14, 28), 0, 0.6, (215, 215, 215), 1, cv2.LINE_AA)
            cv2.putText(fr, tb, (W + 14, 28), 0, 0.6, (215, 215, 215), 1, cv2.LINE_AA)
            cv2.putText(fr, f'{n}  {LABEL[e]}', (14, H + 40), 0, 0.9, (200, 225, 235), 2, cv2.LINE_AA)
            ff.stdin.write(fr.tobytes())
    ff.stdin.close(); ff.wait()


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2:] or list(T.STYLES))
