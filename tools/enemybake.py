"""the risen, dressed and painted: the pictures (references/enemies/risen_sheet.jpg the whole body, risen_head.jpg the head) wrapped on the sculpted mesh.
-> build/enemy/risen.pkl: parts [dict(name, V, F, UV, Q, tex, nrm)] + bones; the relief is read off the paint, the eyes and teeth are real"""
import sys, pickle, numpy as np, cv2, xatlas, moderngl, scipy.sparse as sp
from scipy.sparse.linalg import spsolve
from scipy import ndimage as ND
import armview as A, enemyfit as E, enemycloth as L, enemysculpt as U
from enemy import ROOT, W
C = A.C; R = ROOT / 'references/enemies'
BODY = dict(at=(0, 6, 72), orth=77., w=750, h=1500, o=125, full=1000); HEAD = dict(at=(0, .6, 131.5), orth=18., w=1000, h=2000, o=0, full=1000)
BP = C.program(vertex_shader='#version 330\nin vec3 p,n; in vec2 uv; out vec3 a,b; void main(){ a=p; b=n; gl_Position=vec4(uv*2.-1.,0,1); }', fragment_shader='#version 330\nin vec3 a,b; layout(location=0) out vec4 x; layout(location=1) out vec4 y; void main(){ x=vec4(a,1); y=vec4(normalize(b),1); }')
DP = C.program(vertex_shader='#version 330\nuniform mat4 VP; in vec3 p; void main(){ gl_Position=VP*vec4(p,1); }', fragment_shader='#version 330\nout vec4 o; void main(){ o=vec4(gl_FragCoord.z); }')
def sheet(V, N, UV, F, n):
    a, b = C.texture((n, n), 4, dtype='f4'), C.texture((n, n), 4, dtype='f4'); f = C.framebuffer([a, b]); f.use(); f.clear(); C.disable(moderngl.DEPTH_TEST | moderngl.CULL_FACE)
    v = C.vertex_array(BP, [(C.buffer(np.hstack([V, N, UV]).astype('f4').tobytes()), '3f 3f 2f', 'p', 'n', 'uv')], C.buffer(F.astype('i4').tobytes())); v.render()
    o = [np.frombuffer(t.read(), 'f4').reshape(n, n, 4) for t in (a, b)]; [x.release() for x in (a, b, f)]; return o[0][..., :3], o[1][..., :3], o[0][..., 3] > .5
def depth(shapes, yaw, S, n=2048):
    y = np.radians(yaw); at = np.array(S['at'], float); VP = A.ortho(S['orth'], S['full'] / S['h']) @ A.look(at + 330 * np.array([np.sin(y), np.cos(y), 0]), at)
    t = C.texture((n, n), 1, dtype='f4'); f = C.framebuffer([t], C.depth_renderbuffer((n, n))); f.use(); f.clear(1., 1., 1., 1., depth=1.); C.enable(moderngl.DEPTH_TEST); DP['VP'].write(VP.T.astype('f4').tobytes())
    for V, F in shapes: C.vertex_array(DP, [(C.buffer(V.astype('f4').tobytes()), '3f', 'p')], C.buffer(F.astype('i4').tobytes())).render()
    d = np.frombuffer(t.read(), 'f4').reshape(n, n); t.release(); f.release(); return d, VP
def spread(im, ok):
    """what's outside the model takes the nearest paint"""
    i = ND.distance_transform_edt(~ok, return_distances=False, return_indices=True); return im[i[0], i[1]]
def views(path, S, shapes):
    im = cv2.imread(str(path)); k = im.shape[0] / S['h']; w = im.shape[1] / 3; out = []
    for j, yaw in ((0, 0), (1, 180), (2, 90), (2, -90)):
        p = im[:, int(round(j * w)):int(round((j + 1) * w))]
        if yaw == -90: p = p[:, ::-1]
        d, VP = depth(shapes, yaw, S); s = d[::-1] < .9999; s = cv2.resize(s.astype(np.uint8), (int(round(S['full'] * k)), im.shape[0]), interpolation=0) > 0; s = cv2.erode(s.astype(np.uint8), np.ones((9, 9))) > 0
        c = np.zeros((*s.shape, 3), np.uint8); x0 = int(round(S['o'] * k)); q = p[:, :c.shape[1] - x0]; c[:, x0:x0 + q.shape[1]] = q; g = np.zeros_like(s); g[:, x0 + 3:x0 + q.shape[1] - 3] = True; s &= g
        b = cv2.GaussianBlur(c, (0, 0), 1.5).astype(int); e = np.r_[b[5:40, x0 + 10:x0 + q.shape[1] - 10].reshape(-1, 3)]; far = np.abs(b - np.median(e, 0)).max(2) < 15; lb = ND.label(far)[0]; bg = np.isin(lb, np.setdiff1d(np.unique(np.r_[lb[8, x0 + 10:x0 + q.shape[1] - 10], lb[:, x0 + 12], lb[:, x0 + q.shape[1] - 12]]), [0])); bg = cv2.dilate(bg.astype(np.uint8), np.ones((9, 9))) > 0; bg &= ND.distance_transform_edt(s) < (48 if S is BODY else 70); s &= ~bg
        out.append((spread(c, s), d, VP, yaw))
    return out
def paint(P, N, ok, VW, pw=5.):
    """each texel from the views that see it, the squarest first"""
    p, n = P[ok], N[ok]; tot = np.zeros((len(p), 3), 'f4'); W_ = np.zeros(len(p), 'f4'); h = np.c_[p + n * .12, np.ones(len(p), 'f4')].astype('f4')
    for im, d, VP, yaw in VW:
        d_ = cv2.erode(d, np.ones((25, 25))) if abs(yaw) == 90 and pw == 5. else d
        y = np.radians(yaw); f = np.clip(n @ np.array([np.sin(y), np.cos(y), 0], 'f4'), 0, 1); q = h @ VP.T.astype('f4'); m = d.shape[0]; u, v = (q[:, 0] * .5 + .5), (q[:, 1] * .5 + .5); z = q[:, 2] * .5 + .5; inn = (u > 0) & (u < 1) & (v > 0) & (v < 1)
        see = inn * (d[np.clip((v * m).astype(int), 0, m - 1), np.clip((u * m).astype(int), 0, m - 1)] > z - .0009); see &= (d_[np.clip((v * m).astype(int), 0, m - 1), np.clip((u * m).astype(int), 0, m - 1)] > z - .0022) | (np.abs(n[:, 0]) < .3); w = f ** pw * (see + 1e-5 * inn) + 1e-9 * inn * (f + .01)
        H, Wd = im.shape[:2]; c = cv2.remap(im, (u * Wd - .5).astype('f4').reshape(-1, 1)[:, :1].reshape(1, -1) if 0 else rs(u * Wd - .5), rs((1 - v) * H - .5), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).reshape(-1, 3)[:len(u)]
        tot += w[:, None] * c; W_ += w
    o = np.zeros((*ok.shape, 3), 'f4'); o[ok] = tot / np.maximum(W_, 1e-12)[:, None]; s = np.zeros(ok.shape, 'f4'); s[ok] = W_; return o, s
def rs(a): n = 8192; a = np.r_[a, np.zeros(-len(a) % n)]; return a.reshape(-1, n).astype('f4')
def blur(a, s): return cv2.GaussianBlur(a, (0, 0), s)
def mblur(a, ok, s): k = blur(ok.astype('f4'), s); return blur(a.astype('f4') * ok[..., None], s) / np.maximum(k, 1e-3)[..., None]
def relief(c, ok, amt, scales=((1.2, .3), (3.5, .8), (10, 1.)), extra=None):
    g = spread(c.astype('f4'), ok).mean(2) / 255; h = np.zeros_like(g)
    for s, a in scales: h += a * s * (g - blur(g, s * 2.2))
    if extra is not None: h += extra
    h = np.clip(h, -.9, .9); dx, dy = cv2.Sobel(h, cv2.CV_32F, 1, 0, ksize=3) / 8, cv2.Sobel(h, cv2.CV_32F, 0, 1, ksize=3) / 8
    n = np.dstack([-dx * amt, dy * amt, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True); return ((n * .5 + .5) * 255 + .5).astype(np.uint8)
def fray(P, name):
    """the hems come apart in threads: 255 cloth, 0 gone"""
    x, y, z = P[..., 0], P[..., 1], P[..., 2]; rs_ = np.random.default_rng(4); H = rs_.random(4096); u = x * 1.0 + y * .83; low = lambda f, o: (lambda i: H[np.floor(i).astype(int) % 4096] * (1 - i % 1) + H[(np.floor(i).astype(int) + 1) % 4096] * (i % 1))(u * f + o); th = H[np.floor(u * 7.5).astype(int) % 4096]
    rag = lambda d: d > .15 + 1.0 * low(.35, 9) ** 2 + .55 * low(1.7, 300) + .9 * th ** 3   # (d: how far in from the cut)
    if name == 'trousers': return rag(z - 16.4) * 255
    arm = np.abs(x) > 18.6; k = np.where(arm, rag(z - 95.5), rag(z - 64.6)); return k * 255
def hair(o, hd, nb, n=46, seed=3):
    """thin wet hanks: each laid down the scalp from its root, then hanging"""
    from scipy.spatial import cKDTree
    V, N = o['V'], o['N']; T = cKDTree(V); g = np.random.default_rng(seed); c = np.where((V[:, 2] > 139.2) & (V[:, 1] < 5.2) & ~((np.abs(V[:, 0]) < 2.2) & (V[:, 1] > 1)) & (N[:, 2] > -.1))[0]; roots = V[g.choice(c, n)]; Vs, Fs, Us = [], [], []
    for r in roots:
        p = r.copy(); L_ = g.uniform(11, 21); st = .7; pts = []; ns = []; cu = g.uniform(-1, 1); wd = g.uniform(.35, .95); free = False; v = np.zeros(3); ph = g.uniform(0, 6)
        for k in range(int(L_ / st)):
            d, i = T.query(p, 6); q, nn = V[i].mean(0), N[i].mean(0); nn /= np.linalg.norm(nn); off = (p - q) @ nn
            dr = np.array([.16 * np.sign(r[0]) * (abs(r[0]) > .6) * (off < .7), (-.30 - .25 * (r[1] < 2)) * (off < .7), -1.]) + .18 * np.array([np.sin(k * .5 + ph), np.cos(k * .43 + ph), 0]); t = dr - nn * min(dr @ nn, 0) if off < .7 else dr; v = (.6 * v + .4 * t / np.linalg.norm(t)); p = p + st * v / np.linalg.norm(v); off = (p - q) @ nn; lift = .22 + .008 * k
            if off < lift: p = p + nn * (lift - off)
            pts.append(p.copy()); ns.append(nn)
        pts, ns = np.array(pts), np.array(ns); tg = np.gradient(pts, axis=0); sd = np.cross(tg, ns); sd /= np.linalg.norm(sd, axis=1, keepdims=True); k = np.linspace(0, 1, len(pts)); w = (wd * (1 - .6 * k) * np.clip(k / .22 + .15, 0, 1))[:, None]; b = sum(len(a) for a in Vs); Vs.append(np.vstack([pts - sd * w, pts + sd * w])); col = g.integers(4) / 4; Us.append(np.vstack([np.c_[np.full(len(k), col + .01), k], np.c_[np.full(len(k), col + .24), k]])); j = np.arange(len(k) - 1); m_ = len(k); Fs.append(np.vstack([np.c_[j, j + 1, j + m_], np.c_[j + 1, j + m_ + 1, j + m_]]) + b)
    V, F, UV = np.vstack(Vs), np.vstack(Fs), np.vstack(Us); Q = np.zeros((len(V), nb)); Q[:, hd] = 1
    im = np.zeros((2048, 1024, 4), np.uint8)
    for c_ in range(4):
        for i in range(24):
            x0 = 256 * c_ + g.uniform(14, 242); x1 = 256 * c_ + 128 + (x0 - 256 * c_ - 128) * g.uniform(.2, .9) + g.uniform(-20, 20); t = np.linspace(0, 1, 60); e = g.uniform(.6, 1); x = 256 * c_ + 128 + (x0 - 256 * c_ - 128) * np.clip(t / .12 + .3, 0, 1) + (x1 - x0) * t ** 1.4 + 9 * np.sin(t * g.uniform(3, 9) + g.uniform(0, 6)); l = g.uniform(.6, 1.25); q = np.c_[np.clip(x, 256 * c_ + 4, 256 * c_ + 251), t * e * 2040].astype(int)
            cv2.polylines(im, [q.reshape(-1, 1, 2)], False, (int(34 * l), int(43 * l), int(52 * l), 255), int(g.integers(5, 12)))
    return dict(name='hair', V=V, F=F, UV=UV, Q=Q, tex=im, nrm=None)
def unwrap(o, res):
    """-> the part cut on its own sheet"""
    a = xatlas.Atlas(); a.add_mesh(o['V'].astype('f4'), o['F'].astype('u4'), A.normals(o['V'], o['F']).astype('f4')); co = xatlas.ChartOptions(); co.max_iterations = 2; co.normal_deviation_weight = 1.; co.max_cost = 6.; po = xatlas.PackOptions(); po.resolution = res; po.padding = 8; po.bilinear = True; a.generate(co, po); i, F, uv = a[0]; N = A.normals(o['V'], o['F'])
    return dict(V=o['V'][i], F=F.astype(int), UV=uv.astype(float), Q=o['Q'][i], N=N[i], src=i)
def sub(o, k):
    F = o['F'][k]; u = np.unique(F); r = np.full(len(o['V']), -1); r[u] = np.arange(len(u)); return dict(V=o['V'][u], F=r[F], Q=o['Q'][u])
def weave():
    """the wool's own threads, off the close picture of its back: a tile, light only, 92 px a unit"""
    im = cv2.imread(str(R / 'risen_head.jpg')); w = im.shape[1] / 3; a = im[2560:3250, int(w + 330):int(w + 1330)].astype('f4').mean(2) / 255; a = a / blur(a, 22) - 1; n = 110; H, Wd = a.shape; k = np.linspace(0, 1, n)[:, None]
    a[:n] = a[:n] * k + a[H - n:] * (1 - k); a = a[:H - n]; a[:, :n] = a[:, :n] * k.T + a[:, Wd - n:] * (1 - k.T); return a[:, :Wd - n]
def threads(P, N, ok, T, px=92.):
    o = np.zeros(ok.shape, 'f4'); p, n = P[ok], np.abs(N[ok]) ** 6; n /= n.sum(1, keepdims=True); s = lambda a, b: cv2.remap(T, rs((a * px) % T.shape[1]), rs((b * px) % T.shape[0]), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP).ravel()[:len(p)]
    o[ok] = n[:, 1] * s(p[:, 0], p[:, 2]) + n[:, 0] * s(p[:, 1], p[:, 2]) + n[:, 2] * s(p[:, 0], p[:, 1]); return o
def jaw(m):
    """the lower face hung on the jaw: 1 at the chin, 0 at the cheekbones, eased between (the lips part, for they are not joined)"""
    V, F = m['V'], m['F']; n = len(V); e = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); G = sp.coo_matrix((np.ones(len(e)), e.T), (n, n)).tocsr(); G = ((G + G.T) > 0).astype(float); Lp = sp.diags(np.asarray(G.sum(1)).ravel()) - G
    one = (V[:, 2] < 131.5) & (V[:, 2] > 127.4) & (V[:, 1] > 6.2); zero = (V[:, 2] > 133.6) | (V[:, 1] < 1.6) | (V[:, 2] < 124.8) | (m['part'] < 2.5)
    fx = one | zero; x = one.astype(float); fr = np.where(~fx)[0]; x[fr] = spsolve(Lp[fr][:, fr].tocsc(), -Lp[fr][:, np.where(fx)[0]] @ x[fx]); return np.clip(x, 0, 1)
def ball(c, r, n=28):
    t, p = np.meshgrid(np.linspace(0, np.pi, n + 1), np.linspace(0, 2 * np.pi, 2 * n + 1)); V = np.stack([np.cos(p) * np.sin(t), np.cos(t), np.sin(p) * np.sin(t)], -1).reshape(-1, 3) * r + c; k = n + 1; i = (np.arange(2 * n)[:, None] * k + np.arange(n)).ravel(); F = np.vstack([np.c_[i, i + 1, i + k], np.c_[i + 1, i + k + 1, i + k]]); s = np.einsum('ij,ij->i', np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), V[F].mean(1) - c); F[s < 0] = F[s < 0][:, ::-1]; return V, F[np.abs(s) > 1e-9]
def mouth(m):
    s = E.dump('build/enemy/h/meshes/actors/character/character assets/mouth/mouthhuman.nif')['shapes'][0]; ix = {n: i for i, n in enumerate(m['names'])}; b = s['bones'][0]; n = next(q for q in m['names'] if q.startswith('NPC Head')); V = np.c_[np.array(s['v'], float), np.ones(len(s['v']))] @ (m['G'][ix[n]] @ E.m4(b['m'])).T; return V[:, :3], np.array(s['t']), np.array(s['uv'], float)
def bake(person='risen', look='none', bald=False, out_=None):
    import enemygore as X
    enc = lambda x, e='.png': None if x is None else cv2.imencode(e, x, [cv2.IMWRITE_PNG_COMPRESSION, 1] if e == '.png' else [cv2.IMWRITE_JPEG_QUALITY, 96])[1]
    m, t, p = pickle.load(open(W / ('base_woman.pkl' if person == 'woman' else 'base.pkl'), 'rb')); whole = m['V'].copy(); m['V'] = X.dig(m['V'], U.calm(U.normals(m['V'], m['F']), m['F'], 6), look); ix = {n: i for i, n in enumerate(m['names'])}; hd, jw = [next(i for n, i in ix.items() if k in n) for k in ('NPC Head [Head]', 'Jaw')]
    w = jaw(m); m['Q'] = m['Q'] * (1 - w[:, None]); m['Q'][:, jw] += w; print('jaw', (w > .5).sum())
    V, F = m['V'], m['F']; c = V[F].mean(1); r = np.hypot(c[:, 0], c[:, 1]); ax = np.abs(c[:, 0]); head = c[:, 2] > 116.5
    hidden = ~X.near(c, look) & (look != 'ember') & (((c[:, 2] > 20.5) & (c[:, 2] < 112.5) & (ax < 14.5)) | ((ax >= 14.2) & (c[:, 2] > 100))); hidden |= np.zeros(len(c), bool); occ = [(o['V'], o['F']) for o in (m, t, p)]
    eyes = [ball(np.array([s_ * 2.42, 4.85, 137.72]), 1.27) for s_ in (-1, 1)]; occ += eyes
    VH, VB = views(R / f'{person}_head.jpg', HEAD, occ), views(R / f'{person}_sheet.jpg', BODY, occ); T = weave(); out = []
    E_ = dict(V=np.vstack([e[0] for e in eyes]), F=np.vstack([eyes[0][1], eyes[1][1] + len(eyes[0][0])])); E_['Q'] = np.zeros((len(E_['V']), V.shape[0] and len(m['names']))); E_['Q'][:, hd] = 1
    n0 = len(V); hm = dict(V=V, F=F[head & ~hidden], Q=m['Q']); hm = sub(dict(V=V, F=F, Q=m['Q']), head & ~hidden)
    for name, o, VW, n, cloth in (('head', hm, VH, 4096, 0), ('limbs', sub(m, ~head & ~hidden), VB, 2048, 0), ('eyes', E_, VH, 1024, 0), ('tunic', t, VB, 4096, 1), ('trousers', sub(p, p['V'][p['F']].mean(1)[:, 2] < 69.), VB, 2048 if person == 'woman' else 4096, .8)):
        a = unwrap(o, n); P, N, ok = sheet(a['V'], a['N'], a['UV'], a['F'], n); col, seen = paint(P, N, ok, VW)
        if name == 'limbs':      # the wrists and ankles are near enough the head's paint in light already
            pass
        good = ok & (seen > .012); conf = np.where(ok, np.clip((np.log10(np.maximum(seen, 1e-9)) + 3.) / 1.6, 0, 1), 1).astype('f4'); conf = np.clip(mblur(conf[..., None].repeat(3, 2), ok, 5)[..., 0], 0, 1); conf = conf * conf * (3 - 2 * conf); full = spread(col, good if good.any() else ok).astype('f4'); need = ok & (conf < .995); print(name, len(a['F']), 'filled', round(float(need.sum() / ok.sum()), 3))
        if need.any():
            from scipy.spatial import cKDTree
            sm = blur(full, 1.2)[good][::41]; up = np.array([1, 1, 4.5 if name == 'tunic' else 1]); q3 = np.c_[P[good][::41] * up, 2.5 * N[good][::41]]; d3, i3 = cKDTree(q3).query(np.c_[P[need] * up, 2.5 * N[need]], 10, workers=2); w3 = 1 / (d3 ** 2 + .15); fl = (sm[i3] * w3[..., None]).sum(1) / w3.sum(1)[:, None]; r_ = np.random.default_rng(2); nz_ = sum(blur(r_.normal(0, 1, ok.shape).astype('f4'), s_) * s_ * 1.6 for s_ in (1.5, 5, 14)); fl *= (1 + .055 * nz_[need])[:, None]; 
            if name in ('tunic', 'head'):      # over the shoulders and crown, where no picture looked: the weave, rings or skin of the slope just before it, turned over the top
                pn = P[need]; hi = np.clip((pn[:, 2] - (112 if name == 'tunic' else 140)) / 4, 0, 1) * np.clip(N[need][:, 2] * 3 - .3, 0, 1); im, d_, VP, yaw = VW[0 if name == 'tunic' else 1]; y0 = -5.2 if name == 'tunic' else -3.; hs = np.c_[pn[:, 0], pn[:, 1], pn[:, 2] - 2.2 - 1.05 * np.abs(pn[:, 1] - y0) * (1 if name == 'tunic' else .8), np.ones(len(pn))] @ VP.T; g_im = im.astype('f4'); lowp = blur(g_im, 14); hh, ww = im.shape[:2]; sm_ = lambda q_: cv2.remap(q_, rs((hs[:, 0] * .5 + .5) * ww - .5), rs((.5 - hs[:, 1] * .5) * hh - .5), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).reshape(-1, 3)[:len(pn)]; src = sm_(g_im); fl = fl * (1 - hi[:, None]) + hi[:, None] * src * np.clip(fl.mean(1) / np.maximum(sm_(lowp).mean(1), 8), .6, 1.5)[:, None]
            k3 = conf[need][:, None]; full[need] = col[need] * k3 + fl * (1 - k3)
        thr = None
        if cloth and person in ('risen', 'woman'): d = threads(P, N, ok, T) * cloth; full = full * (1 + .9 * np.clip(d, -.6, .6))[..., None]; thr = d * .55
        g_, k_ = np.zeros(ok.shape, 'f4'), np.ones(ok.shape, 'f4'); glow = None; add = np.zeros(ok.shape, 'f4'); idx = np.where(ok.ravel())[0]
        for a0 in range(0, len(idx), 1500000):
            j_ = idx[a0:a0 + 1500000]; c_, h_, gg, kk = X.dress(P.reshape(-1, 3)[j_].astype('f4'), N.reshape(-1, 3)[j_], full.reshape(-1, 3)[j_].astype('f4').copy(), look, name); full.reshape(-1, 3)[j_] = c_; add.ravel()[j_] = h_; g_.ravel()[j_] = gg; k_.ravel()[j_] = kk
            if look == 'ember' and name not in ('eyes',):
                if glow is None: glow = np.zeros((*ok.shape, 3), 'f4')
                glow.reshape(-1, 3)[j_] = X.heatcol(X.LAST_HEAT)
            if look == 'bloat':
                import enemyspecial as Z
                if glow is None: glow = np.zeros((*ok.shape, 3), 'f4')
                glow.reshape(-1, 3)[j_] = Z.GLOW
        if look == 'ember' and name == 'eyes': glow = np.repeat(np.array([[[.10, .45, 1.]]], 'f4'), ok.shape[0], 0).repeat(ok.shape[1], 1) * .9; full = full * .25
        if look != 'none': thr = spread(add, ok) * .5 + (0 if thr is None else thr * (.35 if look == 'ember' else 1))
        full = spread(np.clip(full, 0, 255).astype(np.uint8), cv2.erode(ok.astype(np.uint8), np.ones((3, 3))) > 0); nrm = relief(full, ok, {'head': 9., 'limbs': 6., 'eyes': 1., 'tunic': 5., 'trousers': 4.5}[name], extra=thr); al = np.full(ok.shape, 255, np.uint8)
        if cloth: al = spread(np.where(ok, __import__('enemywoman').hem(P, name) if person == 'woman' else fray(P, name), 0).astype(np.uint8), ok)
        if name == 'head': skull = a
        al = np.where(k_ < .5, 0, np.where(al > 0, 255 - (g_ * 110).astype(np.uint8), 0)).astype(np.uint8); al = spread(al, ok)
        import gc, ctypes; gc.collect(); ctypes.CDLL('libc.so.6').malloc_trim(0)
        out.append(dict(name=name, V=a['V'], F=a['F'], UV=a['UV'], Q=a['Q'], tex=enc(np.dstack([full, al])), nrm=enc(nrm, '.jpg'), glow=None if glow is None else enc((np.clip(spread(glow, ok), 0, 1) * 255).astype(np.uint8), '.jpg'))); print(name, 'done', flush=True)
        P = N = ok = col = seen = full = nrm = al = conf = good = need = g_ = k_ = add = idx = thr = glow = c_ = h_ = d = sm = q3 = d3 = i3 = w3 = fl = j_ = gg = kk = None; gc.collect(); ctypes.CDLL('libc.so.6').malloc_trim(0)
    if not bald: out.append(__import__('enemywoman').locks(skull, m) if person == 'woman' else hair(skull, hd, len(m['names'])))
    mv = mouth(m); q = np.zeros((len(mv[0]), len(m['names']))); low = mv[0][:, 2] < 0; q[:, hd] = 1; out.append(dict(name='mouth', V=mv[0], F=mv[1], UV=mv[2], Q=q, tex=None, nrm=None)); 
    for a in out:
        for k in ('tex', 'nrm', 'glow'): a[k] = a.get(k) if a.get(k) is None or a[k].ndim == 1 or a[k].shape[1] == 1 else enc(a[k])
    pickle.dump(dict(parts=out, names=m['names'], par=m['par'], G=m['G'], body=(whole, m['F'], m['Q'])), open(W / f'{out_ or person}.pkl', 'wb')); print('baked', out_ or person)
if __name__ == '__main__': bake(*sys.argv[1:3], bald='bald' in sys.argv, out_=sys.argv[4] if len(sys.argv) > 4 else None)
