"""the Ironbound's armour: every plate its own forged piece - rolled edges, rivets that stand up, dents - hung on the bones, so each can be knocked off.
plates(m, warp) -> [dict(name, V, F, UV, Q, N, hp)] in the body's rest pose"""
import numpy as np, cv2
nz = lambda a: a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9); st = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def grid(P, close=False, flip=False):
    """a sheet of points (nu, nv, 3) -> faces"""
    a, b = P.shape[:2]; i = np.arange(a * b).reshape(a, b); j = np.roll(i, -1, 1) if close else i[:, 1:]; i_ = i if close else i[:, :-1]; F = np.vstack([np.c_[i_[:-1].ravel(), i_[1:].ravel(), j[:-1].ravel()], np.c_[j[:-1].ravel(), i_[1:].ravel(), j[1:].ravel()]]); return F[:, ::-1] if flip else F
def slab(P, N, th, roll=.55, close=False, uv0=(0, 0), k=1 / 38.):
    """a plate from its outer face: thickness, and a rolled bead round its edge. P, N (nu, nv, 3)"""
    a, b = P.shape[:2]; out = []; du = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[:, b // 2], axis=0), axis=1))]; dv = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[a // 2], axis=0), axis=1))]; UV = np.stack(np.meshgrid(dv, du), -1) * k + uv0; F = grid(P, close); s = np.einsum('ij,ij->', np.cross(P.reshape(-1, 3)[F[:, 1]] - P.reshape(-1, 3)[F[:, 0]], P.reshape(-1, 3)[F[:, 2]] - P.reshape(-1, 3)[F[:, 0]]), N.reshape(-1, 3)[F].mean(1)); F = F if s > 0 else F[:, ::-1]
    out.append((P.reshape(-1, 3), F, UV.reshape(-1, 2), N.reshape(-1, 3))); I = P - N * th; out.append((I.reshape(-1, 3), F[:, ::-1], UV.reshape(-1, 2) + .37, -N.reshape(-1, 3)))
    edges = [(P[0], N[0], 1), (P[-1], N[-1], 1)] if close else [(np.concatenate([P[0, :-1], P[:-1, -1], P[-1, :0:-1], P[:0:-1, 0]]), np.concatenate([N[0, :-1], N[:-1, -1], N[-1, :0:-1], N[:0:-1, 0]]), 1)]
    for E, En, _ in edges:       # the bead
        t = nz(np.roll(E, -1, 0) - np.roll(E, 1, 0)); c = E - En * th * .35; sd = nz(np.cross(t, En)); q = np.linspace(0, 2 * np.pi, 9)[:-1]; R = roll * .5; T = c[:, None] + R * (np.cos(q)[None, :, None] * En[:, None] + np.sin(q)[None, :, None] * sd[:, None]); n = nz(T - c[:, None]); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(E, axis=0), axis=1))]; T2, n2, L2 = np.concatenate([T, T[:1]]), np.concatenate([n, n[:1]]), np.r_[L, L[-1] + 1]; f = grid(T2, True); s = np.einsum('ij,ij->', np.cross(T2.reshape(-1, 3)[f[:, 1]] - T2.reshape(-1, 3)[f[:, 0]], T2.reshape(-1, 3)[f[:, 2]] - T2.reshape(-1, 3)[f[:, 0]]), n2.reshape(-1, 3)[f].mean(1)); out.append((T2.reshape(-1, 3), f if s > 0 else f[:, ::-1], np.stack([np.tile(L2[:, None], (1, 8)), np.tile(np.arange(8) * .12, (len(L2), 1))], -1).reshape(-1, 2) * k + .1, n2.reshape(-1, 3)))
    return join(out)
def join(L):
    b = 0; V, F, U, N = [], [], [], []
    for v, f, u, n in L: V.append(v); F.append(f + b); U.append(u); N.append(n); b += len(v)
    return np.vstack(V), np.vstack(F), np.vstack(U), np.vstack(N)
def rivet(p, n, r=.42):
    t, a = np.linspace(0, np.pi / 2, 5), np.linspace(0, 2 * np.pi, 11)[:-1]; u = nz(np.cross(n, [.31, .52, .79])); w = np.cross(n, u); d = np.cos(t)[:, None, None] * n * .72 + np.sin(t)[:, None, None] * (np.cos(a)[None, :, None] * u + np.sin(a)[None, :, None] * w); V = p + r * d; f = grid(V, True); nn = nz(d); s = np.einsum('ij,ij->', np.cross(V.reshape(-1, 3)[f[:, 1]] - V.reshape(-1, 3)[f[:, 0]], V.reshape(-1, 3)[f[:, 2]] - V.reshape(-1, 3)[f[:, 0]]), nn.reshape(-1, 3)[f].mean(1)); return V.reshape(-1, 3), f if s > 0 else f[:, ::-1], np.zeros((50, 2)) + [.62, .13] + V.reshape(-1, 3)[:, :2] * .02, nn.reshape(-1, 3)
def pnorm(P, out):
    a, b = np.gradient(P, axis=0), np.gradient(P, axis=1); n = nz(np.cross(a, b)); return n * np.sign((n * out).sum(-1).mean() or 1)
class Body:
    def __init__(s, V, F, Q, names, G):
        s.V, s.Q, s.names = V, Q, names; s.at = lambda k: G[next(i for i, n in enumerate(names) if k in n)][:3, 3]; s.ix = lambda k: next(i for i, n in enumerate(names) if k in n)
    def ring(s, c, ax, th, half=1.6, lim=26., only=None, minr=0.):
        """how far the body reaches from c, square to ax, at the angles th (from `front` round); smoothed"""
        d = s.V - c; h = np.abs(d @ ax) < half; h &= np.linalg.norm(d, axis=1) < lim
        if only is not None: h &= only(s.V)
        d = d[h]; f = nz(np.array([0, 1., 0]) - ax * ax[1]); r_ = np.cross(f, ax); a = np.arctan2(d @ r_, d @ f); L = np.hypot(d @ r_, d @ f); o = np.array([np.max(L[np.abs(np.angle(np.exp(1j * (a - t)))) < .20], initial=minr) for t in th]); return o, f, r_
def tube(B, a, b, t0, t1, off, th, half=1.8, lim=16., only=None, nu=14, nv=44, flare=lambda u: 0., amp=lambda u, t: 0., roll=.6, rivets=(), k0=0., mn=0., eased=1.6):
    """a plate wrapped round a limb from a to b, over the angles t0..t1 (0 his front, + his right)"""
    from scipy.ndimage import gaussian_filter
    ax = nz(b - a); T = np.linspace(t0, t1, nv); U = np.linspace(0, 1, nu); R = np.zeros((nu, nv)); close = abs(t1 - t0 - 2 * np.pi) < 1e-6; T = np.linspace(t0, t1, nv + 1)[:-1] if close else T
    for i, u in enumerate(U): R[i], f, r_ = B.ring(a + (b - a) * u, ax, T, half, lim, only, mn)
    R = np.maximum(R, np.median(R) * .72); R = gaussian_filter(R, (eased, 3.2), mode=('nearest', 'wrap' if close else 'nearest')); P = np.zeros((nu, len(T), 3))
    for i, u in enumerate(U): q = R[i] + off + flare(u) + np.array([amp(u, t) for t in T]); P[i] = a + (b - a) * u + (np.cos(T)[:, None] * f + np.sin(T)[:, None] * r_) * q[:, None]
    out = np.cos(T)[None, :, None] * f + np.sin(T)[None, :, None] * r_; N = pnorm(np.concatenate([P[:, -1:], P, P[:, :1]], 1), np.concatenate([out[:, -1:], out, out[:, :1]], 1))[:, 1:-1] if close else pnorm(P, out); L = [slab(P, N, th, roll, close, (k0, k0 * 1.7))]
    for ru, rt in rivets: i, j = min(int(ru * (nu - 1) + .5), nu - 1), np.argmin(np.abs(np.angle(np.exp(1j * (T - rt))))); L.append(rivet(P[i, j], N[i, j]))
    return join(L)
def dome(c, up, fr, rx, ry, rz, u0, u1, t0, t1, th=.5, nu=16, nv=40, roll=.6, rivets=(), k0=0., pw=1.):
    """a cap: part of an ellipsoid round `up`"""
    up = nz(up); fr = nz(fr - up * (fr @ up)); rt = np.cross(fr, up); U, T = np.linspace(u0, u1, nu), np.linspace(t0, t1, nv); u, t = np.meshgrid(U, T, indexing='ij'); s = np.sin(u) ** pw; P = c + (rx * s * np.sin(t))[..., None] * rt + (ry * s * np.cos(t))[..., None] * fr + (rz * np.cos(u))[..., None] * up; N = pnorm(P, nz(P - c)); L = [slab(P, N, th, roll, False, (k0, k0))]
    for ru, rt_ in rivets: i, j = int(ru * (nu - 1) + .5), np.argmin(np.abs(T - rt_)); L.append(rivet(P[i, j], N[i, j]))
    return join(L)
def plates(V, F, Q, names, G):
    B = Body(V, F, Q, names, G); at = B.at; o = []; pi = np.pi; nb = len(names); mir = lambda v: v * [-1, 1, 1]
    def add(name, m, w, hp=1):
        V, F, U, N = m; q = np.zeros((len(V), nb))
        for k, x in w.items(): q[:, B.ix(k)] = x
        o.append(dict(name=name, V=V, F=F, UV=U, N=N, Q=q, hp=hp))
    trunk = lambda P: np.abs(P[:, 0]) < 17.5; Z = np.array
    c = lambda z, y=0.: Z([0., y, z])
    keel = lambda u, t: 1.5 * np.exp(-(t / .30) ** 2) * (.4 + .6 * np.sin(pi * np.clip(u * 1.1, 0, 1)))
    ev = lambda a, b, n, u: [(u, x) for x in np.linspace(a, b, n)]
    add('breast', tube(B, c(117., 0), c(95.5, .5), -1.62, 1.62, 1.7, .55, lim=26, only=trunk, nu=26, nv=70, amp=lambda u, t: keel(u, t) + 1.1 * np.sin(pi * min(u * 1.15, 1)), roll=.9, rivets=ev(-1.4, 1.4, 9, .07) + ev(-1.45, 1.45, 11, .93)), {'Spn2': .75, 'Spn1': .25})
    add('back', tube(B, c(118., -1), c(95.5, 0), pi - 1.5, pi + 1.5, 1.7, .55, lim=26, only=trunk, nu=24, nv=60, amp=lambda u, t: .8 * np.sin(pi * u), roll=.9, rivets=ev(pi - 1.3, pi + 1.3, 8, .08) + ev(pi - 1.3, pi + 1.3, 9, .92), k0=.4), {'Spn2': .75, 'Spn1': .25})
    for i in range(4):       # the lames over belly and hips, each over the next
        z0, z1 = 97.5 - 6.6 * i, 89.2 - 6.6 * i; w = {'Spn0': .75, 'Pelvis [Pelv]': .25} if i == 0 else {'Pelvis [Pelv]': 1.}; 
        add(f'lame{i}', tube(B, c(z0, .5), c(z1, .5), -pi + .02, pi - .02, 1.5 + .55 * i, .45, lim=27, only=trunk, nu=8, nv=84, flare=lambda u, i=i: .9 * u + .4 * i * u, roll=.75, rivets=ev(-2.8, 2.8, 14, .84), k0=.2 * i + .1, mn=13.), w)
    add('gorget', tube(B, c(126.5, 0), c(116.5, -.5), -pi, pi, 1.6, .5, lim=12.5, nu=10, nv=56, flare=lambda u: 4.4 * u ** 2.2, roll=.85, rivets=ev(-2.8, 2.8, 9, .86), k0=.7), {'[Neck]': .25, 'Spn2': .75})
    h0 = Z([0, .3, 135.5]); hw = {'Head [Head]': 1.}
    # the great helm: a riveted barrel, its cross, the slit he looks out of
    L = []
    for t0, t1 in ((.10, 2 * pi - .10),): pass
    prof = lambda u: 9.0 + .9 * u - .5 * (1 - u) ** 3 * 4
    def shellz(z0, z1, a, b, off=0., nu=10, nv=60, th=.5, roll=.45, k0=0.):
        u, t = np.meshgrid(np.linspace(z0, z1, nu), np.linspace(a, b, nv), indexing='ij'); v = (146.5 - u) / 25.; r = prof(v) + off; fx = r * .90 * np.sin(t); fy = r * 1.08 * np.cos(t) + 1.1 * np.exp(-(np.angle(np.exp(1j * t)) / .22) ** 2); P = np.stack([fx, fy + .6, u], -1); return slab(P, pnorm(P, np.stack([np.sin(t), np.cos(t), 0 * t], -1)), th, roll, False, (k0, k0)), P
    a, _ = shellz(146.2, 139.9, -pi, pi, 0, 8, 90, k0=.15); b1, _ = shellz(136.9, 121.6, .16, 1.55, 0, 18, 40, k0=.3); b2, _ = shellz(136.9, 121.6, -1.55, -.16, 0, 18, 40, k0=.55); bk, _ = shellz(139.6, 120.6, 1.45, 2 * pi - 1.45, .12, 18, 70, k0=.75); no, P1 = shellz(144.5, 121.4, -.24, .24, .55, 22, 9, .55, .6, k0=.2); br, P2 = shellz(141.6, 139.2, -1.75, 1.75, .55, 4, 60, .5, .5, k0=.6); u, t = np.meshgrid(np.linspace(0, 1, 9), np.linspace(0, 2 * pi, 61), indexing='ij'); r = prof(.01) * u; P = np.stack([r * .90 * np.sin(t), r * 1.08 * np.cos(t) + .6, 146.2 + 1.5 * np.cos(u * pi / 2)], -1); top = slab(P, pnorm(P, np.zeros_like(P) + [0, 0, 1.]), .4, .3, False, (.5, .2)); rv = [rivet(P1[i, 4] + [0, .15, 0], Z([0, 1., 0]), .36) for i in (2, 8, 12, 16, 20)] + [rivet(P2[2, j], nz(P2[2, j] * [1, 1, 0]), .34) for j in range(3, 58, 7)] + [rivet(Z([(prof(.06) + .1) * .90 * np.sin(q), (prof(.06) + .1) * 1.08 * np.cos(q) + .6, 145.]), Z([np.sin(q), np.cos(q), 0]), .34) for q in np.linspace(-pi, pi, 15)[:-1]]
    add('helm', join([a, b1, b2, bk, no, br, top, *rv]), hw, 2)
    for S, sg in (('L', -1.), ('R', 1.)):
        ua, fa, hd, cl = at(f'{S} UpperArm'), at(f'{S} Forearm ['), at(f'{S} Hand '), at(f'{S} Clavicle'); th, cf, ft = at(f'{S} Thigh'), at(f'{S} Calf'), at(f'{S} Foot'); arm = nz(fa - ua); out = nz(Z([sg, 0, .62])); armo = lambda P, sg=sg: P[:, 0] * sg > 11.; leg = lambda P, sg=sg: P[:, 0] * sg > -.5
        big = 1.18 if S == 'R' else 1.          # one shoulder built heavier than the other
        c0 = ua + Z([sg * .6, 0, .6]); fr = Z([0, 1., 0])
        add(S + 'pauldron', dome(c0, out, fr, 13.2 * big, 12.2 * big, 10.6 * big, .02, 1.32, -pi, pi, .6, 18, 64, .95, [(.90, x) for x in np.linspace(-2.8, 2.8, 11)], .3 if S == 'L' else .8), {f'{S} Clavicle': .55, f'{S} UpperArm': .45})
        for i in range(3): q0 = ua + arm * (2.2 + 4.0 * i); add(f'{S}spaul{i}', tube(B, q0, q0 + arm * 6.4, -2.6 + sg * .5, 2.6 + sg * .5, 2.7 * big - .35 * i, .45, lim=15, only=armo, nu=7, nv=46, flare=lambda u: .8 * u, roll=.65, rivets=ev(-2.1 + sg * .5, 2.1 + sg * .5, 6, .82), k0=.13 * i), {f'{S} UpperArm': 1.})
        a_, L_ = nz(hd - fa), np.linalg.norm(hd - fa); add(S + 'elbow', dome(fa + nz(Z([sg * .25, -1., -.1])) * .4, nz(Z([sg * .35, -1, -.05])), arm, 6.0, 6.6, 6.2, .02, 1.30, -pi, pi, .45, 11, 40, .65, [(.86, x) for x in np.linspace(-2.7, 2.7, 7)], .5), {f'{S} UpperArm': .5, f'{S} Forearm [': .5})
        add(S + 'vambrace', tube(B, fa + a_ * 3.6, hd - a_ * .2, -pi, pi, 1.25, .45, lim=12, only=armo, nu=16, nv=48, flare=lambda u: 1.9 * u ** 3 + .5 * (1 - u) ** 4, roll=.75, rivets=ev(-2.7, 2.7, 6, .12) + ev(-2.7, 2.7, 6, .80), k0=.27), {f'{S} Forearm [': 1.})
        ha, mid = hd, at(f'{S} Finger20'); hdir = nz(mid - ha); sd = np.cross(hdir, arm); k5, thb = at(f'{S} Finger40'), at(f'{S} Finger00'); wd = nz(at(f'{S} Finger10') - k5); bn = nz(np.cross(wd, hdir)); bn = bn * (np.sign(-(at(f'{S} Finger22') - mid) @ bn) or 1)
        add(S + 'hand', dome(ha + hdir * 4.2 - bn * .2, bn, hdir, 5.4, 7.6, 4.0, .02, 1.42, -pi, pi, .4, 10, 40, .6, [(.8, x) for x in np.linspace(-2.6, 2.6, 7)], .35), {f'{S} Hand ': 1.})
        d = nz(cf - th); add(S + 'cuisse', tube(B, th + d * 9, cf - d * 5.2, -1.75 + sg * .25, 1.75 + sg * .25, 1.5, .5, lim=16, only=leg, nu=16, nv=48, roll=.8, amp=lambda u, t: .6 * np.exp(-(t / .4) ** 2), rivets=ev(-1.4 + sg * .25, 1.4 + sg * .25, 6, .08) + ev(-1.4 + sg * .25, 1.4 + sg * .25, 6, .92), k0=.4), {f'{S} Thigh': 1.})
        add(S + 'knee', dome(cf + Z([0, .8, .4]), Z([sg * .05, 1., .06]), Z([0, 0, 1.]), 7.2, 7.6, 7.4, .02, 1.30, -pi, pi, .5, 12, 44, .7, [(.86, x) for x in np.linspace(-2.7, 2.7, 9)], .2), {f'{S} Thigh': .5, f'{S} Calf': .5})
        d = nz(ft - cf); add(S + 'greave', tube(B, cf + d * 5., ft - d * 2.6, -2.5, 2.5, 1.25, .45, lim=12, only=leg, nu=18, nv=50, roll=.7, amp=lambda u, t: .7 * np.exp(-(t / .28) ** 2), flare=lambda u: 1.0 * u ** 5, rivets=ev(-2.1, 2.1, 6, .07) + ev(-2.1, 2.1, 6, .92), k0=.6), {f'{S} Calf': 1.})
        # the foot, in three lames
        tz = at(f'{S} Toe0'); fd = nz((tz - ft) * [1, 1, 0])
        for i in range(3): c_ = ft * [1, 1, 0] + fd * (1.5 + 5.6 * i) + Z([0, 0, .3]); u, t = np.meshgrid(np.linspace(0, 1, 6), np.linspace(-1.62, 1.62, 26), indexing='ij'); w_, hh = 5.6 + .5 * (i == 1) - 1.1 * u * (i == 2), (8.4 - 2.2 * i) - 1.4 * u - 1.2 * u * u * (i == 2); sd = np.cross(fd, [0, 0, 1.]); P = c_ + (u * 7.2)[..., None] * fd + (w_ * np.sin(t))[..., None] * sd + (np.maximum(hh * np.cos(t), 0))[..., None] * Z([0, 0, 1.]); add(f'{S}sabaton{i}', slab(P, pnorm(P, P - c_), .35, .5, False, (.3 * i, .1)), {f'{S} Foot': 1.} if i < 2 else {f'{S} Toe0': 1.})
    return o
def iron(n=2048, seed=4):
    """old black iron: hammered, pitted, rust in the hollows and running from it, bright scars where it's been struck -> (BGR + gloss, normals)"""
    r = np.random.default_rng(seed); ns = lambda f, p=1.: (lambda q: cv2.resize(np.pad(q, ((0, 1), (0, 1)), mode='wrap'), (n + n // f, n + n // f), interpolation=cv2.INTER_CUBIC)[:n, :n])(r.random((f, f)).astype('f4'))
    fb = lambda f, k=5: sum((ns(f * 2 ** i) - .5) * .55 ** i for i in range(k)) * 2; a, b, c, d = fb(4), fb(7), fb(20), fb(90, 3); h = np.zeros((n, n), 'f4')
    for _ in range(900): x, y, q, dd = r.integers(0, n), r.integers(0, n), r.uniform(14, 46), r.uniform(.3, 1.); m = int(q * 2); yy, xx = np.mgrid[-m:m, -m:m]; g = -dd * np.exp(-(xx ** 2 + yy ** 2) / (2 * (q * .6) ** 2)) * 1.3; h[np.ix_((np.arange(-m, m) + y) % n, (np.arange(-m, m) + x) % n)] += g.astype('f4')
    pit = np.clip(c * 1.6 + d * .8 - .45, 0, 1); fr = fb(36, 5); rust = np.clip(a * 1.5 + b * 1.3 + c * .7 + fr * .55 + pit * .35 - .16 * h - .62, 0, 1); scar = np.zeros((n, n), np.uint8)
    for _ in range(150): x, y, t, L = r.integers(0, n), r.integers(0, n), r.normal(.6, .7), r.uniform(15, 170) * r.random() ** 1.5; cv2.line(scar, (x, y), (int(x + L * np.cos(t)), int(y + L * np.sin(t))), int(r.integers(60, 210)), int(r.integers(1, 3)), cv2.LINE_AA)
    sc = cv2.GaussianBlur(scar, (0, 0), .8).astype('f4') / 255; col = np.array([47, 45, 43.]) * (1 + .30 * a + .22 * b + .13 * c + .08 * fr + .06 * d)[..., None]; rc = np.array([17, 26, 38.]) * (1 + .4 * b + .22 * d)[..., None]; rl = np.array([21, 34, 53.]) * (1 + .4 * d)[..., None]; rc = rc + (rl - rc) * np.clip(c * 1.6, 0, 1)[..., None]; col = col + (rc - col) * (np.clip(rust * 1.3, 0, 1) * .80)[..., None]; k = (sc * (1 - .6 * rust))[..., None]; col = col + (np.array([150, 152, 150.]) - col) * k * .7; col *= (1 + .05 * h)[..., None]
    H = .9 * h - 1.1 * pit + .30 * rust * (1 + .6 * d) - .8 * sc + .10 * d; H = cv2.GaussianBlur(H.astype('f4'), (0, 0), .9); dx, dy = cv2.Sobel(H, 5, 1, 0) / 8 * 3.4, cv2.Sobel(H, 5, 0, 1) / 8 * 3.4; N = np.dstack([-dx, dy, np.ones_like(H)]); N /= np.linalg.norm(N, axis=2, keepdims=True); gl = np.clip(.62 - .60 * rust + .5 * sc, .04, 1); return np.dstack([np.clip(col, 0, 255), 255 - 110 * gl]).astype(np.uint8), ((N * .5 + .5) * 255).astype(np.uint8)
def brute(V):
    """the man inside: a slab of a back, arms like a smith's, a short neck"""
    V = V.copy(); x, y, z = V.T; ax = np.abs(x); sg = np.sign(x); D = np.zeros_like(V); trunk = 1 - st(ax, 13, 18); rad = nz(np.c_[x, y + 1.]); t = np.clip(np.exp(-((z - 108) / 13.) ** 2), 0, 1) * trunk; D[:, :2] += rad * (t * 3.6)[:, None]; b = np.exp(-((z - 88) / 10.) ** 2) * trunk; D[:, :2] += rad * (b * 2.8)[:, None]
    D[:, 0] += sg * st(ax, 8, 16) * st(z, 70, 84) * 0; nk = np.exp(-((z - 123) / 5.) ** 2) * (1 - st(ax, 8, 13)); D[:, :2] += rad * (nk * 1.9)[:, None]; trap = np.exp(-((z - 119) / 4.) ** 2) * np.exp(-((ax - 8) / 5.) ** 2); D[:, 2] += trap * 2.6
    p0, p1, p2 = [np.array(q) for q in ((17., -1.5, 112.), (24.5, -2.6, 92.5), (31., 5., 80.))]; X_ = np.c_[ax, y, z]
    for a, c, w in ((p0, p1, 1.75), (p1, p2, 1.35)): ab = c - a; u = np.clip((X_ - a) @ ab / (ab @ ab), 0, 1); q = X_ - (a + u[:, None] * ab); k = st(ax, 14.5, 18.5) * np.exp(-(np.linalg.norm(q, axis=1) / 9.) ** 4) * w * (.55 + .45 * np.sin(np.pi * np.clip(u, .05, .95))) * ((((X_ - a) @ ab / (ab @ ab)) > -.25) & (((X_ - a) @ ab / (ab @ ab)) < 1.05)); q = nz(q); D += np.c_[q[:, 0] * sg, q[:, 1], q[:, 2]] * k[:, None]
    q = nz(np.c_[ax - 8., y - 1.]); th = np.exp(-((z - 60) / 18.) ** 2) * (z < 82); D[:, 0] += sg * q[:, 0] * th * 1.7 * np.where(ax < 5, .3, 1); D[:, 1] += q[:, 1] * th * 1.7; cf = np.exp(-((z - 30) / 12.) ** 2); D[:, 0] += sg * q[:, 0] * cf * 1.0; D[:, 1] += q[:, 1] * cf * 1.; wr = np.array([32.8, 10.3, 79.3]); hk = st((X_ - wr) @ nz(np.array([.38, .60, -.70])), -1.5, 3.) * (ax > 24); g = (X_ - wr) * .16 * hk[:, None]; D += np.c_[g[:, 0] * sg, g[:, 1], g[:, 2]]; return V + D
