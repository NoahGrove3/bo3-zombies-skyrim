#!/usr/bin/env python3
"""(Noah, Dec 23, 19:14: "make sure all the items weapons spells and armor in my mod have descriptions in their inventory card and the 3D model above the
card should be the perfect size") every record of ours a player can hold or learn: its name, its description, its inventory model and that model's bounds."""
import struct, sys, zlib, pathlib, collections
R = pathlib.Path(__file__).resolve().parent.parent
b = (R / 'data/CurseOfAlduin.esp').read_bytes()
WANT = {'WEAP', 'ARMO', 'SPEL', 'ALCH', 'BOOK', 'SCRL', 'MISC', 'SHOU', 'AMMO', 'INGR', 'SLGM', 'KEYM', 'MGEF', 'STAT'}
rec = {}
def subs(d):
    i = 0; big = 0
    while i + 6 <= len(d):
        t = d[i:i+4].decode('latin1'); n = struct.unpack_from('<H', d, i+4)[0]; i += 6
        if t == 'XXXX': big = struct.unpack_from('<I', d, i)[0]; i += n; continue
        if big: n, big = big, 0
        yield t, d[i:i+n]; i += n
def walk(i, e):
    while i < e:
        t = b[i:i+4]; n = struct.unpack_from('<I', b, i+4)[0]
        if t == b'GRUP': walk(i+24, i+n); i += n
        else:
            fl, fid = struct.unpack_from('<II', b, i+8); d = b[i+24:i+24+n]
            if fl & 0x40000: d = zlib.decompress(d[4:])
            if t.decode() in WANT: rec[fid] = (t.decode(), collections.defaultdict(list), fl); [rec[fid][1][k].append(v) for k, v in subs(d)]
            i += 24 + n
walk(0, len(b))
z = lambda v: v.rstrip(b'\0').decode('cp1252', 'replace')
def get(f, k): return z(f[k][0]) if f.get(k) else ''
out = []
for fid, (t, f, fl) in sorted(rec.items(), key=lambda x: (x[1][0], x[0])):
    if t in ('MGEF', 'STAT'): continue
    name, desc, mod = get(f, 'FULL'), get(f, 'DESC') or get(f, 'CNAM' if t == 'BOOK' else 'DESC'), get(f, 'MODL') or get(f, 'MOD2')
    fx = []
    if t in ('SPEL', 'ALCH', 'SCRL'):
        for e in f.get('EFID', []):
            m = rec.get(struct.unpack('<I', e)[0]); fx.append(get(m[1], 'DNAM') if m else '(other)')
        mdob = [struct.unpack('<I', v)[0] for v in f.get('MDOB', [])]
        if mdob: m = rec.get(mdob[0]); mod = get(m[1], 'MODL') if m else f'{mdob[0]:08X}'
    out.append((t, fid, get(f, 'EDID'), name, desc or ' | '.join(q for q in fx if q), mod))
if __name__ == '__main__':
    named = [o for o in out if o[3]]
    print(collections.Counter(o[0] for o in named))
    for o in named:
        why = ' '.join(w for w, c in (('NO-TEXT', not o[4].strip()), ('NO-MODEL', not o[5])) if c)
        if why or '-a' in sys.argv: print(o[0], f'{o[1]:08X}', o[2], '|', o[3], '|', why, '|', o[5], '|', o[4][:150])
