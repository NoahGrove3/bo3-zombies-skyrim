"""(Noah, Dec 7: "I want the weapon models so look like the ones in the images attached as close as possible") every weapon
remade from his reference image (the workshop's Weapons & Effects > Effect references, DB 'refs'), from scratch here - no one
else's mesh, texture or art, only the shapes his pictures show - with the Dragon Priests' weapon kit (tools/priestweapons.py:
its textures, its finish into a nif) and the shapes below that the kit lacked: blades swept along a curve (a scythe's
crescent, an axe's bit), tubes of changing girth along a bent path (a sinuous haft), chains.

As Skyrim's weapons are: the grip at the origin, the head up +Y; built along Z like the kit's and turned in finish().

    python3 tools/refweapons.py [names...]          -> assets/fx/Meshes/CurseOfAlduin/ref/<name>.nif (needs modelconv)
    python3 tools/preview/kitshot.py refweapons:<name> <png>   (a still beside his reference, for his OK first)
"""
import math, pathlib, sys
import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import priestweapons as pw
import gauntlet as g
from throwdagger import Mesh, unit, grid_faces, tileable, height_to_normal
from scipy.ndimage import gaussian_filter

ROOT = g.ROOT
pw.MESHDIR = ROOT / 'assets' / 'fx' / 'Meshes' / 'CurseOfAlduin' / 'ref'
TEXREL = 'CurseOfAlduin\\ref\\'


def _tex_here():
    g.TEXDIR = ROOT / 'assets' / 'fx' / 'Textures' / 'CurseOfAlduin' / 'ref'
    g.TEXREL = TEXREL


# ================================================================== shapes the kit lacked
def bez(P, n):
    """a smooth path through control points (Catmull-Rom), n points"""
    P = np.asarray(P, float)
    P = np.vstack([P[0] * 2 - P[1], P, P[-1] * 2 - P[-2]])
    out = []
    segs = len(P) - 3
    for k in range(n):
        t = k / (n - 1) * segs
        i = min(int(t), segs - 1); u = t - i
        p0, p1, p2, p3 = P[i:i + 4]
        out.append(0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3))
    return np.array(out)


def arclen(P):
    d = np.linalg.norm(np.diff(P, axis=0), axis=1)
    return np.concatenate([[0], np.cumsum(d)])


def sweep_blade(M, mat, spine, edge, thick, normal, name='Blade', nx=21, edge2=False, uv=(0, 1, 0, 1), bevel=0.35):
    """a blade between two curves in one plane: spine (its back) and edge (its keen side), point for point; thick(s) its
    thickness at the spine. The cross-section: a flat-ground slab from the spine, then the bevel to a sharp edge; edge2 -
    sharp on both sides (a lens). normal: the plane's normal (the blade's flat faces look along +-normal). UV: u from the
    spine (0) to the edge (1), v along (0 at the root)."""
    spine = np.asarray(spine, float); edge = np.asarray(edge, float); nrm = unit(np.asarray(normal, float))
    ns = len(spine)
    th = np.broadcast_to(np.asarray(thick, float), (ns,))
    X = np.linspace(0, 1, nx)
    V = np.zeros((2, ns, nx, 3)); UV = np.zeros((ns, nx, 2))
    L = arclen((spine + edge) / 2); L = L / max(L[-1], 1e-6)
    for i in range(ns):
        for j, u in enumerate(X):
            if edge2:
                prof = (1 - abs(2 * u - 1) ** 2.0) ** 0.8
            else:
                prof = (1 - 0.25 * u / (1 - bevel)) if u < 1 - bevel else 0.75 * ((1 - u) / bevel) ** 1.1
                prof = prof * math.sqrt(min(1.0, u / 0.04 + 0.35))
            p = spine[i] + (edge[i] - spine[i]) * u
            for side, sg in ((0, 1), (1, -1)):
                V[side, i, j] = p + nrm * sg * th[i] * 0.5 * prof + nrm * sg * 0.004
            UV[i, j] = (uv[0] + (uv[1] - uv[0]) * u, uv[2] + (uv[3] - uv[2]) * L[i])
    for side in range(2):
        dx = np.gradient(V[side], axis=1); ds = np.gradient(V[side], axis=0)
        n = unit(np.cross(dx, ds))
        want = nrm if side == 0 else -nrm
        n = n * np.where(((n * want).sum(-1, keepdims=True) < 0), -1, 1)
        F = np.array(grid_faces(ns, nx))
        P = V[side].reshape(-1, 3); Nn = n.reshape(-1, 3)
        fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
        flip = (fn * Nn[F].mean(1)).sum(1) < 0
        F[flip] = F[flip][:, [0, 2, 1]]
        M.add(name, mat, P, Nn, UV.reshape(-1, 2), F)
    # the spine's back closed (the edge side meets itself sharp): a strip joining the two faces along j=0, and across the root
    for ring in ([(i, 0) for i in range(ns)], [(0, j) for j in range(nx)]):
        P0 = np.array([V[0][i, j] for i, j in ring]); P1 = np.array([V[1][i, j] for i, j in ring])
        mid = (P0 + P1) / 2
        out = np.array([spine[i] - edge[i] for i, j in ring]) if ring[1][0] else np.array([spine[0] - spine[min(1, ns - 1)]] * len(ring))
        Ne = unit(np.concatenate([out, out]) + 1e-9)
        Pe = np.concatenate([P0, P1]); Ue = np.concatenate([[UV[i, j] for i, j in ring]] * 2)
        m = len(ring); Fe = []
        for k in range(m - 1): Fe += [(k, k + 1, m + k), (k + 1, m + k + 1, m + k)]
        Fe = np.array(Fe)
        fn = np.cross(Pe[Fe[:, 1]] - Pe[Fe[:, 0]], Pe[Fe[:, 2]] - Pe[Fe[:, 0]])
        flip = (fn * Ne[Fe].mean(1)).sum(1) < 0
        Fe[flip] = Fe[flip][:, [0, 2, 1]]
        M.add(name, mat, Pe, Ne, Ue, Fe)


def tube(M, mat, path, r, nseg=14, name='Haft', tile=6.0):
    P, N, UV, F = g.tube(np.asarray(path, float), r, nseg)
    Ln = arclen(np.asarray(path, float))[-1]
    rr = float(np.max(r))
    M.add(name, mat, P, N, UV * [2 * np.pi * rr / tile, Ln / tile], F)


def chain(M, mat, top, down, links, size=0.9, wire=0.16, sway=(0.0, 0.0)):
    """a hanging chain of oval links from top, each turned a quarter to the last"""
    p = np.asarray(top, float); d = unit(np.asarray(down, float))
    for k in range(links):
        c = p + d * size * 1.5 * (k + 0.5) + np.array([sway[0], sway[1], 0]) * (k / max(links, 1)) ** 2
        side = np.array([1.0, 0, 0]) if k % 2 else np.array([0, 1.0, 0])
        V, N, UV, F = pw.torus(c, size * 0.55, wire, side, 16, 8, 1.6, d)
        M.add('Chain', mat, V, N, UV, F)


def chain_path(M, mat, path, size=0.6, wire=0.11):
    """a chain laid along a path (a drape between two points): oval links, each turned a quarter to the last"""
    P = np.asarray(path, float); L = arclen(P)
    step = size * 1.5; k = 0; t = step * 0.5
    while t < L[-1]:
        i = min(np.searchsorted(L, t), len(P) - 1); i0 = max(i - 1, 0)
        c = P[i0] + (P[i] - P[i0]) * ((t - L[i0]) / max(L[i] - L[i0], 1e-6))
        d = unit(P[i] - P[i0] + 1e-9)
        side = unit(np.cross(d, [0, 0, 1.0]) if k % 2 else np.cross(d, np.cross(d, [0, 0, 1.0])) + 1e-9)
        V, N, UV, F = pw.torus(c, size * 0.55, wire, side, 14, 7, 1.6, d)
        M.add('Chain', mat, V, N, UV, F)
        t += step; k += 1


def cone(M, mat, base, d, length, r, nc=10, name='Spike', bend=0.0, bend_dir=(0, 0, 1)):
    """a horn or spike from base along d, curling toward bend_dir by bend (0..1)"""
    d = unit(np.asarray(d, float)); b = unit(np.asarray(bend_dir, float))
    n = 9
    path = []
    for k in range(n):
        s = k / (n - 1)
        path.append(np.asarray(base, float) + d * length * s + b * bend * length * s * s)
    rr = r * (1 - np.linspace(0, 1, n)) ** 0.9 + 0.01
    tube(M, mat, path, rr, nc, name)


# ================================================================== textures
def edge_tex(name, body_rgb, edge_rgb, glow_rgb=None, spine_rgb=None, seed=0, band=0.13, S=2048):
    """a dark blade's sheet for sweep_blade's UV (u 0 at the spine, 1 at the edge; v along): a dark worked body with faint
    smoky layers, a ground bevel along the edge polished bright in the edge colour, a thin bright line down the spine;
    glow_rgb: the edge's light (its glow map), for blades his references show lit along the edge"""
    v, u = (np.mgrid[0:S, 0:S].astype(np.float32) + 0.5) / S
    smoke = tileable(S, S, 1.6, 900 + seed, aniso=(0.3, 1.0))
    fine = tileable(S, S, 0.45, 901 + seed)
    scr = tileable(S, S, 0.25, 902 + seed, aniso=(1.0, 0.04))
    bev = np.clip((u - (1 - band)) / band, 0, 1) ** 1.3
    keen = np.clip((u - (1 - band * 0.28)) / (band * 0.28), 0, 1)
    sp = np.clip(1 - u / 0.035, 0, 1)
    lum = 0.85 + 0.35 * (smoke - 0.5) + 0.1 * (fine - 0.5) - 0.12 * np.clip((scr - 0.6) * 5, 0, 1)
    col = np.array(body_rgb, np.float32) * lum[..., None]
    col = col * (1 - bev[..., None]) + np.array(edge_rgb, np.float32) * (0.55 + 0.45 * keen)[..., None] * bev[..., None]
    if spine_rgb is not None: col = col * (1 - sp[..., None] * 0.8) + np.array(spine_rgb, np.float32) * 0.8 * sp[..., None]
    h = 0.25 * smoke + 0.1 * fine + 0.5 * bev - 0.15 * np.clip((scr - 0.6) * 5, 0, 1)
    spec = np.clip(90 + 140 * bev + 40 * sp + 30 * (smoke - 0.5), 0, 255)
    D = g.save(col, name + '_d.dds')
    nrm = height_to_normal(gaussian_filter(h, 0.8), 6.0)
    N = g.save(np.dstack([nrm, spec]), name + '_n.dds', True)
    G = g.save(np.array(glow_rgb, np.float32) * (keen ** 1.5 + 0.35 * bev)[..., None], name + '_g.dds') if glow_rgb is not None else None
    return D, N, G


# ================================================================== the weapons
def from_ref(pts, head, foot, length):
    """points traced off his reference (image pixels, x right, y down) -> the weapon's frame: the line foot->head turned
    to +Z, scaled so it is `length` long, the foot at z=0 (the grip is placed later by FIT)"""
    pts = np.asarray(pts, float); head = np.asarray(head, float); foot = np.asarray(foot, float)
    d = head - foot; d = np.array([d[0], -d[1]]); sc = length / np.linalg.norm(d)
    a = math.atan2(d[0], d[1])                   # (the angle from straight up, in the picture)
    c, s_ = math.cos(a), math.sin(a)
    q = np.stack([pts[..., 0] - foot[0], -(pts[..., 1] - foot[1])], -1) * sc
    x = q[..., 0] * c - q[..., 1] * s_; z = q[..., 0] * s_ + q[..., 1] * c
    return np.stack([x, np.zeros_like(x), z], -1)


def traced_blade(M, mat, spine_px, edge_px, n, conv, thick, name='Blade', nx=23, bevel=0.35, teeth=None):
    """a blade traced off the reference: its back and its edge each a few points (the root first, both ending at the point);
    teeth (s0, s1, count, depth): a run of hooked notches bitten into the edge between s0 and s1 (depth: of the width)"""
    sp = conv(bez(spine_px, n)); ed = conv(bez(edge_px, n))
    S = np.linspace(0, 1, n)
    if teeth:
        s0, s1, k, dep = teeth
        t = np.clip((S - s0) / (s1 - s0), 0, 1)
        saw = ((t * k) % 1.0) ** 2.2 * ((S > s0) & (S < s1))
        ed = ed + (sp - ed) * (dep * saw)[:, None]
    sweep_blade(M, mat, sp, ed, thick(S) if callable(thick) else thick, (0, 1, 0), name, nx, bevel=bevel)
    return sp, ed


def scythe():
    """(the Shadowflame Scythe - his reference: a black reaper's scythe whose head is a knot of dark thorns; out of it a great
    crescent blade sweeps up and over to a long point, and a second, shorter blade curls down the other way, the two making
    one broken C; their edges catch a cold blue light; chains hang from the head; the haft snakes down in a long S to a
    foot of flanges and a hooked spike. The violet shadowflame is its look (tools/bladefx.py), along those edges)"""
    _tex_here()
    bD, bN, bG = edge_tex('scy2_blade', (20, 20, 30), (150, 185, 245), glow_rgb=(90, 140, 255), spine_rgb=(90, 110, 170), seed=41)
    hD, hN = pw.metal_tex('scy2_haft', (30, 34, 48), rust=0.0, dark=0.75, seed=42)
    cD, cN = pw.metal_tex('scy2_head', (36, 30, 46), rust=0.0, dark=0.8, seed=43)
    M = Mesh()
    HEAD, FOOT = (190, 335), (525, 715)
    conv = lambda P: from_ref(P, HEAD, FOOT, 92.0)
    # the haft: an S from the head down to the foot, ridged, thinning, then the foot's flanges and its hooked spike
    hp_px = bez([(168, 285), (205, 340), (262, 400), (335, 458), (420, 520), (490, 600), (520, 680), (526, 730)], 150)
    hp = conv(hp_px)
    L = arclen(hp); s = L / L[-1]
    r = 2.05 - 0.75 * s + 0.16 * np.clip(np.sin(L * 0.9) * 3 - 2, 0, 1)
    tube(M, 'haft', hp, r, 18, 'Haft')
    # the foot: a collar of three swept flanges, then the spike curling down and back like a small blade
    fc = conv(np.array([[526, 712]]))[0]
    M.add('Foot', 'head', *pw.lathe([(fc[2] - 3.5, 0.0), (fc[2] - 3.5, 1.6), (fc[2] - 1.0, 2.2), (fc[2] + 2.5, 1.5), (fc[2] + 4.0, 1.25)], 18, fc[0], fc[1]))
    for k, (dx, dz) in enumerate(((1, 0.6), (-1, 0.7), (0.15, 0.9))):
        cone(M, 'head', fc + [0, 0, 1.0], (dx, 0.25 * (k - 1), dz), 4.2, 0.65, 8, 'Spike', 0.35, (0, 0, 1))
    traced_blade(M, 'blade', [(528, 735), (520, 780), (500, 820), (478, 852)], [(512, 732), (505, 775), (492, 815), (478, 852)], 40, conv,
                 lambda S: 1.6 * (1 - 0.7 * S), 'FootBlade', 15)
    # the great blade: up and over from the head to its point; its edge (the inner, lower curve) lit blue
    traced_blade(M, 'blade', [(105, 235), (150, 160), (230, 105), (330, 72), (430, 72), (500, 105), (545, 165)],
                 [(165, 268), (205, 215), (262, 172), (340, 140), (420, 128), (490, 140), (545, 165)], 110, conv,
                 lambda S: 2.4 * (1 - 0.7 * S), 'Blade', 25, teeth=(0.14, 0.4, 4, 0.2))
    # the lower blade, curling down the other way
    traced_blade(M, 'blade', [(112, 262), (84, 318), (72, 390), (80, 460), (102, 510), (132, 540)],
                 [(140, 290), (118, 345), (108, 410), (112, 470), (122, 510), (132, 540)], 80, conv,
                 lambda S: 2.0 * (1 - 0.7 * S), 'Blade', 19)
    # the head: a knot of dark thorns and plates where the blades and haft meet, like a beast's skull
    hc = conv(np.array([[150, 268]]))[0]
    d = conv(np.array([[205, 340]]))[0] - hc
    # (a beast's skull of dark plates, traced off the picture: a ridged core from the haft up between the two blades' roots,
    # swept plates layered down both its sides like a dragon's scales, then thorns along its crest)
    core = conv(bez([(205, 352), (178, 300), (152, 255), (132, 215), (122, 180)], 60))
    Lc = arclen(core); sc_ = Lc / Lc[-1]
    tube(M, 'head', core, 4.6 * np.sin(np.pi * np.clip(sc_ * 0.92 + 0.08, 0, 1)) ** 0.6 + 1.2 + 0.35 * (np.sin(Lc * 1.7) > 0.5), 20, 'Head')
    def fin(root, tip, w, th=1.4, bend=0.25):
        r0 = np.asarray(root, float); t0 = np.asarray(tip, float); dv = t0 - r0; nv = np.array([-dv[1], dv[0]]) / (np.hypot(*dv) + 1e-9)
        mid = r0 + dv * 0.5 + nv * np.hypot(*dv) * bend
        sp_ = [r0, mid, t0]; ed_ = [r0 + nv * w, mid + nv * w * 0.55 + dv * 0.05, t0]
        traced_blade(M, 'head', sp_, ed_, 26, conv, lambda S: th * (1 - 0.6 * S), 'Head', 11)
    for root, tip, w in (((128, 196), (92, 172), 12), ((122, 228), (84, 222), 13), ((118, 258), (80, 268), 13), ((128, 288), (92, 312), 12),
                         ((145, 312), (118, 345), 10), ((160, 232), (200, 205), 12), ((172, 258), (215, 240), 13), ((182, 285), (222, 272), 12),
                         ((192, 312), (226, 312), 10)):
        fin(root, tip, w)
    rng = np.random.default_rng(7)
    for px, dd, ln in (((120, 150), (-0.2, 1.0), 6.5), ((108, 182), (-0.8, 0.6), 4.5), ((96, 222), (-1.0, 0.3), 4.0), ((92, 262), (-1.0, -0.1), 3.5),
                       ((200, 215), (0.6, 0.7), 4.0), ((222, 238), (0.9, 0.2), 4.5), ((210, 268), (0.9, -0.1), 4.0), ((175, 330), (-0.5, -0.5), 3.5),
                       ((218, 352), (0.9, 0.5), 4.0), ((120, 312), (-0.8, -0.6), 3.0), ((150, 320), (-0.4, -0.9), 3.0), ((185, 190), (0.3, 1.0), 4.5)):
        b0 = conv(np.array([px]))[0]
        dv = conv(np.array([[px[0] + dd[0] * 10, px[1] - dd[1] * 10]]))[0] - b0
        cone(M, 'head', b0 - unit(dv) * 1.5, dv, ln * 1.3, 1.0, 8, 'Spike', 0.35, (0, 0, -1) if dd[1] < 0 else (0, 0, 1))
    # the chains: two runs hanging from the head, looping down past the haft
    c0 = conv(np.array([[132, 338]]))[0]; c1 = conv(np.array([[170, 350]]))[0]
    chain(M, 'haft', c0 + [0, 1.2, 0], (0.25, 0.1, -1), 12, 0.85, 0.15, (2.4, 0.4))
    chain(M, 'haft', c1 + [0, -1.2, 0], (0.35, -0.1, -1), 9, 0.85, 0.15, (1.6, -0.3))
    mats = {'blade': f'diffuse={bD} normal={bN} glow={bG} emit=0.55,0.7,1 emitmult=1.4 spec=1.6 gloss=110 alpha=0 doublesided=0',
            'haft': f'diffuse={hD} normal={hN} spec=0.8 gloss=45 alpha=0 doublesided=0',
            'head': f'diffuse={cD} normal={cN} spec=0.9 gloss=55 alpha=0 doublesided=0'}
    return pw.finish(M, 'shadowflame_scythe', mats, None, 'WeaponBack')


def braid(S=2048, n=8):
    """a tiling woven-cord pattern (0..1, the grooves high) for an etched gold binding"""
    v, u = (np.mgrid[0:S, 0:S].astype(np.float32) + 0.5) / S
    a = np.abs(np.sin((u + v) * n * np.pi)); b = np.abs(np.sin((u - v) * n * np.pi))
    over = ((np.floor((u + v) * n) + np.floor((u - v) * n)) % 2) > 0
    groove = np.where(over, 1 - a, 1 - b) ** 6
    return np.clip(groove * 1.4, 0, 1)


def nebula_tex(name, seed=0, S=1024):
    """the floating sphere's glass: near-black depths with violet and blue nebula drifting in it and pin-point stars"""
    a = tileable(S, S, 1.2, 950 + seed); b = tileable(S, S, 0.6, 951 + seed); c = tileable(S, S, 2.0, 952 + seed, aniso=(0.4, 1.0))
    neb = np.clip((a - 0.45) * 2.2, 0, 1) * (0.6 + 0.4 * c)
    col = np.array([6, 5, 14], np.float32) + np.array([120, 50, 200], np.float32) * neb[..., None] * 0.7 + np.array([40, 70, 210], np.float32) * np.clip((b - 0.55) * 3, 0, 1)[..., None] * 0.5
    st = (np.random.default_rng(953 + seed).random((S, S)) > 0.9975).astype(np.float32)
    st = gaussian_filter(st, 0.8) * 9
    col = col + np.array([255, 240, 255], np.float32) * np.clip(st, 0, 1)[..., None]
    D = g.save(col, name + '_d.dds')
    G = g.save(col * 0.8, name + '_g.dds')
    N = g.save(np.dstack([np.full((S, S, 3), (128, 128, 255), np.float32), np.full((S, S), 250, np.float32)]), name + '_n.dds', True)
    return D, N, G


def singularity():
    """(the Void Quarterstaff, now his reference's Singularity, one head - Dec 7: "One head, as the reference") a long slender
    staff: its lower half bound in gold cord between dark collars, its upper half dark blued steel, ending in an open
    two-pronged cap; above the cap, held in nothing, a sphere of dark glass with a nebula turning in it; beyond the sphere a
    long thin spear-point of void glass. The white streak and the ring of light round the sphere in his picture are its look"""
    _tex_here()
    sD, sN = pw.metal_tex('sing_steel', (40, 42, 58), dark=0.6, seed=51)
    gD, gN = pw.metal_tex('sing_gold', (178, 140, 62), dark=0.4, etch=braid(), seed=52)
    nD, nN, nG = nebula_tex('sing_void', 53)
    tD, tN, tG = edge_tex('sing_tip', (70, 60, 110), (225, 215, 255), glow_rgb=(170, 140, 255), spine_rgb=(160, 140, 230), seed=54)
    M = Mesh()
    # the butt: a dark cap with a gold ring; dark steel to a third of the way up, then the gold cord, then dark again to the cap
    R0 = 1.4
    M.add('Butt', 'steel', *pw.lathe([(0.0, 0.0), (0.0, R0 * 0.75), (0.6, R0 * 1.08), (2.6, R0 * 1.12), (3.2, R0)], 22))
    M.add('Ring', 'gold', *pw.lathe([(3.2, R0), (3.4, R0 * 1.18), (4.3, R0 * 1.18), (4.5, R0)], 22))
    M.add('Shaft', 'steel', *pw.lathe([(4.5, R0), (40.0, R0 * 0.98)], 22))
    M.add('Cord', 'gold', *pw.lathe([(40.0, R0 * 1.02), (40.4, R0 * 1.06), (88.0, R0 * 1.04), (88.4, R0)], 24, uvs=(1.0, 9.0, 0, 0)))
    for z in (40.0, 88.2):
        M.add('Collar', 'steel', *pw.lathe([(z - 0.7, R0), (z - 0.5, R0 * 1.22), (z + 0.6, R0 * 1.22), (z + 0.8, R0)], 22))
    M.add('Shaft', 'steel', *pw.lathe([(88.8, R0 * 0.97), (112.0, R0 * 0.9), (113.0, R0 * 1.06), (116.5, R0 * 1.2), (117.0, R0)], 22))
    for side in (-1, 1):
        M.add('Prong', 'steel', *pw.box(np.array([side * 0.85, 0, 118.8]), 0.42, 0.7, 2.0))
        M.add('Prong', 'steel', *pw.box(np.array([side * 0.7, 0, 120.7]), 0.6, 0.75, 0.28))
    # the sphere, floating a hand's breadth above the cap
    P, N, UV, F = g.axis_lathe([(-1.0, 0.0), (-0.92, 0.39), (-0.7, 0.71), (-0.38, 0.92), (0.0, 1.0), (0.38, 0.92), (0.7, 0.71), (0.92, 0.39), (1.0, 0.0)], np.zeros(3), (0, 0, 1), 32)
    M.add('Void', 'void', P * 4.8 + [0, 0, 128.0], N, UV * [2, 1], F)
    # the spear-point: a long thin leaf of void glass beyond the sphere
    pw.blade(M, 'tip', 133.5, 34.0, 2.8, 0.7, tip=0.65, seed=5, name='Tip')
    mats = {'steel': f'diffuse={sD} normal={sN} spec=1.0 gloss=60 alpha=0 doublesided=0',
            'gold': f'diffuse={gD} normal={gN} spec=1.3 gloss=50 alpha=0 doublesided=0',
            'void': f'diffuse={nD} normal={nN} glow={nG} emit=0.7,0.5,1 emitmult=1.2 spec=3.0 gloss=200 alpha=0 doublesided=0',
            'tip': f'diffuse={tD} normal={tN} glow={tG} emit=0.8,0.7,1 emitmult=1.6 spec=2.5 gloss=160 alpha=0 doublesided=0'}
    return pw.finish(M, 'singularity_staff', mats, None, 'WeaponBack')


def veinwood_tex(name, wood_rgb, vein_rgb, seed=0, S=2048, veins=5):
    """dark gnarled wood for a tube's UV (u round, v along): long twisting grain, deep grooves, and veins of light running
    up the grooves (its glow map)"""
    v, u = (np.mgrid[0:S, 0:S].astype(np.float32) + 0.5) / S
    w1 = tileable(S, S, 1.4, 960 + seed, aniso=(0.25, 1.0)); w2 = tileable(S, S, 0.5, 961 + seed, aniso=(0.15, 1.0))
    knots = tileable(S, S, 2.5, 962 + seed)
    grain = np.sin((u * 26 + 2.2 * w1 + 0.6 * knots) * 2 * np.pi) * 0.5 + 0.5
    vp = np.sin((u * veins + 0.9 * (w1 - 0.5) + 0.35 * np.sin(v * 2 * np.pi * 2)) * 2 * np.pi)
    vein = np.clip(1 - np.abs(vp) / 0.14, 0, 1) ** 1.3
    groove = np.clip(1 - np.abs(vp) / 0.3, 0, 1)
    lum = 0.75 + 0.3 * (grain - 0.5) + 0.2 * (w2 - 0.5) - 0.35 * groove
    col = np.array(wood_rgb, np.float32) * lum[..., None]
    col = col * (1 - vein[..., None]) + np.array(vein_rgb, np.float32) * vein[..., None]
    h = 0.35 * grain + 0.15 * w2 - 0.7 * groove
    spec = np.clip(60 + 40 * grain + 120 * vein, 0, 255)
    D = g.save(col, name + '_d.dds')
    N = g.save(np.dstack([height_to_normal(gaussian_filter(h, 1.0), 9.0), spec]), name + '_n.dds', True)
    G = g.save(np.array(vein_rgb, np.float32) * gaussian_filter(vein, 1.2)[..., None] * 1.1, name + '_g.dds')
    return D, N, G


def carian_wand():
    """(the Carian Wand - his reference: a wand of black gnarled wood, veins of cold blue light running up its grooves; a
    carved grip of overlapping scales ending in a pommel set with blue stones; three silver bands, a fine silver chain
    hanging between the upper two; above them the wood grows twisted and thorned, thinning to a long sharp point where its
    light gathers - that spark is its look)"""
    _tex_here()
    wD, wN, wG = veinwood_tex('cwand_wood', (34, 34, 42), (90, 150, 255), seed=61)
    sD, sN = pw.metal_tex('cwand_silver', (182, 186, 196), dark=0.35, seed=62)
    M = Mesh()
    WAND_PX = [(115, 795), (140, 760), (190, 680), (240, 600), (280, 530), (318, 472), (352, 442), (346, 405), (366, 362), (400, 330), (430, 290),
               (470, 232), (510, 162), (560, 90), (600, 5)]
    conv = lambda P: from_ref(P, (600, 5), (115, 795), 46.0)
    path = conv(bez(WAND_PX, 320))
    L = arclen(path); s_ = L / L[-1]
    # its girth: a fat carved grip, the bands' necks, the wavy middle, then thinning to a needle
    r = np.interp(s_, [0, 0.04, 0.1, 0.28, 0.33, 0.5, 0.62, 0.75, 0.9, 1.0], [1.35, 1.55, 1.45, 1.2, 0.95, 0.85, 0.72, 0.5, 0.28, 0.04])
    r = r * (1 + 0.08 * np.sin(L * 2.3) * (s_ > 0.3)) + 0.05 * np.sin(L * 7.0)
    P, N, UV, F = g.tube(path, r, 44)
    M.add('Wood', 'wood', P, N, UV * [1.0, L[-1] / 9.0], F)
    # the grip's carving: rows of raised scales round it
    for k in range(5):
        for j in range(6):
            sj = 0.03 + k * 0.045
            i = int(sj * (len(path) - 1)); d = unit(path[min(i + 1, len(path) - 1)] - path[i])
            a = 2 * math.pi * (j + 0.5 * (k % 2)) / 6
            side = unit(np.cross(d, [0, 1.0, 0])); up = np.cross(d, side)
            n = side * math.cos(a) + up * math.sin(a)
            c = path[i] + n * r[i] * 0.85 + d * 0.6
            pts = [c - d * 0.9, c + d * 0.3 + n * 0.12, c + d * 1.4 + n * 0.05]
            tube(M, 'wood', pts, np.array([0.38, 0.32, 0.05]), 8, 'Scale')
    # the pommel's stones
    for j in range(3):
        a = 2 * math.pi * j / 3
        d = unit(path[3] - path[0]); side = unit(np.cross(d, [0, 1.0, 0])); up = np.cross(d, side)
        c = path[0] + d * 0.6 + (side * math.cos(a) + up * math.sin(a)) * 1.25
        Pq, Nq, UVq, Fq = g.axis_lathe([(-0.3, 0.0), (-0.15, 0.3), (0.15, 0.3), (0.3, 0.0)], c, side * math.cos(a) + up * math.sin(a), 12)
        M.add('Stone', 'stone', Pq, Nq, UVq, Fq)
    # thorns along the upper wood
    for sj, ang, ln in ((0.38, 0.5, 1.6), (0.47, 3.4, 1.4), (0.55, 1.2, 1.3), (0.63, 4.0, 1.1), (0.7, 2.0, 1.0), (0.78, 5.0, 0.8), (0.84, 1.0, 0.7)):
        i = int(sj * (len(path) - 1)); d = unit(path[i + 1] - path[i]); side = unit(np.cross(d, [0, 1.0, 0])); up = np.cross(d, side)
        n = side * math.cos(ang) + up * math.sin(ang)
        cone(M, 'wood', path[i] + n * r[i] * 0.5, n + d * 0.6, ln * 1.7, r[i] * 0.4, 7, 'Thorn', 0.3, d)
    # the three silver bands, and the chain draped between the upper two
    band_s = []
    for px in ((262, 562), (332, 452), (428, 293)):
        sj = float(np.argmin(np.linalg.norm(conv(bez(WAND_PX, 320)) - conv(np.array([px]))[0], axis=1)))
        band_s.append(int(sj))
    for i in band_s:
        d = unit(path[i + 1] - path[i - 1]); rr = r[i]
        Pq, Nq, UVq, Fq = g.axis_lathe([(-0.55, rr * 1.0), (-0.45, rr * 1.18), (0.45, rr * 1.18), (0.55, rr * 1.0)], path[i], d, 22)
        M.add('Band', 'silver', Pq, Nq, UVq * [1.5, 0.5], Fq)
    a_, b_ = path[band_s[1]], path[band_s[2]]
    sag = np.array([0.6, 0.0, -1.0]) * 3.2
    drape = [a_ + (b_ - a_) * t + sag * math.sin(math.pi * t) + np.array([0, 0.9, 0]) for t in np.linspace(0, 1, 30)]
    chain_path(M, 'silver', drape, 0.32, 0.06)
    mats = {'wood': f'diffuse={wD} normal={wN} glow={wG} emit=0.5,0.7,1 emitmult=1.1 spec=0.9 gloss=40 alpha=0 doublesided=0',
            'silver': f'diffuse={sD} normal={sN} spec=2.0 gloss=90 alpha=0 doublesided=0',
            'stone': f'diffuse={wG} normal={wN} glow={wG} emit=0.5,0.7,1 emitmult=2.5 spec=3 gloss=200 alpha=0 doublesided=0'}
    return pw.finish(M, 'carian_wand', mats, None, 'WeaponSword')


def swirl_mask(S=2048, seed=0):
    """flowing ribbons of ornament down a blade's middle (u across, v along): two lines winding round each other, with
    curling offshoots - the channels his Spellsword reference's blades carry, filled with the element's light"""
    from PIL import Image, ImageDraw, ImageFilter
    im = Image.new('L', (S, S), 0); dr = ImageDraw.Draw(im)
    r = np.random.default_rng(970 + seed)
    for ph in (0.0, math.pi):
        pts = [(S * (0.5 + 0.11 * math.sin(v / S * 2 * math.pi * 3.2 + ph) * (1 - 0.5 * v / S)), v) for v in np.linspace(S * 0.04, S * 0.86, 200)]
        dr.line(pts, fill=255, width=int(S * 0.012))
        for k in range(7):
            i = int(r.integers(10, 180)); x0, y0 = pts[i]; side = 1 if x0 > S / 2 else -1
            curl = [(x0 + side * S * 0.06 * math.sin(t * 2.4) * (1 - t * 0.5), y0 + S * 0.05 * t - S * 0.03 * math.cos(t * 2.4) * t) for t in np.linspace(0, 1.8, 30)]
            dr.line(curl, fill=255, width=int(S * 0.007))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(S / 1024)), np.float32) / 255


def spell_longsword():
    """(the Spellsword's sword, a longsword now - Dec 7: "Longsword, as the reference") his reference's five swords as one:
    a straight broad double-edged blade of pale steel with flowing channels of ornament winding down its middle, a
    crossguard of two swept wings curling up at their tips round a set stone, a slim dark grip, a round stone for a pommel.
    The channels and stones hold the light of the element in your other hand; the element itself (fire, frost, shock, sun,
    arcane) wraps the blade as its look"""
    _tex_here()
    bD, bN, bG = pw.blade_tex('ssw_blade', (98, 102, 118), edge_rgb=(205, 212, 228), glow_rgb=(235, 240, 255), script=False, pattern='folded', seed=71,
                              mask=swirl_mask(pw.TEXSIZE), mask_rgb=(240, 244, 255))
    sD, sN = pw.metal_tex('ssw_steel', (150, 152, 162), dark=0.45, seed=72)
    lD, lN = pw.leather_tex('ssw_grip', (34, 30, 36), seed=73)
    M = Mesh()
    pw.blade(M, 'blade', 6.2, 64.0, 6.2, 1.2, tip=0.22, fuller=0.0, seed=7, name='Blade', ns=160, nx=33)
    # the guard: a block, then two wings sweeping out and curling up at the tips
    M.add('Guard', 'steel', *pw.box(np.array([0, 0, 5.3]), 2.0, 1.05, 1.1))
    for side in (-1, 1):
        S_ = np.linspace(0, 1, 30)
        sp = np.stack([side * (1.6 + 8.5 * S_), np.zeros(30), 4.8 + 1.6 * S_ ** 1.4 + 2.6 * S_ ** 5], 1)
        ed = sp + np.stack([np.zeros(30), np.zeros(30), (1.9 * (1 - S_) ** 0.8 + 0.05)], 1)
        sweep_blade(M, 'steel', sp, ed, 1.5 * (1 - 0.6 * S_), (0, 1, 0), 'Guard', 13)
    # the set stone in the guard, both faces
    for sg in (-1, 1):
        Pq, Nq, UVq, Fq = g.axis_lathe([(-0.1, 0.0), (0.0, 0.85), (0.35, 0.6), (0.5, 0.0)], np.array([0, sg * 1.0, 5.3]), (0, sg, 0), 16)
        M.add('Stone', 'stone', Pq, Nq, UVq, Fq)
    # the grip: dark leather, a steel ring at each end
    pw.grip_wrap(M, 'leather', -9.6, 4.2, 0.78, 1.0)
    for z in (-9.8, 4.3):
        M.add('Ring', 'steel', *pw.lathe([(z - 0.35, 0.8), (z - 0.25, 0.98), (z + 0.25, 0.98), (z + 0.35, 0.8)], 20))
    # the pommel: a steel cup holding a round stone
    M.add('Pommel', 'steel', *pw.lathe([(-10.2, 0.75), (-10.6, 1.05), (-11.0, 1.1), (-11.3, 0.9)], 20))
    P, N, UV, F = g.axis_lathe([(-1.0, 0.0), (-0.7, 0.71), (0.0, 1.0), (0.7, 0.71), (1.0, 0.0)], np.zeros(3), (0, 0, 1), 20)
    M.add('Stone', 'stone', P * 1.25 + [0, 0, -12.2], N, UV, F)
    mats = {'blade': f'diffuse={bD} normal={bN} glow={bG} emit=0.9,0.95,1 emitmult=0.9 spec=2.2 gloss=140 alpha=0 doublesided=0',
            'steel': f'diffuse={sD} normal={sN} spec=1.6 gloss=80 alpha=0 doublesided=0',
            'leather': f'diffuse={lD} normal={lN} spec=0.3 gloss=14 alpha=0 doublesided=0',
            'stone': f'diffuse={bG} normal={bN} glow={bG} emit=0.8,0.85,1 emitmult=1.5 spec=3 gloss=200 alpha=0 doublesided=0'}
    return pw.finish(M, 'spell_longsword', mats, None, 'WeaponSword')


def flask_tex(name, S=1024, seed=0):
    """the pistol's globe: its liquid all four flasks' colours (fire's amber, frost's cyan, flame's orange, poison's green)
    drifting through each other (Dec 7: "the bottle should have the colors of all of the flasks"), lit from within"""
    cols = [(255, 196, 60), (80, 220, 255), (255, 120, 40), (110, 235, 110)]
    a = tileable(S, S, 1.0, 980 + seed); b = tileable(S, S, 0.7, 981 + seed, aniso=(1.0, 0.5))
    t = (a * 3.2 + b * 1.4) % 4.0
    col = np.zeros((S, S, 3), np.float32)
    for k in range(4):
        w = np.clip(1 - np.abs(((t - k + 2) % 4) - 2) / 1.0, 0, 1) ** 1.2
        col += np.array(cols[k], np.float32) * w[..., None]
    bub = (np.random.default_rng(982 + seed).random((S, S)) > 0.997).astype(np.float32)
    col = col * 0.8 + 255 * np.clip(gaussian_filter(bub, 1.0) * 6, 0, 1)[..., None] * 0.6
    D = g.save(col, name + '_d.dds'); G = g.save(col * 0.9, name + '_g.dds')
    N = g.save(np.dstack([np.full((S, S, 3), (128, 128, 255), np.float32), np.full((S, S), 255, np.float32)]), name + '_n.dds', True)
    return D, N, G


def gear(M, mat, c, axis, R, teeth, th, name='Gear'):
    """a toothed brass wheel on an axle: a disc with a hub, teeth round its rim"""
    axis = unit(np.asarray(axis, float)); c = np.asarray(c, float)
    M.add(name, mat, *g.axis_lathe([(-th / 2, 0.0), (-th / 2, R * 0.3), (-th * 0.3, R * 0.35), (-th * 0.3, R * 0.8), (-th / 2, R * 0.85), (-th / 2, R), (th / 2, R), (th / 2, R * 0.85),
                                    (th * 0.3, R * 0.8), (th * 0.3, R * 0.35), (th / 2, R * 0.3), (th / 2, 0.0)], c, axis, 32))
    a = unit(np.cross(axis, [0.3, 0.9, 0.2])); b = np.cross(axis, a)
    for k in range(teeth):
        t = 2 * math.pi * k / teeth; d = a * math.cos(t) + b * math.sin(t)
        M.add(name, mat, *pw.box(c + d * (R + 0.18), 0.2, th / 2, 0.22, d, axis, np.cross(d, axis)))
    M.add(name, mat, *g.axis_lathe([(-th, 0.0), (-th, R * 0.18), (th, R * 0.18), (th, 0.0)], c, axis, 16))


def flask_pistol():
    """(the Alchemist's wonder, his reference's Flask Lock Pistol - his note: "I want this to be the new alchemist wonder
    weapon"; Dec 7: "Flask in, beam out") a brass pistol: a long eight-sided barrel with an engraved dark plate down its side
    and a ringed muzzle; behind it the lock - two brass gears and the hammer - under a glass globe in a brass cage, its liquid
    all the flasks' colours; a curved grip of dark wood with a brass panel and cap; a brass guard round the trigger. The beam
    leaves the muzzle, cycling the flasks' colours (its look); flasks load at the breech"""
    keep = (g.WORK, pw.TEXSIZE)
    from tabletweapons import wood_tex   # (its import points the kit at the Tablet's folders and 4K - put back, 4K kept: a wonder)
    g.WORK = keep[0]; pw.TEXSIZE = 4096
    _tex_here()
    bD, bN = pw.metal_tex('fpis_brass', (186, 146, 74), dark=0.45, seed=81)
    pD, pN = pw.metal_tex('fpis_plate', (52, 44, 36), dark=0.6, etch=braid(S=pw.TEXSIZE, n=14), seed=82)
    wD, wN = wood_tex('fpis_wood', (70, 42, 30), seed=83)[:2]
    fD, fN, fG = flask_tex('fpis_flask', seed=84)
    M = Mesh()
    # the barrel along +X: octagonal (8 sides), a collar at the breech and rings at the muzzle
    P, N, UV, F = g.axis_lathe([(0.0, 1.25), (1.0, 1.3), (19.0, 1.12), (19.2, 1.0)], np.zeros(3), (1, 0, 0), 8)
    M.add('Barrel', 'brass', P, N, UV * [1, 4], F)
    for x, r in ((0.2, 1.55), (14.0, 1.32), (18.2, 1.45), (19.4, 1.5)):
        M.add('Ring', 'brass', *g.axis_lathe([(-0.35, r * 0.9), (-0.25, r), (0.25, r), (0.35, r * 0.9)], np.array([x, 0, 0]), (1, 0, 0), 24))
    M.add('Muzzle', 'plate', *g.axis_lathe([(19.0, 0.0), (19.6, 0.55), (19.9, 0.6), (19.9, 0.0)], np.zeros(3), (1, 0, 0), 16))
    # under the barrel, its deep housing: a brass frame with the dark engraved plate set in each side; a sight at the muzzle
    M.add('Housing', 'brass', *pw.box(np.array([8.2, 0, -1.55]), 7.4, 0.95, 0.95))
    for sg in (-1, 1):
        M.add('Plate', 'plate', *pw.box(np.array([8.0, sg * 0.98, -1.55]), 6.6, 0.06, 0.62))
    M.add('Sight', 'brass', *pw.box(np.array([18.4, 0, 1.35]), 0.5, 0.18, 0.4))
    # the lock: a frame block behind the barrel, two gears on its side, the hammer, and the caged globe on top
    M.add('Frame', 'brass', *pw.box(np.array([-2.6, 0, 0.1]), 2.6, 1.05, 1.7))
    gear(M, 'brass', (-0.2, 1.25, -0.4), (0, 1, 0), 1.45, 12, 0.35)
    gear(M, 'brass', (1.4, 1.15, -1.3), (0, 1, 0), 0.95, 9, 0.3)
    cone(M, 'brass', np.array([-5.0, 0, 1.4]), (-0.5, 0, 1.0), 2.4, 0.38, 8, 'Hammer', 0.5, (1, 0, 0))
    gc = np.array([-3.6, 0, 0.9])
    Ps, Ns, UVs, Fs = g.axis_lathe([(-1.0, 0.0), (-0.92, 0.39), (-0.7, 0.71), (-0.38, 0.92), (0.0, 1.0), (0.38, 0.92), (0.7, 0.71), (0.92, 0.39), (1.0, 0.0)], np.zeros(3), (0.3, 0, 1), 32)
    M.add('Globe', 'flask', Ps * 3.0 + gc, Ns, UVs * [2, 1], Fs)
    # its brass rim (round the globe's edge, seen side-on) and the band across it, corner to corner
    M.add('Cage', 'brass', *g.axis_lathe([(-0.55, 2.95), (-0.45, 3.25), (0.45, 3.25), (0.55, 2.95)], gc, (1, 0, 0), 40))
    # (the band: across the globe's near face from its top-back to its bottom-front, like the reference's strap)
    band = [gc + 3.2 * (math.sin(t) * np.array([-0.7071, 0, 0.7071]) + math.cos(t) * np.array([0, 1.0, 0])) for t in np.linspace(-1.5, 1.5, 24)]
    tube(M, 'brass', band, 0.42, 10, 'Cage')
    M.add('Cap', 'brass', *g.axis_lathe([(0.0, 0.0), (0.0, 0.6), (0.45, 0.5), (0.8, 0.0)], gc + [0, 0, 3.1], (0, 0, 1), 16))
    # the grip: a curved column of dark wood falling back from the frame, a brass panel, a brass cap
    gp = bez([(-3.0, 0, -1.2), (-4.2, 0, -4.5), (-6.0, 0, -8.5), (-7.4, 0, -11.0)], 40)
    Lg = arclen(gp); sg_ = Lg / Lg[-1]
    Pg, Ng, UVg, Fg = g.tube(gp, 1.45 + 0.35 * sg_, 20)
    Pg[:, 1] *= 0.75
    M.add('Grip', 'wood', Pg, Ng, UVg * [1, 2], Fg)
    for sg in (-1, 1):
        M.add('Panel', 'brass', *pw.box(gp[18] + [0, sg * 1.2, 0], 1.0, 0.08, 2.4, (1, 0, 0), (0, 1, 0), unit(gp[25] - gp[10])))
    M.add('Pommel', 'brass', *g.axis_lathe([(-0.4, 1.9), (0.2, 2.1), (0.8, 1.6), (1.1, 0.0)], gp[-1], unit(gp[-1] - gp[-4]), 20))
    # the trigger and its guard
    cone(M, 'brass', np.array([-1.6, 0, -1.4]), (0.1, 0, -1), 2.2, 0.28, 8, 'Trigger', 0.4, (-1, 0, 0))
    guard = [np.array([0.6 - 3.4 * (1 - math.cos(t)) / 2, 0, -1.5 - 2.6 * math.sin(t)]) for t in np.linspace(0, math.pi, 24)]
    tube(M, 'brass', guard, 0.22, 8, 'Guard')
    mats = {'brass': f'diffuse={bD} normal={bN} spec=1.8 gloss=70 alpha=0 doublesided=0',
            'plate': f'diffuse={pD} normal={pN} spec=0.8 gloss=40 alpha=0 doublesided=0',
            'wood': f'diffuse={wD} normal={wN} spec=0.4 gloss=20 alpha=0 doublesided=0',
            'flask': f'diffuse={fD} normal={fN} glow={fG} emit=1,1,1 emitmult=0.45 spec=3 gloss=220 alpha=0 doublesided=0'}
    pw.TEXSIZE = keep[1]
    return pw.finish(M, 'flask_pistol', mats, None, 'WeaponSword')


# ---------------------------------------------------------------- sword parts (the relics and Tablet swords share them)
def wing(M, mat, z, side, span, rise, w, th, curl=0.0, p_=1.4, name='Guard', root=1.0):
    """one arm of a crossguard from the middle out along +-X: its tip rising (toward the blade, +z) by rise, curling back
    by curl at the very end; w its depth, th its thickness"""
    S_ = np.linspace(0, 1, 34)
    sp = np.stack([side * (root + span * S_), np.zeros(34), z + rise * S_ ** p_ + curl * S_ ** 7], 1)
    ed = sp + np.stack([np.zeros(34), np.zeros(34), -(w * (1 - 0.65 * S_) + 0.05)], 1)
    sweep_blade(M, mat, sp, ed, th * (1 - 0.45 * S_), (0, 1, 0), name, 13, edge2=True)


def scroll(M, mat, c, R, side, turns=1.15, r=0.42, name='Guard'):
    """a C-scroll (a curl like a fern's) at a guard's end, in the blade's plane"""
    t = np.linspace(0, 2 * math.pi * turns, 50)
    rr = R * (1 - 0.55 * t / t[-1])
    pts = np.stack([c[0] + side * rr * np.sin(t), np.full(50, c[1]), c[2] - rr * np.cos(t) + R], 1)
    tube(M, mat, pts, r * (1 - 0.5 * t / t[-1]) + 0.08, 10, name)


def ribbed_grip(M, mat, z0, z1, r, n):
    """a grip of stacked rounded rings (his Windcutter's)"""
    h = (z1 - z0) / n
    for k in range(n):
        a = z0 + k * h
        M.add('Grip', mat, *pw.lathe([(a, r * 0.82), (a + h * 0.18, r * 1.0), (a + h * 0.5, r * 1.12), (a + h * 0.82, r * 1.0), (a + h, r * 0.82)], 22))


def ring_pommel(M, mat, z, R, r):
    V, N, UV, F = pw.torus(np.array([0, 0, z - R]), R, r, (0, 1, 0), 24, 10)
    M.add('Pommel', mat, V, N, UV, F)
    M.add('Pommel', mat, *pw.lathe([(z + 0.3, r * 1.4), (z - 0.1, r * 1.6), (z - 0.4, r * 1.2)], 16))


def gem(M, mat, c, axis, r, h=0.5):
    Pq, Nq, UVq, Fq = g.axis_lathe([(-0.05, 0.0), (0.0, r), (h * 0.6, r * 0.7), (h, 0.0)], np.asarray(c, float), axis, 18)
    M.add('Gem', mat, Pq, Nq, UVq, Fq)


def krosis():
    """(Krosis's Grief Blade - his reference: a long, narrow, mirror-bright blade running to a needle point that catches a
    star of light; a dark steel crossguard of claws curling back toward the hand round a blood-red stone; a slim dark
    grip; a small spiked pommel with a red drop. The red smoke curling up it is its look)"""
    _tex_here()
    bD, bN, _ = pw.blade_tex('kro2_blade', (205, 208, 216), edge_rgb=(240, 242, 248), script=False, pattern='mist', seed=91)
    sD, sN = pw.metal_tex('kro2_steel', (60, 58, 66), dark=0.7, seed=92)
    lD, lN = pw.leather_tex('kro2_grip', (30, 22, 26), seed=93)
    rD, rN, rG = flatglow_tex('kro2_red', (200, 20, 30))
    M = Mesh()
    pw.blade(M, 'blade', 6.0, 70.0, 4.4, 0.95, tip=0.35, seed=9, name='Blade', ns=150, nx=27)
    M.add('Guard', 'steel', *pw.box(np.array([0, 0, 5.2]), 1.8, 0.95, 1.2))
    for side in (-1, 1):
        wing(M, 'steel', 5.6, side, 4.8, -2.2, 1.3, 1.1, curl=-1.6, p_=1.2, root=1.4)
        scroll(M, 'steel', np.array([side * 6.0, 0, 2.2]), 0.9, -side, 0.8, 0.3)
        wing(M, 'steel', 5.4, side, 2.0, 2.5, 0.7, 0.8, p_=2.0, root=1.2)   # (the small claws reaching up the blade)
    gem(M, 'red', (0, 0.95, 5.2), (0, 1, 0), 0.7); gem(M, 'red', (0, -0.95, 5.2), (0, -1, 0), 0.7)
    pw.grip_wrap(M, 'leather', -9.5, 4.0, 0.7, 0.9)
    for z in (-9.6, 4.1, -3.0):
        M.add('Ring', 'steel', *pw.lathe([(z - 0.35, 0.72), (z - 0.25, 0.92), (z + 0.25, 0.92), (z + 0.35, 0.72)], 20))
    M.add('Pommel', 'steel', *pw.lathe([(-9.9, 0.7), (-10.6, 1.0), (-11.4, 0.6), (-13.0, 0.0)], 18))
    gem(M, 'red', (0, 0, -12.6), (0, 0, -1), 0.35, 0.9)
    mats = {'blade': f'diffuse={bD} normal={bN} spec=2.6 gloss=180 alpha=0 doublesided=0',
            'steel': f'diffuse={sD} normal={sN} spec=1.4 gloss=70 alpha=0 doublesided=0',
            'leather': f'diffuse={lD} normal={lN} spec=0.3 gloss=14 alpha=0 doublesided=0',
            'red': f'diffuse={rD} normal={rN} glow={rG} emit=1,0.2,0.2 emitmult=1.2 spec=3 gloss=200 alpha=0 doublesided=0'}
    return pw.finish(M, 'krosis_ref', mats, None, 'WeaponSword')


def flatglow_tex(name, rgb, S=256):
    col = np.ones((S, S, 3), np.float32) * np.array(rgb, np.float32)
    v, u = (np.mgrid[0:S, 0:S].astype(np.float32) + 0.5) / S
    col = col * (0.7 + 0.3 * np.cos((u - 0.5) * 3) * np.cos((v - 0.5) * 3))[..., None]
    D = g.save(col, name + '_d.dds'); G = g.save(col, name + '_g.dds')
    N = g.save(np.dstack([np.full((S, S, 3), (128, 128, 255), np.float32), np.full((S, S), 255, np.float32)]), name + '_n.dds', True)
    return D, N, G


def volsung():
    """(Volsung's Windcutter - his reference: a long, very slender straight blade, a short ricasso at its root with a knot
    engraved in it; a flat crossguard of two winged arms round a green stone; a grip of stacked green rings; a ring for a
    pommel. The green wind winding round the blade is its look)"""
    _tex_here()
    bD, bN, _ = pw.blade_tex('vol2_blade', (200, 204, 212), edge_rgb=(235, 238, 244), script=False, pattern='folded', seed=101)
    sD, sN = pw.metal_tex('vol2_steel', (190, 192, 200), dark=0.35, seed=102)
    gD, gN = pw.metal_tex('vol2_green', (40, 118, 70), dark=0.5, seed=103)
    eD, eN, eG = flatglow_tex('vol2_gem', (30, 200, 110))
    M = Mesh()
    M.add('Ricasso', 'steel', *pw.box(np.array([0, 0, 8.0]), 1.05, 0.55, 2.4))
    pw.blade(M, 'blade', 10.0, 64.0, 2.0, 0.65, tip=0.12, seed=10, name='Blade', ns=150, nx=21)
    for side in (-1, 1):
        wing(M, 'steel', 5.9, side, 4.4, 0.8, 1.1, 0.8, curl=0.4, p_=1.5, root=0.9)
    M.add('Guard', 'steel', *pw.box(np.array([0, 0, 5.4]), 1.2, 0.75, 0.6))
    gem(M, 'gem', (0, 0.72, 6.3), (0, 1, 0), 0.62, 0.45); gem(M, 'gem', (0, -0.72, 6.3), (0, -1, 0), 0.62, 0.45)
    ribbed_grip(M, 'green', -8.0, 4.8, 0.85, 11)
    ring_pommel(M, 'green', -8.2, 0.95, 0.28)
    mats = {'blade': f'diffuse={bD} normal={bN} spec=2.6 gloss=180 alpha=0 doublesided=0',
            'steel': f'diffuse={sD} normal={sN} spec=1.9 gloss=110 alpha=0 doublesided=0',
            'green': f'diffuse={gD} normal={gN} spec=1.2 gloss=60 alpha=0 doublesided=0',
            'gem': f'diffuse={eD} normal={eN} glow={eG} emit=0.4,1,0.6 emitmult=1.0 spec=3 gloss=200 alpha=0 doublesided=0'}
    return pw.finish(M, 'volsung_ref', mats, None, 'WeaponSword')


def zahkriisos():
    """(Zahkriisos's Glacier Greatsword - his reference: a sword of clear blue ice lit from within, its blade swelling a
    little toward the point before narrowing to it, a notch-and-spur where it leaves the guard; the guard's arms ending
    in curled scrolls; a long grip of ice and a flared pommel. All one glowing ice; the frost drifting off it is its look)"""
    _tex_here()
    bD, bN, bG = pw.blade_tex('zahk2_blade', None, glow_rgb=(110, 190, 255), script=False, ice=True, seed=111)
    M = Mesh()
    # the blade: a sweep between straight lines that widens toward the point (his picture's leaf), a spur at its root
    S_ = np.linspace(0, 1, 140)
    half = (2.9 + 0.9 * np.sin(np.pi * np.clip(S_ / 0.85, 0, 1)) * S_) * np.clip((1 - S_) / 0.2, 0, 1) ** 0.8
    for side in (-1, 1):
        sp = np.stack([np.zeros(140), np.zeros(140), 6.5 + 60 * S_], 1)
        ed = sp + np.stack([side * (half + 0.05), np.zeros(140), np.zeros(140)], 1)
        sweep_blade(M, 'ice', sp, ed, 1.6 * (1 - 0.5 * S_), (0, 1, 0), 'Blade', 15, bevel=0.45)
    for side in (-1, 1):
        cone(M, 'ice', np.array([side * 2.6, 0, 8.0]), (side, 0, 0.6), 2.2, 0.5, 8, 'Spur', 0.4, (0, 0, 1))
        wing(M, 'ice', 5.6, side, 5.0, -0.6, 1.4, 1.3, p_=1.2, root=1.2)
        scroll(M, 'ice', np.array([side * 6.4, 0, 3.4]), 1.1, side, 1.0, 0.38)
    M.add('Guard', 'ice', *pw.box(np.array([0, 0, 5.2]), 1.6, 1.0, 1.3))
    M.add('Grip', 'ice', *pw.lathe([(4.0, 0.9), (-10.0, 0.82)], 20))
    for z in (-3.0, 1.0):
        M.add('Ring', 'ice', *pw.lathe([(z - 0.35, 0.85), (z, 1.05), (z + 0.35, 0.85)], 20))
    M.add('Pommel', 'ice', *pw.lathe([(-10.0, 0.82), (-11.2, 1.0), (-12.0, 1.9), (-12.6, 2.0), (-12.9, 0.0)], 22))
    mats = {'ice': f'diffuse={bD} normal={bN} glow={bG} emit=0.6,0.85,1 emitmult=2.4 spec=2.6 gloss=160 alpha=0 doublesided=0'}
    return pw.finish(M, 'zahkriisos_ref', mats, None, 'WeaponBack')


def nahkriin():
    """(Nahkriin's Mistblade - his reference: a knightly longsword - a straight broad blade whose steel glows pale blue as if
    water ran through it, a crossguard of two arms turned down toward the blade with a scalloped centre, a dark wrapped
    grip, a tall carved pommel. The falling water and mist round it are its look)"""
    _tex_here()
    bD, bN, bG = pw.blade_tex('nahk2_blade', (150, 200, 235), edge_rgb=(220, 245, 255), glow_rgb=(120, 200, 255), script=False, pattern='mist', seed=121)
    sD, sN = pw.metal_tex('nahk2_steel', (96, 100, 110), dark=0.55, seed=122)
    lD, lN = pw.leather_tex('nahk2_grip', (30, 32, 40), seed=123)
    M = Mesh()
    pw.blade(M, 'blade', 6.0, 62.0, 4.8, 1.0, tip=0.14, fuller=0.75, seed=12, name='Blade', ns=140, nx=27)
    M.add('Guard', 'steel', *pw.lathe([(4.6, 1.2), (5.1, 1.6), (5.8, 1.55), (6.2, 1.0)], 24))
    for side in (-1, 1):
        wing(M, 'steel', 5.9, side, 5.2, 1.6, 1.0, 1.0, curl=0.5, p_=1.6, root=1.3)
    pw.grip_wrap(M, 'leather', -9.0, 4.5, 0.78, 0.8)
    M.add('Pommel', 'steel', *pw.lathe([(-9.0, 0.8), (-9.6, 1.0), (-10.2, 0.75), (-11.0, 1.35), (-12.2, 1.5), (-13.2, 1.0), (-13.6, 0.0)], 24))
    mats = {'blade': f'diffuse={bD} normal={bN} glow={bG} emit=0.6,0.85,1 emitmult=1.2 spec=2.4 gloss=150 alpha=0 doublesided=0',
            'steel': f'diffuse={sD} normal={sN} spec=1.5 gloss=80 alpha=0 doublesided=0',
            'leather': f'diffuse={lD} normal={lN} spec=0.3 gloss=14 alpha=0 doublesided=0'}
    return pw.finish(M, 'nahkriin_ref', mats, None, 'WeaponSword')


def otar():
    """(Otar's Storm Blade - his reference: a heavy single-edged blade, broad and straight with a clipped point, dark steel
    worn bright at its edge; a plain short guard, a long grip of bound cord, a ring-and-loop pommel. The lightning crawling
    along it is its look)"""
    _tex_here()
    bD, bN, bG = edge_tex('otar2_blade', (150, 152, 162), (225, 228, 236), spine_rgb=(120, 120, 130), seed=131, band=0.2)
    sD, sN = pw.metal_tex('otar2_iron', (70, 66, 62), dark=0.6, seed=132)
    lD, lN = pw.leather_tex('otar2_grip', (60, 46, 34), seed=133)
    M = Mesh()
    S_ = np.linspace(0, 1, 120)
    L_, W = 58.0, 6.6
    sp = np.stack([-W * 0.42 * np.ones(120) + W * 0.25 * np.clip((S_ - 0.82) / 0.18, 0, 1) ** 1.5 * 1.6, np.zeros(120), 6.0 + L_ * S_], 1)
    ed = np.stack([W * 0.58 * np.ones(120) - W * 1.0 * np.clip((S_ - 0.86) / 0.14, 0, 1) ** 0.9, np.zeros(120), 6.0 + L_ * S_ + 0 * S_], 1)
    sp[-1] = ed[-1]
    sweep_blade(M, 'blade', sp, ed, 1.5 * (1 - 0.4 * S_), (0, 1, 0), 'Blade', 23, bevel=0.3)
    M.add('Guard', 'iron', *pw.box(np.array([0, 0, 5.3]), 4.6, 1.1, 0.75))
    pw.grip_wrap(M, 'leather', -13.0, 4.5, 0.85, 0.7)
    for z in (-13.1, 4.6):
        M.add('Ring', 'iron', *pw.lathe([(z - 0.4, 0.86), (z - 0.3, 1.05), (z + 0.3, 1.05), (z + 0.4, 0.86)], 20))
    ring_pommel(M, 'iron', -13.5, 1.0, 0.36)
    mats = {'blade': f'diffuse={bD} normal={bN} spec=1.8 gloss=100 alpha=0 doublesided=0',
            'iron': f'diffuse={sD} normal={sN} spec=1.0 gloss=40 alpha=0 doublesided=0',
            'leather': f'diffuse={lD} normal={lN} spec=0.3 gloss=14 alpha=0 doublesided=0'}
    return pw.finish(M, 'otar_ref', mats, None, 'WeaponSword')


def rune_stone_tex(name, rgb, glow_rgb, seed=0, S=2048):
    """carved stone or jade: mottled, veined, with lines of runes cut into it and lit (its glow map)"""
    from PIL import Image, ImageDraw, ImageFilter
    a = tileable(S, S, 1.3, 990 + seed); b = tileable(S, S, 0.4, 991 + seed)
    vein = np.clip(1 - np.abs(tileable(S, S, 0.9, 992 + seed) - 0.5) / 0.03, 0, 1)
    im = Image.new('L', (S, S), 0); dr = ImageDraw.Draw(im); r = np.random.default_rng(993 + seed)
    for row in range(10):
        y = (row + 0.5) * S / 10
        for k in range(9):
            x = (k + 0.5) * S / 9
            for _ in range(r.integers(2, 4)):
                a1 = r.random() * math.pi; l = S / 30
                dr.line([(x - math.cos(a1) * l, y - math.sin(a1) * l), (x + math.cos(a1) * l, y + math.sin(a1) * l)], fill=255, width=int(S / 260))
    rune = np.asarray(im.filter(ImageFilter.GaussianBlur(1.5)), np.float32) / 255
    col = np.array(rgb, np.float32) * (0.75 + 0.35 * (a - 0.5) + 0.15 * (b - 0.5))[..., None]
    col = col * (1 - 0.3 * vein[..., None]) + np.array(glow_rgb, np.float32) * 0.3 * vein[..., None]
    col = col * (1 - rune[..., None]) + np.array(glow_rgb, np.float32) * rune[..., None]
    h = 0.4 * a + 0.2 * b - 0.8 * rune
    D = g.save(col, name + '_d.dds')
    N = g.save(np.dstack([height_to_normal(gaussian_filter(h, 1.0), 8.0), np.clip(110 + 60 * b, 0, 255)]), name + '_n.dds', True)
    G = g.save(np.array(glow_rgb, np.float32) * (rune * 1.0 + 0.15 * vein)[..., None], name + '_g.dds')
    return D, N, G


def hevnoraak():
    """(Hevnoraak's Sealbreaker - his reference: a double-bitted battleaxe all of carved green jade: two great crescent
    bits sweeping up and down from a round boss with a sigil in it, rune-cut panels on each, a long square haft cut with
    runes from top to foot, a pointed foot. The runes and the edges glow green)"""
    _tex_here()
    jD, jN, jG = rune_stone_tex('hev2_jade', (40, 110, 74), (120, 255, 170), seed=141)
    M = Mesh()
    # the haft: square, long, a pointed foot
    M.add('Haft', 'jade', *g.axis_lathe([(0.0, 0.0), (0.2, 1.4), (4.0, 1.5), (4.5, 1.25), (82.0, 1.2), (83.0, 1.6), (84.0, 1.2)], np.array([0, 0, -10.0]), (0, 0, 1), 4))
    M.add('Foot', 'jade', *g.axis_lathe([(0.0, 1.6), (1.5, 1.9), (3.0, 1.2), (7.0, 0.0)], np.array([0, 0, -10.0]), (0, 0, -1), 4))
    # the boss and its sigil
    hc = np.array([0, 0, 68.0])
    M.add('Boss', 'jade', *g.axis_lathe([(-1.5, 0.0), (-1.5, 3.2), (-1.0, 3.6), (1.0, 3.6), (1.5, 3.2), (1.5, 0.0)], hc, (0, 1, 0), 28))
    M.add('Cap', 'jade', *pw.lathe([(71.5, 1.5), (73.5, 1.8), (75.0, 1.2), (76.5, 0.0)], 4))
    # the two bits: crescents whose horns sweep up and down past the boss
    for side in (-1, 1):   # (each bit a crescent moon: its convex edge outward, its hollow toward the haft, horns reaching up and down)
        S_ = np.linspace(0, 1, 70)
        ang = np.radians(-78 + 156 * S_)
        R = 15.0
        edge = np.stack([side * (R * 0.75 * np.cos(ang) + 0.5), np.zeros(70), hc[2] + R * np.sin(ang)], 1)
        tipT, tipB = edge[-1], edge[0]
        ctl = [tipB, np.array([side * 7.5, 0, hc[2] - 6.5]), np.array([side * 3.3, 0, hc[2]]), np.array([side * 7.5, 0, hc[2] + 6.5]), tipT]
        inner = bez(ctl, 70)
        sweep_blade(M, 'jade', inner, edge, 2.0 * (0.5 + 0.5 * np.sin(np.pi * S_)) + 0.2, (0, 1, 0), 'Bit', 21, bevel=0.3)
    mats = {'jade': f'diffuse={jD} normal={jN} glow={jG} emit=0.5,1,0.7 emitmult=1.3 spec=1.6 gloss=90 alpha=0 doublesided=0'}
    return pw.finish(M, 'hevnoraak_ref', mats, None, 'WeaponBack')


def vahlok():
    """(Vahlok's Jailor's Keyhammer - his reference: a warhammer of dark bronze, a broad block head with ornate scrolled
    panels on both faces and a green eye of light turning in a ringed socket at its heart; a haft wound with twisted
    green-glowing bands between bronze collars; a flared, ringed foot. The green mist pouring down from it is its look)"""
    _tex_here()
    bD, bN = pw.metal_tex('vah2_bronze', (96, 88, 64), dark=0.7, seed=151)
    eD, eN, eG = flatglow_tex('vah2_eye', (40, 230, 90))
    wD, wN, wG = veinwood_tex('vah2_twist', (24, 40, 30), (60, 220, 110), seed=152, veins=6)
    M = Mesh()
    hc = np.array([0, 0, 58.0])
    # the head: a block, each end a flared striking face with a scrolled panel
    M.add('Head', 'bronze', *pw.box(hc, 6.0, 2.6, 4.2))
    for side in (-1, 1):
        M.add('Face', 'bronze', *g.axis_lathe([(0.0, 4.6), (1.2, 5.2), (2.2, 5.0), (2.4, 0.0)], hc + [side * 5.6, 0, 0], (side, 0, 0), 4))
        for sg in (-1, 1):
            scroll(M, 'bronze', hc + np.array([side * 3.2, sg * 2.7, -2.6]), 1.2, -side, 1.1, 0.3, 'Panel')
    for sg in (-1, 1):
        M.add('Socket', 'bronze', *g.axis_lathe([(0.0, 2.6), (0.4, 2.9), (0.8, 2.6), (0.8, 1.9)], hc + [0, sg * 2.5, 0], (0, sg, 0), 28))
        gem(M, 'eye', hc + [0, sg * 2.9, 0], (0, sg, 0), 1.9, 0.5)
    M.add('Crown', 'bronze', *pw.lathe([(62.2, 2.4), (63.5, 2.0), (65.0, 0.0)], 4))
    # the haft: green twisted core between bronze collars, a flared ringed foot
    M.add('Haft', 'twist', *pw.lathe([(-6.0, 1.2), (53.8, 1.2)], 28, uvs=(1.0, 6.0, 0, 0)))
    for z in (-6.0, 5.0, 20.0, 38.0, 53.0):
        M.add('Collar', 'bronze', *pw.lathe([(z - 0.8, 1.25), (z - 0.6, 1.6), (z + 0.6, 1.6), (z + 0.8, 1.25)], 22))
    M.add('Foot', 'bronze', *pw.lathe([(-6.0, 1.3), (-8.0, 1.6), (-9.5, 2.2), (-10.2, 2.4), (-10.6, 0.0)], 24))
    mats = {'bronze': f'diffuse={bD} normal={bN} spec=1.3 gloss=60 alpha=0 doublesided=0',
            'eye': f'diffuse={eD} normal={eN} glow={eG} emit=0.4,1,0.5 emitmult=1.6 spec=3 gloss=200 alpha=0 doublesided=0',
            'twist': f'diffuse={wD} normal={wN} glow={wG} emit=0.4,1,0.5 emitmult=1.2 spec=1.2 gloss=60 alpha=0 doublesided=0'}
    return pw.finish(M, 'vahlok_ref', mats, None, 'WeaponBack')


def morokei():
    """(Morokei's Arcane Maul - his reference: a short mace of black iron, its haft set with ringed collars down to an
    ornate faceted foot; its head an open cage of curling iron claws holding a sphere of blue glass with magicka swirling
    in it. The blue fire licking off the head is its look)"""
    _tex_here()
    iD, iN = pw.metal_tex('mor2_iron', (52, 50, 56), dark=0.7, seed=161)
    oD, oN, oG = nebula_tex('mor2_orb', 162)
    M = Mesh()
    M.add('Haft', 'iron', *pw.lathe([(-9.0, 0.9), (38.0, 0.95)], 20))
    for z in (-9.0, -2.0, 4.0, 12.0, 21.0, 30.0, 37.0):
        M.add('Collar', 'iron', *pw.lathe([(z - 0.7, 0.95), (z - 0.4, 1.35), (z + 0.4, 1.35), (z + 0.7, 0.95)], 18))
    M.add('Foot', 'iron', *g.axis_lathe([(0.0, 1.0), (1.2, 1.9), (2.8, 1.7), (4.2, 0.0)], np.array([0, 0, -9.0]), (0, 0, -1), 6))
    oc = np.array([0, 0, 44.0])
    P, N, UV, F = g.axis_lathe([(-1.0, 0.0), (-0.92, 0.39), (-0.7, 0.71), (-0.38, 0.92), (0.0, 1.0), (0.38, 0.92), (0.7, 0.71), (0.92, 0.39), (1.0, 0.0)], np.zeros(3), (0.4, 0.2, 1), 28)
    M.add('Orb', 'orb', P * 4.2 + oc, N, UV * [2, 1], F)
    M.add('Cup', 'iron', *pw.lathe([(37.5, 1.0), (39.0, 2.6), (40.0, 3.0)], 20))
    for k in range(6):   # (the claws: from the cup up round the orb, their tips curling in over it)
        a = 2 * math.pi * k / 6
        d = np.array([math.cos(a), math.sin(a), 0])
        claw = [np.array([0, 0, 39.5]) + d * 2.6] + [oc + d * 4.7 * math.sin(t) + np.array([0, 0, -4.7 * math.cos(t)]) for t in np.linspace(0.5, 2.5, 10)] + [oc + d * 2.0 + np.array([0, 0, 4.6])]
        tube(M, 'iron', bez(claw, 30), np.linspace(0.6, 0.15, 30), 8, 'Claw')
    mats = {'iron': f'diffuse={iD} normal={iN} spec=1.2 gloss=60 alpha=0 doublesided=0',
            'orb': f'diffuse={oD} normal={oN} glow={oG} emit=0.4,0.7,1 emitmult=2.0 spec=3 gloss=220 alpha=0 doublesided=0'}
    return pw.finish(M, 'morokei_ref', mats, None, 'WeaponAxe')


def rahgot():
    """(Rahgot's Sacrifice Knife - his reference: a great curved knife like a reaping hook, its back a ridge of overlapping
    black plates, its inner edge keen steel with a channel of poison-green light running beside it; a dark wrapped grip.
    The green glow pouring along the channel is its look)"""
    _tex_here()
    bD, bN, bG = edge_tex('rah2_blade', (40, 44, 46), (205, 212, 216), spine_rgb=(60, 90, 40), seed=171, band=0.22)
    cD, cN, cG = flatglow_tex('rah2_glow', (110, 255, 40))
    lD, lN = pw.leather_tex('rah2_grip', (30, 28, 26), seed=172)
    sD, sN = pw.metal_tex('rah2_steel', (60, 62, 60), dark=0.6, seed=173)
    M = Mesh()
    # the blade: forward and down in a long hook (its edge the inner curve)
    # the blade: a broad falchion sweeping forward, its keen silver edge on top (the outer curve), its belly a mass of dark
    # sinew-like ridges, green light glowing out between them and along its lower edge; the point hooking up
    S_ = np.linspace(0, 1, 90)
    top = bez([(0.4, 0, 6.0), (0.9, 0, 16.0), (3.5, 0, 25.0), (9.5, 0, 31.0), (17.0, 0, 32.5), (22.5, 0, 31.0), (24.5, 0, 35.5)], 90)
    C = np.array([16.0, 0, 12.0])
    w = 7.0 * np.sin(np.pi * np.clip(S_ * 0.95 + 0.05, 0, 1)) ** 0.6 * (1 - S_ ** 6) + 0.05
    low = top + unit(C - top) * w[:, None]
    sweep_blade(M, 'blade', low, top, 1.8 * (1 - 0.5 * S_), (0, 1, 0), 'Blade', 25, bevel=0.3)
    tube(M, 'glow', low + unit(top - low) * 0.15, 0.32 * (1 - S_ * 0.7) + 0.05, 8, 'Channel')
    rr = np.random.default_rng(3)
    for k in range(16):   # (the sinews across its belly, and the green pods between them)
        i = 6 + int(k * 4.8); d = unit(top[i + 1] - top[i]); a_ = low[i] + (top[i] - low[i]) * 0.15; b_ = low[i] + (top[i] - low[i]) * 0.62
        for sg in (-1, 1):
            off = np.array([0, sg * (0.75 - 0.3 * S_[i]), 0])
            tube(M, 'steel', bez([a_ + off, (a_ + b_) / 2 + off * 1.4 + d * 1.2, b_ + off + d * 2.0], 10), np.linspace(0.42, 0.12, 10), 7, 'Sinew')
            if k % 3 == 1: gem(M, 'glow', (a_ + b_) / 2 + off * 1.3 - d * 0.8, (0, sg, 0), 0.45, 0.35)
    M.add('Guard', 'steel', *pw.box(np.array([0.2, 0, 5.2]), 1.6, 1.1, 0.8))
    pw.grip_wrap(M, 'leather', -6.0, 4.3, 0.75, 0.8)
    M.add('Pommel', 'steel', *pw.lathe([(-6.0, 0.75), (-6.6, 1.0), (-7.4, 0.0)], 16))
    mats = {'blade': f'diffuse={bD} normal={bN} spec=1.8 gloss=110 alpha=0 doublesided=0',
            'glow': f'diffuse={cD} normal={cN} glow={cG} emit=0.5,1,0.3 emitmult=1.6 spec=2 gloss=120 alpha=0 doublesided=0',
            'steel': f'diffuse={sD} normal={sN} spec=1.0 gloss=50 alpha=0 doublesided=0',
            'leather': f'diffuse={lD} normal={lN} spec=0.3 gloss=14 alpha=0 doublesided=0'}
    return pw.finish(M, 'rahgot_ref', mats, None, 'WeaponDagger')


def vokun():
    """(Vokun's Nightcaller's Scythe - his reference: a long crescent blade of dark iron with a broad edge of pale teal
    glass, a row of blood-red runes cut along its back; at its root a skull with eyes of cold light; a long crooked haft of
    black twisted wood bound in iron with red studs, a teal stone at its foot. The black smoke curling round it is its
    look)"""
    _tex_here()
    bD, bN, bG = edge_tex('vok2_blade', (38, 40, 46), (120, 220, 225), glow_rgb=(90, 220, 230), spine_rgb=(160, 30, 30), seed=181, band=0.45)
    wD, wN, wG = veinwood_tex('vok2_haft', (30, 26, 26), (150, 20, 20), seed=182, veins=3)
    sD, sN = pw.metal_tex('vok2_bone', (186, 192, 190), dark=0.4, seed=183)
    eD, eN, eG = flatglow_tex('vok2_eye', (110, 240, 240))
    M = Mesh()
    hp = bez([[0, 0, -30], [1.5, 0, -10], [-1.0, 0, 15], [2.0, 0, 40], [0.5, 0, 62], [1.5, 0, 74]], 120)
    L = arclen(hp)
    tube(M, 'haft', hp, 1.0 + 0.12 * np.sin(L * 1.3), 14, 'Haft')
    for z in (-12.0, 20.0, 50.0):
        i = int(np.argmin(np.abs(hp[:, 2] - z)))
        M.add('Band', 'bone', *g.axis_lathe([(-0.6, 1.1), (-0.4, 1.35), (0.4, 1.35), (0.6, 1.1)], hp[i], unit(hp[i + 1] - hp[i]), 18))
    gem(M, 'eye', hp[0] + [0, 0, -0.2], (0, 0, -1), 0.9, 1.6)
    # the skull at the blade's root
    sc_ = np.array([1.5, 0, 76.0])
    P, N, UV, F = g.axis_lathe([(-1.0, 0.0), (-0.9, 0.6), (-0.4, 1.0), (0.3, 0.95), (0.8, 0.7), (1.0, 0.0)], np.zeros(3), (0.2, 0, 1), 20)
    M.add('Skull', 'bone', P * [3.0, 2.6, 3.4] + sc_, N, UV, F)
    for sg in (-1, 1):
        gem(M, 'eye', sc_ + [sg * 1.0, 2.3, 0.6], (0.2 * sg, 1, 0), 0.6, 0.3)
    # the blade: from the skull out along -X and down in a long curve
    S_ = np.linspace(0, 1, 100)
    spine = np.stack([-1.0 - 46 * S_, np.zeros(100), 79.5 + 8 * np.sin(S_ * np.pi * 0.8) - 14 * S_ ** 2], 1)
    w = 8.5 * (1 - S_) ** 0.8 + 0.05
    edge = spine + np.stack([np.zeros(100), np.zeros(100), -w], 1) + np.stack([-0.3 * w, np.zeros(100), np.zeros(100)], 1) * S_[:, None]
    sweep_blade(M, 'blade', spine, edge, 1.6 * (1 - 0.6 * S_), (0, 1, 0), 'Blade', 23, bevel=0.5)
    mats = {'blade': f'diffuse={bD} normal={bN} glow={bG} emit=0.5,0.9,0.95 emitmult=1.2 spec=1.8 gloss=110 alpha=0 doublesided=0',
            'haft': f'diffuse={wD} normal={wN} glow={wG} emit=1,0.2,0.2 emitmult=0.6 spec=0.6 gloss=30 alpha=0 doublesided=0',
            'bone': f'diffuse={sD} normal={sN} spec=1.0 gloss=50 alpha=0 doublesided=0',
            'eye': f'diffuse={eD} normal={eN} glow={eG} emit=0.5,1,1 emitmult=2.0 spec=3 gloss=200 alpha=0 doublesided=0'}
    return pw.finish(M, 'vokun_ref', mats, None, 'WeaponBack')


def eclipse():
    """(Eclipse Edge, a greatsword now - Dec 7: "Eclipse Edge -> greatsword") his reference: a massive straight blade like a
    slab of polished steel, square-shouldered and blunt-pointed, set into a cupped collar; a long grip of stacked beads; a
    broad mushroom-cap pommel. The alternating frost and sun along it are its look"""
    _tex_here()
    bD, bN, _ = pw.blade_tex('ecl2_blade', (196, 196, 200), edge_rgb=(236, 236, 240), script=False, pattern='folded', seed=191)
    sD, sN = pw.metal_tex('ecl2_steel', (150, 140, 128), dark=0.5, seed=192)
    M = Mesh()
    S_ = np.linspace(0, 1, 120)
    half = 4.6 * np.where(S_ > 0.96, np.sqrt(np.clip(1 - ((S_ - 0.96) / 0.04) ** 2, 0, 1)) * 0.6 + 0.4 * (1 - (S_ - 0.96) / 0.04), 1.0) + 0.02
    for side in (-1, 1):
        sp = np.stack([np.zeros(120), np.zeros(120), 7.0 + 64 * S_], 1)
        ed = sp + np.stack([side * half, np.zeros(120), np.zeros(120)], 1)
        sweep_blade(M, 'blade', sp, ed, np.full(120, 2.4), (0, 1, 0), 'Blade', 17, bevel=0.18)
    M.add('Collar', 'steel', *pw.lathe([(4.0, 2.0), (5.0, 3.0), (6.5, 5.8), (7.6, 6.2), (8.4, 5.6), (8.6, 0.0)], 32))
    for k in range(10):
        z = -15.0 + k * 1.9
        M.add('Bead', 'steel', *pw.lathe([(z, 0.85), (z + 0.5, 1.15), (z + 1.4, 1.15), (z + 1.9, 0.85)], 18))
    M.add('Pommel', 'steel', *pw.lathe([(-15.0, 0.9), (-15.8, 1.6), (-16.4, 3.2), (-17.0, 3.4), (-17.6, 2.6), (-17.8, 0.0)], 28))
    mats = {'blade': f'diffuse={bD} normal={bN} spec=2.6 gloss=170 alpha=0 doublesided=0',
            'steel': f'diffuse={sD} normal={sN} spec=1.4 gloss=70 alpha=0 doublesided=0'}
    return pw.finish(M, 'eclipse_ref', mats, None, 'WeaponBack')


def frostmourn():
    """(the Frostmourn Rapier - his reference: a long needle of clear blue ice, crystal spurs breaking from it near the hilt
    as if the ice grew out of the guard; a guard of worked silver - a deep cup on one side and a knuckle-bow - a slim grip,
    a round knob for a pommel. Its cold breath is its look)"""
    _tex_here()
    bD, bN, bG = pw.blade_tex('frm2_blade', None, glow_rgb=(110, 190, 255), script=False, ice=True, seed=201)
    sD, sN = pw.metal_tex('frm2_silver', (186, 188, 194), dark=0.5, etch=braid(S=pw.TEXSIZE, n=22), seed=202)
    M = Mesh()
    pw.blade(M, 'ice', 6.5, 66.0, 1.8, 0.8, tip=0.5, jag=0.25, seed=20, name='Blade', ns=150, nx=17)
    rr = np.random.default_rng(4)
    for k in range(9):
        z = 7.0 + rr.random() * 16; sd = rr.choice([-1, 1])
        cone(M, 'ice', np.array([sd * 0.4, 0, z]), (sd * 0.8, rr.uniform(-0.4, 0.4), 1.0), 2.0 + rr.random() * 3.0, 0.45, 6, 'Spur', 0.2, (0, 0, 1))
    # the cup: half a dome on the blade side of the grip, and the knuckle-bow over the hand
    P, N, UV, F = g.axis_lathe([(0.0, 0.0), (0.6, 2.8), (1.6, 4.0), (2.8, 4.3), (3.4, 4.1)], np.array([0, 0, 6.6]), (0, 0, -1), 28)
    keep = (P[:, 1] - 0.0) > -0.6
    M.add('Cup', 'silver', P * [1, 0.9, 1] + [0, 0.8, 0], N, UV, F)
    bow = bez([(0.8, 0.5, 4.5), (2.6, 1.2, 1.0), (2.8, 1.4, -4.0), (1.2, 0.7, -8.4)], 30)
    tube(M, 'silver', bow, 0.32, 10, 'Bow')
    M.add('Grip', 'silver', *pw.lathe([(4.0, 0.6), (-8.4, 0.62)], 18))
    M.add('Pommel', 'silver', *pw.lathe([(-8.4, 0.6), (-8.9, 1.0), (-9.8, 1.25), (-10.8, 1.0), (-11.3, 0.0)], 20))
    mats = {'ice': f'diffuse={bD} normal={bN} glow={bG} emit=0.6,0.85,1 emitmult=1.4 spec=2.6 gloss=160 alpha=0 doublesided=0',
            'silver': f'diffuse={sD} normal={sN} spec=2.0 gloss=100 alpha=0 doublesided=0'}
    return pw.finish(M, 'frostmourn_ref', mats, None, 'WeaponSword')


def silverscythe():
    """(the Silver Reaping Scythe - his reference: a war-scythe like a great pick - a long crescent blade of bright silver
    running forward and down, a line of runes along it, a short hooked spike behind; a hub worked as a four-pointed star
    round a blue stone; a haft wrapped in brown leather above a long silver-scaled grip; a flared silver foot with a point.
    The silver flash on every 4th hit is its look)"""
    _tex_here()
    bD, bN, bG = pw.glyph_strip('slv2_runes', (200, 204, 214), glow_rgb=(170, 200, 255), seed=211)
    eD, eN, _ = edge_tex('slv2_blade', (172, 176, 188), (236, 238, 244), spine_rgb=(120, 124, 134), seed=212, band=0.25)
    sD, sN = pw.metal_tex('slv2_silver', (188, 190, 198), dark=0.4, seed=213)
    cD, cN = pw.metal_tex('slv2_scale', (150, 175, 190), dark=0.5, etch=braid(S=pw.TEXSIZE, n=30), seed=214)
    lD, lN = pw.leather_tex('slv2_grip', (82, 48, 30), seed=215)
    gD, gN, gG = flatglow_tex('slv2_gem', (90, 170, 255))
    M = Mesh()
    hc = np.array([0, 0, 64.0])
    # the haft: silver scales low, brown leather above, then the hub
    M.add('Scale', 'scale', *pw.lathe([(-14.0, 1.15), (4.0, 1.1)], 20))
    pw.grip_wrap(M, 'leather', 4.0, 60.0, 1.05, 2.2)
    for z in (-14.0, 4.0, 60.0):
        M.add('Ring', 'silver', *pw.lathe([(z - 0.6, 1.2), (z - 0.4, 1.5), (z + 0.4, 1.5), (z + 0.6, 1.2)], 20))
    M.add('Foot', 'silver', *pw.lathe([(-14.0, 1.2), (-15.5, 2.0), (-16.5, 2.6), (-17.0, 1.0), (-20.0, 0.0)], 22))
    # the hub: a four-pointed star round the stone
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        d = np.array([math.cos(a), 0, math.sin(a)])
        traced = [hc, hc + d * 5.5]
        sweep_blade(M, 'silver', np.array([hc + d * t for t in np.linspace(0, 5.0, 12)]), np.array([hc + d * t + np.cross(d, [0, 1, 0]) * 1.6 * (1 - t / 5.0) for t in np.linspace(0, 5.0, 12)]), 1.6, (0, 1, 0), 'Hub', 9, edge2=True)
        sweep_blade(M, 'silver', np.array([hc + d * t for t in np.linspace(0, 5.0, 12)]), np.array([hc + d * t - np.cross(d, [0, 1, 0]) * 1.6 * (1 - t / 5.0) for t in np.linspace(0, 5.0, 12)]), 1.6, (0, 1, 0), 'Hub', 9, edge2=True)
    for sg in (-1, 1):
        gem(M, 'gem', hc + [0, sg * 0.8, 0], (0, sg, 0), 1.0, 0.5)
    M.add('Ring', 'silver', *g.axis_lathe([(-0.6, 1.4), (-0.4, 1.8), (0.4, 1.8), (0.6, 1.4)], hc + [3.2, 0, 3.2], (0, 1, 0), 20))
    # the blade: from the hub forward (+X) and up, then sweeping down to its point; the back spike behind
    S_ = np.linspace(0, 1, 110)
    spine = bez([(2.0, 0, 67.0), (14.0, 0, 74.0), (30.0, 0, 75.5), (44.0, 0, 70.0), (52.0, 0, 60.0)], 110)
    w = 7.5 * (1 - S_) ** 0.75 + 0.05
    edge = spine + np.stack([np.zeros(110), np.zeros(110), -w], 1) * (1 - S_[:, None] * 0.3) + np.stack([-w * S_ * 0.8, np.zeros(110), np.zeros(110)], 1)
    sweep_blade(M, 'blade', spine, edge, 1.5 * (1 - 0.6 * S_), (0, 1, 0), 'Blade', 21, bevel=0.35)
    rs = spine + (edge - spine) * 0.3
    for sg in (-1, 1):   # (the runes, a strip on each face along the back)
        off = np.array([0, sg * 0.62, 0])
        Pq = np.concatenate([rs + off - (edge - spine) * 0.12, rs + off + (edge - spine) * 0.12]); n_ = len(rs)
        UVq = np.concatenate([np.stack([np.zeros(n_), S_ * 9], 1), np.stack([np.ones(n_), S_ * 9], 1)])
        Fq = [(i, i + 1, n_ + i) for i in range(n_ - 1)] + [(i + 1, n_ + i + 1, n_ + i) for i in range(n_ - 1)]
        M.add('Runes', 'runes', Pq, np.tile([0, sg, 0], (2 * n_, 1)), UVq, Fq)
    S2 = np.linspace(0, 1, 40)
    sp2 = bez([(-2.0, 0, 66.5), (-9.0, 0, 69.0), (-16.0, 0, 67.0), (-19.0, 0, 64.0)], 40)
    sweep_blade(M, 'blade', sp2, sp2 + np.stack([np.zeros(40), np.zeros(40), -2.4 * (1 - S2) - 0.05], 1), 1.3 * (1 - 0.5 * S2), (0, 1, 0), 'Back', 13)
    mats = {'blade': f'diffuse={eD} normal={eN} spec=2.4 gloss=160 alpha=0 doublesided=0',
            'runes': f'diffuse={bD} normal={bN} glow={bG} emit=0.7,0.8,1 emitmult=0.8 spec=1.5 gloss=80 alpha=blend doublesided=0',
            'silver': f'diffuse={sD} normal={sN} spec=2.0 gloss=100 alpha=0 doublesided=0',
            'scale': f'diffuse={cD} normal={cN} spec=1.8 gloss=90 alpha=0 doublesided=0',
            'leather': f'diffuse={lD} normal={lN} spec=0.3 gloss=14 alpha=0 doublesided=0',
            'gem': f'diffuse={gD} normal={gN} glow={gG} emit=0.5,0.8,1 emitmult=1.6 spec=3 gloss=200 alpha=0 doublesided=0'}
    return pw.finish(M, 'silverscythe_ref', mats, None, 'WeaponBack')


def bone_tex(name, seed=0):
    D, N = pw.metal_tex(name, (184, 170, 140), dark=0.65, seed=seed)
    return D, N


def wyrmspine_pike():
    """(the Wyrmspine Pike - his reference: a pike grown from a dragon's spine - a shaft of stacked vertebrae, each with its
    ridge, bound in leather near the middle; at its head a long point of dragon bone, its edges a row of hooked barbs, its
    body pierced with holes like bone worn hollow; a small spike at its foot)"""
    _tex_here()
    oD, oN = bone_tex('wsp2_bone', 221)
    lD, lN = pw.leather_tex('wsp2_wrap', (60, 44, 32), seed=222)
    M = Mesh()
    for k in range(44):   # (the vertebrae, foot to head)
        z = -40.0 + k * 2.3
        M.add('Vert', 'bone', *pw.lathe([(z, 0.75), (z + 0.35, 1.15), (z + 1.0, 1.25), (z + 1.7, 1.1), (z + 2.3, 0.75)], 14))
        cone(M, 'bone', np.array([0, 0, z + 1.1]), (0.0, 1.0, 0.4), 1.2, 0.4, 6, 'Ridge', 0.3, (0, 0, 1))
        for sd in (-1, 1): cone(M, 'bone', np.array([0, 0, z + 1.1]), (sd, 0, 0.2), 0.9, 0.3, 6, 'Stub', 0.0)
    pw.grip_wrap(M, 'leather', 18.0, 30.0, 1.35, 1.2)
    cone(M, 'bone', np.array([0, 0, -40.0]), (0, 0, -1), 6.0, 0.8, 8, 'Foot')
    # the head: a long bone point between rows of hooked barbs
    S_ = np.linspace(0, 1, 120)
    half = 3.6 * (1 - S_) ** 0.75 + 0.9 * np.sin(S_ * np.pi) + 0.03
    for side in (-1, 1):
        sp = np.stack([np.zeros(120), np.zeros(120), 61.0 + 38 * S_], 1)
        ed = sp + np.stack([side * half, np.zeros(120), np.zeros(120)], 1)
        sweep_blade(M, 'bone', sp, ed, 1.6 * (1 - 0.6 * S_), (0, 1, 0), 'Head', 13, bevel=0.5)
        for k in range(9):
            sk = 0.05 + k * 0.09
            z = 61.0 + 38 * sk; x = side * (3.6 * (1 - sk) ** 0.75 + 0.9 * math.sin(sk * math.pi))
            cone(M, 'bone', np.array([x * 0.8, 0, z]), (side * 1.0, 0, -0.5), 3.6 * (1 - sk * 0.6), 0.55, 6, 'Barb', 0.7, (0, 0, 1))
    for k in range(5):   # (the holes: dark pits each side)
        z = 64.0 + k * 3.5
        for sg in (-1, 1):
            Pq, Nq, UVq, Fq = g.axis_lathe([(0.0, 0.0), (0.05, 0.45 - 0.05 * k), (0.1, 0.0)], np.array([0, sg * 0.7, z]), (0, sg, 0), 12)
            M.add('Hole', 'wrap', Pq, Nq, UVq, Fq)
    M.add('Collar', 'bone', *pw.lathe([(59.0, 1.3), (60.0, 2.0), (61.5, 1.8)], 14))
    mats = {'bone': f'diffuse={oD} normal={oN} spec=0.9 gloss=40 alpha=0 doublesided=0',
            'leather': f'diffuse={lD} normal={lN} spec=0.3 gloss=14 alpha=0 doublesided=0',
            'wrap': f'diffuse={lD} normal={lN} spec=0.1 gloss=10 alpha=0 doublesided=0'}
    return pw.finish(M, 'wyrmspine_ref', mats, None, 'WeaponBack')


def wanderstar():
    """(the Wandering Star - his reference: a slender wand of dark polished wood with fittings of old gold - a long ringed
    ferrule at its foot, carved collars along it - and at its tip a small five-pointed star of gold, from which the golden
    sparks rise (its look))"""
    keep = (g.WORK, pw.TEXSIZE)
    from tabletweapons import wood_tex
    g.WORK = keep[0]; pw.TEXSIZE = keep[1]
    _tex_here()
    gD, gN = pw.metal_tex('wst2_gold', (196, 150, 70), dark=0.4, seed=231)
    wD, wN = wood_tex('wst2_wood', (90, 50, 30), seed=232)[:2]
    _tex_here()
    M = Mesh()
    M.add('Wood', 'wood', *pw.lathe([(-6.0, 0.55), (26.0, 0.42)], 18))
    M.add('Ferrule', 'gold', *pw.lathe([(-14.0, 0.0), (-13.6, 0.3), (-12.0, 0.45), (-10.5, 0.6), (-9.6, 0.42), (-8.4, 0.62), (-7.2, 0.5), (-6.0, 0.62)], 18))
    for z in (-3.0, 4.0, 12.0, 20.0):
        M.add('Collar', 'gold', *pw.lathe([(z - 0.5, 0.5), (z - 0.3, 0.7), (z + 0.3, 0.7), (z + 0.5, 0.5)], 18))
    M.add('Crown', 'gold', *pw.lathe([(26.0, 0.42), (27.2, 0.75), (28.0, 0.6), (28.4, 0.3)], 18))
    sc = np.array([0, 0, 29.6])
    for k in range(5):   # (the star: five points in the wand's plane, faceted)
        a = math.pi / 2 + k * 2 * math.pi / 5
        d = np.array([math.cos(a), 0, math.sin(a)])
        for sd in (-1, 1):
            perp = np.cross(d, [0, 1, 0]) * sd
            sp = np.array([sc + d * t for t in np.linspace(0, 1.6, 10)])
            ed = np.array([sc + d * t + perp * 0.6 * (1 - t / 1.6) for t in np.linspace(0, 1.6, 10)])
            sweep_blade(M, 'gold', sp, ed, 0.5 * (1 - np.linspace(0, 1, 10) * 0.8), (0, 1, 0), 'Star', 7, edge2=True)
    mats = {'gold': f'diffuse={gD} normal={gN} spec=2.0 gloss=90 alpha=0 doublesided=0',
            'wood': f'diffuse={wD} normal={wN} spec=1.0 gloss=60 alpha=0 doublesided=0'}
    return pw.finish(M, 'wanderstar_ref', mats, None, 'WeaponSword')


def rimewick_trident():
    """(the Rimewick Quarterstaff, a trident now - Dec 7: "Rimewick -> trident") his reference: a staff with a head of clear
    blue ice grown in long crystal spikes like a trident's tines, a haft wrapped in red cord between faceted ice collars, and
    an ice spike at its foot. Its frost is its look"""
    _tex_here()
    bD, bN, bG = pw.blade_tex('rmw2_ice', None, glow_rgb=(110, 190, 255), script=False, ice=True, seed=241)
    rD, rN = pw.leather_tex('rmw2_cord', (150, 30, 40), seed=242)
    M = Mesh()
    M.add('Haft', 'cord', *pw.lathe([(-34.0, 1.0), (54.0, 1.0)], 18))
    def collar(z, h, r):
        M.add('Collar', 'ice', *g.axis_lathe([(0.0, 1.0), (h * 0.3, r), (h * 0.7, r * 0.9), (h, 1.0)], np.array([0, 0, z]), (0, 0, 1), 6))
    collar(-36.0, 5.0, 2.1); collar(-8.0, 4.0, 1.8); collar(22.0, 4.0, 1.8); collar(52.0, 6.0, 2.4)
    M.add('Foot', 'ice', *g.axis_lathe([(0.0, 1.8), (2.0, 1.4), (9.0, 0.0)], np.array([0, 0, -36.0]), (0, 0, -1), 6))
    # the tines: a long centre spike and others fanning from the head, each a faceted crystal
    head = np.array([0, 0, 58.0])
    rr = np.random.default_rng(6)
    for ang, ln, r in ((0.0, 26.0, 1.6), (0.32, 18.0, 1.2), (-0.32, 18.0, 1.2), (0.55, 12.0, 1.0), (-0.55, 12.0, 1.0), (0.18, 14.0, 0.8), (-0.18, 14.0, 0.8)):
        d = np.array([math.sin(ang), rr.uniform(-0.15, 0.15), math.cos(ang)])
        M.add('Tine', 'ice', *g.axis_lathe([(0.0, r), (ln * 0.25, r * 1.15), (ln * 0.7, r * 0.6), (ln, 0.0)], head, unit(d), 5))
    collar(55.0, 4.0, 2.6)
    mats = {'ice': f'diffuse={bD} normal={bN} glow={bG} emit=0.6,0.85,1 emitmult=1.3 spec=2.6 gloss=160 alpha=0 doublesided=0',
            'cord': f'diffuse={rD} normal={rN} spec=0.4 gloss=20 alpha=0 doublesided=0'}
    return pw.finish(M, 'rimewick_ref', mats, None, 'WeaponBack')


def javelin():
    """(the Wyrmspine Javelin, Destruction's wonder - his reference: a javelin with a leaf-shaped head of gold-edged steel,
    teal runes glowing down its middle, two gold wings curling back from its base; a shaft bound in crimson cord with
    gold lattice, a panel of teal runes along it; gold collars and a gold butt-spike. The ribbons of light round it are
    its look)"""
    keep = (g.WORK, pw.TEXSIZE); pw.TEXSIZE = 4096
    _tex_here()
    hD, hN, hG = pw.blade_tex('jav2_head', (150, 200, 210), edge_rgb=(225, 190, 110), glow_rgb=(90, 240, 235), script=True, pattern='mist', seed=251)
    gD, gN = pw.metal_tex('jav2_gold', (205, 160, 80), dark=0.35, seed=252)
    cD, cN = pw.metal_tex('jav2_cord', (140, 26, 40), dark=0.5, etch=braid(S=pw.TEXSIZE, n=10), seed=253)
    rD, rN, rG = pw.glyph_strip('jav2_runes', (40, 60, 64), glow_rgb=(90, 240, 235), seed=254)
    M = Mesh()
    M.add('Shaft', 'cord', *pw.lathe([(-28.0, 0.95), (40.0, 0.95)], 22, uvs=(1.0, 12.0, 0, 0)))
    for z in (-28.0, -6.0, 18.0, 40.0):
        M.add('Collar', 'gold', *pw.lathe([(z - 1.0, 1.0), (z - 0.6, 1.3), (z + 0.6, 1.3), (z + 1.0, 1.0)], 22))
    for sg in (-1, 1):   # (the rune panels down the shaft)
        M.add('Runes', 'runes', *pw.box(np.array([0, sg * 0.96, 6.0]), 0.5, 0.03, 9.0))
    M.add('Butt', 'gold', *pw.lathe([(-28.0, 0.9), (-29.5, 1.2), (-31.0, 0.6), (-35.0, 0.0)], 18))
    M.add('Socket', 'gold', *pw.lathe([(40.0, 1.0), (42.0, 1.15), (43.5, 1.5), (44.2, 1.0)], 22))
    pw.blade(M, 'head', 44.0, 22.0, 5.4, 1.1, tip=0.75, seed=25, name='Head', ns=100, nx=25, single=0.0)
    for side in (-1, 1):   # (the gold wings at the head's base, curling back)
        wing(M, 'gold', 46.0, side, 3.8, -3.6, 1.2, 0.9, curl=-1.2, p_=1.3, root=0.9)
        scroll(M, 'gold', np.array([side * 4.4, 0, 40.0]), 0.7, side, 1.0, 0.25)
    mats = {'head': f'diffuse={hD} normal={hN} glow={hG} emit=0.4,1,0.95 emitmult=1.4 spec=2.4 gloss=150 alpha=0 doublesided=0',
            'gold': f'diffuse={gD} normal={gN} spec=2.0 gloss=90 alpha=0 doublesided=0',
            'cord': f'diffuse={cD} normal={cN} spec=0.8 gloss=40 alpha=0 doublesided=0',
            'runes': f'diffuse={rD} normal={rN} glow={rG} emit=0.4,1,0.95 emitmult=1.4 spec=1.5 gloss=80 alpha=0 doublesided=0'}
    pw.TEXSIZE = keep[1]
    return pw.finish(M, 'javelin_ref', mats, None, 'WeaponBack')


def soulcaller():
    """(the Soulcaller's Staff, the Summoner's wonder - his reference: a staff of black twisted strands, as if roots or
    sinews had been wound into a shaft, splitting at the head into a nest of thorned tendrils that cradle a sphere of blue
    soul-light; the strands fray to a jagged foot. The wisps it draws in are its look)"""
    keep = (g.WORK, pw.TEXSIZE); pw.TEXSIZE = 4096
    _tex_here()
    wD, wN, wG = veinwood_tex('soul2_wood', (28, 28, 34), (90, 110, 255), seed=261, veins=2)
    oD, oN, oG = nebula_tex('soul2_orb', 262)
    M = Mesh()
    hc = np.array([0, 0, 66.0])
    rr = np.random.default_rng(8)
    for k in range(5):   # (the strands, wound round each other up the shaft, flaring apart into the head's cage)
        ph = 2 * math.pi * k / 5
        zz = np.linspace(-30, 60, 160)
        tw = (zz + 30) / 90 * 2 * math.pi * 3.0 + ph
        rad = 1.25 + 0.3 * np.sin(zz * 0.4 + k)
        P = np.stack([rad * np.cos(tw), rad * np.sin(tw), zz], 1)
        # the head: each strand bows out round the orb and hooks in over it
        a = ph
        cage = [P[-1], hc + np.array([math.cos(a) * 4.2, math.sin(a) * 4.2, -3.5]), hc + np.array([math.cos(a + 0.6) * 5.0, math.sin(a + 0.6) * 5.0, 1.0]), hc + np.array([math.cos(a + 1.0) * 2.6, math.sin(a + 1.0) * 2.6, 6.0 + rr.random() * 3])]
        path = np.vstack([P, bez(cage, 40)[1:]])
        r_ = np.concatenate([np.full(160, 0.95), np.linspace(0.95, 0.08, 39)])
        tube(M, 'wood', path, r_, 10, 'Strand')
        for t in (0.3, 0.55, 0.8):   # (thorns along the cage's arms)
            q = bez(cage, 40)[int(t * 39)]
            cone(M, 'wood', q, (q - hc) + np.array([0, 0, 1.0]), 1.6, 0.25, 6, 'Thorn', 0.3, (0, 0, 1))
    for k in range(4):   # (the frayed foot)
        a = 2 * math.pi * k / 4
        cone(M, 'wood', np.array([0, 0, -29.0]), (math.cos(a) * 0.3, math.sin(a) * 0.3, -1.0), 5.0 + k, 0.5, 6, 'Root', 0.3, (math.cos(a), math.sin(a), 0))
    P, N, UV, F = g.axis_lathe([(-1.0, 0.0), (-0.92, 0.39), (-0.7, 0.71), (-0.38, 0.92), (0.0, 1.0), (0.38, 0.92), (0.7, 0.71), (0.92, 0.39), (1.0, 0.0)], np.zeros(3), (0.3, 0.2, 1), 28)
    M.add('Orb', 'orb', P * 2.8 + hc + [0, 0, 1.0], N, UV * [2, 1], F)
    mats = {'wood': f'diffuse={wD} normal={wN} glow={wG} emit=0.5,0.6,1 emitmult=0.7 spec=1.4 gloss=60 alpha=0 doublesided=0',
            'orb': f'diffuse={oD} normal={oN} glow={oG} emit=0.5,0.6,1 emitmult=2.2 spec=3 gloss=220 alpha=0 doublesided=0'}
    pw.TEXSIZE = keep[1]
    return pw.finish(M, 'soulcaller_ref', mats, None, 'WeaponBack')


def slayer():
    """(the Dragon Slayer, the Spellsword's wonder - his reference: a broad straight blade of dark steel, its edges burning
    like embers; a guard of old bronze with two wings swept down along the blade and a carved boss; a grip wrapped in dark
    green; a pointed pommel set with a green stone. The fire running up its edges is its look)"""
    keep = (g.WORK, pw.TEXSIZE); pw.TEXSIZE = 4096
    _tex_here()
    bD, bN, bG = pw.blade_tex('sly2_blade', (90, 70, 56), edge_rgb=(255, 170, 60), glow_rgb=(255, 140, 40), script=True, pattern='folded', seed=271)
    zD, zN = pw.metal_tex('sly2_bronze', (176, 136, 70), dark=0.55, seed=272)
    lD, lN = pw.leather_tex('sly2_grip', (34, 64, 48), seed=273)
    eD, eN, eG = flatglow_tex('sly2_gem', (40, 200, 120))
    M = Mesh()
    pw.blade(M, 'blade', 6.5, 64.0, 6.0, 1.2, tip=0.13, fuller=0.7, seed=27, name='Blade', ns=150, nx=29)
    M.add('Boss', 'bronze', *g.axis_lathe([(-1.2, 0.0), (-1.2, 2.4), (-0.5, 2.8), (0.5, 2.8), (1.2, 2.4), (1.2, 0.0)], np.array([0, 0, 6.0]), (0, 1, 0), 6))
    for side in (-1, 1):
        wing(M, 'bronze', 7.0, side, 6.5, 3.5, 1.6, 1.4, curl=1.4, p_=1.2, root=2.0)
    M.add('Collar', 'bronze', *pw.lathe([(3.0, 1.2), (4.0, 1.6), (4.6, 1.4)], 20))
    pw.grip_wrap(M, 'leather', -11.0, 3.0, 0.9, 0.8)
    M.add('Pommel', 'bronze', *pw.lathe([(-11.0, 0.9), (-11.8, 1.4), (-12.8, 1.1), (-15.0, 0.0)], 6))
    gem(M, 'gem', (0, 0.9, -12.3), (0, 1, 0), 0.55, 0.3); gem(M, 'gem', (0, -0.9, -12.3), (0, -1, 0), 0.55, 0.3)
    mats = {'blade': f'diffuse={bD} normal={bN} glow={bG} emit=1,0.6,0.25 emitmult=1.0 spec=1.8 gloss=100 alpha=0 doublesided=0',
            'bronze': f'diffuse={zD} normal={zN} spec=1.8 gloss=80 alpha=0 doublesided=0',
            'leather': f'diffuse={lD} normal={lN} spec=0.3 gloss=14 alpha=0 doublesided=0',
            'gem': f'diffuse={eD} normal={eN} glow={eG} emit=0.4,1,0.6 emitmult=1.4 spec=3 gloss=200 alpha=0 doublesided=0'}
    pw.TEXSIZE = keep[1]
    return pw.finish(M, 'slayer_ref', mats, None, 'WeaponSword')


def scales_mask(S=4096, n=24):
    """overlapping dragon scales (0..1, their outlines high), tiling"""
    v, u = (np.mgrid[0:S, 0:S].astype(np.float32) + 0.5) / S
    uu = u * n; vv = v * n
    row = np.floor(vv); uu = uu + 0.5 * (row % 2)
    fu = uu % 1.0 - 0.5; fv = vv % 1.0
    d = np.sqrt(fu ** 2 + (fv - 0.1) ** 2 * 1.2)
    return np.clip(1 - np.abs(d - 0.5) / 0.06, 0, 1)


def bane():
    """(Alduin's Bane - his reference: a great sword of dragon-red steel, its blade broad and swelling to a clipped, swept
    point, its flat carved in dragon scales between bright silver edges; its guard a red dragon's claws gripping the blade's
    root; a long grip bound in dark red; for a pommel a horned dragon's head. The fire-dragon rising from it is its look)"""
    keep = (g.WORK, pw.TEXSIZE); pw.TEXSIZE = 4096
    _tex_here()
    eD, eN, _ = edge_tex('bane2_blade', (150, 24, 30), (236, 230, 228), spine_rgb=(200, 160, 90), seed=281, band=0.12, S=4096)
    sD, sN = pw.metal_tex('bane2_red', (160, 30, 34), dark=0.6, etch=scales_mask(pw.TEXSIZE), seed=282)
    lD, lN = pw.leather_tex('bane2_grip', (90, 20, 30), seed=283)
    gD, gN = pw.metal_tex('bane2_gold', (200, 156, 70), dark=0.4, seed=284)
    M = Mesh()
    S_ = np.linspace(0, 1, 140)
    back = np.stack([-3.0 - 0.8 * np.sin(S_ * np.pi) + 4.0 * np.clip((S_ - 0.86) / 0.14, 0, 1) ** 1.6, np.zeros(140), 8.0 + 74 * S_], 1)
    edge = np.stack([5.0 + 3.2 * np.sin(S_ * np.pi * 0.9), np.zeros(140), 8.0 + 74 * S_ + 6.0 * S_ ** 6], 1)
    edge[-1] = back[-1] = (back[-1] + edge[-1]) / 2
    mid = (back + edge) / 2
    sweep_blade(M, 'blade', mid, edge, 2.2 * (1 - 0.45 * S_), (0, 1, 0), 'Blade', 19, bevel=0.3)
    sweep_blade(M, 'blade', mid, back, 2.2 * (1 - 0.45 * S_), (0, 1, 0), 'Blade', 19, bevel=0.3)
    for sg in (-1, 1):   # (the scaled panel inlaid on each flat)
        inset = mid + (edge - mid) * 0.0
        Pq = np.concatenate([mid + (back - mid) * 0.55 + [0, sg * 1.12 * 0.6, 0], mid + (edge - mid) * 0.55 + [0, sg * 1.12 * 0.6, 0]])[:]
        n_ = 140; UVq = np.concatenate([np.stack([np.zeros(n_), S_ * 6], 1), np.stack([np.ones(n_) * 0.5, S_ * 6], 1)])
        Fq = [(i, i + 1, n_ + i) for i in range(n_ - 8)] + [(i + 1, n_ + i + 1, n_ + i) for i in range(n_ - 8)]
        M.add('Scales', 'red', Pq, np.tile([0, sg, 0], (2 * n_, 1)), UVq, Fq)
    # the guard: dragon claws (curved talons) gripping the blade's root from each side, on a red block
    M.add('Guard', 'red', *pw.box(np.array([0, 0, 6.5]), 4.5, 1.8, 1.6))
    for side in (-1, 1):
        for k in range(3):
            base = np.array([side * (2.0 + k * 1.2), 0, 7.6])
            cone(M, 'gold', base, (side * 0.2, (k - 1) * 0.5, 1.0), 4.5 - k * 0.8, 0.55, 8, 'Talon', 0.7, (-side, 0, 0))
        cone(M, 'red', np.array([side * 4.0, 0, 6.5]), (side, 0, -0.4), 4.0, 1.0, 8, 'Horn', 0.6, (0, 0, -1))
    pw.grip_wrap(M, 'leather', -16.0, 5.0, 1.1, 1.1)
    for z in (-16.2, 5.1):
        M.add('Ring', 'gold', *pw.lathe([(z - 0.5, 1.1), (z - 0.3, 1.4), (z + 0.3, 1.4), (z + 0.5, 1.1)], 22))
    # the pommel: a horned dragon's head looking back along the grip
    hc = np.array([0, 0, -19.0])
    P, N, UV, F = g.axis_lathe([(-3.2, 0.0), (-2.8, 1.2), (-1.4, 2.0), (0.6, 2.2), (2.2, 1.6), (3.0, 0.0)], np.zeros(3), (-0.8, 0, -0.6), 18)
    M.add('Head', 'red', P * [1, 0.75, 1] + hc, N, UV, F)
    for sd in (-1, 1):
        cone(M, 'gold', hc + [-0.5, sd * 1.2, 1.2], (0.5, sd * 0.6, 1.0), 4.0, 0.5, 8, 'Horn', 0.5, (0, 0, -1))
    mats = {'blade': f'diffuse={eD} normal={eN} spec=2.0 gloss=120 alpha=0 doublesided=0',
            'red': f'diffuse={sD} normal={sN} spec=1.6 gloss=80 alpha=0 doublesided=0',
            'gold': f'diffuse={gD} normal={gN} spec=2.0 gloss=90 alpha=0 doublesided=0',
            'leather': f'diffuse={lD} normal={lN} spec=0.4 gloss=18 alpha=0 doublesided=0'}
    pw.TEXSIZE = keep[1]
    return pw.finish(M, 'bane_ref', mats, None, 'WeaponBack')


ALL = {'scythe': scythe, 'singularity': singularity, 'carian_wand': carian_wand, 'spell_longsword': spell_longsword, 'flask_pistol': flask_pistol, 'krosis': krosis, 'volsung': volsung, 'zahkriisos': zahkriisos, 'nahkriin': nahkriin, 'otar': otar, 'hevnoraak': hevnoraak, 'vahlok': vahlok, 'morokei': morokei, 'rahgot': rahgot, 'vokun': vokun, 'eclipse': eclipse, 'frostmourn': frostmourn, 'silverscythe': silverscythe, 'wyrmspine_pike': wyrmspine_pike, 'wanderstar': wanderstar, 'rimewick_trident': rimewick_trident, 'javelin': javelin, 'soulcaller': soulcaller, 'slayer': slayer, 'bane': bane}

if __name__ == '__main__':
    for n in (sys.argv[1:] or ALL):
        ALL[n]()
