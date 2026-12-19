"""(Dec 17) batch B's round pieces - the spell ring, the Dwemer brass fitting, the quench stone and the brew brazier - turned as real
round solids from his clean pictures (references/eleven2/egg_<x>_clean.png).

How a picture becomes a round solid: each picture shows its piece from about 30 degrees above, so its top rim is an ellipse. That ellipse
is fitted to the outline's top edge (centre, half-width a, half-height b; b / a is the sine of the view's elevation). Then:
  - the top face is the ellipse stretched back into a circle (an affine unstretch: orthographic enough at this distance);
  - a wall is the picture's front band unrolled: angle phi round the piece reads the picture at x = cx + r sin(phi), down from the rim at
    y = cy + b' cos(phi); only the front quarter each side (|phi| <= 45 deg, where the picture is least foreshortened) is read, and laid
    round four times, each copy mirrored from the last so the seams meet;
  - an inner wall (a ring's, a basin's) is read the same way from the back half of the inner ellipse, which the picture sees;
  - the brazier's bowl is a lathe: at each row below the rim the outline's half-width is the bowl's radius there.
Every surface's normal map comes from its own picture's fine light; light (the dragon panels, the runes) is a coloured glow map."""
import math, pathlib, subprocess, sys
import numpy as np
import cv2
from PIL import Image
from scipy.optimize import least_squares

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import trialsolids as TS

OUT = ROOT / 'build' / 'eggpieces'
REF = ROOT / 'references' / 'eleven2'


def load(pic):
    img = np.asarray(Image.open(REF / f'{pic}.png').convert('RGB'))
    f = cv2.GaussianBlur(img.max(-1).astype(np.float32) / 255, (0, 0), 1.5)
    m = (f > 0.045).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    m = (lab == 1 + st[1:, 4].argmax()).astype(np.uint8)
    return img, m


def fit_top(m, x0=None, x1=None, frac=0.8):
    """the top rim's ellipse from the outline's top edge (the back half of the rim): cx, cy, a, b"""
    ys, xs = np.nonzero(m)
    x0 = xs.min() if x0 is None else x0; x1 = xs.max() if x1 is None else x1
    cx0, a0 = (x0 + x1) / 2, (x1 - x0) / 2
    cols = np.arange(int(cx0 - a0 * frac), int(cx0 + a0 * frac))
    top = np.array([np.argmax(m[:, c] > 0) for c in cols], np.float64)
    def res(p):
        cy, b = p
        return cy - b * np.sqrt(np.clip(1 - ((cols - cx0) / a0) ** 2, 0, 1)) - top
    cy, b = least_squares(res, [top.min() + a0 * 0.5, a0 * 0.5], loss='soft_l1', f_scale=3.0).x
    return float(cx0), float(cy), float(a0), float(b)


def sample(img, X, Y):
    return cv2.remap(img, X.astype(np.float32), Y.astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


def mirror4(nu):
    """phi round the piece (nu columns) -> the picture angle psi in [-45, 45] deg read for it (four copies, each mirrored)"""
    phi = (np.arange(nu) + 0.5) / nu * 2 * math.pi
    k = np.floor(phi / (math.pi / 2)).astype(int)
    loc = phi - k * math.pi / 2 - math.pi / 4
    return np.where(k % 2 == 1, -loc, loc), phi


def wall_tex(img, cx, cy, a, b, rpx, depth_px, nu, nv, inner=False, prof=None):
    """the wall unrolled: rows down from the rim (depth_px picture rows straight down), columns round. inner: read the back half.
    prof: (nv,) radius scale per row (a lathe: the bowl narrowing) and the rows' rim-centre offsets"""
    psi, _ = mirror4(nu)
    if inner: psi = psi + math.pi
    v = (np.arange(nv) + 0.5) / nv
    rr = rpx * (prof[0] if prof is not None else np.ones(nv))
    yc = cy + (prof[1] if prof is not None else v * depth_px)
    X = cx + rr[:, None] * np.sin(psi)[None]
    Y = yc[:, None] + rr[:, None] * (b / a) * np.cos(psi)[None]
    return sample(img, X, Y)


def disc_tex(img, cx, cy, a, b, n=2048, rscale=1.0):
    """the top face unstretched: a square n x n of the disc (u right, v toward the viewer down)"""
    t = (np.arange(n) + 0.5) / n * 2 - 1
    U, V = np.meshgrid(t, t)
    return sample(img, cx + a * rscale * U, cy + b * rscale * V)


def maps(name, rgb, glow=None, strength=1.0, spec=0.25):
    """diffuse, normal (DirectX, from the texture's fine light) and glow pngs for one material"""
    f = rgb.astype(np.float32) / 255
    lum = f @ np.array([0.3, 0.59, 0.11], np.float32)
    h = cv2.GaussianBlur(lum, (0, 0), 1.0) - cv2.GaussianBlur(lum, (0, 0), 12) * 0.6
    gx = cv2.Sobel(h, cv2.CV_32F, 1, 0, ksize=3) * 2.2 * strength; gy = cv2.Sobel(h, cv2.CV_32F, 0, 1, ksize=3) * 2.2 * strength
    n = np.stack([-gx, -gy, np.ones_like(gx)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    sp = np.clip(spec + (lum - 0.4) * 0.3, 0.05, 0.6)
    Image.fromarray(rgb).save(OUT / f'{name}_d.png')
    Image.fromarray((np.concatenate([n * 0.5 + 0.5, sp[..., None]], -1) * 255).astype(np.uint8), 'RGBA').save(OUT / f'{name}_n.png')
    g = np.zeros(rgb.shape, np.float32) if glow is None else glow
    Image.fromarray((np.clip(g, 0, 1) * 255).astype(np.uint8)).save(OUT / f'{name}_g.png')


def relief_field(name, img, m=None, sig=9.0, lum_mix=0.35):
    """the picture's carving as a height field (-1..1): Depth Anything's depth and the picture's own light, each high-passed"""
    d = np.load(OUT / f'depth_{name}.npy').astype(np.float32)
    d = cv2.resize(d, (img.shape[1], img.shape[0]))
    hd = d - cv2.GaussianBlur(d, (0, 0), sig)
    lum = img.astype(np.float32) @ np.array([0.3, 0.59, 0.11], np.float32) / 255
    hl = cv2.GaussianBlur(lum, (0, 0), 1.2) - cv2.GaussianBlur(lum, (0, 0), sig)
    sel = m > 0 if m is not None else np.ones(d.shape, bool)
    hd /= hd[sel].std() + 1e-6; hl /= hl[sel].std() + 1e-6
    h = (1 - lum_mix) * hd + lum_mix * hl
    return np.clip(h / 2.2, -1, 1).astype(np.float32)


def hat(H, u, v):
    """the height field (in a texture's own uv, v up) at u, v"""
    h, w = H.shape
    x = min(max(u * (w - 1), 0), w - 1); y = min(max((1 - v) * (h - 1), 0), h - 1)
    x0, y0 = int(x), int(y); x1, y1 = min(x0 + 1, w - 1), min(y0 + 1, h - 1); fx, fy = x - x0, y - y0
    return float(H[y0, x0] * (1 - fx) * (1 - fy) + H[y0, x1] * fx * (1 - fy) + H[y1, x0] * (1 - fx) * fy + H[y1, x1] * fx * fy)


def wall_relief(nu, nv, R, z0, z1, H, amp, inside=False, edge=0.06):
    """a turned wall of radius R from z0 (top, v=1) to z1 (bottom), pushed out (in, inside) by amp x the height field; its top and bottom
    rows held to R so it meets the faces above and below"""
    def pos(i, j):
        u, v = i / nu, 1 - j / nv
        k = min(1.0, min(v, 1 - v) / edge)
        r = R + (-amp if inside else amp) * hat(H, u % 1.0, v) * k
        ph = u * 2 * math.pi
        return (r * math.sin(ph), -r * math.cos(ph), z0 + (z1 - z0) * j / nv)
    return ring_surface(nu, nv, pos, lambda i, j: (i / nu, 1 - j / nv))


def annulus_relief(nu, nr, r0, r1, z, H, amp, edge=0.12):
    """a flat ring raised by amp x the height field read in the disc texture's frame, held flat at both rims"""
    V, UV, F = annulus(nu, nr, r0, r1, z, lambda x, y: (0.5 + x / (2 * r1), 0.5 + y / (2 * r1)))
    out = []
    for (x, y, zz), (u, v) in zip(V, UV):
        r = math.hypot(x, y); t = (r - r0) / max(r1 - r0, 1e-6)
        k = min(1.0, min(t, 1 - t) / edge) if r0 > 0 else min(1.0, (1 - t) / edge)
        out.append((x, y, zz + amp * hat(H, u, v) * k))
    return out, UV, F


class Mesh:
    def __init__(self): self.V, self.UV, self.G = [], [], {}
    def add(self, mat, V, UV, F):
        o = len(self.V); self.V += [tuple(map(float, p)) for p in V]; self.UV += [tuple(map(float, t)) for t in UV]
        self.G.setdefault(mat, []).extend((a + o, b + o, c + o) for a, b, c in F)
    def write(self, path, name):
        TS.write_obj(path, name, self.V, self.UV, list(self.G.items()))


def ring_surface(nu, nv, pos, uv, close=True):
    """a grid surface (nv rows x nu columns, wrapping round): pos(i, j) -> xyz, uv(i, j) -> (u, v)"""
    V, UV, F = [], [], []
    for j in range(nv + 1):
        for i in range(nu + 1):
            V.append(pos(i, j)); UV.append(uv(i, j))
    w = nu + 1
    for j in range(nv):
        for i in range(nu):
            a, b, c, d = j * w + i, j * w + i + 1, (j + 1) * w + i, (j + 1) * w + i + 1
            F += [(a, c, b), (b, c, d)]
    return V, UV, F


def annulus(nu, nr, r0, r1, z, uvf):
    """a flat ring (r0 inner, r1 outer; r0 = 0 a disc) at height z, uv from uvf(x, y) in the disc's own frame"""
    V, UV, F = [], [], []
    for j in range(nr + 1):
        r = r0 + (r1 - r0) * j / nr
        for i in range(nu + 1):
            ph = i / nu * 2 * math.pi
            x, y = r * math.sin(ph), -r * math.cos(ph)
            V.append((x, y, z)); UV.append(uvf(x, y))
    w = nu + 1
    for j in range(nr):
        for i in range(nu):
            a, b, c, d = j * w + i, j * w + i + 1, (j + 1) * w + i, (j + 1) * w + i + 1
            F += [(a, c, b), (b, c, d)]          # (facing up)
    return V, UV, F


def nif(name, mats, ground=True, emit=1.4, spec=0.25, gloss=28):
    """the game's model: one shape per material (diffuse, normal, glow), then the breathing light"""
    import eggpieces as E
    lines = [f'in {OUT / (name + ".obj")}', f'out {E.MESHD / "egg" / (name + ".nif")}', 'scale 1', f'ground {1 if ground else 0}']
    for m in mats:
        d, n, g = E.dds(OUT / f'{m}_d.png', f'{m}_d.dds'), E.dds(OUT / f'{m}_n.png', f'{m}_n.dds', True), E.dds(OUT / f'{m}_g.png', f'{m}_g.dds')
        lines.append(f'mat {m} diffuse={d} normal={n} glow={g} emit=1,1,1 emitmult={emit} spec={spec} gloss={gloss}')
    jf = OUT / f'{name}.job'; jf.write_text('\n'.join(lines) + '\n')
    r = subprocess.run([str(E.TP.TOOLS / 'modelconv'), str(jf)], capture_output=True, text=True)
    print(name, '|', (r.stdout.strip() or r.stderr.strip())[-160:])
    if r.returncode: raise SystemExit('modelconv failed: ' + name)
    p = E.MESHD / 'egg' / f'{name}.nif'
    subprocess.run([str(E.TP.TOOLS / 'fxbreathe'), str(p), '4'], capture_output=True)
    return p


# ------------------------------------------------------------------------------------------------ the pieces
# (each picture's top ellipse measured on it: cx, top of the back rim, bottom of the front rim, half-width; the wall's picture rows)
def persp_disc(img, e1, e2, n=2048):
    """a round top unstretched with the view's perspective: two of its circles seen as ellipses e = (rho, cx, cy, a, b) - the nearer
    side of a bigger circle sits lower in the picture - every circle between and beyond read on the ellipse their trend gives"""
    t = (np.arange(n) + 0.5) / n * 2 - 1
    U, V = np.meshgrid(t, t)
    rho = np.sqrt(U * U + V * V) + 1e-6
    k = (rho - e1[0]) / (e2[0] - e1[0])
    cx = e1[1] + (e2[1] - e1[1]) * k; cy = e1[2] + (e2[2] - e1[2]) * k
    ka = e1[3] / e1[0] + (e2[3] / e2[0] - e1[3] / e1[0]) * k; kb = e1[4] / e1[0] + (e2[4] / e2[0] - e1[4] / e1[0]) * k
    return sample(img, cx + ka * U, cy + kb * V)


def fill_out(img, m):
    """every pixel outside the piece given the nearest texel of the piece (a stretched read past its edge samples stone, never black)"""
    from scipy import ndimage as nd
    idx = nd.distance_transform_edt(m == 0, return_distances=False, return_indices=True)
    return img[idx[0], idx[1]]


def build_spellring(R=200.0):
    """the spell ring: a low round platform. (round 2: "the drawing is at an angle, and all of the runes and the dragon symbol are not
    centered with the stone") its top is unstretched about the carving's own centre - the four pointed marks of the inner ring at
    (640,153) (400,280) (887,280) (640,453) give its centre and its foreshortening - so the rings come out round and in the middle of
    the stone; past the picture's stone edge the nearest stone is carried out"""
    import eggpieces as E
    img, m = load('egg_spellring_clean')
    cx, cy = 642.0, 294.0
    ratio = 150.0 / 243.0                             # (the carving's own height / width: the view's foreshortening)
    a = 554.0; b = a * ratio
    cos_el = math.sqrt(1 - ratio ** 2)
    wall = 66.0
    Hw = wall / cos_el / a * R
    gl = E.light_of(dict(pic='egg_spellring', glow='sat', carve=dict(quad=[(500, 200), (785, 200), (785, 390), (500, 390)])), img, m)
    dq = [(496, 204), (788, 204), (788, 384), (496, 384)]    # (our dragon on the centre disc, flattened as the picture sees it)
    imgc, dm = E.carve_dragon(img, dq, 0.7)
    gl = np.maximum(gl, E.dragon_light(dm)[..., None] * np.array([0.35, 0.70, 1.0], np.float32) * 0.9)
    imgf = fill_out(imgc, m)
    # (the carving's two rings measured on the picture - the inner one through its four pointed marks, the outer one of the runes:
    #  the bigger ring's middle sits lower, the picture's perspective)
    e1 = (243.0 / 554.0, 642.0, 303.0, 243.0, 150.0)
    e2 = (480.0 / 554.0, 640.0, 340.0, 480.0, 260.0)
    top = persp_disc(imgf, e1, e2, 2048)
    topg = persp_disc((gl * 255).astype(np.uint8), e1, e2, 2048).astype(np.float32) / 255
    # (the stone's own rim, past the outer runes: the picture shows it whole only at the left and right sides - at the back it is cut
    #  off and at the front it is the wall - so the rim all round is read from the sides, swung round in mirrored lengths)
    n = 2048; t = (np.arange(n) + 0.5) / n * 2 - 1; U, Vv = np.meshgrid(t, t)
    rho = np.sqrt(U * U + Vv * Vv); phi = np.arctan2(U, -Vv)
    # (a patch of the plain stone between the inner circle and the middle ring, tiled mirrored round the rim in its own polar frame)
    P = 70
    gm = cv2.GaussianBlur(np.abs(cv2.Laplacian(cv2.cvtColor(top, cv2.COLOR_RGB2GRAY).astype(np.float32), cv2.CV_32F, ksize=5)), (0, 0), 6)
    best = None
    for rr in np.linspace(0.47, 0.53, 4):
        for pa in np.linspace(0, 2 * math.pi, 48, endpoint=False):
            px, py = int((1 + rr * math.sin(pa)) / 2 * n), int((1 - rr * math.cos(pa)) / 2 * n)
            e = float(gm[py - P:py + P, px - P:px + P].mean())
            if best is None or e < best[0]: best = (e, px, py)
    _, px, py = best
    patch = top[py - P:py + P, px - P:px + P]
    tile = np.concatenate([np.concatenate([patch, patch[:, ::-1]], 1), np.concatenate([patch[::-1], patch[::-1, ::-1]], 1)], 0)
    th = tile.shape[0]
    arc = (phi + math.pi) * rho * n / 2                                   # (texels along the rim)
    rad = (1 - rho) * n / 2                                               # (texels in from the edge)
    rimtex = tile[(rad.astype(int) % th), (arc.astype(int) % th)]
    w = np.clip((rho - 0.92) / 0.04, 0, 1)[..., None]
    top = (top * (1 - w) + rimtex * w).astype(np.uint8)
    topg = topg * (1 - w)
    # (Dec 18, his round-2 note: "Three of the runes in the spell ring aren't drawn to be glowing" - his picture's light left some dark
    # and frayed the rest with its drawn flame) every rune of the outer band lit evenly from the carving itself: its bright strokes in
    # the band, the ring lines left out, in the picture's blue
    # (Dec 18, round 3: the top-hat still missed runes on the left and right, where the picture saw them side-on) each rune its own bright
    # carving against the stone round it, closed and cleaned; the band's ring lines (long thin arcs at one radius) and crack specks left out
    lum = cv2.cvtColor(top, cv2.COLOR_RGB2GRAY).astype(np.float32)
    dlum = lum - cv2.GaussianBlur(lum, (0, 0), 18)
    band = ((rho > 0.605) & (rho < 0.80))
    strokes = ((dlum > 14) & band).astype(np.uint8)
    strokes = cv2.morphologyEx(strokes, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
    strokes = cv2.morphologyEx(strokes, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    k_, lab, st, _ = cv2.connectedComponentsWithStats(strokes)
    for i in range(1, k_):
        mk = lab == i
        span = float(np.ptp(phi[mk])); span = span if span < math.pi else 2 * math.pi - span
        rr = rho[mk]
        arc = (rr.std() < 0.008 and span > 0.12) or (span * 0.7 > float(np.ptp(rr)) and rr.mean() < 0.64)
        if st[i, cv2.CC_STAT_AREA] < 350 or max(st[i, cv2.CC_STAT_WIDTH], st[i, cv2.CC_STAT_HEIGHT]) > 0.16 * n or dlum[mk].mean() < 24 or arc:
            strokes[mk] = 0
    runeg = cv2.GaussianBlur(strokes.astype(np.float32), (0, 0), 1.6)
    runeg = np.clip(runeg * 1.3, 0, 1)[..., None] * np.array([0.35, 0.70, 1.0], np.float32)
    inner = (rho < 0.585)[..., None]
    topg = np.where(inner, topg, 0) + runeg * (1 - inner)
    maps('spellring', top, topg, 1.0)
    side = wall_tex(imgf, 632.0, 348.0, 554.0, 291.0, 554.0, wall, 2048, 128)
    maps('spellring_side', side, None, 1.4)
    M = Mesh()
    V, UV, F = annulus(96, 12, 0.0, R, Hw, lambda x, y: (0.5 + x / (2 * R), 0.5 + y / (2 * R)))
    M.add('spellring', V, UV, F)
    nu, nv = 96, 2
    V, UV, F = ring_surface(nu, nv, lambda i, j: (R * math.sin(i / nu * 2 * math.pi), -R * math.cos(i / nu * 2 * math.pi), Hw * (1 - j / nv)),
                            lambda i, j: (i / nu, 1 - j / nv))
    M.add('spellring_side', V, UV, F)
    V, UV, F = annulus(96, 4, 0.0, R, 0.0, lambda x, y: (0.5 + x / (2 * R), 0.5 + y / (2 * R)))
    M.add('spellring_side', V, UV, [(a_, c_, b_) for a_, b_, c_ in F])
    M.write(OUT / 'spellring.obj', 'spellring')
    return nif('spellring', ['spellring', 'spellring_side'], True, 1.6)


def lab_match(img, ref, m_img, m_ref):
    """(the clean brass came back pale) its colour laid back to his original's: each Lab channel's mean and spread matched"""
    a = cv2.cvtColor(img, cv2.COLOR_RGB2LAB).astype(np.float32); b = cv2.cvtColor(ref, cv2.COLOR_RGB2LAB).astype(np.float32)
    for c in range(3):
        sa, sb = a[..., c][m_img > 0], b[..., c][m_ref > 0]
        a[..., c] = (a[..., c] - sa.mean()) / (sa.std() + 1e-3) * sb.std() + sb.mean()
    return cv2.cvtColor(np.clip(a, 0, 255).astype(np.uint8), cv2.COLOR_LAB2RGB)


def lerp_disc(img, outer, inner, rho_i, n=2048):
    """a ring's top face unstretched: from the inner rim's ellipse (rho_i of the way out) to the outer's, each ring of the texture read
    on the ellipse between them"""
    t = (np.arange(n) + 0.5) / n * 2 - 1
    U, V = np.meshgrid(t, t)
    rho = np.sqrt(U * U + V * V) + 1e-6
    k = np.clip((rho - rho_i) / (1 - rho_i), 0, 1)
    cx = inner[0] + (outer[0] - inner[0]) * k; cy = inner[1] + (outer[1] - inner[1]) * k
    ax = inner[2] + (outer[2] - inner[2]) * k; bx = inner[3] + (outer[3] - inner[3]) * k
    # (the ellipse whose rim this ring of the texture is: rho itself scaled to it)
    s = np.where(rho >= rho_i, 1.0, rho / rho_i)
    return sample(img, cx + ax * s * U / rho, cy + bx * s * V / rho)


def build_brassfitting(R=12.0):
    """the Dwemer brass fitting: a thick ring - its top the picture's toothed rim, its outer wall the key-pattern band and clamps, its
    inner wall the gear panels the picture sees inside"""
    img, m = load('egg_brassfitting_clean')
    org = np.asarray(Image.open(REF / 'egg_brassfitting.png').convert('RGB'))
    mo = (cv2.GaussianBlur(org.max(-1).astype(np.float32), (0, 0), 1.5) > 12).astype(np.uint8)
    g_ = org.astype(np.float32); green = (g_[..., 1] - np.maximum(g_[..., 0], g_[..., 2])) > 18
    img = lab_match(img, org, m, mo & ~green)
    img = cv2.inpaint(img, (1 - cv2.erode(m, np.ones((5, 5), np.uint8))).astype(np.uint8), 7, cv2.INPAINT_TELEA)   # (no backdrop at its edges)
    outer = (632.0, 262.0, 492.0, 218.0)
    inner = (632.0, 226.0, 330.0, 104.0)
    rho_i = 0.68
    top = lerp_disc(img, outer, inner, rho_i, 2048)
    maps('brassfitting', top, None, 1.6, 0.45)
    cos_el = math.sqrt(1 - (outer[3] / outer[2]) ** 2)
    wall_px = 200.0
    side = wall_tex(img, outer[0], outer[1], outer[2], outer[3], outer[2], wall_px, 2048, 512)
    maps('brassfitting_side', side, None, 1.6, 0.45)
    inw = wall_tex(img, inner[0], inner[1], inner[2], inner[3], inner[2], 140.0, 2048, 384, inner=True)
    # (his original's green light inside the ring, as a faint glow on the inner wall)
    glow_in = np.zeros(inw.shape, np.float32); glow_in[..., 1] = 0.0
    orgw = wall_tex(org, inner[0], inner[1], inner[2], inner[3], inner[2], 140.0, 2048, 384, inner=True).astype(np.float32) / 255
    gi = np.clip((orgw[..., 1] - np.maximum(orgw[..., 0], orgw[..., 2]) - 0.05) / 0.25, 0, 1)
    glow_in = cv2.GaussianBlur(gi, (0, 0), 3)[..., None] * np.array([0.25, 1.0, 0.35], np.float32) * 0.8
    maps('brassfitting_in', inw, glow_in, 1.6, 0.45)
    Hw = wall_px / cos_el / outer[2] * R
    Ri = R * rho_i
    # (the teeth, clamps, key pattern and gears raised as real shape, from the picture's depth)
    Hf = cv2.GaussianBlur(relief_field('brassfitting', img, m, 8.0, 0.15), (0, 0), 1.2)
    Htop = lerp_disc(Hf, outer, inner, rho_i, 1024)
    Hside = wall_tex(Hf, outer[0], outer[1], outer[2], outer[3], outer[2], wall_px, 1024, 256)
    Hin = wall_tex(Hf, inner[0], inner[1], inner[2], inner[3], inner[2], 140.0, 1024, 192, inner=True)
    M = Mesh()
    V, UV, F = annulus_relief(256, 16, Ri, R, Hw, cv2.GaussianBlur(Htop, (0, 0), 6), R * 0.004, 0.1)   # (round 3: low - the teeth are blocks of their own)
    M.add('brassfitting', V, UV, F)
    # (Dec 18, round 3: "some of the textures look stretched and it doesn't look like what's in the reference image") the teeth, the clamps
    # and the raised band all wear a brass tile cut from his picture's own plain brass (each face its whole tile, never a few texels
    # stretched across it); the band between the two rows of teeth a real rounded rib, as in his picture
    # (the tile: his brass's own colour and its fine hammered grain - from the picture's plain band - over a soft wear, seamless)
    band_ = img[430:452, 520:660].astype(np.float32)
    sf_ = side.reshape(-1, 3).astype(np.float32); sl_ = sf_.mean(1)
    col_ = sf_[(sl_ > np.percentile(sl_, 55)) & (sl_ < np.percentile(sl_, 85))].mean(0)   # (the walls' own lit gold, so the parts match them)
    hp = band_.mean(-1) - cv2.GaussianBlur(band_.mean(-1), (0, 0), 3)
    sd_ = float(hp.std())
    f1 = TS.fbm(512, 512, 31, 5, 20); f2 = TS.fbm(512, 512, 32, 3, 12)
    rng_ = np.random.default_rng(5)
    dents = cv2.GaussianBlur(rng_.standard_normal((512, 512)).astype(np.float32), (0, 0), 3.0); dents /= dents.std()
    grain = cv2.GaussianBlur(rng_.standard_normal((512, 512)).astype(np.float32), (0, 0), 0.8); grain /= grain.std()
    uu = np.minimum(np.arange(512), 511 - np.arange(512)) / 511.0
    edge_ = np.clip(np.minimum(uu[None, :], uu[:, None]) / 0.06, 0, 1)        # (each face's own worn, darker edge: it reads as a block)
    lumv = (1.0 + 0.10 * (f1 - 0.5) + 0.07 * dents + 0.05 * grain) * (0.72 + 0.28 * edge_)
    tl = np.clip(col_[None, None, :] * lumv[..., None], 0, 255).astype(np.uint8)
    maps('brassfitting_part', tl, None, 1.6, 0.45)
    Rm, rb = (R + Ri) / 2, (R - Ri) * 0.17
    nu_, nv_ = 256, 10
    Vb, UVb, Fb = [], [], []
    for i in range(nu_ + 1):
        ph = i / nu_ * 2 * math.pi
        for j in range(nv_ + 1):
            a_ = j / nv_ * math.pi
            rr_ = Rm + rb * math.cos(a_); zz_ = Hw - rb * 0.25 + rb * 0.85 * math.sin(a_)
            Vb.append((rr_ * math.sin(ph), -rr_ * math.cos(ph), zz_)); UVb.append((i / nu_ * 40, j / nv_))
    w_ = nv_ + 1
    for i in range(nu_):
        for j in range(nv_):
            a0, b0, c0, d0 = i * w_ + j, i * w_ + j + 1, (i + 1) * w_ + j, (i + 1) * w_ + j + 1
            Fb += [(a0, b0, c0), (b0, d0, c0)]
    M.add('brassfitting_part', Vb, UVb, Fb)
    # (the toothed rims as real teeth: an outer row and an inner row of small brass blocks, and four clamps over the edge)
    def patch(UV_, u0, v0, sz=0.035):
        return [(u0 + uu * sz, v0 + vv * sz) for uu, vv in UV_]
    for rr, cnt, tw, td, th in [(R * 0.93, 72, R * 0.042, R * 0.09, R * 0.075), (Ri * 1.06, 52, R * 0.04, R * 0.08, R * 0.065)]:
        for k in range(cnt):
            ph = (k + 0.5) / cnt * 2 * math.pi
            V, UV, F = box(rr * math.sin(ph), -rr * math.cos(ph), Hw - 0.05, tw, td, th, ph)
            M.add('brassfitting_part', V, [(u * 0.25, v * 0.25) for u, v in UV], F)
    for k in range(4):
        ph = math.pi / 4 + k * math.pi / 2
        rc = (R + Ri) / 2
        V, UV, F = box(rc * math.sin(ph), -rc * math.cos(ph), Hw - 0.05, R * 0.2, (R - Ri) * 1.12, R * 0.11, ph)
        M.add('brassfitting_part', V, UV, F)
        V, UV, F = box(R * 1.02 * math.sin(ph), -R * 1.02 * math.cos(ph), Hw * 0.1, R * 0.2, R * 0.07, Hw * 0.98, ph)
        M.add('brassfitting_part', V, UV, F)
        # (its round boss on the outer plate: a short disc standing out of it, as his picture's)
        ro, bz, br, bt = R * 1.055, Hw * 0.55, R * 0.065, R * 0.03
        out_ = np.array([math.sin(ph), -math.cos(ph), 0.0]); tg_ = np.array([math.cos(ph), math.sin(ph), 0.0]); up_ = np.array([0, 0, 1.0])
        c0 = out_ * ro + up_ * bz
        Vd, UVd, Fd = [], [], []
        nseg = 32
        for q in range(nseg + 1):
            t_ = q / nseg * 2 * math.pi
            e_ = tg_ * math.cos(t_) + up_ * math.sin(t_)
            for k_, (rr2, dd) in enumerate(((br, 0.0), (br, bt), (br * 0.92, bt * 1.25), (0.0, bt * 1.25))):
                Vd.append(tuple(c0 + e_ * rr2 + out_ * dd)); UVd.append((0.5 + 0.5 * math.cos(t_) * rr2 / br, 0.5 + 0.5 * math.sin(t_) * rr2 / br))
        for q in range(nseg):
            for k_ in range(3):
                a0, b0, c1, d0 = q * 4 + k_, q * 4 + k_ + 1, (q + 1) * 4 + k_, (q + 1) * 4 + k_ + 1
                Fd += [(a0, c1, b0), (b0, c1, d0)]
        M.add('brassfitting_part', Vd, UVd, Fd)
    V, UV, F = wall_relief(512, 96, R, Hw, 0.0, Hside, R * 0.05, False, 0.06)
    M.add('brassfitting_side', V, UV, F)
    V, UV, F = wall_relief(384, 64, Ri, Hw, 0.0, Hin, R * 0.03, True, 0.08)
    M.add('brassfitting_in', V, UV, [(a_, c_, b_) for a_, b_, c_ in F])
    V, UV, F = annulus(128, 2, Ri, R, 0.0, lambda x, y: (0.5 + x / (2 * R), 0.5 + y / (2 * R)))
    M.add('brassfitting', V, UV, [(a_, c_, b_) for a_, b_, c_ in F])
    M.write(OUT / 'brassfitting.obj', 'brassfitting')
    return nif('brassfitting', ['brassfitting', 'brassfitting_side', 'brassfitting_in', 'brassfitting_part'], True, 1.3, 0.45, 48)


def box(cx, cy, z0, w, d, h, ang):
    """a block (the basin's feet): w across, d deep, h tall, turned ang about z; uv per face 0..1"""
    ca, sa = math.cos(ang), math.sin(ang)
    def P(x, y, z): return (cx + x * ca - y * sa, cy + x * sa + y * ca, z)
    hw, hd = w / 2, d / 2
    V, UV, F = [], [], []
    faces = [((-hw, -hd), (hw, -hd)), ((hw, -hd), (hw, hd)), ((hw, hd), (-hw, hd)), ((-hw, hd), (-hw, -hd))]
    for (x0, y0), (x1, y1) in faces:
        o = len(V)
        V += [P(x0, y0, z0 + h), P(x1, y1, z0 + h), P(x1, y1, z0), P(x0, y0, z0)]; UV += [(0, 1), (1, 1), (1, 0), (0, 0)]
        F += [(o, o + 2, o + 1), (o, o + 3, o + 2)]
    o = len(V); V += [P(-hw, -hd, z0 + h), P(hw, -hd, z0 + h), P(hw, hd, z0 + h), P(-hw, hd, z0 + h)]; UV += [(0, 0), (1, 0), (1, 1), (0, 1)]
    F += [(o, o + 1, o + 2), (o, o + 2, o + 3)]
    return V, UV, F


def water_tex(n=1024, seed=7):
    """still dark water: deep blue-black with slow ripple light"""
    r = np.random.default_rng(seed)
    f = TS.fbm(n, n, seed, 5, 96)
    rip = np.sin(np.linspace(0, 40 * math.pi, n))[None] * 0.5 + np.sin(np.linspace(0, 27 * math.pi, n))[:, None] * 0.5
    l = 0.06 + 0.035 * f + 0.012 * rip
    rgb = np.stack([l * 0.75, l * 0.9, l * 1.15], -1)
    return (np.clip(rgb, 0, 1) * 255).astype(np.uint8)


def build_quenchstone(R=80.0):
    """the quench stone: a stone basin of dark water - its wall the picture's knotwork, carved dragons and panel (our winged dragon cut
    in it, lit gold as Skyrim's emblem was in his picture), its rim the picture's mossy lip, four feet"""
    import eggpieces as E
    img, m = load('egg_quenchstone_clean')
    dq = [(745, 362), (856, 354), (861, 516), (752, 526)]
    imgc, dm = E.carve_dragon(img, dq, 0.75)
    gl = (E.dragon_light(dm)[..., None] * np.array([1.0, 0.62, 0.16], np.float32) * 0.95)
    outer = (621.0, 268.0, 488.0, 88.0); inner = (635.0, 268.0, 395.0, 71.0)
    rho_i = inner[2] / outer[2]
    wall_px = 245.0
    cos_el = math.sqrt(1 - (outer[3] / outer[2]) ** 2)
    Hw = wall_px / cos_el / outer[2] * R
    top = lerp_disc(imgc, outer, inner, rho_i, 2048)
    maps('quenchstone', top, None, 1.4)
    side = wall_tex(imgc, outer[0], outer[1], outer[2], outer[3], outer[2], wall_px, 2048, 768)
    sideg = wall_tex((gl * 255).astype(np.uint8), outer[0], outer[1], outer[2], outer[3], outer[2], wall_px, 2048, 768).astype(np.float32) / 255
    maps('quenchstone_side', side, sideg, 1.4)
    inw = wall_tex(img, inner[0], inner[1], inner[2], inner[3], inner[2], 120.0, 2048, 256, inner=True)
    maps('quenchstone_in', inw, None, 1.2)
    maps('quenchstone_water', water_tex(), None, 0.3, 0.55)
    Ri = R * rho_i
    Hf = relief_field('quenchstone', imgc, m, 10.0)
    Htop = lerp_disc(Hf, outer, inner, rho_i, 1024)
    Hside = wall_tex(Hf, outer[0], outer[1], outer[2], outer[3], outer[2], wall_px, 1024, 384)
    # (the feet the rim's own mossy stone, tiled at its true size - not a stretched crop)
    pt = top[96:224, 960:1088]
    pt = np.concatenate([np.concatenate([pt, pt[:, ::-1]], 1), np.concatenate([pt[::-1], pt[::-1, ::-1]], 1)], 0)
    pt = np.clip(pt.astype(np.float32) * (side.reshape(-1, 3).mean(0) / (pt.reshape(-1, 3).mean(0) + 1)), 0, 255).astype(np.uint8)
    maps('quenchstone_foot', pt, None, 1.4)
    M = Mesh()
    V, UV, F = annulus_relief(384, 24, Ri, R, Hw, Htop, R * 0.025, 0.1)
    M.add('quenchstone', V, UV, F)
    V, UV, F = wall_relief(440, 128, R, Hw, 0.0, Hside, R * 0.035, False, 0.03)
    M.add('quenchstone_side', V, UV, F)
    nu = 128
    dep = Hw * 0.75
    V, UV, F = ring_surface(nu, 3, lambda i, j: (Ri * math.sin(i / nu * 2 * math.pi), -Ri * math.cos(i / nu * 2 * math.pi), Hw - dep * j / 3),
                            lambda i, j: (i / nu, 1 - j / 3))
    M.add('quenchstone_in', V, UV, [(a_, c_, b_) for a_, b_, c_ in F])
    V, UV, F = annulus(64, 3, 0.0, Ri, Hw * 0.72, lambda x, y: (0.5 + x / (2 * Ri), 0.5 + y / (2 * Ri)))
    M.add('quenchstone_water', V, UV, F)
    V, UV, F = annulus(96, 2, 0.0, R, 0.0, lambda x, y: (0.5 + x / (2 * R), 0.5 + y / (2 * R)))
    M.add('quenchstone_in', V, UV, [(a_, c_, b_) for a_, b_, c_ in F])
    S = 22.0                                                   # (world units one tile of the foot stone covers)
    for k in range(4):
        ang = math.pi / 4 + k * math.pi / 2
        w_, d_, h_ = R * 0.34, R * 0.30, Hw * 0.36
        V, UV, F = box(R * 1.0 * math.sin(ang), -R * 1.0 * math.cos(ang), -Hw * 0.12, w_, d_, h_, ang)
        dims = [(w_, h_), (d_, h_), (w_, h_), (d_, h_), (w_, d_)]
        UV = [(uu * dims[q // 4][0] / S + 0.13 * k, vv * dims[q // 4][1] / S + 0.21 * k) for q, (uu, vv) in enumerate(UV)]
        M.add('quenchstone_foot', V, UV, F)
    M.write(OUT / 'quenchstone.obj', 'quenchstone')
    return nif('quenchstone', ['quenchstone', 'quenchstone_side', 'quenchstone_in', 'quenchstone_water', 'quenchstone_foot'], True, 1.6)


def build_brazier(R=34.0):
    """the brew brazier: an iron bowl turned on a lathe from the picture's outline (its knotwork band, spirals, rivets and rings), three
    clawed legs cut from the picture's front leg and set round it, dark coals in the bowl. Its hanging bottles and herbs: his clean
    picture's own, cut out and hung from the rim's rings"""
    import altarstones as AS, eggpieces as E
    img, m = load('egg_brazier_bowl')
    cx, a, ytop, yfront = 620.0, 290.0, 112.0, 200.0
    cy, b = (ytop + yfront) / 2, (yfront - ytop) / 2
    cos_el = math.sqrt(1 - (b / a) ** 2)
    k = R / a                                     # (world units per picture pixel across)
    # the bowl's outline: half-width at each silhouette row (the level whose rim ellipse's widest point sits on that row)
    prof_pts = np.array([(cy, 290), (230, 288), (270, 278), (310, 258), (350, 226), (385, 188), (415, 140), (435, 88), (446, 30), (448, 0)], np.float64)
    nv = 40
    ys = np.interp(np.linspace(0, 1, nv + 1), np.linspace(0, 1, len(prof_pts)), prof_pts[:, 0])
    ys = np.linspace(cy, 448, nv + 1)
    rs = np.interp(ys, prof_pts[:, 0], prof_pts[:, 1])
    zs = -(ys - cy) / cos_el * k
    # the dragon on the bowl's front, where the front panel's spirals are
    imgc, dm = E.carve_dragon(img, [(575, 262), (665, 262), (665, 345), (575, 345)], 0.7)
    rowsv = (ys[:-1] + ys[1:]) / 2
    tex = wall_tex(imgc, cx, cy, a, b, a, 0, 2048, 1024, prof=(np.interp(np.linspace(cy, 448, 1024), ys, rs) / a, np.linspace(cy, 448, 1024) - cy))
    maps('brazier', tex, None, 1.6, 0.35)
    # inside: the back of the bowl the picture sees, darkening to coals at the bottom with a faint ember glow
    inn = wall_tex(img, cx, cy, a * 0.94, b * 0.94, a * 0.94, 70.0, 2048, 512, inner=True)
    fall = np.linspace(1, 0.25, 512)[:, None, None]
    inn = (inn.astype(np.float32) * fall).astype(np.uint8)
    ember = TS.fbm(512, 2048, 11, 5, 24)
    eg = (np.clip((ember - 0.35) * 3, 0, 1) * np.clip((np.arange(512)[:, None] / 512 - 0.6) / 0.4, 0, 1))[..., None] * np.array([1.0, 0.42, 0.10], np.float32) * 0.8
    maps('brazier_in', inn, eg, 1.2, 0.2)
    M = Mesh()
    nu = 96
    def bowl(i, j, s=1.0, dz=0.0):
        ph = i / nu * 2 * math.pi; r = rs[j] * k * s
        return (r * math.sin(ph), -r * math.cos(ph), zs[j] + dz)
    V, UV, F = ring_surface(nu, nv, lambda i, j: bowl(i, j), lambda i, j: (i / nu, 1 - j / nv))
    M.add('brazier', V, UV, F)
    V, UV, F = ring_surface(nu, nv, lambda i, j: bowl(i, j, 0.94, 1.2 * (j > 0)), lambda i, j: (i / nu, 1 - j / nv))
    M.add('brazier_in', V, UV, [(a_, c_, b_) for a_, b_, c_ in F])
    V, UV, F = annulus(nu, 1, rs[0] * k * 0.94, rs[0] * k, zs[0], lambda x, y: (0.5, 0.02))
    M.add('brazier', V, UV, F)
    # (Dec 18, round 3 - his pick "Real 3D clawed legs": the cut-out legs were at the wrong angle, didn't meet the bowl and their claws
    # looked wrong) three modelled legs: each a round iron limb growing out of the bowl's underside, arching out and down (splayed as in
    # his picture), knuckle rings down it, ending in a clawed foot - three talons forward and a spur behind - on the ground. Their iron
    # a tile cut from his picture's own leg (its scales), never stretched
    lm = m.copy(); lm[:398] = 0; lm[:, :300] = 0; lm[:, 520:] = 0
    n_, lab, st, _ = cv2.connectedComponentsWithStats(lm); lm = (lab == 1 + st[1:, 4].argmax()).astype(np.uint8)
    ly, lx = np.nonzero(lm)
    cyl, cxl = int(np.median(ly)), int(np.median(lx))
    tl = img[cyl - 28:cyl + 28, cxl - 14:cxl + 14]
    tl = np.concatenate([np.concatenate([tl, tl[:, ::-1]], 1), np.concatenate([tl[::-1], tl[::-1, ::-1]], 1)], 0)
    tl = cv2.resize(tl, (256, 512), interpolation=cv2.INTER_CUBIC)
    maps('brazier_leg', tl, None, 1.4, 0.35)
    Rmax = float(rs.max() * k); D = float(zs[0] - zs[-1])
    jat = int(np.argmin(np.abs(rs * k - Rmax * 0.62)))
    ra, za = float(rs[jat] * k) * 0.93, float(zs[jat])
    zg = float(zs[-1]) - 0.72 * D                                   # (the ground: the legs about as tall as the bowl is deep)
    Pc = [np.array([ra, za]), np.array([ra + 0.34 * Rmax, za - 0.10 * D]), np.array([ra + 0.40 * Rmax, zg + 0.45 * D]), np.array([ra + 0.30 * Rmax, zg + 0.10 * Rmax])]
    bez = lambda t: (1 - t) ** 3 * Pc[0] + 3 * (1 - t) ** 2 * t * Pc[1] + 3 * (1 - t) * t ** 2 * Pc[2] + t ** 3 * Pc[3]
    def tube(path, radii, nr=16, uv_len=1.0):
        """a round tube along path (N x 3) with radius per point; frames carried along it (no twist)"""
        V_, UV_, F_ = [], [], []
        T = np.gradient(path, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)
        ref = np.array([0.0, 0.0, 1.0]) if abs(T[0][2]) < 0.9 else np.array([1.0, 0.0, 0.0])
        Nn = np.cross(T[0], ref); Nn /= np.linalg.norm(Nn)
        acc = 0.0
        for i, (P, t_, r_) in enumerate(zip(path, T, radii)):
            Nn = Nn - t_ * Nn.dot(t_); Nn /= np.linalg.norm(Nn) + 1e-9; Bn = np.cross(t_, Nn)
            if i: acc += float(np.linalg.norm(path[i] - path[i - 1]))
            for j in range(nr + 1):
                a_ = j / nr * 2 * math.pi
                V_.append(tuple(P + (Nn * math.cos(a_) + Bn * math.sin(a_)) * r_)); UV_.append((j / nr, acc / uv_len))
        w_ = nr + 1
        for i in range(len(path) - 1):
            for j in range(nr):
                a0, b0, c0, d0 = i * w_ + j, i * w_ + j + 1, (i + 1) * w_ + j, (i + 1) * w_ + j + 1
                F_ += [(a0, c0, b0), (b0, c0, d0)]
        o = len(V_); V_.append(tuple(path[-1] + T[-1] * radii[-1] * 0.3)); UV_.append((0.5, acc / uv_len))   # (a round cap at the end)
        last = (len(path) - 1) * w_
        F_ += [(last + j, o, last + j + 1) for j in range(nr)]
        return V_, UV_, F_
    for li in range(3):
        ph = math.pi / 3 + li * 2 * math.pi / 3                     # (one at the back, two at the front corners, as his picture's)
        rad = np.array([math.sin(ph), -math.cos(ph), 0.0]); up = np.array([0, 0, 1.0])
        to3 = lambda q: rad * q[0] + up * q[1]
        ts = np.linspace(0, 1, 40)
        path = np.array([to3(bez(t)) for t in ts])
        r0, r1 = 0.14 * Rmax, 0.09 * Rmax
        radii = []
        for t in ts:
            base = r0 + (r1 - r0) * t
            knuck = 0.012 * Rmax * sum(math.exp(-((t - c) / 0.025) ** 2) for c in (0.18, 0.42, 0.66))   # (knuckle rings down it)
            radii.append(base + knuck + (0.05 * Rmax * math.exp(-(t / 0.08) ** 2)))                    # (flared where it meets the bowl)
        V, UV, F = tube(path, radii, 18, 2 * math.pi * r0)
        M.add('brazier_leg', V, UV, F)
        # the foot: three talons spread forward and a spur behind, each curling down to a point on the ground
        foot = path[-1].copy(); foot[2] = zg + 0.05 * Rmax
        tan = np.array([math.cos(ph), math.sin(ph), 0.0])
        for ang, ln in ((-0.6, 0.40), (0.0, 0.46), (0.6, 0.40), (math.pi, 0.24)):
            dirv = rad * math.cos(ang) + tan * math.sin(ang)
            L_ = ln * Rmax
            tt = np.linspace(0, 1, 18)
            tpath = np.array([foot + dirv * L_ * t + up * (0.07 * Rmax * (1 - t) ** 1.5 - 0.05 * Rmax * t * t) for t in tt])
            tpath[:, 2] = np.maximum(tpath[:, 2], zg)
            trad = [0.065 * Rmax * (1 - t) ** 0.8 + 0.002 for t in tt]
            V, UV, F = tube(tpath, trad, 10, 2 * math.pi * r0)
            M.add('brazier_leg', V, UV, F)
    # the hanging bottles, bag and herbs: what differs between his clean picture and the bowl-only one, each piece its own card with depth
    ia = np.asarray(Image.open(REF / 'egg_brazier_clean.png').convert('RGB'))
    d = np.abs(ia.astype(np.float32) - img.astype(np.float32)).max(-1)
    im = (cv2.GaussianBlur(d, (0, 0), 2) > 40).astype(np.uint8)
    im = cv2.morphologyEx(im, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)); im = cv2.morphologyEx(im, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    im[400:, 420:480] = 0; im[400:, 780:830] = 0                          # (bits of the leg tops that differ a little)
    # (each bottle, bag and bundle its own card - a wide card standing off the round bowl would float clear of it: split at the gaps
    #  between them in his picture, left to right)
    cuts = [0, 332, 412, 446, 505, 700, 876, 906, 962, 1280]
    lab = np.zeros(im.shape, np.int32)
    for q in range(len(cuts) - 1): lab[:, cuts[q]:cuts[q + 1]] = q + 1
    lab = lab * (im > 0)
    n_ = len(cuts); st = np.zeros((n_, 5), np.int64)
    for i in range(1, n_):
        cm_ = (lab == i).astype(np.uint8)
        if cm_.any():   # (only its biggest piece - stray specks left out)
            nn, ll, ss, _ = cv2.connectedComponentsWithStats(cm_); keep = 1 + ss[1:, 4].argmax()
            lab[(lab == i) & (ll != keep)] = 0; st[i, 4] = int(ss[keep, 4])
    mats = ['brazier', 'brazier_in', 'brazier_leg']
    items = [i for i in range(1, n_) if st[i, 4] > 900]
    # (Dec 18, his round-2 note: "remove all of the trinkets that are hanging on the bowl because they're not connected ... they look like
    # they're floating") none hung now
    items = []
    for q, i in enumerate(items):
        cm = (lab == i).astype(np.uint8)
        yy, xx = np.nonzero(cm)
        nm = f'brazier_item{q}'
        hgt = float((yy.max() - yy.min()) / cos_el * k)
        sl = np.zeros(ia.shape, np.float32)
        f = ia.astype(np.float32) / 255; sat = f.max(-1) - f.min(-1)
        sl = f * (np.clip((sat - 0.35) / 0.3, 0, 1) * cm)[..., None] * 0.35       # (the liquids in the bottles a little lit)
        ER.build(nm, ia, cm, E.depth_of('brazier', ia), sl, hgt, texh=1024, profile='round', kz=0.6, detail=0.04, pad=12)
        IV, IT, IF = E.TP.read_obj(OUT / f'{nm}.obj')
        IV = IV.copy(); IV[:, 0] -= (IV[:, 0].max() + IV[:, 0].min()) / 2; IV[:, 2] -= IV[:, 2].max()
        xc = float(xx.mean()); s_ = float(np.clip((xc - cx) / a, -0.97, 0.97)); ph = math.asin(s_)
        ztop = -(yy.min() - cy) / cos_el * k
        yrow = int(np.clip(yy.min() + 30, cy, 448)); rb = float(np.interp(yrow, ys, rs)) * k + 1.2
        rad = np.array([math.sin(ph), -math.cos(ph)]); tan = np.array([math.cos(ph), math.sin(ph)])
        Q = np.stack([IV[:, 0] * tan[0] + IV[:, 1] * rad[0] * -1, IV[:, 0] * tan[1] + IV[:, 1] * rad[1] * -1, IV[:, 2] + ztop], 1)
        Q[:, :2] += rad * (rb + float(IV[:, 1].max()))
        o = len(M.V); M.V += [tuple(map(float, p_)) for p_ in Q]; M.UV += [tuple(map(float, t)) for t in IT]
        for mt, a_, b_, c_ in IF: M.G.setdefault(mt, []).append((a_[0] + o, b_[0] + o, c_[0] + o))
        mats += [nm]
    M.write(OUT / 'brazier.obj', 'brazier')
    return nif('brazier', mats, True, 1.2, 0.35, 36)


def build_chainrun(n_links=12, L=14.0, Wd=6.6, r=1.0):
    """the Colossus's chain: real interlocking stone links (alternately turned a quarter), each straight side carrying the picture's
    carved knot diamond, the ends plain stone of the same link; the grooves faintly lit violet as his picture's chain glowed"""
    img = np.asarray(Image.open(REF / 'egg_colossus_chains_clean.png').convert('RGB'))
    S = img[342:372, 352:478]                     # (a straight side with its knot diamond)
    Ep = img[342:372, 352:374]                    # (plain stone of the same side)
    h = 128
    sw = cv2.resize(S, (384, h), interpolation=cv2.INTER_CUBIC); ew = cv2.resize(np.concatenate([Ep, Ep[:, ::-1]] * 3, 1), (128, h), interpolation=cv2.INTER_CUBIC)
    half = np.concatenate([sw, ew, sw[:, ::-1], ew], 1)                     # (round the loop: side, end, side, end)
    tex = np.concatenate([half, half[::-1]], 0)                             # (round the tube: the seen half, mirrored for the other)
    f = tex.astype(np.float32) / 255; lum = f @ np.array([0.3, 0.59, 0.11], np.float32)
    groove = np.clip((cv2.GaussianBlur(lum, (0, 0), 6) - lum - 0.07) / 0.12, 0, 1)
    gl = cv2.GaussianBlur(groove, (0, 0), 1.0)[..., None] * np.array([0.62, 0.22, 1.0], np.float32) * 0.2
    maps('chainrun', tex, gl * 0.5, 1.0, 0.12)
    straight = L - 2 * (Wd / 2)
    Rm = Wd / 2 - r                                # (the loop's centre line: two straights joined by half circles)
    seg = 2 * straight + 2 * math.pi * Rm
    def loop(t):
        s_ = t * seg
        if s_ < straight: return np.array([-straight / 2 + s_, -Rm]), np.array([1.0, 0.0])
        s_ -= straight
        if s_ < math.pi * Rm:
            a = -math.pi / 2 + s_ / Rm; return np.array([straight / 2 + Rm * math.cos(a), Rm * math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
        s_ -= math.pi * Rm
        if s_ < straight: return np.array([straight / 2 - s_, Rm]), np.array([-1.0, 0.0])
        s_ -= straight
        a = math.pi / 2 + s_ / Rm; return np.array([-straight / 2 + Rm * math.cos(a), Rm * math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
    # (texture u along the loop matches the strip's parts: side 3/8, end 1/8, side, end)
    def u_of(t):
        s_ = t * seg; ks = straight / seg; ke = math.pi * Rm / seg
        parts = [(ks, 0.375), (ke, 0.125), (ks, 0.375), (ke, 0.125)]; acc_t, acc_u = 0.0, 0.0
        for dt, du in parts:
            if t <= acc_t + dt + 1e-9: return acc_u + (t - acc_t) / dt * du
            acc_t += dt; acc_u += du
        return 1.0
    nu, nv = 96, 16
    M = Mesh()
    pitch = L - 4 * r
    for li in range(n_links):
        V, UV, F = [], [], []
        for i in range(nu + 1):
            t = i / nu; c, tg = loop(t % 1.0)
            nrm2 = np.array([tg[1], -tg[0]])                                 # (out from the loop, in its plane)
            for j in range(nv + 1):
                th = j / nv * 2 * math.pi
                p2 = c + nrm2 * r * math.cos(th)
                V.append((p2[0], p2[1], r * math.sin(th)))
                UV.append((u_of(t % 1.0) if i < nu else 1.0, 1 - j / nv))
        w = nv + 1
        for i in range(nu):
            for j in range(nv):
                a, b, c_, d = i * w + j, i * w + j + 1, (i + 1) * w + j, (i + 1) * w + j + 1
                F += [(a, c_, b), (b, c_, d)]
        V = np.array(V)
        if li % 2 == 1:   # (every other link turned a quarter, so they interlock - a mirror swap, so its triangles turned back round)
            V = V[:, [0, 2, 1]]; F = [(a, c_, b) for a, b, c_ in F]
        V[:, 0] += li * pitch
        M.add('chainrun', V, UV, F)
    M.write(OUT / 'chainrun.obj', 'chainrun')
    return nif('chainrun', ['chainrun'], False, 1.0, 0.12, 14)


def link_mesh(L=14.0, Wd=6.6, r=1.0, nu=64, nv=12):
    """one chain link as build_chainrun makes them (centred, its length along x, lying in the xy plane), with the chain run's UVs - for
    links laid anywhere (the chain stake's coil)"""
    straight = L - 2 * (Wd / 2); Rm = Wd / 2 - r; seg = 2 * straight + 2 * math.pi * Rm
    def loop(t):
        s_ = t * seg
        if s_ < straight: return np.array([-straight / 2 + s_, -Rm]), np.array([1.0, 0.0])
        s_ -= straight
        if s_ < math.pi * Rm:
            a = -math.pi / 2 + s_ / Rm; return np.array([straight / 2 + Rm * math.cos(a), Rm * math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
        s_ -= math.pi * Rm
        if s_ < straight: return np.array([straight / 2 - s_, Rm]), np.array([-1.0, 0.0])
        s_ -= straight
        a = math.pi / 2 + s_ / Rm; return np.array([-straight / 2 + Rm * math.cos(a), Rm * math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
    def u_of(t):
        ks = straight / seg; ke = math.pi * Rm / seg
        acc_t, acc_u = 0.0, 0.0
        for dt, du in ((ks, 0.375), (ke, 0.125), (ks, 0.375), (ke, 0.125)):
            if t <= acc_t + dt + 1e-9: return acc_u + (t - acc_t) / dt * du
            acc_t += dt; acc_u += du
        return 1.0
    V, UV, F = [], [], []
    for i in range(nu + 1):
        t = i / nu; c, tg = loop(t % 1.0); n2 = np.array([tg[1], -tg[0]])
        for j in range(nv + 1):
            th = j / nv * 2 * math.pi; p2 = c + n2 * r * math.cos(th)
            V.append((p2[0], p2[1], r * math.sin(th))); UV.append((u_of(t % 1.0) if i < nu else 1.0, 1 - j / nv))
    w = nv + 1
    for i in range(nu):
        for j in range(nv):
            a, b, c_, d = i * w + j, i * w + j + 1, (i + 1) * w + j, (i + 1) * w + j + 1
            F += [(a, c_, b), (b, c_, d)]
    return V, UV, F
