"""(Noah, Dec 16, 20:41: "the other 5 touch spells' palm strikes remade like the wind - preview first") the Spellsword's six palm strikes
side by side, each drawn the way the game would build it - the wind's gust (as approved) beside fire, frost, shock, sun and arcane, each
its own shape (rule 1: "its shape comes from what it is"), out of the palm 2 m at Base, 3 m at Legendary, the struck thrown back:

  Flame   a gout of fire rolling out of the palm - tongues of flame curling up and forward, embers thrown ahead and falling, a scorch
          glowing on the ground under the struck (Skyrim's fire flipbook particles, kit 'flame' + 'spark')
  Frost   a spray of fine ice crystals and cold mist, rime crystals growing along the ground to the struck (kit 'shard' + 'mist')
  Shock   lightning: three jagged bolts forking from the palm to the struck, re-striking, a spray of sparks where they land
          (Gun::LightningArc + kit 'spark')
  Sun     a flare of sunlight: short golden rays out of the palm, motes of light, a starburst of thin rays on the struck (kit 'glint' + 'spark')
  Arcane  thin pale-blue filaments weaving forward like threads, glints along them, a ring of runes flashing where they meet (kit 'glint')
  Gale    as built (tools/galefx.py)

    python3 tools/palmpreview.py <out.mp4>"""
import math, pathlib, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = pathlib.Path(__file__).resolve().parent.parent
PW, PH = 480, 300
FPS, SECS = 30, 6.0
rng = np.random.default_rng(23)
try:
    FONT = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 15)
except Exception:
    FONT = None
K = PW / 420.0
GY = PH * 0.84
to_px = lambda x, z: (34 + x * K, GY - z * K)
HAND = np.array([12.0, 0, 110.0])


def add_streak(layer, q, stretch):
    t = q['age'] / q['life']
    a = q['alpha'] * (t / 0.15 if t < 0.15 else (1 - t) / 0.85)
    if a <= 0.01: return
    h = q['at']; tail = h - q['v'] * stretch
    x0, y0 = to_px(h[0], h[2]); x1, y1 = to_px(tail[0], tail[2])
    w = max(1.0, q['size'] * K * (0.5 + 0.5 * (1 - t) if q.get('shrink') else 0.4 + 0.6 * t))
    pad = int(w * 3 + 4)
    xa, xb = int(max(0, min(x0, x1) - pad)), int(min(PW, max(x0, x1) + pad))
    ya, yb = int(max(0, min(y0, y1) - pad)), int(min(PH, max(y0, y1) + pad))
    if xb <= xa or yb <= ya: return
    img = Image.new('L', (xb - xa, yb - ya), 0)
    d = ImageDraw.Draw(img)
    for i in range(5):
        f0, f1 = i / 5, (i + 1) / 5
        d.line([(x0 - xa + (x1 - x0) * f0, y0 - ya + (y1 - y0) * f0), (x0 - xa + (x1 - x0) * f1, y0 - ya + (y1 - y0) * f1)],
               fill=int(255 * a * (1 - f0) ** 1.3), width=max(1, int(w * (1 - 0.7 * f0))))
    img = img.filter(ImageFilter.GaussianBlur(max(0.5, w * 0.3)))
    layer[ya:yb, xa:xb] += np.asarray(img, np.float32)[..., None] / 255 * np.array(q['col'])


def add_dot(layer, at, r, a, col):
    x, y = to_px(at[0], at[2])
    R = int(r * 3) + 2
    xi, yi = int(x), int(y)
    ya, yb, xa, xb = max(0, yi - R), min(PH, yi + R), max(0, xi - R), min(PW, xi + R)
    if yb <= ya or xb <= xa: return
    yy, xx = np.mgrid[ya:yb, xa:xb]
    layer[ya:yb, xa:xb] += (np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / (2 * r * r)) * a)[..., None] * np.array(col)


def add_shard(layer, q):
    """a tiny ice crystal: a sharp elongated diamond along its flight, bright edge"""
    t = q['age'] / q['life']
    a = q['alpha'] * (1 if t < 0.7 else (1 - t) / 0.3)
    x, y = to_px(q['at'][0], q['at'][2])
    v = q['v']; n = math.hypot(v[0], v[2]) or 1.0
    dx, dy = v[0] / n, -v[2] / n
    L, Wd = q['size'] * K * 2.2, q['size'] * K * 0.55
    pts = [(x + dx * L, y + dy * L), (x - dy * Wd, y + dx * Wd), (x - dx * L * 0.7, y - dy * L * 0.7), (x + dy * Wd, y - dx * Wd)]
    xa, xb = int(max(0, x - L - 3)), int(min(PW, x + L + 3)); ya, yb = int(max(0, y - L - 3)), int(min(PH, y + L + 3))
    if xb <= xa or yb <= ya: return
    img = Image.new('L', (xb - xa, yb - ya), 0)
    ImageDraw.Draw(img).polygon([(px - xa, py - ya) for px, py in pts], fill=int(255 * a))
    img = img.filter(ImageFilter.GaussianBlur(0.5))
    layer[ya:yb, xa:xb] += np.asarray(img, np.float32)[..., None] / 255 * np.array(q['col'])


def bolt(layer, a, b, seed, width, col, alpha):
    """a jagged bolt a->b: midpoint displacement, a forked branch or two, a hot core in a soft glow"""
    r = np.random.default_rng(seed)
    pts = [np.array(a), np.array(b)]
    disp = np.linalg.norm(np.array(b) - np.array(a)) * 0.1
    for _ in range(6):
        out = [pts[0]]
        for p, q in zip(pts[:-1], pts[1:]):
            m = (p + q) / 2
            d = q - p; nrm = np.array([-d[2], 0, d[0]]); nrm /= (np.linalg.norm(nrm) or 1)
            out += [m + nrm * r.normal(0, disp), q]
        pts = out; disp *= 0.55
    img = Image.new('L', (PW, PH), 0); dr = ImageDraw.Draw(img)
    pp = [to_px(p[0], p[2]) for p in pts]
    dr.line(pp, fill=int(255 * alpha), width=max(1, int(width)))
    for k in range(2):   # (branches)
        i = r.integers(len(pts) // 4, 3 * len(pts) // 4)
        s = pts[i]; e = s + (np.array(b) - s) * r.uniform(0.12, 0.25) + np.array([0, 0, r.normal(0, 14)])
        dr.line([to_px(s[0], s[2]), to_px(e[0], e[2])], fill=int(200 * alpha), width=max(1, int(width * 0.6)))
    glow = img.filter(ImageFilter.GaussianBlur(4))
    core = np.asarray(img, np.float32) / 255
    layer += (core[..., None] * np.array([1, 1, 1]) * 0.9 + np.asarray(glow, np.float32)[..., None] / 255 * np.array(col) * 1.6)


def step(parts, dt, drag=1.5, lift=0.0, swirl=0.0):
    for q in parts:
        q['age'] += dt
        if q['age'] < 0: continue
        ph = q['seed'] + q['age'] * 4.0
        if swirl: q['v'][0] += math.sin(ph) * swirl * dt; q['v'][2] += math.cos(ph) * swirl * dt
        q['v'][2] += lift * dt
        q['v'] *= math.exp(-drag * dt)
        q['at'] = q['at'] + q['v'] * dt
    return [q for q in parts if q['age'] < q['life']]


P = lambda **k: dict(seed=rng.uniform(0, 100), **k)


def strike(el, reach, tier, S):
    """the particles of one palm strike (S: the panel's lists)"""
    n = 1.0 + 0.3 * tier
    if el == 'flame':
        for _ in range(int(60 * n)):   # the gout: tongues of fire licking out, curling up as they burn out
            a = rng.normal(0.06, 0.2); sp = rng.uniform(reach * 1.8, reach * 2.7)
            S['puff'].append(P(at=HAND.copy() + np.array([0, 0, rng.normal(0, 4)]), v=np.array([math.cos(a) * sp, 0, math.sin(a) * sp]), age=-rng.uniform(0, 0.22),
                               life=rng.uniform(0.4, 0.65), size=rng.uniform(2.4, 4.2), alpha=0.6, drag=1.7, lift=240.0, swirl=60.0))
        for _ in range(int(40 * n)):
            a = rng.normal(0.15, 0.25); sp = rng.uniform(reach * 1.2, reach * 2.6)
            S['dot'].append(P(at=HAND.copy(), v=np.array([math.cos(a) * sp, 0, math.sin(a) * sp]), age=-rng.uniform(0, 0.2), life=rng.uniform(0.6, 1.2),
                              size=rng.uniform(0.3, 0.5), alpha=1.0, col=(1.0, 0.62, 0.2), drag=1.2, lift=-180.0))
        S['ground'].append(dict(x=reach, age=0.0, life=1.6, col=(1.0, 0.4, 0.08), w=60))
    elif el == 'frost':
        for _ in range(int(70 * n)):
            a = rng.normal(0.0, 0.16); sp = rng.uniform(reach * 1.8, reach * 2.6)
            S['shard'].append(P(at=HAND.copy() + np.array([0, 0, rng.normal(0, 4)]), v=np.array([math.cos(a) * sp, 0, math.sin(a) * sp]), age=-rng.uniform(0, 0.1),
                                life=rng.uniform(0.35, 0.55), size=rng.uniform(0.9, 1.7), alpha=0.95, col=(0.8, 0.93, 1.0), drag=3.2, lift=-60.0))
        for _ in range(int(26 * n)):
            a = rng.normal(0.0, 0.25); sp = rng.uniform(reach * 1.0, reach * 1.8)
            S['streak'].append(P(at=HAND.copy(), v=np.array([math.cos(a) * sp, 0, math.sin(a) * sp]), age=0.0, life=rng.uniform(0.5, 0.8),
                                 size=rng.uniform(4.0, 7.0), alpha=0.22, col=(0.6, 0.8, 1.0), drag=2.2, lift=-10.0, stretch=0.08))
        for i in range(int(12 * n)):   # rime growing along the ground to the struck
            x = 40 + (reach - 30) * i / (12 * n)
            S['crystal'].append(dict(x=x + rng.normal(0, 6), age=-(x - 40) / (reach * 2.2), life=1.8, h=rng.uniform(5, 13), col=(0.75, 0.9, 1.0)))
    elif el == 'shock':
        S['bolts'].append(dict(age=0.0, life=0.45, reach=reach, n=3 + tier // 2, seed=int(rng.integers(1e6))))
        for _ in range(int(45 * n)):
            a = rng.uniform(0, 6.283); sp = rng.uniform(80, 260)
            S['dot'].append(P(at=np.array([reach, 0, 110.0 + rng.normal(0, 15)]), v=np.array([math.cos(a) * sp, 0, math.sin(a) * sp]), age=-0.05, life=rng.uniform(0.2, 0.5),
                              size=rng.uniform(0.3, 0.5), alpha=1.0, col=(0.7, 0.75, 1.0), drag=2.0, lift=-300.0))
    elif el == 'sun':
        for _ in range(int(34 * n)):
            a = rng.normal(0.0, 0.3); sp = rng.uniform(reach * 2.2, reach * 3.0)
            S['streak'].append(P(at=HAND.copy(), v=np.array([math.cos(a) * sp, 0, math.sin(a) * sp]), age=0.0, life=rng.uniform(0.22, 0.38),
                                 size=rng.uniform(1.2, 2.2), alpha=0.9, col=(1.0, 0.85, 0.42), drag=1.0, lift=0.0, stretch=0.09))
        for _ in range(int(50 * n)):
            a = rng.normal(0.0, 0.35); sp = rng.uniform(reach * 0.6, reach * 2.0)
            S['dot'].append(P(at=HAND.copy(), v=np.array([math.cos(a) * sp, 0, math.sin(a) * sp]), age=-rng.uniform(0, 0.2), life=rng.uniform(0.6, 1.1),
                              size=rng.uniform(0.35, 0.6), alpha=0.9, col=(1.0, 0.9, 0.55), drag=2.4, lift=40.0))
        S['burst'].append(dict(at=np.array([reach, 0, 110.0]), age=-0.12, life=0.45, col=(1.0, 0.86, 0.45), r=46, n=14 + 4 * tier))
    elif el == 'arcane':
        for k in range(4 + tier):
            S['thread'].append(dict(age=0.0, life=0.7, reach=reach, ph=rng.uniform(0, 6.28), amp=rng.uniform(10, 22), f=rng.uniform(1.5, 2.5)))
        for _ in range(int(40 * n)):
            x = rng.uniform(30, reach)
            S['dot'].append(P(at=np.array([x, 0, 110 + rng.normal(0, 14)]), v=np.array([rng.uniform(20, 80), 0, rng.uniform(-20, 20)]), age=-(x - 30) / (reach * 2.5),
                              life=rng.uniform(0.4, 0.8), size=rng.uniform(0.3, 0.5), alpha=0.9, col=(0.65, 0.8, 1.0), drag=2.0, lift=20.0))
        S['bloom'].append(dict(at=np.array([reach, 0, 110.0]), age=-0.18, life=0.45, col=(0.55, 0.7, 1.0), r=22, ring=True))
    elif el == 'gale':
        for _ in range(int(40 * n)):
            a = rng.normal(0, 0.22); sp = rng.uniform(reach * 1.6, reach * 2.4)
            S['streak'].append(P(at=HAND.copy() + np.array([0, 0, rng.uniform(-10, 10)]), v=np.array([math.cos(a) * sp, 0, math.sin(a) * sp]), age=0.0,
                                 life=rng.uniform(0.35, 0.6), size=rng.uniform(1.6, 3.2), alpha=0.5, col=(0.88, 0.93, 1.0), drag=1.4, lift=0.0, swirl=90.0, stretch=0.11))
        for _ in range(int(60 * n)):
            x = rng.uniform(40, reach)
            S['dot'].append(P(at=np.array([x, 0, rng.uniform(0, 8)]), v=np.array([rng.uniform(40, 160), 0, rng.uniform(20, 90)]), age=-((x - 40) / (reach * 2.6)),
                              life=rng.uniform(0.5, 0.9), size=rng.uniform(0.6, 1.1), alpha=0.6, col=(0.75, 0.72, 0.62), drag=2.0, lift=-160.0))


NAMES = {'flame': 'Flame Touch', 'frost': 'Frost Touch', 'shock': 'Shock Touch', 'sun': 'Sun Touch', 'arcane': 'Arcane Touch', 'gale': 'Gale Touch (built)'}


def panel(el):
    S = {k: [] for k in ('streak', 'dot', 'shard', 'crystal', 'ground', 'bolts', 'bloom', 'thread', 'puff', 'burst')}
    ys = np.linspace(0, 1, PH)[:, None, None]
    bg = (np.array([0.17, 0.19, 0.24]) * (1 - ys) + np.array([0.08, 0.09, 0.11]) * ys) * np.ones((PH, PW, 3))
    bg[int(GY):] = np.array([0.12, 0.13, 0.10])
    zx, zv, frames, dt = 200.0, 0.0, [], 1 / FPS
    for fi in range(int(SECS * FPS)):
        t = fi * dt
        for (ts, reach, tier) in ((1.0, 200.0, 0), (3.6, 300.0, 3)):
            if abs(t - ts) < dt / 2:
                strike(el, reach, tier, S)
                if zx < reach + 40: zv = 420.0 * (2.0 if (tier >= 3 and el == 'gale') else 1.0) * (1.0 if el in ('gale', 'arcane', 'sun') else 0.5)
        for key in ('streak', 'dot', 'shard', 'puff'):
            S[key] = [q for q in S[key] if q['age'] < q['life']]
            for q in S[key]:
                q['age'] += dt
                if q['age'] < 0: continue
                if q.get('swirl'): q['v'][0] += math.sin(q['seed'] + q['age'] * 4) * q['swirl'] * dt; q['v'][2] += math.cos(q['seed'] + q['age'] * 4) * q['swirl'] * dt
                q['v'][2] += q.get('lift', 0.0) * dt
                q['v'] *= math.exp(-q.get('drag', 1.5) * dt)
                q['at'] = q['at'] + q['v'] * dt
                if q['at'][2] < 1: q['at'][2] = 1; q['v'][2] = abs(q['v'][2]) * 0.3
        zx += zv * dt; zv *= math.exp(-4.0 * dt)
        if zx > 330 and zv < 30: zx -= 60 * dt
        img = Image.fromarray((np.clip(bg, 0, 1) * 255).astype(np.uint8)); d = ImageDraw.Draw(img)
        hx, hy = to_px(HAND[0] - 4, HAND[2])
        d.polygon([(hx - 30, hy - 14), (hx + 6, hy - 20), (hx + 16, hy - 8), (hx + 16, hy + 10), (hx + 4, hy + 18), (hx - 30, hy + 12)], fill=(46, 42, 38))
        zxp, zg = to_px(zx, 0)
        d.ellipse([zxp - 10, zg - 155, zxp + 10, zg - 133], fill=(58, 60, 52))
        d.rounded_rectangle([zxp - 15, zg - 133, zxp + 15, zg - 64], radius=7, fill=(52, 54, 46))
        d.rectangle([zxp - 12, zg - 64, zxp - 3, zg], fill=(48, 50, 42)); d.rectangle([zxp + 3, zg - 64, zxp + 12, zg], fill=(48, 50, 42))
        frame = np.asarray(img, np.float32) / 255
        glow = np.zeros_like(frame)
        for g in S['ground']:
            g['age'] += dt
            a = max(0.0, 1 - g['age'] / g['life']) * 0.55
            xp, yp = to_px(g['x'], 0)
            yy, xx = np.mgrid[0:PH, 0:PW]
            glow += (np.exp(-((xx - xp) ** 2) / (2 * g['w'] ** 2) - ((yy - yp) ** 2) / (2 * 4 ** 2)) * a)[..., None] * np.array(g['col'])
        S['ground'] = [g for g in S['ground'] if g['age'] < g['life']]
        for c in S['crystal']:
            c['age'] += dt
            if c['age'] < 0: continue
            grow = min(1.0, c['age'] / 0.15); a = max(0.0, 1 - max(0.0, c['age'] - 1.0) / 0.8)
            x, y = to_px(c['x'], 0)
            h = c['h'] * K * grow
            layer = Image.new('L', (PW, PH), 0)
            ImageDraw.Draw(layer).polygon([(x - 2.5, y), (x, y - h), (x + 2.5, y)], fill=int(220 * a))
            glow += np.asarray(layer.filter(ImageFilter.GaussianBlur(0.6)), np.float32)[..., None] / 255 * np.array(c['col'])
        S['crystal'] = [c for c in S['crystal'] if c['age'] < c['life']]
        for b in S['bolts']:
            b['age'] += dt
            if b['age'] > b['life']: continue
            flick = int(b['age'] * 20)   # (re-striking: a new path every 50 ms)
            for k in range(b['n']):
                bolt(glow, HAND + np.array([4, 0, 0]), np.array([b['reach'], 0, 110 + (k - 1) * 18]), b['seed'] + flick * 7 + k, 1.6, (0.45, 0.55, 1.0), 1.0 - b['age'] / b['life'] * 0.6)
        S['bolts'] = [b for b in S['bolts'] if b['age'] < b['life']]
        for th in S['thread']:
            th['age'] += dt
            u = min(1.0, th['age'] / 0.25); a = max(0.0, 1 - max(0.0, th['age'] - 0.3) / 0.4)
            xs = np.linspace(HAND[0], HAND[0] + (th['reach'] - HAND[0]) * u, 60)
            zs = 110 + np.sin((xs - HAND[0]) / th['reach'] * th['f'] * 6.28 + th['ph']) * th['amp'] * np.sin(np.clip((xs - HAND[0]) / (th['reach'] - HAND[0]), 0, 1) * math.pi)
            layer = Image.new('L', (PW, PH), 0)
            ImageDraw.Draw(layer).line([to_px(x, z) for x, z in zip(xs, zs)], fill=int(255 * a), width=1)
            glow += np.asarray(layer.filter(ImageFilter.GaussianBlur(0.7)), np.float32)[..., None] / 255 * np.array([0.7, 0.85, 1.0]) * 1.4
            glow += np.asarray(layer.filter(ImageFilter.GaussianBlur(3)), np.float32)[..., None] / 255 * np.array([0.35, 0.5, 1.0]) * 1.2
        S['thread'] = [th for th in S['thread'] if th['age'] < th['life']]
        for bl in S['bloom']:
            bl['age'] += dt
            if bl['age'] < 0: continue
            k = min(1.0, bl['age'] / bl['life'])
            if bl.get('ring'):
                x, y = to_px(bl['at'][0], bl['at'][2])
                layer = Image.new('L', (PW, PH), 0)
                r = bl['r'] * K * (0.4 + 0.8 * k)
                ImageDraw.Draw(layer).ellipse([x - r * 0.35, y - r, x + r * 0.35, y + r], outline=int(255 * (1 - k)), width=2)
                glow += np.asarray(layer.filter(ImageFilter.GaussianBlur(1.0)), np.float32)[..., None] / 255 * np.array(bl['col']) * 1.3
            else:
                add_dot(glow, bl['at'], bl['r'] * K * (0.5 + 0.5 * k), 0.8 * (1 - k) ** 1.5, bl['col'])
        S['bloom'] = [bl for bl in S['bloom'] if bl['age'] < bl['life']]
        for q in S['puff']:   # (fire: white-yellow at the palm, orange, then deep red and thin as it burns out)
            if q['age'] < 0: continue
            t2 = min(1.0, q['age'] / q['life'])
            col = np.interp(t2, [0, 0.25, 0.6, 1.0], [1.0, 1.0, 0.95, 0.45]), np.interp(t2, [0, 0.25, 0.6, 1.0], [0.9, 0.62, 0.32, 0.06]), np.interp(t2, [0, 0.25, 0.6, 1.0], [0.55, 0.18, 0.05, 0.02])
            add_streak(glow, dict(q, col=col, shrink=True, age=q['age'], life=q['life']), 0.075)
        for b in S['burst']:
            b['age'] += dt
            if b['age'] < 0: continue
            k2 = min(1.0, b['age'] / b['life'])
            x, y = to_px(b['at'][0], b['at'][2])
            layer = Image.new('L', (PW, PH), 0); dr = ImageDraw.Draw(layer)
            rr = np.random.default_rng(int(b['at'][0]))
            for i in range(b['n']):
                an = i / b['n'] * 6.283 + rr.uniform(-0.1, 0.1)
                r0, r1 = b['r'] * K * 0.15 * (0.5 + k2), b['r'] * K * (0.35 + 0.9 * k2) * rr.uniform(0.6, 1.0)
                dr.line([(x + math.cos(an) * r0, y + math.sin(an) * r0), (x + math.cos(an) * r1, y + math.sin(an) * r1)], fill=int(255 * (1 - k2) ** 1.4), width=1)
            glow += np.asarray(layer.filter(ImageFilter.GaussianBlur(0.6)), np.float32)[..., None] / 255 * np.array(b['col']) * 1.5
        S['burst'] = [b for b in S['burst'] if b['age'] < b['life']]
        for q in S['streak']:
            if q['age'] >= 0: add_streak(glow, q, q.get('stretch', 0.07))
        for q in S['shard']:
            if q['age'] >= 0: add_shard(glow, q)
        for q in S['dot']:
            if q['age'] >= 0:
                t2 = min(1.0, q['age'] / q['life'])
                add_dot(glow, q['at'], max(0.7, q['size'] * K * 1.6), q['alpha'] * (1 if t2 < 0.6 else (1 - t2) / 0.4), q['col'])
        out = np.clip(frame + glow * 0.95, 0, 1)
        im = Image.fromarray((out * 255).astype(np.uint8))
        ImageDraw.Draw(im).text((10, 8), NAMES[el] + ('  -  Base 2 m' if t < 3.2 else '  -  Legendary 3 m'), fill=(235, 225, 205), font=FONT)
        frames.append(np.asarray(im))
    return frames


def main(out):
    els = ['flame', 'frost', 'shock', 'sun', 'arcane', 'gale']
    P_ = {e: panel(e) for e in els}
    work = ROOT / 'build' / 'palmpreview'; work.mkdir(parents=True, exist_ok=True)
    for f in work.glob('*.jpg'): f.unlink()
    for i in range(len(P_['flame'])):
        rows = [np.concatenate([P_[e][i] for e in els[r * 3:r * 3 + 3]], 1) for r in range(2)]
        Image.fromarray(np.concatenate(rows, 0)).save(work / f'{i:04d}.jpg', quality=92)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', str(work / '%04d.jpg'), '-c:v', 'libx264', '-preset', 'veryfast',
                    '-pix_fmt', 'yuv420p', '-crf', '20', str(out)], check=True)
    print(out)


if __name__ == '__main__':
    main(sys.argv[1])
