"""A still of one of our from-scratch weapons, for the workshop's side-by-side with Noah's reference image (Dec 7: "I want the
weapon models to look like the ones in the images attached as close as possible") - made here, with no game and no GPU.

The weapon kit's mesh (tools/priestweapons.py's Mesh: groups of V, N, UV, F per material, built along Z, the head up) and its
materials (the same mats lines modelconv reads: diffuse / glow textures, emit colour and strength, spec, gloss) drawn by a small
painter's-order rasteriser: each triangle shaded from its texture at that spot, a key light, a rim light, specular from the
material's own spec and gloss, the glow map added and bloomed. Orthographic, the weapon laid on a diagonal the way most of the
references are drawn.

    render(M, mats, work, out_png, size=1100, turn=25, tilt=-38, bg=(10, 10, 14))
"""
import math, pathlib, re
import numpy as np
import cv2

_tex_cache = {}


def _tex(work, ref):
    """a material's texture (its path as the game reads it) -> the PNG the kit wrote beside it, as float RGB(A) 0..1"""
    if not ref: return None
    name = re.split(r'[\\/]', ref)[-1]
    for p in (pathlib.Path(work) / (name + '.png'), pathlib.Path(work) / (pathlib.Path(name).stem + '.png')):
        if p.exists():
            if p not in _tex_cache:
                im = cv2.imread(str(p), cv2.IMREAD_UNCHANGED)
                if im.ndim == 2: im = np.dstack([im] * 3)
                im = im[..., [2, 1, 0, 3]] if im.shape[2] == 4 else im[..., ::-1]
                small = cv2.resize(im, (512, 512), interpolation=cv2.INTER_AREA) if im.shape[0] > 512 else im
                _tex_cache[p] = small.astype(np.float32) / 255.0
            return _tex_cache[p]
    return None


def _mat(line):
    d = {}
    for kv in line.split():
        if '=' in kv:
            k, v = kv.split('=', 1); d[k] = v
    return d


def _sample(T, uv):
    h, w = T.shape[:2]
    x = (np.mod(uv[:, 0], 1.0) * (w - 1)).astype(int)
    y = (np.mod(uv[:, 1], 1.0) * (h - 1)).astype(int)
    return T[y, x]


def render(M, mats, work, out_png, size=1100, turn=25.0, tilt=-38.0, bg=(10, 10, 14), ss=2, frame=None, rimc=None, key=1.0):
    S = size * ss
    a, t = math.radians(turn), math.radians(tilt)
    Rz = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])   # turn about the weapon's length
    # view: x right, y up the screen, looking down -Y of the weapon's frame (so its Z, the length, is screen-up), then the
    # whole weapon tilted on the screen to a diagonal
    V2S = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)
    Rt = np.array([[math.cos(t), -math.sin(t), 0], [math.sin(t), math.cos(t), 0], [0, 0, 1]])
    R = Rt @ V2S @ Rz
    allV = np.vstack([np.asarray(g[2], float) for g in M.groups]) @ R.T
    lo, hi = allV.min(0), allV.max(0)
    span = max(hi[0] - lo[0], hi[1] - lo[1]) * 1.08
    c = (lo + hi) / 2
    if frame: c, span = np.asarray(frame[0], float), frame[1]
    sc = S / span
    L = np.array([-0.45, 0.7, 0.55]); L /= np.linalg.norm(L)       # key light, upper left, toward the viewer
    Rim = np.array([0.6, -0.3, -0.75]); Rim /= np.linalg.norm(Rim)
    H = L + np.array([0, 0, 1.0]); H /= np.linalg.norm(H)
    tris = []
    for gname, m, V, N, UV, F in M.groups:
        V = np.asarray(V, float) @ R.T; N = np.asarray(N, float) @ R.T; UV = np.asarray(UV, float); F = np.asarray(F, int)
        if not len(F): continue
        md = _mat(mats.get(m, ''))
        D = _tex(work, md.get('diffuse')); G = _tex(work, md.get('glow'))
        emit = np.array([float(x) for x in md.get('emit', '0,0,0').split(',')]) * float(md.get('emitmult', 1))
        spec = float(md.get('spec', 0.5)); gloss = float(md.get('gloss', 20))
        alpha = md.get('alpha', '0')
        P = V[F]                                                   # (n,3,3)
        n = N[F].mean(1); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
        uvc = UV[F].mean(1)
        def avg(T):   # (the triangle's colour: its corners' and middle's, averaged - thin lines in a texture don't speckle)
            return (_sample(T, uvc) * 2 + sum(_sample(T, (UV[F][:, k] * 0.6 + uvc * 0.4)) for k in range(3))) / 5
        base = avg(D)[:, :3] if D is not None else np.full((len(F), 3), 0.55)
        a_ = _sample(D, uvc)[:, 3] if (D is not None and D.shape[2] == 4 and alpha != '0') else np.ones(len(F))
        nn = n * np.where(n[:, 2:3] < 0, -1, 1)                    # (two-sided: face the viewer)
        dif = np.clip(nn @ L, 0, 1)[:, None]
        rim = np.clip(nn @ Rim, 0, 1)[:, None] ** 2
        sp = (np.clip(nn @ H, 0, 1) ** max(gloss, 1))[:, None] * spec * 0.55
        col = base * (0.16 + 0.95 * dif * key) + sp + (rim * 0.22 * base if rimc is None else rim * np.asarray(rimc, np.float32) * 0.9)
        glow = np.zeros_like(col)
        if G is not None:
            gs = avg(G)[:, :3]
            glow = gs * emit[None, :] * 0.55
        elif emit.any() and m.lower() not in ('iron', 'leather', 'wood', 'steel'):
            glow = base * emit[None, :] * 0.08
        col = col + glow
        z = P[:, :, 2].mean(1)
        xy = (P[:, :, :2] - c[:2]) * sc * [1, -1] + S / 2
        for i in range(len(F)):
            tris.append((z[i], xy[i], col[i], glow[i], a_[i]))
    tris.sort(key=lambda r: r[0])
    img = np.zeros((S, S, 3), np.float32); img[:] = np.array(bg, np.float32) / 255.0
    gl = np.zeros((S, S, 3), np.float32)
    # a soft vignette behind it, like the references' dark studio grounds
    yy, xx = np.mgrid[0:S, 0:S] / S - 0.5
    img *= (1.25 - 0.9 * (xx ** 2 + yy ** 2))[..., None]
    for z, xy, col, glow, al in tris:
        pts = np.round(xy * 16).astype(np.int32)
        if al < 0.15: continue
        if al < 0.98:
            mask = np.zeros((S, S), np.uint8); cv2.fillConvexPoly(mask, pts, 1, cv2.LINE_AA, 4)
            img[mask > 0] = img[mask > 0] * (1 - al) + np.clip(col, 0, 4) * al
        else:
            cv2.fillConvexPoly(img, pts, tuple(float(v) for v in np.clip(col, 0, 4)), cv2.LINE_AA, 4)
        if glow.any(): cv2.fillConvexPoly(gl, pts, tuple(float(v) for v in glow), cv2.LINE_AA, 4)
    bloom = cv2.GaussianBlur(gl, (0, 0), S / 90) * 1.6 + cv2.GaussianBlur(gl, (0, 0), S / 300) * 0.8
    img = img + bloom
    img = 1 - np.exp(-img * 1.35)                                   # (a soft filmic shoulder for the bright parts)
    out = np.clip(img ** (1 / 1.1) * 255, 0, 255).astype(np.uint8)
    out = cv2.resize(out, (size, size), interpolation=cv2.INTER_AREA)
    cv2.imwrite(str(out_png), out[..., ::-1])
    return out_png


def side_by_side(ref_path, model_png, out, label_l='Your reference', label_r='Our model', h=720):
    """the reference and our model, the same height, labelled - the picture he judges it by"""
    from PIL import Image, ImageDraw, ImageFont
    A = Image.open(ref_path).convert('RGB'); B = Image.open(model_png).convert('RGB')
    A = A.resize((int(A.width * h / A.height), h), Image.LANCZOS); B = B.resize((int(B.width * h / B.height), h), Image.LANCZOS)
    im = Image.new('RGB', (A.width + B.width + 24, h + 44), (18, 18, 22))
    im.paste(A, (0, 44)); im.paste(B, (A.width + 24, 44))
    try: f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 22)
    except Exception: f = ImageFont.load_default()
    d = ImageDraw.Draw(im); d.text((10, 10), label_l, fill=(230, 210, 160), font=f); d.text((A.width + 34, 10), label_r, fill=(230, 210, 160), font=f)
    im.save(out, quality=90)
    return out
