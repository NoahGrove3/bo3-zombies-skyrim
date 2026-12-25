"""The clips of the remade heavies (tools/heavies.py has the pieces). Every number of how a piece stands, grows and dies here is what the plugin will do."""
import wave, json, numpy as np, magespells as M
from coatreel import sm, out, over, sq, Dead, views, boom, splash, pool, psy, TAU
ONES = np.ones(3)
def begin(name):
    import doomshouts as D
    R = D.Run('hv_' + name); G = R.G
    for f in list((G.ROOT / 'assets/sound/v2').glob('*/*.wav')) + list((G.ROOT / 'assets/sound/un').glob('sp_bones.wav')):
        if f.stem not in G.SND and f.parent.name[:2] in ('18', '19', '12', '24', '10', '28', '29', '25', 'un'):
            w = wave.open(str(f)); a = np.frombuffer(w.readframes(10 ** 9), '<i2') / 32768. if w.getsampwidth() == 2 else None
            if a is None: continue
            a = a.reshape(-1, w.getnchannels()).mean(1); r = w.getframerate(); G.SND[f.stem] = a if r == 44100 else np.interp(np.arange(0, len(a), r / 44100), np.arange(len(a)), a)
    return R, G
def cat(p, n):   # (points spaced evenly along a line)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; q = np.linspace(0, s[-1], n); return np.c_[tuple(np.interp(q, s, p[:, i]) for i in range(3))]
VIO, ROS, WAT, GRF, WIN = np.array([.50, .16, 1.]), np.array([1., .35, .85]), np.array([.45, .75, .85]), np.array([.50, .50, .80]), np.array([.6, .75, .9])
T0 = .45

def keyhammer():
    R, G = begin('keyhammer'); ch, hk, ck = (G.Model(n) for n in ('hv_chain', 'hv_hook', 'hv_crack_small')); C0 = np.array([0., 300, 0]); Z = Dead(R, [C0, (-250, 430, 0), (230, 400, 0), (-150, 620, 0), (150, 640, 0), (330, 200, 0)]); N = 26; LK = 21.; HIT = T0; OUT = .20; PULL = T0 + .42; IN = T0 + .95; END = T0 + 3.0
    TG = {i: C0 + 58 * np.array([np.cos(a), np.sin(a), 0]) for i, a in zip((1, 2, 3, 4, 5), (2.75, .45, 1.95, 1.15, -.35))}; st = {i: Z.at[i].copy() for i in TG}
    def where(i, t): u = np.clip((t - PULL - .03 * i) / (IN - PULL), 0, 1); u = u * u * (2.2 - 1.2 * u); return st[i] + (TG[i] - st[i]) * u
    def step(t, dt):
        if R.at('w', T0 - .16): R.reel.snd('keyhammer_heavy_1', 1.)
        if R.at('h', HIT): R.ev.append((t, .022, 7)); psy(R, 'hv_ironspark', G.trs(C0 + [0, -16, 86])); psy(R, 'hv_dust_small', G.trs(C0)); R.reel.snd('champ_chain_1', .7) if 'champ_chain_1' in G.SND else None
        if R.at('p', PULL): R.reel.snd('chain_break_1', .55); R.ev.append((t, .012, 6))
        for i in TG:
            Z.at[i][:] = where(i, t)
            if R.at(('g', i), HIT + OUT * (.75 + .07 * i)): psy(R, 'hv_ironspark', G.trs(Z.at[i] + [0, -10, 80]), .5)
            if R.at(('d', i), IN): psy(R, 'hv_dust_small', G.trs(Z.at[i]), .45)
            if PULL < t < IN and R.at(('s', i, int(t * 24)), 0): psy(R, 'hv_dust_small', G.trs(Z.at[i]), .06)
    def draw(t, so, fx, li, sh):
        a = t - HIT
        if a > 0: fx.append((ck, sq(G.trs(C0), .3 + .7 * out(a / .15), .3 + .7 * out(a / .15), 1), t, 1., None))
        for i in TG:
            e = np.clip(a / (OUT * (.75 + .07 * i)), 0, 1); k = np.clip((t - END) / .35, 0, 1)
            if e <= 0 or k >= 1: continue
            p0 = C0 + [0, 0, 84]; p1 = Z.at[i] + [0, 0, 78]; d = p1 - p0; Ld = np.linalg.norm(d); taut = np.clip((t - PULL) / .10, 0, 1); u = np.linspace(0, 1, 40); sd = np.cross(d / (Ld + 1e-6), Z3); w = np.sin(np.pi * u); ln = p0 + d * u[:, None] * e + Z3 * (w * (46 * (1 - taut) * np.cos(a * 9 + i) - 16 * (1 - taut) - 5 * taut * (1 + np.sin(t * 40 + i) * .4 * (t < IN))))[:, None] + sd * (w * np.sin(u * 11 - a * 26) * 20 * np.exp(-a * 5) * (1 - taut))[:, None]
            s0 = np.linalg.norm(np.diff(ln, axis=0), axis=1).sum(); 
            if e >= 1:   # (it has them: the loops round the body)
                b = np.linspace(0, TAU * 1.7, 60); ap = np.arctan2(*(p0 - p1)[:2][::-1]); tight = 25 - 3 * taut; ln = np.vstack([ln[:-2], p1 + np.c_[np.cos(ap + b) * tight * 1.08, np.sin(ap + b) * tight * .9, 12 * np.sin(b * .5) - 16 + 32 * np.linspace(0, 1, 60)]])
            tot = np.linalg.norm(np.diff(ln, axis=0), axis=1).sum(); n = min(N, int(tot / LK) + 1); q = cat(ln, max(n, 3)); nd = {}
            for k_ in range(N):
                if k_ < n - 1: v = q[k_ + 1] - q[k_]; nd[f'S{k_}'] = G.trs((q[k_] + q[k_ + 1]) / 2 - [0, 0, 60 * k * k], G.facing(v), max(.001, 1 - k) * np.clip(np.linalg.norm(v) / LK, .8, 1.15))
                else: nd[f'S{k_}'] = G.trs([0, 0, -50], None, .001)
            fx.append((ch, np.eye(4), t, 1., nd)); li.append((q[min(n, len(q) - 1) // 2] + [0, -20, 12], np.array([.16, 1., .36]) * .26 * (1 - k))); li.append((q[-1] + [0, -26, 6], np.array([.16, 1., .36]) * .16 * (1 - k))); v = q[-1] - q[-2]
            if k < .5: fx.append((hk, G.trs(q[-1], G.facing(v), 1.), t, 1., None))
        if 0 < a < .2: li.append((C0 + [0, -40, 90], np.array([1., .6, .3]) * 3 * (1 - a / .2)))
        Z.draw(t, so, sh, {0: HIT}, held={i: (HIT + OUT, END) for i in TG} | {0: (HIT + .3, END)})
    views(R, 3.9, step, draw, "Jailor's Keyhammer - heavy", eye=((-10, -80, 150), (0, 430, 66), 56), side=((-560, 60, 300), (20, 420, 50), 52), end2=3.4)
from heavies import Z3

def bound():
    R, G = begin('bound'); gt, sh_, wl, br, sb, ck = (G.Model(n) for n in ('hv_gate', 'hv_gate_sheet', 'hv_bound_wall', 'hv_brand', 'hv_shadowburst', 'hv_gate_crack')); C0 = np.array([0., 400, 0]); Z = Dead(R, [C0 + p for p in ((-250, -190, 0), (210, -230, 0), (-330, 60, 0), (300, 70, 0), (-90, -330, 0), (430, 260, 0))]); st = [p.copy() for p in Z.at]; TG = [C0 + p for p in ((-62, -74, 0), (58, -86, 0), (-104, 26, 0), (106, 30, 0), (-8, -118, 0), (0, 0, 0))]; SN = T0 + 2.0; RUN = .36; IN = range(5); th = {i: SN + .05 for i in IN}; DIE = {0: SN + 1.0, 1: SN + 1.3, 3: SN + 1.55}; END = SN + 2.4
    def where(i, t): u = np.clip((t - T0 - .25 - .05 * i) / 1.55, 0, 1); return st[i] + (TG[i] - st[i]) * u ** 1.7
    def step(t, dt):
        if R.at('w', T0 - .12): R.reel.snd('td_slam', .8)
        if R.at('h', T0): R.ev.append((t, .030, 5.5)); R.reel.snd('gr_burst', .7); R.reel.snd('shadowfire_cast_1', .8); R.S.append(G.Stones(C0 - [80, 0, 0], 230, 4)); R.S.append(G.Stones(C0 + [80, 0, 0], 230, 9)); psy(R, 'hv_bound_dust', G.trs(C0), .55)
        if R.at('l', T0 + .3): R.reel.snd('shadowfire_charge_loop_1', .7, 0, 1.6)
        if T0 + .15 < t < SN: R.P.emit(sh_.ps, G.trs(C0), 0, dt)
        if R.at('s', SN): R.ev.append((t, .040, 5)); R.reel.snd('maceofbound_burst_2', 1.); R.reel.snd('shadowfire_burst_1', .9); psy(R, 'hv_shadowburst_p', G.trs(C0 + [0, 0, 100]), 1.3); psy(R, 'hv_bound_dust', G.trs(C0))
        if R.at('b', SN + .3): R.reel.snd('shadowfire_linger_loop_1', .4, 0, 1.9)
        for i in IN:
            Z.at[i][:] = where(i, min(t, SN))
            if th[i] + .05 < t < DIE.get(i, END) - .1: R.P.emit(br.ps, G.trs(Z.at[i]), 0, dt)
        for i, q in DIE.items():
            if R.at(('d', i), q): psy(R, 'hv_shadowburst_p', G.trs(Z.at[i] + [0, 0, 70])); R.reel.snd('maceofbound_burst_1', .9); R.ev.append((t, .016, 7))
    def draw(t, so, fx, li, sh):
        import doomshouts as D; a = t - T0; b = t - SN
        if a > 0: fx.append((ck, sq(G.trs(C0), .2 + .8 * out(a / .2), .2 + .8 * out(a / .2), 1), t, 1., None))
        if a > 0 and b < .5:
            u = over(a / .26); s = sm(b / .12); k = np.clip((b - .10) / .35, 0, 1); nd = {f'H{h}': G.trs(np.array([sx * (92 - 44 * s), 0, -240 * (1 - u) - 250 * k ** 1.5 + 1.5 * np.sin(t * 45 + h) * np.exp(-a * 5)]), D.spin(np.array([0, 1., 0]), -sx * (.16 * s + .10 * (1 - out(a / .4)))), 1.) for h, sx in enumerate((-1, 1))}; fx.append((gt, G.trs(C0), t, 1., nd))
        if a > .12 and b < .12: s = out((a - .12) / .30) * (1 - np.clip(b / .12, 0, 1)); fx.append((sh_, sq(G.trs(C0), .15 + .85 * s, 1, .2 + .8 * s), t, .9 * s, None)); li += [(C0 + [0, -70, 100], VIO * 3.0 * s * (.85 + .15 * np.sin(t * 21))), (C0 + [0, 90, 90], VIO * 1.5 * s)]
        c = b / RUN
        if 0 < c < 1.5: e = out(c, 1.8); k = np.clip((1.5 - c) / .5, 0, 1); fx.append((wl, sq(G.trs(C0), (.10 + .90 * e) * .833, (.10 + .90 * e) * .833, (.5 + .7 * np.sin(np.pi * min(1, c * .62))) * (.5 + .5 * k)), t, k ** 1.5, None)); li += [(C0 + [330 * e * np.sin(q), 330 * e * np.cos(q), 50.], VIO * 2.2 * k) for q in (0, 1.4, -1.4, 2.6, -2.6)]
        for i in IN:
            u = t - th[i]; en = DIE.get(i, END)
            if u > 0 and t < en + .3: s = over(u / .3) * np.clip((en + .25 - t) / .25, 0, 1); fx.append((br, sq(G.trs(Z.at[i]), 1, 1, s * (1 + .06 * np.sin(t * 9 + i))), t, min(1, s), None)); li.append((Z.at[i] + [0, -34, 80], VIO * 1.0 * s * (.85 + .15 * np.sin(t * 23 + i))))
        for i, q in DIE.items(): boom(G, fx, sb, Z.at[i] + [0, 0, 70], t, q, .5, .35, 1.5); (li.append((Z.at[i] + [0, 0, 80], VIO * 6 * np.exp(-(t - q) * 7))) if t > q else None)
        Z.draw(t, so, sh, th, thrown={i: DIE[i] for i in DIE}, held={i: (T0 + .3, SN) for i in IN}, far=130, up=250, frm=C0[:2])
    views(R, 5.0, step, draw, 'Mace of the Bound - heavy', eye=((0, -110, 160), (0, 370, 84), 58), side=((-620, -120, 300), (0, 390, 76), 52), end2=4.2)
def stomp():
    import heavies as H; R, G = begin('stomp'); sl, ck = G.Model('hv_slabs'), G.Model('hv_stomp_crack'); Z = Dead(R, [(-60, 220, 0), (120, 310, 0), (-230, 330, 0), (30, 450, 0), (290, 420, 0), (-330, 120, 0)]); C0 = np.array([0., 40, 0]); SPD = 1150.; r = np.random.default_rng(3); inf = {}
    for q, (Rr, n, w, h) in enumerate(H.RINGS):
        for k in range(n): nm = f'G{q}_{k}'; p = sl.nodes[nm]; inf[nm] = (p, T0 + np.hypot(*p[:2]) / SPD, h * r.uniform(.7, 1.25), r.normal(0, .5, 3), np.arctan2(p[1], p[0]))
    th = {i: T0 + np.linalg.norm(Z.at[i] - C0) / SPD for i in range(6)}
    def step(t, dt):
        if R.at('w', T0 - .10): R.reel.snd('gianttoe_stomp_1', 1.)
        if R.at('h', T0): R.ev.append((t, .040, 5)); R.reel.snd('long_slam', .8); R.reel.snd('gr_crumble', .55, .15); psy(R, 'hv_stomp_dust', G.trs(C0)); psy(R, 'hv_stomp_dirt', G.trs(C0)); R.S += [G.Stones(C0, 330, 4), G.Stones(C0, 460, 9)]
        for nm, (p, t1, h, s, a) in inf.items():
            if R.at(nm, t1): psy(R, 'hv_slab_dust', G.trs(p + C0), .5)
            if R.at(nm + 'l', t1 + .42): psy(R, 'hv_slab_dust', G.trs(p + C0), .5)
    def draw(t, so, fx, li, sh):
        a = t - T0
        if a > 0: e = np.clip(a * SPD / 520, 0, 1); fx.append((ck, sq(G.trs(C0), .04 + .96 * e, .04 + .96 * e, 1), t, 1., None))
        nd = {}
        for nm, (p, t1, h, s, a_) in inf.items():
            u = t - t1; T_ = .42
            if u <= 0: nd[nm] = G.trs(p - [0, 0, 40], None, .001); continue
            x = min(u / T_, 1); z = h * 4 * x * (1 - x) if x < 1 else 0; tl = (.55 * np.sin(np.pi * min(1, x)) + .20 * out(x)) * (.7 + .3 * s[0]); ax = np.array([np.sin(a_), -np.cos(a_), 0]); import doomshouts as D; settle = 5 + 3 * s[1]; nd[nm] = G.trs(p + [0, 0, z + settle * out(x) + 1.5 * np.sin(u * 30) * np.exp(-(u - T_) * 9) * (u > T_)], D.spin(ax, tl) @ G.rotz(s[2]), 1.)
        fx.append((sl, G.trs(C0), t, 1., nd)); Z.draw(t, so, sh, th, thrown=th, far=110, up=330)
    views(R, 2.8, step, draw, "Giant's Toe Club - heavy", eye=((0, -110, 168), (0, 330, 40), 62), side=((-700, -330, 380), (0, 180, 30), 52))
def split():
    import heavies as H; R, G = begin('split'); sl, ck, rv, wt = (G.Model(n) for n in ('hv_split_slabs', 'hv_split_crack', 'hv_river', 'hv_wet')); Z = Dead(R, [(-14, 230, 0), (18, 350, 0), (-20, 480, 0), (10, 600, 0), (200, 400, 0), (-210, 310, 0)]); SPD = 1500.; r = np.random.default_rng(6); t1 = lambda y: T0 + max(0, y - 40) / SPD; inf = {nm: (p, t1(p[1]), r.uniform(.6, 1.3), r.normal(0, .35, 3)) for nm, p in sl.nodes.items()}; th = {i: t1(Z.at[i][1]) for i in range(4)}
    import doomshouts as D
    def step(t, dt):
        if R.at('w', T0 - .10): R.reel.snd('long_slam', .9)
        if R.at('h', T0): R.ev.append((t, .030, 5)); R.reel.snd('acid_wave_1', .9, .05); R.reel.snd('gr_burst', .6); R.S.append(G.Stones([0, 60, 0], 260, 4))
        for nm, p in rv.nodes.items():
            if R.at(nm, t1(p[1]) + .05): psy(R, 'hv_spray', G.trs(p)); psy(R, 'hv_slab_dust', G.trs(p), .7)
        if R.at('m', T0 + .25): R.S.append(G.Stones([0, 420, 0], 240, 8))
    def draw(t, so, fx, li, sh):
        a = t - T0
        if a > 0: e = np.clip(a * SPD / H.LNS, 0, 1); fx.append((ck, sq(np.eye(4), 1, max(.03, e), 1), t, 1., None))
        w = a - .55
        if w > 0: e = out(w / .5); fx.append((wt, sq(G.trs([0, 345, .4]), .3 + .7 * e, 1, e), t, e, None))
        nd = {}
        for nm, (p, q, k, s) in inf.items():
            u = t - q
            if u <= 0: nd[nm] = G.trs(p - [0, 0, 40], None, .001); continue
            sd = 1 if p[0] > 0 else -1; x = min(1, u / .16); nd[nm] = G.trs(p + [sd * 9 * out(x), 0, 20 * over(x) * k + 1.2 * np.sin(u * 31) * np.exp(-u * 8)], D.spin(np.array([s[0], 1., 0]) / np.hypot(s[0], 1.), sd * (.50 + .15 * s[1]) * over(x)) @ G.rotz(s[2]), 1.)
        fx.append((sl, np.eye(4), t, 1., nd)); nd = {}
        for nm, p in rv.nodes.items(): u = (t - t1(p[1]) - .03) / .78; nd[nm] = G.trs(p - [0, 0, 74 * max(0, u - .45) ** 1.4 * 2.2], np.diag([.45 + .65 * out(u, 1.6), .5 + .6 * out(u, 1.6), .15 + 1.15 * np.sin(np.pi * min(1, .10 + .78 * u))]), 1.) if 0 < u < 1 else G.trs([0, 0, -200], None, .001)
        if a > 0: fx.append((rv, np.eye(4), t, 1., nd)); li.append((np.array([0, 330, 120]), WAT * .8 * np.exp(-a * 1.5)))
        Z.draw(t, so, sh, th, thrown=th, far=120, up=330, frm=(0, 0))
    views(R, 2.9, step, draw, 'Riverstone Halberd - heavy', eye=((-34, -90, 156), (0, 380, 40), 56), side=((-590, 40, 230), (0, 330, 40), 52))
def bones():
    import doomshouts as D; R, G = begin('bones'); bn = G.Model('hv_bones'); C0 = np.array([0., 330, 0]); Z = Dead(R, [C0, (-130, 400, 0), (120, 380, 0), (-60, 480, 0), (190, 520, 0), (-240, 280, 0)]); r = np.random.default_rng(12); N = 30; v = r.normal(0, 1, (N, 3)) * [1, 1, .55]; v /= np.linalg.norm(v, axis=1, keepdims=True); v[:, 2] = np.abs(v[:, 2]) * .9 + .18; v *= r.uniform(330, 720, (N, 1)); w = r.normal(0, 9, N); ax = r.normal(0, 1, (N, 3)); ax /= np.linalg.norm(ax, axis=1, keepdims=True); p0 = C0 + r.normal(0, 1, (N, 3)) * [8, 7, 0] + np.c_[np.zeros((N, 2)), r.uniform(18, 108, N)]; T1 = T0 + .35; th = {i: T1 + .07 + .02 * i for i in range(1, 6)}
    def fly(k, u):
        air = (v[k][2] + np.sqrt(v[k][2] ** 2 + 2 * 980 * p0[k][2])) / 980; q = min(u, air); p = p0[k] + v[k] * q - [0, 0, 490 * q * q]
        if u > air: b = u - air; p = p + np.array([*(v[k][:2] * .16 * (1 - np.exp(-b * 5))), 0]); p[2] = 3 + 16 * max(0, np.sin(min(1, b / .28) * np.pi)) * (b < .28); q = air + .4 * (1 - np.exp(-b * 5))
        return p, w[k] * q
    def step(t, dt):
        if R.at('w', T0): R.reel.snd('necro_burn', .5)
        if R.at('h', T1): R.reel.snd('brew_boneburst_1', 1.); R.reel.snd('sp_bones', .7, .05) if 'sp_bones' in G.SND else None; R.ev.append((t, .026, 6)); psy(R, 'hv_bone_puff', G.trs(C0 + [0, 0, 62])); psy(R, 'hv_dust_small', G.trs(C0), .7)
    def draw(t, so, fx, li, sh):
        a = t - T1
        if a >= 0:
            nd = {f'N{k}': G.trs(*(lambda q: (q[0], D.spin(ax[k], q[1])))(fly(k, a)), max(.001, 1 - np.clip((a - 2.2 - .02 * k) / .4, 0, 1))) for k in range(N)}; fx.append((bn, np.eye(4), t, 1., nd)); li.append((C0 + [0, -20, 80], VIO * 6 * np.exp(-a * 6)))
        else: li.append((C0 + [0, -30, 80], VIO * 2.6 * np.clip((t - T0) / .35, 0, 1) * (.7 + .3 * np.sin(t * 50))))
        z, at = Z.z, Z.at; full = list(zip(Z.z, Z.at)); Z.z = z if a < 0 else [z[1]] + z[1:]; keep0 = Z.at[0].copy(); 
        if a >= 0: Z.at[0][:] = [0, -9000, 0]
        Z.draw(t, so, sh, th, thrown={i: th[i] for i in (1, 2, 3)}, held={0: (T0, T1)}, far=110, up=230, frm=C0[:2]); Z.z = z; Z.at[0][:] = keep0
    views(R, 3.5, step, draw, 'Bone Burst - perk (a summon falls)', eye=((0, -40, 138), (0, 400, 66), 52), side=((-470, 40, 170), (10, 370, 62), 48))
def star():
    import doomshouts as D; R, G = begin('star'); cr, thr, fl = (G.Model(n) for n in ('hv_star_shards', 'hv_star_threads', 'hv_star_flash')); C0 = np.array([0., 400, 0]); CC = C0 + [0, 0, 92]; r = np.random.default_rng(14); N = 26; Z = Dead(R, [C0 + [300 * np.cos(a), 300 * np.sin(a) * .9, 0] for a in (-1.9, -.5, .7, 1.9, 3.0)] + [(420, 700, 0)]); LV = T0 + .15; PULL = T0 + .25; END = T0 + 2.0; ph = r.uniform(0, TAU, N); rad = r.uniform(34, 96, N); inc = r.normal(0, .5, (N, 2)); v = r.normal(0, 1, (N, 3)); v /= np.linalg.norm(v, axis=1, keepdims=True); a0 = [np.arctan2(*(p - C0)[:2][::-1]) for p in Z.at]
    spin = lambda t: 2.0 * (t - T0) + 2.3 * max(0, t - PULL) ** 2.0
    def lift(i, t): u = sm((t - PULL - .04 * i) / .75); a = a0[i] + .55 * spin(t) * u; d = 285 * (1 - u) + (74 + 9 * (i % 3)) * u; return C0 + np.array([np.cos(a) * d, np.sin(a) * d * (.9 + .1 * u), (26 + 24 * np.sin(t * 3 + i * 2) + 9 * i % 20) * u]), u, a
    def step(t, dt):
        if R.at('w', T0 - .25): R.reel.snd('spirit_cast_1', .7)
        if R.at('o', T0): R.reel.snd('altar_surge_1' if 'altar_surge_1' in G.SND else 'spirit_burst_1', .6); R.reel.snd('spirit_charge_loop_1', .7, .2, END - T0 - .2); psy(R, 'hv_star_burst', G.trs(CC), .35)
        if T0 < t < END: R.P.emit(thr_ps, G.trs(CC, G.rotz(-spin(t))), 0, dt * (1 + 1.5 * (t > PULL)))
        if R.at('b', END): R.reel.snd('arcane_burst_1', 1.); R.reel.snd('ice_shatter_1', .9); R.reel.snd('spirit_burst_2', .8); R.ev.append((t, .034, 5)); psy(R, 'hv_star_burst', G.trs(CC)); psy(R, 'hv_dust_small', G.trs(C0), 1.2)
    thr_ps = json.loads((G.W / 'hv_star_dust_psys.json').read_text())
    def draw(t, so, fx, li, sh):
        a = t - T0; nd = {}; b = t - END
        for k in range(N):
            e = out(np.clip(a / .4, 0, 1)); R_ = rad[k] * e * (1 - .35 * sm((t - END + .35) / .35)); q = ph[k] + spin(t) * (1.5 - rad[k] / 130); p = CC + np.array([np.cos(q) * R_, np.sin(q) * R_, R_ * (np.cos(q) * inc[k][0] + np.sin(q) * inc[k][1])]); d = np.array([-np.sin(q), np.cos(q), .2]); s = e
            if b > 0: p = CC + v[k] * (30 + 900 * out(b / .8, 1.8) * .55) - [0, 0, 300 * b * b]; d = v[k]; s = np.clip((.75 - b) / .3, 0, 1)
            nd[f'C{k}'] = G.trs(p, G.facing(d) @ G.rotz(0) @ np.array([[np.cos(t * 7 + k), 0, np.sin(t * 7 + k)], [0, 1, 0], [-np.sin(t * 7 + k), 0, np.cos(t * 7 + k)]]), max(.001, 1.15 * s))
        if a > 0 and b < .8: fx.append((cr, np.eye(4), t, 1., nd)); g = np.clip(a / .4, 0, 1) * (1 if b < 0 else np.exp(-b * 9)); li += [(CC, ROS * (1.6 + 1.6 * sm((t - PULL) / 1.6)) * g), (CC + [0, -90, -40], ROS * 1.1 * g)]
        if 0 < a and b < .12: k_ = 1 - np.clip(b / .12, 0, 1); fx.append((thr, G.trs(CC, G.rotz(spin(t)), (.25 + .75 * out(a / .6)) * (1 - .3 * sm((t - END + .35) / .35))), t, k_ * min(1, a * 3), None)); fx.append((thr, G.trs(CC, D.spin(np.array([1., 0, 0]), .9) @ G.rotz(-1.4 * spin(t)), .72), t, .7 * k_ * min(1, a * 3), None))
        boom(G, fx, fl, CC, t, END, .32, .4, 1.6, 1.); (li.append((CC, ROS * 9 * np.exp(-b * 7))) if b > 0 else None)
        for i, z in enumerate(Z.z):
            if i == 5: R.zed(so, sh, z, Z.at[5], np.pi, lean=.05, t=t); continue
            p, u, an = lift(i, min(t, END)); st_ = p if t > PULL else Z.at[i]; 
            if b > 0: d = p - C0; R.zed(so, sh, z, p * [1, 1, 0] + [0, 0, p[2] * max(0, 1 - b * 4)], an + np.pi / 2, END, d, 190, 260, 0, t); continue
            M_ = G.trs(st_, D.spin(np.array([-np.sin(an), np.cos(an), 0]), -1.05 * u + .12 * np.sin(t * 5 + i) * u) @ G.rotz(np.pi - np.arctan2(*(Z.at[i])[:2]) * (1 - u) + an * u)); so += G.body(z, M_); sh.append((st_[0], st_[1], 40, .6 * (1 - .5 * u)))
    views(R, 3.6, step, draw, "Azura's Fallen Star", eye=((0, -120, 150), (0, 400, 86), 50), side=((-560, 120, 260), (0, 400, 84), 48), end2=3.3)
def wail():
    R, G = begin('wail'); mn, ck = G.Model('hv_mourners'), G.Model('hv_wail_crack'); Z = Dead(R, [(-40, 260, 0), (150, 350, 0), (-210, 370, 0), (60, 500, 0), (-90, 610, 0), (300, 260, 0)]); N = 9; SP = 880.; C0 = np.array([0., 46, 0]); an = np.array([0, .34, -.34, .72, -.72, 1.2, -1.2, 2.0, -2.0]); dl = np.array([0, .05, .09, .12, .03, .10, .07, .02, .11]); ps = json.loads((G.W / 'hv_mourn_trail_psys.json').read_text()); LIFE = .96; th = {i: T0 + np.linalg.norm(Z.at[i] - C0) / SP + .04 for i in range(6)}
    def at(k, t): u = t - T0 - dl[k]; s = SP * u * (1 - .18 * u); d = np.array([np.sin(an[k]), np.cos(an[k]), 0]); sd = np.array([d[1], -d[0], 0]); return u, C0 + d * s + sd * 16 * np.sin(u * 8 + k) + [0, 0, 7 + 6 * np.sin(u * 11 + k * 2)], np.arctan2(-d[0], d[1]) - .15 * np.cos(u * 8 + k)
    def step(t, dt):
        if R.at('w', T0 - .12): R.reel.snd('griefblade_heavy_1', 1.); R.reel.snd('yell_howl_1', .30) if 'yell_howl_1' in G.SND else None
        if R.at('h', T0): R.ev.append((t, .024, 5)); psy(R, 'hv_wail_dust', G.trs(C0))
        for k in range(N):
            u, p, y = at(k, t)
            if 0 < u < LIFE - .1: R.P.emit(ps, G.trs(p, G.rotz(y)), 0, dt)
    def draw(t, so, fx, li, sh):
        a = t - T0; nd = {}
        for k in range(N):
            u, p, y = at(k, t); s = out(u / .18) * np.clip((LIFE - u) / .22, 0, 1) if 0 < u < LIFE else 0; nd[f'M{k}'] = G.trs(p, G.rotz(y) @ np.diag([1.05 * s + .001, 1.05 * (2 - s) * (s > 0) + .001, 1.05 * s ** .7 + .001]))
            if s > 0 and k < 5: li.append((p + [0, 0, 70], GRF * .7 * s))
        if a > 0: fx.append((ck, sq(G.trs(C0), out(a / .2), out(a / .2), 1), t, 1., None)); fx.append((mn, np.eye(4), t, 1., nd))
        Z.draw(t, so, sh, th)
    views(R, 2.5, step, draw, 'Grief Blade - heavy', eye=((0, -80, 146), (0, 400, 66), 56), side=((-620, 60, 220), (0, 330, 60), 52))
def gust():
    import doomshouts as D; R, G = begin('gust'); gs, tn = G.Model('hv_gust'), G.Model('hv_torn'); Z = Dead(R, [(-30, 250, 0), (130, 340, 0), (-150, 400, 0), (40, 500, 0), (-90, 640, 0), (230, 600, 0)]); SP = 1500.; W3 = ((T0, .22, 2.4), (T0 + .13, -.30, 3.1), (T0 + .27, .08, 3.9)); LN = 840.; r = np.random.default_rng(5); th = {i: T0 + .06 + Z.at[i][1] / SP for i in range(6)}; N = 22; rv = np.c_[r.normal(0, 190, N), r.uniform(560, 1150, N), r.uniform(150, 420, N)]; r0 = np.c_[r.normal(0, 60, N), r.uniform(60, 460, N), np.full(N, 3.)]; rt = T0 + .03 + r0[:, 1] / SP; ax = r.normal(0, 1, (N, 3)); ax /= np.linalg.norm(ax, axis=1, keepdims=True)
    def step(t, dt):
        if R.at('w', T0 - .16): R.reel.snd('windcutter_heavy_1', 1.)
        for q, (t1, tl, s) in enumerate(W3):
            if R.at(q, t1): R.ev.append((t, .012, 6)); R.reel.snd('wind_burst_1', .5)
            u = t - t1
            if 0 < u < LN / SP: R.P.emit(gs.ps, G.trs([0, 60 + SP * u, 70], None, 1 + 1.4 * u), 0, dt)
            for k in range(7):
                if R.at((q, k), t1 + .05 + k * .07): psy(R, 'hv_dust_small', G.trs([0, 110 + k * 105, 0]), .22)
    def draw(t, so, fx, li, sh):
        for t1, tl, s in W3:
            u = (t - t1) * SP / LN
            if 0 < u < 1.12: k = np.clip((1.12 - u) / .30, 0, 1); g = .55 + (s - .55) * out(u, 1.2) * .62; fx.append((gs, G.trs([0, 50 + LN * u, 74], np.array([[np.cos(tl), 0, np.sin(tl)], [0, 1, 0], [-np.sin(tl), 0, np.cos(tl)]]), g), t, .85 * k * min(1, u * 9), None)); li.append((np.array([0, 50 + LN * u, 80]), WIN * .8 * k))
        nd = {}
        for k in range(N): u = t - rt[k]; p = r0[k] + rv[k] * min(u, 1.1) * [1, .75, 1] - [0, 0, 330 * u * u] if u > 0 else r0[k]; nd[f'D{k}'] = G.trs([p[0], p[1], max(p[2], 2)], D.spin(ax[k], min(u, 1.2) * 11), 1. if 0 < u < 2.0 else .001)
        fx.append((tn, np.eye(4), t, 1., nd)); Z.draw(t, so, sh, th, thrown=th, far=330, up=300)
    views(R, 2.5, step, draw, 'Windcutter - heavy', eye=((-10, -80, 146), (0, 420, 66), 56), side=((-660, 90, 230), (0, 400, 66), 52))
def fog():
    R, G = begin('fog'); gh = G.Model('hv_lost'); ps = json.loads((G.W / 'hv_fog_psys.json').read_text()); C0 = np.array([0., 340, 0]); Z = Dead(R, [(-40, 250, 0), (130, 330, 0), (-200, 380, 0), (60, 480, 0), (-80, 600, 0), (260, 520, 0)]); st = [p.copy() for p in Z.at]; r = np.random.default_rng(8); STAY = 4.2; w = r.uniform(-1, 1, (6, 2)); a0 = np.arange(7) * TAU / 7 + r.uniform(-.3, .3, 7); rr = r.uniform(130, 400, 7)
    def step(t, dt):
        if R.at('w', T0 - .12): R.reel.snd('mistblade_heavy_1', 1.)
        if R.at('h', T0): psy(R, 'hv_fog_roll', G.trs(C0)); R.ev.append((t, .010, 6))
        if T0 + .05 < t < T0 + STAY - .8: R.P.emit(ps, G.trs(C0), 0, dt * (3.0 if t < T0 + .5 else 1.))
        if R.at('l', T0 + .8): R.reel.snd('spirit_linger_loop_1', .4, 0, 3.2)
        for i in range(6): q = max(0, t - T0 - .4); Z.at[i][:] = st[i] + [36 * np.sin(q * .8 + i) * min(1, q) * w[i][0], 30 * np.sin(q * .6 + 2 * i) * min(1, q), 0]
    def draw(t, so, fx, li, sh):
        a = t - T0; nd = {}
        for k in range(7): u = a - .5 - .12 * k; s = np.clip(u / .8, 0, 1) * np.clip((STAY - .3 - a) / .8, 0, 1); q = a0[k] + .42 * u * (-1) ** k; p = C0 + [np.cos(q) * rr[k], np.sin(q) * rr[k], 5 + 5 * np.sin(u * 2 + k)]; nd[f'M{k}'] = G.trs(p, G.rotz(q + (0 if k % 2 == 0 else np.pi)), .96 * s + .001)
        if a > .5: fx.append((gh, np.eye(4), t, .8, nd))
        if a > 0: li.append((C0 + [0, -60, 120], np.array([.55, .70, .90]) * .75 * np.clip(a, 0, 1) * np.clip(STAY - a, 0, 1)))
        Z.draw(t, so, sh, {i: T0 + .2 + .04 * i for i in range(6)}, yaw={i: np.pi + (1.9 * np.sin((t - T0) * .9 * w[i][0] + i) * np.clip(a - .5, 0, 1)) for i in range(6)})
    views(R, 5.2, step, draw, 'Mistblade - heavy', eye=((0, -110, 150), (0, 380, 66), 56), side=((-690, -60, 280), (0, 350, 50), 52), end2=4.)
def venom():
    R, G = begin('venom'); vb, vp, vv = (G.Model(n) for n in ('hv_venom_burst', 'hv_venom_pool', 'hv_venom_veins')); Z = Dead(R, [(-30, 240, 0), (140, 330, 0), (-190, 350, 0), (40, 460, 0), (270, 300, 0)]); th = {0: T0 + .45, 1: T0 + .60, 2: T0 + .72, 3: T0 + .88}; PG = np.array([.45, .70, .20])
    def step(t, dt):
        if R.at('w', T0 - .10): R.reel.snd('sacrifice_heavy_1', 1.)
        for i, q in th.items():
            if R.at(i, q): psy(R, 'hv_venom_spray', G.trs(Z.at[i] + [0, 0, 74])); R.reel.snd('pz_vein_burst', .8); R.ev.append((t, .014, 7))
    def draw(t, so, fx, li, sh):
        for i, q in th.items():
            u = (t - T0) / (q - T0)
            if 0 < u < 1: y, ln = R.wander(i, t); s = .92 + .10 * u + .02 * np.sin(t * 50); d = Z.at[i]; fx.append((vv, G.trs(d + [.35 * np.sin(t * 61 + i), 0, 0], G.rotz(np.pi - np.arctan2(d[0], d[1] + 40) + .12 * np.sin(i * 2.) + np.pi), 1.) @ np.diag([s, s, 1, 1]), t, 1., None))
            splash(G, fx, vb, Z.at[i] + [0, 0, 66], t, q, .66, 1.05); pool(G, fx, vp, Z.at[i], t, q + .28, 2.0, 1.1); (li.append((Z.at[i] + [0, -40, 80], PG * 1.7 * np.exp(-(t - q) * 5))) if t > q else None)
        Z.draw(t, so, sh, th, held={i: (T0, th[i]) for i in th}, thrown={i: th[i] for i in (0, 1, 3)}, far=60, up=170)
    views(R, 3.3, step, draw, 'Sacrifice Knife - heavy', eye=((0, -70, 146), (0, 370, 56), 54), side=((-520, -20, 220), (30, 330, 50), 50))
def toll():
    import doomshouts as D; R, G = begin('toll'); bl, ck = G.Model('hv_bell'), G.Model('hv_toll_crack'); C0 = np.array([0., 290, 0]); Z = Dead(R, [C0, (-150, 380, 0), (170, 350, 0), (30, 470, 0), (-260, 260, 0), (330, 520, 0)]); BE = C0 + [0, 0, 150]; TOLL = T0 + .42; END = T0 + 2.6; th = {i: TOLL + np.linalg.norm(Z.at[i] - C0) / 900 for i in range(5)}
    def step(t, dt):
        if R.at('w', T0 - .05): R.reel.snd('spirit_cast_2', .5)
        if R.at('h', TOLL): R.reel.snd('gravebell_toll_1', 1.); R.reel.snd('sx_bell_toll_1', .8); R.ev.append((t, .024, 4)); psy(R, 'hv_toll_dust', G.trs(C0))
        if R.at('h2', TOLL + .75): R.reel.snd('gravebell_toll_1', .55); psy(R, 'hv_toll_dust', G.trs(C0), .45); R.ev.append((t, .010, 5))
        if T0 + .1 < t < END: R.P.emit(bl.ps, G.trs(BE), 0, dt)
    def draw(t, so, fx, li, sh):
        a = t - T0; k = np.clip((t - END) / .4, 0, 1); s = out(a / .3) * (1 - k); sw = -.42 * np.cos((t - T0) / .42 * np.pi / 2 * 1.0) if t < TOLL else .40 * np.sin((t - TOLL) * TAU / 1.5) * np.exp(-(t - TOLL) * .55); q = t - TOLL; rg = .010 * np.sin(q * 95) * np.exp(-q * 5) if q > 0 else 0; piv = np.array([0, 0, 88.])
        if a > 0 and k < 1: Rt = D.spin(np.array([1., 0, 0]), sw); fx.append((bl, G.trs(BE + piv - Rt @ piv * s + [0, 0, 30 * (1 - out(a / .35, 3)) + 40 * k ** 2], Rt @ np.diag([1 + rg, 1 - rg, 1]), max(.001, s)), t, 1 - k, None)); li.append((BE + [0, -60, 0], np.array([.45, .80, .70]) * (.7 + 2.2 * np.exp(-max(0, q) * 4) * (q > 0)) * (1 - k)))
        if q > 0: fx.append((ck, sq(G.trs(C0), out(q / .15), out(q / .15), 1), t, 1., None))
        Z.draw(t, so, sh, th, held={i: (th[i] + .25, END + .4) for i in range(5)}, frm=C0[:2] - [0, 1])
    views(R, 3.6, step, draw, 'Gravebell Mace - every 5th hit', eye=((0, -110, 150), (0, 330, 104), 52), side=((-520, 10, 210), (0, 310, 100), 50))
class Blast:
    """the yell's front of air (tools/shoutcastview.py Yell, approved Dec 24 and picked for Voice of the Mountain Dec 25, 13:34: "The yell blast is good"), as wide and as long as what it hurts"""
    def __init__(s, reach, half, life, mouth):
        from shoutcastview import Yell
        class Y(Yell):
            LIFE = life
            def R(q, a): return 10 + (reach - 10) * (1 - (1 - min(1, a / life)) ** 1.55)
        y = s.y = Y('cast'); r = np.random.default_rng(3); n = 70000; ch = np.cos(np.radians(half)); c = 1 - (1 - ch) * r.random(n) ** .9; ph = r.random(n) * TAU; q = np.sqrt(1 - c * c); y.d = np.c_[c, q * np.cos(ph), q * np.sin(ph)]; y.deep = np.where(r.random(n) < .55, r.normal(0, .010, n), -r.exponential(.20, n)); y.edge = np.clip((c - ch) / (1 - np.cos(np.radians(half * .65))), 0, 1); s.reach, s.life, s.half, s.m = reach, life, half, np.array(mouth, float)
    def when(s, d): return s.life * (1 - max(0, 1 - (d - 10) / (s.reach - 10)) ** (1 / 1.55))      # (when it has come that far)
def fus():
    B = {}
    def one(name, title, reach, half, life, at, eye, side, far, up, snd, big):
        import json; R, G = begin(name); Z = Dead(R, at); m = np.array([0, 40., 92]); b = Blast(reach, half, life, m); th = {i: T0 + b.when(np.linalg.norm(p[:2] - m[:2])) for i, p in enumerate(Z.at)}; ds = json.loads((G.W / 'yell_dust_psys.json').read_text()); fr = np.arange(75, reach * .98, 78.); r = np.random.default_rng(4); cam = {}
        # (fine dust jumping off the ground just as the front runs over it, scattered, thinner the farther it has come)
        spots = [(T0 + b.when(np.hypot(g, 92)), np.array([np.sin(a), np.cos(a), 0]) * g + m * [1, 1, 0], a, .55 + g / 900, 1 - .45 * g / reach) for g, a in ((np.sqrt(r.uniform(.012, .95)) * reach, np.radians(half) * r.uniform(-.92, .92)) for _ in range(60 if big else 20))]
        def step(t, dt):
            if R.at('w', T0 - .03): R.reel.snd(snd, 1.)
            if R.at('h', T0): R.ev.append((t, .030 if big else .016, 5)); cam['a'] = 0
            for i, (w, p, a, k, l) in enumerate(spots):
                if R.at(('d', i), w): R.P.emit([dict(q, once=None, rate=q['rate'] * .8 * q['once'] / .02, tint=[.20, .18, .155], alpha=.22 * l, P=[[float(x), float(y), 2.] for x, y in r.normal(0, 1, (50, 2)) * [75, 48]]) for q in ds], G.trs(p, G.rotz(-a), k), 0, .02)
        def draw(t, so, fx, li, sh): Z.draw(t, so, sh, th, thrown=th, far=far, up=up)
        shot = R.shot
        def bent(draw_, tk):
            I = shot(draw_, tk); a = R.t - T0
            if a < 0: return I
            b.y.w = [m, np.array([0, 1., .03]) / np.linalg.norm([0, 1, .03]), a, R.cam == 0]; return b.y.bend(np.ascontiguousarray(I), R.sc.VP, None)
        R.shot = bent; views(R, 2.6 if big else 2.1, step, draw, title, eye=eye, side=side)
    # (70 units to the metre: 5 m = 350, 12 m = 840)
    one('fus', 'Voice of the Mountain - heavy, FUS (5 m)', 350., 53., .46, [(-20, 170, 0), (105, 235, 0), (-130, 250, 0), (35, 330, 0)], ((0, -60, 140), (0, 420, 70), 58), ((-560, 20, 200), (0, 210, 60), 50), 210, 260, 'voiceofmountain_fus_1', False)
    one('fusrodah', 'Voice of the Mountain - charged, FUS RO DAH (12 m)', 840., 60., .56, [(-20, 210, 0), (130, 320, 0), (-190, 370, 0), (40, 470, 0), (-270, 540, 0), (220, 600, 0), (-60, 690, 0), (110, 780, 0)], ((0, -60, 140), (0, 420, 70), 58), ((-900, -110, 330), (0, 410, 45), 52), 620, 430, 'voiceofmountain_fusrodah_1', True)
