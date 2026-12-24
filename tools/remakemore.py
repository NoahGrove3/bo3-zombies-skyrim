"""The last weapons remade (Noah, Dec 24: "Don't forget to get done Alduin's bane, the tablet weapons and dragon priest weapons") on tools/sculpt.py, the class weapons' way: each cut from
its clean 4K view (tools/remakecut.py -> build/remake/<key>/front.png, its shape mask.png where the picture needed one), every carving raised off the picture's own depth, blades ground
to one keen edge, grips round, both faces meeting in one rim. The old model's length and place in the hand are kept. python3 tools/remakemore.py <key ..>  -> build/remake/<key>/new.nif
places along a weapon are shares of its length, 0 its tip, 1 its butt; v across the picture, 0 its top row, 1 its bottom."""
import sys, shutil, numpy as np, cv2
import sculpt as C
from sculpt import g, sm, dome
TD, PR, RE = 'tablet/', 'priests/', 'reapers/'
# nif, y of its butt and tip, and its parts: blade (from, to), half thick at its foot, the half width past which it is guard; guard cap; grip (from, to) and its radius; pommel cap
W = dict(
    bane=dict(nif='wonder/bane.nif', y=(-22.1, 98.0), blade=(0, .625), T=.95, xw=(9.5, .59), cap=1.5, grip=(.755, .90), gr=1.30, pom=3.6, mask=2.6),
    windcutter=dict(nif=PR + 'volsung_windcutter.nif', y=(-11.9, 69.7), blade=(0, .66), T=.62, xw=(4.2, .62), cap=1.15, grip=(.75, .925), gr=1.10, pom=1.7, mask=.9),
    sacrifice=dict(nif=PR + 'rahgot_dagger.nif', y=(-9.9, 36.2), blade=(0, .55), T=.42, xw=(3.2, .5), cap=.75, grip=(.65, .90), gr=1.05, pom=1.1, mask=1.0),
    glacier=dict(nif=PR + 'zahkriisos_greatsword.nif', y=(-18.5, 91.5), blade=(0, .655), T=.80, xw=(6.0, .62), cap=1.4, grip=(.752, .925), gr=1.25, pom=1.9, mask=1.5),
    stormblade=dict(nif=PR + 'otar_stormblade.nif', y=(-16.7, 50.5), blade=(0, .60), T=.55, xw=(3.6, .60), cap=1.0, grip=(.775, .94), gr=1.05, pom=1.5, mask=1.1),
    mistblade=dict(nif=PR + 'nahkriin_mistblade.nif', y=(-14.9, 13.3), blade=(0, .63), T=.24, xw=(2.2, .6), cap=.45, grip=(.735, .925), gr=.62, pom=.8, mask=.5),
    griefblade=dict(nif=PR + 'krosis_griefblade.nif', y=(-13.5, 71.8), blade=(0, .63), T=.66, xw=(4.8, .6), cap=1.2, grip=(.755, .935), gr=1.10, pom=1.7, mask=1.1),
    whisperedge=dict(nif=TD + 'whisperedge.nif', y=(-13.0, 71.0), blade=(0, .72), T=.50, xw=(3.2, .7), cap=1.0, grip=(.79, .935), gr=1.05, pom=1.5, mask=.5),
    fallenstar=dict(nif=TD + 'fallenstar.nif', y=(-9.0, 39.0), blade=(0, .63), T=1.0, slope=.55, xw=(9, .6), cap=.8, grip=(.735, .92), gr=1.0, pom=1.1, mask=.35),
    eclipse=dict(nif=TD + 'eclipse.nif', y=(-20.9, 86.0), blade=(0, .195), T=.75, slope=.42, xw=(9, .1), cap=1.0, grip=(.31, .88), gr=1.10, pom=1.5, mask=.4),
    lanternwick=dict(nif=TD + 'lanternwick.nif', y=(-20.8, 47.4), blade=(0, .001), T=.6, xw=(9, .1), cap=1.1, grip=(.085, .915), gr=9, pom=1.1, mask=.25),
    pistonlance=dict(nif=TD + 'pistonlance.nif', y=(-46.7, 66.0), blade=(0, .215), T=.95, slope=.5, xw=(9, .1), cap=1.2, turned=(.215, .47), grip=(.47, .90), gr=1.45, pom=2.6, mask=.4),
    riverstone=dict(nif=TD + 'riverstone.nif', y=(-35.7, 44.0), head=(0, .215), T=.75, edges=[[(0, .28), (.17, .28), (.17, .0), (.26, -.05), (.12, -.05), (-.05, .5)], [(-.02, .5), (.15, .62), (.06, .73), (.05, 1.05), (.30, 1.05), (.30, .80), (.20, .92), (.09, .82)]], cap=1.0, grip=(.255, .92), gr=1.25, pom=1.9, mask=.35),
    sealbreaker=dict(nif=PR + 'hevnoraak_sealbreaker.nif', y=(-36.4, 50.3), head=(0, .285), T=.95, edges=[[(-.05, .17), (.0, .13), (.10, .055), (.22, .05), (.37, .185), (.42, .19), (.42, -.05), (-.05, -.05)], [(-.05, .83), (.0, .87), (.10, .945), (.22, .95), (.37, .815), (.42, .81), (.42, 1.05), (-.05, 1.05)]], cap=1.6, grip=(.315, .86), gr=1.35, pom=2.0, mask=1.2),
    fushammer=dict(nif=TD + 'fushammer.nif', y=(-55.2, 63.2), block=(0, .285), deep=.62, cap=2.0, grip=(.305, .845), gr=1.6, pom=3.2, mask=1.0),
    arcanemaul=dict(nif=PR + 'morokei_maul.nif', y=(-36.4, 66.0), block=(0, .165), deep=.85, cap=1.2, grip=(.215, .885), gr=1.45, pom=2.0, mask=.8),
    keyhammer=dict(nif=PR + 'vahlok_keyhammer.nif', y=(-46.1, 42.4), mace=(0, .265), deep=.78, cap=1.6, grip=(.28, .895), gr=1.45, pom=2.2, mask=.9),
    soulrender=dict(nif=TD + 'soulrender.nif', y=(-14.0, 47.3), mace=(0, .43), deep=.80, cap=.75, grip=(.45, .84), gr=1.10, pom=1.6, mask=.5),
    bound=dict(nif=TD + 'bound.nif', y=(-15.2, 48.5), mace=(0, .33), deep=.85, cap=.9, grip=(.44, .81), gr=1.15, pom=1.5, mask=.7),
    giantclub=dict(nif=TD + 'giantclub.nif', y=(-45.8, 69.0), mace=(0, .30), deep=.92, cap=2.0, grip=(.30, .999), gr=2.2, pom=2.0, mask=.9),
    fetish=dict(nif=TD + 'fetish.nif', y=(-16.0, 40.0), mace=(0, .27), deep=.85, cap=.8, grip=(.27, .93), gr=1.25, pom=.95, mask=.8, thin=True),
    wyrmtooth=dict(nif=RE + 'dragonTeeth.nif', y=(-50.6, 91.6), head=(0, .15), T=.75, edges=[[(.165, .40), (.105, .52), (.125, .72), (.22, 1.02), (.30, 1.0), (.30, .45)]], cap=1.5, grip=(.155, .87), gr=1.30, pom=1.4, mask=.6),
    nightcaller=dict(nif=RE + 'daedric.nif', y=(-50.6, 88.7), head=(0, .135), T=.85, edges=[[(.135, .41), (.115, .46), (.115, .62), (.16, .82), (.24, 1.02), (.32, 1.0), (.32, .41)]], cap=1.7, grip=(.15, .85), gr=1.35, pom=1.9, mask=.8),
    bonereaper=dict(nif=RE + 'Skeleton.nif', y=(-50.6, 84.9), head=(0, .10), T=.75, edges=[[(.115, .28), (.085, .36), (.095, .55), (.13, .78), (.235, 1.02), (.32, 1.0), (.32, .28)]], cap=1.4, grip=(.195, .85), gr=1.30, pom=1.5, mask=1.0),
    wardshield=dict(nif=TD + 'wardshield.nif', y=(-16.6, 24.6), shield=True, cap=1.0, T=.55, mask=.8),
)


def piece(key):
    q = W[key]; work = C.ROOT / 'build/remake' / key; f = work / 'front.png'; im = cv2.imread(str(f)); H, Wd = im.shape[:2]; mk = work / 'mask.png'; m0 = cv2.imread(str(mk), 0) > 127 if mk.exists() else None
    if m0 is None: m0 = C.outline(im[:, :, ::-1], 34, 5)
    xs = np.nonzero(m0.any(0))[0]; a, b = int(xs[0]), int(xs[-1]); L = q['y'][1] - q['y'][0]; sc = (b - a) / L; cx = a + q['y'][1] * sc; gz = q.get('grip', (.4, .6)); r = np.arange(int(a + gz[0] * (b - a)), int(a + gz[1] * (b - a)), 9); cy = float(np.median([np.nonzero(m0[:, x])[0][[0, -1]].mean() for x in r if m0[:, x].any()]))
    if key == 'wardshield': ys = np.nonzero(m0.any(1))[0]; cy = float(ys[[0, -1]].mean())
    k = min(4096 / (Wd + 40), 1.9); hh = next(v for v in (512, 1024, 2048, 4096) if H * k <= v * 1.001 or v == 4096)
    if H * k > hh: k = hh / H
    K = max(18, min(40, 3000 / L)); sheet = dict(size=(4096, hh), at=((Wd - 4096 / k) / 2, (H - hh / k) / 2), k=k)
    p = C.Piece(key, dict(front=f, scale=sc, origin=(cx, cy), K=K, reach=31, dscale=2300 / Wd if Wd > 2700 else .85, edge=mk.exists() is False, mask=lambda U, M: m0, sheet=sheet)); p.L = L; p.q = q; p.a, p.b = a, b
    p.t = (q['y'][1] - p.Y) / L; p.v = p.py / H; return p


def poly(p, pts):
    """a shape told in shares of the picture, as cells"""
    H = p.U.shape[0]; return p.region([(p.a + t * (p.b - p.a), v * H) for t, v in pts])


def shape(p):
    q, d, M, t, X = p.q, p.d, p.M, p.t, p.X; s = p.L / 80; e_ = .9 * s / p.L; I = p.pic / 255; warm = np.clip((g(I[..., 0], 4) / (g(I[..., 2], 4) + .03) - 1.14) / .16, 0, 1) * (g(p.lum, 4) > .22)
    ring = lambda c: np.minimum(p.R, c) * dome(d / np.minimum(p.R, c)); de = np.full_like(d, 99.0)
    if q.get('shield'):
        H = q['T'] * dome(d / 1.1) + .5 * np.clip(p.relief(9, 3.0, -.5, 1.1), -.5, 1.1); return H, de, np.zeros_like(d), np.ones_like(d), warm
    ga, gb = q['grip']; grip = sm(ga - e_, ga + e_, t) * (1 - sm(gb - e_, gb + e_, t)); butt = sm(gb - e_, gb + e_, t); sh = p.shaft(3.2 * s, q=45); H = ring(q['cap']) * (1 - butt) + butt * ring(q['pom']) * .95; keep = np.zeros_like(d)
    if 'turned' in q: a, b = q['turned']; k = sm(a - e_, a + e_, t) * (1 - sm(b - e_, b + e_, t)); H = H * (1 - k) + k * np.maximum(p.turned(.95) * dome(d / .5), ring(1.0))
    if 'blade' in q:
        a, b = q['blade']; xw, tw = q['xw']; k = 1 - sm(b - e_, b + e_, t); k = k * (1 - sm(xw - .4 * s, xw + .4 * s, np.abs(X)) * sm(tw - .12, tw - .08, t)); T = q['T'] * np.interp(t, [0, b * .25, b], [.42, .72, 1.0]); de = np.where(k > .5, d, 99.0)
        Hb = np.minimum(T * dome(d / .35), .015 + q.get('slope', .30) * d); Hb = Hb * (1 - warm * .0) + 0; H = H * (1 - k) + k * Hb; keep = k
    if 'head' in q:
        k = 1 - sm(q['head'][1] - e_, q['head'][1] + e_, t + (0 if p.v.max() < 0 else 0)); k = np.maximum(k, (np.abs(X) > 5.0 * s) * (t < .5)); E = np.zeros(M.shape, bool)
        for pts in q['edges']: E |= poly(p, pts)
        ed = (d < .10) & M & E; de = np.maximum(0, g(C.distance_transform_edt(~ed) / p.K, 1.6) - .05).astype(np.float32); bone = g(warm, 5); Hs = q['T'] * dome(d / .5); Hh = Hs * (1 - bone) + bone * ring(q['cap']) * 1.05; Hh = np.minimum(Hh, .02 + .34 * de); core = np.exp(-(X / (2.6 * s)) ** 4) * p.turned(1.0) * 0 + np.exp(-(X / (3.2 * s)) ** 4) * ring(q['cap']) * 1.1; Hh = np.maximum(Hh, np.minimum(core, .02 + .34 * de)); H = H * (1 - k) + k * Hh; keep = k * (1 - bone)
    if 'block' in q:
        a, b = q['block']; z = (t <= b + .02) & M; hi = np.where(z.any(0), z.argmax(0), 0); lo = np.where(z.any(0), z.shape[0] - 1 - z[::-1].argmax(0), 1); cyc = (hi + lo) / 2; hy = np.maximum((lo - hi) / 2, 1) / p.K; hs = C.gaussian_filter1d(C.median_filter(hy, 9), .25 * p.K); full = np.percentile(hy[z.any(0)], 60); rows = np.arange(M.shape[0])[:, None]; vv = np.clip(np.abs(rows - C.gaussian_filter1d(cyc, .5 * p.K)[None]) / p.K / np.maximum(hs[None], .3), 0, 1)
        Hk = q['deep'] * np.minimum(hs[None], full * 1.15) * (1 - vv ** 5) ** .2; ends = dome(d / (.9 * s)); k = 1 - sm(b - e_, b + e_, t); Hk = Hk * ends; Hk = np.where(warm > .5, np.maximum(Hk, ring(q['cap'])), Hk); H = H * (1 - k) + k * Hk
    if 'mace' in q:
        a, b = q['mace']; k = 1 - sm(b - e_, b + e_, t); big = np.minimum(p.R, 99); R2 = np.maximum(np.minimum(p.R, 6 * s), .15); Hm = np.maximum(ring(q['cap']), q['deep'] * R2 * dome(d / R2))
        if q.get('thin'): Hm = p.turned(q['deep']) * dome(d / .5)
        if p.key == 'giantclub': Hm = p.turned(q['deep']) * dome(d / .8)
        H = H * (1 - k) + k * Hm
    H = H * (1 - grip) + grip * sh
    if q.get('thin'):                                           # (the Fetish's feathers: thin, whatever stands off its shaft and isn't bone)
        off = sm(2.3, 3.0, np.abs(X)) * (t > .15) * (t < .5) * (1 - warm); H = H * (1 - off) + off * (.16 * dome(d / .2) + .05); keep = np.maximum(keep, off)
    return H, de, keep, 1 - np.clip(grip, 0, 1), warm


def sculpt(key):
    p = piece(key); q = p.q; H, de, keep, body, warm = shape(p); s = p.L / 80; d = p.d; mk = q['mask']; steel = keep * (1 - warm)
    det = p.relief(1.1 * s, 6.0 * s, -.32 * s, .55 * s) * (1 - .45 * steel) * (.55 + .45 * body) + p.relief(3.4 * s, 6.5 * s, -.7 * mk, 1.5 * mk) * body * (1 - .72 * steel) * (np.abs(p.X) < 5 * s); fine = np.clip(g(p.lum, .7) - g(p.lum, 4), -.2, .2) * .24 * s ** .5 * (1 - .4 * steel)
    H = np.maximum(H + (det + fine) * sm(0, .3 * s, d) * np.clip(H / (.4 * s), 0, 1) * np.clip(de / (1.0 * s), 0, 1), np.minimum(H, .05))
    p.wrap(.78, lim=5.0 * s, keep=keep, H=H); f = .00185 * p.L; p.mesh(H, fine=f, coarse=2.1 * f, ring=1.05 * f)
    if 'grip' in q:                                              # (the hand closes round it: the grip no thicker than Skyrim's own, eased in and out)
        ga, gb = q['grip']; z = (p.t[:, 0] > ga + .02) & (p.t[:, 0] < gb - .02); r = float(np.percentile(p.half[z], 45)); f_ = min(1.0, q['gr'] / r); tv = (q['y'][1] - p.V[:, 1]) / p.L; w = sm(ga - .012, ga + .012, tv) * (1 - sm(gb - .012, gb + .012, tv)); m = np.interp(p.V[:, 1], p.Y[::-1, 0], p.mid[::-1]); m = np.where(w > 0, m, 0); k = 1 - (1 - f_) * w; p.V[:, 0] = np.where(w > 0, m + (p.V[:, 0] - m) * k, p.V[:, 0]); p.V[:, 2] *= k; print(key, 'grip %.2f -> %.2f' % (r, r * f_))
    p.dev = p.at(np.minimum(de, 99)); p.dep = de; c = np.sort(p.V[p.F][:, :, 1].mean(1)); n = int(np.ceil(len(c) / 56000)); p.cuts = [float(c[int(len(c) * i / n)]) for i in range(1, n)]; Yg = [q['y'][1] - v * p.L for v in q.get('grip', (2, 2))]
    def metal(I, L0, X_, Y_): L = .35 * L0 + .65 * g(L0, 6); wm = np.clip((I[..., 0] - I[..., 2] * 1.10) * 7, 0, 1); br = ((I[..., 0] - I[..., 2]) > .12) & (key in ('pistonlance', 'eclipse', 'bane')); hand = (Y_ < Yg[0]) & (Y_ > Yg[1]) & (key not in ('eclipse', 'lanternwick', 'pistonlance')); v = (.14 + .85 * np.clip(L - .12, 0, .75)) * (1 - wm) + .06 * wm; v = np.where(br, .22 + .6 * L, v); return np.where(hand, .05, v)
    p.sheet(metal, f'remake/{key}4k', nk=.85, sharp=.18); return p


def build(key):
    p = sculpt(key); nif = p.work / 'new.nif'; keep = p.work / 'base.nif'
    if not keep.exists(): shutil.copy(C.MESH / W[key]['nif'], keep)
    shutil.copy(keep, nif); names = [l.split("'")[1] for l in C.run(C.T / 'nifdump', nif).splitlines() if l.strip().startswith('shape ')]; like = next(n for n in names if n.startswith('M') and 'Emit' not in n and '_' not in n) if any(n.startswith('M') and '_' not in n for n in names) else names[0]; made = p.add(nif, like, 'RM', cuts=p.cuts); C.run(C.T / 'nifdrop', nif, nif, *names, 'PSYS'); C.run(C.T / 'nifprune', nif, 'PSYS', 'EmitBox', 'EME_', 'EMC_')
    np.savez_compressed(p.work / 'piece.npz', V=p.V, N=p.N, F=p.F, UV=p.UV, de=p.dev, dep=p.dep.astype(np.float16), view=np.array([p.x0, p.y1, p.K, p.sc, p.cx, p.cy, p.sg]), at=np.array(p.spec['sheet']['at']), size=np.array(p.spec['sheet']['size']), k=p.spec['sheet'].get('k', 1), Mp=p.Mp)
    print(key, made, C.run(C.T / 'meshaudit', nif).strip().splitlines()[-1], flush=True)


if __name__ == '__main__':
    for k in sys.argv[1:]: build(k)
