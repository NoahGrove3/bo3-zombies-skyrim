"""(Noah, Dec 19: "I also want the prompt to be a background behind the text that matches my mods theme") his ElevenLabs stone plaque
(references/cards/title_plaque_eleven.png: knotwork border, a winged dragon at each end, green-lit cracks) cut off its black backdrop and
split like the title: the stone (cracks dark) and the green light of its cracks alone, which the game pulses with the letters'.
  assets/ui/menu2_plaque.png, assets/ui/menu2_plaque_glow.png (3072 wide). The band for the letters: BAND (in that image's pixels)."""
import os, numpy as np, cv2
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
Y0, OW = 180, 3072                                   # (the crop's top in his 1280x720 picture; the output's width)
S = OW / 1280
up = cv2.imread(os.path.join(ROOT, 'build/plaque/up4.png')).astype(np.float32) / 255
img = cv2.resize(up, (OW, int(up.shape[0] * OW / up.shape[1])), interpolation=cv2.INTER_AREA)
H, W = img.shape[:2]
lum = img.mean(2)
# the plaque's shape: everything brighter than the black, holes filled, its edge feathered by its own light
m = (cv2.GaussianBlur(lum, (0, 0), 2) > 0.045).astype(np.uint8)
m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8))
n, lab, st, _ = cv2.connectedComponentsWithStats(m)
m = (lab == 1 + np.argmax(st[1:, cv2.CC_STAT_AREA])).astype(np.uint8)
ff = m.copy(); cv2.floodFill(ff, None, (0, 0), 2); m = np.where(ff == 2, 0, 1).astype(np.uint8)
edge = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 2.5)
a = np.clip(np.minimum(edge * 1.2, np.clip(lum / 0.06, 0, 1) + (cv2.erode(m, np.ones((15, 15), np.uint8)) > 0)), 0, 1)
# the green of its cracks
green = np.clip(img[..., 1] - np.maximum(img[..., 0], img[..., 2]) - 0.06, 0, 1)
gm = cv2.GaussianBlur(np.clip(green * 3.0, 0, 1), (0, 0), 0.6)
stone = img * (1 - gm[..., None]) + np.minimum(lum, 0.16)[..., None] * gm[..., None]
stone = stone * (1 - 0.6 * np.clip(cv2.GaussianBlur(gm, (0, 0), 1.2) * 1.6, 0, 1))[..., None]
# the smooth band a little recessed and darker, so the lighter carved letters stand out from it
bx0, by0, bx1, by1 = int(310 * S), int((295 - Y0) * S), int(970 * S), int((425 - Y0) * S)
rec = np.zeros((H, W), np.float32); rec[by0:by1, bx0:bx1] = 1
rec = cv2.GaussianBlur(rec, (0, 0), 40)
stone = stone * (1 - 0.42 * rec)[..., None]
cv2.imwrite(os.path.join(ROOT, 'assets/ui/menu2_plaque.png'), (np.dstack([np.clip(stone, 0, 1), a]) * 255).astype(np.uint8))
hot = img * gm[..., None]
bleed = cv2.GaussianBlur(gm, (0, 0), 6) * 0.35
col = hot + bleed[..., None] * np.array([0.30, 0.95, 0.38])
ga = np.clip(col.max(2), 0, 1) * a
cv2.imwrite(os.path.join(ROOT, 'assets/ui/menu2_plaque_glow.png'), (np.dstack([np.clip(col / np.maximum(ga[..., None], 1e-3), 0, 1), ga]) * 255).astype(np.uint8))
band = (int(310 * S), int((295 - Y0) * S), int(970 * S), int((425 - Y0) * S))
print('size', W, H, 'band', band)
