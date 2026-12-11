"""(Noah, Dec 10, 22:18: "scratch the whole scythe with their abilities let's do another weapon easier for you to make" - his picks: an
alchemist wand, "Catalyst wand", "One hand, spell in other", "Dark wood, brass, glass tip", made "From Skyrim's parts") the
Alchemist's wonder: a dark-wood wand with a leather-wrapped grip, a brass pommel, brass bands and a brass cup at its head holding a
round glass vial whose liquid glows the colour of the next bolt (the game sets that colour: src/WonderProps.inl TickGauntlet finds
the liquid by its shape's name, "Flpliquid", and its mouth by kMuzzle).

Its materials are the Mutagen Staff's (tools/mutagenstaff.py: the dark wood, the oxblood leather, the engraved brass) and the
Gauntlet's glass (tools/gauntlet.py), each at 2048 - matte (Noah, Dec 10, 23:14: "make the want textures not shiny").
(23:14: "make the liquid swirling around and glowing with a casting animation visual") inside the ball, two shells of Skyrim's swirl
smoke turning (Flpswirl0/1, coloured by the game with the liquid), and while it pours a shell of fine sparks racing round the ball
(Flpcast, shown only while casting).

A staff as Skyrim's are: on the WEAPON node, up +Y, the grip at the origin; Prn WeaponStaff.

    python3 tools/catalystwand.py  ->  assets/fx/Meshes/CurseOfAlduin/alchemist/catalystwand.nif
"""
import math, pathlib, subprocess, sys
import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import gauntlet as g
import mutagenstaff as ms
from throwdagger import Mesh, grid_faces, tileable, tool, rename_root

ROOT = g.ROOT
WORK = ROOT / 'build' / 'catalystwand'
# (Noah, Dec 11, from its preview: "Shorter wand" - about 3/4 the length, more a hand wand: 35 units made 26)
FOOT, SHAFT_TOP = -6.2, 12.0
CUP = (11.6, 14.0)
VIAL_C, VIAL_R = 16.3, 1.75
MUZZLE = VIAL_C + VIAL_R + 0.3   # (where its bolts leave: just over the ball's top)


def wand_r(z):
    """the wand's radius: fuller at the grip, tapering toward the head, a faint hand-carved swell"""
    z = np.asarray(z, float)
    return 0.66 - 0.22 * (z - FOOT) / (SHAFT_TOP - FOOT) + 0.018 * np.sin(z * 0.9) + 0.012 * np.sin(z * 2.3 + 1.0)


def build(tex):
    ms.shaft_r = wand_r   # (the staff's helpers turned to the wand's radius)
    M = Mesh()
    zs = np.linspace(FOOT + 0.6, SHAFT_TOP, 70)
    M.add('Wood', 'wood', *ms.lathe([(z, float(wand_r(z))) for z in zs], 32, 0, 1, 0, 1))
    # the brass: the pommel's knob, three bands, the cup the vial sits in
    f0 = FOOT
    knob = [(f0 - 1.3, 0.0), (f0 - 1.2, 0.3), (f0 - 0.9, 0.62), (f0 - 0.4, 0.78), (f0 + 0.1, 0.74), (f0 + 0.5, 0.66), (f0 + 0.9, 0.7), (f0 + 1.1, 0.6)]
    M.add('Brass', 'brass', *ms.blathe(knob, 32))
    for zc in (6.4, 9.6):
        r = float(wand_r(zc)); w = 0.28
        prof = [(zc - w - 0.06, r - 0.02), (zc - w, r + 0.07), (zc - w * 0.4, r + 0.12), (zc, r + 0.1), (zc + w * 0.4, r + 0.12), (zc + w, r + 0.07), (zc + w + 0.06, r - 0.02)]
        M.add('Brass', 'brass', *ms.blathe(prof, 32))
    c0, c1 = CUP
    r0 = float(wand_r(c0))
    cup = [(c0 - 0.1, r0 - 0.02), (c0, r0 + 0.08), (c0 + 0.5, r0 + 0.1), (c0 + 0.9, 0.62), (c0 + 1.5, 0.95), (c1 - 0.3, 1.32), (c1, 1.42),
           (c1 + 0.12, 1.38), (c1 + 0.12, 1.22)]
    M.add('Brass', 'brass', *ms.blathe(cup, 40))
    # four brass claws up round the vial from the cup's lip
    for k in range(4):
        a = k * math.pi / 2 + math.pi / 4
        pts = []
        for t in np.linspace(0, 1, 12):
            ang = -0.95 + 1.9 * t                                 # (round the vial's side, from below its middle up past it)
            rr = VIAL_R + 0.09
            z = VIAL_C + rr * math.sin(ang); x = rr * math.cos(ang)
            pts.append((x * math.cos(a), x * math.sin(a), z))
        pts = [(1.25 * math.cos(a), 1.25 * math.sin(a), c1)] + pts
        P, N, UV, F = ms.btube(np.array(pts), np.linspace(0.16, 0.08, len(pts)), 8)
        M.add('Brass', 'brass', P, N, UV, F)
    # the grip: the staff's leather wrap, wound up the wand
    g0, g1, nr, nc = -5.0, 5.0, 80, 28
    zz = np.linspace(g0, g1, nr); th = np.linspace(0, 2 * np.pi, nc + 1)
    Z, T = np.meshgrid(zz, th, indexing='ij')
    ph = T / (2 * np.pi) + (Z - g0) / 0.8
    ridge = np.abs(np.sin(np.pi * ph)) ** 0.35
    r = wand_r(Z) + 0.07 + 0.045 * ridge
    V = np.stack([r * np.cos(T), r * np.sin(T), Z], -1)
    N = g.outward(g.grid_n(V[:, :-1]), V[:, :-1], (0, 0)); N = np.concatenate([N, N[:, :1]], 1)
    UV = np.stack([T / (2 * np.pi), (Z - g0) / (g1 - g0)], -1)
    M.add('Grip', 'grip', V.reshape(-1, 3), N.reshape(-1, 3), UV.reshape(-1, 2), grid_faces(nr, nc + 1))
    # (Noah, Dec 10, 23:14: "remove the neck and cork so its just a glass ball with the color of the liquid inside") the vial a closed
    # glass ball; the liquid a little inside it
    prof = [(VIAL_C + VIAL_R * math.sin(a), VIAL_R * math.cos(a)) for a in np.linspace(-math.pi / 2, math.pi / 2, 40)]
    M.add('Glass', 'glass', *ms.lathe(prof, 40, 0, 1, 0, 1))
    rl = VIAL_R * 0.9
    lp = [(VIAL_C + rl * math.sin(a), rl * math.cos(a)) for a in np.linspace(-math.pi / 2, math.pi / 2, 30)]
    M.add('Flpliquid', 'flpliquid', *ms.lathe(lp, 40, 0, 2, 0, 1))
    return M


def fx_lines():
    """the ball's life, in the game's frame (+Y up): the swirl inside, the casting sparks round it"""
    L = []
    def sphere(name, tex, r, sc, us, vs, alpha, nu=36, nv=18, twist=0.0):
        L.append(f'shape {name} tex={tex} color=1,0.45,0.1,1 scale={sc} blend=add falloff=1 single=0 uscroll={us} vscroll={vs}')
        for j in range(nv + 1):
            ph = math.pi * j / nv
            for i in range(nu + 1):
                th = 2 * math.pi * i / nu
                x, z = r * math.sin(ph) * math.cos(th), r * math.sin(ph) * math.sin(th)
                y = VIAL_C + r * math.cos(ph)
                L.append(f'v {x:.4f} {y:.4f} {z:.4f} {i / nu * 2 + twist * j / nv:.4f} {j / nv:.4f} 1 1 1 {alpha:.2f}')
                L.append(f'n {x / r:.4f} {(y - VIAL_C) / r:.4f} {z / r:.4f}')
        for j in range(nv):
            for i in range(nu):
                a = j * (nu + 1) + i; b = a + nu + 1
                L.extend([f't {a} {b} {a + 1}', f't {a + 1} {b} {b + 1}'])
    sphere('Flpswirl0', 'Effects\\swirltile.dds', VIAL_R * 0.86, 1.6, 2.6, 4.0, 0.9, twist=1.0)
    sphere('Flpswirl1', 'Effects\\swirltile.dds', VIAL_R * 0.62, 1.4, -3.4, 5.5, 0.8, twist=-1.4)
    sphere('Flpcast', 'Effects\\fxglowysparksmoving.dds', VIAL_R * 1.35, 2.2, 0.6, 1.1, 0.95, twist=2.0)
    return L


def liquid_tex():
    """1024: the liquid's swirl as greyscale light (the game colours it), a little darker in its body"""
    S = 1024
    a = tileable(S, S, 1.4, 61, aniso=(1.0, 0.35)); b = tileable(S, S, 0.6, 62)
    sw = np.clip(0.45 + 0.75 * (a - 0.5) + 0.35 * (b - 0.5), 0.12, 1.0)
    LD = g.save(np.dstack([sw * 60, sw * 56, sw * 52]), 'catalystwand_liquid_d.dds')
    LG = g.save(np.dstack([sw * 255] * 3), 'catalystwand_liquid_g.dds')
    flat = np.dstack([np.full((256, 256), 128.0), np.full((256, 256), 128.0), np.full((256, 256), 255.0), np.full((256, 256), 255.0)])
    FN = g.save(flat, 'catalystwand_flat_n.dds', True)
    return LD, LG, FN


def game():
    WORK.mkdir(parents=True, exist_ok=True); g.WORK = WORK
    tool('addprn')
    tex = {'brass': ms.brass_tex(), 'glass': g.glass_tex(), 'wood': ms.wood_tex(), 'grip': ms.grip_tex()}
    LD, LG, FN = liquid_tex()
    M = build(tex)
    merged = {}
    for gname, m, V, N, UV, F in M.groups:
        if m not in merged: merged[m] = [gname, m, [], [], [], [], 0]
        e = merged[m]; e[2].append(V); e[3].append(N); e[4].append(UV); e[5].append(np.asarray(F) + e[6]); e[6] += len(V)
    R = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)   # (Z up -> +Y)
    M.groups = [(m.capitalize(), m, np.vstack(e[2]) @ R.T, np.vstack(e[3]) @ R.T, np.vstack(e[4]), np.vstack(e[5])) for m, e in merged.items()]
    obj = WORK / 'catalystwand.obj'; M.write_obj(obj)
    bD, bN = tex['brass']; gD, gN, tD = tex['glass']; wD, wN = tex['wood']; rD, rN = tex['grip']
    # (seen in game: the Gauntlet's glass, laid over a small ball, read milky white and hid the liquid's colour) a clearer glass of its
    # own - a faint smudge, little cover - so the brew shows through
    fn = tileable(512, 512, 0.6, 71)
    gD = g.save(np.stack([210 + 20 * fn, 220 + 20 * fn, 228 + 20 * fn, 14 + 18 * fn], -1), 'catalystwand_glass_d.dds', True)
    nif = ms.MESHDIR / 'catalystwand.nif'
    static = WORK / 'catalystwand_static.nif'
    job = [f'in {obj}', f'out {static}', 'scale 1', 'ground 0', 'origin 1', 'offset 0 0 0',
           f'mat wood diffuse={wD} normal={wN} spec=0.12 gloss=8 alpha=0 doublesided=0',
           f'mat grip diffuse={rD} normal={rN} spec=0.1 gloss=8 alpha=0 doublesided=0',
           f'mat brass diffuse={bD} normal={bN} spec=0.3 gloss=14 alpha=0 doublesided=0',
           f'mat flpliquid diffuse={LD} normal={FN} glow={LG} emit=1.0,0.45,0.1 emitmult=2.2 spec=0.1 gloss=8 alpha=0 doublesided=0',
           f'mat glass diffuse={gD} normal={gN} spec=0.8 gloss=60 alpha=blend doublesided=0']
    jf = WORK / 'wand.job'; jf.write_text('\n'.join(job) + '\n')
    r = subprocess.run([str(ms.TOOLS / 'modelconv'), str(jf)], capture_output=True, text=True)
    if r.returncode: print(r.stdout, r.stderr); raise SystemExit('modelconv failed')
    rename_root(static, 'CatalystWand')
    # (in game the liquid went unfound: modelconv names its shapes "<group>:<n>") the liquid named exactly as the game looks for it
    subprocess.run([tool('shapename'), str(static), str(static), 'Flpliquid', 'Flpliquid'], check=True)
    L = [f'base {static}', f'out {nif}'] + fx_lines()
    (WORK / 'fx.job').write_text('\n'.join(g.fx_fix(L)) + '\n')
    r = subprocess.run([str(ms.TOOLS / 'fxwrite'), str(WORK / 'fx.job')], capture_output=True, text=True)
    if r.returncode or 'no node' in r.stderr: print(r.stdout, r.stderr); raise SystemExit('fxwrite failed')
    subprocess.run([str(ms.TOOLS / 'addprn'), str(nif), str(nif), 'WeaponStaff'], check=True)
    lo, hi = M.bounds()
    print(f'{nif.name}: x {lo[0]:.1f}..{hi[0]:.1f}  y {lo[1]:.1f}..{hi[1]:.1f}  z {lo[2]:.1f}..{hi[2]:.1f}; '
          f'{sum(len(gg[5]) for gg in M.groups)} triangles; muzzle (0, {MUZZLE:.2f}, 0)')


if __name__ == '__main__':
    game()
