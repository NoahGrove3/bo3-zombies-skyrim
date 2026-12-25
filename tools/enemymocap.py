"""the Risen moved by recorded people: tools/mocap.py's clips put onto the draugr's skeleton, looped, joined, bent into the dead's posture, feet planted.
Seq: Q (T,K,4) world turns of KEYS from Skyrim's rest pose, root (T,3) the middle of the hips, at 120 a second; +y is where he goes"""
import numpy as np, mocap as MC
from scipy.spatial.transform import Rotation as Ro, Slerp
from scipy.ndimage import gaussian_filter1d as gf, maximum_filter1d
HZ = 120; K = MC.KEYS; IX = {k: i for i, k in enumerate(K)}; DATA = '/home/claude/bo3-zombies-skyrim/build/mocap/'
THUMB = .9
nz = lambda a: a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9); sm = lambda u: (lambda u: u * u * (3 - 2 * u))(np.clip(u, 0, 1))
def arc(a, b):
    a, b = nz(np.asarray(a, float)), nz(np.asarray(b, float)); v = np.cross(a, b); c = a @ b; V = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3) + V + V @ V / (1 + c)
def qmix(a, b, w):
    b = np.where((a * b).sum(-1, keepdims=True) < 0, -b, b); d = np.clip((a * b).sum(-1, keepdims=True), -1, 1); th = np.arccos(d); s = np.sin(th); near = s < 1e-4; w = np.asarray(w)[..., None] if np.ndim(w) else w; q = np.where(near, a + (b - a) * w, (np.sin((1 - w) * th) * a + np.sin(w * th) * b) / np.where(near, 1, s)); return nz(q)
def qslerp(A, B, k): return Slerp([0, 1], Ro.from_matrix(np.stack([A, B])))(float(k)).as_matrix()
def cont(q):
    """no sign jumps from frame to frame"""
    s = np.sign((q[1:] * q[:-1]).sum(-1, keepdims=True)); s[s == 0] = 1; return np.concatenate([q[:1], q[1:] * np.cumprod(s, 0)])
def qblend(a, b, w):
    """a to b over time, the same way round all through"""
    a, b = cont(a), cont(b); s = np.sign((a * b).sum(-1).sum(0))[None, :, None]; b = b * np.where(s == 0, 1, s); return nz(a * (1 - w[:, None, None]) + b * w[:, None, None])
qmul = lambda a, b: (Ro.from_quat(a.reshape(-1, 4)) * Ro.from_quat(b.reshape(-1, 4))).as_quat().reshape(np.broadcast(a, b).shape)
class Seq:
    def __init__(s, Q, root, v=0.): s.Q, s.root, s.v = Q, root, v; s.T = len(Q)
    def copy(s): return Seq(s.Q.copy(), s.root.copy(), s.v)
def turn(q, R): return (Ro.from_matrix(R) * Ro.from_quat(q.reshape(-1, 4))).as_quat().reshape(q.shape)
Zr = lambda a: Ro.from_euler('z', a).as_matrix()
class Actor:
    """the skeleton's side: which bones follow which joints, and how its rest pose differs from the T pose"""
    def __init__(s, rig):
        s.rig = rig; b, G = rig.b, rig.G; P = lambda i: G[i][:3, 3]; s.bone = {'hips': b['com'], 's0': b['s0'], 's1': b['s1'], 's2': b['s2'], 'nk': b['neck'], 'head': b['head']}
        for S in 'LR': s.bone.update({S + k: b[S + k] for k in ('cl', 'ua', 'fa', 'hd', 'th', 'cf', 'ft', 'toe')})
        s.dir = {}
        for S in 'LR':
            for a, c in (('ua', 'fa'), ('fa', 'hd'), ('th', 'cf'), ('cf', 'ft')): s.dir[S + a] = P(b[S + c]) - P(b[S + a])
            s.dir[S + 'hd'] = s.dir[S + 'fa']
        s.mid = (P(b['Lth']) + P(b['Rth'])) / 2; s.leg = sum(np.linalg.norm(s.dir['L' + k]) for k in ('th', 'cf')); s.l1, s.l2 = (np.linalg.norm(s.dir['L' + k]) for k in ('th', 'cf')); s.tw = {S: [next(n for n, x in enumerate(rig.names) if x.startswith(f'NPC {S} ForearmTwist{i}')) for i in (1, 2)] for S in 'LR'}
    def seq(s, path, a, b, speed=1., face=None):
        """seconds a..b of a clip, on this skeleton, at 120 a second, going +y from the origin"""
        c = MC.load(DATA + path); n = c.rest; g = lambda k: n[c.ix[k]]; k = s.leg / (np.linalg.norm(g('Lcf') - g('Lth')) + np.linalg.norm(g('Lft') - g('Lcf'))); i0, i1 = max(int(a * c.fps) - 2, 0), min(int(b * c.fps) + 3, c.T); t0 = np.arange(i0, i1) / c.fps; t = np.arange(a, b, speed / HZ); t = t[(t >= t0[0]) & (t <= t0[-1])]; from scipy.interpolate import CubicSpline
        mid = (c.P[i0:i1, c.ix['Lth']] + c.P[i0:i1, c.ix['Rth']]) / 2 * k; mid[:, 2] += s.rig.G[s.rig.b['Lft']][2, 3] - np.percentile(np.minimum(c.P[:, c.ix['Lft'], 2], c.P[:, c.ix['Rft'], 2]) * k, 6); root = CubicSpline(t0, gf(mid, c.fps / 60, axis=0))(t); Q = np.empty((len(t), len(K), 4))
        chain = dict(ua='fa', fa='hd', th='cf', cf='ft')
        for j, key in enumerate(K):
            m = key[1:]; A = np.eye(3)
            if key[0] in 'LR' and m in chain: A = arc(s.dir[key], g(key[0] + chain[m]) - g(key))
            if m == 'hd' and key != 'head': A = arc(s.dir[key], g(key) - g(key[0] + 'fa'))
            Q[:, j] = Slerp(t0, Ro.from_matrix(c.R[i0:i1, j] @ A))(t).as_quat()
        q = Seq(Q, root); d = root[-1] - root[0]
        if face is not None or np.hypot(*d[:2]) < 25: f = Ro.from_quat(Q[:, 0]).as_matrix()[:, :, 1].mean(0); d = f
        if isinstance(face, (int, float)) and face: d = Zr(np.radians(face)) @ d
        return aim(q, np.arctan2(d[0], d[1]))
    # ---- the pose itself
    def fk(s, W0, q, root, fing):
        rig, b, par, G = s.rig, s.rig.b, s.rig.par, s.rig.G; R = Ro.from_quat(q).as_matrix(); W = [None] * len(par); ca = [None] * len(par); give = {s.bone[k]: R[IX[k]] for k in s.bone}
        for S in 'LR':       # the wrist's turn is shared out along the forearm
            fa, hd = R[IX[S + 'fa']], R[IX[S + 'hd']]; ax = nz(s.dir[S + 'fa']); r = Ro.from_matrix(fa.T @ hd).as_quat(); tw = 2 * np.arctan2(r[:3] @ ax, r[3]); tw = (tw + np.pi) % (2 * np.pi) - np.pi
            for i, f in zip(s.tw[S], (.6, .25)): give[i] = fa @ Ro.from_rotvec(ax * tw * f).as_matrix()
        for i, p in enumerate(par):
            c = give[i] if i in give else (ca[p] @ fing[i] if i in fing else ca[p]) if p >= 0 else np.eye(3); M = W[p] @ rig.L[i] if p >= 0 else G[i].copy(); M[:3, :3] = c @ G[i][:3, :3]
            if i == b['com']: M[:3, 3] = root - c @ (s.mid - G[i][:3, 3])
            W[i] = M; ca[i] = c
        return np.array(W)
def aim(q, ang):
    """turn the whole thing so heading `ang` (from +y toward +x) becomes +y, starting at the origin"""
    R = Zr(ang); r = q.root.copy(); o = r[0] * [1, 1, 0]; q.root = (r - o) @ R.T; q.Q = turn(q.Q, R); return q
def facing(q, t=None):
    """turned so his hips face +y at `t` seconds"""
    f = Ro.from_quat(q.Q[:, 0]).as_matrix()[:, :2, 1]; f = f[int(t * HZ)] if t is not None else f.mean(0); return aim(q, np.arctan2(f[0], f[1]))
def straight(q, sig=.45):
    """a walk that curves, walked straight"""
    f = Ro.from_quat(q.Q[:, 0]).as_matrix()[:, :2, 1]; y = gf(np.unwrap(np.arctan2(f[:, 0], f[:, 1])), sig * HZ); R = Ro.from_rotvec(np.c_[0 * y, 0 * y, y]); d = np.gradient(q.root, axis=0); v = R.apply(d * [1, 1, 0]); o = q.copy(); o.root[:, :2] = np.cumsum(v, 0)[:, :2]; o.Q = np.stack([(R * Ro.from_quat(q.Q[:, j])).as_quat() for j in range(len(K))], 1); return o
def loop(q, lo, hi, step=3):
    """the best whole number of strides between lo and hi seconds, closed on itself; its path made straight"""
    n0, n1 = int(lo * HZ), int(hi * HZ); w = np.array([1.] * len(K)); w[[IX[k] for k in ('Lth', 'Rth', 'Lcf', 'Rcf')]] = 3; dv = np.gradient(q.Q, axis=0) * HZ * .12; best = (9e9,)
    yaw = np.unwrap(np.arctan2(*(Ro.from_quat(q.Q[:, 0]).as_matrix()[:, :2, 1].T)))
    for a in range(0, q.T - n0 - 2, 6):
        J = np.arange(a + n0, min(a + n1, q.T - 1), step)
        if not len(J): continue
        d = 1 - np.abs((q.Q[J] * q.Q[a]).sum(-1)); e = np.abs(dv[J] - dv[a]).sum(-1) ** 2; e = np.minimum(e, np.abs(dv[J] + dv[a]).sum(-1) ** 2); c = (d * w).sum(1) * 40 + (e * w).sum(1) + ((q.root[J, 2] - q.root[a, 2]) / 3) ** 2 + ((yaw[J] - yaw[a]) * 3) ** 2; i = int(np.argmin(c))
        if c[i] < best[0]: best = (c[i], a, J[i])
    _, a, b = best; n = b - a; u = np.arange(n) / n; o = Seq(q.Q[a:b].copy(), q.root[a:b].copy()); d = q.root[b] - q.root[a]; o = aim(o, np.arctan2(d[0], d[1])); L = np.hypot(*d[:2]); R = Zr(np.arctan2(d[0], d[1]))
    e = Ro.from_quat(turn(q.Q[a], R)) * Ro.from_quat(turn(q.Q[b], R)).inv(); rv = e.as_rotvec(); o.Q = np.stack([(Ro.from_rotvec(rv[j] * (u[:, None] - .5)) * Ro.from_quat(o.Q[:, j])).as_quat() for j in range(len(K))], 1); o.root[:, 2] -= (q.root[b, 2] - q.root[a, 2]) * (u - .5); o.v = L / n * HZ
    e_ = np.minimum(np.arange(n), n - np.arange(n)); w = np.exp(-(e_ / 9.) ** 2)          # the seam smoothed over
    for j in range(len(K)):
        c = cont(np.concatenate([o.Q[-40:, j], o.Q[:, j], o.Q[:40, j]])); o.Q[:, j] = nz(c[40:-40] * (1 - w[:, None]) + gf(c, 5, axis=0)[40:-40] * w[:, None])
    st_ = o.v / HZ * n; r = np.concatenate([o.root[-40:] - [0, st_, 0], o.root, o.root[:40] + [0, st_, 0]]); o.root = o.root * (1 - w[:, None]) + gf(r, 5, axis=0)[40:-40] * w[:, None]; o.root[:, 0] -= o.root[:, 0].mean(); o.cost = best[0]; o.at = (a / HZ, b / HZ); return o
def roll(o, frames, start=0):
    """a loop, unrolled"""
    i = np.arange(start, start + frames); r = o.root[i % o.T].copy(); r[:, 1] += (i // o.T) * (o.v * o.T / HZ); return Seq(o.Q[i % o.T].copy(), r, o.v)
def join(a, b, fade, at=None):
    """b takes over from a: `at` = when in a (seconds; its end if not given); placed where a is"""
    n = int(fade * HZ); i = int(at * HZ) if at is not None else a.T - n; i = min(i, a.T - n); w = sm(np.arange(n) / n); r = b.root + (a.root[i] - b.root[0]) * [1, 1, 0]; va, vb = np.gradient(a.root[i:i + n], axis=0), np.gradient(r[:n], axis=0); v = va * (1 - w[:, None]) + vb * w[:, None]; m = a.root[i] + np.cumsum(v, 0) - v[0]; m[:, 2] = a.root[i:i + n, 2] * (1 - w) + r[:n, 2] * w; r2 = r + (m[-1] - r[n - 1]) * [1, 1, 0]
    return Seq(np.concatenate([a.Q[:i], qblend(a.Q[i:i + n], b.Q[:n], w), b.Q[n:]]), np.concatenate([a.root[:i], m, r2[n:]]), b.v)
def rel(q, keys, base='s2'): B = Ro.from_quat(q.Q[:, IX[base]]).inv(); return {k: (B * Ro.from_quat(q.Q[:, IX[k]])) for k in keys}
ARMS = lambda S: [S + k for k in ('cl', 'ua', 'fa', 'hd')]
def layer(a, b, keys, w=1., base='s2'):
    """b's keys carried on a's body"""
    r = rel(b, keys, base); B = Ro.from_quat(a.Q[:, IX[base]]); o = a.copy(); w = np.broadcast_to(w, a.T)
    for k in keys: o.Q[:, IX[k]] = qblend(a.Q[:, IX[k]][:, None], (B * r[k]).as_quat()[:, None], w)[:, 0]
    return o
def warp(q, knots):
    """retimed: knots [(new time, old time)...]"""
    from scipy.interpolate import PchipInterpolator, CubicSpline
    k = np.array(knots, float); t = PchipInterpolator(k[:, 0], k[:, 1])(np.arange(0, k[-1, 0], 1 / HZ)) * HZ; t = np.clip(t, 0, q.T - 1.001); i = t.astype(int); f = t - i; Q = qmix(q.Q[i], q.Q[i + 1], np.tile(f[:, None], (1, len(K)))); return Seq(Q, CubicSpline(np.arange(q.T), q.root)(t), q.v)
noise = lambda T, f, seed, close=False: (lambda g, u: sum(g.normal() / (i + 1) ** .7 * np.sin(2 * np.pi * (u * max(1, round(f * (i + 1) * T / HZ)) if close else u * f * (i + 1) * T / HZ) + g.uniform(0, 6.28)) for i in range(4)))(np.random.default_rng(seed), np.arange(T) / T)
def bend(q, pitch=(0, 0, 0), head=0., tilt=0., twist=0., arms=.5, drop=0., loll=(3., 3.), seed=1, close=True, hroll=0.):
    """the dead's own posture laid over it: degrees forward at the waist, back and shoulders; the head left hanging or craned up at you; arms = how much they swing down with the back"""
    o = q.copy(); T = q.T; F = Ro.from_quat(q.Q[:, 0]).as_matrix()[:, :, 1]; h = np.arctan2(F[:, 0], F[:, 1]); X = np.c_[np.cos(h), -np.sin(h), 0 * h]; Y = np.c_[np.sin(h), np.cos(h), 0 * h]; acc = 0.; n1, n2, n3 = (noise(T, .35, seed + i, close) for i in range(3)); rt = lambda deg, ax: Ro.from_rotvec(np.radians(np.broadcast_to(deg, T))[:, None] * ax); lay = lambda k, r: o.Q.__setitem__((slice(None), IX[k]), (r * Ro.from_quat(o.Q[:, IX[k]])).as_quat())
    for k, p, tl, tw in zip(('s0', 's1', 's2'), pitch, (tilt * .3, tilt * .7, tilt), (twist * .3, twist * .7, twist)): acc = acc + p; lay(k, rt(tl, Y) * rt(tw, np.array([0, 0, 1.])) * rt(-acc, X))
    for S in 'LR': lay(S + 'cl', rt(tilt, Y) * rt(-acc, X)); [lay(S + k, rt(tilt * .6, Y) * rt(-acc * arms, X)) for k in ('ua', 'fa', 'hd')]
    for k, u in (('nk', .5), ('nk2', .7), ('head', 1.)): lay(k, rt((hroll + tilt * .5 + loll[1] * n2) * u, Y) * rt(loll[1] * n3 * u, np.array([0, 0, 1.])) * rt(-(acc * (.8 if k == 'nk' else .55) + (-head + loll[0] * n1) * u), X))
    o.root[:, 2] -= drop; return o
def limp(q, flex=(28, 28), lag=.09, amt=.8):
    """wrists with no life in them: the hand drags behind the forearm and hangs"""
    o = q.copy()
    for S, fx in zip('LR', flex):
        f = Ro.from_quat(q.Q[:, IX[S + 'fa']]); a = np.exp(-1 / (lag * HZ)); m = q.Q[:, IX[S + 'fa']].copy()
        for r in range(2):
            x = m[-1].copy() if r else m[0].copy()
            y = np.empty_like(m)
            for i in range(len(m)): g = q.Q[i, IX[S + 'fa']]; g = g if g @ x > 0 else -g; x = x * a + g * (1 - a); x /= np.linalg.norm(x); y[i] = x
            m = y
        o.Q[:, IX[S + 'hd']] = qmix(q.Q[:, IX[S + 'fa']], m, np.full(len(m), amt))
    o.flex = flex; return o
def contacts(P, zr, v0=26., dz=4.5):
    """when the ball of the foot is down: near its lowest and slow"""
    sp = np.linalg.norm(np.gradient(gf(P[:, :2], 1.5, axis=0), axis=0), axis=1) * HZ; on = (sp < v0) & (P[:, 2] < zr + dz); on = gf(on.astype(float), 4) > .5; return on
class Play:
    """a finished move: call with seconds -> the skeleton's matrices, standing over the origin; .y(t) how far he's come, .v speed"""
    def __init__(s, act, q, loops=False, curl=30., jaw=None, seed=1, lock=True, stride=1., flex=(26, 26), v0=26.):
        s.a, s.loops, s.T = act, loops, q.T / HZ; rig, b = act.rig, act.rig.b; n = q.T
        if stride != 1: q = q.copy(); q.root[:, 1] *= stride; q.v *= stride
        pad = n if loops else 0; idx = np.arange(-pad, n + pad); Q = q.Q[idx % n] if loops else q.Q; root = q.root[idx % n].copy() if loops else q.root.copy()
        if loops: root[:, 1] += (idx // n) * q.v * n / HZ
        N = len(Q); g = np.random.default_rng(seed); u = np.arange(N) / HZ; ph = g.uniform(0, 6.28, (2, 5)); rig.pose({}); s.W = []; f0 = 2 * np.pi / (n / HZ) * max(1, round(.5 * n / HZ))
        cv = np.broadcast_to(np.asarray(curl, float), (n, 2) if np.ndim(curl) == 2 else (n, 2)) ; cv = cv[idx % n] if loops else cv; jv = np.full(n, 16.) if jaw is None else np.asarray(jaw, float); jv = jv[idx % n] if loops else jv
        P0 = lambda i: rig.G[i][:3, 3]
        for i in range(N):
            fing = {b['jaw']: rig.rot(np.array([1., 0, 0]), -jv[i])}; R = Q[i].copy()
            for h, S in enumerate('LR'):
                R[IX[S + 'hd']] = (Ro.from_quat(R[IX[S + 'hd']]) * Ro.from_matrix(rig.rot(rig.hax[S], flex[h]))).as_quat()
                for j, fb in enumerate(b[S + 'f']):
                    cu = max(cv[i, h] * (.18, .8, .95, 1.05, 1.2)[j] + 4 * np.sin(f0 * u[i] + ph[h, j]), -3 if cv[i, h] >= 0 else -40); dr = nz(P0(fb[2]) - P0(fb[0])); to = rig.palm[S] if j else nz(rig.palm[S] * .5 + nz(P0(b[S + 'f'][2][1]) - P0(fb[1])) * .8); fa = nz(np.cross(dr, to))
                    for l, k in enumerate(fb): fing[k] = rig.rot(fa, cu * ((.75, 1.1, .7)[l]))
                    if j == 0:       # the thumb lies in beside the palm, not flung out
                        x = P0(b[S + 'f'][1][0]) - P0(b[S + 'f'][4][0]); al = nz(P0(b[S + 'f'][2][0]) - P0(b[S + 'hd'])); sg = np.sign(np.cross(rig.palm[S], nz(P0(fb[2]) - P0(fb[0]))) @ al) or 1; ang = np.degrees(np.arccos(np.clip(nz(P0(fb[2]) - P0(fb[0])) @ al, -1, 1))); q_ = arc(P0(fb[2]) - P0(fb[0]), al * 1. + nz(P0(fb[2]) - P0(fb[0])) * THUMB + rig.palm[S] * .25); fing[fb[0]] = q_ @ fing[fb[0]]
            s.W.append(act.fk(None, R, root[i], fing))
        s.W = np.array(s.W)
        if lock: s.plant(root, v0)
        s.W = s.W[pad:pad + n] if loops else s.W; s.root = root[pad:pad + n] if loops else root; s.v = q.v
        s.path = s.v * np.arange(n + 1) / HZ if loops else gf(np.r_[s.root[:, 1], s.root[-1:, 1]], 14, mode='nearest')
        s.q = q
    def plant(s, root, v0):
        rig, b = s.a.rig, s.a.rig.b; W = s.W; N = len(W); par = rig.par; kids = {S: [i for i in range(len(par)) if s.under(i, b[S + 'th'])] for S in 'LR'}; zt, za = rig.G[b['Ltoe']][2, 3], rig.G[b['Lft']][2, 3]
        for S in 'LR':
            toe, ft, cf, th = b[S + 'toe'], b[S + 'ft'], b[S + 'cf'], b[S + 'th']; T = W[:, toe, :3, 3]; on = contacts(T, zt, v0); off = np.zeros((N, 3)); w = on.astype(float); i = 0; anchor = np.full((N, 2), np.nan)
            while i < N:
                if on[i]:
                    j = i
                    while j < N and on[j]: j += 1
                    m = np.median(T[i:j, :2], 0); off[i:j, :2] = m - T[i:j, :2]; off[i:j, 2] = np.minimum(0, zt - T[i:j, 2]); i = j
                else: i += 1
            K_ = np.flatnonzero(on)
            if len(K_): full = np.stack([np.interp(np.arange(N), K_, off[K_, d]) for d in range(3)], 1); near = np.array([0. if on[i] else 1. for i in range(N)]); near = np.minimum.accumulate(np.r_[1e9]) if False else near; off = full
            off = gf(off, 5, axis=0)
            for _ in range(2): low = np.minimum(T[:, 2] + off[:, 2] - zt, W[:, ft, 2, 3] + off[:, 2] - za + 2.5); off[:, 2] += gf(maximum_filter1d(np.maximum(0, -low), 9), 3)
            PO, KN = W[:, th, :3, 3], W[:, cf, :3, 3]; dd = nz(W[:, ft, :3, 3] - PO); po = KN - PO; po = po - dd * (po * dd).sum(1, keepdims=True); fw = W[:, b['com'], :3, :3] @ (rig.G[b['com']][:3, :3].T @ np.array([0, 1., 0])); fw = fw - dd * (fw * dd).sum(1, keepdims=True); fw = nz(fw); k_ = (po * fw).sum(1); po = gf(po + fw * (np.maximum(k_, 0) + 2.5 - k_)[:, None], 4, axis=0)
            for i in range(N):
                o = W[i, th, :3, 3].copy(); k0 = W[i, cf, :3, 3].copy(); a0 = W[i, ft, :3, 3].copy(); tg = a0 + off[i]; l1, l2 = s.a.l1, s.a.l2; v = tg - o; L = np.linalg.norm(v); m = (l1 + l2) * .998; so = m * .965; L2 = L if L < so else so + (m - so) * (1 - np.exp(-(L - so) / (m - so))); d = v / L; pp = po[i] - d * (po[i] @ d); pp = nz(pp); ca = np.clip((l1 * l1 + L2 * L2 - l2 * l2) / (2 * l1 * L2), -1, 1); kn = o + d * l1 * ca + pp * l1 * np.sqrt(1 - ca * ca); an = o + d * L2; A = arc(k0 - o, kn - o); B = arc(a0 - k0, an - kn); M = W[i]
                for x in kids[S]:
                    if x == th or (x != cf and s.under(x, th) and not s.under(x, cf)): R, p0, p1 = A, o, o
                    elif x == cf or (not s.under(x, ft)): R, p0, p1 = B, k0, kn
                    else: R, p0, p1 = np.eye(3), a0, an
                    M[x, :3, 3] = p1 + R @ (M[x, :3, 3] - p0); M[x, :3, :3] = R @ M[x, :3, :3]
    def under(s, i, r):
        while i >= 0:
            if i == r: return True
            i = s.a.rig.par[i]
        return False
    def y(s, t):
        k = t * HZ; n = len(s.W)
        return s.v * t if s.loops else float(np.interp(k, np.arange(n + 1), s.path)) + max(0, t - s.T) * 0
    def __call__(s, t):
        k = t * HZ; n = len(s.W); a = int(np.floor(k)); f = k - a
        if s.loops: A, B = s.W[a % n].copy(), s.W[(a + 1) % n].copy(); A[:, 1, 3] -= s.path[a % n]; B[:, 1, 3] -= s.path[(a + 1) % n]
        else: i, j = min(max(a, 0), n - 1), min(max(a + 1, 0), n - 1); A, B = s.W[i].copy(), s.W[j].copy(); A[:, 1, 3] -= s.path[i]; B[:, 1, 3] -= s.path[j]
        M = A * (1 - f) + B * f; U = M[:, :3, :3]; x = nz(U[:, :, 0]); y = nz(U[:, :, 1] - x * (U[:, :, 1] * x).sum(1, keepdims=True)); M[:, :3, :3] = np.stack([x, y, np.cross(x, y)], 2) if np.linalg.det(A[0, :3, :3]) > 0 else M[:, :3, :3]; return M
