"""(Dec 22) the Doomcaller's six shouts: ElevenLabs takes (build/voidsfx) layered and finished the way tools/voidsounds.py does -> assets/sound/v2/28_Dec22/sh_*"""
import numpy as np, voidsounds as V, doomsounds as D
from voidsounds import raw, trim, hp, lay, slow, done, SR
cut, rise, A, B, deep = D.cut, D.rise, D.A, D.B, D.deep; slam = trim(raw('long_slam_a'), .12)
if __name__ == '__main__':
    done('sh_voice_1', lay((trim(raw('voice_a')), 1, 0), (slow(trim(raw('voice_a')), .84), .55, .015)), 2.0, -16); done('sh_voice_2', lay((trim(raw('voice_b')), 1, 0), (slow(trim(raw('voice_b')), .80), .55, .015)), 2.0, -16)
    done('sh_thorns_1', lay((trim(raw('spikes_a')), 1, 0), (A, .35, 0), (slow(deep, .8), .6, .05)), 2.4, -14); done('sh_thorns_2', lay((trim(raw('spikes_b')), 1, 0), (B, .35, 0), (slow(deep, .75), .6, .08)), 2.4, -14)
    done('sh_wings', lay((cut('wing_b', .62, 1.4), 1, 0), (rise(cut('shade_swing_a', .10, 1.9), .05), .55, .05), (cut('wing_a', .45, 1.0), .55, .34), (slow(deep, .7), .45, .08)), 2.2, -15); done('sh_wingcut', lay((trim(raw('shade_cut_a')), 1, 0), (A, .25, 0)), 2.2, -17)
    done('sh_flock', lay((rise(cut('flock_b', .35, 2.6), .05), 1, 0), (cut('wing_b', .62, 1.4), .5, 0)), 2.0, -16)
    for k, n in ((1, 'a'), (2, 'b')): done(f'sh_dive_{k}', lay((trim(raw(f'dive_{n}')), 1, 0), (trim(raw(f'shade_cut_{n}')), .5, .10), (B, .2, .10)), 2.2, -17)
    done('sh_night', lay((rise(cut('night_a', 1.15, 3.0), .10), 1, 0), (slow(deep, .6), .4, 1.05)), 1.8, -17); done('sh_ambush', lay((trim(raw('shade_cut_b')), 1, 0), (slam, .8, .01), (slow(deep, .7), .8, 0), (A, .4, 0)), 2.6, -13)
    done('sh_maw_rise', lay((rise(cut('mawrise_a', .30, 3.7), .05), 1, 0), (slam, .5, .05)), 2.2, -14); done('sh_maw_bite', lay((trim(raw('mawbite_a')), 1, 0), (trim(raw('mawbite_b')), .5, .02), (slam, .8, .0), (slow(deep, .65), .7, .02)), 2.4, -13); done('sh_maw_gulp', lay((slow(trim(raw('mawbite_b')), .8), 1, 0)), 2.0, -20)
    done('sh_twin', lay((rise(cut('twin_b', .45, 2.4), .08), 1, 0), (slow(deep, .7), .5, .45)), 2.0, -16)
