"""a head close-up made from a body sheet's own small head (4x here, Real-ESRGAN) with the farmer's skin laid on it (the same skull, pixel for pixel): python3 tools/enemyhead.py guard"""
import sys, cv2, numpy as np
from refbuild import up4s
from enemy import ROOT
R = ROOT / 'references/enemies'
for who in sys.argv[1:]:
    b = cv2.imread(str(R / f'{who}_sheet.jpg')); f = cv2.imread(str(R / 'risen_head.jpg')); fb = cv2.imread(str(R / 'risen_sheet.jpg')); H, Wd = f.shape[:2]; w3 = Wd / 3; k = 3328 / 154.; q = 3328 / 36.; out = []
    for j, dy in ((0, 0), (1, 0), (2, .6 - 6)):
        cx, cy = (j + .5) * w3 + dy * k, 1664 - 59.5 * k; w, h = w3 / q * k, H / q * k; crop = lambda im: im[:int(cy + h / 2) + 14, int(cx - w / 2) - 14:int(cx + w / 2) + 14]
        def big(im, up):
            c = crop(im); c = up4s(c, 180) if up else cv2.resize(c, None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC); x0, y0 = int(cx - w / 2) - 14, 0; u, v = np.meshgrid(np.arange(int(round(w3))), np.arange(H)); return cv2.remap(c, ((u / q * k + cx - w / 2 - x0 + .5) * 4 - .5).astype('f4'), ((v / q * k + cy - h / 2 + .5) * 4 - .5).astype('f4'), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).astype('f4')
        g = big(b, True); m = f[:, int(round(j * w3)):int(round(j * w3)) + g.shape[1]].astype('f4'); ml = m.mean(2)
        fine = ml / np.maximum(cv2.GaussianBlur(ml, (0, 0), 7), 12); hair = np.clip((66 - cv2.GaussianBlur(ml, (0, 0), 5)) / 26, 0, 1); d = 1 + np.clip(fine - 1, -.42, .42) * (1 - .8 * hair) * 1.0; u, v = np.meshgrid(np.arange(g.shape[1]), np.arange(H)); no = ((v < 690) | (np.abs(u - 832) > 405)) & (v < 2150) if j == 0 else v < 2190 if j == 1 else ((u < 1110) & (v < 2150)) | (v < 640); no = cv2.GaussianBlur(no.astype('f4'), (0, 0), 40); d = 1 + (d - 1) * (1 - no); col = g * d[..., None]; col = col + .5 * (col - cv2.GaussianBlur(col, (0, 0), 1.2)); out.append(np.clip(col, 0, 255).astype(np.uint8)[:, :int(round((j + 1) * w3)) - int(round(j * w3))])
    o = np.hstack(out); o = cv2.copyMakeBorder(o, 0, 0, 0, max(0, Wd - o.shape[1]), cv2.BORDER_REPLICATE)[:, :Wd]; cv2.imwrite(str(R / f'{who}_head.jpg'), o, [1, 95]); print(who, o.shape)
