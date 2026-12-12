"""(Noah, Dec 12: the Carian Wand's powers remade - his pick for Tier I, "Moon slash": a thin blue crescent cut flies from the wand tip
through a line of zombies) a crescent of moonlight, its own shape and textures - a true moon's crescent (even, both horns alike, not the
sickle's hook), built from Skyrim's own effect textures:

  textures\\effects\\fxglowspotlinear.dds       sampled across its middle: the razor-thin bright rim, the cutting edge
  textures\\effects\\cloudtilelight.dds         coloured by Skyrim's own frost-enchantment gradient: the cold moonlight
                                                 streaming back behind the rim (Effects\\Gradients\\GradFrostEnch.dds)
  textures\\effects\\fxsparkfieldparticles02wht.dds   fine white starlight motes shed off its back edge

and its trail (laid like the acid slash's: a length every TH units, half-overlapping, each faded over 0.25 s).
The model's frame (src/Gun.cpp SlashTurn): +Y the flight; the crescent stands across it in the X-Z plane, facing you as it flies away
(seen in game: lying in the X-Y plane, as the sickle's slashes do, from behind it was only a thin line).

    python3 tools/moonslash.py  ->  assets/fx/Meshes/CurseOfAlduin/fx/carian_moonslash.nif, carian_moonslash_trail.nif"""
import math, subprocess, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
MESH = ROOT / 'assets' / 'fx' / 'Meshes' / 'CurseOfAlduin' / 'fx'
WORK = ROOT / 'build' / 'moonslash'
LINE, MOON, MOTES = 'Effects\\fxglowspotlinear.dds', 'Effects\\CloudTileLight.dds', 'Effects\\fxsparkfieldparticles02wht.dds'
GRAD = 'Effects\\Gradients\\GradFrostEnch.dds'
RIM, GLOW = '0.72,0.86,1', '0.3,0.55,1'
R, HALF = 110.0, 62.0       # (about 3.2 m across its horns)


def band(L, name, tex, col, scale, *, w_out, w_in, uv, alpha_in=1.0, vscroll=None, stand=False, rows=5, segs=72, pal=None, Rr=R, half=HALF):
    head = f'shape {name} tex={tex} color={col},1 scale={scale} blend=add single=0 falloff=0'
    if pal: head += f' palette={pal}'
    if vscroll: head += f' uscroll={vscroll}'
    L.append(head)
    for i in range(segs + 1):
        s = i / segs
        a = math.radians(-half + 2 * half * s)
        cx, cy = Rr * math.sin(a), Rr * math.cos(a) - Rr
        nx, ny = math.sin(a), math.cos(a)
        taper = math.sin(math.pi * s) ** 0.9                 # (a moon's crescent: widest in the middle, both horns to a point)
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
            L.append(f'v {x:.3f} {z:.3f} {y:.3f} {u:.4f} {v:.4f} 1 1 1 {al:.3f}')   # (its plane turned upright: X-Z)
    for i in range(segs):
        for j in range(rows):
            a0 = i * (rows + 1) + j; b0 = a0 + rows + 1
            L += [f't {a0} {b0} {a0 + 1}', f't {a0 + 1} {b0} {b0 + 1}']


def slash():
    L = [f'out {MESH / "carian_moonslash.nif"}']
    band(L, 'rim', LINE, RIM, 4.6, w_out=1.3, w_in=1.3, uv=lambda s, t: (t, 0.5), rows=2)
    band(L, 'moonlight', MOON, '1,1,1', 2.4, w_out=0.4, w_in=15.0, uv=lambda s, t: (s * 1.6, 0.1 + t * 0.8), alpha_in=0.0,
         vscroll=-0.7, pal=GRAD)
    band(L, 'depth', MOON, '1,1,1', 2.6, w_out=9.0, w_in=9.0, uv=lambda s, t: (s * 1.6, 0.2 + t * 0.6), vscroll=-0.9, stand=True,
         rows=6, pal=GRAD)
    band(L, 'rimline', LINE, RIM, 3.6, w_out=2.6, w_in=2.6, uv=lambda s, t: (t, 0.5), stand=True, rows=2)
    band(L, 'motes', MOTES, RIM, 1.6, w_out=0.0, w_in=26.0, uv=lambda s, t: (s * 5.0, t * 1.2), alpha_in=0.0, vscroll=-1.2, Rr=R - 4,
         half=HALF + 2)
    job('carian_moonslash', L)


def trail():
    TH = 20.0
    L = [f'out {MESH / "carian_moonslash_trail.nif"}']
    L.append(f'shape streak tex={MOON} palette={GRAD} color=1,1,1,1 scale=1.0 blend=add single=0 falloff=0 uscroll=-1.4')
    segs, rows = 40, 6
    for i in range(segs + 1):
        sa = i / segs
        ang = math.radians(-HALF + 2 * HALF * sa)
        cx, cy = R * math.sin(ang), R * math.cos(ang) - R
        taper = math.sin(math.pi * sa) ** 1.6
        for j in range(rows + 1):
            t = j / rows
            tri = 1.0 - abs(2 * t - 1)
            L.append(f'v {cx:.3f} {TH - 2 * TH * t:.3f} {cy:.3f} {t * 0.5:.4f} {0.15 + sa * 0.7:.4f} 1 1 1 {tri * taper * 0.5:.3f}')
    for i in range(segs):
        for j in range(rows):
            a0 = i * (rows + 1) + j; b0 = a0 + rows + 1
            L += [f't {a0} {b0} {a0 + 1}', f't {a0 + 1} {b0} {b0 + 1}']
    job('carian_moonslash_trail', L)


def job(name, L):
    WORK.mkdir(parents=True, exist_ok=True)
    jf = WORK / f'{name}.job'; jf.write_text('\n'.join(L) + '\n')
    r = subprocess.run(['/home/claude/tools/fxwrite', str(jf)], capture_output=True, text=True)
    print(name, r.stdout.strip()[-160:], r.stderr.strip()[-300:])
    if r.returncode: raise SystemExit('fxwrite failed')


if __name__ == '__main__':
    slash(); trail()
