"""(Noah, Dec 17, 12:50-13:15: batch A - the Echo Altar trials' pieces from his ElevenLabs pictures, references/eleven2/; "include the
visual effects for magic and abilities with the new particle textures you made, because those look really good")

Solid pieces, each cut on his picture's outline as the altar's stones were (tools/altarstones.py build: his picture at full detail on
the front, mirrored on the back, a blended wall between; its light taken out of the paint as a glow map the game lights and breathes):
  trial/rotseal.nif       Purge the Rot's seal - the violet rune disc in its roots
  trial/totem.nif         Shoot the Totems' dragon skull on its carved stand - its eye and runes violet
  trial/runestone.nif     Capture the Stones' standing stone - its runes blue
  trial/markedstone.nif   the Marked One's altar stone - its rune blue
  trial/echoshard.nif     an Echo Shard - the crystal and its rune
Spectral pieces, his picture itself in light (additive: his black backdrop is nothing):
  trial/raven.nif         a Spirit Raven - body and two wings on their own nodes (WL, WR - src/CurseTrials.inl beats them)
  trial/wraith.nif        a Wraith's spectral body, always upright and facing you (it rides on the wraith)
  fx/night_beam.nif       the red beam the night's dead come down in - its core and arcs, the cracked glowing ground at its foot
  fx/blood_moon.nif       the Blood Moon - a great red moon hung low over the city
Each with its particles in the altar's style (fine motes, sparks, dust - real Skyrim particle systems, tools/modelconv/psysgraft), the
same numbers the preview runs.

    python3 tools/trialpieces.py build     -> the models and their textures (assets/fx)
    python3 tools/trialpieces.py preview   -> build/trialpieces/trial_preview.mp4 (each beside his picture)"""
import math, os, pathlib, subprocess, sys
import numpy as np
import cv2
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import altarstones as AS
import trialsolids as TS

REF = ROOT / 'references' / 'eleven2'
OUT = ROOT / 'build' / 'trialpieces'; OUT.mkdir(parents=True, exist_ok=True)
FX = ROOT / 'assets' / 'fx'
TEXD = FX / 'Textures' / 'CurseOfAlduin' / 'trial'
MESHD = FX / 'Meshes' / 'CurseOfAlduin'
TOOLS = pathlib.Path('/home/claude/tools')
DONOR = os.environ.get('COA_VFX', '/tmp/claude-0/vfx') + '/meshes/dlc02/effects/dlc2castlekarstaagtorch.nif'
GT = 'CurseOfAlduin\\trial\\'
VIOLET = (0.62, 0.22, 1.00)
BLUE = (0.25, 0.62, 1.00)
RED = (1.00, 0.12, 0.06)
rng = np.random.default_rng(1217)

# name, picture, height, thickness, texture height, grid cells, hue of its light, its light's colour, glow cut, stands on its foot
SOLID = [
    ('rotseal', 'rot_seal.png', 150.0, 0.30, 2048, 50, 'violet', VIOLET, 0.14, True),
    ('totem', 'trial_totem.png', 75.0, 0.55, 2048, 50, 'violet', VIOLET, 0.17, True),
    ('runestone', 'trial_runestone.png', 170.0, 0.34, 2048, 50, 'blue', BLUE, 0.09, True),
    ('markedstone', 'trial_markedstone.png', 40.0, 0.38, 2048, 40, 'blue', BLUE, 0.09, False),
    ('echoshard', 'trial_echoshard.png', 30.0, 0.45, 1024, 30, 'blue', BLUE, 0.05, False),
]


def dds(src, name, alpha=False, size=2048):
    TEXD.mkdir(parents=True, exist_ok=True)
    im = Image.open(src) if not isinstance(src, Image.Image) else src
    im = im.convert('RGBA' if alpha else 'RGB')
    if size and max(im.size) > size:
        k = size / max(im.size); im = im.resize((max(4, int(im.width * k) // 4 * 4), max(4, int(im.height * k) // 4 * 4)), Image.LANCZOS)
    else:
        im = im.resize((max(4, im.width // 4 * 4), max(4, im.height // 4 * 4)), Image.LANCZOS)
    import assets
    assets.write_dds_mips(im, TEXD / name, 'DXT5' if alpha else 'DXT1')
    return GT + name


# ------------------------------------------------------------------------------------------------ particles (the altar's kit)
def sysdef(name, pts, rate, life, size, speed, grav, col, alpha, fade=(0.12, 0.6), scale=(1.0, 0.5), axis=None, decl=None,
           once=None, radial=False, world=False, hot=1.0):
    """one particle system - written for the game (psysgraft) and run the same way in the preview"""
    return dict(name=name, pts=pts, rate=rate, life=life, size=size, speed=speed, grav=grav, col=col, alpha=alpha, fade=fade,
                scale=scale, axis=axis, decl=decl, once=once, radial=radial, world=world, hot=hot)


def spec_lines(systems):
    L = []
    for k, s in enumerate(systems):
        mode = f'm{k}'
        for p in s['pts']:
            if len(p) == 6: L.append('pointn {} {:.2f} {:.2f} {:.2f} {:.4f} {:.4f} {:.4f}'.format(mode, *p))
            else: L.append('point {} {:.2f} {:.2f} {:.2f}'.format(mode, *p))
    for k, s in enumerate(systems):
        c = s['col']; pk = [min(1.0, x * s['hot']) for x in c]
        L += [f'sys {s["name"]} {DONOR} 2 m{k}', f'set rate {s["rate"]}', 'set life {} {}'.format(*s['life']), 'set size {} {}'.format(*s['size']),
              'set speed {} {}'.format(*s['speed']), f'set grav {s["grav"]}', 'set scale {} {}'.format(*s['scale']),
              'set c1 {:.3f} {:.3f} {:.3f} 0'.format(*c), 'set c2 {:.3f} {:.3f} {:.3f} {:.3f}'.format(*pk, s['alpha']),
              'set c3 {:.3f} {:.3f} {:.3f} 0'.format(*c), 'set fade {} {}'.format(*s['fade'])]
        if s['axis']: L.append('set axis {} {} {}'.format(*s['axis']))
        if s['decl']: L.append('set declination {} {}'.format(*s['decl']))
        if s['once']: L.append(f'set once {s["once"]}')
        span = s['life'][0] + s['life'][1]
        L.append(f'set max {int(min(4000, max(64, s["rate"] * (min(s["once"], span) if s["once"] else span) * 1.3)))}')
        if s['radial']: L.append('set radial 1')
        if s['world']: L.append('set world 1')
    return L


def graft(nif, systems, tag):
    spec = OUT / f'{tag}_psys.txt'
    spec.write_text('\n'.join(spec_lines(systems)) + '\n')
    r = subprocess.run([str(TOOLS / 'psysgraft'), str(nif) if nif.exists() else 'NEW', str(nif), str(spec)], capture_output=True, text=True)
    print(' ', tag, 'particles |', (r.stdout.strip().splitlines() or [''])[-1] if r.returncode == 0 else 'FAILED ' + r.stderr.strip()[-300:])
    if r.returncode: raise SystemExit(1)


# ------------------------------------------------------------------------------------------------ the solid pieces
def model_frame(name, ground):
    """the piece's obj as the game has it: stood on its foot (ground 1) or centred (ground 0)"""
    V, T, F = read_obj(OUT / f'{name}.obj')
    lo, hi = V.min(0), V.max(0)
    off = np.array([-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2] if ground else -(lo[2] + hi[2]) / 2], np.float32)
    return V + off, T, F, off


def read_obj(p):
    import altarpreview as AP
    return AP.read_obj(p)


def glow_points(name, ground, n, thresh=0.35):
    """points on the piece's lit runes and cracks (its own triangles where its glow map is bright), front and back"""
    V, T, F, _ = model_frame(name, ground)
    g = np.asarray(Image.open(OUT / f'{name}_g.png').convert('L'), np.float32) / 255
    tris = [(a, b, c) for m, a, b, c in F if not m.endswith('_side')]
    out, tries = [], 0
    while len(out) < n and tries < n * 400:
        tries += 1
        a, b, c = tris[rng.integers(len(tris))]
        u, v = rng.random(), rng.random()
        if u + v > 1: u, v = 1 - u, 1 - v
        w = 1 - u - v
        uv = T[a[1]] * w + T[b[1]] * u + T[c[1]] * v
        if g[int((1 - uv[1] % 1) * (g.shape[0] - 1)), int((uv[0] % 1) * (g.shape[1] - 1))] < thresh: continue
        p = V[a[0]] * w + V[b[0]] * u + V[c[0]] * v
        out.append(tuple(float(x) for x in p))
    return out


def edge_points(name, ground, n, zmax=None, zmin=None):
    """points round the piece's rim (its wall), optionally within a height band"""
    V, T, F, _ = model_frame(name, ground)
    side = [(a, b, c) for m, a, b, c in F if m.endswith('_side')]
    out, tries = [], 0
    while len(out) < n and tries < n * 400:
        tries += 1
        a, b, c = side[rng.integers(len(side))]
        u, v = rng.random(), rng.random()
        if u + v > 1: u, v = 1 - u, 1 - v
        p = V[a[0]] * (1 - u - v) + V[b[0]] * u + V[c[0]] * v
        if zmax is not None and p[2] > zmax: continue
        if zmin is not None and p[2] < zmin: continue
        out.append(tuple(float(x) for x in p))
    return out


def solid_systems(name):
    """each piece's particles, from what is in his picture"""
    if name == 'rotseal':
        runes = glow_points('rotseal', True, 160)
        low = edge_points('rotseal', True, 60, zmax=60)
        ground = [(math.cos(a) * r, math.sin(a) * r * 0.7, 3.0) for a, r in zip(rng.uniform(0, 2 * math.pi, 120), rng.uniform(10, 130, 120))]
        drips = edge_points('rotseal', True, 120, zmax=110)
        # (round 2: his picture's violet mist pouring off the seal and pooling on the ground, and the rot dripping off its roots)
        return [sysdef('rot_mist', runes + low, 90, (3.0, 0.9), (12, 4), (10, 6), 5, VIOLET, 0.16, fade=(0.2, 0.7), scale=(0.7, 2.4), hot=1.3),
                sysdef('rot_drip', drips, 30, (1.1, 0.3), (0.6, 0.15), (2, 2), -160, VIOLET, 0.95, fade=(0.05, 0.4), scale=(1.0, 0.5), hot=1.4),
                sysdef('rot_ground', ground, 60, (3.5, 0.9), (16, 5), (6, 4), 1.0, VIOLET, 0.13, fade=(0.25, 0.7), scale=(0.8, 2.2))]
    if name == 'totem':
        eye = glow_points('totem', True, 60, thresh=0.55)
        V0, _, _, _ = model_frame('totem', True)
        top = V0[V0[:, 2] > V0[:, 2].max() * 0.72]
        crown = [tuple(float(x) for x in top[i]) for i in rng.integers(0, len(top), 80)]
        # (round 2: the violet flame rising off its crown, as in his picture, and wisps out of its eyes)
        return [sysdef('totem_flame', crown, 120, (1.0, 0.35), (4.0, 1.2), (22, 9), 16, VIOLET, 0.35, axis=(0, 0, 1), decl=(0.15, 0.12),
                       hot=1.5, fade=(0.08, 0.7), scale=(1.3, 0.3)),
                sysdef('totem_wisp', eye, 30, (1.6, 0.4), (0.55, 0.15), (10, 5), 9, VIOLET, 0.85, axis=(0, 0, 1), decl=(0.35, 0.3), hot=1.4)]
    if name == 'runestone':
        V0, _, _, _ = model_frame('runestone', True)
        hw = float(V0[:, 0].max()); hd = float(V0[:, 1].max())
        base = [(math.cos(a) * hw * rng.uniform(0.85, 1.12), math.sin(a) * hd * rng.uniform(0.9, 1.3), rng.uniform(0, 6)) for a in rng.uniform(0, 2 * math.pi, 140)]
        runes = glow_points('runestone', True, 100)
        # (round 2: his picture's blue fire licking up round the stone's foot - tongues of fine flame rising and thinning)
        return [sysdef('stone_fire', base, 240, (0.9, 0.35), (4.5, 1.5), (34, 12), 22, BLUE, 0.35, axis=(0, 0, 1), decl=(0.12, 0.1), hot=1.5,
                       fade=(0.08, 0.7), scale=(1.4, 0.3)),
                sysdef('stone_base', base, 30, (1.8, 0.5), (0.5, 0.15), (18, 6), 8, BLUE, 0.85, axis=(0, 0, 1), decl=(0.3, 0.25), hot=1.4),
                sysdef('stone_runes', runes, 5, (2.2, 0.6), (0.45, 0.15), (6, 3), 3, BLUE, 0.6, hot=1.2)]
    if name == 'markedstone':
        lit = glow_points('markedstone', False, 80)
        return [sysdef('marked_glint', lit, 18, (0.9, 0.4), (0.4, 0.12), (10, 6), 2, BLUE, 1.0, hot=1.6, fade=(0.1, 0.5))]
    if name == 'echoshard':
        lit = glow_points('echoshard', False, 80, thresh=0.25)
        return [sysdef('shard_glint', lit, 14, (0.8, 0.3), (0.35, 0.1), (8, 5), 1, BLUE, 1.0, hot=1.7, fade=(0.1, 0.5))]
    return []


# (round 2) how each body is made, and how bright its light: his "Glow / magic too weak", runes "Brighter, like the picture"
SHAPE = {'rotseal': ('vol', dict(bulge=0.4, carve=0.14, lump=0.10, taper=0.15)), 'totem': ('vol', dict(bulge=0.35, carve=0.12, lump=0.12, taper=0.12, drum_from=1340)),
         'runestone': ('vol', dict(bulge=0.6, carve=0.12, lump=0.08)), 'markedstone': ('vol', dict(bulge=0.6, carve=0.14, lump=0.10)),
         'echoshard': ('crystal', {})}
ASKW = {'totem': dict(paint='glow', glowcut=0.30), 'rotseal': dict(paint='glow'),
        'runestone': dict(glowmode='bright', glowcut=0.68, paint='glow', nscale=0.15, fxcut=0.10),
        'echoshard': dict(glowmode='bright', glowcut=0.80, nscale=0.1),
        'markedstone': dict(glowmode='bright', glowcut=0.60, paint='glow', nscale=0.15)}
EMIT = {'rotseal': 1.7, 'totem': 1.9, 'runestone': 2.4, 'markedstone': 2.4, 'echoshard': 2.0}


def build_solid(name, pic, height, thick, texh, cells, hue, col, cut, ground):
    kw2 = dict(glowcut=cut, nscale=0.15); kw2.update(ASKW.get(name, {}))
    info = AS.build(name, pic, height, thick, texh, cells, hue=hue, OUT=OUT, REF=REF, **kw2)
    kind, kw = SHAPE[name]
    (TS.vol if kind == 'vol' else TS.crystal)(name, info, OUT, **kw)
    if name in ('runestone', 'markedstone'): TS.calm_face(name, OUT)
    if kind == 'vol': TS.rock_side(name, OUT)
    d, n, g = dds(OUT / f'{name}_d.png', f'{name}_d.dds'), dds(OUT / f'{name}_n.png', f'{name}_n.dds', True), dds(OUT / f'{name}_g.png', f'{name}_g.dds')
    sd, sn = dds(OUT / f'{name}_side_d.png', f'{name}_side_d.dds'), dds(OUT / f'{name}_side_n.png', f'{name}_side_n.dds', True)
    nif = MESHD / 'trial' / f'{name}.nif'
    nif.parent.mkdir(parents=True, exist_ok=True)
    lines = [f'in {OUT / (name + ".obj")}', f'out {nif}', 'scale 1', f'ground {1 if ground else 0}',
             f'mat {name} diffuse={d} normal={n} glow={g} emit={col[0]},{col[1]},{col[2]} emitmult={EMIT[name]} spec=0.25 gloss=28',
             f'mat {name}_side diffuse={sd} normal={sn} spec=0.2 gloss=24']
    jf = OUT / f'{name}.job'; jf.write_text('\n'.join(lines) + '\n')
    r = subprocess.run([str(TOOLS / 'modelconv'), str(jf)], capture_output=True, text=True)
    print(name, '|', (r.stdout.strip() or r.stderr.strip())[-160:])
    if r.returncode: raise SystemExit('modelconv failed: ' + name)
    subprocess.run([str(TOOLS / 'fxbreathe'), str(nif), '4'], capture_output=True)   # (its light breathes slowly)
    graft(nif, solid_systems(name), name)


# ------------------------------------------------------------------------------------------------ the spectral pieces (fxwrite)
def crop_light(pic, thresh=0.06, pad=8):
    im = np.asarray(Image.open(REF / pic).convert('RGB'), np.float32) / 255
    lum = im.max(-1)
    ys, xs = np.nonzero(cv2.GaussianBlur(lum, (0, 0), 3) > thresh)
    y0, y1, x0, x1 = max(0, ys.min() - pad), min(im.shape[0], ys.max() + pad), max(0, xs.min() - pad), min(im.shape[1], xs.max() + pad)
    return im[y0:y1, x0:x1]


def light_tex(rgb, name, size=2048, gain=1.0, floor=0.035):
    """his picture as light: its own colour, its black nothing (a soft floor so the backdrop's grain never glows)"""
    lum = rgb.max(-1, keepdims=True)
    k = np.clip((lum - floor) / (1 - floor), 0, 1) / np.maximum(lum, 1e-4)
    out = np.clip(rgb * k * gain, 0, 1)
    a = np.clip(out.max(-1), 0, 1)
    im = Image.fromarray((np.dstack([out, a]) * 255).astype(np.uint8), 'RGBA')
    im.save(OUT / f'{name}.png')
    return dds(im, f'{name}.dds', True, size)


def fxwrite(rows, out):
    jf = OUT / (pathlib.Path(out).stem + '.fx.job'); jf.write_text('\n'.join(rows) + '\n')
    r = subprocess.run([str(TOOLS / 'fxwrite'), str(jf)], capture_output=True, text=True)
    if r.returncode: raise SystemExit(f'fxwrite failed ({out}): {r.stderr[-400:]}')
    print(pathlib.Path(out).name, 'written')


def quad(x0, y0, x1, y1, u0, v0, u1, v1, z=0.0, plane='xy'):
    """a card: corners and their picture UVs (v down the picture)"""
    if plane == 'xy':
        P = [(x0, y1, z), (x1, y1, z), (x1, y0, z), (x0, y0, z)]
    else:   # 'xz': standing, facing -y
        P = [(x0, z, y1), (x1, z, y1), (x1, z, y0), (x0, z, y0)]
    U = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    return [p + u for p, u in zip(P, U)], [(0, 1, 2), (0, 2, 3)]


def shape_rows(name, tex, br, V, T, extra=''):
    rows = [f'shape {name} tex={tex} color=1,1,1,1 scale={br:.2f} blend=add clamp=0 {extra}'.rstrip()]
    for (x, y, z, u, v) in V: rows.append(f'v {x:.3f} {y:.3f} {z:.3f} {u:.4f} {v:.4f}')
    for t in T: rows.append(f't {t[0]} {t[1]} {t[2]}')
    return rows


RAVEN_SPAN = 255.0      # (round 2: his "Bigger (about 1.5x)")


def raven_parts():
    rgb = crop_light('spirit_raven.png')
    H, W = rgb.shape[:2]
    k = RAVEN_SPAN / W
    # the body: the column of light down its middle (head to tail); the wings out from its shoulders
    col = cv2.GaussianBlur(rgb.max(-1), (0, 0), 4)
    cx = W / 2
    bw = W * 0.10                                       # (half the body's width, in pixels)
    lum_rows = col[:, int(cx - bw):int(cx + bw)].mean(1)
    sh = int(np.argmax(cv2.GaussianBlur(col[:, :int(cx - bw)].mean(1, keepdims=True), (0, 0), 8)[:, 0]))   # (where the wings are widest)
    return rgb, W, H, k, cx, bw, sh


RAVEN_MESH = {}
RAVEN_ELBOW = 0.42      # (of the wing's span out from the shoulder: the joint the hand of the wing folds about)


def raven_body(rgb, W, H, k, cx, bw, sh, rings=36, segs=16):
    """(round 2: "Our own raven mesh") the body a real lofted shape down the picture's own column of light - its width each row read
    off the picture, round through the breast, flattening into the tail's fan - his picture laid on it from above (and the same seen
    from below), so the feathers drawn there are its feathers"""
    lum = cv2.GaussianBlur(rgb.max(-1), (0, 0), 3)
    rows = np.linspace(0, H - 1, rings)
    V, T = [], []
    for py in rows:
        row = lum[int(py), int(cx - bw * 1.6):int(cx + bw * 1.6)] > 0.10
        xs = np.nonzero(row)[0]
        hw = (xs.max() - xs.min()) / 2 if len(xs) else 1.0
        hw = min(hw, bw * 1.3)
        frac = (py - sh) / max(1.0, H - sh)               # (0 at the shoulders, 1 at the tail's end)
        depth = 0.75 if py < sh else max(0.10, 0.75 * (1 - frac * 1.6))
        if py < sh * 0.35: depth = 0.9                      # (the head round)
        for j in range(segs + 1):
            a = 2 * math.pi * j / segs
            x = hw * math.cos(a); z = hw * depth * math.sin(a)
            V.append(((x) * k, (sh - py) * k, z * k, (cx + x) / W, py / H))
    for i in range(rings - 1):
        for j in range(segs):
            a0 = i * (segs + 1) + j; a1 = a0 + 1; b0 = a0 + segs + 1; b1 = b0 + 1
            T += [(a0, b0, a1), (a1, b0, b1)]
    return V, T


def build_raven():
    """(round 2) a body with real volume, two wings each jointed at the elbow (WR > WR2, WL > WL2 - src/CurseTrials.inl beats the
    shoulders and folds the hands a beat behind, so the wing bends through each stroke), his picture's feathers on every part, lit
    feather edges; a wispy trail of pale blue mist and fine motes left hanging behind it"""
    rgb, W, H, k, cx, bw, sh = raven_parts()
    tex = light_tex(rgb, 'raven_light', 2048, gain=1.25)
    ys = lambda py: (sh - py) * k
    rows = [f'out {MESHD / "trial" / "raven.nif"}']
    V, T = raven_body(rgb, W, H, k, cx, bw, sh)
    RAVEN_MESH['body'] = (V, T, None)
    rows += shape_rows('body', tex, 1.0, V, T)
    sx = bw * k * 0.8
    span = (W / 2 - bw * 0.8) * k
    e = span * RAVEN_ELBOW
    RAVEN_MESH['_joints'] = dict(WR=(sx, 0, 0), WL=(-sx, 0, 0), WR2=(e, 0, 0), WL2=(-e, 0, 0))
    rows += [f'node WR FX {sx:.2f} 0 0', f'node WL FX {-sx:.2f} 0 0', f'node WR2 WR {e:.2f} 0 0', f'node WL2 WL {-e:.2f} 0 0']
    u_sh_r = (cx + bw * 0.8) / W; u_el_r = (cx + bw * 0.8 + e / k) / W
    u_sh_l = (cx - bw * 0.8) / W; u_el_l = (cx - bw * 0.8 - e / k) / W
    # each wing part a slightly cambered sheet (two rows bowed up a little at its leading edge), not a flat card
    def wing(x0, x1, u0, u1, parent, name):
        Vw, Tw = [], []
        nx, ny = 10, 12
        for i in range(ny + 1):
            v = i / ny
            for j in range(nx + 1):
                f = j / nx
                x = x0 + (x1 - x0) * f
                y = ys(v * H)
                camber = 3.0 * math.sin(math.pi * min(1.0, v * 1.4)) * (1 - 0.6 * f)
                Vw.append((x, y, camber, u0 + (u1 - u0) * f, v))
        for i in range(ny):
            for j in range(nx):
                a0 = i * (nx + 1) + j; a1 = a0 + 1; b0 = a0 + nx + 1; b1 = b0 + 1
                Tw += [(a0, b0, a1), (a1, b0, b1)]
        RAVEN_MESH[name] = (Vw, Tw, parent)
        return shape_rows(name, tex, 1.0, Vw, Tw, f'parent={parent}')
    rows += wing(0, e, u_sh_r, u_el_r, 'WR', 'wing_r')
    rows += wing(0, span - e, u_el_r, 1.0, 'WR2', 'hand_r')
    rows += wing(0, -e, u_sh_l, u_el_l, 'WL', 'wing_l')
    rows += wing(0, -(span - e), u_el_l, 0.0, 'WL2', 'hand_l')
    nif = MESHD / 'trial' / 'raven.nif'
    if nif.exists(): nif.unlink()
    fxwrite(rows, nif)
    # its trail: pale blue mist and fine motes shed off the trailing edges and the tail, left hanging behind it (world space)
    trail = [(x, rng.uniform(-45, -15), 0.0) for x in rng.uniform(-RAVEN_SPAN * 0.48, RAVEN_SPAN * 0.48, 60)]
    trail += [(rng.uniform(-12, 12), ys(H) + rng.uniform(0, 18), 0.0) for _ in range(20)]
    graft(nif, [sysdef('raven_trail', trail, 160, (1.3, 0.4), (1.2, 0.4), (6, 4), 2, (0.55, 0.78, 1.0), 0.6, fade=(0.08, 0.6),
                       scale=(1.0, 2.2), world=True),
                sysdef('raven_motes', trail, 60, (1.6, 0.5), (0.4, 0.12), (10, 6), 4, (0.65, 0.85, 1.0), 1.0, fade=(0.1, 0.6),
                       hot=1.6, world=True)], 'raven')


def build_raven_old():
    rgb, W, H, k, cx, bw, sh = raven_parts()
    tex = light_tex(rgb, 'raven_light', 2048, gain=1.15)
    ys = lambda py: (sh - py) * k                        # (y: forward, the shoulder line at 0)
    xs = lambda px: (px - cx) * k
    rows = [f'out {MESHD / "trial" / "raven.nif"}']
    V, T = quad(xs(cx - bw), ys(H), xs(cx + bw), ys(0), (cx - bw) / W, 0.0, (cx + bw) / W, 1.0)
    rows += shape_rows('body', tex, 1.0, V, T)
    sx = xs(cx + bw)
    rows.append(f'node WR FX {sx:.2f} 0 0'); rows.append(f'node WL FX {-sx:.2f} 0 0')
    V, T = quad(0, ys(H), xs(W) - sx, ys(0), (cx + bw) / W, 0.0, 1.0, 1.0)
    rows += shape_rows('wing_r', tex, 1.0, V, T, 'parent=WR')
    V, T = quad(-(xs(W) - sx), ys(H), 0, ys(0), 0.0, 0.0, (cx - bw) / W, 1.0)
    rows += shape_rows('wing_l', tex, 1.0, V, T, 'parent=WL')
    nif = MESHD / 'trial' / 'raven.nif'
    if nif.exists(): nif.unlink()
    fxwrite(rows, nif)
    # its trail: pale blue mist shed from the wings' trailing edge and the tail, left hanging in the air behind it (world space)
    trail = [(x, rng.uniform(-30, -10), 0.0) for x in rng.uniform(-RAVEN_SPAN * 0.45, RAVEN_SPAN * 0.45, 40)]
    trail += [(rng.uniform(-8, 8), ys(H) + rng.uniform(0, 12), 0.0) for _ in range(12)]
    graft(nif, [sysdef('raven_trail', trail, 70, (1.1, 0.35), (0.8, 0.3), (5, 4), 2, (0.55, 0.78, 1.0), 0.7, fade=(0.08, 0.6),
                       scale=(1.0, 1.8), world=True)], 'raven')


WRAITH_H = 230.0


def wraith_systems():
    """(round 2: "Skyrim ghost body + our mist") the wraith is the zombie's own body made a see-through violet ghost in the game
    (src/CurseTrials.inl); this is what rides on it: its legs lost in a swirl of violet mist that it leaves hanging behind as it moves,
    wisps curling up round its body, fine violet motes rising off it - the altar's particle style"""
    legs = [(math.cos(a) * r, math.sin(a) * r, rng.uniform(0, 70)) for a, r in zip(rng.uniform(0, 2 * math.pi, 140), rng.uniform(4, 34, 140))]
    body = [(rng.normal(0, 14), rng.normal(0, 9), rng.uniform(60, 165)) for _ in range(100)]
    ring = [(math.cos(a) * 40, math.sin(a) * 40, rng.uniform(5, 40)) for a in np.linspace(0, 2 * math.pi, 48, endpoint=False)]
    return [sysdef('wraith_legs', legs, 120, (2.2, 0.6), (16, 5), (9, 6), 6, VIOLET, 0.16, fade=(0.2, 0.7), scale=(0.6, 2.6), world=True),
            sysdef('wraith_swirl', ring, 70, (1.4, 0.4), (9, 3), (30, 8), 10, VIOLET, 0.18, fade=(0.15, 0.6), scale=(0.8, 1.8),
                   axis=(0, 0, 1), decl=(1.2, 0.25), world=True),
            sysdef('wraith_wisps', body, 40, (1.8, 0.5), (11, 4), (12, 6), 14, VIOLET, 0.14, fade=(0.2, 0.7), scale=(0.6, 1.8),
                   axis=(0, 0, 1), decl=(0.4, 0.3)),
            sysdef('wraith_motes', body + legs[:40], 70, (1.8, 0.5), (0.4, 0.12), (16, 6), 12, VIOLET, 1.0, axis=(0, 0, 1),
                   decl=(0.4, 0.3), hot=1.7, fade=(0.1, 0.6))]


def build_wraith():
    nif = MESHD / 'trial' / 'wraith.nif'
    if nif.exists(): nif.unlink()
    graft(nif, wraith_systems(), 'wraith')


BEAM_H = 1800.0
BEAM_W = 70.0


def crackle_tex(name, w=256, h=2048, seed=4, bolts=2):
    """(round 2: "Beam too plain") lightning crackling up the beam's sides: thin jagged red-white bolts that branch, tiling top to
    bottom so it can climb forever; soft to nothing at the strip's sides"""
    r = np.random.default_rng(seed)
    img = np.zeros((h, w), np.float32)
    for b in range(bolts):
        x = r.uniform(w * 0.3, w * 0.7); pts = []
        for y in np.linspace(-40, h + 40, 90):
            x += r.normal(0, 14); x = np.clip(x, w * 0.12, w * 0.88); pts.append((x, y))
        P = np.int32(pts)
        cv2.polylines(img, [P], False, 1.0, 2, cv2.LINE_AA)
        for _ in range(8):   # (forks)
            k = r.integers(5, len(pts) - 20); fx, fy = pts[k]; a = r.uniform(-1.2, 1.2); fp = []
            for _ in range(r.integers(6, 14)):
                fp.append((fx, fy)); a += r.normal(0, 0.4); fx += math.sin(a) * 8; fy += abs(math.cos(a)) * 9
            cv2.polylines(img, [np.int32(fp)], False, 0.7, 1, cv2.LINE_AA)
    img = np.maximum(img, np.roll(img, h // 2, 0) * 0)       # (already tiles: the bolts run past both ends)
    glow = cv2.GaussianBlur(img, (0, 0), 4) * 1.6 + cv2.GaussianBlur(img, (0, 0), 12) * 0.8
    core = np.clip(img + glow, 0, 4)
    u = np.abs(np.linspace(-1, 1, w))[None]
    core *= np.clip((1 - u) / 0.3, 0, 1)
    rgb = np.stack([np.clip(core * 1.0, 0, 1), np.clip(core * 0.18 + img * 0.6, 0, 1), np.clip(core * 0.10 + img * 0.5, 0, 1)], -1)
    return light_tex(rgb, name, 2048, gain=1.0, floor=0.0)


def cracks_tex(name, size=1024, seed=9):
    """(round 2: "Beam ground impact weak") the ground at its foot split in glowing cracks - a web of jagged fissures run out from the
    strike, hottest at the middle and dying out to its edge"""
    r = np.random.default_rng(seed)
    img = np.zeros((size, size), np.float32)
    c = size / 2
    for k in range(26):
        a = 2 * math.pi * k / 26 + r.normal(0, 0.12); x, y = c, c; pts = [(x, y)]; L = r.uniform(0.25, 0.48) * size
        step = 10
        for _ in range(int(L / step)):
            a += r.normal(0, 0.28); x += math.cos(a) * step; y += math.sin(a) * step; pts.append((x, y))
            if r.random() < 0.07:   # (a branch)
                bx, by, ba = x, y, a + r.choice([-1, 1]) * r.uniform(0.5, 1.1); bp = [(bx, by)]
                for _ in range(r.integers(4, 12)):
                    ba += r.normal(0, 0.3); bx += math.cos(ba) * 8; by += math.sin(ba) * 8; bp.append((bx, by))
                cv2.polylines(img, [np.int32(bp)], False, 0.7, 1, cv2.LINE_AA)
        cv2.polylines(img, [np.int32(pts)], False, 1.0, 2, cv2.LINE_AA)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    d = np.hypot(xx - c, yy - c) / (size / 2)
    fall = np.clip(1 - d, 0, 1) ** 1.3
    glow = (img + cv2.GaussianBlur(img, (0, 0), 3) * 1.4 + cv2.GaussianBlur(img, (0, 0), 10) * 0.6) * fall
    hot = np.exp(-(d / 0.10) ** 2) * 1.2 + np.exp(-(d / 0.35) ** 2) * 0.18
    v = glow + hot
    rgb = np.stack([np.clip(v, 0, 1), np.clip(v * 0.22 + img * fall * 0.3, 0, 1), np.clip(v * 0.08, 0, 1)], -1)
    return light_tex(rgb, name, 1024, gain=1.0, floor=0.0)


def build_beam():
    """(the night's arrivals: his picture's beam) the bright core (three crossed cards of his picture's column), lightning crackling up
    its sides (four strips climbing and flickering, each its own speed), the ground under it split in glowing cracks, and the strike's
    sparks, embers and glints in the altar's particle style"""
    im = np.asarray(Image.open(REF / 'fx_nightbeam.png').convert('RGB'), np.float32) / 255
    H, W = im.shape[:2]
    red = cv2.GaussianBlur(im[..., 0] - im[..., 2], (0, 0), 3)
    cx = int(np.argmax(red[: H // 2].mean(0)))
    half = int(W * 0.06)
    col = im[:, max(0, cx - half):cx + half]
    foot = int(H * 0.86)
    core = col[:foot]
    u = np.linspace(-1, 1, core.shape[1])[None, :, None]
    strip = core * np.clip((1 - np.abs(u)) / 0.45, 0, 1) ** 1.6
    tex = light_tex(strip, 'beam_core', 2048, gain=1.3)
    ctex = crackle_tex('beam_crackle')
    gtex = cracks_tex('beam_ground')
    nif = MESHD / 'fx' / 'night_beam.nif'
    if nif.exists(): nif.unlink()
    rows = [f'out {nif}']
    for i in range(3):
        a = math.pi * i / 3
        c, s_ = math.cos(a), math.sin(a)
        P = [(-BEAM_W * c, -BEAM_W * s_, BEAM_H), (BEAM_W * c, BEAM_W * s_, BEAM_H), (BEAM_W * c, BEAM_W * s_, 0), (-BEAM_W * c, -BEAM_W * s_, 0)]
        U = [(0, 0), (1, 0), (1, 1), (0, 1)]
        rows += shape_rows(f'core{i}', tex, 1.0, [p + u for p, u in zip(P, U)], [(0, 1, 2), (0, 2, 3)], 'pulse=0.35,0.8,1.15')
    for i, (spd, per) in enumerate(((-0.9, 0.13), (-1.3, 0.19), (-0.7, 0.23), (-1.1, 0.17))):
        a = math.pi * i / 4 + math.pi / 8
        c, s_ = math.cos(a), math.sin(a); cw = BEAM_W * 2.4
        reps = BEAM_H / (cw * 2 * 8)        # (the strip's 1:8 shape kept up the beam's height)
        P = [(-cw * c, -cw * s_, BEAM_H), (cw * c, cw * s_, BEAM_H), (cw * c, cw * s_, 0), (-cw * c, -cw * s_, 0)]
        U = [(0, 0), (1, 0), (1, reps), (0, reps)]
        rows += shape_rows(f'crackle{i}', ctex, 1.0, [p + u for p, u in zip(P, U)], [(0, 1, 2), (0, 2, 3)],
                           f'vscroll={spd} pulse={per},0.15,1.4')
    gw = 300.0
    V, T = quad(-gw, -gw, gw, gw, 0, 0, 1, 1, z=2.0)
    rows += shape_rows('ground', gtex, 1.0, V, T, 'pulse=1.6,0.75,1.1')
    fxwrite(rows, nif)
    graft(nif, beam_systems(), 'night_beam')


def beam_systems():
    strike = [(rng.normal(0, 14), rng.normal(0, 14), rng.uniform(2, 24)) for _ in range(40)]
    ring = [(math.cos(a) * r, math.sin(a) * r, 4.0) for a, r in zip(rng.uniform(0, 2 * math.pi, 120), rng.uniform(30, 260, 120))]
    column = [(math.cos(a) * BEAM_W * 1.2, math.sin(a) * BEAM_W * 1.2, z) for a, z in zip(rng.uniform(0, 2 * math.pi, 80), rng.uniform(0, 700, 80))]
    return [sysdef('beam_sparks', strike, 220, (0.7, 0.3), (0.45, 0.12), (260, 140), -300, RED, 1.0, axis=(0, 0, 1), decl=(1.1, 0.4), hot=1.9, fade=(0.03, 0.5)),
            sysdef('beam_embers', ring, 110, (1.8, 0.5), (0.55, 0.15), (34, 14), 20, RED, 0.95, axis=(0, 0, 1), decl=(0.25, 0.2), hot=1.6),
            sysdef('beam_glints', column, 70, (0.5, 0.2), (0.35, 0.1), (120, 40), 0, (1.0, 0.35, 0.2), 1.0, axis=(0, 0, 1), decl=(0.15, 0.1),
                   hot=1.8, fade=(0.05, 0.5)),
            sysdef('beam_dust', ring, 40, (2.4, 0.6), (14, 5), (10, 5), 4, (0.8, 0.12, 0.06), 0.12, fade=(0.2, 0.7), scale=(0.7, 2.0))]


MOON_R = 2600.0


def cloud_tex(name, w=2048, h=512, seed=21):
    """(round 2: "Moon needs the red sky / clouds") a band of thin torn cloud lit red by the moon behind it - soft, wispy, tiling
    left to right so it can drift across forever"""
    import trialsolids as TS2
    f = TS2.fbm(h, w, seed, 6, 48)
    f2 = TS2.fbm(h, w, seed + 7, 5, 16)
    v = np.clip((f * 1.6 + f2 * 0.6 + 0.1), 0, None) ** 1.5
    yy = np.linspace(-1, 1, h)[:, None]
    v *= np.clip(1 - np.abs(yy) ** 2, 0, 1)
    v = v / max(1e-3, v.max())
    rgb = np.stack([v * 0.75, v * 0.10, v * 0.07], -1)
    return light_tex(rgb, name, 2048, gain=1.0, floor=0.0)


def build_moon():
    """the Blood Moon: his picture's moon cut round, shaded as a sphere (its limb darkening, so it reads round, not a flat disc), a deep
    red haze round it, and two bands of torn red-lit cloud drifting across it at their own speeds - all facing you"""
    im = np.asarray(Image.open(REF / 'fx_bloodmoon.png').convert('RGB'), np.float32) / 255
    H, W = im.shape[:2]
    red = cv2.GaussianBlur(np.clip(im[..., 0] - im[..., 1] * 0.6 - im[..., 2] * 0.6, 0, 1), (0, 0), 6)
    m = (red > red.max() * 0.55).astype(np.uint8)
    n, lab, st, cen = cv2.connectedComponentsWithStats(m)
    i = 1 + int(np.argmax(st[1:, 4]))
    cxm, cym = cen[i]; r = math.sqrt(st[i, 4] / math.pi) * 0.99
    R = int(r * 1.6)
    yy, xx = np.mgrid[-R:R, -R:R].astype(np.float32)
    sx = np.clip((xx + cxm).astype(int), 0, W - 1); sy = np.clip((yy + cym).astype(int), 0, H - 1)
    disc = im[sy, sx]
    d = np.hypot(xx, yy) / r
    body = np.clip((1.0 - d) / 0.02, 0, 1)[..., None]
    sphere = (0.45 + 0.55 * np.sqrt(np.clip(1 - d * d, 0, 1)))[..., None]
    # (its craters pressed deeper: the picture's own detail lifted)
    lum = disc.mean(-1, keepdims=True)
    detail = 1 + 1.4 * (lum - cv2.GaussianBlur(lum, (0, 0), r / 10)[..., None])
    halo = (np.exp(-np.clip(d - 0.98, 0, None) / 0.12) * (1 - body[..., 0]))[..., None] * np.array([0.6, 0.06, 0.03])
    tex = light_tex(np.clip(disc * body * sphere * detail * 1.1 + halo * 0.7, 0, 1), 'blood_moon', 2048, gain=1.15, floor=0.0)
    c1, c2 = cloud_tex('blood_cloud1', seed=21), cloud_tex('blood_cloud2', seed=44)
    nif = MESHD / 'fx' / 'blood_moon.nif'
    if nif.exists(): nif.unlink()
    rows = [f'out {nif}']
    S = MOON_R * 1.6
    V, T = quad(-S, -S, S, S, 0, 0, 1, 1, plane='xz')
    rows += shape_rows('moon', tex, 1.0, V, T, 'billboard=1')
    for k, (ct, y0, y1, spd, gain) in enumerate(((c1, -0.10, 0.45, 140.0, 0.8), (c2, -0.75, -0.25, -95.0, 0.6))):
        V, T = quad(-S * 5, S * y0, S * 5, S * y1, 0, 0, 3.6, 1, z=-40.0 - 20 * k, plane='xz')
        rows += shape_rows(f'cloud{k}', ct, gain, V, T, f'billboard=1 uscroll={spd}')
    fxwrite(rows, nif)


def build(only=None):
    for s in SOLID:
        if not only or s[0] in only: build_solid(*s)
    for name, fn in (('raven', build_raven), ('wraith', build_wraith), ('beam', build_beam), ('moon', build_moon)):
        if not only or name in only: fn()


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['build']: build(a[1:])
    elif a[:1] == ['preview']:
        import trialpreview
        trialpreview.main(a[1:])
