"""(Noah, Dec 15, his pick "Depth from picture": "all of the models need the 3D depth and details too", then "Enhance all of my 3D models
to look identical to their reference") the depth of every carving, skull and rune read off his own picture by a depth-estimating network,
so tools/outlineweapon.py raises them in the model itself, not only paints them. Depth Anything V2 (his download of its code; its
weights checkpoints/depth_anything_v2_vitl.pth when present) else MiDaS v3.1 DPT-BEiT-L 512 (isl-org/MiDaS's GitHub release).
Relative depth: near is high. Cached per picture in build/depth/<hash>.npy.

    depth(rgb uint8 HxWx3) -> float32 HxW in 0..1 (1 nearest)"""
import hashlib, os, sys
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MIDAS = os.environ.get('COA_MIDAS', '/tmp/claude-0/MiDaS')
DA2 = os.environ.get('COA_DA2', '/tmp/claude-0/Depth-Anything-V2-main')
_model = None


def _load():
    global _model
    if _model is None:
        import torch
        torch.set_num_threads(os.cpu_count() or 2)
        ck = os.path.join(DA2, 'checkpoints', 'depth_anything_v2_vitl.pth')
        if os.path.exists(ck):
            sys.path.insert(0, DA2)
            from depth_anything_v2.dpt import DepthAnythingV2
            torch.set_default_dtype(torch.float16); m = DepthAnythingV2(encoder='vitl', features=256, out_channels=[256, 512, 1024, 1024]); torch.set_default_dtype(torch.float32)
            m.load_state_dict(torch.load(ck, map_location='cpu', weights_only=True, mmap=True), assign=True); m.float(); m.eval()   # (kept as half floats on disk, never held twice)
            _model = ('da2', m, None)
        elif os.path.exists(os.path.join(DA2, 'checkpoints', 'depth_anything_v2_vits.pth')):
            # (Dec 18: the large weights gone with the workspace's clean-up - the small Depth Anything V2 for new pictures; every older
            # picture's depth stays the large model's, read from the cache)
            sys.path.insert(0, DA2)
            from depth_anything_v2.dpt import DepthAnythingV2
            m = DepthAnythingV2(encoder='vits', features=64, out_channels=[48, 96, 192, 384])
            m.load_state_dict(torch.load(os.path.join(DA2, 'checkpoints', 'depth_anything_v2_vits.pth'), map_location='cpu', weights_only=True)); m.eval()
            _model = ('da2', m, None)
        else:
            sys.path.insert(0, MIDAS)
            from midas.model_loader import load_model
            m, tf, _, _ = load_model(torch.device('cpu'), os.path.join(MIDAS, 'weights/dpt_beit_large_512.pt'), 'dpt_beit_large_512', False, None, False)
            _model = ('midas', m, tf)
    return _model


def depth(rgb, tile=1024):
    import cv2
    # (Dec 18: a cached tile is read before the network is loaded - the cache holds every picture's tiles already)
    h_ = hashlib.sha1(rgb.tobytes()).hexdigest()[:16] + f'_{tile}'
    for k_ in ('da2', 'midas'):
        c_ = os.path.join(ROOT, 'build', 'depth', k_ + '_' + h_ + '.npy')
        if os.path.exists(c_): return np.load(c_)
    import torch
    kind, m, tf = _load()
    key = kind + '_' + h_
    cache = os.path.join(ROOT, 'build', 'depth', key + '.npy')
    H, W = rgb.shape[:2]
    s = tile / max(H, W)
    w_, h_ = max(28, int(round(W * s / 28)) * 28), max(28, int(round(H * s / 28)) * 28)
    if kind == 'da2':
        d = m.infer_image(cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR), max(w_, h_))
    else:
        w_, h_ = max(32, int(round(W * s / 32)) * 32), max(32, int(round(H * s / 32)) * 32)
        small = cv2.resize(rgb, (w_, h_), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
        with torch.no_grad():
            d = m.forward(torch.from_numpy(tf({'image': small})['image']).unsqueeze(0)).squeeze().numpy()
    d = cv2.resize(d.astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC)
    d = (d - np.percentile(d, 1)) / max(1e-6, np.percentile(d, 99) - np.percentile(d, 1))
    d = np.clip(d, 0, 1).astype(np.float32)
    os.makedirs(os.path.dirname(cache), exist_ok=True); np.save(cache, d)
    return d


if __name__ == '__main__':
    import cv2, time
    im = cv2.cvtColor(cv2.imread(sys.argv[1]), cv2.COLOR_BGR2RGB)
    t = time.time(); d = depth(im); print(_model[0], 'depth', d.shape, round(time.time() - t, 1), 's')
    cv2.imwrite(sys.argv[2], (d * 255).astype(np.uint8))


def detail(rgb, mask=None, tile=560, overlap=160, sigma=18.0):
    """(Dec 15: a whole picture's depth is only "the weapon stands before the wall") the fine depth of the carvings: the picture in
    overlapping tiles, each tile's own depth, its slow rise taken away (high-pass at sigma pixels) and the tiles feathered together.
    Returns float32 HxW, about -1..1 (raised positive)."""
    import cv2
    H, W = rgb.shape[:2]
    acc = np.zeros((H, W), np.float32); wsum = np.zeros((H, W), np.float32)
    step = tile - overlap
    ys = list(range(0, max(1, H - tile), step)) + [max(0, H - tile)]
    xs = list(range(0, max(1, W - tile), step)) + [max(0, W - tile)]
    ramp = np.minimum(np.linspace(0, 1, tile) * tile / overlap, 1)
    feather = np.minimum.outer(np.minimum(ramp, ramp[::-1]), np.minimum(ramp, ramp[::-1])).astype(np.float32) + 1e-3
    for y in sorted(set(ys)):
        for x in sorted(set(xs)):
            t = rgb[y:y + tile, x:x + tile]
            if mask is not None and mask[y:y + tile, x:x + tile].mean() < 0.01: continue
            d = depth(t, tile)
            hp = d - cv2.GaussianBlur(d, (0, 0), sigma)
            f = feather[:t.shape[0], :t.shape[1]]
            acc[y:y + t.shape[0], x:x + t.shape[1]] += hp * f
            wsum[y:y + t.shape[0], x:x + t.shape[1]] += f
    out = acc / np.maximum(wsum, 1e-3)
    if mask is not None: out *= (mask > 0)
    s = np.percentile(np.abs(out[mask > 0] if mask is not None else out), 98) or 1.0
    return np.clip(out / s, -1, 1).astype(np.float32)
