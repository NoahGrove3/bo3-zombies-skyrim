"""(Noah, Dec 21, 16:23: "there's got to be a better way for us to properly design them in a preview ... I need a really good and efficient
way to properly design the art for my weapon model's visual effects" - his pick: previews in Blender, from the game's own model)
A weapon's look reel: the game's own model (its NIF, its textures) turning in Blender's Cycles, with its glow layers lit from the same masks
the game's shells use, and its particles simulated from the same emitter boxes, rates, sizes and lives its particle systems are written with,
laid over each frame where the camera sees them. One turn is rendered once (the model, then each glow layer alone) and every tier and colour
is put together from those passes - so a reel of four tiers and six coats costs about one turn of renders.

    python3 tools/blendlook.py sickle          (build/blendlook/sickle_reel.mp4)
env FRAMES (96: one turn in 3.2 s at 30 fps), RES (720 high), SPP (10)
"""
import json, math, os, pathlib, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
OUT = ROOT / 'build' / 'blendlook'
TOOLS = pathlib.Path('/home/claude/tools')
FRAMES = int(os.environ.get('FRAMES', 96)); RES = int(os.environ.get('RES', 720)); SPP = int(os.environ.get('SPP', 10))
FPS = 30
SWING = float(os.environ.get('SWING', 1.25))   # (radians either side of the front: past 90 degrees, so its edge is seen side-on too)


# ------------------------------------------------------------------ Blender: the turn, one pass per layer
def render_passes(key, nif, layers):
    """layers: {name: (mask HxW float array in the model's texture space, texture name it lies on)} -> per frame: beauty + one emission
    pass per layer; and each frame's model->clip matrix for the particles"""
    import bpy
    import blendturn as BT
    BT.RES = RES; BT.SPP = SPP; BT.OUT = OUT
    # the model as the game has it (blendturn's own scene), from this NIF
    import weaponvfx as WV
    rel = str(pathlib.Path(nif).relative_to(WV.MESH))
    piv, work = BT.scene_for(key, rel)
    sc = bpy.context.scene
    sc.cycles.samples = SPP
    parts = [o for o in sc.objects if o.type == 'MESH']
    beauty = {o.name: [s.material for s in o.material_slots] for o in parts}
    # each glow layer: the same surfaces, black, emitting its mask (white - the colour is laid on after)
    lay_mats = {}; moving = {}
    for ln, (mask, texname) in layers.items():
        png = work / f'mask_{ln}.png'
        if callable(mask): moving[ln] = (mask, png); mask = mask(0)   # (a layer that moves: its picture made again for every frame)
        Image.fromarray((np.clip(mask, 0, 1) * 255).astype(np.uint8)).save(png)
        mats = {}
        for o in parts:
            for s in o.material_slots:
                m0 = s.material
                if m0 is None or m0.name in mats: continue
                m = bpy.data.materials.new(m0.name + '_' + ln); m.use_nodes = True
                nt = m.node_tree; bs = nt.nodes['Principled BSDF']
                bs.inputs['Base Color'].default_value = (0, 0, 0, 1); bs.inputs['Roughness'].default_value = 1.0
                bs.inputs['Specular IOR Level'].default_value = 0.0
                # the mask only on the surfaces that wear that texture
                imgs = [n_.image.filepath for n_ in m0.node_tree.nodes if n_.type == 'TEX_IMAGE' and n_.image] if m0.node_tree else []
                if any(texname.lower() in pathlib.Path(i_).name.lower() for i_ in imgs):
                    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(str(png)); t.image.colorspace_settings.name = 'Non-Color'
                    nt.links.new(t.outputs['Color'], bs.inputs['Emission Color']); bs.inputs['Emission Strength'].default_value = 1.0
                mats[m0.name] = m
        lay_mats[ln] = mats
    w = sc.world
    fr = work / 'passes'; fr.mkdir(exist_ok=True)
    mats_out = []
    cam = sc.camera
    for f in range(FRAMES):
        piv.rotation_euler = (0, 0, SWING * math.sin(2 * math.pi * f / FRAMES))   # (a slow swing either side of the front, then round to its edge and back)
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        P = np.array(cam.calc_matrix_camera(dg, x=sc.render.resolution_x, y=sc.render.resolution_y))
        Vw = np.array(cam.matrix_world.inverted())
        Mo = np.array(parts[0].matrix_world)
        mats_out.append(P @ Vw @ Mo)
        # beauty
        for o in parts:
            for i, s in enumerate(o.material_slots): s.material = beauty[o.name][i]
        w.node_tree.nodes['Background'].inputs[1].default_value = 1.0
        sc.cycles.samples = SPP
        sc.render.filepath = str(fr / f'beauty_{f:03d}.jpg'); bpy.ops.render.render(write_still=True)
        # each layer alone, in the dark (occluded by the model's own surfaces)
        w.node_tree.nodes['Background'].inputs[1].default_value = 0.0
        sc.cycles.samples = 2
        for ln, mats in lay_mats.items():
            if ln in moving:
                fn, png = moving[ln]; Image.fromarray((np.clip(fn(f), 0, 1) * 255).astype(np.uint8)).save(png)
                for im in bpy.data.images:
                    if pathlib.Path(im.filepath).name == png.name: im.reload()
            for o in parts:
                for i, s in enumerate(o.material_slots):
                    b0 = beauty[o.name][i]
                    if b0 is not None and b0.name in mats: s.material = mats[b0.name]
            sc.render.filepath = str(fr / f'{ln}_{f:03d}.png'); bpy.ops.render.render(write_still=True)
    np.save(work / 'clip.npy', np.array(mats_out))
    return work


# ------------------------------------------------------------------ the particles: the game's own numbers
GAME_SIZE = lambda s: s * 3.75 if s < 6 else s   # (psysgraft's in-game calibration of the fine kinds)


def sprite(kind, px):
    n = max(3, int(px * 2) | 1)
    y, x = np.mgrid[-1:1:n * 1j, -1:1:n * 1j]
    r = np.hypot(x, y)
    if kind == 'mote':
        a = np.exp(-(r / 0.28) ** 2) + 0.35 * np.exp(-(r / 0.6) ** 2)
    else:   # a soft, uneven wisp
        rng = np.random.default_rng(int(px * 7) % 997)
        nz = cv2.GaussianBlur(rng.random((n, n)).astype(np.float32), (0, 0), max(1.0, n / 8))
        nz = (nz - nz.min()) / (np.ptp(nz) + 1e-6)
        a = np.clip(1 - r, 0, 1) ** 1.6 * (0.45 + 0.9 * nz)
    return np.clip(a, 0, None).astype(np.float32)


def simulate(systems, frames, seed=7):
    """each system: box (centre, axes 3x3, half sizes), rate, life (m, var), size (m, var), speed (m, var), grav, axis or None, kind,
    alpha, fade (in, out fractions), tier, when - births on a box like the game's box emitter; returns per frame [(pos, size, a, kind)]"""
    rng = np.random.default_rng(seed)
    dt = 1.0 / FPS
    live = []
    out = []
    warm = int(2.0 * FPS)   # (already running when the reel starts)
    for f in range(-warm, frames):
        for s in systems:
            n = rng.poisson(s['rate'] * dt)
            for _ in range(n):
                u = (rng.random(3) * 2 - 1) * s['half']
                p = s['c'] + s['ax'] @ u
                if s['axis'] is not None:
                    d = np.array(s['axis'], float)
                    d = d + rng.normal(0, s['decl'], 3); d /= np.linalg.norm(d) + 1e-9
                else:
                    d = rng.normal(0, 1, 3); d /= np.linalg.norm(d)
                sp = max(0.0, s['speed'][0] + rng.uniform(-1, 1) * s['speed'][1])
                life = max(0.2, s['life'][0] + rng.uniform(-1, 1) * s['life'][1])
                size = GAME_SIZE(max(0.02, s['size'][0] + rng.uniform(-1, 1) * s['size'][1]))
                live.append([p, d * sp, 0.0, life, size, s])
        nl = []
        for q in live:
            q[2] += dt
            if q[2] >= q[3]: continue
            if q[5].get('attract') is not None:   # (spherical gravity toward a point - psysgraft `attract`)
                to = np.array(q[5]['attract']) - q[0]; dd = np.linalg.norm(to) + 1e-6
                q[1] = q[1] + to / dd * q[5]['grav'] * dt
            else:
                q[1] = q[1] + np.array([0, s_grav(q[5]), 0]) * dt * 0.25
            q[0] = q[0] + q[1] * dt
            nl.append(q)
        live = nl
        if f >= 0:
            fr = []
            for p, v, age, life, size, s in live:
                t = age / life
                fi, fo = s['fade']
                a = min(1.0, t / max(fi, 1e-3)) * min(1.0, (1 - t) / max(fo, 1e-3))
                fr.append((p.copy(), size * (s['scale'][0] + (s['scale'][1] - s['scale'][0]) * t), a * s['alpha'], s['kind'], s))
            out.append(fr)
    return out


def s_grav(s): return s['grav']


def box_of(P):
    c = P.mean(0); C = np.cov((P - c).T)
    w, V = np.linalg.eigh(C)
    u = (P - c) @ V
    lo, hi = u.min(0), u.max(0)
    mid = (lo + hi) / 2
    return c + V @ mid, V, np.maximum((hi - lo) / 2, 1.0)


# ------------------------------------------------------------------ putting a reel together
def label(img, text, sub=''):
    im = Image.fromarray(img); d = ImageDraw.Draw(im)
    try: F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', max(16, RES // 30)); F2 = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', max(12, RES // 42))
    except Exception: F = F2 = None
    d.text((18, 14), text, fill=(235, 225, 200), font=F)
    if sub: d.text((18, 14 + RES // 22), sub, fill=(180, 180, 175), font=F2)
    return np.array(im)


def compose(work, layers_on, tints, systems_frames, clip, t0, title, sub, out_frames, sprites_cache):
    """one segment: every frame the beauty pass + each lit layer x its colour x its pulse, + the particles (additive, its colour)"""
    for f in range(FRAMES):
        img = cv2.cvtColor(cv2.imread(str(work / 'passes' / f'beauty_{f:03d}.jpg')), cv2.COLOR_BGR2RGB).astype(np.float32) / 255
        H, Wd = img.shape[:2]
        add = np.zeros_like(img)
        t = t0 + f / FPS
        for ln, (gain, pulse) in layers_on.items():
            e = next(cv2.imread(str(q), cv2.IMREAD_GRAYSCALE) for q in sorted((work / 'passes').glob(f'{ln}_{f:03d}.*'))).astype(np.float32) / 255
            per, lo, hi = pulse
            k = lo + (hi - lo) * 0.5 * (1 - math.cos(2 * math.pi * t / per)) if per else hi
            col = np.array(tints[ln])
            glow = e[..., None] * col * gain * k
            add += glow * 0.8 + cv2.GaussianBlur(glow, (0, 0), max(1.5, RES / 300)) * 0.45
        if systems_frames is not None:
            M = clip[f]
            for p, size, a, kind, s in systems_frames[f]:
                q = M @ np.array([*p, 1.0])
                if q[3] <= 0: continue
                x = (q[0] / q[3] * 0.5 + 0.5) * Wd; y = (1 - (q[1] / q[3] * 0.5 + 0.5)) * H
                # its size on screen: a unit at that depth
                q2 = M @ np.array([p[0] + size, p[1], p[2], 1.0]); px = abs((q2[0] / q2[3] - q[0] / q[3]) * 0.5 * Wd)
                px = float(np.clip(px, 1.0, 60))
                key = (kind, int(px * 2))
                spr = sprites_cache.get(key)
                if spr is None: spr = sprites_cache[key] = sprite(kind, px)
                n = spr.shape[0]; x0 = int(x - n / 2); y0 = int(y - n / 2)
                xa, ya, xb, yb = max(0, x0), max(0, y0), min(Wd, x0 + n), min(H, y0 + n)
                if xa >= xb or ya >= yb: continue
                col = np.array(s['tint']) * s['hot']
                add[ya:yb, xa:xb] += spr[ya - y0:yb - y0, xa - x0:xb - x0, None] * col * a * (1.0 if kind == 'mote' else 0.55)
        img = 1 - (1 - img) * np.exp(-add)   # (additive light, rolled off so it never clips flat)
        out_frames.append(label((np.clip(img, 0, 1) * 255).astype(np.uint8), title, sub))


def write_reel(frames, path):
    H, Wd = frames[0].shape[:2]
    tmp = str(path) + '.tmp.mp4'
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{Wd}x{H}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', tmp], stdin=subprocess.PIPE)
    for fr in frames: p.stdin.write(fr.tobytes())
    p.stdin.close(); p.wait()
    os.replace(tmp, path)


# ------------------------------------------------------------------ the sickle
def sickle():
    W_ = ROOT / 'build' / 'sicklelook'
    nif = ROOT / 'assets/fx/Meshes/CurseOfAlduin/classweap/sickle.nif'
    glow = np.load(W_ / 'glow.npy').astype(np.float32)
    edge = np.load(W_ / 'edgemask.npy').astype(np.float32)
    work = OUT / 'sickle'
    os.environ.setdefault('FOCUS', '29,35')
    if not (work / 'clip.npy').exists() or os.environ.get('REDO'):
        render_passes('sickle', nif, {'glow': (glow, 'sickle_0_d'), 'edge': (edge, 'sickle_0_d')})
    clip = np.load(work / 'clip.npy')
    # the particle systems as written (tools/sicklelook.py psys.txt): one box per cluster, the same numbers
    spec = json.loads((W_ / 'psys.json').read_text())
    pts = np.load(W_ / 'emitpts.npy'); lab = np.load(W_ / 'emitlab.npy')
    systems = []
    for s in spec:
        k = s['cluster']
        c, ax, half = box_of(pts[lab == k])
        systems.append(dict(s, c=c, ax=ax, half=half, kind=s['kit']))
    GREEN = (0.42, 1.0, 0.22)
    COATS = [('Bleed', (0.9, 0.06, 0.05)), ('Weakness', (0.95, 0.85, 0.25)), ('Fire Oil', (1.0, 0.5, 0.12)), ('Drain', (0.8, 0.1, 0.45)),
             ('Paralysis', (0.5, 0.92, 1.0)), ('Frenzy', (1.0, 0.18, 0.85))]
    frames = []; cache = {}
    t2 = [s for s in systems]
    idle = [s for s in t2 if s['when'] == 'i']
    seg = [('Base', 'just the weapon', {}, None, GREEN),
           ('Tier I', 'symbols and cracks pulse a green glow', {'glow': (1.0, (2.8, 0.15, 1.25))}, None, GREEN),
           ('Tier II', '+ acid mist and particles from the cracks and runes', {'glow': (1.0, (2.8, 0.15, 1.25))}, idle, GREEN),
           ('Legendary', '+ the blade edge glows acid green', {'glow': (1.0, (2.8, 0.15, 1.25)), 'edge': (1.3, (3.6, 0.75, 1.25))}, idle, GREEN)]
    for name, col in COATS:
        seg.append((f'Legendary + {name} coat', 'the same effects in the coat\'s colour', {'glow': (1.0, (2.8, 0.15, 1.25)), 'edge': (1.3, (3.6, 0.75, 1.25))}, idle, col))
    for i, (title, sub, lay, sysl, col) in enumerate(seg):
        sf = None
        if sysl is not None:
            for s in sysl: s['tint'] = col
            sf = simulate(sysl, FRAMES, seed=11 + i)
        compose(work, lay, {k: col for k in lay}, sf, clip, 0.0, f"Herbalist's Sickle - {title}", sub, frames, cache)
        print('segment', title, flush=True)
    path = OUT / 'sickle_reel.mp4'
    write_reel(frames, path)
    print('reel', path)


# ------------------------------------------------------------------ the Catalyst Wand
def catalyst_passes():
    """the wand turning; two renders a frame - at rest and pouring - each with its glass ball see-through and the six poisons' liquids
    inside it (three nested shells, as tools/catalystlook.py writes them, their swirl turning faster as it pours), and pouring, the
    beam's six strands braided out of the ball"""
    import bpy
    import blendturn as BT, catalystlook as CL
    BT.RES = RES; BT.SPP = SPP; BT.OUT = OUT
    os.environ['FOCUS'] = '20,15'
    piv, work = BT.scene_for(os.environ.get('CATNAME', 'catalyst'), os.environ.get('CATNIF', 'alchemist/catalystwand.nif'))
    sc = bpy.context.scene
    parts = [o for o in sc.objects if o.type == 'MESH']
    for o in parts:   # (the glass ball: see-through, as the game draws it)
        for sl in o.material_slots:
            m = sl.material
            if m is None or not m.node_tree: continue
            imgs = [n_.image.filepath for n_ in m.node_tree.nodes if n_.type == 'TEX_IMAGE' and n_.image]
            if any('glass' in pathlib.Path(i_).name for i_ in imgs):
                bs = m.node_tree.nodes['Principled BSDF']
                bs.inputs['Transmission Weight'].default_value = 0.92; bs.inputs['Roughness'].default_value = 0.05; bs.inputs['IOR'].default_value = 1.2
                bs.inputs['Alpha'].default_value = 0.35
    ref = parts[0]
    # the liquids: spheres in the model's own frame, children of the model so they turn with it
    def liquid(name, r, k, twist):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=r)
        o = bpy.context.active_object; o.name = name
        me = o.data
        col = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
        for i, v in enumerate(me.vertices):
            x, y, z = v.co
            a = (math.atan2(y, x) / (2 * math.pi) + k / 3 + 0.25 * (z / r + 1) * twist) % 1.0
            c = CL.mix(a)
            col.data[i].color = (*c, 1.0)
        o.location = (CL.CEN[0], CL.CEN[1], CL.CEN[2])
        o.parent = ref; o.matrix_parent_inverse.identity()
        o.rotation_mode = 'XYZ'; o.rotation_euler = (math.pi / 2, 0, 0)
        m = bpy.data.materials.new(name + '_m'); m.use_nodes = True; nt = m.node_tree
        for n_ in list(nt.nodes): nt.nodes.remove(n_)
        out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission'); tr = nt.nodes.new('ShaderNodeBsdfTransparent')
        mx = nt.nodes.new('ShaderNodeMixShader'); add = nt.nodes.new('ShaderNodeAddShader')
        attr = nt.nodes.new('ShaderNodeVertexColor'); attr.layer_name = 'Col'
        tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.name = 'map'
        nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 2.2; nz.inputs['Detail'].default_value = 6.0; nz.inputs['Distortion'].default_value = 2.5
        ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].position = 0.48; ramp.color_ramp.elements[1].position = 0.68
        mul = nt.nodes.new('ShaderNodeMixRGB'); mul.blend_type = 'MULTIPLY'; mul.inputs['Fac'].default_value = 1.0
        nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], nz.inputs['Vector'])
        nt.links.new(nz.outputs['Fac'], ramp.inputs['Fac']); nt.links.new(attr.outputs['Color'], mul.inputs[1]); nt.links.new(ramp.outputs['Color'], mul.inputs[2])
        nt.links.new(mul.outputs['Color'], em.inputs['Color']); em.inputs['Strength'].default_value = 2.2; em.name = 'em'
        nt.links.new(em.outputs[0], add.inputs[0]); nt.links.new(tr.outputs[0], add.inputs[1]); nt.links.new(add.outputs[0], out.inputs['Surface'])
        o.data.materials.append(m)
        return o, m
    liqs = [liquid('liq0', CL.R * 0.86, 0, 1.0), liquid('liq1', CL.R * 0.68, 1, -1.4), liquid('liq2', CL.R * 0.48, 2, 2.2)]
    # the beam as tools/catalystlook.py writes it: a pale core and six thin strands wound tight round it (six turns a 256-unit piece)
    beam = []
    # (Dec 21, 18:35: each poison a soft-edged shell of flowing, swirling energy (its dark parts clear), a hot thread down its middle,
    # each flickering on its own beat and thicker/thinner along it; all additive so crossing strands mix their colours)
    flick = (0.23, 0.31, 0.37, 0.29, 0.43, 0.34)
    strands = [('core', None, (0.92, 0.95, 1.0), 0.22, 0.0, 0.3, 0.41, 0.0, False)]
    for k in range(6):
        c = tuple(CL.COLS[k])
        strands.append(('shell', k, c, 0.3, 0.9, 0.9, flick[k], 0.3, True))
        strands.append(('hot', k, tuple(0.75 * np.array(c) + 0.25), 0.06, 0.9, 0.7, flick[k] * 1.3, 0.35, False))
    for si, (kind, k, c, rad, braid, gain, per, lump, flow) in enumerate(strands):
        pts = []; rads = []
        ph0 = k / 6 if k is not None else 0.0
        for j in range(721):
            t = j / 720; yy = -CL.R * 0.3 + t * 90.0; th = 2 * math.pi * 21.0 * (yy / 256.0) + 2 * math.pi * ph0
            br = braid * min(1.0, 0.15 + max(yy, 0) / 15.0)
            pts.append((br * math.cos(th), CL.CEN[1] + CL.R * 0.85 + yy, br * math.sin(th)))
            tt = yy / 256.0
            lm = 1.0 + lump * (0.6 * math.sin(2 * math.pi * 7 * tt + 6 * math.pi * ph0) + 0.4 * math.sin(2 * math.pi * 17 * tt + 2 * math.pi * ph0))
            rads.append(min(1.0, 0.25 + j / 30) * lm)
        cu = bpy.data.curves.new(f'strand{si}', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = rad; cu.bevel_resolution = 4
        sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
        for i, p in enumerate(pts): sp.points[i].co = (*p, 1); sp.points[i].radius = rads[i]
        o = bpy.data.objects.new(f'strand{si}', cu); sc.collection.objects.link(o)
        o.parent = ref; o.matrix_parent_inverse.identity()
        m = bpy.data.materials.new(f'strand{si}_m'); m.use_nodes = True; nt = m.node_tree
        for n_ in list(nt.nodes): nt.nodes.remove(n_)
        out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission'); em.name = 'em'
        tr = nt.nodes.new('ShaderNodeBsdfTransparent'); ad = nt.nodes.new('ShaderNodeAddShader')
        tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.name = 'map'
        nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.4 if flow else 0.6; nz.inputs['Detail'].default_value = 6.0
        if flow: nz.inputs['Distortion'].default_value = 1.2
        ramp = nt.nodes.new('ShaderNodeValToRGB'); e0, e1 = ramp.color_ramp.elements
        if flow: e0.position, e0.color, e1.position = 0.42, (0, 0, 0, 1), 0.72   # (the dark half clear: wisps of energy, not a solid tube)
        else: e0.position, e0.color, e1.position = 0.25, (0.55, 0.55, 0.55, 1), 0.75
        mul = nt.nodes.new('ShaderNodeMixRGB'); mul.blend_type = 'MULTIPLY'; mul.inputs['Fac'].default_value = 1.0; mul.inputs[1].default_value = (*c, 1)
        lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.5
        inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
        sq = nt.nodes.new('ShaderNodeMath'); sq.operation = 'POWER'; sq.inputs[1].default_value = 1.6   # (soft edges)
        sm = nt.nodes.new('ShaderNodeMath'); sm.operation = 'MULTIPLY'; sm.name = 'gain'; sm.inputs[1].default_value = gain
        nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], nz.inputs['Vector']); nt.links.new(nz.outputs['Fac'], ramp.inputs['Fac'])
        nt.links.new(ramp.outputs['Color'], mul.inputs[2]); nt.links.new(mul.outputs['Color'], em.inputs['Color'])
        nt.links.new(lw.outputs['Facing'], inv.inputs[1]); nt.links.new(inv.outputs[0], sq.inputs[0]); nt.links.new(sq.outputs[0], sm.inputs[0])
        nt.links.new(sm.outputs[0], em.inputs['Strength'])
        nt.links.new(em.outputs[0], ad.inputs[0]); nt.links.new(tr.outputs[0], ad.inputs[1]); nt.links.new(ad.outputs[0], out.inputs['Surface'])
        cu.materials.append(m)
        o['gain'] = gain; o['per'] = per; o['flow'] = int(flow); o['swirl'] = (0.9 + 0.2 * (k or 0)) * (1 if (k or 0) % 2 else -1)
        beam.append(o)
    fr = work / 'passes'; fr.mkdir(exist_ok=True)
    cam = sc.camera; mats_out = []
    if os.environ.get('CATNAME'): sc.render.use_persistent_data = True; sc.cycles.use_denoising = True; sc.cycles.denoising_quality = 'FAST'; sc.cycles.denoising_prefilter = 'NONE'; sc.cycles.max_bounces = 3; sc.cycles.transparent_max_bounces = 24; sc.cycles.samples = SPP
    sc.render.image_settings.file_format = 'JPEG'
    for f in range(FRAMES):
        piv.rotation_euler = (0, 0, SWING * 0.6 * math.sin(2 * math.pi * f / FRAMES))
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        P = np.array(cam.calc_matrix_camera(dg, x=sc.render.resolution_x, y=sc.render.resolution_y))
        mats_out.append(P @ np.array(cam.matrix_world.inverted()) @ np.array(ref.matrix_world))
        t = f / FPS
        for pour in (0, 1):
            sp_ = 3.2 if pour else 1.0
            for i, (o, m) in enumerate(liqs):
                mp = m.node_tree.nodes['map']
                mp.inputs['Rotation'].default_value = (0, 0, (1 if i % 2 == 0 else -1) * t * sp_ * (1.6 - 0.3 * i))
                mp.inputs['Location'].default_value = (0, 0, t * 0.3 * sp_)
                m.node_tree.nodes['em'].inputs['Strength'].default_value = (0.75 if pour else 0.48) if os.environ.get('CATNAME') else (1.5 if pour else 0.85)
            for k, o in enumerate(beam):
                o.hide_render = not pour
                o.rotation_euler = (0, 2 * math.pi * 1.5 * t, 0)   # (the braid turns round its own line, as in game)
                o.location = (0, 0, 0)
                m = o.data.materials[0]; mp_ = m.node_tree.nodes['map']
                mp_.inputs['Location'].default_value = (0, -t * (90.0 if o['flow'] else 40.0), 0)
                mp_.inputs['Rotation'].default_value = (0, 2 * math.pi * t / o['swirl'] if o['flow'] else 0, 0)
                fl = 1.0 + 0.4 * math.sin(2 * math.pi * t / o['per']) * (0.6 + 0.4 * math.sin(2 * math.pi * t / (o['per'] * 2.7)))
                m.node_tree.nodes['gain'].inputs[1].default_value = o['gain'] * fl
            sc.render.filepath = str(fr / f'{"pour" if pour else "rest"}_{f:03d}.jpg'); bpy.ops.render.render(write_still=True)
    np.save(work / 'clip.npy', np.array(mats_out))
    return work


def catalyst():
    import catalystlook as CL
    work = OUT / os.environ.get('CATNAME', 'catalyst')
    if not (work / 'clip.npy').exists() or os.environ.get('REDO'):
        catalyst_passes()
    clip = np.load(work / 'clip.npy')
    out_pts = CL.ball_points(CL.R * 1.0, CL.R * 1.35)
    systems = []
    for k, (nm, col) in enumerate(CL.POISONS):
        c, ax, half = box_of(out_pts)
        systems.append(dict(kind='mote', c=c, ax=ax, half=half, rate=14.0, life=(1.3, 0.4), size=(0.11, 0.04), speed=(1.1, 0.6), grav=0.6,
                            axis=None, decl=0, alpha=1.0, hot=1.6, fade=(0.25, 0.5), scale=(1.0, 0.4), tint=col))
    bub = CL.ball_points(0.0, CL.R * 0.7, seed=5)
    c, ax, half = box_of(bub)
    bubble = dict(kind='mote', c=c, ax=ax, half=np.minimum(half, CL.R * 0.6), rate=60.0, life=(0.7, 0.2), size=(0.07, 0.03), speed=(0.4, 0.2), grav=6.0,
                  axis=(0, 1, 0), decl=0.3, alpha=0.9, hot=1.2, fade=(0.1, 0.4), scale=(0.6, 1.2), tint=(0.95, 0.95, 0.9))
    root_at = (CL.CEN[0], CL.CEN[1] + CL.R * 0.85, CL.CEN[2])
    inflow = []
    for k, (nm, col) in enumerate(CL.POISONS):
        P = CL.ball_points(CL.R * 1.3, CL.R * 2.4, seed=7); c, ax, half = box_of(P)
        inflow.append(dict(kind='mote', c=c, ax=ax, half=half, rate=22.0, life=(0.75, 0.2), size=(0.1, 0.03), speed=(0.3, 0.2), grav=20.0,
                           axis=None, decl=0, alpha=1.0, hot=1.7, fade=(0.3, 0.35), scale=(1.0, 0.25), tint=col, attract=root_at))
    along = []
    for k, (nm, col) in enumerate(CL.POISONS):
        ys = np.linspace(root_at[1] + 6, root_at[1] + 90, 50)
        P = np.stack([np.full(50, 0.75), ys, np.zeros(50)], 1); P = np.r_[P, P * [-1, 1, 1]]
        c, ax, half = box_of(P); half = np.maximum(half, [0.9, 0.9, 0.9])
        along.append(dict(kind='mote', c=c, ax=ax, half=half, rate=18.0 * 0.35, life=(0.7, 0.25), size=(0.09, 0.03), speed=(3.0, 1.5), grav=0.0,
                          axis=None, decl=0, alpha=1.0, hot=1.7, fade=(0.15, 0.6), scale=(1.0, 0.3), tint=col))
    frames = []; cache = {}
    for nm, title, sub, sysl in (('rest', 'Catalyst Wand - at rest', "the six poisons' liquids mixing in the ball, their motes drifting round it", systems),
                                 ('pour', 'Catalyst Wand - casting', 'a bright core, the six poisons wound round it; motes flowing into it from the ball', systems + [bubble] + inflow + along)):
        sf = simulate(sysl, FRAMES, seed=3)
        for f in range(FRAMES):
            img = cv2.cvtColor(cv2.imread(str(work / 'passes' / f'{nm}_{f:03d}.jpg')), cv2.COLOR_BGR2RGB).astype(np.float32) / 255
            H, Wd = img.shape[:2]; add = np.zeros_like(img); M = clip[f]
            for p, size, a, kind, s in sf[f]:
                q = M @ np.array([*p, 1.0])
                if q[3] <= 0: continue
                x = (q[0] / q[3] * 0.5 + 0.5) * Wd; y = (1 - (q[1] / q[3] * 0.5 + 0.5)) * H
                q2 = M @ np.array([p[0] + size, p[1], p[2], 1.0]); px = float(np.clip(abs((q2[0] / q2[3] - q[0] / q[3]) * 0.5 * Wd), 1.0, 60))
                spr = cache.setdefault((kind, int(px * 2)), sprite(kind, px)); n = spr.shape[0]; x0 = int(x - n / 2); y0 = int(y - n / 2)
                xa, ya, xb, yb = max(0, x0), max(0, y0), min(Wd, x0 + n), min(H, y0 + n)
                if xa >= xb or ya >= yb: continue
                add[ya:yb, xa:xb] += spr[ya - y0:yb - y0, xa - x0:xb - x0, None] * np.array(s['tint']) * s['hot'] * a
            img = 1 - (1 - img) * np.exp(-add)
            frames.append(label((np.clip(img, 0, 1) * 255).astype(np.uint8), title, sub))
    path = OUT / (os.environ.get('CATNAME', 'catalyst') + '_reel.mp4'); write_reel(frames, path); print('reel', path)


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    if sys.argv[1] in ('sickle', 'catalyst'): {'sickle': sickle, 'catalyst': catalyst}[sys.argv[1]]()
