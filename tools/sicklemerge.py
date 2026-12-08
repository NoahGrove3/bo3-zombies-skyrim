"""(Noah, Dec 8: "the skulls on the model for the sickle look distorted. The blade part of the sickle looks great, but make sure the
rest of the weapon model is just as high quality" - his pick "Both") the sickle's head and upper handle generated again by
Hunyuan3D-2 from a close-up of his picture (far more carved detail: the ridges, the skull's face), joined to the first model's
blade and lower handle; the picture then laid on the whole as before (tools/planartex.py), and the point sharpened
(tools/hyweapons.py TIPS).

    python3 tools/sicklemerge.py <first model .glb> <head close-up .glb> <clean picture> <head crop box x0,y0,x1,y1,pad>

Both models are placed on the picture (each by its outline's box against the picture's - the close-up against its own crop),
so they share one frame: the head region (right of the blade's root, above the handle's middle) is taken from the close-up,
the rest from the first, overlapping a few pixels so no seam opens."""
import sys, pathlib
import numpy as np, cv2
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import glb2kit, planartex


def to_pic(V2, mask):
    """the model's side view (x right, y up) on the picture by the outline boxes"""
    ys, xs = np.nonzero(mask)
    bx0, bx1, by0, by1 = xs.min(), xs.max(), ys.min(), ys.max()
    mx0, my0 = V2.min(0); mx1, my1 = V2.max(0)
    u = bx0 + (V2[:, 0] - mx0) / (mx1 - mx0) * (bx1 - bx0)
    v = by1 - (V2[:, 1] - my0) / (my1 - my0) * (by1 - by0)
    return np.stack([u, v], 1), (bx1 - bx0) / (mx1 - mx0)


def vnormals(V, F):
    N = np.zeros_like(V)
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    for k in range(3): np.add.at(N, F[:, k], fn)
    return N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12)


def merge(old_glb, head_glb, picture, box):
    x0, y0, x1, y1, pad = box
    img = cv2.imread(str(picture))[..., ::-1]
    mask = planartex.weapon_mask(img)
    (_, Vo, No, UVo, Fo, mo), = glb2kit.load(old_glb)[0][:1]
    (_, Vh, Nh, UVh, Fh, mh), = glb2kit.load(head_glb)[0][:1]
    Po, so = to_pic(Vo[:, :2], mask)
    # the close-up's own picture: the crop, padded square, at 1024
    crop = img[y0:y1, x0:x1]; h, w = crop.shape[:2]; S = max(w, h) + pad
    sq = np.full((S, S, 3), 255, np.uint8); ox, oy = (S - w) // 2, (S - h) // 2; sq[oy:oy + h, ox:ox + w] = crop
    cm = planartex.weapon_mask(cv2.resize(sq, (1024, 1024), interpolation=cv2.INTER_LANCZOS4))
    Ph, sh = to_pic(Vh[:, :2], cm)
    Ph = Ph * (S / 1024.0) + [x0 - ox, y0 - oy]           # (the crop's pixels -> the picture's)
    sh = sh / (S / 1024.0)
    # (refined on the picture itself: the close-up's outline nudged and scaled to sit on the weapon's, so its spikes meet the
    # first model's - seen in a render, off by a few pixels it left ghost spikes beside the new ones)
    sel = mask[y0:y1, x0:x1].astype(np.float32)
    sel_out = 1 - sel
    def score(P):
        u = np.clip(P[:, 0].astype(int) - x0, 0, x1 - x0 - 1); v = np.clip(P[:, 1].astype(int) - y0, 0, y1 - y0 - 1)
        return sel[v, u].mean()
    cx, cy = Ph.mean(0)
    best, bp = -1, (1, 1, 0, 0)
    for sx in np.linspace(0.94, 1.06, 7):
        for sy in np.linspace(0.94, 1.06, 7):
            for ox_ in range(-10, 11, 2):
                for oy_ in range(-10, 11, 2):
                    P = (Ph - [cx, cy]) * [sx, sy] + [cx + ox_, cy + oy_]
                    sc = score(P)
                    if sc > best: best, bp = sc, (sx, sy, ox_, oy_)
    sx, sy, ox_, oy_ = bp
    Ph = (Ph - [cx, cy]) * [sx, sy] + [cx + ox_, cy + oy_]
    print('close-up placed on the picture:', bp, 'inside', round(float(best), 3))
    # picture -> the first model's units (an affine, fitted on its own vertices), and depth scaled the same
    A, *_ = np.linalg.lstsq(np.c_[Po, np.ones(len(Po))], Vo[:, :2], rcond=None)
    unit = np.sqrt(abs(np.linalg.det(A[:2])))            # (model units per pixel)
    XYh = np.c_[Ph, np.ones(len(Ph))] @ A
    Zh = (Vh[:, 2] - Vh[:, 2].mean())
    # (its depth matched to the first model's head: seen from the side the close-up came out twice as thick and ragged)
    inhead = (Po[:, 0] >= 600) & (Po[:, 1] <= 470) & (Po[:, 1] >= y0)
    zo = np.percentile(np.abs(Vo[inhead, 2] - Vo[:, 2].mean()), 95)
    Zh = Zh / (np.percentile(np.abs(Zh), 95) + 1e-9) * zo + Vo[:, 2].mean()
    Vh2 = np.c_[XYh, Zh]
    # the head region in the picture: right of the blade's root, above the handle's middle
    # (the blade: left of its root and above the collar's spikes - kept from the first model; everything else in the close-up's
    # box from the close-up, overlapping a few pixels)
    def blade(c, grow):
        return (c[:, 0] < 600 + grow) & (c[:, 1] < 255 + grow)
    YR = 470
    co = Po[Fo].mean(1); ch = Ph[Fh].mean(1)
    inbox_o = (co[:, 0] >= x0) & (co[:, 1] >= y0) & (co[:, 1] <= YR - 6)
    keep_o = ~(inbox_o & ~blade(co, 6))
    keep_h = ~blade(ch, -6) & (ch[:, 1] <= YR + 6)
    Fo2 = Fo[keep_o]; Fh2 = Fh[keep_h] + len(Vo)
    V = np.r_[Vo, Vh2]; F = np.r_[Fo2, Fh2]
    used = np.unique(F); remap = -np.ones(len(V), int); remap[used] = np.arange(len(used))
    V = V[used]; F = remap[F]
    N = vnormals(V, F)
    UV = np.zeros((len(V), 2))
    print(f'merged: first {keep_o.sum()} of {len(Fo)} triangles, close-up {keep_h.sum()} of {len(Fh)}; {len(V)} vertices')
    return V, N, UV, F


if __name__ == '__main__':
    old, head, pic, box = sys.argv[1:5]
    V, N, UV, F = merge(old, head, pic, [int(x) for x in box.split(',')])
    meshes, mats = glb2kit.load(old)
    nm, _, _, _, _, mi = meshes[0]
    _load = glb2kit.load
    glb2kit.load = lambda p: ([(nm, V, N, UV, F, mi)], mats) if str(p) == old else _load(p)
    import hyweapons
    hyweapons.build('sickle', old, pic, posed=False)
    hyweapons.build('sickle', old, pic)
    # the game holds classweap/sickle.nif (src/Classes.cpp OurLook), not ref/ - keep it the same model
    import shutil
    M = hyweapons.ROOT / 'assets' / 'fx' / 'Meshes' / 'CurseOfAlduin'
    shutil.copyfile(M / 'ref' / 'sickle.nif', M / 'classweap' / 'sickle.nif')
