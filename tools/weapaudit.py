"""every weapon record of ours: how it is held (its animation type), its hand, reach, speed, model and keywords. python3 tools/weapaudit.py"""
import struct, sys, pathlib
b = (pathlib.Path(__file__).resolve().parent.parent / 'data/CurseOfAlduin.esp').read_bytes(); T = ['hand', 'sword 1h', 'dagger 1h', 'war axe 1h', 'mace 1h', 'greatsword 2h', 'battleaxe/hammer 2h', 'bow', 'staff', 'crossbow']
def subs(d):
    i = 0
    while i < len(d): t = d[i:i + 4]; n = struct.unpack_from('<H', d, i + 4)[0]; yield t, d[i + 6:i + 6 + n]; i += 6 + n
def walk(a, e):
    while a < e:
        t = b[a:a + 4]; n = struct.unpack_from('<I', b, a + 4)[0]
        if t == b'GRUP': yield from walk(a + 24, a + n); a += n
        else:
            if t == b'WEAP': yield struct.unpack_from('<I', b, a + 12)[0] & 0xFFFFFF, b[a + 24:a + 24 + n]
            a += 24 + n
h = 24 + struct.unpack_from('<I', b, 4)[0]
for f, d in walk(h, len(b)):
    s = {}
    for t, v in subs(d): s.setdefault(t, v)
    dn = s.get(b'DNAM', b'\0' * 100); an = dn[0]; sp, rc = struct.unpack_from('<ff', dn, 4)
    z = lambda k: s.get(k, b'').split(b'\0')[0].decode('latin1'); eq = struct.unpack('<I', s[b'ETYP'])[0] if b'ETYP' in s else 0
    print('%06X %-34s %-26s %-20s speed %.2f reach %.2f eq %X %s' % (f, z(b'EDID')[:34], z(b'FULL')[:26], T[an] if an < 10 else an, sp, rc, eq, z(b'MODL')))
