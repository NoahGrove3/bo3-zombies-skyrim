"""How our items stand over their inventory cards, now and fixed, drawn in Blender on the processor: each model framed by the sphere Skyrim fits it by and its
inventory marker's nearness (tools/modelconv/invcheck.cpp), so their sizes to each other are the menu's own.
    python3 tools/invpreview.py <out.jpg> <key> [key ...]      build/inv/before/<key>.nif beside the fixed one (ITEMS)"""
import json, math, os, pathlib, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import blendturn as BT
ROOT = BT.ROOT; OUT = ROOT / 'build/inv'; M = ROOT / 'assets/fx/Meshes/CurseOfAlduin'
GAMET = pathlib.Path('/mnt/d/SteamLibrary/steamapps/common/Skyrim Special Edition/Data/Textures')
ITEMS = {   # key: name, before nif, after nif, upright (a weapon: its length stood up), turn to face us (degrees)
 'catalystwand': ('Catalyst Wand', None, 'alchemist/catalystwand.nif', 1, 0), 'echoshard': ('Echo Shard', None, 'trial/echoshard.nif', 0, 0),
 'dragon_big': ('Dragon Harness, choice A: your dragon, nearer', None, '../../../../build/inv/dragon_big.nif', 0, 35),
 'harness': ('Dragon Harness, choice B: the harness itself', None, 'items/harness.nif', 0, 20),
}
_old = BT.tex_png
def tex(rel, kind, work):
    p = _old(rel, kind, work)
    if p: return p
    r = rel.replace('\\', '/'); r = r[9:] if r.lower().startswith('textures/') else r
    q = GAMET
    for k in r.split('/'):
        q = next((x for x in q.iterdir() if x.name.lower() == k.lower()), None) if q and q.is_dir() else None
    if not q: return None
    if kind != 'd':
        b = q.stem[:-2] if q.stem.lower().endswith('_d') else q.stem
        q = q.with_name(f'{b}_{kind}.dds')
        if not q.exists(): return None
    d = work / (q.stem + '.png'); im = Image.open(q).convert('RGBA' if kind == 'n' else 'RGB'); im.save(d); return d
def upright_green(rel, kind, work):
    """Skyrim's relief maps run green downward, Blender's upward: turned over, or every carving is lit from the wrong side"""
    p = tex(rel, kind, work)
    if p and kind == 'n':
        im = np.asarray(Image.open(p).convert('RGBA')).copy(); im[..., 1] = 255 - im[..., 1]; p = pathlib.Path(p); p = p.with_name(p.stem + '_up.png'); Image.fromarray(im).save(p)
    return p
BT.tex_png = upright_green
def shot(nif, up, turn, out, px=620):
    import bpy
    f = subprocess.run([str(BT.TOOLS / 'invcheck'), str(nif)], capture_output=True, text=True).stdout.rstrip().split('\t')
    R, z = float(f[1]), float(f[4]); BT.WV.MESH = pathlib.Path('/'); BT.RES = px
    piv, _ = BT.scene_for('inv_' + pathlib.Path(nif).stem, str(nif)); sc = bpy.context.scene
    if not up:
        for o in [o for o in sc.objects if o.type == 'MESH']:
            v = np.concatenate([np.array([v.co[:] for v in q.data.vertices]) for q in sc.objects if q.type == 'MESH']); c = (v.min(0) + v.max(0)) / 2
            o.rotation_euler = (0, 0, 0); o.location = tuple(-c)
    piv.rotation_euler = (0, 0, math.radians(turn))
    cam = sc.camera.data; cam.type = 'ORTHO'; cam.ortho_scale = 2 * R / z * 1.62; cam.clip_end = 1e6
    sc.camera.location = (0, -R * 5, 0); sc.camera.rotation_euler = (math.radians(90), 0, 0)
    sc.render.resolution_x = sc.render.resolution_y = px; sc.render.filepath = str(out); bpy.ops.render.render(write_still=True)
if __name__ == '__main__':
    font = lambda s: ImageFont.truetype(str(next(p for p in (ROOT / 'assets').rglob('*.ttf'))), s)
    keys = sys.argv[2:]; P = 480; W = P * 2 + 20; H = P + 74; cols = 2 if len(keys) > 2 else 1
    A = Image.new('RGB', (cols * (W + 24) + 24, math.ceil(len(keys) / cols) * (H + 20) + 20), (14, 15, 18)); d = ImageDraw.Draw(A)
    for i, k in enumerate(keys):
        name, _, after, up, turn = ITEMS[k]; x = 24 + (i % cols) * (W + 24); y = 20 + (i // cols) * (H + 20)
        d.text((x + 4, y), name, font=font(30), fill=(225, 214, 180))
        for j, (n, t) in enumerate(((OUT / 'before' / f'{k}.nif', 'now'), (M / after, 'fixed'))):
            o = OUT / f'{k}_{j}.jpg'; shot(n, up, turn, o, 720); im = Image.open(o).resize((P, P), Image.LANCZOS)
            A.paste(im, (x + j * (P + 20), y + 44)); d.text((x + j * (P + 20) + 12, y + 54), t, font=font(22), fill=(150, 200, 150) if j else (200, 160, 140))
    A.save(sys.argv[1], quality=92); print(sys.argv[1])
