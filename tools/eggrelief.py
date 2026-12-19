"""(Dec 17, round 2 of batch B - his pick "Real geometry + depth") a picture-built piece as one closed solid, never a slab with a side
wall: the front surface rises from the outline (where it is level with the back) to the piece's own thickness, and the back is its
mirror, so front and back meet at the outline with nothing between them - no black line, no blank band (his notes on round 1).

  the body's cross-section: 'round' (a log, a bone, a stone: at each point as thick as the outline is wide there, an ellipse squashed
  by kz) or 'plate' (a blade: thin, easing to a keen edge over `edge` texels);
  its detail: the depth his picture shows (Depth Anything V2, tools/depthmap.py) with its slow rise taken away - every carving, rib,
  knot and crack raised or sunk in the mesh itself - plus grooves (the runes, cracks) sunk where his original glowed;
  its texture: the clean picture at full detail on the front and, mirrored, on the back; past the outline the nearest texel of the
  piece itself, so the edge never samples the backdrop.

    build(name, img, mask, depth, glow, height, ...) -> OUT/<name>.obj + <name>_d/_n/_g.png (one material)"""
import math, pathlib, sys
import numpy as np
import cv2
from PIL import Image
from scipy import ndimage as nd
from scipy.spatial import Delaunay

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import trialsolids as TS

OUT = ROOT / 'build' / 'eggpieces'


def build(name, img, mask, depth, glow, height, texh=2048, cells=90, profile='round', kz=0.6, edge=40.0, thick=None, detail=0.06,
          groove=0.0, lean=0.0, back=1.0, spec=0.25, nstrength=1.0, pad=12, smooth=1.0, rim=0, unwrap=False):
    """img uint8 HxWx3, mask 0/1, depth 0..1 (or None), glow float HxWx3 (or None); height in game units (the picture's rows across the
    piece). kz: a round body's depth as a share of its half-width; thick: a plate's half-thickness in units; detail: the picture's depth
    relief, as a share of the piece's height; groove: runes/cracks sunk (units); lean: how much of the picture's broad depth (one end
    nearer than the other) is kept; back: the back's thickness as a share of the front's."""
    height = float(height)
    ys, xs = np.nonzero(mask)
    y0, y1, x0, x1 = max(0, ys.min() - pad), min(mask.shape[0], ys.max() + pad + 1), max(0, xs.min() - pad), min(mask.shape[1], xs.max() + pad + 1)
    crop = lambda a: a[y0:y1, x0:x1]
    img, mask = crop(img), crop(mask).astype(np.uint8)
    depth = crop(depth) if depth is not None else None
    glow = crop(glow) if glow is not None else None
    h0, w0 = mask.shape
    texw = int(round(texh * w0 / h0 / 4)) * 4
    R = lambda a, inter=cv2.INTER_CUBIC: cv2.resize(a, (texw, texh), interpolation=inter)
    big = R(img, cv2.INTER_LANCZOS4)
    mb = (cv2.GaussianBlur(R(mask.astype(np.float32), cv2.INTER_LINEAR), (0, 0), 1.5 * smooth) > 0.5).astype(np.uint8)
    n_, lab, st, _ = cv2.connectedComponentsWithStats(mb); mb = (lab == 1 + st[1:, 4].argmax()).astype(np.uint8)
    upt = height / texh                            # (game units per texel)
    # the texture: the piece's own texels carried out past its outline (the edge samples the piece, never the backdrop)
    # (Dec 18, round 3: "in between the faces ... there's a black strip") rim > 0: the picture's own dark outline (its last few texels,
    # shaded and blended with the backdrop) taken off too - the edge where front meets back is coloured from just inside it
    src = cv2.erode(mb, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * rim + 1, 2 * rim + 1))) if rim > 0 else mb
    idx = nd.distance_transform_edt(src == 0, return_distances=False, return_indices=True)
    if unwrap:
        # (Dec 18, round 3: the faces' meeting showed stretched streaks seen side-on) past the outline the piece's texels mirrored back
        # in - the edge's own detail continued, not one texel smeared - for the unwrapped UVs below to read
        yy_, xx_ = np.mgrid[0:texh, 0:texw]
        ry = np.clip(2 * idx[0] - yy_, 0, texh - 1); rx = np.clip(2 * idx[1] - xx_, 0, texw - 1)
        okr = src[ry, rx] > 0
        big = np.where((src == 0)[..., None], np.where(okr[..., None], big[ry, rx], big[idx[0], idx[1]]), big)
    else:
        big = big[idx[0], idx[1]]
    f = big.astype(np.float32) / 255
    big = (np.clip(f + 0.45 * (f - cv2.GaussianBlur(f, (0, 0), 1.4)), 0, 1) * 255).astype(np.uint8)   # (crisp after the upscale)
    g = np.zeros((texh, texw, 3), np.float32) if glow is None else R(glow.astype(np.float32), cv2.INTER_LINEAR)[idx[0], idx[1]]
    gl = g.max(-1)
    # the body's thickness
    dt = cv2.distanceTransform(mb, cv2.DIST_L2, 5)
    if profile == 'round':
        k = max(3, int(dt.max() * 1.2) | 1)
        Rl = nd.grey_dilation(dt, size=(k, k))
        Rl = cv2.GaussianBlur(Rl, (0, 0), k / 6)
        z = kz * np.sqrt(np.clip(2 * Rl * dt - dt * dt, 0, None)) * upt
    else:
        e = np.clip(dt / edge, 0, 1)
        z = (thick or 1.0) * (e * (2 - e))              # (eases from a keen edge to the plate's full thickness)
    z = z.astype(np.float32)
    # the picture's own depth: the carvings and ridges (high-passed), and a little of its broad lean
    if depth is not None:
        dp = R(depth.astype(np.float32), cv2.INTER_CUBIC)
        dp = dp[idx[0], idx[1]]
        hi = dp - cv2.GaussianBlur(dp, (0, 0), texh / 30)
        hi = hi / (np.percentile(np.abs(hi[mb > 0]), 98) + 1e-6)
        ramp = np.clip(dt / (texh * 0.02), 0, 1)                   # (no relief right at the outline: the faces still meet there)
        z = z + detail * height * np.clip(hi, -1.2, 1.2) * ramp * 0.5
        if lean:
            lo = cv2.GaussianBlur(dp, (0, 0), texh / 8); lo = (lo - lo[mb > 0].mean()) / (lo[mb > 0].std() + 1e-6)
            z = z + lean * height * 0.05 * lo * ramp
    if groove:
        gg = cv2.GaussianBlur(np.clip(gl * 1.5, 0, 1), (0, 0), 1.2)
        z = z - groove * gg * np.clip(dt / (texh * 0.02), 0, 1)
    z = (np.clip(z, 0, None) * (mb > 0)).astype(np.float32)
    z = cv2.GaussianBlur(z.astype(np.float32), (0, 0), 0.8)
    uvoff = None
    if unwrap and profile == 'round':
        # each point's texel read as far in from the outline as its surface is (the round body's arc, not its flat distance), so the
        # steep sides near the outline spread over the mirrored texels past it instead of stretching the last one
        Rt = np.maximum(Rl, 1.0); d_ = np.minimum(dt, Rt)
        def slack(dd):
            acc = np.zeros_like(dd); px_, pz_ = np.zeros_like(dd), np.zeros_like(dd)
            for i in range(1, 25):
                x = dd * (i / 24.0) ** 2
                zz = kz * np.sqrt(np.clip(2 * Rt * x - x * x, 0, None))
                acc += np.sqrt((x - px_) ** 2 + (zz - pz_) ** 2); px_, pz_ = x, zz
            return acc - dd
        sl = slack(d_) - slack(Rt)                                   # (<= 0: how far outward to read)
        lim = pad * texh / h0 * 0.85
        sl = np.clip(sl, -lim, 0).astype(np.float32)
        gyd = cv2.Sobel(dt, cv2.CV_32F, 0, 1, ksize=5); gxd = cv2.Sobel(dt, cv2.CV_32F, 1, 0, ksize=5)
        gn = np.sqrt(gxd ** 2 + gyd ** 2) + 1e-6
        uvoff = (cv2.GaussianBlur(gxd / gn * sl, (0, 0), 2), cv2.GaussianBlur(gyd / gn * sl, (0, 0), 2))
    # the normal map: the surface's own slope (the mesh carries the big shape; the map the texel-fine relief) + the picture's grain
    lum = f @ np.array([0.3, 0.59, 0.11], np.float32)
    fine = lum - cv2.GaussianBlur(lum, (0, 0), 3)
    hz = (z - cv2.GaussianBlur(z, (0, 0), texh / cells)) + fine * upt * 6 * nstrength
    gx = cv2.Sobel(hz, cv2.CV_32F, 1, 0, ksize=3) / (8 * upt); gy = cv2.Sobel(hz, cv2.CV_32F, 0, 1, ksize=3) / (8 * upt)
    n = np.stack([-gx, -gy, np.ones_like(gx)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    sp = np.clip(spec + (lum - 0.4) * 0.3, 0.04, 0.6)
    Image.fromarray(big).save(OUT / f'{name}_d.png')
    Image.fromarray((np.concatenate([n * 0.5 + 0.5, sp[..., None]], -1) * 255).astype(np.uint8), 'RGBA').save(OUT / f'{name}_n.png')
    Image.fromarray((np.clip(g, 0, 1) * 255).astype(np.uint8)).save(OUT / f'{name}_g.png')
    Image.fromarray(mb * 255).save(OUT / f'{name}_m.png')
    # the mesh: the outline traced smooth, a grid inside it (finer where the surface bends), front and back sharing the outline
    cs, _ = cv2.findContours(mb, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    c = max(cs, key=cv2.contourArea)[:, 0, :].astype(np.float64)
    step = texh / cells
    seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([c, c[:1]]), axis=0), axis=1))]
    nr = max(48, int(seg[-1] / (step * 0.45)))
    at = np.linspace(0, seg[-1], nr, endpoint=False); cc = np.vstack([c, c[:1]])
    rim = np.stack([np.interp(at, seg, cc[:, 0]), np.interp(at, seg, cc[:, 1])], 1)
    for _ in range(2): rim = (np.roll(rim, 1, 0) + rim * 2 + np.roll(rim, -1, 0)) / 4
    gy_, gx_ = np.mgrid[step / 2:texh:step, step / 2:texw:step]
    gx_ = gx_ + (np.arange(gx_.shape[0])[:, None] % 2) * step / 2                 # (staggered rows: even triangles)
    pts = np.stack([gx_.ravel(), gy_.ravel()], 1)
    inner = cv2.erode(mb, np.ones((3, 3), np.uint8), iterations=max(1, int(step * 0.5)))
    ok = (pts[:, 0] < texw - 1) & (pts[:, 1] < texh - 1)
    pts = pts[ok]
    pts = pts[inner[pts[:, 1].astype(int), pts[:, 0].astype(int)] > 0]
    # (a ring of points just inside the outline, where the surface rises fastest)
    rin = []
    for frac in (0.35, 0.8):
        dd = step * frac
        q = rim.copy()
        cen = rim.mean(0)
        for i in range(len(rim)):
            t = rim[(i + 1) % len(rim)] - rim[i - 1]; nn = np.array([t[1], -t[0]]); nn /= np.linalg.norm(nn) + 1e-9
            p = rim[i] + nn * dd
            if not (0 <= p[0] < texw and 0 <= p[1] < texh) or mb[int(p[1]), int(p[0])] == 0: p = rim[i] - nn * dd
            q[i] = p
        q = q[::2] if frac > 0.5 else q
        q = q[(q[:, 0] >= 0) & (q[:, 0] < texw) & (q[:, 1] >= 0) & (q[:, 1] < texh)]
        q = q[mb[q[:, 1].astype(int), q[:, 0].astype(int)] > 0]
        rin.append(q)
    allp = np.vstack([rim] + rin + [pts])
    tri = Delaunay(allp).simplices
    poly = rim.astype(np.float32).reshape(-1, 1, 2)
    cen = allp[tri].mean(1)
    tri = tri[np.array([cv2.pointPolygonTest(poly, (float(x), float(y)), False) >= 0 for x, y in cen])]
    zf = lambda p: float(z[min(texh - 1, max(0, int(round(p[1])))), min(texw - 1, max(0, int(round(p[0]))))])
    W = texw * upt
    V, UV, F = [], [], []
    nv = len(allp)
    for side in (0, 1):
        for i, p in enumerate(allp):
            d = 0.0 if i < nr else zf(p) * (1.0 if side == 0 else back)
            V.append(((p[0] / texw - 0.5) * W, -d if side == 0 else d, (1 - p[1] / texh) * height))
            if uvoff is not None:
                iy, ix = min(texh - 1, max(0, int(round(p[1])))), min(texw - 1, max(0, int(round(p[0]))))
                ux, uy = p[0] + uvoff[0][iy, ix], p[1] + uvoff[1][iy, ix]
                if i < nr:   # (the outline itself: pushed out along its own normal - its dt gradient is ill-defined right on it)
                    t = allp[(i + 1) % nr] - allp[i - 1]; nn_ = np.array([t[1], -t[0]]); nn_ /= np.linalg.norm(nn_) + 1e-9
                    q = p + nn_ * 2
                    if 0 <= q[0] < texw and 0 <= q[1] < texh and mb[int(q[1]), int(q[0])] > 0: nn_ = -nn_
                    iy2, ix2 = min(texh - 1, max(0, int(round(p[1] - nn_[1] * 3)))), min(texw - 1, max(0, int(round(p[0] - nn_[0] * 3))))
                    o = float(np.hypot(uvoff[0][iy2, ix2], uvoff[1][iy2, ix2]))
                    ux, uy = p[0] + nn_[0] * o, p[1] + nn_[1] * o
                UV.append((ux / texw, 1 - uy / texh))
            else:
                UV.append((p[0] / texw, 1 - p[1] / texh))
    for a, b, c_ in tri:
        P0, P1, P2 = (np.array(V[i]) for i in (a, b, c_))
        if np.cross(P1 - P0, P2 - P0)[1] > 0: b, c_ = c_, b
        F.append((a, b, c_))
        # (the back: the rim's points are shared, so front and back are one closed surface)
        bb = lambda i: i if i < nr else i + nv
        F.append((bb(a), bb(c_), bb(b)))
    # weld: the back's rim vertices are the front's (indices < nr were never offset)
    TS.write_obj(OUT / f'{name}.obj', name, V, UV, [(name, F)])
    return dict(texw=texw, texh=texh, upt=upt, W=W, height=height, zmax=float(z.max()))
