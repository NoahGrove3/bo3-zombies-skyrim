"""(Noah, Dec 24, 00:05: the perk crush "looks like a good start but it needs to be more polished") the soul let out of a crushed rune: not a cord but hundreds of fine threads of light
flowing together. fx/soul_strand0-4.nif, each 100 long along +Y: a path of its own; its texture holds one length of threads with nothing before or after it, and the game slides that
along the path (its U offset), so a strand leaves the hand, crosses and goes in. fx/soul_leak.nif the light between the closed fingers; soul_burst, soul_carry the sparks.
White: the perk's own colour is laid on in the game.      python3 tools/soulstream.py"""
import math
import numpy as np, cv2, shutil
from PIL import Image
import voidlook as V
from voidlook import sysd, f2, tube, fx, psys, WHITE, dds


def texture():
    W, H = 2048, 256; r = np.random.default_rng(8); A = np.zeros((H, W), np.float32); u = np.arange(W) / W
    for k in range(120):
        y0 = r.uniform(0, H); am = r.uniform(1, 9); y = y0 + sum(am / (i + 1) * np.sin(2 * math.pi * (u * f + r.random())) for i, f in enumerate((1, 2, 4, 7))); w = r.uniform(.5, 1.5); g = r.uniform(.15, 1) ** 1.6 * (.35 + .65 * np.clip(sum(np.sin(2 * math.pi * (u * f + r.random())) for f in (3, 7, 13)) / 2 + .4, 0, 1))
        a, b = sorted(r.uniform(-.1, .62, 2)); b = max(b, a + .16); g = g * np.clip((u - a) / .06, 0, 1) * np.clip((b - u) / .10, 0, 1)
        for d in range(-4, 5): yy = np.floor(y).astype(int) + d; A[yy % H, np.arange(W)] += g * np.exp(-((yy - y) / w) ** 2)
    e = np.clip(u / .10, 0, 1) * np.clip((.5 - u) / .16, 0, 1); e = e * e * (3 - 2 * e); A = np.clip(A, 0, 1.5) / 1.5
    s = cv2.GaussianBlur(np.tile(A, (3, 1)), (0, 0), 7)[H:2 * H]; A = (A + s * .55) * e[None]; A = np.clip(A / np.percentile(A[A > .01], 99.5), 0, 1); t = dds(A, V.FXT / 'soul_threads.dds'); Image.fromarray((A * 255).astype(np.uint8)).convert('RGB').save(V.WORK / 'soul_threads.png'); return t


def strands(t):
    for v in range(5):
        r = np.random.default_rng(70 + v); s = np.linspace(0, 1, 90); e = np.sin(np.pi * s) ** .9; tw = r.uniform(.35, .7) * (1 if v % 2 else -1); ph = v * 1.257; R = r.uniform(7, 12); a = ph + tw * 6.283 * s
        P = np.c_[np.cos(a) * R * e + 1.4 * np.sin(s * 11 + ph) * e, s * 100, np.sin(a) * R * e + 1.4 * np.cos(s * 9 + ph) * e]; L1, L2, L3 = ([f'shape {n} tex={t} color=1,1,1,1 scale={k * .62:.2f} blend=add uscroll=1' + f] for n, k, f in (('Threads', 1.5, ''), ('Heart', 2.4, ''), ('Haze', .8, ' falloff=1')))
        w = .30 + .70 * e; al = np.clip(s / .05, 0, 1) * np.clip((1 - s) / .05, 0, 1)
        tube(L1, P, 1.9 * w, al, lambda i, q: (s[i] * .5, q * 1.0 + .13 * v), 14); tube(L2, P, .55 * w, al, lambda i, q: (s[i] * .5, q * .3 + .3 + .13 * v), 8); tube(L3, P, 3.4 * w, al * .55, lambda i, q: (s[i] * .5, q * 1. + .5), 14); fx(f'soul_strand{v}', L1 + L2 + L3)


def rest():
    r = np.random.default_rng(3); B = r.normal(0, 1.1, (80, 3)); up = dict(axis=(0, 0, 1), decl=(1.5, .5))
    psys('soul_burst', [sysd('PSYS_sp', 'streak', B, 90 / .05, (.45, .2), (.075, .03), (62, 34), -90, (1, 1, 1), 1., 1.8, fade=(.02, .5), scale=(1, .3), once=.05, **up), sysd('PSYS_mo', 'mote', B, 130 / .05, (1.0, .4), (.028, .01), (34, 20), -22, (1, 1, 1), 1., 1.8, fade=(.03, .5), scale=(1, .3), once=.05, **up), sysd('PSYS_du', 'smoke', B, 9 / .06, (.9, .3), (2.6, .8), (9, 5), 3, (.20, .18, .17), .30, 1., fade=(.05, .8), scale=(.5, 2.2), once=.06, **up)])
    psys('soul_carry', [sysd('PSYS_ca', 'mote', B, 170, (.75, .15), (.026, .01), (120, 26), 0, (1, 1, 1), 1., 1.9, (0, 1, 0), (.16, .10), fade=(.06, .3), scale=(1, .5), once=1.9)])


if __name__ == '__main__': strands(texture()); rest()
