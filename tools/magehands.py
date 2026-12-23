"""(Noah, Dec 22, 18:57) the Battle-mage's six spells in the hand: "the hand visuals around or in the palm of the players hands should look closer to skyrim casting a calmer
orb of energy or elements around and in the hands". Each a small calm orb of its element cupped between the fingers and the thumb (the magic node, src/Gun.cpp PoseMagicNodes),
its insides turning slowly, a few wisps of it curling round the hand, fine motes; everything hangs under the node "Orb", which the game swells while the cast charges or is held,
empties as the spell leaves and lets gather again (src/DestSpells.inl DestHands).

    python3 tools/magehands.py          CurseOfAlduin\\fx\\hand_<fire|frost|shock|arcane|sun|void>.nif
"""
import numpy as np, sys
import magespells as S, voidlook as V
from voidlook import sysd, f2, tube, WHITE, WISP
FLAME, ICE, FIL = S.FLAME, S.ICE, V.FIL
PI = np.pi


def ball(L, name, tex, col, R, sc, vs=0., us=0., reps=(1, 1), lump=.10, seed=0, al=1., rim=False, blend='add', extra='', sq=(1, 1, 1)):
    """a round body, a little uneven, its skin sliding over it; dense through the middle, gone at its edge (rim: the other way round)"""
    n, m = 17, 28; r = np.random.default_rng(seed); ph = r.uniform(0, 6.28, 5); L.append(f'shape {name} tex={tex} color={f2(col)},1 scale={sc} blend={blend}' + ('' if blend == 'opaque' else ' rim=1' if rim else ' falloff=1') + (f' vscroll={vs}' if vs else '') + (f' uscroll={us}' if us else '') + ' parent=Orb' + extra)
    for i in range(n):
        th = PI * i / (n - 1)
        for k in range(m + 1):
            a = 2 * PI * k / m; d = np.array([np.sin(th) * np.cos(a), np.cos(th), np.sin(th) * np.sin(a)]); q = R * (1 + lump * np.sin(th) * (np.sin(a * 2 + ph[0]) * .5 + np.sin(a * 3 + th * 4 + ph[1]) * .5)); p = d * q * np.array(sq); L += ['v %.3f %.3f %.3f %.4f %.4f 1 1 1 %.3f' % (*p, k / m * reps[0], i / (n - 1) * reps[1], al), 'n %.3f %.3f %.3f' % tuple(d)]
    for i in range(n - 1):
        for k in range(m): a = i * (m + 1) + k; c = a + m + 1; L += [f't {a} {c} {c + 1}', f't {a} {c + 1} {a + 1}']


def curl(r, R0, R1, turns, wob=.35):
    """a line winding round the orb from one side to the other, never the same way twice"""
    n = 34; t = np.linspace(0, 1, n); ax = r.normal(0, 1, 3); ax /= np.linalg.norm(ax); u = np.cross(ax, r.normal(0, 1, 3)); u /= np.linalg.norm(u); w = np.cross(ax, u); a = 2 * PI * turns * t; h = np.interp(t, [0, 1], [-.75, .75]) + wob * .3 * np.sin(t * 7 + r.uniform(0, 6)); R = R0 + (R1 - R0) * t; c = np.sqrt(np.clip(1 - h * h, .05, 1))
    return (u * (np.cos(a) * c)[:, None] + w * (np.sin(a) * c)[:, None] + ax * h[:, None]) * R[:, None]


def wisps(L, name, tex, col, sc, k, r, R0, R1, w, vs, turns=.8, usp=.20, extra=''):
    L.append(f'shape {name} tex={tex} color={f2(col)},1 scale={sc} blend=add falloff=1 vscroll={vs} parent=Orb{extra}'); t = np.linspace(0, 1, 34)
    for i in range(k): C = curl(r, R0, R1 * r.uniform(.85, 1.15), turns * r.uniform(.7, 1.2)); u0 = r.random(); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; tube(L, C, w * r.uniform(.7, 1.2) * np.sin(PI * (.06 + .92 * t)) ** .8, np.sin(PI * (.03 + .94 * t)) ** 1.1, lambda i_, q: (u0 + usp * q, -s[i_] / 24), 7, .25, i)


def arcs(L, r, sets, k, R, w, hot, glow):
    """fine lightning running over the orb, each set on a beat of its own"""
    for q in range(sets):
        A, B = [f'shape Arc{q} tex={WHITE} color={f2(hot)},1 scale=2.2 blend=add parent=Orb pulse={.23 + .11 * q},0.0,1.1'], [f'shape ArcG{q} tex={WHITE} color={f2(glow)},1 scale=.8 blend=add falloff=1 parent=Orb pulse={.23 + .11 * q},0.0,1.1']
        for _ in range(k):
            C = curl(r, R, R, r.uniform(.16, .34), .1)[::2]; C = C + r.normal(0, R * .045, C.shape); n = len(C); t = np.linspace(0, 1, n); f = np.sin(PI * (.08 + .84 * t)) ** .5
            tube(A, C, w * f, f, lambda i_, q_: (.5, .5), 5); tube(B, C, w * 3.4 * f, f * .8, lambda i_, q_: (.5, .5), 6)
        L += A + B


def motes(r, col, R=3.2, rate=9, up=5, size=.045, life=(1.1, .4), hot=2.0): P = r.normal(0, 1, (160, 3)); P = P / np.linalg.norm(P, axis=1, keepdims=True) * r.uniform(R * .5, R, (160, 1)); return sysd('PSYS_mote', 'mote', P, rate, life, (size, size * .35), (3.5, 2), up, col, 1.0, hot, fade=(.25, .5), scale=(1, .4))


def fire(r):
    L = []; ball(L, 'Core', WHITE, (1., .50, .14), 1.7, 1.0, extra=' pulse=1.7,.75,1.1'); ball(L, 'In', FLAME, (1, 1, 1), 2.6, 1.15, .95, 2.6, (1, .55), .14, 1); ball(L, 'Out', FLAME, (1, .92, .80), 3.4, .55, .8, -3.4, (1, .6), .2, 2)
    wisps(L, 'Lick', FLAME, (1, 1, 1), .85, 7, r, 2.7, 4.6, .62, .75, .55); return L, [motes(r, S.HOTC, rate=10, up=9)]
def frost(r):
    L = [f'shape Shard tex={ICE} color=1,1,1,1 scale=1.25 blend=opaque parent=Orb']; it = []
    for k in range(9): v = r.normal(0, 1, 3); v /= np.linalg.norm(v); c = (v * .15, v, r.uniform(1.5, 2.7), r.uniform(.30, .50)); it.append(c); S.crystal(L, *c, r, 5, .5, k=1.1)
    S.shine(L, 'Shard_edge', it, S.ICEC, .45, 'Orb'); ball(L, 'Mist', WISP, S.ICEC, 3.3, .75, 2.4, 4.1, (1, .6), .15, 4)
    wisps(L, 'Breath', WISP, S.ICEC, .8, 6, r, 2.8, 4.8, .60, 1.6, .6); P = r.normal(0, 1.2, (120, 3)); return L, [motes(r, S.ICEP, rate=9, up=-7), sysd('PSYS_cold', 'smoke', P, 6, (1.3, .4), (2.2, .7), (3, 2), -5, (.62, .78, .96), .20, 1.0, fade=(.3, .55), scale=(.5, 1.7))]
def shock(r):
    L = []; ball(L, 'Core', WHITE, (.36, .54, 1.), 1.1, .6, extra=' pulse=.41,.6,1.15'); ball(L, 'In', FIL, S.BOLTC, 2.8, 1.0, 1.1, 2.1, (1, .6), .12, 1); arcs(L, r, 4, 3, 2.9, .055, S.BOLTP, S.BOLTC); wisps(L, 'Haze', WISP, S.BOLTC, .5, 4, r, 2.8, 4.2, .5, 1.3, .5)
    return L, [motes(r, S.BOLTC, rate=8, up=2)]
def arcane(r):
    L = []; ball(L, 'Core', WHITE, V.ARC, 1.4, .95, extra=' pulse=2.1,.75,1.1'); ball(L, 'In', FIL, V.ARC, 2.6, 1.3, 1.9, 2.7, (1, .6), .10, 1); ball(L, 'Out', WISP, V.ARC, 3.3, .6, 2.6, -4.2, (1, .6), .12, 2); wisps(L, 'Thread', FIL, V.ARCP, 1.0, 6, r, 2.8, 4.5, .34, 1.1, .95)
    return L, [motes(r, V.ARCP, rate=9, up=3)]
def sun(r):
    L = []; ball(L, 'Core', WHITE, S.SUNP, 1.5, .55, extra=' pulse=2.4,.85,1.1'); ball(L, 'In', FLAME, (1., .86, .58), 2.7, 1.35, 1.6, 3.3, (1, .5), .14, 1); ball(L, 'Halo', WISP, S.SUNC, 3.6, .5, 2.6, -5.1, (1, .5), .06, 2); wisps(L, 'Crown', FLAME, (1., .88, .62), .8, 7, r, 2.7, 4.3, .36, 1.4, .45)
    return L, [motes(r, S.SUNC, rate=10, up=6)]
def void(r):
    L = []; ball(L, 'Dark', WHITE, (.012, .008, .02), 2.0, 1.0, lump=.05, seed=1, blend='opaque'); ball(L, 'Rim', WHITE, (.46, .16, 1.), 2.25, .55, lump=.05, seed=1, rim=True); ball(L, 'Skin', FIL, (.50, .17, 1.), 2.8, .7, -1.7, 2.6, (1, .6), .12, 3); wisps(L, 'Fall', WISP, (.50, .16, 1.), .85, 7, r, 4.8, 2.3, .48, -1.2, .8)
    return L, [motes(r, V.VPALE, R=4.2, rate=9, up=0)]


if __name__ == '__main__':
    for i, f in enumerate((fire, frost, shock, arcane, sun, void)):
        if len(sys.argv) > 1 and f.__name__ not in sys.argv[1:]: continue
        L, sy = f(np.random.default_rng(700 + i)); n = f'hand_{f.__name__}'; V.fx(n, L, [('Orb', 0, 0, 0)]); V.graft(n, sy)
