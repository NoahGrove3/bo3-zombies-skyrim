"""our own enemies (Noah, Dec 24, 21:36: "send me previews of enemy models and movement/attack animations"), built on Skyrim's own draugr body and skeleton.
    python3 tools/enemy.py clay            -> build/enemy/clay_body.png, clay_head.png: the views the design is painted over"""
import json, subprocess, sys, pathlib
import numpy as np, cv2
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'tools/hkx')]
W = ROOT / 'build/enemy'; DR = W / 'dr/meshes/actors/draugr'
def load(name='draugrmale'):
    p = W / f'{name}.json'
    if not p.exists(): subprocess.run(['/home/claude/tools/skindump', str(DR / f'character assets/{name}.nif'), str(p)], check=True, capture_output=True)
    return json.loads(p.read_text())
def world(d, shape):
    """the shape as it stands in its bind pose: every vertex carried by its bones"""
    s = next(x for x in d['shapes'] if x['name'] == shape); V = np.array(s['v'], float); o = np.zeros_like(V); w_ = np.zeros(len(V))
    for b in s['bones']:
        g, m = np.array(d['nodes'][b['n']]['g']), np.array(b['m']); R, t = g[1:10].reshape(3, 3) * g[0], g[10:]; r, u = m[1:10].reshape(3, 3) * m[0], m[10:]
        i, k = np.array(b['w']).T; i = i.astype(int); o[i] += k[:, None] * ((V[i] @ r.T + u) @ R.T + t); w_[i] += k
    return o / w_[:, None], np.array(s['t']), np.array(s['uv'])
def views(V, F, UV, tex, nrm, spec, res):
    import armview as A
    s = A.Shape(V, F, UV, tex, nrm, rough=.25)
    return s
if __name__ == '__main__':
    d = load(); V, F, UV = world(d, 'Body_Male_Naked'); print(V.min(0), V.max(0), UV.min(0), UV.max(0))
    # is the paint shared by both halves?
    import collections
    g = collections.Counter(map(tuple, (UV * 64).astype(int))); lr = [set(map(tuple, (UV[V[:, 0] * k > 2] * 128).astype(int))) for k in (1, -1)]; print('left/right cells shared', len(lr[0] & lr[1]), len(lr[0]), len(lr[1]))
