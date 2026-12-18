"""(Noah, Dec 18: "Make the new effects in blender" - his pick "Both", the second half: effect meshes) Real ice crystals grown on the
weapons whose pick is frost crystals - the Rimewick Quarterstaff ("Ice crystal growth - rime crystals glinting on both heads") and Eclipse
Edge ("one edge rimed with frost crystals"): clusters of six-sided crystals, each a prism with a cut point, modelled in Blender (bmesh) on
the model's own surface, sharp-faceted, their faces lit and catching the light as they turn; their glow breathes with the weapon's.

    python3 tools/blendcrystals.py [lanternwick] [eclipse]
The crystals go into the weapon's clean model (build/weaponvfx/src/<key>.nif) as one shape '<Root>_ice' before its particles are laid."""
import math, pathlib, subprocess, sys
import numpy as np
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import weaponvfx as WV

OUT = ROOT / 'build' / 'blendcrystals'
TOOLS = pathlib.Path('/home/claude/tools')
#            anchor set, clusters, crystal length (min, max), radius (min, max)
PLAN = {'lanternwick': ('ends', 22, (0.9, 2.4), (0.14, 0.3)),
        'eclipse': ('edgeL', 26, (0.6, 1.7), (0.1, 0.22))}
rng = np.random.default_rng(18)


def ice_textures(work):
    """the ice: clear pale blue, deeper toward the root, near white at the tips, fine inner fractures; its glow a cold light rising to the tip"""
    H, W = 1024, 256
    v = np.linspace(0, 1, H)[:, None] * np.ones((1, W))
    base = np.stack([0.55 + 0.4 * v, 0.75 + 0.22 * v, 0.92 + 0.08 * v], -1)
    n = rng.normal(0, 1, (H // 8, W // 8)); n = np.asarray(Image.fromarray(((n - n.min()) / np.ptp(n) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)) / 255.0
    lines = np.zeros((H, W))
    for _ in range(40):
        x0, y0 = rng.uniform(0, W), rng.uniform(0, H); a = rng.uniform(-1.2, 1.2); L_ = rng.uniform(40, 200)
        for t in np.linspace(0, L_, int(L_)):
            x, y = int(x0 + math.sin(a) * t) % W, int(y0 + math.cos(a) * t)
            if 0 <= y < H: lines[y, x] = 1
    lines = np.asarray(Image.fromarray((lines * 255).astype(np.uint8)).resize((W, H))) / 255.0
    d = np.clip(base * (0.86 + 0.18 * n[..., None]) + lines[..., None] * 0.22, 0, 1)
    g = np.clip(np.stack([0.25, 0.55, 0.85]) * (0.15 + 0.85 * v[..., None] ** 2) + lines[..., None] * 0.25, 0, 1)
    Image.fromarray((d * 255).astype(np.uint8)).save(work / 'ice_d.png'); Image.fromarray((g * 255).astype(np.uint8)).save(work / 'ice_g.png')
    nm = np.dstack([np.full((64, 64), 128), np.full((64, 64), 128), np.full((64, 64), 255), np.full((64, 64), 235)]).astype(np.uint8)
    Image.fromarray(nm, 'RGBA').save(work / 'ice_n.png')


def grow(key):
    import bpy, bmesh
    from mathutils import Vector, Matrix
    model = WV.WEAP[key][0]
    src = WV.WORK / 'src' / f'{key}.nif'
    if not src.exists():
        src.parent.mkdir(parents=True, exist_ok=True); import shutil; shutil.copyfile(WV.MESH / model, src)
    # (any crystals from before taken out first, so they are never read as part of the weapon's surface)
    jb = OUT / f'{key}_drop.job'; jb.write_text(f'base {src}\nout {src}\ndrop _ice\ndrop Skyrim_ice\n')
    subprocess.run([str(TOOLS / 'fxwrite'), str(jb)], capture_output=True)
    V, nodes = WV.obj_of(src, WV.WORK / f'{key}_ice.obj')
    P = WV.points(key, V, nodes)[PLAN[key][0]]
    setn, nclu, (l0, l1), (r0, r1) = PLAN[key]
    # anchors spread out (no two clusters on top of each other)
    pick = []
    for i in rng.permutation(len(P)):
        if all(np.linalg.norm(P[i] - q) > 1.6 for q in pick): pick.append(P[i])
        if len(pick) >= nclu: break
    # the weapon's own middle line (x = 0, z = 0 up its length): crystals stand out from it, tilted at random
    bpy.ops.wm.read_factory_settings(use_empty=True)
    me = bpy.data.meshes.new('ice'); bm = bmesh.new()
    uvl = bm.loops.layers.uv.new('UVMap')
    for a in pick:
        out = np.array([a[0], 0.0, a[2]]); out = out / (np.linalg.norm(out) + 1e-6)
        if np.linalg.norm(out) < 0.5: out = np.array([1.0, 0, 0])
        for _ in range(rng.integers(3, 6)):
            d = out + rng.normal(0, 0.45, 3) + np.array([0, rng.uniform(-0.3, 0.5), 0]); d /= np.linalg.norm(d)
            L_ = rng.uniform(l0, l1); r = rng.uniform(r0, r1) * (0.6 + 0.4 * L_ / l1)
            body = bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=r, radius2=r * 0.92, depth=L_ * 0.72)
            tip = bmesh.ops.create_cone(bm, cap_ends=False, segments=6, radius1=r * 0.92, radius2=0.0, depth=L_ * 0.28)
            rot = Vector((0, 0, 1)).rotation_difference(Vector(d.tolist())).to_matrix().to_4x4()
            spin = Matrix.Rotation(rng.uniform(0, math.pi), 4, 'Z')
            base = Vector((a - d * L_ * 0.18).tolist())
            for vs, off in ((body['verts'], L_ * 0.36), (tip['verts'], L_ * 0.72 + L_ * 0.14)):
                bmesh.ops.transform(bm, matrix=Matrix.Translation(base) @ rot @ spin @ Matrix.Translation((0, 0, off)), verts=vs)
    bm.normal_update()
    # uv: v up each crystal (root 0 to tip 1), u round it
    for f in bm.faces:
        for lp in f.loops:
            co = lp.vert.co
            lp[uvl].uv = (0.5 + 0.5 * math.atan2(co.y, co.x) / math.pi, 0.0)
    me_obj = bpy.data.objects.new('ice', me); bpy.context.scene.collection.objects.link(me_obj)
    bm.to_mesh(me); bm.free()
    # v from each vertex's place along its own crystal: its share of the way from the cluster's anchor out to its furthest point
    me.calc_loop_triangles()
    anchors = np.array(pick)
    for poly in me.polygons:
        for li in poly.loop_indices:
            co = np.array(me.vertices[me.loops[li].vertex_index].co[:])
            dd = np.linalg.norm(anchors - co, axis=1).min()
            me.uv_layers[0].data[li].uv[1] = float(np.clip(dd / (l1 * 0.95), 0, 1))
    for p_ in me.polygons: p_.use_smooth = False   # (cut faces: each its own flat light)
    mod = me_obj.modifiers.new('bevel', 'BEVEL'); mod.width = 0.012; mod.segments = 1; mod.limit_method = 'ANGLE'
    bpy.context.view_layer.objects.active = me_obj; me_obj.select_set(True)
    bpy.ops.object.modifier_apply(modifier='bevel')
    mat = bpy.data.materials.new('ice'); me.materials.append(mat)
    work = OUT / key; work.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.obj_export(filepath=str(work / 'ice.obj'), export_selected_objects=True, forward_axis='Y', up_axis='Z',
                          export_normals=True, export_uv=True, export_materials=True, apply_modifiers=True)
    print(key, len(pick), 'clusters', len(me.polygons), 'faces')
    return work


def to_nif(key, work):
    """the crystals as their own lit shape in the weapon's clean model (modelconv, then grafted beside its other parts)"""
    sys.path.insert(0, str(ROOT / 'tools'))
    import gauntlet as g
    folder = pathlib.Path(WV.WEAP[key][0]).parent.as_posix()
    g.TEXDIR = ROOT / 'assets/fx/Textures/CurseOfAlduin' / folder; g.TEXREL = f'CurseOfAlduin\\{folder}\\'
    ice_textures(work)
    D = g.save(np.asarray(Image.open(work / 'ice_d.png')).astype(np.float32), f'{key}_ice_d.dds')
    N = g.save(np.asarray(Image.open(work / 'ice_n.png')).astype(np.float32), f'{key}_ice_n.dds', True)
    G = g.save(np.asarray(Image.open(work / 'ice_g.png')).astype(np.float32), f'{key}_ice_g.dds')
    donor = work / 'ice.nif'
    job = work / 'ice.job'
    job.write_text('\n'.join([f'in {work / "ice.obj"}', f'out {donor}', 'scale 1', 'ground 0', 'origin 1',
                              f'mat ice diffuse={D} normal={N} glow={G} emit=0.6,0.85,1.0 emitmult=1.3 spec=3.0 gloss=220']) + '\n')
    r = subprocess.run([str(TOOLS / 'modelconv'), str(job)], capture_output=True, text=True); print(r.stdout.strip()[-200:] or r.stderr[-300:])
    src = WV.WORK / 'src' / f'{key}.nif'
    root = subprocess.run([str(TOOLS / 'nifshapes'), str(src)], capture_output=True, text=True).stdout.split('\n')[0].split()[-1]
    # (any crystals from before taken out first - grafted shapes come in named Skyrim_<name>, renamed <Root>_ice)
    subprocess.run([str(TOOLS / 'nifgraft'), str(src), str(donor), str(src), '1', '0', '0', '0', '0', f'{root}_ice', 'Skyrim_ice:0'], check=True)
    subprocess.run([str(TOOLS / 'shapename'), str(src), str(src), 'Skyrim_ice', f'{root}_ice'], check=True)
    print(key, 'ice grafted into', src)


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    for k in (sys.argv[1:] or list(PLAN)):
        to_nif(k, grow(k))
