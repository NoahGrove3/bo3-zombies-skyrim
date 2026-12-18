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
def build_spellring(R=200.0):
    """the spell ring: a low round platform, its top the picture's carved rings and runes, its wall the picture's rock edge"""
    import eggpieces as E
    img, m = load('egg_spellring_clean')
    cx, a, ytop, yfront, wall = 632.0, 554.0, 57.0, 640.0, 66.0
    cy, b = (ytop + yfront) / 2, (yfront - ytop) / 2
    cos_el = math.sqrt(1 - (b / a) ** 2)
    Hw = wall / cos_el / a * R
    # the light: his original's runes and rings (its own blue), aligned; the old emblem's light left out - our dragon carved and lit there
    o = E.align(np.asarray(Image.open(REF / 'egg_spellring.png').convert('RGB')), img)
    gl = E.light_of(dict(pic='egg_spellring', glow='sat', carve=dict(quad=[(540, 225), (725, 225), (725, 395), (540, 395)])), img, m)
    dq = [(478, 200), (788, 200), (788, 420), (478, 420)]    # (our dragon on the centre disc, flattened as the picture sees it)
    imgc, dm = E.carve_dragon(img, dq, 0.7)
    gl = np.maximum(gl, E.dragon_light(dm)[..., None] * np.array([0.35, 0.70, 1.0], np.float32) * 0.9)
    top = disc_tex(imgc, cx, cy, a, b, 2048)
    topg = disc_tex((gl * 255).astype(np.uint8), cx, cy, a, b, 2048).astype(np.float32) / 255
    maps('spellring', top, topg, 1.0)
    side = wall_tex(img, cx, cy, a, b, a, wall, 2048, 128)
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
    M = Mesh()
    V, UV, F = annulus(128, 6, Ri, R, Hw, lambda x, y: (0.5 + x / (2 * R), 0.5 + y / (2 * R)))
    M.add('brassfitting', V, UV, F)
    nu = 128
    V, UV, F = ring_surface(nu, 4, lambda i, j: (R * math.sin(i / nu * 2 * math.pi), -R * math.cos(i / nu * 2 * math.pi), Hw * (1 - j / 4)),
                            lambda i, j: (i / nu, 1 - j / 4))
    M.add('brassfitting_side', V, UV, F)
    V, UV, F = ring_surface(nu, 4, lambda i, j: (Ri * math.sin(i / nu * 2 * math.pi), -Ri * math.cos(i / nu * 2 * math.pi), Hw * (1 - j / 4)),
                            lambda i, j: (i / nu, 1 - j / 4))
    M.add('brassfitting_in', V, UV, [(a_, c_, b_) for a_, b_, c_ in F])
    V, UV, F = annulus(128, 2, Ri, R, 0.0, lambda x, y: (0.5 + x / (2 * R), 0.5 + y / (2 * R)))
    M.add('brassfitting', V, UV, [(a_, c_, b_) for a_, b_, c_ in F])
    M.write(OUT / 'brassfitting.obj', 'brassfitting')
    return nif('brassfitting', ['brassfitting', 'brassfitting_side', 'brassfitting_in'], True, 1.3, 0.45, 48)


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
    foot = img[555:662, 268:432]
    maps('quenchstone_foot', cv2.resize(foot, (512, 336), interpolation=cv2.INTER_CUBIC), None, 1.4)
    Ri = R * rho_i
    M = Mesh()
    V, UV, F = annulus(128, 4, Ri, R, Hw, lambda x, y: (0.5 + x / (2 * R), 0.5 + y / (2 * R)))
    M.add('quenchstone', V, UV, F)
    nu = 128
    V, UV, F = ring_surface(nu, 6, lambda i, j: (R * math.sin(i / nu * 2 * math.pi), -R * math.cos(i / nu * 2 * math.pi), Hw * (1 - j / 6)),
                            lambda i, j: (i / nu, 1 - j / 6))
    M.add('quenchstone_side', V, UV, F)
    dep = Hw * 0.75
    V, UV, F = ring_surface(nu, 3, lambda i, j: (Ri * math.sin(i / nu * 2 * math.pi), -Ri * math.cos(i / nu * 2 * math.pi), Hw - dep * j / 3),
                            lambda i, j: (i / nu, 1 - j / 3))
    M.add('quenchstone_in', V, UV, [(a_, c_, b_) for a_, b_, c_ in F])
    V, UV, F = annulus(64, 3, 0.0, Ri, Hw * 0.72, lambda x, y: (0.5 + x / (2 * Ri), 0.5 + y / (2 * Ri)))
    M.add('quenchstone_water', V, UV, F)
    V, UV, F = annulus(96, 2, 0.0, R, 0.0, lambda x, y: (0.5 + x / (2 * R), 0.5 + y / (2 * R)))
    M.add('quenchstone_in', V, UV, [(a_, c_, b_) for a_, b_, c_ in F])
    for k in range(4):
        ang = math.pi / 4 + k * math.pi / 2
        V, UV, F = box(R * 0.97 * math.sin(ang), -R * 0.97 * math.cos(ang), -Hw * 0.06, R * 0.32, R * 0.22, Hw * 0.28, ang)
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
    V, UV, F = ring_surface(nu, nv, lambda i, j: bowl(i, j, 0.94, -1.0 * (j > 0)), lambda i, j: (i / nu, 1 - j / nv))
    M.add('brazier_in', V, UV, [(a_, c_, b_) for a_, b_, c_ in F])
    V, UV, F = annulus(nu, 1, rs[0] * k * 0.94, rs[0] * k, zs[0], lambda x, y: (0.5, 0.02))
    M.add('brazier', V, UV, F)
    # the legs: the picture's front-left leg cut out on its outline, given depth, set at three places round the bowl
    lm = m.copy(); lm[:398] = 0; lm[:, :300] = 0; lm[:, 520:] = 0
    n_, lab, st, _ = cv2.connectedComponentsWithStats(lm); lm = (lab == 1 + st[1:, 4].argmax()).astype(np.uint8)
    ly, lx = np.nonzero(lm)
    leg_h = float((ly.max() - ly.min()) / cos_el * k)
    info = AS.build('brazier_leg', 'egg_brazier_bowl', leg_h, 0.55, 1024, 40, hue='blue', OUT=OUT, REF=REF, mask=(img, lm), glowcut=1.0,
                    nscale=0.15, paint='glow', glowimg=np.zeros(img.shape, np.float32))
    TS.vol('brazier_leg', info, OUT, bulge=0.0, rimk=0.6, carve=0.10, lump=0.04, taper=0.3)
    lf = np.asarray(Image.open(OUT / 'brazier_leg_d.png').convert('RGB'), np.float32) / 255
    lmm = np.asarray(Image.open(OUT / 'brazier_leg_m.png')) > 127
    TS.rock_side('brazier_leg', OUT, tint=np.median(lf[lmm], 0), grain=0.25, cracks=False)
    LV, LT, LF = E.TP.read_obj(OUT / 'brazier_leg.obj')
    top_x = (lx[ly < ly.min() + 12].mean() - lx.min()) / max(1, lx.max() - lx.min())     # (where its top sits across its width, 0..1)
    LV = LV.copy(); w_ = LV[:, 0].max() - LV[:, 0].min(); LV[:, 0] -= LV[:, 0].min() + top_x * w_
    z_top = -(ly.min() - cy) / cos_el * k
    r_top = abs(lx[ly < ly.min() + 12].mean() - cx) * k
    LV[:, 2] += z_top - LV[:, 2].max()
    for ph, mirror in ((-math.pi / 3, False), (math.pi / 3, True), (math.pi, False)):
        P = LV.copy()
        if mirror: P[:, 0] = -P[:, 0]
        rad = np.array([math.sin(ph), -math.cos(ph)])
        xax = np.array([math.cos(ph), math.sin(ph)])     # (its carved face turned outward, across the way round the bowl)
        if mirror: xax = -xax
        yax = -rad if not mirror else -rad
        Q = np.stack([P[:, 0] * xax[0] - P[:, 1] * rad[0], P[:, 0] * xax[1] - P[:, 1] * rad[1], P[:, 2]], 1)
        Q[:, :2] += rad * r_top
        groups = {}
        for mt, a_, b_, c_ in LF:
            if mirror: b_, c_ = c_, b_
            groups.setdefault(mt, []).append((a_[0], b_[0], c_[0]))
        o = len(M.V); M.V += [tuple(map(float, p)) for p in Q]; M.UV += [tuple(map(float, t)) for t in LT[:len(Q)]] if len(LT) == len(Q) else None
        for mt, F in groups.items(): M.G.setdefault(mt, []).extend((x + o, y + o, z + o) for x, y, z in F)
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
    mats = ['brazier', 'brazier_in', 'brazier_leg', 'brazier_leg_side']
    items = [i for i in range(1, n_) if st[i, 4] > 900]
    for q, i in enumerate(items):
        cm = (lab == i).astype(np.uint8)
        yy, xx = np.nonzero(cm)
        nm = f'brazier_item{q}'
        hgt = float((yy.max() - yy.min()) / cos_el * k)
        sl = np.zeros(ia.shape, np.float32)
        f = ia.astype(np.float32) / 255; sat = f.max(-1) - f.min(-1)
        sl = f * (np.clip((sat - 0.35) / 0.3, 0, 1) * cm)[..., None] * 0.35       # (the liquids in the bottles a little lit)
        inf = AS.build(nm, 'egg_brazier_clean', hgt, 0.35, 512, 24, hue='blue', OUT=OUT, REF=REF, mask=(ia, cm), glowcut=1.0, nscale=0.15,
                       paint='glow', glowimg=sl)
        TS.vol(nm, inf, OUT, bulge=0.0, rimk=0.6, carve=0.05, lump=0.03, taper=0.3)
        nf = np.asarray(Image.open(OUT / f'{nm}_d.png').convert('RGB'), np.float32) / 255; nmm = np.asarray(Image.open(OUT / f'{nm}_m.png')) > 127
        TS.rock_side(nm, OUT, tint=np.median(nf[nmm], 0), grain=0.2, cracks=False)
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
        mats += [nm, f'{nm}_side']
    M.write(OUT / 'brazier.obj', 'brazier')
    return nif('brazier', mats, True, 1.2, 0.35, 36)


def build_chainrun(n_links=12, L=13.0, Wd=7.6, r=1.45):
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
    gl = cv2.GaussianBlur(groove, (0, 0), 1.0)[..., None] * np.array([0.62, 0.22, 1.0], np.float32) * 0.45
    maps('chainrun', tex, gl, 1.6, 0.3)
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
    return nif('chainrun', ['chainrun'], False, 1.6, 0.3, 30)
