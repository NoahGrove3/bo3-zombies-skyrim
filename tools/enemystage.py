"""the enemies' film stage: the lit, shadowed bodies (armview), and over them what glows, burns, smokes and bleeds. 1920 x 1080, 60 fps."""
import numpy as np, cv2, moderngl, subprocess
import armview as A
from enemy import W, ROOT
C = A.C
FL = C.program(vertex_shader='''#version 330
uniform mat4 VP; uniform vec3 eye; in vec2 q; in vec3 a, c; in float s, al, fr, ro; in float tall; out vec2 t; out vec4 k; out float z; flat out float F; out vec4 sp;
void main(){ vec3 d=normalize(a-eye), x=normalize(cross(d,vec3(0,0,1))), y=cross(x,d); vec2 p=vec2(q.x,q.y*tall); p=vec2(p.x*cos(ro)-p.y*sin(ro), p.x*sin(ro)+p.y*cos(ro)); vec3 w=a+(x*p.x+y*p.y)*s; t=q*.5+.5; k=vec4(c,al); F=fr; z=w.z; gl_Position=VP*vec4(w,1); sp=gl_Position; }''', fragment_shader='''#version 330
uniform sampler2D tex, dep; uniform vec2 grid, res; uniform int mode; uniform mat4 iP; in vec2 t; in vec4 k; in float z; flat in float F; in vec4 sp; out vec4 o;
vec4 cell(float f){ f=mod(floor(f),grid.x*grid.y); vec2 u=clamp(t,.006,.994); u.y=1.-u.y; return texture(tex,(vec2(mod(f,grid.x),floor(f/grid.x))+u)/grid); }
void main(){ vec4 s=mix(cell(F),cell(F+1.),fract(F)); vec2 e=t*2.-1.; float g=smoothstep(-3.,12.,z);
 if(mode==0) o=vec4(s.rgb*s.rgb*k.rgb*k.a*g*1.6+s.rgb*k.rgb*k.a*g*.25,0);
 else if(mode==1){ float a=s.a*k.a*smoothstep(1.,.6,length(e))*g; o=vec4(k.rgb*(.35+1.1*s.r)*a,a); }
 else if(mode==3){ float v=s.r*s.a; vec3 h=vec3(1.,.30,.045)*smoothstep(.02,.45,v)*.75+vec3(1.,.58,.16)*smoothstep(.35,.95,v)*.9; o=vec4(h*k.rgb*k.a*g,0); }
 else { float r=dot(e,e); if(r>1.) discard; o=vec4(k.rgb*k.a*(pow(1.-r,2.)*.8+pow(1.-r,8.)),0); } }''')
def sheet(p): a = cv2.cvtColor(cv2.imread(str(p), -1), cv2.COLOR_BGRA2RGBA); t = C.texture(a.shape[1::-1], 4, np.ascontiguousarray(a).tobytes()); t.build_mipmaps(); t.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR); return t
TONGUE = sheet(ROOT / 'build/blendfx/fire_sheet.png')
FIRE, SMOKE = sheet(ROOT / 'build/magefire/mage_billow.png'), sheet(ROOT / 'build/blendfx/smoke_sheet.png')
Q = C.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], 'f4').tobytes())
def lights(L):
    L = L[:6]; A.P['nl'] = len(L); A.P['lp'] = [tuple(map(float, x[0])) for x in L] + [(0, 0, 0)] * (6 - len(L)); A.P['lc'] = [tuple(map(float, x[1])) for x in L] + [(0, 0, 0)] * (6 - len(L))
def pulse(k): A.P['gcol'] = (k, k, k)
_f = {}
def frame(S, cam, res, bg, expo=.86, smoke=None, fire=None, motes=None, bloom=.0, tongues=None):
    """bodies, then smoke, flame and sparks; arrays of x y z, r g b, size, alpha, frame, turn, tall"""
    im = A.view(S, res=res, bg=bg, expo=expo, **cam); y, q = np.radians(cam.get('yaw', 0)), np.radians(cam.get('pitch', 0)); at = np.array(cam['at'], float); e = at + cam['dist'] * np.array([np.sin(y) * np.cos(q), np.cos(y) * np.cos(q), np.sin(q)]); VP = A.persp(cam['fov'], res[0] / res[1]) @ A.look(e, at)
    if all(x is None or not len(x) for x in (smoke, fire, motes, tongues)): return im
    F, R = A.fbo(*res); F.use(); F.depth_mask = False; C.enable(moderngl.BLEND); FL['VP'].write(VP.T.astype('f4').tobytes()); FL['eye'] = tuple(e); FL['tex'] = 0
    for arr, mode, tx, gr, bl in ((smoke, 1, SMOKE, (4, 4), (moderngl.ONE, moderngl.ONE_MINUS_SRC_ALPHA)), (tongues, 3, TONGUE, (8, 4), (moderngl.ONE, moderngl.ONE_MINUS_SRC_COLOR)), (fire, 0, FIRE, (8, 4), (moderngl.ONE, moderngl.ONE_MINUS_SRC_COLOR)), (motes, 2, FIRE, (8, 4), (moderngl.ONE, moderngl.ONE))):
        if arr is None or not len(arr): continue
        arr = np.asarray(arr, 'f4'); arr = arr[np.argsort(-np.linalg.norm(arr[:, :3] - e, axis=1))]; C.blend_func = bl; tx.use(0); FL['mode'] = mode; FL['grid'] = gr; b = C.buffer(arr.tobytes()); va = C.vertex_array(FL, [(Q, '2f', 'q'), (b, '3f 3f 1f 1f 1f 1f 1f /i', 'a', 'c', 's', 'al', 'fr', 'ro', 'tall')]); va.render(moderngl.TRIANGLE_STRIP, instances=len(arr)); va.release(); b.release()
    C.disable(moderngl.BLEND); F.depth_mask = True; C.copy_framebuffer(R, F); im = np.frombuffer(R.read(components=3), np.uint8).reshape(res[1], res[0], 3)[::-1, :, ::-1]
    if bloom: s = cv2.resize(cv2.subtract(im, (150, 150, 150, 0)), (res[0] // 4, res[1] // 4), interpolation=cv2.INTER_AREA); im = cv2.add(im, cv2.resize(cv2.addWeighted(cv2.GaussianBlur(s, (0, 0), 3), bloom, cv2.GaussianBlur(s, (0, 0), 12), bloom * .7, 0), res))
    return im
class Bits:
    """many small moving things"""
    def __init__(s, seed=1): s.r = np.random.default_rng(seed); s.d = np.zeros((0, 16), 'f4')      # p3 v3 c3 size life age frame turn spin tall
    def add(s, p, v, c, size, life, fr=None, tall=1., spin=0.):
        n = len(p); g = lambda x: np.broadcast_to(np.asarray(x, 'f4').reshape(-1, 1) if np.ndim(x) == 1 and len(x) == n else np.asarray(x, 'f4'), (n, 1)); s.d = np.vstack([s.d, np.c_[p, v, np.broadcast_to(np.asarray(c, 'f4'), (n, 3)), g(size), g(life), np.zeros((n, 1)), s.r.uniform(0, 32, (n, 1)) if fr is None else g(fr), s.r.uniform(-.5, .5, (n, 1)), g(spin), g(tall)].astype('f4')])
    def step(s, dt, grav=0., drag=0., turb=0.):
        d = s.d
        if not len(d): return
        d[:, 3:6] *= max(0, 1 - drag * dt); d[:, 5] += grav * dt
        if turb: d[:, 3:6] += s.r.normal(0, turb * dt ** .5, (len(d), 3))
        d[:, :3] += d[:, 3:6] * dt; d[:, 11] += dt; d[:, 13] += d[:, 14] * dt; s.d = d[d[:, 11] < d[:, 10]]
    def arr(s, grow=(1, 1), fps=24., al=1., fin=.1, fout=.5):
        d = s.d; f = d[:, 11] / d[:, 10]; a = np.clip(f / fin, 0, 1) * np.clip((1 - f) / fout, 0, 1) * al; return np.c_[d[:, :3], d[:, 6:9], d[:, 9] * (grow[0] + (grow[1] - grow[0]) * f), a, d[:, 12] + d[:, 11] * fps, d[:, 13], d[:, 15]]
class Blood:
    """old thick blood: drops that stretch as they fly, land and stay on the ground"""
    N = 1800
    def __init__(s, floor, seed=2):
        s.r = np.random.default_rng(seed); s.p = np.zeros((0, 8)); s.fl = floor; t, p = np.meshgrid(np.linspace(0, np.pi, 5), np.linspace(0, 2 * np.pi, 7)[:-1], indexing='ij'); s.u = np.stack([np.sin(t) * np.cos(p), np.sin(t) * np.sin(p), np.cos(t)], -1).reshape(-1, 3); i = np.arange(30).reshape(5, 6); j = np.roll(i, -1, 1); f = np.vstack([np.c_[i[:-1].ravel(), i[1:].ravel(), j[:-1].ravel()], np.c_[j[:-1].ravel(), i[1:].ravel(), j[1:].ravel()]]); s.k = 30
        F = (f[None] + np.arange(s.N)[:, None, None] * 30).reshape(-1, 3); s.S = A.Shape(np.zeros((s.N * 30, 3)) - 999, F, np.zeros((s.N * 30, 2)) + .5, np.dstack([np.full((4, 4), c, np.uint8) for c in (60, 7, 7, 165)]), rough=1.6, N=np.tile(s.u, (s.N, 1))); s.splats = []
    def spray(s, p, v, n, size=(.12, .55), spread=.25):
        q = np.repeat(np.atleast_2d(p), n, 0) if np.ndim(p) == 1 else p[s.r.integers(0, len(p), n)]; sp = np.linalg.norm(v); V = np.asarray(v) * s.r.uniform(.25, 1.25, (n, 1)) + s.r.normal(0, sp * spread + 1, (n, 3)); s.p = np.vstack([s.p, np.c_[q, V, size[0] + (size[1] - size[0]) * s.r.random(n) ** 2.6, np.zeros(n)]])[-s.N:]
    def step(s, dt):
        s.p[:, 5] -= 690 * dt; s.p[:, 3:6] *= 1 - .25 * dt; s.p[:, :3] += s.p[:, 3:6] * dt; hit = s.p[:, 2] < .1
        for x in s.p[hit]: s.fl.splat(x[0], x[1], x[6] * s.r.uniform(1.8, 5.), x[3:5])
        s.p = s.p[~hit]
    def draw(s):
        n = len(s.p); V = np.full((s.N, 30, 3), -999., 'f4')
        if n: v = s.p[:, 3:6]; L = np.linalg.norm(v, axis=1); d = v / (L[:, None] + 1e-6); r = s.p[:, 6]; st = np.clip(L * .020 * (.4 + 1.2 * ((r * 977) % 1)), 1, 11.); a = s.u @ np.ones(3); al = d @ s.u.T; V[:n] = s.p[:, None, :3] + r[:, None, None] * (s.u[None] + (al * (st - 1)[:, None])[..., None] * d[:, None])
        s.S.b.write(np.hstack([V.reshape(-1, 3), np.tile(s.u, (s.N, 1)).astype('f4'), np.full((s.N * 30, 2), .5, 'f4')]).astype('f4').tobytes())
class Floor:
    """the ground, near ground sharper; what bleeds, burns and lies on it stays"""
    def __init__(s, R=620, n=2048):
        import enemyfilm as FF
        s.tone = (38, 6, 5); s.S = FF.floor(R, n); s.y = 0.; s.D = 170.; s.n = 1536; s.a = np.zeros((s.n, s.n), 'f4'); s.c = np.zeros((s.n, s.n), 'f4'); D = s.D; V = np.array([[-D, -D, .06], [D, -D, .06], [D, D, .06], [-D, D, .06]], float); s.V = V; s.tex = C.texture((s.n, s.n), 4, np.zeros((s.n, s.n, 4), np.uint8).tobytes()); s.dirty = False; s.r = np.random.default_rng(4); s.T = None
    def splat(s, x, y, r, v=(0, 0)):
        k = s.n / 2 / s.D; q = np.hypot(*v); a = np.degrees(np.arctan2(v[1], v[0])); e = 1 + min(q / 160, 1.6); c = (int((x + s.D) * k * 16), int((y + s.D) * k * 16)); cv2.ellipse(s.a, c, (int(r * k * e * 16), int(r * k * 16)), a, 0, 360, 1., -1, cv2.LINE_AA, 4); s.dirty = True
    def pool(s, x, y, r):
        k = s.n / 2 / s.D; t = np.linspace(0, 2 * np.pi, 40, endpoint=False); g = np.random.default_rng(int(abs(x) * 7 + abs(y) * 3) % 999); w = 1 + sum(g.uniform(-.16, .16) * np.sin(m * t + g.uniform(0, 6)) for m in (2, 3, 5, 7)); P = np.c_[(x + r * w * np.cos(t) + s.D) * k, (y + r * w * np.sin(t) + s.D) * k]; cv2.fillPoly(s.a, [(P * 16).astype(np.int32)], 1., cv2.LINE_AA, 4); s.dirty = True
    def char(s, x, y, r): k = s.n / 2 / s.D; yy, xx = np.mgrid[0:s.n, 0:s.n]; d = np.hypot(xx / k - s.D - x, yy / k - s.D - y) / r; nz = cv2.resize(s.r.random((40, 40)).astype('f4'), (s.n, s.n), interpolation=2); s.c = np.maximum(s.c, np.clip(1.25 - d + .5 * (nz - .5), 0, 1).astype('f4')); s.dirty = True
    def shapes(s):
        if s.dirty:
            a = np.clip(cv2.GaussianBlur(s.a, (0, 0), .8), 0, 1); rgb = np.empty((s.n, s.n, 4), np.uint8); base = s.base(); k = a[..., None]; c = np.clip(s.c, 0, 1)[..., None] * .86; o = base * (1 - c) + np.array([13, 12, 12]) * c; o = o * (1 - .90 * k) + np.array(s.tone) * (.90 * k) * (1 if s.tone[0] > s.tone[1] else .55 + .9 * s.mur()[..., None]); rgb[..., :3] = np.clip(o, 0, 255); rgb[..., 3] = np.where(a > .4, 150, np.where((a > .02) | (s.c > .02), 255, 0))
            if s.T is None: s.T = A.Shape(s.V, np.array([[0, 1, 2], [0, 2, 3]]), np.array([[0, 0], [1, 0], [1, 1], [0, 1.]]), rgb.copy(), rough=.05)
            else: s.T.t.write(rgb.tobytes()); s.T.t.build_mipmaps()
            s.dirty = False
        return [s.S] + ([s.T] if s.T else [])
    def mur(s):
        if not hasattr(s, '_m'): r = np.random.default_rng(2); s._m = np.clip(sum(cv2.resize(r.random((k, k)).astype('f4'), (s.n, s.n), interpolation=2) * w for k, w in ((60, .5), (160, .3), (420, .2))) * 2 - .5, 0, 1)
        return s._m
    def base(s):
        if not hasattr(s, '_b'): g = s.S.gtex; k = 620 / 130.; n = g.shape[0]; u = ((np.linspace(-s.D, s.D, s.n) / 620 * k) % 1 * n).astype('f4'); s._b = cv2.remap(g, *np.meshgrid(u, u), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP).astype('f4')
        return s._b
class Film:
    def __init__(s, path, res=(1920, 1080)): s.res = res; s.p = str(path); s.ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '%dx%d' % res, '-r', '60', '-i', '-', '-c:v', 'libx264', '-crf', '15', '-preset', 'fast', '-pix_fmt', 'yuv420p', s.p], stdin=subprocess.PIPE); g = np.hypot(*np.meshgrid(np.linspace(-1, 1, res[0]), np.linspace(-1, 1, res[1]))); s.v = (1 - .34 * np.clip(g - .5, 0, 1) ** 1.5)[..., None].astype('f4')
    def put(s, im, k=1., cap=None):
        im = im.astype('f4') * s.v
        if cap is not None: im = im * (1 - cap) + cap * np.array([205, 214, 218], 'f4')
        s.ff.stdin.write(np.clip(im * k, 0, 255).astype(np.uint8).tobytes())
    def end(s): s.ff.stdin.close(); s.ff.wait()
def caption(t, res=(1920, 1080), sub=''):
    from PIL import Image, ImageDraw, ImageFont
    f = next(ROOT.glob('assets/fonts/Cinzel*egular*')); o = Image.new('L', res); d = ImageDraw.Draw(o); d.text((64, res[1] - 112), t, font=ImageFont.truetype(str(f), 40), fill=215); d.text((66, res[1] - 60), sub, font=ImageFont.truetype(str(f), 22), fill=150); return np.array(o)[..., None].astype('f4') / 255
