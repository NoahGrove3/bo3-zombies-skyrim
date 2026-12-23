"""magebracer.py - the Battle-mage's bracers drawn clean (Dec 22, his game: in first person the picture's own steel, wrapped round the arm, was a smear, and its glow fat white streaks). The approved
picture's design - a pointed steel plate over the forearm on a leather wrap, riveted, a raised spine, his eight-pointed star, runes down both sides - engraved at the sheet's full sharpness.
Run by tools/magearmour.py bake, over the sheet it has just painted."""
import cv2, numpy as np
X0, X1, Y0, Y1 = 0, 1312, 554, 1514; SS = 2
RUNES = {  # (strokes on a 2 x 4 grid)
 'f': [(0,0,0,4),(0,0,2,-.8),(0,1.4,2,.6)], 'u': [(0,4,0,0),(0,0,2,1.2),(2,1.2,2,4)], 'th': [(0,0,0,4),(0,1,1.7,2),(1.7,2,0,3)], 'a': [(0,0,0,4),(0,0,1.7,1.1),(0,1.3,1.7,2.4)], 'r': [(0,0,0,4),(0,0,1.7,1),(1.7,1,0,2),(0,2,1.8,4)],
 'k': [(1.8,.6,0,2),(0,2,1.8,3.4)], 'h': [(0,0,0,4),(2,0,2,4),(0,1.4,2,2.6)], 'n': [(1,0,1,4),(0,1.4,2,2.6)], 'j': [(1.2,0,0,1.2),(0,1.2,1.2,2.2),(.8,1.8,2,2.8),(2,2.8,.8,4)], 's': [(2,0,0,1.4),(0,1.4,2,2.6),(2,2.6,0,4)], 't': [(1,0,1,4),(1,0,-.1,1.3),(1,0,2.1,1.3)],
 'm': [(0,0,0,4),(2,0,2,4),(0,0,2,1.6),(2,0,0,1.6)], 'o': [(1,0,0,1.3),(1,0,2,1.3),(0,1.3,2,4),(2,1.3,0,4)], 'd': [(0,0,0,4),(2,0,2,4),(0,0,2,4),(2,0,0,4)], 'l': [(0,0,0,4),(0,0,1.7,1.2)]}
def noise(h, w, s, sd):
    r = np.random.default_rng(sd).normal(0, 1, (h // s + 3, w // s + 3)).astype(np.float32); a = cv2.resize(r, (w, h), interpolation=cv2.INTER_CUBIC); return a / a.std()
def run(W):
    c = cv2.imread(str(W / 'gauntlets_d.png'), -1); nm = cv2.imread(str(W / 'gauntlets_n.png')); rn, ed = [cv2.imread(str(W / f'gauntlets_{k}.png'), 0) for k in ('rune', 'edge')]
    w, h = (X1 - X0) * SS, (Y1 - Y0) * SS; cx = 655 - X0; P = lambda *q: np.array([[(x - X0) * SS, (y - Y0) * SS] for x, y in q], np.int32); half = [(0, 562), (150, 572), (312, 646), (330, 800), (322, 1010), (330, 1230), (350, 1452), (170, 1486), (0, 1462)]
    poly = lambda k: P(*[(655 + x * k, 1022 + (y - 1022) * (1 - (1 - k) * .75)) for x, y in half], *[(655 - x * k, 1022 + (y - 1022) * (1 - (1 - k) * .75)) for x, y in half[::-1]])
    def fill(p): m = np.zeros((h, w), np.uint8); cv2.fillPoly(m, [p], 255, cv2.LINE_AA); return m.astype(np.float32) / 255
    def line(segs, t): m = np.zeros((h, w), np.uint8); [cv2.line(m, tuple(P((a, b))[0]), tuple(P((d, e))[0]), 255, max(1, int(t * SS)), cv2.LINE_AA) for a, b, d, e in segs]; return m.astype(np.float32) / 255
    outer, inner, field = fill(poly(1.)), fill(poly(.93)), fill(poly(.86)); dist = cv2.distanceTransform((outer > .5).astype(np.uint8), cv2.DIST_L2, 5) / SS
    # --- the leather wrap under it: dark, fine-grained, four straps with stitched edges
    g = .5 * noise(h, w, 3, 1) + .7 * noise(h, w, 9, 2) + .8 * noise(h, w, 60, 3); col = np.array([24, 29, 37.])[None, None] * (1 + .13 * g[..., None]); H = .10 * g; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32) / SS
    for y in (150, 400, 650, 860):
        d = np.abs(yy + 34 * np.cos((xx - cx) / 655 * np.pi) - y); s = np.clip((44 - d) / 1.5, 0, 1); col = col * (1 - s[..., None]) + np.array([26, 35, 47.]) * (1 + .15 * g[..., None]) * s[..., None]; H += 2.2 * np.clip((44 - d) / 7, 0, 1); st = np.clip((1.6 - np.abs(d - 36)) / 1., 0, 1) * (np.sin(xx * .55) > -.2); col = col + st[..., None] * np.array([34, 48, 62.]) * .9; H -= .7 * st; col *= (1 - .55 * np.exp(-((d - 47) / 3.) ** 2))[..., None]
    sh = np.clip(cv2.GaussianBlur(cv2.dilate(outer, np.ones((9, 9))), (0, 0), 13) - outer, 0, 1); col *= (1 - .75 * sh)[..., None]
    # --- the plate: dark brushed steel, worn bright where hands and sleeves rub
    b = cv2.GaussianBlur(np.random.default_rng(5).normal(0, 1, (h, w)).astype(np.float32), (0, 0), sigmaX=.8, sigmaY=26); b /= b.std(); wear = np.clip(noise(h, w, 90, 6) * .5 + noise(h, w, 34, 7) * .35, -1, 1.4); steel = np.array([92, 88, 84.])[None, None] * (1 + .085 * b + .16 * wear + .04 * noise(h, w, 4, 8))[..., None]
    pits = np.clip(noise(h, w, 11, 9) - 1.9, 0, 1); steel *= (1 - .45 * pits)[..., None]; r_ = np.random.default_rng(12); sc = np.zeros((h, w), np.uint8)
    for _ in range(90): x, y, a, l = r_.uniform(330, 980), r_.uniform(600, 1440), r_.normal(1.4, .5), r_.uniform(12, 70); cv2.line(sc, tuple(P((x, y))[0]), tuple(P((x + l * np.cos(a), y + l * np.sin(a)))[0]), int(r_.uniform(40, 170)), 1, cv2.LINE_AA)
    sc = sc.astype(np.float32) / 255; steel *= (1 + .5 * sc)[..., None]
    o = outer[..., None]; col = col * (1 - o) + steel * o; Hp = 9 * np.clip(dist / 7, 0, 1) ** .6 - .35 * sc - 1. * pits
    rim = np.clip(outer - inner, 0, 1); groove = np.clip(fill(poly(.935)) - fill(poly(.918)), 0, 1); Hp += 3. * cv2.GaussianBlur(rim, (0, 0), 2.) - 3.2 * groove; col = col * (1 + .55 * rim * outer)[..., None] * (1 - .72 * groove)[..., None]
    # --- the spine down the middle, and two raised ridges between it and the runes
    ridge = 0
    for x, t, a in ((655, 15, 4.), (655 - 128, 6, 2.6), (655 + 128, 6, 2.6)): d = np.abs(xx + X0 - x); s = np.clip(1 - d / t, 0, 1) * np.clip((yy + Y0 - 850) / 14, 0, 1) * np.clip((1392 - yy - Y0) / 14, 0, 1); ridge = np.maximum(ridge, s); Hp += a * s ** .7; col *= (1 - .6 * np.exp(-((d - t - 1.5) / 2.) ** 2) * (s * 0 + (yy + Y0 > 850) * (yy + Y0 < 1392)) * outer)[..., None]
    col *= (1 + .5 * ridge)[..., None]
    # --- his star, eight points, in a ring
    sx, sy, R = 655, 730, 92; ring = np.clip(2.4 - np.abs(np.hypot(xx + X0 - sx, yy + Y0 - sy) - R - 12), 0, 1); star = np.zeros((h, w), np.float32); facet = np.zeros((h, w), np.float32)
    for k in range(8):
        a = k * np.pi / 4 - np.pi / 2; L = R if k % 2 == 0 else R * .62; tip = (sx + L * np.cos(a), sy + L * np.sin(a)); q = [(sx + 17 * np.cos(a + s), sy + 17 * np.sin(a + s)) for s in (-.55, .55)]; f1, f2 = fill(P((sx, sy), q[0], tip)), fill(P((sx, sy), q[1], tip)); star = np.maximum(star, np.maximum(f1, f2)); facet = np.maximum(facet, f1)
    Hp += 3.4 * star * (.6 + .4 * facet) - 2.4 * ring; col = col * (1 - .6 * ring[..., None]); col = col * (1 - star[..., None]) + np.array([92, 150, 188.]) * (.62 + .5 * facet[..., None]) * (1 + .05 * b[..., None]) * star[..., None]
    # --- the runes, cut in: a line of them down each side, old gold in the cuts
    seg = []; q = 11.5
    for sd in (-1, 1):
        for i, k in enumerate(('th', 'u', 'm', 'a', 'r', 'o', 's', 'h', 't') if sd < 0 else ('d', 'r', 'e'[:0] or 'k', 'n', 'f', 'j', 'l', 'o', 'th')):
            ox, oy = 655 + sd * 208 - q, 842 + i * 62; seg += [(ox + a * q, oy + b_ * q * .95, ox + c_ * q, oy + d_ * q * .95) for a, b_, c_, d_ in RUNES[k]]
    cut, deep = line(seg, 4.2), line(seg, 7.5); Hp -= 4.2 * cv2.GaussianBlur(deep, (0, 0), 1.6); col = col * (1 - .62 * np.clip(deep - cut, 0, 1))[..., None]; col = col * (1 - cut[..., None]) + np.array([70, 128, 168.]) * (1 + .1 * wear[..., None]) * cut[..., None]
    # --- rivets
    for x, y in [(655 + s * a, y) for s in (-1, 1) for a, y in ((262, 676), (276, 1408), (268, 1040))] + [(655, 604)]:
        d = np.hypot(xx + X0 - x, yy + Y0 - y); m = np.clip(11 - d, 0, 1); Hp = Hp * (1 - m) + (9 + 5 * np.sqrt(np.clip(1 - (d / 11) ** 2, 0, 1))) * m; col *= (1 - .7 * np.exp(-((d - 13) / 2.2) ** 2))[..., None]; col = col * (1 - m[..., None]) + np.array([98, 128, 150.]) * (1.1 - .5 * d / 11)[..., None] * m[..., None]
    H = H * (1 - outer) + (Hp + 5) * outer; H = cv2.GaussianBlur(H, (0, 0), 1.1); ao = np.clip(1 + (H - cv2.GaussianBlur(H, (0, 0), 9)) * .05, .72, 1.12); col = np.clip(col * ao[..., None], 0, 255)
    gx, gy = cv2.Sobel(H, cv2.CV_32F, 1, 0) / 8 * SS, cv2.Sobel(H, cv2.CV_32F, 0, 1) / 8 * SS; k = 1.05; N = np.dstack([-gx * k, gy * k * SGN, np.ones_like(gx)]); N /= np.linalg.norm(N, axis=2, keepdims=True)
    dn = lambda a: cv2.resize(a.astype(np.float32), (w // SS, h // SS), interpolation=cv2.INTER_AREA); sl = np.s_[Y0:Y1, X0:X1]
    c[sl][..., :3] = np.clip(dn(col), 0, 255); N = dn(N); N /= np.linalg.norm(N, axis=2, keepdims=True); nm[sl] = ((N * .5 + .5) * 255)[..., ::-1]
    hair = line([(a, b_, c_, d_) for a, b_, c_, d_ in seg], 3.); rn[sl] = np.clip(dn(np.maximum(hair, star * .85)), 0, 1) * 255; eg = np.clip(fill(poly(.985)) - fill(poly(.972)), 0, 1); ed[sl] = np.clip(dn(np.maximum(eg, np.clip(ring, 0, 1) * .8)), 0, 1) * 255
    for k, a in (('d', c), ('n', nm), ('rune', rn), ('edge', ed)): cv2.imwrite(str(W / f'gauntlets_{k}.png'), a)
SGN = -1   # (which way green runs in the sheets of tools/doomarmour.py nmap: checked against it)
if __name__ == '__main__':
    import pathlib; W = pathlib.Path(__file__).resolve().parent.parent / 'build/magearmour'; run(W)
