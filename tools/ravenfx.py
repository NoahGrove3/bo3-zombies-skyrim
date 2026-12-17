"""(Noah, Dec 16: the trial pool's Spirit Ravens - "8 spectral ravens circle the city; shoot or spell them down") a spirit raven: a
raven's shape drawn in the altar's spectral light, seen from below as it circles - a body with its head, beak and fanned tail, and two
wings of long fingered feathers on their own nodes (WL, WR) that src/Curse.cpp beats; a thin wisp of light trailing behind it. Its +Y
is the way it flies. Two-sided light cards (seen from under or over).

    python3 tools/ravenfx.py   -> assets/fx/Meshes/CurseOfAlduin/trial/raven.nif, Textures/CurseOfAlduin/trial/rv_*.dds"""
import math, pathlib, subprocess, sys
import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from weaponfx import fbm, smooth
import runering as RR

MESH = RR.MESH; GT = RR.GT; WORK = RR.WORK; TOOLS = RR.TOOLS


def seg_d(xx, yy, a, b):
    pa = np.dstack([xx - a[0], yy - a[1]]); ba = np.array(b, np.float32) - np.array(a, np.float32)
    t = np.clip((pa @ ba) / max(1e-6, float(ba @ ba)), 0, 1)
    return np.hypot(xx - (a[0] + ba[0] * t), yy - (a[1] + ba[1] * t)), t


def textures():
    # the wing (x out along the wing 0..1 from the shoulder, y across its chord 0 leading edge .. 1 trailing): a broad inner wing,
    # and at its end eight long primaries splayed like fingers; each feather's shaft a bright line, its vane softer, its edge lit
    Wd, H = 1024, 512
    yy, xx = np.mgrid[0:H, 0:Wd].astype(np.float32)
    x = xx / Wd; y = yy / H
    # the inner wing: a curved leading edge, its trailing edge cut into the secondaries' rounded ends
    lead = 0.12 - 0.06 * np.sin(np.clip(x / 0.6, 0, 1) * math.pi * 0.5)
    trail = 0.86 - 0.3 * (np.clip(x / 0.6, 0, 1) ** 1.3)
    scallop = 0.04 * np.abs(np.sin(x * math.pi * 11))
    inner = ((y > lead) & (y < trail - scallop) & (x < 0.62)).astype(np.float32)
    feath = np.zeros((H, Wd), np.float32); shaft = np.zeros((H, Wd), np.float32)
    # the primaries: seven long fingers splayed from the wing's end, broad and rounded at their tips
    for k in range(7):
        root = (Wd * (0.5 + 0.012 * k), H * (0.1 + 0.07 * k))
        ang = math.radians(-4 + k * 6.5)
        L = Wd * (0.46 - 0.03 * k)
        tip = (root[0] + math.cos(ang) * L, root[1] + math.sin(ang) * L)
        d, t = seg_d(xx, yy, root, tip)
        w = H * (0.042 * (1 - 0.45 * t) + 0.004)
        feath = np.maximum(feath, smooth(1.0, 0.8, d / w))
        shaft = np.maximum(shaft, np.exp(-(d / 2.0) ** 2) * (t < 0.92) * 0.8)
    # the secondaries' shafts, raking back across the inner wing
    for k in range(9):
        x0 = Wd * (0.06 + 0.06 * k)
        d, t = seg_d(xx, yy, (x0, H * 0.25), (x0 - Wd * 0.03, H * (0.8 - 0.035 * k)))
        shaft = np.maximum(shaft, np.exp(-(d / 1.6) ** 2) * inner * 0.45)
    a = np.clip(inner + feath, 0, 1)
    # light: the edges and shafts bright, the vanes a dimmer sheen with a fine barb grain
    grain = 0.7 + 0.3 * fbm(H, Wd, 8, 64, 611, 3)
    from scipy.ndimage import gaussian_filter
    rim = np.clip(a - gaussian_filter(a, 3), 0, 1) * 3.0
    g = np.clip(0.38 + 0.25 * grain * a + rim * 0.6 + shaft * 0.55, 0, 1)
    al = np.clip(a * (0.45 + 0.25 * grain) + rim * 0.7 + shaft * 0.5, 0, 1)
    RR.save(RR.grey(g, al), 'rv_wing')
    # the body from below (x across, y along: 0 the beak .. 1 the tail): head, beak, body, a fanned wedge tail
    S = 512
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    x = (xx / S - 0.5) * 2; y = yy / S
    body = ((x / 0.2) ** 2 + ((y - 0.45) / 0.26) ** 2 < 1)
    head = ((x / 0.14) ** 2 + ((y - 0.17) / 0.11) ** 2 < 1)
    beak = (np.abs(x) < 0.07 * np.clip((y - 0.01) / 0.08, 0, 1)) & (y > 0.01) & (y < 0.09)
    tw = 0.12 + 0.28 * np.clip((y - 0.66) / 0.3, 0, 1)
    tail = (np.abs(x) < tw) & (y > 0.62) & (y < 0.96 - 0.04 * np.abs(np.sin(x * 18)))
    a = np.clip(body.astype(np.float32) + head + beak + tail, 0, 1)
    a = gaussian_filter(a, 1.2)
    rim = np.clip(a - gaussian_filter(a, 4), 0, 1) * 3.0
    grain = 0.7 + 0.3 * fbm(S, S, 16, 16, 613, 3)
    eye = np.exp(-(((np.abs(x) - 0.07) / 0.025) ** 2 + ((y - 0.15) / 0.02) ** 2))
    g = np.clip(0.38 + 0.2 * grain * a + rim * 0.6, 0, 1)
    al = np.clip(a * (0.5 + 0.2 * grain) + rim * 0.7, 0, 1)
    RR.save(RR.grey(g, al), 'rv_body')
    # the trailing wisp (v along, wraps; u across)
    H, Wd = 512, 64
    u = np.linspace(-1, 1, Wd)[None, :].repeat(H, 0)
    st = np.clip(fbm(H, Wd, 12, 2, 617) * 1.8 - 0.6, 0, 1)
    RR.save(RR.grey(0.4 + 0.6 * st, st * np.exp(-(u / 0.4) ** 2)), 'rv_wisp')


def write():
    rows = [f'out {MESH / "raven.nif"}']
    def shape(name, tex, br, V, T, parent=None, **kw):
        head = f'shape {name} tex={GT}{tex}.dds color=1,1,1,1 scale={br:.2f} blend=add palette={GT}pal_rr.dds clamp=1'
        if parent: head += f' parent={parent}'
        for k, v in kw.items(): head += f' {k}={v}'
        rows.append(head)
        for (x, y, z, u, v, a) in V: rows.append(f'v {x:.3f} {y:.3f} {z:.3f} {u:.4f} {v:.4f} 1 1 1 {a:.3f}')
        for t in T: rows.append(f't {t[0]} {t[1]} {t[2]}')
    q = [(0, 1, 2), (0, 2, 3)]
    # the body: 64 long, beak to tail along +Y .. -Y
    shape('body', 'rv_body', 1.15, [(-22, 34, 0, 0, 0, 1), (22, 34, 0, 1, 0, 1), (22, -40, 0, 1, 1, 1), (-22, -40, 0, 0, 1, 1)], q)
    # the wings: from the shoulder (x 0) out 80, their leading edge forward; WR on +X, WL mirrored
    rows.append('node WR FX 6 6 0'); rows.append('node WL FX -6 6 0')
    shape('wing_r', 'rv_wing', 1.1, [(0, 10, 0, 0, 0, 1), (84, 10, 0, 1, 0, 1), (84, -32, 0, 1, 1, 1), (0, -32, 0, 0, 1, 1)], q, parent='WR')
    shape('wing_l', 'rv_wing', 1.1, [(0, 10, 0, 0, 0, 1), (-84, 10, 0, 1, 0, 1), (-84, -32, 0, 1, 1, 1), (0, -32, 0, 0, 1, 1)], q, parent='WL')
    # the wisp behind it: a thin ribbon thinning away
    V, T = [], []
    n = 10
    for j in range(n + 1):
        t = j / n; y = -36 - 140 * t; w = 9 * (1 - t) + 1
        a = (1 - t) ** 1.4
        V += [(-w, y, 0, 0, t * 1.5, a), (w, y, 0, 1, t * 1.5, a)]
    for j in range(n):
        k = j * 2; T += [(k, k + 1, k + 3), (k, k + 3, k + 2)]
    shape('wisp', 'rv_wisp', 0.6, V, T, vscroll=0.8)
    jf = WORK / 'raven.job'; WORK.mkdir(parents=True, exist_ok=True); jf.write_text('\n'.join(rows) + '\n')
    r = subprocess.run([str(TOOLS / 'fxwrite'), str(jf)], capture_output=True, text=True)
    if r.returncode: raise SystemExit(f'fxwrite failed: {r.stderr[-500:]}')
    print('raven written')


if __name__ == '__main__':
    textures(); write()
