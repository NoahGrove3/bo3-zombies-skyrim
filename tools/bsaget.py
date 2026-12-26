"""read files out of the player's own Skyrim SE archives (.bsa v105), for building and previews only - what comes out is Skyrim's and is never committed.

    python3 tools/bsaget.py <word in the path> <out dir> <archive.bsa> ...      (out dir - : only list them)"""
import pathlib, struct, sys, lz4.frame
def files(f):
    f.seek(0); mg, ver, off, fl, nd, nf, ld, lf, _ = struct.unpack('<4sIIIIIIII', f.read(36)); D = [struct.unpack('<QIIQ', f.read(24)) for _ in range(nd)]; R = []
    for h, n, _, o in D: L = f.read(1)[0]; d = f.read(L)[:-1].decode('cp1252'); R += [(d, *struct.unpack('<QII', f.read(16))) for _ in range(n)]
    N = f.read(lf).split(b'\0'); return fl, [(d + '\\' + N[i].decode('cp1252'), s, o) for i, (d, h, s, o) in enumerate(R)]
def read(f, fl, s, o):
    c = bool(fl & 4) ^ bool(s & 0x40000000); s &= 0x3fffffff; f.seek(o)
    if fl & 0x100: k = f.read(1)[0]; f.read(k); s -= k + 1
    if not c: return f.read(s)
    f.read(4); return lz4.frame.decompress(f.read(s - 4))
if __name__ == '__main__':
    for a in sys.argv[3:]:
        with open(a, 'rb') as f:
            fl, L = files(f)
            for p, s, o in L:
                if sys.argv[1].lower() not in p.lower(): continue
                print(p, s & 0x3fffffff)
                if sys.argv[2] != '-': q = pathlib.Path(sys.argv[2]) / p.replace('\\', '/').lower(); q.parent.mkdir(parents=True, exist_ok=True); q.write_bytes(read(f, fl, s, o))
