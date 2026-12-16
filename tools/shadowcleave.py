"""(Noah, Dec 13, 19:08 - the Bonelord's Greatblade's abilities "something that involves shadow or dark purple magic and is easier to
make"; his pick "Shadow Cleave": heavies fling a big violet crescent of shadow that cuts through a line 10 m) the cleave, our own - a wide,
even moon of shadow (not the sickle's hooked acid cut), built from Skyrim's own effect textures:

  textures\\effects\\cloudtilefrostsmall.dds   the chaurus poison shader's drifting cloud: the shadow body, smoke streaming back
  textures\\effects\\fxglowspotlinear.dds      sampled across its middle: one thin line of pale violet light, the cutting edge
  textures\\effects\\fxglowysparksmoving.dds   its sheet of fine glints: violet motes shed off the trailing side

  shadow_cleave.nif        the cleave: a wide wave of shadow, curve leading, lying level across its flight (+Y)
  shadow_cleave_trail.nif  one length of its dark violet mist trail, the wave's shape (laid down as it flies, faded over 0.3 s)

    python3 tools/shadowcleave.py"""
import math, subprocess, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
MESH = ROOT / 'assets' / 'fx' / 'Meshes' / 'CurseOfAlduin' / 'fx'
WORK = ROOT / 'build' / 'shadowcleave'
LINE, CLOUD, GLINT = 'Effects\\fxglowspotlinear.dds', 'Effects\\cloudtilefrostsmall.dds', 'Effects\\fxglowysparksmoving.dds'
EDGE, SHADOW, DEEP = '0.92,0.8,1', '0.62,0.22,1', '0.34,0.08,0.7'   # (Dec 13 by day: the deeper violets barely read)
MIST = '0.36,0.1,0.72'           # (Noah, Dec 13, 21:12: "give the shadow cleave a dark purple mist trail")
# (Noah, Dec 13, 21:10: "The purple slash needs to be larger ... it needs to look like a real slash currently it looks like ')' flying
# through the air not facing the right way" - his pick "Flat wave, curve forward") a wide wave lying across your view: its curve in the
# level plane, the middle leading and both tips trailing back, standing a band of shadow tallest at its middle and coming to a point at
# each tip. In the model +Y is its flight, X across it, Z up (the game flies it level: no roll).
R, HALF, H = 260.0, 60.0, 55.0   # (about 6.4 m across its tips - it was 2.6 m - and 1.6 m tall at its middle)


def wave(L, name, tex, col, scale, *, h, uv, mode='band', w_in=0.0, back=0.0, uscroll=None, segs=80, rows=6, apow=1.5):
    """mode band: standing on the curve, h above and below it, thinning to the tips; mode wake: lying flat behind the curve, w_in deep"""
    head = f'shape {name} tex={tex} color={col},1 scale={scale} blend=add single=0 falloff=0'
    if uscroll: head += f' uscroll={uscroll}'
    L.append(head)
    for i in range(segs + 1):
        s = i / segs
        a = math.radians(-HALF + 2 * HALF * s)
        cx, cy = R * math.sin(a), R * math.cos(a) - R - back   # (the middle ahead, the tips swept back)
        nx, ny = math.sin(a), math.cos(a)
        taper = math.sin(math.pi * s) ** 0.8
        for j in range(rows + 1):
            t = j / rows
            if mode == 'band':
                x, y, z = cx, cy, h * taper * (1 - 2 * t)
                al = math.sin(math.pi * t) ** apow
            else:
                off = -w_in * taper * t
                x, y, z = cx + nx * off, cy + ny * off, 0.0
                al = (1 - t) ** 1.5
            u, v = uv(s, t)
            L.append(f'v {x:.3f} {y:.3f} {z:.3f} {u:.4f} {v:.4f} 1 1 1 {al:.3f}')
    for i in range(segs):
        for j in range(rows):
            a0 = i * (rows + 1) + j; b0 = a0 + rows + 1
            L += [f't {a0} {b0} {a0 + 1}', f't {a0 + 1} {b0} {b0 + 1}']


def cleave():
    L = [f'out {MESH / "shadow_cleave.nif"}']
    # the shadow itself: a band of Skyrim's drifting cloud streaming along the wave, and a wider fainter one round it
    wave(L, 'body', CLOUD, SHADOW, 2.5, h=H, uv=lambda s, t: (s * 3.0, 0.1 + t * 0.8), uscroll=-0.9)
    wave(L, 'deep', CLOUD, DEEP, 2.2, h=H * 1.45, back=6.0, uv=lambda s, t: (s * 2.0 + 0.3, t * 0.9), uscroll=-0.6, apow=2.0)
    # the cutting edge: one thin line of pale violet light along the leading curve
    wave(L, 'edge', LINE, EDGE, 3.8, h=3.5, uv=lambda s, t: (t, 0.5), rows=2, apow=1.0)
    # its wake: shadow lying back from the edge, shedding fine violet motes
    wave(L, 'wake', CLOUD, SHADOW, 2.4, h=0, mode='wake', w_in=70.0, uv=lambda s, t: (s * 2.5, t * 0.8), uscroll=-1.1)
    wave(L, 'motes', GLINT, EDGE, 2.2, h=H * 0.8, back=14.0, uv=lambda s, t: (s * 7.0, t * 1.5), uscroll=-1.3, apow=2.5)
    job('shadow_cleave', L)


def trail():
    """one length of its dark violet mist trail: a soft band of mist the wave's own shape, laid down along its path as it flies"""
    L = [f'out {MESH / "shadow_cleave_trail.nif"}']
    wave(L, 'mist', CLOUD, MIST, 1.6, h=H * 1.1, uv=lambda s, t: (s * 1.8, 0.1 + t * 0.8), uscroll=-0.7, segs=48, rows=6, apow=1.8)
    job('shadow_cleave_trail', L)


def job(name, L):
    WORK.mkdir(parents=True, exist_ok=True)
    jf = WORK / f'{name}.job'; jf.write_text('\n'.join(L) + '\n')
    r = subprocess.run(['/home/claude/tools/fxwrite', str(jf)], capture_output=True, text=True)
    print(name, r.stdout.strip()[-120:], r.stderr.strip()[-300:])
    if r.returncode: raise SystemExit('fxwrite failed')


if __name__ == '__main__':
    import sys
    if 'ember' in sys.argv:
        # (Dec 16, his: "The light attack is invisible" - Alduin's Bane's ember slash, a missile the game flew, never showed) the same
        # wave in ember: a band of fire-lit smoke, a white-hot cutting edge and sparks shed behind it, a third smaller - flown by us
        EDGE, SHADOW, DEEP, MIST = '1,0.86,0.55', '1,0.42,0.1', '0.75,0.16,0.02', '0.55,0.16,0.04'
        R, HALF, H = 200.0, 50.0, 42.0
        _job = job
        def job(name, L):
            L[0] = L[0].replace('shadow_cleave', 'ember_cleave')
            _job(name.replace('shadow_cleave', 'ember_cleave'), L)
    cleave(); trail()
