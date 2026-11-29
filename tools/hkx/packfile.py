"""Skyrim SE's animation files (Havok 2010.2.0-r1 binary packfiles, 64-bit layout) read in Python - the first step of our own
movesets (Noah, Nov 28: "let's do the animation keyed by code for all the new weapon types and polish the base Skyrim ones").

    python3 tools/hkx/packfile.py <file.hkx>       the file's sections, classes and objects

A packfile is a header, then sections (__classnames__, __types__, __data__); the data section's objects are found through its
virtual fixups (each object's offset and its class's name) and point at each other through its local and global fixups.
"""
import struct, sys, pathlib

MAGIC = (0x57E0E057, 0x10C0C010)


class Section:
    def __init__(self, f, at):
        tag = f[at:at + 19].split(b'\0')[0].decode()
        (self.start, self.local, self.glob, self.virt, self.exports, self.imports, self.end) = struct.unpack_from('<7I', f, at + 20)
        self.tag = tag
        self.data = f[self.start:self.start + self.end]


class Packfile:
    def __init__(self, raw):
        self.raw = raw
        m0, m1, self.user, self.version = struct.unpack_from('<4I', raw, 0)
        if (m0, m1) != MAGIC: raise ValueError('not a Havok packfile')
        self.layout = raw[16:20]   # bytes in a pointer, little endian, reuse padding, empty base class
        self.nsec, self.contentsSec, self.contentsOff, self.cnSec, self.cnOff = struct.unpack_from('<5i', raw, 20)
        self.contentsVersion = raw[40:56].split(b'\0')[0].decode()
        self.flags = struct.unpack_from('<i', raw, 56)[0]
        hdr = 64 + (16 if self.version >= 11 else 0)
        self.sections = [Section(raw, hdr + 48 * i) for i in range(self.nsec)]
        cn = self.sections[0].data
        # the class names: (signature u32, 0x09, name\0) - keyed by the name's offset in the section
        self.classnames = {}
        o = 0
        while o + 5 < len(cn):
            sig = struct.unpack_from('<I', cn, o)[0]
            if cn[o + 4] != 0x09: break
            end = cn.index(b'\0', o + 5)
            self.classnames[o + 5] = (cn[o + 5:end].decode(), sig)
            o = end + 1
        d = self.sections[2]
        self.data = d.data
        self.local = {}
        for o in range(d.local, d.glob - 7, 8):
            s, t = struct.unpack_from('<2I', d.data, o)
            if s != 0xFFFFFFFF: self.local[s] = t
        self.glob = {}
        for o in range(d.glob, d.virt - 11, 12):
            s, sec, t = struct.unpack_from('<3I', d.data, o)
            if s != 0xFFFFFFFF: self.glob[s] = (sec, t)
        self.objects = []   # (offset, class name)
        for o in range(d.virt, d.exports - 11, 12):
            s, sec, cno = struct.unpack_from('<3I', d.data, o)
            if s != 0xFFFFFFFF: self.objects.append((s, self.classnames[cno][0]))
        self.objects.sort()

    # ---- reading the data section
    def u8(self, o): return self.data[o]
    def i8(self, o): return struct.unpack_from('<b', self.data, o)[0]
    def u16(self, o): return struct.unpack_from('<H', self.data, o)[0]
    def i16(self, o): return struct.unpack_from('<h', self.data, o)[0]
    def u32(self, o): return struct.unpack_from('<I', self.data, o)[0]
    def i32(self, o): return struct.unpack_from('<i', self.data, o)[0]
    def f32(self, o): return struct.unpack_from('<f', self.data, o)[0]
    def ptr(self, o):
        """what the pointer at o points to: a data offset (or None)"""
        if o in self.local: return self.local[o]
        if o in self.glob: return self.glob[o][1]
        return None
    def array(self, o):
        """an hkArray at o: (where its items are, how many)"""
        return self.ptr(o), self.i32(o + 8)
    def cstr(self, o):
        p = self.ptr(o)
        if p is None: return None
        return self.data[p:self.data.index(b'\0', p)].decode('latin-1')
    def obj_of(self, cls): return [o for o, c in self.objects if c == cls]
    def signature(self, cls):
        for n, s in self.classnames.values():
            if n == cls: return s


def summary(path):
    pf = Packfile(pathlib.Path(path).read_bytes())
    print(path, 'version', pf.version, pf.contentsVersion, 'layout', list(pf.layout))
    for s in pf.sections: print(f'  {s.tag:16} start {s.start:6} end {s.end:6} local {s.local} glob {s.glob} virt {s.virt} exports {s.exports}')
    print('  classes', {n: hex(s) for n, s in pf.classnames.values()})
    for o, c in pf.objects: print(f'  {o:6} {c}')
    return pf


if __name__ == '__main__':
    for a in sys.argv[1:]: summary(a)
