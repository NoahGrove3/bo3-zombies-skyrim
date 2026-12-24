"""(Dec 24, 10:51: "Don't forget to get done Alduin's bane, the tablet weapons and dragon priest weapons") his pictures laid two or three to a sheet, point left, on plain grey: each sheet is one 4K
redraw of the same designs (references/remake/ask/s<n>.jpg -> references/remake/views/s<n>.png). where(): each weapon's place on its sheet, for tools/remake.py."""
import numpy as np, cv2, pathlib
R = pathlib.Path(__file__).resolve().parent.parent; W, H = 3840, 2160
# sheet: (weapon, length, middle x, middle y, points: 'L' left, 'R' right, 'U' up)
def row(*k):
    r = {q: ratio(q) for q in k}; L = min(3640, (H - 40 * (len(k) + 1)) / sum(r.values())); y = (H - sum(r[q] * L for q in k)) / (len(k) + 1); g, o = y, []
    for q in k: o.append((q, L, W / 2, y + r[q] * L / 2, 'L')); y += r[q] * L + g
    return o
def lock(a, b): L = min(2 * (H - 60) / (max(ratio(a), ratio(b)) * 3 + .0), 2350); wa, wb = ratio(a) * L, ratio(b) * L; return [(a, L, 60 + L / 2, 30 + wa / 2, 'L'), (b, L, W - 60 - L / 2, H - 30 - wb / 2, 'R')]
def ratio(k): m = mask(k); ys, xs = np.nonzero(m); return (np.ptp(xs) + 1) / (np.ptp(ys) + 1)
def mask(k):
    if k == 'bane': m = cv2.imread(str(R / 'references/bane/outline.png'), 0) > 127; ys, xs = np.nonzero(m); return m[ys.min():ys.max() + 1, xs.min():xs.max() + 1] if np.ptp(ys) > np.ptp(xs) else m
    return cv2.imread(str(R / f'references/{k}/outline.png'), 0) > 127
def sheets():   # (the Gravebell isn't here: Dec 16, 14:03 he wanted its old model back, not the picture's)
    return dict(s1=row('bane', 'lanternwick', 'eclipse'), s2=row('soulrender', 'keyhammer'), s3=row('whisperedge', 'pistonlance', 'fallenstar'), s4=row('bound', 'griefblade'), s5=row('riverstone', 'windcutter', 'giantclub'), s6=row('fetish', 'sacrifice'), s7=row('mistblade', 'arcanemaul'), s8=row('glacier', 'stormblade'), s10=lock('fushammer', 'sealbreaker'), s11=lock('nightcaller', 'bonereaper'), s12=[('wyrmtooth', 2300, 1200, 1080, 'L'), ('wardshield', 1980, 3100, 1080, 'U')])
def cut(k):
    if k == 'bane': im = cv2.imread(str(R / 'references/bane/bane_eleven.png')); m = cv2.imread(str(R / 'references/bane/outline.png'), 0)
    else: im = cv2.imread(str(R / f'build/{k}/up4.png')); m = cv2.resize(cv2.imread(str(R / f'references/{k}/outline.png'), 0), im.shape[1::-1], interpolation=cv2.INTER_LINEAR)
    if m.shape != im.shape[:2]: m = cv2.resize(m, im.shape[1::-1])
    ys, xs = np.nonzero(m > 127); q = 0; return im[ys.min():ys.max() + 1, xs.min():xs.max() + 1], m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
def main():
    for s, L in sheets().items():
        o = np.full((H, W, 3), 128, np.uint8)
        for k, ln, cx, cy, way in L:
            im, m = cut(k); f = ln / im.shape[0]; sz = (max(2, round(im.shape[1] * f)), round(ln)); im, m = (cv2.resize(x, sz, interpolation=cv2.INTER_AREA if f < 1 else cv2.INTER_CUBIC) for x in (im, m)); m = cv2.dilate(m, np.ones((3, 3), np.uint8))
            if way != 'U': c = cv2.ROTATE_90_COUNTERCLOCKWISE if way == 'L' else cv2.ROTATE_90_CLOCKWISE; im, m = cv2.rotate(im, c), cv2.rotate(m, c)
            h, w = m.shape; x, y = round(cx - w / 2), round(cy - h / 2); a = (m / 255.)[..., None]; o[y:y + h, x:x + w] = (im * a + o[y:y + h, x:x + w] * (1 - a)).astype(np.uint8); print(s, k, w, h, x, y)
        cv2.imwrite(str(R / f'references/remake/ask/{s.replace('s', 't') if s in ('s2', 's3', 's4', 's5', 's6', 's7', 's8') else s}.jpg'), cv2.resize(o, (2560, 1440), interpolation=cv2.INTER_AREA), [1, 90])
if __name__ == '__main__': main()
