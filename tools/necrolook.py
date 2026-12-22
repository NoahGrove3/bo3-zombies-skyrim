"""(Noah, Dec 21, 19:20-19:35) the Necromancer's looks, in his words and picks.

The scythe: "I want the same visuals style we used for the alchemist per tier" (tools/sicklelook.py):
  Base         just the weapon - its painted runes and eyes made dark, nothing lit
  Tier I       Staff_glow: the runes, the cracks (its plates', the skull's) and the skull's eyes pulse violet
  Tier II      PSYS_t2_*: dark violet mist and fine motes born on those same runes, cracks and eyes, in the blade's own space
  Legendary    Staff_edge_et3: the cutting edge glows violet

The Bonelord's Greatblade (a wonder: all of it, always): "definitely something purple" - his pick **Soul cage**:
  Soulcaller_glow      the spine's runes and the skull's eyes, pulsing violet
  Soulcaller_cagelight the dark gaps between the ribs lit from within, breathing slowly
  Soulcaller_cagesoul  wisps of soul light drifting up inside those gaps (Skyrim's cloud tile, only its bright wisps showing)
  PSYS_t0_*            wisps and motes slipping out between the ribs, front and back

    python3 tools/necrolook.py scythe | greatblade | wisps | cleave | portal
"""
import json, os, pathlib, shutil, sys
import numpy as np, cv2
from PIL import Image
from skimage.graph import route_through_array

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import sicklelook as S
import weaponvfx as W
W.BLSHEET = {}

MESH = ROOT / 'assets/fx/Meshes/CurseOfAlduin'
TEX = ROOT / 'assets/fx/Textures/CurseOfAlduin/classweap'
FXTEX = ROOT / 'assets/fx/Textures/CurseOfAlduin/fx'
WORK = ROOT / 'build' / 'necrolook'; WORK.mkdir(parents=True, exist_ok=True)
T = pathlib.Path('/home/claude/tools')
VIOLET, DEEP, PALE = (0.62, 0.22, 1.0), (0.38, 0.10, 0.85), (0.80, 0.55, 1.0)
el = lambda n: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n))
rng = np.random.default_rng(1221)
f2 = lambda c: ','.join(f'{v:.2f}' for v in c)


def dds(a, path, comp='dxt1', mips=12):
    a = (np.clip(a, 0, 1) * 255).astype(np.uint8)
    png = WORK / (path.stem + '.png'); Image.fromarray(a if a.ndim == 3 else np.dstack([a] * 3)).save(png)
    S.run('convert', png, '-define', f'dds:compression={comp}', '-define', f'dds:mipmaps={mips}', path)
    return 'textures\\' + str(path.relative_to(ROOT / 'assets/fx/Textures')).replace('/', '\\')


def paint(src): return np.array(Image.open(src).convert('RGB')).astype(np.float32) / 255
def lum(D): return D @ np.array([.3, .59, .11], np.float32)
def comps(m, area=0, length=0):
    n, lab, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8), 8)
    k = np.zeros(n, bool); k[1:] = (st[1:, 4] >= area) & (np.maximum(st[1:, 2], st[1:, 3]) >= length)
    return k[lab]


def footprint(G, Tc, names, H, Wd):
    m = np.zeros((H, Wd), np.uint8)
    for g in names:
        uv = Tc[G[g][:, :, 1]]; px = np.stack([uv[..., 0] * Wd, (1 - uv[..., 1]) * H], -1)
        for t in np.round(px).astype(np.int32): cv2.fillPoly(m, [t], 1)
    return m > 0


def shell(L, name, opts, V, Tc, N, G, names, keep, alpha, lift, uvof=None):
    """the model's own faces where keep says, lifted a hair off its surface"""
    idx = {}; vs, fs = [], []
    Nn = N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-9)
    for g in names:
        for f in G[g]:
            if not keep(f): continue
            t = []
            for v, ti, ni in f:
                k = (v, ti, ni)
                if k not in idx:
                    idx[k] = len(vs); p = V[v] + Nn[ni] * lift
                    uv = uvof(V[v]) if uvof else (Tc[ti, 0], 1 - Tc[ti, 1])
                    vs.append((*p, *uv, alpha(v, ti), *Nn[ni]))
                t.append(idx[k])
            fs.append(t)
    L.append(f'shape {name} {opts}')
    for q in vs:
        L.append('v %.4f %.4f %.4f %.5f %.5f 1 1 1 %.3f' % q[:6]); L.append('n %.4f %.4f %.4f' % q[6:])
    L += ['t %d %d %d' % tuple(t) for t in fs]
    assert len(vs) < 65000, (name, len(vs))
    return len(fs)


def write(L, base, out, drops=()):
    job = WORK / 'job.txt'; job.write_text(f'base {base}\nout {out}\n' + ''.join(f'drop {d}\n' for d in drops) + '\n'.join(L) + '\n')
    S.run(T / 'fxwrite', job)


def graft(nif, sys_, tag):
    out = []
    tint = {s['name']: s['tint'] for s in sys_}
    for ln in W.spec_lines(sys_):
        out.append(ln)
        if ln.startswith('sys '):
            out.append('set tint %.3f %.3f %.3f' % tint[ln.split()[1]])
            s = next(q for q in sys_ if q['name'] == ln.split()[1])
            if s.get('once'): out.append(f"set once {s['once']}")
    (WORK / f'{tag}_psys.txt').write_text('\n'.join(out) + '\n')
    print(S.run(T / 'psysgraft', nif, nif, WORK / f'{tag}_psys.txt').strip().splitlines()[-1])
    keep = ('name', 'kit', 'rate', 'life', 'size', 'speed', 'grav', 'axis', 'decl', 'alpha', 'hot', 'fade', 'scale', 'tint', 'once')
    (WORK / f'{tag}_psys.json').write_text(json.dumps([dict({k: s.get(k) for k in keep}, P=np.round(s['P'], 2).tolist()) for s in sys_]))


def sysd(name, kit, P, rate, life, size, speed, grav, tint, alpha, hot, axis=None, decl=None, fade=(0.2, 0.55), scale=None, once=None):
    return dict(name=name, kit=kit, P=np.asarray(P), rate=rate, life=life, size=size, speed=speed, grav=grav, col=(1, 1, 1), tint=tint, alpha=alpha,
                hot=hot, world=False, axis=axis, decl=decl, fade=fade, scale=scale or ((1.0, 0.6) if kit == 'mote' else (0.7, 1.5)), once=once)


def clusters(P, k):
    _, lab, _ = cv2.kmeans(P.astype(np.float32), k, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 50, 0.01), 4, cv2.KMEANS_PP_CENTERS)
    return [P[lab.ravel() == i] for i in range(k)]


# ------------------------------------------------------------------------------------------------ the scythe
RUNES = [(285, 45, 332, 82), (368, 45, 428, 92), (470, 60, 538, 112), (568, 75, 652, 142), (700, 120, 776, 186), (803, 188, 896, 238), (855, 215, 942, 278), (935, 288, 1098, 392)]
EYES = [(1278, 742, 1372, 868), (1218, 872, 1312, 945)]
CRACKS = [[(985, 212), (978, 265), (940, 292), (905, 298)], [(945, 425), (1000, 412), (1040, 445), (1008, 472), (952, 465)],
          [(1040, 447), (1085, 500), (1125, 520), (1185, 580)], [(1085, 500), (1082, 560), (1095, 610)],
          [(1368, 800), (1440, 795), (1476, 780), (1532, 806)], [(1476, 780), (1462, 735), (1455, 690)]]
S1 = lambda x, y: (x / 1.6 + 40, y / 1.6)   # (these were read off a 1.6x view of the sheet that began at column 40)


def scythe_masks(D):
    L = lum(D); H, Wd = L.shape
    rune = np.zeros((H, Wd), np.float32); eye = rune.copy(); crack = rune.copy()
    for b in RUNES:
        (x0, y0), (x1, y1) = S1(b[0], b[1]), S1(b[2], b[3]); s = np.s_[int(y0):int(y1) + 1, int(x0):int(x1) + 1]
        bg = cv2.GaussianBlur(L, (0, 0), 7)[s]
        m = np.clip((L[s] - np.maximum(bg + 0.10, 0.36)) / 0.16, 0, 1); rune[s] = np.maximum(rune[s], m * comps(m > 0.25, 10, 7))
    for b in EYES:
        (x0, y0), (x1, y1) = S1(b[0], b[1]), S1(b[2], b[3]); s = np.s_[int(y0):int(y1) + 1, int(x0):int(x1) + 1]
        r, g, bl = D[s][..., 0], D[s][..., 1], D[s][..., 2]
        m = cv2.morphologyEx(((bl > g * 1.45) & (bl > r * 1.05) & (bl > 0.10)).astype(np.uint8), cv2.MORPH_CLOSE, el(5)); m = comps(m, 60)
        d = cv2.distanceTransform(m.astype(np.uint8), cv2.DIST_L2, 5); eye[s] = np.maximum(eye[s], np.clip(d / max(d.max() * 0.7, 1), 0, 1) * (0.45 + 0.55 * np.clip(L[s] / 0.35, 0, 1)))
    cost = 0.02 + np.clip(cv2.GaussianBlur(L, (0, 0), 0.8), 0, 1) ** 1.5
    for ln in CRACKS:
        for a, b in zip(ln, ln[1:]):
            (xa, ya), (xb, yb) = S1(*a), S1(*b)
            path, _ = route_through_array(cost, (int(ya), int(xa)), (int(yb), int(xb)), fully_connected=True, geometric=True)
            cv2.polylines(crack, [np.array([(x, y) for y, x in path], np.int32)], False, 1.0, 2, cv2.LINE_AA)
    return cv2.GaussianBlur(rune, (0, 0), 0.6), cv2.GaussianBlur(crack, (0, 0), 0.7), cv2.GaussianBlur(eye, (0, 0), 1.0)


def round_masks(D):
    """what glows, on the round head's own sheet (tools/scythehead.py): the strokes, cracks and eyes found again in the picture's own
    paint, each looked for only where the approved ones (the old sheet's) were"""
    from scipy.spatial import cKDTree
    import scythehead as R
    old = paint(WORK / 'staff_d_src.dds'); parts = scythe_masks(old); H0, W0 = parts[0].shape
    V, Tc, N, G = S.load_obj(WORK / 'staff_flat.obj'); F = np.concatenate([G[g].reshape(-1, 3) for g in ('M2:1', 'M5:3')]); F = F[(N[F[:, 2], 2] > .8) & (V[F[:, 0], 1] > 36)]
    tree = cKDTree(Tc[F[:, 1]] * [W0, H0]); a = R.PARTS['head']; x0, _, _, y1 = a['win']; u0, v0, ku, kv = a['at']
    def carry(xy):
        """old sheet pixels -> the new sheet's (through the model)"""
        xy = np.asarray(xy, float); d, k = tree.query(np.c_[xy[:, 0], H0 - xy[:, 1]], k=6); p = V[F[k, 0], :2].mean(1)
        return np.c_[u0 + (p[:, 0] - x0) * ku, v0 + (y1 - p[:, 1]) * kv]
    H, Wd = D.shape[:2]; L = lum(D); near = []
    for m, r in zip(parts, (71, 9, 41)):
        y, x = np.nonzero(m > .3); q = np.round(carry(np.c_[x, y])).astype(int); n = np.zeros((H, Wd), np.uint8)
        k = (q[:, 0] >= 0) & (q[:, 0] < Wd) & (q[:, 1] >= 0) & (q[:, 1] < H); n[q[k, 1], q[k, 0]] = 1; near.append(cv2.dilate(n, el(r)) > 0)
    bg = cv2.GaussianBlur(L, (0, 0), 14); rune = np.clip((L - np.maximum(bg + 0.12, 0.40)) / 0.18, 0, 1) * near[0] * (cv2.GaussianBlur(D[..., 2], (0, 0), 9) > cv2.GaussianBlur(D[..., 1], (0, 0), 9) * 1.10)
    rune = rune * comps(rune > .25, 25, 14)
    r_, g_, b_ = D[..., 0], D[..., 1], D[..., 2]
    e = cv2.morphologyEx(((b_ > g_ * 1.45) & (b_ > r_ * 1.05) & (b_ > .10) & near[2]).astype(np.uint8), cv2.MORPH_CLOSE, el(9)); e = comps(e, 250); eye = np.zeros((H, Wd), np.float32)
    n, lab = cv2.connectedComponents(e.astype(np.uint8)); dt = cv2.distanceTransform(e.astype(np.uint8), cv2.DIST_L2, 5)
    for i in range(1, n): q = lab == i; eye[q] = np.clip(dt[q] / max(dt[q].max() * .7, 1), 0, 1) * (0.45 + 0.55 * np.clip(L[q] / .35, 0, 1))
    crack = np.zeros((H, Wd), np.float32); cost = 0.02 + np.clip(cv2.GaussianBlur(L, (0, 0), 1.2), 0, 1) ** 1.5
    # (the plates' cracks carried over; the skull's read off his picture in the model's own units)
    skull = [[(8.3, 42.85), (9.0, 42.75), (10.4, 43.05), (11.95, 43.7), (13.3, 42.75), (14.0, 42.35), (14.6, 42.85)], [(11.95, 43.7), (11.75, 44.9), (11.3, 46.2), (10.75, 47.3)], [(14.0, 42.35), (13.9, 41.3)]]
    lines = [np.round(carry([S1(*a_) for a_ in ln])).astype(int) for ln in CRACKS[:4]] + [np.round([(u0 + (x - x0) * ku, v0 + (y1 - y) * kv) for x, y in ln]).astype(int) for ln in skull]
    for q in lines:
        for A, B_ in zip(q, q[1:]):
            lo, hi = np.maximum(np.minimum(A, B_) - 26, 0), np.minimum(np.maximum(A, B_) + 26, [Wd - 1, H - 1]); sub = cost[lo[1]:hi[1] + 1, lo[0]:hi[0] + 1]
            path, _ = route_through_array(sub, tuple((A - lo)[::-1]), tuple((B_ - lo)[::-1]), fully_connected=True, geometric=True)
            cv2.polylines(crack, [np.array([(x + lo[0], y + lo[1]) for y, x in path], np.int32)], False, 1.0, 4, cv2.LINE_AA)
    return cv2.GaussianBlur(rune.astype(np.float32), (0, 0), 0.8), cv2.GaussianBlur(crack, (0, 0), 1.2), cv2.GaussianBlur(eye, (0, 0), 2.0)


def cutting_edge():
    """the blade's inner curve, tip to where its broken plates begin, off the sculpted head's own outline; and the height of its faces"""
    import scythehead as R
    q = np.load(WORK / 'round.npz'); M, Z = q['head_M'], q['head']; K = R.K; x0, _, _, y1 = R.PARTS['head']['win']
    xs = np.arange(int((-42.1 - x0) * K), int((-9.0 - x0) * K)); xs = xs[M[:, xs].any(0)]
    ys = (M.shape[0] - M[::-1, xs].argmax(0)).astype(np.float32); ys = cv2.GaussianBlur(cv2.medianBlur(ys.reshape(1, -1), 5), (0, 0), 4).ravel()
    c = np.stack([xs / K + x0, y1 - ys / K], -1)
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]; u = np.linspace(0, d[-1], 260)
    c = np.stack([np.interp(u, d, c[:, 0]), np.interp(u, d, c[:, 1])], -1)
    t = np.gradient(c, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); n = np.stack([-t[:, 1], t[:, 0]], -1); n *= np.sign(n[:, 1:2])   # (into the blade)
    hz = lambda s, p: s * Z[np.clip(((y1 - p[:, 1]) * K).astype(int), 0, Z.shape[0] - 1), np.clip(((p[:, 0] - x0) * K).astype(int), 0, Z.shape[1] - 1)]
    return c, n, hz


def scythe():
    """(Dec 21, ~20:35: "The effects are perfect. Keep it like that. But can you make the scythe's model not so blocky and flat?") the same
    looks, numbers unchanged, on the sculpted head (tools/scythehead.py)"""
    if not (WORK / 'staff_flat.obj').exists(): S.run(T / 'nifobj', WORK / 'staff_src.nif', WORK / 'staff_flat.obj')
    src, nif = WORK / 'staff_round.nif', MESH / 'classweap/staff.nif'
    D = paint(WORK / 'staff_d_round.png')
    rune, crack, eye = round_masks(D)
    glow = np.clip(np.maximum(np.maximum(rune, crack * 0.8), eye * 0.62), 0, 1)
    # Base: "just the weapon" - the runes painted lit cut dark into the steel with their halo gone, the eyes' lit violet gone to dusk
    k = cv2.dilate((rune > 0.12).astype(np.uint8), el(9))
    B = cv2.inpaint((D * 255).astype(np.uint8), k, 6, cv2.INPAINT_TELEA).astype(np.float32) / 255
    soft = cv2.GaussianBlur(k.astype(np.float32), (0, 0), 1.6)[..., None]; B = D * (1 - soft) + B * soft
    halo = np.clip(cv2.GaussianBlur(k.astype(np.float32), (0, 0), 22) * 2.2, 0, 1)[..., None]; B = B * (1 - 0.5 * halo) + 0.5 * halo * lum(B)[..., None] * np.array([1.0, 0.95, 1.12])
    B *= 1 - 0.62 * np.clip(rune * 1.3, 0, 1)[..., None]
    B *= 1 - 0.55 * np.clip(eye * 1.4, 0, 1)[..., None]
    dds(B, TEX / 'staff_d.dds'); dds(np.zeros((64, 32), np.float32), TEX / 'staff_g.dds', mips=1)
    S.run('convert', WORK / 'staff_n_round.png', '-define', 'dds:compression=dxt5', '-define', 'dds:mipmaps=12', TEX / 'staff_n.dds')
    gt = dds(glow, TEX / 'staff_runeglow.dds')
    write([], src, nif, ('staff_et', 'Emit_', 'PSYS', 'Staff_', 'EME_', 'EMC_'))
    S.run(T / 'nifobj', nif, WORK / 'staff.obj'); V, Tc, N, G = S.load_obj(WORK / 'staff.obj')
    head = [g for g in G if g.startswith('MH_head')]
    fat = cv2.dilate(glow, el(11)); L = []
    n1 = shell(L, 'Staff_glow', f'tex={gt} color={f2(VIOLET)},1 scale=1.5 blend=add single=0 pulse=2.80,0.15,1.25', V, Tc, N, G, head,
               lambda f: S.texel(fat, Tc[f[:, 1]]).max() > 0.02 or S.texel(fat, Tc[f[:, 1]].mean(0, keepdims=True))[0] > 0.02, lambda v, t: 1.0, 0.012)
    c, n, hz = cutting_edge()
    white = dds(np.ones((32, 32), np.float32), TEX / 'staff_edgeline.dds', mips=1)
    L.append(f'shape Staff_edge_et3 tex={white} color={f2(VIOLET)},1 scale=1.8 blend=add single=0 pulse=3.6,0.75,1.25')
    rows = (0.0, 0.05, 0.12, 0.22, 0.36, 0.55, 0.85); b = 0; ends = np.minimum(1, np.minimum(np.linspace(0.35, 90, len(c)), np.linspace(18, 0, len(c))))
    for s in (-1, 1):
        for i in range(len(c)):
            for d in rows:
                p = c[i] + n[i] * d; z = hz(s, p[None])[0] * min(1, d / 0.12) + s * 0.012
                L.append('v %.4f %.4f %.4f 0.5 0.5 1 1 1 %.3f' % (p[0], p[1], z, np.exp(-d / 0.17) * ends[i] * (d < 0.8)))
        for i in range(len(c) - 1):
            for j in range(len(rows) - 1):
                a = b + i * len(rows) + j; e = a + len(rows); L += [f't {a} {e} {e + 1}', f't {a} {e + 1} {a + 1}']
        b += len(c) * len(rows)
    write(L, nif, nif)
    # Tier II: born on what glows
    P = []
    for g in head:
        F = G[g]; w = S.texel(glow, Tc[F[:, :, 1]].mean(1)); P.append(V[F[:, :, 0]].mean(1)[w > 0.2])
    P = np.concatenate(P); P = P[rng.choice(len(P), min(3000, len(P)), replace=False)]
    sy = []
    for i, q in enumerate(clusters(P, 8)):
        sh = len(q) / len(P)
        for kit, idle, fight, life, size, speed, grav, tint, al, hot in (('mist', 8, 20, (1.7, 0.4), (1.2, 0.3), (0.9, 0.5), 1.4, DEEP, 0.38, 1.1), ('mote', 32, 80, (1.3, 0.4), (0.16, 0.05), (1.0, 0.7), 2.2, VIOLET, 1.0, 1.7)):
            for when, r in (('i', idle), ('f', fight - idle)):
                sy.append(sysd(f'PSYS_t2_{when}_{kit}{i}', kit, q, r * sh, life, size, speed, grav, tint, al, hot, (0, 1, 0) if kit == 'mist' else None, (0.6, 0.4) if kit == 'mist' else None))
    graft(nif, sy, 'staff')
    # for the preview: the masks in the sheet's own space
    import scythehead as R
    H, Wd = glow.shape; a = R.PARTS['head']; yy, xx = np.mgrid[0:H, 0:Wd]; q = np.stack([(xx + .5 - a['at'][0]) / a['at'][2] + a['win'][0], a['win'][3] - (yy + .5 - a['at'][1]) / a['at'][3]], -1)
    from scipy.spatial import cKDTree
    f = (yy < a['at'][1] + 21 * a['at'][3]) & (q[..., 0] < -6); em = np.zeros((H, Wd), np.float32); em[f] = np.exp(-cKDTree(c).query(q[f])[0] / 0.17)
    np.savez_compressed(WORK / 'staff_masks.npz', glow=glow, edge=em)
    print('scythe: %d glow triangles, %d emit points; edge %.1f units long' % (n1, len(P), np.hypot(*np.diff(c, axis=0).T).sum()))
    o = (B * 200).astype(np.uint8).copy(); o = np.clip(o + (glow[..., None] * np.array(VIOLET) * 255) + em[..., None] * np.array([60, 255, 60]), 0, 255).astype(np.uint8)
    cv2.imwrite(str(WORK / 'staff_check.png'), np.vstack([cv2.resize(q[0:1690], None, fx=.7, fy=.7) for q in ((np.clip(B, 0, 1) * 255).astype(np.uint8), o)])[:, :, ::-1])


# ------------------------------------------------------------------------------------------------ the greatblade: the soul cage
def blade_masks(D, fp):
    """runes and eyes (bright strokes on the spine, the skull's pupils), and the dark hollows between the ribs"""
    L = lum(D); H, Wd = L.shape
    glow = np.zeros((H, Wd), np.float32)
    pale = D.min(-1)
    for cy in (690, 868, 1098, 1268, 1490, 1752, 1964, 2216):            # (the eight runes down the spine)
        s = np.s_[cy - 55:cy + 55, 920:1085]; bg = cv2.GaussianBlur(pale, (0, 0), 14)[s]
        m = np.clip((pale[s] - np.maximum(bg + 0.16, 0.62)) / 0.16, 0, 1); glow[s] = m * comps(m > 0.3, 25, 14)
    for cx in (910, 1096):                                                # (the skull's eyes: the lit pupil and its violet socket)
        s = np.s_[2826 - 46:2826 + 46, cx - 62:cx + 62]
        v = np.clip((D[s][..., 2] - D[s][..., 1] - 0.10) / 0.18, 0, 1); yy, xx = np.mgrid[-46:46, -62:62]
        glow[s] = np.maximum(np.clip((pale[s] - 0.7) / 0.2, 0, 1), v * 0.55) * np.clip(1.25 - np.hypot(xx / 58, yy / 40), 0, 1)
    Lb = cv2.GaussianBlur(L, (0, 0), 3.0)
    inner = cv2.erode(fp.astype(np.uint8), el(31)) > 0
    hol = (Lb < 0.215) & inner; yy = np.arange(H)[:, None]; hol &= (yy > 620) & (yy < 2560); hol[:, 915:1112] = False   # (never on the spine itself)
    hol = cv2.morphologyEx(hol.astype(np.uint8), cv2.MORPH_OPEN, el(9)); hol = cv2.morphologyEx(hol, cv2.MORPH_CLOSE, el(13)); hol = comps(hol, 900)
    d = cv2.distanceTransform(hol.astype(np.uint8), cv2.DIST_L2, 5)
    soft = np.clip(d / 16.0, 0, 1); soft = cv2.GaussianBlur(soft * soft * (3 - 2 * soft), (0, 0), 3.0) * hol
    return cv2.GaussianBlur(glow, (0, 0), 0.8), soft


def grad_soul():
    """Skyrim's grey cloud tile as soul light: its dark half clear, violet through the middle, pale at its brightest wisps"""
    x = np.linspace(0, 1, 256)[:, None]; w = np.clip((x - 0.30) / 0.45, 0, 1) ** 1.5
    c = np.array(VIOLET) * w + (np.array(PALE) - np.array(VIOLET)) * np.clip((x - 0.72) / 0.28, 0, 1)
    dds(np.repeat(c[None], 8, 0).astype(np.float32), FXTEX / 'gradf_soul.dds', 'none', 1)
    return 'CurseOfAlduin\\fx\\gradf_soul.dds'


def greatblade():
    src, nif = WORK / 'soulcaller_src.nif', MESH / 'classweap/soulcaller.nif'
    D = paint(TEX / 'soulcaller_d.dds'); H, Wd = D.shape[:2]
    write([], src, nif, ('soulcaller_ext', 'Emit_', 'PSYS', 'Soulcaller_', 'EME_', 'EMC_'))
    S.run(T / 'nifobj', nif, WORK / 'soulcaller.obj'); V, Tc, N, G = S.load_obj(WORK / 'soulcaller.obj')
    blade = [g for g in G if g[:2] in ('M3', 'M5')]; solid = [g for g in G if g[:2] in ('M0', 'M2', 'M3', 'M5')]
    fp = footprint(G, Tc, blade, H, Wd)
    glow, cage = blade_masks(D, fp)
    small = lambda a: cv2.resize(a, (Wd // 2, H // 2), interpolation=cv2.INTER_AREA)
    dds(np.zeros((64, 32), np.float32), TEX / 'soulcaller_g.dds', mips=1)
    gt = dds(small(glow), TEX / 'soulcaller_runeglow.dds'); ct = dds(small(cage), TEX / 'soulcaller_cage.dds')
    fat, cfat = cv2.dilate(glow, el(13)), cv2.dilate(cage, el(9)); L = []
    n1 = shell(L, 'Soulcaller_glow', f'tex={gt} color={f2(VIOLET)},1 scale=1.7 blend=add single=0 pulse=3.2,0.35,1.3', V, Tc, N, G, solid,
               lambda f: S.texel(fat, Tc[f[:, 1]]).max() > 0.02 or S.texel(fat, Tc[f[:, 1]].mean(0, keepdims=True))[0] > 0.02, lambda v, t: 1.0, 0.014)
    incage = lambda f: S.texel(cfat, Tc[f[:, 1]]).max() > 0.03
    n2 = shell(L, 'Soulcaller_cagelight', f'tex={ct} color={f2(DEEP)},1 scale=0.9 blend=add single=0 pulse=4.6,0.55,1.15', V, Tc, N, G, blade, incage, lambda v, t: 1.0, 0.010)
    grad = grad_soul()
    # the souls: the tile laid on the blade in its own units (one repeat 13 across, 22 along), climbing it; only inside the hollows
    n3 = shell(L, 'Soulcaller_cagesoul', f'tex=Effects\\CloudTile.dds palette={grad} color=1,1,1,1 scale=1.7 blend=add single=0 vscroll=5.5', V, Tc, N, G, blade, incage,
               lambda v, t: float(S.texel(cage, Tc[[t]])[0]), 0.018, uvof=lambda p: (p[0] / 13.0 + (0.37 if p[2] > 0 else 0), p[1] / 22.0))
    write(L, nif, nif)
    # wisps and motes slipping out between the ribs, out of each face
    sy = []
    for side, g in (('a', blade[0]), ('b', blade[1])):
        F = G[g]; w = S.texel(cage, Tc[F[:, :, 1]].mean(1)); P = V[F[:, :, 0]].mean(1)[w > 0.45]; z = np.sign(np.median(P[:, 2]))
        P = P[rng.choice(len(P), min(2000, len(P)), replace=False)]
        for i, q in enumerate(clusters(P, 5)):
            sh = len(q) / len(P) / 2
            for kit, idle, fight, life, size, speed, grav, tint, al, hot, ax, dc in (
                    ('mist', 11, 24, (1.6, 0.4), (1.3, 0.35), (1.5, 0.6), 2.0, VIOLET, 0.34, 1.1, (0, 0.75, z * 0.65), (0.45, 0.3)),
                    ('mote', 40, 95, (1.4, 0.4), (0.16, 0.05), (1.7, 0.9), 2.6, PALE, 1.0, 1.5, (0, 0.6, z * 0.8), (0.7, 0.4))):
                for when, r in (('i', idle), ('f', fight - idle)):
                    sy.append(sysd(f'PSYS_t0_{when}_{kit}{side}{i}', kit, q, r * sh, life, size, speed, grav, tint, al, hot, ax, dc))
    graft(nif, sy, 'soulcaller')
    np.savez_compressed(WORK / 'soulcaller_masks.npz', glow=small(glow).astype(np.float16), cage=small(cage).astype(np.float16))
    print('greatblade: glow %d, cage %d/%d triangles; hollows %.1f%% of the blade' % (n1, n2, n3, 100 * (cage > .3).sum() / fp.sum()))
    o = np.clip(D * 200 + (glow[..., None] * np.array(VIOLET) + cage[..., None] * np.array([0.1, 0.9, 0.4]) * 0.7) * 255, 0, 255).astype(np.uint8)
    cv2.imwrite(str(WORK / 'soulcaller_check.png'), cv2.resize(o[0:3050, 560:1460], None, fx=0.55, fy=0.55, interpolation=cv2.INTER_AREA)[:, :, ::-1])


# ------------------------------------------------------------------------------------------------ on a swing: soul wisps thrown off
def wisps():
    """(his pick "Soul wisps thrown off") what is left where the blade passes, its +Y the way the blade is going (src/WeaponFx.cpp):
      soul_wisp0..2.nif  a few ghostly wisps each - curling, tapering ribbons of the cage's soul light flowing outward (two at right angles down
                         one path, so they show from every side); the game stretches them off the blade and fades them over half a second
      soul_wisps.nif     their fine motes and a breath of mist, flung the same way (particles, once)
    (the first try's strip particles drew as straight sticks: not used)"""
    grad = grad_soul()
    for m in range(3):
        r = np.random.default_rng(40 + m); L = [f'out {MESH / f"fx/soul_wisp{m}.nif"}']
        for w in range(3):
            n, rows = 40, 4; ln = r.uniform(62, 105); wd = r.uniform(3.4, 5.6); t = np.linspace(0, 1, n + 1); ph = r.uniform(0, 6.28); turn = r.choice([-1, 1]) * r.uniform(0.8, 1.35)
            curl = 3 + 15 * t ** 1.6; ang = ph + turn * 2 * np.pi * t ** 1.3
            C = np.c_[r.uniform(-7, 7) + curl * np.cos(ang) + r.uniform(-14, 14) * t, ln * t, r.uniform(-4, 4) + curl * np.sin(ang) * 0.8 + 9 * t ** 2]
            tg = np.gradient(C, axis=0); tg /= np.linalg.norm(tg, axis=1, keepdims=True); s1 = np.cross(tg, [0.0, 0.0, 1.0]); s1 /= np.linalg.norm(s1, axis=1, keepdims=True) + 1e-9; s2 = np.cross(tg, s1)
            for k, sd in enumerate((s1, s2)):
                L.append(f'shape wisp{w}{k} tex=Effects\\CloudTile.dds palette={grad} color=1,1,1,1 scale=1.9 blend=add single=0 vscroll=-0.9')
                for i in range(n + 1):
                    ww = wd * np.sin(np.pi * t[i] ** 0.55) ** 0.8 * (1.1 - 0.5 * t[i]); al = min(1, t[i] * 7) * (1 - t[i]) ** 0.7
                    for j in range(rows + 1):
                        x = 2 * j / rows - 1; q = C[i] + sd[i] * x * ww
                        L.append('v %.3f %.3f %.3f %.4f %.4f 1 1 1 %.3f' % (*q, 0.11 * w + 0.16 * j / rows, 0.23 * w + 0.75 * t[i], al * (1 - x * x) ** 1.2))
                L += [f't {i * (rows + 1) + j} {(i + 1) * (rows + 1) + j} {(i + 1) * (rows + 1) + j + 1}\nt {i * (rows + 1) + j} {(i + 1) * (rows + 1) + j + 1} {i * (rows + 1) + j + 1}' for i in range(n) for j in range(rows)]
        job = WORK / f'wisp{m}.job'; job.write_text('\n'.join(L) + '\n'); S.run(T / 'fxwrite', job)
    P = np.c_[rng.uniform(-7, 7, 120), rng.uniform(-4, 4, 120), rng.uniform(-4, 4, 120)]; soul = (0.72, 0.40, 1.0)
    _new(MESH / 'fx/soul_wisps.nif', [
        sysd('PSYS_wisp_mist', 'mist', P, 16.0, (0.7, 0.2), (1.7, 0.5), (120.0, 50.0), 8.0, VIOLET, 0.26, 1.0, (0, 1, 0), (0.25, 0.15), (0.1, 0.7), (0.5, 1.6), once=0.12),
        sysd('PSYS_wisp_mote', 'mote', P, 45.0, (0.8, 0.3), (0.17, 0.07), (120.0, 70.0), 10.0, soul, 1.0, 1.3, (0, 1, 0), (0.35, 0.2), (0.05, 0.7), (1.0, 0.3), once=0.12)], 'soul_wisps')


def _new(nif, sy, tag):
    graft_in = WORK / (tag + '_base.nif')
    real = S.run
    def run(*a):   # (a new model of its own: psysgraft's NEW root)
        a = list(a)
        if str(a[0]).endswith('psysgraft'): a[1] = 'NEW'
        return real(*a)
    S.run = run
    try: graft(nif, sy, tag)
    finally: S.run = real


# ------------------------------------------------------------------------------------------------ Shadow Cleave, made of the cage's souls
R_, HALF_, H_ = 260.0, 60.0, 55.0   # (the same wave as before: 6.4 m across its tips, 1.6 m tall at its middle; src/ClassMoves.inl cuts as wide)


def _wave(L, name, opts, h, *, back=0.0, depth=0.0, uvs=(3.0, 1.0), rows=10, segs=120, apow=1.4, ragged=0.0, seed=0, lean=0.0):
    """a band standing along the leading curve (its middle ahead, tips swept back and coming to a point); ragged: its top and foot uneven like
    torn souls; depth: laid back flat behind the curve instead; lean: its top trailing back"""
    L.append(f'shape {name} {opts}')
    r = np.random.default_rng(seed); ph = r.uniform(0, 6.28, 6); fr = np.array([3, 5, 8, 13, 19, 27])
    for i in range(segs + 1):
        q = i / segs; a = np.radians(-HALF_ + 2 * HALF_ * q); cx, cy = R_ * np.sin(a), R_ * np.cos(a) - R_ - back
        tp = np.sin(np.pi * q) ** 0.8
        wob = lambda o: 1 + ragged * (np.sin(fr * 2 * np.pi * q + ph + o) / np.array([1.5, 1.8, 2.2, 3, 4, 5])).sum() * 0.6
        for j in range(rows + 1):
            t = j / rows
            if depth: o = -depth * tp * t * wob(0); p = (cx + np.sin(a) * o, cy + np.cos(a) * o, 0.0); al = (1 - t) ** 1.4 * min(1, t * 8)
            else:
                z = 1 - 2 * t; p = (cx, cy - lean * abs(z) ** 1.5 * h * tp, h * tp * z * wob(0 if z > 0 else 2)); al = np.sin(np.pi * t) ** apow
            L.append('v %.3f %.3f %.3f %.4f %.4f 1 1 1 %.3f' % (*p, q * uvs[0], t * uvs[1] + 0.31 * seed, al * min(1, q * 14, (1 - q) * 14)))
    for i in range(segs):
        for j in range(rows): a0 = i * (rows + 1) + j; b0 = a0 + rows + 1; L += [f't {a0} {b0} {b0 + 1}', f't {a0} {b0 + 1} {a0 + 1}']


def cleave():
    """(his pick "Rebuild it to match") the greatblade's heavy: the same wide wave, reach and damage, made of what is caged in the blade -
    torn violet soul light streaming along it, one thin pale cutting edge, its wisps and motes shed behind"""
    grad = grad_soul(); white = dds(np.ones((32, 32), np.float32), TEX / 'staff_edgeline.dds', mips=1)
    soul = f'tex=Effects\\CloudTile.dds palette={grad} color=1,1,1,1 blend=add single=0'
    L = [f'out {MESH / "fx/shadow_cleave.nif"}']
    # its body: one unbroken wave of dim violet light, the souls streaming over it, the cutting edge a keen pale line with its own glow
    _wave(L, 'body', f'tex={white} color={f2(DEEP)},1 scale=0.36 blend=add single=0', H_ * 0.92, uvs=(1, 1), rows=14, apow=1.7, ragged=0.16, seed=1, lean=0.9)
    _wave(L, 'souls', soul + ' scale=2.6 uscroll=-1.5', H_ * 1.15, uvs=(2.6, 0.75), rows=14, ragged=0.26, seed=1, lean=0.9, apow=0.75)
    _wave(L, 'streaming', soul + ' scale=2.0 uscroll=-0.9 vscroll=1.6', 0, depth=130.0, uvs=(3.4, 0.8), ragged=0.5, seed=2)
    _wave(L, 'edgeglow', f'tex={white} color={f2(VIOLET)},1 scale=1.1 blend=add single=0', 11.0, uvs=(1, 1), rows=10, apow=2.6)
    _wave(L, 'edge', f'tex={white} color={f2(PALE)},1 scale=2.4 blend=add single=0', 2.6, uvs=(1, 1), rows=6, apow=1.2)
    job = WORK / 'cleave.job'; job.write_text('\n'.join(L) + '\n'); S.run(T / 'fxwrite', job)
    a = np.radians(rng.uniform(-HALF_ * .9, HALF_ * .9, 600)); P = np.c_[R_ * np.sin(a), R_ * np.cos(a) - R_ - 4, rng.uniform(-22, 22, 600) * np.cos(a * 1.4)]
    sy = []
    for i, q in enumerate(clusters(P, 5)):
        sy += [sysd(f'PSYS_cleave_mist{i}', 'mist', q, 12.0, (0.55, 0.15), (3.0, 1.0), (170.0, 70.0), 10.0, VIOLET, 0.26, 1.1, (0, -1, 0), (0.3, 0.2), (0.1, 0.7), (0.6, 1.5)),
               sysd(f'PSYS_cleave_mote{i}', 'mote', q, 45.0, (0.6, 0.2), (0.24, 0.09), (150.0, 80.0), 12.0, (0.72, 0.40, 1.0), 1.0, 1.4, (0, -1, 0), (0.45, 0.25), (0.05, 0.7), (1.0, 0.3))]
    nif = MESH / 'fx/shadow_cleave.nif'; graft(nif, sy, 'cleave')
    L = [f'out {MESH / "fx/shadow_cleave_trail.nif"}']
    _wave(L, 'mist', soul.replace('color=1,1,1,1', 'color=0.55,0.55,0.75,1') + ' scale=0.17 uscroll=-1.2', H_ * 0.8, uvs=(1.8, 0.8), segs=60, rows=8, apow=1.9, ragged=0.4, seed=3)
    job = WORK / 'cleave_trail.job'; job.write_text('\n'.join(L) + '\n'); S.run(T / 'fxwrite', job); print('cleave and its trail')


def portal():
    """("the Skyrim conjuration look and portal") Skyrim's own conjuring portal and hands, read out of Skyrim - Meshes1.bsa (his Data also has
    another mod's loose copies of both: ours never read those)"""
    shutil.copy(WORK / 'summontargetfx.nif', MESH / 'fx/soul_portal.nif'); shutil.copy(WORK / 'summonhandfx01.nif', MESH / 'fx/summon_hand.nif')
    print('soul_portal.nif, summon_hand.nif')


if __name__ == '__main__':
    for a in sys.argv[1:]: globals()[a]()
