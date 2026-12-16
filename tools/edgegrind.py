"""(Dec 16, his: "the blades edge looks blunt not sharp" - his pick "Yes, rebuild with sharp edges") a cut-out blade's faces ground to a
keen edge: each named shape (the blade's two faces, one either side of z = 0) keeps its outline, UVs and everything else, but its depth
falls away toward the blade's outer outline - full depth from W units in, nothing at the edge itself - so the two faces meet in one line.
The outline is the blade's own silhouette (its holes filled), read from the shape's vertices.
    python3 tools/edgegrind.py <model.nif> <W> <shape> [shape ...]"""
import subprocess, sys, pathlib
import numpy as np, cv2

TOOLS = pathlib.Path('/home/claude/tools')
nif, W, shapes = sys.argv[1], float(sys.argv[2]), sys.argv[3:]
R = 20.0   # pixels a unit


def verts(s):
    out = subprocess.run([str(TOOLS / 'nifverts'), nif, s], capture_output=True, text=True, check=True).stdout.splitlines()[1:]
    return np.array([[float(x) for x in l.split()] for l in out if l.strip()])


Ps = {s: verts(s) for s in shapes}
allp = np.concatenate(list(Ps.values()))
lo = allp[:, :2].min(0) - 2
hi = allp[:, :2].max(0) + 2
w, h = (np.ceil((hi - lo) * R)).astype(int) + 1
sil = np.zeros((h, w), np.uint8)
for P in Ps.values():
    pts = ((P[:, :2] - lo) * R).astype(int)
    sil[pts[:, 1], pts[:, 0]] = 255
sil = cv2.dilate(sil, np.ones((5, 5), np.uint8))
sil = cv2.morphologyEx(sil, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
# (holes filled: only the blade's outer outline is ground)
ff = sil.copy(); m = np.zeros((h + 2, w + 2), np.uint8); cv2.floodFill(ff, m, (0, 0), 255)
sil = sil | (255 - ff)
dist = cv2.distanceTransform((sil > 0).astype(np.uint8), cv2.DIST_L2, 5) / R
for s, P in Ps.items():
    px = np.clip(((P[:, :2] - lo) * R).astype(int), 0, [w - 1, h - 1])
    d = dist[px[:, 1], px[:, 0]]
    k = np.clip(d / W, 0, 1) ** 0.85
    Q = P.copy(); Q[:, 2] *= k
    f = pathlib.Path('/tmp') / f'edgegrind_{s.replace(":", "_")}.txt'
    np.savetxt(f, Q, fmt='%.5f')
    subprocess.run([str(TOOLS / 'setverts'), nif, nif, s, str(f)], check=True)
    print(s, f'{(k < 0.999).sum()} of {len(k)} vertices ground')
