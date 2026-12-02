"""(Noah, Dec 2, the brew drink preview: "The Perk bottle model needs to look hyper realistic like a bo3 zombies perk bottle with our
own custom label with the perks logo on it"; "the liquid should hold the shape of the glass when its being drunk so it flows down the
snout of the bottle"; then his OK) the brews' bottles, modelled here from scratch - the same shape as the workshop's 3D preview
(docs/workshop/v2/app.js BOTTLE_PROFILE):

  a tall moulded soda bottle - thick clear glass, a raised ring at the shoulder, a ribbed heel - a crimped steel crown cap with the
  brew's colour and sign on its top, our own label once round the body (the brew's colour, cream edges and gold rules, THE CURSE
  OF ALDUIN / ECHO ALTAR BREW, its name either side and its sign - tools/icons.py, our own - in a gold medallion at the front), and
  the brew inside it, glowing in its colour.

The brew is several shapes, one shown at a time by src/Brew.cpp: Liq_up (standing, filled to just up the neck) and Liq_t0..t3 (tipped
up to the mouth: the brew lying level in the low end of the glass - down the neck - full, two thirds, one third, the last of it), so
it flows down the neck as it's drunk, in three gulps.

    python3 tools/perkbottles.py
      -> assets/fx/Meshes/CurseOfAlduin/brews/perkbottle_<id>.nif       the bottle in a gloved hand (first person: held before the
                                                                        camera by code - the bottle's base at the origin, up +Y)
         assets/fx/Meshes/CurseOfAlduin/brews/perkbottle_<id>_held.nif  the bottle alone, gripped round its body at the origin, a
                                                                        weapon's Prn (third person: in the right hand)
         assets/fx/Meshes/CurseOfAlduin/brews/perkarm.nif              the forearm in its sleeve, from the wrist (origin) along +Y
         assets/fx/Meshes/CurseOfAlduin/brews/perkbottle_glass.nif     the empty bottle, for the toss (tumbling) and its shards
         assets/fx/Textures/CurseOfAlduin/brews/*.dds
Units: modelled in cm, written in Skyrim units (x 0.7)."""
import math, pathlib, shutil, subprocess, sys, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import flasks as FL
from throwdagger import Mesh, unit, grid_faces, tileable, height_to_normal, tool

ROOT = pathlib.Path(__file__).resolve().parent.parent
MESHDIR = ROOT / 'assets' / 'fx' / 'Meshes' / 'CurseOfAlduin' / 'brews'
TEXDIR = ROOT / 'assets' / 'fx' / 'Textures' / 'CurseOfAlduin' / 'brews'
TEXREL = 'CurseOfAlduin\\brews\\'
WORK = ROOT / 'build' / 'perkbottles'
TOOLS = pathlib.Path('/home/claude/tools')
FL.TEXDIR, FL.TEXREL, FL.WORK = TEXDIR, TEXREL, WORK      # (the flasks' texture makers write ours)
U = 0.7                                                   # cm -> Skyrim units
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'

PROFILE = [(0, 0), (0.02, 2.9), (0.25, 3.25), (0.8, 3.4), (9.6, 3.4), (11.4, 3.25), (13.2, 2.55), (14.8, 1.55), (15.8, 1.2),
           (19.4, 1.1), (19.7, 1.32), (20.3, 1.32), (20.55, 1.18), (20.9, 1.16)]
LIQ_TOP, FULL, WALL = 20.6, 17.6, 0.28
TIP = 2.08                                                # (the bottle's lean from upright as it is drunk: 2.2 rad before the camera, less the head's tilt)
GULPS = (1.0, 0.67, 0.34, 0.1)


def outerR(y):
    ys, rs = zip(*PROFILE)
    return float(np.interp(y, ys, rs))


def innerR(y):
    return max(0.0, outerR(y) - WALL) if 0.65 <= y <= LIQ_TOP else 0.0


# ------------------------------------------------------------------ the brew, level in the glass
def inner_surface(n=40):
    ys = np.concatenate([[0.65], np.arange(0.65, LIQ_TOP, 0.5), [LIQ_TOP, LIQ_TOP]])
    rs = [0.0] + [max(0.01, innerR(y)) for y in ys[1:-1]] + [0.0]
    return FL.lathe(list(zip(ys, rs)), n)


VOL = None


def volume():
    global VOL
    if VOL is None:
        r = np.random.default_rng(7); P = []
        while len(P) < 6000:
            x, z = r.uniform(-3.2, 3.2, 2); y = r.uniform(0.65, LIQ_TOP)
            if math.hypot(x, z) < innerR(y): P.append((x, y, z))
        VOL = np.array(P)
    return VOL


def liquid(up, frac):
    """the inside of the glass below the level for frac of a full bottle, the level square to up (the world's up, in the bottle)"""
    up = unit(np.asarray(up, float))
    P = volume()
    full_n = (P[:, 1] < FULL).sum()
    h = np.sort(P @ up)
    level = h[max(0, min(len(h) - 1, int(full_n * frac) - 1))]
    V, N, UV, F = inner_surface()
    out_v, out_n = [], []
    for tri in F:
        p = V[tri]; nn = N[tri]; d = p @ up - level
        poly = []
        for i in range(3):   # (Sutherland-Hodgman: the part under the level)
            a, b = i, (i + 1) % 3
            if d[a] <= 0: poly.append((p[a], nn[a]))
            if (d[a] <= 0) != (d[b] <= 0):
                t = d[a] / (d[a] - d[b]); poly.append((p[a] + t * (p[b] - p[a]), unit(nn[a] + t * (nn[b] - nn[a]))))
        for k in range(1, len(poly) - 1):
            for q in (poly[0], poly[k], poly[k + 1]): out_v.append(q[0]); out_n.append(q[1])
    # its surface: the level, filled where it lies inside the glass
    a = unit(np.cross(up, [1, 0, 0] if abs(up[0]) < 0.9 else [0, 0, 1])); b = np.cross(up, a)
    step = 0.3
    g = np.arange(-24, 24 + step, step)
    A, B = np.meshgrid(g, g, indexing='ij')
    Q = level * up + A[..., None] * a + B[..., None] * b
    inside = (Q[..., 1] > 0.65) & (Q[..., 1] < LIQ_TOP) & (np.hypot(Q[..., 0], Q[..., 2]) < np.vectorize(innerR)(Q[..., 1]))
    for i in range(len(g) - 1):
        for j in range(len(g) - 1):
            if inside[i, j] and inside[i + 1, j] and inside[i, j + 1] and inside[i + 1, j + 1]:
                for q in (Q[i, j], Q[i + 1, j], Q[i + 1, j + 1], Q[i, j], Q[i + 1, j + 1], Q[i, j + 1]):
                    out_v.append(q); out_n.append(up)
    V = np.array(out_v); N = np.array(out_n)
    UVs = np.stack([np.arctan2(V[:, 2], V[:, 0]) / (2 * np.pi) + 0.5, V[:, 1] / LIQ_TOP], 1)
    return V, N, UVs, np.arange(len(V)).reshape(-1, 3)


# ------------------------------------------------------------------ the bottle
def bottle(M, cap=True):
    M.add('Glass', 'glass', *FL.lathe(PROFILE, 64))
    th = np.linspace(0, 2 * np.pi, 97)
    M.add('Glass', 'glass', *FL.tube(np.stack([2.95 * np.cos(th), np.full_like(th, 12.2), 2.95 * np.sin(th)], 1), 0.12, 8, u_len=6))
    for k in range(24):   # the heel's moulded ribs
        a = 2 * np.pi * k / 24
        M.add('Glass', 'glass', *FL.tube([(3.38 * math.cos(a), 0.3, 3.38 * math.sin(a)), (3.38 * math.cos(a), 1.2, 3.38 * math.sin(a))], 0.11, 6))
    # the label once round the body (u round from the back: its front - the medallion - faces +Z, toward you as it's held)
    th = np.linspace(0, 2 * np.pi, 129)
    ys = np.array([2.8, 9.2]); r = 3.425
    V = np.stack([np.concatenate([r * np.sin(th + np.pi) for _ in ys]), np.repeat(ys, len(th)), np.concatenate([r * np.cos(th + np.pi) for _ in ys])], 1)
    Nn = V.copy(); Nn[:, 1] = 0; Nn = unit(Nn)
    UV = np.stack([np.tile(th / (2 * np.pi), 2), np.repeat([1.0, 0.0], len(th))], 1)
    M.add('Label', 'label', V, Nn, UV, grid_faces(2, len(th)))
    if cap:
        def crimps(i, t): return 1 + (0.05 * math.cos(21 * t) if i < 3 else 0.0)
        M.add('Cap', 'cap', *FL.lathe([(20.75, 1.52), (20.9, 1.56), (21.25, 1.5), (21.5, 1.4), (21.56, 1.3)], 84, mod=crimps))
        tv = np.linspace(0, 2 * np.pi, 49)
        Vt = np.vstack([[0, 21.57, 0], np.stack([1.32 * np.cos(tv), np.full_like(tv, 21.57), 1.32 * np.sin(tv)], 1)])
        Nt = np.tile([0, 1.0, 0], (len(Vt), 1))
        UVt = np.vstack([[0.5, 0.5], np.stack([0.5 + 0.5 * np.cos(tv), 0.5 - 0.5 * np.sin(tv)], 1)])
        M.add('CapTop', 'captop', Vt, Nt, UVt, [(0, i + 1, i + 2) for i in range(48)])


def hand(M):
    """a worn leather glove round the bottle: the palm round its right side, four fingers round its back (-Z) to the left, the
    thumb across the near face (+Z, toward you) below the sign"""
    for i in range(4):
        tube_r = 0.78 - i * 0.07; R = 3.4 + tube_r; y = 8.7 - i * 1.5
        a = np.linspace(-0.1 * np.pi, 0.95 * np.pi, 40)   # from the palm (+X) round the back (-Z) to the left (-X)
        C = np.stack([R * np.cos(a), np.full_like(a, y), -R * np.sin(a)], 1)
        M.add('Hand', 'leather', *FL.tube(C, tube_r, 12, u_len=4))
        M.add('Hand', 'leather', *FL.sphere(C[-1], tube_r, 12, 8))
    th = np.linspace(-0.25 * np.pi, 0.35 * np.pi, 20)   # the palm and the back of the hand: a thick shell on the right
    for rr in (3.55, 4.4):
        ys = np.array([2.6, 9.6])
        V = np.stack([np.concatenate([rr * np.cos(th) for _ in ys]), np.repeat(ys, len(th)), np.concatenate([-rr * np.sin(th) for _ in ys])], 1)
        Nn = V.copy(); Nn[:, 1] = 0; Nn = unit(Nn) * (1 if rr > 4 else -1)
        UV = np.stack([np.tile(np.linspace(0, 1, len(th)), 2), np.repeat([0.0, 1.0], len(th))], 1)
        M.add('Hand', 'leather', V, Nn, UV, grid_faces(2, len(th)))
    C = [(3.9, 3.0, -0.6), (3.6, 3.4, 1.6), (2.4, 3.9, 3.0), (0.9, 4.3, 3.55)]
    t = np.linspace(0, 1, 16); C = np.array([np.interp(t, np.linspace(0, 1, 4), np.array(C)[:, k]) for k in range(3)]).T
    M.add('Hand', 'leather', *FL.tube(C, 0.78, 12, u_len=4))
    M.add('Hand', 'leather', *FL.sphere(C[-1], 0.78, 12, 8))


def arm(M):
    t = np.linspace(0, 1, 12)
    C = np.stack([np.zeros_like(t), t * 60.0, np.zeros_like(t)], 1)
    M.add('Arm', 'sleeve', *FL.tube(C, 3.4 + 1.6 * t, 18, u_len=12))
    M.add('Arm', 'leather', *FL.tube(np.array([(0, -0.5, 0), (0, 2.5, 0)]), 3.3, 18, u_len=6))   # (the glove's cuff)


# ------------------------------------------------------------------ textures
def dds(img, name, alpha):
    TEXDIR.mkdir(parents=True, exist_ok=True); WORK.mkdir(parents=True, exist_ok=True)
    tmp = WORK / (name + '.png'); img.save(tmp)
    subprocess.run(['convert', str(tmp), '-define', f'dds:compression={"dxt5" if alpha else "dxt1"}', '-define', 'dds:mipmaps=9', str(TEXDIR / name)], check=True)
    return TEXREL + name


def rgb(h): return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def fit_font(d, lines, maxw, size):
    while size > 20:
        f = ImageFont.truetype(FONT, size)
        if max(d.textlength(l, font=f) for l in lines) <= maxw: return f
        size -= 2
    return ImageFont.truetype(FONT, size)


def label_texture(b, icons):
    W, H = 1344, 400
    col = np.array(rgb(b['color']), np.float32)
    y = np.linspace(0, 1, H)[:, None]
    shade = 0.55 + 0.45 * (1 - np.abs(y - 0.5) * 2) ** 0.6
    rng = np.random.default_rng(sum(map(ord, b['id'])))
    grain = rng.random((H, W)) * 0.08 - 0.04
    arr = col[None, None] * (shade[..., None] + grain[..., None])
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGB')
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W, 34), fill=(239, 226, 194)); d.rectangle((0, H - 34, W, H), fill=(239, 226, 194))
    d.rectangle((0, 34, W, 40), fill=(201, 161, 74)); d.rectangle((0, H - 40, W, H - 34), fill=(201, 161, 74))
    small = ImageFont.truetype(FONT, 20)
    for x in (W * 0.25, W * 0.75):
        d.text((x, 18), 'THE CURSE OF ALDUIN', font=small, fill=(58, 36, 16), anchor='mm')
        d.text((x, H - 17), 'ECHO ALTAR BREW', font=small, fill=(58, 36, 16), anchor='mm')
    words = b['label'].upper().split()
    lines = [' '.join(words[:math.ceil(len(words) / 2)]), ' '.join(words[math.ceil(len(words) / 2):])] if len(words) > 1 else words
    f = fit_font(d, lines, 380, 64)
    fs = f.size
    for x in (W * 0.22, W * 0.78):
        for i, l in enumerate(lines):
            yy = H / 2 + (i - (len(lines) - 1) / 2) * fs * 1.08
            d.text((x, yy), l, font=f, fill=(246, 234, 208), anchor='mm', stroke_width=3, stroke_fill=(20, 8, 2))
    cx, cy = W // 2, H // 2
    d.ellipse((cx - 142, cy - 142, cx + 142, cy + 142), fill=(239, 226, 194))
    d.ellipse((cx - 132, cy - 132, cx + 132, cy + 132), fill=(201, 161, 74))
    d.ellipse((cx - 122, cy - 122, cx + 122, cy + 122), fill=(20, 13, 8))
    ic = Image.open(icons / f"{b['id']}.png").convert('RGBA').resize((224, 224), Image.LANCZOS)
    im.paste(ic, (cx - 112, cy - 112), ic)
    lab = dds(im, f"label_{b['id']}_d.dds", False)
    # (the cap's top: the brew's colour, its sign in the middle)
    cap = Image.new('RGB', (256, 256), rgb(b['color'])); cd = ImageDraw.Draw(cap)
    cd.ellipse((14, 14, 242, 242), fill=(201, 161, 74)); cd.ellipse((24, 24, 232, 232), fill=(20, 13, 8))
    ic2 = ic.resize((200, 200), Image.LANCZOS); cap.paste(ic2, (28, 28), ic2)
    return lab, dds(cap, f"captop_{b['id']}_d.dds", False)


def liquid_textures(b):
    c = np.array(rgb(b['color']), np.float32)
    n = tileable(128, 128, 1.2, sum(map(ord, b['id'])))
    D = Image.fromarray(np.clip(c[None, None] * (0.35 + 0.25 * n[..., None]), 0, 255).astype(np.uint8), 'RGB')
    G = Image.fromarray(np.clip(c[None, None] * (0.75 + 0.35 * n[..., None]) + 25, 0, 255).astype(np.uint8), 'RGB')
    return dds(D, f"liquid_{b['id']}_d.dds", False), dds(G, f"liquid_{b['id']}_g.dds", False)


def plain_textures():
    H = W = 256
    n = tileable(H, W, 0.7, 91); m = tileable(H, W, 1.6, 92)
    lum = 0.8 + 0.3 * n
    lea = np.stack([90 * lum, 61 * lum, 42 * lum], -1) * (0.85 + 0.25 * m[..., None])
    leather = (dds(Image.fromarray(np.clip(lea, 0, 255).astype(np.uint8)), 'leather_d.dds', False),
               dds(Image.fromarray(np.dstack([height_to_normal(n * 0.6 + m * 0.3, 3.0), 60 + 50 * n]).clip(0, 255).astype(np.uint8), 'RGBA'), 'leather_n.dds', True))
    wv = 0.5 + 0.25 * np.sin(np.linspace(0, 80 * np.pi, W))[None, :] + 0.25 * np.sin(np.linspace(0, 80 * np.pi, H))[:, None]
    sl = np.stack([58 * (0.8 + 0.3 * wv), 48 * (0.8 + 0.3 * wv), 41 * (0.8 + 0.3 * wv)], -1) * (0.9 + 0.2 * n[..., None])
    sleeve = (dds(Image.fromarray(np.clip(sl, 0, 255).astype(np.uint8)), 'sleeve_d.dds', False),
              dds(Image.fromarray(np.dstack([height_to_normal(wv * 0.8 + n * 0.2, 3.0), np.full((H, W), 25)]).clip(0, 255).astype(np.uint8), 'RGBA'), 'sleeve_n.dds', True))
    st = np.stack([np.full((H, W), 205.0), np.full((H, W), 196.0), np.full((H, W), 170.0)], -1) * (0.9 + 0.15 * n[..., None])
    steel = (dds(Image.fromarray(np.clip(st, 0, 255).astype(np.uint8)), 'capsteel_d.dds', False),
             dds(Image.fromarray(np.dstack([height_to_normal(n * 0.2, 2.0), np.full((H, W), 230)]).clip(0, 255).astype(np.uint8), 'RGBA'), 'capsteel_n.dds', True))
    flat = dds(Image.fromarray(np.dstack([np.full((64, 64), 128), np.full((64, 64), 128), np.full((64, 64), 255), np.full((64, 64), 40)]).astype(np.uint8), 'RGBA'), 'flat_n.dds', True)
    return leather, sleeve, steel, flat


# ------------------------------------------------------------------ build
def convert(M, nif, mats, held=False):
    M.groups = [(g[0], g[1], g[2] * U, g[3], g[4], g[5]) for g in M.groups]   # (copies: the brew's shapes are shared by every bottle)
    WORK.mkdir(parents=True, exist_ok=True); MESHDIR.mkdir(parents=True, exist_ok=True)
    obj = WORK / 'b.obj'; M.write_obj(obj)
    job = [f'in {obj}', f'out {WORK / "static.nif"}', 'scale 1', 'origin 0', 'offset 0 0 0'] + mats
    (WORK / 'b.job').write_text('\n'.join(job) + '\n')
    r = subprocess.run([str(TOOLS / 'modelconv'), str(WORK / 'b.job')], capture_output=True, text=True)
    if r.returncode: print(r.stdout, r.stderr); raise SystemExit('modelconv failed')
    shutil.copy(WORK / 'static.nif', nif)
    subprocess.run([FL.rootname_exe(), str(nif), 'PerkBottle'], check=True)
    if any(g[1] == 'glass' for g in M.groups): subprocess.run([str(TOOLS / 'glassz'), str(nif)], check=True, capture_output=True)
    if held: subprocess.run([str(TOOLS / 'addprn'), str(nif), str(nif), 'WeaponDagger'], check=True)
    lo, hi = M.bounds()
    print(f'{nif.name}: {hi[1] - lo[1]:.1f} units tall, {len(M.groups)} parts')


def main():
    perks = json.loads((ROOT / 'sheets' / 'perks.json').read_text())['rows']
    icons = ROOT / 'build' / 'brewicons'
    if not (icons / 'trollshide.png').exists():
        subprocess.run([sys.executable, str(ROOT / 'tools' / 'icons.py'), str(icons)], check=True)
    gD, gN, gG = FL.glass_textures(False)
    leather, sleeve, steel, flat = plain_textures()
    # (the world's up, seen from the tipped bottle: tipped about X so its neck comes toward you, +Z, and down to the mouth - the
    # neck's end the lowest of it)
    up_t = unit(np.array([0.0, math.cos(TIP), -math.sin(TIP)]))
    liq = {'Liq_up': liquid([0, 1, 0], 1.0)} | {f'Liq_t{i}': liquid(up_t, f) for i, f in enumerate(GULPS)}
    common = [f'mat glass diffuse={gD} normal={gN} glow={gG} emit=1,1,1 emitmult=0.25 spec=2.6 gloss=220 alpha=blend doublesided=0',
              f'mat leather diffuse={leather[0]} normal={leather[1]} spec=0.4 gloss=30 alpha=0 doublesided=0',
              f'mat sleeve diffuse={sleeve[0]} normal={sleeve[1]} spec=0.1 gloss=8 alpha=0 doublesided=0',
              f'mat cap diffuse={steel[0]} normal={steel[1]} spec=2.2 gloss=120 alpha=0 doublesided=0']
    for b in perks:
        lab, capt = label_texture(b, icons)
        lD, lG = liquid_textures(b)
        c = ','.join(f'{v / 255:.2f}' for v in rgb(b['color']))
        mats = common + [f'mat label diffuse={lab} normal={flat} spec=0.2 gloss=12 alpha=0 doublesided=0',
                         f'mat captop diffuse={capt} normal={flat} spec=1.0 gloss=60 alpha=0 doublesided=0',
                         f'mat liquid diffuse={lD} normal={flat} glow={lG} emit={c} emitmult=2.0 spec=0.6 gloss=40 alpha=0 doublesided=1']
        for held in (False, True):
            M = Mesh()
            for name, L in liq.items():
                if held and name != 'Liq_up': continue
                M.add(name, 'liquid', *L)
            bottle(M)
            if not held: hand(M)
            else:
                M.groups = [(g[0], g[1], g[2] - np.array([0, 6.0, 0]), g[3], g[4], g[5]) for g in M.groups]   # (gripped round its body: the fist at the origin)
            convert(M, MESHDIR / f"perkbottle_{b['id']}{'_held' if held else ''}.nif", mats, held)
    M = Mesh(); bottle(M, cap=False)
    convert(M, MESHDIR / 'perkbottle_glass.nif', common + [f'mat label diffuse={TEXREL}label_trollshide_d.dds normal={flat} spec=0.2 gloss=12 alpha=0 doublesided=0'])
    M = Mesh(); arm(M); convert(M, MESHDIR / 'perkarm.nif', common)
    shutil.rmtree(WORK, ignore_errors=True)


if __name__ == '__main__':
    main()
