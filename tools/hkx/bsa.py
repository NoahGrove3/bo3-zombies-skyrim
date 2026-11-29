"""Skyrim SE's archives (.bsa, version 105) listed and read: python3 tools/hkx/bsa.py <archive> [pattern] [out dir]"""
import fnmatch, pathlib, struct, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import bsalz4


def entries(path):
    f = open(path, 'rb').read()
    magic, ver, off, aflags, nfold, nfile, lfold, lfile, fflags = struct.unpack_from('<4s8I', f, 0)
    assert magic == b'BSA\0' and ver == 105, (magic, ver)
    folders = [struct.unpack_from('<QIIQ', f, off + 24 * i) for i in range(nfold)]
    o = off + 24 * nfold
    recs = []
    for h, n, _, _ in folders:
        ln = f[o]; name = f[o + 1:o + ln].decode('latin-1'); o += 1 + ln
        for k in range(n):
            fh, size, fo = struct.unpack_from('<QII', f, o); o += 16
            recs.append([name, size, fo])
    names = f[o:o + lfile].split(b'\0')
    out = []
    for (d, size, fo), n in zip(recs, names):
        out.append((d + '\\' + n.decode('latin-1'), size, fo))
    return f, aflags, out


def read(f, aflags, size, fo):
    comp = bool(aflags & 4) ^ bool(size & 0x40000000)
    size &= 0x3FFFFFFF
    d = f[fo:fo + size]
    if aflags & 0x100:
        ln = d[0]; d = d[1 + ln:]
    return bsalz4.unpack(d) if comp else d


if __name__ == '__main__':
    f, fl, ents = entries(sys.argv[1])
    pat = sys.argv[2].lower() if len(sys.argv) > 2 else '*'
    hits = [e for e in ents if fnmatch.fnmatch(e[0].lower(), pat)]
    for n, s, o in hits[:4000]:
        if len(sys.argv) > 3:
            p = pathlib.Path(sys.argv[3]) / n.replace('\\', '/'); p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(read(f, fl, s, o))
        else: print(n, s & 0x3FFFFFFF)
    print(len(hits), 'of', len(ents))
