"""(Dec 19) Stage 2 of tools/viewhull.py, in Blender (bpy, headless): the carved hull decimated and smoothed, unwrapped, and its colour
baked from his sheet of views - each surface point reads every view that sees it (front, back, both sides, top), weighted by
max(0, n . d)^P, so the views blend across the corners instead of one view smearing round them.
  python3 tools/viewbake.py <name> <tris> <texsize> [extra sheet-space images to bake the same way, e.g. a glow sheet]
Writes build/mainegg/<name>.obj (with UVs) and <name>_bake.png (+ <name>_bake_<i>.png for the extras)."""
import json, math, pathlib, sys
import bpy, bmesh

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / 'build' / 'mainegg'
P = 6.0


def view_maps(meta, W, H):
    """world -> sheet pixel (u, v) as u = au . P + bu, plus the direction each view looks from"""
    k = meta['k']; g = meta['grid']; vs = meta['views']
    fx, fy, fw, fh = vs['front']['box']
    out = []
    # front: u = fcx + X/k, v = fy + fh - Z/k
    out.append(((-1 / k, 0, 0), fx + fw / 2, (0, 0, -1 / k), fy + fh, (0, 1, 0)))
    if 'back' in vs:
        bx, by, bw, bh = vs['back']['box']; sb = bh / fh
        out.append(((sb / k, 0, 0), bx + bw / 2, (0, 0, -sb / k), by + bh, (0, -1, 0)))
    sx, sy, sw, sh = vs['side']['box']; ss = sh / fh
    side = ((0, -ss / k, 0), sx + sw / 2, (0, 0, -ss / k), sy + sh)
    out.append(side + ((-1, 0, 0),))
    out.append(side + ((1, 0, 0),))
    if 'top' not in vs:
        out.append(side + ((0, 0, 1),))   # (no top view: the top reads the side view's own stone straight down)
    if 'top' in vs:
        tx, ty, tw, th = vs['top']['box']; st = tw / fw
        out.append(((-st / k, 0, 0), tx + tw / 2, (0, st / k, 0), ty + th / 2, (0, 0, 1)))
    # pixel -> 0..1 texture coordinates (v up in Blender)
    return [((au[0] / W, au[1] / W, au[2] / W), bu / W, (-av[0] / H, -av[1] / H, -av[2] / H), 1 - bv / H, d) for au, bu, av, bv, d in out]


def material(img, maps):
    m = bpy.data.materials.new('bake'); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    for n in list(N): N.remove(n)
    tc = N.new('ShaderNodeTexCoord')
    acc_c = None; acc_w = None
    for au, bu, av, bv, d in maps:
        def lin(a, b):
            dot = N.new('ShaderNodeVectorMath'); dot.operation = 'DOT_PRODUCT'
            L.new(tc.outputs['Object'], dot.inputs[0]); dot.inputs[1].default_value = a
            add = N.new('ShaderNodeMath'); add.operation = 'ADD'; add.inputs[1].default_value = b
            L.new(dot.outputs['Value'], add.inputs[0]); return add.outputs[0]
        cmb = N.new('ShaderNodeCombineXYZ')
        L.new(lin(au, bu), cmb.inputs[0]); L.new(lin(av, bv), cmb.inputs[1])
        tex = N.new('ShaderNodeTexImage'); tex.image = img; tex.extension = 'EXTEND'; tex.interpolation = 'Cubic'
        L.new(cmb.outputs[0], tex.inputs['Vector'])
        nd = N.new('ShaderNodeVectorMath'); nd.operation = 'DOT_PRODUCT'
        L.new(tc.outputs['Normal'], nd.inputs[0]); nd.inputs[1].default_value = d
        mx = N.new('ShaderNodeMath'); mx.operation = 'MAXIMUM'; mx.inputs[1].default_value = 0.0
        L.new(nd.outputs['Value'], mx.inputs[0])
        pw = N.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = P
        L.new(mx.outputs[0], pw.inputs[0])
        w = N.new('ShaderNodeMath'); w.operation = 'ADD'; w.inputs[1].default_value = 1e-4   # (the underside still reads something)
        L.new(pw.outputs[0], w.inputs[0])
        sc = N.new('ShaderNodeVectorMath'); sc.operation = 'SCALE'
        L.new(tex.outputs['Color'], sc.inputs[0]); L.new(w.outputs[0], sc.inputs['Scale'])
        if acc_c is None:
            acc_c, acc_w = sc.outputs[0], w.outputs[0]
        else:
            a = N.new('ShaderNodeVectorMath'); a.operation = 'ADD'; L.new(acc_c, a.inputs[0]); L.new(sc.outputs[0], a.inputs[1]); acc_c = a.outputs[0]
            b = N.new('ShaderNodeMath'); b.operation = 'ADD'; L.new(acc_w, b.inputs[0]); L.new(w.outputs[0], b.inputs[1]); acc_w = b.outputs[0]
    inv = N.new('ShaderNodeMath'); inv.operation = 'DIVIDE'; inv.inputs[0].default_value = 1.0; L.new(acc_w, inv.inputs[1])
    fin = N.new('ShaderNodeVectorMath'); fin.operation = 'SCALE'; L.new(acc_c, fin.inputs[0]); L.new(inv.outputs[0], fin.inputs['Scale'])
    em = N.new('ShaderNodeEmission'); L.new(fin.outputs[0], em.inputs['Color'])
    o = N.new('ShaderNodeOutputMaterial'); L.new(em.outputs[0], o.inputs['Surface'])
    tgt = N.new('ShaderNodeTexImage'); tgt.name = 'target'
    N.active = tgt
    return m, tgt


def main(name, tris, size, extras):
    meta = json.loads((OUT / f'{name}_views.json').read_text())
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.obj_import(filepath=str(OUT / f'{name}_hull.obj'), forward_axis='Y', up_axis='Z')
    ob = bpy.context.selected_objects[0]; bpy.context.view_layer.objects.active = ob
    me = ob.data
    # the normals outward (marching cubes' winding after the axis flips)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    ratio = min(1.0, tris / max(1, len(me.polygons)))
    d = ob.modifiers.new('dec', 'DECIMATE'); d.ratio = ratio
    bpy.ops.object.modifier_apply(modifier='dec')
    sm = ob.modifiers.new('sm', 'SMOOTH'); sm.factor = 0.6; sm.iterations = 12
    bpy.ops.object.modifier_apply(modifier='sm')
    bpy.ops.object.shade_smooth()
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(55), island_margin=0.004)
    bpy.ops.object.mode_set(mode='OBJECT')
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 1; sc.cycles.device = 'CPU'
    sc.render.bake.margin = 16
    srcs = [OUT / f'{name}_up4.png'] + [pathlib.Path(e) for e in extras]
    for i, src in enumerate(srcs):
        img = bpy.data.images.load(str(src)); img.colorspace_settings.name = 'sRGB'
        # the views' boxes are in the original sheet's pixels; the image may be the 4x upscale: map in 0..1 of the original
        W0, H0 = meta['sheet']
        maps = view_maps(meta, W0, H0)
        mat, tgt = material(img, maps)
        me.materials.clear(); me.materials.append(mat)
        out = bpy.data.images.new(f'out{i}', size, size, alpha=False); out.colorspace_settings.name = 'sRGB'
        tgt.image = out
        bpy.ops.object.bake(type='EMIT', margin=16)
        out.filepath_raw = str(OUT / (f'{name}_bake.png' if i == 0 else f'{name}_bake_{i}.png')); out.file_format = 'PNG'; out.save()
        print('baked', src.name, flush=True)
    bpy.ops.wm.obj_export(filepath=str(OUT / f'{name}.obj'), export_selected_objects=False, export_materials=False,
                          export_normals=True, export_uv=True, forward_axis='Y', up_axis='Z')
    print(name, 'tris', sum(len(p.vertices) - 2 for p in me.polygons))


if __name__ == '__main__':
    main(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4:])
