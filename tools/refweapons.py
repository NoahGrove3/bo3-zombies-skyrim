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


ALL = {'scythe': scythe, 'singularity': singularity, 'carian_wand': carian_wand, 'spell_longsword': spell_longsword}

if __name__ == '__main__':
    for n in (sys.argv[1:] or ALL):
        ALL[n]()
