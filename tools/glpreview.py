"""Effect previews drawn the way the game draws them (Dec 21): the very shapes the NIFs were written from (tools/fxwrite jobs: additive, falloff, solid black, scroll,
pulse, vertex colours, nodes), the particle systems with psysgraft's own in-game calibration, and src/Gun.cpp's own flight, growth and fade - on the CPU's OpenGL.

    python3 tools/glpreview.py serpent | rift | burst        build/blendlook/<name>_reel.mp4      (STILL=t1,t2,.. for frames only)
"""
import json, os, pathlib, subprocess, sys, wave
import numpy as np, cv2, moderngl
from PIL import Image
ROOT = pathlib.Path(__file__).resolve().parent.parent; W = ROOT / 'build/voidlook'; OUT = ROOT / 'build/blendlook'
WD, HT, FPS = *((1920, 1080) if __import__('os').environ.get('FULL') else (1280, 720)), 60
C = moderngl.create_standalone_context(backend='egl'); C.enable(moderngl.DEPTH_TEST)
VS = '''#version 330
uniform mat4 M, VP; uniform vec2 off; in vec3 p; in vec2 uv; in vec4 c; in vec3 n; out vec2 t; out vec4 k; out vec3 w, m;
void main(){ vec4 q = M*vec4(p,1); w=q.xyz; m=mat3(M)*n; t=uv+off; k=c; gl_Position=VP*q; }'''
FX = C.program(vertex_shader=VS, fragment_shader='''#version 330
uniform sampler2D tex; uniform vec4 col; uniform float scale, em; uniform int fall, opq; uniform vec3 eye; in vec2 t; in vec4 k; in vec3 w, m; out vec4 o;
void main(){ vec4 s=texture(tex,t); vec3 r=s.rgb*col.rgb*k.rgb*scale*em; float a=k.a*col.a; if(fall==1){ float f=abs(dot(normalize(m),normalize(eye-w))); a*=f; } if(fall==2){ float f=abs(dot(normalize(m),normalize(eye-w))); a*=1.0-f; } if(fall==3){ float f=abs(dot(normalize(m),normalize(eye-w))); a*=pow(1.0-f,2.6); } o = opq==1 ? vec4(r,1) : vec4(r*a,0); }''')
LIT = C.program(vertex_shader=VS, fragment_shader='''#version 330
uniform sampler2D tex, nt; uniform int un, ns; uniform vec4 sh[8]; uniform vec3 eye, tint; uniform int nl; uniform vec3 lp[8], lc[8]; uniform float amb, rough, rimk; in vec2 t; in vec4 k; in vec3 w, m; out vec4 o;
void main(){ if(texture(tex,t).a<.5) discard; vec3 n=normalize(m), v=normalize(eye-w); if(dot(n,v)<0) n=-n; if(un==1){ vec3 q=texture(nt,t).rgb*2.-1.; vec3 a=dFdx(w), b=dFdy(w); vec2 c=dFdx(t), e=dFdy(t); vec3 T=a*e.y-b*c.y; if(dot(T,T)>1e-12){ T=normalize(T-n*dot(n,T)); if(c.x*e.y-c.y*e.x<0.) T=-T; vec3 B=cross(n,T); n=normalize(T*q.x-B*q.y+n*max(q.z,.25)); } } vec3 d=texture(tex,t).rgb*tint*k.rgb; vec3 L=normalize(vec3(-.45,-.5,.75)); vec3 r=d*(amb*(.55+.45*n.z)*vec3(.55,.68,1.0)+max(dot(n,L),0.)*.62*vec3(.62,.74,1.0));
 r+=pow(max(dot(n,normalize(L+v)),0.),24.)*rough*vec3(.6,.7,.9); for(int i=0;i<ns;i++){ vec2 q=(w.xy-sh[i].xy)/sh[i].z; r*=1.-sh[i].w*exp(-dot(q,q)); }
 for(int i=0;i<nl;i++){ vec3 q=lp[i]-w; float g=length(q); r+=(d+.02)*lc[i]*max(dot(n,q/g)*.7+.3,0.)/(1.+g*g/9000.); } r+=rimk*pow(1.-abs(dot(n,v)),3.)*vec3(.55,.74,1.); float fog=1.-exp(-length(eye-w)/3600.); o=vec4(mix(r,vec3(.026,.038,.064),fog),0); }''')
PT = C.program(vertex_shader='''#version 330
uniform mat4 VP; uniform vec3 eye; in vec2 q; in vec3 a, v; in vec3 c; in float s; out vec2 t; out vec3 k;
void main(){ vec3 d=normalize(a-eye); vec3 st=v*0.012; float l=length(st); vec3 y = l>1e-4 ? st/l : vec3(0,0,1); vec3 x=cross(y,d); float X=length(x); x = X>1e-3 ? x/X : vec3(1,0,0); y=cross(d,x); t=q; k=c; gl_Position=VP*vec4(a+x*q.x*s+y*q.y*(s+l*.5),1); }''',
fragment_shader='''#version 330
in vec2 t; in vec3 k; out vec4 o; void main(){ float r=dot(t,t); if(r>1) discard; float f=pow(1-r,2.2); o=vec4(k*(f*.8+pow(1-r,9.)*.9),0); }''')
SM = C.program(vertex_shader='''#version 330
uniform mat4 VP; uniform vec3 eye; in vec2 q; in vec3 a, c; in float s, al, fr, ro; out vec2 t; out vec3 k, w; out float A; flat out float F;
void main(){ vec3 d=normalize(a-eye), x=normalize(cross(d,vec3(0,0,1))), y=cross(x,d); vec2 p=vec2(q.x*cos(ro)-q.y*sin(ro), q.x*sin(ro)+q.y*cos(ro)); w=a+(x*p.x+y*p.y)*s; t=q*.5+.5; k=c; A=al; F=fr; gl_Position=VP*vec4(w,1); }''', fragment_shader='''#version 330
uniform sampler2D tex; uniform int nl; uniform vec3 lp[8], lc[8]; in vec2 t; in vec3 k, w; in float A; flat in float F; out vec4 o;
vec4 cell(float f){ f=mod(floor(f),16.); return texture(tex,(vec2(mod(f,4.),floor(f/4.))+clamp(t,.01,.99))/4.); }
void main(){ vec4 s=mix(cell(F),cell(F+1.),fract(F)); vec2 e=t*2.-1.; float a=s.a*A*smoothstep(0.,14.,w.z)*smoothstep(1.,.55,length(e)); vec3 r=k*(.55+.75*s.r)*vec3(.40,.47,.64); for(int i=0;i<nl;i++){ vec3 q=lp[i]-w; r+=k*lc[i]*.32/(1.+dot(q,q)/9000.); } o=vec4(r*a,a); }''')
FL = C.program(vertex_shader='''#version 330
uniform mat4 VP; uniform vec3 eye; in vec2 q; in vec3 a, c; in float s, al, fr, ro; out vec2 t; out vec3 k; out float z; flat out float F;
void main(){ vec3 d=normalize(a-eye), x=normalize(cross(d,vec3(0,0,1))), y=cross(x,d); vec2 p=vec2(q.x*cos(ro)-q.y*sin(ro), q.x*sin(ro)+q.y*cos(ro)); vec3 w=a+(x*p.x+y*p.y)*s; t=q*.5+.5; k=c*al; F=fr; z=w.z; gl_Position=VP*vec4(w,1); }''', fragment_shader='''#version 330
uniform sampler2D tex; in vec2 t; in vec3 k; in float z; flat in float F; out vec4 o;
vec4 cell(float f){ f=mod(floor(f),32.); vec2 u=clamp(t,.006,.994); u.y=1.-u.y; return texture(tex,(vec2(mod(f,8.),floor(f/8.))+u)/vec2(8.,4.)); }
void main(){ o=vec4(mix(cell(F),cell(F+1.),fract(F)).rgb*k*smoothstep(-6.,10.,z),0); }''')
SKY = C.program(vertex_shader='#version 330\nin vec2 q; out vec2 t; void main(){ t=q; gl_Position=vec4(q,.99999,1); }', fragment_shader='''#version 330
uniform float hz; in vec2 t; out vec4 o; void main(){ float y=t.y-hz; o=vec4(mix(vec3(.026,.038,.064),vec3(.006,.010,.022),clamp(y*1.1,0.,1.)),0); }''')
QUAD = C.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], 'f4').tobytes()); skyv = C.vertex_array(SKY, [(QUAD, '2f', 'q')])
FB = C.framebuffer([C.texture((WD, HT), 4, dtype='f2', samples=4)], C.depth_renderbuffer((WD, HT), samples=4)); RS = C.framebuffer([C.texture((WD, HT), 4, dtype='f2')])
_t = {}; PV = ROOT / 'build/pvtex'   # (Skyrim's own draugr, armour and ground, shrunk for the preview only)
def tex(path, linear=False):
    k = str(path)
    if k not in _t:
        q = Image.open(path) if path else None; a = np.array(q if q.mode == 'RGBA' else q.convert('RGB')) if path else np.full((4, 4, 3), 200, np.uint8); a = np.ascontiguousarray(a); _t[k] = t = C.texture(a.shape[1::-1], a.shape[2], a.tobytes()); t.build_mipmaps(); t.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR); t.anisotropy = 8
    return _t[k]


_a = np.array(Image.open(ROOT / 'build/blendfx/smoke_sheet.png').convert('RGBA')); SMT = C.texture(_a.shape[1::-1], 4, np.ascontiguousarray(_a).tobytes()); SMT.build_mipmaps(); SMT.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR)


_f = ROOT / 'build/magefire/mage_billow.png'
if _f.exists(): _a = np.array(Image.open(_f).convert('RGBA')); FLT = C.texture(_a.shape[1::-1], 4, np.ascontiguousarray(_a).tobytes()); FLT.build_mipmaps(); FLT.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR)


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
            FX['em'] = max(0, h['pulse'][1] + (h['pulse'][2] - h['pulse'][1]) * .5 * (1 - np.cos(6.2832 * t / h['pulse'][0]))) if h['pulse'] else 1.0; FX['fall'] = 1 if 'falloff' in h['o'] else 2 if 'rim' in h['o'] else 0; FX['opq'] = int(opq); h['tex'].use(0); h['va'].render()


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
                sp = q['speed'][0] + s.r.uniform(-1, 1) * q['speed'][1]; life = q['life'][0] + s.r.uniform(-1, 1) * q['life'][1]; sz = max(.02, q['size'][0] + s.r.uniform(-1, 1) * q['size'][1]) * (3.75 if k else 2.0 if q['kit'] == 'streak' else 1.6) * .62
                s.b.append([p, v * sp, 0., life, sz, np.array(q['tint']) * q['hot'] * 1.3 * q['alpha'], q, attach if attach is not None else trs(M[:3, 3], M[:3, :3])])
    def step(s, dt):
        for b in s.b:
            b[2] += dt; q = b[6]
            if q['name'].startswith('PSYS_in'): d = np.array([0, 0, 108.]) - b[0]; L = np.linalg.norm(d); b[1] = b[1] + d / (L + 1e-3) * q['grav'] * dt; b[2] = 9 if L < 9 else b[2]
            else:
                b[1] = b[1] + np.array([0, 0, q['grav']]) * dt
                if q['kit'] in ('smoke', 'flame'): b[1] = b[1] * (1 - min(.9, 3.2 * dt))
            b[0] = b[0] + b[1] * dt
        s.b = [b for b in s.b if b[2] < b[3]]
    def smoke(s, eye, kit='smoke'):
        o = []
        for i, (p, v, a, life, sz, c, q, M) in enumerate(s.b):
            if q['kit'] != kit: continue
            f = a / life; fi, fo = q['fade']; al = min(1, f / max(fi, .01)) * min(1, (1 - f) / max(fo, .01)) * q['alpha']; s0, s1 = q['scale']; m = M() if callable(M) else M; g = id(p) if False else life * 977 + sz * 131; o.append([*(m[:3, :3] @ p + m[:3, 3]), *q['tint'], sz * (s0 + (s1 - s0) * (1 - (1 - f) ** 2)), al, g % 16 + f * 9, g % 6.28 + f * (g % 1.4 - .7)])
        o = np.array(o, 'f4').reshape(-1, 10); return o[np.argsort(-np.linalg.norm(o[:, :3] - eye, axis=1))]
    def arr(s):
        o = []
        for p, v, a, life, sz, c, q, M in s.b:
            if q['kit'] in ('smoke', 'flame'): continue
            if q['kit'] == 'streak': v = v * 2.6
            f = a / life; fi, fo = q['fade']; al = min(1, f / max(fi, .01)) * min(1, (1 - f) / max(fo, .01)); s0, s1 = q['scale']; m = M() if callable(M) else M; o.append([*(m[:3, :3] @ p + m[:3, 3]), *(m[:3, :3] @ v), *(c * al), sz * (s0 + (s1 - s0) * f)])
        return np.array(o, 'f4').reshape(-1, 10)


class Scene:
    def __init__(s, eye, at, fov=50, hz=.12):
        s.eye = np.array(eye, float); f = np.array(at, float) - s.eye; R = facing(f); V = np.eye(4); V[0, :3], V[1, :3], V[2, :3] = R[:, 0], R[:, 2], -R[:, 1]; V[:3, 3] = -V[:3, :3] @ s.eye; F = 1 / np.tan(np.radians(fov) / 2); n, r = 4., 9000.
        P = np.array([[F * HT / WD, 0, 0, 0], [0, F, 0, 0], [0, 0, (r + n) / (n - r), 2 * r * n / (n - r)], [0, 0, -1, 0]]); s.VP = P @ V; s.P, s.V, s.fov = P, V, fov; q = s.VP @ np.array([*(s.eye + [f[0] * 50, f[1] * 50, 0]), 1]); s.hz = q[1] / q[3]
        g = 90; rr = np.random.default_rng(3); X, Y = np.meshgrid(np.linspace(-3000, 3000, g), np.linspace(-1500, 4500, g)); Z = cv2.GaussianBlur(rr.normal(0, 60, (g, g)), (0, 0), 5) * .8; Z *= np.clip((np.hypot(X, Y - 500) - 700) / 900, 0, 1); gy, gx = np.gradient(Z, 6000 / g); N = np.dstack([-gx, -gy, np.ones_like(Z)]); a = np.concatenate([X[..., None], Y[..., None], Z[..., None], X[..., None] / 330, Y[..., None] / 330, np.ones((g, g, 4)), N], -1).reshape(-1, 12).astype('f4')
        i = np.arange(g * g).reshape(g, g); I = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[:-1, :-1], i[1:, 1:], i[1:, :-1]], -1).reshape(-1).astype('i4'); s.ground = C.vertex_array(LIT, [(C.buffer(a.tobytes()), '3f 2f 4f 3f', 'p', 'uv', 'c', 'n')], C.buffer(I.tobytes()))
        n_ = 1024; f_ = np.fft.fft2(rr.random((n_, n_))); q_ = np.hypot(np.fft.fftfreq(n_)[:, None], np.fft.fftfreq(n_)[None]) * n_; no = lambda p: (lambda o: (o - o.mean()) / o.std())(np.real(np.fft.ifft2(f_ * (q_ > 0) / np.maximum(q_, 1) ** p))); d = 0; s.gt, s.gn = tex(PV / 'gr_d.jpg'), tex(PV / 'gr_n.jpg')
    def look(s, eye, at):
        s.eye = np.array(eye, float); f = np.array(at, float) - s.eye; R = facing(f); V = np.eye(4); V[0, :3], V[1, :3], V[2, :3] = R[:, 0], R[:, 2], -R[:, 1]; V[:3, 3] = -V[:3, :3] @ s.eye; s.V = V; q = s.P @ V @ np.array([*(s.eye + [f[0] * 50, f[1] * 50, 0]), 1]); s.hz = q[1] / q[3]
    def frame(s, solids, fx, parts, lights=(), shake=0., t=0., shadows=()):
        """solids: (vao, texture, tint, matrix, rough); fx: (model, matrix, time, light, nodes)"""
        FB.use(); C.clear(0, 0, 0, 0, depth=1); C.disable(moderngl.BLEND); FB.depth_mask = False; SKY['hz'] = float(s.hz); skyv.render(moderngl.TRIANGLE_STRIP); FB.depth_mask = True
        k = shake; a, b, c = (k * np.sin(t * 71 + 1), k * np.sin(t * 83 + 2), k * .6 * np.sin(t * 59)); Rk = np.eye(4); Rk[:3, :3] = np.eye(3) + np.array([[0, -c, b], [c, 0, -a], [-b, a, 0]]); s.VP = s.P @ Rk @ s.V
        for p in (FX, LIT, PT, SM): p['VP'].write(s.VP.T.astype('f4').tobytes()); p['eye'] = tuple(s.eye)
        L = list(lights)[:8]; LIT['nt'] = 1; Sh = [tuple(map(float, q)) for q in shadows][:8]; LIT['ns'] = len(Sh); LIT['sh'] = Sh + [(0, 0, 1, 0)] * (8 - len(Sh)); LIT['nl'] = len(L); LIT['lp'] = [tuple(map(float, l[0])) for l in L] + [(0, 0, 0)] * (8 - len(L)); LIT['lc'] = [tuple(map(float, l[1])) for l in L] + [(0, 0, 0)] * (8 - len(L)); LIT['amb'] = .34; LIT['off'] = (0, 0)
        LIT['M'].write(np.eye(4, dtype='f4').tobytes()); SM['nl'] = LIT['nl'].value; SM['lp'] = LIT['lp'].value; SM['lc'] = LIT['lc'].value; LIT['tint'] = (.62, .56, .60); LIT['rough'] = .02; LIT['rimk'] = 0.; LIT['un'] = 1; s.gt.use(0); s.gn.use(1); s.ground.render(); LIT['ns'] = 0
        for va, tx, tint, M, ro, *nm in solids: LIT['un'] = int(bool(nm)); (nm[0].use(1) if nm else 0); LIT['M'].write(M.T.astype('f4').tobytes()); LIT['tint'] = tint; LIT['rough'], LIT['rimk'] = ro if isinstance(ro, tuple) else (ro, 0.); tx.use(0); va.render()
        for m, M, t, l, nd in fx: m.draw(s, M, t, l, True, nd)
        C.enable(moderngl.BLEND); FB.depth_mask = False; q = parts.smoke(s.eye) if parts else []
        if len(q): C.blend_func = moderngl.ONE, moderngl.ONE_MINUS_SRC_ALPHA; SMT.use(0); va = C.vertex_array(SM, [(QUAD, '2f', 'q'), (C.buffer(q.tobytes()), '3f 3f 1f 1f 1f 1f/i', 'a', 'c', 's', 'al', 'fr', 'ro')]); va.render(moderngl.TRIANGLE_STRIP, instances=len(q)); va.release()
        C.blend_func = moderngl.ONE, moderngl.ONE
        for m, M, t, l, nd in fx:
            if l > .003: m.draw(s, M, t, l, False, nd)
        q = parts.smoke(s.eye, 'flame') if parts else []
        if len(q): FLT.use(0); FL['VP'].write(s.VP.T.astype('f4').tobytes()); FL['eye'] = tuple(s.eye); va = C.vertex_array(FL, [(QUAD, '2f', 'q'), (C.buffer(q.tobytes()), '3f 3f 1f 1f 1f 1f/i', 'a', 'c', 's', 'al', 'fr', 'ro')]); va.render(moderngl.TRIANGLE_STRIP, instances=len(q)); va.release()
        a = parts.arr() if parts else np.zeros((0, 10), "f4")
        if len(a): va = C.vertex_array(PT, [(QUAD, '2f', 'q'), (C.buffer(a.tobytes()), '3f 3f 3f 1f/i', 'a', 'v', 'c', 's')]); va.render(moderngl.TRIANGLE_STRIP, instances=len(a)); va.release()
        FB.depth_mask = True; C.copy_framebuffer(RS, FB); I = np.frombuffer(RS.read(components=3, dtype='f2'), 'f2').reshape(HT, WD, 3)[::-1].astype(np.float32); sm = cv2.resize(np.maximum(I - .55, 0), (WD // 4, HT // 4), interpolation=cv2.INTER_AREA)
        I = I + cv2.resize(cv2.GaussianBlur(sm, (0, 0), 3) * .22 + cv2.GaussianBlur(sm, (0, 0), 11) * .12, (WD, HT)); I = I * 1.35; I = I * (2.51 * I + .03) / (I * (2.43 * I + .59) + .14); return (np.clip(I, 0, 1) ** (1 / 1.9) * 255).astype(np.uint8)


def zombie(raise_=0.0, seed=0):
    """Skyrim's own draugr, its arms brought down from the bind pose and reaching a little"""
    V, T_, F, K_ = [], [], [], []; g = ''
    for ln in open(W / 'draugr.obj'):
        q = ln.split()
        if not q: continue
        if q[0] == 'v': V.append([float(x) for x in q[1:4]])
        elif q[0] == 'vt': T_.append([float(x) for x in q[1:3]])
        elif q[0] in 'go' and len(q) > 1: g = q[1]
        elif q[0] == 'f': K_.append(0 if 'Armor' in g else 2 if 'Eye' in g else 1); F.append([[int(z or 1) - 1 for z in (x.split('/') + ['1'])[:2]] for x in q[1:4]])
    V, T_, F = np.array(V), np.array(T_), np.array(F); r = np.random.default_rng(seed)
    for sx in (-1, 1):
        p = np.array([sx * 15.0, 2., 116.]); k = np.clip((sx * V[:, 0] - 13) / 9, 0, 1) * (V[:, 2] > 60) * np.clip((V[:, 2] - 62 + (sx * V[:, 0] - 14) * 3) / 12, 0, 1); a = sx * np.radians(-22 + r.uniform(-8, 8)) * k; q = V - p; V[:, 0], V[:, 2] = p[0] + q[:, 0] * np.cos(a) - q[:, 2] * np.sin(a), p[2] + q[:, 0] * np.sin(a) + q[:, 2] * np.cos(a)
        b = np.radians(raise_ + r.uniform(-8, 8)) * k; q = V - p; V[:, 1], V[:, 2] = p[1] + q[:, 1] * np.cos(b) - q[:, 2] * np.sin(b), p[2] + q[:, 1] * np.sin(b) + q[:, 2] * np.cos(b)
    tri = V[F[..., 0]]; fn = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]); N = np.zeros_like(V); [np.add.at(N, F[:, i, 0], fn) for i in range(3)]; N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9; I = F.reshape(-1, 2)
    a = np.c_[V[I[:, 0]], T_[I[:, 1]] * [1, -1] + [0, 1], np.ones((len(I), 4)), N[I[:, 0]]].astype('f4').reshape(len(F), 3, 12); K_ = np.array(K_); return [(C.vertex_array(LIT, [(C.buffer(a[K_ == k].tobytes()), '3f 2f 4f 3f', 'p', 'uv', 'c', 'n')]), k) for k in (0, 1, 2)]
def body(z, M): return [(va, tex(PV / ('ar_d.jpg' if k == 0 else 'dg_d.jpg')) if k < 2 else tex(None), ((.85, .8, .76), (.62, .52, .43), (.25, .8, 1.4))[k], M, (.35, .10, .0)[k], *([tex(PV / ('ar_n.jpg' if k == 0 else 'dg_n.jpg'))] if k < 2 else [])) for va, k in z]


def label(I, a, b):
    I = np.ascontiguousarray(I); k = WD / 1280; q = lambda x, y: (int(x * k), int(y * k)); w = 1 if k == 1 else 2; cv2.putText(I, a, q(28, 46), cv2.FONT_HERSHEY_DUPLEX, .9 * k, (232, 236, 245), w, cv2.LINE_AA); cv2.putText(I, b, q(28, 74), cv2.FONT_HERSHEY_SIMPLEX, .55 * k, (165, 172, 190), w if k == 1 else 1, cv2.LINE_AA); return I


SND = {}
def wav(n):
    if n not in SND: w = wave.open(str(ROOT / f'assets/sound/v2/27_Dec21/{n}.wav')); SND[n] = np.frombuffer(w.readframes(10 ** 9), '<i2') / 32768.
    return SND[n]


class Reel:
    def __init__(s, name): s.name, s.n, s.au = name, 0, []; s.st = [float(x) for x in os.environ.get('STILL', '').split(',') if x]; s.p = None if s.st else subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{WD}x{HT}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '17', '-pix_fmt', 'yuv420p', str(OUT / f'{name}_mute.mp4')], stdin=subprocess.PIPE)
    def need(s): return s.p is not None or any(abs(x * FPS - s.n) < .5 for x in s.st)
    def snd(s, n, vol=1., at=0., dur=None): s.au.append((n, vol, s.n / FPS + at, dur))
    def add(s, I):
        if s.p: s.p.stdin.write(I.tobytes())
        elif I is not None: Image.fromarray(I).save(f'/tmp/{s.name}_{s.n / FPS:.2f}.jpg', quality=93)
        s.n += 1
    def end(s):
        T = np.zeros(int((s.n / FPS + .02) * 44100))
        for n, v, t, dur in s.au:
            a = wav(n); a = np.tile(a, 4)[:int(dur * 44100)] * np.minimum(1, np.minimum(np.arange(int(dur * 44100)), np.arange(int(dur * 44100))[::-1]) / 9000) if dur else a; i = int(max(0, t) * 44100); a = a[int(max(0, -t) * 44100):][:max(0, len(T) - i)]; T[i:i + len(a)] += a * v
        print(s.name, round(s.n / FPS, 2), 's  sound peak', round(np.abs(T).max(), 2)); T = np.tanh(T * 1.1) * .92; f = 4000; T[-f:] *= np.linspace(1, 0, f)
        if s.p:
            s.p.stdin.close(); s.p.wait()
            with wave.open(str(OUT / f'{s.name}.wav'), 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(44100); w.writeframes((T * 32767).astype('<i2').tobytes())
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', OUT / f'{s.name}_mute.mp4', '-i', OUT / f'{s.name}.wav', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-ac', '2', '-shortest', '-movflags', '+faststart', OUT / f'{s.name}_reel.mp4']); os.remove(OUT / f'{s.name}_mute.mp4')


def tilt(a): return np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
def hurl(p, d, q, far, up=300.):
    """a body thrown (Gun::Knock, the game's ragdoll): off its feet, over backwards, down, a short slide. q: seconds since"""
    d = np.array([d[0], d[1], 0.]) / (np.hypot(d[0], d[1]) + 1e-6); air = 2 * up / 980; x = far * (min(q, air) / air * .8 + .2 * (1 - np.exp(-max(0, q - air) * 5))); z = max(0, up * q - 490 * q * q); lean = 1.52 * (1 - np.exp(-q * 3.6) * (1 + q * 1.5)); return p + d * x + [0, 0, z + 9 * min(1, lean)], -lean
def kick(evs, t): return sum(a * np.exp(-(t - t0) * k) for t0, a, k in evs if t >= t0)
def grown(t, t0, life, a, b): f = (t - t0) / life; return (a + (b - a) * (1 - (1 - f) ** 2), 1 - f) if 0 <= f < 1 else None    # src/Gun.cpp GrowTurned


class Stones:
    """src/Gun.cpp ThrowStones: stone_burst's nodes thrown up and out, tumbling, one bounce"""
    def __init__(s, at, sp, seed): r = np.random.default_rng(seed); a = r.uniform(0, 6.28, 14); h = r.uniform(.3, 1, 14); s.p = np.array(at) + np.c_[np.cos(a) * 14, np.sin(a) * 14, a * 0 + 4]; s.v = np.c_[np.cos(a) * h * sp, np.sin(a) * h * sp, r.uniform(.6, 1.5, 14) * sp]; s.ax = r.normal(0, 1, (14, 3)); s.w = r.uniform(5, 14, 14); s.t = 0
    def step(s, dt): s.t += dt; s.v[:, 2] -= 980 * dt; s.p += s.v * dt; g = s.p[:, 2] < 4; s.p[g, 2] = 4; s.v[g] *= [.45, .45, -.32]; s.w[g] *= .55; s.v[g & (np.abs(s.v[:, 2]) < 40)] = 0
    def nodes(s):
        o = {}
        for k in range(14): u = s.ax[k] / np.linalg.norm(s.ax[k]); a = s.w[k] * min(s.t, 1.2); K_ = np.array([[0, -u[2], u[1]], [u[2], 0, -u[0]], [-u[1], u[0], 0]]); o[f'Deb{k}'] = trs(s.p[k], np.eye(3) + np.sin(a) * K_ + (1 - np.cos(a)) * K_ @ K_, max(.001, min(1, (2.2 - s.t) * 3)))
        return o


def once(P, name, M, k=1.0): P.emit([dict(q, once=None, rate=q['rate'] * k * q['once'] / .02) for q in json.loads((W / f'{name}_psys.json').read_text())], M, 0, .02)
AB = np.array([.26, .40, 1.])


def serpent():
    from voidlook import SEG, GAP
    sv, bite, cast, hitm = (Model(n) for n in ('arcane_serpent', 'serpent_bite', 'serpent_cast', 'serpent_hit')); Z = [zombie(35, 1), zombie(20, 2), zombie(50, 3)]; reel = Reel('serpent')
    spots = [np.array([-125., 520, 0]), np.array([35., 660, 0]), np.array([190., 500, 0])]; start = np.array([26., 24, 98])
    cams = (Scene((-30, -70, 132), (34, 540, 66), 40), Scene((-300, 60, 135), (45, 470, 80), 42))
    for tier, n, cam, speed, cap in (('Base', 3, 0, 1., 'full speed, your view'), ('Legendary', 5, 0, 1., 'full speed, your view'), ('Legendary', 5, 1, .35, 'slowed down, from the side')):
        sc = cams[cam]; P = Parts(4); sub = 4; dt = speed / FPS / sub; t = 0.; S_, hits, ev = [], [], [(.25, .010, 9)]; dr = np.array([.035, 1., -.012]); dr /= np.linalg.norm(dr); hn = [0] * 3; ht = [-1.] * 3; hd = [0] * 3; fired = False
        for i in range(n): k = i - (n - 1) * .5; side = np.array([dr[1], -dr[0], 0]); S_.append(dict(born=.25 + .035 * i, at=start + side * k * 16 + [0, 0, 7 if i % 2 else -7], d=dr.copy(), gone=0., tgt=i % 3, path=[], ph=i * 2.4, on=True))
        while t < (1.75 if speed == 1 else 1.25):
            for _ in range(sub):
                t += dt
                if t >= .25 and not fired: fired = True; reel.snd(f'serpent_cast_{1 + cam}', 1.); reel.snd('serpent_fly', .8, .06)
                for s in S_:
                    if t < s['born'] or not s['on']: continue
                    c = spots[s['tgt']] + [0, 0, 78]; step = 1550 * dt
                    if s['gone'] >= 230: w = c - s['at']; w /= np.linalg.norm(w); d = s['d'] + (w - s['d']) * min(1, 13 * dt); s['d'] = d / np.linalg.norm(d)
                    s['at'] = s['at'] + s['d'] * step; s['gone'] += step; R = facing(s['d']); g = s['gone']; e = np.clip(g / 170, 0, 1); e = e * e * (3 - 2 * e) * np.clip(np.linalg.norm(c - s['at']) / 200, .12, 1)
                    h = s['at'] + R[:, 0] * 26 * e * np.sin(g * .024 + s['ph']) + R[:, 2] * 15 * e * np.cos(g * .019 + s['ph']); s['path'].append(h); s['M'] = trs(h, R); P.emit(sv.ps, s['M'], 0, dt, attach=(lambda s=s: s['M']))
                    if np.linalg.norm((c - s['at'])[:2]) < 32:
                        s['on'] = False; j = s['tgt']; at = np.array([spots[j][0], spots[j][1] - 12, 80]); hits.append((t, at, s['ph'])); ht[j] = t; hn[j] += 1; hd[j] = t if tier == 'Legendary' and hn[j] == (2 if j < 2 else 1) else hd[j]; once(P, 'serpent_sparks', trs(at), .8); once(P, 'serpent_motes', trs(at)); ev.append((t, .016, 11)); reel.snd(f'serpent_bite_{1 + len(hits) % 2}', .75)
                P.step(dt)
            if not reel.need(): reel.add(None); continue
            fx, li, so, sh = [], [], [], []; q = grown(t, .25, .17, .5, 1.25)
            if q: fx.append((cast, trs(start, facing(dr), q[0]), t, q[1], None)); li.append((start, AB * 4 * q[1]))
            for s in S_:
                if not s['on'] or not s['path']: continue
                p = np.array(s['path'][::-1]); a = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; nd = {}; Mi = np.linalg.inv(s['M']); q = np.array([[np.interp(i * GAP, a, p[:, k]) for k in range(3)] for i in range(SEG + 1)])
                for i in range(SEG): v = q[max(0, i - 1)] - q[i + 1]; nd[f'S{i}'] = Mi @ trs(q[i], facing(v if np.linalg.norm(v) > .5 else s['d']), 1.0 if i * GAP <= a[-1] + GAP else .001)
                fx.append((sv, s['M'], t + s['ph'], 1.0, nd)); li.append((s['path'][-1], AB * 1.5))
            for t0, p, ph in hits:
                q = grown(t, t0, .45, 1.35, .8)
                if q: fx.append((bite, trs(p + [0, 12, 0], rotz(ph), q[0]), t, q[1], None))
                q = grown(t, t0, .24, .35, 1.3)
                if q: fx.append((hitm, trs(p, rotz(.3 * np.sin(ph)) @ np.array([[np.cos(ph), 0, np.sin(ph)], [0, 1, 0], [-np.sin(ph), 0, np.cos(ph)]]), q[0]), t, q[1], None)); li.append((p + [0, -30, 0], AB * 6 * q[1]))
            for i, (z, sp) in enumerate(zip(Z, spots)):
                y = rotz(np.pi + .25 * (i - 1)); p = sp; j = 0
                if hd[i]: p, j = hurl(sp + [0, 26, 0], sp - start, t - hd[i], 190, 250); j = -j; y = rotz(np.pi + .25 * (i - 1))
                elif ht[i] > 0: a = t - ht[i]; p = sp + np.array([0, 34 * (1 - np.exp(-a * 9)), 0]); j = .42 * np.exp(-a * 4.2) * min(1, a * 22) + .02 * np.sin(t * 60) * np.exp(-a * 5)
                so += body(z, trs(p, y @ tilt(j))); sh.append((p[0], p[1], 34 + 30 * abs(j), .75))
            reel.add(label(sc.frame(so, fx, P, li, kick(ev, t), t, sh), f'Arcane Missiles - {tier}', f'{n} arcane serpents, {cap}'))
    reel.end()


def stretch(t, life):
    """src/Gun.cpp RiftLook: a crooked hairline first, then it tears open; it shivers; and it snaps shut"""
    a = np.clip(t / .16, 0, 1); b = np.clip((t - .16) / .30, 0, 1); o = .05 * a + .95 * (1 - (1 - b) ** 3) * (1 + .18 * np.exp(-b * 4) * np.sin(b * 14)); z = .35 + .65 * (1 - (1 - a) ** 2); s = np.clip((life - t) / .16, 0, 1); o *= (1 + .05 * np.sin(t * 11) + .03 * np.sin(t * 23.7)) ; return max(.012, o * s ** .7), z * (.8 + .2 * s)


def rift():
    tr, shd, op, gd, bl, snap, stn = (Model(n) for n in ('rift_tear', 'rift_shard', 'rift_open', 'rift_ground', 'rift_blast', 'rift_snap', 'stone_burst')); Z = [zombie(35, 1), zombie(20, 2), zombie(50, 3), zombie(30, 4)]; reel = Reel('rift')
    sc = Scene((-90, -170, 142), (6, 480, 88), 38); at = np.array([0., 480, 0]); r = np.random.default_rng(8); deb = [(r.uniform(.42, .75), r.random(), r.uniform(0, 6.28), r.uniform(-1, 1), r.normal(0, 1, 3)) for _ in range(10)]; life = 3.0
    st = [np.array([-235., 540, 0]), np.array([215., 590, 0]), np.array([70., 745, 0]), np.array([-120., 720, 0])]; pos = [s.copy() for s in st]; P = Parts(6); sub = 2; dt = 1 / FPS / sub; t = 0.; T0 = None; bp = np.array([26., 0, 98]); d = at + [0, 0, 70] - bp; d /= np.linalg.norm(d); done = opened = cast = False; tb = 9e9; S1 = S2 = None; ev = []; V = VIO_ = np.array([.55, .18, 1.])
    while t < 5.4:
        for _ in range(sub):
            t += dt
            if T0 is None and t > .3:
                if not cast: cast = True; reel.snd('rift_cast', .9); ev.append((t, .006, 9))
                bp = bp + d * 1350 * dt; Mb = trs(bp, facing(d) @ np.array([[np.cos(t * 9), 0, np.sin(t * 9)], [0, 1, 0], [-np.sin(t * 9), 0, np.cos(t * 9)]])); P.emit(shd.ps, Mb, 0, dt, attach=lambda: Mb)
                if bp[1] > at[1] - 12: T0 = t; reel.snd('rift_open', 1., .06); reel.snd('rift_loop', .62, .25, life - .1); reel.snd('rift_snap', 1.05, life - HITS)
            q = t - T0 if T0 is not None else -1
            if q > .16 and not opened: opened = True; ev += [(t, .020, 6)]; once(P, 'rift_dust', trs(at), .55); S1 = Stones(at, 190, 3)
            if 0 <= q < life:
                P.emit(tr.ps, trs(at), 0, dt if q < life - .6 else 0)
                for i, p in enumerate(pos):
                    v = at - p; L = np.hypot(v[0], v[1])
                    if L > 96 and q > .35: p += v / L * min(L - 96 + 10, 560 * (1 + 1.5 * (1 - L / 280)) * dt * .36)
            if q >= life and not done: done = True; tb = t; ev.append((t, .050, 4.2)); once(P, 'rift_dust', trs(at), 1.5); once(P, 'rift_snap_motes', trs(at)); S2 = Stones(at, 330, 5); P.b = [b for b in P.b if not b[6]['name'].startswith('PSYS_in')]
            [x.step(dt) for x in (S1, S2) if x]; P.step(dt)
        if not reel.need(): reel.add(None); continue
        w = np.clip((t - .9) / 2.6, 0, 1); w = w * w * (3 - 2 * w); an = np.radians(-102 + 70 * w); D = 655 - 60 * np.sin(np.pi * w); sc.look((at[0] + D * np.cos(an), at[1] + D * np.sin(an), 142), (6, 480, 88))   # (walked round it, so its depth shows)
        fx, li, so, sh = [], [], [], []; yaw = np.arctan2(-(sc.eye[0] - at[0]), (sc.eye[1] - at[1])) + np.pi; q = t - T0 if T0 is not None else -1; sk = kick(ev, t) + (.0022 * min(1, q) if .4 < q < life else 0)
        if T0 is None and t > .3: fx.append((shd, Mb, t, 1., None)); li.append((bp, V * 1.6))
        if 0 <= q < life:
            o, z = stretch(q, life); M = trs(at) @ np.diag([o, o, 1, 1.]) @ trs([0, 0, 108 * (1 - z)]) @ np.diag([1, 1, z, 1.]); nd = {}; Mi = np.linalg.inv(M); hold = np.clip(q / .5, 0, 1) * np.clip((life - q) / .3, 0, 1)
            for k, (ra, ph, a0, h, ax) in enumerate(deb):
                p = (q * ra + ph) % 1; R = 190 * (1 - p) ** 1.25 + 4; a = a0 + 2.6 * p ** 1.5; loc = trs(at, rotz(yaw)) @ np.array([R * np.cos(a), R * np.sin(a) * .55 - 6 * (1 - p), 108 + h * 75 * (1 - p) - 30 * (1 - p) ** 2, 1]); u = ax / np.linalg.norm(ax); an = q * 5 + k; K_ = np.array([[0, -u[2], u[1]], [u[2], 0, -u[0]], [-u[1], u[0], 0]]); Rm = np.eye(3) + np.sin(an) * K_ + (1 - np.cos(an)) * K_ @ K_
                nd[f'Deb{k}'] = Mi @ trs(loc[:3], Rm, max(.001, hold * min(1, p * 5) * min(1, (1 - p) * 4)))
            fx.append((tr, M, q, min(1, q * 8), nd)); fl = .82 + .18 * np.sin(t * 31) * np.sin(t * 17.3); li += [(at + [0, -26, 110], V * 4.2 * min(1, o) * fl), (at + [0, 60, 90], V * 2.6 * min(1, o) * fl)]
            g = grown(q, .14, .34, .30, 1.2)
            if g: fx.append((op, trs(at + [0, -4, 108], rotz(yaw), g[0]), t, g[1], None)); li.append((at + [0, -40, 110], np.array([.7, .35, 1.]) * 9 * g[1]))
        if q > .12:
            e = np.clip((q - .12) / .30, 0, 1); e = 1 - (1 - e) ** 3; c = np.clip((q - life - .9) / .5, 0, 1); k = (.05 + .95 * e) * (1 - c * c * .98)
            if c < 1: fx.append((gd, trs(at, None, k), t, (1 if q < life else np.exp(-(q - life) * 1.5)) * (1 - c), None))
        if done:
            for m, lf, a, b, z in ((bl, .30, .28, 1.2, 108), (snap, .5, .55, 1.3, 0)):
                g = grown(t, tb, lf, a, b)
                if g: fx.append((m, trs(at + [0, 0, z], rotz(yaw), g[0]) if z else trs(at + [0, 0, 108 * (1 - g[0])], rotz(yaw), g[0]), t, g[1], None))
            g = grown(t, tb, .5, 0, 1)
            if g: li.append((at + [0, -30, 90], np.array([.7, .35, 1.]) * 16 * g[1] ** 2))
        for x in (S1, S2):
            if x and x.t < 2.2: fx.append((stn, np.eye(4), t, 1., x.nodes()))
        for i, (zz, p) in enumerate(zip(Z, pos)):
            v = at - p; y = np.arctan2(-v[0], v[1]); j = 0
            if done: p, j = hurl(p, -v, t - tb, 330 + 40 * np.sin(i * 3), 360); so += body(zz, trs(p, rotz(y) @ tilt(-j)))   # (they were dragged in face first: over backwards, away)
            else: j = .20 * np.clip((q - .35) * 3, 0, 1) if q > .35 else 0; so += body(zz, trs(p + [0, 0, 0], rotz(y) @ tilt(j + .03 * np.sin(t * 9 + i))))
            sh.append((p[0], p[1], 34 + 30 * abs(j) * done, .75 * max(.2, 1 - p[2] / 120)))
        reel.add(label(sc.frame(so, fx, P, li, sk, t, sh), 'Void Rift', 'a tear in the air: drags the dead in, then blows them apart'))
    reel.end()


def burst():
    wr, ve, ht_, gd, stn = (Model(n) for n in ('javelin_wraith', 'javelin_veil', 'jav_hit', 'jav_ground', 'stone_burst')); reel = Reel('burst'); Z = [zombie(35, 1), zombie(20, 2), zombie(45, 3)]
    sc = Scene((-190, -40, 150), (12, 540, 90), 42); hit = np.array([0., 520, 0]); st = [hit + [0, 26, 0], np.array([-165., 610, 0]), np.array([180., 640, 0])]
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
        P = Parts(3); t = 0.; y0 = -20.; v = 2600.; th = .3 + (hit[1] - y0 - 60) / v; sub = 3; dt = speed / FPS / sub; done = False; ev = []; S = None; G = np.array([.3, .66, .92])
        while t < th + (1.9 if speed == 1 else 1.0):
            for _ in range(sub):
                t += dt; P.step(dt); S and S.step(dt)
                if t >= th and not done: done = True; once(P, 'javelin_burst', trs(hit + [0, -10, 60]), .7); once(P, 'jav_dust', trs(hit)); S = Stones(hit, 260, 9); ev.append((t, .040, 5)); reel.snd(f'jav_ghost_{1 if speed == 1 else 2}', 1.)
            if not reel.need(): reel.add(None); continue
            so, fx, li, sh = [], [], [], []; a = t - th
            for i, (zz, p) in enumerate(zip(Z, st)):
                y = rotz(np.pi + .2 * i); j = 0
                if a > .02 * i: q = p - hit if i else np.array([0, 1., 0]); p, j = hurl(p, q, a - .02 * i, (330, 170, 150)[i], (330, 260, 250)[i])
                so += body(zz, trs(p, y @ tilt(j))) if False else body(zz, trs(p, y @ tilt(-j))); sh.append((p[0], p[1], 34 + 30 * abs(j), .75 * max(.2, 1 - p[2] / 120)))
            if .3 < t < th: so += [(va, tx, (1.5, 1.5, 1.5), trs([0, y0 + v * (t - .3), 96], facing(np.array([0, 1., 0.]))), .6) for va, tx in jv]; li.append((np.array([0, y0 + v * (t - .3), 100]), G * 1.2))
            if a >= 0:
                g = grown(a, 0, .26, .35, 1.45)
                if g: fx.append((ht_, trs(hit + [0, -12, 50], None, g[0]), t, g[1], None)); li.append((hit + [0, -50, 80], G * 14 * g[1]))
                g = grown(a, 0, 1.25, .30, 1.35)
                if g: fx.append((wr, trs(hit + [0, -6, 30], None, g[0]), t, g[1] ** .8, None)); li.append((hit + [0, 0, 90], G * 3.0 * g[1] ** 2))
                g = grown(a, 0, 1.0, .35, 2.25)
                if g: fx.append((ve, trs(hit, None, g[0]) @ np.diag([1, 1, .75, 1]), t, g[1] * .8, None))
                e = 1 - (1 - np.clip(a / .14, 0, 1)) ** 3; c = np.clip((a - 1.2) / .6, 0, 1)
                if c < 1: fx.append((gd, trs(hit, None, (.05 + .95 * e) * (1 - c * c * .98)), t, np.exp(-a * 1.3) * (1 - c), None))
                if S and S.t < 2.2: fx.append((stn, np.eye(4), t, 1., S.nodes()))
            if speed < 1: an = np.radians(-109 + 48 * np.clip((t - th) / 1.0, 0, 1)); sc.look((hit[0] + 592 * np.cos(an), hit[1] + 592 * np.sin(an), 150), (12, 540, 90))
            reel.add(label(sc.frame(so, fx, P, li, kick(ev, t), t, sh), 'Spectral Javelin - where it strikes', f'ghosts torn loose, the ground split, {cap}'))
    reel.end()


HITS = float(os.environ.get('HITS', 1.0))
if __name__ == '__main__': {'serpent': serpent, 'rift': rift, 'burst': burst}[sys.argv[1]]()
