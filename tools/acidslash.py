"""(Noah, Dec 8: "I want this to have acid slashes as a projectile for the light attack at tier 2. And then the heavy will be the area
slashes within 8 meters of the player" - his picks: candidates filmed for him to choose from) the sickle's acid slash candidates,
built on tools/arcfx.py's crescent and its own textures:

  A  acid_crescent  a sickle-curved blade of acid green, its edge hot, a wake of poison mist streaks sliding along it, a few
                    drops shed off its ends
  C  acid_cut       only the cut itself: a thin bright green line along the curve and its sparks - no body, no bloom

(B, the poison spray wave, is Skyrim's own Dragonborn poison spider spit - meshes\\actors\\dlc02\\spider_poison\\characterassets\\
expspiderprojpoisonthrown.nif - flown by src/ClassMoves.inl as it is; nothing built here.)

    python3 tools/acidslash.py  ->  assets/fx/Meshes/CurseOfAlduin/fx/acid_crescent.nif, acid_cut.nif"""
import subprocess, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import arcfx as a

GLOW = '0.32,1,0.18'          # acid green
CORE = '0.75,1,0.55'          # its edge, the green made hotter (never white)
MIST = '0.2,0.6,0.12'         # the poison wake, darker


def job(name, L):
    jf = a.WORK / f'{name}.job'; a.WORK.mkdir(parents=True, exist_ok=True); jf.write_text('\n'.join(L) + '\n')
    r = subprocess.run(['/home/claude/tools/fxwrite', str(jf)], capture_output=True, text=True)
    print(name, r.stdout.strip()[-200:], r.stderr.strip()[-400:])
    if r.returncode: raise SystemExit('fxwrite failed')


def crescent_a():
    L = [f'out {a.MESH / "acid_crescent.nif"}']
    R, HALF, P = 150.0, 52.0, 1.35     # (a sickle's tighter curve than the swords' arcs)
    for i, (t, sc) in enumerate(((P, 1.1), (P + 0.14, 0.55))):
        a.crescent(L, f'body{i}', 'arc_slash.dds', GLOW, sc * 1.4, plane='flat', tilt=t, ro=R, half=HALF, depth=10.0, bow=0.0)
    a.crescent(L, 'edge', 'arc_slash.dds', CORE, 2.6, plane='flat', tilt=P, ro=R, half=HALF - 1, depth=2.5, v0=0, v1=0.25, rows=2, bow=0.0)
    # the poison wake: wider, darker streaks trailing behind, sliding along the curve
    a.crescent(L, 'mist0', 'arc_wisp.dds', MIST, 0.55, plane='flat', tilt=P - 0.08, ro=R - 6, half=HALF + 4, depth=40.0, uscroll=0.45, bow=0.0)
    a.crescent(L, 'mist1', 'arc_wisp.dds', GLOW, 0.25, plane='flat', tilt=P + 0.1, ro=R - 4, half=HALF + 2, depth=30.0, uscroll=-0.35, bow=0.0)
    a.crescent(L, 'drops', 'arc_spark.dds', CORE, 0.6, plane='flat', tilt=P + 0.06, ro=R + 2, half=HALF + 6, depth=20.0, uscroll=0.3, bow=0.0)
    job('acid_crescent', L)


def cut_c():
    L = [f'out {a.MESH / "acid_cut.nif"}']
    R, HALF, P = 150.0, 52.0, 1.35
    a.crescent(L, 'line', 'arc_slash.dds', CORE, 3.2, plane='flat', tilt=P, ro=R, half=HALF, depth=1.6, v0=0, v1=0.2, rows=2, bow=0.0)
    a.crescent(L, 'glow', 'arc_slash.dds', GLOW, 1.2, plane='flat', tilt=P, ro=R, half=HALF - 1, depth=4.0, v0=0, v1=0.6, rows=2, bow=0.0)
    a.crescent(L, 'sparks', 'arc_spark.dds', GLOW, 0.7, plane='flat', tilt=P + 0.05, ro=R + 1, half=HALF + 4, depth=12.0, uscroll=0.4, bow=0.0)
    job('acid_cut', L)


if __name__ == '__main__':
    crescent_a(); cut_c()
