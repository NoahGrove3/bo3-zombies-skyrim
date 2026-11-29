"""(Noah, Nov 29: "these previews needs to look exactly how they would in game from an actual player") the attack animations the
game plays for each weapon, read from his own install (MCO / OAR / DAR movesets - other authors' work, so built on this machine into
build/ and never committed) and written for the workshop's player as live/anim/<clip>.json: per bone its local turn (and move,
where it moves) at 30 frames a second, gzip + base64 like the bodies.
    python3 tools/hkx/anim_export.py <animsets.json> <out dir>"""
import base64, gzip, json, pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from packfile import Packfile
from spline import decode
ROOT = pathlib.Path(__file__).resolve().parents[2]
SK = json.loads((ROOT / 'build/skeleton/third.json').read_text())
SKIP = ('x_', 'Skirt', 'AnimObject', 'NPCEyeBone', 'Camera', 'Quiver', 'MagicEffects', 'MagicNode', 'WeaponAxe', 'WeaponBack', 'WeaponBow', 'WeaponDagger', 'WeaponMace', 'WeaponSword', 'Shield')
RENAME = {'Weapon': 'WEAPON'}
FPS = 30


def resample(a, n_src, dur, n_out):
    if n_src <= 1: return np.repeat(a[:1], n_out, 0)
    src_t = np.linspace(0, dur, n_src); out_t = np.linspace(0, dur, n_out)
    i = np.clip(np.searchsorted(src_t, out_t, side='right') - 1, 0, n_src - 2)
    k = ((out_t - src_t[i]) / (src_t[i + 1] - src_t[i]))[:, None]
    return a[i] * (1 - k) + a[i + 1] * k


def _qm(q):
    x, y, z, w = q[..., 0], q[..., 1], q[..., 2], q[..., 3]
    return np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w), 2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w),
                     2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], -1).reshape(q.shape[:-1] + (3, 3))


def weapon_speed(allq, allp, n):
    """the weapon's point (60 units out of the hand) frame by frame, its speed"""
    B = SK['bones']
    if 'Weapon' not in B: return None
    chain, i = [], B.index('Weapon')
    while i >= 0: chain.append(i); i = SK['parents'][i]
    R = np.tile(np.eye(3), (n, 1, 1)); T = np.zeros((n, 3))
    for i in reversed(chain):
        rq = allq.get(i, np.tile(SK['rest'][i]['q'], (n, 1))); rp = allp.get(i, np.tile(SK['rest'][i]['t'], (n, 1)))
        T = T + np.einsum('nij,nj->ni', R, rp); R = np.einsum('nij,njk->nik', R, _qm(rq / np.linalg.norm(rq, axis=1, keepdims=True)))
    tip = T + np.einsum('nij,j->ni', R, np.array([0, 60.0, 0]))
    return np.r_[0, np.linalg.norm(np.diff(tip, axis=0), axis=1)]


def export(path):
    pf = Packfile(pathlib.Path(path).read_bytes())
    a = decode(pf, pf.obj_of('hkaSplineCompressedAnimation')[0])
    dur, nsrc = a['duration'], a['frames']
    n = max(2, int(round(dur * FPS)) + 1)
    qb, qa, pb, pa = [], [], [], []
    allq, allp = {}, {}
    for i, (p, q, s, _) in enumerate(a['tracks']):
        if i < len(SK['bones']):
            q0 = q.astype(np.float64); allq[i] = resample(q0, len(q0), dur, n); allp[i] = resample(p.astype(np.float64), len(p), dur, n)
        if i >= len(SK['bones']): break
        name = SK['bones'][i]
        if name.startswith(SKIP) or name == 'NPC Root [Root]': continue
        name = RENAME.get(name, name)
        q = q.astype(np.float64)
        for f in range(1, len(q)):   # (one hemisphere, so blending between frames never turns the long way)
            if np.dot(q[f], q[f - 1]) < 0: q[f] = -q[f]
        rest = SK['rest'][i]
        qq = resample(q, len(q), dur, n); qq /= np.linalg.norm(qq, axis=1, keepdims=True)
        if np.abs(qq - qq[0]).max() < 1e-4 and abs(abs(np.dot(qq[0], rest['q'])) - 1) < 1e-5: pass
        else:
            const = np.abs(qq - qq[0]).max() < 1e-4
            qb.append([name, 1 if const else n]); qa.append(np.round((qq[:1] if const else qq) * 32767).astype('<i2'))
        pp = resample(p.astype(np.float64), len(p), dur, n)
        if np.abs(pp - np.array(rest['t'])).max() > 0.05:
            const = np.abs(pp - pp[0]).max() < 0.05
            pb.append([name, 1 if const else n]); pa.append((pp[:1] if const else pp).astype('<f4'))
    # its events (hkaAnimation.annotationTracks): when the blow lands, when the next attack may start, and how far the body is
    # carried (animmotion: the root's travel, the game's own root motion)
    ev, at_, an = [], *pf.array(pf.obj_of('hkaSplineCompressedAnimation')[0] + 40)
    for i in range(an):
        aa, na = pf.array(at_ + 24 * i + 8)
        ev += [(round(pf.f32(aa + 16 * j), 3), pf.cstr(aa + 16 * j + 8) or '') for j in range(na)]
    hit = sorted(t for t, x in ev if x.lower() == 'hitframe')
    win = sorted(t for t, x in ev if x.lower() == 'mco_winopen')
    if not hit:   # (Skyrim's own clips keep their events in the behaviour, not the file: the blow lands when the weapon moves fastest)
        sp = weapon_speed(allq, allp, n)
        if sp is not None:
            f = int(np.argmax(sp[2:-2])) + 2; hit = [round(f / FPS, 3)]; win = [round(f / FPS + 0.15, 3)]
    mot = sorted([t] + [float(v) for v in x.split()[1:4]] for t, x in ev if x.lower().startswith('animmotion '))
    blob = b''.join(x.tobytes() for x in qa) + b''.join(x.tobytes() for x in pa)
    return dict(d=round(float(dur), 3), n=n, fps=FPS, q=qb, p=pb, hit=hit, win=win[0] if win else None, mot=mot, gz=base64.b64encode(gzip.compress(blob, 9)).decode())


if __name__ == '__main__':
    sets = json.loads(pathlib.Path(sys.argv[1]).read_text())
    out = pathlib.Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
    tot = 0
    for s in sets:
        for c in s['clips']:
            src = ROOT / 'build' / c['src']
            d = export(src)
            (out / f"{c['id']}.json").write_text(json.dumps(d, separators=(',', ':')))
            tot += len(d['gz'])
            print(c['id'], d['d'], 's', len(d['q']), 'turn', len(d['p']), 'move', len(d['gz']) // 1024, 'KB')
    print('total', tot // 1024, 'KB')
