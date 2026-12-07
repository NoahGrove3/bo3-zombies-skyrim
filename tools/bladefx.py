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


def scythe(t):
    """(Noah, Dec 6: "you haven't fixed the scythe weapon look to properly align with the scythe blade" - and his standing rule: small,
    hyper-realistic particles, no glowing sheets, no blur, no layers over layers) small tongues of real filmed fire (Skyrim's own fire
    flipbook through tools/realfire.py, on the violet ramp) standing in a row along the blade's own edge, each its own phase so they
    lick independently; a few more and a little taller each tier. Hung on the scythe model's own root (src/Gun.cpp), so it sits
    exactly on the blade however the scythe is held."""
    random.seed(500 + t)
    L = []
    P = SCYTHE_LINE
    seg = [0.0]
    for i in range(1, len(P)): seg.append(seg[-1] + math.dist(P[i - 1], P[i]))
    tot = seg[-1]
    def at(d):   # the point d along the blade, and its in-plane normal (toward the blade's outer edge)
        for i in range(1, len(P)):
            if seg[i] >= d or i == len(P) - 1:
                f = (d - seg[i - 1]) / max(1e-6, seg[i] - seg[i - 1])
                x = P[i - 1][0] + (P[i][0] - P[i - 1][0]) * f; y = P[i - 1][1] + (P[i][1] - P[i - 1][1]) * f
                tx, ty = P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1]; n = math.hypot(tx, ty) or 1.0
                nx, ny = -ty / n, tx / n
                if ny < 0: nx, ny = -nx, -ny
                return x, y, nx, ny
    count = [10, 13, 16, 20][t]
    h = [5.0, 6.0, 7.0, 8.5][t]
    for k in range(count):
        d = tot * (0.06 + 0.88 * (k + random.uniform(-0.3, 0.3)) / (count - 1))
        x, y, nx, ny = at(max(0.0, min(tot, d)))
        taper = math.sin(math.pi * min(1.0, max(0.0, d / tot))) ** 0.6   # (smaller toward the heel and the point)
        hh = h * (0.55 + 0.45 * taper) * random.uniform(0.8, 1.15)
        w = hh * 0.32
        side = random.uniform(-0.6, 0.6)
        card(L, f'f{k}', FX + 'alch_fire.dds', '0.75,0.7,0.8', 1.0, w, -hh * 0.15, hh,
             (x + nx * 0.8, y + ny * 0.8, side), (16, 8), random.uniform(26, 34), random.uniform(0, 4))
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
