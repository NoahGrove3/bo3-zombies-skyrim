"""(Noah, Dec 21, 16:48) the Herbalist's Sickle's looks, in his words: "base should have no visual effect. It should be just the weapon.
Tier 1 should be the symbols and cracks start pulsing a glow in the weapon's color. So it would be green. Tier 2 should make the blade start
releasing acid mist and particles from the cracks and runic symbols. Legendary should make the blade edge glow in the color of the class. So it
would be the acid green color. And make sure the edge on the sickle is a sharp blade. When you're making the visual effects, make sure you're
using the model of the actual weapon in the game." And the coats: "Should change the color of these effects. But keep the same visual effects."

Built on the game's own sickle model (its faces M0/M2 and its glass M3, its own texture):
  - the old looks out: the circling acid strands (sickle_et*), the old particle systems and their emitter shapes
  - the glass's cutting edge (the inner curve) smoothed to one clean curve and ground to a keen edge
  - the painted glow map made dark: nothing lit at Base
  - Sickle_glow    the knotwork's outlines and the glass's veins, read off the sickle's own texture, pulsing green (Tier I up)
  - PSYS_t2_*      acid mist and fine motes born on those same runes and cracks - in clusters on them, in the blade's own space so they
                   stay on it as it swings (Tier II up)
  - Sickle_edge_et3  the cutting edge itself glowing green (Legendary)
Everything is drawn in white and coloured by its shader's base colour (green), so src/WeaponFx.cpp can swap the colour for a coat's.

    python3 tools/sicklelook.py            the model (assets/fx/Meshes/CurseOfAlduin/classweap/sickle.nif) and its two textures
"""
import os, pathlib, shutil, subprocess, sys
import numpy as np, cv2
from PIL import Image
from scipy.ndimage import median_filter, gaussian_filter1d

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import weaponvfx as W
W.BLSHEET = {}   # (Skyrim's own particle textures)

TOOLS = pathlib.Path('/home/claude/tools')
NIF = ROOT / 'assets/fx/Meshes/CurseOfAlduin/classweap/sickle.nif'
TEX = ROOT / 'assets/fx/Textures/CurseOfAlduin/ref'
WORK = ROOT / 'build' / 'sicklelook'; WORK.mkdir(parents=True, exist_ok=True)
SRC = WORK / 'src.nif'                      # (the model as it stood before this build: every rerun starts from it)
GREEN = (0.42, 1.0, 0.22)
rng = np.random.default_rng(1221)


def run(*a):
    r = subprocess.run([str(x) for x in a], capture_output=True, text=True)
    if r.returncode: raise SystemExit(f'{a[0]} failed: {r.stdout[-300:]} {r.stderr[-300:]}')
    return r.stdout


def verts(nif, s):
    out = run(TOOLS / 'nifverts', nif, s).splitlines()[1:]
    return np.array([[float(x) for x in l.split()] for l in out if l.strip()])


def load_obj(path):
    V, T, N, G, cur = [], [], [], {}, None
    for ln in open(path):
        if ln.startswith('v '): V.append([float(x) for x in ln.split()[1:4]])
        elif ln.startswith('vt '): T.append([float(x) for x in ln.split()[1:3]])
        elif ln.startswith('vn '): N.append([float(x) for x in ln.split()[1:4]])
        elif ln.startswith('g '): cur = ln.split(' ', 1)[1].strip(); G.setdefault(cur, [])
        elif ln.startswith('f '): G[cur].append([[int(q) - 1 for q in p.split('/')] for p in ln.split()[1:4]])
    return np.array(V), np.array(T), np.array(N), {k: np.array(v) for k, v in G.items() if v}


# ------------------------------------------------------------------ the cutting edge: one clean curve, ground keen
def edge_curve(P):
    xy = P[:, :2]
    A = np.c_[2 * xy, np.ones(len(xy))]; b = (xy ** 2).sum(1)
    cx, cy, c = np.linalg.lstsq(A, b, rcond=None)[0]
    d = xy - [cx, cy]; r = np.hypot(*d.T); th = np.arctan2(d[:, 1], d[:, 0])
    nb = 360; ed = np.linspace(th.min(), th.max(), nb + 1); idx = np.clip(np.digitize(th, ed) - 1, 0, nb - 1)
    rin = np.full(nb, np.nan)
    for i in range(nb):
        m = idx == i
        if m.any(): rin[i] = r[m].min()
    x = np.arange(nb); ok = ~np.isnan(rin); rin = np.interp(x, x[ok], rin[ok])
    rs = gaussian_filter1d(median_filter(rin, size=25, mode='nearest'), 5, mode='nearest')
    mid = (ed[:-1] + ed[1:]) / 2
    return (cx, cy), lambda t: np.interp(t, mid, rs)


def keen(P, cen, rs, Wd=1.4):
    """vertices inside the clean curve set onto it; the depth falling away to nothing at the edge over Wd units"""
    d = P[:, :2] - cen; r = np.hypot(*d.T); th = np.arctan2(d[:, 1], d[:, 0]); R = rs(th)
    r2 = np.maximum(r, R)
    Q = P.copy()
    Q[:, 0] = cen[0] + d[:, 0] / np.maximum(r, 1e-6) * r2; Q[:, 1] = cen[1] + d[:, 1] / np.maximum(r, 1e-6) * r2
    k = np.clip((r2 - R) / Wd, 0, 1); k = k * k * (3 - 2 * k)
    Q[:, 2] = P[:, 2] * np.maximum(k, 0.0)
    return Q, r2 - R


# ------------------------------------------------------------------ what glows: read off the sickle's own texture
def masks(D):
    r, g, b = D[..., 0], D[..., 1], D[..., 2]
    L = r * .3 + g * .59 + b * .11; Lu = (L * 255).astype(np.uint8)
    sat = D.max(-1) - D.min(-1)
    glass = cv2.morphologyEx(((g > r * 1.15) & (g > b * 1.3) & (sat > 0.08)).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8)) > 0
    # the glass's veins: thin bright yellow-green lines, kept off its very rim (the edge is Legendary's)
    th = cv2.morphologyEx(Lu, cv2.MORPH_TOPHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))).astype(np.float32) / 255
    inner = cv2.erode(glass.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))) > 0
    crack = np.clip((th - 0.07) / 0.06, 0, 1) * np.clip((r / (g + 1e-3) - 0.45) / 0.15, 0, 1) * inner
    bb = (crack > 0.3).astype(np.uint8); n, lab, st, _ = cv2.connectedComponentsWithStats(bb, 8)
    keep = np.zeros(n, bool); keep[1:] = np.maximum(st[1:, 2], st[1:, 3]) >= 14; crack = crack * keep[lab]
    # the knotwork panel on the blade's back: the outlines of its raised bands (where band meets the dark field)
    H, Wd = L.shape
    poly = np.array([(850, 610), (902, 560), (975, 700), (955, 895), (900, 990), (828, 965), (840, 880), (858, 760)], np.int32)
    Pm = np.zeros((H, Wd), np.uint8); cv2.fillPoly(Pm, [poly], 1); Pm = cv2.erode(Pm, np.ones((9, 9), np.uint8))
    Lb = cv2.GaussianBlur(L, (0, 0), 1.0)
    band = ((Lb > 0.21) & (Pm > 0)).astype(np.uint8)
    band = cv2.morphologyEx(band, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(band, 8); keep = np.zeros(n, bool); keep[1:] = st[1:, 4] > 120; band = keep[lab].astype(np.uint8)
    ring = cv2.dilate(band, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))) - band
    rune = ring.astype(np.float32) * np.clip((0.24 - Lb) / 0.10, 0, 1) * Pm
    rune = cv2.GaussianBlur(rune, (0, 0), 0.9); crack = cv2.GaussianBlur(crack, (0, 0), 0.7)
    return np.clip(np.maximum(rune * 1.15, crack), 0, 1), rune, crack


def save_dds(arr01, name, alpha_from=None):
    a = (np.clip(arr01, 0, 1) * 255).astype(np.uint8)
    png = WORK / (name + '.png')
    if alpha_from is None: Image.fromarray(np.dstack([a, a, a])).save(png); comp = 'dxt1'
    else: Image.fromarray(np.dstack([a, a, a, a])).save(png); comp = 'dxt5'
    run('convert', png, '-define', f'dds:compression={comp}', '-define', 'dds:mipmaps=12', TEX / (name + '.dds'))
    return f'textures\\CurseOfAlduin\\ref\\{name}.dds'


def texel(m, uv):
    H, Wd = m.shape
    x = np.clip((uv[:, 0] * Wd).astype(int), 0, Wd - 1); y = np.clip(((1 - uv[:, 1]) * H).astype(int), 0, H - 1)
    return m[y, x]


def main():
    if not SRC.exists(): shutil.copy(NIF, SRC)
    tmp = WORK / 'stage.nif'
    # 1. the old looks out
    job = WORK / 'drop.job'
    job.write_text(f'base {SRC}\nout {tmp}\n' + ''.join(f'drop {d}\n' for d in ('sickle_et', 'Emit_', 'PSYS', 'Sickle_')))
    run(TOOLS / 'fxwrite', job)
    # 2. the edge
    P = verts(tmp, 'M3:2')
    cen, rs = edge_curve(P)
    Q, dist = keen(P, cen, rs)
    np.savetxt(WORK / 'm3.txt', Q, fmt='%.5f')
    run(TOOLS / 'setverts', tmp, tmp, 'M3:2', WORK / 'm3.txt')
    print('edge: %d of %d glass vertices moved onto the clean curve (most %.2f units)' % ((np.abs(Q[:, :2] - P[:, :2]).sum(1) > 1e-4).sum(), len(P), np.abs(Q - P)[:, :2].max()))
    # 3. the glow map dark (nothing lit at Base)
    gm = Image.open(TEX / 'sickle_0_g.dds').size
    run('convert', '-size', f'{gm[0]}x{gm[1]}', 'xc:black', '-define', 'dds:compression=dxt1', '-define', 'dds:mipmaps=1', TEX / 'sickle_0_g.dds')
    # 4. the glow masks, from the sickle's own texture
    D = np.array(Image.open(TEX / 'sickle_0_d.dds').convert('RGB')).astype(np.float32) / 255
    glow, rune, crack = masks(D)
    glow_tex = save_dds(glow, 'sickle_runeglow')
    edge_tex = 'textures\\effects\\fxglowspotlinearalpha.dds'
    np.save(WORK / 'glow.npy', glow.astype(np.float16))
    # the model's own surfaces, as the game has them
    obj = WORK / 'stage.obj'
    run(TOOLS / 'nifobj', tmp, obj)
    V, T, N, G = load_obj(obj)
    Nn = N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-9)
    L = []
    def shell(name, opts, faces_by, keepf, alpha_of, lift):
        vs, ns, uvs, als, fs = [], [], [], [], []
        for g in faces_by:
            F = G[g]
            for f in F:
                vi, ti, ni = f[:, 0], f[:, 1], f[:, 2]
                if not keepf(g, vi, ti): continue
                b = len(vs)
                for k in range(3):
                    vs.append(V[vi[k]] + Nn[ni[k]] * lift); ns.append(Nn[ni[k]]); uvs.append((T[ti[k], 0], 1 - T[ti[k], 1])); als.append(alpha_of(g, vi[k], ti[k]))
                fs.append((b, b + 1, b + 2))
        L.append(f'shape {name} {opts}')
        for i in range(len(vs)):
            L.append('v %.4f %.4f %.4f %.5f %.5f 1 1 1 %.3f' % (*vs[i], *uvs[i], als[i]))
            L.append('n %.4f %.4f %.4f' % tuple(ns[i]))
        for a, b, c in fs: L.append(f't {a} {b} {c}')
        return len(fs)
    gsoft = cv2.dilate(glow, np.ones((5, 5), np.uint8))
    faces = ['M0:0', 'M2:1', 'M3:2']
    n1 = shell('Sickle_glow', 'tex=%s color=%.2f,%.2f,%.2f,1 scale=1.0 blend=add single=0 pulse=2.80,0.18,1.70' % (glow_tex, *GREEN), faces,
               lambda g, vi, ti: texel(gsoft, T[ti]).max() > 0.02, lambda g, v, t: 1.0, 0.012)
    # the edge: the glass's faces within reach of its cutting edge, brightest on the edge itself (each vertex's own distance to it)
    Pall = V
    d = Pall[:, :2] - cen; rr = np.hypot(*d.T); ee = rr - rs(np.arctan2(d[:, 1], d[:, 0]))
    na = lambda g, v, t: float(np.exp(-max(ee[v], 0) / 0.30)) if g == 'M3:2' else 0.0
    n3 = shell('Sickle_edge_et3', 'tex=textures\\CurseOfAlduin\\ref\\sickle_edgeline.dds color=%.2f,%.2f,%.2f,1 scale=1.6 blend=add single=0 pulse=3.6,0.75,1.25' % GREEN,
               ['M3:2'], lambda g, vi, ti: g == 'M3:2' and ee[vi].min() < 1.2, na, 0.010)
    save_dds(np.ones((64, 64), np.float32), 'sickle_edgeline')
    job = WORK / 'shells.job'
    job.write_text(f'base {tmp}\nout {tmp}\n' + '\n'.join(L) + '\n')
    print(run(TOOLS / 'fxwrite', job).strip().splitlines()[-1:], n1, 'glow triangles,', n3, 'edge triangles')
    # 5. Tier II: acid mist and fine motes born on the runes and cracks, in clusters on them (one small box each), in the blade's own space
    pts = []
    for g in ('M0:0', 'M2:1', 'M3:2'):
        F = G[g]
        cent = V[F[:, :, 0]].mean(1); uv = T[F[:, :, 1]].mean(1)
        w = texel(glow, uv)
        sel = w > 0.25
        pts.append(cent[sel])
    pts = np.concatenate(pts)
    pts = pts[rng.choice(len(pts), min(len(pts), 3000), replace=False)]
    K = 7
    _, lab, cc = cv2.kmeans(pts.astype(np.float32), K, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 50, 0.01), 4, cv2.KMEANS_PP_CENTERS)
    lab = lab.ravel()
    sys_ = []
    WHITE = (1.0, 1.0, 1.0)
    for k in range(K):
        Pk = pts[lab == k]
        share = len(Pk) / len(pts)
        for kit, idle, fight, life, size, speed, grav, alpha, hot, nm in (
                ('mist', 7.0, 16.0, (1.6, 0.4), (1.1, 0.3), (0.9, 0.5), 1.5, 0.30, 1.0, 'mist'),
                ('mote', 32.0, 80.0, (1.3, 0.4), (0.16, 0.05), (1.0, 0.7), 2.5, 1.0, 1.6, 'motes')):
            for when, rate in (('i', idle), ('f', fight - idle)):
                sys_.append(dict(kit=kit, P=Pk, rate=rate * share, life=life, size=size, speed=speed, grav=grav, col=WHITE, alpha=alpha, hot=hot,
                                 world=False, axis=(0, 1, 0) if kit == 'mist' else None, decl=(0.6, 0.4) if kit == 'mist' else None,
                                 fade=(0.2, 0.55), scale=(1.0, 0.6) if kit == 'mote' else (0.7, 1.5), name=f'PSYS_t2_{when}_{nm}{k}'))
    spec = W.spec_lines(sys_)
    out = []
    for ln in spec:
        out.append(ln)
        if ln.startswith('sys '): out.append('set tint %.3f %.3f %.3f' % GREEN)
    (WORK / 'psys.txt').write_text('\n'.join(out) + '\n')
    r = run(TOOLS / 'psysgraft', tmp, tmp, WORK / 'psys.txt')
    print(len(sys_), 'particle systems |', (r.strip().splitlines() or [''])[-1])
    np.save(WORK / 'emitpts.npy', pts); np.save(WORK / 'emitlab.npy', lab)
    import json
    (WORK / 'psys.json').write_text(json.dumps([dict(cluster=int(s['name'][-1]), when=s['name'].split('_')[2], kit=s['kit'], rate=s['rate'], life=s['life'],
        size=s['size'], speed=s['speed'], grav=s['grav'], axis=s['axis'], decl=(s['decl'] or (0, 0))[0], alpha=s['alpha'], hot=s['hot'],
        fade=s['fade'], scale=s['scale']) for s in sys_]))
    # the edge's light in the texture (for the preview): each texel of the glass by its distance to the cutting edge
    em = np.zeros(glow.shape, np.float32)
    F = G['M3:2']; Hh, Ww = glow.shape
    for f in F:
        uv = T[f[:, 1]]; px = np.stack([uv[:, 0] * Ww, (1 - uv[:, 1]) * Hh], -1); val = np.exp(-np.maximum(ee[f[:, 0]], 0) / 0.30)
        if val.max() < 0.02: continue
        x0, y0 = np.floor(px.min(0)).astype(int); x1, y1 = np.ceil(px.max(0)).astype(int)
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, Ww - 1), min(y1, Hh - 1)
        if x1 < x0 or y1 < y0: continue
        xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5)
        a, b, c = px; dd = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(dd) < 1e-12: continue
        l1 = ((b[1] - c[1]) * (xs - c[0]) + (c[0] - b[0]) * (ys - c[1])) / dd; l2 = ((c[1] - a[1]) * (xs - c[0]) + (a[0] - c[0]) * (ys - c[1])) / dd; l3 = 1 - l1 - l2
        m = (l1 >= -1e-4) & (l2 >= -1e-4) & (l3 >= -1e-4)
        em[ys[m].astype(int), xs[m].astype(int)] = np.maximum(em[ys[m].astype(int), xs[m].astype(int)], l1[m] * val[0] + l2[m] * val[1] + l3[m] * val[2])
    np.save(WORK / 'edgemask.npy', em.astype(np.float16))
    shutil.copy(tmp, NIF)
    print('wrote', NIF)


if __name__ == '__main__':
    main()
