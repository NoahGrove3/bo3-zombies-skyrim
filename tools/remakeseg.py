import sys,pathlib; sys.path.insert(0,'/home/claude/bo3-zombies-skyrim/tools')
import numpy as np, cv2, depthmap
R=pathlib.Path('/home/claude/bo3-zombies-skyrim'); el=lambda n: cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(n,n))
def raw(k):
    if k=='mistblade':
        p=R/'build/mistblade/up4_clean.png'
        if not p.exists():
            import refbuild; cv2.imwrite(str(p),refbuild.up4(cv2.imread(str(R/'references/eleven/42_clean.png'))))
        return cv2.imread(str(p))
    for n in ('up4_orig.png','up4.png'):
        if (R/f'build/{k}/{n}').exists() and not (n=='up4_orig.png' and k!='pistonlance'): return cv2.imread(str(R/f'build/{k}/{n}'))
def seg(k):
    im=raw(k); h,w=im.shape[:2]; f=1400/h; s=cv2.resize(im,None,fx=f,fy=f,interpolation=cv2.INTER_AREA); D=depthmap.depth(cv2.cvtColor(s,cv2.COLOR_BGR2RGB),tile=int(1022*(s.shape[1]/s.shape[0])**.5)//14*14); H,W=s.shape[:2]
    lab=cv2.cvtColor(s,cv2.COLOR_BGR2LAB).astype(np.float32); y,x=np.mgrid[0:H,0:W]; e=max(6,W//40); b=np.zeros((H,W),bool); b[:, :e]=b[:, -e:]=True; b[:4]=True
    b&=np.abs(lab-np.median(lab[b],0)).sum(2)<14
    A=np.c_[np.ones(b.sum()),x[b]/W,y[b]/H]; bg=np.dstack([(np.c_[np.ones(H*W),x.ravel()/W,y.ravel()/H]@np.linalg.lstsq(A,lab[b][:,i],rcond=None)[0]).reshape(H,W) for i in range(3)])
    d=np.abs(lab-bg).sum(2); dd=cv2.GaussianBlur(d,(0,0),1); grad=cv2.morphologyEx(cv2.cvtColor(s,cv2.COLOR_BGR2GRAY),cv2.MORPH_GRADIENT,el(3)); np.savez_compressed(f'/tmp/im/seg_{k}.npz',d=d.astype(np.float16),D=D.astype(np.float16)); 
    v=np.hstack([s,cv2.cvtColor(np.clip(d*4,0,255).astype(np.uint8),cv2.COLOR_GRAY2BGR),cv2.cvtColor((D*255).clip(0,255).astype(np.uint8),cv2.COLOR_GRAY2BGR)]); print(k,im.shape,flush=True); return cv2.resize(v,None,fx=.7,fy=.7,interpolation=3)
for i,ks in enumerate((('mistblade','arcanemaul','soulrender','keyhammer'),('whisperedge','pistonlance','fallenstar','bound'),('griefblade','nightcaller','bonereaper'))): cv2.imwrite(f'/tmp/im/sg{i}.jpg',np.hstack([seg(k) for k in ks]),[1,85])
