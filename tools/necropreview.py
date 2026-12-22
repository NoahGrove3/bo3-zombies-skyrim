"""The Necromancer's look reels (tools/blendlook.py's way: the game's own models in Blender, the same masks, boxes, rates and sizes the
game's shells and particle systems are written with).

    python3 tools/necropreview.py scythe       build/blendlook/scythe_reel.mp4      its four tiers
    python3 tools/necropreview.py greatblade   build/blendlook/greatblade_reel.mp4  the soul cage at rest and in a fight
    python3 tools/necropreview.py attack       build/blendlook/greatblade_attack.mp4  a light swing's thrown wisps, the heavy's Shadow Cleave
"""
import json, math, os, pathlib, sys
import numpy as np, cv2
from PIL import Image
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import blendlook as B
WORK = ROOT / 'build/necrolook'; MESH = ROOT / 'assets/fx/Meshes/CurseOfAlduin'
VIOLET, DEEP, PALE = (0.62, 0.22, 1.0), (0.38, 0.10, 0.85), (0.80, 0.55, 1.0)


def systems(tag, when=None):
    out = []
    for s in json.loads((WORK / f'{tag}_psys.json').read_text()):
        if when and f'_{when}_' not in s['name']: continue
        c, ax, half = B.box_of(np.array(s['P'])); s = dict(s, c=c, ax=ax, half=half, kind=s['kit'], decl=(s['decl'] or (0, 0))[0]); s.pop('P'); out.append(s)
    return out


def scythe():
    m = np.load(WORK / 'staff_masks.npz'); work = B.OUT / 'scythe'; os.environ['FOCUS'] = '56,66'
    if not (work / 'clip.npy').exists() or os.environ.get('REDO'):
        B.render_passes('scythe', MESH / 'classweap/staff.nif', {'glow': (m['glow'], 'staff_d'), 'edge': (m['edge'], 'staff_d')})
    clip = np.load(work / 'clip.npy'); idle = systems('staff', 'i'); G = (1.5, (2.8, 0.15, 1.25)); E = (1.5, (3.6, 0.75, 1.25)); fr, ca = [], {}
    for i, (t, sub, lay, sy) in enumerate((('Base', 'just the weapon', {}, None), ('Tier I', 'runes, cracks and skull eyes pulse violet', {'glow': G}, None),
            ('Tier II', '+ dark violet mist and particles from the runes and cracks', {'glow': G}, idle), ('Legendary', '+ the blade edge glows violet', {'glow': G, 'edge': E}, idle))):
        B.compose(work, lay, {k: VIOLET for k in lay}, B.simulate(sy, B.FRAMES, seed=11 + i) if sy else None, clip, 0.0, f"Necromancer's Scythe - {t}", sub, fr, ca)
    B.write_reel(fr, B.OUT / 'scythe_reel.mp4'); print('reel scythe')


def soul_tile():
    c = np.array(Image.open(ROOT / 'build/skytex/cloud.png').convert('L')).astype(np.float32) / 255
    x = np.linspace(0, 1, 256); w = np.clip((x - 0.30) / 0.45, 0, 1) ** 1.5
    return c, np.interp(c, x, w)


def greatblade():
    m = np.load(WORK / 'soulcaller_masks.npz'); glow, cage = m['glow'].astype(np.float32), m['cage'].astype(np.float32); work = B.OUT / 'greatblade'; os.environ['FOCUS'] = '46,96'
    tile = soul_tile()[1]; h, w = tile.shape; H, Wd = cage.shape; yy, xx = np.mgrid[0:H, 0:Wd]
    # the sheet in the blade's units: 120 long over its height, 28 across its width - the tile repeats every 13 and 22 of them
    U = (xx / Wd * 28.0 / 13.0 * w); Vv = ((1 - yy / H) * 120.0 / 22.0 * h)
    def soul(f): return cage * tile[((Vv - f / B.FPS / 5.5 * h).astype(int)) % h, U.astype(int) % w]
    if not (work / 'clip.npy').exists() or os.environ.get('REDO'):
        B.render_passes('greatblade', MESH / 'classweap/soulcaller.nif', {'glow': (glow, 'soulcaller_d'), 'cage': (cage, 'soulcaller_d'), 'soul': (soul, 'soulcaller_d')})
    clip = np.load(work / 'clip.npy'); fr, ca = [], {}
    lay = {'glow': (1.7, (3.2, 0.35, 1.3)), 'cage': (0.9, (4.6, 0.55, 1.15)), 'soul': (1.7, (0, 1, 1))}; tint = {'glow': VIOLET, 'cage': DEEP, 'soul': (0.70, 0.36, 1.0)}
    for i, (t, sub, sy) in enumerate((('at rest', 'souls caged between the ribs, wisps slipping out', systems('soulcaller', 'i')), ('in a fight', 'more wisps escape', systems('soulcaller')))):
        B.compose(work, lay, tint, B.simulate(sy, B.FRAMES, seed=21 + i), clip, 0.0, f"Bonelord's Greatblade - {t}", sub, fr, ca)
    B.write_reel(fr, B.OUT / 'greatblade_reel.mp4'); print('reel greatblade')


# ------------------------------------------------------------------ the attack
RATE = 90   # (steps a second: shown at real speed, every third, then a third as fast)


def shapes(job):
    out, cur = {}, None
    for ln in open(job):
        q = ln.split()
        if not q: continue
        if q[0] == 'shape': cur = out.setdefault(q[1], dict(v=[], t=[], o=dict(k.split('=', 1) for k in q[2:] if '=' in k)))
        elif q[0] == 'v': cur['v'].append([float(x) for x in q[1:]])
        elif q[0] == 't': cur['t'].append([int(x) for x in q[1:]])
    return out


def attack():
    import bpy, blendturn as BT
    from mathutils import Matrix, Vector
    m = np.load(WORK / 'soulcaller_masks.npz'); BT.RES = 720; BT.SPP = 10; BT.OUT = B.OUT; os.environ.pop('FOCUS', None)
    piv, work = BT.scene_for('greatblade_attack', 'classweap/soulcaller.nif'); sc = bpy.context.scene; W_, H_ = 960, 540
    sc.render.resolution_x, sc.render.resolution_y = W_, H_; sc.cycles.samples = 8; sc.cycles.transparent_max_bounces = 96
    parts = [o for o in sc.objects if o.type == 'MESH']
    g = m['glow'].astype(np.float32)[..., None] * np.array(VIOLET) * 1.6 + (m['cage'].astype(np.float32) * (0.22 + 0.75 * cv2.resize(np.tile(soul_tile()[1], (4, 2)), m['cage'].shape[::-1])))[..., None] * np.array(VIOLET) * 0.8
    Image.fromarray((np.clip(g, 0, 1) * 255).astype(np.uint8)).save(work / 'emit.png'); im = bpy.data.images.load(str(work / 'emit.png'))
    for o in parts:
        for s in o.material_slots:
            nt = s.material.node_tree if s.material else None
            if nt and any(n.type == 'TEX_IMAGE' and n.image and 'soulcaller_d' in n.image.filepath for n in nt.nodes):
                t = nt.nodes.new('ShaderNodeTexImage'); t.image = im; b = nt.nodes['Principled BSDF']; nt.links.new(t.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 1.6
        o.parent = None
    # night ground and four stand-ins for the dead, to show the size of it (130 units tall, as they are)
    def mat(name, c, r=0.9):
        q = bpy.data.materials.new(name); q.use_nodes = True; b = q.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = r; return q
    bpy.ops.mesh.primitive_plane_add(size=4000, location=(0, 1200, 0)); bpy.context.active_object.data.materials.append(mat('ground', (0.05, 0.055, 0.05)))
    gm = mat('dummy', (0.10, 0.10, 0.11))
    for x, y in ((-170, 560), (-40, 640), (110, 520), (230, 690)):
        bpy.ops.mesh.primitive_cylinder_add(radius=17, depth=95, location=(x, y, 47)); bpy.context.active_object.data.materials.append(gm)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=13, location=(x, y, 112)); bpy.context.active_object.data.materials.append(gm)
    cam = sc.camera; cam.data.lens = 22; cam.location = (0, -40, 128); cam.rotation_euler = (math.radians(84), 0, 0)
    cam.data.clip_end = 5000
    # the cleave: its own shapes, as the game has them
    cl, tile = [], str(ROOT / 'build/skytex/cloud.png'); ob = bpy.data.objects.new('cleave', None); sc.collection.objects.link(ob)
    def wave(job, scale_col):
        out = []
        for nm, s in shapes(job).items():
            v = np.array(s['v']); me = bpy.data.meshes.new(nm); me.from_pydata(v[:, :3].tolist(), [], s['t']); uv = me.uv_layers.new()
            for l in me.loops: uv.data[l.index].uv = v[l.vertex_index, 3:5]
            at = me.color_attributes.new('a', 'FLOAT_COLOR', 'POINT')
            for i, a in enumerate(v[:, 8]): at.data[i].color = (a, a, a, 1)
            q = bpy.data.materials.new(nm); q.use_nodes = True; nt = q.node_tree; N = nt.nodes; Lk = nt.links.new
            for n in list(N): N.remove(n)
            o_ = N.new('ShaderNodeOutputMaterial'); em = N.new('ShaderNodeEmission'); tr = N.new('ShaderNodeBsdfTransparent'); ad = N.new('ShaderNodeAddShader'); va = N.new('ShaderNodeVertexColor'); va.layer_name = 'a'
            mu = N.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.name = 'k'; mu.inputs[1].default_value = float(s['o']['scale']) * scale_col; Lk(va.outputs['Color'], mu.inputs[0])
            if 'palette' in s['o']:
                tc = N.new('ShaderNodeUVMap'); mp = N.new('ShaderNodeMapping'); mp.name = 'map'; ti = N.new('ShaderNodeTexImage'); ti.image = bpy.data.images.load(tile, check_existing=True); ti.image.colorspace_settings.name = 'Non-Color'
                rp = N.new('ShaderNodeValToRGB'); e = rp.color_ramp.elements; e[0].position = 0.34; e[0].color = (0, 0, 0, 1); e[1].position = 0.75; e[1].color = (*[c ** 1.6 for c in VIOLET], 1); x = e.new(1.0); x.color = (*[c ** 1.6 for c in PALE], 1)
                Lk(tc.outputs['UV'], mp.inputs['Vector']); Lk(mp.outputs['Vector'], ti.inputs['Vector']); Lk(ti.outputs['Color'], rp.inputs['Fac']); Lk(rp.outputs['Color'], em.inputs['Color'])
            else: em.inputs['Color'].default_value = (*[float(c) for c in s['o']['color'].split(',')[:3]], 1)
            Lk(mu.outputs[0], em.inputs['Strength']); Lk(em.outputs[0], ad.inputs[0]); Lk(tr.outputs[0], ad.inputs[1]); Lk(ad.outputs[0], o_.inputs['Surface'])
            me.materials.append(q); x = bpy.data.objects.new(nm, me); sc.collection.objects.link(x); x.visible_shadow = False
            out.append((x, q, float(s['o'].get('uscroll', 0)), float(s['o'].get('vscroll', 0)), mu.inputs[1].default_value))
        return out
    cl = wave(WORK / 'cleave.job', 1.0); tl = [wave(WORK / 'cleave_trail.job', 1.0) for _ in range(12)]   # (the trail: the game lays one every 14 units and fades it over 0.3 s; here every third, three times as bright)
    ws = [wave(WORK / f'wisp{i % 3}.job', 1.0) for i in range(6)]   # (each burst its own copy: three shapes, six a swing)
    lit = bpy.data.lights.new('soul', 'POINT'); lit.color = VIOLET; lit.energy = 0; lo = bpy.data.objects.new('soul', lit); sc.collection.objects.link(lo); lit.shadow_soft_size = 60
    for l in bpy.data.lights:
        if l.type == 'SUN': l.energy *= 0.10 if l.name.startswith('rim') else 0.32
    sc.world.node_tree.nodes['Background'].inputs[1].default_value = 0.5
    hand = np.array([14.0, 34.0, 100.0]); ease = lambda t: t * t * (3 - 2 * t)
    def pose(t, heavy):
        """the blade's way at t (s): held up right, one cut across, down to the left, then back up"""
        a0, a1 = (62, -78) if not heavy else (76, -92); e0, e1 = (38, -8) if not heavy else (52, -14)
        k = 0.0 if t < 0.22 else ease(min(1, (t - 0.22) / 0.26)); az, elv = math.radians(a0 + (a1 - a0) * k), math.radians(e0 + (e1 - e0) * k)
        Y = np.array([math.sin(az) * math.cos(elv), math.cos(az) * math.cos(elv), math.sin(elv)]); Z = np.array([0, 0, 1.0]); X = np.cross(Y, Z); X /= np.linalg.norm(X)
        X2 = math.cos(0.9) * X + math.sin(0.9) * np.cross(X, Y) * -1; Z2 = np.cross(X2, Y)
        M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = X2, Y, Z2, hand; return M
    wis = systems('soul_wisps'); held = systems('soulcaller', 'i'); mo = systems('cleave'); fr = work / 'passes'; fr.mkdir(exist_ok=True); ca = {}; reel = []
    for heavy, title, sub in ((False, 'light swing', 'soul wisps thrown off the way the blade is going'), (True, 'heavy: Shadow Cleave', 'the same 10 m wave, now made of the caged souls')):
        n = int((1.25 if heavy else 1.1) * RATE); rng = np.random.default_rng(5); live = []; thrown = []; last = None; gap = 0; cnt = 0; imgs = []; dt = 1 / RATE
        for f in range(n):
            t = f * dt; M = pose(t, heavy)
            for o in parts: o.matrix_world = Matrix(M.tolist())
            tip, mid = (M @ [0, 82, 0, 1])[:3], (M @ [0, 48, 0, 1])[:3]; gap -= dt
            ct = t - 0.38 if heavy else -1; C = None; on = 0 <= ct and ct * 1500 < 700
            if on:
                gone = ct * 1500; q = gone / 700; grow = 0.32 + 0.83 * (1 - (1 - q) ** 2); fade = 1 - max(0, (q - .72) / .28); at = np.array([0, 40 + 120 + gone, 105.0])
                C = np.diag([grow, grow, grow, 1.0]); C[:3, 3] = at
                for x, mt, us, vs, k0 in cl:
                    x.matrix_world = Matrix(C.tolist()); mt.node_tree.nodes['k'].inputs[1].default_value = k0 * fade
                    if 'map' in mt.node_tree.nodes: mt.node_tree.nodes['map'].inputs['Location'].default_value = (ct / us if us else 0, ct / vs if vs else 0, 0)
                lo.location = at + [0, -30, 20]; lit.energy = 9e5 * fade
            else: lit.energy = 0
            for i, w in enumerate(tl):
                gb = ct * 1500 - (ct * 1500) % 42 - i * 42; age = ct - gb / 1500; vis = heavy and 0 < gb < 700 and age < 0.3
                for x, mt, us, vs, k0 in w:
                    x.hide_render = not vis
                    if vis:
                        q = gb / 700; g_ = 0.32 + 0.83 * (1 - (1 - q) ** 2); D = np.diag([g_, g_, g_, 1.0]); D[:3, 3] = (0, 160 + gb, 105); x.matrix_world = Matrix(D.tolist())
                        mt.node_tree.nodes['k'].inputs[1].default_value = k0 * 3 * 0.6 * (1 - age / .3) * (1 - max(0, (q - .72) / .28))
            for x, *_ in cl: x.hide_render = not on
            for i, w in enumerate(ws):
                q = next(((t - a, D) for a, D, k in thrown if k == i), None); vis = q is not None and q[0] < 0.5
                for x, mt, us, vs, k0 in w:
                    x.hide_render = not vis
                    if vis: u = q[0] / 0.5; sc_ = 0.3 + 0.7 * u; x.matrix_world = Matrix((q[1] @ np.diag([sc_, sc_, sc_, 1])).tolist()); mt.node_tree.nodes['k'].inputs[1].default_value = k0 * (1 - u); mt.node_tree.nodes['map'].inputs['Location'].default_value = (0, q[0] / vs, 0)
            # births: the held blade's own (in its space), the thrown bursts (in the world), the wave's (in the wave's space)
            def born(sy, frame, D, rate=1.0):
                for s in sy:
                    boost = 1.5 if s['kind'] == 'streak' else 4.0
                    for _ in range(rng.poisson(s['rate'] * boost * dt * rate)):
                        p = s['c'] + s['ax'] @ ((rng.random(3) * 2 - 1) * s['half']); d = np.array(s['axis'] or rng.normal(0, 1, 3), float); d = d / np.linalg.norm(d) + rng.normal(0, s['decl'], 3); d /= np.linalg.norm(d)
                        sz = max(.02, s['size'][0] + rng.uniform(-1, 1) * s['size'][1]) * (1.5 if s['kind'] == 'streak' else 3.75)
                        live.append([p, d * max(0, s['speed'][0] + rng.uniform(-1, 1) * s['speed'][1]), 0.0, max(.1, s['life'][0] + rng.uniform(-1, 1) * s['life'][1]), sz, s, frame, D])
            if f == 0:
                for s_ in B.simulate(held, 1, seed=3)[0]: live.append([s_[0], np.array([0, 1.5, 0]), rng.uniform(0, .8), 1.6, s_[1], s_[4], 'held', None])
            born(held, 'held', None, 0.25)
            if last is not None and 0.24 < t < 0.47 and gap <= 0 and cnt < 6:
                v = (tip - last) / np.linalg.norm(tip - last); v[2] += .15; v /= np.linalg.norm(v); up = np.array([0, 0, 1.0]); X = np.cross(v, up); X /= np.linalg.norm(X)
                D = np.eye(4); D[:3, 0], D[:3, 1], D[:3, 2], D[:3, 3] = X, v, np.cross(X, v), mid + (tip - mid) * (.15 + .85 * ((cnt * 3) % 5) / 4); live.extend([['burst', D, t]] if cnt % 2 == 0 else []); gap = .05
                r = rng.uniform(0, 6.28); R = np.eye(4); R[0, 0] = R[2, 2] = math.cos(r); R[0, 2] = math.sin(r); R[2, 0] = -R[0, 2]; thrown.append((t, D @ R, cnt)); cnt += 1
            for q in [q for q in live if isinstance(q[0], str)]:
                if t - q[2] < 0.13: born(wis, 'world', q[1])
            if on: born(mo, 'wave', None)
            last = tip
            bpy.context.view_layer.update(); P = np.array(cam.calc_matrix_camera(bpy.context.evaluated_depsgraph_get(), x=W_, y=H_)) @ np.array(cam.matrix_world.inverted())
            sc.render.filepath = str(fr / 'f.jpg'); (bpy.ops.render.render(write_still=True) if not os.environ.get('ONLY') or str(f) in os.environ['ONLY'].split(',') else None); img = cv2.imread(str(fr / 'f.jpg'))[:, :, ::-1].astype(np.float32) / 255; add = np.zeros_like(img); keep = []
            for q in live:
                if isinstance(q[0], str): keep.append(q); continue
                q[2] += dt
                if q[2] >= q[3]: continue
                q[1] = q[1] + np.array([0, 0, q[5]['grav']]) * dt * (0 if q[6] == 'held' else 1); q[0] = q[0] + q[1] * dt; keep.append(q)
                F = M if q[6] == 'held' else q[7] if q[6] == 'world' else C
                if F is None: continue
                s = q[5]; u = q[2] / q[3]; al = min(1, u / s['fade'][0]) * min(1, (1 - u) / s['fade'][1]) * s['alpha']; w = F @ [*q[0], 1]; c = P @ w
                if c[3] <= 8: continue
                x, y = (c[0] / c[3] * .5 + .5) * W_, (.5 - c[1] / c[3] * .5) * H_; size = q[4] * (s['scale'][0] + (s['scale'][1] - s['scale'][0]) * u); px = float(np.clip(size * P[0, 0] / c[3] * .5 * W_, 1, 60)); col = np.array(s['tint']) * s['hot'] * al
                if s['kind'] == 'streak':
                    b = P @ (F @ [*(q[0] - q[1] * .07), 1])
                    if b[3] > 8:
                        x2, y2 = (b[0] / b[3] * .5 + .5) * W_, (.5 - b[1] / b[3] * .5) * H_
                        if max(map(abs, (x, y, x2, y2))) < 4000: ln = np.zeros((H_, W_), np.uint8); cv2.line(ln, (int(x), int(y)), (int(x2), int(y2)), 255, max(1, int(px * .5)), cv2.LINE_AA); add += cv2.GaussianBlur(ln, (0, 0), 1.2)[..., None] / 255 * col * .55
                    continue
                spr = ca.setdefault((s['kind'], int(px * 2)), B.sprite(s['kind'], px)); k = spr.shape[0]; x0, y0 = int(x - k / 2), int(y - k / 2); xa, ya, xb, yb = max(0, x0), max(0, y0), min(W_, x0 + k), min(H_, y0 + k)
                if xa < xb and ya < yb: add[ya:yb, xa:xb] += spr[ya - y0:yb - y0, xa - x0:xb - x0, None] * col * (1 if s['kind'] == 'mote' else .55)
            live = keep; img = 1 - (1 - img) * np.exp(-add); imgs.append((np.clip(img, 0, 1) * 255).astype(np.uint8))
        if os.environ.get('ONLY'): [cv2.imwrite(f'/tmp/at_{int(heavy)}_{k}.png', imgs[int(k)][:, :, ::-1]) for k in os.environ['ONLY'].split(',')]
        for lab, step in (('real speed', 3), ('a third as fast', 1), ('real speed', 3)):
            reel += [B.label(i.copy(), f"Bonelord's Greatblade - {title}", f'{sub}  ({lab})') for i in imgs[::step]]
        print('segment', title, len(imgs), flush=True)
    B.write_reel(reel, B.OUT / 'greatblade_attack.mp4'); print('reel attack')


if __name__ == '__main__':
    for a in sys.argv[1:]: globals()[a]()
