"""(Noah, Dec 25, 2 A C D) the three quest steps that change, on the altar's own ground: the souls carried to a bone urn before they fade; six cold braziers, each lit by its own
shout's kills; a wound in the Temper costs ten kills, not all of them.

    python3 tools/eggsteps.py urn | heat | temper      build/wonderbuild/step_<name>.mp4      (STILL=2.0,4.1 for frames only)"""
import math, os, subprocess, sys, wave
import numpy as np, cv2
from PIL import Image
import altaropts as A, wonderbuild as Q
from altaropts import C, G, ss, bump, trs, tx, tube, Dust, DEP, ROOT, FPS, HZ
from wonderbuild import WP, ease, stream, axis, rnd, label, VIO, GLD, ORG, D
URN = ROOT / 'build/urn'; PV = np.array([.42, .10, .95]); PO = np.array([1.5, .55, .14]); SUNLIT = 1.
class Prop:
    """a carved piece, its sheet, its light (how high it is lit)"""
    def __init__(s, name): K = np.load(URN / f'{name}.npz'); F = K['F'].ravel(); s.va, s.dv = A.vao(K['V'][F], np.c_[K['UV'][F][:, 0], K['UV'][F][:, 1]], K['N'][F], WP); s.t = [tx(URN / f'{name}_{k}.png', 2048) for k in 'dng']
def solid_(L):   # L: [prop, matrix, metal, colour of its light, how bright, how high it is lit, heat]
    def f(s, VP, shadow, li=[]):
        if shadow:
            for q in L: DEP['M'].write(q[1].T.astype('f4').tobytes()); q[0].dv.render()
            return
        U = WP; U['VP'].write(VP.T.astype('f4').tobytes()); U['SVP'].write(s.SVP.T.astype('f4').tobytes()); U['eye'], U['sun'] = tuple(s.eye), tuple(A.SUN); A.ST.use(3); U['sm'], U['td'], U['tn'], U['tg'] = 3, 0, 1, 2; LL = (A.centre(A.B_, .8) + f.li)[:8]; U['nl'] = len(LL); U['lp'] = [tuple(map(float, l[0])) for l in LL] + [(0, 0, 0)] * (8 - len(LL)); U['lc'] = [tuple(map(float, l[1])) for l in LL] + [(0, 0, 0)] * (8 - len(LL))
        U['heaty'], U['hcol'], U['fade'], U['glassy'], U['flash'], U['tint'], U['secs'] = 1e3, (1, 1, 1), 1., 0., 0., (.95,) * 3, f.t
        for p, M, metal, col, gl, cl, heat in L: U['mask'] = 4; U['M'].write(M.T.astype('f4').tobytes()); [x.use(i) for i, x in enumerate(p.t)]; U['metal'], U['gcol'], U['glow'], U['climb'], U['heat'] = metal, tuple(map(float, col)), float(gl), float(cl), float(heat); p.va.render()
    return f
def flame(du, r, at, k, cols, w=9., h=95., n=26, smoke=True, dt=1 / 60):
    """a standing flame of fine fire: grains rising off a bed, drawn in to its tip, dark smoke above"""
    m = int(n * k + r.random()); 
    if m < 1: return
    a = r.uniform(0, 6.283, m); q = w * np.sqrt(r.random(m)); P = np.array(at) + np.c_[np.cos(a) * q, np.sin(a) * q, r.uniform(0, 4, m)]; hot = 1 - q / w; V = np.c_[-np.cos(a) * q * 1.5 + r.normal(0, 9, m), -np.sin(a) * q * 1.5 + r.normal(0, 9, m), h * (.55 + .75 * hot) * r.uniform(.7, 1.2, m)]; c = np.array(cols)[r.integers(0, len(cols), m)] if len(cols) < 5 else np.where((hot + r.normal(0, .16, m) > .42)[:, None], np.array(cols)[r.integers(3, 5, m)], np.array(cols)[r.integers(0, 3, m)])
    du.sparks(P, V, r.uniform(.35, .75, m) * (.6 + .5 * hot), r.uniform(1.5, 3.2, m) * (.6 + .4 * k), c * .21, 34, .4)
    if smoke and r.random() < .13 * k: du.puffs(np.array(at)[None] + [0, 0, 34], r.normal(0, 7, (1, 3)) + [0, 0, 46], r.uniform(1., 1.8, 1), r.uniform(9, 15, 1), np.array([.07, .055, .09]), .34)

SAY = dict(urn=('THE OSSUARY   4 of 5', [(0, 'Tear out its soul'), (2.5, 'Carry it before it fades'), (6.6, 'The bone urn drinks'), (9.4, 'Twenty souls fill it')]),
           heat=('THE FORGING   2 of 5', [(0, 'Six cold braziers stand round the altar'), (2.0, 'Each shout lights its own'), (8.0, 'All six burn, and the blade is welded')]),
           temper=('THE FORGING   4 of 5', [(0, 'Forty kills with the blade light its runes'), (3.4, 'A wound costs ten of them, never all'), (5.4, 'Kill on, and it is tempered')]))
LEN = dict(urn=13.2, heat=11.6, temper=8.6)
def sound(kind, END, ev):
    n = int(END * 44100); T = np.zeros(n); H = A.load
    def get(k):
        try: return H(k)
        except StopIteration: H.c[k] = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', str(next((ROOT / 'assets/sound').glob(f'**/{k}.wav'))), '-ac', '1', '-ar', '44100', '-f', 's16le', '-'], capture_output=True, check=True).stdout, '<i2') / 32768.; return H.c[k]
    def put(a, at, v=1., fi=.004, fo=.3, dur=None, rate=1.):
        a = np.array(get(a) if isinstance(a, str) else a, float); a = np.interp(np.arange(0, len(a) - 1, rate), np.arange(len(a)), a); a = a[:int(dur * 44100)] if dur else a; a = a / (np.abs(a).max() + 1e-6) * v; q = min(len(a), int(fi * 44100)); a[:q] *= np.linspace(0, 1, q); q = min(len(a), int(fo * 44100)); a[len(a) - q:] *= np.linspace(1, 0, q) ** 1.5; k = int(max(at, 0) * 44100); a = a[:max(0, n - k)]; T[k:k + len(a)] += a
    put(np.tile(get('freed_a'), 4), 0, .15, 1., 1.2, END); j = 0
    for k, t, *x in ev:
        j += 1
        if k == 'tear': put('necro_rip_1', t, .6)
        if k == 'drink': put(f'necro_drink_{1 + j % 2}', t, .5); put(f'soul_fly_{1 + j % 3}', t - .6, .22, .2)
        if k == 'full': put('brew_boneburst_1', t - .1, .35); put('arcane_impact_1', t, .5)
        if k == 'lit': put(f'shadowfire_impact_{1 + j % 3}', t - .02, .55, .01, .7); put(f'fire_impact_{1 + j % 3}', t, .22, .01, .8, None, .75)
        if k == 'weld': put('slayer_draw_1', t - .05, .5); put(A.stonehit(5, 2.), t, .4); put('arcane_impact_2', t, .4)
        if k == 'ring': put('slayer_draw_1', t, .20, .001, .2, .3, 1. + .012 * x[0])
        if k == 'wound': put(A.stonehit(8, 1.6), t, .45); put('fire_impact_2', t, .3, .002, .6, None, .7)
        if k == 'done': put('slayer_draw_1', t - .04, .5, .002, .5); put('arcane_impact_3', t, .45)
    if kind == 'urn': [put(f'soul_fly_{1 + i % 3}', 9.4 + .15 * i, .16, .15, .3) for i in range(12)]; [put(A.thump(80, .16, i) * .5, 2.6 + .57 * i, .10) for i in range(6)]
    if kind == 'heat': put('soul_fly_1', 8.3, .3, .5, .4, None, .6)
    T = np.tanh(T * 1.15); T[-15000:] *= np.linspace(1, 0, 15000); o = D / f'step_{kind}'
    with wave.open(f'{o}.wav', 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(44100); w.writeframes((T * .92 * 32767).astype('<i2').tobytes())
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{o}_mute.mp4', '-i', f'{o}.wav', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart', f'{o}.mp4'], check=True)
def run(kind):
    S = A.Stage(); du = Dust(5); r = rnd(11); dt = 1 / FPS; END = LEN[kind]; n = int(END * FPS); st = [float(x) for x in os.environ.get('STILL', '').split(',') if x]; ev = []
    pp = None if st else subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{A.WD}x{A.HT}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '17', '-pix_fmt', 'yuv420p', str(D / f'step_{kind}_mute.mp4')], stdin=subprocess.PIPE)
    if kind == 'urn':
        P = Prop('urn'); UA = np.array([150., -330, 0]); husk, shroud, tear = (G.Model(x) for x in ('soul_husk', 'soul_shroud', 'soul_tear')); Q0 = np.array([-250., -560, 0]); path = {}
        SOUL = [dict(o=j * 2.094, t=0.) for j in range(3)]; DROP = [6.7, 7.05, 7.4]
    if kind == 'heat': P = Prop('brazier'); BP = [np.array([math.cos(a), math.sin(a), 0]) * 268 for a in np.arange(6) * math.pi / 3 + math.pi / 6]; W = Q.Wonder('slayer'); LIT = [2.2 + .85 * i for i in range(6)]; ODR = [4, 5, 0, 3, 1, 2]
    if kind == 'temper': W = Q.Wonder('slayer')
    def key(t, K):   # a camera, or anything, eased through its keys
        T = [k[0] for k in K]; i = int(np.clip(np.searchsorted(T, t) - 1, 0, len(K) - 2)); return PCH[id(K)](np.clip(t, T[0], T[-1]))
    from scipy.interpolate import PchipInterpolator as PC
    for f in range(n):
        t = f * dt; glo, L, fxm, props, X = [], [], [], [], {}; w = .95 + .1 * math.sin(t * 1.25); GD = []; shake = 0.
        if kind == 'urn':
            # through your own eyes: the soul comes out, gathers at your side, and you run it to the urn
            T_ = [0, 1.0, 2.3, 3.4, 5.0, 6.2, 8.0, 13.2]; E = PC(T_, np.array([[-330, -900, 118], [-320, -880, 118], [-270, -800, 118], [-190, -720, 119], [10, -590, 118], [70, -520, 118], [80, -512, 116], [92, -505, 116]], float))(t); AT = PC(T_, np.array([[-250, -560, 92], [-250, -560, 96], [-215, -560, 100], [-60, -440, 84], [120, -340, 62], [148, -332, 46], [150, -330, 44], [150, -330, 52]], float))(t); walk = float(ss(2.4, 3.2, t) * (1 - ss(5.6, 6.3, t))); E = E + [0, 0, 2.4 * walk * math.sin(t * 11)]
            S.cam(E, AT, 60, 4.); fw = (AT - E) / np.linalg.norm(AT - E); rt = np.cross(fw, [0, 0, 1.]); rt /= np.linalg.norm(rt); up = np.cross(rt, fw); full = 0.
            for j, s in enumerate(SOUL):   # (three carried: two already yours, the third torn out as you watch)
                tt = .75 if j == 2 else -5; fade = float(1 - .45 * ss(tt + 2, DROP[j], t)); side = E + fw * 74 + rt * (-34 + 13 * math.cos(t * 1.9 + s['o'])) + up * (-14 + 9 * math.sin(t * 1.9 + s['o']))
                if j == 2:
                    c = Q0 + [0, 0, 84]; a = t - tt
                    if 0 <= a < 1.45:
                        u = ease((a - .35) / 1.0); p = c + [0, 0, 26 * math.sin(min(a, 1.45) * 2.0)] + (side - c) * u; k = 1 - .86 * float(ss(.45, 1.2, a)); yaw = math.atan2(-(E - c)[0], (E - c)[1]); fxm.append((husk, trs(p, G.rotz(yaw + math.pi) @ A.rx(.15 + .5 * u), k), t * .4, .42 * float(ss(0, .15, a)) * float(1 - ss(1.1, 1.42, a)), (.8, .62, 1.))); L.append((p + [0, -20, 10], VIO * 1.0)); a < .9 and stream(du, r, np.linspace(p + r.normal(0, 8, 3), p - (side - c) * .12 + [0, 0, -20], 6), [VIO * 1.3, VIO], 5, 60, .5, .4, 7)
                        q = G.grown(t, tt, .20, .35, 1.1)
                        if q: fxm.append((tear, trs(c, None, 1), t * .4, q[1], (.8, .62, 1.)))
                        if a < dt: A.burst(du, c, 120, 240, VIO * 1.7 + .1, (.4, 1.), .9, -80); ev.append(('tear', t))
                    if a < 1.25: continue
                d_ = (t - DROP[j]) / .75
                if d_ >= 1: full += .1; continue
                lip = UA + [0, 0, 92]; q_ = ease(min(max(d_, 0), 1)); p = side if d_ < 0 else (1 - q_) ** 2 * side + 2 * q_ * (1 - q_) * (lip + [0, 0, 26]) + q_ ** 2 * (UA + [0, 0, 44])
                # (the soul you carry: the dead one itself, small, its torn tail lagging behind it)
                vd = path.get(j, p); path[j] = vd + (p - vd) * min(1, dt * 7); lag = (path[j] - p); lag = lag / max(1., np.linalg.norm(lag) / 9.); fc = E - p; yaw = math.atan2(-fc[0], fc[1]); k = .15 * (1 - .5 * q_); fxm.append((husk, trs(p, G.rotz(yaw + math.pi + .5 * math.sin(t * 1.3 + j)) @ A.rx(.35 + .8 * q_), k), t * .4, .40 * fade, (.8, .62, 1.)))
                z = np.linspace(0, 1, 26); wv = np.c_[np.sin(z * 6 - t * 7 + j), np.cos(z * 5 - t * 6 + j), z * 0] * 1.9 * z[:, None]
                for b_ in (-1, 0, 1): H = p + [0, 0, -5 * (1 - q_)] + wv * (1 + .3 * b_) + np.outer(z, lag * 1.5 + [0, 0, -13]) + np.outer(np.sin(z * 3), rt * b_ * 1.6); g = (1 - z) ** 1.3 * fade * .55; glo.append(tube(H, .75 * (1 - z) ** .7 + .03, VIO * g[:, None], 7))
                L.append((p + [0, 0, 6], VIO * .5 * fade))
                if f % 2 == 0: du.sparks(p + r.normal(0, 2, (1, 3)), r.normal(0, 7, (1, 3)) + [0, 0, 9], r.uniform(.5, 1.0, 1), r.uniform(.14, .26, 1), VIO * 1.3 * fade + .05, 0, .6)
                if 0 <= d_ - 1 + dt / .75 and d_ < 1: A.burst(du, UA + [0, 0, 62], 60, 170, VIO * 1.7 + .1, (.4, 1.), .8, -60); ev.append(('drink', t))
            fill = .16 + .10 * sum(float(ss(d + .7, d + 1.0, t)) for d in DROP) + .57 * float(ss(9.4, 11.6, t)); puls = 1 + .25 * sum(math.exp(-(t - d - .72) * 5) for d in DROP if t > d + .72); props.append([P, trs(UA, G.rotz(.35)), .10, VIO, (.85 + .35 * float(ss(11, 12, t))) * puls, -6 + 74 * fill, 0.]); L.append((UA + [0, 0, 78], VIO * (.15 + .8 * fill) * puls)); L.append((UA + [-46, -70, 14], VIO * .35 * fill * puls))
            if t > 9.4:   # (the nights after, quickened: soul upon soul until it brims)
                for j in range(12):
                    q = (t - 9.4 - j * .15) / .95
                    if not 0 < q < 1: continue
                    a0 = 2.4 + j * 1.1 + q * 1.3; R0 = 210 * (1 - q) ** 1.2; p = UA + [math.cos(a0) * R0, math.sin(a0) * R0, 70 + 75 * math.sin(q * math.pi) - 30 * q ** 4]; back = np.array([math.cos(a0 - .3), math.sin(a0 - .3), .15]); fc = E - p; k = .24 * (1 - .75 * q ** 2); g0 = min(1, q * 5) * (1 - q ** 6); fxm.append((husk, trs(p, G.rotz(math.atan2(-fc[0], fc[1]) + math.pi + .4 * math.sin(j)) @ A.rx(.5 + .8 * q), k), t * .4, .42 * g0, (.8, .62, 1.)))
                    z = np.linspace(0, 1, 18); wv = np.c_[np.sin(z * 6 - t * 8 + j), np.cos(z * 5 - t * 7 + j), z * 0] * 3 * z[:, None]
                    for b_ in (-1, 0, 1): glo.append(tube(p + [0, 0, -7 * k / .24] + wv * (1 + .3 * b_) + np.outer(z, back * 26 + [0, 0, -12]) + np.outer(np.sin(z * 3), rt * b_ * 2.4), 1.1 * (1 - z) ** .7 + .03, VIO * ((1 - z) ** 1.3 * g0 * .5)[:, None], 7))
                k = float(ss(11.0, 11.9, t)); flame(du, r, UA + [0, 0, 56], k, [VIO * 1.3, VIO * .8, np.array([.9, .7, 1.3])], 8, 70, 16, False)
                if abs(t - 11.6) < dt / 2: A.burst(du, UA + [0, 0, 64], 260, 330, VIO * 1.7 + .15, (.5, 1.5), 1., -120); A.ringdust(du, 30, 14, 130, 16, 20, .28); ev.append(('full', t))
        if kind == 'heat':
            a = -.95 + .85 * t / END; zo = float(ss(8.0, 9.3, t)); R = 690 - 130 * zo; S.cam((math.sin(a) * R, -math.cos(a) * R, 240 - 10 * zo), (0, 0, 176 + 50 * zo), 50)
            for i, b in enumerate(BP):
                u = t - LIT[i]; k = float(ss(0, .5, u)); fl = k * (1 + 1.3 * math.exp(-max(u, 0) * 3) * (u > 0)); dn = float(1 - ss(9.3, 10.4, t)) * .75 + .25; at = b + [0, 0, 46]; kind_ = ODR[i]
                props.append([P, trs(b, G.rotz(i * 1.0)), .45, PO * .75, 1.7 * k * (.85 + .15 * math.sin(t * 13 + i * 2)), 200, 0.])
                if u > 0:
                    flame(du, r, at, fl * dn, [PV * 1.5, PV, np.array([.6, .12, .8]), PO, np.array([1.7, .8, .25])], 11 + 3 * k, 105 if u > .4 else 170, 26); 
                    if i % 2 == int(t * 8) % 2 or True: L.append((b * .93 + [0, 0, 84], (PO * .60 + PV * .12) * fl * dn))
                # its shout's last kill comes into it: a dark comet, each shout in its own shape
                v = (t - LIT[i] + .62) / .62
                if 0 < v < 1:
                    s0 = b * 2.0 + np.array([-b[1], b[0], 0]) * .45 + [0, 0, 40]; m = np.linspace(max(0, v - .45), v, 26); c_ = ease(v) if 0 else v; H = np.outer(1 - m, s0) + np.outer(m, at) + np.c_[m * 0, m * 0, 120 * m * (1 - m)]; sd = np.array([-b[1], b[0], 0]) / 268
                    if kind_ == 0: tr = [H + np.outer(np.abs((m * 16) % 1 - .5) * 16 - 4, [0, 0, 1])]                                  # Creeping Dark: thorns
                    elif kind_ == 1: sp = (1 - m / max(v, .01)) * 1; tr = [H + np.outer((v - m) * 85 * (.6 + .4 * abs(math.sin(t * 16))), q_ * sd + [0, 0, .5]) for q_ in (-1, 1)]    # Black Wings: a pair of wings
                    elif kind_ == 2: tr = [H + np.array([math.sin(j * 2.4 + t * 9), math.cos(j * 2.1 + t * 8), math.sin(j * 1.7 + t * 10)]) * 13 for j in range(5)]       # Raven Storm: a flock
                    elif kind_ == 3: tr = [H + np.outer((1 - m) ** 2 * 170, [0, 0, 1])]                                                       # Nightfall: falls out of the sky
                    elif kind_ == 4: tr = [H + np.c_[np.cos(m * 30 + j * 2.1)[:, None] * sd * 15, ] + np.outer(np.sin(m * 30 + j * 2.1) * 15, [0, 0, 1]) for j in range(3)]   # Maw: a turning throat
                    else: tr = [H + np.outer(np.sin(m * math.pi) * 34, q_ * sd) for q_ in (-1, 1)]                                               # Shadow Twin: two that become one
                    for H_ in tr: stream(du, r, H_, [PV * 1.6, PV, PO * .8], int(46 / len(tr)) + 4, 260, 1.7, .30, 3.4); du.puffs(H_[-1:] , r.normal(0, 10, (1, 3)), r.uniform(.5, .9, 1), r.uniform(8, 13, 1), np.array([.06, .045, .09]), .5)
                    L.append((H[-1], PV * 1.8))
                if 0 <= u < dt: A.burst(du, at + [0, 0, 10], 150, 260, PO * 1.2, (.4, 1.1), 1., -200); du.puffs(np.repeat(at[None], 8, 0), r.normal(0, 40, (8, 3)) + [0, 0, 50], r.uniform(.8, 1.5, 8), r.uniform(12, 22, 8), np.array([.07, .055, .09]), .42); ev.append(('lit', t, i)); 
                shake += .0014 * math.exp(-u * 9) * (u > 0)
            # all six: their fire goes into the hanging shards and welds them
            t_ = Q.LOCK[0] + .4 if t < 8.3 else Q.T0[1] + (t - 8.3); M = W.pose(Q.LOCK[0] + .75) ; M = trs([0, 0, 3 * math.sin(t * 1.1)]) @ M; u = (t - 8.3) / 1.6; weld = 1 - ease((t - 9.86) / .10); heat = 1.15 * float(ss(.25, .95, u)); X = dict(M=M, gap=.62 * weld, heat=heat, gl=0., cl=0.)
            if -.05 < u < 1.1:
                for j in range(6): s_ = np.linspace(0, 1, 46); z, z2 = float(ss(0, .5, u - j * .02)), float(ss(.75, 1.1, u)); s_ = z2 + (z - z2) * s_; b = BP[j] + [0, 0, 70]; tg = (M @ [0, 22 + 11 * j, 0, 1.])[:3]; H = b + np.outer(s_, tg - b) + np.outer(np.sin(s_ * math.pi), [0, 0, 46]) + np.c_[np.sin(s_ * 21 - t * 13 + j), np.cos(s_ * 19 - t * 12 + j), np.sin(s_ * 17 - t * 11)] * (4 * np.sin(np.pi * s_))[:, None]; stream(du, r, H, [PV, PO, PO * .8, PV * .7], 20 if z > z2 + .01 else 0, 240, 1.3, .28, 4.)
            if 0 <= t - 9.9 < dt: A.burst(du, (M @ [0, 50, 0, 1.])[:3], 300, 380, np.array([2., 1.1, .4]), (.4, 1.3), 1., -300); ev.append(('weld', t))
            L = sorted(L, key=lambda l: -float(np.sum(l[1])))[:5]; L.append(((M @ [0, 50, 0, 1.])[:3] + [0, -34, 0], np.array([1.4, .55, .15]) * 1.5 * heat))
        if kind == 'temper':
            a = -.10 + .20 * t / END; S.cam((math.sin(a) * 262, -math.cos(a) * 262, 290), (0, 0, 303), 40); M = trs([0, 0, 3 * math.sin(t * 1.1)]) @ W.pose(Q.LOCK[0] + .75)
            # kills: 30 by 3.2 s, the wound at 3.7 takes ten, then on to 40 by 7.2
            kl = 30 * np.clip(t / 3.2, 0, 1) if t < 3.7 else 30 - 10 * float(ss(3.7, 4.15, t)) if t < 4.9 else 20 + 20 * np.clip((t - 4.9) / 2.3, 0, 1); k0 = int(kl) if t < 3.7 or t > 4.9 else kl; X = dict(M=M, gap=0., heat=0., gl=1.5 + (1.6 * math.exp(-(t - 7.2) * 2) if t > 7.2 else 0), cl=14 + (W.hi - 14) * k0 / 40 + (12 if k0 >= 40 else 0)); on = lambda y, x=0: (M @ np.array([x, y, 0, 1.]))[:3]; y = min(X['cl'], W.hi - 3)
            if f and (t < 3.3 or 4.9 < t < 7.3) and int(kl) != X_.get('k', 0) and int(kl) % 2 == 0: A.burst(du, on(y), 26, 190, np.array([2.0, 1.2, .45]), (.2, .6), .7, -380); ev.append(('ring', t, int(kl)))
            X_ = dict(k=int(kl)); L.append((on(50) + [0, -34, 0], GLD * (.25 + .9 * kl / 40)))
            wd = t - 3.7
            if 0 <= wd < .5:   # (the wound: the light runs out of its last ten runes and falls as dying embers)
                m = 9; du.sparks(np.array([on(v) for v in r.uniform(y - 2, y + 20, m)]), r.normal(0, 30, (m, 3)), r.uniform(.6, 1.3, m), r.uniform(.8, 1.5, m), np.array([1.7, .30, .10]), -300, .8); L.append((on(70) + [0, -40, 0], np.array([1.6, .12, .06]) * (1 - wd * 2)))
            if 0 <= wd < dt: A.burst(du, on(72), 90, 260, np.array([1.8, .28, .1]), (.4, 1.1), .9, -420); ev.append(('wound', t))
            shake += .004 * math.exp(-wd * 8) * (wd > 0)
            if 0 <= t - 7.2 < dt: A.burst(du, on(50), 320, 380, np.array([2., 1.25, .5]), (.5, 1.4), 1., -260); ev.append(('done', t))
        sol = solid_(props); sol.li, sol.t = L, t; blade = X if 'M' in X else None
        def solid(s, VP, sh, sol=sol, bl=blade):
            sol(s, VP, sh)
            if not bl: return
            if not sh: U = WP; U['VP'].write(VP.T.astype('f4').tobytes()); U['SVP'].write(s.SVP.T.astype('f4').tobytes()); U['eye'], U['sun'] = tuple(s.eye), tuple(A.SUN); A.ST.use(3); U['sm'], U['td'], U['tn'] = 3, 0, 1; LL = (A.centre(A.B_, .8) + [(p, c * .22) for p, c in L])[:8]; U['nl'] = len(LL); U['lp'] = [tuple(map(float, l[0])) for l in LL] + [(0, 0, 0)] * (8 - len(LL)); U['lc'] = [tuple(map(float, l[1])) for l in LL] + [(0, 0, 0)] * (8 - len(LL)); U['mask'], U['heat'], U['heaty'], U['hcol'], U['climb'], U['glow'], U['gcol'], U['metal'], U['tint'], U['flash'], U['glassy'], U['secs'], U['fade'] = 2, float(bl['heat']), 1e3, (1, 1, 1), float(bl['cl']), float(bl['gl']), tuple(GLD), .95, (.46,) * 3, 0., 0., t, 1.; Q.runes().use(2)
            for x in W.S:
                if x.part != 0: continue
                q = rnd(100 * x.part + x.j + 7); out = (x.c - W.pc[0]) * .28 + q.normal(0, 1, 3) * [1.4, 1.2, 1.4] / 1.38; m = bl['M'] @ trs(x.c + out * bl['gap']) @ trs([0, 0, 0], axis([.3, .2, 1], bl['gap'] * q.uniform(-.2, .2))) @ trs(-x.c)
                if sh: DEP['M'].write(m.T.astype('f4').tobytes()); x.dv.render()
                else: WP['M'].write(m.T.astype('f4').tobytes()); x.tex[0].use(0); x.tex[1].use(1); x.va.render()
        du.step(dt)
        if st and not any(abs(x - t) < dt / 2 for x in st): continue
        if f % 200 == 0: print(f, flush=True)
        F = dict(M=A.rest(t), light=lambda p: dict(gain=w, blue=1), lights=(A.centre(A.B_, 1.05 * w) + L)[:8], glo=glo, dust=du, solid=solid, fxm=[(m, M_, t_, li, c) for m, M_, t_, li, c in fxm], shake=shake); I = S.draw(F, t); fd = min(1, t / .3, (END - t) / .35); I = np.ascontiguousarray((I * max(fd, 0)).astype(np.uint8) if fd < 1 else I); head, C_ = SAY[kind]; i = max(j for j, c in enumerate(C_) if t >= c[0] or j == 0)
        I = label(I, C_[i][1], head, float(ss(C_[i][0], C_[i][0] + .3, t + .05)))
        if kind == 'temper': cv2.putText(I, f'{int(round(kl))} of 40', (54, 606), cv2.FONT_HERSHEY_DUPLEX, .7, (232, 200, 130) if not 3.7 < t < 4.6 else (240, 90, 70), 1, cv2.LINE_AA)
        if st: Image.fromarray(I).save(D / f'st_{kind}_{t:05.2f}.jpg', quality=90)
        else: pp.stdin.write(I.tobytes())
    if pp: pp.stdin.close(); pp.wait(); sound(kind, END, ev); print(kind, 'drawn')
if __name__ == '__main__': [run(x) for x in sys.argv[1:]]
