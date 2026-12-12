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
# (Dec 12, filmed by day: the cloud texture's light alone never showed - even the Dec 11 strip was only seen at night) the shaft keeps
# the Dawnguard beam's cloud of light, soft-sided; through it run a warm glow and a bright core on our own beam textures (the ones
# whose edges already fall off), so it reads by day as by night
LAYERS = (('Shaft', 12.0, '1.00,0.86,0.55,1', 6.0, -0.5, 'Effects\\CloudTileLight.dds', True),
          ('Glow', 9.0, '1.00,0.80,0.45,1', 1.6, -0.9, 'CurseOfAlduin\\alchemist\\gauntlet_beam_glow.dds', False),
          ('Core', 3.2, '1.00,0.95,0.80,1', 2.2, -1.3, 'CurseOfAlduin\\alchemist\\gauntlet_beam_core.dds', False))


def job(name, head):
    L = [f'out {OUT / name}']
    rows = 9
    for sh, w, col, sc, vs, tex, soft in LAYERS:
        L.append(f'shape {sh} tex={tex} color={col} scale={sc} blend=add vscroll={vs}')
        for r in range(rows):
            t = r / (rows - 1)
            y = 256.0 * t
            a = min(1.0, (t / 0.3) ** 1.3) if head else 1.0     # (the head fades in from nothing at the palm, within its first metre)
            ww = w * (0.35 + 0.65 * min(1.0, t / 0.3)) if head else w   # (and narrows to a point there)
            for X, uu, k in ((-ww, 0.0, 0.0 if soft else 1.0), (-ww * 0.45, 0.275, 0.75 if soft else 1.0), (0.0, 0.5, 1.0), (ww * 0.45, 0.725, 0.75 if soft else 1.0), (ww, 1.0, 0.0 if soft else 1.0)):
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
