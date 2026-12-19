"""(Noah, Dec 19: "make 'The Curse Of Alduin' text 3D that look like stone with cracks and a green pulsing glow in the cracks") the menu
title carved in stone: Cinzel Bold letters with a rounded bevel and a cut depth below them, rough cool-grey rock lit from the upper left,
cracks running through each letter. Two layers, the game pulses the second:
  assets/ui/menu2_title.png       the stone letters (and their soft shadow), RGBA
  assets/ui/menu2_title_glow.png  the curse-green light in the cracks and its soft bleed, RGBA (laid on as light)"""
import os, math, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TXT, SIZE, TRACK = 'THE CURSE OF ALDUIN', 200, 0.28
F = ImageFont.truetype(os.path.join(ROOT, 'assets/fonts/Cinzel-Bold.ttf'), SIZE)
rng = np.random.default_rng(1219)
# the letters, spaced as the game spaces them (each letter's advance + 0.28 x size)
adv = [F.getlength(c) for c in TXT]
W = int(sum(adv) + TRACK * SIZE * (len(TXT) - 1)) + 120; H = 330
PAD_X, BASE_Y = 60, 40
m = Image.new('L', (W, H)); d = ImageDraw.Draw(m); x = PAD_X
spans = []
for c, a in zip(TXT, adv):
    d.text((x, BASE_Y), c, font=F, fill=255); spans.append((c, x, x + a)); x += a + TRACK * SIZE
M = (np.array(m).astype(np.float32) / 255)
inside = M > 0.5
def fbm(h, w, oct_, base, seed):
    r = np.random.default_rng(seed); out = np.zeros((h, w), np.float32); amp = 1.0
    for o in range(oct_):
        s = base * 2 ** o
        n = cv2.resize(r.random((int(h / s) + 2, int(w / s) + 2)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)
        out += n * amp; amp *= 0.5
    return out / out.max()
# --- cracks: walks through each letter, branching now and then, staying inside the stroke
crack = np.zeros((H, W), np.float32)
dist = cv2.distanceTransform(inside.astype(np.uint8), cv2.DIST_L2, 5)
def walk(x, y, ang, n, w):
    pts = [(x, y)]
    for i in range(n):
        ang += rng.normal(0, 0.45); x += math.cos(ang) * 3; y += math.sin(ang) * 3
        xi, yi = int(x), int(y)
        if not (0 <= xi < W and 0 <= yi < H) or dist[yi, xi] < 1.0: break
        pts.append((x, y))
        if rng.random() < 0.07 and w > 0.7: walk(x, y, ang + rng.choice([-1, 1]) * rng.uniform(0.6, 1.1), int(n * 0.4), w * 0.6)
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        cv2.line(crack, (int(x0 * 4), int(y0 * 4)), (int(x1 * 4), int(y1 * 4)), 1.0, max(1, int(w * 4)), cv2.LINE_AA, shift=2)
for c, x0, x1 in spans:
    if c == ' ': continue
    ys, xs = np.nonzero(inside[:, int(x0):int(x1) + 1] & (dist[:, int(x0):int(x1) + 1] > 6))
    for k in range(4 if c not in 'I' else 2):
        j = rng.integers(len(ys)); walk(xs[j] + int(x0), ys[j], rng.uniform(0, 6.28), rng.integers(30, 70), rng.uniform(0.9, 1.4))
crack = np.clip(crack, 0, 1) * inside
# --- the stone's height: a rounded bevel off the outline, rough rock on its face, the cracks cut down into it
bevel = np.clip(dist / 11.0, 0, 1); bevel = np.sin(bevel * math.pi / 2)
rock = fbm(H, W, 6, 2.0, 3); pits = fbm(H, W, 3, 1.0, 9)
hgt = bevel * 1.0 + (rock - 0.5) * 0.35 * bevel + (pits > 0.82) * -0.15 - crack * 0.9
hgt = cv2.GaussianBlur(hgt, (0, 0), 0.7)
gy, gx = np.gradient(hgt * 9.0)
n = np.dstack([-gx, -gy, np.ones_like(gx)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
L = np.array([-0.5, -0.65, 0.58]); L /= np.linalg.norm(L)
diff = np.clip((n * L).sum(2), 0, 1)
ao = np.clip(1 - (cv2.GaussianBlur(hgt, (0, 0), 6) - hgt) * 1.5, 0.45, 1)
alb = 0.44 + 0.22 * (rock - 0.5) + 0.10 * (fbm(H, W, 4, 6.0, 5) - 0.5)
base_col = np.array([0.80, 0.78, 0.74], np.float32)   # (BGR: a cool grey stone)
shade = (0.22 + 0.95 * diff) * ao * alb
face = np.clip(shade[..., None] * base_col * 1.25, 0, 1)
face = face * (1 - crack[..., None] * 0.85)            # (the cracks dark where the light doesn't reach)
# --- the cut depth: the letter pushed back down-right, its sides darker rock
DEP = 14
side = np.zeros((H, W), np.float32)
for k in range(DEP, 0, -1):
    Mk = np.roll(np.roll(inside, k, 0), int(k * 0.35), 1)
    side = np.maximum(side, Mk * (1 - k / DEP * 0.4))
side = side * (~inside)
side_col = (0.13 + 0.10 * side[..., None]) * base_col * (0.85 + 0.3 * rock[..., None])
shadow = cv2.GaussianBlur(np.roll(np.roll(inside | (side > 0), 10, 0), 6, 1).astype(np.float32), (0, 0), 9) * 0.75
rgb = face * inside[..., None] + side_col * (side > 0)[..., None]
a = np.clip(M + (side > 0), 0, 1)
a_all = np.clip(a + shadow * (1 - a), 0, 1)
rgb = np.where(a[..., None] > 0, rgb / np.maximum(a[..., None], 1e-3) * a[..., None], 0)
out = np.dstack([rgb / np.maximum(a_all[..., None], 1e-3) * a[..., None], a_all])   # (shadow: black under the letters)
cv2.imwrite(os.path.join(ROOT, 'assets/ui/menu2_title.png'), (np.clip(out, 0, 1) * 255).astype(np.uint8))
# --- the glow: hot pale green in the crack's heart, curse green round it, a soft bleed onto the stone beside it
core = cv2.GaussianBlur(crack, (0, 0), 0.6)
bleed = cv2.GaussianBlur(crack, (0, 0), 4) * inside * 1.1 + cv2.GaussianBlur(crack, (0, 0), 12) * 0.5
col = core[..., None] * np.array([0.50, 1.0, 0.55]) + bleed[..., None] * np.array([0.35, 0.95, 0.40])
ga = np.clip(core + bleed, 0, 1)
g = np.dstack([np.clip(col / np.maximum(ga[..., None], 1e-3), 0, 1), ga])
cv2.imwrite(os.path.join(ROOT, 'assets/ui/menu2_title_glow.png'), (np.clip(g, 0, 1) * 255).astype(np.uint8))
# the box of the letters in the image (for the game to place it): the ink's own span
ys, xs = np.nonzero(inside)
print(f'size {W}x{H}; ink x {xs.min()}..{xs.max()}, y {ys.min()}..{ys.max()}')
