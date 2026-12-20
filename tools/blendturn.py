"""(Noah, Dec 18: his picks "Yes, use Blender here" and a "Turntable reel of all" - every model turning, no effects, beside his picture)
Each weapon's game model (its solid shapes, as the game draws them: diffuse, normal map with its shine in the alpha, glow map) rendered
in Blender's Cycles turning once, his picture on the left. Runs headless (the bpy module) in the workspace.

    python3 tools/blendturn.py [key ...]          (no keys: all of tools/weaponvfx.py WEAP)
    env FRAMES (48), RES (1080 high), SPP (24 samples, denoised), FOCUS="y,size" (a close look at one part), KEEP=1 (keep the frames)
Out: build/blendturn/clip_<key>.mp4 and build/blendturn/still_<key>.png (the first frame)."""
import math, os, pathlib, subprocess, sys
import numpy as np
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import weaponvfx as WV

OUT = ROOT / 'build' / 'blendturn'
TEXR = ROOT / 'assets' / 'fx' / 'Textures'
TOOLS = pathlib.Path('/home/claude/tools')
FRAMES = int(os.environ.get('FRAMES', 48)); RES = int(os.environ.get('RES', 1080)); SPP = int(os.environ.get('SPP', 24))
SKIP = ('_scb_', 'sheath', 'scabbard')


def tex_png(rel, kind, work):
    """the game's DDS as a PNG Blender reads (kind d / n / g); None when there is none"""
    rel = rel.replace('\\', '/')
    if rel.lower().startswith('textures/'): rel = rel[9:]
    cand = TEXR / rel
    if not cand.exists():
        hits = [q for q in TEXR.rglob('*.dds') if q.as_posix().lower().endswith(rel.lower())]
        if not hits: return None
        cand = hits[0]
    src = cand if kind == 'd' else cand.with_name(cand.name.replace('_d.dds', f'_{kind}.dds'))
    if not src.exists(): return None
    dst = work / (src.stem + '.png')
    if not dst.exists() or dst.stat().st_mtime < src.stat().st_mtime:   # (a rebuilt texture is read again, never a stale copy)
        im = Image.open(src)
        im = im.convert('RGBA' if kind == 'n' else 'RGB')
        if max(im.size) > 2048: im.thumbnail((2048, 2048))
        im.save(dst)
    return dst


def scene_for(key, model):
    import bpy
    work = OUT / key; work.mkdir(parents=True, exist_ok=True)
    obj = work / 'model.obj'
    subprocess.run([str(TOOLS / 'nifobj'), str(WV.MESH / model), str(obj)], check=True, capture_output=True)
    # one OBJ group per texture, the sheath and the effect shapes left out
    L = open(obj).read().splitlines()
    mats, out = {}, []
    for ln in L:
        if ln.startswith('usemtl '):
            t = ln.split(' ', 1)[1].strip()
            name = 'skip' if any(s in t.lower() for s in SKIP) else mats.setdefault(t, f'm{len(mats)}')
            out.append(f'usemtl {name}')
        elif ln.startswith('# node'): continue
        else: out.append(ln)
    (work / 'clean.obj').write_text('\n'.join(out) + '\n')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    bpy.ops.wm.obj_import(filepath=str(work / 'clean.obj'), forward_axis='Y', up_axis='Z')
    parts = [o for o in sc.objects if o.type == 'MESH']
    for o in parts:
        for i, slot in enumerate(o.material_slots):
            mname = slot.material.name if slot.material else 'skip'
            tex = next((t for t, m in mats.items() if m == mname.split('.')[0]), None)
            slot.material = make_mat(mname, tex, work)
    # the weapon upright (its length, the NIF's y, made Blender's z) and centred, on a turning empty
    piv = bpy.data.objects.new('pivot', None); sc.collection.objects.link(piv)
    allv = np.concatenate([np.array([v.co[:] for v in o.data.vertices]) for o in parts])
    lo, hi = allv.min(0), allv.max(0); c = (lo + hi) / 2
    for o in parts:
        o.parent = piv
        o.rotation_euler = (math.pi / 2, 0, 0)
    # the rotation maps (x, y, z) -> (x, -z, y): centre in that frame
    cen = np.array([c[0], -c[2], c[1]])
    for o in parts: o.location = tuple(-cen)
    size = float(max(hi[1] - lo[1], hi[0] - lo[0], hi[2] - lo[2]))
    cam = bpy.data.cameras.new('cam'); cam.lens = 85
    co = bpy.data.objects.new('cam', cam); sc.collection.objects.link(co)
    dist = size * 2.75
    co.location = (0, -dist, size * 0.06); co.rotation_euler = (math.radians(88.5), 0, 0)
    if os.environ.get('FOCUS'):   # (Dec 20: a close look at one part - FOCUS="<height on the weapon (its own y)>,<size to frame>")
        fy_, fs_ = [float(v) for v in os.environ['FOCUS'].split(',')]
        co.location = (0, -fs_ * 2.75, fy_ - c[1]); co.rotation_euler = (math.radians(90), 0, 0)
    sc.camera = co
    for nm, loc, en, col in (('key', (-0.6, -1.0, 0.9), 4.0, (1.0, 0.97, 0.92)), ('rim', (0.9, 0.9, 0.5), 5.0, (0.85, 0.9, 1.0)),
                             ('fill', (1.0, -0.6, -0.2), 1.3, (1.0, 1.0, 1.0))):
        l = bpy.data.lights.new(nm, 'SUN'); l.energy = en; l.color = col; l.angle = math.radians(8)
        lo_ = bpy.data.objects.new(nm, l); sc.collection.objects.link(lo_)
        d = np.array(loc, float); d /= np.linalg.norm(d)
        lo_.rotation_mode = 'QUATERNION'
        from mathutils import Vector
        lo_.rotation_quaternion = Vector((-d).tolist()).to_track_quat('-Z', 'Y')
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (0.045, 0.047, 0.052, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 1.0
    sc.render.engine = 'CYCLES'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.device = 'CPU'
    sc.render.resolution_y = RES; sc.render.resolution_x = int(RES * 8 / 9)
    sc.render.film_transparent = False; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 92
    return piv, work


def make_mat(name, tex, work):
    import bpy
    m = bpy.data.materials.new(name + '_x'); m.use_nodes = True
    nt = m.node_tree; bs = nt.nodes['Principled BSDF']
    if not tex:
        bs.inputs['Alpha'].default_value = 0.0; m.blend_method = 'BLEND' if hasattr(m, 'blend_method') else None
        return m
    d, n, g = tex_png(tex, 'd', work), tex_png(tex, 'n', work), tex_png(tex, 'g', work)
    def img(p, non_color=False):
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(str(p))
        if non_color: t.image.colorspace_settings.name = 'Non-Color'
        return t
    if d: nt.links.new(img(d).outputs['Color'], bs.inputs['Base Color'])
    if n:
        tn = img(n, True); nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 0.7
        nt.links.new(tn.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], bs.inputs['Normal'])
        # Skyrim keeps the shine in the normal map's alpha: shiny -> low roughness, a metal sheen on the shiny parts
        inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'MULTIPLY_ADD'; inv.inputs[1].default_value = -0.45; inv.inputs[2].default_value = 0.78
        nt.links.new(tn.outputs['Alpha'], inv.inputs[0])
        cl = nt.nodes.new('ShaderNodeClamp'); cl.inputs['Min'].default_value = 0.28
        nt.links.new(inv.outputs[0], cl.inputs['Value']); nt.links.new(cl.outputs[0], bs.inputs['Roughness'])
        mt = nt.nodes.new('ShaderNodeMath'); mt.operation = 'MULTIPLY'; mt.inputs[1].default_value = 0.55
        nt.links.new(tn.outputs['Alpha'], mt.inputs[0]); nt.links.new(mt.outputs[0], bs.inputs['Metallic'])
    if g:
        tg = img(g); nt.links.new(tg.outputs['Color'], bs.inputs['Emission Color']); bs.inputs['Emission Strength'].default_value = 2.5
    return m


def turntable(key):
    import bpy
    model, pic, label = WV.WEAP[key]
    piv, work = scene_for(key, model)
    sc = bpy.context.scene
    fr = work / 'fr'; fr.mkdir(exist_ok=True)
    for f in range(FRAMES):
        piv.rotation_euler = (0, 0, 2 * math.pi * f / FRAMES)
        sc.render.filepath = str(fr / f'{f:03d}.jpg')
        bpy.ops.render.render(write_still=True)
    # his picture on the left, the model on the right
    pp = WV.PICFILL.get(key) if not pic else pic
    picp = ROOT / pp if pp else None
    panel = work / 'pic.png'
    H = RES; Wp = int(RES * 8 / 9)
    canvas = Image.new('RGB', (Wp, H), (12, 12, 14))
    if picp and picp.exists():
        im = Image.open(picp).convert('RGB'); im.thumbnail((Wp - 40, H - 80)); canvas.paste(im, ((Wp - im.width) // 2, (H - im.height) // 2))
    from PIL import ImageDraw
    ImageDraw.Draw(canvas).text((24, 20), label, fill=(225, 210, 170))
    canvas.save(panel)
    clip = OUT / f'clip_{key}.mp4'; tmp = OUT / f'clip_{key}.tmp.mp4'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-loop', '1', '-i', str(panel), '-framerate', '24', '-i', str(fr / '%03d.jpg'),
                    '-filter_complex', '[0:v][1:v]hstack=2,scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,format=yuv420p',
                    '-frames:v', str(FRAMES), '-r', '24', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', str(tmp)], check=True)
    tmp.rename(clip)
    Image.open(fr / '000.jpg').save(OUT / f'still_{key}.png')
    if not os.environ.get('KEEP'):
        for p in fr.glob('*.jpg'): p.unlink()
    print('clip', key, clip)


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    for k in (sys.argv[1:] or list(WV.WEAP)):
        turntable(k)
