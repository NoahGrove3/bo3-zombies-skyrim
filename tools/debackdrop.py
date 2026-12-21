"""(Noah, Dec 20: the Giant's Toe Club, Voice of the Mountain and Whisper Edge "textures look terrible") a picture-built weapon's colour
sheet still carries his picture's grey backdrop round the weapon - the smeared grey streaks the side walls and bevels sample where they
run past the outline. Those backdrop texels are found (grey, smooth, joined to the sheet's edge) and filled from the weapon's own
neighbouring colour (OpenCV's inpaint at a quarter size, its fine grain laid back on from the nearest weapon texels), so a side or an edge
that reaches past the outline shows the weapon's material, never the backdrop. The weapon's own texels are untouched.

    python3 tools/debackdrop.py <texture stem> ... [--preview]   (e.g. tablet/giantclub)"""
import pathlib, sys
import numpy as np
import cv2
from PIL import Image
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from photoreal import write_dds

TEX = pathlib.Path(__file__).resolve().parent.parent / 'assets' / 'fx' / 'Textures' / 'CurseOfAlduin'


def backdrop_mask(rgb):
    """grey, smooth, and joined to the sheet's edge"""
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
    sat = hsv[..., 1].astype(np.float32)
    g = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY).astype(np.float32)
    small = cv2.resize(g, (g.shape[1] // 4, g.shape[0] // 4), interpolation=cv2.INTER_AREA)
    mu = cv2.blur(small, (5, 5)); var = cv2.blur(small * small, (5, 5)) - mu * mu
    sd = cv2.resize(np.sqrt(np.clip(var, 0, None)), (g.shape[1], g.shape[0]), interpolation=cv2.INTER_LINEAR)
    cand = ((sat < 34) & (sd < 7.0)).astype(np.uint8)
    cand = cv2.morphologyEx(cand, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    n, lab = cv2.connectedComponents(cand, connectivity=4)
    edge = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    m = np.isin(lab, list(edge)).astype(np.uint8)
    return cv2.dilate(m, np.ones((7, 7), np.uint8))


def fill(stem, preview=False):
    d = TEX / f'{stem}_d.dds'
    a = np.asarray(Image.open(d).convert('RGBA'))
    rgb = np.ascontiguousarray(a[..., :3])
    m = backdrop_mask(rgb)
    frac = float(m.mean())
    H, W = m.shape
    q = (W // 4, H // 4)
    sm = cv2.resize(rgb, q, interpolation=cv2.INTER_AREA)
    mm = (cv2.resize(m, q, interpolation=cv2.INTER_NEAREST) > 0).astype(np.uint8)
    filled = cv2.inpaint(sm, mm, 9, cv2.INPAINT_TELEA)
    up = cv2.resize(filled, (W, H), interpolation=cv2.INTER_CUBIC).astype(np.float32)
    # the weapon's own grain over the fill: the high frequencies of the nearest weapon texels (a tiled copy pulled in by distance)
    keep = (1 - m).astype(np.uint8)
    _, lab = cv2.distanceTransformWithLabels(m, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.nonzero(keep == 1)
    hi = rgb.astype(np.float32) - cv2.GaussianBlur(rgb.astype(np.float32), (0, 0), 3.0)
    idx = np.zeros(int(lab.max()) + 1, np.int64)
    lk = lab[ys, xs]
    idx[lk] = ys * W + xs
    src = idx[lab]
    grain = hi.reshape(-1, 3)[src.ravel()].reshape(H, W, 3)
    up = np.clip(up + 0.8 * grain, 0, 255)
    soft = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 2.0)[..., None]
    out = rgb.astype(np.float32) * (1 - soft) + up * soft
    res = a.astype(np.float32).copy(); res[..., :3] = out
    if preview:
        Image.fromarray(np.hstack([rgb, np.clip(out, 0, 255).astype(np.uint8)])).resize((W // 2, H // 4) if W > H else (W // 2, H // 4)).save(f'/tmp/debackdrop_{stem.replace("/", "_")}.jpg', quality=85)
        print(stem, f'{frac:.1%} backdrop (preview only)')
        return
    write_dds(res / 255, d, 'DXT5' if int(a[..., 3].min()) < 250 else 'DXT1')
    print(stem, f'{frac:.1%} of the sheet was backdrop - filled from the weapon', (W, H))


if __name__ == '__main__':
    pv = '--preview' in sys.argv
    for s in sys.argv[1:]:
        if not s.startswith('--'): fill(s, pv)
