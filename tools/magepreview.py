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
    for i in range(14):
        q = bpy.data.materials.new(f'gh{i}'); q.use_nodes = True; nt = q.node_tree; [nt.nodes.remove(n) for n in list(nt.nodes)]; N = nt.nodes.new; o_, em, tr, ad, lw = N('ShaderNodeOutputMaterial'), N('ShaderNodeEmission'), N('ShaderNodeBsdfTransparent'), N('ShaderNodeAddShader'), N('ShaderNodeLayerWeight')
        mu = N('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.name = 'k'; lw.inputs[0].default_value = .45; em.inputs[0].default_value = (.10, .42, .62, 1); K = nt.links.new; K(lw.outputs['Facing'], mu.inputs[0]); K(mu.outputs[0], em.inputs[1]); K(em.outputs[0], ad.inputs[0]); K(tr.outputs[0], ad.inputs[1]); K(ad.outputs[0], o_.inputs[0]); c = []
        for o in parts: x = o.copy(); x.data = o.data.copy(); x.data.materials.clear(); x.data.materials.append(q); sc.collection.objects.link(x); x.visible_shadow = False; c.append(x)
        gh.append((c, q))
    cam = sc.camera; cam.data.lens = 32; cam.location = (-300, -120, 150); cam.rotation_euler = (math.radians(84), 0, math.radians(-36)); cam.data.clip_end = 6000
    for l in bpy.data.lights:
        if l.type == 'SUN': l.energy *= .3
    sc.world.node_tree.nodes['Background'].inputs[1].default_value = .5; rng = np.random.default_rng(3); RATE = 90; dt = 1 / RATE; v = 2300.0; hit = 700.0; live, laid, imgs, ca = [], [], [], {}; last = -260.0; cnt = 0; wake = NP.systems('jav_wake'); PALE_ = (.62, .82, 1.0)
    def birth(p, d, sp, life, size, tint, hot, al, grav, fade): live.append([p, d * sp, 0.0, life, size * 3.75, np.array(tint) * hot, al, grav, fade])
    for f in range(int(1.55 * RATE)):
        t = f * dt; y = -260 + v * t; th = (hit + 260) / v; on = t < th; M = np.eye(4); r = math.radians(35); M[0, 0] = M[2, 2] = math.cos(r); M[0, 2] = math.sin(r); M[2, 0] = -M[0, 2]; M[:3, 3] = (0, min(y, hit) - 60, 100)
        for o in parts: o.matrix_world = Matrix(M.tolist()); o.hide_render = not on
        while on and y - last >= 60:
            last += 60; G = M.copy(); G[:3, 3] = (0, last - 60, 100); laid.append((t, G))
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
            if vis: q.node_tree.nodes['k'].inputs[1].default_value = 1.5 * .5 * (1 - (t - laid[i][0]) / .33)
        bpy.context.view_layer.update(); P = np.array(cam.calc_matrix_camera(bpy.context.evaluated_depsgraph_get(), x=W_, y=H_)) @ np.array(cam.matrix_world.inverted()); sc.render.filepath = str(work / 'f.jpg')
        if on or laid or f == 0 or not imgs or 'still' not in dir(): bpy.ops.render.render(write_still=True); base = cv2.imread(str(work / 'f.jpg'))[:, :, ::-1].astype(np.float32) / 255
        if not on and not laid: still = base
        add = np.zeros_like(base); nl = []
        for q in live:
            q[2] += dt
            if q[2] >= q[3]: continue
            q[1] = q[1] + np.array([0, 0, q[7]]) * dt; q[0] = q[0] + q[1] * dt; nl.append(q); c = P @ [*q[0], 1]
            if c[3] < 8 or q[0][2] < 0: continue
            u = q[2] / q[3]; al = min(1, u / q[8][0]) * min(1, (1 - u) / q[8][1]) * q[6]; x, y_ = (c[0] / c[3] * .5 + .5) * W_, (.5 - c[1] / c[3] * .5) * H_; px = float(np.clip(q[4] * 1.78 / c[3] * .5 * W_, 1, 40)); spr = ca.setdefault(int(px * 2), B.sprite('mote', px)); k = spr.shape[0]; x0, y0 = int(x - k / 2), int(y_ - k / 2); xa, ya, xb, yb = max(0, x0), max(0, y0), min(W_, x0 + k), min(H_, y0 + k)
            if xa < xb and ya < yb: add[ya:yb, xa:xb] += spr[ya - y0:yb - y0, xa - x0:xb - x0, None] * q[5] * al
        live = nl; imgs.append((np.clip(1 - (1 - base) * np.exp(-add), 0, 1) * 255).astype(np.uint8))
    reel = []
    for lab, st in (('real speed', 3), ('a third as fast', 1), ('real speed', 3)): reel += [B.label(i.copy(), 'Spectral Javelin - thrown', f'its pale ghost and stars left where it passed, then the burst  ({lab})') for i in imgs[::st]]
    B.write_reel(reel, B.OUT / 'javelin_throw.mp4'); print('reel throw', len(imgs))


def cast():
    """the Carian Wand cast, from behind the hand: the light src/WeaponFx.cpp WandCastLight gives it, by the same times and curves, with the
    sounds the game plays on the same frames (the wand's thrum and Skyrim's shock release a shot; the beam's start, loop and end)"""
    import math, subprocess, cv2, bpy, blendturn as BT
    from mathutils import Vector
    from magelook import CAST
    m = np.load(WORK / 'wand_masks.npz'); work = B.OUT / 'wandcast'; g = m['glow'].astype(np.float32); H, W = g.shape; hy = 32.45 + (yof0 - 32.45) * (np.arange(H) + .5) / H
    lay = {'glow': (g, 'wand_grip_d'), 'gem': (m['gem'], 'wand_d'), 'edge': (m['edge'], 'wand_d')}
    for i in range(6): lay[f'c{i}'] = (g * ((hy >= 2.6 + i * 5) & (hy < 7.6 + i * 5))[:, None], 'wand_grip_d')
    if os.environ.get('REDO') or not (work / 'clip.npy').exists():
        real = BT.scene_for
        def tilted(*a):
            r = real(*a); c = bpy.context.scene.camera; t = Vector((1.2, 0, 25.5)); p = t + Vector((.42, -.74, -.52)).normalized() * 62; c.location = p; c.rotation_euler = (t - p).to_track_quat('-Z', 'Y').to_euler(); c.data.lens = 62; sc = bpy.context.scene; sc.render.resolution_x, sc.render.resolution_y = 1280, 720; return r
        BT.scene_for = tilted; f0, B.FRAMES, B.SPP = B.FRAMES, 1, 48; B.render_passes('wandcast', NP.MESH / 'classweap/wand.nif', lay); BT.scene_for = real; B.FRAMES = f0
    P = np.load(work / 'clip.npy')[0]; rd = lambda n: cv2.imread(str(next((work / 'passes').glob(f'{n}_000.*'))))[:, :, ::-1].astype(np.float32) / 255; base = rd('beauty'); E = {}; HH, WW = base.shape[:2]
    for n in lay: e = rd(n)[..., :1]; E[n] = e * .8 + cv2.GaussianBlur(e, (0, 0), 2.4)[..., None] * .45; E[n + 'w'] = cv2.GaussianBlur(e, (0, 0), 9)[..., None]
    pr = lambda q: (lambda c: (np.array([(c[0] / c[3] * .5 + .5) * WW, (.5 - c[1] / c[3] * .5) * HH]), c[3]))(P @ [*q, 1.0]); unit = lambda q: abs(P[0, 0]) / pr(q)[1] * .5 * WW
    BL, PL, WH, TIP = np.array(BLUE), np.array(CAST), np.array(PALE), np.array([0, 39.7, 0]); FPS, dt = 60, 1 / 60; frames, ev, ca, t0 = [], [], {}, 0.0; rng = np.random.default_rng(4)
    def star(add, k, light):
        for arms, w, col, sc_ in (((6.2, 3.2), .42, BL, 1.3), ((3.4, 1.7), .16, WH, .9)):
            lay_ = np.zeros((HH, WW), np.float32)
            for a in range(8):
                an = a * math.pi / 4; ln = arms[a % 2] * k; d = np.array([math.sin(an), 0, math.cos(an)]); n = np.array([math.cos(an), 0, -math.sin(an)]); pts = [TIP + n * w * k * .8, TIP + d * ln * .45 + n * w * k * .4, TIP + d * ln, TIP + d * ln * .45 - n * w * k * .4, TIP - n * w * k * .8]
                cv2.fillPoly(lay_, [np.round(np.array([pr(q)[0] for q in pts]) * 16).astype(np.int32)], 1.0, cv2.LINE_AA, 4)
            add += cv2.GaussianBlur(lay_, (0, 0), 1.3)[..., None] * col * sc_ * light + cv2.GaussianBlur(lay_, (0, 0), 7)[..., None] * col * .5 * light
    for title, tier, shots, hold, tail in (('Base - a pebble each cast', 0, [.31, .81, 1.31], 1.45, .75), ('Tier II - the storm, four a second', 2, [.31 + .25 * i for i in range(8)], 2.15, .75), ('Legendary - the Arcane Ray, held', 3, [], 2.6, 1.1)):
        ch = fl = ry = 0.0; live, stars, bolts = [], [], []; idle = B.simulate(NP.systems('wand', 'i'), int((hold + tail) * 30) + 2, seed=5) if tier >= 2 else None; k_ = 0; ray_on = False; spark = 0; roff = None; fired = set()
        if tier == 3: ev += [('start', t0 + .31), ('loop', t0 + .31, hold - .31), ('end', t0 + hold)]
        for f in range(int((hold + tail) * FPS)):
            t = f * dt; held = t < hold; ch = min(1, ch + dt / .31) if held else max(0, ch - dt / .45); fl *= math.exp(-dt / .11); ray = tier == 3 and held and t >= .31; ry = min(1, max(0, ry + (dt / .6 if ray else -dt / .5)))
            def throw(k):
                for n, rate, life, size, sp, dec, col in ((int(700 * .05 * 4), 0, (.26, .09), .075 * 3.75, (95, 45), .42, PL), (int(300 * .06 * 4), 0, (.5, .15), 0.06 * 3.75, (16, 10), 9, BL)):
                    for _ in range(int(n * k)):
                        d = np.array([0, 1.0, 0]) + rng.normal(0, dec, 3); d /= np.linalg.norm(d); live.append([TIP + rng.normal(0, .5, 3), d * max(5, sp[0] + rng.uniform(-1, 1) * sp[1]), 0, max(.08, life[0] + rng.uniform(-1, 1) * life[1]), size, col * 1.9, False])
            for i, sh in enumerate(shots):
                if t >= sh and i not in fired: fired.add(i); fl = 1.0; stars.append(t); throw(1); bolts.append((t, i)); ev.append(('shot', t0 + t, i))
            if ray:
                spark -= dt
                if spark <= 0: spark = .3; throw(.6)
            if held:
                for _ in range(rng.poisson(85 * 4 * dt)):
                    d = rng.normal(0, 1, 3); d /= np.linalg.norm(d); live.append([np.array([0, 36, 0]) + d * [1, .9, 1] * rng.uniform(4.2, 6.6), np.zeros(3), 0, .42 + rng.uniform(-.1, .1), .06 * 3.75, PL * 1.9, True])
            pour = ry * (.72 + .16 * math.sin(t * 23) + .12 * math.sin(t * 37)); flare = max(fl, pour); add = np.zeros_like(base); pulse = .15 + 1.1 * .5 * (1 - math.cos(2 * math.pi * (t0 + t) / 2.8))
            if tier >= 1: add += (E['glow'] * 1.5 + E['gem'] * 1.3) * BL * pulse
            if tier >= 3: add += E['edge'] * WH * 1.0
            for i in range(6): u = min(1, max(0, ch * 7 - i)); add += E[f'c{i}'] * PL * (1.5 * u * (1 if ch < 1 or not held else .55) + .9 * fl)
            fill = min(1, max(0, ch * 1.8 - .8)); add += (E['gem'] + E['gemw'] * .35 * flare) * PL * (.55 * fill + 1.35 * flare) + (E['edge'] + E['edgew'] * .5 * flare) * PL * (.25 * fill + 1.1 * flare)
            for s0 in stars:
                u = (t - s0) / .16
                if u < 1: star(add, .35 + .65 * u, 1 - u)
            for s0, i in bolts:                                 # (the pebble, gone up its line in a few frames)
                y = (t - s0) * (3600 if tier == 0 else 2400); a, b = TIP + [0, y, 0], TIP + [0, max(0, y - 70), 0]
                if y < 2600: (pa, wa), (pb, wb) = pr(a), pr(b); ln = np.zeros((HH, WW), np.float32); th = max(1, int(.7 * unit(a))); cv2.fillConvexPoly(ln, np.round(np.array([pr(TIP + q_)[0] for q_ in ([0, y + 6, 0], [1.6, y + .8, 0], [0, y - 3, 0], [-1.6, y + .8, 0])]) * 16).astype(np.int32), 1.0, cv2.LINE_AA, 4) if y > 3 else None; cv2.line(ln, tuple(int(v) for v in pb * 16), tuple(int(v) for v in pa * 16), 1.0, th, cv2.LINE_AA, 4); add += (cv2.GaussianBlur(ln, (0, 0), 1.2)[..., None] * 1.5 + cv2.GaussianBlur(ln, (0, 0), 6)[..., None] * .5) * WH
            if tier == 3 and (ray or roff):                     # (the ray: grown out of the tip over a fifth of a second; let go, it runs out to where it struck)
                if ray: y0, y1 = 0, 2600 * min(1, (t - .31) / .2); roff = t
                else: y0, y1 = 2600 * min(1, (t - roff) / .25), 2600
                if y1 - y0 > 5:
                    q = np.linspace(y0, y1, 60) ** 1.0; lo = np.geomspace(max(y0, .02), max(y1, .1), 60); L_, R_ = [], []
                    for y in lo: c0, w0 = pr(TIP + [0, y, 0]); u_ = .75 * min(1, .25 + y / 6) * unit(TIP + [0, y, 0]) * (1 + .12 * math.sin(y * .05 - t * 60)); d_ = pr(TIP + [0, y + 5, 0])[0] - c0; d_ = d_ / (np.linalg.norm(d_) + 1e-6); n_ = np.array([-d_[1], d_[0]]); L_.append(c0 + n_ * u_ / 2); R_.append(c0 - n_ * u_ / 2)
                    ln = np.zeros((HH, WW), np.float32); cv2.fillPoly(ln, [np.round(np.array(L_ + R_[::-1]) * 16).astype(np.int32)], 1.0, cv2.LINE_AA, 4); add += cv2.GaussianBlur(ln, (0, 0), 1.4)[..., None] * (BL * .9 + WH * .9) + cv2.GaussianBlur(ln, (0, 0), 6)[..., None] * BL * 1.1
            nl = []; pts = [(q[0], q[1], q[4], q[5], q[2] / q[3], (.02, .6)) for q in live]
            for q in live:
                q[2] += dt
                if q[2] >= q[3]: continue
                if q[6]: to = np.array([0, 36.2, 0]) - q[0]; q[1] = q[1] + to / (np.linalg.norm(to) + 1e-6) * 95 * dt
                q[0] = q[0] + q[1] * dt; nl.append(q); u = q[2] / q[3]; al = min(1, u / (.25 if q[6] else .04)) * min(1, (1 - u) / (.3 if q[6] else .6)); c, w = pr(q[0]); px = float(np.clip(q[4] * unit(q[0]), 1, 24)); spr = ca.setdefault(int(px * 2), B.sprite('mote', px)); put(add, spr, c, q[5] * al)
            live = nl
            if idle:
                for p, size, a, kind, s_ in idle[min(f // 2, len(idle) - 1)]: c, w = pr(p); px = float(np.clip(size * unit(p), 1, 60)); put(add, ca.setdefault((kind, int(px * 2)), B.sprite(kind, px)), c, np.array(s_['tint']) * s_['hot'] * a * (1 if kind == 'mote' else .55))
            frames.append(B.label((np.clip(1 - (1 - base) * np.exp(-add), 0, 1) * 255).astype(np.uint8), f'Carian Wand - {title}', 'casting light, with the game\'s own sounds'))
        t0 += int((hold + tail) * FPS) / FPS
    # the sounds, on the same frames
    SR = 44100; mix = np.zeros((int((t0 + 1.5) * SR), 2), np.float32)
    def snd(path, at, gain, dur=None, fade=.05):
        a = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', str(path), '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout, np.float32).reshape(-1, 2).copy()
        if dur: a = np.tile(a, (int(np.ceil(dur * SR / len(a))) + 1, 1))[:int(dur * SR)]; n = int(.35 * SR); a[:n] *= np.linspace(0, 1, n)[:, None]; n = int(.25 * SR); a[-n:] *= np.linspace(1, 0, n)[:, None]
        i = int(at * SR); a = a[:len(mix) - i]; mix[i:i + len(a)] += a * gain
    A_ = ROOT / 'assets/sound'; V2 = A_ / 'v2/22_Dec15'
    for e in ev:
        if e[0] == 'shot': snd(A_ / f'un/wand_thrum_{e[2] % 4}.wav', e[1], .7); snd(WORK / f'mag_shock_ff_fire_0{e[2] % 2 + 1}.wav', e[1], .45)
        elif e[0] == 'loop': snd(V2 / 'beam_loop_1.wav', e[1], .6, e[2])
        else: snd(V2 / f'beam_{e[0]}_1.wav', e[1], .7)
    mix = mix[:int(t0 * SR)]; mix *= .8 / max(.8, np.abs(mix).max()); (work / 'a.f32').write_bytes(mix.astype(np.float32).tobytes()); B.FPS = FPS; tmp = B.OUT / 'wandcast_v.mp4'; B.write_reel(frames, tmp); B.FPS = 30
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', tmp, '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', work / 'a.f32', '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', '-shortest', B.OUT / 'wand_cast.mp4'], check=True); tmp.unlink(); print('reel cast', len(frames), t0)


yof0 = 39.5 - (4923 - 35) / 88.07
def put(add, spr, c, col):
    k = spr.shape[0]; H, W = add.shape[:2]; x0, y0 = int(c[0] - k / 2), int(c[1] - k / 2); xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + k), min(H, y0 + k)
    if xa < xb and ya < yb: add[ya:yb, xa:xb] += spr[ya - y0:yb - y0, xa - x0:xb - x0, None] * col


if __name__ == '__main__': {'wand': wand, 'javelin': javelin, 'throw': throw, 'cast': cast}[sys.argv[1]]()
