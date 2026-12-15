"""(Noah, Dec 14: the four Tablet weapons he kept that weren't in the game - "Approve as is", Nov 29 abilities; their models from his
ElevenLabs pictures references/eleven/21, 25, 31, 36) each picture cut on its own outline (tools/refcut.py cut2: the plain grey and the
drawn steam left off), cropped to it, stood point-up and upscaled 4x (Real-ESRGAN x4plus) for tools/outlineweapon.py:
build/<key>/up4.png, references/<key>/outline.png (the outline at the crop's own size), and its width down its length.

    python3 tools/tabletnew.py"""
import sys, pathlib, cv2, numpy as np, torch
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from refcut import cut2
ROOT = pathlib.Path(__file__).resolve().parent.parent
# key: (picture, quarter turns to stand it point-up: np.rot90 k)
PICS = {'pistonlance': ('21', -1), 'whisperedge': ('25', 1), 'fallenstar': ('31', -1), 'fetish': ('36', -1),
        # (Dec 15: "I already got you the wand reference models" - his pictures #1-3, the drawn sparks and glow left off: they are the effect)
        'carianwand': ('01', -1), 'catalystwand': ('02', -1), 'wanderstarwand': ('03', -1)}


def up4(img):
    import spandrel
    m = spandrel.ModelLoader().load_from_file('/home/claude/models/RealESRGAN_x4plus.pth').model.eval()
    t = torch.from_numpy(img[..., ::-1].astype(np.float32) / 255.0).permute(2, 0, 1)[None]
    with torch.no_grad(): o = m(t)[0].permute(1, 2, 0).clamp(0, 1).numpy()
    return (o[..., ::-1] * 255).round().astype(np.uint8)


def plain(im, t=20):
    """(the Fallen Star's glassy crystal and dark handle, the Fetish's feathers: cut2 kept only part) anything off the plain grey"""
    f = im.astype(np.float32)
    bg = np.median(np.concatenate([f[:20].reshape(-1, 3), f[-20:].reshape(-1, 3)]), 0)
    m = (cv2.GaussianBlur(np.linalg.norm(f - bg, axis=2), (0, 0), 1.0) > t).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11)))
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    n_, lab, st, _ = cv2.connectedComponentsWithStats(m)
    return (lab == 1 + st[1:, 4].argmax()).astype(np.uint8)


def up4s(c, strip=300):   # (in strips: the whole picture at once ran out of memory)
    parts = []
    for a in range(0, c.shape[0], strip):
        b = min(c.shape[0], a + strip); a0, b0 = max(0, a - 8), min(c.shape[0], b + 8)
        parts.append(up4(c[a0:b0])[(a - a0) * 4:(a - a0) * 4 + (b - a) * 4])
    return np.concatenate(parts, 0)


ONLY = sys.argv[1:]
for key, (n, k) in PICS.items():
    if ONLY and key not in ONLY: continue
    im = cv2.imread(str(ROOT / 'references' / 'eleven' / f'{n}.png'))
    m = plain(im, 22 if key == 'catalystwand' else 20) if key in ('fallenstar', 'fetish', 'catalystwand') else cut2(im)   # (the Catalyst's dark wood too)
    ys, xs = np.where(m)
    pad = 10
    y0, y1, x0, x1 = max(0, ys.min() - pad), min(im.shape[0], ys.max() + pad + 1), max(0, xs.min() - pad), min(im.shape[1], xs.max() + pad + 1)
    c, mc = np.rot90(im[y0:y1, x0:x1], k).copy(), np.rot90(m[y0:y1, x0:x1], k).copy()
    (ROOT / 'build' / key).mkdir(parents=True, exist_ok=True); (ROOT / 'references' / key).mkdir(parents=True, exist_ok=True)
    if key == 'pistonlance': mc[375:445, 141:] = 0   # (the drawn steam puff off its right valve: the effect, not the model)
    # (Noah, Dec 15: "make sure for the models that have hanging things from the model aren't on the in game model") the Fetish's bone charms
    # hanging below its head on twine (left of the shaft once stood up) left off
    if key == 'fetish': mc[550:735, :186] = 0
    cv2.imwrite(str(ROOT / 'references' / key / 'outline.png'), mc * 255)
    cv2.imwrite(str(ROOT / 'build' / key / 'up4.png'), up4s(c))
    wd = mc.sum(1)
    print(key, 'crop', c.shape[1], 'x', c.shape[0], 'width by row (every 10):', ' '.join(f'{r}:{wd[r]}' for r in range(0, len(wd), 10)))
