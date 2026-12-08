"""(Noah: "the glowing purple crystal in the center of the mace's head to have purple flames that grow stronger each upgrade ...
In the Spellsword class, the Madness Sword should also have this same effect style ... a dark red flame surrounding the blade
that grows in power and visually as you upgrade the sword") the two class weapons' fire, one model per tier (0 Base .. 3
Legendary), hung on the weapon in your hand by Gun.cpp (its WEAPON node: the weapon's own space - the blade up its +Y):

  maceflame_<t>.nif  violet tongues of fire wreathing the mace's crystal (at y 48.4, tools/wonderprops.py mace), more of them,
                     taller and brighter each tier; a glow at its heart; from Tier II embers drifting off
  madflame_<t>.nif   dark red fire running up the Madness Sword's blade (y 6..62), thicker, taller and hotter each tier;
                     from Tier II embers streaming off; at Legendary a hot core along the edge

All 60 fps flipbooks (tools/alchfx.py ground_fire, tools/motes.py).     python3 tools/bladefx.py"""
import math, pathlib, random, subprocess

ROOT = pathlib.Path(__file__).resolve().parent.parent
MESH = ROOT / 'assets' / 'fx' / 'Meshes' / 'CurseOfAlduin' / 'fx'
WORK = ROOT / 'build' / 'bladefx'
FX = 'CurseOfAlduin\\fx\\'


def card(L, name, tex, col, sc, w, h0, h1, at, flip=None, fps=60, phase=0.0):
    L.append(f'shape {name} tex={tex} color={col},1 scale={sc} blend=add billboard=2 ' + (f'flip={flip[0]}x{flip[1]} fps={fps} phase={phase:.2f} ' if flip else '') + f'at={at[0]:.2f},{at[1]:.2f},{at[2]:.2f}')
    cu, cv = (1 / flip[0], 1 / flip[1]) if flip else (1, 1)
    for X, Y, u, v in ((-w, h1, 0, 0), (w, h1, cu, 0), (w, h0, cu, cv), (-w, h0, 0, cv)):
        L.append(f'v {X:.2f} {Y:.2f} 0 {u} {v} 1 1 1 1')
    L += ['t 0 1 2', 't 0 2 3']


def write(L, name):
    WORK.mkdir(parents=True, exist_ok=True); MESH.mkdir(parents=True, exist_ok=True)
    out = MESH / name
    jf = WORK / (out.stem + '.job'); jf.write_text('\n'.join([f'out {out}'] + L) + '\n')
    r = subprocess.run(['/home/claude/tools/fxwrite', str(jf)], capture_output=True, text=True)
    print(name, r.stdout.strip(), r.stderr.strip())
    if r.returncode: raise SystemExit('fxwrite failed')


def sheath(L, name, tex, tint, sc, y0, y1, w, rep, scroll, ang, fade_in=0.15, fade_out=0.3, segs=14):
    """a sheet of fire lying along the weapon (its +Y): across it +-w turned ang degrees about Y, the flame sliding along
    it forever (vscroll), fading to nothing at both ends by its vertex colours - it lies on the blade, it doesn't stand up
    through it, and no edge of it ever shows"""
    a = math.radians(ang); ax, az = math.cos(a), math.sin(a)
    L.append(f'shape {name} tex={tex} color={tint},1 scale={sc} blend=add single=0 vscroll={scroll:.2f}')
    for k in range(segs + 1):
        f = k / segs
        y = y0 + (y1 - y0) * f
        fade = min(1.0, f / fade_in) * min(1.0, (1 - f) / fade_out)
        fade = fade * fade * (3 - 2 * fade)
        v = f * rep
        for side, uu in ((-1, 0.0), (1, 1.0)):
            L.append(f'v {side * w * ax:.3f} {y:.3f} {side * w * az:.3f} {uu} {v:.4f} {fade:.3f} {fade:.3f} {fade:.3f} 1')
    for k in range(segs):
        a0 = 2 * k
        L += [f't {a0} {a0 + 1} {a0 + 3}', f't {a0} {a0 + 3} {a0 + 2}']


def mace(t):
    """(Noah: "the purple fire after images should follow the mace smoothly, not spaced out ... a weird circle thing in the mace
    head ... the glow effect should be much higher quality, not a solid purple line") the Shadowflame mace's fire, all in the
    mace's own space so it moves with every swing, no gaps: tongues of violet flame (tools/alchfx.py's soft-edged pillar_flame,
    recoloured) rising out of the cage round the crystal (30.6..41.8 up the haft, the head's top at 44.7), on camera-facing
    cards so it always reads as fire; inside the crystal a churning heart of the same flame and a soft glow. Bigger and
    brighter each tier; from Tier II embers drifting up"""
    random.seed(100 + t)
    L = []
    cy = 36.2
    tex = FX + 'pillar_flame_violet.dds'
    w, top, sc = [(4.2, 11.0, 1.15), (5.0, 14.0, 1.3), (5.8, 17.0, 1.45), (6.8, 21.0, 1.65)][t]
    n = 4 + t
    for k in range(n):   # the fire round the head
        a = 2 * math.pi * k / n
        card(L, f'f{k}', tex, random.choice(('1,1,1', '0.95,0.9,1', '1,0.95,1')), sc, w * random.uniform(0.85, 1.1), -2.0, top * random.uniform(0.85, 1.1),
             (math.cos(a) * 1.6, cy + 2.5 + random.uniform(-1, 1), math.sin(a) * 1.6), (16, 8), random.uniform(52, 64), random.uniform(0, 2.1))
    # inside the crystal: its heart, a small flame turning in the glass, and a soft violet glow
    card(L, 'heart', tex, '1,0.9,1', 1.5, 2.0, -5.0, 5.5, (0, cy - 1.5, 0), (16, 8), 48, 0.7)
    card(L, 'heart2', tex, '0.85,0.7,1', 1.3, 1.6, -4.0, 4.5, (0, cy - 0.5, 0), (16, 8), 40, 1.6)
    card(L, 'glow', FX + 'glow_disc.dds', '0.55,0.22,0.9', 1.2, 7.5 + t, -8.5 - t, 8.5 + t, (0, cy, 0))
    if t >= 2:
        for k in range(t):
            card(L, f'e{k}', FX + 'motes_rise.dds', '0.6,0.35,1', 1.3, 6, 0, 22 + 5 * t, (0, cy + 4, 0), (16, 16), random.uniform(54, 66), k * 0.9)
    write(L, f'maceflame_{t}.nif')


def madness(t):
    """dark red fire sheathing the Madness Sword's blade (y 6..62): two crossed sheets along the blade, the flame flowing
    along it; thicker and hotter each tier, a second, wilder layer from Tier I, embers from Tier II"""
    random.seed(200 + t)
    L = []
    y0, y1 = 7.0, 63.0
    w, sc = [(4.6, 1.0), (5.6, 1.2), (6.8, 1.45), (8.0, 1.75)][t]
    for k, ang in enumerate((0, 90)):
        sheath(L, f'f{k}', FX + 'blade_flame_red.dds', '1,1,1', sc, y0, y1, w, 1.6, -1.3 - 0.25 * k, ang, 0.12, 0.25)
    if t >= 1:
        for k, ang in enumerate((45, 135)):
            sheath(L, f'g{k}', FX + 'blade_flame_red.dds', '0.85,0.8,0.8', sc * 0.65, y0 + 3, y1 + 4, w * 1.35, 2.6, -0.9, ang, 0.15, 0.3)
    if t >= 2:
        for k in range(t + 1):
            card(L, f'e{k}', FX + 'motes_rise.dds', '0.85,0.15,0.05', 1.5, 5, 0, 22 + 6 * t, (0, y0 + 16 * k + 6, 0), (16, 16), random.uniform(54, 66), k * 1.1)
    write(L, f'madflame_{t}.nif')


# (Noah, Dec 5: "The weapon visual effect on the scythe blade looks wrong it just looks like an enchanted weapon instead of a purple flaming
# scythe blade") the Shadowflame Scythe's blade burning in violet fire: the fire's sheath laid along the blade's own curve (its middle
# line read off the Dragon Priest scythe's blade, Meshes/CurseOfAlduin/reapers/dragonpriest.nif - from the haft's head out to its point),
# two crossed sheets of it, the flame running along the edge forever; wider and hotter each tier, embers rising off it from Tier II
SCYTHE_LINE = [(4.6, 71.5), (-1.0, 71.7), (-6.7, 72.7), (-12.3, 72.1), (-17.9, 73.3), (-23.5, 72.3), (-29.1, 70.9), (-34.7, 68.0),
               (-40.3, 66.1), (-46.0, 62.4), (-51.6, 52.0), (-56.5, 41.5)]


def ribbon(L, name, tex, tint, sc, pts, w, rep, scroll, plane, fade_in=0.12, fade_out=0.22, lift=0.0):
    """a sheet of fire along a curve in the weapon's x-y plane: across it +-w in the plane (plane=True) or out of it (z), the flame
    sliding along it forever, faded out at both ends"""
    P = [(x, y) for x, y in pts]
    seg = [0.0]
    for i in range(1, len(P)): seg.append(seg[-1] + math.dist(P[i - 1], P[i]))
    tot = seg[-1]
    L.append(f'shape {name} tex={tex} color={tint},1 scale={sc} blend=add single=0 vscroll={scroll:.2f}')
    for i, (x, y) in enumerate(P):
        a, b = P[max(0, i - 1)], P[min(len(P) - 1, i + 1)]
        tx, ty = b[0] - a[0], b[1] - a[1]; n = math.hypot(tx, ty) or 1.0
        nx, ny = -ty / n, tx / n
        if ny < 0: nx, ny = -nx, -ny                       # (the in-plane side up, off the blade's back)
        f = seg[i] / tot
        fade = min(1.0, f / fade_in) * min(1.0, (1 - f) / fade_out)
        fade = fade * fade * (3 - 2 * fade)
        v = f * rep
        for side, uu in ((-1, 0.0), (1, 1.0)):
            if plane: X, Y, Z = x + side * w * nx + nx * lift, y + side * w * ny + ny * lift, 0.0
            else: X, Y, Z = x + nx * lift, y + ny * lift, side * w
            L.append(f'v {X:.3f} {Y:.3f} {Z:.3f} {uu} {v:.4f} {fade:.3f} {fade:.3f} {fade:.3f} 1')
    for k in range(len(P) - 1):
        a0 = 2 * k
        L += [f't {a0} {a0 + 1} {a0 + 3}', f't {a0} {a0 + 3} {a0 + 2}']


# (Dec 7) the Dragon Priest scythe's blade outline, read off its Blade:1 shape (Meshes/CurseOfAlduin/reapers/dragonpriest.nif, the
# model's own space): its back and its cutting edge, every 2 units from the heel to the point
BLADE_BACK = [(4.72, 74.96), (2.73, 75.11), (0.73, 75.3), (-0.73, 75.52), (-2.68, 76.01), (-4.62, 76.5), (-7.75, 76.8), (-9.76, 76.78), (-11.74, 76.48), (-12.38, 76.4), (-14.37, 76.64), (-16.35, 76.97), (-19.77, 76.67), (-21.74, 76.32), (-23.68, 75.78), (-25.86, 75.28), (-27.78, 74.75), (-29.66, 74.02), (-32.15, 72.89), (-34.0, 72.11), (-35.79, 71.23), (-37.03, 70.24), (-38.91, 69.58), (-40.72, 68.68), (-42.56, 66.7), (-44.1, 65.4), (-45.91, 64.52), (-48.04, 62.62), (-49.15, 60.94), (-50.78, 59.55), (-51.95, 57.91), (-53.13, 56.27), (-54.13, 54.54), (-54.62, 52.35), (-55.2, 50.41), (-55.75, 48.46), (-56.28, 46.5), (-56.75, 44.51), (-57.9, 42.84)]
BLADE_EDGE = [(4.47, 67.75), (2.47, 67.9), (0.47, 67.99), (-2.02, 68.2), (-4.0, 68.49), (-5.92, 69.07), (-6.96, 69.39), (-8.98, 69.45), (-10.96, 69.21), (-13.87, 69.42), (-15.86, 69.68), (-17.86, 69.93), (-18.62, 70.22), (-20.61, 70.0), (-22.61, 69.79), (-24.4, 69.45), (-26.44, 69.38), (-28.33, 68.71), (-29.7, 68.16), (-31.54, 67.37), (-33.41, 66.63), (-35.49, 65.72), (-37.26, 64.72), (-39.1, 63.9), (-40.18, 63.03), (-41.61, 61.56), (-43.24, 60.4), (-43.73, 60.3), (-44.85, 58.63), (-46.2, 57.08), (-47.74, 55.64), (-49.08, 54.09), (-51.05, 52.88), (-52.26, 51.25), (-53.19, 49.47), (-54.11, 47.7), (-55.28, 46.04), (-55.51, 43.93), (-56.52, 42.2)]


def scythe(t):
    """(Noah, Dec 7: "for weapon effects it should take the shape of the weapon so the scythe blade shadow flame effect should be along
    the edges of the blade part of the scythe model so it doesn't look like a bunch of individual tiny flames just placed on the top of
    the blade") the blade sheathed in violet fire along its own outline: real filmed flame (Skyrim's fire flipbook, tools/realfire.py, the
    violet ramp) rising off the back and off the cutting edge from heel to point - quads rooted on the edge itself, overlapping so the
    flame runs unbroken along it, each leaning a little out of the blade's plane so it has depth; lower at the heel and the point,
    a little taller each tier. One sheath, never stacked."""
    random.seed(700 + t)
    L = []
    hmax = [3.6, 4.4, 5.2, 6.2][t]
    quads = []
    # (Dec 7: his new scythe, made from his reference - three blades: the great crescent, the lower curl and the foot's hook)
    # the outlines of its blades, traced off the clean picture into the model's space (tools/bladeoutline.py), each point with
    # the way out of the blade
    import json
    lines = json.load(open(pathlib.Path(__file__).with_name('scythe_outline.json')))['lines']
    for line in lines:
        n = len(line)
        for k in range(n):
            a, b = line[max(0, k - 1)], line[min(n - 1, k + 1)]
            tx, ty = b[0] - a[0], b[1] - a[1]; ln = math.hypot(tx, ty) or 1.0; tx, ty = tx / ln, ty / ln
            nx, ny = line[k][2], line[k][3]
            f = k / (n - 1)
            taper = math.sin(math.pi * min(1.0, 0.08 + f * 0.92)) ** 0.5   # (low at the ends, coming to a point)
            h = hmax * (0.45 + 0.55 * taper) * random.uniform(0.85, 1.15)
            w = 2.1
            lean = random.uniform(-0.45, 0.45)   # (out of the blade's plane, either way: depth, not a flat sheet)
            x0, y0 = line[k][0], line[k][1]
            quads.append((x0, y0, tx, ty, nx, ny, h, w, lean))
    # 12 flame shapes, each its own phase: a shape's quads lie far apart along the blade, so no two neighbours flicker alike
    S = 12
    for g in range(S):
        L.append(f'shape f{g} tex={FX}alch_fire.dds color=0.8,0.75,0.85,1 scale=1.0 blend=add single=0 flip=16x8 fps={random.uniform(26, 34):.1f} phase={random.uniform(0, 4):.2f} at=0,0,0')
        vi = 0
        for q in quads[g::S]:
            x0, y0, tx, ty, nx, ny, h, w, lean = q
            cu, cv = 1 / 16, 1 / 8
            mir = random.random() < 0.5
            u0, u1 = (cu, 0.0) if mir else (0.0, cu)
            base = -0.6
            for (along, up, u, v) in ((-w, h, u0, 0.0), (w, h, u1, 0.0), (w, base, u1, cv), (-w, base, u0, cv)):
                X = x0 + tx * along + nx * up * (1 - abs(lean) * 0.4)
                Y = y0 + ty * along + ny * up * (1 - abs(lean) * 0.4)
                Z = up * lean
                fade = 1.0 if up > 0 else 0.6
                L.append(f'v {X:.3f} {Y:.3f} {Z:.3f} {u:.5f} {v:.5f} {fade} {fade} {fade} 1')
            L += [f't {vi} {vi + 1} {vi + 2}', f't {vi} {vi + 2} {vi + 3}']
            vi += 4
    out = MESH / f'scytheflame_{t}.nif'
    WORK.mkdir(parents=True, exist_ok=True)
    import realfire
    jf = WORK / (out.stem + '.job'); jf.write_text('\n'.join([f'out {out}'] + realfire.fix(L, 'violet')) + '\n')
    r = subprocess.run(['/home/claude/tools/fxwrite', str(jf)], capture_output=True, text=True)
    print(out.name, r.stdout.strip()[-120:], r.stderr.strip()[-200:])
    if r.returncode: raise SystemExit('fxwrite failed')


def main():
    import sys
    if 'scythe' in sys.argv[1:]:
        for t in range(4): scythe(t)
        return
    for t in range(4):
        mace(t)
        madness(t)
        scythe(t)


if __name__ == '__main__':
    main()
