"""Our own animations written as Skyrim SE reads them: a Havok 2010.2.0-r1 binary packfile, 64-bit, holding one
hkaAnimationContainer with one hkaSplineCompressedAnimation and its hkaAnimationBinding - the same classes (and signatures) as
Skyrim's own files.

    write_hkx(path, tracks, duration, annotations)
        tracks: one per bone in the skeleton's order, each (pos F x 3, rot F x 4 as x y z w, scale F x 3) over F frames
        annotations: [(seconds, text)] - the game's events in the animation (HitFrame, weaponSwing, SoundPlay..., attackWinStart...)

    python3 tools/hkx/write.py roundtrip <file.hkx>   decodes a file, writes it again ours, decodes that, and compares
"""
import struct, sys, pathlib
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from packfile import Packfile

SIG = {'hkClass': 0x75585ef6, 'hkClassMember': 0x5c7ea4c2, 'hkClassEnum': 0x8a3609cf, 'hkClassEnumItem': 0xce6f8a6c,
       'hkRootLevelContainer': 0x2772c11e, 'hkaAnimationContainer': 0x8dc20333, 'hkaSplineCompressedAnimation': 0x792ee0bb,
       'hkaAnimationBinding': 0x66eac971}
MAXF = 256


class Buf:
    def __init__(self): self.b = bytearray()
    def align(self, n, fill=0):
        while len(self.b) % n: self.b.append(fill)
    def u8(self, v): self.b += struct.pack('<B', v)
    def u16(self, v): self.b += struct.pack('<H', v)
    def u32(self, v): self.b += struct.pack('<I', v)
    def i32(self, v): self.b += struct.pack('<i', v)
    def f32(self, v): self.b += struct.pack('<f', v)
    def raw(self, v): self.b += v


# ---------------------------------------------------------------------------------------------------- the spline data
def _const(a, tol):
    return np.max(np.abs(a - a[0])) <= tol


def _vec_track(B, frames, ident, tol):
    """a position or scale over a block's frames: its mask byte, and its bytes written into B (16-bit control points)"""
    spl = [not _const(frames[:, i], tol) for i in range(3)]
    sta = [not spl[i] and abs(frames[0, i] - ident) > tol for i in range(3)]
    mask = sum((0x10 << i) for i in range(3) if spl[i]) | sum((1 << i) for i in range(3) if sta[i])
    if any(spl):
        n = len(frames) - 1
        B.u16(n); B.u8(1)
        B.raw(bytes([0] + list(range(len(frames))) + [len(frames) - 1]))   # (degree 1, clamped: n + 3 knots)
        B.align(4)
        lim = []
        for i in range(3):
            if spl[i]:
                lo, hi = float(frames[:, i].min()), float(frames[:, i].max())
                B.f32(lo); B.f32(hi); lim.append((i, lo, hi))
            elif sta[i]: B.f32(float(frames[0, i]))
        for f in range(len(frames)):
            for i, lo, hi in lim: B.u16(int(round((frames[f, i] - lo) / (hi - lo) * 65535.0)) if hi > lo else 0)
        B.align(4)
    else:
        for i in range(3):
            if sta[i]: B.f32(float(frames[0, i]))
    return mask


def pack40(q):
    """a rotation in THREECOMP40, as Skyrim's own files keep theirs: the largest component left out (its index and sign kept),
    the other three in 12 bits each"""
    q = np.asarray(q, float) / np.linalg.norm(q)
    k = int(np.argmax(np.abs(q)))
    rest = [q[i] for i in range(4) if i != k]
    mask = (1 << 12) - 1
    vals = [min(mask, max(0, int(round(c / 0.000345436)) + (mask >> 1))) for c in rest]
    v = vals[0] | (vals[1] << 12) | (vals[2] << 24) | (k << 36) | ((1 if q[k] < 0 else 0) << 38)
    return v.to_bytes(5, 'little')


ROTQ = 1   # (rotations as Skyrim's own: THREECOMP40; 5 would be plain floats)


def _rot_track(B, q):
    """a rotation over a block's frames, the hemisphere kept continuous"""
    q = np.array(q, float)
    for f in range(1, len(q)):
        if np.dot(q[f], q[f - 1]) < 0: q[f] = -q[f]
    if np.max(np.abs(q - q[0])) <= 1e-6:
        if np.max(np.abs(q[0] - np.array([0, 0, 0, 1.0]))) <= 1e-6: return 0
        B.align(4 if ROTQ == 5 else 1); B.raw(struct.pack('<4f', *q[0]) if ROTQ == 5 else pack40(q[0])); B.align(4)
        return 0x0F
    n = len(q) - 1
    B.u16(n); B.u8(1)
    B.raw(bytes([0] + list(range(len(q))) + [len(q) - 1]))
    B.align(4 if ROTQ == 5 else 1)
    for f in range(len(q)): B.raw(struct.pack('<4f', *q[f]) if ROTQ == 5 else pack40(q[f]))
    B.align(4)
    return 0xF0


def spline_blocks(tracks, nframes):
    """every block's bytes: the masks, then each track's position, rotation and scale"""
    blocks = []
    start = 0
    while True:
        end = min(nframes, start + MAXF)
        B = Buf()
        B.raw(bytes(4 * len(tracks)))   # (the masks, filled in after)
        masks = []
        for pos, rot, scl in tracks:
            pm = _vec_track(B, pos[start:end], 0.0, 1e-5)
            rm = _rot_track(B, rot[start:end])
            sm = _vec_track(B, scl[start:end], 1.0, 1e-5)
            qb = 1 | (ROTQ << 2) | (1 << 6)   # (positions 16-bit, rotations as ROTQ, scales 16-bit)
            masks.append(bytes([qb, pm, rm, sm]))
        B.b[0:4 * len(tracks)] = b''.join(masks)
        B.align(16)
        blocks.append(bytes(B.b))
        if end >= nframes: break
        start = end - 1   # (blocks share their edge frame)
    return blocks


# ---------------------------------------------------------------------------------------------------- the packfile
def write_hkx(path, tracks, duration, annotations=(), skeleton_name='NPC Root [Root]'):
    F = len(tracks[0][1])
    ntt = len(tracks)
    blocks = spline_blocks(tracks, F)
    data = b''.join(blocks)
    boffs, o = [], 0
    for b in blocks: boffs.append(o); o += len(b)

    D = Buf()
    local, glob, virt = [], [], []
    def here(): return len(D.b)
    def ptr_local(at, to): local.append((at, to))
    # hkRootLevelContainer
    root = here(); virt.append((root, 'hkRootLevelContainer'))
    D.raw(bytes(8)); D.i32(1); D.u32(0x80000001)          # (namedVariants: its items next; size 1; capacity 1, not ours to free)
    D.align(16)
    nv = here(); ptr_local(root, nv)
    D.raw(bytes(24)); D.align(16)
    s1 = here(); D.raw(b'Merged Animation Container\0'); D.align(16)
    s2 = here(); D.raw(b'hkaAnimationContainer\0'); D.align(16)
    ptr_local(nv, s1); ptr_local(nv + 8, s2)
    # hkaAnimationContainer
    cont = here(); virt.append((cont, 'hkaAnimationContainer')); glob.append((nv + 16, cont))
    D.raw(bytes(8)); D.u16(0); D.u16(0); D.u32(0)            # (hkReferencedObject: vtable, memSizeAndFlags 0, refcount 0)
    arr = {}
    for name in ('skeletons', 'animations', 'bindings', 'attachments', 'skins'):
        arr[name] = here()
        n = 1 if name in ('animations', 'bindings') else 0
        D.raw(bytes(8)); D.i32(n); D.u32(0x80000000 | n)
    D.align(16)
    a_items = here(); ptr_local(arr['animations'], a_items); D.raw(bytes(8)); D.align(16)
    b_items = here(); ptr_local(arr['bindings'], b_items); D.raw(bytes(8)); D.align(16)
    # hkaSplineCompressedAnimation
    an = here(); virt.append((an, 'hkaSplineCompressedAnimation')); glob.append((a_items, an))
    nblocks = len(blocks)
    D.raw(bytes(8)); D.u16(0); D.u16(0); D.u32(0)
    D.i32(5); D.f32(duration); D.i32(ntt); D.i32(0)          # (type: spline compressed; tracks; no float tracks)
    D.raw(bytes(8))                                           # (extractedMotion: none)
    at_annot = here(); D.raw(bytes(8)); D.i32(ntt); D.u32(0x80000000 | ntt)
    D.i32(F); D.i32(nblocks); D.i32(MAXF); D.i32(4 * ntt)
    fd = duration / max(1, F - 1)
    D.f32((MAXF - 1) * fd); D.f32(1.0 / ((MAXF - 1) * fd)); D.f32(fd); D.raw(bytes(4))
    at_arr = {}
    for name, n in (('blockOffsets', nblocks), ('floatBlockOffsets', nblocks), ('transformOffsets', 0), ('floatOffsets', 0), ('data', len(data))):
        at_arr[name] = here(); D.raw(bytes(8)); D.i32(n); D.u32(0x80000000 | n)
    D.i32(0); D.raw(bytes(4))                                 # (endian; padding to 176)
    D.align(16)
    # the annotation tracks: one per track, the events on the first
    tr = here(); ptr_local(at_annot, tr)
    D.raw(bytes(24 * ntt)); D.align(16)
    ann = sorted(annotations)
    if ann:
        al = here(); ptr_local(tr + 8, al)
        struct.pack_into('<iI', D.b, tr + 16, len(ann), 0x80000000 | len(ann))
        D.raw(bytes(16 * len(ann))); D.align(16)
        for k, (t, text) in enumerate(ann):
            struct.pack_into('<f', D.b, al + 16 * k, float(t))
            s = here(); D.raw(text.encode('latin-1') + b'\0'); D.align(16)
            ptr_local(al + 16 * k + 8, s)
    for k in range(ntt):   # (each track's name: empty, as Skyrim's own)
        s = here(); D.raw(b'\0'); D.align(16)
        ptr_local(tr + 24 * k, s)
    bo = here(); ptr_local(at_arr['blockOffsets'], bo)
    for v in boffs: D.u32(v)
    D.align(16)
    fbo = here(); ptr_local(at_arr['floatBlockOffsets'], fbo)
    for b, v in zip(blocks, boffs): D.u32(v + len(b))
    D.align(16)
    dat = here(); ptr_local(at_arr['data'], dat); D.raw(data); D.align(16)
    # hkaAnimationBinding
    bd = here(); virt.append((bd, 'hkaAnimationBinding')); glob.append((b_items, bd))
    D.raw(bytes(8)); D.u16(0); D.u16(0); D.u32(0)
    at_name = here(); D.raw(bytes(8))
    glob.append((here(), an)); D.raw(bytes(8))
    D.raw(bytes(8)); D.i32(0); D.u32(0x80000000)             # (transformTrackToBoneIndices: none - track i is bone i)
    D.raw(bytes(8)); D.i32(0); D.u32(0x80000000)
    D.u8(0); D.raw(bytes(7))                                  # (blendHint: normal)
    D.align(16)
    sn = here(); D.raw(skeleton_name.encode() + b'\0'); D.align(16)
    ptr_local(at_name, sn)
    body = bytes(D.b)

    # the fixup tables, each padded with 0xFF to 16
    def table(rows, fmt):
        t = bytearray(b''.join(struct.pack(fmt, *r) for r in rows))
        while len(t) % 16: t += b'\xff'
        return bytes(t)
    loc = table(sorted(local), '<2I')
    glo = table(sorted((s, 2, d) for s, d in glob), '<3I')
    # __classnames__ (signature, 0x09, name) - Skyrim's own order
    CN = bytearray(); cno = {}
    for n in ('hkClass', 'hkClassMember', 'hkClassEnum', 'hkClassEnumItem', 'hkRootLevelContainer', 'hkaAnimationContainer', 'hkaSplineCompressedAnimation', 'hkaAnimationBinding'):
        CN += struct.pack('<IB', SIG[n], 9); cno[n] = len(CN); CN += n.encode() + b'\0'
    while len(CN) % 16: CN += b'\xff'
    vir = table(sorted((s, 0, cno[c]) for s, c in virt), '<3I')

    hdr = bytearray()
    hdr += struct.pack('<4I', 0x57E0E057, 0x10C0C010, 0, 8) + bytes([8, 1, 0, 1])
    hdr += struct.pack('<5i', 3, 2, 0, 0, cno['hkRootLevelContainer'] if False else cno['hkRootLevelContainer'])
    hdr += b'hk_2010.2.0-r1\0\xff' + struct.pack('<i', 0) + struct.pack('<i', -1)
    assert len(hdr) == 64
    secs = []
    start = 64 + 48 * 3
    # section 0: class names
    secs.append(('__classnames__', start, len(CN), len(CN), len(CN), len(CN), len(CN), len(CN)))
    start += len(CN)
    secs.append(('__types__', start, 0, 0, 0, 0, 0, 0))
    lo = len(body); go = lo + len(loc); vo = go + len(glo); eo = vo + len(vir)
    secs.append(('__data__', start, lo, go, vo, eo, eo, eo))
    out = bytearray(hdr)
    for tag, st, l, g, v, e, i, en in secs:
        out += tag.encode().ljust(19, b'\0') + b'\xff' + struct.pack('<7I', st, l, g, v, e, i, en) + b'\xff' * 0 + bytes(0)
        out += b'\xff' * (48 - 20 - 28) if 48 - 48 else b''
    out += CN + body + loc + glo + vir
    pathlib.Path(path).parent.mkdir(parents=True, exist_ok=True)
    pathlib.Path(path).write_bytes(bytes(out))
    return len(out)


def roundtrip(path):
    from spline import decode
    pf = Packfile(pathlib.Path(path).read_bytes())
    o = pf.obj_of('hkaSplineCompressedAnimation')[0]
    a = decode(pf, o)
    tracks = [(t[0], t[1], t[2]) for t in a['tracks']]
    out = '/tmp/claude-0/rt_' + pathlib.Path(path).name
    n = write_hkx(out, tracks, a['duration'], [(0.1, 'TestEvent')])
    pf2 = Packfile(pathlib.Path(out).read_bytes())
    b = decode(pf2, pf2.obj_of('hkaSplineCompressedAnimation')[0])
    dp = max(float(np.max(np.abs(x[0] - y[0]))) for x, y in zip(a['tracks'], b['tracks']))
    dq = max(float(np.max(np.minimum(np.abs(x[1] - y[1]).max(1), np.abs(x[1] + y[1]).max(1)))) for x, y in zip(a['tracks'], b['tracks']))
    ds = max(float(np.max(np.abs(x[2] - y[2]))) for x, y in zip(a['tracks'], b['tracks']))
    an = pf2.array(pf2.obj_of('hkaSplineCompressedAnimation')[0] + 40)
    first = pf2.array(an[0] + 8)
    ev = (pf2.f32(first[0]), pf2.cstr(first[0] + 8)) if first[1] else None
    print(f'{pathlib.Path(path).name:28} {n:7} bytes  positions within {dp:.4f}  rotations within {dq:.6f}  scales within {ds:.4f}  event {ev}  binding -> {pf2.ptr(pf2.obj_of("hkaAnimationBinding")[0] + 24) == pf2.obj_of("hkaSplineCompressedAnimation")[0]}')


if __name__ == '__main__':
    if sys.argv[1] == 'roundtrip':
        for p in sys.argv[2:]: roundtrip(p)
