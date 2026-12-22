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
def ice():
    done('ice_cast_1', lay((rise(cut('ice_cast_a', .86, 2.0), .02), 1, 0), (cut('ice_cast_b', .09, .60), .55, 0), (slow(deep, 1.1), .25, .05)), 1.9, -16); done('ice_cast_2', lay((rise(cut('ice_cast_b', 1.50, 2.6), .02), 1, .02), (cut('ice_cast_b', .09, .60), .6, 0), (slow(deep, 1.05), .25, .05)), 1.9, -16)
    done('ice_hit_1', lay((trim(raw('ice_hit_a'))[:int(.6 * SR)], 1, 0), (cut('ice_hit_a', .78, 1.6), .55, .07), (A, .30, 0), (slow(deep, .8), .5, 0)), 2.3, -14); done('ice_hit_2', lay((trim(raw('ice_hit_b')), 1, 0), (cut('ice_hit_a', .78, 1.6), .5, .09), (B, .30, 0), (slow(deep, .75), .5, 0)), 2.3, -14)
    done('ice_freeze', lay((rise(cut('ice_freeze_a', 2.48, 4.0), .01), 1, 0), (cut('ice_freeze_b', 1.95, 3.6), .8, .03), (slow(cut('ice_freeze_b', 2.35, 3.4), .7), .7, .02), (slow(deep, .7), .35, 0)), 2.6, -16)
    for k, n, c in ((1, 'a', A), (2, 'b', B)): done(f'ice_shatter_{k}', lay((trim(raw(f'ice_shatter_{n}'), .1)[:int(3.6 * SR)], 1, 0), (c, .35, 0), (slam, .5, 0), (slow(deep, .66), .6, .01)), 2.4, -13)
def chain():
    for k, n, c in ((1, 'a', A), (2, 'b', B)): done(f'chain_strike_{k}', lay((trim(raw(f'chain_strike_{n}'), .15)[:int(2.4 * SR)], 1, 0), (c, .5, 0), (slam, .3, 0), (slow(deep, .7), .55, .01)), 2.6, -13)
    a = trim(raw('chain_strike_a'), .15); b = trim(raw('chain_strike_b'), .15); z = raw('chain_loop_b'); done('chain_arc_1', lay((hp(a[:int(.45 * SR)], 500), 1, 0), (A, .4, 0), (z[3 * SR:int(3.4 * SR)], .5, .02)), 2.0, -18); done('chain_arc_2', lay((hp(b[:int(.40 * SR)], 500), 1, 0), (B, .4, 0), (z[5 * SR:int(5.4 * SR)], .5, .02)), 2.0, -18)
    done('chain_loop', loop(raw('chain_loop_a'), 3, 5), 1.2, loop=True)
def sun():
    done('sun_start', lay((rise(cut('sun_start_b', .70, 3.0), .06), 1, 0), (cut('sun_start_a', .95, 3.0), .6, .05), (slow(deep, .7), .5, .30)), 2.2, -15)
    done('sun_loop', loop(raw('sun_loop_b'), 1.4, 5), 1.2, loop=True); done('sun_sear', lay((rise(cut('fire_cast_b', .35, 1.5), .01), 1, 0), (hp(cut('sun_loop_b', 2.0, 2.9), 900), .6, 0), (slow(deep, .8), .4, 0)), 2.0, -17)
def over():
    a = cut('over_charge_a', .10, .82); a = a * np.linspace(.35, 1, len(a)) ** 1.3; a[-500:] *= np.linspace(1, 0, 500); done('over_charge', lay((a, 1, 0), (rise(cut('over_charge_b', .1, .75), .1), .6, .02)), 2.0, -16)
    done('over_loose', lay((rise(cut('fire_cast_b', .35, 1.7), .008), 1, 0), (cut('ice_cast_a', .95, 2.0), .7, 0), (slam, .45, 0), (slow(deep, .7), .7, 0)), 2.3, -14)
    done('over_blast', lay((trim(raw('over_blast_a'), .15)[:int(5.2 * SR)], 1, 0), (trim(raw('fire_blast_b'), .15)[:3 * SR], .6, 0), (trim(raw('ice_shatter_a'), .1)[:3 * SR], .55, .05), (A, .5, 0), (slam, .7, 0), (slow(deep, .55), .9, .01)), 2.8, -11)
if __name__ == '__main__': [globals()[n]() for n in sys.argv[1:]]
