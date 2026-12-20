"""(Noah, Dec 19: "make 'The Curse Of Alduin' text 3D that look like stone with cracks and a green pulsing glow in the cracks", then "The
text you made needs to look much higher quality on the stone effect and green pulsing glowing cracks in the letters stone") the menu title
carved out of his ElevenLabs stone (references/cards/title_stone_eleven.png - dark rock, frost, green-lit cracks; upscaled 4x): the exact
Cinzel Bold letters cut from it, a rounded bevel lit from the upper left and a cut depth below, his cracks running through them.
  assets/ui/menu2_title.png       the stone letters (the cracks dark), their cut sides and soft shadow, RGBA
  assets/ui/menu2_title_glow.png  the green light of his cracks alone, RGBA (laid on as light and pulsed by the game)"""
import os, math, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TXT, SIZE, TRACK = 'THE CURSE OF ALDUIN', 300, 0.10
F = ImageFont.truetype(os.path.join(ROOT, 'assets/fonts/Cinzel-Bold.ttf'), SIZE)
TWO = os.environ.get('TITLE_LAYOUT') == 'two'   # (a trial: THE CURSE OF over a large ALDUIN, to sit in the plaque's band)
PAD_X, BASE_Y = 90, 60
def line_w(t, f, tr): return sum(f.getlength(c) for c in t) + tr * f.size * (len(t) - 1)
if TWO:
    F1, F2 = ImageFont.truetype(os.path.join(ROOT, 'assets/fonts/Cinzel-Bold.ttf'), 170), ImageFont.truetype(os.path.join(ROOT, 'assets/fonts/Cinzel-Bold.ttf'), 330)
    L1, L2 = 'THE CURSE OF', 'ALDUIN'; T1, T2 = 0.22, 0.12
    W = int(max(line_w(L1, F1, T1), line_w(L2, F2, T2))) + 2 * PAD_X; H = 700
    LINES = [(L1, F1, T1, 50), (L2, F2, T2, 230)]
else:
    W = int(line_w(TXT, F, TRACK)) + 2 * PAD_X; H = 495
    LINES = [(TXT, F, TRACK, BASE_Y)]
m = Image.new('L', (W, H)); d = ImageDraw.Draw(m)
CELLS = []   # (char, x0, x1, top, bottom) - each letter's own patch of stone
for t, f, tr, by in LINES:
    x = (W - line_w(t, f, tr)) / 2
    for c in t:
        a_ = f.getlength(c); d.text((x, by), c, font=f, fill=255)
        bb = f.getbbox(c); CELLS.append((c, x, x + a_, by + bb[1], by + bb[3])); x += a_ + tr * f.size
M = np.array(m).astype(np.float32) / 255
inside = M > 0.5
# --- his stone, laid in letter by letter: each letter cut from its own window of the picture (at 1.6x his picture's own scale, so a
# letter carries one or two of his cracks), the windows chosen where the cracks run, so no seam ever crosses a letter
SC = 1.6
pic = cv2.imread(os.path.join(ROOT, 'build/titlestone/up4.png')).astype(np.float32) / 255
pic = cv2.resize(pic, (int(pic.shape[1] * SC / 4), int(pic.shape[0] * SC / 4)), interpolation=cv2.INTER_AREA)
pg = np.clip(pic[..., 1] - np.maximum(pic[..., 0], pic[..., 2]) - 0.10, 0, 1)
rng = np.random.default_rng(1219)
band = np.zeros((H, W, 3), np.float32); gr = np.zeros((H, W), np.float32)
for c, cx0, cx1, ct, cb in CELLS:
    if c == ' ': continue
    x0, x1 = int(cx0) - 8, int(cx1) + 8; y0_, y1_ = max(0, int(ct) - 30), min(H, int(cb) + 40)
    w_, h_ = x1 - x0, y1_ - y0_; best = None
    for _ in range(60):
        ox, oy = rng.integers(0, pic.shape[1] - w_), rng.integers(0, pic.shape[0] - h_)
        sc_ = pg[oy:oy + h_, ox:ox + w_].mean()
        if best is None or abs(sc_ - 0.035) < best[0]: best = (abs(sc_ - 0.035), ox, oy)
    _, ox, oy = best
    band[y0_:y1_, x0:x1] = pic[oy:oy + h_, ox:ox + w_]; gr[y0_:y1_, x0:x1] = pg[oy:oy + h_, ox:ox + w_]
# split his picture: the light of the cracks (glow) and the stone with the cracks dark
glow_m = np.clip(gr * 3.0, 0, 1)
glow_m = cv2.GaussianBlur(glow_m, (0, 0), 0.6)
crack_dark = np.clip(cv2.GaussianBlur(glow_m, (0, 0), 1.2) * 1.6, 0, 1)
lum = band.mean(2, keepdims=True)
stone = band * (1 - glow_m[..., None]) + np.minimum(lum, 0.18) * glow_m[..., None] * np.array([0.9, 1.0, 0.9])   # (green taken out)
stone = stone * (1 - 0.75 * crack_dark[..., None])                                                                   # (the cracks deep and dark)
stone = cv2.cvtColor(np.clip(stone, 0, 1).astype(np.float32), cv2.COLOR_BGR2HSV); stone[..., 1] *= 0.35; stone = cv2.cvtColor(stone, cv2.COLOR_HSV2BGR)
# --- the letters' bevel: a rounded edge off the outline, lit from the upper left; his stone's own relief kept on the face
dist = cv2.distanceTransform(inside.astype(np.uint8), cv2.DIST_L2, 5)
bev = np.sin(np.clip(dist / 14.0, 0, 1) * math.pi / 2)
rel = cv2.GaussianBlur(lum[..., 0], (0, 0), 1.0)
hgt = bev * 1.0 + (rel - rel.mean()) * 0.3 * bev - crack_dark * 0.35
gy, gx = np.gradient(cv2.GaussianBlur(hgt, (0, 0), 0.8) * 10)
n = np.dstack([-gx, -gy, np.ones_like(gx)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
Lv = np.array([-0.5, -0.65, 0.58]); Lv /= np.linalg.norm(Lv)
diff = np.clip((n * Lv).sum(2), 0, 1)
rim = np.clip(1 - np.abs(dist - 2.5) / 2.5, 0, 1) * np.clip(-gy * 0.3 - gx * 0.2, 0, 1)   # (a catch of light on the upper-left edges)
face = np.clip(stone * (0.75 + 0.9 * diff[..., None]) + rim[..., None] * 0.14, 0, 1)
# --- the cut depth below and right: the same stone, darker, its sides streaked by the drop
DEP = 20
side = np.zeros((H, W), np.float32)
for k in range(DEP, 0, -1):
    side = np.maximum(side, np.roll(np.roll(inside, k, 0), int(k * 0.35), 1) * (1 - k / DEP * 0.55))
side *= ~inside
side_col = stone * 0.33 * (0.55 + 0.45 * side[..., None])
shadow = cv2.GaussianBlur(np.roll(np.roll(inside | (side > 0), 14, 0), 8, 1).astype(np.float32), (0, 0), 12) * 0.8
a = np.clip(M + (side > 0), 0, 1)
rgb = face * inside[..., None] + side_col * ((side > 0) & ~inside)[..., None]
a_all = np.clip(a + shadow * (1 - a), 0, 1)
out = np.dstack([np.clip(rgb * a[..., None] / np.maximum(a_all[..., None], 1e-3), 0, 1), a_all])
cv2.imwrite(os.path.join(ROOT, 'assets/ui/menu2_title2.png' if TWO else 'assets/ui/menu2_title.png'), (out * 255).astype(np.uint8))
# --- the glow: his cracks' own green inside the letters (the hot heart kept), a soft bleed onto the stone and just past the edges
gin = glow_m * cv2.GaussianBlur(M, (0, 0), 0.8)
hot = band * gin[..., None]
bleed = cv2.GaussianBlur(gin, (0, 0), 5) * 0.35 + cv2.GaussianBlur(gin, (0, 0), 16) * 0.22
col = hot + bleed[..., None] * np.array([0.30, 0.95, 0.38])
ga = np.clip(col.max(2), 0, 1)
g = np.dstack([np.clip(col / np.maximum(ga[..., None], 1e-3), 0, 1), ga])
cv2.imwrite(os.path.join(ROOT, 'assets/ui/menu2_title2_glow.png' if TWO else 'assets/ui/menu2_title_glow.png'), (g * 255).astype(np.uint8))
ys, xs = np.nonzero(inside)
print(f'size {W}x{H}; ink x {xs.min()}..{xs.max()}, y {ys.min()}..{ys.max()}')
