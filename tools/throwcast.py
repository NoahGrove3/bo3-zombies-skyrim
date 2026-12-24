"""(Noah, Dec 24, 17:06: "make sure all of the weapons in my mod are built for how they are intended ... Azura's fallen star and Hagraven's fetish both are throwable weapons so they need throwing animations for
first and third person same goes for the throwing animation for the spectral spear") real thrown-weapon animations, whole arms and torso, made on Skyrim's own skeletons from its one-handed stance:

  spear   the Spectral Javelin: (18:00: "it looks like it's throwing the weapon with the bottom facing forward instead of the blade going first") its blade leading from the first moment to the last, the hand turning round the shaft to the overhand hold (the wrist straight, the palm to your head), drawn back, held, whipped over, followed through
  catch   ...and caught out of the air as it comes home, the arm giving with it
  star    Azura's Fallen Star: over the shoulder like a throwing axe, let go end over end
  fetish  Hagraven's Fetish: slung sidearm, flat and spinning, off the whole turn of the body

    python3 tools/throwcast.py pose <move> <t,..> [yaw,..] | reel | bake      (bake -> src/ThrowAnims.h: every turn the game lays on the body is one of these, src/Gun.cpp PoseClip)
places: from between the shoulders (third person) or from the eye (first): x right, y ahead, z up; seconds from the button, the throw's own beats those of src/Gun.cpp (kJavBack, kJavRelease, kThrowRelease ...)"""
import sys, pathlib, numpy as np, cv2, os, subprocess
import shoutcast as SC
from shoutcast import W, ROOT, sm, unit, qm, mq, aa, between, slerp, key
UP = np.array([0, 0, 1.])
LEN = dict(spear=1.15, catch=.55, star=.95, fetish=.95); REL = dict(spear=.44, star=.46, fetish=.46); HOLD = .32
# rh: the hand; th: where its thumb side points; pn: where its palm faces; pt: the weapon's point; own: 1 the point held along pt whatever the hand does; pole: the elbow; flip: turned over in the fingers
A3 = dict(
  spear=dict(on=[(0, 0), (.10, 1), (.86, 1), (1.15, 0)], rh=[(0, (20, -10, -22)), (.13, (25, -8, -6)), (.32, (17, -13, 11)), (.38, (16, 2, 19)), (.44, (11, 30, 18)), (.54, (2, 37, -4)), (.68, (-9, 26, -25)), (.86, (0, 14, -26)), (1.15, (20, -10, -22))],
    th=[(0, (0, .9, .4)), (.05, (0, .85, .5)), (.15, (.25, .05, .97)), (.25, (.15, -.98, .15)), (.38, (.1, -.98, .1)), (.44, (-.5, -.6, .6)), (.54, (-.8, .2, .5)), (.86, (-.4, .8, .4)), (1.15, (0, .9, .4))],
    pn=[(0, (-1, 0, 0)), (.12, (-.9, .3, 0)), (.32, (-.92, .1, .38)), (.38, (-.85, .3, .1)), (.44, (-.3, .3, -.9)), (.54, (-.3, -.4, -.85)), (.86, (-.9, 0, -.3)), (1.15, (-1, 0, 0))],
    pt=[(0, (0, .88, .47)), (.10, (0, .92, .36)), (.24, (0, 1, .13)), (.36, (0, 1, .08)), (.44, (0, 1, .02)), (.60, (0, .8, -.5)), (1.15, (0, .88, .47))], own=[(0, 0), (.05, 1), (.60, 1), (.80, 0), (1.15, 0)], flip=[(0, 0), (1.15, 0)],
    pole=[(0, (.6, -.9, -.6)), (.32, (1, -.35, -.55)), (.38, (1, .1, -.1)), (.44, (.8, -.1, -.6)), (.60, (.9, .1, -.4)), (1.15, (.6, -.9, -.6))], lh=[(0, (-10, 27, -32)), (.16, (-12, 32, -6)), (.32, (-10, 36, 8)), (.40, (-16, 28, -4)), (.52, (-30, -4, -20)), (.72, (-27, -8, -28)), (1.15, (-10, 27, -32))],
    twist=[(0, 0), (.32, -30), (.38, -8), (.46, 26), (.60, 34), (1.15, 0)], lean=[(0, 0), (.32, 13), (.40, 0), (.50, -20), (.64, -23), (1.15, 0)], open=[(0, 0), (.05, 0), (.12, .34), (.20, .34), (.27, 0), (.42, .03), (.455, 1), (.62, .8), (.80, 0), (1.15, 0)]),
  catch=dict(on=[(0, 0), (.12, 1), (.38, 1), (.55, 0)], rh=[(0, (20, -10, -22)), (.13, (20, 30, 12)), (.17, (21, 27, 11)), (.27, (24, -2, 2)), (.38, (23, -6, -12)), (.55, (20, -10, -22))],
    th=[(0, (0, .9, .4)), (.13, (.1, .25, 1)), (.27, (.1, .6, .8)), (.55, (0, .9, .4))], pn=[(0, (-1, 0, 0)), (.13, (-.35, .93, -.1)), (.22, (-.8, .5, 0)), (.55, (-1, 0, 0))], pt=[(0, (0, .88, .47)), (.55, (0, .88, .47))], own=[(0, 0), (.55, 0)], flip=[(0, 0), (.55, 0)],
    pole=[(0, (.6, -.9, -.6)), (.13, (.9, -.2, -.8)), (.55, (.6, -.9, -.6))], lh=[(0, (-10, 27, -32)), (.2, (-14, 22, -24)), (.55, (-10, 27, -32))], twist=[(0, 0), (.13, 14), (.26, -20), (.55, 0)], lean=[(0, 0), (.13, -5), (.26, 9), (.55, 0)], open=[(0, 0), (.10, 1), (.145, 1), (.175, 0), (.55, 0)]),
  star=dict(on=[(0, 0), (.09, 1), (.70, 1), (.95, 0)], rh=[(0, (20, -10, -22)), (.12, (26, 4, -4)), (.28, (18, -12, 15)), (.36, (16, -6, 22)), (.46, (9, 34, 13)), (.56, (0, 38, -8)), (.70, (-12, 25, -26)), (.95, (20, -10, -22))],
    th=[(0, (0, .9, .4)), (.12, (.1, .3, .95)), (.28, (0, -.62, .78)), (.38, (0, -.55, .83)), (.46, (-.1, .72, .69)), (.56, (-.3, .9, -.3)), (.70, (-.5, .3, -.8)), (.95, (0, .9, .4))], pn=[(0, (-1, 0, 0)), (.28, (-.95, .2, .2)), (.46, (-.95, 0, -.3)), (.70, (-.6, -.6, .5)), (.95, (-1, 0, 0))],
    pt=[(0, (0, .88, .47)), (.95, (0, .88, .47))], own=[(0, 0), (.95, 0)], flip=[(0, 0), (.95, 0)], pole=[(0, (.6, -.9, -.6)), (.28, (1, .1, -.35)), (.46, (.9, 0, -.6)), (.95, (.6, -.9, -.6))],
    lh=[(0, (-10, 27, -32)), (.26, (-12, 34, 2)), (.40, (-20, 22, -10)), (.54, (-28, -4, -22)), (.95, (-10, 27, -32))], twist=[(0, 0), (.30, -26), (.46, 20), (.60, 30), (.95, 0)], lean=[(0, 0), (.30, 10), (.46, -13), (.60, -20), (.95, 0)], open=[(0, 0), (.42, .05), (.47, 1), (.62, .7), (.80, 0), (.95, 0)]),
  fetish=dict(on=[(0, 0), (.09, 1), (.72, 1), (.95, 0)], rh=[(0, (20, -10, -22)), (.12, (22, 14, -16)), (.30, (30, -20, -7)), (.38, (34, 0, -5)), (.46, (22, 32, 1)), (.56, (-4, 37, 3)), (.70, (-22, 20, 0)), (.95, (20, -10, -22))],
    th=[(0, (0, .9, .4)), (.12, (-.1, .75, .65)), (.30, (.35, -.60, .72)), (.38, (.30, -.25, .92)), (.46, (.05, .74, .67)), (.56, (-.3, .92, -.2)), (.70, (-.8, .4, -.2)), (.95, (0, .9, .4))], pn=[(0, (-1, 0, 0)), (.12, (-.95, -.2, .1)), (.30, (-.80, .45, .40)), (.46, (-.98, .05, .1)), (.70, (-.5, -.6, .6)), (.95, (-1, 0, 0))],
    pt=[(0, (0, .88, .47)), (.95, (0, .88, .47))], own=[(0, 0), (.95, 0)], flip=[(0, 0), (.95, 0)], pole=[(0, (.6, -.9, -.6)), (.30, (.6, -.5, -1)), (.46, (.7, -.4, -.9)), (.95, (.6, -.9, -.6))],
    lh=[(0, (-10, 27, -32)), (.28, (6, 26, -14)), (.44, (-22, 18, -14)), (.60, (-33, -8, -10)), (.95, (-10, 27, -32))], twist=[(0, 0), (.30, -38), (.46, 14), (.62, 40), (.95, 0)], lean=[(0, 0), (.30, -6), (.46, -10), (.62, -12), (.95, 0)], open=[(0, 0), (.42, .05), (.47, 1), (.64, .7), (.80, 0), (.95, 0)]))
# first person: from the eye; only the throwing arm (the other keeps what it holds)
A1 = {k: dict(v) for k, v in A3.items()}
A1['spear'].update(rh=[(0, (17, 31, -23)), (.13, (20, 24, -14)), (.32, (20, 19, 4)), (.38, (21, 25, 9)), (.44, (19, 38, 9)), (.54, (4, 39, -11)), (.68, (-9, 26, -30)), (.86, (4, 22, -32)), (1.15, (17, 31, -23))], pt=[(0, (.19, .48, .86)), (.12, (.06, .85, .52)), (.24, (-.12, 1, .06)), (.36, (-.20, 1, -.02)), (.44, (-.18, 1, -.05)), (.60, (-.1, .8, -.5)), (1.15, (.19, .48, .86))], th=[(0, (.19, .48, .86)), (.05, (.18, .45, .87)), (.15, (.3, -.1, .95)), (.26, (.1, -.99, .05)), (.38, (.1, -.98, .1)), (.44, (-.5, -.6, .6)), (.54, (-.8, .2, .5)), (.86, (-.2, .6, .7)), (1.15, (.19, .48, .86))], pole=[(0, (1, -.4, -.8)), (.32, (1, -.5, -.6)), (.44, (1, -.2, -.6)), (1.15, (1, -.4, -.8))])
A1['catch'].update(rh=[(0, (17, 31, -23)), (.13, (11, 40, -3)), (.17, (12, 36, -4)), (.27, (17, 22, -12)), (.38, (18, 25, -20)), (.55, (17, 31, -23))], th=[(0, (.19, .48, .86)), (.13, (.1, .25, 1)), (.27, (.15, .2, .95)), (.55, (.19, .48, .86))], pole=[(0, (1, -.4, -.8)), (.55, (1, -.4, -.8))])
A1['star'].update(rh=[(0, (17, 31, -23)), (.12, (19, 27, -12)), (.28, (15, 14, 1)), (.36, (14, 16, 5)), (.46, (7, 38, -2)), (.56, (-1, 38, -13)), (.70, (-12, 26, -28)), (.95, (17, 31, -23))], th=[(0, (.19, .48, .86)), (.12, (.1, .2, .97)), (.28, (0, -.50, .86)), (.38, (0, -.42, .9)), (.46, (-.1, .75, .66)), (.56, (-.3, .9, -.3)), (.70, (-.5, .3, -.8)), (.95, (.19, .48, .86))], pole=[(0, (1, -.4, -.8)), (.95, (1, -.4, -.8))])
A1['fetish'].update(rh=[(0, (17, 31, -23)), (.12, (12, 32, -14)), (.30, (27, 15, -9)), (.38, (27, 25, -7)), (.46, (15, 37, -6)), (.56, (-5, 37, -7)), (.70, (-20, 24, -13)), (.95, (17, 31, -23))], th=[(0, (.19, .48, .86)), (.12, (.05, .5, .86)), (.30, (.25, -.35, .90)), (.38, (.2, -.1, .97)), (.46, (.0, .74, .67)), (.56, (-.3, .92, -.2)), (.70, (-.8, .4, -.2)), (.95, (.19, .48, .86))], pole=[(0, (1, -.4, -.8)), (.30, (1, -.7, -.9)), (.95, (1, -.4, -.8))])


class Thrower:
    """one hand's throw, laid on a skeleton (third person whole, first person the arm alone)"""
    def __init__(s, first=False):
        s.first = first
        B = SC.Arms if first else SC.Body; s.r = r = B(); r.idle = SC.load(('_1stperson_' if first else '') + 'animations_1hm_idle.hkx'); s.openq = {r.b('NPC R ' + r.B[i][6:].split(' [')[0] + ' ['): q for i, q in r.openq.items()}; s.B = r.B; s.K = A1 if first else A3
    def __getattr__(s, k): return getattr(s.__dict__['r'], k)
    def at(s, mv, t, f0=0):
        r = s.r; T, Q = r.base(f0); g = {k: key(t, *v) for k, v in s.K[mv].items()}; on = float(g['on'][0]); on = on * on * (3 - 2 * on); a = r.R_; wp = r.wp; R, X = r.fk(T, Q)
        if s.first: c = X[r.cam]
        else:
            for i, w in zip(r.sp, (.25, .35, .4)): r.turn(T, Q, i, aa(UP, g['twist'][0] * w) @ aa((1, 0, 0), g['lean'][0] * w))
            r.turn(T, Q, r.neck, aa(UP, -g['twist'][0] * .4) @ aa((1, 0, 0), -g['lean'][0] * .4)); r.turn(T, Q, r.head, aa(UP, -g['twist'][0] * .45) @ aa((1, 0, 0), -g['lean'][0] * .4)); R, X = r.fk(T, Q); c = (X[r.L[0]] + X[a[0]]) / 2
        P = X[a[2]] * (1 - on) + (c + g['rh']) * on
        if s.first:
            d = P - X[a[0]]; l = np.linalg.norm(X[a[1]] - X[a[0]]) + np.linalg.norm(X[a[2]] - X[a[1]]); far = max(0, np.linalg.norm(d) - .97 * l)
            if far > 0: p = r.P[a[0]]; T[a[0]] = T[a[0]] + R[p].T @ (unit(d) * far)
        mid = lambda R, X, q: unit(X[q[1]] - (X[q[0]] + X[q[2]]) / 2)
        r.reach(T, Q, *a, P, unit(g['pole']) * on + (1 - on) * mid(R, X, a))
        if not s.first: q = r.L; R, X = r.fk(T, Q); r.reach(T, Q, *q, X[q[2]] * (1 - on) + (c + g['lh']) * on, unit((-.8, -.6, -.7)) * on + (1 - on) * mid(R, X, q))
        th = unit(g['th']); pn = np.asarray(g['pn']); pn = unit(pn - th * (pn @ th)); r.hand(T, Q, a[2], 'R', np.cross(pn, th), pn, on)       # (thumb side and palm say how the hand lies)
        # the weapon in it: Skyrim's own grip, turned over in the fingers where the move says so, its point then held on its line
        q0 = Q[wp].copy(); R, X = r.fk(T, Q); f = float(g['flip'][0])
        if abs(f) > .5: n = R[a[2]] @ s.palm0(); r.turn(T, Q, wp, aa(n, f))
        o = float(g['own'][0]) * on
        if o > .001: R, X = r.fk(T, Q); R0 = r.fk(*r.base(f0))[0][wp]; G = between(R0 @ np.array([0, 1., 0]), g['pt'], 1.) @ R0; Q[wp] = slerp(Q[wp], mq(R[r.P[wp]['p'] if isinstance(r.P[wp], dict) else r.P[wp]].T @ G), o)
        k = float(np.clip(g['open'][0], 0, 1)) * on
        for i, q in s.openq.items(): Q[i] = slerp(Q[i], q, k)
        return T, Q
    def palm0(s):                                      # (the palm's own line, in the hand's frame)
        r = s.r; T, Q = r.base(0); R, X = r.fk(T, Q); h = r.R_[2]; f = unit(X[r.b('NPC R Finger20')] - X[h]); th = X[r.b('NPC R Finger10')] - X[r.b('NPC R Finger40')]; n = np.cross(f, th); return R[h].T @ unit(n)
def bake():
    """the moves as the game lays them on (src/Gun.cpp PoseClip): each bone's turn in your own frame (third person: x your right, y ahead, z up; first: the view's), 30 a second, for either hand"""
    M = np.diag([-1., 1, 1]); o = ['// written by tools/throwcast.py bake: the thrown weapons\' animations, both hands, both views', '#pragma once', '#include <cstdint>', 'namespace throwanim', '{']; q16 = lambda q: np.round(q / np.linalg.norm(q) * 32767).astype(int); names = {}
    for first in (True, False):
        s = Thrower(first); r = s.r; a, l = r.R_, r.L; T0 = np.array([x['t'] for x in r.rest], float); Q0 = np.array([x['q'] for x in r.rest], float); RR, _ = r.fk(T0, Q0); cen = [] if first else [*r.sp, r.neck, r.head]; bones = [*cen, *a] if first else [*cen, *a, *l]
        other = {a[0]: l[0], a[1]: l[1], a[2]: l[2], l[0]: a[0], l[1]: a[1], l[2]: a[2]}; S = {b: (M @ RR[other.get(b, b)]).T @ RR[b] for b in bones}; Tb, Qb = r.base(0); Rb, _ = r.fk(Tb, Qb); base = Rb[a[2]].T @ Rb[r.wp]; v = '1' if first else '3'; names[v] = [r.B[b] for b in bones]
        mirror = [r.B[other.get(b, b)] for b in bones]
        for mv in A3:
            n = int(np.ceil(LEN[mv] * 30)) + 1
            for hand in 'RL':
                rot, pos, dl = [], [], []; last = {}
                for f in range(n):
                    T, Q = s.at(mv, min(f / 30, LEN[mv])); R, X = r.fk(T, Q); D = R[a[2]].T @ R[r.wp] @ base.T
                    for b in bones:
                        W_ = R[b] if hand == 'R' else M @ R[b] @ (S[other.get(b, b)] if other.get(b, b) in S else (M @ RR[b]).T @ RR[other[b]]); q = mq(W_); q = -q if b in last and q @ last[b] < 0 else q; last[b] = q; rot.append(q16(q))
                    if hand == 'L': Sh = S[l[2]] if not first else (M @ RR[a[2]]).T @ RR[l[2]]; D = Sh.T @ D @ Sh
                    q = mq(D); q = -q if 'd' in last and q @ last['d'] < 0 else q; last['d'] = q; dl.append(q16(q))
                    if first: p = X[a[0]] - X[r.cam]; pos.append(p * (1 if hand == 'R' else -1, 1, 1))
                o.append(f'inline constexpr std::int16_t k{mv}{v}{hand}[] = {{ ' + ','.join(str(x) for q in rot for x in q) + ' };'); o.append(f'inline constexpr std::int16_t k{mv}{v}{hand}W[] = {{ ' + ','.join(str(x) for q in dl for x in q) + ' };')
                if first: o.append(f'inline constexpr float k{mv}{hand}P[] = {{ ' + ','.join('%.2ff' % x for p in pos for x in p) + ' };')
            if not first: o.append(f'inline constexpr float k{mv}On[] = {{ ' + ','.join('%.3ff' % (lambda e: e * e * (3 - 2 * e))(float(key(min(f / 30, LEN[mv]), *A3[mv]['on'])[0])) for f in range(n)) + ' };'); o.append(f'inline constexpr float k{mv}Open[] = {{ ' + ','.join('%.3ff' % np.clip(float(key(min(f / 30, LEN[mv]), *A3[mv]['open'])[0]), 0, 1) for f in range(n)) + ' };')
    # the fingers let go: each finger bone's own turn, closed as the hand holds and open
    s = Thrower(); r = s.r; o.append('struct Finger { const char* right; const char* left; float open[4]; };'); o.append('inline constexpr Finger kFingers[] = {'); sw = lambda n: n.replace('NPC R ', 'NPC L ').replace('[R', '[L'); [o.append('\t{ "%s", "%s", { %.5ff, %.5ff, %.5ff, %.5ff } },' % (r.B[i], sw(r.B[i]), *(q / np.linalg.norm(q)))) for i, q in s.openq.items()]; o.append('};')
    for v, L in names.items(): o.append(f'inline constexpr const char* kBones{v}R[] = {{ ' + ', '.join(f'"{b}"' for b in L) + ' };'); o.append(f'inline constexpr const char* kBones{v}L[] = {{ ' + ', '.join(f'"{(sw(b) if "NPC R " in b else b.replace("NPC L ", "NPC R ").replace("[L", "[R"))}"' for b in L) + ' };')
    o.append('struct Clip { int frames; float len; const std::int16_t *r3[2], *w3[2], *r1[2], *w1[2]; const float *p1[2], *on, *open; };'); o.append('enum Kind { kSpear, kCatch, kStar, kFetish };'); o.append('inline constexpr Clip kClips[] = {')
    for mv in A3: o.append('\t{ %d, %.3ff, ' % (int(np.ceil(LEN[mv] * 30)) + 1, LEN[mv]) + ', '.join('{ %s, %s }' % (t % (mv, 'R'), t % (mv, 'L')) for t in ('k%s3%s', 'k%s3%sW', 'k%s1%s', 'k%s1%sW', 'k%s%sP')) + f', k{mv}On, k{mv}Open }},')
    o += ['};', '}']; (ROOT / 'src/ThrowAnims.h').write_text('\n'.join(o) + '\n'); print('src/ThrowAnims.h', len('\n'.join(o)) // 1024, 'KB', names)


if __name__ == '__main__':
    if sys.argv[1] == 'bake': bake(); sys.exit()
    import throwview as V; V.main(sys.argv[1:])
