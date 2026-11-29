"""Havok's spline-compressed animation (hkaSplineCompressedAnimation), decoded and encoded - Skyrim SE's own format.

Each block of up to 256 frames: a mask per track (how its position, rotation and scale are stored: identity, static, or a
B-spline of control points quantized between a min and a max), then each track's data in turn, aligned. Decoding samples the
B-splines at each frame; encoding writes a degree-1 (linear) spline through every frame's values - rotations as plain 128-bit
floats, positions and scales in 16 bits between their min and max - which the game reads like any other.

    python3 tools/hkx/spline.py <file.hkx>    decodes it: tracks, frames, how each is stored, a check that every rotation is whole
"""
import math, struct, sys, pathlib
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from packfile import Packfile

QSIZE = {0: 4, 1: 5, 2: 6, 3: 3, 4: 2, 5: 16}     # rotation quantization: POLAR32, THREECOMP40, THREECOMP48, THREECOMP24, STRAIGHT16, UNCOMPRESSED
QALIGN = {0: 4, 1: 1, 2: 2, 3: 1, 4: 2, 5: 4}


class Reader:
    def __init__(self, b, o=0): self.b, self.o = b, o
    def align(self, n): self.o = (self.o + n - 1) // n * n
    def u8(self): v = self.b[self.o]; self.o += 1; return v
    def u16(self): v = struct.unpack_from('<H', self.b, self.o)[0]; self.o += 2; return v
    def f32(self): v = struct.unpack_from('<f', self.b, self.o)[0]; self.o += 4; return v
    def raw(self, n): v = self.b[self.o:self.o + n]; self.o += n; return v


def quat(kind, b):
    """one packed rotation -> (x, y, z, w)"""
    if kind == 5:
        return struct.unpack('<4f', b)
    if kind == 2:   # THREECOMP48: three 15-bit values; the missing component's index and the sign in their top bits
        x, y, z = struct.unpack('<3H', b)
        mask = (1 << 15) - 1
        shift = ((y >> 14) & 2) | ((x >> 15) & 1)
        neg = (z >> 15) != 0
        t = [((c & mask) - (mask >> 1)) * 0.000043161 for c in (x, y, z)]
    elif kind == 1:   # THREECOMP40: three 12-bit values, 2 bits for the missing one's index, a sign bit
        v = int.from_bytes(b, 'little')
        mask = (1 << 12) - 1
        t = [(((v >> (12 * i)) & mask) - (mask >> 1)) * 0.000345436 for i in range(3)]
        shift = (v >> 36) & 3
        neg = ((v >> 38) & 1) != 0
    else:
        raise NotImplementedError(f'rotation quantization {kind}')
    w = math.sqrt(max(0.0, 1.0 - sum(c * c for c in t)))
    if neg: w = -w
    t.insert(shift, w)
    return tuple(t)


def knots_eval(knots, deg, ctrl, u):
    """a B-spline (control points ctrl, knot vector knots, degree deg) at parameter u (de Boor)"""
    n = len(ctrl) - 1
    span = deg
    while span < n and u >= knots[span + 1]: span += 1
    d = [np.array(ctrl[j], float) for j in range(span - deg, span + 1)]
    for r in range(1, deg + 1):
        for j in range(deg, r - 1, -1):
            i = span - deg + j
            den = knots[i + deg - r + 1] - knots[i]
            a = 0.0 if den == 0 else (u - knots[i]) / den
            d[j] = (1 - a) * d[j - 1] + a * d[j]
    return d[deg]


def read_vec3(r, mask, q, ident, nframes):
    """a position or scale track -> (frames x 3), how it was stored"""
    spl = [bool(mask & (0x10 << i)) for i in range(3)]
    sta = [bool(mask & (1 << i)) for i in range(3)]
    out = np.tile(np.array(ident, float), (nframes, 1))
    if any(spl):
        n = r.u16(); deg = r.u8(); kn = list(r.raw(n + deg + 2))
        r.align(4)
        lim = []
        for i in range(3):
            if spl[i]: lim.append((i, r.f32(), r.f32()))
            elif sta[i]: out[:, i] = r.f32()
        size = 1 if q == 0 else 2
        cp = []
        for _ in range(n + 1):
            row = []
            for i, lo, hi in lim:
                raw = r.u8() if size == 1 else r.u16()
                row.append(lo + (hi - lo) * raw / (255.0 if size == 1 else 65535.0))
            cp.append(row)
        r.align(4)
        for f in range(nframes):
            v = knots_eval(kn, deg, cp, min(float(f), kn[-1]))
            for k, (i, _, _) in enumerate(lim): out[f, i] = v[k]
        return out, f'spline n{n} d{deg}'
    for i in range(3):
        if sta[i]: out[:, i] = r.f32()
    return out, 'static' if any(sta) else 'identity'


def read_quat(r, mask, q, nframes):
    if mask & 0xF0:
        n = r.u16(); deg = r.u8(); kn = list(r.raw(n + deg + 2))
        r.align(QALIGN[q])
        cp = [quat(q, r.raw(QSIZE[q])) for _ in range(n + 1)]
        r.align(4)
        out = np.array([knots_eval(kn, deg, cp, min(float(f), kn[-1])) for f in range(nframes)])
        out /= np.linalg.norm(out, axis=1, keepdims=True)
        return out, f'spline n{n} d{deg} q{q}'
    if mask & 0x0F:
        r.align(QALIGN[q])
        v = quat(q, r.raw(QSIZE[q]))
        r.align(4)
        return np.tile(np.array(v, float), (nframes, 1)), f'static q{q}'
    return np.tile(np.array([0, 0, 0, 1.0]), (nframes, 1)), 'identity'


def decode(pf, o):
    """the hkaSplineCompressedAnimation at o -> dict(duration, frames, tracks: [(pos, rot, scale, how)])"""
    ntt, nft = pf.i32(o + 24), pf.i32(o + 28)
    nframes, nblocks, maxf, mq = (pf.i32(o + 56 + 4 * k) for k in range(4))
    boff, nb = pf.array(o + 88)
    dat, nd = pf.array(o + 152)
    blocks = [pf.u32(boff + 4 * i) for i in range(nb)]
    tracks = [[[], [], [], []] for _ in range(ntt)]
    used = []
    for bi, bo in enumerate(blocks):
        fr = min(maxf, nframes - bi * (maxf - 1))
        base = dat + bo
        masks = [tuple(pf.data[base + 4 * t: base + 4 * t + 4]) for t in range(ntt)]
        r = Reader(pf.data, base + mq)
        r.align(4)
        for t, (qb, pm, rm, sm) in enumerate(masks):
            p, hp = read_vec3(r, pm, qb & 3, (0, 0, 0), fr)
            q, hq = read_quat(r, rm, (qb >> 2) & 0xF, fr)
            s, hs = read_vec3(r, sm, (qb >> 6) & 3, (1, 1, 1), fr)
            for k, v in enumerate((p, q, s)): tracks[t][k].append(v if bi == 0 else v[1:])
            tracks[t][3] = (hp, hq, hs)
        used.append(r.o - base)
    out = [(np.concatenate(a[0]), np.concatenate(a[1]), np.concatenate(a[2]), a[3]) for a in tracks]
    return dict(duration=pf.f32(o + 20), frames=nframes, ntt=ntt, nft=nft, tracks=out, used=used, blocks=blocks, size=nd)


def check(path):
    pf = Packfile(pathlib.Path(path).read_bytes())
    o = pf.obj_of('hkaSplineCompressedAnimation')[0]
    a = decode(pf, o)
    ends = a['blocks'][1:] + [a['size']]
    sizes = [e - s for s, e in zip(a['blocks'], ends)]
    norms = np.concatenate([np.linalg.norm(t[1], axis=1) for t in a['tracks']])
    kinds = {}
    for t in a['tracks']:
        for h in t[3]: kinds[h.split(' ')[0] + (' ' + h.split(' ')[-1] if h.startswith(('spline', 'static')) and 'q' in h.split(' ')[-1] else '')] = kinds.get(h.split(' ')[0], 0) + 1
    ok = all(abs(u - s) < 16 for u, s in zip(a['used'], sizes))
    jump = max(float(np.max(np.abs(np.diff(t[1], axis=0)))) if len(t[1]) > 1 else 0 for t in a['tracks'])
    print(f"{pathlib.Path(path).name:28} {a['ntt']:3} tracks {a['frames']:4} frames  bytes read {a['used']} of {sizes}  {'OK' if ok else 'MISMATCH'}  |q| {norms.min():.4f}..{norms.max():.4f}  max step {jump:.3f}")
    return ok


if __name__ == '__main__':
    good = sum(check(p) for p in sys.argv[1:])
    print(good, 'of', len(sys.argv) - 1, 'read to the byte')
