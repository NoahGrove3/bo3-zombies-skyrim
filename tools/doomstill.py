"""stills of the Doomcaller's sword: python3 tools/doomstill.py out.jpg [focus_y,size|-] angle ...   (the model as the game has it, Blender's Cycles)"""
import os, sys, math, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
out, foc, ang = sys.argv[1], sys.argv[2], [float(a) for a in sys.argv[3:]]
if foc != '-': os.environ['FOCUS'] = foc
import bpy, numpy as np, cv2, blendturn as BT
BT.RES = int(os.environ.get('RES', 1000)); BT.SPP = int(os.environ.get('SPP', 24)); piv, w = BT.scene_for('doomblade', 'classweap/doomblade.nif'); sc = bpy.context.scene; sc.render.resolution_x = int(os.environ.get('RX', BT.RES)); fr = []
for a in ang:
    piv.rotation_euler = (0, 0, math.radians(a)); sc.render.filepath = str(w / 'st.jpg'); bpy.ops.render.render(write_still=True); fr.append(cv2.imread(sc.render.filepath))
cv2.imwrite(out, np.hstack(fr))
