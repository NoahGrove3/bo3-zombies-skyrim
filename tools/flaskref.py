"""(Noah, Dec 9, 15:34: "When using these references, I need you to make the flasks in-game 99% identical to the ones that I'm giving you")
the six flask bottles made from his own ElevenLabs pictures (references/flasks/<key>.png - his picks: Dragonfire the wire loop,
Stormcaller one spiral, Aetherium the foot ring, Gravewell the wire over the belly, Thu'um the dragon plate, Draugr's Breath with its
gravestones; the neck as pictured; the picture = Legendary, Base dimmer).

How each is made:
  * its shape: every round part (glass, liquid, cork, collars, bands, foot ring) a surface of revolution on the picture's own outline,
    read off the picture in its pixels (SPEC below, y down the picture, r the half-width from the bottle's axis cx)
  * its look: each round part wrapped in the picture itself - the front third of the bottle unwrapped from the picture (4x upscaled,
    build/flaskref/up, Real-ESRGAN), so face on it IS the picture; made seamless and laid round three times, so from any side it
    reads the same (no stretching: as many texels round as up)
  * wires, straps and their curls: tubes on the picture's paths, in our 4K iron and brass
  * the front pieces (Thu'um's dragon plate, Draugr's knot pendant): relief plates cut from the picture
  * tiers (picture = Legendary): the liquid's own light - the picture's glow added over it - grows o0 (Base) 0.35, o1 0.55, o2 0.8,
    o3 1.0; the element alive inside the glass from Tier I, livelier each tier (tools/flaskinside.py); nothing outside the glass

    python3 tools/flaskref.py [keys] [--turntable dir [--clip]] [--nif]
"""
import math, pathlib, sys
import numpy as np
from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import flaskvessels as fv
import flasks as fl
from throwdagger import unit

ROOT = fv.ROOT
REF = ROOT / 'references' / 'flasks'
UP = ROOT / 'build' / 'flaskref' / 'up'          # (4x of the crop x 380..900, y 0..720)
CROP_X = 380
TEXDIR = fv.TEXDIR
T4 = dict(fv.TEX4, glass_gravewell2=fv.T4 + 'glass_gravewell2_d.dds', glass_thick=fv.T4 + 'glass_thick_d.dds', white=fv.T4 + 'white.dds')

# ---------------------------------------------------------------- each picture read off: (y, r) in its pixels, top to bottom
SPEC = {
    'dragonfire': dict(cx=628, base=700, level=425, glass=[(140, 44), (140, 51), (160, 51), (165, 44), (250, 42), (330, 43), (350, 52), (362, 66),
                       (375, 88), (390, 108), (410, 132), (440, 155), (480, 168), (530, 173), (580, 168), (620, 155), (650, 135), (665, 120),
                       (672, 118), (698, 114), (700, 0)],
                       cork=[(107, 0), (107, 37), (110, 39), (138, 39), (165, 41)], wire='iron', glasstex='thick'),
    'storm':      dict(cx=640, base=688, level=370, glass=[(95, 44), (95, 52), (118, 52), (122, 43), (200, 42), (290, 44), (300, 50), (310, 62),
                       (320, 95), (335, 130), (360, 160), (400, 182), (450, 193), (500, 195), (550, 190), (600, 172), (640, 145), (668, 115),
                       (680, 100), (686, 96), (688, 0)],
                       cork=[(52, 0), (52, 42), (56, 44), (95, 39), (118, 41)], wire='iron', glasstex='thick'),
    'draugr':     dict(cx=640, base=695, level=290, glass=[(100, 50), (100, 60), (140, 58), (150, 48), (220, 47), (280, 50), (295, 65), (310, 100),
                       (330, 150), (360, 180), (400, 200), (450, 212), (500, 215), (550, 210), (600, 190), (640, 160), (670, 125), (688, 100),
                       (695, 0)],
                       cork=[(62, 0), (62, 55), (66, 58), (100, 56), (140, 48)], wire='iron', glasstex='draugr'),
    'aetherium':  dict(cx=640, base=702, level=135, glass=[(130, 43), (200, 43), (270, 50), (285, 75), (305, 120), (330, 160), (370, 190), (420, 207),
                       (470, 212), (520, 205), (570, 185), (610, 160), (640, 148), (700, 140), (702, 0)],
                       cork=[(22, 0), (22, 53), (26, 56), (70, 55), (130, 44)], wire='brass', glasstex='thick'),
    'gravewell':  dict(cx=640, base=695, level=370, glass=[(110, 50), (110, 57), (126, 55), (132, 41), (180, 42), (250, 50), (270, 58), (290, 80),
                       (320, 130), (350, 170), (400, 200), (450, 215), (480, 220), (530, 218), (580, 200), (630, 165), (670, 130), (688, 112),
                       (695, 0)],
                       cork=[(62, 0), (62, 39), (66, 41), (108, 39), (132, 40)], wire='iron', glasstex='gravewell2'),
    'thuum':      dict(cx=640, base=702, level=170, glass=[(145, 42), (145, 50), (165, 50), (170, 42), (290, 44), (320, 58), (350, 78), (375, 110),
                       (390, 150), (410, 190), (450, 212), (500, 222), (540, 222), (580, 212), (620, 190), (660, 160), (690, 135), (700, 128),
                       (702, 0)],
                       cork=[(105, 0), (105, 36), (109, 38), (145, 37), (170, 40)], wire='iron', glasstex='thick'),
}
GLOW = (0.35, 0.55, 0.8, 1.0)     # (picture = Legendary: Base, Tier I, II, Legendary)
INSIDE = ((10, 0.45), (20, 0.75), (30, 1.1))   # (the inside's animation, Tier I, II, Legendary: frames a second, strength)

_PIC = {}


def pic(key):
    """the 4x picture as floats, and how to read it at the original picture's pixels"""
    if key not in _PIC:
        a = np.asarray(Image.open(UP / f'{key}.png').convert('RGB'), np.float32) / 255
        _PIC[key] = a
    return _PIC[key]


def sample(a, x, y):
    """bilinear read of the 4x picture at original-picture coordinates"""
    X = (x - CROP_X) * 4 - 0.5; Y = y * 4 - 0.5
    H, W = a.shape[:2]
    X = np.clip(X, 0, W - 1.001); Y = np.clip(Y, 0, H - 1.001)
    x0 = np.floor(X).astype(int); y0 = np.floor(Y).astype(int); fx = (X - x0)[..., None]; fy = (Y - y0)[..., None]
    return (a[y0, x0] * (1 - fx) * (1 - fy) + a[y0, x0 + 1] * fx * (1 - fy) + a[y0 + 1, x0] * (1 - fx) * fy + a[y0 + 1, x0 + 1] * fx * fy)


def prof_arc(prof):
    p = np.asarray(prof, float); s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(p[:, 0]), np.diff(p[:, 1])))])
    return p, s


def unwrap2(key, prof, name, rk=1.0, seam=0.12, alpha=None, gain=1.0):
    """the picture laid flat for a round part: its rows down the part's outline (top first), its columns round the front third
    (-60..+60 degrees, centred on the front), sampled on past +60 and that overlap blended over the start, so the strip joins itself
    when laid round three times; saved as a texture"""
    S = SPEC[key]; a = pic(key)
    p, s = prof_arc(prof); L = s[-1]
    rmax = p[:, 1].max() * rk
    H = int(np.clip(L * 4, 64, 4096)); W = int(np.clip(rmax * 2 * np.pi / 3 * 4, 64, 4096))
    H = 1 << int(round(math.log2(H))); W = 1 << int(round(math.log2(W)))
    sv = np.linspace(0, L, H)
    yy = np.interp(sv, s, p[:, 0]); rr = np.interp(sv, s, p[:, 1]) * rk
    n0 = max(2, int(W * seam))
    u = np.arange(W + n0) / W
    th = np.pi / 2 + (u - 0.5) * (2 * np.pi / 3)
    img = sample(a, S['cx'] + rr[:, None] * np.cos(th)[None, :], np.repeat(yy[:, None], len(u), 1))
    core = img[:, :W].copy(); past = img[:, W:]
    w = np.linspace(0, 1, n0)[None, :, None]
    core[:, :n0] = core[:, :n0] * w + past * (1 - w)
    out = np.clip(core * 255 * gain, 0, 255)
    if alpha is not None: out = np.dstack([out, np.clip(alpha(core), 0, 1) * 255])
    TEXDIR.mkdir(parents=True, exist_ok=True)
    return fv.dds(out, f'fr_{key}_{name}.dds', alpha is not None)


def part(key, prof, nc=96):
    """a round part on the picture's outline (in its pixels: Y up from the base, X across from the axis), its UVs: down its
    outline, and round it three times (the front third the picture). (In game, Dec 9: the texture is clamped at its edges, so u
    running past 1 smeared its last column in streaks) each third is its own piece, u 0..1 across it"""
    S = SPEC[key]
    pr = np.array([(S['base'] - y, r) for y, r in prof][::-1], float)   # (bottom to top)
    V, N, UV, F = fl.lathe([tuple(q) for q in pr], 8)                # (for the profile's own normals and v)
    n = len(pr); m = nc // 3
    Y, R = pr[:, 0], pr[:, 1]
    dy, dr = np.gradient(Y), np.gradient(R); pn = unit(np.stack([dy, -dr], -1))
    s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(Y), np.diff(R)))]); s /= max(s[-1], 1e-9)
    Vs, Ns, Us, Fs = [], [], [], []
    for k in range(3):
        th = np.pi / 2 - np.pi / 3 + k * 2 * np.pi / 3 + np.linspace(0, 2 * np.pi / 3, m + 1)
        P = np.stack([R[:, None] * np.cos(th), np.repeat(Y[:, None], m + 1, 1), R[:, None] * np.sin(th)], -1)
        Nn = np.stack([pn[:, :1] * np.cos(th), np.repeat(pn[:, 1:2], m + 1, 1), pn[:, :1] * np.sin(th)], -1)
        UVk = np.stack(np.meshgrid(np.linspace(0, 1, m + 1), 1 - s), -1)
        b = sum(len(v) for v in Vs)
        Vs.append(P.reshape(-1, 3)); Ns.append(Nn.reshape(-1, 3)); Us.append(UVk.reshape(-1, 2))
        Fs.append(np.array(fl.grid_faces(n, m + 1)) + b)
    return dict(V=np.vstack(Vs), N=np.vstack(Ns), UV=np.vstack(Us), F=np.vstack(Fs))


def inside(prof, level, k=0.93):
    """the liquid: the glass's outline pulled in, from its level down (a flat top at the level)"""
    p = [(y, r * k) for y, r in prof if y >= level and r > 0]
    ys = np.array([q[0] for q in prof], float); rs = np.array([q[1] for q in prof], float)
    order = np.argsort(ys); rlev = np.interp(level, ys[order], rs[order]) * k
    body = [(level, 0.0), (level, rlev), (level + 0.001, rlev)] + [(y, r) for y, r in p if y > level + 0.5] + [(prof[-1][0] - 3, 0.0)]   # (the top's rim twice: the top its own UVs)
    return body


def tube(path, rad, u_len=8.0):
    V, N, UV, F = fl.tube(np.asarray(path, float), rad, 10, u_len=u_len)
    return dict(V=V, N=N, UV=UV * [0.25, 1], F=np.asarray(F))


def helix(S, y0, y1, turns, rad, phase=0.0, n=600, rfun=None):
    t = np.linspace(0, 1, n); y = y0 + (y1 - y0) * t
    r = rad if rfun is None else rfun(y)
    a = phase + 2 * np.pi * turns * t
    return np.stack([r * np.cos(a), S['base'] - y, r * np.sin(a)], 1)


def glass_r(S, y, k=1.0):
    ys = np.array([q[0] for q in S['glass']], float); rs = np.array([q[1] for q in S['glass']], float)
    o = np.argsort(ys, kind='stable')
    return np.interp(y, ys[o], rs[o]) * k


def curl(S, cx_, cy_, z, r0, turns=1.6, flat='xy', n=80):
    """a flat spiral curl (a wire's end), centred at picture point (cx_, cy_), standing on the glass at depth z"""
    t = np.linspace(0, 1, n); a = 2 * np.pi * turns * t; r = r0 * (1 - 0.8 * t)
    return np.stack([cx_ - S['cx'] + r * np.cos(a), S['base'] - cy_ + r * np.sin(a), np.full(n, z)], 1)


def on_glass(S, pts, off=6.0):
    """picture points (x, y) set onto the glass's front surface (out by off): a wire laid over the belly"""
    out = []
    for x, y in pts:
        X = x - S['cx']; R = glass_r(S, y) + off
        z = math.sqrt(max(R * R - X * X, 0.0))
        out.append((X, S['base'] - y, z))
    return np.array(out)


def smooth_path(P, n=200):
    P = np.asarray(P, float); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    t = np.linspace(0, s[-1], n)
    return np.stack([np.interp(t, s, P[:, i]) for i in range(3)], 1)


def relief(key, b, name, box, mask, depth, z_at, tex_name):
    """a front piece cut from the picture: a grid over box (x0, y0, x1, y1 in picture pixels), kept where mask(x, y) holds, raised
    by the picture's own light (depth), standing at the glass's front (z_at(x, y)); its texture the picture itself"""
    S = SPEC[key]; a = pic(key)
    x0, y0, x1, y1 = box; n = 64
    xs = np.linspace(x0, x1, n); ys = np.linspace(y0, y1, n)
    GX, GY = np.meshgrid(xs, ys)
    col = sample(a, GX, GY); lum = col.mean(-1)
    keep = mask(GX, GY, col)
    Z = np.vectorize(z_at)(GX, GY) + depth * lum
    V = np.stack([GX - S['cx'], S['base'] - GY, Z], -1).reshape(-1, 3)
    UV = np.stack([(GX - x0) / (x1 - x0), (GY - y0) / (y1 - y0)], -1).reshape(-1, 2)
    F = []
    for i in range(n - 1):
        for j in range(n - 1):
            if keep[i, j] and keep[i, j + 1] and keep[i + 1, j] and keep[i + 1, j + 1]:
                a0 = i * n + j; F += [(a0, a0 + n, a0 + 1), (a0 + 1, a0 + n, a0 + n + 1)]
    F = np.array(F)
    # normals from the raised surface
    P = V.reshape(n, n, 3); du = np.gradient(P, axis=1); dv = np.gradient(P, axis=0)
    N = unit(np.cross(dv, du)).reshape(-1, 3); N *= np.sign(N[:, 2:3] + 1e-6)
    # the texture: the box read from the picture at 4x
    W = int((x1 - x0) * 4); H = int((y1 - y0) * 4)
    X, Y = np.meshgrid(np.linspace(x0, x1, W), np.linspace(y0, y1, H))
    img = np.clip(sample(a, X, Y) * 255, 0, 255)
    tex = fv.dds(img, f'fr_{key}_{tex_name}.dds', False)
    b.mat(name, tex, T4['glass_n'], spec=1.2, gloss=60)
    # (its back: the same plate turned round, so it is solid from behind)
    Vb = V.copy(); Vb[:, 2] -= 2.5
    b.add(name, name, dict(V=V, N=N, UV=UV, F=F))
    b.add(name + '_b', name, dict(V=Vb, N=-N, UV=UV, F=F[:, ::-1] if len(F) else F))


def clean(key, marks):
    """the wires, bands and plates painted out of the picture (they are modelled), so the liquid unwrapped from it carries only the
    liquid - no ghost of a wire inside it"""
    import cv2
    S = SPEC[key]; a = pic(key); H, W = a.shape[:2]
    m = np.zeros((H, W), np.uint8)
    P4 = lambda x, y: (int(round((x - CROP_X) * 4)), int(round(y * 4)))
    for mk in marks:
        if mk[0] == 'path':
            P, r = mk[1], mk[2]
            for X, Y, Z in P:
                if Z > -2: cv2.circle(m, P4(S['cx'] + X, S['base'] - Y), int((r + 4) * 4), 255, -1)
        elif mk[0] == 'line':
            cv2.polylines(m, [np.array([P4(*q) for q in mk[1]], np.int32)], False, 255, int(mk[2] * 4))
        elif mk[0] == 'circle':
            cv2.circle(m, P4(*mk[1]), int(mk[2] * 4), 255, -1)
        elif mk[0] == 'poly':
            cv2.fillPoly(m, [np.array([P4(*q) for q in mk[1]], np.int32)], 255)
    img = (a * 255).astype(np.uint8)
    small = cv2.resize(img, (W // 4, H // 4), interpolation=cv2.INTER_AREA); ms = cv2.resize(m, (W // 4, H // 4), interpolation=cv2.INTER_NEAREST)
    fill = cv2.resize(cv2.inpaint(small, ms, 6, cv2.INPAINT_TELEA), (W, H), interpolation=cv2.INTER_CUBIC)
    mb = cv2.GaussianBlur(m, (0, 0), 6).astype(np.float32)[..., None] / 255
    _PIC[key] = (a * (1 - mb) + fill.astype(np.float32) / 255 * mb).astype(np.float32)


def build(key):
    S = SPEC[key]; b = fv.Build(key)
    # the glass: clear (Gravewell's smoked violet, Draugr's frosted), its picture's own light added over it below
    b.mat('glass', T4['glass_' + S['glasstex']], T4['glass_n'], spec=2.4, gloss=200, alpha='blend')
    g = part(key, S['glass'])
    b.add('glass', 'glass', dict(g, UV=g['UV'] * [3, 3]))
    # (Noah, Dec 9, 19:47: "it's literally invisible" - his pick "Like real thick glass") thicker glass, and its edge catching the light
    # as real glass does where you look along it
    b.fxmesh('glassrim', 0, T4['white'], '0.5,0.55,0.6,1', 0.35, g['V'] + g['N'] * 0.15, g['UV'], g['F'], extra=' rim=1', N=g['N'])
    # the cork, in the picture's own cork
    b.mat('cork', unwrap2(key, S['cork'], 'cork'), T4['cork'][1], spec=0.2, gloss=12)
    b.add('cork', 'cork', part(key, S['cork'], 48))
    wm = S['wire']
    b.mat('wire', *T4[wm], spec=1.4, gloss=70)
    cx, base = S['cx'], S['base']
    marks = []          # (what lies over the glass in the picture - the wires, plates, bands: painted out of it before the liquid is unwrapped)
    late = []
    def W(nm, P, r):
        P = smooth_path(P, max(60, len(P))); b.add(nm, 'wire', tube(P, r)); marks.append(('path', P, r))
    if key == 'dragonfire':
        W('coil', helix(S, 178, 344, 6.5, 48, phase=0.3), 7)
        th = np.linspace(0, 2 * np.pi, 120); W('ring', np.stack([56 * np.cos(th), np.full(120, base - 352), 56 * np.sin(th)], 1), 7)
        a = np.linspace(0, 2 * np.pi, 60); W('loop', np.stack([13 * np.sin(a), base - 378 + 13 * np.cos(a), np.full(60, 62)], 1), 5)
        # the wick: the twisted rag through the cork, burning
        t = np.linspace(0, 1, 20)[:, None]
        V_, N_, UV_, F_ = fl.tube(np.hstack([2 * t, base - 107 + 47 * t, 0 * t]), 9 - 2 * t[:, 0], 10)
        b.mat('wick', *T4['cloth'], spec=0.3, gloss=14)
        b.add('wick', 'wick', dict(V=V_, N=N_, UV=UV_, F=np.asarray(F_)))
        # (Dec 9: "Nothing outside and the [cork] wisp should be gone" - the wick no longer burns)
    elif key == 'storm':
        W('coil', helix(S, 110, 300, 2.5, 46, phase=-0.6), 6)
        P = on_glass(S, [(640 - 40, 300), (615, 312)], off=4)
        W('lead', np.vstack([P, curl(S, 625, 330, P[-1][2], 18)]), 6)
    elif key == 'draugr':
        W('coil', helix(S, 108, 288, 3.0, 54, phase=0.2), 7)
        th = np.linspace(0, 2 * np.pi, 140); W('ring', np.stack([70 * np.cos(th), np.full(140, base - 296), 70 * np.sin(th)], 1), 7)
        # the knot-work pendant hanging at the front, and the frost on the glass, both the picture's own
        # the knot-work pendant at the front: its iron strands traced off the picture and laid on the glass
        a_ = np.linspace(0, 2 * np.pi, 40)
        top = on_glass(S, [(643, 324)], off=12)[0]
        W('knot_ring', np.stack([top[0] + 9 * np.sin(a_), top[1] + 9 * np.cos(a_), np.full(40, top[2])], 1), 3.5)
        for i, pts in enumerate(([(639, 333), (625, 350), (615, 375), (612, 395), (620, 415), (640, 432)],
                                 [(646, 333), (662, 350), (672, 375), (674, 395), (664, 415), (642, 432)],
                                 [(643, 350), (643, 395), (643, 437)], [(625, 345), (668, 400)], [(662, 345), (620, 400)],
                                 [(630, 385), (660, 420)], [(657, 385), (627, 420)])):
            W(f'knot{i}', on_glass(S, pts, off=12), 3.5)
        marks.append(('line', [(570, 296), (710, 296)], 12))
        def frost_():
            frost = unwrap2(key, S['glass'], 'frost', rk=1.02, alpha=lambda c: np.clip((c.min(-1) - 0.62) / 0.2, 0, 1))
            b.mat('frost', frost, T4['rime'][1], spec=2.0, gloss=150, alpha='blend')
            b.add('frost', 'frost', part(key, [(y, r * 1.03 + 2) for y, r in S['glass']]))
        late.append(frost_)
    elif key == 'aetherium':
        # the Dwemer brass: the collar under the cork, the strap round the neck, the shoulder band, the foot ring - each the picture's own
        sh = [(282, glass_r(S, 282))] + [(y, glass_r(S, y) + 7) for y in np.linspace(282, 322, 12)] + [(322, glass_r(S, 322))]
        b.mat('brass', *T4['brass'], spec=1.6, gloss=90)
        b.add('shoulder', 'brass', fv.wrapuv(part(key, sh, 96), 12.0, band=True))
        relief(key, b, 'medal', (612, 282, 668, 338), lambda X, Y, c: np.hypot(X - 640, Y - 310) <= 27, 6,
               lambda x, y: math.sqrt(max((glass_r(S, y) + 10) ** 2 - (x - S['cx']) ** 2, 0)), 'medal')
        marks += [('line', [(560, 290), (600, 300), (640, 312), (680, 300), (720, 290)], 22), ('circle', (640, 310), 30)]
        for nm, pr in (('collar', [(70, 0), (70, 66), (74, 68), (126, 68), (130, 64), (130, 40)]),
                       ('foot', [(636, 142), (640, 147), (696, 149), (702, 144), (702, 0)])):
            tx = unwrap2(key, pr, nm)
            b.mat(nm, tx, T4['brass'][1], spec=1.6, gloss=90)
            b.add(nm, nm, part(key, pr, 96))
        b.add('strap', 'wire', tube(helix(S, 135, 280, 1.5, 49, phase=0.9, rfun=lambda y: glass_r(S, y) + 6), 7))
        # (its crystal is the picture's, in the liquid: a modelled one would sit hidden inside the liquid)
    elif key == 'gravewell':
        W('coil', helix(S, 140, 290, 2.5, 46, phase=0.5, rfun=lambda y: glass_r(S, y) + 4), 6)
        # the vines of wire down over the belly, ending in curls (read off the picture)
        for nm, pts, cl in (('vineL', [(600, 300), (540, 330), (470, 380), (440, 430), (428, 480), (440, 520), (480, 560)], (497, 565, 20)),
                            ('vineR', [(690, 300), (740, 330), (790, 380), (810, 420), (822, 445)], (822, 455, 14)),
                            ('vineRL', [(800, 470), (812, 520), (800, 570), (770, 610), (740, 640)], (735, 650, 12))):
            P = on_glass(S, pts, off=5)
            W(nm, np.vstack([P, curl(S, cl[0], cl[1], P[-1][2], cl[2])]), 5)
    elif key == 'thuum':
        W('coil', helix(S, 172, 380, 2.5, 46, phase=0.7, rfun=lambda y: glass_r(S, y) + 5), 7)
        th = np.linspace(0, 2 * np.pi, 160); rb = glass_r(S, 396) + 6
        W('band', np.stack([rb * np.cos(th), np.full(160, base - 396), rb * np.sin(th)], 1), 6)
        # the dragon plate at the front, cut from the picture on its diamond
        marks += [('poly', [(640, 335), (680, 390), (640, 445), (600, 390)]), ('line', [(490, 400), (560, 396), (720, 396), (795, 400)], 12)]
        relief(key, b, 'plate', (603, 338, 677, 442), lambda X, Y, c: (np.abs(X - 640) / 37 + np.abs(Y - 390) / 52) <= 1.0,
               6, lambda x, y: math.sqrt(max((glass_r(S, y) + 9) ** 2 - (x - S['cx']) ** 2, 0)) + 8 * (1 - abs(x - 640) / 37), 'plate')
    clean(key, marks)
    for f in late: f()
    # the liquid (or, filled to the neck, the whole inside): the picture itself, lit, and its light added over it by tier
    lp = inside(S['glass'], S['level'])
    # (picture = Legendary: the liquid's own colour a dim copy of the picture; its light, added over it, grows each tier to the picture)
    tex = unwrap2(key, lp, 'liquid', rk=1.0)
    b.mat('liquid', unwrap2(key, lp, 'liquid_d', gain=0.5), T4['glass_n'], spec=0.25, gloss=30)
    L = part(key, lp)
    # (in game, Dec 9: looked down on in your hand, the liquid's flat top showed the picture's level line pulled out in streaks to its
    # middle) the top laid flat over the swirl's middle rows instead
    top = np.abs(L['V'][:, 1] - (S['base'] - S['level'])) < 1e-4
    rl = max(1e-6, np.abs(L['V'][top][:, [0, 2]]).max())
    L['UV'][top] = np.stack([0.5 + L['V'][top][:, 0] / (2 * rl) * 0.9, 0.5 + L['V'][top][:, 2] / (2 * rl) * 0.3], 1)
    b.add('liquid', 'liquid', L)
    Lg = dict(L, V=L['V'] + L['N'] * 0.6)
    for t, k in enumerate(GLOW):
        b.fxmesh(f'o{t}_glow', -t if t else -10, tex, '1,1,1,1', 0.55 * k, Lg['V'], Lg['UV'], Lg['F'], extra=' single=1', N=Lg['N'])
    # (Noah, Dec 9: "Make the inside of the bottle have the cool animations" - his picks "Each element alive", "Nothing outside and
    # the [cork] wisp should be gone", "Grows each tier") the element alive inside the glass: its flipbook (tools/flaskinside.py) laid
    # over the liquid's near side, a third of the belly a cell; Base still, Tier I slow and dim, Tier II livelier, Legendary in full
    import flaskinside as fi
    ftex = fi.TEXREL(key)
    keep = ~np.all(top[L['F']], axis=1)                       # (not on the liquid's flat top)
    Fi = L['F'][keep]
    Vi = L['V'] + L['N'] * 0.3
    UVi = L['UV'] / fi.N
    for t, (fps, k) in enumerate(INSIDE, start=1):
        b.fxmesh(f'o{t}_inside', -t, ftex, '1,1,1,1', k, Vi, UVi, Fi, extra=f' single=1 flip={fi.N}x{fi.N} fps={fps} phase=0.0', N=L['N'])
    b.fit(16.0)   # (Dec 9, 19:47: "the flask size needs to be smaller so it fits in the players palm" - "Fits the palm", 2/3)
    return b


def shown(ft, tier):
    """o<N>: that tier only (o0 = -10: Base only); t<N>: from that tier on"""
    if ft == -10: return tier == 0
    return ft <= tier if ft >= 0 else -ft == tier


fv.shown = shown


def compare(bs, out):
    """each bottle at Legendary beside his picture, turned 0, 45 and 90 degrees, and its four tiers"""
    S_ = 360
    im = Image.new('RGB', (S_ * 8, S_ * len(bs)), (18, 18, 20))
    from PIL import ImageDraw
    d = ImageDraw.Draw(im)
    for r, b in enumerate(bs):
        ref = Image.open(REF / f'{b.key}.png').convert('RGB').crop((280, 0, 1000, 720)).resize((S_, S_))
        im.paste(ref, (0, r * S_)); d.text((6, r * S_ + 6), 'his picture', fill=(240, 220, 170))
        for c, (t, yaw, lab) in enumerate(((3, 0.0, 'Legendary'), (3, 0.8, '45 deg'), (3, 1.57, '90 deg'), (3, 3.14, 'back'),
                                           (0, 0.0, 'Base'), (1, 0.0, 'Tier I'), (2, 0.0, 'Tier II'))):
            fr = Image.fromarray(fv.render(b, t, yaw, S_, pitch=0.0, t=1.3 + c))
            im.paste(fr, ((c + 1) * S_, r * S_)); d.text(((c + 1) * S_ + 6, r * S_ + 6), lab, fill=(200, 200, 200))
    im.save(out)


if __name__ == '__main__':
    keys = [a for a in sys.argv[1:] if a in SPEC] or list(SPEC)
    bs = [build(k) for k in keys]
    if '--turntable' in sys.argv:
        d = pathlib.Path(sys.argv[sys.argv.index('--turntable') + 1]); d.mkdir(parents=True, exist_ok=True)
        compare(bs, d / 'flasks_vs_pictures.jpg')
        if '--clip' in sys.argv: fv.spin_clip(bs, d / 'flasks_turntable.mp4')
    if '--nif' in sys.argv:
        for b in bs:
            for t in range(4): print(fv.write(b, t, False))
            print(fv.write(b, 3, True))
