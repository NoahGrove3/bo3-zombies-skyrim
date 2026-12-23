"""bonecheck.py [folder] - every skinned shape of ours against Skyrim's limit of 80 bones a shape (past it the game writes off the end of its buffer and crashes - his game, Dec 22, 20:45)"""
import struct, sys, pathlib
def skins(p):
    b = p.read_bytes(); i = b.index(b'\n') + 1; i += 4 + 1 + 4; nb, = struct.unpack_from('<I', b, i); i += 8
    for k in range(3 if struct.unpack_from('<I', b, i - 4)[0] < 130 else 4): i += 1 + b[i]
    nt, = struct.unpack_from('<H', b, i); i += 2; T = []
    for _ in range(nt): n, = struct.unpack_from('<I', b, i); T.append(b[i + 4:i + 4 + n].decode()); i += 4 + n
    ix = struct.unpack_from(f'<{nb}H', b, i); i += 2 * nb; sz = struct.unpack_from(f'<{nb}I', b, i); i += 4 * nb; ns, _ = struct.unpack_from('<II', b, i); i += 8
    for _ in range(ns): i += 4 + struct.unpack_from('<I', b, i)[0]
    i += 4 + 4 * struct.unpack_from('<I', b, i)[0]
    for t, s in zip(ix, sz):
        if T[t & 0x7fff].endswith('SkinInstance'): yield struct.unpack_from('<I', b, i + 12)[0]
        i += s
bad = n = 0; top = 0
for p in sorted(pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else pathlib.Path(__file__).resolve().parent.parent / 'assets/fx/Meshes').rglob('*.nif')):
    k = max(skins(p), default=0); n += k > 0; top = max(top, k)
    if k > 80: bad += 1; print('TOO MANY', k, p)
print(n, 'skinned models, the most bones on one shape', top, '- over the limit:', bad); sys.exit(bad > 0)
