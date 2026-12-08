"""(Dec 7) a Hunyuan weapon's blade outlines in the game model's own space, for its effect to run along the edges (CLAUDE.md §1:
"A weapon's effect takes the weapon's shape"): the weapon's outline traced off its clean picture, kept where it lies inside the
blade areas drawn by hand, mapped into the built model's space by the fit planartex made (each vertex's picture spot and model
spot), every 2 units, with the outward direction at each point.

    python3 tools/bladeoutline.py <key> <picture> <built .obj> <out .json>
"""
import sys, json
import numpy as np, cv2
sys.path.insert(0, __import__('os').path.dirname(__file__))
import planartex

# the blade areas (picture pixels): only the cutting blades burn, not the head's designs or the haft
BLADES = {'scythe': [
    [[470, 150], [560, 82], [700, 78], [830, 205], [812, 212], [690, 122], [560, 118], [482, 185]],
    [[232, 418], [302, 418], [300, 590], [352, 712], [332, 716], [248, 600]],
    [[762, 902], [828, 893], [812, 985], [732, 1040], [728, 1030]]]}


def main(key, picture, obj, out):
    img = cv2.imread(picture)[..., ::-1]
    H, W = img.shape[:2]
    mask = planartex.weapon_mask(img)
    V = np.array([[float(x) for x in l.split()[1:4]] for l in open(obj) if l.startswith('v ')])
    # (the model was laid out from the same outline: its box is the picture weapon's box, turned so the picture's right is the
    # model's -x, the picture's top the model's +y)
    ys, xs = np.nonzero(mask)
    sx = -(V[:, 0].max() - V[:, 0].min()) / (xs.max() - xs.min()); sy = -(V[:, 1].max() - V[:, 1].min()) / (ys.max() - ys.min())
    X = np.array([[sx, 0], [0, sy], [V[:, 0].max() - sx * xs.min() + 0 * 0, V[:, 1].min() - sy * ys.max()]])
    X[2, 0] = V[:, 0].min() - sx * xs.max()
    cs, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    c = max(cs, key=len)[:, 0, :].astype(float)
    dist = cv2.distanceTransform(mask, cv2.DIST_L2, 5)
    gy, gx = np.gradient(cv2.GaussianBlur(dist, (0, 0), 2))
    lines = []
    for poly in BLADES[key]:
        inside = np.array([cv2.pointPolygonTest(np.array(poly, np.float32), (float(x), float(y)), True) >= -10 for x, y in c])
        # the runs of the outline inside this blade
        idx = np.nonzero(inside)[0]
        if not len(idx): continue
        runs, cur = [], [idx[0]]
        for i in idx[1:]:
            if i == cur[-1] + 1: cur.append(i)
            else: runs.append(cur); cur = [i]
        runs.append(cur)
        if len(runs) > 1 and runs[0][0] == 0 and runs[-1][-1] == len(c) - 1: runs[0] = runs.pop() + runs[0]
        for run in runs:
            pts = c[run]
            m = np.c_[pts, np.ones(len(pts))] @ X
            # every 2 units along it
            seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(m, axis=0), axis=1))]
            if seg[-1] < 6: continue
            s = np.arange(0, seg[-1], 2.0)
            mx = np.interp(s, seg, m[:, 0]); my = np.interp(s, seg, m[:, 1])
            ii = np.clip(np.searchsorted(seg, s), 0, len(pts) - 1)
            px, py = pts[ii, 0].astype(int), pts[ii, 1].astype(int)
            # (out of the weapon: across the outline, the side the picture's background is on)
            j0 = np.clip(ii - 4, 0, len(pts) - 1); j1 = np.clip(ii + 4, 0, len(pts) - 1)
            tx, ty = pts[j1, 0] - pts[j0, 0], pts[j1, 1] - pts[j0, 1]
            ox, oy = -ty, tx
            nn = np.hypot(ox, oy) + 1e-9; ox, oy = ox / nn, oy / nn
            fx_ = np.clip((px + ox * 4).astype(int), 0, W - 1); fy_ = np.clip((py + oy * 4).astype(int), 0, H - 1)
            flip = mask[fy_, fx_] > 0
            ox = np.where(flip, -ox, ox); oy = np.where(flip, -oy, oy)
            o = np.stack([ox, oy], 1) @ X[:2]                     # (into the model's space)
            o /= np.linalg.norm(o, axis=1, keepdims=True) + 1e-9
            lines.append([[round(float(a), 2), round(float(b), 2), round(float(u), 3), round(float(v), 3)] for a, b, (u, v) in zip(mx, my, o)])
    json.dump({'key': key, 'lines': lines}, open(out, 'w'))
    print(len(lines), 'outline runs,', sum(len(l) for l in lines), 'points')


if __name__ == '__main__':
    main(*sys.argv[1:5])
