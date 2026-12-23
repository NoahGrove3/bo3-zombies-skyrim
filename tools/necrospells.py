"""(Noah, Dec 22, 14:27: "1. A") the Necromancer's scythe moves remade to the Doomcaller's standard - each keeps its idea, its damage and its times; its look and sound are new.

  Death Mark        fx/mark_hooks.nif     three barbed hooks of black bone (nodes H0..H2) that snap into the marked one's chest and hold, their seams burning violet, bound by a tight
                                          thread of soul light;  mark_flash;  mark_leak (particles: its soul seeping out while it is marked)
  Soul Rip          fx/soul_husk.nif      the dead one's own soul - its body in light, torn to a shroud below the ribs - wrenched out by the hooks and dragged to the blade
                    fx/soul_shroud.nif    the tail it streams behind it (nodes S0..);  soul_tear;  soul_shreds, soul_stream (particles)
  Soul-fed Blade    fx/fed_fire.nif       ghost fire rooted all over the scythe's own blade, licking to its point (in the scythe's space);  fed_burst;  fed_embers (particles)
  the summons' rise fx/grave_ground, grave_fire .nif, grave_burst, grave_mist (particles)    the ground split and lit violet, earth thrown, the dead one climbing out

    python3 tools/necrospells.py models | reel scythe | reel fed | reel grave        (STILL=t1,t2 for frames)
soul_husk holds Skyrim's draugr (git-ignored; it ships)."""
import sys, math, shutil
import numpy as np, cv2
import voidlook as V, necrolook as NL
from voidlook import sysd, f2, tube, ribbon, star, core, fx, psys, graft, WHITE, WISP, FIL, ARCT, ROCK
from magespells import tongue, once, hull
ROOT_ = NL.ROOT
VIO, PALE, DEEP, INK = (.55, .20, 1.), (.80, .62, 1.), (.30, .08, .80), (.030, .026, .040)
VL = np.array([.55, .22, 1.]); P_ = 'textures\\CurseOfAlduin\\fx\\'; SFL = P_ + 'soul_flame.dds'; NSH = 9; SGAP = 13.


def tiles():
    a = cv2.imread(str(V.WORK / 'mage_flame.png')).astype(np.float32).max(2) / 255; a = np.clip(a, 0, 1) ** 1.25; x = [0, .22, .5, .8, 1]
    c = np.dstack([np.interp(a, x, q) for q in ([0, .05, .30, .62, .90], [0, .01, .07, .30, .74], [0, .16, .66, 1., 1.])]); NL.WORK, w = V.WORK, NL.WORK; NL.dds(c, V.FXT / 'soul_flame.dds'); NL.WORK = w


def hook(L, i, r):
    """a talon of black bone: thick at its root, bent over, a barb behind its point; a seam of violet down its outer side"""
    n = 22; t = np.linspace(0, 1, n); a = 2.75 * t ** 1.05; R = 12.5; C = np.c_[R * (1 - np.cos(a)) * -1 + 21, t * 0, R * np.sin(a) * 1.25 - 5]     # (from its root out in front, up and over, down into the chest: -x is inward)
    w = np.interp(t, [0, .10, .5, .85, 1], [1.7, 2.7, 2.1, 1.1, .05]); g = np.gradient(C, axis=0); g /= np.linalg.norm(g, axis=1, keepdims=True); up = np.array([0, 1., 0]); o = np.cross(g, up); L.append(f'shape Bone{i} tex={ROCK} color=1,1,1,1 scale=1.0 blend=opaque parent=H{i}'); b = 0; m = 9; ring = []
    for k in range(n):
        for j in range(m + 1): q = 2 * np.pi * j / m; e = 1 + .16 * np.sin(k * 1.9 + j * 2.4); d = (o[k] * np.cos(q) * .8 + up * np.sin(q)); p = C[k] + d * w[k] * e; s = (.10 + .30 * max(0, d @ np.array([.3, -.5, .8])) ** 1.2) * (1 + .35 * np.sin(k * 2.7)); L += ['v %.3f %.3f %.3f %.4f %.4f %.3f %.3f %.3f 1' % (*p, j / m * .5, k / 11, s * 1.02, s * .94, s * 1.05), 'n %.3f %.3f %.3f' % tuple(d)]
    for k in range(n - 1):
        for j in range(m): q = k * (m + 1) + j; c = q + m + 1; L += [f't {q} {c} {c + 1}', f't {q} {c + 1} {q + 1}']
    k0 = 15; b = n * (m + 1); tip = C[k0] + o[k0] * 6.5 - g[k0] * 5
    for v in (C[k0 - 2] + o[k0 - 2] * w[k0 - 2] * .6, C[k0 + 2] + o[k0 + 2] * w[k0 + 2] * .6, C[k0] + up * w[k0] * .7 + o[k0] * w[k0] * .5, C[k0] - up * w[k0] * .7 + o[k0] * w[k0] * .5, tip): L += ['v %.3f %.3f %.3f .2 .3 .20 .19 .22 1' % tuple(v), 'n %.3f %.3f %.3f' % tuple(o[k0])]
    for q in ((0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4)): L.append('t %d %d %d' % tuple(b + z for z in q))
    S = C - o * (w * .74)[:, None]; L.append(f'shape Seam{i} tex={WHITE} color={f2(PALE)},1 scale=1.1 blend=add falloff=1 parent=H{i} pulse=1.3,0.55,1.15'); tube(L, S[1:], w[1:] * .15 + .06, np.interp(t[1:], [0, .1, .9, 1], [0, 1, 1, .4]), lambda i_, q: (.5, .5), 6)
    L.append(f'shape Heat{i} tex={FIL} color={f2(VIO)},1 scale=1.0 blend=add falloff=1 vscroll=0.8 parent=H{i}'); tube(L, S[1:], w[1:] * .55 + .3, np.interp(t[1:], [0, .15, .85, 1], [0, .8, 1, .3]), lambda i_, q: (.3 * i + .4 * q, i_ / 9), 9)


def husk():
    """Skyrim's draugr from the ribs up, in light: its lower half torn away to threads"""
    import glpreview as G; r = np.random.default_rng(4); va = []; P, U, F = [], [], []; g = ''
    A = [None]; real = G.C.buffer                                                 # (glpreview.zombie poses the arms; its vertices are taken as it hands them over)
    keep = []
    class B:
        def __getattr__(s, k): return getattr(real.__self__, k)
        def buffer(s, b, *a, **k): keep.append(np.frombuffer(b, 'f4').reshape(-1, 12).copy()); return real(b)
    C0 = G.C; G.C = B(); G.zombie(-62, 3); G.C = C0
    L = [f'shape Husk tex={WISP} color={f2(VIO)},1 scale=1.9 blend=add rim=1 vscroll=1.6', ]; b = 0; L2 = [f'shape Husk_eyes tex={SFL} color=1,1,1,1 scale=2.4 blend=add falloff=1 vscroll=0.3']; H = keep[1][:, :3] if len(keep) > 1 else keep[0][:, :3]; H = np.concatenate([q[:, :3] for q in keep])
    for k, a in enumerate(keep):
        T = a.reshape(-1, 3, 12); T = T[T[:, :, 2].mean(1) > 40]
        if k == 2: continue
        for v in T.reshape(-1, 12):
            z = v[2]; al = np.clip((z - 46 - 9 * np.sin(v[0] * .5) * np.sin(v[1] * .37 + 1)) / 34, 0, 1) ** 1.2; q = np.array(v[:3]) - [0, 0, 84]; L += ['v %.3f %.3f %.3f %.4f %.4f 1 1 1 %.3f' % (*q, v[0] / 60, z / 55, al), 'n %.3f %.3f %.3f' % tuple(v[9:12])]
        L += [f't {b + 3 * q} {b + 3 * q + 1} {b + 3 * q + 2}' for q in range(len(T))]; b += 3 * len(T)
    for sx in (-1, 1):                                       # (two small flames in its sockets)
        q = H[(np.abs(H[:, 0] - sx * 3.1) < 1.3) & (np.abs(H[:, 2] - 129) < 2.2)]; e = np.array([sx * 3.1, q[:, 1].max() - 1.4, 129.]); t = np.linspace(0, 1, 9); tongue(L2, e - [0, 0, 84] + np.c_[sx * t * 1.5, -3.5 * t ** 2, 5.5 * t], 1.25 * np.interp(t, [0, .2, 1], [.5, 1, .03]), 1 - t ** 2, r.random(), .3, .3, 1, 8, .2)
    fx('soul_husk', L + L2)


def shroud():
    """the torn tail: strips of soul streaming off it, each length on a node so it bends along the way it has come (-y is back)"""
    r = np.random.default_rng(8); L = []; strips = [(r.uniform(0, 6.28), r.uniform(5, 13), r.uniform(1.6, 3.6), r.uniform(.6, 1.), r.uniform(-2.2, 2.2), r.random()) for _ in range(9)]
    for i in range(NSH):
        y = np.linspace(-SGAP, SGAP, 7); s = np.clip((i * SGAP - y) / (NSH * SGAP), 0, 1); over = 1 - np.abs(y) / SGAP; L.append(f'shape Shroud{i} tex={WISP} color={f2(VIO)},1 scale=1.35 blend=add falloff=1 parent=S{i} vscroll=0.7')
        for a, R, w, ln, tw, u in strips:
            q = np.clip(s / ln, 0, 1); an = a + tw * s; rad = R * (1 - .72 * q); C = np.c_[rad * np.cos(an), y, rad * np.sin(an)]; tube(L, C, w * (.5 + .9 * np.sin(np.pi * np.clip(q * .8 + .1, 0, 1))) * (1 - q) ** .5 + .05, over * (1 - q) ** 1.1 * np.clip(s * 14 + .5, 0, 1), lambda i_, p: (u + .3 * p, -(i * SGAP - y[i_]) / 80), 8, .3, int(u * 99))
    fx('soul_shroud', L, [(f'S{i}', 0, -i * SGAP, 0) for i in range(NSH)])


def scythe_blade():
    """points over the scythe's own blade: (point, toward the tip, out from its back)"""
    import sicklelook as S; V_, T_, N_, Gr = S.load_obj(ROOT_ / 'build/necrolook/staff.obj'); f = Gr['MH_headF'].reshape(-1, 3); Q = V_[np.unique(f[:, 0])]; Q = Q[Q[:, 1] > 41]; xs = np.linspace(-40, 1, 34); mid, lo, hi, th = [], [], [], []
    Q = Q[(Q[:, 0] < 2) & (Q[:, 1] > 48 - (Q[:, 0] + 8) * .2)]
    for x in xs: q = Q[np.abs(Q[:, 0] - x) < 1.4]; lo.append(q[:, 1].min()); hi.append(q[:, 1].max()); th.append(q[:, 2].max()); mid.append((lo[-1] + hi[-1]) / 2)
    k = np.ones(5) / 5; sm = lambda a: np.convolve(np.pad(a, 2, 'edge'), k, 'valid'); return xs, sm(np.array(mid)), np.array(lo), np.array(hi), sm(np.array(th))


def fed():
    xs, mid, lo, hi, th = scythe_blade(); r = np.random.default_rng(19); L = []; g = np.gradient(np.c_[xs, mid], axis=0); g = -g / np.linalg.norm(g, axis=1, keepdims=True)      # (toward the tip: -x)
    for nm, tx, n, sc, vs, w0, l0 in (('Fire', SFL, 66, .33, .34, (1.4, 2.8), (9, 24)), ('Fire_hot', SFL, 30, .34, .25, (.6, 1.2), (6, 14))):
        L.append(f'shape {nm} tex={tx} color=1,1,1,1 scale={sc} blend=add falloff=1 vscroll={vs}')
        for k in range(n):
            i = r.integers(1, len(xs) - 1); u = r.uniform(-.92, .92); y = mid[i] + u * (hi[i] - lo[i]) / 2; sd = r.choice([-1, 1]); p = np.array([xs[i], y, sd * (th[i] * (1 - abs(u) * .7) + .1)]); tn, no = np.array([*g[i], 0]), np.array([-g[i][1], g[i][0], 0]); no = no * np.sign(no[1])
            ln = r.uniform(*l0) * (.55 + .45 * np.clip((hi[i] - lo[i]) / 14, 0, 1)); t = np.linspace(0, 1, 13); d = tn * r.uniform(.55, 1.) + no * (r.uniform(.25, .8) if u > -.2 else r.uniform(-.55, .1)) + [0, 0, sd * r.uniform(0, .22)]; d /= np.linalg.norm(d); C = p + d * (ln * t)[:, None] + no * (np.sin(t * 5 + k) * ln * .07 * t)[:, None] + np.array([0, 0, 1.]) * (np.sin(t * 4 + k * 2) * ln * .06 * t)[:, None]
            tongue(L, C, r.uniform(*w0) * np.interp(t, [0, .14, .4, .75, 1], [.4, 1, .85, .4, .02]), np.clip(t * 8 + .3, 0, 1) * (1 - t) ** .6, r.random(), .3, .5, k, 9, .22)
    L.append(f'shape Fire_edge tex={WHITE} color={f2(PALE)},1 scale=1.1 blend=add falloff=1'); C = np.c_[xs, lo, xs * 0]; k = np.ones(5) / 5; C[2:-2, 1] = np.convolve(C[:, 1], k, 'valid'); tube(L, C, np.full(len(xs), .16), np.interp(np.arange(len(xs)), [0, 3, 28, 33], [.4, 1, 1, 0]), lambda i_, q: (.5, .5), 6)
    fx('fed_fire', L); P = np.array([[xs[i], mid[i] + r.uniform(-.45, .45) * (hi[i] - lo[i]), r.uniform(-1, 1)] for i in r.integers(0, len(xs), 260)])
    psys('fed_embers', [sysd('PSYS_ember', 'streak', P, 46, (.55, .2), (.30, .12), (46, 26), 30, VIO, 1., 2.6, (-.7, .7, 0), (.6, .3), (.05, .5), (1, .25)), sysd('PSYS_mist', 'smoke', P, 16, (.8, .2), (7, 2.5), (30, 14), 16, (.17, .07, .30), .30, 1., (-.6, .8, 0), (.4, .2), (.2, .65), (.6, 1.9))])
    # souls bursting into fire along it as it wakes
    L = [f'shape Wake tex={SFL} color=1,1,1,1 scale=.60 blend=add falloff=1 vscroll=0.22']
    for k in range(40): i = r.integers(1, len(xs) - 1); p = np.array([xs[i], mid[i], 0]); d = r.normal(0, 1, 3) * [1, 1, .8] + [-.5, .7, 0]; d /= np.linalg.norm(d); t = np.linspace(0, 1, 12); ln = r.uniform(14, 40); C = p + d * (ln * t)[:, None] + np.cross(d, r.normal(0, 1, 3)) * (np.sin(t * 5) * ln * .10 * t)[:, None]; tongue(L, C, r.uniform(1.4, 3.4) * np.sin(np.pi * (.2 + .8 * t)) + .04, (1 - t) ** .7, r.random(), .3, .5, k, 8, .2)
    fx('fed_burst', L)


def grave():
    r = np.random.default_rng(77); V.ground('grave_ground', VIO, PALE, 92, 77); L = [f'shape Gravefire tex={SFL} color=1,1,1,1 scale=1.0 blend=add falloff=1 vscroll=0.38']
    for k in range(30):
        a = k * 2.399; q = r.uniform(6, 62) ; t = np.linspace(0, 1, 13); h = r.uniform(18, 54) * (1.15 - q / 90); C = np.c_[np.cos(a) * q * (1 - .12 * t) + np.sin(t * 5 + k) * 4 * t, np.sin(a) * q * (1 - .12 * t) + np.cos(t * 4 + k) * 4 * t, h * t - 3]; tongue(L, C, r.uniform(2.2, 5.2) * np.interp(t, [0, .15, .5, 1], [.7, 1, .6, .02]), np.clip(t * 5 + .2, 0, 1) * (1 - t) ** .7, r.random(), .34, .5, k, 9, .24)
    fx('grave_fire', L); D = np.c_[r.normal(0, 24, (220, 2)), np.full(220, 4.)]
    # clods of black earth heaped round the hole
    L = []; [hull(L, f'Clod{k}', r, 22, s, ROCK, 'color=1,1,1,1 scale=1.0 blend=opaque', (.17, .14, .13), flat=(1.2, 1.2, .62), node=f'M{k}') for k, s in enumerate(r.uniform(7, 15, 13))]; fx('grave_mound', L, [(f'M{k}', math.cos(k * .483 + .1) * (36 + 6 * (k % 3)), math.sin(k * .483 + .1) * (36 + 6 * (k % 3)), -1. - (k % 3)) for k in range(13)])
    psys('grave_burst', [sysd('PSYS_dirt', 'streak', D, 900, (.8, .25), (.75, .4), (330, 120), -820, (.20, .16, .13), 1., 1.0, (0, 0, 1), (.5, .3), (.01, .3), (1, .8), .07), sysd('PSYS_dust', 'smoke', D, 210, (1.4, .4), (26, 8), (170, 80), 10, (.13, .115, .11), .55, 1., (0, 0, 1), (.9, .4), (.05, .7), (.5, 2.2), .08), sysd('PSYS_soulspark', 'streak', D, 420, (.7, .25), (.34, .14), (260, 90), -160, VIO, 1., 2.6, (0, 0, 1), (.5, .3), (.02, .5), (1, .25), .08)])
    psys('grave_mist', [sysd('PSYS_mist', 'smoke', D, 26, (1.5, .4), (24, 8), (34, 16), 14, (.16, .06, .30), .42, 1., (0, 0, 1), (.8, .3), (.2, .65), (.6, 1.9)), sysd('PSYS_mote', 'mote', D, 34, (1.2, .4), (.16, .06), (42, 20), 24, VIO, 1., 2.0, (0, 0, 1), (.4, .3), (.1, .5), (1, .3))])


def models():
    r = np.random.default_rng(22); tiles(); L = []; [hook(L, i, r) for i in range(3)]; t = np.linspace(0, 2 * np.pi, 60); C = np.c_[17.5 * np.cos(t), 12.5 * np.sin(t), 2.2 * np.sin(t * 3) + 3]
    for nm, tx, c, sc, R, vs in (('Thread', WHITE, PALE, .9, .16, 0), ('Threadglow', FIL, VIO, 1.1, .85, .6)): L.append(f'shape {nm} tex={tx} color={f2(c)},1 scale={sc} blend=add falloff=1 pulse=1.3,0.5,1.1' + (f' vscroll={vs}' if vs else '')); tube(L, C, np.full(60, R), .6 + .4 * np.sin(t * 5) ** 2, lambda i_, q: (.4 * q, i_ / 12), 7)
    fx('mark_hooks', L, [(f'H{i}', 0, 0, 0) for i in range(3)])
    L = []; star(L, 'Bite_arcs', VIO, 12, 16, 46, 7, r, 2.4, [1, 1, .9]); core(L, 'Bite_core', PALE, 22, 1.7); fx('mark_flash', L)
    B = r.normal(0, 1, (200, 3)) * [9, 7, 16] + [0, 0, 98]
    psys('mark_leak', [sysd('PSYS_leak', 'smoke', B, 11, (1.0, .3), (7.5, 2.5), (22, 10), 34, (.22, .08, .42), .34, 1., (0, 0, 1), (.7, .3), (.2, .65), (.5, 1.7)), sysd('PSYS_leakm', 'mote', B, 20, (.9, .3), (.13, .05), (30, 14), 34, VIO, 1., 2.0, (0, 0, 1), (.5, .3), (.1, .5), (1, .3))])
    husk(); shroud(); L = []; star(L, 'Tear_arcs', VIO, 20, 30, 86, 11, r, 2.6, [1, 1.3, 1]); core(L, 'Tear_core', PALE, 40, 1.7); fx('soul_tear', L)
    D = r.normal(0, 1, (240, 3)) * [10, 8, 20] + [0, 0, 84]
    psys('soul_shreds', [sysd('PSYS_shred', 'streak', D, 900, (.55, .2), (.42, .2), (240, 130), -60, VIO, 1., 2.6, None, None, (.02, .5), (1, .2), .06), sysd('PSYS_puff', 'smoke', D, 150, (.9, .3), (15, 5), (95, 55), 10, (.18, .07, .34), .45, 1., None, None, (.04, .65), (.5, 2.), .07)])
    psys('soul_stream', [sysd('PSYS_st', 'streak', r.normal(0, 7, (120, 3)), 120, (.40, .15), (.26, .10), (60, 40), 0, VIO, 1., 2.4, (0, -1, 0), (.8, .3), (.03, .5), (1, .25)), sysd('PSYS_sm', 'smoke', r.normal(0, 5, (120, 3)), 40, (.55, .2), (9, 3), (40, 20), 8, (.19, .07, .36), .34, 1., None, None, (.1, .6), (.5, 1.8))])
    fed(); grave()


# ------------------------------------------------------------------ the clips
def the_scythe(G):
    import sicklelook as S; W = ROOT_ / 'build/necrolook'; B = ROOT_ / 'build/blendlook/scythe'; V_, T_, N_, Gr = S.load_obj(W / 'staff.obj'); o = []
    for k, f in Gr.items():
        I = f.reshape(-1, 3); a = np.c_[V_[I[:, 0]], T_[I[:, 1]][:, 0], 1 - T_[I[:, 1]][:, 1], np.ones((len(I), 4)), N_[I[:, 2]]].astype('f4'); gr = k.startswith('M4'); d, n = (B / 'staff_grip_d.png', B / 'staff_grip_n.png') if gr else (W / 'staff_d_round.png', W / 'staff_n_round.png'); o.append((G.C.vertex_array(G.LIT, [(G.C.buffer(a.tobytes()), '3f 2f 4f 3f', 'p', 'uv', 'c', 'n')]), G.tex(d), (.62, .60, .66), .12, G.tex(n)))
    shutil.copy(W / 'staff_runeglow.png', V.WORK / 'staff_runeglow.png'); L = [f'shape Runes tex=x\\staff_runeglow.dds color={f2(VIO)},1 scale=1.6 blend=add pulse=2.8,0.35,1.25']; f = np.concatenate([Gr[k] for k in Gr if 'head' in k or 'pommel' in k]).reshape(-1, 3); [L.append('v %.3f %.3f %.3f %.5f %.5f 1 1 1 1' % (*(V_[a] + N_[c] * .05), T_[b][0], 1 - T_[b][1])) for a, b, c in f]; L += [f't {3 * i} {3 * i + 1} {3 * i + 2}' for i in range(len(f) // 3)]; (V.WORK / 'look_scythe.job').write_text('\n'.join(L) + '\n'); return o, G.Model('look_scythe')


def swing(M_, phi, heavy=False, reach=20.):
    """the scythe through a cut: held like a great sword, its blade leading the way it goes; a heavy comes down from over the shoulder"""
    tau = np.radians(20 if not heavy else 62); side = np.array([np.cos(tau), 0, np.sin(tau)]); ax = M_.FWD * np.cos(phi) + side * np.sin(phi); return M_.pose(ax, side * np.cos(phi) - M_.FWD * np.sin(phi), np.array([6., 9, 84 if not heavy else 88]) + ax * reach)
def hold(M_, t): return M_.pose(np.array([-.22 + .012 * np.sin(t * 1.7), .40, 1.]), np.array([.80, .55, .1]), np.array([30., 36, 84 + .7 * np.sin(t * 1.7)]))
def blend(G, A, B, k):
    from scipy.spatial.transform import Rotation as Q, Slerp
    k = float(np.clip(k, 0, 1)); q = Slerp([0, 1], Q.from_matrix([A[:3, :3], B[:3, :3]]))(k).as_matrix(); return G.trs(A[:3, 3] * (1 - k) + B[:3, 3] * k, q)


class Marks:
    """hooks set and pulled, souls dragged out and drunk: the same numbers src/NecroFx.inl uses"""
    FLY = .62
    def __init__(s, R, Z, st): s.R, s.Z, s.st, G = R, Z, st, R.G; s.hk, s.mf, s.hs, s.sh, s.te = (G.Model(n) for n in ('mark_hooks', 'mark_flash', 'soul_husk', 'soul_shroud', 'soul_tear')); import doomshouts as D; s.leak, s.str = D.G_PS(R, 'mark_leak'), D.G_PS(R, 'soul_stream'); s.reset()
    def reset(s): s.m, s.r, s.path, s.drunk = {}, {}, {}, []
    def mark(s, i, t):
        s.m[i] = t; R = s.R; R.reel.snd(f'necro_mark_{i % 2 + 1}', .9); R.ev.append((t, .010, 9)); R.P.emit([dict(q, once=None, rate=300) for q in s.leak if q['kit'] == 'mote'], R.G.trs(s.st[i]), 0, .05)
    def rip(s, i, t): s.r[i] = t; s.path[i] = []; R = s.R; R.reel.snd(f'necro_rip_{i % 2 + 1}', 1. if i == 0 else .75); R.ev.append((t, .024, 7)); once(R, 'soul_shreds', R.G.trs(s.st[i]))
    def head(s, i, t, to):
        a = (t - s.r[i]) / s.FLY; c = s.st[i] + [0, 0, 84]; d = to - c; u = np.clip((a - .30) / .70, 0, 1) ** 2.1; w = np.clip(a / .30, 0, 1); lift = np.array([0, 0, 22]) * np.sin(np.pi * np.clip(a, 0, 1)); return c + d / np.linalg.norm(d) * 26 * (1 - (1 - w) ** 3) * (1 - u) + d * u + lift, u, a
    def step(s, t, dt, to):
        R = s.R
        for i in s.m:
            if i not in s.r or t < s.r[i]: R.P.emit(s.leak, R.G.trs(s.st[i]), 0, dt)
        for i in s.r:
            p, u, a = s.head(i, t, to)
            if 0 <= a < 1: s.path[i].insert(0, p); d = to - p; R.P.emit(s.str, R.G.trs(p, R.G.facing(d / (np.linalg.norm(d) + 1e-6)), 1 - .6 * u), 0, dt)
            elif a >= 1 and R.at(('dr', i), 0): s.drunk.append(t); R.reel.snd(f'necro_drink_{i % 2 + 1}', .8); R.ev.append((t, .010, 9))
    def draw(s, t, fx_, li, to):
        G = s.R.G
        for i, t0 in s.m.items():
            a = t - t0; e = 1 - (1 - np.clip(a / .11, 0, 1)) ** 2; gone = i in s.r and t > s.r[i] + .10; pull = np.clip((t - s.r[i]) / .10, 0, 1) if i in s.r else 0; toy = to - s.st[i]; face = math.atan2(toy[0], -toy[1]) if 1 else 0
            q = G.grown(a, 0, .16, .35, 1.05)
            if q: fx_.append((s.mf, G.trs(s.st[i] + [0, 0, 106]), t, q[1], None)); li.append((s.st[i] + [0, -40, 100], VL * 2.2 * q[1]))
            if a > 0 and not gone:
                nd = {}
                for k in range(3): an = -np.pi / 2 + (-.80, .80, np.pi)[k] + face; R_ = G.rotz(an); d = np.array([np.cos(an), np.sin(an), 0]); nd[f'H{k}'] = G.trs(d * (4 + 44 * (1 - e) + 16 * pull) + [0, 0, (0, -3, 7)[k] + 10 * (1 - e)], R_, 1.)
                fx_.append((s.hk, G.trs(s.st[i] + [0, 0, 106 + .8 * np.sin(t * 2)]), t, 1. * e, nd)); li.append((s.st[i] + [0, -34, 88], VL * .45))
        for i, t0 in s.r.items():
            p, u, a = s.head(i, t, to); q = G.grown(t, t0, .20, .35, 1.1)
            if q: fx_.append((s.te, G.trs(s.st[i] + [0, 0, 86]), t, q[1], None)); li.append((s.st[i] + [0, -50, 90], VL * 3.2 * q[1]))
            if 0 <= a < 1:
                d = to - p; d = d / (np.linalg.norm(d) + 1e-6); w = np.clip(a / .30, 0, 1); k = (1 - .80 * u ** 1.3); yaw = math.atan2(-d[0], d[1]); lean = -.55 * w - .75 * u; R_ = G.rotz(yaw) @ G.tilt(lean); fade = np.clip((1 - a) / .10, 0, 1); fx_.append((s.hs, G.trs(p, R_, k), t, (1.25 if a < .3 else 1.) * fade, None)); li.append((p + [0, -30, 10], VL * 1.1 * fade))
                pts = s.path[i] or [p]; nd = {}; acc = [p]; need = SGAP * k; have = 0; b = p
                for z in pts:
                    L_ = np.linalg.norm(z - b)
                    while L_ > 1e-3 and have + L_ >= need and len(acc) < NSH: acc.append(b + (z - b) * (need - have) / L_); need += SGAP * k
                    have += L_; b = z
                while len(acc) < NSH: acc.append(acc[-1] - (d * .0 + np.array([0, 0, .6])))
                for j in range(NSH): h = acc[max(0, j - 1)] - acc[min(NSH - 1, j + 1)]; n = np.linalg.norm(h); f = G.facing(h / n if n > 1.5 else d); nd[f'S{j}'] = G.trs(acc[j] - np.array([0, 0, 24 * k]) * (1 - u), f, k * (.05 + .95 * w))
                fx_.append((s.sh, np.eye(4), t, .9 * fade, nd))


def reel_scythe():
    import doomshouts as D, doommoves as M_
    R = D.Run('necroscythe'); G = R.G; sw, look = the_scythe(G); st = [np.array(p, float) for p in ([-8, 128, 0], [92, 176, 0], [-120, 250, 0], [40, 420, 0])]; Z = [G.zombie(a, i + 1) for i, a in enumerate((35, 20, 48, 30))]; MK = Marks(R, Z, st); hit1, hit2 = .62, 2.55
    def M(t):
        H = hold(M_, t); out = H
        for t0, hv in ((hit1 - .405, False), (hit2 - .405, True)):
            a = t - t0
            if -.02 < a < 1.5: w = M_.smooth(a / .22) * (1 - M_.smooth((a - .80) / .55)); out = blend(G, H, swing(M_, M_.cut_angle(np.clip(a, 0, .8)), hv), w)
        return out
    for cam, speed, cap in ((0, 1., 'full speed, your view'), (1, .35, 'slowed down, from the side')):
        sc = (G.Scene((0, -34, 130), (0, 200, 84), 60), G.Scene((-420, 40, 150), (0, 170, 78), 46))[cam]; MK.reset(); R.start(sc, 0. if speed == 1 else 2.2, 5 + cam); (MK.m.update({0: 0., 1: 0., 2: 0., 3: 0.}) if cam else None); END = 4.5 if cam == 0 else 3.5
        to = lambda t: (M(t) @ np.array([-20, 60, 0, 1]))[:3]
        def step(t, dt):
            for t0, n in ((hit1 - .405, 1), (hit2 - .405, 2)):
                if R.at(('w', n), t0 + .26): R.reel.snd(f'shade_swing_{n}', .8)
            if cam == 0 and R.at('m', hit1): [MK.mark(i, t + .02 * i) for i in (0, 1)]; R.ev.append((t, .018, 8)); R.reel.snd('shade_cut_1', .35)
            if cam == 0 and R.at('m2', 1.35): [MK.mark(i, t) for i in (2, 3)]
            if R.at('hh', hit2): R.ev.append((t, .032, 6)); R.reel.snd('shade_cut_2', .45)
            for i in range(4):
                if R.at(('r', i), hit2 + .02 + .07 * i): MK.rip(i, t)
            MK.step(t, dt, to(t))
        def draw(t, so, fx_, li, sh):
            m = M(t); so += M_.held(sw, m); fl = sum(np.exp(-(t - q) * 6) for q in MK.drunk if t >= q); fx_.append((look, m, t, .8 + .9 * min(1.5, fl), None)); li.append((to(t), VL * (.35 + 1.4 * min(1.2, fl)))); MK.draw(t, fx_, li, to(t))
            for i, (z, p) in enumerate(zip(Z, st)):
                y, lean = R.wander(i, t); yaw = np.pi - np.arctan2(p[0], p[1]) * .7; k = 0
                for q in ((hit1,) if i < 2 and cam == 0 else ()): a = t - q; k += np.exp(-a * 4) * min(1, a * 25) if a > 0 else 0
                rt = MK.r.get(i, 1e9); a = t - rt
                if a > 0:                                                                       # (its soul wrenched out: arched toward the blade, then it sags; the weakest falls)
                    arch = np.sin(np.pi * np.clip(a / .42, 0, 1)); toward = -p / np.linalg.norm(p[:2]) * 16 * arch; toward[2] = 0
                    if i == 0 and a > .42: R.zed(so, sh, z, p, yaw, rt + .42, p, 70, 90, 0, t)
                    else: R.zed(so, sh, z, p + toward, yaw, None, None, 0, 0, .34 * arch - .10 * np.clip((a - .4) * 3, 0, 1), t)
                else: R.zed(so, sh, z, p + [y, 20 * k, 0], yaw, None, None, 0, 0, lean - .34 * k, t)
        R.play('Death Mark, then Soul Rip', cap, speed, END, step, draw, fast=((hit1 - .12, hit1 + .1), (hit2 - .12, hit2 + .1)))
    R.reel.end()


def reel_fed():
    import doomshouts as D, doommoves as M_
    R = D.Run('soulfed'); G = R.G; sw, look = the_scythe(G); ff, fb = G.Model('fed_fire'), G.Model('fed_burst'); em = D.G_PS(R, 'fed_embers'); st = [np.array(p, float) for p in ([-8, 128, 0], [96, 190, 0], [-140, 330, 0])]; Z = [G.zombie(a, i + 1) for i, a in enumerate((35, 20, 48))]; MK = Marks(R, Z, st); IG = .95; cuts = (2.0, 3.05)
    def M(t):
        H = hold(M_, t); up = M_.pose(np.array([-.05, .50, 1.]), np.array([.95, .25, 0]), np.array([20., 44, 90.])); H2 = blend(G, H, up, M_.smooth((t - .35) / .4) * (1 - M_.smooth((t - 1.35) / .4))); out = H2
        for n, h in enumerate(cuts):
            a = t - h + .405
            if -.02 < a < 1.05: w = M_.smooth(a / .22) * (1 - M_.smooth((a - .62) / .42)); out = blend(G, H2, swing(M_, M_.cut_angle(np.clip(a, 0, .8))), w)
        return out
    for cam, speed, cap in ((0, 1., 'full speed, your view'), (1, .4, 'slowed down, close')):
        sc = (G.Scene((0, -34, 130), (0, 200, 84), 60), G.Scene((-70, -40, 148), (4, 66, 132), 46))[cam]; MK.reset(); R.start(sc, 0. if cam == 0 else .55, 5 + cam); END = 5.4 if cam == 0 else 1.9; OUT = 4.7
        tip = lambda t, q=(-18, 60, 0): (M(t) @ np.array([*q, 1.]))[:3]
        def step(t, dt):
            if R.at('ig', IG - .29): R.reel.snd('necro_fed', 1.)
            if R.at('fl', IG): R.ev.append((t, .030, 5)); R.P.emit([dict(q, rate=q['rate'] * 60, speed=(q['speed'][0] * 3, q['speed'][1] * 3)) for q in em if q['kit'] == 'streak'], M(t), 0, .05)
            if R.at('lp', IG + .4): R.reel.snd('necro_burn', .55, 0, OUT - IG - .4 if cam == 0 else 1.)
            if IG < t < OUT: R.P.emit(em, M(t), 0, dt)
            for n, h in enumerate(cuts):
                if cam == 0:
                    if R.at(('w', n), h - .15): R.reel.snd(f'shade_swing_{n + 1}', .8)
                    for i in ((0, 1), (0, 1))[n]:
                        if R.at(('x', n, i), h + .02 + .05 * i): MK.m[i] = t - .2; MK.path.pop(i, None); R.fired.discard(('dr', i)); MK.rip(i, t); R.ev.append((t, .022, 7)); R.reel.snd('shade_cut_1', .3)
            MK.step(t, dt, tip(t))
        def draw(t, so, fx_, li, sh):
            m = M(t); so += M_.held(sw, m); a = t - IG; on = np.clip(a / .16, 0, 1) * np.clip((OUT - t) / .5, 0, 1); fx_.append((look, m, t, .9 + 1.2 * on, None)); li.append((tip(t), VL * (.35 + 1.5 * on * (.88 + .12 * np.sin(t * 27) * np.sin(t * 17)) + 3 * np.exp(-max(0, a) * 6) * (a > 0))))
            if on > 0: fx_.append((ff, m, t, on * (1 + .6 * np.exp(-a * 4)), None))
            q = G.grown(t, IG, .32, .5, 1.25)
            if q: c = np.array([-16., 60, 0]); fx_.append((fb, m @ G.trs(c * (1 - q[0]), None, q[0]), t, q[1], None))
            for k in range(7):                                                                  # (the souls it has taken, coming off the ground round you and into the blade)
                t0 = IG - .62 + .045 * k; u = (t - t0) / .55
                if 0 < u < 1: c = tip(t); s0 = np.array([np.cos(k * .9 + .5) * 110, 70 + np.sin(k * .9 + .5) * 70, 6.]); at = lambda q: (lambda e, w: s0 * (1 - e) + c * e + np.array([np.cos(w * 2) * 26, np.sin(w) * 10, np.sin(w * 2) * 20 + 14]) * (1 - e) * min(1, q * 3))(q ** 1.8, k * .9 + 2.6 * q); nd = {}; z_ = [at(max(0, u - .030 * (1 - .62 * u) * j)) for j in range(NSH)]; dd = lambda j: z_[max(0, j - 1)] - z_[min(NSH - 1, j + 1)]; kk = .55 * (1 - .45 * u); [nd.__setitem__(f'S{j}', G.trs(z_[j], G.facing(dd(j) / (np.linalg.norm(dd(j)) + 1e-6)) if np.linalg.norm(dd(j)) > .5 else np.eye(3), kk)) for j in range(NSH)]; fx_.append((MK.sh, np.eye(4), t, min(1, u * 5) * min(1, (1 - u) * 8) * 1.3, nd))
            MK.draw(t, fx_, li, tip(t))
            for i, (z, p) in enumerate(zip(Z, st)):
                y, lean = R.wander(i, t); yaw = np.pi - np.arctan2(p[0], p[1]) * .7; k = sum(np.exp(-(t - h) * 4) * min(1, (t - h) * 25) for h in cuts if t > h) if i < 2 and cam == 0 else 0; f = cuts[1] + .3
                if i == 0 and cam == 0 and t > f: R.zed(so, sh, z, p, yaw, f, p, 110, 150, 0, t)
                else: R.zed(so, sh, z, p + [y, 22 * k, 0], yaw, None, None, 0, 0, lean - .34 * k, t)
        R.play('Soul-fed Blade', cap, speed, END, step, draw, fast=tuple((h - .12, h + .1) for h in cuts) if cam == 0 else ())
    R.reel.end()


def reel_grave():
    import doomshouts as D
    R = D.Run('necrorise'); G = R.G; gd, gf, gm = (G.Model(n) for n in ('grave_ground', 'grave_fire', 'grave_mound')); mist = D.G_PS(R, 'grave_mist'); Z = [G.zombie(a, i + 1) for i, a in enumerate((40, 26))]
    for tier, cam, speed, cap in (('one', 0, 1., 'full speed, your view'), ('Legendary, two', 1, .45, 'slowed down, from the side')):
        st = [np.array(p, float) for p in (([10, 250, 0],) if cam == 0 else ([-20, 230, 0], [120, 330, 0]))]; T = [.45, .62]; sc = (G.Scene((0, -34, 130), (4, 250, 66), 54), G.Scene((-250, 20, 105), (30, 270, 52), 46))[cam]; R.start(sc, 0. if cam == 0 else .3, 9 + cam); END = 4.0 if cam == 0 else 2.6
        climb = lambda a: np.interp(a, [0, .16, .40, .52, .95, 1.10, 1.45], [0, .22, .40, .43, .86, .90, 1.])
        def step(t, dt):
            for i, p in enumerate(st):
                if R.at(('s', i), T[i] - .26): R.reel.snd(f'necro_grave_{i + 1}', 1. if i == 0 else .7)
                if R.at(('b', i), T[i]): once(R, 'grave_burst', G.trs(p)); R.S.append(G.Stones(p, 300, 3 + i)); R.ev.append((t, .020, 7))
                if R.at(('c', i), T[i] + .62): R.S.append(G.Stones(p, 170, 13 + i)); R.ev.append((t, .008, 9))
                if T[i] < t < T[i] + 1.7: R.P.emit(mist, G.trs(p), 0, dt)
        def draw(t, so, fx_, li, sh):
            for i, (z, p) in enumerate(zip(Z, st)):
                a = t - T[i]; e = 1 - (1 - np.clip((a + .22) / .24, 0, 1)) ** 3; c = np.clip((a - 2.3) / .6, 0, 1); yw = np.pi * .92 + i * .3
                if a < -.22: continue
                if c < 1: fx_.append((gd, G.trs(p, G.rotz(i * 1.1), (.05 + .95 * e) * (1 - .98 * c * c)), t, (.17 * np.exp(-max(0, a) * 1.1) + .05) * (1 - c), None))
                f = np.clip((a + .02) / .2, 0, 1) * np.clip((1.9 - a) / .8, 0, 1); li.append((p + [0, -30, 34], VL * (1.6 * f * (.88 + .12 * np.sin(t * 25)) + 3 * np.exp(-max(0, a) * 7) * (a > 0))))
                if f > 0: fx_.append((gf, G.trs(p) @ np.diag([1, 1, .1 + .9 * f, 1.]), t, .36 * f, None))
                m = np.clip(a / .12, 0, 1); k = m * (1 - np.clip((a - 2.2) / .7, 0, 1))
                if k > 0: fx_.append((gm, G.trs(p), t, 1., {q: G.trs(n * [.55 + .45 * m, .55 + .45 * m, 1] - [0, 0, 16 * (1 - k)], G.rotz(j), .3 + .7 * m) for j, (q, n) in enumerate(gm.nodes.items())}))
                if a > 0: h = climb(a); lean = -.62 * np.sin(np.pi * np.clip(h, 0, 1)) - .05 * np.sin(a * 11) * (1 - h); y, l0 = R.wander(i, t); R.zed(so, sh, z, p + [3 * np.sin(a * 9) * (1 - h) + y * h, 10 * (1 - h), -138 * (1 - h)], yw + .16 * np.sin(a * 8) * (1 - h), None, None, 0, 0, lean + l0 * h, t)
        R.play('The summoned dead rise' + ('' if cam == 0 else ' - Legendary, two'), cap, speed, END, step, draw)
    R.reel.end()


if __name__ == '__main__':
    a = sys.argv[1:]; {'scythe': reel_scythe, 'fed': reel_fed, 'grave': reel_grave}[a[1]]() if a[:1] == ['reel'] else globals()[a[0]]() if a and a[0] != 'models' else models()
