"""(Noah, Dec 13, 19:08 - the Bonelord's Greatblade's abilities "something that involves shadow or dark purple magic and is easier to
make"; his pick "Shadow Cleave": heavies fling a big violet crescent of shadow that cuts through a line 10 m) the cleave, our own - a wide,
even moon of shadow (not the sickle's hooked acid cut), built from Skyrim's own effect textures:

  textures\\effects\\cloudtilefrostsmall.dds   the chaurus poison shader's drifting cloud: the shadow body, smoke streaming back
  textures\\effects\\fxglowspotlinear.dds      sampled across its middle: one thin line of pale violet light, the cutting edge
  textures\\effects\\fxglowysparksmoving.dds   its sheet of fine glints: violet motes shed off the trailing side

  shadow_cleave.nif        the cleave (+Y its flight; the moon standing across it, X across and Z up, so it faces you as it flies)
  shadow_cleave_trail.nif  one length of an unbroken streak of shadow along its path (laid down as it flies, faded over 0.35 s)

    python3 tools/shadowcleave.py"""
import math, subprocess, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
MESH = ROOT / 'assets' / 'fx' / 'Meshes' / 'CurseOfAlduin' / 'fx'
WORK = ROOT / 'build' / 'shadowcleave'
LINE, CLOUD, GLINT = 'Effects\\fxglowspotlinear.dds', 'Effects\\cloudtilefrostsmall.dds', 'Effects\\fxglowysparksmoving.dds'
EDGE, SHADOW, DEEP = '0.92,0.8,1', '0.62,0.22,1', '0.34,0.08,0.7'   # (Dec 13 by day: the deeper violets barely read)
R, HALF = 150.0, 62.0          # (about 2.6 m across its ends)


def moon(L, name, tex, col, scale, *, w_out, w_in, uv, alpha_in=1.0, uscroll=None, segs=72, rows=5, stand=False):
    """a band along an even moon: w_out ahead of the curve to w_in behind it, thinning to nothing at both tips alike"""
    head = f'shape {name} tex={tex} color={col},1 scale={scale} blend=add single=0 falloff=0'
    if uscroll: head += f' uscroll={uscroll}'
    L.append(head)
    for i in range(segs + 1):
        s = i / segs
        a = math.radians(-HALF + 2 * HALF * s)
        cx, cy = R * math.sin(a), R * math.cos(a) - R
        nx, ny = math.sin(a), math.cos(a)
        taper = math.sin(math.pi * s) ** 0.9
        for j in range(rows + 1):
            t = j / rows
            off = w_out * taper * (1 - t) - w_in * taper * t
            if stand:
                x, y, z = cx, cy, off
                al = math.sin(math.pi * t) ** 1.5
            else:
                x, y, z = cx + nx * off, cy + ny * off, 0.0
                al = (1 - t) + t * alpha_in
            u, v = uv(s, t)
            # (Dec 13 on film: lying in the swing's plane it was seen edge-on from behind - a thin line) the moon stands across its
            # flight, facing you as it flies away: its curve in X (across) and Z (up), its thickness along the flight (+Y)
            L.append(f'v {x:.3f} {z:.3f} {y:.3f} {u:.4f} {v:.4f} 1 1 1 {al:.3f}')
    for i in range(segs):
        for j in range(rows):
            a0 = i * (rows + 1) + j; b0 = a0 + rows + 1
            L += [f't {a0} {b0} {a0 + 1}', f't {a0 + 1} {b0} {b0 + 1}']


def cleave():
    # (Dec 13 on film by day: faint against the sky and grass - about twice as bright)
    L = [f'out {MESH / "shadow_cleave.nif"}']
    moon(L, 'edge', LINE, EDGE, 5.0, w_out=1.8, w_in=1.8, uv=lambda s, t: (t, 0.5), rows=2)
    moon(L, 'body', CLOUD, SHADOW, 3.2, w_out=1.0, w_in=34.0, uv=lambda s, t: (s * 2.5, 0.1 + t * 0.8), alpha_in=0.0, uscroll=-0.8)
    moon(L, 'deep', CLOUD, DEEP, 2.6, w_out=0.0, w_in=52.0, uv=lambda s, t: (s * 1.6 + 0.3, t * 0.9), alpha_in=0.0, uscroll=-0.5)
    moon(L, 'core', CLOUD, SHADOW, 3.8, w_out=20.0, w_in=20.0, uv=lambda s, t: (s * 2.5, 0.2 + t * 0.6), uscroll=-1.0, stand=True, rows=6)
    moon(L, 'line', LINE, EDGE, 5.0, w_out=3.0, w_in=3.0, uv=lambda s, t: (t, 0.5), stand=True, rows=2)
    moon(L, 'motes', GLINT, EDGE, 2.4, w_out=0.0, w_in=44.0, uv=lambda s, t: (s * 6.0, t * 1.5), alpha_in=0.0, uscroll=-1.3)
    job('shadow_cleave', L)


def trail():
    TH = 22.0
    L = [f'out {MESH / "shadow_cleave_trail.nif"}']
    L.append(f'shape streak tex={CLOUD} color={SHADOW},1 scale=1.0 blend=add single=0 falloff=0 uscroll=-1.2')
    segs, rows = 44, 6
    for i in range(segs + 1):
        sa = i / segs
        ang = math.radians(-HALF + 2 * HALF * sa)
        cx, cy = R * math.sin(ang), R * math.cos(ang) - R
        taper = math.sin(math.pi * sa) ** 1.4
        for j in range(rows + 1):
            t = j / rows
            tri = 1.0 - abs(2 * t - 1)
            L.append(f'v {cx:.3f} {TH - 2 * TH * t:.3f} {cy:.3f} {t * 0.5:.4f} {0.15 + sa * 0.7:.4f} 1 1 1 {tri * taper * 0.55:.3f}')
    for i in range(segs):
        for j in range(rows):
            a0 = i * (rows + 1) + j; b0 = a0 + rows + 1
            L += [f't {a0} {b0} {a0 + 1}', f't {a0 + 1} {b0} {b0 + 1}']
    job('shadow_cleave_trail', L)


def job(name, L):
    WORK.mkdir(parents=True, exist_ok=True)
    jf = WORK / f'{name}.job'; jf.write_text('\n'.join(L) + '\n')
    r = subprocess.run(['/home/claude/tools/fxwrite', str(jf)], capture_output=True, text=True)
    print(name, r.stdout.strip()[-120:], r.stderr.strip()[-300:])
    if r.returncode: raise SystemExit('fxwrite failed')


if __name__ == '__main__':
    cleave(); trail()
