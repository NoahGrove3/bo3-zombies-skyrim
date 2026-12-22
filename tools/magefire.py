"""the Battle-mage's fire: thirty-two moments of one billow of flame, solved as a real volume - thin burning sheets folded over a dark, sooty inside, each point as hot as it
would be (red, orange, gold, white) - into the 8 x 4 sheet Skyrim's own fire particles play (FXfireAnim04loop's grid). It rolls upward and comes round to where it began.
    python3 tools/magefire.py -> assets .../fx/mage_billow.dds, mage_flame.dds (the licking tile the solid tongues wear), mage_seam.dds; build/magefire/*.png"""
import pathlib, subprocess, sys
import numpy as np, cv2
from scipy.ndimage import map_coordinates, gaussian_filter
from PIL import Image
ROOT = pathlib.Path(__file__).resolve().parent.parent; W = ROOT / 'build/magefire'; W.mkdir(parents=True, exist_ok=True); FXT = ROOT / 'assets/fx/Textures/CurseOfAlduin/fx'
rng = np.random.default_rng(812); M = 96; N, Nz = 288, 80


def heat(t):
    """how a flame of that heat looks (0 cold .. 1 white)"""
    t = np.clip(t, 0, 1)[..., None]; k = np.array([0, .22, .45, .68, .86, 1.0]); C = np.array([[0, 0, 0], [.22, .018, .002], [.78, .13, .012], [1., .42, .06], [1., .78, .30], [1., .95, .74]])
    return np.concatenate([np.interp(t, k, C[:, i]) for i in range(3)], -1).astype(np.float32)
def save(a, name, mips=9):
    p = W / f'{name}.png'; Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(p); subprocess.run(['convert', p, '-define', f'dds:compression={"dxt5" if a.shape[2] == 4 else "dxt1"}', '-define', f'dds:mipmaps={mips}', FXT / f'{name}.dds'], check=True)


def billow():
    def vol(s, k=1.0): q = gaussian_filter(rng.standard_normal((M, M, M)).astype(np.float32), s, mode='wrap'); return q / q.std() * k
    big, fine = sum(vol(s, a) for s, a in ((8, 1.), (4.2, .62), (2.2, .40))), sum(vol(s, a) for s, a in ((2.0, .8), (1.1, .5), (.75, .3))); warp = [vol(9) for _ in range(3)]; C, R, S = 8, 4, 512; sheet = np.zeros((R * S, C * S, 4), np.float32)
    yy, xx, zz = [a.astype(np.float32) for a in np.meshgrid(np.linspace(-1, 1, N), np.linspace(-1, 1, N), np.linspace(-1, 1, Nz), indexing='ij')]; r = np.sqrt((xx * 1.10) ** 2 + (yy * 1.04) ** 2 + (zz * 1.06) ** 2); env = np.clip((1 - r) / .55, 0, 1)
    for f in range(C * R):
        t = f / (C * R); c = np.stack([yy * 24 + 40 + t * M, xx * 24 + 40, zz * 24 + 40]); w = np.stack([map_coordinates(v, np.stack([c[0] * 1.0, c[1], c[2]]), order=1, mode='grid-wrap') for v in warp]) * 7.
        n = map_coordinates(big, c + w, order=1, mode='grid-wrap'); m = map_coordinates(fine, c + w * 1.4, order=1, mode='grid-wrap')
        d = np.clip((.62 - r) * 2.1 + n * .55 + m * .10, 0, 1.4) * env; front = np.exp(-((n * .55 + m * .16 + (.62 - r) * 1.3 - .42) / .20) ** 2)         # (the burning sheets: where fuel meets air)
        T = np.clip(front * (.62 + .30 * np.clip(d, 0, 1)) + .30 * np.clip(d - .5, 0, 1) - .10 * np.clip(r - .5, 0, 1), 0, 1); a = 1 - np.exp(-(d * 3.0 + front * env * 5.) * (2 / Nz) * 1.6); a *= env ** .5
        V = np.cumprod(np.concatenate([np.ones((N, N, 1), np.float32), 1 - a[:, :, :-1]], 2), 2) * a; col = np.einsum('ijk,ijkc->ijc', V, heat(T) ** 1.0 * 1.55); al = V.sum(2)
        q = np.dstack([col, al]); q = cv2.resize(q, (S, S), interpolation=cv2.INTER_CUBIC); q[..., :3] += .7 * (q[..., :3] - cv2.GaussianBlur(q[..., :3], (0, 0), 2.6)); i, j = divmod(f, C); sheet[i * S:i * S + S, j * S:j * S + S] = np.clip(q, 0, 1)
    k = np.minimum(np.arange(S), np.arange(S)[::-1]) / 26.; k = np.clip(k, 0, 1); k = k[:, None] * k[None]; sheet *= np.tile(k, (R, C))[..., None]; save(sheet, 'mage_billow', 8)
    cv2.imwrite(str(W / 'check.jpg'), cv2.resize((sheet[..., 2::-1] * 255).astype(np.uint8), (1600, 800), interpolation=cv2.INTER_AREA))


def tiles():
    """flame along V, tiling both ways: tongues drawn out by their own rush, torn at their ends; and the seams of a cooling crust"""
    n = 1024; r = np.random.default_rng(5); fx, fy = np.meshgrid(np.fft.fftfreq(n) * n, np.fft.fftfreq(n) * n)
    def noise(p, sx=1., sy=1., lo=0): q = np.hypot(fx * sx, fy * sy); o = np.real(np.fft.ifft2(np.fft.fft2(r.random((n, n))) * (np.hypot(fx, fy) > lo) / np.maximum(q, 1) ** p)); return ((o - o.mean()) / o.std()).astype(np.float32)
    ys, xs = np.mgrid[0:n, 0:n].astype(np.float32); wx, wy = noise(2.2) * 26, noise(2.2) * 40; wp = lambda a: cv2.remap(np.tile(a, (3, 3)), xs + wx + n, ys + wy + n, cv2.INTER_LINEAR)
    a, b, c = wp(noise(1.7, 1, 3.6, 3)), wp(noise(1.35, 1, 5., 6)), noise(1.2, 1, 3., 6); sheet_ = np.exp(-((a * .8 + b * .28) / .42) ** 2); T = np.clip(.50 * sheet_ + .24 * np.clip(a + .4, 0, 2) + .10 * c + .12, 0, 1); T = np.clip((T - .12) * 1.12, 0, 1); save(heat(T), 'mage_flame', 10)
    p = r.random((70, 2)) * n; d = np.full((2, n, n), 1e9, np.float32); x2, y2 = xs + noise(1.9) * 13, ys + noise(1.9) * 13
    for q in p:
        for ox in (-n, 0, n):
            for oy in (-n, 0, n): e = np.hypot(x2 - q[0] - ox, y2 - q[1] - oy); d[1] = np.minimum(d[1], np.maximum(d[0], e)); d[0] = np.minimum(d[0], e)
    g = d[1] - d[0]; k = np.clip(.65 + .35 * noise(1.8), .15, 1.3); T = np.clip(1.05 * np.exp(-(g / 5.) ** 1.2) * k + .30 * np.exp(-g / 20) * k, 0, 1); save(heat(T), 'mage_seam', 10)
    cv2.imwrite(str(W / 'tiles.jpg'), np.hstack([cv2.imread(str(W / f'{q}.png')) for q in ('mage_flame', 'mage_seam')]))
if __name__ == '__main__': [dict(billow=billow, tiles=tiles)[a]() for a in sys.argv[1:] or ('tiles', 'billow')]
