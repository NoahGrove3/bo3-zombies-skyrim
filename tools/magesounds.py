"""(Dec 22) the Battle-mage's remade spells: ElevenLabs takes (build/voidsfx, flow HSoIX9T98FO1zEvUOEed) layered and finished the way tools/voidsounds.py does -> assets/sound/v2/28_Dec22/fire_*"""
import sys, numpy as np, voidsounds as V, doomsounds as D
from voidsounds import raw, trim, hp, lay, slow, done, SR
cut, rise, A, B, deep = D.cut, D.rise, D.A, D.B, D.deep; slam = trim(raw('long_slam_a'), .12)
def loop(a, s, n, x=.4):   # (a seamless piece: its end crossed into its start)
    a = a[int(s * SR):int((s + n + x) * SR)]; k = int(x * SR); f = np.linspace(0, np.pi / 2, k); o = a[:-k].copy(); o[:k] = o[:k] * np.sin(f) + a[-k:] * np.cos(f); return o
def fire():
    done('fire_cast_1', lay((rise(cut('fire_cast_a', .37, 1.5), .012), 1, 0), (slow(deep, .9), .35, .02)), 2.0, -16); done('fire_cast_2', lay((rise(cut('fire_cast_b', .20, 1.6), .02), 1, 0), (slow(deep, .85), .35, .05)), 2.0, -16)
    done('fire_fly', rise(lay((cut('fire_fly_b', .50, 1.6), 1, 0), (cut('fire_fly_a', .75, 1.6), .8, .05)), .05), 1.6, -21)
    for k, n, c in ((1, 'a', A), (2, 'b', B)): done(f'fire_blast_{k}', lay((trim(raw(f'fire_blast_{n}'), .15)[:5 * SR], 1, 0), (c, .45, 0), (slam, .55, 0), (slow(deep, .62), .75, .01)), 2.6, -12)
    done('fire_loop', loop(raw('fire_loop_a'), 6, 6), 1.2, loop=True)
if __name__ == '__main__': [globals()[n]() for n in sys.argv[1:]]
