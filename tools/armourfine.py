"""armourfine.py - the class armour sharp up close (Noah, Dec 23, 19:22: "I also noticed the armor texture quality looks blurry up close can you please refine the textures"). In first person a
sleeve fills the screen with paint made for ten steps away: his pictures hold about 20 dots a unit there, and between them only the upscaler's smear. His design and colours stay exactly;
what each part is made of is put into it at the sheet's own full sharpness - wool and linen by the thread (a real over-and-under weave, uneven yarn), leather by its grain and creases,
metal by its brushing, pits and scratches - in the paint and in the relief the light plays on; edges of plate, knotwork and runes drawn tight. The gauntlets go to 4K, and the sleeves you
see in first person get a sheet of their own.
    python3 tools/armourfine.py <alchemist|battlemage|necromancer|doomcaller> [look|dds]"""
import cv2, numpy as np, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT / 'tools'))
MOD = dict(alchemist='alcharmour', battlemage='magearmour', necromancer='necroarmour', doomcaller='doomarmour')
CLOTH = {'battlemage': ('robe', 'collar', 'sleeve', 'cowl', 'legs'), 'alchemist': ('sleeve', 'legs', 'gamb', 'skirtf', 'cloakb', 'sidec', 'cowl', 'shawl', 'hood'), 'necromancer': ('skirt', 'cloak', 'hood', 'legs', 'front', 'mantle'), 'doomcaller': ('cloak', 'mantle', 'hood', 'skirt', 'skirt_under')}
UPX = {'gauntlets': 2}; GREY = [.13, 40]   # (what counts as bare iron: how grey, how bright)
def noise(h, w, s, sd, k=1):
    """soft noise with its features s pixels across"""
    r = np.random.default_rng(sd).normal(0, 1, (int(h / s) + 4, int(w / s) + 4)).astype(np.float32); a = cv2.resize(r, (int(r.shape[1] * s), int(r.shape[0] * s)), interpolation=cv2.INTER_CUBIC)[:h, :w]; return a / a.std()
def weave(U, V, f, sd):
    """threads f to the unit over and under one another: height 0..1, and how much of each yarn is seen"""
    h, w = U.shape; wob = noise(h, w, 34, sd) * .10; a, b = U * f + wob, V * f + noise(h, w, 34, sd + 1) * .10
    ia, ib = np.floor(a), np.floor(b); fa, fb = a - ia - .5, b - ib - .5; q = (ia + ib) % 4; over = q < 2   # (a twill: over two and under two, each row a step on - the slanting ribs of good wool)
    run = np.where(over, (q + (fb + .5)) / 2, ((ia + ib) % 4 - 2 + (fa + .5)) / 2); belly = np.sqrt(np.clip(np.sin(np.clip(run, .02, .98) * np.pi), 0, 1)); warp, weft = np.sqrt(np.clip(1 - (fa * 1.9) ** 2, 0, 1)), np.sqrt(np.clip(1 - (fb * 1.9) ** 2, 0, 1))
    H = np.where(over, warp * (.55 + .45 * belly), weft * (.42 + .36 * belly)); yarn = np.where(over, np.sin(ia * 12.99 + 4.1) * 43758.5, np.sin(ib * 78.23 + 1.7) * 23421.6); yarn = yarn - np.floor(yarn)
    fib = cv2.GaussianBlur(np.random.default_rng(sd + 2).normal(0, 1, (h, w)).astype(np.float32), (0, 0), .8); fib /= fib.std(); return cv2.GaussianBlur(H.astype(np.float32), (0, 0), .6), (yarn - .5).astype(np.float32), fib
def grain(h, w, s, sd):
    """leather: fine soft pebbles s pixels across, close together, a few long shallow creases wandering through"""
    r = np.random.default_rng(sd).normal(0, 1, (h, w)).astype(np.float32); a = cv2.GaussianBlur(r, (0, 0), s * .30) - cv2.GaussianBlur(r, (0, 0), s * .62); a /= a.std(); a = np.tanh(a * .9 + .35)
    q = np.abs(noise(h, w, s * 9, sd + 1) + .35 * noise(h, w, s * 3, sd + 2)); cr = np.exp(-(q / .045) ** 2) * np.clip(noise(h, w, s * 14, sd + 8) - .2, 0, 1); return a * .5 + .5 - cr * .3
def tighten(c, n=6, k=.22):
    """soft edges drawn together into sharp ones (a shock filter: each side of an edge pulled to its own colour, nothing overshooting)"""
    c = c.astype(np.float32)
    for _ in range(n):
        g = cv2.GaussianBlur(c.mean(2), (0, 0), 1.3); L = cv2.Laplacian(g, cv2.CV_32F, ksize=3); s = np.clip(L / 1.2, -1, 1)[..., None]
        hi, lo = cv2.dilate(c, np.ones((3, 3), np.uint8)), cv2.erode(c, np.ones((3, 3), np.uint8)); c = c + k * np.where(s < 0, (hi - c) * -s, (lo - c) * s)
    return cv2.GaussianBlur(c, (0, 0), .55)
def refine(c, nm, U, V, kind, ppu, sd):
    """one part: c its paint (BGR 0-255), nm its relief (RGB 0-255), U V its place in units, ppu dots a unit"""
    h, w = c.shape[:2]; c = c.astype(np.float32); L = c @ np.array([.114, .587, .299], np.float32); mx, mn = c.max(2), c.min(2); sat = (mx - mn) / np.maximum(mx, 8); warm = np.clip((c[..., 2] - c[..., 0] * 1.18 - 6) / 16, 0, 1)
    Lb = cv2.GaussianBlur(L, (0, 0), 3); gold = cv2.GaussianBlur(warm * np.clip((Lb - 46) / 34, 0, 1), (0, 0), 1.2); pale = cv2.GaussianBlur(np.clip((L - 88) / 40, 0, 1) * np.clip(1 - sat * 2.2, 0, 1), (0, 0), 1.2)
    grey = cv2.GaussianBlur(np.clip((GREY[0] - sat) / .05, 0, 1) * np.clip((Lb - GREY[1]) / 14, 0, 1), (0, 0), 2.) if kind == 'hide' else 0; metal = np.clip(gold + grey + pale * (.9 if kind != 'cloth' else .35), 0, 1) if kind != 'metal' else np.ones((h, w), np.float32); cloth = (1 - metal) if kind == 'cloth' else np.zeros((h, w), np.float32); hide = np.clip(1 - metal - cloth, 0, 1)
    sharp = tighten(c); z = float(np.clip(ppu / 26, 1, 3)); q = cv2.resize(c, None, fx=1 / z, fy=1 / z, interpolation=cv2.INTER_AREA); q = cv2.bilateralFilter(cv2.bilateralFilter(q, 9, 18, 5), 9, 14, 5); base = cv2.resize(q, (w, h), interpolation=cv2.INTER_CUBIC)   # (the upscaler's worms smoothed out of the plain stuff, the folds and edges left)
    edge = np.clip(cv2.GaussianBlur(np.abs(cv2.Laplacian(cv2.GaussianBlur(L, (0, 0), 1.6), cv2.CV_32F)), (0, 0), 1.5) / 5, 0, 1); keep = np.clip(metal + edge * (.12 if kind == 'cloth' and ppu > 40 else .5), 0, 1)[..., None]; c = sharp * keep + base * (1 - keep)
    f = min(ppu / 5., 8.); Hc, yarn, fib = weave(U, V, f, sd); p = max(ppu, 8.)
    gr = grain(h, w, max(4., p * .085), sd + 3); gr2 = noise(h, w, max(2., p * .05), sd + 4)
    br = cv2.GaussianBlur(np.random.default_rng(sd + 5).normal(0, 1, (h, w)).astype(np.float32), (0, 0), sigmaX=.7, sigmaY=max(6, p * .55)); br /= br.std(); pit = np.clip(noise(h, w, max(3., p * .12), sd + 6) - 1.75, 0, 1); r = np.random.default_rng(sd + 7); sc = np.zeros((h, w), np.uint8)
    for _ in range(int(h * w / 9000)): x, y, a, l = r.uniform(0, w), r.uniform(0, h), r.uniform(0, 3.14), r.uniform(.3, 1.6) * p; cv2.line(sc, (int(x), int(y)), (int(x + l * np.cos(a)), int(y + l * np.sin(a))), int(r.uniform(40, 200)), 1, cv2.LINE_AA)
    sc = sc.astype(np.float32) / 255
    m = 1 + cloth * ((Hc - .58) * .60 + yarn * .13 + fib * .055) + hide * ((gr - .62) * .22 + gr2 * .03) + metal * (br * .055 + sc * .30 - pit * .45); out = c * m[..., None]
    H = cloth * (Hc * 1.25 + yarn * .15 + fib * .05) + hide * (gr * .75 + gr2 * .08) + metal * (br * .09 - sc * .5 - pit * .9 + 0 * L); H = H * min(1.5, max(.7, p / 24)); H = cv2.GaussianBlur(H, (0, 0), .55)
    o = nm.astype(np.float32) / 127.5 - 1; o[..., :2] = cv2.GaussianBlur(o[..., :2], (0, 0), 1.0) * (1 - keep) + o[..., :2] * keep; gx, gy = cv2.Sobel(H, cv2.CV_32F, 1, 0) / 4, cv2.Sobel(H, cv2.CV_32F, 0, 1) / 4
    o[..., 0] -= gx * .85; o[..., 1] -= gy * .85; o[..., 2] = np.maximum(o[..., 2], .2); o /= np.linalg.norm(o, axis=2, keepdims=True); return np.clip(out, 0, 255), (o * .5 + .5) * 255, dict(metal=metal, cloth=cloth, hide=hide)
def uv_units(D, p, w, h):
    P = D.up(p['P'], w, h); pw, ph = np.linalg.norm(np.gradient(P, axis=1), axis=2), np.linalg.norm(np.gradient(P, axis=0), axis=2); U = np.cumsum(np.broadcast_to(np.median(pw, 0)[None], (h, w)), 1).astype(np.float32); V = np.cumsum(np.broadcast_to(np.median(ph, 1)[:, None], (h, w)), 0).astype(np.float32)
    return U, V, 1 / max(1e-4, float(np.median(np.sqrt(pw * ph))))
def kind(set_, p): return 'cloth' if p['name'].replace('_r', '') in CLOTH[set_] else 'metal' if p['tile'] in ('steel', 'plate', 'metal') else 'hide'
def up2(a, k, inter=cv2.INTER_LANCZOS4): return a if k == 1 else cv2.resize(a, None, fx=k, fy=k, interpolation=inter)
def run(set_, only=None):
    sys.argv = ['x']; M = __import__(MOD[set_]); D = getattr(M, 'D', M); W = D.W; F = W / 'fine'; F.mkdir(exist_ok=True); ps = D.pieces(); D.pack(ps); info = {}
    for pc in D.SHEETS:
        if pc == 'bone' or only and pc not in only: continue
        k = UPX.get(pc, 1); src = [cv2.imread(str(W / f'{pc}_{q}.png'), -1) for q in ('d', 'n', 'rune', 'edge')]; d, n = up2(src[0], k), up2(src[1], k); n = n[..., ::-1].copy()
        for i, p in enumerate([p for p in ps if p['piece'] == pc]):
            x, y = [v * k for v in p['at']]; w, h = [v * k for v in p['size']]; U, V, ppu = uv_units(D, p, w, h); sl = np.s_[y:y + h, x:x + w]; c, m, _ = refine(d[sl][..., :3], n[sl], U, V, kind(set_, p), ppu, 11 + i * 17); d[sl][..., :3] = c; n[sl] = m; print(set_, pc, p['name'], kind(set_, p), '%.0f dots a unit' % ppu, flush=True)
        if pc == 'gauntlets':
            x, y = [v * k for v in D.GLOVE['at']]; w, h = [v * k for v in D.GLOVE['size']]; ppu = 62. * k / 2; U, V = np.meshgrid(np.arange(w, dtype=np.float32) / ppu, np.arange(h, dtype=np.float32) / ppu); sl = np.s_[y:y + h, x:x + w]; c0 = d[sl][..., :3].astype(np.float32)
            if set_ != 'doomcaller':   # (the glove was the picture's hand pulled along the fingers into streaks: its own colours, laid on as plain worn leather)
                lo = cv2.resize(cv2.GaussianBlur(cv2.resize(c0, (w // 8, h // 8), interpolation=cv2.INTER_AREA), (0, 0), 16), (w, h)); md = np.median(c0.reshape(-1, 3), 0) * 1.12; c0 = (md * .85 + lo * .15) * (1 + .07 * noise(h, w, 150, 41) + .06 * noise(h, w, 18, 42) + .05 * noise(h, w, 6, 43))[..., None]; n[sl] = [128, 128, 255]
            c, m, _ = refine(np.clip(c0, 0, 255), n[sl], U, V, 'hide', 34. * k / 2 * 2, 7); d[sl][..., :3] = c; n[sl] = m
        cv2.imwrite(str(F / f'{pc}_d.png'), d); cv2.imwrite(str(F / f'{pc}_n.png'), n[..., ::-1]); [cv2.imwrite(str(F / f'{pc}_{q}.png'), up2(a, k, cv2.INTER_CUBIC)) for q, a in zip(('rune', 'edge'), src[2:])]
SW, SH = 4096, 2048   # (the first-person sleeves' own sheet)
def sleeves(set_):
    """the sleeve cut out of the cuirass's sheet and made again at four times the sharpness"""
    sys.argv = ['x']; M = __import__(MOD[set_]); D = getattr(M, 'D', M); W = D.W; F = W / 'fine'; ps = D.pieces(); D.pack(ps); p = [p for p in ps if p['name'] == 'sleeve'][0]; x, y = p['at']; w, h = p['size']; W_, H_ = D.SHEETS['cuirass']; E = 4
    src = {q: cv2.imread(str(W / f'cuirass_{q}.png'), -1) for q in ('d', 'n', 'rune', 'edge')}; c0 = cv2.cvtColor(src['d'], cv2.COLOR_BGRA2RGBA); c0 = D.TONE('cuirass', c0) if D.TONE else c0; src['d'] = cv2.cvtColor(c0, cv2.COLOR_RGBA2BGRA)
    x0, y0, x1, y1 = x - E, y - E, x + w + E, y + h + E; x0, y0 = max(0, x0), max(0, y0); cut = lambda a, i=cv2.INTER_LANCZOS4: cv2.resize(a[y0:y1, x0:x1], (SW, SH), interpolation=i); d, n = cut(src['d']), cut(src['n'])[..., ::-1].copy()
    U, V, _ = uv_units(D, p, w, h); pad = lambda a: cv2.resize(cv2.copyMakeBorder(a, y - y0, E, x - x0, E, cv2.BORDER_REPLICATE), (SW, SH), interpolation=cv2.INTER_LINEAR); U, V = pad(U), pad(V); ppu = 1 / float(np.median(np.sqrt(np.abs(np.gradient(U, axis=1) * np.gradient(V, axis=0)))))
    k0 = kind(set_, p); c, m, _ = refine(d[..., :3], n, U, V, k0, ppu, 91); print(set_, 'first-person sleeves', k0, '%.0f dots a unit' % ppu); d = np.dstack([c, np.full((SH, SW), 255, np.float32)]).astype(np.uint8)
    cv2.imwrite(str(F / 'sleeve1p_d.png'), d); cv2.imwrite(str(F / 'sleeve1p_n.png'), m[..., ::-1].astype(np.uint8)); [cv2.imwrite(str(F / f'sleeve1p_{q}.png'), cut(src[q], cv2.INTER_CUBIC)) for q in ('rune', 'edge')]
    return x0 / W_, y0 / H_, x1 / W_, y1 / H_
def dds(set_, box):
    """the sheets written, and the first-person sleeves' models moved to theirs"""
    import subprocess; sys.argv = ['x']; M = __import__(MOD[set_]); D = getattr(M, 'D', M); D.W = D.W / 'fine'; t0, m0 = D.TONE, D.MATTE; D.TONE = (lambda pc, c: c if pc == 'sleeve1p' else t0(pc, c)) if t0 else None; D.MATTE = (lambda q, pc: m0(q, 'cuirass' if pc == 'sleeve1p' else pc)) if m0 else None
    D.SHEETS = {**{k: v for k, v in D.SHEETS.items() if k != 'bone'}, 'sleeve1p': (SW, SH)}; D.textures()
    A = ROOT / 'assets/fx/Meshes/CurseOfAlduin/armour' / set_; subprocess.run(['/home/claude/tools/uvmap', *map(str, box), 'cuirass', 'sleeve1p', *map(str, sorted(A.glob('cuirass_*_1p_*.nif')))], check=True, stdout=subprocess.DEVNULL)
if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == 'necromancer': GREY[:] = [.30, 26]   # (its iron is a violet black)
    if 'dds' in a: run(a[0]); dds(a[0], sleeves(a[0]))
    elif 'sleeve' in a: sleeves(a[0])
    else: run(a[0], a[1:])
