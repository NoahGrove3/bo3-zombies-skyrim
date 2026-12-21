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
    lay_mats = {}
    for ln, (mask, texname) in layers.items():
        png = work / f'mask_{ln}.png'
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
            add += glow + cv2.GaussianBlur(glow, (0, 0), max(1.5, RES / 260)) * 0.9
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
    os.environ.setdefault('FOCUS', '29,17')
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
           ('Tier I', 'symbols and cracks pulse a green glow', {'glow': (1.0, (2.8, 0.18, 1.7))}, None, GREEN),
           ('Tier II', '+ acid mist and particles from the cracks and runes', {'glow': (1.0, (2.8, 0.18, 1.7))}, idle, GREEN),
           ('Legendary', '+ the blade edge glows acid green', {'glow': (1.0, (2.8, 0.18, 1.7)), 'edge': (1.6, (3.6, 0.75, 1.25))}, idle, GREEN)]
    for name, col in COATS:
        seg.append((f'Legendary + {name} coat', 'the same effects in the coat\'s colour', {'glow': (1.0, (2.8, 0.18, 1.7)), 'edge': (1.6, (3.6, 0.75, 1.25))}, idle, col))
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


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    {'sickle': sickle}[sys.argv[1]]()
