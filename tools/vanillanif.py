"""(Dec 8, Noah's pick: "Build from Skyrim parts") reads the shapes out of one of Skyrim SE's own models (BSTriShape, v20.2.0.7/100):
each shape's name, vertices (in the model's space), normals, UVs, triangles and its textures. The player's own game files, read
on his PC and never committed.

    from vanillanif import shapes;  for s in shapes(path): s['name'], s['V'], s['N'], s['UV'], s['F'], s['tex']
    python3 tools/vanillanif.py <model.nif>     (lists them)
"""
import struct, sys
import numpy as np


def _parse(path):
    d = open(path, 'rb').read()
    i = d.index(b'\n') + 1
    ver, endian, uver, nblocks = struct.unpack_from('<IBII', d, i); i += 13
    bsver = struct.unpack_from('<I', d, i)[0]; i += 4
    for _ in range(3 if bsver >= 130 else 3):     # author, process script, export script (byte-sized strings)
        n = d[i]; i += 1 + n
    ntypes = struct.unpack_from('<H', d, i)[0]; i += 2
    types = []
    for _ in range(ntypes):
        n = struct.unpack_from('<I', d, i)[0]; i += 4; types.append(d[i:i + n].decode()); i += n
    tidx = struct.unpack_from(f'<{nblocks}H', d, i); i += 2 * nblocks
    sizes = struct.unpack_from(f'<{nblocks}I', d, i); i += 4 * nblocks
    nstr, _mx = struct.unpack_from('<II', d, i); i += 8
    strs = []
    for _ in range(nstr):
        n = struct.unpack_from('<I', d, i)[0]; i += 4; strs.append(d[i:i + n].decode('latin1')); i += n
    ngroups = struct.unpack_from('<I', d, i)[0]; i += 4 + 4 * ngroups
    blocks = []
    for b in range(nblocks):
        blocks.append((types[tidx[b]], i, sizes[b])); i += sizes[b]
    return d, blocks, strs


def _av(d, o, strs):
    """NiAVObject's head: name, transform; returns (name, T 3, R 3x3, scale, offset after the collision ref)"""
    name = struct.unpack_from('<i', d, o)[0]; o += 4
    nx = struct.unpack_from('<I', d, o)[0]; o += 4 + 4 * nx
    o += 4                                   # controller
    o += 4                                   # flags
    T = np.array(struct.unpack_from('<3f', d, o)); o += 12
    R = np.array(struct.unpack_from('<9f', d, o)).reshape(3, 3); o += 36
    sc = struct.unpack_from('<f', d, o)[0]; o += 4
    o += 4                                   # collision
    return (strs[name] if 0 <= name < len(strs) else ''), T, R, sc, o


def shapes(path):
    d, blocks, strs = _parse(path)
    # the nodes' children, to carry each shape's parents' transforms
    parent = {}
    xf = {}
    for b, (t, o, sz) in enumerate(blocks):
        if t in ('NiNode', 'BSFadeNode', 'BSLeafAnimNode', 'BSTreeNode', 'BSTriShape'):
            name, T, R, sc, o2 = _av(d, o, strs); xf[b] = (T, R, sc, name)
            if t != 'BSTriShape':
                n = struct.unpack_from('<I', d, o2)[0]
                for c in struct.unpack_from(f'<{n}i', d, o2 + 4): parent[c] = b
    out = []
    for b, (t, o, sz) in enumerate(blocks):
        if t != 'BSTriShape': continue
        name, T, R, sc, o2 = _av(d, o, strs)
        o2 += 16                              # bounding sphere
        skin, shader, alpha = struct.unpack_from('<3i', d, o2); o2 += 12
        desc = struct.unpack_from('<Q', d, o2)[0]; o2 += 8
        ntri, nvert, dsize = struct.unpack_from('<HHI', d, o2); o2 += 8
        vsz = (desc & 0xF) * 4; flags = desc >> 44
        full = True   # (Skyrim SE: positions are always whole floats; the half-float form is Fallout 4's)
        V = np.zeros((nvert, 3)); N = np.zeros((nvert, 3)); UV = np.zeros((nvert, 2)); C = np.ones((nvert, 4))
        raw = np.frombuffer(d, np.uint8, nvert * vsz, o2).reshape(nvert, vsz)
        p = 0
        if flags & 0x1:
            if full: V = raw[:, p:p + 12].copy().view('<f4').astype(float); p += 16
            else: V = raw[:, p:p + 6].copy().view('<f2').astype(float); p += 8
        if flags & 0x2: UV = raw[:, p:p + 4].copy().view('<f2').astype(float); p += 4
        if flags & 0x8: N = raw[:, p:p + 3].astype(float) / 127.5 - 1; p += 4
        if flags & 0x10: p += 4
        if flags & 0x20: C = raw[:, p:p + 4].astype(float) / 255; p += 4
        o3 = o2 + nvert * vsz
        F = np.frombuffer(d, '<u2', ntri * 3, o3).reshape(ntri, 3).astype(int)
        # the shape's own transform, then its parents'
        k = b
        while k in xf:
            T2, R2, s2, _ = xf[k]
            V = (V * s2) @ R2.T + T2; N = N @ R2.T
            k = parent.get(k, -1)
        tex = []
        if shader >= 0 and blocks[shader][0] == 'BSLightingShaderProperty':
            so = blocks[shader][1] + 4          # (the shader type first)
            so += 4; nx = struct.unpack_from('<I', d, so)[0]; so += 4 + 4 * nx + 4
            so += 8 + 16
            ts = struct.unpack_from('<i', d, so)[0]
            if ts >= 0 and blocks[ts][0] == 'BSShaderTextureSet':
                to = blocks[ts][1]; n = struct.unpack_from('<I', d, to)[0]; to += 4
                for _ in range(n):
                    ln = struct.unpack_from('<I', d, to)[0]; to += 4; tex.append(d[to:to + ln].decode('latin1')); to += ln
        out.append(dict(name=name, V=V, N=N, UV=UV, F=F, C=C, tex=tex, alpha=alpha >= 0))
    return out


if __name__ == '__main__':
    for s in shapes(sys.argv[1]):
        print(f"{s['name']:28s} {len(s['V']):6d} v {len(s['F']):6d} t  x {s['V'][:,0].min():7.1f}..{s['V'][:,0].max():6.1f}  y {s['V'][:,1].min():7.1f}..{s['V'][:,1].max():6.1f}  z {s['V'][:,2].min():7.1f}..{s['V'][:,2].max():6.1f}  {s['tex'][:2]}")
