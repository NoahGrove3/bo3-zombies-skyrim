"""Previews of the items that have no model of their own yet (Dec 25; recommended looks, waiting for Noah's picks - nothing here is in the game): the Dragon Harness by
itself with sharper leather, the Dragonborn Cloak as real cloth with burning edges, the books. Blender on the processor.
    python3 tools/itempreviews.py harness|cloak|books [SPP]      -> build/inv/pv/<name>_*.png"""
import math, os, pathlib, subprocess, sys
import numpy as np, cv2, bpy
from mathutils import Vector
ROOT = pathlib.Path(__file__).resolve().parent.parent; W = ROOT / 'build/inv/pv'; W.mkdir(parents=True, exist_ok=True)
SPP = int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].isdigit() else 64
RNG = np.random.default_rng(7)

def fresh(res=(1100, 1100), bg=(.030, .032, .036)):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.device = 'CPU'
    sc.render.resolution_x, sc.render.resolution_y = res; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (*bg, 1)
    sc.cycles.transparent_max_bounces = 24
    return sc
def area(loc, at, size, watts, col=(1, 1, 1)):
    l = bpy.data.lights.new('a', 'AREA'); l.size = size; l.energy = watts; l.color = col; o = bpy.data.objects.new('a', l); bpy.context.scene.collection.objects.link(o)
    o.location = loc; o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = (Vector(at) - Vector(loc)).to_track_quat('-Z', 'Y')
def camera(loc, at, lens=85):
    c = bpy.data.cameras.new('c'); c.lens = lens; c.clip_end = 1e5; o = bpy.data.objects.new('c', c); bpy.context.scene.collection.objects.link(o)
    o.location = loc; o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = (Vector(at) - Vector(loc)).to_track_quat('-Z', 'Y'); bpy.context.scene.camera = o
def render(name): bpy.context.scene.render.filepath = str(W / name); bpy.ops.render.render(write_still=True); print('drew', name, flush=True)
def mesh(name, V, F, uv=None, mat=None, smooth=True):
    m = bpy.data.meshes.new(name); m.from_pydata([tuple(map(float, v)) for v in V], [], [tuple(map(int, f)) for f in F]); m.update()
    if uv is not None:
        L = m.uv_layers.new(name='UV'); ix = np.empty(len(m.loops), int); m.loops.foreach_get('vertex_index', ix); L.data.foreach_set('uv', np.asarray(uv, np.float32)[ix].ravel())
    if smooth: m.shade_smooth()
    o = bpy.data.objects.new(name, m); bpy.context.scene.collection.objects.link(o)
    if mat: m.materials.append(mat)
    return o
class N:   # a small hand for building node materials
    def __init__(s, name): s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.b = s.t.nodes['Principled BSDF']
    def n(s, k, **kw):
        q = s.t.nodes.new('ShaderNode' + k)
        for a, v in kw.items(): setattr(q, a, v)
        return q
    def l(s, a, b): s.t.links.new(a, b)
    def math(s, op, a, b=0., c=0., clamp=False):
        q = s.n('Math', operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b, c)):
            if isinstance(v, (int, float)): q.inputs[i].default_value = v
            else: s.l(v, q.inputs[i])
        return q.outputs[0]
    def ramp(s, f, *stops):
        q = s.n('ValToRGB'); e = q.color_ramp.elements
        while len(e) < len(stops): e.new(.5)
        for i, (p, c) in enumerate(stops): e[i].position = p; e[i].color = (*c, 1) if isinstance(c, tuple) else (c, c, c, 1)
        s.l(f, q.inputs[0]); return q.outputs[0]
    def noise(s, scale, detail=8, rough=.6, co=None, dist=0.):
        q = s.n('TexNoise'); q.inputs['Scale'].default_value = scale; q.inputs['Detail'].default_value = detail; q.inputs['Roughness'].default_value = rough; q.inputs['Distortion'].default_value = dist
        if co is None: co = s.n('TexCoord').outputs['Object']
        s.l(co, q.inputs['Vector']); return q.outputs[0]
    def vor(s, scale, co=None, f='F1'):
        q = s.n('TexVoronoi', feature=f); q.inputs['Scale'].default_value = scale
        s.l(co or s.n('TexCoord').outputs['Object'], q.inputs['Vector']); return q.outputs[0]
    def img(s, p, raw=False, ext='EXTEND'):
        q = s.n('TexImage'); q.image = bpy.data.images.load(str(p)); q.extension = ext
        if raw: q.image.colorspace_settings.name = 'Non-Color'
        return q
    def mix(s, f, a, b, kind='MIX'):
        q = s.n('Mix', data_type='RGBA', blend_type=kind)
        for i, v in ((0, f), (6, a), (7, b)):
            if isinstance(v, (int, float)): q.inputs[i].default_value = v
            elif isinstance(v, tuple): q.inputs[i].default_value = (*v, 1)
            else: s.l(v, q.inputs[i])
        return q.outputs[2]
    def bump(s, h, k, d, after=None):
        q = s.n('Bump'); q.inputs['Strength'].default_value = k; q.inputs['Distance'].default_value = d; s.l(h, q.inputs['Height'])
        if after: s.l(after, q.inputs['Normal'])
        return q.outputs[0]
    def set(s, k, v):
        if isinstance(v, (int, float)): s.b.inputs[k].default_value = v
        elif isinstance(v, tuple): s.b.inputs[k].default_value = (*v, 1)
        else: s.l(v, s.b.inputs[k])
        return s
def leather(name, dark, light, grain, tex=None):
    """tanned hide: pores and creases, worn paler where it is raised; [grain] pores to the unit"""
    k = N(name); w = k.noise(grain * .02, 6, .65); f = k.vor(grain, f='DISTANCE_TO_EDGE'); c = k.noise(grain * .14, 9, .7, dist=1.2)
    col = k.mix(k.ramp(w, (.3, 0.), (.72, 1.)), dark, light)
    if tex is not None: col = k.mix(.55, col, k.mix(1., tex, (2.1, 2.1, 2.1), 'MULTIPLY'))
    col = k.mix(k.ramp(c, (.36, .75), (.5, 0.)), col, tuple(v * .25 for v in dark)); k.set('Base Color', col)
    k.set('Roughness', k.ramp(c, (.3, .72), (.7, .42))); k.set('Normal', k.bump(k.ramp(f, (0., 0.), (.12, 1.)), .30, 1.2 / grain, k.bump(c, .45, 6 / grain)))
    return k
def metal(name, col, scale, rough=.34):
    k = N(name); w = k.noise(scale, 8, .7); k.set('Metallic', 1.); k.set('Base Color', k.mix(k.ramp(w, (.35, 1.), (.62, 0.)), col, tuple(v * .22 for v in col)))
    k.set('Roughness', k.ramp(w, (.3, min(1., rough + .35)), (.7, rough))); k.set('Normal', k.bump(w, .25, .3 / scale)); return k

def harness(bake=False):
    sc = fresh((1200, 1300)); obj = ROOT / 'build/harness/harness.obj'
    L = [x for x in open(obj).read().splitlines() if not x.startswith(('usemtl', '# node'))]; (W / 'h.obj').write_text('\n'.join(L))
    bpy.ops.wm.obj_import(filepath=str(W / 'h.obj'), forward_axis='Y', up_axis='Z'); o = [q for q in sc.objects if q.type == 'MESH'][0]
    from PIL import Image
    Image.open('/mnt/d/SteamLibrary/steamapps/common/Skyrim Special Edition/Data/Textures/CurseOfAlduin/Dragon/harness.dds').convert('RGB').save(W / 'harness_old.png')
    k = N('h'); t = k.img(W / 'harness_old.png').outputs['Color']
    k2 = leather('hide', (.050, .020, .009), (.17, .075, .032), 1.1, None)
    # the old paint says what is iron (grey) and what is hide (brown)
    m = k2; tx = m.img(W / 'harness_old.png').outputs['Color']; s = m.n('SeparateColor', mode='HSV'); m.l(tx, s.inputs[0])
    iron = m.ramp(s.outputs[1], (.22, 1.), (.34, 0.)); old = m.b.inputs['Base Color'].links[0].from_socket; r = m.b.inputs['Roughness'].links[0].from_socket
    rust = m.noise(.09, 9, .7); steel = m.mix(m.ramp(rust, (.42, 1.), (.62, 0.)), (.30, .30, .31), (.10, .045, .022))
    m.set('Base Color', m.mix(iron, m.mix(1., old, m.mix(.6, (1., 1., 1.), m.mix(1., tx, (4.2, 4.6, 5.), 'MULTIPLY')), 'MULTIPLY'), steel)); m.set('Metallic', m.math('MULTIPLY', iron, .85))
    o.data.materials.clear(); o.data.materials.append(m.m); o.data.shade_smooth()
    b = o.modifiers.new('b', 'BEVEL'); b.width = .7; b.segments = 2; b.limit_method = 'ANGLE'; b.angle_limit = .7
    if bake: return o
    area((-420, -520, 420), (0, 0, 0), 260, 2.0e7, (1, .95, .88)); area((460, 260, 260), (0, 0, 0), 200, 1.5e7, (.75, .86, 1)); area((300, -500, -120), (0, 0, 0), 300, 7e6)
    for n, a in (('front', 20), ('back', 200)):
        o.rotation_euler = (0, 0, math.radians(a)); camera((0, -900, 40), (0, 0, 0), 90); render(f'harness_{n}.png')
    o.rotation_euler = (0, 0, math.radians(20)); camera((-60, -420, 80), (-20, 0, 15), 85); render('harness_close.png')

def dragon_mask(size=1600):
    """our own winged dragon off the Echo Altar's heart stone, and the whole stone's carving, as clean masks"""
    hs = cv2.imread(str(ROOT / 'references/eleven2/altar_heartstone.png')).astype(np.float32); up = cv2.resize(hs, None, fx=5, fy=5, interpolation=cv2.INTER_CUBIC)
    b = np.clip((up[..., 0] - up[..., 2] - 14) / 34, 0, 1); b = cv2.GaussianBlur(b, (0, 0), 4.5); b = np.clip((b - .36) / .16, 0, 1)
    cx, cy, R = 635 * 5, 372 * 5, 93 * 5; yy, xx = np.mgrid[0:b.shape[0], 0:b.shape[1]]
    keep = ((np.hypot(xx - cx, yy - cy) < R) | ((np.abs(xx - cx - 15) < 80) & (yy > cy) & (yy < cy + 610)))
    d = (b > .5) & keep; n, lab, st, _ = cv2.connectedComponentsWithStats(d.astype(np.uint8)); d = lab == 1 + st[1:, 4].argmax()
    n, lab, st, _ = cv2.connectedComponentsWithStats((~d).astype(np.uint8)); fill = np.isin(lab, [i for i in range(1, n) if st[i, 4] < 1500]); b = np.where(fill, 1, b); d = d | fill
    d = cv2.morphologyEx(d.astype(np.uint8), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))) > 0; b = np.where(d, np.maximum(b, .9), b)
    ys, xs = np.nonzero(d); dm = (b * d)[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    return dm, b, up
def silhouette(rel):
    """a class weapon's own outline, from its game model"""
    f = W / f's{__import__("os").getpid()}.obj'; subprocess.run(['/home/claude/tools/nifobj', str(ROOT / 'assets/fx/Meshes/CurseOfAlduin' / rel), str(f)], check=True, capture_output=True)
    V, F = [], []
    for ln in open(f):
        if ln.startswith('v '): V.append([float(a) for a in ln.split()[1:4]])
        elif ln.startswith('f '): F.append([int(a.split('/')[0]) - 1 for a in ln.split()[1:4]])
    V = np.array(V)[:, :2]; lo, hi = V.min(0), V.max(0); s = 1500 / max(hi - lo); P = (V - lo) * s + 40; h, w = int((hi - lo)[1] * s) + 80, int((hi - lo)[0] * s) + 80
    im = np.zeros((h, w), np.uint8)
    for t in F: cv2.fillConvexPoly(im, np.round(P[t]).astype(np.int32), 255)
    return cv2.GaussianBlur(im[::-1].astype(np.float32) / 255, (0, 0), 1.5)
def lay(dst, m, cx, cy, h, turn=0):
    s = h / m.shape[0]; q = cv2.resize(m, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    if turn:
        n = int(math.hypot(*q.shape)) + 4; p = np.zeros((n, n), np.float32); y, x = (n - q.shape[0]) // 2, (n - q.shape[1]) // 2; p[y:y + q.shape[0], x:x + q.shape[1]] = q
        q = cv2.warpAffine(p, cv2.getRotationMatrix2D((n / 2, n / 2), turn, 1), (n, n))
    y, x = int(cy - q.shape[0] / 2), int(cx - q.shape[1] / 2); dst[y:y + q.shape[0], x:x + q.shape[1]] = np.maximum(dst[y:y + q.shape[0], x:x + q.shape[1]], q)
CW, CH = 1400, 1960
def cover(kind, dm, stone):
    """a cover's height (0..1) and which of it is metal"""
    H = np.zeros((CH, CW), np.float32); M = np.zeros_like(H); yy, xx = np.mgrid[0:CH, 0:CW]; e = np.minimum(np.minimum(xx, CW - xx), np.minimum(yy, CH - yy)).astype(np.float32)
    line = lambda d, w: np.clip(1 - np.abs(e - d) / w, 0, 1)
    H += .5 * line(120, 16) + .35 * line(160, 9)
    # the altar's knotwork round it: two strands crossing over and under
    for a, b, L, side in ((0, 1, CW, 'h'), (1, 0, CH, 'v')):
        t = xx if side == 'h' else yy; c = yy if side == 'h' else xx; far_ = (CH if side == 'h' else CW); k = round((L - 420) / 170); per = (L - 420) / k; ph = (t - 210) / per * math.pi
        for off in (215, far_ - 215):
            ok = (t > 200) & (t < L - 200)
            for sg in (1, -1):
                d = np.abs(c - off - sg * 26 * np.sin(ph)); over = .75 + .25 * sg * np.cos(ph * 1.0) ; st = np.sqrt(np.clip(1 - (d / 13.) ** 2, 0, 1)) * over; H = np.maximum(H, .62 * st * ok)
    cor = np.minimum(np.minimum(np.hypot(xx, yy), np.hypot(CW - xx, yy)), np.minimum(np.hypot(xx, CH - yy), np.hypot(CW - xx, CH - yy)))
    if kind != 'survivor': c = np.clip((235 - cor) / 6, 0, 1); M = np.maximum(M, c); H = np.maximum(H, c * (.75 + .2 * np.clip(1 - np.abs(cor - 205) / 9, 0, 1)))
    ring = np.hypot(xx - CW / 2, yy - CH / 2 + 20); E = np.zeros_like(H)
    if kind == 'curse': lay(E, dm, CW / 2, CH / 2 + 10, 980)
    elif kind == 'survivor': pass
    else:
        f, h, tn = {'necromancer': ('classweap/staff.nif', 1050, -28), 'battlemage': ('classweap/wand.nif', 1050, -28), 'alchemist': ('classweap/sickle.nif', 900, -28), 'doomcaller': ('classweap/doomblade.nif', 1080, -28)}[kind]
        lay(E, silhouette(f), CW / 2, CH / 2, h, tn)
    if kind == 'survivor':   # (worn: the altar's ring of runes pressed into it)
        s = stone[372 * 5 - 152 * 5:372 * 5 + 152 * 5, 635 * 5 - 152 * 5:635 * 5 + 152 * 5]; q = cv2.resize(s, (900, 900)); y, x = CH // 2 - 450, CW // 2 - 450; gy, gx = np.mgrid[-450:450, -450:450]; H[y:y + 900, x:x + 900] = -.6 * q * (np.hypot(gy, gx) < 436)
    dist = cv2.distanceTransform((E > .5).astype(np.uint8), cv2.DIST_L2, 5); H = np.where(E > .5, .55 + .45 * np.sqrt(np.clip(dist / 26, 0, 1)), H); M = np.maximum(M, E)
    n = cv2.resize(RNG.normal(0, 1, (CH // 90, CW // 90)).astype(np.float32), (CW, CH), interpolation=cv2.INTER_CUBIC); H += .05 * n
    return H, M, E
def book(kind, at, turn, dark, light, met, glow=None, art=None):
    H, M, E = cover(kind, *art[:2]); cv2.imwrite(str(W / f'{kind}_m.png'), (np.clip(M, 0, 1) * 255).astype(np.uint8)); cv2.imwrite(str(W / f'{kind}_e.png'), (np.clip(E, 0, 1) * 255).astype(np.uint8))
    w, h, t = 14., 19.6, 3.4; piv = bpy.data.objects.new('p', None); bpy.context.scene.collection.objects.link(piv)
    k = leather('l_' + kind, dark, light, 13.); uv = k.n('TexCoord').outputs['UV']; mk = k.img(W / f'{kind}_m.png', True); k.l(uv, mk.inputs[0]); mask = mk.outputs['Color']
    wr = k.noise(1.6, 8, .7); mc = k.mix(k.ramp(wr, (.38, 1.), (.6, 0.)), met, tuple(v * .25 for v in met))
    a = {q: k.b.inputs[q].links[0].from_socket for q in ('Base Color', 'Roughness')}
    k.set('Base Color', k.mix(mask, a['Base Color'], mc)); k.set('Metallic', mask); k.set('Roughness', k.mix(mask, a['Roughness'], k.ramp(wr, (.3, .6), (.7, .3))))
    if glow:   # (the curse's green down in the seam round the dragon)
        ed = cv2.GaussianBlur((E > .4).astype(np.float32), (0, 0), 9) * (E < .5); cv2.imwrite(str(W / f'{kind}_g.png'), (np.clip(ed * 1.5, 0, 1) * 255).astype(np.uint8))
        g = k.img(W / f'{kind}_g.png', True); k.l(uv, g.inputs[0]); k.set('Emission Color', glow); k.set('Emission Strength', k.math('MULTIPLY', k.math('POWER', g.outputs['Color'], 1.6), 5.))
    nx, ny = 700, 980; X, Y = np.meshgrid(np.linspace(0, 1, nx), np.linspace(0, 1, ny)); h_ = cv2.resize(H, (nx, ny), interpolation=cv2.INTER_AREA)[::-1]
    ed = np.minimum(np.minimum(X, 1 - X) * w, np.minimum(Y, 1 - Y) * h); z = h_ * .22 - .16 * np.clip(1 - ed / .25, 0, 1) ** 2; V = np.stack([(X - .5) * w, (Y - .5) * h, z + t / 2 + .36], -1).reshape(-1, 3)
    i = np.arange(nx * ny).reshape(ny, nx); F = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); f = mesh('front', V, F, np.stack([X, Y], -1).reshape(-1, 2), k.m); f.parent = piv
    pl = leather('p_' + kind, dark, light, 13.)
    def box(sz, loc, mat, bev):
        bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o = bpy.context.object; o.scale = sz; bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); o.data.materials.append(mat); b = o.modifiers.new('b', 'BEVEL'); b.width = bev; b.segments = 5; o.data.shade_smooth(); o.parent = piv; return o
    for s in (1, -1): box((w, h, .34), (0, 0, s * (t / 2)), pl.m, .12)
    pg = N('page'); c = pg.n('TexCoord').outputs['Object']; mp = pg.n('Mapping'); mp.inputs['Scale'].default_value = (.25, .25, 14); pg.l(c, mp.inputs[0]); ln = pg.noise(1.4, 6, .8, mp.outputs[0])
    pg.set('Base Color', pg.mix(pg.ramp(ln, (.35, 0.), (.65, 1.)), (.20, .135, .07), (.55, .43, .27))); pg.set('Roughness', .9); pg.set('Normal', pg.bump(ln, .8, .12)); box((w - .9, h - .8, t - .25), (.1, 0, 0), pg.m, .05)
    # the spine: a rounded back with raised bands
    A = np.linspace(math.pi / 2, 3 * math.pi / 2, 40); ys = np.linspace(-h / 2, h / 2, 260); r0 = t / 2 + .2; bd = sum(np.exp(-((ys - q * h) / .27) ** 4) for q in (-.33, -.11, .11, .33)); V = np.array([[-w / 2 + .05 + math.cos(a) * (r0 * .62 + .2 * b), y, math.sin(a) * (r0 + .0 * b)] for y, b in zip(ys, bd) for a in A])
    i = np.arange(len(V)).reshape(260, 40); F = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); s = mesh('spine', V, F, None, pl.m); s.parent = piv
    piv.location = at; piv.rotation_euler = [math.radians(v) for v in turn]; return piv
def page(at, turn, stone, up, seed):
    """a rubbing of an altar's stone on old paper: charcoal over what stands up, the carving left pale, its edges torn"""
    r = np.random.default_rng(seed); x0, x1, y0, y1 = [v * 5 for v in (420, 850, 30, 700)]; c = stone[y0:y1, x0:x1]; g = up[y0:y1, x0:x1].mean(-1) / 255; g = np.clip((g - cv2.GaussianBlur(g, (0, 0), 60)) * 3.2 + .5, 0, 1); h, w = c.shape
    fb = lambda s: cv2.resize(r.normal(0, 1, (max(2, h // s), max(2, w // s))).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)
    gr = r.normal(0, 1, (h, w)).astype(np.float32); gr = cv2.GaussianBlur(gr, (0, 0), 1.6) * 3; yy, xx = np.mgrid[0:h, 0:w]; st = np.sin((xx * .5 + yy * .86) / 34 + fb(260) * 1.4) * .10
    rub = np.clip(.62 + .55 * (g - .5) + .13 * gr + .16 * fb(300) + st, 0, 1) * (1 - .93 * cv2.GaussianBlur(c, (0, 0), 2)); ed = np.minimum(np.minimum(xx, w - xx), np.minimum(yy, h - yy)); rub *= np.clip((ed + 60 * fb(200) - 120) / 190, 0, 1)
    pap = np.array([.36, .53, .68])[None, None] * (1 + .05 * fb(120) + .03 * fb(9) + .02 * gr)[..., None]; pap *= (1 - .5 * np.clip(1 - ed / 150, 0, 1) ** 2 * np.array([1, .85, .7]))[...]if False else (1 - (.45 * np.clip(1 - ed / 170, 0, 1) ** 2)[..., None])
    col = pap * (1 - .9 * rub[..., None]) + np.array([.035, .033, .032]) * .9 * rub[..., None]; tear = ((ed + 16 * fb(70) + 9 * fb(18) + 5 * fb(7)) > 30).astype(np.float32); tear *= ((xx + yy * .8 + 40 * fb(60) + 12 * fb(12)) > 520)
    cv2.imwrite(str(W / f'pg{seed}.png'), (np.clip(np.dstack([col, tear]), 0, 1) * 255).astype(np.uint8)); k = N(f'pg{seed}'); t = k.img(W / f'pg{seed}.png'); k.set('Base Color', t.outputs['Color']); k.set('Alpha', t.outputs['Alpha']); k.set('Roughness', .88); k.set('Normal', k.bump(k.noise(2.2, 9, .75), .35, .12))
    nx, ny = 90, 140; X, Y = np.meshgrid(np.linspace(-.5, .5, nx), np.linspace(-.5, .5, ny)); Z = .5 * np.sin(X * 5 + 1) * (Y + .3) + 2.2 * np.clip(Y - .22, 0, 1) ** 2 * 6 + 1.8 * np.clip(X - .25, 0, 1) ** 2 * 6 + .10 * np.sin(Y * 21) * (np.abs(X) < 9)
    i = np.arange(nx * ny).reshape(ny, nx); F = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); o = mesh('page', np.stack([X * 13.2, Y * 20.5, Z], -1).reshape(-1, 3), F, np.stack([X + .5, Y + .5], -1).reshape(-1, 2), k.m); o.location = at; o.rotation_euler = [math.radians(v) for v in turn]
def books():
    art = dragon_mask(); sc = fresh((2400, 1200)); up = 78
    book('curse', (-34, 0, 0), (up, 0, 24), (.006, .006, .007), (.030, .030, .032), (.20, .21, .20), (.10, 1., .30), art)
    book('survivor', (-12.5, 0, 0), (up, 0, 24), (.040, .018, .008), (.17, .085, .040), (.3, .25, .18), None, art)
    page((10, 0, 0), (up, 0, 14), art[1], art[2], 3); page((28, 5, .5), (up, 5, -8), art[1], art[2], 4)
    area((-40, -60, 55), (-5, 0, 0), 30, 60000, (1, .95, .88)); area((50, 30, 40), (0, 0, 0), 26, 42000, (.75, .86, 1)); area((30, -70, 5), (0, 0, 0), 40, 20000)
    camera((-3, -150, 18), (-3, 0, 0), 62); render('books_main.png')
    sc = fresh((2400, 1200))
    for i, (n, d, l, m) in enumerate((('necromancer', (.018, .007, .032), (.085, .035, .14), (.55, .52, .44)), ('battlemage', (.006, .012, .040), (.028, .055, .16), (.55, .60, .68)),
                                   ('alchemist', (.008, .024, .010), (.035, .095, .040), (.60, .42, .17)), ('doomcaller', (.010, .010, .012), (.050, .048, .052), (.33, .12, .08)))):
        book(n, (-34.5 + 21.7 * i, 0, 0), (up, 0, 24), d, l, m, None, art)
    area((-40, -60, 55), (-5, 0, 0), 30, 60000, (1, .95, .88)); area((50, 30, 40), (0, 0, 0), 26, 42000, (.75, .86, 1)); area((30, -70, 5), (0, 0, 0), 40, 20000)
    camera((-3, -150, 18), (-3, 0, 0), 62); render('books_classes.png')

def cloak(bake=False):
    """a full cloak hung from the shoulders by a real cloth simulation; charred wool, its torn hem and holes smouldering"""
    dm, _, _ = dragon_mask(); sc = fresh((1100, 1500)); sc.frame_start, sc.frame_end = 1, 90
    nx, ny = 230, 260; U = np.linspace(-1, 1, nx); T = np.linspace(0, 1, ny); V = []
    for t in T:
        for u in U:
            a = u * math.radians(158) + math.pi / 2; r = 9.5 + 26 * min(t / .20, 1) ** .8 + 20 * t; fold = 1 + .055 * math.sin(u * 34 + 2 * math.sin(t * 3)) * min(1, t * 3)
            V.append((math.cos(a) * r * 1.12 * fold, math.sin(a) * r * .78 * fold, 74 - 116 * t + 4 * min(t / .1, 1) * math.cos(a) ** 2))
    i = np.arange(nx * ny).reshape(ny, nx); F = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); X, Y = np.meshgrid((U + 1) / 2, T)
    k = N('wool'); uv = k.n('TexCoord').outputs['UV']; sp = k.n('SeparateXYZ'); k.l(uv, sp.inputs[0]); mp = k.n('Mapping'); mp.inputs['Scale'].default_value = (2.4, 1.25, 1); k.l(uv, mp.inputs[0]); co = mp.outputs[0]
    # how far each thread is from what has burnt away: the hem from below, the two front edges, a few holes
    hem = k.math('SUBTRACT', .955, sp.outputs[1]); side = k.math('SUBTRACT', .5, k.math('ABSOLUTE', k.math('SUBTRACT', sp.outputs[0], .5))); side = k.math('ADD', k.math('MULTIPLY', side, 1.5), k.math('MULTIPLY', k.math('SUBTRACT', 1., sp.outputs[1]), .10))
    big = k.math('SUBTRACT', k.noise(3.2, 3, .5, co), .5); fine = k.math('SUBTRACT', k.noise(17, 8, .72, co), .5); hole = k.math('SUBTRACT', .69, k.noise(5.1, 2, .4, co)); hole = k.math('ADD', hole, k.math('MULTIPLY', k.math('SUBTRACT', .82, sp.outputs[1]), .75, clamp=True))
    d = k.math('SMOOTH_MIN', k.math('ADD', hem, k.math('MULTIPLY', big, .42)), side, .04); d = k.math('SMOOTH_MIN', d, hole, .03); d = k.math('ADD', d, k.math('MULTIPLY', fine, .075))
    k.set('Alpha', k.math('GREATER_THAN', d, .0)); flick = k.noise(26, 5, .7, co); em = k.math('MULTIPLY', k.ramp(d, (0., 1.), (.005, .5), (.014, 0.)), k.ramp(flick, (.36, .10), (.62, 1.)))
    col = k.ramp(k.math('DIVIDE', d, .014), (0., (1., .50, .10)), (.35, (1., .16, .015)), (1., (.35, .015, .0))); k.set('Emission Color', col); k.set('Emission Strength', k.math('MULTIPLY', em, 5.))
    we = k.n('TexWave'); we.inputs['Scale'].default_value = 62; k.l(co, we.inputs[0]); w2 = k.n('TexWave', bands_direction='Y'); w2.inputs['Scale'].default_value = 62; k.l(co, w2.inputs[0]); weave = k.math('MULTIPLY', we.outputs[1], w2.outputs[1]); dye = k.noise(5, 7, .65, co)
    wool = k.mix(k.ramp(dye, (.3, 0.), (.7, 1.)), (.020, .012, .010), (.070, .030, .020)); wool = k.mix(k.ramp(d, (.02, 1.), (.16, 0.)), wool, (.006, .005, .005)); k.set('Base Color', wool); k.set('Roughness', .92); k.set('Sheen Weight', .35); k.set('Sheen Roughness', .5)
    k.set('Normal', k.bump(weave, .35, .08, k.bump(k.noise(11, 8, .7, co), .35, .35)))
    o = mesh('cloak', V, F, np.stack([X, Y], -1).reshape(-1, 2), k.m); g = o.vertex_groups.new(name='pin'); g.add([int(q) for q in i[:7].ravel()], 1., 'REPLACE')
    # who wears it, for the cloth to hang on - never drawn
    for loc, s in (((0, 0, 62), (24, 12, 10)), ((-17, 0, 60), (9, 10, 9)), ((17, 0, 60), (9, 10, 9)), ((0, 0, 35), (18, 12, 34)), ((0, 0, -5), (17, 12, 40))):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, location=loc); q = bpy.context.object; q.scale = s; q.hide_render = True; q.modifiers.new('c', 'COLLISION'); q.collision.thickness_outer = .6
    c = o.modifiers.new('cloth', 'CLOTH'); s = c.settings; s.quality = 7; s.mass = .35; s.tension_stiffness = 120; s.compression_stiffness = 60; s.shear_stiffness = 30; s.bending_stiffness = 2.; s.quality = 14; s.air_damping = 2.; s.vertex_group_mass = 'pin'; s.effector_weights.gravity = 4.
    c.collision_settings.distance_min = .5; c.collision_settings.use_self_collision = False; c.point_cache.frame_start, c.point_cache.frame_end = 1, 90
    for f in range(1, 91): sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get(); em_ = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data = em_
    if bake: o.data.shade_smooth()
    else: su = o.modifiers.new('s', 'SUBSURF'); su.levels = su.render_levels = 1; so = o.modifiers.new('t', 'SOLIDIFY'); so.thickness = .35; o.data.shade_smooth(); P = np.array([v.co[:] for v in em_.vertices])
    if bake: P = np.array([v.co[:] for v in em_.vertices])
    print('hung', P.min(0), P.max(0), flush=True)
    # the clasp: our dragon in old bronze, on a disc at the throat, chained to both edges
    br = metal('bronze', (.42, .26, .12), .9); hi = metal('dragon', (.95, .66, .30), .5, .20); lo = metal('field', (.050, .036, .024), .9, .55); n = 900; pad = 80; ph = max(pad, pad + (dm.shape[0] - dm.shape[1]) // 2)
    q = cv2.resize(cv2.copyMakeBorder(dm, pad, pad, ph, ph, cv2.BORDER_CONSTANT), (n, n)); q = cv2.GaussianBlur(q, (0, 0), 2.2); yy, xx = np.mgrid[0:n, 0:n] / (n - 1.) * 2 - 1; r = np.hypot(xx, yy); yy = yy * 1.12; xx = xx * 1.12; R_ = np.hypot(xx, yy)
    dd = cv2.GaussianBlur(cv2.distanceTransform((q > .5).astype(np.uint8), cv2.DIST_L2, 5), (0, 0), 1.5); z = np.where(q > .5, .28 + .42 * np.sqrt(np.clip(dd / 26, 0, 1)), 0) + .55 * np.exp(-((R_ - 1.04) / .045) ** 2) + .16 * np.exp(-((R_ - .93) / .015) ** 2)
    ed = [min((P[i[row, c]] for row in range(3, 40)), key=lambda v: abs(v[2] - (P[i[3, 0]][2] - 3.8))) for c in (0, -1)]; ed.sort(key=lambda v: v[0]); y0 = float(ed[0][1] + ed[1][1]) / 2 - 1.2; zc = float(ed[0][2] + ed[1][2]) / 2 - .3; S_ = 4.0
    i2 = np.arange(n * n).reshape(n, n); ok = R_ < 1.10; Fk = np.stack([i2[:-1, :-1], i2[1:, :-1], i2[1:, 1:], i2[:-1, 1:]], -1).reshape(-1, 4); Fk = Fk[ok.ravel()[Fk].all(1)]; VV = np.stack([xx * S_, y0 - 1.0 - z, zc - yy * S_], -1).reshape(-1, 3)
    isd = (q > .5).ravel()[Fk].any(1); rim = (R_ > .91).ravel()[Fk].any(1)
    for nm, sel, mt in (('dragon', isd, hi), ('rim', rim & ~isd, br), ('field', ~isd & ~rim, lo)):
        f = Fk[sel]; u, inv = np.unique(f, return_inverse=True); mesh(nm, VV[u], inv.reshape(-1, 4), None, mt.m)
    bpy.ops.mesh.primitive_cylinder_add(radius=S_ * 1.09, depth=.9, vertices=128, location=(0, y0 - .47, zc), rotation=(math.pi / 2, 0, 0)); bpy.context.object.data.materials.append(br.m)
    # the chain: every link through the next, from an eye on the disc's side to a ring sewn through each edge of the cloth
    from mathutils import Matrix
    def link(pt, dr, roll, L=1.3, r=.58, w=.15):
        dr = Vector(dr).normalized(); u = dr.cross(Vector((0, 1, 0))).normalized(); v = dr.cross(u); M = Matrix((dr, u, v)).transposed().to_4x4()
        bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=w, major_segments=32, minor_segments=12); o = bpy.context.object; o.matrix_world = Matrix.Translation(Vector(pt)) @ M @ Matrix.Rotation(roll, 4, 'X') @ Matrix.Diagonal((L, 1, 1, 1)); o.data.shade_smooth(); o.data.materials.append(br.m)
    for sd, e in ((-1, ed[0]), (1, ed[1])):
        a = np.array([sd * S_ * 1.12, y0 - .6, zc]); b = np.array(e) + [sd * .9, -.45, 0]; ln = float(np.linalg.norm(b - a)); m = max(2, math.ceil(ln / 1.12)); pt = lambda t: a + (b - a) * t - np.array([0, 0, .16 * ln * 4 * t * (1 - t)]); print('chain', sd, round(ln, 2), m, flush=True)
        for j in range(m + 1): t = j / m; link(pt(t), pt(min(1, t + .02)) - pt(max(0, t - .02)), math.pi / 2 * (j % 2))
    if bake: return o, P, i
    # sparks coming off the burning edges
    sk = N('spark'); sk.set('Base Color', (0., 0., 0.)); sk.set('Emission Color', (1., .30, .05)); sk.set('Emission Strength', 6.); low = P[P[:, 2] < P[:, 2].min() + 26]
    for j in range(70):
        p = low[RNG.integers(len(low))] + RNG.normal(0, 2.5, 3) + [0, 0, RNG.exponential(14)]; bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=float(RNG.uniform(.10, .26)), location=p); bpy.context.object.scale = (1, 1, float(RNG.uniform(1, 2.4))); bpy.context.object.data.materials.append(sk.m)
    area((-110, -170, 130), (0, 0, 20), 80, 5.5e5, (1, .95, .88)); area((130, 90, 110), (0, 0, 20), 60, 7e5, (.72, .84, 1)); area((90, -160, 0), (0, 0, 10), 90, 1.5e5)
    mid = (0, 0, float(P[:, 2].min() + P[:, 2].max()) / 2)
    for nme, a in (('front', -14), ('back', 158)):
        a = math.radians(a); D = float(P[:, 2].max() - P[:, 2].min()) * 2.75; camera((math.sin(a) * D, -math.cos(a) * D, mid[2] + 26), mid, 82); render(f'cloak_{nme}.png')
    a = math.radians(-20); camera((math.sin(a) * 125, -math.cos(a) * 125, P[:, 2].min() + 20), (-14, -8, P[:, 2].min() + 14), 70); render('cloak_hem.png'); camera((-14, -100, zc + 12), (0, y0, zc), 130); render('cloak_clasp.png')
if __name__ == '__main__': globals()[sys.argv[1]]()
