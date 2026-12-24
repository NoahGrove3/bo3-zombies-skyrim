"""(Noah, Dec 24, 03:01: "Can you also make a shout casting animation for the doomcaller classes abilities?") real animations, written as Skyrim's own files
(tools/hkx/write.py), in the place of Skyrim's shout pose while one of the Doomcaller's six is on the shout button. The Word-Wall Blade swings back out of the
way in the right hand; no hand casts - it all comes out of the mouth (his Dec 24, 10:51 words):

  cast   the roar, thrown out ahead (Creeping Dark, Black Wings, Raven Storm)
  raise  the howl, at the sky (Nightfall, Maw, Shadow Twin)

    python3 tools/shoutcast.py pose <t,...>   | reel | hkx         (build/shoutcast; the idle it starts from is Skyrim's own, read here, never committed)"""
import json, pathlib, sys, os
import numpy as np, cv2
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'tools/hkx')]
from packfile import Packfile
from spline import decode
W = ROOT / 'build/shoutcast'; FPS = 60
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
unit = lambda v: np.asarray(v, float) / (np.linalg.norm(v) + 1e-12)
def qm(q):
    x, y, z, w = np.asarray(q, float) / np.linalg.norm(q); return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
def mq(M):
    w = np.sqrt(max(0, 1 + M[0, 0] + M[1, 1] + M[2, 2])) / 2; x = np.sqrt(max(0, 1 + M[0, 0] - M[1, 1] - M[2, 2])) / 2; y = np.sqrt(max(0, 1 - M[0, 0] + M[1, 1] - M[2, 2])) / 2; z = np.sqrt(max(0, 1 - M[0, 0] - M[1, 1] + M[2, 2])) / 2
    return np.array([np.copysign(x, M[2, 1] - M[1, 2]), np.copysign(y, M[0, 2] - M[2, 0]), np.copysign(z, M[1, 0] - M[0, 1]), w])
def aa(ax, d):
    a = unit(ax); t = np.radians(d); K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]]); return np.eye(3) + np.sin(t) * K + (1 - np.cos(t)) * K @ K
def between(a, b, k=1.):
    a, b = unit(a), unit(b); c = np.cross(a, b); s = np.linalg.norm(c); return np.eye(3) if s < 1e-8 else aa(c, k * np.degrees(np.arctan2(s, a @ b)))
def slerp(a, b, k):
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b); d = a @ b; b = -b if d < 0 else b; d = min(abs(d), 1); t = np.arccos(d); return a * (1 - k) + b * k if t < 1e-4 else (np.sin((1 - k) * t) * a + np.sin(k * t) * b) / np.sin(t)
def load(f): pf = Packfile((W / 'src' / f).read_bytes()); return decode(pf, pf.obj_of('hkaSplineCompressedAnimation')[0])


class Rig:
    def __init__(s, sk, idle):
        k = json.loads((W / sk).read_text()); s.B, s.P, s.rest = k['bones'], k['parents'], k['rest']; s.ix = {b: i for i, b in enumerate(s.B)}; a = load(idle); s.idle = a
        s.kid = {i: [j for j, p in enumerate(s.P) if p == i] for i in range(len(s.B))}
    def b(s, n): return next(i for b, i in s.ix.items() if b.startswith(n))
    def base(s, f=0): return np.array([t[0][min(f, len(t[0]) - 1)] for t in s.idle['tracks']], float), np.array([t[1][min(f, len(t[1]) - 1)] for t in s.idle['tracks']], float)
    def fk(s, T, Q):
        R, X = [None] * len(s.B), [None] * len(s.B)
        for i, p in enumerate(s.P): L = qm(Q[i]); R[i], X[i] = (L, T[i].copy()) if p < 0 else (R[p] @ L, X[p] + R[p] @ T[i])
        return R, X
    def turn(s, T, Q, i, D):                       # a bone turned in the world by D, all it carries with it
        R, _ = s.fk(T, Q); p = s.P[i]; Q[i] = mq(R[p].T @ D @ R[i])
    def reach(s, T, Q, a, b, c, P, pole):          # two bones to a point, the joint toward the pole
        R, X = s.fk(T, Q); A, B, C = X[a], X[b], X[c]; l1, l2 = np.linalg.norm(B - A), np.linalg.norm(C - B); d = P - A; L = min(np.linalg.norm(d), .995 * (l1 + l2)); u = unit(d); co = (l1 * l1 + L * L - l2 * l2) / (2 * l1 * L); v = unit(pole - u * (pole @ u)); J = A + u * l1 * co + v * l1 * np.sqrt(max(0, 1 - co * co)); E = A + u * L
        s.turn(T, Q, a, between(B - A, J - A)); R, X = s.fk(T, Q); s.turn(T, Q, b, between(X[c] - X[b], E - X[b]))


# the moves: each value over the keys' own seconds; LONG the keys' length, and pace() the yell's real time laid on them
LONG = 32 / 30.; HIT, LEN = .13, 20 / 30.
# (Noah, Dec 24, 14:30: "make it more of a yell quick shout animation instead of a stream of black smoke") a snatched breath, the yell out at 0.13 s, held a quarter second, and back
pace = lambda t: float(np.interp(t, (0, .09, .14, .40, .53, LEN), (0, .215, .345, .74, .92, LONG)))
jaw = lambda mv, t: float(key(pace(t), *MOVES[mv]['jaw'])[0]) * (1 + .06 * np.sin(t * 88) * (t > HIT))
def key(t, *k):
    ts = [a for a, _ in k]; v = np.array([np.atleast_1d(np.asarray(b, float)) for _, b in k]); i = int(np.clip(np.searchsorted(ts, t, 'right') - 1, 0, len(ts) - 2)); u = np.clip((t - ts[i]) / (ts[i + 1] - ts[i]), 0, 1); m = lambda j: np.zeros_like(v[0]) if j in (0, len(ts) - 1) else np.where((v[j] - v[j - 1]) * (v[j + 1] - v[j]) > 0, (v[j + 1] - v[j - 1]) / (ts[j + 1] - ts[j - 1]), 0); h = ts[i + 1] - ts[i]
    return (2 * u ** 3 - 3 * u * u + 1) * v[i] + (u ** 3 - 2 * u * u + u) * h * m(i) + (3 * u * u - 2 * u ** 3) * v[i + 1] + (u ** 3 - u * u) * h * m(i + 1)
E_ = LONG
CAST = dict(  # left hand: place (x right, y ahead, z up, from between the shoulders), where the fingers point, where the palm faces, how open
    on=[(0, 0), (.12, 1), (.80, 1), (E_, 0)],
    lh=[(0, (-20, 10, -30)), (.16, (-17, 14, -10)), (.24, (-9, 11, 6)), (.345, (-8, 48, 8)), (.42, (-7, 52, 7)), (.72, (-8, 49, 5)), (.9, (-16, 24, -14)), (E_, (-10, 16, -26))],
    lf=[(0, (.2, .9, -.3)), (.16, (.5, .5, .7)), (.24, (.75, .1, .65)), (.345, (-.05, .25, .97)), (.72, (-.05, .30, .95)), (.9, (.1, .9, .2)), (E_, (.3, .9, -.2))],
    lp=[(0, (1, 0, 0)), (.16, (.4, -.8, .2)), (.24, (.1, -.98, .1)), (.345, (.05, .97, -.25)), (.72, (.05, .95, -.3)), (.9, (.3, .3, -.9)), (E_, (1, 0, -.2))],
    open=[(0, .3), (.20, .45), (.29, .35), (.35, 1.12), (.72, 1.0), (.95, .5), (E_, .2)], pole=[(0, (-1, -.2, -1)), (.24, (-1, -.1, -.55)), (.35, (-.75, -.2, -1)), (E_, (-1, -.2, -1))],
    rh=[(0, (18, 12, -26)), (.18, (27, -4, -25)), (.34, (29, -9, -23)), (.72, (28, -7, -24)), (E_, (16, 12, -27))],
    blade=[(0, (0, .6, .7)), (.10, (.6, .5, .45)), (.2, (.72, -.42, -.22)), (.34, (.62, -.70, -.30)), (.72, (.64, -.68, -.28)), (.86, (.7, .2, .3)), (E_, (0, .6, .7))],
    twist=[(0, 0), (.22, 26), (.35, -26), (.72, -20), (E_, 0)], lean=[(0, 0), (.22, 9), (.35, -17), (.42, -15), (.72, -13), (E_, 0)], nod=[(0, 0), (.22, -16), (.34, 24), (.72, 18), (E_, 0)], sink=[(0, 0), (.22, -5), (.35, -8), (.72, -7), (E_, 0)], ahead=[(0, 0), (.22, -4), (.35, 7), (.72, 6), (E_, 0)])
# (Noah, Dec 24, 10:51: "a custom shouting animation instead of a hand cast") no hand does anything: the breath hauled in with the whole chest, then the shout thrown out of the mouth,
# head and body behind it, both arms flung down and back, fists shut. ROAR goes out ahead (Creeping Dark, Black Wings, Raven Storm); HOWL up at the sky (Nightfall, Maw, Shadow Twin)
ROAR = dict(on=[(0, 0), (.10, 1), (.84, 1), (E_, 0)], open=[(0, 0), (E_, 0)],
    lh=[(0, (-20, 10, -30)), (.12, (-22, 12, -27)), (.22, (-20, 9, -20)), (.345, (-31, -17, -33)), (.45, (-32, -20, -32)), (.74, (-31, -17, -33)), (.92, (-24, 6, -34)), (E_, (-10, 16, -26))],
    lf=[(0, (.2, .9, -.3)), (.20, (.45, .75, .35)), (.345, (-.30, -.42, -.86)), (.74, (-.30, -.36, -.88)), (.92, (0, .5, -.8)), (E_, (.3, .9, -.2))],
    lp=[(0, (1, 0, 0)), (.20, (.7, -.6, .2)), (.345, (.86, -.45, -.10)), (.74, (.86, -.45, -.1)), (E_, (1, 0, -.2))], pole=[(0, (-1, -.2, -1)), (.22, (-1, -.9, -.4)), (.345, (-1, -.5, .2)), (.74, (-1, -.5, .2)), (E_, (-1, -.2, -1))],
    rh=[(0, (18, 12, -26)), (.20, (24, 6, -23)), (.345, (32, -12, -30)), (.74, (31, -10, -31)), (E_, (16, 12, -27))],
    blade=[(0, (0, .6, .7)), (.12, (.5, .5, .5)), (.22, (.72, .1, .1)), (.345, (.60, -.76, -.22)), (.74, (.62, -.74, -.20)), (.90, (.7, .2, .2)), (E_, (0, .6, .7))],
    twist=[(0, 0), (.22, 7), (.35, -7), (.74, -5), (E_, 0)], lean=[(0, 0), (.23, 21), (.35, -25), (.45, -22), (.74, -19), (E_, 0)], nod=[(0, 0), (.15, -10), (.24, -15), (.34, 43), (.45, 38), (.74, 33), (E_, 0)], sink=[(0, 0), (.22, 1), (.35, -9), (.74, -7), (E_, 0)], ahead=[(0, 0), (.22, -6), (.35, 9), (.74, 7), (E_, 0)],
    jaw=[(0, 0), (.08, .22), (.21, .34), (.27, .12), (.335, 1.0), (.45, .92), (.74, .84), (.92, .1), (E_, 0)])
HOWL = dict(ROAR,
    lh=[(0, (-20, 10, -30)), (.12, (-22, 16, -36)), (.22, (-16, 20, -40)), (.36, (-38, -7, -28)), (.46, (-40, -9, -26)), (.74, (-38, -8, -28)), (.92, (-26, 8, -32)), (E_, (-10, 16, -26))],
    lf=[(0, (.2, .9, -.3)), (.20, (.35, .55, -.75)), (.36, (-.62, -.12, -.77)), (.74, (-.60, -.1, -.79)), (.92, (0, .5, -.8)), (E_, (.3, .9, -.2))],
    lp=[(0, (1, 0, 0)), (.20, (.8, -.5, .1)), (.36, (.55, .72, -.42)), (.74, (.55, .72, -.42)), (E_, (1, 0, -.2))], pole=[(0, (-1, -.2, -1)), (.22, (-1, 0, -.3)), (.36, (-.6, -1, -.1)), (.74, (-.6, -1, -.1)), (E_, (-1, -.2, -1))],
    rh=[(0, (18, 12, -26)), (.20, (19, 18, -34)), (.36, (37, -5, -28)), (.74, (36, -4, -29)), (E_, (16, 12, -27))],
    blade=[(0, (0, .6, .7)), (.12, (.3, .6, .4)), (.22, (.55, .6, .1)), (.36, (.80, -.56, -.20)), (.74, (.80, -.55, -.18)), (.90, (.7, .2, .2)), (E_, (0, .6, .7))],
    twist=[(0, 0), (.22, 4), (.36, -4), (.74, -3), (E_, 0)], lean=[(0, 0), (.22, -30), (.36, 19), (.46, 16), (.74, 13), (E_, 0)], nod=[(0, 0), (.22, -18), (.36, 36), (.46, 33), (.74, 28), (E_, 0)], sink=[(0, 0), (.22, -15), (.36, -3), (.74, -3), (E_, 0)], ahead=[(0, 0), (.22, 5), (.36, -4), (.74, -3), (E_, 0)])
MOVES = dict(cast=ROAR, raise_=HOWL)


class Body(Rig):
    def __init__(s):
        super().__init__('third.json', 'animations_2hm_idle.hkx'); o = load('animations_mlh_selfrelease.hkx'); f = int(.45 * o['frames']); s.openq = {i: np.asarray(o['tracks'][i][1][min(f, len(o['tracks'][i][1]) - 1)], float) for i, b in enumerate(s.B) if b.startswith('NPC L Finger')}
        s.L, s.R_ = [[s.b(f'NPC {S} {n}') for n in ('UpperArm [', 'Forearm [', 'Hand [')] for S in 'LR']; s.legs = [[s.b(f'NPC {S} {n} [') for n in ('Thigh', 'Calf', 'Foot')] for S in 'LR']; s.wp = s.ix.get('Weapon', s.ix.get('WEAPON')); s.sp = [s.b(n) for n in ('NPC Spine [', 'NPC Spine1', 'NPC Spine2')]; s.com = s.b('NPC COM'); s.head = s.b('NPC Head'); s.neck = s.b('NPC Neck')
    def hand(s, T, Q, i, S, fd, pn, k):            # the hand turned: its fingers along fd, its palm facing pn
        R, X = s.fk(T, Q); f = unit(X[s.b(f'NPC {S} Finger20')] - X[i]); th = X[s.b(f'NPC {S} Finger10')] - X[s.b(f'NPC {S} Finger40')]; n = np.cross(f, th) * (1 if S == 'L' else -1); n = unit(n - f * (n @ f)); a = np.stack([f, n, np.cross(f, n)], 1); f2 = unit(fd); n2 = unit(np.asarray(pn) - f2 * (np.asarray(pn) @ f2)); b = np.stack([f2, n2, np.cross(f2, n2)], 1)
        D = b @ a.T; s.turn(T, Q, i, qm(slerp(np.array([0, 0, 0, 1.]), mq(D), k)))
    def fingers(s, T, Q, k):                       # closed to open, spread wide when thrown open
        for i, q in s.openq.items(): Q[i] = slerp(Q[i], q, k)
        w = max(0, k - .7) / .45
        if w > 0:
            R, X = s.fk(T, Q); h = s.L[2]; f = unit(X[s.b('NPC L Finger20')] - X[h]); n = np.cross(f, unit(X[s.b('NPC L Finger10')] - X[s.b('NPC L Finger40')]))
            for nm, a in (('10', 11), ('20', 2), ('30', -7), ('40', -17)): s.turn(T, Q, s.b(f'NPC L Finger{nm}'), aa(n, a * w))
    def at(s, mv, t, f0=0):
        T, Q = s.base(f0); K = MOVES[mv]; g = {k: key(pace(t), *v) for k, v in K.items()}; on = float(g['on'][0]); R0, X0 = s.fk(T, Q); feet = [(X0[l[2]].copy(), R0[l[2]].copy()) for l in s.legs]
        T[s.com] = T[s.com] + R0[s.P[s.com]].T @ np.array([0, g['ahead'][0], g['sink'][0]])
        for i, w in zip(s.sp, (.25, .35, .4)): s.turn(T, Q, i, aa((0, 0, 1), g['twist'][0] * w) @ aa((1, 0, 0), g['lean'][0] * w))
        s.turn(T, Q, s.neck, aa((0, 0, 1), -g['twist'][0] * .4) @ aa((1, 0, 0), g['nod'][0] * .4 - g['lean'][0] * .3)); s.turn(T, Q, s.head, aa((0, 0, 1), -g['twist'][0] * .45) @ aa((1, 0, 0), g['nod'][0] * .6 - g['lean'][0] * .3))
        for l, (p, r) in zip(s.legs, feet): s.reach(T, Q, *l, p, np.array([0, 1., .1])); R, _ = s.fk(T, Q); s.turn(T, Q, l[2], r @ R[l[2]].T)
        R, X = s.fk(T, Q); c = (X[s.L[0]] + X[s.R_[0]]) / 2; shake = (np.sin(t * 93) * .22 + np.sin(t * 61) * .18) * sm(HIT, HIT + .04, t) * (1 - sm(.34, .46, t))
        for arm, k, S, pole in ((s.R_, 'rh', 'R', (1, -.6, -.8)), (s.L, 'lh', 'L', g['pole'])):
            P = X[arm[2]] * (1 - on) + (c + g[k]) * on + shake; s.reach(T, Q, *arm, P, np.asarray(pole, float) * on + (1 - on) * unit(X[arm[1]] - (X[arm[0]] + X[arm[2]]) / 2))
        R, _ = s.fk(T, Q); s.turn(T, Q, s.R_[2], between(R[s.wp] @ np.array([0, 1., 0]), g['blade'], on)); s.hand(T, Q, s.L[2], 'L', g['lf'], g['lp'], on)
        s.turn(T, Q, s.head, aa((1, 0, 0), float(shake) * 5)); return T, Q


# first person: only the arms are seen; places are from the eye (x right, y ahead, z up)
CAST1 = dict(on=CAST['on'], open=CAST['open'],
    lh=[(0, (-14, 14, -26)), (.13, (-17, 17, -17)), (.24, (-6, 23, -10)), (.345, (-8, 37, -6)), (.42, (-7, 40, -6)), (.72, (-8, 37, -8)), (.9, (-14, 24, -22)), (E_, (-6, 18, -28))],
    lf=[(0, (.2, .9, -.3)), (.13, (.5, .5, .7)), (.24, (.85, .1, .5)), (.345, (.10, .25, .97)), (.72, (.10, .30, .95)), (.9, (.1, .9, .2)), (E_, (.3, .9, -.2))],
    lp=[(0, (1, 0, 0)), (.13, (.4, -.8, .2)), (.24, (.1, -.98, .1)), (.345, (.10, .97, -.25)), (.72, (.10, .95, -.3)), (.9, (.3, .3, -.9)), (E_, (1, 0, -.2))], pole=[(0, (-1, -.2, -1)), (E_, (-1, -.2, -1))],
    rh=[(0, (13, 18, -22)), (.18, (17, 22, -20)), (.34, (17, 21, -18)), (.72, (17, 21, -18)), (E_, (13, 18, -22))], blade=[(0, (0, .5, .8)), (.12, (.45, .6, .45)), (.22, (.70, .6, .22)), (.34, (.74, .62, .16)), (.72, (.73, .62, .18)), (.88, (.5, .6, .5)), (E_, (0, .5, .8))])
# (the arms brace either side of the view and shake with it; what comes out of the mouth comes from under the eye)
ROAR1 = dict(on=ROAR['on'], open=ROAR['open'],
    lh=[(0, (-14, 14, -26)), (.13, (-15, 19, -19)), (.22, (-13, 19, -13)), (.345, (-22, 23, -19)), (.45, (-23, 23, -18)), (.74, (-22, 22, -19)), (.92, (-15, 18, -27)), (E_, (-6, 18, -28))],
    lf=[(0, (.2, .9, -.3)), (.20, (.62, .55, .55)), (.345, (.22, .86, -.30)), (.74, (.22, .86, -.30)), (E_, (.3, .9, -.2))], lp=[(0, (1, 0, 0)), (.20, (.55, -.8, .1)), (.345, (.80, -.25, -.45)), (.74, (.80, -.25, -.45)), (E_, (1, 0, -.2))], pole=[(0, (-1, -.2, -1)), (E_, (-1, -.2, -1))],
    rh=[(0, (13, 18, -22)), (.20, (13, 20, -17)), (.345, (22, 22, -19)), (.74, (21, 22, -19)), (E_, (13, 18, -22))], blade=[(0, (0, .5, .8)), (.20, (.25, .5, .75)), (.345, (.80, .52, .28)), (.74, (.78, .53, .30)), (.90, (.45, .55, .6)), (E_, (0, .5, .8))])
HOWL1 = dict(ROAR1,
    lh=[(0, (-14, 14, -26)), (.13, (-14, 20, -26)), (.22, (-11, 23, -24)), (.36, (-23, 25, -13)), (.46, (-24, 25, -12)), (.74, (-23, 24, -13)), (.92, (-15, 18, -27)), (E_, (-6, 18, -28))],
    lf=[(0, (.2, .9, -.3)), (.22, (.5, .8, -.1)), (.36, (.10, .62, .70)), (.74, (.10, .62, .70)), (E_, (.3, .9, -.2))], rh=[(0, (13, 18, -22)), (.22, (11, 23, -23)), (.36, (23, 24, -14)), (.74, (22, 24, -14)), (E_, (13, 18, -22))])
MOVES1 = dict(cast=ROAR1, raise_=HOWL1)


class Arms(Body):
    def __init__(s):
        Rig.__init__(s, 'first.json', '_1stperson_animations_2hm_idle.hkx'); o = load('_1stperson_animations_mlh_selfrelease.hkx'); f = int(.45 * o['frames']); s.openq = {i: np.asarray(o['tracks'][i][1][min(f, len(o['tracks'][i][1]) - 1)], float) for i, b in enumerate(s.B) if b.startswith('NPC L Finger')}
        s.L, s.R_ = [[s.b(f'NPC {S} {n}') for n in ('UpperArm [', 'Forearm [', 'Hand [')] for S in 'LR']; s.wp = s.ix.get('Weapon', s.ix.get('WEAPON')); s.head = s.b('NPC Head'); s.cam = s.b('Camera1st')
    def at(s, mv, t, f0=0):
        T, Q = s.base(f0); g = {k: key(pace(t), *v) for k, v in MOVES1[mv].items()}; on = float(g['on'][0]); R, X = s.fk(T, Q); c = X[s.cam]; shake = (np.sin(t * 93) * .16 + np.sin(t * 61) * .13) * sm(HIT, HIT + .04, t) * (1 - sm(.34, .46, t))
        for arm, k, S, pole in ((s.R_, 'rh', 'R', (1, -.3, -1)), (s.L, 'lh', 'L', g['pole'])):
            R, X = s.fk(T, Q); P = X[arm[2]] * (1 - on) + (c + g[k]) * on + shake * 1.4; d = P - X[arm[0]]; l = np.linalg.norm(X[arm[1]] - X[arm[0]]) + np.linalg.norm(X[arm[2]] - X[arm[1]]); far = max(0, np.linalg.norm(d) - .97 * l)      # (what the arm lacks the shoulder gives)
            if far > 0: p = s.P[arm[0]]; T[arm[0]] = T[arm[0]] + R[p].T @ (unit(d) * far); R, X = s.fk(T, Q)
            s.reach(T, Q, *arm, P, np.asarray(pole, float) * on + (1 - on) * unit(X[arm[1]] - (X[arm[0]] + X[arm[2]]) / 2))
        R, _ = s.fk(T, Q); s.turn(T, Q, s.R_[2], between(R[s.wp] @ np.array([0, 1., 0]), g['blade'], on)); s.hand(T, Q, s.L[2], 'L', g['lf'], g['lp'], on)
        s.fingers(T, Q, float(np.clip(g['open'][0], 0, 1.15)) * on); return T, Q


def hkx(out=W / 'Data/Meshes/actors/character'):
    """the game's files: Skyrim's short shout pose (a power's) and its longer ones, first and third person, for two hands and bare ones"""
    from write import write_hkx
    n = 0
    for rig, pre in ((Body(), ''), (Arms(), '_1stperson/')):
        for mv, folder in (('cast', 'The Roar'), ('raise_', 'The Howl')):
            d = out / pre / 'animations/OpenAnimationReplacer/CurseOfAlduin' / folder; d.mkdir(parents=True, exist_ok=True); fr = 21; ps = [rig.at(mv, min(i / 30, LEN)) for i in range(fr)]; Tt = np.array([p[0] for p in ps]); Qq = np.array([p[1] for p in ps])
            for k in range(1, fr): f = (Qq[k] * Qq[k - 1]).sum(-1) < 0; Qq[k][f] *= -1
            tr = []
            for b in range(len(rig.B)):
                sc = np.asarray(rig.idle['tracks'][b][2], float)[:1]; tp, tq = Tt[:, b], Qq[:, b]; tr.append((tp[:1] if np.ptp(tp, 0).max() < 1e-4 else tp, tq, np.repeat(sc, 1, 0)))
            tr = [(np.repeat(p, fr, 0) if len(p) == 1 else p, q, np.repeat(c, fr, 0)) for p, q, c in tr]
            for nm in ('1hm_shout_exhale', '1hm_shout_exhale_medium', '1hm_shout_exhale_long', 'mt_shout_exhale', 'mt_shout_exhale_medium', 'mt_shout_exhale_long'): write_hkx(d / f'{nm}.hkx', tr, LEN); n += 1
            pf = Packfile((d / '1hm_shout_exhale.hkx').read_bytes()); a = decode(pf, pf.obj_of('hkaSplineCompressedAnimation')[0]); e = max(np.abs(np.abs((np.asarray(t[1], float) * Qq[:, b]).sum(-1)) - 1).max() for b, t in enumerate(a['tracks']) if len(t[1]) == fr); print(folder, pre or 'third', 'frames', a['frames'], 'worst turn error', float(e))
    # only while one of the six is on the shout button (Open Animation Replacer, over the shout poses he has installed)
    R = json.loads((ROOT / 'sheets/coffer_spells.json').read_text()); R = R if isinstance(R, list) else R['rows']; ids = {x['name']: x['formId'] for x in R if x['id'].startswith('spellsword_touch_')}
    for pre in ('', '_1stperson/'):
        b = out / pre / 'animations/OpenAnimationReplacer/CurseOfAlduin'; (b / 'config.json').write_text(json.dumps(dict(name='The Curse of Alduin', author='Noah', description="The Doomcaller's yells"), indent=2))
        for folder, who in (('The Roar', ('Creeping Dark', 'Black Wings', 'Raven Storm')), ('The Howl', ('Nightfall', 'Maw', 'Shadow Twin'))):
            (b / folder / 'config.json').write_text(json.dumps(dict(name=folder, description=', '.join(who), priority=90000000, conditions=[dict(condition='OR', requiredVersion='1.0.0.0', Conditions=[dict(condition='IsEquippedPower', requiredVersion='1.0.0.0', Power=dict(pluginName='CurseOfAlduin.esp', formID=ids[w].lstrip('0').lower())) for w in who])]), indent=2))
    print(n, 'files')


if __name__ == '__main__':
    if sys.argv[1] == 'hkx': hkx(); sys.exit()
    import shoutcastview as V; V.main(sys.argv[1:])
