"""(Dec 18, 22:18: Skyrim's cauldron for the Brewing - "increase the textures and detail and make the edges smoother and it'll be good")
The game's own cauldron (cauldronempty02.nif) made finer: its mesh subdivided and smoothed in Blender (Catmull-Clark, two levels, UVs
kept) so its round body and rim read as round, not faceted; its 512 px kettle textures taken to 2K - upscaled, the game's own grain
sharpened, a fine forged-iron grain added - under our own names. Then the brew fire grafted on (tools/eggpieces.py egg_systems).
Skyrim-derived: the model and its textures stay git-ignored and ship from the build.

    python3 tools/cauldron.py      -> assets/fx/Meshes/CurseOfAlduin/egg/brazier.nif (+ build/eggpieces/brazier.obj for the preview)"""
import pathlib, subprocess, sys
import numpy as np
import cv2
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
SRC = pathlib.Path('/mnt/user-data/uploads/un_tmp/cauld')
OUT = ROOT / 'build' / 'eggpieces'
TEX = ROOT / 'assets/fx/Textures/CurseOfAlduin/egg'
S = 4


def textures():
    from assets import write_dds_mips
    d = np.asarray(Image.open(SRC / 'textures/clutter/kettle01.dds').convert('RGBA')).astype(np.float32)
    n = np.asarray(Image.open(SRC / 'textures/clutter/kettle01_n.dds').convert('RGBA')).astype(np.float32)
    H, W = d.shape[:2]
    up = lambda a: cv2.resize(a, (W * S, H * S), interpolation=cv2.INTER_LANCZOS4)
    rng = np.random.default_rng(18)
    # the colour: upscaled, its own detail sharpened back, and a fine grain of forged iron (pits and hammer flecks) the 512 px map lacks
    dc = up(d[..., :3])
    dc = dc + 0.8 * (dc - cv2.GaussianBlur(dc, (0, 0), 2.2))
    pits = cv2.GaussianBlur(rng.standard_normal((H * S, W * S)).astype(np.float32), (0, 0), 1.1); pits /= pits.std()
    flecks = cv2.GaussianBlur(rng.standard_normal((H * S, W * S)).astype(np.float32), (0, 0), 3.5); flecks /= flecks.std()
    dc = dc * (1.0 + 0.045 * pits[..., None] + 0.035 * flecks[..., None])
    da = up(d[..., 3])
    dd = np.dstack([np.clip(dc, 0, 255), np.clip(da, 0, 255)]).astype(np.uint8)
    # the normal: upscaled and renormalised, the same pits and flecks raised in it
    nv = up(n[..., :3]) / 127.5 - 1.0
    hgt = 0.6 * pits + 0.9 * flecks
    gx = cv2.Sobel(hgt, cv2.CV_32F, 1, 0, ksize=3) * 0.06; gy = cv2.Sobel(hgt, cv2.CV_32F, 0, 1, ksize=3) * 0.06
    nv[..., 0] -= gx; nv[..., 1] -= gy
    nv /= np.linalg.norm(nv, axis=-1, keepdims=True) + 1e-6
    nn = np.dstack([(nv * 127.5 + 127.5), up(n[..., 3])]).clip(0, 255).astype(np.uint8)
    TEX.mkdir(parents=True, exist_ok=True)
    write_dds_mips(Image.fromarray(dd, 'RGBA'), TEX / 'cauldron_d.dds', 'DXT5')
    write_dds_mips(Image.fromarray(nn, 'RGBA'), TEX / 'cauldron_n.dds', 'DXT5')
    Image.fromarray(dd[..., :3]).save(OUT / 'brazier_d.png'); Image.fromarray(nn, 'RGBA').save(OUT / 'brazier_n.png')
    Image.new('RGB', (4, 4)).save(OUT / 'brazier_g.png'); Image.new('RGB', (4, 4)).save(OUT / 'cauldron_g_black.png')
    write_dds_mips(Image.new('RGB', (4, 4)), TEX / 'cauldron_g.dds', 'DXT1')


def smooth_mesh():
    """two levels of Catmull-Clark in Blender (headless), its UVs carried, smooth normals"""
    raw = OUT / 'cauldron_raw.obj'
    subprocess.run(['/home/claude/tools/nifobj', str(SRC / 'meshes/clutter/common/cauldronempty02.nif'), str(raw)], check=True, capture_output=True)
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.obj_import(filepath=str(raw), forward_axis='Y', up_axis='Z')
    ob = [o for o in bpy.context.scene.objects if o.type == 'MESH'][0]
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.remove_doubles(threshold=0.0005, use_unselected=False)       # (the model's split seams welded so the subdivision runs across them)
    bpy.ops.object.mode_set(mode='OBJECT')
    md = ob.modifiers.new('sub', 'SUBSURF'); md.levels = 2; md.render_levels = 2; md.uv_smooth = 'PRESERVE_BOUNDARIES'
    bpy.ops.object.modifier_apply(modifier='sub')
    bpy.ops.object.shade_smooth()
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.quads_convert_to_tris(); bpy.ops.object.mode_set(mode='OBJECT')
    for m_ in ob.data.materials: m_.name = 'brazier'
    out = OUT / 'brazier.obj'
    bpy.ops.wm.obj_export(filepath=str(out), export_selected_objects=False, forward_axis='Y', up_axis='Z', export_materials=True,
                          export_normals=True, export_uv=True, export_triangulated_mesh=True)
    # one material named for the piece (the preview's and modelconv's)
    lines = []
    for ln in out.read_text().splitlines():
        if ln.startswith('mtllib'): continue
        lines.append('usemtl brazier' if ln.startswith('usemtl ') else ln)
    out.write_text('\n'.join(lines) + '\n')
    nv = sum(1 for ln in lines if ln.startswith('v ')); nf = sum(1 for ln in lines if ln.startswith('f '))
    print('cauldron mesh', nv, 'verts', nf, 'tris')


def nif():
    import eggpieces as E
    nifp = E.MESHD / 'egg' / 'brazier.nif'
    lines = [f'in {OUT / "brazier.obj"}', f'out {nifp}', 'scale 1', 'ground 1',
             'mat brazier diffuse=CurseOfAlduin\\egg\\cauldron_d.dds normal=CurseOfAlduin\\egg\\cauldron_n.dds glow=CurseOfAlduin\\egg\\cauldron_g.dds emit=1,1,1 emitmult=0 spec=0.35 gloss=40']
    jf = OUT / 'cauldron.job'; jf.write_text('\n'.join(lines) + '\n')
    r = subprocess.run([str(E.TP.TOOLS / 'modelconv'), str(jf)], capture_output=True, text=True)
    print('cauldron |', (r.stdout.strip() or r.stderr.strip())[-200:])
    if r.returncode: raise SystemExit('modelconv failed')
    E.TP.graft(nifp, E.egg_systems('brazier'), 'egg_brazier')


if __name__ == '__main__':
    textures(); smooth_mesh(); nif()
