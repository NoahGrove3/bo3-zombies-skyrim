"""(Noah, Dec 14: "make sure the preview of it shows the look animation effects on the actual weapon and for each weapon tier"; 23:00:
"Make sure all the previews are animated how they would be in-game") a weapon's blade particles played over its own model, for the
board: the model drawn once from the front (tools/turntable.py, its glow map lit), then the very particles the game sheds - their
numbers read straight from src/WeaponFx.cpp kSpecs, so the clip and the game can't drift apart - born on its emitter nodes
(tools/outlineweapon.py emitter_lines) and moved frame by frame: calm for 2 s, then in a fight with a swing up and back, so they trail.
A class weapon shows its four tiers side by side (Base, I, II, Legendary). The flames are a drawn stand-in for Skyrim's own fire
flipbook (fxfireanim04loop is not in this workspace).

    python3 tools/emitpreview.py weapon <key> <out.mp4>
    python3 tools/emitpreview.py javelin_impact <out.mp4>     the Spectral Javelin thrown: its wake, then its Spectral shatter"""
import math, pathlib, re, subprocess, sys, tempfile
import numpy as np
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import turntable as tt

TMP = pathlib.Path(tempfile.gettempdir())
TEX = ROOT / 'assets/fx/Textures/CurseOfAlduin'
# key: its model in game (as kSpecs names it), its glow map, tiers shown (class weapons 4, wonders 1)
WEAPONS = {
    'bane': ('curseofalduin\\wonder\\bane.nif', TEX / 'wonder/bane_g.dds', 1, "Alduin's Bane"),
    'sickle': ('curseofalduin\\classweap\\sickle.nif', TEX / 'ref/sickle_0_g.dds', 4, "Herbalist's Sickle"),
    'necroscythe': ('curseofalduin\\classweap\\staff.nif', TEX / 'classweap/staff_g.dds', 4, "Necromancer's Scythe"),
    'bonegreatblade': ('curseofalduin\\classweap\\soulcaller.nif', TEX / 'classweap/soulcaller_g.dds', 1, "Bonelord's Greatblade"),
    'javelin': ('curseofalduin\\wyrmspine\\wyrmspine.nif', TEX / 'wyrmspine/wyrmspine_g.dds', 1, 'Spectral Javelin'),
}
F = r'(-?[\d.]+)f?'


def specs():
    """kSpecs and the javelin's own styles, read from src/WeaponFx.cpp"""
    src = (ROOT / 'src/WeaponFx.cpp').read_text()
    def style(t):
        n = [float(x) for x in re.findall(r'-?\d+(?:\.\d+)?', t)]
        return dict(kind=int(n[0]), minTier=int(n[1]), idle=n[2], fight=n[3], edge=n[4], life0=n[5], life1=n[6], size0=n[7], size1=n[8],
                    up0=n[9], up1=n[10], side=n[11], lift=n[12], drag=n[13], wander=n[14], alpha=n[15], bright=n[16], c0=n[17:20], c1=n[20:23])
    out = {}
    for m in re.finditer(r'\{ "([^"]+)", (\d+), \{\n(.*?)\} \} \},', src, re.S):
        out[m.group(1).replace('\\\\', '\\')] = [style(l.strip().strip(',')) for l in m.group(3).strip().split('\n') if l.strip().startswith('{')]
    for nm in ('kShard', 'kSpark', 'kWisp', 'kGlint', 'kWakeMote', 'kWakeMist'):
        out[nm] = style(re.search(r'constexpr Style ' + nm + r'\{(.*?)\};', src).group(1))
    return out


def render(npz, glowtex, size):
    parts = tt.load(npz)
    A = np.concatenate([p['V'][np.unique(p['F'])] for p in parts]); r = np.linalg.norm(A[:, [0, 2]], axis=1).max()
    hgt = A[:, 1].max() - A[:, 1].min()
    box = (-r, A[:, 1].min(), r, A[:, 1].max() + 0.25 * hgt)   # (room above for what rises off it)
    img = tt.draw(parts, 0.0, size, box=box).astype(np.float32) / 255
    G = np.asarray(Image.open(glowtex).convert('RGB'), np.float32) / 255
    tt._T[pathlib.Path(str(glowtex))] = G
    gp = [dict(p, tex=np.array([str(glowtex)]), tint=np.ones(3), glow=0.0) for p in parts]
    gimg = tt.draw(gp, 0.0, size, box=box, bg=(0, 0, 0)).astype(np.float32) / 255
    k = (size - 40) / max(box[2] - box[0], box[3] - box[1])   # (as tools/turntable.py draw places it)
    ox = (size - (box[2] - box[0]) * k) / 2; oy = (size - (box[3] - box[1]) * k) / 2
    to_px = lambda x, y: ((x - box[0]) * k + ox, size - ((y - box[1]) * k + oy))
    return np.clip(img + gimg * 1.6, 0, 1.5), to_px, k


def sprites(rng):
    def one(kind, n=64):
        yy, xx = (np.mgrid[0:n, 0:n].astype(np.float32) - (n - 1) / 2) / (n / 2)
        r = np.hypot(xx, yy)
        if kind == 0: return np.clip(1 - (r - 0.19) / 0.06, 0, 1) + 0.35 * np.exp(-np.maximum(r - 0.19, 0) / 0.14) * (r < 1)
        if kind == 1:
            yy2 = (yy + 1) / 2
            w = 0.45 * (1 - yy2) ** 0.6 * (1 + 0.25 * np.sin(yy2 * 9 + rng.uniform(0, 6)))
            return np.clip(1 - np.abs(xx + 0.15 * np.sin(yy2 * 5 + rng.uniform(0, 6))) / np.maximum(w, 1e-3), 0, 1) ** 0.7 * np.clip(yy2 * 4, 0, 1)
        return None
    def atlas(name, i, n=64):
        f = np.asarray(Image.open(ROOT / f'build/bladeemit/{name}.dds.png').convert('RGBA'), np.float32)[..., 3] / 255
        h = f.shape[0] // 2
        return np.asarray(Image.fromarray(f[(i // 2) * h:(i // 2 + 1) * h, (i % 2) * h:(i % 2 + 1) * h]).resize((n, n)), np.float32)
    glint = np.asarray(Image.open(ROOT / 'build/bladeemit/pe_glint.dds.png').convert('RGBA'), np.float32)[..., 3] / 255
    return {0: [one(0)], 1: [one(1) for _ in range(8)], 2: [atlas('pe_smoke', i) for i in range(4)], 3: [atlas('pe_smoke', i) for i in range(4)],
            4: [atlas('pe_shard', i) for i in range(4)], 5: [np.asarray(Image.fromarray(glint).resize((128, 128)), np.float32)]}


def look(S, q):
    """its size, colour and opacity now - as src/WeaponFx.cpp EmitTick"""
    t = q['age'] / q['life']; hot = 1 - t; mix = 1 - hot * hot
    col = np.array(S['c0']) + (np.array(S['c1']) - np.array(S['c0'])) * mix
    k = S['kind']
    if k == 5: return q['size'] * (0.6 + 0.4 * t), col, S['alpha'] * (1 - t)
    if k in (0, 4): return q['size'] * (1 - 0.6 * t), col, S['alpha'] * (1 if t < 0.7 else (1 - t) / 0.3) * (0.75 + 0.25 * math.sin(q['seed'] * 7 + q['age'] * 40))
    if k == 1: return q['size'] * (0.6 + 1.6 * t if t < 0.25 else 1 - 0.45 * (t - 0.25) / 0.75), np.array([1.0, 0.55 - 0.3 * t, 0.15 - 0.1 * t]), S['alpha'] * (t / 0.15 if t < 0.15 else 1 - (t - 0.15) / 0.85)
    return q['size'] * (1 + (S['size1'] - 1) * t), col, S['alpha'] * (t / 0.2 if t < 0.2 else 1 - (t - 0.2) / 0.8)


def move(S, q, dt):
    q['age'] += dt
    ph = q['seed'] + q['age'] * 3.1
    q['v'][0] += math.sin(ph) * S['wander'] * dt; q['v'][1] += math.cos(ph * 1.3) * S['wander'] * dt; q['v'][2] += S['lift'] * dt
    q['v'] *= math.exp(-S['drag'] * dt); q['at'] = q['at'] + q['v'] * dt


def draw(frame, glow, parts, spr, to_px, k, size=None):
    """each particle on the frame: smoke laid over, the rest its light added (as the game blends them)"""
    for S, q in sorted(parts, key=lambda sq: sq[0]['kind'] not in (2, 3)):
        sz, col, al = look(S, q)
        px, py = to_px(q['at'][0], q['at'][2])
        n = max(2, int(round(sz * k)))
        if n > 600: continue
        src = spr[S['kind']][q['spr'] % len(spr[S['kind']])]
        s_ = np.asarray(Image.fromarray(src).resize((n, n), Image.BILINEAR), np.float32) * max(0.0, al)
        x0, y0 = int(px - n / 2), int(py - (n * 0.8 if S['kind'] == 1 else n / 2))
        xa, ya, xb, yb = max(0, x0), max(0, y0), min(frame.shape[1], x0 + n), min(frame.shape[0], y0 + n)
        if xb <= xa or yb <= ya: continue
        s = s_[ya - y0:yb - y0, xa - x0:xb - x0, None]
        if S['kind'] == 2: frame[ya:yb, xa:xb] = frame[ya:yb, xa:xb] * (1 - s) + col * s
        else: glow[ya:yb, xa:xb] += s * col * S['bright']


def weapon(key, out, size=560, fps=30, secs=5.0):
    model, glowtex, tiers, title = WEAPONS[key]
    SP = specs()[model]
    base, to_px, k = render(TMP / f'{key}_outline.npz', glowtex, size)
    E = np.load(TMP / f'{key}_emitters.npy')   # kind (0 edge, 1 glowing), x, through, up
    edge = E[E[:, 0] == 0][:, 1:]; hot = E[E[:, 0] == 1][:, 1:]
    rng = np.random.default_rng(7); spr = sprites(rng)
    tiers_ = [0, 1, 2, 3] if tiers == 4 else [3]
    names = ['Base', 'Tier I', 'Tier II', 'Legendary'] if tiers == 4 else [title]
    state = [dict(parts=[], owed=[0.0] * len(SP)) for _ in tiers_]
    pivot = to_px(0.0, 0.0)
    fill = tuple(int(c) for c in (np.clip(base[3, 3], 0, 1) * 255))
    work = ROOT / 'build' / 'emitpreview' / key; work.mkdir(parents=True, exist_ok=True)
    for f_ in work.glob('*.jpg'): f_.unlink()
    from PIL import ImageDraw, ImageFont
    try: font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 18)
    except Exception: font = None
    dt = 1 / fps
    for fi in range(int(secs * fps)):
        t = fi * dt
        fight = t >= 2.0
        sw = min(1.0, max(0.0, (t - 3.0) / 0.35)); sw2 = min(1.0, max(0.0, (t - 3.6) / 0.35))
        ang = math.radians(-55) * (math.sin(sw * math.pi / 2) - math.sin(sw2 * math.pi / 2))
        swing = 3.0 < t < 4.0
        ca, sa = math.cos(ang), math.sin(ang)
        rot = lambda p: np.array([p[0] * ca - p[2] * sa, p[1], p[0] * sa + p[2] * ca])
        panels = []
        for ti, tier in enumerate(tiers_):
            st = state[ti]
            for si, S in enumerate(SP):
                if tier < S['minTier']: continue
                st['owed'][si] += (S['fight'] if fight else S['idle']) * (1.6 if swing else 1.0) * dt
                while st['owed'][si] >= 1:
                    st['owed'][si] -= 1
                    use_edge = len(edge) and (not len(hot) or rng.random() < S['edge'])
                    src = edge if use_edge else hot
                    e = rot(src[rng.integers(len(src))])
                    a, sd = rng.uniform(0, 6.2832), rng.uniform(0, S['side'])
                    st['parts'].append((S, dict(at=e + rng.uniform(-0.6, 0.6, 3), v=np.array([math.cos(a) * sd, math.sin(a) * sd, rng.uniform(S['up0'], S['up1'])]),
                                                age=0.0, life=rng.uniform(S['life0'], S['life1']), size=S['size0'] * rng.uniform(0.7, 1.3), seed=rng.uniform(0, 100), spr=int(rng.integers(8)))))
            alive = []
            for S, q in st['parts']:
                move(S, q, dt)
                if q['age'] < q['life']: alive.append((S, q))
            st['parts'] = alive
            frame = np.asarray(Image.fromarray((np.clip(base, 0, 1) * 255).astype(np.uint8)).rotate(math.degrees(ang), resample=Image.BICUBIC, center=pivot, fillcolor=fill), np.float32) / 255
            glow = np.zeros_like(frame)
            draw(frame, glow, st['parts'], spr, to_px, k, size)
            im = Image.fromarray((np.clip(frame + glow, 0, 1) * 255).astype(np.uint8))
            d = ImageDraw.Draw(im)
            d.text((14, 10), names[ti] + ('  -  in a fight' if fight else '  -  calm'), fill=(235, 225, 205), font=font)
            panels.append(np.asarray(im))
        Image.fromarray(np.concatenate(panels, 1)).save(work / f'{fi:04d}.jpg', quality=92)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(fps), '-i', str(work / '%04d.jpg'), '-c:v', 'libx264', '-preset', 'veryfast',
                    '-pix_fmt', 'yuv420p', '-crf', '21', '-vf', 'scale=trunc(iw/2)*2:trunc(ih/2)*2', str(out)], check=True)
    print(out)


def javelin_impact(out, W=960, H=540, fps=30, secs=2.4, slow=1.0):
    """seen from the side: the javelin flies in from the left shedding its wake, strikes the ground 6 m out, and shatters (a mid
    charge's burst, 3 m), then its wisps rise and settle"""
    SP = specs(); rng = np.random.default_rng(3); spr = sprites(rng)
    k = W / 700.0                                    # (px per unit: 700 units, 10 m, across the frame)
    to_px = lambda x, z: (x * k + 40, H - 60 - z * k)
    ji = tt.draw(tt.load(TMP / 'javelin_outline.npz'), 0.0, 600, bg=(1.0, 0.0, 1.0))
    a_ = 255 - (((ji[..., 0] > 240) & (ji[..., 1] < 20) & (ji[..., 2] > 240)) * 255).astype(np.uint8)
    jav = Image.fromarray(np.dstack([ji, a_])).crop(Image.fromarray(a_).getbbox())
    work = ROOT / 'build' / 'emitpreview' / 'javelin_impact'; work.mkdir(parents=True, exist_ok=True)
    for f_ in work.glob('*.jpg'): f_.unlink()
    parts, owed = [], [0.0, 0.0]
    p = np.array([-60.0, 0.0, 170.0]); v = np.array([1300.0, 0.0, -420.0]); flying = True
    ring = None; dt = slow / fps
    radius = 170 + 280 * 0.5
    bg = np.zeros((H, W, 3), np.float32); bg[:] = (0.15, 0.16, 0.18)
    bg[H - 60:] = (0.22, 0.24, 0.2)
    for fi in range(int(secs * fps)):
        if flying:
            v[2] -= 260 * dt; p = p + v * dt
            owed[0] += 140 * dt; owed[1] += 45 * dt
            for i, nm in ((0, 'kWakeMote'), (1, 'kWakeMist')):
                S = SP[nm]
                while owed[i] >= 1:
                    owed[i] -= 1
                    jit = rng.uniform(-3, 3, 3) if i == 0 else 0
                    vv = v * (0.05 if i == 0 else 0.03) + (np.array([rng.uniform(-40, 40), rng.uniform(-40, 40), rng.uniform(-20, 40)]) if i == 0 else 0)
                    parts.append((S, dict(at=p - v * 0.04 * rng.random() + jit, v=np.array(vv, float), age=0.0, life=rng.uniform(S['life0'], S['life1']),
                                          size=S['size0'] * rng.uniform(0.7, 1.3), seed=rng.uniform(0, 100), spr=int(rng.integers(8)))))
            if p[2] <= 0:
                flying = False; at = np.array([p[0], 0, 0.0]); sp = min(1100, max(450, radius * 2.4))
                S = SP['kGlint']; parts.append((S, dict(at=at + [0, 0, 30], v=np.zeros(3), age=0.0, life=0.15, size=S['size0'], seed=0, spr=0)))
                for nm, cnt in (('kShard', 36), ('kSpark', 40)):
                    S = SP[nm]
                    for _ in range(cnt):
                        a = rng.uniform(0, 6.2832); up = rng.uniform(0.15 if nm == 'kShard' else 0.1, 0.9 if nm == 'kShard' else 1.0); s = sp * rng.uniform(0.5, 1.0) if nm == 'kShard' else sp * rng.uniform(0.7, 1.3)
                        f_ = (1 - up * 0.5) if nm == 'kShard' else 1
                        parts.append((S, dict(at=at + [0, 0, 25], v=np.array([math.cos(a) * s * f_, math.sin(a) * s * f_, s * up]), age=0.0, life=rng.uniform(S['life0'], S['life1']),
                                              size=S['size0'] * rng.uniform(0.7, 1.3), seed=rng.uniform(0, 100), spr=int(rng.integers(8)))))
                S = SP['kWisp']
                for _ in range(10):
                    a = rng.uniform(0, 6.2832); r = rng.uniform(0, radius * 0.6)
                    parts.append((S, dict(at=at + [math.cos(a) * r, math.sin(a) * r, 10], v=np.array([0, 0, rng.uniform(30, 70)]), age=0.0, life=rng.uniform(S['life0'], S['life1']),
                                          size=S['size0'] * rng.uniform(0.7, 1.3), seed=rng.uniform(0, 100), spr=int(rng.integers(4)))))
                ring = [at, 0.0]
        alive = []
        for S, q in parts:
            move(S, q, dt)
            if q['age'] < q['life']: alive.append((S, q))
        parts = alive
        frame = bg.copy(); glow = np.zeros_like(frame)
        if ring is not None and ring[1] <= 0.4:   # the shock ring, seen from a little above: a thin ellipse racing out
            ring[1] += dt; kk = min(1, ring[1] / 0.32); e = 1 - (1 - kk) ** 2; rr = radius * (0.1 + 0.9 * e)
            cx, cy = to_px(ring[0][0], 6)
            yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
            d = np.hypot((xx - cx) / (rr * k), (yy - cy) / (rr * k * 0.22))
            band = np.exp(-((d - 1) / 0.035) ** 2) * (1 - kk) * 1.2
            glow += band[..., None] * np.array([0.6, 0.88, 1.0])
        draw(frame, glow, parts, spr, to_px, k, max(W, H))
        im = Image.fromarray((np.clip(frame + glow, 0, 1) * 255).astype(np.uint8))
        if flying and jav is not None:   # the javelin itself, laid along its flight
            jv = jav.resize((int(jav.width * 112 * k / jav.height * 1.0), int(112 * k))).rotate(-90 + math.degrees(math.atan2(v[2], v[0])), expand=True)
            x, y = to_px(p[0], p[2]); im.paste(jv, (int(x - jv.width / 2), int(y - jv.height / 2)), jv)
        im.save(work / f'{fi:04d}.jpg', quality=92)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(fps), '-i', str(work / '%04d.jpg'), '-c:v', 'libx264', '-preset', 'veryfast',
                    '-pix_fmt', 'yuv420p', '-crf', '21', str(out)], check=True)
    print(out)


if __name__ == '__main__':
    if sys.argv[1] == 'weapon': weapon(sys.argv[2], sys.argv[3])
    else: javelin_impact(sys.argv[2], slow=float(sys.argv[3]) if len(sys.argv) > 3 else 1.0)
