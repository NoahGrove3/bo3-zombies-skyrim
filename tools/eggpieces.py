"""(Dec 17) batch B: the Easter eggs' eleven pieces from his pictures (references/eleven2/egg_*.png), built the way batch A's were
(tools/trialpieces.py): the piece itself clean - the magic drawn round it cut out of its outline and painted back as the piece's own
material - and that magic made as real particle systems in the altar's style. His picks (Dec 17, 18:25-18:35): "Copy from pictures";
Skyrim's dragon emblem (spell ring, quench stone, brazier) replaced by our own winged dragon (the altar heart stone's); one reel of all 11.

    python3 tools/eggpieces.py build [names...]
    python3 tools/eggpieces.py preview [names...]   -> build/eggpieces/egg_preview.mp4"""
import math, os, pathlib, subprocess, sys
import numpy as np
import cv2
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import trialpieces as TP
import altarstones as AS
import trialsolids as TS

OUT = ROOT / 'build' / 'eggpieces'
OUT.mkdir(parents=True, exist_ok=True)
REF = ROOT / 'references' / 'eleven2'
MESHD = TP.MESHD
GT = 'CurseOfAlduin\\egg\\'
TEXD = TP.FX / 'Textures' / 'CurseOfAlduin' / 'egg'
rng = np.random.default_rng(1218)
TP.OUT = OUT          # (trialpieces' helpers - glow_points, edge_points, model_frame, graft - read and write here)
sysdef = TP.sysdef

GREEN = (0.30, 0.95, 0.25)
GOLD = (1.00, 0.62, 0.16)
FIRE = (1.00, 0.45, 0.10)
STEAM = (0.80, 0.82, 0.86)
FROST = (0.75, 0.90, 1.00)
VIOLET = TP.VIOLET
BLUE = TP.BLUE
ICE = (0.55, 0.85, 1.00)

# (Dec 17, 19:40: his "Go ahead and do 1-4") the pieces built from the clean pictures ElevenLabs made of his (egg_<x>_clean.png, every
# drawn effect taken out); the light comes back from his original, aligned, where it lit the piece itself (runes, cracks, edges) - glow:
# 'sat' (any strongly coloured light) or a hue; gbox/gcut: keep or drop the light inside picture-pixel boxes (x0, y0, x1, y1); carve: our
# winged dragon (the altar heart stone's) cut where Skyrim's emblem was - its picture quad (tl, tr, br, bl) and its light's colour (None:
# carved only)
FLAT = {
    'blackwood':  dict(pic='egg_blackwood', height=30.0, thick=0.55, texh=1024, cells=40, glow='green', col=GREEN, ground=False),
    'bladeshard': dict(pic='egg_bladeshard', height=26.0, thick=0.10, texh=1024, cells=40, glow='sat', col=GOLD, ground=False),
    'bonepillar': dict(pic='egg_bonepillar', height=260.0, thick=0.45, texh=2048, cells=50, glow='violet', col=VIOLET, ground=True,
                       gbox=[(560, 60, 700, 420)]),
    'spearice':   dict(pic='egg_spearhead_ice', height=60.0, thick=0.35, texh=1024, cells=40, glow='blue', col=ICE, ground=False,
                       gbox=[(700, 40, 1150, 420)], gthr=0.05, thresh=0.05, selflit=0.22,
                       carve=dict(quad=[(697, 296), (737, 278), (749, 318), (709, 336)], col=None, depth=0.6)),
    'spineshard': dict(pic='egg_spineshard', height=40.0, thick=0.45, texh=1024, cells=40, glow=None, col=BLUE, ground=False),
    'spiritstone': dict(pic='egg_spiritstone', height=150.0, thick=0.32, texh=2048, cells=50, glow='sat', col=(1.0, 1.0, 1.0), ground=True,
                        gcut=[(0, 560, 1280, 720)]),
    'chainstake': dict(pic='egg_colossus_chains', height=150.0, thick=0.40, texh=2048, cells=50, glow='sat', col=(1.0, 1.0, 1.0), ground=True,
                       crop=(0.0, 0.36), cutbox=[(284, 0, 480, 560)], thresh=0.05, carve=dict(quad=[(205, 170), (243, 168), (252, 226), (212, 229)], col=None, depth=0.7)),
}
EMIT = {'blackwood': 1.6, 'bladeshard': 2.0, 'bonepillar': 1.8, 'spearice': 1.2, 'spineshard': 1.0, 'spiritstone': 2.0, 'chainstake': 1.6}

# (the round ones: tools/eggturn.py) - stands on its foot, the preview camera's height, the light's strength
ROUND = {'spellring': dict(ground=True, elev=0.75, dist=1.45), 'brassfitting': dict(ground=True, elev=0.6, dist=1.7), 'quenchstone': dict(ground=True, elev=0.45, dist=1.9),
         'brazier': dict(ground=True, elev=0.35, dist=2.1), 'chainrun': dict(ground=False, elev=0.35, dist=0.85)}
REMIT = {'spellring': 1.6, 'brassfitting': 1.3, 'quenchstone': 1.6, 'brazier': 1.2, 'chainrun': 1.6}


def align(o, c):
    """his original laid onto the clean picture (ElevenLabs keeps the framing within a few pixels; ECC takes out the rest)"""
    go = cv2.cvtColor(o, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255; gc = cv2.cvtColor(c, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255
    k = 0.5; a = cv2.resize(go, None, fx=k, fy=k); b = cv2.resize(gc, None, fx=k, fy=k)
    W = np.eye(2, 3, dtype=np.float32)
    try: _, W = cv2.findTransformECC(b, a, W, cv2.MOTION_AFFINE, (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 200, 1e-6), None, 5)
    except cv2.error: pass
    W[:, 2] /= k
    return cv2.warpAffine(o, W, (c.shape[1], c.shape[0]), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)


def light_of(cfg, clean, m):
    """the light his original carried on the piece itself, in its own colour (picture space, 0..1 RGB)"""
    o = np.asarray(Image.open(REF / f"{cfg['pic']}.png").convert('RGB'))
    if o.shape != clean.shape: o = cv2.resize(o, (clean.shape[1], clean.shape[0]))
    of = align(o, clean).astype(np.float32) / 255; cf = clean.astype(np.float32) / 255
    if cfg['glow'] == 'sat':
        sat = of.max(-1) - of.min(-1); sc = cf.max(-1) - cf.min(-1)
        raw = np.clip((sat - sc - 0.12) / 0.3, 0, 1) * np.clip((of.max(-1) - 0.3) / 0.3, 0, 1)
    else:
        raw = np.clip((AS.hue_of(of, cfg['glow']) - AS.hue_of(cf, cfg['glow']) - cfg.get('gthr', 0.06)) / 0.25, 0, 1) * np.clip((of.max(-1) - 0.2) / 0.3, 0, 1)
    hp = np.clip(raw - cv2.GaussianBlur(raw, (0, 0), 9) * 0.8, 0, 1)     # (fine lines only: the drawn mist and flame across it are particles)
    g = np.clip(hp * 1.6, 0, 1) * cv2.erode(m, np.ones((9, 9), np.uint8))
    H, W = g.shape
    if cfg.get('gbox'):
        keep = np.zeros_like(g)
        for x0, y0, x1, y1 in cfg['gbox']: keep[y0:y1, x0:x1] = 1
        g = g * cv2.GaussianBlur(keep, (0, 0), 6)
    for x0, y0, x1, y1 in cfg.get('gcut', []):
        cut = np.zeros_like(g); cut[y0:y1, x0:x1] = 1; g = g * (1 - cv2.GaussianBlur(cut, (0, 0), 10))
    if cfg.get('carve'):   # (Skyrim's emblem's old light taken out where it stood)
        q = np.array(cfg['carve']['quad'], np.float32); c0 = q.mean(0); r = float(np.linalg.norm(q - c0, axis=1).max()) * 1.5
        yy, xx = np.mgrid[:H, :W]; g = g * np.clip((np.hypot(xx - c0[0], yy - c0[1]) - r) / 6, 0, 1)
    gc = of / np.maximum(of.max(-1, keepdims=True), 1e-3)              # (its colour, at full strength)
    gc = cv2.GaussianBlur(gc, (0, 0), 2.5)
    return np.clip(gc * g[..., None], 0, 1)


def dragon_in(quad, shape):
    """our winged dragon (the altar heart stone's) laid into a picture quad (tl, tr, br, bl), soft-edged 0..1"""
    dm = np.asarray(Image.open(OUT / 'dragon_mask.png').convert('L'), np.float32) / 255
    h, w = dm.shape
    Hm = cv2.getPerspectiveTransform(np.float32([(0, 0), (w, 0), (w, h), (0, h)]), np.float32(quad))
    return np.clip(cv2.warpPerspective(cv2.GaussianBlur(dm, (0, 0), 3), Hm, (shape[1], shape[0]), flags=cv2.INTER_AREA), 0, 1)


def dragon_light(dm):
    """the dragon's light as Skyrim's emblem's was in his pictures: its outline bright, its body only faintly lit"""
    k = max(3, int(round(np.sqrt(dm.sum()) * 0.05)) | 1)
    edge = np.clip(dm - cv2.erode(dm, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))), 0, 1)
    return np.clip(cv2.GaussianBlur(edge, (0, 0), 0.8) * 1.4 + dm * 0.28, 0, 1)


def carve_dragon(img, quad, depth=0.6):
    """the dragon cut into the surface as a groove: its floor darker, a lit lip on one side and a shadowed one on the other"""
    f = img.astype(np.float32) / 255
    dm = dragon_in(quad, f.shape)
    gx = cv2.Sobel(cv2.GaussianBlur(dm, (0, 0), 1.0), cv2.CV_32F, 1, 0, ksize=3); gy = cv2.Sobel(cv2.GaussianBlur(dm, (0, 0), 1.0), cv2.CV_32F, 0, 1, ksize=3)
    lip = np.clip(-(gx * -0.6 + gy * -0.8) * 0.5, -1, 1)              # (light from the upper left: the lower-right lip catches it)
    out = f * (1 - depth * 0.55 * dm[..., None]) + lip[..., None] * 0.18 * depth
    return (np.clip(out, 0, 1) * 255).astype(np.uint8), dm


def mask_for(name, cfg):
    src = REF / f"{cfg['pic']}_clean.png"
    img = np.asarray(Image.open(src).convert('RGB'))
    mp = OUT / f"{cfg['pic']}_clean_mask.npy"
    if cfg.get('thresh'):   # (clear ice and a dark stake against pure black: the backdrop itself is the cut, not rembg)
        f = cv2.GaussianBlur(img.max(-1).astype(np.float32) / 255, (0, 0), 1.5)
        m = (f > cfg['thresh']).astype(np.uint8)
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
        inv = 1 - m; n2, lab2, st2, _ = cv2.connectedComponentsWithStats(inv)
        for i in range(1, n2):
            x, y, w, h, area = st2[i]
            if x > 0 and y > 0 and x + w < m.shape[1] and y + h < m.shape[0] and area < 2500: m[lab2 == i] = 1
    elif mp.exists(): m = np.load(mp)
    else: m = AS.cutout(src)[1]; np.save(mp, m)
    if cfg.get('crop'):   # (a part of the picture only: the chains' stake)
        a, b = cfg['crop']; W = m.shape[1]
        m = m.copy(); m[:, :int(W * a)] = 0; m[:, int(W * b):] = 0
        for x0, y0, x1, y1 in cfg.get('cutbox', []): m[y0:y1, x0:x1] = 0
        n, lab, st, _ = cv2.connectedComponentsWithStats(m)
        m = (lab == 1 + st[1:, 4].argmax()).astype(np.uint8)
    if cfg.get('strip'):   # (the drawn flames or mist round it cut off the outline before anything else: wherever the magic's hue is
        #  strong, opened away, and only the largest piece kept)
        f = img.astype(np.float32) / 255
        hz = cv2.GaussianBlur(AS.hue_of(f, cfg['hue']), (0, 0), 3) > cfg['strip']
        dt = cv2.distanceTransform(m, cv2.DIST_L2, 5)
        cutm = hz & (dt < 40)
        m = (m & ~cv2.dilate(cutm.astype(np.uint8), np.ones((7, 7), np.uint8)).astype(bool)).astype(np.uint8)
        m = cv2.morphologyEx(m, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15)))
        n, lab, st, _ = cv2.connectedComponentsWithStats(m)
        m = (lab == 1 + st[1:, 4].argmax()).astype(np.uint8)
    return img, m


def detint(png, hue):
    """(the drawn magic's colour cast on the piece's own surface - violet haze on the bones, blue flame-light on the spine - taken out:
    each cast texel's saturation pulled down to the piece's own tone, its light kept)"""
    im = cv2.imread(str(png), cv2.IMREAD_UNCHANGED)
    f = im[..., :3][..., ::-1].astype(np.float32) / 255
    cast = np.clip(AS.hue_of(f, hue) / 0.12, 0, 1)
    lum = f @ np.array([0.3, 0.59, 0.11], np.float32)
    tone = np.median(f[cast < 0.2], 0); tone = tone / max(1e-3, float(tone @ np.array([0.3, 0.59, 0.11])))
    neutral = np.clip(lum[..., None] * tone, 0, 1)
    out = f * (1 - cast[..., None]) + neutral * cast[..., None]
    im[..., :3] = (np.clip(out, 0, 1)[..., ::-1] * 255).astype(np.uint8)
    cv2.imwrite(str(png), im)


def dds(src, name, alpha=False, size=2048):
    TEXD.mkdir(parents=True, exist_ok=True)
    im = Image.open(src) if not isinstance(src, Image.Image) else src
    if size and max(im.size) > size:
        k = size / max(im.size); im = im.resize((max(4, int(im.width * k) // 4 * 4), max(4, int(im.height * k) // 4 * 4)), Image.LANCZOS)
    else:
        im = im.resize((max(4, im.width // 4 * 4), max(4, im.height // 4 * 4)), Image.LANCZOS)
    import assets
    assets.write_dds_mips(im, TEXD / name, 'DXT5' if alpha else 'DXT1')
    return GT + name


# (round 2, Dec 17, his pick "Real geometry + depth") each flat piece one closed solid - front and back meeting at the outline, no side
# wall - its shape across from what it is (round: wood, bone, stone; plate: the blade), the picture's own depth raised in the mesh
RELIEF = {
    'blackwood':  dict(profile='round', kz=0.42, detail=0.05),
    'bladeshard': dict(profile='plate', thick=0.55, edge=34.0, detail=0.008),
    'bonepillar': dict(profile='round', kz=0.5, detail=0.07, groove=3.0),
    'spineshard': dict(profile='round', kz=0.55, detail=0.06),
    'spiritstone': dict(profile='round', kz=0.38, detail=0.035, groove=2.5),
    'chainstake': dict(profile='round', kz=0.8, detail=0.05, rim=10, unwrap=True),
}


def depth_of(name, img):
    import depthmap as D
    p = OUT / f'depth_{name}.npy'
    if p.exists():
        d = np.load(p)
        if d.shape == img.shape[:2]: return d
    d = D.depth(img, tile=644); np.save(p, d)
    return d


def build_relief(name):
    import eggrelief as ER
    c = FLAT[name]; r = RELIEF[name]
    img, m = mask_for(name, c)
    gl = light_of(c, img, m) if c['glow'] else np.zeros(img.shape, np.float32)
    if c.get('selflit'): gl = np.maximum(gl, img.astype(np.float32) / 255 * c['selflit'] * m[..., None])
    if c.get('carve'):
        img, dm = carve_dragon(img, c['carve']['quad'], c['carve'].get('depth', 0.6))
        if c['carve']['col'] is not None: gl = np.maximum(gl, dragon_light(dm)[..., None] * np.array(c['carve']['col'], np.float32) * 0.9)
    dp = depth_of(c['pic'].replace('egg_', ''), np.asarray(Image.open(REF / f"{c['pic']}_clean.png").convert('RGB')))
    return ER.build(name, img, m, dp, gl, c['height'], texh=c['texh'] if c['texh'] >= 2048 else 2048, **r)


def build_cauldron():
    """(Dec 18, 22:14: "the brazier looks terrible" - his pick "Skyrim's cauldron") the Brewing's vessel is Skyrim's own iron cauldron
    (meshes\\clutter\\common\\cauldronempty02.nif, its own textures from the game - nothing of ours on it), the brew fire of many
    colours rising out of its mouth. The model holds Skyrim's geometry: git-ignored, shipped from the build like the _sky_ heads."""
    import shutil
    src = pathlib.Path('/mnt/user-data/uploads/un_tmp/cauld/meshes/clutter/common/cauldronempty02.nif')
    nif = MESHD / 'egg' / 'brazier.nif'
    shutil.copy(src, nif)
    # the preview's copy: its mesh and the game's kettle textures, under the piece's own name
    tmp = OUT / 'cauldron_raw.obj'
    subprocess.run([str(TP.TOOLS / 'nifobj'), str(src), str(tmp)], check=True, capture_output=True)
    lines = [('usemtl brazier' if ln.startswith('usemtl ') else ln) for ln in tmp.read_text().splitlines() if not ln.startswith('mtllib')]
    (OUT / 'brazier.obj').write_text('\n'.join(lines) + '\n')
    T_ = pathlib.Path('/mnt/user-data/uploads/un_tmp/cauld/textures/clutter')
    Image.open(T_ / 'kettle01.dds').convert('RGB').save(OUT / 'brazier_d.png')
    Image.open(T_ / 'kettle01_n.dds').convert('RGBA').save(OUT / 'brazier_n.png')
    Image.new('RGB', (4, 4)).save(OUT / 'brazier_g.png')
    return nif


def build_chainstake():
    """(Dec 18, round 3: "the chain is like painted on the model when the chain should be wrapped around it") the stake built bare - the
    picture's coil of chain taken out of it (the stake's own stone carried down through the band, mirrored from above it) - and the
    chain wound round it as real interlocking stone links (tools/eggturn.py's chain, the same links as the chain run), two turns as
    his picture has them"""
    import eggrelief as ER, eggturn as T
    c = FLAT['chainstake']; r = RELIEF['chainstake']
    img, m = mask_for('chainstake', c)
    img = img.copy(); m = m.copy()
    y0b, y1b = 304, 498                                   # (the coil's band in his picture)
    L0, R0, L1, R1 = 140, 269, 109, 274                    # (the stake's own edges just above and below it)
    src = img.copy()
    for y in range(y0b, y1b):
        t = (y - y0b) / (y1b - y0b)
        lt, rt = int(L0 + (L1 - L0) * t), int(R0 + (R1 - R0) * t)
        m[y, :] = 0; m[y, lt:rt + 1] = 1
        ys = max(120, 2 * y0b - y)                       # (the stone above the band, mirrored down into it)
        xs_ = np.nonzero(m[ys])[0]
        if not len(xs_): continue
        ls, rs = xs_.min(), xs_.max()
        xx = np.linspace(ls, rs, rt - lt + 1)
        row = np.stack([np.interp(xx, np.arange(src.shape[1]), src[ys, :, k]) for k in range(3)], -1)
        f = np.clip((y - (y1b - 24)) / 24.0, 0, 1)        # (eased into the stone below the band)
        img[y, lt:rt + 1] = (row * (1 - f) + src[y, lt:rt + 1] * f).astype(np.uint8)
    gl = light_of(c, img, m) if c['glow'] else np.zeros(img.shape, np.float32)
    gl[y0b:y1b] = gl[[max(120, 2 * y0b - y) for y in range(y0b, y1b)]] * m[y0b:y1b, :, None]
    if c.get('carve'):
        img, dm = carve_dragon(img, c['carve']['quad'], c['carve'].get('depth', 0.6))
    dp = depth_of(c['pic'].replace('egg_', ''), np.asarray(Image.open(REF / f"{c['pic']}_clean.png").convert('RGB')))
    dp = dp.copy(); dp[y0b:y1b] = dp[[max(120, 2 * y0b - y) for y in range(y0b, y1b)]]
    info = ER.build('chainstake', img, m, dp, gl, c['height'], texh=2048, **r)
    # the coil: links round the stake's own body at each height (its half-width from the built mask, its depth the round profile's)
    mb = np.asarray(Image.open(OUT / 'chainstake_m.png')) > 0
    texh, texw, W, H = info['texh'], info['texw'], info['W'], info['height']
    ys, xs = np.nonzero(m); pad = 12
    py0 = max(0, ys.min() - pad); h0 = min(m.shape[0], ys.max() + pad + 1) - py0
    rowtex = lambda y: (y - py0) / h0 * texh
    def body(zu):   # (its centre X and half-width at height zu, in units)
        row = int(np.clip((1 - zu / H) * texh, 0, texh - 1)); xr = np.nonzero(mb[row])[0]
        return ((xr.min() + xr.max()) / 2 / texw - 0.5) * W, (xr.max() - xr.min()) / 2 / texw * W
    upp = H / h0
    zA, zB = (1 - rowtex(y1b - 30) / texh) * H, (1 - rowtex(y0b + 18) / texh) * H
    Lk, Wk, rk = 30.0 * upp / 0.227 * 0.227, 14.0, 2.8     # (a link's length, width and stone thickness, units - his picture's)
    Lk = 31.0
    turns, pts = 2.0, []
    for i in range(4000):
        th = i / 3999 * turns * 2 * math.pi
        zu = zA + (zB - zA) * i / 3999
        cx, hw = body(zu)
        a = hw + rk * 1.2; b = r['kz'] * hw + rk * 1.2
        pts.append((cx + a * math.sin(th), -b * math.cos(th), zu))
    pts = np.array(pts); seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    pitch = Lk - 4 * rk
    nl = int(seg[-1] / pitch)
    M = T.Mesh()
    V1, T1, F1 = TP.read_obj(OUT / 'chainstake.obj')
    M.add('chainstake', V1, T1, [(a_[0], b_[0], c_[0]) for _, a_, b_, c_ in F1])
    for li in range(nl):
        s0 = li * pitch + pitch / 2
        j = int(np.searchsorted(seg, s0)); j = min(max(j, 1), len(pts) - 2)
        P = pts[j]; tg = pts[j + 1] - pts[j - 1]; tg /= np.linalg.norm(tg)
        cx, _ = body(P[2])
        out = np.array([P[0] - cx, P[1], 0.0]); out -= tg * out.dot(tg); out /= np.linalg.norm(out) + 1e-9
        up = np.cross(tg, out)
        Vl, UVl, Fl = T.link_mesh(Lk, Wk, rk)
        Vl = np.array(Vl)
        ax2 = up if li % 2 == 0 else out                  # (flat on the stone, then standing out from it: they interlock)
        Vw = P[None, :] + Vl[:, :1] * tg[None, :] + Vl[:, 1:2] * ax2[None, :] + Vl[:, 2:3] * np.cross(tg, ax2)[None, :]
        if li % 2 == 1: Fl = [(a_, c_, b_) for a_, b_, c_ in Fl]
        M.add('chainrun', Vw, UVl, Fl)
    M.write(OUT / 'chainstake.obj', 'chainstake')
    lines = [f'in {OUT / "chainstake.obj"}', f'out {MESHD / "egg" / "chainstake.nif"}', 'scale 1', 'ground 1']
    for mt, em in (('chainstake', EMIT['chainstake']), ('chainrun', 1.6)):
        dd = dds(OUT / f'{mt}_d.png', f'{mt}_d.dds'); nn, gg = dds(OUT / f'{mt}_n.png', f'{mt}_n.dds', True), dds(OUT / f'{mt}_g.png', f'{mt}_g.dds')
        lines.append(f'mat {mt} diffuse={dd} normal={nn} glow={gg} emit=1,1,1 emitmult={em} spec=0.25 gloss=28')
    jf = OUT / 'chainstake.job'; jf.write_text('\n'.join(lines) + '\n')
    rr = subprocess.run([str(TP.TOOLS / 'modelconv'), str(jf)], capture_output=True, text=True)
    print('chainstake |', (rr.stdout.strip() or rr.stderr.strip())[-160:], f'| {nl} links')
    if rr.returncode: raise SystemExit('modelconv failed: chainstake')
    nif = MESHD / 'egg' / 'chainstake.nif'
    subprocess.run([str(TP.TOOLS / 'fxbreathe'), str(nif), '4'], capture_output=True)
    return nif


def build_spearice():
    """(round 2: "the spear looks painted on the surface of the ice. It needs to look like it's inside of the ice") two solids: the
    spearhead itself (cut out of his clean picture - GrabCut on its outline, build/eggpieces/spear_mask.npy) and round it the block of
    clear ice, see-through where it is clear and solid white where it is frosted, the spear painted out of it"""
    import eggrelief as ER, eggturn as T
    c = FLAT['spearice']
    img, m = mask_for('spearice', c)
    sm = np.load(OUT / 'spear_mask.npy').astype(np.uint8) & m
    dp = depth_of('spearhead_ice', img)
    gl = light_of(c, img, m)
    imgc, dm = carve_dragon(img, c['carve']['quad'], c['carve'].get('depth', 0.6))
    ys, xs = np.nonzero(m); upp = c['height'] / (ys.max() - ys.min() + 1)          # (units per picture pixel)
    sy, sx = np.nonzero(sm)
    # the spear: its own solid, a little slimmer than round
    ER.build('spearice_spear', imgc, sm, dp, gl * sm[..., None], (sy.max() - sy.min() + 1 + 24) * upp, texh=2048, profile='round', kz=0.55, detail=0.03, pad=12, rim=6, unwrap=True)
    # the ice: the spear painted out (the ice it sits in carried across), its clearness as alpha
    ice = cv2.inpaint(img, cv2.dilate(sm, np.ones((9, 9), np.uint8)), 11, cv2.INPAINT_TELEA)
    info = ER.build('spearice', ice, m, dp, gl * (1 - cv2.dilate(sm, np.ones((9, 9), np.uint8)))[..., None] * 0.6 + ice.astype(np.float32) / 255 * 0.10 * m[..., None],
                    c['height'], texh=2048, profile='round', kz=0.5, detail=0.04, pad=12, rim=10, unwrap=True)
    d = np.asarray(Image.open(OUT / 'spearice_d.png').convert('RGB')).astype(np.float32) / 255
    lum = d @ np.array([0.3, 0.59, 0.11], np.float32)
    a = np.clip(0.12 + (lum - 0.40) / 0.40 * 0.70, 0.10, 0.85)   # (clear ice see-through, frost and rime solid white)
    Image.fromarray(np.dstack([(d * 255).astype(np.uint8), (a * 255).astype(np.uint8)]), 'RGBA').save(OUT / 'spearice_d.png')
    # both in one model: the spear placed where his picture has it inside the ice
    V1, T1, F1 = TP.read_obj(OUT / 'spearice.obj'); V2, T2, F2 = TP.read_obj(OUT / 'spearice_spear.obj')
    pad = 12
    cx_ice = (xs.min() - pad + xs.max() + pad + 1) / 2; cx_sp = (sx.min() - pad + sx.max() + pad + 1) / 2
    z_ice0 = ys.max() + pad + 1; z_sp0 = sy.max() + pad + 1
    V2 = V2.copy(); V2[:, 0] += (cx_sp - cx_ice) * upp; V2[:, 2] += (z_ice0 - z_sp0) * upp
    M = T.Mesh()
    M.add('spearice_spear', V2, T2, [(a_[0], b_[0], c_[0]) for _, a_, b_, c_ in F2])
    M.add('spearice', V1, T1, [(a_[0], b_[0], c_[0]) for _, a_, b_, c_ in F1])
    M.write(OUT / 'spearice.obj', 'spearice')
    lines = [f'in {OUT / "spearice.obj"}', f'out {MESHD / "egg" / "spearice.nif"}', 'scale 1', 'ground 0']
    for mt, alpha in (('spearice_spear', None), ('spearice', 'blend')):
        dd = dds(OUT / f'{mt}_d.png', f'{mt}_d.dds', alpha is not None)
        nn, gg = dds(OUT / f'{mt}_n.png', f'{mt}_n.dds', True), dds(OUT / f'{mt}_g.png', f'{mt}_g.dds')
        lines.append(f'mat {mt} diffuse={dd} normal={nn} glow={gg} emit=1,1,1 emitmult=1.2 spec={0.45 if alpha else 0.35} gloss=60' + (f' alpha={alpha}' if alpha else ''))
    jf = OUT / 'spearice.job'; jf.write_text('\n'.join(lines) + '\n')
    r = subprocess.run([str(TP.TOOLS / 'modelconv'), str(jf)], capture_output=True, text=True)
    print('spearice |', (r.stdout.strip() or r.stderr.strip())[-160:])
    if r.returncode: raise SystemExit('modelconv failed: spearice')
    nif = MESHD / 'egg' / 'spearice.nif'
    subprocess.run([str(TP.TOOLS / 'fxbreathe'), str(nif), '4'], capture_output=True)
    return nif


def write_nif1(name, ground, emit, spec=0.25, gloss=28, alpha=None):
    """one closed solid, one material"""
    d = dds(OUT / f'{name}_d.png', f'{name}_d.dds', alpha is not None)
    n, g = dds(OUT / f'{name}_n.png', f'{name}_n.dds', True), dds(OUT / f'{name}_g.png', f'{name}_g.dds')
    nif = MESHD / 'egg' / f'{name}.nif'
    am = f' alpha={alpha}' if alpha else ''
    lines = [f'in {OUT / (name + ".obj")}', f'out {nif}', 'scale 1', f'ground {1 if ground else 0}',
             f'mat {name} diffuse={d} normal={n} glow={g} emit=1,1,1 emitmult={emit} spec={spec} gloss={gloss}{am}']
    jf = OUT / f'{name}.job'; jf.write_text('\n'.join(lines) + '\n')
    r = subprocess.run([str(TP.TOOLS / 'modelconv'), str(jf)], capture_output=True, text=True)
    print(name, '|', (r.stdout.strip() or r.stderr.strip())[-160:])
    if r.returncode: raise SystemExit('modelconv failed: ' + name)
    subprocess.run([str(TP.TOOLS / 'fxbreathe'), str(nif), '4'], capture_output=True)
    return nif


def build_flat(name):
    c = FLAT[name]
    img, m = mask_for(name, c)
    gl = light_of(c, img, m) if c['glow'] else np.zeros(img.shape, np.float32)
    if c.get('selflit'):   # (clear ice: light through it - its own colour glows faintly, so it reads as ice and not grey stone)
        gl = np.maximum(gl, img.astype(np.float32) / 255 * c['selflit'] * m[..., None])
    if c.get('carve'):
        img, dm = carve_dragon(img, c['carve']['quad'], c['carve'].get('depth', 0.6))
        if c['carve']['col'] is not None: gl = np.maximum(gl, dm[..., None] * np.array(c['carve']['col'], np.float32) * 0.9)
    info = AS.build(name, c['pic'], c['height'], c['thick'], c['texh'], c['cells'], hue='blue', OUT=OUT, REF=REF, mask=(img, m),
                    glowcut=1.0, nscale=0.15, paint='glow', glowimg=gl)
    TS.vol(name, info, OUT, bulge=0.0, rimk=0.6, carve=0.10, lump=0.06, taper=0.2)
    TS.rock_side(name, OUT, grain=0.3, cracks=False)
    return info


def write_nif(name, col, ground, emit):
    d, n, g = dds(OUT / f'{name}_d.png', f'{name}_d.dds'), dds(OUT / f'{name}_n.png', f'{name}_n.dds', True), dds(OUT / f'{name}_g.png', f'{name}_g.dds')
    sd, sn = dds(OUT / f'{name}_side_d.png', f'{name}_side_d.dds'), dds(OUT / f'{name}_side_n.png', f'{name}_side_n.dds', True)
    nif = MESHD / 'egg' / f'{name}.nif'
    nif.parent.mkdir(parents=True, exist_ok=True)
    lines = [f'in {OUT / (name + ".obj")}', f'out {nif}', 'scale 1', f'ground {1 if ground else 0}',
             f'mat {name} diffuse={d} normal={n} glow={g} emit={col[0]},{col[1]},{col[2]} emitmult={emit} spec=0.25 gloss=28',
             f'mat {name}_side diffuse={sd} normal={sn} spec=0.2 gloss=24']
    jf = OUT / f'{name}.job'; jf.write_text('\n'.join(lines) + '\n')
    r = subprocess.run([str(TP.TOOLS / 'modelconv'), str(jf)], capture_output=True, text=True)
    print(name, '|', (r.stdout.strip() or r.stderr.strip())[-160:])
    if r.returncode: raise SystemExit('modelconv failed: ' + name)
    subprocess.run([str(TP.TOOLS / 'fxbreathe'), str(nif), '4'], capture_output=True)
    return nif


def pts_where(name, ground, n, test):
    """points on the piece's own surface (front or back faces) that pass test(p)"""
    V, T, F, _ = TP.model_frame(name, ground)
    tris = [(a, b, c) for m, a, b, c in F if not m.endswith('_side')]
    out, tries = [], 0
    while len(out) < n and tries < n * 600:
        tries += 1
        a, b, c = tris[rng.integers(len(tris))]
        u, v = rng.random(), rng.random()
        if u + v > 1: u, v = 1 - u, 1 - v
        p = V[a[0]] * (1 - u - v) + V[b[0]] * u + V[c[0]] * v
        if test(p): out.append(tuple(float(x) for x in p))
    return out


def edge_pts(name, ground, n, zmax=None, zmin=None):
    """points round the piece's outline - its side wall, or (a closed solid) where its front and back meet"""
    V, T, F, _ = TP.model_frame(name, ground)
    if any(m.endswith('_side') for m, *_ in F): return TP.edge_points(name, ground, n, zmax=zmax, zmin=zmin)
    ay = np.abs(V[:, 1]); cand = V[ay <= max(ay.max() * 0.08, 0.05)]
    if zmax is not None: cand = cand[cand[:, 2] <= zmax]
    if zmin is not None: cand = cand[cand[:, 2] >= zmin]
    if not len(cand): return []
    pick = cand[rng.integers(len(cand), size=n)]
    return [tuple(float(x) for x in p) for p in pick]


def bounds(name, ground):
    V, _, _, _ = TP.model_frame(name, ground)
    return V.min(0), V.max(0)


def egg_systems(name):
    """each piece's particles, copied from what is drawn in his original picture, in the altar's style (fine motes, sparks, wisps)"""
    g = FLAT[name]['ground'] if name in FLAT else True
    lo, hi = bounds(name, g); size = float(max(hi - lo))
    if name == 'blackwood':      # (green smoke curling up off its glowing cracks)
        lit = TP.glow_points(name, g, 120, 0.25)
        return [sysdef('bw_wisp', lit, 30, (2.6, 0.6), (3.4, 0.8), (4, 2), 8, GREEN, 0.035, fade=(0.2, 0.7), scale=(0.5, 2.4), axis=(0, 0, 1), decl=(0.25, 0.2), hot=1.0),
                sysdef('bw_mote', lit, 10, (1.6, 0.5), (0.18, 0.06), (3, 2), 3, GREEN, 0.9, fade=(0.1, 0.5), hot=1.5)]
    if name == 'bladeshard':     # (gold flame licking along its back edge, embers lifting off it)
        top = edge_pts(name, g, 160, zmin=lo[2] + (hi[2] - lo[2]) * 0.35)
        return [sysdef('bs_flame', top, 200, (0.6, 0.2), (3.2, 0.6), (10, 4), 16, FIRE, 0.10, fade=(0.08, 0.6), scale=(1.3, 0.3), axis=(0, 0, 1), decl=(0.15, 0.1), hot=1.6),
                sysdef('bs_ember', top, 12, (1.4, 0.5), (0.14, 0.05), (10, 5), 6, GOLD, 1.0, fade=(0.05, 0.5), hot=1.8)]
    if name == 'bonepillar':     # (violet mist rolling round its foot and up its bones; motes off the runes)
        foot = [(math.cos(a) * r, math.sin(a) * r * 0.8, rng.uniform(0, 30)) for a, r in zip(rng.uniform(0, 2 * math.pi, 140), rng.uniform(30, 95, 140))]
        body = edge_pts(name, g, 80, zmax=lo[2] + (hi[2] - lo[2]) * 0.75)
        runes = TP.glow_points(name, g, 60, 0.25)
        return [sysdef('bp_mist', foot + body, 90, (3.4, 0.9), (20, 6), (8, 5), 4, VIOLET, 0.09, fade=(0.25, 0.7), scale=(0.7, 2.2), hot=0.9),
                sysdef('bp_mote', runes + body, 10, (2.0, 0.6), (0.4, 0.12), (6, 3), 4, VIOLET, 0.9, fade=(0.1, 0.5), hot=1.5)]
    if name == 'spearice':       # (cold breath sinking off the ice, frost glints)
        rim = edge_pts(name, g, 140)
        lit = TP.glow_points(name, g, 60, 0.12) or rim
        return [sysdef('si_cold', rim, 40, (2.8, 0.7), (8, 2), (3, 2), -4, FROST, 0.07, fade=(0.2, 0.7), scale=(0.6, 2.0), hot=0.8),
                sysdef('si_glint', lit + rim[:40], 16, (0.7, 0.3), (0.22, 0.07), (2, 1), 0, FROST, 1.0, fade=(0.1, 0.5), hot=2.0)]
    if name == 'spineshard':     # (his picture: blue flame trailing off it, frost glints in it)
        rim = edge_pts(name, g, 200)
        return [sysdef('ss_flame', rim, 260, (0.6, 0.2), (3.2, 0.6), (10, 4), 14, BLUE, 0.12, fade=(0.08, 0.6), scale=(1.3, 0.3), axis=(-0.6, 0, 0.8), decl=(0.25, 0.15), hot=1.6),
                sysdef('ss_mote', rim, 14, (1.4, 0.5), (0.16, 0.05), (6, 3), 2, FROST, 1.0, fade=(0.1, 0.5), hot=1.8)]
    if name == 'spiritstone':    # (fire off the swirl's top arm, frost glints on its left, violet sparks on its right, blue mist at its foot)
        V0, _, _, _ = TP.model_frame(name, g); hw = float(V0[:, 0].max()); hd = float(V0[:, 1].max())
        lit = TP.glow_points(name, g, 400, 0.2)
        zc = lo[2] + (hi[2] - lo[2]) * 0.6
        fire = [p for p in lit if p[2] > zc + 12][:80]; frost = [p for p in lit if p[2] <= zc + 12 and p[0] < 0][:80]; shock = [p for p in lit if p[2] <= zc + 12 and p[0] >= 0][:80]
        base = [(math.cos(a) * hw * rng.uniform(0.9, 1.15), math.sin(a) * hd * rng.uniform(0.9, 1.4), rng.uniform(0, 8)) for a in rng.uniform(0, 2 * math.pi, 140)]
        return [sysdef('sp_fire', fire, 120, (0.7, 0.25), (3.6, 0.8), (14, 5), 18, FIRE, 0.14, fade=(0.08, 0.6), scale=(1.3, 0.3), axis=(0, -0.3, 1), decl=(0.15, 0.1), hot=1.6),
                sysdef('sp_frost', frost, 16, (1.2, 0.4), (0.25, 0.08), (3, 2), -2, FROST, 1.0, fade=(0.1, 0.5), hot=1.9),
                sysdef('sp_spark', shock, 40, (0.25, 0.1), (0.2, 0.06), (30, 12), 0, VIOLET, 1.0, fade=(0.02, 0.3), hot=2.2),
                sysdef('sp_mist', base, 80, (2.8, 0.7), (14, 4), (8, 4), 6, BLUE, 0.10, fade=(0.2, 0.7), scale=(0.7, 2.2), hot=1.0)]
    if name == 'spellring':      # (his picture: thin blue light rising off every rune, fine sparks hanging over the ring)
        lit = TP.glow_points(name, g, 400, 0.3)
        over = [(p[0] * rng.uniform(0.7, 1.05), p[1] * rng.uniform(0.7, 1.05), p[2] + rng.uniform(10, 80)) for p in lit[:120]]
        return [sysdef('sr_rise', lit, 200, (1.1, 0.4), (7.0, 1.5), (26, 10), 10, BLUE, 0.20, fade=(0.1, 0.6), scale=(0.5, 1.6), axis=(0, 0, 1), decl=(0.05, 0.05), hot=1.4),
                sysdef('sr_spark', over, 24, (2.0, 0.6), (0.3, 0.1), (3, 2), 2, BLUE, 1.0, fade=(0.2, 0.5), hot=1.8)]
    if name == 'brassfitting':   # (his picture: a green light deep inside the ring - a few fine green motes rising out of it)
        V0, _, _, _ = TP.model_frame(name, g); R = float(V0[:, 0].max())
        inside = [(math.cos(a) * R * 0.6, math.sin(a) * R * 0.6, rng.uniform(0.5, 4)) for a in rng.uniform(0, 2 * math.pi, 60)]
        return [sysdef('bf_mote', inside, 6, (1.8, 0.5), (0.08, 0.03), (1.5, 1), 1.5, GREEN, 0.9, fade=(0.2, 0.5), hot=1.6)]
    if name == 'quenchstone':    # (his picture: soft steam curling up off the water)
        R = float(hi[0]) * 0.97; zw = float(hi[2] - (hi[2] - lo[2]) * 0.27)
        water = [(math.cos(a) * r, math.sin(a) * r, zw + 1) for a, r in zip(rng.uniform(0, 2 * math.pi, 160), np.sqrt(rng.uniform(0, 1, 160)) * R * 0.72)]
        return [sysdef('qs_steam', water, 30, (3.6, 0.9), (16, 4), (9, 4), 5, STEAM, 0.25, fade=(0.25, 0.7), scale=(0.6, 2.6), axis=(0, 0, 1), decl=(0.25, 0.2), hot=0.9)]
    if name == 'brazier':        # (his picture: a brew fire of many colours - orange, violet, green and blue flame twisting up out of the bowl, sparks)
        V0, _, F0, _ = TP.model_frame(name, g)
        # (Dec 18, his pick "Skyrim's cauldron": the brew fire over the cauldron's own mouth - its top ring of vertices)
        ztop_ = float(V0[:, 2].max()); rim = [p for p in V0 if p[2] > ztop_ - 2.5]
        ztop = float(max(p[2] for p in rim)); R = float(max(abs(p[0]) for p in rim)) * 0.85
        # (Dec 19, his note: "make them only visible if you're looking inside of the pot ... rising out of the middle") born deep in
        # the pot's middle, small, so from straight on the wall hides them until they rise out of its mouth
        bed = [(math.cos(a) * r, math.sin(a) * r, ztop - 16 + rng.uniform(0, 4)) for a, r in zip(rng.uniform(0, 2 * math.pi, 200), np.sqrt(rng.uniform(0, 1, 200)) * R * 0.33)]
        out = []
        for nm, col in (('bz_fire_o', FIRE), ('bz_fire_v', VIOLET), ('bz_fire_g', GREEN), ('bz_fire_b', BLUE)):
            out.append(sysdef(nm, bed, 60, (1.5, 0.35), (3.4, 0.9), (26, 7), 16, col, 0.2, fade=(0.08, 0.6), scale=(1.2, 0.3), axis=(0, 0, 1), decl=(0.08, 0.06), hot=1.5))
        out.append(sysdef('bz_spark', bed, 18, (1.4, 0.5), (0.2, 0.06), (24, 10), 10, GOLD, 1.0, fade=(0.05, 0.5), hot=1.9))
        return out
    if name == 'chainrun':       # (violet energy crawling along the links, motes drifting off)
        lit = TP.glow_points(name, g, 300, 0.012)
        return [sysdef('cr_crackle', lit, 90, (0.3, 0.12), (0.8, 0.25), (12, 6), 0, VIOLET, 0.9, fade=(0.03, 0.4), scale=(1.4, 0.4), hot=2.0),
                sysdef('cr_mote', lit, 14, (2.0, 0.6), (0.2, 0.06), (5, 3), 3, VIOLET, 0.9, fade=(0.1, 0.5), hot=1.6)]
    if name == 'chainstake':     # (violet energy crawling along its cracks and the chain, motes drifting off)
        lit = TP.glow_points(name, g, 160, 0.2)
        return [sysdef('cs_crackle', lit, 80, (0.3, 0.12), (0.8, 0.25), (14, 6), 0, VIOLET, 0.9, fade=(0.03, 0.4), scale=(1.4, 0.4), hot=2.0),
                sysdef('cs_haze', lit, 30, (2.0, 0.5), (7, 2), (3, 2), 3, VIOLET, 0.08, fade=(0.2, 0.7), scale=(0.6, 2.0)),
                sysdef('cs_mote', lit, 10, (2.0, 0.6), (0.25, 0.08), (6, 3), 4, VIOLET, 0.9, fade=(0.1, 0.5), hot=1.6)]
    return []


def build(only=None):
    import eggturn as T
    for name in ROUND:   # (the round ones turned: tools/eggturn.py)
        if only and name not in only: continue
        if name == 'brazier':   # (Skyrim's cauldron made finer: tools/cauldron.py does it all, its brew fire too)
            subprocess.run([sys.executable, str(pathlib.Path(__file__).parent / 'cauldron.py')], check=True); continue
        nif = getattr(T, f'build_{name}')()
        TP.graft(nif, egg_systems(name), f'egg_{name}')
    for name in FLAT:
        if only and name not in only: continue
        c = FLAT[name]
        if name == 'spearice':
            nif = build_spearice()
        elif name == 'chainstake':
            nif = build_chainstake()
        elif name in RELIEF:
            build_relief(name)
            nif = write_nif1(name, c['ground'], EMIT[name])
        else:
            build_flat(name)
            nif = write_nif(name, (1.0, 1.0, 1.0), c['ground'], EMIT[name])
        sy = egg_systems(name)
        if sy: TP.graft(nif, sy, f'egg_{name}')


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['build']: build(a[1:])
