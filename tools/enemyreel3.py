"""the Risen's third reel: real people's movement. TEX=1024 PYTHONPATH=tools:tools/hkx MALLOC_ARENA_MAX=2 python3 tools/enemyreel3.py <shot,..> [still t1,t2..]"""
import sys, numpy as np, enemyreel as R, enemystage as ST, enemymocap as E, enemymoves as MV
from enemyreel import Dead, view, run, FF, sm
mv = lambda n: lambda rig: MV.make(E.Actor(rig), n)
def coming(name, who, cap, sub, secs, cam, dur=None):
    """they really come at you over the ground: who = [(man, move, x, where he is at the end, start second)]"""
    def go(st):
        D = [Dead(w, mv(m), (x, 0, 0), t0) for w, m, x, y1, t0 in who]; Y = [y1 for *_, y1, _ in who]; fl = ST.Floor(); ST.lights([]); FF.roll(fl.S, 0)
        def draw(i, real):
            t = i / 60; S = []
            for d, y1 in zip(D, Y): d.off[1] = y1 - (d.fn.y(secs + d.t0) - d.fn.y(t + d.t0)); S = S + d.at(t)
            return view(S + fl.shapes(), cam(t)) if real else None
        run(name, int(secs * 60), draw, st, cap, sub)
    return go
def side(name, who, move, cap, sub, secs, yaw=(62, 96), dist=330, t0=0.):
    def go(st):
        d = Dead(who, mv(move), (0, 0, 0), t0); fl = ST.Floor(); ST.lights([])
        def draw(i, real): t = i / 60; S = d.at(t); FF.roll(fl.S, d.fn.y(t + t0)); u = sm(t / secs); return view(S + fl.shapes(), dict(yaw=yaw[0] + (yaw[1] - yaw[0]) * u, at=(0, 8, 65), dist=dist, fov=27, pitch=3.5)) if real else None
        run(name, int(secs * 60), draw, st, cap, sub)
    return go
def strike(name, who, move, cap, sub, a, b, slow=.32, reach=74., yaw=58):
    """from the side; from your eyes; then the blow slowed down"""
    def go(st):
        d = Dead(who, mv(move)); p = d.fn; h = p.hit; fl = ST.Floor(); ST.lights([]); T1 = b - a; T2 = T1 + (h - a) + .62; T3 = T2 + (.95 / slow)
        def draw(i, real):
            t = i / 60
            if t < T1: q = a + t; d.off[:] = 0; S = d.at(q); FF.roll(fl.S, p.y(q)); cam = dict(yaw=yaw, at=(0, 14, 66), dist=335, fov=27, pitch=3.5)
            elif t < T2: q = a + t - T1; d.off[1] = p.y(q) - p.y(h); S = d.at(q); FF.roll(fl.S, 0); k = max(q - h, 0); j = 3. * np.exp(-k * 9) * np.sin(k * 60) if k else 0; cam = dict(yaw=2, at=(j, 20, 100 + j), dist=8 + reach, fov=66, pitch=2 + j)
            else: q = h - .42 + (t - T2) * slow; d.off[:] = 0; S = d.at(q, slow / 60); FF.roll(fl.S, p.y(q)); cam = dict(yaw=yaw - 22 - 10 * (t - T2) / (T3 - T2), at=(0, 18, 84), dist=265, fov=27, pitch=4)
            return view(S + fl.shapes(), cam) if real else None
        run(name, int(T3 * 60), draw, st, cap, sub)
    return go
SHOTS = dict(
    pack=coming('pack', [('farmer', 'lurch', -46, 30, 0.), ('guard', 'stagger', 6, 62, .7), ('miner', 'drag', 58, 10, 1.4)], 'The Risen walk', 'three people, three ways of walking', 5.6, lambda t: dict(yaw=9 - 6 * t / 5.6, at=(4, -10, 66), dist=330, fov=29, pitch=4)),
    lurch=side('lurch', 'farmer', 'lurch', 'The lurch', '', 3.4), stagger=side('stagger', 'guard', 'stagger', 'The stagger', '', 3.2, (100, 60)), drag=side('drag', 'miner', 'drag', 'The dead leg', '', 3.6, (50, 92)), reach=side('reach', 'guard', 'reach', 'The reach', '', 3.0, (75, 40)),
    jog=side('jog', 'farmer', 'jog', 'The run', '', 2.6, (66, 98)), sprint=side('sprint', 'miner', 'sprint', 'The sprint', '', 3.0, (96, 56)),
    rush=coming('rush', [('miner', 'sprint', -62, 40, 0.), ('guard', 'charge', 58, 66, .3), ('farmer', 'jog', 0, -30, .5)], 'Later nights', 'they all run', 2.7, lambda t: dict(yaw=-4 + 4 * t / 2.7, at=(0, 0, 72), dist=330, fov=30, pitch=4)),
    swipe=strike('swipe', 'guard', 'swipe', 'Swipe', 'thrown mid-step', .35, 2.6), thrash=strike('thrash', 'farmer', 'thrash', 'Thrash', 'three blows, one after another', .4, 3.2, slow=.5), slam=strike('slam', 'miner', 'slam', 'Slam', 'both hands, over the head', .6, 2.8), lunge=strike('lunge', 'miner', 'lunge', 'Lunge', 'out of the sprint', .35, 2.7, reach=95.))
if __name__ == '__main__':
    st = [float(x) for x in sys.argv[3].split(',')] if len(sys.argv) > 3 else None
    for s in sys.argv[1].split(','): SHOTS[s](st)
