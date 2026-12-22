"""the Doomcaller's black smoke: sixteen moments of one rolling billow, solved as a real volume (warped 3D noise, lit from above through its own
shadow) into the 4 x 4 sheet Skyrim's own smoke particles play (dlc2ashspawnparticleattach). RGB its shading, alpha its body.
    python3 tools/doomsmoke.py -> assets .../fx/doom_smoke.dds, build/doomsword/smoke_sheet.png"""
import pathlib, subprocess
import numpy as np, cv2
from scipy.ndimage import map_coordinates, gaussian_filter
from PIL import Image
ROOT = pathlib.Path(__file__).resolve().parent.parent; W = ROOT / 'build/doomsword'; rng = np.random.default_rng(616); M = 96; N, Nz = 256, 96


def vol(s, k=1.0):
    q = gaussian_filter(rng.standard_normal((M, M, M)).astype(np.float32), s, mode='wrap'); return q / q.std() * k


fbm = sum(vol(s, a) for s, a in ((6, .9), (3.0, .75), (1.5, .55), (.8, .34))); warp = [vol(9) for _ in range(3)]; sheet = np.zeros((2048, 2048, 4), np.uint8)
yy, xx, zz = np.meshgrid(np.linspace(-1, 1, N), np.linspace(-1, 1, N), np.linspace(-1, 1, Nz), indexing='ij'); yy, xx, zz = [a.astype(np.float32) for a in (yy, xx, zz)]
for f in range(16):
    t = f / 16; c = np.stack([yy * 26 + 40 + t * 22, xx * 26 + 40 + 5 * t, zz * 26 + 40 - 4 * t]); w = [map_coordinates(v, c * .5, order=1, mode='grid-wrap') for v in warp]
    n = map_coordinates(fbm, c + np.stack(w) * 9.0, order=1, mode='grid-wrap'); r = np.sqrt((xx * (1.18 - .1 * t)) ** 2 + (yy * 1.05) ** 2 + (zz * 1.1) ** 2)
    d = np.clip((.50 - r) * 1.5 + n * .55, 0, None) * np.clip((1 - r) / .28, 0, 1); d = np.clip(d, 0, 1.6)
    up = np.cumsum(d, 0) * (2 / N); side = np.cumsum(d, 2) * (2 / Nz); light = .10 + .90 * np.exp(-3.4 * (up * .75 + side * .55))                   # (light from above and in front)
    a = 1 - np.exp(-d * (2 / Nz) * 5.2); T = np.cumprod(np.concatenate([np.ones((N, N, 1), np.float32), 1 - a[:, :, :-1]], 2), 2); al = (T * a).sum(2); L = (T * a * light).sum(2) / np.maximum(al, 1e-3)
    L = np.where(al > .02, L, .3); q = np.dstack([L, al]).astype(np.float32); q = cv2.resize(q, (512, 512), interpolation=cv2.INTER_CUBIC); q[..., 0] += .5 * (q[..., 0] - cv2.GaussianBlur(q[..., 0], (0, 0), 3)); q = np.clip(q, 0, 1); q[..., 1] *= .97
    i, j = divmod(f, 4); sheet[i * 512:i * 512 + 512, j * 512:j * 512 + 512] = np.dstack([q[..., :1].repeat(3, 2), q[..., 1:]]) * 255
Image.fromarray(sheet, 'RGBA').save(W / 'smoke_sheet.png'); subprocess.run(['convert', W / 'smoke_sheet.png', '-define', 'dds:compression=dxt5', '-define', 'dds:mipmaps=7', ROOT / 'assets/fx/Textures/CurseOfAlduin/fx/doom_smoke.dds'], check=True)
s = sheet.astype(np.float32) / 255; cv2.imwrite(str(W / 'smoke_check.jpg'), cv2.resize(((s[..., :3] * .35 * s[..., 3:] + .6 * (1 - s[..., 3:])) * 255).astype(np.uint8), (1000, 1000), interpolation=cv2.INTER_AREA))
