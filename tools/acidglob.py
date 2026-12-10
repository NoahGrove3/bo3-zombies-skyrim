"""(Noah, Dec 9, 21:51: the sickle should "shoot acid balls that explode on impact" - his pick for its look: "A glob of liquid acid":
wobbling, glassy and wet, a thin vapour trail; it bursts into a splash and acid mist)

The glob: an uneven ball of green liquid (lit, glassy, wet - Skyrim's own glass shading, our 2K acid-glass texture), the acid inside
it flowing (an inner shell with the liquid's swirl scrolling through it), and a thin vapour trail drawn out behind it (its tail
along -Y: the game flies it along its +Y). Out: assets/fx/Meshes/CurseOfAlduin/fx/acid_glob.nif.

    python3 tools/acidglob.py
"""
import math, pathlib, subprocess, sys
import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import flaskvessels as fv
import flasks as fl
import flasktex as ft
from throwdagger import Mesh, unit

ROOT = fv.ROOT
OUT = ROOT / 'assets' / 'fx' / 'Meshes' / 'CurseOfAlduin' / 'fx'
R = 5.0            # (its size: a fist of acid, read at a distance)


def glob(r, nu=40, nv=24, seed=7):
    """an uneven ball: the sphere pushed in and out by a few slow waves (a liquid, never a perfect orb)"""
    V, N, UV, F = fl.sphere((0, 0, 0), r, nu, nv)
    d = V / r
    rng = np.random.default_rng(seed)
    k = np.ones(len(V))
    for _ in range(5):
        a = unit(rng.normal(size=3)); f = rng.uniform(1.5, 3.0); ph = rng.uniform(0, 2 * np.pi)
        k += 0.07 * np.sin(f * (d @ a) * math.pi + ph)
    V = d * (r * k)[:, None]
    # (normals from the pushed surface)
    Nn = np.zeros_like(V)
    for a, b, c in F:
        n = np.cross(V[b] - V[a], V[c] - V[a]); Nn[a] += n; Nn[b] += n; Nn[c] += n
    Nn = unit(Nn); Nn *= np.sign((Nn * d).sum(1, keepdims=True) + 1e-9)
    return V, Nn, UV, np.asarray(F)


def tail(r, length, n=24, nc=16):
    """the vapour drawn out behind it: a thin cone along -Y from its back, tapering to nothing"""
    prof = [(-r * 0.4 - length * t, r * 0.75 * (1 - t) ** 1.6) for t in np.linspace(0, 1, n)][::-1]
    V, N, UV, F = fl.lathe(prof, nc)
    return np.asarray(V), np.asarray(N), np.asarray(UV), np.asarray(F)


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    T = fv.TEX4
    glassD = ft.glass('acid', (0.42, 0.95, 0.2), 0.72, 455)
    V, N, UV, F = glob(R)
    M = Mesh(); M.add('glob', 'acid', V, N, UV * [2, 2], F)
    obj = fv.WORK / 'acidglob.obj'; fv.WORK.mkdir(parents=True, exist_ok=True); M.write_obj(obj)
    static = fv.WORK / 'acidglob_static.nif'
    job = [f'in {obj}', f'out {static}', 'scale 1', 'origin 1', 'offset 0 0 0',
           f'mat acid diffuse={glassD} normal={T["glass_n"]} glow={T["liquid"][1]} emit=0.45,1,0.25 emitmult=0.55 spec=3.0 gloss=220 alpha=blend doublesided=0']
    (fv.WORK / 'ag.job').write_text('\n'.join(job) + '\n')
    r = subprocess.run([str(fv.TOOLS / 'modelconv'), str(fv.WORK / 'ag.job')], capture_output=True, text=True)
    if r.returncode: print(r.stdout, r.stderr); raise SystemExit('modelconv failed')
    nif = OUT / 'acid_glob.nif'
    L = [f'base {static}', f'out {nif}']
    # the acid flowing inside it
    Vi, Ni, UVi, Fi = glob(R * 0.86, seed=11)
    L.append(f'shape glob_flow tex={T["liquid"][1]} color=0.4,1,0.2,1 scale=0.6 blend=add single=1 falloff=0 vscroll=14')
    for (x, y, z), (u, v) in zip(Vi, UVi * [2, 2]): L.append(f'v {x:.3f} {y:.3f} {z:.3f} {u:.4f} {v:.4f} 1 1 1 0.8')
    L += [f't {a} {b} {c}' for a, b, c in Fi]
    # the thin vapour trail behind it
    Vt, Nt, UVt, Ft = tail(R, 26.0)
    L.append(f'shape glob_trail tex={T["wind"]} color=0.45,0.95,0.3,1 scale=0.4 blend=add single=0 falloff=0 vscroll=-18')
    for (x, y, z), (u, v) in zip(Vt, UVt): L.append(f'v {x:.3f} {y:.3f} {z:.3f} {u:.4f} {v:.4f} 1 1 1 0.7')
    L += [f't {a} {b} {c}' for a, b, c in Ft]
    (fv.WORK / 'ag_fx.job').write_text('\n'.join(L) + '\n')
    r = subprocess.run([str(fv.TOOLS / 'fxwrite'), str(fv.WORK / 'ag_fx.job')], capture_output=True, text=True)
    if r.returncode: print(r.stdout, r.stderr); raise SystemExit('fxwrite failed')
    print(nif)


if __name__ == '__main__':
    build()
