"""(Noah, Nov 29: "The models need to be 4k hyper realistic textures so they look like real Skyrim weapons" - his answer "Both":
Skyrim's own materials for the weapons made from Skyrim's) the Tablet models' metals remade from Skyrim's own: a clean stretch of
the real weapon's surface (from HIS install - the Nordic hammer, the Daedric mace, the Falmer sword) made seamless, sharpened up to
4K and laid over our own 4K sheet (our wear and shine kept underneath, coloured to match Skyrim's); and Skyrim's own giant club
brought down to a player's hands with its textures at 4K.

Nothing of this is committed: Skyrim's files are read from /mnt/user-data/uploads/un_tmp/sk (staged from his game) and what this
writes goes to build/skymat (git-ignored) - installed on his PC only, kept there by the installer's keep-list, and read by the
doc's previews so the doc shows what his game does.

    python3 tools/skyrimmat.py [names...]"""
import io, math, pathlib, struct, subprocess, sys
import numpy as np
from PIL import Image, ImageFilter

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = pathlib.Path('/mnt/user-data/uploads/un_tmp/sk')
OUR = ROOT / 'assets' / 'fx' / 'Textures' / 'CurseOfAlduin' / 'tablet'
OUT = ROOT / 'build' / 'skymat'
TEX_OUT = OUT / 'Textures' / 'CurseOfAlduin' / 'tablet'
MESH_OUT = OUT / 'Meshes' / 'CurseOfAlduin' / 'tablet'
S = 4096

NOR = 'textures_dlc02_weapons_nordic_hammer_nordic_hammer_nordic_{}.dds'
DAE = 'textures_weapons_daedric_daedricmace{}.dds'
FAL = 'textures_weapons_falmer_falmersword{}.dds'
# our sheet: (Skyrim's colour map, its normal map, the clean stretch (x0, y0, x1, y1 of the atlas), how much of Skyrim's shows)
MATS = {
    'w_fushammer_iron':   (NOR.format('d'), NOR.format('n'), (0.43, 0.180, 0.74, 0.250), 0.7),   # (the Nordic hammer's long iron slab)
    'w_soulrender_ebony': (DAE.format(''), DAE.format('_n'), (0.37, 0.50, 0.46, 0.62), 0.75),     # (the Daedric mace's ebony blade face)
    'w_bound_ebony':      (DAE.format(''), DAE.format('_n'), (0.37, 0.50, 0.46, 0.62), 0.75),
    'w_chaurus_blade':    (FAL.format(''), FAL.format('_n'), (0.61, 0.12, 0.69, 0.58), 0.7),      # (the Falmer sword's chitin blade)
}


def load(name):
    return np.asarray(Image.open(SRC / name).convert('RGBA'), np.float32) / 255.0


def crop(a, box):
    h, w = a.shape[:2]
    x0, y0, x1, y1 = box
    return a[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)]


def squared(p):
    """a stretch made square by mirroring it along its short side (so a long strip becomes a seamless square)"""
    h, w = p.shape[:2]
    while h < w * 0.75:
        p = np.concatenate([p, p[::-1]], 0); h = p.shape[0]
    while w < h * 0.75:
        p = np.concatenate([p, p[:, ::-1]], 1); w = p.shape[1]
    n = min(h, w)
    return p[:n, :n]


def seamless(p):
    """the crop's edges hidden: crossfaded with itself rolled half over, the original kept in the middle"""
    n = p.shape[0]
    r = np.roll(np.roll(p, n // 2, 0), n // 2, 1)
    t = np.abs(np.linspace(-1, 1, n))
    m = np.clip((1 - np.maximum(t[:, None], t[None, :])) * 2.2, 0, 1)[..., None]
    return p * m + r * (1 - m)


def up(p, size, normal=False):
    """sharpened up: Lanczos, then an unsharp pass for the fine grain Skyrim's 2K can't hold (size: a side, or (w, h))"""
    ch = p.shape[2]
    im = Image.fromarray((np.clip(p, 0, 1) * 255).astype(np.uint8), 'RGBA' if ch == 4 else 'RGB')
    im = im.resize(size if isinstance(size, tuple) else (size, size), Image.LANCZOS)
    if not normal:
        im = im.filter(ImageFilter.UnsharpMask(radius=2.0, percent=70, threshold=1))
    return np.asarray(im, np.float32) / 255.0


def bomb(p, size, seed, normal=False):
    """copies of p laid over a size x size wrap-around sheet at jittered places, each turned by a quarter turn and flipped at
    random (normal maps: their slopes turned and flipped with them), feathered edges, weights summed"""
    rng = np.random.default_rng(seed)
    n = p.shape[0]; ch = p.shape[2]
    acc = np.zeros((size, size, ch), np.float32); wsum = np.zeros((size, size, 1), np.float32)
    t = np.linspace(-1, 1, n)
    feather = np.clip((1 - np.maximum(np.abs(t)[:, None], np.abs(t)[None, :])) * 3.0, 0, 1)[..., None] ** 1.5 + 1e-4
    step = n // 2
    for gy in range(0, size, step):
        for gx in range(0, size, step):
            q = p.copy()
            k = int(rng.integers(4)); fx = bool(rng.integers(2))
            if normal:
                v = q[..., :2] * 2 - 1
                for _ in range(k):   # (a quarter turn of the picture turns its slopes too)
                    q = np.rot90(q); v = np.rot90(v); v = np.stack([-v[..., 1], v[..., 0]], -1)
                if fx: q = q[:, ::-1]; v = v[:, ::-1] * np.array([-1, 1])
                q = q.copy(); q[..., :2] = v * 0.5 + 0.5
            else:
                q = np.rot90(q, k)
                if fx: q = q[:, ::-1]
            ox = (gx + int(rng.integers(-step // 3, step // 3))) % size
            oy = (gy + int(rng.integers(-step // 3, step // 3))) % size
            ys = (np.arange(n) + oy) % size; xs = (np.arange(n) + ox) % size
            acc[np.ix_(ys, xs)] += q * feather
            wsum[np.ix_(ys, xs)] += feather
    return acc / wsum


def tile(p, reps):
    return np.tile(p, (reps, reps, 1))


def write_dds(arr, path, fmt):
    """a DDS with its full mip chain (as tools/assets.py), compressed by PIL"""
    im = Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8), 'RGBA')
    if fmt == 'DXT1': im = im.convert('RGB').convert('RGBA')
    levels, cur = [], im
    while True:
        levels.append(cur)
        if min(cur.size) <= 4: break
        cur = cur.resize((max(4, cur.size[0] // 2), max(4, cur.size[1] // 2)), Image.BOX)
    payload = b''
    for lv in levels:
        b = io.BytesIO(); lv.save(b, format='DDS', pixel_format=fmt); payload += b.getvalue()[128:]
    b = io.BytesIO(); levels[0].save(b, format='DDS', pixel_format=fmt); head = bytearray(b.getvalue()[:128])
    struct.pack_into('<I', head, 8, struct.unpack_from('<I', head, 8)[0] | 0x20000)   # DDSD_MIPMAPCOUNT
    struct.pack_into('<I', head, 28, len(levels))
    struct.pack_into('<I', head, 108, struct.unpack_from('<I', head, 108)[0] | 0x400008)   # complex | mipmap
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(bytes(head) + payload)


def match(src, ref):
    """src's colours moved to ref's: each channel's mean and spread"""
    out = src.copy()
    for c in range(3):
        s, r = src[..., c], ref[..., c]
        out[..., c] = (s - s.mean()) / max(s.std(), 1e-3) * r.std() + r.mean()
    return np.clip(out, 0, 1)


def material(name):
    d_src, n_src, box, k = MATS[name]
    D, N = load(d_src), load(n_src)
    pd = seamless(squared(crop(D, box)))
    pn = seamless(squared(crop(N, box)))
    # (Skyrim's stretch scattered over the sheet - each copy turned and flipped its own way and feathered into the next, so
    # no repeat shows)
    td = bomb(up(pd, S // 3), S, 7)
    tn = bomb(up(pn, S // 3, True), S, 7, normal=True)
    our_d = np.asarray(Image.open(OUR / f'{name}_d.dds').convert('RGBA').resize((S, S), Image.LANCZOS), np.float32) / 255.0
    our_n = np.asarray(Image.open(OUR / f'{name}_n.dds').convert('RGBA').resize((S, S), Image.LANCZOS), np.float32) / 255.0
    ours = match(our_d[..., :3], pd[..., :3])
    # (Skyrim's surface on top; our wear underneath shows as light and shade - its low places darker, its rubbed edges lighter)
    lum = ours.mean(-1, keepdims=True); lum = lum / max(lum.mean(), 1e-3)
    col = td[..., :3] * k * (0.75 + 0.25 * lum) + ours * (1 - k)
    d = np.dstack([np.clip(col, 0, 1), np.ones(col.shape[:2])])
    # normals: Skyrim's detail added to ours (tangent space: the slopes add)
    a = our_n[..., :3] * 2 - 1; b = tn[..., :3] * 2 - 1
    nx = a[..., 0] + b[..., 0] * k * 1.1; ny = a[..., 1] + b[..., 1] * k * 1.1
    nz = np.maximum(a[..., 2], 0.2)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    spec = np.clip(our_n[..., 3] * (1 - k) + tn[..., 3] * k, 0, 1)
    n = np.dstack([nx / ln * 0.5 + 0.5, ny / ln * 0.5 + 0.5, nz / ln * 0.5 + 0.5, spec])
    write_dds(d, TEX_OUT / f'{name}_d.dds', 'DXT1')
    write_dds(n, TEX_OUT / f'{name}_n.dds', 'DXT5')
    print(name, 'from', d_src, '->', TEX_OUT / f'{name}_d.dds')


def giantclub():
    """Skyrim's own giant club in a player's hands: its mesh (staged from Skyrim - Meshes1.bsa) taken to 60% and its grip brought
    to the hands (tools/modelconv/nifmove), its textures to 4K under our own names"""
    src = pathlib.Path('/tmp/gc/giantclub.nif')
    if not src.exists():
        subprocess.run([sys.executable, str(ROOT / 'tools' / 'bsalz4.py'), '/mnt/user-data/uploads/un_tmp/gc/meshes__weapons__giant__giantclub.nif.lz', str(src)], check=True)
    MESH_OUT.mkdir(parents=True, exist_ok=True)
    out = MESH_OUT / 'giantclub.nif'
    T = pathlib.Path('/home/claude/tools')
    subprocess.run([str(T / 'nifmove'), '0.6', '0', '-16', '0', str(src), str(out)], check=True)
    subprocess.run([str(T / 'addprn'), str(out), str(out), 'WeaponBack'], check=True)
    subprocess.run([str(T / 'texswap'), str(out), str(out), 'textures\\weapons\\giant\\GiantClub.dds', 'CurseOfAlduin\\tablet\\sk_giantclub_d.dds',
                    'textures\\weapons\\giant\\GiantClub_n.dds', 'CurseOfAlduin\\tablet\\sk_giantclub_n.dds'], check=True)
    d = np.asarray(Image.open(SRC / 'textures__weapons__giant__giantclub.dds').convert('RGBA'), np.float32) / 255.0
    n = np.asarray(Image.open(SRC / 'textures__weapons__giant__giantclub_n.dds').convert('RGBA'), np.float32) / 255.0
    write_dds(up(d, S), TEX_OUT / 'sk_giantclub_d.dds', 'DXT1')
    write_dds(up(n, S, True), TEX_OUT / 'sk_giantclub_n.dds', 'DXT5')
    print('giantclub ->', out)


def grain(h, w, seed, scales=((3, 1.0), (9, 0.6), (28, 0.35))):
    """wrap-around detail: gaussian-filtered noise (FFT) at a few sizes, summed, unit spread"""
    rng = np.random.default_rng(seed)
    fy = np.fft.fftfreq(h)[:, None]; fx = np.fft.fftfreq(w)[None, :]
    acc = np.zeros((h, w), np.float32)
    for px, a in scales:
        f = np.fft.fft2(rng.standard_normal((h, w)).astype(np.float32))
        acc += a * np.real(np.fft.ifft2(f * np.exp(-2 * (np.pi * px) ** 2 * (fx ** 2 + fy ** 2)))).astype(np.float32)
    return (acc - acc.mean()) / (acc.std() + 1e-6)


def detailed(d, n, size, seed, tone, bump):
    """Skyrim's small clutter sheet taken to 4K: Lanczos up, then the fine grain its 256 px can't hold laid in - the colour
    lightened and darkened by it, its slopes added to the normal map"""
    D = up(d, size); N = up(n, size, True)
    g = grain(size[1], size[0], seed)
    D[..., :3] = np.clip(D[..., :3] * (1 + tone * g[..., None]), 0, 1)
    gy, gx = np.gradient(g)
    v = N[..., :3] * 2 - 1
    v[..., 0] -= gx * bump; v[..., 1] -= gy * bump
    v /= np.linalg.norm(v, axis=-1, keepdims=True) + 1e-6
    N[..., :3] = v * 0.5 + 0.5
    return D, N


def egg_detail(d, n, size, seed):
    """(Noah, Nov 30: "Make the textures 4k on the spider egg") Skyrim's spider egg sheet is 128 px - taken to 4K it would only be
    a blur, so its 4K is grown: a cluster of glossy egg-beads (worley domes, dark creases between), fine webbing strands over them and
    a mottle, all in the colours of Skyrim's own sheet (its colours kept, laid under the new detail); the normal map from that relief,
    its gloss on the beads' tops"""
    from scipy.spatial import cKDTree
    W, H = size
    base = np.asarray(Image.fromarray((d[..., :3] * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32) / 255
    base = np.asarray(Image.fromarray((base * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(18)), np.float32) / 255
    rng = np.random.default_rng(seed)
    pts = rng.random((7000, 2)) * [H, W]
    Tr = cKDTree(pts, boxsize=[H, W])
    yy, xx = np.mgrid[0:H, 0:W]
    dd, ii = Tr.query(np.stack([yy.ravel() + 0.5, xx.ravel() + 0.5], 1) % [H, W], k=2, workers=-1)
    F1 = dd[:, 0].reshape(H, W).astype(np.float32); F2 = dd[:, 1].reshape(H, W).astype(np.float32)
    cid = ii[:, 0].reshape(H, W)
    edge = (F2 - F1) / (F2 + F1 + 1e-6)                             # (0 on a crease, toward 1 at a bead's middle)
    dome = np.sqrt(np.clip(edge * 2.2, 0, 1))
    shade = rng.random(len(pts)).astype(np.float32)[cid]             # (each bead its own shade)
    gr = grain(H, W, seed + 1, ((2, 1.0), (6, 0.6)))
    webs = grain(H, W, seed + 2, ((14, 1.0), (40, 0.6)))
    strand = np.exp(-(webs / 0.04) ** 2) * 0.45                       # (pale webbing: where a slow field crosses zero)
    col = base * (0.5 + 0.6 * dome[..., None]) * (0.8 + 0.4 * shade[..., None]) * (1 + 0.06 * gr[..., None])
    hl = np.clip(dome - 0.9, 0, 1) / 0.1                              # (each bead's wet glint, small)
    col = col + hl[..., None] ** 3 * np.array([0.12, 0.13, 0.09], np.float32)
    col = col * (1 - strand[..., None]) + strand[..., None] * np.array([0.72, 0.74, 0.66], np.float32)
    D = np.dstack([np.clip(col, 0, 1), np.ones((H, W), np.float32)])
    hgt = dome * 1.0 + strand * 0.35 + gr * 0.03
    gy, gx = np.gradient(hgt)
    v = np.dstack([-gx * 9, -gy * 9, np.ones_like(hgt)]); v /= np.linalg.norm(v, axis=-1, keepdims=True)
    N = np.dstack([v * 0.5 + 0.5, np.clip(0.25 + 0.6 * dome + 0.4 * hl, 0, 1)])
    return D.astype(np.float32), N.astype(np.float32)


CLUTTER = pathlib.Path('/mnt/user-data/uploads/un_tmp/sr')
T = pathlib.Path('/home/claude/tools')


def vanilla(rel):
    """a file of Skyrim's (staged LZ4-framed from his archives) unpacked to /tmp/sr"""
    out = pathlib.Path('/tmp/sr') / rel.split('__')[-1].replace('.lz', '')
    if not out.exists():
        out.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run([sys.executable, str(ROOT / 'tools' / 'bsalz4.py'), str(CLUTTER / rel), str(out)], check=True)
    return out


def held(name, nif, seat, sheets):
    """(Noah, Nov 30: "the Actual Skyrim sweet roll with our fuse built into it" / "the actual Skyrim frost spider sac in the size of
    a baseball in the players palm") Skyrim's own clutter model grafted into ours (tools/modelconv/nifgraft): turned upright, sized
    for the palm, our own parts named in seat['drop'] taken out; its sheets at 4K under our own names"""
    base = ROOT / 'assets' / 'fx' / 'Meshes' / 'CurseOfAlduin' / 'tablet' / f'{name}.nif'
    MESH_OUT.mkdir(parents=True, exist_ok=True)
    out = MESH_OUT / f'{name}.nif'
    if seat.get('lift'):   # (our own parts lifted first, so Skyrim's model keeps our palm line)
        subprocess.run([str(T / 'nifmove'), '1', '0', str(seat['lift']), '0', str(base), str(out)], check=True); base = out
    subprocess.run([str(T / 'nifgraft'), str(base), str(vanilla(nif)), str(out), str(seat['scale']), '-90', '0', str(seat['ty']), '0',
                    *seat['drop']], check=True)
    swaps = []
    for src_path, ours, d_lz, n_lz, size, seed, tone, bump in sheets:
        d = np.asarray(Image.open(vanilla(d_lz)).convert('RGBA'), np.float32) / 255.0
        n = np.asarray(Image.open(vanilla(n_lz)).convert('RGBA'), np.float32) / 255.0
        D, N = (tone(d, n, size, seed) if callable(tone) else detailed(d, n, size, seed, tone, bump))
        write_dds(D, TEX_OUT / f'{ours}_d.dds', 'DXT1')
        write_dds(N, TEX_OUT / f'{ours}_n.dds', 'DXT5')
        swaps += [src_path + '.dds', f'CurseOfAlduin\\tablet\\{ours}_d.dds', src_path + '_n.dds', f'CurseOfAlduin\\tablet\\{ours}_n.dds']
    subprocess.run([str(T / 'texswap'), str(out), str(out), *swaps], check=True)
    print(name, '->', out)


ING = 'textures__clutter__ingredients__'


def sweetroll():
    held('sweetroll', 'meshes__clutter__ingredients__sweetroll01.nif.lz', {'lift': 1.5, 'scale': 0.5, 'ty': 3.83, 'drop': ['Bun:0', 'Glaze:1']},
         [('textures\\clutter\\ingredients\\SweetRoll01', 'sk_sweetroll', ING + 'sweetroll01.dds.lz', ING + 'sweetroll01_n.dds.lz',
           (4096, 2048), 11, 0.07, 3.0)])
    icing_dollop(MESH_OUT / 'sweetroll.nif')


def icing_dollop(nif, cx=0.0, cz=-0.15):
    """(Noah, Nov 30: "Can you cover the hole in the middle of the cake under the fuse?" - his pick: an icing dollop) a swirl of the
    roll's own icing (its texture's icing, top of the sheet) filling the hole round the fuse: hugging the fuse at its top, spilling
    over the hole's lip, its foot tucked down inside; a soft spiral ridge round it as piped icing has"""
    prof = [(0.40, 12.15), (0.75, 12.06), (1.08, 11.80), (1.36, 11.46), (1.47, 11.18), (1.30, 10.80), (1.05, 10.45)]
    P = np.array(prof)
    tt = np.linspace(0, 1, len(P)); ts = np.linspace(0, 1, 28)
    R = np.interp(ts, tt, P[:, 0]); Yp = np.interp(ts, tt, P[:, 1])
    R = np.convolve(np.pad(R, 2, mode='edge'), np.ones(5) / 5, 'valid'); Yp = np.convolve(np.pad(Yp, 2, mode='edge'), np.ones(5) / 5, 'valid')
    nu = 72
    pts = np.zeros((len(ts), nu + 1, 3)); uv = np.zeros((len(ts), nu + 1, 2))
    for i, a in enumerate(ts):
        env = math.sin(math.pi * min(1.0, a / 0.75)) if a < 0.75 else 0.0
        for j in range(nu + 1):
            ph = 2 * math.pi * j / nu
            ridge = 0.11 * env * math.sin(3 * ph + 11.0 * R[i])            # (the piped spiral)
            r = R[i] + 0.05 * env * math.sin(5 * ph + 2.0)
            pts[i, j] = (cx + r * math.cos(ph), Yp[i] + ridge, cz + r * math.sin(ph))
            uv[i, j] = (j / nu * 2.0, 0.04 + 0.2 * a)
    # normals from the surface (its rows and its round), pointing out and up
    du = np.gradient(pts, axis=1); dv = np.gradient(pts, axis=0)
    n = np.cross(du, dv); n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9
    if n[2, nu // 4, 1] < 0: n = -n
    lines = []
    for i in range(len(ts)):
        for j in range(nu + 1):
            x, y, z = pts[i, j]; nx, ny, nz = n[i, j]; u, v = uv[i, j]
            lines.append(f'v {x:.4f} {y:.4f} {z:.4f} {nx:.4f} {ny:.4f} {nz:.4f} {u:.4f} {v:.4f}')
    for i in range(len(ts) - 1):
        for j in range(nu):
            a = i * (nu + 1) + j; b = a + 1; c = a + nu + 1; d = c + 1
            lines += [f't {a} {b} {c}', f't {b} {d} {c}']
    job = pathlib.Path('/tmp/sr/dollop.txt'); job.write_text('\n'.join(lines) + '\n')
    subprocess.run([str(T / 'nifaddmesh'), str(nif), str(nif), 'Skyrim_SweetRoll01:4', 'Skyrim_IcingDollop', str(job)], check=True)


def eggsac():
    held('eggsac', 'meshes__clutter__ingredients__spideregg01.nif.lz', {'scale': 0.55, 'ty': 3.7, 'drop': ['Egg:0', 'Web:1']},
         [('textures\\clutter\\ingredients\\SpiderEgg01', 'sk_spideregg', ING + 'spideregg01.dds.lz', ING + 'spideregg01_n.dds.lz',
           (4096, 2048), 12, egg_detail, 0)])



TENT = pathlib.Path('/mnt/user-data/uploads/un_tmp/tent')


def tentacle_sheets():
    """(Noah, Nov 30: "make the tentacles 4k ... hyper realistic they need to look magical") Hermaeus Mora's tentacle skin (Skyrim's
    GrowTenticle, 128 x 512) grown to 1024 x 4096: its dark folds kept, fine wet fibres and creases laid along its length; and a glow
    map for it - veins of green light branching up the tentacle, as the Black Books' magic burns in them"""
    src = TENT / 'textures__dlc02__effects__growtenticle.dds.lz'
    out = pathlib.Path('/tmp/tent/growtenticle.dds')
    if not out.exists(): subprocess.run([sys.executable, str(ROOT / 'tools' / 'bsalz4.py'), str(src), str(out)], check=True)
    d = np.asarray(Image.open(out).convert('RGBA'), np.float32) / 255
    W, H = 1024, 4096
    up_ = np.asarray(Image.fromarray((d * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32) / 255
    fib = grain(H, W, 31, ((1.5, 1.0), (4, 0.6)))
    fib = np.asarray(Image.fromarray(((fib - fib.min()) / (np.ptp(fib) + 1e-6) * 255).astype(np.uint8)).resize((W, H // 6)).resize((W, H), Image.BICUBIC), np.float32) / 255
    crease = grain(H, W, 32, ((6, 1.0), (16, 0.6)))
    # (Noah, Dec 1: "like a green octopus tenticles") its folds' light and shade kept, the skin coloured an octopus green - mottled
    # darker in patches, paler flecks, a wet sheen
    lum = up_[..., :3].mean(-1, keepdims=True); lum = lum / (lum.mean() + 1e-6)
    from scipy.spatial import cKDTree
    rng = np.random.default_rng(35)
    pts = rng.random((2600, 2)) * [H, W]
    yy, xx = np.mgrid[0:H, 0:W]
    dd, _ = cKDTree(pts, boxsize=[H, W]).query(np.stack([yy.ravel() + 0.5, xx.ravel() + 0.5], 1) % [H, W], k=2, workers=-1)
    F1 = dd[:, 0].reshape(H, W).astype(np.float32); F2 = dd[:, 1].reshape(H, W).astype(np.float32)
    spot = np.clip(1 - F1 / 26.0, 0, 1) ** 1.5                        # (dark mottles)
    base = np.array([0.20, 0.46, 0.18], np.float32)
    col = base * (0.55 + 0.6 * lum) * (0.8 + 0.4 * fib[..., None]) * (1 + 0.08 * crease[..., None])
    col = col * (1 - 0.45 * spot[..., None]) + np.array([0.55, 0.75, 0.45], np.float32) * 0.18 * np.exp(-(F1 / 5.0) ** 2)[..., None]
    col += np.array([0.02, 0.05, 0.03], np.float32) * (0.5 + 0.5 * fib[..., None])   # (a wet sheen)
    # (Noah, Dec 1: "octopus circles ... they need to have suction cups ... dark purple with 4k textures hyper realistic"; his picks:
    # two rows on the inner side, 4K painted relief) the sheet taken to 4K-class (2048 round x 8192 along) and two staggered rows of
    # suckers laid down the inside of each arm's curl (u 0.58 - found from the arms' own bend), each a real octopus sucker in relief:
    # a raised fleshy lip, a dished funnel ribbed with radial grooves, a small raised ring round a dark central pit; big at the root,
    # shrinking to pinheads at the tip, round on the arm's surface (the sheet's stretch round and along the arm undone)
    W2, H2 = 2048, 8192
    big = lambda a: np.asarray(Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8)).resize((W2, H2), Image.BICUBIC), np.float32) / 255
    col2 = np.dstack([big(np.clip(col[..., i], 0, 1)) for i in range(3)])
    alpha2 = big(up_[..., 3])
    lum2 = big(np.clip(lum[..., 0] / 2, 0, 1)) * 2
    fine = grain(2048, 2048, 36, ((1.0, 1.0), (2.5, 0.5)))
    fine = np.tile(fine, (H2 // 2048, 1))
    # the arm as measured (tools: its rings' centres and radii, v 0 = the tip, v 1 = the root)
    TV = np.array([0, .056, .111, .167, .222, .278, .333, .389, .444, .5, .556, .611, .667, .722, .778, .833, .889, .944, 1])
    TR = np.array([.09, .15, .31, .27, .4, .37, .41, .43, .46, .48, .51, .53, .56, .59, .63, .68, .75, .87, 1.01])
    TR = np.maximum.accumulate(np.convolve(np.pad(TR, 1, mode='edge'), [1 / 3] * 3, 'valid'))   # (smoothed, never thinner toward the root)
    TS = np.array([0, .48, 1.18, 1.87, 2.57, 3.27, 3.75, 4.24, 4.83, 5.31, 5.78, 6.26, 6.74, 7.22, 7.8, 8.25, 8.74, 9.29, 9.87])
    rad = lambda v: np.interp(v, TV, TR); arc = lambda v: np.interp(v, TV, TS); arc_v = lambda sv: np.interp(sv, TS, TV)
    UC, ROW = 0.58, 0.0875
    hgt = (lum2 - 1) * 0.05 + fine * 0.0035           # (the skin's own folds, a fine grain)
    cup = np.zeros((H2, W2), np.float32); hc = np.zeros((H2, W2), np.float32); spec = np.full((H2, W2), 0.4, np.float32)
    ccol = np.zeros((H2, W2, 3), np.float32)
    rng = np.random.default_rng(37)
    sv, side = 9.45, 1
    while True:
        v = arc_v(sv); r = rad(v)
        if v < 0.07: break
        R = 0.30 * r
        uc = UC + side * ROW + rng.normal(0, 0.006); vs = sv + rng.normal(0, 0.03 * R)
        R *= 1 + rng.normal(0, 0.05)
        # its patch on the sheet
        vlo, vhi = arc_v(vs - 1.35 * R), arc_v(vs + 1.35 * R)
        y0, y1 = int(vlo * H2) - 2, int(vhi * H2) + 3
        du = 1.35 * R / (2 * np.pi * rad(vlo))
        x0, x1 = int((uc - du) * W2) - 2, int((uc + du) * W2) + 3
        yy, xx = np.mgrid[max(y0, 0):min(y1, H2), x0:x1]
        vv = (yy + 0.5) / H2; uu = (xx + 0.5) / W2
        dy = arc(vv) - vs; dx = (uu - uc) * 2 * np.pi * rad(vv)
        rho = np.hypot(dx, dy) / R; th = np.arctan2(dy, dx)
        xs = xx % W2
        sm = lambda e0, e1, t: np.clip((t - e0) / (e1 - e0), 0, 1) ** 2 * (3 - 2 * np.clip((t - e0) / (e1 - e0), 0, 1))
        wob = 1 + 0.025 * np.sin(5 * th + rng.random() * 6.3)               # (a living lip: not a perfect circle)
        q = rho * wob
        lip = np.exp(-((q - 0.84) / 0.1) ** 2)
        skirt = 0.28 * sm(1.3, 0.95, q)
        dish = -0.42 * sm(0.78, 0.3, q)
        ribs = 0.07 * np.cos(24 * th) * sm(0.3, 0.42, q) * sm(0.8, 0.66, q)
        ring = 0.3 * np.exp(-((q - 0.22) / 0.06) ** 2)
        pit = -0.75 * sm(0.16, 0.07, q)
        dent = 0.025 * np.cos(q * 70) * lip
        h = skirt + lip * 0.9 + dish + ribs + ring + pit + dent
        m = sm(1.3, 1.0, q)                                                  # (how much of this pixel is sucker)
        # its colours: dark purple flesh - a paler violet on the lip's crest, deep plum in the funnel, near black in the pit
        cr = np.array([0.25, 0.085, 0.29], np.float32) * (1 + rng.normal(0, 0.07))   # (each its own shade of plum)
        c = cr * (0.85 + 0.3 * lip[..., None]) + np.array([0.07, 0.035, 0.075], np.float32) * lip[..., None] ** 3   # (the lip thin and paler at its crest)
        c = c * (1 - 0.5 * sm(0.8, 0.32, q))[..., None]                                   # (the funnel deeper)
        c = c * (1 + 0.22 * np.cos(24 * th) * sm(0.3, 0.42, q) * sm(0.8, 0.66, q))[..., None]   # (its ribs)
        c = c + np.array([0.09, 0.03, 0.1], np.float32) * (ring / 0.3)[..., None] * 0.6     # (the inner ring round the pit)
        c = c * (1 - 0.88 * sm(0.17, 0.08, q))[..., None]
        ok = yy >= 0
        sl = (yy, xs)
        old = cup[sl]
        take = m > old
        cup[sl] = np.where(take, m, old)
        hc[sl] = np.where(old > 0, np.maximum(hc[sl], h), h)          # (where two suckers' skirts meet: the higher - no seam)
        ccol[sl] = np.where(take[..., None], c, ccol[sl])
        spec[sl] = np.where(take, 0.4 + 0.5 * m * (0.6 + 0.4 * lip), spec[sl])
        sv -= 1.1 * R * 1.0; side = -side
    hgt = hgt * (1 - cup) + hc
    grit = fine * 0.08
    cupc = np.clip(ccol * (1 + grit[..., None]), 0, 1)
    # the skin right round each sucker darkened a touch (where it meets the arm) and tinted toward the cups' plum
    edge = np.clip(cup * 4, 0, 1) * (1 - cup)
    col2 = col2 * (1 - 0.25 * edge[..., None]) + np.array([0.06, 0.0, 0.07], np.float32) * edge[..., None]
    col2 = col2 * (1 - cup[..., None]) + cupc * cup[..., None]
    D = np.dstack([np.clip(col2, 0, 1), np.maximum(alpha2, cup)])
    write_dds(D, TEX_OUT.parent / 'spellmenu' / 'sk_tentacle_d.dds', 'DXT5')
    # its normal map from the relief (the lip's light and shade, the funnels' hollows), its alpha the wet shine - glossier on the cups
    gy, gx = np.gradient(hgt)
    k = 60.0
    nv = np.dstack([-gx * k, -gy * k, np.ones_like(hgt)]); nv /= np.linalg.norm(nv, axis=-1, keepdims=True)
    write_dds(np.dstack([nv * 0.5 + 0.5, spec]), TEX_OUT.parent / 'spellmenu' / 'sk_tentacle_n.dds', 'DXT5')
    del nv, gx, gy
    np.save('/tmp/tent/cupmask.npy', cup[::2, ::2].astype(np.float16))
    # the glow map: veins - a slow field's zero lines, stretched along the length, branching; brightest toward the tip; none on the
    # suckers (they stay dark purple)
    cupm = cup[::2, ::2]
    v1 = grain(H // 4, W, 33, ((10, 1.0), (24, 0.5)))
    v2 = grain(H // 4, W, 34, ((5, 1.0), (12, 0.5)))
    vein = np.exp(-(v1 / 0.06) ** 2) + 0.6 * np.exp(-(v2 / 0.05) ** 2)
    vein = np.asarray(Image.fromarray(np.clip(vein * 255, 0, 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32) / 255
    along = np.linspace(1.0, 0.45, H)[:, None]                        # (V 0 at the tip: brighter there)
    g = np.clip(vein * along * 1.2, 0, 1) * (1 - np.clip(cupm * 1.2, 0, 1))
    G = np.dstack([g * 0.35, g * 1.0, g * 0.45, np.ones_like(g)])
    write_dds(G, TEX_OUT.parent / 'spellmenu' / 'sk_tentacle_g.dds', 'DXT1')
    print('tentacle sheets ->', TEX_OUT.parent / 'spellmenu')


def apocrypha_tentacles():
    """(his pick: Hermaeus Mora's own, from Dragonborn) the Grasp of Apocrypha's Magic-menu model on his PC: Skyrim's
    TentacleBookAttach (the Black Books' tentacles: three real, skinned 3D tentacles) - its loop made to play by itself (nifunseq), its
    flat sprite tentacles and placeholder box taken off, sized and set rising out of our open book's pages, their skin our 4K sheet with
    green veins glowing; then our book grafted in and the game's model's green mist and glow laid over (tools/spellmenu.py's own layers)"""
    tentacle_sheets()
    src = TENT / 'meshes__dlc02__effects__tentaclebookattach.nif.lz'
    raw = pathlib.Path('/tmp/tent/tentaclebookattach.nif')
    if not raw.exists(): subprocess.run([sys.executable, str(ROOT / 'tools' / 'bsalz4.py'), str(src), str(raw)], check=True)
    out = OUT / 'Meshes' / 'CurseOfAlduin' / 'spellmenu' / 'apocrypha.nif'
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = pathlib.Path('/tmp/tent/t_loop.nif')
    s = 0.018   # (Noah, Nov 30 night: the tentacles half as big - his pick: just the tentacles; Dec 1: "shorter and thicker")
    UNSEQ = [str(T / 'nifunseq'), str(raw), str(tmp), 'AutoLoop', 'TenticleBookAttach', str(s), str(25 * s), str(-6.2 + 3 * s), str(4.5 + 4 * s), '90',   # (Dec 1: their roots in the pages - flush, no gap)
                      # (Noah, Dec 1: "coming out of the center of the pages facing the same direction" - turned to point out of the open pages, toward you)
                   
                    'emissive', '0.25', '0.9', '0.35', '0.6', 'fatten', '10', 'spread', '8', 'wiggle', '3.0', '28', '18',   # (Dec 1: "like little arnies from black ops 3 zombies" - a slow squirming octopus wave down each arm, 3 s a loop)
                   
                    'aura', 'textures\\CurseOfAlduin\\spellmenu\\surf_soul.dds', '0.35', '1.0', '0.45', '1.6', '1.18', '-2.5', 'glowmap', 'textures\\CurseOfAlduin\\spellmenu\\sk_tentacle_g.dds']
    subprocess.run(UNSEQ, check=True)
    subprocess.run([str(T / 'nifdrop'), str(tmp), str(tmp), 'Box01', 'Plane05:0', 'Plane06:0', 'Plane07:0', 'Plane08:0', 'Plane09:0'], check=True)
    subprocess.run([str(T / 'texswap'), str(tmp), str(tmp), 'textures\\dlc02\\effects\\GrowTenticle.dds', 'textures\\CurseOfAlduin\\spellmenu\\sk_tentacle_d.dds'], check=True)
    subprocess.run([str(T / 'texswap'), str(tmp), str(tmp), 'textures\\dlc02\\dungeons\\apocrypha\\DarkTentacle01_n.dds', 'textures\\CurseOfAlduin\\spellmenu\\sk_tentacle_n.dds'], check=True)   # (Dec 1: the suckers' relief)
    sys.path.insert(0, str(ROOT / 'tools'))
    import spellmenu as SM
    book = SM.WORK / 'apocrypha_book.nif'
    subprocess.run([str(T / 'nifdrop'), str(ROOT / 'assets' / 'fx' / 'Meshes' / 'CurseOfAlduin' / 'tablet' / 'apocrypha_r.nif'), str(book), 'BookGlow', 'SpellCircle0', 'SpellCircle1'], check=True, capture_output=True)
    subprocess.run([str(T / 'nifgraft'), str(tmp), str(book), str(tmp), '1', '0', '0', '0', '0'], check=True)
    green = (0.45, 1.0, 0.45)
    J = SM.Job()
    J.card('Glow', SM.GLOW, 16, green, 0.3, flip=False, at=(0.0, -9, 4.5))
    J.card('TipGlow', SM.GLOW, 9, green, 0.25, flip=False, at=(0.0, -14, 4.5))
    # (Noah, Dec 1: "green particles and mist coming from the pages into the tenticles") a green mist and motes drawn up off the
    # pages and along the arms: open funnels from the page face out along the tentacles, wide at the pages, their textures flowing
    # outward, faded at both ends
    def tube(name, t, col, sc, y0, y1, r0, r1, us, vs, nu=20, nv=10):
        V, UV, A, F = [], [], [], []
        for i in range(nv + 1):
            q = i / nv; y = y0 + (y1 - y0) * q; r = r0 + (r1 - r0) * q
            for j in range(nu + 1):
                a = 2 * math.pi * j / nu
                V.append((r * math.cos(a), y, 4.5 + r * math.sin(a))); UV.append((j / nu * 2, 1 - q)); A.append(math.sin(math.pi * q) ** 1.1)
        for i in range(nv):
            for j in range(nu):
                a = i * (nu + 1) + j; b = a + 1; c = a + nu + 1; d = c + 1
                F += [(a, c, b), (b, c, d)]
        J.mesh(name, f'tex={t} color={col[0]:.3f},{col[1]:.3f},{col[2]:.3f},1 scale={sc:.3f} blend=add uscroll={us} vscroll={vs}', V, UV, F, A)
    # (each starts at the open pages' face where its ring meets them - the pages slant back from the spine, y = -6 - |x|/4 -
    # so no ring pokes out through the cover behind)
    tube('PageMist', SM.SWIRL, green, 0.55, -7.6, -14.5, 6.0, 2.2, 7, 3.2)
    tube('PageMist2', SM.SWIRL, (0.3, 0.8, 0.35), 0.4, -7.2, -12.5, 4.5, 3.0, -9, 4.4)
    tube('PageMotes', SM.MOTES, (0.6, 1.0, 0.6), 0.75, -7.35, -15.5, 5.0, 1.8, 5, 2.4)
    job = [f'out {out}', f'base {tmp}'] + J.L
    (SM.WORK / 'apocrypha_sky.job').write_text('\n'.join(job) + '\n')
    subprocess.run([str(T / 'fxwrite'), str(SM.WORK / 'apocrypha_sky.job')], check=True)
    print('apocrypha ->', out)
    return UNSEQ


def apocrypha_frames(n=30, period=3.0):
    """(Noah, Dec 1: "show me the animation in the preview in the workshop") the tentacles' squirm for the workshop: the loop
    posed at n moments (nifunseq wigglephase), each pose's points for every tentacle shape, laid into the Magic-menu model's
    workshop copy (live/spell_apocrypha.json) as its frames - and the mist and motes' scrolling, so they flow there as in the game"""
    import base64, gzip, json
    UNSEQ = apocrypha_tentacles()
    frames = {}
    for k in range(n):
        tmp = pathlib.Path(f'/tmp/tent/frame.nif')
        args = list(UNSEQ); args[2] = str(tmp); args += ['wigglephase', f'{period * k / n:.4f}']
        subprocess.run(args, check=True, capture_output=True)
        raw = subprocess.run([str(T / 'nifworld'), str(tmp)], capture_output=True, text=True).stdout
        cur = None
        for l in raw.splitlines():
            if l.startswith('shape'): cur = l.split('\t')[0][6:]; frames.setdefault(cur, []).append([]) if cur.startswith('Object') else None
            elif l.startswith('v ') and cur and cur.startswith('Object'): frames[cur][-1].append([float(x) for x in l.split()[1:4]])
    live = ROOT / 'build' / 'preview' / 'live' / 'spell_apocrypha.json'
    d = json.loads(live.read_text())
    anim = {'period': period, 'n': n, 'shapes': {}}
    for nm, fr in frames.items():
        a = np.asarray(fr, np.float32)   # (n, verts, 3)
        anim['shapes'][nm] = base64.b64encode(gzip.compress(a.tobytes(), 9)).decode()
    anim['scroll'] = {'PageMist': [7, 3.2], 'PageMist2': [-9, 4.4], 'PageMotes': [5, 2.4]}
    d['anim'] = anim
    live.write_text(json.dumps(d, separators=(',', ':')))
    print('frames', n, 'for', list(frames), '->', live, live.stat().st_size // 1024, 'KB')

if __name__ == '__main__':
    names = sys.argv[1:] or list(MATS) + ['giantclub', 'sweetroll', 'eggsac']
    for nm in names:
        {'giantclub': giantclub, 'sweetroll': sweetroll, 'eggsac': eggsac, 'apocrypha': apocrypha_tentacles, 'apocrypha_frames': apocrypha_frames}.get(nm, lambda: material(nm))()
