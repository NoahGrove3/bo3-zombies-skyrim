"""(Dec 22) the Doomcaller's sword moves: ElevenLabs takes (build/voidsfx, the voidsounds flow) layered and finished as tools/voidsounds.py does
    python3 tools/doomsounds.py -> assets/sound/v2/28_Dec22"""
import numpy as np, voidsounds as V
from voidsounds import raw, trim, hp, lay, slow, done, SR
V.OUT = V.ROOT / 'assets/sound/v2/28_Dec22'; V.OUT.mkdir(parents=True, exist_ok=True); A, B = trim(raw('crack_a')), trim(raw('crack_b')); cut = lambda n, a, b: raw(n)[int(a * SR):int(b * SR)]; deep = trim(raw('jav_ghost_a'))
def rise(a, s): a = a.copy(); k = int(s * SR); a[:k] *= np.linspace(0, 1, k) ** 1.5; return a
if __name__ == '__main__':
    done('shade_swing_1', lay((rise(cut('shade_swing_a', .10, 2.2), .06), 1, 0), (hp(rise(cut('shade_swing_b', .12, 1.4), .05), 500), .35, .03)), 2.0, -18); done('shade_swing_2', rise(cut('shade_swing_b', .08, 1.9), .06), 2.0, -18)
    done('shade_cut_1', lay((trim(raw('shade_cut_a')), 1, 0), (deep, .55, 0), (A, .22, 0)), 2.4, -15); done('shade_cut_2', lay((trim(raw('shade_cut_b')), 1, 0), (slow(trim(raw('jav_ghost_b')), .9), .5, 0), (B, .22, 0)), 2.4, -15)
    done('long_fall', lay((rise(cut('long_fall_a', .52, 2.3), .20), 1, 0), (rise(cut('shade_swing_a', .1, 1.8), .1), .5, .36)), 2.2, -17)
    done('long_slam', lay((trim(raw('long_slam_a'), .12), 1, 0), (slow(deep, .72), .9, 0), (A, .55, 0), (slow(B, .7), .35, .05), (hp(trim(raw('long_slam_b'), .12), 200), .35, .12)), 2.4, -13)
    done('doom_toll', lay((trim(raw('doom_toll_a')), 1, 0), (trim(raw('doom_toll_b')), .7, .02), (slow(deep, .6), .55, .04)), 2.0, -14); done('doom_loop', raw('doom_loop_a'), 1.4, loop=True)
