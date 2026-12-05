"""(Noah, Nov 29 evening: "make the rest of the models for the new tablet weapons so I can see them with their look effects")
the ten weapons he added to the Tablet on Nov 27, ours from scratch like the rest (tools/tabletweapons.py: its kit, its
4K textures, its finish into a nif) - each made from what its card says it is:

    fushammer   Voice of the Mountain     a Nordic warhammer, a Word Wall's dragon-script round its stone head
    soulrender  Soulrender                a Daedric mace whose head is a cracked black soul gem
    chaurus     Chaurus Fang              a Falmer sword edged with chaurus chitin
    bound       Mace of the Bound         a spiked Daedric head on a Daedric haft
    giantclub   Giant's Toe Club          a giant's club, a mammoth toe bound to its head
    spriggan    Spriggan's Heartroot      a gnarled mace of spriggan heartwood, its knot glowing green
    wardshield  Dragonguard Ward-Shield   a Blades' dragonguard shield, a ward in its face
    sweetroll   Sweetroll of the Damned   a sweetroll with a lit fuse in it
    atronach    Lil' Atronach             a soul gem holding a tiny Flame Atronach
    eggsac      Frostbite Egg Sac         a frostbite spider's egg sac, webbing trailing

    python3 tools/tabletweapons2.py [names...] [--keep]
      -> assets/fx/Meshes/CurseOfAlduin/tablet/<id>.nif, assets/fx/Textures/CurseOfAlduin/tablet/w_<id>_*.dds"""
import math, shutil, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter

import tabletweapons as tw
from tabletweapons import pw, g, Mesh, S, KQ, FX, Fx, unit, uvgrid, tileable, save, height_to_normal, metal_tex, leather_tex, \
    wood_tex, bronze_tex, cloth_tex, rope_tex, stone_tex, bone_tex, gem_tex, lathe, rod, grip_wrap, superbox, torus, talon, \
    blade, blade_tex, wrap_strips, knot, crack_mask, rune_bands, tool

# (fitted in the hand as the others: the grip's top in raw units, and the scale)
pw.FIT.update({'fushammer': (0.0, 1.3), 'giantclub': (0.0, 1.3), 'soulrender': (1.0, 1.5), 'bound': (1.0, 1.5), 'spriggan': (1.0, 1.5),
               'chaurus': (1.5, 1.45), 'sweetroll': (0.0, 1.6), 'atronach': (0.0, 1.2), 'eggsac': (0.0, 1.3), 'wardshield': (0.0, 1.4)})


def M_(spec):
    return ' '.join(f'{k}={v}' for k, v in spec.items())


def mat(D, N, spec=0.3, gloss=14, glow=None, emit=None, mult=1.4, alpha='0', two=0):
    s = f'diffuse={D} normal={N}'
    if glow: s += f' glow={glow} emit={emit or "1,1,1"} emitmult={mult}'
    return s + f' spec={spec} gloss={gloss} alpha={alpha} doublesided={two}'


def glow_sheet(name, rgb, seed, veins=True):
    """a dark sheet with glowing veins or cracks (u, v tiling): the glow map for a cracked gem, a burning knot, a ward"""
    m = crack_mask(seed, n=4, length=0.6) if veins else np.zeros((S, S), np.float32)
    cl = tileable(S, S, 1.4, seed + 1)
    return save(np.array(rgb, np.float32) * (0.25 * cl[..., None] + 1.2 * np.clip(m, 0, 1)[..., None]), name + '_g.dds')


def fus_stone(name):
    """the Voice of the Mountain's head: grey Word Wall stone, weathered and mottled (no moss, no quartz), three rows of
    dragon-script cut deep into it - dark grooves by day; the glow map lights the cuts alone, faintly"""
    mott = tileable(S, S, 2.4, 911); spk = tileable(S, S, 0.18, 912); big = tileable(S, S, 0.9, 913)
    lum = 0.72 + 0.26 * (mott - 0.5) + 0.12 * (spk - 0.5) + 0.08 * (big - 0.5)
    col = np.array([118, 121, 126], np.float32) * lum[..., None]
    rm = rune_bands([0.22, 0.5, 0.78], 914, h=int(S * 0.075))
    col = col * (1 - 0.62 * rm[..., None])
    D = save(col, name + '_d.dds')
    h = 0.45 * mott + 0.25 * spk + 0.2 * big - 1.8 * rm
    N = save(np.dstack([height_to_normal(gaussian_filter(h, 1.0 * KQ), 5.0 * KQ), np.clip(40 + 30 * mott, 0, 255)]), name + '_n.dds', True)
    g = np.clip(gaussian_filter(rm, 1.5 * KQ) * 1.1, 0, 1)
    G = save(np.array([120, 170, 230], np.float32) * g[..., None] * 0.8, name + '_g.dds')
    return D, N, G


# ================================================================== the warhammers
def fushammer():
    """(Voice of the Mountain) a Nordic warhammer: a block of grey Word Wall stone for its head, its faces carved with
    dragon-script, bound in two straps of old iron; a long ash haft, its grip leather, an iron spike for a butt"""
    # (Dec 4, the test list: in the game its head was a glowing near-white block - the Mountain Wind look's haze lay over the
    # whole stone. Noah's pick: "carved stone - grey Nordic stone with the dragon-script carving, a faint glow only in the
    # runes") the look's art is off (tools/gen.py) and the stone carries its own: three rows of dragon-script cut deep into
    # weathered grey stone, the cuts alone lit a faint cold blue
    sD, sN, sG = fus_stone('w_fushammer_stone')
    iD, iN = metal_tex('w_fushammer_iron', (72, 72, 74), rust=0.4, dark=0.85, etch=knot(903, 6) * 0.7, seed=904)
    wD, wN = wood_tex('w_fushammer_wood', (128, 102, 74), grey=0.2, seed=905)
    lD, lN = leather_tex('w_fushammer_leather', (54, 38, 28), seed=906)
    M = Mesh()
    hz = 40.0
    M.add('Wood', 'wood', *rod(np.array([(0.12 * math.sin(z * 0.08), 0, z) for z in np.linspace(-40.0, hz + 6.0, 30)]), np.linspace(1.25, 1.05, 30), 16))
    grip_wrap(M, 'leather', -38.0, -18.0, 1.3, 1.0)
    grip_wrap(M, 'leather', -4.0, 2.0, 1.15, 1.0)
    M.add('Iron', 'iron', *lathe([(-40.0, 1.3), (-41.0, 1.25), (-43.5, 0.55), (-45.0, 0.0)], 16))
    # the stone head (x across: its two striking faces), carved, bound by two iron straps and an iron socket
    M.add('Stone', 'stone', *superbox(np.array([0, 0, hz]), 8.0, 4.2, 4.6, 3.2, 44, 22))
    for x in (-3.4, 3.4):
        M.add('Iron', 'iron', *superbox(np.array([x, 0, hz]), 0.55, 4.45, 4.85, 5.0, 12, 16))
    M.add('Iron', 'iron', *lathe([(hz - 9.5, 1.15), (hz - 9.2, 1.55), (hz - 4.4, 1.6), (hz - 4.2, 1.2)], 20))
    for z in (hz - 8.6, hz - 6.6):
        M.add('Iron', 'iron', *torus(np.array([0, 0, z]), 1.62, 0.18, (0, 0, 1), 24, 8))
    fx = Fx()
    mats = {'stone': mat(sD, sN, 0.12, 8, glow=sG, emit='0.62,0.82,1.0', mult=0.55), 'iron': mat(iD, iN, 0.3, 14), 'wood': mat(wD, wN, 0.15, 9),
            'leather': mat(lD, lN, 0.15, 8)}
    return pw.finish(M, 'fushammer', mats, fx.L, 'WeaponBack')


def giantclub():
    """(Giant's Toe Club) a giant's club: a crooked young trunk, its bark worn off where it's held, swelling to a knotted
    head, and a mammoth's toe bone lashed to it with hide rope"""
    wD, wN = wood_tex('w_giantclub_wood', (96, 74, 52), grey=0.15, cracks=0.9, seed=911)
    bD, bN = bone_tex('w_giantclub_bone', seed=912)
    rD, rN = rope_tex('w_giantclub_rope', (110, 86, 60), seed=913)
    lD, lN = leather_tex('w_giantclub_leather', (70, 52, 36), seed=914)
    M = Mesh()
    zs = np.linspace(-38.0, 50.0, 44)
    path = np.array([(0.6 * math.sin(z * 0.06) + 0.25 * math.sin(z * 0.23), 0.4 * math.sin(z * 0.05 + 1.0), z) for z in zs])
    rad = 1.25 + 2.6 * np.clip((zs - 10.0) / 40.0, 0, 1) ** 1.6 + 0.18 * np.sin(zs * 0.9) ** 6
    rad[-3:] = rad[-3] * np.array([0.9, 0.7, 0.3])
    M.add('Wood', 'wood', *rod(path, rad, 20))
    grip_wrap(M, 'leather', -36.0, -16.0, 1.35, 1.1)
    for z, s in ((30.0, 1), (42.0, -1)):   # (two knots off the trunk)
        k = int(np.searchsorted(zs, z)); p = path[k]
        M.add('Wood', 'wood', *rod(np.array([p, p + np.array([s * 3.2, 0.8, 1.4])]), np.array([1.2, 0.5]), 10))
    # the mammoth toe: a long blunt bone, lashed along the head
    tb = path[-12] + np.array([3.3, 0, 0])
    M.add('Bone', 'bone', *superbox(tb + np.array([0.8, 0, 4.0]), 1.7, 1.9, 6.5, 2.4, 22, 18))
    M.add('Bone', 'bone', *superbox(tb + np.array([1.5, 0, 10.8]), 2.3, 2.2, 1.6, 2.2, 18, 12))   # (the knuckle end)
    for z in (-1.0, 3.0, 7.0):
        c = path[int(np.searchsorted(zs, tb[2] + z))]
        M.add('Rope', 'rope', *torus(np.array([c[0] + 1.6, c[1], tb[2] + z]), 4.2, 0.32, (0.2, 0, 1), 32, 8, stretch=1.25, long=(1, 0, 0)))
    fx = Fx()
    mats = {'wood': mat(wD, wN, 0.12, 8), 'bone': mat(bD, bN, 0.3, 16), 'rope': mat(rD, rN, 0.1, 6), 'leather': mat(lD, lN, 0.15, 8)}
    return pw.finish(M, 'giantclub', mats, fx.L, 'WeaponBack')


# ================================================================== the maces
def daedric_haft(M, m, z0, z1, r=0.75):
    """a Daedric haft: black steel, flanged ridges every few units, a hooked pommel"""
    M.add('Steel', m, *lathe([(z0 - 1.6, 0.0), (z0 - 1.6, 0.6), (z0 - 0.6, 1.25), (z0, r)] + [(z, r) for z in np.linspace(z0 + 0.5, z1, 6)] + [(z1 + 0.3, 0.0)], 6))
    for z in np.arange(z0 + 9.0, z1 - 1.0, 4.5):
        M.add('Steel', m, *lathe([(z - 0.5, r), (z - 0.2, r + 0.45), (z + 0.2, r + 0.45), (z + 0.5, r)], 6))
    for k in range(2):
        th = math.pi * k
        d = np.array([math.cos(th), math.sin(th), 0])
        talon(M, m, np.array([0, 0, z0 - 0.8]) + d * 0.6, d + np.array([0, 0, -0.6]), np.array([0, 0, 1.0]), 2.4, 0.38)


def soulrender():
    """(Soulrender) a Daedric mace: its head a great black soul gem, cracked through, held in four hooked prongs of
    black steel; violet light seeping from the cracks"""
    eD, eN = metal_tex('w_soulrender_ebony', (36, 32, 38), dark=0.9, etch=knot(921, 5) * 0.5, seed=922)
    lD, lN = leather_tex('w_soulrender_leather', (34, 24, 26), seed=923)
    gD, gN, _gg = gem_tex('w_soulrender_gem', (34, 26, 44), seed=924)
    gG = glow_sheet('w_soulrender_cracks', (170, 90, 255), 925)
    M = Mesh()
    daedric_haft(M, 'ebony', -9.0, 19.0)
    grip_wrap(M, 'leather', -8.0, 0.6, 0.85, 0.9)
    hz = 24.5
    M.add('Gem', 'gem', *lathe([(hz - 5.2, 0.0), (hz - 3.0, 2.2), (hz - 0.6, 3.1), (hz + 1.6, 2.6), (hz + 4.2, 1.2), (hz + 5.4, 0.0)], 7))
    M.add('Ebony', 'ebony', *lathe([(hz - 6.2, 0.8), (hz - 5.6, 1.6), (hz - 4.6, 1.9), (hz - 4.2, 0.9)], 7))
    for k in range(4):
        th = 2 * math.pi * k / 4 + 0.4
        d = np.array([math.cos(th), math.sin(th), 0])
        pts = [np.array([0, 0, hz - 4.8]) + d * (1.6 + 1.9 * math.sin(math.pi * s * 0.95)) + np.array([0, 0, 8.6 * s]) for s in np.linspace(0, 1, 16)]
        M.add('Ebony', 'ebony', *rod(np.array(pts), np.linspace(0.42, 0.16, 16), 7))
        talon(M, 'ebony', pts[-1], np.array([0, 0, 1.0]) - d * 0.6, -d, 1.4, 0.2)
    fx = Fx()
    fx.card('GemGlow', FX['glow'], (0, 0, hz), 5.5, '0.7,0.4,1,0.35', 1.0)
    mats = {'ebony': mat(eD, eN, 0.45, 26), 'leather': mat(lD, lN, 0.15, 8), 'gem': mat(gD, gN, 1.6, 120, gG, '0.7,0.4,1', 1.8)}
    return pw.finish(M, 'soulrender', mats, fx.L, 'WeaponMace')


def bound():
    """(Mace of the Bound) a black Daedric haft and a head like Molag Bal's: a round cage of black steel ringed in long
    hooked spikes, a crown of four great horns over it, red heat glowing in its seams"""
    eD, eN = metal_tex('w_bound_ebony', (40, 30, 30), dark=0.9, etch=knot(931, 7) * 0.6, seed=932)
    lD, lN = leather_tex('w_bound_leather', (40, 22, 20), seed=933)
    hG = glow_sheet('w_bound_heat', (255, 70, 30), 934)
    M = Mesh()
    daedric_haft(M, 'ebony', -10.0, 18.0, 0.8)
    grip_wrap(M, 'leather', -9.0, 0.6, 0.9, 0.9)
    hz = 23.0
    prof = [(hz - 4.6 * math.cos(a), 4.6 * math.sin(a)) for a in np.linspace(0, math.pi, 20)]
    M.add('Head', 'head', *lathe(prof, 10))
    M.add('Ebony', 'ebony', *lathe([(hz - 6.4, 0.85), (hz - 5.8, 1.8), (hz - 4.4, 2.1), (hz - 4.0, 1.0)], 10))
    for k in range(10):
        th = 2 * math.pi * k / 10
        for lat in (-0.45, 0.35):
            d = unit(np.array([math.cos(th + lat), math.sin(th + lat), lat * 1.4]))
            talon(M, 'ebony', np.array([0, 0, hz]) + d * 4.3, d, np.array([0, 0, 1.0]), 3.0 if lat < 0 else 2.4, 0.55)
    for k in range(4):
        th = 2 * math.pi * k / 4 + 0.3
        d = np.array([math.cos(th), math.sin(th), 0])
        talon(M, 'ebony', np.array([0, 0, hz + 3.4]) + d * 1.6, d * 0.5 + np.array([0, 0, 1.0]), -d, 6.0, 0.7)
    fx = Fx()
    fx.card('Heat', FX['glow'], (0, 0, hz), 6.0, '1,0.3,0.12,0.3', 1.0)
    mats = {'ebony': mat(eD, eN, 0.45, 26), 'head': mat(eD, eN, 0.45, 26, hG, '1,0.35,0.15', 1.6), 'leather': mat(lD, lN, 0.15, 8)}
    return pw.finish(M, 'bound', mats, fx.L, 'WeaponMace')


def spriggan():
    """(Spriggan's Heartroot) three roots of spriggan heartwood twisted round one another into a handle, swelling into a
    gnarled knot at the head with a green light in its heart, a sprig of leaves still growing from it"""
    wD, wN = wood_tex('w_spriggan_wood', (88, 74, 52), grey=0.05, cracks=0.8, seed=941)
    kG = glow_sheet('w_spriggan_knot', (110, 255, 120), 942)
    lfD, lfN = tw.leaf_tex('w_spriggan_leaf', seed=943)
    M = Mesh()
    zs = np.linspace(-10.0, 21.0, 40)
    for k in range(3):
        a0 = 2 * math.pi * k / 3
        sw = 0.55 + 1.9 * np.clip((zs - 12.0) / 9.0, 0, 1) ** 1.5
        path = np.array([(sw[i] * math.cos(a0 + z * 0.32), sw[i] * math.sin(a0 + z * 0.32), z) for i, z in enumerate(zs)])
        M.add('Wood', 'wood', *rod(path, np.linspace(0.62, 0.85, 40), 10))
    hz = 24.0
    M.add('Knot', 'knot', *superbox(np.array([0, 0, hz]), 3.2, 3.0, 3.8, 1.6, 30, 22))
    for k in range(6):   # (the roots' ends curling back over the knot)
        th = 2 * math.pi * k / 6
        d = np.array([math.cos(th), math.sin(th), 0])
        pts = [np.array([0, 0, hz - 2.5]) + d * (2.6 + 0.9 * math.sin(math.pi * s)) + np.array([0, 0, 6.5 * s]) for s in np.linspace(0, 1, 12)]
        M.add('Wood', 'wood', *rod(np.array(pts), np.linspace(0.75, 0.15, 12), 8))
    M.add('Wood', 'wood', *lathe([(-11.4, 0.0), (-11.2, 1.0), (-10.0, 1.3), (-9.4, 1.0)], 12))
    # (a sprig of leaves growing from the knot)
    for k in range(3):
        c = np.array([1.8, 0.6 * k - 0.6, hz + 3.0 + 0.6 * k])
        V = np.array([c + [-1.6, 0, -0.2], c + [1.6, 0, -0.2], c + [-1.6, 0, 3.0], c + [1.6, 0, 3.0]])
        M.add('Leaf', 'leaf', V, np.tile([0, -1.0, 0], (4, 1)), np.array([[0, 1], [1, 1], [0, 0], [1, 0]], float), [(0, 1, 2), (1, 3, 2)])
    fx = Fx()
    fx.card('Heart', FX['glow'], (0, 0, hz), 5.0, '0.4,1,0.5,0.4', 1.0)
    mats = {'wood': mat(wD, wN, 0.12, 8), 'knot': mat(wD, wN, 0.12, 8, kG, '0.45,1,0.5', 1.6),
            'leaf': f'diffuse={lfD} normal={lfN} spec=0.1 gloss=8 alpha=test doublesided=1'}
    return pw.finish(M, 'spriggan', mats, fx.L, 'WeaponMace')


# ================================================================== the sword
def chaurus():
    """(Chaurus Fang) a Falmer sword: a curved blade of pale chitin-yellow steel, its edge set with chaurus fang teeth (its
    spine bare); a guard of two curling chitin claws, the grip bound in leather"""
    bD, bN, _g = blade_tex('w_chaurus_blade', (150, 132, 92), edge_rgb=(200, 190, 150), script=False, pattern='plain', seed=951)
    cD, cN = metal_tex('w_chaurus_chitin', (70, 56, 34), dark=0.6, seed=952)
    lD, lN = leather_tex('w_chaurus_leather', (52, 40, 30), seed=953)
    M = Mesh()
    blade(M, 'blade', 2.2, 38.0, 3.3, 0.7, tip=0.28, jag=0.35, seed=954, curve=0.06, single=0.6)
    # (the chitin plates down its spine taken off - Noah, Nov 29: "Remove those ovals along the side of the blade model")
    for s in (-1, 1):
        talon(M, 'chitin', np.array([0, 0, 1.8]), np.array([s, 0, 0.5]), np.array([0, 0, 1.0]), 4.2, 0.55)
    grip_wrap(M, 'leather', -8.5, 1.5, 0.75, 0.9)
    M.add('Chitin', 'chitin', *superbox(np.array([0, 0, -9.6]), 1.2, 1.0, 1.3, 2.0, 16, 12))
    fx = Fx()
    mats = {'blade': mat(bD, bN, 0.7, 40), 'chitin': mat(cD, cN, 0.5, 30), 'leather': mat(lD, lN, 0.15, 8)}
    return pw.finish(M, 'chaurus', mats, fx.L, 'WeaponSword')


# ================================================================== the shield
def wardshield():
    """(Dragonguard Ward-Shield) a Blades' round shield of dark steel, its rim riveted, a dragon's head beaten in its face,
    and round it a ward circle that glows holy gold"""
    sD, sN = metal_tex('w_wardshield_steel', (82, 86, 90), rust=0.2, dark=0.7, etch=knot(961, 8) * 0.5, seed=962)
    bD, bN = bronze_tex('w_wardshield_brass', seed=963, etch=rune_bands([0.5], 964, h=int(S * 0.12)))
    wG = save(np.array([255, 210, 120], np.float32) * rune_bands([0.5], 964, h=int(S * 0.12))[..., None], 'w_wardshield_ward_g.dds')
    lD, lN = leather_tex('w_wardshield_leather', (52, 36, 26), seed=965)
    M = Mesh()
    # (lying in X-Z, its face toward -Y: R 14, a shallow dome)
    prof = [(0.0, -2.2)] + [(r, -2.2 + 2.2 * (r / 14.0) ** 2) for r in np.linspace(0.8, 14.0, 12)] + [(14.4, 0.2), (14.0, 0.6), (0.0, 0.6)]
    th = np.linspace(0, 2 * math.pi, 49)
    P_, N_, UV_, F_ = lathe([(y, r) for r, y in prof], 48)   # (lathe about Z, then turned so its axis is Y)
    R = np.array([[1, 0, 0], [0, 0, 1], [0, 1, 0]], float)
    M.add('Steel', 'steel', P_ @ R.T, N_ @ R.T, UV_, F_)
    rim = [np.array([14.2 * math.cos(a), 0.15, 14.2 * math.sin(a)]) for a in th]
    M.add('Brass', 'brass', *rod(np.array(rim), 0.55, 10))
    ring = [np.array([9.0 * math.cos(a), -1.0, 9.0 * math.sin(a)]) for a in th]
    P_, N_, UV_, F_ = rod(np.array(ring), 0.7, 8); UV_ = UV_ * [1.0, 6.0]
    M.add('Ward', 'ward', P_, N_, UV_, F_)
    for k in range(16):
        a = 2 * math.pi * k / 16
        M.add('Brass', 'brass', *superbox(np.array([12.6 * math.cos(a), -0.35, 12.6 * math.sin(a)]), 0.45, 0.4, 0.45, 2.0, 8, 6))
    # the dragon's head boss: a wedge snout and two horns
    M.add('Brass', 'brass', *superbox(np.array([0, -2.8, 1.0]), 2.6, 1.4, 4.2, 2.6, 18, 14))
    for s in (-1, 1):
        talon(M, 'brass', np.array([s * 2.0, -2.6, 4.0]), np.array([s * 0.7, 0.2, 1.0]), np.array([s, 0, 0]), 4.2, 0.5)
    M.add('Leather', 'leather', *superbox(np.array([0, 1.4, 0]), 6.0, 0.4, 1.2, 3.0, 12, 6))   # (the arm strap behind)
    fx = Fx()
    mats = {'steel': mat(sD, sN, 0.45, 24), 'brass': mat(bD, bN, 0.6, 30), 'ward': mat(bD, bN, 0.6, 30, wG, '1,0.85,0.5', 2.0), 'leather': mat(lD, lN, 0.15, 8)}
    return pw.finish(M, 'wardshield', mats, fx.L, 'SHIELD')


# ================================================================== the throwables
def sweetroll():
    """(Sweetroll of the Damned) a sweetroll, its crust baked golden-brown and darker where it rose, its sticky white glaze
    cracked and running down its sides, a fuse of twisted twine stuck in its top - lit, spitting sparks
    (Noah, Nov 29 night: "for the cake bomb make that look have sparks on its fuse" - the sparks are the fuse's own, part of the
    model: it is Epic, and only the Legendary wear an animated look)"""
    u, v = uvgrid()
    # (the bun: v runs from its base up over its top; a baked crust, golden low and browned high, pores and flour dust)
    crumb = tileable(S, S, 0.35, 971); pores = np.clip((tileable(S, S, 0.12, 974) - 0.6) * 5, 0, 1); blot = tileable(S, S, 1.6, 975)
    sw = 0.5 + 0.5 * np.sin(u * 2 * math.pi * 3 + v * 2 * math.pi * 2.2 + 2.0 * (blot - 0.5))
    brown = np.clip(0.25 + 0.9 * v + 0.35 * (blot - 0.5) + 0.25 * sw, 0, 1)[..., None]
    gold, crust = np.array([214, 156, 82], np.float32), np.array([128, 70, 32], np.float32)
    col = gold * (1 - brown) + crust * brown
    col = col * (0.82 + 0.3 * (crumb[..., None] - 0.5)) * (1 - 0.35 * pores[..., None])
    col = col + np.array([40, 36, 30]) * np.clip((tileable(S, S, 0.5, 976) - 0.7) * 3, 0, 1)[..., None] * (1 - brown)   # (a little flour)
    bD = save(col, 'w_sweetroll_bun_d.dds')
    h = 0.5 * crumb + 0.4 * sw - 0.8 * pores
    bN = save(np.dstack([height_to_normal(gaussian_filter(h, 1.2 * KQ), 5 * KQ), np.clip(30 + 40 * brown[..., 0] - 20 * pores, 0, 255)]), 'w_sweetroll_bun_n.dds', True)
    # (the glaze: thick sugar icing, glossy, cracked where it set, a little of the bun showing through at its thin edges)
    gl = tileable(S, S, 1.0, 972); cr = crack_mask(977, n=6, length=0.35)
    gcol = np.array([246, 240, 228], np.float32) * (0.92 + 0.1 * gl[..., None]) * (1 - 0.18 * cr[..., None])
    gD = save(gcol, 'w_sweetroll_glaze_d.dds')
    gN = save(np.dstack([height_to_normal(gaussian_filter(0.6 * gl - 0.8 * cr, 1.5 * KQ), 3 * KQ), np.clip(200 - 120 * cr, 0, 255)]), 'w_sweetroll_glaze_n.dds', True)
    rD, rN = rope_tex('w_sweetroll_fuse', (140, 120, 90), seed=973)
    M = Mesh()
    M.add('Bun', 'bun', *lathe([(0.0, 0.0), (0.0, 2.3), (0.3, 2.9), (1.1, 3.1), (2.0, 2.8), (2.7, 2.0), (3.1, 1.0), (3.2, 0.0)], 48))
    M.add('Glaze', 'glaze', *lathe([(2.55, 2.45), (2.85, 2.0), (3.2, 1.0), (3.33, 0.0)], 48))
    for k in range(6):   # (drips of glaze down its sides)
        a = 2 * math.pi * k / 6 + 0.3
        M.add('Glaze', 'glaze', *superbox(np.array([2.6 * math.cos(a), 2.6 * math.sin(a), 2.0 + 0.2 * (k % 2)]), 0.38, 0.38, 0.7 + 0.3 * (k % 3) / 2, 2.0, 10, 10))
    fuse = np.array([(0.1 * math.sin(s * 6), 0.15 * s, 3.1 + 2.4 * s) for s in np.linspace(0, 1, 12)])
    M.add('Fuse', 'fuse', *rod(fuse, 0.16, 8))
    tip = fuse[-1]
    M.add('Ember', 'ember', *superbox(tip + [0, 0, 0.05], 0.2, 0.2, 0.22, 2.0, 8, 6))   # (its burning end, glowing)
    eD = save(np.full((256, 256, 3), (255, 150, 60), np.float32) * (0.7 + 0.5 * tileable(256, 256, 0.3, 978)[..., None]), 'w_sweetroll_ember_d.dds')
    fx = Fx()
    fx.card('Spark', FX['core'], tuple(tip + [0, 0, 0.25]), 0.55, '1,0.8,0.4,1', 2.4, (4, 4, 18, 0))
    fx.card('Spark2', FX['core'], tuple(tip + [0.15, 0.1, 0.45]), 0.4, '1,0.7,0.3,1', 2.2, (4, 4, 23, 7))   # (a second, out of step)
    fx.card('SparkGlow', FX['glow'], tuple(tip), 1.6, '1,0.55,0.2,0.55', 1.0)
    # (the sparks: bright motes thrown up and out off the fuse's end, fast)
    fx.sheath('FuseSparks', f'tex={FX["motes"]} color=1,0.78,0.38,1 scale=2.4 blend=add uscroll=9 vscroll=-26', tip[2] - 0.1, tip[2] + 2.6, 0.15, 1.6, 10, 6, 1.4)
    mats = {'bun': mat(bD, bN, 0.2, 12), 'glaze': mat(gD, gN, 0.9, 60), 'fuse': mat(rD, rN, 0.1, 6),
            'ember': mat(eD, rN, 0.1, 6, eD, '1,0.6,0.25', 2.2)}
    return pw.finish(M, 'sweetroll', mats, fx.L, 'WeaponDagger')


def atronach():
    """(Lil' Atronach) a petty soul gem, rough-cut and orange, a tiny Flame Atronach dancing inside it as a flame"""
    gD, gN, gG = gem_tex('w_atronach_gem', (240, 110, 40), seed=981)
    M = Mesh()
    M.add('Gem', 'gem', *lathe([(-3.2, 0.0), (-1.6, 1.7), (0.9, 1.9), (2.6, 1.2), (3.6, 0.0)], 6))
    M.add('Gem', 'gem', *lathe([(-2.0, 0.0), (-0.9, 0.9), (0.6, 1.0), (1.8, 0.0)], 5, cx=1.1, cy=0.6))   # (a smaller crystal grown off it)
    fx = Fx()
    fx.card('Atronach', FX['core'], (0, 0, 0.2), 1.0, '1,0.6,0.25,1', 2.2, (4, 4, 14, 0))
    fx.card('AtroGlow', FX['glow'], (0, 0, 0.2), 4.6, '1,0.5,0.2,0.5', 1.0)
    mats = {'gem': mat(gD, gN, 1.5, 120, gG, '1,0.55,0.25', 1.4, alpha='0')}
    return pw.finish(M, 'atronach', mats, fx.L, 'WeaponDagger')


def eggsac():
    """(Frostbite Egg Sac) a cluster of pale frostbite spider eggs in a sac of webbing, threads of web trailing off it"""
    u, v = uvgrid()
    vein = crack_mask(991, n=5, length=0.4)
    mott = tileable(S, S, 0.8, 992)
    eD = save(np.array([214, 222, 216], np.float32) * (0.8 + 0.25 * mott[..., None]) - np.array([60, 30, 60]) * vein[..., None], 'w_eggsac_egg_d.dds')
    eN = save(np.dstack([height_to_normal(gaussian_filter(mott - vein, 2 * KQ), 3 * KQ), np.full((S, S), 120.0)]), 'w_eggsac_egg_n.dds', True)
    web = np.clip(tileable(S, S, 0.6, 993, aniso=(0.05, 1.0)) * 1.6 - 0.4, 0, 1)
    wD = save(np.dstack([np.full((S, S, 3), 236.0), web * 150]), 'w_eggsac_web_d.dds', True)
    M = Mesh()
    r = np.random.default_rng(994)
    for k in range(9):
        c = unit(r.normal(size=3)) * 1.6 * r.random() ** 0.5
        s = 1.2 + 0.5 * r.random()
        M.add('Egg', 'egg', *superbox(c, s, s * 0.95, s * 1.1, 2.0, 20, 14))
    M.add('Web', 'web', *superbox(np.zeros(3), 3.4, 3.2, 3.6, 2.0, 28, 18))
    for k in range(5):   # (threads of web trailing off)
        d = unit(r.normal(size=3) + [0, 0, -0.8])
        pts = np.array([d * 3.0 + d * 1.6 * s + np.array([0, 0, -1.4 * s * s]) for s in np.linspace(0, 1, 8)])
        M.add('Web', 'web', *rod(pts, np.linspace(0.12, 0.03, 8), 4))
    fx = Fx()
    mats = {'egg': mat(eD, eN, 0.8, 50), 'web': f'diffuse={wD} normal={eN} spec=0.2 gloss=10 alpha=blend doublesided=1'}
    return pw.finish(M, 'eggsac', mats, fx.L, 'WeaponDagger')


WEAPONS = {'fushammer': fushammer, 'soulrender': soulrender, 'chaurus': chaurus, 'bound': bound, 'giantclub': giantclub,
           'spriggan': spriggan, 'wardshield': wardshield, 'sweetroll': sweetroll, 'atronach': atronach, 'eggsac': eggsac}

if __name__ == '__main__':
    pw.WORK.mkdir(parents=True, exist_ok=True)
    tool('addprn')
    names = [a for a in sys.argv[1:] if not a.startswith('--')] or list(WEAPONS)
    for n in names:
        WEAPONS[n]()
    if '--keep' not in sys.argv:
        shutil.rmtree(pw.WORK, ignore_errors=True)
