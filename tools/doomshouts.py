"""(Noah, Dec 22, 01:43 "All of the above looks good") the Doomcaller's six shouts, previewed with the game's own shapes, particles and growth (tools/glpreview.py) in the standard of
the approved sword moves (tools/doommoves.py): solid bodies from the reference pictures (tools/shoutkit.py), real black smoke, cold white light, thrown stone, weight and sound.
    python3 tools/doomshouts.py models | thorns | wings | ravens | night | maw | twin     (STILL=.. for frames only)"""
import sys, math, numpy as np, cv2
import voidlook as V, doommoves as M_, shoutkit as K
from doommoves import COLD, PALE, INK, SOOT, GREY, WHITE, WISP, smoke, sysd, slivers, core, fx, psys, tube, smooth, spin, pose, FWD, UPV, RGT, SIDE, SWP, cut_angle, cut_pose, held, f2
C3 = np.array(COLD)
NT = 15; TY = 95 + np.arange(NT) * 62.0             # the thorns' clusters, straight ahead: 8 reach 8 m, 15 reach 14 m
def clusters():
    r = np.random.default_rng(41); o = []
    for k in range(NT):
        g = .80 + .45 * k / (NT - 1); cx = r.uniform(-16, 16); Q = [(cx, TY[k] + r.uniform(-8, 8), r.uniform(104, 142) * g, r.uniform(15, 19) * g, r.uniform(-.12, .12), r.uniform(-.24, .02), 0.)]
        for j in range(5): a = r.uniform(0, 6.28); d = r.uniform(20, 44) * g; h = r.uniform(34, 84) * g; Q.append((cx + np.cos(a) * d * 1.25, TY[k] + np.sin(a) * d * .7, h, 5 + h * .115, -np.cos(a) * r.uniform(.25, .6) * -1, np.sin(a) * r.uniform(.2, .45) * -1, .02 + .012 * j))
        o.append([(np.array([x, y, 0.]), H, R, lx, ly, dl, 1000 + 10 * k + j) for j, (x, y, H, R, lx, ly, dl) in enumerate(Q)])
    return o
CL = clusters()


def models():
    r = np.random.default_rng(77); L, nodes = [], []
    for k, c in enumerate(CL):                      # (the light down a thorn's keenest ridges: bright at the point, gone by its foot)
        for j, (p, H, R, lx, ly, dl, sd) in enumerate(c):
            _, E = K.thorn(sd, H, R); nd = f'E{k}_{j}'; nodes.append((nd, 0, 0, 0))
            for nm, tx, cl, sc, w0, w1, a0 in (('Rg', WHITE, PALE, 1.7, .10, .34, .22), ('Rs', WISP, COLD, 1.25, .8, 2.6, .30)):
                L.append(f'shape {nm}{k}_{j} tex={tx} color={f2(cl)},1 scale={sc} blend=add falloff=1 parent={nd}')
                for q, e in enumerate(E[:2 if nm == 'Rg' else 1]): P = np.array([e[0] + (e[1] - e[0]) * .4, *e[1:]]); z = np.clip(P[:, 2] / H, 0, 1); tube(L, P, (w0 + (w1 - w0) * z) * (1 - .7 * (z > .99)), np.clip((z - a0) / (1 - a0), 0, 1) ** 1.3, lambda i, u: (u * .8, z[i] * 2), 6)
    fx('thorn_edges', L, nodes)
    V.ground('thorn_crack', COLD, PALE, 74, 19)
    q = np.c_[r.normal(0, 20, (120, 2)), r.uniform(2, 14, 120)]
    psys('thorn_dust', [smoke('PSYS_d', q, 300, (1.1, .35), (17, 5), (250, 120), 10, GREY, .36, (0, 0, 1), (.9, .4), (.45, 2.3), .07, (.05, .75)), smoke('PSYS_i', q, 200, (1.5, .4), (15, 5), (120, 60), 22, SOOT, .66, (0, 0, 1), (.8, .4), (.45, 2.2), .09, (.06, .75)), sysd('PSYS_hot', 'streak', q, 900, (.55, .25), (.55, .2), (420, 180), -760, PALE, 1.0, 2.0, (0, 0, 1), (.7, .3), (.02, .45), (1, .3), .05)])
    psys('thorn_fall', [smoke('PSYS_f', np.c_[r.normal(0, 24, (160, 2)), r.uniform(6, 90, 160)], 300, (1.3, .4), (15, 5), (34, 18), 18, SOOT, .62, scale=(.5, 2.1), once=.22), sysd('PSYS_ash', 'mote', np.c_[r.normal(0, 22, (160, 2)), r.uniform(6, 100, 160)], 210, (1.2, .4), (.10, .035), (70, 35), -40, COLD, 1.0, 1.6, fade=(.05, .6), scale=(1, .3), once=.2)])
    L = []; t = np.linspace(-1, 1, 25); C = np.c_[t * 58, t * 0 - 2, t * 12 + 16 * t ** 2]                     # what a wing's edge leaves in one of them: a fan of three keen rents
    for n, (dz, k) in enumerate(((0, 1.), (13, .7), (-12, .6))): L.append(f'shape Rent{n} tex={WHITE} color={f2(PALE)},1 scale=2.3 blend=add falloff=1'); tube(L, C * [k, 1, k] + [0, 0, dz], 1.4 * k * (1 - t ** 2) ** .8 + .05, 1 - t ** 4, lambda i, q: (.5, .5), 8); L.append(f'shape RentG{n} tex={WISP} color={f2(COLD)},1 scale=1.8 blend=add falloff=1 uscroll=.7'); tube(L, C * [k, 1, k] + [0, 0, dz], 6 * k * (1 - t ** 2) ** .8 + .1, 1 - t ** 2, lambda i, q: (t[i] * 1.4, q), 12, .3, 4 + n)
    slivers(L, 'Sl', r, 14, 14, 52, (9, 24), (.8, 2.2), flat=(1.5, .9, .8)); fx('wing_hit', L)
    P = np.c_[r.uniform(10, 165, 400), r.normal(-6, 6, 400), r.uniform(-60, 60, 400)]
    for nm, sg in (('R', 1), ('L', -1)): psys(f'wing_shed{nm}', [smoke('PSYS_s', P * [sg, 1, 1], 260, (.75, .2), (12, 4), (36, 20), 10, al=.58, scale=(.45, 2.2)), sysd('PSYS_m', 'mote', P * [sg, 1, 1], 60, (.6, .2), (.07, .025), (60, 30), -20, COLD, 1.0, 1.7, fade=(.05, .5))])
    q = r.normal(0, 1, (240, 3)) * [26, 18, 34]; psys('wing_burst', [smoke('PSYS_o', q, 620, (1.0, .3), (17, 5), (170, 90), 18, al=.66, scale=(.45, 2.3), once=.08), sysd('PSYS_h', 'streak', q, 700, (.5, .2), (.45, .15), (330, 150), -300, PALE, 1.0, 1.9, fade=(.02, .5), scale=(1, .3), once=.05)])
    psys('raven_trail', [smoke('PSYS_t', r.normal(0, 1, (90, 3)) * [16, 14, 5], 62, (.6, .2), (8.5, 2.6), (26, 14), 8, al=.60, scale=(.45, 2.1)), sysd('PSYS_m', 'mote', r.normal(0, 1, (90, 3)) * [22, 14, 5], 34, (.5, .2), (.05, .02), (44, 22), -30, COLD, 1.0, 1.6, fade=(.05, .5))])
    q = r.normal(0, 1, (160, 3)) * [11, 11, 14]; psys('raven_burst', [smoke('PSYS_p', q, 380, (.9, .3), (12, 4), (135, 70), 14, al=.70, scale=(.45, 2.2), once=.07), sysd('PSYS_h', 'streak', q * .6, 900, (.45, .2), (.45, .15), (360, 160), -520, PALE, 1.0, 2.0, fade=(.02, .45), scale=(1, .3), once=.05)])
    L = []; slivers(L, 'PeckS', r, 12, 10, 40, (7, 18), (.7, 1.8)); t = np.linspace(-1, 1, 21)
    for n, a in enumerate((.62, .86, 1.12)): d = np.array([np.cos(a), 0, np.sin(a)]); C = d * t[:, None] * (40, 46, 36)[n] + np.array([(n - 1) * 12, -8, 0]) * (1 - .4 * t[:, None] ** 2); L.append(f'shape Peck{n} tex={WHITE} color={f2(PALE)},1 scale=2.2 blend=add falloff=1'); tube(L, C, 1.1 * (1 - t ** 2) ** .8 + .04, 1 - t ** 4, lambda i, q: (.5, .5), 7); L.append(f'shape PeckG{n} tex={WISP} color={f2(COLD)},1 scale=1.6 blend=add falloff=1'); tube(L, C, 5 * (1 - t ** 2) ** .8 + .1, 1 - t ** 2, lambda i, q: (t[i], q), 10, .3, n)
    fx('raven_hit', L)
    a = r.uniform(0, 6.28, 500); q = np.c_[np.cos(a) * r.uniform(24, 46, 500), np.sin(a) * r.uniform(24, 46, 500), r.uniform(0, 128, 500)]
    psys('night_gather', [smoke('PSYS_g', q, 260, (.8, .2), (14, 4), (30, 16), 14, al=.62, scale=(1.5, .5)), sysd('PSYS_m', 'mote', q, 90, (.8, .25), (.06, .02), (50, 24), 30, COLD, 1.0, 1.6, fade=(.1, .5))])
    psys('night_shed', [smoke('PSYS_g', np.c_[r.normal(0, 10, (300, 2)), r.uniform(2, 116, 300)], 34, (1.2, .3), (9, 3), (12, 7), 9, al=.42, scale=(.5, 2.2))])
    psys('ambush_burst', [smoke('PSYS_p', r.normal(0, 1, (200, 3)) * [18, 12, 26], 700, (1.2, .35), (17, 5), (230, 120), 18, al=.72, scale=(.45, 2.4), once=.08), sysd('PSYS_h', 'streak', r.normal(0, 1, (200, 3)) * [8, 6, 14], 2600, (.6, .25), (.6, .2), (560, 260), -620, PALE, 1.0, 2.3, fade=(.02, .45), scale=(1, .3), once=.06)])
    a = r.uniform(0, 6.28, 700); q = np.c_[np.cos(a) * 165, np.sin(a) * 165, r.uniform(0, 14, 700)]; q2 = np.c_[np.cos(a) * r.uniform(20, 70, 700), np.sin(a) * r.uniform(20, 70, 700), r.uniform(26, 60, 700)]
    psys('maw_dust', [smoke('PSYS_d', q, 900, (1.3, .4), (26, 8), (170, 90), 12, GREY, .52, scale=(.45, 2.2), once=.16, fade=(.05, .75)), smoke('PSYS_i', q, 420, (1.6, .4), (22, 7), (90, 50), 26, SOOT, .64, scale=(.45, 2.2), once=.2, fade=(.06, .75))])
    psys('maw_breath', [smoke('PSYS_b', q2, 44, (1.6, .4), (17, 5), (34, 16), 24, SOOT, .52, (0, 0, 1), (.5, .3), (.45, 2.2)), sysd('PSYS_m', 'mote', q2, 70, (1.1, .3), (.09, .03), (80, 34), 40, COLD, 1.0, 1.7, (0, 0, 1), (.4, .2), (.08, .55))])
    a = r.uniform(0, 6.28, 900); k = r.uniform(250, 420, 900); q3 = np.c_[np.cos(a) * k, np.sin(a) * k, r.uniform(2, 20, 900)]
    psys('maw_blast', [smoke('PSYS_o', q2, 900, (1.4, .4), (30, 9), (520, 240), 10, SOOT, .66, scale=(.45, 2.3), once=.09, fade=(.04, .8)), smoke('PSYS_d', q2, 500, (1.4, .4), (28, 9), (460, 240), 12, GREY, .5, scale=(.45, 2.3), once=.09, fade=(.04, .8)), sysd('PSYS_h', 'streak', q2, 3600, (.75, .3), (.8, .25), (760, 320), -700, PALE, 1.0, 2.2, fade=(.02, .45), scale=(1, .3), once=.07)])
    V.ground('maw_crack', COLD, PALE, 250, 23); q = np.c_[r.normal(0, 26, (300, 2)), r.uniform(0, 14, 300)]
    psys('twin_rise', [smoke('PSYS_u', q, 330, (1.1, .3), (13, 4), (95, 40), 26, al=.66, axis=(0, 0, 1), decl=(.45, .2), scale=(.45, 2.1)), sysd('PSYS_m', 'mote', q, 90, (.9, .3), (.07, .025), (130, 50), 10, COLD, 1.0, 1.7, (0, 0, 1), (.4, .2), (.05, .5))])
    psys('twin_shed', [smoke('PSYS_h', np.c_[r.normal(0, 15, (260, 2)), r.uniform(0, 46, 260)], 44, (1.0, .3), (9.5, 3), (16, 9), 12, al=.55, scale=(.5, 2.1)), smoke('PSYS_s', np.c_[r.normal(0, 14, (260, 2)), r.uniform(60, 118, 260)], 26, (.8, .25), (7, 2), (14, 8), 16, al=.46, scale=(.5, 2.1))])


# ------------------------------------------------------------------ one engine for all six
class Dyn:
    """shapes whose form changes every frame (skinned or jointed in the game): layers of (vao, colour, texture, scale, falloff 0/1/2, opaque)"""
    def __init__(s, G, layers): s.G, s.l = G, layers
    def draw(s, R, M, t, light, opq, nodes=None):
        F = s.G.FX
        for va, col, tx, sc, fall, op in s.l:
            if op != opq: continue
            F['M'].write(M.T.astype('f4').tobytes()); F['off'] = (0, (-t * .4) % 1); F['col'] = (*col, 1.); F['scale'] = sc * (1 if op else light); F['em'] = 1.; F['fall'] = fall; F['opq'] = int(op); tx.use(0); va.render()
class Run:
    _a, _b = np.linspace(0, np.pi, 6), np.linspace(0, 2 * np.pi, 9); EV = np.array([[math.sin(x) * math.cos(y), math.sin(x) * math.sin(y), math.cos(x)] for x in np.linspace(0, np.pi, 6) for y in np.linspace(0, 2 * np.pi, 9)]); ET = K.grid(6, 9)
    def __init__(s, name): s.G = M_.rig(); s.reel = s.G.Reel(name); s.sw = M_.the_sword(s.G); s.look = M_.Look(s.G); s.tmp = []; s.stn = s.G.Model('stone_burst'); s.lk = 1.; s.cloth = s.kt('cloth')
    def vao(s, V_, N, U, T, prog=None, keep=False, c=None):
        G = s.G; I = np.asarray(T).reshape(-1); l = np.linalg.norm(N, axis=1); N = np.where((l < 1e-4)[:, None], [0, 0, 1.], N); N = np.nan_to_num(N, nan=.577); a = np.c_[V_[I], U[I], np.ones((len(I), 4)) if c is None else c[I], N[I]].astype('f4'); b = G.C.buffer(a.tobytes()); va = G.C.vertex_array(prog or G.LIT, [(b, '3f 2f 4f 3f', 'p', 'uv', 'c', 'n')]); (None if keep else s.tmp.append((va, b))); return va
    def kt(s, n): return s.G.tex(K.W / f'{n}_d.png'), s.G.tex(K.W / f'{n}_n.png')
    def start(s, sc, t, seed): s.sc, s.t, s.P, s.ev, s.S, s.fired = sc, t, s.G.Parts(seed), [], [], set()
    def at(s, k, w):
        if s.t >= w and k not in s.fired: s.fired.add(k); return True
    def play(s, title, cap, speed, end, step, draw, fast=(), sub_=3, blur=7):
        G = s.G
        while s.t < end:
            f = any(a < s.t < b for a, b in fast) and speed > .6; ns = blur if f else 1; sub = ns if f else sub_; dt = speed / G.FPS / sub; tk = s.t + speed / G.FPS; acc = None
            for _ in range(sub):
                s.t += dt; step(s.t, dt); s.P.step(dt); [x.step(dt) for x in s.S]
                if f and s.reel.need(): I = s.shot(draw, tk); acc = I.astype(np.float32) if acc is None else acc + I
            if not s.reel.need(): s.reel.add(None); continue
            I = (acc / ns).astype(np.uint8) if acc is not None else s.shot(draw, tk); s.reel.add(G.label(I, title, cap))
    def shot(s, draw, tk):
        so, fx_, li, sh = [], [], [], []; draw(s.t, so, fx_, li, sh)
        for x in s.S:
            if x.t < 2.2: fx_.append((s.stn, np.eye(4), s.t, 1., x.nodes()))
        I = s.sc.frame(so, fx_, s.P, [(p_, q_ * s.lk) for p_, q_ in li], s.G.kick(s.ev, tk), tk, sh); [(a.release(), b.release()) for a, b in s.tmp]; s.tmp = []; return I
    def zed(s, so, sh, z, st, yaw, hit=None, d=None, far=230, up=300, lean=0., t=0.):
        """one of the dead: standing, or thrown since `hit`"""
        G = s.G; p, j, R = np.array(st, float), 0., G.rotz(yaw)
        if hit is not None and t > hit: d = np.asarray(d, float); d = d / (np.hypot(*d[:2]) + 1e-6); p, j = G.hurl(p, d, t - hit, far, up); R = spin(np.array([-d[1], d[0], 0]), j) @ R
        elif lean: R = R @ G.tilt(lean)
        so += G.body(z, G.trs(p, R)); sh.append((p[0], p[1], 34 + 30 * abs(j), .75 * max(.2, 1 - p[2] / 120)))
    def wander(s, i, t): return 1.2 * np.sin(t * 1.7 + i * 2), .05 * np.sin(t * 1.3 + i)
    def me(s, so, M, rest=1.): so += held(s.sw, M)


HOLD = lambda t: pose(np.array([-.16 + .015 * np.sin(t * 1.7), .36, 1.]), np.array([.92, -.25, .2]), np.array([33., 31, 82 + .7 * np.sin(t * 1.7)]))       # the sword held through a shout, first person
def shoutcam(R, t, t0, eye, at):
    """the throw of the head as the word leaves"""
    a = t - t0; k = (np.exp(-a * 5) * min(1, a * 25)) if a > 0 else 0; pre = np.exp(-((t - t0 + .10) / .09) ** 2) * .4; R.sc.look(np.array(eye, float) + [0, 8 * k - 5 * pre, -1.5 * k], np.array(at, float) + [0, 0, -9 * k + 10 * pre])


def thorns():
    R = Run('thorns'); G = R.G; te, tc, ht = (G.Model(n) for n in ('thorn_edges', 'thorn_crack', 'shade_hit')); R.stn = G.Model('stone_burst'); tx, nt = R.kt('thorn'); T0 = .55
    TH = [[(R.vao(*K.thorn(sd, H, R_)[0], keep=True), p, H, lx, ly, dl) for p, H, R_, lx, ly, dl, sd in c] for c in CL]
    st = [(-30, 190, 0), (34, 290, 0), (-26, 395, 0), (22, 505, 0), (-18, 640, 0), (26, 770, 0), (0, 905, 0), (225, 420, 0)]; Z = [G.zombie(18 + 8 * i, i + 1) for i in range(len(st))]; cz = [int(np.argmin(np.abs(TY - s_[1]))) for s_ in st]
    for leg, speed, cam, cap in ((0, 1., 0, 'Base - full speed, your view'), (1, 1., 1, 'Legendary, 14 m - full speed, from the side'), (1, .30, 1, 'Legendary - slowed down')):
        n = 15 if leg else 8; END = (3.5, 4.4, 2.0)[(0 if speed == 1 and not leg else 1 if speed == 1 else 2)]; HOLD_ = 1.25 if not leg else 3.0; sc = G.Scene((0, -60, 138), (0, 330, 78), 62) if cam == 0 else G.Scene((-560, 60, 190), (10, 440, 70), 52); R.start(sc, .1 if speed == 1 else .42, 5); born = lambda k: T0 + .045 + k * .034; pin = 3 if leg else -1
        def step(t, dt):
            if R.at('v', T0 - .13): R.reel.snd('sh_voice_1', 1.0)
            if R.at('r', T0 - .02): R.reel.snd('sh_thorns_1', 1.1); R.ev.append((t, .020, 6))
            for k in range(n):
                if R.at(('c', k), born(k)): G.once(R.P, 'thorn_dust', G.trs([CL[k][0][0][0], TY[k], 0]), .8); R.ev.append((t, .020 * (1 - k / 26), 7)); (R.S.append(G.Stones(np.array([CL[k][0][0][0], TY[k], 0]), 250 + 14 * k, k + 3)) if k % 2 == 0 else None)
                if R.at(('d', k), born(k) + HOLD_ + .05 * (n - k) * .5): G.once(R.P, 'thorn_fall', G.trs([CL[k][0][0][0], TY[k], 0]), .8)
        def draw(t, so, fx_, li, sh):
            if cam == 0: shoutcam(R, t, T0, (0, -60, 138), (0, 330, 78)); M = HOLD(t); R.me(so, M); fx_.extend(R.look.fx(M, t))
            else: sh.append((0, 0, 30, .6))
            nd = {}
            for k in range(n):
                a = t - born(k); dn = np.clip((a - HOLD_ - .05 * (n - k) * .5) / .45, 0, 1)
                if a <= 0: continue
                fx_.append((tc, G.trs([CL[k][0][0][0], TY[k], 0], G.rotz(k * 1.7), min(1, a * 14)), t, (.075 * np.exp(-a * 2.6) + .012) * (1 - dn), None)); g = np.exp(-a * 6); li.append((np.array([CL[k][0][0][0] - 46., TY[k] - 34, 74.]), C3 * (.55 * g + .10) * (1 - dn)))
                for j, (va, p, H, lx, ly, dl) in enumerate(TH[k]):
                    b = a - dl; u = np.clip(b / .075, 0, 1); up = u ** .6 + .10 * np.sin(np.clip((b - .05) / .16, 0, 1) * np.pi); up = up - dn ** 2 * 1.25
                    if b <= 0 or dn >= 1: continue
                    ax = np.array([lx, ly, 1.]); ax /= np.linalg.norm(ax); Rm = spin(np.array([-ax[1], ax[0], 1e-6]), np.arccos(ax[2])); M = G.trs(p - ax * H * 1.02 * (1 - up), Rm); so.append((va, tx, (.115, .122, .145), M, (.05, .035), nt)); nd[f'E{k}_{j}'] = M
            if nd: E0 = [q for q in te.nodes]; fx_.append((te, np.eye(4), t, .50, {q: nd.get(q, G.trs([0, 0, -900], None, .001)) for q in E0}))
            for x in li[:]: pass
            li[:] = sorted(li, key=lambda q: -q[1].sum())[:8]
            for i, z in enumerate(Z):
                w = R.wander(i, t); h = born(cz[i]) + .03; y0 = np.pi - np.arctan2(st[i][0], st[i][1] + 60) * .6; s_ = np.array(st[i], float); on = i < 7 and cz[i] < n
                if i == pin:                                          # (Impaled: held up on the thorns, still fighting them)
                    a = max(0, t - h); k = min(1, a / .09); q = s_ + np.array([0, 16, 34]) * k ** .6; R_ = G.rotz(y0) @ G.tilt(-.42 * k + .05 * np.sin(t * 13) * k * (a > .3)) @ G.rotz(.10 * np.sin(t * 9.3) * k * (a > .3)); so += G.body(z, G.trs(q, R_)); sh.append((q[0], q[1], 34, .6)); g = G.grown(t, h, .2, .4, .9); (fx_.append((ht, G.trs(q + [0, -18, 70], G.rotz(i), g[0]), t, g[1] * .7, None)) if g else None); continue
                sd = (-1 if s_[0] < 0 else 1); R.zed(so, sh, z, s_ + [w[0], 0, 0], y0, h if on else None, (sd * .9, .45, 0), 170 + 20 * (i % 3), 400 + 30 * (i % 3), w[1] if on or t < T0 else w[1] + .16 * np.exp(-(t - T0) * 2) * min(1, (t - T0) * 14), t)
                g = G.grown(t, h, .2, .4, 1.0)
                if on and g: fx_.append((ht, G.trs(s_ + [0, -20, 74], G.rotz(i), g[0]), t, g[1] * .55, None))
        R.play('Creeping Dark', cap, speed, END, step, draw, ((T0, T0 + .75),))
        if leg == 0: pass
    R.reel.end()


def body_vaos(R, S, ink=(.014, .0155, .020), rim=1., drop=None, seed=0, melt=None):
    """the player's own body as a living shadow: solid black, a cold light grazing its outline. drop 0..1: how much of it has come apart"""
    G = R.G; o = []; w, wh = G.tex(None), G.tex(V.WORK / 'voidwisp.png') if (V.WORK / 'voidwisp.png').exists() else G.tex(None)
    for V_, N, U, T, n in S:
        if drop is not None: m = V_[T].mean(1); q = (np.sin(m[:, 0] * .31 + seed) + np.sin(m[:, 2] * .27 + 2 * seed) + np.sin(m[:, 1] * .37)) / 6 + .5 + .22 * np.random.default_rng(5).normal(0, 1, len(T)); T = T[q > drop * 1.5 - .25]
        if melt is not None: m = V_[T].mean(1); T = T[m[:, 2] > melt + 13 * np.sin(m[:, 0] * .33 + seed) + 11 * np.sin(m[:, 1] * .29 + seed * 1.7) + np.random.default_rng(5).normal(0, 7, len(T))]      # (its lower half gone to smoke)
        if not len(T): continue
        sh = np.clip(.55 + 1.1 * N[:, 2:3] + .5 * N[:, :1] * -1, .10, 2.4); va = R.vao(V_, N, U, T, G.FX, c=np.c_[np.repeat(sh, 3, 1), np.ones(len(V_))]); o += [(va, ink, w, 1.2, 0, True), (va, COLD, w, 2.4 * rim, 3, False)]
    return Dyn(G, o)
def lit_body(R, S, drop=None):
    G = R.G; o = []
    for V_, N, U, T, n in S:
        if drop is not None: m = V_[T].mean(1); q = (np.sin(m[:, 0] * .31) + np.sin(m[:, 2] * .27) + np.sin(m[:, 1] * .37)) / 6 + .5 + .22 * np.random.default_rng(5).normal(0, 1, len(T)); T = T[q > drop * 1.5 - .25]
        if len(T): o.append((R.vao(V_, N, U, T), R.cloth[0], (.34, .22, .16) if 'Hand' in n else (.085, .085, .10) if n in ('robes', '_0') else (.13, .10, .085), None, (.008, .03)))
    return o
S_G = [None]
ST = {'NPC R Thigh [RThg]': (-16, 0, -10), 'NPC L Thigh [LThg]': (20, 0, 8), 'NPC R Calf [RClf]': (16, 0, 0), 'NPC L Calf [LClf]': (-26, 0, 0)}
def swing_body(phi, t, k=1.0):
    """a greatsword cut, the whole body behind it: -> the skinned body, and the sword"""
    import bodypose as B; tw = -np.degrees(phi) * .34; M = cut_pose(phi, 22, np.array([3., 6, 84])); h = M[:3, 3]; a = M[:3, 1]
    S, GG = B.pose({**ST, 'NPC Pelvis [Pelv]': (0, 0, tw * .35), 'NPC Spine1 [Spn1]': (-9, 0, tw * .5), 'NPC Spine2 [Spn2]': (-5, 0, tw * .5), 'NPC Head [Head]': (0, 0, -tw * .6)}, {'R': h - a * .5, 'L': h - a * 8.5}, (0, 0, -5), a); S_G[0] = (S, {k: (lambda m: (m.__setitem__((slice(0, 3), 3), m[:3, 3] + [0, 0, -5]), m)[1])(v.copy()) for k, v in GG.items() if k == 'NPC Head [Head]'}); return S, M


def twin():
    R = Run('twin'); G = R.G; sb, wk, hit = (G.Model(n) for n in ('shade_blade', 'shade_wake', 'shade_hit')); T0 = .45; SW1, SW2 = 1.75, 2.75; LAG = .16; A1 = 1.55
    def ph(t):    # (two swings, one after the other: the approved light cut, then again)
        for w in (SW2, SW1):
            if t >= w: return cut_angle(t - w) if w == SW2 else (cut_angle(t - w) if t - w < .72 else -1.57 + (.62 + 1.57) * smooth((t - w - .72) / .28))
        return .62
    off = np.array([-84., 30, 0]); st = [(8, 150, 0), (-66, 178, 0), (74, 205, 0), (-150, 185, 0)]; Z = [G.zombie(20 + 11 * i, i + 1) for i in range(4)]
    for speed, cam, cap in ((1., 0, 'full speed, your view'), (1., 1, 'full speed, from behind'), (.35, 1, 'slowed down')):
        sc = G.Scene((0, -26, 126), (-22, 130, 88), 66) if cam == 0 else (G.Scene((-70, -250, 150), (-32, 80, 82), 50) if speed == 1 else G.Scene((-330, 30, 118), (-60, 74, 84), 50)); R.start(sc, .05 if speed == 1 else SW1 + .1, 8); hits = {}; END = 4.1 if speed == 1 else SW1 + 1.0
        w = {0: SW1 + .405, 1: SW1 + LAG + .405, 2: SW2 + .405, 3: SW2 + LAG + .405}; dv = {0: (-.4, 1, 0), 1: (-.5, 1, 0), 2: (-.3, 1, 0), 3: (-.6, 1, 0)}
        def step(t, dt):
            if speed == 1 and R.at('v', T0 - .1): R.reel.snd('sh_voice_2', 1.0)
            if speed == 1 and R.at('r', T0): R.reel.snd('sh_twin', 1.1); R.ev.append((t, .012, 5)); R.S.append(G.Stones(off, 150, 4))
            for s_, k in ((SW1, 'a'), (SW2, 'b')):
                if R.at('s' + k, s_ + .24): R.reel.snd('shade_swing_2', .55, -.10)
                if R.at('t' + k, s_ + LAG + .24): R.reel.snd('shade_swing_1', .85, -.18)
            for i, h in w.items():
                if R.at(('h', i), h): R.reel.snd('shade_cut_2' if i % 2 == 0 else 'shade_cut_1', .6 if i % 2 == 0 else .95); R.ev.append((t, .016 if i % 2 == 0 else .026, 8)); G.once(R.P, 'shade_smoke', G.trs(np.array(st[i]) + [0, -14, 86.]), .6)
            a = t - T0
            if 0 < a < 1.0: R.P.emit(G_PS(R, 'twin_rise'), G.trs(off), 0, dt * (1 - a * .8))
            if a > .5: R.P.emit(G_PS(R, 'twin_shed'), G.trs(off), 0, dt)
        def draw(t, so, fx_, li, sh):
            p = ph(t); q = ph(t - LAG); up = smooth((t - T0) / 1.0)
            if cam == 0: M = cut_pose(p) if t > SW1 - .3 else None; M = M if M is not None else cut_pose(.62); R.me(so, M); fx_.extend(R.look.fx(M, t)); (shoutcam(R, t, T0, (0, -26, 126), (-22, 130, 88)) if t < 1.5 else None)
            else:
                S, M = swing_body(p, t); so.extend([(va, tx, ti, np.eye(4), ro, R.cloth[1]) for va, tx, ti, _, ro in lit_body(R, S)]); R.me(so, M); fx_.extend(R.look.fx(M, t)); sh.append((0, 0, 30, .75))
            if up > 0:
                S, M = swing_body(q, t); D_ = G.trs(off + [0, 0, -134 * (1 - up)]); fx_.append((body_vaos(R, S, rim=.8 + 1.6 * np.exp(-max(0, t - T0 - 1) * 4) * (t > T0 + .6)), D_, t, 1., None)); k = 1.18; Ms = D_ @ M @ np.diag([k, k, k, 1]); fx_.append((sb, Ms, t, .50 * up, None)); so.extend([(va, tx, tuple(np.array(c) * .22), Ms, (.03, .12), nt) for va, tx, c, ro, nt in R.sw if up > .02]); li.append(((D_ @ np.array([0, 30, 100, 1]))[:3], C3 * .30 * up)); sh.append((off[0], off[1], 38, .7 * up))
                import bodypose as B
                _, GG = S_G[0]; H_ = GG['NPC Head [Head]']; ey = np.concatenate([R.EV * .55 + (H_ @ np.array([0, 0, 0, 1]))[:3] + H_[:3, :3] @ np.array([s_ * 1.7, 7.4, 3.2]) for s_ in (-1, 1)]); eT = np.concatenate([R.ET, R.ET + len(R.EV)]); fx_.append((Dyn(G, [(R.vao(ey, np.r_[R.EV, R.EV], np.zeros((len(ey), 2)) + .5, eT, G.FX), PALE, G.tex(None), 2.6, 0, False)]), D_, t, 1., None))
            for w0, base in ((SW1, 0), (SW2, 0)):
                ts = t - w0 - LAG; cl = np.clip((ts - .50) / .36, 0, 1)
                if .30 < ts and cl < 1: f = np.clip((1.22 - cut_angle(ts)) / 2.5, 0, 1); fx_.append((wk, G.trs(off + [3, 6, 84], np.c_[SIDE, FWD, np.cross(SIDE, FWD)], .92), t, (1 - cl) ** 1.2 * .8, M_.wake_nodes(G, wk, f, cl)))
            for i, z in enumerate(Z):
                v = R.wander(i, t); R.zed(so, sh, z, np.array(st[i], float) + [v[0], 0, 0], np.pi + .15 * (i - 1), w[i], dv[i], 200, 280, v[1], t); g = G.grown(t, w[i], .22, .5, 1.05)
                if g: fx_.append((hit, G.trs(np.array(st[i]) + [0, -20, 88.], None, g[0]), t, g[1], None)); li.append((np.array(st[i]) + [0, -50, 92.], C3 * 1.2 * g[1]))
        R.play('Shadow Twin', cap, speed, END, step, draw, ((SW1 + .26, SW1 + .76), (SW2 + .26, SW2 + .76)))
    R.reel.end()
_ps = {}
def G_PS(R, n):
    import json
    if n not in _ps: _ps[n] = json.loads((V.WORK / f'{n}_psys.json').read_text())
    return _ps[n]
def B_head(R): return np.array([-2., 2, 115])


def wings():
    import bodypose as B
    R = Run('wings'); G = R.G; wh = G.Model('wing_hit'); fd, fn = R.kt('feather'); T0 = .60; T1 = T0 + .34; FAR = 560.; st = [(-84, 210, 0), (82, 275, 0), (-86, 395, 0), (84, 470, 0), (230, 400, 0), (-20, 900, 0)]; Z = [G.zombie(22 + 9 * i, i + 1) for i in range(6)]
    go = lambda t: FAR * smooth(np.clip((t - T0) / .38, 0, 1) ** .85); hitt = [T0 + .38 * np.interp((s_[1] - 55) / FAR, smooth(np.linspace(0, 1, 60) ** .85), np.linspace(0, 1, 60)) for s_ in st]
    def beat(t):
        """(open, swing): they unfold behind you, throw back, beat down through the dash, and stream out behind"""
        op = smooth((t - .22) / .24) * (1 - smooth((t - T1 - .22) / .28)); a = -.75 + .35 * smooth((t - .22) / .2) - .55 * np.exp(-((t - T0 + .04) / .07) ** 2) + 1.5 * smooth((t - T0) / .12) * (1 - smooth((t - T0 - .14) / .22)); lag = np.gradient([-.75 + 1.5 * smooth((x - T0) / .12) for x in (t - .02, t, t + .02)])[1]; return op, a, lag
    for speed, cam, cap in ((1., 0, 'full speed, your view'), (1., 1, 'full speed, from behind'), (.25, 1, 'slowed down')):
        sc = G.Scene((0, -20, 126), (0, 300, 92), 72) if cam == 0 else G.Scene((-500, 40, 150), (0, 225, 84), 62); R.start(sc, .05 if speed == 1 else .30, 6); END = 2.1 if speed == 1 else 1.25
        def root(t): y = go(t); return np.array([0, y, 0])
        def step(t, dt):
            if R.at('v', T0 - .22): R.reel.snd('sh_voice_2', .95)
            if R.at('w', T0 - .22): R.reel.snd('sh_wings', 1.15)
            if R.at('go', T0): G.once(R.P, 'wing_burst', G.trs([0, -10, 70]), .8); R.ev.append((t, .018, 7)); R.S.append(G.Stones(np.array([0, 0, 0.]), 190, 5))
            if R.at('end', T1 + .24): G.once(R.P, 'wing_burst', G.trs(root(t) + [0, -26, 84]), .45)
            for i in range(4):
                if R.at(('h', i), hitt[i]): R.reel.snd('sh_wingcut', .6); R.ev.append((t, .018, 9)); G.once(R.P, 'raven_burst', G.trs(np.array(st[i]) + [0, 0, 84.]), .7)
            op, a, _ = beat(t)
            if op > .25: [R.P.emit(G_PS(R, 'wing_shed' + q), G.trs(root(t) + [0, -10, 96], G.rotz((a if q == 'R' else -a) * .8)), 0, dt * op) for q in 'RL']
        def draw(t, so, fx_, li, sh):
            op, a, lag = beat(t); p = root(t); dash = np.exp(-((t - T0 - .17) / .16) ** 2)
            if cam == 0: e = p + np.array([0, -20, 126 - 12 * dash]); at = e + np.array([0, 320, -34 + 10 * dash]); R.sc.look(e, at); M = G.trs(p) @ HOLD(t); M[:3, 3] += [0, -4 * dash, -9 * dash]; R.me(so, M); fx_.extend(R.look.fx(M, t))
            else:
                R.sc.look((-150, -330 + p[1] * .62, 212), (0, 60 + p[1] * .86, 92)); ln = 34 * dash; hd = np.array([9., 17 + 4 * dash, 74 - 8 * dash]); ax = np.array([.22, -.62 * dash + .30 * (1 - dash), .95 - .6 * dash]); ax /= np.linalg.norm(ax); M = pose(ax, np.array([1., 0, 0]), hd); S, _ = B.pose({**ST, 'NPC Pelvis [Pelv]': (-ln * .8, 0, 0), 'NPC Spine1 [Spn1]': (-8 - ln * .5, 0, 0), 'NPC Head [Head]': (ln, 0, 0)}, {'R': hd - ax, 'L': hd - ax * 8.5}, (0, 0, -5 + 7 * dash), ax)
                T_ = G.trs(p); so.extend([(va, tx, ti, T_, ro, R.cloth[1]) for va, tx, ti, _, ro in lit_body(R, S)]); M = T_ @ M; R.me(so, M); fx_.extend(R.look.fx(M, t)); sh.append((p[0], p[1], 32, .75))
            if op > .02:
                a = a if cam else a * .60 + .70; sw = lambda s: a * (.55 + .45 * s) - .55 * s ** 2 * (a + .4) * (1 if t > T0 else .3) + .05 * np.sin(t * 9 - s * 4); z0 = 92 - 10 * dash; back = -13 if cam else 26
                for sg in (1, -1): va = R.vao(*K.wing(sg, sw, op)); k = (.86 if cam else .62); so.append((va, fd, (.19, .175, .17), G.trs(p + [sg * (5 if cam else 30), back, z0 + (0 if cam else -14)], None, k * (.35 + .65 * op)), (.005, .035), fn))
                li.append((p + [-90, -70 if cam else 120, 175], C3 * .24 * op)); li.append((p + [90, 60 if cam else 120, 175], C3 * .18 * op))
            for i, z in enumerate(Z):
                v = R.wander(i, t); sd = -1 if st[i][0] < 0 else 1; on = i < 4; R.zed(so, sh, z, np.array(st[i], float) + [v[0], 0, 0], np.pi - np.arctan2(st[i][0], st[i][1]) * .6, hitt[i] if on else None, (sd * 1., .30, 0), 260, 290, v[1], t)
                g = G.grown(t, hitt[i], .22, .5, 1.0) if on else None
                if g: fx_.append((wh, G.trs(np.array(st[i]) + [-sd * 16, -14, 88.], G.rotz(sd * .3), g[0]), t, g[1], None)); li.append((np.array(st[i]) + [-sd * 50, -30, 92.], C3 * 1.2 * g[1]))
        R.play('Black Wings', cap, speed, END, step, draw, ((T0 - .1, T1 + .15),), blur=15)
    R.reel.end()


def ravens():
    R = Run('ravens'); G = R.G; rh = G.Model('raven_hit'); tt, tn = R.kt('raven_top'); bt, bn = R.kt('raven_front'); T0 = .50; r = np.random.default_rng(3); eye = np.zeros((1, 3))
    a = np.linspace(0, np.pi, 6); b = np.linspace(0, 2 * np.pi, 9); EV = np.array([[np.sin(x) * np.cos(y), np.sin(x) * np.sin(y), np.cos(x)] for x in a for y in b]) * .75; ET = K.grid(6, 9)
    import moderngl
    pos = [(-60, 330, 0), (45, 400, 0), (-150, 470, 0), (150, 500, 0), (-20, 560, 0), (240, 420, 0), (-260, 380, 0), (90, 640, 0), (-110, 660, 0), (10, 760, 0), (210, 690, 0)]; Z = [G.zombie(18 + 7 * i, i + 1) for i in range(len(pos))]
    def path(k, n, t0, T):
        """out of the smoke at your mouth, up and round, then straight down on its own one"""
        s = np.array([0, 44, 108.]); e = np.array(pos[k], float) + [0, -8, 92]; sd = (-1) ** k * (1 + .35 * (k // 2)); h = 200 + 22 * (k % 4); P = [s, s + [sd * 46, 60, 30], s + [sd * 120, 170, 96 + 8 * k % 30], np.array([e[0] * .6 + sd * 70, e[1] * .72, h + 40]), np.array([e[0] + sd * 16, e[1] - 60, h - 6]), e]; u = np.array([0, .14, .36, .64, .84, 1.0]); from scipy.interpolate import CubicSpline as CS
        return CS(u, np.array(P), bc_type='natural'), t0, T
    def bird(R, so, fx_, li, sh, cs, u, t, k, size):
        q = cs(u); v = cs(u, 1); v = v / np.linalg.norm(v); ac = cs(u, 2); sid = np.cross(v, [0, 0, 1.]); sid /= np.linalg.norm(sid) + 1e-9; bank = np.clip(ac @ sid / 900, -1.0, 1.0); upv = np.cross(sid, v); xr = sid * np.cos(bank) - upv * np.sin(bank); zr = np.cross(xr, v); Rm = np.c_[xr, v, zr]; dive = smooth((u - .74) / .12); fl = .72 * np.sin(t * 15 + k * 1.9) * (1 - .8 * dive) + .12 + .25 * dive
        M = G.trs(q, Rm, size)
        for V_, N, U, T, n in K.raven(fl, .85 * dive): so.append((R.vao(V_, N, U, T), tt if n == 'raven_top' else bt, (.30, .31, .35), M, (.008, .06), tn if n == 'raven_top' else bn))
        ex = np.concatenate([EV + [s_ * 2.6, 29.5, 2.2] for s_ in (-1, 1)]); eT = np.concatenate([ET, ET + len(EV)]); fx_.append((Dyn(G, [(R.vao(ex, np.r_[EV, EV], np.zeros((len(ex), 2)) + .5, eT, G.FX), PALE, G.tex(None), 2.2, 0, False)]), M, t, 1., None)); return M
    for leg, speed, cam, cap in ((0, 1., 0, 'Base, five ravens - full speed, your view'), (1, 1., 1, 'Legendary, ten ravens - full speed, from the side'), (1, .35, 1, 'Legendary - slowed down: the one that kills dives again')):
        n = 10 if leg else 5; sc = G.Scene((0, -40, 132), (0, 420, 104), 62) if cam == 0 else G.Scene((-520, -30, 210), (10, 390, 128), 56); R.start(sc, .1 if speed == 1 else .62, 7); END = 3.7 if speed == 1 else 2.6
        FL = [path(k, n, T0 + .035 * k, 1.35 + .05 * (k % 5) + .03 * k) for k in range(n)]; hits = [a_ + b_ for _, a_, b_ in FL]
        if leg:                                       # (The flock returns: the first to kill turns over and takes one more)
            from scipy.interpolate import CubicSpline as CS; e = np.array(pos[0], float) + [0, -8, 92]; f = np.array(pos[10], float) + [0, -8, 92]; FL.append((CS([0, .25, .62, 1.], np.array([e, e + [40, 90, 90], (e + f) / 2 + [20, 60, 170], f]), bc_type='natural'), hits[0] + .02, .95)); hits.append(hits[0] + .97)
        def step(t, dt):
            if R.at('v', T0 - .14): R.reel.snd('sh_voice_1', 1.0)
            if R.at('f', T0 - .02): R.reel.snd('sh_flock', 1.0); G.once(R.P, 'wing_burst', G.trs([0, 70, 100]), .42); R.ev.append((t, .014, 7))
            for k, (cs, a_, b_) in enumerate(FL):
                u = (t - a_) / b_
                if 0 < u < 1: v = cs(u, 1); v = v / np.linalg.norm(v); s_ = np.cross(v, [0, 0, 1.]); s_ /= np.linalg.norm(s_); R.P.emit(G_PS(R, 'raven_trail'), G.trs(cs(u) - v * 14, np.c_[s_, v, np.cross(s_, v)]), 0, dt)
                if R.at(('h', k), hits[k]): p = np.array(pos[k if k < 10 else 10], float) + [0, -8, 90]; R.reel.snd(f'sh_dive_{1 + k % 2}', .62, -.06); G.once(R.P, 'raven_burst', G.trs(p), .9); R.ev.append((t, .010, 9))
        def draw(t, so, fx_, li, sh):
            if cam == 0: shoutcam(R, t, T0, (0, -40, 132), (0, 420, 104 + 96 * smooth((t - T0) / .35) * (1 - smooth((t - T0 - 1.0) / .5)))); M = HOLD(t); R.me(so, M); fx_.extend(R.look.fx(M, t))
            for k, (cs, a_, b_) in enumerate(FL):
                u = (t - a_) / b_
                if 0 < u < 1: bird(R, so, fx_, li, sh, cs, u, t, k, .50 + .42 * smooth(u * 5))
                g = G.grown(t, hits[k], .22, .45, .85)
                if g: p = np.array(pos[k if k < 10 else 10], float); fx_.append((rh, G.trs(p + [0, -18, 88], G.rotz(k * .7), g[0]), t, g[1], None)); li.append((p + [0, -50, 92], C3 * 1.2 * g[1]))
            li.append((np.array([0, 300, 330.]), C3 * .9)); li.append((np.array([-200, 150, 260.]), C3 * .5)); li[:] = li[:8]
            for i, z in enumerate(Z):
                v = R.wander(i, t); h = None if i >= n and not (leg and i == 10) else hits[i]; R.zed(so, sh, z, np.array(pos[i], float) + [v[0], 0, 0], np.pi - np.arctan2(pos[i][0], pos[i][1]) * .8, h, (pos[i][0] * .002 + .2 * (-1) ** i, 1., 0), 150, 210, v[1], t)
            sh[:] = sh[:8]
        R.play('Raven Storm', cap, speed, END, step, draw, ((T0 - .02, T0 + 2.0),), blur=9)
    R.reel.end()


def night():
    import bodypose as B
    R = Run('night'); G = R.G; hit = G.Model('shade_hit'); R.stn = G.Model('stone_burst'); T0 = .50; TH_ = T0 + .85; TS = 3.75; HT_ = TS + .405; Z = [G.zombie(30, 1), G.zombie(24, 2), G.zombie(44, 3)]; st = [np.array([20., 250, 0]), np.array([-95., 320, 0]), np.array([130., 350, 0])]
    def walk(t): return 128 * smooth((t - 1.9) / 1.5)
    def yaw(i, t): q = smooth((t - TH_ - .15 - .12 * i) / .8); return np.pi - np.arctan2(st[i][0], st[i][1]) * .6 + q * ((2.75, 1.7, -2.2)[i] + .35 * np.sin(t * 1.9 + i * 2))      # (they lose you: turn, look about, wander off)
    for speed, cam, cap in ((1., 1, 'full speed, from beside you'), (1., 0, 'full speed, your view')):
        sc = G.Scene((-250, -120, 135), (10, 130, 78), 52) if cam else G.Scene((0, -20, 128), (6, 240, 92), 62); R.start(sc, .05, 4); END = 5.2
        def step(t, dt):
            y = walk(t); a = t - T0
            if R.at('v', T0 - .1): R.reel.snd('sh_voice_1', .9)
            if R.at('n', T0): R.reel.snd('sh_night', 1.0)
            if 0 < a < .95: R.P.emit(G_PS(R, 'night_gather'), G.trs([0, y, 0]), 0, dt * (1.0 if cam else .45))
            if R.at('w', TS + .24): R.reel.snd('shade_swing_2', .6, -.1)
            if R.at('h', HT_): R.reel.snd('sh_ambush', 1.15); R.ev.append((t, .060, 5)); p = st[0] + [0, -12, 88]; G.once(R.P, 'ambush_burst', G.trs(p), .8 if cam else .28); G.once(R.P, 'wing_burst', G.trs([0, y, 60]), .4 if cam else .12); R.S.append(G.Stones(st[0], 210, 3))
            if TH_ < t < HT_ and cam: R.P.emit(G_PS(R, 'night_shed'), G.trs([0, y, 0]), 0, dt * 2.2); R.P.emit(G_PS(R, 'twin_shed'), G.trs([0, y, 4]), 0, dt * 2.6)
        def draw(t, so, fx_, li, sh):
            y = walk(t); hid = smooth((t - T0 - .15) / .7) * (1 - smooth((t - HT_) / .10)); ph = cut_angle(t - TS) if t > TS - .3 else .62; bob = 1.4 * np.sin(t * 7.5) * (1.9 < t < 3.4); T_ = G.trs([0, y, bob * .5])
            if cam:
                S, M = swing_body(ph, t); D = hid
                if D < .99: so.extend([(va, tx, ti, T_, ro, R.cloth[1]) for va, tx, ti, _, ro in lit_body(R, S, D if D > 0 else None)])
                if D > .02: fx_.append((body_vaos(R, S, rim=.30 + .5 * np.exp(-((t - TH_) / .15) ** 2), drop=1 - D if D < .99 else None, seed=t * 1.5, melt=-20 + 68 * D), T_, t, 1., None))
                M = T_ @ M; sh.append((0, y, 30, .75 * (1 - .8 * hid))); R.sc.look((-250, -120 + y * .45, 135), (10, 130 + y * .35, 78))
            else: M = G.trs([0, y, bob * .4]) @ (cut_pose(ph)); R.sc.look((0, -20 + y, 128 + bob * .5), (6, 240 + y, 92))
            if hid < .5 or not cam:
                ti = 1 - .82 * hid; so.extend([(va, tx, tuple(np.array(c) * ti), M, ro, nt) for va, tx, c, ro, nt in R.sw])
            fx_.extend(R.look.fx(M, t, .5 * (1 - .75 * hid) + 1.6 * np.exp(-((t - HT_) / .12) ** 2)))
            for i, z in enumerate(Z):
                v = R.wander(i, t); go_ = smooth((t - TH_ - .9) / 2.4); p = st[i] + (np.array([-26., 34, 0]) if i == 1 else np.array([34., 26, 0])) * go_ * (i > 0) + [v[0], 0, 0]; near = -10 * smooth((t - .1) / 1.1) * (t < TH_ + 9); R.zed(so, sh, z, p + [0, near, 0], yaw(i, t), HT_ if i == 0 else None, (.10, 1., 0), 330, 330, v[1] if i == 0 or t < HT_ else .2 * np.exp(-(t - HT_) * 2.5), t)
            g = G.grown(t, HT_, .28, *((.6, 1.15) if cam else (.45, .85)))
            if g: fx_.append((hit, G.trs(st[0] + [0, -20, 92], None, g[0]), t, g[1] * .9, None)); li.append((st[0] + [0, -60, 92], C3 * 2.4 * g[1]))
        def shot2(draw_, tk):                         # (inside the shadow the world goes dim and cold at its edges - never the middle)
            I = Run.shot(R, draw_, tk); h = smooth((R.t - T0 - .15) / .7) * (1 - smooth((R.t - HT_) / .12))
            if cam or h < .01: return I
            v = cv2.resize(VG, (G.WD, G.HT)); g = I.astype(np.float32); l = g.mean(2, keepdims=True); g = g * (1 - .45 * h) + l * np.array([.86, .97, 1.14]) * .45 * h; return np.clip(g * (1 - h * v[..., None] * .82), 0, 255).astype(np.uint8)
        R.shot = shot2; R.play('Nightfall', cap, speed, END, step, draw, ((TS + .26, HT_ + .3),))
    R.reel.end()
_y, _x = np.mgrid[-1:1:90j, -1:1:160j]; VG = np.clip((np.hypot(_x, _y * .92) - .52) / .75, 0, 1).astype(np.float32) ** 1.2


def maw():
    R = Run('maw'); G = R.G; gc = G.Model('maw_crack'); R.stn = G.Model('stone_burst'); body = K.maw_body(); names = ('maw_rock', 'maw_gum', 'maw_pit'); FG = [(R.vao(*K.fang(L, r_, bd, i), keep=True), a, rr, z, ln) for i, (a, rr, z, L, r_, ln, bd) in enumerate(K.maw_fangs())]; ft, fnm = R.kt('maw_fang'); T0 = .55; TU = T0 + .08; TB = TU + 3.0
    BV = [R.vao(*b, keep=True) for b in body]; r = np.random.default_rng(2)
    for leg, speed, cam, cap in ((0, 1., 0, 'Base, 3 m wide - full speed, your view'), (1, 1., 1, 'Legendary, 5 m wide - full speed, from above')):
        k0 = 1.0 if leg else .62; n = 8 if leg else 4; at_ = np.array([0, 400., 0]) if leg else np.array([0, 330., 0]); sc = G.Scene((0, -50, 140), (0, 330, 62), 60) if cam == 0 else G.Scene((-330, -40, 400), (0, 395, 20), 52); R.start(sc, .1, 3); END = 5.6
        aa = np.linspace(0, 2 * np.pi, n, endpoint=False) + .35 + r.uniform(-.25, .25, n); dd = r.uniform(1.35, 2.3, n) * K.LIP * k0 + 60; st = [at_ + [np.cos(a) * d, np.sin(a) * d * .8, 0] for a, d in zip(aa, dd)]; Z = [G.zombie(10 + 9 * i, i + 1) for i in range(n)]; eat = [TU + .75 + (TB - TU - 1.05) * i / max(1, n - 1) for i in np.argsort(np.argsort(dd))]
        far = [at_ + [K.LIP * k0 * 1.9, 230, 0], at_ + [-K.LIP * k0 * 2.1, 200, 0]]; ZF = [G.zombie(33, 21), G.zombie(12, 22)]
        def step(t, dt):
            if R.at('v', T0 - .14): R.reel.snd('sh_voice_2', .9)
            if R.at('u', TU - .02): R.reel.snd('sh_maw_rise', 1.1); R.ev.append((t, .030, 2.6)); G.once(R.P, 'maw_dust', scaled(G, at_, k0), .9); R.S.extend(G.Stones(at_ + [np.cos(a) * K.LIP * k0 * .9, np.sin(a) * K.LIP * k0 * .9, 0], 210, i + 2) for i, a in enumerate(np.linspace(0, 6.28, 5, endpoint=False)))
            if TU + .4 < t < TB: R.P.emit(G_PS(R, 'maw_breath'), scaled(G, at_, k0), 0, dt)
            for i in range(n):
                if R.at(('e', i), eat[i] + .30): R.reel.snd('sh_maw_gulp', .55); R.ev.append((t, .008, 8))
            if R.at('b', TB): R.reel.snd('sh_maw_bite', 1.15); R.ev.append((t, .055, 4.6))
            if R.at('x', TB + .06):
                if leg: G.once(R.P, 'maw_blast', scaled(G, at_, k0), .9); R.S.extend(G.Stones(at_ + [0, 0, 40], 420, 31 + i) for i in range(3))
                else: G.once(R.P, 'maw_dust', scaled(G, at_, k0 * .8), .55)
            if R.at('s', TB + .75): G.once(R.P, 'maw_dust', scaled(G, at_, k0 * .9), .5)
        def draw(t, so, fx_, li, sh):
            if cam == 0: shoutcam(R, t, T0, (0, -50, 140), (0, 330, 62)); M = HOLD(t); R.me(so, M); fx_.extend(R.look.fx(M, t))
            a = t - TU
            if a > -.10: fx_.append((gc, scaled(G, at_, k0, uni=min(1, (a + .10) * 7) * k0), t, (.55 * np.exp(-max(a, 0) * 1.4) + .10) * (1 - smooth((t - TB - .7) / .6)), None))
            sink = smooth((t - TB - .55) / .65)
            if a > 0 and sink < 1:
                up = smooth(a / .42) + .06 * np.sin(np.clip((a - .34) / .3, 0, 1) * np.pi); br = .012 * np.sin(t * 5.2) + .03 * sum(np.exp(-((t - e - .34) / .09) ** 2) for e in eat); sn = np.clip((t - TB + .07) / .07, 0, 1); gape = 1 - .24 * sn ** 2; op = smooth((a - .22) / .40); z = -(K.HGT + 80) * (1 - up) - (K.HGT + 110) * sink; Mb = G.trs(at_ + [0, 0, z * k0], G.rotz(.1), k0 * (1 + br) * (1 - .12 * sn))
                for va, nm, ti in zip(BV, names, ((.25, .245, .26), (.34, .25, .25), (.30, .36, .48))): x, y = R.kt(nm); so.append((va, x, ti, Mb if nm != 'maw_pit' else G.trs(at_ + [0, 0, min(0, z * k0)], None, k0), (.05, .03) if nm != 'maw_pit' else .0, y))
                for i, (va, an, rr, zz, ln) in enumerate(FG):          # (they stand open, quiver, and at the bite every one of them drives inward)
                    big = i < 11; c, s = np.cos(an), np.sin(an); lean = ln - .85 * (1 - op) * 0 + (1.35 if big else .5) * (1 - op) + (.50 if big else .3) * sn - (.10 if big else .0) * op * (1 - sn) + .035 * np.sin(t * 7 + i); Rz = np.array([[-c, s, 0], [-s, -c, 0], [0, 0, 1.]]); Ry = np.array([[np.cos(lean), 0, np.sin(lean)], [0, 1, 0], [-np.sin(lean), 0, np.cos(lean)]]); F = np.eye(4); F[:3, :3] = Rz @ Ry; F[:3, 3] = [c * rr * (1 - .34 * sn), s * rr * (1 - .34 * sn), zz]; so.append((va, ft, (.62, .53, .43), Mb @ F, (.10, .04), fnm))
                gl = (.9 + .25 * np.sin(t * 5)) * up * (1 - sn) + 2.6 * np.exp(-((t - TB - .05) / .09) ** 2); li.append((at_ + [0, 0, 34 * k0], C3 * 1.5 * gl)); li.append((at_ + [0, -150 * k0, 190 * k0], C3 * .55 * up)); li.append((at_ + [-150 * k0, 60, 210 * k0], C3 * .6 * up))
                sh.append((at_[0], at_[1], K.LIP * k0 * 1.15, .6 * up * (1 - sink)))
            for i, z in enumerate(Z):                                  # (dragged across the ground, over the lip, and down)
                e = eat[i]; d = at_ - st[i]; D = np.linalg.norm(d); d = d / D; q = np.clip((t - TU - .35) / (e - TU - .35), 0, 1); edge = K.LIP * k0 * .86; x = (D - edge) * (q ** 1.9); b = t - e; j = -.30 * smooth(q * 3) * (q > 0); zz = 0.
                if b > 0: u = np.clip(b / .42, 0, 1); x += edge * smooth(u); zz = K.HGT * k0 * 1.15 * np.sin(np.pi * min(1, u * 1.0)) * (u < .62) + (K.HGT * k0 * 1.15 * np.sin(np.pi * .62) - 420 * (u - .62) - 700 * (u - .62) ** 2) * (u >= .62) ; j = -.30 + 1.5 * smooth(u)
                if b > .62: continue
                p = st[i] + d * x + [0, 0, zz]; w = .08 * np.sin(t * 11 + i) * (q > 0) * (b < 0); R_ = spin(np.array([-d[1], d[0], 0]), j + w) @ G.rotz(np.arctan2(-d[0], d[1]) * 0 + np.pi - np.arctan2(st[i][0], st[i][1]) * .6 + .4 * np.sin(t * 6 + i) * (q > .05)); so += G.body(z, G.trs(p, R_)); (sh.append((p[0], p[1], 34, .7)) if b < 0 else None)
            for i, z in enumerate(ZF): R.zed(so, sh, z, far[i], np.pi, TB + .10 if leg else None, far[i] - at_, 260, 330, .05 * np.sin(t * 1.4 + i), t)
            sh[:] = sh[:8]
        R.play('Maw', cap, speed, END, step, draw, ((TU, TU + .4), (TB - .08, TB + .35)), blur=5)
    R.reel.end()
def scaled(G, at, k, uni=None): return G.trs(np.array(at, float), None, k if uni is None else max(.002, uni))


if __name__ == '__main__': {'models': models, 'thorns': thorns, 'wings': wings, 'ravens': ravens, 'night': night, 'maw': maw, 'twin': twin}[sys.argv[1]]()
