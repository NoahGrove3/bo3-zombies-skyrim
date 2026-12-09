"""(Noah, Dec 8, 23:17: "for the weapon slashes don't use our old ones you made. I want you to make new hyper realistic magical slashes
that come from the blade at the same angle the blade is being swung and have a particle effect trail as they travel and disappear
fading away after 10m make the flashes kind of fast moving through the air so it looks like it has some power") the sickle's acid
slash, made new - nothing of tools/arcfx.py's crescents or textures. Built from Skyrim's own effect textures:

  textures\\effects\\fxglowspotlinear.dds      sampled across its middle: a razor-thin line of light, the cutting edge
  textures\\effects\\enchflameproject01.dds    the enchantment's flowing wisps: the acid body streaming back along the curve
  textures\\effects\\fxglowysparksmoving.dds   its 4x4 sheet of fine glints: sparks shed off the trailing edge

Two shapes for his pick from clips (dev `acidslash 0|1`):
  0  acid_slash_edge   a thin hooked cut - the edge line and a slim body behind it, like the sickle's own blade curve
  1  acid_slash_heavy  the same cut with a deeper, brighter acid body and more sparks
and the trail it leaves (Dec 9, his pick: the Streak ribbon, short):
     acid_slash_trail  one length of an unbroken streak along its path, laid down as it flies and faded over 0.3 s

The model's frame (src/Gun.cpp SlashTurn): +Y the flight, X across, the cut lying in the X-Y plane; the swing's roll turns it.

    python3 tools/acidslash.py  ->  assets/fx/Meshes/CurseOfAlduin/fx/acid_slash_edge.nif, acid_slash_heavy.nif, acid_slash_trail.nif"""
import math, subprocess, pathlib
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
MESH = ROOT / 'assets' / 'fx' / 'Meshes' / 'CurseOfAlduin' / 'fx'
WORK = ROOT / 'build' / 'acidslash'
LINE, FLOW, GLINT = 'Effects\\fxglowspotlinear.dds', 'Effects\\enchflameproject01.dds', 'Effects\\fxglowysparksmoving.dds'
HOT, ACID, DEEP = '0.5,1,0.3', '0.16,1,0.1', '0.1,0.7,0.06'   # (seen in game against the sky: the paler greens read white)


def arc_band(L, name, tex, col, scale, *, R, half, w_out, w_in, uv, alpha_in=1.0, uscroll=None, flip=None, segs=64, rows=5, stand=False):
    """a band along a hooked curve: from w_out ahead of the curve to w_in behind it (both thinning to nothing at the tips, the
    trailing tip drawn out longer - a sickle's hook, not a moon). uv(s, r) -> texture coordinates (s along 0..1, r across 0..1)"""
    head = f'shape {name} tex={tex} color={col},1 scale={scale} blend=add single=0 falloff=0'
    if uscroll: head += f' uscroll={uscroll}'
    if flip: head += f' flip={flip[0]}x{flip[1]} fps={flip[2]}'
    L.append(head)
    for i in range(segs + 1):
        s = i / segs
        a = math.radians(-half + 2 * half * s)
        # the hook: the curve tightens toward its trailing tip (s -> 1), as the sickle's blade does toward its point
        r = R * (1.0 - 0.22 * s ** 2.2)
        cx, cy = r * math.sin(a), r * math.cos(a) - R          # (its middle at the origin, the curve bowed forward, +Y)
        nx, ny = math.sin(a), math.cos(a)
        taper = math.sin(math.pi * min(1.0, s * 1.08)) ** 0.8 if s < 0.93 else max(0.0, (1 - s) / 0.07) * 0.35
        for j in range(rows + 1):
            t = j / rows
            off = w_out * taper * (1 - t) - w_in * taper * t
            if stand:   # (a ribbon standing up off the curve, across the swing's plane: the cut's thickness, seen from behind)
                x, y, z = cx, cy, off
                al = math.sin(math.pi * t) ** 1.5
            else:
                x, y, z = cx + nx * off, cy + ny * off, 0.0
                al = (1 - t) + t * alpha_in
            u, v = uv(s, t)
            L.append(f'v {x:.3f} {y:.3f} {z:.3f} {u:.4f} {v:.4f} 1 1 1 {al:.3f}')
    for i in range(segs):
        for j in range(rows):
            a0 = i * (rows + 1) + j; b0 = a0 + rows + 1
            L += [f't {a0} {b0} {a0 + 1}', f't {a0 + 1} {b0} {b0 + 1}']


def cut(name, heavy):
    L = [f'out {MESH / (name + ".nif")}']
    R, half = 96.0, 58.0          # (about 2.6 m across its ends)
    # the edge: the spot texture sampled across its middle row - bright on the line, nothing either side
    arc_band(L, 'edge', LINE, HOT, 4.2 if heavy else 3.6, R=R, half=half, w_out=1.6, w_in=1.6, uv=lambda s, t: (t, 0.5), rows=2)
    # the body: the acid streaming back along the curve, dying away behind the edge
    arc_band(L, 'body', FLOW, ACID, 2.2 if heavy else 1.6, R=R, half=half, w_out=0.5, w_in=24.0 if heavy else 13.0,
             uv=lambda s, t: (s * 2.0, 0.15 + t * 0.7), alpha_in=0.0, uscroll=-0.9)
    # its thickness across the swing's plane: the acid standing up off the edge, thinning to nothing above and below (so the cut
    # reads from behind, not only from above)
    arc_band(L, 'core', FLOW, ACID, 3.4 if heavy else 2.8, R=R, half=half, w_out=24.0 if heavy else 16.0, w_in=24.0 if heavy else 16.0,
             uv=lambda s, t: (s * 2.0, 0.2 + t * 0.6), uscroll=-1.1, stand=True, rows=6)
    arc_band(L, 'line', LINE, HOT, 4.5 if heavy else 4.0, R=R, half=half, w_out=3.5, w_in=3.5, uv=lambda s, t: (t, 0.5), stand=True, rows=2)
    # the sparks: fine glints peeling off its trailing side
    arc_band(L, 'glints', GLINT, HOT, 2.4 if heavy else 1.8, R=R - 6, half=half + 2, w_out=0.0, w_in=34.0 if heavy else 22.0,
             uv=lambda s, t: (s * 6.0, t * 1.5), alpha_in=0.0, uscroll=-1.4)
    job(name, L)


def trail():
    """(Noah, Dec 9: "Remake the trail effect on the slash to look more realistic instead of leaving green dots behind it" - his pick
    the Streak ribbon, short, ~0.3 s) one length of an unbroken streak: the cut's own hooked curve swept back along its flight, the
    acid's flowing wisps streaming through it. The game lays one down every TH model units of flight, turned and rolled as the
    slash is (src/Gun.cpp GrowTurned), each 2*TH long with its light rising to its middle and falling away to both ends - so the
    lengths overlap by half and add up to one even streak, with no seams and no doubled bands - and each fades out over 0.3 s, so
    the streak thins away behind the slash. Brightest along the middle of the curve, nothing at its tips; one sheet in the swing's
    plane (a streak along its own flight is seen edge-on only from straight behind, where the cut itself hides it)."""
    TH = 20.0
    R, half = 96.0, 58.0
    L = [f'out {MESH / "acid_slash_trail.nif"}']
    L.append(f'shape streak tex={FLOW} color={ACID},1 scale=1.2 blend=add single=0 falloff=0 uscroll=-1.6')
    segs, rows = 40, 6
    for i in range(segs + 1):
        sa = i / segs
        ang = math.radians(-half + 2 * half * sa)
        r = R * (1.0 - 0.22 * sa ** 2.2)                         # (the cut's own hooked curve - tools/acidslash.py arc_band)
        cx, cy = r * math.sin(ang), r * math.cos(ang) - R
        taper = math.sin(math.pi * sa) ** 1.6                    # (bright mid-curve, nothing at the tips)
        for j in range(rows + 1):
            t = j / rows                                         # (0 its front, 1 its back)
            tri = 1.0 - abs(2 * t - 1)                           # (rising to its middle, gone at both ends: half-overlaps sum flat)
            L.append(f'v {cx:.3f} {cy + TH - 2 * TH * t:.3f} 0 {t * 0.5:.4f} {0.15 + sa * 0.7:.4f} 1 1 1 {tri * taper * 0.6:.3f}')
    for i in range(segs):
        for j in range(rows):
            a0 = i * (rows + 1) + j; b0 = a0 + rows + 1
            L += [f't {a0} {b0} {a0 + 1}', f't {a0 + 1} {b0} {b0 + 1}']
    job('acid_slash_trail', L)


def job(name, L):
    WORK.mkdir(parents=True, exist_ok=True)
    jf = WORK / f'{name}.job'; jf.write_text('\n'.join(L) + '\n')
    r = subprocess.run(['/home/claude/tools/fxwrite', str(jf)], capture_output=True, text=True)
    print(name, r.stdout.strip()[-160:], r.stderr.strip()[-300:])
    if r.returncode: raise SystemExit('fxwrite failed')


if __name__ == '__main__':
    cut('acid_slash_edge', False); cut('acid_slash_heavy', True); trail()
