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
# (Noah, Dec 19: "clean up the smearing around the Echo Altar's rune stones above the pillars") the two stones over the pillars stay
# where they are, in the picture itself (nothing cut, nothing filled); the four in the open sky move, each carrying a feathered ring of the
# sky round it so the filled hole under it never shows
# (Noah, Dec 20, 13:52: "there are 7 stones and only 5 pillars visible" - his picks "Remove the 2 extra stones" and "All 5 move, I fix
# smearing") the two high ones (0, 4) painted out of the picture; the five over the pillars cut out clean - nothing of a capital taken (CAP:
# the capital's top row under each) - and lifted UP off it and back (src/Hud.cpp), so a stone never sinks into its pillar
REMOVE = {0, 4}
MOVES = [False, True, True, True, False, True, True]
CAP = {1: 797, 2: 761, 3: 764, 5: 806, 6: 807}
CUT = dict(CAP)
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
    # (Dec 20) its thin pointed tip down to the capital taken with it: grown into the darker pixels joined to it, never past the capital
    loose = ((lum < bgl * 0.92) & ell).astype(np.uint8) * 255
    if i in CUT: loose[CUT[i]:] = 0
    for _ in range(14): part = cv2.dilate(part, np.ones((3, 3), np.uint8)) & loose | part
    cnts, _ = cv2.findContours(part, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    fill = np.zeros_like(part); cv2.drawContours(fill, cnts, -1, 255, -1)
    if i in REMOVE: fill = np.maximum(fill, ell.astype(np.uint8) * 255)   # (a removed stone: its whole place filled)
    masks.append(fill)
    if MOVES[i]: smask = np.maximum(smask, fill)
smask = cv2.morphologyEx(smask, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
alpha = cv2.GaussianBlur(smask.astype(np.float32), (0, 0), 1.0)   # (the stone alone, a soft edge - no ring of sky that smeared the capitals)
stones = np.dstack([img8, np.clip(alpha, 0, 255).astype(np.uint8)])
cv2.imwrite(os.path.join(UI, 'menu2_stones.png'), stones)
# their runes' own light, to pulse with the stone as it moves (the altar's rune layer leaves the moving stones out)
sg = np.clip(Gc - np.maximum(Rc, Bc) * 1.05 - 18, 0, 255) * (alpha / 255.0)
sg = np.clip(sg * 1.8 + cv2.GaussianBlur(sg, (0, 0), 4) * 1.4, 0, 255)
cv2.imwrite(os.path.join(UI, 'menu2_stones_glow.png'), np.dstack([np.full_like(sg, 140), np.full_like(sg, 255), np.full_like(sg, 110), sg]).astype(np.uint8))
# the picture under them: each moving stone's own place, 5 px round and 9 px below (it lifts up to 7 px), never into its capital; the two
# removed stones a little wider. Filled by FSR (texture-aware) so the mountains behind keep their grain
hole = np.zeros_like(smask)
for i, m in enumerate(masks):
    if i in REMOVE:
        hole = np.maximum(hole, cv2.dilate(m, np.ones((11, 11), np.uint8)))
    elif MOVES[i]:
        h = cv2.dilate(m, np.ones((11, 11), np.uint8))
        for dy in range(1, 10): h = np.maximum(h, np.roll(m, dy, 0))
        if i in CAP: h[CAP[i]:] = 0
        hole = np.maximum(hole, h)
fill = np.zeros_like(img8)
cv2.xphoto.inpaint(img8, (hole == 0).astype(np.uint8) * 255, fill, cv2.xphoto.INPAINT_FSR_FAST)
base = np.where(hole[..., None] > 0, fill, img8).astype(np.float32)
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
rune = cv2.GaussianBlur(rune, (0, 0), 1.0) * (1.0 - cv2.dilate(np.maximum(smask, hole), np.ones((9, 9), np.uint8)) / 255.0)   # (the moving stones and the removed ones left out)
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
lines.append('\tinline constexpr Stone kStones[] = { ' + ', '.join(f'{{ {a}.0f, {b}.0f, {c}.0f, {e}.0f, {str(m).lower()} }}' for k, ((a, b, c, e), m) in enumerate(zip(STONES, MOVES)) if k not in REMOVE) + ' };')
lines.append(f'\tconstexpr float kDragon[4] = {{ {DRAGON[0]}.0f, {DRAGON[1]}.0f, {DRAGON[2]}.0f, {DRAGON[3]}.0f }};   // centre x y, radii x y')
lines.append(f'\tconstexpr float kAltar[4] = {{ {ALT[0]}.0f, {ALT[1]}.0f, {ALT[2]}.0f, {ALT[3]}.0f }};')
lines.append('}')
open(os.path.join(ROOT, 'src/MenuScene2.h'), 'w').write('\n'.join(lines) + '\n')
print('menu2: base, aurora, runes, MenuScene2.h written')
