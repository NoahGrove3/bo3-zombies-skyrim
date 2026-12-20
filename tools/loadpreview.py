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
# (Noah, Dec 19: "make a new loading circle using the logo and make the runic symbols glow green in a circle indicating a loading circle.
# Also make the green eyes pulse green") his logo in the lower right: its runes lit one after another round the ring (a bright head with a
# fading tail, a turn every 2.4 s), the eyes pulsing, the cracks a steady low glow
UI = os.path.join(ROOT, 'assets/ui')
def ld(n): return cv2.imread(os.path.join(UI, n), -1).astype(np.float32) / 255
LW = int(W * 0.17); LH = int(LW * 933 / 1600)
LOGO, LCR, LRU, LEY = [cv2.resize(ld(n), (LW, LH), interpolation=cv2.INTER_AREA) for n in ('menu2_logo.png', 'menu2_logo_glow.png', 'menu2_logo_runes.png', 'menu2_logo_eyes.png')]
lyy, lxx = np.mgrid[0:LH, 0:LW].astype(np.float32)
LANG = np.arctan2(lyy - 448 * LW / 1600, lxx - 800 * LW / 1600)          # (each pixel's angle round the ring's middle)
LX0, LY0 = W - LW - 40, H - LH - 60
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
    reg = img[LY0:LY0 + LH, LX0:LX0 + LW]
    reg = reg * (1 - LOGO[..., 3:]) + LOGO[..., :3] * LOGO[..., 3:]
    head = (t * 2 * math.pi / 2.4) % (2 * math.pi) - math.pi
    behind = (head - LANG) % (2 * math.pi)                                  # (how far each rune is behind the lit head, clockwise)
    chase = 0.10 + 3.4 * np.exp(-behind * 1.6)   # (as the game: the fan laid on twice)
    ep = 0.5 + 0.5 * math.sin(t * 2 * math.pi / 1.6)
    reg = reg + LCR[..., :3] * LCR[..., 3:] * 0.35 + LRU[..., :3] * LRU[..., 3:] * chase[..., None] + LEY[..., :3] * LEY[..., 3:] * (0.25 + 0.95 * ep * ep)
    img[LY0:LY0 + LH, LX0:LX0 + LW] = np.clip(reg, 0, 1)
    pim = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)[..., ::-1])
    d = ImageDraw.Draw(pim)
    d.text((LX0 + LW / 2, LY0 + LH + 10), 'L O A D I N G', font=fC, fill=(205, 214, 220), anchor='mt')
    ff.stdin.write(np.ascontiguousarray(np.array(pim)[..., ::-1]).tobytes())
ff.stdin.close(); ff.wait(); print(out)
