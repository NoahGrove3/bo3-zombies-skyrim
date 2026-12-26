"""(Noah, Dec 25, 12A 14A) the Pillar of Time, a carving of our own: an hourglass of black stone, cracked and asleep until the Echo falls; then light climbs its cracks, its pieces lift
and turn in rings round a stream of lit sand, and the best Endless night stands carved in its foot.
    python3 tools/timepillar.py          build/pillar/pillar.mp4      (STILL=2,6.5 for frames only)"""
import math, os, pathlib, subprocess, sys, wave
import numpy as np, moderngl, cv2
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, str(pathlib.Path(__file__).parent)); import armview as A, aura as U
from aura import C, NO, LIT, WORLD, POST, THR, bt
from skimage.measure import marching_cubes
from scipy.interpolate import PchipInterpolator
O = U.ROOT / 'build/pillar'; O.mkdir(exist_ok=True); WD, HT, FPS, SS = 1280, 720, 60, 2; END = 19.; BLUE = np.array([.20, .52, 1.]); sm = lambda x: (lambda q: q * q * (3 - 2 * q))(np.clip(x, 0, 1)); BEST = 41
Z0, Z1 = 24., 250.; PZ = np.array([24, 30, 44, 74, 110, 137, 164, 200, 228, 243, 250.]); PR = np.array([33, 33.5, 30, 22.5, 15.5, 13.4, 15.5, 23.5, 31.5, 35, 34.])
prof = PchipInterpolator(PZ, PR); RINGS = 8
def vnoise(P, s, seed):
    """smooth noise on the points, -1..1"""
    r = np.random.default_rng(seed).uniform(-1, 1, (32, 32, 32)).astype('f4'); from scipy.ndimage import map_coordinates; return map_coordinates(r, (P / s).reshape(-1, 3).T, order=1, mode='grid-wrap').reshape(P.shape[:-1])
def stone(P):
    z = P[..., 2]; r = np.hypot(P[..., 0], P[..., 1]); a = np.arctan2(P[..., 1], P[..., 0]); R = prof(np.clip(z, Z0, Z1)); fl = np.abs(((a / (2 * np.pi) * 12) % 1) - .5) * 2; band = np.ones_like(z)
    for b in BANDS: band *= 1 - np.exp(-((z - b) / 9.5) ** 4)
    R = R - 1.5 * np.clip(1 - fl * 1.8, 0, 1) ** 1.0 * band - .9 * sum(np.exp(-((z - b - s) / 1.3) ** 2) for b in BANDS for s in (-10.5, 10.5)); d = (r - R) * .86; d = np.maximum(d, np.maximum(Z0 - z, z - Z1)); return d + .55 * vnoise(P, 6., 1) + .9 * vnoise(P, 21., 2)
BANDS = [50., 96., 178., 222.]
def seeds():
    r = np.random.default_rng(11); S = []; ring = []; zs = np.linspace(Z0 + 14, Z1 - 13, RINGS)
    for k, z in enumerate(zs):
        m = 4 if prof(z) > 22 else 3
        for j in range(m): a = (j + .5 * (k % 2) + r.uniform(-.13, .13)) * 2 * np.pi / m; q = float(prof(z)) * .62; S.append([q * np.cos(a), q * np.sin(a), z + r.uniform(-5, 5)]); ring.append(k)
    return np.array(S), np.array(ring)
def pieces():
    f = O / 'pieces.npz'
    if f.exists() and not os.environ.get('CUT'): d = np.load(f); return [(d[f'v{i}'], d[f'f{i}']) for i in range(int(d['n']))], d['ring']
    S, ring = seeds(); h = .9; g = [np.arange(-38, 38.1, h), np.arange(-38, 38.1, h), np.arange(Z0 - 3, Z1 + 3, h)]; P = np.stack(np.meshgrid(*g, indexing='ij'), -1).astype('f4'); D = stone(P).astype('f4'); Q = P + 2.6 * np.stack([vnoise(P, 9., 5 + i) for i in range(3)], -1) + 1.0 * np.stack([vnoise(P, 3.2, 8 + i) for i in range(3)], -1); L = [((Q - s.astype('f4')) ** 2).sum(-1) for s in S]; o = []; rg = []
    for i in range(len(S)):
        d = D.copy()
        for j in range(len(S)):
            if j != i and np.linalg.norm(S[i] - S[j]) < 75: d = np.maximum(d, (L[i] - L[j]) / (2 * np.linalg.norm(S[i] - S[j])) + .34)
        v, fc, _, _ = marching_cubes(d, 0., spacing=(h, h, h)); v += [g[0][0], g[1][0], g[2][0]]; import trimesh; m = trimesh.Trimesh(v, fc, process=False); c = max(m.split(only_watertight=False), key=lambda q: len(q.faces)); o.append((np.asarray(c.vertices), np.asarray(c.faces))); rg.append(ring[i])
    np.savez(f, n=len(o), ring=np.array(rg), **{f'v{i}': a for i, (a, _) in enumerate(o)}, **{f'f{i}': b for i, (_, b) in enumerate(o)}); print('cut into', len(o), sum(len(b) for _, b in o), 'faces'); return o, np.array(rg)
def runes():
    """four bands of cut signs (straight chisel strokes, our own), and the foot's number; -> depth 0..1 over (angle, height)"""
    w, h = 4096, 2048; im = Image.new('L', (w, h)); d = ImageDraw.Draw(im); r = np.random.default_rng(29); y = lambda z: h - 1 - (z / 256.) * h
    for b in BANDS:
        n = max(9, round(2 * np.pi * float(prof(b)) / 12.5)); H = 7.2
        for k in range(n):
            cx = (k + .5) / n * w; ux = w / n * .27; P = lambda u, v: (cx + u * ux, y(b + v * H)); L = [((-.5, -1), (-.5, 1))] if r.random() < .6 else [((0, -1), (0, 1))]; sx = L[0][0][0]
            for _ in range(r.integers(2, 4)): v0 = r.choice([-1, -.35, .3, 1.]); v1 = np.clip(v0 + r.choice([-.8, .8]), -1, 1); L.append(((sx, v0), (r.choice([.55, .9]), v1)))
            if r.random() < .4: L.append(((.75, -.5), (.75, .5)))
            for p, q in L: d.line([P(*p), P(*q)], fill=255, width=13)
    a = cv2.GaussianBlur(np.asarray(im).astype('f4') / 255, (0, 0), 2.2); f = Image.new('L', (1024, 272)); q = ImageDraw.Draw(f); F = lambda s: ImageFont.truetype('/mnt/c/Windows/Fonts/palab.ttf', s); q.text((512, 44), 'LONGEST ENDLESS NIGHT', font=F(44), fill=255, anchor='mm'); q.text((512, 166), str(BEST), font=F(186), fill=255, anchor='mm'); return np.clip(a, 0, 1), cv2.GaussianBlur(np.asarray(f).astype('f4') / 255, (0, 0), 1.6)
ROCK = C.program(vertex_shader='#version 330\nuniform mat4 VP, M; in vec3 p, n; out vec3 w, m, l, ln; void main(){ vec4 q=M*vec4(p,1); w=q.xyz; m=mat3(M)*n; l=p; ln=n; gl_Position=VP*q; }', fragment_shader='#version 330\n' + LIT + '''
uniform sampler2D rn, ft, pf; uniform mat4 M; uniform float wake, rise, foot, isfoot; in vec3 w, m, l, ln; layout(location=0) out vec4 o; layout(location=1) out vec4 gl;
float carve(vec3 a, float q){ if(isfoot>.5){ if(ln.y<.6) return 0.; vec2 t=vec2(.5-a.x/64.,(a.z-5.8)/17.); return any(lessThan(t,vec2(0)))||any(greaterThan(t,vec2(1)))?0.:texture(ft,vec2(t.x,1.-t.y)).r; } float an=atan(a.y,a.x)/6.2831853+.5; return textureLod(rn,vec2(an,1.-a.z/256.),0.).r*q; }
float hg(vec3 a, float q){ return f3(a*.10)*1.5+f3(a*.45)*.42+f3(a*1.6)*.12-carve(a,q)*1.5; }
void main(){ vec3 n=normalize(m), v=normalize(eye-w), a=l; float R=texture(pf,vec2((a.z-24.)/226.,.5)).r, r=length(a.xy); float in_=isfoot>.5?0.:smoothstep(3.2,5.2,R-r)*step(26.,a.z)*step(a.z,248.); float q=1.-in_;
 float z=hg(a,q), e=.22; vec3 g=vec3(hg(a+vec3(e,0,0),q)-z,hg(a+vec3(0,e,0),q)-z,hg(a+vec3(0,0,e),q)-z)/e; vec3 ng=normalize(ln); g-=ng*dot(ng,g); n=normalize(mat3(M)*(ng-g*mix(.55,.85,in_)));
 float c=carve(a,q), t0=f3(a*.07+5.), t1=f3(a*.6); vec3 d=mix(vec3(.050,.052,.060),vec3(.105,.105,.112),t0)*(.55+.9*t1); d=mix(d,vec3(.135,.13,.128)*(.5+t1),in_*.7); d*=1.-.55*smoothstep(.2,.8,c);
 vec3 x=night(d*1.5,n,w); vec3 h=normalize(ML+v); x+=vec3(.5,.62,.9)*pow(max(dot(n,h),0.),40.)*.10*moon(w,n)*(1.-in_); vec3 L=vec3(0); for(int i=0;i<5;i++){ vec3 k=vec3(gp.xy,gp.z+(float(i)-2.)*46.)-w; float s=length(k); L+=gc*max(dot(n,k/s),0.)/(1.+s*s/520.); } x+=(d*2.4+.012)*L*gi*1.5;
 // the signs and the broken faces take the light as it climbs
 float up=smoothstep(rise+16.,rise-14.,a.z+f3(a*.12)*22.-11.); float puls=.80+.20*sin(t*1.1-a.z*.035); vec3 G=vec3(0);
 if(isfoot>.5) G=gc*smoothstep(.35,.8,c)*foot*1.15*(.9+.1*sin(t*1.1)); else { G=gc*smoothstep(.35,.85,c)*up*wake*1.35*puls*(.55+.9*f3(a*.16+vec3(0,0,-t*.25))); vec3 b_=a+3.2*vec3(f3(a*.3),f3(a*.3+7.),f3(a*.3+13.)); float cr=smoothstep(.030,.0,abs(n3(b_*.34)-.5))*smoothstep(.35,.6,n3(a*.13+4.))+.5*smoothstep(.03,.0,abs(n3(b_*.8+3.)-.5))*smoothstep(.4,.65,n3(a*.2+9.)); G+=gc*in_*up*wake*(exp(-r/4.5)*.55+cr*.75*exp(-r/16.)+.05*f3(a*.5)); }
 if(any(isnan(G))) G=vec3(0); x+=G; o=vec4(x,1); gl=vec4(G*.8,1); }''')
RS = C.program(vertex_shader='#version 330\nuniform mat4 VP, M; in vec3 p; void main(){ gl_Position=VP*M*vec4(p,1); }', fragment_shader='#version 330\nvoid main(){}')
GR = C.program(vertex_shader='''#version 330
uniform mat4 VP; uniform vec3 eye; in vec2 q; in vec3 a, b; in vec2 k; out vec2 s; out float A, z; void main(){ vec3 c=mix(a,b,q.y*.5+.5), d=b-a; float L=length(d); d=L>1e-4?d/L:vec3(0,0,1); vec3 x=normalize(cross(d,eye-c)+1e-5); vec4 p=VP*vec4(c+x*q.x*k.x+d*q.y*k.x,1); s=q; A=k.y; z=p.w; gl_Position=p; }''', fragment_shader='''#version 330
uniform sampler2D dp; uniform vec3 gc; in vec2 s; in float A, z; layout(location=0) out vec4 o; layout(location=1) out vec4 gl; void main(){ float a=exp(-s.x*s.x*3.2)*(1.-s.y*s.y*.55)*A; float b=texelFetch(dp,ivec2(gl_FragCoord.xy),0).r; float l=2.*4.*3000./(3004.-(b*2.-1.)*2996.); a*=step(z,l); vec3 c=mix(gc,vec3(.85,.94,1.),clamp(a*.55,0.,.75)); o=vec4(c*a,1); gl=vec4(gc*a*.35,1); }''')
def foot():
    """the plinth: three worn steps, a flat face in front for the number"""
    h = .8; g = [np.arange(-52, 52.1, h), np.arange(-52, 52.1, h), np.arange(-2, 28, h)]; P = np.stack(np.meshgrid(*g, indexing='ij'), -1).astype('f4'); x, y, z = P[..., 0], P[..., 1], P[..., 2]; oc = lambda a: np.maximum.reduce([np.abs(x) - a, np.abs(y) - a, (np.abs(x) + np.abs(y)) * .7071 - a * 1.10]); d = np.minimum.reduce([np.maximum(oc(47), z - 5), np.maximum(oc(40), z - 23.5)]); d = np.maximum(d, -z) + .45 * vnoise(P, 6., 3) * (y < 38) + .7 * vnoise(P, 19., 4) * (y < 38); v, f, _, _ = marching_cubes(d, 0., spacing=(h,) * 3); return v + [g[0][0], g[1][0], g[2][0]], f
def spring(x): return 0. if x <= 0 else 1 - math.exp(-2.6 * x) * (math.cos(2.9 * x) + .9 * math.sin(2.9 * x))
def main():
    st = [float(x) for x in os.environ.get('STILL', '').split(',') if x]; PC, ring = pieces(); r = np.random.default_rng(3); rn, ft = runes(); T = lambda a, k=1: C.texture(a.shape[1::-1], k, a.astype('f4').tobytes(), dtype='f4'); rt, ftt, pt = T(rn), T(ft), T(prof(np.linspace(Z0, Z1, 512))[None]); rt.repeat_y = False; pt.repeat_x = pt.repeat_y = False; ftt.build_mipmaps(); ftt.anisotropy = 8.
    def buf(v, f): b = C.buffer(np.c_[v, A.normals(v, f)].astype('f4').tobytes()); i = C.buffer(f.astype('i4').tobytes()); return C.vertex_array(ROCK, [(b, '3f 3f', 'p', 'n')], i), C.vertex_array(RS, [(b, '3f 12x', 'p')], i)
    B = [(buf(v, f), v.mean(0), k) for (v, f), k in zip(PC, ring)]; FT = buf(*foot()); chips = []
    for k in range(5): e = r.normal(size=(14, 3)); e /= np.linalg.norm(e, axis=1, keepdims=True); import trimesh; m = trimesh.Trimesh(e * r.uniform(.6, 1.2, (14, 1))).convex_hull; V = np.asarray(m.triangles).reshape(-1, 3); chips.append(buf(V, np.arange(len(V)).reshape(-1, 3)))
    CH = [(r.integers(5), r.uniform(.5, 1.9), r.uniform(-1, 1, 3), 6.4 + r.uniform(0, 2.1) ** 1.2, r.uniform(0, 6.28), r.uniform(40, 235), r.uniform(8, 46), r.uniform(-1, 1, 3) * 6) for _ in range(150)]
    fallen = {i: (np.array([math.cos(a) * d, math.sin(a) * d]), e) for i, a, d, e in zip([len(B) - 1, len(B) - 3, 14], [.75, 2.55, 1.9], [78, 88, 70], [(1.9, .3, .4), (-1.5, .5, 1.1), (1.2, 1.0, 2.)])}
    wv, wn, wf = hall(); wb = C.buffer(np.c_[wv, wn].astype('f4').tobytes()); wi = C.buffer(wf.astype('i4').tobytes()); wa = C.vertex_array(WORLD, [(wb, '3f 3f', 'p', 'n')], wi); wsa = C.vertex_array(RS, [(wb, '3f 12x', 'p')], wi)
    n = 11000; g0 = r.uniform(0, 1, n); ga = r.uniform(0, 2 * np.pi, n); gr = np.sqrt(r.uniform(0, 1, n)); gb = r.uniform(.35, 1., n) * (1 + 2.2 * (r.random(n) < .05)); zz = np.linspace(26, 262, 400); sp = 1 / (.25 + (prof(np.clip(zz, Z0, Z1)) / 34.) ** 2 * 1.4); tt = np.r_[0, np.cumsum(1 / ((sp[1:] + sp[:-1]) / 2))]; tt /= tt[-1]
    def grain(u, k, tm): z = np.interp(1 - (u % 1), tt, zz); R = (prof(np.clip(z, Z0, Z1)) * .50 - 5.2).clip(.9) * gr * (.35 + .65 * k); a = ga + tm * .55 + (z - 137) * .021 + .25 * np.sin(z * .05 + ga * 3 + tm); return np.c_[R * np.cos(a), R * np.sin(a), z]
    w2, h2 = WD * SS, HT * SS; cT, gT, dT = C.texture((w2, h2), 4, dtype='f2'), C.texture((w2, h2), 4, dtype='f2'), C.depth_texture((w2, h2)); dT.compare_func = ''; FB = C.framebuffer([cT, gT], dT); F2 = C.framebuffer([cT, gT]); OUT = C.framebuffer([C.texture((WD, HT), 3)]); FN = [ImageFont.truetype('/mnt/c/Windows/Fonts/seguisb.ttf', 24), ImageFont.truetype('/mnt/c/Windows/Fonts/segoeui.ttf', 18)]; Q = C.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], 'f4').tobytes()); LAB = [(0, 4.4, 'THE PILLAR OF TIME', 'cracked and asleep'), (4.4, 14.6, 'THE ECHO HAS FALLEN', 'its pieces lift, and turn round a stream of light'), (14.6, 99, 'YOUR LONGEST ENDLESS NIGHT', 'carved in its foot, and cut again each time you beat it')]
    pr = None if st else subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{WD}x{HT}', '-r', '60', '-i', '-', '-c:v', 'libx264', '-preset', 'fast', '-crf', '18', '-pix_fmt', 'yuv420p', str(O / 'mute.mp4')], stdin=subprocess.PIPE)
    for f in range(int(END * FPS)):
        t = f / FPS
        if st and not any(abs(x - t) < .5 / FPS for x in st): continue
        wake = float(sm((t - 4.4) / 1.4)); rise = 20 + 250 * float(sm((t - 4.4) / 2.4)); op = float(sm((t - 6.4) / 2.6)); ftl = float(sm((t - 14.4) / 1.6)); K_ = [0, 3.5, 7, 11, 14.2, 16.6, 19.]; yw = math.radians(np.interp(t, K_, [24, 20, 6, -22, -14, -3, 0])); dd = float(PchipInterpolator(K_, [455, 440, 470, 480, 380, 185, 172])(t)); hz = float(PchipInterpolator(K_, [74, 74, 108, 130, 90, 44, 40])(t)); az = float(PchipInterpolator(K_, [118, 118, 150, 152, 100, 28, 22])(t)); sh = .5 * math.exp(-((t - 6.6) / .7) ** 2); e = np.array([math.sin(yw) * dd + sh * math.sin(t * 47), math.cos(yw) * dd, hz + sh * math.sin(t * 53)]); VP = A.persp(40, WD / HT, 4., 3000.) @ A.look(e, (0, 0, az)); Li = np.array([-.5, .35, .8]); Li /= np.linalg.norm(Li); LP = A.ortho(260, 1, 50, 1200) @ A.look(np.array([0, 0, 90]) + Li * 600, (0, 0, 90))
        Ms = []
        for i, (_, c, k) in enumerate(B):
            d0 = 6.35 + (c[2] - Z0) / 226 * 1.1 + .25 * math.sin(i * 2.4); q = spring((t - d0) * .8); tr = max(0, t - d0); an = (1 if k % 2 else -1) * (.20 + .05 * (k % 3)) * (tr - (1 - math.exp(-tr * .9)) / .9); out = np.array([c[0], c[1], 0]) / (np.hypot(c[0], c[1]) + 1e-6); tg = c + out * (9 + 7 * math.exp(-((c[2] - 137) / 45) ** 2)) * q + np.array([0, 0, ((c[2] - 137) * .20 + 24 + 2.6 * math.sin(t * .8 + k * 1.3 + i) * min(1, tr)) * q]); w0 = .5 + .5 * math.sin(i * 7.1); R_ = U_rot(out[1] * .16 * q + .05 * math.sin(t * .6 + i) * min(1, tr), -out[0] * .16 * q + .05 * math.cos(t * .5 + i * 2) * min(1, tr), 0); lean = U_rot(.022 * math.sin(i * 3.7), .022 * math.cos(i * 5.1), 0)
            if i in fallen:
                p, eu = fallen[i]; u = float(sm((t - 5.6) / 2.6)); zf = max(0, -(PC[i][0] - c) @ U_rot(*eu)[2]).max() if False else -((PC[i][0] - c) @ U_rot(*eu).T)[:, 2].min(); src = np.array([*p, zf - .8]); arc = 26 * math.sin(math.pi * u); tg = src * (1 - u) + tg * u + [0, 0, arc]; R_ = slerp(U_rot(*eu), R_, u); lean = np.eye(3)
            M = np.eye(4); Rz = U_rot(0, 0, an); M[:3, :3] = Rz @ R_ @ lean; j = .35 * math.sin(i * 4.3) * (1 - op); M[:3, 3] = Rz @ (tg + out * j) - M[:3, :3] @ c; Ms.append(M)
        cm = []
        for k, s, ax, t0, a, z, vz, sp_ in CH:
            y = t - t0
            if y < 0: continue
            R0 = float(prof(np.clip(z, Z0, Z1))); zf = z + vz * .25 * y - 340 * y * y / 2 * .55; rr = R0 + 16 * min(y, .9); hitz = s * .5
            if zf < hitz: y1 = (vz * .25 + math.sqrt((vz * .25) ** 2 + 4 * 93.5 * z)) / (2 * 93.5); rr = R0 + 16 * min(y1, .9) + 5; zf = hitz; y = y1
            if rr < 46 and zf < 24: zf = 24 if rr < 40 else 6
            M = np.eye(4); M[:3, :3] = U_rot(*(ax * 6 + sp_ * y)) * s; M[:3, 3] = [rr * math.cos(a), rr * math.sin(a), zf]; cm.append((k, M))
        C.enable(moderngl.DEPTH_TEST); C.disable(moderngl.BLEND); C.disable(moderngl.CULL_FACE); C.depth_func = '<'; U.SF.use(); U.SF.clear(depth=1.); RS['VP'].write(bt(LP)); I4 = np.eye(4)
        for (v, M) in [(b[0], m) for b, m in zip(B, Ms)] + [(FT, I4)] + [(chips[k], m) for k, m in cm]: RS['M'].write(bt(M)); v[1].render()
        RS['M'].write(bt(I4)); wsa.render(); FB.use(); FB.depth_mask = True; FB.clear(.012, .017, .028, 0, depth=1.); U.SMT.use(3); gi = wake * (.35 + .65 * op) * (.94 + .06 * math.sin(t * 1.1))
        for P in (WORLD, ROCK):
            for a, x in dict(VP=bt(VP), LP=bt(LP)).items(): P[a].write(x)
            for a, x in dict(sm=3, eye=tuple(e), gc=tuple(BLUE), gp=(0, 0, 137 + 24 * op), gi=gi * (1.7 if P is WORLD else 1.), t=t, look=0, wake=wake, rise=rise, foot=ftl).items():
                if a in P: P[a] = x
        wa.render(); rt.use(4); ftt.use(5); pt.use(6); ROCK['rn'], ROCK['ft'], ROCK['pf'] = 4, 5, 6; ROCK['isfoot'] = 0.
        for (v, _, _), M in zip(B, Ms): ROCK['M'].write(bt(M)); v[0].render()
        ROCK['isfoot'] = 1.; ROCK['M'].write(bt(I4)); FT[0].render()
        if cm: 
            ROCK['isfoot'] = 0.; ROCK['wake'] = 0.
            for k, M in cm: ROCK['M'].write(bt(M)); chips[k][0].render()
        if wake > 0:
            u = g0 + t * .085; k_ = op; a, b = grain(u - .0060, k_, t - .02), grain(u, k_, t); lift = np.array([0, 0, 24 * op]); zs = (b[:, 2] - 137) * (1 + .2 * op) + 137; za = (a[:, 2] - 137) * (1 + .2 * op) + 137; a[:, 2], b[:, 2] = za + lift[2], zs + lift[2]; vis = (sm((rise - b[:, 2] + 30) / 40) * np.interp(b[:, 2], [30, 60, 226 + 44 * op, 250 + 62 * op], [0, 1, 1, 0])) * gb * wake; waist = 1 + 1.3 * np.exp(-((b[:, 2] - 161) / 26) ** 2); D = np.c_[a, b, .11 + .12 * (gb > 1), vis * .62 * waist].astype('f4'); b1 = C.buffer(D.tobytes()); va = C.vertex_array(GR, [(Q, '2f', 'q'), (b1, '3f 3f 2f/i', 'a', 'b', 'k')]); F2.use(); C.disable(moderngl.DEPTH_TEST); C.enable(moderngl.BLEND); C.blend_func = moderngl.ONE, moderngl.ONE; dT.use(2); GR['dp'] = 2; GR['gc'] = tuple(BLUE); GR['VP'].write(bt(VP)); GR['eye'] = tuple(e); va.render(moderngl.TRIANGLE_STRIP, instances=n); va.release(); b1.release(); C.disable(moderngl.BLEND)
        gT.build_mipmaps(); C.disable(moderngl.DEPTH_TEST); OUT.use(); cT.use(0); gT.use(1); POST['a'], POST['g'] = 0, 1; U.post.render(moderngl.TRIANGLE_STRIP); im = np.frombuffer(OUT.read(components=3), 'u1').reshape(HT, WD, 3)[::-1]; q = Image.fromarray(im); lb = Image.new('RGBA', (WD, HT)); dr = ImageDraw.Draw(lb)
        for a, b, x, y in LAB:
            k = float(min(sm((t - a) / .4), sm((b - t) / .3)))
            if a <= t < b: dr.text((44, HT - 92), x, font=FN[0], fill=(245, 240, 232, int(235 * k))); dr.text((44, HT - 58), y, font=FN[1], fill=(215, 210, 204, int(215 * k)))
        q.paste(lb, (0, 0), lb)
        if st: q.save(O / f'st_{t:05.2f}.jpg', quality=93)
        else: pr.stdin.write(q.tobytes())
        if f % 200 == 0: print(f, flush=True)
    if pr: pr.stdin.close(); pr.wait(); sound(); print('drawn')
def U_rot(a, b, c): ca, sa, cb, sb, cc, sc = math.cos(a), math.sin(a), math.cos(b), math.sin(b), math.cos(c), math.sin(c); return np.array([[cc, -sc, 0], [sc, cc, 0], [0, 0, 1]]) @ np.array([[cb, 0, sb], [0, 1, 0], [-sb, 0, cb]]) @ np.array([[1, 0, 0], [0, ca, -sa], [0, sa, ca]])
def slerp(a, b, k):
    from scipy.spatial.transform import Rotation as Ro
    q = Ro.from_matrix(a).inv() * Ro.from_matrix(b); return (Ro.from_matrix(a) * Ro.from_rotvec(q.as_rotvec() * k)).as_matrix()
def hall():
    V, N, F = [], [], []; n0 = 0; m = 40; th = np.linspace(0, 2 * np.pi, m + 1); lv = [(0, 1.5), (14, 1.5), (18, 1.2), (24, 1.), (420, .95)]
    for x in (-235, 235):
        for y in (-560, -330, -100, 130):
            for (z0, r0), (z1, r1) in zip(lv, lv[1:]): fl = 1 - .05 * (np.cos(th * 16) > .1) * (z0 > 20); P = [np.c_[x + np.cos(th) * 34 * q * fl, y + np.sin(th) * 34 * q * fl, np.full(m + 1, z)] for z, q in ((z0, r0), (z1, r1))]; nn = np.c_[np.cos(th), np.sin(th), np.zeros(m + 1)]; V += P; N += [nn, nn]; i = np.arange(m); F.append(np.c_[np.c_[i, i + 1, i + m + 2], np.c_[i, i + m + 2, i + m + 1]].reshape(-1, 3) + n0); n0 += 2 * (m + 1)
    g = 2200.; V += [np.array([[-g, -g, 0], [g, -g, 0], [g, g, 0], [-g, g, 0.]])]; N += [np.tile([0, 0, 1.], (4, 1))]; F.append(np.array([[0, 1, 2], [0, 2, 3]]) + n0); n0 += 4; V += [np.array([[-g, -680, 0], [g, -680, 0], [g, -680, 700], [-g, -680, 700.]])]; N += [np.tile([0, 1., 0], (4, 1))]; F.append(np.array([[0, 1, 2], [0, 2, 3]]) + n0); return np.vstack(V), np.vstack(N), np.vstack(F)
def sound():
    import scipy.signal as sg; n = int(END * 44100); t = np.arange(n) / 44100; r = np.random.default_rng(8); lp = lambda x, a, b: sg.sosfilt(sg.butter(2, [a, b], 'band', fs=44100, output='sos'), x); w = r.normal(0, 1, n); S = lambda a, b: np.clip((t - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((t - a) / (b - a), 0, 1)); y = lp(w, 60, 240) * .05
    y += lp(w, 28, 110) * 1.7 * S(4.6, 6.4) * (1 - S(7.4, 9.6)) + lp(w, 180, 900) * .20 * S(5.9, 6.6) * (1 - S(7.2, 9.2)) * (.6 + .4 * np.interp(t, np.arange(0, END, .07), r.uniform(0, 1, len(np.arange(0, END, .07)))))
    for k in range(34):
        a = 4.7 + 4.1 * r.random() ** .8; m = int(.22 * 44100); q = np.arange(m) / 44100; f = r.uniform(140, 900); c = (r.normal(0, 1, m) * np.exp(-q * r.uniform(40, 110)) + .8 * np.sin(2 * np.pi * f * q) * np.exp(-q * 45)) * r.uniform(.08, .34); i = int(a * 44100); y[i:i + m] += lp(c, 120, 3600)
    on = S(5.2, 8.6); 
    for f, a in ((55, .16), (110.2, .13), (165.1, .10), (220.6, .06), (329.4, .035), (440.9, .022)): y += np.sin(2 * np.pi * f * t + 2.2 * np.sin(2 * np.pi * .11 * t + f)) * a * on * (.75 + .25 * np.sin(2 * np.pi * .17 * t + f))
    y += lp(w, 2600, 7500) * .035 * on * (.6 + .4 * np.sin(t * 1.1))
    m = int(2.6 * 44100); q = np.arange(m) / 44100; i = int(14.5 * 44100); y[i:i + m] += sum(np.sin(2 * np.pi * f * q) * a * np.exp(-q * d) for f, a, d in ((220.6, .16, 1.6), (330.4, .10, 2.), (441, .07, 2.6), (661, .03, 3.4))) * np.clip(q / .05, 0, 1); y = np.tanh(y * 1.1) * .8; k = 13000; y[:k] *= np.linspace(0, 1, k); y[-k * 2:] *= np.linspace(1, 0, k * 2)
    with wave.open(str(O / 's.wav'), 'wb') as v: v.setnchannels(1); v.setsampwidth(2); v.setframerate(44100); v.writeframes((y * 32767).astype('<i2').tobytes())
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(O / 'mute.mp4'), '-i', str(O / 's.wav'), '-c:v', 'libx264', '-preset', 'fast', '-crf', '21', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart', str(O / 'pillar.mp4')], check=True)
if __name__ == '__main__': main()
