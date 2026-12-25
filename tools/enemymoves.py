"""the Risen's moves, each from a real person's (100STYLE by Mason, Starke, Komura - CC BY 4.0; CMU mocap.cs.cmu.edu), made the dead's. make(actor, name) -> Play"""
import numpy as np, enemymocap as E
from enemymocap import HZ, loop, layer, bend, limp, join, warp, roll, ARMS, Play, sm
def base(a, name):
    if name == 'lurch': q = loop(a.seq('120_22.bvh', 1.6, 9.6), 2.6, 5.); return bend(q, (3, 5, 4), 3, 0, 0, .4, loll=(4, 7), seed=3, hroll=8)
    if name == 'stagger': q = loop(a.seq('Drunk_FW.npz', 8, 30), 2.6, 4.6); return bend(q, (5, 9, 9), 10, -3, 0, .25, 1.5, loll=(4, 6), seed=5, hroll=-10)
    if name == 'reach': q = loop(a.seq('Zombie_FW.npz', 6, 40), 2.6, 4.8); return bend(q, (2, 5, 6), 14, 3, 0, .1, loll=(4, 6), seed=8, hroll=9)
    if name == 'drag':
        q = loop(a.seq('DragRightLeg_FW.npz', 20, 50), 2.4, 4.6); r = loop(a.seq('Zombie_FW.npz', 40, 70), 2.4, 4.6); r = warp(r, [(0, 0), (q.T / HZ, r.T / HZ - .02)]); r.Q = r.Q[:q.T]; q = layer(q, E.Seq(r.Q, r.root[:q.T]), ARMS('L'), .85); return bend(q, (4, 9, 9), 8, 6, -4, .3, 1., loll=(4, 6), seed=11, hroll=12)
    if name == 'jog': q = loop(a.seq('Drunk_FR.npz', 3, 40, 1.12), 1.4, 3.); return bend(q, (2, 6, 8), 18, 0, 0, .3, loll=(4, 6), seed=6, hroll=7)
    if name == 'sprint': q = loop(a.seq('WildArms_FR.npz', 3, 40, 1.3), 1., 2.4); return bend(q, (8, 9, 7), 24, 0, 0, .25, 2., loll=(3, 5), seed=7, hroll=4)
    if name == 'charge': q = loop(a.seq('Angry_FR.npz', 3, 30, 1.18), 1., 2.4); return bend(q, (3, 6, 8), 20, 0, 0, .1, 1., loll=(3, 4), seed=9)
LOOPS = dict(lurch=dict(curl=(24, 30), flex=(30, 34)), stagger=dict(curl=(18, 26), flex=(22, 26)), reach=dict(curl=(26, 20), flex=(30, 26)), drag=dict(curl=(22, 34), flex=(24, 34)), jog=dict(curl=(26, 30), flex=(24, 24), stride=1.25, v0=60), sprint=dict(curl=(16, 16), flex=(8, 8), stride=1.4, v0=80), charge=dict(curl=(30, 30), flex=(22, 22), stride=1.35, v0=80))
JAW = lambda T, m, a, s: np.clip(m + a * E.noise(T, .5, s, True) + 3 * E.noise(T, 1.6, s + 1, True), 3, 40)
def track(T, base_, keys):
    """a value over the move: rest, then keys [(seconds, value)...]"""
    from scipy.interpolate import PchipInterpolator
    k = [(-1, base_), (0, base_)] + keys + [(max(T / HZ, keys[-1][0] + .1) + 1, base_)]; k = np.array(sorted(k), float); return PchipInterpolator(k[:, 0], k[:, 1])(np.arange(T) / HZ)
def attack(a, name):
    """walks or runs in, strikes in stride, goes on. -> (Seq, moment of the blow, claws, jaw, plant speed)"""
    if name == 'swipe':          # the right hand over the top, mid-step
        w = base(a, 'stagger'); s = E.straight(a.seq('WildArms_FW.npz', 9.55, 11.2)); s = warp(s, [(0, 0), (.30, .55), (.50, .93), (.72, 1.10), (1.15, 1.6)]); s = bend(s, (6, 9, 8), 14, -3, 0, .15, 2., loll=(2, 3), seed=4, close=False); u = np.arange(s.T) / HZ
        s = layer(s, roll(w, s.T, 60), ARMS('L'), .65); m = .95; q = join(roll(w, int((m + .22) * HZ)), s, .22); q = join(q, roll(w, int(1.7 * HZ), 200), .4); hit = m + .52
    if name == 'thrash':         # right, left, right: standing on you
        w = base(a, 'lurch'); s = E.straight(a.seq('WildArms_FW.npz', 9.70, 12.6)); s = warp(s, [(0, 0), (.34, .46), (.52, .80), (.74, 1.14), (.92, 1.47), (1.14, 1.88), (1.32, 2.28), (1.70, 2.85)]); s = bend(s, (10, 12, 10), 24, 0, 0, .12, 3., loll=(3, 4), seed=6, close=False); m = .9; q = join(roll(w, int((m + .24) * HZ)), s, .24); q = join(q, roll(w, int(1.6 * HZ), 90), .4); hit = m + .55
    if name == 'slam':           # both hands, from over the head
        w = base(a, 'reach'); s = a.seq('79_01.bvh', 2.30, 3.75); s = warp(s, [(0, 0), (.42, .48), (.58, .62), (.74, .80), (.92, .92), (1.15, 1.35)]); s = bend(s, (6, 10, 10), 16, 0, 0, .2, 2., loll=(2, 3), seed=2, close=False); m = 1.1; q = join(roll(w, int((m + .3) * HZ)), s, .3); q = join(q, roll(w, int(1.7 * HZ), 100), .5); hit = m + .72
    if name == 'lunge':          # out of the sprint: throws himself at you behind one arm
        w = base(a, 'sprint'); w.root[:, 1] *= 1.4; w.v *= 1.4; s = E.facing(a.seq('124_01.bvh', 3.36, 4.75), .62); s = warp(s, [(0, 0), (.18, .16), (.34, .36), (.56, .66), (1.10, 1.30)]); s = bend(s, (4, 6, 4), 20, 0, 0, .1, 0., loll=(2, 2), seed=3, close=False); s.root[:, 1] += 40 * sm(np.arange(s.T) / HZ / .45); m = 1.15; q = join(roll(w, int((m + .16) * HZ)), s, .16); g = base(a, 'jog'); g.root[:, 1] *= 1.25; g.v *= 1.25; q = join(q, roll(g, int(1.7 * HZ)), .45); q.root[:, 0] = (q.root[:, 0] - np.interp(np.arange(q.T), [0, (m + .1) * HZ, (m + 1.) * HZ, q.T], [q.root[int(x), 0] for x in (0, (m + .1) * HZ, (m + 1.) * HZ, q.T - 1)])); hit = m + .36
    if name == 'clawrun': w = base(a, 'sprint'); return roll(w, 400), 1., None, None, 80
    T = q.T; L = track(T, 26, [(hit - .4, 14), (hit - .08, 8), (hit + .10, 44), (hit + .4, 34), (hit + .8, 26)] if name != 'swipe' else [(1, 26), (2, 26)]); R = track(T, 26, [(hit - .4, 14), (hit - .08, 6), (hit + .10, 46), (hit + .4, 36), (hit + .8, 26)]); J = track(T, 16, [(hit - .55, 18), (hit - .12, 36), (hit + .08, 40), (hit + .35, 26), (hit + .8, 18)])
    if name == 'thrash': L = track(T, 26, [(hit - .3, 26), (hit + .05, 10), (hit + .38, 6), (hit + .50, 44), (hit + 1., 26)]); R = track(T, 26, [(hit - .4, 30), (hit - .1, 8), (hit + .10, 44), (hit + .5, 12), (hit + .85, 44), (hit + 1.3, 26)]); J = track(T, 16, [(hit - .4, 26), (hit, 38), (hit + .9, 34), (hit + 1.3, 20)])
    return q, hit, np.c_[L, R], J, 45 if name == 'lunge' else 30
ATT = ('swipe', 'thrash', 'slam', 'lunge')
def make(a, name):
    if name in ATT: q, h, cu, jw, v0 = attack(a, name); p = Play(a, limp(q, lag=.06, amt=.5), False, curl=cu, jaw=jw, seed=4, flex=(16, 16), v0=v0); p.hit = h; return p
    if name in LOOPS:
        q = limp(base(a, name), amt=.55 if name in ('sprint', 'charge') else .8); k = dict(LOOPS[name]); return Play(a, q, True, jaw=JAW(q.T, 26 if name in ('sprint', 'charge', 'jog') else 16, 6, len(name)), seed=len(name), **k)
