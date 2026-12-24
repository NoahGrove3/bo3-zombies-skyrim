"""(Dec 24) the twelve poison abilities' sounds: ElevenLabs takes (build/voidsfx/pz_*, flow 0CkNxzuXFJxl6D5JAW9g) layered with the approved ones tools/voidsounds.py's way -> assets/sound/v2/29_Dec24/pz_*"""
import numpy as np, voidsounds as V, doomsounds as D
V.OUT = V.ROOT / 'assets/sound/v2/29_Dec24'; V.OUT.mkdir(parents=True, exist_ok=True)
from voidsounds import raw, trim, hp, lay, slow, done, SR
deep = D.deep; r = lambda n, th=.03: trim(raw(n), th); z = lambda n, th=.03: r('pz_' + n, th); cr = D.A
def fade(a, i=.02, o=.3): a = a.copy(); k, m = int(i * SR), int(min(o * SR, len(a) - 1)); a[:k] *= np.linspace(0, 1, k); a[-m:] *= np.linspace(1, 0, m); return a
def loop(a, s, f=.35): n, m = int(s * SR), int(f * SR); a = np.tile(a, 1 + (n + m) // len(a))[:n + m]; e = a[:n].copy(); e[:m] = a[:m] * np.linspace(0, 1, m) + a[n:n + m] * np.linspace(1, 0, m); return e
sizzle = hp(raw('acid_wave_b')[int(2.0 * SR):int(5.6 * SR)], 900); buzz = np.r_[fade(raw('pz_weak_l_a'), .1, .1), fade(raw('pz_weak_l_b'), .1, .1)]
def buzzl(s): a, b = raw('pz_weak_l_a')[2000:-3000], raw('pz_weak_l_b')[2000:-3000]; m = 9000; x = np.r_[a[:-m], a[-m:] * np.linspace(1, 0, m) + b[:m] * np.linspace(0, 1, m), b[m:]]; return loop(x, s)
done('pz_crescent', lay((z('bleed_l_a', .1), 1, 0), (r('shade_swing_a'), .45, 0), (slow(deep, .9), .35, .02)), 2.0, -15); done('pz_blood_hit', lay((z('bleed_l_b'), 1, 0), (hp(cr, 700)[:9000], .12, 0)), 2.0, -16)
done('pz_veins', lay((r('crack_b'), .5, 0), (slow(r('necro_rip_a'), .8), .55, 0), (slow(deep, .7), .8, 0)), 2.2, -14); done('pz_vein_burst', lay((z('bleed_h_b'), 1, 0), (z('bleed_h_a'), .6, .02), (slow(deep, .85), .5, 0)), 2.2, -14)
done('pz_flies', fade(buzzl(2.6), .12, .5), 1.4, -19); done('pz_rot', lay((z('weak_h_b'), 1, 0), (slow(z('weak_h_a'), .85), .8, .5), (slow(deep, .7), .6, 0), (fade(buzzl(1.8), .3, .8), .22, .3)), 2.0, -15)
done('pz_rot_loop', lay((loop(np.r_[raw('pz_weak_h_a')[:36000], raw('pz_weak_h_b')[:30000], slow(raw('pz_weak_h_a'), .8)[:40000]], 3.), .7, 0), (buzzl(3.), .35, 0)), 1.4, loop=True); done('pz_rot_pop', lay((z('mad_l_b'), .8, 0), (z('weak_h_b')[:16000], .7, 0)), 1.8, -18)
done('pz_oil', fade(lay((z('oil_l_a'), 1, 0), (r('fire_blast_a'), .35, .18), (slow(deep, .9), .4, .18))[:int(4.2 * SR)], .001, 1.2), 2.1, -14); done('pz_ring', fade(lay((z('oil_l_b'), 1, 0), (r('fire_blast_b'), .6, .15), (slow(deep, .75), .7, .12))[:int(5.2 * SR)], .001, 1.4), 2.3, -13)
done('pz_lash', lay((r('shade_swing_b'), .6, 0), (z('drain_l_a'), 1, .03), (fade(slow(raw('pz_drain_l_b')[int(1.1 * SR):], .9), .05, .4), .7, .30)), 2.0, -15)
done('pz_feast', lay((slow(z('drain_h_a', .06), 1.35), 1, 0), (r('necro_drink_a'), .55, .55), (slow(deep, .7), .6, 0)), 2.1, -14)
done('pz_stinger', lay((r('shade_cut_a'), .4, 0), (z('para_l_b', .1), 1, .0)), 2.0, -15); done('pz_seize', lay((z('para_h_b'), .4, 0), (fade(hp(z('para_l_a'), 500), .01, .4), 1, 0)), 1.8, -17)
done('pz_lockdown', lay((r('spikes_a'), .7, 0), (z('para_h_a'), 1, .02), (slow(deep, .7), .8, 0)), 2.3, -13)
done('pz_spore_cast', lay((r('acid_cast_a'), .4, 0), (z('mad_l_b')[:9000], .7, 0)), 1.8, -18); done('pz_spore', lay((z('mad_l_a')[:int(2.6 * SR)], 1, 0), (slow(deep, .9), .45, 0)), 2.0, -15)
done('pz_riot', lay((slow(r('mawrise_a'), 1.2), .5, 0), (z('mad_l_a'), .9, .05), (slow(deep, .65), .8, 0)), 2.2, -13); done('pz_riot_pop', lay((z('bleed_h_b'), .6, 0), (z('mad_l_b'), 1, 0), (r('crack_a'), .35, 0), (slow(deep, .85), .7, 0)), 2.3, -13)
