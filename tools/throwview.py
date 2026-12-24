"""the throws seen (tools/throwcast.py): the man, the weapon in his hand as the game holds it, and out of it on its way"""
import sys, subprocess, numpy as np, cv2, re
import shoutcast as SC, shoutcastview as SV, throwcast as TC
from shoutcast import ROOT, W, sm, unit, aa
def weapon(A, key):
    """a remade weapon's faces off its own piece and sheets"""
    p = np.load(ROOT / f'build/remake/{key}/piece.npz'); V, N, F, U = [p[k] for k in ('V', 'N', 'F', 'UV')]; tx = ROOT / 'assets/fx/Textures/CurseOfAlduin'; f = next(tx.rglob(f'{key}4k_d.dds'), None) or next(tx.rglob(f'*{key}*_d.dds')); im = lambda f: cv2.cvtColor(cv2.imdecode(np.frombuffer(subprocess.run(['convert', f'{f}[0]', '-alpha', 'off', 'png:-'], capture_output=True).stdout, np.uint8), 1), cv2.COLOR_BGR2RGB); d, n = im(f), im(str(f)[:-5] + 'n.dds'); s = 2048 / d.shape[1]; d, n = [cv2.resize(x, None, fx=s, fy=s, interpolation=3) for x in (d, n)] if s < 1 else (d, n)
    return [(A.Shape(V * m, F if m[2] > 0 else F[:, ::-1], U, d, n, N=N * m), V * m, N * m, U) for m in (np.array([1, 1, 1.]), np.array([1, 1, -1.]))]
class Hurler(SV.Man):
    def __init__(s, first=False):
        super().__init__(first); s.B = TC.Thrower(first); s.map = [next((i for i, b in enumerate(s.B.B) if b == n), None) for n in s.rig.names]; s.kinds = {k: weapon(s.A, w) for k, w in (('spear', 'javelin'), ('star', 'fallenstar'), ('fetish', 'fetish'))}; s.kinds['catch'] = s.kinds['spear']; s.sw = []
    def place_weapon(s, mv, R, X):
        s.sw = s.kinds[mv]
        for sh, V, N, U in s.sw: sh.b.write(np.hstack([V @ R.T + X, N @ R.T, U]).astype('f4').tobytes())
    def show(s, mv, t, fly):
        T, Q = s.B.at(mv, t, 0); s.sw = []; s.pose(T, Q); R, X = s.R, s.X; w = s.B.wp; rel = TC.REL.get(mv); eye = X[s.B.cam] if s.first else None
        if (rel is not None and t >= rel):
            if fly.get('p') is None: fly.update(p=X[w] + np.array([0, 6., 0]), R=R[w].copy(), t0=t)
            a = t - fly['t0']; p = fly['p'].copy()
            if mv == 'spear': p += np.array([0, 1900. * a, 0]); Rm = R_to((0, 1, .0))
            else: p += np.array([0, 760. * a, 60 * a - 240 * a * a]); Rm = aa((-1, 0, 0), 900 * a) @ fly['R'] if mv == 'star' else aa((0, 0, 1), 1080 * a) @ fly['R']
            s.place_weapon(mv, Rm, p)
        elif mv == 'catch' and t < .15: a = .15 - t; h = s.catch_at; s.place_weapon(mv, R_to((0, .55, .83)), h + np.array([0, 1500. * a, 20 * a]))
        else: s.place_weapon(mv, R[w], X[w])
    @property
    def catch_at(s):
        T, Q = s.B.at('catch', .15); return s.B.fk(T, Q)[1][s.B.wp]
def R_to(d): d = unit(d); z = unit(np.cross((1., 0, 0), d)); return np.stack([np.cross(d, z), d, z], 1)
def shot(m, yaw, res): return m.eye(res) if yaw is None else m.draw(yaw, res, None, at=(4, 14, 84), dist=250.)
def main(a):
    if a[0] == 'pose':
        ts = [float(x) for x in a[2].split(',')]; rows = []; ys = [None if y == 'f' else float(y) for y in (a[3] if len(a) > 3 else '58,140,f').split(',')]; ms = {}
        for y in ys:
            m = ms.setdefault(y is None, None) or Hurler(y is None); ms[y is None] = m; fly = {}; r = []
            for t in ts: m.show(a[1], t, fly); r.append(cv2.resize(shot(m, y, (960, 540)), (600, 338), interpolation=3))
            rows.append(np.hstack(r))
        cv2.imwrite('/tmp/im/throw.jpg', np.vstack(rows))
main_ = main
