"""(Noah, Dec 15, 20:57: "the game model needs to look identical to the reference model") a weapon's outline cut straight from his
picture by its flat grey backdrop - every texel that is not the backdrop's colour is the weapon - in place of the cut-out tool's guess,
which ate the dark blade edges away (Whisper Edge) and kept the glow round a star. The backdrop's colour is read from the picture's own
border; the weapon is what differs from it (in colour or in darkness), holes filled, the largest piece kept, its rim smoothed.

    python3 tools/bgmask.py <key> [thr]        writes references/<key>/outline.png (the old one kept as outline_rembg.png)"""
import pathlib, sys
import numpy as np, cv2

ROOT = pathlib.Path(__file__).resolve().parent.parent


def cut(src, thr=26.0, glow_cut=False):
    im = cv2.imread(str(src)).astype(np.float32)
    H, W = im.shape[:2]
    bd = np.concatenate([im[:8].reshape(-1, 3), im[-8:].reshape(-1, 3), im[:, :8].reshape(-1, 3), im[:, -8:].reshape(-1, 3)])
    bg = np.median(bd, 0)
    # (the backdrop is a soft gradient: its colour followed row by row from the picture's two side borders)
    side = np.concatenate([im[:, :12], im[:, -12:]], 1)
    rowbg = cv2.GaussianBlur(np.median(side, 1).reshape(H, 1, 3), (1, 0), 25).reshape(H, 1, 3)
    d = np.abs(im - rowbg).max(-1)
    sat = im.max(-1) - im.min(-1)
    obj = (d > thr) | ((sat > 40) & (np.abs(im - rowbg).sum(-1) > thr * 1.5))
    if glow_cut:   # (a drawn glow round a gem or star is light, not the weapon: bright, warm and soft - kept off)
        pass
    obj = cv2.morphologyEx(obj.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    obj = cv2.morphologyEx(obj, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
    n, lab, st, _ = cv2.connectedComponentsWithStats(obj)
    obj = (lab == 1 + st[1:, cv2.CC_STAT_AREA].argmax()).astype(np.uint8)
    # holes filled: whatever backdrop is not joined to the picture's border (a blade running edge to edge splits the backdrop in two)
    n2, lab2 = cv2.connectedComponents((1 - obj).astype(np.uint8))
    edge = np.unique(np.r_[lab2[0], lab2[-1], lab2[:, 0], lab2[:, -1]])
    obj = (~np.isin(lab2, edge)).astype(np.uint8) | obj
    obj = (cv2.GaussianBlur(obj.astype(np.float32), (0, 0), 2.0) > 0.5).astype(np.uint8)
    return obj


if __name__ == '__main__':
    key = sys.argv[1]; thr = float(sys.argv[2]) if len(sys.argv) > 2 else 26.0
    src = ROOT / 'build' / key / 'up4.png'
    out = ROOT / 'references' / key / 'outline.png'
    old = cv2.imread(str(out), 0)
    m = cut(src, thr)
    m = cv2.resize(m.astype(np.float32), (old.shape[1], old.shape[0]), interpolation=cv2.INTER_AREA)
    keep = out.with_name('outline_rembg.png')
    if not keep.exists(): keep.write_bytes(out.read_bytes())
    m[:5] = 0; m[-5:] = 0; m[:, :5] = 0; m[:, -5:] = 0   # (a margin the model's build needs round the outline)
    cv2.imwrite(str(out), ((m > 0.5) * 255).astype(np.uint8))
    print(key, 'outline', out, old.shape, 'cover', round(float((m > 0.5).mean()), 3), 'was', round(float((old > 127).mean()), 3))
