"""(Noah, Dec 20: the Apocalypse stand-ins remade - "fine high quality particles at 60fps ... slight motion blur") each of
tools/impactfx.py's EFFECTS drawn frame by frame from the numbers its game particles use: a three-quarter view at a zombie's scale
(the grey figure is one of the dead, 1.8 m), 60 fps, the fast streaks with their tails and every particle blurred over its last
1/120 s. Numbered cards so he can answer by number.

    python3 tools/impactpreview.py <out.mp4> [name ...]
"""
import math, os, pathlib, subprocess, sys
import numpy as np, cv2

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import impactfx as F

W, H, FPS, SS = 1280, 720, 60, 2          # (drawn at 2x, then shrunk: clean edges)
DRAG = {F.SPARK: 1.6, F.GLINT: 1.2, F.STREAK: 2.4, F.SHARD: 1.2, F.FLAME: 1.8, F.MIST: 1.4, F.SMOKE: 1.6}
rng = np.random.default_rng(1220)


def project(p, k, cam):
    # three-quarter view: x across, y into the screen, z up; a little from above
    x, y, z = p
    yaw, pitch, dist, cx, cy, ppu = cam
    cxw = x * math.cos(yaw) - y * math.sin(yaw)
    cyw = x * math.sin(yaw) + y * math.cos(yaw)
    depth = dist + cyw * math.cos(pitch) + z * math.sin(pitch)
    sy = z * math.cos(pitch) - cyw * math.sin(pitch)
    f = dist / max(depth, 50.0)
    return cx + cxw * ppu * f, cy - sy * ppu * f, f


def spawn(e, k):
    P = []
    for li, ly in enumerate(e['layers']):
        window = ly['once'] if ly['once'] else e['secs'] - 0.4
        n = int(ly['rate'] * window)
        for i in range(n):
            pt = ly['pts'][rng.integers(len(ly['pts']))]
            sp = max(0.0, rng.normal(ly['speed'], ly['spv'] * 0.5))
            P.append(dict(l=ly, born=rng.uniform(0, window) + 0.15, p0=np.array(pt[:3]) * k, d=np.array(pt[3:]),
                          sp=sp * k, life=max(0.05, rng.normal(ly['life'], ly['lv'] * 0.5)),
                          size=max(0.15, rng.normal(ly['size'], ly['sv'] * 0.5)) * F.SIZEK * e.get('sizek', 1.0) * k, rot=rng.uniform(0, 6.28)))
    return P


def pos(q, t):
    ly = q['l']
    dr = DRAG[ly['kit']]
    s = (1 - math.exp(-dr * t)) / dr
    p = q['p0'] + q['d'] * q['sp'] * s
    p = p + np.array([0, 0, 0.5 * ly['rise'] * t * t * (1.0 if ly['rise'] < 0 else 0.6)])
    return p


def draw_frame(e, P, t, k, cam, bg, fig):
    img = bg.copy()
    add = np.zeros((H * SS, W * SS, 3), np.float32)
    ma = np.zeros((H * SS, W * SS), np.float32)
    mc = np.zeros((H * SS, W * SS, 3), np.float32)
    for q in P:
        a = t - q['born']
        if a < 0 or a > q['life']: continue
        ly = q['l']
        f = a / q['life']
        al = ly['alpha'] * (f / 0.10 if f < 0.10 else (1 - f) / 0.45 if f > 0.55 else 1.0)
        if al <= 0.01: continue
        p = pos(q, a)
        x, y, s = project(p, k, cam)
        r = q['size'] * (1 + (ly['end'] - 1) * f) * s * cam[5] * SS
        col = np.array(ly['col'][::-1], np.float32)
        kit = ly['kit']
        if kit in (F.MIST, F.SMOKE):
            # soft, wispy: drawn on their own layer, blended over (never added light), a stretched ellipse turning slowly
            ax = (max(2, int(r * 1.5)), max(1, int(r * 0.35)))   # (thin wisps, never round blobs)
            w = al * (0.30 if kit == F.MIST else 0.40)
            ang = math.degrees(q['rot'] + a * 0.6)
            cv2.ellipse(ma, (int(x * SS), int(y * SS)), ax, ang, 0, 360, w, -1, cv2.LINE_AA)
            cv2.ellipse(mc, (int(x * SS), int(y * SS)), ax, ang, 0, 360, (col * 0.9 * w).tolist(), -1, cv2.LINE_AA)
            continue
        if kit == F.FLAME:
            # a tongue of flame: thick at its root, tapering to a point as it licks up
            p1 = pos(q, max(0.0, a - 0.07))
            x1, y1, _ = project(p1, k, cam)
            tip = (x1 + (x1 - x) * 0.2, y1 - r * 2.2 / SS)
            c = col * al * 0.75 * (1.25 - 0.5 * f)
            for i in range(6):
                f0, f1 = i / 6, (i + 1) / 6
                a0 = (int((x + (tip[0] - x) * f0) * SS), int((y + (tip[1] - y) * f0) * SS))
                a1 = (int((x + (tip[0] - x) * f1) * SS), int((y + (tip[1] - y) * f1) * SS))
                cv2.line(add, a0, a1, (c * (1 - 0.6 * f0)).tolist(), max(1, int(r * 0.55 * (1 - f0))), cv2.LINE_AA)
            continue
        # fine light: a tail along its flight - the streaks long (their strip), the rest a slight blur of their last 1/120 s
        tail = 0.035 if kit == F.STREAK else 0.0083
        p1 = pos(q, max(0.0, a - tail))
        x1, y1, _ = project(p1, k, cam)
        c = col * al * (2.2 if kit in (F.STREAK, F.SPARK, F.GLINT) else 1.4)
        th = max(1, int(r * (0.55 if kit == F.STREAK else 0.9)))
        cv2.line(add, (int(x * SS), int(y * SS)), (int(x1 * SS), int(y1 * SS)), c.tolist(), th, cv2.LINE_AA)
        if kit == F.SHARD:
            cv2.circle(add, (int(x * SS), int(y * SS)), max(1, int(r * 0.6)), (c * 1.2).tolist(), -1, cv2.LINE_AA)
    if ma.any():   # (the mist and smoke over the ground, soft-edged: blurred a touch, then laid over)
        ma = cv2.GaussianBlur(ma, (0, 0), 3 * SS); mc = cv2.GaussianBlur(mc, (0, 0), 3 * SS)
        aa = np.clip(ma, 0, 1)[..., None]
        img = img * (1 - aa) + mc / np.maximum(ma, 1e-4)[..., None] * aa
    glow = cv2.GaussianBlur(cv2.resize(add, (W // 2, H // 2)), (0, 0), 6)
    out = img + add + cv2.resize(glow, (W * SS, H * SS)) * 0.6
    out = cv2.resize(out, (W, H), interpolation=cv2.INTER_AREA)
    return np.clip(out * 255, 0, 255).astype(np.uint8)


def backdrop(cam, k):
    ys = np.linspace(0, 1, H * SS)[:, None, None]
    bg = (np.array([0.20, 0.17, 0.15]) * (1 - ys) + np.array([0.08, 0.075, 0.07]) * ys) * np.ones((H * SS, W * SS, 3))
    bg = bg.astype(np.float32)
    # the ground: a faint grid at 1 m (70 units) so the reach reads
    for g in range(-12, 13):
        for a, b in (((g * 70, -840, 0), (g * 70, 840, 0)), ((-840, g * 70, 0), (840, g * 70, 0))):
            x0, y0, _ = project(np.array(a), 1, cam); x1, y1, _ = project(np.array(b), 1, cam)
            cv2.line(bg, (int(x0 * SS), int(y0 * SS)), (int(x1 * SS), int(y1 * SS)), (0.13, 0.12, 0.11), SS, cv2.LINE_AA)
    return bg


def figure(img, cam, at=(120, 60, 0)):
    # one of the dead for scale: a grey silhouette 128 units (1.8 m) tall
    pts = [(0, 0, 128), (0, 0, 75), (-10, 0, 0), (0, 0, 75), (10, 0, 0), (0, 0, 112), (-22, 0, 80), (0, 0, 112), (22, 0, 80)]
    P = [project(np.array(at) + np.array(p), 1, cam)[:2] for p in pts]
    c = (0.28, 0.28, 0.28)
    for i in range(0, len(P) - 1):
        if i in (2, 4, 6): continue
        cv2.line(img, (int(P[i][0] * SS), int(P[i][1] * SS)), (int(P[i + 1][0] * SS), int(P[i + 1][1] * SS)), c, 7 * SS, cv2.LINE_AA)
    hx, hy, s = project(np.array(at) + np.array((0, 0, 136)), 1, cam)
    cv2.circle(img, (int(hx * SS), int(hy * SS)), int(10 * s * cam[5] * SS), c, -1, cv2.LINE_AA)


def card(name, i, e, seconds=1.2):
    frames = []
    for f in range(int(seconds * FPS)):
        a = min(1.0, f / 12) * min(1.0, (seconds * FPS - f) / 12)
        img = np.zeros((H, W, 3), np.uint8)
        cv2.putText(img, f'{i}', (W // 2 - 40, H // 2 - 40), cv2.FONT_HERSHEY_DUPLEX, 3.0, (int(200 * a),) * 3, 4, cv2.LINE_AA)
        cv2.putText(img, e['title'], (W // 2 - 14 * len(e['title']) // 2 - 60, H // 2 + 40), cv2.FONT_HERSHEY_DUPLEX, 1.2, (int(230 * a),) * 3, 2, cv2.LINE_AA)
        cv2.putText(img, e['who'], (W // 2 - 7 * len(e['who']), H // 2 + 90), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (int(160 * a),) * 3, 1, cv2.LINE_AA)
        frames.append(img)
    return frames


def render(name, i, outdir):
    e = F.EFFECTS[name]
    k = e.get('view_k', 1.0)   # (the size the game draws it at: the bursts at about half, the blizzard 3.2x)
    ground = e.get('ground', False)
    origin_z = 0 if ground else 80
    P = spawn(e, k)
    for q in P: q['p0'] = q['p0'] + np.array([0, 0, origin_z])
    # framed to what it really reaches (its particles' 95th-percentile distance), and never smaller than the zombie beside it
    ext = [np.linalg.norm(pos(q, q['life'] * 0.8)[:2]) for q in P[::7]] + [np.abs(pos(q, q['life'] * 0.8)[2]) for q in P[::7]]
    reach = max(float(np.percentile(ext, 95)), 150.0 if ground else 70.0)
    cam = (math.radians(-28), math.radians(18), 900.0, W * 0.5, H * (0.66 if ground else 0.58), (H * 0.36) / reach)
    bg = backdrop(cam, k)
    figure(bg, cam, (min(reach * 0.8, 400), 60, 0) if ground else (0, 30, -48))   # (a burst lands on the zombie's chest)
    path = outdir / f'{i:02d}_{name}.mp4'
    pr = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                           '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', str(path)], stdin=subprocess.PIPE)
    for fr in card(name, i, e): pr.stdin.write(fr.tobytes())
    reps = 1 if e.get('loop') else 2
    for rep in range(reps):
        for f in range(int((e['secs'] + 0.3) * FPS)):
            img = draw_frame(e, P, f / FPS, k, cam, bg, None)
            cv2.putText(img, f"{i}  {e['title']}", (24, 40), cv2.FONT_HERSHEY_DUPLEX, 0.8, (210, 210, 210), 1, cv2.LINE_AA)
            pr.stdin.write(img.tobytes())
    pr.stdin.close(); pr.wait()
    return path


if __name__ == '__main__':
    out = pathlib.Path(sys.argv[1])
    names = sys.argv[2:] or list(F.EFFECTS)
    tmp = out.parent / 'impact_parts'
    tmp.mkdir(parents=True, exist_ok=True)
    parts = []
    for n in names:
        i = list(F.EFFECTS).index(n) + 1
        parts.append(render(n, i, tmp))
        print('drew', n, flush=True)
    lst = tmp / 'list.txt'
    lst.write_text(''.join(f"file '{p.resolve()}'\n" for p in parts))
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', str(lst), '-c', 'copy', str(out)], check=True)
    print('wrote', out)
