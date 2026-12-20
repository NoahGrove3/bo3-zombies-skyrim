"""(Dec 19, 22:50) the cursed echo UI pack: one shared processing chain so every sound sits in the same space.
Pick: per sound, the take closest to the pack's median brightness. Chain: trim, the same EQ (high-pass 45 Hz, a soft
low-pass 11 kHz, -2 dB around 3 kHz so nothing pokes), one shared stereo 'cursed hall' reverb (synthesised, dark,
1.4 s), the same loudness per class (small vs the big moments), the same short fade."""
import json,subprocess,numpy as np,os,sys
from scipy.signal import fftconvolve, butter, sosfilt
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SR=44100   # raw takes in ./raw, sessions.txt beside them
BIG={'sx_tier_up','sx_level_up','sx_countdown_last','sx_menu_start','sx_night_tally','sx_shout_ready','sx_essence_spend'}
def dec(f):
    b=subprocess.run(['ffmpeg','-v','error','-i',f,'-f','f32le','-ac','2','-ar',str(SR),'-'],capture_output=True).stdout
    return np.frombuffer(b,np.float32).reshape(-1,2).copy()
def cent(x):
    m=x.mean(1); X=np.abs(np.fft.rfft(m*np.hanning(len(m)))); f=np.fft.rfftfreq(len(m),1/SR); return (X*f).sum()/(X.sum()+1e-9)
names=[l.split()[0] for l in open('sessions.txt')]
takes={n:{k:dec(f'raw/{n}_{k}.mp3') for k in 'ab'} for n in names}
cs={n:{k:cent(v) for k,v in t.items() if np.abs(v).max()>1e-3} for n,t in takes.items()}
med=np.median([c for d in cs.values() for c in d.values()])
pick={n:min(d,key=lambda k:abs(np.log(d[k]/med))) for n,d in cs.items()}
# the shared reverb: two decorrelated noise tails, darker as they decay
rng=np.random.default_rng(7); L=int(1.4*SR); t=np.arange(L)/SR
ir=[]
for ch in range(2):
    n=rng.standard_normal(L)*np.exp(-t/0.38)
    lo=sosfilt(butter(2,2500,'low',fs=SR,output='sos'),n); n=n*np.exp(-t/0.15)+lo*(1-np.exp(-t/0.15))
    n[:int(0.012*SR)]=0; ir.append(n/np.sqrt((n**2).sum()))
ir=np.stack(ir,1)
hp=butter(2,45,'high',fs=SR,output='sos'); lp=butter(2,11000,'low',fs=SR,output='sos')
def peq(x,f0,g,q=1.0):   # one peaking cut (RBJ)
    A=10**(g/40); w=2*np.pi*f0/SR; al=np.sin(w)/(2*q)
    b=[1+al*A,-2*np.cos(w),1-al*A]; a=[1+al/A,-2*np.cos(w),1-al/A]
    from scipy.signal import lfilter; return lfilter(np.array(b)/a[0],np.array(a)/a[0],x,axis=0)
out={}
for n in names:
    x=takes[n][pick[n]]
    e=np.abs(x).max(1); i=np.argmax(e>10**(-50/20)*e.max()); x=x[max(0,i-int(0.003*SR)):]
    x=sosfilt(hp,x,axis=0); x=sosfilt(lp,x,axis=0); x=peq(x,3000,-2.0)
    big=n in BIG; wet=0.22 if big else 0.14
    tail=int(1.4*SR*(0.8 if big else 0.45))
    xp=np.vstack([x,np.zeros((tail,2))])
    rv=np.stack([fftconvolve(xp[:,c],ir[:,c])[:len(xp)] for c in range(2)],1)
    y=xp*(1-wet)+rv*wet*2.2
    # loudness on the loud part: small -27 dB RMS, big -21; peaks held under -6 / -3
    env=np.sqrt((y**2).mean(1)); act=env>env.max()*0.1
    rms=np.sqrt((y[act]**2).mean())+1e-9
    g=10**(((-21 if big else -27)-20*np.log10(rms))/20); cap=10**((-3 if big else -6)/20)
    g=min(g,cap/np.abs(y).max()); y*=g
    # end: cut where it has died away, then the same fade
    e=np.abs(y).max(1); last=len(e)-np.argmax(e[::-1]>10**(-60/20))
    y=y[:min(len(y),last+int(0.05*SR))]; f=min(len(y)//3,int(0.12*SR)); y[-f:]*=np.linspace(1,0,f)[:,None]**2
    out[n]=y
    print(f'{n:22s} {pick[n]} {len(y)/SR:4.2f}s peak {20*np.log10(np.abs(y).max()):5.1f}')
os.makedirs('done',exist_ok=True)
for n,y in out.items():
    (np.clip(y,-1,1)*32767).astype('<i2').tofile('t.raw')
    subprocess.run(['ffmpeg','-v','error','-y','-f','s16le','-ar',str(SR),'-ac','2','-i','t.raw',f'done/{n}.wav'],check=True)
os.remove('t.raw'); json.dump(pick,open('picks.json','w'))
