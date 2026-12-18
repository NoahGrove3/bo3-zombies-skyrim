"""The three hammers on Skyrim's own heads (Noah, Dec 18: "Skyrim hammer heads"; Voice of the Mountain and the Arcane Maul on the
Dwarven warhammer's, the Keyhammer on the Orcish mace's; "Skyrim carving, my colours").

Skyrim's sculpted head is cut off its haft (tools/modelconv/headgraft), sized per axis to the head in his picture and seated on our
approved grip; its colour map recoloured to his picture's own head colours (each channel's spread matched to the picture's, by the
texel's brightness), its normal map kept as Skyrim made it. The donor files come from his game's archives (staged from
D:\\un_tmp\\vfxtool\\hm and hmtex): the recoloured sheets are Skyrim-derived, so they stay git-ignored (build/skyheads, and the
*_sky_* names under assets/fx/Textures) and are only ever copied to his game.

    python3 tools/skyheads.py            # all three  ->  assets/fx/Meshes/CurseOfAlduin/... (the nif) + the sheets
"""
import subprocess, sys
from pathlib import Path
import numpy as np, cv2
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
from assets import write_dds_mips

HM = Path('/mnt/user-data/uploads/un_tmp/vfxtool/hm')
HT = Path('/mnt/user-data/uploads/un_tmp/vfxtool/hmtex')
TOOL = '/home/claude/tools/headgraft'
MESH = ROOT / 'assets/fx/Meshes/CurseOfAlduin'
TEX = ROOT / 'assets/fx/Textures/CurseOfAlduin'

DW = dict(nif='dwarven_dwarvenwarhammer.nif', shape='DwarvenWarhammer:0', cut=-545.0, c=(1.09, -534.0, -45.03),
          size=(292.4, 186.1, 131.7), tex='dwarvenwarhammer')
OM = dict(nif='orcish_orcishmace.nif', shape='OrcishMace:0', cut=27.5, c=(0.06, 28.17, 0.03), size=(15.1, 17.7, 15.0),
          tex='orcishmace')

# (Dec 18, his pick "Make them differ": Voice of the Mountain wider, the Arcane Maul a taller, deeper block.)
# key: (folder, nif stem, our old head shapes to take out, donor, head width along x, head height along the shaft, its depth scale
#       relative to (sx+sy)/2 - None: as wide as it is across, seat y (top of our grip))
JOBS = {
    'fushammer': ('tablet', 'fushammer', ['M0:0', 'M2:1', 'M3:2', 'M5:3', 'M8:4', 'Fushammer_glow', 'Fushammer_flow'], DW, 80.0, 30.2, 1.0, 33.0),
    'arcanemaul': ('priests', 'morokei_maul', ['M3:0', 'M5:1', 'M8:2', 'MorokeiMaul_glow', 'MorokeiMaul_flow'], DW, 36.0, 24.0, 1.35, 42.0),
    'keyhammer': ('priests', 'vahlok_keyhammer', ['M3:0', 'M5:1', 'M8:2', 'VahlokKeyhammer_glow', 'VahlokKeyhammer_flow'], OM, 30.0,
                  23.4, None, 19.0),
}


def picture_quantiles(key):
    """His picture's head colours: per channel, the brightness quantiles of the head's top 30 % inside its outline."""
    im = cv2.imread(str(ROOT / f'build/{key}/up4.png'))
    m = cv2.imread(str(ROOT / f'references/{key}/outline.png'), 0)
    m = cv2.resize(m, (im.shape[1], im.shape[0])) > 127
    ys = np.where(m.any(1))[0]
    m[ys[0] + int((ys[-1] - ys[0]) * 0.3):] = False
    px = im[m].reshape(-1, 3)[:, ::-1].astype(np.float32)               # RGB
    lum = px @ np.float32([0.3, 0.59, 0.11])
    order = np.argsort(lum)
    qs = np.linspace(0, 1, 33)
    return np.stack([np.interp(qs, np.linspace(0, 1, len(order)), px[order, c]) for c in range(3)], 1)   # 33 x RGB, by brightness


def recolour(src, key, out):
    rgba = np.asarray(Image.open(src).convert('RGBA')).astype(np.float32)
    lum = rgba[..., :3] @ np.float32([0.3, 0.59, 0.11])
    flat = np.sort(lum.ravel())
    rank = np.interp(lum, flat, np.linspace(0, 1, flat.size))           # each texel's place in Skyrim's own brightness spread
    q = picture_quantiles(key)
    rgb = np.stack([np.interp(rank, np.linspace(0, 1, len(q)), q[:, c]) for c in range(3)], -1)
    write_dds_mips(Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)), out, 'DXT1')


# where his runes sit in his picture's head (fractions of the head's box, head up): boxes to take them from, boxes to leave out
RUNES = {
    'fushammer': ([(0.0, 0.22, 1.0, 0.52)], [(0.40, 0.0, 0.60, 1.0)]),      # the two bands either side (the dragon left out)
    'arcanemaul': ([(0.16, 0.48, 0.84, 0.80)], []),                          # the long band across the middle
    'keyhammer': ([(0.43, 0.22, 0.58, 1.0)], []),                            # the column down the middle
}


def rune_mask(key):
    """his runes as a mask over the head's box in his picture: the thin bright strokes (a white top-hat) inside the rune boxes"""
    im = cv2.imread(str(ROOT / f'build/{key}/up4.png'))
    m = cv2.imread(str(ROOT / f'references/{key}/outline.png'), 0)
    m = cv2.resize(m, (im.shape[1], im.shape[0])) > 127
    w = m.sum(1); ys = np.where(w > 0)[0]; top = ys[0]; L = ys[-1] - top
    rows = np.where(w[top:top + int(L * 0.45)] > 0.5 * w.max())[0] + top
    y0, y1 = rows[0], rows[-1]; cols = np.where(m[y0:y1 + 1].any(0))[0]; x0, x1 = cols[0], cols[-1]
    g = cv2.cvtColor(im[y0:y1 + 1, x0:x1 + 1], cv2.COLOR_BGR2GRAY)
    th = cv2.morphologyEx(g, cv2.MORPH_TOPHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31)))
    H, W = g.shape; keep = np.zeros_like(g, bool)
    take, leave = RUNES[key]
    for a, b, c, d in take: keep[int(b * H):int(d * H), int(a * W):int(c * W)] = True
    for a, b, c, d in leave: keep[int(b * H):int(d * H), int(a * W):int(c * W)] = False
    v = th[keep]; t = max(25, float(np.percentile(v, 88)))
    mask = ((th > t) & keep).astype(np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(mask)
    for i in range(1, n):                                                    # specks out
        if st[i, cv2.CC_STAT_AREA] < 40: mask[lab == i] = 0
    return mask.astype(np.float32)


def head_faces(nif, stem):
    """the grafted head's triangles from our model: positions, UVs, normals"""
    obj = ROOT / 'build/skyheads' / f'{stem}.obj'
    subprocess.run(['/home/claude/tools/nifobj', str(nif), str(obj)], check=True, capture_output=True)
    V, T, N, F, on = [], [], [], [], False
    for ln in open(obj):
        if ln.startswith('v '): V.append(ln.split()[1:4])
        elif ln.startswith('vt '): T.append(ln.split()[1:3])
        elif ln.startswith('vn '): N.append(ln.split()[1:4])
        elif ln.startswith('usemtl'): on = '_sky_d' in ln
        elif ln.startswith('f ') and on: F.append([[int(x) - 1 for x in c.split('/')] for c in ln.split()[1:4]])
    obj.unlink()
    return np.float32(V), np.float32(T), np.float32(N), np.int64(F)


# where the runes go on the Skyrim head (his pick "Make them differ"): Voice of the Mountain a ring of runes round each drum,
# the Arcane Maul a ring on each drum's flat striking face, the Keyhammer a column down each of the mace's four flanges
PLACE = {'fushammer': 'drums', 'arcanemaul': 'faces', 'keyhammer': 'flanges'}


def rune_strip(key):
    """one clean line of his runes, laid out along its width (cropped tight; a column is turned to run along the width)"""
    m = rune_mask(key)
    if key == 'fushammer': m = m[:, :int(m.shape[1] * 0.40)]                 # the left band: one line
    ys, xs = np.where(m > 0)
    m = m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    if m.shape[0] > m.shape[1]: m = np.rot90(m, -1)
    return np.ascontiguousarray(cv2.copyMakeBorder(m, 6, 6, 6, 6, cv2.BORDER_CONSTANT, value=0))


def cut_runes(key, nif, stem, folder):
    """his runes cut into the head: each texel of the head finds its place on the model, a placement (PLACE) turns that place
    into a point on the line of runes, and the rune there becomes a groove - dark in the colour map with a worn bright lip,
    and a dip in the normal map. (Placed on the model, not on Skyrim's UV layout, so they read cleanly whatever its islands.)"""
    V, T, N, F = head_faces(nif, stem)
    used = np.unique(F[:, :, 0])
    lo, hi = V[used].min(0), V[used].max(0); ctr = (lo + hi) / 2
    strip = rune_strip(key); sh, sw = strip.shape
    hw = (hi[0] - lo[0]) / 2
    mode = PLACE[key]

    def place(X, Y, Z, n):
        """-> (u along the strip, v across it, inside) for the texels' model points"""
        if mode == 'drums':
            if abs(n[0]) > 0.5: return None
            ax = np.abs(X - ctr[0]) / hw
            ang = np.arctan2(Z - ctr[2], Y - ctr[1])
            u = (ang / (2 * np.pi) + 0.5) % 1.0
            v = (ax - 0.47) / 0.26                                           # a band round the middle of each drum
            return u, v, (v >= 0) & (v <= 1)
        if mode == 'faces':
            if abs(n[0]) < 0.7: return None
            if not (np.abs(X - ctr[0]) > hw * 0.9).all(): return None
            R = (hi[1] - lo[1]) / 2
            rr = np.hypot(Y - ctr[1], Z - ctr[2]) / R
            u = (np.arctan2(Z - ctr[2], Y - ctr[1]) / (2 * np.pi) + 0.5) % 1.0
            v = (0.86 - rr) / 0.34                                           # a ring inside the face's rim
            return u, v, (v >= 0) & (v <= 1)
        # flanges: a flange in the x-y plane faces +-z (its runes by |x|), one in the z-y plane faces +-x (by |z|)
        if abs(n[2]) > 0.6: r = np.abs(X - ctr[0])
        elif abs(n[0]) > 0.6: r = np.abs(Z - ctr[2])
        else: return None
        fw = hw                                                              # the flange's reach from the axis
        y0, y1 = lo[1] + (hi[1] - lo[1]) * 0.25, lo[1] + (hi[1] - lo[1]) * 0.85
        bw = fw * 0.22
        used_len = min(1.0, (y1 - y0) / bw / (sw / sh))
        u = (y1 - Y) / (y1 - y0) * used_len
        v = (r - fw * 0.22) / bw
        return u, v, (v >= 0) & (v <= 1) & (u >= 0) & (u <= used_len)

    dpath = TEX / folder / f'{stem}_sky_d.dds'; npath = TEX / folder / f'{stem}_sky_n.dds'
    dif = np.asarray(Image.open(dpath).convert('RGB')).astype(np.float32)
    H, W = dif.shape[:2]
    carve = np.zeros((H, W), np.float32)
    for f in F:
        p, uv, nn = V[f[:, 0]], T[f[:, 1]], N[f[:, 2]]
        P = np.stack([uv[:, 0] * W, (1 - uv[:, 1]) * H], 1)
        bx0, by0 = np.floor(P.min(0)).astype(int); bx1, by1 = np.ceil(P.max(0)).astype(int)
        bx0, by0 = max(bx0, 0), max(by0, 0); bx1, by1 = min(bx1, W - 1), min(by1, H - 1)
        if bx1 < bx0 or by1 < by0: continue
        xs, ys = np.meshgrid(np.arange(bx0, bx1 + 1) + 0.5, np.arange(by0, by1 + 1) + 0.5)
        a, b, c = P
        den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(den) < 1e-9: continue
        l0 = ((b[1] - c[1]) * (xs - c[0]) + (c[0] - b[0]) * (ys - c[1])) / den
        l1 = ((c[1] - a[1]) * (xs - c[0]) + (a[0] - c[0]) * (ys - c[1])) / den
        l2 = 1 - l0 - l1
        ins = (l0 >= -0.01) & (l1 >= -0.01) & (l2 >= -0.01)
        if not ins.any(): continue
        X, Y, Z = (l0 * p[0, k] + l1 * p[1, k] + l2 * p[2, k] for k in range(3))
        r = place(X, Y, Z, nn.mean(0))
        if r is None: continue
        u, v, ok = r
        val = cv2.remap(strip, (u * (sw - 1)).astype(np.float32), (v * (sh - 1)).astype(np.float32), cv2.INTER_LINEAR, borderValue=0)
        sel = ins & ok
        sub = carve[by0:by1 + 1, bx0:bx1 + 1]
        sub[sel] = np.maximum(sub[sel], val[sel])
    carve = cv2.GaussianBlur(carve, (0, 0), 0.7)
    # engraved the way Skyrim engraves its own metal: the stroke worn bright, a dark shadow line round it
    edge = np.clip(cv2.GaussianBlur(cv2.dilate(carve, np.ones((5, 5), np.uint8)), (0, 0), 1.0) - carve, 0, 1)
    lum = dif.mean(-1, keepdims=True)
    bright = np.clip(lum * 1.9 + 70, 0, 235) * np.float32([1.0, 0.99, 0.96])
    dif = dif * (1 - carve[..., None]) + bright * carve[..., None]
    dif *= (1 - 0.75 * edge[..., None])
    write_dds_mips(Image.fromarray(np.clip(dif, 0, 255).astype(np.uint8)), dpath, 'DXT1')
    nm = np.asarray(Image.open(npath).convert('RGBA')).astype(np.float32)
    cv_ = cv2.resize(carve, (nm.shape[1], nm.shape[0]), interpolation=cv2.INTER_AREA)
    h = cv2.GaussianBlur(-cv_, (0, 0), 1.2)
    gx = cv2.Sobel(h, cv2.CV_32F, 1, 0, ksize=3); gy = cv2.Sobel(h, cv2.CV_32F, 0, 1, ksize=3)
    n = nm[..., :3] / 127.5 - 1
    n[..., 0] -= gx * 1.6; n[..., 1] += gy * 1.6
    n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-6
    nm[..., :3] = (n + 1) * 127.5
    write_dds_mips(Image.fromarray(np.clip(nm, 0, 255).astype(np.uint8)), npath, 'DXT5')
    print(key, 'runes cut:', int((carve > 0.5).sum()), 'texels')


def main(keys):
    for key in keys:
        folder, stem, drop, d, w, h, zr, seat = JOBS[key]
        sx, sy = w / d['size'][0], h / d['size'][1]
        sz = sx if zr is None else (sx + sy) / 2 * zr
        (TEX / folder).mkdir(parents=True, exist_ok=True)
        recolour(HT / f"{d['tex']}.dds", key, TEX / folder / f'{stem}_sky_d.dds')
        write_dds_mips(Image.open(HT / f"{d['tex']}_n.dds").convert('RGBA'), TEX / folder / f'{stem}_sky_n.dds', 'DXT5')  # unchanged
        has_m = (HT / f"{d['tex']}_m.dds").exists()
        if has_m:
            write_dds_mips(Image.open(HT / f"{d['tex']}_m.dds").convert('RGB'), TEX / folder / f'{stem}_sky_m.dds', 'DXT1')
        nif = MESH / folder / f'{stem}.nif'
        base = ROOT / 'build/skyheads' / f'{stem}_base.nif'       # our model before any graft (so a re-run starts clean)
        if not base.exists():
            base.parent.mkdir(parents=True, exist_ok=True); base.write_bytes(nif.read_bytes())
        rel = f'CurseOfAlduin\\{folder}\\{stem}_sky'
        env = {'HG_TEX4': 'cubemaps\\ShinyDefault_e.dds'}
        args = [TOOL, str(base), str(HM / d['nif']), str(nif), d['shape'], str(d['cut']), f'{sx:.5f}', f'{sy:.5f}', f'{sz:.5f}',
                *map(str, d['c']), '0', str(seat), '0', rel + '_d.dds', rel + '_n.dds', (rel + '_m.dds') if has_m else '-', *drop]
        r = subprocess.run(args, capture_output=True, text=True, env={**__import__('os').environ, **env})
        print(key, r.stdout.strip().replace('\n', ' | '), r.stderr.strip())
        cut_runes(key, nif, stem, folder)


if __name__ == '__main__':
    main(sys.argv[1:] or list(JOBS))
