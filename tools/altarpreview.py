"""(Dec 16) the Echo Altar's preview for Noah: the altar drawn as the game lights it - its diffuse, its normal map (DirectX), its
specular and its glow map breathing as tools/modelconv/fxbreathe makes it - before (the textures in git's last commit) and after
(tools/echoaltar4k.py's), and a close look at the heart stone with its runes pulsing.

    python3 tools/altarpreview.py <outdir>"""
import io, math, pathlib, subprocess, sys
import numpy as np
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
MESH = ROOT / 'assets' / 'fx' / 'Meshes' / 'CurseOfAlduin' / 'shrine'
TEXREL = 'assets/fx/Textures/CurseOfAlduin/shrine/'
NEW = ROOT / 'build' / 'echoaltar4k'
TOOLS = pathlib.Path('/home/claude/tools')
STONE_Z = 175.0


def tex_new(name):
    p = NEW / (name + '.png')
    if p.exists(): return np.asarray(Image.open(p).convert('RGBA'))
    return np.asarray(Image.open(ROOT / TEXREL / (name + '.dds')).convert('RGBA'))


def tex_old(name):
    b = subprocess.run(['git', '-C', str(ROOT), 'show', f'HEAD:{TEXREL}{name}.dds'], capture_output=True).stdout
    return np.asarray(Image.open(io.BytesIO(b)).convert('RGBA'))


def read_obj(p):
    V, T, groups, cur, mtl = [], [], [], None, ''
    for l in open(p):
        if l.startswith('v '): V.append(list(map(float, l.split()[1:4])))
        elif l.startswith('vt '): T.append(list(map(float, l.split()[1:3])))
        elif l.startswith('usemtl'): mtl = l.split()[1]
        elif l.startswith('f '):
            f = [tuple(int(x) - 1 for x in c.split('/')[:2]) for c in l.split()[1:]]
            for j in range(1, len(f) - 1): groups.append((mtl, f[0], f[j], f[j + 1]))
    return np.array(V, np.float32), np.array(T, np.float32), groups


class Cam:
    def __init__(self, eye, at, fov, W, H):
        self.e = np.array(eye, np.float32); f = np.array(at, np.float32) - self.e; f /= np.linalg.norm(f)
        r = np.cross(f, [0, 0, 1]); r /= np.linalg.norm(r); u = np.cross(r, f)
        self.R = np.stack([r, u, f]); self.W, self.H = W, H; self.k = (H / 2) / math.tan(math.radians(fov) / 2)

    def proj(self, P):
        q = (P - self.e) @ self.R.T
        return np.stack([self.W / 2 + q[:, 0] / q[:, 2] * self.k, self.H / 2 - q[:, 1] / q[:, 2] * self.k, q[:, 2]], 1)


def gbuffer(cam, meshes, texs):
    """per pixel: albedo, world normal, spec, glow (0..1), and which material"""
    W, H = cam.W, cam.H
    Z = np.full((H, W), np.inf, np.float32)
    alb = np.zeros((H, W, 3), np.float32); nrm = np.zeros((H, W, 3), np.float32); spec = np.zeros((H, W), np.float32)
    glow = np.zeros((H, W, 3), np.float32); mat = np.full((H, W), -1, np.int16)
    for mi, (V, T, tris, kind) in enumerate(meshes):
        S = cam.proj(V)
        for mtl, a, b, c in tris:
            idx = [a[0], b[0], c[0]]
            p = S[idx]
            if (p[:, 2] < 1).any(): continue
            x0, y0 = np.floor(p[:, :2].min(0)).astype(int); x1, y1 = np.ceil(p[:, :2].max(0)).astype(int)
            x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, W - 1), min(y1, H - 1)
            if x1 < x0 or y1 < y0: continue
            yy, xx = np.mgrid[y0:y1 + 1, x0:x1 + 1].astype(np.float32) + 0.5
            (ax, ay, _), (bx, by, _), (cx, cy, _) = p
            den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
            if abs(den) < 1e-9: continue
            l0 = ((by - cy) * (xx - cx) + (cx - bx) * (yy - cy)) / den
            l1 = ((cy - ay) * (xx - cx) + (ax - cx) * (yy - cy)) / den
            l2 = 1 - l0 - l1
            ins = (l0 >= 0) & (l1 >= 0) & (l2 >= 0)
            if not ins.any(): continue
            iz = l0 / p[0, 2] + l1 / p[1, 2] + l2 / p[2, 2]
            z = 1 / iz
            sub = Z[y0:y1 + 1, x0:x1 + 1]
            ins &= z < sub
            if not ins.any(): continue
            w0, w1, w2 = l0 / p[0, 2] * z, l1 / p[1, 2] * z, l2 / p[2, 2] * z
            UV = T[[a[1], b[1], c[1]]]
            u = w0 * UV[0, 0] + w1 * UV[1, 0] + w2 * UV[2, 0]; v = w0 * UV[0, 1] + w1 * UV[1, 1] + w2 * UV[2, 1]
            P3 = V[idx]
            N = np.cross(P3[1] - P3[0], P3[2] - P3[0]); N /= np.linalg.norm(N) + 1e-9
            # tangent frame: dP/du and dP/drow (row = 1 - v: down the sheet)
            e1, e2 = P3[1] - P3[0], P3[2] - P3[0]; du1, du2 = UV[1, 0] - UV[0, 0], UV[2, 0] - UV[0, 0]
            dr1, dr2 = -(UV[1, 1] - UV[0, 1]), -(UV[2, 1] - UV[0, 1])
            r = du1 * dr2 - du2 * dr1
            if abs(r) < 1e-12: Tg, Bg = np.cross(N, [0, 0, 1.0]), np.array([0, 0, -1.0])
            else: Tg, Bg = (e1 * dr2 - e2 * dr1) / r, (e2 * du1 - e1 * du2) / r
            Tg = Tg - N * np.dot(N, Tg); Tg /= np.linalg.norm(Tg) + 1e-9
            Bg = Bg - N * np.dot(N, Bg) - Tg * np.dot(Tg, Bg); Bg /= np.linalg.norm(Bg) + 1e-9
            d, n_, g_ = texs[mtl]
            hh, ww = d.shape[:2]
            tx = np.clip(((u % 1) * ww).astype(int), 0, ww - 1); ty = np.clip(((1 - v % 1) * hh).astype(int), 0, hh - 1)
            col = d[ty, tx, :3] / 255.0
            nm = n_[np.clip(ty * n_.shape[0] // hh, 0, n_.shape[0] - 1), np.clip(tx * n_.shape[1] // ww, 0, n_.shape[1] - 1)] / 255.0
            tn = nm[..., :3] * 2 - 1
            wn = tn[..., 0:1] * Tg + tn[..., 1:2] * Bg + tn[..., 2:3] * N
            wn /= np.linalg.norm(wn, axis=-1, keepdims=True) + 1e-9
            sel = ins
            sub[sel] = z[sel]
            alb[y0:y1 + 1, x0:x1 + 1][sel] = col[sel]
            nrm[y0:y1 + 1, x0:x1 + 1][sel] = wn[sel]
            spec[y0:y1 + 1, x0:x1 + 1][sel] = nm[..., 3][sel]
            mat[y0:y1 + 1, x0:x1 + 1][sel] = mi
            if g_ is not None:
                gy = np.clip(ty * g_.shape[0] // hh, 0, g_.shape[0] - 1); gx = np.clip(tx * g_.shape[1] // ww, 0, g_.shape[1] - 1)
                glow[y0:y1 + 1, x0:x1 + 1][sel] = (g_[gy, gx, :3] / 255.0)[sel]
            else:
                glow[y0:y1 + 1, x0:x1 + 1][sel] = 0
    return Z, alb, nrm, spec, glow, mat


def shade(cam, G, emit, pulse, bg):
    Z, alb, nrm, spec, glow, mat = G
    H, W = Z.shape
    L = np.array([-0.45, -0.35, 0.82], np.float32); L /= np.linalg.norm(L)
    sun = np.array([1.0, 0.93, 0.82]) * 1.15
    sky = np.array([0.42, 0.48, 0.58])
    nd = np.clip((nrm * L).sum(-1), 0, 1)[..., None]
    amb = sky * (0.55 + 0.45 * nrm[..., 2:3].clip(-1, 1))
    # the view direction for the highlight
    ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
    rays = np.stack([(xs - W / 2) / cam.k, -(ys - H / 2) / cam.k, np.ones_like(xs)], -1) @ cam.R
    rays /= np.linalg.norm(rays, axis=-1, keepdims=True)
    Hh = L - rays; Hh /= np.linalg.norm(Hh, axis=-1, keepdims=True)
    sp = np.clip((nrm * Hh).sum(-1), 0, 1) ** 40 * spec * 1.4
    col = alb * (sun * nd + amb * 0.55) + sp[..., None] * sun
    em = np.zeros_like(col)
    for mi, (c, m) in emit.items():
        k = mat == mi
        em[k] = glow[k] * np.array(c) * m * (pulse if mi == 1 else 1.0)
    col = col + em
    # bloom from the glow, as Skyrim's
    from PIL import ImageFilter
    bl = np.asarray(Image.fromarray((np.clip(em, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(H / 90)), np.float32) / 255
    col = col + bl * 0.6
    out = np.where(np.isinf(Z)[..., None], bg, col)
    return np.clip(out / (1 + 0.15 * out), 0, 1) ** (1 / 1.05)


def background(H, W):
    t = np.linspace(0, 1, H)[:, None, None]
    return np.broadcast_to(np.array([0.36, 0.45, 0.58]) * (1 - t) + np.array([0.16, 0.18, 0.2]) * t, (H, W, 3)).copy()


def scene(old):
    get = tex_old if old else tex_new
    sV, sT, sF = read_obj(WORK_OBJ['shrine'])
    hV, hT, hF = read_obj(WORK_OBJ['stone_old' if old else 'stone'])
    hV = hV + np.array([0, 0, STONE_Z], np.float32)
    # a ground disc round it
    g = []
    gV = np.array([[math.cos(a) * 600, math.sin(a) * 600, 40] for a in np.linspace(0, 2 * math.pi, 33)[:-1]] + [[0, 0, 40]], np.float32)
    gT = np.zeros((len(gV), 2), np.float32)
    for i in range(32): g.append(('ground', (32, 32), (i, i), ((i + 1) % 32, (i + 1) % 32)))
    pl = 'textures\\CurseOfAlduin\\shrine\\altar_platform_d.dds'
    pi = 'textures\\CurseOfAlduin\\shrine\\altar_pillars_d.dds'
    hs = 'textures\\CurseOfAlduin\\shrine\\heartstone_d.dds'
    flat = np.full((4, 4, 4), [128, 128, 255, 10], np.uint8)
    texs = {pl: (get('altar_platform_d'), get('altar_platform_n'), get('altar_platform_g')),
            pi: (get('altar_pillars_d'), get('altar_pillars_n'), None),
            hs: (get('heartstone_d'), get('heartstone_n') if not old else get('altar_platform_n'), get('heartstone_g')),
            'ground': (np.full((4, 4, 4), [52, 60, 38, 255], np.uint8), flat, None)}
    hF = [(hs, a, b, c) for _, a, b, c in hF]
    return [(sV, sT, sF, 0), (hV, hT, hF, 1), (gV, gT, g, 2)], texs


WORK_OBJ = {}


def main(out):
    out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True)
    tmp = ROOT / 'build' / 'altarpreview'; tmp.mkdir(parents=True, exist_ok=True)
    WORK_OBJ['shrine'] = tmp / 'shrine.obj'; WORK_OBJ['stone'] = tmp / 'stone.obj'
    subprocess.run([str(TOOLS / 'nifobj'), str(MESH / 'shrine.nif'), str(WORK_OBJ['shrine'])], check=True, capture_output=True)
    subprocess.run([str(TOOLS / 'nifobj'), str(MESH / 'heartstone.nif'), str(WORK_OBJ['stone'])], check=True, capture_output=True)
    WORK_OBJ['stone_old'] = tmp / 'stone_old.obj'
    subprocess.run([str(TOOLS / 'nifobj'), str(ROOT / 'build' / 'heartstone_before.nif'), str(WORK_OBJ['stone_old'])], check=True, capture_output=True)
    emit = {0: ((0.4, 0.8, 1.0), 1.8), 1: ((0.3, 0.7, 1.0), 2.2)}
    views = {
        'wide': Cam((330, -420, 300), (0, 0, 120), 50, 1600, 1000),
        'floor': Cam((60, -150, 135), (-10, -40, 60), 45, 1600, 1000),
        'stone': Cam((0, -150, 200), (0, 0, 175), 42, 1000, 1400),
    }
    for old in (True, False):
        meshes, texs = scene(old)
        for name, cam in views.items():
            G = gbuffer(cam, meshes, texs)
            bg = background(cam.H, cam.W)
            img = shade(cam, G, emit, 1.0, bg)
            Image.fromarray((img * 255).astype(np.uint8)).save(out / f'{name}_{"before" if old else "after"}.png')
            if name == 'stone' and not old:
                fr = tmp / 'frames'; fr.mkdir(exist_ok=True)
                for i in range(96):   # 4 s at 24 fps: one breath (fxbreathe's 0.3x .. 1.7x)
                    t = i / 96
                    pulse = 0.3 + 1.4 * (0.5 - 0.5 * math.cos(2 * math.pi * t))
                    Image.fromarray((shade(cam, G, emit, pulse, bg) * 255).astype(np.uint8)).save(fr / f'{i:03d}.png')
                subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '24', '-i', str(fr / '%03d.png'), '-vf', 'loop=2:96:0,scale=750:-2',
                                '-c:v', 'libx264', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', str(out / 'stone_pulse.mp4')], check=True)
        print('drawn', 'before' if old else 'after')


if __name__ == '__main__':
    main(sys.argv[1])
