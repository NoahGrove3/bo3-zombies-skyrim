"""(Dec 22) the cursed portal's sounds: ElevenLabs takes (build/voidsfx/portal_*, flow 1cnpuYL73EBNxXIxjdk2) layered the way tools/voidsounds.py does. Subtle - many open in one night"""
import numpy as np, voidsounds as V, doomsounds as D
from voidsounds import raw, trim, hp, lay, slow, done, SR
A, B, deep = D.A, D.B, D.deep; t = lambda n: trim(raw('portal_' + n), .08)
done('portal_open_1', lay((t('rip_a'), 1, 0), (hp(A, 500), .30, 0), (slow(deep, .8), .4, .03)), 2.0, -15); done('portal_open_2', lay((t('rip_b'), 1, 0), (hp(B, 500), .28, 0), (slow(deep, .85), .4, .05)), 2.0, -15)
for k, n, s in ((1, 'in_a', 5), (2, 'in_b', 9)): a = raw('portal_' + n)[s * SR:int((s + 2.4) * SR)]; f = int(.5 * SR); a[:f] *= np.linspace(0, 1, f); a[-f:] *= np.linspace(1, 0, f); done(f'portal_breath_{k}', a, 1.4, -22)
for k, n, c in ((1, 'shut_a', A), (2, 'shut_b', B)): done(f'portal_snap_{k}', lay((t(n), 1, 0), (c, .28, .02), (slow(deep, .7), .45, .02)), 2.0, -15)
r = D.V.trim(raw('long_slam_a'), .12)
done('portal_open_great', lay((slow(t('rip_b'), .72), 1, 0), (A, .4, 0), (r, .45, .04), (slow(deep, .55), .9, .02)), 2.5, -12); done('portal_snap_great', lay((slow(t('shut_b'), .75), 1, 0), (B, .45, .02), (r, .4, .02), (slow(deep, .55), .9, .02)), 2.5, -12)
