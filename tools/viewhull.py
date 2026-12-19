"""(Dec 19) The main story egg's pieces (Helgen's bell, the symbol dial, the cursed skull) built from his ElevenLabs sheets of views
(references/mainegg/<name>.png: front, back, side, top on plain grey) - his Dec 18 rule "make the 11labs generations front, back, and
sides": the solid is carved where the views agree (a visual hull: a voxel is kept only if every view's outline covers it), smoothed,
then textured by baking - each point of the surface takes its colour from the views that face it, blended by how squarely they see it
(so no one view smears round the sides).

Axes: X right, Y toward the viewer of the front view, Z up. In each view (u right, v down):
  front u = X, v = -Z; back u = -X, v = -Z; side u = -Y, v = -Z (the face to the left, as his sheets draw it); top u = X, v = Y.
Stage 1 (this file, numpy): masks, the carve, marching cubes -> build/mainegg/<name>_hull.obj + views.json.
Stage 2 (tools/viewbake.py, Blender): decimate, UV, bake the colour from the 4x-upscaled sheet."""
import json, math, pathlib, sys
import numpy as np
import cv2
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
REF = ROOT / 'references' / 'mainegg'
OUT = ROOT / 'build' / 'mainegg'

# the order of views left to right on each sheet, and the size in game units of the front view's height
SHEETS = {
    'symbol_dial':  dict(views=['front', 'back', 'side'], height=110.0, round=0.0),
    'cursed_skull': dict(views=['front', 'back', 'side', 'top'], height=14.0, round=1.0, hollow=0.11),
    'helgen_bell':  dict(views=['front', 'back', 'side', 'top'], height=120.0, round=0.74, mouth=0.6),
}
# round: the lower fraction of the height whose slices are rounded - each slice the ellipse inside the front's and the side's spans
# at that height (a bare visual hull of three views squares off a dome); the bell's yoke above stays a block


def views_of(name):
    im = np.asarray(Image.open(REF / f'{name}.png').convert('RGB')).astype(np.float32)
    bg = np.median(np.concatenate([im[:10].reshape(-1, 3), im[-10:].reshape(-1, 3)]), 0)
    d = cv2.GaussianBlur(np.linalg.norm(im - bg, axis=2), (0, 0), 1.0)
    m = (d > 14).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
    k, lab, st, _ = cv2.connectedComponentsWithStats(m)
    comps = sorted([(st[i][0], i) for i in range(1, k) if st[i][4] > 3000])
    out = {}
    for vname, (_, i) in zip(SHEETS[name]['views'], comps):
        x, y, w, h = st[i][:4]
        mm = (lab == i).astype(np.uint8)
        # fill holes (the bell's gap between yoke and crown stays: only enclosed holes are filled)
        ff = mm.copy(); cv2.floodFill(ff, None, (0, 0), 2); mm = ((mm == 1) | (ff == 0)).astype(np.uint8)
        out[vname] = dict(box=[int(x), int(y), int(w), int(h)], mask=mm[y:y + h, x:x + w])
    return out


def carve(name, res=1.0):
    V = views_of(name)
    f = V['front']; fx, fy, fw, fh = f['box']
    # the grid in front-view pixels: X across fw, Z up fh, Y across the side view scaled to the front's height
    s = V['side']; sk = fh / s['box'][3]
    dy = s['box'][2] * sk
    nx, nz, ny = int(fw / res), int(fh / res), int(dy / res)
    def rs(mask, w, h):
        return cv2.resize(mask.astype(np.float32), (w, h), interpolation=cv2.INTER_AREA) > 0.5
    F = rs(f['mask'], nx, nz)                                   # [z down, x]
    occ = F[:, None, :].copy()
    if 'back' in V:
        B = rs(V['back']['mask'], nx, nz)[:, ::-1]               # back u = -X
        occ = occ & B[:, None, :]
    S = rs(s['mask'], ny, nz)[:, ::-1]                          # side u = -Y: flip so the index runs -Y..+Y... (index 0 = -Y)
    occ = occ & S[:, :, None]
    if 'top' in V:
        t = V['top']; tk = fw / t['box'][2]
        T = rs(t['mask'], nx, int(round(t['box'][3] * tk / res)))   # [y (front at the bottom = +Y), x]
        # centre the top view's Y on the side view's
        Ty = np.zeros((ny, nx), bool)
        o = (ny - T.shape[0]) // 2
        a0, a1 = max(0, o), min(ny, o + T.shape[0])
        Ty[a0:a1] = T[a0 - o:a1 - o]
        occ = occ & Ty[None, :, :]
    # occ[z down, y (-Y..+Y), x]
    rf = SHEETS[name].get('round', 0.0)
    if rf > 0:
        yy = np.arange(ny)[:, None] + 0.5; xx = np.arange(nx)[None, :] + 0.5
        for z in range(int(nz * (1 - rf)), nz):
            fx_ = np.nonzero(F[z])[0]; sy_ = np.nonzero(S[z])[0]
            if len(fx_) < 2 or len(sy_) < 2: continue
            cx, ax = (fx_[0] + fx_[-1] + 1) / 2, (fx_[-1] + 1 - fx_[0]) / 2
            cy, ay = (sy_[0] + sy_[-1] + 1) / 2, (sy_[-1] + 1 - sy_[0]) / 2
            occ[z] &= (((xx - cx) / ax) ** 2 + ((yy - cy) / ay) ** 2 <= 1.0)
    # mouth: a bell's open mouth - from its lip (the widest row) up this fraction of the bell, hollow to 0.86 of its round, the clapper's
    # rod and ball kept
    mo = SHEETS[name].get('mouth', 0.0)
    if mo > 0:
        widths = F.sum(1); top = int(nz * (1 - rf))
        lip = top + int(np.argmax(widths[top:]))
        bell_h = lip - top; z0 = lip - int(bell_h * mo)
        cxw = (np.nonzero(F[lip])[0][0] + np.nonzero(F[lip])[0][-1] + 1) / 2
        rod = max(2, nx // 40)
        yy = np.arange(ny)[:, None] + 0.5; xx = np.arange(nx)[None, :] + 0.5
        for z in range(z0, lip + 1):
            fx_ = np.nonzero(F[z])[0]; sy_ = np.nonzero(S[z])[0]
            if len(fx_) < 2 or len(sy_) < 2: continue
            cx, ax = (fx_[0] + fx_[-1] + 1) / 2, (fx_[-1] + 1 - fx_[0]) / 2 * 0.86
            cy, ay = (sy_[0] + sy_[-1] + 1) / 2, (sy_[-1] + 1 - sy_[0]) / 2 * 0.86
            # (the hollow narrows to a dome at its top)
            t = (z - z0) / max(1, lip - z0); sh = math.sqrt(max(0.0, 1 - (1 - t) ** 2))
            inside = ((xx - cx) / (ax * sh + 1e-6)) ** 2 + ((yy - cy) / (ay * sh + 1e-6)) ** 2 < 1.0
            keep = (np.abs(xx - cxw) < rod) & (np.abs(yy - ny / 2) < rod)
            occ[z] &= ~(inside & ~keep)
    # hollow: the front's dark hollows (eye sockets, nose, the gaps in the teeth) cut in from the front, as deep as they are dark
    hv = SHEETS[name].get('hollow', 0.0)
    if hv > 0:
        im = np.asarray(Image.open(REF / f'{name}.png').convert('L')).astype(np.float32) / 255
        fx_, fy_, fw_, fh_ = f['box']
        lum = cv2.resize(im[fy_:fy_ + fh_, fx_:fx_ + fw_], (nx, nz), interpolation=cv2.INTER_AREA)
        inner = cv2.erode(F.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (nx // 5 | 1, nx // 5 | 1)))   # (never at the rim: its dark is shade)
        dark = np.clip((0.17 - cv2.GaussianBlur(lum, (0, 0), 2.0)) / 0.10, 0, 1) * inner
        dark = cv2.morphologyEx(dark, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        depth = (dark * hv * nz).astype(int)
        yi = np.arange(ny)[None, :, None]
        front = np.where(occ.any(1), ny - 1 - np.argmax(occ[:, ::-1, :], 1), -1)    # the frontmost (+Y) voxel per (z, x)
        occ &= ~((yi > (front - depth)[:, None, :]) & (depth[:, None, :] > 0))
    return V, occ.astype(np.uint8), dict(nx=nx, ny=ny, nz=nz, res=res, sk=sk)


def to_mesh(occ, smooth=2.2):
    from skimage.measure import marching_cubes
    from scipy.ndimage import gaussian_filter
    vol = gaussian_filter(np.pad(occ.astype(np.float32), 2), smooth)
    verts, faces, _, _ = marching_cubes(vol, 0.5)
    verts -= 2
    return verts, faces


def write_obj(path, verts, faces):
    with open(path, 'w') as fo:
        for v in verts: fo.write(f'v {v[0]:.4f} {v[1]:.4f} {v[2]:.4f}\n')
        for a, b, c in faces: fo.write(f'f {a + 1} {b + 1} {c + 1}\n')


def build(name, post=None):
    OUT.mkdir(parents=True, exist_ok=True)
    V, occ, g = carve(name)
    if post: occ = post(V, occ, g)
    verts, faces = to_mesh(occ)
    # voxel (z down, y, x) -> world X, Y, Z in game units, the base on z = 0, centred in X and Y
    k = SHEETS[name]['height'] / g['nz']
    X = -(verts[:, 2] - g['nx'] / 2) * k     # (the sheets' front view has -X on its right: a camera at +Y looking back)
    Y = (verts[:, 1] - g['ny'] / 2) * k
    Z = (g['nz'] - verts[:, 0]) * k
    P = np.stack([X, Y, Z], 1)
    # marching cubes winds faces for the (z, y, x) order: with the z flip the handedness flips twice -> keep, check below
    write_obj(OUT / f'{name}_hull.obj', P, faces)
    meta = dict(name=name, k=k, sheet=list(Image.open(REF / f'{name}.png').size), grid=g, views={vn: dict(box=v['box']) for vn, v in V.items()})
    (OUT / f'{name}_views.json').write_text(json.dumps(meta, indent=1))
    print(name, 'verts', len(P), 'faces', len(faces), 'size', P.min(0).round(1), P.max(0).round(1))
    return P, faces


if __name__ == '__main__':
    for n in (sys.argv[1:] or list(SHEETS)):
        build(n)
