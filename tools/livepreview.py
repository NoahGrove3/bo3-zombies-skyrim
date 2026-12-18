"""(Noah, Dec 15, 19:06: "Some of the reference images contain magical looks or effects those should be the visual effects for the
weapon instead of painted on the models like the Catylist wand liquid should be animated inside of the glass orb") the board's clip of a
weapon's living light, beside his picture: the model from the front (its new diffuse - the grooves dark), and over it, frame by frame,
the very layers tools/outlineweapon.py live_layers lays in the game - the cracks, runes and eyes breathing on their own beat, light
flowing through them in Skyrim's own fire scroll or frost-cloud tile, and for the Catalyst Wand the brews swirling inside the glass
(Skyrim's swirl tile, in each brew's colour in turn as the game shows it) with the casting sparks round it while it pours.
The game's particles off the weapon are not drawn here (their own clips: tools/emitpreview.py).

    python3 tools/livepreview.py <key> <out.mp4> [secs]"""
import math, pathlib, subprocess, sys, tempfile
import numpy as np
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import turntable as tt

TMP = pathlib.Path(tempfile.gettempdir())
WORK = ROOT / 'build' / 'priests'
VAN = ROOT / 'build' / 'vanilla' / 'textures' / 'effects'
# key: (name in game, glow kind, colour, his picture)
KEYS = {
    'bane': ('bane', 'ember', (1.0, 0.35, 0.08), 'references/bane/bane_eleven.png'),
    'carianwand': ('wand', 'violet', (0.45, 0.65, 1.0), 'references/eleven/01.png'),
    'catalystwand': ('catalystwand', 'catalyst', (1, 1, 1), 'references/eleven/02.png'),
    'wanderstarwand': ('wanderstar', 'gold', (1.0, 0.85, 0.5), 'references/eleven/03.png'),
    'pistonlance': ('pistonlance', 'cyan', (0.35, 0.95, 1.0), 'references/eleven/21.png'),
    'whisperedge': ('whisperedge', 'violet', (0.62, 0.3, 1.0), 'references/eleven/25.png'),
    'fallenstar': ('fallenstar', 'violet', (0.55, 0.6, 1.0), 'references/eleven/31.png'),
    'fetish': ('fetish', 'violet', (0.62, 0.3, 1.0), 'references/eleven/36.png'),
    'javelin': ('wyrmspine', 'cyan', (0.35, 0.95, 1.0), 'build/javelin/up.png'),
    'necroscythe': ('staff', 'violet', (0.62, 0.3, 1.0), 'references/necroscythe/necro_eleven.png'),
    'bonegreatblade': ('soulcaller', 'violet', (0.62, 0.3, 1.0), 'references/bonegreatblade/greatblade_eleven.png'),
}
GLOBE = [(0.35, 1.0, 0.25), (1.0, 0.42, 0.08), (0.45, 0.8, 1.0), (0.55, 0.65, 1.0), (0.6, 0.28, 1.0), (1.0, 0.12, 0.12)]


def png(n):
    return np.asarray(Image.open(WORK / f'{n}.png').convert('RGB'), np.float32) / 255


def vtex(n):
    return np.asarray(Image.open(VAN / f'{n}.dds').convert('RGBA'), np.float32) / 255


def raster(parts, size, box):
    """per pixel: which part, its UV, its light (tools/turntable.py's own placing and shading, front on)"""
    x0, y0, x1, y1 = box; k = (size - 40) / max(x1 - x0, y1 - y0)
    ox = (size - (x1 - x0) * k) / 2; oy = (size - (y1 - y0) * k) / 2
    pid = -np.ones((size, size), np.int8); UVo = np.zeros((size, size, 2), np.float32); sh = np.zeros((size, size), np.float32)
    zb = np.full((size, size), -1e9, np.float32)
    Ld = np.array([0.35, 0.55, 0.75]); Ld /= np.linalg.norm(Ld)
    for pi, p in enumerate(parts):
        P, Nn = p['V'], p['N']
        X = (P[:, 0] - x0) * k + ox; Y = size - ((P[:, 1] - y0) * k + oy); Z = P[:, 2]
        for a, b, cc in p['F']:
            xs = X[[a, b, cc]]; ys = Y[[a, b, cc]]
            xa, xb = int(max(0, np.floor(xs.min()))), int(min(size - 1, np.ceil(xs.max())))
            ya, yb = int(max(0, np.floor(ys.min()))), int(min(size - 1, np.ceil(ys.max())))
            if xb < xa or yb < ya: continue
            d = (ys[1] - ys[2]) * (xs[0] - xs[2]) + (xs[2] - xs[1]) * (ys[0] - ys[2])
            if abs(d) < 1e-9: continue
            gx, gy = np.meshgrid(np.arange(xa, xb + 1) + 0.5, np.arange(ya, yb + 1) + 0.5)
            w0 = ((ys[1] - ys[2]) * (gx - xs[2]) + (xs[2] - xs[1]) * (gy - ys[2])) / d
            w1 = ((ys[2] - ys[0]) * (gx - xs[2]) + (xs[0] - xs[2]) * (gy - ys[2])) / d
            w2 = 1 - w0 - w1
            z = w0 * Z[a] + w1 * Z[b] + w2 * Z[cc]
            m = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4) & (z > zb[ya:yb + 1, xa:xb + 1])
            if not m.any(): continue
            n = w0[..., None] * Nn[a] + w1[..., None] * Nn[b] + w2[..., None] * Nn[cc]
            n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-6)
            n = np.where(n[..., 2:3] < 0, -n, n)
            uv = w0[..., None] * p['UV'][a] + w1[..., None] * p['UV'][b] + w2[..., None] * p['UV'][cc]
            s = 0.28 + 0.85 * np.clip(n @ Ld, 0, 1)
            sl = (slice(ya, yb + 1), slice(xa, xb + 1))
            pid[sl][m] = pi; UVo[sl][m] = uv[m]; sh[sl][m] = s[m]; zb[sl][m] = z[m]
    return pid, UVo, sh


def look(img, uv, wrap=False):
    h, w = img.shape[:2]
    u, v = uv[..., 0], uv[..., 1]
    if wrap: u, v = u % 1, v % 1
    return img[np.clip((v * h).astype(int), 0, h - 1), np.clip((u * w).astype(int), 0, w - 1)]


def load_obj(path):
    """the game's own model as exported (tools/priestweapons.py finish: its .obj, Y up): the body (m0/m2/m3/m5), the turned grip (m4) and
    the glass (m6) as three parts, in the preview's frame (x, up, toward you)"""
    groups, cur = {}, None; Vs, Ns, Ts = [], [], []
    for ln in open(path):
        if ln.startswith('v '): Vs.append([float(q) for q in ln.split()[1:4]])
        elif ln.startswith('vn '): Ns.append([float(q) for q in ln.split()[1:4]])
        elif ln.startswith('vt '): Ts.append([float(q) for q in ln.split()[1:3]])
        elif ln.startswith('usemtl '): cur = ln.split()[1]
        elif ln.startswith('f '):
            groups.setdefault(cur, []).append([int(q.split('/')[0]) - 1 for q in ln.split()[1:4]])
    V = np.array(Vs, np.float32); N = np.array(Ns, np.float32); T = np.array(Ts, np.float32)
    V[:, 2] *= -1; N[:, 2] *= -1; T[:, 1] = 1 - T[:, 1]
    parts = []
    for mats in (('m0', 'm2', 'm3', 'm5'), ('m4',), ('m6',), ('m7',)):
        F = np.array(sum((groups.get(m, []) for m in mats), []), np.int64).reshape(-1, 3)
        parts.append(dict(V=V, N=N, UV=T, F=F))
    return parts


def ext_overlay(key, box, size, k, pid):
    """the effects round the weapon (tools/outlineweapon.py exterior, and the rarity aura): a per-frame light layer, the parts behind the
    model hidden by it"""
    import json, cv2 as _cv
    strips = []
    for f_ in sorted(TMP.glob(f'{key}_*exterior.json')):
        if f_.name.startswith(f'{key}_') and f_.name.endswith('exterior.json') and (f_.name == f'{key}_exterior.json' or f_.name.count('_') == key.count('_') + 2):
            strips += json.loads(f_.read_text())
    if not strips: return None
    if True:
        texs = {'tongues': np.asarray(Image.open(WORK / 'ext_tongues.dds.png').convert('RGBA'), np.float32) / 255,
                'wisps': np.asarray(Image.open(WORK / 'ext_wisps.dds.png').convert('RGBA'), np.float32) / 255,
                'rings': np.asarray(Image.open(WORK / 'ext_rings.dds.png').convert('RGBA'), np.float32) / 255,
                'sparks': np.asarray(Image.open(WORK / 'ext_sparks.dds.png').convert('RGBA'), np.float32) / 255,
                'strand': np.asarray(Image.open(WORK / 'ext_strand.dds.png').convert('RGBA'), np.float32) / 255,
                'dust': np.asarray(Image.open(WORK / 'ext_dust.dds.png').convert('RGBA'), np.float32) / 255,
                'stars': np.asarray(Image.open(WORK / 'ext_stars.dds.png').convert('RGBA'), np.float32) / 255,
                'smoke': np.asarray(Image.open(WORK / 'ext_smoke.dds.png').convert('RGBA'), np.float32) / 255,
                'smokegap': np.asarray(Image.open(WORK / 'ext_smokegap.dds.png').convert('RGBA'), np.float32) / 255,
                'bolt': np.asarray(Image.open(WORK / 'ext_bolt.dds.png').convert('RGBA'), np.float32) / 255}
        for nm_ in ('acidgap', 'glintgap', 'steamgap', 'watergap', 'veingap', 'tollgap', 'incense', 'ashgap', 'chaingap', 'mistgap', 'galegap', 'snowgap', 'gritgap', 'venomgap', 'tearsgap', 'runegap', 'dreamgap', 'arcanegap', 'spellgap', 'frostmote', 'embermote', 'mistmote', 'edgefire', 'frostgap', 'windgap', 'soulgap', 'emberwisp', 'rimegap', 'shadowgap', 'arcgap', 'dreamgap', 'grit', 'venomgap'):
            if (WORK / f'ext_{nm_}.dds.png').exists(): texs[nm_] = np.asarray(Image.open(WORK / f'ext_{nm_}.dds.png').convert('RGBA'), np.float32) / 255
        grd = vtex('gradients/gradfirestream02')
        ox_ = (size - (box[2] - box[0]) * k) / 2; oy_ = (size - (box[3] - box[1]) * k) / 2
        prep = []
        for st in strips:
            P, UVs, As = np.array(st['P'], np.float32), np.array(st['UV'], np.float32), np.array(st['A'], np.float32)
            nv, nu = As.shape; fy, fx = max(8, 1600 // nv), max(10, 240 // nu)
            up = lambda a: _cv.resize(a, (nu * fx, nv * fy), interpolation=_cv.INTER_LINEAR)
            Pd = np.stack([up(P[..., c]) for c in range(3)], -1).reshape(-1, 3)
            Ud = np.stack([up(UVs[..., c]) for c in range(2)], -1).reshape(-1, 2); Ad = up(As).ravel()
            px = ((Pd[:, 0] - box[0]) * k + ox_).astype(int); py = (size - ((Pd[:, 2] - box[1]) * k + oy_)).astype(int)
            ok = (px >= 1) & (px < size - 1) & (py >= 1) & (py < size - 1) & (Ad > 0.01)
            cyv = float(np.median(Pd[:, 1]))
            beh = np.zeros(len(Pd), bool); beh[ok] = (Pd[ok, 1] < cyv - 1e-3) & (pid[py[ok], px[ok]] >= 0)
            ok &= ~beh
            prep.append((st, px[ok], py[ok], Ud[ok], Ad[ok]))
        dens = np.zeros((size, size), np.float32)
        for _, px, py, _, _ in prep: np.add.at(dens, (py, px), 1.0)
        dens = _cv.GaussianBlur(dens, (0, 0), 0.6) + 1e-3
        def spiral(t, prep=prep, dens=dens):
            acc = np.zeros((size, size, 3), np.float32)
            for st, px, py, Ud, Ad in prep:
                uv = Ud.copy(); uv[:, 0 if st['axis'] == 'u' else 1] += t / st['period']
                T = look(texs[st['tex']], uv, wrap=True)
                if st['palette']: c = look(grd, np.stack([np.clip(T[:, 0], 0, 0.99), np.full(len(T), 0.5)], -1))[:, :3]
                else: c = T[:, :3] * np.array(st['colour'], np.float32)
                cf = 1.0
                if st.get('cast'):   # (shown while it casts: the clip casts from 1.5 s to 4 s, eased in 0.6 s and out 0.9 s)
                    cf = float(np.clip((t - 1.5) / 0.6, 0, 1) * np.clip((4.9 - t) / 0.9, 0, 1)); cf = cf * cf * (3 - 2 * cf)
                    if cf <= 0: continue
                c = c * (T[:, 3] * Ad * st['scale'] * cf)[:, None]
                for ch in range(3): np.add.at(acc[..., ch], (py, px), c[:, ch])
            acc = _cv.GaussianBlur(acc, (0, 0), 0.6)
            return acc / dens[..., None] * np.clip(dens[..., None] * 3, 0, 1)
    return spiral


def fx_overlay(key, box, size, k, pid):
    """(Dec 16: "The catalyst wand also didn't have any visual effects in that video") the model's own effect shapes as the game draws them
    (tools/modelconv/nifobj's JSON): each triangle filled with points carrying its UV, alpha and colour, its texture scrolled by its own
    controllers, its light by its pulse; additive, the parts behind the model hidden. The outside effects (_ext/_et/_rar/_cast) are drawn
    from their own JSON by ext_overlay, so they are left out here; a tier key (<key>_t<n>) shows only its tier's _et shapes"""
    import json, re, cv2 as _cv
    f_ = TMP / f'{key}_fx.json'
    if not f_.exists(): return None
    shapes = json.loads(f_.read_text())
    m_ = re.match(r'.*_t(\d)$', key); tier = int(m_.group(1)) if m_ else 3
    ox_ = (size - (box[2] - box[0]) * k) / 2; oy_ = (size - (box[3] - box[1]) * k) / 2
    def texfile(p):
        p = p.replace('\\', '/').lower()
        for c in (ROOT / 'build/vanilla/textures' / p, ROOT / 'assets/fx/Textures' / p):
            if c.exists(): return c
        for c in (ROOT / 'assets/fx/Textures').rglob(pathlib.Path(p).name):
            return c
        return None
    cache = {}
    def tex(p):
        if p not in cache:
            fp = texfile(p) if p else None
            cache[p] = (np.asarray(Image.open(fp).convert('RGBA'), np.float32) / 255) if fp else None
        return cache[p]
    rng = np.random.default_rng(7); prep = []
    for sh in shapes:
        nm = sh['name']
        if sh['hidden'] or any(w in nm for w in ('_ext', '_rar', 'cast', 'PSYS')): continue
        if re.search(r'_et\d', nm): continue   # (the tiered outside effects: drawn from their own JSON)
        P = np.array(sh['P'], np.float32); UV = np.array(sh['UV'], np.float32); A = np.array(sh['A'], np.float32); F = np.array(sh['F'], int)
        a_, b_, c_ = P[F[:, 0]], P[F[:, 1]], P[F[:, 2]]
        area = np.linalg.norm(np.cross(b_ - a_, c_ - a_), axis=1) * 0.5 * k * k
        n_ = np.minimum((area * 3).astype(int) + 1, 400)
        ti = np.repeat(np.arange(len(F)), n_)
        r1 = np.sqrt(rng.random(len(ti))); r2 = rng.random(len(ti))
        w0, w1, w2 = 1 - r1, r1 * (1 - r2), r1 * r2
        def bary(X): return X[F[ti, 0]] * w0[:, None] + X[F[ti, 1]] * w1[:, None] + X[F[ti, 2]] * w2[:, None]
        Pd = bary(P); Ud = bary(UV); Ad = bary(A[:, None])[:, 0]
        Cd = bary(np.array(sh['C'], np.float32)) if sh.get('vc') and 'C' in sh else np.ones((len(Pd), 3), np.float32)
        px = ((Pd[:, 0] - box[0]) * k + ox_).astype(int); py = (size - ((Pd[:, 1] - box[1]) * k + oy_)).astype(int)
        ok = (px >= 1) & (px < size - 1) & (py >= 1) & (py < size - 1) & (Ad > 0.01)
        cz = float(np.median(Pd[:, 2]))
        beh = np.zeros(len(Pd), bool); beh[ok] = (Pd[ok, 2] < cz - 0.3) & (pid[py[ok], px[ok]] >= 0)
        ok &= ~beh
        T = tex(sh['tex'])
        if T is None or not ok.any(): continue
        prep.append((sh, px[ok], py[ok], Ud[ok], Ad[ok], T, tex(sh['pal']) if sh['pal'] else None, Cd[ok]))
    if not prep: return None
    def draw(t):
        acc = np.zeros((size, size, 3), np.float32)
        for sh, px, py, Ud, Ad, T, pal, Cd in prep:
            uv = Ud + np.array([sh['us'], sh['vs']], np.float32) * t
            c = look(T, uv % 1.0, wrap=True)
            if pal is not None: rgb = look(pal, np.stack([np.clip(c[:, 0], 0, 0.99), np.full(len(c), 0.5)], -1))[:, :3]; al = c[:, 3] * c[:, 0]
            else: rgb = c[:, :3]; al = c[:, 3]
            pp, lo, hi = sh['pulse']
            lv = (lo + (hi - lo) * 0.5 * (1 - math.cos(2 * math.pi * t / pp))) if pp > 0 else sh['scale']
            col = np.array(sh['col'][:3], np.float32)
            v = rgb * col * Cd * (al * Ad * lv)[:, None] * 0.35
            for ch in range(3): np.add.at(acc[..., ch], (py, px), v[:, ch])
        return _cv.GaussianBlur(acc, (0, 0), 0.7)
    return draw


def main(key, out, secs=6.0, size=640, fps=30):
    import cv2
    name, glow, emit, ref = KEYS[key]
    parts = load_obj(WORK / f'{name}.obj')
    A = np.concatenate([p['V'][np.unique(p['F'])] for p in parts]); r = np.linalg.norm(A[:, [0, 2]], axis=1).max()
    box = (-r, A[:, 1].min(), r, A[:, 1].max())
    if key.endswith('wand'):   # (a wand's magic is at its head: the clip close on its top third)
        top = A[:, 1].max(); h = (top - A[:, 1].min()) * 0.36; box = (-h / 2, top - h, h / 2, top + h * 0.02)
    pid, UV, sh = raster(parts, size, box)
    k = (size - 40) / max(box[2] - box[0], box[3] - box[1])
    gy, gx = np.mgrid[0:size, 0:size].astype(np.float32)
    bg = np.array([0.13, 0.13, 0.14], np.float32)
    base = np.tile(bg, (size, size, 1))
    layers = []   # (mask, per-frame function giving added light)
    seed = sum(map(ord, key)); period = 1.8 + (seed % 9) * 0.15
    for pi, tag in ((0, ''), (1, '_grip'), (2, '_glass'), (3, '_star')):
        m = pid == pi
        if not m.any(): continue
        uvm = UV[m]
        if pi == 3:   # the cut star: its own gold, lit, breathing (tools/outlineweapon.py: m7 and its pulse shell)
            Sd = png(f'{name}_star_d.dds'); c3 = look(Sd, uvm)
            base[m] = np.clip(c3 * sh[m, None] * 1.45, 0, 1)
            def starl(t, c3=c3):
                pul = 0.1 + 0.45 * 0.5 * (1 - math.cos(2 * math.pi * t / 2.2))
                return c3 * (0.55 * 0.9 + pul) * 0.5
            layers.append((m, starl))
            continue
        if pi == 2:
            G = np.asarray(Image.open(WORK / f'{name}_glass_d.dds.png').convert('RGBA'), np.float32) / 255
            c4 = look(G, uvm); a = c4[:, 3:4]
            base[m] = c4[:, :3] * sh[m, None] * 1.45 * a + bg * (1 - a) + c4[:, :3] * (1 - a) * 0.15
            # the swirl spheres inside, seen through the glass: their own screen disc round the ball's middle
            cen_, R_ = np.load(TMP / 'catalystwand_ballgeo.npy')[:3], float(np.load(TMP / 'catalystwand_ballgeo.npy')[3])
            gm = (a[:, 0] < 0.6)
            xs, ys = gx[m][gm], gy[m][gm]
            cx, cy = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2; Rp = (xs.max() - xs.min()) / 2
            sw = vtex('swirltile'); sp = np.asarray(Image.open(ROOT / 'build/vanilla/textures/effects/fxglowysparksmoving.dds').convert('RGBA'), np.float32) / 255
            dx, dz = (gx - cx) / Rp, -(gy - cy) / Rp
            def ball_light(t, dx=dx, dz=dz, sw=sw, sp=sp):
                casting = (t % 2.0) > 1.2   # (all six brews at once: each sphere's sixths, as the game's vertex colours)
                acc = np.zeros((size, size, 3), np.float32)
                for rr, twist, us, vs, sc, a0, tex, turn in ((0.84, 1.0, 2.6, 4.0, 1.6, 0.9, sw, 0.0), (0.60, -1.4, -3.4, 5.5, 1.4, 0.8, sw, 0.5), (1.12, 2.0, 0.6, 1.1, 2.2, 0.95, sp, 0.0)):
                    if tex is sp and not casting: continue
                    q = dx * dx + dz * dz; ins = q < rr * rr
                    zz = np.clip(dz / rr, -1, 1); ph = np.arccos(zz)
                    y = np.sqrt(np.clip(rr * rr - q, 0, None))
                    for sgn in (1, -1):
                        th = np.arctan2(sgn * y, dx) % (2 * np.pi)
                        u = th / (2 * np.pi) * 2 + twist * ph / np.pi + t / us; v = ph / np.pi + t / vs
                        T = look(tex, np.stack([u, v], -1), wrap=True)
                        x6 = ((th / (2 * np.pi) + turn + 0.15 * ph / np.pi) % 1.0) * 6; i0 = x6.astype(int) % 6; w = x6 - np.floor(x6); w = w * w * (3 - 2 * w)
                        G6 = np.array(GLOBE); c = G6[i0] * (1 - w[..., None]) + G6[(i0 + 1) % 6] * w[..., None]
                        fall = np.clip(y / rr, 0, 1)   # (falloff=1: faint where it turns edge-on)
                        br = (1.6 if casting else 0.85) if tex is sw else (0.8 + 0.4 * math.sin(t * 7) ** 2)
                        acc += (T[..., :3] * T[..., 3:4] * c * sc * a0 * br * 0.5)[...] * (fall * ins)[..., None]
                return acc
            layers.append((None, ball_light))
            continue
        D = png(f'{name}{"_grip" if pi else ""}_d.dds')
        base[m] = np.clip(look(D, uvm) * sh[m, None] * 1.45, 0, 1)
        if glow == 'catalyst' or not (TMP / f'{key}{tag}_vio.npy').is_file() or not (WORK / f'{name}{tag}_live.dds.png').is_file(): continue
        vio = np.load(TMP / f'{key}{tag}_vio.npy').astype(np.float32)
        gsoft = look(cv2.GaussianBlur(vio, (0, 0), 6.0), uvm)
        lv = look(png(f'{name}{tag}_live.dds'), uvm)
        fu, fv = gx[m] / k * 0.09, (size - gy[m]) / k * 0.045
        alpha = (np.clip(gsoft * 1.6, 0, 1) * 0.85)[:, None]
        if glow == 'ember': ftex, grad = vtex('fxfirescrolltilegrey'), vtex('gradients/gradfirestream02')
        else: ftex, grad = vtex('fxfirescrolltilegrey'), None
        def light(t, lv=lv, fu=fu, fv=fv, alpha=alpha, ftex=ftex, grad=grad):
            pul = 0.35 + ((1.45 if grad is not None else 2.1) - 0.35) * 0.5 * (1 - math.cos(2 * math.pi * t / period))
            if grad is not None:
                T = look(ftex, np.stack([fu, fv + t / 1.6], -1), wrap=True)
                g_ = T[:, 0] * T[:, 3]
                fl = look(grad, np.stack([np.clip(g_, 0, 0.99), np.full(len(g_), 0.5)], -1))[:, :3] * g_[:, None] * 1.3
            else:
                T = look(ftex, np.stack([fu, fv + t / 1.6], -1), wrap=True)
                fl = T[:, :3] * T[:, 3:4] * np.array(emit) * 2.6
            return lv * pul * 1.2 + fl * alpha
        layers.append((m, light))
    spiral = ext_overlay(key, box, size, k, pid)
    left = Image.new('RGB', (size, size), (33, 33, 36))
    if (ROOT / ref).is_file():
        rp = Image.open(ROOT / ref).convert('RGB')
        if rp.width > rp.height * 1.4: rp = rp.rotate(-90, expand=True)   # (his wand pictures lie tip-left: stood tip-up as the model)
        rp.thumbnail((size, size)); left.paste(rp, ((size - rp.width) // 2, (size - rp.height) // 2))
    ff = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{size * 2}x{size}', '-r', str(fps), '-i', '-',
                           '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(out) + '.tmp.mp4'], stdin=subprocess.PIPE)
    for i in range(int(secs * fps)):
        t = i / fps
        fr = base.copy()
        for m, fn in layers:
            if m is None: fr += fn(t)
            else: fr[m] += fn(t)
        if spiral is not None: fr += spiral(t)
        im = Image.fromarray((np.clip(fr, 0, 1) ** (1 / 1.15) * 255).astype(np.uint8))
        both = Image.new('RGB', (size * 2, size)); both.paste(left, (0, 0)); both.paste(im, (size, 0))
        ff.stdin.write(both.tobytes())
    ff.stdin.close(); ff.wait()
    pathlib.Path(str(out) + '.tmp.mp4').rename(out)
    print(out)


def tex_of(rel):
    """a NIF's texture path to its file here: ours from assets, Skyrim's from build/vanilla; grey if neither"""
    rel = rel.replace('\\', '/').lower()
    if rel.startswith('textures/'): rel = rel[9:]
    for base in (ROOT / 'assets/fx/Textures', ROOT / 'build/vanilla/textures'):
        for cand in base.rglob('*.dds') if False else [base / rel]:
            if cand.is_file():
                try: return np.asarray(Image.open(cand).convert('RGB'), np.float32) / 255
                except Exception: pass
        lo = {q.as_posix().lower(): q for q in [base / rel]}
    hits = [q for q in (ROOT / 'assets/fx/Textures').rglob('*.dds') if q.as_posix().lower().endswith(rel)]
    if hits:
        try: return np.asarray(Image.open(hits[0]).convert('RGB'), np.float32) / 255
        except Exception: pass
    return np.full((4, 4, 3), 0.45, np.float32)


def main_nif(key, out, label='', secs=6.0, size=720, fps=30):
    """(Dec 15, 23:03) a finished NIF (tools/weaponlive.py: /tmp/<key>.obj, its textures) turned to face you, its effects round it"""
    groups, cur = {}, None; Vs, Ns, Ts = [], [], []
    for ln in open(TMP / f'{key}.obj'):
        if ln.startswith('v '): Vs.append([float(q) for q in ln.split()[1:4]])
        elif ln.startswith('vn '): Ns.append([float(q) for q in ln.split()[1:4]])
        elif ln.startswith('vt '): Ts.append([float(q) for q in ln.split()[1:3]])
        elif ln.startswith('usemtl '): cur = ln.split(' ', 1)[1].strip(); groups.setdefault(cur, [])
        elif ln.startswith('f '): groups[cur].append([int(q.split('/')[0]) - 1 for q in ln.split()[1:4]])
    groups = {k_: f_ for k_, f_ in groups.items() if not any(w in k_.lower() for w in ('_scb_', 'sheath', 'scabbard'))}   # (drawn, not sheathed)
    groups = {k_: f_ for k_, f_ in groups.items() if k_.lower().endswith('_d.dds')}   # (the solid model only: its effect shapes are drawn by the overlays)
    V = np.array(Vs, np.float32); N = np.array(Ns, np.float32); T = np.array(Ts, np.float32); T[:, 1] = 1 - T[:, 1]
    # (preview frame: x, up, toward you - the NIF's own x, y, z)
    parts, texs = [], []
    for tx, F in groups.items():
        parts.append(dict(V=V, N=N, UV=T, F=np.array(F, np.int64).reshape(-1, 3))); texs.append(tex_of(tx))
    A = V[np.unique(np.concatenate([p['F'].ravel() for p in parts]))]
    # the exterior may reach past the model: the frame holds both
    import json
    E = []
    for f_ in TMP.glob(f'{key}_*exterior.json'): E += [np.array(st['P']).reshape(-1, 3) for st in json.loads(f_.read_text())]
    Ex = np.concatenate(E) if E else np.zeros((0, 3))
    xs = np.r_[A[:, 0], Ex[:, 0]] if len(Ex) else A[:, 0]; ys = np.r_[A[:, 1], Ex[:, 2]] if len(Ex) else A[:, 1]
    r = max(abs(xs.min()), abs(xs.max()))
    box = (-r, ys.min(), r, ys.max())
    pid, UV, sh = raster(parts, size, box)
    k = (size - 40) / max(box[2] - box[0], box[3] - box[1])
    base = np.tile(np.array([0.13, 0.13, 0.14], np.float32), (size, size, 1))
    for pi, tx in enumerate(texs):
        m = pid == pi
        if m.any(): base[m] = np.clip(look(tx, UV[m] % 1.0) * sh[m, None] * 1.45, 0, 1)
    # (Dec 16, 02:46: the painted light on the model breathing slowly in its own colour - tools/modelconv/fxbreathe: the glow shell's
    # light (<name>_live.dds, else the glow map) eased from a low ember up to full and back over 5 s)
    glow = np.zeros_like(base); gk = 0
    for pi, nm_ in enumerate(groups):
        m = pid == pi
        if not m.any(): continue
        rel = nm_.replace('\\', '/').lower()
        for suf in ('_g.dds',):   # (the glow shells themselves are drawn by fx_overlay)
            cand = [q for q in (ROOT / 'assets/fx/Textures').rglob('*' + pathlib.Path(rel).name.replace('_d.dds', suf))] if rel.endswith('_d.dds') else []
            if cand:
                gt = np.asarray(Image.open(cand[0]).convert('RGB'), np.float32) / 255
                glow[m] = look(gt, UV[m] % 1.0) * (1.2 if suf == '_live.dds' else 2.0); gk += 1; break
    spiral = ext_overlay(key, box, size, k, pid)
    fxo = fx_overlay(key, box, size, k, pid)
    ff = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{size}x{size}', '-r', str(fps), '-i', '-',
                           '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(out) + '.tmp.mp4'], stdin=subprocess.PIPE)
    for i in range(int(secs * fps)):
        t = i / fps
        fr = base.copy()
        if gk: fr += glow * (0.1 + 0.9 * 0.5 * (1 - math.cos(2 * math.pi * t / 5.0)))
        if fxo is not None: fr += fxo(t)
        if spiral is not None: fr += spiral(t)
        ff.stdin.write((np.clip(fr, 0, 1) ** (1 / 1.15) * 255).astype(np.uint8).tobytes())
    ff.stdin.close(); ff.wait()
    pathlib.Path(str(out) + '.tmp.mp4').rename(out)
    print(out)


if __name__ == '__main__':
    if sys.argv[1] == '--nif': main_nif(sys.argv[2], sys.argv[3], secs=float(sys.argv[4]) if len(sys.argv) > 4 else 6.0); sys.exit()
    main(sys.argv[1], sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 6.0)
