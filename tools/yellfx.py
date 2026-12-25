"""(Noah, Dec 24, 18:00: "New shout look is perfect!") the yell's blast front as the game draws it (src/DoomFx.inl DoomYell): three torn shells of clear air on Skyrim's own refraction shader, one behind the
other, the cold veil that whitens on the first, and the dust it kicks off the ground -> fx/yell_front.nif, yell_veil.nif, yell_dust.nif. The numbers are the clip's (tools/shoutcastview.py Yell).
    python3 tools/yellfx.py"""
import numpy as np, voidlook as V, necrolook as NL
from doomexport import write as W_
ROOT = NL.ROOT; TEX = ROOT / 'assets/fx/Textures/CurseOfAlduin/fx/doom'; TEX.mkdir(parents=True, exist_ok=True); r = np.random.default_rng(3); C40 = np.radians(40)
def tile(n, lo, hi, k):                                   # (seamless noise: whole waves across the tile)
    y, x = np.mgrid[0:n, 0:n] / n * 2 * np.pi; o = np.zeros((n, n))
    for _ in range(k): f = r.integers(-hi, hi + 1, 2); m = np.hypot(*f); o += np.sin(x * f[0] + y * f[1] + r.random() * 6.28) / max(1, m) ** 1.0 if lo <= m <= hi else 0
    return o / o.std()
def shell(node, R, torn, nm, tag, half=40, **kw):
    C40 = np.radians(half); C26 = C40 * .65
    NT, NP = 20, 56; L = [f'shape {nm} parent={node} vcol=1 {tag}']; k = r.normal(0, 1, (6, 3)); k *= np.array([3, 4, 6, 8, 11, 14.])[:, None] / np.linalg.norm(k, axis=1, keepdims=True); f = r.random(6) * 6.3; P = []; T = []
    for i in range(NT + 1):
        th = C40 * i / NT
        for j in range(NP + 1):
            ph = 2 * np.pi * (j % NP) / NP; d = np.array([np.sin(th) * np.cos(ph), np.cos(th), np.sin(th) * np.sin(ph)]); n = sum(np.sin(k[q] @ d + f[q]) / (1 + .28 * q) for q in range(6)) / 2.6; P.append((d * R * (1 + torn * n), d, (j / NP * 3, i / NT * 1.5), np.clip((np.cos(th) - np.cos(C40)) / (1 - np.cos(C26)), 0, 1)))
    for p, d, uv, e in P: L.append('v %.3f %.3f %.3f %.4f %.4f 1 1 1 %.3f' % (*p, *uv, e)); L.append('n %.4f %.4f %.4f' % tuple(d))
    for i in range(NT):
        for j in range(NP): a = i * (NP + 1) + j; b = a + NP + 1; T += [f't {a} {b} {a + 1}', f't {a + 1} {b} {b + 1}']
    return L + T
def write(n, nodes, L): W_(n, L, nodes)
def main():
    h = tile(512, 2, 14, 260) * 1.0; gx = np.roll(h, -1, 1) - np.roll(h, 1, 1); gy = np.roll(h, -1, 0) - np.roll(h, 1, 0); s = 1 / np.percentile(np.hypot(gx, gy), 97) * .8; N = np.dstack([-gx * s, -gy * s, np.ones_like(h)]); N /= np.linalg.norm(N, axis=2, keepdims=True); nt = NL.dds(N * .5 + .5, TEX / 'yell_wave_n.dds', 'none')
    w = np.clip(tile(1024, 2, 9, 160) * .55 + .1, 0, 1) ** 1.5 * np.clip(.6 + .35 * tile(1024, 8, 40, 500), 0, 1); vt = NL.dds(w, TEX / 'yell_veil.dds', 'dxt1')
    write('yell_front', [(f'F{i}', 'FX', 0, 0, 0) for i in range(3)], sum((shell(f'F{i}', 100 * q, .10 + .03 * i, f'Air{i}', f'tex={nt} ntex={nt} blend=refract') for i, q in enumerate((1., .90, .74))), []))
    write('yell_veil', [('W', 'FX', 0, 0, 0)], shell('W', 100, .10, 'Veil', f'tex={vt} color=.95,.98,1,1 scale=1 rim=1 blend=add'))
    o = []                                                 # (dust jumping off the ground in a fan ahead, each breath blown its own way)
    for q in range(9): a = (q - 4) * .105; d = np.array([np.sin(a), np.cos(a), .32]); P = np.array([np.sin(a), np.cos(a), 0]) * 6 + r.normal(0, 1, (50, 3)) * [16, 10, 1.5] + [0, 0, 2]; o.append(V.sysd(f'PSYS_fan{q}', 'smoke', P, 260, (.75, .3), (9, 3.5), (150, 70), 14, (.30, .29, .27), .42, 1.0, tuple(d), (.30, .16), fade=(.05, .75), scale=(.5, 2.4), once=.09))
    V.psys('yell_dust', o)
    # (Voice of the Mountain's two, his Keep Dec 25, 18:24: tools/heaviesreel.py fus - the same front as wide as what it hurts, 53 and 60 degrees either way; and one breath of its dust, many of them set over the ground as it passes)
    for nm, half in (('fus', 53), ('roar', 60)):
        write(f'yell_front_{nm}', [(f'F{i}', 'FX', 0, 0, 0) for i in range(3)], sum((shell(f'F{i}', 100 * q, .10 + .03 * i, f'Air{i}', f'tex={nt} ntex={nt} blend=refract', half) for i, q in enumerate((1., .90, .74))), []))
        write(f'yell_veil_{nm}', [('W', 'FX', 0, 0, 0)], shell('W', 100, .10, 'Veil', f'tex={vt} color=.95,.98,1,1 scale=1 rim=1 blend=add', half))
    V.psys('yell_puff', [V.sysd('PSYS_puff', 'smoke', np.c_[r.normal(0, 75, 170), r.normal(0, 48, 170), np.full(170, 2.)], 1870, (.75, .3), (9, 3.5), (150, 70), 14, (.20, .18, .155), .17, 1.0, (0, 1, .32), (.40, .32), fade=(.05, .75), scale=(.5, 2.4), once=.09)])
main()
