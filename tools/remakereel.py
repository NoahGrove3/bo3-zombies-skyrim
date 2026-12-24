"""The last weapons shown (Dec 24): each one turning whole, then close, its light breathing and its motes as the game's particle systems are set (build/remake/<key>/psys.json).
python3 tools/remakereel.py still <key ..> | reel <out.mp4> <key ..>"""
import sys, json, math, subprocess, pathlib, numpy as np, cv2, moderngl
from PIL import Image, ImageDraw, ImageFont
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT / 'tools')); import remakemore as RM, remakemorelook as ML
R = ROOT / 'build/remake'; W, H, FPS = 1920, 1080, 60; C = moderngl.create_standalone_context(backend='egl')
NAME = dict(bane="Alduin's Bane", windcutter="Volsung's Windcutter", sacrifice="Rahgot's Sacrifice", glacier="Zahkriisos's Glacier", stormblade="Otar's Storm Blade", mistblade="Nahkriin's Mistblade", griefblade="Krosis's Grief Blade", whisperedge='Whisper Edge', fallenstar="Azura's Fallen Star", eclipse='Eclipse', lanternwick='Rimewick',
    pistonlance='Dwemer Piston Lance', riverstone='Riverstone', sealbreaker="Hevnoraak's Sealbreaker", fushammer='Voice of the Mountain', arcanemaul="Morokei's Arcane Maul", keyhammer="Vahlok's Keyhammer", soulrender='Soulrender', bound='Mace of the Bound', giantclub="Giant's Toe Club", fetish="Hagraven's Fetish", wyrmtooth='Wyrmtooth', nightcaller='Nightcaller', bonereaper='Bonereaper', wardshield='Dragonguard Ward-Shield')
KIND = lambda k: 'the final reward' if k == 'bane' else 'Tablet of Mysteries' if RM.W[k]['nif'].startswith('tablet') or k in ('wyrmtooth', 'bonereaper') else 'Dragon Priest weapon'
VS = '#version 330\nuniform mat4 M; uniform mat3 R; in vec3 p; in vec3 n; in vec2 u; out vec3 w; out vec3 P; out vec2 t; void main(){ t=u; w=R*n; P=R*p; gl_Position=M*vec4(p,1); }'
FS = '''#version 330
uniform sampler2D T; uniform sampler2D B; uniform sampler2D G; uniform vec3 gc; uniform float gk; in vec3 w; in vec3 P; in vec2 t; layout(location=0) out vec4 o; layout(location=1) out vec4 e;
float box(vec3 r, vec3 d, float a, float b){ return smoothstep(a,b,dot(r,normalize(d))); }
void main(){ vec3 n=normalize(w); vec3 d1=dFdx(P),d2=dFdy(P); vec2 a=dFdx(t),b=dFdy(t); vec3 q1=cross(d2,n),q2=cross(n,d1); vec3 T1=q1*a.x+q2*b.x,B1=q1*a.y+q2*b.y; float m=inversesqrt(max(dot(T1,T1),max(dot(B1,B1),1e-20))); vec4 s=texture(B,t); vec3 x=s.xyz*2-1; vec3 N=normalize(T1*m*x.x+B1*m*x.y+n*max(x.z,.05));
 vec3 c=pow(texture(T,t).rgb,vec3(2.2)); vec3 V=vec3(0,0,1); vec3 r=c*(.20+.16*N.y); vec3 L[3]=vec3[3](normalize(vec3(-.45,.7,.6)),normalize(vec3(.8,.15,.35)),normalize(vec3(-.2,-.7,.35))); vec3 lc[3]=vec3[3](vec3(1.0,.96,.90)*2.5,vec3(.72,.84,1.0)*1.25,vec3(.8,.75,.95)*.35);
 for(int i=0;i<3;i++){ float l=max(dot(N,L[i]),0); vec3 h=normalize(L[i]+V); r+=lc[i]*(c*l+.42*s.a*pow(max(dot(N,h),0),46.)); }
 vec3 rf=reflect(-V,N); float en=1.2*box(rf,vec3(-.5,.8,.4),.55,.95)+.7*box(rf,vec3(.9,.1,.3),.6,.97)+.12*(.5+.5*rf.y); r+=s.a*s.a*(.35+.65*pow(1-max(N.z,0),4.))*en*mix(vec3(.5),c*1.8,.5)*.9;
 float g=texture(G,t).r; vec3 gl=gc*g*gk; r*=(1-.6*g*min(gk,1)); o=vec4(pow(1-exp(-1.15*r),vec3(1/2.2)),1); e=vec4(gl,1); }'''
pr = C.program(vertex_shader=VS, fragment_shader=FS); FB = {}
def tex(a, n): t = C.texture(a.shape[1::-1], n, np.ascontiguousarray(a).tobytes(), alignment=1); t.build_mipmaps(); t.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR); t.anisotropy = 8; return t
def dds(p, n): return np.frombuffer(subprocess.run(['convert', f'{p}[0]', '-depth', '8', ('rgba:-' if n == 4 else 'rgb:-' if n == 3 else 'gray:-')], capture_output=True).stdout, np.uint8)
class Weapon:
    def __init__(s, key):
        s.key = key; w = R / key; z = np.load(w / 'piece.npz'); V, N, F, UV = z['V'], z['N'], z['F'], z['UV']; n = len(V); s.L = np.ptp(V[:, 1]); s.y1, s.y0 = V[:, 1].max(), V[:, 1].min(); s.cx = (V[:, 0].max() + V[:, 0].min()) / 2; s.wd = np.ptp(V[:, 0]); s.q = RM.W[key]
        P = np.r_[V, V * [1, 1, -1]]; Nn = np.r_[N, N * [1, 1, -1]]; I = np.r_[F, F[:, ::-1] + n].astype('i4')
        if s.q.get('shield'): c = .024 if s.q.get('shield') is True else s.q['shield']; P[:, 2] -= c * .5 * (P[:, 0]) ** 2
        sx, sy = [int(v) for v in z['size']]; TX = ROOT / 'assets/fx/Textures/CurseOfAlduin/remake'; d = dds(TX / f'{key}4k_d.dds', 3).reshape(sy, sx, 3); nm = dds(TX / f'{key}4k_n.dds', 4).reshape(sy, sx, 4); s.plain = key in ML.PLAIN; gp = TX / f'{key}_glow.dds'
        gl = np.zeros((4, 4), np.uint8) if s.plain else dds(gp, 1).reshape(sy, sx) if gp.exists() else np.zeros((4, 4), np.uint8); s.col = (1, 1, 1) if s.plain else ML.G[key][0]; s.mist = (0, 0, 0) if s.plain else ML.G[key][1]; s.t = tex(d, 3), tex(nm, 4), tex(gl[..., None], 1); s.va = C.vertex_array(pr, [(C.buffer(np.c_[P, Nn, np.r_[UV, UV]].astype('f4').tobytes()), '3f 3f 2f', 'p', 'n', 'u')], C.buffer(I.tobytes())); s.walls = []; e_ = np.load(w / 'extras.npz') if (w / 'extras.npz').exists() else None
        for i in range(int(e_['n']) if e_ is not None else 0):
            nm_ = str(e_['names'][i]); sz = [int(v) for v in subprocess.run(['identify', '-format', '%w %h ', f"{TX.parent / nm_}_d.dds[0]"], capture_output=True, text=True).stdout.split()[:2]]; s.walls.append(((tex(dds(f'{TX.parent / nm_}_d.dds', 3).reshape(sz[1], sz[0], 3), 3), tex(dds(f'{TX.parent / nm_}_n.dds', 4).reshape(-1, sz[0], 4), 4), tex(np.zeros((4, 4, 1), np.uint8), 1)), C.vertex_array(pr, [(C.buffer(np.c_[e_[f'V{i}'], e_[f'N{i}'], e_[f'U{i}']].astype('f4').tobytes()), '3f 3f 2f', 'p', 'n', 'u')], C.buffer(e_[f'F{i}'].astype('i4').tobytes()))))
        for x_, y_, z_, r_ in ML.EYES.get(key, ()):
            for sg in (1, -1): th, ph = np.mgrid[0:math.pi:9j, 0:2 * math.pi:13j]; n_ = np.c_[(np.sin(th) * np.cos(ph)).ravel(), np.cos(th).ravel(), (np.sin(th) * np.sin(ph)).ravel()]; v_ = n_ * [r_, r_ * 1.35, r_] + [x_, y_, z_]; q_ = np.array([(i * 13 + j, i * 13 + j + 1, i * 13 + j + 13, i * 13 + j + 1, i * 13 + j + 14, i * 13 + j + 13) for i in range(8) for j in range(12)], 'i4'); s.walls.append(((tex(np.full((4, 4, 3), 10, np.uint8), 3), tex(np.full((4, 4, 4), 128, np.uint8), 4), tex(np.full((4, 4, 1), 255, np.uint8), 1)), C.vertex_array(pr, [(C.buffer(np.c_[v_ * [1, 1, sg], n_ * [1, 1, sg], np.zeros((len(v_), 2))].astype('f4').tobytes()), '3f 3f 2f', 'p', 'n', 'u')], C.buffer(q_.tobytes()))))
        s.sys = json.load(open(w / 'psys.json')) if (w / 'psys.json').exists() and not s.plain else []
    def mat(s, ang, fy, fx, size, roll=90, tilt=0):
        a, r, b = math.radians(ang), math.radians(roll), math.radians(tilt); Ry = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]]); Rz = np.array([[math.cos(r), -math.sin(r), 0], [math.sin(r), math.cos(r), 0], [0, 0, 1]]); Q = Rz @ Ry; c = Q @ np.array([fx, fy, 0]); return Q, c, 2 / size
    def frame(s, ang, fy, fx, size, gk, roll=90, ss=1):
        Q, c, k = s.mat(ang, fy, fx, size, roll); M = np.eye(4); M[:3, :3] = np.diag([k, k * W / H, -k * .2]) @ Q; M[:3, 3] = -np.array([k, k * W / H, 0]) * c
        if ss not in FB: q = (W * ss, H * ss); FB[ss] = C.framebuffer([C.renderbuffer(q, 4, samples=4), C.renderbuffer(q, 4, samples=4)], C.depth_renderbuffer(q, samples=4)), C.framebuffer([C.renderbuffer(q, 4)]), C.framebuffer([C.renderbuffer(q, 4)])
        ms, a, b = FB[ss]; ms.use(); C.enable(moderngl.DEPTH_TEST); C.disable(moderngl.BLEND); ms.clear(0, 0, 0, 0); pr['M'].write(M.T.astype('f4').tobytes()); pr['R'].write(Q.T.astype('f4').tobytes()); pr['gc'].value = tuple(s.col); pr['gk'].value = gk
        for i, n in enumerate('TBG'): s.t[i].use(i); pr[n].value = i
        s.va.render()
        for ts, va in s.walls: [t.use(i) for i, t in enumerate(ts)]; va.render()
        out = []
        for i, f in enumerate((a, b)): _blit(ms, f, i, (W * ss, H * ss)); out.append(np.frombuffer(f.read(components=4), np.uint8).reshape(H * ss, W * ss, 4)[::-1])
        return out, (Q, c, k)
from OpenGL import GL
def _blit(ms, f, i, sz):
    GL.glBindFramebuffer(GL.GL_READ_FRAMEBUFFER, ms.glo); GL.glReadBuffer(GL.GL_COLOR_ATTACHMENT0 + i); GL.glBindFramebuffer(GL.GL_DRAW_FRAMEBUFFER, f.glo); GL.glBlitFramebuffer(0, 0, *sz, 0, 0, *sz, GL.GL_COLOR_BUFFER_BIT, GL.GL_NEAREST)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); BG = np.clip(np.exp(-(((xx - W / 2) / 900) ** 2 + ((yy - H * .48) / 560) ** 2))[..., None] * np.array([.155, .150, .155], np.float32) + .045, 0, 1)
font = lambda n: ImageFont.truetype(str(next((ROOT / 'assets/fonts').glob('*inzel*egular*'))), n)
def label(key, extra=''):
    im = Image.new('L', (W, 150), 0); d = ImageDraw.Draw(im); d.text((64, 36), NAME[key], font=font(50), fill=255); d.text((67, 100), KIND(key) + (' - plain, as you picked for the Rare ones' if key in ML.PLAIN else ''), font=font(24), fill=150); return np.asarray(im).astype(np.float32)[..., None] / 255
class Motes:
    def __init__(s, w, seed=3): s.w, s.r, s.p, s.acc = w, np.random.default_rng(seed), [], {}
    def step(s, dt, fight):
        for i, y in enumerate(s.w.sys):
            if '_f_' in y['name'] and not fight: continue
            s.acc[i] = s.acc.get(i, s.r.random()) + y['rate'] * dt; P = y['P']
            while s.acc[i] >= 1:
                s.acc[i] -= 1; v = s.r.normal(size=3); v /= np.linalg.norm(v) + 1e-6; s.p.append([np.array(P[s.r.integers(len(P))], float), v * y['speed'][0] * s.r.uniform(.4, 1.2), 0., y['life'][0] + y['life'][1] * s.r.uniform(-1, 1), y['size'][0] + y['size'][1] * s.r.uniform(-1, 1), y['kit'], y['alpha']])
        for q in s.p: q[0] += q[1] * dt; q[1] *= .985; q[1] += s.r.normal(size=3) * .02; q[2] += dt
        s.p = [q for q in s.p if q[2] < q[3]]
    def draw(s, add, cam):
        Q, c, k = cam; px = k * W / 2; f = np.zeros((H // 2, W // 2, 3), np.float32)
        for P, v, t, l, sz, kit, al in s.p:
            q = Q @ P - c; x, y = W / 2 + q[0] * px, H / 2 - q[1] * px; e = t / l; a = al * min(1, e / .2) * min(1, (1 - e) / .45); r = max(sz * px * (1.0 if kit == 'mote' else (.7 + .8 * e)), .7)
            if not (-60 < x < W + 60 and -60 < y < H + 60): continue
            if kit == 'mote':
                r = min(r, 5.); n = int(r * 3 + 2); x0, y0 = int(x), int(y)
                if n < x0 < W - n and n < y0 < H - n: u = np.arange(-n, n + 1); d = (u[None] + x0 - x) ** 2 + (u[:, None] + y0 - y) ** 2; add[y0 - n:y0 + n + 1, x0 - n:x0 + n + 1] += (a * np.exp(-d / (r * r * .5)))[..., None] * (np.array(s.w.col) * .75 + .25) + (a * .16 * np.exp(-d / (r * r * 4)))[..., None] * np.array(s.w.col)
            else:
                n = int(r / 2 * 1.6 + 2); x0, y0 = int(x / 2), int(y / 2); a0, a1, b0, b1 = max(y0 - n, 0), min(y0 + n + 1, H // 2), max(x0 - n, 0), min(x0 + n + 1, W // 2)
                if a1 > a0 and b1 > b0: f[a0:a1, b0:b1] += (a * .35 * np.exp(-((np.arange(b0, b1)[None] - x / 2) ** 2 + (np.arange(a0, a1)[:, None] - y / 2) ** 2) / (r * r * .11)))[..., None] * np.array(s.w.mist)
        return add + cv2.resize(f, (W, H))
def cams(w):
    m = (w.y0 + w.y1) / 2; q = w.q; full = max(w.L * 1.12, w.wd * 1.36 * W / H, 30); ga = q.get('grip', (.5, .5))[0]
    if q.get('shield'): return (m, w.cx, w.L * 2.3, 0), (m, w.cx, w.L * 1.15, 0)
    head = 'head' in q or 'block' in q or 'mace' in q or 'turned' in q or w.key in ('eclipse', 'lanternwick'); f = (.13 if head else ga - .10); return (m, w.cx, full, 90), (w.y1 - f * w.L, 0 if not head else w.cx * .5, max(w.L * .52, w.wd * .9 * (W / H) if head else 0), 90)
N1, N2 = int(3.4 * FPS), int(2.4 * FPS)
def clip(key):
    w = Weapon(key); A, B = cams(w); mo = Motes(w); lab = label(key); [mo.step(1 / 30, False) for _ in range(60)]
    for f in range(N1): u = f / N1; mo.step(1 / FPS, u > .5); yield _c(w, -22 + 360 * (u * u * (3 - 2 * u)), A, f / FPS, mo, lab)
    for f in range(N2): u = f / N2; mo.step(1 / FPS, True); yield _c(w, -34 + 58 * u, B, (N1 + f) / FPS, mo, lab * 0)
def _c(w, ang, cam, t, mo, lab):
    gk = 0 if w.plain else .95 * (.55 + .45 * math.sin(2 * math.pi * t / 2.8 - .8)) + .25; (a, e), cm = w.frame(ang, cam[0], cam[1], cam[2], gk, cam[3]); al = a[..., 3:].astype(np.float32) / 255; c = a[..., :3].astype(np.float32) / 255; im = c + BG * (1 - al)
    if not w.plain: gf = e[..., :3].astype(np.float32) / 255; ef = cv2.resize(gf, (W // 4, H // 4), interpolation=cv2.INTER_AREA); gf = gf + cv2.resize(cv2.GaussianBlur(ef, (0, 0), 2.5) * .30 + cv2.GaussianBlur(ef, (0, 0), 14) * .28, (W, H)); gf = mo.draw(gf, cm); im = 1 - (1 - im) * (1 - np.clip(gf, 0, 1))
    im = np.clip(im, 0, 1); im[:150] = im[:150] * (1 - lab) + lab * np.array([.93, .92, .88], np.float32); return (im * 255).astype(np.uint8)
def main():
    if sys.argv[1] == 'still':
        for k in sys.argv[2:]: w = Weapon(k); A, B = cams(w); mo = Motes(w); [mo.step(1 / 30, i > 40) for i in range(80)]; lab = label(k); cv2.imwrite(f'/tmp/im/rs_{k}.jpg', cv2.cvtColor(np.vstack([_c(w, 24, A, .9, mo, lab), _c(w, -26, B, .9, mo, lab * 0)]), cv2.COLOR_RGB2BGR), [1, 88]); print(k)
        return
    out = sys.argv[2]; parts = []
    for k in sys.argv[3:]:
        o = R / k / 'clip.mp4'; ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', str(o) + '.tmp.mp4'], stdin=subprocess.PIPE); n = 0
        for f in clip(k): ff.stdin.write(f.tobytes()); n += 1
        ff.stdin.close(); ff.wait(); pathlib.Path(str(o) + '.tmp.mp4').rename(o); parts.append(o); print(k, n, flush=True)
    l = R / 'reel.txt'; l.write_text(''.join(f'file {p}\n' for p in parts)); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', str(l), '-c', 'copy', out], check=True); print(out)
main()
