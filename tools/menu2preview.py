"""(Dec 19) a preview of the new main menu (src/Hud.cpp MenuScene2) - the same layers and the same motions, the cursor sweeping slowly
across, the title at the top and the words down the left. Writes build/menu2/menu2_preview.mp4 (1280x720, 30 fps, 12 s).
    python3 tools/menu2preview.py"""
import os, re, subprocess, math
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UI = os.path.join(ROOT, 'assets/ui'); B = os.path.join(ROOT, 'build/menu2')
W, H, FPS, SECS = 1280, 720, 30, 12
hdr = open(os.path.join(ROOT, 'src/MenuScene2.h')).read()
GW, GH = 128, 72
def arr(name):
    m = re.search(name + r'\[[^\]]*\] = \{(.*?)\};', hdr, re.S)
    return np.array([int(v) for v in re.findall(r'\d+', m.group(1))], np.float32).reshape(GH + 1, GW + 1) / 255.0
DEP, AUR = arr('kDepth'), arr('kAurora')
STONES = [(float(a), float(b), float(c), float(d), m == 'true') for a, b, c, d, m in re.findall(r'\{ ([\d.]+)f, ([\d.]+)f, ([\d.]+)f, ([\d.]+)f, (\w+) \}', hdr.split('kStones')[1].split(';')[0])]
DRAG = [float(v) for v in re.findall(r'([\d.]+)f', hdr.split('kDragon[4] = ')[1].split(';')[0])]
ALT = [float(v) for v in re.findall(r'([\d.]+)f', hdr.split('kAltar[4] = ')[1].split(';')[0])]
PW, PH = 2560.0, 1440.0
base = cv2.imread(os.path.join(UI, 'menu2_base.jpg')).astype(np.float32) / 255
aur = cv2.imread(os.path.join(UI, 'menu2_aurora.png'), -1).astype(np.float32) / 255
aur = cv2.resize(aur, (2560, 1440))
rune = cv2.imread(os.path.join(UI, 'menu2_runes.png'), -1).astype(np.float32) / 255
stone = cv2.imread(os.path.join(UI, 'menu2_stones.png'), -1).astype(np.float32) / 255
fog = cv2.imread(os.path.join(UI, 'menu2_fog.png'), -1).astype(np.float32) / 255
# the grid's depth and aurora weight at full grid resolution, upsampled to the output
dep_full = cv2.resize(DEP, (W, H), interpolation=cv2.INTER_LINEAR)
aur_full = cv2.resize(AUR, (W, H), interpolation=cv2.INTER_LINEAR)
ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
fT = ImageFont.truetype(os.path.join(ROOT, 'assets/fonts/Cinzel-Bold.ttf'), 50)
fW = ImageFont.truetype(os.path.join(ROOT, 'assets/fonts/Cinzel-Regular.ttf'), 25)
WORDS = ['CONTINUE', 'NEW', 'LOAD', 'CO-OP PARTY', 'SETTINGS', 'CREDITS', 'QUIT']
rng = np.random.default_rng(1219)
N = 1100
fl = np.stack([rng.random(N) * 1.2 - 0.1, rng.random(N), 0.006 + 0.01 * rng.random(N), np.zeros(N), rng.random(N) * 6.28, rng.choice([0, 0.5, 1], N, p=[.55, .33, .12])], 1)
fl[:, 3] = (0.025 + 0.03 * rng.random(N)) * (0.6 + 0.9 * fl[:, 5])
os.makedirs(B, exist_ok=True)
# the title's green fire (as src/Hud.cpp TitleFire): birth points on the letters' upper edges, tongues rising and flickering
TITLE = 'THE CURSE OF ALDUIN'
_tm = Image.new('L', (W, 200)); ImageDraw.Draw(_tm).text((W / 2, H * 0.065), TITLE, font=fT, fill=255, anchor='mt')
_tm = np.array(_tm) > 128; _up = np.zeros_like(_tm); _up[3:] = _tm[:-3]
_ty, _tx = np.nonzero(_tm & ~_up); _fy, _fx = np.nonzero(_tm)
EMIT = np.concatenate([np.stack([_tx, _ty], 1), np.stack([_fx, _fy], 1)[rng.choice(len(_fy), len(_ty) // 3)]], 0).astype(np.float32)
FLAME = cv2.imread(os.path.join(UI, 'menu2_flame.png'), -1).astype(np.float32) / 255
_fcache = {}
def flame_sprite(w, h):
    k = (w, h)
    if k not in _fcache: _fcache[k] = cv2.resize(FLAME, (w, h), interpolation=cv2.INTER_AREA)
    return _fcache[k]
PX = 50.0
fires = []   # x, y, vx, vy, age, life, size, ph
sparks = []
out = os.path.join(B, 'menu2_preview.mp4')
ff = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                       '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
for fr in range(FPS * SECS):
    t = fr / FPS
    lean = (0.35 * math.sin(t * 0.5), 0.15 * math.sin(t * 0.37))
    drift = (math.sin(t * 6.2832 / 53) * 0.35, math.sin(t * 6.2832 / 67 + 1.1) * 0.3)
    S = max(W / PW, H / PH) * (1.06 + 0.02 * math.sin(t * 6.2832 / 36 - 1.5708))
    # inverse map: screen -> picture (the forward map's own displacement, read at the screen point)
    k = 0.12 + 0.88 * dep_full
    px = (xs - W / 2 + (lean[0] * 0.9 + drift[0]) * W * 0.011 * k) / S + PW / 2
    py = (ys - H / 2 + (lean[1] * 0.9 + drift[1]) * H * 0.008 * k) / S + PH / 2
    w = aur_full
    py = py - (np.sin(t * 0.31 + px * 0.0042) * 8 + np.sin(t * 0.73 - px * 0.011) * 3.5) * w
    px = px - np.sin(t * 0.17 + py * 0.01) * 3 * w
    e = np.clip(1 - ((px - DRAG[0]) / DRAG[2]) ** 2 - ((py - DRAG[1]) / DRAG[3]) ** 2, 0, 1); sm = e * e * (3 - 2 * e)
    br = 0.016 * math.sin(t * 0.42)
    px = px - ((px - DRAG[0]) * br + math.sin(t * 0.13) * 9) * sm
    py = py - ((py - DRAG[1]) * br + math.sin(t * 0.21 + 0.6) * 5) * sm
    img = cv2.remap(base, px, py, cv2.INTER_LINEAR)
    a = cv2.remap(aur, px, py, cv2.INTER_LINEAR)
    g = 0.25 + 0.55 * (0.5 + 0.5 * np.sin(t * 0.45 + px * 0.0027) * np.sin(t * 0.19 - px * 0.0013 + 1))
    al = (a[..., 3] * g)[..., None]; img = img * (1 - al) + a[..., :3] * al
    r = cv2.remap(rune, px, py, cv2.INTER_LINEAR)
    pul = 0.5 + 0.5 * math.sin(t * 1.15)
    rg = 0.15 + 0.45 * pul + 0.25 * np.maximum(0, np.sin(t * 0.8 - px * 0.012))
    al = (r[..., 3] * rg)[..., None]; img = img * (1 - al) + r[..., :3] * al
    # the stones
    for i, (cx, cy, hw0, hh0, mv) in enumerate(STONES):
        if not mv: continue
        ph = i * 1.7; hw, hh = hw0 + 24, hh0 + 24
        bob = math.sin(t * 0.9 + ph) * 6; rot = 0.06 * math.sin(t * 0.55 + ph); turn = 0.86 + 0.14 * math.cos(t * 0.6 + ph)
        d = DEP[min(GH, int((cy + hh0) / PH * GH + .5)), min(GW, int(cx / PW * GW + .5))]
        kk = 0.12 + 0.88 * d
        sx = W / 2 + (cx - PW / 2) * S - (lean[0] * 0.9 + drift[0]) * W * 0.011 * kk
        sy = H / 2 + (cy + bob - PH / 2) * S - (lean[1] * 0.9 + drift[1]) * H * 0.008 * kk
        patch = stone[int(cy - hh):int(cy + hh), int(cx - hw):int(cx + hw)]
        M = cv2.getRotationMatrix2D((hw, hh), -math.degrees(rot), 1.0)
        M[:, :2] = M[:, :2] @ np.diag([turn * S, S]) if False else M[:, :2]
        A = np.array([[turn * S * math.cos(rot), -S * math.sin(rot)], [turn * S * math.sin(rot), S * math.cos(rot)]], np.float32)
        T = np.hstack([A, (np.array([sx, sy]) - A @ np.array([hw, hh]))[:, None]]).astype(np.float32)
        warped = cv2.warpAffine(patch, T, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
        al = warped[..., 3:4]; img = img * (1 - al) + warped[..., :3] * al
    # the fog sheet (as src/Hud.cpp: two seamless layers over the picture, how thick a field rising out of the valleys)
    def sst(e0, e1, x): u = np.clip((x - e0) / (e1 - e0), 0, 1); return u * u * (3 - 2 * u)
    top = 900 + 70 * np.sin(px * 0.0021 + t * 0.05) + 45 * np.sin(px * 0.0057 - t * 0.08 + 1.3)
    thick = 0.25 * sst(620, 880, py) + 0.75 * sst(top, top + 300, py)
    ax = sst(ALT[0] - 120, ALT[0] + 120, px) * (1 - sst(ALT[2] - 120, ALT[2] + 120, px)); ay = 1 - sst(ALT[3] - 60, ALT[3] + 140, py)
    thick = thick * (1 - 0.55 * ax * ay)
    f = np.clip((py - 700) / 740, 0, 1)[..., None]
    fc = np.dstack([190 - 36 * f[..., 0], 178 - 40 * f[..., 0], 165 - 40 * f[..., 0]]) / 255   # (BGR)
    for k2 in range(2):
        tw = 900.0 if k2 else 1400.0; th = tw / 2; al = 0.34 if k2 else 0.46
        u0 = 0.37 - t * 0.0045 if k2 else t * 0.006; v0 = 0.2 + 0.02 * math.sin(t * 0.07) if k2 else 0.01 * math.sin(t * 0.05)
        mx = ((px / tw + u0) % 1.0) * fog.shape[1]; my = ((py / th + v0) % 1.0) * fog.shape[0]
        fa = cv2.remap(fog[..., 3], mx.astype(np.float32), my.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
        alf = (fa * thick * al)[..., None]
        img = img * (1 - alf) + fc * alf
    # vignette (the left deeper behind the words)
    v = np.ones((H, W), np.float32)
    v *= 1 - 0.8 * np.clip(1 - xs / (W * 0.42), 0, 1); v *= 1 - 0.59 * np.clip((xs - W * 0.85) / (W * 0.15), 0, 1)
    v *= 1 - 0.59 * np.clip(1 - ys / (H * 0.22), 0, 1); v *= 1 - 0.59 * np.clip((ys - H * 0.82) / (H * 0.18), 0, 1)
    img *= v[..., None]
    # snow
    step = 1 / FPS
    fl[:, 0] += (fl[:, 2] + np.sin(t * 0.7 + fl[:, 4] + fl[:, 1] * 6) * 0.012) * step; fl[:, 1] += fl[:, 3] * step
    dead = (fl[:, 1] > 1.04) | (fl[:, 0] > 1.12) | (fl[:, 0] < -0.12)
    fl[dead, 1] = -0.03 - 0.05 * rng.random(dead.sum()); fl[dead, 0] = rng.random(dead.sum()) * 1.2 - 0.1
    # (Noah, Dec 19: "make the snow flakes falling more fine particles instead of a blur") each flake a tiny soft dot, no streak
    u = W / 1920
    lay = np.zeros((H, W), np.float32)
    ok = (fl[:, 1] > 0) & (fl[:, 1] < 1) & (fl[:, 0] > 0) & (fl[:, 0] < 1)
    for x, y, vx, vy, ph, dd in fl[ok]:
        aa = (0.45 + 0.5 * dd) * min(1, y * 20) * (0.8 + 0.2 * math.sin(t * 3 + ph * 7))
        cv2.circle(lay, (int(x * W * 4), int(y * H * 4)), max(1, int(round((0.55 + 0.9 * dd) * u * 4))), aa, -1, cv2.LINE_AA, shift=2)
    lay = np.clip(cv2.GaussianBlur(lay, (0, 0), 0.45) * 1.3 + cv2.GaussianBlur(lay, (0, 0), 1.6) * 0.35, 0, 1)[..., None]
    img = img * (1 - lay) + np.array([0.96, 0.93, 0.89], np.float32) * lay
    im8 = np.clip(img * 255, 0, 255).astype(np.uint8)
    # title and words
    pim = Image.fromarray(im8[..., ::-1])
    glow = Image.new('RGBA', (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
    ty = H * 0.065
    gd.text((W / 2, ty), TITLE, font=fT, fill=(60, 210, 120, 170), anchor='mt')
    glow = glow.filter(ImageFilter.GaussianBlur(12))
    pim = Image.alpha_composite(pim.convert('RGBA'), glow)
    dr = ImageDraw.Draw(pim)
    dr.text((W / 2, ty), TITLE, font=fT, fill=(214, 236, 222), anchor='mt')
    ly = ty + 66; dr.line([(W / 2 - 200, ly), (W / 2 + 200, ly)], fill=(110, 240, 150), width=2)
    # (Noah, Dec 19: "make the letters on fire with green flames") the fire, laid over the letters additively
    st = 1 / FPS
    for _ in range(rng.poisson(1000 * st)):
        e = EMIT[rng.integers(len(EMIT))]
        fires.append([e[0] + rng.normal(0, 1), e[1] + 2, rng.normal(0, 0.06) * PX, -PX * rng.uniform(0.45, 0.85), 0.0, rng.uniform(0.35, 0.7), PX * rng.uniform(0.3, 0.55), rng.uniform(0, 6.28)])
    for _ in range(rng.poisson(30 * st)):
        e = EMIT[rng.integers(len(EMIT))]
        sparks.append([e[0], e[1], rng.normal(0, 0.15) * PX, -PX * rng.uniform(1.2, 2.2), 0.0, rng.uniform(0.9, 1.6)])
    band = np.zeros((200, W, 3), np.float32)
    keep = []
    for f in fires:
        f[4] += st
        if f[4] >= f[5]: continue
        u0 = f[4] / f[5]
        f[0] += (f[2] + math.sin(t * 7 + f[7]) * 0.25 * PX * u0) * st; f[1] += f[3] * st
        hgt = f[6] * (0.6 + 0.8 * u0); wid = hgt * 0.6 * (1 - 0.45 * u0)
        w_, h_ = max(2, int(wid)), max(3, int(hgt))
        al = (1 - u0) ** 1.3 * min(1, u0 * 8)
        col = np.array([0.80, 1.0, 0.78]) * (1 - min(1, u0 * 2.2)) + np.array([0.30, 0.92, 0.47]) * min(1, u0 * 2.2)
        col = col * (1 - max(0, u0 - 0.6) * 2) + np.array([0.12, 0.55, 0.27]) * max(0, u0 - 0.6) * 2
        x0, y0 = int(f[0] - w_ / 2), int(f[1] - h_ * 0.55)
        if y0 < 0 or x0 < 0 or x0 + w_ >= W or y0 + h_ >= 200: keep.append(f); continue
        sp = flame_sprite(w_, h_)
        band[y0:y0 + h_, x0:x0 + w_] += sp[..., :3] * sp[..., 3:4] * (al * 1.15) * col[::-1].astype(np.float32)
        keep.append(f)
    fires[:] = keep
    keep = []
    for sk in sparks:
        sk[4] += st
        if sk[4] >= sk[5]: continue
        sk[0] += (sk[2] + math.sin(t * 3 + sk[1] * 0.1) * 8) * st; sk[1] += sk[3] * st
        if 0 <= sk[1] < 199 and 0 <= sk[0] < W - 1:
            al = (1 - sk[4] / sk[5])
            cv2.circle(band, (int(sk[0] * 4), int(sk[1] * 4)), 4, (0.55 * al, 1.0 * al, 0.6 * al), -1, cv2.LINE_AA, shift=2)
        keep.append(sk)
    sparks[:] = keep
    arr = np.asarray(pim.convert('RGB')).astype(np.float32)[..., ::-1] / 255
    arr[:200] = 1 - (1 - arr[:200]) * (1 - np.clip(band, 0, 1))   # (screen blend: the fire lights what's under it)
    pim = Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8)[..., ::-1]).convert('RGBA')
    dr = ImageDraw.Draw(pim)
    sel = int(t / 2) % len(WORDS)
    for i, wd in enumerate(WORDS):
        dr.text((W * 0.075 + (8 if i == sel else 0), H * 0.36 + i * 46), wd, font=fW, fill=(120, 245, 160) if i == sel else (205, 214, 220))
    ff.stdin.write(np.asarray(pim.convert('RGB'))[..., ::-1].tobytes())
ff.stdin.close(); ff.wait()
print(out)
