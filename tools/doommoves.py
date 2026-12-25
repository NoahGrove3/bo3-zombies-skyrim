"""(Noah, Dec 21, 22:49, his pick "A, Shadow Edge"; Dec 22, 01:11 "Proceed with the swords moves") the Doomcaller's sword moves, in the standard of
the Battle-mage's three (tools/voidlook.py): solid black bodies, cold white light, real smoke, stone, weight and sound.
  Tier I light    Afterimage  fx/shade_blade.nif    your sword's shadow, half a second behind you: solid black, its edges and runes cold white, smoke pouring off it
                              fx/shade_wake.nif     the cut it leaves in the air: a curved black body with a white-hot outer edge (nodes S0..), torn to smoke from the inside
                              fx/shade_hit.nif      a long bright gash and slivers of black;  shade_smoke.nif
  Tier II heavy   Long Cut    fx/long_blade.nif     the same blade nine metres long (nodes B0.. base to tip);  long_split.nif the earth split along it (nodes C0..)
                              fx/long_hit.nif, long_dust.nif, long_crumble.nif
  Legendary       Doom        fx/doom_wake.nif      lightning crawling on the blade;  doom_burst.nif  the smoke and sparks it throws as it wakes
    python3 tools/doommoves.py models | after | long | doom        (STILL=.. for frames only)"""
import sys, os, json, math
import numpy as np, cv2
import voidlook as V, doomsword as D
from voidlook import tube, ribbon, star, core, fx, psys, sysd, f2, WHITE, WISP, FIL, ARCT, WORK
COLD, PALE, ICE = (.62, .80, 1.0), (.84, .93, 1.0), (.40, .60, .92); RUNE = 'textures\\CurseOfAlduin\\classweap\\doomblade_runeglow.dds'; INK = (.045, .050, .062); SOOT = (.050, .054, .066); GREY = (.27, .27, .29)
NB, NC, NW = 12, 12, 16                    # lengths: the long blade, the split, the wake
LBL = 640.0                                # the long blade, root to point


def rows(n):
    r, w, th = D.blade_lines(); q = np.r_[np.linspace(D.BR0 + .4, 60, max(6, n // 5)), np.linspace(60, 655, n)[1:]]; f = lambda a: np.interp(q, r, a); return D.Yof(q)[::-1], (f(w) / D.S)[::-1], (f(th) / D.S)[::-1], q[::-1]


def sword_body(L, tag, y, w, th, uvr, node=None, y0=0., rag=None, e=(.30, 1.5), sc=1.0, k=1.0, back=1.0, sh_=1.5):
    """one length of the blade: a solid black body with real bevels, a bright line down either edge in a soft sheath of light, the runes on both faces"""
    p = f' parent={node}' if node else ''; n = len(y); fr = .30; sec = lambda i: [(-w[i], 0), (-w[i] * (1 - fr), th[i]), (0, th[i] * .90), (w[i] * (1 - fr), th[i]), (w[i], 0), (w[i] * (1 - fr), -th[i]), (0, -th[i] * .90), (-w[i] * (1 - fr), -th[i])]
    L.append(f'shape Ink{tag} tex={WISP} color={f2(INK)},1 scale={sc} blend=opaque vscroll=2.6{p}'); S_ = [sec(i) for i in range(n)]; b = 0
    for j in range(8):         # (each face its own, so the bevels stay hard)
        sh = (1.9, .72, .72, 1.9, 1.5, .55, .55, 1.5)[j]
        for i in range(n):
            for q in (S_[i][j], S_[i][(j + 1) % 8]): L.append('v %.3f %.3f %.3f %.4f %.4f %.2f %.2f %.2f 1' % (q[0], y[i] - y0, q[1], q[0] / 46 + j * .13, y[i] / 70, sh, sh, sh * 1.05))
        for i in range(n - 1): a = b + i * 2; L += [f't {a} {a + 1} {a + 3}', f't {a} {a + 3} {a + 2}']
        b += 2 * n
    C = [np.c_[s * (w + .02), y - y0, y * 0] for s in (-1, 1)]; al = np.ones(n) if rag is None else rag
    for nm, tx, cl, s_, R, vs in (('Edge', WHITE, PALE, 2.0, e[0], 0), ('Sheath', WISP, COLD, sh_, e[1], 1.1)):
        L.append(f'shape {nm}{tag} tex={tx} color={f2(cl)},1 scale={s_} blend=add falloff=1' + (f' vscroll={vs}' if vs else '') + p)
        for c, bk in zip(C, (back, 1.)): tube(L, c, np.full(n, R) * np.clip(w / (e[1] * 1.2), .15, 1) * bk, al * bk, lambda i, q: (q * .8, y[i] / 60), 8 if nm == 'Sheath' else 6, frame=(1, 0, 0))
    L.append(f'shape Runes{tag} tex={RUNE} color={f2(COLD)},1 scale=1.9 blend=add pulse=1.4,0.75,1.2{p}'); b = 0; H = D.BR1 - D.BR0 + 6
    for f, s in ((0, 1), (1, -1)):
        for i in range(n):
            for x in (-.92, .92): X = x * w[i] / k * D.S * (1 - fr * .8); L.append('v %.3f %.3f %.3f %.5f %.5f 1 1 1 %.2f' % (s * x * w[i] * (1 - fr * .8), y[i] - y0, s * (th[i] + .06 * k), (X / D.S * 88 + 512 + f * 1024) / 2048, (uvr[i] - D.BR0 + 3) / H, al[i]))
        for i in range(n - 1): a = b + i * 2; L += [f't {a} {a + 1} {a + 3}', f't {a} {a + 3} {a + 2}']
        b += 2 * n


def slivers(L, name, r, n, r0, r1, ln, w, col=INK, flat=(1, 1, 1)):
    """solid black splinters flung out from the middle, each a thin four-sided spike"""
    L.append(f'shape {name} tex={WISP} color={f2(col)},1 scale=1.0 blend=opaque'); b = 0
    for _ in range(n):
        v = r.normal(0, 1, 3) * flat; v /= np.linalg.norm(v); a = np.cross(v, r.normal(0, 1, 3)); a /= np.linalg.norm(a); c = np.cross(v, a); m = v * r.uniform(r0, r1); l = r.uniform(*ln); q = r.uniform(*w); pts = [m - v * l * .35, m + a * q, m + c * q * .6, m - a * q, m - c * q * .6, m + v * l]
        for i in range(4):
            for tr in ((0, 1 + i, 1 + (i + 1) % 4), (5, 1 + (i + 1) % 4, 1 + i)):
                sh = r.uniform(.5, 2.0)
                for t in tr: L.append('v %.3f %.3f %.3f %.3f %.3f %.2f %.2f %.2f 1' % (*pts[t], pts[t][0] / 30, pts[t][2] / 30, sh, sh, sh * 1.06))
                L.append(f't {b} {b + 1} {b + 2}'); b += 3


def smoke(name, P, rate, life, size, speed, grav, tint=SOOT, al=.62, axis=None, decl=None, scale=(.5, 2.1), once=None, fade=(.10, .65)): return sysd(name, 'smoke', P, rate, life, size, speed, grav, tint, al, 1.0, axis, decl, fade, scale, once)


def models():
    import doomlook as K; g, E = K.masks(); cv2.imwrite(str(WORK / 'doomblade_runeglow.png'), (np.clip(g, 0, 1) * 255).astype(np.uint8)); r = np.random.default_rng(1122)
    y, w, th, uvr = rows(46); L = []; sword_body(L, '', y, w, th, uvr); fx('shade_blade', L)
    P = np.c_[r.uniform(-4, 4, 300), r.uniform(12, 62, 300), r.uniform(-.6, .6, 300)]; V.graft('shade_blade', [smoke('PSYS_shed', P, 230, (.7, .25), (4.2, 1.4), (22, 14), 12, al=.55, scale=(.4, 2.5)), sysd('PSYS_mote', 'mote', P, 26, (.6, .2), (.05, .02), (50, 24), -20, COLD, 1.0, 1.8, fade=(.05, .5))])
    # the cut left in the air: a crescent solid, its outer edge at radius 1 (placed and scaled by the swing), each length on a node at that edge so it closes into the edge
    L, nodes = [], []; R0 = 122.0; a0, a1 = 1.22, -1.28; A = np.linspace(a0, a1, NW + 1)
    for s in range(NW):
        a = np.linspace(A[s], A[s + 1], 6); m = (A[s] + A[s + 1]) / 2; o = np.array([math.sin(m) * R0, math.cos(m) * R0, 0]); nodes.append((f'S{s}', *o)); t = (a0 - a) / (a0 - a1); W_ = 38 * np.sin(np.pi * np.clip(t * .94 + .03, 0, 1)) ** .7 * (1 + .10 * np.sin(t * 31)); H_ = 3.6 * np.sin(np.pi * t.clip(.02, .98)) ** .5; d = np.c_[np.sin(a), np.cos(a), a * 0]; pt = lambda i, q, z: d[i] * (R0 - W_[i] * q) + [0, 0, z * H_[i]] - o
        L.append(f'shape Wake{s} tex={WISP} color={f2(INK)},1 scale=1.0 blend=opaque uscroll=1.4 parent=S{s}'); b = 0; prof = [(0, 0), (.16, 1), (.55, .72), (1, 0)]
        for sg in (1, -1):
            for (q0, z0), (q1, z1) in zip(prof, prof[1:]):
                sh = (2.1, .9, .45)[prof.index((q0, z0))] * (1 if sg > 0 else .7)
                for i in range(6):
                    for q, z in ((q0, z0), (q1, z1)): p = pt(i, q, sg * z); L.append('v %.3f %.3f %.3f %.4f %.4f %.2f %.2f %.2f 1' % (*p, t[i] * 3, q * .8, sh, sh, sh * 1.06))
                for i in range(5): c = b + 2 * i; L += [f't {c} {c + 1} {c + 3}', f't {c} {c + 3} {c + 2}']
                b += 12
        C = np.array([pt(i, -.004, 0) for i in range(6)]); e = np.sin(np.pi * t.clip(0, 1)) ** .5
        L.append(f'shape WakeEdge{s} tex={WHITE} color={f2(PALE)},1 scale=2.2 blend=add falloff=1 parent=S{s}'); tube(L, C, .62 * e + .08, e, lambda i, q: (.5, .5), 7, frame=(0, 0, 1)); L.append(f'shape WakeGlow{s} tex={WISP} color={f2(COLD)},1 scale=1.7 blend=add falloff=1 uscroll=0.9 parent=S{s}'); tube(L, C, 3.6 * e + .1, e, lambda i, q: (t[i] * 3.2, q), 10, frame=(0, 0, 1))
    fx('shade_wake', L, nodes)
    # where it bites: one long keen gash with real thickness, black slivers and white ones thrown along the cut
    L = []; t = np.linspace(-1, 1, 25); C = np.c_[t * 62, t * 0 - 2, t * 23 - 5 * t ** 2]
    L.append(f'shape Gash tex={WHITE} color={f2(PALE)},1 scale=2.4 blend=add falloff=1'); tube(L, C, 1.7 * (1 - t ** 2) ** .8 + .05, (1 - t ** 4), lambda i, q: (.5, .5), 8); L.append(f'shape Gash_glow tex={WISP} color={f2(COLD)},1 scale=2.0 blend=add falloff=1 uscroll=.7'); tube(L, C, 8.0 * (1 - t ** 2) ** .8 + .1, (1 - t ** 2), lambda i, q: (t[i] * 1.4, q), 12, .3, 4)
    slivers(L, 'Slivers', r, 26, 14, 58, (10, 30), (.8, 2.4), flat=(1.5, .9, .8)); core(L, 'Gash_core', PALE, 40, 1.6); fx('shade_hit', L)
    q = r.normal(0, 1, (160, 3)) * [20, 6, 14]; psys('shade_smoke', [smoke('PSYS_puff', q, 420, (1.0, .3), (11, 3.5), (105, 55), 16, al=.70, scale=(.5, 2.3), once=.07), sysd('PSYS_hot', 'streak', q * .5, 1100, (.5, .2), (.5, .18), (360, 170), -520, PALE, 1.0, 2.2, fade=(.02, .45), scale=(1, .3), once=.05)])
    psys('shade_trail', [smoke('PSYS_t', r.normal(0, 1, (80, 3)) * [9, 15, 2.5], 520, (1.0, .3), (7, 2.4), (30, 16), 9, al=.62, axis=(-.7, .7, 0), decl=(.7, .2), scale=(.45, 2.5), once=.05, fade=(.12, .7))])
    # ------ Long Cut: the blade itself, sixty times over
    y, w, th, uvr = rows(110); s = (y - y[0]) / (y[-1] - y[0]); L, nodes = [], []; Y = s * LBL; W_, T_ = w * 7.6, th * 8.5; j = np.random.default_rng(5).uniform(.75, 1.15, len(s)); root = np.clip(s / .13, 0, 1) ** .7; W_ = W_ * (root * np.where(s < .13, j, 1)).clip(.05); T_ = T_ * root.clip(.08); al = np.clip((s - .04) / .14, 0, 1)
    for k in range(NB):
        i = np.nonzero((s >= k / NB - 1e-6) & (s <= (k + 1) / NB + 1e-6))[0]; i = np.unique(np.r_[max(i[0] - 1, 0), i, min(i[-1] + 1, len(s) - 1)]); yc = (k + .5) / NB * LBL; nodes.append((f'B{k}', 0, yc, 0)); sword_body(L, str(k), Y[i], W_[i], T_[i], uvr[i], f'B{k}', yc, al[i], (1.1, 5.5), 1.0, 7.6, .35, .9)
    fx('long_blade', L, nodes)
    P = np.c_[r.uniform(-30, 30, 900), r.uniform(20, LBL - 30, 900), r.uniform(-4, 4, 900)]; V.graft('long_blade', [smoke('PSYS_shed', P, 330, (.8, .25), (19, 6), (60, 30), 16, al=.62, scale=(.45, 2.0)), sysd('PSYS_mote', 'mote', P, 60, (.7, .2), (.10, .03), (90, 40), -30, COLD, 1.0, 1.8, fade=(.05, .5))])
    # the split: one ragged trench straight ahead, black inside, light welling along it, forks running off either side; a node for every length, so it runs
    L, nodes = [], []; n = NC * 5 + 1; t = np.linspace(0, 1, n); yy = t * (LBL + 30); xx = np.interp(t, np.linspace(0, 1, 23), np.r_[0, r.normal(0, 7, 21), 0]); wd = 13 * (np.sin(np.pi * np.clip(t * .9 + .08, 0, 1)) ** .55) * r.uniform(.65, 1.25, n); wd[-1] = .2
    for k in range(NC):
        i = np.arange(k * 5, k * 5 + 6); o = np.array([xx[i[0]], yy[i[0]], 0]); nodes.append((f'C{k}', *o)); c = np.c_[xx[i], yy[i], i * 0 + 1.6] - o; sd = np.tile([1., 0, 0], (6, 1)); forks = []
        for sg in (-1, 1):
            if r.random() < .85:
                p = c[r.integers(1, 5)].copy(); a = (0 if sg > 0 else np.pi) + sg * r.uniform(.2, .8); q = [p]; ln = r.uniform(40, 105)
                for _ in range(7): a += r.normal(0, .35); q.append(q[-1] + np.array([np.cos(a), np.sin(a), 0]) * ln / 7)
                forks.append(np.array(q))
        def lay(name, tx, col, sc, extra, wk, wa, dz, rowz, alw):
            L.append(f'shape {name}{k} tex={tx} color={f2(col)},1 scale={sc} {extra} parent=C{k}'); ribbon(L, c + [0, 0, dz], sd, wd[i] * wk + wa, np.ones(6) * alw, lambda a_, u: (yy[i[a_]] / 90, .3 * u), rows=rowz, pw=.7 if rowz > 2 else 1.3)
            for q in forks: g = np.gradient(q, axis=0); g /= np.linalg.norm(g, axis=1, keepdims=True); m = np.linspace(1, 0, len(q)); ribbon(L, q + [0, 0, dz], np.c_[-g[:, 1], g[:, 0], g[:, 0] * 0], 4.6 * m ** .7 * wk + wa * m + .1, m ** .6 * alw, lambda a_, u: (a_ / 6, .3 * u), rows=rowz)
        lay('Split_dark', WHITE, (.010, .011, .016), 1.0, 'blend=opaque', 1.0, 0, 0, 2, 1); lay('Split_light', WISP, COLD, 1.0, 'blend=add uscroll=5', 1.7, 4, .6, 4, .6); lay('Split_hot', WHITE, PALE, .8, 'blend=add pulse=0.7,0.7,1.15', .30, .4, .8, 2, .9)
    fx('long_split', L, nodes)
    L = []; core(L, 'Slam_core', PALE, 120, 2.4); slivers(L, 'Slam_slivers', r, 44, 40, 190, (24, 74), (1.8, 5.5), flat=(1.2, 1.0, .9)); fx('long_hit', L)
    o = []
    for sg in (-1, 1):      # (two walls of dust and black smoke driven out from either side of the cut)
        for k in range(5): P = np.c_[r.normal(sg * 14, 5, 60), 60 + (k + r.uniform(0, 1, 60)) * 112, r.uniform(4, 18, 60)]; d = np.array([sg, .10, .16]); d /= np.linalg.norm(d); o += [smoke(f'PSYS_wall{k}{"lr"[sg > 0]}', P, 330, (1.3, .4), (28, 9), (560, 260), 14, GREY, .55, tuple(d), (.28, .15), (.45, 2.3), .08, (.05, .8)), smoke(f'PSYS_ink{k}{"lr"[sg > 0]}', P, 170, (1.2, .4), (24, 8), (300, 170), 40, SOOT, .66, tuple(d + [0, 0, .35]), (.4, .2), (.45, 2.2), .10, (.05, .75))]
    P = np.c_[r.normal(0, 10, 300), r.uniform(60, LBL, 300), r.uniform(4, 26, 300)]; o.append(sysd('PSYS_hot', 'streak', P, 3000, (.7, .3), (.75, .25), (430, 210), -620, PALE, 1.0, 2.2, (0, 0, 1), (.9, .3), (.02, .45), (1, .3), .07)); psys('long_dust', o)
    P = np.c_[r.normal(0, 26, 500), r.uniform(10, LBL, 500), r.uniform(0, 50, 500)]; psys('long_crumble', [smoke('PSYS_fall', P, 900, (1.3, .4), (22, 7), (55, 30), 34, SOOT, .60, scale=(.5, 2.1), once=.22), sysd('PSYS_ash', 'mote', P, 420, (1.3, .4), (.11, .04), (80, 40), 18, COLD, 1.0, 1.8, fade=(.05, .6), scale=(1, .3), once=.2)])
    # ------ Doom: what wakes on the blade
    L = []; r2 = np.random.default_rng(9)
    for k in range(9):
        a = r2.uniform(12, 44); b_ = a + r2.uniform(12, 24); t = np.linspace(0, 1, 13); sg = r2.choice([-1, 1]); z = r2.choice([-1, 1]) * 1.6; C = np.c_[np.interp(t, np.linspace(0, 1, 5), r2.uniform(-4.4, 4.4, 5)), a + (b_ - a) * t, z + np.sin(np.pi * t) * z * r2.uniform(.4, 1.6)]
        L.append(f'shape Crawl{k} tex={ARCT} color={f2(COLD)},1 scale=2.4 blend=add vscroll=0.33 pulse={r2.uniform(.11, .46):.3f},0.0,1.5'); g = np.gradient(C, axis=0); g /= np.linalg.norm(g, axis=1, keepdims=True)
        for v in ([0, 0, 1.], [1., 0, 0]): sd = np.cross(g, v); ribbon(L, C, sd / (np.linalg.norm(sd, axis=1, keepdims=True) + 1e-6), np.full(13, 2.6), np.sin(np.pi * t) ** .5, lambda i, u: (k % 8 / 8 + u / 8, t[i] * .22), pw=.5)
    y, w, th, uvr = rows(46); g_ = np.ones(len(y))
    for nm, tx, cl, sc, R in (('DEdge', WHITE, PALE, 1.8, .22), ('DSheath', WISP, COLD, .9, 1.7)):
        L.append(f'shape {nm} tex={tx} color={f2(cl)},1 scale={sc} blend=add falloff=1 vscroll=.8'); [tube(L, np.c_[s * w, y, y * 0], np.full(len(y), R) * np.clip(w / 3, .15, 1), g_, lambda i, q: (q * .8, y[i] / 60), 8, frame=(1, 0, 0)) for s in (-1, 1)]
    fx('doom_wake', L); P = np.c_[r.uniform(-4, 4, 300), r.uniform(12, 62, 300), r.uniform(-1.6, 1.6, 300)]
    V.graft('doom_wake', [smoke('PSYS_pour', P, 120, (1.2, .3), (3.4, 1.1), (15, 8), 26, al=.58, scale=(.45, 2.4)), sysd('PSYS_mote', 'mote', P, 60, (1.0, .3), (.045, .016), (26, 14), 22, COLD, 1.0, 1.8, fade=(.05, .5))])
    psys('doom_burst', [smoke('PSYS_out', P, 700, (1.1, .3), (7.5, 2.4), (90, 45), 20, al=.62, scale=(.5, 2.4), once=.08), sysd('PSYS_hot', 'streak', P, 1600, (.6, .25), (.22, .08), (240, 120), -260, PALE, 1.0, 2.0, fade=(.02, .5), scale=(1, .3), once=.06)])


# ------------------------------------------------------------------ the scenes (tools/glpreview.py: the game's own shapes, particles, growth)
def rig():
    import glpreview as G, moderngl; from PIL import Image
    a = np.array(Image.open(D.WORK / 'smoke_sheet.png').convert('RGBA')); G.SMT = G.C.texture(a.shape[1::-1], 4, np.ascontiguousarray(a).tobytes()); G.SMT.build_mipmaps(); G.SMT.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR)
    import wave
    def wav(n):
        if n not in G.SND: w = wave.open(str(next(p for p in (G.ROOT / f'assets/sound/v2/28_Dec22/{n}.wav', G.ROOT / f'assets/sound/v2/27_Dec21/{n}.wav') if p.exists()) if any((G.ROOT / f'assets/sound/v2/{d}/{n}.wav').exists() for d in ('28_Dec22', '27_Dec21')) else next((G.ROOT / 'assets/sound/v2').rglob(f'{n}.wav')))); G.SND[n] = np.frombuffer(w.readframes(10 ** 9), '<i2') / 32768.
        return G.SND[n]
    G.wav = wav; return G


def the_sword(G):
    """his sword, the model as the game holds it"""
    import sicklelook as S; V_, T_, N_, Gr = S.load_obj(D.WORK / 'doom.obj'); o = []
    for k, f in Gr.items():
        if not k.startswith('DB_'): continue
        I = f.reshape(-1, 3); a = np.c_[V_[I[:, 0]], T_[I[:, 1]][:, 0], 1 - T_[I[:, 1]][:, 1], np.ones((len(I), 4)), N_[I[:, 2]]].astype('f4'); t = 'blade' if 'blade' in k else 'hilt'
        o.append((G.C.vertex_array(G.LIT, [(G.C.buffer(a.tobytes()), '3f 2f 4f 3f', 'p', 'uv', 'c', 'n')]), G.tex(D.WORK / f'{t}_d.png'), (.17, .18, .20) if t == 'blade' else (.30, .315, .345), .10, G.tex(D.WORK / f'{t}_n.png')))
    return o
def held(sw, M): return [(va, tx, ti, M, ro, nt) for va, tx, ti, ro, nt in sw]


SWP, FWD, UPV, RGT = np.array([6., 9, 87]), np.array([0, 1., 0]), np.array([0, 0, 1.]), np.array([1., 0, 0])
def pose(axis, lead, at): a = axis / np.linalg.norm(axis); l = lead - a * (lead @ a); l /= np.linalg.norm(l); R = np.c_[l, a, np.cross(l, a)]; M = np.eye(4); M[:3, :3] = R; M[:3, 3] = at; return M
def smooth(u): u = np.clip(u, 0, 1); return u * u * (3 - 2 * u)
TAU = np.radians(20); SIDE = RGT * np.cos(TAU) + UPV * np.sin(TAU)
def cut_angle(t):
    """a real greatsword light: drawn back, whipped across, carried through, and home"""
    if t < .30: return .62 + .78 * smooth(t / .30)
    if t < .50: u = (t - .30) / .20; return 1.40 - 2.85 * (u * u * (1.9 - .9 * u))
    return -1.45 - .12 * smooth((t - .50) / .2) + 1.9 * smooth((t - .85) / .7) * 0
def cut_pose(phi, reach=25., p=SWP): ax = FWD * np.cos(phi) + SIDE * np.sin(phi); return pose(ax, FWD * np.sin(phi) - SIDE * np.cos(phi), p + ax * reach)


def spin(u, a): u = u / np.linalg.norm(u); K_ = np.array([[0, -u[2], u[1]], [u[2], 0, -u[0]], [-u[1], u[0], 0]]); return np.eye(3) + np.sin(a) * K_ + (1 - np.cos(a)) * K_ @ K_
def wake_nodes(G, wk, f, close):
    """the lengths open as the blade passes (f 0..1 along the cut) and close into their own edge, ragged, as it dies (close 0..1)"""
    o = {}
    for k in range(NW):   # (it breaks: every length its own shard, drifting on outward, turning, gone to smoke)
        q = (k + .5) / NW; a = np.clip((f - q) * NW * .8 + .8, 0, 1); c = np.clip(close * 1.6 - .6 * ((k * 7) % 5) / 5, 0, 1); n = wk.nodes[f'S{k}']; d = n / np.linalg.norm(n); u = np.array([np.sin(k * 2.1), np.cos(k * 1.3), np.sin(k * 3.7 + 1)]); o[f'S{k}'] = G.trs(n + d * 26 * c + [0, 0, 5 * np.sin(k * 4.) * c], spin(u, 1.5 * c * (1 + k % 3)), max(.001, a * (1 - c) ** .8))
    return o


def after():
    G = rig(); sb, wk, hit = (G.Model(n) for n in ('shade_blade', 'shade_wake', 'shade_hit')); sw = the_sword(G); look = Look(G); Z = [G.zombie(38, 1), G.zombie(22, 2)]; reel = G.Reel('after'); st = [np.array([-6., 132, 0]), np.array([66., 156, 0])]; C_ = COLD
    LAG, HIT = .50, .405
    for speed, cam, cap in ((1., 0, 'full speed, your view'), (.30, 1, 'slowed down')):
        sc = G.Scene((0, -26, 128), (4, 120, 94), 58) if cam == 0 else G.Scene((-150, -40, 150), (14, 112, 84), 50); P = G.Parts(5); t = 0.; sub = 3; dt = speed / G.FPS / sub; ev = []; hits = [0, 0]; tt = [9e9] * 2; cutn = [9e9] * 2; fired = set(); kp = np.array([6., 16, 96]); END = 2.35 if cam == 0 else 1.75; t = 0. if cam == 0 else .25
        def once(k, w):
            if t >= w and k not in fired: fired.add(k); return True
        while t < END:
            acc = None; fast = (.28 < t < .54) or (.28 + LAG < t < .54 + LAG); ns = sub = 9 if fast and speed == 1 else 1; sub = max(3, sub); dt = speed / G.FPS / sub; tk = t + speed / G.FPS
            for ss in range(sub):
                t += dt; ts = t - LAG
                if once('w1', .24): reel.snd('shade_swing_2', .38, -.10)
                if once('h1', HIT): ev.append((t, .010, 12)); tt[0] = t; reel.snd('shade_cut_2', .34)
                if once('w2', .24 + LAG): reel.snd('shade_swing_1', 1.0, -.22)
                if once('h2', HIT + LAG):
                    ev.append((t, .032, 7)); reel.snd('shade_cut_1', 1.1)
                    for i in (0, 1): cutn[i] = t + .03 * i; G.once(P, 'shade_smoke', G.trs(st[i] + [0, -14, 88 - 6 * i]), 1.0 if i == 0 else .7)
                if fast and ts > .34:
                    f = np.clip((1.22 - cut_angle(ts)) / 2.5, 0, 1); an = 1.22 - 2.5 * f
                    if f < 1: Rm = np.c_[SIDE, FWD, np.cross(SIDE, FWD)]; G.once(P, 'shade_trail', G.trs(SWP + Rm @ np.array([np.sin(an) * 108, np.cos(an) * 108, 0]), Rm @ G.rotz(-an)), dt * 60)
                if .12 < ts < .62: Ms = cut_pose(cut_angle(ts), 25 * 1.32) @ np.diag([1.32, 1.32, 1.32, 1]); P.emit(sb.ps, Ms, 0, dt)
                P.step(dt)
                if ns > 1 and reel.need():
                    I = shot(G, sc, sb, wk, hit, sw, look, Z, st, P, ev, t, LAG, tt, cutn, cam, tk); acc = I.astype(np.float32) if acc is None else acc + I
            if not reel.need(): reel.add(None); continue
            I = (acc / ns).astype(np.uint8) if acc is not None else shot(G, sc, sb, wk, hit, sw, look, Z, st, P, ev, t, LAG, tt, cutn, cam, tk)
            reel.add(G.label(I, 'Afterimage - Tier I, light attack', f'half a second later your shadow makes the same cut ({cap})'))
    reel.end()


class Look:
    """the blade lit as its tier has it: runes (and at Legendary its edges) laid on the held model"""
    def __init__(s, G):
        L = []; y, w, th, uvr = rows(60); sword_body(L, '', y, w, th, uvr, e=(.20, .9)); s.G = G; txt = '\n'.join(L).split('shape '); keep = [q for q in txt if q.startswith('Runes')]; edge = [q for q in txt if q.startswith(('Edge', 'Sheath'))]
        for n, k in (('look_runes', keep), ('look_edge', edge)): (WORK / f'{n}.job').write_text(''.join('shape ' + q for q in k) + '\n')
        s.r, s.e = G.Model('look_runes'), G.Model('look_edge')
    def fx(s, M, t, runes=.5, edge=0.): return [(s.r, M, t, runes, None)] + ([(s.e, M, t, edge, None)] if edge > 0 else [])


def shot(G, sc, sb, wk, hit, sw, look, Z, st, P, ev, t, LAG, tt, cutn, cam, tk):
    M = cut_pose(cut_angle(t)); fx, li, so, sh = look.fx(M, t), [], [], []; so += held(sw, M) if (cam == 0 or t < .62) else []; fx = fx if (cam == 0 or t < .62) else []; ts = t - LAG; c = np.array(COLD)
    if ts > .08:
        a = np.clip((ts - .08) / .10, 0, 1); b = np.clip((.70 - ts) / .12, 0, 1); k = 1.32
        if b > 0: Ms = cut_pose(cut_angle(ts), 25 * k) @ np.diag([k * max(.02, a * b)] * 3 + [1]); fx.append((sb, Ms, t, a * b, None)); tip = Ms @ np.array([0, 45, 0, 1]); li.append((tip[:3], c * .45 * a * b))
        f = np.clip((1.22 - cut_angle(ts)) / 2.5, 0, 1); cl = np.clip((ts - .52) / .40, 0, 1)
        if ts > .30 and cl < 1:
            R = np.c_[SIDE, FWD, np.cross(SIDE, FWD)]; fx.append((wk, G.trs(SWP, R), t, (1 - cl) ** 1.2, wake_nodes(G, wk, f, cl))); li.append((SWP + FWD * 100, c * .7 * (1 - cl) ** 2))
    for i, z in enumerate(Z):
        p, y, j = st[i], G.rotz(np.pi + (.05, .45)[i]), 0
        if t > cutn[i]: a = t - cutn[i]; p, j = G.hurl(st[i], np.array([-.55 + .25 * i, 1., 0]), a, 210, 270); j = -j
        elif t > tt[i]: a = t - tt[i]; p = st[i] + np.array([-7, 12, 0]) * (1 - np.exp(-a * 9)); j = .30 * np.exp(-a * 3.4) * min(1, a * 22)
        so += G.body(z, G.trs(p, y @ G.tilt(j))); sh.append((p[0], p[1], 34 + 30 * abs(j), .75 * max(.2, 1 - p[2] / 120)))
        g = G.grown(t, cutn[i], .24, .55, 1.15)
        if g: fx.append((hit, G.trs(st[i] + [0, -20, 90 - 6 * i], None, g[0]), t, g[1], None)); li.append((st[i] + [0, -50, 92], c * 1.5 * g[1]))
    return sc.frame(so, fx, P, li, G.kick(ev, tk), tk, sh)


def fall_angle(t):
    """the giant blade: gathers behind your shoulder, hangs, and comes down"""
    if t < .62: return 1.46 + .20 * smooth(t / .62)
    u = np.clip((t - .62) / .17, 0, 1); return 1.66 - (1.66 + .015) * u ** 2.1
def long():
    G = rig(); lb, sp, ht, stn = (G.Model(n) for n in ('long_blade', 'long_split', 'long_hit', 'stone_burst')); sw = the_sword(G); look = Look(G); reel = G.Reel('long'); r = np.random.default_rng(3); c = np.array(COLD); T1 = .79
    st = [np.array(p, float) for p in ((-34, 210, 0), (46, 300, 0), (-52, 420, 0), (30, 520, 0), (-20, 640, 0), (215, 430, 0))]; Z = [G.zombie(20 + 9 * i, i + 1) for i in range(len(st))]
    for speed, cam, cap in ((1., 0, 'full speed, your view'), (1., 1, 'full speed, from the side'), (.32, 1, 'slowed down')):
        sc = G.Scene((-16, -64, 142), (4, 300, 96), 62) if cam == 0 else G.Scene((-640, 60, 190), (10, 330, 118), 46); P = G.Parts(9); t = .15 if cam == 0 else .25; sub = 3; dt = speed / G.FPS / sub; ev = []; fired = set(); S = []; END = 3.0 if speed == 1 else 1.95
        def once(k, w):
            if t >= w and k not in fired: fired.add(k); return True
        def draw(tk):
            fx, li, so, sh = [], [], [], []; a = t - T1; ang = fall_angle(t); form = smooth((t - .22) / .36); cr = np.clip((a - .42) / .55, 0, 1); piv = np.array([0, 130, 60.]) * (1 - np.clip((t - .62) / .17, 0, 1)) + np.array([0, 40, 16.]) * np.clip((t - .62) / .17, 0, 1); ax = np.array([0, np.cos(ang), np.sin(ang)]); lead = np.array([0, np.sin(ang), -np.cos(ang)])
            if form > 0 and cr < 1:
                M = pose(ax, lead, piv + (np.array([0, 0, 1.3 * np.sin(a * 90) * np.exp(-a * 14)]) if a > 0 else 0)); nd = {}
                for k in range(NB): q = (k + .5) / NB; g = np.clip(form * 1.5 - q * .5, 0, 1); d = np.clip(cr * 1.8 - .8 * (1 - q) - .15 * ((k * 5) % 3), 0, 1); s_ = g ** .5 * (1 - d) ** .8; nd[f'B{k}'] = G.trs(lb.nodes[f'B{k}'] + np.array([np.sin(k * 2.7) * 26, 0, 0]) * d + [0, 0, np.cos(k * 1.9) * 20 * d], spin(np.array([np.sin(k * 2.1), .4, np.cos(k * 1.7)]), .8 * d), max(.001, s_))
                fx.append((lb, M, t, form * (1 - cr) * (1 + 1.2 * np.exp(-max(a, 0) * 7) * (a > 0)), nd)); li += [((M @ np.array([0, y_, 0, 1]))[:3] + [0, 0, 12], c * .8 * form * (1 - cr)) for y_ in (160, 340, 520)]
            h = np.clip((t - .30) / .25, 0, 1); an = ang if cam == 0 else ang; Mh = pose(np.array([.05, np.cos(min(an, 1.62)), np.sin(min(an, 1.62))]), lead, np.array([10, 24, 100.]) * (1 - np.clip(a / .02 + 1, 0, 1)) + np.array([10, 34, 70.]) * np.clip(a / .02 + 1, 0, 1)); so.extend(held(sw, Mh)); fx.extend(look.fx(Mh, t))
            if a >= 0:
                e = np.clip(a / .13, 0, 1); cl = np.clip((a - 1.45) / .55, 0, 1); nd = {}
                for k in range(NC): q = k / NC; o = np.clip((e - q) * NC * .8, 0, 1); nd[f'C{k}'] = G.trs(sp.nodes[f'C{k}'] - [0, 0, 4 * np.clip(cl * 1.5 - .5 * q, 0, 1)], None, max(.002, o))
                if cl < 1: fx.append((sp, G.trs([0, 40, 0]), t, (1.25 * np.exp(-a * 2.2) + .5) * (1 - cl), nd)); li += [(np.array([0, y_, 24.]), c * (1.5 * np.exp(-a * 2.6) + .35) * (1 - cl)) for y_ in (140, 330, 540)]
                for y_, z_ in ((230, 1.0), (520, .8)):
                    g = G.grown(a, 0, .22, .45, 1.2)
                    if g: fx.append((ht, G.trs([0, y_, 20], G.rotz(y_), g[0] * z_), t, g[1], None)); li.append((np.array([0, y_ - 40, 60.]), c * 3 * g[1]))
            for x in S:
                if x.t < 2.2: fx.append((stn, np.eye(4), t, 1., x.nodes()))
            for i, z in enumerate(Z):
                p, j, y = st[i], 0, G.rotz(np.pi - np.arctan2(st[i][0], st[i][1]) * .6); b = a - (.01 + st[i][1] / 640 * .10)
                if b > 0 and abs(st[i][0]) < 120: sd = -1 if st[i][0] < 0 else 1; p, j = G.hurl(st[i], np.array([sd * 1.0, .35, 0]), b, 260 + 30 * (i % 3), 370 + 25 * (i % 2)); lean = -j; dv = np.array([sd * 1.0, .35, 0]); dv /= np.linalg.norm(dv); axr = np.cross([0, 0, 1.], dv); K_ = np.array([[0, -axr[2], axr[1]], [axr[2], 0, -axr[0]], [-axr[1], axr[0], 0]]); y = (np.eye(3) + np.sin(lean) * K_ + (1 - np.cos(lean)) * K_ @ K_) @ y
                elif b > 0: p = st[i] + np.array([14, 6, 0]) * (1 - np.exp(-b * 5)); y = y @ G.tilt(.16 * np.exp(-b * 2.5) * min(1, b * 14))
                so.extend(G.body(z, G.trs(p, y))); sh.append((p[0], p[1], 34 + 30 * abs(j), .75 * max(.2, 1 - p[2] / 120)))
            return sc.frame(so, fx, P, li, G.kick(ev, tk), tk, sh)
        while t < END:
            acc = None; ns = speed == 1 and .58 < t < .80; sub = 9 if ns else 3; dt = speed / G.FPS / sub; tk = t + speed / G.FPS
            for _ in range(sub):
                t += dt
                if once('f', .20): reel.snd('long_fall', 1.0, 0 if speed == 1 else .55)
                if once('s', T1):
                    reel.snd('long_slam', 1.15); ev.append((t, .060, 4.4)); G.once(P, 'long_dust', G.trs([0, 40, 0]), .8); S += [G.Stones(np.array([0, y_, 0.]), v_, q_) for y_, v_, q_ in ((170, 300, 4), (360, 340, 7), (560, 300, 11))]
                if once('c', T1 + .46): G.once(P, 'long_crumble', G.trs([0, 40, 0]), .8)
                if .25 < t < T1 + .40: ang = fall_angle(t); M = pose(np.array([0, np.cos(ang), np.sin(ang)]), np.array([0, np.sin(ang), -np.cos(ang)]), np.array([0, 130 - 90 * np.clip((t - .62) / .17, 0, 1), 60 - 44 * np.clip((t - .62) / .17, 0, 1)])); P.emit(lb.ps, M, 0, dt * smooth((t - .22) / .36))
                P.step(dt); [x.step(dt) for x in S]
                if ns and reel.need(): I = draw(tk); acc = I.astype(np.float32) if acc is None else acc + I
            if not reel.need(): reel.add(None); continue
            I = (acc / sub).astype(np.uint8) if acc is not None else draw(tk); reel.add(G.label(I, 'Long Cut - Tier II, heavy attack', f'a giant blade of shadow through everything ahead ({cap})'))
    reel.end()


def doom():
    G = rig(); dw = G.Model('doom_wake'); sw = the_sword(G); look = Look(G); reel = G.Reel('doom'); c = np.array(COLD); sc = G.Scene((0, -46, 122), (12, 60, 112), 58); P = G.Parts(2); t = 0.; sub = 3; dt = 1 / G.FPS / sub; ev = []; fired = set(); Z = [G.zombie(30, 1)]; st = np.array([-70., 210, 0]); T1 = 1.0
    def once(k, w):
        if t >= w and k not in fired: fired.add(k); return True
    while t < 5.2:
        for _ in range(sub):
            t += dt; br = np.sin(t * 1.7); M = pose(np.array([-.20 + .02 * br, .34, 1.]), np.array([.92, -.25 + .3 * np.sin(t * .8), .2]), np.array([22 + .6 * np.sin(t * 1.1), 26, 92 + 1.0 * br]))
            if once('k', .55): reel.snd('shade_cut_2', .5); G.once(P, 'shade_smoke', G.trs(st + [0, -14, 88]), .7); ev.append((t, .008, 10))
            if once('t', T1): reel.snd('doom_toll', 1.15); G.once(P, 'doom_burst', M); ev.append((t, .030, 5)); reel.snd('doom_loop', .55, .5, 3.6)
            q = t - T1; on = np.clip(q / .3, 0, 1)
            if q > 0: P.emit(dw.ps, M, 0, dt * (.55 + 1.2 * np.exp(-q * 2)))
            else: P.emit(look_ps(), M, 0, dt)
            P.step(dt)
        if not reel.need(): reel.add(None); continue
        q = t - T1; fl = 0 if q < 0 else np.exp(-q * 2.6) * (.8 + .2 * np.sin(q * 40)); fx = look.fx(M, t, (.45 if q < 0 else .7 + 1.0 * fl), .35 if q < 0 else .40 + .7 * fl); so = held(sw, M); li = [((M @ np.array([0, 40, 8, 1]))[:3], c * (.10 if q < 0 else .30 + 1.6 * fl)), ((M @ np.array([-20, 20, -10, 1]))[:3], c * (.05 if q < 0 else .15 + .8 * fl))]
        if q > 0: fx.append((dw, M, t, min(1, q * 6) * (.6 + .7 * fl), None))
        p, j = st, 0
        if t > .55: p, j = G.hurl(st, np.array([-.3, 1., 0]), t - .55, 220, 260); j = -j
        so += G.body(Z[0], G.trs(p, G.rotz(np.pi - .3) @ G.tilt(j))); sh = [(p[0], p[1], 34 + 30 * abs(j), .75 * max(.2, 1 - p[2] / 120))]
        reel.add(G.label(sc.frame(so, fx, P, li, G.kick(ev, t), t, sh), 'Doom - Legendary', 'the 15th kill: the sword wakes, and stays lit until your next shout'))
    reel.end()


_lp = None
def look_ps():
    global _lp
    if _lp is None: _lp = json.loads((D.WORK / 'doom_psys.json').read_text()); _lp = [dict(q, P=q['P'][:200]) for q in _lp if '_f_' not in q['name']]
    return _lp


if __name__ == '__main__': {'models': models, 'after': after, 'long': long, 'doom': doom}[sys.argv[1]]()
