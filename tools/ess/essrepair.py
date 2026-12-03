"""Repair a save esscheck.py flags: each created reference whose base form is missing is pointed at the XMarker instead.
Usage: python3 essrepair.py <in.ess> <out.ess> (write a new file; keep the original)"""
import struct,sys,zlib
exec(open(__import__('pathlib').Path(__file__).with_name('esscheck.py')).read().split("for fid,(t,fl,data) in forms.items():")[0].replace("d=open(sys.argv[1],'rb').read()","d=open(sys.argv[1],'rb').read()"))
# re-walk change forms keeping raw spans
o=cfOff-base; start=o; out=bytearray(); fixed=0
for i in range(cfc):
    s0=o
    fidb=b[o:o+3]; fid=ref(fidb); fl=struct.unpack_from('<I',b,o+3)[0]; ty=b[o+7]; vv=b[o+8]; o+=9
    ls=ty>>6; t=ty&63
    if ls==0: l1,l2=b[o],b[o+1]; o+=2
    elif ls==1: l1,l2=struct.unpack_from('<HH',b,o); o+=4
    else: l1,l2=struct.unpack_from('<II',b,o); o+=8
    raw=b[o:o+l1]; o+=l1
    rec=b[s0:o]
    if t in (0,1) and isinstance(fid,int) and fid>>24==0xFF:
        data=zlib.decompress(raw) if l2 else raw
        basef=ref(data[28:31])
        if isinstance(basef,int) and basef>>24==0xFF and basef not in forms:
            nd=bytearray(data); nd[28:31]=bytes([0x40,0x00,0x3B])   # (default form 0x3B: the XMarker)
            if l2:
                c=zlib.compress(bytes(nd)); L1,L2=len(c),len(nd); payload=c
            else:
                L1,L2=len(nd),0; payload=bytes(nd)
            nls=2 if max(L1,L2)>0xFFFF else (1 if max(L1,L2)>0xFF else 0)
            nls=max(nls,ls)
            hdr=bytearray(b[s0:s0+8]); hdr.append(vv); hdr[7]=(ty&63)|(nls<<6)
            hdr=bytes(b[s0:s0+7])+bytes([(ty&63)|(nls<<6),vv])
            sz={0:'<BB',1:'<HH',2:'<II'}[nls]
            rec=hdr+struct.pack(sz,L1,L2)+payload
            fixed+=1
            print('fixed %08X base %08X -> XMarker (compressed %s)'%(fid,basef,bool(l2)))
    out+=rec
end=o; delta=len(out)-(end-start)
nb=bytearray(b[:start])+out+b[end:]
# shift offsets after the change forms
q=pstart+pis
vals=list(struct.unpack_from('<6I',nb,q))
for k in range(6):
    if vals[k]>cfOff: vals[k]+=delta
struct.pack_into('<6I',nb,q,*vals)
print('fixed',fixed,'delta',delta)
# literal-only LZ4 block
def lz4lit(x):
    n=len(x); o=bytearray()
    if n<15: o.append(n<<4)
    else:
        o.append(0xF0); r=n-15
        while r>=255: o.append(255); r-=255
        o.append(r)
    o+=x; return bytes(o)
comp=lz4lit(bytes(nb))
hdrend=p  # p points at compressed data start in original file
new=bytearray(d[:hdrend-8])+struct.pack('<II',len(nb),len(comp))+comp
open(sys.argv[2],'wb').write(new)
