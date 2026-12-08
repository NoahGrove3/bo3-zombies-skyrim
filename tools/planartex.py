"""(Noah, Dec 7: the Hunyuan3D-2 scythe "looks way better" but "the textures look a little blurry") a flat weapon's colour taken
straight from its clean side-view picture instead of the generator's baked texture: the picture laid onto the model from the
side it was drawn from (front and back faces both take it), fitted by matching the model's outline to the picture's.

    retexture(glb, picture, out_png_prefix) -> (V, N, UV, F, colour RGB array, mask) in the .glb's own frame
The picture's plain background is found by its colour and painted over with the weapon's own edge colours, so no grey
bleeds onto the edges; detail (a normal map) comes from the picture's light and shade.
"""
import sys, pathlib
import numpy as np, cv2
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import glb2kit


def weapon_mask(img):
    """the weapon in a clean picture on a plain background: everything not within a few shades of the corner colour"""
    bg = np.median(np.concatenate([img[:20, :20].reshape(-1, 3), img[:20, -20:].reshape(-1, 3), img[-20:, :20].reshape(-1, 3), img[-20:, -20:].reshape(-1, 3)]), 0)
    d = np.abs(img.astype(np.float32) - bg).max(-1)
    m = (d > 18).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    keep = np.zeros_like(m)
    for i in range(1, n):
        if st[i, cv2.CC_STAT_AREA] > 40: keep[lab == i] = 1
    return keep


def fit(V2, mask):
    """the model's side outline (x right, y up) laid on the picture's weapon: bounding boxes first, then nudged and scaled to
    the best overlap of the two outlines"""
    ys, xs = np.nonzero(mask)
    bx0, bx1, by0, by1 = xs.min(), xs.max(), ys.min(), ys.max()
    mx0, my0 = V2.min(0); mx1, my1 = V2.max(0)
    def proj(p):
        sx, sy, ox, oy = p
        u = bx0 + ox + (V2[:, 0] - mx0) / (mx1 - mx0) * (bx1 - bx0) * sx
        v = by1 + oy - (V2[:, 1] - my0) / (my1 - my0) * (by1 - by0) * sy
        return u, v
    return proj, (1.0, 1.0, 0.0, 0.0)


def retexture(glb, picture, tex_size=4096, mirror=False):
    meshes, _ = glb2kit.load(glb)
    _, V, N, UV, F, mi = meshes[0]
    img = cv2.imread(str(picture))[..., ::-1].copy()
    H, W = img.shape[:2]
    mask = weapon_mask(img)
    V2 = V[:, :2].copy(); V2[:, 0] *= -1 if mirror else 1
    proj, p = fit(V2, mask)
    # (refine: try small scale and offset changes, keep the one whose projected vertices land most inside the weapon)
    best, bestp = -1, p
    for sx in (0.97, 0.985, 1.0, 1.015, 1.03):
        for sy in (0.97, 0.985, 1.0, 1.015, 1.03):
            for ox in (-6, -3, 0, 3, 6):
                for oy in (-6, -3, 0, 3, 6):
                    u, v = proj((sx, sy, ox, oy))
                    ui = np.clip(u.astype(int), 0, W - 1); vi = np.clip(v.astype(int), 0, H - 1)
                    s = mask[vi, ui].mean()
                    if s > best: best, bestp = s, (sx, sy, ox, oy)
    u, v = proj(bestp)
    # the colour: the picture, its background painted over with the weapon's own edge colours, upscaled to the texture size
    core = cv2.erode(mask, np.ones((5, 5), np.uint8))          # (the outline's grey antialiased rim is dropped too)
    _, lab = cv2.distanceTransformWithLabels((1 - core).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.nonzero(core == 0)
    src = np.zeros((lab.max() + 1, 2), np.int64)
    zy, zx = np.nonzero(core); src[lab[zy, zx]] = np.stack([zy, zx], 1)
    inp = img.copy(); near = src[lab]                         # every pixel outside the weapon takes its nearest weapon pixel
    inp = img[near[..., 0], near[..., 1]]
    k = tex_size / max(H, W)
    big = cv2.resize(inp, (int(W * k), int(H * k)), interpolation=cv2.INTER_LANCZOS4)
    pad = np.zeros((tex_size, tex_size, 3), np.uint8); pad[:big.shape[0], :big.shape[1]] = big
    UVn = np.stack([u * k / tex_size, v * k / tex_size], 1)
    return V, N, UVn, F, pad, best


if __name__ == '__main__':
    V, N, UV, F, tex, score = retexture(sys.argv[1], sys.argv[2])
    print('vertices inside the weapon:', round(float(score), 3), tex.shape)
