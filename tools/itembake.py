"""The items he approved Dec 25 (18:24: the harness itself, the carved books, the torn altar pages) made into game models from the very scenes he saw (tools/itempreviews.py): every material baked
onto its own sheet - colour, relief, shine, and which of it is metal - and written as lit NIFs with their nearness over the card set.
    python3 tools/itembake.py harness | book <curse|survivor|necromancer|battlemage|alchemist|doomcaller> | page <0-9>"""
import math, pathlib, subprocess, sys
import numpy as np, cv2, bpy
from PIL import Image
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import itempreviews as P
from assets import write_dds_mips
ROOT = P.ROOT; W = ROOT / 'build/inv/bake'; W.mkdir(parents=True, exist_ok=True); T = '/home/claude/tools/'
MESH = ROOT / 'assets/fx/Meshes/CurseOfAlduin/items'; TEX = ROOT / 'assets/fx/Textures/CurseOfAlduin/items'; REL = 'textures\\CurseOfAlduin\\items\\'; CUBE = 'cubemaps\\ore_steel_e.dds'
for d in (MESH, TEX): d.mkdir(parents=True, exist_ok=True)

def only(o):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
def solid(o):
    """its modifiers made real"""
    only(o); m = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = m; return o
def unwrap(o, margin=.002):
    """a sheet of its own, nothing laid over anything else; the materials go on reading the one they were made with"""
    if not o.data.uv_layers: o.data.uv_layers.new(name='none')
    o.data.uv_layers[0].active_render = True
    n = o.data.uv_layers.new(name='sheet', do_init=False); o.data.uv_layers.active = n; only(o)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=margin, area_weight=.2); bpy.ops.object.mode_set(mode='OBJECT')
def bake(o, size, kind, spp=1, space='TANGENT'):
    """kind: a socket of the material (its own value, unlit), 'NORMAL' or 'AO' -> picture rows from the top, 0..1"""
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = spp; sc.cycles.use_denoising = False; w, h = size if isinstance(size, tuple) else (size, size)
    im = bpy.data.images.new('b', w, h, float_buffer=True, is_data=True); undo = []
    for m in {s.material for s in o.material_slots if s.material}:
        t = m.node_tree; n = t.nodes.new('ShaderNodeTexImage'); n.image = im; t.nodes.active = n; undo.append((t, n, None))
        if kind in ('NORMAL', 'AO'): continue
        b = next(q for q in t.nodes if q.type == 'BSDF_PRINCIPLED'); out = next(q for q in t.nodes if q.type == 'OUTPUT_MATERIAL'); e = t.nodes.new('ShaderNodeEmission'); s = b.inputs[kind]
        if s.links: t.links.new(s.links[0].from_socket, e.inputs[0])
        else: v = s.default_value; e.inputs[0].default_value = (v, v, v, 1) if isinstance(v, float) else tuple(v)
        old = out.inputs[0].links[0].from_socket; t.links.new(e.outputs[0], out.inputs[0]); undo[-1] = (t, n, (e, old, out))
    only(o); kw = dict(normal_space=space, normal_g='NEG_Y' if space == 'TANGENT' else 'POS_Y') if kind == 'NORMAL' else {}
    bpy.ops.object.bake(type=kind if kind in ('NORMAL', 'AO') else 'EMIT', margin=12, use_clear=True, **kw)
    a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(h, w, 4)[::-1, :, :3].copy(); bpy.data.images.remove(im)
    for t, n, x in undo:
        if x: t.links.new(x[1], x[2].inputs[0]); t.nodes.remove(x[0])
        t.nodes.remove(n)
    print('baked', o.name, kind, a.min().round(3), a.max().round(3), a.mean().round(3), flush=True); return a
def srgb(a): a = np.clip(a, 0, 1); return np.where(a < .0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - .055)
def u8(a): return (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)
def sheets(name, col, nor, rough, metal, ao=None, alpha=None, lift=1., dark=.65):
    """colour, relief (its alpha the shine) and the mask of what mirrors, as Skyrim reads them"""
    bare = rough[..., 0] <= .001   # (nothing was baked there: left at nought it shines like a mirror and bleeds in along the edges)
    if bare.any() and not bare.all(): rough = np.where(bare[..., None], .9, rough); col = np.where(bare[..., None], np.median(col[~bare], axis=0), col); nor = np.where(bare[..., None], np.float32([.5, .5, 1]), nor)
    if ao is not None: col = col * (1 - dark + dark * cv2.resize(cv2.GaussianBlur(ao, (0, 0), 1.2), col.shape[1::-1], interpolation=cv2.INTER_LINEAR))
    r, m = rough[..., :1], metal[..., :1]; d = u8(srgb(col * lift)); Image.fromarray(d).save(W / f'{name}_d.png')
    write_dds_mips(Image.fromarray(np.dstack([d, u8(alpha[..., 0])]) if alpha is not None else d), TEX / f'{name}_d.dds', 'DXT5' if alpha is not None else 'DXT1')
    n = nor / np.maximum(1e-6, 1); write_dds_mips(Image.fromarray(np.dstack([u8(n), u8(np.clip(1 - r, 0, 1) ** 1.6 * (.55 + .9 * m))])), TEX / f'{name}_n.dds', 'DXT5')
    if m.max() > .05:
        hue = np.clip(col / np.maximum(col.max(-1, keepdims=True), .02), 0, 1); k = u8(m * np.clip(1 - r, 0, 1) * 1.35 * (.45 + .55 * hue)); k = cv2.resize(k, (max(4, k.shape[1] // 2), max(4, k.shape[0] // 2)), interpolation=cv2.INTER_AREA)
        write_dds_mips(Image.fromarray(k), TEX / f'{name}_m.dds', 'DXT1')
def tris(o, uv='sheet', up=None):
    """corners joined where place, normal and sheet agree -> V N U T"""
    me = o.data; me.calc_loop_triangles(); L = me.loops; nl = len(L); vi = np.empty(nl, int); L.foreach_get('vertex_index', vi); co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); M = np.array(o.matrix_world); co = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    nn = np.empty(nl * 3, np.float32); me.corner_normals.foreach_get('vector', nn); nn = nn.reshape(-1, 3) @ np.linalg.inv(M[:3, :3]); nn /= np.linalg.norm(nn, axis=1, keepdims=True) + 1e-9; u = np.empty(nl * 2, np.float32); me.uv_layers[uv].data.foreach_get('uv', u); u = u.reshape(-1, 2) * [1, -1] + [0, 1]
    if up is not None: nn[:] = up
    k = np.c_[co[vi].round(4), nn.round(2), u.round(5)]; _, a, inv = np.unique(k, axis=0, return_index=True, return_inverse=True); t = np.empty(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get('loops', t); return co[vi][a], nn[a], u[a], inv.ravel()[t].reshape(-1, 3)
def nif(name, parts, near=1.5, extra=()):
    """parts: (shape, sheet, V, N, U, T, cut, metal's mirror 0..1)"""
    j = [f'out {MESH / name}.nif']
    for nm, sh, V, N, U, F, cut, mir in parts:
        assert len(V) < 65500 and len(F) < 65500, (nm, len(V), len(F)); print(name, nm, len(V), len(F))
        j.append(f'shape {nm} tex={REL}{sh}_d.dds ntex={REL}{sh}_n.dds blend=lit spec=1.0 gloss=60' + (' cut=1' if cut else ''))
        for v, n, u in zip(V, N, U): j.append('v %.4f %.4f %.4f %.5f %.5f' % (*v, *u)); j.append('n %.4f %.4f %.4f' % tuple(n))
        j += ['t %d %d %d' % tuple(t) for t in F]
    j += extra; (W / f'{name}.job').write_text('\n'.join(j) + '\n'); f = str(MESH / f'{name}.nif'); print(subprocess.run([T + 'fxwrite', str(W / f'{name}.job')], capture_output=True, text=True, check=True).stdout.strip())
    for nm, sh, *_, mir in parts:
        if mir: subprocess.run([T + 'envnif', f, f, f'{sh}_d', CUBE, f'{REL}{sh}_m.dds', str(mir)], check=True)
    subprocess.run([T + 'invfit', str(near), f], check=True); print(subprocess.run([T + 'meshaudit', f], capture_output=True, text=True).stdout.strip()[-200:])

def stood(V, N, deg):
    """turned to face whoever looks at its card, about its own middle"""
    from mathutils import Euler
    R = np.array(Euler([math.radians(v) for v in deg]).to_matrix()); V = V @ R.T; return V - (V.min(0) + V.max(0)) / 2, N @ R.T

def harness():
    o = solid(P.harness(True)); o.name = 'harness'; unwrap(o); S = 4096
    c = bake(o, S, 'Base Color'); r = bake(o, S, 'Roughness'); m = bake(o, S, 'Metallic'); n = bake(o, S, 'NORMAL'); a = bake(o, S // 4, 'AO', 48)
    sheets('harness', c, n, r, m, a, lift=1.7); V, N, U, F = tris(o); V, N = stood(V, N, (0, 0, 20)); nif('harness', [('Harness', 'harness', V, N, U, F, False, .55)])
KINDS = dict(curse=((.006, .006, .007), (.030, .030, .032), (.20, .21, .20), (.10, 1., .30)), survivor=((.040, .018, .008), (.17, .085, .040), (.3, .25, .18), None), necromancer=((.018, .007, .032), (.085, .035, .14), (.55, .52, .44), None),
             battlemage=((.006, .012, .040), (.028, .055, .16), (.55, .60, .68), None), alchemist=((.008, .024, .010), (.035, .095, .040), (.60, .42, .17), None), doomcaller=((.010, .010, .012), (.050, .048, .052), (.33, .12, .08), None))
def gentle(n, least=.45):
    """no point of a cover's relief turned further than it can be lit from the front: its very rim glinted white"""
    v = n * 2 - 1; v[..., 2] = np.maximum(v[..., 2], least); return v / np.linalg.norm(v, axis=-1, keepdims=True) * .5 + .5
def smooth_rims():
    for f in sorted(TEX.glob('book_*_n.dds')):
        if '_side' in f.name: continue
        a = np.asarray(Image.open(f).convert('RGBA')); m = a[..., :3].astype(np.float32) / 255; bad = float((m[..., 2] < .72).mean()); e = 14; al = a[..., 3].copy()
        for q in (al[:e], al[-e:], al[:, :e], al[:, -e:]): q[...] = np.minimum(q, 30)
        write_dds_mips(Image.fromarray(np.dstack([u8(gentle(m)), al])), f, 'DXT5'); print(f.name, round(bad, 4))
def book(kind):
    """the cover's carving on a sheet of its own over a coarser relief; the boards, spine and leaves on another"""
    art = P.dragon_mask(); P.fresh(); d, l, m, g = KINDS[kind]; P.book(kind, (0, 0, 0), (0, 0, 0), d, l, m, g, art); bpy.context.view_layer.update(); ob = [q for q in bpy.context.scene.objects if q.type == 'MESH']; f = next(q for q in ob if q.name.startswith('front'))
    S = 2048; c, r, k = (bake(f, S, q) for q in ('Base Color', 'Roughness', 'Metallic')); n = bake(f, S, 'NORMAL', space='OBJECT'); n[..., 1] = 1 - n[..., 1]; n = gentle(n); a = bake(f, S // 4, 'AO', 32); H = P.cover(kind, *art[:2])[0]; H = cv2.resize(H.astype(np.float32), (S, S), interpolation=cv2.INTER_AREA)
    c = c * np.clip(1 - 1.5 * (cv2.GaussianBlur(H, (0, 0), 14) - H), .4, 1.1)[..., None]   # (the shadow that lies down in the carving, which the picture's own light gave it)
    sheets(f'book_{kind}', c, n, r, k, a, lift=1.3)
    q = 7; nx, ny = 700, 980; X, Y = [np.unique(np.r_[0:n_:q, n_ - 1]) for n_ in (nx, ny)]; co = np.empty(nx * ny * 3, np.float32); f.data.vertices.foreach_get('co', co); V = co.reshape(ny, nx, 3)[np.ix_(Y, X)].reshape(-1, 3); u = np.stack(np.meshgrid(X / (nx - 1.), 1 - Y / (ny - 1.)), -1).reshape(-1, 2)
    i = np.arange(len(V)).reshape(len(Y), len(X)); t = np.r_[np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:]], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 3)]; lie = (84, 0, 22)
    rest = [solid(q_) for q_ in ob if q_ is not f]; bpy.ops.object.select_all(action='DESELECT')
    for o in rest: o.select_set(True)
    bpy.context.view_layer.objects.active = rest[0]; bpy.ops.object.join(); o = bpy.context.view_layer.objects.active; unwrap(o, .004); f.hide_render = False
    c, r = bake(o, S, 'Base Color'), bake(o, S, 'Roughness'); n = bake(o, S, 'NORMAL'); a = bake(o, S // 4, 'AO', 64); sheets(f'book_{kind}_side', c, n, r, r * 0, a, lift=1.3, dark=.3); V2, N2, U2, F2 = tris(o)
    A, B = stood(np.r_[V, V2], np.r_[np.tile([0, 0, 1.], (len(V), 1)), N2], lie); z = len(V); parts = [('Cover', f'book_{kind}', A[:z], B[:z], u, t, False, .55), ('Boards', f'book_{kind}_side', A[z:], B[z:], U2, F2, False, 0)]; extra = []
    if g:   # (the curse's green in the seam round the dragon: light laid over the carving)
        e = cv2.imread(str(P.W / f'{kind}_g.png'), 0).astype(np.float32) / 255; e = cv2.resize(e, (1024, 1024), interpolation=cv2.INTER_AREA) ** 1.6; write_dds_mips(Image.fromarray(u8(srgb(e[..., None] * np.array(g)))), TEX / f'book_{kind}_glow.dds', 'DXT1')
        G = A[:z] + B[:z] * .02; extra = [f'shape Glow tex={REL}book_{kind}_glow.dds color=1,1,1,1 scale=1.6 blend=add single=1'] + ['v %.4f %.4f %.4f %.5f %.5f' % (*v, *w) for v, w in zip(G, u)] + ['t %d %d %d' % tuple(x) for x in t]
    nif(f'book_{kind}', parts, extra=extra)
def page(i):
    art = P.dragon_mask(); P.fresh(); i = int(i); P.page((0, 0, 0), (0, 0, 0), art[1], art[2], 3 + i); o = next(q for q in bpy.context.scene.objects if q.type == 'MESH'); S = (1024, 2048)
    c, r, al = (bake(o, S, q) for q in ('Base Color', 'Roughness', 'Alpha')); n = bake(o, S, 'NORMAL'); sheets(f'page_{i}', c, n, r, r * 0, None, al, 1.25); V, N, U, F = tris(o, 'UV'); V, N = stood(V, N, (84, 0, 14)); nif(f'page_{i}', [('Page', f'page_{i}', V, N, U, F, True, 0)])
def cloak():
    """the approved cloak just as it hung in its picture, kept as numbers for tools/cloakgame.py, and its cloth baked on one 4096 sheet (its own cut: across, down)"""
    o, V, i = P.cloak(True); S = 4096; o.data.uv_layers[0].active_render = True
    c, r, al, ec, es = (bake(o, S, q) for q in ('Base Color', 'Roughness', 'Alpha', 'Emission Color', 'Emission Strength')); n = bake(o, S, 'NORMAL'); lit_ = np.clip(es / 5, 0, 1); sheets('cloak', c * (1 - lit_) + np.clip(ec, 0, 1) * lit_ * .5, n, r, r * 0, None, al, .8)
    write_dds_mips(Image.fromarray(u8(srgb(np.clip(ec * lit_ * 1.6, 0, 1) * (al > .5)))), TEX / 'cloak_glow.dds', 'DXT1'); D = {'V': V, 'i': i, 'uv': np.array([l.uv[:] for l in o.data.uv_layers[0].data])}
    # the clasp: everything hard, on a sheet of its own
    rest = [solid(q) for q in bpy.context.scene.objects if q.type == 'MESH' and q is not o and not q.hide_render]; bpy.ops.object.select_all(action='DESELECT')
    for q in rest: q.select_set(True)
    bpy.context.view_layer.objects.active = rest[0]; bpy.ops.object.join(); q = bpy.context.view_layer.objects.active; print('clasp', len(q.data.vertices), flush=True)
    if len(q.data.polygons) > 60000: solid(q); m = q.modifiers.new('d', 'DECIMATE'); m.ratio = 56000 / (2 * len(q.data.polygons)); solid(q)
    unwrap(q, .003); S = 2048; c, r, m = (bake(q, S, k) for k in ('Base Color', 'Roughness', 'Metallic')); n = bake(q, S, 'NORMAL'); a = bake(q, S // 4, 'AO', 32); sheets('clasp', c, n, r, m, a, lift=1.); cv, cn, cu, cf = tris(q)
    np.savez_compressed(W / 'cloak.npz', **D, cv=cv, cn=cn, cu=cu, cf=cf); print('kept', len(cv), len(cf))
if __name__ == '__main__': globals()[sys.argv[1]](*sys.argv[2:])
