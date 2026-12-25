"""our own enemies' motion on the draugr's skeleton (84 bones): every pose built from where the feet, hands, hips and head are, so feet plant and nothing slides.
pose(channels) -> world matrices; idle/walk/run(t) loops; ATTACKS keyed moves. Angles in degrees: (forward, to his right, to his left turn)"""
import numpy as np
from scipy.interpolate import PchipInterpolator, CubicSpline
R_ = lambda ax, d: (lambda c, s: {'x': np.array([[1, 0, 0], [0, c, -s], [0, s, c]]), 'y': np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]), 'z': np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])}[ax])(np.cos(np.radians(d)), np.sin(np.radians(d)))
def E3(v): return R_('z', v[2]) @ R_('x', -v[0]) @ R_('y', v[1])
nz = lambda a: a / max(np.linalg.norm(a), 1e-9)
class Rig:
    def __init__(s, names, par, G):
        s.names, s.par, s.G = names, par, G; s.ix = {n: i for i, n in enumerate(names)}; s.L = np.array([G[i] if p < 0 else np.linalg.inv(G[p]) @ G[i] for i, p in enumerate(par)]); s.inv = np.linalg.inv(G)
        b = lambda k: next(i for i, n in enumerate(names) if k in n); s.b = {k: b(v) for k, v in dict(com='COM', pel='Pelvis [Pelv]', s0='Spn0', s1='Spn1', s2='Spn2', neck='[Neck]', head='Head [Head]', jaw='[Jaw]').items()}
        for S in 'LR':
            for k, v in dict(th='Thigh', cf='Calf', ft='Foot', toe='Toe0', cl='Clavicle', ua='UpperArm', fa='Forearm [', hd='Hand ').items(): s.b[S + k] = next(i for i, n in enumerate(names) if n.startswith(f'NPC {S} {v}'))
            s.b[S + 'f'] = [[next(i for i, n in enumerate(names) if n.startswith(f'NPC {S} Finger{a}{c}')) for c in range(3)] for a in range(5)]
    def pose(s, c):
        G, b, par = s.G, s.b, s.par; W = [None] * len(par); D = {}; get = lambda k, d=(0, 0, 0): np.asarray(c.get(k, d), float)
        sp = get('sp'); D[b['s0']] = E3(sp * .3); D[b['s1']] = E3(sp * .33); D[b['s2']] = E3(sp * .37 + get('ch')); nk = get('nk'); D[b['neck']] = E3(nk); D[b['head']] = E3(get('hd')); D[b['jaw']] = R_('x', -float(c.get('jaw', 0))); D[b['com']] = E3(get('pr'))
        for S, q in (('L', -1), ('R', 1)):
            cl = get(S + 'cl'); D[b[S + 'cl']] = R_('y', -q * cl[0]) @ R_('z', q * cl[1]); cu = np.atleast_1d(c.get(S + 'c', 15.)); sprd = float(c.get(S + 'sp', 0))
            hd = G[b[S + 'hd']][:3, 3]; mid = G[b[S + 'f'][2][0]][:3, 3]; along = nz(mid - hd); side = nz(G[b[S + 'f'][1][0]][:3, 3] - G[b[S + 'f'][4][0]][:3, 3]); palm = nz(np.cross(along, side)) * q; ax = side * q
            rot = lambda a, d: (lambda K, r: np.eye(3) + np.sin(r) * K + (1 - np.cos(r)) * K @ K)(np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]]), np.radians(d))
            for j, f in enumerate(b[S + 'f']):
                k = float(cu[min(j, len(cu) - 1)]) * (.45 if j == 0 else 1. + .06 * j)
                for l, i in enumerate(f): D[i] = rot(ax, -q * k * (.7, 1., .8)[l]) @ (rot(palm, (j - 2.2) * sprd) if l == 0 else np.eye(3))
        carry = {}
        def put(i, rot=None, pos=None):
            p = par[i]; M = W[p] @ s.L[i] if p >= 0 else s.G[i].copy(); cr = carry[p] if p >= 0 else np.eye(3); r = cr @ D[i] if i in D else cr
            if rot is not None: r = rot
            M[:3, :3] = r @ G[i][:3, :3]
            if pos is not None: M[:3, 3] = pos
            W[i] = M; carry[i] = r
        limb = {}
        for S in 'LR': limb[b[S + 'th']] = (S, 0); limb[b[S + 'ua']] = (S, 1)
        fixed = {}
        for i in range(len(par)):
            if i == b['com']: put(i, pos=G[i][:3, 3] + get('p')); continue
            if i in fixed: put(i, rot=fixed[i]); continue
            put(i)
            if i in limb:
                S, arm = limb[i]; q = 1 if S == 'R' else -1; j, k = (b[S + 'fa'], b[S + 'hd']) if arm else (b[S + 'cf'], b[S + 'ft']); a0, a1, a2 = [G[n][:3, 3] for n in (i, j, k)]; l1, l2 = np.linalg.norm(a1 - a0), np.linalg.norm(a2 - a1); o = W[i][:3, 3]
                if arm: h = get(S + 'h', (14, 12, -40)); C = carry[b['s2']]; tg = o + C @ np.array([q * h[0], h[1], h[2]]); e = get(S + 'e', (1, -.6, -.5)); pole = C @ np.array([q * e[0], e[1], e[2]])
                else: f = get(S + 'f', (0, 0, 0, 0, 0)); tg = a2 + np.array([q * f[0], f[1], f[2]]); kn = float(c.get(S + 'k', 8)); pole = np.array([q * np.sin(np.radians(kn + f[4] * .5)), np.cos(np.radians(kn + f[4] * .5)), .1])
                v = tg - o; L_ = np.linalg.norm(v); m = (l1 + l2) * .995; soft = m * .93; L2 = L_ if L_ < soft else soft + (m - soft) * (1 - np.exp(-(L_ - soft) / (m - soft))); L2 = max(L2, abs(l1 - l2) * 1.05); d = v / max(L_, 1e-6); ca = np.clip((l1 * l1 + L2 * L2 - l2 * l2) / (2 * l1 * L2), -1, 1); pp = nz(pole - d * (pole @ d)); el = o + d * l1 * ca + pp * l1 * np.sqrt(1 - ca * ca); wr = o + d * L2
                r0 = np.array([q * .3, -1, -.2]) if arm else np.array([0, 1., 0]); d0 = nz(a2 - a0); pr = a1 - (a0 + d0 * ((a1 - a0) @ d0)); pr = nz(pr) if np.linalg.norm(pr) > .5 else nz(r0 - d0 * (r0 @ d0)); hg0 = nz(np.cross(d0, pr)); hg = nz(np.cross(d, pp))
                fr = lambda x, h: np.stack([x, h, np.cross(x, h)], 1); A = fr(nz(el - o), hg) @ fr(nz(a1 - a0), hg0).T; B = fr(nz(wr - el), hg) @ fr(nz(a2 - a1), hg0).T
                W[i][:3, :3] = A @ G[i][:3, :3]; carry[i] = A
                if arm: w_ = get(S + 'w'); tw = float(c.get(S + 't', 0)); ax = nz(a2 - a1); K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); rt = lambda g: np.eye(3) + np.sin(np.radians(g)) * K + (1 - np.cos(np.radians(g))) * K @ K; B2 = B @ rt(q * tw); fixed[j] = B; fixed[k] = B2 @ (lambda a, u, g: (lambda K2: np.eye(3) + np.sin(np.radians(g)) * K2 + (1 - np.cos(np.radians(g))) * K2 @ K2)(np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])))(nz(np.cross(ax, np.array([0, 0, 1.]))), 0, w_[0]) @ R_('z', q * w_[1]); D[next(n for n, x in enumerate(s.names) if x.startswith(f'NPC {S} ForearmTwist1'))] = rt(q * tw * .6); D[next(n for n, x in enumerate(s.names) if x.startswith(f'NPC {S} ForearmTwist2'))] = rt(q * tw * .25)
                else: fixed[j] = B; fixed[k] = R_('z', -q * f[4]) @ R_('x', f[3]); D[b[S + 'toe']] = R_('x', max(-f[3], 0) * .8)
        return np.array(W)
TAU = 2 * np.pi; S = lambda f, o=0.: np.sin(TAU * (f + o)); ease = lambda x: x * x * (3 - 2 * x)
def step(f, a, st, lift, heel, toe, drag=0., out=6., wide=0.):
    """one foot through the cycle: f 0 = it lands; st = how long it stays down; a = half its reach. -> (out, ahead, up, pitch, turned out)"""
    f = f % 1.
    ball = lambda p: (11 * (1 - np.cos(np.radians(p))) , 11 * np.sin(np.radians(max(-p, 0))))
    if f < st:
        u = f / st; y = a - 2 * a * u; p = toe * (1 - ease(min(u / .22, 1))) - heel * ease(np.clip((u - .55) / .45, 0, 1)); by, bz = ball(p) if p < 0 else (0, 0); return np.array([wide, y + by, bz + max(p, 0) * .06, p, out])
    u = (f - st) / (1 - st); v = 2 * a * (1 - st) / st; h = lambda u: (2 * u ** 3 - 3 * u ** 2 + 1) * -a + (u ** 3 - 2 * u ** 2 + u) * -v * .8 + (-2 * u ** 3 + 3 * u ** 2) * a + (u ** 3 - u ** 2) * -v * .8
    by, bz = ball(-heel); e = ease(min(u / .75, 1)); p = -heel * (1 - e) + toe * ease(np.clip((u - .45) / .55, 0, 1)); k = 1 - ease(min(u / .6, 1)); return np.array([wide + 1.5 * np.sin(np.pi * u), h(u) + by * k, bz * k + lift * np.sin(np.pi * u ** (.8 + drag)) ** 1.3 + toe * .06 * ease(u), p - drag * 14 * np.sin(np.pi * u), out + drag * 16 * np.sin(np.pi * min(u * 1.2, 1))])
def idle(t, T=4.):
    f = t / T; br = S(f * 2); return dict(p=(1.8 * S(f), 1.0 * S(f, .1), -3.2 - .5 * br), pr=(5, 2.0 * S(f), -3 + 2 * S(f, .2)), sp=(21 + 1.8 * br, -3 + 2.5 * S(f, .1), 5 + 3 * S(f, .15)), nk=(8, 5, 0), hd=(-10 + 2.5 * S(f, .3) + 1.2 * S(f * 3, .1), 13 + 3 * S(f, .28), -6 + 6 * S(f, .33)), jaw=11 + 3 * br + 2 * S(f * 3), Lf=(1, -4, 0, 0, 14), Rf=(2, 7, 0, 0, 20), Lh=(9 + S(f, .2), 9 + 1.5 * S(f, .25), -43 + .5 * br), Rh=(11 + S(f, .4), 19 + 2 * S(f, .4), -37 + br), Le=(.6, -1, -.1), Re=(.9, -.8, -.2), Lc=24 + 5 * S(f, .4), Rc=30 + 9 * S(f * 2, .3), Lcl=(-4, 3), Rcl=(2 + br, 3), Lw=(8, 0), Rw=(16 + 3 * br, 0), Rt=20, Lt=10)
WALK = dict(T=1.5, v=62.); RUN = dict(T=.66, v=250.)
def walk(t, T=WALK['T'], v=WALK['v']):
    f = (t / T) % 1.; f = f + .022 * S(f, .12); st = .63; a = v * T * st / 2; L, R = step(f, a, st, 7.5, 34, 13, 0, 9, .5), step(f + .53, a * .96, st, 3.2, 26, 5, 1., 17, 2.5)
    w = S(f, .02); b2 = S(f * 2, -.10)   # (w > 0: the weight's on the left)
    return dict(p=(-3.4 * w, 1.6 * S(f * 2, .1), -7.6 + 1.5 * b2 - 1.2 * S(f, .55)), pr=(8 + 1.5 * b2, 4.5 * S(f, .06) , 7 * S(f, .27)), sp=(27 + 3 * S(f * 2, -.22), -7 * S(f, .0) - 3, -10 * S(f, .22) + 6), nk=(7 + 2 * S(f * 2, -.3), 4 + 2 * S(f, -.1), 0), hd=(-19 + 3.5 * S(f * 2, -.38), 12 + 5 * S(f, -.14), -4 + 5 * S(f, .1)), jaw=15 + 4 * S(f, .3) + 2 * S(f * 2, .1),
        Lf=L, Rf=R, Lh=(8 + 2 * S(f, .1), 9 - 9 * S(f, .20), -43 + 2 * S(f * 2, .1)), Rh=(3 + 3 * S(f, .05), 39 + 3 * S(f, .3), -8 + 4.5 * S(f, .15) + 2 * S(f * 2, .3)), Le=(.7, -1, -.1), Re=(1, -.2, -.75), Lc=24 + 5 * S(f, .5), Rc=(20, 26 + 8 * S(f, .4), 34 + 8 * S(f, .45), 40 + 8 * S(f, .5), 46), Lcl=(-5 + 2 * S(f), 2), Rcl=(5 + 2 * S(f, .5), 8), Lw=(8 + 7 * S(f, .05), 0), Rw=(26 + 7 * S(f, .02), 0), Rt=35, Lt=5, Rsp=3)
def run(t, T=RUN['T'], v=RUN['v']):
    f = (t / T) % 1.; st = .36; a = v * T * st / 2; L, R = step(f, a, st, 21, 48, 4, 0, 5, -1.5), step(f + .5, a, st, 19, 48, 4, .15, 9, -1.); b2 = S(f * 2, -.30)
    return dict(p=(-1.6 * S(f, .07), 1.5 * S(f * 2), -8.5 + 3.3 * b2), pr=(17 + 2 * S(f * 2, .1), 4 * S(f, .12), 13 * S(f, .28)), sp=(25 + 4 * S(f * 2, -.12), -5 * S(f, .1), -20 * S(f, .25)), nk=(3, 3, 0), hd=(-30 + 4 * S(f * 2, -.3), 7 + 5 * S(f, -.05), 8 * S(f, .24)), jaw=24 + 5 * S(f * 2, .3),
        Lf=L, Rf=R, Lh=(5 + 3 * S(f, .3), 33 - 13 * S(f, .27), -9 - 9 * S(f, .20)), Rh=(5 - 3 * S(f, .3), 35 + 13 * S(f, .27), -5 + 9 * S(f, .20)), Le=(1, -.35, -.6), Re=(1, -.35, -.6), Lc=(18, 24 - 9 * S(f, .2), 30, 34, 38), Rc=(18, 24 + 9 * S(f, .2), 30, 34, 38), Lcl=(6, 6 - 8 * S(f, .27)), Rcl=(6, 6 + 8 * S(f, .27)), Lw=(24 - 12 * S(f, .1), 0), Rw=(24 + 12 * S(f, .1), 0), Lt=30, Rt=30, Lsp=5, Rsp=5, Lk=4, Rk=4)
# keyed moves: {channel: [(time, value)...]}; a channel not named keeps the stance; the body leads, the hands and head follow
STANCE = dict(p=(0, 0, -5), pr=(8, 0, 0), sp=(24, -3, 4), nk=(6, 4, 0), hd=(-16, 10, -2), jaw=15., Lf=(2, 8, 0, 0, 10), Rf=(3, -10, 0, 0, 18), Lh=(9, 20, -32), Rh=(8, 24, -28), Le=(1, -.5, -.5), Re=(1, -.5, -.5), Lc=28., Rc=28., Lcl=(0, 4), Rcl=(2, 5), Lw=(16, 0), Rw=(18, 0), Lt=20., Rt=20., Lsp=2., Rsp=2.)
def keyed(K, T, lag={}):
    out = {}
    for k, v0 in STANCE.items():
        v0 = np.atleast_1d(np.asarray(v0, float)); ks = [(0., v0)] + [(t, np.atleast_1d(np.asarray(v, float))) for t, v in K.get(k, [])] + [(T, v0)]; d = lag.get(k, 0.); t = np.array([0.] + [min(x[0] + d, T - .02) for x in ks[1:-1]] + [T]); Y = np.array([np.broadcast_to(x[1], v0.shape) if len(x[1]) == 1 else x[1] for x in ks]); t = np.maximum.accumulate(t + np.arange(len(t)) * 1e-6)
        out[k] = PchipInterpolator(np.r_[-.1, t, T + .1], np.vstack([Y[:1], Y, Y[-1:]])) if len(ks) > 2 else (lambda x, v0=v0: v0)
    def f(t):
        t = min(max(t, 0.), T); o = {k: (lambda a: a if len(a) > 1 else float(a[0]))(np.asarray(g(t))) for k, g in out.items()}; return o
    f.T = T; return f
# the rake: the right arm drawn high and back, the whole body thrown behind it, through to the left hip
rake = keyed(dict(p=[(.34, (3.5, -9, -8)), (.52, (-1, 8, -9)), (.66, (-4, 17, -13)), (.95, (-2, 11, -9))], pr=[(.32, (-3, 6, -22)), (.50, (14, -2, 12)), (.64, (20, -6, 30)), (.95, (13, -2, 16))], sp=[(.36, (4, 8, -30)), (.54, (27, -6, 14)), (.68, (41, -10, 27)), (1.0, (31, -5, 14))], hd=[(.36, (-10, -4, 26)), (.56, (-22, 8, -8)), (.72, (-36, 12, -26)), (1.05, (-20, 10, -8))], jaw=[(.34, 20), (.52, 38), (.74, 34), (1.0, 18)],
    Rh=[(.36, (17, -10, 26)), (.47, (15, 16, 30)), (.56, (4, 43, 4)), (.66, (-19, 38, -20)), (.80, (-20, 33, -30)), (1.08, (2, 26, -32))], Re=[(.36, (1, -.5, -.1)), (.56, (1, .1, .2)), (.70, (1, .2, .1)), (1.05, (1, -.4, -.5))], Rcl=[(.36, (17, -14)), (.56, (10, 20)), (.7, (0, 26)), (1., (2, 8))], Rc=[(.36, 34), (.5, 14), (.62, 30), (.76, 44), (1.05, 30)], Rsp=[(.36, 3), (.5, 9), (.8, 4)], Rw=[(.38, (-26, 0)), (.55, (6, 0)), (.68, (38, 0)), (1., (24, 0))], Rt=[(.36, 5), (.6, 40), (.9, 40)],
    Lh=[(.34, (10, 36, -14)), (.56, (18, 6, -30)), (.7, (22, -10, -32)), (1., (13, 12, -34))], Rf=[(.30, (3, -12, 0, -4, 20)), (.42, (3, 4, 9, -20, 16)), (.55, (3, 27, 1.2, 8, 12)), (.60, (3, 28, 0, 0, 12)), (.92, (3, 28, 0, 0, 12)), (1.06, (3, 8, 6, -10, 15))], Lf=[(.5, (2, 8, 0, 0, 12)), (.68, (2, 8.5, 5.5, -28, 14)), (.95, (2, 8, 3, -14, 12))]), 1.35, dict(sp=.02, hd=.03, Rw=.03, Rc=.02, Lh=.03))
# the seize: both arms flung wide, he falls on you, drags in and bites
seize = keyed(dict(p=[(.30, (0, -10, -11)), (.56, (0, 24, -10)), (.80, (0, 27, -12)), (1.06, (0, 24, -11)), (1.35, (0, 8, -7))], pr=[(.30, (-2, 0, 0)), (.54, (23, 0, -4)), (.80, (18, 2, 6)), (1.1, (18, -2, -4))], sp=[(.32, (2, 0, 0)), (.58, (30, 0, 0)), (.76, (20, 4, 6)), (.90, (37, 7, 4)), (1.05, (27, -4, -8)), (1.2, (36, -5, -6))], nk=[(.32, (-6, 0, 0)), (.76, (-12, 2, 0)), (.90, (13, 6, 0)), (1.05, (-2, 0, 0)), (1.2, (12, -4, 0))], hd=[(.32, (-16, 6, 0)), (.58, (-30, 6, 0)), (.76, (-40, 14, 6)), (.90, (-24, 18, 6)), (1.05, (-40, 0, -10)), (1.18, (-25, -14, -8)), (1.4, (-18, 6, 0))], jaw=[(.32, 24), (.60, 32), (.80, 42), (.91, 5), (1.04, 40), (1.18, 6), (1.4, 14)],
    Rh=[(.32, (30, 6, 6)), (.46, (26, 30, 6)), (.60, (2, 44, -3)), (.78, (0, 26, -10)), (1.18, (1, 24, -12)), (1.42, (6, 24, -24))], Lh=[(.32, (30, 4, 2)), (.46, (26, 28, 4)), (.61, (2, 44, -5)), (.78, (0, 27, -12)), (1.18, (1, 25, -13)), (1.42, (7, 22, -28))], Re=[(.32, (.9, -.8, -.3)), (.6, (1, -.1, -.4)), (.8, (1, -.3, -.6))], Le=[(.32, (.9, -.8, -.3)), (.6, (1, -.1, -.4)), (.8, (1, -.3, -.6))], Rc=[(.34, 12), (.56, 8), (.68, 46), (1.2, 50), (1.4, 28)], Lc=[(.34, 12), (.56, 8), (.69, 46), (1.2, 50), (1.4, 28)], Rsp=[(.4, 9), (.7, 3)], Lsp=[(.4, 9), (.7, 3)], Rw=[(.32, (-14, 0)), (.6, (8, 0)), (.78, (40, 0)), (1.2, (40, 0))], Lw=[(.32, (-14, 0)), (.6, (8, 0)), (.78, (40, 0)), (1.2, (40, 0))], Rcl=[(.32, (10, -14)), (.6, (6, 20)), (1.2, (8, 10))], Lcl=[(.32, (10, -14)), (.6, (6, 20)), (1.2, (8, 10))],
    Lf=[(.26, (2, 6, 0, 0, 10)), (.40, (2, 22, 9, -16, 8)), (.54, (2, 38, 1, 8, 8)), (.59, (2, 39, 0, 0, 8)), (1.22, (2, 39, 0, 0, 8)), (1.38, (2, 22, 7, -8, 9))], Rf=[(.45, (3, -10, 0, -3, 18)), (.62, (3, -7, 6.5, -38, 18)), (1.2, (3, -7, 6, -36, 18))]), 1.65, dict(Rw=.02, Lw=.03, Lh=.02))
class Skin:
    """the dressed body and its hair, moved: put(W) writes this frame's shapes"""
    def __init__(s, parts, rig, shapes):
        import scipy.sparse as sp
        s.rig, s.sh, s.P = rig, shapes, []; s.h = None; import armview as A
        for a in parts:
            Q = sp.csr_matrix(a['Q'].astype('f4')); s.P.append((a['name'], np.c_[a['V'], np.ones(len(a['V']))].astype('f4'), (a.get('N') if a.get('N') is not None else A.normals(a['V'], a['F'])).astype('f4'), Q, a['UV'].astype('f4')))
        s.anchor = np.array([[-6, 1, 126.], [6, 1, 126.], [0, -8, 126.]]); s.x = None
    def put(s, W, dt=1 / 60., off=(0, 0, 0)):
        M = (W @ s.rig.inv).astype('f4'); M[:, :3, 3] += np.asarray(off, 'f4'); h = M[s.rig.b['head']]; top = (np.c_[s.anchor + [0, 0, 11], np.ones(3)] @ h.T)[:, :3]; goal = top + [0, 0, -11.] ; n = 4
        if s.x is None or dt is None: s.x, s.v = goal.copy(), np.zeros((3, 3)); dt = 1 / 60.
        for _ in range(n): s.v += (dt / n) * (160 * (goal - s.x) - 13 * s.v); s.x += dt / n * s.v; d = s.x - top; s.x = top + d / np.linalg.norm(d, axis=1, keepdims=True) * 11
        sk = (np.c_[s.anchor, np.ones(3)] @ h.T)[:, :3]; lag = s.x - sk
        for (name, V, N, Q, UV), S_ in zip(s.P, s.sh):
            T = (Q @ M[:, :3].reshape(len(M), 12)).reshape(-1, 3, 4); v = np.einsum('nij,nj->ni', T, V); nn = np.einsum('nij,nj->ni', T[:, :, :3], N)
            if name == 'hair':
                k = np.clip((137 - V[:, 2]) / 11, 0, 1.7) ** 1.3 * .85; w = 1 / (np.linalg.norm(V[:, None, :2] - s.anchor[None, :, :2], axis=2) ** 2 + 1); w /= w.sum(1, keepdims=True); v = v + k[:, None] * (w @ lag); c = h[:3, :3] @ [0, .6, 133.5] + h[:3, 3]; r = np.linalg.norm(v - c, axis=1); low = r < 7.2; v[low] = c + (v[low] - c) / r[low][:, None] * 7.2
            nn /= np.linalg.norm(nn, axis=1, keepdims=True) + 1e-9; S_.b.write(np.hstack([v, nn, UV]).astype('f4').tobytes())
