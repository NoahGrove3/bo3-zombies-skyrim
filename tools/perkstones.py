"""(Noah, Dec 24, 01:05: the rune stones "Perfect"; the crush holds that perk's own stone) the twenty perks' stones as solid models for the hand (src/PerkCrush.inl): each cut on its own
picture's outline (tools/perkicons.py), rounded to one rim, its symbol cut in and lit from inside, both faces; and the chips a stone breaks into. src/PerkCrush.h: every perk's colour and
the threads' own list (tools/perkcrush.py strand_list).      python3 tools/perkstones.py"""
import sys, json, math, pathlib, numpy as np, cv2
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from PIL import Image
from scipy.ndimage import distance_transform_edt
import subprocess, perkicons as I
from assets import write_dds_mips
ROOT = I.ROOT; MESH = ROOT / 'assets/fx/Meshes/CurseOfAlduin/fx'; TEX = ROOT / 'assets/fx/Textures/CurseOfAlduin/perk'; P = 'textures\\CurseOfAlduin\\perk\\'; W = ROOT / 'build/perkstones'; N = 1024
def put(a, n, k='DXT1'): write_dds_mips(Image.fromarray(a).resize((512, 512), Image.LANCZOS), TEX / n, k)
def job(name, L, nodes=()): j = W / f'{name}.job'; j.write_text(f'out {MESH / name}.nif\n' + ''.join(f'node {n} FX 0 0 0\n' for n in nodes) + '\n'.join(L) + '\n'); subprocess.run(['/home/claude/tools/fxwrite', str(j)], check=True, capture_output=True)
def solid(L, V, U, T, tail=()):
    F = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); key = np.unique(np.round(V, 3), axis=0, return_inverse=True)[1].ravel(); Q = np.zeros((key.max() + 1, 3)); [np.add.at(Q, key[T[:, i]], F) for i in range(3)]; n = Q[key]; n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
    for v, u, m in zip(V, U, n): L.append('v %.4f %.4f %.4f %.5f %.5f 1 1 1 1' % (*v, *u)); L.append('n %.4f %.4f %.4f' % tuple(m))
    L += ['t %d %d %d' % tuple(t) for t in T]


def stone(pid, im, c, rgb):
    a = np.zeros(im.shape[:2], np.uint8); cv2.drawContours(a, [c], -1, 255, -1); k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (61, 61)); a = cv2.morphologyEx(cv2.copyMakeBorder(a, 70, 70, 70, 70, cv2.BORDER_CONSTANT), cv2.MORPH_CLOSE, k)[70:-70, 70:-70]
    x, y, w, h = cv2.boundingRect(a); q = max(w, h) + 8; M = np.float32([[N / q, 0, N / 2 - (x + w / 2) * N / q], [0, N / q, N / 2 - (y + h / 2) * N / q]]); A = cv2.GaussianBlur(cv2.warpAffine(a, M, (N, N), flags=cv2.INTER_CUBIC), (0, 0), 6) > 127; C = cv2.warpAffine(im, M, (N, N), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
    ins = distance_transform_edt(A) > 16; ix = distance_transform_edt(~ins, return_distances=False, return_indices=True); C = C[ix[0], ix[1]]                                          # (nothing of the backdrop on its rim)
    C += .8 * (C - cv2.GaussianBlur(C, (0, 0), 4)); r = np.random.default_rng(7).normal(0, 1, (N, N)).astype(np.float32); C += (cv2.GaussianBlur(r, (0, 0), 1.0) * 9 + cv2.GaussianBlur(r, (0, 0), 2.6) * 18)[..., None]
    v = cv2.GaussianBlur(C.max(2) - .25 * C.min(2) * (1 if max(rgb) - min(rgb) > 60 else 0), (0, 0), 1.6); far = np.clip((distance_transform_edt(A) - 60) / 40, 0, 1); sat = cv2.GaussianBlur(C.max(2) - C.min(2), (0, 0), 1.6); g = np.clip(np.maximum(v - 92, sat * 1.5 - 62) / 80, 0, 1) * far; g = g * np.clip(cv2.GaussianBlur((g > .5).astype(np.float32), (0, 0), 5) * 3.2, 0, 1)      # (its symbol: brighter than any of the rock, not a lone grain)
    d = np.clip(C * (1 - .72 * g[..., None]) * 1.05, 0, 255).astype(np.uint8); H = cv2.GaussianBlur(C.mean(2) * (1 - g), (0, 0), 1.5) / 255 * 5 - cv2.GaussianBlur(g, (0, 0), 3) * 7; gy, gx = np.gradient(H); n = np.dstack([-gx * 1.3, gy * 1.3, np.ones_like(H)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    put(cv2.cvtColor(d, cv2.COLOR_BGR2RGB), f'{pid}.dds'); put(np.dstack([((n * .5 + .5) * 255).astype(np.uint8), np.full((N, N), 60, np.uint8)]), f'{pid}_n.dds', 'DXT5'); gl = np.clip(g * 1.0 + .35 * cv2.GaussianBlur(g, (0, 0), 10), 0, 1); put((np.dstack([gl] * 3) * 255).astype(np.uint8), f'{pid}_g.dds')
    S = 7.6 / N; na, nr = 72, 22; o = np.argwhere(A).mean(0); DT = distance_transform_edt(A); th = np.arange(na) / na * 2 * np.pi; rad = np.array([next(R for R in range(N, 0, -1) if 0 <= int(o[0] - math.sin(t) * R) < N and 0 <= int(o[1] + math.cos(t) * R) < N and A[int(o[0] - math.sin(t) * R), int(o[1] + math.cos(t) * R)]) for t in th], float); rad = np.convolve(np.r_[rad[-2:], rad, rad[:2]], [.1, .2, .4, .2, .1], 'valid')
    s = np.sin(np.linspace(0, np.pi / 2, nr)); V, U, T = [], [], []; gs = cv2.GaussianBlur(g, (0, 0), 3)
    for side in (1, -1):
        b = len(V)
        for i, f in enumerate(s):
            for j, t in enumerate(th): px, py = o[1] + math.cos(t) * rad[j] * f, o[0] - math.sin(t) * rad[j] * f; e = math.sqrt(max(0, 1 - f ** 3.2)); z = 1.25 * e * (1 + .05 * math.sin(px / 60) * math.sin(py / 47)) - .10 * gs[min(N - 1, int(py)), min(N - 1, int(px))] * (e > .3); V.append((( px - N / 2) * S, -side * z, -(py - N / 2) * S)); U.append((px / N, py / N))
        for i in range(nr - 1):
            for j in range(na): p, q_, r_, t_ = b + i * na + j, b + i * na + (j + 1) % na, b + (i + 1) * na + (j + 1) % na, b + (i + 1) * na + j; T += [(p, t_, r_), (p, r_, q_)] if side > 0 else [(p, r_, t_), (p, q_, r_)]
    V, U, T = np.array(V), np.array(U), np.array(T); f0 = np.cross(V[T[0, 1]] - V[T[0, 0]], V[T[0, 2]] - V[T[0, 0]]); f0 = np.cross(V[T[400, 1]] - V[T[400, 0]], V[T[400, 2]] - V[T[400, 0]]); T = T if f0[1] < 0 else T[:, ::-1]
    L = [f'shape Stone tex={P}{pid}.dds ntex={P}{pid}_n.dds blend=lit spec=.45 gloss=40']; solid(L, V, U, T); L.append(f'shape Rune tex={P}{pid}_g.dds color={rgb[0] / 255:.3f},{rgb[1] / 255:.3f},{rgb[2] / 255:.3f},1 scale=1.6 blend=add'); solid(L, V * [1.004, 1.012, 1.004], U, T); job(f'perk_{pid}', L); return d, g


def chips():
    r = np.random.default_rng(12); L = []; nodes = [f'C{i}' for i in range(20)]
    for i in range(20):
        R = r.uniform(.55, 1.15) if i < 8 else r.uniform(.16, .45); p = r.normal(0, 1, (9, 3)); p /= np.linalg.norm(p, axis=1, keepdims=True); p = p * [1, .8, .6] * R; from_ = __import__('scipy.spatial', fromlist=['ConvexHull']).ConvexHull(p); V, U, T = [], [], []
        for f, e in zip(from_.simplices, from_.equations): t = p[f]; t = t if np.cross(t[1] - t[0], t[2] - t[0]) @ e[:3] > 0 else t[::-1]; b = len(V); V += list(t + e[:3] * 1e-3); U += [(.5 + q[0] * .1 + .013 * i, .82 + q[2] * .06) for q in t]; T.append((b, b + 1, b + 2))
        L.append(f'shape Chip{i} tex={P}trollshide.dds ntex={P}trollshide_n.dds blend=lit spec=.3 gloss=30 parent=C{i}'); solid(L, np.array(V), np.array(U), np.array(T))
    job('perk_chips', L, nodes)


def main():
    TEX.mkdir(parents=True, exist_ok=True); W.mkdir(parents=True, exist_ok=True); rows = json.loads((ROOT / 'sheets/perks.json').read_text())['rows']; col = {p['id']: tuple(int(p['color'][i:i + 2], 16) for i in (0, 2, 4)) for p in rows}; S = []
    for s, ids in I.SETS.items():
        im = cv2.imread(str(I.SRC / f'{s}.png'))
        for i, c in zip(ids, I.cut(im)): d, g = stone(i, im, c, col[i]); S.append(cv2.resize(np.hstack([d, np.dstack([g] * 3) * 255]).astype(np.uint8), (480, 240)))
    chips(); cv2.imwrite('/tmp/ps.jpg', np.vstack([np.hstack(S[k:k + 4]) for k in range(0, 20, 4)])); r = np.random.default_rng(6); SL = [(.06 + 1.95 * (j / 26) ** .9 + r.uniform(0, .05), r.uniform(.72, 1.0), j % 5, r.uniform(0, 6.28), r.uniform(.55, 1.15), r.uniform(.55, 1.)) for j in range(26)]
    (ROOT / 'src/PerkCrush.h').write_text('// written by tools/perkstones.py: every perk\'s colour (sheets/perks.json, in its order) and the threads that leave the crushed rune (tools/perkcrush.py)\n#pragma once\nnamespace crush\n{\n\tinline constexpr std::uint32_t kRgb[] = { ' + ', '.join('0x' + p['color'] for p in rows) + ' };\n\tstruct Strand { float at, secs; int path; float roll, wide, light; };\n\tinline constexpr Strand kStrands[] = {\n' + ''.join('\t\t{ %.3ff, %.3ff, %d, %.3ff, %.3ff, %.3ff },\n' % x for x in SL) + '\t};\n}\n')
if __name__ == '__main__': main()
