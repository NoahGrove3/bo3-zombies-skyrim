"""(Noah, Dec 23, 18:46: "Instead of BO3 having like you drinking a bottle, when a player buys a perk, they should have the perk rune in their hand and then crush it in their hand and then
magic coming from the hand and into the player, like absorbing a dragon's soul") the preview: your own hand in your own armour, the game's skeleton and the game's models, before the altar.
    python3 tools/perkcrush.py      build/perkcrush/perk_crush.mp4     (STILL=1.0,2.1 frames only)"""
import json, math, os, pathlib, subprocess, sys, wave
import numpy as np, cv2, moderngl
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT / 'tools'))
import altaropts as A
from altaropts import ss, bump, trs, tube, Dust, tx, FPS, WD, HT, BLACK
from bodypose import mat, axis, between, kids
W = ROOT / 'build/perkcrush'; TA = ROOT / 'assets/fx/Textures/CurseOfAlduin/armour'
class Rig:
    def __init__(s, skel, parts):
        k = json.load(open(skel))['nodes']; s.G0 = {n: mat(q['g']) for n, q in k.items()}; s.p = {n: q['p'] for n, q in k.items()}; s.k = {}; s.S = []
        for f, d, n in parts:
            for h in json.load(open(f))['shapes']:
                v = np.array(h['v'], float); w = np.zeros((len(v), len(h['bones'])))
                for b, q in enumerate(h['bones']):
                    if q['w']: a = np.array(q['w']); w[a[:, 0].astype(int), b] = a[:, 1]
                _, inv = np.unique(np.round(v, 2), axis=0, return_inverse=True); s.S.append((h['name'], v, np.array(h['uv'], float), np.array(h['t']), [q['n'] for q in h['bones']], [mat(q['m']) for q in h['bones']], w / np.maximum(w.sum(1, keepdims=True), 1e-6), inv.ravel(), d, n))
    def start(s): s.G = {n: m.copy() for n, m in s.G0.items()}
    def at(s, n): return s.G[n][:3, 3].copy()
    def turn(s, n, R):
        if n not in s.k: s.k[n] = [q for q in kids(s.p, n) if q in s.G]
        o = s.at(n); T = np.eye(4); T[:3, :3] = R; T[:3, 3] = o - R @ o
        for q in s.k[n]: s.G[q] = T @ s.G[q]
    def reach(s, sd, at, fing, palm, bend=(.55, -.35, -1.)):
        """the wrist to a place (two bones), the fingers pointing one way, the palm facing another"""
        up, lo, hd = f'NPC {sd} UpperArm [{sd}Uar]', f'NPC {sd} Forearm [{sd}Lar]', f'NPC {sd} Hand [{sd}Hnd]'; at = np.asarray(at, float); a, e, h = s.at(up), s.at(lo), s.at(hd); l1, l2 = np.linalg.norm(e - a), np.linalg.norm(h - e); d = at - a; L = min(np.linalg.norm(d), (l1 + l2) * .995); d /= np.linalg.norm(d); x = (l1 * l1 - l2 * l2 + L * L) / (2 * L); y = math.sqrt(max(0, l1 * l1 - x * x)); b = np.array(bend) * [1 if sd == 'R' else -1, 1, 1]; b -= d * (b @ d); b /= np.linalg.norm(b); el = a + d * x + b * y
        s.turn(up, between(e - a, el - a)); e, h = s.at(lo), s.at(hd); s.turn(lo, between(h - e, a + d * L - e))
        F = lambda q, j=0: s.at(f'NPC {sd} Finger{q}{j} [{sd}F{q}{j}]')
        def frame(): h = s.at(hd); f = (F(2) + F(3)) / 2 - h; f /= np.linalg.norm(f); ac = F(1) - F(4); n = np.cross(f, ac) * (1 if sd == 'L' else -1); n /= np.linalg.norm(n); return np.c_[f, n, np.cross(f, n)]
        f = np.asarray(fing, float); f /= np.linalg.norm(f); n = np.asarray(palm, float); n -= f * (n @ f); n /= np.linalg.norm(n); s.turn(hd, np.c_[f, n, np.cross(f, n)] @ frame().T)
    def curl(s, sd, k, thumb, spread=0.):
        F = lambda q, j=0: s.at(f'NPC {sd} Finger{q}{j} [{sd}F{q}{j}]'); w = F(1) - F(4); w /= np.linalg.norm(w); g = -1 if sd == 'R' else 1; h = s.at(f'NPC {sd} Hand [{sd}Hnd]'); f = (F(2) + F(3)) / 2 - h; pn = np.cross(f, w) * (1 if sd == 'L' else -1); pn /= np.linalg.norm(pn)
        for q in range(1, 5):
            if spread: s.turn(f'NPC {sd} Finger{q}0 [{sd}F{q}0]', axis(pn, math.radians(spread * (2.5 - q) * (1 if sd == 'R' else -1))))
            for j in range(3): s.turn(f'NPC {sd} Finger{q}{j} [{sd}F{q}{j}]', axis(w, math.radians(k * (66, 74, 48)[j] * (1 + .05 * (q - 2)) * -g)))
        for j in range(3): n = f'NPC {sd} Finger0{j} [{sd}F0{j}]'; s.turn(n, axis(f, math.radians(thumb * (22, 14, 8)[j] * g)) @ axis(pn, math.radians(thumb * (16, 26, 34)[j] * -g)))
    def pieces(s, M):
        o = []
        for name, v, uv, t, bn, B, w, inv, d, n in s.S:
            H = np.c_[v, np.ones(len(v))]; V = np.zeros((len(v), 3))
            for b, nm in enumerate(bn):
                if w[:, b].any(): V += w[:, b:b + 1] * (H @ (s.G.get(nm, np.eye(4)) @ B[b]).T)[:, :3]
            V = V @ M[:3, :3].T + M[:3, 3]; fn = np.cross(V[t[:, 1]] - V[t[:, 0]], V[t[:, 2]] - V[t[:, 0]]); Q = np.zeros((inv.max() + 1, 3)); [np.add.at(Q, inv[t[:, i]], fn) for i in range(3)]; N = Q[inv]; N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9; I = t.reshape(-1); q = Dyn(); q.va, q.dv = A.vao(V[I], uv[I], N[I]); q.d, q.n = d, n; o.append(q)
        return o
class Dyn: g = BLACK; rough = .10; grp = 'dyn'; idx = 0; lv = 0; name = 'dyn'
def tex(c, k): return tx(TA / c / f'{k}_d.dds'), tx(TA / c / f'{k}_n.dds')
def stone(col):
    for name, mt, p, u, n in A.read(A.W / 'runestone1.obj'): b = mt[:-6]; g = A.T / f'{b}_g.dds'; q = A.Piece(name, p, np.c_[u[:, 0], 1 - u[:, 1]], n, tx(A.T / f'{b}_d.dds'), tx(A.T / f'{b}_n.dds'), tx(g) if g.exists() else BLACK, 'rune', 9); yield q
def strand_list():
    """the threads leaving the hand: when, how long to cross, which path, how it is turned, how wide (the game's own list: src/PerkCrush)"""
    r = np.random.default_rng(6); return [(.06 + 1.95 * (j / 26) ** .9 + r.uniform(0, .05), r.uniform(.72, 1.0), j % 5, r.uniform(0, 6.28), r.uniform(.55, 1.15), r.uniform(.55, 1.)) for j in range(26)]
SL = strand_list()
def streams(q, src, dst, col, wide):
    o = []; d = dst - src; L = np.linalg.norm(d); R = A.G.facing(d)
    for t0, dur, v, roll, w, g in SL:
        u = (q - t0) / dur
        if not 0 < u < 1: continue
        e = u * u * (3 - 2 * u) * .35 + u ** 1.25 * .65; c, s_ = math.cos(roll + .5 * q), math.sin(roll + .5 * q); M = np.eye(4); M[:3, :3] = R @ np.array([[c, 0, s_], [0, 1, 0], [-s_, 0, c]]) @ np.diag([wide * w, L / 100, wide * w]); of = wide * 3.6 * np.array([math.cos(roll * 3), .5 * math.sin(roll * 5), .4 * math.sin(roll * 3)]); M[:3, 1] -= of / 100; M[:3, 3] = src + of; o.append((strand(v), M, .5 - e, g * min(1, u / .12, (1 - u) / .10), col))
    return o
def strand(v):
    if v not in strand.c: strand.c[v] = A.G.Model(f'soul_strand{v}')
    return strand.c[v]
strand.c = {}
def kit(n): return json.loads((ROOT / f'build/voidlook/{n}_psys.json').read_text())
RED = np.array([1., .10, .07]); GOLD = np.array([1., .62, .14])
C_ = 1.95                                                      # (the crush)
def hand(t):
    up = float(ss(0, .75, t)); dn = float(ss(4.15, 4.8, t)); cl = float(ss(1.45, C_ - .04, t) * (1 - ss(C_ + .35, C_ + 1.15, t))); return up, dn, cl, bump(t - C_, .05)
def rune_frame(t, col, palm, up): h = 5.6 * (1 - float(ss(1.35, C_ - .08, t))) + 1.7; a = t * 1.5 + .5; return trs(palm + up * h + [0, 0, .35 * math.sin(t * 2.3) * float(t < 1.3)], A.G.rotz(a) @ A.rx(.12 * math.sin(t * 1.7)), .135 * float(ss(.12, .5, t)) + 1e-4)
EYE = np.array([0., 0, 9e3])
def shot(S, rig, rune, t, dt, du, rk, col, first):
    A.G_[:] = col; up, dn, cl, hit = hand(t); r = du.r; k = min(1, up) * (1 - dn); sway = np.array([math.sin(t * 1.1) * .25, 0, math.sin(t * 1.7) * .22]); rig.start(); jolt = r.normal(0, 1, 3) * (.30 * float(ss(1.55, C_, t) * (t < C_)) + .5 * hit)
    if first: base = trs((0, 0, 0)); rig.reach('R', np.array([8.5, 17.5 + 1.5 * k, 91 + 13.5 * k]) + sway + jolt * .5, (-.42, .90, .20), (-.10, -.32, 1.), (.7, -.2, -1)); rig.curl('R', .13 + .87 * cl, .15 + .95 * cl, 4 * (1 - cl))
    else: rig.reach('R', np.array([10., 21., 70 + 25 * k]) + sway + jolt * .5, (-.45, .85, .20), (-.1, -.25, 1.)); rig.curl('R', .13 + .87 * cl, .15 + .95 * cl, 4 * (1 - cl)); rig.curl('L', .35, .3)
    M = S.PM; F = lambda q, j: rig.at(f'NPC R Finger{q}{j} [RF{q}{j}]'); hd = rig.at('NPC R Hand [RHnd]'); mid = (F(2, 0) + F(3, 0)) / 2; ac = F(1, 0) - F(4, 0); fd = mid - hd; pn = np.cross(fd, ac) * -1; pn /= np.linalg.norm(pn); W3 = lambda p: M[:3, :3] @ p + M[:3, 3]; palm = W3(hd + fd * .78 + pn * 1.6); pu = M[:3, :3] @ pn; q = t - C_
    dyn = rig.pieces(M); S.P = S.base + dyn + (rune if t < C_ else []); RM = rune_frame(t, col, palm, pu); ch = float(ss(.4, C_, t)); L = []
    if t < C_: L.append((palm + pu * 5, col * (.03 + .09 * ch) * .5)); n = r.poisson(26 * float(ss(.3, .8, t)) * dt * 1.); du.sparks(palm + pu * 5 + r.normal(0, 2.2, (n, 3)), r.normal(0, 2.5, (n, 3)) + pu * 5, .8, .10, col * 1.6 + .1, 0, .5)
    if 0 <= q < dt:
        n = 26; v = r.normal(0, 1, (n, 3)) * 17 + pu * 13; rk.throw(palm + r.normal(0, 1, (n, 3)), v, np.r_[r.uniform(.5, 1.15, 8), r.uniform(.12, .45, n - 8)], r); du.puffs(palm + r.normal(0, .8, (10, 3)), r.normal(0, 6, (10, 3)), r.uniform(.6, 1.3, 10), 3.0, (.20, .18, .17), .24)
    if q >= 0: PA = S.pt; Mb = trs(palm, A.G.facing(pu)); Mb[:3, :3] = np.c_[Mb[:3, 0], -Mb[:3, 2], Mb[:3, 1]]; PA.emit([dict(k, tint=list(col * .8 + .2)) for k in kit('soul_burst')], Mb, q, dt)
    for o in rk.o: o[1][2] += 560 * dt                     # (small bits: they fall as small bits do)
    rk.step(dt); glo = []; fxm = []
    if q > -.45:
        f = float(ss(-.45, 0, q) * (1 - ss(.45, 1.6, q)))
        for j in range(4):                                  # (light welling out between the fingers, soft, in fine threads)
            if j == 3: a_, b_ = W3((F(1, 1) + F(1, 2)) / 2), W3((F(0, 2)))
            else: a_, b_ = W3((F(1 + j, 1) + F(2 + j, 1)) / 2), W3((F(1 + j, 2) + F(2 + j, 2)) / 2)
            c = (a_ + b_) / 2; out = c - palm; out /= np.linalg.norm(out) + 1e-6
            for z in range(3): R = A.G.facing(out + .35 * np.array([math.sin(z * 2.1 + j), math.cos(z * 1.7 + j), math.sin(z * 3.3)])); Q = np.eye(4); Q[:3, :3] = R @ np.diag([.13, .040 + .014 * z + .03 * hit, .13]); Q[:3, 3] = palm + out * 1.5; fxm.append((strand((j + z) % 5), Q, .5 - ((t * (.75 + .1 * z) + .37 * z + .21 * j) % 1.), .30 * f * (.75 + .25 * math.sin(t * 27 + j * 2 + z)), col))
        L.append((palm + pu * 2.5, col * (.20 * f + 1.0 * hit)))
    if q > .02:
        eye = np.array(S.eye); EYE[:] = eye; dst = eye + S.back if first else W3(rig.at('NPC Spine2 [Spn2]')) + M[:3, :3] @ np.array([0, 7.5, 2.]); src = palm + pu * 1.0
        fxm += streams(q, src, dst, col * .8, .36 if first else .80)
        Mc = trs(src, A.G.facing(dst - src), 1.); S.pt.emit([dict(k, tint=list(col * .8 + .2), speed=(np.linalg.norm(dst - src) / .62, k['speed'][1])) for k in kit('soul_carry')], Mc, q, dt)
        for z in range(3):                                  # (what it leaves in you: light running up the arm, once, twice, a third time)
            u = (q - .45 - .62 * z) / .55
            if 0 < u < 1: e = W3(rig.at('NPC R Hand [RHnd]') * (1 - u) + rig.at('NPC R Forearm [RLar]') * u); L.append((e + pu * 3.5, col * .20 * math.sin(math.pi * u)))
        so = float(ss(.7, 1.4, q) * (1 - ss(2.2, 3.0, q))); L.append((dst + (M[:3, :3] @ np.array([0, 14., 6.]) if not first else np.array(S.fw) * 26), col * (.55 if not first else .30) * so))
    br = 1.0 + .22 * math.sin(t * 1.3); im = None if S.skip else S.draw(dict(M=lambda p: RM if p.grp == 'rune' else S.AM @ S.rest(p) if p.grp != 'dyn' else np.eye(4), light=lambda p: dict(gain=.7 + 2.0 * ch, blue=0) if p.grp == 'rune' else dict(gain=br, blue=1) if p.grp != 'dyn' else {}, lights=L, dust=du, glo=glo, fxm=fxm, parts=S.pt, rocks=rk.list(), shake=.004 * hit * (1 if first else .4)), t); return im
def snd(dur):
    T = np.zeros(int(dur * 44100) + 1)
    def put(a, at, v, fi=0., fo=0.):
        a = np.array(a, float) * v; k = int(at * 44100); a = a[:max(0, len(T) - k)]
        if fi: q = min(len(a), int(fi * 44100)); a[:q] *= np.linspace(0, 1, q)
        if fo: q = min(len(a), int(fo * 44100)); a[len(a) - q:] *= np.linspace(1, 0, q)
        T[k:k + len(a)] += a
    put(A.load('freed_a')[: int(dur * 44100)], 0, .22, .4, .8)
    t = np.arange(int(1.6 * 44100)) / 44100; put(sum(np.sin(2 * np.pi * f * t * (1 + .10 * t)) / (i + 1) for i, f in enumerate((146, 220, 293, 441))) * (t / 1.6) ** 2, .35, .10, .3, .02)
    r = np.random.default_rng(4); [put(A.stonehit(40 + i, .28)[:9000], C_ - .30 + .07 * i + r.uniform(0, .03), .16 + .05 * i) for i in range(4)]; put(A.stonehit(9, 1.2), C_, .55); put(A.load('arcane_impact_2'), C_, .55, 0, .3)
    n = int(2.9 * 44100); x = np.arange(n) / 44100; w = r.normal(0, 1, n); f = np.fft.rfft(w); q = np.fft.rfftfreq(n, 1 / 44100); lo, hi = (np.fft.irfft(f * np.exp(-((q - c) / b) ** 2), n) for c, b in ((260, 170), (900, 420))); lo /= np.abs(lo).max(); hi /= np.abs(hi).max(); e = np.sin(np.pi * np.clip(x / 2.9, 0, 1)) ** 1.1; put((lo * 1.0 + hi * .5 * (.6 + .4 * np.sin(x * 9))) * e, C_ + .05, .60); put(sum(np.sin(2 * np.pi * f_ * x + 2 * np.sin(x * 5 + f_)) for f_ in (98, 147, 196)) / 3 * e, C_ + .1, .20); return T
def main():
    st = [float(x) for x in os.environ.get('STILL', '').split(',') if x]; S = A.Stage(); S.base = [p for p in S.P]; S.rest = A.rest(3.0); rune = list(stone(RED)); D = 'doomcaller'; g1 = Rig(W / 'skel.json', [(W / f'{D}_gauntlets.json', *tex(D, 'gauntlets')), (W / f'{D}_cuirass.json', *tex(D, 'sleeve1p'))]); g3 = Rig('/home/claude/pvbody/skeleton.json', [(W / f'{D}3_{m}.json', *tex(D, t)) for m, t in (('gauntlets', 'gauntlets'), ('cuirass', 'cuirass'), ('boots', 'boots'))]); DUR = 5.4
    out = W / 'mute.mp4'; pp = None if st else subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{WD}x{HT}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '17', '-pix_fmt', 'yuv420p', str(out)], stdin=subprocess.PIPE); dt = 1 / FPS
    for v, first in enumerate((True, False)):
        du, rk = Dust(3), A.Rocks(); S.pt = A.G.Parts(5); col = RED if first else GOLD
        for i in range(int(DUR * FPS)):
            t = i * dt; S.AM = trs((60, 330, 0)) if first else trs((-130, -330, 0)); S.PM = np.eye(4)
            if first: S.cam((0, .5, 120.5 - 2), (.8, 40, 106.5), 62, 1.2); S.fw = (0, 1, 0); S.back = np.array([0, -12., -15.])
            else: a = .62 + .10 * t; S.cam((math.sin(a) * 150, math.cos(a) * 150, 112), (0, 6, 88), 40, 4.)
            if st and t > max(st) + dt: break
            want = not st or any(abs(x - t) < dt / 2 for x in st); S.skip = not want; I = shot(S, g1 if first else g3, rune, t, dt, du, rk, col, first) if want or st else None; du.step(dt); S.pt.step(dt)
            if not want: continue
            if first:
                q = t - C_; vg = .55 * max((bump(q - x, .20) * k for x, k in ((.95, .5), (1.5, .7), (2.15, 1.))), default=0); yy, xx = np.mgrid[-1:1:HT * 1j, -1:1:WD * 1j]; e = np.clip((xx ** 2 * .8 + yy ** 2 * .9) - .55, 0, 1)[..., None] * vg if vg > .01 else 0; I = np.clip(I + e * np.array(col)[None, None] * 150, 0, 255).astype(np.uint8) if vg > .01 else I
            I = np.ascontiguousarray(I); fd = min(1, t / .2, (DUR - t) / .3); I = (I * fd).astype(np.uint8) if fd < 1 else I; cv2.putText(I, 'Buying a perk', (30, 46), cv2.FONT_HERSHEY_DUPLEX, .8, (228, 232, 242), 1, cv2.LINE_AA); cv2.putText(I, 'your view' if first else 'from outside', (30, 70), cv2.FONT_HERSHEY_SIMPLEX, .5, (160, 168, 186), 1, cv2.LINE_AA)
            if st: cv2.imwrite(f'/tmp/pk_{v}_{t:.2f}.jpg', I[..., ::-1])
            else: pp.stdin.write(I.tobytes())
    if st: return
    pp.stdin.close(); pp.wait(); b = np.frombuffer(wave.open(str(ROOT / 'assets/sound/v2/30_Dec24/perk_crush_1.wav')).readframes(10 ** 9), '<i2') / 32768.; b = np.resize(b[:int(DUR * 44100)], int(DUR * 44100)) * np.minimum(1, np.arange(int(DUR * 44100))[::-1] / 13000); a = np.concatenate([b, b])
    with wave.open(str(W / 's.wav'), 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(44100); w.writeframes((a * 32767).astype('<i2').tobytes())
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(out), '-i', str(W / 's.wav'), '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', str(W / 'perk_crush.mp4')], check=True); print('done')
if __name__ == '__main__': main()
