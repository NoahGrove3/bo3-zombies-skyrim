"""(Dec 24) each of the last 25 weapons cut out of its 4K sheet (references/remake/views, tools/remakesheets.py), point to the left -> build/remake/<key>/front.png; the eleven whose sheets the image
service refused are his own pictures (references/<key>, upscaled), their drawn light taken down. python3 tools/remakecut.py [key ..]"""
import sys, numpy as np, cv2, pathlib, remakesheets as S
R = S.R; OUT = R / 'build/remake'
OWN = ('mistblade', 'arcanemaul', 'soulrender', 'keyhammer', 'whisperedge', 'pistonlance', 'fallenstar', 'bound', 'griefblade', 'nightcaller', 'bonereaper')
def comp(U, cx, cy, thr=30):
    bg = np.median(np.concatenate([U[:12].reshape(-1, 3), U[-12:].reshape(-1, 3)]), 0); d = np.abs(cv2.GaussianBlur(U.astype(np.float32), (0, 0), 1.5) - bg).sum(2); m = cv2.morphologyEx((d > thr).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)); n, l, st, ce = cv2.connectedComponentsWithStats(m, 8)
    a = [(np.hypot(st[i, 0] + st[i, 2] / 2 - cx, st[i, 1] + st[i, 3] / 2 - cy) / np.sqrt(st[i, 4]), i) for i in range(1, n) if st[i, 4] > 60000]; i = min(a)[1]; return st[i, :4], l == i, bg
def cut(key):
    (OUT / key).mkdir(parents=True, exist_ok=True); sh = next((s for s, L in S.sheets().items() if any(q[0] == key for q in L)), None); q = next(q for q in S.sheets()[sh] if q[0] == key)
    if key in OWN:
        im, m = S.cut(key); f = 3600 / im.shape[0]; im, m = (cv2.resize(x, None, fx=f, fy=f, interpolation=cv2.INTER_CUBIC if f > 1 else cv2.INTER_AREA) for x in (im, m)); im = cv2.rotate(im, cv2.ROTATE_90_COUNTERCLOCKWISE); m = cv2.rotate(m, cv2.ROTATE_90_COUNTERCLOCKWISE); m = cv2.GaussianBlur(m, (0, 0), 2) > 127; o = np.full((im.shape[0] + 80, im.shape[1] + 80, 3), 128, np.uint8); I = o[40:-40, 40:-40]; I[m] = im[m]
    else:
        U = cv2.imread(str(R / f'references/remake/views/{sh}.png')); (x, y, w, h), m, bg = comp(U, q[2], q[3]); p = 40; m = cv2.dilate(m.astype(np.uint8), np.ones((15, 15), np.uint8)) > 0; U = np.where(m[..., None], U, bg).astype(np.uint8); U = cv2.copyMakeBorder(U, p, p, p, p, cv2.BORDER_CONSTANT, value=[float(v) for v in bg]); o = U[y:y + h + 2 * p, x:x + w + 2 * p]
        if q[4] == 'R': o = cv2.rotate(o, cv2.ROTATE_180)
        if q[4] == 'U': o = cv2.rotate(o, cv2.ROTATE_90_COUNTERCLOCKWISE)
    cv2.imwrite(str(OUT / key / 'front.png'), o); print(key, o.shape); return o
def ruler(key, W=1900):
    o = cv2.imread(str(OUT / key / 'front.png')); f = W / o.shape[1]; o = cv2.resize(o, None, fx=f, fy=f, interpolation=cv2.INTER_AREA); a, b = 40 * f, W - 40 * f
    for i in range(51): x = int(a + (b - a) * i / 50); cv2.line(o, (x, 0), (x, 14 if i % 5 else 30), (0, 255, 255), 1); (cv2.putText(o, f'{i / 50:.1f}', (x + 2, 28), 0, .45, (0, 255, 255), 1) if i % 5 == 0 else None)
    cv2.putText(o, key, (900, 28), 0, .6, (255, 255, 255), 1); return o
if __name__ == '__main__':
    for k in sys.argv[1:]: cut(k)
