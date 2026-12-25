"""the special dead's own bodies. The Bloated One: the farmer swollen with grave gas (paint laid in rest space by enemygore.dress, the swelling by warp())."""
import numpy as np
import enemygore as X
nz = lambda a: a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9); st = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
_b = None
def boils():
    """where they've risen: centre, how wide, how ripe"""
    global _b
    if _b is None:
        import pickle; from enemy import W; import enemysculpt as U
        m = pickle.load(open(W / 'base.pkl', 'rb'))[0]; V = m['V']; N = U.calm(U.normals(V, m['F']), m['F'], 6); r = np.random.default_rng(12); ax = np.abs(V[:, 0]); w = np.where((ax < 11) & (V[:, 1] > 1) & (V[:, 2] > 78) & (V[:, 2] < 110), 1.3, 0) + np.where((V[:, 2] > 114) & (V[:, 2] < 129), 1., 0) + np.where((V[:, 2] > 129) & (V[:, 1] > 1.5) & ((ax > 3.2) | (V[:, 2] > 141) | (V[:, 2] < 130)), .8, 0) + np.where((ax > 20) & (V[:, 2] > 82), .9, 0) + np.where(V[:, 2] < 16, .25, 0); o = []
        for i in r.choice(len(V), 4000, p=w / w.sum()):
            hd = V[i, 2] > 129; R = r.uniform(.35, .75) if hd else r.choice([r.uniform(.5, 1.), r.uniform(1., 1.9)], p=[.6, .4])
            if all(np.linalg.norm(V[i] - c) > .85 * (R + q) for c, q, _, _ in o): o.append((V[i], R, r.uniform(.2, 1), N[i]))
            if len(o) >= 74: break
        _b = o
    return _b
def opening(P):
    """the shirt burst over the belly: above 0 it's gone"""
    q = np.sqrt((P[:, 0] / 8.6) ** 2 + ((P[:, 2] - 93.5) / 14.5) ** 2); return np.where(P[:, 1] > 0, 1 - q + .16 * X.fbm(P, .5, 210), -1)
GLOW = None
def paint(P, N, col, part):
    global GLOW
    n = len(P); h, gl, keep = np.zeros(n, 'f4'), np.zeros(n, 'f4'), np.ones(n, 'f4'); f1, f2 = X.fbm(P, .16, 200), X.fbm(P, 1.3, 201); GLOW = np.zeros((n, 3), 'f4')
    if part in ('eyes', 'mouth', 'hair'): return (col * X.C_(.72, .95, .92) if part == 'eyes' else col), h, gl, keep
    lum = col.mean(1, keepdims=True) / 255
    if part in ('tunic', 'trousers'):
        o = opening(P); th = np.random.default_rng(6).random(4096)[np.floor((P[:, 0] + P[:, 1] * .83 + P[:, 2] * .13) * 7.5).astype(int) % 4096]; keep = (o < .02 + .20 * th ** 2).astype('f4'); soak = np.clip(1.15 + o * 1.5 + .5 * f1 + .25 * f2, 0, 1) * (part == 'tunic') + np.clip(.4 * f1 + .15, 0, .6); run = np.clip(1.2 - np.abs(P[:, 0]) / 9, 0, 1) * np.clip((86 - P[:, 2]) / 4, 0, 1) * np.clip(.6 - np.abs(X.noise(np.c_[P[:, 0], P[:, 0] * 0, P[:, 2] * .05], 1.1, 5)) * 1.6, 0, 1); k = np.clip(np.maximum(soak, run), 0, 1)
        g = X.C_(18, 40, 44) * (.5 + 1.6 * lum) * (1 + .3 * f2[:, None]); col = X.mix(col * .82, g, k * .8); edge = np.clip(1 - np.abs(o - .0) / .07, 0, 1); h += .55 * edge; gl = .30 * np.clip(k * 1.5 - .7, 0, 1); return np.clip(col, 0, 255), h, gl, keep
    # skin stretched over gas: grey-green, mottled, the veins black under it
    bel = np.clip(1.25 - np.sqrt((P[:, 0] / 11) ** 2 + ((P[:, 2] - 93) / 17) ** 2), 0, 1) * (P[:, 1] > -2); base = X.C_(108, 126, 134) * (.26 + 1.2 * lum) * (1 + .20 * f1[:, None] + .13 * f2[:, None]); pal = X.C_(118, 156, 164) * (.72 + .45 * lum) * (1 + .15 * f2[:, None]); c = X.mix(base, pal, bel * .9); grn = np.clip(X.fbm(P, .22, 207) * 1.6 + .25, 0, 1); c = X.mix(c, X.C_(62, 98, 84) * (.45 + .9 * lum), grn * (.62 - .25 * bel)); liv = np.clip(X.fbm(P, .34, 208) * 1.7 - .25, 0, 1); c = X.mix(c, X.C_(78, 60, 92) * (.5 + .9 * lum), liv * .5 * (1 - .4 * bel)); mot = np.clip(X.fbm(P, .55, 203) * 1.5 - .1, 0, 1); c = X.mix(c, X.C_(52, 58, 84) * (.6 + lum), mot * .45)
    e = X.cracks(P * [1, 1, .72] + 1.3 * np.c_[f2, f2, f2], .26 if part == 'limbs' else .5); v = np.exp(-(e / .055) ** 1.2) * np.clip(.55 + .9 * f1 + .4 * bel, 0, 1); e2 = X.cracks(P + 31, .8); v2 = np.exp(-(e2 / .05) ** 1.3) * .5 * bel; vv = np.maximum(v, v2); c = X.mix(c, X.C_(38, 44, 30) * (.7 + .5 * lum), vv * .78); h += (.16 * v) * (1 - .6 * bel) + .30 * vv * bel + .07 * f2 * (1 - bel); gl = .22 + .25 * bel
    for c0, r, ripe, _ in boils():
        d = np.linalg.norm(P - c0, axis=1) / r; k = d < 2.1
        if not k.any(): continue
        q = d[k] * (1 + .10 * f2[k]); red = np.exp(-((q - 1.0) / .42) ** 2) * .75; tip = np.clip((.72 - q) / .3, 0, 1); hot = np.clip((.95 - q) / .5, 0, 1); cc = X.mix(c[k], X.C_(44, 44, 118) * (.6 + .5 * lum[k]), red); cc = X.mix(cc, X.C_(74, 150, 156) * (.9 + .15 * f2[k])[:, None], hot * (.55 + .4 * ripe)); cc = X.mix(cc, X.C_(140, 214, 218), tip * ripe * .75); c[k] = cc; h[k] += .5 * np.sqrt(np.clip(1 - q * q, 0, 1)); gl[k] = np.maximum(gl[k], np.clip(1.3 - q, 0, 1) * .95); GLOW[k] += X.C_(.02, .16, .07) * (hot * ripe * .8)[:, None]
    GLOW += X.C_(.015, .10, .05) * (np.clip(bel * 1.4 - .3, 0, 1) * (.35 + .65 * np.clip(v2 * 2 + v, 0, 1)))[:, None]
    m = np.clip(1.3 - np.linalg.norm((P - [0, 8.3, 130.6]) / [2.6, 4.5, 3.4], axis=1) + .5 * f2, 0, 1) * (P[:, 2] > 122); drip = np.clip(1.1 - np.abs(P[:, 0]) / 3.2, 0, 1) * np.clip((130 - P[:, 2]) / 3, 0, 1) * (P[:, 1] > 1) * (P[:, 2] > 100) * np.clip(.7 - np.abs(X.noise(np.c_[P[:, 0], P[:, 0] * 0, P[:, 2] * .04], 1.3, 7)) * 1.6, 0, 1); k = np.clip(np.maximum(m, drip), 0, 1); c = X.mix(c, X.C_(20, 52, 52) * (1 + .4 * f2[:, None]), k * .85); gl = np.maximum(gl, k * .9)
    return np.clip(c, 0, 255), h, np.clip(gl, 0, 1), keep
def warp(V, big=1.):
    """swollen: the belly first, then all the rest of him"""
    V = V.copy(); x, y, z = V.T; ax = np.abs(x); body = 1 - st(ax, 12.5, 16.5); t = np.arctan2(x, y + 1.5); fr = .5 + .5 * np.cos(t); D = np.zeros_like(V); rad = nz(np.c_[x, y + 1.5])      # the belly blown up round, like a drum; what lies over it stays over it
    c = np.array([0, -.5, 88.5]); q = V - c; R = np.stack([np.full(len(V), 23.), np.where(y > c[1], 38., 13.), np.where(z > c[2], 25., 21.)], 1); r = np.maximum(np.linalg.norm(q / R, axis=1), .05); g = (1 + r ** (-.75 * 5)) ** (1 / 5) ; g = np.where(r > 1.6, 1, g + (1 - g) * st(r, 1.0, 1.6)); w = body * st(z, 60, 72) * (1 - st(z, 108, 116)); D += q * ((g - 1) * w * big)[:, None]; D[:, 2] -= big * w * fr * 2.4 * np.exp(-((z - 86) / 9.) ** 2)
    up = np.exp(-((z - 110) / 8.) ** 2) * body; D[:, 0] += rad[:, 0] * up * 1.5 * big; D[:, 1] += rad[:, 1] * up * (1.2 + 1.4 * fr) * big
    nk = np.exp(-((z - 123.5) / 4.6) ** 2) * (1 - st(ax, 7, 11)); D[:, 0] += rad[:, 0] * nk * 1.9 * big; D[:, 1] += np.where(y > 0, 1.9, .9) * rad[:, 1] * nk * big + nk * st(y, 1, 5) * 1.7 * big
    ck = np.exp(-((z - 132.2) / 3.4) ** 2) * st(ax, 1.4, 4.2) * st(y, -1, 3); D[:, 0] += np.sign(x) * ck * 1.25 * big; D[:, 1] += ck * .4 * big; jl = np.exp(-(((z - 127.6) / 2.) ** 2 + (x / 4.) ** 2)) * st(y, 1, 5); D[:, 1] += jl * 1.0 * big; D[:, 2] -= jl * .9 * big
    th = np.exp(-((z - 62) / 17.) ** 2) * (z < 84); cx = np.sign(x) * 8.2; q = nz(np.c_[x - cx, y - 1.]); D[:, 0] += q[:, 0] * th * 1.6 * big * (1 - st(-np.sign(x) * (x - cx), 3, 7)); D[:, 1] += q[:, 1] * th * 1.5 * big; cf = np.exp(-((z - 30) / 11.) ** 2); D[:, 0] += q[:, 0] * cf * .9 * big; D[:, 1] += q[:, 1] * cf * .9 * big
    arm = st(ax, 15.5, 20) * (z > 60); s_ = np.clip((ax - 17) / 13, 0, 1); 
    for sg in (1, -1):       # the arms and hands puffed: each round its own middle line
        k = (np.sign(x) == sg) & (arm > 0)
        if k.any(): b = np.round(z[k] / 3).astype(int); u, i = np.unique(b, return_inverse=True); n_ = np.bincount(i); c = np.stack([np.bincount(i, x[k]) / n_, np.bincount(i, y[k]) / n_], 1)[i]; q = np.c_[x[k], y[k]] - c; f = arm[k] * np.interp(z[k], [68, 78, 84, 100, 112, 118], [.12, .16, .42, .42, .30, 0]) * big; D[k, 0] += q[:, 0] * f; D[k, 1] += q[:, 1] * f
    return V + D
def swell(V):
    """the boils stand up off the skin"""
    o = np.zeros_like(V)
    for c0, r, ripe, n in boils(): d = np.linalg.norm(V - c0, axis=1) / (r * 1.15); k = d < 1; o[k] = np.maximum(np.linalg.norm(o[k], axis=1), (.50 * r + .15) * np.sqrt(1 - d[k] ** 2))[:, None] * n
    return o
def tuck(V):
    """the belly's skin goes in under the torn shirt's edge, all round"""
    k = np.clip((.22 - opening(V)) / .34, 0, 1) * (V[:, 1] > 0) * (np.abs(V[:, 0]) < 13) * (V[:, 2] > 60) * (V[:, 2] < 114); k = k * k * (3 - 2 * k); q = warp(V) - np.array([0, -.5, 88.5]); return -nz(q) * (k * 5.5)[:, None]
def patch(a):
    """the body has no skin where the belt sat (z 80-88): the belly's own carried on down over it"""
    V, F = a['V'], a['F']; low = (np.abs(V[:, 0]) < 11) & (V[:, 1] > 0) & (V[:, 2] > 60) & (V[:, 2] < 86.5); F = F[~low[F].any(1)]; b = (np.abs(V[:, 0]) < 9.6) & (V[:, 1] > -.5) & (V[:, 2] > 87.6) & (V[:, 2] < 103); f = F[b[F].all(1)]; ix = np.unique(f); m = np.full(len(V), -1); m[ix] = len(V) + np.arange(len(ix)); zc = V[ix][:, 2].min(); V[ix[V[ix][:, 2] < zc + .7], 2] = zc; W_ = V[ix].copy(); W_[:, 2] = 2 * zc - W_[:, 2]
    for k in ('UV', 'Q', 'N'):
        if a.get(k) is not None: a[k] = np.vstack([a[k], a[k][ix]])
    a['V'] = np.vstack([V, W_]); a['F'] = np.vstack([F, m[f][:, ::-1]])
def belt(V):
    """the trousers' waist caught under the belly, not stretched over it"""
    k = st(V[:, 2], 64, 71); W_ = warp(V); q = (W_ - np.array([0, -.5, 0])) * [1, 1, 0]; return -nz(q) * (k * (3.2 + 2.2 * st(V[:, 1], 0, 6)))[:, None]
