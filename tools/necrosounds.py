"""(Dec 22) the Necromancer's scythe sounds: ElevenLabs takes (build/voidsfx/necro_*, flow 1cnpuYL73EBNxXIxjdk2) layered the way tools/voidsounds.py does"""
import numpy as np, voidsounds as V, doomsounds as D
from voidsounds import raw, trim, hp, lay, slow, done, SR
A, B, deep = D.A, D.B, D.deep; t = lambda n, th=.05: trim(raw('necro_' + n), th)
for k, n, c in ((1, 'a', A), (2, 'b', B)):
    done(f'necro_mark_{k}', lay((t('mark_' + n), 1, 0), (hp(c, 700)[:12000], .22, 0), (slow(deep, .9), .30, .01)), 2., -17); done(f'necro_rip_{k}', lay((t('rip_' + n), 1, 0), (c, .30, 0), (slow(deep, .7), .7, .01)), 2.3, -14); done(f'necro_drink_{k}', lay((t('drink_' + n), 1, 0), (slow(deep, .8), .3, .30)), 1.8, -18)
    done(f'necro_grave_{k}', lay((t('grave_' + n), 1, 0), (slow(deep, .6), .7, .02)), 2.2, -14)
done('necro_fed', lay((t('fed_a'), 1, 0)), 2.2, -13); done('necro_fed_b', lay((t('fed_b'), 1, 0)), 2.2, -13)
a = raw('necro_burn_a')[int(.6 * SR):int(5.4 * SR)]; f = int(.4 * SR); e = a[-f:] * np.linspace(1, 0, f) + a[:f] * np.linspace(0, 1, f); done('necro_burn', np.r_[e, a[f:-f]], 1.4, loop=True)
