"""(Noah, Dec 25, 9A 10C) a shrine of its own for each wonder, its shape taken from the wonder and its quest; the wonder hangs over it as itself, never greyed, and the shrine lights
one of its five parts for every step done.  soul: five ribs, a skull at each foot. spear: a crown of five split storm stones. wand: five flasks on brass arms. slayer: an anvil and
five bowls of coal.
    python3 tools/shrines.py          build/shrines/shrines.mp4      (STILL=2,6.5 for frames only; CUT=1 carves again)"""
import math, os, pathlib, subprocess, sys, wave
import numpy as np, moderngl
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, str(pathlib.Path(__file__).parent)); import armview as A, aura as U, timepillar as TP, bonekit as BK, boneurn as BU
from aura import C, LIT, WORLD, POST, bt
from bonekit import smin, smax, ell, cone, path
from skimage.measure import marching_cubes
O = U.ROOT / 'build/shrines'; O.mkdir(exist_ok=True); D = U.ROOT / 'build/wonderbuild'; WD, HT, FPS, SS = 1280, 720, 60, 2; sm = lambda x: (lambda q: q * q * (3 - 2 * q))(np.clip(x, 0, 1)); vn = TP.vnoise
VIO, BLU, GLD = np.array([.50, .20, 1.]), np.array([.20, .52, 1.]), np.array([1., .47, .13]); VEN = np.array([[.35, .95, .10], [.95, .30, .08], [.25, .65, 1.], [.70, .25, 1.], [.95, .78, .20]])
KIND = ['soul', 'spear', 'wand', 'slayer']; ANG = np.array([90, 162, 234, 306, 18.]) * math.pi / 180 + math.pi / 5   # (a gap toward the one who comes)
INFO = dict(soul=("THE BONELORD'S GREATBLADE", 'five ribs, five skulls', VIO, 104., 1), spear=('THE SPECTRAL JAVELIN', 'a crown of split storm stone', BLU, 116., 2), wand=('THE CATALYST WAND', 'five flasks on arms of brass', VEN[0], 74., 3), slayer=('THE DRAGON SLAYER', 'an anvil and five bowls of coal', GLD, 112., 4))
def turn(P, a): c, s = math.cos(a), math.sin(a); return np.stack([P[..., 0] * c + P[..., 1] * s, -P[..., 0] * s + P[..., 1] * c, P[..., 2]], -1)
def oct_(P, a): x, y = np.abs(P[..., 0]), np.abs(P[..., 1]); return np.maximum.reduce([x - a, y - a, (x + y) * .7071 - a])
def box(P, c, h, r=.8): q = np.abs(P - np.array(c)) - np.array(h) + r; return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - r
def dais(P): z = P[..., 2]; return np.maximum(np.minimum(np.maximum(oct_(P, 52), z - 5), np.maximum(oct_(P, 45), z - 11)), -z) + .4 * vn(P, 6., 3) + .6 * vn(P, 19., 4)
spl = lambda p, r, m=15: BU.fine_(p, r, m)
def parts(kind):
    """-> [(distance field, what it is made of, which step lights it)]: 0 stone 1 bone 2 brass 3 glass 4 iron 5 coal 6 a light in a socket"""
    L = [(dais, 0, 0)]
    if kind == 'soul':
        for i, a in enumerate(ANG):
            rib = lambda P, a=a: path(turn(P, a), *spl([(33, 0, 9), (43, 0, 28), (45, 0, 50), (37, 0, 72), (22, 0, 88), (12, 0, 93)], [3.7, 2.7, 2.6, 2.2, 1.5, .25])) + .22 * vn(P, 2.6, 20 + i); b = a + math.pi / 5; hed = lambda P, a=b: np.maximum(BU.sk((turn(P, a) - [31., 0, 20.2]) / 1.9) * 1.9, 10.5 - P[..., 2]); L += [(rib, 1, i + 1), (hed, 1, i + 1), (lambda P, a=b: np.minimum(*[np.linalg.norm(turn(P, a) - [31. + 3.0, 2.75 * s, 20.3], axis=-1) - 1.35 for s in (-1, 1)]), 6, i + 1)]
    if kind == 'spear':
        r = np.random.default_rng(6)
        for i, a in enumerate(ANG):
            h = [74, 58, 82, 52, 66][i]; tl = .20 + .05 * (i % 3); pl = [(math.cos(q) * w, math.sin(q) * w, w) for q, w in zip(np.arange(6) * 1.047 + r.uniform(-.3, .3, 6), r.uniform(7.2, 10.5, 6))]
            def st(P, a=a, h=h, tl=tl, pl=pl):
                q = turn(P, a) - [33, 0, 9]; x = q[..., 0] - np.sin(tl) * q[..., 2]; z = q[..., 2]; k = 1 - .62 * np.clip(z / h, 0, 1.2) ** 1.3; d = np.maximum.reduce([(x * nx + q[..., 1] * ny) / w - w * k for nx, ny, w in pl]); d = np.maximum(d, (z - h - .55 * x + .4 * q[..., 1]) * .8); d = np.maximum(d, -3 - z); sp = np.abs(q[..., 1] + 1.5 * vn(P, 7., 40) + .10 * (z - h * .6)) - (.45 + 2.1 * np.clip((z - h * .30) / h, 0, 1)); return smax(d, -np.maximum(sp, h * .26 - z), .5) + .7 * vn(P, 7., 41) + .35 * vn(P, 2.8, 42)
            L.append((st, 0, i + 1))
        L.append((lambda P: np.maximum(path(P, *spl([(0, 0, 10), (0, 0, 17)], [15, 9])), -cone(P, (0, 0, 12), (0, 0, 30), 2, 6)) + .7 * vn(P, 5., 43), 0, 0))
    if kind == 'wand':
        L.append((lambda P: path(P, *spl([(0, 0, 10), (0, 0, 15), (0, 0, 24), (0, 0, 33), (0, 0, 38)], [12, 7, 4.2, 5.5, 8.5])) + .2 * vn(P, 4., 50), 0, 0)); L.append((lambda P: np.minimum.reduce([np.hypot(np.hypot(P[..., 0], P[..., 1]) - r, P[..., 2] - z) - w for r, z, w in ((8.8, 38.5, 1.0), (4.9, 24, .8), (10.5, 13.5, .9))]), 2, 0))
        for i, a in enumerate(ANG):
            h = [34, 42, 31, 45, 37][i]; c = (33, 0, h)
            L.append((lambda P, a=a, h=h: np.minimum.reduce([path(turn(P, a), *spl([(4, 0, 27), (14, 0, 21), (26, 0, h - 18), (33, 0, h - 9.2)], [1.5, 1.25, 1.1, 1.3])), np.maximum(np.hypot(np.hypot(turn(P, a)[..., 0] - 33, P[..., 1] * 0 + turn(P, a)[..., 1]) - 5.2, P[..., 2] - h + 6.) - .85, -99)] + [path(turn(P, a) - [33, 0, h], [(math.cos(q) * 3, math.sin(q) * 3, -9.4), (math.cos(q) * 7.6, math.sin(q) * 7.6, -3), (math.cos(q) * 7.9, math.sin(q) * 7.9, 1.8)], [.75, .6, .35]) for q in np.arange(4) * math.pi / 2 + .6]), 2, 0))
            L.append((lambda P, a=a, h=h: smin(ell(turn(P, a) - [33, 0, h], (0, 0, -.5), (7.4, 7.4, 7.8)), path(turn(P, a) - [33, 0, h], [(0, 0, 5), (0, 0, 13)], [2.6, 2.3]), 2.2), 3, i + 1)); L.append((lambda P, a=a, h=h: np.minimum(np.hypot(np.hypot(turn(P, a)[..., 0] - 33, turn(P, a)[..., 1]) - 2.5, P[..., 2] - h - 13) - .75, path(turn(P, a) - [33, 0, h], [(0, 0, 13), (0, 0, 16.5)], [1.9, 2.3])), 2, 0))
    if kind == 'slayer':
        def anvil(P):
            x, y, z = P[..., 0], P[..., 1], P[..., 2]; k = np.clip(np.sin(np.pi * np.clip((z - 11) / 28, 0, 1)), 0, 1) ** .8; w = 15 - 8.5 * k; l = 21 - 9.0 * k; b = np.maximum.reduce([np.abs(y) - w * .72, np.abs(x) - l, 10 - z, z - 39]) * .85; t = box(P, (0, 0, 43), (24, 9.5, 5), 1.); hn = path(P, *spl([(22, 0, 43.4), (33, 0, 44.2), (43, 0, 46.8)], [5.0, 3.6, .4])); hl = box(P, (-26, 0, 45), (7, 7.5, 3), .8); return smin(smin(b, t, 1.6), smin(hn, hl, .4), 1.) + .30 * vn(P, 3.6, 60) + .35 * vn(P, 11., 61)
        L.append((anvil, 4, 0))
        for i, a in enumerate(ANG):
            bowl = lambda P, a=a: np.minimum(np.maximum(np.maximum(ell(turn(P, a), (34.5, 0, 25), (8.4, 8.4, 8.6)), P[..., 2] - 25.5), -ell(turn(P, a), (34.5, 0, 25.6), (7.1, 7.1, 7.2))), np.minimum(path(turn(P, a), *spl([(34.5, 0, 10), (34.5, 0, 13), (34.5, 0, 17.4)], [5.4, 2.4, 2.7])), np.hypot(np.hypot(turn(P, a)[..., 0] - 34.5, turn(P, a)[..., 1]) - 8., P[..., 2] - 25.2) - .8)) + .14 * vn(P, 2.4, 62)
            def coal(P, a=a, i=i): r = np.random.default_rng(70 + i); q = turn(P, a) - [34.5, 0, 23.4]; return np.minimum.reduce([box(q @ TP.U_rot(*r.uniform(-1, 1, 3)), (c * .1), (s, s * .8, s * .9), .5) for c, s in [(0, 0)] for _ in ()] + [box((q - np.array([math.cos(k * 2.4) * math.sqrt(k / 15) * 5.4, math.sin(k * 2.4) * math.sqrt(k / 15) * 5.4, 2.6 - 3.4 * k / 15 + r.uniform(-.4, .4)])) @ TP.U_rot(*r.uniform(-1.5, 1.5, 3)), (0, 0, 0), r.uniform(1.4, 2.3, 3), .55) for k in range(15)])
            L += [(bowl, 4, 0), (coal, 5, i + 1)]
    return L
def carve(kind):
    f = O / f'{kind}.npz'
    if f.exists() and not os.environ.get('CUT'): d = np.load(f); return d['v'], d['f'], d['m'], d['p']
    h = .62; hi = dict(soul=98, spear=98, wand=66, slayer=54)[kind]; g = [np.arange(-56, 56.1, h), np.arange(-56, 56.1, h), np.arange(-2, hi, h)]; P = np.stack(np.meshgrid(*g, indexing='ij'), -1).astype('f4'); L = parts(kind); DD = None; best = None
    V, F, M_, Pt = [], [], [], []; n0 = 0
    for fn, m, p in L:   # (each solid on its own, only where it is)
        d = np.asarray(fn(P[::4, ::4, ::4])); ok = np.argwhere(d < 6.); a, b = np.maximum(ok.min(0) * 4 - 6, 0), ok.max(0) * 4 + 7; Q = P[a[0]:b[0], a[1]:b[1], a[2]:b[2]]; d = np.asarray(fn(Q), 'f4'); v, fc, _, _ = marching_cubes(d, 0., spacing=(h,) * 3); v += [g[c][a[c]] for c in range(3)]; V.append(v); F.append(fc + n0); n0 += len(v); M_.append(np.full(len(v), m)); Pt.append(np.full(len(v), p))
    o = np.vstack(V), np.vstack(F), np.concatenate(M_), np.concatenate(Pt); np.savez(f, v=o[0], f=o[1], m=o[2], p=o[3]); print(kind, len(o[1]), 'faces', flush=True); return o
SH = C.program(vertex_shader='#version 330\nuniform mat4 VP; uniform vec3 at; in vec3 p, n; in vec2 k; out vec3 w, m, l; flat out ivec2 mp; void main(){ l=p; w=p+at; m=n; mp=ivec2(k+.5); gl_Position=VP*vec4(w,1); }', fragment_shader='#version 330\n' + LIT + '''
uniform float lit[6]; uniform vec3 pc[6]; uniform vec3 at; uniform vec3 lp[5]; in vec3 w, m, l; flat in ivec2 mp; layout(location=0) out vec4 o; layout(location=1) out vec4 gl;
float crk(vec3 a, float s, float th){ vec3 b=a+2.6*vec3(f3(a*.35),f3(a*.35+7.),f3(a*.35+13.)); return smoothstep(th,0.,abs(n3(b*s)-.5))*smoothstep(.34,.58,n3(a*s*.45+4.)); }
float hg(vec3 a){ int k=mp.x; if(k==0) return f3(a*.12)*1.4+f3(a*.5)*.40+f3(a*1.7)*.12; if(k==1) return f3(a*vec3(1.1,1.1,.35))*.55+f3(a*2.6)*.10-crk(a,.42,.035)*.30; if(k==2) return f3(a*.9)*.12+f3(a*3.)*.03; if(k==4) return f3(a*.45)*.55+f3(a*2.2)*.12; if(k==5) return f3(a*.8)*.8+f3(a*2.6)*.25; return 0.; }
void main(){ vec3 n=normalize(m), v=normalize(eye-w), a=l; int k=mp.x; float e=.16, z=hg(a); vec3 g=vec3(hg(a+vec3(e,0,0))-z,hg(a+vec3(0,e,0))-z,hg(a+vec3(0,0,e))-z)/e; g-=n*dot(n,g); vec3 g0=n; n=normalize(n-g*.62); float L=lit[mp.y]; vec3 K=pc[mp.y]; float t0=f3(a*.09+5.), t1=f3(a*.7), me=0., ro=30., sp=.10;
 vec3 d; if(k==0) d=mix(vec3(.050,.052,.060),vec3(.11,.11,.118),t0)*(.55+.9*t1); else if(k==1){ d=mix(vec3(.20,.155,.105),vec3(.46,.40,.31),smoothstep(.25,.7,t1))*(.6+.6*t0); d*=1.-.55*crk(a,.42,.035); } else if(k==2){ d=mix(vec3(.42,.26,.09),vec3(.12,.17,.12),smoothstep(.52,.70,f3(a*.5+2.))*.8); me=.8; ro=46.; sp=.8; } else if(k==3){ d=vec3(.014,.018,.02); ro=160.; sp=1.6; } else if(k==4){ d=mix(vec3(.050,.050,.056),vec3(.10,.060,.038),smoothstep(.45,.68,f3(a*.35))); me=.45; ro=36.; sp=.55; } else if(k==5) d=vec3(.018)+.03*t1; else d=vec3(.004);
 vec3 x=night(d*1.6*(1.-.5*me),n,w); vec3 h=normalize(ML+v); x+=vec3(.5,.62,.9)*pow(max(dot(n,h),0.),ro)*sp*(me>0.?.4+3.*d:vec3(1.))*moon(w,n); vec3 R=reflect(-v,n); x+=d*me*mix(vec3(.05,.07,.12),vec3(.45,.55,.8),smoothstep(-.2,.9,R.z)); 
 for(int i=0;i<5;i++){ vec3 q=lp[i]-w; float s=length(q); q/=s; float b=lit[i+1]*(k==1?.32:1.); x+=(d*(1.-.4*me)+.006)*pc[i+1]*b*max(dot(n,q)*.8+.2,0.)*5.5/(1.+s*s/110.); x+=pc[i+1]*b*sp*pow(max(dot(R,q),0.),ro*.5)*1.2/(1.+s*s/420.)*(me>0.?1.:.4); }
 vec3 G=vec3(0); float pu=.82+.18*sin(t*1.3+float(mp.y)*1.7);
 if(k==1){ float up=smoothstep(L*105.+6.,L*105.-10.,a.z); G=K*step(.001,L)*up*pu*(crk(a,.42,.040)*1.15+.25*crk(a,1.0,.05)+.03); }
 if(k==6) G=K*L*1.5*pu;
 if(k==0&&mp.y>0){ float up=smoothstep(L*95.+6.,L*95.-10.,a.z); float in_=smoothstep(.5,.15,abs(dot(g0,normalize(vec3(-a.y,a.x,0.)))))*0.; G=K*step(.001,L)*up*pu*(crk(a,.20,.026)*1.7+.5*crk(a,.55,.03)+.02); }
 if(k==3){ float lv=smoothstep(.25,-.25,a.z-(lp[max(mp.y-1,0)].z-at.z)-(L*12.5-8.6)-.25*sin(a.x*1.1+t*2.)); float sw=smoothstep(.25,.75,f3(vec3(a.xy*.28+vec2(sin(a.z*.3+t*.7),cos(a.z*.3+t*.6))*.5,a.z*.22-t*.22))); float f=pow(1.-abs(dot(n,v)),2.4); G=K*L*lv*(.10+.80*sw)*(1.-.55*f); x+=vec3(.42,.55,.75)*(f*.30+.10*pow(max(R.z,0.),6.)); }
 if(k==5){ float c=f3(a*.7+vec3(0,0,-t*.18)); G=K*L*(smoothstep(.34,.70,c)*1.05+.05)*(.8+.2*sin(t*2.+a.x))*vec3(1.,.62+.45*c,.5); }
 if(any(isnan(G))) G=vec3(0); if(any(isnan(x))) x=vec3(0); x+=G; o=vec4(x,1); gl=vec4(G*.75,1); }''')
SS_ = C.program(vertex_shader='#version 330\nuniform mat4 VP, M; in vec3 p; void main(){ gl_Position=VP*M*vec4(p,1); }', fragment_shader='#version 330\nvoid main(){}')
WW = C.program(vertex_shader='#version 330\nuniform mat4 VP, M; in vec3 p, n; in vec2 u; out vec3 w, m; out vec2 q; out vec3 l; void main(){ vec4 a=M*vec4(p,1); w=a.xyz; l=p; m=mat3(M)*n; q=u; gl_Position=VP*a; }', fragment_shader='#version 330\n' + LIT + '''
uniform sampler2D td, tn, tg; uniform float full, metal; uniform int kind, glass; uniform vec3 lp[5], pc[6]; uniform float lit[6]; in vec3 w, m, l; in vec2 q; layout(location=0) out vec4 o; layout(location=1) out vec4 gl;
void main(){ vec3 n=normalize(m), v=normalize(eye-w); if(dot(n,v)<0.) n=-n; vec3 b=texture(tn,q).rgb*2.-1.; vec3 a=dFdx(w), c=dFdy(w); vec2 d1=dFdx(q), e=dFdy(q); vec3 X=a*e.y-c*d1.y; if(dot(X,X)>1e-14){ X=normalize(X-n*dot(n,X)); vec3 Y=cross(n,X)*(d1.x*e.y-d1.y*e.x<0.?-1.:1.); n=normalize(X*b.x+Y*b.y+n*max(b.z,.3)); }
 vec3 p=texture(td,q).rgb, d=pow(p,vec3(2.1)); float lum=dot(p,vec3(.33)); vec3 R=reflect(-v,n); vec3 x=night(d*2.6,n,w)+d*vec3(.30,.34,.44)*max(dot(n,normalize(vec3(.3,.9,.3))),0.); vec3 sp=mix(vec3(.04),d*1.7+.04,metal); x+=sp*(smoothstep(-.3,.9,R.z)*.35+.05)*vec3(.6,.75,1.1)*(.3+.9*metal)+sp*pow(max(dot(R,ML),0.),36.)*2.6; for(int i=0;i<5;i++){ vec3 k=lp[i]-w; float s=length(k); k/=s; x+=(d+.004)*pc[i+1]*lit[i+1]*max(dot(n,k)*.7+.3,0.)*2.4/(1.+s*s/900.); }
 vec3 G=vec3(0); if(kind==1) G=gc*smoothstep(.15,.02,lum)*smoothstep(9.,14.,l.y)*.50; if(kind==2) G=gc*(pow(clamp(1.-lum*3.6,0.,1.),1.4)*.8+smoothstep(.04,.16,p.b-p.r)*.9); if(kind==4) G=gc*texture(tg,q).r*1.2; if(kind==3&&glass==1){ float f=pow(1.-abs(dot(n,v)),2.2); float s=smoothstep(.25,.8,n3(vec3(l.x*.9+sin(l.y*.9+t*1.3),l.y*.8-t*.5,l.z*.9))); x=vec3(.4,.55,.75)*(f*.4+.3*pow(max(dot(R,ML),0.),40.)); G=gc*(.18+1.0*s)*(1.-.5*f); } G*=full*(.88+.12*sin(t*1.3)); x+=G; o=vec4(x,1); gl=vec4(G*.7,1); }''')
def sound(EACH, END):
    import scipy.signal as sg; n = int(END * 44100); t = np.arange(n) / 44100; r = np.random.default_rng(8); lp = lambda x, a, b: sg.sosfilt(sg.butter(2, [a, b], 'band', fs=44100, output='sos'), x); y = lp(r.normal(0, 1, n), 60, 260) * .05
    def put(a, w): i = int(a * 44100); w = w[:max(0, n - i)]; y[i:i + len(w)] += w
    q = np.arange(int(2.2 * 44100)) / 44100; en = np.clip(q / .02, 0, 1); N = lambda a, b: lp(r.normal(0, 1, len(q)), a, b); hit = lambda f, d, parts: sum(np.sin(2 * np.pi * f * k * q) * a * np.exp(-q * d * (1 + .5 * i)) for i, (k, a) in enumerate(parts))
    for ki, k in enumerate(KIND):
        for i in range(5):   # (each part's own voice, a step higher each time)
            f = [1, 1.125, 1.25, 1.5, 1.6875][i]; a = ki * EACH + .75 + .62 * i
            w = dict(soul=N(200, 1400) * np.exp(-q * 7) * .30 + hit(98 * f, 3.2, [(1, .20), (1.5, .08), (2.02, .06)]), spear=N(900, 6000) * np.exp(-q * 13) * .34 * (.5 + .5 * np.sign(np.sin(q * 190 + 3 * np.sin(q * 71)))) + hit(130 * f, 3.6, [(1, .15), (2, .07)]), wand=N(300, 1500) * np.exp(-q * 6) * .16 * (.5 + .5 * np.sin(q * 60 + 9 * np.sin(q * 11))) + hit(392 * f, 3.4, [(1, .12), (2.76, .05), (5.4, .02)]), slayer=N(1200, 6500) * np.exp(-q * 5) * .16 + hit(262 * f, 3., [(1, .12), (2.4, .08), (3.9, .05), (6.1, .03)]) + N(60, 220) * np.exp(-q * 4) * .5)[k]; put(a, w * en)
        g = dict(soul=98, spear=130, wand=196, slayer=131)[k]; q2 = np.arange(int(2.3 * 44100)) / 44100; put(ki * EACH + 3.85, sum(np.sin(2 * np.pi * g * m * q2 + .8 * np.sin(q2 * 5)) * a for m, a in ((1, .13), (1.5, .08), (2, .06), (3, .025))) * np.clip(q2 / .5, 0, 1) * np.clip((2.3 - q2) / .9, 0, 1))
    z = np.tanh(y * 1.25) * .85; k = 13000; z[:k] *= np.linspace(0, 1, k); z[-k:] *= np.linspace(1, 0, k)
    with wave.open(str(O / 's.wav'), 'wb') as v: v.setnchannels(1); v.setsampwidth(2); v.setframerate(44100); v.writeframes((z * 32767).astype('<i2').tobytes())
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(O / 'mute.mp4'), '-i', str(O / 's.wav'), '-c:v', 'libx264', '-preset', 'fast', '-crf', '21', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart', str(O / 'shrines.mp4')], check=True)
def readobj(p):
    s = {}; import re; src = open(U.ROOT / 'tools/altaropts.py', encoding='utf-8').read(); m = re.search(r"^def read\(obj\):\n(?:[ \t].*\n)+", src, re.M); exec(m.group(0), dict(np=np, open=open), s); return s['read'](p)
def main():
    st = [float(x) for x in os.environ.get('STILL', '').split(',') if x]; from concurrent.futures import ProcessPoolExecutor
    B, Wn = {}, {}
    for k in KIND:
        v, f, m, p = carve(k); b = C.buffer(np.c_[v, A.normals(v, f), m, p].astype('f4').tobytes()); i = C.buffer(f.astype('i4').tobytes()); B[k] = C.vertex_array(SH, [(b, '3f 3f 2f', 'p', 'n', 'k')], i), C.vertex_array(SS_, [(b, '3f 20x', 'p')], i); L = []; lo, hi = 1e9, -1e9
        for nm, mt, p_, u, n in readobj(D / f'{k}.obj'):
            q = mt[:-6]; j = lambda s: np.asarray(Image.open(D / s).convert('RGB').resize((2048, 2048 if k != 'slayer' else 512), Image.LANCZOS)); b = C.buffer(np.c_[p_, n, u[:, 0], 1 - u[:, 1]].astype('f4').tobytes()); L.append((C.vertex_array(WW, [(b, '3f 3f 2f', 'p', 'n', 'u')]), C.vertex_array(SS_, [(b, '3f 20x', 'p')]), A.tx(j(f'{q}_d.png')), A.tx(j(f'{q}_n.png')), A.tx(j('dragonslayer4k_r.png')) if k == 'slayer' else None, int('glass' in q))); lo, hi = min(lo, p_[:, 1].min()), max(hi, p_[:, 1].max())
        Wn[k] = L, lo, hi
    wv, wn, wf = TP.hall(); wb = C.buffer(np.c_[wv, wn].astype('f4').tobytes()); wi = C.buffer(wf.astype('i4').tobytes()); wa = C.vertex_array(WORLD, [(wb, '3f 3f', 'p', 'n')], wi)
    w2, h2 = WD * SS, HT * SS; cT, gT, dT = C.texture((w2, h2), 4, dtype='f2'), C.texture((w2, h2), 4, dtype='f2'), C.depth_texture((w2, h2)); dT.compare_func = ''; FB = C.framebuffer([cT, gT], dT); F2 = C.framebuffer([cT, gT]); OUT = C.framebuffer([C.texture((WD, HT), 3)]); FN = [ImageFont.truetype('/mnt/c/Windows/Fonts/seguisb.ttf', 24), ImageFont.truetype('/mnt/c/Windows/Fonts/segoeui.ttf', 18)]; Qd = C.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], 'f4').tobytes()); EACH = 6.2; END = EACH * 4; r = np.random.default_rng(2)
    pr = None if st else subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{WD}x{HT}', '-r', '60', '-i', '-', '-c:v', 'libx264', '-preset', 'fast', '-crf', '18', '-pix_fmt', 'yuv420p', str(O / 'mute.mp4')], stdin=subprocess.PIPE)
    for f in range(int(END * FPS)):
        T = f / FPS
        if st and not any(abs(x - T) < .5 / FPS for x in st): continue
        ki = min(3, int(T / EACH)); k = KIND[ki]; t = T - ki * EACH; title, sub, col, tall, kid = INFO[k]; lit = [0.] + [float(sm((t - .7 - .62 * i) / .55)) for i in range(5)]; full = float(sm((t - 3.9) / .7)); pc = [np.zeros(3)] + [VEN[i] if k == 'wand' else col for i in range(5)]; lh = dict(soul=[22] * 5, spear=[38] * 5, wand=[34, 42, 31, 45, 37], slayer=[28] * 5)[k]; lr = dict(soul=37, spear=33, wand=33, slayer=34.5)[k]; lp = [(math.cos(a) * lr, math.sin(a) * lr, h) for a, h in zip(ANG, lh)]
        yw = math.radians(-24 + 48 * t / EACH); u = float(sm(t / 1.0)); d = 285 - 22 * float(sm(t / EACH)); e = np.array([math.sin(yw) * d, math.cos(yw) * d, 92 + 10 * math.sin(t * .5)]); zc = dict(soul=105, spear=112, wand=88, slayer=112)[k]; VP = A.persp(40, WD / HT, 4., 3000.) @ A.look(e, (0, 0, dict(soul=78, spear=80, wand=60, slayer=78)[k])); Li = np.array([-.5, .35, .8]); Li /= np.linalg.norm(Li); LP = A.ortho(260, 1, 50, 1200) @ A.look(np.array([0, 0, 90]) + Li * 600, (0, 0, 90)); L, lo, hi = Wn[k]; sc = tall / (hi - lo); M = np.eye(4); R = TP.U_rot(0, 0, t * .5 + .3 + (0 if k != 'slayer' else -.2)) @ np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0.]]); M[:3, :3] = R * sc; M[:3, 3] = np.array([0, 0, zc + (tall - 104) * .1 + 1.6 * math.sin(t * 1.1)]) - M[:3, :3] @ [0, (lo + hi) / 2, 0]; I4 = np.eye(4)
        C.enable(moderngl.DEPTH_TEST); C.disable(moderngl.BLEND); C.disable(moderngl.CULL_FACE); C.depth_func = '<'; U.SF.use(); U.SF.clear(depth=1.); SS_['VP'].write(bt(LP)); SS_['M'].write(bt(I4)); B[k][1].render(); SS_['M'].write(bt(M)); [x[1].render() for x in L]; FB.use(); FB.depth_mask = True; FB.clear(.012, .017, .028, 0, depth=1.); U.SMT.use(3); tot = sum(lit) / 5; amb = np.array(col) if k != 'wand' else sum(VEN[i] * lit[i + 1] for i in range(5)) / max(sum(lit), .01)
        for P in (WORLD, SH, WW):
            for a, x in dict(VP=bt(VP), LP=bt(LP)).items(): P[a].write(x)
            for a, x in dict(sm=3, eye=tuple(e), gc=tuple(amb) if P is WORLD else tuple(col), gp=(0, 0, 46), gi=.62 * tot + .25 * full, t=T, look=0, full=.12 + .88 * full, metal=dict(soul=.12, spear=.75, wand=.7, slayer=.95)[k], kind=kid).items():
                if a in P: P[a] = x
            if P is not WORLD: P['pc'].write(np.array(pc, 'f4').tobytes()); P['lit'].write(np.array(lit, 'f4').tobytes()); P['lp'].write(np.array(lp, 'f4').tobytes())
        wa.render(); SH['at'] if 'at' in SH else None; B[k][0].render(); WW['M'].write(bt(M)); WW['td'], WW['tn'], WW['tg'] = 0, 1, 2
        for va, _, d_, n_, g_, gls in L: d_.use(0); n_.use(1); g_ and g_.use(2); WW['glass'] = gls if 'glass' in WW else 0; va.render()
        # what rises from it: embers off the coals, a few lifted grains elsewhere; and, once whole, forked lightning between the storm stones
        seg = []; r = np.random.default_rng(5)
        for i in range(5):
            for q in range(26 if k == 'slayer' else 12):
                a0, ph, w_, s_ = r.uniform(0, 6.28), r.uniform(0, 1), r.uniform(.7, 1.5), r.uniform(.5, 1.); u_ = (t * .42 * s_ + ph) % 1; z = lp[i][2] + 46 * u_; w0 = 4.5 * (1 - .4 * u_); x = lp[i][0] + math.cos(a0) * w0 + 3 * math.sin(u_ * 7 + a0) * u_; y = lp[i][1] + math.sin(a0) * w0 + 3 * math.cos(u_ * 6 + a0) * u_; b = lit[i + 1] * math.sin(math.pi * u_) ** 1.2 * (1. if k == 'slayer' else .45); seg.append([x, y, z - .45 * w_, x, y, z, .17, b * .8])
        if k == 'spear' and full > 0:
            tips = [(math.cos(a) * (33 + math.sin(.20 + .05 * (i % 3)) * h), math.sin(a) * (33 + math.sin(.20 + .05 * (i % 3)) * h), 6 + h) for i, (a, h) in enumerate(zip(ANG, [74, 58, 82, 52, 66]))]; b = int(T * 11)
            for j in range(5):
                rr = np.random.default_rng(b * 7 + j); fl = (T * 11 - b)
                if rr.random() > .34: continue
                p0, p1 = np.array(tips[j]), np.array([0, 0, 62 + rr.uniform(0, 90)]); P_ = [p0, p1]; am = 11.
                for _ in range(5): P_ = [x for a, c in zip(P_, P_[1:]) for x in (a, (a + c) / 2 + rr.normal(0, am * .35, 3))] + [P_[-1]]; am *= .55
                for a, c in zip(P_, P_[1:]): seg.append([*a, *c, .28, full * 1.7 * (1 - fl) ** .7])
                for s0 in rr.integers(6, 26, 3):
                    q = P_[s0]; dr_ = rr.normal(0, 1, 3) * [1, 1, .7]; dr_ /= np.linalg.norm(dr_)
                    for _ in range(7): q2 = q + dr_ * 2.6 + rr.normal(0, 1.2, 3); seg.append([*q, *q2, .17, full * .8 * (1 - fl) ** .7]); q = q2
        b1 = C.buffer(np.array(seg, 'f4').tobytes()); va = C.vertex_array(TP.GR, [(Qd, '2f', 'q'), (b1, '3f 3f 2f/i', 'a', 'b', 'k')]); F2.use(); C.disable(moderngl.DEPTH_TEST); C.enable(moderngl.BLEND); C.blend_func = moderngl.ONE, moderngl.ONE; dT.use(2); TP.GR['dp'] = 2; TP.GR['gc'] = tuple(amb); TP.GR['VP'].write(bt(VP)); TP.GR['eye'] = tuple(e); va.render(moderngl.TRIANGLE_STRIP, instances=len(seg)); va.release(); b1.release(); C.disable(moderngl.BLEND)
        gT.build_mipmaps(); C.disable(moderngl.DEPTH_TEST); OUT.use(); cT.use(0); gT.use(1); POST['a'], POST['g'] = 0, 1; U.post.render(moderngl.TRIANGLE_STRIP); im = np.frombuffer(OUT.read(components=3), 'u1').reshape(HT, WD, 3)[::-1]; fade = float(min(sm(t / .3), sm((EACH - t) / .25))); q = Image.fromarray((im * fade).astype('u1')); lb = Image.new('RGBA', (WD, HT)); dr = ImageDraw.Draw(lb); dr.text((44, HT - 120), f'{sum(x > .5 for x in lit)} of 5 steps', font=FN[1], fill=(*[int(255 * min(1, .45 + c * .55)) for c in col], int(235 * fade))); dr.text((44, HT - 92), title, font=FN[0], fill=(245, 240, 232, int(235 * fade))); dr.text((44, HT - 58), sub, font=FN[1], fill=(215, 210, 204, int(215 * fade))); q.paste(lb, (0, 0), lb)
        if st: q.save(O / f'st_{T:05.2f}.jpg', quality=93)
        else: pr.stdin.write(q.tobytes())
        if f % 200 == 0: print(f, flush=True)
    if pr: pr.stdin.close(); pr.wait(); sound(EACH, END); print('drawn')
if __name__ == '__main__':
    if len(sys.argv) > 1: carve(sys.argv[1])
    else: main()
