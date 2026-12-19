"""(Dec 19) The main story egg's pieces into the game: tools/viewhull.py (the carve) -> tools/viewbake.py (the bake, with the glow sheets
of tools/mainegg_glow.py) -> here: diffuse, normal (from the baked colour's fine light) and glow textures, and the nif.
  python3 tools/mainegg.py [bake]      (bake: run stages 1-2 first)
Out: assets/fx/Meshes/CurseOfAlduin/mainegg/<name>.nif, assets/fx/Textures/CurseOfAlduin/mainegg/<name>_{d,n,g}.dds."""
import pathlib, subprocess, sys
import numpy as np, cv2
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
OUT = ROOT / 'build' / 'mainegg'
FX = ROOT / 'assets' / 'fx'
MESHD = FX / 'Meshes' / 'CurseOfAlduin' / 'mainegg'
TEXD = FX / 'Textures' / 'CurseOfAlduin' / 'mainegg'
GT = 'CurseOfAlduin\\mainegg\\'
TOOLS = pathlib.Path('/home/claude/tools')

# name: (tris, bake size, texture size in game, glow sheet or None, spec, gloss, emit)
PIECES = {
    'helgen_bell':  (40000, 4096, 2048, True, 0.35, 40, 1.6),
    'symbol_dial':  (40000, 4096, 2048, False, 0.12, 12, 1.0),
    'cursed_skull': (24000, 2048, 1024, True, 0.15, 18, 1.2),
}


def maps(name, spec):
    rgb = np.asarray(Image.open(OUT / f'{name}_bake.png').convert('RGB'))
    f = rgb.astype(np.float32) / 255
    lum = f @ np.array([0.3, 0.59, 0.11], np.float32)
    h = cv2.GaussianBlur(lum, (0, 0), 1.0) - cv2.GaussianBlur(lum, (0, 0), 10) * 0.6
    gx = cv2.Sobel(h, cv2.CV_32F, 1, 0, ksize=3) * 2.0; gy = cv2.Sobel(h, cv2.CV_32F, 0, 1, ksize=3) * 2.0
    n = np.stack([-gx, -gy, np.ones_like(gx)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    sp = np.clip(spec + (lum - 0.4) * 0.3, 0.03, 0.6)
    Image.fromarray(rgb).save(OUT / f'{name}_d.png')
    Image.fromarray((np.concatenate([n * 0.5 + 0.5, sp[..., None]], -1) * 255).astype(np.uint8), 'RGBA').save(OUT / f'{name}_n.png')
    g = OUT / f'{name}_bake_1.png'
    gl = np.asarray(Image.open(g).convert('RGB')) if g.exists() else np.zeros_like(rgb)
    Image.fromarray(gl).save(OUT / f'{name}_g.png')


def dds(src, name, size, alpha=False):
    TEXD.mkdir(parents=True, exist_ok=True)
    im = Image.open(src)
    if max(im.size) > size: im = im.resize((size, size), Image.LANCZOS)
    import assets
    assets.write_dds_mips(im, TEXD / name, 'DXT5' if alpha else 'DXT1')
    return GT + name


def nif(name, tex, spec, gloss, emit):
    MESHD.mkdir(parents=True, exist_ok=True)
    d = dds(OUT / f'{name}_d.png', f'{name}_d.dds', tex); n = dds(OUT / f'{name}_n.png', f'{name}_n.dds', tex, True)
    g = dds(OUT / f'{name}_g.png', f'{name}_g.dds', tex)
    o = OUT / f'{name}.obj'; t = o.read_text()
    if 'usemtl' not in t:   # (Blender's export carries no material: one group, this piece's)
        i = t.index('\nf '); o.write_text(t[:i] + f'\nusemtl {name}' + t[i:])
    job = OUT / f'{name}.job'
    job.write_text('\n'.join([f'in {OUT / (name + ".obj")}', f'out {MESHD / (name + ".nif")}', 'scale 1', 'ground 1',
                              f'mat {name} diffuse={d} normal={n} glow={g} emit=1,1,1 emitmult={emit} spec={spec} gloss={gloss}']) + '\n')
    r = subprocess.run([str(TOOLS / 'modelconv'), str(job)], capture_output=True, text=True)
    print(name, '|', (r.stdout.strip() or r.stderr.strip())[-200:])
    if r.returncode: raise SystemExit('modelconv failed: ' + name)
    p = MESHD / f'{name}.nif'
    subprocess.run([str(TOOLS / 'fxbreathe'), str(p), '4'], capture_output=True)   # (the glow breathes slowly, as every lit piece)
    return p


if __name__ == '__main__':
    for name, (tris, bake, tex, glow, spec, gloss, emit) in PIECES.items():
        if 'bake' in sys.argv[1:]:
            subprocess.run([sys.executable, str(ROOT / 'tools' / 'viewhull.py'), name], check=True)
            extra = [str(OUT / f'{name}_glowsheet.png')] if glow else []
            subprocess.run([sys.executable, str(ROOT / 'tools' / 'viewbake.py'), name, str(tris), str(bake)] + extra, check=True)
        maps(name, spec)
        nif(name, tex, spec, gloss, emit)
