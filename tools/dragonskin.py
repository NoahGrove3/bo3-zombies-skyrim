"""(Noah, Dec 25: "I also want the dragon glider to be refined as well for its looks") the glider dragon's skin at 4K x 8K: Skyrim's own sheet, with what it was too small to hold
worked in by where each spot lies on the body itself (so nothing stretches and no seam shows): fine scales between the big ones, worn pale at their edges, dirt in the hollows; on the
wings a net of veins, creases that run with the fingers, thin skin the sun shines through.

    python3 tools/dragonskin.py <diffuse.dds> <name> [width]        build/glider/<name>_d/_n/_t.png     (t: how much light comes through)"""
import pathlib, sys
import numpy as np, cv2, moderngl
from PIL import Image
sys.path.insert(0, str(pathlib.Path(__file__).parent)); import dragonbuild as B
ROOT = pathlib.Path(__file__).resolve().parent.parent; O = ROOT / 'build/glider'; TX = O / 'textures/actors/dragon'
FING = [('F11', 'F12'), ('F21', 'F22'), ('F31', 'F32'), ('F41', 'F42')]
def lines(rig):
    """the left wing's bones as lines, each finger to its own tip"""
    o = []
    for a, b in FING: p, q = rig.bones[f'DG_WingL{a}'][1], rig.bones[f'DG_WingL{b}'][1]; j = rig.skin.index(f'DG_WingL{b}'); V = rig.pos[rig.W[:, j] > .55]; d = (q - p) / np.linalg.norm(q - p); d = d if a != 'F11' else d; t = max((V - q) @ d) if len(V) else 60; o.append((p, q, q + d * t))
    J = lambda n: rig.bones[f'DG_WingL{n}'][1]; return o, [J('1'), J('2'), J('3')]
def segd(P, a, b): d = b - a; t = np.clip(((P - a) @ d) / (d @ d), 0, 1); return np.linalg.norm(P - (a + t[:, None] * d), axis=1), t
def sail(rig):
    """for every point: how far out on the open skin it is (0 on a bone, 1 mid-panel), which panel (0..3), how near the trailing edge"""
    P = rig.pos * [-1, 1, 1] * 1.; P = np.where(rig.pos[:, :1] > 0, P, rig.pos); F, (sh, el, wr) = lines(rig); D = np.stack([np.minimum(segd(P, a, b)[0], segd(P, b, c)[0]) for a, b, c in F] + [np.minimum(segd(P, sh, el)[0], segd(P, el, wr)[0])], 1); T = np.stack([np.linalg.norm(P - a, axis=1) / np.linalg.norm(c - a) for a, b, c in F], 1)
    wing = rig.W[:, [i for i, b in enumerate(rig.skin) if 'Wing' in b and not b.endswith('0')]].sum(1); o = np.sort(D, 1); w = np.clip(o[:, 0] / 46., 0, 1); w = w * w * (3 - 2 * w) * (wing > .5); ang = np.argsort(D[:, :4], 1)[:, :2]; pan = np.where((D[:, 3] < D[:, 2]) & (D[:, 4] < D[:, 2]), 3, np.clip(ang.min(1), 0, 2)); return w * (o[:, 0] > 5), pan, np.clip(T.max(1), 0, 1.3), P
def bake(src, name, w=4096):
    rig = B.Rig(O / 'dragon.txt', O / 'skel.txt', subdiv=True); s, pan, edge, _ = sail(rig); C = moderngl.create_standalone_context(backend='egl'); h = w * 2; tr = rig.tri; uv = rig.uv % 1.0001
    d0 = Image.open(src).convert('RGBA'); a0 = Image.open(TX / 'dragon_n.dds').convert('RGBA'); tx = lambda I: (lambda t: (t.build_mipmaps(), t)[1])(C.texture(I.size, 4, np.asarray(I).tobytes()))
    td, tn = tx(d0), tx(a0); V = np.c_[uv, rig.pos, rig.nrm, s].astype('f4')[tr].reshape(-1, 9)
    pg = C.program(vertex_shader='#version 330\nin vec2 u; in vec3 p, n; in float s; out vec2 t; out vec3 l, m; out float k; void main(){ t=u; l=p; m=n; k=s; gl_Position=vec4(u*2.-1.,0,1); }', fragment_shader='''#version 330
uniform sampler2D td, tn; in vec2 t; in vec3 l, m; in float k; layout(location=0) out vec4 o; layout(location=1) out vec4 q;
vec3 h3(vec3 p){ p=vec3(dot(p,vec3(127.1,311.7,74.7)),dot(p,vec3(269.5,183.3,246.1)),dot(p,vec3(113.5,271.9,124.6))); return fract(sin(p)*43758.5453); }
float vn(vec3 p){ vec3 i=floor(p), f=fract(p); f=f*f*(3.-2.*f); float r=0.; for(int a=0;a<8;a++){ vec3 g=vec3(a&1,(a>>1)&1,(a>>2)&1); r+=h3(i+g).x*mix(1.-f.x,f.x,g.x)*mix(1.-f.y,f.y,g.y)*mix(1.-f.z,f.z,g.z); } return r; }
float fb(vec3 p){ return vn(p)*.5+vn(p*2.1+7.)*.27+vn(p*4.3+3.)*.15+vn(p*8.7)*.08; }
vec3 wo(vec3 p){ vec3 i=floor(p), f=fract(p); float a=9.,b=9.,id=0.; for(int x=-1;x<2;x++)for(int y=-1;y<2;y++)for(int z=-1;z<2;z++){ vec3 g=vec3(x,y,z); vec3 h=h3(i+g); float d=length(g+.12+.76*h-f); if(d<a){ b=a; a=d; id=h.y; } else if(d<b) b=d; } return vec3(a,b-a,id); }
void main(){ vec4 d=texture(td,t), n0=texture(tn,t); vec3 L=vec3(abs(l.x),l.yz); float mem=smoothstep(.12,.55,k); float big=dot(d.rgb,vec3(.3,.6,.1));
 vec3 dm=L+(vec3(fb(L*.05),fb(L*.05+9.),fb(L*.05+19.))-.5)*7.; vec3 c1=wo(dm*vec3(1.,.74,1.)/5.2), c2=wo(dm/2.1);
 float sc=smoothstep(.02,.30,c1.y)*(1.-.55*c1.x*c1.x), fi=smoothstep(.02,.32,c2.y);
 // the wing's skin: a branching net of veins, fine creases across it
 vec3 vp=L+(vec3(fb(L*.021),fb(L*.021+31.),0.)-.5)*52.; vec3 v1=wo(vec3(vp.xy/46.,.5)), v2=wo(vec3(vp.yx/17.+4.,.5)); float ve=max(smoothstep(.085,.0,v1.y),.55*smoothstep(.085,.0,v2.y)); float cr=pow(1.-abs(2.*fb(vec3(L.xy*vec2(.055,.16)+fb(L*.03)*5.,2.))-1.),5.); float gr=fb(L*1.3);
 float H=mix(sc*.42+fi*.16+gr*.10, .5+ve*.34-cr*.24+(gr-.5)*.20, mem);
 float mot=fb(L*.028+3.); vec3 body=d.rgb*(.80+.27*sc)*(.92+.12*fi)*(.86+.36*mot)*(.95+.12*c1.z); body+=d.rgb*vec3(.34,.33,.30)*smoothstep(.35,.8,c1.y)*c1.z*.40;
 vec3 skin=d.rgb*(.95+.20*(gr-.5)*2.)*(.84+.38*mot); skin=mix(skin,skin*vec3(.74,.60,.58),ve*.55); skin*=1.-.20*cr; skin*=vec3(1.05,.99,.94);
 vec3 c=mix(body,skin,mem); float thru=mem*(.62+.45*gr)*(1.-.72*ve)*(1.-.30*cr)*smoothstep(.10,.9,k); o=vec4(c,d.a); q=vec4(H,mem,thru,mix(n0.a*(.45+.85*sc),n0.a*.8*(.7+.5*(1.-ve)),mem)); }''')
    fb_ = C.framebuffer([C.texture((w, h), 4, dtype='f2'), C.texture((w, h), 4, dtype='f2')]); fb_.use(); C.viewport = (0, 0, w, h); C.clear(0, 0, 0, 0); td.use(0); tn.use(1); pg['td'], pg['tn'] = 0, 1; C.disable(moderngl.CULL_FACE)
    va = C.vertex_array(pg, [(C.buffer(V.tobytes()), '2f 3f 3f 1f', 'u', 'p', 'n', 's')]); va.render(); R = lambda i: np.frombuffer(fb_.read(components=4, attachment=i, dtype='f2'), 'f2').reshape(h, w, 4).astype(np.float32)
    c, q = R(0), R(1); cov = np.zeros((h, w), np.uint8); pg2 = C.program(vertex_shader='#version 330\nin vec2 u; void main(){ gl_Position=vec4(u*2.-1.,0,1); }', fragment_shader='#version 330\nout vec4 o; void main(){ o=vec4(1); }'); f2 = C.framebuffer([C.texture((w, h), 1)]); f2.use(); C.clear(); C.vertex_array(pg2, [(C.buffer(V[:, :2].tobytes()), '2f', 'u')]).render(); cov = np.frombuffer(f2.read(components=1), 'u1').reshape(h, w) > 0
    # texels to a unit of skin, so a slope is a true slope
    T = V.reshape(-1, 3, 9); e = np.linalg.norm(np.cross(T[:, 1, 2:5] - T[:, 0, 2:5], T[:, 2, 2:5] - T[:, 0, 2:5]), axis=1); g = np.abs((T[:, 1, 0] - T[:, 0, 0]) * (T[:, 2, 1] - T[:, 0, 1]) - (T[:, 2, 0] - T[:, 0, 0]) * (T[:, 1, 1] - T[:, 0, 1])) * w * h; dens = np.sqrt(g.sum() / e.sum()); print('texels to a unit', dens)
    def pad(I):   # (the colour carried out past every seam)
        acc, wt = I * cov[..., None], cov.astype(np.float32); out = I.copy(); m = ~cov
        for sg in (2, 6, 20): a = cv2.GaussianBlur(acc, (0, 0), sg); b = cv2.GaussianBlur(wt, (0, 0), sg); a = a if a.ndim == 3 else a[..., None]; k = m & (b > .02); out[k] = a[k] / b[k][:, None]; m = m & ~k
        return out
    q, col = pad(q), pad(c[..., :3]); H = q[..., 0]; amp = np.where(q[..., 1] > .5, 1.5, 1.15) * dens; gx = cv2.Sobel(H, cv2.CV_32F, 1, 0, scale=.125) * amp; gy = cv2.Sobel(H, cv2.CV_32F, 0, 1, scale=.125) * amp; ed = cv2.erode(cov.astype(np.uint8), np.ones((3, 3))) > 0; gx *= ed; gy *= ed
    n = cv2.resize(np.asarray(a0)[..., :3].astype(np.float32) / 127.5 - 1, (w, h), interpolation=cv2.INTER_CUBIC); n[..., 0] = n[..., 0] / np.maximum(n[..., 2], .2) - gx; n[..., 1] = n[..., 1] / np.maximum(n[..., 2], .2) - gy; n[..., 2] = 1; n /= np.linalg.norm(n, axis=2, keepdims=True)
    al = cv2.resize(np.asarray(d0)[..., 3], (w, h), interpolation=cv2.INTER_CUBIC); u8 = lambda x: (np.clip(x, 0, 1) * 255).astype(np.uint8)
    Image.fromarray(np.dstack([u8(col), al])).save(O / f'{name}_d.png', compress_level=1); Image.fromarray(np.dstack([u8(n * .5 + .5), u8(q[..., 3])])).save(O / f'{name}_n.png', compress_level=1); Image.fromarray(u8(q[..., 2])).save(O / f'{name}_t.png', compress_level=1); print(name, w, h, 'alpha', al.mean())
if __name__ == '__main__': bake(sys.argv[1], sys.argv[2], int((sys.argv + [4096])[3]) if len(sys.argv) > 3 else 4096)
