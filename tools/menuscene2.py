"""(Noah, Dec 19: "Splitting it into different layers with animations sounds awesome" - his ElevenLabs menu picture with our real Echo Altar,
references/cards/menu_bg_eleven.png; his picks: "Use it, I upscale", animated "Aurora + dragon, Fog + snow, Altar alive", the layout
"Title top, words left") the new main menu's layers:

  assets/ui/menu2_base.jpg    the picture upscaled 4x (Real-ESRGAN general-x4v3) and set at 2560x1440, the aurora behind the title a
                              little darker
  assets/ui/menu2_aurora.png  the aurora's own light (its green over the sky's), drawn again on top and rippled
  assets/ui/menu2_runes.png   the altar's green runes and rune circle, pulsed
  assets/ui/menu2_stones.png  the six floating rune stones cut out (the picture under them filled in), each bobbing and swaying
  src/MenuScene2.h            the depth of every grid point (Depth Anything V2, near is high) for the parallax mesh, the floating stones'
                              boxes (they bob and sway), the dragon in the clouds (it drifts and breathes)

    python3 tools/menuscene2.py          (the 4x upscale is cached in build/menu2/up4.png)
"""
import os, sys
import numpy as np, cv2
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
# (Noah, Dec 20: "here is the new background image ... I upscaled the menu image") his new picture, already 2560 x 1440 (his own upscale):
# used as it is, no upscale of ours and no sharpening. The Dec 19 picture's settings are in the repo history.
SRC = os.path.join(ROOT, 'references/cards/menu_bg_eleven2.png')
B = os.path.join(ROOT, 'build/menu3'); os.makedirs(B, exist_ok=True)
UI = os.path.join(ROOT, 'assets/ui')
GW, GH = 128, 72   # the parallax grid (cells of 20 px at 2560)

big = cv2.imread(SRC)
if big.shape[:2] != (1440, 2560): big = cv2.resize(big, (2560, 1440), interpolation=cv2.INTER_LANCZOS4)

f = big.astype(np.float32)
Bc, Gc, Rc = f[..., 0], f[..., 1], f[..., 2]
yy, xx = np.mgrid[0:1440, 0:2560].astype(np.float32)
# --- the aurora's light: green standing above both other channels, in the sky (above the mountains' line)
green = np.clip(Gc - np.maximum(Rc, Bc) * 1.02, 0, 255)
sky = np.clip((760 - yy) / 160.0, 0, 1)
aur = cv2.GaussianBlur(green * sky, (0, 0), 1.5)
ALT0 = (1330, 620, 2010, 1090)
aur[ALT0[1]:ALT0[3], ALT0[0]:ALT0[2]] = 0
# behind the title (top middle): the picture's aurora a little darker so the words read
title = 0.0 * np.exp(-(((xx - 1280) / 820.0) ** 2 + ((yy - 190) / 170.0) ** 2))
base = f.copy()
# --- the floating stones cut out (GrabCut in each box), the picture under them filled in, so each can bob and sway on its own
STONES = [(1409, 681, 20, 34), (1412, 764, 19, 34), (1539, 728, 15, 29), (1787, 732, 15, 28), (1872, 692, 17, 33), (1869, 772, 18, 35), (1973, 776, 13, 29)]
img8 = np.clip(f, 0, 255).astype(np.uint8)
smask = np.zeros((1440, 2560), np.uint8)
lum = cv2.cvtColor(img8, cv2.COLOR_BGR2GRAY).astype(np.float32)
grn = (Gc - np.maximum(Rc, Bc)) > 25
CUT = {1: 797, 5: 806}   # (a stone sitting on a pillar's capital: nothing of the capital taken with it)
# (Noah, Dec 19: "clean up the smearing around the Echo Altar's rune stones above the pillars") the two stones over the pillars stay
# where they are, in the picture itself (nothing cut, nothing filled); the four in the open sky move, each carrying a feathered ring of the
# sky round it so the filled hole under it never shows
MOVES = [True, False, False, False, True, False, False]   # (Dec 20 picture: the two high in the open sky move; the five just over the pillars stay)
masks = []
for i, (cx, cy, hw, hh) in enumerate(STONES):
    ell = (((xx - cx) / (hw + 9)) ** 2 + ((yy - cy) / (hh + 9)) ** 2) <= 1.0
    ring = ((((xx - cx) / (hw + 18)) ** 2 + ((yy - cy) / (hh + 18)) ** 2) <= 1.0) & ~ell
    bgl = float(np.median(lum[ring]))
    part = (((lum < bgl * 0.72) | grn) & ell).astype(np.uint8) * 255
    if i in CUT: part[CUT[i]:] = 0
    part = cv2.morphologyEx(part, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(part)
    if n > 1:
        keep = 1 + np.argsort(-st[1:, 4])[:1]
        part = np.isin(lab, keep).astype(np.uint8) * 255
    cnts, _ = cv2.findContours(part, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    fill = np.zeros_like(part); cv2.drawContours(fill, cnts, -1, 255, -1)
    masks.append(fill)
    if MOVES[i]: smask = np.maximum(smask, fill)
smask = cv2.morphologyEx(smask, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
soft = cv2.GaussianBlur(smask.astype(np.float32), (0, 0), 1.2)
# each moving stone's sprite: the stone, and round it a ring of its own sky fading out over 16 px (the hole under it is 8 px)
dist = cv2.distanceTransform(255 - smask, cv2.DIST_L2, 5)
ring = np.clip(1.0 - (dist - 9.0) / 8.0, 0, 1) * 255
others = np.zeros_like(smask)
for i, m in enumerate(masks):
    if not MOVES[i]: others = np.maximum(others, cv2.dilate(m, np.ones((5, 5), np.uint8)))
ring[others > 0] = 0
alpha = np.maximum(soft, ring)
stones = np.dstack([img8, np.clip(alpha, 0, 255).astype(np.uint8)])
cv2.imwrite(os.path.join(UI, 'menu2_stones.png'), stones)
hole = cv2.dilate(smask, np.ones((17, 17), np.uint8))
base = cv2.inpaint(img8, hole, 9, cv2.INPAINT_TELEA).astype(np.float32)

base *= (1.0 - 0.32 * title)[..., None]
cv2.imwrite(os.path.join(UI, 'menu2_base.jpg'), np.clip(base, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 93])
a = np.clip(aur * 2.2, 0, 255)
rgba = np.dstack([np.full_like(a, 165), np.full_like(a, 255), np.full_like(a, 140), a]).astype(np.uint8)   # (BGRA)
cv2.imwrite(os.path.join(UI, 'menu2_aurora.png'), cv2.resize(rgba, (1280, 720), interpolation=cv2.INTER_AREA))
# --- the altar's runes: the bright green on the altar (its rune circle, the heart stone, the stones' runes)
ALT = (1330, 620, 2010, 1090)   # x0 y0 x1 y1 of the altar in the 2560 picture
box = np.zeros((1440, 2560), np.float32); box[ALT[1]:ALT[3], ALT[0]:ALT[2]] = 1
box = cv2.GaussianBlur(box, (0, 0), 12)
rune = np.clip(Gc - np.maximum(Rc, Bc) * 1.05 - 18, 0, 255) * box
rune = cv2.GaussianBlur(rune, (0, 0), 1.0) * (1.0 - cv2.dilate(smask, np.ones((9, 9), np.uint8)) / 255.0)
r = np.clip(rune * 1.8, 0, 255)
cv2.imwrite(os.path.join(UI, 'menu2_runes.png'), np.dstack([np.full_like(r, 150), np.full_like(r, 255), np.full_like(r, 120), r]).astype(np.uint8))
# the runes' light spilling round them (laid on as light, breathing with them): two soft blurs of the runes, its green the same
gl = cv2.GaussianBlur(rune, (0, 0), 6) * 2.2 + cv2.GaussianBlur(rune, (0, 0), 18) * 1.6
gl = np.clip(gl, 0, 255)
cv2.imwrite(os.path.join(UI, 'menu2_runes_glow.png'), np.dstack([np.full_like(gl, 140), np.full_like(gl, 255), np.full_like(gl, 110), gl]).astype(np.uint8))
# --- the depth grid (Depth Anything V2 small, at 1280x720; cached)
dp = os.path.join(B, 'depth.npy')
if not os.path.exists(dp):
    from depthmap import depth
    np.save(dp, depth(np.ascontiguousarray(cv2.resize(big, (1280, 720))[..., ::-1])))
d = np.load(dp)
d = cv2.GaussianBlur(d, (0, 0), 3.0)   # (soft: the mesh bends, never tears)
g = cv2.resize(d, (GW + 1, GH + 1), interpolation=cv2.INTER_AREA)
q = np.clip(g * 255, 0, 255).astype(np.uint8)
# --- the floating stones (2560 px boxes: cx, cy, half-width, half-height) and the dragon in the clouds (an ellipse)
DRAGON = (1660, 80, 380, 75)
lines = ['// tools/menuscene2.py - the new main menu\'s parallax depth and moving pieces (Noah, Dec 19). Generated: do not edit.',
         '#pragma once', '#include <cstdint>', 'namespace menu2 {',
         f'\tconstexpr int kGW = {GW}, kGH = {GH};',
         '\tinline constexpr std::uint8_t kDepth[(kGH + 1) * (kGW + 1)] = {']
flat = q.reshape(-1)
for i in range(0, len(flat), 40):
    lines.append('\t\t' + ', '.join(str(int(v)) for v in flat[i:i + 40]) + ',')
lines.append('\t};')
ag = np.clip(cv2.resize(cv2.GaussianBlur(aur, (0, 0), 12), (GW + 1, GH + 1), interpolation=cv2.INTER_AREA) * 3.0, 0, 255).astype(np.uint8).reshape(-1)
lines.append('\tinline constexpr std::uint8_t kAurora[(kGH + 1) * (kGW + 1)] = {')
for i in range(0, len(ag), 40):
    lines.append('\t\t' + ', '.join(str(int(v)) for v in ag[i:i + 40]) + ',')
lines.append('\t};')
lines.append('\tstruct Stone { float cx, cy, hw, hh; bool moves; };')
lines.append('\tinline constexpr Stone kStones[] = { ' + ', '.join(f'{{ {a}.0f, {b}.0f, {c}.0f, {e}.0f, {str(m).lower()} }}' for (a, b, c, e), m in zip(STONES, MOVES)) + ' };')
lines.append(f'\tconstexpr float kDragon[4] = {{ {DRAGON[0]}.0f, {DRAGON[1]}.0f, {DRAGON[2]}.0f, {DRAGON[3]}.0f }};   // centre x y, radii x y')
lines.append(f'\tconstexpr float kAltar[4] = {{ {ALT[0]}.0f, {ALT[1]}.0f, {ALT[2]}.0f, {ALT[3]}.0f }};')
lines.append('}')
open(os.path.join(ROOT, 'src/MenuScene2.h'), 'w').write('\n'.join(lines) + '\n')
print('menu2: base, aurora, runes, MenuScene2.h written')
