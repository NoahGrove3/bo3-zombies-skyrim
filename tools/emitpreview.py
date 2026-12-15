"""(Noah, Dec 14: "make sure the preview of it shows the look animation effects on the actual weapon and for each weapon tier") a weapon's
blade particles played over its own model, for the board: the model drawn once from the front (tools/turntable.py, its glow map lit),
then the same particles the game sheds (src/WeaponFx.cpp EmitTick - the same numbers, copied in STYLES) born on its emitter nodes
(tools/outlineweapon.py emitters=True) and moved frame by frame: calm for 2 s, then in a fight with an upward swing and back, so they
trail. The flames here are a drawn stand-in for Skyrim's own fire flipbook (fxfireanim04loop, not in this workspace).

    python3 tools/emitpreview.py <key> <model.npz> <out.mp4>"""
import math, pathlib, subprocess, sys
import numpy as np
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import turntable as tt

# pool, count, idle, fight, edgeShare, life0, life1, size0, size1, up0, up1, side, lift, drag, wander, alpha, bright, kind (as src/WeaponFx.cpp)
STYLES = {'bane': [
    (64, 16.0, 42.0, 0.35, 0.6, 1.4, 0.9, 0.4, 25.0, 60.0, 14.0, 45.0, 1.4, 70.0, 1.0, 2.2, 0),
    (48, 12.0, 38.0, 0.7, 0.22, 0.45, 2.6, 0.55, 45.0, 75.0, 8.0, 30.0, 3.0, 25.0, 0.85, 1.3, 1),
    (20, 2.5, 7.0, 0.5, 1.2, 2.0, 3.0, 2.2, 18.0, 30.0, 6.0, 10.0, 1.0, 12.0, 0.14, 1.0, 2)]}
GLOW = {'bane': (ROOT / 'assets/fx/Textures/CurseOfAlduin/wonder/bane_g.dds', (1.0, 0.45, 0.12))}


def render(npz, glowtex, size):
    parts = tt.load(npz)
    img = tt.draw(parts, 0.0, size).astype(np.float32) / 255
    # the glow map, sampled by the same UVs on a second pass (its light added)
    G = np.asarray(Image.open(glowtex).convert('RGB'), np.float32) / 255
    gp = [dict(p, tex=np.array([str(glowtex)]), tint=np.ones(3), glow=0.0) for p in parts]
    tt._T[pathlib.Path(str(glowtex))] = G
    gimg = tt.draw(gp, 0.0, size, bg=(0, 0, 0)).astype(np.float32) / 255
    A = np.concatenate([p['V'][np.unique(p['F'])] for p in parts]); r = np.linalg.norm(A[:, [0, 2]], axis=1).max()
    box = (-r, A[:, 1].min(), r, A[:, 1].max()); k = (size - 40) / max(box[2] - box[0], box[3] - box[1])
    ox = (size - (box[2] - box[0]) * k) / 2; oy = (size - (box[3] - box[1]) * k) / 2
    to_px = lambda x, y: ((x - box[0]) * k + ox, size - ((y - box[1]) * k + oy))
    return np.clip(img + gimg * 1.6, 0, 1.5), to_px, k


def sprite(kind, n=64, rng=None):
    yy, xx = (np.mgrid[0:n, 0:n].astype(np.float32) - (n - 1) / 2) / (n / 2)
    r = np.hypot(xx, yy)
    if kind == 0: return np.clip(1 - (r - 0.19) / 0.06, 0, 1) + 0.35 * np.exp(-np.maximum(r - 0.19, 0) / 0.14) * (r < 1)
    if kind == 1:   # a tongue: wide at the foot, drawn to a point above, torn by noise
        yy2 = (yy + 1) / 2
        w = 0.45 * (1 - yy2) ** 0.6 * (1 + 0.25 * np.sin(yy2 * 9 + rng.uniform(0, 6)))
        a = np.clip(1 - np.abs(xx + 0.15 * np.sin(yy2 * 5 + rng.uniform(0, 6))) / np.maximum(w, 1e-3), 0, 1) ** 0.7 * np.clip(yy2 * 4, 0, 1)
        return a
    f = np.asarray(Image.open(ROOT / 'build/bladeemit/pe_smoke.dds.png').convert('RGBA'), np.float32)[..., 3] / 255
    h = f.shape[0] // 2; i = rng.integers(4)
    return np.asarray(Image.fromarray(f[(i // 2) * h:(i // 2 + 1) * h, (i % 2) * h:(i % 2 + 1) * h]).resize((n, n)), np.float32)


def main(key, npz, out, size=720, fps=30, secs=5.0):
    base, to_px, k = render(npz, GLOW[key][0], size)
    E = np.load(pathlib.Path('/tmp') / f'{key}_emitters.npy')   # kind (0 edge, 1 glowing), x, through, up
    edge = E[E[:, 0] == 0][:, 1:]; hot = E[E[:, 0] == 1][:, 1:]
    rng = np.random.default_rng(7)
    sprites = {0: [sprite(0)], 1: [sprite(1, rng=rng) for _ in range(8)], 2: [sprite(2, rng=rng) for _ in range(6)]}
    parts = [[] for _ in STYLES[key]]; owed = [0.0] * 3
    pivot = to_px(0.0, 0.0)
    work = ROOT / 'build' / 'emitpreview' / key; work.mkdir(parents=True, exist_ok=True)
    for f in work.glob('*.jpg'): f.unlink()
    dt = 1 / fps
    for fi in range(int(secs * fps)):
        t = fi * dt
        fight = t >= 2.0
        sw = min(1.0, max(0.0, (t - 3.0) / 0.35)); sw2 = min(1.0, max(0.0, (t - 3.6) / 0.35))
        ang = math.radians(-55) * (math.sin(sw * math.pi / 2) - math.sin(sw2 * math.pi / 2))   # (an upward swing and back, about the grip)
        swing = 3.0 < t < 4.0
        ca, sa = math.cos(ang), math.sin(ang)
        rot = lambda p: np.array([p[0] * ca - p[2] * sa, p[1], p[0] * sa + p[2] * ca])   # (in the blade's plane, about the grip)
        for si, S in enumerate(STYLES[key]):
            count, idle, fgt, eshare, l0, l1, s0, s1, u0, u1, side, lift, drag, wander, alpha, bright, kind = S
            owed[si] += (fgt if fight else idle) * (1.6 if swing else 1.0) * dt
            while owed[si] >= 1:
                owed[si] -= 1
                if len(parts[si]) >= count: parts[si].sort(key=lambda q: -q['age'] / q['life']); parts[si].pop(0)
                src = edge if rng.random() < eshare else hot
                e = rot(src[rng.integers(len(src))])
                a, sd = rng.uniform(0, 6.2832), rng.uniform(0, side)
                parts[si].append(dict(at=np.array([e[0], e[1], e[2]]) + rng.uniform(-0.6, 0.6, 3), v=np.array([math.cos(a) * sd, math.sin(a) * sd, rng.uniform(u0, u1)]),
                                      age=0.0, life=rng.uniform(l0, l1), size=s0 * rng.uniform(0.7, 1.3), seed=rng.uniform(0, 100), spr=rng.integers(len(sprites[kind]))))
            alive = []
            for q in parts[si]:
                q['age'] += dt
                if q['age'] >= q['life']: continue
                ph = q['seed'] + q['age'] * 3.1
                q['v'][0] += math.sin(ph) * wander * dt; q['v'][1] += math.cos(ph * 1.3) * wander * dt; q['v'][2] += lift * dt
                q['v'] *= math.exp(-drag * dt); q['at'] = q['at'] + q['v'] * dt
                alive.append(q)
            parts[si] = alive
        # the model turned with the swing (in the picture's plane, about the grip), the particles over it
        frame = np.asarray(Image.fromarray((np.clip(base, 0, 1) * 255).astype(np.uint8)).rotate(math.degrees(ang), resample=Image.BICUBIC, center=pivot, fillcolor=tuple(int(c) for c in (np.clip(base[3, 3], 0, 1) * 255))), np.float32) / 255
        glow = np.zeros_like(frame)
        for si in (2, 1, 0):
            S = STYLES[key][si]; kind = S[-1]; alpha, bright, s1 = S[15], S[16], S[8]
            for q in parts[si]:
                tq = q['age'] / q['life']
                if kind == 0:
                    sz = q['size'] * (1 - 0.6 * tq); hotk = 1 - tq
                    col = np.array([1.0, 0.25 + 0.65 * hotk * hotk, 0.05 + 0.45 * hotk ** 3])
                    al = alpha * (1 if tq < 0.7 else (1 - tq) / 0.3) * (0.75 + 0.25 * math.sin(q['seed'] * 7 + q['age'] * 40))
                elif kind == 1:
                    sz = q['size'] * (0.6 + 1.6 * tq if tq < 0.25 else 1 - 0.45 * (tq - 0.25) / 0.75)
                    col = np.array([1.0, 0.55 - 0.3 * tq, 0.15 - 0.1 * tq]); al = alpha * (tq / 0.15 if tq < 0.15 else 1 - (tq - 0.15) / 0.85)
                else:
                    sz = q['size'] * (1 + (s1 - 1) * tq); col = np.array([0.5, 0.47, 0.45]); al = alpha * (tq / 0.2 if tq < 0.2 else 1 - (tq - 0.2) / 0.8)
                px, py = to_px(q['at'][0], q['at'][2])
                n = max(2, int(round(sz * k)))
                spr = np.asarray(Image.fromarray(sprites[kind][q['spr']]).resize((n, n), Image.BILINEAR), np.float32) * max(0.0, al)
                x0, y0 = int(px - n / 2), int(py - (n * 0.8 if kind == 1 else n / 2))
                xa, ya, xb, yb = max(0, x0), max(0, y0), min(size, x0 + n), min(size, y0 + n)
                if xb <= xa or yb <= ya: continue
                s = spr[ya - y0:yb - y0, xa - x0:xb - x0, None]
                if kind == 2: frame[ya:yb, xa:xb] = frame[ya:yb, xa:xb] * (1 - s) + col * s
                else: glow[ya:yb, xa:xb] += s * col * bright
        img = np.clip(frame + glow, 0, 1)
        Image.fromarray((img * 255).astype(np.uint8)).save(work / f'{fi:04d}.jpg', quality=92)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(fps), '-i', str(work / '%04d.jpg'), '-c:v', 'libx264', '-preset', 'veryfast',
                    '-pix_fmt', 'yuv420p', '-crf', '20', str(out)], check=True)
    print(out)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3])
