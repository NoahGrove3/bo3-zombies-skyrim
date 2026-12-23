"""necrobracer.py - the Necromancer's bracers drawn clean (Dec 23, his game: like the Battle-mage's, the picture's own iron wrapped round the arm was a smear in first person and its glow a net of
fat streaks). The approved picture's design - a pointed blackened-iron plate, a small horned skull at its head, burial knotwork down it, two overlapping lames a side, worn bright rims - engraved at
the sheet's full sharpness. Run by tools/necroarmour.py bake, over the sheet it has just painted (python3 tools/necrobracer.py alone does the same)."""
import cv2, numpy as np
X0, X1, Y0, Y1 = 0, 1312, 240, 1508; SS = 2; SGN = -1
from magebracer import noise
def skullmap(W, w, h, cx, cy, width):
    """the shoulder's own carved skull, seen from the front, as a height map laid at (cx, cy)"""
    z = np.load(W / 'skull.npz'); V, F = z['V'], z['F']; F = F[(V[F][:, :, 2] < 4.2).all(1)]; a = np.radians(56); Q = np.stack([V[:, 1], V[:, 0] * np.sin(a) - V[:, 2] * np.cos(a), V[:, 0] * np.cos(a) + V[:, 2] * np.sin(a)], 1); u = np.unique(F)
    lo, hi = Q[u].min(0), Q[u].max(0); s = width / (hi[0] - lo[0]); px, py, d = cx + (Q[:, 0] - (lo[0] + hi[0]) / 2) * s, cy + (Q[:, 1] - (lo[1] + hi[1]) / 2) * s, (Q[:, 2] - lo[2]) * s
    H = np.zeros((h, w), np.float32); T = np.stack([px[F], py[F]], 2); dz = d[F].mean(1)
    for k in np.argsort(dz): cv2.fillConvexPoly(H, np.round(T[k] * 8).astype(np.int32), float(dz[k]), cv2.LINE_8, 3)
    m = np.zeros((h // 4, w // 4), np.uint8); [cv2.circle(m, (int(x * SS / 4), int(y * SS / 4)), int(r * SS / 4), 255, -1) for x, y, r in ((640, 168, 47), (638, 287, 33))]; k = cv2.resize(H, (w // 4, h // 4), interpolation=cv2.INTER_AREA); m[(k <= 0) & (np.arange(h // 4)[:, None] < 90 * SS / 4)] = 0
    f = cv2.resize(cv2.inpaint(k, m, 5, cv2.INPAINT_NS), (w, h), interpolation=cv2.INTER_CUBIC); mm = cv2.GaussianBlur(cv2.resize(m, (w, h)).astype(np.float32) / 255, (0, 0), 5); H = H * (1 - mm) + f * mm; H[:100 * SS] = 0; return H   # (the horns' stumps closed over)
def run(W):
    c = cv2.imread(str(W / 'gauntlets_d.png'), -1); nm = cv2.imread(str(W / 'gauntlets_n.png')); rn, ed = [cv2.imread(str(W / f'gauntlets_{k}.png'), 0) for k in ('rune', 'edge')]
    w, h = (X1 - X0) * SS, (Y1 - Y0) * SS; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32) / SS; C = 655.; P = lambda q: np.round(np.array(q) * SS * 8).astype(np.int32)
    def fill(p):
        p = np.array(p, float)
        for _ in range(3): q = np.roll(p, -1, 0); k = np.linalg.norm(q - p, axis=1, keepdims=True); r = np.minimum(.25, 16 / np.maximum(k, 1e-3)); p = np.stack([p + (q - p) * r, q - (q - p) * r], 1).reshape(-1, 2)
        m = np.zeros((h, w), np.uint8); cv2.fillPoly(m, [P(p)], 255, cv2.LINE_AA, 3); return m.astype(np.float32) / 255
    dist = lambda m: cv2.distanceTransform((m > .5).astype(np.uint8), cv2.DIST_L2, 5) / SS
    def curve(pts, t): m = np.zeros((h, w), np.uint8); cv2.polylines(m, [P(pts)], False, 255, max(1, int(round(t * SS))), cv2.LINE_AA, 3); return m.astype(np.float32) / 255
    # --- under it, dark leather wound round the arm
    g = .5 * noise(h, w, 3, 1) + .7 * noise(h, w, 9, 2) + .8 * noise(h, w, 60, 3); lap = (yy + 26 * np.cos((xx - C) / 655 * np.pi)) % 118; col = np.array([20, 20, 25.])[None, None] * (1 + .14 * g[..., None]) * (.55 + .5 * np.clip(lap / 22, 0, 1))[..., None]; H = .1 * g + 4 * (1 - lap / 118)
    b = cv2.GaussianBlur(np.random.default_rng(5).normal(0, 1, (h, w)).astype(np.float32), (0, 0), sigmaX=.8, sigmaY=22); b /= b.std(); wear = np.clip(noise(h, w, 90, 6) * .5 + noise(h, w, 34, 7) * .35, -1, 1.4); pits = np.clip(noise(h, w, 9, 9) - 2.1, 0, 1.)
    r_ = np.random.default_rng(12); sc = np.zeros((h, w), np.uint8)
    for _ in range(260): x, y, a, l = r_.uniform(60, 1250), r_.uniform(30, 1230), r_.normal(1.4, .6), r_.uniform(10, 60); cv2.line(sc, (int(x * SS), int(y * SS)), (int((x + l * np.cos(a)) * SS), int((y + l * np.sin(a)) * SS)), int(r_.uniform(40, 170)), 1, cv2.LINE_AA)
    sc = sc.astype(np.float32) / 255; iron = np.array([34, 32, 33.])[None, None] * (1 + .13 * b + .22 * wear + .55 * sc - .5 * pits)[..., None]; trim = np.array([50, 58, 65.])[None, None] * (1 + .10 * b + .3 * wear + .4 * sc - .4 * pits)[..., None]
    glow = np.zeros((h, w), np.float32); edge = glow.copy()
    def plate(pts, base, rim=13):
        """one iron plate laid over what is there: its shadow, a rounded edge, a worn raised rim with a groove inside it"""
        nonlocal col, H, edge
        m = fill(pts); d = dist(m); sh = np.clip(cv2.GaussianBlur(cv2.dilate(m, np.ones((7, 7))), (0, 0), 15) - m, 0, 1); col = col * (1 - .8 * sh)[..., None]; rm = m * np.clip((rim - d) / 1.5, 0, 1); gr = m * np.clip(2.6 - np.abs(d - rim - 4), 0, 1)
        q = iron * (1 - rm[..., None]) + trim * rm[..., None]; col = col * (1 - m[..., None]) + q * m[..., None]; col = col * (1 - .75 * gr)[..., None]
        h_ = base + 9 * np.clip(d / 7, 0, 1) ** .6 + 3.2 * cv2.GaussianBlur(rm, (0, 0), 2.) - 3. * gr - .35 * sc - 1.2 * pits; H = H * (1 - m) + h_ * m; edge = edge * (1 - m) + m * np.clip(1.8 - np.abs(d - 5), 0, 1); return m, d
    for sd in (-1, 1):                                                                        # (the lames: three a side, each over the one below it, pointed at the outside)
        for i, y in enumerate((872, 580, 288)):
            q = [(C + sd * a, y + f) for a, f in ((120, 0), (330, -36), (470, -58), (585, -6), (560, 120), (520, 232), (480, 322), (330, 300), (120, 330))]; plate(q, 4 + 2 * i, 11)
            for a, f in ((520, 24), (470, 250)):
                e = np.hypot(xx - C - sd * a, yy - y - f); m = np.clip(9 - e, 0, 1); H = H * (1 - m) + (20 + 5 * np.sqrt(np.clip(1 - (e / 9) ** 2, 0, 1))) * m; col = col * (1 - .7 * np.exp(-((e - 11) / 2.) ** 2))[..., None]; col = col * (1 - m[..., None]) + np.array([58, 68, 76.]) * m[..., None]
    half = [(0, 22), (62, 60), (128, 122), (196, 196), (214, 330), (176, 470), (188, 640), (204, 820), (196, 990), (150, 1110), (70, 1190), (0, 1246)]
    m, d = plate([(C + x, y) for x, y in half] + [(C - x, y) for x, y in half[::-1]], 14, 15)
    # --- the knotwork: three strands plaited down the middle, each under the next and over the one after
    y0, y1, A, per = 486, 1140, 92, 216.; t = (yy - y0) / (y1 - y0); fade = np.clip(np.minimum(t, 1 - t) / .10, 0, 1) ** .6; bw = 30 + 92 * np.clip(np.minimum(t + .06, 1.06 - t) / .16, 0, 1) ** .5
    bed = m * np.clip((bw - np.abs(xx - C)) / 2, 0, 1) * ((t > -.06) & (t < 1.06)); H -= 4.5 * cv2.GaussianBlur(bed, (0, 0), 1.5); col *= (1 - .5 * bed)[..., None]
    top = np.full((h, w), -9., np.float32); Hk, on, cut = [np.zeros((h, w), np.float32) for _ in 'abc']; inside = ((t > 0) & (t < 1)).astype(np.float32)
    for k in range(3):                                                                        # (each strand's distance and depth at every point; the nearest one is what you see, with a dark line round it)
        ph = 2 * np.pi * (yy - y0) / per + 2 * np.pi * k / 3; dx = np.abs(xx - C - A * fade * np.sin(ph)) / np.sqrt(1 + (A * fade * 2 * np.pi / per * np.cos(ph)) ** 2); z = np.sin(2 * ph); f = (dx < 16.5) & (z > top) & (inside > 0)
        top = np.where(f, z, top); Hk = np.where(f, np.sqrt(np.clip(1 - (dx / 13) ** 2, 0, 1)) * (.8 + .2 * z), Hk); on = np.where(f, np.clip(13 - dx, 0, 1), on); cut = np.where(f, np.clip(1.9 - dx, 0, 1), cut)
    H += 9 * Hk * m - 4. * cv2.GaussianBlur(cut, (0, 0), 1.); q = np.array([33, 33, 36.])[None, None] * (1 + .12 * b + .3 * wear)[..., None]; col = col * (1 - .6 * bed * (1 - on))[..., None]; col = col * (1 - on[..., None]) + q * on[..., None]
    col = col * (1 - .7 * cut)[..., None]; glow = np.maximum(glow, cut)
    # --- the skull at its head, the shoulder's own, bone let into the iron
    K = skullmap(W, w, h, C * SS, 282 * SS, 262 * SS) / SS; s_ = (K > 0).astype(np.float32); s_ = cv2.GaussianBlur(s_, (0, 0), 1.); Kb = cv2.GaussianBlur(K, (0, 0), 1.6); K2 = Kb * .30; sh = np.clip(cv2.GaussianBlur(cv2.dilate(s_, np.ones((9, 9))), (0, 0), 14) - s_, 0, 1); col *= (1 - .8 * sh)[..., None]
    cav = np.clip(1 + (Kb - cv2.GaussianBlur(Kb, (0, 0), 16)) * .035, .22, 1.25); bone = np.array([56, 74, 86.])[None, None] * (cav * (1 + .10 * g + .10 * wear))[..., None]; H = H * (1 - s_) + (20 + K2) * s_; col = col * (1 - s_[..., None]) + bone * s_[..., None]
    edge *= 1 - s_; glow *= 1 - s_
    H = cv2.GaussianBlur(H, (0, 0), 1.1); ao = np.clip(1 + (H - cv2.GaussianBlur(H, (0, 0), 9)) * .045, .6, 1.18); col = np.clip(col * ao[..., None], 0, 255)
    gx, gy = cv2.Sobel(H, cv2.CV_32F, 1, 0) / 8 * SS, cv2.Sobel(H, cv2.CV_32F, 0, 1) / 8 * SS; N = np.dstack([-gx, gy * SGN, np.ones_like(gx)]); N /= np.linalg.norm(N, axis=2, keepdims=True)
    dn = lambda a: cv2.resize(a.astype(np.float32), (w // SS, h // SS), interpolation=cv2.INTER_AREA); sl = np.s_[Y0:Y1, X0:X1]
    c[sl][..., :3] = np.clip(dn(col), 0, 255); N = dn(N); N /= np.linalg.norm(N, axis=2, keepdims=True); nm[sl] = ((N * .5 + .5) * 255)[..., ::-1]; rn[sl] = np.clip(dn(glow), 0, 1) * 255; ed[sl] = np.clip(dn(edge), 0, 1) * 200
    for k, a in (('d', c), ('n', nm), ('rune', rn), ('edge', ed)): cv2.imwrite(str(W / f'gauntlets_{k}.png'), a)
if __name__ == '__main__':
    import pathlib; run(pathlib.Path(__file__).resolve().parent.parent / 'build/necroarmour')
