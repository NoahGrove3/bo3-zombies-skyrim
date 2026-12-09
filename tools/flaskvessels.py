"""(Noah, Dec 9: "Make sure to update the flask models with their new abilities and looks as well as make sure the flasks look good
in the players hand when holding it" - his picks: made from Skyrim's own vessels; held cupped in the palm; larger, game-readable,
about 1.5x a real bottle; a new layer each tier; the tier look on the spinning bottle in flight) the six new flasks' bottles, each
cut from one of Skyrim's own vessels (read on his PC by tools/vanillanif.py, never committed: their textures are named by the
game's own paths) and dressed in its theme:

  slot  key         flask             vessel                                    theme
  0     dragonfire  Dragonfire Flask  clutter\\potions\\potionstaminaextra      amber glass, its bands in dragon bone, ember liquid glowing
  1     storm       Stormcaller Flask clutter\\potions\\potionfortifymagirateextreme  clear glass, iron bands, a storm cloud flickering inside
  2     draugr      Draugr's Breath   clutter\\sburialurn01                     a Nordic burial urn, rimed over with frost; blue mist
  3     aetherium   Aetherium Shard   the Dwemer gem chest's lid (clutter\\containers\\dwesoulgemcontainer01), as both caps; a brass cage
                                       (bars in the Centurion's own brass); a black-soul-gem-cut crystal glowing Aetherium blue-gold
  4     gravewell   Gravewell         clutter\\potions\\potionfortifyskill01      black glass, a slow void swirling inside
  5     thuum       Thu'um Flask      clutter\\glazedjugsmall01                 a stone jug in the word-wall stone (ridgedstone01dragonswitch),
                                       its carved dragon-script lit by its own glow map (ruinsdragonglow02)

The tier layers (his pick, "A new layer each tier"; src/Classes.cpp FlaskLook shows each from its tier): Base the vessel alone;
Tier I (shapes t1_*) its liquid or crystal or runes glow; Tier II (t2_*) wisps of its element rise off the neck; Legendary (t3_*)
a brighter pulse through it and fine sparks round it.

Files (assets/fx/Meshes/CurseOfAlduin/alchemist/):
  flask_<key>_t<0..3>.nif   the thrown one at each tier, tumbling end over end about X (1.6 turns a second)
  flask_<key>_held.nif      in the hand (every layer; the game culls those above your tier), cupped: the belly at the hand's origin

    python3 tools/flaskvessels.py [keys...] [--turntable <dir>]
"""
import math, pathlib, shutil, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from vanillanif import shapes
from throwdagger import Mesh, unit, tileable, height_to_normal, tool
import flasks as fl

ROOT = pathlib.Path(__file__).resolve().parent.parent
VAN = ROOT / 'build' / 'vanilla'
OUT = ROOT / 'assets' / 'fx'
MESHDIR = OUT / 'Meshes' / 'CurseOfAlduin' / 'alchemist'
TEXDIR = OUT / 'Textures' / 'CurseOfAlduin' / 'alchemist'
TEXREL = 'CurseOfAlduin\\alchemist\\'
WORK = ROOT / 'build' / 'flaskvessels'
TOOLS = pathlib.Path('/home/claude/tools')
fl.TEXDIR, fl.TEXREL, fl.WORK = TEXDIR, TEXREL, WORK
SPIN = 1.6
T4 = 'CurseOfAlduin\\alchemist\\fl4k_'
TEX4 = {'glass_n': T4 + 'glass_n.dds', 'cork': (T4 + 'cork_d.dds', T4 + 'cork_n.dds'), 'bone': (T4 + 'bone_d.dds', T4 + 'bone_n.dds'),
        'iron': (T4 + 'iron_d.dds', T4 + 'iron_n.dds'), 'knot': (T4 + 'knot_d.dds', T4 + 'knot_n.dds'), 'brass': (T4 + 'brass_d.dds', T4 + 'brass_n.dds'),
        'stone': (T4 + 'stone_d.dds', T4 + 'stone_n.dds'), 'rime': (T4 + 'rime_d.dds', T4 + 'rime_n.dds'),
        'crystal': (T4 + 'crystal_d.dds', T4 + 'crystal_g.dds', T4 + 'crystal_n.dds'), 'embers': (T4 + 'embers_d.dds', T4 + 'embers_g.dds'),
        'runes': T4 + 'runes_g.dds', 'glints': T4 + 'glints.dds', 'arcs': T4 + 'arcs_g.dds', 'wind': T4 + 'wind_g.dds',
        'void': (T4 + 'void_d.dds', T4 + 'void_g.dds'), 'cloud': T4 + 'cloud_d.dds', 'cloth': (T4 + 'cloth_d.dds', T4 + 'cloth_n.dds'), 'liquid': (T4 + 'liquid_d.dds', T4 + 'liquid_g.dds')}
TEX4.update({'glass_' + k: T4 + f'glass_{k}_d.dds' for k in ('dragonfire', 'storm', 'draugr', 'aetherium', 'gravewell', 'thuum')})
KEYS = ['dragonfire', 'storm', 'draugr', 'aetherium', 'gravewell', 'thuum']

# the element colour (its glow), the wisp flipbook (tools/alchfx.py: CurseOfAlduin\\fx\\alch_<x>.dds, 16x8), the wisp tint
EL = {'dragonfire': ((1.0, 0.45, 0.08), 'fire', '1,0.8,0.55'),
      'storm':      ((0.55, 0.65, 1.0), 'shock', '0.7,0.75,1'),
      'draugr':     ((0.45, 0.78, 1.0), 'frost', '0.75,0.9,1'),
      'aetherium':  ((0.65, 0.9, 1.0), 'sun', '0.85,0.95,1'),
      'gravewell':  ((0.55, 0.2, 1.0), 'void', '0.7,0.45,1'),
      'thuum':      ((0.7, 0.85, 1.0), 'wind', '0.85,0.92,1')}


# (Noah, Dec 9: "Stronger difference" - his pick "Both") each tier's glow hotter and brighter: Tier I, Tier II, Legendary
# (round 3: "Keep each colour" - Legendary as bright, but still its own colour, never white)
TIERCOL = {'dragonfire': ((1.0, 0.42, 0.06), (1.0, 0.5, 0.1), (1.0, 0.58, 0.14)),
           'storm':      ((0.4, 0.5, 1.0), (0.42, 0.52, 1.0), (0.45, 0.55, 1.0)),
           'draugr':     ((0.3, 0.7, 1.0), (0.32, 0.74, 1.0), (0.35, 0.78, 1.0)),
           'aetherium':  ((0.4, 0.8, 1.0), (0.42, 0.84, 1.0), (0.45, 0.88, 1.0)),
           'gravewell':  ((0.55, 0.15, 1.0), (0.6, 0.2, 1.0), (0.66, 0.25, 1.0)),
           'thuum':      ((0.5, 0.72, 1.0), (0.52, 0.76, 1.0), (0.55, 0.8, 1.0))}


_VT = {}


def vt(rel):
    """a texture the game has (its own path) or one of ours, as an array for the turntable"""
    for p in (VAN / ('textures/' + rel.lower().replace('\\', '/')), OUT / 'Textures' / rel.replace('\\', '/')):
        if p.exists():
            if p not in _VT:
                im = Image.open(p).convert('RGBA')
                if im.size[0] > 1024: im = im.resize((1024, max(1, im.size[1] * 1024 // im.size[0])), Image.LANCZOS)   # (the turntable's copy)
                _VT[p] = np.asarray(im, np.float32) / 255
            return _VT[p]
    print('  (turntable: no', rel, '- a plain stand-in)')
    return np.full((64, 64, 4), 0.6, np.float32)


def load(path):
    """the vessel's shapes in our frame: Y up (Skyrim's Z), X across, Z toward you"""
    out = []
    for s in shapes(VAN / 'meshes' / path):
        V = s['V'][:, [0, 2, 1]] * [1, 1, -1]; N = s['N'][:, [0, 2, 1]] * [1, 1, -1]
        out.append(dict(name=s['name'], V=V, N=N, UV=s['UV'].copy(), F=s['F'].copy(), tex=(s.get('tex') or [''])[0]))
    return out


def sub(s, keep):
    F = s['F'][keep]; ids = np.unique(F); re = -np.ones(len(s['V']), int); re[ids] = np.arange(len(ids))
    return dict(s, V=s['V'][ids], N=s['N'][ids], UV=s['UV'][ids], F=re[F])


def slab(s, y0, y1):
    """the shape's triangles clipped to a height slab (Sutherland-Hodgman against its two planes): a band of its own surface"""
    V, N, UV, F = s['V'], s['N'], s['UV'], s['F']
    oV, oN, oU, oF = [], [], [], []
    def clip(poly, keep):
        out = []
        for i in range(len(poly)):
            a, b = poly[i], poly[(i + 1) % len(poly)]
            ia, ib = keep(a[0]), keep(b[0])
            if ia: out.append(a)
            if ia != ib:
                ya, yb = a[0][1], b[0][1]
                t = ((y0 if (ya < y0) != (yb < y0) else y1) - ya) / (yb - ya)
                out.append(tuple(x + (y - x) * t for x, y in zip(a, b)))
        return out
    for f in F:
        poly = [(V[i], N[i], UV[i]) for i in f]
        poly = clip(poly, lambda p: p[1] >= y0)
        if len(poly) >= 3: poly = clip(poly, lambda p: p[1] <= y1)
        if len(poly) < 3: continue
        b0 = len(oV)
        for P, Nn, U in poly: oV.append(P); oN.append(Nn); oU.append(U)
        for k in range(1, len(poly) - 1): oF.append((b0, b0 + k, b0 + k + 1))
    return dict(s, V=np.array(oV), N=unit(np.array(oN)), UV=np.array(oU), F=np.array(oF))


def components(s):
    """each joined piece of a shape (vertices welded by position)"""
    key = {}; ids = np.array([key.setdefault(tuple(np.round(v, 2)), len(key)) for v in s['V']])
    par = list(range(len(key)))
    def find(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    for f in ids[s['F']]:
        a = find(f[0]); par[find(f[1])] = a; par[find(f[2])] = a
    return np.array([find(a) for a in ids[s['F'][:, 0]]])


def off_axis(s, k=0.45):
    """(a potion's paper tag and its string, hanging off it) the pieces whose middle lies well off the bottle's axis, dropped"""
    lab = components(s); keep = np.ones(len(s['F']), bool)
    R = np.linalg.norm(s['V'][:, [0, 2]], axis=1).max()
    for l in np.unique(lab):
        c = s['V'][s['F'][lab == l]].reshape(-1, 3).mean(0)
        if np.linalg.norm(c[[0, 2]]) > k * R: keep[lab == l] = False
    return sub(s, keep)


def potion_parts(s):
    """a potion's one shape split by where its triangles sit on Skyrim's potion sheet (GenericPotion01): the glass, the cork, the
    wraps (its cloth bands and string)"""
    c = s['UV'][s['F']].mean(1)
    cork = (c[:, 1] > 0.80) & (c[:, 0] > 0.34) & (c[:, 0] < 0.70)
    glass = (c[:, 0] < 0.70) & ~cork
    return sub(s, glass), sub(s, cork), sub(s, ~glass & ~cork)


def cyl_uv(V, ku=1.0, kv=1.0):
    th = np.arctan2(V[:, 2], V[:, 0]) / (2 * np.pi) + 0.5
    return np.stack([th * ku, -V[:, 1] * kv], 1)


def wrapuv(s, tile, band=False):
    """(Noah, Dec 9: "viewable from any angle without it looking distorted") even-scaled wrap-round UVs: the texture laid round the
    shape a whole number of times, as many texels round as up (no stretching), every triangle its own corners so the seam where it
    comes round again never smears. band: its height spans the texture once (a band's own pattern, e.g. the knot-work)"""
    V, N, F = s['V'], s['N'], s['F']
    P = V[F].reshape(-1, 3); Nn = N[F].reshape(-1, 3)
    th = np.arctan2(P[:, 2], P[:, 0]) / (2 * np.pi) + 0.5
    r = np.linalg.norm(P[:, [0, 2]], axis=1).mean()
    if band:
        h = max(1e-6, np.ptp(P[:, 1])); ku = max(1, round(2 * np.pi * r / h)); u = th * ku; v = (P[:, 1].max() - P[:, 1]) / h
    else:
        ku = max(1, round(2 * np.pi * max(r, 0.5) / tile)); u = th * ku; v = -P[:, 1] / tile * (ku * tile / (2 * np.pi * max(r, 0.5)))
    u = u.reshape(-1, 3)
    wrap = u.max(1) - u.min(1) > ku * 0.5                 # (a triangle across the seam: its low corners carried round by one turn)
    u[wrap] = np.where(u[wrap] < ku * 0.5, u[wrap] + ku, u[wrap])
    return dict(V=P, N=Nn, UV=np.stack([u.reshape(-1), v], 1), F=np.arange(len(P)).reshape(-1, 3))


def shrink(s, k, below):
    """the glass again, pulled in toward its axis (the liquid inside), kept below a height"""
    V = s['V'].copy(); V[:, [0, 2]] *= k
    keep = V[s['F']].mean(1)[:, 1] < below
    t = sub(dict(s, V=V), keep)
    return t


# ------------------------------------------------------------------ our textures (made here; nothing of the game's in them)
def dds(arr, name, alpha):
    return fl.dds(arr, name, alpha)


def tinted_glass(name, tint, alpha0, dark=False):
    """clear glass in a tint: its body nearly clear (darker glass more opaque), streaks, seed bubbles"""
    H = W = 512
    u, v = fl.grid(H, W)
    streak = tileable(H, W, 1.4, 31, aniso=(1.0, 0.08)); fine = tileable(H, W, 0.7, 33)
    a = alpha0 + 0.06 * (streak - 0.5)
    col = np.ones((H, W, 3)) * np.array(tint) * 255 * (0.9 + 0.15 * fine[..., None])
    im = Image.new('L', (W, H), 0); d = ImageDraw.Draw(im); r = np.random.default_rng(7 + len(name))
    for _ in range(40):
        x, y, rr = r.uniform(0, W), r.uniform(0, H), r.uniform(1.5, 4.0)
        d.ellipse([x - rr, y - rr, x + rr, y + rr], outline=255)
    bub = np.asarray(im, np.float32) / 255
    a = np.clip(a + 0.3 * bub, 0, 1); col = col + (12 if dark else 30) * bub[..., None]
    D = dds(np.dstack([col, a * 255]), f'{name}_d.dds', True)
    N = dds(np.dstack([height_to_normal(streak * 0.5 + fine * 0.1, 3.0), np.full((H, W), 255)]), f'{name}_n.dds', True)
    return D, N


def frost_rime():
    """rime: white frost feathering over the urn, thickest in the hollows, with ice glints; alpha where it lies"""
    H = W = 1024
    n1 = tileable(H, W, 1.1, 91); n2 = tileable(H, W, 0.55, 92); n3 = tileable(H, W, 1.6, 93, aniso=(1.0, 0.4))
    feather = np.clip((n2 - 0.45) * 3.0, 0, 1)
    cover = np.clip((n1 - 0.35) * 2.2, 0, 1) * (0.55 + 0.45 * feather)
    col = np.dstack([np.full((H, W), 215), np.full((H, W), 232), np.full((H, W), 248)]) * (0.85 + 0.2 * n3[..., None])
    D = dds(np.dstack([col, cover * 235]), 'rime_d.dds', True)
    N = dds(np.dstack([height_to_normal(feather * 0.8 + n3 * 0.3, 4.0), 120 + 120 * feather]), 'rime_n.dds', True)
    return D, N


def void_swirl():
    """the Gravewell's void: a dark spiral drawing inward (alpha: its dark arms), the violet light along their edges (its glow)"""
    H = W = 512
    u, v = fl.grid(H, W)
    x, y = u - 0.5, v - 0.5; r = np.hypot(x, y) * 2; th = np.arctan2(y, x)
    n = tileable(H, W, 1.2, 81)
    arm = 0.5 + 0.5 * np.sin(3 * th + 7.0 * np.log(r + 0.05) + n * 3)
    dark = np.clip(arm * 1.4 - 0.2, 0, 1) * np.clip(1.15 - r, 0, 1)
    edge = np.exp(-((arm - 0.5) / 0.09) ** 2) * np.clip(1.05 - r, 0, 1) * np.clip(r * 3, 0, 1)
    D = dds(np.dstack([np.full((H, W, 3), 6), np.clip(dark + np.clip(0.35 - r, 0, 1) * 2, 0, 1) * 255]), 'void_swirl_d.dds', True)
    G = dds(np.dstack([np.full((H, W), 255), np.full((H, W), 255), np.full((H, W), 255), edge * 255]), 'void_edge.dds', True)
    return D, G


def storm_cloud():
    """the Stormcaller's cloud: billowing grey, darker underneath, its top caught in light (alpha its body)"""
    H = W = 512
    u, v = fl.grid(H, W)
    x, y = u - 0.5, v - 0.5; r = np.hypot(x, y * 1.3) * 2
    n = tileable(H, W, 1.0, 71); m = tileable(H, W, 0.6, 72)
    body = np.clip((1.0 - r) * 1.6 + (n - 0.5) * 1.2, 0, 1) ** 1.2
    lum = 0.38 + 0.4 * m * (1 - v) + 0.1 * n
    col = np.dstack([lum * 205, lum * 210, lum * 225])
    return dds(np.dstack([col, body * 230]), 'storm_cloud_d.dds', True)


def aether_crystal():
    """the crystal's facets: pale blue-white with gold veins (its glow the same, brighter)"""
    H = W = 512
    n = tileable(H, W, 1.3, 61); m = tileable(H, W, 0.7, 62)
    vein = np.exp(-((np.abs(np.sin(n * 10 * np.pi))) / 0.07) ** 2)
    base = np.dstack([70 + 50 * m, 120 + 50 * m, 175 + 50 * m])          # (deep Aetherium blue in its body; its light from within)
    col = base * (1 - vein[..., None]) + np.array([235, 180, 90]) * vein[..., None]
    D = dds(col, 'aether_crystal_d.dds', False)
    G = dds(col * (0.35 + 0.3 * m[..., None]), 'aether_crystal_g.dds', False)
    N = dds(np.dstack([height_to_normal(m * 0.4, 2.0), np.full((H, W), 230)]), 'aether_crystal_n.dds', True)
    return D, G, N


def soft_glow():
    H = W = 256
    u, v = fl.grid(H, W)
    n = tileable(H, W, 1.1, 41)
    a = 0.55 + 0.45 * n
    return dds(np.dstack([np.full((H, W, 3), 255), a * 255]), 'soft_glow.dds', True)


# ------------------------------------------------------------------ the vessels
class Build:
    def __init__(self, key):
        self.key = key
        self.lit = []        # (group, mat, V, N, UV, F)
        self.mats = {}       # mat -> modelconv mat line; and for the turntable: (diffuse rel, normal rel, glow rel, emit, emitmult, alpha)
        self.look = {}
        self.fx = []         # dict(name, tier, tex, color, scale, blend, V, UV, F, billboard, at, hs, flip, extra)
        self.neck = (0, 10, 0)

    def mat(self, m, diffuse, normal='', glow='', emit=(1, 1, 1), emitmult=0.0, spec=0.6, gloss=40, alpha='0', double=0):
        line = f'diffuse={diffuse}' + (f' normal={normal}' if normal else '') + (f' glow={glow} emit={",".join(f"{c:.2f}" for c in emit)} emitmult={emitmult}' if glow else '')
        line += f' spec={spec} gloss={gloss} alpha={alpha} doublesided={double}'
        self.mats[m] = line
        self.look[m] = (diffuse, glow, emit, emitmult, alpha != '0')

    def add(self, group, m, s, uv=None):
        self.lit.append((group, m, s['V'], s['N'], s['UV'] if uv is None else uv, s['F']))

    def fxmesh(self, name, tier, tex, color, scale, V, UV, F, blend='add', extra='', N=None):
        self.fx.append(dict(name=name, tier=tier, tex=tex, color=color, scale=scale, blend=blend, V=np.asarray(V), UV=np.asarray(UV), F=np.asarray(F), bb=False, extra=extra,
                            N=None if N is None else np.asarray(N)))

    def card(self, name, tier, tex, color, scale, at, hs, flip=None, extra=''):
        self.fx.append(dict(name=name, tier=tier, tex=tex, color=color, scale=scale, blend='add', at=at, hs=hs, bb=True, flip=flip, extra=extra))

    def fit(self, height):
        """scaled to its height, its middle at the origin (it tumbles about its middle; the palm cups its belly)"""
        A = np.vstack([g[2] for g in self.lit])
        lo, hi = A.min(0), A.max(0); k = height / (hi[1] - lo[1]); c = (lo + hi) / 2
        self.lit = [(g, m, (V - c) * k, N, UV, F) for g, m, V, N, UV, F in self.lit]
        for f in self.fx:
            if f['bb']: f['at'] = tuple((np.asarray(f['at']) - c) * k); f['hs'] *= k
            else: f['V'] = (f['V'] - c) * k
        self.neck = tuple((np.asarray(self.neck) - c) * k)
        self.k = k
        return k

    # the tier layers every flask shares (their own colours and wisps)
    def tiers(self, shell, tex, top, scroll=True, glass=None, gain=1.0):
        """(Noah, Dec 9: "A new layer each tier", then "Stronger difference" - "Both": bigger layers each step and a hotter, brighter
        colour each tier; then "no blurry lights": every layer a sharp pattern or fine particles) o<N>_ shapes show at that tier only
        (its colour), t<N>_ from that tier on:
          Tier I    o1_glow   the inside lit (its own sharp pattern: embers' cracks, arcs, frost needles, crystal veins, script)
          Tier II   o2_glow   brighter and hotter;  o2_rim  glints and caustic threads over the glass;  t2_wisp*  strong wisps off the neck
          Legendary o3_glow   brightest, breathing;  o3_rim  the glass alight;  t3_aura*  the element round the whole bottle;  t3_spark*  sparks"""
        col, wisp, tint = EL[self.key]
        cols = [','.join(f'{x:.2f}' for x in c) for c in TIERCOL[self.key]]
        if shell is not None:
            V, N, UV, F = shell['V'], shell['N'], shell['UV'], shell['F']
            sc_ = ' vscroll=9' if scroll else ''
            self.fxmesh('o1_glow', -1, tex, cols[0] + ',1', 1.6 * gain, V + N * 0.08, UV, F, extra=sc_)
            self.fxmesh('o2_glow', -2, tex, cols[1] + ',1', 2.0 * gain, V + N * 0.08, UV, F, extra=sc_)
            self.fxmesh('o3_glow', -3, tex, cols[2] + ',1', 1.6 * gain, V + N * 0.08, UV, F, extra=' pulse=1.4,0.8,1.6' + sc_)
        if glass is not None:   # (the glass catching the light from inside: fine glints and caustic threads, brightest at its edges)
            lo, hi = glass['V'][:, 1].min(), glass['V'][:, 1].max()
            g = wrapuv(dict(glass, V=glass['V'] + glass['N'] * 0.05), (hi - lo) * 0.5)
            self.fxmesh('o2_rim', -2, TEX4['glints'], cols[1] + ',1', 1.2, g['V'], g['UV'], g['F'], extra=' rim=1 vscroll=20', N=g['N'])
            self.fxmesh('o3_rim', -3, TEX4['glints'], cols[2] + ',1', 1.6, g['V'], g['UV'], g['F'], extra=' rim=1 vscroll=14 pulse=1.4,0.7,1.5', N=g['N'])
        fx = f'CurseOfAlduin\\fx\\alch_{wisp}.dds'
        # Tier II on: strong wisps of the element rising off the neck
        self.card('t2_wispA', 2, fx, tint, 1.8, top, 5.0, flip='16x8 fps=60 phase=0.00')
        self.card('t2_wispB', 2, fx, tint, 1.4, (top[0], top[1] + 2.0, top[2]), 6.0, flip='16x8 fps=60 phase=0.70')
        A = np.vstack([g[2] for g in self.lit]); lo, hi = A.min(0), A.max(0); cy = (lo[1] + hi[1]) / 2; hh = (hi[1] - lo[1]) / 2
        rad = max(hi[0] - lo[0], hi[2] - lo[2]) / 2
        # Legendary: the element wrapped round the whole bottle, and many fine sparks (Skyrim's own glints)
        for i, (dy, ph) in enumerate(((-0.3, 0.2), (0.25, 0.9), (0.0, 1.6))):
            self.card(f't3_aura{i}', 3, fx, tint, 1.3, (0, cy + hh * dy, 0), rad * 1.6, flip=f'16x8 fps=50 phase={ph:.2f}')
        r = np.random.default_rng(len(self.key))
        for i in range(10):
            a = r.uniform(0, 2 * np.pi); y = r.uniform(-0.8, 0.8)
            at = (math.cos(a) * rad * r.uniform(1.0, 1.5), cy + hh * y, math.sin(a) * rad * r.uniform(1.0, 1.5))
            self.card(f't3_spark{i}', 3, 'Effects\\fxglowysparksmoving.dds', tint, 2.4, at, rad * 0.2, flip=f'4x4 fps={int(r.integers(10, 18))} phase={r.uniform(0, 1):.2f}')


def potion(b, path, glass_tint, glass_alpha, wrap_tex, wrap_ku, liquid, fill, dark=False, tag_off=False):
    s = load(path)[0]
    glass, cork, wraps = potion_parts(s)
    glass, cork = off_axis(glass), off_axis(cork, 0.3)
    if tag_off:   # (its paper tag: wrap triangles standing well out from the glass at their height)
        gy, gr = glass['V'][:, 1], np.linalg.norm(glass['V'][:, [0, 2]], axis=1)
        cen = wraps['V'][wraps['F']].mean(1)
        ok = np.array([np.linalg.norm(c[[0, 2]]) < gr[np.abs(gy - c[1]) < 2.0].max(initial=99) * 1.18 + 0.3 for c in cen])
        wraps = sub(wraps, ok)
    T = TEX4
    b.mat('glass', T['glass_' + b.key], T['glass_n'], spec=2.4, gloss=200, alpha='blend')
    lo, hi = glass['V'][:, 1].min(), glass['V'][:, 1].max()
    b.add('glass', 'glass', wrapuv(glass, hi - lo))
    b.mat('cork', *T['cork'], spec=0.2, gloss=12)
    b.add('cork', 'cork', wrapuv(cork, 2.0))
    wk = wrap_tex or 'iron'
    b.mat('wrap', *T[wk], spec=1.4 if wk in ('brass', 'iron') else 0.6, gloss=70 if wk in ('brass', 'iron') else 30)
    b.add('wrap', 'wrap', wrapuv(wraps, 3.0, band=(wk == 'knot')))
    b.neck = (0, hi + 1.5, 0)
    liq = None
    if liquid:
        liq = wrapuv(shrink(glass, 0.86, lo + (hi - lo) * fill), 6.0)
        b.mat('liquid', T['embers'][0], T['glass_n'], T['embers'][1], (1, 1, 1), 0.0, spec=1.0, gloss=80)
        b.add('liquid', 'liquid', liq)
    return glass, liq


def build(key):
    b = Build(key)
    col = EL[key][0]
    T = TEX4
    if key == 'dragonfire':
        glass, liq = potion(b, 'clutter/potions/potionstaminaextra.nif', None, 0, 'bone', 1.0, True, 0.82)
        # (his theme: "dragon-bone-banded glass") two bands of dragon bone round the belly
        Gv = glass['V']; lo, hi = Gv[:, 1].min(), Gv[:, 1].max()
        for i, f in enumerate((0.14, 0.42)):
            # (a band is the glass's own surface in a height slice, lifted off it: it follows the bottle's square shoulders exactly)
            y = lo + (hi - lo) * f
            band = slab(glass, y - 1.3, y + 1.3)
            b.add(f'band{i}', 'wrap', wrapuv(dict(band, V=band['V'] + band['N'] * 0.45), 3.0))
        b.tiers(liq, T['embers'][1], b.neck, glass=glass)
        H = 26.0
    elif key == 'storm':
        glass, _ = potion(b, 'clutter/potions/potionfortifymagirateextreme.nif', None, 0, 'iron', 0.5, False, 0, tag_off=True)
        lo, hi = glass['V'][:, 1].min(), glass['V'][:, 1].max(); bel = lo + (hi - lo) * 0.3
        rad = np.linalg.norm(glass['V'][np.abs(glass['V'][:, 1] - bel) < 1.0][:, [0, 2]], axis=1).max(initial=3.0)
        for i, (dx, dy, dz, s_) in enumerate(((0, 1.0, 0, 0.6), (-0.45, 0.6, 0.2, 0.5), (0.45, 0.7, -0.2, 0.5), (0.15, 1.5, 0.3, 0.45), (-0.2, 1.4, -0.3, 0.45))):
            # (a bank of storm cloud high in the belly, lit on top, dark beneath - its lobes sharp-edged, never a soft blob)
            b.card(f'cloud{i}', 0, T['cloud'], '1,1,1', 1.0, (dx * rad, bel + (dy - 0.9) * rad * 0.5, dz * rad), rad * s_, extra=' blend=alpha')
        # its lightning: the shock's own crackle flickering under the cloud
        b.card('bolt0', 0, 'CurseOfAlduin\\fx\\alch_shock.dds', '0.75,0.8,1', 2.0, (0, bel - 0.1 * rad, 0), rad * 0.7, flip='16x8 fps=60 phase=0.3')
        V = glass['V'].copy(); V[:, [0, 2]] *= 0.8
        inner = sub(dict(glass, V=V), V[glass['F']].mean(1)[:, 1] < lo + (hi - lo) * 0.6)
        b.tiers(wrapuv(inner, 5.0), T['arcs'], b.neck, glass=glass)
        H = 27.0
    elif key == 'draugr':
        # (Noah, Dec 9: "they should all be flask bottles" - "Draugr: frosted glass": frost-crusted glass, blue tomb mist inside, a
        # Nordic knot-work band)
        glass, _ = potion(b, 'clutter/potions/potioninvisibiltyextra.nif', None, 0, 'knot', 1.0, False, 0)
        lo, hi = glass['V'][:, 1].min(), glass['V'][:, 1].max()
        b.mat('rime', *T['rime'], spec=2.0, gloss=150, alpha='blend')
        b.add('rime', 'rime', wrapuv(dict(glass, V=glass['V'] + glass['N'] * 0.12), (hi - lo) * 0.5))
        # the tomb mist inside: pale-blue streams turning slowly through the belly
        inner = dict(glass, V=glass['V'] * [0.84, 1, 0.84])
        inner = wrapuv(sub(inner, inner['V'][inner['F']].mean(1)[:, 1] < lo + (hi - lo) * 0.7), 5.0)
        b.fxmesh('mist', 0, T['wind'], '0.55,0.78,1,1', 0.6, inner['V'], inner['UV'], inner['F'], extra=' vscroll=12')
        rg = wrapuv(dict(glass, V=glass['V'] * [0.9, 1, 0.9]), (hi - lo) * 0.5)
        b.tiers(rg, T['rime'][0], b.neck, glass=glass)
        H = 24.0
    elif key == 'aetherium':
        # ("Aetherium: Dwemer-fitted": glass with a Dwemer brass neck, base and straps, a glowing Aetherium crystal floating inside)
        glass, _ = potion(b, 'clutter/potions/potionmagickalesser.nif', None, 0, 'brass', 0.6, False, 0)
        b.mat('brass', *T['brass'], spec=1.6, gloss=90)
        Gv = glass['V']; lo, hi = Gv[:, 1].min(), Gv[:, 1].max()
        for nm, y0, y1 in (('foot', lo - 0.1, lo + (hi - lo) * 0.12), ('collar', lo + (hi - lo) * 0.55, lo + (hi - lo) * 0.66)):
            band = slab(glass, y0, y1)
            b.add(nm, 'brass', wrapuv(dict(band, V=band['V'] + band['N'] * 0.35), 3.0))
        gr = np.linalg.norm(Gv[:, [0, 2]], axis=1)
        ys = np.linspace(lo + (hi - lo) * 0.1, lo + (hi - lo) * 0.58, 16)
        prof = np.array([gr[np.abs(Gv[:, 1] - y) < (hi - lo) * 0.05].max(initial=3.0) for y in ys])
        for i in range(3):
            a = i * 2 * np.pi / 3 + 0.5
            C = np.stack([(prof + 0.35) * math.cos(a), ys, (prof + 0.35) * math.sin(a)], 1)
            V, N, UV, F = fl.tube(C, 0.42, 10)
            L = np.ptp(ys); b.add(f'strap{i}', 'brass', dict(V=V, N=N, UV=UV * [0.25, L / 3.0], F=np.asarray(F)))
        g = load('clutter/soulgem/soulgemblack01.nif')[0]
        bel = lo + (hi - lo) * 0.3; rb = np.linalg.norm(Gv[np.abs(Gv[:, 1] - bel) < (hi - lo) * 0.15][:, [0, 2]], axis=1).max(initial=3.0)
        gk = (hi - lo) * 0.36 / np.ptp(g['V'][:, 1])
        cV = (g['V'] - g['V'].mean(0)) * gk * [1.4, 1, 1.4]
        cV *= min(1.0, rb * 0.62 / max(1e-6, np.abs(cV[:, [0, 2]]).max()))
        cr = wrapuv(dict(g, V=cV + [0, bel, 0]), 4.0)
        b.mat('crystal', T['crystal'][0], T['crystal'][2], T['crystal'][1], col, 0.6, spec=2.5, gloss=200)
        b.add('crystal', 'crystal', cr)
        b.tiers(cr, T['crystal'][1], b.neck, glass=glass)
        H = 25.0
    elif key == 'gravewell':
        glass, _ = potion(b, 'clutter/potions/potionfortifyskill01.nif', None, 0, 'iron', 1.0, False, 0)
        lo, hi = glass['V'][:, 1].min(), glass['V'][:, 1].max(); bel = lo + (hi - lo) * 0.32
        rad = np.linalg.norm(glass['V'][np.abs(glass['V'][:, 1] - bel) < 1.0][:, [0, 2]], axis=1).max(initial=3.0)
        b.card('voidA', 0, T['void'][0], '1,1,1', 1.0, (0, bel, 0), rad * 0.9, extra=' blend=alpha')
        b.card('voidB', 0, T['void'][1], '1,1,1', 1.6, (0, bel, 0), rad * 0.92)
        b.tiers(wrapuv(dict(glass, V=glass['V'] * [0.96, 1, 0.96]), 5.0), T['arcs'], b.neck, glass=glass)
        H = 23.0
    elif key == 'thuum':
        # ("Thu'um: rune-etched": smoky grey glass etched with glowing dragon-script, pale shout-wind swirling inside)
        glass, _ = potion(b, 'clutter/potions/potionfortifycarryextreme.nif', None, 0, 'stone', 1.0, False, 0)
        lo, hi = glass['V'][:, 1].min(), glass['V'][:, 1].max()
        et = wrapuv(dict(glass, V=glass['V'] + glass['N'] * 0.06), (hi - lo) * 0.9)
        # the etching: dragon-script cut into the glass, pale where the light catches it
        b.fxmesh('etch', 0, T['runes'], '0.75,0.8,0.86,1', 0.18, et['V'], et['UV'], et['F'])
        inner = dict(glass, V=glass['V'] * [0.82, 1, 0.82])
        inner = wrapuv(sub(inner, inner['V'][inner['F']].mean(1)[:, 1] < lo + (hi - lo) * 0.5), 5.0)
        b.fxmesh('wind', 0, T['wind'], '0.85,0.9,1,1', 0.35, inner['V'], inner['UV'], inner['F'], extra=' vscroll=5')
        # its tiers: the script itself lit up, hotter each tier
        b.tiers(et, T['runes'], b.neck, scroll=False, glass=glass)
        H = 27.0
    b.fit(H)
    return b


# (Noah, Dec 9, after the custom designs: "Honestly I liked our original flask design more" - his picks "The old round flasks", keeping
# "New 4K textures, New tier layers, Each flask's own colour") the old round flask (tools/flasks.py flask_mesh: the round belly, the long
# neck, the cork, a rag or a coil of wire round the neck) in our 4K materials, each with its own inside and the tier layers
ROUND = {   # key: (the old flask it is cut as - its wrap: cloth or wire, fire's wick -, the wrap's material, the tails' material)
    # (Dec 9, round 3: "make the neck part of the flask all have the metal coil instead of the cloth")
    'dragonfire': ('fire', 'iron', None), 'storm': ('shock', 'iron', None), 'draugr': ('frost', 'iron', None),
    'aetherium': ('frost', 'brass', None), 'gravewell': ('blood', 'iron', None), 'thuum': ('poison', 'iron', None)}


LIQ = {   # each flask's liquid: its body tint (alpha-blended, translucent) and the colour its swirl glows (Base, Tier I, II, Legendary)
    'dragonfire': '0.75,0.22,0.04', 'storm': '0.22,0.28,0.6', 'draugr': '0.35,0.6,0.85',
    'aetherium': '0.3,0.55,0.75', 'gravewell': '0.18,0.04,0.3', 'thuum': '0.5,0.58,0.68'}
NECK = 2.0   # (Noah, Dec 9: "make the flask handle longer ... so players can actually see the bottom of the bottle when it's in hand" - his
             # pick 1.25x: the 7.9 neck drawn out by another 2.0)


def build_round(key):
    """(Dec 9, his picks: the glow "in the actual bottle where the liquid is", the cork lit "Both" - lit, its wisps rising - , "Drop the
    aura", "Liquid in all six", the neck 1.25x) every flask filled with its own swirling liquid, glowing; the glass glowing where the
    liquid lies against it; its inside (cloud, crystal, void, mist) floating in the liquid; the tiers:
      Base       the liquid swirling, softly lit
      Tier I     the liquid bright; the glass round it glowing; the cork lit
      Tier II    brighter and hotter; the element's wisps off the cork
      Legendary  brightest, breathing; a few fine sparks close round the glass"""
    b = Build(key)
    col = EL[key][0]; T = TEX4
    el, wrapm, tailm = ROUND[key]
    M, anc, top = fl.flask_mesh(el)
    y0, y1 = 13.0, 16.0                                        # (the plain neck between: drawn out by NECK)
    def lift(y): return np.where(y <= y0, y, np.where(y >= y1, y + NECK, y0 + (y - y0) * (1 + NECK / (y1 - y0))))
    G = {}
    for g, m, V, N, UV, F in M.groups:
        V = V.copy(); V[:, 1] = lift(V[:, 1]); G.setdefault(g, []).append(dict(V=V, N=N, UV=UV, F=F))
    def cat(parts):
        V = []; N = []; UV = []; F = []; n = 0
        for p in parts: V.append(p['V']); N.append(p['N']); UV.append(p['UV']); F.append(p['F'] + n); n += len(p['V'])
        return dict(V=np.vstack(V), N=np.vstack(N), UV=np.vstack(UV), F=np.vstack(F))
    glass = cat(G['Glass']); liq = cat(G['Liquid'])
    c, R = anc['belly'][1], anc['belly_r']
    fill = liq['V'][:, 1].max()
    b.mat('glass', T['glass_' + key], T['glass_n'], spec=2.4, gloss=200, alpha='blend')
    b.add('glass', 'glass', wrapuv(glass, 2 * np.pi * R / 2))
    cork = wrapuv(cat(G['Cork']), 2.0)
    b.mat('cork', *T['cork'], spec=0.2, gloss=12)
    b.add('cork', 'cork', cork)
    metal = wrapm in ('iron', 'brass')
    b.mat('wrap', *T[wrapm], spec=1.4 if metal else 0.3, gloss=70 if metal else 14)
    if metal:   # (the wire coiled up the drawn-out neck - made here on the long neck, so it stays a round wire, never a stretched band)
        n = 400; s_ = np.linspace(0, 1, n); turns = 8.5; h = 6.9 + NECK
        C = np.stack([1.62 * np.cos(2 * np.pi * turns * s_), 13.0 + h * s_, 1.62 * np.sin(2 * np.pi * turns * s_)], 1)
        V, N, UV, F = fl.tube(C, 0.15, 8, u_len=1.2); b.add('wire0', 'wrap', dict(V=V, N=N, UV=UV * [0.25, 1], F=np.asarray(F)))
        C = [(1.62 + 1.0 * math.sin(math.pi * k / 30) ** 0.8, 17.0 + 2.2 * k / 30, 0.3 * math.sin(2 * math.pi * k / 30)) for k in range(31)]
        V, N, UV, F = fl.tube(C, 0.13, 8, u_len=1.2); b.add('wire1', 'wrap', dict(V=V, N=N, UV=UV * [0.25, 1], F=np.asarray(F)))
    if G.get('Wick'):   # (Dragonfire's wick: the rag's end through the cork, burning)
        b.mat('cloth', *T['cloth'], spec=0.3, gloss=14)
        for i, p in enumerate(G['Wick']): b.add(f'wick{i}', 'cloth', dict(p, UV=p['UV'] * [0.5, 1.0]))
    fz = anc['fizz']; b.neck = (fz[0], fz[1] + NECK, fz[2])
    cols = [','.join(f'{x:.2f}' for x in cc) for cc in TIERCOL[key]]
    # the liquid: its translucent swirling body, and its swirl glowing (a little at Base, more each tier)
    L = wrapuv(liq, 2 * np.pi * R * 0.9 / 2)
    b.fxmesh('liquid', 0, T['liquid'][0], LIQ[key] + ',1', 1.0, L['V'], L['UV'], L['F'], blend='alpha', extra=' vscroll=10', N=L['N'])
    Lg = dict(L, V=L['V'] + L['N'] * 0.03)
    b.fxmesh('liq_glow', 0, T['liquid'][1], cols[0] + ',1', 1.4, Lg['V'], Lg['UV'], Lg['F'], extra=' vscroll=10 single=1', N=Lg['N'])
    for i, (sc, ex) in enumerate(((2.2, ''), (3.0, ''), (3.6, ' pulse=1.4,0.8,1.3'))):
        b.fxmesh(f'o{i + 1}_glow', -(i + 1), T['liquid'][1], cols[i] + ',1', sc, Lg['V'], Lg['UV'], Lg['F'], extra=' vscroll=10 single=1' + ex, N=Lg['N'])
    # the glass glowing where the liquid lies against it (its light through the glass, strongest at the bottle's outline)
    gb = sub(glass, glass['V'][glass['F']].mean(1)[:, 1] < fill + 0.3)
    gb = wrapuv(dict(gb, V=gb['V'] + gb['N'] * 0.04), 2 * np.pi * R / 2)
    b.fxmesh('glassglow', 0, T['liquid'][1], cols[0] + ',1', 1.0, gb['V'], gb['UV'], gb['F'], extra=' rim=1 vscroll=6', N=gb['N'])
    for i, (sc, ex) in enumerate(((2.0, ''), (2.7, ''), (3.3, ' pulse=1.4,0.8,1.3'))):
        b.fxmesh(f'o{i + 1}_rim', -(i + 1), T['liquid'][1], cols[i] + ',1', sc, gb['V'], gb['UV'], gb['F'], extra=' rim=1 vscroll=6' + ex, N=gb['N'])
    # the cork lit in the element from Tier I (his "Both": lit, and its wisps rising off it from Tier II)
    ck = dict(cork, V=cork['V'] + cork['N'] * 0.03)
    for i, sc in enumerate((0.5, 0.9, 1.3)):
        b.fxmesh(f'o{i + 1}_cork', -(i + 1), T['glints'], cols[i] + ',1', sc, ck['V'], ck['UV'], ck['F'], extra=' rim=1', N=ck['N'])
    wisp, tint = EL[key][1], EL[key][2]
    fx = f'CurseOfAlduin\\fx\\alch_{wisp}.dds'
    if key != 'dragonfire':   # (round 3: "The cork elemental effect is doubled make it only 1" - one wisp; Dragonfire's is its burning wick)
        b.card('t2_wisp', 2, fx, tint, 1.8, b.neck, 4.2, flip='16x8 fps=60 phase=0.00')
    # Legendary: a few fine sparks close round the glass (no aura - his pick)
    r = np.random.default_rng(len(key))
    for i in range(5):
        a = r.uniform(0, 2 * np.pi); y = c + R * r.uniform(-0.6, 0.6)
        b.card(f't3_spark{i}', 3, 'Effects\\fxglowysparksmoving.dds', tint, 2.0, (math.cos(a) * R * 1.15, y, math.sin(a) * R * 1.15), R * 0.14,
               flip=f'4x4 fps={int(r.integers(10, 18))} phase={r.uniform(0, 1):.2f}')
    # each flask's own inside, floating in its liquid
    if key == 'dragonfire':
        b.card('flame', 0, 'CurseOfAlduin\\fx\\alch_fire.dds', '1,0.8,0.55', 1.8, (b.neck[0], b.neck[1] + 1.2, b.neck[2]), 2.6, flip='16x8 fps=50 phase=0.1')
    elif key == 'storm':
        for i, (dx, dy, dz, s_) in enumerate(((0, 0.2, 0, 0.5), (-0.4, 0.05, 0.2, 0.38), (0.4, 0.1, -0.2, 0.38), (0.15, 0.32, 0.3, 0.34), (-0.2, 0.3, -0.3, 0.34))):
            b.card(f'cloud{i}', 0, T['cloud'], '1,1,1', 1.0, (dx * R, c + dy * R, dz * R), R * s_, extra=' blend=alpha')
        b.card('bolt0', 0, 'CurseOfAlduin\\fx\\alch_shock.dds', '0.75,0.8,1', 2.0, (0, c - 0.25 * R, 0), R * 0.55, flip='16x8 fps=60 phase=0.3')
    elif key == 'draugr':
        b.mat('rime', *T['rime'], spec=2.0, gloss=150, alpha='blend')
        b.add('rime', 'rime', wrapuv(dict(glass, V=glass['V'] + glass['N'] * 0.08), 2 * np.pi * R / 2))
        mist = dict(L, V=L['V'] * [0.8, 1, 0.8] + [0, c * 0.2 * 0, 0])
        b.fxmesh('mist', 0, T['wind'], '0.55,0.78,1,1', 0.6, mist['V'], mist['UV'], mist['F'], extra=' vscroll=12')
    elif key == 'aetherium':
        g = load('clutter/soulgem/soulgemblack01.nif')[0]
        cV = (g['V'] - g['V'].mean(0)) * (R * 1.0 / np.ptp(g['V'][:, 1])) * [1.3, 1, 1.3]
        b.mat('crystal', T['crystal'][0], T['crystal'][2], T['crystal'][1], col, 0.8, spec=2.5, gloss=200)
        b.add('crystal', 'crystal', wrapuv(dict(g, V=cV + [0, c - 0.1 * R, 0]), 2.0))
    elif key == 'gravewell':
        b.card('voidA', 0, T['void'][0], '1,1,1', 1.0, (0, c - 0.1 * R, 0), R * 0.7, extra=' blend=alpha')
        b.card('voidB', 0, T['void'][1], '1,1,1', 1.6, (0, c - 0.1 * R, 0), R * 0.72)
    elif key == 'thuum':
        et = wrapuv(dict(glass, V=glass['V'] + glass['N'] * 0.05), 2 * np.pi * R / 3.0)
        b.fxmesh('etch', 0, T['runes'], '0.75,0.8,0.86,1', 0.18, et['V'], et['UV'], et['F'])
        for i, sc in enumerate((0.6, 1.0, 1.4)):
            b.fxmesh(f'o{i + 1}_runes', -(i + 1), T['runes'], cols[i] + ',1', sc, et['V'], et['UV'], et['F'])
        b.fxmesh('wind', 0, T['wind'], '0.85,0.9,1,1', 0.35, L['V'] * [0.8, 1, 0.8], L['UV'], L['F'], extra=' vscroll=5')
    b.fit(26.0 * (27.2 + NECK) / 27.2)
    return b


def shown(ft, tier):
    return ft <= tier if ft >= 0 else -ft == tier


# ------------------------------------------------------------------ writing the models
def write(b, tier, held):
    WORK.mkdir(parents=True, exist_ok=True)
    M = Mesh()
    for g, m, V, N, UV, F in b.lit: M.add(g, m, V, N, UV, F)
    obj = WORK / f'{b.key}.obj'; M.write_obj(obj)
    static = WORK / f'{b.key}_static.nif'
    job = [f'in {obj}', f'out {static}', 'scale 1', 'origin 1', 'offset 0 0 0'] + [f'mat {k} {v}' for k, v in b.mats.items()]
    (WORK / 'm.job').write_text('\n'.join(job) + '\n')
    r = subprocess.run([str(TOOLS / 'modelconv'), str(WORK / 'm.job')], capture_output=True, text=True)
    if r.returncode: print(r.stdout, r.stderr); raise SystemExit('modelconv failed')
    spun = WORK / f'{b.key}_spun.nif'
    r = subprocess.run([tool('spinwrap'), str(static), str(spun), 'FlaskSpin', '1', '0', '0', str(0.0001 if held else SPIN), '24'], capture_output=True, text=True)
    if r.returncode: print(r.stdout, r.stderr); raise SystemExit('spinwrap failed')
    nif = MESHDIR / (f'flask_{b.key}_held.nif' if held else f'flask_{b.key}_t{tier}.nif')
    MESHDIR.mkdir(parents=True, exist_ok=True)
    L = [f'base {spun}', f'out {nif}']
    for f in b.fx:
        if not held and not shown(f['tier'], tier): continue
        head = f'shape {f["name"]} tex={f["tex"]} color={f["color"]}{"" if f["color"].count(",") == 3 else ",1"} scale={f["scale"]} blend={f["blend"]} parent=FlaskSpin'
        extra = f['extra']
        if 'blend=alpha' in extra: head = head.replace('blend=add', 'blend=alpha'); extra = extra.replace(' blend=alpha', '')
        extra = extra.replace(' spin=0.25', '')
        if f['bb']:
            at = f['at']; hs = f['hs']
            head += f' billboard=2 at={at[0]:.2f},{at[1]:.2f},{at[2]:.2f}'
            if f.get('flip'): head += ' flip=' + f['flip']
            L.append(head + extra)
            cu, cv = (1, 1)
            if f.get('flip'):
                c_, r_ = map(int, f['flip'].split()[0].split('x')); cu, cv = 1 / c_, 1 / r_
            for X, Y, uu, vv in ((-hs, hs, 0, 0), (hs, hs, cu, 0), (hs, -hs, cu, cv), (-hs, -hs, 0, cv)):
                L.append(f'v {X:.2f} {Y:.2f} 0 {uu:.4f} {vv:.4f} 1 1 1 1')
            L += ['t 0 1 2', 't 0 2 3']
        else:
            L.append(head + (' single=1 falloff=0' + extra.replace(' single=1', '') if ' single=1' in extra else ' single=0 falloff=0' + extra))
            for i, ((x, y, z), (u, v)) in enumerate(zip(f['V'], f['UV'])):
                L.append(f'v {x:.3f} {y:.3f} {z:.3f} {u:.4f} {v:.4f} 1 1 1 0.85')
                if f.get('N') is not None: n_ = f['N'][i]; L.append(f'n {n_[0]:.4f} {n_[1]:.4f} {n_[2]:.4f}')
            L += [f't {a} {b_} {c}' for a, b_, c in f['F']]
    (WORK / 'fx.job').write_text('\n'.join(L) + '\n')
    r = subprocess.run([str(TOOLS / 'fxwrite'), str(WORK / 'fx.job')], capture_output=True, text=True)
    if r.returncode or 'no node' in r.stderr: print(r.stdout, r.stderr); raise SystemExit('fxwrite failed')
    subprocess.run([fl.rootname_exe(), str(nif), 'AlchemistFlask'], check=True)
    subprocess.run([str(TOOLS / 'glassz'), str(nif)], check=True, capture_output=True)
    if held: subprocess.run([str(TOOLS / 'addprn'), str(nif), str(nif), 'WeaponDagger'], check=True)
    return nif


# ------------------------------------------------------------------ the turntable (his approval: "Both" - turntables first)
def render(b, tier, yaw, size=520, pitch=0.18, t=0.0):
    c, s = math.cos(yaw), math.sin(yaw); R = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    cp, sp = math.cos(pitch), math.sin(pitch); R = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]]) @ R
    span = 34.0; k = size / span
    img = np.zeros((size, size, 3), np.float32) + np.array([0.12, 0.12, 0.135]); zb = np.full((size, size), -1e9, np.float32)
    Ld = unit(np.array([0.35, 0.55, 0.75])); Hv = unit(Ld + [0, 0, 1])
    trans = []
    def raster(V, N, UV, F, fn, keep=False):
        P = V @ R.T; X = P[:, 0] * k + size / 2; Y = size / 2 - P[:, 1] * k; Z = P[:, 2]
        Nn = None if N is None else N @ R.T
        for a, bb, cc in F:
            xs = X[[a, bb, cc]]; ys = Y[[a, bb, cc]]
            xa, xb = int(max(0, np.floor(xs.min()))), int(min(size - 1, np.ceil(xs.max())))
            ya, yb = int(max(0, np.floor(ys.min()))), int(min(size - 1, np.ceil(ys.max())))
            if xb < xa or yb < ya: continue
            d = (ys[1] - ys[2]) * (xs[0] - xs[2]) + (xs[2] - xs[1]) * (ys[0] - ys[2])
            if abs(d) < 1e-9: continue
            gx, gy = np.meshgrid(np.arange(xa, xb + 1) + 0.5, np.arange(ya, yb + 1) + 0.5)
            w0 = ((ys[1] - ys[2]) * (gx - xs[2]) + (xs[2] - xs[1]) * (gy - ys[2])) / d
            w1 = ((ys[2] - ys[0]) * (gx - xs[2]) + (xs[0] - xs[2]) * (gy - ys[2])) / d
            w2 = 1 - w0 - w1
            m = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
            if not m.any(): continue
            z = w0 * Z[a] + w1 * Z[bb] + w2 * Z[cc]
            uv = w0[..., None] * UV[a] + w1[..., None] * UV[bb] + w2[..., None] * UV[cc]
            n = None
            if Nn is not None:
                n = w0[..., None] * Nn[a] + w1[..., None] * Nn[bb] + w2[..., None] * Nn[cc]
                n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-6)
                if not keep: n = np.where(n[..., 2:3] < 0, -n, n)
            fn(slice(ya, yb + 1), slice(xa, xb + 1), m, z, uv, n)
    def samp(T, uv):
        th, tw = T.shape[:2]
        return T[(np.mod(uv[..., 1], 1) * th).astype(int) % th, (np.mod(uv[..., 0], 1) * tw).astype(int) % tw]
    for g, mname, V, N, UV, F in b.lit:
        diff, glow, emit, em, alpha = b.look[mname]
        T = vt(diff); G = vt(glow) if glow and tier >= 1 else None
        def op(sy, sx, m, z, uv, n, T=T, G=G, alpha=alpha, emit=emit):
            col = samp(T, uv)
            lit = col[..., :3] * (0.32 + 0.85 * np.clip(n @ Ld, 0, 1)[..., None]) + (np.clip(n @ Hv, 0, 1) ** 60)[..., None] * (0.9 if alpha else 0.35)
            if G is not None: lit = lit + samp(G, uv)[..., :3] * np.array(emit) * 0.9
            if alpha:
                trans.append((sy, sx, m, z, lit, col[..., 3]))
                return
            mm = m & (z > zb[sy, sx])
            img[sy, sx][mm] = lit[mm]; zb[sy, sx][mm] = z[mm]
        raster(V, N, UV, F, op)
    # an alpha-blended inside (the flask's liquid) under the glass
    for f in b.fx:
        if f['bb'] or f['blend'] != 'alpha' or not shown(f['tier'], tier): continue
        T = vt(f['tex']); cc = np.array([float(x) for x in f['color'].split(',')[:3]]) * f['scale']
        def al(sy, sx, m, z, uv, n, T=T, cc=cc):
            s_ = samp(T, uv + [0, t * 0.1]); a = s_[..., 3:] * 0.92
            lit = s_[..., :3] * cc * (0.55 + 0.6 * np.clip(n @ Ld, 0, 1)[..., None]) if n is not None else s_[..., :3] * cc
            mm = m & (z > zb[sy, sx])
            img[sy, sx][mm] = (img[sy, sx] * (1 - a) + lit * a)[mm]
        raster(f['V'], f.get('N') if f.get('N') is not None else None, f['UV'], f['F'], al)
    # the glass over what's behind it, then the light (additive) and the cards
    for sy, sx, m, z, lit, a in trans:
        mm = m & (z > zb[sy, sx]); a = a[..., None]
        img[sy, sx][mm] = (img[sy, sx] * (1 - a) + lit * a)[mm]
    rng = np.random.default_rng(int(t * 10) + 3)
    for f in b.fx:
        if not shown(f['tier'], tier) or (not f['bb'] and f['blend'] == 'alpha'): continue
        cc = np.array([float(x) for x in f['color'].split(',')[:3]]) * f['scale']
        if f['bb']:
            T = vt(f['tex']); hs = f['hs']; at = np.asarray(f['at']) @ R.T
            if f.get('flip'):
                cols, rows = map(int, f['flip'].split()[0].split('x')); cw, ch = T.shape[1] // cols, T.shape[0] // rows
                kk = int(t * 24 + rng.integers(0, cols * rows)) % (cols * rows)
                T = T[(kk // cols) * ch:(kk // cols + 1) * ch, (kk % cols) * cw:(kk % cols + 1) * cw]
            sz = max(2, int(2 * hs * k))
            spr = np.asarray(Image.fromarray((T * 255).astype(np.uint8), 'RGBA').resize((sz, sz), Image.BILINEAR), np.float32) / 255
            x0 = int(size / 2 + at[0] * k - sz / 2); y0 = int(size / 2 - at[1] * k - sz / 2)
            xa, ya, xb, yb = max(0, x0), max(0, y0), min(size, x0 + sz), min(size, y0 + sz)
            if xa >= xb or ya >= yb: continue
            S = spr[ya - y0:yb - y0, xa - x0:xb - x0]; vis = (zb[ya:yb, xa:xb] < at[2])[..., None]
            if 'blend=alpha' in f['extra']:
                a = S[..., 3:] * vis * 0.9; img[ya:yb, xa:xb] = img[ya:yb, xa:xb] * (1 - a) + S[..., :3] * cc * a
            else:
                img[ya:yb, xa:xb] += S[..., :3] * S[..., 3:] * cc * vis * 0.55
        else:
            T = vt(f['tex']); rim = 'rim=1' in f['extra']; one = 'single=1' in f['extra']
            if 'palette=' in f['extra']:
                L_ = T[..., :3].max(-1, keepdims=True); T = np.concatenate([np.repeat(L_, 3, -1), L_], -1)
            def ad(sy, sx, m, z, uv, n, T=T, cc=cc, rim=rim, one=one, f=f):
                s_ = samp(T, uv + [0, t * 0.1]); add = s_[..., :3] * s_[..., 3:] * cc * 0.25
                if rim and n is not None: add = add * ((1 - np.abs(n[..., 2:3])) ** 1.5) * 3.0
                mm = m & (z > zb[sy, sx] - 0.01)
                if one and n is not None: mm = mm & (n[..., 2] > 0)
                img[sy, sx][mm] += add[mm]
            raster(f['V'], f.get('N') if (rim or one) else None, f['UV'], f['F'], ad, keep=one)
    return (np.clip(img, 0, 1) ** (1 / 1.1) * 255).astype(np.uint8)


def aether_shard():
    """(the Aetherium Shard flask's orbiting shards, src/Flasks.inl) one Aetherium crystal: the black soul gem's cut, long and blue-gold,
    its glow and a breathing light over it; its long axis on +Y (along its path)"""
    WORK.mkdir(parents=True, exist_ok=True)
    g = load('clutter/soulgem/soulgemblack01.nif')[0]
    V = (g['V'] - g['V'].mean(0)) * (20.0 / np.ptp(g['V'][:, 1])) * [0.9, 1, 0.9]
    cD, cG, cN = TEX4['crystal'][0], TEX4['crystal'][1], TEX4['crystal'][2]
    M = Mesh(); uv = cyl_uv(V, 2, 0.1); M.add('crystal', 'crystal', V, g['N'], uv, g['F'])
    obj = WORK / 'shard.obj'; M.write_obj(obj); static = WORK / 'shard_static.nif'
    job = [f'in {obj}', f'out {static}', 'scale 1', 'origin 1', 'offset 0 0 0',
           f'mat crystal diffuse={cD} normal={cN} glow={cG} emit=0.65,0.9,1 emitmult=1.4 spec=2.5 gloss=200 alpha=0 doublesided=0']
    (WORK / 's.job').write_text('\n'.join(job) + '\n')
    r = subprocess.run([str(TOOLS / 'modelconv'), str(WORK / 's.job')], capture_output=True, text=True)
    if r.returncode: print(r.stdout, r.stderr); raise SystemExit('modelconv failed')
    nif = MESHDIR / 'aether_shard.nif'
    L = [f'base {static}', f'out {nif}', 'shape shard_glow tex=' + cG + ' color=0.8,0.95,1,1 scale=1.4 blend=add single=0 falloff=0 pulse=0.9,0.6,1.4']
    N = g['N']
    for (x, y, z), (u, v), n in zip(V + N * 0.1, uv, N): L.append(f'v {x:.3f} {y:.3f} {z:.3f} {u:.4f} {v:.4f} 1 1 1 0.8')
    L += [f't {a} {b_} {c}' for a, b_, c in g['F']]
    (WORK / 's_fx.job').write_text('\n'.join(L) + '\n')
    r = subprocess.run([str(TOOLS / 'fxwrite'), str(WORK / 's_fx.job')], capture_output=True, text=True)
    if r.returncode: print(r.stdout, r.stderr); raise SystemExit('fxwrite failed')
    print(nif)


NAMES = {'dragonfire': 'Dragonfire Flask', 'storm': 'Stormcaller Flask', 'draugr': "Draugr's Breath", 'aetherium': 'Aetherium Shard',
         'gravewell': 'Gravewell', 'thuum': "Thu'um Flask"}


def sheet(bs, out):
    """each bottle at its four tiers (front three-quarter), and its back"""
    S = 300
    im = Image.new('RGB', (S * 5, (S + 26) * len(bs)), (18, 18, 20)); d = ImageDraw.Draw(im)
    for r, b in enumerate(bs):
        y = r * (S + 26)
        d.text((8, y + 6), NAMES[b.key], fill=(240, 220, 170))
        for c, (t, yaw, lab) in enumerate(((0, 0.5, 'Base'), (1, 0.5, 'Tier I'), (2, 0.5, 'Tier II'), (3, 0.5, 'Legendary'), (0, 0.5 + math.pi, 'Base, back'))):
            fr = Image.fromarray(render(b, t, yaw, S, t=1.3 + c))
            im.paste(fr, (c * S, y + 26)); d.text((c * S + 8, y + 30), lab, fill=(200, 200, 200))
    im.save(out)


def spin_clip(bs, out, frames=48, S=360):
    """the spinning close-up: all six turning side by side, at Legendary"""
    W = S * 3; H = S * 2
    ff = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '12', '-i', '-',
                           '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(out) + '.tmp.mp4'], stdin=subprocess.PIPE)
    for i in range(frames):
        im = Image.new('RGB', (W, H))
        for j, b in enumerate(bs):
            fr = Image.fromarray(render(b, 3, 2 * math.pi * i / frames, S, t=i / 12))
            ImageDraw.Draw(fr).text((8, 8), NAMES[b.key], fill=(240, 220, 170))
            im.paste(fr, ((j % 3) * S, (j // 3) * S))
        ff.stdin.write(im.tobytes())
    ff.stdin.close(); ff.wait()
    pathlib.Path(str(out) + '.tmp.mp4').rename(out)


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    keys = [a for a in args if a in KEYS] or KEYS
    for f in ('storm_cloud_d.dds',): pass
    bs = [(build if '--vessel' in sys.argv else build_round)(k) for k in keys]
    if '--turntable' in sys.argv:
        d = pathlib.Path(sys.argv[sys.argv.index('--turntable') + 1]); d.mkdir(parents=True, exist_ok=True)
        sheet(bs, d / 'flask_bottles_tiers.jpg')
        if '--clip' in sys.argv: spin_clip(bs, d / 'flask_bottles_turntable.mp4')
    if '--nif' in sys.argv:
        aether_shard()
        for b in bs:
            for t in range(4): print(write(b, t, False))
            print(write(b, 3, True))
    shutil.rmtree(WORK, ignore_errors=True)
