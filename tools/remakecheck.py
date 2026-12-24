"""quick look at new.nif: python ck.py key.. -> /tmp/im/ck_<key>.jpg front, 3/4, edge + close hilt (moderngl)"""
import sys,pathlib; sys.path.insert(0,'/home/claude/bo3-zombies-skyrim/tools')
import numpy as np, cv2, moderngl, math
R=pathlib.Path('/home/claude/bo3-zombies-skyrim/build/remake'); C=moderngl.create_standalone_context(backend='egl')
VS='#version 330\nuniform mat4 M; uniform mat3 R; in vec3 p; in vec3 n; in vec2 u; out vec3 w; out vec3 P; out vec2 t; void main(){ t=u; w=R*n; P=R*p; gl_Position=M*vec4(p,1); }'
FS='''#version 330
uniform sampler2D T; uniform sampler2D B; in vec3 w; in vec3 P; in vec2 t; out vec4 o; uniform float clay;
void main(){ vec3 n=normalize(w); vec3 d1=dFdx(P),d2=dFdy(P); vec2 a=dFdx(t),b=dFdy(t); vec3 q1=cross(d2,n),q2=cross(n,d1); vec3 T1=q1*a.x+q2*b.x,B1=q1*a.y+q2*b.y; float m=inversesqrt(max(dot(T1,T1),dot(B1,B1))); vec4 s=texture(B,t); vec3 x=s.xyz*2-1; vec3 N=normalize(T1*m*x.x+B1*m*x.y+n*x.z); if(clay>.5) N=n;
 vec3 c=clay>.5?vec3(.35):pow(texture(T,t).rgb,vec3(2.2)); vec3 r=c*.32*(.6+.4*N.y); vec3 L[3]=vec3[3](normalize(vec3(-.5,.6,.7)),normalize(vec3(.8,.1,.5)),normalize(vec3(.1,-.6,.5))); float k[3]=float[3](2.2,1.0,.5); for(int i=0;i<3;i++){ float l=max(dot(N,L[i]),0); vec3 h=normalize(L[i]+vec3(0,0,1)); r+=k[i]*(c*l+.55*(clay>.5?.2:s.a)*pow(max(dot(N,h),0),42.)*vec3(.9,.95,1)); } o=vec4(pow(r/(1+r*.35),vec3(1/2.2)),1); }'''
pr=C.program(vertex_shader=VS,fragment_shader=FS)
def tex(a): t=C.texture(a.shape[1::-1],a.shape[2],np.ascontiguousarray(a).tobytes(),alignment=1); t.build_mipmaps(); t.filter=(moderngl.LINEAR_MIPMAP_LINEAR,moderngl.LINEAR); t.anisotropy=8; return t
def go(key):
    w=R/key; z=np.load(w/'piece.npz'); V,N,F,UV=z['V'],z['N'],z['F'],z['UV']; n=len(V); P=np.r_[V,V*[1,1,-1]]; Nn=np.r_[N,N*[1,1,-1]]; U=np.r_[UV,UV]; I=np.r_[F,F[:,::-1]+n].astype('i4')
    d=cv2.cvtColor(cv2.imread(str(w/'d.png')),cv2.COLOR_BGR2RGB); nm=cv2.cvtColor(cv2.imread(str(w/'n.png'),-1),cv2.COLOR_BGRA2RGBA); Td,Tn=tex(d),tex(nm); vb=C.buffer(np.c_[P,Nn,U].astype('f4').tobytes()); va=C.vertex_array(pr,[(vb,'3f 3f 2f','p','n','u')],C.buffer(I.tobytes())); L=np.ptp(V[:,1]); mid=(V[:,1].max()+V[:,1].min())/2
    def shot(W,H,ang,fy,size,fx=0,clay=0,roll=90):     # length across the picture, tip left
        S=2; ms=C.framebuffer([C.renderbuffer((W*S,H*S),4,samples=4)],C.depth_renderbuffer((W*S,H*S),samples=4)); rs=C.framebuffer([C.renderbuffer((W*S,H*S),4)]); a=math.radians(ang); Ry=np.array([[math.cos(a),0,math.sin(a)],[0,1,0],[-math.sin(a),0,math.cos(a)]]); r=math.radians(roll); Rz=np.array([[math.cos(r),-math.sin(r),0],[math.sin(r),math.cos(r),0],[0,0,1]]); Q=Rz@Ry; c=Q@np.array([fx,fy,0]); M=np.eye(4); s=2/size; M[:3,:3]=np.diag([s,s*W/H,-s*.25])@Q; M[:3,3]=-np.array([s,s*W/H,0])*c
        ms.use(); C.enable(moderngl.DEPTH_TEST); ms.clear(.27,.28,.30,1); pr['M'].write(M.T.astype('f4').tobytes()); pr['R'].write(Q.T.astype('f4').tobytes()); pr['clay'].value=clay; Td.use(0); Tn.use(1); pr['T'].value=0; pr['B'].value=1; va.render(); C.copy_framebuffer(rs,ms); im=np.frombuffer(rs.read(components=3),np.uint8).reshape(H*S,W*S,3)[::-1]; return cv2.cvtColor(cv2.resize(im,(W,H),interpolation=cv2.INTER_AREA),cv2.COLOR_RGB2BGR)
    wd=np.ptp(V[:,0]); mx=(V[:,0].max()+V[:,0].min())/2; W=1800; sz=L*1.03; h=int(max(260,min(1000,W*wd/sz*1.06))); q=[shot(W,h,0,mid,sz,mx),shot(W,h,38,mid,sz,mx),shot(W,230,90,mid,sz,0)]
    fy=float(sys.argv[-1]) if sys.argv[-1].replace('.','').replace('-','').isdigit() else None
    if fy is None:
        import remakemore as RM; e=RM.W[key]; ga=e.get('grip',(.5,.5))[0]; fy=e['y'][1]-L*(ga-.03 if ga>.5 else .12)
    s2=L*.36; q.append(np.hstack([shot(900,640,25,fy,s2,0),shot(900,640,25,fy,s2,0,1)])); cv2.imwrite(f'/tmp/im/ck_{key}.jpg',np.vstack(q),[1,88])
for k in sys.argv[1:]:
    if (R/k).exists(): go(k)
