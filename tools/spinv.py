# spinv.py <Data dir>: what each of the mod spells is made of (effects, projectile, explosion, art, shaders, models)
import struct, sys, zlib, os, json
DATA = sys.argv[1]
SPELLS = json.loads(sys.argv[2])   # [[plugin, localid, name], ...]
want_types = {b'SPEL', b'MGEF', b'PROJ', b'EXPL', b'ARTO', b'EFSH', b'NPC_', b'LIGH', b'IPDS', b'SNDR', b'HAZD'}
recs = {}   # (plugin, formid as in that file) -> (type, body)
masters = {}
def subrecs(b):
    i = 0
    while i + 6 <= len(b):
        t = b[i:i+4]; n = struct.unpack_from('<H', b, i+4)[0]
        if t == b'XXXX':
            n2 = struct.unpack_from('<I', b, i+6)[0]; i += 10
            t = b[i:i+4]; yield t, b[i+6:i+6+n2]; i += 6 + n2; continue
        yield t, b[i+6:i+6+n]; i += 6 + n
def load(name):
    if name in masters: return
    d = open(os.path.join(DATA, name), 'rb').read()
    hdr = struct.unpack_from('<I', d, 4)[0]
    ms = [sb.rstrip(b'\0').decode('latin1') for t, sb in subrecs(d[24:24+hdr]) if t == b'MAST']
    masters[name] = ms
    def walk(off, end):
        while off < end:
            t = d[off:off+4]; size = struct.unpack_from('<I', d, off+4)[0]
            if t == b'GRUP':
                gt = d[off+12:off+16]
                if struct.unpack_from('<I', d, off+16)[0] == 0 and gt not in want_types: off += size; continue
                walk(off+24, off+size); off += size; continue
            flags, fid = struct.unpack_from('<II', d, off+8)
            if t in want_types:
                body = d[off+24:off+24+size]
                if flags & 0x40000:
                    try: body = zlib.decompress(body[4:])
                    except Exception: body = b''
                recs[(name, fid)] = (t, body)
            off += 24 + size
    walk(24 + hdr, len(d))
def owner(plugin, fid):
    mi = fid >> 24; ms = masters[plugin]
    return (ms[mi] if mi < len(ms) else plugin, (fid & 0xFFFFFF) | (min(mi, len(ms)) << 24))
def find(plugin, fid):
    if not fid: return None
    p, _ = owner(plugin, fid)
    if p not in masters:
        try: load(p)
        except FileNotFoundError: return None
    local = (fid & 0xFFFFFF) | (len(masters[p]) << 24)
    # the record in its own file; a later override in the referencing plugin wins
    return (plugin, recs.get((plugin, fid))) if recs.get((plugin, fid)) else (p, recs.get((p, local)))
def fields(body):
    out = {}
    for t, sb in subrecs(body): out.setdefault(t.decode('latin1'), []).append(sb)
    return out
def s(b): return b.rstrip(b'\0').decode('latin1') if b else ''
def desc(plugin, fid, depth=0):
    r = find(plugin, fid)
    if not r or not r[1]: return f'{fid:08X}?'
    p, (t, body) = r; f = fields(body); ed = s(f.get('EDID', [b''])[0]); mod = s(f.get('MODL', [b''])[0])
    return f'{t.decode()} {ed}' + (f' [{mod}]' if mod else '')
for plugin, lid, nm in SPELLS:
    load(plugin)
    fid = lid | (len(masters[plugin]) << 24)
    r = recs.get((plugin, fid))
    print(f'=== {nm} ({plugin} {lid:06X})')
    if not r: print('  (not found)'); continue
    f = fields(r[1])
    spit = f.get('SPIT', [b''])[0]
    if len(spit) >= 36:
        cost, fl, typ, ct, cast_type, delivery, dur, rng, perk = struct.unpack_from('<IIIfIIffI', spit)
        print(f'  cost {cost} casting {cast_type} delivery {delivery} charge {ct:.2f} range {rng:.0f}')
    efid = f.get('EFID', []); efit = f.get('EFIT', [])
    for e, it in zip(efid, efit):
        eid = struct.unpack('<I', e)[0]; mag, area, dur = struct.unpack_from('<fII', it)
        rr = find(plugin, eid)
        if not rr or not rr[1]: print(f'  effect {eid:08X}?'); continue
        mp, (_, mb) = rr; mf = fields(mb); md = mf.get('DATA', [b''])[0]
        print(f'  effect {s(mf.get("EDID",[b""])[0])} ({mp}) mag {mag:.0f} area {area} dur {dur}')
        if len(md) >= 132:
            def g(o): return struct.unpack_from('<I', md, o)[0]
            arch = g(64)
            print(f'    archetype {arch} av {g(68)} light {desc(mp,g(24))}')
            for lab, o in (('projectile',72),('explosion',76),('castingArt',92),('hitArt',96),('impact',100),('dualArt',108),('enchArt',116),('hitShader',32),('enchShader',36)):
                v = g(o)
                if v: print(f'    {lab}: {desc(mp, v)}')
            if arch in (17, 18):   # summon / bound weapon: the associated item
                print(f'    summons: {desc(mp, g(8))}')
            # the projectile's own explosion
            pv = g(72)
            if pv:
                pr = find(mp, pv)
                if pr and pr[1]:
                    pd = fields(pr[1][1]).get('DATA', [b''])[0]
                    if len(pd) >= 52:
                        ex = struct.unpack_from('<I', pd, 0x2C)[0]
                        if ex: print(f'    projectile explosion: {desc(pr[0], ex)}')
