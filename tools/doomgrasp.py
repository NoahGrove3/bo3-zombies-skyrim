"""(Noah, Dec 24, 00:05: "7. ill go with B. 8. ill go with C.") the Doomcaller's sword, its two new moves in Afterimage's and Long Cut's places, in the approved sword's and shouts' standard:
  Tier I light    Grasping Dead   a dead hand of black stone bursts out of the ground round the one you struck, closes on it and holds it 1.5 s
                  fx/grasp_glow (a node a bone: A0-1 M0-3 F<f><q> T0-2), grasp_crack, grasp_dust, grasp_crumble;  the hand itself lit stone: hand() -> Meshes/fx/grasp_hand.nif (tools/doomexport.py's way)
  Tier II heavy   Black Tide      a low breaking wave of black smoke runs 8 m ahead of the blade and takes everything off its feet
                  fx/tide_wave (nodes T0-10), tide_smoke, tide_lip, tide_slam, tide_scar
    python3 tools/doomgrasp.py models | grasp | tide      (STILL=.. for frames only)"""
import sys, math, numpy as np
import voidlook as V, doommoves as M_, shoutkit as K, doomshouts as DS
from doommoves import COLD, PALE, INK, SOOT, GREY, WHITE, WISP, smoke, sysd, slivers, core, fx, psys, tube, smooth, spin, pose, cut_angle, cut_pose, f2, SIDE, FWD, SWP
from doomshouts import Run, C3
# ---- the hand: it comes up out of the ground behind the struck one, forearm first, and closes round its body as a fist closes on a staff: four fingers one over another across the
# front, the thumb over them. Every bone its own solid piece on its own node: (key, from, to when closed, to when open, girth)
W0 = np.array([3., 40, 47])
def joints(open_):
    """every joint's place about the struck one's middle (y + behind it), open_ 1 .. 0 closed"""
    o = {}; unit = lambda v: v / np.linalg.norm(v); E = np.array([-6., 92, -46])
    o['A0'] = (E + [7, 0, 0], W0 + [4, 3, -2]); o['A1'] = (E + [-8, 4, 2], W0 + [-5, 4, -2])
    for f in range(4):                                       # (little finger low, first finger high)
        z = 42 + 13.2 * f; k = (.90, 1.0, 1.05, .98)[f]; K0 = np.array([25., 17 - 1.5 * abs(f - 1.6), z]); cd = [(.10, -1, .02), (-.93, -.42, -.03), (-.62, .78, -.05)]; od = [(.95, .05, .55 + .12 * f), (.80, -.10, .85), (.55, -.20, 1.)]; p = K0; o[f'M{f}'] = (W0 + [1 + f * .6, -1, -5 + 4 * f], K0)
        for q, L in enumerate((35, 29, 24)): lag = np.clip(open_ * (1 + .35 * q) + .10 * math.sin(f * 2.1 + q) * (0 < open_ < 1), 0, 1); d = unit(unit(np.array(cd[q], float)) * (1 - lag) + unit(np.array(od[q], float)) * lag); n = p + d * L * k; o[f'F{f}{q}'] = (p, n); p = n
    p = W0 + [-9, -8, 10]
    for q, (L, c, a) in enumerate(((30, (-.72, -.66, .28), (-1, .1, .55)), (28, (.18, -.97, .16), (-.8, -.2, .9)), (25, (.92, -.36, -.02), (-.5, -.4, 1.)))): lag = np.clip(open_ * (1 + .3 * q), 0, 1); d = unit(unit(np.array(c, float)) * (1 - lag) + unit(np.array(a, float)) * lag); n = p + d * L; o[f'T{q}'] = (p, n); p = n
    return o
def bone(seed, L, r0, r1, claw=False):
    """one bone, root at the origin, up along z, its inner side toward +x: knuckled at both ends, dried sinew drawn down its back, a hooked claw at the last"""
    r = np.random.default_rng(seed); n, m = (26 if claw else 18), 20; s = np.linspace(-.06, 1, n); a = np.linspace(0, 2 * np.pi, m + 1); P = []; U = []; ph = r.uniform(0, 6.28, 5)
    for i, t in enumerate(s):
        if claw: R = np.interp(t, [-.06, 0, .10, .26, .40, .46, .62, .82, 1], [r0 * .7, r0 * 1.02, r0 * 1.12, r0 * .80, r1 * 1.15, r1 * 1.0, r1 * .72, r1 * .38, .12]); c = np.array([max(0, t - .40) ** 1.7 * L * .62, 0, t * L])
        else: R = np.interp(t, [-.06, 0, .09, .22, .5, .78, .90, 1.0], [r0 * .7, r0 * 1.02, r0 * 1.16, r0 * .80, (r0 + r1) * .40, r1 * .86, r1 * 1.18, r1 * .84]); c = np.array([math.sin(t * 3.1) * -L * .025, 0, t * L])
        for j in range(m + 1):
            q = a[j]; back = max(0, -math.cos(q)); k = 1 + .10 * math.sin(3 * q + ph[0] + 2 * t) + .07 * math.sin(7 * q + ph[1] + 5 * t) + .22 * back ** 6 * (0 if claw and t > .42 else 1) + .045 * math.sin(t * 23 + ph[2] + 2 * math.sin(q)) - .12 * max(0, math.cos(q)) ** 4 * math.sin(np.clip(t, 0, 1) * math.pi)
            if claw and t > .42: k = 1 + .16 * (-math.cos(q)) - .12 * abs(math.sin(q)) ** 3
            P.append(c + np.array([math.cos(q), math.sin(q) * .92, 0]) * R * k); U.append((j / m * 1.0 + seed * .37, 1 - t * L / 110 + seed * .21))
    V_ = np.array(P); T = K.grid(n, m + 1); T = T[:, ::-1]; N = K.smooth_n(V_, T)
    if (N[len(N) // 2] @ (V_[len(N) // 2] - V_[(n // 2) * (m + 1):(n // 2 + 1) * (m + 1)].mean(0))) < 0: T = T[:, ::-1]; N = -N
    return V_, N, np.array(U), T
GIRTH = {'A0': (8.6, 7.0), 'A1': (6.8, 5.8), **{f'M{f}': (6.2, 7.0) for f in range(4)}, **{f'F{f}{q}': ((7.0, 6.0), (6.0, 5.0), (5.0, 4.0))[q] for f in range(4) for q in range(3)}, 'T0': (8.0, 6.9), 'T1': (6.9, 5.8), 'T2': (5.8, 4.6)}
KEYS = list(GIRTH); LEN = {k: float(np.linalg.norm(b - a)) for k, (a, b) in joints(0.).items()}
BONES = {k: bone(3 + 7 * i, LEN[k], *GIRTH[k], k in ('T2', 'F02', 'F12', 'F22', 'F32')) for i, k in enumerate(KEYS)}
def hand(open_, up, squeeze=0., t=0.):
    """each bone's matrix; up 0 (under the ground) .. 1 (out)"""
    o = {}; J = joints(open_); off = np.array([0, .40, -.92]) * 165 * (1 - up)
    for i, (k, (a, b)) in enumerate(J.items()):
        z = (b - a) / np.linalg.norm(b - a); m = (a + b) / 2; c = np.array([0, 2 if k[0] != 'A' else 40, m[2]]) - m; c = c if np.linalg.norm(c) > 1 else np.array([0, -1., 0]); x = c - z * (c @ z); x /= np.linalg.norm(x) + 1e-9; x = x + .02 * squeeze * math.sin(t * 29 + i) * np.cross(z, x); M = np.eye(4); M[:3, :3] = np.c_[x, np.cross(z, x), z]; M[:3, 3] = a + off + np.array([0, .5, 0]) * squeeze * math.sin(t * 33 + i * 1.3); o[k] = M
    return o


# ---- the tide: a breaking wave's shape along its width, 11 lengths each on its own node so the crest heaves unevenly
NT, TW = 11, 340.
def models():
    r = np.random.default_rng(240); L, nodes = [], []
    for k in KEYS:                                                         # (the light is inside it: it shows in the splits over its knuckles, and down its claws)
        nodes.append((k, 0, 0, 0)); V_, N, U, T = BONES[k]; n = len(V_) // 21; ring = V_.reshape(n, 21, 3); claw = k in ('T2', 'F02', 'F12', 'F22', 'F32')
        cuts = [(int(n * .42), n, 10, 1.)] if claw else []
        for q in range(1): j0 = 9 + int(r.integers(0, 3)); cuts.append((0, max(4, int(n * (.26 if claw else .34) * r.uniform(.7, 1.2))), j0, .7))
        for nm, tx, cl, sc, w in (('G', WHITE, PALE, 1.5, .20), ('S', WISP, COLD, 1.2, 1.15)):
            L.append(f'shape {nm}{k} tex={tx} color={f2(cl)},1 scale={sc} blend=add falloff=1 parent={k}')
            for i0, i1, j, g in cuts: P = ring[i0:i1, j].copy(); c = ring[i0:i1, :20].mean(1); P += (P - c) * .02; P += r.normal(0, .35, P.shape) * (g < 1); e = np.sin(np.pi * np.linspace(.05, .95, len(P))) ** .7; tube(L, P, w * (.4 + .6 * e) * g, e * g, lambda i, u: (u * .8, i / 7), 6)
    fx('grasp_glow', L, nodes); V.ground('grasp_crack', COLD, PALE, 96, 57)
    q = np.c_[r.normal(0, 20, 240), r.normal(62, 20, 240), r.uniform(0, 12, 240)]
    psys('grasp_dust', [smoke('PSYS_d', q, 220, (.9, .3), (13, 4), (170, 90), 10, GREY, .40, (0, 0, 1), (1., .4), (.45, 2.3), .08, (.05, .75)), smoke('PSYS_i', q, 200, (1.1, .4), (11, 4), (90, 50), 20, SOOT, .55, (0, 0, 1), (.9, .4), (.45, 2.1), .12, (.06, .75)), sysd('PSYS_hot', 'streak', q, 1100, (.55, .25), (.48, .18), (330, 150), -760, PALE, 1.0, 2.0, (0, 0, 1), (.8, .3), (.02, .45), (1, .3), .05)])
    q2 = np.c_[r.normal(2, 20, 260), r.normal(22, 26, 260), r.uniform(4, 92, 260)]
    psys('grasp_wisps', [smoke('PSYS_w', q2, 34, (.9, .25), (6.5, 2.2), (22, 12), 14, al=.52, scale=(.45, 2.2)), sysd('PSYS_m', 'mote', q2, 40, (.8, .25), (.05, .018), (36, 18), 24, COLD, 1.0, 1.7, fade=(.08, .5))])
    psys('grasp_crumble', [smoke('PSYS_f', q2, 520, (1.3, .4), (13, 4), (46, 26), 16, SOOT, .64, scale=(.5, 2.2), once=.2), sysd('PSYS_ash', 'mote', q2, 300, (1.2, .4), (.09, .03), (80, 40), -30, COLD, 1.0, 1.7, fade=(.05, .6), scale=(1, .3), once=.2)])
    # the wave: its back long and low, its face hollow, its lip thrown forward
    # the wave is smoke through and through: it rolls up its back, over the crest, and falls down its hollow face, carried along as one body; only threads of cold light lie in its crest
    L, nodes = [], []; O_ = r.uniform(0, 6.28, (3, 5)); NX = 14; X = np.linspace(-.5, .5, NT * NX + 1) * TW * .92; E = np.clip((1 - np.abs(X) / (TW * .5)) / .34, 0, 1) ** .7
    for k in range(NT):
        ix = np.arange(k * NX, k * NX + NX + 1); xc = X[ix].mean(); nodes.append((f'T{k}', xc, 0, 0))
        for n_ in range(3):
            o = O_[n_]; y = 46 - 11 * n_ + 7 * np.sin(X[ix] * .05 + o[0]) + 4 * np.sin(X[ix] * .13 + o[1]); z = (60, 70, 66)[n_] * (.55 + .45 * E[ix]) + 6 * np.sin(X[ix] * .07 + o[2]); w = np.clip(np.sin(X[ix] * .037 + o[3]) + .55 * np.sin(X[ix] * .09 + o[4]), 0, 1) ** 1.4 * E[ix]
            for nm, tx, cl, sc, wd in ((f'Th{n_}_', WHITE, PALE, .9, .20), (f'Tg{n_}_', WISP, COLD, .7, 2.6)): L.append(f'shape {nm}{k} tex={tx} color={f2(cl)},1 scale={sc} blend=add falloff=1 uscroll=.9 parent=T{k}'); tube(L, np.c_[X[ix] - xc, y, z], wd * (.25 + .75 * w), w * (.55, .8, .4)[n_], lambda i, u: (X[ix][i] / 50, u), 6)
    fx('tide_wave', L, nodes)
    box = lambda y0, y1, z0, z1, n=500, w=.45: np.c_[r.uniform(-w, w, n) * TW, r.uniform(y0, y1, n), r.uniform(z0, z1, n)]; P = box(-80, 40, 4, 46, 900); Pf = box(34, 56, 44, 64); D1_, D2_, D3_ = (.016, .017, .020), (.056, .059, .070), (.125, .135, .16)
    psys('tide_smoke', [smoke('PSYS_tail', box(-140, -50, 6, 26), 480, (.60, .2), (20, 6), (40, 24), 10, D1_, .80, (0, -.8, .5), (.7, .3), (.6, 1.7), fade=(.12, .6)), smoke('PSYS_back', box(-66, 4, 12, 44), 760, (.50, .15), (19, 5), (120, 30), 0, D1_, .88, (0, .55, .75), (.35, .2), (.65, 1.45), fade=(.10, .5)), smoke('PSYS_crest', box(-20, 30, 48, 64), 640, (.42, .12), (15, 4), (150, 40), -160, D2_, .86, (0, .92, .35), (.35, .2), (.6, 1.5), fade=(.10, .5)), smoke('PSYS_lip', box(30, 52, 40, 60), 520, (.34, .10), (11, 3), (170, 50), -420, D3_, .78, (0, .70, -.25), (.45, .2), (.55, 1.6), fade=(.08, .55)), smoke('PSYS_face', box(8, 42, 4, 32), 560, (.45, .12), (17, 5), (60, 30), 30, D1_, .88, (0, .3, .6), (.6, .3), (.6, 1.5), fade=(.10, .5)), sysd('PSYS_spray', 'streak', Pf, 80, (.40, .18), (.22, .08), (210, 90), -520, PALE, 1.0, 1.8, (0, .7, .6), (.6, .3), (.03, .5), (1, .3)), sysd('PSYS_mote', 'mote', P, 110, (.8, .3), (.08, .03), (90, 40), -20, COLD, 1.0, 1.7, (0, -.4, .8), (.8, .3), (.05, .5))])
    psys('tide_fall', [smoke('PSYS_f', P, 1100, (1.2, .4), (18, 6), (80, 44), 22, (.040, .043, .052), .74, scale=(.5, 2.1), once=.25, fade=(.08, .75)), sysd('PSYS_ash', 'mote', P, 700, (1.3, .4), (.10, .035), (120, 60), -30, COLD, 1.0, 1.7, fade=(.05, .6), scale=(1, .3), once=.2)])
    q = np.c_[r.normal(0, 16, (200, 2)), r.uniform(2, 14, 200)]; psys('tide_slam', [smoke('PSYS_i', q, 620, (1.0, .3), (17, 5), (240, 120), 18, SOOT, .66, (0, .8, .5), (1.0, .4), (.45, 2.2), .08, (.05, .75)), smoke('PSYS_d', q, 260, (1.1, .3), (16, 5), (260, 120), 8, GREY, .40, (0, .7, .5), (1.2, .4), (.45, 2.2), .07, (.05, .75)), sysd('PSYS_h', 'streak', q, 480, (.5, .2), (.32, .12), (420, 190), -700, PALE, 1.0, 2.0, (0, .9, .5), (.6, .3), (.02, .45), (1, .3), .06)])


def grasp():
    R = Run('grasp'); G = R.G; gl, cr, ht = (G.Model(n) for n in ('grasp_glow', 'grasp_crack', 'shade_hit')); tx, nt = R.kt('thorn'); HV = {k: R.vao(*BONES[k], keep=True) for k in KEYS}
    wp = [json_kit('grasp_wisps')]; st = [np.array([-4., 138, 0]), np.array([120., 330, 0]), np.array([-130., 400, 0])]; Z = [G.zombie(34, 1), G.zombie(22, 2), G.zombie(40, 4)]; HIT = .405; T0 = .47; SH = .19; REL = T0 + SH + 1.5
    for speed, cam, cap in ((1., 0, 'full speed, your view'), (1., 1, 'full speed, from the side'), (.30, 1, 'slowed down')):
        END = 3.1 if speed == 1 else 1.05; sc = G.Scene((0, -40, 132), (0, 130, 72), 60) if cam == 0 else G.Scene((-215, 20, 128), (6, 150, 56), 46); R.start(sc, 0. if speed == 1 else .36, 7)
        def step(t, dt):
            if R.at('w', .24): R.reel.snd('shade_swing_1', .7, -.18)
            if R.at('h', HIT): R.reel.snd('shade_cut_1', .8); R.ev.append((t, .014, 10)); G.once(R.P, 'shade_smoke', G.trs(st[0] + [0, -14, 86]), .6)
            if R.at('b', T0): R.reel.snd('gr_burst', 1.); R.ev.append((t, .018, 7)); G.once(R.P, 'grasp_dust', G.trs(st[0]), 1.); R.S.append(G.Stones(st[0] + [0, 62, 0], 260, 5))
            if R.at('c', T0 + SH): R.reel.snd('gr_clench', 1.); R.ev.append((t, .026, 7))
            if R.at('f', REL): R.reel.snd('gr_crumble', .9); G.once(R.P, 'grasp_crumble', G.trs(st[0]), 1.)
            if T0 + .06 < t < REL: R.P.emit(wp[0], G.trs(st[0]), 0, dt)
        def draw(t, so, fx_, li, sh):
            M = cut_pose(cut_angle(t)); (R.me(so, M), fx_.extend(R.look.fx(M, t))) if cam == 0 or t < .60 else None; sh.append((0, 0, 30, .6)) if cam else None
            a = t - T0; up = 1 - (1 - np.clip(a / .13, 0, 1)) ** 3; cl = np.clip((a - .09) / (SH - .09), 0, 1) ** 2.2; dn = np.clip((t - REL) / .50, 0, 1); sq = float(a > SH) * (.6 + .4 * math.sin(a * 5)) * (1 - dn); k = st[0]
            if a > 0:
                fx_.append((cr, G.trs(k + [0, 62, 0], G.rotz(.7), .8 * min(1, a * 12)), t, (.07 * math.exp(-a * 2.2) + .02) * (1 - dn), None))
                if dn < 1:
                    F = hand(1 - cl + .7 * dn ** .7, up * (1 - dn ** 1.6), sq, t); B0 = G.trs(k, G.rotz(-.18)); nd = {}
                    for q, m in F.items(): W = B0 @ m; so.append((HV[q], tx, (.185, .19, .205), W, (.10, .075), nt)); nd[q] = W
                    fx_.append((gl, np.eye(4), t, (.55 + .7 * math.exp(-max(0, a - SH) * 5) * (a > SH)) * (1 - dn), nd))
                li.append((k + [-46, -66, 96], C3 * (.9 * math.exp(-a * 4) + .55) * (1 - dn))); li.append((k + [-70, 60, 70], C3 * (.5 * math.exp(-a * 4) + .45) * (1 - dn))); li.append((k + [50, -30, 80], C3 * (1.2 * math.exp(-max(0, a - SH) * 7) * (a > SH))))
            for i, z in enumerate(Z):
                w = R.wander(i, t); y0 = np.pi - np.arctan2(st[i][0], st[i][1] + 40) * .6
                if i: R.zed(so, sh, z, st[i] + [w[0], -26 * t, 0], y0, lean=w[1]); continue
                b = max(0, t - HIT); j = .30 * math.exp(-b * 3.4) * min(1, b * 22) if a < SH else 0; hd = float(a > SH) * (1 - dn); fall = np.clip((t - REL - .1) / .7, 0, 1); lift = 7 * np.clip((a - SH) / .08, 0, 1) * (1 - dn)
                Rm = G.rotz(y0 + .16 * math.sin(t * 15) * hd) @ G.tilt(j + .09 * math.sin(t * 11.3) * hd + .20 * smooth(fall)); so += G.body(z, G.trs(k + [2.2 * math.sin(t * 19) * hd, 10 * (1 - math.exp(-b * 9)) * (a < SH) * 0, lift], Rm)); sh.append((k[0], k[1], 44, .8))
                g = G.grown(t, HIT, .20, .4, .9)
                if g: fx_.append((ht, G.trs(k + [0, -20, 86], None, g[0]), t, g[1] * .7, None)); li.append((k + [0, -50, 92], C3 * 1.2 * g[1]))
        R.play('Grasping Dead - Tier I, light attack', cap, speed, END, step, draw, ((.28, .54),))
    R.reel.end()
def json_kit(n): import json; return json.loads((V.WORK / f'{n}_psys.json').read_text())


def tide():
    R = Run('tide'); G = R.G; wv, sp = (G.Model(n) for n in ('tide_wave', 'thorn_crack')); kit = json_kit('tide_smoke'); T0 = .52; RUN = .92; D0, D1 = 70., 610.
    st = [(-40, 200, 0), (52, 265, 0), (-110, 330, 0), (10, 380, 0), (104, 440, 0), (-64, 490, 0), (36, 560, 0), (250, 500, 0)]; Z = [G.zombie(18 + 8 * i, i + 1) for i in range(len(st))]
    y_at = lambda a: D0 + (D1 - D0) * (1 - (1 - np.clip(a / RUN, 0, 1)) ** 1.55); hit = [T0 + RUN * (1 - (1 - (s[1] - 34 - D0) / (D1 - D0)) ** (1 / 1.55)) if abs(s[0]) < 170 else 9e9 for s in st]
    def swing(t):       # (a low heavy: drawn back behind the hip, swept along the ground and up through the end of it)
        u = smooth(np.clip(t / .36, 0, 1)); v = np.clip((t - .36) / .20, 0, 1) ** 1.5; w = smooth(np.clip((t - .56) / .6, 0, 1)); a = 1.05 * u - 2.1 * v; tip = np.array([math.sin(a), math.cos(a) * .95, -.42 + .14 * (1 - u) + .55 * w]); lead = np.array([-math.cos(a), math.sin(a), .10]); return pose(tip, lead, np.array([10 + 8 * math.sin(a), 24, 78 - 16 * u * (1 - w)]) + tip / np.linalg.norm(tip) * 20)
    for speed, cam, cap in ((1., 0, 'full speed, your view'), (1., 1, 'full speed, from the side'), (.34, 1, 'slowed down')):
        END = 3.0 if speed == 1 else 1.7; sc = G.Scene((0, -58, 140), (0, 300, 62), 62) if cam == 0 else G.Scene((-540, 40, 178), (0, 350, 40), 50); R.start(sc, 0. if speed == 1 else .40, 11); now = [0.]
        def M_at(a): return G.trs([0, y_at(a), 0], None, 1.)
        def step(t, dt):
            a = t - T0; now[0] = t
            if R.at('v', .30): R.reel.snd('shade_swing_2', .8, -.1)
            if R.at('s', T0): R.reel.snd('td_slam', .9); R.reel.snd('td_wave', 1.1); R.ev.append((t, .030, 5)); G.once(R.P, 'tide_slam', G.trs([0, D0 - 10, 0]), 1.); R.S.append(G.Stones(np.array([0, D0, 0]), 280, 4))
            for i, h in enumerate(hit):
                if R.at(('h', i), h): R.ev.append((t, .010, 9)); (G.once(R.P, 'shade_smoke', G.trs(np.array(st[i]) + [0, 0, 40.]), .5) if i % 2 == 0 else None)
            for n, d in enumerate((230, 400, 540)):
                if R.at(('q', n), T0 + RUN * (1 - (1 - (d - D0) / (D1 - D0)) ** (1 / 1.55))): R.S.append(G.Stones(np.array([(-60, 70, -20)[n], d, 0.]), 190, 8 + n))
            if 0 < a < RUN: R.P.emit(kit, np.eye(4), 0, dt * (1 if a < RUN - .1 else .5), lambda: M_at(now[0] - T0) @ np.diag([.42 + .58 * smooth((now[0] - T0) / .45), 1, 1, 1]))
            if R.at('e', T0 + RUN): G.once(R.P, 'tide_fall', M_at(RUN) @ np.diag([1, 1, .8, 1]), 1.)
        def draw(t, so, fx_, li, sh):
            a = t - T0; M = swing(t); (R.me(so, M), fx_.extend(R.look.fx(M, t))); sh.append((0, 0, 30, .6)) if cam else None
            if 0 < a < RUN + .38:
                g = smooth(a / .16); dn = np.clip((a - RUN + .06) / .42, 0, 1); w = .42 + .58 * smooth(a / .45); y = y_at(a) + 46 * dn; nd = {}
                for k in range(NT): ph = k * 1.7; h = g * (1 - dn ** 1.3) * (1 + .15 * math.sin(a * 13 + ph) + .08 * math.sin(a * 23 + 2 * ph)); n = wv.nodes[f'T{k}']; m = np.eye(4); m[:3, 3] = n + [0, 8 * math.sin(a * 9 + ph) + 14 * dn, 0]; m[2, 2] = max(.01, h); m[1, 1] = 1 + .5 * dn; nd[f'T{k}'] = m
                fx_.append((wv, G.trs([0, y, -1]) @ np.diag([w, 1, 1, 1]), t, (1 - dn), nd)); li += [(np.array([x * w, y + 60, 40.]), C3 * .30 * g * (1 - dn)) for x in (-110, 0, 110)]
            for i, z in enumerate(Z):
                w = R.wander(i, t); y0 = np.pi - np.arctan2(st[i][0], st[i][1] + 60) * .6; on = hit[i] < 1e8; R.zed(so, sh, z, np.array(st[i], float) + [w[0], 0, 0], y0, hit[i] + .02 if on else None, (st[i][0] / 420, 1., 0), 150 + 22 * (i % 3), 210 + 26 * (i % 3), w[1], t)
        R.play('Black Tide - Tier II, heavy attack', cap, speed, END, step, draw, ((.36, .58),))
    R.reel.end()


if __name__ == '__main__': [globals()[a]() for a in sys.argv[1:]]
