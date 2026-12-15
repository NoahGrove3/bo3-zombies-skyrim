"""(Noah, Dec 15: "the beam is also still drawn on and isnt attached to the weapon when attacking. I also want all the visuals in my mod
to show up for other players" and "the beams dont look as strong as they should look" - his pick "Library + real spells") each beam
poured by Skyrim itself as a real beam spell from the wand's tip, so it stays on the weapon and every co-op player sees it: one piece
563 units along +Y (Skyrim stretches it to where it strikes), the laid beams' own strands half again as thick and brighter, and fine
sparks of real Skyrim particles shed all along it (tools/modelconv/psysgraft.cpp).

    python3 tools/beamproj.py"""
import pathlib, subprocess, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import catalystbeam, arcaneray
ROOT = pathlib.Path(__file__).resolve().parent.parent
FX = ROOT / 'assets' / 'fx' / 'Meshes' / 'CurseOfAlduin' / 'fx'
LEN = 563.0
VFX = '/tmp/claude-0/vfx/meshes/'

catalystbeam.LEN = LEN
catalystbeam.TWIST = 2.2
catalystbeam.BRAID_R = 6.5
catalystbeam.STRANDS = tuple((n, t, g, r * 1.5, a, sc * 1.35, vs) for n, t, g, r, a, sc, vs in catalystbeam.STRANDS)
arcaneray.LEN = LEN
arcaneray.TUBES = tuple((n, t, g, r * 1.6, c, sc * 1.4, vs) for n, t, g, r, c, sc, vs in arcaneray.TUBES)
catalystbeam.write(FX / 'catalyst_beam_base.nif', True, True)
arcaneray.write(FX / 'arcane_ray_base.nif', True, True)


def sparks(base, out, cols):
    lines = [f'point edge 0 {LEN * i / 40:.1f} 0' for i in range(2, 41)]
    for k, (c2, c3) in enumerate(cols):
        lines += [f'sys beam_spark{k} {VFX}dlc02/effects/dlc2castlekarstaagtorch.nif 2 edge', 'set rate 70', 'set life 0.5 0.2',
                  'set size 0.7 0.25', 'set speed 30 20', 'set grav 0', 'set scale 1 0.2', f'set c1 {c2} 0', f'set c2 {c2} 1',
                  f'set c3 {c3} 0', 'set fade 0.05 0.5']
    spec = ROOT / 'build' / 'fxlib' / (out.stem + '.txt')
    spec.parent.mkdir(parents=True, exist_ok=True)
    spec.write_text('\n'.join(lines) + '\n')
    r = subprocess.run(['/home/claude/tools/psysgraft', str(base), str(out), str(spec)], capture_output=True, text=True)
    print(r.stdout.strip() or r.stderr.strip())


sparks(FX / 'catalyst_beam_base.nif', FX / 'catalyst_beam_proj.nif', [('0.7 1 0.4', '0.1 0.5 0.05'), ('1 0.6 0.3', '0.6 0.1 0.02'), ('0.7 0.6 1', '0.3 0.1 0.6')])
sparks(FX / 'arcane_ray_base.nif', FX / 'arcane_ray_proj.nif', [('0.75 0.88 1', '0.2 0.4 1')])
# the Sunbeam (his approved look kept) with fine gold motes shed along it
sparks(FX / 'sunbeam_beam.nif', FX / 'sunbeam_beam_fx.nif', [('1 0.95 0.7', '1 0.6 0.15')])
