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
BEAM_GREEN = os.environ.get('BEAM', '') == 'green'   # (Dec 17, his ask: the beam in the cursed altar's dark green, to see it)
CURSE_GREEN = (0.16, 0.80, 0.26)                      # (tools/altarfx.py GREEN: the cursed altar's own green)
rng = np.random.default_rng(1217)

# name, picture, height, thickness, texture height, grid cells, hue of its light, its light's colour, glow cut, stands on its foot
SOLID = [
    ('rotseal', 'rot_seal.png', 150.0, 0.22, 2048, 50, 'violet', (0.10, 0.55, 0.16), 0.14, True),   # (Dec 17: "should be green because that's the curse's color")
    ('totem', 'trial_totem.png', 75.0, 0.55, 2048, 50, 'violet', VIOLET, 0.17, True),
    ('runestone', 'trial_runestone.png', 170.0, 0.26, 2048, 50, 'blue', BLUE, 0.09, True),
    ('markedstone', 'trial_markedstone.png', 40.0, 0.28, 2048, 40, 'blue', BLUE, 0.09, False),
    ('echoshard', 'trial_echoshard.png', 30.0, 0.24, 1024, 30, 'blue', BLUE, 0.05, False),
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
        return [sysdef('rot_mist', runes + low, 90, (3.0, 0.9), (12, 4), (10, 6), 5, CURSE_GREEN, 0.04, fade=(0.2, 0.7), scale=(0.7, 2.4), hot=0.9),
                sysdef('rot_drip', drips, 30, (1.1, 0.3), (0.6, 0.15), (2, 2), -160, CURSE_GREEN, 0.6, fade=(0.05, 0.4), scale=(1.0, 0.5), hot=1.0),
                sysdef('rot_ground', ground, 60, (3.5, 0.9), (16, 5), (6, 4), 1.0, CURSE_GREEN, 0.03, fade=(0.25, 0.7), scale=(0.8, 2.2))]
    if name == 'totem':
        # (round 3: the fire burns in the dragon skull's own eyes - fine tongues of violet flame and sparks; smoke curling up off
        #  its brow and horns, as in his picture)
        eye = skull_eye_points(60, 1.6)
        V, tri = skull_tris()
        crown = []
        for _ in range(60):
            y = rng.uniform(-40, 20)
            h = raycast(V, tri, np.array([rng.uniform(-12, 12), y, 80], np.float32), np.array([0, 0, -1], np.float32))
            if h is not None: crown.append(tuple(float(x) for x in to_totem(h[0][None])[0]))
        # (round 3: "purple flames in the eyes not the sparks") violet flame tongues licking up out of each socket
        return [sysdef('totem_smoke', crown + eye[:10], 16, (2.2, 0.6), (3.2, 1.0), (8, 4), 6, VIOLET, 0.06, axis=(0, 0, 1), decl=(0.2, 0.2),
                       fade=(0.2, 0.7), scale=(0.6, 2.2), hot=1.1)]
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

# ------------------------------------------------------------------------------------------------ the totem's skull (round 3)
# (his pick "Skyrim's dragon skull": the game's own clutter skull, placed by the game beside our stand - never copied into the mod;
#  ours are only the stand, the runes laid on the skull's bone, the violet fire in its eyes and the smoke off it)
SKULL_NIF = 'Clutter\\DeadAnimals\\DragonBonesSkull01.nif'
SKULL_SRC = pathlib.Path(os.environ.get('COA_SKULL', '/mnt/user-data/uploads/un_tmp/trialx'))
SKULL_XF = (0.02, -311.01, -258.68)          # (its shape's own offset in the game's file: the skull about its middle)
SKULL = dict(scale=0.46, pitch=32.0, yaw=-30.0, back=5.0, sink=1.5)   # back: its middle set back from the stand's middle, along its heading   # yaw: its snout's heading from +x; at: its middle (z set on the stand)
SKULL_EYE = (18.6, 4.3)                      # (the socket in the game's skull frame: along, up)


def skull_native():
    obj = OUT / 'skull_vanilla.obj'
    if not obj.exists():
        subprocess.run([str(TOOLS / 'nifobj'), str(SKULL_SRC / 'meshes' / 'clutter' / 'deadanimals' / 'dragonbonesskull01.nif'), str(obj)], check=True, capture_output=True)
    V, T, F = read_obj(obj)
    return V + np.array(SKULL_XF, np.float32), T, F


def skull_pitch():
    th = math.radians(SKULL['pitch'])
    return np.array([[1, 0, 0], [0, math.cos(th), -math.sin(th)], [0, math.sin(th), math.cos(th)]], np.float32)


def skull_yawm():
    # (the game turns +y onto the heading: the skull's snout is its +y)
    a = math.radians(SKULL['yaw'] - 90.0)
    return np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]], np.float32)


def skull_origin():
    """where the skull's middle stands in the totem's frame: on the stand's top, its jaw just into it"""
    V, _, _, _ = model_frame('totem', True)
    Vn, _, _ = skull_native()
    # (round 3: "the dragon skull needs to sit better on the pedestal") as in his picture: the skull's head over the stand's middle,
    # resting on its top - whatever of it is over the stand's top stands on it, its jaw and snout reaching out over the front edge
    P = (Vn @ skull_pitch().T) * SKULL['scale'] @ skull_yawm().T
    h = skull_yawm() @ np.array([0, 1, 0], np.float32)
    off = -h[:2] * SKULL['back']
    top = float(V[:, 2].max())
    R = float(np.hypot(V[:, 0], V[:, 1]).max()) * 0.85
    inside = np.hypot(P[:, 0] + off[0], P[:, 1] + off[1]) < R
    return np.array([off[0], off[1], top - float(P[inside, 2].min()) - SKULL['sink']], np.float32)   # (its open jaw sunk into the stand)


def to_totem(P):
    """points in the skull's pitched frame (unscaled) -> the totem's frame"""
    return (np.asarray(P, np.float32) * SKULL['scale']) @ skull_yawm().T + skull_origin()


def skull_dir():
    """the game's heading for the skull ref (local, before the totem's own yaw): its +y pitched up, turned to its yaw"""
    d = skull_yawm() @ (skull_pitch() @ np.array([0, 1, 0], np.float32))
    return d


def skull_tris():
    V0, T, F = skull_native()
    V = V0 @ skull_pitch().T
    tri = np.array([[a[0], b[0], c[0]] for m, a, b, c in F])
    return V, tri


def raycast(V, tri, o, d):
    A, B, C = V[tri[:, 0]], V[tri[:, 1]], V[tri[:, 2]]
    e1 = B - A; e2 = C - A; p = np.cross(d, e2); det = (e1 * p).sum(1)
    inv = 1 / np.where(np.abs(det) < 1e-9, 1e-9, det)
    s = o - A; u = (s * p).sum(1) * inv; q = np.cross(s, e1); v = (q * d).sum(1) * inv; t = (e2 * q).sum(1) * inv
    ok = (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0) & (np.abs(det) > 1e-9)
    if not ok.any(): return None
    i = int(np.argmin(np.where(ok, t, 1e9)))
    n = np.cross(e1[i], e2[i]); n /= np.linalg.norm(n) + 1e-9
    if np.dot(n, d) > 0: n = -n
    return o + d * t[i], n


# (his picture's three rows of violet runes: over the brow, under the eye, along the jaw - as (along, up) paths on the skull's
#  side, glyph height, how many glyphs)
RUNE_ROWS = [(((5.3, 17.9), (43.7, -5.5)), 7.4, 3), (((-16.5, 15.1), (24.8, -13.1)), 8.1, 4), (((-24.9, -21.0), (14.3, -52.6)), 8.8, 4)]   # (in the game's skull frame: along the brow plate over the eye, the cheek under it, the lower jaw - Dec 17 round 3b)
RUNES = {   # (Elder Futhark-like letters as chisel strokes in a 0..1 box, x 0..0.62)
    'f': [((0.1, 0), (0.1, 1)), ((0.1, 0.55), (0.55, 0.8)), ((0.1, 0.3), (0.5, 0.52))],
    'r': [((0.1, 0), (0.1, 1)), ((0.1, 1), (0.5, 0.78)), ((0.5, 0.78), (0.1, 0.55)), ((0.1, 0.55), (0.52, 0))],
    'th': [((0.1, 0), (0.1, 1)), ((0.1, 0.78), (0.5, 0.5)), ((0.5, 0.5), (0.1, 0.22))],
    'h': [((0.08, 0), (0.08, 1)), ((0.52, 0), (0.52, 1)), ((0.08, 0.68), (0.52, 0.36))],
    'n': [((0.3, 0), (0.3, 1)), ((0.08, 0.66), (0.52, 0.38))],
    't': [((0.3, 0), (0.3, 1)), ((0.3, 1), (0.06, 0.7)), ((0.3, 1), (0.54, 0.7))],
    'k': [((0.1, 0), (0.1, 1)), ((0.1, 0.55), (0.52, 0.92)), ((0.1, 0.55), (0.52, 0.18))],
    'm': [((0.06, 0), (0.06, 1)), ((0.56, 0), (0.56, 1)), ((0.06, 1), (0.56, 0.45)), ((0.56, 1), (0.06, 0.45))],
    'z': [((0.3, 0), (0.3, 1)), ((0.3, 0.55), (0.06, 0.92)), ((0.3, 0.55), (0.54, 0.92))],
    'w': [((0.1, 0), (0.1, 1)), ((0.1, 1), (0.48, 0.78)), ((0.48, 0.78), (0.1, 0.55))],
}
RUNE_TEXT = [['f', 'r', 'r'], ['h', 'f', 'r', 'th'], ['k', 'm', 'z', 't']]


def rune_atlas():
    """the runes as crisp light: each row a strip of the atlas (1024 x 256), carved strokes with a hot core and a soft violet edge"""
    S = 4; W, H = 1024, 256
    out = np.zeros((H * 4, W, 3), np.float32); groove = np.zeros((H * 4, W, 4), np.float32)
    for r, word in enumerate(RUNE_TEXT):
        big = np.zeros((H * S, W * S), np.uint8)
        gw = (W * S) / (len(word) + 0.6)
        for k, ch in enumerate(word):
            x0 = gw * (0.4 + k) ; y0 = H * S * 0.14; gh = H * S * 0.72
            jit = np.random.default_rng(31 + r * 7 + k)
            for (ax, ay), (bx, by) in RUNES[ch]:
                pa = np.array([x0 + ax * gh * 0.9, y0 + (1 - ay) * gh]); pb = np.array([x0 + bx * gh * 0.9, y0 + (1 - by) * gh])
                pa += jit.normal(0, 2 * S, 2); pb += jit.normal(0, 2 * S, 2)
                d = pb - pa; L = np.linalg.norm(d) + 1e-6; n = np.array([-d[1], d[0]]) / L
                w0, w1 = 13 * S, 7 * S                       # (a chisel stroke: broad where struck, thinning to its end)
                poly = np.array([pa + n * w0, pa + d * 0.5 + n * (w0 + w1) * 0.55, pb + n * w1, pb - n * w1, pa + d * 0.5 - n * (w0 + w1) * 0.55, pa - n * w0])
                cv2.fillPoly(big, [np.round(poly * 16).astype(np.int32)], 255, cv2.LINE_AA, shift=4)
                for p in (pa, pb): cv2.circle(big, (int(p[0] * 16), int(p[1] * 16)), int(w0 * 0.55 * 16) if p is pa else int(w1 * 16), 255, -1, cv2.LINE_AA, shift=4)
        m = cv2.resize(big, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
        # (round 3: "engraved instead of flat") the light only deep in the cut - the stroke's middle; the cut itself a dark groove
        # a little wider than the stroke, its upper lip in shadow and its lower lip catching light, laid on the bone first
        inner = cv2.GaussianBlur(cv2.erode(m, np.ones((5, 5), np.uint8)), (0, 0), 1.0)
        core = np.clip(cv2.distanceTransform((m > 0.5).astype(np.uint8), cv2.DIST_L2, 5) / 6.0, 0, 1)
        v = np.array(VIOLET, np.float32)
        col = inner[..., None] * v * 0.65 + core[..., None] ** 1.5 * (v * 0.5 + np.array([0.1, 0.02, 0.08], np.float32))
        out[r * H:(r + 1) * H] = col
        cut = np.clip(cv2.GaussianBlur(cv2.dilate(m, np.ones((7, 7), np.uint8)), (0, 0), 1.6), 0, 1)
        lip_hi = np.clip(np.roll(cut, -3, 0) - cut, 0, 1)          # (the lower lip: a thin pale edge)
        shade = 0.06 + 0.10 * np.clip(np.roll(cut, 4, 0) - cut + 0.5, 0, 1)
        g_rgb = np.dstack([shade * 1.0 + lip_hi * 0.45, shade * 0.85 + lip_hi * 0.40, shade * 0.75 + lip_hi * 0.34])
        g_a = np.clip(cut * 0.9 + lip_hi * 0.6, 0, 1)
        groove[r * H:(r + 1) * H] = np.dstack([g_rgb, g_a])
    out = np.clip(out, 0, 1)
    Image.fromarray((out * 255).astype(np.uint8), 'RGB').save(OUT / 'totem_runes.png')
    Image.fromarray((np.clip(groove, 0, 1) * 255).astype(np.uint8), 'RGBA').save(OUT / 'totem_runegroove.png')
    dds(OUT / 'totem_runegroove.png', 'totem_runegroove.dds', True, 1024)
    return dds(OUT / 'totem_runes.png', 'totem_runes.dds', False, 1024)


def rune_strips():
    """each row laid on both sides of the skull's bone: a grid along its path, each point cast onto the bone from the side and lifted
    a hair off it (our own shapes, following the game's skull)"""
    V, tri = skull_tris(); R = skull_pitch()
    shapes = []
    for r, (((a0, z0), (a1, z1)), gh, n) in enumerate(RUNE_ROWS):
        for side in (1, -1):
            nu, nv = 56, 8
            P = np.full((nv + 1, nu + 1, 3), np.nan, np.float32); UV = np.zeros((nv + 1, nu + 1, 2), np.float32)
            for i in range(nu + 1):
                f = i / nu
                yn = a0 + (a1 - a0) * f; zn = z0 + (z1 - z0) * f
                for j in range(nv + 1):
                    q = R @ np.array([0, yn, zn + gh * (j / nv - 0.5)], np.float32)
                    h = raycast(V, tri, np.array([side * 80.0, q[1], q[2]], np.float32), np.array([-side, 0, 0], np.float32))
                    if h is None or abs(h[0][0]) < 4: continue
                    P[j, i] = h[0] + h[1] * 0.9
                    u = f if side > 0 else 1 - f            # (read the right way round from each side)
                    UV[j, i] = (u, (r + 1 - j / nv) / 4.0)
            # (the bone is ridged: a plane fitted through the plate's hits; each point lies on the plate or the plane, whichever stands
            #  further out, so a glyph lies whole over the bone and never sinks into it)
            ok = ~np.isnan(P[..., 0])
            if ok.sum() < 8: continue
            Q = P[ok]; Afit = np.c_[Q[:, 1], Q[:, 2], np.ones(len(Q))]
            cf = np.linalg.lstsq(Afit, Q[:, 0], rcond=None)[0]
            # (kept a side-facing plate - a strip laid flat along the brow or under the jaw reads edge-on)
            cf[0] = float(np.clip(cf[0], -0.45, 0.45)); cf[1] = float(np.clip(cf[1], -0.55, 0.55))
            cf[2] = float(np.median(Q[:, 0] - cf[0] * Q[:, 1] - cf[1] * Q[:, 2]))
            for j in range(nv + 1):
                for i in range(nu + 1):
                    f = i / nu; yn = a0 + (a1 - a0) * f; zn = z0 + (z1 - z0) * f
                    q = R @ np.array([0, yn, zn + gh * (j / nv - 0.5)], np.float32)
                    xp = cf[0] * q[1] + cf[1] * q[2] + cf[2]
                    xh = P[j, i, 0] if ok[j, i] else xp
                    x = side * max(side * xp, side * xh) + side * 0.5
                    P[j, i] = (x, q[1], q[2])
            for j in range(nv + 1):
                P[j, :, 0] = np.convolve(np.r_[[P[j, 0, 0]] * 2, P[j, :, 0], [P[j, -1, 0]] * 2], np.ones(5) / 5, 'valid')
            Vs, Ts, idx = [], [], {}
            for j in range(nv + 1):
                for i in range(nu + 1):
                    if not np.isnan(P[j, i, 0]):
                        idx[(j, i)] = len(Vs); Vs.append((*to_totem(P[j, i][None])[0], UV[j, i][0], UV[j, i][1]))
            for j in range(nv):
                for i in range(nu):
                    q = [(j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)]
                    if all(k in idx for k in q):
                        a, b, c, d = (idx[k] for k in q)
                        # (no strip stretched across a gap in the bone)
                        if max(np.linalg.norm(np.subtract(Vs[x][:3], Vs[y][:3])) for x, y in ((a, b), (b, c), (c, d), (d, a))) > gh * SKULL['scale'] * 2.5: continue
                        Ts += [(a, b, c), (a, c, d)] if side > 0 else [(a, c, b), (a, d, c)]
            shapes.append((f'totem_runes{r}{"r" if side > 0 else "l"}', Vs, Ts))
    return shapes


def skull_eye_points(n, spread=2.2):
    """inside the skull, where his picture's violet eye-fire burns: about each socket's middle"""
    out = []
    e = skull_pitch() @ np.array([0, SKULL_EYE[0], SKULL_EYE[1]], np.float32)
    for side in (1, -1):
        h = raycast(*skull_tris(), np.array([side * 80.0, e[1], e[2] + 9], np.float32), np.array([-side, 0, 0], np.float32))
        sx = abs(h[0][0]) * 0.85 if h is not None else 14.0   # (in the socket's mouth: the flames seen licking out of it)
        for _ in range(n // 2):
            p = np.array([side * sx, e[1], e[2]], np.float32) + rng.normal(0, spread, 3).astype(np.float32)
            out.append(tuple(float(x) for x in to_totem(p[None])[0]))
    return out


def eye_flames():
    """each socket's flames: where (its middle, a touch out), how wide and tall, its pace and phase"""
    r = np.random.default_rng(77)
    out = []
    e = skull_pitch() @ np.array([0, SKULL_EYE[0], SKULL_EYE[1]], np.float32)
    for side in (1, -1):
        h = raycast(*skull_tris(), np.array([side * 80.0, e[1], e[2] + 9], np.float32), np.array([-side, 0, 0], np.float32))
        sx = abs(h[0][0]) * 0.8 if h is not None else 14.0
        c = to_totem(np.array([[side * sx, e[1], e[2] - 7]], np.float32))[0]
        for j in range(3):
            out.append((c[0] + r.normal(0, 0.5), c[1] + r.normal(0, 0.5), c[2] + r.normal(0, 0.3), r.uniform(3.2, 4.2), r.uniform(5.0, 6.5),
                        r.uniform(22, 30), r.uniform(0, 1.3)))
    return out


def eye_cores():
    """each socket's middle, a touch in from its opening"""
    e = skull_pitch() @ np.array([0, SKULL_EYE[0], SKULL_EYE[1]], np.float32)
    out = []
    for side in (1, -1):
        h = raycast(*skull_tris(), np.array([side * 80.0, e[1], e[2] + 9], np.float32), np.array([-side, 0, 0], np.float32))
        sx = abs(h[0][0]) * 0.75 if h is not None else 14.0
        out.append(tuple(float(x) for x in to_totem(np.array([[side * sx, e[1], e[2] - 2]], np.float32))[0]))
    return out


def eye_star_tex(S=256):
    """a fine star: a hot point, thin rays tapering out, a faint soft bloom - our own, crisp at 256"""
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32); c = (S - 1) / 2
    dx, dy = (xx - c) / c, (yy - c) / c; r = np.hypot(dx, dy) + 1e-6; a = np.arctan2(dy, dx)
    core = np.exp(-(r / 0.06) ** 2)
    rays = np.zeros_like(r)
    for k, (ang, w, L) in enumerate(((0, 0.02, 1.0), (math.pi / 2, 0.02, 0.8), (math.pi / 4, 0.012, 0.5), (-math.pi / 4, 0.012, 0.55))):
        d = np.abs(np.sin(a - ang)) * r
        rays = np.maximum(rays, np.exp(-(d / w) ** 2) * np.clip(1 - r / L, 0, 1) ** 2)
    bloom = np.exp(-(r / 0.35) ** 2) * 0.25
    v = np.clip(core + rays * 0.8 + bloom, 0, 1)
    Image.fromarray((np.dstack([v, v, v]) * 255).astype(np.uint8), 'RGB').save(OUT / 'eye_star.png')
    return dds(OUT / 'eye_star.png', 'eye_star.dds', False, 256)


def build_totem_skullfx():
    """the runes on the skull and its fire, added to the stand's own nif"""
    nif = MESHD / 'trial' / 'totem.nif'
    tex = GT + 'totem_runes.dds'; rune_atlas(); eye_star_tex()
    rows = [f'base {nif}', f'out {nif}']
    for name, Vs, Ts in rune_strips():
        if not Ts: continue
        g = shape_rows(name + '_cut', GT + 'totem_runegroove.dds', 1.0, Vs, Ts)
        g[0] = g[0].replace('blend=add', 'blend=alpha')
        rows += g
        rows += shape_rows(name, tex, 0.95, [(x, y, z, u, v_) for x, y, z, u, v_ in Vs], Ts, 'pulse=4,0.55,1.0')
    # (round 3: "purple flames in the eyes not the sparks") Skyrim's own animated fire (Effects\fxfireanim04loop.dds, the game's file by
    #  its path) burning violet in each socket: a few upright flame cards each, their own pace, always turned to you
    for k, (ex, ey, ez, w, hgt, fps, ph) in enumerate(eye_flames()):
        rows.append(f'shape eyeflame{k} tex=Effects\\fxfireanim04loop.dds color={VIOLET[0]},{VIOLET[1]},{VIOLET[2]},1 scale=1.6 blend=add '
                    f'billboard=2 at={ex:.2f},{ey:.2f},{ez:.2f} flip=8x4 fps={fps:.1f} phase={ph:.2f}')
        cu, cv = 1 / 8, 1 / 4
        for X, Y, u, v in ((-w / 2, hgt * 0.8, 0, 0), (w / 2, hgt * 0.8, cu, 0), (w / 2, -hgt * 0.2, cu, cv), (-w / 2, -hgt * 0.2, 0, cv)):
            rows.append(f'v {X:.3f} {Y:.3f} 0 {u:.4f} {v:.4f}')
        rows += ['t 0 1 2', 't 0 2 3']
    # (the bright point of light at the heart of each eye, as in his picture: a fine star of rays, breathing)
    for k, (ex, ey, ez) in enumerate(eye_cores()):
        rows.append(f'shape eyecore{k} tex={GT}eye_star.dds color={VIOLET[0]},{VIOLET[1]},{VIOLET[2]},1 scale=2.2 blend=add billboard=1 '
                    f'at={ex:.2f},{ey:.2f},{ez:.2f} pulse=2.4,0.7,1.2')
        for X, Y, u, v in ((-1.8, 1.8, 0, 0), (1.8, 1.8, 1, 0), (1.8, -1.8, 1, 1), (-1.8, -1.8, 0, 1)):
            rows.append(f'v {X:.3f} {Y:.3f} 0 {u:.4f} {v:.4f}')
        rows += ['t 0 1 2', 't 0 2 3']
    fxwrite(rows, nif)
    d = skull_dir(); o = skull_origin()
    (OUT / 'totem_skull.txt').write_text(f'{SKULL_NIF}\nat {o[0]:.2f} {o[1]:.2f} {o[2]:.2f}\ndir {d[0]:.4f} {d[1]:.4f} {d[2]:.4f}\nscale {SKULL["scale"]}\n')
    print('totem skull at', o, 'dir', d)


# (round 2) how each body is made, and how bright its light: his "Glow / magic too weak", runes "Brighter, like the picture"
SHAPE = {'rotseal': ('vol', dict(bulge=0.0, rimk=0.6, carve=0.14, lump=0.10, taper=0.15, side_tile=90.0)), 'totem': ('vol', dict(drum_from=1422, drum_only=True)),
         'runestone': ('vol', dict(bulge=0.0, rimk=0.6, carve=0.12, lump=0.08, side_tile=110.0)), 'markedstone': ('vol', dict(bulge=0.0, rimk=0.6, carve=0.14, lump=0.10, side_tile=45.0)),
         'echoshard': ('vol', dict(bulge=0.0, rimk=0.55, carve=0.06, lump=0.0, taper=0.3))}   # (round 3: the shard his picture front and back, its edge thin)
ASKW = {'totem': dict(paint='glow', glowcut=0.30), 'rotseal': dict(paint='glow'),
        'runestone': dict(glowmode='bright', glowcut=0.68, paint='glow', nscale=0.15, clean=dict(foot=0.13, band=0.08, open=0.05)),
        'echoshard': dict(glowmode='bright', glowcut=0.6, nscale=0.1, clean=dict(band=0.03, open=0.02, fill=0.02, dark=0.9, cast=0.12)),
        'markedstone': dict(glowmode='bright', glowcut=0.60, paint='glow', nscale=0.15, clean=dict(band=0.08, open=0.06))}
EMIT = {'rotseal': 0.75, 'totem': 1.9, 'runestone': 2.4, 'markedstone': 2.4, 'echoshard': 2.0}


ROCK_D, ROCK_N = 'landscape\\mountains\\mountainslab01.dds', 'landscape\\mountains\\mountainslab01_n.dds'
ROCK_SRC = pathlib.Path(os.environ.get('COA_ROCK', '/mnt/user-data/uploads/un_tmp/trialx/textures'))


def skyrim_rock_preview(name):
    """(for the preview only: the player's own copy of Skyrim's cliff rock, staged from his game into build/ - never committed)"""
    d = Image.open(ROCK_SRC / 'landscape' / 'mountains' / 'mountainslab01.dds').convert('RGB').resize((2048, 2048), Image.LANCZOS)
    n = Image.open(ROCK_SRC / 'landscape' / 'mountains' / 'mountainslab01_n.dds').convert('RGBA').resize((2048, 2048), Image.LANCZOS)
    d.save(OUT / f'{name}_side_d.png'); n.save(OUT / f'{name}_side_n.png')


def to_curse_green(png):
    """(Dec 17) the rot-seal's violet turned the curse's dark green: every violet-hued texel's hue moved to green, its depth of colour
    and its light kept"""
    im = cv2.imread(str(png), cv2.IMREAD_UNCHANGED)
    hsv = cv2.cvtColor(im[..., :3], cv2.COLOR_BGR2HSV)
    h = hsv[..., 0].astype(np.int32)                    # (0..179: violet ~ 125-165)
    vio = ((h >= 115) & (h <= 170)).astype(np.float32) * np.clip((hsv[..., 1].astype(np.float32) - 25) / 40, 0, 1)
    hsv2 = hsv.copy(); hsv2[..., 0] = np.where(vio > 0, 62, hsv[..., 0])   # (~124 degrees: the altar's green)
    g = cv2.cvtColor(hsv2, cv2.COLOR_HSV2BGR).astype(np.float32)
    out = im[..., :3].astype(np.float32) * (1 - vio[..., None]) + g * vio[..., None]
    im[..., :3] = np.clip(out, 0, 255).astype(np.uint8)
    cv2.imwrite(str(png), im)


def build_solid(name, pic, height, thick, texh, cells, hue, col, cut, ground):
    kw2 = dict(glowcut=cut, nscale=0.15); kw2.update(ASKW.get(name, {}))
    info = AS.build(name, pic, height, thick, texh, cells, hue=hue, OUT=OUT, REF=REF, **kw2)
    kind, kw = SHAPE[name]
    (TS.vol if kind == 'vol' else TS.crystal)(name, info, OUT, **kw)
    if name in ('runestone', 'markedstone'): TS.calm_face(name, OUT)
    if name == 'rotseal': to_curse_green(OUT / f'{name}_d.png')
    vanilla_side = kind == 'vol' and kw.get('side_tile')
    if kind == 'vol' and not vanilla_side:
        if name == 'echoshard': TS.rock_side(name, OUT, tint=np.array([0.52, 0.66, 0.78]), grain=0.12, cracks=False)   # (its edge the crystal's own pale blue, no rock grain)
        else: TS.rock_side(name, OUT)
    if vanilla_side: skyrim_rock_preview(name)
    d, n, g = dds(OUT / f'{name}_d.png', f'{name}_d.dds'), dds(OUT / f'{name}_n.png', f'{name}_n.dds', True), dds(OUT / f'{name}_g.png', f'{name}_g.dds')
    if vanilla_side:   # (his pick: Skyrim's own cliff rock on the sides - the game's file by its path, never copied into the mod)
        sd, sn = ROCK_D, ROCK_N
    else:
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
    if name == 'totem': build_totem_skullfx()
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
    # (round 3: "the first raven you made was closer" - his picture itself on the parts again, brighter ("Too see-through / faint");
    #  no lofted body ("looks like a blob"): the body his picture's own middle, folded a little along the spine like a bird's back)
    tex = light_tex(rgb, 'raven_light', 2048, gain=1.35)
    ys = lambda py: (sh - py) * k
    rows = [f'out {MESHD / "trial" / "raven.nif"}']
    V, T = [], []
    ny = 16
    for i in range(ny + 1):
        v = i / ny; py = v * H
        for f in (-1.0, 0.0, 1.0):
            x = f * bw * 0.8 * k
            ridge = 4.5 * (1 - 0.7 * v) if f == 0 else 0.0
            V.append((x, ys(py), ridge, (cx + f * bw * 0.8) / W, v))
    for i in range(ny):
        a = i * 3
        T += [(a, a + 3, a + 1), (a + 1, a + 3, a + 4), (a + 1, a + 4, a + 2), (a + 2, a + 4, a + 5)]
    RAVEN_MESH['body'] = (V, T, None)
    rows += shape_rows('body', tex, 1.3, V, T)
    sx = bw * k * 0.8
    span = (W / 2 - bw * 0.8) * k
    e = span * RAVEN_ELBOW
    RAVEN_MESH['_joints'] = dict(WR=(sx, 0, 0), WL=(-sx, 0, 0), WR2=(e, 0, 0), WL2=(-e, 0, 0))
    rows += [f'node WR FX {sx:.2f} 0 0', f'node WL FX {-sx:.2f} 0 0', f'node WR2 WR {e:.2f} 0 0', f'node WL2 WL {-e:.2f} 0 0']
    u_sh_r = (cx + bw * 0.8) / W; u_el_r = (cx + bw * 0.8 + e / k) / W
    u_sh_l = (cx - bw * 0.8) / W; u_el_l = (cx - bw * 0.8 - e / k) / W
    # each wing part a slightly cambered sheet (two rows bowed up a little at its leading edge), not a flat card
    ge = e / span

    def wing(x0, x1, u0, u1, parent, name, g0=0.0, g1=1.0):
        # (round 3: "The birds wings are separated and makes a line in the wings": the camber runs on across the whole wing - g its
        #  place along the full span - so the inner wing and the hand meet edge to edge at the elbow, on its turning line, with no step)
        Vw, Tw = [], []
        nx, ny = 10, 12
        for i in range(ny + 1):
            v = i / ny
            for j in range(nx + 1):
                f = j / nx
                x = x0 + (x1 - x0) * f
                y = ys(v * H)
                g = g0 + (g1 - g0) * f
                camber = 3.0 * math.sin(math.pi * min(1.0, v * 1.4)) * (1 - 0.6 * g) * min(1.0, g / 0.12) * min(1.0, abs(g - ge) / 0.1)
                Vw.append((x, y, camber, u0 + (u1 - u0) * f, v))
        for i in range(ny):
            for j in range(nx):
                a0 = i * (nx + 1) + j; a1 = a0 + 1; b0 = a0 + nx + 1; b1 = b0 + 1
                Tw += [(a0, b0, a1), (a1, b0, b1)]
        RAVEN_MESH[name] = (Vw, Tw, parent)
        return shape_rows(name, tex, 1.3, Vw, Tw, f'parent={parent}')
    ge = e / span
    rows += wing(0, e, u_sh_r, u_el_r, 'WR', 'wing_r', 0.0, ge)
    rows += wing(0, span - e, u_el_r, 1.0, 'WR2', 'hand_r', ge, 1.0)
    rows += wing(0, -e, u_sh_l, u_el_l, 'WL', 'wing_l', 0.0, ge)
    rows += wing(0, -(span - e), u_el_l, 0.0, 'WL2', 'hand_l', ge, 1.0)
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
GHOST_SRC = SKULL_SRC if 'SKULL_SRC' in dir() else None


def wraith_systems():
    """(round 3: "Too blobby, Should trail behind") the wraith is the zombie's own body made a see-through violet ghost in the game
    (src/CurseTrials.inl); what rides on it is fine: many small wisps of violet mist shed round its legs and body that hang where they
    were left - so as it drifts they stream out behind it in a long thin wake - and fine motes, the altar's particle style"""
    legs = [(math.cos(a) * r, math.sin(a) * r, rng.uniform(0, 75)) for a, r in zip(rng.uniform(0, 2 * math.pi, 200), rng.uniform(2, 22, 200))]
    body = [(rng.normal(0, 10), rng.normal(0, 6), rng.uniform(70, 160)) for _ in range(120)]
    return [sysdef('wraith_legs', legs, 420, (2.4, 0.6), (4.5, 1.4), (3, 2), 2, VIOLET, 0.10, fade=(0.1, 0.75), scale=(0.6, 3.0), world=True),
            sysdef('wraith_wisps', body, 90, (1.8, 0.5), (2.4, 0.8), (4, 2), 6, VIOLET, 0.12, fade=(0.12, 0.7), scale=(0.6, 2.0),
                   axis=(0, 0, 1), decl=(0.5, 0.3), world=True),
            sysdef('wraith_motes', body + legs[:60], 80, (2.0, 0.5), (0.35, 0.1), (5, 3), 5, VIOLET, 1.0, hot=1.7, fade=(0.1, 0.6), world=True)]


def build_wraith():
    nif = MESHD / 'trial' / 'wraith.nif'
    if nif.exists(): nif.unlink()
    graft(nif, wraith_systems(), 'wraith')


BEAM_H = 1800.0
BEAM_W = 70.0


def bolt_path(r, x0, y0, x1, y1, rough, depth=6):
    """a lightning bolt by midpoint displacement: sharp zigzags at every scale, never a smooth line"""
    P = [(x0, y0), (x1, y1)]
    amp = rough
    for _ in range(depth):
        Q = [P[0]]
        for (ax, ay), (bx, by) in zip(P[:-1], P[1:]):
            mx, my = (ax + bx) / 2, (ay + by) / 2
            dx, dy = bx - ax, by - ay; L = math.hypot(dx, dy) + 1e-6
            off = r.normal(0, amp)
            Q += [(mx - dy / L * off, my + dx / L * off), (bx, by)]
        P = Q; amp *= 0.55
    return P


def energy_tex(name, w=256, h=2048, seed=12):
    """the beam's core: many fine strands of light running its length (each its own width, brightness and flicker along it - noise
    that tiles top to bottom, so it can pour forever), a thin white-hot heart, red at its body and deep red at its edges"""
    import trialsolids as TS2
    r = np.random.default_rng(seed)
    u = np.linspace(-1, 1, w)[None, :]
    img = np.zeros((h, w), np.float32)
    def tile_v(n):
        k = np.abs(np.linspace(-1, 1, n.shape[0]))[:, None]
        return n * (1 - k) + np.roll(n, n.shape[0] // 2, 0) * k
    for _ in range(46):
        x0 = r.normal(0, 0.32); wd = r.uniform(0.006, 0.03); amp = r.uniform(0.25, 1.0)
        along = tile_v(TS2.fbm(h, 8, int(r.integers(1e6)), 4, 16))[:, :1]
        along = np.clip((along - along.mean()) / (along.std() + 1e-6) * 0.5 + 0.6, 0, 1.4)
        wav = 0.02 * tile_v(TS2.fbm(h, 8, int(r.integers(1e6)), 3, 48))[:, :1]     # (a strand wavers a little side to side)
        img += amp * along * np.exp(-((u - x0 - wav) / wd) ** 2)
    img = img / img.max()
    heart = np.exp(-(u / 0.05) ** 2) * 0.9 + np.exp(-(u / 0.16) ** 2) * 0.35
    side = np.clip((1 - np.abs(u)) / 0.35, 0, 1) ** 1.5
    v = np.clip(img * 0.9 + heart, 0, 2) * side
    rgb = np.stack([np.clip(v * 1.0, 0, 1), np.clip(v * 0.16 + np.clip(v - 1.0, 0, 1) * 0.8, 0, 1),
                    np.clip(v * 0.08 + np.clip(v - 1.05, 0, 1) * 0.7, 0, 1)], -1)
    return light_tex(rgb, name, 2048, gain=1.0, floor=0.0)


def crackle_tex(name, w=512, h=2048, seed=4, bolts=5):
    """(round 3: "Bolts too straight / like lines") real forked lightning crawling up the beam's sides: each bolt a jagged zigzag
    at every scale (midpoint displacement) that forks two and three times, branches thinner and fainter; bolts of different lengths
    up the strip, which tiles top to bottom so it climbs forever; soft to nothing at the strip's sides"""
    r = np.random.default_rng(seed)
    S = 2
    img = np.zeros((h * S, w * S), np.float32)
    def draw(P, width, val):
        Pi = np.int32(np.round(np.array(P) * S * 16))
        for off in (0, -h * S * 16, h * S * 16):   # (drawn again a strip up and down: it tiles)
            Q = Pi.copy(); Q[:, 1] += off
            cv2.polylines(img, [Q], False, val, max(1, int(width * S)), cv2.LINE_AA, shift=4)
    def fork(x0, y0, x1, y1, rough, width, val, level):
        P = bolt_path(r, x0, y0, x1, y1, rough)
        draw(P, width, val)
        if level >= 2: return
        for _ in range(r.integers(1, 4)):
            k = int(r.integers(len(P) // 6, len(P) * 5 // 6)); bx, by = P[k]
            ang = math.atan2(y1 - y0, x1 - x0) + r.choice([-1, 1]) * r.uniform(0.35, 0.9)
            L = math.hypot(x1 - x0, y1 - y0) * r.uniform(0.2, 0.45)
            fork(bx, by, bx + math.cos(ang) * L, by + math.sin(ang) * L, rough * 0.6, width * 0.6, val * 0.65, level + 1)
    for bi in range(bolts):
        y0 = r.uniform(0, h); L = r.uniform(0.35, 0.8) * h
        x0 = r.uniform(w * 0.35, w * 0.65); x1 = np.clip(x0 + r.normal(0, w * 0.12), w * 0.25, w * 0.75)
        fork(x0, y0 + L, x1, y0, w * 0.13, 2.6, 1.0, 0)
    img = cv2.resize(img, (w, h), interpolation=cv2.INTER_AREA)
    glow = cv2.GaussianBlur(img, (0, 0), 3) * 1.2 + cv2.GaussianBlur(img, (0, 0), 10) * 0.5
    core = np.clip(img + glow, 0, 4)
    u = np.abs(np.linspace(-1, 1, w))[None]
    side = np.clip((1 - u) / 0.25, 0, 1)
    core *= side; img = img * side
    rgb = np.stack([np.clip(core * 1.0, 0, 1), np.clip(core * 0.16 + img * 0.75, 0, 1), np.clip(core * 0.08 + img * 0.6, 0, 1)], -1)
    return light_tex(rgb, name, 2048, gain=1.0, floor=0.0)


def smoke_tex(name, w=512, h=1024, seed=33):
    """(round 3: "Needs the dark smoke") his picture's dark red smoke rolling up round the beam: torn wisps of near-black red with
    see-through gaps, tiling every way so it can climb and turn forever (drawn alpha-blended in the game: it darkens)"""
    import trialsolids as TS2
    def tile_v(n):
        k = np.abs(np.linspace(-1, 1, n.shape[0]))[:, None]
        return n * (1 - k) + np.roll(n, n.shape[0] // 2, 0) * k
    f = tile_v(TS2.fbm(h, w, seed, 6, 40)); g = tile_v(TS2.fbm(h, w, seed + 5, 5, 12))
    f = (f - f.mean()) / (f.std() + 1e-6); g = (g - g.mean()) / (g.std() + 1e-6)
    wisp = np.clip((f * 0.7 + g * 0.45 - 0.15) / 1.3, 0, 1) ** 1.6
    a = np.clip(wisp * 0.85, 0, 1) * (np.sin(np.linspace(0, math.pi, w))[None] ** 1.5)   # (no card's edge ever shows)
    lum = 0.6 + 0.4 * np.clip(g * 0.5 + 0.5, 0, 1)
    rgb = np.stack([0.20 * lum, 0.025 * lum, 0.02 * lum], -1)
    im = Image.fromarray((np.dstack([rgb, a]) * 255).astype(np.uint8), 'RGBA')
    im.save(OUT / f'{name}.png')
    return dds(im, f'{name}.dds', True, 1024)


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


BEAM_FOOT = 0.16    # (round 3: "Soft fade at the foot" - the lowest part of the column fades to nothing, so as it is drawn up into
                    #  the sky its foot never shows a hard cut)


def green_beam_textures():
    """(his ask) the beam's textures turned from the picture's red to the cursed altar's dark green: each pixel's brightness laid on a
    ramp - deep green in its glow, the altar's green through the body, pale green-white only in the hottest core"""
    ramp_x = np.array([0.0, 0.25, 0.6, 1.0], np.float32)
    ramp = np.array([[0.0, 0.0, 0.0], [0.01, 0.16, 0.04], [0.05, 0.48, 0.13], [0.30, 0.80, 0.36]], np.float32)   # (dark: never white)
    for n in ('beam_core', 'beam_crackle', 'beam_ground'):
        im = np.asarray(Image.open(OUT / f'{n}.png').convert('RGBA'), np.float32) / 255
        l = np.clip(im[..., :3].max(-1), 0, 1)
        rgb = np.stack([np.interp(l, ramp_x, ramp[:, c]) for c in range(3)], -1)
        a = np.clip(rgb.max(-1), 0, 1)
        Image.fromarray((np.dstack([rgb, a]) * 255).astype(np.uint8), 'RGBA').save(OUT / f'{n}_green.png')
        dds(OUT / f'{n}_green.png', f'{n}_green.dds', True, 2048)
    im = np.asarray(Image.open(OUT / 'beam_smoke.png').convert('RGBA'), np.float32) / 255
    l = im[..., :3].max(-1, keepdims=True) / 0.2
    rgb = l * np.array([0.02, 0.13, 0.04], np.float32)
    Image.fromarray((np.dstack([np.clip(rgb, 0, 1), im[..., 3]]) * 255).astype(np.uint8), 'RGBA').save(OUT / 'beam_smoke_green.png')
    dds(OUT / 'beam_smoke_green.png', 'beam_smoke_green.dds', True, 1024)


def beam_card_rows(name, tex, br, a, half, reps, extra, top=1.0):
    """an upright card of the beam: three rows of corners - its foot clear, full from BEAM_FOOT of its height up, a little softer at
    its top - the fade in its vertex colours (they hold however the texture scrolls)"""
    c, s_ = math.cos(a), math.sin(a)
    rows = [f'shape {name} tex={tex} color=1,1,1,1 scale={br:.2f} blend=add clamp=0 {extra}'.rstrip()]
    for z, v, k in ((BEAM_H, 0.0, top), (BEAM_H * BEAM_FOOT, (1 - BEAM_FOOT) * reps, 1.0), (0.0, reps, 0.0)):
        for sgn, u in ((-1, 0.0), (1, 1.0)):
            rows.append(f'v {sgn * half * c:.3f} {sgn * half * s_:.3f} {z:.3f} {u:.4f} {v:.4f} {k:.3f} {k:.3f} {k:.3f} {k:.3f}')
    rows += ['t 0 1 3', 't 0 3 2', 't 2 3 5', 't 2 5 4']
    return rows


def build_beam():
    """(the night's arrivals: his picture's beam) the bright core (three crossed cards of his picture's column), forked lightning
    crawling up its sides, dark red smoke rolling up round it, its foot fading to nothing; the strike's sparks falling. The ground's
    cracks and dust are a nif of their own (night_beam_ground.nif) that stays on the ground while the column is drawn up"""
    # (Dec 17, 17:29: "make the beam actually real instead of just painting it on" - its core no longer his picture's column: a column
    #  of energy of our own, fine strands of light streaming down through it, white-hot only along its heart, soft to nothing at its sides)
    tex = energy_tex('beam_core')
    ctex = crackle_tex('beam_crackle')
    stex = smoke_tex('beam_smoke')
    gtex = cracks_tex('beam_ground')
    green_beam_textures()
    global BEAM_GREEN
    was = BEAM_GREEN
    # (Dec 17, his pick: the common dead come down in the cursed altar's dark green, elites and bosses in his red)
    for BEAM_GREEN, sfx in ((False, ''), (True, '_green')):
        names = [GT + n + sfx + '.dds' for n in ('beam_core', 'beam_crackle', 'beam_smoke', 'beam_ground')]
        build_beam_nifs(sfx, *names)
    BEAM_GREEN = was


def build_beam_nifs(sfx, tex, ctex, stex, gtex):
    nif = MESHD / 'fx' / f'night_beam{sfx}.nif'
    if nif.exists(): nif.unlink()
    rows = [f'out {nif}']
    for i in range(3):
        rows += beam_card_rows(f'core{i}', tex, 1.15, math.pi * i / 3, BEAM_W * 1.1, BEAM_H / (BEAM_W * 1.6 * 6), f'vscroll={0.45 + 0.1 * i}')
    for i, (spd, per) in enumerate(((-0.6, 0.11), (-0.9, 0.17), (-0.5, 0.23), (-0.75, 0.13))):
        cw = BEAM_W * 2.4
        rows += beam_card_rows(f'crackle{i}', ctex, 1.2, math.pi * i / 4 + math.pi / 8, cw, BEAM_H / (cw * 2 * 4), f'vscroll={spd} pulse={per},0.1,1.5')
    # (Dec 17, 16:23: "remove the fog behind the beam or make it look better ... like the echo alter particles" - the smoke cards
    #  gone; fine wisps and motes in the altar's style climb round the column instead - beam_systems)
    fxwrite(rows, nif)
    graft(nif, beam_systems(), f'night_beam{sfx}')
    # (the ground under it: its own nif, left on the ground)
    gnif = MESHD / 'fx' / f'night_beam_ground{sfx}.nif'
    if gnif.exists(): gnif.unlink()
    gw = 300.0
    V, T = quad(-gw, -gw, gw, gw, 0, 0, 1, 1, z=2.0)
    fxwrite([f'out {gnif}'] + shape_rows('ground', gtex, 1.0, V, T, 'pulse=1.6,0.75,1.1'), gnif)
    graft(gnif, beam_ground_systems(), f'night_beam_ground{sfx}')


def beam_systems():
    """what rides on the column (its foot drawn up with it: the embers fall away from its foot as it lifts)"""
    strike = [(rng.normal(0, 14), rng.normal(0, 14), rng.uniform(2, 24)) for _ in range(40)]
    column = [(math.cos(a) * BEAM_W * 1.2, math.sin(a) * BEAM_W * 1.2, z) for a, z in zip(rng.uniform(0, 2 * math.pi, 80), rng.uniform(BEAM_H * 0.1, 700, 80))]
    RC, GL = ((0.10, 0.55, 0.16), (0.30, 0.80, 0.36)) if BEAM_GREEN else (RED, (1.0, 0.35, 0.2))
    # (in the altar's style: fine wisps of the beam's own colour curling up round it, and fine motes spiralling up with them)
    shell = [(math.cos(a) * BEAM_W * r_, math.sin(a) * BEAM_W * r_, z) for a, r_, z in
             zip(rng.uniform(0, 2 * math.pi, 160), rng.uniform(1.3, 2.4, 160), rng.uniform(BEAM_H * 0.08, 900, 160))]
    WC = (0.06, 0.40, 0.12) if BEAM_GREEN else (0.55, 0.06, 0.03)
    wisps = [sysdef('beam_wisps', shell, 70, (1.6, 0.4), (5.0, 1.5), (40, 15), 30, WC, 0.07, axis=(0, 0, 1), decl=(0.3, 0.2),
                    fade=(0.2, 0.7), scale=(0.6, 1.8), hot=1.0),
             sysdef('beam_motes', shell, 110, (1.6, 0.5), (0.4, 0.12), (70, 25), 40, GL, 1.0, axis=(0, 0, 1), decl=(0.35, 0.2),
                    hot=1.7, fade=(0.1, 0.6))]
    core = [(rng.normal(0, BEAM_W * 0.18), rng.normal(0, BEAM_W * 0.18), z) for z in rng.uniform(BEAM_H * 0.12, BEAM_H, 200)]
    rush = [sysdef('beam_rush', core, 260, (0.35, 0.1), (0.3, 0.08), (700, 200), -200, GL, 1.0, axis=(0, 0, -1), decl=(0.05, 0.04),
                   hot=2.0, fade=(0.05, 0.4), scale=(1.0, 0.6))]
    return rush + wisps + [sysdef('beam_sparks', strike, 220, (0.7, 0.3), (0.45, 0.12), (260, 140), -300, RC, 1.0, axis=(0, 0, 1), decl=(1.1, 0.4), hot=1.9, fade=(0.03, 0.5), world=True),
            sysdef('beam_glints', column, 70, (0.5, 0.2), (0.35, 0.1), (120, 40), 0, GL, 1.0, axis=(0, 0, 1), decl=(0.15, 0.1),
                   hot=1.8, fade=(0.05, 0.5))]


def beam_ground_systems():
    ring = [(math.cos(a) * r, math.sin(a) * r, 4.0) for a, r in zip(rng.uniform(0, 2 * math.pi, 120), rng.uniform(30, 260, 120))]
    RC, DU = ((0.10, 0.55, 0.16), (0.05, 0.35, 0.10)) if BEAM_GREEN else (RED, (0.8, 0.12, 0.06))
    return [sysdef('beam_embers', ring, 110, (1.8, 0.5), (0.55, 0.15), (34, 14), 20, RC, 0.95, axis=(0, 0, 1), decl=(0.25, 0.2), hot=1.6),
            sysdef('beam_dust', ring, 40, (2.4, 0.6), (14, 5), (10, 5), 4, DU, 0.12, fade=(0.2, 0.7), scale=(0.7, 2.0))]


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


# ------------------------------------------------------------------------------------------------ the rot-seal's own dead (Dec 17, 17:36)
SEAL_RING = 350.0        # (his "a ring within 5 meters around the floating seal": 5 m)


def seal_ring_systems():
    """(his pick "Band of mist") no line on the ground: a low band of the curse's green mist and fine motes turning slowly round
    the seal at 5 m - drifting along the ring (the game turns the whole band too: src/CurseTrials.inl)"""
    mist, motes = [], []
    for a, r, z in zip(rng.uniform(0, 2 * math.pi, 220), rng.normal(SEAL_RING, 18, 220), rng.uniform(4, 24, 220)):
        t = (-math.sin(a), math.cos(a))
        mist.append((math.cos(a) * r, math.sin(a) * r, z, t[0], t[1], 0.04))
    for a, r, z in zip(rng.uniform(0, 2 * math.pi, 160), rng.normal(SEAL_RING, 22, 160), rng.uniform(2, 28, 160)):
        t = np.array([-math.sin(a) * 0.45, math.cos(a) * 0.45, 1.0]); t /= np.linalg.norm(t)
        motes.append((math.cos(a) * r, math.sin(a) * r, z, *map(float, t)))
    MIST = (0.08, 0.46, 0.15)
    return [sysdef('ring_mist', mist, 110, (4.2, 1.0), (30, 9), (20, 8), 0.5, MIST, 0.05, fade=(0.25, 0.7), scale=(0.7, 1.8), radial=True),
            sysdef('ring_motes', motes, 45, (2.6, 0.6), (0.4, 0.12), (16, 6), 4, CURSE_GREEN, 0.7, fade=(0.1, 0.6), radial=True, hot=1.1)]


def seal_emerge_systems():
    """(his pick "Green flare + smoke") where one of the seal's dead comes: a burst of green embers, then dark green smoke rolling up,
    and it walks out of the smoke as it clears (it shows 0.6 s in - src/Director.cpp g_quietArrive). Skyrim's effect shaders cannot
    draw black (found Dec 13), so the smoke is the curse's darkest green."""
    burst = []
    for _ in range(90):
        d = rng.normal(0, 1, 3); d[2] = abs(d[2]) * 1.4 + 0.3; d /= np.linalg.norm(d)
        burst.append((float(d[0] * 6), float(d[1] * 6), float(8 + d[2] * 6), *map(float, d)))
    disc = [(math.cos(a) * r, math.sin(a) * r, rng.uniform(4, 40)) for a, r in zip(rng.uniform(0, 2 * math.pi, 120), rng.uniform(0, 55, 120))]
    SMOKE = (0.05, 0.30, 0.10)
    return [sysdef('em_flare', burst, 800, (0.8, 0.3), (0.45, 0.12), (230, 90), -260, (0.30, 0.85, 0.36), 0.75, fade=(0.02, 0.5),
                   once=0.12, radial=True, hot=1.3),
            sysdef('em_flash', burst, 160, (0.35, 0.1), (20, 6), (40, 20), 0, CURSE_GREEN, 0.10, fade=(0.05, 0.6), once=0.1, radial=True, hot=1.0),
            sysdef('em_smoke', disc, 170, (1.8, 0.4), (26, 8), (34, 14), 6, SMOKE, 0.2, fade=(0.15, 0.75), scale=(0.5, 2.0),
                   axis=(0, 0, 1), decl=(0.6, 0.3), once=0.9),
            sysdef('em_motes', disc, 60, (1.6, 0.4), (0.35, 0.1), (26, 10), 8, CURSE_GREEN, 0.7, fade=(0.1, 0.6), axis=(0, 0, 1),
                   decl=(0.4, 0.3), once=1.2, hot=1.1)]


def build_sealfx():
    for nm, fn in (('rotseal_ring', seal_ring_systems), ('seal_emerge', seal_emerge_systems)):
        nif = MESHD / 'fx' / f'{nm}.nif'
        nif.parent.mkdir(parents=True, exist_ok=True)
        if nif.exists(): nif.unlink()
        graft(nif, fn(), nm)


def build(only=None):
    for s in SOLID:
        if not only or s[0] in only: build_solid(*s)
    for name, fn in (('raven', build_raven), ('wraith', build_wraith), ('beam', build_beam), ('moon', build_moon), ('sealfx', build_sealfx)):
        if not only or name in only: fn()


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['build']: build(a[1:])
    elif a[:1] == ['preview']:
        import trialpreview
        trialpreview.main(a[1:])
