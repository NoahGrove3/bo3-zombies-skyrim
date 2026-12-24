"""stills of a remade weapon as Blender draws it: python3 tools/remakestill.py <key> <out.jpg> [ang,focus y,size[,x][,tilt]] ... (RES, SPP; NIF=<path>)"""
import os, sys, pathlib, math, shutil
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT / 'tools'))
import numpy as np, cv2, subprocess
def main(key, out, shots):
    import bpy, blendturn as BT, weaponvfx as WV
    BT.SPP = int(os.environ.get('SPP', 20)); BT.RES = int(os.environ.get('RES', 900)); BT.OUT = ROOT / 'build/remake/_st'
    src = os.environ.get('NIF') or str(ROOT / f'build/remake/{key}/new.nif'); rel = f'_{key}.nif'; shutil.copy(src, WV.MESH / rel)
    ims = []
    try:
        piv, w = BT.scene_for('s_' + key, rel); sc = bpy.context.scene; cam = sc.camera; sc.world.node_tree.nodes['Background'].inputs[0].default_value = (.16, .17, .19, 1); lo = np.array([v for o in sc.objects if o.type == 'MESH' for v in o.bound_box]); c = (lo.min(0) + lo.max(0)) / 2; ln = max(lo.max(0) - lo.min(0))
        for i, s in enumerate(shots):
            q = [float(v) for v in s.split(',')]; a, fy, size = q[:3]; fx = q[3] if len(q) > 3 else None; ti = q[4] if len(q) > 4 else 0
            piv.rotation_euler = (0, 0, math.radians(a)); dx = 0 if fx is None else (fx - c[0]) * math.cos(math.radians(a)); cam.location = (dx, -size * 2.75, fy - c[1] + size * 2.75 * math.tan(math.radians(ti))); cam.rotation_euler = (math.radians(90 - ti), 0, 0)
            sc.render.resolution_x = int(BT.RES * (1.0 if size < 40 else .62)); sc.render.filepath = str(w / f'q{i}.jpg'); bpy.ops.render.render(write_still=True); ims.append(cv2.imread(str(w / f'q{i}.jpg')))
    finally: (WV.MESH / rel).unlink()
    cv2.imwrite(out, np.hstack(ims), [1, 92])
main(sys.argv[1], sys.argv[2], sys.argv[3:])
