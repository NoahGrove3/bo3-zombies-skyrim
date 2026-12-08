"""(Noah, Dec 7: "The models you made need to look 99% identical to the references" - picked: made from his picture by
Hunyuan3D-2 on his PC, then cleaned, textured and converted here) a .glb from the image-to-3D tool brought into the weapon kit:
its meshes as the kit's Mesh (so tools/priestweapons.py's finish() makes the game's .nif, and tools/preview/wrender.py can
draw it beside his picture), its baked colour texture saved as our own DDS.

    load(path) -> (meshes, images): meshes [(name, V, N, UV, F, material index)], images {material index: RGB(A) uint8 array}
    to_kit(path, name, length, up='y', ...) -> (Mesh, mats) - laid along +Z, the grip at the origin, `length` long

No other library: a .glb is a JSON header and one binary buffer (the glTF 2.0 container), read with numpy.
"""
import io, json, math, struct, sys, pathlib
import numpy as np
from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

_CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
_NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}


def load(path):
    b = pathlib.Path(path).read_bytes()
    magic, ver, total = struct.unpack_from('<4sII', b, 0)
    if magic != b'glTF': raise ValueError(f'{path}: not a .glb')
    off = 12; J = None; BIN = b''
    while off < total:
        ln, typ = struct.unpack_from('<I4s', b, off); off += 8
        if typ == b'JSON': J = json.loads(b[off:off + ln])
        elif typ == b'BIN\x00': BIN = b[off:off + ln]
        off += ln

    def view(i):
        bv = J['bufferViews'][i]; o = bv.get('byteOffset', 0)
        return BIN[o:o + bv['byteLength']], bv.get('byteStride')

    def acc(i):
        a = J['accessors'][i]; raw, stride = view(a['bufferView'])
        dt = np.dtype(_CT[a['componentType']]); nc = _NC[a['type']]; n = a['count']; o = a.get('byteOffset', 0)
        if stride and stride != dt.itemsize * nc:
            out = np.stack([np.frombuffer(raw, dt, nc, o + k * stride) for k in range(n)])
        else:
            out = np.frombuffer(raw, dt, n * nc, o).reshape(n, nc) if nc > 1 else np.frombuffer(raw, dt, n, o)
        if a.get('normalized') and dt.kind in 'iu': out = out.astype(np.float32) / np.iinfo(dt).max
        return np.array(out)

    # node transforms (the tool usually writes one node; applied anyway)
    def mat_of(node):
        if 'matrix' in node: return np.array(node['matrix'], float).reshape(4, 4).T
        T = np.eye(4)
        if 'scale' in node: T = np.diag(list(node['scale']) + [1]) @ T
        if 'rotation' in node:
            x, y, z, w = node['rotation']
            R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                          [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
            R4 = np.eye(4); R4[:3, :3] = R; T = R4 @ T
        if 'translation' in node: T4 = np.eye(4); T4[:3, 3] = node['translation']; T = T4 @ T
        return T
    meshes = []
    def walk(ni, P):
        nd = J['nodes'][ni]; M = P @ mat_of(nd)
        if 'mesh' in nd:
            for k, pr in enumerate(J['meshes'][nd['mesh']]['primitives']):
                at = pr['attributes']
                V = acc(at['POSITION']).astype(float)
                V = (np.c_[V, np.ones(len(V))] @ M.T)[:, :3]
                N = acc(at['NORMAL']).astype(float) @ M[:3, :3].T if 'NORMAL' in at else None
                UV = acc(at['TEXCOORD_0']).astype(float) if 'TEXCOORD_0' in at else np.zeros((len(V), 2))
                F = acc(pr['indices']).astype(int).reshape(-1, 3) if 'indices' in pr else np.arange(len(V)).reshape(-1, 3)
                meshes.append((J['meshes'][nd['mesh']].get('name', f'mesh{ni}_{k}'), V, N, UV, F, pr.get('material', 0)))
        for c in nd.get('children', []): walk(c, M)
    for r in J['scenes'][J.get('scene', 0)]['nodes']: walk(r, np.eye(4))
    images = {}
    for mi, m in enumerate(J.get('materials', [])):
        t = m.get('pbrMetallicRoughness', {}).get('baseColorTexture')
        if t is None: continue
        img = J['images'][J['textures'][t['index']]['source']]
        raw, _ = view(img['bufferView'])
        images[mi] = np.asarray(Image.open(io.BytesIO(raw)).convert('RGBA'))
    return meshes, images


def smooth_normals(V, F):
    N = np.zeros_like(V)
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    for k in range(3): np.add.at(N, F[:, k], fn)
    return N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12)


def detail(rgb, seed=7):
    """fine grain over a picture's colour so it holds up close at 2K/4K: brushed-metal streaks and pitting, a few percent"""
    from scipy.ndimage import gaussian_filter
    r = np.random.default_rng(seed); H, W = rgb.shape[:2]
    n = r.standard_normal((H, W)).astype(np.float32)
    streak = gaussian_filter(n, (0.6, 6.0)) * 2.2          # (long thin brushed lines)
    pits = gaussian_filter(n, 1.2) * 1.5
    k = 1 + 0.06 * streak + 0.05 * pits
    return np.clip(rgb.astype(np.float32) * k[..., None], 0, 255).astype(np.uint8)


def shine_mask(rgb):
    """(Noah, Dec 7: "the handle and designs shouldnt be shiny but the blade of the weapons should be shiny") 0..1, where the
    surface is polished: smooth, plain metal (the blades). Busy relief (the designs, the ornaments) and warm brown (wood and
    leather handles) stay matte"""
    import cv2
    f = rgb.astype(np.float32) / 255
    lum = f.mean(-1)
    sc = max(1, rgb.shape[0] // 1024)
    m1 = cv2.GaussianBlur(lum, (0, 0), 3 * sc); m2 = cv2.GaussianBlur(lum * lum, (0, 0), 3 * sc)
    busy = np.sqrt(np.clip(m2 - m1 * m1, 0, None))                      # (local detail)
    smooth = np.clip(1 - (busy - 0.025) / 0.05, 0, 1)
    warm = cv2.GaussianBlur(np.clip(((f[..., 0] - f[..., 2]) / (lum + 0.02) - 0.12) / 0.12, 0, 1), (0, 0), 2 * sc)   # (brown: redder than blue for its brightness)
    m = smooth * (1 - warm)
    return cv2.GaussianBlur(m, (0, 0), 2 * sc)


def shine_zones(name, shape, k):
    """0..1 shine over a picture-based texture: the hand-drawn blade areas from weaponshine.json (scaled by k from the
    picture to the texture), softened a little at their borders; None when the weapon has none listed"""
    import cv2, json
    zones = json.load(open(pathlib.Path(__file__).with_name('weaponshine.json'))).get(name)
    if not zones: return None
    m = np.zeros(shape, np.uint8)
    for poly in zones: cv2.fillPoly(m, [np.round(np.array(poly, np.float32) * k).astype(np.int32)], 1)
    return cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.5 * k)


def to_kit(path, name, length, head=(0, 1, 0), grip=0.5, side=(1, 0, 0), texsize=2048, spec=1.2, gloss=70, glow=None, picture=None, shine_key=None):
    """the .glb laid as our weapons are: its long axis (head: the direction its head points in the .glb's own frame) to +Z,
    `side` (its flat's normal - the direction the blade faces) to +Y, `length` long, the grip at `grip` of the way up from
    the foot placed at the origin. Its colour texture saved at texsize as our DDS (its normal map made from that colour's
    detail); glow: an emissive colour (r,g,b 0..1) to light its bright parts - the tool bakes light into colour.
    picture: (Noah, Dec 7: "Clean picture + detail", back mirrors the front) the clean side-view picture laid onto the model
    in place of the generator's blurry texture (planartex), with fine metal grain added to its colour and normal map"""
    import gauntlet as g
    import priestweapons as pw
    from throwdagger import Mesh, height_to_normal
    from scipy.ndimage import gaussian_filter
    meshes, images = load(path)
    if picture is not None:
        import planartex
        V, N, UV, F, tex, _ = planartex.retexture(path, picture, texsize)
        meshes = [(meshes[0][0], V, N, UV, F, 0)]
        import cv2
        ph = max(cv2.imread(str(picture)).shape[:2])
        zones = shine_zones(shine_key or name, tex.shape[:2], texsize / ph)
        images = {0: np.dstack([detail(tex), np.full(tex.shape[:2], 255, np.uint8)])}
    up = np.asarray(head, float); up /= np.linalg.norm(up)
    sd = np.asarray(side, float); sd = sd - up * (sd @ up); sd /= np.linalg.norm(sd)
    third = np.cross(up, sd)
    R = np.stack([third, sd, up])   # (rows: its x, y, z in the weapon's frame)
    allV = np.vstack([m[1] for m in meshes]) @ R.T
    z0, z1 = allV[:, 2].min(), allV[:, 2].max()
    sc = length / (z1 - z0)
    c = np.array([(allV[:, 0].min() + allV[:, 0].max()) / 2, (allV[:, 1].min() + allV[:, 1].max()) / 2, z0 + grip * (z1 - z0)])
    M = Mesh(); mats = {}
    for i, (mn, V, N, UV, F, mi) in enumerate(meshes):
        V2 = (V @ R.T - c) * sc
        N2 = (N @ R.T) if N is not None else smooth_normals(V2, F)
        UV2 = UV.copy()
        key = f'm{mi}'
        M.add(f'{name}_{i}', key, V2, N2, UV2, F)
        if key not in mats:
            im = images.get(mi)
            if im is None: mats[key] = 'spec=0.5 gloss=20 alpha=0 doublesided=0'; continue
            A = np.asarray(Image.fromarray(im).resize((texsize, texsize), Image.LANCZOS), np.float32)
            rgb = A[..., :3]
            lum = rgb.mean(-1) / 255
            nrm = height_to_normal(gaussian_filter(lum, 0.8), 4.0)
            spec_m = np.clip(60 + 160 * lum, 0, 255) if picture is None else 25 + 230 * (zones if zones is not None else shine_mask(rgb))
            D = g.save(rgb, f'{name}_{mi}_d.dds')
            Nn = g.save(np.dstack([nrm, spec_m]), f'{name}_{mi}_n.dds', True)
            line = f'diffuse={D} normal={Nn} spec={spec} gloss={gloss} alpha=0 doublesided=0'
            if glow is not None:
                bright = np.clip((lum - 0.62) / 0.3, 0, 1) ** 1.5
                if picture is not None:   # (a picture's glowing parts: its strongly coloured ones, as the sickle's green edge)
                    f = rgb / 255.0
                    bright = np.clip((f.max(-1) - f.min(-1) - 0.25) / 0.35, 0, 1) * np.clip((f.max(-1) - 0.25) / 0.3, 0, 1)
                G = g.save(rgb * bright[..., None], f'{name}_{mi}_g.dds')
                line += f' glow={G} emit={glow[0]},{glow[1]},{glow[2]} emitmult=1.2'
            mats[key] = line
    return M, mats
