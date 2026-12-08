"""(Dec 7) a Hunyuan weapon's blade outlines in the game model's own space, for its effect to run along the edges (CLAUDE.md §1:
"A weapon's effect takes the weapon's shape"): the weapon's outline traced off its clean picture, kept where it lies inside the
blade areas drawn by hand, mapped into the built model's space by the fit planartex made (each vertex's picture spot and model
spot), every 2 units, with the outward direction at each point.

    python3 tools/bladeoutline.py <key> <picture> <the model built unposed (.obj)> <out .json>   (then posed as hyweapons.W says)
"""
import sys, json
import numpy as np, cv2
sys.path.insert(0, __import__('os').path.dirname(__file__))
import planartex

# the blade areas (picture pixels) that burn - not the head's designs or the haft
# (Noah, Dec 7: "I don't want the bottom of the handle to have the weapon effect, only the top blade" - his pick: the big top
# blade only, the great crescent)
BLADES = {
    # (Dec 7: the Herbalist's Sickle - its green-glass crescent, from the head's edge out to the point)
    'sickle': [[[250, 475], [285, 330], [375, 205], [480, 165], [598, 160], [612, 255], [560, 246], [470, 222], [385, 265], [312, 365], [288, 478]]],
    'scythe': [
    [[455, 112], [560, 66], [700, 64], [845, 205], [812, 220], [690, 128], [560, 124], [480, 196], [458, 182]]]}


def pose_xy(P, pose, normals=False):
    """the model's grip pose (tools/hyweapons.py W[...]['pose']): (cx, cy, deg) - the handle's grip spot moved to the origin,
    the handle there turned upright (deg counter-clockwise)"""
    cx, cy, deg = pose
    c, s_ = np.cos(np.radians(deg)), np.sin(np.radians(deg))
    Q = P if normals else P - [cx, cy]
    return np.stack([c * Q[:, 0] - s_ * Q[:, 1], s_ * Q[:, 0] + c * Q[:, 1]], 1)


def main(key, picture, obj, out, pose=None, mirrored=True):
    """(Dec 7, his in-game check: "the effects aren't fully on the blade part") the outline is now the model's own: its side
    silhouette, rasterised from its triangles at 8 px a unit - the flame sits exactly on the blade's edge. The picture only
    picks which stretch of the outline is blade (BLADES, mapped by the shared box)."""
    img = cv2.imread(picture)[..., ::-1]
    mask = planartex.weapon_mask(img)
    V, F = [], []
    for l in open(obj):
        if l.startswith('v '): V.append([float(x) for x in l.split()[1:4]])
        elif l.startswith('f '): F.append([int(t.split('/')[0]) - 1 for t in l.split()[1:4]])
    V = np.array(V); F = np.array(F)
    # picture -> model by the shared box (the picture's right is the model's -x, its top the model's +y)
    ys, xs = np.nonzero(mask)
    sx = (V[:, 0].max() - V[:, 0].min()) / (xs.max() - xs.min()) * (-1 if mirrored else 1); sy = -(V[:, 1].max() - V[:, 1].min()) / (ys.max() - ys.min())
    ox0, oy0 = V[:, 0].min() - sx * (xs.max() if mirrored else xs.min()), V[:, 1].min() - sy * ys.max()   # (mirrored: the model turned round, its side -z)
    to_pic = lambda x, y: ((x - ox0) / sx, (y - oy0) / sy)
    # the model's silhouette
    k = 8.0; x0, y0 = V[:, 0].min() - 4, V[:, 1].min() - 4
    Wd, Hd = int((V[:, 0].max() - x0 + 4) * k), int((V[:, 1].max() - y0 + 4) * k)
    sil = np.zeros((Hd, Wd), np.uint8)
    P = np.stack([(V[:, 0] - x0) * k, (V[:, 1] - y0) * k], 1).astype(np.int32)
    for f in F: cv2.fillConvexPoly(sil, P[f], 1)
    cs, _ = cv2.findContours(sil, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    c = max(cs, key=len)[:, 0, :].astype(float)
    cm = np.stack([c[:, 0] / k + x0, c[:, 1] / k + y0], 1)          # (model units)
    lines = []
    for poly in BLADES[key]:
        pp = np.array(poly, np.float32)
        inside = np.array([cv2.pointPolygonTest(pp, tuple(float(v) for v in to_pic(x, y)), True) >= -10 for x, y in cm])
        idx = np.nonzero(inside)[0]
        if not len(idx): continue
        runs, cur = [], [idx[0]]
        for i in idx[1:]:
            if i == cur[-1] + 1: cur.append(i)
            else: runs.append(cur); cur = [i]
        runs.append(cur)
        if len(runs) > 1 and runs[0][0] == 0 and runs[-1][-1] == len(c) - 1: runs[0] = runs.pop() + runs[0]
        for run in runs:
            m = cm[run]
            seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(m, axis=0), axis=1))]
            if seg[-1] < 6: continue
            s = np.arange(0, seg[-1], 2.0)
            mx = np.interp(s, seg, m[:, 0]); my = np.interp(s, seg, m[:, 1])
            ii = np.clip(np.searchsorted(seg, s), 0, len(m) - 1)
            j0 = np.clip(ii - 3, 0, len(m) - 1); j1 = np.clip(ii + 3, 0, len(m) - 1)
            tx, ty = m[j1, 0] - m[j0, 0], m[j1, 1] - m[j0, 1]
            nx, ny = -ty, tx
            nn = np.hypot(nx, ny) + 1e-9; nx, ny = nx / nn, ny / nn
            # (out of the blade: the side where the silhouette is empty)
            qx = np.clip(((mx + nx * 0.6) - x0) * k, 0, Wd - 1).astype(int); qy = np.clip(((my + ny * 0.6) - y0) * k, 0, Hd - 1).astype(int)
            flip = sil[qy, qx] > 0
            nx = np.where(flip, -nx, nx); ny = np.where(flip, -ny, ny)
            pts = np.stack([mx, my], 1); nrm = np.stack([nx, ny], 1)
            if pose: pts = pose_xy(pts, pose); nrm = pose_xy(nrm, pose, True)
            lines.append([[round(float(a), 2), round(float(b), 2), round(float(u), 3), round(float(v), 3)] for (a, b), (u, v) in zip(pts, nrm)])
    json.dump({'key': key, 'lines': lines}, open(out, 'w'))
    print(len(lines), 'outline runs,', sum(len(l) for l in lines), 'points')


if __name__ == '__main__':
    import hyweapons
    w = hyweapons.W[sys.argv[1]]
    main(*sys.argv[1:5], pose=w[7] if len(w) > 7 else None, mirrored=w[3][2] < 0)
