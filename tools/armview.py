"""a plain lit look at armour as it is worn (mannequin turntables for Noah's approval): textured, normal-mapped, shadowed shapes on the CPU's OpenGL.
Each shape: dict(V, F, UV, tex HxWx3/4 uint8, nrm HxWx3 uint8 or None, glow HxWx3 or None, rough 0-1, tint). `view(shapes, yaw, ...)` -> BGR uint8."""
import numpy as np, cv2, moderngl
C = moderngl.create_standalone_context(backend='egl'); C.gc_mode = 'auto'
VS = '''#version 330
uniform mat4 VP; in vec3 p, n; in vec2 uv; out vec3 w, m; out vec2 t; void main(){ w=p; m=n; t=uv; gl_Position=VP*vec4(p,1); }'''
FS = '''#version 330
uniform sampler2D tex, nt, gt; uniform sampler2DShadow sm; uniform mat4 LP; uniform int un, ug; uniform vec3 eye, tint, gcol; uniform float rough, expo; uniform vec4 fog; uniform int nl; uniform vec3 lp[6], lc[6]; in vec3 w, m; in vec2 t; out vec4 o;
float shade(){ vec4 q=LP*vec4(w+normalize(m)*.35,1); vec3 s=q.xyz/q.w*.5+.5; if(s.x<0.||s.y<0.||s.x>1.||s.y>1.) return 1.; float a=0.; for(int i=-2;i<=2;i++) for(int j=-2;j<=2;j++) a+=texture(sm,vec3(s.xy+vec2(i,j)*.0007,s.z-.0012)); return a/25.; }
void main(){ vec4 c=texture(tex,t); if(c.a<.5) discard; vec3 n=normalize(m), v=normalize(eye-w); if(!gl_FrontFacing) n=-n;
 if(un==1){ vec3 q=texture(nt,t).rgb*2.-1.; vec3 a=dFdx(w), b=dFdy(w); vec2 d=dFdx(t), e=dFdy(t); vec3 T=a*e.y-b*d.y; if(dot(T,T)>1e-14){ T=normalize(T-n*dot(n,T)); if(d.x*e.y-d.y*e.x<0.) T=-T; vec3 B=cross(n,T); n=normalize(T*q.x-B*q.y+n*max(q.z,.2)); } }
 vec3 d=pow(c.rgb,vec3(2.2))*tint; float sh=shade(); vec3 r=d*(.34+.22*n.z);
 vec3 L1=normalize(vec3(-.55,.75,.75)), L2=normalize(vec3(.9,.2,.25)), L3=normalize(vec3(.1,-.9,.5));
 r+=d*1.7*max(dot(n,L1),0.)*sh+d*.45*max(dot(n,L2),0.)*vec3(.75,.85,1.)+d*.7*max(dot(n,L3),0.)*vec3(.8,.88,1.);
 float sp=rough+ (c.a<.995? (1.-c.a)*4.2 : 0.); r+=sp*(pow(max(dot(n,normalize(L1+v)),0.),28.)*.30*sh+pow(max(dot(n,normalize(L2+v)),0.),22.)*.12+pow(max(dot(n,normalize(L3+v)),0.),22.)*.12)*(.25+3.*d);
 for(int i=0;i<nl;i++){ vec3 q=lp[i]-w; float g=length(q); r+=d*lc[i]*max(dot(n,q/g)*.75+.25,0.)/(1.+g*g/3600.); }
 if(ug==1) r+=texture(gt,t).rgb*gcol; r*=expo; vec3 z=pow(r/(1.+.35*r),vec3(1./2.2)); if(fog.a>0.) z=mix(z,fog.rgb,smoothstep(.25,1.,length(w.xy)/fog.a)); o=vec4(z,1); }'''
P = C.program(vertex_shader=VS, fragment_shader=FS)
SP = C.program(vertex_shader='#version 330\nuniform mat4 VP; in vec3 p; in vec2 uv; out vec2 t; void main(){ t=uv; gl_Position=VP*vec4(p,1); }', fragment_shader='#version 330\nuniform sampler2D tex; in vec2 t; void main(){ if(texture(tex,t).a<.5) discard; }')
SMT = C.depth_texture((2048, 2048)); SMT.compare_func = '<='; SFB = C.framebuffer(depth_attachment=SMT)
_fb = {}
def fbo(w, h):
    if (w, h) not in _fb: _fb[w, h] = (C.framebuffer([C.renderbuffer((w, h), 4, samples=4)], C.depth_renderbuffer((w, h), samples=4)), C.framebuffer([C.renderbuffer((w, h), 4)]))
    return _fb[w, h]
def look(e, a, up=(0, 0, 1)):
    f = np.array(a, float) - e; f /= np.linalg.norm(f); s = np.cross(f, up); s /= np.linalg.norm(s); u = np.cross(s, f); M = np.eye(4); M[0, :3], M[1, :3], M[2, :3] = s, u, -f; M[:3, 3] = -M[:3, :3] @ np.array(e, float); return M
def persp(fov, asp, n=5., f=2000.): t = 1 / np.tan(np.radians(fov) / 2); return np.array([[t / asp, 0, 0, 0], [0, t, 0, 0], [0, 0, (f + n) / (n - f), 2 * f * n / (n - f)], [0, 0, -1, 0]])
def ortho(h, asp, n=-500., f=500.): return np.array([[1 / (h * asp), 0, 0, 0], [0, 1 / h, 0, 0], [0, 0, -2 / (f - n), -(f + n) / (f - n)], [0, 0, 0, 1]])
def normals(V, F):
    n = np.zeros_like(V); fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    for c in range(3): np.add.at(n, F[:, c], fn)
    return n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-12)
_t = {}
def tx(a):
    if id(a) not in _t: _t[id(a)] = (_tx(a), a)      # (the sheets are shared between the shapes)
    return _t[id(a)][0]
def _tx(a):
    a = np.asarray(a); a = np.dstack([a, np.full(a.shape[:2], 255, np.uint8)]) if a.shape[2] == 3 else a
    t = C.texture(a.shape[1::-1], 4, np.ascontiguousarray(a).tobytes()); t.build_mipmaps(); t.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR); t.anisotropy = 8.; return t
class Shape:
    def __init__(s, V, F, UV, tex, nrm=None, glow=None, rough=.5, tint=(1, 1, 1), N=None):
        N = normals(V, F) if N is None else N
        s.b = C.buffer(np.hstack([V, N, UV]).astype('f4').tobytes()); i = C.buffer(np.asarray(F, 'i4').tobytes())
        s.va = C.vertex_array(P, [(s.b, '3f 3f 2f', 'p', 'n', 'uv')], i); s.ga = C.vertex_array(GP, [(s.b, '3f 12x 2f', 'p', 'uv')], i); s.sa = C.vertex_array(SP, [(s.b, '3f 12x 2f', 'p', 'uv')], i)
        s.t, s.n, s.g = tx(tex), None if nrm is None else tx(nrm), None if glow is None else tx(glow); s.rough, s.tint, s.on, s.gc = rough, tint, True, (1, 1, 1)
def view(S, yaw=0., res=(900, 1600), at=(0, 0, 64), dist=330., fov=26., pitch=0., bg=(168, 168, 168), expo=1.0, orth=None, cam=False):
    """yaw 0 = the front (Skyrim's people face +y)"""
    y, q = np.radians(yaw), np.radians(pitch); e = np.array(at) + dist * np.array([np.sin(y) * np.cos(q), np.cos(y) * np.cos(q), np.sin(q)])
    asp = res[0] / res[1]; VP = (ortho(orth, asp) if orth else persp(fov, asp)) @ look(e, at)
    L = np.array([-.55, .75, .75]); L /= np.linalg.norm(L); LP = ortho(85, 1, 50, 700) @ look(np.array([0, 0, 62]) + L * 350, (0, 0, 62))
    C.disable(moderngl.CULL_FACE); C.enable(moderngl.DEPTH_TEST); SFB.use(); SFB.clear(depth=1.); SP['VP'].write(LP.T.astype('f4').tobytes()); SP['tex'] = 0
    for s in S:
        if s.on: s.t.use(0); s.sa.render()
    F, R = fbo(*res); F.use(); F.clear(*[c / 255 for c in bg], 1.); P['VP'].write(VP.T.astype('f4').tobytes()); P['LP'].write(LP.T.astype('f4').tobytes()); P['eye'] = tuple(e); P['expo'] = expo
    P['tex'], P['nt'], P['gt'], P['sm'] = 0, 1, 2, 3; SMT.use(3)
    for s in S:
        if not s.on: continue
        s.t.use(0); P['un'] = int(s.n is not None); P['ug'] = 0
        if s.n: s.n.use(1)
        if s.g: s.g.use(2)
        P['rough'], P['tint'], P['gcol'] = s.rough, tuple(s.tint), tuple(s.gc); s.va.render()
    if cam: return VP, e
    C.copy_framebuffer(R, F); return np.frombuffer(R.read(components=3), np.uint8).reshape(res[1], res[0], 3)[::-1, :, ::-1]
GP = C.program(vertex_shader=VS, fragment_shader='#version 330\nuniform sampler2D tex, gt; uniform vec3 gcol; in vec3 w, m; in vec2 t; out vec4 o; void main(){ if(texture(tex,t).a<.5) discard; o=vec4(texture(gt,t).rgb*gcol,1); }')
SP2 = C.program(vertex_shader='''#version 330
uniform mat4 VP; uniform vec3 eye; in vec2 q; in vec3 a; in vec4 k; out vec2 t; out float A; flat out float F; void main(){ vec3 d=normalize(a-eye), x=normalize(cross(d,vec3(0,0,1))), y=cross(x,d); float c=cos(k.w), s=sin(k.w); vec2 p=mat2(c,s,-s,c)*q*k.x; t=q*.5+.5; A=k.y; F=k.z; gl_Position=VP*vec4(a+x*p.x+y*p.y,1); }''', fragment_shader='''#version 330
uniform sampler2D tex; uniform vec3 col; in vec2 t; in float A; flat in float F; out vec4 o; vec4 cell(float f){ f=mod(floor(f),16.); return texture(tex,(vec2(mod(f,4.),floor(f/4.))+clamp(t,.01,.99))/4.); }
void main(){ vec4 s=mix(cell(F),cell(F+1.),fract(F)); vec2 e=t*2.-1.; float a=s.a*A*smoothstep(1.,.6,length(e)); o=vec4(col*(.35+s.r*1.3),a); }''')
_q = C.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], 'f4').tobytes())
def over(S, VP, eye, res, glow=(0, 0, 0), smoke=None, sheet=None, col=(.045, .05, .062)):
    """on the frame just drawn: -> (the smoked picture, the glow alone)"""
    F, R = fbo(*res); F.use()
    if smoke is not None and len(smoke):
        C.enable(moderngl.BLEND); C.blend_func = moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA; F.depth_mask = False; b = C.buffer(np.asarray(smoke, 'f4').tobytes()); va = C.vertex_array(SP2, [(_q, '2f', 'q'), (b, '3f 4f/i', 'a', 'k')]) if 0 else C.vertex_array(SP2, [(_q, '2f', 'q'), (b, '3f 4f /i', 'a', 'k')])
        SP2['VP'].write(VP.T.astype('f4').tobytes()); SP2['eye'] = tuple(eye); SP2['col'] = col; SP2['tex'] = 0; tx(sheet).use(0); va.render(moderngl.TRIANGLE_STRIP, instances=len(smoke)); C.disable(moderngl.BLEND); F.depth_mask = True; va.release(); b.release()
    C.copy_framebuffer(R, F); im = np.frombuffer(R.read(components=3), np.uint8).reshape(res[1], res[0], 3)[::-1, :, ::-1].copy()
    if max(glow) <= 0: return im, None
    F.color_mask = (True,) * 4; C.clear if 0 else None; F.use(); F.depth_mask = False; F.clear(0, 0, 0, 1) if 0 else None
    Q = C.framebuffer(F.color_attachments, F.depth_attachment); C.depth_func = '<='; import OpenGL.GL as gl; gl.glClearColor(0, 0, 0, 1); gl.glClear(gl.GL_COLOR_BUFFER_BIT); GP['VP'].write(VP.T.astype('f4').tobytes()); GP['tex'], GP['gt'] = 0, 2
    for s in S:
        if s.g is None or not s.on: continue
        s.t.use(0); s.g.use(2); GP['gcol'] = tuple(glow); s.ga.render()
    F.depth_mask = True; C.depth_func = '<'; C.copy_framebuffer(R, F); return im, np.frombuffer(R.read(components=3), np.uint8).reshape(res[1], res[0], 3)[::-1, :, ::-1].copy()
def obj(path):
    """tools/modelconv/shapeobj's file: {shape: (V, F, UV)}"""
    out, cur, V, F, U, b = {}, None, [], [], [], 0
    def fl():
        if cur: out[cur] = (np.array(V, float), np.array(F, int), np.array(U, float))
    for l in open(path):
        if l.startswith('usemtl'): fl(); cur = l[7:].strip(); b += len(V); V, F, U = [], [], []
        elif l.startswith('v '): V.append([float(x) for x in l.split()[1:4]])
        elif l.startswith('vt'): U.append([float(x) for x in l.split()[1:3]])
        elif l.startswith('f '): F.append([int(x.split('/')[0]) - 1 - b for x in l.split()[1:4]])
    fl(); return out
