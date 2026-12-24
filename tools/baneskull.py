"""(Noah, Dec 24, 14:30: "the skull needs to look like a dragon skull ... it's a 2 hand weapon so make the handle a little longer so it can fit 2 hands") Alduin's Bane: Skyrim's own dragon skull,
its upper half rounded finer, black as the blade, set on both faces of the guard with its snout down the blade; and its picture's grip and gold band laid twice, so two hands fit.
The skull's shapes and sheet are Skyrim's, reshaped and recoloured: they ship with the mod, never in the public repository (*_sky_*)."""
import subprocess, pathlib, numpy as np, cv2
ROOT = pathlib.Path(__file__).resolve().parent.parent; T = pathlib.Path('/home/claude/tools'); SRC = ROOT / 'build/vanilla'
S0, S1 = .7668, .8622                                     # (what is laid twice: the scaled grip and the gold band after it)


def longer(work):
    f0 = work / 'front0.png'
    if f0.exists(): return
    im = cv2.imread(str(work / 'front.png')); cv2.imwrite(str(f0), im); W = im.shape[1]; a, b = int(40 + S0 * (W - 80)), int(40 + S1 * (W - 80)); d = np.load(work / 'depth.npy'); z = d.shape[1] / W
    # the drawn head goes: under the real skull the guard is the grip's own black scales, on a plain rise
    H = im.shape[0]; X = lambda t: 40 + t * (W - 80); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); hub = np.array([(.628, .47), (.640, .425), (.664, .395), (.690, .400), (.712, .425), (.738, .452), (.748, .468), (.748, .532), (.738, .548), (.712, .578), (.690, .602), (.664, .607), (.640, .577), (.628, .53)]); m = np.zeros((H, W), np.uint8); cv2.fillPoly(m, [np.round(np.c_[X(hub[:, 0]), hub[:, 1] * H]).astype(np.int32)], 1); m = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 9)
    a0, a1, b0, b1 = int(.448 * H), int(.552 * H), int(X(.7695)), int(X(.8325)); tri = lambda v, n: np.abs(np.mod(v, 2 * n) - n)
    def scales(A, z): c = A[int(a0 * z):int(a1 * z), int(b0 * z):int(b1 * z)]; h_, w_ = c.shape[:2]; y_, x_ = np.mgrid[0:A.shape[0], 0:A.shape[1]].astype(np.float32); return cv2.remap(c.astype(np.float32), tri(x_ * .9, w_ - 1).astype(np.float32), tri(y_ * .9 + 7, h_ - 1).astype(np.float32), cv2.INTER_LINEAR)
    sc_ = scales(im, 1.0); im = (im * (1 - m[..., None]) + sc_ * .9 * m[..., None]).clip(0, 255).astype(np.uint8); ds = scales(d.astype(np.float32), z); md = cv2.resize(m, d.shape[::-1]); wo = cv2.GaussianBlur((md < .02).astype(np.float32) * (d > .12), (0, 0), 26); lv = cv2.GaussianBlur(np.where((md < .02) & (d > .12), d, 0).astype(np.float32), (0, 0), 26) / np.maximum(wo, 1e-4); ms = cv2.GaussianBlur(md, (0, 0), 6); d = (d * (1 - ms) + (lv + .30 * (ds - np.median(ds))) * ms).astype(np.float32)
    def lay(A, a, b, n):                                  # (the join under the band's own shadow, a few columns eased)
        o = np.concatenate([A[:, :b], A[:, a:]], 1).astype(np.float32); k = np.linspace(0, 1, 2 * n).reshape((1, -1) + (1,) * (A.ndim - 2)); L = A[:, b - n:b + n].astype(np.float32); R = A[:, a - n:a + n].astype(np.float32); o[:, b - n:b + n] = L * (1 - k) + R * k; return o
    cv2.imwrite(str(work / 'front.png'), lay(im, a, b, 5).clip(0, 255).astype(np.uint8)); np.save(work / 'depth0.npy', d); np.save(work / 'depth.npy', lay(d, int(a * z), int(b * z), 3).astype(np.float16)); print('longer by', (b - a) / (W - 80))


def loop(V, F, UV):
    """one round of Loop's subdivision: points welded, the sheet's places kept corner by corner (UV: F x 3 x 2)"""
    n = len(V); e = np.sort(np.stack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1).reshape(-1, 2), 1); u, inv, cnt = np.unique(e, axis=0, return_inverse=True, return_counts=True); inv = inv.ravel(); op = np.zeros((len(u), 3)); o = F[:, [2, 0, 1]].reshape(-1); np.add.at(op, inv, V[o])
    mid = (V[u[:, 0]] + V[u[:, 1]]) / 2; inside = cnt == 2; new = np.where(inside[:, None], (V[u[:, 0]] + V[u[:, 1]]) * .375 + op * .125, mid); deg = np.zeros(n); nb = np.zeros((n, 3)); [(np.add.at(deg, u[:, i], 1), np.add.at(nb, u[:, i], V[u[:, 1 - i]])) for i in (0, 1)]
    bd = np.zeros(n, bool); be = u[cnt != 2]; bd[be.ravel()] = True; bn = np.zeros((n, 3)); bc = np.zeros(n); [(np.add.at(bn, be[:, i], V[be[:, 1 - i]]), np.add.at(bc, be[:, i], 1)) for i in (0, 1)]
    b = np.where(deg > 3, 3 / (8 * np.maximum(deg, 1)), 3 / 16)[:, None]; W = V * (1 - deg[:, None] * b) + nb * b; W = np.where((bd & (bc == 2))[:, None], V * .75 + bn * .125, np.where(bd[:, None], V, W)); m = n + inv.reshape(-1, 3); G = np.stack([np.c_[F[:, 0], m[:, 0], m[:, 2]], np.c_[m[:, 0], F[:, 1], m[:, 1]], np.c_[m[:, 2], m[:, 1], F[:, 2]], m], 1).reshape(-1, 3)
    q = [(UV[:, i] + UV[:, (i + 1) % 3]) / 2 for i in range(3)]; H = np.stack([np.stack([UV[:, 0], q[0], q[2]], 1), np.stack([q[0], UV[:, 1], q[1]], 1), np.stack([q[2], q[1], UV[:, 2]], 1), np.stack(q, 1)], 1).reshape(-1, 3, 2); return np.r_[W, new], G, H


def skull(rounds=2):
    """the upper skull: x across, y its snout, z up; its places on Skyrim's sheet"""
    import sicklelook as S; f = ROOT / 'build/dskull/s.obj'; f.parent.mkdir(exist_ok=True)
    if not f.exists(): subprocess.run([str(T / 'nifobj'), str(SRC / 'meshes/clutter/deadanimals/dragonbonesskull01.nif'), str(f)], check=True, capture_output=True)
    V, Tc, N, G = S.load_obj(f); q = G['DragonBonesSkull01:0'].reshape(-1, 3); P = V[q[:, 0]] + np.array([.02, -311.01, -258.68]); uv = np.c_[Tc[q[:, 1], 0], 1 - Tc[q[:, 1], 1]].reshape(-1, 3, 2); w, inv = np.unique(np.round(P, 2), axis=0, return_inverse=True); F = inv.reshape(-1, 3); ok = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2]); F, uv = F[ok], uv[ok]
    c = w[F].mean(1); up = c[:, 2] > -13 - .34 * (c[:, 1] + 10); F, uv = F[up], uv[up]; u, inv = np.unique(F, return_inverse=True); w, F = w[u].astype(float), inv.reshape(-1, 3)
    for _ in range(rounds): w, F, uv = loop(w, F, uv)
    return w, F, uv


EYE = (17.0, 17.5, -1.5)                                     # (the middle of an eye's hollow, in the skull's own measure)
def place(P, at=19.6, s=.134, lift=1.0, pitch=11):
    """on the guard: snout down the blade, level with it, its horns laid back"""
    P = np.asarray(P, float); a = np.radians(pitch); y, z = P[:, 1] * np.cos(a) - (P[:, 2] + 10) * np.sin(a) * -1 * -1, P[:, 1] * np.sin(a) + (P[:, 2] + 10) * np.cos(a); z = np.where(z > 0, 40 * np.tanh(z / 40), z); return np.c_[P[:, 0] * s, y * s + at, z * s * .78 + lift]
def sheet(tex, name):
    """black dragon bone, pale where it is worn: Skyrim's own bone sheet"""
    r = subprocess.run(['convert', str(SRC / 'textures/actors/dragon/dragonskeleton.dds') + '[0]', '-resize', '2048x2048', '-depth', '8', 'rgb:-'], capture_output=True).stdout; I = np.frombuffer(r, np.uint8).reshape(2048, 2048, 3).astype(np.float32); L = I @ np.array([.3, .59, .11], np.float32); lo = cv2.GaussianBlur(L, (0, 0), 24); d = L - lo; m = np.clip((lo * .20 + 30 + d * .95), 9, 165); w = np.clip((d - 14) / 30, 0, 1)[..., None]; o = m[..., None] * (np.array([1.0, .97, .95]) * (1 - w) + np.array([1.18, 1.06, .90]) * w)
    n = np.frombuffer(subprocess.run(['convert', str(SRC / 'textures/actors/dragon/dragonskeleton_n.dds') + '[0]', '-depth', '8', 'rgba:-'], capture_output=True).stdout, np.uint8).reshape(2048, 2048, 4).copy(); n[..., 3] = np.clip(18 + m * .75, 0, 110); w_ = ROOT / 'build/dskull'; cv2.imwrite(str(w_ / 'd.png'), o[:, :, ::-1].clip(0, 255).astype(np.uint8)); cv2.imwrite(str(w_ / 'n.png'), cv2.cvtColor(n, cv2.COLOR_RGBA2BGRA))
    for q, c in (('d', 'dxt1'), ('n', 'dxt5')): subprocess.run(['convert', str(w_ / f'{q}.png'), '-define', f'dds:compression={c}', '-define', 'dds:mipmaps=11', str(tex / f'{name}_{q}.dds')], check=True)
    subprocess.run(['convert', '-size', '32x32', 'xc:black', '-define', 'dds:compression=dxt1', str(tex / f'{name}_g.dds')], check=True)
def parts(name):
    """both faces' skulls: (points, normals, sheet, faces, its sheet's name)"""
    w, F, uv = skull(); P = place(w); fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); N = np.zeros_like(P); [np.add.at(N, F[:, i], fn) for i in range(3)]; N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
    c = np.c_[P[F].reshape(-1, 3), N[F].reshape(-1, 3), uv.reshape(-1, 2)]; u, inv = np.unique(np.round(c, 5), axis=0, return_inverse=True); f = inv.reshape(-1, 3); return [(u[:, :3] * [1, 1, sg], u[:, 3:6] * [1, 1, sg], u[:, 6:], f if sg > 0 else f[:, ::-1], name) for sg in (1, -1)]
