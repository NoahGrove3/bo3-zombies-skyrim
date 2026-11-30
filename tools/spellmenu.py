"""(Noah, Nov 29: "give it a skyrim magic model like when viewing the fire bolt spell in the base Skyrim UI it shows a 3D viewable
model of the spell and the model looks like a very realistic flaming ball with animated flames. This model animation should apply
to ALL spells I have in my mod" - his picks: one model per ladder, growing each rung; ours on every spell, the other mods' too; a
soul orb for the conjurations; the Grasp of Apocrypha the black book in its Green Mist, and the mist on the casting hand)

Every spell of the Echo Altar's 21 ladders (src/CofferSpells.h), the Tome of the Six Fires, the Grasp of Apocrypha and the Tester's
Kit gets its own model in the Magic menu, as Skyrim's Fire Bolt has: camera-facing cards playing looping flipbooks rendered here
(a fireball's flames rushing off a boiling core, a frost orb's swirling cold and drifting mist, a plasma orb crackling with
arcs, a sun's granulated face and turning corona, an arcane spiral, a soul's wisps), layered and sized by rung - each rung
bigger, brighter and with more round it than the last.

    python3 tools/spellmenu.py atlases     -> assets/fx/Textures/CurseOfAlduin/spellmenu/*.dds  (the flipbooks)
    python3 tools/spellmenu.py models      -> assets/fx/Meshes/CurseOfAlduin/spellmenu/*.nif    (one per ladder and rung)
    python3 tools/spellmenu.py preview <name>  -> a contact sheet of a flipbook (build/spellmenu)"""
import io, json, math, pathlib, re, struct, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import zoom, map_coordinates, gaussian_filter

ROOT = pathlib.Path(__file__).resolve().parent.parent
TEX = ROOT / 'assets' / 'fx' / 'Textures' / 'CurseOfAlduin' / 'spellmenu'
MESH = ROOT / 'assets' / 'fx' / 'Meshes' / 'CurseOfAlduin' / 'spellmenu'
WORK = ROOT / 'build' / 'spellmenu'
TOOLS = pathlib.Path('/home/claude/tools')
# (Noah, Nov 30: "can you make them 60fps so the animation is smoother?") 120 frames, the same 2 s loop at 60 fps
COLS, ROWS = 12, 10
FRAMES = COLS * ROWS
FPS = 60


# ================================================================== noise that tiles (and so loops)
def tnoise(n, cells, seed):
    """smooth noise that wraps exactly: white noise blurred round the torus"""
    g = np.random.default_rng(seed).random((n, n)).astype(np.float32)
    f = gaussian_filter(g, n / cells * 0.42, mode='wrap')
    return (f - f.mean()) / max(f.std(), 1e-6) * 0.18 + 0.5


def tfbm(n, cells, seed, octaves=5, gain=0.5):
    out = np.zeros((n, n), np.float32); a = 1.0; tot = 0.0
    for o in range(octaves):
        c = cells * 2 ** o
        if c > n // 2: break
        out += tnoise(n, c, seed + 31 * o) * a; tot += a; a *= gain
    out /= tot
    return (out - out.min()) / max(out.max() - out.min(), 1e-6)


def samp(F, x, y):
    """the field at (x, y) in tile units (1 = once round the tile), wrapping"""
    n = F.shape[0]
    return map_coordinates(F, [np.asarray(y) * n, np.asarray(x) * n], order=1, mode='grid-wrap')


def ramp(h, stops):
    h = np.asarray(h, np.float32)
    xs = np.array([s[0] for s in stops], np.float32)
    out = np.zeros(h.shape + (3,), np.float32)
    for c in range(3):
        out[..., c] = np.interp(h, xs, np.array([s[1][c] for s in stops], np.float32))
    return out


def sstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


RAMPS = {
    'fire':   [(0, (0, 0, 0)), (0.15, (0.22, 0.02, 0.0)), (0.35, (0.75, 0.13, 0.01)), (0.55, (1.0, 0.42, 0.05)), (0.75, (1.0, 0.72, 0.22)), (0.95, (1.0, 0.94, 0.72)), (1.2, (1, 1, 1))],
    'frost':  [(0, (0, 0, 0)), (0.2, (0.02, 0.07, 0.18)), (0.45, (0.16, 0.42, 0.8)), (0.7, (0.5, 0.8, 1.0)), (0.9, (0.82, 0.95, 1.0)), (1.2, (1, 1, 1))],
    'shock':  [(0, (0, 0, 0)), (0.2, (0.08, 0.03, 0.22)), (0.45, (0.32, 0.22, 0.95)), (0.7, (0.58, 0.68, 1.0)), (0.9, (0.86, 0.92, 1.0)), (1.2, (1, 1, 1))],
    'sun':    [(0, (0, 0, 0)), (0.2, (0.3, 0.1, 0.0)), (0.45, (0.95, 0.5, 0.08)), (0.7, (1.0, 0.82, 0.4)), (0.9, (1.0, 0.96, 0.82)), (1.2, (1, 1, 1))],
    'arcane': [(0, (0, 0, 0)), (0.2, (0.02, 0.05, 0.22)), (0.45, (0.18, 0.36, 1.0)), (0.7, (0.5, 0.78, 1.0)), (0.9, (0.85, 0.95, 1.0)), (1.2, (1, 1, 1))],
    'grey':   [(0, (0, 0, 0)), (1.0, (1, 1, 1)), (1.2, (1, 1, 1))],
}


def grid(n):
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    u = (xx + 0.5) / n * 2 - 1; v = 1 - (yy + 0.5) / n * 2
    r = np.hypot(u, v); th = np.arctan2(v, u) / (2 * math.pi) + 0.5
    return u, v, r, th


# ================================================================== the flipbooks: one frame at t in [0, 1)
def orb(kind, n=320):
    """a ball of the element: a boiling core and what comes off it - every motion whole tiles per loop, so it loops"""
    u, v, r, th = grid(n)
    F1, F2, F3 = tfbm(512, 6, 11), tfbm(256, 4, 12), tfbm(512, 8, 13)
    R0 = {'fire': 0.33, 'frost': 0.42, 'shock': 0.40, 'sun': 0.36, 'arcane': 0.38, 'soul': 0.30}[kind]
    z = np.sqrt(np.clip(1 - (r / R0) ** 2, 0, 1))
    su, sv = u / (z + 0.55) * 0.55, v / (z + 0.55) * 0.55          # (the core's face, wrapped round a sphere)
    d = np.clip((r - R0) / (0.95 - R0), 0, 1)                       # (0 at the surface, 1 at the card's edge)
    core = sstep(R0 * 1.03, R0 * 0.86, r)
    rng = np.random.default_rng(77)
    arcs_seed = [rng.integers(1 << 30) for _ in range(FRAMES)]
    motes = rng.random((22, 4))

    def frame(i):
        t = i / FRAMES
        if kind == 'fire':
            warp = samp(F2, th * 2, r * 0.8 - t) - 0.5
            fl = 0.65 * samp(F1, th * 3 + warp * 0.35, r * 1.2 - t * 2) + 0.35 * samp(F1, th * 7 + 0.37, r * 2.4 - t * 3)
            tongue = samp(F3, th * 5 + warp * 0.5, r * 1.6 - t * 3)   # (thin tongues licking off it)
            flame = np.clip((fl - 0.2 - d * 0.6) * 3.0, 0, 1) * sstep(R0 * 0.55, R0 * 0.95, r)
            flame = np.maximum(flame, np.clip((tongue - 0.55 - d * 0.35) * 5, 0, 1) * sstep(R0 * 0.75, R0 * 1.05, r) * 0.9)
            boil = 0.6 * samp(F3, su + t, sv) + 0.4 * samp(F3, su * 2 - t + 0.5, sv * 2 + 0.3)
            soft = sstep(R0 * 1.15, R0 * 0.6, r)
            hc = soft * (0.78 + 0.3 * z + 0.7 * (boil - 0.5))
            h = np.maximum(hc, flame * (0.95 - 0.72 * d)) + 0.15 * flame * soft
            col = ramp(h, RAMPS['fire']) + np.exp(-(r / 0.55) ** 2)[..., None] * 0.16 * np.array([1, 0.35, 0.05])
        elif kind == 'frost':
            swirl = 0.6 * samp(F3, su * 1.1 + t, sv * 1.1 + 0.3) + 0.4 * samp(F3, su * 1.5 + 0.2, sv * 1.5 - t)
            crystal = np.clip((samp(F2, su * 3, sv * 3) - 0.62) * 6, 0, 1) * (0.6 + 0.4 * np.sin(2 * math.pi * (t * 2 + su)))
            hc = core * (0.42 + 0.28 * (1 - z) + 0.45 * (swirl - 0.5) + 0.35 * crystal)
            rim = np.exp(-((r - R0) / 0.035) ** 2) * 0.55
            warp = samp(F2, th * 2, r * 0.6 - t) - 0.5
            mist = np.clip((samp(F1, th * 3 + warp * 0.5, r * 0.9 - t) - 0.32 - d * 0.62) * 2.2, 0, 1) * sstep(R0 * 0.65, R0 * 0.95, r)
            h = np.maximum(hc + rim, mist * (0.78 - 0.4 * d))
            col = ramp(h, RAMPS['frost']) + np.exp(-(r / 0.6) ** 2)[..., None] * 0.1 * np.array([0.4, 0.7, 1.0])
        elif kind == 'shock':
            plasma = 0.5 * samp(F3, su * 1.4 + t, sv * 1.4) + 0.5 * samp(F3, th * 3 - t, r * 1.5 + 0.4)
            hc = core * (0.32 + 0.25 * z + 0.55 * (plasma - 0.5))
            im = Image.new('L', (n, n), 0); dr = ImageDraw.Draw(im)
            ar = np.random.default_rng(arcs_seed[i // 4])
            for _ in range(int(ar.integers(5, 9))):     # (arcs leap from the heart to the air round it - new ones each frame)
                a = ar.random() * 2 * math.pi; L = 0.55 + 0.4 * ar.random()
                pts = [(0.0, 0.0)]
                for k in range(1, 14):
                    s = k / 13 * L
                    j = (ar.random() - 0.5) * 0.16
                    pts.append((math.cos(a) * s - math.sin(a) * j, math.sin(a) * s + math.cos(a) * j))
                    if ar.random() < 0.12:      # (a fork)
                        b = a + (ar.random() - 0.5) * 1.4; s2 = s + 0.1 + 0.15 * ar.random()
                        dr.line([((pts[-1][0] + 1) * n / 2, (1 - pts[-1][1]) * n / 2), ((math.cos(b) * s2 + 1) * n / 2, (1 - math.sin(b) * s2) * n / 2)], fill=150, width=2)
                dr.line([((x + 1) * n / 2, (1 - y) * n / 2) for x, y in pts], fill=255, width=3)
            arc = np.asarray(im, np.float32) / 255
            arcs = np.clip(arc + gaussian_filter(arc, 4) * 2.2 + gaussian_filter(arc, 14) * 2.0, 0, 1.4)
            h = np.maximum(hc, arcs * 1.1)
            col = ramp(h, RAMPS['shock']) + np.exp(-(r / 0.55) ** 2)[..., None] * 0.14 * np.array([0.5, 0.45, 1.0])
        elif kind == 'sun':
            gran = 0.6 * samp(F3, su * 3 + t, sv * 3) + 0.4 * samp(F3, su * 6 - t, sv * 6 + 0.5)
            hc = core * (0.85 + 0.15 * z + 0.3 * (gran - 0.5))
            rays = samp(F1, th * 12 + t, r * 0.25 - t)
            ray = np.clip((rays - 0.42) * 2.6, 0, 1) * np.exp(-np.clip(r - R0, 0, 9) / 0.22) * sstep(R0 * 0.70, R0 * 1.00, r)
            halo = np.exp(-((r - R0) / 0.12) ** 2) * 0.45 + np.exp(-(r / 0.7) ** 2) * 0.2
            h = np.maximum(hc, ray * 0.95 + halo)
            col = ramp(h, RAMPS['sun'])
        elif kind == 'arcane':
            spiral = samp(F1, th * 2 + r * 1.5 - t, r * 0.8 - t)
            ctr = np.exp(-(r / 0.13) ** 2)   # (no pinch at the very middle: a boil there instead)
            spiral = spiral * (1 - ctr) + samp(F3, su * 1.2 + t, sv * 1.2) * ctr
            hc = core * (0.4 + 0.3 * z + 0.6 * (spiral - 0.5))
            arm = samp(F2, th * 3 - r * 2.2 + t, r * 0.5)
            arms = np.clip((arm - 0.5) * 4.5, 0, 1) * np.exp(-np.clip(r - R0, 0, 9) / 0.3) * sstep(R0 * 0.50, R0 * 0.80, r)
            glint = np.clip((samp(F3, th * 8 - t * 2, r * 2) - 0.8) * 8, 0, 1) * (r > R0) * (r < 0.85)
            rim = np.exp(-((r - R0) / 0.03) ** 2) * 0.4
            h = np.maximum(hc + rim, arms * 0.9 + glint * 0.8)
            col = ramp(h, RAMPS['arcane']) + np.exp(-(r / 0.6) ** 2)[..., None] * 0.12 * np.array([0.3, 0.5, 1.0])
        else:   # soul: grey, the card's colour tints it
            body = core * (0.5 + 0.4 * z + 0.3 * (samp(F3, su * 1.5 + t, sv * 1.5) - 0.5))
            wisp = samp(F2, th * 2 - r * 2.5 + t, r * 0.6 - t)
            wisps = np.clip((wisp - 0.55) * 5, 0, 1) * np.exp(-np.clip(r - R0, 0, 9) / 0.25) * sstep(R0 * 0.40, R0 * 0.70, r)
            m = np.zeros_like(r)
            for a0, rr, sp, sz in motes:   # (motes circling - each round whole turns per loop)
                a = 2 * math.pi * (a0 + t * (1 + int(sp * 2)))
                cx, cy = math.cos(a) * (0.45 + 0.4 * rr), math.sin(a) * (0.45 + 0.4 * rr) * 0.55
                m += np.exp(-((u - cx) ** 2 + (v - cy) ** 2) / (0.0004 + 0.0008 * sz))
            h = np.maximum(body, wisps * 0.85) + np.clip(m, 0, 1) * 0.9 + np.exp(-(r / 0.6) ** 2) * 0.18
            col = ramp(h, RAMPS['grey'])
        col *= sstep(0.99, 0.9, r)[..., None]
        return np.clip(col, 0, 1)
    return frame


def curtain(kind, n=160):
    """the element rising (a wall of it, or it on a blade): flames climbing, licking up into nothing"""
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    x = (xx + 0.5) / n; y = 1 - (yy + 0.5) / n
    F1, F2 = tfbm(256, 4, 21), tfbm(256, 3, 22)
    side = np.sin(math.pi * x) ** 1.1   # (Noah, Nov 30: "make the edges fade from the center so it's not a hard cut box")

    def frame(i):
        t = i / FRAMES
        warp = samp(F2, x, y * 0.7 - t) - 0.5
        nz = 0.65 * samp(F1, x * 2 + warp * 0.3, y * 1.1 - t * 2) + 0.35 * samp(F1, x * 4 + 0.3, y * 2.2 - t * 3)
        h = np.clip((nz - y * 0.8) * 2.6 + 0.3 * (1 - y), 0, 1.2) * side * sstep(0.0, 0.2, y)
        if kind == 'shock':
            h = h * 0.75 + np.clip((samp(F2, x * 6 + t * 2, y * 0.4) - 0.75) * 6, 0, 1) * side * (1 - y) * 0.8
        return np.clip(ramp(h, RAMPS[kind]), 0, 1)
    return frame


def vortex(n=160):
    """a storm turning: spiral arms wound tight in the middle (grey: tinted per element)"""
    u, v, r, th = grid(n)
    F1 = tfbm(256, 4, 31)

    def frame(i):
        t = i / FRAMES
        arm = samp(F1, th * 3 + np.log(r + 0.05) * 0.9 + t, r * 0.5)
        h = np.clip((arm - 0.42) * 2.5, 0, 1) * sstep(0.05, 0.25, r) * sstep(0.98, 0.7, r) + np.exp(-(r / 0.25) ** 2) * 0.5
        return np.clip(ramp(h, RAMPS['grey']), 0, 1)
    return frame


def tentacles(n=320):
    """(Noah, Nov 30: "instead of having the green outline make the tentacles it spans come out of the book with the tentacles having an
    animation effect") Hermaeus Mora's tentacles rising out of the open book and writhing: five of them, dark green-black and wet, a
    sickly green light sliding along one flank, a hard wet glint, small pale suckers up their inner side - each outline drawn whole at
    twice the size (no seams), lit by its own blurred masks, brought down for clean edges; every sway whole turns per loop, so it loops"""
    from PIL import ImageDraw
    S = n * 2
    rng = np.random.default_rng(91)
    T = [dict(bx=0.5 + (k - 2) * 0.05 + rng.normal(0, 0.01), ang=(k - 2) * 0.2 + rng.normal(0, 0.04), L=0.56 + 0.14 * rng.random(),
              w0=0.05 + 0.018 * rng.random(), cyc=1 + int(rng.integers(0, 2)), ph=rng.random(), amp=0.07 + 0.04 * rng.random(), fr=1.1 + 0.5 * rng.random())
         for k in range(5)]
    T.sort(key=lambda t: -abs(t['ang']))   # (the outer ones behind)

    def frame(i):
        t = i / FRAMES
        col = np.zeros((S, S, 3), np.float32); alpha = np.zeros((S, S), np.float32)
        for tt in T:
            pts, ws = [], []
            m = 60
            for j in range(m + 1):
                q = j / m
                sway = tt['amp'] * q ** 1.3 * math.sin(2 * math.pi * (tt['fr'] * q - tt['cyc'] * t + tt['ph']))
                curl = 0.22 * q ** 2.5 * math.sin(2 * math.pi * (tt['cyc'] * t + tt['ph']))   # (the tip curling over and back)
                a = tt['ang'] + curl
                x = tt['bx'] + math.sin(a) * tt['L'] * q + sway * math.cos(a)
                y = 0.9 - math.cos(a) * tt['L'] * q + sway * math.sin(a) * 0.3
                pts.append((x * S, y * S)); ws.append(tt['w0'] * S * (1 - q) ** 0.9 + 0.003 * S)
            nrm = []
            for j in range(m + 1):
                (x0, y0), (x1, y1) = pts[max(0, j - 1)], pts[min(m, j + 1)]
                dx, dy = x1 - x0, y1 - y0; ln = math.hypot(dx, dy) or 1
                nrm.append((-dy / ln, dx / ln))
            left = [(x + nx * w, y + ny * w) for (x, y), (nx, ny), w in zip(pts, nrm, ws)]
            right = [(x - nx * w, y - ny * w) for (x, y), (nx, ny), w in zip(pts, nrm, ws)]
            flank = [(x + nx * w * 0.2, y + ny * w * 0.2) for (x, y), (nx, ny), w in zip(pts, nrm, ws)]
            glint = [(x + nx * w * 0.62, y + ny * w * 0.62) for (x, y), (nx, ny), w in zip(pts, nrm, ws)]
            mb = Image.new('L', (S, S), 0); ImageDraw.Draw(mb).polygon(left + right[::-1], fill=255)
            ms = Image.new('L', (S, S), 0); ImageDraw.Draw(ms).polygon(left + flank[::-1], fill=255)
            mg = Image.new('L', (S, S), 0); ImageDraw.Draw(mg).line(glint, fill=255, width=max(1, S // 300))
            mk = Image.new('L', (S, S), 0); dk = ImageDraw.Draw(mk)
            for j in range(2, int(m * 0.85), 4):   # (suckers on the inner side, smaller toward the tip)
                (x, y), (nx, ny), w = pts[j], nrm[j], ws[j]
                r = max(1.0, w * 0.26); cx, cy = x - nx * w * 0.5, y - ny * w * 0.5
                dk.ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
            body = gaussian_filter(np.asarray(mb, np.float32) / 255, 0.8)
            sheen = gaussian_filter(np.asarray(ms, np.float32) / 255, S / 160) * body
            gl = gaussian_filter(np.asarray(mg, np.float32) / 255, 1.2) * body
            suck = gaussian_filter(np.asarray(mk, np.float32) / 255, 1.0) * body
            shade = np.clip(1.0 - 0.55 * (1 - sheen), 0, 1)   # (the far flank in shadow)
            c = np.array([0.05, 0.09, 0.06]) * shade[..., None] + np.array([0.16, 0.42, 0.2]) * sheen[..., None] * 0.9
            c = c * (1 - suck[..., None] * 0.7) + np.array([0.42, 0.48, 0.36]) * suck[..., None] * 0.7
            c = c + np.array([0.55, 0.9, 0.6]) * gl[..., None] * 0.7
            col = col * (1 - body[..., None]) + c * body[..., None]
            alpha = np.maximum(alpha, body)
        col = col + np.array([0.05, 0.09, 0.06]) * (1 - alpha[..., None])   # (no pale fringe: the clear parts carry the tentacles' dark)
        out = np.dstack([col, alpha])
        return np.asarray(Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8), 'RGBA').resize((n, n), Image.LANCZOS), np.float32) / 255
    return frame

# ================================================================== (Nov 30) the 4K surfaces the 3D models wear
# (Noah, Nov 30: "The models textures needs to be 4k 3D 360 degrees" - his pick: real 3D shapes) one sheet per element, 4096 x 2048,
# tiling both ways (so it wraps a sphere's round and slides forever): what the element's matter looks like up close - a fire's
# turbulent lava-light, frost's crazed crystal, lightning's plasma filaments, the sun's granules, arcane flow, a soul's wisps
SW, SH = 4096, 2048


def wfbm(h, w, seed, scales, gains=None):
    """fbm that wraps: white noise filtered (FFT) at each size in px, summed, 0..1"""
    rng = np.random.default_rng(seed)
    fy = np.fft.fftfreq(h)[:, None].astype(np.float32); fx = np.fft.rfftfreq(w)[None, :].astype(np.float32)
    acc = np.zeros((h, w), np.float32)
    for i, px in enumerate(scales):
        a = (gains or [0.5 ** i for i in range(len(scales))])[i]
        f = np.fft.rfft2(rng.standard_normal((h, w)).astype(np.float32))
        acc += a * np.fft.irfft2(f * np.exp(-2 * (np.pi * px) ** 2 * (fx ** 2 + fy ** 2)), s=(h, w)).astype(np.float32) * px
    acc -= acc.min(); return acc / max(acc.max(), 1e-6)


def warp(F, dx, dy):
    h, w = F.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    return map_coordinates(F, [yy + dy, xx + dx], order=1, mode='grid-wrap').astype(np.float32)


def cells(h, w, n, seed):
    """worley that wraps: (F1, F2) distances in px to n scattered points (periodic)"""
    from scipy.spatial import cKDTree
    rng = np.random.default_rng(seed)
    pts = rng.random((n, 2)) * [h, w]
    T = cKDTree(pts, boxsize=[h, w])
    yy, xx = np.mgrid[0:h, 0:w]
    d, _ = T.query(np.stack([yy.ravel() + 0.5, xx.ravel() + 0.5], 1) % [h, w], k=2, workers=-1)
    return d[:, 0].reshape(h, w).astype(np.float32), d[:, 1].reshape(h, w).astype(np.float32)


def surface(kind, h=SH, w=SW):
    if kind == 'fire':
        a = wfbm(h, w, 1, [220, 110, 55, 27, 13, 6]); b = wfbm(h, w, 2, [180, 90, 45, 22])
        f = warp(a, (b - 0.5) * 260, (wfbm(h, w, 3, [160, 80, 40]) - 0.5) * 260)
        t = np.abs(wfbm(h, w, 4, [70, 35, 17, 8]) - 0.5) * 2          # (turbulence: the dark veins between flames)
        fine = wfbm(h, w, 5, [9, 4.5, 2.2])                            # (the flicker within each flame, sharp at 4K)
        hgt = np.clip(f * 1.3 - 0.08 - 0.32 * (1 - t) ** 3, 0, None) * (0.72 + 0.56 * fine)
        return ramp(sstep(0.04, 0.92, hgt) * 1.05, RAMPS['fire'])
    if kind == 'frost':
        F1, F2 = cells(h, w, 900, 5)
        crack = np.exp(-((F2 - F1) / 3.2) ** 2)                        # (the crazing: thin bright edges between ice cells)
        F1b, F2b = cells(h, w, 5200, 6)
        fine = np.exp(-((F2b - F1b) / 1.6) ** 2) * 0.55
        mist = wfbm(h, w, 7, [260, 130, 65, 32, 16])
        hgt = 0.18 + mist * 0.45 + crack * 0.55 + fine * 0.35
        return ramp(np.clip(hgt, 0, 1.15), RAMPS['frost'])
    if kind == 'shock':
        acc = np.zeros((h, w), np.float32)
        for i, (sz, k) in enumerate(((240, 1.0), (120, 0.8), (60, 0.55), (30, 0.4))):
            n = wfbm(h, w, 10 + i, [sz, sz / 2, sz / 4])
            n = warp(n, (wfbm(h, w, 20 + i, [sz * 1.5]) - 0.5) * sz * 1.4, 0)
            acc += k * np.exp(-((n - 0.5) / (0.012 + 0.006 * i)) ** 2)   # (a filament where the field crosses its middle)
        base = wfbm(h, w, 30, [300, 150, 75]) * 0.3
        return ramp(np.clip(base + acc * 0.85, 0, 1.15), RAMPS['shock'])
    if kind == 'sun':
        F1, F2 = cells(h, w, 9000, 40)
        lane = np.exp(-((F2 - F1) / 5.0) ** 2)                         # (granules: bright cells, dark lanes between)
        dome = np.clip(1 - F1 / (F2 + 1e-3), 0, 1) ** 0.6
        big = wfbm(h, w, 41, [300, 150, 75, 37]); fine = wfbm(h, w, 42, [6, 3])
        hgt = 0.22 + dome * 0.38 * (1 - 0.75 * lane) + big * 0.42 + fine * 0.12
        return ramp(np.clip(hgt, 0, 1.15), RAMPS['sun'])
    if kind == 'arcane':
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        wv = wfbm(h, w, 50, [250, 125, 62]); wv2 = wfbm(h, w, 51, [200, 100])
        ph = (xx / w * 16 + yy / h * 8) * 2 * np.pi + (wv - 0.5) * 48 + (wv2 - 0.5) * 20
        ph2 = (xx / w * -10 + yy / h * 14) * 2 * np.pi + (wfbm(h, w, 53, [220, 110]) - 0.5) * 40
        bands = (0.5 + 0.5 * np.cos(ph)) ** 8 + 0.6 * (0.5 + 0.5 * np.cos(ph2)) ** 14   # (streams of light, crossing and curling)
        hgt = 0.12 + bands * 0.7 + wfbm(h, w, 52, [80, 40, 20, 10, 5]) * 0.32
        return ramp(np.clip(hgt, 0, 1.15), RAMPS['arcane'])
    # soul (grey: each family colours it)
    a = wfbm(h, w, 60, [160, 80, 40, 20, 10, 5])
    f = warp(a, (wfbm(h, w, 61, [200, 100, 50]) - 0.5) * 420, (wfbm(h, w, 62, [200, 100, 50]) - 0.5) * 420)
    g = warp(wfbm(h, w, 63, [60, 30, 15, 7]), (f - 0.5) * 160, (f - 0.5) * 60)
    wisp = sstep(0.35, 0.8, f) ** 1.2 * (0.55 + 0.6 * g) + 0.2 * f
    return ramp(np.clip(wisp, 0, 1.15), RAMPS['grey'])


SURFACES = ('fire', 'frost', 'shock', 'sun', 'arcane', 'soul')


def surfaces(names=None):
    for k in (names or SURFACES):
        img = surface(k)
        write_dds(img, TEX / f'surf_{k}.dds')
        WORK.mkdir(parents=True, exist_ok=True)
        Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).resize((1024, 512), Image.LANCZOS).save(WORK / f'surf_{k}.png')
        print('surf', k)


ATLASES = {f'orb_{k}': (lambda k=k: orb(k), 320) for k in ('fire', 'frost', 'shock', 'sun', 'arcane', 'soul')}   # (120 frames each: 320 px a frame)
ATLASES.update({f'rise_{k}': (lambda k=k: curtain(k), 160) for k in ('fire', 'frost', 'shock', 'sun', 'arcane')})
ATLASES['vortex'] = (vortex, 160)
ATLASES['tentacles'] = (lambda: tentacles(), 320)   # (the Grasp of Apocrypha's: alpha, not added light)


def write_dds(arr, path):
    """DXT1 (DXT5 with alpha) with its full mip chain (as tools/assets.py)"""
    fmt = 'DXT5' if arr.shape[-1] == 4 else 'DXT1'
    im = Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8), 'RGBA' if fmt == 'DXT5' else 'RGB').convert('RGBA')
    levels, cur = [], im
    while True:
        levels.append(cur)
        if min(cur.size) <= 4: break
        cur = cur.resize((max(4, cur.size[0] // 2), max(4, cur.size[1] // 2)), Image.BOX)
    payload = b''
    for lv in levels:
        b = io.BytesIO(); lv.save(b, format='DDS', pixel_format=fmt); payload += b.getvalue()[128:]
    b = io.BytesIO(); levels[0].save(b, format='DDS', pixel_format=fmt); head = bytearray(b.getvalue()[:128])
    struct.pack_into('<I', head, 8, struct.unpack_from('<I', head, 8)[0] | 0x20000)
    struct.pack_into('<I', head, 28, len(levels))
    struct.pack_into('<I', head, 108, struct.unpack_from('<I', head, 108)[0] | 0x400008)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(bytes(head) + payload)


def atlas(name):
    make, cell = ATLASES[name]
    f = make()
    A = None
    for i in range(FRAMES):
        fr = f(i)
        if A is None: A = np.zeros((ROWS * cell, COLS * cell, fr.shape[-1]), np.float32)
        r, c = divmod(i, COLS)
        A[r * cell:(r + 1) * cell, c * cell:(c + 1) * cell] = fr
    write_dds(A, TEX / f'{name}.dds')
    WORK.mkdir(parents=True, exist_ok=True)
    Image.fromarray((A * 255).astype(np.uint8)).resize((COLS * 64, ROWS * 64), Image.LANCZOS).save(WORK / f'{name}.png')
    print(name, A.shape[1], 'x', A.shape[0])


# ================================================================== the models: one per ladder and rung
GLOW = 'CurseOfAlduin\\alchemist\\gauntlet_fx_glow.dds'
MOTES = 'CurseOfAlduin\\alchemist\\gauntlet_fx_motes.dds'
SWIRL = 'CurseOfAlduin\\alchemist\\gauntlet_fx_swirl.dds'
TINT = {'fire': (1.0, 0.45, 0.1), 'frost': (0.45, 0.75, 1.0), 'shock': (0.62, 0.55, 1.0), 'sun': (1.0, 0.8, 0.4), 'arcane': (0.4, 0.62, 1.0),
        'blood': (0.4, 0.62, 1.0), 'poison': (0.55, 1.0, 0.4)}
# (his pick: the conjurations a soul orb, each family its own colour)
FAMILY = {'beasts': (1.0, 0.62, 0.28), 'dead': (0.55, 1.0, 0.72), 'daedra': (1.0, 0.28, 0.22), 'dwemer': (1.0, 0.8, 0.42), 'wild': (0.52, 1.0, 0.36),
          'atronachs': (0.85, 0.52, 1.0), 'ash': (0.95, 0.5, 0.36), 'night': (0.62, 0.36, 1.0), 'wrath': (0.45, 0.92, 1.0)}
ORB_EL = {'blood': 'arcane'}   # (the ladders whose id says blood are the Arcane ones now)


def tex(name): return f'CurseOfAlduin\\spellmenu\\{name}.dds'


class Job:
    """an fxwrite job and the same layers for the doc's viewer"""
    def __init__(self): self.L, self.spec = [], []
    def card(self, name, t, hs, col, sc, flip=True, phase=0.0, at=(0, 0, 0), mirror=False, alpha=False):
        extra = f' flip={COLS}x{ROWS} fps={FPS} phase={phase:.3f}' if flip else ''
        self.L.append(f'shape {name} tex={t} color={col[0]:.3f},{col[1]:.3f},{col[2]:.3f},1 scale={sc:.3f} blend={"alpha" if alpha else "add"} billboard=1 at={at[0]:.3f},{at[1]:.3f},{at[2]:.3f}{extra}')
        cu, cv = (1 / COLS, 1 / ROWS) if flip else (1, 1)
        quad = ((-hs, hs, 0, 0), (hs, hs, cu, 0), (hs, -hs, cu, cv), (-hs, -hs, 0, cv))
        for X, Y, uu, vv in quad:
            if mirror: uu, vv = cu - uu, cv - vv
            self.L.append(f'v {X:.3f} {Y:.3f} 0 {uu:.5f} {vv:.5f} 1 1 1 1')
        self.L += ['t 0 1 2', 't 0 2 3']
        self.spec.append(dict(k='card', tex=t.split('\\')[-1][:-4], hs=hs, col=col, sc=sc, flip=flip, phase=phase, at=at, mirror=mirror, alpha=alpha))
    def mesh(self, name, opts, V, UV, F, A=None, spec=None, N=None):
        self.L.append(f'shape {name} {opts}')
        for i in range(len(V)):
            a = 1.0 if A is None else A[i]
            self.L.append(f'v {V[i][0]:.3f} {V[i][1]:.3f} {V[i][2]:.3f} {UV[i][0]:.5f} {UV[i][1]:.5f} 1 1 1 {a:.3f}')
            if N is not None: self.L.append(f'n {N[i][0]:.4f} {N[i][1]:.4f} {N[i][2]:.4f}')
        self.L += [f't {a} {b} {c}' for a, b, c in F]
        if spec: self.spec.append(spec)
    def sphere(self, name, el, col, sc, R, at=(0, 0, 0), mode='falloff', us=0.0, vs=0.0, ru=1, rv=1.0, tip=0.0, nu=40, nv=24, single=False):
        """(Nov 30, his pick: real 3D shapes) a ball of the element's matter: a sphere wearing its 4K surface, the surface sliding
        round it (us / vs: one whole turn in that many seconds), soft at its edge (falloff) or bright only at its edge (rim: the
        glow round it); tip > 0 draws its top up into a flame's point that much past the round"""
        V, UV, F, N = [], [], [], []
        for i in range(nv + 1):
            th = math.pi * i / nv                       # (0 at the top)
            for j in range(nu + 1):
                ph = 2 * math.pi * j / nu
                nx, ny, nz = math.sin(th) * math.cos(ph), math.sin(th) * math.sin(ph), math.cos(th)
                k = 1.0 + tip * max(0.0, nz) ** 3
                sq = 1.0 - 0.35 * tip * max(0.0, nz) ** 2   # (a flame narrows as it rises)
                V.append((at[0] + R * nx * sq, at[1] + R * ny * sq, at[2] + R * nz * k)); N.append((nx, ny, nz)); UV.append((j / nu * ru, i / nv * rv))
        for i in range(nv):
            for j in range(nu):
                a = i * (nu + 1) + j; b = a + 1; c = a + nu + 1; d = c + 1
                F += [(a, c, b), (b, c, d)]
        opt = f'tex={tex("surf_" + el)} color={col[0]:.3f},{col[1]:.3f},{col[2]:.3f},1 scale={sc:.3f} blend=add'
        if mode: opt += f' {mode}=1'
        if single: opt += ' single=1'   # (its front alone: the far side of a ball of light doesn't add again through it)
        if us: opt += f' uscroll={us}'
        if vs: opt += f' vscroll={vs}'
        self.mesh(name, opt, V, UV, F, None, dict(k='sphere', el=el, col=col, sc=sc, R=R, at=at, mode=mode, us=us, vs=vs, ru=ru, rv=rv, tip=tip, single=single), N)
    def band(self, name, el, col, sc, rad, w, tilt, at=(0, 0, 0), us=6.0, nu=64):
        """a band of the element's matter circling it, tilted: a flat ring, bright in its middle, fading to both edges"""
        V, UV, F, A = [], [], [], []
        ct, st = math.cos(tilt), math.sin(tilt)
        for j in range(nu + 1):
            ph = 2 * math.pi * j / nu
            for q, (rr, al) in enumerate(((rad - w, 0.0), (rad, 1.0), (rad + w, 0.0))):
                x, y = rr * math.cos(ph), rr * math.sin(ph)
                V.append((at[0] + x, at[1] + y * ct, at[2] + y * st)); UV.append((j / nu * 6, q * 0.08)); A.append(al)
        for j in range(nu):
            for q in range(2):
                a = j * 3 + q; b = a + 3
                F += [(a, b, a + 1), (a + 1, b, b + 1)]
        self.mesh(name, f'tex={tex("surf_" + el)} color={col[0]:.3f},{col[1]:.3f},{col[2]:.3f},1 scale={sc:.3f} blend=add uscroll={us}', V, UV, F, A,
                  dict(k='band', el=el, col=col, sc=sc, rad=rad, w=w, tilt=tilt, at=at, us=us))
    def sleeve(self, name, t, col, sc, z0, z1, r0, r1, us, vs, nu=24, nv=10):
        """motes drifting round it: an open sleeve along Z, faded at both ends, its texture sliding"""
        V, UV, A, F = [], [], [], []
        for i in range(nv + 1):
            q = i / nv; z = z0 + (z1 - z0) * q; r = r0 + (r1 - r0) * q
            for j in range(nu + 1):
                a = 2 * math.pi * j / nu
                V.append((r * math.cos(a), r * math.sin(a), z)); UV.append((j / nu * 2, q)); A.append(math.sin(math.pi * q) ** 1.2)
        for i in range(nv):
            for j in range(nu):
                a = i * (nu + 1) + j; b = a + 1; c = a + nu + 1; d = c + 1
                F += [(a, c, b), (b, c, d)]
        self.mesh(name, f'tex={t} color={col[0]:.3f},{col[1]:.3f},{col[2]:.3f},1 scale={sc:.3f} blend=add uscroll={us} vscroll={vs}', V, UV, F, A,
                  dict(k='sleeve', tex=t.split('\\')[-1][:-4], col=col, sc=sc, z=(z0, z1), r=(r0, r1), us=us, vs=vs))
    def ring(self, name, t, col, sc, rad, z0, z1, segs=4, rad2=None, rows=None, mode=''):
        """a wall of the element all the way round: segments of a cylinder (or a cone, narrowing to rad2), each one cell of the
        rising flipbook"""
        V, UV, F, A = [], [], [], []
        per = 6
        rad2 = rad if rad2 is None else rad2
        rows = rows or ((0.0, 0.0), (0.12, 0.55), (0.3, 1.0), (1.0, 1.0))   # (up the wall, and how much shows: its foot fading out, no hard line)
        for sgm in range(segs):
            base = len(V)
            for j in range(per + 1):
                a = 2 * math.pi * (sgm + j / per) / segs
                for q, al in rows:
                    rr = rad + (rad2 - rad) * q
                    V.append((rr * math.cos(a), rr * math.sin(a), z0 + (z1 - z0) * q)); UV.append((j / per / COLS, (1 - q) / ROWS)); A.append(al)
            nr = len(rows)
            for j in range(per):
                for k in range(nr - 1):
                    a = base + j * nr + k; b = a + nr
                    F += [(a, b, a + 1), (a + 1, b, b + 1)]
        self.mesh(name, f'tex={t} color={col[0]:.3f},{col[1]:.3f},{col[2]:.3f},1 scale={sc:.3f} blend=add single=0 flip={COLS}x{ROWS} fps={FPS} phase=0' + (f' {mode}=1' if mode else ''), V, UV, F, A,
                  dict(k='ring', tex=t.split('\\')[-1][:-4], col=col, sc=sc, rad=rad, rad2=rad2, rows=rows, mode=mode, z=(z0, z1), segs=segs),
                  [(math.cos(2 * math.pi * (i // (len(rows) * (per + 1)) + (i // len(rows)) % (per + 1) / per) / segs), math.sin(2 * math.pi * (i // (len(rows) * (per + 1)) + (i // len(rows)) % (per + 1) / per) / segs), 0.0) for i in range(len(V))] if mode else None)
    def blade(self, name, t, col, sc, z0, z1, w, phase=0.0):
        """the element in a blade's shape: two crossed sheets, the rising flipbook climbing from hilt to point"""
        V, UV, F, A = [], [], [], []
        n = 16
        for plane in (0, 1):
            base = len(V)
            for i in range(n + 1):
                q = i / n; z = z0 + (z1 - z0) * q
                # (Noah, Nov 30: "round the bottom of the flame along the element orb so it's not a hard cut line") its foot rounded
                # round the hilt's orb and fading into it
                foot = math.sqrt(max(0.0, 1 - (1 - min(q, 0.18) / 0.18) ** 2))
                hw = w * (1.0 if q < 0.7 else (1 - q) / 0.3) ** 0.8 * (0.35 + 0.65 * foot)
                for side, uu in ((-1, 0.0), (1, 1 / COLS)):
                    x = side * hw
                    V.append((x, 0, z) if plane == 0 else (0, x, z)); UV.append((uu, (1 - q) / ROWS)); A.append(min(1.0, q / 0.2) ** 1.5)
            for i in range(n):
                a = base + 2 * i; F += [(a, a + 2, a + 1), (a + 1, a + 2, a + 3)]
        self.mesh(name, f'tex={t} color={col[0]:.3f},{col[1]:.3f},{col[2]:.3f},1 scale={sc:.3f} blend=add flip={COLS}x{ROWS} fps={FPS} phase={phase}', V, UV, F, A,
                  dict(k='blade', tex=t.split('\\')[-1][:-4], col=col, sc=sc, z=(z0, z1), w=w, phase=phase))


def ladders():
    rows = json.loads((ROOT / 'sheets' / 'coffer_spells.json').read_text())['rows']
    out = {}
    for r in rows:
        out.setdefault(r['ladder'], []).append(r)
    return {k: sorted(v, key=lambda r: r['rung']) for k, v in out.items()}


def orb3d(J, el, col, k, R, at=(0, 0, 0), name='', flames=None):
    """(Nov 30, his pick: real 3D shapes) the element's ball, solid from every side as the menu turns it: its core (its matter
    boiling - two layers of the 4K surface sliding different ways through each other), a corona shell bright at its edge, and
    for fire and the sun flames licking up off it; each rung brighter, with more round it"""
    w = (1, 1, 1)
    J.sphere(name + 'Core', el, col if el == 'soul' else w, 0.62 + 0.07 * (k - 1), R, at, 'falloff', us=9, vs=13, single=True)
    J.sphere(name + 'Boil', el, col if el == 'soul' else w, 0.32, R * 1.03, at, 'falloff', us=-6.5, vs=-17, ru=2, rv=1.3, single=True)
    J.sphere(name + 'Corona', el, col, 0.5 + 0.06 * k, R * 1.24, at, 'rim', us=-11, vs=7)
    if (flames if flames is not None else el in ('fire', 'sun')):
        # (flames licking up off it all the way round: a cone of the rising flipbook narrowing above the ball, its foot inside it,
        # faded at both ends and at its sides so it reads as fire from every side, not a shape)
        J.ring(name + 'Flames', tex('rise_' + el), w, 0.55 + 0.1 * k, R * 0.95, at[2] - R * 0.3, at[2] + R * (2.1 + 0.15 * k), 5,
               rad2=R * 0.2, rows=((0.0, 0.0), (0.18, 1.0), (0.6, 0.75), (1.0, 0.0)), mode='falloff')


def design(ladder, r):
    """the model for one rung of one ladder: (its layers, as a Job) - (Nov 30, his pick) real 3D shapes, turning whole with the menu"""
    cls, fam = ladder.split('_', 1)
    k = r['rung']; g = 1 + 0.16 * (k - 1)         # (each rung a sixth bigger, and brighter)
    hs = 17.0 * g
    el = ORB_EL.get(r['element'], r['element'])
    J = Job()
    if cls == 'summoner':
        c = FAMILY[fam]
        J.card('Glow', GLOW, hs * 1.6, c, 0.3 + 0.07 * k, flip=False)
        orb3d(J, 'soul', c, k, hs * 0.42)
        if k >= 3: J.sleeve('Wisps', MOTES, c, 0.6 + 0.15 * (k - 3), -hs * 0.7, hs * 0.8, hs * 0.55, hs * 0.75, 6, -9)
        if k >= 2: J.band('Halo', 'soul', c, 0.7, hs * 0.72, hs * 0.07, 1.1, us=7)
        if k >= 4: J.band('Halo2', 'soul', c, 0.55, hs * 0.8, hs * 0.06, -0.6, us=-9)
    elif fam == 'walls':
        c = TINT[el]
        J.card('Glow', GLOW, hs * 1.6, c, 0.3 + 0.08 * k, flip=False)
        J.ring('Wall', tex('rise_' + el), (1, 1, 1), 1.0 + 0.1 * (k - 1), hs * 0.7, -hs * 0.7, hs * 0.9, 4 + (k >= 3) * 2)
        orb3d(J, el, c, k, hs * 0.22, (0, 0, -hs * 0.2))
        if k >= 3: J.sleeve('Embers', MOTES, c, 0.7, -hs * 0.6, hs * 1.1, hs * 0.55, hs * 0.8, 4, -12)
    elif fam == 'storms':
        c = TINT[el]
        J.card('Glow', GLOW, hs * 1.7, c, 0.3 + 0.08 * k, flip=False)
        J.band('Spiral', el, c, 0.9 + 0.1 * k, hs * 0.75, hs * 0.22, 0.25, (0, 0, -hs * 0.35), us=3)
        J.band('Spiral2', el, c, 0.7, hs * 0.55, hs * 0.16, -0.2, (0, 0, hs * 0.2), us=-2.5)
        orb3d(J, el, c, k, hs * 0.26, flames=False)
        J.sleeve('Funnel', SWIRL, c, 0.55 + 0.1 * k, -hs * 0.8, hs * 0.9, hs * 0.2, hs * 0.95, 9, -3)
        if k >= 3: J.sleeve('Debris', MOTES, c, 0.6, -hs * 0.7, hs * 1.0, hs * 0.5, hs * 1.05, 12, -6)
    elif cls == 'spellsword':
        # (Noah, Nov 30: "For the touch spells move the flame part lower so it's aligned with the orb") the blade of the element
        # now rises straight out of the orb at its foot - its first flames start inside the ball, not above it
        c = TINT[el]
        L = hs * 1.25; hz = -L * 0.55; Rh = hs * 0.2
        J.card('Glow', GLOW, hs * 1.3, c, 0.3 + 0.07 * k, flip=False)
        J.blade('Blade', tex('rise_' + el), (1, 1, 1), 1.0 + 0.12 * (k - 1), hz - Rh * 0.9, L * 1.05, hs * 0.22)
        J.blade('Edge', tex('rise_' + el), (1, 1, 1), 0.6, hz - Rh * 0.8, L * 1.0, hs * 0.09, phase=0.9)
        orb3d(J, el, c, k, Rh, (0, 0, hz), flames=False)
        if k >= 2: J.sleeve('Motes', MOTES, c, 0.55 + 0.15 * (k - 2), hz, L * 1.0, hs * 0.2, hs * 0.3, 3, -10)
    else:   # destruction orbs
        c = TINT[el]
        J.card('Glow', GLOW, hs * 1.75, c, 0.32 + 0.08 * k, flip=False)
        orb3d(J, el, c, k, hs * 0.42)
        if k >= 3: J.sleeve('Embers', MOTES, c, 0.65 + 0.15 * (k - 3), -hs * 0.7, hs * 0.9, hs * 0.5, hs * 0.7, 5, -14)
        if k >= 2: J.band('Band', el, c, 0.75, hs * 0.66, hs * 0.06, 1.2, us=6)
        if k >= 4: J.band('Band2', el, c, 0.6, hs * 0.74, hs * 0.05, -0.5, us=-8)
    return J


def build(name, J, base=None):
    WORK.mkdir(parents=True, exist_ok=True); MESH.mkdir(parents=True, exist_ok=True)
    out = MESH / f'{name}.nif'
    job = [f'out {out}'] + ([f'base {base}'] if base else []) + J.L
    (WORK / f'{name}.job').write_text('\n'.join(job) + '\n')
    r = subprocess.run([str(TOOLS / 'fxwrite'), str(WORK / f'{name}.job')], capture_output=True, text=True)
    if r.returncode: raise SystemExit(f'{name}: fxwrite failed {r.stderr[-400:]}')
    return out


def models():
    specs = {}
    for ladder, rows in ladders().items():
        for r in rows:
            name = f"{ladder}_{r['rung']}"
            J = design(ladder, r)
            build(name, J)
            specs[name] = dict(spell=r['name'], ladder=r['ladderLabel'], cls=ladder.split('_')[0], rung=r['rung'], rungs=r['rungs'], layers=J.spec)
    # (the Grasp of Apocrypha - Noah, Nov 30: "remove the white circle above the book and instead of having the green outline make the
    # tentacles it spans come out of the book with the tentacles having an animation effect") the book alone (its own glow card taken
    # off), Mora's tentacles rising out of its pages and writhing
    green = (0.45, 1.0, 0.45)
    WORK.mkdir(parents=True, exist_ok=True)
    book = WORK / 'apocrypha_book.nif'
    subprocess.run([str(TOOLS / 'nifdrop'), str(ROOT / 'assets' / 'fx' / 'Meshes' / 'CurseOfAlduin' / 'tablet' / 'apocrypha_r.nif'), str(book), 'BookGlow', 'SpellCircle0', 'SpellCircle1'], check=True, capture_output=True)
    J = Job()
    J.card('Tentacles', tex('tentacles'), 15, (1, 1, 1), 1.0, at=(0.3, -9.5, 4.0 + 15 * 0.72), alpha=True)
    build('apocrypha', J, base=book)
    specs['apocrypha'] = dict(spell='Grasp of Apocrypha', ladder='Tablet', cls='tablet', rung=1, rungs=1, layers=[dict(k='base', key='tab_apocrypha')] + J.spec)
    green = (0.45, 1.0, 0.45)
    # (his pick "Both": the same Green Mist curling round the casting hand while the book is readied - a casting art, its root at the
    # hand's magic node)
    J = Job()
    J.sleeve('Mist', SWIRL, green, 0.55, -3, 9, 3.5, 6, 3, -6, nu=16, nv=8)
    J.sleeve('Mist2', SWIRL, (0.3, 0.8, 0.35), 0.35, -2, 11, 5, 3, -4, -9, nu=16, nv=8)
    J.sleeve('Motes', MOTES, green, 0.55, -2, 10, 3, 5, 5, -12, nu=16, nv=8)
    J.card('Glow', GLOW, 7, green, 0.3, flip=False, at=(0, 0, 3))
    build('apocrypha_hand', J)
    # (the Tester's Kit: a gold arcane orb)
    J = Job()
    J.card('Glow', GLOW, 30, (1.0, 0.8, 0.35), 0.35, flip=False)
    orb3d(J, 'sun', (1.0, 0.85, 0.45), 2, 7.0, flames=False)
    J.band('Band', 'arcane', (1.0, 0.8, 0.4), 0.7, 11, 1.0, 1.1, us=6)
    build('testerkit', J)
    specs['testerkit'] = dict(spell="Tester's Kit", ladder='Test', cls='test', rung=1, rungs=1, layers=J.spec)
    (WORK / 'specs.json').write_text(json.dumps(specs, indent=1))
    print(len(specs), 'models ->', MESH)
    return specs


def doc():
    """the doc's copy: every flipbook small and the shared glow, motes and swirl on one sheet (the artifact holds few files),
    with where each sits, and every model's layers - build/preview/live/spellmenu.jpg and docs/workshop/v2/spellmodels.json
    (docs/workshop/v2/app.js draws them)"""
    out = ROOT / 'build' / 'preview' / 'live'
    out.mkdir(parents=True, exist_ok=True)
    parts = []
    for nm in ATLASES:
        if nm == 'tentacles':   # (alpha: its own png)
            Image.open(TEX / f'{nm}.dds').convert('RGBA').resize((COLS * 96, ROWS * 96), Image.LANCZOS).save(out / 'spellmenu_tentacles.png', optimize=True)
            continue
        parts.append((nm, Image.open(TEX / f'{nm}.dds').convert('RGB').resize((COLS * 96, ROWS * 96), Image.LANCZOS)))
    small = []
    for k, path in (('glow', GLOW), ('motes', MOTES), ('swirl', SWIRL)):
        a = np.asarray(Image.open(ROOT / 'assets' / 'fx' / 'Textures' / path.replace('\\', '/')).convert('RGBA'), np.float32) / 255
        pm = a[..., :3] * a[..., 3:4]   # (the game adds colour times alpha: the doc's copy carries that)
        small.append((k, Image.fromarray((pm * 255).astype(np.uint8)).resize((256, 256), Image.LANCZOS)))
    # (Nov 30: the 3D models' 4K surfaces, at 1024 x 512 here)
    for k in SURFACES:
        parts.append(('surf_' + k, Image.open(TEX / f'surf_{k}.dds').convert('RGB').resize((1024, 512), Image.LANCZOS)))
    W = COLS * 96; H = sum(im.size[1] for _, im in parts) + 256
    sheet = Image.new('RGB', (W, H)); rects = {}
    y = 0
    for nm, im in parts:
        sheet.paste(im, (0, y)); rects[nm] = [0, y, im.size[0], im.size[1]]; y += im.size[1]
    for i, (k, im) in enumerate(small):
        sheet.paste(im, (i * 256, y)); rects['gauntlet_fx_' + k] = [i * 256, y, 256, 256]
    sheet.save(out / 'spellmenu.jpg', quality=86)
    specs = json.loads((WORK / 'specs.json').read_text())
    specs['_atlas'] = rects
    specs['_flip'] = dict(cols=COLS, rows=ROWS, fps=FPS)
    (ROOT / 'docs' / 'workshop' / 'v2' / 'spellmodels.json').write_text(json.dumps(specs, indent=0))   # (the doc's data: data.py reads it)
    print('doc copy ->', out / 'spellmenu.jpg', sheet.size)


if __name__ == '__main__':
    what = sys.argv[1] if len(sys.argv) > 1 else 'atlases'
    if what == 'atlases':
        for nm in (sys.argv[2:] or list(ATLASES)):
            atlas(nm)
    elif what == 'models':
        models()
    elif what == 'doc':
        doc()
