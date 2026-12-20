"""(Noah, Dec 15, 23:52: "Make sure you're using the new models with the references I gave you recently") the Tablet's and the Dragon
Priests' weapons rebuilt from his ElevenLabs pictures (references/eleven/NN.png, the catch-up board's numbers) the way the four new Tablet
weapons were (tools/tabletnew.py): each picture cut on its outline, stood point-up, upscaled 4x (Real-ESRGAN x4plus) - build/<key>/up4.png,
references/<key>/outline.png - and its settings for tools/outlineweapon.py worked out from the outline itself (build/<key>/auto.json):
the turned grip the narrow run down to the pommel, the head or blade above it, its length and foot the game model's own (so the hand and
the scale stay where they were).

    python3 tools/refbuild.py [key ...]"""
import json, pathlib, subprocess, sys
import cv2, numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).parent))
ROOT = pathlib.Path(__file__).resolve().parent.parent
MESH = ROOT / 'assets/fx/Meshes/CurseOfAlduin'
# key: (picture, quarter turns point-up, the game model it replaces, its Prn, glow kind, emit colour)
PICS = {
    # (Dec 16, 14:03: "I want to use our old model for the gravebell mace" - its Nov 29 model, git 32081f16, not rebuilt from #5)
    'riverstone': ('06', -1, 'tablet/riverstone.nif', 'WeaponBack', 'cyan', '0.45,0.75,1.0'),
    'wyrmtooth': ('09', 0, 'reapers/dragonTeeth.nif', 'WeaponBack', 'ember', '0.9,0.15,0.1'),
    'lanternwick': ('10', 1, 'tablet/lanternwick.nif', 'WeaponBack', 'cyan', '0.6,0.85,1.0'),
    'eclipse': ('13', -1, 'tablet/eclipse.nif', 'WeaponBack', 'cyan', '0.55,0.8,1.0'),
    'bonereaper': ('15', 0, 'reapers/Skeleton.nif', 'WeaponBack', 'violet', '0.8,0.85,0.8'),
    'fushammer': ('17', 0, 'tablet/fushammer.nif', 'WeaponBack', 'cyan', '0.85,0.9,0.95'),
    'soulrender': ('19', 0, 'tablet/soulrender.nif', 'WeaponMace', 'violet', '0.55,0.35,1.0'),
    'bound': ('22', 0, 'tablet/bound.nif', 'WeaponMace', 'violet', '0.6,0.2,0.95'),
    'giantclub': ('26', -1, 'tablet/giantclub.nif', 'WeaponBack', 'ember', '0.6,0.5,0.36'),
    'keyhammer': ('41', -1, 'priests/vahlok_keyhammer.nif', 'WeaponBack', 'cyan', '0.45,1.0,0.55'),
    'mistblade': ('42_clean', -1, 'priests/nahkriin_mistblade.nif', 'WeaponSword', 'cyan', '0.7,0.86,1.0'),
    'windcutter': ('43', -1, 'priests/volsung_windcutter.nif', 'WeaponSword', 'cyan', '0.6,0.95,1.0'),
    'glacier': ('44', -1, 'priests/zahkriisos_greatsword.nif', 'WeaponBack', 'cyan', '0.6,0.85,1.0'),
    'stormblade': ('45', 1, 'priests/otar_stormblade.nif', 'WeaponSword', 'cyan', '0.5,0.7,1.0'),
    'sacrifice': ('46', -1, 'priests/rahgot_dagger.nif', 'WeaponDagger', 'violet', '0.45,0.95,0.3'),
    'griefblade': ('47', -1, 'priests/krosis_griefblade.nif', 'WeaponSword', 'ember', '0.95,0.3,0.25'),
    'sealbreaker': ('48', 0, 'priests/hevnoraak_sealbreaker.nif', 'WeaponBack', 'violet', '0.45,1.0,0.45'),
    'nightcaller': ('49', 0, 'reapers/daedric.nif', 'WeaponBack', 'cyan', '0.5,0.42,1.0'),
    'arcanemaul': ('50', -1, 'priests/morokei_maul.nif', 'WeaponBack', 'cyan', '0.45,0.65,1.0'),
    'rapier': ('04_v2', 0, 'classweap/rapier.nif', 'WeaponSword', 'cyan', '1.0,1.0,1.0'),   # (Dec 18: white - the game tints its cracks the element's colour)   # (Dec 16: the Spellbound Rapier, #4)
    'dragonslayer': ('52', -1, 'slayer/dragonslayer.nif', 'WeaponBack', 'gold', '1.0,0.78,0.35'),   # (Dec 16, 13:46: his Dragon Slayer katana, #52; #51 the first)
    'wardshield': ('40', 0, 'tablet/wardshield.nif', 'SHIELD', 'gold', '1.0,0.8,0.4'),   # (Dec 16: the Dragonguard Ward-Shield, #40 - no grip: a shield)
}


def up4(img):
    """(Dec 16: the compact general-x4v3 - ten times quicker than x4plus on this CPU; tools/tabletnew.py's own did the first seven)"""
    import spandrel, torch, os
    m = spandrel.ModelLoader().load_from_file(os.environ.get('UP4_MODEL', '/home/claude/models/realesr-general-x4v3.pth')).model.eval()
    t = torch.from_numpy(img[..., ::-1].astype(np.float32) / 255.0).permute(2, 0, 1)[None]
    with torch.no_grad(): o = m(t)[0].permute(1, 2, 0).clamp(0, 1).numpy()
    return (o[..., ::-1] * 255).round().astype(np.uint8)


def up4s(c, strip=300):
    parts = []
    for a in range(0, c.shape[0], strip):
        b = min(c.shape[0], a + strip); a0, b0 = max(0, a - 8), min(c.shape[0], b + 8)
        parts.append(up4(c[a0:b0])[(a - a0) * 4:(a - a0) * 4 + (b - a) * 4])
    return np.concatenate(parts, 0)


def plain(im, t=20):
    f = im.astype(np.float32)
    bg = np.median(np.concatenate([f[:20].reshape(-1, 3), f[-20:].reshape(-1, 3)]), 0)
    m = (cv2.GaussianBlur(np.linalg.norm(f - bg, axis=2), (0, 0), 1.0) > t).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11)))
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    n_, lab, st, _ = cv2.connectedComponentsWithStats(m)
    return (lab == 1 + st[1:, 4].argmax()).astype(np.uint8)


DRAWN = set()   # (its picture draws the mist round the blade: the cut that leaves drawn smoke off, whatever it costs in area)


def bounds(nif):
    """its lit shapes' height (effects and particle systems left out)"""
    o = pathlib.Path('/tmp') / (nif.stem + '_bounds.obj')
    subprocess.run(['/home/claude/tools/nifobj', str(nif), str(o)], check=True)
    ys = [float(l.split()[2]) for l in open(o) if l.startswith('v ')]
    return min(ys), max(ys)


def settings(key, mc):
    """the outline's own reading: grip rows, its columns, the head above (outline pixels)"""
    H, Wd = mc.shape
    rows = np.where(mc.any(1))[0]; r0, r1 = rows.min(), rows.max()
    wd = mc.sum(1).astype(np.float32)
    sm = np.convolve(wd, np.ones(9) / 9, mode='same')
    # (the shaft's own width and line: the narrow quarter of the lower part, its middle column; the head or the guard: the last row, above
    # the pommel's tenth, that stands well wider than the shaft - counted only near the shaft's line, so a scythe's blade hanging beside it
    # stays the flat blade - the grip turned from just below it to the end, on the shaft's own columns)
    L_ = r1 - r0
    lowp = sm[r0 + int(0.4 * L_):r1 + 1]
    shaft = float(np.percentile(lowp[lowp > 0], 25)) if (lowp > 0).any() else 4.0
    cs_ = [np.mean(np.where(mc[r])[0]) for r in range(r0 + int(0.6 * L_), r1 + 1) if mc[r].any()]
    cc = float(np.median(cs_)) if cs_ else Wd / 2
    a_, b_ = int(max(0, cc - 3 * shaft)), int(min(Wd, cc + 3 * shaft + 1))
    smb = np.convolve(mc[:, a_:b_].sum(1).astype(np.float32), np.ones(9) / 9, mode='same')
    wide = np.where(smb[r0:r0 + int(0.9 * L_)] > max(2.2 * shaft, shaft + 12))[0]
    g0 = r0 + (int(wide.max()) + 3 if len(wide) else int(0.25 * L_))
    if g0 - r0 < 0.15 * L_: g0 = r0 + int(0.25 * L_)
    if key == 'rapier':   # (Dec 18, his new picture: a knuckle-guard loop beside the handle - the shaft read as the one run of the outline
        # through the handle's own middle in each row, never the loop beside it; the grip turned on that alone, the loop kept flat)
        runs = []
        for r in range(r0 + int(0.6 * L_), r1 + 1):
            row = mc[r].astype(bool); c0 = int(round(cc))
            if not row[c0]: continue
            a, b = c0, c0
            while a > 0 and row[a - 1]: a -= 1
            while b < Wd - 1 and row[b + 1]: b += 1
            runs.append(b - a + 1)
        shaft = float(np.percentile(runs, 25)) if runs else shaft
    gx = (int(max(0, cc - 1.7 * shaft - 6)), int(min(Wd, cc + 1.7 * shaft + 7)))
    if key == 'rapier': gx = (int(max(0, cc - 0.62 * shaft - 2)), int(min(Wd, cc + 0.62 * shaft + 3)))   # (the handle alone, not the loop)
    poly = [(0, int(g0)), (Wd, int(g0)), (Wd, 0), (0, 0)]
    return dict(grip=(int(g0), 0, int(r1)), grip_x=gx, bladepoly=poly)


# (Dec 16: "Shapes don't match pictures") outline clean-ups: the Grief Blade's red glow cut away from its edges (the glow is its effect, not its
# shape), the Ward-Shield's rim smoothed of the matte's chips; every outline kept to its one largest piece with its holes filled
MASKFIX = {'griefblade': ('lum_sym', 14), 'wardshield': ('hull', 30), 'dragonslayer': ('nofire', 0), 'mistblade': ('bg', 0), 'eclipse': ('bg', 0)}
# (Dec 16, 13:27: "Some of their models are missing parts/edges") a weapon drawn the same on both sides of its middle: its outline made whole
# from both halves (what one side lost, the other gives back), and the picture filled from the mirror where the outline grew
SYM = {'eclipse', 'mistblade', 'griefblade'}
# a blade whose edges the drawn fire ate into: its edges read row by row above the guard, their dips filled (a running maximum of its
# width) and both edges smoothed - one clean curve from guard to point (the Dragon Slayer's katana)
SMOOTHBLADE = {'dragonslayer'}
# (Dec 20, his pick "Keep circle, cleaner": the Dragon Slayer's tsuba "looks strange" - it is pierced openwork in his picture, a gold ring with
# the dragon coiled inside and the backdrop showing through, but the outline's holes were filled and those gaps painted solid) inside the ring's
# oval (centre x, y, radii in his picture's pixels) every gap that shows the backdrop - grey, or the backdrop's own shadow - is cut out again
OPENWORK = {'dragonslayer': (838, 346, 44, 53)}


def bgcut(im, thr=24.0, nored=False):
    """(tools/bgmask.py's way) the weapon is whatever differs from the picture's flat grey backdrop, row by row; nored: a red glow drawn
    round it is light, not the weapon - a texel that differs only by being red, not darker or lighter, is backdrop"""
    f = im.astype(np.float32); H = f.shape[0]
    side = np.concatenate([f[:, :12], f[:, -12:]], 1)
    rowbg = cv2.GaussianBlur(np.median(side, 1).reshape(H, 1, 3), (1, 0), 25).reshape(H, 1, 3)
    d = np.abs(f - rowbg).max(-1); sat = f.max(-1) - f.min(-1)
    if nored:
        lum = f @ np.array([0.11, 0.59, 0.30], np.float32); lbg = rowbg @ np.array([0.11, 0.59, 0.30], np.float32)
        redness = f[..., 2] - np.maximum(f[..., 0], f[..., 1])
        obj = (np.abs(lum - lbg) > thr * 1.2) | ((sat > 40) & (redness < 30) & (d > thr))
        obj &= ~((redness > 45) & (lum - lbg > -thr * 2.0) & (lum - lbg < thr * 2.5))   # (the halo: red, about as bright as the grey)
    else:
        obj = (d > thr) | ((sat > 40) & (np.abs(f - rowbg).sum(-1) > thr * 1.5))
    obj = cv2.morphologyEx(obj.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    obj = cv2.morphologyEx(obj, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
    return (cv2.GaussianBlur(obj.astype(np.float32), (0, 0), 1.2) > 0.5)


def fixmask(key, im, m):
    m = m.astype(np.uint8)
    kind, r = MASKFIX.get(key, (None, 0))
    if kind in ('bg', 'bg_nored'): m = bgcut(im, nored=kind == 'bg_nored').astype(np.uint8)
    f = im.astype(np.float32); H = f.shape[0]
    side = np.concatenate([f[:, :12], f[:, -12:]], 1)
    rowbg = cv2.GaussianBlur(np.median(side, 1).reshape(H, 1, 3), (1, 0), 25).reshape(H, 1, 3)
    if kind == 'hull':   # (the Ward-Shield: a kite shield's outline is convex - its true rim, no chips, no backdrop round it)
        # (the backdrop read from each side's own border: it darkens toward one side, and one row's colour for both took a band of it in)
        W_ = f.shape[1]; bgl = cv2.GaussianBlur(np.median(f[:, :12], 1).reshape(H, 1, 3), (1, 0), 25).reshape(H, 1, 3)
        bgr = cv2.GaussianBlur(np.median(f[:, -12:], 1).reshape(H, 1, 3), (1, 0), 25).reshape(H, 1, 3)
        wx = (np.arange(W_, dtype=np.float32) / (W_ - 1)).reshape(1, W_, 1); bg2 = bgl * (1 - wx) + bgr * wx
        m = (np.abs(f - bg2).max(-1) > r).astype(np.uint8)
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31)))
        m = cv2.morphologyEx(m, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
        n_, lab, st, _ = cv2.connectedComponentsWithStats(m); m = (lab == 1 + int(np.argmax(st[1:, 4]))).astype(np.uint8)
        hull = cv2.convexHull(cv2.findNonZero(m)); m = np.zeros_like(m); cv2.fillPoly(m, [hull], 1)
    if kind == 'nofire':   # (the Dragon Slayer: the golden fire drawn along its edge is light, the effect - only the steel is the blade;
        # the gold guard, fittings and cap keep their gold - the fire is only taken off the blade, left of the guard)
        m = bgcut(im).astype(np.uint8)
        hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV).astype(np.float32)
        fire = (hsv[..., 0] > 8) & (hsv[..., 0] < 38) & (hsv[..., 1] > 90) & (hsv[..., 2] > 120)
        cols = np.where(m.any(0))[0]; guardx = cols[0] + int(0.6 * (cols[-1] - cols[0]))
        fire[:, guardx:] = False
        m = (m.astype(bool) & ~fire).astype(np.uint8)
        m = cv2.morphologyEx(m, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
    if kind == 'bg_close':   # (the Ward-Shield: its rim's shadows and studs left out - one clean heater outline)
        m = (np.abs(f - rowbg).max(-1) > 30).astype(np.uint8)
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (r, r)))
        m = cv2.morphologyEx(m, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
    if kind == 'lum_sym':   # (the Grief Blade: its red glow is light - only what is lighter or darker than the grey is the sword; the
        # blade's two edges then read row by row and made straight and even about its middle, as drawn)
        w3 = np.array([0.11, 0.59, 0.30], np.float32)
        m = (np.abs(f @ w3 - rowbg @ w3) > r).astype(np.uint8)
        m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11)))
        n_, lab, st, _ = cv2.connectedComponentsWithStats(m); m = (lab == 1 + int(np.argmax(st[1:, 4]))).astype(np.uint8)
        horiz = m.shape[1] > m.shape[0]
        mm = m.T.copy() if horiz else m.copy()   # (rows across the blade)
        cols = np.where(mm.any(1))[0]; L_ = np.array([np.where(mm[i])[0][[0, -1]] if mm[i].any() else (0, 0) for i in range(mm.shape[0])])
        wdt = L_[:, 1] - L_[:, 0]; ctr = (L_[:, 0] + L_[:, 1]) / 2
        # the blade: from its point to where the guard widens it past twice the blade's own middle width
        tipside = 0 if (wdt[cols[:40]].mean() < wdt[cols[-40:]].mean()) else 1
        order = cols if tipside == 0 else cols[::-1]
        bw = np.median(wdt[order[len(order) // 5: len(order) // 2]])
        g_ = next((j for j in range(len(order) // 3, len(order)) if wdt[order[j]] > bw * 2.0), len(order) * 2 // 3)
        blade = order[:g_ - 6]
        from scipy.ndimage import median_filter, uniform_filter1d
        hw = uniform_filter1d(median_filter(wdt[blade] / 2.0, 41), 15); cc = uniform_filter1d(median_filter(ctr[blade], 61), 31)
        for i, h_, c_ in zip(blade, hw, cc):
            mm[i] = 0; mm[i, int(max(0, c_ - h_)):int(c_ + h_) + 1] = 1
        m = mm.T.copy() if horiz else mm
    if kind == 'noglow':
        hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV).astype(np.float32)
        red = ((hsv[..., 0] < 12) | (hsv[..., 0] > 168)) & (hsv[..., 1] > 110) & (hsv[..., 2] > 70)
        inner = cv2.erode(m, np.ones((9, 9), np.uint8))   # (the red lines inside the blade stay: only the halo off its edge goes)
        m = (m.astype(bool) & ~(red & ~inner.astype(bool))).astype(np.uint8)
        m = cv2.morphologyEx(m, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1)))
    if kind == 'smooth':
        ke = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
        m = cv2.morphologyEx(cv2.morphologyEx(m, cv2.MORPH_OPEN, ke), cv2.MORPH_CLOSE, ke)
        m = (cv2.GaussianBlur(m.astype(np.float32), (0, 0), r * 0.8) > 0.5).astype(np.uint8)
    n_, lab, st, _ = cv2.connectedComponentsWithStats(m)
    if n_ > 1: m = (lab == 1 + int(np.argmax(st[1:, 4]))).astype(np.uint8)
    ff = m.copy(); h_, w_ = m.shape; msk = np.zeros((h_ + 2, w_ + 2), np.uint8); cv2.floodFill(ff, msk, (0, 0), 1)
    return (m | (1 - ff)).astype(bool)


def main(keys):
    from refcut import cut2
    for key in keys:
        n, k, model, prn, glow, emit = PICS[key]
        im = cv2.imread(str(ROOT / 'references' / 'eleven' / f'{n}.png'))
        m1 = cut2(im); m2 = plain(im, 20)
        m = m1 if (m1.sum() > 0.75 * m2.sum() or key in DRAWN) else m2
        if key == 'rapier': m = m2   # (Dec 18, his new picture on a flat grey: the matte lost the blade's dark face - the backdrop's own difference is exact)
        if key in MASKFIX: m = fixmask(key, im, m)
        if key in OPENWORK:
            cx_, cy_, rx_, ry_ = OPENWORK[key]
            f_ = im.astype(np.float32); H_, W_ = f_.shape[:2]
            side_ = np.concatenate([f_[:, :12], f_[:, -12:]], 1)
            lbg_ = cv2.GaussianBlur(np.median(side_, 1).reshape(H_, 1, 3), (1, 0), 25).reshape(H_, 1, 3).mean(-1)
            lum_ = f_.mean(-1); sat_ = f_.max(-1) - f_.min(-1)
            yy_, xx_ = np.mgrid[0:H_, 0:W_]
            ins_ = ((xx_ - cx_) / rx_) ** 2 + ((yy_ - cy_) / ry_) ** 2 < 1
            gap_ = cv2.morphologyEx(((sat_ < 24) & (lum_ > 30) & (lum_ < lbg_ + 18) & ins_).astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
            n_, lab_, st_, _ = cv2.connectedComponentsWithStats(gap_)
            gap_ = np.isin(lab_, [i for i in range(1, n_) if st_[i, 4] >= 18])
            gap_ = cv2.morphologyEx(gap_.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)).astype(bool)
            m = m & ~gap_
            print(key, 'openwork: cut', int(gap_.sum()), 'px of gaps in the tsuba')
        ys, xs = np.where(m); pad = 10
        y0, y1, x0, x1 = max(0, ys.min() - pad), min(im.shape[0], ys.max() + pad + 1), max(0, xs.min() - pad), min(im.shape[1], xs.max() + pad + 1)
        c, mc = np.rot90(im[y0:y1, x0:x1], k).copy(), np.rot90(m[y0:y1, x0:x1], k).copy()
        if key in SMOOTHBLADE:   # (Dec 16, 14:20, the Dragon Slayer: "Blade still not clean, Fire looks wrong, Model shape off, Runes need to
            # glow") a katana's blade is one clean curve: its back (the spine, clean of the drawn fire) read row by row and fitted, the blade a
            # handle's most of a handle's width wide down its whole length, narrowing a little toward the point and swept to it in a kissaki - none of the
            # drawn fire in the outline (the fire is the game's effect now)
            mcb = mc.astype(bool); rows = np.where(mcb.any(1))[0]
            L_ = np.array([np.where(mcb[i])[0][[0, -1]] if mcb[i].any() else (0, 0) for i in range(mc.shape[0])]).astype(np.float32)
            wd = L_[:, 1] - L_[:, 0]; top = rows[0]
            bw = np.median(wd[top + 40: top + (rows[-1] - top) // 2])
            gy = next(i for i in range(top + 40, rows[-1]) if wd[i] > bw * 2.2)   # (the guard)
            gr = [i for i in range(gy, rows[-1]) if wd[i] < bw * 2.0]   # (the handle below it)
            handle = float(np.median(wd[gr[len(gr) // 4: 3 * len(gr) // 4]]))
            hsv1 = cv2.cvtColor(c, cv2.COLOR_BGR2HSV).astype(np.float32)
            nbg = (hsv1[..., 1] > 25) | (np.abs(hsv1[..., 2] - np.median(hsv1[..., 2][:, :6])) > 14)
            bl = np.arange(top, gy - 2)
            ext = np.array([np.where(nbg[i])[0][[0, -1]] if nbg[i].any() else (np.nan, np.nan) for i in bl], np.float32)
            fire1 = (hsv1[..., 0] > 6) & (hsv1[..., 0] < 40) & (hsv1[..., 1] > 90) & (hsv1[..., 2] > 150)
            lf = np.nanmean([fire1[i, int(e0):int(e0) + 6].mean() for i, (e0, e1) in zip(bl, ext) if e0 == e0])
            rf = np.nanmean([fire1[i, max(0, int(e1) - 5):int(e1) + 1].mean() for i, (e0, e1) in zip(bl, ext) if e1 == e1])
            sp_side = 1 if lf >= rf else 0   # (the spine: the side the fire is not drawn along)
            sp = ext[:, sp_side]; ok = ~np.isnan(sp); yy = bl.astype(np.float64)
            fit = ok & (yy > top + 0.06 * (gy - top))
            for _ in range(3):   # (a smooth curve, its stray rows - the fire's licks over the spine - thrown out)
                pc = np.polyfit(yy[fit], sp[fit], 3); res = np.abs(np.polyval(pc, yy) - sp)
                fit = fit & (res < max(1.5, 2.5 * np.median(res[fit])))
            spine = np.polyval(pc, yy)
            W0 = 0.78 * handle; Lb = gy - top; Lk = 2.2 * W0
            sgn = -1 if sp_side == 1 else 1   # (from the spine toward the edge)
            for j, i in enumerate(bl):
                d = i - top; Wd = W0 * (0.86 + 0.14 * d / Lb)
                if d < Lk: Wd *= np.sqrt(max(d, 0.0) / Lk) * 0.97 + 0.03
                a_, b_ = sorted((spine[j], spine[j] + sgn * Wd))
                mc[i] = 0; mc[i, int(round(a_)):int(round(b_)) + 1] = 1
            KAT = dict(top=int(top), gy=int(gy), spine=spine, W0=W0, Lb=Lb, Lk=Lk, sgn=sgn)
            print(key, 'katana: guard row', gy, 'handle', round(handle, 1), 'blade', round(W0, 1), 'wide, spine on the', 'right' if sp_side else 'left')
        if key in SYM:
            mcb = mc.astype(bool); rows = np.where(mcb.any(1))[0]
            ax = float(np.median([(np.where(mcb[i])[0][0] + np.where(mcb[i])[0][-1]) / 2 for i in rows]))
            xs_ = np.arange(mc.shape[1]); mir = np.clip(np.round(2 * ax - xs_).astype(int), 0, mc.shape[1] - 1)
            grown = mcb[:, mir] & ~mcb
            c[grown] = c[:, mir][grown]; mc = (mcb | grown).astype(np.uint8)
            mc = cv2.morphologyEx(mc, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
            print(key, 'made whole from its mirror:', int(grown.sum()), 'px')
        (ROOT / 'build' / key).mkdir(parents=True, exist_ok=True); (ROOT / 'references' / key).mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(ROOT / 'references' / key / 'outline.png'), mc * 255)
        if not (ROOT / 'build' / key / 'up4.png').exists() or '--up' in sys.argv:
            cv2.imwrite(str(ROOT / 'build' / key / 'up4.png'), up4s(c))
        if key in SMOOTHBLADE and '--up' in sys.argv:   # (Dec 16, 14:20: "Blade still not clean") the steel itself made new: dark polished
            # katana steel - a brushed grain down its length, a pale tempered edge with its wavy hamon line, the ridge line catching the light
            # - and only the picture's gold runes down its middle kept on it (they glow in the game); none of the drawn fire left on it
            u4 = cv2.imread(str(ROOT / 'build' / key / 'up4.png')).astype(np.float32); H4, W4 = u4.shape[:2]
            hsv4 = cv2.cvtColor(u4.astype(np.uint8), cv2.COLOR_BGR2HSV).astype(np.float32)
            rng = np.random.default_rng(52)
            grain = cv2.GaussianBlur(rng.normal(0, 1, (H4, W4)).astype(np.float32), (0, 0), sigmaX=1.2, sigmaY=40.0); grain /= grain.std() + 1e-6
            wave = cv2.GaussianBlur(rng.normal(0, 1, (H4, 1)).astype(np.float32), (0, 0), 30)[:, 0]; wave = wave / (np.abs(wave).max() + 1e-6)
            top4, gy4 = KAT['top'] * 4, (KAT['gy'] - 2) * 4
            RUNE = ((hsv4[..., 0] > 6) & (hsv4[..., 0] < 40) & (hsv4[..., 1] > 60) & (hsv4[..., 2] > 150)).astype(np.uint8)
            RUNE = cv2.morphologyEx(RUNE, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)).astype(bool)   # (each glyph whole)
            yy1 = np.arange(KAT['top'], KAT['gy'] - 2)
            n_r = 0
            for i in range(top4, gy4):
                y1 = i / 4.0; sp_ = np.interp(y1, yy1, KAT['spine']) * 4 + 1.5
                d = y1 - KAT['top']; Wd = KAT['W0'] * (0.86 + 0.14 * d / KAT['Lb'])
                if d < KAT['Lk']: Wd *= np.sqrt(max(d, 0.0) / KAT['Lk']) * 0.97 + 0.03
                Wd *= 4; xs_ = np.arange(W4); u = (xs_ - sp_) * KAT['sgn'] / max(Wd, 1.0)   # (0 the spine, 1 the edge)
                inb = (u >= -0.3) & (u <= 1.3)
                if not inb.any(): continue
                ham = 0.68 + 0.07 * wave[i] + 0.025 * np.sin(i / 23.0)   # (the hamon: where the tempered edge begins)
                edge = np.clip((u - ham) / 0.06, 0, 1)
                base = 0.115 + 0.05 * (1 - u) * 0.4 + 0.10 * edge + 0.06 * np.exp(-((u - 0.28) / 0.035) ** 2)   # (dark body, pale edge, the ridge line)
                base = base + 0.006 * grain[i] * (1 + edge)
                tone = np.array([1.06, 1.0, 0.94], np.float32)   # (BGR: a cold blue-black steel)
                steel = np.clip(base[:, None] * tone[None, :] * 255, 0, 255)
                rune = RUNE[i] & (u > 0.04) & (u < 0.72) & (d > KAT['Lk'])
                ra = cv2.GaussianBlur(rune.astype(np.float32)[None], (0, 0), 0.8)[0] if rune.any() else np.zeros(W4, np.float32)
                ra = np.clip(ra * 1.6, 0, 1)
                row = steel * (1 - ra[:, None]) + u4[i] * ra[:, None]
                u4[i, inb] = row[inb]; n_r += int(rune.sum())
            cv2.imwrite(str(ROOT / 'build' / key / 'up4.png'), np.clip(u4, 0, 255).astype(np.uint8))
            print(key, 'blade steel made new; rune texels kept:', n_r)
        lo, hi = bounds(MESH / model)
        st = settings(key, mc)
        cfg = dict(wrap_lin=True, length=round(hi - lo, 1), foot=round(lo, 1), tex_full=True, skulls=[], body=1.8, blade=0.8, metal=None, glass=None,
                   black=True, rot=0, src=f'build/{key}/up4.png', src_crop=(0, 0), src_scale=2.0, mask=f'references/{key}/outline.png',
                   relief=0.35, smooth=1.0, sdf_blur=1.2, geo_relief=0.4, keep_frac=0.002, mask_erode=1, **st,
                   _model=model, _prn=prn, _glow=glow, _emit=emit)
        if prn == 'SHIELD':   # (a shield: no handle to turn, the whole face its plate)
            cfg.pop('grip', None); cfg.pop('grip_x', None); cfg['bladepoly'] = [[0, mc.shape[0]], [mc.shape[1], mc.shape[0]], [mc.shape[1], 0], [0, 0]]; cfg['blade'] = cfg['body']; cfg['geo_relief'] = 0.25; cfg['step'] = 6   # (no knife edge: a plate as thick at its rim as its middle)
        (ROOT / 'build' / key / 'auto.json').write_text(json.dumps(cfg))
        print(key, '#' + n, 'crop', c.shape[1], 'x', c.shape[0], 'grip', st['grip'], st['grip_x'], 'length', cfg['length'], 'foot', cfg['foot'])


if __name__ == '__main__':
    main([a for a in sys.argv[1:] if not a.startswith('--')] or list(PICS))
