"""(Dec 23) the sickle's acid moves: ElevenLabs takes (build/voidsfx/acid_*, flows grEQstukpHUrz0i4CK77, VnOndKskjwHmr4Kk3tvR, 0kwG4RgICpGzUnBgdDsY) finished tools/voidsounds.py's way -> assets/sound/v2/28_Dec22/acid_*"""
import numpy as np, voidsounds as V, doomsounds as D
from voidsounds import raw, trim, hp, lay, slow, done, SR
cut, rise, deep = D.cut, D.rise, D.deep; A, B = raw('acid_burst_a'), trim(raw('acid_burst_b')); siz = hp(raw('acid_wave_b')[int(2.0 * SR):int(5.6 * SR)], 900); siz = siz * np.minimum(1, np.arange(len(siz)) / 9000) * np.linspace(1, 0, len(siz)) ** 1.2
done('acid_cast_1', cut('acid_cast_a', .40, 1.5), 1.8, -17); done('acid_cast_2', cut('acid_cast_b', .42, 1.5), 1.8, -17)
done('acid_burst_1', lay((B, 1, 0), (slow(deep, .85), .5, 0), (siz, .40, .25)), 2.0, -14); done('acid_burst_2', lay((trim(A, .3), 1, 0), (slow(deep, .9), .5, 0), (siz, .40, .2)), 2.0, -14)
W = trim(raw('acid_wave_a'), .12); done('acid_wave_1', lay((cut('acid_cast_a', .40, 1.0), .35, 0), (W, 1, .15), (slow(deep, .75), .7, .15), (siz, .35, .7)), 2.2, -13); done('acid_wave_2', lay((cut('acid_cast_b', .42, 1.0), .35, 0), (slow(W, .93), 1, .15), (slow(deep, .7), .7, .15), (siz, .35, .7)), 2.2, -13)
