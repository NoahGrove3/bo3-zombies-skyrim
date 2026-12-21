"""(Noah, Dec 12, 14:38: "make the Catalyst Wand a beam of energy combining the element effects from alchemist classes spells" - his
pick "All six braided") the Catalyst Wand's beam: six thin strands twisted round one another, each one of the Alchemist's six spells in
Skyrim's own effect textures coloured by Skyrim's own gradients - poison (MagicCausticTile, GradPoisonForm), fire (FXFireScrollTileGrey,
GradFireStream02), frost (CloudTileLight, GradFrostEnch), shock (ShockTile01, GradShockEnch), deathbell spores (FXpuffsTile,
GradPurple05) and drain (CloudTileLight, GradRedBright). Each strand's texture flows away from the wand.

Laid by src/WonderProps.inl CatBeamLay in pieces 256 units long along +Y (one whole turn of the braid a piece, so they join): the
wand's piece fading in from nothing at the glass ball, plain pieces, the far end's fading out, a lone short one.

    python3 tools/catalystbeam.py"""
import math, pathlib, subprocess
ROOT = pathlib.Path(__file__).resolve().parent.parent
OUTDIR = ROOT / 'assets' / 'fx' / 'Meshes' / 'CurseOfAlduin' / 'fx'
WORK = ROOT / 'build' / 'catalystbeam'
FXW = pathlib.Path('/home/claude/tools/fxwrite')
LEN = 256.0
TWIST = 1.0            # turns of the braid a piece
BRAID_R = 4.6          # how far each strand winds from the beam's middle
SIDES, ROWS = 6, 49    # (round each strand, along each piece)
OPEN = 50.0           # (units over which the braid opens out from the wand)
# name, texture, gradient, strand radius, alpha, brightness, scroll (seconds a turn of the texture)
# (Dec 12, seen in game: six strands of similar brightness added up to white - each now in its own strong colour, softer, so each reads)
STRANDS = (('CatPoison', 'Effects\\MagicCausticTile.dds', 'Effects\\Gradients\\GradGreenEnch.dds', 2.2, 0.9, 1.5, 0.7),
           ('CatFire', 'Effects\\FXFireScrollTileGrey.dds', 'Effects\\Gradients\\GradFireStream02.dds', 2.3, 0.9, 1.6, 0.5),
           ('CatFrost', 'Effects\\CloudTileLight.dds', 'Effects\\Gradients\\GradFrostEnch.dds', 2.0, 0.7, 0.9, 0.9),
           ('CatShock', 'Effects\\ShockTile01.dds', 'Effects\\Gradients\\GradShockEnch.dds', 1.8, 0.8, 1.4, 0.35),
           ('CatSpore', 'Effects\\FXpuffsTile.dds', 'Effects\\Gradients\\GradPurpleEnch.dds', 2.3, 0.9, 1.5, 1.2),
           ('CatDrain', 'Effects\\CloudTileLight.dds', 'Effects\\Gradients\\GradRedEnch.dds', 2.2, 0.9, 1.6, 0.8))


def norm(v):
    l = math.sqrt(sum(c * c for c in v)) or 1.0
    return tuple(c / l for c in v)


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def write(out, fade_in, fade_out):
    L = [f'out {out}']
    sides, rows = SIDES, ROWS
    braided = [st for st in STRANDS if (len(st) < 8 or st[7] is None) and 'phase' not in (st[8] if len(st) > 8 else {})]
    for k, st in enumerate(STRANDS):
        name, tex, grad, r, alpha, sc, vs = st[:7]
        own = st[7] if len(st) > 7 else None   # (Dec 21: a strand of its own radius - the core, 0 - wound apart from the braid)
        ex = st[8] if len(st) > 8 else {}      # (Dec 21, 18:35: soft edges (falloff), swirl (uscroll), flicker (pulse), uneven thickness (lump), phase)
        extra = (' falloff=1' if ex.get('falloff') else '') + (f" uscroll={ex['uscroll']}" if ex.get('uscroll') else '') + \
                (' pulse=' + ','.join(f'{v:g}' for v in ex['pulse']) if ex.get('pulse') else '')
        L.append(f'shape {name} tex={tex} palette={grad} color=1,1,1,{alpha} scale={sc} blend=add vscroll={vs}{extra}')
        phase = 2 * math.pi * (ex['phase'] if 'phase' in ex else (braided.index(st) if st in braided else 0) / max(1, len(braided)))
        lump = ex.get('lump', 0.0)
        for j in range(rows):
            t = j / (rows - 1)
            y = LEN * t
            th = 2 * math.pi * TWIST * t + phase
            # (the braid gathers to a point at the wand and opens out over the first 50 units - no hard start)
            br = (BRAID_R if own is None else own) * (min(1.0, 0.15 + y / OPEN) if fade_in else 1.0)
            c = (br * math.cos(th), y, br * math.sin(th))
            tang = norm((-br * math.sin(th) * 2 * math.pi * TWIST / LEN, 1.0, br * math.cos(th) * 2 * math.pi * TWIST / LEN))
            n = norm(cross(tang, (math.cos(th), 0.0, math.sin(th))))
            b = norm(cross(tang, n))
            a = (min(1.0, y / 40.0) if fade_in else 1.0) * (min(1.0, (1.0 - t) / 0.12) if fade_out else 1.0)
            rr = r * (0.4 + 0.6 * min(1.0, y / 50.0)) if fade_in else r
            if lump:   # (thicker and thinner along it, looping each piece so the pieces join)
                rr *= 1.0 + lump * (0.6 * math.sin(2 * math.pi * 7 * t + 3 * phase) + 0.4 * math.sin(2 * math.pi * 17 * t + phase))
            for i in range(sides + 1):
                ph = 2 * math.pi * i / sides
                p = tuple(c[m] + rr * (math.cos(ph) * n[m] + math.sin(ph) * b[m]) for m in range(3))
                L.append(f'v {p[0]:.3f} {p[1]:.3f} {p[2]:.3f} {i / sides:.4f} {2.0 * y / LEN:.4f} 1 1 1 {a:.3f}')
                if ex.get('falloff'):
                    L.append('n ' + ' '.join(f'{math.cos(ph) * n[m] + math.sin(ph) * b[m]:.4f}' for m in range(3)))
        for j in range(rows - 1):
            for i in range(sides):
                a0 = j * (sides + 1) + i
                b0 = a0 + sides + 1
                L += [f't {a0} {a0 + 1} {b0 + 1}', f't {a0} {b0 + 1} {b0}']
    WORK.mkdir(parents=True, exist_ok=True); out.parent.mkdir(parents=True, exist_ok=True)
    j = WORK / (out.stem + '.job'); j.write_text('\n'.join(L) + '\n')
    r = subprocess.run([str(FXW), str(j)], capture_output=True, text=True)
    if r.returncode: print(r.stdout, r.stderr); raise SystemExit('fxwrite failed')
    print('wrote', out)


def main():
    for nm, fi, fo in (('head', True, False), ('mid', False, False), ('tip', False, True), ('one', True, True)):
        write(OUTDIR / f'catalyst_beam_{nm}.nif', fi, fo)


if __name__ == '__main__':
    main()
