"""the eleven weapons made straight from his own pictures: their shape told by the depth (the drawn halos have none), its line by the colours. /tmp/im/seg_<key>.npz from tools/remakeseg.py
python3 tools/remakemask.py -> build/remake/<key>/front.png (point left, 3700 long), mask.png"""
import sys, numpy as np, cv2; sys.path.insert(0, '/tmp/im')
from scipy.ndimage import map_coordinates
import pathlib; R = pathlib.Path(__file__).resolve().parent.parent
el = lambda n: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n)); g = lambda a, s: cv2.GaussianBlur(a.astype(np.float32), (0, 0), s)
raw = lambda k: cv2.imread(str(R / f'build/{k}/' / ('up4_clean.png' if k == 'mistblade' else 'up4_orig.png' if k == 'pistonlance' else 'up4.png')))
SYM = ()
def go(k):
    z = np.load(f'/tmp/im/seg_{k}.npz'); d, D = z['d'].astype(np.float32), z['D'].astype(np.float32); im = raw(k); h, w = d.shape; s = cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA)
    top = lambda m: (lambda n, l, st, c: l == 1 + np.argmax(st[1:, 4]))(*cv2.connectedComponentsWithStats(m.astype(np.uint8), 8))
    halo = k in ('arcanemaul', 'griefblade', 'nightcaller'); m0 = top((D > .30) | (D > g(D, 40) + .10)); a = cv2.erode(m0.astype(np.uint8), el(9)) > 0; wi = g(a, 30); inn = g(np.where(a, D, 0), 30) / np.maximum(wi, 1e-4); b = cv2.dilate(m0.astype(np.uint8), el(15)) == 0; wo = g(b, 30); out = g(np.where(b, D, 0), 30) / np.maximum(wo, 1e-4)
    MD = top((D > .52 * inn + .48 * out) & (wi > .002)) ; lab = np.full((h, w), cv2.GC_PR_FGD, np.uint8); r = 7 if halo else 11
    lab[~MD] = cv2.GC_PR_BGD; lab[cv2.dilate(MD.astype(np.uint8), el(r)) == 0] = cv2.GC_BGD; lab[cv2.erode(MD.astype(np.uint8), el(r)) > 0] = cv2.GC_FGD
    hole = cv2.morphologyEx((d < (9 if k != 'bonereaper' else 12)).astype(np.uint8), cv2.MORPH_OPEN, el(3)); n, l, st, _ = cv2.connectedComponentsWithStats(hole, 4)
    for i in range(1, n):
        q = l == i
        if st[i, 4] > 90 and MD[q].mean() > .3 and (D[q].mean() < inn[q].mean() - .07 or st[i, 4] > 500): lab[q] = cv2.GC_BGD
    if halo: M = MD.copy(); M[lab == cv2.GC_BGD] = False
    else:
        c = (d > 13); M = np.where(lab == cv2.GC_FGD, True, np.where(lab == cv2.GC_BGD, False, cv2.morphologyEx(c.astype(np.uint8), cv2.MORPH_CLOSE, el(5)) > 0))
    M = top(M); n, l, st, _ = cv2.connectedComponentsWithStats((~M).astype(np.uint8), 4)
    for i in range(1, n):
        if st[i, 4] < 60: M[l == i] = True
    if k == 'nightcaller': M &= cv2.dilate(cv2.morphologyEx((d > 12).astype(np.uint8), cv2.MORPH_CLOSE, el(9)), el(3)) > 0; n, l, st, _ = cv2.connectedComponentsWithStats((~M).astype(np.uint8), 4); M |= np.isin(l, [i for i in range(1, n) if st[i, 4] < 700])
    if k == 'arcanemaul':                                     # (its two ends are one shape: where the drawn light swallowed one, the other tells it)
        q = M[:int(.19 * h)]; x = np.nonzero(M[int(.4 * h):int(.6 * h)].any(0))[0]; c = x[0] + x[-1]; xx = np.clip(c - np.arange(w), 0, w - 1); M[:int(.19 * h)] = q & (cv2.dilate(q[:, xx].astype(np.uint8), el(5)) > 0)
    if k == 'griefblade': M = cv2.erode(M.astype(np.uint8), el(5)) > 0
    if k == 'pistonlance': lb = cv2.cvtColor(s, cv2.COLOR_BGR2LAB).astype(int); v = (lb[..., 2] < 138) & (np.abs(np.arange(w)[None] - w * .5) > w * .33) & (np.abs(np.arange(h)[:, None] / h - .315) < .03); M &= ~(cv2.dilate(cv2.morphologyEx(v.astype(np.uint8), cv2.MORPH_OPEN, el(5)), el(5)) > 0); r0, r1 = int(.285 * h), int(.345 * h); x = np.nonzero(M[r0:r1].any(0))[0]; c = x[0] + x[-1]; M[r0:r1] |= M[r0:r1][:, np.clip(c - np.arange(w), 0, w - 1)]
    M = cv2.morphologyEx(M.astype(np.uint8), cv2.MORPH_OPEN, el(3)); M = top(M)
    H, W = im.shape[:2]; f = 3700 / H; o = cv2.resize(im, None, fx=f, fy=f, interpolation=cv2.INTER_AREA if f < 1 else cv2.INTER_CUBIC); m = cv2.resize(g(M, 1.0), o.shape[1::-1], interpolation=cv2.INTER_CUBIC); m = g(m, 1.5) > .5
    if k == 'griefblade': dd = cv2.distanceTransform((m > 0).astype(np.uint8), cv2.DIST_L2, 5); rd = (o[..., 2].astype(int) > 1.35 * o[..., 1] + 6) & (dd < 34); L = o.mean(2) * .62; o = np.where(rd[..., None], np.dstack([L * .95, L * .93, L * 1.08]), o).astype(np.uint8)          # (the red light painted on its rim: its own iron again)
    o, m = cv2.copyMakeBorder(o, 40, 40, 40, 40, cv2.BORDER_REPLICATE), cv2.copyMakeBorder(m.astype(np.uint8) * 255, 40, 40, 40, 40, cv2.BORDER_CONSTANT); o, m = cv2.rotate(o, 2), cv2.rotate(m, 2); w_ = R / 'build/remake' / k; w_.mkdir(exist_ok=True); cv2.imwrite(str(w_ / 'front.png'), o); cv2.imwrite(str(w_ / 'mask.png'), m)
    v = np.where(m[..., None] > 0, o, (200, 90, 200)).astype(np.uint8); f = 1700 / v.shape[1]; print(k, o.shape); return cv2.resize(v, None, fx=f, fy=f, interpolation=cv2.INTER_AREA)
K = 'mistblade arcanemaul soulrender keyhammer whisperedge pistonlance fallenstar bound griefblade nightcaller bonereaper'.split()
if __name__ == '__main__':
    ks = sys.argv[1:] or K; v = [go(k) for k in ks]; n = 0
    for i in range(0, len(v), 4): cv2.imwrite(f'/tmp/im/mk{n}.jpg', np.vstack(v[i:i + 4]), [1, 85]); n += 1
