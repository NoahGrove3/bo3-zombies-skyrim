"""(Noah, Dec 20: "the main menu UI pop-ups still match the old main menu loading screen" - his picks: the question boxes on a
"Stone panel, green cracks", the choices "Like the menu words") PANEL=1 makes the panel the questions stand on: the same stone, a slab with
chamfered corners, its groove and a notch at each side - assets/ui/menu2_panel.png + menu2_panel_glow.png (1600 x 720).

(Noah, Dec 19: "the menu selection look needs some elevation so it matches my mod better" - his picks: a Stone plate behind the chosen
word, the word Silver lit green, the plate Slides to the word, the word Steps right, a Sound on move) the plate: a carved bar cut from his
ElevenLabs stone (references/cards/title_stone_eleven.png, the same stone as the title - build/titlestone/up4.png), chamfered ends coming to
a point, an inset groove round it, a diamond rune notch at each end, a rounded bevel lit from the upper left, its cut side and soft shadow.
  assets/ui/menu2_plate.png       the stone bar (its cracks dark), RGBA
  assets/ui/menu2_plate_glow.png  the green light of his cracks, the groove and the two notches, RGBA (laid on as light, pulsed in game)"""
import os, math, numpy as np, cv2
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PANEL = os.environ.get('PANEL') == '1'; ALTAR = os.environ.get('ALTAR') == '1'      # (ALTAR=1, Dec 24: the Echo Altar's own menu slab, assets/ui/altar_slab*.png, its glow white: green cursed, blue freed in game)
if ALTAR:
    PANEL = True; W, H = 2200, 1190
    BX0, BX1, BY0, BY1, TIP = 40, 2160, 30, 1130, 84
    poly = np.array([[BX0, BY0 + TIP], [BX0 + TIP, BY0], [BX1 - TIP, BY0], [BX1, BY0 + TIP], [BX1, BY1 - TIP], [BX1 - TIP, BY1], [BX0 + TIP, BY1], [BX0, BY1 - TIP]], np.int32)
elif PANEL:
    W, H = 1600, 720
    BX0, BX1, BY0, BY1, TIP = 60, 1540, 40, 650, 56
    poly = np.array([[BX0, BY0 + TIP], [BX0 + TIP, BY0], [BX1 - TIP, BY0], [BX1, BY0 + TIP], [BX1, BY1 - TIP], [BX1 - TIP, BY1], [BX0 + TIP, BY1], [BX0, BY1 - TIP]], np.int32)
else:
    W, H = 1600, 320                      # (the bar 1480 x 210, room for its side and shadow)
    BX0, BX1, BY0, BY1, TIP = 60, 1540, 40, 250, 90
    poly = np.array([[BX0, (BY0 + BY1) // 2], [BX0 + TIP, BY0], [BX1 - TIP, BY0], [BX1, (BY0 + BY1) // 2], [BX1 - TIP, BY1], [BX0 + TIP, BY1]], np.int32)
NAME = 'altar_slab' if ALTAR else 'menu2_panel' if PANEL else 'menu2_plate'
m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [poly * 4], 255, cv2.LINE_AA, shift=2)
M = m.astype(np.float32) / 255; inside = M > 0.5
dist = cv2.distanceTransform(inside.astype(np.uint8), cv2.DIST_L2, 5)
# the groove: an inset line 16 px in from the edge; the notches: a small diamond near each tip
groove = np.clip(1 - np.abs(dist - 17) / 2.2, 0, 1)
notch = np.zeros((H, W), np.float32)
cy = (BY0 + BY1) / 2
for cx in ((BX0 + 40, BX1 - 40) if PANEL else (BX0 + 72, BX1 - 72)):
    yy, xx = np.mgrid[0:H, 0:W]
    dd = np.abs(xx - cx) / 21 + np.abs(yy - cy) / 34
    notch = np.maximum(notch, np.clip((1 - dd) * 6, 0, 1) - np.clip((0.55 - dd) * 6, 0, 1))   # (a diamond outline, its middle uncut)
# his stone: one window of the picture where a crack or two runs (as the title's letters)
pic = cv2.imread(os.path.join(ROOT, 'build/titlestone/up4.png')).astype(np.float32) / 255
SC = 1.95 if ALTAR else 1.3
pic = cv2.resize(pic, (int(pic.shape[1] * SC / 4), int(pic.shape[0] * SC / 4)), interpolation=cv2.INTER_AREA)
pg = np.clip(pic[..., 1] - np.maximum(pic[..., 0], pic[..., 2]) - 0.10, 0, 1)
rng = np.random.default_rng(1919); best = None
for _ in range(200):
    ox, oy = rng.integers(0, pic.shape[1] - W), rng.integers(0, pic.shape[0] - H)
    s = pg[oy:oy + H, ox:ox + W].mean()
    if best is None or abs(s - (.012 if ALTAR else 0.02)) < best[0]: best = (abs(s - (.012 if ALTAR else 0.02)), ox, oy)
_, ox, oy = best
band = pic[oy:oy + H, ox:ox + W].copy(); gr = pg[oy:oy + H, ox:ox + W]
glow_m = cv2.GaussianBlur(np.clip(gr * 3.0, 0, 1), (0, 0), 0.6)
crack_dark = np.clip(cv2.GaussianBlur(glow_m, (0, 0), 1.2) * 1.6, 0, 1)
lum = band.mean(2, keepdims=True)
stone = band * (1 - glow_m[..., None]) + np.minimum(lum, 0.18) * glow_m[..., None] * np.array([0.9, 1.0, 0.9])
stone = stone * (1 - 0.75 * crack_dark[..., None])
stone = cv2.cvtColor(np.clip(stone, 0, 1).astype(np.float32), cv2.COLOR_BGR2HSV); stone[..., 1] *= 0.35; stone = cv2.cvtColor(stone, cv2.COLOR_HSV2BGR)
stone *= (0.36 if ALTAR else 0.48 if PANEL else 0.62)                                                  # (a touch darker than the letters: the word stands on it)
cut = np.clip(groove + notch, 0, 1)
bev = np.sin(np.clip(dist / 16.0, 0, 1) * math.pi / 2)
rel = cv2.GaussianBlur(lum[..., 0], (0, 0), 1.0)
hgt = bev + (rel - rel.mean()) * 0.3 * bev - crack_dark * 0.35 - cut * 0.5
gy, gx = np.gradient(cv2.GaussianBlur(hgt, (0, 0), 0.8) * 10)
n = np.dstack([-gx, -gy, np.ones_like(gx)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
Lv = np.array([-0.5, -0.65, 0.58]); Lv /= np.linalg.norm(Lv)
diff = np.clip((n * Lv).sum(2), 0, 1)
rim = np.clip(1 - np.abs(dist - 2.5) / 2.5, 0, 1) * np.clip(-gy * 0.3 - gx * 0.2, 0, 1)
face = np.clip(stone * (0.72 + 0.85 * diff[..., None]) * (1 - 0.45 * cut[..., None]) + rim[..., None] * 0.12, 0, 1)
DEP = 16
side = np.zeros((H, W), np.float32)
for k in range(DEP, 0, -1):
    side = np.maximum(side, np.roll(np.roll(inside, k, 0), int(k * 0.35), 1) * (1 - k / DEP * 0.55))
side *= ~inside
side_col = stone * 0.33 * (0.55 + 0.45 * side[..., None])
shadow = cv2.GaussianBlur(np.roll(np.roll(inside | (side > 0), 12, 0), 7, 1).astype(np.float32), (0, 0), 11) * 0.75
a = np.clip(M + (side > 0), 0, 1)
rgb = face * inside[..., None] + side_col * ((side > 0) & ~inside)[..., None]
a_all = np.clip(a + shadow * (1 - a), 0, 1)
out = np.dstack([np.clip(rgb * a[..., None] / np.maximum(a_all[..., None], 1e-3), 0, 1), a_all])
cv2.imwrite(os.path.join(ROOT, f'assets/ui/{NAME}.png'), (out * 255).astype(np.uint8))
# the glow: his cracks' own green, plus the groove and the notches lit (the groove fainter), a soft bleed just past them
gin = (glow_m + cut * np.where(notch > groove, 0.9, 0.22)) * cv2.GaussianBlur(M, (0, 0), 0.8)
gin = np.clip(gin, 0, 1)
hot = band * glow_m[..., None] * M[..., None] + (cut * M)[..., None] * np.array([0.35, 1.0, 0.45]) * np.where(notch > groove, 0.8, 0.35)[..., None]
bleed = cv2.GaussianBlur(gin, (0, 0), 4) * 0.35 + cv2.GaussianBlur(gin, (0, 0), 14) * 0.2
col = hot + bleed[..., None] * np.array([0.30, 0.95, 0.38])
ga = np.clip(col.max(2), 0, 1)
if ALTAR: col = np.repeat(ga[..., None], 3, 2)
g = np.dstack([np.clip(col / np.maximum(ga[..., None], 1e-3), 0, 1), ga])
cv2.imwrite(os.path.join(ROOT, f'assets/ui/{NAME}_glow.png'), (g * 255).astype(np.uint8))
print(f'plate {W}x{H}, bar x {BX0}..{BX1}, y {BY0}..{BY1}')
