"""(Noah, Dec 25: "I want the cloak to be a subtle magic aura that produces light and doesn't look distracting or risk clipping through armor or models") the Dragonborn Cloak as light:
no cloth and no mesh of its own, so nothing can clip. It is drawn on the skin of whatever is worn, and it lights the ground and stone round it. Three ways, for him to pick from:
  1 ember edge    the armour's edges warmed from the shoulders down, slowly breathing
  2 rising breath the same, fainter, and fine threads of lit smoke off the shoulders and back that lie down behind a run
  3 ember veins   hairline cracks of light under the surface that wake and sleep, a few at a time
    python3 tools/aura.py          build/aura/aura.mp4      (STILL=1.0,9.5 for frames only)"""
import math, os, pathlib, subprocess, sys
import numpy as np, moderngl
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, str(pathlib.Path(__file__).parent)); import cloakgame as CG, clothplay as CP, heromocap as HM, armview as A
C = A.C; ROOT = CG.ROOT; O = ROOT / 'build/aura'; O.mkdir(exist_ok=True); WD, HT, FPS = 1280, 720, 60; SS = 2; COL = (1.0, .47, .15)
NO = '''float h3(vec3 p){ p=fract(p*.3183099+.1); p*=17.; return fract(p.x*p.y*p.z*(p.x+p.y+p.z)); } float n3(vec3 x){ vec3 i=floor(x), f=fract(x); f=f*f*(3.-2.*f); return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),f.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),f.x),f.y),mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),f.x),mix(h3(i+vec3(0,1,1)),h3(i+vec3(1,1,1)),f.x),f.y),f.z); }
float f3(vec3 p){ return n3(p)*.5+n3(p*2.03+7.)*.25+n3(p*4.1+3.)*.125+n3(p*8.2+5.)*.0625; } '''
LIT = NO + '''uniform sampler2DShadow sm; uniform mat4 LP; uniform vec3 eye, gc, gp; uniform float gi, t; uniform int look;
float moon(vec3 w, vec3 n){ vec4 q=LP*vec4(w+n*.5,1); vec3 s=q.xyz*.5+.5; if(any(lessThan(s,vec3(0)))||any(greaterThan(s,vec3(1)))) return 1.; float a=0.; for(int i=-2;i<3;i++) for(int j=-2;j<3;j++) a+=texture(sm,vec3(s.xy+vec2(i,j)/1700.,s.z-.0015)); return a/25.; }
const vec3 ML=normalize(vec3(-.5,.35,.8));
vec3 night(vec3 d, vec3 n, vec3 w){ return d*(vec3(.40,.52,.80)*1.05*max(dot(n,ML),0.)*moon(w,n)+vec3(.10,.125,.18)*(.6+.4*n.z)); }
vec3 own(vec3 d, vec3 n, vec3 w){ vec3 r=vec3(0); for(int i=0;i<3;i++){ vec3 q=gp+vec3(0,0,float(i)*26.-34.)-w; float g=length(q); r+=d*gc*max(dot(n,q/g)*.8+.2,0.)/(1.+g*g/900.); } return r*gi; } '''
BODY = C.program(vertex_shader='''#version 330
uniform mat4 VP, B[128]; in vec3 p, n; in vec2 uv; in vec4 bi, bw; out vec3 w, m, r; out vec2 u; void main(){ mat4 X=B[int(bi.x)]*bw.x+B[int(bi.y)]*bw.y+B[int(bi.z)]*bw.z+B[int(bi.w)]*bw.w; vec4 q=X*vec4(p,1); w=q.xyz; m=mat3(X)*n; r=p; u=uv; gl_Position=VP*q; }''', fragment_shader='#version 330\n' + LIT + '''
uniform sampler2D td, tn; uniform int un, skin; uniform float k; in vec3 w, m, r; in vec2 u; layout(location=0) out vec4 o; layout(location=1) out vec4 gl;
float vein(vec3 p, float th){ float a=abs(n3(p)-.5); return smoothstep(th,0.,a)*smoothstep(.30,.55,n3(p*.7+31.)); }
void main(){ vec4 c=texture(td,u); if(c.a<.5) discard; vec3 n=normalize(m), v=normalize(eye-w); if(dot(n,v)<0.) n=-n; vec3 g0=n; if(un==1){ vec3 q=texture(tn,u).rgb*2.-1.; vec3 a=dFdx(w), b=dFdy(w); vec2 d=dFdx(u), e=dFdy(u); vec3 T=a*e.y-b*d.y; if(dot(T,T)>1e-14){ T=normalize(T-n*dot(n,T)); if(d.x*e.y-d.y*e.x<0.) T=-T; n=normalize(T*q.x-cross(n,T)*q.y+n*max(q.z,.25)); } }
 vec3 d=pow(c.rgb,vec3(2.2)); vec3 x=night(d,n,w); vec3 h=normalize(ML+v); x+=vec3(.5,.62,.9)*pow(max(dot(n,h),0.),34.)*(skin==1?.03:.22)*moon(w,n)*(.2+3.*d);
 // the light of it: at the edges, from the shoulders down, moving up slowly like heat
 float e=pow(1.-clamp(dot(n,v),0.,1.),4.2)*.45+pow(1.-clamp(dot(g0,v),0.,1.),5.)*.55; float up=smoothstep(6.,96.,r.z); float back=.55+.45*smoothstep(5.,-9.,r.y); float mv=f3(vec3(r.xy*.055,r.z*.040-t*.20)); mv=smoothstep(.28,.62,mv); float br=.86+.14*sin(t*1.25);
 float a=e*(.18+.82*up)*back*(.35+.85*mv)*br; vec3 G=vec3(0);
 if(look==1) G=gc*a*.62;
 if(look==2) G=gc*a*.36;
 if(look==3){ vec3 q=r*.105; q+=.55*vec3(f3(r*.09),f3(r*.09+9.),f3(r*.09+21.)); float wake=smoothstep(.30,.52,f3(vec3(r.xy*.030+4.,r.z*.026-t*.13))); float l=vein(q*1.7,.017)+.45*vein(q*3.3+5.,.020); G=gc*(l*wake*1.0*smoothstep(48.,92.,r.z)*smoothstep(110.,104.,r.z)*back*br+a*.22); }
 if(any(isnan(G))||any(isinf(G))) G=vec3(0); if(any(isnan(x))) x=vec3(0); G*=k; x+=G+own(d,n,w)*.22; o=vec4(x,1); gl=vec4(G,1); }''')
BS = C.program(vertex_shader='#version 330\nuniform mat4 VP, B[128]; in vec3 p; in vec4 bi, bw; void main(){ mat4 X=B[int(bi.x)]*bw.x+B[int(bi.y)]*bw.y+B[int(bi.z)]*bw.z+B[int(bi.w)]*bw.w; gl_Position=VP*X*vec4(p,1); }', fragment_shader='#version 330\nvoid main(){}')
WORLD = C.program(vertex_shader='#version 330\nuniform mat4 VP; in vec3 p, n; out vec3 w, m; void main(){ w=p; m=n; gl_Position=VP*vec4(p,1); }', fragment_shader='#version 330\n' + LIT + '''in vec3 w, m; uniform vec3 org; layout(location=0) out vec4 o; layout(location=1) out vec4 gl;
float hgt(vec3 p){ return f3(p*.05)*1.2+f3(p*.35)*.30; }
void main(){ vec3 n=normalize(m), a=w+org; float jn=1., tone=1.; if(n.z>.9&&a.z<1.){ vec2 q=a.xy/62.; q.x+=.5*mod(floor(q.y),2.); q+=.05*vec2(n3(a*.03),n3(a*.03+9.)); vec2 i=floor(q), f=fract(q); vec2 e=min(f,1.-f)*62.; jn=smoothstep(.6,2.6,min(e.x,e.y)); tone=.72+.5*h3(vec3(i,3.)); }
 float z=hgt(a); vec3 g=vec3(hgt(a+vec3(.6,0,0))-z,hgt(a+vec3(0,.6,0))-z,hgt(a+vec3(0,0,.6))-z)/.6; g-=n*dot(n,g); n=normalize(n-g*1.6); vec3 d=vec3(.115,.112,.108)*tone*(.55+.9*f3(a*.11))*(.30+.70*jn); d=mix(d,vec3(.05,.062,.035),smoothstep(.50,.66,f3(a*.022+3.))*.55);
 vec3 x=night(d,n,w)+own(d,n,w)*4.6; vec3 v=normalize(eye-w); x+=vec3(.4,.52,.8)*pow(max(dot(n,normalize(ML+v)),0.),22.)*.018*jn*moon(w,n); float f=1.-exp(-pow(length(w-eye)/1100.,2.)); o=vec4(mix(x,vec3(.012,.017,.028),f),1); gl=vec4(0,0,0,1); }''')
THR = C.program(vertex_shader='#version 330\nuniform mat4 VP; uniform vec3 eye; in vec3 p, d; in vec3 k; out vec2 q; out float z; void main(){ vec3 s=normalize(cross(d,eye-p)+1e-5); vec4 c=VP*vec4(p+s*k.x*k.y,1); q=vec2(k.x,k.z); z=c.w; gl_Position=c; }', fragment_shader='''#version 330
uniform sampler2D dp; uniform vec3 gc; in vec2 q; in float z; layout(location=0) out vec4 o; layout(location=1) out vec4 gl; void main(){ float b=texelFetch(dp,ivec2(gl_FragCoord.xy),0).r; float l=2.*4.*3000./(3004.-(b*2.-1.)*2996.); float s=smoothstep(0.,5.,l-z); float a=exp(-q.x*q.x*3.4)*q.y*s; if(isnan(a)) a=0.; o=vec4(gc*a,1); gl=vec4(gc*a*.5,1); }''')
POST = C.program(vertex_shader='#version 330\nin vec2 q; out vec2 t; void main(){ t=q*.5+.5; gl_Position=vec4(q,0,1); }', fragment_shader='''#version 330
uniform sampler2D a, g; in vec2 t; out vec4 o; void main(){ vec3 c=vec3(0); vec2 px=1./vec2(textureSize(a,0)); for(int i=0;i<4;i++) c+=texture(a,t+(vec2(i%2,i/2)-.5)*px).rgb*.25; vec3 b=vec3(0); float s=0.; for(int i=0;i<6;i++){ float w=exp(-i*.30); b+=textureLod(g,t,2.4+i*.75).rgb*w; s+=w; } c+=b/s*.55; c*=1.9; c=(c*(2.51*c+.03))/(c*(2.43*c+.59)+.14); vec2 z=t-.5; o=vec4(pow(clamp(c,0.,1.),vec3(1./2.2))*(1.-.5*dot(z,z)),1); }''')
Q = C.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], 'f4').tobytes()); post = C.vertex_array(POST, [(Q, '2f', 'q')]); SMT = C.depth_texture((2048, 2048)); SMT.compare_func = '<='; SF = C.framebuffer(depth_attachment=SMT)
bt = lambda M: np.asarray(M).swapaxes(-1, -2).astype('f4').tobytes()
def body(outfit, names):
    ix = {n: i for i, n in enumerate(names)}; ARM = CG.ARM; png = lambda f: np.asarray(Image.open(f).convert('RGBA')); L = []; tri = []
    def add(V, U, F, idx, w, d, n, sk):
        N = A.normals(V, F); b = C.buffer(np.c_[V, N, U, idx, w].astype('f4').tobytes()); x = C.buffer(np.asarray(F, 'i4').tobytes()); L.append((C.vertex_array(BODY, [(b, '3f 3f 2f 4f 4f', 'p', 'n', 'uv', 'bi', 'bw')], x), C.vertex_array(BS, [(b, '3f 20x 4f 4f', 'p', 'bi', 'bw')], x), A.tx(d), None if n is None else A.tx(n), sk)); tri.append((V, N, idx, w))
    for f, t in CG.WORN[outfit]:
        d = ARM / 'textures' / f'{t}.dds'; n = ARM / 'textures' / f'{t}_n.dds'
        for nm, V, U, F, q, bn in CG.dump(f):
            sk = 'body' in nm.lower() and 'male' in nm.lower(); i = np.argsort(-q, 1)[:, :4]; w = np.take_along_axis(q, i, 1); j = np.array([ix.get(x, 0) for x in bn])[i]; k = 4 - i.shape[1]; w, j = np.pad(w, ((0, 0), (0, k))), np.pad(j, ((0, 0), (0, k))); w = w / w.sum(1, keepdims=True); add(V, U, F, j, w, np.dstack([png(ARM / 'textures/actors/character/male/malebody_1.dds' if sk else d)[..., :3]]), None if sk or not n.exists() else png(n)[..., :3], int(sk or outfit == 'bare'))
    if outfit != 'daedric':
        import doomarmour as DA
        for V, F, U in DA.skin_shapes(CG.BD / 'malehead.nif').values(): o = np.zeros((len(V), 4)); w = o.copy(); w[:, 0] = 1; o[:, 0] = ix['NPC Head [Head]']; add(V, U, F, o, w, np.asarray(Image.open(ROOT / 'build/ngt/g/MaleHead.dds').convert('RGB')), None, 1)
    return L, tri
def stones(p, cams, r):
    """broken pillars either side of the way he goes, never where the camera stands"""
    V, N, F = [], [], []; n0 = 0; g = np.arange(-1500, 1501, 190.)
    for x in g:
        for y in g:
            c = np.array([x, y]) + p.mean(0) + r.uniform(-60, 60, 2); a = np.linalg.norm(p - c, axis=1).min(); b = np.linalg.norm(cams - c, axis=1).min()
            if a < 78 or b < 75 or a > 900: continue
            R, H = r.uniform(17, 26), r.uniform(26, 150) if r.random() < .7 else r.uniform(150, 230); m = 28; th = np.linspace(0, 2 * np.pi, m + 1); lv = [(0, 1.45), (9, 1.45), (12, 1.12), (16, 1.), (H, .92)]; top = r.uniform(-9, 9, 2)
            for (z0, r0), (z1, r1) in zip(lv, lv[1:]):
                fl = 1 - .045 * (np.cos(th * 14) > .2) * (z0 > 10); P0, P1 = [np.c_[c[0] + np.cos(th) * R * q * fl, c[1] + np.sin(th) * R * q * fl, np.full(m + 1, z) + (z == H) * (np.cos(th) * top[0] + np.sin(th) * top[1] + 2.5 * np.sin(th * 5))] for z, q in ((z0, r0), (z1, r1))]; nn = np.c_[np.cos(th), np.sin(th), np.full(m + 1, (r0 - r1) * R / max(z1 - z0, .1))]; nn /= np.linalg.norm(nn, axis=1, keepdims=True); V += [P0, P1]; N += [nn, nn]; i = np.arange(m); F.append(np.c_[np.c_[i, i + 1, i + m + 2], np.c_[i, i + m + 2, i + m + 1]].reshape(-1, 3) + n0); n0 += 2 * (m + 1)
            V += [P1, P1.mean(0)[None]]; N += [np.tile([0, 0, .8], (m + 2, 1))]; i = np.arange(m); F.append(np.c_[i, i + 1, np.full(m, m + 1)] + n0); n0 += m + 2
    return np.vstack(V), np.vstack(N), np.vstack(F)
def main():
    st = [float(x) for x in os.environ.get('STILL', '').split(',') if x]; names, M, mv = CP.moves(); print('moves', len(M) / 60, mv); H = HM.human().G; ix = {n: i for i, n in enumerate(names)}; ip = ix['NPC COM [COM ]']; import scipy.ndimage as sn; c0 = M[:, ip, :3, :3] @ H[ip][:3, 3] + M[:, ip, :3, 3]; p = sn.gaussian_filter1d(c0[:, :2], 6, axis=0); fw = M[:, ip, :3, :3] @ [0, 1., 0]; hd = sn.gaussian_filter1d(np.unwrap(np.arctan2(-fw[:, 0], fw[:, 1])), 45)
    # each look: the same nine seconds, six in heavy armour from behind (as it is played), three in none from the front, close
    SEG = [(k, o, a, b, v) for k in (1, 2, 3) for o, a, b, v in (('daedric', .3, 6.3, 'back'), ('bare', 6.3, 9.3, 'front'))]; LB = {1: ('1  EMBER EDGE', "the armour's own edges, warmed"), 2: ('2  RISING BREATH', 'fine lit smoke off the shoulders'), 3: ('3  EMBER VEINS', 'hairline light under the surface')}
    N = min(len(M), 9 * 60 + 30)
    def cam(i, v):
        y = hd[i]; q = (math.radians(180 - 22 + 34 * math.sin(i / 60 * .55)) if v == 'back' else math.radians(28 - 22 * (i / 60 - 6.3))); f = np.array([-math.sin(y + q), math.cos(y + q), 0]); d = 205. if v == 'back' else 150.; return np.array([*p[i], 0]) + f * d + [0, 0, 104. if v == 'back' else 92.], np.array([*p[i], 66. if v == 'back' else 74.])
    cams = np.array([cam(i, v)[0][:2] for v in ('back', 'front') for i in range(0, N, 6)]); r = np.random.default_rng(5); sv, sn_, sf = stones(p[:N], cams, r); g = 2600.; gv = np.array([[-g, -g, 0], [g, -g, 0], [g, g, 0], [-g, g, 0]]) + [*p[:N].mean(0), 0]; wv = np.vstack([sv, gv]); wn = np.vstack([sn_, np.tile([0, 0, 1.], (4, 1))]); wf = np.vstack([sf, np.array([[0, 1, 2], [0, 2, 3]]) + len(sv)]); wb = C.buffer(np.c_[wv, wn].astype('f4').tobytes()); wi = C.buffer(wf.astype('i4').tobytes()); wa = C.vertex_array(WORLD, [(wb, '3f 3f', 'p', 'n')], wi); wsp = C.program(vertex_shader='#version 330\nuniform mat4 VP; in vec3 p; void main(){ gl_Position=VP*vec4(p,1); }', fragment_shader='#version 330\nvoid main(){}'); ws = C.vertex_array(wsp, [(wb, '3f 12x', 'p')], wi)
    Bd = {o: body(o, names) for o in ('daedric', 'bare')}
    # the threads: held to points of the back and shoulders; where each was let go it stays in the air and only rises and curls
    TH = {}
    for o, (_, tri) in Bd.items():
        V = np.vstack([a[0] for a in tri]); Nn = np.vstack([a[1] for a in tri]); I = np.vstack([a[2] for a in tri]).astype(int); Wt = np.vstack([a[3] for a in tri]); ok = np.where((V[:, 2] > 84) & (V[:, 2] < 112) & (V[:, 1] < 1) & (np.abs(V[:, 0]) < 19) & (Nn[:, 1] < .35))[0]; s = r.choice(ok, 46, replace=len(ok) < 46); X = np.einsum('sk,fskij,sj->fsi', Wt[s], M[:N][:, I[s]][..., :3, :], np.c_[V[s], np.ones(len(s))]); X = sn.gaussian_filter1d(X, 5, axis=0); TH[o] = X, r.uniform(0, 6.28, (46, 3)), r.uniform(.5, 1.25, 46), r.uniform(0, 6.28, 46)
    def threads(o, i):
        X, ph, ln, bl = TH[o]; K = 34; t = i / 60; out = []; idx = []; ag = np.linspace(0, 1, K)
        for s in range(X.shape[1]):
            v_ = np.linalg.norm(X[i, s] - X[max(0, i - 6), s]) * 10; a = ag * ln[s] * min(1., 58. / max(1., v_ * ln[s])); j = np.clip(i - a * 60, 0, N - 1); j0 = np.floor(j).astype(int); j1 = np.minimum(j0 + 1, N - 1); f = (j - j0)[:, None]; P = X[j0, s] * (1 - f) + X[j1, s] * f; b = t - a; w = (a / .5) ** 1.3; P = P + np.c_[np.sin(b * 2.3 + ph[s, 0]) * 3.0 * w + np.sin(b * 5.1 + ph[s, 1] + a * 4) * 1.1 * w, np.cos(b * 2.0 + ph[s, 1]) * 3.0 * w + np.sin(b * 4.4 + ph[s, 2] + a * 5) * 1.1 * w, 26 * a + 9 * a * a]; D = np.gradient(P, axis=0); live = .5 + .5 * math.sin(t * .9 + bl[s]); al = np.sin(np.pi * np.clip(ag * 1.02, 0, 1)) ** 1.2 * (1 - ag) * .085 * live; wd = .30 + 1.7 * ag; n0 = len(out) * 2 * K; q = np.zeros((2 * K, 9)); q[0::2, :3] = q[1::2, :3] = P; q[0::2, 3:6] = q[1::2, 3:6] = D; q[0::2, 6], q[1::2, 6] = -1.6, 1.6; q[:, 7] = np.repeat(wd, 2); q[:, 8] = np.repeat(al, 2); out.append(q); m = np.arange(K - 1) * 2 + n0; idx.append(np.c_[m, m + 1, m + 3, m, m + 3, m + 2].reshape(-1, 3))
        return np.vstack(out), np.vstack(idx)
    w2, h2 = WD * SS, HT * SS; cT, gT, dT = C.texture((w2, h2), 4, dtype='f2'), C.texture((w2, h2), 4, dtype='f2'), C.depth_texture((w2, h2)); dT.compare_func = ''; FB = C.framebuffer([cT, gT], dT); F2 = C.framebuffer([cT, gT]); OUT = C.framebuffer([C.texture((WD, HT), 3)]); FT = [ImageFont.truetype('/mnt/c/Windows/Fonts/seguisb.ttf', 24), ImageFont.truetype('/mnt/c/Windows/Fonts/segoeui.ttf', 18)]
    fn = str(O / 'aura.mp4'); pr = None if st else subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{WD}x{HT}', '-r', '60', '-i', '-', '-c:v', 'libx264', '-preset', 'fast', '-crf', '21', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', fn], stdin=subprocess.PIPE); T0 = 0.
    for k, o, a, b, v in SEG:
        lab = Image.new('RGBA', (WD, HT)); dr = ImageDraw.Draw(lab); dr.text((44, HT - 92), LB[k][0], font=FT[0], fill=(245, 240, 232, 235)); dr.text((44, HT - 58), LB[k][1] + ('' if o == 'daedric' else ', with no armour'), font=FT[1], fill=(215, 210, 204, 215)); la = np.asarray(lab, float); lc, la = la[..., :3], la[..., 3:] / 255
        for i in range(int(a * 60), int(b * 60)):
            T = T0 + (i / 60 - a)
            if st and not any(abs(x - T) < 1 / 120 for x in st): continue
            t = i / 60; e, at = cam(i, v); org = np.array([*p[i], 0]); VP = A.persp(38 if v == 'back' else 34, WD / HT, 4., 3000.) @ A.look(e, at); VPb = VP; Li = np.array([-.5, .35, .8]); Li /= np.linalg.norm(Li); LP = A.ortho(210, 1, 50, 900) @ A.look(org + [0, 0, 50] + Li * 450, org + [0, 0, 50]); B = np.tile(np.eye(4), (128, 1, 1)); B[:M.shape[1]] = M[i][:128]; gp = c0[i] + [0, 0, 8.]
            C.enable(moderngl.DEPTH_TEST); C.disable(moderngl.BLEND); C.disable(moderngl.CULL_FACE); C.depth_func = '<'; SF.use(); SF.clear(depth=1.); BS['VP'].write(bt(LP)); BS['B'].write(bt(B)); wsp['VP'].write(bt(LP)); ws.render(); [x[1].render() for x in Bd[o][0]]
            FB.use(); FB.depth_mask = True; FB.clear(.012, .017, .028, 0, depth=1.); SMT.use(3); gi = {1: .78, 2: .70, 3: .62}[k] * (.93 + .07 * math.sin(t * 1.25))
            for P in (WORLD, BODY):
                for n_, x in dict(VP=bt(VP), LP=bt(LP)).items(): P[n_].write(x)
                for n_, x in dict(sm=3, eye=tuple(e), gc=COL, gp=tuple(gp), gi=gi, t=t, look=k).items():
                    if n_ in P: P[n_] = x
            wa.render(); BODY['B'].write(bt(B)); BODY['td'], BODY['tn'], BODY['k'] = 0, 1, 1.
            for x, _, d, n_, sk in Bd[o][0]:
                d.use(0); BODY['un'] = int(n_ is not None); BODY['skin'] = sk; n_ and n_.use(1); x.render()
            if k == 2:
                q, id_ = threads(o, i); F2.use(); C.disable(moderngl.DEPTH_TEST); C.enable(moderngl.BLEND); C.blend_func = moderngl.ONE, moderngl.ONE; dT.use(2); THR['dp'] = 2; THR['gc'] = COL; THR['VP'].write(bt(VP)); THR['eye'] = tuple(e); x = C.buffer(q.astype('f4').tobytes()); y = C.buffer(id_.astype('i4').tobytes()); z = C.vertex_array(THR, [(x, '3f 3f 3f', 'p', 'd', 'k')], y); z.render(); [w_.release() for w_ in (z, x, y)]; C.disable(moderngl.BLEND)
            gT.build_mipmaps(); C.disable(moderngl.DEPTH_TEST); OUT.use(); cT.use(0); gT.use(1); POST['a'], POST['g'] = 0, 1; post.render(moderngl.TRIANGLE_STRIP); im = np.frombuffer(OUT.read(components=3), 'u1').reshape(HT, WD, 3)[::-1].astype(float); fa = min(1, (i / 60 - a) / .25 if o == 'daedric' else 1); im = (im * (1 - la * fa) + lc * la * fa).astype('u1')
            if st: Image.fromarray(im).save(O / f'st_{T:05.2f}.jpg', quality=93)
            else: pr.stdin.write(im.tobytes())
        T0 += b - a; print(k, o, flush=True)
    if pr: pr.stdin.close(); pr.wait(); print('drawn')
if __name__ == '__main__': main()
