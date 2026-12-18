"""(Noah, Dec 18: the Ward-Shield carried Skyrim's dragon emblem from his picture - his pick "Yes, our dragon") the emblem in the shield's
picture (build/wardshield/up4.png, 4x of references/eleven/40.png; the original kept as up4_skyrimlogo.png) taken out and our own winged
dragon - the Echo Altar heart stone's (references/eleven2/altar_heartstone.png) - laid in its place in the emblem's own glowing gold.
    python3 tools/shielddragon.py"""
import pathlib, cv2, numpy as np
ROOT = pathlib.Path(__file__).resolve().parent.parent
src = cv2.imread(str(ROOT / 'build/wardshield/up4_skyrimlogo.png')).astype(np.float32)
hs = cv2.imread(str(ROOT / 'references/eleven2/altar_heartstone.png')).astype(np.float32)
# the emblem in 40.png's coordinates -> up4 (matched: 40.png x595,y215 sits at up4 808,860)
to4 = lambda x, y: (4 * (x - 595) + 808, 4 * (y - 215) + 860)
poly = np.array([to4(640, 211), to4(687, 283), to4(652, 345), to4(652, 371), to4(628, 371), to4(628, 345), to4(593, 283)], np.int32)
reg = np.zeros(src.shape[:2], np.uint8); cv2.fillPoly(reg, [poly], 1)
lum = src.mean(2); bg = cv2.GaussianBlur(lum, (0, 0), 40)
logo = ((lum - bg > 18) & (reg > 0)).astype(np.uint8)
logo = cv2.morphologyEx(logo, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
ring_ = src[(lum - bg > 30)]
gold = np.median(src[(lum - bg > 25) & (lum < np.percentile(lum, 97))], 0) * np.array([0.82, 0.95, 1.08])   # (the ring's own warm gold, not its white-hot core)
hole = cv2.dilate(np.maximum(logo, cv2.erode(reg, np.ones((25, 25), np.uint8))), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31)))   # (the whole diamond, not only its bright strokes)
base = cv2.inpaint(np.clip(src, 0, 255).astype(np.uint8), hole, 21, cv2.INPAINT_TELEA).astype(np.float32)
# the stone's own grain back over the filled hole (a soft-hard noise at the stone's own strength, never a tiled patch)
rng = np.random.default_rng(40)
sd = float(np.std((src - cv2.GaussianBlur(src, (0, 0), 6)).mean(2)[(reg == 0) & (np.abs(lum - bg) < 15)]))
nz = cv2.GaussianBlur(rng.standard_normal(src.shape[:2]).astype(np.float32), (0, 0), 1.3) * 2.2 + cv2.GaussianBlur(rng.standard_normal(src.shape[:2]).astype(np.float32), (0, 0), 5) * 6
nz = nz / max(1e-3, nz.std()) * sd
hpw = np.repeat(nz[..., None], 3, 2)
hb = cv2.GaussianBlur(hole.astype(np.float32), (0, 0), 6)[..., None]
base = base + hpw * hb
# our dragon off the heart stone: its blue inlay inside the inner circle
cx, cy, R = 635, 372, 93
yy, xx = np.mgrid[0:hs.shape[0], 0:hs.shape[1]]
blv = cv2.GaussianBlur(np.clip((hs[..., 0] - hs[..., 2] - 18) / 30.0, 0, 1), (0, 0), 1.2)
bl = ((blv > 0.5) & ((np.hypot(xx - cx, yy - cy) < R) | ((np.abs(xx - cx - 3) < 16) & (yy > cy) & (yy < cy + 122)))).astype(np.uint8)   # (the tail runs down past the ring)
bl = cv2.morphologyEx(bl, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
n, lab, st, _ = cv2.connectedComponentsWithStats(bl); big = 1 + st[1:, 4].argmax()
keep = np.isin(lab, [big] + [i for i in range(1, n) if st[i, 4] > 120 and np.hypot(st[i, 0] + st[i, 2] / 2 - cx, st[i, 1] + st[i, 3] / 2 - cy) < R * 0.75])
dm = keep.astype(np.uint8)
inv_ = (1 - dm).astype(np.uint8); n2, lab2, st2, _ = cv2.connectedComponentsWithStats(inv_)
for i in range(1, n2):
    if st2[i, 4] < 60: dm[lab2 == i] = 1   # (pin-holes in the inlay filled)
dm = dm.astype(np.float32)
ys, xs = np.nonzero(dm); bx0, bx1, by0, by1 = xs.min(), xs.max(), ys.min(), ys.max()
crop = dm[by0:by1 + 1, bx0:bx1 + 1]; shade = (hs[by0:by1 + 1, bx0:bx1 + 1, 0] / 255.0)
tgt_h = 4 * 158; sc = tgt_h / crop.shape[0]; tw = int(crop.shape[1] * sc)
cm = cv2.resize(cv2.GaussianBlur(crop, (0, 0), 0.9), (tw, tgt_h), interpolation=cv2.INTER_CUBIC)
cm = np.clip((cm - 0.5) * 3 + 0.5, 0, 1)   # (a clean edge at 4x)
sh = cv2.resize(shade, (tw, tgt_h), interpolation=cv2.INTER_CUBIC)
cxu, cyu = to4(640, 290)
oy, ox = cyu - tgt_h // 2, cxu - tw // 2
A = np.zeros(src.shape[:2], np.float32); S = np.zeros(src.shape[:2], np.float32)
A[oy:oy + tgt_h, ox:ox + tw] = cm; S[oy:oy + tgt_h, ox:ox + tw] = sh
shn = S / max(1e-3, np.percentile(S[A > 0.5], 90))
rim_ = np.clip(A - cv2.erode(A, np.ones((13, 13), np.uint8)), 0, 1)
rim_ = cv2.GaussianBlur(rim_, (0, 0), 2.0)[..., None]
metal = (base.mean(2) / max(1.0, np.percentile(base.mean(2), 60)))[..., None]
col = gold[None, None, :] * (0.55 + 0.35 * np.clip(shn, 0, 1.2))[..., None] * (0.75 + 0.35 * metal)
col = col * (1 - rim_) + np.minimum(gold * 1.55 + 25, 255)[None, None, :] * rim_   # (its edges bright, as the emblem's own glowing gold)
groove = np.clip(cv2.GaussianBlur(A, (0, 0), 5) - A, 0, 1)[..., None]   # (cut into the steel: a thin dark groove round the inlay)
out = base * (1 - 0.55 * groove)
out = out * (1 - A[..., None]) + col * A[..., None]
glow = cv2.GaussianBlur(A, (0, 0), 16)[..., None]
out = out + glow * gold[None, None, :] * 0.22
cv2.imwrite(str(ROOT / 'build/wardshield/up4.png'), np.clip(out, 0, 255).astype(np.uint8))
cv2.imwrite('/tmp/side/shield_emblem.jpg', np.hstack([np.clip(src, 0, 255), np.clip(out, 0, 255)])[700:1600, 650:1350].astype(np.uint8) if False else np.hstack([src[700:1600, 650:1350], out[700:1600, 650:1350]]).clip(0, 255).astype(np.uint8))
print('gold', gold.round(), 'dragon', crop.shape, '->', (tgt_h, tw))
