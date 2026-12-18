"""(Noah, Dec 16, 14:20: the Gravebell's old Nov 29 model kept, its "Textures need sharpening") a sheet's fine detail brought up: the
colour map's fine scratches and grain sharpened (an unsharp mask at two sizes - the texel-fine detail and the hammer marks), the normal
map's fine slopes raised the same way; each sheet's own design and colour kept.

    python3 tools/sharpentex.py <texture stem> ...   (e.g. tablet/w_gravebell_bronze - its _d and _n beside it)"""
import pathlib, sys
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from photoreal import write_dds

TEX = pathlib.Path(__file__).resolve().parent.parent / 'assets' / 'fx' / 'Textures' / 'CurseOfAlduin'


def blur(a, s):
    import cv2   # (Dec 18: OpenCV's blur - the same filter, a 4096 sheet in seconds)
    return np.dstack([cv2.GaussianBlur(np.ascontiguousarray(a[..., c]), (0, 0), s) for c in range(a.shape[-1])])


def sharpen(stem):
    d = TEX / f'{stem}_d.dds'
    if d.exists():
        a = np.asarray(Image.open(d).convert('RGBA')).astype(np.float32) / 255
        rgb = a[..., :3]
        out = rgb + 1.1 * (rgb - blur(rgb, 1.2)) + 0.45 * (rgb - blur(rgb, 7.0))
        a[..., :3] = np.clip(out, 0, 1)
        write_dds(a, d, 'DXT5' if float(a[..., 3].min()) < 0.98 else 'DXT1')   # (a sheet with its own alpha keeps it)
        print(stem, '_d sharpened', a.shape[:2])
    n = TEX / f'{stem}_n.dds'
    if n.exists():
        a = np.asarray(Image.open(n).convert('RGBA')).astype(np.float32) / 255
        xy = a[..., :2] * 2 - 1
        xy = xy + 1.4 * (xy - blur(xy, 1.5))
        xy = np.clip(xy, -0.95, 0.95)
        z = np.sqrt(np.clip(1 - (xy ** 2).sum(-1), 0.02, 1))
        a[..., 0], a[..., 1], a[..., 2] = xy[..., 0] * 0.5 + 0.5, xy[..., 1] * 0.5 + 0.5, z * 0.5 + 0.5
        write_dds(a, n, 'DXT5')
        print(stem, '_n sharpened')


if __name__ == '__main__':
    for s in sys.argv[1:]: sharpen(s)
