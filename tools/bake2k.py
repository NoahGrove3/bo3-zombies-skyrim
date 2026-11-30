"""(Noah's pick: the baked effects in 4K "with a 2K option in the MCM for weaker PCs") every baked effect's card again under
CurseOfAlduin\\baked2k, reading a 2K atlas: the 4K atlases halved (box-filtered, with their mips), the ones already 2K kept as
they are (their 2K card reads the same texture). src/Baked.inl loads these when the MCM's "2K effects" is on.

    python3 tools/bake2k.py   ->  assets/fx/Meshes/CurseOfAlduin/baked2k/<name>.nif, assets/fx/Textures/CurseOfAlduin/baked2k/<name>.dds"""
import pathlib, shutil, subprocess, sys, tempfile
from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import assets

ROOT = pathlib.Path(__file__).resolve().parent.parent
FX = ROOT / 'assets' / 'fx'
MESH, MESH2 = FX / 'Meshes' / 'CurseOfAlduin' / 'baked', FX / 'Meshes' / 'CurseOfAlduin' / 'baked2k'
TEX, TEX2 = FX / 'Textures' / 'CurseOfAlduin' / 'baked', FX / 'Textures' / 'CurseOfAlduin' / 'baked2k'
TOOLS = pathlib.Path('/home/claude/tools')


def card(nif):
    d = tempfile.mkdtemp()
    subprocess.run([str(TOOLS / 'nifexport'), str(nif), d], check=True, capture_output=True)
    V, F = [], []
    for l in open(pathlib.Path(d) / 'shape_0.txt'):
        if l.startswith('v '): V.append([float(x) for x in l.split()[1:6]])
        elif l.startswith('f '): F.append([int(x) for x in l.split()[1:4]])
    shutil.rmtree(d, ignore_errors=True)
    return V, F


def main():
    MESH2.mkdir(parents=True, exist_ok=True); TEX2.mkdir(parents=True, exist_ok=True)
    work = pathlib.Path(tempfile.mkdtemp())
    for nif in sorted(MESH.glob('*.nif')):
        name = nif.stem
        im = Image.open(TEX / f'{name}.dds')
        if im.size[0] > 2048:
            assets.write_dds_mips(im.convert('RGB').resize((im.size[0] // 2, im.size[1] // 2), Image.BOX).convert('RGBA'), TEX2 / f'{name}.dds', 'DXT1')
            tex = f'CurseOfAlduin\\baked2k\\{name}.dds'
        else:
            tex = f'CurseOfAlduin\\baked\\{name}.dds'
        V, F = card(nif)
        job = [f'out {MESH2 / (name + ".nif")}', f'shape {name} tex={tex} color=1,1,1,1 scale=1.0 blend=add clamp=0']
        job += [f'v {x:.2f} {y:.2f} {z:.2f} {u:.6f} {v:.6f} 1 1 1 1' for x, y, z, u, v in V] + [f't {a} {b} {c}' for a, b, c in F]
        (work / f'{name}.job').write_text('\n'.join(job) + '\n')
        r = subprocess.run([str(TOOLS / 'fxwrite'), str(work / f'{name}.job')], capture_output=True, text=True)
        if r.returncode: raise SystemExit(f'{name}: fxwrite failed {r.stderr[-300:]}')
        print(name, im.size[0], '->', tex)
    shutil.rmtree(work, ignore_errors=True)


if __name__ == '__main__':
    main()
