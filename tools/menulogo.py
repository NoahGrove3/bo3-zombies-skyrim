"""(Noah, Dec 19: "a logo above the menu selections on the top left could look good") his ElevenLabs logo (references/cards/logo_eleven.png:
a stone dragon skull in a rune ring, stone wings, green-lit cracks and eyes; upscaled 4x) with its own transparency (the outside and the open middle
of the ring) and split like the title: assets/ui/menu2_logo.png (the stone, cracks dark) and menu2_logo_glow.png (the
green light alone, pulsed by the game). Cropped to the logo; 1600 wide."""
import os, numpy as np, cv2
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
up = cv2.imread(os.path.join(ROOT, 'build/logo/up4.png')).astype(np.float32) / 255
# his picture comes with its own transparency (the backdrop and the ring's open middle already clear): that alpha, brought up 4x
src_a = cv2.imread(os.path.join(ROOT, 'references/cards/logo_eleven.png'), -1)[..., 3].astype(np.float32) / 255
a = np.clip(cv2.resize(src_a, (up.shape[1], up.shape[0]), interpolation=cv2.INTER_CUBIC), 0, 1)
a = np.clip((a - 0.5) * 1.6 + 0.5, 0, 1)   # (its soft edge firmed a little after the upscale)
img = up
ys, xs = np.nonzero(a > 0.05); y0, y1, x0, x1 = ys.min() - 8, ys.max() + 8, xs.min() - 8, xs.max() + 8
img, a = img[y0:y1, x0:x1], a[y0:y1, x0:x1]
OW = 1600; OH = int(img.shape[0] * OW / img.shape[1])
img = cv2.resize(img, (OW, OH), interpolation=cv2.INTER_AREA); a = cv2.resize(a, (OW, OH), interpolation=cv2.INTER_AREA)
lum = img.mean(2)
green = np.clip(img[..., 1] - np.maximum(img[..., 0], img[..., 2]) - 0.06, 0, 1)
gm = cv2.GaussianBlur(np.clip(green * 3.0, 0, 1), (0, 0), 0.6)
stone = img * (1 - gm[..., None]) + np.minimum(lum, 0.16)[..., None] * gm[..., None]
stone = stone * (1 - 0.6 * np.clip(cv2.GaussianBlur(gm, (0, 0), 1.2) * 1.6, 0, 1))[..., None]
stone = stone * 0.82   # (a little darker than the picture's white-lit stone, for the night scene)
cv2.imwrite(os.path.join(ROOT, 'assets/ui/menu2_logo.png'), (np.dstack([np.clip(stone, 0, 1), a]) * 255).astype(np.uint8))
# the green split three ways (Noah, Dec 19: "make the runic symbols glow green in a circle indicating a loading circle. Also make the green
# eyes pulse green"): the runes in the ring (a band round its middle), the two eyes, and the cracks - each its own layer of light
RC, R0, R1 = (800, 448), 300, 405                     # (the ring's middle and the runes' band, in this 1600-wide image)
EYES = [(701, 451), (898, 451)]
yy, xx = np.mgrid[0:OH, 0:OW].astype(np.float32)
rr = np.hypot(xx - RC[0], yy - RC[1])
m_runes = ((rr > R0) & (rr < R1)).astype(np.float32)
m_eyes = np.zeros((OH, OW), np.float32)
for ex, ey in EYES: m_eyes = np.maximum(m_eyes, (np.hypot(xx - ex, yy - ey) < 70).astype(np.float32))
m_runes = cv2.GaussianBlur(m_runes, (0, 0), 4); m_eyes = cv2.GaussianBlur(m_eyes, (0, 0), 4)
m_cracks = np.clip(1 - m_runes - m_eyes, 0, 1)
def glow(mask, name, bleed_k=1.0):
    g = gm * mask
    hot = img * g[..., None]
    bl = (cv2.GaussianBlur(g, (0, 0), 5) * 0.4 + cv2.GaussianBlur(g, (0, 0), 14) * 0.2) * bleed_k
    col = hot + bl[..., None] * np.array([0.30, 0.95, 0.38])
    ga = np.clip(col.max(2), 0, 1)
    cv2.imwrite(os.path.join(ROOT, 'assets/ui', name), (np.dstack([np.clip(col / np.maximum(ga[..., None], 1e-3), 0, 1), ga]) * 255).astype(np.uint8))
glow(m_cracks, 'menu2_logo_glow.png'); glow(m_runes, 'menu2_logo_runes.png', 1.3); glow(m_eyes, 'menu2_logo_eyes.png', 1.6)
print('logo', OW, OH)
