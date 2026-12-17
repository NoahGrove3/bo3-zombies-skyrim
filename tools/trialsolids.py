"""(Noah, Dec 17, ~15:00 - batch A round 2: "They all need more work" ... "instead of drawing on the reference image on the model actually
make the assets for it so other players can see it and it overall looks better 3D"; the sides "need to look more like what the object is
made out of"; not on his PC - built here by hand from his pictures)

Real volumes in place of the cut-out slabs:
  vol(...)     a rounded body on his picture's outline - the face his picture with its carving sunk into the mesh itself (not only the
               normal map), the back the same mirrored, and the rim a rolled wall (rings bulging out round the outline, the stone's own
               rock on it, lumpy so no clean extrusion edge reads)
  crystal(...) a cut crystal: a six-sided bipyramid on the picture's outline, flat facets, his picture on the faces seen from the front
  lathe(...)   a turned drum (the totem's carved stand): the picture's band wrapped round it
Each writes build/trialpieces/<name>.obj with the materials <name> (his picture) and <name>_side (the rock strip from tools/altarstones.py)."""
import math, pathlib, sys
import numpy as np
import cv2
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import altarstones as AS

rng = np.random.default_rng(1771)


def _noise1(n, scale, amp, seed):
    r = np.random.default_rng(seed)
    k = max(4, int(n / scale))
    base = r.normal(0, 1, k + 3)
    x = np.linspace(0, k, n, endpoint=False)
    out = np.interp(x, np.arange(k + 3), base)
    out = np.convolve(np.r_[out[-8:], out, out[:8]], np.ones(9) / 9, 'same')[8:-8]
    return out * amp


def write_obj(path, name, V, UV, groups):
    with open(path, 'w') as f:
        f.write(f'mtllib none\no {name}\n')
        for x, y, z in V: f.write(f'v {x:.3f} {y:.3f} {z:.3f}\n')
        for u, v in UV: f.write(f'vt {u:.5f} {v:.5f}\n')
        for mat, F in groups:
            f.write(f'usemtl {mat}\n')
            for a, b, c in F: f.write(f'f {a + 1}/{a + 1} {b + 1}/{b + 1} {c + 1}/{c + 1}\n')


def vol(name, info, OUT, bulge=0.55, rings=9, carve=0.10, lump=0.06, wallnoise=0.10, cells=70, taper=0.25, drum_from=None, drum_depth=0.85, side_tile=None, drum_only=False, rimk=1.0):
    """the rounded body. bulge: how far the rolled wall swells past the outline (of the rim's half-thickness); carve: the picture's
    grooves sunk this deep (of the middle's half-thickness); lump: the rock's broad lumps raised; wallnoise: the wall's own lumps"""
    texw, texh, W, T, H, upt = info['texw'], info['texh'], info['W'], info['T'], info['height'], info['upt']
    mb = (np.asarray(Image.open(OUT / f'{name}_m.png')) > 127).astype(np.uint8)
    glow = info['glow']; lum = info['lum']
    rim = np.asarray(info['rim'], np.float64); nr = len(rim)
    if drum_from is not None:   # (the totem: its stand turned round as a real drum; the skull's body stops a little into it)
        mfull = mb.copy()
        mb = mb.copy(); mb[int(drum_from) + 40:] = 0
        cs, _ = cv2.findContours(mb, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        c = max(cs, key=cv2.contourArea)[:, 0, :].astype(np.float64)
        seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([c, c[:1]]), axis=0), axis=1))]
        nr = max(24, int(seg[-1] / (texh / cells * 0.5)))
        at = np.linspace(0, seg[-1], nr, endpoint=False); cc = np.vstack([c, c[:1]])
        rim = np.stack([np.interp(at, seg, cc[:, 0]), np.interp(at, seg, cc[:, 1])], 1)
        for _ in range(3): rim = (np.roll(rim, 1, 0) + rim * 2 + np.roll(rim, -1, 0)) / 4
    # the face's depth: a rolled profile from the rim in (a quarter circle - it meets the wall level, never a crease)
    dt = cv2.distanceTransform(mb, cv2.DIST_L2, 5)
    rimw = max(8.0, min(texw, texh) * 0.16)
    s = np.clip(dt / rimw, 0, 1)
    prof = np.sqrt(np.clip(1 - (1 - s) ** 2, 0, 1))
    lumb = cv2.GaussianBlur(lum, (0, 0), texh / 300)
    broad = lumb - cv2.GaussianBlur(lumb, (0, 0), texh / 30)
    grooves = cv2.GaussianBlur(np.clip(glow * 1.6, 0, 1), (0, 0), texh / 700)
    dark = np.clip((cv2.GaussianBlur(lum, (0, 0), texh / 600) - cv2.GaussianBlur(lum, (0, 0), texh / 60)) * -3, 0, 1)   # (carved lines read dark)
    sink = np.maximum(grooves, dark * 0.7)
    RIMF = AS.RIM
    thin = np.clip(cv2.GaussianBlur(dt, (0, 0), rimw * 0.3) / (rimw * 0.5), taper, 1.0)
    depthmap = T * (RIMF * thin + (1 - RIMF) * prof * thin) + T * (lump * broad * 6 * s - carve * sink * s)
    depthmap = cv2.GaussianBlur(depthmap.astype(np.float32), (0, 0), 1.2)
    # the face's points: a fine grid inside the outline (the carving needs resolution), the rim's own points
    step = texh / cells
    gy, gx = np.mgrid[step / 2:texh:step, step / 2:texw:step]
    pts = np.stack([gx.ravel(), gy.ravel()], 1)
    inner = cv2.erode(mb, np.ones((3, 3), np.uint8), iterations=max(1, int(step * 0.6)))
    pts = pts[inner[np.clip(pts[:, 1].astype(int), 0, texh - 1), np.clip(pts[:, 0].astype(int), 0, texw - 1)] > 0]
    from scipy.spatial import Delaunay
    allp = np.vstack([rim, pts])
    tri = Delaunay(allp).simplices
    poly = rim.astype(np.float32).reshape(-1, 1, 2)
    cen = allp[tri].mean(1)
    tri = tri[np.array([cv2.pointPolygonTest(poly, (float(x), float(y)), False) >= 0 for x, y in cen])]
    def P(px, py, d): return ((px / texw - 0.5) * W, d, (1 - py / texh) * H)
    # (thin parts - horns, teeth, roots - get a thin rim: the wall's half-thickness follows how wide the shape is there)
    tang0 = np.roll(rim, -1, 0) - np.roll(rim, 1, 0)
    nrm0 = np.stack([tang0[:, 1], -tang0[:, 0]], 1); nrm0 /= np.linalg.norm(nrm0, axis=1, keepdims=True) + 1e-9
    if np.mean(np.sum((rim - rim.mean(0)) * nrm0, 1)) < 0: nrm0 = -nrm0
    probe = rim - nrm0 * rimw * 0.5
    loc = dt[np.clip(probe[:, 1].astype(int), 0, texh - 1), np.clip(probe[:, 0].astype(int), 0, texw - 1)]
    rk = np.clip(loc / (rimw * 0.5), taper, 1.0)
    rk = np.convolve(np.r_[rk[-3:], rk, rk[:3]], np.ones(7) / 7, 'same')[3:-3]
    rk = rk * rimk   # (round 3: "make the in between the 2 faces thinner" - the wall between the faces slimmer than the rim's own roll)
    V, UV = [], []
    nv = len(allp)
    for side in (0, 1):
        for k, (px, py) in enumerate(allp):
            d = RIMF * T * rk[k] if k < nr else float(depthmap[min(texh - 1, int(py)), min(texw - 1, int(px))])
            V.append(P(px, py, -d if side == 0 else d))
            UV.append((px / texw, 1 - py / texh))
    F = []
    for a_, b_, c_ in tri:
        p0, p1, p2 = (np.array(V[i]) for i in (a_, b_, c_))
        if np.cross(p1 - p0, p2 - p0)[1] > 0: b_, c_ = c_, b_
        F.append((a_, b_, c_)); F.append((a_ + nv, c_ + nv, b_ + nv))
    # the rolled wall: rings from the front rim round to the back rim, swelling out past the outline, lumpy along and across
    tang = np.roll(rim, -1, 0) - np.roll(rim, 1, 0)
    nrm = np.stack([tang[:, 1], -tang[:, 0]], 1); nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-9
    c2 = rim.mean(0)
    if np.mean(np.sum((rim - c2) * nrm, 1)) < 0: nrm = -nrm
    rimT = RIMF * T / upt                                     # (the rim's half-thickness in texels)
    along = _noise1(nr, 6, 1.0, 11)
    rimc = np.vstack([rim, rim[:1]]) * upt
    arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(rimc, axis=0), axis=1))]
    w0 = len(V)
    for k in range(nr + 1):
        kk = k % nr
        for j in range(rings):
            th = -math.pi / 2 + math.pi * j / (rings - 1)
            sw = math.cos(th)
            nz = 1 + wallnoise * (along[kk] + 0.6 * math.sin(3 * th + along[(kk * 7) % nr] * 3))
            out = bulge * rimT * rk[kk] * sw * nz
            px, py = rim[kk] + nrm[kk] * out
            V.append(P(px, py, RIMF * T * rk[kk] * math.sin(th)))
            if side_tile:   # (round 3: Skyrim's own rock on the walls - tiled at its own scale in game units, never stretched)
                UV.append((arc[k] / side_tile, (RIMF * T * rk[kk] * (th + math.pi / 2)) / side_tile))
            else:
                UV.append((k / nr, 1 - j / (rings - 1)))
    Fs = []
    for k in range(nr):
        for j in range(rings - 1):
            a0 = w0 + k * rings + j; a1 = a0 + rings; b0 = a0 + 1; b1 = a1 + 1
            p0, p1, p2 = np.array(V[a0]), np.array(V[a1]), np.array(V[b0])
            n = np.cross(p1 - p0, p2 - p0)
            mid = (p0 + p1 + p2) / 3
            o = np.array([nrm[k][0], 0, -nrm[k][1]])
            if np.dot(n, o) < 0: Fs += [(a0, b0, a1), (a1, b0, b1)]
            else: Fs += [(a0, a1, b0), (a1, b1, b0)]
    if drum_from is not None:
        if drum_only:   # (round 3: the totem's skull is Skyrim's own - only its stand is ours)
            V, UV, F, Fs = [], [], [], []
        y0d = int(drum_from); ys_ = np.nonzero(mfull.any(1))[0]; y1d = int(ys_.max())
        rows = np.linspace(y0d, y1d, 28)
        segs = 72
        d0 = len(V)
        for py in rows:
            xs_ = np.nonzero(mfull[int(min(texh - 1, py))])[0]
            l, r_ = xs_.min(), xs_.max(); cx = (l + r_) / 2; rad = (r_ - l) / 2
            for j in range(segs + 1):
                a = 2 * math.pi * j / segs - math.pi / 2           # (a = -pi/2 faces the front, -y)
                x = cx + rad * math.cos(a + math.pi / 2) * -1 if False else cx + rad * math.sin(a + math.pi / 2) * 0 + rad * math.cos(a)
                yy = rad * math.sin(a) * drum_depth
                # front half: his picture straight on; back half: the same mirrored
                V.append(((x / texw - 0.5) * W, yy * W / texw, (1 - py / texh) * H))
                if drum_only:   # (round 3: only the front's own middle third, mirrored round - never its squeezed sides or the light behind)
                    ph = math.degrees(a + math.pi / 2)
                    ph = 36.0 - abs(((ph + 36.0) % 144.0) - 72.0)
                    UV.append(((cx + rad * math.sin(math.radians(ph))) / texw, 1 - py / texh))
                else:
                    UV.append((x / texw, 1 - py / texh))
        Fd = []
        for i in range(len(rows) - 1):
            for j in range(segs):
                a0 = d0 + i * (segs + 1) + j; a1 = a0 + 1; b0 = a0 + segs + 1; b1 = b0 + 1
                Fd += [(a0, b0, a1), (a1, b0, b1)]
        # the drum's top and bottom caps (plain rock of the stand)
        F += Fd
        if drum_only:   # (a top cap under the skull: a fan from the top ring, the stand's own stone mid-picture)
            c0 = len(V); top = V[d0:d0 + segs + 1]
            cz = top[0][2]; cxm = float(np.mean([p[0] for p in top])); cym = float(np.mean([p[1] for p in top]))
            V.append((cxm, cym, cz)); UV.append((0.5, 1 - (y0d + 120) / texh))
            for j in range(segs):
                F.append((c0, d0 + j + 1, d0 + j))
    write_obj(OUT / f'{name}.obj', name, V, UV, [(name, F), (f'{name}_side', Fs)])
    print(name, 'volume', len(V), 'verts', len(F) + len(Fs), 'tris')


def crystal(name, info, OUT, sides=6, depth=0.62, levels=(0.0, 0.18, 0.5, 0.82, 1.0)):
    """a cut crystal on the picture's outline: at each level a ring of `sides` corners, its half-width the outline's there, its depth
    `depth` of that; the tip and foot single points. Flat facets (each face its own vertices)"""
    texw, texh, W, T, H, upt = info['texw'], info['texh'], info['W'], info['T'], info['height'], info['upt']
    mb = (np.asarray(Image.open(OUT / f'{name}_m.png')) > 127).astype(np.uint8)
    ys, xs = np.nonzero(mb)
    y0, y1 = ys.min(), ys.max()
    rings = []
    for lv in levels:
        py = y1 - lv * (y1 - y0)
        row = np.nonzero(mb[int(np.clip(py, 0, texh - 1))])[0]
        if lv in (0.0, 1.0) or len(row) == 0:
            cx = (xs[ys == int(np.clip(py, y0, y1))].mean() if np.any(ys == int(np.clip(py, y0, y1))) else texw / 2)
            rings.append([(cx, py, 0.0, 0.0)])
            continue
        l, r = row.min(), row.max(); cx = (l + r) / 2; hw = (r - l) / 2
        twist = 0.3 * lv
        rings.append([(cx + hw * math.cos(2 * math.pi * i / sides + twist), py, hw * depth * math.sin(2 * math.pi * i / sides + twist), hw)
                      for i in range(sides)])
    V, UV, F = [], [], []
    def vert(px, py, yd):
        V.append(((px / texw - 0.5) * W, -yd * W / texw, (1 - py / texh) * H)); UV.append((px / texw, 1 - py / texh)); return len(V) - 1
    for a, b in zip(rings[:-1], rings[1:]):
        na, nb = len(a), len(b)
        for i in range(max(na, nb)):
            A0, A1 = a[i % na], a[(i + 1) % na]; B0, B1 = b[i % nb], b[(i + 1) % nb]
            quad = [A0, A1, B1, B0]
            ids = [vert(q[0], q[1], q[2]) for q in quad]
            tris = [(ids[0], ids[1], ids[2]), (ids[0], ids[2], ids[3])]
            for t in tris:
                p0, p1, p2 = (np.array(V[x]) for x in t)
                n = np.cross(p1 - p0, p2 - p0)
                if np.linalg.norm(n) < 1e-6: continue
                c = (p0 + p1 + p2) / 3; axis_c = np.array([0, 0, c[2]])
                if np.dot(n, c - axis_c) < 0: t = (t[0], t[2], t[1])
                F.append(t)
    write_obj(OUT / f'{name}.obj', name, V, UV, [(name, F), (f'{name}_side', [])])
    print(name, 'crystal', len(V), 'verts', len(F), 'tris')


def fbm(h, w, seed, octaves=6, base=8):
    r = np.random.default_rng(seed); out = np.zeros((h, w), np.float32); amp = 1.0; tot = 0
    for o in range(octaves):
        gh, gw = max(2, int(h / base * 2 ** o / 8) + 2), max(2, int(w / base * 2 ** o / 8) + 2)
        g = r.normal(0, 1, (gh, gw)).astype(np.float32)
        g = np.concatenate([g, g[:, :1]], 1)   # (wraps along the wall)
        out += cv2.resize(g, (w, h), interpolation=cv2.INTER_CUBIC) * amp; tot += amp; amp *= 0.55
    return out / tot


def rock_side(name, OUT, tint=None, seed=3, grain=0.5, cracks=True):
    """(round 2: "In between the objects faces need to look more like what the object is made out of") the wall's texture remade as
    plain rock of the piece's own colour - broad mottling, fine grain, a few hairline cracks - no carving and no mirrored kaleidoscope;
    at its front and back edges it still blends into the face's own rim pixels"""
    old = np.asarray(Image.open(OUT / f'{name}_side_d.png').convert('RGB'), np.float32) / 255
    sh, sw = old.shape[:2]
    face = np.asarray(Image.open(OUT / f'{name}_d.png').convert('RGB'), np.float32) / 255
    m = np.asarray(Image.open(OUT / f'{name}_m.png')) > 127
    if tint is None:
        gm = np.asarray(Image.open(OUT / f'{name}_g.png').convert('L')) < 12
        px = face[m & gm]; lum_ = px @ np.array([0.3, 0.59, 0.11])
        tint = np.median(px[lum_ > np.percentile(lum_, 45)], 0)
    tl = float(np.dot(tint, [0.3, 0.59, 0.11]))
    broad = fbm(sh, sw, seed, 5, 64)
    fine = fbm(sh, sw, seed + 1, 4, 6)
    l = tl * (1 + 0.35 * broad + grain * 0.25 * fine)
    if cracks:
        cr = np.zeros((sh, sw), np.float32); r = np.random.default_rng(seed + 2)
        for _ in range(max(3, sw // 300)):
            x = r.uniform(0, sw); y = r.uniform(0, sh); a = r.uniform(-0.6, 0.6)
            pts = []
            for k in range(40):
                pts.append((x, y)); a += r.normal(0, 0.25); x += math.cos(a) * 6; y += math.sin(a) * 6
            cv2.polylines(cr, [np.int32(pts)], False, 1.0, 1, cv2.LINE_AA)
        l = l * (1 - 0.45 * cr)
    rock = np.clip(l[..., None] / max(tl, 1e-3) * tint, 0, 1)
    # mossy/lichen hint in the picture's own second colour: none - plain rock
    rr = (np.arange(sh)[:, None] + 0.5) / sh
    wgt = (np.clip(rr / 0.22, 0, 1) * np.clip((1 - rr) / 0.22, 0, 1))
    wgt = (wgt * wgt * (3 - 2 * wgt))[..., None]
    edge = old[[0, -1]]
    edge_rows = np.where(rr[..., None] < 0.5, edge[0][None], edge[1][None])
    strip = np.clip(edge_rows * (1 - wgt) + rock * wgt, 0, 1)
    Image.fromarray((strip * 255).astype(np.uint8)).save(OUT / f'{name}_side_d.png')
    sl = cv2.GaussianBlur(strip.mean(-1).astype(np.float32), (0, 0), 0.8)
    gx = cv2.Sobel(sl, cv2.CV_32F, 1, 0, ksize=3) * 1.5; gy = cv2.Sobel(sl, cv2.CV_32F, 0, 1, ksize=3) * 1.5
    n = np.stack([-gx, -gy, np.ones_like(gx)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    Image.fromarray((np.concatenate([n * 0.5 + 0.5, np.full(sl.shape + (1,), 0.15)], -1) * 255).astype(np.uint8), 'RGBA').save(OUT / f'{name}_side_n.png')


def calm_face(name, OUT, amount=0.55):
    """(the stone his picture's grey, not washed in the drawn fire's blue) the face's cast pulled toward its own neutral tint away from
    the lit runes"""
    face = np.asarray(Image.open(OUT / f'{name}_d.png').convert('RGB'), np.float32) / 255
    g = np.asarray(Image.open(OUT / f'{name}_g.png').convert('L'), np.float32) / 255
    m = np.asarray(Image.open(OUT / f'{name}_m.png')) > 127
    lum = face @ np.array([0.3, 0.59, 0.11], np.float32)
    neutral = np.array([1.0, 1.0, 1.03], np.float32)
    grey = lum[..., None] * neutral
    w = amount * (1 - np.clip(cv2.GaussianBlur(g, (0, 0), 3) * 3, 0, 1))[..., None]
    out = face * (1 - w) + grey * w
    Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8)).save(OUT / f'{name}_d.png')
