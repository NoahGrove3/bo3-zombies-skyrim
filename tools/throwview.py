"""the throws seen (tools/throwcast.py): the man, the weapon in his hand as the game holds it, and out of it on its way"""
import sys, subprocess, numpy as np, cv2, re
import shoutcast as SC, shoutcastview as SV, throwcast as TC
from shoutcast import ROOT, W, sm, unit, aa
def weapon(A, key):
    """a remade weapon's faces off its own piece and sheets"""
    p = np.load(ROOT / f'build/remake/{key}/piece.npz'); V, N, F, U = [p[k] for k in ('V', 'N', 'F', 'UV')]; tx = ROOT / 'assets/fx/Textures/CurseOfAlduin'; f = next(tx.rglob(f'{key}4k_d.dds'), None) or next(tx.rglob(f'*{key}*_d.dds')); im = lambda f: cv2.cvtColor(cv2.imdecode(np.frombuffer(subprocess.run(['convert', f'{f}[0]', '-alpha', 'off', 'png:-'], capture_output=True).stdout, np.uint8), 1), cv2.COLOR_BGR2RGB); d, n = im(f), im(str(f)[:-5] + 'n.dds'); s = 2048 / d.shape[1]; d, n = [cv2.resize(x, None, fx=s, fy=s, interpolation=3) for x in (d, n)] if s < 1 else (d, n)
    return [(A.Shape(V * m, F if m[2] > 0 else F[:, ::-1], U, d, n, N=N * m), V * m, N * m, U) for m in (np.array([1, 1, 1.]), np.array([1, 1, -1.]))]
SPIN = 44.                                                     # (radians a second: src/Tablet.cpp ThrowRelease)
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
            if mv == 'spear': p += np.array([0, 2600. * a, 0]); Rm = R_to((0, 1, .0))
            else:                                              # (as the game flies them: 1500 a second, turning over upright in the plane they fly in, a turn every 3 m)
                p += np.array([0, 1500. * a, 260 * a - 450 * a * a]); d = fly['R'][:, 1]; k = np.arctan2(d[2], d[1]) - SPIN * a; d = np.array([0, np.cos(k), np.sin(k)]); x = np.array([1., 0, 0]); Rm = np.stack([np.cross(d, x), d, x], 1)
            s.place_weapon(mv, Rm, p)
        elif mv == 'catch' and t < .15: a = .15 - t; h = s.catch_at; s.place_weapon(mv, R_to((0, .55, .83)), h + np.array([0, 1500. * a, 20 * a]))
        else: s.place_weapon(mv, R[w], X[w])
    @property
    def catch_at(s):
        T, Q = s.B.at('catch', .15); return s.B.fk(T, Q)[1][s.B.wp]
def R_to(d): d = unit(d); z = unit(np.cross((1., 0, 0), d)); return np.stack([np.cross(d, z), d, z], 1)
def shot(m, yaw, res): return m.eye(res) if yaw is None else m.draw(74, res, None, at=(4, 105, 88), dist=430.) if yaw == 'far' else m.draw(yaw, res, None, at=(4, 14, 84), dist=250.)
def main(a):
    if a[0] == 'pose':
        ts = [float(x) for x in a[2].split(',')]; rows = []; ys = [None if y == 'f' else float(y) for y in (a[3] if len(a) > 3 else '58,140,f').split(',')]; ms = {}
        for y in ys:
            m = ms.setdefault(y is None, None) or Hurler(y is None); ms[y is None] = m; fly = {}; r = []
            for t in ts: m.show(a[1], t, fly); r.append(cv2.resize(shot(m, y, (960, 540)), (600, 338), interpolation=3))
            rows.append(np.hstack(r))
        cv2.imwrite('/tmp/im/throw.jpg', np.vstack(rows))
    if a[0] in ('reel', 'still'):
        fps = 60; V = [('far', 'from the side'), ('far', 'slowed down'), (150, 'from behind'), (None, 'first person')]; T = [(('spear', 'catch'), 'Spectral Javelin: thrown, and caught as it comes home'), (('star',), "Azura's Fallen Star: over the shoulder"), (('fetish',), "Hagraven's Fetish: slung sidearm")]
        body, arms = Hurler(), Hurler(True); f_ = str(W / 'throws.mp4'); at = 0; hits = []; grab = []; res = (1920, 1080)
        pr = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '1920x1080', '-r', str(fps), '-i', '-', '-c:v', 'libx264', '-preset', 'fast', '-crf', '18', '-pix_fmt', 'yuv420p', f_ + '.v.mp4'], stdin=subprocess.PIPE) if a[0] == 'reel' else None
        for mvs, name in T:
            for yaw, vn in V:
                m = arms if yaw is None else body
                sl = 6 if vn == 'slowed down' else 1
                for mv in mvs[:1] if sl > 1 else mvs:
                    fly = {}; pre = .35 if mv != 'catch' else .12; post = .35; n = int((pre + TC.LEN[mv] + post) * fps)
                    if sl > 1: pre = -(TC.REL[mv] - .22 if mv != 'spear' else .02); n = int((TC.REL[mv] + .20 + pre) * fps * sl)
                    elif mv != 'catch': hits.append(((at / fps) + pre + TC.REL[mv] - .06, 'throw'))
                    else: hits.append(((at / fps) + pre + .08, 'return'))
                    for i in range(n):
                        t = i / fps / sl - pre
                        if pr or (i % (24 if sl > 1 else 12) == 0):
                            m.show(mv, float(np.clip(t, 0 if mv != 'catch' else -.12, TC.LEN[mv])), fly)
                            im = shot(m, yaw, res); cv2.putText(im, f'{name} - {vn}', (54, 84), cv2.FONT_HERSHEY_DUPLEX, 1.2, (240, 242, 244), 2, cv2.LINE_AA)
                            if pr: pr.stdin.write(im.tobytes())
                            else: grab.append(cv2.resize(im, (480, 270), interpolation=3))
                        at += 1
        if pr:
            pr.stdin.close(); pr.wait(); import wave; S = ROOT / 'assets/sound'; snd = {}
            for k, g in (('throw', 'javelin_throw_1.wav'), ('return', 'javelin_return_1.wav')): snd[k] = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', str(next(S.rglob(g))), '-ac', '1', '-ar', '44100', '-f', 's16le', '-'], capture_output=True).stdout, '<i2') / 32768.
            A_ = np.zeros(int((at / fps + .1) * 44100))
            for t, k in hits: i = int(t * 44100); x = snd[k][:len(A_) - i]; A_[i:i + len(x)] += x * .7
            with wave.open('/tmp/im/throws.wav', 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(44100); w.writeframes((np.clip(A_, -1, 1) * 32767).astype('<i2').tobytes())
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f_ + '.v.mp4', '-i', '/tmp/im/throws.wav', '-c:v', 'copy', '-c:a', 'aac', '-shortest', '-movflags', '+faststart', f_], check=True); import os; os.remove(f_ + '.v.mp4')
        else:
            while len(grab) % 8: grab.append(np.zeros_like(grab[0]))
            cv2.imwrite('/tmp/im/throws.jpg', np.vstack([np.hstack(grab[i:i + 8]) for i in range(0, len(grab), 8)]))
main_ = main
if __name__ == '__main__': main(sys.argv[1:])
