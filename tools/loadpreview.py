"""(Dec 19) a preview of our own loading screen: his pictures (assets/ui/load_NN.jpg) one per load, slowly pushing in, with our loading
circle in the lower right - a thin pale-silver ring with twelve rune ticks, a curse-green arc of fine motes chasing round it and lighting
the ticks as it passes, LOADING in Cinzel under it. Writes build/loading/loading_preview.mp4 (1280x720, 30 fps): each picture 4 s."""
import os, glob, math, subprocess
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, FPS, PER = 1280, 720, 30, 4.0
pics = [cv2.imread(p).astype(np.float32) / 255 for p in sorted(glob.glob(os.path.join(ROOT, 'assets/ui/load_*.jpg')))]
fC = ImageFont.truetype(os.path.join(ROOT, 'assets/fonts/Cinzel-Regular.ttf'), 15)
out = os.path.join(ROOT, 'build/loading/loading_preview.mp4')
ff = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                       '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
vig = (1 - 0.55 * np.clip((ys / H - 0.72) / 0.28, 0, 1) ** 1.5 * np.clip((xs / W - 0.45) / 0.55, 0, 1))[..., None]
cx, cy, R = W - 104.0, H - 108.0, 34.0
SS = 4
def circle(t):
    lay = np.zeros((H * 0 + 240, 240, 4), np.float32)   # local canvas round the circle, 1x
    big = np.zeros((200 * SS, 200 * SS, 4), np.float32)
    o = 100 * SS; r = R * SS
    # the silver ring
    cv2.circle(big, (o, o), int(r), (0.86, 0.84, 0.80, 0.55), max(1, int(1.1 * SS)), cv2.LINE_AA)
    cv2.circle(big, (o, o), int(r * 0.80), (0.86, 0.84, 0.80, 0.22), max(1, int(0.8 * SS)), cv2.LINE_AA)
    head = (t * 1.6) % (2 * math.pi)   # (one turn in ~4 s)
    for k in range(12):
        a = -math.pi / 2 + k * math.pi / 6
        d = (head - (a + math.pi / 2)) % (2 * math.pi)   # how long ago the arc's head passed it
        lit = math.exp(-d * 1.4)
        col = (0.86 - 0.5 * lit, 0.84 + 0.12 * lit, 0.80 - 0.4 * lit, 0.35 + 0.65 * lit)
        p0 = (int(o + math.cos(a) * r * 1.12), int(o + math.sin(a) * r * 1.12)); p1 = (int(o + math.cos(a) * r * 1.26), int(o + math.sin(a) * r * 1.26))
        cv2.line(big, p0, p1, col, max(1, int(1.3 * SS)), cv2.LINE_AA)
    # the green arc: a run of fine motes, brightest at its head, its tail thinning over ~110 degrees
    rng = np.random.default_rng(int(t * 30) % 7)
    for i in range(160):
        f = i / 160; a = head - math.pi / 2 - f * 1.9
        rr = r + rng.normal(0, 1.1 * SS * f)
        al = (1 - f) ** 1.6
        cv2.circle(big, (int(o + math.cos(a) * rr), int(o + math.sin(a) * rr)), max(1, int((2.4 - 1.3 * f) * SS)), (0.55, 1.0, 0.62, al), -1, cv2.LINE_AA)
    sm = cv2.resize(big, (200, 200), interpolation=cv2.INTER_AREA)
    glow = cv2.GaussianBlur(sm, (0, 0), 3.5)
    return sm, glow
frames = int(len(pics) * PER * FPS)
for fr in range(frames):
    t = fr / FPS; i = int(t // PER); lt = t - i * PER
    def shot(j, tt):
        s = 1.0 + 0.045 * (tt / PER)
        M = np.array([[s * W / 2560, 0, W / 2 * (1 - s)], [0, s * H / 1440, H / 2 * (1 - s)]], np.float32)
        return cv2.warpAffine(pics[j % len(pics)], M, (W, H), flags=cv2.INTER_AREA)
    img = shot(i, lt)
    if lt < 0.7 and i > 0:   # (in the game each load shows one picture; the preview fades between them)
        k = lt / 0.7; img = shot(i - 1, lt + PER) * (1 - k) + img * k
    if fr < 15: img = img * (fr / 15)
    img = img * vig
    sm, glow = circle(t)
    y0, x0 = int(cy - 100), int(cx - 100)
    reg = img[y0:y0 + 200, x0:x0 + 200]
    g = glow[..., 3:4] * 0.9
    reg = reg * (1 - g * 0.0) + np.array([0.45, 0.95, 0.5], np.float32) * g * 0.9
    a = sm[..., 3:4]; reg = reg * (1 - a) + sm[..., :3] * a
    img[y0:y0 + 200, x0:x0 + 200] = np.clip(reg, 0, 1)
    pim = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)[..., ::-1])
    d = ImageDraw.Draw(pim)
    d.text((cx, cy + R + 30), 'L O A D I N G', font=fC, fill=(205, 214, 220), anchor='mt')
    ff.stdin.write(np.ascontiguousarray(np.array(pim)[..., ::-1]).tobytes())
ff.stdin.close(); ff.wait(); print(out)
