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
fog = cv2.imread(os.path.join(UI, 'menu_groundfog.png'), -1).astype(np.float32) / 255
# the grid's depth and aurora weight at full grid resolution, upsampled to the output
dep_full = cv2.resize(DEP, (W, H), interpolation=cv2.INTER_LINEAR)
aur_full = cv2.resize(AUR, (W, H), interpolation=cv2.INTER_LINEAR)
ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
fT = ImageFont.truetype(os.path.join(ROOT, 'assets/fonts/Cinzel-Bold.ttf'), 50)
fW = ImageFont.truetype(os.path.join(ROOT, 'assets/fonts/Cinzel-Regular.ttf'), 25)
WORDS = ['CONTINUE', 'NEW', 'LOAD', 'CO-OP PARTY', 'SETTINGS', 'CREDITS', 'QUIT']
rng = np.random.default_rng(1219)
N = 700
fl = np.stack([rng.random(N) * 1.2 - 0.1, rng.random(N), 0.006 + 0.01 * rng.random(N), np.zeros(N), rng.random(N) * 6.28, rng.choice([0, 0.5, 1], N, p=[.55, .33, .12])], 1)
fl[:, 3] = (0.025 + 0.03 * rng.random(N)) * (0.6 + 0.9 * fl[:, 5])
os.makedirs(B, exist_ok=True)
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
    # fog bands
    def band(py0, py1, d, speed, rep, al, rgb):
        kk = 0.12 + 0.88 * d
        y0 = H / 2 + (py0 - PH / 2) * S - (lean[1] * 0.9 + drift[1]) * H * 0.008 * kk
        y1 = H / 2 + (py1 - PH / 2) * S - (lean[1] * 0.9 + drift[1]) * H * 0.008 * kk
        bob = math.sin(t * 0.21) * 0.01 * H
        global img
        for k2 in range(2):
            u = (t * speed if k2 == 0 else -t * speed * 0.63 + 0.37) % 1.0; rr = rep if k2 == 0 else rep * 0.7
            a0, a1 = int(y0 + bob * (-0.6 if k2 else 1)), int(y1 + bob * (-0.6 if k2 else 1))
            hgt = max(2, a1 - a0); h2 = hgt // 2
            xsrc = ((np.arange(W) / W * rr + u) % 1.0) * fog.shape[1]
            top = cv2.resize(fog, (fog.shape[1], h2)); strip = np.concatenate([top, top[::-1], top[:1]], 0)[:hgt][:, xsrc.astype(int) % fog.shape[1]]
            ya, yb = max(0, a0), min(H, a1)
            if yb <= ya: continue
            s2 = strip[ya - a0:yb - a0]
            alf = s2[..., 3:4] * al / 255 * (0.7 if k2 else 0.85)
            col = np.array(rgb[::-1], np.float32) / 255 * s2[..., :3]
            img[ya:yb] = img[ya:yb] * (1 - alf) + col * alf
    band(880, 1080, 0.45, 0.007, 1.3, 120, (150, 165, 180)); band(1060, 1300, 0.65, 0.010, 1.1, 110, (135, 150, 165)); band(1240, 1500, 0.9, 0.013, 0.9, 140, (120, 132, 148))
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
    im8 = np.clip(img * 255, 0, 255).astype(np.uint8)
    u = W / 1920
    for x, y, vx, vy, ph, dd in fl:
        aa = (0.35 + 0.5 * dd) * min(1, y * 20) * 0.8
        if aa <= 0: continue
        hx, hy = x * W, y * H; ln = (1 + 3.5 * dd) * u
        c = im8[min(H - 1, max(0, int(hy))), min(W - 1, max(0, int(hx)))].astype(np.float32)
        cv2.line(im8, (int((hx - vx * 40 * u) * 4), int((hy - ln) * 4)), (int(hx * 4), int(hy * 4)), tuple(int(v2) for v2 in (c + (np.array([245, 235, 225]) - c) * aa)), max(1, int(round((0.9 + 1.6 * dd) * u))), cv2.LINE_AA, shift=2)
    # title and words
    pim = Image.fromarray(im8[..., ::-1])
    glow = Image.new('RGBA', (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
    ty = H * 0.065
    gd.text((W / 2, ty), 'THE CURSE OF ALDUIN', font=fT, fill=(60, 210, 120, 150), anchor='mt')
    glow = glow.filter(ImageFilter.GaussianBlur(10))
    pim = Image.alpha_composite(pim.convert('RGBA'), glow)
    dr = ImageDraw.Draw(pim)
    dr.text((W / 2, ty), 'THE CURSE OF ALDUIN', font=fT, fill=(226, 232, 236), anchor='mt')
    ly = ty + 66; dr.line([(W / 2 - 200, ly), (W / 2 + 200, ly)], fill=(110, 240, 150), width=2)
    sel = int(t / 2) % len(WORDS)
    for i, wd in enumerate(WORDS):
        dr.text((W * 0.075 + (8 if i == sel else 0), H * 0.36 + i * 46), wd, font=fW, fill=(120, 245, 160) if i == sel else (205, 214, 220))
    ff.stdin.write(np.asarray(pim.convert('RGB'))[..., ::-1].tobytes())
ff.stdin.close(); ff.wait()
print(out)
