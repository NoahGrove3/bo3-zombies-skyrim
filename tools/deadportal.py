"""deadportal.py - how the night's dead arrive (Noah, Dec 22, 19:30, his pick B: "Cursed portal" - a ragged tear of green energy opens in the air, they stumble out of it, it snaps shut;
bosses and elites red and bigger), in place of the beams. Every piece a body with depth: a throat of black going back into nothing, green fire crawling out along its walls; its mouth
torn open like hide, the charred strips curled back and lit from inside; lightning off its lips; the curse's fog spilling to the ground.

    fx/portal_<g|r>.nif          the tear itself, mouth toward +y, its foot at the origin
    fx/portal_open_<g|r>.nif     the crack it opens from; portal_snap_<g|r>.nif the line and splinters it shuts in; portal_ground_<g|r>.nif the scorched, split earth under it
    fx/portal_fog_<g|r>.nif, portal_burst_<g|r>.nif, portal_dust.nif   particles
    python3 tools/deadportal.py make | preview"""
import sys, numpy as np
import voidlook as V
from voidlook import ribbon, tube, star, core, fx, psys, graft, sysd, f2, WHITE, WISP, FIL, ARCT, ROCK, K, S, T, MESH, WORK
COL = dict(g=((.16, 1., .30), (.03, .52, .13), (.72, 1., .74)), r=((1., .16, .07), (.60, .04, .02), (1., .72, .58)))
ZC, HH, HW, DEEP = 74., 84., 37., 58.
def mouth(n=64, seed=9):
    """the torn mouth: a crooked almond, every tooth of it its own -> points round it [n, 3], outward normals, how far along"""
    r = np.random.default_rng(seed); a = np.linspace(0, 2 * np.pi, n, endpoint=False); c, s = np.cos(a), np.sin(a); x = HW * np.sign(c) * np.abs(c) ** 1.12 * (1 - .28 * np.abs(s) ** 3); z = HH * np.sign(s) * np.abs(s) ** .92
    j = 1 + np.where(np.arange(n) % 3 == 0, r.uniform(.05, .20, n), r.uniform(-.13, .03, n)); lean = 7 * np.sin(z / HH * 2.2 + .5); P = np.c_[x * j + lean, r.normal(0, 1.6, n), ZC + z * (1 + (j - 1) * .35)]; P[:, 2] = np.maximum(P[:, 2], 1.5)
    d = np.roll(P, -1, 0) - np.roll(P, 1, 0); N = np.c_[d[:, 2], d[:, 0] * 0, -d[:, 0]]; N /= np.linalg.norm(N, axis=1, keepdims=True); N *= np.sign((N * (P - P.mean(0))).sum(1, keepdims=True)); return P, N, a
def tear(k):
    A, D, H = COL[k]; P, N, a = mouth(); n = len(P); C = P.mean(0); L = []; rr = np.random.default_rng(3); cl = lambda i: i % n
    # the throat: seven rings of the same torn mouth going back and closing, solid; the light of the lip dying down it into black
    M = 9; dep = lambda q: DEEP * q ** .8; ringp = lambda q: C + (P - C) * (1 - .62 * q ** 1.35) + np.array([5 * np.sin(q * 5), -dep(q), 4 * np.sin(q * 3)])
    L.append(f'shape Throat tex={ROCK} color=1,1,1,1 scale=1.0 blend=opaque')
    for m in range(M):
        q = m / (M - 1); R = ringp(q); g = np.array(D) * .34 * (1 - q) ** 3.2 + .003
        for i in range(n + 1): L.append('v %.3f %.3f %.3f %.4f %.4f %.4f %.4f %.4f 1' % (*R[cl(i)], i / n * 5, q * 1.1, *g))
    for m in range(M - 1):
        for i in range(n): b = m * (n + 1) + i; L += [f't {b} {b + n + 1} {b + n + 2}', f't {b} {b + n + 2} {b + 1}']
    R = ringp(1.); L.append(f'shape Throat_end tex={WHITE} color=.002,.004,.003,1 scale=1.0 blend=opaque'); c0 = R.mean(0)
    for i in range(n): L += ['v %.3f %.3f %.3f .5 .5 1 1 1 1' % tuple(p) for p in (c0, R[i], R[cl(i + 1)])] + [f't {3 * i} {3 * i + 1} {3 * i + 2}']
    # fire crawling up out of it along the walls: long round tongues, brightest at the mouth, wound a little as they come
    L.append(f'shape Crawl tex={FIL} color={f2(A)},1 scale=1.25 blend=add vscroll=-0.7 falloff=1')
    for j in range(22):
        i0 = rr.integers(n); t = np.linspace(0, 1, 16); tw = rr.uniform(-7, 7); Q = []
        for q in t: f = i0 + tw * q; i = int(np.floor(f)); w = f - i; R = ringp(q * .92); p = R[cl(i)] * (1 - w) + R[cl(i + 1)] * w; Q.append(C * [1, 0, 1] + (p - C * [1, 0, 1]) * [.93, 1, .95])
        tube(L, np.array(Q), rr.uniform(3.2, 6.5) * (1 - .55 * t), np.clip(t * 9, 0, 1) * (1 - t) ** 1.1, lambda i_, q, u=rr.random(): (u + .4 * q, t[i_] * 1.2), 8, .3, j)
    L.append(f'shape Depth_fog tex={WISP} color={f2(D)},1 scale=1.1 blend=add vscroll=-1.3 uscroll=6 falloff=1')
    for j in range(5): t = np.linspace(0, 1, 14); aa = j * 1.257 + t * 2.4; rd = .52 * (1 - .5 * t); tube(L, np.c_[C[0] + HW * rd * np.cos(aa), -4 - DEEP * .8 * t, ZC + HH * rd * np.sin(aa)], 13 * (1 - .4 * t), np.clip(t * 5, 0, 1) * (1 - t) ** .8 * .8, lambda i_, q, u=rr.random(): (u + .8 * q, t[i_] * 1.1), 10, .5, j)
    # its hide: strips of the torn air itself, charred, curled out and back from the lip - lit from inside the wound
    L.append(f'shape Hide tex={ROCK} color=1,1,1,1 scale=1.0 blend=opaque'); b = 0; tips = []
    for i in range(0, n, 2):
        ln = rr.uniform(9, 27) * (.55 if P[i][2] < 14 else 1); w0 = rr.uniform(3.4, 6.2); o = N[i]; sd = np.cross(o, [0, 1., 0]); cu = rr.uniform(.9, 2.3); tw = rr.uniform(-.5, .5); m = 8; Q = []
        for u in np.linspace(0, 1, m): an = cu * u; q = P[i] + o * ln * np.sin(an) / cu * 1.25 + np.array([0, 1., 0]) * ln * (1 - np.cos(an)) / cu * 1.3 + sd * tw * ln * u * u; q[2] = max(q[2], .8); Q.append(q)
        Q = np.array(Q); g = np.gradient(Q, axis=0); g /= np.linalg.norm(g, axis=1, keepdims=True); nn = np.cross(sd, g); tips.append((Q, i))
        for (th, inner) in ((.0, 1), (-1.3, 0)):
            for u in range(m):
                f = u / (m - 1); w = w0 * (1 - f) ** .75 + .12; lit = np.array(A) * (.75 * (1 - f) ** 2.2 if inner else .05) + .018
                for e in (-1, 1): L.append('v %.3f %.3f %.3f %.4f %.4f %.4f %.4f %.4f 1' % (*(Q[u] + sd * e * w + nn[u] * th), e * w / 40 + i * .13, f * ln / 40, *np.clip(lit, 0, 1)))
            for u in range(m - 1): q = b + 2 * u; L += [f't {q} {q + 1} {q + 3}', f't {q} {q + 3} {q + 2}']
            b += 2 * m
    # the lip: a hard bright line all round, and short licks of cursed fire along it and off the ends of the strips
    lp = np.r_[P, P[:2]]; L.append(f'shape Lip tex={WHITE} color={f2(A)},1 scale=1.5 blend=add falloff=1'); tube(L, lp, .65 + .35 * np.sin(np.arange(n + 2) * 1.9), np.ones(n + 2), lambda i_, q: (.5, .5), 6)
    L.append(f'shape Lick tex={FIL} color={f2(A)},1 scale=1.25 blend=add vscroll=0.62 falloff=1')
    for j in range(74):
        i = rr.integers(n); f = rr.random(); p = P[i] * (1 - f) + P[cl(i + 1)] * f; o = N[i]; ln = rr.uniform(9, 26); t = np.linspace(0, 1, 8); s_ = rr.uniform(0, 6.28); Q = p + (o * ln * .5 + [0, rr.uniform(-1, 5), 0]) * t[:, None] ** .8 + np.array([0, 0, ln * .8]) * (t ** 1.5)[:, None] + np.c_[np.sin(t * 3 + s_) - np.sin(s_), np.cos(t * 2.5 + s_) - np.cos(s_), t * 0] * ln * .12
        tube(L, Q, rr.uniform(1.9, 3.6) * (1 - t) ** .75 * (.55 + 3.4 * t * (1 - t)) + .08, (1 - t) ** .7, lambda i_, q, u=rr.random(): (u + .3 * q, t[i_] * ln / 55), 7)
    # lightning: round the lip, and down into the earth
    for j in range(7):
        i = rr.integers(n); p = P[i]; e = P[cl(i + rr.integers(9, 22))] + rr.normal(0, 4, 3) if j < 4 else np.array([p[0] + rr.uniform(-60, 60), rr.uniform(10, 60), 1.5]); t = np.linspace(0, 1, 16); mid = (N[i] * 26 + [0, 8, 0]) if j < 4 else rr.normal(0, 12, 3); Q = p + (e - p) * t[:, None] + np.sin(np.pi * t)[:, None] * mid; g = np.gradient(Q, axis=0); ln = np.linalg.norm(g, axis=1).sum()
        L.append(f'shape Arc{j} tex={ARCT} color={f2(H)},1 scale=2.3 blend=add vscroll=0.41 pulse={rr.uniform(.17, .53):.3f},0.0,1.5')
        for q, v in enumerate(([0, 1., 0], [.6, .1, .8])): sd = np.cross(g, v); ribbon(L, Q, sd / (np.linalg.norm(sd, axis=1, keepdims=True) + 1e-6), np.full(16, 9.), np.clip(t * 9, 0, 1) * np.clip((1 - t) * 9, 0, 1), lambda i_, w: ((j + 4 * q) % 8 / 8 + w / 8, t[i_] * ln / 190), pw=.5)
    fx(f'portal_{k}', L)
def rest(k):
    A, D, H = COL[k]; r = np.random.default_rng(11); P, N, _ = mouth()
    L = [f'shape Crack tex={ARCT} color={f2(H)},1 scale=3.4 blend=add']; t = np.linspace(0, 1, 24)
    for j in range(5):
        Q = np.c_[7 * np.sin(t * 7 + j) * np.sin(np.pi * t) + r.normal(0, 3) * np.sin(np.pi * t), r.normal(0, 3) * np.sin(np.pi * t), 2 + 158 * t]
        for q, sd in enumerate(([1., 0, 0], [0, 1., 0])): ribbon(L, Q, np.tile(sd, (24, 1)), np.full(24, 11.), np.sin(np.pi * t) ** .5, lambda i_, w: ((j + 3 * q) % 8 / 8 + w / 8, t[i_] * .9 + j * .2), pw=.5)
    for sg in range(12): v = np.array([r.choice([-1, 1]) * r.uniform(.5, 1), r.uniform(-.3, .8), r.uniform(-.6, .8)]); v /= np.linalg.norm(v); ln = r.uniform(24, 70); p = np.array([0, 0, r.uniform(20, 140)]); u = np.linspace(0, 1, 12); Q = p + v * ln * u[:, None] + np.sin(np.pi * u)[:, None] * r.normal(0, 7, 3); sd = np.cross(v, r.normal(0, 1, 3)); sd /= np.linalg.norm(sd); ribbon(L, Q, np.tile(sd, (12, 1)), 6 * (1 - .5 * u), np.clip(u * 9, 0, 1) * (1 - u) ** .7, lambda i_, w: ((sg % 8 + w) / 8, u[i_] * ln / 170), pw=.5)
    fx(f'portal_open_{k}', L)
    L = [f'shape Line tex={WHITE} color={f2(H)},1 scale=2.2 blend=add falloff=1']; Q = np.c_[5 * np.sin(t * 6) * np.sin(np.pi * t), t * 0, 2 + 158 * t]; tube(L, Q, 2.0 * np.sin(np.pi * t) ** .8 + .05, np.sin(np.pi * t) ** .4, lambda i_, q: (.5, .5), 7)
    L.append(f'shape Splinters tex={FIL} color={f2(A)},1 scale=2.6 blend=add falloff=1')
    for j in range(46): i = r.integers(len(P)); v = N[i] + r.normal(0, .45, 3); v /= np.linalg.norm(v); c = P[i] + v * r.uniform(4, 44); ln = r.uniform(7, 20); u = np.linspace(-1, 1, 7); tube(L, c + v * ln * u[:, None], r.uniform(.7, 1.8) * (1 - np.abs(u)) + .05, 1 - u ** 2, lambda i_, q: (.07 * j + .2 * q, u[i_] * .1 + j * .11), 5)
    fx(f'portal_snap_{k}', L)
    V.ground(f'portal_ground_{k}', A, H, 82, 31 if k == 'g' else 34)
    lip = lambda m, lo=0, hi=200: (lambda q: q[(q[:, 2] > lo) & (q[:, 2] < hi)])(np.repeat(P, m, 0) + r.normal(0, 2.2, (len(P) * m, 3)))
    psys(f'portal_fog_{k}', [sysd('PSYS_fog', 'smoke', np.c_[r.normal(0, 14, 200), r.uniform(-8, 10, 200), r.uniform(4, 40, 200)], 26, (1.5, .4), (17, 5), (46, 20), -14, tuple(.35 * x + .06 for x in D), .42, 1.0, (0, 1, .02), (.5, .35), (.2, .6), (.55, 2.0)),
                             sysd('PSYS_mote', 'mote', lip(6), 95, (1.1, .4), (.34, .12), (22, 12), 40, A, 1.0, 1.9, None, None, (.1, .5), (1, .35))])
    psys(f'portal_burst_{k}', [sysd('PSYS_hot', 'streak', lip(5), 900, (.65, .25), (.55, .2), (260, 120), -520, H, 1.0, 2.1, (0, .5, .8), (1.5, .6), (.02, .45), (1, .3), .07), sysd('PSYS_puff', 'smoke', lip(4), 220, (1.1, .3), (18, 6), (70, 30), 20, tuple(.35 * x + .06 for x in D), .42, 1.0, (0, 1, .2), (1.5, .5), (.05, .7), (.5, 2.1), .09)])
def make():
    for k in COL: tear(k); rest(k)
    r = np.random.default_rng(2); psys('portal_dust', [sysd(f'PSYS_ring{q}', 'smoke', np.array([np.cos(a), np.sin(a), 0]) * 20 + r.normal(0, 1, (50, 3)) * [6, 6, 2] + [0, 0, 7], 110, (1.1, .3), (20, 6), (240, 90), 12, (.24, .25, .21), .5, 1.0, (np.cos(a), np.sin(a), .12), (.34, .2), (.05, .8), (.45, 2.1), .08) for q, a in enumerate(np.arange(8) * .7854)])
# ---------------------------------------------------------------- the preview: src/Gun.cpp TickPortals keeps the same times
OPEN, OUT, HOLD, SHUT = .34, .62, 1.75, .13                                   # the mouth torn open; the dead one steps out; how long it stands; the snap
def shape(q):
    """how open it is (across, up) at q seconds: a crack first, then thrown wide past its size, then it breathes, then shuts to a line"""
    if q < 0 or q > HOLD + SHUT: return None
    u = np.clip((q - .05) / OPEN, 0, 1); x = 1 - (1 - u) ** 3 * np.cos(u * 7); z = .55 + .45 * np.clip(q / .16, 0, 1); x *= 1 + .035 * np.sin(q * 9) * (u == 1)
    c = np.clip((q - HOLD) / SHUT, 0, 1); return max(.02, x * (1 - c ** 2)), z * (1 + .06 * c)
def preview():
    import glpreview as G
    from glpreview import Model, Scene, Reel, Parts, zombie, body, trs, rotz, tilt, once, grown, kick, label, Stones
    import wave as W_
    def wav(n): w = W_.open(str(V.K.ROOT / f'assets/sound/v2/28_Dec22/{n}.wav')); return np.frombuffer(w.readframes(10 ** 9), '<i2') / 32768.
    G.wav = wav; FPS = G.FPS; reel = Reel('portal'); sc = Scene((-60, -330, 118), (0, 60, 84), 46); mods = {k: [Model(f'portal_{x}{k}') for x in ('', 'open_', 'snap_', 'ground_')] for k in COL}; P = Parts(4); dt = 1 / FPS / 2; t = 0.
    ARR = [('g', np.array([-40., 120, 0]), .4, 1., 0), ('g', np.array([-250., 260, 0]), 3.0, 1., 1), ('g', np.array([40., 330, 0]), 3.25, 1., 2), ('g', np.array([250., 230, 0]), 3.55, 1., 3), ('r', np.array([0., 210, 0]), 6.6, 1.42, 4)]; Z = [zombie(30, i + 1) for i in range(5)]; did = set(); ev = []
    eye0 = np.array([-60., -330, 118])
    while t < 10.4:
        for _ in range(2):
            t += dt
            for j, (k, at, t0, sz, _) in enumerate(ARR):
                q = t - t0; Rm = rotz(np.arctan2(-(eye0[0] - at[0]), eye0[1] - at[1])); M = trs(at, Rm, sz)
                def one(n, f):
                    if (j, n) not in did and q > 0: did.add((j, n)); f()
                if q > 0: one('snd', lambda: (reel.snd(f'portal_open_{1 + j % 2}' if sz < 1.2 else 'portal_open_great', .62 if sz < 1.2 else .95), reel.snd(f'portal_breath_{1 + j % 2}', .6 * sz, .1), reel.snd(f'portal_snap_{1 + j % 2}' if sz < 1.2 else 'portal_snap_great', .6 if sz < 1.2 else .9, HOLD - .1)))
                if q > .10: one('b', lambda: (once(P, f'portal_burst_{k}', M, .8), ev.append((t, .006 * sz ** 3, 8))))
                if .12 < q < HOLD - .1: P.emit(G.json.loads((G.W / f'portal_fog_{k}_psys.json').read_text()), M, 0, dt)
                if q > HOLD + .06: one('s', lambda: (once(P, f'portal_burst_{k}', M, 1.), once(P, 'portal_dust', M, .7), ev.append((t, .008 * sz ** 3, 6))))
            P.step(dt)
        if not reel.need(): reel.add(None); continue
        # (a slow walk round the one in front, so its depth shows)
        w = np.interp(t, [0, 2.9, 3.4, 6.2, 6.8, 10.4], [-.45, .38, 0, 0, -.35, .35]); foc = np.array([np.interp(t, [0, 2.7, 3.5], [-40, -40, 0]), np.interp(t, [0, 2.7, 3.5, 6.2, 6.9], [120, 120, 240, 240, 210]), 84.]); D = np.interp(t, [0, 2.7, 3.5, 6.2, 6.9], [330, 330, 560, 560, 420]); sc.look(foc + np.array([np.sin(w) * D, -np.cos(w) * D, 40.]), foc)
        fxs, li, so, sh = [], [], [], []
        for (k, at, t0, sz, zi) in ARR:
            if (t > 6.4) != (k == 'r'): continue
            q = t - t0; A = np.array(COL[k][0]); Rm = rotz(np.arctan2(-(eye0[0] - at[0]), eye0[1] - at[1])); fw = Rm @ [0, 1., 0]; tr, op, sn, gd = mods[k]; s_ = shape(q)
            if s_: fxs.append((tr, trs(at, Rm, sz) @ np.diag([s_[0], .35 + .65 * min(1, s_[0]), s_[1], 1.]), q, min(1, q * 9), None)); fl = .84 + .16 * np.sin(t * 31 + zi) * np.sin(t * 17); li.append((at + fw * 34 * sz + [0, 0, 78 * sz], A * 3.4 * sz * min(1, s_[0]) * fl))
            for m, a, b, life in ((op, 0, 1.12, .24), (sn, HOLD + SHUT * .6, 1.15, .34)):
                g = grown(q, a, life, .85, b)
                if g: fxs.append((m, trs(at, Rm, g[0] * sz), t, g[1], None)); li.append((at + fw * 40 + [0, 0, 80 * sz], np.array(COL[k][2]) * 6 * g[1] ** 2 * sz))
            if q > .08: e = 1 - (1 - np.clip((q - .08) / .3, 0, 1)) ** 3; c = np.clip((q - HOLD - 1.) / .6, 0, 1); c < 1 and fxs.append((gd, trs(at, Rm, sz * (.05 + .95 * e)), t, (.5 if q < HOLD else .5 * np.exp(-(q - HOLD) * 1.6)) * (1 - c), None))
            if q > OUT:
                u = q - OUT; al = np.clip(u / .28, 0, 1); st = min(u, 1.1); d = -6 + 62 * st + 40 * max(0, u - 1.1); lean = .55 * np.exp(-((u - .42) / .26) ** 2) + .10; bob = 3 * np.abs(np.sin(u * 5)); Z_ = body(Z[zi], trs(at + fw * d * sz + [0, 0, bob - 4 * np.exp(-((u - .45) / .2) ** 2)], Rm @ rotz(.10 * np.sin(u * 5)) @ tilt(-lean), sz)); so += [(b[0], b[1], tuple(np.array(b[2]) * al), *b[3:]) for b in Z_]; p = at + fw * d * sz; sh.append((p[0], p[1], 40 * sz, .7 * al))
        reel.add(label(sc.frame(so, fxs, P, li, kick(ev, t), t, sh), *(('The night\'s dead arrive', 'a tear opens, they stumble out, it snaps shut') if t < 6.4 else ('An elite or a boss', 'red, and bigger'))))
    reel.end()
if __name__ == '__main__':
    if 'make' in sys.argv: make()
    if 'preview' in sys.argv: preview()
