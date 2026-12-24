"""(Noah, Dec 24, 14:30: "make it more of a yell quick shout ... also give it sound effects") the Doomcaller's two yells: ElevenLabs takes (build/voidsfx/yell_*, howl_*, flows
wYcRbA5gdbpigkC9zKyj and tazIzaPkhNUM9HorzYma), a dead man's double an octave under each, the punch of air, a short cold hall -> assets/sound/v2/30_Dec24/yell_*"""
import numpy as np, voidsounds as V, doomsounds as D
from voidsounds import raw, trim, hp, lay, slow, done, SR
V.OUT = V.ROOT / 'assets/sound/v2/30_Dec24'; r = np.random.default_rng(4); ir = r.normal(0, 1, int(.9 * SR)) * np.exp(-np.arange(int(.9 * SR)) / SR * 6.5); ir = V.sosfilt(V.butter(2, (180, 3800), 'band', fs=SR, output='sos'), ir); ir /= np.sqrt((ir ** 2).sum())
from scipy.signal import fftconvolve
hall = lambda a, g: lay((a, 1, 0), (fftconvolve(a, ir), g, .012)); deep = D.deep; crack = hp(trim(raw('crack_a')), 1100)[:9000]; puff = V.sosfilt(V.butter(2, (90, 900), 'band', fs=SR, output='sos'), r.normal(0, 1, 9000)) * np.exp(-np.arange(9000) / SR * 26); puff /= np.abs(puff).max()
for nm, take, oct_, g in (('yell_roar_1', 'yell_b', .60, .55), ('yell_roar_2', 'yell_d', .60, .55), ('yell_howl_1', 'howl_a', .62, .60), ('yell_howl_2', 'howl_d', .62, .60)):
    a = trim(raw(take), .05); done(nm, hall(lay((a, 1, 0), (slow(a, oct_), g, .004), (slow(a, 1.012), .35, .011), (slow(deep, .9), .55, 0), (puff, .5, 0), (crack, .12, 0)), .30), 1.9, -14)
