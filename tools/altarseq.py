"""(Noah, Dec 24, 00:09: "make the echo alter tranistions between aniamtions are as smooth and seamless as possible") the altar's whole life in one shot with no cut: found, cursed, freed - posed by
the same numbers and the same melting of one moment into the next as src/Shops.cpp (AltarPose, TickAltarNow), with its new sounds.
    python3 tools/altarseq.py      build/altaropt/sequence.mp4      (STILL=1.0,8.8 for frames only)"""
import math, os, subprocess, sys, wave
import numpy as np, cv2
from PIL import Image
import altaropts as A
from altaropts import ss, bump, trs, bolt, home, COLS, PA, HZ, G_, B_, GC, BC, FPS, WD, HT
KIND = {'found': 8.4, 'cursed': 10.6, 'freeing': 9.5, 'freed': 10.5}; OVER = {'cursed': 1.8, 'freeing': .9, 'freed': 2.4}
def smoother(u): u = np.clip(u, 0, 1); return u * u * u * (u * (u * 6 - 15) + 10)
Z = lambda: dict(s=np.zeros((7, 8)), base=0., blue=0., w=0., ww=26., wk=0., wb=0., sec=np.zeros(6), spin=0.)   # (a stone: x y z tilt tilt turn gain blue)
def lock(t, at, w): q = t - at; return math.exp(-max(0, q) / w) * float(ss(-.02, .03, q))
CT = 4.6; ARC = [(.45, 1), (1.20, 4), (1.95, 2)]; SG, SH = 2.75, 3.42      # (one round of the restless: three bolts, then the surge round the ring from SG, into the heart at SH, and out over the runes)
def cursed(t, hit):
    n = lambda k, q: math.sin(t * (9.3 + 1.3 * k) + q) * math.sin(t * (3.1 + .47 * k) + 2 * q); p = Z(); u = t % CT; q = u - SH if t > 1 else -9; ch = float(ss(SG - .5, SH, u)) * (q < 0)
    for k in range(7): a = (2.6 if k < 6 else 1.4) * (1 + 2.2 * hit[k] + 1.2 * ch); b = .05 * (1 + 2.4 * hit[k] + ch); p['s'][k] = n(k, 1) * a, n(k, 2) * a, n(k, 3) * a + (9 if k < 6 else 7) * hit[k] ** 2, b * n(k, 4), b * n(k, 5), 0, .66 + .34 * n(k, 7) + 2.3 * hit[k] + .5 * ch, 0
    p['base'] = .60 + .30 * n(0, 1) + .16 * n(2, 3) + .35 * ch + 1.0 * hit[6] ** 2; w = q * 300; p.update(w=w, ww=26., wk=1.7 * float(1 - ss(150, 215, w)) if q > 0 else 0, spin=26 + 120 * ch + 150 * math.exp(-max(0, q) / .5) * (q >= 0)); return p
def freed(t, hit=None):
    T = 3.6; u = max(0, t) % T; w = u * 118 - 20; p = Z()
    for k in range(7): at, wd = (.10, .34) if k == 6 else (1.95 + .05 * k, .42); f = bump(u - at, wd) + (bump(u - at + (-T if k == 6 else T), wd) if t > T or k < 6 else 0); p['s'][k, 2] = (5 if k == 6 else 11) * f; p['s'][k, 6:] = .46 + 1.25 * f, 1
    p.update(base=.42, blue=1., wb=1., w=w, ww=30., wk=1.45 * float(1 - ss(170, 215, w))); return p
TP = (3.55, 4.45, 3.85, 4.75, 4.15, 5.05); TH, RI, T1, BU = 5.75, 1.55, .55, 3.28; TS = [.55 + .36 * k for k in range(6)]
def pilz(k, t): q = np.clip((t - TP[k] - .03) / .26, 0, 1); return -270 * (1 - q) ** 3 + 8 * math.sin(math.pi * np.clip((t - TP[k] - .24) / .22, 0, 1))
def found(t, hit=None):
    p = Z(); up, g = float(ss(RI, RI + 1.7, t)), float(ss(TH - .02, TH + .3, t))
    for k in range(7):
        at = TP[k] if k < 6 else TH; q = t - at; f = float(np.clip(q / .55, 0, 1))
        if q < .02: p['s'][k, 2] = -900; continue
        p['s'][k, 2] = 70 * (1 - f) ** 2 * math.sin(f * math.pi) + min(0, pilz(k, t)) if k < 6 else 0; p['s'][k, 5] = math.radians(620 * math.exp(-q * 2.4)); p['s'][k, 6] = .95 + 2.6 * lock(t, at, .6)
    p['base'] = up * (.45 + .30 * g + 1.4 * lock(t, TH, .9)); p['sec'] = np.array([1.6 * lock(t, TP[k], .6) * up for k in range(6)]); p.update(w=(t - TH) * 330, ww=24., wk=1.2 * lock(t, TH, .5)); return p
R_ = np.random.default_rng(5)
def freeing(t, hit=None):
    p = Z(); q = t - BU; after = .95 + .22 * math.sin(q * 1.3) + 1.5 * math.exp(-max(0, q) / .8); st = [float(ss(TS[k] - .25, TS[k], t)) for k in range(6)]; hs = max(lock(t, x + .12, .25) for x in TS); tot = sum(st) / 6; rise = float(ss(-.12, 0, q)) if q < 0 else 0
    for k in range(6): p['s'][k, 2] = 7 * lock(t, TS[k], .5); g = .7 + st[k] + 1.6 * lock(t, TS[k], .3) if q < 0 else after; p['s'][k, 6:] = g + (2.45 - g) * rise if q < 0 else g, st[k]
    if q < 0: p['s'][6, :3] = R_.uniform(-1, 1, 3) * 1.8 * hs
    g = .9 + 1.6 * hs + .8 * tot if q < 0 else after * 1.25; p['s'][6, 6:] = g + (3 - g) * rise if q < 0 else g, float(ss(-.03, .08, q)); wv = max(0, q) * 330; b = float(ss(20, 170, wv)); pre = .95 - .5 * tot; p.update(blue=b, base=pre if q < 0 else pre * (1 - b) + after * b, wb=1., w=wv, ww=24., wk=2 * math.exp(-q * 1.6) if q > 0 else 0, spin=300 * float(ss(.3, 3, t) * (1 - ss(BU + .5, BU + 3.6, t)))); return p
def mix(a, b, k):
    o = Z(); o['s'] = a['s'] * (1 - k) + b['s'] * k; [o.__setitem__(x, a[x] * (1 - k) + b[x] * k) for x in ('base', 'blue', 'sec', 'spin')]; m, f = (b, k) if b['wk'] * k >= a['wk'] * (1 - k) else (a, 1 - k); o.update(w=m['w'], ww=m['ww'], wb=m['wb'], wk=m['wk'] * f); return o


RG = [float(x) for x in os.environ.get('RANGE', '').split(',') if x]      # (RANGE=7,20: only that stretch of it)
def main():
    S = A.Stage(); st = [float(x) for x in os.environ.get('STILL', '').split(',') if x]; out = A.W / 'seq_mute.mp4'; tot = sum(KIND.values()); dt = 1 / FPS; pp = None if st else subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{WD}x{HT}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '17', '-pix_fmt', 'yuv420p', str(out)], stdin=subprocess.PIPE)
    F = dict(found=found, cursed=cursed, freeing=freeing, freed=freed); names = list(KIND); starts = np.cumsum([0] + list(KIND.values())); du = A.Dust(3); rk = A.Rocks(); r = du.r; ang = np.radians(A.A0); hit = np.zeros(7); arcs = []; nxt, nj = 2.6, 0; au = []; now = 'found'; was = None; tw = 0.; bl = 1.; lab = ('Found', 'Cursed, at rest', 'Freed', 'Freed, at rest')
    au += [('altar_rise_3', 0., 1.), ('altar_freeing_3', starts[2], 1.)]
    for i in range(int(tot * FPS)):
        T = i * dt; j = min(3, int(np.searchsorted(starts, T + 1e-6, 'right')) - 1); t = T - starts[j]; k = names[j]
        if k != now: was, tw, now, bl = now, KIND[now], k, 0.
        tw += dt; bl = min(1., bl + dt / OVER.get(k, 1)); hit = np.maximum(0, hit - dt / .6); L, glo = [], []; hk = 0.
        if k == 'cursed' and t < KIND['cursed'] - .4:
            u0, u1 = t % CT, t % CT + dt; go = lambda x: u0 <= x < u1; f0 = int(t / CT)
            for m_, (x, n) in enumerate(ARC):
                if go(x): n = (n + 3 * f0) % 6; arcs.append([T, n, 6, nj]); au.append((f'altar_arc_{3 + nj % 2}', T, .55)); nj += 1; hit[n] = 1
            if go(SG): au.append(('altar_surge_1', T - .05, .85))
            for n in range(6):
                if go(SG + .10 * n): arcs.append([T, n, (n + 1) % 6, nj]); nj += 1; hit[n] = 1
            if go(SH - .06): arcs += [[T, n, 6, nj + n] for n in (5, 1, 3)]; nj += 6
            if go(SH): hit[:] = 1; H = home(6, T); A.burst(du, H, 200, 420, GC, (.35, 1.3)); A.ringspark(du, 60, 300, 400, 60, GC); A.ringdust(du, 205, 60, 200, 34, 44, .28); hk = .6
        if k == 'freed' and int(t / 3.6) != int((t - dt) / 3.6) or (k == 'freed' and t < dt): au.append(('altar_roll_1', T, .9))
        for a in arcs:
            q = T - a[0]; O_, D_ = (home(m_, T) + [0, 0, 0 if m_ < 6 else 20 - 30 * (a[3] % 2)] for m_ in a[1:3])
            if .07 <= q < .07 + dt: hit[a[2]] = 1; A.burst(du, D_, 34, 190, GC, (.25, .8), .8); A.burst(du, O_, 18, 140, GC, (.25, .7), .8)
            if q < .46: g = max(.1, min(1, q / .07)); f = (1 - q / .46) * (1. if int(q * 30) % 3 else .6); glo.append(bolt(O_, O_ + (D_ - O_) * g, a[3] * 100 + int(q * 22), .10, 6, 1.5, G_ * 1.3 + .06, 4, f)); L.append(((O_ + D_) / 2, G_ * 3.2 * f * g))
        P = F[k](t, hit); P = mix(F[was](tw, hit), P, smoother(bl)) if bl < 1 else P; ang = ang + np.radians(np.array(A.IDLE) + P['spin']) * dt; ms = {}
        for n in range(7): s = P['s'][n]; ms[n] = None if s[2] < -500 else trs(home(n, T) + s[:3], A.rx(s[3]) @ A.ry(s[4]) @ A.G.rotz(ang[n] + s[5]))
        pz = [pilz(n, t) if k == 'found' else 0 for n in range(6)]; plat = -52 * (1 - float(ss(RI, RI + 1.7, t))) if k == 'found' else 0; q = t - BU
        if k == 'found':                                     # (its strikes, ring and dust: altaropts dC)
            ev = [(T1, (0, 0, 0), 2.6)] + [(TP[n], (COLS[n][0], COLS[n][1], 8), 1.7) for n in range(6)] + [(TH, (0, 0, HZ), 3.)]
            for n, (t0, at, w) in enumerate(ev):
                u = t - t0; at = np.array(at, float)
                if 0 <= u < .34: f = (1 - u / .34) * (1. if int(u * 30) % 3 else .55); glo.append(bolt(at + [60 * math.sin(n * 2.1), 40 * math.cos(n * 1.7) + 60, 760], at, n * 50 + int(u * 22), .085, 6, w, G_ * 1.3 + .06, 6, f)); L.append((at + [0, 0, 70], G_ * 7 * f)); hk = max(hk, f)
                if 0 <= u < dt: A.burst(du, at + [0, 0, 6], 240 if n in (0, 7) else 120, 430, GC, (.3, 1.2)); du.puffs(at + r.normal(0, 14, (16, 3)) * [1, 1, .1], np.c_[r.normal(0, 90, (16, 2)), r.uniform(20, 160, 16)], r.uniform(.8, 1.8, 16), 40, (.27, .245, .22), .42); rk.throw(at + np.zeros((9, 3)), np.c_[r.normal(0, 130, (9, 2)), r.uniform(150, 380, 9)], r.uniform(3, 8, 9), r) if n < 7 else (A.ringspark(du, 60, 340, 440, 60, GC), A.ringdust(du, 205, 70, 230, 40, 46, .32))
            h = np.clip((t - T1 - .1) / 1.25, 0, 1)
            if 0 < h and t < RI + 1.9:
                g = float(1 - ss(RI + .8, RI + 1.9, t))
                for R, w in ((160, 1.9), (128, 1.3)): a = np.linspace(0, 6.2832 * h, max(3, int(150 * h))) - 1.57; Q = np.c_[np.cos(a) * R, np.sin(a) * R, np.full(len(a), 2.5)]; hd = np.exp(-(a[-1] - a) / .35); glo += [A.tube(Q, w * (1 + .9 * hd), G_[None] * ((1.25 + 2.2 * hd) * g)[:, None], 6), A.tube(Q, w * .35, np.ones((1, 3)) * ((.35 + 1.0 * hd) * g)[:, None], 5)]
                if h < 1: a = 6.2832 * h - 1.57; n = r.poisson(380 * dt); du.sparks(np.tile([math.cos(a) * 144, math.sin(a) * 144, 5], (n, 1)) + r.normal(0, 8, (n, 3)), np.c_[r.normal(0, 60, (n, 2)), r.uniform(50, 240, n)], .7, .8, GC, -200)
            if RI < t < RI + 1.6 and r.random() < dt * 60: A.ringdust(du, 212, 2, 60, 40, 30, .32)
        if k == 'freeing':
            H = home(6, T); glo += A.rC_beams(t, T, H, L, du, dt)
            if 0 <= q < dt: A.burst(du, H, 620, 640, BC, (.6, 2.4), 1.0, -60, 1.5); A.ringspark(du, 100, 460, 470, 60, BC, life=(.7, 1.6), size=.9); A.ringdust(du, 205, 80, 260, 44, 46, .30)
            if 0 <= q < .62: f = 1 - q / .62; glo.append(bolt(H + [0, 0, 60], (30, 120, 900), 900 + int(q * 24), .06, 6, 3.4, B_ * 1.2 + .1, 6, f)); L.append((H + [0, 0, 120], B_ * 6 * f))
            if q > .5: n = r.poisson(75 * dt * math.exp(-max(0, q - 2.) * .8)); a = r.uniform(0, 6.28, n); R = 330 * np.sqrt(r.random(n)); du.sparks(np.c_[np.cos(a) * R, np.sin(a) * R, np.full(n, 330.)], np.c_[r.normal(0, 10, (n, 2)), r.uniform(-90, -50, n)], 3.6, .7, BC, -4, .1)
        rk.step(dt); du.step(dt)
        if st and not any(abs(x - T) < dt / 2 for x in st) or RG and not RG[0] <= T < RG[1]: continue
        sec = [P['base'] + sum(P['sec'][n] * bump(((c - PA[n] / 6.2832 * 24 + 12) % 24) - 12, 2.4) for n in range(6)) for c in range(24)]; col = G_ * (1 - P['blue']) + B_ * P['blue']; L += A.centre(col, .75 * P['base'] + .25 * float(P['s'][6, 6])) if P['s'][6, 2] > -500 else A.centre(col, .8 * P['base'] + .2)
        def light(p):
            if p.grp == 'plat': return dict(gain=1., blue=P['blue'], mode=1, sec=sec if p.name == 'plate_large' else [P['base']] * 24, secb=[P['wb'] * bump(0, 1) * 0] * 24, wave=(P['w'], P['ww'], P['wk']))
            return dict(gain=0) if p.grp == 'pillar' else dict(gain=float(P['s'][p.idx, 6]), blue=float(P['s'][p.idx, 7]))
        a = -.56 + .62 * smoother(T / tot) + .10 * math.sin(T * .25); R = 690 - 80 * smoother((T - 6) / 5); S.cam((math.sin(a + .4) * R, -math.cos(a + .4) * R, 245), (0, 0, 124), 44); sh = .012 * hk + (.015 * math.exp(-max(0, q) * 4) * float(q >= 0) if k == 'freeing' else 0)
        I = S.draw(dict(M=lambda p: trs((0, 0, plat)) if p.grp == 'plat' else trs((0, 0, pz[p.idx])) if p.grp == 'pillar' else ms[p.idx], light=light, lights=L, glo=glo, rocks=rk.list(), dust=du, shake=sh), T); fd = min(1, (T - (RG[0] if RG else 0)) / .3, ((RG[1] if RG else tot) - T) / .5); I = np.ascontiguousarray((I * fd).astype(np.uint8) if fd < 1 else I); al = min(1, t / .5, (KIND[k] - t) / .5)
        if al > 0: cv2.putText(I, lab[j], (30, 46), cv2.FONT_HERSHEY_DUPLEX, .8, tuple(int(x * al) for x in (228, 232, 242)), 1, cv2.LINE_AA)
        if st: Image.fromarray(I).save(f'/tmp/seq_{T:.2f}.jpg', quality=92)
        else: pp.stdin.write(I.tobytes())
    if st: return
    pp.stdin.close(); pp.wait(); N = np.zeros(int(tot * 44100) + 1); rd = lambda n: np.frombuffer(wave.open(str(A.ROOT / f'assets/sound/v2/30_Dec24/{n}.wav')).readframes(10 ** 9), '<i2') / 32768.
    for n, t0, v in au: a = rd(n); k = int(t0 * 44100); a = a[: max(0, len(N) - k)]; N[k:k + len(a)] += a * v
    x = np.arange(len(N)) / 44100; c, f = rd('altar_cursed_loop_2'), rd('altar_freed_loop_2'); b = starts[2] + BU; N += np.resize(c, len(N)) * ss(6.9, 8.9, x) * (1 - ss(b, b + 1.6, x)) + np.resize(f, len(N)) * ss(b, b + 3, x); N *= ss(0, .1, x) * (1 - ss(tot - .8, tot, x)); N = np.tanh(N) * .95
    N = N[int(RG[0] * 44100): int(RG[1] * 44100)] if RG else N
    w = wave.open(str(A.W / 'seq.wav'), 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(44100); w.writeframes((N * 32767).astype('<i2').tobytes()); w.close(); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(out), '-i', str(A.W / 'seq.wav'), '-c:v', 'copy', '-c:a', 'aac', '-b:a', '224k', '-shortest', '-movflags', '+faststart', str(A.W / 'sequence.mp4')], check=True); print('done')


if __name__ == '__main__': main()
