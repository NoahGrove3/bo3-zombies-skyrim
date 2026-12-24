#!/usr/bin/env python3
"""(Noah, Dec 23, 19:23: "the echo alter doesn't glow green on the stones cracks and runic symbols on the floating stones") Skyrim lays a glow map's light on
the paint under it: the stones' carvings were painted near black, so their light came out as nothing, by day above all. Here every carving and crack that
carries light is filled whole (the glow map had only its inner face), its paint made pale so the light shows its own colour, and the sheets get their
smaller copies (they had none, and shimmered from afar). Reads the sheets as they stood (build/altarglow keeps them), writes them in place.
    python3 tools/altarglow.py"""
import pathlib, subprocess, shutil, numpy as np, cv2
from scipy.ndimage import binary_propagation
R = pathlib.Path(__file__).resolve().parent.parent; T = R / 'assets/fx/Textures/CurseOfAlduin/shrine'; W = R / 'build/altarglow'; W.mkdir(parents=True, exist_ok=True)
def rd(p):
    q = W / (p.stem + '.png'); subprocess.run(['convert', f'{p}[0]', str(q)], check=True); return cv2.imread(str(q), 1).astype(np.float32) / 255
def wr(a, p, kind='dxt1'):   # (a power of two each way: only then do the smaller copies get written)
    H, W_ = a.shape[:2]; a = cv2.resize(a.astype(np.float32), (2 ** round(np.log2(W_) - .05), 2 ** round(np.log2(H))), interpolation=cv2.INTER_AREA)
    q = W / 'out.png'; cv2.imwrite(str(q), (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 1])
    subprocess.run(['convert', str(q), '-define', f'dds:compression={kind}', '-define', 'dds:mipmaps=10', str(p)], check=True)
for n in ['heartstone'] + [f'runestone{i}' for i in range(1, 7)]:
    for s in 'dg':
        if not (W / f'{n}_{s}.dds').exists(): shutil.copy(T / f'{n}_{s}.dds', W / f'{n}_{s}.dds')
    d, g = rd(W / f'{n}_d.dds'), rd(W / f'{n}_g.dds').max(-1); h, w = g.shape; u = w / 1168 if n != 'heartstone' else w / 1168
    lum = d.mean(-1); wide = cv2.GaussianBlur(lum, (0, 0), 34 * u); soft = cv2.GaussianBlur(lum, (0, 0), 1.6 * u)
    dark = soft < wide * .60                                     # (a carving: well under the stone round it)
    seed = cv2.GaussianBlur(g, (0, 0), 1.2 * u) > .16
    fill = binary_propagation(seed & dark, mask=dark)            # (the whole of every carving that carries any light)
    fill = cv2.medianBlur(fill.astype(np.uint8) * 255, max(5, int(9 * u) | 1)) > 127
    if n == 'heartstone':                                        # (the knotwork's border only breathes with it: the runes, the ring, the dragon and the cracks are what shines)
        yy, xx = np.mgrid[0:h, 0:w]; x, y = xx / w, yy / h; inner = (x > .235) & (x < .765) & (y > .135) & (y < .885)
        k = cv2.GaussianBlur(inner.astype(np.float32), (0, 0), 8 * u); k = .16 + .84 * k
    else: k = np.ones_like(g)
    f = cv2.GaussianBlur(fill.astype(np.float32), (0, 0), 1.1 * u)
    deep = np.clip(cv2.distanceTransform(fill.astype(np.uint8), cv2.DIST_L2, 5) / (11 * u), 0, 1); deep = cv2.GaussianBlur(deep, (0, 0), 1.5 * u)
    rock = np.clip(soft / (cv2.GaussianBlur(lum, (0, 0), 9 * u) + .015), .72, 1.28)   # (the stone's own grain through it)
    core = np.clip(np.maximum(f * (.40 + .52 * deep ** .8) * rock, g * 1.05), 0, 1)
    core = np.maximum(core * k, np.clip(g * 1.3, 0, 1) * (cv2.GaussianBlur(g, (0, 0), 1.2 * u) > .30))   # (the cracks run out to the edge at full light)
    halo = cv2.GaussianBlur(core, (0, 0), 9 * u) * .22 + cv2.GaussianBlur(core, (0, 0), 26 * u) * .12   # (its light on the rock round it)
    glow = np.clip(np.maximum(core, halo), 0, 1)
    pale = np.clip(core * 1.15, 0, 1)[..., None]; grain = np.clip(lum / (cv2.GaussianBlur(lum, (0, 0), 6 * u) + .02), .6, 1.4)[..., None]
    out = d * (1 - pale) + pale * (.30 * (.8 + .2 * grain))
    wr(out, T / f'{n}_d.dds'); wr(np.repeat(glow[..., None], 3, 2), T / f'{n}_g.dds')
    nm = rd(W / f'{n}_n.dds') if (W / f'{n}_n.dds').exists() else None
    print(n, 'lit', round(float((core > .3).mean()) * 100, 2), '% (was', round(float((g > .3).mean()) * 100, 2), ')')
    if n in ('heartstone', 'runestone1'):
        lit = d.copy() * .55; lit = out * (.55 + glow[..., None] * np.array([.26, .80, .16], np.float32) * 2.2)
        cv2.imwrite(str(W / f'see_{n}.jpg'), cv2.resize(np.clip(np.hstack([d * .9, lit]), 0, 1) * 255, None, fx=900 / h, fy=900 / h, interpolation=cv2.INTER_AREA))
# (Noah, Dec 23, 22:10: "the engravings in all of the floating stones and the altar's base should be pulsing green. And then when it's freed, it'll be pulsing blue") the
# base's carvings were painted blue under the light, so its green came out teal by day: their paint now plain grey; and the base's and pillars' sheets get their smaller copies too
for f in ('altar_platform_d', 'altar_platform_g', 'altar_platform_n', 'altar_pillars_d', 'altar_pillars_n'):
    if not (W / f'{f}.dds').exists(): shutil.copy(T / f'{f}.dds', W / f'{f}.dds')
d, g = rd(W / 'altar_platform_d.dds'), rd(W / 'altar_platform_g.dds').max(-1); g = cv2.resize(g, d.shape[1::-1], interpolation=cv2.INTER_CUBIC)
blue = np.clip((d[..., 0] - d[..., 2]) * 14, 0, 1); blue = cv2.GaussianBlur(cv2.dilate(blue, np.ones((5, 5), np.uint8)), (0, 0), 2.)[..., None]
d = d * (1 - blue) + d.mean(-1, keepdims=True) * blue; k = np.clip(g * 1.25, 0, 1)[..., None]
wr(d * (1 - k) + k * .22, T / 'altar_platform_d.dds'); wr(np.repeat(g[..., None], 3, 2), T / 'altar_platform_g.dds'); wr(rd(W / 'altar_pillars_d.dds'), T / 'altar_pillars_d.dds')
for f in ('altar_platform_n', 'altar_pillars_n'): subprocess.run(['convert', f'{W / f}.dds[0]', '-define', 'dds:compression=dxt5', '-define', 'dds:mipmaps=12', str(T / f'{f}.dds')], check=True)   # (its alpha is its shine: kept)
