"""the Bloated One and the Ironbound, shot by shot: python3 tools/enemyspecialreel.py <shot> [still t1,..]"""
import sys, numpy as np, enemyreel as R, enemystage as ST, enemycut as K, enemymocap as E, enemydeaths as D
from enemyreel import Dead, view, run, FF, sm, A, sword, place, shapes
mv, nz = D.mv, E.nz
def turn(name, who, move, cap, sub, secs=4.4, y0=-30, y1=330, dist=None, at=66, t0=0.):
    def go(st):
        d = Dead(who, mv(move), t0=t0); fl = ST.Floor(); ST.lights([])
        def draw(i, real): t = i / 60; S = d.at(t); FF.roll(fl.S, d.fn.y(t + t0) * d.k); glow(d, t); return view(S + fl.shapes(), dict(yaw=y0 + (y1 - y0) * (t / secs), at=(0, 6, at * d.k), dist=(dist or 335) * d.k, fov=27, pitch=4)) if real else None
        run(name, int(secs * 60), draw, st, cap, sub)
    return go
def glow(d, t, k=1.):
    if d.who == 'bloated':
        for s in d.S: s.gc = (k * (.9 + .35 * np.sin(t * 2.4)),) * 3
def close(name, who, move, cap, sub, secs, bone, off, dist, yaw):
    def go(st):
        d = Dead(who, mv(move)); fl = ST.Floor(); ST.lights([]); f = None
        def draw(i, real):
            nonlocal f
            t = i / 60; S = d.at(t); FF.roll(fl.S, d.fn.y(t) * d.k); glow(d, t); h = d.bone(bone) + off; f = h if f is None else f + (h - f) * .05; return view(S + fl.shapes(), dict(yaw=yaw[0] + (yaw[1] - yaw[0]) * sm(t / secs), at=tuple(f), dist=dist, fov=27, pitch=3)) if real else None
        run(name, int(secs * 60), draw, st, cap, sub)
    return go
def strike(name, who, move, cap, sub, a, b, reach, slow=.35, yaw=58):
    def go(st):
        d = Dead(who, mv(move)); p = d.fn; h = p.hit; fl = ST.Floor(); ST.lights([]); T1 = b - a; T2 = T1 + (h - a) + .6; T3 = T2 + .95 / slow; B = Dust(fl)
        def draw(i, real):
            t = i / 60; kw = {}
            if t < T1: q = a + t; d.off[:] = 0; S = d.at(q); FF.roll(fl.S, p.y(q) * d.k); key, dt = 0, 1 / 60; k = max(q - h, 0); j = 5 * np.exp(-k * 8) * np.sin(k * 60) if k else 0; cam = dict(yaw=yaw, at=(j * .3, 20, 76 + j), dist=400, fov=27, pitch=3.5)
            elif t < T2: q = a + t - T1; d.off[1] = (p.y(q) - p.y(h)) * d.k; S = d.at(q); FF.roll(fl.S, 0); key, dt = 1, 1 / 60; k = max(q - h, 0); j = 5. * np.exp(-k * 8) * np.sin(k * 60) if k else 0; cam = dict(yaw=2, at=(j, 20, 104 + j), dist=8 + reach, fov=66, pitch=1 + j)
            else: q = h - .42 + (t - T2) * slow; d.off[:] = 0; S = d.at(q, slow / 60); FF.roll(fl.S, p.y(q) * d.k); key, dt = 2, slow / 60; cam = dict(yaw=yaw - 22 - 10 * (t - T2) / (T3 - T2), at=(0, 24, 92), dist=320, fov=27, pitch=4)
            if move == 'hammerfist': kw = B.go(key, q - h, dt, (d.bone('L Hand ') + d.bone('R Hand ')) / 2)
            return view(S + fl.shapes(), cam, **kw) if real else None
        run(name, int(T3 * 60), draw, st, cap, sub)
    return go
class Dust:
    def __init__(s, fl): s.k = None
    def go(s, key, tau, dt, p):
        if s.k != key: s.k = key; s.b = ST.Bits(3); s.r = np.random.default_rng(3); s.hit = False
        if tau >= 0 and not s.hit: s.hit = True; n = 40; a = s.r.uniform(0, 6.28, n); s.b.add(np.c_[p[0] + np.cos(a) * 9, p[1] + 8 + np.sin(a) * 9, np.full(n, 3.)], np.c_[np.cos(a), np.sin(a), 0 * a + .22] * s.r.uniform(40, 130, (n, 1)), (.17, .16, .14), s.r.uniform(6, 13, n), s.r.uniform(.6, 1.5, n))
        s.b.step(dt, 3, 2.4, 6); return dict(smoke=s.b.arr((.7, 2.6), 4., .30, .06, .8))
# ---- the Ironbound comes apart plate by plate, and then he can be hurt
def broken(st):
    d = Dead('ironbound', mv('reel')); p = d.fn; fl = ST.Floor(); ST.lights([]); H = [(1.0, ('Rpauldron', 'Rspaul0', 'Rspaul1'), np.array([150., -40, 90]), 'R UpperArm', (.8, -.25, -.55)), (2.2, ('Lvambrace', 'Lelbow', 'Lspaul0', 'Lspaul1', 'Lspaul2'), np.array([-150., 10, 70]), 'L Forearm [', (-.9, -.1, .4)), (3.4, ('breast', 'gorget'), np.array([20., 190, 60]), 'Spn2', (.35, -.6, .5))]; KILL = 4.9; sw = sword(); PL_ = {s.plate: (s, a) for s, a in zip(d.S, d.sk.parts) if hasattr(s, 'plate')}; bits = D.Chips(90, D.flecks([(120, 118, 114), (70, 66, 60), (150, 148, 140)]), 4, 1.6, 2., (.1, .4), 2.); d.at(KILL - .02); d.at(KILL); off = {n for _, ns, *_ in H for n in ns}; keep = [i for i, a in enumerate(d.sk.parts) if a['name'] not in off]
    class View: pass
    sk = View(); sk.parts = [d.sk.parts[i] for i in keep]; sk.now = [d.sk.now[i] for i in keep]; sk.body = d.sk.body; o = d.bone('Spn2') + [0, 4, 2]; n = nz(np.array([.62, .06, 1.])); c = K.Cut(d.rig, sk, d.W.copy(), [(o, n, None)]); ax0 = nz(-np.array([0, 1., 0]) + n * n[1]); ld = np.cross(n, ax0); yk = p.y(KILL) * d.k
    def vel(nd, ctr): up = nd[1] == 0; return np.r_[[0, 26, 0] + (ld * 95 + n * 40 if up else ld * 16), (n * 1.5 + ax0 * .7) if up else -n * .1]
    FPS = 240; c.fall(vel, 3.6, fps=FPS, tone=.32, hold=.06); D2 = View(); D2.sk, D2.S = sk, [d.S[i] for i in keep]; sh = shapes(c, D2); state = {}
    # the plates that fly: where each was, then thrown, tumbling, lying
    def fly(name, tau, W0, v0, sd):
        s, a = PL_[name]; r = np.random.default_rng(sd); V, N = s.V1; ctr = V.mean(0); g = 690.; w = r.normal(0, 7, 3) + [3, 0, 2]; v = v0 + r.normal(0, 26, 3); z0 = ctr[2]; hz = 5.; T = (v[2] + np.sqrt(v[2] ** 2 + 2 * g * (z0 - hz))) / g; t1 = min(tau, T); q = ctr + v * t1 - np.array([0, 0, .5 * g * t1 ** 2]); an = w * t1
        if tau > T: u = tau - T; e = 1 - np.exp(-u * 5); b = np.abs(np.sin(min(u * 7, np.pi * 2))) * 9 * np.exp(-u * 4); q = q + np.array([v[0], v[1], 0]) * .16 * e; q[2] = hz * (1 - .35 * e) + b; an = an + w * .22 * e
        Rm = D.rot(an); s.b.write(np.hstack([(V - ctr) @ Rm.T + q, N @ Rm.T, a['UV']]).astype('f4').tobytes())
    def blade(o, n, tau, S):
        if -.11 < tau < .13: a0 = nz(-np.array([0, 1., 0]) + n * n[1]); l = np.cross(n, a0); a = np.radians(-2 + 118 * ((tau + .11) / .20)); ax = a0 * np.cos(a) + l * np.sin(a); place(sw, ax, -a0 * np.sin(a) + l * np.cos(a), o - a0 * 100 + ax * 24); S += sw
    T1 = 7.2; sl = .24; SEG = [(0, T1, 1., 0.), (T1, T1 + 2.6, .30, 3.30), (T1 + 2.6, T1 + 5.2, .25, 4.84)]
    def draw(i, real):
        t = i / 60; k = max(j for j, x in enumerate(SEG) if t >= x[0]); q = SEG[k][3] + (t - SEG[k][0]) * SEG[k][2]; dt = SEG[k][2] / 60
        if state.get('k') != k: state.update(k=k, m=ST.Bits(3), B=ST.Blood(fl, 4), hits=set(), cut=False, gone={}); fl.a[:] = 0; fl.dirty = True; bits.clear(); state['r'] = np.random.default_rng(5)
        r = state['r']; m, B = state['m'], state['B']; y = min(p.y(q) * d.k, yk); FF.roll(fl.S, y)
        S = [s for s in d.at(min(q, KILL), dt)]; vis = []
        for s, a in zip(d.S, d.sk.parts):
            if not hasattr(s, 'plate') or s.plate not in off: vis.append(s)
        for at, names, v0, bone, n_ in H:
            tau = q - at; j0 = np.array([0, y - p.y(at) * d.k, 0])
            if tau >= 0:
                if at not in state['hits']:
                    state['hits'].add(at); W = d.rig.pose(p(at)); W[:, :3] *= d.k; Wn = {nm: None for nm in names}; bb = W[next(i_ for i_, nn in enumerate(d.rig.names) if bone in nn)][:3, 3]; state['gone'][at] = bb
                    for nm in names: s, a = PL_[nm]; M = W @ d.rig.inv; Tm = (np.asarray(a['Q']) @ M[:, :3].reshape(len(M), 12)).reshape(-1, 3, 4); s.V1 = (np.einsum('nij,nj->ni', Tm[:, :, :3], a['V']) + Tm[:, :, 3], nz(np.einsum('nij,nj->ni', Tm[:, :, :3], a['N'])))
                    if tau < .2: pt = bb + [0, 9, 5]; u = 170; v = nz(r.normal(size=(u, 3)) + [0, .8, .3]); m.add(pt + v * 2, v * r.uniform(80, 520, (u, 1)), (1., .62, .22), r.uniform(.10, .30, u), r.uniform(.12, .55, u)); u = 26; v = nz(r.normal(size=(u, 3)) + [0, .5, .4]); bits.add(pt + v * 3, v * r.uniform(60, 260, (u, 1)))
                for q_, nm in enumerate(names): fly(nm, tau, None, v0, int(at * 10) + q_); s = PL_[nm][0]; vis.append(s)
            else: vis += [PL_[nm][0] for nm in names]
            blade((state['gone'].get(at) if tau >= 0 else d.bone(bone)) + np.array([0, 3, 2.]), nz(np.array(n_) + 1e-6), tau, vis)
        tau = q - KILL
        if tau >= 0:
            i_ = int(tau * FPS); c.put(i_, sh); fly_ = [PL_[nm][0] for nm in off]; vis = list(sh) + fly_ ; Q = c.capat(i_)
            if not state['cut']:
                state['cut'] = True
                for ctr, out, ar, rr in Q: u = int(np.clip(ar * 1.4, 30, 330)); B.spray(ctr + B.r.normal(0, .4, (60, 3)) * rr, ld * 200 + out * 50 + np.array([0, 0, 60.]), u, (.05, .38), .34)
            for ctr, out, ar, rr in Q:
                u = B.r.poisson(min(ar, 240) * 2.2 * np.exp(-tau / .55) * dt)
                if u: B.spray(ctr + B.r.normal(0, .4, (u, 3)) * rr, out * 34 * np.exp(-tau) + np.array([0, 0, -8.]), u, (.05, .26), .5)
                if ctr[2] < 15 and tau > .7 and B.r.random() < dt * 9: fl.pool(ctr[0] + B.r.normal(0, 3), ctr[1] + B.r.normal(0, 3), min(rr, 8) * (.4 + .4 * min(tau - .7, 2)))
        blade(o, n, tau, vis); m.step(dt, -480, 1.2, 10); bits.step(dt); B.step(dt); B.draw()
        kk = max([5 * np.exp(-(q - at) * 8) * np.sin((q - at) * 66) for at in [x[0] for x in H] + [KILL] if q >= at] or [0]); u = sm((q - KILL) / 1.2); cam = dict(yaw=24 + 3 * t if k == 0 else (18, 40)[k - 1] - 4 * (t - SEG[k][0]), at=(kk * .3, 14, 78 - 34 * u + (kk if k == 0 else 0)) if k == 0 else (0, 14, 100 - 34 * u), dist=420 if k == 0 else 290, fov=27, pitch=5 + 4 * u)
        return view(vis + [bits.S, B.S] + fl.shapes(), cam, motes=m.arr((1, .3), 0, 1.6, .01, .5), bloom=.4) if real else None
    run('sp_broken', int(SEG[-1][1] * 60), draw, st, 'Heavy blows knock his plates off', 'light ones glance; bare, he can be cut')
# ---- the Bloated One bursts
def burst(st):
    import enemyspecial as Z; from scipy.spatial import cKDTree as KT
    PRE = 3.0; d = Dead('bloated', mv('waddle')); fl = ST.Floor(); ST.lights([]); base = [P[1].copy() for P in d.sk.P]; q0 = __import__('pickle').load(open(R.WK / 'bloated.pkl', 'rb')); raw = {a['name']: a['V'] for a in q0['parts']}; del q0; dV = [None if P[0] == 'mouth' else (Z.warp(raw[P[0]], 1.42) - Z.warp(raw[P[0]], 1.)).astype('f4') for P in d.sk.P]
    for i, (b, v) in enumerate(zip(base, dV)):   # (the skin's own added vertices - split seams, nails - swell with their nearest neighbour)
        if v is not None and len(v) < len(b): n = len(v); dV[i] = np.vstack([v, v[KT(b[:n, :3]).query(b[n:, :3])[1]]])
    def swell(u, t):
        k = u * (1 + .16 * np.sin(t * 23) * u + .07 * np.sin(t * 51) * u)
        for P, b, v in zip(d.sk.P, base, dV):
            if v is not None: P[1][:, :3] = b[:, :3] + v * k
    swell(1., PRE); d.at(PRE - .02); d.at(PRE); c = K.Cut(d.rig, d.sk, d.W.copy(), R.BLAST(d.bone) + [(d.bone('Spn1') + [0, 10, 0], np.array([1., .1, .1]), ('spn', 'chs', 'pel'))]); src = d.bone('Spn1') + np.array([0, 9., 2]); r0 = np.random.default_rng(3)
    def vel(nd, ctr): v = ctr - src; L = np.linalg.norm(v); return np.r_[v / (L + 1e-6) * 215 / (1 + L / 60) + [0, -30, 95.], r0.normal(0, 4.5, 3)]
    FPS = 240; c.fall(vel, 4.4, fps=FPS, tone=.05, hold=0.); sh = shapes(c, d); goo = D.Chips(260, D.flecks([(74, 96, 40), (92, 60, 40), (130, 150, 70), (60, 30, 26)]), 5, 1.2, 3.2, (.25, 1.7), 2.4); state = {}; T1 = PRE + 4.6; T2 = 3.0; sl = .2
    def draw(i, real):
        t = i / 60; k = int(t >= T1); q = t if not k else PRE - .12 + (t - T1) * sl; dt = (sl if k else 1) / 60; tau = q - PRE
        if state.get('k') != k: state.update(k=k, B=ST.Blood(fl, 4), g=ST.Bits(5), m=ST.Bits(6), r=np.random.default_rng(9), hit=False); fl.tone = (34, 46, 12); fl.a[:] = 0; fl.c[:] = 0; fl.dirty = True; goo.clear(); state['B'].S.t = A._tx(np.dstack([np.full((4, 4), x, np.uint8) for x in (112, 122, 38, 165)]))
        r, B, g, m = state['r'], state['B'], state['g'], state['m']
        if tau < 0:
            u = sm((tau + 1.35) / 1.35); swell(u, q); S = d.at(q, dt); FF.roll(fl.S, d.fn.y(q) * d.k); glow(d, q, 1 + 2.4 * u * (1 + .4 * np.sin(q * 23))); ST.lights([(d.bone('Spn1') + [0, 26, 0], np.array([.28, .62, .14]) * u * 1.4)])
            if r.random() < dt * 14 * (.4 + u): p = np.vstack([x[0][::401] for x in d.sk.now[:2]]); j = r.integers(len(p)); g.add(p[j][None], r.normal(0, 5, (1, 3)) + [0, 0, 14], (.20, .26, .09), r.uniform(4, 7), r.uniform(1., 1.8))
        else:
            if not state['hit']:
                state['hit'] = True; n = 260; v = nz(r.normal(size=(n, 3)) + [0, .25, .25]); goo.add(src + v * 6, v * r.uniform(40, 400, (n, 1))); B.spray(src + r.normal(0, 7, (80, 3)), np.array([0, 60., 130.]), 900, (.07, .55), 1.7); n = 96; a = r.uniform(0, 6.28, n); el = r.random(n) ** 1.6 * 1.2; v = np.c_[np.cos(a) * np.cos(el), np.sin(a) * np.cos(el), np.sin(el)]; g.add(src * [1, 1, .6] + v * 10, v * r.uniform(110, 360, (n, 1)), np.array([.27, .34, .11]) * r.uniform(.7, 1.15, (n, 1)), r.uniform(20, 40, n), r.uniform(3.0, 5.6, n), spin=r.uniform(-.25, .25, n))
            i_ = int(tau * FPS); c.put(i_, sh); S = list(sh); FF.roll(fl.S, d.fn.y(PRE) * d.k); L = 5 * np.exp(-tau / .09) + .5 * np.exp(-tau / 2.); ST.lights([(src, np.array([.45, .95, .2]) * L)])
            for s in sh: s.gc = (1.6 * np.exp(-tau / 1.4),) * 3
            n = r.poisson(22 * dt * np.exp(-tau / 2.6)); a = r.uniform(0, 6.28, n); R_ = 100 * r.random(n) ** .5; g.add(np.c_[src[0] + R_ * np.cos(a), src[1] + R_ * np.sin(a), r.uniform(8, 26, n)], np.c_[r.normal(0, 8, (n, 2)), r.uniform(2, 10, n)], (.23, .30, .10), r.uniform(20, 34, n), r.uniform(2, 3.6, n), spin=r.uniform(-.2, .2, n)); n = r.poisson(90 * dt * np.exp(-tau / 2.4)); a = r.uniform(0, 6.28, n); R_ = 120 * r.random(n) ** .5; m.add(np.c_[src[0] + R_ * np.cos(a), src[1] + R_ * np.sin(a), r.uniform(2, 60, n)], np.c_[r.normal(0, 7, (n, 2)), r.uniform(4, 18, n)], (.34, .60, .10), r.uniform(.10, .30, n), r.uniform(.6, 1.8, n))
        g.step(dt, 1.5, 1.9, 7); m.step(dt, 2, .6, 14); goo.step(dt); B.step(dt); B.draw(); j = 6 * np.exp(-tau * 6) * np.sin(tau * 66) if tau > 0 else 0; u = sm(tau / 1.2) if tau > 0 else 0
        cam = dict(yaw=30 + 4 * t, at=(j * .4, 6, 66 - 16 * u + j), dist=370 + 110 * u, fov=27, pitch=5 + 5 * u) if not k else dict(yaw=44 - 4 * (t - T1), at=(0, 8, 80 - 10 * u), dist=330, fov=27, pitch=6); return view(S + [goo.S, B.S] + fl.shapes(), cam, smoke=g.arr((.75, 2.3), 2.6, .20, .06, .55), motes=m.arr((1, .5), 0, .9, .15, .5), bloom=.35) if real else None
    run('sp_burst', int((T1 + T2) * 60), draw, st, 'The Bloated One bursts', 'a cloud that chokes you, and rots the dead')
SHOTS = dict(iron_turn=turn('sp_iron_turn', 'ironbound', 'trudge', 'The Ironbound', 'thirty-four plates, each its own piece', 5.), iron_face=close('sp_iron_face', 'ironbound', 'trudge', 'The Ironbound', '', 3.2, 'Spn2', np.array([0, 4, 14.]), 215, (-30, 26)), iron_ram=strike('sp_iron_ram', 'ironbound', 'charge_in', 'He charges', 'and swings through', .5, 4.4, 120.), iron_slam=strike('sp_iron_slam', 'ironbound', 'hammerfist', 'Both fists', '', .7, 3.4, 132.), broken=broken,
    bloat_turn=turn('sp_bloat_turn', 'bloated', 'waddle', 'The Bloated One', 'swollen with grave gas', 5.), bloat_face=close('sp_bloat_face', 'bloated', 'waddle', 'The Bloated One', '', 3.4, 'Spn2', np.array([0, 5, 6.]), 165, (-32, 28)), burst=burst)
if __name__ == '__main__':
    st = [float(x) for x in sys.argv[3].split(',')] if len(sys.argv) > 3 else None
    for s in sys.argv[1].split(','): SHOTS[s](st)
