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
# (Noah, Dec 23, 12:07: "needs some more oomf while it's sitting there open and enemies popping out of it, also make it a darker green color and instead of a solid image it should look like a
# real portal") the green a deep one now; the mouth looks down a turning tunnel; stones ride round it; it heaves each time one comes out (portal_surge, portal_orbit)
COL = dict(g=((.006, .135, .017), (.003, .062, .009), (.045, .27, .065)), r=((.40, .040, .018), (.17, .012, .007), (.60, .20, .11)))
ZC, HH, HW, DEEP = 78., 86., 44., 120.
def mouth(n=64, seed=9):
    """the torn mouth: a crooked almond, every tooth of it its own -> points round it [n, 3], outward normals, how far along"""
    r = np.random.default_rng(seed); a = np.linspace(0, 2 * np.pi, n, endpoint=False); c, s = np.cos(a), np.sin(a); x = HW * np.sign(c) * np.abs(c) ** 1.12 * (1 - .28 * np.abs(s) ** 3); z = HH * np.sign(s) * np.abs(s) ** .92
    j = 1 + np.where(np.arange(n) % 3 == 0, r.uniform(.05, .20, n), r.uniform(-.13, .03, n)); lean = 7 * np.sin(z / HH * 2.2 + .5); P = np.c_[x * j + lean, r.normal(0, 1.6, n), ZC + z * (1 + (j - 1) * .35)]; P[:, 2] = np.maximum(P[:, 2], 1.5)
    d = np.roll(P, -1, 0) - np.roll(P, 1, 0); N = np.c_[d[:, 2], d[:, 0] * 0, -d[:, 0]]; N /= np.linalg.norm(N, axis=1, keepdims=True); N *= np.sign((N * (P - P.mean(0))).sum(1, keepdims=True)); return P, N, a
def tear(k):
    A, D, H = COL[k]; P, N, a = mouth(); n = len(P); C = P.mean(0); L = []; rr = np.random.default_rng(3); cl = lambda i: i % n
    # the throat: a tunnel going back a long way, narrowing and bending as it goes, black rock at its walls so nothing of the world shows through it
    M = 15; dep = lambda q: DEEP * q ** 1.15; Pe = C + np.c_[HW * .98 * np.cos(a), a * 0, HH * .96 * np.sin(a)]; ringp = lambda q, k_=1.: C + ((P - C) * max(0, 1 - q * 5) + (Pe - C) * min(1, q * 5)) * (1 - .80 * q ** .62) * k_ + np.array([13 * np.sin(q * 2.6) * q, -dep(q) - 1.5, 9 * np.sin(q * 3.4) * q])
    L.append(f'shape Throat tex={ROCK} color=1,1,1,1 scale=1.0 blend=opaque')
    for m in range(M):
        q = m / (M - 1); R = ringp(q, 1.02); g = np.array(D) * (.30 * np.exp(-q * 7) + .16 * np.exp(-((q - .97) / .16) ** 2)) + .002
        for i in range(n + 1): L.append('v %.3f %.3f %.3f %.4f %.4f %.4f %.4f %.4f 1' % (*R[cl(i)], i / n * 5, q * 1.9, *g))
    for m in range(M - 1):
        for i in range(n): b = m * (n + 1) + i; L += [f't {b} {b + n + 1} {b + n + 2}', f't {b} {b + n + 2} {b + 1}']
    # a breath of dark mist sliding down the walls; what turns in it is its own model (portal_vortex, portal_deep), spun by the game
    m_ = 17; L.append(f'shape Mist tex={WISP} color={f2(D)},1 scale=1.5 blend=add uscroll=-6.1 vscroll=-1.7')
    for m in range(m_):
        f = m / (m_ - 1); R = ringp(.06 + .86 * f, .9)
        for i in range(n + 1): L.append('v %.3f %.3f %.3f %.4f %.4f 1 1 1 %.3f' % (*R[cl(i)], 2 * i / n + 1.6 * f, 1.1 * f, np.sin(np.pi * f) ** .8 * .8))
    for m in range(m_ - 1):
        for i in range(n): b = m * (n + 1) + i; L.extend([f't {b} {b + n + 1} {b + n + 2}', f't {b} {b + n + 2} {b + 1}'])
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
    for j in range(12):
        i = rr.integers(n); p = P[i]; e = P[cl(i + rr.integers(9, 22))] + rr.normal(0, 4, 3) if j < 6 else np.array([p[0] + rr.uniform(-60, 60), rr.uniform(10, 60), 1.5]); t = np.linspace(0, 1, 16); mid = (N[i] * 26 + [0, 8, 0]) if j < 4 else rr.normal(0, 12, 3); Q = p + (e - p) * t[:, None] + np.sin(np.pi * t)[:, None] * mid; g = np.gradient(Q, axis=0); ln = np.linalg.norm(g, axis=1).sum()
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
                             sysd('PSYS_mote', 'mote', lip(6), 95, (1.1, .4), (.34, .12), (22, 12), 40, A, 1.0, 2.4, None, None, (.1, .5), (1, .35)),
                             sysd('PSYS_blow', 'streak', lip(6), 120, (.8, .3), (.34, .12), (150, 70), -90, A, 1.0, 2.6, (0, 1, .18), (.5, .2), (.05, .5), (1, .3), .0)])
    psys(f'portal_burst_{k}', [sysd('PSYS_hot', 'streak', lip(5), 900, (.65, .25), (.55, .2), (260, 120), -520, H, 1.0, 2.1, (0, .5, .8), (1.5, .6), (.02, .45), (1, .3), .07), sysd('PSYS_puff', 'smoke', lip(4), 220, (1.1, .3), (18, 6), (70, 30), 20, tuple(.35 * x + .06 for x in D), .42, 1.0, (0, 1, .2), (1.5, .5), (.05, .7), (.5, 2.1), .09)])
VR = 60.      # (the spinning parts are made round, this wide; the game lays them on the mouth's own shape, so what turns inside it never leaves it)
def vortex(k):
    """what turns in the mouth: arms of its fire torn off the lip and wound down into the dark, black between them; deeper, a tighter faster knot of them; at the very end a small light"""
    A, D, H = COL[k]; r = np.random.default_rng(17); fun = lambda q: 1 - .80 * q ** .62; dep = lambda q: DEEP * q ** 1.15; sw = lambda q: np.array([13 * np.sin(q * 2.6) * q * VR / HW, 0, 9 * np.sin(q * 3.4) * q * VR / HH])
    def arms(L, nm, tex, col, sc, cnt, q0, q1, turn, wd, al, rad, vs, jit, off=0.):
        """each arm a broad curl lying on the tunnel's wall, a ridge along its middle: wide where it leaves the lip, a thread where it ends"""
        L.append(f'shape {nm} tex={tex} color={f2(col)},1 scale={sc} blend=add vscroll={vs}'); m, rows = 40, 6; b = 0
        for j in range(cnt):
            a0 = j / cnt * 6.2832 + r.uniform(-jit, jit) + off; tn = turn * r.uniform(.88, 1.12); w0 = wd * r.uniform(.65, 1.3); u0 = r.random(); q9 = q0 + (q1 - q0) * r.uniform(.8, 1)
            for i in range(m):
                t = i / (m - 1); q = q0 + (q9 - q0) * t; aa = a0 + tn * t ** .85; w = w0 * (1 - t) ** .7 + .025; wob = .05 * np.sin(t * 13 + j * 2)
                for x in range(rows + 1):
                    e = 2 * x / rows - 1; ang = aa + wob + e * w; rd = VR * fun(q) * rad * (1 - .10 * (1 - e * e)); c_ = sw(q); L.append('v %.3f %.3f %.3f %.4f %.4f 1 1 1 %.4f' % (rd * np.cos(ang) + c_[0], -dep(q) - 1 + 4 * (1 - e * e) * (1 - t), rd * np.sin(ang) + c_[2], u0 + .22 * x / rows, t * 2.2 + u0, al(t) * (1 - e * e) ** 1.2))
            for i in range(m - 1):
                for x in range(rows): v = b + i * (rows + 1) + x; L.extend([f't {v} {v + rows + 1} {v + rows + 2}', f't {v} {v + rows + 2} {v + 1}'])
            b += m * (rows + 1)
    up = lambda t: min(1, t * 9)
    L = []; arms(L, 'Arms', FIL, A, 3.6, 9, .0, .84, 3.6, .27, lambda t: up(t) * (1 - t) ** .75, .97, -.95, .10); arms(L, 'Threads', FIL, H, 2.6, 13, .0, .8, 3.9, .055, lambda t: up(t) * (1 - t) ** .9, .93, -.6, .22, .04); arms(L, 'Veils', WISP, D, 3.0, 5, .02, .9, 2.7, .52, lambda t: up(t) * (1 - t) ** .6 * .8, .90, -1.6, .2, .4)
    fx(f'portal_vortex_{k}', L)
    L = []; arms(L, 'Knot', FIL, A, 2.6, 5, .22, 1., 5.4, .34, lambda t: up(t) * (1 - .45 * t), .80, -.7, .12); arms(L, 'Knot_threads', FIL, H, 2.2, 8, .26, 1., 5.6, .06, lambda t: up(t) * (1 - .3 * t), .78, -.5, .2)
    c_ = sw(1.); L.append(f'shape Light tex={WHITE} color={f2(H)},1 scale=1.9 blend=add'); b = 0; R0 = VR * fun(1.) * .95
    for x in np.linspace(0, 1, 10):
        for i in range(33): an = i / 32 * 6.2832; L.append('v %.3f %.3f %.3f .5 .5 1 1 1 %.4f' % (c_[0] + R0 * x * np.cos(an), -dep(1.) + 2 + 5 * x * x, c_[2] + R0 * x * np.sin(an), (1 - x) ** 2.4 + .16 * (1 - x)))
    for m in range(9):
        for i in range(32): v = m * 33 + i; L.extend([f't {v} {v + 33} {v + 34}', f't {v} {v + 34} {v + 1}'])
    fx(f'portal_deep_{k}', L)
def orbit(k):
    """what its pull has torn from the ground: broken stone riding round the mouth, each with a thread of its light behind it (the game turns the whole ring about the mouth's own line)"""
    A, D, H = COL[k]; r = np.random.default_rng(21); L = [f'shape Stones tex={ROCK} color=1,1,1,1 scale=1.0 blend=opaque']; b = 0; S_ = []
    for j in range(15):
        a = j / 15 * 6.283 + r.uniform(-.17, .17); w = r.uniform(1.14, 1.42); c = np.array([HW * 1.04 * w * np.cos(a), r.uniform(-8, 12), HH * .80 * w * np.sin(a)]); sz = r.uniform(2.0, 5.6) * (1.25 if j % 4 == 0 else .85); S_.append((a, w, c[1], sz))
        V_ = r.normal(0, 1, (12, 3)); V_ /= np.linalg.norm(V_, axis=1, keepdims=True); V_ *= sz * r.uniform(.62, 1.15, (12, 1)) * [1, .8, 1.25]
        from scipy.spatial import ConvexHull
        for tri in ConvexHull(V_).simplices:
            q = V_[tri]; nn = np.cross(q[1] - q[0], q[2] - q[0]); nn /= np.linalg.norm(nn) + 1e-9; nn *= np.sign(nn @ q.mean(0))
            inw = max(0, -(nn @ (c / np.linalg.norm(c)))); g = np.array([.055, .062, .058]) * (.5 + .5 * max(0, nn[2])) + np.array(A) * .42 * inw ** 1.5
            for v in q: L.append('v %.3f %.3f %.3f %.4f %.4f %.4f %.4f %.4f 1' % (*(c + v), v[0] / 14 + j * .3, v[2] / 14, *g))
            L.append(f't {b} {b + 1} {b + 2}'); b += 3
    L.append(f'shape Trails tex={FIL} color={f2(A)},1 scale=1.5 blend=add vscroll=0.7 falloff=1'); t = np.linspace(0, 1, 16)
    for a, w, y, sz in S_:
        aa = a - (.10 + .62 * t); Q = np.c_[HW * 1.04 * w * (1 - .10 * t) * np.cos(aa), np.full(16, y), HH * .80 * w * (1 - .10 * t) * np.sin(aa)]; tube(L, Q, sz * .55 * (1 - t) ** .8 + .1, np.clip(t * 10, 0, 1) * (1 - t), lambda i_, q, u=r.random(): (u + .3 * q, t[i_] * .8), 7)
    fx(f'portal_orbit_{k}', L)
def surge(k):
    """each time one comes through: the mouth heaves - a ring of its fire thrown off the lip toward you, long tongues after it, lightning across the opening"""
    A, D, H = COL[k]; P, N, a = mouth(); n = len(P); r = np.random.default_rng(33); L = [f'shape Ring tex={FIL} color={f2(A)},1 scale=2.4 blend=add uscroll=0.8 falloff=1']; E_ = np.c_[P.mean(0)[0] + HW * 1.04 * np.cos(a), a * 0, ZC + HH * 1.0 * np.sin(a)]; E_[:, 2] = np.maximum(E_[:, 2], 2); lp = np.r_[E_, E_[:1]]; o = np.r_[N * 0, N[:1] * 0]
    for off, rad, al in ((4, 4.2, 1.), (15, 2.4, .6)): tube(L, lp + o * off * .8 + [0, off, 0], np.full(n + 1, rad), np.full(n + 1, al), lambda i_, q: (q, i_ / n * 6), 10, .35, int(off))
    L.append(f'shape Tongues tex={FIL} color={f2(A)},1 scale=2.0 blend=add vscroll=0.35 falloff=1')
    for j in range(70):
        i = r.integers(n); t = np.linspace(0, 1, 14); ln = r.uniform(22, 64); out = N[i] * r.uniform(.35, 1.0) + [0, r.uniform(.5, 1.2), 0] + r.normal(0, .12, 3); out /= np.linalg.norm(out); cu = np.cross(out, [0, 1, .2]) * r.uniform(-26, 26)
        tube(L, P[i] + out * ln * t[:, None] + cu * (t ** 2)[:, None], r.uniform(1.0, 2.3) * np.sin(np.pi * np.clip(t * .9 + .1, 0, 1)) ** .8 + .05, (1 - t) ** .8, lambda i_, q, u=r.random(): (u + .3 * q, t[i_] * ln / 60), 8, .25, j)
    L.append(f'shape Bolts tex={ARCT} color={f2(H)},1 scale=3.0 blend=add'); t = np.linspace(0, 1, 18)
    for j in range(6):
        i = r.integers(n); p, e = P[i], P[(i + n // 2 + r.integers(-9, 9)) % n]; Q = p * (1 - t)[:, None] + e * t[:, None] + np.array([0, 1., 0]) * (18 * np.sin(np.pi * t))[:, None]; g = (e - p) / np.linalg.norm(e - p)
        for q, v in enumerate(([0, 1., 0], [.6, .1, .8])): sd = np.cross(g, v); sd /= np.linalg.norm(sd); ribbon(L, Q, np.tile(sd, (18, 1)), np.full(18, 10.), np.sin(np.pi * t) ** .4, lambda i_, w: ((j + 3 * q) % 8 / 8 + w / 8, t[i_] * .8 + j * .17), pw=.5)
    fx(f'portal_surge_{k}', L)
def make():
    for k in COL: tear(k); rest(k); orbit(k); surge(k); vortex(k)
    r = np.random.default_rng(2); psys('portal_dust', [sysd(f'PSYS_ring{q}', 'smoke', np.array([np.cos(a), np.sin(a), 0]) * 20 + r.normal(0, 1, (50, 3)) * [6, 6, 2] + [0, 0, 7], 110, (1.1, .3), (20, 6), (240, 90), 12, (.24, .25, .21), .5, 1.0, (np.cos(a), np.sin(a), .12), (.34, .2), (.05, .8), (.45, 2.1), .08) for q, a in enumerate(np.arange(8) * .7854)])
# ---------------------------------------------------------------- the preview: src/Gun.cpp TickPortals keeps the same times
OPEN, OUT, HOLD, SHUT = .34, .62, 1.75, .13                                   # the mouth torn open; the dead one steps out; how long it stands; the snap
def shape(q):
    """how open it is (across, up) at q seconds: a crack first, then thrown wide past its size, then it breathes, then shuts to a line"""
    if q < 0 or q > HOLD + SHUT: return None
    u = np.clip((q - .05) / OPEN, 0, 1); x = 1 - (1 - u) ** 3 * np.cos(u * 7); z = .55 + .45 * np.clip(q / .16, 0, 1); x *= 1 + .035 * np.sin(q * 9) * (u == 1)
    c = np.clip((q - HOLD) / SHUT, 0, 1); return max(.02, x * (1 - c ** 2)), z * (1 + .06 * c)
SPIN = 1.15   # (the ring of stones, radians a second)
def heave(q, outs):
    """how far the mouth is thrown wider as each one comes through"""
    return sum(.17 * np.exp(-(q - o) * 5.5) * np.cos((q - o) * 13) for o in outs if q >= o)
def preview():
    import glpreview as G
    from glpreview import Model, Scene, Reel, Parts, zombie, body, trs, rotz, tilt, once, grown, kick, label
    import wave as W_
    def wav(n): w = W_.open(str(V.K.ROOT / f'assets/sound/v2/28_Dec22/{n}.wav')); return np.frombuffer(w.readframes(10 ** 9), '<i2') / 32768.
    G.wav = wav; FPS = G.FPS; reel = Reel('portal2'); sc = Scene((-60, -330, 118), (0, 60, 84), 46); KS = 'g' if 'green' in sys.argv else 'gr'
    mods = {k: [Model(f'portal_{x}{k}') for x in ('', 'open_', 'snap_', 'ground_', 'orbit_', 'surge_', 'vortex_', 'deep_')] for k in COL}; P = Parts(4); dt = 1 / FPS / 2; t = 0.
    FOG = {k: G.json.loads((G.W / f'portal_fog_{k}_psys.json').read_text()) for k in COL}
    ARR = [('g', np.array([0., 120, 0]), .4, 1., (2.5, 3.5, 4.4, 5.2), 6.4), ('r', np.array([0., 120, 0]), 8.0, 1.42, (1.5,), 2.8)]; Z = [zombie(30, i + 1) for i in range(5)]; did = set(); ev = []; eye0 = np.array([0., -330, 118]); END = 12.6
    while t < END:
        for _ in range(2):
            t += dt
            for j, (k, at, t0, sz, outs, hold) in enumerate(ARR):
                q = t - t0; Rm = rotz(np.arctan2(-(eye0[0] - at[0]), eye0[1] - at[1])); M = trs(at, Rm, sz)
                def one(n, f):
                    if (j, n) not in did and q > 0: did.add((j, n)); f()
                if q > 0: one('snd', lambda: (reel.snd('portal_open_1' if sz < 1.2 else 'portal_open_great', .7 if sz < 1.2 else .95), [reel.snd(f'portal_breath_{1 + i % 2}', .62, .1 + 1.3 * i) for i in range(int(hold / 1.3))], reel.snd('portal_snap_1' if sz < 1.2 else 'portal_snap_great', .7 if sz < 1.2 else .9, hold - .1)))
                if q > .10: one('b', lambda: (once(P, f'portal_burst_{k}', M, .8), ev.append((t, .007 * sz ** 3, 8))))
                if .12 < q < hold - .1: P.emit(FOG[k], M, 0, dt)
                for i, o in enumerate(outs):
                    if q > o - .06: one(f'o{i}', lambda: (once(P, f'portal_burst_{k}', M, .65), ev.append((t, .006 * sz ** 2, 7)), reel.snd('portal_open_2', .55)))
                if q > hold + .06: one('s', lambda: (once(P, f'portal_burst_{k}', M, 1.), once(P, 'portal_dust', M, .7), ev.append((t, .008 * sz ** 3, 6))))
            P.step(dt)
        if not reel.need(): reel.add(None); continue
        w = np.interp(t, [0, 3.0, 5.2, 7.3, 7.9, 12.6], [-.62, .30, .62, .30, -.45, .45]); D = np.interp(t, [0, 2.6, 4.2, 7.3, 8.], [285, 215, 360, 380, 430]); foc = np.array([0, np.interp(t, [2.6, 4.2], [120, 70]), 80.]); sc.look(foc + np.array([np.sin(w) * D, -np.cos(w) * D, 26.]), foc)
        fxs, li, so, sh = [], [], [], []; nm = 'g'
        for (k, at, t0, sz, outs, hold) in ARR:
            q = t - t0
            if q < 0 or q > hold + 1.7: continue
            nm = k; A = np.array(COL[k][0]); Rm = rotz(np.arctan2(-(eye0[0] - at[0]), eye0[1] - at[1])); fw = Rm @ [0, 1., 0]; tr, op, sn, gd, ob, su, vx, dp_ = mods[k]; global HOLD; HOLD = hold; s_ = shape(q); hv = heave(q, outs); near = max([0] + [np.exp(-abs(q - o) * 4) for o in outs]); lit = A / A.max() * (.62 if k == "g" else 1)
            if s_:
                fxs.append((tr, trs(at, Rm, sz) @ np.diag([s_[0] * (1 + hv), .35 + .65 * min(1, s_[0]), s_[1] * (1 + hv * .6), 1.]), q, min(1, q * 9) * (1 + .55 * near), None)); fl = .80 + .20 * np.sin(t * 31) * np.sin(t * 17)
                li += [(at + fw * 34 * sz + [0, 0, 78 * sz], lit * (1.7 + 2.6 * near) * sz * min(1, s_[0]) * fl), (at + fw * 70 * sz + [0, 0, 12], lit * .8 * sz * fl)]
                Mm = trs(at, Rm, sz) @ np.diag([s_[0] * (1 + hv), .35 + .65 * min(1, s_[0]), s_[1] * (1 + hv * .6), 1.]) @ trs(np.array([0, 0, ZC])) @ np.diag([HW / VR, 1, HH / VR, 1.])
                for mdl, w_, gl in ((vx, 1.5, 1.), (dp_, 2.7, 1.)): a_ = w_ * q; c, s1 = np.cos(a_), np.sin(a_); fxs.append((mdl, Mm @ trs(np.zeros(3), np.array([[c, 0, s1], [0, 1, 0], [-s1, 0, c]])), t, min(1, q * 5) * (gl + .5 * near), None))
                g_ = min(1, max(0, q - .25) / .7); g_ = g_ * g_ * (3 - 2 * g_); c_ = np.clip((q - hold + .25) / .3, 0, 1); a_ = SPIN * q * (1 + .0 * near); c, s1 = np.cos(a_), np.sin(a_); Ry = np.array([[c, 0, s1], [0, 1, 0], [-s1, 0, c]])
                if g_ > .01: fxs.append((ob, trs(at + np.array([0, 0, ZC * sz]), Rm @ Ry, sz * (.55 + .45 * g_) * (1 + .5 * hv) * (1 - .8 * c_ ** 2)), t, g_, None))
            for m, a, b, life in ((op, 0, 1.12, .24), (sn, hold + SHUT * .6, 1.15, .34)):
                g = grown(q, a, life, .85, b)
                if g: fxs.append((m, trs(at, Rm, g[0] * sz), t, g[1], None)); li.append((at + fw * 40 + [0, 0, 80 * sz], np.array(COL[k][2]) * 6 * g[1] ** 2 * sz))
            for i, o in enumerate(outs):
                g = grown(q, o - .06, .42, .96, 1.34)
                if g: fxs.append((su, trs(at + np.array([0, 0, ZC * sz]), Rm, sz) @ np.diag([g[0], .5 + 1.2 * (g[0] - .96) / .38, g[0], 1.]) @ trs(np.array([0, 0, -ZC])), t + i * .3, g[1] ** 1.3, None))
            if q > .08: e = 1 - (1 - np.clip((q - .08) / .3, 0, 1)) ** 3; c = np.clip((q - hold - 1.) / .6, 0, 1); c < 1 and fxs.append((gd, trs(at, Rm, sz * (.05 + .95 * e)), t, ((.30 + .08 * np.sin(q * 5) + .4 * near) if q < hold else .5 * np.exp(-(q - hold) * 1.6)) * (1 - c), None))
            for zi, o in enumerate(outs):
                if q > o:
                    u = q - o; al = np.clip(u / .28, 0, 1); st = min(u, 1.1); d = -10 + 66 * st + 66 * max(0, u - 1.1); side = (-34, 40, -8, 62)[zi] * np.clip((u - .5) / 1.2, 0, 1.6); lean = .55 * np.exp(-((u - .42) / .26) ** 2) + .10; bob = 3 * np.abs(np.sin(u * 5)); rt = Rm @ [1., 0, 0]; pz = at + fw * d * sz + rt * side
                    if d > 330: continue
                    Z_ = body(Z[zi + (k == 'r') * 4], trs(pz + [0, 0, bob - 4 * np.exp(-((u - .45) / .2) ** 2)], Rm @ rotz(.10 * np.sin(u * 5)) @ tilt(-lean), sz)); so += [(b_[0], b_[1], tuple(np.array(b_[2]) * al), *b_[3:]) for b_ in Z_]; sh.append((pz[0], pz[1], 40 * sz, .7 * al))
        reel.add(label(sc.frame(so, fxs, P, li, kick(ev, t), t, sh), *(('The cursed portal, remade', 'a turning tunnel you look down into; it heaves as each one comes out') if nm == 'g' else ('An elite or a boss', 'red, and bigger'))))
    reel.end()
if __name__ == '__main__':
    if 'make' in sys.argv: make()
    if 'preview' in sys.argv: preview()
