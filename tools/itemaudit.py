"""(Noah, Dec 22, 19:23: "Make sure all the items and spells in my mod have their own unique 3D model to preview in the Skyrim inventory as well as its inventory card showing its stats and
have the items description") every item and spell the plugin holds: its model, whether that file is there and whether another item shares it, and the words on its card.

    python3 tools/itemaudit.py [json]"""
import struct, zlib, sys, json, collections, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
def records(b, i=0, end=None):
    end = len(b) if end is None else end
    while i < end:
        t = b[i:i + 4].decode('latin1'); sz = struct.unpack_from('<I', b, i + 4)[0]
        if t == 'GRUP': yield from records(b, i + 24, i + sz); i += sz; continue
        fl, fid = struct.unpack_from('<II', b, i + 8); d = b[i + 24:i + 24 + sz]
        if fl & 0x40000: d = zlib.decompress(d[4:])
        subs, j, big = [], 0, 0
        while j < len(d):
            n = d[j:j + 4].decode('latin1'); l = struct.unpack_from('<H', d, j + 4)[0]
            if n == 'XXXX': big = struct.unpack_from('<I', d, j + 6)[0]; j += 10; continue
            l = big or l; big = 0; subs.append((n, d[j + 6:j + 6 + l])); j += 6 + l
        yield t, fid, fl, subs; i += 24 + sz
s_ = lambda x: x.rstrip(b'\0').decode('utf8', 'replace') if x else ''
def load():
    R = {}
    for t, f, fl, s in records((ROOT / 'data/CurseOfAlduin.esp').read_bytes()): R[f] = (t, fl, s)
    return R
def rows():
    R = load(); o = []
    for f, (t, fl, s) in R.items():
        if t not in ('WEAP', 'ARMO', 'SPEL', 'ALCH', 'BOOK', 'MISC', 'INGR', 'SCRL', 'AMMO', 'LIGH', 'KEYM', 'SLGM'): continue
        g = lambda n: next((x for k, x in s if k == n), None); name = s_(g('FULL'))
        if not name: continue
        m = g('MODL') if t != 'ARMO' else g('MOD2'); model = s_(m)
        if t == 'SPEL':
            q = g('MDOB'); r = struct.unpack('<I', q)[0] if q and len(q) == 4 else 0; model = s_(next((x for k, x in R[r][2] if k == 'MODL'), b'')) if r in R else f'(form {r:08X})'
        ed = s_(g('EDID')); desc = s_(g('DESC')) or s_(g('CNAM'))
        if t in ('SPEL', 'ALCH', 'SCRL', 'INGR'):
            for k, x in s:
                if k == 'EFID':
                    r = struct.unpack('<I', x)[0]
                    if r in R: desc += ' | ' + s_(next((y for a, y in R[r][2] if a == 'DNAM'), b''))
        if t == 'SPEL': ty = struct.unpack_from('<I', g('SPIT'), 8)[0]; t = {0: 'SPEL', 2: 'POWER', 3: 'LESSER', 4: 'ABILITY'}.get(ty, f'SPEL{ty}')
        there = '' if not model or model.startswith('(') else ('ours' if (ROOT / 'assets/fx/Meshes' / model.replace('\\', '/')).exists() else 'vanilla?')
        o.append(dict(form=f & 0xFFFFFF, type=t, id=ed, name=name, model=model, file=there, desc=desc.strip(' |'), unplayable=bool(fl & 4)))
    c = collections.Counter(x['model'].lower() for x in o if x['model'])
    for x in o: x['shared'] = c.get(x['model'].lower(), 0)
    return o
if __name__ == '__main__':
    o = rows()
    if 'json' in sys.argv: print(json.dumps(o, indent=1)); sys.exit()
    for x in sorted(o, key=lambda x: (x['type'], x['id'])): print(f"{x['type']:7} {x['form']:06X} {x['id'][:38]:38} {x['name'][:34]:34} x{x['shared']:<2} {x['file']:8} {x['model'][-52:]:52} {len(x['desc']):3} {x['desc'][:70]}")
