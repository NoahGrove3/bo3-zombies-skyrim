"""Skyrim's skeleton (skeleton.hkx: hkaSkeleton) -> its bones in the animations' track order, their parents and rest pose.
    python3 tools/hkx/skeleton.py <skeleton.hkx> <out.json>"""
import json, struct, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from packfile import Packfile


def read(path):
    pf = Packfile(pathlib.Path(path).read_bytes())
    out = []
    for o in pf.obj_of('hkaSkeleton'):
        name = pf.cstr(o + 16)
        pa, pn = pf.array(o + 24)
        ba, bn = pf.array(o + 40)
        ra, rn = pf.array(o + 56)
        parents = [pf.i16(pa + 2 * i) for i in range(pn)]
        bones = [pf.cstr(ba + 16 * i) for i in range(bn)]
        rest = [struct.unpack_from('<12f', pf.data, ra + 48 * i) for i in range(rn)]   # (translation xyz w, rotation xyzw, scale xyz w)
        out.append(dict(name=name, bones=bones, parents=parents, rest=[dict(t=r[0:3], q=r[4:8], s=r[8:11]) for r in rest]))
    return out


if __name__ == '__main__':
    sk = read(sys.argv[1])
    for s in sk: print(s['name'], len(s['bones']), s['bones'][:6])
    pathlib.Path(sys.argv[2]).write_text(json.dumps(sk[0], indent=1))
