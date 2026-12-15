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
            m = DepthAnythingV2(encoder='vitl', features=256, out_channels=[256, 512, 1024, 1024])
            m.load_state_dict(torch.load(ck, map_location='cpu', weights_only=True)); m.eval()
            _model = ('da2', m, None)
        else:
            sys.path.insert(0, MIDAS)
            from midas.model_loader import load_model
            m, tf, _, _ = load_model(torch.device('cpu'), os.path.join(MIDAS, 'weights/dpt_beit_large_512.pt'), 'dpt_beit_large_512', False, None, False)
            _model = ('midas', m, tf)
    return _model


def depth(rgb, tile=1024):
    import cv2, torch
    kind, m, tf = _load()
    key = kind + '_' + hashlib.sha1(rgb.tobytes()).hexdigest()[:16] + f'_{tile}'
    cache = os.path.join(ROOT, 'build', 'depth', key + '.npy')
    if os.path.exists(cache): return np.load(cache)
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
