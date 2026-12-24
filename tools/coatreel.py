"""The clips of the sickle's twelve poison abilities (tools/coatspells.py has the pieces). Every number of how a piece stands, grows and dies here is what src/CoatFx.inl does."""
import os, wave, numpy as np, magespells as M, voidlook as V
TAU = 2 * np.pi
def sm(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def out(x, p=2.2): return 1 - (1 - np.clip(x, 0, 1)) ** p
def over(x): x = np.clip(x, 0, 1); return out(x, 2.4) + .14 * np.sin(np.pi * x) * (1 - x * .4)      # (up past its height and back)
def sq(m, x, y, z): return m @ np.diag([x, y, max(z, .01), 1.])
def begin(name):
    import doomshouts as D
    R = D.Run('pz_' + name); G = R.G
    for f in (G.ROOT / 'assets/sound/v2/29_Dec24').glob('pz_*.wav'): w = wave.open(str(f)); G.SND[f.stem] = np.frombuffer(w.readframes(10 ** 9), '<i2') / 32768.
    return R, G
class Dead:
    """the dead in a clip: each stands, sways, is struck (lean, shove), seized or thrown"""
    def __init__(s, R, at, arms=(35, 20, 50, 30, 40, 25, 45, 15)): s.R, s.G = R, R.G; s.at = [np.array(p, float) for p in at]; s.z = [s.G.zombie(arms[i % 8], i + 1) for i in range(len(at))]
    def draw(s, t, so, sh, hit={}, thrown={}, held={}, yaw={}, frm=(0, 0), up=330, far=190):
        for i, (z, p) in enumerate(zip(s.z, s.at)):
            f = np.array([*frm, 0.]); d = p - f; d = d / (np.linalg.norm(d) + 1e-6); y, ln = s.R.wander(i, t); h = held.get(i)
            face = yaw[i] if i in yaw else np.pi - np.arctan2(p[0], p[1] + 40) + .12 * np.sin(i * 2.)
            if h and h[0] < t < h[1]: y, ln = .35 * np.sin(t * 61 + i), -.07 + .012 * np.sin(t * 47 + i * 2)
            b = t - hit.get(i, 1e9); fl = min(1, b / .10) * np.exp(-b * 2.2) if b > 0 else 0
            s.R.zed(so, sh, z, p + [y, 0, 0] + d * 24 * fl, face + .14 * fl * np.sin(t * 13 + i), thrown.get(i), d + [.2 * np.sin(i * 3), 0, 0], far, up, ln - .42 * fl, t)
def views(R, end, step, draw, title, eye=((-10, -70, 134), (0, 420, 66), 56), side=((-560, -40, 200), (0, 330, 60), 48), end2=None):
    G = R.G; sc = R.sc if 0 else None
    for cam, cap in ((0, 'your view'), (1, 'from the side')):
        if os.environ.get('CAM') and int(os.environ['CAM']) != cam: continue
        e, a, f = (eye, side)[cam]; R.start(G.Scene(e, a, f), .15, 7 + cam); R.cam = cam; R.mem = {}; R.play(title, cap, 1., end if not cam or end2 is None else end2, step, lambda t, so, fx, li, sh: (draw(t, so, fx, li, sh), sh.append((0, 0, 30, .6)) if cam else None))
    R.reel.end()
def boom(G, fx, m, at, t, t0, life, a, b, l=1., R=None):
    q = G.grown(t, t0, life, a, b)
    if q: fx.append((m, G.trs(at, R, q[0]), t, min(1, q[1] * 1.8) * l, None))
def splash(G, fx, m, at, t, t0, life, w, h=1.):   # (a throw of liquid: opens fast, stands, sinks into the ground)
    f = (t - t0) / life
    if 0 <= f < 1: e = out(f); fx.append((m, sq(G.trs(np.array(at, float) - [0, 0, 70 * max(0, f - .5) ** 1.3 * 2]), (.18 + .9 * e) * w, (.18 + .9 * e) * w, (.25 + 1.05 * np.sin(np.pi * min(1, .12 + f * .8))) * h), t, 1., None))
def pool(G, fx, m, at, t, t0, stay, w=1., go=.8, grow=.34, R=None):
    a = t - t0
    if a < 0 or a > stay + go: return 0
    e, k = out(a / grow, 3), np.clip((a - stay) / go, 0, 1); fx.append((m, sq(G.trs(at, R), w * (.06 + .94 * e), w * (.06 + .94 * e), 1 - k), t, (1 - k), None)); return e * (1 - k)
def psy(R, m, M_, k=1.): M.once(R, m, M_, k)
HAND = np.array([26., 34, 94]); T0 = .45; BLO = np.array([1., .10, .06]); YEL = np.array([.85, .72, .20]); FIR = np.array([1., .42, .12]); CRI = np.array([1., .10, .40]); CYA = np.array([.25, .85, 1.]); MAG = np.array([1., .18, .62])

def crescent():
    R, G = begin('crescent'); c, h, pl = (G.Model('pz_' + n) for n in ('crescent', 'blood_hit', 'blood_pool')); Z = Dead(R, [(-10, 230, 0), (16, 345, 0), (-14, 470, 0), (190, 420, 0)]); SP = 1500.; LN = 560.; tl = -.42; TE = T0 + LN / SP; th = {i: T0 + (Z.at[i][1] - 50) / SP for i in range(3)}
    Rr = np.array([[np.cos(tl), 0, np.sin(tl)], [0, 1, 0], [-np.sin(tl), 0, np.cos(tl)]]); pos = lambda t: np.array([4., 40 + SP * (t - T0), 88 - 10 * (t - T0)])
    def step(t, dt):
        if R.at('c', T0 - .12): R.reel.snd('pz_crescent', 1.)
        if T0 < t < TE: Mx = G.trs(pos(t), Rr, 1.15); R.P.emit(c.ps, Mx, 0, dt)
        for i, q in th.items():
            if R.at(i, q): psy(R, 'pz_blood_spray', G.trs(Z.at[i] + [0, -14, 78])); R.reel.snd('pz_blood_hit', .8); R.ev.append((t, .010, 8))
        if R.at('e', TE): psy(R, 'pz_blood_spray', G.trs(pos(t)), .8)
    def draw(t, so, fx, li, sh):
        if T0 - .02 < t < TE + .10: k = np.clip((t - T0) / .07, 0, 1); o = np.clip((t - TE) / .10, 0, 1); fx.append((c, sq(G.trs(pos(t), Rr), (.55 + .6 * k) * (1 + .3 * o), .5 + .65 * k, (1 - o) * 1.15), t, 1 - o, None)); li.append((pos(t), BLO * 1.6 * (1 - o)))
        for i, q in th.items(): boom(G, fx, h, Z.at[i] + [0, -16, 74], t, q, .42, .35, 1.25); pool(G, fx, pl, Z.at[i] + [6 * i, 10, 0], t, q + .28, 2.0, .9)
        Z.draw(t, so, sh, th, thrown={0: th[0]}, far=120, up=170)
    views(R, 2.6, step, draw, 'Bleed - Blood Crescent (light)')
def veins():
    R, G = begin('veins'); v, b, pl = (G.Model('pz_' + n) for n in ('veins', 'vein_burst', 'blood_pool')); Z = Dead(R, [(-60, 250, 0), (150, 330, 0), (-190, 420, 0), (40, 500, 0), (290, 200, 0), (-300, 230, 0)]); RUN = .50; reach = lambda d: T0 + RUN * (1 - (1 - min(1, d / 560)) ** (1 / 1.9)) + .10; th = {i: reach(np.linalg.norm(p)) for i, p in enumerate(Z.at)}; END = 2.4
    def step(t, dt):
        if R.at('c', T0 - .04): R.reel.snd('pz_veins', 1.); R.ev.append((t, .026, 6)); psy(R, 'pz_blood_spray', G.trs([0, 40, 12]), .7)
        if T0 + .3 < t < END - .4: R.P.emit(v.ps, np.eye(4), 0, dt)
        for i, q in th.items():
            if R.at(i, q): psy(R, 'pz_vein_spray', G.trs(Z.at[i] + [0, -4, 74])); R.reel.snd('pz_vein_burst', .75); R.ev.append((t, .012, 8))
    def draw(t, so, fx, li, sh):
        a = t - T0
        if a > 0 and t < END + .5: e = out(a / RUN, 1.9); k = np.clip((t - END) / .5, 0, 1); beat = 1 + .16 * np.sin(a * 11) * (1 - k); fx.append((v, sq(G.trs([0, 0, -9 * k]), .03 + .97 * e, .03 + .97 * e, beat * (1 - k)), t, 1 - k, None)); li.append((np.array([0, 200 * e, 30]), BLO * .9 * (1 - k)))
        for i, q in th.items(): splash(G, fx, b, Z.at[i] + [0, 0, 62], t, q, .62, .95); pool(G, fx, pl, Z.at[i], t, q + .3, 2.2, 1.15); (li.append((Z.at[i] + [0, -40, 80], BLO * 1.3 * np.exp(-(t - q) * 5))) if t > q else None)
        Z.draw(t, so, sh, th, thrown={i: th[i] for i in (0, 3, 5)}, far=110, up=300)
    views(R, 3.2, step, draw, 'Bleed - Open Veins (heavy)', eye=((0, -50, 150), (0, 380, 40), 66), side=((-560, -300, 330), (0, 230, 30), 52))
def flies():
    R, G = begin('flies'); f, h = G.Model('pz_flies'), G.Model('pz_rot_hit'); Z = Dead(R, [(0, 330, 0), (-170, 430, 0), (150, 480, 0), (260, 300, 0)]); r = np.random.default_rng(4); N = 18; ph = r.uniform(0, TAU, (N, 3)); fr = r.uniform(7, 15, (N, 3)) * r.choice([-1, 1], (N, 3)); rad = r.uniform(.5, 1.15, (N, 3)); lag = r.uniform(0, .10, N)
    ch = [HAND] + [Z.at[i] + [0, -12, 80] for i in range(3)]; tm = [(T0, T0 + .30), (T0 + 1.0, T0 + 1.24), (T0 + 1.94, T0 + 2.2)]; END = T0 + 3.1; th = {i: tm[i][1] for i in range(3)}
    def cen(t):
        for k, (a, b) in enumerate(tm):
            if t < a: return ch[k], 0.
            if t < b: u = sm((t - a) / (b - a)); return ch[k] + (ch[k + 1] - ch[k]) * u + V.np.array([0, 0, 26 * np.sin(np.pi * u)]), np.sin(np.pi * u)
        return ch[3], 0.
    def fly(k, t): c, go = cen(t - lag[k] * 1.0); w = np.array([19, 15, 25]) * (1 - .35 * go) * rad[k]; return c + w * np.sin(fr[k] * t + ph[k]) + 2.2 * np.sin(np.array([31, 37, 43]) * t + ph[k] * 3)
    def step(t, dt):
        if R.at('c', T0 - .08): R.reel.snd('pz_flies', 1.)
        if R.at('c2', T0 + 1.7): R.reel.snd('pz_flies', .8)
        if T0 < t < END: R.P.emit(f.ps, G.trs(cen(t)[0]), 0, dt)
        for i, q in th.items():
            if R.at(i, q + .06): R.reel.snd('pz_blood_hit', .4)
    def draw(t, so, fx, li, sh):
        if T0 < t < END + .4:
            k_ = np.clip((t - END) / .4, 0, 1); nd = {}
            for k in range(N): p = fly(k, t); d = fly(k, t + .004) - p; g = np.clip((t - T0 - lag[k]) / .08, 0, 1); nd[f'F{k}'] = G.trs(p + [0, 0, 90 * k_ ** 2 * rad[k][0]], G.facing(d + [1e-4, 0, 0]), 1.7 * g * (1 - k_))
            fx.append((f, np.eye(4), t, 1., nd)); li.append((cen(t)[0], YEL * .5))
        for i, q in th.items(): boom(G, fx, h, Z.at[i] + [0, -16, 72], t, q, .4, .3, 1.)
        Z.draw(t, so, sh, th)
    views(R, 3.9, step, draw, 'Weakness - Blight Flies (light)', eye=((-14, -70, 134), (0, 420, 70), 46), side=((-430, 60, 170), (0, 380, 70), 44))
def rotcloud():
    R, G = begin('rotcloud'); g, bl, pp = (G.Model('pz_' + n) for n in ('rot_ground', 'rot_blisters', 'rot_pop')); air = R.G.Model.__new__(R.G.Model); import json; ps = json.loads((G.W / 'pz_rot_air_psys.json').read_text()); Z = Dead(R, [(-50, 215, 0), (110, 280, 0), (-190, 200, 0), (30, 330, 0), (260, 420, 0)]); STAY = 5.; th = {i: T0 + .1 + i * .05 for i in range(4)}; nm = [f'B{k}' for k in range(12)]
    pt = lambda k, n: T0 + .95 + (k * 5 % 12) * .145 + n * 1.85      # (each swells, bursts, and swells again)
    def step(t, dt):
        if R.at('c', T0 - .04): R.reel.snd('pz_rot', 1.); R.ev.append((t, .020, 6)); psy(R, 'pz_rot_burst', G.trs([0, 0, 4]))
        if R.at('l', T0 + 1.2): R.reel.snd('pz_rot_loop', .8, 0, STAY - 1.2)
        if T0 + .15 < t < T0 + STAY - .5: R.P.emit(ps, np.eye(4), 0, dt)
        for k in range(12):
            for n in (0, 1):
                if pt(k, n) < T0 + STAY - .1 and R.at((k, n), pt(k, n)): psy(R, 'pz_rot_burst', sq(G.trs(bl.nodes[nm[k]]), .2, .2, .3), .16); R.reel.snd('pz_rot_pop', .5)
    def draw(t, so, fx, li, sh):
        e = pool(G, fx, g, [0, 0, .8], t, T0, STAY - .2); li.append((np.array([0, 190, 60]), YEL * .7 * e)); nd = {}
        for k in range(12):
            s = 0.; a = t - T0 - .10 - (k * 5 % 12) * .05
            for n in (0, 1):
                b0 = T0 + .12 + (k * 5 % 12) * .05 if n == 0 else pt(k, 0) + .25
                if b0 < t < pt(k, n): u = (t - b0) / (pt(k, n) - b0); s = (.25 + .75 * out(u * 1.6)) * (1 + .05 * np.sin(t * 9 + k) + .20 * np.clip((u - .85) / .15, 0, 1)) * min(1, (t - b0) / .12)
                if pt(k, n) < T0 + STAY - .1: splash(G, fx, pp, bl.nodes[nm[k]] + [0, 0, 12], t, pt(k, n), .5, .8)
            s *= np.clip((T0 + STAY - t) / .5, 0, 1); nd[nm[k]] = G.trs(bl.nodes[nm[k]], None, max(s, .001))
        if t > T0: fx.append((bl, np.eye(4), t, 1., nd))
        Z.draw(t, so, sh, th)
    views(R, 6.1, step, draw, 'Weakness - Rot Cloud (heavy)', eye=((0, -50, 142), (0, 330, 36), 66), side=((-560, -330, 300), (0, 40, 20), 50), end2=4.2)
def oilsplash():
    R, G = begin('oilsplash'); la, ln, fi, h = (G.Model('pz_' + n) for n in ('oil_lash', 'oil_line', 'oil_fire', 'rot_hit')); Z = Dead(R, [(-8, 240, 0), (14, 360, 0), (-20, 490, 0), (190, 420, 0)]); IG = T0 + .26; th = {i: IG + Z.at[i][1] / 70 * .04 for i in range(3)}; END = IG + 4.
    def step(t, dt):
        if R.at('c', T0 - .10): R.reel.snd('pz_oil', 1.)
        if R.at('i', IG): R.ev.append((t, .016, 6))
        if IG + .3 < t < END - .3: R.P.emit(fi.ps, np.eye(4), 0, dt)
        for q in range(8):
            if R.at(q, IG + q * .04): psy(R, 'fire_burst', sq(G.trs([0, 35 + 70 * q, 0]), .22, .22, .3), .05)
    def draw(t, so, fx, li, sh):
        a = (t - T0) / .34
        if 0 < a < 1: fx.append((la, sq(G.trs([4, 30 + 330 * out(a, 1.5), 84 * (1 - a ** 2) + 4]), 1 + .7 * a, .5 + .9 * a, 1 - .5 * a), t, 1., None))
        b = t - T0 - .08
        if b > 0 and t < END + .6: k = np.clip((t - END) / .6, 0, 1); e = out(b / .30, 1.6); fx.append((ln, sq(np.eye(4), .4 + .6 * e, .02 + .98 * e, 1 - k), t, 1 - k, None))
        nd = {}
        for q in range(8):
            u = t - IG - q * .04; s = over(u / .22) * np.clip((END + .1 * (q % 3) - t) / .5, 0, 1) if u > 0 else 0; nd[f'S{q}'] = G.trs(fi.nodes[f'S{q}'], None, s * (1 + .10 * np.sin(t * 9 + q * 2)) + .001)
            if q in (1, 3, 5, 7) and s > 0: li.append((np.array([0, 35 + 70 * q, 50.]), FIR * 2.0 * s * (.85 + .15 * np.sin(t * 23 + q))))
        if t > IG: fx.append((fi, np.eye(4), t, 1., nd))
        Z.draw(t, so, sh, th, thrown={1: th[1] + .9}, far=40, up=60)
    views(R, 5.4, step, draw, 'Fire Oil - Oil Splash (light)', end2=3.2)
def ringfire():
    R, G = begin('ringfire'); ro, rf, oi = (G.Model('pz_' + n) for n in ('ring_roll', 'ring_fire', 'oil_ring')); Z = Dead(R, [(-60, 230, 0), (120, 260, 0), (-240, 120, 0), (20, 440, 0), (230, 470, 0)]); RUN = .36; th = {i: T0 + RUN * (1 - (1 - min(1, np.linalg.norm(Z.at[i]) / 350)) ** (1 / 1.7)) for i in range(3)}; END = T0 + RUN + 5
    def step(t, dt):
        if R.at('c', T0 - .12): R.reel.snd('pz_ring', 1.)
        if R.at('b', T0): psy(R, 'pz_ring_burst', np.eye(4)); R.ev.append((t, .030, 5.5))
        if T0 + RUN < t < END - .3: R.P.emit(rf.ps, np.eye(4), 0, dt)
        if R.at('l', T0 + 3.4): R.reel.snd('fire_loop', .5, 0, 2.2)
    def draw(t, so, fx, li, sh):
        a = (t - T0) / RUN
        if 0 < a < 1.35: e = out(a, 1.7); fx.append((ro, sq(np.eye(4), .06 + .97 * e, .06 + .97 * e, (.5 + .9 * np.sin(np.pi * min(1, a * .7))) * np.clip((1.35 - a) / .35, 0, 1)), t, np.clip((1.35 - a) / .35, 0, 1), None))
        b = t - T0 - RUN * .55
        if b > 0 and t < END + .6: k = np.clip((t - END) / .6, 0, 1); s = over(b / .30) * (1 - k); fx.append((rf, sq(np.eye(4), 1, 1, s * (1 + .05 * np.sin(t * 7))), t, 1 - k, None)); fx.append((oi, sq(np.eye(4), 1, 1, min(1, b / .2) * (1 - k)), t, 1 - k, None)); li += [(np.array([300 * np.sin(q), 300 * np.cos(q), 60.]), FIR * 2.3 * s * (.85 + .15 * np.sin(t * 21 + q * 5))) for q in (0, .9, -.9, 1.9, -1.9)]
        Z.draw(t, so, sh, th, thrown={0: th[0]}, far=140, up=230)
    views(R, 6.0, step, draw, 'Fire Oil - Ring of Fire (heavy)', eye=((0, -30, 142), (0, 330, 56), 66), side=((-620, -520, 420), (0, 0, 20), 52), end2=3.4)
def lash():
    R, G = begin('lash'); la, h = G.Model('pz_lash'), G.Model('pz_blood_hit'); Z = Dead(R, [(0, 330, 0), (-170, 300, 0), (165, 370, 0), (300, 460, 0)]); N = 26; OUT, HOLD_, BACK = .17, 1.05, .26; th = {i: T0 + OUT * (1 + .25 * i) for i in range(3)}
    def curve(i, u, t):   # (along lash i, 0 the blade, 1 the bite)
        p, q = HAND, Z.at[i] + [0, -13, 82]; d = q - p; L_ = np.linalg.norm(d); d = d / L_; sd = np.cross(d, [0, 0, 1.]); a = t - th[i]; sl = np.exp(-max(0, a) * 3.0) if a > 0 else 1.; w = np.sin(np.pi * u) * L_; s = (1, -1, 1)[i]
        return p + d * L_ * u + sd * w * (.10 * s * np.sin(u * 5 - t * 17) * (.25 + .75 * sl) + .05 * s) + np.array([0, 0, 1.]) * w * (.05 + .06 * sl * np.sin(u * 7 - t * 23) + .012 * np.sin(t * 31 + u * 20))
    def step(t, dt):
        if R.at('c', T0 - .03): R.reel.snd('pz_lash', 1.)
        for i, q in th.items():
            if R.at(i, q): psy(R, 'pz_lash_bite', G.trs(Z.at[i] + [0, -14, 82])); R.ev.append((t, .008, 9))
        for k in range(3):
            if R.at(('d', k), T0 + .55 + k * .28): psy(R, 'pz_drink', sq(G.trs(HAND + [0, 8, 0]), .4, .4, .3), .12)
    def draw(t, so, fx, li, sh):
        for i in range(3):
            t1 = T0 + .04 * i; e = np.clip((t - t1) / (th[i] - t1), 0, 1) ** .8 * (1 - sm((t - th[i] - HOLD_) / BACK))
            if e <= .02: continue
            nd = {}; L_ = np.linalg.norm(Z.at[i] - HAND) * e
            for k in range(N):
                u = e * k / (N - 1); p = curve(i, u, t); d = curve(i, u + .01, t) - p; a = t - th[i] - .12; dr = sum(np.exp(-((k / (N - 1) - (1.08 - (a - n * .28) / .42)) / .055) ** 2) for n in range(3)) if a > 0 else 0; nd[f'S{k}'] = G.trs(p, G.facing(d), np.clip(L_ / (N - 1) / 16.5, .35, 1.15) * (1 + .62 * dr))
            fx.append((la, np.eye(4), t, 1., nd)); boom(G, fx, h, Z.at[i] + [0, -16, 80], t, th[i], .36, .3, .85)
        li.append((HAND + [0, 30, 0], CRI * .9 * np.clip((t - T0) * 4, 0, 1) * np.clip((T0 + 1.6 - t) * 4, 0, 1)))
        Z.draw(t, so, sh, th, held={i: (th[i] + .1, th[i] + HOLD_) for i in range(3)})
    views(R, 2.6, step, draw, 'Drain - Leech Lash (light)', eye=((-16, -64, 132), (0, 380, 74), 50), side=((-430, 20, 190), (10, 240, 74), 50))
def feast():
    R, G = begin('feast'); st, ti, pl = (G.Model('pz_' + n) for n in ('stream', 'tide', 'blood_pool')); Z = Dead(R, [(-70, 270, 0), (110, 330, 0), (-230, 250, 0), (20, 395, 0), (280, 220, 0), (160, 560, 0)]); IN = [i for i in range(5)]; ME = np.array([0, 6., 74]); N = 24; RUN = .55; FL = .75; th = {i: T0 + .10 + .02 * i for i in IN}
    def way(i, w):
        p = Z.at[i] + [0, -10, 78]; q = ME; u = sm(w) * .55 + w * .45; d = q - p; sd = np.cross(d / np.linalg.norm(d), [0, 0, 1.]); return p + d * u + np.array([0, 0, 1.]) * (62 + 9 * i) * np.sin(np.pi * u) ** .9 + sd * (26 * np.sin(np.pi * u) * np.sin(u * 5 + i * 1.7))
    def step(t, dt):
        if R.at('c', T0 - .10): R.reel.snd('pz_feast', 1.); R.ev.append((T0, .014, 6))
        if R.at('d', T0 + .75): psy(R, 'pz_drink', G.trs(ME if R.cam else ME + [0, 60, -30]), 1. if R.cam else .35)
        for i in IN:
            if R.at(i, th[i]): psy(R, 'pz_lash_bite', G.trs(Z.at[i] + [0, -10, 78]))
    def draw(t, so, fx, li, sh):
        a = (t - T0) / RUN
        if 0 < a < 1: e = 1 - .93 * a ** 1.6; fx.append((ti, sq(G.trs([0, 0, .6]), e, e, np.sin(np.pi * min(1, .12 + a * .95)) ** .6 + .02), t, min(1, (1 - a) * 4), None))
        for i in IN:
            nd = {}
            for k in range(N): w = (t - th[i] - k * .042) / FL; p = way(i, np.clip(w, 0, 1)); d = way(i, np.clip(w, 0, 1) + .01) - p; nd[f'S{k}'] = G.trs(p, G.facing(d), (1.05 * (1 - .5 * w) * np.sin(np.pi * np.clip(w, 0, 1)) ** .45 if 0 < w < 1 else .001) + 1e-3)
            if th[i] < t < th[i] + FL + 1.05: fx.append((st, np.eye(4), t, 1., nd)); li.append((way(i, .5), CRI * .55))
            pool(G, fx, pl, Z.at[i], t, th[i] + .2, 1.4, .7)
        Z.draw(t, so, sh, th, held={i: (th[i], th[i] + 1.0) for i in IN}, thrown={i: th[i] + 1.05 for i in (0, 3)}, far=30, up=40)
    views(R, 2.9, step, draw, 'Drain - Blood Feast (heavy)', eye=((0, -60, 146), (0, 330, 74), 62), side=((-540, -240, 260), (0, 170, 60), 52))
def stinger():
    R, G = begin('stinger'); s_, lk, h = (G.Model('pz_' + n) for n in ('stinger', 'lock', 'blood_hit')); Z = Dead(R, [(0, 380, 0), (-150, 470, 0), (170, 440, 0)]); SP = 1900.; q = Z.at[0] + [2, -13, 84]; d = (q - HAND) / np.linalg.norm(q - HAND); TH = T0 + np.linalg.norm(q - HAND) / SP; END = TH + 2.
    def step(t, dt):
        if R.at('c', T0 - .06): R.reel.snd('pz_stinger', 1.)
        if T0 < t < TH: R.P.emit(s_.ps, G.trs(HAND + d * SP * (t - T0), G.facing(d)), 0, dt)
        if R.at('h', TH): R.reel.snd('pz_seize', .9); R.ev.append((t, .012, 8)); psy(R, 'pz_lock_burst', sq(G.trs(q), .14, .14, .2), .2)
    def draw(t, so, fx, li, sh):
        a = t - TH; fr = G.facing(d)
        if T0 < t < TH: w = (t - T0) * 26; fx.append((s_, G.trs(HAND + d * SP * (t - T0), fr @ np.array([[np.cos(w), 0, np.sin(w)], [0, 1, 0], [-np.sin(w), 0, np.cos(w)]]), 1.25), t, 1., None)); li.append((HAND + d * SP * (t - T0), CYA * 1.2))
        if 0 <= a and t < END + .3: k = np.clip((t - END) / .3, 0, 1); y = .35 * np.sin(t * 61); fx.append((s_, G.trs(q - d * 16 + [y, 0, .6 * np.sin(a * 55) * np.exp(-a * 7)], fr, 1.25 * (1 - k)), t, 1 - k, None)); fx.append((lk, sq(G.trs(Z.at[0] + [y, 0, 0], G.rotz(.4)), 1, 1, out(a / .16) * (1 - k)), t, (1 - k) * (1.25 - .25 * out(a / .5)), None)); li.append((Z.at[0] + [0, -50, 70], CYA * (1.0 + 1.6 * np.exp(-a * 6)) * (1 - k) * (.85 + .15 * np.sin(t * 47))))
        Z.draw(t, so, sh, {0: TH}, held={0: (TH + .08, END)})
    views(R, 3.1, step, draw, 'Paralysis - Stinger (light)', eye=((-14, -64, 132), (0, 380, 78), 38), side=((-330, 130, 150), (10, 300, 74), 44))
def lockdown():
    R, G = begin('lockdown'); ta, wb, lk = (G.Model('pz_' + n) for n in ('tails', 'web', 'lock')); Z = Dead(R, [(-70, 210, 0), (100, 250, 0), (-220, 140, 0), (215, 90, 0), (60, 470, 0)]); IN = range(4); RUN = .30; th = {i: T0 + RUN * (np.linalg.norm(Z.at[i]) / 350) for i in IN}; END = T0 + .35 + 2.; r = np.random.default_rng(3); lag = r.uniform(0, .09, 18)
    def step(t, dt):
        if R.at('c', T0 - .06): R.reel.snd('pz_lockdown', 1.)
        if R.at('b', T0): psy(R, 'pz_lock_burst', np.eye(4)); R.ev.append((t, .030, 5.5))
        if R.at('s', T0 + .3): R.reel.snd('pz_seize', .7)
        for k in range(18):
            if R.at(k, T0 + .16 + lag[k]): p = ta.nodes[f'T{k}']; R.S.append(G.Stones(p, 190, k + 3)) if k % 3 == 0 else None; psy(R, 'thorn_dust', sq(G.trs(p), .6, .6, .6), .4)
    def draw(t, so, fx, li, sh):
        a = t - T0; k_ = np.clip((t - END) / .4, 0, 1)
        if a > 0 and k_ < 1: e = out(a / RUN, 1.7); fx.append((wb, sq(np.eye(4), .04 + .96 * e, .04 + .96 * e, 1), t, (.55 + .7 * np.exp(-a * 3)) * (1 - k_), None)); nd = {}; li += [(np.array([0, 170 * e, 50.]), CYA * (1.1 + 1.2 * np.exp(-a * 4)) * (1 - k_)), (np.array([-190., 60, 60]), CYA * .8 * e * (1 - k_)), (np.array([190., 60, 60]), CYA * .8 * e * (1 - k_))]
        else: nd = None
        if nd is not None:
            for k in range(18): u = np.clip((a - .16 - lag[k]) / .15, 0, 1); up = over(u) - k_ ** 1.6 * 1.05; az = k * TAU / 18; cu = .34 * (1 - out((a - .24 - lag[k]) / .22, 2.)) - .05 * np.sin(np.clip((a - .46 - lag[k]) / .3, 0, 1) * np.pi) + .012 * np.sin(t * 5 + k); nd[f'T{k}'] = G.trs(ta.nodes[f'T{k}'] - [0, 0, 158 * (1 - up)], G.rotz(-az) @ G.tilt(-cu), 1. if u > 0 else .001)
            fx.append((ta, np.eye(4), t, 1 - k_, nd))
        for i in IN:
            b = t - th[i] - .05
            if b > 0 and k_ < 1: y = .35 * np.sin(t * 61 + i); fx.append((lk, sq(G.trs(Z.at[i] + [y, 0, 0], G.rotz(i * 1.3)), 1, 1, out(b / .16) * (1 - k_)), t, (1 - k_), None))
        Z.draw(t, so, sh, th, held={i: (th[i] + .05, END) for i in IN})
    views(R, 3.3, step, draw, 'Paralysis - Lockdown (heavy)', eye=((0, -30, 142), (0, 330, 52), 66), side=((-640, -470, 400), (0, 0, 30), 50))
def madspore():
    R, G = begin('madspore'); po, hu = G.Model('pz_pod'), G.Model('pz_husk'); import json; mp = json.loads((G.W / 'pz_mad_psys.json').read_text()); Z = Dead(R, [(-44, 390, 0), (52, 420, 0), (4, 480, 0), (-230, 520, 0)]); q = np.array([4., 372, 84]); d = q - HAND; TF = .36; TH = T0 + TF; pos = lambda u: HAND + d * u + np.array([0, 0, 1.]) * 58 * np.sin(np.pi * u); END = 4.4; ya = {0: -1.35, 1: 1.45, 2: np.pi - .1}
    def step(t, dt):
        if R.at('c', T0 - .08): R.reel.snd('pz_spore_cast', 1.)
        if T0 < t < TH: R.P.emit(po.ps, G.trs(pos((t - T0) / TF), G.facing(d)), 0, dt)
        if R.at('h', TH): R.reel.snd('pz_spore', 1.); R.ev.append((t, .014, 7)); psy(R, 'pz_spores', G.trs(q))
        for i in range(3):
            if TH + .15 < t < END - .3: R.P.emit(mp, G.trs(Z.at[i] + [0, 0, 112]), 0, dt)
            for n in range(4):
                if R.at((i, n), TH + .75 + n * .62 + i * .21): R.reel.snd('gr_burst' if 0 else 'pz_blood_hit', .45)
    def draw(t, so, fx, li, sh):
        if T0 < t < TH: u = (t - T0) / TF; w = u * 7; fx.append((po, G.trs(pos(u), G.facing(d) @ G.tilt(-w), (.6 + .5 * min(1, u * 5)) * (1 + .06 * np.sin(t * 40))), t, 1., None)); li.append((pos(u), MAG * 1.2))
        a = t - TH
        if 0 <= a < .55: f = a / .55; fx.append((hu, G.trs(q + [0, 0, -120 * f ** 2], G.rotz(f * .8), (.5 + 2.0 * out(f)) * (1 - f ** 4)), t, 1., None))
        if a >= 0: li.append((q, MAG * (3.2 * np.exp(-a * 5) + .5)))
        yaw, hit = {}, {}
        for i in range(3):
            v = (i + 1) % 3; dd = Z.at[v] - Z.at[i]; w0 = np.pi - np.arctan2(Z.at[i][0], Z.at[i][1] + 40); w1 = -np.arctan2(dd[0], dd[1]); w1 = w0 + (w1 - w0 + np.pi) % TAU - np.pi; yaw[i] = w0 + (w1 - w0) * sm((a - .25) / .5)
        Q = Dead.__new__(Dead); Q.__dict__.update(Z.__dict__); Q.at = [p.copy() for p in Z.at]
        for i in range(3):
            for n in range(4):
                b = t - (TH + .75 + n * .62 + i * .21); v = (i + 1) % 3
                if 0 < b < .5: g = np.sin(np.pi * min(1, b / .26)) if b < .26 else 0; dd = Z.at[v] - Z.at[i]; dd /= np.linalg.norm(dd); Q.at[i] = Q.at[i] + dd * 20 * g; Q.at[v] = Q.at[v] + dd * 13 * np.exp(-max(0, b - .1) * 6) * (b > .1)
        Q.draw(t, so, sh, {i: TH for i in range(3)}, yaw=yaw)
    views(R, 4.0, step, draw, 'Frenzy - Mad Spore (light)', eye=((-14, -60, 136), (0, 420, 70), 40), side=((-430, 170, 180), (0, 400, 60), 42))
def riot():
    R, G = begin('riot'); ri, pp = G.Model('pz_riot'), G.Model('pz_riot_pop'); import json; ap, mp = (json.loads((G.W / f'pz_{n}_psys.json').read_text()) for n in ('riot_air', 'mad')); Z = Dead(R, [(-70, 250, 0), (40, 290, 0), (-190, 330, 0), (190, 300, 0), (120, 380, 0), (-20, 560, 0)]); IN = range(5); d = np.array([np.hypot(*ri.nodes[f'C{k}'][:2]) for k in range(30)]); RUN = .45; at = T0 + .04 + RUN * (d / 420) ** 1.4; th = {i: T0 + .1 + RUN * (np.linalg.norm(Z.at[i]) / 420) ** 1.4 for i in IN}; BOOM = T0 + 6.; bt = {i: BOOM + .13 * ((i * 2) % 5) for i in IN}; pair = {0: 1, 1: 0, 2: 0, 3: 4, 4: 3}
    def step(t, dt):
        if R.at('c', T0 - .06): R.reel.snd('pz_riot', 1.)
        if R.at('b', T0): psy(R, 'pz_riot_burst', np.eye(4)); R.ev.append((t, .028, 5.5))
        if T0 + .3 < t < BOOM - .2: R.P.emit(ap, np.eye(4), 0, dt)
        for i in IN:
            if th[i] + .1 < t < bt[i]: R.P.emit(mp, G.trs(Z.at[i] + [0, 0, 112]), 0, dt)
            for n in range(6):
                if R.at((i, n), th[i] + .8 + n * .83): R.reel.snd('pz_blood_hit', .32)
            if R.at(('x', i), bt[i]): psy(R, 'pz_spores', G.trs(Z.at[i] + [0, 0, 74]), .8); R.reel.snd('pz_riot_pop', .8); R.ev.append((t, .018, 7))
    def draw(t, so, fx, li, sh):
        if t > T0: nd = {f'C{k}': G.trs(ri.nodes[f'C{k}'], None, max(.001, over((t - at[k]) / .30) * (1 + .05 * np.sin(t * 3 + k)) * (1 - np.clip((t - BOOM - .3) / .7, 0, 1)))) for k in range(30)}; k_ = np.clip((t - BOOM - .3) / .7, 0, 1); fx.append((ri, np.eye(4), t, 1 - k_, nd)); li += [(np.array([x, y, 50.]), MAG * .75 * (1 - k_) * min(1, (t - T0) * 3)) for x, y in ((-120, 180), (120, 180), (0, 330))]
        Q = Dead.__new__(Dead); Q.__dict__.update(Z.__dict__); Q.at = [p.copy() for p in Z.at]; yaw = {}
        for i in IN:
            v = pair[i]; dd = Z.at[v] - Z.at[i]; L_ = np.linalg.norm(dd); dd = dd / L_; f = sm((t - th[i] - .2) / .9); w0 = np.pi - np.arctan2(Z.at[i][0], Z.at[i][1] + 40); w1 = -np.arctan2(dd[0], dd[1]); w1 = w0 + (w1 - w0 + np.pi) % TAU - np.pi; yaw[i] = w0 + (w1 - w0) * f; Q.at[i] = Q.at[i] + dd * f * max(0, (L_ - 62) / 2 if pair[v] == i else L_ - 90)
            for n in range(6):
                b = t - (th[i] + .8 + n * .83)
                if 0 < b < .5 and t < bt[i]: g = np.sin(np.pi * min(1, b / .26)) if b < .26 else 0; Q.at[i] = Q.at[i] + dd * 18 * g; Q.at[v] = Q.at[v] + dd * 11 * np.exp(-max(0, b - .1) * 6) * (b > .1)
            splash(G, fx, pp, Q.at[i] + [0, 0, 66], t, bt[i], .6, 1.0); (li.append((Z.at[i] + [0, -20, 80], MAG * 4 * np.exp(-(t - bt[i]) * 7))) if t > bt[i] else None)
        Q.draw(t, so, sh, th, yaw=yaw, thrown=bt, far=170, up=330)
    views(R, 7.8, step, draw, 'Frenzy - Riot (heavy)', eye=((0, -70, 150), (0, 360, 44), 62), side=((-620, -330, 340), (0, 150, 30), 50))
