"""(Dec 19) a preview of the new main menu (src/Hud.cpp MenuScene2) - the same layers and the same motions, the cursor sweeping slowly
across, the title at the top and the words down the left. Writes build/menu2/menu2_preview.mp4 (1280x720, 30 fps, 12 s).
    python3 tools/menu2preview.py"""
import os, re, subprocess, math
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UI = os.path.join(ROOT, 'assets/ui'); B = os.path.join(ROOT, 'build/menu2')
W, H = (int(v) for v in os.environ.get("SIZE", "1280x720").split("x")); FPS, SECS = 30, 12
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
RGLOW = cv2.imread(os.path.join(UI, 'menu2_runes_glow.png'), -1).astype(np.float32) / 255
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
N = 500
fl = np.stack([rng.random(N) * 1.2 - 0.1, rng.random(N), 0.006 + 0.01 * rng.random(N), np.zeros(N), rng.random(N) * 6.28, rng.choice([0, 0.5, 1], N, p=[.55, .33, .12])], 1)
fl[:, 3] = (0.025 + 0.03 * rng.random(N)) * (0.6 + 0.9 * fl[:, 5])
os.makedirs(B, exist_ok=True)
# the stone title (as src/Hud.cpp: tools/titlestone.py's letters, the green in their cracks pulsing)
TST = cv2.imread(os.path.join(UI, 'menu2_title2.png'), -1).astype(np.float32) / 255
TGL = cv2.imread(os.path.join(UI, 'menu2_title2_glow.png'), -1).astype(np.float32) / 255
LOGO = cv2.imread(os.path.join(UI, 'menu2_logo.png'), -1).astype(np.float32) / 255
LOGOG = cv2.imread(os.path.join(UI, 'menu2_logo_glow.png'), -1).astype(np.float32) / 255
LOGOR = cv2.imread(os.path.join(UI, 'menu2_logo_runes.png'), -1).astype(np.float32) / 255
LOGOE = cv2.imread(os.path.join(UI, 'menu2_logo_eyes.png'), -1).astype(np.float32) / 255
PLQ = cv2.imread(os.path.join(UI, 'menu2_plaque.png'), -1).astype(np.float32) / 255
PLG = cv2.imread(os.path.join(UI, 'menu2_plaque_glow.png'), -1).astype(np.float32) / 255
PLATE = cv2.imread(os.path.join(UI, 'menu2_plate.png'), -1).astype(np.float32) / 255
PLATEG = cv2.imread(os.path.join(UI, 'menu2_plate_glow.png'), -1).astype(np.float32) / 255
# (Dec 19: the stone plate under the chosen word) when the choice moves: (time, word) - one step at a time, as the keys or the mouse move it
MOVES = [(0.0, 1), (1.6, 2), (2.3, 3), (3.0, 4), (4.6, 3), (5.3, 2), (6.0, 1), (6.7, 0), (8.2, 1), (9.4, 4), (10.6, 6)]
plate_y = None; wstep = [0.0] * 7
NOTITLE = os.environ.get('NOTITLE') == '1'
LOGOMODE = os.environ.get('PLAQUE') != '1'   # (Dec 19: his logo at the top left - the menu's own; PLAQUE=1 the plaque trial)
out = os.path.join(B, 'menu2_preview_notitle.mp4' if NOTITLE else 'menu2_preview.mp4')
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
    pul = 0.5 + 0.5 * math.sin(t * 2.4)
    rg = 0.25 + 0.55 * pul + 0.25 * np.maximum(0, np.sin(t * 0.8 - px * 0.012))
    al = (r[..., 3] * rg)[..., None]; img = img * (1 - al) + r[..., :3] * al
    rgw = cv2.remap(RGLOW, px, py, cv2.INTER_LINEAR)
    img = np.clip(img + rgw[..., :3] * rgw[..., 3:] * (0.15 + 0.6 * pul * pul), 0, 1)
    # the stones
    for i, (cx, cy, hw0, hh0, mv) in enumerate(STONES):
        if not mv: continue
        ph = i * 1.7; hw, hh = hw0 + 24, hh0 + 24
        bob = -3.5 * (1 - math.cos(t * 0.9 + ph)); rot = 0.05 * math.sin(t * 0.55 + ph); turn = 0.88 + 0.12 * math.cos(t * 0.6 + ph)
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
    thick = (0.25 * sst(620, 880, py) + 0.75 * sst(top, top + 300, py)) * (1 - 0.7 * sst(1060, 1380, py))   # (Dec 20 picture: the near ground and its draugr left clear)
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
    ty = H * 0.105
    pw = 0.60 * W; ps = pw / 3072; qx, qy = (W - pw) / 2, ty - H * 0.055; qh = 840 * ps
    bx0, by0, bw, bh = qx + 744 * ps, qy + 276 * ps, (2328 - 744) * ps, (588 - 276) * ps
    sc = 0.86 * bh / (557 - 94); tw = (1800 - 92) * sc
    ox, oy = int(bx0 + (bw - tw) / 2 - 92 * sc), int(by0 + (bh - (557 - 94) * sc) / 2 - 94 * sc)
    ow, oh = int(1899 * sc), int(700 * sc)
    imf = im8.astype(np.float32) / 255
    tcx, tcy = W / 2, qy + qh / 2; trx, try_ = pw * 0.62, qh * 0.85
    dx_ = np.abs(xs - tcx) / trx; dy_ = np.abs(ys - tcy) / try_
    dkm = (np.clip(1 - dx_, 0, 1) * np.clip(1 - dy_, 0, 1) * 120 / 255)[..., None]
    if not NOTITLE and not LOGOMODE: imf = imf * (1 - dkm) + np.array([8, 6, 3], np.float32) / 255 * dkm
    def tmist(img_, alpha, speed, ph, scl):
        mw, mh = trx * 1.05, try_ * 0.85
        fx = (xs - tcx) / mw; fy = (ys - tcy) / mh
        e = np.clip(1 - (fx * fx + fy * fy * 1.6), 0, 1); e = e * e
        u0 = (t * speed + ph) % 1.0; v0 = 0.25 * math.sin(t * 0.05 + ph)
        mx_ = (((xs - tcx) / (900 * ps * 1.4 * scl) + u0) % 1.0) * fog.shape[1]; my_ = (((ys - tcy) / (450 * ps * 1.4 * scl) + v0) % 1.0) * fog.shape[0]
        fa = cv2.remap(fog[..., 3], mx_.astype(np.float32), my_.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
        al_ = (fa * e * alpha)[..., None]
        return img_ * (1 - al_) + np.array([120, 190, 80], np.float32) / 255 * al_
    if not NOTITLE and not LOGOMODE: imf = tmist(imf, 0.42, 0.006, 0.0, 1.0)
    pulse = 0.5 + 0.5 * math.sin(t * 6.2832 / 3.2); gg_ = 0.35 + 0.65 * pulse * pulse
    def lay(img_, src, x, y, w, h, add=0.0):
        sp = cv2.resize(src, (w, h), interpolation=cv2.INTER_AREA); r_ = img_[y:y + h, x:x + w]
        if add: r_ = np.clip(r_ + sp[..., :3] * sp[..., 3:] * add, 0, 1)
        else: r_ = r_ * (1 - sp[..., 3:]) + sp[..., :3] * sp[..., 3:]
        img_[y:y + h, x:x + w] = r_
    if LOGOMODE:
        colw = fW.getlength('CO-OP PARTY')   # (the preview's words have no spacing; in game the column is as wide as the spaced word)
        lw = min(W * 0.19, H * 0.34); lh = lw * 933 / 1600; lx0, ly0 = int(W * 0.075 + colw / 2 - lw / 2), int(H * 0.36 - lh - H * 0.04)
        ep = 0.5 + 0.5 * math.sin(t * 6.2832 / 1.6); ge = 0.25 + 0.95 * ep * ep
        lay(imf, LOGO, lx0, ly0, int(lw), int(lh)); lay(imf, LOGOG, lx0, ly0, int(lw), int(lh), gg_); lay(imf, LOGOR, lx0, ly0, int(lw), int(lh), gg_); lay(imf, LOGOE, lx0, ly0, int(lw), int(lh), min(1.0, ge))
    elif not NOTITLE:
        lay(imf, PLQ, int(qx), int(qy), int(pw), int(qh)); lay(imf, TST, ox, oy, ow, oh)
        lay(imf, PLG, int(qx), int(qy), int(pw), int(qh), gg_ * 0.85); lay(imf, TGL, ox, oy, ow, oh, gg_)
    if not NOTITLE and not LOGOMODE: imf = tmist(imf, 0.07, -0.004, 0.47, 0.7)
    pim = Image.fromarray((imf * 255).astype(np.uint8)[..., ::-1]).convert('RGBA')
    dr = ImageDraw.Draw(pim)
    sel = [w for tm, w in MOVES if tm <= t][-1]
    rowy = lambda i: H * 0.36 + i * 46
    cap = 0.5 * (fW.getbbox('O')[1] + fW.getbbox('O')[3])
    want = rowy(sel) + cap
    plate_y = want if plate_y is None else plate_y + (want - plate_y) * min(1.0, 14.0 / FPS)
    for i in range(len(WORDS)): wstep[i] += ((1.0 if i == sel else 0.0) - wstep[i]) * min(1.0, 10.0 / FPS)
    u = 25 / 1.3   # (the words are 1.3u tall in game)
    colw = fW.getlength('CO-OP PARTY')
    sc = (colw + 6.0 * u) / 1480.0
    pw_, ph_ = int(1600 * sc), int(320 * sc); px0, py0 = int(W * 0.075 - 2.8 * u - 60 * sc), int(plate_y - 145 * sc)
    pp = 0.5 + 0.5 * math.sin(t * 6.2832 / 3.2); gpl = 0.45 + 0.55 * pp * pp
    lay(imf, PLATE, px0, py0, pw_, ph_); lay(imf, PLATEG, px0, py0, pw_, ph_, gpl)
    pim = Image.fromarray((np.clip(imf, 0, 1) * 255).astype(np.uint8)[..., ::-1]).convert('RGBA')
    gl = Image.new('RGBA', (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(gl)
    for i, wd in enumerate(WORDS):
        if wstep[i] > 0.02: gd.text((W * 0.075 + 14 * wstep[i], rowy(i)), wd, font=fW, fill=(90, 255, 120, int(255 * wstep[i])))
    pim = Image.alpha_composite(pim, gl.filter(ImageFilter.GaussianBlur(2.2)))
    dr = ImageDraw.Draw(pim)
    for i, wd in enumerate(WORDS):
        k = wstep[i]; c = tuple(int(a + (b - a) * k) for a, b in zip((205, 214, 220), (242, 246, 250)))
        dr.text((W * 0.075 + 14 * k + 1, rowy(i) + 2), wd, font=fW, fill=(0, 0, 0, 200))
        dr.text((W * 0.075 + 14 * k, rowy(i)), wd, font=fW, fill=c)
    ff.stdin.write(np.asarray(pim.convert('RGB'))[..., ::-1].tobytes())
ff.stdin.close(); ff.wait()
# the sound: the menu's wind under, the stone scrape on each move (as the game: 0.7)
mv = os.path.join(ROOT, 'assets/sound/v2/02_Main_Menu/ui_soft_menu_move.wav'); wind = os.path.join(ROOT, 'assets/music/mus_menu.wav')   # (Dec 19, 21:16: no wind - the menu music only)
if os.path.exists(mv):
    ins = ['-stream_loop', '-1', '-i', wind] if os.path.exists(wind) else []
    fl = []; args = []
    for k, (tm, _) in enumerate(MOVES[1:]):
        args += ['-i', mv]; fl.append(f'[{k + (2 if ins else 1)}:a]adelay={int(tm * 1000)}|{int(tm * 1000)},volume=0.7[m{k}]')
    mix = ''.join(f'[m{k}]' for k in range(len(MOVES) - 1)); n = len(MOVES) - 1
    if ins: fl.append(f'[1:a]volume=0.45,atrim=0:{SECS}[w]'); mix = '[w]' + mix; n += 1
    fl.append(f'{mix}amix=inputs={n}:normalize=0:duration=longest,atrim=0:{SECS}[a]')
    tmp = out[:-4] + '_snd.mp4'
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', out] + ins + args + ['-filter_complex', ';'.join(fl), '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', tmp], check=True)
    os.replace(tmp, out)
print(out)
