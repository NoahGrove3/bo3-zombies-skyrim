"""(Noah, Dec 9: "Make our own custom flasks" - his picks "I design, you pick", "Mix of both": Skyrim materials with BO3-style bold
shapes and glowing cores) two original designs for each of the six flasks, modelled here from scratch (lathed glass, forged frames,
claws, rings, rails), in our own 4K materials (tools/flasktex.py), each with its glowing core and its tier layers (Build.tiers).

    python3 tools/flaskdesigns.py --turntable <dir> [--clip]     the designs side by side for his pick
    python3 tools/flaskdesigns.py --nif <key>=<A|B> ...          the picked ones written as the game's flasks
"""
import math, pathlib, sys
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import flasks as fl
import flaskvessels as fv
from flaskvessels import Build, TEX4, wrapuv, sub, EL

T = TEX4


def lathe(prof, nc=48, flat=False):
    V, N, UV, F = fl.lathe(prof, nc, flat)
    return dict(V=np.asarray(V, float), N=np.asarray(N, float), UV=np.asarray(UV, float), F=np.asarray(F, int))


def tube(C, r, nr=10, closed=False):
    V, N, UV, F = fl.tube(C, r, nr, closed)
    return dict(V=np.asarray(V, float), N=np.asarray(N, float), UV=np.asarray(UV, float), F=np.asarray(F, int))


def ring(y, R, r, n=48, tilt=None):
    th = np.linspace(0, 2 * np.pi, n, endpoint=False)
    C = np.stack([R * np.cos(th), np.full(n, y), R * np.sin(th)], 1)
    if tilt is not None: C = C @ tilt.T
    return tube(np.vstack([C, C[:1]]), r, 10)


def rot(axis, deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    return {'x': np.array([[1, 0, 0], [0, c, -s], [0, s, c]]), 'y': np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]),
            'z': np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])}[axis]


def xf(s, R=None, t=(0, 0, 0), k=1.0):
    V = s['V'] * k; N = s['N']
    if R is not None: V = V @ R.T; N = N @ R.T
    return dict(s, V=V + np.asarray(t), N=N)


def spike(base, tip, r0):
    """a tapering horn / claw from base to tip (a cone along the line)"""
    base, tip = np.asarray(base, float), np.asarray(tip, float)
    C = np.array([base + (tip - base) * t for t in np.linspace(0, 1, 10)])
    rr = r0 * (1 - np.linspace(0, 1, 10)) ** 0.8 + 0.02
    return tube(C, rr, 8)


def claw(base, a, R, h0, h1, r0, bend=1.0):
    """a curved talon rising from a base ring at angle a, curving in over a ball of radius R (from height h0 to h1)"""
    ts = np.linspace(0, 1, 16)
    ys = h0 + (h1 - h0) * ts
    rad = R * np.sqrt(np.clip(1 - (ys / (R * 1.04)) ** 2, 0.02, 1)) + 0.35 + 0.6 * (1 - ts) * bend
    C = np.stack([rad * math.cos(a), ys, rad * math.sin(a)], 1)
    rr = r0 * (1 - ts * 0.85) + 0.05
    return tube(C, rr, 8)


def frame(b, name, mat, s, tile=3.0, band=False):
    b.add(name, mat, wrapuv(s, tile, band))


def glassbody(b, prof, alpha_key, nc=48, flat=False):
    g = lathe(prof, nc, flat)
    b.mat('glass', T['glass_' + alpha_key], T['glass_n'], spec=2.4, gloss=200, alpha='blend')
    lo, hi = g['V'][:, 1].min(), g['V'][:, 1].max()
    b.add('glass', 'glass', wrapuv(g, hi - lo))
    return g


def core_shell(g, k=0.85, top=0.75):
    lo, hi = g['V'][:, 1].min(), g['V'][:, 1].max()
    inner = dict(g, V=g['V'] * [k, 1, k])
    return sub(inner, inner['V'][inner['F']].mean(1)[:, 1] < lo + (hi - lo) * top)


def mats(b):
    b.mat('cork', *T['cork'], spec=0.2, gloss=12)
    b.mat('iron', *T['iron'], spec=1.4, gloss=70)
    b.mat('brass', *T['brass'], spec=1.8, gloss=90)
    b.mat('bone', *T['bone'], spec=0.6, gloss=30)
    b.mat('stone', *T['stone'], spec=0.4, gloss=20)
    b.mat('knot', *T['knot'], spec=0.8, gloss=40)


def finish(b, H):
    b.lit = [x for x in b.lit if x[1] in b.mats]
    b.fit(H)
    return b


# ------------------------------------------------------------------ the twelve designs
def dragonfire_A(b):
    """Dragon's Heart: a glass globe of molten embers gripped by four dragon-bone talons rising from a bone cup, an iron neck and cork"""
    mats(b)
    R = 6.0
    sph = [(R * math.sin(t), R * math.cos(t) + 0.01) for t in np.linspace(-np.pi / 2, np.pi / 2 * 0.82, 20)]
    g = glassbody(b, sph + [(R * 0.97, 1.7), (R + 2.6, 1.6), (R + 2.9, 1.9)], 'dragonfire')
    liq = wrapuv(core_shell(g, 0.88, 0.62), 6.0)
    b.mat('liquid', T['embers'][0], T['glass_n'], T['embers'][1], (1, 1, 1), 0.0, spec=1.0, gloss=80)
    b.add('liquid', 'liquid', liq)
    frame(b, 'cup', 'bone', lathe([(-R - 1.6, 0.01), (-R - 1.6, 3.2), (-R - 0.6, 3.8), (-R + 0.6, 3.6), (-R + 0.9, 3.0)], 40))
    for i in range(4):
        frame(b, f'talon{i}', 'bone', claw(None, i * np.pi / 2 + np.pi / 4, R, -R + 0.5, R * 0.55, 0.75))
    frame(b, 'neck', 'iron', lathe([(R * 0.95, 1.95), (R + 0.1, 2.15), (R + 1.4, 2.15), (R + 1.6, 1.95)], 32))
    frame(b, 'cork', 'cork', lathe([(R + 2.7, 0.01), (R + 2.7, 1.55), (R + 4.2, 1.7), (R + 4.4, 0.01)], 24), 2.0)
    b.neck = (0, R + 4.6, 0)
    b.tiers(liq, T['embers'][1], b.neck, glass=g)
    return finish(b, 25.0)


def dragonfire_B(b):
    """Brimstone Charge: a squat drum of glass in a riveted iron frame, four bone horns curling off its shoulders, a fuse cap"""
    mats(b)
    H, R = 7.0, 5.2
    g = glassbody(b, [(-H, 0.01), (-H, R * 0.85), (-H + 1.0, R), (H - 1.0, R), (H, R * 0.75), (H + 1.0, 1.8), (H + 2.2, 1.8)], 'dragonfire', 48)
    liq = wrapuv(core_shell(g, 0.88, 0.7), 6.0)
    b.mat('liquid', T['embers'][0], T['glass_n'], T['embers'][1], (1, 1, 1), 0.0, spec=1.0, gloss=80)
    b.add('liquid', 'liquid', liq)
    for y in (-H + 0.4, 0.0, H - 1.2):
        frame(b, f'hoop{y:.0f}', 'iron', ring(y, R + 0.25, 0.42))
    for i in range(6):
        a = i * np.pi / 3
        C = np.array([[(R + 0.3) * math.cos(a), y, (R + 0.3) * math.sin(a)] for y in np.linspace(-H + 0.4, H - 1.2, 8)])
        frame(b, f'rib{i}', 'iron', tube(C, 0.32, 8))
    for i in range(4):
        a = i * np.pi / 2 + np.pi / 4
        base = np.array([(R - 0.4) * math.cos(a), H - 0.8, (R - 0.4) * math.sin(a)])
        tip = base + np.array([math.cos(a) * 2.6, 3.6, math.sin(a) * 2.6])
        frame(b, f'horn{i}', 'bone', spike(base, tip, 0.8))
    frame(b, 'cap', 'iron', lathe([(H + 2.0, 0.01), (H + 2.0, 2.2), (H + 3.2, 2.0), (H + 3.6, 0.9), (H + 4.6, 0.5), (H + 4.8, 0.01)], 24))
    b.neck = (0, H + 5.0, 0)
    b.tiers(liq, T['embers'][1], b.neck, glass=g)
    return finish(b, 24.0)


def storm_cloud_core(b, g, bel, rad):
    for i, (dx, dy, dz, s_) in enumerate(((0, 0.4, 0, 0.62), (-0.45, 0.1, 0.2, 0.5), (0.45, 0.2, -0.2, 0.5), (0.15, 0.8, 0.3, 0.45), (-0.2, 0.7, -0.3, 0.45))):
        b.card(f'cloud{i}', 0, T['cloud'], '1,1,1', 1.0, (dx * rad, bel + dy * rad, dz * rad), rad * s_, extra=' blend=alpha')
    b.card('bolt0', 0, 'CurseOfAlduin\\fx\\alch_shock.dds', '0.75,0.8,1', 2.0, (0, bel - 0.4 * rad, 0), rad * 0.7, flip='16x8 fps=60 phase=0.3')


def storm_A(b):
    """Storm Lantern: a tall capsule of clear glass between forged iron caps, three iron ribs twisting round it, a lightning-rod tip"""
    mats(b)
    H, R = 8.0, 4.6
    g = glassbody(b, [(-H, 0.01), (-H, R * 0.7), (-H + 1.2, R), (H - 1.2, R), (H, R * 0.7), (H, 0.01)], 'storm', 48)
    storm_cloud_core(b, g, 0.8, R)
    frame(b, 'capB', 'iron', lathe([(-H - 1.6, 0.01), (-H - 1.6, R + 0.6), (-H - 0.4, R + 0.8), (-H + 0.6, R * 0.82)], 40))
    frame(b, 'capT', 'iron', lathe([(H - 0.6, R * 0.82), (H + 0.4, R + 0.8), (H + 1.6, R + 0.6), (H + 1.6, 0.01)], 40))
    for i in range(3):
        ys = np.linspace(-H, H, 24); a0 = i * 2 * np.pi / 3
        C = np.stack([(R + 0.45) * np.cos(a0 + ys / H * 1.2), ys, (R + 0.45) * np.sin(a0 + ys / H * 1.2)], 1)
        frame(b, f'rib{i}', 'iron', tube(C, 0.38, 8))
    frame(b, 'rod', 'brass', spike((0, H + 1.5, 0), (0, H + 6.5, 0), 0.55))
    frame(b, 'rodring', 'brass', ring(H + 3.0, 1.0, 0.22))
    b.neck = (0, H + 6.8, 0)
    b.tiers(wrapuv(core_shell(g, 0.8, 0.9), 5.0), T['arcs'], b.neck, glass=g)
    return finish(b, 26.0)


def storm_B(b):
    """Thunder Orb: a faceted glass sphere in two crossed brass gyroscope rings on an iron stem, the storm turning inside"""
    mats(b)
    R = 6.2
    prof = [(R * math.cos(t), R * math.sin(t)) for t in np.linspace(-np.pi / 2, np.pi / 2, 11)]
    prof = [(y, max(r, 0.01)) for r, y in [(p[1], p[0]) for p in prof]]
    prof = [(R * math.sin(t), R * math.cos(t) + 0.01) for t in np.linspace(-np.pi / 2, np.pi / 2, 11)]
    g = glassbody(b, prof, 'storm', 12, flat=True)
    storm_cloud_core(b, g, 0.0, R * 0.8)
    for k, Rm in enumerate((rot('x', 90), rot('z', 90) @ rot('x', 90))):
        frame(b, f'gyro{k}', 'brass', ring(0, R + 0.9, 0.45, 56, tilt=Rm))
    frame(b, 'belt', 'iron', ring(0, R + 0.2, 0.5))
    frame(b, 'stem', 'iron', lathe([(R - 0.6, 1.6), (R + 0.8, 1.9), (R + 2.2, 1.3), (R + 2.6, 0.01)], 24))
    frame(b, 'foot', 'iron', lathe([(-R - 2.4, 0.01), (-R - 2.4, 2.6), (-R - 1.4, 2.2), (-R + 0.4, 1.2)], 24))
    b.neck = (0, R + 2.8, 0)
    b.tiers(wrapuv(core_shell(g, 0.82, 0.95), 5.0), T['arcs'], b.neck, glass=g)
    return finish(b, 24.0)


def draugr_A(b):
    """Barrow Frost: a frost-crusted flask with a long neck, its shoulders in a Nordic knot-work collar, an iron claw foot"""
    mats(b)
    prof = [(-7, 0.01), (-7, 3.8), (-6, 5.4), (-2, 6.0), (1.5, 5.0), (3.5, 2.4), (4.5, 1.6), (9.0, 1.4), (9.6, 1.9)]
    g = glassbody(b, prof, 'draugr')
    lo, hi = -7, 9.6
    b.mat('rime', *T['rime'], spec=2.0, gloss=150, alpha='blend')
    b.add('rime', 'rime', wrapuv(dict(g, V=g['V'] + g['N'] * 0.12), 8.0))
    inner = wrapuv(core_shell(g, 0.84, 0.6), 5.0)
    b.fxmesh('mist', 0, T['wind'], '0.55,0.78,1,1', 0.6, inner['V'], inner['UV'], inner['F'], extra=' vscroll=12')
    frame(b, 'collar', 'knot', lathe([(1.0, 5.45), (1.2, 5.75), (3.4, 2.9), (3.6, 2.5)], 48), band=True)
    for i in range(3):
        a = i * 2 * np.pi / 3
        frame(b, f'claw{i}', 'iron', spike((4.0 * math.cos(a), -5.2, 4.0 * math.sin(a)), (7.6 * math.cos(a), -7.8, 7.6 * math.sin(a)), 0.9))
    frame(b, 'footring', 'iron', ring(-6.4, 4.6, 0.55))
    frame(b, 'cork', 'cork', lathe([(9.4, 0.01), (9.4, 1.5), (11.0, 1.65), (11.3, 0.01)], 24), 2.0)
    frame(b, 'neckring', 'iron', ring(8.6, 1.65, 0.32))
    b.neck = (0, 11.5, 0)
    b.tiers(wrapuv(dict(g, V=g['V'] * [0.9, 1, 0.9]), 8.0), T['rime'][0], b.neck, glass=g)
    return finish(b, 26.0)


def draugr_B(b):
    """Frost Tear: a teardrop of rimed glass hung upside down in an iron Nordic crown, knot-work round its waist"""
    mats(b)
    prof = [(-8, 0.01), (-7, 1.6), (-4, 3.8), (0, 5.4), (3, 5.0), (5.2, 3.0), (6.4, 1.6), (7.4, 1.5)]
    g = glassbody(b, prof, 'draugr')
    b.mat('rime', *T['rime'], spec=2.0, gloss=150, alpha='blend')
    b.add('rime', 'rime', wrapuv(dict(g, V=g['V'] + g['N'] * 0.12), 8.0))
    inner = wrapuv(core_shell(g, 0.84, 0.7), 5.0)
    b.fxmesh('mist', 0, T['wind'], '0.55,0.78,1,1', 0.6, inner['V'], inner['UV'], inner['F'], extra=' vscroll=12')
    frame(b, 'waist', 'knot', lathe([(-0.6, 5.5), (-0.4, 5.75), (1.8, 5.55), (2.0, 5.25)], 48), band=True)
    frame(b, 'crown', 'iron', lathe([(5.4, 3.2), (6.0, 3.6), (7.6, 2.2), (8.0, 1.7)], 32))
    for i in range(6):
        a = i * np.pi / 3
        frame(b, f'tine{i}', 'iron', spike((3.3 * math.cos(a), 6.0, 3.3 * math.sin(a)), (4.4 * math.cos(a), 9.4, 4.4 * math.sin(a)), 0.5))
    frame(b, 'cork', 'cork', lathe([(7.2, 0.01), (7.2, 1.4), (8.8, 1.55), (9.1, 0.01)], 24), 2.0)
    b.neck = (0, 9.4, 0)
    b.tiers(wrapuv(dict(g, V=g['V'] * [0.9, 1, 0.9]), 8.0), T['rime'][0], b.neck, glass=g)
    return finish(b, 24.0)


def aether_crystal_core(b, y, h, w):
    g = fv.load('clutter/soulgem/soulgemblack01.nif')[0]
    cV = (g['V'] - g['V'].mean(0)) * (h / np.ptp(g['V'][:, 1]))
    cV = cV * [w / max(1e-6, np.abs(cV[:, 0]).max()), 1, w / max(1e-6, np.abs(cV[:, 2]).max())]
    cr = wrapuv(dict(g, V=cV + [0, y, 0]), 4.0)
    b.mat('crystal', T['crystal'][0], T['crystal'][2], T['crystal'][1], EL['aetherium'][0], 0.6, spec=2.5, gloss=200)
    b.add('crystal', 'crystal', cr)
    return cr


def aetherium_A(b):
    """Dwemer Cell: a glass cylinder between heavy brass end caps, four brass rails, a floating Aetherium crystal - a Dwemer battery"""
    mats(b)
    H, R = 7.5, 4.4
    g = glassbody(b, [(-H, 0.01), (-H, R), (H, R), (H, 0.01)], 'aetherium', 48)
    for sgn in (-1, 1):
        y0 = sgn * H
        prof = [(y0, R + 0.5), (y0 + sgn * 0.8, R + 1.2), (y0 + sgn * 2.0, R + 1.2), (y0 + sgn * 2.6, R * 0.6), (y0 + sgn * 3.1, 0.01)]
        if sgn < 0: prof = prof[::-1]
        frame(b, f'cap{sgn}', 'brass', lathe(prof, 40))
        frame(b, f'capring{sgn}', 'brass', ring(y0 + sgn * 1.4, R + 1.35, 0.3))
    for i in range(4):
        a = i * np.pi / 2 + np.pi / 4
        C = np.array([[(R + 0.7) * math.cos(a), y, (R + 0.7) * math.sin(a)] for y in np.linspace(-H, H, 6)])
        frame(b, f'rail{i}', 'brass', tube(C, 0.45, 8))
    frame(b, 'terminal', 'brass', spike((0, H + 3.0, 0), (0, H + 5.0, 0), 0.9))
    cr = aether_crystal_core(b, 0.0, H * 1.2, R * 0.45)
    b.neck = (0, H + 5.2, 0)
    b.tiers(cr, T['crystal'][1], b.neck, glass=g)
    return finish(b, 25.0)


def aetherium_B(b):
    """Gyre Lens: a lens of glass set on edge in a thick brass rim with gear teeth, the crystal spinning at its heart, a brass grip below"""
    mats(b)
    R, W = 7.0, 3.4
    prof = [(-W, 0.01), (-W * 0.8, R * 0.55), (-W * 0.35, R * 0.92), (0, R), (W * 0.35, R * 0.92), (W * 0.8, R * 0.55), (W, 0.01)]
    g0 = lathe(prof, 48)
    lens = xf(g0, rot('x', 90))                                     # (the lens stood on edge: its face to the side)
    b.mat('glass', T['glass_aetherium'], T['glass_n'], spec=2.4, gloss=200, alpha='blend')
    b.add('glass', 'glass', wrapuv(lens, 2 * R))
    rim = xf(ring(0, R + 0.4, 0.9, 64), rot('x', 90))
    frame(b, 'rim', 'brass', rim)
    for i in range(24):                                              # (gear teeth round the rim)
        a = i * 2 * np.pi / 24
        p0 = np.array([(R + 1.2) * math.cos(a), (R + 1.2) * math.sin(a), 0]); p1 = p0 * (R + 2.2) / (R + 1.2)
        frame(b, f'tooth{i}', 'brass', spike(p0, p1, 0.45))
    frame(b, 'grip', 'iron', tube(np.array([[0, -R - 1.2, 0], [0, -R - 3.0, 0], [0, -R - 5.6, 0]]), 1.0, 12))
    frame(b, 'pommel', 'brass', lathe([(-R - 6.4, 0.01), (-R - 6.4, 1.4), (-R - 5.4, 1.6), (-R - 5.0, 0.01)], 24))
    cr = aether_crystal_core(b, 0.0, R * 1.0, W * 0.45)
    b.neck = (0, R + 2.4, 0)
    b.tiers(cr, T['crystal'][1], b.neck, glass=lens)
    return finish(b, 24.0)


def void_core(b, y, rad):
    b.card('voidA', 0, T['void'][0], '1,1,1', 1.0, (0, y, 0), rad * 0.9, extra=' blend=alpha')
    b.card('voidB', 0, T['void'][1], '1,1,1', 1.6, (0, y, 0), rad * 0.92)


def gravewell_A(b):
    """Gersh Orb: a black glass sphere bound by two crossed iron bands with studs, four short spikes at the band crossings"""
    mats(b)
    R = 6.4
    g = glassbody(b, [(R * math.sin(t), R * math.cos(t) + 0.01) for t in np.linspace(-np.pi / 2, np.pi / 2, 18)], 'gravewell', 48)
    void_core(b, 0.0, R * 0.85)
    for k, Rm in enumerate((rot('x', 90), rot('z', 90) @ rot('x', 90))):
        frame(b, f'band{k}', 'iron', ring(0, R + 0.25, 0.55, 64, tilt=Rm))
    frame(b, 'belt', 'iron', ring(0, R + 0.2, 0.45, 64))
    for p in ((R, 0, 0), (-R, 0, 0), (0, 0, R), (0, 0, -R)):
        p = np.array(p, float); frame(b, f'spike{p[0]:.0f}{p[2]:.0f}', 'iron', spike(p * 1.04, p * 1.42, 0.9))
    frame(b, 'cap', 'iron', lathe([(R - 0.3, 2.0), (R + 0.8, 2.2), (R + 1.8, 1.4), (R + 2.2, 0.01)], 24))
    b.neck = (0, R + 2.4, 0)
    b.tiers(wrapuv(dict(g, V=g['V'] * 0.96), 5.0), T['arcs'], b.neck, glass=g)
    return finish(b, 22.0)


def gravewell_B(b):
    """Grave Bell: a bell of black glass under an iron crown, a ring of chain links hanging from its rim, the void inside"""
    mats(b)
    prof = [(-6, 0.01), (-6, 6.2), (-5.2, 6.4), (-3.5, 5.4), (0, 4.3), (3.5, 3.6), (5.5, 2.4), (6.5, 1.6)]
    g = glassbody(b, prof, 'gravewell', 48)
    void_core(b, -1.5, 5.0)
    frame(b, 'lip', 'iron', ring(-5.6, 6.55, 0.5, 64))
    for i in range(10):                                              # (chain links hanging from the lip)
        a = i * 2 * np.pi / 10
        c = np.array([6.6 * math.cos(a), -7.0, 6.6 * math.sin(a)])
        t = np.array([-math.sin(a), 0, math.cos(a)])
        th = np.linspace(0, 2 * np.pi, 17)
        C = np.array([c + t * 0.5 * math.cos(x) + np.array([0, 1.0, 0]) * math.sin(x) for x in th])
        frame(b, f'link{i}', 'iron', tube(C, 0.18, 6))
    frame(b, 'crown', 'iron', lathe([(5.0, 3.0), (5.8, 3.4), (7.4, 2.0), (8.2, 1.0), (9.0, 0.01)], 32))
    for i in range(5):
        a = i * 2 * np.pi / 5
        frame(b, f'prong{i}', 'iron', spike((2.6 * math.cos(a), 7.0, 2.6 * math.sin(a)), (3.6 * math.cos(a), 10.0, 3.6 * math.sin(a)), 0.45))
    b.neck = (0, 10.2, 0)
    b.tiers(wrapuv(dict(g, V=g['V'] * 0.96), 5.0), T['arcs'], b.neck, glass=g)
    return finish(b, 24.0)


def thuum_A(b):
    """Word Wall Vial: a tall six-sided column of smoky glass, etched with dragon-script, between carved stone caps"""
    mats(b)
    H, R = 8.5, 3.8
    g = glassbody(b, [(-H, 0.01), (-H, R), (H, R), (H, 0.01)], 'thuum', 6, flat=True)
    et = wrapuv(dict(g, V=g['V'] + g['N'] * 0.05), 2 * H * 0.9)
    b.fxmesh('etch', 0, T['runes'], '0.75,0.8,0.86,1', 0.35, et['V'], et['UV'], et['F'])
    inner = wrapuv(core_shell(g, 0.8, 0.9), 5.0)
    b.fxmesh('wind', 0, T['wind'], '0.85,0.9,1,1', 0.35, inner['V'], inner['UV'], inner['F'], extra=' vscroll=5')
    for sgn in (-1, 1):
        y0 = sgn * H
        prof = [(y0, R + 0.3), (y0 + sgn * 0.6, R + 1.4), (y0 + sgn * 2.2, R + 1.2), (y0 + sgn * 2.8, R * 0.5), (y0 + sgn * 3.2, 0.01)]
        if sgn < 0: prof = prof[::-1]
        frame(b, f'cap{sgn}', 'stone', lathe(prof, 6, flat=True))
    frame(b, 'horn', 'bone', spike((0, H + 3.0, 0), (1.2, H + 6.0, 0), 0.8))
    b.neck = (0, H + 6.2, 0)
    b.tiers(et, T['runes'], b.neck, scroll=False, glass=g)
    return finish(b, 26.0)


def thuum_B(b):
    """Dragon Horn: a curving horn of smoky etched glass, banded with carved stone rings, its wide mouth stoppered in stone"""
    mats(b)
    n = 26; ts = np.linspace(0, 1, n)
    C = np.stack([7.5 * (1 - np.cos(ts * 1.9)), ts * 16.0 - 8.0, np.zeros(n)], 1)
    rr = 0.8 + 3.6 * (1 - ts) ** 0.9
    hornV = tube(C, rr, 20)
    b.mat('glass', T['glass_thuum'], T['glass_n'], spec=2.4, gloss=200, alpha='blend')
    hw = dict(hornV, UV=hornV['UV'] * [1, 0.08])
    b.add('glass', 'glass', hw)
    et = dict(hornV, V=hornV['V'] + hornV['N'] * 0.05, UV=hornV['UV'] * [2, 0.12])
    b.fxmesh('etch', 0, T['runes'], '0.75,0.8,0.86,1', 0.35, et['V'], et['UV'], et['F'])
    for i, t in enumerate((0.12, 0.45, 0.75)):
        k = int(t * (n - 1)); d = C[min(k + 1, n - 1)] - C[max(k - 1, 0)]; d /= np.linalg.norm(d)
        ax = np.cross([0, 1, 0], d); ang = math.acos(np.clip(d[1], -1, 1))
        Rm = np.eye(3) if np.linalg.norm(ax) < 1e-6 else _axis(ax / np.linalg.norm(ax), ang)
        rg = ring(0, rr[k] + 0.35, 0.5, 40); rg = dict(rg, V=rg['V'] @ Rm.T + C[k], N=rg['N'] @ Rm.T)
        frame(b, f'band{i}', 'stone', rg)
    frame(b, 'stopper', 'stone', lathe([(-9.4, 0.01), (-9.4, 3.6), (-8.4, 4.4), (-7.8, 4.2)], 24))
    b.neck = tuple(C[-1] + [0, 1.5, 0])
    b.tiers(et, T['runes'], b.neck, scroll=False, glass=hornV)
    return finish(b, 26.0)


def _axis(k, a):
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K


DESIGNS = {'dragonfire': (dragonfire_A, dragonfire_B), 'storm': (storm_A, storm_B), 'draugr': (draugr_A, draugr_B),
           'aetherium': (aetherium_A, aetherium_B), 'gravewell': (gravewell_A, gravewell_B), 'thuum': (thuum_A, thuum_B)}
TITLE = {'dragonfire_A': "Dragon's Heart", 'dragonfire_B': 'Brimstone Charge', 'storm_A': 'Storm Lantern', 'storm_B': 'Thunder Orb',
         'draugr_A': 'Barrow Frost', 'draugr_B': 'Frost Tear', 'aetherium_A': 'Dwemer Cell', 'aetherium_B': 'Gyre Lens',
         'gravewell_A': 'Gersh Orb', 'gravewell_B': 'Grave Bell', 'thuum_A': 'Word Wall Vial', 'thuum_B': 'Dragon Horn'}


def make(key, which):
    b = Build(key)
    return DESIGNS[key]['AB'.index(which)](b)


def sheet(out):
    S = 300
    keys = list(DESIGNS)
    im = Image.new('RGB', (S * 4, (S + 26) * len(keys)), (18, 18, 20)); d = ImageDraw.Draw(im)
    for r, k in enumerate(keys):
        y = r * (S + 26)
        d.text((8, y + 6), fv.NAMES[k], fill=(240, 220, 170))
        for j, w in enumerate('AB'):
            b = make(k, w)
            for c, (t, lab) in enumerate(((0, 'Base'), (3, 'Legendary'))):
                fr = Image.fromarray(fv.render(b, t, 0.55, S, t=1.3 + c))
                x = (j * 2 + c) * S
                im.paste(fr, (x, y + 26)); d.text((x + 8, y + 30), f'{w} - {TITLE[k + "_" + w]} - {lab}', fill=(200, 200, 200))
    im.save(out)


def clip(out, frames=48, S=300):
    import subprocess
    bs = [(k + '_' + w, make(k, w)) for k in DESIGNS for w in 'AB']
    W, H = S * 4, S * 3
    ff = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '12', '-i', '-',
                           '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(out) + '.tmp.mp4'], stdin=subprocess.PIPE)
    for i in range(frames):
        im = Image.new('RGB', (W, H))
        for j, (nm, b) in enumerate(bs):
            fr = Image.fromarray(fv.render(b, 0, 2 * math.pi * i / frames, S, t=i / 12))
            ImageDraw.Draw(fr).text((8, 8), TITLE[nm], fill=(240, 220, 170))
            im.paste(fr, ((j % 4) * S, (j // 4) * S))
        ff.stdin.write(im.tobytes())
    ff.stdin.close(); ff.wait()
    pathlib.Path(str(out) + '.tmp.mp4').rename(out)


if __name__ == '__main__':
    if '--turntable' in sys.argv:
        d = pathlib.Path(sys.argv[sys.argv.index('--turntable') + 1]); d.mkdir(parents=True, exist_ok=True)
        sheet(d / 'flask_designs.jpg')
        if '--clip' in sys.argv: clip(d / 'flask_designs_turntable.mp4')
    if '--nif' in sys.argv:
        fv.aether_shard()
        for a in sys.argv[sys.argv.index('--nif') + 1:]:
            k, w = a.split('=')
            b = make(k, w)
            for t in range(4): print(fv.write(b, t, False))
            print(fv.write(b, 3, True))
