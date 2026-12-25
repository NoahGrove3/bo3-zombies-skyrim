"""the first new face of the Risen: a village woman (Noah, Dec 24, 23:58: "D" - the pictures made here). Skyrim's own woman's body stood on the draugr's bones, wasted, dead a season, in a long torn dress.
python3 tools/enemywoman.py base | pictures | look        (then: python3 tools/enemybake.py woman woman x woman, alone)"""
import sys, pickle, numpy as np, cv2, subprocess
import enemyfit as E, enemysculpt as U, enemycloth as L, enemygore as X, armview as A
from enemy import ROOT, W
nz = lambda a: a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9); st = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
TX = ROOT / 'build/vanilla/textures/actors/character/female'
def body0(): return U.gaunt(E.fit('female'))
def gown(m):
    """a long dress: the shirt's shell carried on down in a full skirt, its folds deep, torn off ragged at the shin"""
    f0 = L.fill
    def fill(m_, skirt=0):
        P, Q = f0(m_, 0); V = m_['V']; t = np.linspace(0, 2 * np.pi, 220, endpoint=False); b = m_['part'] < .5; a = V[b & (np.abs(V[:, 2] - 79) < 1.2) & (np.abs(V[:, 0]) < 12.5)]; cy = a[:, 1].mean(); g = np.arctan2(a[:, 0], a[:, 1] - cy); r = np.hypot(a[:, 0], a[:, 1] - cy); r0 = np.array([np.max(r[np.abs(np.angle(np.exp(1j * (g - x)))) < .22], initial=6) for x in t]); r0 = np.maximum(r0, .93 * r0.max() * np.hypot(np.sin(t), .74 * np.cos(t))); r0 = np.convolve(np.r_[r0[-6:], r0, r0[:6]], np.ones(13) / 13, 'valid'); bn = lambda k: L.bone(m_, k)[0]; pel, lt, rt, lc, rc = [bn(k) for k in ('Pelvis [Pelv]', 'L Thigh [LThg]', 'R Thigh [RThg]', 'L Calf', 'R Calf')]; Ps, Qs = [P], [Q]
        for z in np.arange(19., 80.5, .5):
            k = np.clip((80 - z) / 60, 0, 1); th = .85 * np.clip((80 - z) / 16, 0, 1); cf = np.clip((46 - z) / 22, 0, .62); e = 1 / (1 + np.exp(-np.sin(t) * 4.2)); q = np.zeros((220, m_['Q'].shape[1])); q[:, pel] = 1 - th; q[:, rt] = th * e * (1 - cf); q[:, lt] = th * (1 - e) * (1 - cf); q[:, rc] = th * e * cf; q[:, lc] = th * (1 - e) * cf
            fold = 1 + (.018 + .165 * k ** .75) * (np.sin(11 * t + 1.6 * np.sin(2 * t) + .5 * k) * .7 + .45 * np.sin(17 * t + 2.1 * np.sin(3 * t + 1))); R = r0 * (1 + .34 * k ** .9) * fold; Ps.append(np.c_[R * np.sin(t), cy + 1.2 * k + R * (1 + .05 * k) * np.cos(t), np.full(220, z)]); Qs.append(q)
        return np.vstack(Ps), np.vstack(Qs)
    L.fill = fill
    try:
        o = L.shell(m, lambda P, m_: (P[:, 2] > 18) & (P[:, 2] < 122.) & ~((np.abs(P[:, 0]) > 15.5) & (P[:, 2] < 92) & (P[:, 2] > 62)) & ~((P[:, 2] < 62) & (np.hypot(P[:, 0], P[:, 1]) < 7)), lambda P: .95 + .5 * np.clip((np.abs(P[:, 0]) - 15) / 8, 0, 1), skirt=1)
    finally: L.fill = f0
    return L.cut(o, lambda V: (V[:, 2] > 22.) & ~((V[:, 2] > 116.8 - .62 * np.maximum(V[:, 1] + 1, 0)) & (np.hypot(V[:, 0] / 1.18, V[:, 1] + 1.) < 8.2)) & ~((np.abs(V[:, 0]) > 18.5) & (V[:, 2] < 90.5)), m)
def base():
    m = U.gaunt(E.smooth(E.fit('female'), 2)); g, p = gown(m), L.trousers(m); pickle.dump((m, g, p), open(W / 'base_woman.pkl', 'wb')); print(len(m['F']), len(g['F']), len(p['F'])); return m, g, p
VS = '#version 330\nuniform mat4 VP; in vec3 p; in vec2 uv; out vec2 t; void main(){ t=uv; gl_Position=VP*vec4(p,1); }'
FS = '#version 330\nuniform sampler2D tex; in vec2 t; out vec4 o; void main(){ o=texture(tex,t); }'
def sheets():
    """Skyrim's own woman's skin, 4x"""
    from refbuild import up4s; o = {}
    for k, f in (('body', 'femalebody_1'), ('hands', 'femalehands_1'), ('head', 'femalehead')):
        c = W / f'w_{k}.png'
        if not c.exists():
            t = f'/tmp/{f}.png'; subprocess.run(['convert', f'{TX / f}.dds[0]', '-alpha', 'off', t], check=True); im = cv2.imread(t); cv2.imwrite(str(c), up4s(im, 180) if k != 'body' else cv2.resize(im, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC))
        o[k] = cv2.imread(str(c))
    return o
def pictures():
    """her skin as it lies on her, from the front, the back and the side: what enemybake wraps on the sculpted body"""
    import moderngl, enemybake as B
    m = body0(); c, out, o = E.fit.src; T = sheets(); T['feet'] = np.full((8, 8, 3), np.median(T['body'].reshape(-1, 3)[::97], 0), np.uint8); P = A.C.program(vertex_shader=VS, fragment_shader=FS); R = ROOT / 'references/enemies'; parts = []
    for k, x in enumerate(out):
        nm = {0: 'body', 1: 'hands', 2: 'feet', 3: 'head'}[x[3]]; V = m['V'][c[o[k]:o[k + 1]]]; t = A.C.texture(T[nm].shape[1::-1], 3, T[nm][..., ::-1].copy().tobytes()); t.build_mipmaps(); t.anisotropy = 8.; parts.append((A.C.vertex_array(P, [(A.C.buffer(np.hstack([V, x[4]]).astype('f4').tobytes()), '3f 2f', 'p', 'uv')], A.C.buffer(x[1].astype('i4').tobytes())), t))
    for name, S, n in (('sheet', B.BODY, 3328), ('head', B.HEAD, 3328)):
        k = n / S['h']; w = int(round(S['full'] * k)); fb = A.C.framebuffer([A.C.texture((w, n), 4)], A.C.depth_renderbuffer((w, n))); ims = []
        for yaw in (0, 180, 90):
            y = np.radians(yaw); at = np.array(S['at'], float); VP = A.ortho(S['orth'], S['full'] / S['h']) @ A.look(at + 330 * np.array([np.sin(y), np.cos(y), 0]), at); fb.use(); fb.clear(.24, .27, .28, 1., depth=1.); A.C.enable(moderngl.DEPTH_TEST); A.C.disable(moderngl.CULL_FACE); P['VP'].write(VP.T.astype('f4').tobytes()); P['tex'] = 0
            for va, t in parts: t.use(0); va.render()
            im = np.frombuffer(fb.read(components=3), np.uint8).reshape(n, w, 3)[::-1, :, ::-1]; x0 = int(round(S['o'] * k)); ims.append(im[:, x0:x0 + int(round(S['w'] * k))])
        cv2.imwrite(str(R / f'woman_{name}.jpg'), np.hstack(ims), [1, 95])
H4 = np.random.default_rng(4).random(4096)
def hem(P, name):
    """the skirt and sleeves come apart in threads and tongues: 255 cloth, 0 gone"""
    x, y, z = P[..., 0], P[..., 1], P[..., 2]; u = np.where(np.abs(x) > 17, x * .4 + y * 1.1, 16 * np.arctan2(x, y - 2)); low = lambda f, o: (lambda i: H4[np.floor(i).astype(int) % 4096] * (1 - i % 1) + H4[(np.floor(i).astype(int) + 1) % 4096] * (i % 1))(u * f + o); th = H4[np.floor(u * 7.5).astype(int) % 4096]
    rag = lambda d, k: d > .15 + k * (4.2 * low(.11, 9) ** 2 + 1.5 * low(.42, 300) ** 2) + .9 * th ** 3
    if name == 'trousers': return rag(z - 16.4, .4) * 255
    return np.where((np.abs(x) > 17.6) & (z > 80), rag(z - 90.5, .5), rag(z - 22., 1.7)) * 255
def apron(P):
    """>0 on the apron: hung from the waist, over the front of the skirt, its corners round"""
    a = np.arctan2(P[:, 0], np.maximum(P[:, 1] + 3, .01)); half = .66 + .0016 * (84 - P[:, 2]); return np.minimum(np.minimum((half - np.abs(a)) * 13, 85.6 - P[:, 2]), (P[:, 2] - 37.5 - 6 * np.clip(np.abs(a) / half - .6, 0, 1) ** 2 * 6)) * 1. * (P[:, 1] > -1) - 9 * (P[:, 1] <= -1)
def paint(P, N, col, part):
    C_ = X.C_; n = len(P); h, gl, keep = np.zeros(n, 'f4'), np.zeros(n, 'f4'), np.ones(n, 'f4'); f1, f2, f3 = X.fbm(P, .16, 300), X.fbm(P, 1.2, 301), X.fbm(P, .5, 302)
    if part == 'eyes':       # dead eyes: the iris a ghost under the film, blood in the corners
        c0 = np.where(P[:, :1] > 0, 1, -1) * np.array([2.42, 0, 0]) + [0, 4.85, 137.72]; d = nz(P - c0); a = np.degrees(np.arccos(np.clip(d @ nz(np.array([0, 1., .02])), -1, 1))); w = C_(150, 170, 178) * (.92 + .10 * f2[:, None]); ir = st(-a, -27, -23); w = X.mix(w, C_(128, 132, 122) * (.8 + .25 * np.sin(np.arctan2(d[:, 0], d[:, 2]) * 23))[:, None], ir * .8); w = X.mix(w, C_(70, 72, 66)[None] + 0 * w, ir * st(a, 20, 26) * .6); w = X.mix(w, C_(76, 80, 80)[None] + 0 * w, st(-a, -10, -7) * .75)
        v = np.clip(1 - np.abs(X.noise(P, 2.6, 310)) / .05, 0, 1) * st(a, 28, 50); w = X.mix(w, C_(52, 50, 128)[None] + 0 * w, v * .6); return w * (1 - .5 * st(a, 45, 75))[:, None], h, gl + .9, keep
    lum = col.mean(1, keepdims=True) / 255
    if part in ('head', 'limbs'):
        L = lum / (.40 if part == 'head' else .27); L = np.clip(L, .15, 1.9) ** .85; c = C_(112, 132, 146) * (.16 + .74 * L) * (1 + .13 * f1[:, None] + .07 * f2[:, None])
        liv = np.clip(X.fbm(P, .30, 303) * 1.7 - .12, 0, 1); c = X.mix(c, C_(92, 74, 98) * (.35 + .75 * L), liv * .48); grn = np.clip(X.fbm(P, .24, 304) * 1.7 - .25, 0, 1); c = X.mix(c, C_(78, 104, 96) * (.35 + .7 * L), grn * .5)
        e = X.cracks(P * [1, 1, .7] + 1.4 * np.c_[f3, f3, f3], .32); v = np.exp(-(e / .05) ** 1.2) * np.clip(.35 + 1.1 * f1, 0, 1); c = X.mix(c, C_(66, 46, 58) * (.6 + .5 * L), v * .62); h += .10 * v
        if part == 'head':
            ex = np.sqrt(((np.abs(P[:, 0]) - 2.4) / 2.35) ** 2 + ((P[:, 2] - 137.2) / 1.75) ** 2) + .16 * f2; so = np.clip(1.45 - ex, 0, 1) * (P[:, 1] > 1.5); c = X.mix(c, C_(44, 34, 58) * (.4 + .8 * L), so * .78); li = np.clip(1.5 - np.sqrt((P[:, 0] / 2.5) ** 2 + ((P[:, 2] - 132.0) / .85) ** 2), 0, 1) * (P[:, 1] > 6); c = X.mix(c, C_(58, 46, 78) * (.4 + .7 * L), li * .6); ck = np.exp(-(((np.abs(P[:, 0]) - 4.1) / 1.5) ** 2 + ((P[:, 2] - 133.4) / 2.) ** 2)) * (P[:, 1] > 1); c *= (1 - .32 * ck)[:, None]
            sc = st(P[:, 2], 141.0, 142.6) * st(-P[:, 1], -5.6, -3.6) + st(-P[:, 1], .5, 2.5) * st(P[:, 2], 126, 130); c = X.mix(c, C_(40, 46, 56) * (.6 + .5 * L), np.clip(sc, 0, 1) * .45)
        dirt = np.clip(X.fbm(P, .42, 305) * 1.4 + .15 + np.clip((26 - P[:, 2]) / 22, 0, 1) + .6 * (np.abs(P[:, 0]) > 25) * np.clip((80 - P[:, 2]) / 14, 0, 1), 0, 1); c = X.mix(c, C_(26, 36, 46) * (.5 + .6 * L), dirt * .55); gl += .10 * (1 - dirt); h += .05 * f2; return np.clip(c, 0, 255), h, gl, keep
    # the cloth: madder-dyed once, gone grey-blue and brown with the ground; a linen apron over it
    u = 16 * np.arctan2(P[:, 0], P[:, 1] - 2); fade = np.clip(.5 + .8 * f1 + .25 * f3, 0, 1); c = X.mix(C_(70, 63, 54) * np.ones((n, 1), 'f4'), C_(97, 94, 87) * np.ones((n, 1), 'f4'), fade); c = c * (.78 + .22 * f3 + .10 * f2 + .22)[:, None]
    if part == 'trousers': c = C_(74, 92, 104) * (.75 + .25 * f1 + .15 * f2)[:, None]
    if part == 'tunic':
        ap = apron(P) + .25 * f2; k = np.clip(ap * 3, 0, 1); lin = C_(118, 142, 152) * (.80 + .20 * f1 + .12 * f3 + .06 * f2)[:, None]; c = X.mix(c, lin, k); h += .55 * k; ed = np.clip(1 - np.abs(ap - .35) / .16, 0, 1); c *= (1 - .30 * ed)[:, None]; sh = np.clip(1 + ap / .9, 0, 1) * (ap <= 0); c *= (1 - .45 * sh)[:, None]; bt = np.clip(1.1 - np.abs(P[:, 2] - 85.0 - .3 * np.sin(P[:, 0] * .5)) / .9, 0, 1) * (np.abs(P[:, 0]) < 14.5); c = X.mix(c, C_(92, 116, 128) * (.75 + .3 * f2)[:, None], np.clip(bt * 3, 0, 1)); h += .5 * np.sqrt(bt); c *= (1 - .35 * np.clip(1 - np.abs(np.abs(P[:, 2] - 85.) - 1.15) / .35, 0, 1) * (np.abs(P[:, 0]) < 14.5))[:, None]
        sm = np.clip(1 - np.abs(np.abs(P[:, 0]) - 8.6 + .02 * (P[:, 2] - 100)) / .16, 0, 1) * (P[:, 2] > 87) * (P[:, 1] > 0) * (P[:, 2] < 112); c *= (1 - .4 * sm)[:, None]; h -= .3 * sm
        old = np.clip(1.15 - np.sqrt((P[:, 0] / 6.5) ** 2 + ((P[:, 2] - 66) / 14) ** 2) + .75 * f3 + .2 * f2, 0, 1) * (P[:, 1] > 2); c = X.mix(c, C_(24, 28, 58) * (.7 + .5 * f2)[:, None] + 4, np.clip(old * 1.5, 0, 1) * .80)
        r = np.zeros(n)      # rips: long, the way the weave gives
        for a, z0, z1, w in ((-13, 50, 33, 1.0), (21, 58, 41, .8), (-34, 46, 28, 1.2), (6, 34, 24, .9), (39, 50, 36, .8)): t = np.clip((z0 - P[:, 2]) / (z0 - z1), 0, 1); r = np.maximum(r, (w * np.maximum(np.sin(np.pi * np.clip(t * .97 + .03, 0, 1)), 0) ** .7 * (.7 + .9 * t) - np.abs(u - a - .5 * f3 * 3)) * ((P[:, 2] < z0) & (P[:, 2] > z1 - 2)))
        th = H4[np.floor(P[:, 2] * 7.5 + 40).astype(int) % 4096]; keep = np.where((r > .10 + .55 * th ** 2) & (P[:, 2] < 62), 0, keep); c *= (1 - .3 * np.clip(r * 3 + .5, 0, 1) * (r > -.2) * (P[:, 2] < 62))[:, None]
    low = np.clip((52 - P[:, 2]) / 30 + .55 * f3 + .2 * f2, 0, 1) if part == 'tunic' else np.clip(.6 + f3, 0, 1); c = X.mix(c, C_(30, 42, 54) * (.75 + .35 * f2)[:, None], low * .72); c = X.mix(c, C_(34, 46, 56) * (.8 + .3 * f2)[:, None], np.clip(X.fbm(P, .33, 306) * 1.5 - .2, 0, 1) * .5); return np.clip(c, 0, 255), h, gl, keep
def locks(o, m):
    """what's left of her long hair: matted hanks down past the shoulders, thin on the crown"""
    from scipy.spatial import cKDTree
    names = m['names']; nb = len(names); ix = lambda k: next(i for i, n in enumerate(names) if k in n); hd, nk, s2 = ix('NPC Head [Head]'), ix('[Neck]'), ix('Spn2'); B = np.vstack([o['V'], m['V'][m['part'] < 2.5]]); BN = np.vstack([o['N'], U.normals(m['V'], m['F'])[m['part'] < 2.5]]); T = cKDTree(B); V, N = o['V'], o['N']; g = np.random.default_rng(8); up = (V[:, 2] > 139.4 + .55 * np.maximum(V[:, 1] - 2, 0)) & (V[:, 1] < 5.4) | ((V[:, 1] < 0) & (V[:, 2] > 133.5)); c = np.where(up & (np.abs(V[:, 0]) > .25))[0]; cr = c[(np.abs(V[c, 0]) < 2.6) & (V[c, 2] > 140.5)]; roots = np.vstack([V[g.choice(c, 210)], V[g.choice(cr, 170)] + g.normal(0, .15, (170, 3)) * [1, 1, 0]]); Vs, Fs, Us, Qs = [], [], [], []
    for r in roots:
        p = r.copy(); L_ = g.uniform(17, 34) * (1.1 if r[1] < 0 else .85); s = .7; pts, ns = [], []; wd = g.uniform(.40, .95); v = np.zeros(3); ph = g.uniform(0, 6); part_ = np.sign(r[0] + .8); out = .28 + g.uniform(0, .5)
        for k in range(int(L_ / s)):
            d, i = T.query(p, 6); q, nn = B[i].mean(0), nz(BN[i].mean(0)); off = (p - q) @ nn; near_ = off < 1.0
            dr = np.array([.62 * part_ * near_ * (p[2] > 138), (-.50 if r[1] < 3.6 else -.12) * near_ * (p[2] > 135), -1.]) + .16 * np.array([np.sin(k * .42 + ph), np.cos(k * .37 + ph), 0]); t = dr - nn * min(dr @ nn, 0) if near_ else dr; v = .62 * v + .38 * nz(t); p = p + s * nz(v); d, i = T.query(p, 4); q, nn = B[i].mean(0), nz(BN[i].mean(0)); off = (p - q) @ nn; lift = out + (.9 if p[2] < 118 else 0)
            if off < lift and np.linalg.norm(p - q) < 4: p = p + nn * (lift - off)
            if p[1] > 3.2 and abs(p[0]) < 3.3 and 128 < p[2] < 139.5: p[0] = np.sign(p[0] or 1) * 3.3
            pts.append(p.copy()); ns.append(nn)
        pts, ns = np.array(pts), np.array(ns); 
        for _ in range(3): pts[1:-1] = pts[1:-1] * .5 + (pts[2:] + pts[:-2]) * .25; ns[1:-1] = ns[1:-1] * .5 + (ns[2:] + ns[:-2]) * .25
        tg = np.gradient(pts, axis=0); sd = nz(np.cross(tg, ns)); k = np.linspace(0, 1, len(pts)); w = (wd * (1 - .55 * k) * np.clip(k / .10 + .45, 0, 1))[:, None]; tw = np.sin(k * g.uniform(2, 6) + ph)[:, None] * .5; sd = nz(sd + nz(ns) * tw); b = sum(len(a) for a in Vs); Vs.append(np.vstack([pts - sd * w, pts + sd * w])); cc = g.integers(4) / 4; Us.append(np.vstack([np.c_[np.full(len(k), cc + .01), k], np.c_[np.full(len(k), cc + .24), k]])); j = np.arange(len(k) - 1); m_ = len(k); Fs.append(np.vstack([np.c_[j, j + 1, j + m_], np.c_[j + 1, j + m_ + 1, j + m_]]) + b)
        a = st(-pts[:, 2], -130, -117); e = st(-pts[:, 2], -118, -104); q = np.zeros((m_, nb)); q[:, hd] = 1 - a; q[:, nk] = a * (1 - e); q[:, s2] = a * e; Qs += [q, q]
    import enemybake as Bk; t = Bk.hair(o, hd, nb, 2)['tex'].astype('f4'); t[..., :3] *= np.array([.95, .82, .74]) * .82; return dict(name='hair', V=np.vstack(Vs), F=np.vstack(Fs), UV=np.vstack(Us), Q=np.vstack(Qs), tex=np.clip(t, 0, 255).astype(np.uint8), nrm=None)
def scalp(a):
    """the skin under her hair: stubble and old dirt, its edge broken"""
    im = a['tex']; n = im.shape[0]; V = a['V']; k = st(V[:, 2] + .55 * np.minimum(0, 5.2 - V[:, 1]) * 2, 139.2, 141.6) * st(-V[:, 1], -5.6, -4.4); k = np.maximum(k, st(V[:, 2], 134, 137) * st(-V[:, 1], .5, 2.)); T = (a['UV'][a['F']] * n * 16).astype(np.int32); M = np.zeros((n, n), np.uint8)
    for t, w in zip(T, k[a['F']].mean(1)):
        if w > .02: cv2.fillConvexPoly(M, t, int(255 * w), 8, 4)
    r = cv2.resize(np.random.default_rng(3).random((n // 5, n // 5)).astype('f4'), (n, n)); M = cv2.GaussianBlur(M, (0, 0), n / 700).astype('f4') / 255 * (.80 + .35 * (r > .5)); M = np.clip(cv2.GaussianBlur(M, (0, 0), 1.2), 0, 1)[..., None] * .80
    im[..., :3] = np.clip(im[..., :3] * (1 - M) + np.array([26, 27, 31], 'f4') * M, 0, 255).astype(np.uint8); return a
if __name__ == '__main__':
    a = sys.argv[1]
    if a == 'hair':          # (her hair alone laid again on the baked one)
        import enemybake as Bk, enemyfilm as FF; q = pickle.load(open(W / 'woman.pkl', 'rb')); m = pickle.load(open(W / 'base_woman.pkl', 'rb'))[0]; P = q['parts']; h = next(x for x in P if x['name'] == 'head'); h0 = W / 'woman_head0.pkl'
        if not h0.exists(): pickle.dump(h['tex'], open(h0, 'wb'))
        h['tex'] = FF.dec(pickle.load(open(h0, 'rb'))).copy(); scalp(h); enc = lambda x: cv2.imencode('.png', x, [cv2.IMWRITE_PNG_COMPRESSION, 1])[1]; h['tex'] = enc(h['tex']); hr = locks(dict(h, N=A.normals(h['V'], h['F'])), m); hr['tex'] = enc(hr['tex']); q['parts'] = [hr if x['name'] == 'hair' else x for x in P]; pickle.dump(q, open(W / 'woman.pkl', 'wb')); print('hair', len(hr['F']))
    if a == 'base': base()
    if a == 'pictures': pictures()
    if a == 'look':
        m, g, p = pickle.load(open(W / 'base_woman.pkl', 'rb')); z = lambda o: np.zeros((len(o['V']), 2)); G = lambda c: np.full((8, 8, 3), c, np.uint8); S = [A.Shape(m['V'], m['F'], z(m), G(165), rough=.15), A.Shape(g['V'], g['F'], z(g), G(120), rough=.1)]
        cv2.imwrite('/tmp/im/x.jpg', np.hstack([A.view(S, y, (600, 900), at=(0, 6, 72), orth=77., bg=(120, 120, 120)) for y in (0, 40, 90, 180)]))
