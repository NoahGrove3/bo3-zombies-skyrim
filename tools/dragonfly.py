"""(Noah, Dec 25: "I also want the dragon glider to be refined as well for its looks and hyper realistic movement animations through the air") the glider dragon flown as a real
flyer moves. Flyer is the part the game will run (src/Movement.cpp): it takes what the glide already knows - its lean, its turning, the path's angle, its speed, how hard it climbs, how
far it is folded - and gives every bone its turn:
  the stroke   down slow and full with the skin loaded and the fingertips bent up; up quick, the elbow and wrist folding, the fingers drawn in, flicked open again before the top
  the skin     four panels to a wing, each swelling with the load, fluttering at its edge with speed (eight bones more, seven it never used given up)
  the body     rises on each downstroke and sinks between; the neck undoes all of it, so the head stays level and looks where it is going
  the tail     follows where the body has been, joint by joint, and steers
  the turn     the inner wing draws in, the outer reaches; the dive folds it fingers first; the pull-out throws the wings open and the weight bends them

    python3 tools/dragonfly.py [skin]        build/glider/fly.mp4      (STILL=2.0,4.1 for frames only)"""
import json, math, os, pathlib, subprocess, sys
import numpy as np, cv2, moderngl
from PIL import Image
sys.path.insert(0, str(pathlib.Path(__file__).parent)); import dragonbuild as B, dragonskin as K
Image.MAX_IMAGE_PIXELS = None; ROOT = K.ROOT; O = K.O; WD, HT, FPS = 1280, 720, 60; SC = .23; D = math.pi / 180; sm = lambda x: (lambda q: q * q * (3 - 2 * q))(min(1., max(0., x)))
DROP = {'DG_BrowLL': 'DG_Head', 'DG_BrowLU': 'DG_Head', 'DG_BrowRL': 'DG_Head', 'DG_BrowRU': 'DG_Head', 'DG_LipL': 'DG_Head', 'DG_LipR': 'DG_Head', 'DG_Tongue2': 'DG_Tongue1'}
def rig_():
    """the dragon with its eight bones of skin"""
    r = B.Rig(O / 'dragon.txt', O / 'skel.txt', subdiv=True); s, pan, edge, P = K.sail(r); F, (sh, el, wr) = K.lines(r); W, hW, sk = r.W, r.hW, r.skin
    for a, b in DROP.items(): i, j = sk.index(a), sk.index(b); W[:, j] += W[:, i]; W[:, i] = 0; hW[:, j] += hW[:, i]; hW[:, i] = 0
    keep = [i for i, b in enumerate(sk) if b not in DROP]; W, hW, sk = W[:, keep], hW[:, keep], [sk[i] for i in keep]; mid = lambda a, b, t: (a[0] + (a[2] - a[0]) * t + b[0] + (b[2] - b[0]) * t) / 2; at = [mid(F[0], F[1], .62), mid(F[1], F[2], .62), mid(F[2], F[3], .62), (F[3][0] + (F[3][2] - F[3][0]) * .6 + sh + (el - sh) * .6 + [0, -120, 0]) / 2]; par = ['F21', 'F31', 'F41', '2']
    for S, sg in (('L', 1), ('R', -1)):
        for k in range(4):
            n = f'DG_Sail{S}{k + 1}'; r.add(n, f'DG_Wing{S}{par[k]}', at[k] * [sg, 1, 1]); m = (pan == k) & (r.pos[:, 0] * sg < 0); w = s * .86 * m; W = np.c_[W * (1 - w[:, None]), w]; hW = np.c_[hW, np.zeros(len(hW))]; sk.append(n)
    r.W, r.hW, r.skin = W / W.sum(1, keepdims=True), hW, sk; assert len(sk) <= 80, len(sk); return r
class Spring:
    def __init__(s, k, d, x=0.): s.k, s.d, s.x, s.v = k, d, x, 0.
    def __call__(s, to, dt): s.v += ((to - s.x) * s.k - s.v * s.d) * dt; s.x += s.v * dt; return s.x
class Flyer:
    A_UP, A_DN, DOWN = 47., 33., .57                                    # the stroke: how high, how low (degrees), how much of it is the downstroke
    TAIL, NECK = .085, 5                                                # seconds between the tail's joints; the neck's joints
    def __init__(s, rig): s.r = rig; s.ph, s.E, s.t = 0., 0., 0.; s.H = []; s.fold = Spring(60., 11.); s.look = Spring(16., 7.); s.lev = Spring(50., 13.); s.load = Spring(55., 10., 1.); s.heave = 0.; s.dive = B.dive_pose(rig); s.legs = Spring(14., 4.5); s.lean = Spring(30., 9.)
    def stroke(s, ph):
        """-> how high (+1 .. -1), the downstroke's weight, how folded the wing is on its way up"""
        u = ph % 1.; d = s.DOWN
        if u < d: x = u / d; return math.cos(math.pi * sm(x) * .35 + math.pi * x * .65), math.sin(math.pi * x) ** 1.4, 0.
        x = (u - d) / (1 - d); return -math.cos(math.pi * sm(x)), -.45 * math.sin(math.pi * x) ** 1.4, math.sin(math.pi * x ** .9) ** 1.7
    def step(s, dt, roll, turn, gamma, speed, effort, fold, gust=1.):
        """roll (rad, + right wing down), turn (rad/s, + left), gamma (rad, + climbing), speed (0..1 of a dive), effort (0 glides .. 1 beats its hardest), fold (0..1)"""
        s.t += dt; t = s.t; s.E += (effort - s.E) * min(1, dt * (5 if effort > s.E else 3)); E = s.E; fr = .64 + .34 * E; s.ph = s.ph + dt * fr if E > .02 or 0.04 < s.ph % 1 < .96 else round(s.ph); Ea = E if E > .02 else 0.; f = s.fold(fold, dt); f1 = min(1.04, max(-.12, f)); rl = s.lean(roll, dt); g = s.load(1 / max(.45, math.cos(roll)) * (1 + 1.6 * max(0, gamma - (s.H[-1][1] if s.H else gamma)) / max(dt, 1e-3) * .35), dt); s.H.append((roll, gamma, turn, dt)); r = {}; tr = {}
        n = lambda q, p: math.sin(q * t + p) * .6 + math.sin(q * 1.73 * t + p * 2.1 + 1) * .4                                             # (slow, never quite repeating: the air)
        h0, l0, _ = s.stroke(s.ph); lift = max(0, l0) * Ea; nn = max(.2, g) * (1 - .8 * max(0, f1))
        for S, sg in (('L', 1.), ('R', -1.)):
            i_ = sg * -rl; inner = max(0., -sg * rl) / .85 if False else max(0., (rl if S == 'R' else -rl)) / .85; outer = max(0., (-rl if S == 'R' else rl)) / .85; o = 1 - max(0., min(1., f1)); G = gust * o * (1 - .6 * Ea)
            def J(name, lag, up, dn, bk_up, bk_dn, tw_up, tw_dn, rest, flex, bend):
                h, l, fl = s.stroke(s.ph - lag * fr); el = rest[0] + (up if h > 0 else dn) * h * Ea + bend * (nn - 1) + bend * .9 * max(0, l) * Ea; bk = rest[1] + (bk_up * max(0, -l) * 2.2 - bk_dn * max(0, l)) * Ea + flex * fl * Ea; tw = rest[2] + (tw_up * max(0, -l) * 2.2 - tw_dn * max(0, l)) * Ea; return el, bk, tw
            e, b, w = J('1', 0., s.A_UP, s.A_DN, 9, 13, 12, 9, (5.5, 1.5, 0), 5, 2.2); e += 2.1 * n(1.1, 1.3 * sg) * G + 5.5 * outer * o - 7 * inner * o; b += 1.4 * n(.8, sg) * G + 6 * inner * o + 5 * speed * o; w += 1.9 * n(1.6, 2 * sg) * G + (3.5 * outer - 3 * inner) * o; r1 = B.Rot(w * D, sg * e * D, sg * b * D)
            e, b, w = J('2', .045, 13, 6, 0, 0, 5, 4, (-3.5, 0, 0), -34, 1.8); b -= 13 * inner * o; e += 1.3 * n(1.7, 3 + sg) * G; r2 = B.Rot(w * D, sg * e * D, sg * b * D)
            e, b, w = J('3', .10, 10, 5, 0, 0, 8, 7, (-4.5, 0, 0), 38, 2.6); b += 11 * inner * o; e += 1.6 * n(2.3, 5 + sg) * G; r3 = B.Rot(w * D, sg * e * D, sg * b * D)
            fa = sm(f1 * 1.15)
            for nme, R_ in (('1', r1), ('2', r2), ('3', r3)): bn = f'DG_Wing{S}{nme}'; r[bn] = slerp(R_, s.dive[bn], fa) if bn in s.dive and fa > 0 else (R_ if nme != '3' else slerp(R_, np.eye(3), fa))
            h, l, fl = s.stroke(s.ph - .13 * fr); h2, l2, fl2 = s.stroke(s.ph - .19 * fr)
            for k, a in enumerate(('F11', 'F21', 'F31', 'F41')):
                cl = min(1., max(0., max(sm(f1 * 1.35), .30 * fl * Ea) + .12 * inner * o)); bend = (3.2 + .9 * k) * (nn - 1) + (8. + 1.5 * k) * max(0, l) * Ea - (7. + 2 * k) * max(0, -l) * 2.2 * Ea * .6 + (.9 * n(2.9 + .3 * k, k + sg) + .5 * math.sin(t * (9 + k) + k * 1.9) * speed) * (1 - cl * .7); bn = f'DG_Wing{S}{a}'; r[bn] = slerp(B.Rot(0, sg * bend * D, 0), s.dive[bn], cl)
                b2 = bn[:-1] + '2'; tip = (3. + k) * (nn - 1) + 11. * max(0, l2) * Ea - 15. * max(0, -l2) * Ea + (1.1 * n(3.7, 2 * k + sg) + 1.1 * math.sin(t * (13 + k) - k * 1.4) * speed) * (1 - cl * .6) + 1.2; r[b2] = B.Rot(0, sg * tip * D, 0)
                fill = (15. * nn * (1 - cl) + 30. * max(0, l) * Ea - 34. * max(0, -l) * Ea) * (1 - .75 * cl); rip = (1.6 + 4.2 * speed) * math.sin(t * (8.5 + 9 * speed) - k * 1.7 + sg) + (1.2 + 1.6 * speed) * n(5.1, k * 2 + sg); tr[f'DG_Sail{S}{k + 1}'] = np.array([0, 0, fill + rip * (1 - .5 * cl)]); r[f'DG_Sail{S}{k + 1}'] = B.Rot((2.5 + 3 * speed) * math.sin(t * (8.5 + 9 * speed) - k * 1.7 + sg - 1.2) * D * (1 - .5 * cl), 0, 0)
            # the legs: trailing, late to every change; drawn up to the belly in a dive
            lg = s.legs(gamma * .5 + lift * .28, dt * .5); q = 0 if S == 'L' else 1.3; k_ = [B.LEG_TUCK[i] * (1 - fa) + B.LEG_DIVE[i] * fa for i in range(3)]; r[f'DG_Leg{S}1'] = B.Rot(k_[0] + lg + .05 * n(1.4, q), 0, sg * .04 * n(1.1, q + 1)); r[f'DG_Leg{S}2'] = B.Rot(k_[1] - lg * .5 + .07 * n(1.7, q + .7), 0, 0); r[f'DG_Leg{S}3'] = B.Rot(k_[2] + .09 * n(2.1, q + 1.4) - .3 * lg, 0, 0); B.toe_pose(s.r, r, S, B.TOES['glide'] * (1 - fa) + B.TOES['dive'] * fa + .06 * n(1.3, q))
        # the body on its strokes: up as the wings press down, its chest first; the neck gives all of it back
        s.heave += (lift - s.heave) * min(1, dt * 9); pit = (4.2 * (s.heave - .45 * Ea)) * D + .9 * D * n(.9, .4); up = 17. * (s.heave - .5 * Ea) + 3. * n(1.2, 2.); r['DG_Body'] = B.Rot(pit, 0, 0); tr['DG_Body'] = np.array([0, 0, up]); br = math.sin(t * 2.1) * .6 * D; r['DG_Spine2'] = B.Rot(1.6 * D * s.heave + br, 0, 0); r['DG_Chest'] = B.Rot(1.9 * D * s.heave - br, 0, 0)
        lk = s.look(max(-1., min(1., turn / 1.3)), dt); lev = s.lev(max(-.75, min(.6, gamma)) * .55 + pit + 3.5 * D * s.heave, dt); ro = -rl * .62
        for k in range(1, 6): c = (.7, .9, 1.05, 1.15, 1.2)[k - 1] / 5; wv = .7 * D * n(.8, -.5 * k); r[f'DG_Neck{k}'] = B.Rot(-lev * c + wv + (.05 * lk * lk if k < 3 else 0), ro * c, lk * .52 * c + .8 * D * n(.6, 2 - .5 * k))
        r['DG_Look'] = B.Rot(-up * .0009, ro * .25, lk * .16); r['DG_Head'] = B.Rot(1.0 * D * n(.7, 3.), 0, 1.6 * D * n(.45, 1.)); r['DG_Jaw'] = B.Rot(-(1.2 + 1.2 * math.sin(t * 2.1)) * D - 5 * D * Ea * s.heave, 0, 0)
        # the tail goes where the body went
        def past(a):
            q = 0.
            for h in reversed(s.H):
                q += h[3]
                if q >= a: return h
            return s.H[0]
        s.H = s.H[-120:]; prev = (roll, gamma, turn)
        for k in range(1, 9):
            p = past(k * s.TAIL); dg, dT = prev[1] - p[1], p[2]; hv = s.stroke(s.ph - (.12 + .07 * k) * fr)[1] * Ea; r[f'DG_Tail{k}'] = B.Rot(-dg * .9 + (.6 + .32 * k) * D * hv * -1. + (.5 + .16 * k) * D * n(1.05, -.55 * k), -(prev[0] - p[0]) * .5, -dT * (.030 + .006 * k) * 1.6 + (.9 + .32 * k) * D * n(.95, 1 - .6 * k)); prev = p
        return r, tr
def slerp(a, b, k):
    from scipy.spatial.transform import Rotation as Ro
    if k <= 0: return a
    q = Ro.from_matrix(a).inv() * Ro.from_matrix(b); return (Ro.from_matrix(a) * Ro.from_rotvec(q.as_rotvec() * min(1.04, k))).as_matrix()
# ---------------------------------------------------------------- the flight it is shown on: the stick, moved by hand
def path(n, dt):
    """the glide's own numbers, frame by frame: place, heading, lean, turn, path angle, speed, effort, fold"""
    T = lambda *k: (lambda t: float(np.interp(t, *zip(*k)))); X = T((0, 0), (4.6, 0), (5.2, 1), (7.4, 1), (8., 0), (18.6, 0), (19.2, -1), (21.2, -1), (21.8, 0), (30, 0)); Y = T((0, 0), (8.6, 0), (9.2, .62), (12.4, .62), (13., 0), (13.4, 0), (13.9, -.86), (15.7, -.86), (15.9, 1.), (17.6, .7), (18.3, 0), (30, 0)); FL = T((0, 0), (1.9, 0), (2., .55), (3.9, .55), (4., 0), (8.7, 0), (8.9, 1), (12.4, 1), (12.8, 0), (22.4, 0), (22.6, .5), (24.6, .5), (24.7, 0))
    p, yaw, roll, gam, sp, out = np.array([0., 0, 5200]), 0., 0., -.10, 950., []; x = y = 0.
    for i in range(n):
        t = i * dt; x += (X(t) - x) * min(1, dt * 4.5); y += (Y(t) - y) * min(1, dt * 4.5); want = -.12 + (.62 * y if y > 0 else 1.02 * y); gam += (want - gam) * min(1, dt * 2.6); roll += (.85 * x - roll) * min(1, dt * 3.4); turn = -1.15 * math.sin(roll) / .75; yaw += turn * dt; to = 950 + max(0, -gam - .2) * 3300 - max(0, gam) * 350; sp += (to - sp) * min(1, dt * (1.3 if to > sp else .5)); d = np.array([-math.sin(yaw) * math.cos(gam), math.cos(yaw) * math.cos(gam), math.sin(gam)]); p = p + d * sp * dt; out.append((p.copy(), yaw, roll, turn, gam, sp, FL(t), sm(max(0, -y * 1.35 - .12)) if gam < 0 else 0.))
    return out
C = moderngl.create_standalone_context(backend='egl'); C.enable(moderngl.DEPTH_TEST); SUN = np.array([-.62, .52, .40]); SUN /= np.linalg.norm(SUN)
NOI = '''float h1(vec2 p){ uvec2 q=uvec2(ivec2(floor(p+.5)))*uvec2(1597334673u,3812015801u); uint n=(q.x^q.y)*1597334673u; n^=n>>15; n*=2246822519u; n^=n>>13; return float(n>>8)/16777216.; } float vn(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h1(i),h1(i+vec2(1,0)),f.x),mix(h1(i+vec2(0,1)),h1(i+vec2(1,1)),f.x),f.y); }
float fb(vec2 p){ float a=.5,r=0.; for(int i=0;i<6;i++){ r+=a*vn(p); p=mat2(1.6,1.2,-1.2,1.6)*p+3.1; a*=.5; } return r; }
vec3 sky(vec3 d, vec3 sun){ float y=max(d.z,0.); vec3 c=mix(vec3(.52,.41,.36),vec3(.085,.155,.31),pow(clamp(y*1.7,0.,1.),.55)); float s=max(dot(d,sun),0.); c+=vec3(1.,.55,.28)*(pow(s,6.)*.34+pow(s,60.)*.5+pow(s,1500.)*14.); if(d.z>.02){ vec2 q=d.xy/(d.z+.12)*1.15; float f=smoothstep(.46,.80,fb(q+4.)); vec3 k=mix(vec3(.40,.40,.47),vec3(1.05,.78,.60),pow(s,2.)*.8+.2*fb(q*2.+9.)); c=mix(c,k,f*smoothstep(.02,.22,d.z)*.80); } return c; }
vec3 air(vec3 c, vec3 d, float g, vec3 sun){ float f=1.-exp(-g/34000.); return mix(c,sky(vec3(d.xy,abs(d.z)*.15+.01),sun)*vec3(.86,.90,1.),f); }'''
SKIN = '''uniform mat4 VP; uniform mat4 B[90]; in vec3 p, n; in vec2 uv; in vec4 bi, bw; '''
DR = C.program(vertex_shader='#version 330\n' + SKIN + 'uniform mat4 SVP; out vec3 w, m; out vec2 t; out vec4 s; void main(){ mat4 X=B[int(bi.x)]*bw.x+B[int(bi.y)]*bw.y+B[int(bi.z)]*bw.z+B[int(bi.w)]*bw.w; vec4 q=X*vec4(p,1); w=q.xyz; m=mat3(X)*n; t=uv; s=SVP*q; gl_Position=VP*q; }', fragment_shader='#version 330\n' + NOI + '''
uniform sampler2D td, tn, tt; uniform sampler2DShadow sm; uniform vec3 eye, sun; uniform float spec, expo; uniform int thru; in vec3 w, m; in vec2 t; in vec4 s; out vec4 o;
float shade(vec3 n){ vec3 q=s.xyz/s.w*.5+.5; if(any(lessThan(q,vec3(0)))||any(greaterThan(q,vec3(1)))) return 1.; float a=0.; for(int i=-2;i<3;i++) for(int j=-2;j<3;j++) a+=texture(sm,vec3(q.xy+vec2(i,j)/2600.,q.z-.0022)); return a/25.; }
void main(){ vec4 d4=texture(td,t); if(d4.a<.045) discard; vec3 d=d4.rgb; d*=d*1.55; vec3 n=normalize(m), v=normalize(eye-w); bool back=dot(n,v)<0.; if(back) n=-n; vec4 q4=texture(tn,t); vec3 q=q4.rgb*2.-1.; vec3 a=dFdx(w), b=dFdy(w); vec2 c=dFdx(t), e=dFdy(t); vec3 X=a*e.y-b*c.y; if(dot(X,X)>1e-14){ X=normalize(X-n*dot(n,X)); vec3 Y=cross(n,X)*(c.x*e.y-c.y*e.x<0.?-1.:1.); n=normalize(X*q.x+Y*q.y+n*max(q.z,.3)); }
 float sh=shade(n), nl=max(dot(n,sun),0.); vec3 S=vec3(1.62,1.18,.84)*2.05; vec3 r=d*S*nl*sh; r+=d*mix(vec3(.30,.27,.26),vec3(.36,.46,.66),n.z*.5+.5)*(.9); vec3 h=normalize(sun+v); float g=q4.a; r+=S*pow(max(dot(n,h),0.),mix(18.,60.,g))*g*spec*sh*.55; float fr=pow(1.-max(dot(n,v),0.),4.); r+=sky(reflect(-v,n)*vec3(1,1,.6),sun)*fr*(.10+.35*g*spec);
 if(thru==1){ float T=texture(tt,t).r; float bk=max(dot(-n,sun),0.); r+=S*T*pow(bk,.8)*vec3(1.05,.42,.19)*(d*2.6+.055)*mix(.55,1.,sh); r+=S*T*pow(max(dot(-v,sun),0.),5.)*vec3(1.,.40,.16)*.10; }
 o=vec4(air(r,-v,length(eye-w)*1.,sun),1); }''')
DP = C.program(vertex_shader='#version 330\n' + SKIN + 'void main(){ mat4 X=B[int(bi.x)]*bw.x+B[int(bi.y)]*bw.y+B[int(bi.z)]*bw.z+B[int(bi.w)]*bw.w; gl_Position=VP*X*vec4(p,1); vec3 k=n+uv.xyx; gl_Position.w+=k.x*1e-20; }', fragment_shader='#version 330\nvoid main(){}')
LAND = C.program(vertex_shader='#version 330\n' + NOI + '''uniform mat4 VP; uniform vec2 at; in vec2 q; out vec3 w; float ht(vec2 p){ vec2 k=p/24000.+3.7; k+=.35*vec2(vn(k*1.3),vn(k*1.3+9.)); float r=0., a=1.; mat2 M=mat2(1.6,1.2,-1.2,1.6); vec2 z=k; float pr=1.; for(int i=0;i<7;i++){ float v=1.-abs(2.*vn(z)-1.); v*=v; r+=v*a*pr; pr=v; z=M*z+2.7; a*=.42; } return r*6800.-10200.; }
void main(){ vec2 g=sign(q)*pow(abs(q),vec2(2.4))*70000.; g=floor((at+g)/40.)*40.; w=vec3(g,ht(g)); gl_Position=VP*vec4(w,1); }''', fragment_shader='#version 330\n' + NOI + '''uniform vec3 eye, sun; in vec3 w; out vec4 o; void main(){ vec3 n=normalize(cross(dFdx(w),dFdy(w))); if(n.z<0.) n=-n; float g=length(eye-w); vec3 b=vec3(fb(w.xy/140.)-fb(w.xy/140.+vec2(.08,0)),fb(w.xy/140.)-fb(w.xy/140.+vec2(0,.08)),0.); vec3 b2=vec3(fb(w.xy/700.)-fb(w.xy/700.+vec2(.06,0)),fb(w.xy/700.)-fb(w.xy/700.+vec2(0,.06)),0.); n=normalize(n+b*2.4*exp(-g/9000.)+b2*4.5); float s=smoothstep(.60,.76,n.z+.30*(fb(w.xy/900.)-.5)); vec3 rk=vec3(.085,.082,.086)*(.45+.6*fb(vec2(w.x+w.y,w.z*2.2)/310.)+.5*fb(w.xy/70.+w.z/90.)); vec3 sn=vec3(.56,.61,.70); vec3 d=mix(rk,sn,s); float tr=smoothstep(.52,.62,fb(w.xy/900.))*smoothstep(-6200.,-7800.,w.z)*smoothstep(.55,.8,n.z); d=mix(d,vec3(.045,.060,.050)*(.6+fb(w.xy/22.)),tr*.85); vec3 r=d*(vec3(1.62,1.18,.84)*1.5*max(dot(n,sun),0.)+mix(vec3(.18,.18,.2),vec3(.24,.32,.48),n.z)); vec3 v=normalize(w-eye); o=vec4(air(r,v,g,sun),1); }''')
SKYP = C.program(vertex_shader='#version 330\nuniform mat4 iV; in vec2 q; out vec3 d; void main(){ gl_Position=vec4(q,.999999,1); d=(iV*vec4(q,1,0)).xyz; }', fragment_shader='#version 330\n' + NOI + 'uniform vec3 sun; in vec3 d; out vec4 o; void main(){ vec3 e=normalize(d); o=vec4(e.z>0.?sky(e,sun):sky(vec3(e.xy,.01),sun),1); }')
POST = C.program(vertex_shader='#version 330\nin vec2 q; out vec2 t; void main(){ t=q*.5+.5; gl_Position=vec4(q,0,1); }', fragment_shader='#version 330\nuniform sampler2D a, b; uniform float k; in vec2 t; out vec4 o; void main(){ vec3 c=texture(a,t).rgb*k; vec3 g=vec3(0); float s=0.; for(int i=0;i<7;i++){ float l=2.5+i*.6; float e=exp(-i*.35); g+=textureLod(a,t,l).rgb*e; s+=e; } c+=max(g/s*k-.9,0.)*.28; c=(c*(2.51*c+.03))/(c*(2.43*c+.59)+.14); c=pow(clamp(c,0.,1.),vec3(1./2.2)); vec2 z=t-.5; o=vec4(c*(1.-.42*dot(z,z)),1); }')
Qd = C.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], 'f4').tobytes())
def tex(a, aniso=8.):
    a = np.asarray(Image.open(a) if not isinstance(a, np.ndarray) else a); k = 1 if a.ndim == 2 else a.shape[2]; t = C.texture((a.shape[1], a.shape[0]), k, a.tobytes()); t.build_mipmaps(); t.anisotropy = aniso; t.repeat_x = t.repeat_y = True; return t
def skinbuf(P, N, U, W, F, base=0):
    i = np.argsort(-W, 1)[:, :4]; w = np.take_along_axis(W, i, 1); w = w / w.sum(1, keepdims=True); v = C.buffer(np.c_[P, N, U, i + base, w].astype('f4').tobytes()); x = C.buffer(np.asarray(F).astype('i4').tobytes()); return [C.vertex_array(p, [(v, '3f 3f 2f 4f 4f', 'p', 'n', 'uv', 'bi', 'bw')], x) for p in (DR, DP)]
class Rider:
    """a man in plain Skyrim steel, hung by both hands from the bar; he swings below it and his legs trail"""
    def __init__(s, outfit='daedric'):
        import cloakgame as CG, heromocap as HM
        s.H = HM.human(); s.names = CG.moves_names() if hasattr(CG, 'moves_names') else None; Sk = CG._skel(); s.G = {n: np.r_[np.c_[np.array(q['g'][1:10]).reshape(3, 3) * q['g'][0], q['g'][10:13]], [[0, 0, 0, 1]]] for n, q in Sk.items()}; s.L = []; s.bones = []; png = lambda f: Image.open(f).convert('RGBA')
        for f, tx in CG.WORN[outfit]:
            d = CG.ARM / 'textures' / f'{tx}.dds'; n = CG.ARM / 'textures' / f'{tx}_n.dds'
            for nm, V, U, F, q, bn in CG.dump(f): s.L.append((V, U, F, q, bn, np.asarray(png(d)), np.asarray(png(n)) if n.exists() else np.full((4, 4, 4), (128, 128, 255, 40), np.uint8)))
        s.bones = sorted({b for l in s.L for b in l[4]}); s.va = []
        for V, U, F, q, bn, d, n in s.L:
            W = np.zeros((len(V), len(s.bones)))
            for k, b in enumerate(bn): W[:, s.bones.index(b)] += q[:, k]
            e = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]) if isinstance(F, np.ndarray) else None; F = np.asarray(F); e = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); N = np.zeros_like(V); [np.add.at(N, F[:, j], e) for j in range(3)]; _, inv = np.unique(np.round(V, 3), axis=0, return_inverse=True); inv = inv.ravel(); A = np.zeros((inv.max() + 1, 3)); np.add.at(A, inv, N); N = A[inv]; N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9; s.va.append((skinbuf(V, N, U, W, F), tex(d), tex(n)))
        s.sw = [Spring(17., 2.6), Spring(17., 2.6), Spring(22., 3.4)]
    def pose(s, hl, hr, X, acc, dt, t):
        """hands at hl, hr (world), X the dragon's frame (3x3), acc how hard he is thrown (its own frame: right, ahead)"""
        J = {n: g[:3, 3] for n, g in s.G.items()}; f = lambda k: next(n for n in J if k in n); a = s.sw[0](max(-.34, min(.42, -acc[1] * .45 - .05)), dt); b = s.sw[1](max(-.45, min(.45, -acc[0] * .7)), dt); lg = s.sw[2](a, dt); mid = (hl + hr) / 2; y = X[:, 1] * [1, 1, .35]; y /= np.linalg.norm(y); z = np.array([0, 0, 1.]); x = np.cross(y, z); x /= np.linalg.norm(x); z = np.cross(x, y); R0 = np.c_[x, y, z]
        R = R0 @ A_rx(.16 - .75 * a + .02 * math.sin(t * 1.3)) @ A_ry(b * .6); sh = (J[f('L UpperArm')] + J[f('R UpperArm')]) / 2; root = mid - R @ (sh + [0, 1.5, 0]) - R @ np.array([0, 0, 38.5]); M = {n: (R, root) for n in J}; w = lambda n, p: M[n][0] @ p + M[n][1]
        kids = lambda b: [n for n in J if s.under(n, b)]
        def turn(b, T): p = w(b, J[b]); [M.__setitem__(n, (T @ M[n][0], T @ (M[n][1] - p) + p)) for n in kids(b)]
        def aim(b, c, to): p = w(b, J[b]); u = w(c, J[c]) - p; v = to - p; u, v = u / np.linalg.norm(u), v / np.linalg.norm(v); ax = np.cross(u, v); q = np.linalg.norm(ax); turn(b, B.AxisAngle(ax, math.atan2(q, u @ v))) if q > 1e-6 else None
        for S, h, sg in (('L', hl, -1), ('R', hr, 1)):
            ua, fa, hd = f(f'{S} UpperArm'), f(f'{S} Forearm'), f(f'{S} Hand'); fg = f(f'{S} Finger20'); p = w(ua, J[ua]); l1, l2 = np.linalg.norm(J[fa] - J[ua]), np.linalg.norm(J[hd] - J[fa]); to = h - (h - p) / np.linalg.norm(h - p) * 7.; d = np.linalg.norm(to - p); d = min(d, (l1 + l2) * .995); u = (to - p) / np.linalg.norm(to - p); ca = (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d); pole = R @ np.array([sg * .9, -.35, -.2]); pole -= u * (pole @ u); pole /= np.linalg.norm(pole); el = p + u * l1 * ca + pole * l1 * math.sqrt(max(0, 1 - ca * ca)); aim(ua, fa, el); aim(fa, hd, p + u * d); aim(hd, fg, h + u * 6)
            for k in range(1, 5):
                for j, am in ((0, 1.15), (1, 1.5), (2, 1.0)):
                    n = [q for q in J if f'{S} Finger{k}{j}' in q]
                    if n: pn = M[n[0]][0]; ax = pn @ (np.cross(J[f(f'{S} Finger{k}1')] - J[f(f'{S} Finger{k}0')], np.array([sg * -1., 0, 0]) * -1)); ax = R @ np.array([1., 0, 0]) if np.linalg.norm(ax) < 1e-6 else ax / np.linalg.norm(ax); turn(n[0], B.AxisAngle(R @ np.array([1., 0, 0]), am))
            th, cf, ft = f(f'{S} Thigh'), f(f'{S} Calf'), f(f'{S} Foot'); q = .5 * sg; turn(th, B.AxisAngle(R @ np.array([1., 0, 0]), -.10 - .55 * lg - .10 * math.sin(t * 1.5 + q))); turn(cf, B.AxisAngle(R @ np.array([1., 0, 0]), -.34 - .20 * abs(lg) - .09 * math.sin(t * 1.7 + q + 1))); turn(ft, B.AxisAngle(R @ np.array([1., 0, 0]), -.55))
        o = []
        for b in s.bones: m = np.eye(4); Rr, T = M[b] if b in M else (R, root); m[:3, :3], m[:3, 3] = Rr, T; o.append(m)
        return np.array(o)
    def under(s, n, b):
        import cloakgame as CG
        P = CG._skel(); k = n; g = 0
        while k and g < 60:
            if k == b: return True
            k = P.get(k, {}).get('p') or P.get(k, {}).get('parent'); g += 1
        return False
def A_rx(a): return B.Rot(a, 0, 0)
def A_ry(a): return B.Rot(0, a, 0)
def persp(eye, at, fov, up=(0, 0, 1.), n=8., fr=90000.):
    f = at - eye; f /= np.linalg.norm(f); x = np.cross(f, up); x /= np.linalg.norm(x); u = np.cross(x, f); V = np.eye(4); V[0, :3], V[1, :3], V[2, :3] = x, u, -f; V[:3, 3] = -V[:3, :3] @ eye; F = 1 / math.tan(math.radians(fov) / 2); return np.array([[F * HT / WD, 0, 0, 0], [0, F, 0, 0], [0, 0, (fr + n) / (n - fr), 2 * fr * n / (n - fr)], [0, 0, -1, 0]]), V
def sound(PA, beats, END):
    import wave, scipy.signal as sg
    n = int(END * 44100); r = np.random.default_rng(3); tt = np.arange(n) / 44100; f = np.arange(len(PA)) / FPS; sp = np.interp(tt, f, [p[5] for p in PA]); fo = np.interp(tt, f, [p[7] for p in PA]); rl = np.interp(tt, f, [abs(p[2]) for p in PA]); w = r.normal(0, 1, n); lp = lambda x, a, b: sg.sosfilt(sg.butter(2, [a, b], 'band', fs=44100, output='sos'), x)
    k = np.clip((sp - 850) / 2300, 0, 1); gu = np.interp(tt, np.arange(0, END + 1, .35), np.convolve(r.uniform(.6, 1.2, int(END / .35) + 4), np.ones(3) / 3, 'same')[:len(np.arange(0, END + 1, .35))]); T = (lp(w, 90, 420) * .9 * (1 - .4 * k) + lp(w, 380, 1500) * (.16 + 1.0 * k) + lp(w, 1500, 5200) * (.03 + .30 * k)) * (.30 + .75 * k + .10 * rl) * gu
    for t, e in beats:   # (a wing's downstroke: a great soft push of air, the skin snapping full at its end)
        m = int(.62 * 44100); a = np.arange(m) / 44100; q = r.normal(0, 1, m); en = np.sin(np.pi * np.clip(a / .46, 0, 1)) ** 1.6; b = lp(q, 45, 260) * en * 3.2 + np.sin(2 * np.pi * (58 * a - 26 * a * a)) * en * .55 + lp(q, 500, 2400) * np.exp(-((a - .30) / .045) ** 2) * .22; i = int((t - .06) * 44100); b = b[:max(0, n - i)]; T[i:i + len(b)] += b * (.35 + .75 * e)
    T = np.tanh(T * .55 / (np.quantile(np.abs(T), .995) + 1e-6)) * .9; q = 22050; T[:q] *= np.linspace(0, 1, q); T[-q:] *= np.linspace(1, 0, q)
    with wave.open(str(O / 'fly.wav'), 'wb') as v: v.setnchannels(1); v.setsampwidth(2); v.setframerate(44100); v.writeframes((T * 32767).astype('<i2').tobytes())
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(O / 'fly_mute.mp4'), '-i', str(O / 'fly.wav'), '-c:v', 'libx264', '-preset', 'fast', '-crf', '24', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart', str(O / 'fly.mp4')], check=True)
def run(skin='base'):
    st = [float(x) for x in os.environ.get('STILL', '').split(',') if x]; SUB = 1 if st else 3; END = 25.2; dt = 1 / FPS; n = int(END * FPS); PA = path(n + 2, dt); rig = rig_(); fl = Flyer(rig); sk = rig.skin; rest = np.array([rig.bones[b][1] for b in sk]); h = rig.harness; hv, hd = skinbuf(np.array(h.P), np.array(h.N), np.array(h.U), rig.hW, h.T); dv, dd = skinbuf(rig.pos, rig.nrm, rig.uv, rig.W, rig.tri)
    td, tn, tt = [tex(O / f'{skin}_{k}.png') for k in 'dnt']; HX = pathlib.Path('/mnt/d/SteamLibrary/steamapps/common/Skyrim Special Edition/Data/Textures/CurseOfAlduin/Dragon'); ht, hn = tex(np.asarray(Image.open(HX / 'harness.dds').convert('RGBA'))), tex(np.asarray(Image.open(HX / 'harness_n.dds').convert('RGBA'))); man = Rider()
    g = 1100; q = np.linspace(-1, 1, g); gx, gy = np.meshgrid(q, q); I = np.arange(g * g).reshape(g, g); I = np.stack([I[:-1, :-1], I[:-1, 1:], I[1:, 1:], I[:-1, :-1], I[1:, 1:], I[1:, :-1]], -1).reshape(-1); land = C.vertex_array(LAND, [(C.buffer(np.c_[gx.ravel(), gy.ravel()].astype('f4').tobytes()), '2f', 'q')], C.buffer(I.astype('i4').tobytes())); skyv = C.vertex_array(SKYP, [(Qd, '2f', 'q')]); post = C.vertex_array(POST, [(Qd, '2f', 'q')])
    SR = 4096; dep = C.depth_texture((SR, SR)); dep.compare_func = '<='; dep.repeat_x = dep.repeat_y = False; SF = C.framebuffer(depth_attachment=dep); FB = C.framebuffer([C.texture((WD, HT), 4, dtype='f2', samples=4)], C.depth_renderbuffer((WD, HT), samples=4)); AC = C.framebuffer([C.texture((WD, HT), 4, dtype='f2')]); RSv = C.framebuffer([C.texture((WD, HT), 4, dtype='f2')]); OUT = C.framebuffer([C.texture((WD, HT), 3)]); add = C.program(vertex_shader='#version 330\nin vec2 q; void main(){ gl_Position=vec4(q,0,1); }', fragment_shader='#version 330\nuniform sampler2D a; uniform float k; out vec4 o; void main(){ o=texelFetch(a,ivec2(gl_FragCoord.xy),0)*k; }'); addv = C.vertex_array(add, [(Qd, '2f', 'q')])
    pp = None if st else subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{WD}x{HT}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', str(O / 'fly_mute.mp4')], stdin=subprocess.PIPE); last = None; hist = []; cam = None; vel0 = None; beats = []; ph0 = 0.
    # the shots: (from, how far to its side, behind(-)/ahead, above, what is looked at, lens)
    SH = [(0, (-230, -430, 120), (0, 40, -8), 40), (4.4, (50, -500, 170), (0, 50, 0), 42), (8.5, (-520, 60, 30), (0, 10, 0), 37), (13., (250, -370, 80), (0, 60, 0), 45), (18.4, (-190, 470, 50), (0, -30, 0), 38), (22.1, (390, 290, 70), (0, 10, -14), 38)]; names = {k: i for i, k in enumerate(sk)}; jr = np.random.default_rng(1)
    for f in range(n):
        t = f * dt; p, yaw, roll, turn, gam, sp, eff, fold = PA[f]; spd = min(1., max(0., (sp - 900) / 2600)); R, T = fl.step(dt, roll, turn, gam, spd, eff, fold); W = rig.world(R, T); Mz = B.Rot(0, 0, yaw) @ B.Rot(gam * .8 + .05 * (1 - fold), 0, 0) @ B.Rot(0, roll, 0); cen = np.array([0, -1500., 120.]); X = np.zeros((90, 4, 4)); X[:] = np.eye(4)
        def place(R_, P_): m = np.eye(4); m[:3, :3] = Mz @ R_ * SC; m[:3, 3] = Mz @ ((P_ - cen) * SC) + p; return m
        for i, b in enumerate(sk):
            Rb, Tb = W[b]; m = place(Rb, Tb); m[:3, 3] -= m[:3, :3] @ rest[i]; X[i] = m
        HL, HR = [Mz @ ((W[f'DG_Handle{S}'][1] - cen) * SC) + p for S in 'LR']; vel = (PA[f + 1][0] - p) / dt; vel0 = vel if vel0 is None else vel0 + (vel - vel0) * min(1, dt * 12); hist.append(vel); a_ = (vel - hist[max(0, f - 9)]) / max(dt * min(9, f), dt) if f else np.zeros(3); loc = np.array([math.cos(yaw) * a_[0] + math.sin(yaw) * a_[1], -math.sin(yaw) * a_[0] + math.cos(yaw) * a_[1]]) / 1500.; Y = man.pose(HL, HR, Mz, loc, dt, t)
        d_ = fl.DOWN * .30; beats += [(t, fl.E)] if f and ph0 % 1 < d_ <= fl.ph % 1 and fl.E > .05 else []; ph0 = fl.ph
        si = max(i for i, s in enumerate(SH) if t >= s[0]); _, off, lk, fov = SH[si]; cy = yaw if si != cam or cam is None else cyaw + (yaw - cyaw) * min(1, dt * 2.6); cyaw = cy; new = si != cam; cam = si; cg = B.Rot(0, 0, cy); up_ = np.array([0, 0, 1.]); ew = p + cg @ (np.array(off, float) * (1 + .10 * spd)) + [0, 0, -gam * 120 * (1 if off[1] < 0 else -.4)] + np.array([math.sin(t * .9), math.sin(t * .7 + 1), math.sin(t * 1.1 + 2)]) * 5; eye = ew if new else eye + (vel * dt) + (ew - eye - vel * dt) * min(1, dt * 5.); at = p + cg @ np.array(lk, float) + [0, 0, -14]
        cur = (X, Y, eye.copy(), at, p.copy()); prv = cur if last is None or new else last; last = cur
        if st and not any(abs(x - t) < dt / 2 for x in st): continue
        if f % 200 == 0: print(f, flush=True)
        AC.use(); C.viewport = (0, 0, WD, HT); C.clear(0, 0, 0, 0)
        for k in range(SUB):
            u = 1 - .55 * k / SUB; mix = lambda a, b: a * (1 - u) + b * u; XX, YY, ey, aa, pp_ = [mix(a, b) for a, b in zip(prv, cur)]; o = pp_.copy(); XX = XX.copy(); YY = YY.copy(); XX[:len(sk), :3, 3] -= o; YY[:, :3, 3] -= o; Pj, V = persp(ey - o, aa - o, fov); VP = Pj @ V; BM = np.tile(np.eye(4), (90, 1, 1)); BM[:len(sk)] = XX[:len(sk)]; YM = np.tile(np.eye(4), (90, 1, 1)); YM[:len(YY)] = YY; bt = lambda M: M.transpose(0, 2, 1).astype('f4').tobytes()
            _, SV = persp(SUN * 600, np.zeros(3), 40); OR = np.diag([1 / 250., 1 / 250., -1 / 700., 1]); OR[2, 3] = -600 / 700. ; SVP = OR @ SV; SF.use(); C.viewport = (0, 0, SR, SR); SF.clear(depth=1); C.enable(moderngl.DEPTH_TEST); C.disable(moderngl.BLEND); DP['VP'].write(SVP.T.astype('f4').tobytes()); DP['B'].write(bt(BM)); dd.render(); hd.render(); DP['B'].write(bt(YM)); [v[1].render() for v, _, _ in man.va]
            FB.use(); C.viewport = (0, 0, WD, HT); C.clear(0, 0, 0, 1, depth=1); FB.depth_mask = False; iV = np.linalg.inv(Pj @ np.block([[V[:3, :3], np.zeros((3, 1))], [np.zeros((1, 3)), np.ones((1, 1))]])); qv = np.array([[-1, -1], [1, -1], [-1, 1], [1, 1]], float); Fv = math.tan(math.radians(fov) / 2); iM = np.eye(4); iM[:3, :3] = V[:3, :3].T @ np.diag([Fv * WD / HT, Fv, -1.]); SKYP['iV'].write(iM.T.astype('f4').tobytes()); SKYP['sun'] = tuple(SUN); skyv.render(moderngl.TRIANGLE_STRIP); FB.depth_mask = True
            Vw = V.copy(); Vw[:3, 3] -= V[:3, :3] @ o; LAND['VP'].write((Pj @ Vw).T.astype('f4').tobytes()); LAND['at'] = tuple(o[:2]); LAND['eye'], LAND['sun'] = tuple(ey), tuple(SUN); land.render()
            U = DR; U['VP'].write(VP.T.astype('f4').tobytes()); U['SVP'].write(SVP.T.astype('f4').tobytes()); U['eye'], U['sun'] = tuple(ey - o), tuple(SUN); U['td'], U['tn'], U['tt'], U['sm'] = 0, 1, 2, 3; dep.use(3); U['B'].write(bt(BM)); td.use(0); tn.use(1); tt.use(2); U['thru'], U['spec'] = 1, .55; dv.render(); U['thru'] = 0; ht.use(0); hn.use(1); U['spec'] = .4; hv.render(); U['B'].write(bt(YM)); U['spec'] = .9
            for v, a, b in man.va: a.use(0); b.use(1); v[0].render()
            C.copy_framebuffer(RSv, FB); AC.use(); C.viewport = (0, 0, WD, HT); C.disable(moderngl.DEPTH_TEST); C.enable(moderngl.BLEND); C.blend_func = moderngl.ONE, moderngl.ONE; RSv.color_attachments[0].use(0); add['a'], add['k'] = 0, 1 / SUB; addv.render(moderngl.TRIANGLE_STRIP); C.disable(moderngl.BLEND)
        A_ = AC.color_attachments[0]; A_.build_mipmaps(); OUT.use(); C.viewport = (0, 0, WD, HT); A_.use(0); POST['a'], POST['k'] = 0, 1.; post.render(moderngl.TRIANGLE_STRIP); C.enable(moderngl.DEPTH_TEST); im = np.frombuffer(OUT.read(components=3), 'u1').reshape(HT, WD, 3)[::-1]
        if st: Image.fromarray(im).save(O / f'st_{t:05.2f}.jpg', quality=92)
        else: pp.stdin.write(np.ascontiguousarray(im).tobytes())
    if pp: pp.stdin.close(); pp.wait(); sound(PA, beats, END); print('drawn')
if __name__ == '__main__': run(*sys.argv[1:2])
