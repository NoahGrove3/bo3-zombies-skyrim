"""(Noah, Dec 23, 22:11: "if you can come up with a few examples of an idle animation for the cursed and freed echo alter as well as freeing and discovery animations that would be cool")
three of each, on the altar's own game models and sheets: every slab, column, drum and stone moved as the game can move it (each is its own shape in shrine.nif), the light laid
through the same glow maps, green cursed and blue freed. One clip per kind, its three versions one after another, each with its letter.

    python3 tools/altaropts.py cursed | freed | discover | freeing | all      build/altaropt/<kind>.mp4      (STILL=A2.5,B3 for frames only)"""
import math, os, pathlib, subprocess, sys
import numpy as np, cv2, moderngl
from PIL import Image
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT / 'tools')); W = ROOT / 'build/altaropt'; T = ROOT / 'assets/fx/Textures/CurseOfAlduin/shrine'; M_ = ROOT / 'assets/fx/Meshes/CurseOfAlduin/shrine'
import glpreview as G
from glpreview import C, QUAD, PT, SM, SMT, SKY, skyv, trs, WD, HT
C.gc_mode = 'auto'; FPS = 60; G_, B_ = np.array([.16, .80, .26]), np.array([.10, .36, 1.]); Z0 = -36.
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def bump(x, w): return np.exp(-(x / w) ** 2)
VSM = '''#version 330
uniform mat4 M, VP, SVP; in vec3 p; in vec2 uv; in vec3 n; out vec3 w, m, l; out vec2 t; out vec4 s; void main(){ vec4 q=M*vec4(p,1); w=q.xyz; l=p; m=mat3(M)*n; t=uv; s=SVP*q; gl_Position=VP*q; }'''
MESH = C.program(vertex_shader=VSM, fragment_shader='''#version 330
uniform sampler2D td, tn, tg; uniform sampler2DShadow sm; uniform vec3 eye, sun, c0, c1; uniform float gain, blue, wr, ww, wa, rough, tile; uniform int mode, nl, glows; uniform float sec[24], secb[24]; uniform vec3 lp[8], lc[8];
in vec3 w, m, l; in vec2 t; in vec4 s; out vec4 o;
float shade(){ vec3 q=s.xyz/s.w*.5+.5; if(q.x<0.||q.y<0.||q.x>1.||q.y>1.) return 1.; float a=0.; for(int i=-1;i<2;i++) for(int j=-1;j<2;j++) a+=texture(sm,vec3(q.xy+vec2(i,j)/1400.,q.z-.0016)); return a/9.; }
void main(){ vec2 u=t*tile; vec3 n=normalize(m), v=normalize(eye-w); vec3 q=texture(tn,u).rgb*2.-1.; vec3 a=dFdx(w), b=dFdy(w); vec2 c=dFdx(u), e=dFdy(u); vec3 X=a*e.y-b*c.y; if(dot(X,X)>1e-12){ X=normalize(X-n*dot(n,X)); vec3 Y=cross(n,X)*(c.x*e.y-c.y*e.x<0.?-1.:1.); n=normalize(X*q.x+Y*q.y+n*max(q.z,.25)); }
 vec3 d=texture(td,u).rgb; if(glows==2){ d=mix(d,texture(td,u*.37+.31).rgb,.5)*(.55+.9*texture(td,u*.061).g); } d*=d; float sh=shade(); float nd=max(dot(n,sun),0.); vec3 r=d*(vec3(1.05,1.12,1.32)*nd*sh*1.95+vec3(.15,.175,.25)*(.7+.5*n.z)); r+=pow(max(dot(n,normalize(sun+v)),0.),30.)*rough*sh*vec3(.6,.7,.9);
 for(int i=0;i<nl;i++){ vec3 z=lp[i]-w; float g=length(z); r+=(d+.004)*lc[i]*max(dot(n,z/g)*.7+.3,0.)/(1.+g*g/5200.)*2.4; }
 if(glows==1){ float g=max(texture(tg,u).r-.17,0.)/.83*(tile<0.?1.:1.), k=gain, z=blue; float R=length(l.xy); if(mode==1){ float f=atan(l.y,l.x)/6.2831853*24.; f=mod(f+24.,24.); int i=int(f); int j=(i+1)%24; float x=fract(f); k*=mix(sec[i],sec[j],x); z=clamp(z+mix(secb[i],secb[j],x),0.,1.); }
  if(mode>0){ k+=wa*exp(-pow((R-wr)/ww,2.)); if(mode==2) z=smoothstep(wr+10.,wr-14.,R); } vec3 cc=pow(mix(c0,c1,z),vec3(1.45)); r+=cc*g*k*1.35+vec3(.5)*g*max(k-1.7,0.)*.35; }
 float fog=1.-exp(-length(eye-w)/2300.); o=vec4(mix(r,vec3(.030,.043,.072),fog),0); }''')
DEP = C.program(vertex_shader='#version 330\nuniform mat4 M, SVP; in vec3 p; void main(){ gl_Position=SVP*M*vec4(p,1); }', fragment_shader='#version 330\nvoid main(){}')
GLO = C.program(vertex_shader='#version 330\nuniform mat4 VP; in vec3 p; in vec3 n; in vec3 c; out vec3 k, m, w; void main(){ k=c; m=n; w=p; gl_Position=VP*vec4(p,1); }', fragment_shader='''#version 330
uniform vec3 eye; in vec3 k, m, w; out vec4 o; void main(){ float f=abs(dot(normalize(m),normalize(eye-w))); o=vec4(k*pow(f,1.6),0); }''')
ST = C.depth_texture((2048, 2048)); ST.compare_func = '<='; ST.repeat_x = ST.repeat_y = False; SF = C.framebuffer(depth_attachment=ST)
SUN = np.array([.45, -.42, .62]); SUN /= np.linalg.norm(SUN)
def tx(path, size=2048):
    k = (str(path), size)
    if k not in tx.c:
        q = W / (pathlib.Path(path).stem + f'_{size}.png')
        if pathlib.Path(path).suffix == '.dds':
            if not q.exists() or q.stat().st_mtime < pathlib.Path(path).stat().st_mtime: im = Image.open(path).convert('RGB'); im.thumbnail((size, size)); im.save(q, compress_level=1)
            path = q
        a = np.ascontiguousarray(np.array(Image.open(path).convert('RGB'))); t = C.texture(a.shape[1::-1], 3, a.tobytes(), alignment=1); t.build_mipmaps(); t.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR); t.anisotropy = 8; tx.c[k] = t
    return tx.c[k]
tx.c = {}
FLAT = C.texture((1, 1), 3, bytes([128, 128, 255])); BLACK = C.texture((1, 1), 3, bytes(3))
def vao(p, u, n, prog=MESH): b = C.buffer(np.c_[p, u, n].astype('f4').tobytes()); return C.vertex_array(prog, [(b, '3f 2f 3f', 'p', 'uv', 'n')]), C.vertex_array(DEP, [(b, '3f 2x4 3x4', 'p')])


class Piece:
    def __init__(s, name, p, u, n, d, nm, g, grp, idx, lv=0): s.name, s.d, s.n, s.g, s.grp, s.idx, s.lv = name, d, nm, g, grp, idx, lv; s.va, s.dv = vao(p, u, n); s.c = (p.min(0) + p.max(0)) / 2; s.lo = p.min(0); s.ang = math.atan2(s.c[1], s.c[0]); s.rough = .05
def read(obj):
    V, U, S, cur = [np.zeros(3)], [np.zeros(2)], [], None
    for l in open(obj):
        q = l.split()
        if not q: continue
        if q[0] == 'v': V.append([float(x) for x in q[1:4]])
        elif q[0] == 'vt': U.append([float(x) for x in q[1:3]])
        elif q[0] == 'g': cur = [q[1], '', []]; S.append(cur)
        elif q[0] == 'usemtl': cur[1] = l.strip().split('\\')[-1]
        elif q[0] == 'f': cur[2] += [[int(y or 0) for y in (x.split('/') + ['0'])[:2]] for x in q[1:4]]
    V, U = np.array(V, float), np.array(U, float); o = []
    for name, mt, f in S:
        f = np.array(f); p = V[f[:, 0]]; u = U[f[:, 1]] * [1, 1]; t = p.reshape(-1, 3, 3); fn = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); fl = fn / (np.linalg.norm(fn, axis=1, keepdims=True) + 1e-9); key, inv = np.unique(np.round(p, 2), axis=0, return_inverse=True); inv = inv.ravel(); A = np.zeros((len(key), 3)); np.add.at(A, inv, np.repeat(fn, 3, 0)); A /= np.linalg.norm(A, axis=1, keepdims=True) + 1e-9
        n = A[inv]; h = np.repeat(fl, 3, 0); k = (n * h).sum(1) < .72; n[k] = h[k]; o.append((name, mt, p, u, n))   # (soft where it is round, hard at an edge)
    return o
def flipv(): return os.environ.get('FLIPV', '1') == '1'
COLS = [(194, 0, 204.6), (96.5, -168, 231.6), (-96.6, -167.5, 282.0), (-193.4, 0, 231.6), (-96.6, 167.5, 282.0), (97.6, 168, 282.0)]; PA = [math.atan2(y, x) for x, y, _ in COLS]
HZ = 187. + Z0
def build():
    o = []; fx = lambda u: np.c_[u[:, 0], 1 - u[:, 1]] if flipv() else u
    for name, mt, p, u, n in read(W / 'shrine.obj'):
        p = p + [0, 0, Z0]; nm = name.split(':')[0]; c = (p.min(0) + p.max(0)) / 2; b = mt[:-6]
        if 'platform' in mt:
            lv = {0: 0, 6: 1, 12: 2, 18: 3}.get(int(round(p[:, 2].min())), 5 if nm.startswith('poly') else 4 if nm == 'plate_large' else 6); o.append(Piece(nm, p, fx(u), n, tx(T / f'{b}_d.dds', 4096), tx(T / f'{b}_n.dds', 4096), tx(T / f'{b}_g.dds', 2048) if nm.startswith('plate') else BLACK, 'plat', 0, lv))
        else: k = int(np.argmin([math.hypot(c[0] - x, c[1] - y) for x, y, _ in COLS])); o.append(Piece(nm, p, fx(u), n, tx(T / f'{b}_d.dds', 4096), tx(T / f'{b}_n.dds', 4096), BLACK, 'pillar', k, {'base': 0, 'column': 1, 'top': 2}[nm]))
    for k in range(7):
        n_ = 'heartstone' if k == 6 else f'runestone{k + 1}'; ob = W / f'{n_}.obj'; ob.exists() or subprocess.run(['/home/claude/tools/nifobj', str(M_ / f'{n_}.nif'), str(ob)], check=True, capture_output=True)
        for name, mt, p, u, n in read(ob):
            b = mt[:-6]; g = T / f'{b}_g.dds'; o.append(Piece(name, p, fx(u), n, tx(T / f'{b}_d.dds'), tx(T / f'{b}_n.dds'), tx(g) if g.exists() else BLACK, 'heart' if k == 6 else 'stone', k))
    return o
def rock(seed, r=1.):
    q = np.random.default_rng(seed); a = q.normal(0, 1, (26, 3)); a /= np.linalg.norm(a, axis=1, keepdims=True); a *= q.uniform(.7, 1.1, (26, 1)) * [1, .8, .7]
    from scipy.spatial import ConvexHull
    h = ConvexHull(a); P, N = [], []
    for s in h.simplices: t = a[s]; n = np.cross(t[1] - t[0], t[2] - t[0]); t = t if n @ t.mean(0) > 0 else t[::-1]; n = np.cross(t[1] - t[0], t[2] - t[0]); n /= np.linalg.norm(n) + 1e-9; P += list(t); N += [n] * 3
    P, N = np.array(P) * r, np.array(N); return vao(P, P[:, :2] * .35 + P[:, 2:] * .2, N)
def tube(path, rad, col, m=7):
    """a round body of light along a path (n x 3), its girth and colour along it: triangles for GLO"""
    P = np.asarray(path, float); n = len(P); d = np.gradient(P, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9; up = np.where(np.abs(d[:, 2:]) > .9, [[1., 0, 0]], [[0, 0, 1.]]); x = np.cross(d, up); x /= np.linalg.norm(x, axis=1, keepdims=True) + 1e-9; y = np.cross(d, x); a = np.linspace(0, 2 * np.pi, m); N = x[:, None] * np.cos(a)[None, :, None] + y[:, None] * np.sin(a)[None, :, None]; R = np.broadcast_to(np.asarray(rad, float), (n,)); V = P[:, None] + N * R[:, None, None]; Cc = np.broadcast_to(np.asarray(col, float).reshape(-1, 3) if np.ndim(col) > 1 else np.asarray(col, float)[None], (n, 3)); Cc = np.repeat(Cc[:, None], m, 1)
    i = np.arange(n * m).reshape(n, m); q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[:-1, :-1], i[1:, 1:], i[1:, :-1]], -1).reshape(-1); return np.concatenate([V, N, Cc], -1).reshape(-1, 9)[q]
def bolt(a, b, seed, jag=.10, n=5, rad=1.1, col=(1, 1, 1), forks=3, hot=1.):
    """a forked lightning bolt from a to b, a white-hot thread in a coloured sleeve"""
    r = np.random.default_rng(seed); o = []
    def path(a, b, k, jg):
        P = np.array([a, b], float)
        for i in range(k): m = (P[:-1] + P[1:]) / 2; L = np.linalg.norm(P[1:] - P[:-1], axis=1, keepdims=True); m = m + r.normal(0, 1, m.shape) * L * jg; q = np.empty((len(P) * 2 - 1, 3)); q[::2], q[1::2] = P, m; P = q
        return P
    a, b = np.array(a, float), np.array(b, float); P = path(a, b, n, jag); c = np.array(col); L = np.linalg.norm(b - a)
    def lay(P, k): t = np.linspace(1, .55, len(P)); o.append(tube(P, rad * k * t, c * .9 * hot)); o.append(tube(P, rad * k * .34 * t, (c * .3 + .7) * 1.6 * hot)); o.append(tube(P, rad * k * 2.6 * t, c * .16 * hot))
    lay(P, 1)
    for _ in range(forks): i = r.integers(len(P) // 6, len(P) * 4 // 5); d = (P[min(i + 3, len(P) - 1)] - P[i]); d = d / (np.linalg.norm(d) + 1e-9) + r.normal(0, .6, 3); lay(path(P[i], P[i] + d * L * r.uniform(.10, .26), max(2, n - 2), jag), .45)
    return np.concatenate(o)


class Dust:
    """fine sparks (streaks drawn along their flight) and lit dust puffs"""
    def __init__(s, seed=0): s.r = np.random.default_rng(seed); s.S = np.zeros((0, 14)); s.D = np.zeros((0, 15))
    def sparks(s, P, V, life, size, col, grav=0., drag=.6): n = len(P); s.S = np.r_[s.S, np.c_[P, V, np.zeros(n), np.broadcast_to(life, n), np.broadcast_to(size, n), np.broadcast_to(col, (n, 3)), np.full(n, grav), np.full(n, drag)]]
    def puffs(s, P, V, life, size, col, al, grow=1.6, drag=1.6): n = len(P); s.D = np.r_[s.D, np.c_[P, V, np.zeros(n), np.broadcast_to(life, n), np.broadcast_to(size, n), np.broadcast_to(col, (n, 3)), np.broadcast_to(al, n), np.full(n, grow), np.full(n, drag)]]
    def step(s, dt):
        for A, g in ((s.S, True), (s.D, False)):
            if not len(A): continue
            A[:, 6] += dt; dr = A[:, 13] if g else A[:, 14]; A[:, 3:6] *= np.exp(-dr * dt)[:, None]
            if g: A[:, 5] += A[:, 12] * dt; A[:, 3:5] += s.r.normal(0, 26, (len(A), 2)) * dt
            A[:, :3] += A[:, 3:6] * dt; f = A[:, 2] < 1; A[f, 2] = 1; A[f, 5] *= -.3
        s.S, s.D = s.S[s.S[:, 6] < s.S[:, 7]], s.D[s.D[:, 6] < s.D[:, 7]]
    def arr(s): A = s.S; f = A[:, 6] / A[:, 7]; al = np.minimum(1, f / .08) * (1 - f) ** 1.2; return np.c_[A[:, :3], A[:, 3:6] * 1.4, A[:, 9:12] * al[:, None], A[:, 8]].astype('f4')
    def smoke(s, eye):
        A = s.D; f = A[:, 6] / A[:, 7]; g = A[:, 13]; al = np.minimum(1, f / .07) * (1 - f) ** 1.4 * A[:, 12]; o = np.c_[A[:, :3], A[:, 9:12], A[:, 8] * (.5 + (g - .5) * (1 - (1 - f) ** 2)), al, f * 14 + (A[:, 7] * 977) % 16, (A[:, 7] * 331) % 6.28 + f * .5].astype('f4'); return o[np.argsort(-np.linalg.norm(o[:, :3] - eye, axis=1))]


class Stage:
    def __init__(s):
        s.P = build(); g = 130; r = np.random.default_rng(2); X, Y = np.meshgrid(np.linspace(-2600, 2600, g), np.linspace(-1400, 3800, g)); Z = cv2.GaussianBlur(r.normal(0, 60, (g, g)), (0, 0), 4) * 1.6; Z *= np.clip((np.hypot(X, Y) - 420) / 900, 0, 1); gy, gx = np.gradient(Z, 40.); N = np.dstack([-gx, -gy, np.ones_like(Z)]); i = np.arange(g * g).reshape(g, g); I = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[:-1, :-1], i[1:, 1:], i[1:, :-1]], -1).reshape(-1)
        s.gr = vao(np.dstack([X, Y, Z]).reshape(-1, 3)[I], np.dstack([X, Y]).reshape(-1, 2)[I] / 230., N.reshape(-1, 3)[I]); PV = ROOT / 'build/pvtex'; s.gt, s.gn = tx(PV / 'gr_d.jpg'), tx(PV / 'gr_n.jpg'); s.rk = [rock(k) for k in range(6)]; (W / 'rkdark.png').exists() or cv2.imwrite(str(W / 'rkdark.png'), (cv2.imread(str(PV / 'rk_d.jpg')) * .42).astype(np.uint8)); s.rt = tx(W / 'rkdark.png')
        f = -SUN; R = G.facing(f); V = np.eye(4); V[0, :3], V[1, :3], V[2, :3] = R[:, 0], R[:, 2], -R[:, 1]; V[:3, 3] = -V[:3, :3] @ (SUN * 900 + [0, 0, 100]); O = np.diag([1 / 460., 1 / 460., -1 / 900., 1]); O[2, 3] = -1.; s.SVP = O @ V
        s.cam((120, -600, 235), (0, 0, 128), 44)
    def cam(s, eye, at, fov, near=6.):
        s.eye = np.array(eye, float); f = np.array(at, float) - s.eye; R = G.facing(f); V = np.eye(4); V[0, :3], V[1, :3], V[2, :3] = R[:, 0], R[:, 2], -R[:, 1]; V[:3, 3] = -V[:3, :3] @ s.eye; F = 1 / np.tan(np.radians(fov) / 2); n, r = near, 9000.; s.Pj = np.array([[F * HT / WD, 0, 0, 0], [0, F, 0, 0], [0, 0, (r + n) / (n - r), 2 * r * n / (n - r)], [0, 0, -1, 0]]); s.V = V; q = s.Pj @ V @ np.array([*(s.eye + [f[0] * 50, f[1] * 50, 0]), 1]); s.hz = q[1] / q[3]
    def draw(s, F, t):
        """F: M(piece) -> matrix or None; light(piece) -> dict; lights; dust; glo [tri arrays]; rocks [(k, M)]; shake"""
        k = F.get('shake', 0); a, b = k * math.sin(t * 71 + 1), k * math.sin(t * 83 + 2); Rk = np.eye(4); Rk[:3, :3] += np.array([[0, 0, b], [0, 0, -a], [-b, a, 0]]); VP = s.Pj @ Rk @ s.V; D = [(p, m) for p in s.P for m in [F['M'](p)] if m is not None]; R = F.get('rocks', [])
        SF.use(); C.viewport = (0, 0, 2048, 2048); SF.clear(depth=1); C.enable(moderngl.DEPTH_TEST); C.disable(moderngl.BLEND); DEP['SVP'].write(s.SVP.T.astype('f4').tobytes())
        for p, m in D: DEP['M'].write(m.T.astype('f4').tobytes()); p.dv.render()
        for q, m in R: DEP['M'].write(m.T.astype('f4').tobytes()); s.rk[q % 6][1].render()
        if F.get('solid'): F['solid'](s, VP, True)   # (another tool's own solid things: their shadow, then themselves)
        G.FB.use(); C.viewport = (0, 0, WD, HT); C.clear(0, 0, 0, 0, depth=1); G.FB.depth_mask = False; SKY['hz'] = float(s.hz); skyv.render(moderngl.TRIANGLE_STRIP); G.FB.depth_mask = True
        U = MESH; U['VP'].write(VP.T.astype('f4').tobytes()); U['SVP'].write(s.SVP.T.astype('f4').tobytes()); U['eye'], U['sun'], U['c0'], U['c1'] = tuple(s.eye), tuple(SUN), tuple(G_), tuple(B_); L = F.get('lights', [])[:8]; U['nl'] = len(L); U['lp'] = [tuple(map(float, l[0])) for l in L] + [(0, 0, 0)] * (8 - len(L)); U['lc'] = [tuple(map(float, l[1])) for l in L] + [(0, 0, 0)] * (8 - len(L)); U['td'], U['tn'], U['tg'], U['sm'] = 0, 1, 2, 3; ST.use(3)
        U['M'].write(np.eye(4, dtype='f4').tobytes()); U['glows'], U['rough'], U['tile'] = 2, 0., 1.; s.gt.use(0); s.gn.use(1); s.gr[0].render(); U['tile'] = 1.
        for p, m in D:
            l = F['light'](p); U['M'].write(m.T.astype('f4').tobytes()); p.d.use(0); p.n.use(1); p.g.use(2); U['rough'] = p.rough; U['glows'] = 1; U['gain'], U['blue'] = float(l.get('gain', 0)) * (.72 if p.grp == 'plat' else 1), float(l.get('blue', 0)); U['mode'] = l.get('mode', 0); U['wr'], U['ww'], U['wa'] = (float(x) for x in l.get('wave', (0, 1, 0)))
            if l.get('mode') == 1: U['sec'], U['secb'] = [float(x) for x in l['sec']], [float(x) for x in l.get('secb', [0] * 24)]
            p.va.render()
        s.rt.use(0); FLAT.use(1); U['glows'] = 0
        for q, m in R: U['M'].write(m.T.astype('f4').tobytes()); s.rk[q % 6][0].render()
        if F.get('solid'): F['solid'](s, VP, False)
        C.enable(moderngl.BLEND); G.FB.depth_mask = False; du = F.get('dust'); 
        for p in (PT, SM): p['VP'].write(VP.T.astype('f4').tobytes()); p['eye'] = tuple(s.eye)
        SM['nl'], SM['lp'], SM['lc'] = U['nl'].value, U['lp'].value, U['lc'].value
        if du is not None and len(du.D): q = du.smoke(s.eye); C.blend_func = moderngl.ONE, moderngl.ONE_MINUS_SRC_ALPHA; SMT.use(0); va = C.vertex_array(SM, [(QUAD, '2f', 'q'), (C.buffer(q.tobytes()), '3f 3f 1f 1f 1f 1f/i', 'a', 'c', 's', 'al', 'fr', 'ro')]); va.render(moderngl.TRIANGLE_STRIP, instances=len(q)); va.release()
        C.blend_func = moderngl.ONE, moderngl.ONE; g = F.get('glo') or []
        if g: a = np.concatenate(g).astype('f4'); GLO['VP'].write(VP.T.astype('f4').tobytes()); GLO['eye'] = tuple(s.eye); va = C.vertex_array(GLO, [(C.buffer(a.tobytes()), '3f 3f 3f', 'p', 'n', 'c')]); va.render(); va.release()
        if F.get('ghostdraw'): F['ghostdraw'](s, VP)
        for m, M, off, li, col in F.get('fxm') or []:   # (the game's own effect models: a model, where, how far its threads have slid, its light, its colour)
            G.FX['VP'].write(VP.T.astype('f4').tobytes()); G.FX['eye'] = tuple(s.eye); G.FX['M'].write(M.T.astype('f4').tobytes())
            for h in m.sh: G.FX['off'] = (off, 0.); G.FX['col'] = (*col, 1.) if h['name'] != 'Heart' else (*(np.array(col) * .45 + .55), 1.); G.FX['scale'], G.FX['em'], G.FX['fall'], G.FX['opq'] = h['scale'] * li, 1., int('falloff' in h['o']), 0; h['tex'].use(0); h['va'].render()
        if F.get('parts') is not None:
            a = F['parts'].arr()
            if len(a): PT['VP'].write(VP.T.astype('f4').tobytes()); va = C.vertex_array(PT, [(QUAD, '2f', 'q'), (C.buffer(a.tobytes()), '3f 3f 3f 1f/i', 'a', 'v', 'c', 's')]); va.render(moderngl.TRIANGLE_STRIP, instances=len(a)); va.release()
        if du is not None and len(du.S): a = du.arr(); va = C.vertex_array(PT, [(QUAD, '2f', 'q'), (C.buffer(a.tobytes()), '3f 3f 3f 1f/i', 'a', 'v', 'c', 's')]); va.render(moderngl.TRIANGLE_STRIP, instances=len(a)); va.release()
        G.FB.depth_mask = True; C.copy_framebuffer(G.RS, G.FB); I = np.frombuffer(G.RS.read(components=3, dtype='f2'), 'f2').reshape(HT, WD, 3)[::-1].astype(np.float32); sm = cv2.resize(np.maximum(I - .5, 0), (WD // 4, HT // 4), interpolation=cv2.INTER_AREA); I = I + cv2.resize(cv2.GaussianBlur(sm, (0, 0), 2.4) * .20 + cv2.GaussianBlur(sm, (0, 0), 8) * .10, (WD, HT)); I = I * 1.75; I = I * (2.51 * I + .03) / (I * (2.43 * I + .59) + .14); return (np.clip(I, 0, 1) ** (1 / 2.0) * 255).astype(np.uint8)


# ---- the altar at rest: where each stone hangs, turning and bobbing as the game has them
IDLE = [6, 7, 8, 9, 10, 11, 5.]; A0 = [20., 75, 140, 200, 260, 320, 0]
def home(k, t): x, y, z = (0, 0, HZ) if k == 6 else (COLS[k][0], COLS[k][1], COLS[k][2] + 6 + Z0); return np.array([x, y, z + (3. * math.sin(t * .8) if k == 6 else 2.2 * math.sin(t * 1.1 + k * 1.7))])
def spun(k, t, extra=0.): return math.radians(A0[k] + IDLE[k] * t + extra)
def rx(a): c, s = math.cos(a), math.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def ry(a): c, s = math.cos(a), math.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rest(t, extra=lambda k: 0., off=lambda k: np.zeros(3), tilt=lambda k: np.eye(3)):
    m = {k: trs(home(k, t) + off(k), G.rotz(spun(k, t, extra(k))) @ tilt(k)) for k in range(7)}; return lambda p: np.eye(4) if p.grp in ('plat', 'pillar') else m[p.idx]
def about(p, R, d, s=1.): m = np.eye(4); m[:3, :3] = R * s; m[:3, 3] = p.c + d - (R * s) @ p.c; return m
def glow_pt(r, n): a = r.uniform(0, 6.283, n); q = np.where(r.random(n) < .6, r.uniform(108, 152, n), r.uniform(10, 68, n)); return np.c_[np.cos(a) * q, np.sin(a) * q, np.where(q > 90, 27., 34.)]
def ringdust(du, R, n, sp, up, size, al, col=(.27, .245, .22), z=6.): r = du.r; a = r.uniform(0, 6.283, n); d = np.c_[np.cos(a), np.sin(a)]; du.puffs(np.c_[d * R, r.uniform(0, z, n)], np.c_[d * (sp * r.uniform(.6, 1.2, n))[:, None], r.uniform(.2, 1, n) * up], r.uniform(1.0, 2.4, n), r.uniform(.6, 1.2, n) * size, np.array(col), al)
def ringspark(du, R, n, sp, up, col, z=8., life=(.5, 1.4), size=1.0, grav=-160): r = du.r; a = r.uniform(0, 6.283, n); d = np.c_[np.cos(a), np.sin(a)]; du.sparks(np.c_[d * R, np.full(n, z) + r.uniform(0, 8, n)], np.c_[d * (sp * r.uniform(.4, 1.2, n))[:, None], r.uniform(.1, 1, n) * up], r.uniform(*life, n), r.uniform(.5, 1.1, n) * size, np.array(col), grav, 1.1)
def burst(du, at, n, sp, col, life=(.4, 1.3), size=1.0, grav=-260, drag=1.6): r = du.r; d = r.normal(0, 1, (n, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True); du.sparks(np.array(at) + d * 8, d * (sp * r.uniform(.25, 1, n) ** 1.2)[:, None], r.uniform(*life, n), r.uniform(.5, 1.1, n) * size, np.array(col), grav, drag)
class Rocks:
    def __init__(s): s.o = []
    def throw(s, P, V, size, r): [s.o.append([np.array(p, float), np.array(v, float), r.normal(0, 1, 3), r.uniform(4, 11), z, 0., int(r.integers(6))]) for p, v, z in zip(P, V, size)]
    def step(s, dt):
        for q in s.o:
            q[5] += dt; q[1][2] -= 760 * dt; q[0] += q[1] * dt
            if q[0][2] < q[4] * .4: q[0][2] = q[4] * .4; q[1] *= [.45, .45, -.25]; q[3] *= .4
        s.o = [q for q in s.o if q[5] < 7]
    def list(s): return [(q[6], trs(q[0], rx(q[2][0] * min(q[5], 1.3) * q[3]) @ ry(q[2][1] * min(q[5], 1.3) * q[3]), q[4] * float(1 - ss(5.5, 7, q[5])))) for q in s.o]
GC, BC = G_ * 2.1 + .12, B_ * 1.9 + .16
def centre(col, k): return [((0, 0, 70), np.array(col) * k * .55), ((0, -190, 40), np.array(col) * k * .22)]


# ================================================================ cursed, at rest
def cA(t, S, du, dt):
    """Heartbeat"""
    T_ = 2.6; u = t % T_; b = bump(u - .30, .13) + .62 * bump(u - .68, .15) + bump(u - .30 - T_, .13); w = u - .30; fl = lambda k: bump(u - .30 - .52 - .03 * k, .15) + .5 * bump(u - .68 - .52 - .03 * k, .15)
    return dict(M=rest(t, off=lambda k: np.array([0, 0, -3.4 * (b if k == 6 else fl(k))])), light=lambda p: dict(gain=.30 + 1.05 * b, mode=1, sec=[1] * 24, wave=(max(0, w) * 330, 26, 1.5 * float(ss(0, .1, w) * (1 - ss(.45, .7, w))))) if p.grp == 'plat' else dict(gain=.34 + 1.7 * (b if p.grp == 'heart' else fl(p.idx))), lights=centre(G_, .5 + 1.3 * b), snd=[(.30, 'thump', .9), (.68, 'thump', .55)] if False else None, period=T_)
def cB(t, S, du, dt):
    """The curse runs round"""
    sp = 24 / 4.8; h = (t * sp) % 24; sec = []
    for i in range(24): d = (h - i) % 24; sec.append(.07 + 3.0 * math.exp(-d / 3.4) * float(ss(24, 23, d)) + (1.6 if d > 23.4 else 0))
    def fl(k): i = (PA[k] / 6.2832 * 24) % 24; d = ((h - i) % 24) / sp; return math.exp(-max(0, d - .10) / .55) * float(ss(0, .10, d))
    return dict(M=rest(t, off=lambda k: np.array([0, 0, 5.0 * fl(k)]) if k < 6 else np.zeros(3), extra=lambda k: 0), light=lambda p: (dict(gain=1., mode=1, sec=sec) if p.name == 'plate_large' else dict(gain=.55 + .25 * math.sin(t * 1.3))) if p.grp == 'plat' else dict(gain=.18 + 2.9 * fl(p.idx)) if p.grp == 'stone' else dict(gain=.75 + .30 * math.sin(t * 1.3)), lights=centre(G_, .7) + [((math.cos(h / 24 * 6.2832) * 130, math.sin(h / 24 * 6.2832) * 130, 44), G_ * 1.1)])
def cC(t, S, du, dt):
    """Restless"""
    n = lambda k, q: math.sin(t * (7.1 + k) + q) * math.sin(t * (2.3 + .37 * k) + 2 * q); r = np.random.default_rng(int(t * 60 / 60 * 1.0)); glo = []; hit = [0.] * 7; L = centre(G_, .7 + .25 * n(6, 0))
    for j in range(int(t / .75) + 1):
        t0 = j * .75 + .3 * ((j * 7919) % 13) / 13; q = t - t0
        if 0 <= q < .30: k = (j * 5 + j // 3) % 6; a, b = home(k, t) + [0, 0, -4], home(6, t) + [0, 0, 20 - 30 * (j % 2)]; f = 1 - q / .30; glo.append(bolt(a, b, j * 100 + int(q * 26), .09, 5, .95, G_ * 1.25 + .05, 3, f)); hit[k] = f; hit[6] = max(hit[6], f); L.append(((a + b) / 2, G_ * 2.2 * f))
        if 0 <= q < dt: k = (j * 5 + j // 3) % 6; burst(du, home(k, t), 26, 150, GC, (.25, .7), .8)
    return dict(M=rest(t, off=lambda k: np.array([n(k, 1), n(k, 2), n(k, 3)]) * (1.6 if k < 6 else 1.0) * (1 + 2.4 * hit[k]), tilt=lambda k: rx(.035 * n(k, 4) * (1 + 3 * hit[k])) @ ry(.035 * n(k, 5) * (1 + 3 * hit[k]))), light=lambda p: dict(gain=(.62 + .34 * n(p.lv, 1) + .18 * n(2, 3) + .5 * hit[6]) if p.grp == 'plat' else .62 + .3 * n(p.idx, 7) + 2.0 * hit[p.idx]), lights=L, glo=glo)


# ================================================================ freed, at rest
def fA(t, S, du, dt):
    """The stones circle the heart"""
    w = t * .30; br = .95 + .30 * math.sin(t * 1.25)
    def m(k):
        if k == 6: return trs(home(6, t), G.rotz(spun(6, t)))
        a = PA[0] + k * math.pi / 3 + w; return trs((math.cos(a) * 128, math.sin(a) * 128, HZ + 16 + 13 * math.sin(a * 2 + t * .5)), G.rotz(a + math.pi / 2 + .0))
    mm = {k: m(k) for k in range(7)}; return dict(M=lambda p: np.eye(4) if p.grp in ('plat', 'pillar') else mm[p.idx], light=lambda p: dict(gain=br, blue=1), lights=centre(B_, 1.1 * br))
def fB(t, S, du, dt):
    """Light rolls outward"""
    T_ = 3.6; u = t % T_; w = u * 118 - 20; fl = lambda k: bump(u - 1.95 - .05 * k, .42) + bump(u - 1.95 - .05 * k + T_, .42); h = bump(u - .10, .34) + bump(u - .10 - T_, .34)
    return dict(M=rest(t, off=lambda k: np.array([0, 0, 11. * fl(k)]) if k < 6 else np.array([0, 0, 5. * h])), light=lambda p: dict(gain=.42, blue=1, mode=1, sec=[1] * 24, wave=(w, 30, 1.45 * float(1 - ss(170, 215, w)))) if p.grp == 'plat' else dict(gain=.46 + 1.25 * (h if p.grp == 'heart' else fl(p.idx)), blue=1), lights=centre(B_, .65 + .9 * bump(u - .8, .6)))
def fC(t, S, du, dt):
    """Threads of light"""
    glo = []; br = .9 + .22 * math.sin(t * 1.2); H = home(6, t)
    for k in range(6):
        for a, b, sag, ph in ((home(k, t), home((k + 1) % 6, t), 20, k * .7), (home(k, t) + [0, 0, 0], H + [0, 0, 30], 14, k * 1.1 + 3)):
            s = np.linspace(.09, .91, 34); P = a + (b - a) * s[:, None]; P[:, 2] -= sag * 4 * s * (1 - s); P += np.c_[np.sin(s * 9 + t * 1.3 + ph), np.cos(s * 8 + t * 1.1 + ph), np.sin(s * 11 + t * .9 + ph)] * 1.8 * np.sin(np.pi * s)[:, None]; run = np.zeros_like(s)
            for q in (0, .5): c = ((t * .22 + q + ph * .13) % 1); run += np.exp(-((s - c) / .055) ** 2)
            f = np.sin(np.pi * np.clip((s - .09) / .82, 0, 1)) ** .5; c0 = (B_ * 1.0 + .10)[None] * ((.30 + 2.1 * run) * f)[:, None]; glo += [tube(P, .30 + .42 * run, c0 * 1.5 + run[:, None] * .5 * f[:, None], 6), tube(P, .95 + .6 * run, c0 * .30, 6)]
    return dict(M=rest(t), light=lambda p: dict(gain=br, blue=1), lights=centre(B_, 1.05 * br), glo=glo)


# ================================================================ the discovery
EDGE = [208., 200., 190., 180., 160., 82., 76.]
def crackpaths(seed, n, R0, R1):
    r = np.random.default_rng(seed); o = []
    for i in range(n):
        a = i / n * 6.283 + r.normal(0, .12); q = [(R0, a)]
        while q[-1][0] < R1 * r.uniform(.8, 1.0): q.append((q[-1][0] + r.uniform(14, 34), q[-1][1] + r.normal(0, .085)))
        o.append(np.array([(math.cos(b) * R, math.sin(b) * R, 2.2) for R, b in q]))
        if len(q) > 4:
            for _ in range(2): j = r.integers(1, len(q) - 2); R, b = q[j]; w = b + r.choice([-1, 1]) * r.uniform(.12, .3); o.append(np.array([(math.cos(b + (w - b) * f) * (R + 80 * f), math.sin(b + (w - b) * f) * (R + 80 * f), 2.2) for f in (0, .35, .7, 1)]))
    return o
CR = crackpaths(5, 13, 30, 430)
def cracks(reach, k, col=G_):
    o = []
    for P in CR:
        R = np.linalg.norm(P[:, :2], axis=1); m = R < reach
        if m.sum() < 2 or k <= 0: continue
        Q = P[m]; f = np.clip((reach - R[m]) / 90, 0, 1); w = np.clip(1.9 - R[m] / 300, .45, 1.9) * f * (.7 + .5 * np.abs(np.sin(R[m] * .31))); o += [tube(Q, w, col[None] * (1.7 * k * f)[:, None], 6), tube(Q, w * .4, np.ones((1, 3)) * (.7 * k * f)[:, None], 5)]
    return o
def lock(t, at, w=.45): q = t - at; return math.exp(-max(0, q) / w) * float(ss(-.02, .03, q))
def dA(t, S, du, dt, st={}):
    """It breaks out of the ground"""
    if t < dt: st.clear(); st['rk'] = Rocks(); st['s'] = {k: None for k in range(7)}
    rk, r = st['rk'], du.r; T1 = 1.75; up = float(1 - (1 - np.clip((t - T1) / .34, 0, 1)) ** 3); over = 10 * math.sin(np.clip((t - T1 - .30) / .28, 0, 1) * math.pi); z = -330 * (1 - up) + over; LK = [3.75 + .33 * i for i in range(6)] + [6.05]
    if t < T1 and r.random() < dt * 26 * t: a = r.uniform(0, 6.28); R = r.uniform(30, 260); du.puffs(np.array([[math.cos(a) * R, math.sin(a) * R, 3]]), np.array([[0, 0, 40.]]), 1.1, 20, (.27, .24, .21), .35)
    if t < T1: q = r.poisson(130 * dt * t); P = CR[r.integers(len(CR))]; P = P[r.integers(len(P), size=q)] if q else np.zeros((0, 3)); P = P[np.linalg.norm(P[:, :2], axis=1) < t * 300]; du.sparks(P, np.c_[r.normal(0, 12, (len(P), 2)), r.uniform(60, 190, len(P))], .8, .8, GC, -60)
    if T1 <= t < T1 + dt:
        n = 34; a = r.uniform(0, 6.28, n); R = r.uniform(150, 235, n); d = np.c_[np.cos(a), np.sin(a)]; rk.throw(np.c_[d * R[:, None], np.full(n, 8.)], np.c_[d * r.uniform(90, 330, (n, 1)), r.uniform(230, 520, n)], r.uniform(5, 17, n), r); ringdust(du, 215, 150, 430, 190, 78, .62); ringdust(du, 120, 60, 160, 420, 66, .50); ringspark(du, 200, 420, 420, 430, GC, life=(.5, 1.6))
    rk.step(dt)
    def m(k):
        q = t - T1 - .10; H_ = home(k, t); h = 235 + 26 * (k % 3) if k < 6 else 300; L = LK[k]; a = PA[k] if k < 6 else 0; hang = np.array([math.cos(a) * 120, math.sin(a) * 120, h]) if k < 6 else np.array([0, 0, 262.])
        if q < 0: return None
        f = 1 - math.exp(-q * 4.2); p = np.array([math.cos(a) * 60, math.sin(a) * 60, -40.]) * (1 - f) + hang * f; g = float(np.clip((t - L + .26) / .26, 0, 1)) ** 2.4; p = p * (1 - g) + H_ * g; w = (1 - g); return trs(p, G.rotz(spun(k, t, 700 * math.exp(-q * .9) * w)) @ rx(w * (q * 2.6 + k)) @ ry(w * 1.7 * math.sin(q * 1.7 + k)))
    for k in range(7):
        if LK[k] <= t < LK[k] + dt: p = home(k, t); burst(du, p - [0, 0, 20], 90 if k < 6 else 260, 260 if k < 6 else 430, GC); du.puffs(p + r.normal(0, 9, (9, 3)) - [0, 0, 30], r.normal(0, 40, (9, 3)), 1.1, 22, (.28, .26, .25), .32); (ringspark(du, 60, 300, 420, 60, GC), ringdust(du, 205, 60, 210, 40, 46, .32)) if k == 6 else None
    lk = max(lock(t, x, .22) for x in LK); mm = {k: m(k) for k in range(7)}; base = trs((0, 0, z)); g = float(ss(LK[6] - .05, LK[6] + .3, t)); sec = [.30 + 1.7 * max(lock(t, LK[k], .6) * bump(((i - PA[k] / 6.2832 * 24 + 12) % 24) - 12, 2.2) for k in range(6)) + .8 * float(ss(-.4, .1, t - min(LK[k] for k in range(6) if abs(((i - PA[k] / 6.2832 * 24 + 12) % 24) - 12) <= 2.01))) for i in range(24)] if t > T1 else [0] * 24
    return dict(M=lambda p: base if p.grp in ('plat', 'pillar') else mm[p.idx], light=lambda p: (dict(gain=1 + 1.2 * lock(t, LK[6], .9), mode=1, sec=sec) if p.name == 'plate_large' else dict(gain=.15 + .9 * g + 2 * lock(t, LK[6], .9))) if p.grp == 'plat' else dict(gain=.35 + .7 * float(t > LK[p.idx]) + 2.4 * lock(t, LK[p.idx])), lights=centre(G_, (.4 + 1.5 * t / T1) if t < T1 else .5 + .6 * g + 1.6 * lk + 3 * math.exp(-(t - T1) * 4)), glo=cracks(t * 300, 1.0 if t < T1 else math.exp(-(t - T1) * 1.1)), rocks=rk.list(), shake=.004 * min(t / T1, 1) * float(t < T1) + .020 * math.exp(-max(0, t - T1) * 4.5) * float(t >= T1) + .006 * lk)
def dB(t, S, du, dt, st={}):
    """It builds itself, stone by stone"""
    P = [p for p in S.P if p.grp in ('plat', 'pillar')]; r = du.r
    if t < dt:
        st.clear(); q = np.random.default_rng(3); lands = {}; n = {}
        for p in P:
            if p.grp == 'plat': i = n.get(p.lv, 0); n[p.lv] = i + 1; at = [1.35, 1.70, 2.05, 2.40, 3.0, 2.72, 3.25][p.lv] + (.028 * ((i * 5) % 12) if p.name.startswith('poly') else 0)
            else: at = 3.45 + .16 * p.idx + .30 * p.lv
            a = p.ang + q.normal(0, .35); R = q.uniform(275, 400); lands[id(p)] = (at, np.array([math.cos(a) * R, math.sin(a) * R, (p.c - p.lo)[2] * .4 + q.uniform(-2, 3)]), q.uniform(-1.4, 1.4, 3), a)
        st['L'] = lands; st['r'] = Rocks()
    L = st['L']; LK = [5.35 + .20 * i for i in range(6)] + [6.95]; mm = {}; hits = 0.
    for p in P:
        at, src, tw, a = L[id(p)]; T0_ = at - 1.05; f = float(np.clip((t - T0_) / 1.05, 0, 1)); g = f * f * (3 - 2 * f); g = g ** 1.25
        lift = 150 * math.sin(math.pi * min(1, f * 1.02)) ** .9 * (1 - .4 * f); th = (1 - g) * .9; d = src * (1 - g) + p.c * g; c, s_ = math.cos(th), math.sin(th); d = np.array([d[0] * c - d[1] * s_, d[0] * s_ + d[1] * c, d[2] + lift]) if f > 0 else np.array([src[0] * math.cos(.9) - src[1] * math.sin(.9), src[0] * math.sin(.9) + src[1] * math.cos(.9), src[2]]); k = (1 - g) * (.22 if p.grp == 'pillar' else .38); idle = float(ss(T0_ - .7, T0_, t)); d = d + np.array([0, 0, 5 * idle * (1 - g) * math.sin(t * 31 + a * 9) * .25]); R = G.rotz(tw[2] * k * 1.5) @ rx(tw[0] * k + k * math.sin(math.pi * f) * 1.2 * np.sign(tw[0])) @ ry(tw[1] * k * .7); mm[id(p)] = about(p, R, d - p.c)
        if at <= t < at + dt:
            big = p.grp == 'pillar' or p.lv in (4, 6); n = 26 if big else 9; q = r.normal(0, 1, (n, 3)) * [14, 14, 1]; e = p.c + [0, 0, p.lo[2] - p.c[2] + 2]; du.puffs(e + q[: n // 3], q[: n // 3] * [5, 5, 0] + [0, 0, 26], r.uniform(.6, 1.2, n // 3), 26 if big else 17, (.28, .255, .23), .30); burst(du, e, n * 2, 190, GC, (.2, .7), .75)
        hits += lock(t, at, .10) * (.6 if p.grp == 'pillar' or p.lv in (4, 6) else .12)
        if T0_ <= t < T0_ + dt and p.grp == 'pillar': e = mm[id(p)][:3, :3] @ p.c + mm[id(p)][:3, 3]; du.puffs(e + r.normal(0, 12, (6, 3)) * [1, 1, .1], r.normal(0, 22, (6, 3)), 1.2, 24, (.27, .24, .21), .3)
    def m(k):
        a = (PA[k] if k < 6 else -1.2) + .5; q = float(np.clip((t - LK[k] + 1.3) / 1.3, 0, 1)); g = (q * q * (3 - 2 * q)) ** 1.4; s = np.array([math.cos(a) * 330, math.sin(a) * 330, 9.]); H_ = home(k, t); d = s * (1 - g) + H_ * g + [0, 0, 120 * math.sin(math.pi * q) * (1 - q * .5)]; return trs(d, G.rotz(spun(k, t, 500 * (1 - g))) @ rx((1 - g) * 1.45))
    for k in range(7):
        if LK[k] <= t < LK[k] + dt: burst(du, home(k, t), 90 if k < 6 else 280, 230 if k < 6 else 430, GC); (ringspark(du, 60, 320, 430, 60, GC), ringdust(du, 205, 70, 230, 40, 46, .32)) if k == 6 else None
    ms = {k: m(k) for k in range(7)}; g = float(ss(LK[6] - .05, LK[6] + .4, t)); hits += .8 * lock(t, LK[6], .2); wk = .30 + .25 * math.sin(t * 3)
    return dict(M=lambda p: mm[id(p)] if p.grp in ('plat', 'pillar') else ms[p.idx], light=lambda p: (dict(gain=.25 * float(ss(0, 1, t)) + 1.6 * lock(t, L[id(p)][0], .5) + (.35 + .75 * g) * float(t > L[id(p)][0]) + 1.6 * lock(t, LK[6], .9))) if p.grp == 'plat' else dict(gain=wk + .6 * float(t > LK[p.idx]) + 2.2 * lock(t, LK[p.idx])) if p.grp != 'pillar' else dict(gain=0), lights=centre(G_, .35 + .7 * g + 1.0 * min(hits, 1.5)), shake=.006 * min(hits, 1.6))
def dC(t, S, du, dt, st={}):
    """Called down by lightning"""
    r = du.r; T1 = .55; TP = [3.55 + .30 * i for i in (0, 3, 1, 4, 2, 5)]; TH = 5.75; RI = 1.55; glo = []; L = []; hk = 0.
    if t < dt: st.clear(); st['rk'] = Rocks()
    rk = st['rk']; ev = [(T1, (0, 0, 0), 2.6)] + [(TP[k], (COLS[k][0], COLS[k][1], 8), 1.7) for k in range(6)] + [(TH, (0, 0, HZ), 3.0)]
    for i, (t0, at, w) in enumerate(ev):
        q = t - t0
        if 0 <= q < .34: f = (1 - q / .34) * (1.0 if int(q * 30) % 3 else .55); at = np.array(at, float); glo.append(bolt(at + [r.normal(0, 1) * 0 + 60 * math.sin(i * 2.1), 40 * math.cos(i * 1.7) + 60, 760], at, i * 50 + int(q * 22), .085, 6, w, G_ * 1.3 + .06, 6, f)); L.append((at + [0, 0, 70], G_ * 7 * f)); hk = max(hk, f)
        if 0 <= q < dt: burst(du, np.array(at, float) + [0, 0, 6], 240 if i in (0, 7) else 120, 430, GC, (.3, 1.2)); du.puffs(np.array(at, float) + r.normal(0, 14, (16, 3)) * [1, 1, .1], np.c_[r.normal(0, 90, (16, 2)), r.uniform(20, 160, 16)], r.uniform(.8, 1.8, 16), 40, (.27, .245, .22), .42); n = 9; rk.throw(np.array(at, float) + np.zeros((n, 3)), np.c_[r.normal(0, 130, (n, 2)), r.uniform(150, 380, n)], r.uniform(3, 8, n), r) if i < 7 else (ringspark(du, 60, 340, 440, 60, GC), ringdust(du, 205, 70, 230, 40, 46, .32))
    rk.step(dt); h = np.clip((t - T1 - .1) / 1.25, 0, 1)                    # (the rune ring burnt into the ground, run round by the light)
    if 0 < h and t < RI + 1.9:
        k = float(1 - ss(RI + .8, RI + 1.9, t))
        for R, w in ((160, 1.9), (128, 1.3)): a = np.linspace(0, 6.2832 * h, max(3, int(150 * h))) - 1.57; P = np.c_[np.cos(a) * R, np.sin(a) * R, np.full(len(a), 2.5)]; hd = np.exp(-(a[-1] - a) / .35); glo += [tube(P, w * (1 + .9 * hd), G_[None] * ((1.25 + 2.2 * hd) * k)[:, None], 6), tube(P, w * .35, np.ones((1, 3)) * ((.35 + 1.0 * hd) * k)[:, None], 5)]
        if h < 1: a = 6.2832 * h - 1.57; q = r.poisson(380 * dt); du.sparks(np.tile([math.cos(a) * 144, math.sin(a) * 144, 5], (q, 1)) + r.normal(0, 8, (q, 3)), np.c_[r.normal(0, 60, (q, 2)), r.uniform(50, 240, q)], .7, .8, GC, -200)
    up = float(ss(RI, RI + 1.7, t)); z = -52 * (1 - up); 
    if RI < t < RI + 1.6 and r.random() < dt * 60: ringdust(du, 212, 2, 60, 40, 30, .32)
    def pz(k): q = np.clip((t - TP[k] - .03) / .26, 0, 1); return -270 * (1 - (1 - (1 - q) ** 3)) + 8 * math.sin(math.pi * np.clip((t - TP[k] - .24) / .22, 0, 1))
    pzz = [pz(k) for k in range(6)]; ms = {}
    for k in range(7):
        tk = TP[k] if k < 6 else TH; q = t - tk; f = float(np.clip(q / .55, 0, 1)); ms[k] = None if q < .02 else trs(home(k, t) + [0, 0, (70 * (1 - f) ** 2 * math.sin(f * 3.14) if k < 6 else 0) + (min(0, pzz[k]) if k < 6 else 0)], G.rotz(spun(k, t, 620 * math.exp(-q * 2.4))), 1. if k < 6 else float(ss(0, .10, q)) * .999 + .001)
    g = float(ss(TH - .02, TH + .3, t)); sec = [.55 + 1.6 * max(lock(t, TP[k], .6) * bump(((i - PA[k] / 6.2832 * 24 + 12) % 24) - 12, 2.4) for k in range(6)) for i in range(24)]
    return dict(M=lambda p: trs((0, 0, z)) if p.grp == 'plat' else trs((0, 0, pzz[p.idx])) if p.grp == 'pillar' else ms[p.idx], light=lambda p: (dict(gain=up * (.9 + 1.2 * lock(t, TH, .9)), mode=1, sec=sec) if p.name == 'plate_large' else dict(gain=up * (.35 + .6 * g + 2 * lock(t, TH, .9)))) if p.grp == 'plat' else dict(gain=.95 + 2.6 * lock(t, TP[p.idx] if p.grp == 'stone' else TH, .6)) if p.grp != 'pillar' else dict(gain=0), lights=L + centre(G_, .25 + .8 * h * (1 - .4 * up) + .5 * g), glo=glo, rocks=rk.list(), shake=.012 * hk)


# ================================================================ the freeing (its sound's burst at 3.28 s)
BU = 3.28
def after(t): return .95 + .22 * math.sin((t - BU) * 1.3) + 1.5 * math.exp(-max(0, t - BU) / .8)
def whirl(k, t, peak): x = np.linspace(0, t, 60); w = ss(.3, 3.0, x) * (1 - ss(BU + .5, BU + 3.6, x)); return peak * float(np.trapezoid(w, x)) if t > 0 else 0.
def rA(t, S, du, dt, st={}):
    """The curse is torn out"""
    if t < dt: st.clear(); q = np.random.default_rng(4); st['sh'] = [(q.uniform(0, 6.28), q.uniform(10, 52), q.uniform(-60, 62), q.uniform(4, 12), q.uniform(0, 1), int(q.integers(6))) for _ in range(46)]
    r = du.r; H = home(6, t); ch = float(ss(0, 2.9, t)); glo = []; L = []; tr = 2.2 * ch * float(t < BU); jit = r.normal(0, 1, 3) * tr * .6; q = t - BU
    for k in range(6):                                                      # (the green drained out of each stone, down into the heart, thread by thread)
        a, b = home(k, t), H + [0, 0, 12 * (k % 3 - 1)]; u = np.linspace(0, 1, 30); f = float(ss(.2 + .12 * k, .9 + .12 * k, t) * (1 - ss(2.7, 3.2, t)))
        if f > .01: P = a + (b - a) * u[:, None]; P[:, 2] += 26 * np.sin(np.pi * u); P += np.c_[np.sin(u * 14 - t * 9 + k), np.cos(u * 13 - t * 8 + k), np.sin(u * 17 - t * 10)] * (3.2 * np.sin(np.pi * u))[:, None]; run = .5 + .5 * np.sin(u * 26 - t * 22 + k); c = G_[None] * ((.5 + 1.5 * run) * f * np.sin(np.pi * np.clip(u, .03, .97)) ** .4)[:, None]; glo += [tube(P, (.7 + .8 * run) * f, c, 6), tube(P, (.25 + .3 * run) * f, c * .4 + .25 * f * run[:, None], 5)]
    if .5 < t < BU: n = r.poisson(170 * ch * dt); a = r.uniform(0, 6.28, n); R = r.uniform(80, 170, n); p = np.c_[np.cos(a) * R, np.sin(a) * R, r.uniform(20, 60, n)]; du.sparks(p, (H - p) * 1.25 + np.c_[-p[:, 1], p[:, 0], np.zeros(n)] * .9, .75, .75, GC, 0, 0)
    if 1.6 < t < BU + .2 and int(t * 11) != int((t - dt) * 11): a = r.uniform(0, 6.28); burst(du, H + [math.cos(a) * 40, math.sin(a) * 10, r.uniform(-50, 50)], 22, 200, GC, (.2, .6), .8)
    rocks = []
    for a, R, z, sz, d, i in st['sh']:                                        # (the curse's crust breaks off it in black shards and is burnt away in the blue)
        tt = t - 1.5 - 1.2 * d
        if tt < 0: continue
        w = a + tt * (1.6 + 2 * d); rr = R + 34 * float(ss(0, .8, tt)) + (420 * (1 - math.exp(-max(0, q) * 2.6)) if q > 0 else 0); s = sz * float(ss(0, .15, tt)) * float(1 - ss(.2 + .5 * d, .9 + .5 * d, q)); 
        if s > .2: rocks.append((i, trs((math.cos(w) * rr, math.sin(w) * rr, H[2] + z + 10 * tt + (40 * d * max(0, q))), rx(tt * 5 * (d + .4)) @ ry(tt * 4 + a), s)))
    if 0 <= q < dt: burst(du, H, 560, 620, BC, (.5, 2.0), 1.0, -90, 1.5); burst(du, H, 200, 420, GC, (.2, .7), .9); ringspark(du, 110, 520, 480, 50, BC, life=(.7, 1.6), size=.9); ringdust(du, 205, 80, 260, 44, 46, .30)
    if q > 0: n = r.poisson((90 * math.exp(-q) + 5) * dt); p = glow_pt(r, n); du.sparks(p, np.c_[r.normal(0, 8, (n, 2)), r.uniform(18, 60, n)], 1.8, .7, BC, 8)
    wv = max(0, q) * 330; bl = lambda R: float(ss(R - 16, R + 16, wv)) if q > 0 else 0.
    return dict(M=rest(t, off=lambda k: jit if k == 6 else np.array([0, 0, -5 * ch * float(t < BU) + 9 * math.exp(-max(0, q) * 1.2) * float(q > 0) * math.sin(max(0, q) * 5)]), extra=lambda k: whirl(k, t, 330)), light=lambda p: dict(gain=(1 - .85 * ch) if q < 0 else after(t), mode=2, blue=0, wave=(wv if q > 0 else -90, 24, 1.8 * math.exp(-max(0, q) * 1.6) if q > 0 else 0)) if p.grp == 'plat' else dict(gain=(1 - .92 * float(ss(.4 + .12 * p.idx, 1.8 + .12 * p.idx, t))) if q < 0 else bl(200) * after(t) * 1.1, blue=bl(200)) if p.grp == 'stone' else dict(gain=1 + 2.6 * ch * (.8 + .2 * math.sin(t * 40)) if q < 0 else after(t) * 1.2, blue=float(ss(-.03, .10, q))), lights=centre(G_ if q < 0 else B_, (.6 + 2.2 * ch) if q < 0 else 1.0 + 4 * math.exp(-q * 2.2)), glo=glo, rocks=rocks, shake=.003 * ch * float(q < 0) + .014 * math.exp(-max(0, q) * 4) * float(q >= 0))
def rB(t, S, du, dt):
    """The heart strikes the altar"""
    r = du.r; q = t - BU; ri = float(ss(.4, 2.7, t)); fall = float(np.clip((t - 3.02) / .26, 0, 1)) ** 2.2; back = float(ss(.55, 2.6, q)); lowz = 34. + 76.
    hz = home(6, t)[2]; z = hz + (300 - hz) * ri; z = z * (1 - fall) + lowz * fall if q < 0 else lowz + (hz - lowz) * back; wv = max(0, q) * 300; sh = whirl(0, t, 250); cl = ri * (1 - float(ss(.2, 2.2, q)))
    if 0 <= q < dt: ringspark(du, 60, 760, 560, 130, BC, life=(.6, 1.8)); ringdust(du, 205, 150, 420, 120, 66, .50); burst(du, (0, 0, 40), 380, 520, BC, (.4, 1.5), 1.0, -300); 
    if t < 3.0: n = r.poisson(120 * ri * dt); p = glow_pt(r, n); du.sparks(p, np.c_[r.normal(0, 10, (n, 2)), r.uniform(60, 190, n)], 1.2, .7, GC, 40)
    if q > .1: n = r.poisson((70 * math.exp(-q) + 4) * dt); p = glow_pt(r, n); du.sparks(p, np.c_[r.normal(0, 8, (n, 2)), r.uniform(18, 60, n)], 1.8, .7, BC, 8)
    def M(p):
        if p.grp == 'heart': return trs((0, 0, z), G.rotz(spun(6, t, sh * .6)))
        if p.grp == 'stone':
            k = p.idx; H = home(k, t); a = PA[k] + 12.56637 * sh / whirl(0, 8.6, 250); R = 194 - 96 * cl; o = np.array([math.cos(a) * R, math.sin(a) * R, H[2] + (250 - H[2]) * cl * .8]); return trs(o, G.rotz(spun(k, t, sh * 1.4)))
        R = EDGE[p.lv] if p.grp == 'plat' else 200.; d = q - R / 300.; hop = (30 if p.grp == 'plat' and p.name.startswith('poly') else 9) * math.sin(math.pi * np.clip(d / .34, 0, 1)) if d > 0 else 0
        return np.eye(4) if hop == 0 else about(p, rx(.10 * hop / 30 * math.sin(p.ang)) @ ry(-.10 * hop / 30 * math.cos(p.ang)), np.array([0, 0, hop]))
    bl = lambda R: float(ss(R - 16, R + 16, wv)) if q > 0 else 0.
    return dict(M=M, light=lambda p: dict(gain=.7 + .5 * ri if q < 0 else after(t), mode=2, wave=(wv if q > 0 else -90, 24, 2.2 * math.exp(-max(0, q) * 1.5) if q > 0 else 0)) if p.grp == 'plat' else dict(gain=(.8 + 1.0 * ri) if q < 0 else after(t) * 1.15, blue=float(ss(-.03, .08, q)) if p.grp == 'heart' else bl(190)), lights=[((0, 0, z), (G_ if q < 0 else B_) * (1 + 1.4 * ri if q < 0 else 1.2 + 5 * math.exp(-q * 2.4)))] + centre(G_ if q < 0 else B_, .6), shake=.002 * ri * float(q < 0) + .022 * math.exp(-max(0, q) * 4.2) * float(q >= 0))
def rC_beams(t, T, H, L, du, dt):   # (tools/altarseq.py: rC's beams alone)
    glo = []; r = du.r
    for k in range(6):
        TK = .55 + .36 * k; a, b = home(k, T), H + [0, 0, 14 * (k % 3 - 1)]; f = float(ss(TK, TK + .16, t) * (1 - ss(BU + .02, BU + .35, t)))
        if f > .01: u = np.linspace(0, float(ss(TK, TK + .16, t)), 26); P = a + (b - a) * u[:, None]; run = .6 + .4 * np.sin(u * 40 - t * 46 + k); tw = lambda s: np.c_[np.cos(u * 26 - t * 24 + s), np.sin(u * 26 - t * 24 + s), np.cos(u * 26 - t * 24 + s + 1.6)] * 2.3; glo += [tube(P, 1.5 * run, B_[None] * 1.5 * f + .06, 7), tube(P, .55, np.array([[1.3, 1.5, 1.9]]) * f, 6), tube(P + tw(0), .40, B_[None] * 1.5 * f + .2 * f, 5), tube(P + tw(3.14), .40, B_[None] * 1.5 * f + .2 * f, 5)]; L.append(((a + b) / 2, B_ * 1.0 * f))
        if TK + .12 <= t < TK + .12 + dt: burst(du, b, 70, 300, BC, (.2, .7)); burst(du, b, 40, 260, GC, (.2, .6))
        if f > .5 and r.random() < dt * 30: burst(du, b, 5, 210, BC, (.2, .5), .8)
    return glo
def rC(t, S, du, dt):
    """The stones break the curse"""
    r = du.r; q = t - BU; H = home(6, t); glo = []; L = []; TS = [.55 + .36 * k for k in range(6)]; hs = 0.
    for k in range(6):                                                      # (each stone turns blue in its turn and drives its light into the heart)
        a, b = home(k, t), H + [0, 0, 14 * (k % 3 - 1)]; f = float(ss(TS[k], TS[k] + .16, t) * (1 - ss(BU + .02, BU + .3, t))); hs = max(hs, lock(t, TS[k] + .12, .25))
        if f > .01: u = np.linspace(0, float(ss(TS[k], TS[k] + .16, t)), 26); P = a + (b - a) * u[:, None]; run = .6 + .4 * np.sin(u * 40 - t * 46 + k); wob = np.c_[np.sin(u * 20 - t * 30 + k), np.cos(u * 21 - t * 28), np.sin(u * 23 - t * 31)] * 1.5; tw = lambda s: np.c_[np.cos(u * 26 - t * 24 + s), np.sin(u * 26 - t * 24 + s), np.cos(u * 26 - t * 24 + s + 1.6)] * 2.3; glo += [tube(P, 1.5 * run, B_[None] * 1.5 * f + .06, 7), tube(P, .55, np.array([[1.3, 1.5, 1.9]]) * f, 6), tube(P + tw(0), .40, B_[None] * 1.5 * f + .2 * f, 5), tube(P + tw(3.14), .40, B_[None] * 1.5 * f + .2 * f, 5)]; L.append(((a + b) / 2, B_ * 1.0 * f))
        if TS[k] + .12 <= t < TS[k] + .12 + dt: burst(du, b, 70, 300, BC, (.2, .7)); burst(du, b, 40, 260, GC, (.2, .6))
        if f > .5 and r.random() < dt * 30: burst(du, b, 5, 210, BC, (.2, .5), .8)
    if 0 <= q < dt: burst(du, H, 620, 640, BC, (.6, 2.4), 1.0, -60, 1.5); ringspark(du, 100, 460, 470, 60, BC, life=(.7, 1.6), size=.9); ringdust(du, 205, 80, 260, 44, 46, .30)
    if 0 <= q < .62: f = 1 - q / .62; glo.append(bolt(H + [0, 0, 60], (30, 120, 900), 900 + int(q * 24), .06, 6, 3.4, B_ * 1.2 + .1, 6, f)); L.append((H + [0, 0, 120], B_ * 6 * f))
    if q > .5: n = r.poisson(75 * dt * math.exp(-max(0, q - 2.0) * .8)); a = r.uniform(0, 6.28, n); R = 330 * np.sqrt(r.random(n)); du.sparks(np.c_[np.cos(a) * R, np.sin(a) * R, np.full(n, 330.)], np.c_[r.normal(0, 10, (n, 2)), r.uniform(-90, -50, n)], 3.6, .7, BC, -4, .1)
    wv = max(0, q) * 330; bl = lambda R: float(ss(R - 16, R + 16, wv)) if q > 0 else 0.; st = lambda k: float(ss(TS[k] - .25, TS[k], t)); tot = sum(st(k) for k in range(6)) / 6
    return dict(M=rest(t, off=lambda k: r.normal(0, 1, 3) * 1.6 * hs if k == 6 and q < 0 else np.array([0, 0, 7 * lock(t, TS[k], .5)]) if k < 6 else np.zeros(3), extra=lambda k: whirl(k, t, 300)), light=lambda p: dict(gain=.95 - .5 * tot if q < 0 else after(t), mode=2, wave=(wv if q > 0 else -90, 24, 2.0 * math.exp(-max(0, q) * 1.6) if q > 0 else 0)) if p.grp == 'plat' else dict(gain=.7 + 1.0 * st(p.idx) + 1.6 * lock(t, TS[p.idx], .3) if q < 0 else after(t), blue=st(p.idx)) if p.grp == 'stone' else dict(gain=.9 + 1.6 * hs + .8 * tot if q < 0 else after(t) * 1.25, blue=float(ss(-.03, .08, q))), lights=L + centre(G_ if q < 0 else B_, .7 * (1 - .4 * tot) if q < 0 else 1.0 + 4 * math.exp(-q * 2.2)), glo=glo, shake=.004 * hs * float(q < 0) + .015 * math.exp(-max(0, q) * 4) * float(q >= 0))


# ---- the sound: the altar's own loops and stings, and stone on stone
def load(n, d=None):
    k = str(n)
    if k not in load.c: f = next(iter((ROOT / 'build/altarsfx').glob(n + '.wav')), None) or next(iter((ROOT / 'assets/sound/v2').glob(f'*/{n}.wav'))); load.c[k] = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', str(f), '-ac', '1', '-ar', '44100', '-f', 's16le', '-'], capture_output=True, check=True).stdout, '<i2') / 32768.
    return load.c[k]
load.c = {}
def thump(f0=62, dur=.45, seed=1):
    t = np.arange(int(dur * 44100)) / 44100; a = np.sin(2 * np.pi * (f0 * t + 22 * (1 - np.exp(-t * 22)))) * np.exp(-t * 9) * np.minimum(1, t * 300); n = np.random.default_rng(seed).normal(0, 1, len(t)); n = np.convolve(n, np.ones(60) / 60, 'same') * np.exp(-t * 26); return a * .9 + n * 1.2
def stonehit(seed, big=1.):
    t = np.arange(int(.7 * 44100)) / 44100; r = np.random.default_rng(seed); n = r.normal(0, 1, len(t)); lo = np.convolve(n, np.ones(int(28 / big ** .3)) / 28, 'same'); a = lo * np.exp(-t * 17) * 2.4 + thump(70 / big ** .4, .7, seed) * .9 * big; g = sum(np.sin(2 * np.pi * f * t) * np.exp(-t * 34) for f in r.uniform(300, 1100, 4)) * .10; return (a + g) * np.minimum(1, t * 900)
def rumble(dur, seed=2): n = np.random.default_rng(seed).normal(0, 1, int(dur * 44100)); f = np.fft.rfft(n); q = np.fft.rfftfreq(len(n), 1 / 44100); f *= (q > 24) * np.exp(-(q / 110) ** 1.2); a = np.fft.irfft(f, len(n)); return a / np.abs(a).max()
def audio(kind, i, dur):
    T_ = np.zeros(int(dur * 44100) + 1)
    def put(a, at, v=1., fi=0., fo=0.):
        a = np.array(a, float) * v; k = int(at * 44100); a = a[:max(0, len(T_) - k)]
        if fi: q = min(len(a), int(fi * 44100)); a[:q] *= np.linspace(0, 1, q)
        if fo: q = min(len(a), int(fo * 44100)); a[len(a) - q:] *= np.linspace(1, 0, q)
        T_[k:k + len(a)] += a
    if kind == 'cursed':
        put(load('cursed_a'), 0, .75, .5, .6)
        if i == 0: [put(thump(52, .5, 3), k * 2.6 + .24, .55) or put(thump(47, .5, 4), k * 2.6 + .62, .36) for k in range(int(dur / 2.6) + 1)]
        if i == 1: [put(np.convolve(load('stone_charge_1')[:22000], np.ones(3) / 3, 'same'), k * .8 + .05, .16, .02, .3) for k in range(int(dur / .8))]
        if i == 2: [put(load(f'shock_impact_{1 + j % 3}')[:26000], j * .75 + .3 * ((j * 7919) % 13) / 13, .20, 0, .3) for j in range(int(dur / .75))]
    if kind == 'freed': put(load('freed_a'), 0, .85, .5, .6)
    if kind == 'discover':
        ev = []
        if i == 0: put(rumble(2.0), 0, .55, 1.3, .2); put(load('rise_a'), 0, .45, .3); ev = [(1.75, 2.6)] + [(3.75 + .33 * k, 1.1) for k in range(6)] + [(6.05, 2.2)]
        if i == 1: put(rumble(6.8), 0, .22, 1., .8); ev = [(x, y) for x, y in ((1.35, .5), (1.5, .4), (1.70, .5), (1.9, .4), (2.05, .5), (2.25, .4), (2.4, .5), (2.72, .5), (3.0, 1.3), (3.25, 1.2))] + [(3.45 + .16 * k + .30 * l, .9) for k in range(6) for l in range(3)] + [(5.35 + .2 * k, .9) for k in range(6)] + [(6.95, 2.2)]
        if i == 2: ev = [(3.60 + .30 * k, 1.2) for k in range(6)]; put(rumble(1.9), 1.5, .5, .3, .6); [put(load('night_thunder_1')[:int(2.4 * 44100)], x - .02, v, 0, 1.2) for x, v in ((.55, .75), (5.75, .8))]; [put(load(f'shock_impact_{1 + k % 3}'), 3.55 + .3 * k, .5) for k in range(6)]
        [put(stonehit(int(a * 100), b), a, .20 + .16 * b) for a, b in ev]; put(load('discover_a')[int(5.2 * 44100):] if False else load('cursed_a'), dur - 2.6, .55, 1.2, .5)
    if kind == 'freeing':
        put(load('cursed_a'), 0, .5, .2, 0) if False else None; put(load('freeing_a'), 0, .95); put(load('freed_a'), BU + 1.8, .55, 1.5, .5)
        if i == 0: [put(load(f'arcane_impact_{1 + k % 3}'), 1.7 + .33 * k, .18) for k in range(5)]
        if i == 1: put(stonehit(9, 3.0), BU, .8); [put(stonehit(20 + k, .6), BU + .27 + .10 * k, .30) for k in range(5)]
        if i == 2: [put(load(f'arcane_impact_{1 + k % 3}'), .55 + .36 * k, .42) for k in range(6)]; put(load('night_thunder_1')[:int(2.0 * 44100)], BU - .02, .55, 0, 1.)
    return T_


KINDS = dict(cursed=([(cA, 'Heartbeat'), (cB, 'The curse runs round'), (cC, 'Restless')], 7.8, 'CURSED, AT REST'), freed=([(fA, 'The stones circle the heart'), (fB, 'Light rolls outward'), (fC, 'Threads of light')], 7.4, 'FREED, AT REST'),
             discover=([(dA, 'It breaks out of the ground'), (dB, 'It builds itself, stone by stone'), (dC, 'Called down by lightning')], 9.0, 'DISCOVERY'), freeing=([(rA, 'The curse is torn out'), (rB, 'The heart strikes the altar'), (rC, 'The stones break the curse')], 8.6, 'FREEING'))
def run(kind):
    fs, dur, head = KINDS[kind]; S = Stage(); st = [x for x in os.environ.get('STILL', '').split(',') if x]; out = W / f'{kind}_mute.mp4'; pp = None if st else subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{WD}x{HT}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '17', '-pix_fmt', 'yuv420p', str(out)], stdin=subprocess.PIPE); au = []; dt = 1 / FPS
    for i, (f, name) in enumerate(fs):
        L = 'ABC'[i]; want = [float(x[1:]) for x in st if x[0] == L]
        if st and not want: continue
        du = Dust(i + 1); n = int(dur * FPS)
        for k in range(n):
            t = k * dt; F = f(t, S, du, dt); du.step(dt); F['dust'] = du
            if st and not any(abs(x - t) < dt / 2 for x in want): continue
            a = -.56 + .32 * t / dur; wide = kind == 'discover'; R = 700 if wide else 610; S.cam((math.sin(a + .40) * R, -math.cos(a + .40) * R, 235 if not wide else 250), (0, 0, 128 if not wide else 122), 44); I = S.draw(F, t); fd = min(1, t / .25, (dur - t) / .25); I = (I * fd).astype(np.uint8) if fd < 1 else I; I = np.ascontiguousarray(I)
            cv2.putText(I, L, (30, 62), cv2.FONT_HERSHEY_DUPLEX, 1.7, (236, 240, 248), 2, cv2.LINE_AA); cv2.putText(I, name, (84, 44), cv2.FONT_HERSHEY_DUPLEX, .72, (228, 232, 242), 1, cv2.LINE_AA); cv2.putText(I, head, (84, 66), cv2.FONT_HERSHEY_SIMPLEX, .46, (160, 168, 186), 1, cv2.LINE_AA)
            if st: Image.fromarray(I).save(f'/tmp/ao_{kind}_{L}{t:.2f}.jpg', quality=92)
            else: pp.stdin.write(I.tobytes())
        au.append(audio(kind, i, dur)[:int(n / FPS * 44100)]) if not st else None
    if st: return
    pp.stdin.close(); pp.wait(); a = np.concatenate(au); a = np.tanh(a * 1.05) * .92
    import wave
    with wave.open(str(W / f'{kind}.wav'), 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(44100); w.writeframes((a * 32767).astype('<i2').tobytes())
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(out), '-i', str(W / f'{kind}.wav'), '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', str(W / f'{kind}.mp4')], check=True); out.unlink(); print(kind, 'done')
if __name__ == '__main__':
    for k in (list(KINDS) if sys.argv[1] == 'all' else sys.argv[1:]): run(k)
