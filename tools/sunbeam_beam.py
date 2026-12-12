"""(Noah, Dec 12: "Our beam, sun textures") the Sunbeam's beam model, poured by Skyrim as a real beam spell (the PROJ COA_SunbeamBeam,
tools/gen_esp.py): our own geometry along +Y, as long as Dawnguard's sun beam (563 units, Skyrim stretches it to where it strikes),
covered in Dawnguard's own sun-beam textures named by path - Effects\\CloudTileLight.dds through Effects\\Gradients\\GradLightBeam.dds
(a greyscale tile coloured by its gradient: without the gradient it never showed by day), Effects\\MagicCausticTile.dds and
Effects\\FXpuffsTile.dds - each a slim tube of light flowing away from the hand, no wide flare (Auriel's own has a 14 m fan for the sky).

    python3 tools/sunbeam_beam.py"""
import math, pathlib, subprocess
ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / 'assets' / 'fx' / 'Meshes' / 'CurseOfAlduin' / 'fx' / 'sunbeam_beam.nif'
WORK = ROOT / 'build' / 'sunbeam'
FXW = pathlib.Path('/home/claude/tools/fxwrite')
LEN = 563.0
GRAD = 'Effects\\Gradients\\GradLightBeam.dds'
# name, texture, radius, colour, brightness, scroll (seconds a turn; with V growing along the beam, a positive turn runs away from the hand)
TUBES = (('SunCore', 'Effects\\CloudTileLight.dds', 3.5, '1,1,1,1', 2.2, 0.6),
         ('SunShaft', 'Effects\\CloudTileLight.dds', 8.0, '1,1,1,0.8', 1.4, 1.1),
         ('SunCaustic', 'Effects\\MagicCausticTile.dds', 10.0, '1,1,1,0.6', 1.0, 0.8),
         ('SunMotes', 'Effects\\FXpuffsTile.dds', 13.0, '1,1,1,0.45', 0.9, 1.6))


def write(out, length, fade_in, fade_out):
    L = [f'out {out}']
    sides, rows = 10, max(3, int(length / 48) + 1)
    for name, tex, r, col, sc, vs in TUBES:
        L.append(f'shape {name} tex={tex} palette={GRAD} color={col} scale={sc} blend=add vscroll={vs}')
        for j in range(rows):
            t = j / (rows - 1)
            y = (-6.0 if fade_in else 0.0) + (length + (6.0 if fade_in else 0.0)) * t
            # (fades in over the first 40 units at the palm - no hard cut - and out over the last tenth)
            a = (min(1.0, (y + 6.0) / 46.0) if fade_in else 1.0) * (min(1.0, (1.0 - t) / 0.1 + 0.15) if fade_out else 1.0)
            rr = r * (0.55 + 0.45 * min(1.0, (y + 6.0) / 60.0)) if fade_in else r
            for i in range(sides + 1):
                th = 2 * math.pi * i / sides
                L.append(f'v {rr * math.cos(th):.3f} {y:.3f} {rr * math.sin(th):.3f} {i / sides:.4f} {3.0 * y / LEN:.4f} 1 1 1 {a:.3f}')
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
    write(OUT, LEN, True, True)
    # (Noah, Dec 12, 14:17: "Make it gradually grow to its full beam size then fade coming back to the hand so it's not so sudden when
    # casting and stopping casting it") pieces 256 units long to lay the beam as it draws back into the hand after the cast ends
    # (src/WonderProps.inl SunBeamLay): the palm's piece fading in, plain pieces, the far end's piece fading out, a lone short one
    for nm, fi, fo in (('head', True, False), ('mid', False, False), ('tip', False, True), ('one', True, True)):
        write(OUT.parent / f'sunbeam_piece_{nm}.nif', 256.0, fi, fo)


if __name__ == '__main__':
    main()
