"""(Noah, Dec 22, 14:27: "1. A") the sickle's two acid moves remade to the Doomcaller's standard - each keeps its idea, damage and cooldown; new looks and sounds, solid from every side.

  Acid Ball (Tier II light)        fx/acid_ball.nif    a heavy glob of real liquid: a thick dark body with the light caught in it, wet at its edges, strings of it tearing off behind
                                   fx/acid_cast.nif    the lash of it coming off the blade
                                   fx/acid_crown, acid_sheet .nif, acid_burst (particles)   it bursts: ropes of acid thrown up and out, the drops coming down, a low mist
                                   fx/acid_pool.nif    what is left eats the ground out to five metres, bubbling
  Acid Shockwave (Legendary heavy) fx/acid_wave.nif    a breaking wave of it rolling out to five metres, knee high, its crest curling over
                                   fx/acid_wave_burst (particles)

    python3 tools/acidspells.py models | reel ball wave        build/blendlook/acid{ball,wave}_reel.mp4"""
import sys, numpy as np, voidlook as V, necrolook as NL, magespells as M
from voidlook import sysd, f2, tube, ribbon, fx, psys, graft, WHITE, WISP, ROCK
P_ = M.P_; ACID = P_ + 'acid_liquid.dds'; FOAM = P_ + 'acid_foam.dds'
GRN, HOT, DEEP = (.20, .72, .10), (.62, 1., .30), (.030, .105, .018)
R5 = 350.
def tiles():
    """the liquid: thick, dark in its depth, its rolling surface catching hard wet lights, bubbles standing in it; and froth alone, for the lip and the pools' rims"""
    import cv2; from PIL import Image
    n = 1024; r = np.random.default_rng(81); yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    def noise(f, s): a = np.random.default_rng(s).normal(0, 1, (f, f)).astype(np.float32); a = np.tile(a, (3, 3)); a = cv2.resize(a, (3 * n, 3 * n), interpolation=cv2.INTER_CUBIC)[n:2 * n, n:2 * n]; return a / a.std()
    h = noise(5, 31) * 30 + noise(11, 32) * 11 + noise(23, 33) * 3.6 + noise(47, 34) * 1.0; bub = np.zeros((n, n), np.float32); ring = bub.copy()
    def dots(k, q0, q1, pw, cl=None):
        o, g = np.zeros((n, n), np.float32), np.zeros((n, n), np.float32); m = 0
        while m < k:
            x, y, q = r.uniform(0, n), r.uniform(0, n), q0 + q1 * r.random() ** pw
            if cl is not None and cl[int(y), int(x)] < r.uniform(.2, 1.6): continue
            m += 1; R_ = int(q * 1.3 + 3); X, Y = np.arange(int(x) - R_, int(x) + R_ + 1), np.arange(int(y) - R_, int(y) + R_ + 1); d = np.hypot(X[None] - x, Y[:, None] - y); I = np.ix_(Y % n, X % n); o[I] = np.maximum(o[I], np.sqrt(np.clip(q * q - d * d, 0, None))); g[I] = np.maximum(g[I], np.exp(-((d - q) / 1.1) ** 2))
        return o, g
    d1, g1 = dots(210, 3, 17, 3.2); h = h + d1 * .9; gy, gx = np.gradient(np.pad(h, 1, 'wrap')); N = np.dstack([-gx[1:-1, 1:-1], -gy[1:-1, 1:-1], np.full((n, n), 1.)]); N /= np.linalg.norm(N, axis=2, keepdims=True)
    H = np.array([-.33, -.42, .845]); sp = np.clip(N @ H, 0, 1); H2 = np.array([.52, .30, .80]); s2 = np.clip(N @ H2, 0, 1); deep = np.clip(.5 + noise(5, 31) * .22 + noise(11, 32) * .1, 0, 1)[..., None]
    C = np.array([.016, .045, .007]) * (1 - deep) + np.array([.085, .225, .022]) * deep + (np.clip(N @ np.array([-.2, -.5, .84]), 0, 1) ** 3)[..., None] * np.array([.05, .12, .012]) + (sp ** 60)[..., None] * np.array([.20, .34, .10]) + (sp ** 420)[..., None] * np.array([.85, .95, .62]) + (s2 ** 90)[..., None] * np.array([.05, .13, .03]) + g1[..., None] * np.array([.05, .11, .02])
    cl = np.clip(.5 + noise(9, 41) * .6 + noise(21, 42) * .4, 0, 2); d2, g2 = dots(5200, 1.2, 8.5, 3.0, cl); fo = np.clip(g2 * .62 + d2 / 9 * .16, 0, 1) * np.clip(cl, .25, 1)
    for q, nm in ((C, 'acid_liquid'), (np.repeat(fo[..., None], 3, 2), 'acid_foam')): im = np.clip(q, 0, 1).astype(np.float32); Image.fromarray((im * 255).astype(np.uint8)).save(V.WORK / f'{nm}.png'); NL.dds(im, V.FXT / f'{nm}.dds')
LD = np.array([.25, -.35, .9]) / np.linalg.norm([.25, -.35, .9])
def wet(N, k=1.):   # (lit from above, dark under, a hard wet glint)
    d = np.clip(N @ LD, 0, 1); g = np.clip(N @ LD, 0, 1) ** 26; e = .34 + .75 * d; return np.clip(np.c_[e * .95 + g * 1.6, e + g * 1.5, e * .85 + g * 1.4] * k, 0, 2.5)
def solid(L, name, P, uv, k=1., closed=True, alpha=None, blend='opaque', opt='color=1,1,1,1 scale=1.0', tex=ACID, flip=False, keep=None):
    """a grid of points as one shape with its own normals: opaque ones shaded wet"""
    m, n = P.shape[:2]; a = np.gradient(P, axis=0); Q = np.concatenate([P[:, -2:-1], P, P[:, 1:2]], 1) if closed else P; b = np.gradient(Q, axis=1); b = b[:, 1:-1] if closed else b; N = np.cross(a, b); N /= np.linalg.norm(N, axis=2, keepdims=True) + 1e-9
    if flip: N = -N
    if not L or not any(l.startswith(f'shape {name} ') for l in L): L.append(f'shape {name} tex={tex} {opt} blend={blend}')
    i0 = max(i for i, l in enumerate(L) if l.startswith('shape')); b0 = sum(1 for l in L[i0:] if l.startswith('v ')); C = wet(N.reshape(-1, 3), k) if blend == 'opaque' else np.ones((m * n, 3)); al = np.ones((m, n)) if alpha is None else np.broadcast_to(alpha, (m, n)); U, W_ = np.broadcast_to(uv[0], (m, n)), np.broadcast_to(uv[1], (m, n))
    for p, u, v, c, x, q in zip(P.reshape(-1, 3), U.ravel(), W_.ravel(), C, al.ravel(), N.reshape(-1, 3)): L += ['v %.3f %.3f %.3f %.4f %.4f %.3f %.3f %.3f %.3f' % (*p, u, v, *c, x), 'n %.3f %.3f %.3f' % tuple(q)]
    for i in range(m - 1):
        for j in range(n - 1):
            if keep is not None and not (keep[i, j] and keep[i + 1, j] and keep[i, j + 1] and keep[i + 1, j + 1]): continue
            a_ = b0 + i * n + j; c_ = a_ + n; L += [f't {a_} {c_} {c_ + 1}', f't {a_} {c_ + 1} {a_ + 1}']
def rope(L, name, C, R, seed=0, sides=9, k=1., **o):
    """a string of thick liquid along C: swelling and thinning, beaded"""
    n = len(C); g = np.gradient(C, axis=0); g /= np.linalg.norm(g, axis=1, keepdims=True) + 1e-9; u = np.cross(g[0], [.31, .17, .93]); P = np.zeros((n, sides + 1, 3)); an = np.linspace(0, 2 * np.pi, sides + 1); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]
    for i in range(n): u = u - g[i] * (u @ g[i]); u /= np.linalg.norm(u) + 1e-9; P[i] = C[i] + (u * np.cos(an)[:, None] + np.cross(g[i], u) * np.sin(an)[:, None]) * R[i]
    solid(L, name, P, (np.linspace(0, .5, sides + 1)[None] + seed * .137, s[:, None] / 90), k, flip=True, **o)
def glob(A, seed, lump=.13, nt=26, na=40):
    """a lump of liquid A = (rx, ry, rz), uneven as liquid in the air is; y is forward"""
    r = np.random.default_rng(seed); t = np.linspace(.02, np.pi - .02, nt)[:, None]; a = np.linspace(0, 2 * np.pi, na + 1)[None]; D = np.dstack([np.sin(t) * np.cos(a), np.broadcast_to(np.cos(t), (nt, na + 1)), np.sin(t) * np.sin(a)]); m = np.ones(D.shape[:2])
    for f in (1.7, 2.6, 4.1): w = r.normal(0, 1, 3); w /= np.linalg.norm(w); m = m + lump / f * 1.6 * np.sin(D @ w * f * 1.6 + r.uniform(0, 6))
    return D * m[..., None] * np.array(A), (np.linspace(0, 2, na + 1)[None], t / np.pi * 1.1)
def ball():
    r = np.random.default_rng(1223); L = []
    def tear(g):   # (one heavy drop, drawn out behind by its flight, its tail wavering and thinning to nothing)
        P, uv = glob((8.6 * g, 10.5 * g, 8.2 * g), 5, .15, 46, 40); y = P[..., 1]; u = np.clip(-y / (11.5 * g), 0, 1); w = 1 - .30 * u ** 1.5 + .16 * np.sin(u * 7) * u; ph = u ** 1.6; P = P.copy(); P[..., 1] = np.where(y < 0, y * (1 + 3.0 * ph), y); P[..., 0] = P[..., 0] * w + 2.6 * np.sin(ph * 4.4) * ph; P[..., 2] = P[..., 2] * w + 2.0 * np.sin(ph * 5.7 + 1) * ph; return P, uv
    P, uv = tear(1.); solid(L, 'Body', P, (uv[0] * .55, uv[1] * .7), 1.05, flip=True)
    for m in range(30): t = r.random() ** .8; q = 3 + 6.5 * (1 - t) * r.uniform(.5, 1.2); a = r.uniform(0, 6.283); bead(L, 'Body', np.array([np.cos(a) * q + 2 * t, -12 - 62 * t, np.sin(a) * q]), .35 + 2.3 * (1 - .6 * t) * r.random() ** 2, np.array([0, 1., 0]), m * 7 + 1, r.uniform(1.3, 2.3), 1.)
    S, us = tear(1.06); solid(L, 'Gel', S, us, alpha=.9, blend='add', opt=f'color={f2(GRN)},1 scale=.5 rim=1 vscroll=1.4', tex=WISP)
    solid(L, 'Net', S * .985, us, alpha=.8, blend='add', opt=f'color={f2(np.array(HOT) * .6)},1 scale=.6 falloff=1 vscroll=0.9', tex=FOAM); fx('acid_ball', L)
    B = r.normal(0, 1, (300, 3)); B = B / np.linalg.norm(B, axis=1, keepdims=True) * 8
    graft('acid_ball', [sysd('PSYS_drop', 'mote', B, 26, (.55, .2), (.24, .10), (70, 45), -420, (.34, .85, .16), 1., 1.25, (0, -1, 0), (.8, .4), (.02, .3), (1, .5)), sysd('PSYS_vap', 'smoke', B - [0, 14, 0], 22, (.60, .2), (8, 3), (120, 40), 14, (.085, .17, .05), .34, 1., (0, -1, 0), (.2, .1), (.2, .6), (.5, 2.0))])
def cast():
    """the lash off the blade: one torn curve of it along the cut, thin, breaking into drops as it goes"""
    r = np.random.default_rng(1224); L = []
    for k in range(5):
        t = np.linspace(0, 1, 24); a0, a1 = -1.15 + r.uniform(-.1, .1), 1.05 + r.uniform(-.25, .1); an = a0 + (a1 - a0) * t; q = 30 + k * 4.5 + 5 * np.sin(t * 5 + k); C = np.c_[np.sin(an) * q, np.cos(an) * q * .8, -13 * t + 7 + 3.5 * np.sin(t * 7 + k * 2) + (k - 2) * 2.4]; i0 = r.integers(0, 6); i1 = r.integers(13, 24); u = np.linspace(0, 1, i1 - i0); rope(L, 'Lash', C[i0:i1], r.uniform(.28, .62) * np.sin(np.pi * np.clip(u, .02, .98)) ** .35 * (1 + .30 * np.sin(u * 23 + k) + .45 * np.exp(-((u - .97) / .05) ** 2)) + .03, k, 7, 1.2)
        for m in range(13): j = r.uniform(0, 1); w = a0 + (a1 - a0) * j; d = np.array([np.sin(w), np.cos(w), 0]); bead(L, 'Lash', np.array([np.interp(j, t, C[:, i]) for i in range(3)]) + d * r.uniform(2, 24) + r.normal(0, 2, 3), .35 + 1.5 * r.random() ** 2.2, d, k * 13 + m, r.uniform(1.2, 2.2))
    fx('acid_cast', L)
def bead(L, name, c, R, d, seed, st=1.25, k=.9):
    """one drop, drawn out a little the way it flies"""
    Q, uq = glob((R, R * st, R), seed, .10, 9, 12); y = d / (np.linalg.norm(d) + 1e-9); x = np.cross(y, [.1, .2, .97]); x /= np.linalg.norm(x); solid(L, name, Q @ np.c_[x, y, np.cross(x, y)].T + c, (uq[0] * R / 14 + seed * .37, uq[1] * R / 14 + seed * .21), k * 1.1, flip=True)
def crown():
    """thrown up and out by the hit: short thick necks of it at the root, stretching thin, breaking into drops of every size"""
    r = np.random.default_rng(1225); L = []
    for k in range(46):
        a = k * 2.399 + r.uniform(-.3, .3); up = r.uniform(.25, 1.2) ** 1.1; far = r.uniform(80, 250) * (1.2 - .55 * up); h = r.uniform(24, 84) * up + 6; d = np.array([np.cos(a), np.sin(a), 0]); s1 = np.array([-d[1], d[0], 0]); w1 = r.uniform(-14, 14)
        P = lambda t: d * (8 + far * t)[:, None] + s1 * (w1 * t * t)[:, None] + np.array([0, 0, 1.]) * (4 * h * t * (1 - t * .66) + 3)[:, None]; cut_ = r.uniform(.16, .42); t = np.linspace(0, cut_, 13); u = t / cut_; R = r.uniform(3.4, 7.0) * (1 - u) ** .8 * (1 + .30 * np.sin(u * 9 + k)) + .5 * (1 - u) + .05; rope(L, 'Necks', P(t), R, k, 9, .9)
        t = cut_ + .015
        while t < 1.0: R0 = r.uniform(.7, 4.2) * r.random() ** .7 * (1.15 - .4 * t) + .45; q = P(np.array([t, t + .01])); bead(L, 'Drops', q[0] + r.normal(0, 1.6 + 5 * t, 3), R0, q[1] - q[0], int(r.integers(1, 999)), r.uniform(1.1, 2.1) if R0 > 1.4 else 1.1); t += r.uniform(.035, .12)
    fx('acid_crown', L)
    # the skirt of it: a thin wall thrown up round the hit, holed and torn through toward its lip, drops leaving its points
    a = np.linspace(0, 2 * np.pi, 217)[None]; q = np.linspace(0, 1, 34)[:, None]; rag = 1 + .13 * np.sin(a * 5 + 1) + .11 * np.sin(a * 13 + 2) + .10 * np.sin(a * 29 + .4) + .05 * np.sin(a * 47); rip = 2.0 * np.sin(a * 17 + q * 9) + 1.6 * np.sin(a * 31 - q * 14 + 2) + 1.2 * np.sin(a * 53 + q * 21 + 1); rp = 1 + .010 * rip; R_ = (14 + 104 * q ** 1.25) * (1 + (rag - 1) * q) * rp; z = (52 * np.sin(np.pi * .5 * q ** .75) * (.55 + .45 * rag ** 3) + rip * .8 * q); P = np.dstack([R_ * np.cos(a), R_ * np.sin(a), z]); keep = (rip + 3.4 * rag > 9.2 * (q - .42)) & (q < .60 + .42 * np.clip(.5 + .28 * np.sin(a * 9 + 1) + .30 * np.sin(a * 23 + 2) + .18 * np.sin(a * 41), 0, 1)); L = []
    solid(L, 'Sheet', P, (a * 118 / 100, q * 1.25), .9, keep=keep)
    for k in range(110): an = r.uniform(0, 6.283); j = int(an / 6.2832 * 216); i = int(np.argmin(keep[:, j])) or 33; c = P[max(0, i - 1), j]; d = c * [1, 1, 0] / np.linalg.norm(c[:2]); bead(L, 'Lip', c + d * r.uniform(-2, 26) + [0, 0, r.uniform(-3, 16)], r.uniform(.8, 3.2) * r.random() ** .5 + .4, d + [0, 0, .5], k + 3)
    fx('acid_sheet', L)
def pool():
    """what is left of it, five metres round: real puddles standing on the ground, thick at the middle and thinning to fingers and lone drops, froth at their rims, domes swelling in them"""
    r = np.random.default_rng(1226); n = 231; g = np.linspace(-R5 * 1.02, R5 * 1.02, n); X, Y = np.meshgrid(g, g); q = np.hypot(X, Y) / R5; an = np.arctan2(Y, X)
    H = np.full_like(X, 0.); 
    for k in range(150): a, d = r.uniform(0, 6.283), 335 * r.random() ** .62; s = r.uniform(12, 46) * (1.12 - .72 * d / 350); el = r.uniform(1, 2.6); c, s_ = np.cos(a), np.sin(a); x, y = (X - d * c) * c + (Y - d * s_) * s_, -(X - d * c) * s_ + (Y - d * s_) * c; H += np.exp(-((x / (s * el)) ** 2 + (y / s) ** 2) * 1.5)
    H -= .62 + .75 * np.clip(q - .55, 0, 1) ** 2 * 2; H = np.where(q > .995, -1, H); keep = H > -.10; dg = g[1] - g[0]; gy, gx = np.gradient(H, dg); m2 = gx ** 2 + gy ** 2 + 1e-7; pd = np.pad(keep, 1); edge = keep & ~(pd[:-2, 1:-1] & pd[2:, 1:-1] & pd[1:-1, :-2] & pd[1:-1, 2:] & pd[:-2, :-2] & pd[2:, 2:] & pd[:-2, 2:] & pd[2:, :-2]); st = np.where(edge, -(H + .10) / m2, 0); ln = np.abs(st) * np.sqrt(m2); st *= np.minimum(1, 1.1 * dg / (ln + 1e-6)); X, Y = X + gx * st, Y + gy * st; H = np.where(edge, -.10, H); z = 1.0 + 3.6 * np.tanh(np.clip(H, -.1, 3) * 2.2) + .30 * np.sin(X / 13 + np.sin(Y / 17) * 2) * np.sin(Y / 11) * np.clip(H * 3, 0, 1) - 2.4 * edge; P = np.dstack([X, Y, z]); L = []; ix = lambda A: A
    uv = (X / 118, Y / 118); solid(L, 'Pool', P, uv, 1.0, closed=False, keep=keep, opt='color=1,1,1,1 scale=1.0 uscroll=23 vscroll=31', flip=False)
    rim = np.clip(1 - np.abs(H - .10) / .30, 0, 1); solid(L, 'Froth', P + [0, 0, .5], (X / 95, Y / 95), closed=False, keep=keep, alpha=rim * .9 + .10, blend='add', opt=f'color={f2(np.array(HOT) * .7)},1 scale=.8 uscroll=23 vscroll=31', tex=FOAM)
    solid(L, 'Glow', P + [0, 0, .8], (X / 260, Y / 260), closed=False, keep=keep, alpha=np.clip(H * 1.4, 0, 1), blend='add', opt=f'color={f2(np.array(GRN) * .5)},1 scale=.42 uscroll=9 vscroll=-7 pulse=1.7,.65,1.15', tex=WISP)
    m = 0
    while m < 90:   # (domes of it swelling)
        i, j = r.integers(0, n, 2)
        if H[i, j] < .25: continue
        m += 1; s = 1.6 + 7.5 * r.random() ** 2.6; Q, uq = glob((s, s, s), 60 + m, .03, 9, 14); solid(L, 'Domes', Q[..., [0, 2, 1]] * [1, 1, .72] + [X[i, j], Y[i, j], z[i, j] - s * .12], (uq[0] * .2 + m * .1, uq[1] * .2), 1., flip=False)
    fx('acid_pool', L); ok = np.argwhere(H > .1); G = np.array([[X[i, j], Y[i, j], z[i, j] + 2] for i, j in ok[r.integers(0, len(ok), 500)]])
    graft('acid_pool', [sysd('PSYS_mist', 'smoke', G + [0, 0, 6], 22, (1.7, .4), (24, 8), (22, 12), 13, (.085, .165, .050), .22, 1., (0, 0, 1), (.4, .2), (.3, .6), (.6, 1.8)), sysd('PSYS_pop', 'mote', G, 40, (.45, .15), (.15, .06), (85, 35), -330, (.22, .60, .10), 1., .9, (0, 0, 1), (.35, .2), (.02, .4), (1, .4))])
    B = r.normal(0, 1, (260, 3)); B = B / np.linalg.norm(B, axis=1, keepdims=True) * r.uniform(6, 26, (260, 1)) + [0, 0, 40]; ds = []
    for k in range(10): an = k * .6283 + .1; d = np.array([np.cos(an), np.sin(an), .08]); ds.append(sysd(f'PSYS_roll{k}', 'smoke', d * 34 + r.normal(0, 1, (50, 3)) * [7, 7, 2.5] + [0, 0, 10], 80, (1.4, .4), (28, 9), (640, 200), 10, (.10, .20, .055), .46, 1., tuple(d), (.34, .2), (.05, .8), (.45, 2.2), once=.09))
    psys('acid_burst', [sysd('PSYS_drops', 'mote', B, 2600, (.95, .3), (.30, .12), (430, 210), -900, (.20, .55, .09), 1., .85, fade=(.02, .3), scale=(1, .6), once=.07), sysd('PSYS_fine', 'streak', B, 700, (.5, .2), (.34, .12), (520, 200), -800, (.22, .55, .10), .7, .8, fade=(.02, .4), scale=(1, .4), once=.06), sysd('PSYS_mist', 'smoke', B, 240, (1.6, .4), (40, 13), (380, 170), 26, (.10, .20, .055), .42, 1., fade=(.12, .7), scale=(.5, 2.0), once=.1)] + ds)
def wave():
    """a breaking wave of it, five metres round when it is whole, knee high: its face steep, its lip curling over, torn into tongues; foam on the lip, light moving down its back"""
    r = np.random.default_rng(1227); a = np.linspace(0, 2 * np.pi, 577)[None]; am = 1 + .20 * np.sin(a * 6 + 1) + .15 * np.sin(a * 11 + .3) + .12 * np.sin(a * 23 + 2) + .07 * np.sin(a * 41); prof = np.array([(-92, 0), (-74, 3), (-54, 11), (-36, 22), (-20, 32), (-8, 38), (3, 40.5), (12, 39), (17.5, 34), (17, 28.5), (12.5, 25), (7, 22), (3, 16), (1.5, 9), (3, 3), (7, -1)], float)
    from scipy.interpolate import CubicSpline; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))]; pr = CubicSpline(s, prof)(np.linspace(0, s[-1], 44)); x, z = pr[:, :1], pr[:, 1:]; cu = np.clip((z - 15) / 25, 0, 1); R_ = R5 - 17 + x * (.75 + .3 * am) + 9 * np.sin(a * 5) * .5 + 6 * np.sin(a * 13 + 1) * cu; Z_ = z * (.45 + .6 * am) + 2.2 * np.sin(a * 37 + x * .2) * cu; P = np.dstack([R_ * np.cos(a), R_ * np.sin(a), Z_]); v = np.linspace(0, s[-1] / 120, 44)[:, None]; L = []
    rip = 1.5 * np.sin(a * 61 + x * .11) + 1.1 * np.sin(a * 97 - x * .17 + 1) + .9 * np.sin(a * 37 + x * .23); P = P + np.dstack([np.cos(a) * rip * .5, np.sin(a) * rip * .5, rip * .55]) * np.clip(np.linspace(0, 1, 44) * 8, 0, 1)[:, None, None]; solid(L, 'Wave', P, (a / 6.2832 * 20, v * 1.1), 1.0, opt='color=1,1,1,1 scale=1.0 vscroll=0.9', flip=True)
    solid(L, 'Wave_net', P * [1.0015, 1.0015, 1] + [0, 0, .6], (a / 6.2832 * 18, v), alpha=np.clip(cu ** 2 * 1.2 + .06, 0, 1) * np.clip(np.linspace(0, 1, 44) * 6, 0, 1)[:, None], blend='add', opt=f'color={f2(np.array(HOT) * .8)},1 scale=1.0 vscroll=0.9', tex=FOAM)
    for k in range(120):   # (tongues of spray torn off the lip)
        an = r.uniform(0, 6.283); d = np.array([np.cos(an), np.sin(an), 0]); s1 = np.array([-d[1], d[0], 0]); t = np.linspace(0, 1, 12); ln = r.uniform(8, 28); h0 = 38 * (.45 + .6 * float(np.interp(an, a[0], am[0]))); C = d * (R5 - 14 + ln * t)[:, None] + s1 * (r.uniform(-7, 7) * t)[:, None] + np.array([0, 0, 1.]) * (h0 + r.uniform(4, 17) * t - 15 * t ** 2)[:, None]; rope(L, 'Spray', C, r.uniform(.7, 1.7) * (1 - .6 * t) * (1 + .5 * np.sin(t * 14 + k)) * np.r_[np.ones(11), .05], k, 6, .95)
        for m in range(3): bead(L, 'Spray', C[-1] + d * r.uniform(0, 26) + s1 * r.uniform(-9, 9) + [0, 0, r.uniform(-9, 13)], r.uniform(.6, 2.3), d + [0, 0, .3], k * 3 + m)
    fx('acid_wave', L); a = r.uniform(0, 6.283, 700); G = np.c_[np.cos(a) * 40, np.sin(a) * 40, r.uniform(4, 24, 700)]; ds = []
    for k in range(16): an = k * .3927; d = np.array([np.cos(an), np.sin(an), .05]); ds.append(sysd(f'PSYS_roll{k}', 'smoke', d * 44 + r.normal(0, 1, (50, 3)) * [7, 7, 3] + [0, 0, 11], 70, (1.5, .4), (30, 9), (700, 180), 9, (.10, .20, .055), .42, 1., tuple(d), (.24, .12), (.06, .8), (.45, 2.1), once=.1)); ds.append(sysd(f'PSYS_sp{k}', 'mote', d * 50 + r.normal(0, 1, (50, 3)) * [9, 9, 6] + [0, 0, 24], 150, (.75, .2), (.16, .06), (520, 170), -520, (.20, .55, .09), 1., .8, tuple(d * [1, 1, 6]), (.4, .2), (.02, .3), (1, .6), once=.12))
    psys('acid_wave_burst', ds)
def models(): tiles(); ball(); cast(); crown(); pool(); wave()
# ---------------------------------------------------------------- the reels
G_ = np.array([.22, .80, .11])
def snd(R, n, *a):
    try: R.reel.snd(n, *a)
    except Exception as e: print(n, e)
def eaten(R, Gx, i, z, p, t, t0, so, li):
    """the struck: acid running on them, hissing"""
    a = t - t0
    if a > .05: li.append((p + [0, -20, 60], G_ * .55 * max(0, 1 - a / 2.6)))
def reel_ball():
    import doomshouts as D
    R = D.Run('acidball'); G = R.G; b, c, cr, sh_, pl = (G.Model(n) for n in ('acid_ball', 'acid_cast', 'acid_crown', 'acid_sheet', 'acid_pool')); Z = [G.zombie(a, i + 1) for i, a in enumerate((35, 20, 50, 30, 40))]
    st = [np.array(p, float) for p in ([0, 620, 0], [-190, 660, 0], [180, 720, 0], [-60, 830, 0], [95, 540, 0])]; hand = np.array([26., 40, 92]); hit = st[0] + [0, -16, 70]; d = (hit - hand) / np.linalg.norm(hit - hand); SP = 1250.; T0 = .45; TH = T0 + np.linalg.norm(hit - hand) / SP
    for cam, speed, cap in ((0, 1., 'full speed, your view'), (1, 1., 'full speed, from the side'), (1, .32, 'slowed down')):
        sc = (G.Scene((-34, -74, 136), (10, 620, 62), 38), G.Scene((-640, 200, 210), (0, 610, 50), 40))[cam]; R.start(sc, 0., 7 + cam); s = dict(M=np.eye(4)); g0 = hit * [1, 1, 0]
        def step(t, dt):
            if R.at('c', T0 - .10): snd(R, 'acid_cast_1', 1.)
            if T0 <= t < TH:
                p = hand + d * SP * (t - T0) + [0, 0, 18 * np.sin(np.pi * (t - T0) / (TH - T0))]; w = .13 * np.sin((t - T0) * 21) ; s['M'] = G.trs(p, G.facing(d), 1.) @ np.diag([1 + w, 1 - w * .8, 1 - w * .6, 1.]); R.P.emit(b.ps, G.trs(p, G.facing(d)), 0, dt, attach=lambda: G.trs(s['M'][:3, 3], G.facing(d)))
            if R.at('h', TH): R.P.b = [q for q in R.P.b if q[6]['name'] not in ('PSYS_drop', 'PSYS_vap')]; M.once(R, 'acid_burst', G.trs(g0)); R.ev.append((t, .022, 7)); snd(R, 'acid_burst_1', 1.)
            if TH + .2 < t < TH + 2.2: R.P.emit(pl.ps, G.trs(g0), 0, dt)
        def draw(t, so, fx_, li, sh):
            a = t - TH; q = G.grown(t, T0 - .06, .22, .45, 1.2)
            if q: fx_.append((c, G.trs(hand, G.facing(d), q[0]) @ np.diag([1, 1, 1, 1.]), t, q[1], None))
            if T0 <= t < TH: fx_.append((b, s['M'] @ np.diag([1.35, 1.35, 1.35, 1]), t, 1., None)); li.append((s['M'][:3, 3], G_ * 1.8))
            if a >= 0:
                f = a / .62
                if f < 1: e = 1 - (1 - f) ** 2.2; fx_.append((cr, G.trs(g0 + [0, 0, 46 * (1 - f) ** 2 - 60 * max(0, f - .55) ** 1.3 * 2]) @ np.diag([.18 + 1.12 * e, .18 + 1.12 * e, .25 + 1.05 * np.sin(np.pi * min(1, .12 + f * .80)), 1.]), t, 1., None))
                f = a / .32
                if f < 1: e = 1 - (1 - f) ** 2; fx_.append((sh_, G.trs(g0) @ np.diag([.2 + 1.5 * e, .2 + 1.5 * e, max(.02, .62 * np.sin(np.pi * min(1, .1 + f * .9))), 1.]), t, 1 - f, None))
                e = 1 - (1 - np.clip(a / .34, 0, 1)) ** 3; k = np.clip((a - 2.1) / .8, 0, 1)
                if k < 1: fx_.append((pl, G.trs(g0) @ np.diag([.06 + .94 * e, .06 + .94 * e, max(.02, 1 - k), 1.]), t, (1 - k) * (.55 + .45 * np.exp(-a * 2)), None)); li.append((g0 + [0, 0, 40], G_ * (3.4 * np.exp(-a * 3) + .8 * (1 - k))))
            for i, (z, p) in enumerate(zip(Z, st)):
                y, ln = R.wander(i, t); fl = min(1, max(0, a) / .16) * np.exp(-max(0, a) * .9) if a > 0 else 0; dd = p - g0; dd = dd / (np.linalg.norm(dd) + 1e-6) if i else np.array([0, 1., 0]); so_ = p + [y, 0, 0] + dd * 24 * fl; R.zed(so, sh, z, so_, np.pi + .2 * np.sin(i * 2.) + .16 * fl * np.sin(t * 13 + i), lean=ln - .34 * fl); eaten(R, G, i, z, p, t, TH, so, li)
        R.play('Acid Ball', cap, speed, TH + (2.9 if speed == 1 else .95), step, draw)
    R.reel.end()
def reel_wave():
    import doomshouts as D
    R = D.Run('acidwave'); G = R.G; w, pl, cr = (G.Model(n) for n in ('acid_wave', 'acid_pool', 'acid_sheet')); Z = [G.zombie(a, i + 1) for i, a in enumerate((35, 20, 50, 30, 40, 25))]; at = [(0, 230), (.75, 320), (-.7, 260), (2.4, 300), (-2.2, 250), (3.4, 335)]; st = [np.array([np.sin(a) * q, np.cos(a) * q, 0.]) for a, q in at]; T0 = .55; DUR = .52
    for cam, speed, cap in ((0, 1., 'full speed, your view'), (1, 1., 'full speed, from above and behind'), (1, .32, 'slowed down')):
        sc = (G.Scene((0, -10, 128), (0, 330, 40), 62), G.Scene((-300, -760, 400), (0, 40, 10), 48))[cam]; R.start(sc, 0., 9 + cam); g0 = np.zeros(3)
        def step(t, dt):
            if R.at('c', T0 - .16): snd(R, 'acid_wave_1', 1.)
            if R.at('h', T0): M.once(R, 'acid_wave_burst', G.trs(g0)); R.ev.append((t, .026, 6))
            if T0 + .5 < t < T0 + 2.4: R.P.emit(pl.ps, G.trs(g0), 0, dt)
        def draw(t, so, fx_, li, sh):
            a = t - T0
            if a >= 0:
                f = min(1, a / DUR); e = 1 - (1 - f) ** 1.7; h = np.interp(a, [0, .10, .34, DUR, DUR + .26], [.15, 1.15, 1.1, .85, .0])
                if a < DUR + .26: fx_.append((w, G.trs(g0) @ np.diag([.10 + .90 * e, .10 + .90 * e, max(.01, h), 1.]), t, min(1, h * 1.3), None)); li += [(np.array([np.cos(q), np.sin(q), 0]) * R5 * e + [0, 0, 40], G_ * 1.6 * h) for q in (1.2, 1.9, 4.2)]
                k = np.clip((a - 2.3) / .8, 0, 1); (fx_.append((pl, G.trs(g0) @ np.diag([.08 + .92 * e, .08 + .92 * e, max(.02, 1 - k), 1.]), t, (1 - k) * (.45 + .4 * np.exp(-a * 1.5)), None)) if k < 1 else None); li.append((g0 + [0, 60, 40], G_ * (2.2 * np.exp(-a * 3) + .5 * (1 - k))))
            for i, (z, p) in enumerate(zip(Z, st)):
                q = np.linalg.norm(p); th = T0 + DUR * (1 - (1 - min(1, q / R5)) ** (1 / 1.7)); y, ln = R.wander(i, t); b = t - th; fl = min(1, max(0, b) / .14) * np.exp(-max(0, b) * 1.0) if b > 0 else 0; R.zed(so, sh, z, p + p / q * 34 * fl + [y, 0, 0], np.pi - np.arctan2(p[0], p[1]) + .14 * fl * np.sin(t * 13 + i), lean=ln - .42 * fl); eaten(R, G, i, z, p, t, th, so, li)
            if cam: R.zed(so, sh, Z[0], g0, 0.)
        R.play('Acid Shockwave', cap, speed, T0 + (3.2 if speed == 1 else .95), step, draw)
    R.reel.end()
if __name__ == '__main__':
    if sys.argv[1] == 'reel': [globals()['reel_' + a]() for a in sys.argv[2:]]
    else: [globals()[a]() for a in sys.argv[1:]]
