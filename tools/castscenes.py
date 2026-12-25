"""what each of the Battle-mage's casts throws, in tools/castmove.py's hands (the approved spells' own models and sounds, tools/magespells.py and glpreview.py): lance, dart, chain, sun, rift.
PYTHONPATH=tools:tools/hkx FULL=1 python3 tools/castscenes.py <move> <1|3|2 close to>   -> build/blendlook/cm_<move><view>_reel.mp4      (STILL=t1,t2,.. frames only)"""
import sys, os, numpy as np, casting as K, castmove as CM, enemymocap as E
from casting import FIRE, FROST, VL
SHOCK, SUNL, ARC = np.array([.36, .56, 1.]), np.array([1., .66, .26]), np.array([.26, .42, 1.])
class Hands:
    """the calm magic in each palm: swelling as the cast gathers, gone with it, and coming back"""
    def __init__(s, S, n, col, both=True, back=.55, swell=.55): s.S, s.o, s.c, s.back, s.sw = S, S.G.Model('hand_' + n), np.array(col, float), back, swell; s.end = CM.beats(S.move)[1]
    def k(s, t, h):
        a, e = t - s.S.B, t - s.end
        if h == 'L': return 1.
        return 1 + s.sw * float(E.sm((a + .30) / .28)) if a < 0 else float(np.clip((e - s.back) / .45, 0, 1))
    def step(s, t, dt):
        for h in 'LR': s.S.R.P.emit(s.o.ps, s.S.G.trs(s.S.H.palm(s.S.fr(t), h)[0], None, .8), 0, dt * .6 * (s.k(t, h) > .3))
    def draw(s, t, f, fx, li):
        for h in 'LR':
            k = s.k(t, h); p, n = s.S.H.palm(f, h)
            if k > .02: fx.append((s.o, s.S.G.trs(p, s.S.G.rotz(t * .6), .85 * k), t, min(1, k), {'Orb': np.eye(4)})); li.append((p, s.c * 1.6 * k))
def frm(S, h='R'): p, _ = S.H.palm(S.fr(S.B + .02), h); return p + [0, 5, 0]
def lance(S):
    import magespells as MS; G, R, H = S.G, S.R, S.H; ln, cast, fl = (G.Model(n) for n in ('ice_lance', 'ice_cast', 'ice_flash')); hs = Hands(S, 'frost', FROST, back=.45); ch = S.D.G_PS(R, 'ice_chill'); Z = [G.zombie(35, 1), G.zombie(20, 2)]; st = [np.array([0, 430., 0]), np.array([14, 590., 0])]; p0 = frm(S); hit = st[0] + [0, -14, 78]; d = E.nz(hit - p0); TH = [S.B + (s_[1] - 14 - p0[1]) / d[1] / 1750 for s_ in st]; s = {}; TG = S.B - .30
    def step(t, dt):
        hs.step(t, dt)
        if R.at('c', S.B - .12): R.reel.snd('ice_cast_1', 1.)
        if TG < t < S.B: p, n = H.palm(S.fr(t), 'R'); R.P.emit(ch, G.trs(p - [0, 0, 60], None, .3), 0, dt * .35)
        if R.at('f', S.B): R.ev.append((t, .006, 9))
        if S.B <= t < TH[1] + .25: s['M'] = G.trs(p0 + d * 1750 * (t - S.B), G.facing(d) @ MS.roll(t * 7)[:3, :3], (.26 + .85 * min(1, (t - S.B) / .26)) if S.first else .8 + .4 * min(1, (t - S.B) / .12)); R.P.emit(ln.ps, s['M'], 0, dt)
        for i, h in enumerate(TH):
            if R.at(('h', i), h): MS.once(R, 'ice_hit', G.trs(st[i] + [0, -14, 74], G.facing(d))); R.S.append(G.Stones(st[i] + [0, -14, 14], 240, 3 + i)); R.reel.snd(f'ice_hit_{i + 1}', 1. - .2 * i); R.ev.append((t, .020, 7))
    def draw(t, f, so, fx, li, sh):
        a = t - S.B; hs.draw(t, f, fx, li)
        if TG < t < S.B:       # (it grows out long through the hand, back past the ear, its point always on them)
            u = float(E.sm((t - TG) / .24)); p, n = H.palm(f, 'R'); w = E.nz(hit - p); fx.append((ln, G.trs(p + w * 4, G.facing(w) @ MS.roll(t * 3)[:3, :3]) @ np.diag([.24 * u, .10 + .42 * u, .24 * u, 1.] if S.first else [.42 * u, .12 + .55 * u, .42 * u, 1.]), t, u, None)); li.append((p + w * 10, FROST * 2.4 * u))
        q = G.grown(t, S.B - .02, .20, .35, .95)
        if q: fx.append((cast, G.trs(p0, G.facing(d), q[0] * (.26 if S.first else 1)), t, q[1], None)); li.append((p0, FROST * 3 * q[1]))
        if S.B <= t < TH[1] + .25 and 'M' in s: fx.append((ln, s['M'], t, 1., None)); li.append((s['M'][:3, 3], FROST * 3))
        for i, (z, p) in enumerate(zip(Z, st)):
            g = G.grown(t, TH[i], .16, .35, 1.1); (fx.append((fl, G.trs(p + [0, -14, 74], G.facing(d), g[0]), t, g[1], None)), li.append((p + [0, -60, 80], FROST * 7 * g[1]))) if g else None; y, l0 = R.wander(i, t); R.zed(so, sh, z, p + [y, 0, 0], np.pi, TH[i], [.05, 1, 0], 230, 190, l0, t)
    return step, draw
def dart(S):
    from voidlook import SEG, GAP; G, R, H = S.G, S.R, S.H; sv, bite, cast, hm = (G.Model(n) for n in ('arcane_serpent', 'serpent_bite', 'serpent_cast', 'serpent_hit')); hs = Hands(S, 'arcane', ARC, back=.40, swell=.35); bt = CM.beats('dart')[0]; Z = [G.zombie(a, i + 1) for i, a in enumerate((35, 20, 50))]; st = [np.array(p, float) for p in ([-120, 430, 0], [10, 540, 0], [150, 440, 0])]; Q = []
    for i, b in enumerate(bt): m = H.W[S.fr(b + .02)][H.A.rig.b['Rf'][1 + i][2]]; p = m[:3, 3].copy(); c = st[i] + [0, 0, 78]; o = E.nz(np.array([(-.10, .06, .34)[i], 1., (.05, .16, .10)[i]])); Q.append(dict(b=b, at=p, d=o, go=0., path=[p.copy()], on=True, hit=None, M=G.trs(p, G.facing(o)), t=c, p0=p.copy()))
    def step(t, dt):
        hs.step(t, dt)
        for i, s in enumerate(Q):
            if R.at(('c', i), s['b']): R.reel.snd('serpent_cast_1' if i != 1 else 'serpent_cast_2', .62, 0, 0); R.ev.append((t, .003, 10)); (R.reel.snd('serpent_fly', .6, .06) if i == 0 else None)
            if t < s['b'] or not s['on']: continue
            sp = 1350 * dt; w = E.nz(s['t'] - s['at']); s['d'] = E.nz(s['d'] + (w - s['d']) * min(1, 8 * dt * (1 + s['go'] / 180))); s['at'] = s['at'] + s['d'] * sp; s['go'] += sp; g = s['go']; R_ = G.facing(s['d']); e = float(E.sm(g / 170)) * np.clip(np.linalg.norm(s['t'] - s['at']) / 200, .12, 1); h = s['at'] + R_[:, 0] * 22 * e * np.sin(g * .024 + i * 2.4) + R_[:, 2] * 13 * e * np.cos(g * .019 + i * 2.4); s['path'].append(h); s['M'] = G.trs(h, R_); R.P.emit(sv.ps, s['M'], 0, dt, attach=(lambda s=s: s['M']))
            if np.linalg.norm(s['t'] - s['at']) < 34: s['on'] = False; s['hit'] = t; q = s['t'] - [0, 14, 0]; MS_once(R, 'serpent_sparks', G.trs(q), .8); MS_once(R, 'serpent_motes', G.trs(q)); R.reel.snd(f'serpent_bite_{1 + i % 2}', .8); R.ev.append((t, .014, 9))
    def draw(t, f, so, fx, li, sh):
        hs.draw(t, f, fx, li)
        for i, s in enumerate(Q):
            q = G.grown(t, s['b'] - .01, .14, .14, .50); (fx.append((cast, G.trs(s['p0'], G.facing(E.nz(s['t'] - s['p0'])), q[0]), t, q[1], None)), li.append((s['p0'], ARC * 3 * q[1]))) if q else None
            if t >= s['b'] and s['on']:
                p = np.array(s['path'][::-1]); a = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))] if len(p) > 1 else np.zeros(1); nd = {}; Mi = np.linalg.inv(s['M']); q = np.array([[np.interp(j * GAP, a, p[:, k]) for k in range(3)] for j in range(SEG + 1)])
                for j in range(SEG): v = q[max(0, j - 1)] - q[j + 1]; nd[f'S{j}'] = Mi @ G.trs(q[j], G.facing(v if np.linalg.norm(v) > .5 else s['d']), min(1., .35 + a[-1] / 160) if j * GAP <= a[-1] + GAP else .001)
                fx.append((sv, s['M'], t + i * 2.4, 1., nd)); li.append((s['path'][-1], ARC * 1.6))
            if s['hit']:
                q = G.grown(t, s['hit'], .45, 1.35, .8); (fx.append((bite, G.trs(s['t'] - [0, 6, 0], G.rotz(i * 2.4), q[0]), t, q[1], None)) if q else None); q = G.grown(t, s['hit'], .24, .35, 1.3); (fx.append((hm, G.trs(s['t'] - [0, 14, 0], None, q[0]), t, q[1], None)), li.append((s['t'] - [0, 44, 0], ARC * 6 * q[1]))) if q else None
            y, l0 = R.wander(i, t); R.zed(so, sh, Z[i], st[i] + [y, 0, 0], np.pi - np.arctan2(*st[i][:2]) * .6, s['hit'] or 1e9, st[i] - s['p0'], 170, 200, l0, t)
    return step, draw
def MS_once(R, n, M, k=1.): import magespells as MS; MS.once(R, n, M, k)
def chain(S):
    import magespells as MS; G, R, H = S.G, S.R, S.H; bo = [G.Model(f'chain_bolt{k}') for k in range(6)]; cr = [G.Model(f'chain_crawl{k}') for k in range(4)]; pa = [G.Model(f'chain_palm{k}') for k in range(3)]; fl, gd = G.Model('chain_flash'), G.Model('chain_ground'); hs = Hands(S, 'shock', SHOCK, back=.45); bn = S.D.G_PS(R, 'chain_burn'); Z = [G.zombie(a, i + 1) for i, a in enumerate((35, 20, 50))]
    st = [np.array(p, float) for p in ([0, 400, 0], [-150, 490, 0], [130, 540, 0])]; ch = lambda i: st[i] + [0, -8, 84]; T0, OFF = S.B, CM.beats('chain')[1]; born = [T0 + .03, T0 + .11, T0 + .16]; die = [OFF - .22 + .06 * i for i in range(3)]
    def step(t, dt):
        hs.step(t, dt)
        if R.at('g', T0 - .14): R.reel.snd('chain_arc_2', .45)
        if R.at('c', T0): R.reel.snd('chain_strike_1', 1.); R.reel.snd('chain_loop', .62, .10, OFF - T0 - .05); R.ev.append((t, .014, 7))
        if R.at('o', OFF + .20): R.reel.snd('chain_arc_1', .35)
        for i in range(3):
            if R.at(('h', i), born[i]): MS.once(R, 'chain_spark', G.trs(ch(i))); (R.reel.snd(f'chain_arc_{i}', .7) if i else None)
            if born[i] < t < OFF: R.P.emit(bn, G.trs(st[i]), 0, dt); (MS.once(R, 'chain_spark', G.trs(ch(i)), .22) if R.at(('p', i, int((t - born[i]) / .16)), 0) else None)
            if R.at(('d', i), die[i]): MS.once(R, 'chain_spark', G.trs(ch(i)))
    def draw(t, f, so, fx, li, sh):
        hs.draw(t, f, fx, li); k = int(t * 20); rr = np.random.default_rng(k); live = T0 <= t < OFF; pu = .72 + .5 * rr.random(); q = np.array(H.palm(f, 'R')[0]); w = E.sm((t - T0 + .2) / .18) if t < T0 else (1. if live else max(0, 1 - (t - OFF) / .32))
        if w > 0: fx.append((pa[k % 3], G.trs(q, G.rotz(rr.uniform(0, 6)), .62 if S.first else .9), t, pu * w, None)); li.append((q, SHOCK * 2.2 * pu * w))
        if live:
            fx.append((bo[k % 6], MS.along(G, q, ch(0), (.62 if S.first else 1.) + .25 * rr.random()) @ MS.roll(rr.uniform(0, 6.28)), t, pu, None)); li.append(((q + ch(0)) / 2 + [0, 0, 20], SHOCK * 5 * pu)); [fx.append((bo[(k + 1 + 2 * b) % 6], MS.along(G, ch(0), ch(b), .72) @ MS.roll(rr.uniform(0, 6.28)), t, pu * .9, None)) for b in (1, 2) if t > born[b]]
        for i, (z, p) in enumerate(zip(Z, st)):
            y, l0 = R.wander(i, t); yaw = np.pi - np.arctan2(p[0], p[1]) * .6; sz = born[i] < t < die[i]
            if t > die[i]: R.zed(so, sh, z, p, yaw, die[i], p - [24, 34, 0], 100 + 20 * i, 210, 0, t)
            else: jt = np.random.default_rng(int(t * 30) * 7 + i); R.zed(so, sh, z, p + ([jt.normal(0, 1.5), jt.normal(0, 1.5), 0] if sz else [y, 0, 0]), yaw + (jt.normal(0, .07) if sz else 0), None, None, 0, 0, (-.16 + jt.normal(0, .06)) if sz else l0, t)
            if sz: fx.append((cr[(k + i) % 4], G.trs(p, G.rotz(rr.uniform(0, 6))), t, pu, None)); li.append((p + [0, -46, 88], SHOCK * 4 * pu))
            g = G.grown(t, born[i], .16, .35, 1.1); (fx.append((fl, G.trs(ch(i), None, g[0]), t, g[1], None)) if g else None); a = t - born[i]; (fx.append((gd, G.trs(p, G.rotz(i * 1.3), min(1, a * 9)), t, (.55 * pu if t < OFF else .55 * np.exp(-(t - OFF) * 2.4)), None)) if a > 0 else None)
    return step, draw
def sun(S):
    import magespells as MS; G, R, H = S.G, S.R, S.H; bm, bm0, pm, ht = (G.Model(n) for n in ('sun_beam', 'sun_beam0', 'sun_palm', 'sun_hit')); hs = Hands(S, 'sun', SUNL, back=.35, swell=.8); sp, bn = S.D.G_PS(R, 'sun_spray'), S.D.G_PS(R, 'sun_burn'); z = G.zombie(35, 1); p = np.array([0, 430., 0]); T0, OFF, UP, DN = S.B, CM.beats('sun')[1], .30, .28; die = OFF - .25; tg = p + [0, -12, 78]; reach = lambda t: 1 - (1 - np.clip((t - T0) / UP, 0, 1)) ** 2 if t < OFF else 1.
    def step(t, dt):
        hs.step(t, dt); q = H.palm(S.fr(t), 'R')[0]
        if R.at('c', T0 - .34): R.reel.snd('sun_start', 1.); R.reel.snd('sun_loop', .72, .30, OFF - T0 + .15)
        if R.at('k', T0 + UP * .8): R.ev.append((t, .012, 7)); R.reel.snd('sun_sear', .7)
        if T0 + UP * .8 < t < OFF: R.P.emit(sp, G.trs(tg, G.facing(E.nz(tg - q))), 0, dt)
        if T0 + UP < t < die + .5: R.P.emit(bn, G.trs(p if t < die else p + [0, 90, -40]), 0, dt)
    def draw(t, f, so, fx, li, sh):
        hs.draw(t, f, fx, li); q = np.array(H.palm(f, 'R')[0]); v = np.clip((t - T0 + .10) / .12, 0, 1) if t < T0 else 1 - np.clip((t - OFF) / DN, 0, 1); fk = 1 + .10 * np.sin(t * 61) * np.sin(t * 37); w0 = .95 if S.first else .8; gl = float(E.sm((t - T0 + .42) / .30)) * (t < T0)
        if gl > 0: li.append((q + [0, 0, 8], SUNL * 3.4 * gl))
        if v > 0: fx.append((pm, G.trs(q, G.rotz(t * 1.3), (.5 + .5 * v) * (.26 if S.first else .55)), t, v * fk, None)); li.append((q, SUNL * 2.6 * v))
        if T0 <= t < OFF + DN:
            d = tg - q; a = np.clip((t - OFF) / DN, 0, 1); p0, p1 = q + d * a, q + d * reach(t); n = np.linalg.norm(p1 - p0); m = max(1, int(np.ceil(n / 256)))
            if n > 6: [fx.append((bm if k or a > 0 else bm0, MS.along(G, p0 + (p1 - p0) * k / m, p0 + (p1 - p0) * (k + 1) / m, w0 * (.55 + .45 * min(1, reach(t))) * fk), t, 1., None)) for k in range(m)]
            li.append(((p0 + p1) / 2 + [0, 0, 30], SUNL * 4.5)); (fx.append((ht, G.trs(tg, G.facing(E.nz(d)) @ MS.roll(t * 2.2)[:3, :3], .8 * fk), t, 1., None)), li.append((tg + [0, -40, 26], SUNL * 8))) if t < OFF and reach(t) > .8 else None
        y, l0 = R.wander(0, t); k = np.clip((t - T0 - UP) / .3, 0, 1); (R.zed(so, sh, z, p + [0, 10, 0], np.pi, die, [0, 1, 0], 170, 190, 0, t) if t > die else R.zed(so, sh, z, p + [y * (1 - k), 12 * k, 0], np.pi, None, None, 0, 0, l0 - .28 * k + .03 * np.sin(t * 60) * k, t))
    return step, draw
def rift(S):
    import glpreview as GL; G, R, H = S.G, S.R, S.H; tr, op, gd, bl, snap = (G.Model(n) for n in ('rift_tear', 'rift_open', 'rift_ground', 'rift_blast', 'rift_snap')); hs = Hands(S, 'void', VL, back=.55, swell=.6); at = np.array([0, 430., 0]); Z = [G.zombie(a, i + 1) for i, a in enumerate((35, 20, 50))]; st = [np.array(p, float) for p in ([-215, 470, 0], [205, 510, 0], [40, 660, 0])]; pos = [x.copy() for x in st]; T0, LF = S.B - .02, 1.55; TB = T0 + LF; r = np.random.default_rng(8); deb = [(r.uniform(.5, .8), r.random(), r.uniform(0, 6.28), r.uniform(-1, 1), r.normal(0, 1, 3)) for _ in range(10)]; HR = 108
    def step(t, dt):
        hs.step(t, dt); q = t - T0
        if R.at('g', S.B - .26): R.reel.snd('rift_cast', .8)
        if R.at('o', T0): R.reel.snd('rift_open', 1., .02); R.reel.snd('rift_loop', .6, .2, LF - .1); R.reel.snd('rift_snap', 1.05, LF - GL.HITS)
        if R.at('d', T0 + .14): R.ev.append((t, .014, 7)); MS_once(R, 'rift_dust', G.trs(at), .55); R.S.append(G.Stones(at, 190, 3))
        if 0 <= q < LF:
            R.P.emit(tr.ps, G.trs(at), 0, dt if q < LF - .5 else 0)
            for p in pos:
                v = at - p; L = np.hypot(v[0], v[1])
                if L > 92 and q > .2: p += v / L * min(L - 82, 900 * (1 + 1.5 * (1 - L / 280)) * dt * .36)
        if R.at('b', TB): R.ev.append((t, .026, 5)); MS_once(R, 'rift_dust', G.trs(at), 1.5); MS_once(R, 'rift_snap_motes', G.trs(at)); R.S.append(G.Stones(at, 330, 5)); R.P.b = [b for b in R.P.b if not b[6]['name'].startswith('PSYS_in')]
    def draw(t, f, so, fx, li, sh):
        hs.draw(t, f, fx, li); q = t - T0; e_ = R.sc.eye if hasattr(R.sc, 'eye') else np.array([0, 0, 120.]); yaw = np.arctan2(-(e_[0] - at[0]), e_[1] - at[1]) + np.pi
        if 0 <= q < LF:
            o, z = GL.stretch(q + .05, LF + .05); M = G.trs(at) @ np.diag([o, o, 1, 1.]) @ G.trs([0, 0, HR * (1 - z)]) @ np.diag([1, 1, z, 1.]); nd = {}; Mi = np.linalg.inv(M); hold = np.clip(q / .5, 0, 1) * np.clip((LF - q) / .3, 0, 1)
            for k, (ra, ph, a0, hh, ax) in enumerate(deb): p = (q * ra + ph) % 1; Rr = 190 * (1 - p) ** 1.25 + 4; an = a0 + 2.6 * p ** 1.5; loc = G.trs(at, G.rotz(yaw)) @ np.array([Rr * np.cos(an), Rr * np.sin(an) * .55 - 6 * (1 - p), HR + hh * 75 * (1 - p) - 30 * (1 - p) ** 2, 1]); nd[f'Deb{k}'] = Mi @ G.trs(loc[:3], S.D.spin(ax / np.linalg.norm(ax), q * 5 + k), max(.001, hold * min(1, p * 5) * min(1, (1 - p) * 4)))
            fx.append((tr, M, q, min(1, q * 10 + .1), nd)); fl = .82 + .18 * np.sin(t * 31) * np.sin(t * 17.3); li += [(at + [0, -26, 110], VL * 4.2 * min(1, o) * fl), (at + [0, 60, 90], VL * 2.6 * min(1, o) * fl)]; g = G.grown(q, .08, .34, .30, 1.2); (fx.append((op, G.trs(at + [0, -4, 108], G.rotz(yaw), g[0]), t, g[1], None)), li.append((at + [0, -40, 110], np.array([.7, .35, 1.]) * 9 * g[1]))) if g else None
        if q > .10: e = np.clip((q - .10) / .3, 0, 1); e = 1 - (1 - e) ** 3; fx.append((gd, G.trs(at, None, .05 + .95 * e), t, 1 if q < LF else np.exp(-(q - LF) * 1.5), None))
        if t > TB:
            for m, lf, a_, b, z in ((bl, .30, .28, 1.2, 108), (snap, .5, .55, 1.3, 0)): g = G.grown(t, TB, lf, a_, b); (fx.append((m, G.trs(at + [0, 0, z if z else 108 * (1 - g[0])], G.rotz(yaw), g[0]), t, g[1], None)) if g else None)
            g = G.grown(t, TB, .5, 0, 1); (li.append((at + [0, -30, 90], np.array([.7, .35, 1.]) * 14 * g[1] ** 2)) if g else None)
        for i, (z, p) in enumerate(zip(Z, pos)):
            v = at - p; y = np.arctan2(-v[0], v[1])
            if t > TB: j = 0; pp, j = G.hurl(p, -v, t - TB, 330 + 40 * np.sin(i * 3), 340); so += G.body(z, G.trs(pp, G.rotz(y) @ G.tilt(-j))); sh.append((pp[0], pp[1], 34 + 30 * abs(j), .75 * max(.2, 1 - pp[2] / 120)))
            else: k = np.clip((q - .2) * 4, 0, 1) if q > .2 else 0; y0 = np.pi - np.arctan2(p[0], p[1]) * .6; so += G.body(z, G.trs(p, G.rotz(y0 + ((y - y0 + np.pi) % (2 * np.pi) - np.pi) * k) @ G.tilt(.20 * k + .03 * np.sin(t * 9 + i)))); sh.append((p[0], p[1], 34, .75))
    return step, draw
def smear(S):
    """the poison drawn on under two fingers: wet and red where they have been, running to the point, then its fine drops off the edge"""
    G, R, H = S.G, S.R, S.H; w, V = K.weapon(G, 'sickle'); col = np.array([1., .10, .08]); orb = K.tinted(G.Model('hand_sun'), col); from voidlook import sysd; import subprocess; m = CM.MOVES['smear']; T0, T1 = .55 + m['beat'], .55 + m['end']; L = K.blade_line()
    P_, F_ = [], []
    for l in open('/tmp/sickle.obj'): q = l.split(); (P_.append(q[1:4]) if q and q[0] == 'v' else F_.append([int(x.split('/')[0]) - 1 for x in q[1:4]]) if q and q[0] == 'f' else None)
    P_, F_ = np.array(P_, float), np.array(F_); C = P_[F_].mean(1); from scipy.spatial import cKDTree as KT; d, near = KT(L).query(C); keep = C[:, 1] > 15.5; fn = np.cross(P_[F_[:, 1]] - P_[F_[:, 0]], P_[F_[:, 2]] - P_[F_[:, 0]]); N = np.zeros_like(P_); [np.add.at(N, F_[:, j], fn) for j in range(3)]; N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9; X = P_ + N * .05; NB = 40; seg = (near * NB // len(L)).clip(0, NB - 1); tx = G.tex(w[0][1]) if isinstance(w[0][1], str) else w[0][1]
    va = [R.vao(X, N, np.c_[P_[:, 0] * .05, P_[:, 1] * .05], F_[keep & (seg == k)], keep=True) if (keep & (seg == k)).any() else None for k in range(NB)]; edge = np.array([L[min(int((k + .5) / NB * len(L)), len(L) - 1)] for k in range(NB)]); u = lambda t: (lambda x: x * x * (3 - 2 * x))(float(np.clip((t - T0) / (T1 - T0), 0, 1)))
    def step(t, dt):
        f = S.fr(t); x = u(t); M = K.wmat(H, f)
        if R.at('s', T0 - .10): R.reel.snd('poison_cast_2', .75); R.reel.snd('poison_linger_loop_1', .32, .1, T1 - T0 + .3)
        if R.at('e', T1 + .02): R.reel.snd('poison_charge_full_1', .55); R.ev.append((t, .003, 10))
        if x > 0: n = max(4, int(x * 200)); Q = L[max(0, n - 26):n] if x < 1 else L; R.P.emit([sysd('PSYS_coat', 'mote', Q + np.random.default_rng(int(t * 60)).normal(0, .5, Q.shape), 230 if x < 1 else 34, (.55, .25), (.055, .02), (7, 4), -34, (1., .14, .10), 1., 2.2, fade=(.1, .5), scale=(1, .4))], M, 0, dt)
    def draw(t, f, so, fx, li, sh):
        x = u(t); M = K.wmat(H, f); so += K.held(w, M); p, n = H.palm(f, 'L'); k = float(1 - E.sm((t - T0 + .05) / .3) + E.sm((t - T1 - .45) / .4)); (fx.append((orb, G.trs(p, G.rotz(t * .6), .8 * k + .01), t, k, {'Orb': np.eye(4)})) if k > .02 else None); li.append((p, col * .9 * k))
        for q in range(NB):
            age = x * NB - q
            if va[q] is not None and age > 0: a = min(1, age / 2.); hot = np.exp(-age / 3.5) if x < 1 else .55 * np.exp(-(t - T1) * 3) + .10 * np.sin(t * 4 + q * .3); so.append((va[q], tx, tuple(np.array([.85, .055, .045]) * a * (1 + 1.6 * hot)), M, (.05, .55)))
        if 0 < x: z = M[:3, :3] @ L[min(int(x * 199), 199)] + M[:3, 3]; li.append((z + [0, -6, 4], col * 3.4 * (np.exp(-max(0, t - T1) * 4) * .9 + .14)))
    return step, draw
T3 = dict(eye=(-150, 128, 118), at=(0, 60, 82), fov=58)
SH = dict(   # title, set, what it throws, first person looks at, the side view
    fire=('Fireball', 'gathered by the shoulder, shoved out from the heel of the hand', 'mage', 'fireball', (0, 470, 88), dict(eye=(-172, 92, 114), at=(0, 96, 82), fov=56)), lance=('Ice Lance', 'drawn out like a spear, and thrown', 'mage', lance, (0, 470, 92), dict(eye=(-172, 92, 114), at=(0, 96, 84), fov=56)),
    dart=('Arcane Missiles', 'three flicks of the fingers, a missile off each', 'mage', dart, (0, 500, 92), dict(eye=(-175, 118, 116), at=(0, 74, 84), fov=56)), chain=('Chain Lightning', 'a clawed hand, held against the pull of it', 'mage', chain, (0, 470, 92), dict(eye=(-172, 92, 114), at=(0, 96, 82), fov=56)),
    sun=('Sunbeam', 'lifted to the light, turned over, leant on', 'mage', sun, (0, 470, 94), dict(eye=(-172, 92, 114), at=(0, 96, 88), fov=56)), rift=('Void Rift', 'the air taken hold of, wrung, and torn back', 'mage', rift, (0, 470, 96), dict(eye=(-172, 92, 114), at=(0, 104, 82), fov=58)),
    over=('Overcharge', "both hands' magic crushed together, wound back, driven out", 'mage', 'overcharge', (0, 680, 92), dict(eye=(-168, 92, 114), at=(0, 80, 84), fov=56)), raise_=('Summon', 'a grip taken in the earth, the dead hauled up out of it', 'necro', 'grave', (0, 260, 84), dict(eye=(-205, 88, 104), at=(0, 104, 74), fov=60)),
    smear=('A poison on the blade', 'two fingers drawn along it, and flicked off', 'alch', smear, (0, 500, 92), dict(eye=(-96, 132, 116), at=(2, 14, 92), fov=48)), wand=('The wand', 'the point snapped on to them, and held', 'alch', 'wand', (0, 400, 90), dict(eye=(-186, -22, 120), at=(4, 120, 82), fov=60)))
WHO = dict(mage='Battle-mage', necro='Necromancer', alch='Alchemist')
NEAR = dict(wand=dict(eye=(-62, 88, 104), at=(2, 66, 82), fov=38))      # (the grip, close to)
def go(name, first, near=False):
    t, cap, set_, b, at, side = SH[name]; side, cap = (NEAR[name], 'the grip, close to') if near else (side, cap); b = getattr(K, b) if isinstance(b, str) else b
    def build(S):
        S.move = name; step, draw = b(S)
        if not first: return step, draw
        P, e0, em = S.R.P, S.H.act.c, S.R.P.emit         # (through your own eyes: no puff of mist or smoke born right in your face, and the light in your own hands kept down so they never burn out)
        def emit(ps, M, *a, **k):
            if np.linalg.norm(np.asarray(M)[:3, 3] - e0) < 120: ps = [q for q in ps if q.get('kind') != 'smoke' and float(np.ravel(q.get('size', 0))[0]) < 2.]
            return em(ps, M, *a, **k)
        P.emit = emit
        def dr(t, f, so, fx, li, sh):
            q = []; draw(t, f, so, fx, q, sh); li += [(p, np.asarray(c) * (.42 if np.linalg.norm(p - e0) < 75 else 1.)) for p, c in q]
        return step, dr
    m = CM.MOVES[name]; kw = {} if first else side; K.go(f'cm_{name}{1 if first else 2 if near else 3}', set_, name, first, f'{WHO[set_]}: {t}', cap if not first else 'through your own eyes', build, t0=.30, t1=.55 + m['len'] + (.42 if name in ('rift',) else .22), at=at if first else kw.pop('at'), **kw)
if __name__ == '__main__':
    for v in sys.argv[2]: go(sys.argv[1], v == '1', v == '2')
