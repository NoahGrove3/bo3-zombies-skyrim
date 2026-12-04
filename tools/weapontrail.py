"""(Noah, Dec 4: "It should look super clean and simple animations with really good weapon trail effects made for each weapon
type" - his picks: the class, Tablet, relic and wonder weapons; a clean blade ribbon, Souls-style - a smooth arc the width of the
blade following the edge's path and fading in about a quarter second; every swing, light short, heavy longer and brighter) the
ribbon each of those weapons leaves when it swings, in its look's own colour.

One model per look colour: Meshes/CurseOfAlduin/wfx/wtrail_<colour>.nif - a ribbon skinned to sixteen bones (WT0..WT15, under
the root), each bone one moment of the swing, newest first. The game (src/WeaponFx.cpp, Trails) puts each bone where the blade
was that long ago - its middle, turned along the blade, scaled to the blade's length - so the ribbon is the surface the edge swept.
Across the ribbon (u) the light is strongest at the tip's side and soft toward the hilt's; along it (bone by bone) it fades out.
Its colour is the look's palette (pal_<colour>.dds), as the weapon's own glint wears it.

    python3 tools/weapontrail.py        -> the models and Textures/CurseOfAlduin/wfx/wtrail.dds
"""
import pathlib, subprocess, sys
import numpy as np
from PIL import Image
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from dragontex import dds

ROOT = pathlib.Path(__file__).resolve().parent.parent
TEX = ROOT / 'assets' / 'fx' / 'Textures' / 'CurseOfAlduin' / 'wfx'
MESH = ROOT / 'assets' / 'fx' / 'Meshes' / 'CurseOfAlduin' / 'wfx'
WORK = ROOT / 'build' / 'wtrail'
FXWRITE = '/home/claude/tools/fxwrite'
GT = 'CurseOfAlduin\\wfx\\'
BONES = 16


def texture():
    """across (u: 0 the hilt's side, 1 the tip's): a clean band of light, brightest just inside the tip's edge, soft to nothing
    toward the hilt; along (v) even - no noise, no threads: one smooth sheet"""
    W, H = 128, 16
    u = (np.arange(W) + 0.5) / W
    a = np.clip(u, 0, 1) ** 1.6                                  # (rising toward the tip)
    a *= np.exp(-((u - 0.93) / 0.32) ** 2) * 0.55 + 0.45         # (a brighter line near the tip's edge)
    a *= np.clip((1.0 - u) / 0.04, 0, 1)                         # (a soft outer edge, not a hard cut)
    a = a / a.max()
    g = np.tile(a[None, :], (H, 1))
    img = np.zeros((H, W, 4), np.uint8)
    img[..., :3] = (g * 255).astype(np.uint8)[..., None]
    img[..., 3] = (g * 255).astype(np.uint8)
    TEX.mkdir(parents=True, exist_ok=True)
    dds(Image.fromarray(img, 'RGBA'), TEX / 'wtrail.dds', 'DXT5')


def model(col):
    WORK.mkdir(parents=True, exist_ok=True); MESH.mkdir(parents=True, exist_ok=True)
    L = [f'out {MESH / f"wtrail_{col}.nif"}']
    bones = [f'WT{k}' for k in range(BONES)]
    for k, b in enumerate(bones):
        L.append(f'node {b} FX 0 {-10.0 * k:.1f} 0')
    # (the game sets its strength each swing: 0 in the file, unseen until a swing)
    L.append(f'shape wtrail tex={GT}wtrail.dds color=1,1,1,1 scale=0 blend=add single=0 palette={GT}pal_{col}.dds skin={",".join(bones)}')
    for k in range(BONES):
        t = k / (BONES - 1)
        al = (1 - t) ** 1.4 * (0.6 if k == 0 else 1.0)   # (out along the swing; the newest row a touch softer where it leaves the blade)
        for s in (-1, 1):
            L.append(f'v {0.5 * s:.3f} {-10.0 * k:.1f} 0 {0.5 + 0.5 * s:.3f} {t:.3f} 1 1 1 {al:.3f}')
            L.append('n 0 0 1')
            L.append(f'w {k} 1.0')
    for k in range(BONES - 1):
        a, b, c, e = 2 * k, 2 * k + 1, 2 * k + 2, 2 * k + 3
        L += [f't {a} {b} {c}', f't {b} {e} {c}']
    jf = WORK / f'{col}.job'
    jf.write_text('\n'.join(L) + '\n')
    r = subprocess.run([FXWRITE, str(jf)], capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f'{col}: fxwrite failed: {r.stderr[-400:]}')


def main():
    texture()
    cols = sorted(p.stem[4:] for p in TEX.glob('pal_*.dds'))
    for c in cols:
        model(c)
    print(f'{len(cols)} trails: {" ".join(cols)}')


if __name__ == '__main__':
    main()
