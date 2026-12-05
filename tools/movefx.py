"""(Noah, Dec 3: "a lot of our weapon effects look really low quality and blurry. And a lot of the class weapon abilities ... Most of them
are invisible"; his pick for the fix, "Our own 3D effects": each move's effect rebuilt as real 3D shapes matching its workshop preview,
like the new Dragonborn Cloak) the class moves' effects as 3D models in the game's units, crisp textures of the preview's own colours
(docs/workshop/v2/vfx.js ELEM), grown and faded by src/Gun.cpp GrowEx - in place of the baked flipbook cards (tools/fxbake.py), which
came out dim and soft, and the effects-map stand-ins, which hung by hand barely drew.

Each preview's pieces (vfx.js makeEffect) and what stands for them here:
  impact: core    the element's flare  -> a bright core that always faces you inside a churning ball of the element (falloff: soft at
                                          its edge, so it reads round from every side); its sparks a burst of streaks thrown out in 3D,
                                          grown outward as the flare dies; a lingering puff
  above: pillar   a column pouring down -> two tubes of the element streaming downward and turning (an outer soft one, a hot inner
                                          one), motes falling inside, a turning ring of it on the ground, a glow at the foot
  burst: nova     a ring tearing outward -> a band of the element standing round you, grown outward along the ground; streaks
                                          racing out flat; the flare at its heart

    python3 tools/movefx.py   ->  assets/fx/Meshes/CurseOfAlduin/mv/mv_<part>_<element>.nif, Textures/CurseOfAlduin/mv/*.dds,
                                  build/movefx/models.json (every shape, for tools/movefx_check.py)
The ground at z 0, up +Z; each model at scale 1 is its full size (src/ClassMoves.inl grows it there)."""
import io, json, math, pathlib, random, struct, subprocess
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

ROOT = pathlib.Path(__file__).resolve().parent.parent
MESH = ROOT / 'assets' / 'fx' / 'Meshes' / 'CurseOfAlduin' / 'mv'
TEX = ROOT / 'assets' / 'fx' / 'Textures' / 'CurseOfAlduin' / 'mv'
WORK = ROOT / 'build' / 'movefx'
TP = 'CurseOfAlduin\\mv\\'
FXWRITE = pathlib.Path('/home/claude/tools/fxwrite')

# the preview's palettes (vfx.js ELEM: deep, main, hot core)
ELEM = {
    'fire': ('#3a0700', '#ff4d0a', '#fff1b8'),
    'frost': ('#06213a', '#7cc8ff', '#ffffff'),
    'shock': ('#120a40', '#7b6cff', '#f4f2ff'),
    'holy': ('#4a2c00', '#ffc23a', '#ffffff'),
    'arcane': ('#070c3a', '#4f86ff', '#e8f0ff'),
    'shadowfire': ('#050008', '#7a1cff', '#efc8ff'),
    'spirit': ('#0a1828', '#9fd2ff', '#ffffff'),
    'acid': ('#0a2000', '#62f01e', '#eeffc4'),   # (Dec 5: the Alchemist's acid flask's burst)
}


def hexc(h):
    h = h.lstrip('#'); return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)])


def ramp(el, x):
    """the preview's ramp(): deep -> main -> hot, by heat 0..1"""
    c0, c1, c2 = (hexc(h) for h in ELEM[el])
    x = np.clip(x, 0, 1)[..., None]
    lo = c0 + (c1 - c0) * np.clip(x * 2, 0, 1)
    hi = c1 + (c2 - c1) * np.clip(x * 2 - 1, 0, 1)
    return np.where(x < .5, lo, hi)


def save_dds(rgb, name):
    """uncompressed, every mip level (block compression smears small bright detail into squares - the cloak's lesson)"""
    TEX.mkdir(parents=True, exist_ok=True); WORK.mkdir(parents=True, exist_ok=True)
    im = Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8), 'RGB').convert('RGBA')
    im.save(WORK / (name + '.png'))
    levels, cur = [], im
    while True:
        levels.append(cur)
        if min(cur.size) <= 4: break
        cur = cur.resize((max(4, cur.size[0] // 2), max(4, cur.size[1] // 2)), Image.BOX)
    payload = b''
    for lv in levels:
        b = io.BytesIO(); lv.save(b, format='DDS'); payload += b.getvalue()[128:]
    b = io.BytesIO(); im.save(b, format='DDS'); hdr = bytearray(b.getvalue()[:128])
    struct.pack_into('<I', hdr, 8, struct.unpack_from('<I', hdr, 8)[0] | 0x20000)
    struct.pack_into('<I', hdr, 28, len(levels))
    struct.pack_into('<I', hdr, 108, struct.unpack_from('<I', hdr, 108)[0] | 0x8 | 0x400000)
    (TEX / (name + '.dds')).write_bytes(bytes(hdr) + payload)
    return TP + name + '.dds'


def tile_noise(h, w, seed, scales=((6, .5), (3, .3), (1.5, .2))):
    """noise that wraps both ways (filtered on a torus), 0..1"""
    rng = np.random.default_rng(seed)
    n = np.zeros((h, w))
    for s, a in scales:
        f = gaussian_filter(rng.standard_normal((h, w)), s * w / 64, mode='wrap')
        n += a * f / (f.std() + 1e-9)
    n = (n - n.min()) / (n.max() - n.min())
    return n


def textures(el):
    t = {}
    # the flare: a white-hot heart in the main colour, a soft fall to nothing
    N = 128
    yy, xx = np.mgrid[0:N, 0:N] / (N - 1) * 2 - 1
    r = np.sqrt(xx ** 2 + yy ** 2)
    heat = np.exp(-(r / .22) ** 2) * 1.0 + np.exp(-(r / .55) ** 2) * .45
    glow = np.exp(-(r / .45) ** 2) * .9 + np.exp(-(r / .9) ** 2) * .25
    img = ramp(el, np.clip(heat, 0, 1)) * glow[..., None] * 1.25
    img *= np.clip((1 - r) / .15, 0, 1)[..., None]    # (nothing at its square's edge)
    t['flare'] = save_dds(img, f'mvx_flare_{el}')
    # the churn: the element's own turbulence, its heat by noise, streaked a little along v (it pours / rises)
    n = tile_noise(256, 256, 11)
    n2 = tile_noise(256, 256, 23, ((10, .6), (4, .4)))
    heat = np.clip((n * .75 + n2 * .45 - .32) * 1.55, 0, 1)
    img = ramp(el, heat) * (heat ** 1.15)[..., None] * 1.15
    t['churn'] = save_dds(img, f'mvx_churn_{el}')
    # a streak: bright head (u 1), long fading tail (u 0), thin
    W, H = 128, 32
    u = np.linspace(0, 1, W)[None, :]; v = np.linspace(-1, 1, H)[:, None]
    body = (u ** 2.2) * np.exp(-(v / (.18 + .22 * u)) ** 2)
    head = np.exp(-(((u - .93) / .06) ** 2) - (v / .3) ** 2)
    k = np.clip(body * .9 + head, 0, 1.2)
    img = ramp(el, np.clip(.45 + .6 * k, 0, 1)) * np.clip(k, 0, 1)[..., None] * 1.2
    img *= np.clip(u / .05, 0, 1)[..., None] * np.clip((1 - u) / .02, 0, 1)[..., None]
    t['streak'] = save_dds(img, f'mvx_streak_{el}')
    # motes: a sparse field of small hot dots (wraps both ways), for what falls inside the pillar
    W, H = 128, 512
    rnd = random.Random(7)
    img = np.zeros((H, W, 3))
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    for _ in range(26):
        cx, cy, rr = rnd.uniform(0, W), rnd.uniform(0, H), rnd.uniform(1.6, 2.8)
        for ox in (-W, 0, W):
            for oy in (-H, 0, H):
                d2 = (xx - cx - ox) ** 2 + ((yy - cy - oy) / 2.2) ** 2    # (drawn long: they fall)
                k = np.exp(-d2 / (2 * (rr * .5) ** 2)) + .3 * np.exp(-d2 / (2 * (rr * 1.6) ** 2))
                img += k[..., None] * ramp(el, np.full((1, 1), .85))[0, 0]
    t['motes'] = save_dds(np.clip(img, 0, 1), f'mvx_motes_{el}')
    # a mote's colour: the element's main, warmed toward its heart (frost's snow and holy's motes paler)
    t['dot'] = save_dds(np.ones((8, 8, 1)) * ramp(el, np.full((1, 1), .6 if el in ('frost', 'holy', 'spirit') else .5))[0, 0], f'mvx_dot_{el}')
    # ice (frost's shards): pale, glinting along its length
    if el == 'frost':
        n = tile_noise(64, 64, 5, ((2, .6), (1, .4)))
        img = ramp(el, .55 + .45 * n) * (.55 + .45 * n)[..., None]
        t['ice'] = save_dds(img, f'mvx_ice_{el}')
    return t


# ---------------------------------------------------------------- geometry helpers: each returns (verts, tris), verts (x,y,z,u,v,a,nx,ny,nz)
def icosphere(R, sub=2, u_tiles=2.0):
    t = (1 + 5 ** .5) / 2
    vs = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
    vs = [np.array(v) / np.linalg.norm(v) for v in vs]
    fs = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    for _ in range(sub):
        cache, nf = {}, []
        def mid(a, b):
            k = (min(a, b), max(a, b))
            if k not in cache:
                m = vs[a] + vs[b]; vs.append(m / np.linalg.norm(m)); cache[k] = len(vs) - 1
            return cache[k]
        for a, b, c in fs:
            ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
            nf += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
        fs = nf
    verts = []
    for v in vs:
        u = (math.atan2(v[1], v[0]) / (2 * math.pi) + .5) * u_tiles
        w = math.acos(max(-1, min(1, v[2]))) / math.pi
        verts.append((v[0] * R, v[1] * R, v[2] * R, u, w, 1.0, v[0], v[1], v[2]))
    return verts, fs


def tube(r0, r1, z0, z1, seg, rings, u_tiles, v_len, alpha):
    """an open tube from radius r0 at z0 to r1 at z1, its texture wrapped u_tiles times round and repeating every v_len units up;
    alpha(k) its brightness by height (k 0 at the foot, 1 at the top)"""
    verts, tris = [], []
    for j in range(rings + 1):
        k = j / rings; z = z0 + (z1 - z0) * k; r = r0 + (r1 - r0) * k
        for i in range(seg + 1):
            a = i / seg * 2 * math.pi
            verts.append((math.cos(a) * r, math.sin(a) * r, z, i / seg * u_tiles, (z - z0) / v_len, alpha(k), math.cos(a), math.sin(a), 0))
    for j in range(rings):
        for i in range(seg):
            a, b = j * (seg + 1) + i, j * (seg + 1) + i + 1
            c, d = a + seg + 1, b + seg + 1
            tris += [(a, b, d), (a, d, c)]
    return verts, tris


def annulus(r0, r1, z, seg, rings, u_tiles, alpha, v_tiles=1.0):
    """a flat ring, its texture laid round it (u: the angle, so a u-scroll turns it) and across it (v); alpha(k) by k 0 inner .. 1 outer"""
    verts, tris = [], []
    for j in range(rings + 1):
        k = j / rings; r = r0 + (r1 - r0) * k
        for i in range(seg + 1):
            a = i / seg * 2 * math.pi
            verts.append((math.cos(a) * r, math.sin(a) * r, z, i / seg * u_tiles, k * v_tiles, alpha(k), 0, 0, 1))
    for j in range(rings):
        for i in range(seg):
            a, b = j * (seg + 1) + i, j * (seg + 1) + i + 1
            c, d = a + seg + 1, b + seg + 1
            tris += [(a, b, d), (a, d, c)]
    return verts, tris


def wall(r, z0, z1, seg, rings, u_tiles, alpha, lean=0.0):
    """a short standing band round the middle (the nova's ring of the element), leaning outward by `lean` at its top"""
    return tube(r, r + lean, z0, z1, seg, rings, u_tiles, max(1.0, (z1 - z0)), alpha)


def quad_billboard(size):
    h = size / 2
    return [(-h, h, 0, 0, 0, 1.0, 0, 0, 1), (h, h, 0, 1, 0, 1.0, 0, 0, 1), (h, -h, 0, 1, 1, 1.0, 0, 0, 1), (-h, -h, 0, 0, 1, 1.0, 0, 0, 1)], [(0, 1, 2), (0, 2, 3)]


def streaks(n, r0, r1, width, seed, up=0.25, flat=False, z=0.0, short=0.0):
    """n streaks thrown out from the middle in 3D (each two crossed strips, so it's seen edge-on from nowhere), head outward"""
    rnd = random.Random(seed)
    verts, tris = [], []
    for i in range(n):
        if flat:
            a = (i + rnd.random() * .7) / n * 2 * math.pi
            d = np.array([math.cos(a), math.sin(a), rnd.uniform(.02, .12)])
        else:
            while True:
                d = np.array([rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1) + up])
                if np.linalg.norm(d) > .3: break
        d = d / np.linalg.norm(d)
        a0, a1 = r0 * rnd.uniform(.7, 1.2), r1 * rnd.uniform(.6, 1.15)
        if short: a1 = rnd.uniform(r0, r1); a0 = a1 * (1 - short)   # (a short tail at its own distance out)
        p0, p1 = d * a0 + np.array([0, 0, z]), d * a1 + np.array([0, 0, z])
        ref = np.array([0, 0, 1]) if abs(d[2]) < .9 else np.array([1, 0, 0])
        s1 = np.cross(d, ref); s1 /= np.linalg.norm(s1)
        s2 = np.cross(d, s1); s2 /= np.linalg.norm(s2)
        w = width * rnd.uniform(.7, 1.3)
        for s in ((s1,) if flat else (s1, s2)):
            if flat: s = np.array([-d[1], d[0], 0.0]); s /= np.linalg.norm(s)
            b = len(verts)
            for p, u in ((p0, 0.0), (p1, 1.0)):
                for sg, v in ((-1, 0.0), (1, 1.0)):
                    q = p + s * (w / 2) * sg
                    verts.append((q[0], q[1], q[2], u, v, 1.0, 0, 0, 1))
            tris += [(b, b + 2, b + 3), (b, b + 3, b + 1)]
    return verts, tris


def motes(n, r0, r1, rad, seed, up=0.25):
    """n tiny balls scattered out from the middle in 3D (their texture a soft dot round each one's own middle)"""
    rnd = random.Random(seed)
    base_v, base_f = icosphere(1.0, 1, 1.0)
    verts, tris = [], []
    for i in range(n):
        while True:
            d = np.array([rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1) + up])
            if np.linalg.norm(d) > .3: break
        d = d / np.linalg.norm(d); c = d * rnd.uniform(r0, r1); r = rad * rnd.uniform(.6, 1.4)
        b = len(verts)
        for x, y, z, u, w, a, nx, ny, nz in base_v:
            verts.append((c[0] + x * r, c[1] + y * r, c[2] + z * r, .5, .5, 1.0, nx, ny, nz))   # (all of it the flare's heart: the falloff rounds it)
        tris += [(b + p, b + q, b + s) for p, q, s in base_f]
    return verts, tris


def shards(n, r0, r1, size, seed, sides=5):
    """n long ice shards flung out, each a thin double pyramid pointing the way it flies"""
    rnd = random.Random(seed)
    verts, tris = [], []
    for i in range(n):
        a = (i + rnd.random() * .6) / n * 2 * math.pi
        d = np.array([math.cos(a), math.sin(a), rnd.uniform(.1, .9)]); d /= np.linalg.norm(d)
        c = d * rnd.uniform(r0, r1); L = size * rnd.uniform(2.2, 3.4); w = size * rnd.uniform(.35, .55)
        ref = np.array([0, 0, 1]) if abs(d[2]) < .9 else np.array([1, 0, 0])
        s1 = np.cross(d, ref); s1 /= np.linalg.norm(s1); s2 = np.cross(d, s1)
        b = len(verts)
        tip, tail = c + d * L, c - d * L * .35
        verts.append((*tip, .5, 0.0, 1.0, *d)); verts.append((*tail, .5, 1.0, 1.0, *(-d)))
        for k in range(sides):
            an = k / sides * 2 * math.pi
            nrm = s1 * math.cos(an) + s2 * math.sin(an); q = c + nrm * w
            verts.append((*q, k / sides, .5, 1.0, *nrm))
        for k in range(sides):
            p, q = b + 2 + k, b + 2 + (k + 1) % sides
            tris += [(b, p, q), (b + 1, q, p)]
    return verts, tris


# ---------------------------------------------------------------- the models
def shape(rows, models, mname, name, tex, verts, tris, scale, extra='', normals=False, meta=None):
    rows.append(f'shape {name} tex={tex} color=1,1,1,1 scale={scale} blend=add {extra}'.rstrip())
    for v in verts:
        rows.append(f'v {v[0]:.2f} {v[1]:.2f} {v[2]:.2f} {v[3]:.4f} {v[4]:.4f} 1 1 1 {v[5]:.3f}')
        if normals: rows.append(f'n {v[6]:.3f} {v[7]:.3f} {v[8]:.3f}')
    rows += [f't {a} {b} {c}' for a, b, c in tris]
    models.setdefault(mname, []).append(dict(name=name, tex=tex.split('\\')[-1].replace('.dds', '.png'), scale=scale, extra=extra,
                                             v=[[round(x, 3) for x in v[:6]] for v in verts], t=tris, **(meta or {})))


def write(rows, mname):
    MESH.mkdir(parents=True, exist_ok=True); WORK.mkdir(parents=True, exist_ok=True)
    out = MESH / f'{mname}.nif'
    jf = WORK / f'{mname}.job'
    jf.write_text(f'out {out}\n' + '\n'.join(rows) + '\n')
    r = subprocess.run([str(FXWRITE), str(jf)], capture_output=True, text=True)
    if r.returncode: raise SystemExit(f'{mname}: fxwrite failed {r.stderr[-400:]}')


def build(el, models):
    t = textures(el)
    # ---- impact core: the flare (it faces you) in a churning ball of the element, soft at its rim, a wide soft glow round it (the
    # preview's bloom); ~85 units round at full size
    rows = []
    v, f = quad_billboard(560); shape(rows, models, f'mv_core_{el}', 'glow', t['flare'], v, f, 0.55, 'billboard=1')
    v, f = quad_billboard(260); shape(rows, models, f'mv_core_{el}', 'flare', t['flare'], v, f, 2.6, 'billboard=1')
    v, f = icosphere(80, 2, 2.0); shape(rows, models, f'mv_core_{el}', 'ball', t['churn'], v, f, 1.9, 'falloff=1 uscroll=1.1 vscroll=-1.7', True)
    v, f = icosphere(52, 2, 1.0); shape(rows, models, f'mv_core_{el}', 'heart', t['churn'], v, f, 3.0, 'falloff=1 uscroll=-0.7', True)
    write(rows, f'mv_core_{el}')
    # ---- its sparks, thrown out in 3D and grown outward by the game (so they fly): small round motes of it (each a tiny ball - round
    # from every side), with a short tail behind each for fire's embers and shock's sparks; frost's ice shards among them
    rows = []
    v, f = motes(70, 8, 72, 1.1, 31, up=.3); shape(rows, models, f'mv_sparks_{el}', 'motes', t['dot'], v, f, 1.7, 'falloff=1', True)
    if el in ('fire', 'shock', 'shadowfire'):
        v, f = streaks(30, 10, 70, 1.3, 31, up=.3, short=.22); shape(rows, models, f'mv_sparks_{el}', 'tails', t['streak'], v, f, 2.2)
    if el == 'frost':
        v, f = shards(8, 14, 40, 3.5, 13, 5); shape(rows, models, f'mv_sparks_{el}', 'shards', t['ice'], v, f, 1.4, 'falloff=1', True)
    write(rows, f'mv_sparks_{el}')
    # ---- what lingers: a dimmer, larger ball of it, slowly turning
    rows = []
    v, f = icosphere(90, 2, 2.0); shape(rows, models, f'mv_puff_{el}', 'puff', t['churn'], v, f, 0.7 if el == 'fire' else 1.25, 'falloff=1 uscroll=2.6 vscroll=-3.5', True)
    write(rows, f'mv_puff_{el}')
    # ---- the pillar: a column of it pouring down onto the spot and turning (the preview's 380 x 2 workshop units: ~1500 here)
    rows = []
    H = 1500.0
    fall = lambda k: min(1.0, k / .05) * (1.0 if k < .55 else max(0.0, 1 - (k - .55) / .45)) ** 1.3
    v, f = tube(92, 132, 0, H, 28, 16, 3.0, 420, fall); shape(rows, models, f'mv_pillar_{el}', 'outer', t['churn'], v, f, 1.9, 'falloff=1 vscroll=-0.95 uscroll=2.4', True)
    v, f = tube(40, 52, 0, H, 20, 16, 2.0, 300, fall); shape(rows, models, f'mv_pillar_{el}', 'inner', t['churn'], v, f, 3.0, 'falloff=1 vscroll=-0.55 uscroll=-1.6', True)
    v, f = tube(70, 96, 0, H * .7, 20, 10, 4.0, 520, lambda k: min(1.0, k / .04) * max(0.0, 1 - k) ** .8)
    shape(rows, models, f'mv_pillar_{el}', 'motes', t['motes'], v, f, 2.0, 'vscroll=-0.6 uscroll=3.5')
    ringa = lambda k: math.sin(math.pi * k) ** 1.6
    v, f = annulus(30, 220, 4, 48, 8, 4.0, ringa, 1.0); shape(rows, models, f'mv_pillar_{el}', 'ring', t['churn'], v, f, 0.9, 'uscroll=3.2')   # (Dec 4, in the game: the ring read as a sheet of streaks over the ground - smaller, softer)
    v, f = quad_billboard(320)
    v = [(x, y, z, u, w, a, nx, ny, nz) for x, y, z, u, w, a, nx, ny, nz in v]
    shape(rows, models, f'mv_pillar_{el}', 'foot', t['flare'], v, f, 1.6, 'billboard=1 at=0,0,70', meta=dict(at=[0, 0, 70]))
    write(rows, f'mv_pillar_{el}')
    # ---- the nova: a band of it standing round you, grown outward along the ground (at scale 1, 100 across the middle)
    rows = []
    banda = lambda k: math.sin(math.pi * min(1, k)) ** 1.2 * (1 - .6 * k)
    v, f = wall(100, 0, 44, 48, 4, 5.0, lambda k: (1 - k) ** 1.4 * min(1, k / .1 + .4), lean=10); shape(rows, models, f'mv_nova_{el}', 'band', t['churn'], v, f, 3.2, 'falloff=1 uscroll=1.4', True)
    v, f = annulus(70, 135, 2, 48, 4, 5.0, banda); shape(rows, models, f'mv_nova_{el}', 'floor', t['churn'], v, f, 2.6, 'uscroll=-2.0')
    v, f = streaks(30, 60, 150, 9, 17, flat=True, z=8); shape(rows, models, f'mv_nova_{el}', 'rays', t['streak'], v, f, 2.8)
    write(rows, f'mv_nova_{el}')


def main():
    models = {}
    import sys
    only = sys.argv[1:]   # (one or more elements alone: the rest left as they are)
    for el in ELEM:
        if not only or el in only: build(el, models)
    (WORK / 'models.json').write_text(json.dumps(models))
    print('written:', ', '.join(sorted(models)))


if __name__ == '__main__':
    main()
