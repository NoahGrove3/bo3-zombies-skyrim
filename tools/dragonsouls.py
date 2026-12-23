"""dragonsouls.py - the Dragonborn Cloak (Noah, Dec 22, 19:30: "A but make it subtle so it's not too distracting while fighting" - dragon souls: calm streams of gold and white soul
light drifting off your shoulders), in place of the fire-embers. Five thin streams, each a round body of light made of ten short lengths that fade into one another: the game
(src/Gun.cpp TickLightOrb) flies each length's middle along the stream, so they bend, drift and trail behind you as you move.
    fx/dragonsouls.nif : nodes S<stream>_<length>, each a length lying along +y, 1 unit = half its own reach
    python3 tools/dragonsouls.py make | preview"""
import sys, numpy as np
from voidlook import tube, fx, f2, FIL, WISP, WHITE
GOLD, PALE = (1., .62, .20), (1., .90, .68)
NS, NL, STEP, KEEP = 5, 10, .17, .84                     # streams, lengths in each, seconds of drift between two of them
HEAD = [(-18, -5, 107), (18, -5, 107), (-11, -11, 99), (11, -11, 99), (-1, -12, 88)]     # where each leaves you
LEN = 7.                                      # a length's own reach either way in the model
def prof(u): return np.clip(u * 5, 0, 1) * np.clip((1 - u) * 1.6, 0, 1) ** 1.2
def make():
    L = []; nodes = []; t = np.linspace(-1, 1, 9)
    for s in range(NS):
        for i in range(NL):
            nodes.append((f'S{s}_{i}', 0, 0, 0)); C = np.c_[t * 0, t * LEN, t * 0]; u = (i + .5 + t) / NL; al = (1 - np.abs(t)) * prof(np.clip(u, 0, 1)); w = .7 + 1.7 * np.clip(u, 0, 1) ** .8; v = lambda i_, q: (i + t[i_]) * .16
            for nm, tx, col, sc, r, vs, ph in (('soul', FIL, GOLD, .50, 1., .30, 0), ('veil', WISP, GOLD, .07, 2.3, .22, .4), ('heart', FIL, PALE, .62, .40, .38, .7)):
                L.append(f'shape {nm}{s}_{i} tex={tx} color={f2(col)},1 scale={sc} blend=add falloff=1 vscroll={vs} parent=S{s}_{i}'); tube(L, C, w * r, al, lambda i_, q: (ph + .19 * s + .5 * q, v(i_, q)), 8, frame=[1., 0, 0])
    fx('dragonsouls', L, nodes)
class Souls:
    """the same drift src/Gun.cpp keeps: each stream a line of points let go from the shoulder one after another, each rising, swaying, and keeping most of your own movement (KEEP), so running only lays them back a little"""
    def __init__(s): s.p = None; s.t = 0.
    def step(s, heads, dt):
        heads = np.asarray(heads, float); s.t += dt; n = int(NL * STEP / .034) + 2
        if s.p is None: s.p = np.repeat(heads[:, None], n, 1); s.age = np.arange(n) * .034; s.acc = 0.; s.last = heads.copy(); s.warm = True
        mv = heads - s.last; s.last = heads.copy(); k = np.arange(NS)[:, None]; a = s.age[None]
        ph = s.t * .9 + k * 1.7 - a * 2.6; out = np.sign(np.array(HEAD)[:, 0])[:, None] * 7
        v = np.stack([out * np.exp(-a * 1.3) + 15 * np.sin(ph), -20 * np.exp(-a * .8) + 9 * np.cos(ph * 1.3 + 1), 11 + 10 * np.sin(ph * .8 + 2)], -1)
        s.p += v * dt + mv[:, None] * KEEP; s.age += dt; s.acc += dt
        if s.acc >= .034: s.acc -= .034; s.p = np.roll(s.p, 1, 1); s.p[:, 0] = heads; s.age = np.roll(s.age, 1); s.age[0] = s.acc
        s.p[:, 0] += (heads - s.p[:, 0]) * (s.age[0] < .02)
    def nodes(s):
        o = {}
        for j in range(NS):
            A = np.r_[0, s.age + 1e-4]; P = np.r_[s.last[j][None], s.p[j]]; at = lambda a: np.array([np.interp(a, A, P[:, k]) for k in range(3)])
            for i in range(NL):
                c, a, b = at((i + .5) * STEP), at(max(0, i - .5) * STEP), at((i + 1.5) * STEP); d = b - a; l = np.linalg.norm(d); d = d / l if l > .01 else np.array([0, 0, 1.]); x = np.cross(d, [.1, .3, 1]); x /= np.linalg.norm(x) + 1e-6; z = np.cross(x, d); M = np.eye(4); M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, d * l / 2 / LEN, z, c; o[f'S{j}_{i}'] = M
        return o
def preview():
    import doomshouts as D; import bodypose as B
    R = D.Run('souls'); G = R.G; M_ = G.Model('dragonsouls'); S = Souls(); st = dict(x=0., v=0.); sc = G.Scene((0, 0, 0), (0, 1, 0), 36)
    def speed(t): return 0 if t < 3.2 else 330 * np.clip((t - 3.2) / .5, 0, 1) if t < 6.4 else 330 * np.clip(1 - (t - 6.4) / .45, 0, 1)
    def step(t, dt):
        st['x'] += speed(t) * dt; b = 1.2 * np.sin(t * 1.6) + abs(np.sin(t * 8.5)) * 4 * speed(t) / 330; S.step(np.array(HEAD) + [0, st['x'], b], dt)
    def draw(t, so, fx_, li, sh):
        g = speed(t) / 330; w = t * 8.5; a = np.sin(w) * 42 * g; kn = lambda q: -18 * g - 48 * g * max(0, np.sin(q)); sw = np.sin(w)
        P = {'NPC R Thigh [RThg]': (a - 3, 0, -5), 'NPC L Thigh [LThg]': (-a + 3, 0, 5), 'NPC R Calf [RClf]': (kn(w + 2.2), 0, 0), 'NPC L Calf [LClf]': (kn(w + 2.2 + np.pi), 0, 0), 'NPC Spine1 [Spn1]': (-7 * g, 0, 3 * sw * g)}
        SK, GG = B.pose(P, {'R': np.array([24., 3 - 16 * sw * g, 66 + 5 * g]), 'L': np.array([-24., 3 + 16 * sw * g, 66 + 5 * g])}, (0, 0, -5), np.array([0, 1., 0])); T = G.trs((0, st['x'], 1.2 * np.sin(t * 1.6) * .3 + abs(sw) * 4 * g))
        so.extend([(va, tx, ti, T, ro, R.cloth[1]) for va, tx, ti, _, ro in D.lit_body(R, SK)]); sh.append((0, st['x'], 32, .75)); fx_.append((M_, np.eye(4), t, 1., S.nodes())); li.append((np.array([0, st['x'] - 10, 105]), np.array([1., .62, .25]) * 1.5)); li.append((np.array([0, st['x'] + 40, 70]), np.array([1., .7, .4]) * .8))
        an = np.interp(t, [0, 3.2, 4.4, 6.4, 8.6], [-2.35, -1.75, -1.15, -1.0, -2.1]); foc = np.array([0, st['x'] - 14 * g, 92.]); r = np.interp(t, [0, 3, 4.2, 6.4, 8], [235, 235, 300, 300, 215]); sc.look(foc + [r * np.cos(an), r * np.sin(an), 34.], foc)
    R.start(sc, 0., 3); [step(-2 + k * .02, .02) for k in range(100)]; R.play('The Dragonborn Cloak - dragon souls', 'calm streams of soul light off your shoulders', 1, 8.8, step, draw); R.reel.end()
if __name__ == '__main__': [globals()[a]() for a in sys.argv[1:]]
