"""(Noah, Dec 11: "Sunbeam should be the normal Skyrim sun beam the one you made is too large and there is a hard cut on the visuals in
between the hand and the beam" - his pick "Dawnguard light beam") the Sunbeam's shaft made of the Dawnguard light beam's own textures
(Effects\\CloudTileLight.dds, the shaft's soft cloud of light): thin, warm, flowing away from the hand. Two models, each a 256-unit
segment along +Y laid end to end by src/WonderProps.inl SunBeamLay and turned face-on to the camera: sunbeam_seg.nif, and
sunbeam_head.nif - the first, fading in from nothing at the hand so there is no hard edge where it leaves the palm.

    python3 tools/sunbeam.py"""
import pathlib, subprocess
ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / 'assets' / 'fx' / 'Meshes' / 'CurseOfAlduin' / 'fx'
WORK = ROOT / 'build' / 'sunbeam'
FXW = pathlib.Path('/home/claude/tools/fxwrite')
TEX = 'Effects\\CloudTileLight.dds'
# (Noah, Dec 12: "its beam animation looks like it's moving the wrong direction and it just looks like a rectangle") the light flows
# from the hand outward (the scroll turned round), and each layer fades to nothing at its sides (a middle row of vertices, the edges
# black and clear) so the shaft reads as a soft beam, not a flat strip
# (Dec 12, filmed twice: an added light alone all but vanishes against a bright day) the soft shaft is added light; the core a thin
# line of warm white laid over (alpha blended), so it reads by day as by night
LAYERS = (('Shaft', 12.0, '1.00,0.86,0.55,1', 6.0, -0.5, 'add'), ('Core', 2.6, '1.00,0.95,0.80,0.75', 1.6, -0.8, 'alpha'))   # name, half-width, colour, brightness, scroll


def job(name, head):
    L = [f'out {OUT / name}']
    rows = 9
    for sh, w, col, sc, vs, bl in LAYERS:
        L.append(f'shape {sh} tex={TEX} color={col} scale={sc} blend={bl} vscroll={vs}')
        for r in range(rows):
            t = r / (rows - 1)
            y = 256.0 * t
            a = min(1.0, (t / 0.3) ** 1.3) if head else 1.0     # (the head fades in from nothing at the palm, within its first metre)
            ww = w * (0.35 + 0.65 * min(1.0, t / 0.3)) if head else w   # (and narrows to a point there)
            for X, uu, k in ((-ww, 0.0, 0.0), (-ww * 0.45, 0.275, 0.75), (0.0, 0.5, 1.0), (ww * 0.45, 0.725, 0.75), (ww, 1.0, 0.0)):
                L.append(f'v {X:.3f} {y:.3f} 0 {uu} {2.0 * (1 - t):.4f} {k} {k} {k} {a * k:.3f}')
        for r in range(rows - 1):
            i = 5 * r
            for c in range(4):
                L += [f't {i + c} {i + c + 1} {i + c + 6}', f't {i + c} {i + c + 6} {i + c + 5}']
    WORK.mkdir(parents=True, exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)
    j = WORK / (name + '.job'); j.write_text('\n'.join(L) + '\n')
    r = subprocess.run([str(FXW), str(j)], capture_output=True, text=True)
    if r.returncode: print(r.stdout, r.stderr); raise SystemExit('fxwrite failed')
    print('wrote', OUT / name)


if __name__ == '__main__':
    job('sunbeam_seg.nif', False)
    job('sunbeam_head.nif', True)
