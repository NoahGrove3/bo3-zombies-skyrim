"""(Dec 8, Noah's pick: "Reference outline, Skyrim metal") a weapon cut as ONE continuous piece on his reference picture's exact
outline - head, blade and handle flowing together - with clean edges: a rounded body, the blade a thin wedge to one sharp edge,
the picture's designs raised on it; covered in the picture's colours sharpened with Skyrim's own metal and glass grain, and real
Skyrim skulls set into it (tools/kitbash.py). Drawn by tools/turntable.py for his approval before anything goes in game.

    python3 tools/outlineweapon.py sickle <picture.png> <out.npz>
"""
import sys, pathlib
import numpy as np, cv2
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import kitbash

ROOT = pathlib.Path(__file__).resolve().parent.parent
VAN = ROOT / 'build' / 'vanilla' / 'textures'
OUT = ROOT / 'build' / 'outline'

# key: (length in units, the grip's height from the foot (of the length), skulls [(picture x, y, width in picture pixels)],
#       body half-thickness, blade half-thickness, metal grain, glass grain)
W = {'sickle': dict(length=64.0, foot=-27.0, skulls=[(660, 178, 47), (647, 367, 32)], body=1.45, blade=0.8,
                    metal='weapons/daedric/daedricaxe.dds', glass='weapons/glass/glassgreatsword.dds')}
UP = 2          # the picture worked at twice its size (smoother outline)
STEP = 4        # the mesh's grid, in worked pixels


def grain(rel, size, crop=(700, 700, 512)):
    """a Skyrim texture's fine grain alone (its detail over its own blur), tiled to size: multiplies our colours"""
    from PIL import Image
    t = np.asarray(Image.open(VAN / rel).convert('L'), np.float32)
    x, y, n = crop; t = t[y:y + n, x:x + n]
    g = t / (cv2.GaussianBlur(t, (0, 0), 9) + 1.0)
    g = np.concatenate([g, g[:, ::-1]], 1); g = np.concatenate([g, g[::-1]], 0)      # (mirrored: tiles without seams)
    reps = (size[0] // g.shape[0] + 1, size[1] // g.shape[1] + 1)
    return np.clip(np.tile(g, reps)[:size[0], :size[1]], 0.78, 1.22)


def build(key, picture, out):
    w = W[key]
    pic = cv2.imread(str(picture))[..., ::-1]
    big = cv2.resize(pic, None, fx=UP, fy=UP, interpolation=cv2.INTER_CUBIC).astype(np.float32)
    mask = (cv2.GaussianBlur(big.min(2), (0, 0), 1.2) < 205).astype(np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(mask); mask = (lab == 1 + st[1:, 4].argmax()).astype(np.uint8)
    sdf = cv2.distanceTransform(mask, cv2.DIST_L2, 5) - cv2.distanceTransform(1 - mask, cv2.DIST_L2, 5)
    sdf = cv2.GaussianBlur(sdf, (0, 0), 1.0)
    ys, xs = np.where(mask); x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    k = w['length'] / (y1 - y0)                                     # units per worked pixel
    cx = np.median(xs[ys > y0 + 0.7 * (y1 - y0)])                    # the handle's axis
    # the blade: where the picture is green glass
    r, g, b = big[..., 0], big[..., 1], big[..., 2]
    green = ((g > r * 1.35) & (g > b * 1.2) & (g > 55) & (mask > 0)).astype(np.uint8)
    green = cv2.morphologyEx(green, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (41, 41)))
    n, lab, st, _ = cv2.connectedComponentsWithStats(green); green = (lab == 1 + st[1:, 4].argmax()).astype(np.float32)
    wb = cv2.GaussianBlur(green, (0, 0), 14) / np.maximum(cv2.GaussianBlur(mask.astype(np.float32), (0, 0), 14), 0.05)   # (whole to the very rim and point)
    wb = np.clip(wb, 0, 1)
    # the height of one face over the picture
    d = np.maximum(sdf, 0) * k
    Rc = w['body']; zc = Rc * np.sqrt(np.clip(1 - (1 - np.minimum(d, Rc) / Rc) ** 2, 0, 1))
    zb = w['blade'] * (1 - np.exp(-d / 1.1))
    lum = cv2.GaussianBlur(big.max(2), (0, 0), 1.6)
    hp = (cv2.GaussianBlur(lum, (0, 0), 2.0) - cv2.GaussianBlur(lum, (0, 0), 11)) / 22.0
    relief = np.clip(hp, -1, 1) * 0.20 * np.clip((d - 0.25) / 0.8, 0, 1) * (1 - 0.75 * wb)
    Z = zc * (1 - wb) + zb * wb + relief
    # the mesh: a grid over the shape, its rim pulled exactly onto the outline
    H, Wd = mask.shape
    gy, gx = np.mgrid[max(0, y0 - 2 * STEP):min(H, y1 + 2 * STEP):STEP, max(0, x0 - 2 * STEP):min(Wd, x1 + 2 * STEP):STEP]
    s = sdf[gy, gx]
    inc = s > -STEP * 0.95
    gyy, gxx = np.gradient(sdf)
    px = gx.astype(np.float32).copy(); py = gy.astype(np.float32).copy()
    out_ = inc & (s < 0.6)
    for _ in range(3):                                              # (onto the zero line)
        sv = cv2.remap(sdf, px, py, cv2.INTER_LINEAR); ax = cv2.remap(gxx.astype(np.float32), px, py, cv2.INTER_LINEAR); ay = cv2.remap(gyy.astype(np.float32), px, py, cv2.INTER_LINEAR)
        l = np.maximum(np.hypot(ax, ay), 1e-3)
        px = np.where(out_, px - sv * ax / l, px); py = np.where(out_, py - sv * ay / l, py)
    zz = cv2.remap(Z.astype(np.float32), px, py, cv2.INTER_LINEAR); zz = np.where(out_, 0.0, zz)
    idx = -np.ones(inc.shape, int); idx[inc] = np.arange(inc.sum())
    q = inc[:-1, :-1] & inc[1:, :-1] & inc[:-1, 1:] & inc[1:, 1:] & (sdf[gy[:-1, :-1] + STEP // 2, gx[:-1, :-1] + STEP // 2] > -STEP * 0.35)
    a, b_, c, e = idx[:-1, :-1][q], idx[:-1, 1:][q], idx[1:, 1:][q], idx[1:, :-1][q]
    F = np.concatenate([np.stack([a, e, c], 1), np.stack([a, c, b_], 1)])
    # (the rim seen in the first turntable was saw-toothed: grid corners left standing inside the outline) every vertex on the
    # mesh's own open edge is pulled onto the outline and closed to the other face there
    E = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1)
    ue, cnt = np.unique(E, axis=0, return_counts=True); rim = np.unique(ue[cnt == 1])
    fx = px[inc].copy(); fy = py[inc].copy(); fz = zz[inc].copy()
    for _ in range(4):
        sv = cv2.remap(sdf, fx[rim][None], fy[rim][None], cv2.INTER_LINEAR)[0]; ax = cv2.remap(gxx.astype(np.float32), fx[rim][None], fy[rim][None], cv2.INTER_LINEAR)[0]
        ay = cv2.remap(gyy.astype(np.float32), fx[rim][None], fy[rim][None], cv2.INTER_LINEAR)[0]; l = np.maximum(np.hypot(ax, ay), 1e-3)
        fx[rim] -= sv * ax / l; fy[rim] -= sv * ay / l
    fz[rim] = 0.0
    X = (fx - cx) * k; Y = (y1 - fy) * k + w['foot']; Zv = fz
    pad = 8
    U = (fx - (x0 - pad)) / (x1 - x0 + 2 * pad); Vv = (fy - (y0 - pad)) / (y1 - y0 + 2 * pad)
    nv = len(X)
    V = np.concatenate([np.stack([X, Y, Zv], 1), np.stack([X, Y, -Zv], 1)])
    UV = np.concatenate([np.stack([U, Vv], 1)] * 2)
    F = np.concatenate([F, F[:, ::-1] + nv])
    part = kitbash.renormal(dict(V=V, UV=UV, F=F, N=np.zeros_like(V)))
    # the colours: the picture, its white surround filled from its own rim, sharpened with Skyrim's grain
    OUT.mkdir(parents=True, exist_ok=True)
    crop = big[y0 - pad:y1 + pad, x0 - pad:x1 + pad]; cm = mask[y0 - pad:y1 + pad, x0 - pad:x1 + pad]; cw = wb[y0 - pad:y1 + pad, x0 - pad:x1 + pad]
    inner = cv2.erode(cm, np.ones((11, 11), np.uint8))
    fill = cv2.inpaint(np.clip(crop, 0, 255).astype(np.uint8), (1 - inner).astype(np.uint8), 5, cv2.INPAINT_TELEA).astype(np.float32)
    TH = 2048; TW = int(round(TH * crop.shape[1] / crop.shape[0] / 4)) * 4
    col = cv2.resize(fill, (TW, TH), interpolation=cv2.INTER_LANCZOS4); wbt = cv2.resize(cw, (TW, TH))[..., None]
    gm = grain(w['metal'], (TH, TW))[..., None]; gg = grain(w['glass'], (TH, TW), (900, 300, 256))[..., None]
    col = col * ((gm ** 0.9) * 0.8 * (1 - wbt) + (gg ** 0.5) * wbt)   # (his note: "Darker, near black")
    col = np.clip(col, 0, 255).astype(np.uint8)
    tex = OUT / f'{key}_d.png'; cv2.imwrite(str(tex), col[..., ::-1])
    part.update(tex=np.array([str(tex), '']), tint=(1.0, 1.0, 1.0), glow=0.0, name='Body')
    P = [part]
    for sx, sy, sw in w['skulls']:
        ux = (sx * UP - cx) * k; uy = (y1 - sy * UP) * k + w['foot']; sc = sw * UP * k / 12.4
        zf = float(cv2.remap(Z.astype(np.float32), np.float32([[sx * UP]]), np.float32([[sy * UP]]), cv2.INTER_LINEAR)[0, 0])
        P += kitbash.skull((ux, uy + 0.1 * sc * 12, zf - 0.02 * sc * 9), sc, (0.12, 0.15, 0.135))
    np.savez(out, n=len(P), **{f'{kk}{i}': np.array(p[kk]) for i, p in enumerate(P) for kk in ('V', 'N', 'UV', 'F')},
             **{f'tex{i}': np.array(p['tex'][:2]) for i, p in enumerate(P)}, **{f'tint{i}': np.array(p.get('tint', (1, 1, 1))) for i, p in enumerate(P)},
             **{f'glow{i}': np.array(p.get('glow', 0.0)) for i, p in enumerate(P)})
    print(key, len(V), 'vertices', len(F), 'triangles', np.round(V.min(0), 1), np.round(V.max(0), 1), 'texture', col.shape)
    wbv = cv2.remap(wb, fx[None], fy[None], cv2.INTER_LINEAR)[0]; dv = np.maximum(cv2.remap(sdf, fx[None], fy[None], cv2.INTER_LINEAR)[0], 0) * k
    hcrop = Z[y0 - pad:y1 + pad, x0 - pad:x1 + pad]
    return dict(P=P, col=col, wbt=wbt[..., 0], height=cv2.resize(hcrop.astype(np.float32), (TW, TH)), grain=gm[..., 0], X=X, Y=Y, Z=Zv, wb=wbv, d=dv, F0=F[:len(F) // 2], UV0=np.stack([U, Vv], 1))


def game(key, picture):
    """(his approval, Dec 8: "Approved, put it in game ... Looks very well done") the approved model as the game's: its colour,
    normal and shine maps, the blade's glow, the skulls in dark metal - and the acid as the blade's own surface (his pick "On the
    blade itself"): the blade's very triangles again, a hair above them, in flowing liquid acid, more of the blade each tier"""
    import shutil, tempfile
    import priestweapons as pw, gauntlet as g, acidlook2
    from throwdagger import Mesh, height_to_normal
    from PIL import Image
    B = build(key, picture, pathlib.Path(tempfile.gettempdir()) / f'{key}_outline.npz')
    g.TEXDIR = ROOT / 'assets' / 'fx' / 'Textures' / 'CurseOfAlduin' / 'ref'; g.TEXREL = 'CurseOfAlduin\\ref\\'
    pw.MESHDIR = ROOT / 'assets' / 'fx' / 'Meshes' / 'CurseOfAlduin' / 'ref'
    kit = lambda A: np.stack([A[:, 0], A[:, 2], A[:, 1]], 1)        # (the kit's frame: across, through, up)
    M = Mesh(); body = B['P'][0]
    M.add(f'{key}_body', 'm0', kit(body['V']), kit(body['N']), body['UV'], body['F'])
    for i, sk in enumerate(B['P'][1:]): M.add(f'{key}_skull{i}', 'm1', kit(sk['V']), kit(sk['N']), sk['UV'], sk['F'])
    TH, TW = 2048, 1024
    rs = lambda A, i=cv2.INTER_AREA: cv2.resize(A, (TW, TH), interpolation=i)
    col = rs(B['col']).astype(np.float32); wbt = rs(B['wbt']); hgt = rs(B['height']); gr = rs(B['grain'])
    nrm = height_to_normal(hgt * 60 + (gr - 1) * 6 * (1 - wbt), 1.0)
    # (Dec 7: "the handle and designs shouldnt be shiny but the blade of the weapons should be shiny")
    spec = 30 + 225 * np.clip(wbt * 1.2, 0, 1) + 40 * (1 - wbt) * np.clip(col.mean(-1) / 90, 0, 1)
    D = g.save(col, f'{key}_0_d.dds'); Nn = g.save(np.dstack([nrm, np.clip(spec, 0, 255)]), f'{key}_0_n.dds', True)
    f = col / 255.0; bright = np.clip((f.max(-1) - f.min(-1) - 0.25) / 0.35, 0, 1) * np.clip((f.max(-1) - 0.25) / 0.3, 0, 1)
    G = g.save(col * bright[..., None], f'{key}_0_g.dds')
    mats = {'m0': f'diffuse={D} normal={Nn} spec=1.6 gloss=90 alpha=0 doublesided=0 glow={G} emit=0.15,1.0,0.3 emitmult=1.2'}
    # the skulls: Skyrim's own skull, its texture darkened to the head's metal (made on his PC from his game's files, not committed)
    sk = np.asarray(Image.open(VAN / 'actors/skeleton/skeleton.dds').convert('RGB').resize((1024, 1024)), np.float32)
    skn = np.asarray(Image.open(VAN / 'actors/skeleton/skeleton_n.dds').convert('RGBA').resize((1024, 1024)), np.float32)
    skn[..., 3] = 70
    SD = g.save(sk * [0.16, 0.20, 0.18], f'{key}_1_d.dds'); SN = g.save(skn, f'{key}_1_n.dds', True)
    mats['m1'] = f'diffuse={SD} normal={SN} spec=0.8 gloss=60 alpha=0 doublesided=0'
    for m in ('m0', 'm1'): pw.ROUGH.pop(m, None)
    pw.finish(M, key, mats, None, 'WeaponAxe')
    MD = ROOT / 'assets' / 'fx' / 'Meshes' / 'CurseOfAlduin'
    shutil.copyfile(MD / 'ref' / f'{key}.nif', MD / 'classweap' / f'{key}.nif')     # (the file the game holds: src/Classes.cpp OurLook)
    # ---- the acid: the blade's own surface
    X, Y, Zf, wbv, dv, F0 = B['X'], B['Y'], B['Z'], B['wb'], B['d'], B['F0']
    bl = wbv > 0.5; tip = np.argmin(np.where(bl & (X < X.min() + 6), Y, 1e9)); far = np.hypot(X - X[tip], Y - Y[tip])
    sN = far / far[bl].max()                                      # 0 at the point .. 1 at the head
    FX = acidlook2.FX
    for t in (1, 2, 3):
        reach = [0, 0.5, 0.8, 1.05][t]
        fade = np.clip((reach - sN) / 0.3, 0, 1); fade = fade * fade * (3 - 2 * fade)
        # a wet film: full along the cutting edge, thinning away up the blade's face; none on the head
        alpha = np.clip((wbv - 0.35) / 0.5, 0, 1) * fade * (0.30 + 0.70 * np.exp(-dv / 1.3)) * [0, 0.75, 0.9, 1.0][t]
        use = (alpha[F0] > 0.02).any(1); Fu = F0[use]; ids = np.unique(Fu); re = -np.ones(len(X), int); re[ids] = np.arange(len(ids))
        L = []
        for face, zf in (('a', 1.0), ('b', -1.0)):
            L.append(f'shape film{face} tex={FX}acid_film.dds color=1,1,1,1 scale=1.0 blend=alpha single=0 vscroll={-0.06:.3f} at=0,0,0')
            for i in ids: L.append(f'v {X[i]:.3f} {Y[i]:.3f} {zf * (Zf[i] + 0.035):.3f} {min(dv[i] / 3.2, 1.0):.4f} {sN[i] * 2.2:.4f} 1 1 1 {alpha[i]:.3f}')
            for a_, b_, c_ in re[Fu]: L.append(f't {a_} {b_} {c_}' if zf > 0 else f't {a_} {c_} {b_}')
        # the drop gathering at the point and falling (ours, tools/acidlook2.py's flipbook)
        for kdrop, (ox, ph) in enumerate([(0.0, 0.0)] + ([(1.3, 1.1)] if t == 3 else [])):
            L.append(f'shape drop{kdrop} tex={FX}acid_drip.dds color=1,1,1,1 scale=1.0 blend=alpha billboard=2 single=0 flip=8x4 fps={13 + 2 * kdrop} phase={ph:.2f} at={X[tip] + 0.15 + ox:.2f},{Y[tip] - 2.9 + 1.2 * kdrop:.2f},0')
            wq, hq = 1.4, 3.0
            for XX, YY, u, vv in ((-wq, hq, 0, 0), (wq, hq, 1 / 8, 0), (wq, -hq, 1 / 8, 1 / 4), (-wq, -hq, 0, 1 / 4)): L.append(f'v {XX:.2f} {YY:.2f} 0 {u} {vv} 1 1 1 1')
            L += ['t 0 1 2', 't 0 2 3']
        for look in 'def': acidlook2.write(L, f'sickleacid_{look}_{t}.nif')     # (one look now: the three picks' files all carry it)
    print('tip', X[tip], Y[tip])


if __name__ == '__main__':
    if sys.argv[1] == 'game': game(sys.argv[2], sys.argv[3])
    else: build(sys.argv[1], sys.argv[2], sys.argv[3])
