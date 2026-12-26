"""(Noah, Dec 25, 1A 3A) the wonder builds itself over the altar, a part per step of its quest; half built, it leans over and points at the next piece.
The four wonders' own models cut into the parts their steps name, on the altar's own models (tools/altaropts.py's stage).

    python3 tools/wonderbuild.py soul | spear | wand | slayer      build/wonderbuild/<name>.mp4      (STILL=2.0,4.1 for frames only)"""
import math, os, subprocess, sys, wave
import numpy as np, cv2
from PIL import Image
import altaropts as A
from altaropts import C, G, ss, bump, trs, tx, tube, Dust, FLAT, DEP, ROOT, FPS, HZ
D = ROOT / 'build/wonderbuild'; UP = np.array([0, 0, 1.])
WP = C.program(vertex_shader=A.VSM.replace('out vec4 s;', 'out vec4 s; out float hy;').replace('l=p;', 'l=p; hy=p.y;'), fragment_shader='''#version 330
uniform sampler2D td, tn, tg; uniform sampler2DShadow sm; uniform vec3 eye, sun, gcol, hcol; uniform float glow, climb, heat, heaty, metal, fade, flash, glassy; uniform int mask, nl; uniform vec3 lp[8], lc[8]; uniform vec3 tint; uniform float secs;
in vec3 w, m, l; in vec2 t; in vec4 s; in float hy; out vec4 o;
float h3(vec3 p){ p=fract(p*.3183+.1); p*=17.; return fract(p.x*p.y*p.z*(p.x+p.y+p.z)); }
float ns(vec3 x){ vec3 i=floor(x), f=fract(x); f=f*f*(3.-2.*f); return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),f.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),f.x),f.y),mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),f.x),mix(h3(i+vec3(0,1,1)),h3(i+vec3(1,1,1)),f.x),f.y),f.z); }
float shade(){ vec3 q=s.xyz/s.w*.5+.5; if(q.x<0.||q.y<0.||q.x>1.||q.y>1.) return 1.; return texture(sm,vec3(q.xy,q.z-.002)); }
void main(){ vec3 n=normalize(m), v=normalize(eye-w); if(dot(n,v)<0.) n=-n; vec3 q=texture(tn,t).rgb*2.-1.; vec3 a=dFdx(w), b=dFdy(w); vec2 c=dFdx(t), e=dFdy(t); vec3 X=a*e.y-b*c.y; if(dot(X,X)>1e-14){ X=normalize(X-n*dot(n,X)); vec3 Y=cross(n,X)*(c.x*e.y-c.y*e.x<0.?-1.:1.); n=normalize(X*q.x+Y*q.y+n*max(q.z,.3)); }
 vec3 p=texture(td,t).rgb, d=p*p*tint; float lum=dot(p,vec3(.33)), sat=max(p.r,max(p.g,p.b))-min(p.r,min(p.g,p.b)); float sh=shade(); vec3 R=reflect(-v,n);
 vec3 r=d*(vec3(1.05,1.12,1.32)*max(dot(n,sun),0.)*sh*1.15+vec3(.13,.15,.21)*(.75+.5*n.z)); vec3 sp=mix(vec3(.05),d*1.6+.03,metal);
 float env=smoothstep(-.25,.9,R.z)*.55+.55*pow(max(dot(R,normalize(vec3(-.6,-.7,.25))),0.),10.)+.10; r+=sp*env*vec3(.75,.88,1.15)*(.25+.8*metal); r+=sp*pow(max(dot(R,sun),0.),40.)*sh*3.5*vec3(1.,1.05,1.2);
 for(int i=0;i<nl;i++){ vec3 z=lp[i]-w; float g=length(z); z/=g; r+=(d+.01)*lc[i]*max(dot(n,z)*.7+.3,0.)/(1.+g*g/5200.)*2.4; r+=sp*lc[i]*pow(max(dot(R,z),0.),22.)*2.5/(1.+g*g/9000.); }
 float k=mask==0?smoothstep(.15,.02,lum)*smoothstep(9.,14.,hy)*.62: mask==1?pow(clamp(1.-lum*3.6,0.,1.),1.4)*1.2+smoothstep(.04,.16,p.b-p.r)*1.1: mask==4?texture(tg,t).r*1.3: mask==2?texture(tg,t).r*step(17.,hy)*1.5: 1.;
 float hh=mask==4?l.z:hy; float lit=smoothstep(climb+7.,climb-7.,hh+ns(l*.35)*9.); float edge=exp(-pow((hh+ns(l*.35)*9.-climb)/4.5,2.)); float fl=.8+.35*ns(vec3(l.xy*.12,secs*1.7));
 r+=gcol*k*(glow*lit*fl+edge*2.2*step(.01,glow)); 
 if(heat>0.){ float z=heat*(.75+.5*ns(l*vec3(.5,.22,.5)+secs*.12))*smoothstep(heaty+10.,heaty-10.,hy); r=mix(r,r*.25,clamp(z,0.,1.)); r+=hcol*z*z*vec3(1.,.42+.30*z,.10+.35*max(z-.8,0.))*2.6*(.55+.6*lum); }
 if(glassy>0.){ float f=pow(1.-abs(dot(n,v)),2.2); float sw=ns(vec3(l.x*.9+sin(l.y*.9+secs*1.3),l.y*.8-secs*.5,l.z*.9+cos(l.y*.7-secs))); sw=smoothstep(.25,.8,sw); r=mix(d*.10,gcol*(.25+1.5*sw),glassy*(1.-f*.6))+vec3(.55,.68,.85)*(f*.6+pow(max(dot(R,sun),0.),60.)*4.+.4*pow(max(dot(R,normalize(vec3(-.6,-.7,.25))),0.),30.)); }
 r+=vec3(1.,.97,.9)*flash; o=vec4(r*fade,0); }''')
GH = C.program(vertex_shader='#version 330\nuniform mat4 M, VP; in vec3 p; in vec3 n; out vec3 m, w; out float y; void main(){ vec4 q=M*vec4(p,1); w=q.xyz; y=p.y; m=mat3(M)*n; gl_Position=VP*q; }', fragment_shader='''#version 330
uniform vec3 eye, col; uniform float k, secs; in vec3 m, w; in float y; out vec4 o; void main(){ float f=1.-abs(dot(normalize(m),normalize(eye-w))); o=vec4(col*k*(.10+pow(f,1.7))*(.7+.4*sin(y*.35-secs*5.)),0); }''')

VIO, BLU, GLD, ORG = np.array([.58, .24, 1.]), np.array([.22, .55, 1.]), np.array([1., .66, .20]), np.array([1., .45, .12])
VEN = [np.array(c) for c in ([.35, .95, .10], [.95, .30, .08], [.25, .65, 1.], [.70, .25, 1.], [.95, .85, .25], [.10, .85, .60])]
def cut(n): return lambda p, name, mt: n(p[:, 1], name)
# each wonder: model, how big, where it is cut, how many shards each part comes in, its colours, its five steps
K = dict(
 soul=dict(sc=1.3, mask=0, metal=.12, col=VIO, title="THE OSSUARY", won="THE BONELORD'S GREATBLADE", part=lambda y, nm: 0 if y < 6 else 1 if y < 30 else 2 if y < 58 else 3, n=[7, 11, 6, 5], step=[0, 1, 2, None, 3],
   say=['The Marked Bones', 'The Vigil', 'The Bone Pillars', 'The Soul Harvest', 'The Old Bone Colossus'], dust=(.42, .38, .30)),
 spear=dict(sc=1.4, mask=1, metal=.75, col=BLU, title='REBUILD THE SPEAR', won='THE SPECTRAL JAVELIN', part=lambda y, nm: 0 if y < 18 else 2 if y < 34 else 1, n=[3, 4, 7], step=[0, 1, 2, None, None],
   say=['The Haft', 'The Spearhead', 'The Binding', 'The Awakening', "The Spear's Ghost"], dust=(.27, .245, .22)),
 wand=dict(sc=5.2, mask=3, metal=.7, col=VEN[0], title='CRAFT THE WAND', won='THE CATALYST WAND', part=lambda y, nm: 1 if nm == 'RM_x0' else 2 if nm in ('RM_x2', 'RM_x1') else 0, n=[3, 4, 1], step=[0, 1, 2, None, None],
   say=['The Dark Wood', 'The Brass', 'The Glass Ball', 'The Brewing', 'The Matriarch'], dust=(.24, .20, .16)),
 slayer=dict(sc=1.5, mask=2, metal=.95, col=GLD, title='THE FORGING', won='THE DRAGON SLAYER', part=lambda y, nm: 1 if y < 17.4 else 0, n=[5, 4], step=[0, None, None, None, 1],
   say=['The Shards', 'The Heat', 'The Quench', 'The Temper', 'Thorgar the Skulltaker'], dust=(.27, .245, .22)))
T0 = [.6, 5.6, 8.1, 10.6, 13.4]; FLY = 1.25; END = 19.4          # when each step's part sets out, how long it flies, the clip's end
LOCK = [t + FLY + .30 for t in T0]; POINT = (2.75, 5.35); GO = 17.6
AZ = [2.2, -.35, 3.6, 1.0, -1.9]                                  # the way each next piece lies
def rnd(s): return np.random.default_rng(s)
def axis(a, w): a = np.array(a, float); a /= np.linalg.norm(a) + 1e-9; K_ = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]]); return np.eye(3) + math.sin(w) * K_ + (1 - math.cos(w)) * K_ @ K_
def ease(u): u = min(max(u, 0), 1); return u * u * u * (u * (6 * u - 15) + 10)

class Shard:
    def __init__(s, p, u, n, tex, name, part, c): s.va, s.dv = A.vao(p, u, n, WP); b = C.buffer(np.c_[p, n].astype('f4').tobytes()); s.gh = C.vertex_array(GH, [(b, '3f 3f', 'p', 'n')]); s.tex, s.name, s.part, s.c, s.q = tex, name, part, c, p[::97]

def runes(c={}):
    """the runes of the Dragon Slayer's blade as a mask: their gold strokes on its own sheet, filled to their full width"""
    if not c:
        p = D / 'dragonslayer4k_r.png'
        if not p.exists(): I = cv2.imread(str(D / 'dragonslayer4k_d.png')).astype(np.float32) / 255; n, m = I.shape[1], len(I); g = np.clip((I[..., 2] - I[..., 0] - .07) / .10, 0, 1); K = lambda q: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (q, q)); u = n / 4096; g[:, :int(.14 * n)] = 0; g[:, int(.606 * n):] = 0; g[:int(.465 * m)] = 0; g[int(.555 * m):] = 0; g = cv2.morphologyEx(g, cv2.MORPH_CLOSE, K(int(13 * u) | 1)); g = cv2.GaussianBlur(cv2.dilate(g, K(int(5 * u) | 1)), (0, 0), 1.6 * u); Image.fromarray((np.clip(g * 1.3, 0, 1) * 255).astype(np.uint8)).convert('RGB').save(p)
        c[0] = tx(p, 4096)
    return c[0]
class Wonder:
    def __init__(s, kind):
        s.k = K[kind]; s.kind = kind; s.S = []; k = s.k; r = rnd(4); P = {}; lo, hi = 1e9, -1e9
        for name, mt, p, u, n in A.read(D / f'{kind}.obj'):
            b = mt[:-6]; tex = (tx(D / f'{b}_d.png', 4096), tx(D / f'{b}_n.png', 4096)); u = np.c_[u[:, 0], 1 - u[:, 1]]; f = p.reshape(-1, 3, 3).mean(1); pt = np.array([k['part'](y, name) for y in f[:, 1]]); lo, hi = min(lo, p[:, 1].min()), max(hi, p[:, 1].max())
            for q in np.unique(pt): m = np.repeat(pt == q, 3); P.setdefault(int(q), []).append((p[m], u[m], n[m], tex, name))
        s.mid = (lo + hi) / 2; s.lo, s.hi = lo, hi; s.face = 0.
        for q, L in P.items():
            allp = np.concatenate([x[0].reshape(-1, 3, 3).mean(1) for x in L]); N = k['n'][q]; ys = np.quantile(allp[:, 1], (np.arange(N) + .5) / N)
            y0, y1 = allp[:, 1].min(), allp[:, 1].max(); sd = np.array([[r.normal(0, 1.2) * (np.abs(allp[:, 0]).max() * .4), y0 + (y1 - y0) * (i + .5) / N + r.normal(0, .5), 0] for i in range(N)]); cc = {}
            if s.kind == 'wand' and q == 1: sd = np.array([[math.cos(a) * 3, 14.5, math.sin(a) * 3] for a in np.arange(4) * math.pi / 2 + .4])
            for p, u, n, tex, name in L:
                f = p.reshape(-1, 3, 3).mean(1); w = np.sin(f @ np.array([[.9, .3, .7], [1.3, -.5, .2], [.4, .8, 1.1]])) * min(1.6, (y1 - y0) / N * .16); i = np.argmin(np.linalg.norm((f + w)[:, None] - sd[None], axis=2), 1)
                for j in np.unique(i): m = np.repeat(i == j, 3); s.S.append(Shard(p[m], u[m], n[m], tex, name, q, None)); s.S[-1].j = int(j); cc.setdefault(int(j), []).append(p[m])
            for x in s.S:
                if x.part == q: x.c = np.concatenate(cc[x.j]).mean(0); x.n = N
        s.st = {q: i for i, q in enumerate(k['step']) if q is not None}   # (which step brings which part)
        s.pc = {q: np.mean([x.c for x in s.S if x.part == q], 0) for q in P}
    # the body as it hangs over the heart: upright, slowly turning; half built, it leans over and points
    def pose(s, t):
        z0 = HZ + 86 + (s.hi - s.lo) * s.k['sc'] / 2; hit = sum(math.exp(-(t - l) * 5) * math.sin((t - l) * 17) * 6 for l in LOCK if t > l); pt = ease((t - POINT[0]) / .95) * (1 - ease((t - T0[1] - .9) / .8))
        az = math.pi / 2 + (AZ[1] - math.pi / 2) * ease((t - POINT[0]) / 1.25) * (1 - ease((t - T0[1] - .7) / 1.0)) + .035 * math.sin(t * 2.3); lean = pt * math.radians(98); d = np.array([math.cos(az) * math.sin(lean), math.sin(az) * math.sin(lean), math.cos(lean)])
        x = np.cross(d, UP) if pt > .02 else np.array([math.sin(az), -math.cos(az), 0]); x /= np.linalg.norm(x) + 1e-9; z = np.cross(x, d); R = np.c_[x, d, z]; sp = math.radians(38) * math.sin(t * .9 + .4) + s.face; up = ease((t - GO) / .5) * 10 + ss(GO + .45, GO + 1.15, t) ** 2 * 1500
        spin = axis([0, 1, 0], sp * (1 - pt) + 1.35 * pt); R = R @ spin; c = np.array([0, 0, z0 + 3 * math.sin(t * 1.1) - hit + up - (6 * ss(GO - .5, GO, t))]); M = np.eye(4); M[:3, :3] = R * s.k['sc']; M[:3, 3] = c - M[:3, :3] @ [0, s.mid, 0]; return M
    def src(s, x):   # where a shard sets out from
        i = s.st[x.part]; r = rnd(100 * x.part + x.j); a = AZ[i] + r.normal(0, .16)
        if s.kind == 'soul' and i == 2: a = AZ[i] + (x.j % 3) * 2.09
        if s.kind == 'wand' and i == 1: a = AZ[i] + x.j * 1.57
        R = r.uniform(300, 400); return np.array([math.cos(a) * R, math.sin(a) * R, 620. if (s.kind == 'spear' and i == 0) else 14.])
    def shard(s, x, t, M):
        i = s.st[x.part]; r = rnd(100 * x.part + x.j + 7); t0 = T0[i] + .30 * x.j / max(1, x.n - 1) * (1 if x.n > 1 else 0); u = (t - t0) / FLY * 1.0
        if u <= 0: return None, 0, 0
        lk = LOCK[i]; out = x.c - s.pc[x.part]; out = out * .28 / 1.0 + r.normal(0, 1, 3) * [1.4, 1.2, 1.4] / max(1, s.k['sc'] ** .8); gap = 1 - ease((t - lk + .09) / .09) if t > lk - .12 else 1.
        if s.kind == 'slayer' and i == 0: gap = max(gap, (1 - ease((t - LOCK[1] + .10) / .10)) * .62)   # (the blade's shards hang apart until the heat welds them)
        e = ease(u); tgt = (M @ np.r_[x.c + out * gap, 1])[:3]; a = s.src(x); h = np.linalg.norm(tgt - a); mid = (a + tgt) / 2 + [0, 0, h * .30] + r.normal(0, 40, 3) * [1, 1, .3]; p = (1 - e) ** 2 * a + 2 * e * (1 - e) * mid + e * e * tgt
        W = axis(r.normal(0, 1, 3), (1 - e) * r.uniform(5, 9)) @ axis(r.normal(0, 1, 3), gap * r.uniform(-.22, .22)); B = M[:3, :3] @ W; m = np.eye(4); m[:3, :3] = B * float(ss(0, .10, u)); m[:3, 3] = p - m[:3, :3] @ x.c; return m, e, u

def stream(du, r, P, cols, n, sp, size=.8, life=.22, wob=2.2):
    """n fine grains set moving along a path (m x 3), brightest at its head"""
    m = len(P); 
    if m < 3 or np.linalg.norm(P[-1] - P[0]) < 4: return
    i = np.minimum((r.random(n) ** .7 * (m - 1)).astype(int), m - 2); d = P[i + 1] - P[i]; d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-6; c = np.array(cols)[r.integers(0, len(cols), n)]
    du.sparks(P[i] + d * r.uniform(0, 5, (n, 1)) + r.normal(0, wob, (n, 3)), d * sp + r.normal(0, sp * .07, (n, 3)), r.uniform(.5, 1.3, n) * life, r.uniform(.5, 1.2, n) * size, c, 0., .8)

def sound(kind):
    """its own sound on every beat, made of the mod's own recordings"""
    n = int(END * 44100); T = np.zeros(n); H = A.load
    def get(k):
        try: return H(k)
        except StopIteration: H.c[k] = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', str(next((ROOT / 'assets/sound').glob(f'**/{k}.wav'))), '-ac', '1', '-ar', '44100', '-f', 's16le', '-'], capture_output=True, check=True).stdout, '<i2') / 32768.; return H.c[k]
    def put(a, at, v=1., fi=.004, fo=.25, dur=None, rate=1.):
        a = np.array(get(a) if isinstance(a, str) else a, float)
        if rate != 1: a = np.interp(np.arange(0, len(a) - 1, rate), np.arange(len(a)), a)
        a = a[:int(dur * 44100)] if dur else a; a = a / (np.abs(a).max() + 1e-6) * v; q = min(len(a), int(fi * 44100)); a[:q] *= np.linspace(0, 1, q); q = min(len(a), int(fo * 44100)); a[len(a) - q:] *= np.linspace(1, 0, q) ** 1.5; k = int(max(at, 0) * 44100); a = a[:max(0, n - k)]; T[k:k + len(a)] += a
    put(np.tile(get('freed_a'), 4), 0, .16, 1.2, 1.5, END); C_ = dict(soul=('brew_boneburst_1', .55), spear=('javelin_draw_1', .5), wand=('mutagen_draw_1', .5), slayer=('slayer_draw_1', .5))[kind]
    for i, l in enumerate(LOCK):
        big = 1.5 if i == 4 else 1.; put(A.stonehit(40 + i, 1.2 * big), l - .01, .34 * big); put(f'arcane_impact_{1 + i % 3}', l - .02, .30 * big, .002, .6); put(f'soul_fly_{1 + i % 3}', T0[i], .20, .25, .5)
        if K[kind]['step'][i] is not None: put(C_[0], l - .10, C_[1] * .8, .01, .5)
    put('soul_fly_2', POINT[0] + .4, .10, .4, .8, None, .7)
    if kind == 'soul': [put(f'soul_torn_{1 + j % 2}', T0[3] + .1 + j * .19, .15, .05, .5, None, .9 + .06 * (j % 5)) for j in range(6)]
    if kind == 'spear': [put(f'sp_ice_{j % 5}', T0[1] + .25 + j * .22, .22, .01, .3) for j in range(5)]; put('night_thunder_1', T0[4] + .2, .2, .5, 1.2, 2.2)
    if kind == 'wand': [put(f'alch_draw_{j % 3}', T0[3] + j * .3, .24, .05, .4) for j in range(5)]; put('voidglass_break_1', LOCK[2] - .01, .14, .001, .5, None, 1.3)
    if kind == 'slayer': [put(f'shadowfire_impact_{1 + j % 3}', T0[1] + .2 + j * .2, .26, .05, .6) for j in range(6)]; put('hit_steampump', T0[2] + .4, .34, .15, .9); [put('slayer_draw_1', T0[3] + .26 * (j + 1), .26, .001, .25, .35, 1.0 + .05 * j) for j in range(6)]
    put('night_thunder_1', GO + .42, .55, .002, 1.2, 1.9); put('arcane_impact_1', GO + .45, .45, .002, .8); T = np.tanh(T * 1.15); T[:4000] *= np.linspace(0, 1, 4000); T[-15000:] *= np.linspace(1, 0, 15000)
    with wave.open(str(D / f'{kind}.wav'), 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(44100); w.writeframes((T * .92 * 32767).astype('<i2').tobytes())
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(D / f'{kind}_mute.mp4'), '-i', str(D / f'{kind}.wav'), '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart', str(D / f'{kind}.mp4')], check=True); print(kind, 'peak', round(float(np.abs(T).max()), 2))

def label(I, big, small, a):
    J = I.copy(); cv2.putText(J, small, (54, 640), cv2.FONT_HERSHEY_DUPLEX, .52, (170, 184, 206), 1, cv2.LINE_AA); cv2.putText(J, big, (52, 676), cv2.FONT_HERSHEY_DUPLEX, 1.0, (238, 241, 248), 1, cv2.LINE_AA); return cv2.addWeighted(J, a, I, 1 - a, 0)

def run(kind):
    W = Wonder(kind); k = W.k; S = A.Stage(); du = Dust(3); r = rnd(9); dt = 1 / FPS; n = int(END * FPS); st = [float(x) for x in os.environ.get('STILL', '').split(',') if x]; WK = []; col = k['col']; last = {}; step = int(os.environ.get('STEP', '1'))
    pp = None if st else subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{A.WD}x{A.HT}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '17', '-pix_fmt', 'yuv420p', str(D / f'{kind}_mute.mp4')], stdin=subprocess.PIPE); SZ = k['sc'] * (W.hi - W.lo)
    for f in range(n):
        t = f * dt; M = W.pose(t); on = lambda y, x=0, z=0: (M @ np.array([x, y, z, 1.]))[:3]; cen = on(W.mid); glo = []; L = []; flash = sum(math.exp(-(t - l) * 11) for l in LOCK if t > l)
        done = lambda i: float(ss(LOCK[i] - .02, LOCK[i] + .25, t)); have = lambda q: t > T0[W.st[q]]
        # ---- what each shard is doing
        DR = []
        for x in W.S:
            m, e, u = W.shard(x, t, M)
            if m is None: continue
            DR.append((x, m)); p = (m @ np.r_[x.c, 1])[:3]; key = (x.part, x.j)
            if e < .999 and key not in WK:
                if u < 2 * dt / FLY + .001 and x.name[-1] not in 'B': i = W.st[x.part]; a = W.src(x); A.burst(du, a, 26, 150, np.array(k['dust']) * .0 + col * .9 + .1, (.4, 1.0), .8); 
                if u < 2 * dt / FLY + .001 and W.src(x)[2] < 100: a = W.src(x); q = r.normal(0, 1, (7, 3)) * [40, 40, 14] + [0, 0, 34]; du.puffs(a + q * .3, q, r.uniform(.8, 1.6, 7), r.uniform(12, 24, 7), np.array(k['dust']), .38)
                if key in last: v = (p - last[key]) / dt; du.sparks(p + r.normal(0, 2.2, (2, 3)), v * .10 + r.normal(0, 16, (2, 3)), r.uniform(.35, .8, 2), r.uniform(.35, .8, 2), col * 1.5 + .15, -60, 1.2)
                last[key] = p
        # ---- each lock: the clang, its sparks, its ring of dust off the altar
        for i, l in enumerate(LOCK):
            if l <= t < l + dt - 1e-9:
                q = k['step'][i]; at = on(W.pc[q][1]) if q is not None else cen; big = 1.6 if i == 4 else 1.; A.burst(du, at, int(170 * big), 330 * big, col * 1.7 + .2, (.4, 1.2), .95, -300); A.ringspark(du, 60, int(60 * big), 150, 60, A.BC, 8); A.ringdust(du, 190, int(16 * big), 90, 16, 26, .26)
        # ---- the steps that bring no part
        gl, cl, heat, hy, hc = 0., W.lo - 20, 0., 1e3, np.ones(3); gc = col.copy(); GHO = []; X = []; fl = lambda s_: .9 + .1 * math.sin(t * 9 + s_)
        if kind == 'soul':
            u = (t - T0[3]) / (LOCK[3] - T0[3]); gl = .22 * done(0) + 1.7 * float(ss(.35, .8, u)) + .6 * done(4); cl = W.lo - 12 + (58 - W.lo + 24) * float(ss(.45, 1.0, u)) if t < T0[4] else 62 + 60 * done(4); gl = gl if t > T0[3] else 0
            for j in range(20):   # (twenty souls stream in: each a thread of light with its own head)
                s0 = T0[3] - .25 + j * .058; q = np.clip((t - s0 - np.linspace(0, .30, 22)) / .95, 0, 1); a0 = AZ[3] + (j * 2.399) % 6.283; R0 = 330 * (1 - q) ** 1.1 + 4; aa = a0 + q * 2.6; Z = 30 + 90 * (j % 5) / 4 * (1 - q) + (cen[2] - 40 + 9 * (j % 9) - 30) * ss(0, 1, q); P = np.c_[np.cos(aa) * R0, np.sin(aa) * R0, Z]; g = np.linspace(1, 0, 22) * (q < 1) * (q > 0)
                if g.max() > 0 and np.ptp(P, 0).max() > 1: glo.append(tube(P, .55 * g ** 1.5 + .02, (VIO * .9 + .25)[None] * g[:, None], 6)); stream(du, r, P[::-1], [VIO * 1.8, VIO * 1.2, np.array([1.2, .95, 1.6])], 5, 150, .8, .4, 1.6)
        if kind == 'spear':
            u = (t - T0[3]) / (LOCK[3] - T0[3]); gl = 1.5 * float(ss(.05, .3, u)) + .7 * done(4); cl = W.lo - 14 + (W.hi - W.lo + 30) * float(ss(.10, 1.0, u)); ec = [ORG, BLU, np.array([.65, .45, 1.]), np.array([.65, .9, 1.])]
            if 0 < u < 1.25:   # (four elements wind up the haft, each its own thread)
                for j in range(4): y = np.linspace(W.lo, min(cl, W.hi), 60); a = y * .13 + j * 1.571 + t * 3; w = 5.5 + 1.5 * np.sin(y * .2 + j); P = np.array([on(b, math.cos(c) * z, math.sin(c) * z) for b, c, z in zip(y, a, w)]); g = np.exp(-(cl - y) / 30) * float(1 - ss(1.0, 1.25, u)); glo += [tube(P, .8 * g + .02, ec[j][None] * 1.5 * g[:, None], 6), tube(P, .28 * g + .02, np.ones((60, 3)) * 1.1 * g[:, None], 5)]
            if T0[1] + .2 < t < LOCK[1] + .1 and f % 2 == 0:   # (the ice still breaking off the spearhead)
                for x, m in DR:
                    if x.part == 1 and x.name.endswith('F'): p = (m @ np.r_[x.c, 1])[:3]; du.sparks(p + r.normal(0, 5, (3, 3)), r.normal(0, 60, (3, 3)), r.uniform(.4, .9, 3), r.uniform(.8, 1.5, 3), np.array([.6, .85, 1.1]), -420, .6)
            g5 = (t - T0[4]) / (LOCK[4] - T0[4])
            if 0 < g5 < 1.2: Mg = M.copy(); e = ease(min(g5, 1)); Mg[:3, 3] += np.array([math.cos(AZ[4]) * 260 * (1 - e), math.sin(AZ[4]) * 260 * (1 - e), 60 * (1 - e)]) ; Mg[:3, :3] = Mg[:3, :3] @ axis([0, 1, 0], (1 - e) * 5); GHO.append((Mg, BLU, 1.5 * float(ss(0, .25, g5)) * float(1 - ss(1.0, 1.2, g5))))
        if kind == 'wand':
            u = (t - T0[3]) / (LOCK[3] - T0[3]); gl = .9 * done(2) + .7 * done(4); j = max(0, (t - T0[2]) / .55) if t < T0[3] else 9 + max(0, (t - T0[3]) / .30) if t < LOCK[3] else 9 + (LOCK[3] - T0[3]) / .30 + (t - LOCK[3]) / 1.5; a, b = VEN[int(j) % 6], VEN[(int(j) + 1) % 6]; gc = a + (b - a) * ease(j % 1); col = gc if t > LOCK[2] else k['col']
            m5 = (t - T0[4]) / (LOCK[4] - T0[4])
            if 0 < m5 < 1.02:   # (the Matriarch's six venoms wound into the ball, the six colours one after another)
                for j2 in range(6): s_ = np.linspace(max(0, m5 * 1.3 - .45), min(1, m5 * 1.3), 30); a = AZ[4] + j2 * 1.047 + s_ * 5; ball = on(14.8); P = ball + np.c_[np.cos(a) * 150 * (1 - s_) ** 1.3, np.sin(a) * 150 * (1 - s_) ** 1.3, 60 * np.sin(s_ * 3.1 + j2) * (1 - s_)]; stream(du, r, P, [VEN[j2] * 1.4, VEN[j2]], 12 if s_[-1] < 1 or m5 < .95 else 0, 210, 1.1, .3, 2.4)
            if -.1 < u < 1.05:   # (the four cauldrons' brews pour up into the ball)
                for j2 in range(4): s_ = np.linspace(0, 1, 40); z = float(ss(0, .45, u)); z2 = float(ss(.65, 1.05, u)); s_ = z2 + (z - z2) * s_; a = AZ[3] + j2 * 1.571; ball = on(14.8); P = np.c_[np.cos(a + s_ * 1.6) * 230 * (1 - s_) ** 1.2, np.sin(a + s_ * 1.6) * 230 * (1 - s_) ** 1.2, 20 + (ball[2] - 20) * s_ ** .7 + np.sin(s_ * 14 + t * 6) * 3] + np.outer(s_ ** 3, [ball[0], ball[1], 0]); w = 1.9 * np.sin(np.pi * np.linspace(.04, .96, 40)) ** .5 * (1 - .5 * s_); vc = VEN[(j2 + 1) % 6]; ok = z > z2 + .01; stream(du, r, P, [vc * 1.5, vc * 1.0, vc * 1.6 + .25], 16 if ok else 0, 190, 1.25, .30, 2.6); glo += [tube(P, w * .28, np.repeat(vc[None] * .55, 40, 0), 6)] if ok else []
        if kind == 'slayer':
            u, q_, w_ = (t - T0[1]) / (LOCK[1] - T0[1]), t - T0[2], (t - T0[3]) / (LOCK[3] - T0[3]); heat = 1.15 * float(ss(.25, .95, u)) * float(1 - ss(.55, 1.5, q_)); hc = np.array([1., 1., 1.]); gl = 1.6 * float(ss(.0, .3, w_)) + .7 * done(4); cl = 14 + (W.hi + 14 - 14) * float(ss(.1, 1., w_)); hy = W.hi + 20 - (W.hi - 5) * float(ss(.45, 1.35, q_)) if q_ > 0 else 1e3
            if -.05 < u < 1.1:   # (six shouts' dark fire driven into the steel)
                for j in range(6): s_ = np.linspace(0, 1, 46); z, z2 = float(ss(0, .5, u - j * .035)), float(ss(.7, 1.1, u)); s_ = z2 + (z - z2) * s_; a = AZ[1] + j * 1.047; tg = on(22 + 11 * j); P = np.c_[np.cos(a) * 200 * (1 - s_), np.sin(a) * 200 * (1 - s_), 30 + (tg[2] - 30) * s_ ** .8] + np.outer(s_ ** 3, [tg[0], tg[1], 0]) + np.c_[np.sin(s_ * 21 - t * 13 + j), np.cos(s_ * 19 - t * 12 + j), np.sin(s_ * 17 - t * 11)] * (4 * np.sin(np.pi * s_))[:, None]; ok = z > z2 + .01; stream(du, r, P, [np.array([.42, .10, .95]), np.array([1.5, .55, .14]), np.array([1.2, .36, .10]), np.array([.28, .07, .62])], 24 if ok else 0, 230, 1.25, .28, 4.2); ok and f % 4 == 0 and du.puffs(P[r.integers(0, 46, 2)], r.normal(0, 12, (2, 3)) + [0, 0, 26], r.uniform(.6, 1.1, 2), r.uniform(7, 13, 2), np.array([.10, .07, .13]), .5)
            if .45 < q_ < 1.5:   # (the quench: steam rolls off as the cold runs down the steel)
                p = on(hy, 0, 0); m_ = 3; d = r.normal(0, 1, (m_, 3)) * [46, 46, 10] + [0, 0, 46]; du.puffs(p + r.normal(0, 5, (m_, 3)), d, r.uniform(1.0, 2.0, m_), r.uniform(11, 22, m_), np.array([.62, .66, .72]), .30); du.sparks(p + r.normal(0, 3, (5, 3)), r.normal(0, 90, (5, 3)), r.uniform(.2, .5, 5), r.uniform(.4, .8, 5), np.array([1.5, .8, .3]), -240, 1.)
            if 0 < w_ < 1.02 and int((t - T0[3]) / .26) != int((t - dt - T0[3]) / .26): p = on(min(cl, W.hi - 4)); A.burst(du, p, 60, 260, np.array([2.0, 1.2, .45]), (.25, .8), .9, -420); flash = max(flash, .5)
            if t > LOCK[4] and f % 2 == 0: y = r.uniform(18, W.hi, 3); P = np.array([on(b, -2) for b in y]); du.sparks(P, r.normal(0, 9, (3, 3)) + [0, 0, 42], r.uniform(.5, 1.1, 3), r.uniform(.5, 1.0, 3), GLD * 1.7, 30, .8)
        if t > LOCK[4] and kind != 'slayer' and f % 3 == 0: P = np.array([on(b, r.normal(0, 3) / k['sc'], r.normal(0, 2) / k['sc']) for b in r.uniform(W.lo, W.hi, 3)]); du.sparks(P, r.normal(0, 8, (3, 3)) + [0, 0, 22], r.uniform(.6, 1.3, 3), r.uniform(.4, .8, 3), col * 1.5 + .1, 10, .8)
        # ---- the heart's light holding it up, and its finger when it points
        have0 = float(ss(T0[0] + .4, LOCK[0], t)) * float(1 - ss(GO, GO + .4, t))
        if f % 2 == 0 and have0 > .1: a = r.uniform(0, 6.28, 2); du.sparks(np.c_[np.cos(a) * 9, np.sin(a) * 9, np.full(2, HZ + 22)], np.c_[np.cos(a) * 3, np.sin(a) * 3, r.uniform(22, 46, 2)], r.uniform(.6, 1.2, 2), r.uniform(.35, .7, 2), A.BC * .9, 6, .5)
        pt = float(ss(POINT[0] + .8, POINT[0] + 1.15, t)) * float(1 - ss(T0[1] + .2, T0[1] + .7, t)); top = max(x.c[1] for x, m in DR) if DR else W.mid; tip = on(max(top, W.mid * .2 + top * .8) + 6 / k['sc']); d = M[:3, 1] / np.linalg.norm(M[:3, 1])
        if pt > .01: s_ = np.linspace(0, 1, 40); run_ = np.exp(-((s_ - (t * .9) % 1.25) / .10) ** 2); P = tip + np.outer(s_, d) * 330 + np.c_[s_ * 0, s_ * 0, np.sin(s_ * 9 + t * 3) * 1.5 - 60 * s_ ** 2]; g = (.22 + 1.3 * run_) * (1 - s_) ** .7 * pt; glo += [tube(P, .35 + .7 * run_, (k['col'] * .9)[None] * g[:, None], 6), tube(P, .2 + .2 * run_, np.ones((40, 3)) * g[:, None] * .7, 5)]
        if GO + .45 < t < GO + 1.4:   # (won: it goes to High Hrothgar)
            q = t - GO - .45; g = float(1 - ss(.10, .75, q)); top_ = min(1500, cen[2] - 40)
            if q < .42: stream(du, r, np.c_[np.zeros((12, 2)), np.linspace(HZ + 60, max(HZ + 80, top_), 12)], [k['col'] * 1.5, k['col'] * .9], 24, 420, 1.0, .7, 5)
            if .05 < q < .55 and top_ > HZ + 140: glo.append(A.bolt((0, 0, HZ + 40), (0, 0, top_), 40 + int(q * 18), .05, 6, 2.6, k['col'] * 1.2 + .08, 5, g))
            if q < dt: A.burst(du, [0, 0, HZ + 130], 420, 460, k['col'] * 1.8 + .2, (.6, 1.8), 1.1, -120); A.ringdust(du, 150, 26, 170, 20, 34, .30)
        li = (.35 * have0 + .9 * flash + .55 * gl * have0) + (1.4 * heat if kind == 'slayer' else 0); lc = (gc if kind == 'wand' else np.array([1.4, .55, .15]) if heat > .2 else col); L.append((cen + [0, -34, 0], lc * li * (.35 if kind == 'soul' else 1.0))); w = .95 + .1 * math.sin(t * 1.25)
        def solid(s, VP, shadow):
            if shadow:
                for x, m in DR: DEP['M'].write(m.T.astype('f4').tobytes()); x.dv.render()
                return
            U = WP; U['VP'].write(VP.T.astype('f4').tobytes()); U['SVP'].write(s.SVP.T.astype('f4').tobytes()); U['eye'], U['sun'] = tuple(s.eye), tuple(A.SUN); A.ST.use(3); U['sm'], U['td'], U['tn'] = 3, 0, 1; LL = (A.centre(A.B_, .8) + [(p_, c_ * .22) for p_, c_ in L] + X)[:8]; U['nl'] = len(LL); U['lp'] = [tuple(map(float, l[0])) for l in LL] + [(0, 0, 0)] * (8 - len(LL)); U['lc'] = [tuple(map(float, l[1])) for l in LL] + [(0, 0, 0)] * (8 - len(LL))
            U['mask'], U['secs'], U['heat'], U['heaty'], U['hcol'], U['fade'], U['climb'] = k['mask'], t, float(heat), float(hy), tuple(hc), 1., float(cl)
            for x, m in DR:
                U['M'].write(m.T.astype('f4').tobytes()); x.tex[0].use(0); x.tex[1].use(1); U['tg'] = 2; kind == 'slayer' and runes().use(2); gls = x.name == 'RM_x2'; U['glassy'] = (.12 + .88 * done(2)) if gls else 0.; U['gcol'] = tuple(map(float, gc)); U['glow'] = float(gl) if kind != 'wand' else 0.; U['metal'] = k['metal'] if not (kind == 'wand' and x.part == 0) else .25; U['tint'] = (.46,) * 3 if kind == 'slayer' and x.part == 0 else (.74,) * 3 if kind == 'soul' else (1.,) * 3; U['flash'] = float(.10 * flash) if t > LOCK[W.st[x.part]] else 0.; x.va.render()
        F = dict(M=A.rest(t), light=lambda p: dict(gain=w + .5 * flash, blue=1), lights=A.centre(A.B_, 1.05 * w) + L, glo=glo, dust=du, solid=solid, shake=.0016 * sum(math.exp(-(t - l) * 9) for l in LOCK if t > l)); du.step(dt)
        if GHO: F['fxm'] = []; F['ghost'] = GHO
        if f and f % 200 == 0 and pp: print(f, flush=True)
        if (st and not any(abs(x - t) < dt / 2 for x in st)) or (step > 1 and f % step): continue
        a = -.30 + .62 * t / END; zo = float(ss(LOCK[4] + .1, LOCK[4] + 1.2, t)) * float(1 - ss(GO - .1, GO + .7, t)); R = 455 - 105 * zo; tz = 232 + 24 * zo + 60 * float(ss(GO + .4, GO + 1.1, t)); S.cam((math.sin(a) * R, -math.cos(a) * R, 206 + 30 * zo), (0, 0, tz), 44)
        F['ghostdraw'] = lambda s, VP: [(GH['VP'].write(VP.T.astype('f4').tobytes()), GH.__setitem__('eye', tuple(s.eye)), GH['M'].write(m.T.astype('f4').tobytes()), GH.__setitem__('col', tuple(map(float, c))), GH.__setitem__('k', float(g)), GH.__setitem__('secs', t), [x.gh.render() for x in W.S]) for m, c, g in GHO]
        I = S.draw(F, t); fd = min(1, t / .3, (END - t) / .35); I = (I * max(fd, 0)).astype(np.uint8) if fd < 1 else I; I = np.ascontiguousarray(I)
        i = max([j for j in range(5) if t > T0[j] - .15] + [0]); a_ = float(ss(T0[i] - .15, T0[i] + .15, t)); big, sm = k['say'][i], f'{k["title"]}   {i + 1} of 5'
        if POINT[0] + .3 < t < T0[1] - .15: big, sm, a_ = 'It points at the next piece', k['title'], float(ss(POINT[0] + .3, POINT[0] + .6, t))
        if t > LOCK[4] + .9: big, sm, a_ = k['won'], 'It is won, and waits in High Hrothgar', float(ss(LOCK[4] + .9, LOCK[4] + 1.2, t))
        I = label(I, big, sm, a_)
        if st: Image.fromarray(I).save(D / f'st_{kind}_{t:05.2f}.jpg', quality=90)
        else: pp.stdin.write(I.tobytes())
    if pp: pp.stdin.close(); pp.wait(); print(kind, 'drawn'); sound(kind)
if __name__ == '__main__': [run(x) for x in sys.argv[1:]]
