"""(Dec 22) the Doomcaller's six shouts: the solid pieces, each built from the reference pictures made for him (references/doomcaller): the Maw (maw_top / front / side), the
raven (raven_top / front / side), the wings (shout_wings), and the player's own shadow (bodypose.py). Textures into build/doomshouts."""
import pathlib, numpy as np, cv2
from PIL import Image
ROOT = pathlib.Path(__file__).resolve().parent.parent; REF, W = ROOT / 'references/doomcaller', ROOT / 'build/doomshouts'; W.mkdir(parents=True, exist_ok=True)
def img(n): return cv2.imread(str(REF / f'{n}.png'))
def normals(a, k): g = cv2.GaussianBlur(cv2.cvtColor(a[..., :3], cv2.COLOR_BGR2GRAY).astype(np.float32) / 255, (0, 0), 1.0); gx, gy = cv2.Sobel(g, 5, 1, 0) * k, cv2.Sobel(g, 5, 0, 1) * k; n = np.dstack([-gx, -gy, np.ones_like(g)]); n /= np.linalg.norm(n, axis=2, keepdims=True); return ((n * .5 + .5) * 255).astype(np.uint8)[..., ::-1]
def save(n, a, k=2.2): cv2.imwrite(str(W / f'{n}_d.png'), a); cv2.imwrite(str(W / f'{n}_n.png'), normals(a, k))
def up(a, k): return cv2.resize(a, None, fx=k, fy=k, interpolation=cv2.INTER_LANCZOS4)
def smooth_n(V, T):
    fn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); N = np.zeros_like(V); [np.add.at(N, T[:, i], fn) for i in range(3)]; _, inv = np.unique(np.round(V, 2), axis=0, return_inverse=True); inv = inv.ravel(); A = np.zeros((inv.max() + 1, 3)); np.add.at(A, inv, N); N = A[inv]; return N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-9)
def grid(n, m, wrap=False):
    i = np.arange(n * m).reshape(n, m); a, b, c, d = i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]; return np.concatenate([np.stack([a, b, c], -1).reshape(-1, 3), np.stack([a, c, d], -1).reshape(-1, 3)])


def textures():
    f, s, t = img('maw_front'), img('maw_side'), img('maw_top')
    rock = f[500:640, 330:950]; rock = up(rock, 2); rock = np.hstack([rock, rock[:, ::-1]]); save('maw_rock', rock, 3.0)
    gum = s[70:560, 268:470][:, :150]; gum = np.vstack([gum, gum[::-1]]); gum = up(np.hstack([gum, gum[:, ::-1]]), 2); save('maw_gum', gum, 3.0)
    # one fang, its base to its point, laid out straight: the picture's front middle one
    y = np.arange(368, 540); w = np.interp(y, [368, 380, 400, 430, 470, 510, 540], [1.5, 7, 17, 29, 40, 46, 47]); o = np.zeros((len(y), 128, 3), np.uint8); mx = 640 + np.interp(y, [368, 540], [0, 0])
    X = (mx[:, None] + np.linspace(-.90, .90, 128)[None] * w[:, None]).astype(np.float32); Y = np.repeat(y[:, None], 128, 1).astype(np.float32); o = cv2.remap(f, X, Y, cv2.INTER_CUBIC); o = np.hstack([o, o[:, ::-1]]); save('maw_fang', up(o, 3), 1.6)
    # the throat's bottom: the picture's own rings going down into the dark
    c = t[360 - 150:360 + 150, 640 - 150:640 + 150].astype(np.float32); yy, xx = np.mgrid[-1:1:300j, -1:1:300j]; r = np.hypot(xx, yy); c *= np.clip(1.05 - (1 - r).clip(0, 1) * .35, 0, 1)[..., None]; save('maw_pit', up(np.clip(c, 0, 255).astype(np.uint8), 3), 1.2)
    # the raven: cut from its grey, its feathers kept to the last barb
    for n in ('raven_top', 'raven_front'):
        a = img(n).astype(np.float32); bg = np.median(a[:40].reshape(-1, 3), 0); d = np.abs(a - bg).max(2); m = np.clip((d - 26) / 30, 0, 1); m = (m > .5).astype(np.uint8); k, l, st, _ = cv2.connectedComponentsWithStats(m); m = (l == 1 + np.argmax(st[1:, 4])).astype(np.uint8); m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)); b = a.copy(); ins = cv2.erode(m, np.ones((3, 3), np.uint8)); b = cv2.inpaint(np.clip(a, 0, 255).astype(np.uint8), 1 - ins, 4, cv2.INPAINT_TELEA) if False else a
        e = cv2.erode(m, np.ones((3, 3), np.uint8)); q = np.clip(a, 0, 255).astype(np.uint8); blur = cv2.dilate(np.where(e[..., None] > 0, 255 - q, 0).astype(np.uint8), np.ones((7, 7), np.uint8)); q = np.where(e[..., None] > 0, q, 255 - blur); cv2.imwrite(str(W / f'{n}_d.png'), up(np.dstack([q, cv2.GaussianBlur(m * 255, (0, 0), .6)]), 2)); cv2.imwrite(str(W / f'{n}_n.png'), normals(up(q, 2), 2.5)); cv2.imwrite(str(W / f'{n}_m.png'), m * 255)


# ---- the Maw. Its lip a mound of cracked black stone flesh; the ground under it can't be cut away, so its throat goes down inside the mound and the pit lies at its foot
LIP, HGT = 175., 64.
def maw_body():
    """(rock, gum, pit): the lip's outside, its inner wall, the pit's floor"""
    r = np.random.default_rng(4); na = 385; A = np.linspace(0, 2 * np.pi, na); lob = 1 + .035 * np.sin(9 * A) + .02 * np.sin(14 * A + 1) ; o = []
    def ring(prof, uv, seed, amp, tex, dep):
        n = len(prof); P = np.zeros((n, na, 3)); U = np.zeros((n, na, 2)); q = np.random.default_rng(seed).normal(0, 1, (n, na - 1)); q = cv2.GaussianBlur(np.hstack([q, q, q]), (0, 0), 2.2)[:, na - 1:2 * na - 2]; q = np.hstack([q, q[:, :1]]) / q.std()
        s = np.r_[0, np.cumsum(np.hypot(*np.diff(np.array(prof), axis=0).T))]
        for i, (R, z) in enumerate(prof): rr = R * lob + q[i] * amp * (1 if 0 < i < n - 1 else 0); P[i] = np.c_[np.cos(A) * rr, np.sin(A) * rr, z + q[i] * amp * .5 * (0 < i < n - 1)]; U[i] = np.c_[A / (2 * np.pi) * uv[0], np.full(na, s[i] / uv[1])]
        g = cv2.imread(str(W / f'{tex}_d.png'), 0); g = cv2.GaussianBlur(g.astype(np.float32), (0, 0), g.shape[0] * .05); g = (g - np.percentile(g, 8)) / (np.percentile(g, 85) - np.percentile(g, 8)); D = g.clip(0, 1.1)[((U[..., 1] % 1) * (g.shape[0] - 1)).astype(int), ((U[..., 0] % 1) * (g.shape[1] - 1)).astype(int)]; D[:, -1] = D[:, 0]      # (every scale stands out of the lip, every crack goes in)
        N0 = smooth_n(P.reshape(-1, 3), grid(n, na)).reshape(P.shape); N0 *= np.sign((N0 * np.dstack([P[..., 0], P[..., 1], P[..., 2] * 0 + 60])).sum()); P = P + N0 * (D * dep)[..., None]
        V = P.reshape(-1, 3); T = grid(n, na); return V, smooth_n(V, T), U.reshape(-1, 2), T
    t = np.linspace(0, 1, 44); out = [(LIP * (1.0 - .27 * np.sin(q * np.pi / 2) ** 1.7), -8 + (HGT + 8) * np.sin(q * np.pi / 2) ** .8) for q in t]
    t = np.linspace(0, 1, 50); inn = [(LIP * (.73 - .40 * q ** .85) + 3.2 * np.sin(q * 25), HGT - (HGT - 3) * q ** 1.25 + 2.0 * np.sin(q * 25 + 1)) for q in t]
    o.append(ring(out, (1, 123.), 3, 2.0, 'maw_rock', 7.5)); o.append(ring(inn, (8, 280.), 5, 1.4, 'maw_gum', 4.0))
    m = 40; q = np.linspace(0, 1, 14); V = np.array([[np.cos(a) * R * LIP * .38, np.sin(a) * R * LIP * .38, 2.5 + 3 * R] for R in q for a in np.linspace(0, 2 * np.pi, m)]); U = V[:, :2] / (LIP * .38) * .5 * [1, -1] + .5; T = grid(14, m); o.append((V, np.tile([0, 0, 1.], (len(V), 1)), U, T)); return o
def fang(L, R, bend, seed=0):
    """one fang, root at the origin, rising along z and hooked toward +x (inward), ridged, with a worn point"""
    r = np.random.default_rng(seed); n, m = 18, 17; s = np.linspace(0, 1, n); a = np.linspace(0, 2 * np.pi, m); V, U = [], []
    for i in range(n):
        th = bend * s[i] ** 1.25; c = np.array([np.sin(th * .5) * s[i] * L, 0, np.cos(th * .5) * s[i] * L]); ax = np.array([np.cos(th), 0, -np.sin(th)]); w = R * (1 - s[i] ** 1.5) ** .85 * (1 + .10 * np.exp(-s[i] * 9)) + .15
        for j in range(m): k = 1 + .035 * np.sin(a[j] * 7 + 1); V.append(c + ax * np.cos(a[j]) * w * k + np.array([0, 1, 0]) * np.sin(a[j]) * w * k); U.append((j / (m - 1), 1 - s[i]))
    V = np.array(V); T = grid(n, m)[:, ::-1]; return V, smooth_n(V, T), np.array(U), T
def maw_fangs():
    """where every fang stands: (angle, radius, height, length, girth, lean in, bend) - the picture's rings: eleven great ones, the small between, two rows down the throat"""
    r = np.random.default_rng(8); F = []
    for k in range(11): F.append((2 * np.pi * k / 11, LIP * .755, HGT - 6, 74 + r.uniform(-6, 8), 14.5, .30, .95))
    for k in range(22): F.append((2 * np.pi * (k + .5) / 22 + r.normal(0, .03), LIP * (.70 if k % 2 else .725), HGT - 7, r.uniform(20, 32), 5.6, .45, .7))
    for k in range(14): F.append((2 * np.pi * (k + .3) / 14, LIP * .56, HGT * .66, r.uniform(34, 42), 7.5, .85, .7))
    for k in range(20): F.append((2 * np.pi * k / 20 + r.normal(0, .04), LIP * .46, HGT * .40, r.uniform(15, 22), 4.2, 1.0, .5))
    return F


# ---- the raven: body on its side view's depth, wings with a real thickness, jointed at shoulder and wrist
def raven(flap, fold=0.):
    """(V, N, UV, T) for the top (back) and the belly; one unit = one picture pixel / 9; beak to +y"""
    m = cv2.imread(str(W / 'raven_top_m.png'), 0); f = cv2.imread(str(W / 'raven_front_m.png'), 0); o = []
    for side, mk, n in ((1, m, 'raven_top'), (-1, f, 'raven_front')):
        nx, ny = 73, 41; X, Y = np.meshgrid(np.linspace(6, 1273, nx), np.linspace(8, 712, ny)); x = (X - 636) / 9; y = (330 - Y) / 9; d = np.abs(x)
        by = np.interp(y, [-42, -20, -8, 4, 14, 24, 30, 36], [.2, .8, 4.5, 7.4, 7.2, 5.2, 3.2, .6]); bw = np.interp(y, [-42, -20, -8, 4, 14, 24, 30, 36], [9, 7, 7, 8.2, 8, 5.4, 3.2, 1.2]); body = np.sqrt(np.clip(1 - (d / bw) ** 2, 0, 1)) * by
        lead = np.clip((y + 12) / 26, 0, 1); wing = np.clip(1 - d / 72, 0, 1) ** .6 * 1.5 * np.sin(np.pi * np.clip(lead, .05, .95)); z = np.maximum(body, np.where(d > 5, wing, 0)) * side * (1 if side > 0 else .8)
        q = np.clip((d - 6) / 26, 0, 1); q = q * q * (3 - 2 * q); out = np.clip((d - 30) / 34, 0, 1); a1 = flap; a2 = flap * .75 - .25 * np.cos(flap * 2) * .3; s1 = np.minimum(d, 30) - np.minimum(d, 5); s2 = np.maximum(d - 30, 0); sg = np.sign(x)
        xx = np.minimum(d, 5) + s1 * np.cos(a1) + s2 * np.cos(a1 + a2) * (1 - .55 * fold); zz = z + s1 * np.sin(a1) + s2 * np.sin(a1 + a2); yy = y - fold * (s2 * .72 + s1 * .10)
        V = np.dstack([xx * sg, yy, zz]).reshape(-1, 3); U = np.dstack([X / 1280, Y / 720]).reshape(-1, 2); T = grid(ny, nx); T = T if side > 0 else T[:, ::-1]; keep = cv2.dilate(mk, np.ones((29, 29), np.uint8)); c = V[T]; uv = U[T].mean(1); T = T[keep[(uv[:, 1] * 719).astype(int), (uv[:, 0] * 1279).astype(int)] > 0]; N = smooth_n(V, T) * (-1); N = N * np.sign(N[:, 2:3] * side + 1e-6) if abs(flap) < .2 else N; o.append((V, N, U, T, n))
    return o
def feather_tex():
    """one great feather, 256 x 1024, point up: barbs swept off the shaft, splits in the vane, its edge caught by a cold light, as shout_wings has them"""
    H_, W_ = 1024, 256; r = np.random.default_rng(6); y, x = np.mgrid[0:H_, 0:W_].astype(np.float32); s = 1 - y / H_; u = (x - 128) / 128; w = np.where(s < .12, .30 + s * 4.6, 1) * np.clip((1 - s) / .30, 0, 1) ** .62 * .92; au = np.abs(u)
    b = s * 70 - au * 9; k = np.interp(b.ravel() % 97, np.arange(98), r.random(98)).reshape(b.shape).astype(np.float32); fine = np.sin(b * 6.2832 * 1.6) * .5 + .5; m = au < w * (1 - .16 * (k > .80) * np.clip(au / (w + 1e-3), 0, 1)); m &= ~((k > .93) & (au > w * .45))
    v = 26 + 20 * fine * (.4 + .6 * k) + 22 * np.clip(1 - np.abs(au - .35) / .3, 0, 1) * k; dt = cv2.distanceTransform(m.astype(np.uint8), cv2.DIST_L2, 5); rim = np.exp(-dt / 3.2) * np.clip((s - .30) / .5, 0, 1); shaft = np.exp(-(u * 128 / (3.6 * (1 - s) + 1)) ** 2)
    c = np.dstack([v * 1.16, v * 1.03, v * .96]) + shaft[..., None] * 40 + rim[..., None] * np.array([205, 190, 175.]); cv2.imwrite(str(W / 'feather_d.png'), np.dstack([np.clip(c, 0, 255), m * 255]).astype(np.uint8)); g = (np.clip(v * 2.4 + shaft * 90, 0, 255)).astype(np.uint8); cv2.imwrite(str(W / 'feather_n.png'), normals(np.dstack([g] * 3), 2.2))
def cloth():
    r = np.random.default_rng(2); y, x = np.mgrid[0:512, 0:512]; w = (np.sin(x * 6.2832 / 6) * (np.sin(y * 6.2832 / 12) > 0) + np.sin(y * 6.2832 / 6) * (np.sin(x * 6.2832 / 12) > 0)); g = cv2.GaussianBlur(np.tile(r.normal(0, 1, (512, 512)), (3, 3)).astype(np.float32), (0, 0), 9)[512:1024, 512:1024]; g /= g.std(); v = np.clip(74 + w * 12 + g * 15, 0, 255).astype(np.uint8); save('cloth', np.dstack([v] * 3), 1.6)
def obsidian():
    a = img('shout_creeping')[150:380, 612:662].astype(np.float32); a = cv2.GaussianBlur(a, (0, 0), .5); a = a * 2.6 + 10; a = np.clip(a, 0, 210).astype(np.uint8); a = np.hstack([a, a[:, ::-1]]); a = up(np.vstack([a, a[::-1]]), 4); save('thorn', a, 2.6)
WJ = np.array([[0, 0], [44, 20], [86, 52], [128, 66]], float)          # shoulder, elbow, wrist, fingertip (out, up): the picture's own arch
def _feathers():
    o = []; r = np.random.default_rng(12); L = np.r_[0, np.cumsum(np.hypot(*np.diff(WJ, axis=0).T))]; at = lambda q: np.array([np.interp(q * L[-1], L, WJ[:, 0]), np.interp(q * L[-1], L, WJ[:, 1])])
    for row, (n, q0, q1, l0, l1, w, off, drop) in enumerate(((21, .10, 1.0, 74, 104, 10.5, 0., 0), (22, .05, .97, 46, 58, 8.5, 1.7, 2), (24, .03, .97, 27, 32, 6.8, 3.0, 1), (26, .02, .98, 15, 17, 5.2, 4.0, -2))):
        for k in range(n):
            f = k / (n - 1); q = q0 + (q1 - q0) * f; a = np.interp(f, [0, .45, .75, 1], [-98, -78, -36, 34]) + r.normal(0, 2.5); ln = (l0 + (l1 - l0) * f) * r.uniform(.90, 1.08) * (1 - .25 * (row == 0) * (f > .97)); o.append((at(q) + [0, -drop], np.radians(a), ln, w * r.uniform(.92, 1.08), off + .22 * (k % 2), row))
    return o
_wf = None
def wing(sg, swing, spread=1.):
    """one great wing, every feather its own ridged body (sg +1 right, -1 left). swing(s 0..1 along it): how far that part is swung round the upright, forward; spread 0 folded .. 1 open.
    -> V, N, UV, T; root at the origin, reaching out along x"""
    global _wf
    if _wf is None: _wf = _feathers()
    VV, NN, UU, TT = [], [], [], []; b = 0; m = 9; s = np.linspace(0, 1, m); W3 = np.array([-1, -.5, 0, .5, 1.])
    for p, a, ln, w, off, row in _wf:
        a = -1.75 + (a + 1.75) * (.25 + .75 * spread); p = np.array([p[0] * (.35 + .65 * spread), p[1] + 20 * (1 - spread) * p[0] / 128]); d = np.array([np.cos(a), np.sin(a)]); e = np.array([-d[1], d[0]]); bend = np.array([0, -1.]) * ln * .10
        c = p + d[None] * (s * ln)[:, None] + bend * (s ** 2)[:, None]; P = c[:, None] + e[None, None] * (W3[None, :, None] * w); z = off + (1 - np.abs(W3))[None] * 1.5 * (1 - s[:, None] * .8) + 3.5 * (s[:, None] ** 2); 
        for side in (1, -1):
            zz = z if side > 0 else z - .5 - 2.2 * (1 - np.abs(W3))[None] * (1 - s[:, None] * .8); zz = zz - 2 * off * (side < 0); X = np.dstack([P[..., 0], -zz, P[..., 1]]).reshape(-1, 3); T = grid(m, 5) if side > 0 else grid(m, 5)[:, ::-1]; U = np.dstack([np.tile(W3 * .5 + .5, (m, 1)), np.tile(1 - s[:, None], (1, 5))]).reshape(-1, 2)
            VV.append(X); UU.append(U); TT.append(T + b); b += len(X)
    r = 7                                                                 # (the arm under them)
    q = np.linspace(0, 1, 16); L = np.r_[0, np.cumsum(np.hypot(*np.diff(WJ, axis=0).T))]; C = np.c_[np.interp(q * L[-1], L, WJ[:, 0]) * (.35 + .65 * spread), q * 0, np.interp(q * L[-1], L, WJ[:, 1]) + 20 * (1 - spread) * q]; A = np.linspace(0, 2 * np.pi, r + 1); R = 3.0 * (1 - q * .75); X = (C[:, None] + np.dstack([np.zeros((16, r + 1)), np.outer(R, np.cos(A)), np.outer(R, np.sin(A))])).reshape(-1, 3); VV.append(X); UU.append(np.full((16 * (r + 1), 2), (.30, .52))); TT.append(grid(16, r + 1) + b)
    V, U, T = np.concatenate(VV), np.concatenate(UU), np.concatenate(TT); q = np.clip(V[:, 0] / 190, 0, 1); G = np.linspace(0, 1, 60); an = np.array([swing(g) for g in G]); cx, cy = np.r_[0, np.cumsum(np.cos(an[1:]))] / 59 * 190, np.r_[0, np.cumsum(np.sin(an[1:]))] / 59 * 190; aq = np.interp(q, G, an)
    X = np.c_[np.interp(q, G, cx) - V[:, 1] * np.sin(aq) + np.minimum(V[:, 0], 0), np.interp(q, G, cy) + V[:, 1] * np.cos(aq), V[:, 2]]; X[:, :2] += np.maximum(V[:, :1] - 190, 0) * [[np.cos(an[-1]), np.sin(an[-1])]]; X[:, 0] *= sg; T = T if sg > 0 else T[:, ::-1]; fn = np.cross(X[T[:, 1]] - X[T[:, 0]], X[T[:, 2]] - X[T[:, 0]]); N = np.zeros_like(X); [np.add.at(N, T[:, i], fn) for i in range(3)]; return X, N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-9), U, T
def thorn(seed, H, R):
    """one black stone thorn, root at the origin, up along z: five uneven faces, broken shoulders, a chisel point. -> solid, and its two keenest ridges"""
    r = np.random.default_rng(seed); n = 5; a = np.sort(np.arange(n) * 2 * np.pi / n + r.uniform(-.35, .35, n)); z = np.array([-.35, 0, .22, .48, .74, 1.0]) * H; w = np.array([1.05, 1.0, .90, .70, .44, .02]) * R; c = np.cumsum(np.r_[[[0, 0]], r.normal(0, .055, (5, 2)) * R], 0); P = np.array([[[c[i][0] + np.cos(q) * w[i] * k, c[i][1] + np.sin(q) * w[i] * k, z[i] + (r.normal(0, .04) * H if 0 < i < 5 else 0)] for q, k in zip(a, r.uniform(.80, 1.16, n))] for i in range(6)])
    V, N, U = [], [], []; u0 = r.random()
    for i in range(5):
        for j in range(n):
            k = (j + 1) % n; q = (P[i][j], P[i][k], P[i + 1][k], P[i + 1][j]); uv = [(u0 + j * .21 + x * .2, 1 - y / 190) for x, y in ((0, q[0][2]), (1, q[1][2]), (1, q[2][2]), (0, q[3][2]))]
            for t in ((0, 1, 2), (0, 2, 3)): f = np.cross(q[t[1]] - q[t[0]], q[t[2]] - q[t[0]]); f = f / (np.linalg.norm(f) + 1e-9); [(V.append(q[g]), N.append(f), U.append(uv[g])) for g in t]
    e = r.permutation(n)[:3]; return (np.array(V), np.array(N), np.array(U), np.arange(len(V)).reshape(-1, 3)), [P[1:, j] for j in e]


if __name__ == '__main__':
    textures(); feather_tex(); cloth(); obsidian(); o = []
    for n in ('maw_rock', 'maw_gum', 'maw_fang', 'maw_pit', 'raven_top', 'raven_front', 'feather', 'thorn'):
        a = cv2.imread(str(W / f'{n}_d.png'), -1); b = np.full(a.shape[:2] + (3,), (90, 120, 60), np.uint8); al = a[..., 3:] / 255. if a.shape[2] == 4 else 1.; b = (a[..., :3] * al + b * (1 - al)).astype(np.uint8); k = 360 / b.shape[0]; o.append(cv2.resize(b, (int(b.shape[1] * k), 360)))
    h = np.hstack(o[:4]); g = np.hstack(o[4:]); w = max(h.shape[1], g.shape[1]); cv2.imwrite('/tmp/kit.jpg', np.vstack([np.pad(q, ((0, 0), (0, w - q.shape[1]), (0, 0))) for q in (h, g)]))
