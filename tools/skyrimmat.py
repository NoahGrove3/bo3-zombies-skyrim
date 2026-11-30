"""(Noah, Nov 29: "The models need to be 4k hyper realistic textures so they look like real Skyrim weapons" - his answer "Both":
Skyrim's own materials for the weapons made from Skyrim's) the Tablet models' metals remade from Skyrim's own: a clean stretch of
the real weapon's surface (from HIS install - the Nordic hammer, the Daedric mace, the Falmer sword) made seamless, sharpened up to
4K and laid over our own 4K sheet (our wear and shine kept underneath, coloured to match Skyrim's); and Skyrim's own giant club
brought down to a player's hands with its textures at 4K.

Nothing of this is committed: Skyrim's files are read from /mnt/user-data/uploads/un_tmp/sk (staged from his game) and what this
writes goes to build/skymat (git-ignored) - installed on his PC only, kept there by the installer's keep-list, and read by the
doc's previews so the doc shows what his game does.

    python3 tools/skyrimmat.py [names...]"""
import io, pathlib, struct, subprocess, sys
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
        D, N = detailed(d, n, size, seed, tone, bump)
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


def eggsac():
    held('eggsac', 'meshes__clutter__ingredients__spideregg01.nif.lz', {'scale': 0.55, 'ty': 3.7, 'drop': ['Egg:0', 'Web:1']},
         [('textures\\clutter\\ingredients\\SpiderEgg01', 'sk_spideregg', ING + 'spideregg01.dds.lz', ING + 'spideregg01_n.dds.lz',
           (4096, 2048), 12, 0.05, 2.0)])


if __name__ == '__main__':
    names = sys.argv[1:] or list(MATS) + ['giantclub', 'sweetroll', 'eggsac']
    for nm in names:
        {'giantclub': giantclub, 'sweetroll': sweetroll, 'eggsac': eggsac}.get(nm, lambda: material(nm))()
