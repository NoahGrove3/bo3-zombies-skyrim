"""A Skyrim SE save's created references whose base form is missing from the save (forms made at run time) - the loader falls over them.
Usage: python3 esscheck.py <save.ess>"""
import struct,sys,zlib,collections
def lz4(src, n):
    out=bytearray(); i=0
    while i<len(src):
        t=src[i]; i+=1; l=t>>4
        if l==15:
            while True:
                b=src[i]; i+=1; l+=b
                if b!=255: break
        out+=src[i:i+l]; i+=l
        if i>=len(src): break
        off=src[i]|src[i+1]<<8; i+=2; m=t&15
        if m==15:
            while True:
                b=src[i]; i+=1; m+=b
                if b!=255: break
        m+=4; s=len(out)-off
        for k in range(m): out.append(out[s+k])
    return bytes(out)
d=open(sys.argv[1],'rb').read(); p=13
hs=struct.unpack_from('<I',d,p)[0]; p+=4; h0=p
ver,num=struct.unpack_from('<II',d,p); p+=8
def ws():
    global p
    n=struct.unpack_from('<H',d,p)[0]; s=d[p+2:p+2+n].decode('latin1'); p+=2+n; return s
name=ws(); lvl=struct.unpack_from('<I',d,p)[0]; p+=4; loc=ws(); date=ws(); race=ws(); p+=2+4+4+8
w,hh=struct.unpack_from('<II',d,p); p+=8; comp=struct.unpack_from('<H',d,p)[0]; p+=2
assert p==h0+hs, (p,h0,hs)
p+=w*hh*4
ul,cl=struct.unpack_from('<II',d,p); p+=8
body=lz4(d[p:p+cl],ul) if comp==2 else d[p:]
print(name,lvl,loc,date,'ver',ver,'comp',comp,len(body),ul)
b=body; q=0
fv=b[0]; q=1; pis=struct.unpack_from('<I',b,q)[0]; q+=4; pstart=q
cnt=b[q]; q+=1; plugins=[]
def bws():
    global q
    n=struct.unpack_from('<H',b,q)[0]; s=b[q+2:q+2+n].decode('latin1'); q+=2+n; return s
for _ in range(cnt): plugins.append(bws())
light=[]
if fv>=78:
    lc=struct.unpack_from('<H',b,q)[0]; q+=2
    for _ in range(lc): light.append(bws())
q=pstart+pis
flt=struct.unpack_from('<6I4I',b,q); 
fidOff,ut3,g1,g2,cfOff,g3,g1c,g2c,g3c,cfc=flt
# find base: offsets are file-relative; body corresponds to file offset X. try base = fidOff - (location in body)
# brute: try candidate bases so that reading count at fidOff-base is sane
for base in range(0,400000):
    o=fidOff-base
    if o<0 or o+4>len(b): continue
    c=struct.unpack_from('<I',b,o)[0]
    if 1000<c<200000 and o+4+4*c<=len(b):
        o2=cfOff-base
        if 0<o2<len(b):
            # check first change form plausible
            t=b[o2+7]&0x3f
            if t<64: break
print('base',base,'formIDs',c,'changeforms',cfc)
o=fidOff-base; nf=struct.unpack_from('<I',b,o)[0]; fids=struct.unpack_from('<%dI'%nf,b,o+4)
def ref(x):
    v=(x[0]<<16)|(x[1]<<8)|x[2]; t=v>>22; v&=0x3FFFFF
    if t==0: return fids[v-1] if v else 0
    if t==1: return v
    if t==2: return 0xFF000000|v
    return ('?',v)
o=cfOff-base; forms={}; refs=[]
types=collections.Counter()
for i in range(cfc):
    fid=ref(b[o:o+3]); fl=struct.unpack_from('<I',b,o+3)[0]; ty=b[o+7]; vv=b[o+8]; o+=9
    ls=ty>>6; t=ty&63
    if ls==0: l1,l2=b[o],b[o+1]; o+=2
    elif ls==1: l1,l2=struct.unpack_from('<HH',b,o); o+=4
    else: l1,l2=struct.unpack_from('<II',b,o); o+=8
    data=b[o:o+l1]; o+=l1
    if l2: 
        try: data=zlib.decompress(data)
        except Exception as e: data=None
    forms[fid]=(t,fl,data); types[t]+=1
print('types',sorted(types.items()))
pl=plugins
def who(f):
    if not isinstance(f,int): return str(f)
    hi=f>>24
    if hi==0xFF: return 'CREATED %08X'%f
    if hi==0xFE: return 'light %s %03X'%(light[(f>>12)&0xFFF] if ((f>>12)&0xFFF)<len(light) else '?', f&0xFFF)
    return '%s %06X'%(pl[hi] if hi<len(pl) else '?', f&0xFFFFFF)
bad=collections.Counter()
for fid,(t,fl,data) in forms.items():
    if t not in (0,1) or not isinstance(fid,int) or (fid>>24)!=0xFF or data is None: continue
    # created ref: initial data type 5: refid cell, 6 floats, u8, refid base
    try:
        basef=ref(data[3+24+1:3+24+4])
    except Exception: continue
    k=who(basef)
    if isinstance(basef,int) and (basef>>24)==0xFF:
        st='base in save' if basef in forms else 'BASE MISSING'
        bad[(t,k if basef in forms else 'missing',st)]+=1
    elif basef==0: bad[(t,'ZERO','')]+=1
for k,v in sorted(bad.items(),key=lambda x:-x[1]): print(v,k)
print('created refs total', sum(1 for f,(t,fl,dd) in forms.items() if t in (0,1) and isinstance(f,int) and f>>24==0xFF))
for fid,(t,fl,data) in forms.items():
    if t not in (0,1) or not isinstance(fid,int) or (fid>>24)!=0xFF or data is None: continue
    basef=ref(data[3+24+1:3+24+4])
    if isinstance(basef,int) and (basef>>24)==0xFF and basef not in forms:
        pos=struct.unpack_from('<6f',data,3)
        print('ref %08X flags %08X base %08X cell %s pos %.0f %.0f %.0f len %d'%(fid,fl,basef,who(ref(data[0:3])),*pos[:3],len(data)))
