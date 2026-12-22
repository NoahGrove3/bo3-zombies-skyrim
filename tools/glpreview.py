"""Effect previews drawn the way the game draws them (Dec 21): the very shapes the NIFs were written from (tools/fxwrite jobs: additive, falloff, solid black, scroll,
pulse, vertex colours, nodes), the particle systems with psysgraft's own in-game calibration, and src/Gun.cpp's own flight, growth and fade - on the CPU's OpenGL.

    python3 tools/glpreview.py serpent | rift | burst        build/blendlook/<name>_reel.mp4      (STILL=t1,t2,.. for frames only)
"""
import json, os, pathlib, subprocess, sys
import numpy as np, cv2, moderngl
from PIL import Image
ROOT = pathlib.Path(__file__).resolve().parent.parent; W = ROOT / 'build/voidlook'; OUT = ROOT / 'build/blendlook'
WD, HT, FPS = 1280, 720, 60
C = moderngl.create_standalone_context(backend='egl'); C.enable(moderngl.DEPTH_TEST)
VS = '''#version 330
uniform mat4 M, VP; uniform vec2 off; in vec3 p; in vec2 uv; in vec4 c; in vec3 n; out vec2 t; out vec4 k; out vec3 w, m;
void main(){ vec4 q = M*vec4(p,1); w=q.xyz; m=mat3(M)*n; t=uv+off; k=c; gl_Position=VP*q; }'''
FX = C.program(vertex_shader=VS, fragment_shader='''#version 330
uniform sampler2D tex; uniform vec4 col; uniform float scale, em; uniform int fall, opq; uniform vec3 eye; in vec2 t; in vec4 k; in vec3 w, m; out vec4 o;
void main(){ vec4 s=texture(tex,t); vec3 r=s.rgb*col.rgb*k.rgb*scale*em; float a=k.a*col.a; if(fall==1){ float f=abs(dot(normalize(m),normalize(eye-w))); a*=pow(1.0-f,1.0);} o = opq==1 ? vec4(r,1) : vec4(r*a,0); }''')
LIT = C.program(vertex_shader=VS, fragment_shader='''#version 330
uniform sampler2D tex; uniform vec3 eye, tint; uniform int nl; uniform vec3 lp[8], lc[8]; uniform float amb, rough; in vec2 t; in vec4 k; in vec3 w, m; out vec4 o;
void main(){ vec3 n=normalize(m), v=normalize(eye-w); if(dot(n,v)<0) n=-n; vec3 d=texture(tex,t).rgb*tint*k.rgb; vec3 L=normalize(vec3(-.45,-.5,.75)); vec3 r=d*(amb*(.55+.45*n.z)*vec3(.55,.68,1.0)+max(dot(n,L),0.)*.62*vec3(.62,.74,1.0));
 r+=pow(max(dot(n,normalize(L+v)),0.),40.)*rough*vec3(.6,.7,.9);
 for(int i=0;i<nl;i++){ vec3 q=lp[i]-w; float g=length(q); r+=(d+.02)*lc[i]*max(dot(n,q/g)*.7+.3,0.)/(1.+g*g/9000.); } float fog=1.-exp(-length(eye-w)/3600.); o=vec4(mix(r,vec3(.026,.038,.064),fog),0); }''')
PT = C.program(vertex_shader='''#version 330
uniform mat4 VP; uniform vec3 eye; in vec2 q; in vec3 a, v; in vec3 c; in float s; out vec2 t; out vec3 k;
void main(){ vec3 d=normalize(a-eye); vec3 st=v*0.012; float l=length(st); vec3 y = l>1e-4 ? st/l : vec3(0,0,1); vec3 x=cross(y,d); float X=length(x); x = X>1e-3 ? x/X : vec3(1,0,0); y=cross(d,x); t=q; k=c; gl_Position=VP*vec4(a+x*q.x*s+y*q.y*(s+l*.5),1); }''',
fragment_shader='''#version 330
in vec2 t; in vec3 k; out vec4 o; void main(){ float r=dot(t,t); if(r>1) discard; float f=pow(1-r,2.2); o=vec4(k*(f*.8+pow(1-r,9.)*.9),0); }''')
SKY = C.program(vertex_shader='#version 330\nin vec2 q; out vec2 t; void main(){ t=q; gl_Position=vec4(q,.99999,1); }', fragment_shader='''#version 330
uniform float hz; in vec2 t; out vec4 o; void main(){ float y=t.y-hz; o=vec4(mix(vec3(.026,.038,.064),vec3(.006,.010,.022),clamp(y*1.1,0.,1.)),0); }''')
QUAD = C.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], 'f4').tobytes()); skyv = C.vertex_array(SKY, [(QUAD, '2f', 'q')])
FB = C.framebuffer([C.texture((WD, HT), 4, dtype='f2', samples=4)], C.depth_renderbuffer((WD, HT), samples=4)); RS = C.framebuffer([C.texture((WD, HT), 4, dtype='f2')])
_t = {}
def tex(path, linear=False):
    k = str(path)
    if k not in _t:
        a = np.array(Image.open(path).convert('RGB')) if path else np.full((4, 4, 3), 200, np.uint8); a = np.ascontiguousarray(a); _t[k] = t = C.texture(a.shape[1::-1], 3, a.tobytes()); t.build_mipmaps(); t.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR); t.anisotropy = 8
    return _t[k]


class Model:
    """a job file as the game would hold it"""
    def __init__(s, name):
        s.sh, s.nodes = [], {}; cur = None
        for ln in open(W / f'{name}.job'):
            q = ln.split()
            if not q: continue
            if q[0] == 'node': s.nodes[q[1]] = np.array([float(x) for x in q[3:6]])
            elif q[0] == 'shape': cur = dict(name=q[1], v=[], t=[], n=[], o=dict(x.split('=', 1) for x in q[2:])); s.sh.append(cur)
            elif q[0] == 'v': cur['v'].append([float(x) for x in q[1:]])
            elif q[0] == 'n': cur['n'].append([float(x) for x in q[1:]])
            elif q[0] == 't': cur['t'].append([int(x) for x in q[1:]])
        for h in s.sh:
            v = np.array(h['v'], 'f4'); n = np.array(h['n'] or np.zeros((len(v), 3)), 'f4'); a = np.c_[v[:, :9], n].astype('f4'); h['va'] = C.vertex_array(FX, [(C.buffer(a.tobytes()), '3f 2f 4f 3f', 'p', 'uv', 'c', 'n')], C.buffer(np.array(h['t'], 'i4').tobytes()))
            h['col'] = tuple(float(x) for x in h['o']['color'].split(',')); h['scale'] = float(h['o'].get('scale', 1)); h['tex'] = tex(ROOT / 'build/voidlook' / (h['o']['tex'].split('\\')[-1][:-4] + '.png')); h['vs'], h['us'] = float(h['o'].get('vscroll', 0)), float(h['o'].get('uscroll', 0)); h['pulse'] = [float(x) for x in h['o']['pulse'].split(',')] if 'pulse' in h['o'] else None
        s.ps = json.loads((W / f'{name}_psys.json').read_text()) if (W / f'{name}_psys.json').exists() else []
    def draw(s, R, M, t, light, opq, nodes=None):
        for h in s.sh:
            if (h['o'].get('blend') == 'opaque') != opq: continue
            m = M; par = h['o'].get('parent')
            if par: m = M @ (nodes[par] if nodes and par in nodes else trs(s.nodes[par]))
            FX['M'].write(m.T.astype('f4').tobytes()); FX['off'] = ((t / h['us']) % 1 if abs(h['us']) > .01 else 0, (-t / h['vs']) % 1 if abs(h['vs']) > .01 else 0); FX['col'] = h['col']; FX['scale'] = h['scale'] * (1 if opq else light)
            FX['em'] = h['pulse'][1] + (h['pulse'][2] - h['pulse'][1]) * .5 * (1 - np.cos(6.2832 * t / h['pulse'][0])) if h['pulse'] else 1.0; FX['fall'] = int('falloff' in h['o']); FX['opq'] = int(opq); h['tex'].use(0); h['va'].render()


def trs(p, R=None, s=1.0):
    m = np.eye(4); m[:3, :3] = (np.eye(3) if R is None else R) * s; m[:3, 3] = p; return m
def facing(d):
    y = d / np.linalg.norm(d); x = np.cross(y, [0, 0, 1.]); x /= np.linalg.norm(x) + 1e-9; return np.c_[x, y, np.cross(x, y)]
def rotz(a): c, s = np.cos(a), np.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.]])


class Parts:
    """the particle systems, as psysgraft lays them in the game: born in a box along the points' own spread, in the model's space"""
    def __init__(s, seed=1): s.r = np.random.default_rng(seed); s.b = []
    def emit(s, ps, M, age, dt, attach=None):
        for q in ps:
            fine = q['size'][0] < 6; k = q['kit'] == 'mote'
            if q.get('once') and age >= q['once']: continue
            n = s.r.poisson(q['rate'] * (4 if k else 1) * min(dt, (q.get('once') or 9) - age + 1e-6)); P = np.array(q['P']); c = P.mean(0); u, sv, vt = np.linalg.svd(P - c, full_matrices=False); h = np.abs((P - c) @ vt.T).max(0)
            for _ in range(n):
                p = c + (s.r.uniform(-1, 1, 3) * h) @ vt; ax = q.get('axis'); v = s.r.normal(0, 1, 3); v /= np.linalg.norm(v)
                if ax: v = np.array(ax) + v * (q['decl'] or (.3, 0))[0]; v /= np.linalg.norm(v)
                sp = q['speed'][0] + s.r.uniform(-1, 1) * q['speed'][1]; life = q['life'][0] + s.r.uniform(-1, 1) * q['life'][1]; sz = max(.02, q['size'][0] + s.r.uniform(-1, 1) * q['size'][1]) * (3.75 if k else 1) * .62
                s.b.append([p, v * sp, 0., life, sz, np.array(q['tint']) * q['hot'] * 1.3 * q['alpha'], q, attach if attach is not None else trs(M[:3, 3], M[:3, :3])])
    def step(s, dt):
        for b in s.b:
            b[2] += dt; q = b[6]
            if q['name'] == 'PSYS_in': d = np.array([0, 0, 108.]) - b[0]; L = np.linalg.norm(d); b[1] = b[1] + d / (L + 1e-3) * q['grav'] * dt; b[2] = 9 if L < 9 else b[2]
            else: b[1] = b[1] + np.array([0, 0, q['grav']]) * dt
            b[0] = b[0] + b[1] * dt
        s.b = [b for b in s.b if b[2] < b[3]]
    def arr(s):
        o = []
        for p, v, a, life, sz, c, q, M in s.b:
            f = a / life; fi, fo = q['fade']; al = min(1, f / max(fi, .01)) * min(1, (1 - f) / max(fo, .01)); s0, s1 = q['scale']; m = M() if callable(M) else M; o.append([*(m[:3, :3] @ p + m[:3, 3]), *(m[:3, :3] @ v), *(c * al), sz * (s0 + (s1 - s0) * f)])
        return np.array(o, 'f4').reshape(-1, 10)


class Scene:
    def __init__(s, eye, at, fov=50, hz=.12):
        s.eye = np.array(eye, float); f = np.array(at, float) - s.eye; R = facing(f); V = np.eye(4); V[0, :3], V[1, :3], V[2, :3] = R[:, 0], R[:, 2], -R[:, 1]; V[:3, 3] = -V[:3, :3] @ s.eye; F = 1 / np.tan(np.radians(fov) / 2); n, r = 4., 9000.
        P = np.array([[F * HT / WD, 0, 0, 0], [0, F, 0, 0], [0, 0, (r + n) / (n - r), 2 * r * n / (n - r)], [0, 0, -1, 0]]); s.VP = P @ V; q = s.VP @ np.array([*(s.eye + [f[0] * 50, f[1] * 50, 0]), 1]); s.hz = q[1] / q[3]
        g = 90; rr = np.random.default_rng(3); X, Y = np.meshgrid(np.linspace(-3000, 3000, g), np.linspace(-1500, 4500, g)); Z = cv2.GaussianBlur(rr.normal(0, 60, (g, g)), (0, 0), 5) * .8; Z *= np.clip((np.hypot(X, Y - 500) - 700) / 900, 0, 1); gy, gx = np.gradient(Z, 6000 / g); N = np.dstack([-gx, -gy, np.ones_like(Z)]); a = np.concatenate([X[..., None], Y[..., None], Z[..., None], X[..., None] / 520, Y[..., None] / 520, np.ones((g, g, 4)), N], -1).reshape(-1, 12).astype('f4')
        i = np.arange(g * g).reshape(g, g); I = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[:-1, :-1], i[1:, 1:], i[1:, :-1]], -1).reshape(-1).astype('i4'); s.ground = C.vertex_array(LIT, [(C.buffer(a.tobytes()), '3f 2f 4f 3f', 'p', 'uv', 'c', 'n')], C.buffer(I.tobytes()))
        n_ = 1024; f_ = np.fft.fft2(rr.random((n_, n_))); q_ = np.hypot(np.fft.fftfreq(n_)[:, None], np.fft.fftfreq(n_)[None]) * n_; no = lambda p: (lambda o: (o - o.mean()) / o.std())(np.real(np.fft.ifft2(f_ * (q_ > 0) / np.maximum(q_, 1) ** p))); d = np.clip(.42 + .10 * no(1.5) + .11 * no(.6), .05, 1)[..., None] * np.array([.62, .64, .50]); s.gt = C.texture((n_, n_), 3, (d * 255).clip(0, 255).astype(np.uint8).tobytes()); s.gt.build_mipmaps(); s.gt.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR); s.gt.anisotropy = 8
    def frame(s, solids, fx, parts, lights=()):
        """solids: (vao, texture, tint, matrix, rough); fx: (model, matrix, time, light, nodes)"""
        FB.use(); C.clear(0, 0, 0, 0, depth=1); C.disable(moderngl.BLEND); FB.depth_mask = False; SKY['hz'] = float(s.hz); skyv.render(moderngl.TRIANGLE_STRIP); FB.depth_mask = True
        for p in (FX, LIT, PT): p['VP'].write(s.VP.T.astype('f4').tobytes()); p['eye'] = tuple(s.eye)
        L = list(lights)[:8]; LIT['nl'] = len(L); LIT['lp'] = [tuple(map(float, l[0])) for l in L] + [(0, 0, 0)] * (8 - len(L)); LIT['lc'] = [tuple(map(float, l[1])) for l in L] + [(0, 0, 0)] * (8 - len(L)); LIT['amb'] = .34; LIT['off'] = (0, 0)
        LIT['M'].write(np.eye(4, dtype='f4').tobytes()); LIT['tint'] = (.17, .18, .165); LIT['rough'] = 0.; s.gt.use(0); s.ground.render()
        for va, tx, tint, M, ro in solids: LIT['M'].write(M.T.astype('f4').tobytes()); LIT['tint'] = tint; LIT['rough'] = ro; tx.use(0); va.render()
        for m, M, t, l, nd in fx: m.draw(s, M, t, l, True, nd)
        C.enable(moderngl.BLEND); C.blend_func = moderngl.ONE, moderngl.ONE; FB.depth_mask = False
        for m, M, t, l, nd in fx:
            if l > .003: m.draw(s, M, t, l, False, nd)
        a = parts.arr() if parts else np.zeros((0, 10), "f4")
        if len(a): va = C.vertex_array(PT, [(QUAD, '2f', 'q'), (C.buffer(a.tobytes()), '3f 3f 3f 1f/i', 'a', 'v', 'c', 's')]); va.render(moderngl.TRIANGLE_STRIP, instances=len(a)); va.release()
        FB.depth_mask = True; C.copy_framebuffer(RS, FB); I = np.frombuffer(RS.read(components=3, dtype='f2'), 'f2').reshape(HT, WD, 3)[::-1].astype(np.float32); sm = cv2.resize(np.maximum(I - .55, 0), (WD // 4, HT // 4), interpolation=cv2.INTER_AREA)
        I = I + cv2.resize(cv2.GaussianBlur(sm, (0, 0), 3) * .22 + cv2.GaussianBlur(sm, (0, 0), 11) * .12, (WD, HT)); I = I * 1.35; I = I * (2.51 * I + .03) / (I * (2.43 * I + .59) + .14); return (np.clip(I, 0, 1) ** (1 / 1.9) * 255).astype(np.uint8)


def zombie(raise_=0.0, seed=0):
    """Skyrim's own draugr, its arms brought down from the bind pose and reaching a little"""
    V, T_, F = [], [], []; g = ''
    for ln in open(W / 'draugr.obj'):
        q = ln.split()
        if not q: continue
        if q[0] == 'v': V.append([float(x) for x in q[1:4]])
        elif q[0] == 'vt': T_.append([float(x) for x in q[1:3]])
        elif q[0] in 'go' and len(q) > 1: g = q[1]
        elif q[0] == 'f' and 'Eye' not in g: F.append([[int(z or 1) - 1 for z in (x.split('/') + ['1'])[:2]] for x in q[1:4]])
    V, T_, F = np.array(V), np.array(T_), np.array(F); r = np.random.default_rng(seed)
    for sx in (-1, 1):
        p = np.array([sx * 15.0, 2., 116.]); k = np.clip((sx * V[:, 0] - 13) / 9, 0, 1) * (V[:, 2] > 60) * np.clip((V[:, 2] - 62 + (sx * V[:, 0] - 14) * 3) / 12, 0, 1); a = sx * np.radians(12 + r.uniform(-6, 6)) * k; q = V - p; V[:, 0], V[:, 2] = p[0] + q[:, 0] * np.cos(a) - q[:, 2] * np.sin(a), p[2] + q[:, 0] * np.sin(a) + q[:, 2] * np.cos(a)
        b = np.radians(raise_ + r.uniform(-8, 8)) * k; q = V - p; V[:, 1], V[:, 2] = p[1] + q[:, 1] * np.cos(b) - q[:, 2] * np.sin(b), p[2] + q[:, 1] * np.sin(b) + q[:, 2] * np.cos(b)
    tri = V[F[..., 0]]; fn = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]); N = np.zeros_like(V); [np.add.at(N, F[:, i, 0], fn) for i in range(3)]; N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9; I = F.reshape(-1, 2)
    a = np.c_[V[I[:, 0]], T_[I[:, 1]], np.ones((len(I), 4)), N[I[:, 0]]].astype('f4'); return C.vertex_array(LIT, [(C.buffer(a.tobytes()), '3f 2f 4f 3f', 'p', 'uv', 'c', 'n')])


def label(I, a, b):
    I = np.ascontiguousarray(I); cv2.putText(I, a, (28, 46), cv2.FONT_HERSHEY_DUPLEX, .9, (232, 236, 245), 1, cv2.LINE_AA); cv2.putText(I, b, (28, 74), cv2.FONT_HERSHEY_SIMPLEX, .55, (165, 172, 190), 1, cv2.LINE_AA); return I


class Reel:
    def __init__(s, name): s.name, s.n = name, 0; s.st = [float(x) for x in os.environ.get('STILL', '').split(',') if x]; s.p = None if s.st else subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{WD}x{HT}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '17', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(OUT / f'{name}_reel.tmp.mp4')], stdin=subprocess.PIPE)
    def need(s): return s.p is not None or any(abs(x * FPS - s.n) < .5 for x in s.st)
    def add(s, I):
        if s.p: s.p.stdin.write(I.tobytes())
        elif I is not None: Image.fromarray(I).save(f'/tmp/{s.name}_{s.n / FPS:.2f}.jpg', quality=93)
        s.n += 1
    def end(s):
        if s.p: s.p.stdin.close(); s.p.wait(); os.replace(OUT / f'{s.name}_reel.tmp.mp4', OUT / f'{s.name}_reel.mp4'); print(s.name, s.n / FPS, 's')


SKIN = (.40, .36, .31)
def serpent():
    from voidlook import SEG, GAP
    sv, bite = Model('arcane_serpent'), Model('serpent_bite'); mot = json.loads((W / 'serpent_motes_psys.json').read_text()); Z = [zombie(35, 1), zombie(20, 2), zombie(50, 3)]; reel = Reel('serpent'); blank = tex(None)
    spots = [np.array([-150., 760, 0]), np.array([40., 900, 0]), np.array([240., 730, 0])]; sc = Scene((-250, -120, 165), (52, 600, 84), 36); start = np.array([14., 0, 96])
    for speed, cap in ((1.0, 'full speed'), (.35, 'slowed down')):
        for tier, n in (('Base', 3), ('Legendary', 5)):
            P = Parts(4); sub = 4; dt = speed / FPS / sub; t = 0.; S_, hits = [], []; dr = np.array([.04, 1., -.005]); dr /= np.linalg.norm(dr)
            for i in range(n):
                k = i - (n - 1) * .5; side = np.array([dr[1], -dr[0], 0]); S_.append(dict(born=.25 + .04 * i, at=start + side * k * 22 + [0, 0, 9 if i % 2 else -9], d=dr.copy(), gone=0., tgt=i % 3, path=[], ph=i * 2.4, on=True))
            hit_t = [-1] * 3; end = 1.9 if speed == 1 else 1.45
            while t < end:
                for _ in range(sub):
                    t += dt
                    for s in S_:
                        if t < s['born'] or not s['on']: continue
                        c = spots[s['tgt']] + [0, 0, 78]; step = 900 * 1.35 * dt
                        if s['gone'] >= 280: w = c - s['at']; w /= np.linalg.norm(w); d = s['d'] + (w - s['d']) * min(1, 10 * dt); s['d'] = d / np.linalg.norm(d)
                        s['at'] = s['at'] + s['d'] * step; s['gone'] += step; R = facing(s['d']); g = s['gone']; e = np.clip(g / 170, 0, 1); e = e * e * (3 - 2 * e) * np.clip(np.linalg.norm(c - s['at']) / 200, .12, 1)
                        h = s['at'] + R[:, 0] * 24 * e * np.sin(g * .026 + s['ph']) + R[:, 2] * 14 * e * np.cos(g * .021 + s['ph']); s['path'].append(h); M = trs(h, R); s['M'] = M
                        P.emit(sv.ps, M, 0, dt, attach=(lambda s=s: s['M'])); L_ = np.linalg.norm((c - s['at'])[:2])
                        if L_ < 30: s['on'] = False; hits.append((t, s['at'].copy())); hit_t[s['tgt']] = t; P.emit([dict(q, once=None, rate=q['rate'] * q['once'] / .02) for q in mot], trs(s['at']), 0, .02)
                    P.step(dt)
                if reel.need():
                    fx, li = [], []
                    for s in S_:
                        if not s['on'] or not s['path'] : continue
                        p = np.array(s['path'][::-1]); a = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; nd = {}; Mi = np.linalg.inv(s['M'])
                        q = np.array([[np.interp(i * GAP, a, p[:, k]) for k in range(3)] for i in range(-0, SEG + 1)]); 
                        for i in range(SEG):
                            v = q[max(0, i - 1)] - q[i + 1]; nd[f'S{i}'] = Mi @ trs(q[i], facing(v if np.linalg.norm(v) > .5 else s['d']), 1.0 if i * GAP <= a[-1] + GAP else .001)
                        fx.append((sv, s['M'], t, 1.0, nd)); li.append((s['path'][-1], np.array([.26, .40, 1.]) * 1.1))
                    for t0, p in hits:
                        f = (t - t0) / .45
                        if f < 1: fx.append((bite, trs(np.array([p[0], p[1] + 14, 80]), rotz(p[0]), 1.35 - .55 * (1 - (1 - f) ** 2)), t, 1 - f, None)); li.append((p, np.array([.26, .40, 1.]) * 2.5 * (1 - f)))
                    so = [(z, blank, SKIN, trs(sp, rotz(np.pi + .25 * (i - 1)) @ np.array([[1, 0, 0], [0, np.cos(j), -np.sin(j)], [0, np.sin(j), np.cos(j)]])), .05) for i, (z, sp) in enumerate(zip(Z, spots)) for j in [(-.16 * np.exp(-(t - hit_t[i]) * 7) * min(1, (t - hit_t[i]) * 30) if hit_t[i] > 0 else 0)]]
                    reel.add(label(sc.frame(so, fx, P, li), f'Arcane Missiles - {tier}', f'{n} arcane serpents, {cap}'))
                else: reel.add(None)
    reel.end()


def stretch(t, life):
    """src/Gun.cpp RiftLook: a crooked hairline first, then it tears open; it shivers; and it snaps shut"""
    a = np.clip(t / .16, 0, 1); b = np.clip((t - .16) / .30, 0, 1); o = .05 * a + .95 * (1 - (1 - b) ** 3) * (1 + .18 * np.exp(-b * 4) * np.sin(b * 14)); z = .35 + .65 * (1 - (1 - a) ** 2); s = np.clip((life - t) / .16, 0, 1); o *= (1 + .05 * np.sin(t * 11) + .03 * np.sin(t * 23.7)) ; return max(.012, o * s ** .7), z * (.8 + .2 * s)


def rift():
    tr, shd, snap = Model('rift_tear'), Model('rift_shard'), Model('rift_snap'); sm = json.loads((W / 'rift_snap_motes_psys.json').read_text()); Z = [zombie(35, 1), zombie(20, 2), zombie(50, 3), zombie(30, 4)]; reel = Reel('rift'); blank = tex(None)
    sc = Scene((-110, -190, 150), (6, 500, 96), 34); at = np.array([0., 480, 0]); r = np.random.default_rng(8); deb = [(r.uniform(.42, .75), r.random(), r.uniform(0, 6.28), r.uniform(-1, 1), r.normal(0, 1, 3)) for _ in range(10)]; life = 3.0
    st = [np.array([-255., 540, 0]), np.array([230., 600, 0]), np.array([60., 745, 0]), np.array([-120., 720, 0])]; pos = [s.copy() for s in st]; P = Parts(6); sub = 2; dt = 1 / FPS / sub; t = 0.; T0 = None; bp = np.array([14., 0, 96]); d = at + [0, 0, 70] - bp; d /= np.linalg.norm(d); done = False; tb = 0
    while t < 5.3:
        for _ in range(sub):
            t += dt
            if T0 is None and t > .3:
                bp = bp + d * 1000 * 1.35 * dt; Mb = trs(bp, facing(d) @ np.array([[np.cos(t * 7), 0, np.sin(t * 7)], [0, 1, 0], [-np.sin(t * 7), 0, np.cos(t * 7)]])); P.emit(shd.ps, Mb, 0, dt, attach=lambda: Mb)
                if bp[1] > at[1] - 12: T0 = t
            if T0 is not None and t - T0 < life:
                P.emit(tr.ps, trs(at), 0, dt if t - T0 < life - .8 else 0)
                for i, p in enumerate(pos):
                    v = at - p; L = np.hypot(v[0], v[1])
                    if L > 140 and t - T0 > .45: p += v / L * min(L - 140 + 10, 560 * (1 + 1.5 * (1 - L / 280)) * dt * .32)
            if T0 is not None and t - T0 >= life and not done: done = True; tb = t; P.emit([dict(q, once=None, rate=q['rate'] * q['once'] / .02) for q in sm], trs(at), 0, .02)
            P.step(dt)
        if not reel.need(): reel.add(None); continue
        fx, li = [], []; yaw = np.arctan2(-(sc.eye[0] - at[0]), (sc.eye[1] - at[1])) + np.pi
        if T0 is None and t > .3: fx.append((shd, Mb, t, 1., None)); li.append((bp, np.array([.6, .2, 1.]) * 1.2))
        if T0 is not None and t - T0 < life:
            q = t - T0; o, z = stretch(q, life); M = trs(at, rotz(yaw)) @ np.diag([o, 1, 1, 1.]) @ trs([0, 0, 108 * (1 - z)]) @ np.diag([1, 1, z, 1.]); nd = {}; Mi = np.linalg.inv(M); hold = np.clip(q / .5, 0, 1) * np.clip((life - q) / .3, 0, 1)
            for k, (ra, ph, a0, h, ax) in enumerate(deb):
                p = (q * ra + ph) % 1; R = 190 * (1 - p) ** 1.25 + 4; a = a0 + 2.6 * p ** 1.5; loc = trs(at, rotz(yaw)) @ np.array([R * np.cos(a), R * np.sin(a) * .55 - 6 * (1 - p), 108 + h * 75 * (1 - p) - 30 * (1 - p) ** 2, 1]); u = ax / np.linalg.norm(ax); an = q * 5 + k; K_ = np.array([[0, -u[2], u[1]], [u[2], 0, -u[0]], [-u[1], u[0], 0]]); Rm = np.eye(3) + np.sin(an) * K_ + (1 - np.cos(an)) * K_ @ K_
                nd[f'Deb{k}'] = Mi @ trs(loc[:3], Rm, max(.001, hold * min(1, p * 5) * min(1, (1 - p) * 4)))
            fx.append((tr, M, q, min(1, q * 8), nd)); li.append((at + [0, -20, 110], np.array([.55, .18, 1.]) * 2.2 * min(1, o)))
        if done:
            f = (t - tb) / .5
            if f < 1: fx.append((snap, trs(at + [0, 0, 0], rotz(yaw), .55 + .55 * (1 - (1 - f) ** 2)), t, 1 - f, None)); li.append((at + [0, 0, 110], np.array([.7, .35, 1.]) * 5 * (1 - f)))
        so = [(zz, blank, SKIN, trs(p, rotz(np.arctan2(-(at - p)[0], (at - p)[1]) + 0) @ np.array([[1, 0, 0], [0, np.cos(j), -np.sin(j)], [0, np.sin(j), np.cos(j)]])), .05) for i, (zz, p) in enumerate(zip(Z, pos)) for j in [(-.12 if T0 and .45 < t - T0 < life else (.3 * np.exp(-(t - tb) * 4) if done else 0))]]
        reel.add(label(sc.frame(so, fx, P, li), 'Void Rift', 'a tear in the air: drags the dead in, then snaps shut'))
    reel.end()


def burst():
    wr, ve = Model('javelin_wraith'), Model('javelin_veil'); mo = json.loads((W / 'javelin_burst_psys.json').read_text()); reel = Reel('burst'); blank = tex(None); Z = [zombie(35, 1), zombie(20, 2), zombie(45, 3)]
    sc = Scene((-190, -40, 150), (12, 540, 96), 40); hit = np.array([0., 520, 0]); st = [hit + [0, 26, 0], np.array([-175., 610, 0]), np.array([190., 640, 0])]
    V, T_, F, g = [], [], {}, ''
    for ln in open(ROOT / 'build/magelook/jav.obj'):
        q = ln.split()
        if not q: continue
        if q[0] == 'v': V.append([float(x) for x in q[1:4]])
        elif q[0] == 'vt': T_.append([float(x) for x in q[1:3]])
        elif q[0] in 'go' and len(q) > 1: g = q[1]
        elif q[0] == 'f' and g[:2] == 'JM': F.setdefault(g, []).append([[int(z or 1) - 1 for z in x.split('/')[:2]] for x in q[1:4]])
    V, T_ = np.array(V), np.array(T_); jv = []
    for g, f in F.items():
        f = np.array(f); tri = V[f[..., 0]]; n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9; I = f.reshape(-1, 2); u = T_[I[:, 1]]; a = np.c_[V[I[:, 0]], u[:, 0], 1 - u[:, 1], np.ones((len(I), 4)), np.repeat(n, 3, 0)].astype('f4')
        jv.append((C.vertex_array(LIT, [(C.buffer(a.tobytes()), '3f 2f 4f 3f', 'p', 'uv', 'c', 'n')]), tex(ROOT / f"build/magelook/{'jav_grip_d' if 'shaft' in g else 'jav_d'}.png")))
    for speed, cap in ((1., 'full speed'), (.35, 'slowed down')):
        P = Parts(3); t = 0.; y0 = -20.; v = 2300.; th = .25 + (hit[1] - y0 - 60) / v; sub = 3; dt = speed / FPS / sub; done = False
        while t < th + (1.5 if speed == 1 else 1.15):
            for _ in range(sub):
                t += dt; P.step(dt)
                if t >= th and not done: done = True; P.emit([dict(q, once=None, rate=q['rate'] * q['once'] / .02) for q in mo], trs(hit + [0, -10, 60]), 0, .02)
            if not reel.need(): reel.add(None); continue
            so = [(zz, blank, SKIN, trs(p + [0, 60 * (1 - np.exp(-max(0, t - th) * 4)) * (i == 0), 0], rotz(np.pi + .2 * i) @ np.array([[1, 0, 0], [0, np.cos(j), -np.sin(j)], [0, np.sin(j), np.cos(j)]])), .05) for i, (zz, p) in enumerate(zip(Z, st)) for j in [-(.9 if i == 0 else .25) * (1 - np.exp(-max(0, t - th - .02 * i) * 6))]]; fx, li = [], []
            if .25 < t < th: so += [(va, tx, (1.5, 1.5, 1.5), trs([0, y0 + v * (t - .25), 96], facing(np.array([0, 1., 0.]))), .6) for va, tx in jv]
            if t >= th:
                a = t - th
                if a < 1.1: f = a / 1.1; e = 1 - (1 - f) ** 2; fx.append((wr, trs(hit + [0, -6, 34], rotz(0), .30 + .95 * e), t, (1 - f) * 1.0, None)); li.append((hit + [0, 0, 80], np.array([.3, .66, .92]) * 3.2 * (1 - f) ** 2))
                if a < 1.0: f = a; e = 1 - (1 - f) ** 2; fx.append((ve, trs(hit, None, .35 + 1.9 * e) @ np.diag([1, 1, .75, 1]), t, (1 - f) * .8, None))
            reel.add(label(sc.frame(so, fx, P, li), 'Spectral Javelin - where it strikes', f'ghostly wisps and a low veil of mist, {cap}'))
    reel.end()


if __name__ == '__main__': {'serpent': serpent, 'rift': rift, 'burst': burst}[sys.argv[1]]()
