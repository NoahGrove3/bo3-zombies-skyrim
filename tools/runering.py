"""(Noah, Dec 16: the Echo Altar trials redesigned - Hold the Light kept as the soul box in the ring, "but the ring needs to be a 3D 4k
floating circle of runic symbols attached to a spectral band that fills up smooth the closer the trial is to being completed")

  runering.nif   a ring floating a little over the ground, R units out: a spectral band (a ribbon of pale light standing upright, its
                 wisps flowing round the ring between two bright rails) and, set into it every other step, runes of the Tongues
                 standing on the band facing out - 96 steps, each its own node S00..S95 with D (unlit: the band a faint thread, the
                 rune a ghost) and L (lit: the band bright, the rune burning) children; src/Curse.cpp lights the steps round from the
                 north as the trial fills, the step it is passing through faded in by how far into it the trial is (its light scaled), and turns the
                 whole ring slowly. Its runes and band at 4K (a 4096 x 2048 atlas, a 2048-long band).

    python3 tools/runering.py            -> assets/fx/Meshes/CurseOfAlduin/trial/runering.nif, Textures/CurseOfAlduin/trial/rr_*.dds
    python3 tools/runering.py preview    -> build/trialfx/runering_preview.mp4 (the ring filling, as the game lights it)"""
import math, pathlib, subprocess, sys
import numpy as np
from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from weaponfx import fbm, smooth, warp_sample

ROOT = pathlib.Path(__file__).resolve().parent.parent
TEX = ROOT / 'assets' / 'fx' / 'Textures' / 'CurseOfAlduin' / 'trial'
MESH = ROOT / 'assets' / 'fx' / 'Meshes' / 'CurseOfAlduin' / 'trial'
WORK = ROOT / 'build' / 'trialfx'
GT = 'CurseOfAlduin\\trial\\'
TOOLS = pathlib.Path('/home/claude/tools')
R = 700.0          # (the ring as built; the game scales it to the trial's radius)
ZC = 80.0          # the band's middle, over the ground
SEGS = 96
BAND_H = 17.0      # half the band's height
RUNE = 40.0        # half a rune's size
CELL = 512         # a rune's cell in the atlas (8 x 4 = 4096 x 2048)


def save(rgba, name):
    import assets
    TEX.mkdir(parents=True, exist_ok=True); WORK.mkdir(parents=True, exist_ok=True)
    im = Image.fromarray((np.clip(rgba, 0, 1) * 255).astype(np.uint8), 'RGBA')
    assets.write_dds_mips(im, TEX / f'{name}.dds', 'DXT5')
    im.save(WORK / f'{name}.png')


def grey(v, a):
    v = np.clip(v, 0, 1); return np.dstack([v, v, v, np.clip(a, 0, 1)])


def palette():
    """the band's spectral light: deep blue at its thinnest, ice-cyan through it, white at the heart"""
    stops = [(0.0, (0.02, 0.05, 0.16)), (0.3, (0.08, 0.30, 0.82)), (0.58, (0.32, 0.74, 1.0)), (0.84, (0.78, 0.95, 1.0)), (1.0, (1.0, 1.0, 1.0))]
    x = (np.arange(256) + 0.5) / 256; v = (np.arange(64) + 0.5) / 64
    rgb = np.zeros((64, 256, 3)); pos = x[None, :] * (0.55 + 0.45 * v[:, None])
    for i in range(3): rgb[..., i] = np.interp(pos, [s[0] for s in stops], [s[1][i] for s in stops])
    a = np.clip(x[None, :] * 1.25, 0, 1) * (0.25 + 0.75 * v[:, None])
    TEX.mkdir(parents=True, exist_ok=True)
    Image.fromarray((np.dstack([rgb, a]) * 255).astype(np.uint8), 'RGBA').save(TEX / 'pal_rr.dds')
    return np.dstack([rgb, a])


def runes():
    """32 glyphs of the Tongues, each in a 512 cell: strokes cut like dragon script - a tapered spine, claws off it, a wedge or a dot -
    each a hot thin line in its own close bloom (the stroke's light, no disc behind it); crisp at 4K"""
    C = CELL
    atlas = np.zeros((4 * C, 8 * C), np.float32)
    rng = np.random.default_rng(71)
    yy, xx = np.mgrid[0:C, 0:C].astype(np.float32)
    def stroke(a, b, w0, w1):
        pa = np.dstack([xx - a[0], yy - a[1]]); ba = np.array(b, np.float32) - np.array(a, np.float32)
        t = np.clip((pa @ ba) / max(1e-6, float(ba @ ba)), 0, 1)
        d = np.hypot(xx - (a[0] + ba[0] * t), yy - (a[1] + ba[1] * t))
        return d / (w0 + (w1 - w0) * t)       # (in units of the stroke's own width: tapered from a to b)
    for g in range(32):
        dn = np.full((C, C), 1e9, np.float32)
        cx, cy, s = C / 2, C / 2, C * 0.33
        top = (cx + rng.uniform(-0.15, 0.15) * s, cy - s); bot = (cx + rng.uniform(-0.15, 0.15) * s, cy + s)
        strokes = [(top, bot, 24.0, 11.0)]
        for k in range(rng.integers(2, 4)):
            t = rng.uniform(0.12, 0.8)
            p = (top[0] + (bot[0] - top[0]) * t, top[1] + (bot[1] - top[1]) * t)
            side = rng.choice([-1, 1]); ang = side * rng.uniform(0.6, 1.15)
            L = s * rng.uniform(0.6, 1.0)
            q = (p[0] + math.sin(ang) * L, p[1] - math.cos(ang) * L * 0.55)
            bend = rng.uniform(0.18, 0.32) * L * side
            mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
            nx_, ny_ = -(q[1] - p[1]) / L, (q[0] - p[0]) / L
            ctl = (mx + nx_ * bend, my + ny_ * bend)
            pts = [((1 - t_) ** 2 * p[0] + 2 * (1 - t_) * t_ * ctl[0] + t_ * t_ * q[0], (1 - t_) ** 2 * p[1] + 2 * (1 - t_) * t_ * ctl[1] + t_ * t_ * q[1]) for t_ in np.linspace(0, 1, 7)]
            for j in range(6):
                strokes.append((pts[j], pts[j + 1], 20.0 - 15.0 * j / 6, 20.0 - 15.0 * (j + 1) / 6))   # (a claw: thick at the spine, curving to a point)
        if rng.random() < 0.6:
            px = cx + rng.choice([-1, 1]) * s * 0.78; py = cy + rng.uniform(-0.4, 0.4) * s
            strokes.append(((px, py - s * 0.12), (px, py + s * 0.12), 16.0, 16.0))
        if rng.random() < 0.35:
            strokes.append(((cx - s * 0.5, cy + s * 0.55), (cx + s * 0.5, cy + s * 0.55), 14.0, 14.0))
        for a_, b_, w0, w1 in strokes: dn = np.minimum(dn, stroke(a_, b_, w0, w1))
        line = smooth(1.15, 0.75, dn)                              # (the cut itself, sharp-edged)
        core = np.exp(-(dn / 0.45) ** 2)                            # (white-hot down its middle)
        bloom = np.exp(-(dn / 2.6) ** 2) * 0.32 + np.exp(-dn / 6.0) * 0.08
        fade = smooth(0.0, 24.0, np.minimum(np.minimum(xx, C - 1 - xx), np.minimum(yy, C - 1 - yy)))
        r_, c_ = divmod(g, 8)
        atlas[r_ * C:(r_ + 1) * C, c_ * C:(c_ + 1) * C] = np.clip(line * 0.85 + core * 0.4 + bloom, 0, 1) * fade
        if g == 0: core0 = core
    v = np.clip(0.42 + 0.58 * np.clip(atlas * 1.1, 0, 1), 0, 1)
    save(grey(v, atlas), 'rr_runes')
    return np.dstack([v, v, v, atlas])


def band():
    """the spectral band (v along the ring, wraps; u up it): two bright rails at its edges, and between them wisps of light flowing
    round the ring, drawn out along it and torn"""
    H, Wd = 2048, 256
    u = np.linspace(-1, 1, Wd, dtype=np.float32)[None, :].repeat(H, 0)
    w1 = fbm(H, Wd, 6, 2, 503)
    wisps = warp_sample(fbm(H, Wd, 24, 4, 509), (w1 - 0.5) * 18, (w1 - 0.5) * 90)
    wisps = np.clip(wisps * 1.8 - 0.62, 0, 1)
    rails = np.exp(-((np.abs(u) - 0.86) / 0.045) ** 2)
    mid = np.exp(-(u / 0.1) ** 2) * 0.35
    edge = smooth(1.0, 0.95, np.abs(u))
    a = np.clip(rails * 1.0 + wisps * 0.8 * smooth(1.0, 0.7, np.abs(u)) + mid, 0, 1) * edge
    g = np.clip(0.4 + 0.6 * np.clip(rails + wisps * 0.7 + mid, 0, 1), 0, 1)
    save(grey(g, a), 'rr_band')
    return grey(g, a)


def geometry():
    """[(name, parent, tex, brightness, verts [(x,y,z,u,v,a)], tris, extra)] and the nodes [(name, parent, x, y, z)]"""
    nodes, shapes = [], []
    da = 2 * math.pi / SEGS; k = 3; REP = 16.0
    for i in range(SEGS):
        a0 = i * da; ac = a0 + da / 2
        cx, cy = math.cos(ac) * R, math.sin(ac) * R
        S = f'S{i:02d}'
        nodes += [(S, 'FX', cx, cy, 0.0), (S + 'D', S, 0, 0, 0), (S + 'L', S, 0, 0, 0)]
        def ribbon(hh, rep):
            V, T = [], []
            for j in range(k + 1):
                a = a0 + da * j / k
                vv = (i * k + j) / (SEGS * k) * rep
                for side, uu in ((-1, 0.0), (1, 1.0)):
                    V.append((math.cos(a) * R - cx, math.sin(a) * R - cy, ZC + side * hh, uu, vv, 1.0))
            for j in range(k):
                q = j * 2; T += [(q, q + 1, q + 3), (q, q + 3, q + 2)]
            return V, T
        V, T = ribbon(BAND_H, REP)
        shapes.append((f'{S}_db', S + 'D', 'rr_band', 0.12, V, T, {'vscroll': 0.06}))
        shapes.append((f'{S}_lb', S + 'L', 'rr_band', 1.25, V, T, {'vscroll': 0.09}))
        if i % 2 == 0:
            g = (i // 2 * 7 + 3) % 32
            gr, gc = divmod(g, 8)
            tx, ty = -math.sin(ac), math.cos(ac)          # (along the ring)
            ox, oy = math.cos(ac) * 1.5, math.sin(ac) * 1.5   # (a hair out from the band, so it sits on its face)
            u0, u1 = gc / 8, (gc + 1) / 8; v0, v1 = gr / 4, (gr + 1) / 4
            # (seen from outside the ring, the rune reads the right way round: its left along -tangent)
            Vr = [(ox - tx * RUNE, oy - ty * RUNE, ZC - RUNE, u1, v1, 1.0), (ox + tx * RUNE, oy + ty * RUNE, ZC - RUNE, u0, v1, 1.0),
                  (ox + tx * RUNE, oy + ty * RUNE, ZC + RUNE, u0, v0, 1.0), (ox - tx * RUNE, oy - ty * RUNE, ZC + RUNE, u1, v0, 1.0)]
            Tr = [(0, 1, 2), (0, 2, 3)]
            shapes.append((f'{S}_dr', S + 'D', 'rr_runes', 0.05, Vr, Tr, {'clamp': 1}))
            shapes.append((f'{S}_lr', S + 'L', 'rr_runes', 1.7, Vr, Tr, {'clamp': 1, 'pulse': f'{2.2 + (i % 5) * 0.3:.2f},0.78,1.0'}))
    return nodes, shapes


def write():
    nodes, shapes = geometry()
    rows = [f'out {MESH / "runering.nif"}']
    for n, p, x, y, z in nodes: rows.append(f'node {n} {p} {x:.3f} {y:.3f} {z:.3f}')
    for name, parent, tex, br, V, T, kw in shapes:
        head = f'shape {name} tex={GT}{tex}.dds color=1,1,1,1 scale={br:.2f} blend=add palette={GT}pal_rr.dds parent={parent}'
        for k, v in kw.items(): head += f' {k}={v}'
        if 'clamp' not in kw: head += ' clamp=1'
        rows.append(head)
        for (x, y, z, u, v, a) in V: rows.append(f'v {x:.3f} {y:.3f} {z:.3f} {u:.4f} {v:.4f} 1 1 1 {a:.3f}')
        for t in T: rows.append(f't {t[0]} {t[1]} {t[2]}')
    WORK.mkdir(parents=True, exist_ok=True); MESH.mkdir(parents=True, exist_ok=True)
    jf = WORK / 'runering.job'; jf.write_text('\n'.join(rows) + '\n')
    r = subprocess.run([str(TOOLS / 'fxwrite'), str(jf)], capture_output=True, text=True)
    if r.returncode: raise SystemExit(f'fxwrite failed: {r.stderr[-500:]}')
    print('runering written', (MESH / 'runering.nif').stat().st_size, 'bytes')


# ------------------------------------------------------------------ the preview: the ring as the game lights it
def preview(secs=9.0, W=1280, H=720, fps=24):
    pal = palette(); rt = runes(); bt = band()
    texs = {'rr_runes': rt, 'rr_band': bt}
    nodes, shapes = geometry()
    npos = {n: (x, y, z) for n, p, x, y, z in nodes if p == 'FX'}
    out = WORK / 'runering_preview.mp4'
    fr = WORK / 'rrframes'; fr.mkdir(parents=True, exist_ok=True)
    for f in fr.glob('*.png'): f.unlink()
    # a night ground: dark grass-green earth falling off into the dark, the altar's stone a dark block at the middle
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    nfr = int(secs * fps)
    import os
    only = os.environ.get('ONLY_T')
    for fi in range(nfr):
        t = fi / fps
        if only and abs(t - float(only)) > 0.5 / fps: continue
        frac = float(np.clip((t - 0.8) / (secs - 2.0), 0, 1))
        spin = t * 0.05
        k_ = float(np.clip(t / secs, 0, 1)); k_ = k_ * k_ * (3 - 2 * k_)
        ca = -1.1 + 0.5 * k_
        cam = np.array([math.cos(ca) * (420 + 730 * k_), math.sin(ca) * (420 + 730 * k_), 170.0 + 260 * k_])
        tgt = np.array([math.cos(ca + 0.9) * 700 * (1 - k_), math.sin(ca + 0.9) * 700 * (1 - k_), 80.0 - 20 * k_])
        fwd = tgt - cam; fwd /= np.linalg.norm(fwd); rgt = np.cross(fwd, [0, 0, 1]); rgt /= np.linalg.norm(rgt); up = np.cross(rgt, fwd)
        foc = W / (2 * math.tan(math.radians(36)))
        def proj(P):
            d = P - cam; z = d @ fwd
            return np.stack([W / 2 + (d @ rgt) / z * foc, H / 2 - (d @ up) / z * foc, z], -1)
        img = np.zeros((H, W, 3), np.float32)
        # ground plane z=0: shade by distance from the centre (dark earth), with a little noise
        ray = (xx - W / 2)[..., None] * rgt / foc + (H / 2 - yy)[..., None] * up / foc + fwd
        tt = -cam[2] / np.minimum(ray[..., 2], -1e-4)
        gp = cam + ray * tt[..., None]
        gd = np.hypot(gp[..., 0], gp[..., 1])
        g = (0.045 + 0.02 * np.sin(gp[..., 0] * 0.05) * np.sin(gp[..., 1] * 0.043)) * np.exp(-gd / 2600)
        img += np.stack([g * 0.55, g * 0.8, g * 0.6], -1) * (ray[..., 2] < 0)[..., None]
        img += np.stack([0.01, 0.015, 0.03], 0)[None, None] * (ray[..., 2] >= 0)[..., None]
        # the altar: a dark stone column in the middle
        for z0 in np.linspace(0, 260, 30):
            for a in np.linspace(0, 2 * math.pi, 40, endpoint=False):
                p = proj(np.array([math.cos(a) * 60, math.sin(a) * 60, z0]))
                if 0 <= p[0] < W and 0 <= p[1] < H: img[int(p[1]), int(p[0])] = (0.03, 0.03, 0.035)
        fl = frac * SEGS; lit = int(fl); kk = fl - lit
        cs, sn = math.cos(spin), math.sin(spin)
        for name, parent, tex, br, V, T, kw in shapes:
            seg = int(name[1:3]); isL = parent.endswith('L')
            if isL and (seg > lit or (seg == lit and kk <= 0.001)): continue
            if not isL and seg < lit: continue
            sc = 1.0
            fade = kk if (isL and seg == lit) else 1.0   # (the step it is passing through fades in: src/Curse.cpp scales its light)
            pulse = 1.0
            if 'pulse' in kw:
                per, lo, hi = (float(x) for x in kw['pulse'].split(','))
                pulse = lo + (hi - lo) * (0.5 + 0.5 * math.sin(t * 2 * math.pi / per))
            vs = kw.get('vscroll', 0.0) * t
            nx, ny, nz = npos[f'S{seg:02d}']
            Vt = np.array([(nx + x * sc, ny + y * sc, nz + (z - ZC) * sc + ZC if True else z) for (x, y, z, u, v, a) in V])
            Vt = np.stack([Vt[:, 0] * cs - Vt[:, 1] * sn, Vt[:, 0] * sn + Vt[:, 1] * cs, Vt[:, 2]], -1)
            P = proj(Vt); UV = np.array([(u, v + vs) for (x, y, z, u, v, a) in V])
            tex_ = texs[tex]; th, tw = tex_.shape[:2]
            for (a_, b_, c_) in T:
                p0, p1, p2 = P[a_], P[b_], P[c_]
                if min(p0[2], p1[2], p2[2]) <= 1: continue
                x0, x1 = int(max(0, min(p0[0], p1[0], p2[0]))), int(min(W - 1, max(p0[0], p1[0], p2[0]) + 1))
                y0, y1 = int(max(0, min(p0[1], p1[1], p2[1]))), int(min(H - 1, max(p0[1], p1[1], p2[1]) + 1))
                if x1 <= x0 or y1 <= y0: continue
                px, py = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
                den = (p1[1] - p2[1]) * (p0[0] - p2[0]) + (p2[0] - p1[0]) * (p0[1] - p2[1])
                if abs(den) < 1e-6: continue
                w0 = ((p1[1] - p2[1]) * (px - p2[0]) + (p2[0] - p1[0]) * (py - p2[1])) / den
                w1 = ((p2[1] - p0[1]) * (px - p2[0]) + (p0[0] - p2[0]) * (py - p2[1])) / den
                w2 = 1 - w0 - w1
                m = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
                if not m.any(): continue
                iz = w0 / p0[2] + w1 / p1[2] + w2 / p2[2]
                u = (w0 * UV[a_, 0] / p0[2] + w1 * UV[b_, 0] / p1[2] + w2 * UV[c_, 0] / p2[2]) / iz
                v = (w0 * UV[a_, 1] / p0[2] + w1 * UV[b_, 1] / p1[2] + w2 * UV[c_, 1] / p2[2]) / iz
                tu = np.clip(u * tw, 0, tw - 1).astype(int)
                tv = (np.clip(v, 0, 0.9999) * th).astype(int) if tex == 'rr_runes' else (np.mod(v, 1.0) * th).astype(int) % th
                s_ = tex_[tv, tu]
                gv = s_[..., 0]; al = s_[..., 3]
                pc = pal[63, np.clip((gv * 255).astype(int), 0, 255), :3]
                add = pc * (al * br * pulse * fade)[..., None] * m[..., None]
                img[y0:y1, x0:x1] += add
        img = 1 - np.exp(-img * 1.4)
        Image.fromarray((np.clip(img, 0, 1) ** (1 / 1.1) * 255).astype(np.uint8)).save(fr / f'{fi:04d}.png')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(fps), '-i', str(fr / '%04d.png'), '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', '-preset', 'veryfast', str(out)], check=True)
    print(out)


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'preview':
        preview(float(sys.argv[2]) if len(sys.argv) > 2 else 9.0)
    else:
        palette(); runes(); band(); write()
