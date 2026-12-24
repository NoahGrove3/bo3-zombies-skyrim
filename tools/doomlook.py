"""(Noah, Dec 21, 22:35-22:55) the Doomcaller's greatsword at its tiers - "Black smoke and cold white magic visuals on the sword", the same steps as
the sickle, the scythe and the wand:
  Base         just the weapon
  Tier I       Doom_glow, Doom_eyes_glow: the runes, the stone's cracks and the masks' eyes pulse cold white
  Tier II      PSYS_t2_*: black smoke rolling out of those runes and cracks (its own solved smoke, tools/doomsmoke.py) and fine cold white motes
  Legendary    Doom_edge_et3: the cutting edges glow cold white
    python3 tools/doomlook.py build | passes | tiers | turn"""
import json, os, shutil, subprocess, sys
import numpy as np, cv2, math
import necrolook as NL, doomsword as D, sicklelook as S
from necrolook import dds, shell, write, sysd, clusters, f2, el, TEX, MESH, T
WORK = D.WORK; COLD, PALE, SMOKE = (.74, .88, 1.0), (.86, .94, 1.0), (.13, .135, .15); rng = np.random.default_rng(2255); SM = 'textures\\CurseOfAlduin\\fx\\doom_smoke.dds'
NIF = MESH / 'classweap/doomblade.nif'


def masks():
    z = np.load(WORK / 'blade_masks.npz'); c = z['cut'].astype(np.float32); H, Wd = c.shape; w = z['w'][:, None]; x = np.abs((np.arange(Wd) % 1024 + .5 - 512) / float(z['ux']) * D.S)[None]; rows = z['rows'][:, None]
    c = c * D.sm(-13.5, -15.5, x - w) * (rows < 640); k = NL.comps(c > .4, 260, 42); c = c * cv2.dilate(k.astype(np.uint8), el(5)); core = cv2.morphologyEx((c > .45).astype(np.uint8), cv2.MORPH_OPEN, el(13)); rune = cv2.GaussianBlur(cv2.dilate(core, el(15)).astype(np.float32), (0, 0), 3)
    c = np.maximum(c, .85 * cv2.morphologyEx(c, cv2.MORPH_CLOSE, el(23)) * np.clip(rune * 1.5, 0, 1)); dd = cv2.distanceTransform((c > .3).astype(np.uint8), cv2.DIST_L2, 5); deep = np.clip(dd / 13, 0, 1) ** .7      # (hottest down in the cut, falling off up its walls)
    fl = np.clip(1 + .20 * D.noise(H, Wd, 5, 26) + .10 * D.noise(H, Wd, 2.5, 6), .45, 1.5); g = c * (.22 + .22 * rune + .75 * deep) * fl; g = np.clip(g + .30 * cv2.GaussianBlur(g, (0, 0), 7) + .22 * cv2.GaussianBlur(g, (0, 0), 24), 0, 1)
    e = np.load(WORK / 'mask_eyes.npz'); E = np.zeros((4096, 2048), np.float32); q = np.clip(e['eye'].astype(np.float32) * 1.25, 0, 1); q = (q > .5).astype(np.uint8); dd = cv2.distanceTransform(q, cv2.DIST_L2, 5); dd = dd / max(dd.max(), 1); q = np.clip(.05 * q + 1.1 * dd ** 2.6, 0, 1).astype(np.float32); q = cv2.GaussianBlur(q, (0, 0), 5) + .25 * cv2.GaussianBlur(q, (0, 0), 26); v0 = int(e['v0']); E[v0:v0 + q.shape[0], 8:8 + q.shape[1]] = q; return g, E


def edge_rows():
    r, w, th = D.blade_lines(); k = (r > 14) & (r < 692); return r[k], w[k], th[k]


def build():
    src = WORK / 'new.nif'; g, E = masks(); gt, et = dds(g, TEX / 'doomblade_runeglow.dds'), dds(E, TEX / 'doomblade_eyes.dds', mips=8); white = dds(np.ones((32, 32), np.float32), TEX / 'doomblade_edgeline.dds', mips=1)
    subprocess.run(['cp', src, NIF], check=True); S.run(T / 'nifobj', NIF, WORK / 'doom.obj'); V, Tc, N, G = S.load_obj(WORK / 'doom.obj'); n = lambda a: [k for k in G if k.startswith(a)]; fat = cv2.dilate(g, el(41)); fe = cv2.dilate(E, el(31)); L = []; P_ = 'pulse=2.80,0.15,1.25'
    for s in 'FB': shell(L, f'Doom_glow_{s}', f'tex={gt} color={f2(COLD)},1 scale=1.6 blend=add single=0 {P_}', V, Tc, N, G, n(f'DB_blade_{s}'), lambda f: S.texel(fat, Tc[f[:, 1]]).max() > .02, lambda v, t: 1.0, .012); shell(L, f'Doom_eyes_glow_{s}', f'tex={et} color={f2(COLD)},1 scale=1.5 blend=add single=0 {P_}', V, Tc, N, G, n(f'DB_mask_{s}'), lambda f: S.texel(fe, Tc[f[:, 1]]).max() > .02, lambda v, t: 1.0, .012)
    L.append(f'shape Doom_edge_et3 tex={white} color={f2(PALE)},1 scale=1.8 blend=add single=0 pulse=3.6,0.75,1.25'); r, w, th = edge_rows(); q = np.unique(np.linspace(0, len(r) - 1, 240).astype(int)); r, w, th = r[q], w[q], th[q]; ds = (0, .05, .12, .22, .36, .60); b = 0
    fo = np.ones(len(r))
    for sx in (-1, 1):
        for sz in (-1, 1):
            for i in range(len(r)):
                fw = min(13.0, .34 * w[i])
                for d in ds: dd = min(d, w[i] / D.S * .98); z = th[i] / D.S * min(1, dd * D.S / fw) ** .93; L.append('v %.4f %.4f %.4f .5 .5 1 1 1 %.3f' % (sx * (w[i] / D.S - dd + .008), D.Yof(r[i]), sz * (z + .014), math.exp(-d / .16) * fo[i] * (d < .5)))
            for i in range(len(r) - 1):
                for j in range(len(ds) - 1): a = b + i * len(ds) + j; e = a + len(ds); L += [f't {a} {e} {e + 1}', f't {a} {e + 1} {a + 1}']
            b += len(r) * len(ds)
    write(L, NIF, NIF); P = []
    for k in n('DB_blade_'): F = G[k]; P.append(V[F[:, :, 0]].mean(1)[S.texel(g, Tc[F[:, :, 1]].mean(1)) > .25])
    P = np.concatenate(P); P = P[rng.choice(len(P), min(3600, len(P)), replace=False)]; sy = []
    for side in (1, -1):
        for i, c in enumerate(clusters(P[P[:, 2] * side > 0], 6)):
            sh = len(c) / len(P)
            for kit, idle, fight, life, size, speed, grav, tint, al, hot, sc in (('smoke', 100, 180, (2.0, .5), (.56, .18), (1.5, .8), 2.2, SMOKE, .56, 1.0, (.45, 2.2)), ('mote', 90, 190, (1.3, .4), (.034, .014), (1.6, .9), 2.8, COLD, 1.0, 1.8, None)):
                for when, rt in (('i', idle), ('f', fight - idle)): sy.append(sysd(f"PSYS_t2_{when}_{kit}{'ab'[side < 0]}{i}", kit, c, rt * sh, life, size, speed, grav, tint, al, hot, (0, 1, 0) if kit == 'smoke' else None, (.95, .35) if kit == 'smoke' else None, (.18, .6), sc))
    import weaponvfx as W; W.BLSHEET = {'smoke': SM}; NL.WORK = WORK; NL.graft(NIF, sy, 'doom'); print('doomblade: %d emit points, %d systems' % (len(P), len(sy)))


# ------------------------------------------------------------------ previews
OUT = D.ROOT / 'build/blendlook/doom'; FPS = 30
def passes(name, frames, res, rx, foc, ang, layers=True):
    """each frame's plain model (with its cover), the two lights alone, and where the camera stood"""
    os.environ.pop('FOCUS', None)
    if foc: os.environ['FOCUS'] = foc
    import bpy, blendturn as BT
    BT.RES, BT.SPP, BT.OUT = res, 14, OUT; OUT.mkdir(parents=True, exist_ok=True); g, E = masks(); solid = 'classweap/_doom_solid.nif'; subprocess.run(['cp', WORK / 'new.nif', MESH / solid], check=True); piv, w = BT.scene_for(name, solid); (MESH / solid).unlink(); sc = bpy.context.scene; sc.render.resolution_x = rx; sc.render.film_transparent = True; sc.render.use_persistent_data = True; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'; sc.world.node_tree.nodes['Background'].inputs[0].default_value = (.16, .17, .19, 1)
    parts = [o for o in sc.objects if o.type == 'MESH']; plain = {o.name: [s.material for s in o.material_slots] for o in parts}; hx = np.abs((np.arange(2048) % 1024 + .5 - 512) / 88.0 * D.S)[None]; z = np.load(WORK / 'blade_masks.npz'); ed = np.exp(-np.clip(z['w'][:, None] - hx, 0, None) / D.S / .16).astype(np.float32) * (np.arange(4096)[:, None] < 4060); mats = {}
    for ln, im in (('glow', (g, E)), ('edge', (ed, E * 0))):
        for tag, a in (('blade', im[0]), ('hilt', im[1])):
            p = w / f'{ln}_{tag}.png'; cv2.imwrite(str(p), (np.clip(a, 0, 1) * 255).astype(np.uint8)); m = bpy.data.materials.new(ln + tag); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(str(p)); t.image.colorspace_settings.name = 'Non-Color'; e = nt.nodes.new('ShaderNodeEmission'); o = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(t.outputs['Color'], e.inputs['Color']); nt.links.new(e.outputs[0], o.inputs['Surface']); mats[ln, tag] = m
    which = lambda m0: 'blade' if any('blade_blade' in n.image.filepath for n in m0.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image) else 'hilt'; clip = []; fr = w / 'p'; fr.mkdir(exist_ok=True); sun = [o for o in sc.objects if o.type == 'LIGHT']
    for f in range(frames):
        piv.rotation_euler = (0, 0, math.radians(ang(f))); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); cam = sc.camera; clip.append(np.array(cam.calc_matrix_camera(dg, x=rx, y=res)) @ np.array(cam.matrix_world.inverted()) @ np.array(parts[0].matrix_world))
        twin = next((k for k in range(f) if abs(ang(k) - ang(f)) < 1e-6), None)            # (a swing passes each angle twice: drawn once)
        if twin is not None: [shutil.copy(fr / f'{k}{twin:03d}.png', fr / f'{k}{f:03d}.png') for k in (('b', 'glow', 'edge') if layers else ('b',))]; continue
        sc.cycles.samples = 14; sc.cycles.use_denoising = True; sc.view_settings.view_transform = 'AgX'; sc.render.filepath = str(fr / f'b{f:03d}.png'); bpy.ops.render.render(write_still=True)
        if not layers: continue
        sc.view_settings.view_transform = 'Raw'; sc.view_settings.look = 'None'; sc.cycles.samples = 8; sc.cycles.use_denoising = False
        for ln in ('glow', 'edge'):
            for o in parts:
                for i, s in enumerate(o.material_slots): s.material = mats[ln, which(plain[o.name][i])]
            sc.render.filepath = str(fr / f'{ln}{f:03d}.png'); bpy.ops.render.render(write_still=True)
        for o in parts:
            for i, s in enumerate(o.material_slots): s.material = plain[o.name][i]
        sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    np.save(w / 'clip.npy', np.array(clip)); return w


def systems(fight=False):
    import blendlook as B; out = []
    for s in json.loads((WORK / 'doom_psys.json').read_text()):
        if not fight and '_f_' in s['name']: continue
        c, ax, half = B.box_of(np.array(s['P'])); s = dict(s, c=c, ax=ax, half=half, kind=s['kit'], decl=(s['decl'] or (0, 0))[0]); s.pop('P'); out.append(s)
    return out


_sheet = None
def backdrop(h, w):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32); d = np.hypot((x / w - .5) * 1.1, y / h - .45); a = np.clip(.40 - .30 * d, .1, 1); return np.dstack([a * 1.10, a, a * .93]).astype(np.float32)


EXTRA = ()          # (another weapon's own lights: name, gain, pulse, colour - tools/remakelook.py)
def compose(w, f, tier, parts, t, clip, seed=0):
    """the frame as the game lays it: smoke and motes behind the blade, the model with its lights, then those in front"""
    global _sheet
    if _sheet is None: _sheet = cv2.imread(str(WORK / 'smoke_sheet.png'), -1).astype(np.float32) / 255
    b = cv2.imread(str(w / 'p' / f'b{f:03d}.png'), -1).astype(np.float32) / 255; h, wd = b.shape[:2]; img = backdrop(h, wd); M = clip; mid = (M @ np.array([0, 40, 0, 1.0]))[3]; add = np.zeros_like(img)
    def lay(which):
        nonlocal img
        for p, size, a, kind, s in parts or ():
            q = M @ np.array([*p, 1.0]); back = q[3] > mid
            if back != which: continue
            x, y = (q[0] / q[3] * .5 + .5) * wd, (1 - (q[1] / q[3] * .5 + .5)) * h; px = abs(size / q[3] * M[1, 1] * .5 * h) if 0 else size * np.linalg.norm(M[1, :3]) / q[3] * .5 * h
            if kind == 'mote':
                px = float(np.clip(px * .55, .55, 4)); n = int(px * 7) | 1; g = cv2.getGaussianKernel(n, px * .62); g = (g @ g.T); g = g / g.max() * a * 1.5 * min(1, px / .8); X, Y = int(x - n / 2), int(y - n / 2)
                if X < 0 or Y < 0 or X + n >= wd or Y + n >= h: continue
                img[Y:Y + n, X:X + n] += g[..., None] * np.array(tuple(s.get('tint') or COLD)[::-1]) * .95; continue
            k = (hash((round(float(s['c'][0]), 3), s['name'], round(size * 0, 1))) ^ s.get('_i', 0)); idn = parts_id(p, s); fr_ = int(min(15, (1 - a_age(a, s)) * 16)) if 0 else idn % 16; ang = idn * 37 % 360; n = max(4, int(px * 2)); X, Y = int(x - n / 2), int(y - n / 2); i, j = divmod(fr_, 4); c = cv2.resize(_sheet[i * 512:i * 512 + 512, j * 512:j * 512 + 512], (n, n), interpolation=cv2.INTER_AREA if n < 512 else cv2.INTER_LINEAR); c = cv2.warpAffine(c, cv2.getRotationMatrix2D((n / 2, n / 2), ang, 1), (n, n)); xa, ya, xb, yb = max(X, 0), max(Y, 0), min(X + n, wd), min(Y + n, h)
            if xa >= xb or ya >= yb: continue
            c = c[ya - Y:yb - Y, xa - X:xb - X]; al = c[..., 3:] * a; img[ya:yb, xa:xb] = img[ya:yb, xa:xb] * (1 - al) + c[..., :3] * np.array(SMOKE[::-1]) * 1.45 * al
    lay(True); a = b[..., 3:]; img = img * (1 - a) + b[..., :3] * a; pulse = lambda per, lo, hi: lo + (hi - lo) * .5 * (1 - math.cos(2 * math.pi * t / per))
    for ln, on, gain, col in (('glow', tier >= 1, 1.6 * pulse(2.8, .15, 1.25), COLD), ('edge', tier >= 3, 1.8 * pulse(3.6, .75, 1.25), PALE), *((n_, True, g_ * pulse(*pu), c_) for n_, g_, pu, c_ in EXTRA)):
        if not on: continue
        e = cv2.imread(str(w / 'p' / f'{ln}{f:03d}.png'), -1).astype(np.float32) / 255; e = (e[..., 0] * e[..., 3])[..., None] * np.array(col[::-1], np.float32) * gain; add += e * .8 + cv2.GaussianBlur(e, (0, 0), h / 260) * .4 + cv2.GaussianBlur(e, (0, 0), h / 70) * .16
    img = 1 - (1 - np.clip(img, 0, 1)) * np.exp(-add); lay(False); return np.clip(img, 0, 1)


def parts_id(p, s): return s['_id']
def a_age(a, s): return 0


def sim(sy, frames, seed):
    """blendlook's own births, each puff given a face and a turn it keeps"""
    import blendlook as B; r = np.random.default_rng(seed); dt = 1 / FPS; live, out = [], []
    for f in range(-75, frames):
        for s in sy:
            for _ in range(r.poisson(s['rate'] * dt)):
                p = s['c'] + s['ax'] @ ((r.random(3) * 2 - 1) * s['half']); d = np.array(s['axis'] or r.normal(0, 1, 3), float) + (r.normal(0, s['decl'], 3) if s['axis'] else 0); d /= np.linalg.norm(d); v = d * max(0, s['speed'][0] + r.uniform(-1, 1) * s['speed'][1]); live.append([p, v, 0.0, max(.3, s['life'][0] + r.uniform(-1, 1) * s['life'][1]), B.GAME_SIZE(max(.02, s['size'][0] + r.uniform(-1, 1) * s['size'][1])), dict(s, _id=int(r.integers(1 << 20)))])
        keep = []
        for q in live:
            q[2] += dt
            if q[2] < q[3]: q[1] = q[1] + np.array([0, q[5]['grav'], 0]) * dt * .5; q[0] = q[0] + q[1] * dt; keep.append(q)
        live = keep
        if f >= 0: out.append([(p.copy(), z * (s['scale'][0] + (s['scale'][1] - s['scale'][0]) * a / l), min(1, a / l / s['fade'][0]) * min(1, (1 - a / l) / s['fade'][1]) * s['alpha'], s['kind'], s) for p, v, a, l, z, s in live])
    return out


def label(im, text, sub, scale=1.0):
    from PIL import Image, ImageDraw, ImageFont
    I = Image.fromarray((im[..., ::-1] * 255).astype(np.uint8)); d = ImageDraw.Draw(I); F = lambda n, s: ImageFont.truetype(f'/usr/share/fonts/truetype/dejavu/DejaVuSans{n}.ttf', int(s * scale)); d.text((20, 16), text, (240, 240, 238), F('-Bold', 26)); d.text((20, 16 + int(36 * scale)), sub, (205, 208, 212), F('', 15)); return np.array(I)[..., ::-1]


def reel(path, frames):
    p = None
    for im in frames:
        if p is None: p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{im.shape[1]}x{im.shape[0]}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p', str(path) + '.t.mp4'], stdin=subprocess.PIPE)
        p.stdin.write(im.tobytes())
    p.stdin.close(); p.wait(); os.replace(str(path) + '.t.mp4', path)


NT = 84; LOOPS = 2
def tiers(frames=None, still=None, part=None):
    w = OUT / 'full'; c = OUT / 'close'; Cw = np.load(w / 'clip.npy'); Cc = np.load(c / 'clip.npy') if (c / 'clip.npy').exists() else None; idle = sim(systems(), NT * LOOPS, 5); T_ = (('Base', 'just the weapon', 0), ('Tier I', 'runes, cracks and eyes pulse', 1), ('Tier II', '+ black smoke and cold sparks', 2), ('Legendary', '+ the edges glow', 3)); r = range(NT) if frames is None else frames
    def gen():
        q = r if frames else range(NT * LOOPS)
        for f in (() if part == 'close' else q): yield np.hstack([label(compose(w, f % NT, k, idle[f] if k >= 2 else None, f / FPS, Cw[f % NT]), a, b) for a, b, k in T_]).copy()
        for k, a, b in () if part == 'full' else ((2, 'Tier II, close', 'black smoke rolls out of the runes and cracks'), (3, 'Legendary, close', '+ both edges glow cold white')):
            for f in (r if frames else range(NT if k == 2 else NT * LOOPS)): yield label(compose(c, f % NT, k, idle[f], f / FPS, Cc[f % NT]), a, b, 1.1)
    if still:
        for i, im in enumerate(gen()): cv2.imwrite(str(WORK / f'{still}{i}.jpg'), im)
    else: reel(D.ROOT / f"build/blendlook/Doomcaller sword {dict(full='2 tiers', close='3 close up')[part]}.mp4", gen())


def turn():
    w = passes('turn', 96, 1080, 1160, None, lambda f: 360 * f / 96, False); q = cv2.imread(str(D.ROOT / 'references/doomcaller/sword_front.png')).astype(np.float32)[:, 1023 - 380:1023 + 380] / 255; q = cv2.resize(q, (712, 1080), interpolation=cv2.INTER_AREA); q = np.hstack([np.full((1080, 24, 3), .745, np.float32), q, np.full((1080, 24, 3), .745, np.float32)])
    left = label(q * .92, 'Your picture', ''); left[16:50, 16:230] = left[16:50, 16:230]
    def gen():
        for f in range(192): b = cv2.imread(str(w / 'p' / f'b{f % 96:03d}.png'), -1).astype(np.float32) / 255; a = b[..., 3:]; yield np.hstack([left, label(backdrop(1080, 1160) * (1 - a) + b[..., :3] * a, 'The 3D model', 'built from your front, back and side pictures')]).copy()
    reel(D.ROOT / 'build/blendlook/Doomcaller sword 1 model.mp4', gen())


if __name__ == '__main__':
    if sys.argv[1] == 'turn': turn()
    a = sys.argv[1]
    if a == 'build': build()
    if a == 'passes':
        n = int(sys.argv[2]) if len(sys.argv) > 2 else NT; sw = lambda f: 32 * math.sin(2 * math.pi * f / NT)
        only = sys.argv[3] if len(sys.argv) > 3 else ''
        if only != 'close': passes('full', n, 1080, 480, '22,92', sw)
        if only != 'full': passes('close', n, 720, 1280, '19,33', lambda f: 6 + 34 * math.sin(2 * math.pi * f / NT))
    if a == 'still': np.save(OUT / 'full/clip.npy', np.repeat(np.load(OUT / 'full/clip.npy')[:1], 60, 0)); np.save(OUT / 'close/clip.npy', np.repeat(np.load(OUT / 'close/clip.npy')[:1], 60, 0)); [shutil.copy(OUT / d / 'p' / f'{k}000.png', OUT / d / 'p' / f'{k}042.png') for d in ('full', 'close') for k in ('b', 'glow', 'edge')]; tiers([42], 'tier')
    if a == 'tiers': tiers(part=sys.argv[2])
