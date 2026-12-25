"""the risen's preview: python3 tools/enemyfilm.py sheet | film <segment>"""
import sys, pickle, numpy as np, cv2, armview as A, enemyanim as M
from enemy import W, ROOT
BG = (30, 33, 36)
import os
def dec(x):
    if x is None: return None
    h = int(os.environ.get('TEX', 0)); a = cv2.imdecode(x, cv2.IMREAD_UNCHANGED); return cv2.resize(a, (h, h), interpolation=cv2.INTER_AREA) if h and a.shape[0] > h else a
def load(who='farmer'):
    IR = who == 'ironbound'; q = pickle.load(open(W / f"{'guard' if IR else who}.pkl", 'rb')); o, names, par, G = q['parts'], q['names'], q['par'], q['G']
    for a in o: a['tex'], a['nrm'], a['glow'] = dec(a['tex']), dec(a['nrm']), dec(a.get('glow'))
    for a in o:
        if who == 'guard' and a['name'] in ('head', 'limbs'): a['tex'][..., :3] = (a['tex'][..., :3] * np.array([.78, .78, .76])).astype(np.uint8)
    if IR:
        import enemyplate as PL
        o[:] = [a for a in o if a['name'] != 'hair']; C_ = [a['V'] for a in o if a['name'] in ('limbs', 'tunic', 'trousers')] + [q['body'][0]]
        for a in o:
            if a['name'] in ('mouth', 'eyes'): continue
            V0 = a['V']; a['V'] = PL.brute(V0); u, r = np.unique(V0.round(4), axis=0, return_inverse=True); n = A.normals(a['V'], a['F']); s_ = np.zeros((len(u), 3)); np.add.at(s_, r.ravel(), n); s_ = s_[r.ravel()]; a['N'] = s_ / (np.linalg.norm(s_, axis=1, keepdims=True) + 1e-9)
            if a['name'] != 'eyes': a['tex'][..., :3] = (a['tex'][..., :3] * (.62 if a['name'] in ('tunic', 'trousers') else .55)).astype(np.uint8)
        q['body'] = (PL.brute(q['body'][0]), *q['body'][1:]); tx, nm = PL.iron(int(os.environ.get('TEX', 2048)) if int(os.environ.get('TEX', 0) or 0) <= 2048 else 2048); PLT = PL.plates(PL.brute(np.vstack(C_)), None, None, names, G)
    if who == 'bloated':
        import enemyspecial as Z
        for a in o:
            if a['name'] == 'mouth': continue
            if a['name'] == 'limbs': Z.patch(a)
            V0 = a['V']; a['V'] = Z.warp(V0) + (Z.swell(V0) if a['name'] in ('head', 'limbs') else 0) + (Z.tuck(V0) if a['name'] == 'limbs' else Z.belt(V0) if a['name'] == 'trousers' else 0); u, r = np.unique(V0.round(4), axis=0, return_inverse=True); a['N'] = A.normals(a['V'], r.ravel()[a['F']]) if 0 else None; n = A.normals(a['V'], a['F']); s_ = np.zeros((len(u), 3)); np.add.at(s_, r.ravel(), n); s_ = s_[r.ravel()]; a['N'] = s_ / (np.linalg.norm(s_, axis=1, keepdims=True) + 1e-9)
        q['body'] = (Z.warp(q['body'][0]), *q['body'][1:])
    rig = M.Rig(names, par, G); S = []
    from PIL import Image
    for a in o:
        if a['tex'] is None: t = np.array(Image.open(next((W / 'h').rglob('mouthhuman.dds'))).convert('RGB')).astype(float); a['tex'] = np.dstack([np.clip(t * [.62, .55, .42], 0, 255).astype(np.uint8)[..., ::-1], np.full(t.shape[:2], 255, np.uint8)])
        S.append(A.Shape(a['V'], a['F'], a['UV'], a['tex'][..., [2, 1, 0, 3]], a['nrm'], None if a['glow'] is None else a['glow'][..., ::-1], N=a.get('N'), rough={'eyes': 1.6, 'head': .45, 'limbs': .3, 'hair': 1., 'mouth': 1.2}.get(a['name'], .08)))
    if IR:
        IT = tx[..., [2, 1, 0, 3]].copy()
        for a in PLT: s_ = A.Shape(a['V'], a['F'], a['UV'], IT, nm, N=a['N'], rough=.7); s_.tint = (1.25, 1.24, 1.24); s_.plate = a['name']; S.append(s_); o.append(a)
    # the lower teeth and tongue go with the jaw
    for a in o:
        if a['name'] == 'mouth': hd, jw = rig.b['head'], rig.b['jaw']; import scipy.sparse as sp; from scipy.sparse.csgraph import connected_components; V, F = a['V'], a['F']; _, r = np.unique(V.round(3), axis=0, return_inverse=True); r = r.ravel(); n = r.max() + 1; c = connected_components(sp.coo_matrix((np.ones(2 * len(F)), (r[np.r_[F[:, 0], F[:, 1]]], r[np.r_[F[:, 1], F[:, 2]]])), (n, n)), False)[1][r]; zc = np.array([V[c == k][:, 2].mean() for k in range(c.max() + 1)]); print('mouth pieces', zc.round(2)); low = np.clip((133.0 - V[:, 2]) / .5 + .5, 0, 1) if len(zc) < 2 else (zc[c] < 133.0).astype(float); a['Q'][:, hd] = 1 - low; a['Q'][:, jw] = low
    sk = M.Skin(o, rig, S); sk.parts = o; sk.body = q['body']; return rig, S, sk
def floor(R=620, n=2048):
    g = np.random.default_rng(5); f = np.hypot(*np.meshgrid(np.fft.fftfreq(n) * n, np.fft.rfftfreq(n) * n, indexing='ij')); z = np.fft.rfft2(g.normal(size=(n, n))); h = np.fft.irfft2(z * np.where(f > 1.5, 1 / np.maximum(f, 1) ** 1.55, 0), (n, n)).astype('f4'); h /= h.std() * 5; h = np.clip(h + .5, 0, 1)
    st = np.zeros((n, n), 'f4')
    for _ in range(900): x, y, r = g.integers(0, n, 2).tolist() + [int(g.integers(3, 13))]; cv2.ellipse(st, (x, y), (r, int(r * g.uniform(.5, .9))), float(g.uniform(0, 180)), 0, 360, float(g.uniform(.5, 1)), -1, cv2.LINE_AA)
    hh = h * 1.2 + cv2.GaussianBlur(st, (0, 0), 2) * .5; c = np.array([50, 58, 60]) * (.55 + .75 * h[..., None]) + st[..., None] * np.array([26, 25, 22]); c *= (.94 + .12 * g.random((n, n, 1)))
    dx, dy = cv2.Sobel(hh, cv2.CV_32F, 1, 0) * 5, cv2.Sobel(hh, cv2.CV_32F, 0, 1) * 5; N = np.dstack([-dx, dy, np.ones_like(h)]); N /= np.linalg.norm(N, axis=2, keepdims=True); k = R / 130.
    V = np.array([[-R, -R, 0], [R, -R, 0], [R, R, 0], [-R, R, 0]], float); gt_ = np.clip(c, 0, 255).astype(np.uint8)[..., ::-1].copy(); s = A.Shape(V, np.array([[0, 1, 2], [0, 2, 3]]), np.array([[-k, -k], [k, -k], [k, k], [-k, k]]), gt_, ((N * .5 + .5) * 255).astype(np.uint8), rough=.05); s.V = V; s.gtex = gt_; s.uv = np.array([[-k, -k], [k, -k], [k, k], [-k, k]]); return s
def roll(fl, y): fl.b.write(np.hstack([fl.V, np.tile([0, 0, 1.], (4, 1)), fl.uv + [0, y / 260.]]).astype('f4').tobytes())
A.P['fog'] = (*[c / 255 for c in BG], 560.)
SEG = dict(
    look=(6.2, lambda t: M.idle(t), lambda t, h: dict(yaw=-25 + 360 * M.ease(t / 6.2), at=(0, 5, 68), dist=330, fov=26, pitch=4), 'THE RISEN'),
    face=(5., lambda t: M.idle(t + 1), lambda t, h: dict(yaw=-38 + 78 * M.ease(t / 5.), at=tuple(h + [0, 3, -6.5]), dist=92, fov=23, pitch=1), ''),
    walk=(6., lambda t: M.walk(t), lambda t, h: dict(yaw=12 + 88 * M.ease(np.clip((t - 1.5) / 3.5, 0, 1)), at=(0, 12, 64), dist=330, fov=26, pitch=4), 'SHAMBLE'),
    run=(4.6, lambda t: M.run(t), lambda t, h: dict(yaw=18 + 84 * M.ease(np.clip((t - 1.3) / 2.5, 0, 1)), at=(0, 14, 64), dist=340, fov=27, pitch=3), 'RUN'),
    rake=(1.35 * 2 + 3.2, None, None, 'RAKE'), seize=(1.65 * 2 + 3.7, None, None, 'SEIZE AND BITE'))
def attack(fn):
    T = fn.T; b = T * 2
    def tm(t): return t % T if t < b else min((t - b) * .45, T)
    return (lambda t: fn(tm(t))), (lambda t, h: dict(yaw=62, at=(0, 24, 66), dist=350, fov=26, pitch=4) if t < T else dict(yaw=4, at=(0, 40, 96), dist=165, fov=52, pitch=7) if t < b else dict(yaw=40 - 10 * (t - b) / 3, at=(0, 22, 84), dist=250, fov=27, pitch=3))
def film(seg, a=0, z=None, res=(1920, 1080)):
    import subprocess
    n, fn, cam, cap = SEG[seg]
    if fn is None: fn, cam = attack(getattr(M, seg))
    rig, S, sk = load(); fl = floor(); v = dict(walk=M.WALK['v'], run=M.RUN['v']).get(seg, 0); N = int(n * 60); z = N if z is None else min(z, N); ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '%dx%d' % res, '-r', '60', '-i', '-', '-c:v', 'libx264', '-crf', '15', '-preset', 'fast', '-pix_fmt', 'yuv420p', str(W / f'f_{seg}_{a:04d}.mp4')], stdin=subprocess.PIPE)
    from PIL import Image, ImageDraw, ImageFont
    ov = Image.new('L', res); ImageDraw.Draw(ov).text((64, res[1] - 104), cap, font=ImageFont.truetype(str(next(ROOT.glob('assets/fonts/Cinzel*egular*'))), 40), fill=215); ov = np.array(ov)[..., None].astype('f4') / 255; g = np.hypot(*np.meshgrid(np.linspace(-1, 1, res[0]), np.linspace(-1, 1, res[1]))); vig = (1 - .38 * np.clip(g - .45, 0, 1) ** 1.5)[..., None].astype('f4'); prev = None
    for i in range(max(a - 40, 0), z):
        t = i / 60; c = fn(t); Wm = rig.pose(c); hp = Wm[rig.b['head']][:3, 3] + [0, 3, 3]; cut = prev is None or np.linalg.norm(hp - prev) > 9; prev = hp; sk.put(Wm, None if cut else 1 / 60.)
        if i < a: continue
        roll(fl, v * t); im = A.view(S + [fl], res=res, bg=BG, expo=.86, **cam(t, hp)).astype('f4') * vig; k = min(1, i / 14, (N - 1 - i) / 14); im = (im * (1 - ov) + ov * np.array([205, 214, 218])) * k; ff.stdin.write(np.clip(im, 0, 255).astype(np.uint8).tobytes())
    ff.stdin.close(); ff.wait()
if __name__ == '__main__' and sys.argv[1] == 'sheet':
    rig, S, sk = load(); fl = floor(); S2 = S + [fl]; rows = []
    def shot(c, yaw, **k): sk.x = None; sk.put(rig.pose(c), None); return A.view(S2, yaw, (330, 560), **{**dict(at=(0, 6, 66), dist=430, fov=24, bg=BG, pitch=4), **k})
    for nm, fn, ts, yaws in (('walk', M.walk, np.arange(8) / 8 * M.WALK['T'], (90, 25)), ('run', M.run, np.arange(8) / 8 * M.RUN['T'], (90, 25)), ('rake', M.rake, (0, .2, .34, .46, .55, .64, .8, 1.05), (90, 25)), ('seize', M.seize, (0, .2, .32, .48, .6, .78, .91, 1.05), (90, 25))):
        for y in yaws: rows.append(np.hstack([shot(fn(t), y) for t in ts]))
    [cv2.imwrite(f'/tmp/im/s{i}.jpg', np.vstack(rows[i * 4:i * 4 + 4])) for i in (0, 1)]
    Wm = rig.pose(M.idle(0)); sk.x = None; sk.put(Wm, None); hp = Wm[rig.b['head']][:3, 3] + [0, 3, -5]; cv2.imwrite('/tmp/im/s2.jpg', np.hstack([A.view(S2, y, (640, 900), at=tuple(hp), dist=95, fov=24, bg=BG, pitch=2, expo=.86) for y in (0, 40, 90)]))
elif __name__ == '__main__': film(sys.argv[2], *[int(x) for x in sys.argv[3:5]])
