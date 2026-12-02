"""(Dec 2: his crash at launch) a crash log's CurseOfAlduin.dll+<offset> frames to our functions, read straight from the build's PDB
(the release's -pdb.zip) and the installed dll's section table - no Windows tools. Public symbols and every module's procedures
(statics in anonymous namespaces too).

    python3 pdbsym.py <CurseOfAlduin.pdb> <CurseOfAlduin.dll> 60B1BA BA6DE ...
"""
import struct, sys

pdb, dll = sys.argv[1], sys.argv[2]
addrs = [int(a, 16) for a in sys.argv[3:]]
f = open(pdb, 'rb')
hdr = f.read(56)
bs, fbm, nblocks, dirbytes, _, bmaddr = struct.unpack('<6I', hdr[32:56])
def rb(b): f.seek(b * bs); return f.read(bs)
nd = (dirbytes + bs - 1) // bs
d = b''.join(rb(b) for b in struct.unpack(f'<{nd}I', rb(bmaddr)[:4 * nd]))[:dirbytes]
ns = struct.unpack('<I', d[:4])[0]; sizes = struct.unpack(f'<{ns}I', d[4:4 + 4 * ns])
pos = 4 + 4 * ns; blocks = []
for s in sizes:
    n = 0 if s == 0xFFFFFFFF else (s + bs - 1) // bs
    blocks.append(struct.unpack(f'<{n}I', d[pos:pos + 4 * n])); pos += 4 * n
def stream(i): return b''.join(rb(b) for b in blocks[i])[:sizes[i]]
pe = open(dll, 'rb').read(4096)
o = struct.unpack('<I', pe[0x3c:0x40])[0]; nsec = struct.unpack('<H', pe[o + 6:o + 8])[0]; opt = struct.unpack('<H', pe[o + 20:o + 22])[0]
secs = [struct.unpack('<I', pe[o + 24 + opt + 40 * k + 12:o + 24 + opt + 40 * k + 16])[0] for k in range(nsec)]
dbi = stream(3)
symrec = struct.unpack('<H', dbi[20:22])[0]; modsize = struct.unpack('<i', dbi[24:28])[0]
best = {a: (None, -1) for a in addrs}
def scan(buf, start=0, procs=False):
    p = start
    while p + 4 <= len(buf):
        ln, kind = struct.unpack('<HH', buf[p:p + 4])
        if ln < 2: break
        r = buf[p + 4:p + 2 + ln]
        if kind == 0x110E:   # S_PUB32
            _, off, seg = struct.unpack('<IIH', r[:10]); name = r[10:].split(b'\0')[0]; size = 0
        elif procs and kind in (0x110F, 0x1110, 0x1146, 0x1147):   # S_LPROC32 / S_GPROC32 (and their _ID forms)
            size = struct.unpack('<I', r[12:16])[0]; off, seg = struct.unpack('<IH', r[28:34]); name = r[35:].split(b'\0')[0]
        else:
            p += 2 + ln; continue
        if 1 <= seg <= len(secs):
            rva = secs[seg - 1] + off
            for a in addrs:
                if rva <= a and (not procs or a < rva + size) and rva > best[a][1]: best[a] = (name.decode('latin1'), rva)
        p += 2 + ln
scan(stream(symrec))
mi = dbi[64:64 + modsize]; p = 0
while p < len(mi):
    sidx = struct.unpack('<H', mi[p + 34:p + 36])[0]; symb = struct.unpack('<I', mi[p + 36:p + 40])[0]
    n1 = mi.index(b'\0', p + 64); n2 = mi.index(b'\0', n1 + 1); p = (n2 + 1 + 3) & ~3
    if sidx != 0xFFFF and symb > 4: scan(stream(sidx)[:symb], 4, True)
for a in addrs: print(hex(a), best[a][0], '+' + hex(a - best[a][1]) if best[a][1] >= 0 else '')
