"""(Noah, Dec 10) the Flask Lock Pistol - the Alchemist's wonder - made from his old reference (its workshop card, wl_mutagen): his
picks "Pistol of the six spells", "One hand, aimed like a spell", "The glass globe" (the flask in the globe glows in the beam's
element), the model "Your old reference", the release "Yes, small changes".

The picture (someone else's art: never committed - build/pistol/ref.jpg, its pistol upscaled 4x with Real-ESRGAN to build/pistol/up.png)
cut as ONE piece on its outline the sickle's way (tools/outlineweapon.py): a rounded body, the picture's colours, its engravings in
the normal map. The glass globe is a real sphere set into the brass ring: clear glass, and inside it the picture's swirling flask
liquid on a second sphere, lit by its glow map - the game sets that glow's colour to the beam's element (src/Gun.cpp PistolGlobe).
The picture's brass strap crosses the globe over the glass, front and back.

    python3 tools/pistol.py [tilt degrees]
"""
import sys, pathlib, shutil
import numpy as np, cv2
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import kitbash
from outlineweapon import rm1

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / 'build' / 'pistol' / 'up.png'
BG = np.array([136, 153, 169], np.float32)            # (the picture's plain ground, BGR)
GLOBE = (1436.0, 281.0, 172.0, 190.0)                   # centre x, y, the glass's radius, the brass ring's outer radius (up.png px)
STRAP = ((1562.0, 152.0), (1307.0, 405.0), 35.0)       # the brass strap over the globe: its centre line and half width
GRIP = (1700.0, 640.0)                                  # held here (the grip's middle): the model's origin
MUZZLE = (58.0, 232.0)                                  # the barrel's mouth
K = 0.02                                                # units per up.png pixel: 36 units long, the globe 7 across
RC = 1.3                                                # the body's half thickness
STEP = 4


def unit(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def masks(img):
    d = np.linalg.norm(cv2.GaussianBlur(img, (0, 0), 1.5) - BG, axis=2)
    m = (d > 34).astype(np.uint8); m[:110] = 0                                # (the title over it left out)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m); m = (lab == 1 + st[1:, 4].argmax()).astype(np.uint8)
    n2, lab2, st2, _ = cv2.connectedComponentsWithStats(1 - m)
    for i in range(1, n2):
        if st2[i, 4] < 4000 and st2[i, 0] > 0 and st2[i, 1] > 0: m[lab2 == i] = 1
    m = (cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.5) > 0.5).astype(np.uint8)
    H, W = m.shape; yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.hypot(xx - GLOBE[0], yy - GLOBE[1])
    (ax, ay), (bx, by), hw = STRAP
    dv = unit(np.array([bx - ax, by - ay])); nv = np.array([-dv[1], dv[0]])
    strap = (np.abs((xx - ax) * nv[0] + (yy - ay) * nv[1]) < hw) & (r < GLOBE[3])
    glass = r < GLOBE[2]
    body = m.copy(); body[glass] = 0                                           # (the globe a hole in the body: the sphere sits in it)
    return m, body, strap & glass, r


def slab(body, img, rc, k):
    """the sickle's way: a grid over the shape, its rim pulled onto the outline, two rounded faces"""
    sdf = cv2.distanceTransform(body, cv2.DIST_L2, 5) - cv2.distanceTransform(1 - body, cv2.DIST_L2, 5)
    sdf = cv2.GaussianBlur(sdf, (0, 0), 1.5)
    d = np.maximum(sdf, 0) * k
    Z = rc * np.sqrt(np.clip(1 - (1 - np.minimum(d, rc) / rc) ** 2, 0, 1))
    ys, xs = np.where(body); x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    H, Wd = body.shape
    gy, gx = np.mgrid[max(0, y0 - 2 * STEP):min(H, y1 + 2 * STEP):STEP, max(0, x0 - 2 * STEP):min(Wd, x1 + 2 * STEP):STEP]
    s = sdf[gy, gx]; inc = s > -STEP * 0.95
    gyy, gxx = np.gradient(sdf)
    idx = -np.ones(inc.shape, int); idx[inc] = np.arange(inc.sum())
    q = inc[:-1, :-1] & inc[1:, :-1] & inc[:-1, 1:] & inc[1:, 1:] & (sdf[gy[:-1, :-1] + STEP // 2, gx[:-1, :-1] + STEP // 2] > -STEP * 0.35)
    a, b_, c, e = idx[:-1, :-1][q], idx[:-1, 1:][q], idx[1:, 1:][q], idx[1:, :-1][q]
    F = np.concatenate([np.stack([a, e, c], 1), np.stack([a, c, b_], 1)])
    E = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1)
    ue, cnt = np.unique(E, axis=0, return_counts=True); rim = np.unique(ue[cnt == 1])
    fx = gx[inc].astype(np.float32); fy = gy[inc].astype(np.float32)
    for _ in range(5):
        sv = rm1(sdf, fx[rim], fy[rim]); ax_ = rm1(gxx.astype(np.float32), fx[rim], fy[rim])
        ay_ = rm1(gyy.astype(np.float32), fx[rim], fy[rim]); l = np.maximum(np.hypot(ax_, ay_), 1e-3)
        fx[rim] -= sv * ax_ / l; fy[rim] -= sv * ay_ / l
    fz = rm1(Z.astype(np.float32), fx, fy); fz[rim] = 0.0
    # (the sickle's lesson: the picture laid along the surface's own arc, so the rounded sides don't take a sliver pulled long)
    dU = np.maximum(rm1(sdf, fx, fy), 0) * k
    arc = np.where(dU < rc, rc * np.arccos(np.clip(1 - dU / rc, -1, 1)), dU + (np.pi / 2 - 1) * rc * np.exp(-(dU - rc) / (1.5 * rc)))
    extra = (arc - dU) / k
    gxv = rm1(gxx.astype(np.float32), fx, fy); gyv = rm1(gyy.astype(np.float32), fx, fy); gl = np.maximum(np.hypot(gxv, gyv), 1e-3)
    tx = fx + gxv / gl * extra; ty = fy + gyv / gl * extra
    return fx, fy, fz, tx, ty, F, rim


def build(tilt):
    img = cv2.imread(str(SRC)).astype(np.float32)
    H, W = img.shape[:2]
    whole, body, strapm, r = masks(img)
    th = np.radians(tilt)
    def place(px, py, z):   # picture pixels to the model: across (X), up (Y), through (Z); turned by the tilt round the grip
        X = (np.asarray(px) - GRIP[0]) * K; Y = (GRIP[1] - np.asarray(py)) * K
        return np.stack([X * np.cos(th) - Y * np.sin(th), X * np.sin(th) + Y * np.cos(th), np.asarray(z, float) + 0 * X], -1)
    # ---- the colours: the whole picture, its ground filled from its own rim, its strap painted over the globe kept
    inner = cv2.erode(whole, np.ones((9, 9), np.uint8))
    fill = cv2.inpaint(np.clip(img, 0, 255).astype(np.uint8), (1 - inner).astype(np.uint8), 6, cv2.INPAINT_TELEA)
    TW, TH = 4096, 2048
    col = cv2.resize(fill, (TW, TH), interpolation=cv2.INTER_LANCZOS4)
    lum = cv2.GaussianBlur(img.max(2), (0, 0), 1.2)
    hp = (cv2.GaussianBlur(lum, (0, 0), 1.6) - cv2.GaussianBlur(lum, (0, 0), 9)) / 22.0
    hgt = cv2.resize(np.clip(hp, -1, 1) * (whole > 0), (TW, TH), interpolation=cv2.INTER_CUBIC)
    # ---- the body
    fx, fy, fz, tx, ty, F, rim = slab(body, img, RC, K)
    nv = len(fx)
    V = np.concatenate([place(fx, fy, fz), place(fx, fy, -fz)])
    UV = np.concatenate([np.stack([tx / W, ty / H], 1)] * 2)
    F2 = np.concatenate([F, F[:, ::-1] + nv])
    part = kitbash.renormal(dict(V=V, UV=UV, F=F2, N=np.zeros_like(V)))
    nr = part['N'][rim] + part['N'][rim + nv]; nr = unit(nr); part['N'][rim] = nr; part['N'][rim + nv] = nr
    # ---- the globe: glass, the liquid inside, the strap over it
    cx, cy, rg, _ = GLOBE
    R = rg * K
    c3 = place(cx, cy, 0.0)
    def ball(rad, nu=64, nvv=40):
        t_ = np.linspace(0, 2 * np.pi, nu + 1); p_ = np.linspace(-np.pi / 2, np.pi / 2, nvv + 1)
        T, P = np.meshgrid(t_, p_, indexing='ij')
        dd = np.stack([np.cos(P) * np.cos(T), np.sin(P), np.cos(P) * np.sin(T)], -1).reshape(-1, 3)
        Fq = []
        for i in range(nu):
            for j in range(nvv):
                a_ = i * (nvv + 1) + j; b2 = a_ + nvv + 1
                Fq += [(a_, b2, a_ + 1), (a_ + 1, b2, b2 + 1)]
        return dd, np.array(Fq)
    dd, Fs = ball(R)
    glassV = c3 + dd * R
    # (picture plane: the front and the back hemispheres both look at the picture's globe face on)
    def globe_uv(dirs, rad):
        px = cx + dirs[:, 0] * rad / K; py = cy - dirs[:, 1] * rad / K
        return np.stack([(px - (cx - rg)) / (2 * rg), (py - (cy - rg)) / (2 * rg)], 1)
    # the liquid: the picture's globe, the strap painted out of it, its swirl as greyscale light the game colours
    gcrop = fill[int(cy - rg):int(cy + rg), int(cx - rg):int(cx + rg)].copy()
    sm = strapm[int(cy - rg):int(cy + rg), int(cx - rg):int(cx + rg)].astype(np.uint8)
    sm = cv2.dilate(sm, np.ones((15, 15), np.uint8))
    gl = cv2.inpaint(gcrop, sm, 12, cv2.INPAINT_TELEA).astype(np.float32)
    L = gl.max(2); L = (L - L.min()) / max(1.0, np.ptp(L))
    swirl = cv2.resize(L, (1024, 1024), interpolation=cv2.INTER_CUBIC)
    rl = 0.86
    liqV = c3 + dd * R * rl
    liqUV = globe_uv(dd, R * rl / rl)                     # (the whole picture's globe over the liquid ball)
    # the strap: its pixels over the glass lifted onto the sphere just outside it, front and back
    sy_, sx_ = np.where(strapm[::3, ::3]); sx_ = sx_ * 3.0; sy_ = sy_ * 3.0
    st = np.zeros(strapm.shape, np.uint8); st[strapm] = 1
    sdf_s = cv2.distanceTransform(st, cv2.DIST_L2, 5)
    gy2, gx2 = np.mgrid[int(cy - rg) - 6:int(cy + rg) + 6:3, int(cx - rg) - 6:int(cx + rg) + 6:3]
    keep = strapm[np.clip(gy2, 0, H - 1), np.clip(gx2, 0, W - 1)]
    idx = -np.ones(keep.shape, int); idx[keep] = np.arange(keep.sum())
    qq = keep[:-1, :-1] & keep[1:, :-1] & keep[:-1, 1:] & keep[1:, 1:]
    a, b_, c, e = idx[:-1, :-1][qq], idx[:-1, 1:][qq], idx[1:, 1:][qq], idx[1:, :-1][qq]
    Fst = np.concatenate([np.stack([a, e, c], 1), np.stack([a, c, b_], 1)])
    spx = gx2[keep].astype(float); spy = gy2[keep].astype(float)
    ux = (spx - cx) / rg; uy = (cy - spy) / rg
    # (the strap a flat band hugging the glass: its own thickness a little proud of it, highest at its middle)
    zz = np.sqrt(np.clip(1 - ux ** 2 - uy ** 2, 0, 1)) * R * 1.0 + 0.18 + 0.12 * np.clip(rm1(sdf_s, spx, spy) / 20.0, 0, 1)
    nst = len(spx)
    strapV = np.concatenate([place(spx, spy, zz), place(spx, spy, -zz)])
    strapUV = np.concatenate([np.stack([spx / W, spy / H], 1)] * 2)
    strapF = np.concatenate([Fst, Fst[:, ::-1] + nst])
    strap = kitbash.renormal(dict(V=strapV, UV=strapUV, F=strapF, N=np.zeros_like(strapV)))
    muzzle = place(MUZZLE[0], MUZZLE[1], 0.0)
    globe_c = c3
    print('pistol:', len(V), 'body vertices;', 'muzzle', np.round(muzzle, 2), 'globe', np.round(globe_c, 2), 'radius', round(R, 2),
          'bounds', np.round(V.min(0), 1), np.round(V.max(0), 1))
    return dict(body=part, strap=strap, glassV=glassV, glassN=dd, glassUV=globe_uv(dd, R), Fs=Fs, liqV=liqV, liqN=dd, liqUV=liqUV,
                col=col, hgt=hgt, swirl=swirl, muzzle=muzzle, globe=globe_c, R=R)


def game(tilt=0.0):
    import priestweapons as pw, gauntlet as g
    from throwdagger import Mesh, height_to_normal
    B = build(tilt)
    g.TEXDIR = ROOT / 'assets' / 'fx' / 'Textures' / 'CurseOfAlduin' / 'alchemist'; g.TEXREL = 'CurseOfAlduin\\alchemist\\'
    pw.MESHDIR = ROOT / 'assets' / 'fx' / 'Meshes' / 'CurseOfAlduin' / 'alchemist'
    kit = lambda A: np.stack([A[:, 0], A[:, 2], A[:, 1]], 1)        # (the kit's frame: across, through, up)
    M = Mesh()
    b = B['body']; nf = len(b['F']) // 2
    M.add('pistol_front', 'm0', kit(b['V']), kit(b['N']), b['UV'], b['F'][:nf])
    M.add('pistol_back', 'm0', kit(b['V']), kit(b['N']), b['UV'], b['F'][nf:])
    s = B['strap']; M.add('pistol_strap', 'm0', kit(s['V']), kit(s['N']), s['UV'], s['F'])
    M.add('pistol_liquid', 'flpliquid', kit(B['liqV']), kit(B['liqN']), B['liqUV'], B['Fs'])
    M.add('pistol_glass', 'flpglass', kit(B['glassV']), kit(B['glassN']), B['glassUV'], B['Fs'])
    col = B['col'][..., ::-1].astype(np.float32)                       # (BGR to RGB)
    nrm = height_to_normal(B['hgt'] * 90, 1.0)
    lumc = col.mean(-1)
    # (Dec 7: "the handle and designs shouldnt be shiny but the blade ... should be shiny") the brass bright, the dark grip wood matte
    warm = np.clip((col[..., 0] - col[..., 2]) / 60.0, 0, 1)
    spec = np.clip(40 + 200 * warm * np.clip(lumc / 140, 0, 1), 0, 255)
    D = g.save(col, 'flasklockpistol_d.dds'); N = g.save(np.dstack([nrm, spec]), 'flasklockpistol_n.dds', True)
    sw = B['swirl'] * 255
    LD = g.save(np.dstack([sw * 0.22, sw * 0.20, sw * 0.18]), 'flasklockpistol_liquid_d.dds')
    LG = g.save(np.dstack([sw, sw, sw]), 'flasklockpistol_liquid_g.dds')
    flat = np.dstack([np.full((256, 256), 128.0), np.full((256, 256), 128.0), np.full((256, 256), 255.0), np.full((256, 256), 255.0)])
    FN = g.save(flat, 'flasklockpistol_flat_n.dds', True)
    gtex = np.dstack([np.full((256, 256), 235.0), np.full((256, 256), 240.0), np.full((256, 256), 245.0), np.full((256, 256), 70.0)])
    GD = g.save(gtex, 'flasklockpistol_glass_d.dds', True)
    mats = {'m0': f'diffuse={D} normal={N} spec=1.8 gloss=110 alpha=0 doublesided=0',
            # (the picture's own flask: orange as drawn - the game sets the colour to the beam's element)
            'flpliquid': f'diffuse={LD} normal={FN} glow={LG} emit=1.0,0.55,0.15 emitmult=1.6 spec=0.8 gloss=80 alpha=0 doublesided=0',
            'flpglass': f'diffuse={GD} normal={FN} spec=3.0 gloss=240 alpha=blend doublesided=0'}
    for m in mats: pw.ROUGH.pop(m, None)
    pw.finish(M, 'flasklockpistol', mats, None, 'WeaponStaff', root='FlaskLockPistol')
    (ROOT / 'build' / 'pistol' / 'points.txt').write_text(
        'muzzle %.3f %.3f %.3f\nglobe %.3f %.3f %.3f %.3f\n' % (*B['muzzle'], *B['globe'], B['R']))


if __name__ == '__main__':
    game(float(sys.argv[1]) if len(sys.argv) > 1 else 0.0)
