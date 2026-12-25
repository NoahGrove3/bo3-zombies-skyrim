"""(Noah, Dec 24, 21:36: "Yes everything needs to meet the new standard for all assets in my mod") the heavies of the Tablet and Dragon Priest weapons that still wore the old flat rings, and the
Bone Burst perk, remade to the approved standard. Each keeps what it does, its reach and its numbers; only its look and sound are new.

  keyhammer  Jailor's Keyhammer   chains of real iron lash out of the one you struck, wrap every one of the dead within 6 m and haul them in
  bound      Mace of the Bound    his Oblivion Gate (Nov 29): two black horns break out of the ground ahead with shadowfire turning between them; it drags the dead in for 2 s,
                                  snaps shut and a wall of shadowfire rolls out 5 m, branding them - a branded one bursts when killed
  stomp      Giant's Toe Club     the ground itself jumps: slabs heaved up in rings out to 8 m
  split      Riverstone Halberd   the earth splits in a line ahead and the river comes up through it
  bones      Bone Burst           a fallen summon comes apart: its bones are the shrapnel
  star       Azura's Fallen Star  the star hangs and turns, its crystals circling faster and faster with the dead caught among them, then flies apart
  wail       Grief Blade          hooded mourners stream out of the blade, 10 m, through everything
  gust       Windcutter           three blades of hard air one after another, tearing the ground's grass and dirt along
  fog        Mistblade            a bank of mist rolls out 8 m and stands; the dead wander lost in it
  venom      Sacrifice Knife      the poison boils out of every poisoned one
  toll       Gravebell            the bell itself, cracked and green with age, swings once over the struck

    python3 tools/heavies.py models [name ..] | reel [name ..]      -> assets/fx/.../fx/hv_*.nif, build/blendlook/hv_<name>_reel.mp4"""
import sys, os, numpy as np, voidlook as V, necrolook as NL, magespells as M, acidspells as A, coatspells as Q
from voidlook import sysd, f2, tube, fx, psys, graft, WHITE, WISP, ROCK
from acidspells import solid, rope, glob, bead
from coatspells import OP, throw, puddle, blots, rolls, Z3, solid_tube
_wet = A.wet; DRY = [None]
def dry(N, k=1.):
    """stone, bone, iron, cloth: lit from above, no liquid's glint - `DRY[0]` how much it shines"""
    if DRY[0] is None: return _wet(N, k)
    d = np.clip(N @ A.LD, 0, 1); g = d ** 16 * DRY[0]; e = .26 + .80 * d; return np.clip(np.c_[e + g, e + g, e * 1.03 + g * 1.04] * k, 0, 2.5)
A.wet = dry
P_ = M.P_; T = {k: P_ + f'hv_{k}.dds' for k in ('iron', 'bone', 'water', 'poison', 'bronze', 'crystal', 'shroud')}; SOULF = P_ + 'soul_flame.dds'; TAU = 2 * np.pi
VIO, VIOP = (.52, .16, 1.), (.80, .60, 1.); ROSE, ROSEP = (.95, .30, .85), (1., .78, .96); GRIEF = (.62, .60, .78); MIST = (.44, .52, .60)
DUST = (.30, .265, .22)

def tiles():
    import cv2; n = 1024
    def noise(f, s, g=None): g = g or f; q = np.random.default_rng(s).normal(0, 1, (g, f)).astype(np.float32); q = cv2.resize(np.tile(q, (3, 3)), (3 * n, 3 * n), interpolation=cv2.INTER_CUBIC)[n:2 * n, n:2 * n]; return q / q.std()
    def ramp(x, *st): x = np.clip(x, 0, 1); return np.dstack([np.interp(x, [s[0] for s in st], [s[1][i] for s in st]) for i in range(3)])
    def put(nm, q): q = np.clip(q, 0, 1).astype(np.float32); NL.dds(q, V.FXT / f'hv_{nm}.dds'); cv2.imwrite(str(V.WORK / f'hv_{nm}.png'), (q[..., ::-1] * 255).astype(np.uint8)); cv2.imwrite(f'/tmp/im/hv_{nm}.jpg', cv2.resize((q[..., ::-1] * 255).astype(np.uint8), (384, 384)))
    fine = noise(200, 3) * .5 + noise(420, 4) * .5; mid = noise(28, 5) * .6 + noise(70, 6) * .4; big = noise(6, 7) * .6 + noise(13, 8) * .4
    # iron: forged, dark, hammer-dimpled, worn bright on what rubs, rust eaten into the low places
    ham = np.clip(noise(36, 9), -2, 2); k = np.clip(.36 + .07 * ham + .05 * mid + .035 * fine + .05 * big, 0, 1); q = ramp(k, (0, (.010, .010, .011)), (.35, (.045, .045, .048)), (.6, (.115, .115, .120)), (1, (.42, .42, .43))); ru = np.clip(noise(17, 10) * .5 + noise(60, 11) * .5 - .75, 0, 1)[..., None]; put('iron', q * (1 - ru) + np.array([.085, .034, .014]) * ru * (.7 + .3 * fine[..., None]))
    # old bone: ivory gone brown in its pores and cracks
    gr = noise(60, 12, 7); pore = np.clip(noise(150, 13) - 1.2, 0, 1); cr = np.exp(-(noise(9, 14, 5) / .035) ** 2) * (noise(5, 15) > .2); k = np.clip(.58 + .08 * gr + .07 * big + .04 * fine - .35 * pore - .5 * cr, 0, 1); put('bone', ramp(k, (0, (.030, .018, .010)), (.3, (.130, .088, .052)), (.6, (.380, .310, .220)), (1, (.72, .66, .54))))
    import coatspells as _; a = cv2.imread(str(V.WORK / 'acid_liquid.png'))[..., ::-1].astype(np.float32) / 255; g = a[..., 1]; g = np.clip(g / np.percentile(g, 99.6), 0, 1)
    put('water', ramp(g, (0, (.010, .013, .015)), (.25, (.024, .031, .036)), (.5, (.070, .088, .100)), (.75, (.27, .32, .35)), (1, (1., 1., 1.))))
    put('poison', ramp(g + .04 * mid, (0, (.005, .006, .004)), (.2, (.013, .018, .008)), (.45, (.040, .054, .018)), (.68, (.13, .17, .055)), (1, (.86, 1., .62))))
    ve = np.clip(noise(19, 16) * .45 + noise(70, 17) * .55 + .05, 0, 1)[..., None]; st = noise(40, 18, 5); k = np.clip(.42 + .06 * mid + .05 * fine + .05 * st, 0, 1); br = ramp(k, (0, (.020, .012, .005)), (.4, (.070, .052, .030)), (.7, (.185, .145, .085)), (1, (.70, .54, .28))); put('bronze', br * (1 - ve * .85) + ramp(k, (0, (.010, .022, .018)), (.45, (.048, .105, .085)), (1, (.22, .40, .33))) * ve * .85)
    ly = np.exp(-(noise(7, 19, 4) / .05) ** 2) * .6 + np.exp(-(noise(15, 20, 6) / .04) ** 2) * .4; k = np.clip(.34 + .16 * big + .05 * mid + .5 * ly, 0, 1); put('crystal', ramp(k, (0, (.030, .008, .045)), (.35, (.13, .035, .17)), (.6, (.40, .13, .45)), (1, (1., .80, .98))))
    we = np.sin(np.arange(n)[None] * TAU / 7) * .5 + np.sin(np.arange(n)[:, None] * TAU / 7) * .5; k = np.clip(.40 + .05 * we + .14 * noise(12, 21, 3) + .07 * noise(40, 22, 5) + .03 * fine, 0, 1); put('shroud', ramp(k, (0, (.004, .004, .007)), (.4, (.022, .022, .030)), (.7, (.070, .070, .088)), (1, (.22, .22, .27))))

def slab(L, name, r, w, d, node=None, col=(.46, .46, .48), seedcol=1., tex=ROCK, k=7, top_=None):
    """a broken slab of the ground: its top the size w, d deep, standing with its top at z = 0, every face flat and its own"""
    a = np.sort(np.arange(k) * TAU / k + r.uniform(-.32, .32, k)); q = w * r.uniform(.72, 1.05, k); top = np.c_[np.cos(a) * q, np.sin(a) * q, r.normal(0, d * .06, k)]; mid = top * [.97, .97, 1] + np.c_[r.normal(0, w * .05, (k, 2)), np.full(k, -d * .45) + r.normal(0, d * .08, k)]; bot = top * [.62, .62, 1] + np.c_[r.normal(0, w * .07, (k, 2)), np.full(k, -d) + r.normal(0, d * .12, k)]; u0 = r.random(2)
    L.append(f'shape {name} tex={tex} color=1,1,1,1 scale=1.0 blend=opaque' + (f' parent={node}' if node else '')); b = 0; c0 = top.mean(0) + [0, 0, d * .03]; F = [(c0, top[i], top[(i + 1) % k]) for i in range(k)]
    for A_, B in ((top, mid), (mid, bot)): F += [t for i in range(k) for t in ((A_[i], B[i], B[(i + 1) % k]), (A_[i], B[(i + 1) % k], A_[(i + 1) % k]))]
    F += [(bot.mean(0) - [0, 0, d * .1], bot[(i + 1) % k], bot[i]) for i in range(k)]
    for t in F:
        t = np.array(t); m = np.cross(t[1] - t[0], t[2] - t[0]); m /= np.linalg.norm(m) + 1e-9; s = m * np.sign(m @ (t.mean(0) - [0, 0, -d * .45]) + 1e-9); c = np.array(top_ if top_ is not None and s[2] > .8 else col) * (.50 + .62 * max(0, s[2]) + .22 * s[1] * -1 + .10 * s[0]) * seedcol; ax = np.argsort(np.abs(m))[:2]
        for v in t: L.append('v %.3f %.3f %.3f %.4f %.4f %.3f %.3f %.3f 1' % (*v, *(u0 + v[ax] / 95), *np.clip(c, .03, 1.2)))
        L.append(f't {b} {b + 1} {b + 2}'); b += 3
def cracks(name, R, seed, n=9, w=3.6, line=None, tint=(.006, .005, .005)):
    """the ground broken: black splits, angular, wide at the blow and thinning as they fork, with the earth's own plates tipped up along them (or along y for `line`)"""
    r = np.random.default_rng(seed); dark = [f'shape Dark tex={WHITE} color={f2(tint)},1 scale=1.0 blend=opaque']; b = [0]; ed = []
    def go(p, a, ln, w, deep):
        k = max(5, int(ln / 26)); q = [np.array(p, float)]; a0 = a
        for _ in range(k): a = a0 + r.normal(0, .55) if r.random() < .8 else a; q.append(q[-1] + np.array([np.cos(a), np.sin(a)]) * ln / k * r.uniform(.6, 1.4))
        q = np.array(q); g = np.gradient(q, axis=0); g /= np.linalg.norm(g, axis=1, keepdims=True); sd = np.c_[-g[:, 1], g[:, 0]]; t = np.linspace(0, 1, k + 1); wl, wr = [w * (1 - t) ** .8 * r.uniform(.25, 1.7, k + 1) + .1 for _ in range(2)]
        for i in range(k + 1): dark.extend('v %.3f %.3f 1.5 .5 .5 1 1 1 1' % tuple(x) for x in (q[i] - sd[i] * wl[i], q[i] + sd[i] * wr[i]))
        for i in range(k): j = b[0] + 2 * i; dark.extend((f't {j} {j + 1} {j + 3}', f't {j} {j + 3} {j + 2}'))
        b[0] += 2 * (k + 1); ed.extend((q[i], sd[i], wl[i], wr[i]) for i in range(k))
        if deep: [go(q[j], a0 + r.choice([-1, 1]) * r.uniform(.5, 1.1), ln * .45, w * .55, deep - 1) for j in range(1, k) if r.random() < .5]
    if line: [go((r.normal(0, 4), y), np.pi / 2 + r.normal(0, .1), 170, w, 2) for y in np.arange(20, line - 60, 105)]
    else: [go((0, 0), k * TAU / n + r.normal(0, .16), R * r.uniform(.7, 1.02), w, 2) for k in range(n)]
    L = list(dark)
    for i in r.permutation(len(ed))[:min(len(ed), 70)]:
        q, sd, wl, wr = ed[i]; s = r.choice([-1, 1]); z = r.uniform(3, 9); c = q + sd * s * ((wl if s < 0 else wr) + z * .8); K = []; slab(K, 'Plate', r, z, r.uniform(2, 4), None, (.13, .115, .095)); tl = r.uniform(.1, .45)
        for l in K:
            if l.startswith('shape'):
                if not any(x.startswith('shape Plate') for x in L): L.append(l); b[0] = 0
            elif l.startswith('v '): x = l.split(); v = np.array([float(e) for e in x[1:4]]); u = v[0] * sd[0] * s + v[1] * sd[1] * s; L.append('v %.3f %.3f %.3f %s' % (v[0] + c[0], v[1] + c[1], v[2] + 2.2 - u * np.sin(tl), ' '.join(x[4:])))
            else: x = l.split(); L.append(f't {int(x[1]) + b[0]} {int(x[2]) + b[0]} {int(x[3]) + b[0]}')
        b[0] += sum(l.startswith('v ') for l in K)
    fx(name, L)
def dustwall(name, R, k, sp, size, tint=DUST, al=.55, n=14, life=(1.4, .4)):
    r = np.random.default_rng(3); psys(name, [sysd(f'PSYS_roll{q}', 'smoke', np.array([np.cos(a), np.sin(a), 0]) * R + r.normal(0, 1, (50, 3)) * [9, 9, 3] + [0, 0, 10], k / n, life, (size, size * .3), sp, 12, tint, al, 1., (np.cos(a), np.sin(a), .12), (.32, .2), (.05, .8), (.45, 2.3), once=.08) for q in range(n) for a in (q * TAU / n + .1,)])

# ------------------------------------------------------------------ the Jailor's chains
LINK = 21.0; NL_ = 26; JADE = (.22, 1., .42)   # (heavy links, and his Keyhammer's own green light in the iron)
def keyhammer():
    """one link of forged iron, on nodes laid along the chain (every other one turned a quarter); the hook at its end; the shackle that locks on"""
    def link(L, nm, o, s=1., tw=0.):
        t = np.linspace(0, TAU, 29); c, s_ = np.cos(t), np.sin(t); y = np.sign(s_) * np.clip(np.abs(s_) * 1.5, 0, 1) ** .8 * 0 + s_ * 4.2 + np.sign(s_) * np.minimum(1, np.abs(s_) * 2.2) * 4.4; x = c * 5.0; C = np.c_[x, y, x * 0] * s; g = np.roll(C, -1, 0) - np.roll(C, 1, 0); g[0] = g[-1] = C[1] - C[-2]; g /= np.linalg.norm(g, axis=1, keepdims=True); u = np.tile([0, 0, 1.], (29, 1)); w = np.cross(g, u); b = np.linspace(0, TAU, 11); R = 1.75 * s * (1 + .06 * np.sin(t * 3))
        P = C[:, None] + (w[:, None] * np.cos(b)[None, :, None] + u[:, None] * np.sin(b)[None, :, None]) * R[:, None, None]; Rt = np.array([[np.cos(tw), 0, np.sin(tw)], [0, 1, 0], [-np.sin(tw), 0, np.cos(tw)]]); solid(L, nm, P @ Rt.T, (np.linspace(0, .22, 11)[None] + tw, t[:, None] / TAU * .8), 1.25, flip=True, tex=T['iron'], opt=o)
    L = []; [link(L, f'Link{k}', OP(2.0) + f' parent=S{k}', 1.62, (k % 2) * np.pi / 2 + .22 * np.sin(k * 2.1)) for k in range(NL_)]
    for k in range(NL_): t = np.linspace(0, TAU, 25); tw = (k % 2) * np.pi / 2 + .22 * np.sin(k * 2.1); y = np.sin(t) * 4.2 + np.sign(np.sin(t)) * np.minimum(1, np.abs(np.sin(t)) * 2.2) * 4.4; x = np.cos(t) * 5.; C = np.c_[x * np.cos(tw), y, -x * np.sin(tw)] * 1.62; L.append(f'shape Seam{k} tex={WISP} color={f2(JADE)},1 scale=1.5 blend=add falloff=1 vscroll=.8 parent=S{k}'); tube(L, C * .80, np.full(25, .95), np.ones(25), lambda q, u: (u * .5, q * .06), 7)
    fx('hv_chain', L, [(f'S{k}', 0, k * LINK, 0) for k in range(NL_)])
    # (its hook: a barbed iron claw)
    L = []
    for k in range(3): a = k * TAU / 3; t = np.linspace(0, 1, 22); C = np.c_[np.cos(a) * 11 * np.sin(t * 2.7), 4 + 24 * t - 17 * t ** 2.6, np.sin(a) * 11 * np.sin(t * 2.7)]; rope(L, 'Hook', C, 2.3 * (1 - t ** 1.6) + .08, k, 9, 1.25, tex=T['iron'], opt=OP(2.0)); rope(L, 'Hook', C[13] + np.linspace(0, 1, 8)[:, None] * [-np.cos(a) * 1, 8, -np.sin(a) * 1], 1.1 * (1 - np.linspace(0, 1, 8)) + .05, k + 4, 7, 1.2, tex=T['iron'], opt=OP(2.0))
    fx('hv_hook', L); r = np.random.default_rng(9); cracks('hv_crack_small', 120, 31, 8, 4.5)
    psys('hv_ironspark', [sysd('PSYS_sp', 'streak', r.normal(0, 4, (120, 3)), 1100, (.55, .2), (.34, .12), (420, 190), -820, (1., .62, .26), 1., 1.7, fade=(.02, .4), scale=(1, .3), once=.05), sysd('PSYS_du', 'smoke', r.normal(0, 8, (80, 3)), 90, (.8, .2), (13, 4), (70, 30), 8, DUST, .42, 1., fade=(.08, .7), scale=(.5, 2.1), once=.07)]); dustwall('hv_dust_small', 26, 620, (420, 190), 19, al=.42, life=(1.0, .3))
# ------------------------------------------------------------------ the brand of the Bound
def bound():
    r = np.random.default_rng(41); R0 = 420.; L = []
    # a wall of shadowfire, knee to waist high, on the ring of the slam's reach: its tongues lean back as it rolls
    def tongues(L, nm, n, R, h0, h1, seed, par=None, wd=.17, lean=.25, k_=.30):
        r = np.random.default_rng(seed)
        for m in range(3):
            L.append(f'shape {nm}{m} tex={SOULF} color=1,1,1,1 scale={k_ * (1.25, 1.05, 1.4)[m]:.2f} blend=add falloff=1 vscroll={(.55, .72, .47)[m]} pulse={.31 + .11 * m},.72,1.12' + (f' parent={par}' if par else ''))
            for k in range(m, n, 3): a = k * TAU / n + r.normal(0, .02); h = r.uniform(h0, h1); t = np.linspace(0, 1, 13); ph = r.uniform(0, 6); d = np.array([np.cos(a), np.sin(a), 0]); sd = np.array([-d[1], d[0], 0]); q = R * r.uniform(.965, 1.03); C = d * (q - lean * h * t ** 1.5)[:, None] + sd * (np.sin(t * 5 + ph) * .13 * h * t)[:, None] + Z3 * (h * t - 2)[:, None]; M.tongue(L, C, h * wd * np.interp(t, [0, .12, .35, .7, 1], [.7, 1., 1, .5, .02]), np.interp(t, [0, .1, .45, 1], [.2, .9, 1, 0]), r.random(), (.55, .72, .47)[m], .55, k + 50 * m, 10, .2)
    tongues(L, 'Wall', 150, R0, 46, 104, 5, lean=.35); P = np.array([[np.cos(a) * R0 * q, np.sin(a) * R0 * q, z] for q, z in zip(np.linspace(.90, 1.01, 9), [1, 5, 11, 15, 15, 12, 8, 4, 1]) for a in np.linspace(0, TAU, 121)]).reshape(9, 121, 3); solid(L, 'Base', P, (np.linspace(0, 14, 121)[None], np.linspace(0, .5, 9)[:, None]), closed=False, alpha=np.sin(np.pi * np.linspace(0, 1, 9))[:, None] ** .8, blend='add', opt=f'color={f2(VIO)},1 scale=.45 uscroll=3 vscroll=-.7', tex=WISP); fx('hv_bound_wall', L)
    # the brand: shadowfire licking up a body from the feet to the shoulders
    L = []; tongues(L, 'Body', 15, 14, 26, 54, 6, wd=.11, lean=.05, k_=.27); L2 = []
    for k, z in enumerate((36, 62, 86)): tongues(L2, f'Up{k}_', 9, (13, 16, 17)[k], 22, 46, 7 + k, wd=.12, lean=.10, k_=.27); 
    out = []; z = (36, 62, 86); cur = 0
    for l in L2:
        if l.startswith('shape Up'): cur = int(l[8])
        out.append('v %.3f %.3f %.3f %s' % (*[float(x) for x in l.split()[1:3]], float(l.split()[3]) + z[cur], ' '.join(l.split()[4:])) if l.startswith('v ') else l)
    fx('hv_brand', L + out); B = np.c_[r.normal(0, 9, (200, 2)), r.uniform(10, 100, 200)]
    graft('hv_brand', [sysd('PSYS_em', 'mote', B, 60, (.8, .3), (.13, .05), (60, 30), 60, VIO, 1., 1.8, (0, 0, 1), (.4, .2), (.04, .5), (1, .3)), sysd('PSYS_sm', 'smoke', B, 14, (.9, .3), (10, 3), (50, 20), 40, (.075, .050, .115), .42, 1., (0, 0, 1), (.25, .1), (.2, .6), (.5, 2.))])
    # and its end: a body bursting in it
    L = []; r = np.random.default_rng(43)
    for m in range(3): L.append(f'shape Jet{m} tex={SOULF} color=1,1,1,1 scale=.34 blend=add falloff=1 vscroll={(.5, .66, .42)[m]}'); [M.tongue(L, d * (4 + ln * t)[:, None] + sd * (np.sin(t * 4 + k) * ln * .10 * t)[:, None] + Z3 * (ln * .18 * t ** 2)[:, None], ln * .13 * np.interp(t, [0, .15, .45, 1], [.4, 1, .8, .03]), np.interp(t, [0, .08, .5, 1], [.3, 1, .9, 0]), r.random(), .55, .55, k + 90 * m, 10, .2) for k in range(9) for d in [NL_unit(r.normal(0, 1, 3) * [1, 1, .7] + [0, 0, .25])] for sd in [NL_unit(np.cross(d, [.2, .3, .9]))] for ln in [r.uniform(60, 125)] for t in [np.linspace(0, 1, 14)]]
    fx('hv_shadowburst', L); psys('hv_shadowburst_p', [sysd('PSYS_sp', 'mote', r.normal(0, 7, (200, 3)), 1500, (1., .4), (.16, .06), (330, 160), -140, VIO, 1., 1.9, fade=(.02, .45), scale=(1, .3), once=.06), sysd('PSYS_sm', 'smoke', r.normal(0, 12, (120, 3)), 190, (1.3, .4), (22, 7), (150, 70), 16, (.085, .055, .125), .5, 1., fade=(.08, .75), scale=(.5, 2.2), once=.07)])
    cracks('hv_bound_crack', 210, 44, 9, 3.6); dustwall('hv_bound_dust', 40, 1400, (900, 260), 26, (.13, .095, .17), .5)
def gate():
    """the gate itself: two great horns of black iron and stone, barbed on their backs, leaning together over a turning sheet of shadowfire; what it stands in"""
    r = np.random.default_rng(45); L = []; o = OP(1.15); nd = []
    for h, sx in enumerate((-1, 1)):
        nm = f'H{h}'; nd.append((nm, sx * 92, 0, 0)); po = o + f' parent={nm}'; t = np.linspace(0, 1, 44); C = np.c_[sx * (22 * np.sin(t * 2.4) - 78 * t ** 2.4), 6 * np.sin(t * 5 + h), -34 + 262 * t - 26 * t ** 3]; R = 21 * (1 - t) ** .62 * (1 + .09 * np.abs(np.sin(t * 34)) + .06 * np.sin(t * 13 + h)) + .15; rope(L, f'Horn{h}', C, R, h * 3, 15, 1.2, tex=T['iron'], opt=po)
        for k in range(15): i = 4 + k * 2 + r.integers(0, 2); a = r.uniform(-.9, .9) + (np.pi if sx < 0 else 0); d = NL_unit([np.cos(a), np.sin(a) * .9, .55]); u = np.linspace(0, 1, 9); ln = r.uniform(16, 44) * (1 - i / 60); rope(L, f'Horn{h}', C[i] + d * (R[i] * .6 + ln * u)[:, None] + Z3 * (ln * .35 * u ** 2)[:, None], ln * .17 * (1 - u) + .05, k, 8, 1.15, tex=T['iron'], opt=po)
        for k in range(7): a = k * .9 + h; u = np.linspace(0, 1, 9); ln = r.uniform(26, 60); q = NL_unit([np.cos(a), np.sin(a), 1.1]); rope(L, f'Horn{h}', np.array([np.cos(a) * 22, np.sin(a) * 18, -12]) + q * (ln * u)[:, None], ln * .20 * (1 - u) + .05, k + 20, 8, 1.1, tex=T['iron'], opt=po)
        i = np.arange(3, 40); tube_ = f'shape Seam{h} tex={WISP} color={f2(VIO)},1 scale=1.1 blend=add falloff=1 vscroll=-.9 parent={nm}'; L.append(tube_); tube(L, C[i] + np.array([-sx, 0, 0]) * (R[i] * .82)[:, None], R[i] * .30 + .4, np.sin(np.pi * np.linspace(0, 1, len(i))) ** .5, lambda q, u: (u * .5, q * .09), 10)
    fx('hv_gate', L, nd); L = []
    q = np.linspace(0, 1, 22)[:, None]; a = np.linspace(0, TAU, 73)[None]
    for k, (dp, sc, us, vs, tx, cl) in enumerate(((26, .55, 2.2, .8, SOULF, (1, 1, 1)), (15, .5, -1.7, -.55, SOULF, (1, 1, 1)), (34, .65, 3.1, .4, WISP, VIO))): P = np.dstack([np.cos(a) * q * 74 * (1 - .10 * np.sin(a)), dp * (1 - q ** 1.6) * (-1) ** k * np.ones_like(a), 98 + np.sin(a) * q * 104]); solid(L, f'Sheet{k}', P, (a / TAU * 2 + q * 1.3, q * 1.1), closed=False, alpha=(np.sin(np.pi * np.clip(q * .92 + .08, 0, 1)) ** .6) * np.ones_like(a), blend='add', opt=f'color={f2(cl)},1 scale={sc} uscroll={us} vscroll={vs}', tex=tx)
    solid(L, 'Pit', np.dstack([np.cos(a) * q * 62 * (1 - .10 * np.sin(a)), 0 * q * a, 98 + np.sin(a) * q * 92]), (a * 0, q * 0), .02, closed=False, tex=WHITE, opt='color=.004,.002,.008,1 scale=1'); fx('hv_gate_sheet', L); B = np.c_[np.cos(a[0]) * 70, 0 * a[0], 98 + np.sin(a[0]) * 98]
    graft('hv_gate_sheet', [sysd('PSYS_em', 'mote', B, 90, (.7, .3), (.15, .05), (70, 40), 40, VIO, 1., 1.8, None, None, (.04, .5), (1, .3)), sysd('PSYS_sm', 'smoke', B, 26, (.9, .3), (16, 5), (50, 24), 20, (.075, .050, .115), .42, 1., None, None, (.2, .6), (.5, 2.))]); cracks('hv_gate_crack', 170, 46, 9, 4.6)
def NL_unit(v): v = np.asarray(v, float); return v / (np.linalg.norm(v) + 1e-9)
# ------------------------------------------------------------------ the giant's stomp
RINGS = ((95, 9, 34, 40), (210, 15, 42, 46), (335, 21, 46, 44), (460, 26, 44, 36))     # reach, slabs, their size, how high they jump
def stomp():
    r = np.random.default_rng(51); L = []; nd = []
    for q, (R, n, w, _) in enumerate(RINGS):
        for k in range(n): a = k * TAU / n + r.normal(0, .06) + q * .3; d = R * r.uniform(.92, 1.08); nm = f'G{q}_{k}'; nd.append((nm, d * np.cos(a), d * np.sin(a), 0)); slab(L, f'Slab{nm}', r, w * r.uniform(.75, 1.15), r.uniform(20, 32), nm, (.150, .118, .085), top_=(.118, .100, .080), k=9)
    fx('hv_slabs', L, nd); cracks('hv_stomp_crack', 540, 52, 10, 2.5); dustwall('hv_stomp_dust', 60, 3000, (1150, 330), 40, DUST, .55, 18, (1.7, .5))
    psys('hv_stomp_dirt', [sysd('PSYS_dirt', 'smoke', np.c_[r.normal(0, 26, (120, 2)), r.uniform(0, 12, 120)], 260, (1.0, .3), (17, 6), (330, 130), -330, (.20, .165, .13), .62, 1., (0, 0, 1), (.45, .2), (.04, .6), (.5, 1.9), once=.09)])
    psys('hv_slab_dust', [sysd('PSYS_d', 'smoke', np.c_[r.normal(0, 20, (80, 2)), r.uniform(0, 8, 80)], 26, (1.1, .3), (15, 5), (60, 30), 6, DUST, .42, 1., (0, 0, 1), (.7, .3), (.08, .7), (.5, 2.1), once=.08)])
# ------------------------------------------------------------------ the river's split
NS = 14; LNS = 700.
def split():
    r = np.random.default_rng(61); L = []; nd = []
    for k in range(NS):
        y = 48 + k * (LNS - 48) / (NS - 1)
        for s in (-1, 1):
            for j in range(2): nm = f'E{k}_{"ab"[s > 0]}{j}'; x = s * (24 + 26 * j + r.normal(0, 4)); nd.append((nm, x, y + r.normal(0, 9), 0)); slab(L, f'Slab{nm}', r, r.uniform(22, 32) * (1 - .22 * j), r.uniform(22, 34), nm, (.155, .150, .145))
    fx('hv_split_slabs', L, nd); cracks('hv_split_crack', 0, 62, line=LNS, w=9.)
    # the river coming up: a torn curtain of water, sheets and ropes of it, a length on each node
    L = []; nd = []
    for k in range(NS - 1):
        nm = f'W{k}'; nd.append((nm, r.normal(0, 3), 70 + k * (LNS - 70) / (NS - 2), 0)); o = OP(2.3) + f' parent={nm}'
        for q in range(15):
            a = r.uniform(0, TAU); up = r.uniform(.55, 1.15); t = np.linspace(0, 1, 16); h = 120 * up; out = r.uniform(8, 34); C = np.c_[np.cos(a) * (5 + out * t ** 1.4) * 1.1, np.sin(a) * (8 + out * t ** 1.4) + 18 * (r.random() - .5), h * (1.75 * t - .9 * t ** 2.2)]; rope(L, f'Jet{k}', C, r.uniform(1.0, 3.3) * (1 - t) ** .55 * (1 + .3 * np.sin(t * 13 + q)) + .08, q + k * 9, 9, 1.1, tex=T['water'], opt=o)
            for m in range(9): i = r.integers(5, 16); bead(L, f'Jet{k}', C[i] + r.normal(0, 7, 3), .22 + .75 * r.random() ** 2, C[i] - C[i - 1], q * 7 + m, r.uniform(1.1, 2.0))
        solid_tube(L, f'Foam{k}', np.c_[np.zeros(9), np.zeros(9), np.linspace(0, 96, 9)], np.linspace(13, 24, 9), f'color=.70,.78,.84,1 scale=.60 falloff=1 vscroll=-1.4 parent={nm}', al=.7)
    fx('hv_river', L, nd); B = np.c_[r.normal(0, 9, (120, 2)), r.uniform(10, 70, 120)]
    psys('hv_spray', [sysd('PSYS_dr', 'mote', B, 900, (.8, .3), (.17, .07), (240, 110), -640, (.55, .72, .78), .9, 1.1, (0, 0, 1), (.8, .3), (.02, .4), (1, .5), once=.09), sysd('PSYS_mi', 'smoke', B, 70, (1.1, .3), (18, 6), (110, 50), -30, (.30, .36, .38), .40, 1., (0, 0, 1), (.7, .3), (.08, .7), (.5, 2.1), once=.09)])
    puddle('hv_wet', T['water'], 330, 63, lambda X, Y, r: np.exp(-(X / 34) ** 2) * (1.1 + .35 * np.sin(Y / 31) + .25 * np.sin(Y / 13 + X / 9)) * (np.abs(Y) < 318) - .52 + .20 * np.sin(X / 11 + Y / 23), froth=(.5, .62, .66), domes=0, n=61, ext=((-80, 80), (-325, 325)), scale=3.4)
# ------------------------------------------------------------------ bones for shrapnel
NBONE = 30
def bones():
    r = np.random.default_rng(71); L = []; o = lambda k: OP(1.0) + f' parent=N{k}'
    def shaft(k, ln, w, bend=0., knob=1.):   # (a long bone: two heads, a waisted shaft - half of them snapped, a jagged end)
        t = np.linspace(0, 1, 26); y = (t - .5) * ln; sn = k % 3 == 1; R = w * (.62 + .62 * np.exp(-((t - .04) / .10) ** 2) * knob + (.62 * np.exp(-((t - .96) / .10) ** 2) * knob if not sn else 0)); R[0] = .05; R[-1] = .05; b = np.linspace(0, TAU, 17); P = np.zeros((26, 17, 3))
        for i in range(26): lob = 1 + .28 * np.cos(2 * b) * (np.exp(-((t[i] - .04) / .09) ** 2) + (0 if sn else np.exp(-((t[i] - .96) / .09) ** 2))); P[i] = np.c_[np.cos(b) * R[i] * lob + bend * ln * (t[i] - .5) ** 2, np.full(17, y[i]) + (r.uniform(-4, 5, 17) * (i > 22) if sn else 0), np.sin(b) * R[i]]
        P[:, -1] = P[:, 0]; solid(L, f'Bone{k}', P, (b[None] / TAU * .5 + k * .13, t[:, None] * ln / 90), 1.1, flip=True, tex=T['bone'], opt=o(k))
    def rib(k, ln, w): a = np.linspace(-1.1, 1.0, 24); R = ln / 2.1; C = np.c_[np.cos(a) * R - R * .8, np.sin(a) * R, np.sin(a * 1.5) * ln * .07]; u = np.linspace(0, 1, 24); rope(L, f'Bone{k}', C, w * np.interp(u, [0, .06, .2, .9, 1], [.3, 1.25, 1, .7, .1]), k, 9, 1.1, tex=T['bone'], opt=o(k))
    def plate(k, s):   # (a piece of the skull: a curved shard, its broken edge)
        t = np.linspace(0, 1, 12)[:, None]; b = np.linspace(0, TAU, 21)[None]; w = 1 + .22 * np.sin(b * 3 + k) + .13 * np.sin(b * 7 + 2 * k); x, y = t * np.cos(b) * w * s, t * np.sin(b) * w * s * .8; z = -(x ** 2 + y ** 2) / (s * 1.9)
        for f, dz in ((True, 1.1), (False, -.9)): solid(L, f'Bone{k}', np.dstack([x, y, z + dz * (1 - t ** 6)]), (x / 60 + k * .2, y / 60), 1.1 if f else .5, flip=not f, tex=T['bone'], opt=o(k))
    def vert(k, s):
        P, uv = glob((s, s * .72, s), k, .10, 14, 18); solid(L, f'Bone{k}', P, uv, 1.1, flip=True, tex=T['bone'], opt=o(k))
        for q in range(3): a = q * 2.1 + 1.57; t = np.linspace(0, 1, 8); rope(L, f'Bone{k}', np.c_[np.cos(a) * s * (.6 + 1.5 * t), -s * .3 * t, np.sin(a) * s * (.6 + 1.5 * t)], s * .34 * (1 - .6 * t) + .05, q, 7, 1.05, tex=T['bone'], opt=o(k))
    for k in range(NBONE): (shaft(k, r.uniform(26, 44), r.uniform(2.2, 3.2), r.uniform(-.1, .1)) if k < 11 else rib(k, r.uniform(24, 34), 1.35) if k < 20 else plate(k, r.uniform(6, 10)) if k < 25 else vert(k, r.uniform(3.6, 5)))
    fx('hv_bones', L, [(f'N{k}', 0, 0, 0) for k in range(NBONE)]); B = r.normal(0, 1, (240, 3)) * [10, 10, 24]
    psys('hv_bone_puff', [sysd('PSYS_dust', 'smoke', B, 330, (1.2, .4), (22, 8), (230, 100), -8, (.34, .30, .24), .52, 1., fade=(.05, .75), scale=(.45, 2.2), once=.07), sysd('PSYS_soul', 'smoke', B, 120, (1.4, .4), (18, 6), (90, 40), 40, (.20, .11, .34), .5, 1., (0, 0, 1), (.8, .3), (.1, .7), (.5, 2.1), once=.10), sysd('PSYS_chip', 'mote', B, 1500, (1., .3), (.26, .12), (430, 200), -760, (.62, .54, .42), .85, .9, fade=(.02, .3), scale=(1, .7), once=.05), sysd('PSYS_vio', 'mote', B, 500, (1.1, .4), (.13, .05), (220, 110), 30, VIO, 1., 1.8, fade=(.03, .5), scale=(1, .3), once=.08)])
# ------------------------------------------------------------------ Azura's star
NCR = 26
def star():
    """the crystals torn off the star, each a real cut shard on its node; the threads of light they draw; the star's own burst"""
    r = np.random.default_rng(81); L = []; G_ = []
    for k in range(NCR):
        ln, w = r.uniform(11, 26), r.uniform(2.2, 4.6); n = 6; a = np.arange(n) * TAU / n + r.uniform(0, 1); q = w * r.uniform(.8, 1.15, n); lo, hi = -ln * r.uniform(.15, .3), ln * r.uniform(.05, .3); A_ = np.c_[np.cos(a) * q, np.full(n, lo), np.sin(a) * q * .8]; B = np.c_[np.cos(a) * q, np.full(n, hi), np.sin(a) * q * .8]; t0, t1 = np.array([0, -ln * .5, 0]), np.array([0, ln * .62, 0]); b = 0
        L.append(f'shape Cry{k} tex={T["crystal"]} color=1,1,1,1 scale=2.6 blend=opaque parent=C{k}'); G_.append(f'shape Glint{k} tex={WHITE} color={f2(ROSEP)},1 scale=.55 blend=add rim=1 parent=C{k}'); g = 0
        for i in range(n):
            j = (i + 1) % n
            for tr in ((t0, A_[j], A_[i]), (A_[i], A_[j], B[j]), (A_[i], B[j], B[i]), (B[i], B[j], t1)):
                m = np.cross(tr[1] - tr[0], tr[2] - tr[0]); m /= np.linalg.norm(m) + 1e-9; m = m * np.sign(m @ (sum(tr) / 3 * [1, .2, 1]) + 1e-9); c = .45 + .9 * max(0, m @ A.LD) + 1.4 * max(0, m @ A.LD) ** 12 + .25 * abs(m[0])
                for v in tr: L.append('v %.3f %.3f %.3f %.3f %.3f %.3f %.3f %.3f 1' % (*v, v[0] / 24 + k * .17 + i * .1, v[1] / 40, c, c, c)); G_ += ['v %.3f %.3f %.3f .5 .5 1 1 1 1' % tuple(np.array(v) * 1.03), 'n %.3f %.3f %.3f' % tuple(m)]
                L.append(f't {b} {b + 1} {b + 2}'); G_.append(f't {g} {g + 1} {g + 2}'); b += 3; g += 3
    fx('hv_star_shards', L + G_, [(f'C{k}', 0, 0, 0) for k in range(NCR)])
    # threads of its light wound round the knot, one inside another, each its own tilt
    L = []; r = np.random.default_rng(82)
    for k in range(9): R = r.uniform(58, 128); ax = r.normal(0, .35, 2); t = np.linspace(0, r.uniform(2.4, 4.6), 60); a = t + k * .7; C = np.c_[np.cos(a) * R, np.sin(a) * R, R * (np.cos(a) * ax[0] + np.sin(a) * ax[1])]; u = np.linspace(0, 1, 60); al = np.sin(np.pi * u) ** .7; L.append(f'shape Thr{k} tex={WISP if k % 3 else M.P_ + 'void_filament.dds'} color={f2(ROSE if k % 2 else VIO)},1 scale=.8 blend=add falloff=1 vscroll={.5 + .07 * k:.2f}'); tube(L, C, (6.5 if k % 3 else 3.) * al + .1, al * .8, lambda i, q: (q * .5 + k * .1, u[i] * 3), 8); L.append(f'shape Thc{k} tex={WHITE} color={f2(ROSEP)},1 scale=.30 blend=add falloff=1'); tube(L, C, .28 * al + .02, al ** 2, lambda i, q: (.5, .5), 6)
    fx('hv_star_threads', L); B = np.r_[[[np.cos(a) * 200, np.sin(a) * 200, z] for a, z in zip(r.uniform(0, TAU, 300), r.uniform(-60, 60, 300))]]
    L = []; V.star(L, 'Arcs', ROSEP, 26, 70, 190, 15, r, 2.6, [1, 1, .7]); V.core(L, 'Core', ROSEP, 74, 2.0); fx('hv_star_flash', L)
    psys('hv_star_burst', [sysd('PSYS_sp', 'streak', r.normal(0, 8, (160, 3)), 1500, (.8, .3), (.42, .16), (560, 260), -260, ROSEP, 1., 1.9, fade=(.02, .45), scale=(1, .3), once=.07), sysd('PSYS_mo', 'mote', r.normal(0, 16, (200, 3)), 1400, (1.5, .5), (.15, .06), (260, 140), -50, ROSE, 1., 1.8, fade=(.03, .5), scale=(1, .3), once=.09), sysd('PSYS_mi', 'smoke', r.normal(0, 14, (120, 3)), 150, (1.2, .4), (22, 7), (170, 80), 14, (.16, .07, .17), .42, 1., fade=(.08, .75), scale=(.5, 2.1), once=.07)])
    psys('hv_star_dust', [sysd('PSYS_mo', 'mote', r.normal(0, 60, (300, 3)) * [1, 1, .5], 90, (.8, .3), (.13, .05), (70, 40), 10, ROSE, 1., 1.8, fade=(.05, .5), scale=(1, .3)), sysd('PSYS_mi', 'smoke', r.normal(0, 50, (200, 3)) * [1, 1, .4], 26, (1.1, .3), (18, 6), (40, 20), 6, (.13, .06, .15), .30, 1., fade=(.2, .6), scale=(.6, 1.7))])
# ------------------------------------------------------------------ the mourners
def shroud(L, nm, o, seed, H=112., rim=GRIEF):
    """a hooded figure of torn cloth, no face in the hood, its hem streaming away behind (it flies along +y, leaning on it)"""
    r = np.random.default_rng(seed); nt, na = 60, 49; t = np.linspace(0, 1, nt)[:, None]; a = np.linspace(0, TAU, na)[None]; z = H * (1 - t); w = np.interp(t, [0, .012, .035, .07, .12, .17, .24, .34, .55, 1], [.5, 4.2, 7.4, 9.4, 9.9, 8.4, 15.5, 16.5, 17, 25]); fo = 1 + (.03 + .20 * t) * np.sin(a * 7 + seed + 3 * t) + (.02 + .12 * t) * np.sin(a * 13 + 2 * seed - 4 * t); back = -74 * np.clip(t - .30, 0, 1) ** 1.35 - 10 * np.sin(t * 7 + seed) * np.clip(t - .4, 0, 1); x = np.cos(a) * w * fo * np.interp(t, [0, .15, .24, 1], [.9, .9, 1.22, 1.]); y = np.sin(a) * w * fo * .72 + back + 14 * (1 - t) ** 2; hem = r.uniform(0, 1, na); hem[-1] = hem[0]; hem = np.convolve(np.tile(hem, 3), [.25, .5, .25], 'same')[na:2 * na]; zz = z * np.ones_like(a) - 6 + 34 * np.clip(t - .82, 0, 1) / .18 * hem[None]
    P = np.dstack([x, y, zz]); keep = ~((t > .80 + .20 * hem[None]) & (np.sin(a * 9 + seed) > -.2)); fa = np.exp(-(((a - np.pi / 2) / .62) ** 2 + ((t - .088) / .040) ** 2)); P[..., 1] -= 7.5 * fa; solid(L, nm, P, (a / TAU * 2, t * 1.4), 1.3 * 1, closed=True, keep=keep, tex=T['shroud'], opt=o); ce = P[:, :-1].mean(1, keepdims=True); solid(L, nm, ce + (P - ce) * [.93, .93, 1], (a / TAU * 2, t * 1.4), .5, closed=True, keep=keep, flip=True, tex=T['shroud'], opt=o)
    for s in (-1, 1):   # (its arms, thrown forward, the sleeves empty)
        q_ = np.linspace(0, 1, 18); C = np.c_[s * (13.5 - 3 * q_), 3 + 38 * q_, H * .72 - 30 * q_ + 10 * q_ ** 2]; rope(L, nm, C, np.interp(q_, [0, .5, .92, 1], [4.6, 4.6, 6.4, 5.4]) * (1 + .10 * np.sin(q_ * 19 + seed)), seed, 13, 1.2, tex=T['shroud'], opt=o)
        for q in range(4): u = np.linspace(0, 1, 9); C2 = C[-1] + np.c_[(q - 1.5) * 1.8 * (1 + u) + s * u, 15 * u, 1.5 * np.sin(u * 3) - 5 * u ** 2]; rope(L, nm, C2, .75 * (1 - .7 * u), q, 6, 1.0, tex=T['bone'], opt=o)
    solid(L, nm + '_rim', P * 1.02, (a / TAU * 3, t * 1.8), closed=True, keep=keep, alpha=(.35 + .3 * t) * np.ones_like(a), blend='add', opt=f'color={f2(rim)},1 scale=.55 rim=1 vscroll=.8' + (' ' + o.split()[-1] if 'parent' in o else ''), tex=WISP)
    solid(L, nm + '_dark', np.dstack([np.cos(a) * 4.6 * np.linspace(0, 1, 8)[:, None], np.full((8, na), 14 + 2.6), H * .915 + np.sin(a) * 5.6 * np.linspace(0, 1, 8)[:, None]]), (a * 0, np.zeros((8, 1))), .02, closed=False, tex=WHITE, opt='color=0,0,0,1 scale=.01' + (' ' + o.split()[-1] if 'parent' in o else ''))
NM = 9
def wail():
    r = np.random.default_rng(91); L = []; [shroud(L, f'Sh{k}', OP(1.15) + f' parent=M{k}', k + 3) for k in range(NM)]; fx('hv_mourners', L, [(f'M{k}', 0, 0, 0) for k in range(NM)]); B = np.c_[r.normal(0, 9, 200), r.uniform(-70, 5, 200), r.uniform(2, 90, 200)]
    psys('hv_mourn_trail', [sysd('PSYS_tr', 'smoke', B, 46, (1.0, .3), (13, 4), (60, 30), 8, (.095, .092, .125), .46, 1., (0, -1, 0), (.3, .15), (.15, .65), (.5, 2.0)), sysd('PSYS_te', 'mote', B, 30, (.9, .3), (.12, .04), (40, 20), -60, (.60, .62, .85), 1., 1.5, None, None, (.04, .5), (1, .4))])
    dustwall('hv_wail_dust', 40, 1500, (1050, 300), 28, (.12, .117, .15), .5); cracks('hv_wail_crack', 160, 92)
# ------------------------------------------------------------------ hard air
def gust():
    """a blade of air: curved bodies of streaming white over a hard bright lip, no wider than a man is tall; what it tears up with it: turf and stones on nodes"""
    r = np.random.default_rng(101); L = []; a = np.linspace(-1.05, 1.05, 71); u = a / 1.05
    for q in range(16):
        R = 92 - q * 5.2 + r.uniform(-2, 2); a0, a1 = sorted(r.uniform(-1.1, 1.1, 2)) if q > 2 else (-1.08, 1.08); a1 = max(a1, a0 + .7); b = np.linspace(a0, a1, 46); t = np.linspace(0, 1, 46); z = r.uniform(-20, 20) * (q > 1); C = np.c_[np.sin(b) * R, np.cos(b) * R - 92 - 7 * q * np.abs(b) ** 1.6, z + 5 * np.sin(b * 4 + q)]; al = np.sin(np.pi * t) ** .8
        L.append(f'shape Air{q} tex={WISP if q % 3 else M.P_ + "void_filament.dds"} color=.62,.72,.80,1 scale={.75 if q % 3 else 1.1} blend=add falloff=1 vscroll={(-1) ** q * (.16 + .02 * q):.2f}'); tube(L, C, (r.uniform(3.5, 8) if q else 3.) * al + .1, al * (1 if q < 6 else .7), lambda i, p: (p * .6 + q * .13, t[i] * 1.6), 10, .25, q)
    C = np.c_[np.sin(a) * 94, np.cos(a) * 94 - 92, a * 0]; L.append(f'shape Lip tex={WHITE} color=.80,.90,1.,1 scale=.75 blend=add falloff=1'); tube(L, C, 1.0 * (1 - np.abs(u) ** 3) + .05, 1 - np.abs(u) ** 2.2, lambda i, p: (.5, .5), 8); fx('hv_gust', L)
    P = np.c_[np.sin(a) * 80, np.cos(a) * 80 - 92, a * 0]; B = P[r.integers(0, 71, 200)] + r.normal(0, 7, (200, 3)); graft('hv_gust', [sysd('PSYS_st', 'streak', B, 240, (.30, .1), (.42, .14), (620, 240), 0, (.62, .72, .80), 1., 1.0, (0, 1, 0), (.12, .06), (.05, .5), (1, .3)), sysd('PSYS_du', 'smoke', B - [0, 0, 30], 34, (.8, .2), (17, 6), (190, 80), 14, DUST, .40, 1., (0, 1, .1), (.35, .15), (.1, .7), (.5, 2.1))])
    L = []
    for k in range(22):
        nm = f'D{k}'
        if k < 9: slab(L, f'Clod{k}', r, r.uniform(4, 10), r.uniform(4, 9), nm, (.24, .20, .155))
        else:
            for q in range(7): t = np.linspace(0, 1, 8); d = NL_unit([r.normal(0, .5), r.normal(0, .5), 1.]); C = d * (r.uniform(9, 20) * t)[:, None] + np.array([r.normal(0, 2), r.normal(0, 2), -3]) + np.outer(t ** 2, r.normal(0, 4, 3)); rope(L, f'Grass{k}', C, .55 * (1 - t) + .03, q, 5, .9, tex=T['shroud'], opt=f'color=.62,.70,.28,1 scale=5 parent={nm}')
    fx('hv_torn', L, [(f'D{k}', 0, 0, 0) for k in range(22)])
# ------------------------------------------------------------------ the mist
NFG = 7
def fog():
    r = np.random.default_rng(111); q = 520 * np.sqrt(r.random(600)); a = r.uniform(0, TAU, 600); B = np.c_[q * np.cos(a), q * np.sin(a), r.uniform(6, 40, 600)]
    psys('hv_fog', [sysd('PSYS_low', 'smoke', B, 62, (2.4, .6), (50, 16), (30, 16), 3, (.24, .275, .32), .27, 1., None, None, (.3, .6), (.6, 1.6)), sysd('PSYS_mid', 'smoke', B * [.9, .9, 1.2] + [0, 0, 6], 20, (2.2, .5), (38, 12), (44, 20), 8, (.29, .34, .40), .20, 1., None, None, (.3, .6), (.6, 1.7)), sysd('PSYS_mo', 'mote', B * [1, 1, 2], 60, (1.8, .5), (.10, .04), (30, 16), 8, (.62, .74, .88), 1., 1.3, None, None, (.2, .5), (1, .5))])
    dustwall('hv_fog_roll', 50, 1150, (980, 280), 36, (.27, .31, .36), .36, 16, (1.9, .5)); L = []; [shroud(L, f'Gh{k}', OP(.55) + f' parent=M{k}', k + 40, 118., (.55, .70, .86)) for k in range(NFG)]; fx('hv_lost', L, [(f'M{k}', 0, 0, 0) for k in range(NFG)])
# ------------------------------------------------------------------ the poison coming out
def venom():
    r = np.random.default_rng(121); throw('hv_venom_burst', T['poison'], 1211, 58, 165, 82, 3.4, tail=.42, drops=1.3); B = r.normal(0, 1, (260, 3)) * [9, 8, 22]; GR = (.30, .40, .10)
    psys('hv_venom_spray', [sysd('PSYS_dr', 'mote', B, 1300, (1.0, .3), (.24, .10), (420, 200), -880, GR, .8, .55, fade=(.02, .3), scale=(1, .6), once=.07), sysd('PSYS_mi', 'smoke', B, 280, (1.3, .4), (25, 8), (170, 80), -6, (.115, .135, .060), .54, 1., fade=(.08, .7), scale=(.5, 2.1), once=.08)])
    puddle('hv_venom_pool', T['poison'], 96, 1212, blots(46, 96, 7, 22, thr=.5), glow=(.22, .34, .06), froth=(.42, .50, .20), domes=34, bub=(1., 3.6), n=111, scale=4.6, uv=90)
    L = []; hot, glow = [f'shape Vein tex={T["poison"]} color=1,1,1,1 scale=4 blend=opaque'], []   # (before it: the poison standing out in ropes under its skin)
    for k in range(18): sd = 1 if k % 2 else -1; z = np.linspace(r.uniform(30, 60), r.uniform(84, 116), 26); an = k * .72 + np.cumsum(r.normal(0, .15, 26)); R = np.interp(z, [30, 50, 66, 92, 112, 120], [9, 12, 11.5, 16.5, 15.5, 9]); C = np.c_[np.cos(an) * R, np.sin(an) * R * .72 - 1, z]; rope(L, 'Vein', C, .95 * np.sin(np.pi * np.linspace(.02, .98, 26)) ** .5 * (1 + .35 * np.sin(np.arange(26) * 1.1 + k)), k, 7, 1.1, tex=T['poison'], opt=OP(4.2, 'vscroll=.7'))
    fx('hv_venom_veins', L)
# ------------------------------------------------------------------ the bell
def toll():
    """the Gravebell itself as the dead hear it: a temple bell, lathed thick, a crack up its side, verdigris in its bands, its tongue inside; it swings on nothing"""
    r = np.random.default_rng(131); L = []; pr = np.array([(3, 78), (13, 77.5), (22, 74), (27, 67), (29.5, 56), (32, 42), (36, 26), (42, 11), (49, 1), (51, -2.5), (49, -5), (44.5, -3.5), (38.5, 7), (32.5, 25), (28.5, 42), (26, 56), (23.5, 65), (18, 70.5), (3, 73.5)], float); s = np.r_[0, np.cumsum(np.hypot(*np.diff(pr, axis=0).T))]; q = np.linspace(0, s[-1], 86); rr, zz = np.interp(q, s, pr[:, 0]), np.interp(q, s, pr[:, 1]); band = lambda z0, w, h: h * np.exp(-((zz - z0) / w) ** 4) * (q < s[9]); rr = rr + band(60, 1.6, 1.1) + band(54, .8, .8) + band(17, 1.7, 1.3) + band(11, .9, .8); a = np.linspace(0, TAU, 129)
    ck = 1.05 + .10 * np.sin(np.linspace(0, 9, 86)) + .05 * np.sin(np.linspace(0, 31, 86)); P = np.dstack([np.cos(a)[None] * rr[:, None], np.sin(a)[None] * rr[:, None], zz[:, None] * np.ones((1, 129))]); w = np.abs(np.angle(np.exp(1j * (a[None] - ck[:, None])))); keep = ~((w < .030 * np.clip(1.15 - (zz[:, None] + 5) / 58, 0, 1)) & (zz[:, None] < 56)); rel = np.exp(-((zz[:, None] - 36) / 9) ** 4) * (.5 + .5 * np.sign(np.sin(a[None] * 16)) * np.sin(zz[:, None] * .7 + a[None] * 3)) * .8 * (q[:, None] < s[9]); P[..., :2] *= (1 + rel / rr[:, None])[..., None]
    solid(L, 'Bell', P, (a[None] / TAU * 3, q[:, None] / 95), 1.35, flip=True, keep=keep, tex=T['bronze'], opt=OP(1.45)); t = np.linspace(0, 1, 20); rope(L, 'Tongue', np.c_[t * 0, t * 0, 70 - 66 * t] , np.interp(t, [0, .75, .84, .94, 1], [1.7, 2.2, 7.8, 7.2, 1.]), 3, 14, 1.1, tex=T['iron'], opt=OP(3.0))
    for k in range(3): t = np.linspace(0, np.pi, 16); y = (k - 1) * 7.; rope(L, 'Crown', np.c_[np.cos(t) * 9, np.full(16, y), 76 + np.sin(t) * 13], np.full(16, 2.6), k, 10, 1.3, tex=T['bronze'], opt=OP(1.45))
    solid(L, 'Ghost', P * [1.02, 1.02, 1], (a[None] / TAU * 4, q[:, None] / 60), alpha=.7, blend='add', opt='color=.45,.70,.62,1 scale=.7 rim=1 vscroll=1.3', tex=WISP); fx('hv_bell', L)
    B = np.c_[np.cos(np.linspace(0, TAU, 200)) * 46, np.sin(np.linspace(0, TAU, 200)) * 46, r.uniform(-4, 30, 200)]; graft('hv_bell', [sysd('PSYS_fa', 'smoke', B, 30, (1., .3), (12, 4), (26, 12), -20, (.11, .15, .14), .40, 1., None, None, (.2, .6), (.5, 1.8)), sysd('PSYS_mo', 'mote', B, 30, (1., .3), (.11, .04), (40, 20), -30, (.50, .85, .72), 1., 1.4, None, None, (.05, .5), (1, .4))])
    n = 20; psys('hv_toll_dust', [sysd(f'PSYS_h{q}', 'smoke', np.array([np.cos(b), np.sin(b), 0]) * 30 + r.normal(0, 1, (50, 3)) * [14, 14, 2] + [0, 0, 5], 70, (1.0, .3), (13, 4), (760, 60), 10, DUST, .55, 1., (np.cos(b), np.sin(b), .03), (.16, .1), (.04, .75), (.45, 2.0), once=.06) for q in range(n) for b in (q * TAU / n,)]); cracks('hv_toll_crack', 150, 132)
NAMES = ('tiles', 'keyhammer', 'bound', 'gate', 'stomp', 'split', 'bones', 'star', 'wail', 'gust', 'fog', 'venom', 'toll')
if __name__ == '__main__':
    if sys.argv[1] == 'reel': import heaviesreel; [getattr(heaviesreel, a)() for a in sys.argv[2:]]
    else:
        for a in sys.argv[2:] or NAMES: DRY[0] = dict(keyhammer=.55, gate=.35, bones=.12, wail=.05, fog=.05, gust=.05, toll=.6, star=.5).get(a); globals()[a](); print('--', a, flush=True)
