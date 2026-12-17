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
        ground = [(math.cos(a) * r, math.sin(a) * r, 3.0) for a, r in zip(rng.uniform(0, 2 * math.pi, 50), rng.uniform(30, 95, 50))]
        return [sysdef('rot_mist', runes, 70, (2.6, 0.8), (1.6, 0.5), (9, 5), 3, VIOLET, 0.6, fade=(0.2, 0.7), scale=(0.7, 1.9), hot=1.3),
                sysdef('rot_drip', low, 8, (0.9, 0.3), (0.5, 0.15), (2, 2), -120, VIOLET, 0.9, fade=(0.05, 0.4), scale=(1.0, 0.6)),
                sysdef('rot_ground', ground, 24, (3.0, 0.8), (1.2, 0.4), (4, 3), 1.5, VIOLET, 0.4, fade=(0.25, 0.7), scale=(0.8, 1.6))]
    if name == 'totem':
        eye = glow_points('totem', True, 60, thresh=0.55)
        return [sysdef('totem_wisp', eye, 14, (1.6, 0.4), (0.55, 0.15), (10, 5), 9, VIOLET, 0.85, axis=(0, 0, 1), decl=(0.35, 0.3), hot=1.4)]
    if name == 'runestone':
        base = edge_points('runestone', True, 90, zmax=18)
        runes = glow_points('runestone', True, 100)
        return [sysdef('stone_base', base, 20, (1.8, 0.5), (0.6, 0.2), (16, 6), 6, BLUE, 0.85, axis=(0, 0, 1), decl=(0.3, 0.25), hot=1.4),
                sysdef('stone_runes', runes, 5, (2.2, 0.6), (0.45, 0.15), (6, 3), 3, BLUE, 0.6, hot=1.2)]
    if name == 'markedstone':
        lit = glow_points('markedstone', False, 80)
        return [sysdef('marked_glint', lit, 18, (0.9, 0.4), (0.4, 0.12), (10, 6), 2, BLUE, 1.0, hot=1.6, fade=(0.1, 0.5))]
    if name == 'echoshard':
        lit = glow_points('echoshard', False, 80, thresh=0.25)
        return [sysdef('shard_glint', lit, 14, (0.8, 0.3), (0.35, 0.1), (8, 5), 1, BLUE, 1.0, hot=1.7, fade=(0.1, 0.5))]
    return []


def build_solid(name, pic, height, thick, texh, cells, hue, col, cut, ground):
    AS.build(name, pic, height, thick, texh, cells, hue=hue, OUT=OUT, REF=REF, glowcut=cut)
    d, n, g = dds(OUT / f'{name}_d.png', f'{name}_d.dds'), dds(OUT / f'{name}_n.png', f'{name}_n.dds', True), dds(OUT / f'{name}_g.png', f'{name}_g.dds')
    sd, sn = dds(OUT / f'{name}_side_d.png', f'{name}_side_d.dds'), dds(OUT / f'{name}_side_n.png', f'{name}_side_n.dds', True)
    nif = MESHD / 'trial' / f'{name}.nif'
    nif.parent.mkdir(parents=True, exist_ok=True)
    lines = [f'in {OUT / (name + ".obj")}', f'out {nif}', 'scale 1', f'ground {1 if ground else 0}',
             f'mat {name} diffuse={d} normal={n} glow={g} emit={col[0]},{col[1]},{col[2]} emitmult=1.15 spec=0.25 gloss=28',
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


RAVEN_SPAN = 170.0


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


def build_raven():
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


def build_wraith():
    rgb = crop_light('fx_wraith.png')
    H, W = rgb.shape[:2]
    k = WRAITH_H / H
    tex = light_tex(rgb, 'wraith_light', 2048, gain=1.1)
    hw = W * k / 2
    V, T = quad(-hw, 0, hw, WRAITH_H, 0, 0, 1, 1, plane='xz')
    nif = MESHD / 'trial' / 'wraith.nif'
    if nif.exists(): nif.unlink()
    rows = [f'out {nif}'] + shape_rows('wraith', tex, 1.0, V, T, f'billboard=2 at=0,0,{WRAITH_H / 2:.0f}')
    fxwrite(rows, nif)
    # the mist round it (violet, drifting and left behind as it glides) and fine motes rising off it
    body = [(rng.normal(0, hw * 0.35), rng.normal(0, 12), rng.uniform(10, WRAITH_H * 0.8)) for _ in range(80)]
    feet = [(rng.normal(0, hw * 0.4), rng.normal(0, 20), rng.uniform(0, 40)) for _ in range(40)]
    graft(nif, [sysdef('wraith_mist', body + feet, 40, (2.0, 0.6), (1.6, 0.5), (8, 6), 4, VIOLET, 0.4, fade=(0.2, 0.7), scale=(0.7, 2.0), world=True),
                sysdef('wraith_motes', body, 16, (1.6, 0.5), (0.45, 0.15), (14, 6), 10, VIOLET, 0.9, axis=(0, 0, 1), decl=(0.4, 0.3), hot=1.5)], 'wraith')


BEAM_H = 1800.0
BEAM_W = 70.0


def build_beam():
    """(the night's arrivals: his picture's beam) three crossed cards of its column - the bright core with its arcs - the glowing cracked
    ground at its foot laid flat, red sparks spraying off the strike and embers rising round it"""
    im = np.asarray(Image.open(REF / 'fx_nightbeam.png').convert('RGB'), np.float32) / 255
    H, W = im.shape[:2]
    red = cv2.GaussianBlur(im[..., 0] - im[..., 2], (0, 0), 3)
    cx = int(np.argmax(red[: H // 2].mean(0)))
    half = int(W * 0.09)
    col = im[:, max(0, cx - half):cx + half]
    foot = int(H * 0.86)
    core = col[:foot]
    # the column's texture: its own strip, tiled along a tall card (the picture's top half repeated, softened at the seam)
    # (soft to nothing at the card's sides - its arcs never end on a hard edge)
    u = np.linspace(-1, 1, core.shape[1])[None, :, None]
    strip = core * np.clip((1 - np.abs(u)) / 0.35, 0, 1) ** 1.5
    tex = light_tex(strip, 'beam_core', 2048, gain=1.25)
    ground = im[int(H * 0.72):, :]
    gy, gx = np.mgrid[0:ground.shape[0], 0:ground.shape[1]].astype(np.float32)
    ex = (gx / ground.shape[1] - 0.5) / 0.5; ey = (gy / ground.shape[0] - 0.62) / 0.5
    fall = np.clip(1 - np.hypot(ex, ey), 0, 1) ** 1.4
    gtex = light_tex(ground * fall[..., None], 'beam_ground', 2048, gain=1.1, floor=0.06)
    nif = MESHD / 'fx' / 'night_beam.nif'
    if nif.exists(): nif.unlink()
    rows = [f'out {nif}']
    for i in range(3):
        a = math.pi * i / 3
        c, s = math.cos(a), math.sin(a)
        P = [(-BEAM_W * c, -BEAM_W * s, BEAM_H), (BEAM_W * c, BEAM_W * s, BEAM_H), (BEAM_W * c, BEAM_W * s, 0), (-BEAM_W * c, -BEAM_W * s, 0)]
        U = [(0, 0), (1, 0), (1, 1), (0, 1)]
        rows += shape_rows(f'core{i}', tex, 1.0, [p + u for p, u in zip(P, U)], [(0, 1, 2), (0, 2, 3)], 'pulse=0.35,0.8,1.15')
    gw = 260.0; gh = gw * ground.shape[0] / ground.shape[1] * 2.0
    V, T = quad(-gw, -gh / 2, gw, gh / 2, 0, 0, 1, 1, z=2.0)
    rows += shape_rows('ground', gtex, 0.9, V, T)
    fxwrite(rows, nif)
    strike = [(rng.normal(0, 12), rng.normal(0, 12), rng.uniform(2, 20)) for _ in range(30)]
    ring = [(math.cos(a) * r, math.sin(a) * r, 4.0) for a, r in zip(rng.uniform(0, 2 * math.pi, 60), rng.uniform(30, 180, 60))]
    graft(nif, [sysdef('beam_sparks', strike, 90, (0.6, 0.25), (0.45, 0.12), (220, 120), -260, RED, 1.0, axis=(0, 0, 1), decl=(1.0, 0.4), hot=1.8, fade=(0.03, 0.5)),
                sysdef('beam_embers', ring, 40, (1.6, 0.5), (0.55, 0.15), (28, 12), 16, RED, 0.9, axis=(0, 0, 1), decl=(0.25, 0.2), hot=1.5)], 'night_beam')


MOON_R = 2600.0


def build_moon():
    """the Blood Moon: his picture's moon cut round (its disc and its glow), one great disc of light always facing you"""
    im = np.asarray(Image.open(REF / 'fx_bloodmoon.png').convert('RGB'), np.float32) / 255
    H, W = im.shape[:2]
    red = cv2.GaussianBlur(np.clip(im[..., 0] - im[..., 1] * 0.6 - im[..., 2] * 0.6, 0, 1), (0, 0), 6)
    m = (red > red.max() * 0.55).astype(np.uint8)
    n, lab, st, cen = cv2.connectedComponentsWithStats(m)
    i = 1 + int(np.argmax(st[1:, 4]))
    x, y, w, h = st[i, :4]
    cxm, cym = cen[i]; r = math.sqrt(st[i, 4] / math.pi) * 0.99
    R = int(r * 1.35)
    yy, xx = np.mgrid[-R:R, -R:R].astype(np.float32)
    sx = np.clip((xx + cxm).astype(int), 0, W - 1); sy = np.clip((yy + cym).astype(int), 0, H - 1)
    disc = im[sy, sx]
    d = np.hypot(xx, yy) / r
    body = np.clip((1.0 - d) / 0.03, 0, 1)[..., None]
    halo = (np.exp(-np.clip(d - 0.97, 0, None) / 0.14) * (1 - body[..., 0]))[..., None] * np.array([0.55, 0.06, 0.03])
    tex = light_tex(np.clip(disc * body + halo * 0.6, 0, 1), 'blood_moon', 2048, gain=1.2, floor=0.0)
    nif = MESHD / 'fx' / 'blood_moon.nif'
    if nif.exists(): nif.unlink()
    V, T = quad(-MOON_R * 1.35, -MOON_R * 1.35, MOON_R * 1.35, MOON_R * 1.35, 0, 0, 1, 1, plane='xz')
    fxwrite([f'out {nif}'] + shape_rows('moon', tex, 1.0, V, T, 'billboard=1'), nif)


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
