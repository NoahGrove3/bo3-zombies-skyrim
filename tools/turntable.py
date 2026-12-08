"""(Dec 8, Noah's pick: "Turntable first") a kitbashed weapon (tools/kitbash.py's .npz) drawn from any side with its own Skyrim
textures, smooth shading, a highlight and its tint/glow: stills and the spinning clip he approves before anything goes in game.

    python3 tools/turntable.py <model.npz> <out.png> [yaw degrees] [size]
"""
import sys, pathlib
import numpy as np
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
VAN = ROOT / 'build' / 'vanilla'
_T = {}


def tex(rel):
    p = pathlib.Path(str(rel)) if str(rel).startswith('/') else VAN / str(rel).lower().replace('\\', '/')
    if p not in _T: _T[p] = np.asarray(Image.open(p).convert('RGB'), np.float32) / 255
    return _T[p]


def load(npz):
    d = np.load(npz, allow_pickle=False)
    return [dict(V=d[f'V{i}'], N=d[f'N{i}'], UV=d[f'UV{i}'], F=d[f'F{i}'], tex=d[f'tex{i}'], tint=d[f'tint{i}'], glow=float(d[f'glow{i}'])) for i in range(int(d['n']))]


def draw(parts, yaw=0.0, size=900, box=None, bg=(0.13, 0.13, 0.14), pitch=0.0):
    c, s = np.cos(yaw), np.sin(yaw); R = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    cp, sp = np.cos(pitch), np.sin(pitch); R = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]]) @ R
    if box is None:
        A = np.concatenate([p['V'][np.unique(p['F'])] for p in parts]); r = np.linalg.norm(A[:, [0, 2]], axis=1).max()
        box = (-r, A[:, 1].min(), r, A[:, 1].max())
    x0, y0, x1, y1 = box; k = (size - 40) / max(x1 - x0, y1 - y0)
    ox = (size - (x1 - x0) * k) / 2; oy = (size - (y1 - y0) * k) / 2
    img = np.tile(np.array(bg, np.float32), (size, size, 1)); zb = np.full((size, size), -1e9, np.float32)
    Ld = np.array([0.35, 0.55, 0.75]); Ld /= np.linalg.norm(Ld); Hv = Ld + [0, 0, 1]; Hv /= np.linalg.norm(Hv)
    for p in parts:
        P = p['V'] @ R.T; Nn = p['N'] @ R.T; T = tex(p['tex'][0]); th, tw = T.shape[:2]
        X = (P[:, 0] - x0) * k + ox; Y = size - ((P[:, 1] - y0) * k + oy); Z = P[:, 2]
        for a, b, cc in p['F']:
            xs = X[[a, b, cc]]; ys = Y[[a, b, cc]]
            xa, xb = int(max(0, np.floor(xs.min()))), int(min(size - 1, np.ceil(xs.max())))
            ya, yb = int(max(0, np.floor(ys.min()))), int(min(size - 1, np.ceil(ys.max())))
            if xb < xa or yb < ya: continue
            d = (ys[1] - ys[2]) * (xs[0] - xs[2]) + (xs[2] - xs[1]) * (ys[0] - ys[2])
            if abs(d) < 1e-9: continue
            gx, gy = np.meshgrid(np.arange(xa, xb + 1) + 0.5, np.arange(ya, yb + 1) + 0.5)
            w0 = ((ys[1] - ys[2]) * (gx - xs[2]) + (xs[2] - xs[1]) * (gy - ys[2])) / d
            w1 = ((ys[2] - ys[0]) * (gx - xs[2]) + (xs[0] - xs[2]) * (gy - ys[2])) / d
            w2 = 1 - w0 - w1
            z = w0 * Z[a] + w1 * Z[b] + w2 * Z[cc]
            m = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4) & (z > zb[ya:yb + 1, xa:xb + 1])
            if not m.any(): continue
            n = w0[..., None] * Nn[a] + w1[..., None] * Nn[b] + w2[..., None] * Nn[cc]
            n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-6)
            n = np.where(n[..., 2:3] < 0, -n, n)                      # (two-sided)
            uv = w0[..., None] * p['UV'][a] + w1[..., None] * p['UV'][b] + w2[..., None] * p['UV'][cc]
            col = T[(uv[..., 1] % 1 * th).astype(int) % th, (uv[..., 0] % 1 * tw).astype(int) % tw] * p['tint']
            dif = 0.28 + 0.85 * np.clip(n @ Ld, 0, 1)[..., None]
            spec = (np.clip(n @ Hv, 0, 1) ** 40)[..., None] * 0.45 * (0.4 + col.mean(-1, keepdims=True) * 1.2)
            rim = ((1 - n[..., 2:3]) ** 3) * 0.10
            out = col * dif * 1.45 + spec + rim + col * p['glow'] * 2.2
            sub = img[ya:yb + 1, xa:xb + 1]; sub[m] = out[m]; zb[ya:yb + 1, xa:xb + 1][m] = z[m]
    return (np.clip(img, 0, 1) ** (1 / 1.15) * 255).astype(np.uint8)


def spin(npz, out, ref=None, frames=36, size=720):
    """the spinning clip: the reference picture on the left (if given), the model turning on the right"""
    import subprocess
    parts = load(npz)
    left = None
    if ref:
        r = Image.open(ref).convert('RGB'); r.thumbnail((size, size)); left = Image.new('RGB', (size, size), (33, 33, 36)); left.paste(r, ((size - r.width) // 2, (size - r.height) // 2))
    w = size * (2 if left else 1)
    ff = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{w}x{size}', '-r', '12', '-i', '-', '-c:v', 'libx264',
                           '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(out) + '.tmp.mp4'], stdin=subprocess.PIPE)
    for i in range(frames):
        fr = Image.fromarray(draw(parts, 2 * np.pi * i / frames, size))
        if left: im = Image.new('RGB', (w, size)); im.paste(left, (0, 0)); im.paste(fr, (size, 0)); fr = im
        ff.stdin.write(fr.tobytes())
    ff.stdin.close(); ff.wait()
    pathlib.Path(str(out) + '.tmp.mp4').rename(out)


if __name__ == '__main__':
    if sys.argv[1] == 'spin': spin(sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else None); sys.exit()
    parts = load(sys.argv[1])
    yaw = float(sys.argv[3]) if len(sys.argv) > 3 else 0.0
    size = int(sys.argv[4]) if len(sys.argv) > 4 else 900
    Image.fromarray(draw(parts, np.radians(yaw), size)).save(sys.argv[2])
