"""The Battle-mage's look reels (tools/necropreview.py's way: the game's own models, masks, boxes, rates and sizes, in Blender).

    python3 tools/magepreview.py wand       build/blendlook/wand_reel.mp4     its four tiers
"""
import json, os, pathlib, sys
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import blendlook as B, necropreview as NP
WORK = ROOT / 'build/magelook'; NP.WORK = WORK
from magelook import BLUE, DEEP, PALE


def wand():
    m = np.load(WORK / 'wand_masks.npz'); work = B.OUT / 'wand'; os.environ['FOCUS'] = os.environ.get('FOCUS', '28,27')
    if not (work / 'clip.npy').exists() or os.environ.get('REDO'):
        B.render_passes('wand', NP.MESH / 'classweap/wand.nif', {'glow': (m['glow'], 'wand_grip_d'), 'gem': (m['gem'], 'wand_d'), 'edge': (m['edge'], 'wand_d')})
    clip = np.load(work / 'clip.npy'); idle = NP.systems('wand', 'i'); P = (2.8, .15, 1.25); G = {'glow': (1.5, P), 'gem': (1.3, P)}; tint = {'glow': BLUE, 'gem': BLUE, 'edge': PALE}; fr, ca = [], {}
    for i, (t, sub, lay, sy) in enumerate((('Base', 'just the weapon', {}, None), ('Tier I', 'stars, moons, constellations and the crystal\'s cracks pulse blue', G, None), ('Tier II', '+ blue mist and particles off the crystal and stars', G, idle),
            ('Legendary', '+ the crystal\'s cut edges and the claw tips glow', dict(G, edge=(1.5, (3.6, .75, 1.25))), idle))):
        B.compose(work, lay, tint, B.simulate(sy, B.FRAMES, seed=11 + i) if sy else None, clip, 0.0, f'Carian Wand - {t}', sub, fr, ca)
    B.write_reel(fr, B.OUT / 'wand_reel.mp4'); print('reel wand')


def javelin():
    m = np.load(WORK / 'jav_masks.npz'); work = B.OUT / 'javelin'; os.environ['FOCUS'] = os.environ.get('FOCUS', '40,46'); from magelook import CYAN, GOLD, GHOST, star_tile
    win = m['win'].astype(np.float32); tile = star_tile(); H, W = win.shape; yy, xx = np.mgrid[0:H, 0:W]; k = 2048 / 1693
    # (the sheet back to the model's own units, as the game's window shell lays its tile)
    y = ((xx / k + 3345) / 2.709 - 35) / 1813 * 112 - 51.3; x = (yy / k - 345) / 43.85; U = ((x / 5.0 + .5) % 1 * tile.shape[1]).astype(int) % tile.shape[1]
    def stars(f): return win * tile[(((-y / 10.0 + f / B.FPS * .11) % 1) * tile.shape[0]).astype(int) % tile.shape[0], U].max(-1)
    if not (work / 'clip.npy').exists() or os.environ.get('REDO'):
        e = np.load(WORK / 'jav_edge.npy'); xe = np.interp(y, e[:, 0], e[:, 1], left=99, right=-9); ed = np.exp(-np.abs(xe - np.abs(x)) / .13) * np.clip((y - 39.7) / 3, 0, 1) * (np.abs(x) <= xe + .1) * (yy < 836)
        B.render_passes('javelin', NP.MESH / 'wyrmspine/wyrmspine.nif', {'glow': (m['glow'].astype(np.float32), 'wyrmspine_d'), 'grip': (m['grip'].astype(np.float32), 'wyrmspine_grip_d'), 'stars': (stars, 'wyrmspine_d'), 'edge': (ed, 'wyrmspine_d')})
    clip = np.load(work / 'clip.npy'); P = (3.4, .45, 1.25); lay = {'glow': (1.5, P), 'grip': (1.5, P), 'stars': (1.5, (5.1, .75, 1.15)), 'edge': (1.0, (4.3, .6, 1.15))}; tint = {'glow': CYAN, 'grip': CYAN, 'stars': (.55, .92, 1.0), 'edge': GHOST}; fr, ca = [], {}
    for i, (t, sub, sy) in enumerate((('at rest', 'runes lit, stars drifting up inside the blade', NP.systems('jav', 'i')), ('in a fight', 'more stars shed off the edge', NP.systems('jav')))):
        B.compose(work, lay, tint, B.simulate(sy, B.FRAMES, seed=31 + i), clip, 0.0, f'Spectral Javelin - {t}', sub, fr, ca)
    B.write_reel(fr, B.OUT / 'javelin_reel.mp4'); print('reel javelin')


def throw():
    """the javelin's flight past you: its ghosts and stars (src/WeaponFx.cpp Wake's own spacing and times), and its burst where it strikes"""
    import bpy, math, cv2, blendturn as BT
    from mathutils import Matrix
    from magelook import CYAN, GOLD, GHOST
    m = np.load(WORK / 'jav_masks.npz'); BT.RES = 720; BT.SPP = 10; BT.OUT = B.OUT; os.environ.pop('FOCUS', None); piv, work = BT.scene_for('javelin_throw', 'wyrmspine/wyrmspine.nif'); sc = bpy.context.scene; W_, H_ = 1120, 540
    sc.render.resolution_x, sc.render.resolution_y = W_, H_; sc.cycles.samples = 10; sc.cycles.transparent_max_bounces = 64; parts = [o for o in sc.objects if o.type == 'MESH']; from PIL import Image
    for nm, a in (('glow', m['glow']), ('grip', m['grip'])): Image.fromarray((np.clip(a.astype(np.float32)[..., None] * np.array(CYAN), 0, 1) * 255).astype(np.uint8)).save(work / f'e_{nm}.png')
    for o in parts:
        for sl in o.material_slots:
            nt = sl.material.node_tree; im = [n.image.filepath for n in nt.nodes if n.type == 'TEX_IMAGE' and n.image]
            t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(str(work / ('e_grip.png' if any('grip' in q for q in im) else 'e_glow.png'))); b = nt.nodes['Principled BSDF']; nt.links.new(t.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 3.0
        o.parent = None
    def mat(n, c):
        q = bpy.data.materials.new(n); q.use_nodes = True; b = q.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = .95; return q
    bpy.ops.mesh.primitive_plane_add(size=6000, location=(0, 400, 0)); bpy.context.active_object.data.materials.append(mat('g', (.05, .055, .05))); gm = mat('d', (.10, .10, .11))
    bpy.ops.mesh.primitive_cylinder_add(radius=17, depth=95, location=(0, 700, 47)); bpy.context.active_object.data.materials.append(gm); bpy.ops.mesh.primitive_uv_sphere_add(radius=13, location=(0, 700, 112)); bpy.context.active_object.data.materials.append(gm)
    # the ghosts: the same shape, lit only where it turns from you, as the game's falloff draws it
    gh = []
    for i in range(9):
        q = bpy.data.materials.new(f'gh{i}'); q.use_nodes = True; nt = q.node_tree; [nt.nodes.remove(n) for n in list(nt.nodes)]; N = nt.nodes.new; o_, em, tr, ad, lw = N('ShaderNodeOutputMaterial'), N('ShaderNodeEmission'), N('ShaderNodeBsdfTransparent'), N('ShaderNodeAddShader'), N('ShaderNodeLayerWeight')
        mu = N('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.name = 'k'; lw.inputs[0].default_value = .45; em.inputs[0].default_value = (.10, .42, .62, 1); K = nt.links.new; K(lw.outputs['Facing'], mu.inputs[0]); K(mu.outputs[0], em.inputs[1]); K(em.outputs[0], ad.inputs[0]); K(tr.outputs[0], ad.inputs[1]); K(ad.outputs[0], o_.inputs[0]); c = []
        for o in parts: x = o.copy(); x.data = o.data.copy(); x.data.materials.clear(); x.data.materials.append(q); sc.collection.objects.link(x); x.visible_shadow = False; c.append(x)
        gh.append((c, q))
    cam = sc.camera; cam.data.lens = 26; cam.location = (-620, 330, 120); cam.rotation_euler = (math.radians(89), 0, math.radians(-90)); cam.data.clip_end = 6000
    for l in bpy.data.lights:
        if l.type == 'SUN': l.energy *= .3
    sc.world.node_tree.nodes['Background'].inputs[1].default_value = .5; rng = np.random.default_rng(3); RATE = 90; dt = 1 / RATE; v = 2300.0; hit = 700.0; live, laid, imgs, ca = [], [], [], {}; last = -260.0; cnt = 0; wake = NP.systems('jav_wake'); PALE_ = (.62, .82, 1.0)
    def birth(p, d, sp, life, size, tint, hot, al, grav, fade): live.append([p, d * sp, 0.0, life, size * 3.75, np.array(tint) * hot, al, grav, fade])
    for f in range(int(1.55 * RATE)):
        t = f * dt; y = -260 + v * t; th = (hit + 260) / v; on = t < th; M = np.eye(4); r = math.radians(35); M[0, 0] = M[2, 2] = math.cos(r); M[0, 2] = math.sin(r); M[2, 0] = -M[0, 2]; M[:3, 3] = (0, min(y, hit) - 60, 100)
        for o in parts: o.matrix_world = Matrix(M.tolist()); o.hide_render = not on
        while on and y - last >= 105:
            last += 105; G = M.copy(); G[:3, 3] = (0, last - 60, 100); laid.append((t, G))
            if cnt % 2 == 0:
                for s in wake:
                    for _ in range(int(s['rate'] * .09 * 4 * .8)):
                        p = s['c'] + s['ax'] @ ((rng.random(3) * 2 - 1) * s['half']); d = rng.normal(0, 1, 3); d /= np.linalg.norm(d); birth((G @ [*p, 1])[:3], d, max(0, s['speed'][0] + rng.uniform(-1, 1) * s['speed'][1]), s['life'][0] + rng.uniform(-1, 1) * s['life'][1], s['size'][0] + rng.uniform(-1, 1) * s['size'][1], s['tint'], s['hot'], s['alpha'], s['grav'], s['fade'])
            cnt += 1
        if on is False and t - dt < th:
            for _ in range(1300): d = rng.normal(0, 1, 3); d /= np.linalg.norm(d); birth(np.array([0, hit - 15, 95.]) + rng.normal(0, 6, 3), d, 230 + rng.uniform(-120, 120), 1.1 + rng.uniform(-.45, .45), .28, PALE_, 1.9, 1.0, -50, (.05, .5))
            for _ in range(1300): a = rng.uniform(0, 6.283); birth(np.array([math.cos(a) * 30, hit - 15 + math.sin(a) * 30, 8.]), np.array([math.cos(a), math.sin(a), .02]), 320 + rng.uniform(-12, 12), 1.1, .26, PALE_, 1.6, 1.0, 0, (.05, .5))
        laid = [q for q in laid if t - q[0] < .33]
        for i, (c, q) in enumerate(gh):
            vis = i < len(laid)
            for x in c:
                x.hide_render = not vis
                if vis: x.matrix_world = Matrix(laid[i][1].tolist())
            if vis: q.node_tree.nodes['k'].inputs[1].default_value = 1.5 * .8 * (1 - (t - laid[i][0]) / .33)
        bpy.context.view_layer.update(); P = np.array(cam.calc_matrix_camera(bpy.context.evaluated_depsgraph_get(), x=W_, y=H_)) @ np.array(cam.matrix_world.inverted()); sc.render.filepath = str(work / 'f.jpg')
        if on or laid or f == 0 or not imgs or 'still' not in dir(): bpy.ops.render.render(write_still=True); base = cv2.imread(str(work / 'f.jpg'))[:, :, ::-1].astype(np.float32) / 255
        if not on and not laid: still = base
        add = np.zeros_like(base); nl = []
        for q in live:
            q[2] += dt
            if q[2] >= q[3]: continue
            q[1] = q[1] + np.array([0, 0, q[7]]) * dt; q[0] = q[0] + q[1] * dt; nl.append(q); c = P @ [*q[0], 1]
            if c[3] < 8 or q[0][2] < 0: continue
            u = q[2] / q[3]; al = min(1, u / q[8][0]) * min(1, (1 - u) / q[8][1]) * q[6]; x, y_ = (c[0] / c[3] * .5 + .5) * W_, (.5 - c[1] / c[3] * .5) * H_; px = float(np.clip(q[4] * P[0, 1] / c[3] * .5 * W_ if False else q[4] * 1.45 / c[3] * .5 * W_, 1, 40)); spr = ca.setdefault(int(px * 2), B.sprite('mote', px)); k = spr.shape[0]; x0, y0 = int(x - k / 2), int(y_ - k / 2); xa, ya, xb, yb = max(0, x0), max(0, y0), min(W_, x0 + k), min(H_, y0 + k)
            if xa < xb and ya < yb: add[ya:yb, xa:xb] += spr[ya - y0:yb - y0, xa - x0:xb - x0, None] * q[5] * al
        live = nl; imgs.append((np.clip(1 - (1 - base) * np.exp(-add), 0, 1) * 255).astype(np.uint8))
    reel = []
    for lab, st in (('real speed', 3), ('a third as fast', 1), ('real speed', 3)): reel += [B.label(i.copy(), 'Spectral Javelin - thrown', f'its pale ghost and stars left where it passed, then the burst  ({lab})') for i in imgs[::st]]
    B.write_reel(reel, B.OUT / 'javelin_throw.mp4'); print('reel throw', len(imgs))


if __name__ == '__main__': {'wand': wand, 'javelin': javelin, 'throw': throw}[sys.argv[1]]()
