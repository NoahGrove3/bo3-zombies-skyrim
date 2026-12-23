"""alchparts.py - the Alchemist Set's solid pieces (tools/alcharmour.py): the serpent's head and the corked vials of the bandolier, their sheet, and the set seen worn (look, reel)."""
import sys, pathlib
import numpy as np, cv2, doomarmour as D, bonekit as K, necroparts as NP
W = D.W; NP.W = W; D.SHEETS['bone'] = (2048, 1024); TILE = [(1036, 8), (1284, 8), (1532, 8), (1780, 8)]; TW, TH = 240, 700
NP.SOFT = ('hood', 'cowl', 'shawl', 'cloakb', 'skirtf', 'sidec', 'gamb', 'sleeve', 'legs', 'strap')
PROF = [(0, .02), (0, .70), (.035, .92), (.10, 1.), (.60, 1.), (.68, .88), (.73, .60), (.76, .52), (.79, .74), (.825, .74), (.84, .56), (.85, .56), (.93, .50), (.985, .46), (1., .30), (1., .02)]      # (along the vial, its radius: foot, belly, neck, lip, cork)
def seats(sex, wt):
    """(Dec 23: "a bunch of floating parts") where each vial sits: evenly along the bandolier as it is worn, square across it, its side against the leather -> [(foot, axis, length, out, side)]"""
    import alcharmour as A; P = next(p for p in A.pieces() if p['name'] == 'strap')['P']; m, n = P.shape[:2]; V = A.shape('strap', P.reshape(-1, 3), sex, wt).reshape(m, n, 3); C = V[m // 2]; o = []; d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[m // 2], axis=0), axis=1))]
    for L_, fr in ((A.VF, 1), (A.VB, 0)):
        near = lambda q: (lambda h, z: d[np.argmin(np.hypot(P[m // 2][:, 0] - h, P[m // 2][:, 2] - z) + 99 * ((P[m // 2][:, 1] > 0) != bool(fr)))])((-1 if fr else 1) * (q[0][0] + q[1][0]) / 2, (q[0][1] + q[1][1]) / 2)
        s0, s1 = near(L_[0]), near(L_[-1]); s1 = s0 + (s1 - s0 + d[-1] / 2) % d[-1] - d[-1] / 2
        for s_ in np.linspace(s0, s1, len(L_)):
            at = lambda v, ds=0.: np.array([np.interp((s_ + ds) % d[-1], d, V[int(round(v)), :, c]) for c in range(3)]); a, b = at(1), at(m - 2); a, b = (a, b) if a[2] > b[2] else (b, a); ax = (a - b) / np.linalg.norm(a - b); t = at(m // 2, .8) - at(m // 2, -.8); u = np.cross(ax, t); u /= np.linalg.norm(u); u *= np.sign(u @ (C[np.argmin(np.abs(d - s_ % d[-1]))] * [1, 1, 0]))
            sag = max(0., (at(m // 2) - (a + b) / 2) @ u); mid = (a + b) / 2 + u * (sag + .98); o.append((mid - ax * 2.65, ax, 5.5, u, np.cross(u, ax)))
    return o
def _grid(P, n, u, vv, name, two=False):
    h, w = P.shape[:2]; j = np.arange(h * w).reshape(h, w); f = np.stack([j[:-1, :-1], j[1:, :-1], j[1:, 1:], j[:-1, 1:]], -1).reshape(-1, 4); F = np.vstack([f[:, [0, 1, 2]], f[:, [0, 2, 3]]]); V, N = P.reshape(-1, 3), n.reshape(-1, 3)
    if (np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]) * N[F[:, 0]]).sum() < 0: F = F[:, ::-1]
    return dict(name=name, piece='bone', V=V, F=F, UV=np.dstack([u, vv]).reshape(-1, 2), N=N, src='cuirass', two=False, alpha=False)
def vials(sex, wt, light=True):
    o = []; q = np.array(PROF); nt = 12 if light else 20; t = np.linspace(-np.pi, np.pi, nt + 1); sw, sh = D.SHEETS['bone']
    for i, (B_, ax, L, o_, s) in enumerate(seats(sex, wt)):
        C = B_ + ax * (q[:, :1] * L * 1.06); P = C[:, None] + (np.cos(t)[None, :, None] * o_ + np.sin(t)[None, :, None] * s) * (q[:, 1] * .98)[:, None, None]; n = D.gnorm(P); n = n if (n * (P - C[:, None])).sum() > 0 else -n
        v = 1 - q[:, 0] * .97 - .015; x, y = TILE[i % 4]; u, vv = np.meshgrid((x + .5 + np.linspace(0, 1, nt + 1) * (TW - 1)) / sw, (y + .5 + v * (TH - 1)) / sh); o.append(_grid(P, n, u, vv, f'vial{i}'))
    return o
def loops(sex, wt):
    """each vial held by its own leather loop round its middle, its two ends sewn down on the strap"""
    o = []; t = np.linspace(-1.9, 1.9, 17); sw, sh = D.SHEETS['bone']; X = np.where(np.abs(t) > 1.45, np.sin(t) * (1 + (np.abs(t) - 1.45) * 1.5), np.sin(t)); Y = np.where(np.abs(t) > 1.45, np.maximum(np.cos(t), -.99) - (np.abs(t) - 1.45) * 1.3, np.cos(t))
    for i, (B_, ax, L, o_, s) in enumerate(seats(sex, wt)):
        C = B_ + ax * L * np.array([.30, .32, .46, .48])[:, None]; r = np.array([1.0, 1.10, 1.10, 1.0]); P = C[:, None] + (Y[None, :, None] * o_ + X[None, :, None] * s) * r[:, None, None]; n = D.gnorm(P); n = n if (n * (P - C[:, None])).sum() > 0 else -n
        u, vv = np.meshgrid((1040 + np.linspace(0, 1, 17) * 900) / sw, (730 + np.linspace(0, 1, 4) * 60) / sh); o.append(_grid(P, n, u, vv, f'vialL{i}'))
    return o
def serpent(sex, wt):
    import alcharmour as A; Z = np.load(W / 'serpent.npz'); V, F, N = np.array([-15., -5., 107]) + (Z['V'].astype(float) - [-15., -5., 107]) * 1.07 + [-1.5, 0, 2.3], Z['F'].astype(int), Z['N'].astype(float); sw, sh = D.SHEETS['bone']
    if (np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]) * N[F[:, 0]]).sum() < 0: F = F[:, ::-1]
    return dict(name='serpent', piece='bone', V=A.shape('serpent', V, sex, wt), F=F, UV=Z['UV'] * [1024 / sw, 1024 / sh], N=N, src='cuirass', two=False, alpha=False)
HP = (1040, 812, 330, 200)
def handplate(sex):
    """the engraved plate over the back of each hand, moving with it"""
    n = NP.nodes(sex); o = []; at = lambda b: np.array(n[b]['g'][10:13]); HV = D.hands(sex, 1)[0]; sw, sh = D.SHEETS['bone']; k = 1. if sex == 'm' else .9
    for S, sg in (('R', 1), ('L', -1)):
        W0, a, b, m = [at(f'NPC {S} {q}') for q in (f'Hand [{S}Hnd]', f'Finger10 [{S}F10]', f'Finger40 [{S}F40]', f'Finger20 [{S}F20]')]; al = (a + b) / 2 - W0; Ln = np.linalg.norm(al); al /= Ln; ac = a - b; ac -= al * (ac @ al); ac /= np.linalg.norm(ac); up = np.cross(al, ac); up *= np.sign(up[0] * sg)
        v = np.linspace(-.12, 1.02, 16); u = np.linspace(-1, 1, 15); hw = 2.95 * k * np.interp(v, [-.12, .3, .9, 1.02], [.88, 1, .98, .90]); c0 = W0 + (a + b) / 2 * 0
        P = np.array([[W0 + al * (v_ * Ln + .55 * (1 - abs(u_)) * (v_ > .9) * k) + ac * (u_ * w_ + .15) for u_ in u] for v_, w_ in zip(v, hw)]); lift = np.zeros(P.shape[:2])
        for i in range(P.shape[0]):
            for j in range(P.shape[1]): d = HV - P[i, j]; h = d @ up; l = np.linalg.norm(d - h[:, None] * up, axis=1); q = (l < 1.5) & (np.abs(h) < 3.2); lift[i, j] = h[q].max() if q.any() else np.nan
        from scipy.ndimage import generic_filter; f = np.where(np.isnan(lift), np.nanmedian(lift), lift); f = cv2.dilate(f.astype(np.float32), np.ones((3, 3))); f = cv2.GaussianBlur(f, (0, 0), 1.3, borderType=cv2.BORDER_REPLICATE); f = f - (.55 * np.abs(u) ** 3)[None]; P = P + up * (f + .26)[..., None]
        nn = D.gnorm(P); nn = nn if (nn @ up).sum() > 0 else -nn; x, y, w, h_ = HP; U, V_ = np.meshgrid((x + 1 + (u if sg else -u) * .5 * (w - 2) + .5 * (w - 2)) / sw, (y + 1 + np.linspace(0, 1, 16) * (h_ - 2)) / sh); i = np.arange(240).reshape(16, 15); q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); F = np.vstack([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]); V, N, UV = P.reshape(-1, 3), nn.reshape(-1, 3), np.dstack([U, V_]).reshape(-1, 2)
        for L in (i[0], i[-1], i[:, 0], i[:, -1]): b_ = len(V); V = np.vstack([V, V[L], V[L] - up * .75]); N = np.vstack([N, N[L], N[L]]); rim = np.array([(x + 14) / sw, (y + 6) / sh]); w_ = np.linspace(0, 1, len(L))[:, None] * [40 / sw, 0]; UV = np.vstack([UV, rim + w_, rim + w_ + [0, 5 / sh]]); a_ = np.arange(len(L) - 1); kk = len(L); F = np.vstack([F, np.c_[b_ + a_, b_ + a_ + 1, b_ + kk + a_ + 1], np.c_[b_ + a_, b_ + kk + a_ + 1, b_ + kk + a_]])
        if (np.cross(V[F[:392, 1]] - V[F[:392, 0]], V[F[:392, 2]] - V[F[:392, 0]]) @ up).sum() < 0: F = F[:, ::-1]
        o.append(dict(name=f'handplate{S}', piece='bone', V=V, F=F, UV=UV, N=N, src='cuirass', two=False, alpha=False, bone=f'NPC {S} Hand [{S}Hnd]', nif='gauntlets'))
    return o
_g = NP._g
def geometry(sex='m', wt=1., light=True):
    G = _g(sex, wt, light)
    for g in G:                                                                # (his left sleeve stops low under the serpent, so its open jaws have air in them)
        if g['name'] == 'sleeve_r': V = g['V']; k = V[:, 2] > 98.5; V[k, 2] = 98.5 + (V[k, 2] - 98.5) * .36
    return G + [serpent(sex, wt)] + vials(sex, wt, light) + loops(sex, wt) + handplate(sex)
D.geometry = NP.geometry = geometry
def vialtile(sd):
    """a corked glass vial unrolled, foot at the bottom: thick green glass, the brew in it to three quarters with a line of light at its top, bubbles, wax and wire at the neck, cork"""
    r = np.random.default_rng(sd); u = np.linspace(-1, 1, TW)[None]; q = np.linspace(1, 0, TH)[:, None]; P = np.dstack([np.broadcast_to(np.cos(u * np.pi) * 1.1, (TH, TW)), np.broadcast_to(np.sin(u * np.pi) * 1.1, (TH, TW)), np.broadcast_to(q * 6, (TH, TW)) + sd * 9]); n1, n2 = K.noise(P, .7, sd), K.noise(P, 3., sd + 1); lev = .56 + .02 * n1
    liq = np.clip((lev - q) / .012, 0, 1); glow = liq * (.55 + .28 * n1 + .14 * n2) * (.55 + .45 * np.clip(q / .3, 0, 1)); men = np.exp(-((q - lev) / .008) ** 2); c = np.array([.035, .06, .03]) * (1 + .2 * n1)[..., None] + np.array([.045, .27, .085]) * np.clip(glow, 0, 1)[..., None] + (np.array([.20, .62, .34]) * men[..., None] * .6)
    for _ in range(26): cx, cy, a = r.uniform(-1, 1), r.uniform(.06, .52), r.uniform(2, 5); d = np.hypot((u - cx) * TW / 2, (q - cy) * TH); c += (np.exp(-((d - a) / 1.) ** 2) * .22 * (q < lev))[..., None] * np.array([.6, 1, .7])
    for cx, k in ((-.12, .55), (.18, .25), (.85, .3)): c += (np.exp(-((u - cx) / .022) ** 2) * k * (q > .08) * (q < .64) * (.7 + .3 * n1))[..., None] * np.array([.85, 1., .9]) * .55
    wire = ((q > .715) & (q < .80)); tw = .5 + .5 * np.sin(q * 520 + u * 3); c = np.where(wire[..., None], (np.array([.10, .19, .25]) * (.45 + .9 * tw + .2 * n2)[..., None]), c); cork = q > .832; c = np.where(cork[..., None], np.array([.16, .27, .38]) * (1 + .28 * n2 + .2 * n1 - .7 * (K.noise(P, 6, sd + 2) > 1.4))[..., None], c)
    H = np.where(wire, tw * .02, 0) + np.where(cork, .012 * n2, 0) + .004 * n1; rn = np.clip(glow, 0, 1) * .75 + men * .6; return np.clip(c, 0, 1).astype(np.float32), H.astype(np.float32), (np.clip(rn, 0, 1) * (~wire) * (~cork) * 255).astype(np.uint8)
def sheet():
    Z = np.load(W / 'serpent.npz'); d, n, r, e = [np.zeros((1024, 2048) + s, np.uint8) for s in ((4,), (3,), (), ())]; d[..., 3] = 255; n[:] = (255, 128, 128); d[:1024, :1024, :3] = Z['d']; n[:1024, :1024] = Z['n'][..., ::-1]; r[:1024, :1024] = Z['r']; e[:1024, :1024] = Z['e']
    for i, (x, y) in enumerate(TILE):
        c, H, g = vialtile(5 + i * 13); m = D.nmap(H, 2.); d[y:y + TH, x:x + TW, :3] = c * 255; n[y:y + TH, x:x + TW] = ((m * .5 + .5) * 255).astype(np.uint8)[..., ::-1]; r[y:y + TH, x:x + TW] = g
        for q in (d, n, r): q[y - 4:y + TH + 4, x - 4:x + TW + 4] = cv2.copyMakeBorder(q[y:y + TH, x:x + TW], 4, 4, 4, 4, cv2.BORDER_REPLICATE)
    U, V_ = np.meshgrid(np.arange(1012) * .02, np.arange(84) * .02); P = np.dstack([U, V_, V_ * 0]); a, b = K.noise(P, 1.2, 40), K.noise(P, 5, 41); ed = np.minimum(np.arange(84), 83 - np.arange(84))[:, None]; c = np.array([.05, .075, .10]) * (1 + .25 * a + .22 * b)[..., None] + np.exp(-((ed - 14) / 1.6) ** 2)[..., None] * (np.sin(U * 40) > -.2)[..., None] * np.array([.05, .08, .10]); d[718:802, 1032:2044, :3] = np.clip(c, 0, 1) * 255; n[718:802, 1032:2044] = ((D.nmap((.01 * b).astype(np.float32), 2.) * .5 + .5) * 255).astype(np.uint8)[..., ::-1]
    x, y, w, h = HP; hh, zz = np.meshgrid(np.linspace(-6.9, .5, w), np.linspace(68.6, 62.7, h)); q = [np.asarray(D.tap('side', hh.astype(np.float32), zz.astype(np.float32), k)) for k in ('img', 'run', 'd')]; L = D.L_(q[0]); d[y:y + h, x:x + w, :3] = np.clip(q[0], 0, 1) * 255; n[y:y + h, x:x + w] = ((D.nmap((L - cv2.GaussianBlur(L, (0, 0), 9)).astype(np.float32), 1.4) * .5 + .5) * 255).astype(np.uint8)[..., ::-1]; r[y:y + h, x:x + w] = np.clip(cv2.GaussianBlur(L, (0, 0), 1) - cv2.GaussianBlur(L, (0, 0), 14) - .04, 0, .12) / .12 * 220
    for k, q in (('d', d), ('n', n), ('rune', r), ('edge', e)): cv2.imwrite(str(W / f'bone_{k}.png'), q)
sheets, body, look = NP.sheets, NP.body, NP.look
NP.SMOKE, NP.GLOW, NP.EDGE, NP.OVER, NP.LOW, NP.HIGH = (58, 128, 66), (.26, .92, .34), (.24, .74, .30), (.07, .21, .085), ('cloakb', 'sidec', 'sidec_r'), ('shawl', 'cowl', 'serpent')
NP.SUBS = ('Leaf bronze gone green, a serpent on the shoulder, corked vials', 'The engravings and the brews glow green', 'Green mist drifts off the cloth', 'The torn hems and bronze edges light up too')
def reel(): NP.reel()
