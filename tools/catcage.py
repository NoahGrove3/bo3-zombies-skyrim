"""the Catalyst Wand's head (Dec 24), modelled whole from his picture's own measures - never cut from its one view: six brass bands round a clean glass ball, their bosses
and rivets, straps across every other gap, the ring they stand on, the struts and the wood under it, the cone at the tip. Every part (V, N, UV, F, texture)."""
import math, numpy as np, cv2
import sculpt as C
CY, RB, RG = 14.85, 2.93, 2.70; TB, TG = 'alchemist/catalyst_brass', 'alchemist/catalyst4k_glass'
unit = lambda a: a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9)


def section(w, h, r, k=4):
    """a rounded bar's outline, once round: across, out, and which way each point faces; v runs 0..1 over its top"""
    P, N = [], []
    for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for i in range(k + 1): a = math.radians(a0 + 90 * i / k); P.append((sx * (w / 2 - r) + r * math.cos(a), sy * (h / 2 - r) + r * math.sin(a))); N.append((math.cos(a), math.sin(a)))
    P.append(P[0]); N.append(N[0]); P, N = np.array(P), np.array(N); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; top = np.interp(0, -P[k:k + 2, 0], l[k:k + 2]); v = .5 + (l - top) / l[-1]; return P, N, np.where(v > 1, v, v)      # (v goes round the bar: its top's middle at .5)
def sweep(path, out, w, h, r=.05, per=1.6, caps=True, u0=0.0):
    """a bar laid along a path; `out` which way its broad face looks; w, h may change along it"""
    path = np.asarray(path, float); n = len(path); T = unit(np.gradient(path, axis=0)); O = unit(np.asarray(out, float) - (np.asarray(out, float) * T).sum(1, keepdims=True) * T); S = np.cross(O, T); w, h = np.broadcast_to(w, n), np.broadcast_to(h, n); u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))] / per + u0; V, N, U = [], [], []
    for i in range(n):
        P, M, v = section(w[i], h[i], min(r, h[i] * .45, w[i] * .45)); V.append(path[i] + S[i] * P[:, :1] + O[i] * P[:, 1:]); N.append(S[i] * M[:, :1] + O[i] * M[:, 1:]); U.append(np.c_[np.full(len(v), u[i]), v])
    m = len(V[0]); F = [q for i in range(n - 1) for j in range(m - 1) for a in [i * m + j] for q in ((a, a + 1, a + m + 1), (a, a + m + 1, a + m))]; V, N, U = np.concatenate(V), np.concatenate(N), np.concatenate(U)
    if caps:
        for i, s in ((0, -1), (n - 1, 1)): b = len(V); V = np.r_[V, V[i * m:i * m + m], path[i:i + 1]]; N = np.r_[N, np.repeat(T[i:i + 1] * s, m + 1, 0)]; U = np.r_[U, U[i * m:i * m + m], [[u[i], .5]]]; F += [(b + j, b + j + 1, b + m)[::1 if s > 0 else -1] for j in range(m - 1)]
    return fix(V, N, U, np.array(F))
def lathe(prof, at=(0, 0, 0), axis=(0, 1, 0), n=48, per=1.6, uv=None, a0=0, a1=2 * math.pi):
    """a turned part: (radius, height) points, a hard edge wherever a point is given twice"""
    ax = unit(np.array(axis, float)); e1 = unit(np.cross(ax, [0, 0, 1] if abs(ax[2]) < .9 else [1, 0, 0])); e2 = np.cross(ax, e1); prof = np.array(prof, float); d = np.linalg.norm(np.diff(prof, axis=0), axis=1); L = np.r_[0, np.cumsum(d)]; tn = np.zeros_like(prof)
    seg = np.diff(prof, axis=0); sn = np.c_[seg[:, 1], -seg[:, 0]] / np.maximum(d, 1e-9)[:, None]
    for i in range(len(prof)):
        near = [sn[j] for j in (i - 1, i) if 0 <= j < len(seg) and d[j] > 1e-6]; tn[i] = np.sum(near, 0)
    tn = unit(tn); V, N, U = [], [], []; th = np.linspace(a0, a1, n + 1)
    for (r, y), m, l in zip(prof, tn, L):
        c = np.cos(th)[:, None] * e1 + np.sin(th)[:, None] * e2; V.append(np.array(at) + c * r + ax * y); N.append(c * m[0] + ax * m[1]); U.append(np.c_[th * max(prof[:, 0].max(), .1) / per, np.full(n + 1, .02 + .96 * l / L[-1])] if uv is None else uv(th, y, l))
    F = [q for i in range(len(prof) - 1) if d[i] > 1e-6 for j in range(n) for a in [i * (n + 1) + j] for q in ((a, a + 1, a + n + 2), (a, a + n + 2, a + n + 1))]; return fix(np.concatenate(V), np.concatenate(N), np.concatenate(U), np.array(F))
def fix(V, N, U, F):
    """every face turned the way its corners look, the empty ones gone"""
    c = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); k = np.linalg.norm(c, axis=1) > 1e-9; s = (c * N[F].sum(1)).sum(1) < 0; F = np.where(s[:, None], F[:, ::-1], F)[k]; return V, unit(N), U, F
def join(parts):
    b = 0; o = [[], [], [], []]
    for V, N, U, F in parts:
        for q, a in zip(o, (V, N, U, F + b)): q.append(a)
        b += len(V)
    return tuple(np.concatenate(q) for q in o)


def boss(at, out, r=.265, h=.30, riv=.135):
    """a turned boss and the domed rivet through it"""
    dm = [(riv * math.cos(a), h / 2 + .02 + riv * .75 * math.sin(a)) for a in np.linspace(0, math.pi / 2, 7)]
    return [lathe([(r * .9, -h / 2), (r, -h / 2 + .05), (r, h / 2 - .06), (r, h / 2 - .06), (r * .88, h / 2), (r * .88, h / 2), (r * .66, h / 2), (r * .62, h / 2 - .035), (riv * 1.12, h / 2 - .035), (riv, h / 2 + .02), *dm[1:]], at, out, 28)]
def rivet(at, out, r=.075): return [lathe([(r * 1.25, -.02), (r * 1.2, .012), (r, .02), *[(r * math.cos(a), .02 + r * .7 * math.sin(a)) for a in np.linspace(0, math.pi / 2, 6)[1:]]], at, out, 16)]


def cage():
    B = []; pol = lambda a, r, y: np.array([r * math.sin(a), y, r * math.cos(a)]); C0 = np.array([0, CY, 0])
    for k in range(6):
        a = math.radians(30 + 60 * k); rad = pol(a, 1, 0); th = np.radians(np.linspace(-63.5, 74, 56)); path = [C0 + RB * (math.cos(t) * rad + math.sin(t) * np.array([0, 1, 0])) for t in th]; s = np.degrees(th)
        w = .235 + .30 * np.clip((-50 - s) / 13.5, 0, 1) ** 1.6; B.append(sweep(path, [p - C0 for p in path], w, .17, .045, u0=.31 * k))
        B += boss(C0 + rad * RB, rad); t = math.radians(74); e = C0 + RB * (math.cos(t) * rad + math.sin(t) * np.array([0, 1, 0])); q = unit(e - C0); B += boss(e + np.array([0, .02, 0]), unit(q + rad * .9), .20, .26, .105)          # (its boss on the ball's waist, its knuckle at the tip)
        t = math.radians(-58); e = C0 + (RB + .09) * (math.cos(t) * rad + math.sin(t) * np.array([0, 1, 0])); B += rivet(e, e - C0)
        # the web between two feet, a low arch standing on the ring
        am = a + math.radians(30); ph = np.linspace(-1, 1, 15); path = [C0 + RB * (math.cos(t_) * pol(am + x * math.radians(24), 1, 0) + math.sin(t_) * np.array([0, 1, 0])) for x in ph for t_ in [math.radians(-65.5 + 7.5 * abs(x) ** 3.2)]]; B.append(sweep(path, [p - C0 for p in path], .17, .15, .045, caps=False, u0=.17 * k))
        if k % 2: arc = [C0 + pol(a + x, RB - .02, 0) for x in np.radians(np.linspace(4, 56, 18))]; B.append(sweep(arc, [p - C0 for p in arc], .33, .13, .04, u0=.4 * k))
        # the strut under the ring, off the wood and out
        f = np.linspace(0, 1, 16); path = [pol(a, .93 + .86 * x ** 2.1, 10.76 + 1.22 * x) for x in f]; g_ = np.gradient(np.array(path), axis=0); up = np.cross(g_, np.cross(rad, [0, 1, 0]) * -1); up *= np.sign((up * rad).sum(1))[:, None]; B.append(sweep(path, up, .20 + .34 * f ** 3.5, .13, .04, u0=.23 * k)); B += rivet(np.array(path[13]) + unit(up[13]) * .065, up[13], .085)
    hb = lambda pts, **kw: B.append(lathe(pts, **kw))
    hb([(1.50, 11.93), (1.74, 11.93), (1.84, 11.99), (1.86, 12.05), (1.80, 12.10), (1.80, 12.10), (1.84, 12.15), (1.82, 12.23), (1.70, 12.30), (1.52, 12.32), (1.44, 12.22), (1.46, 12.0), (1.50, 11.93)], n=72)      # the ring they stand on
    hb([(.84, 10.70), (.93, 10.72), (.95, 10.76), (.95, 11.03), (.92, 11.08), (.66, 11.09)], n=48); hb([(.80, 10.42), (.98, 10.45), (1.04, 10.53), (1.04, 10.62), (.98, 10.70), (.80, 10.72)], n=56)
    hb([(.30, 17.52), (.62, 17.56), (.66, 17.64), (.60, 17.74), (.46, 17.82), (.46, 17.82), (.40, 17.90), (.31, 17.93), (.37, 17.98), (.36, 18.06), (.30, 18.10), (.30, 18.10), (.0, 18.50)], n=40)        # the hub and its cone
    return join(B)


def wood(p):
    """the dark wood that shows through the struts, and the leather ring under them: his picture's own, wrapped right round"""
    def uv(y0, y1):
        def f(th, y, l): u, v = p.sheetuv(np.abs((th / math.pi) % 2 - 1) * 1.0 - .5, np.full(len(th), y0 + (y1 - y0) * ((y - 10.1) / 2.1))); return np.c_[u, v]
        return f
    return join([lathe([(.70, 10.95), (.66, 11.4), (.72, 11.9), (.80, 12.10), (.5, 12.16), (.0, 12.18)], uv=uv(5.0, 7.2)), lathe([(.70, 10.14), (.84, 10.17), (.85, 10.29), (.84, 10.41), (.70, 10.44)], uv=uv(-1.0, .5))])
def glass():
    t = np.linspace(-math.pi / 2, math.pi / 2, 49); return lathe([(max(RG * math.cos(a), 0), CY + RG * math.sin(a)) for a in t], n=80, uv=lambda th, y, l: np.c_[th / math.pi, np.full(len(th), l / (math.pi * RG))])


def textures(ref):
    """aged brass with his picture's own colours, light for light; worn bright along its edges, dark where dirt sits"""
    r = np.random.default_rng(5); kx = np.linspace(0, 1, 1024); lut = np.stack([np.interp(kx, (0, .10, .24, .62, .88, 1), c) for c in ((20, 52, 112, 166, 212, 246), (15, 38, 84, 130, 178, 222), (10, 22, 46, 74, 116, 166))], 1)      # (read off his picture's own brass: its pits, its patina, its field, its worn edges)
    H, W = 512, 2048; f = np.fft.fft2(r.random((H, W))); fy, fx = np.fft.fftfreq(H)[:, None] * H, np.fft.fftfreq(W)[None] * W; q = np.hypot(fy * 1.0, fx); band = lambda lo, hi, p: (lambda n: (n - n.mean()) / n.std())(np.real(np.fft.ifft2(f * (q > lo) * (q < hi) / np.maximum(q, 1) ** p))); big, mid, fine = band(1, 30, 1.0), band(12, 160, .8), band(90, 900, .3)
    v = np.linspace(0, 1, H)[:, None]; e = np.abs(np.abs(v - .5) - .145) + .075; pits = np.clip(mid - 1.95, 0, 1.0) + .6 * np.clip(fine - 2.9, 0, 1.2); wear = np.exp(-((e - .075) / .035) ** 2) * (.8 + .3 * mid); soot = np.exp(-((e - .17) / .05) ** 2) * (.7 + .5 * big)
    stain = np.clip(big * .6 + mid * .45 - .80, 0, 1); k = np.clip(.60 + .055 * big + .035 * mid + .015 * fine + .24 * wear - .20 * soot - .55 * stain - .7 * pits, 0, 1); d = lut[(k * 1023).astype(int)]; ht = .5 * wear - .35 * soot - 1.3 * pits + .03 * fine + .06 * mid; ht = C.g(ht.astype(np.float32), .8)
    N = np.dstack([-cv2.Sobel(ht, cv2.CV_32F, 1, 0, borderType=cv2.BORDER_REFLECT) * .30, -cv2.Sobel(ht, cv2.CV_32F, 0, 1) * .30, np.ones_like(ht)]); N /= np.linalg.norm(N, axis=2, keepdims=True); s = np.clip(.50 + .45 * k - .5 * pits, .05, .95)
    save(TB, d, np.dstack([(N * .5 + .5) * 255, s * 255]))
    n = 512; f = np.fft.fft2(r.random((n, n))); g_ = np.fft.fftfreq(n) * n; q = np.hypot(g_[:, None], g_[None]); sm = np.real(np.fft.ifft2(f * (q > 0) / np.maximum(q, 1) ** 1.6)); sm = (sm - sm.mean()) / sm.std(); a = np.clip(.10 + .035 * sm, .04, .22); save(TG, np.dstack([np.full((n, n), c) for c in (196, 214, 208)] + [a * 255]), np.dstack([np.full((n, n), 127.5), np.full((n, n), 127.5), np.full((n, n), 255.), np.full((n, n), 235.)]))
def save(name, d, n):
    from PIL import Image; t = C.TEX / name; w = C.ROOT / 'build/remake/catalystwand'
    for a, q, c in ((d, 'd', 'dxt5' if d.shape[2] == 4 else 'dxt1'), (n, 'n', 'dxt5')): f = w / f'{t.name}_{q}.png'; Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(f); C.run('convert', f, '-define', f'dds:compression={c}', '-define', 'dds:mipmaps=11', f'{t}_{q}.dds')
    C.run('convert', '-size', '32x32', 'xc:black', '-define', 'dds:compression=dxt1', f'{t}_g.dds')
