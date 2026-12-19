"""(Dec 19) A look at a viewhull/viewbake model: his sheet on top, below it the model rendered in Cycles from the sheet's own angles
(front, back, side, top) and a three-quarter view; or a turntable clip.
  python3 tools/viewpreview.py <name> [still|turn]     -> build/mainegg/prev_<name>.png | clip_<name>.mp4
Uses build/mainegg/<name>.obj with <name>_d.png / _n.png / _g.png (tools/mainegg.py writes them), else the raw bake."""
import math, os, pathlib, subprocess, sys
import bpy
import numpy as np
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / 'build' / 'mainegg'
REF = ROOT / 'references' / 'mainegg'


def scene(name, glowcol=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.obj_import(filepath=str(OUT / f'{name}.obj'), forward_axis='Y', up_axis='Z')
    obs = list(bpy.context.selected_objects)
    m = bpy.data.materials.new('m'); m.use_nodes = True; N = m.node_tree.nodes; L = m.node_tree.links
    bsdf = N['Principled BSDF']
    d = OUT / f'{name}_d.png'; d = d if d.exists() else OUT / f'{name}_bake.png'
    t = N.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(str(d)); L.new(t.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.6
    n = OUT / f'{name}_n.png'
    if n.exists():
        tn = N.new('ShaderNodeTexImage'); tn.image = bpy.data.images.load(str(n)); tn.image.colorspace_settings.name = 'Non-Color'
        # DirectX green -> OpenGL
        sep = N.new('ShaderNodeSeparateColor'); L.new(tn.outputs['Color'], sep.inputs[0])
        inv = N.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; L.new(sep.outputs[1], inv.inputs[1])
        cmb = N.new('ShaderNodeCombineColor'); L.new(sep.outputs[0], cmb.inputs[0]); L.new(inv.outputs[0], cmb.inputs[1]); L.new(sep.outputs[2], cmb.inputs[2])
        nm = N.new('ShaderNodeNormalMap'); L.new(cmb.outputs[0], nm.inputs['Color']); L.new(nm.outputs[0], bsdf.inputs['Normal'])
    g = OUT / f'{name}_g.png'
    if g.exists():
        tg = N.new('ShaderNodeTexImage'); tg.image = bpy.data.images.load(str(g))
        L.new(tg.outputs['Color'], bsdf.inputs['Emission Color']); bsdf.inputs['Emission Strength'].default_value = 3.0
    for o in obs:
        o.data.materials.clear(); o.data.materials.append(m)
    # bounds
    import mathutils
    pts = [o.matrix_world @ mathutils.Vector(c) for o in obs for c in o.bound_box]
    lo = mathutils.Vector([min(p[i] for p in pts) for i in range(3)]); hi = mathutils.Vector([max(p[i] for p in pts) for i in range(3)])
    ctr = (lo + hi) / 2; rad = (hi - lo).length / 2
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 24; sc.cycles.use_denoising = True; sc.cycles.device = 'CPU'
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.42, 0.42, 0.42, 1)
    w.node_tree.nodes['Background'].inputs[1].default_value = 0.6
    for rot, e in (((50, 0, 30), 3.0), ((60, 0, 210), 1.2), ((-30, 0, 120), 0.6)):
        ld = bpy.data.lights.new('l', 'SUN'); ld.energy = e
        lo_ = bpy.data.objects.new('l', ld); lo_.rotation_euler = [math.radians(a) for a in rot]; sc.collection.objects.link(lo_)
    cd = bpy.data.cameras.new('c'); cd.type = 'ORTHO'; cd.ortho_scale = rad * 2.1
    cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam
    return sc, cam, ctr, rad


def aim(cam, ctr, rad, az, el):
    import mathutils
    d = mathutils.Vector((math.sin(math.radians(az)) * math.cos(math.radians(el)), math.cos(math.radians(az)) * math.cos(math.radians(el)), math.sin(math.radians(el))))
    cam.location = ctr + d * rad * 4
    cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()


def still(name):
    sc, cam, ctr, rad = scene(name)
    sc.render.resolution_x = sc.render.resolution_y = 520
    tiles = []
    for i, (az, el) in enumerate(((0, 0), (180, 0), (-90, 0), (0, 89.5), (35, 22), (20, -55))):
        aim(cam, ctr, rad, az, el)
        sc.render.filepath = str(OUT / f'_v{i}.png'); bpy.ops.render.render(write_still=True)
        tiles.append(Image.open(OUT / f'_v{i}.png').convert('RGB'))
    ref = Image.open(REF / f'{name}.png').convert('RGB')
    W = 520 * len(tiles); ref = ref.resize((W, int(ref.height * W / ref.width)))
    sheet = Image.new('RGB', (W, ref.height + 520), (40, 40, 40)); sheet.paste(ref, (0, 0))
    for i, t in enumerate(tiles): sheet.paste(t, (i * 520, ref.height))
    sheet.save(OUT / f'prev_{name}.png'); print('wrote', OUT / f'prev_{name}.png')


def turn(name, frames=48):
    sc, cam, ctr, rad = scene(name)
    sc.render.resolution_x = sc.render.resolution_y = 640
    fr = OUT / f'_turn_{name}'; fr.mkdir(exist_ok=True)
    for i in range(frames):
        aim(cam, ctr, rad, i * 360 / frames, 12)
        sc.render.filepath = str(fr / f'{i:03d}.png'); bpy.ops.render.render(write_still=True)
    subprocess.run(['ffmpeg', '-nostdin', '-y', '-loglevel', 'error', '-framerate', '24', '-i', str(fr / '%03d.png'), '-c:v', 'libx264',
                    '-pix_fmt', 'yuv420p', '-crf', '18', '-preset', 'veryfast', str(OUT / f'clip_{name}.mp4')], check=True)
    print('wrote', OUT / f'clip_{name}.mp4')


if __name__ == '__main__':
    (turn if (sys.argv[2:] or ['still'])[0] == 'turn' else still)(sys.argv[1])
