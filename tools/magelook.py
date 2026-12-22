"""(Noah, Dec 21, 20:52) the Battle-mage's looks.

The Carian Wand: "make it the same tier steps looks as the sickle and scythe" (tools/necrolook.py), on the model made again from his picture
(tools/wandmodel.py), in the picture's own blue:
  Base         just the weapon - nothing lit
  Tier I       Wand_glow, Wand_gem_glow: the stars, moons and constellations down the shaft and the fractures inside the crystal pulse blue
  Tier II      PSYS_t2_*: blue mist and fine motes off the crystal, its claws' setting and the upper stars
  Legendary    Wand_edge_et3: the crystal's cut edges and the claws' points glow
  casting      (21:28: "it needs casting visuals too in sync with the projectiles shot and the wand sound effects") at every tier:
               Wand_charge0-5  the shaft's star-charts lit one after another from the hand up, over the cast's own arm (0.31 s)
               PSYS_cast_in    fine stars drawn in to the crystal as it fills, and while it is held
               Wand_flare_*    the crystal's cracks and cut edges flaring with every shot, on the frame its sound plays
               fx/carian_flash.nif, carian_sparks.nif   the wand's own eight-pointed star opening at the tip, and sparks thrown the shot's way
               (src/WeaponFx.cpp WandCastLight; they take the place of the old wand_cast_* sheets)

    python3 tools/magelook.py wand
"""
import json, sys
import numpy as np, cv2
from PIL import Image
import necrolook as K
from necrolook import S, T, MESH, TEX, dds, paint, lum, comps, shell, write, graft, sysd, clusters, f2, el
WORK = K.ROOT / 'build/magelook'; K.WORK = WORK
BLUE, DEEP, PALE = (0.24, 0.50, 1.0), (0.08, 0.24, 0.85), (0.55, 0.78, 1.0)
CAST = (0.30, 0.58, 1.0)     # (the cast's own light: a clear blue, never burning out to white)
rng = np.random.default_rng(2052)


STARS = [(1871, 491, 370, 92, 215), (103, 482, 235, 78, 130), (3860, 490, 260, 150, 150), (1652, 482, 88, 48, 20), (2098, 482, 88, 48, 20)]


def wand_glow():
    """the shaft's sheet: the picture's own stars, crescents and star-charts, found in its paint"""
    import wandmodel as M
    D = paint(WORK / 'wand_grip_d.png'); H, W = D.shape[:2]; L = lum(D); y = M.LIP + (M.yof(4923.0) - M.LIP) * (np.arange(H) + .5) / H
    hsv = cv2.cvtColor((D * 255).astype(np.uint8), cv2.COLOR_RGB2HSV); blue = ((np.abs(hsv[..., 0].astype(int) - 109) < 13) & (hsv[..., 1] > 95)).astype(np.uint8)
    G = np.zeros((H, W), np.float32); at = lambda q: int((M.LIP - q) / (M.LIP - M.yof(4923.0)) * H)
    # the enamel's emblems: what is pale inside the blue
    for hi, lo in ((32.3, 29.0), (19.0, 2.6), (-11.0, -14.6)):
        s = np.s_[at(hi):at(lo)]; b = cv2.morphologyEx(comps(blue[s], 1500).astype(np.uint8), cv2.MORPH_CLOSE, el(121)); b = cv2.erode(b, el(9))
        m = np.clip((L[s] - .50) / .16, 0, 1) * b * (hsv[s][..., 1] < 110); k = comps(m > .3, 420)
        # (the frames' rims are pale too: an emblem lies wholly inside the blue)
        n, lab, st, _ = cv2.connectedComponentsWithStats((k > 0).astype(np.uint8), 8); edge = cv2.morphologyEx(b, cv2.MORPH_GRADIENT, el(5)) > 0
        for i in range(1, n):
            q = lab == i
            if (q & edge).sum() > 0.045 * q.sum(): k[q] = 0
        k = k & (np.array([st[i, 2] > 430 and st[i, 3] < 260 for i in range(n)])[lab] if hi == 19.0 else False)                    # (the two crescents)
        G[s] = np.maximum(G[s], cv2.GaussianBlur(m * k, (0, 0), 1.0))
    # the eight-pointed stars, each on its own place (its middle, and its long, short and slanting arms, in sheet texels), lit where the paint has metal
    yy, xx = np.mgrid[0:H, 0:W // 2].astype(np.float32)
    for cy, cx, up, ac, dg in STARS:
        a = np.arctan2(yy - cy, (xx - cx)); r = np.hypot(yy - cy, xx - cx); k = np.round(a / (np.pi / 4)); arm = np.where(k % 2 != 0, dg, np.where(k % 4 == 0, up, ac)); t = a - k * np.pi / 4
        al, off = r * np.cos(t), np.abs(r * np.sin(t)); q = np.clip((np.maximum(0, 1 - al / arm) * arm * .085 + 1.5 - off) / 2.5, 0, 1) * (al < arm)
        q = q * np.clip((L[:, :W // 2] - .14) / .2, .35, 1); G[:, :W // 2] = np.maximum(G[:, :W // 2], q); G[:, W // 2:] = np.maximum(G[:, W // 2:], q[:, ::-1])
    # the star-charts on the wood: each star and the lines that join them
    for hi, lo in ((25.6, 17.9), (3.6, -8.3)):
        s = np.s_[at(hi):at(lo)]; g = cv2.GaussianBlur(L[s], (0, 0), 1.2); bh = cv2.morphologyEx(g, cv2.MORPH_BLACKHAT, el(33)); m = np.clip((bh - .11) / .16, 0, 1); q = D[s]
        star = ((q[..., 2] > q[..., 0] * 1.18) & (q[..., 2] > .25)).astype(np.uint8); star = comps(star, 40); m = np.maximum(m, cv2.GaussianBlur(star.astype(np.float32), (0, 0), 2) * .9)
        near = cv2.dilate(star.astype(np.uint8), el(61)); k = comps(m > .25, 160, 90) * 1.0; G[s] = np.maximum(G[s], m * k * (0.55 + 0.45 * near))
    return D, G


def star_shape(L, name, tex, col, scale, arms, w, roll=0.0):
    """an eight-pointed star of light across the shot's way (+Y): each arm a keen sliver, bright down its middle, nothing at its edge"""
    L.append(f'shape {name} tex={tex} color={f2(col)},1 scale={scale} blend=add single=0'); b = 0
    for k in range(8):
        a = k * np.pi / 4 + roll; ln = arms[0] if k % 2 == 0 else arms[1]; d, n = np.array([np.sin(a), 0, np.cos(a)]), np.array([np.cos(a), 0, -np.sin(a)])
        for r, half, al in ((0, w * .55, 1.0), (ln * .12, w, 1.0), (ln * .45, w * .45, .7), (ln, 0.01, 0.0)):
            for s_, m in ((-1, 0), (0, 1), (1, 0)): q = d * r + n * half * s_; L.append('v %.4f %.4f %.4f .5 .5 1 1 1 %.3f' % (*q, al * m))
        for i in range(3):
            for j in range(2): c = b + i * 3 + j; L += [f't {c} {c + 3} {c + 4}', f't {c} {c + 4} {c + 1}']
        b += 12


def cast_fx(white):
    fx = MESH / 'fx'; base = fx / 'soul_wisp0.nif'; shapes = tuple(l.split()[1] for l in S.run(T / 'nifshapes', base).splitlines() if l.startswith('shape')); L = []
    star_shape(L, 'Star_blue', white, BLUE, 1.3, (6.2, 3.2), .42); star_shape(L, 'Star_core', white, PALE, 0.9, (3.4, 1.7), .16); write(L, base, fx / 'carian_flash.nif', shapes)
    out = fx / 'carian_sparks.nif'; S.run('cp', fx / 'soul_wisps.nif', out); write([], out, out, ('Emit_', 'PSYS')); P = rng.normal(0, .5, (60, 3))
    graft(out, [sysd('PSYS_sparks', 'mote', P, 700, (.26, .09), (.075, .025), (95, 45), 0, CAST, 1.0, 1.9, (0, 1, 0), (.42, .3), fade=(.02, .7), scale=(1.0, .3), once=.05),
                sysd('PSYS_dust', 'mote', P, 300, (.5, .15), (.06, .02), (16, 10), -10, BLUE, 1.0, 1.8, fade=(.05, .6), once=.06)], 'wand_sparks')


def wand():
    src, nif = WORK / 'wand_new.nif', MESH / 'classweap/wand.nif'; import wandmodel as M
    D, G = wand_glow(); G = np.clip(G, 0, 1)
    dds(D, TEX / 'wand_grip_d.dds'); C = paint(WORK / 'wand_d.png'); dds(C, TEX / 'wand_d.dds')
    for n in ('wand_grip_n', 'wand_n'): S.run('convert', WORK / f'{n}.png', '-define', 'dds:compression=dxt5', '-define', 'dds:mipmaps=12', TEX / f'{n}.dds')
    for n in ('wand_grip_g', 'wand_g'): dds(np.zeros((32, 32), np.float32), TEX / f'{n}.dds', mips=1)
    # the crystal's fractures: thin branching cracks of light up from the claws, brightest at its heart
    F = np.zeros((1024, 2048), np.float32); w = 2048 / 6
    def crack(x, y, a, n, wd, lo, hi):
        for _ in range(n):
            a += rng.normal(0, .42); a = np.clip(a, -2.5, -.65); st = rng.uniform(16, 44); x2, y2 = np.clip(x + np.cos(a) * st, lo, hi), y + np.sin(a) * st
            cv2.line(F, (int(x * 8), int(y * 8)), (int(x2 * 8), int(y2 * 8)), float(np.clip(1.15 - (900 - y) / 900, .15, 1)), max(1, int(wd)), cv2.LINE_AA, 3); x, y = x2, y2; wd *= .9
            if rng.random() < .38 and n > 4: crack(x, y, a + rng.choice([-1, 1]) * rng.uniform(.6, 1.1), n // 2, wd * .7, lo, hi)
            if y < 60: break
    for f in range(6):
        for _ in range(2): crack((f + rng.uniform(.3, .7)) * w, 980, -np.pi / 2, 19, 4.5, f * w + 26, (f + 1) * w - 26)
    F = np.clip(F + .55 * cv2.GaussianBlur(F, (0, 0), 7) + .5 * cv2.GaussianBlur(F, (0, 0), 26), 0, 1)
    F2 = np.zeros((2048, 2048), np.float32); F2[:1024] = F
    gt, ct = dds(G, TEX / 'wand_starglow.dds'), dds(F2, TEX / 'wand_gemglow.dds')
    write([], src, nif, ('Emit_', 'PSYS', 'Wand_', 'wand_cast', 'EME_', 'EMC_'))
    S.run(T / 'nifobj', nif, WORK / 'wand.obj'); V, Tc, N, Gr = S.load_obj(WORK / 'wand.obj'); g = lambda n: [k for k in Gr if k.startswith(n)]
    fat = cv2.dilate(G, el(25)); L = []; P_ = 'pulse=2.80,0.15,1.25'
    n1 = shell(L, 'Wand_glow', f'tex={gt} color={f2(BLUE)},1 scale=1.5 blend=add single=0 {P_}', V, Tc, N, Gr, g('MW_shaft'), lambda f: S.texel(fat, Tc[f[:, 1]]).max() > .02, lambda v, t: 1.0, 0.012)
    shell(L, 'Wand_gem_glow', f'tex={ct} color={f2(BLUE)},1 scale=1.6 blend=add single=0 {P_}', V, Tc, N, Gr, g('MW_gem'), lambda f: True, lambda v, t: 1.0, 0.012)
    # the cast: the shaft's charts in six lengths from the hand to the bell; the crystal's cracks again, for the flare
    for i in range(6):
        lo, hi = 2.6 + i * 5.0, 2.6 + (i + 1) * 5.0
        shell(L, f'Wand_charge{i}', f'tex={gt} color={f2(CAST)},1 scale=0.0 blend=add single=0', V, Tc, N, Gr, g('MW_shaft'), lambda f: lo <= V[f[:, 0], 1].mean() < hi and S.texel(fat, Tc[f[:, 1]]).max() > .02, lambda v, t: 1.0, 0.018)
    shell(L, 'Wand_flare_in', f'tex={ct} color={f2(CAST)},1 scale=0.0 blend=add single=0', V, Tc, N, Gr, g('MW_gem'), lambda f: True, lambda v, t: 1.0, 0.018); fl = len(L)
    # Legendary: a hair of light along every cut edge of the crystal, soft to either side on its own facets; and the claws' keen last third
    white = dds(np.ones((32, 32), np.float32), TEX / 'wand_edgeline.dds', mips=1)
    L.append(f'shape Wand_edge_et3 tex={white} color={f2(PALE)},1 scale=1.8 blend=add single=0 pulse=3.6,0.75,1.25'); b = 0; Q = M.gem_points(); E = []
    for f in range(6):
        h = (f + 1) % 6
        for i in range(3):
            q = [Q[i][f], Q[i][h], Q[i + 1][h], Q[i + 1][f]] if i < 2 else [Q[2][f], Q[2][h], Q[3][0]]; c = np.mean(q, 0); m = np.cross(q[1] - q[0], q[2] - q[0]); m /= np.linalg.norm(m); m *= np.sign(m @ (c * [1, 0, 1]))
            for k in range(len(q)):
                A, B = q[k], q[(k + 1) % len(q)]
                if i == 0 and k == 0: continue                                       # (down inside the bell)
                t = (B - A) / np.linalg.norm(B - A); u = np.cross(m, t); u *= np.sign(u @ (c - A)); ln = np.linalg.norm(B - A); E.append((A, B))
                for d, a in ((0, 1.0), (.035, .75), (.09, .28), (.20, 0)):
                    for p, s_ in ((A, 1), (B, -1)):
                        p = p + t * s_ * min(d, ln * .4) + u * d + m * .014; L.append('v %.4f %.4f %.4f .5 .5 1 1 1 %.2f' % (*p, a))
                for r in range(3): a = b + r * 2; L.extend([f't {a} {a + 1} {a + 3}', f't {a} {a + 3} {a + 2}'])
                b += 8
    ei = next(i for i, l in enumerate(L) if l.startswith('shape Wand_edge_et3')); L += [f'shape Wand_flare_edge tex={white} color={f2(CAST)},1 scale=0.0 blend=add single=0'] + L[ei + 1:]
    write(L, nif, nif)
    L = []; shell(L, 'Wand_claw_et3', f'tex={white} color={f2(PALE)},1 scale=1.3 blend=add single=0 pulse=3.6,0.75,1.25', V, Tc, N, Gr, g('MW_claw'), lambda f: V[f[:, 0], 1].min() > 34.6,
                  lambda v, t: float(np.clip((V[v, 1] - 34.7) / 1.5, 0, 1) ** 1.6) * (1.0 if min(abs(Tc[t, 0]), abs(Tc[t, 0] - .5)) < .06 else .25), 0.01); write(L, nif, nif)
    # Tier II: born on the crystal, and more sparsely on the bell's and the upper charts' stars
    fc = np.concatenate([Gr[k] for k in g('MW_gem')]); tri = V[fc[:, :, 0]]; ar = np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1); i = rng.choice(len(tri), 1500, p=ar / ar.sum()); r = rng.random((1500, 2)); s_ = np.sqrt(r[:, :1])
    gem = tri[i, 0] * (1 - s_) + tri[i, 1] * s_ * (1 - r[:, 1:]) + tri[i, 2] * s_ * r[:, 1:]; gem = gem[gem[:, 1] > 33]
    F_ = np.concatenate([Gr[k] for k in g('MW_shaft')]); c = V[F_[:, :, 0]].mean(1); k = (S.texel(G, Tc[F_[:, :, 1]].mean(1)) > .3) & (c[:, 1] > 9); st = c[k]; sy = []
    for tag, Ps, sh in (('gem', clusters(gem, 3), 1.0), ('star', clusters(st, 5), .55)):
        for j, q in enumerate(Ps):
            for kit, idle, fight, life, size, speed, grav, tint, al, hot in (('mist', 6, 15, (1.7, .4), (.75, .2), (.7, .4), 1.0, DEEP, .40, 1.1), ('mote', 30, 80, (1.4, .4), (.085, .03), (1.1, .7), 1.4, BLUE, 1.0, 1.8)):
                for when, rt in (('i', idle), ('f', fight - idle)): sy.append(sysd(f'PSYS_t2_{when}_{kit}_{tag}{j}', kit, q, rt * sh / len(Ps), life, size, speed, grav, tint, al, hot, (0, 1, 0) if kit == 'mist' else None, (.6, .4) if kit == 'mist' else None))
    th = rng.uniform(0, 2 * np.pi, 500); ph = rng.uniform(-1, 1, 500); rr = rng.uniform(4.2, 6.6, 500); ball = np.c_[rr * np.sqrt(1 - ph ** 2) * np.cos(th), 36.0 + rr * ph * .9, rr * np.sqrt(1 - ph ** 2) * np.sin(th)]
    cin = sysd('PSYS_cast_in', 'mote', ball, 85, (.42, .1), (.06, .022), (0, 0), 95, CAST, 1.0, 1.9, fade=(.25, .3), scale=(1.0, .45)); sy.append(cin)
    graft(nif, sy, 'wand')
    # (graft's own list has no `attract`: written in, and the systems laid again)
    q = (WORK / 'wand_psys.txt').read_text().replace('sys PSYS_cast_in ', 'sys PSYS_cast_in ', 1).split('\n'); i = next(i for i, l in enumerate(q) if l.startswith('sys PSYS_cast_in')); q.insert(i + 1, 'set attract 0 36.2 0'); (WORK / 'wand_psys.txt').write_text('\n'.join(q))
    write([], nif, nif, ('Emit_', 'PSYS')); print(S.run(T / 'psysgraft', nif, nif, WORK / 'wand_psys.txt').strip().splitlines()[-1])
    cast_fx(white)
    # for the preview: the same lights as masks on the head's sheet
    ed = np.zeros((2048, 2048), np.float32); yy, xx = np.mgrid[0:1024, 0:2048].astype(np.float32); ytex = lambda y: (39.5 - y) / (39.5 - M.RING[0][0]) * 1022
    for f in range(6):
        for i in range(3):
            h = [M.RING[i][1] / 1.4, M.RING[i + 1][1] / 1.4]; p = [((f + .5 + s_ * h[z] / 2 * .985) * w, ytex(M.RING[i + z][0])) for z, s_ in ((0, -1), (0, 1), (1, 1), (1, -1))]
            cv2.polylines(ed[:1024], [np.round(np.array(p) * 8).astype(np.int32)], True, 1.0, 7, cv2.LINE_AA, 3)
    ed[:1024] = np.clip(ed[:1024] + .9 * cv2.GaussianBlur(ed[:1024], (0, 0), 12), 0, 1); yc = np.linspace(0, 1, 1004)[:, None]; xc = np.linspace(0, 1, 2048)[None]; d = np.minimum(xc % .5, .5 - xc % .5)
    ed[1044:] = np.clip((yc - .62) / .38, 0, 1) ** 1.6 * (.25 + .75 * np.exp(-(d / .03) ** 2))
    np.savez_compressed(WORK / 'wand_masks.npz', glow=G, gem=F2, edge=ed); print('wand: %d glow triangles, %d star points' % (n1, len(st)))
    o = np.clip(D * .55 + G[..., None] * np.array(BLUE), 0, 1); cv2.imwrite('/tmp/wg.jpg', cv2.resize(cv2.rotate((o * 255).astype(np.uint8)[:, :1024, ::-1], 2), (1900, 520), interpolation=cv2.INTER_AREA))


CYAN, GOLD, GHOST = (0.16, 0.80, 0.95), (1.0, 0.68, 0.26), (0.42, 0.80, 1.0)
def star_tile():
    """what drifts up inside the blade's window: fine stars and faint folds of light, the tile meeting itself at every side"""
    h, w = 1024, 512; r = np.random.default_rng(9); f = np.fft.fft2(r.random((h, w))); fy, fx = np.fft.fftfreq(h)[:, None] * h, np.fft.fftfreq(w)[None] * w; q = np.hypot(fy, fx * 2)
    n = np.real(np.fft.ifft2(f * (q > 0) / np.maximum(q, 1) ** 1.7)); n = (n - n.mean()) / n.std(); I = np.clip(n - .5, 0, 3)[..., None] ** 1.5 * .17 * np.array([.18, .72, .92])
    for _ in range(900):
        x, y, a = r.integers(w), r.integers(h), r.random() ** 2.5; c = np.array([.6, .95, 1.0]) if r.random() < .8 else np.array([1.0, .8, .45]); s_ = 1 + int(a > .55)
        for dy in range(-s_, s_ + 1):
            for dx in range(-s_, s_ + 1): I[(y + dy) % h, (x + dx) % w] += c * (.25 + .9 * a) * np.exp(-(dx * dx + dy * dy) / (.45 * s_))
    return np.clip(I, 0, 1)


def javelin():
    """the Spectral Javelin, my design for his Keep: a spear out of the night sky.
      Wyrmspine_glow   every rune - down the blade, in its windows, along the shaft, on the butt - lit, breathing slowly
      Wyrmspine_window the dark windows in the blade: stars and folds of light drifting up toward the point, inside the metal's frame
      Wyrmspine_edge   a hair of pale light on the ground edge
      PSYS_t0_*        his picture's own cyan and gold sparks, fine, shed off the edge; a breath of ghost-mist
    in flight (src/WeaponFx.cpp Wake): fx/javelin_ghost.nif - its pale ghost left hanging where it passed, gone in a third of a second - and
    fx/javelin_wake.nif, a trail of those stars; where it strikes, his approved burst (fx/javelin_burst.nif) stays"""
    src, nif, tex = WORK / 'jav_new.nif', MESH / 'wyrmspine/wyrmspine.nif', K.ROOT / 'assets/fx/Textures/CurseOfAlduin/wyrmspine'
    h, g_ = np.load(WORK / 'jav_head.npz'), np.load(WORK / 'jav_shaft.npz')['glow'].astype(np.float32); hg, win = h['glow'].astype(np.float32), h['win'].astype(np.float32)
    soft = lambda m, a, b: np.clip(m + a * cv2.GaussianBlur(m, (0, 0), b), 0, 1); hg, g_ = soft(cv2.GaussianBlur(hg, (0, 0), .8), .5, 5), soft(cv2.GaussianBlur(g_, (0, 0), 1.2), .5, 9)
    for a, b in (('jav', 'wyrmspine'), ('jav_grip', 'wyrmspine_grip')):
        dds(paint(WORK / f'{a}_d.png'), tex / f'{b}_d.dds'); S.run('convert', WORK / f'{a}_n.png', '-define', 'dds:compression=dxt5', '-define', 'dds:mipmaps=12', tex / f'{b}_n.dds'); dds(np.zeros((32, 32), np.float32), tex / f'{b}_g.dds', mips=1)
    ht, gt, st, wt = dds(hg, tex / 'wyrmspine_live.dds'), dds(g_, tex / 'wyrmspine_grip_live.dds'), dds(star_tile(), tex / 'wyrmspine_stars.dds'), dds(np.ones((32, 32), np.float32), tex / 'wyrmspine_white.dds', mips=1)
    write([], src, nif, ('Emit_', 'PSYS', 'Wyrmspine_', 'EME_', 'EMC_')); S.run(T / 'nifobj', nif, WORK / 'jav.obj'); V, Tc, N, G = S.load_obj(WORK / 'jav.obj'); H = [q for q in G if q[:4] in ('JM_0', 'JM_b')]; Sh = [q for q in G if q.startswith('JM_shaft')]
    fat, fg = cv2.dilate(hg, el(13)), cv2.dilate(g_, el(31)); L = []; P_ = 'pulse=3.4,0.45,1.25'; top = lambda t: Tc[t, 1] > 1 - 981 / 1024
    shell(L, 'Wyrmspine_glow', f'tex={ht} color={f2(CYAN)},1 scale=1.7 blend=add single=0 {P_}', V, Tc, N, G, H, lambda f: top(f[:, 1]).all() and (S.texel(fat, Tc[f[:, 1]]).max() > .02 or S.texel(fat, Tc[f[:, 1]].mean(0, keepdims=True))[0] > .02), lambda v, t: 1.0, .012)
    shell(L, 'Wyrmspine_grip_glow', f'tex={gt} color={f2(CYAN)},1 scale=1.7 blend=add single=0 {P_}', V, Tc, N, G, Sh, lambda f: S.texel(fg, Tc[f[:, 1]]).max() > .02 or S.texel(fg, Tc[f[:, 1]].mean(0, keepdims=True))[0] > .02, lambda v, t: 1.0, .012)
    ws = cv2.GaussianBlur(win, (0, 0), 5); a = lambda v, t: float(np.clip(S.texel(ws, Tc[t:t + 1])[0] * 2 - 1, 0, 1))
    n = shell(L, 'Wyrmspine_window', f'tex={st} color=1,1,1,1 scale=1.5 blend=add single=0 vscroll=0.11 pulse=5.1,0.75,1.15', V, Tc, N, G, H, lambda f: top(f[:, 1]).all() and S.texel(ws, Tc[f[:, 1]]).max() > .5, a, .010, uvof=lambda p: (p[0] / 5.0 + .5, -p[1] / 10.0))
    E = np.load(WORK / 'jav_edge.npy'); ye, xe = E[:, 0], E[:, 1]; b = 0; L.append(f'shape Wyrmspine_edge tex={wt} color={f2(GHOST)},1 scale=1.4 blend=add single=0 pulse=4.3,0.6,1.15'); rows = (0, .05, .13, .28, .5)
    ends = np.clip((ye - 39.7) / 3, 0, 1)
    for sx in (-1, 1):
        for sz in (-1, 1):
            for i, (y, x) in enumerate(zip(ye, xe)):
                for d in rows: q = min(d, x); L.append('v %.4f %.4f %.4f .5 .5 1 1 1 %.3f' % (sx * (x - q), y, sz * (.014 + q * .24), np.exp(-d / .13) * ends[i] * (d < .45)))
            m = len(rows)
            for i in range(len(ye) - 1):
                for j in range(m - 1): c = b + i * m + j; L += [f't {c} {c + m} {c + m + 1}', f't {c} {c + m + 1} {c + 1}']
            b += len(ye) * m
    write(L, nif, nif)
    # the stars it sheds
    yy = rng.uniform(39.8, 60.4, 1600); x = np.interp(yy, ye, xe) * np.sign(rng.random(1600) - .5); ed = np.c_[x, yy, rng.normal(0, .12, 1600)]; sy = []
    for j, q in enumerate(clusters(ed, 6)):
        for kit, tag, idle, fight, life, size, speed, grav, tint, al, hot in (('mote', 'cyan', 34, 90, (1.5, .5), (.105, .035), (1.6, 1.0), 1.4, CYAN, 1.0, 1.9), ('mote', 'gold', 11, 30, (1.6, .5), (.10, .03), (1.4, .9), 1.2, GOLD, 1.0, 1.9), ('mist', 'ghost', 5, 12, (1.6, .4), (1.2, .3), (.9, .5), 1.4, (.10, .34, .48), .34, 1.0)):
            for when, r in (('i', idle), ('f', fight - idle)): sy.append(sysd(f'PSYS_t0_{when}_{tag}{j}', kit, q, r / 6, life, size, speed, grav, tint, al, hot, (0, 1, 0), (.9, .5)))
    graft(nif, sy, 'jav')
    # its ghost in flight: the spear's own shape as thin light, brightest where it turns away from you, its runes still burning
    L = []; gh = MESH / 'fx/javelin_ghost.nif'; base = gh if gh.exists() else MESH / 'fx/moon_slash.nif'
    shell(L, 'Ghost_body', f'tex={wt} color={f2((.10, .42, .62))},1 scale=0.9 blend=add falloff=1 single=0', V, Tc, N, G, H + Sh, lambda f: True, lambda v, t: 1.0, .02)
    shell(L, 'Ghost_runes', f'tex={ht} color={f2(CYAN)},1 scale=1.2 blend=add single=0', V, Tc, N, G, H, lambda f: top(f[:, 1]).all() and S.texel(fat, Tc[f[:, 1]]).max() > .02, lambda v, t: 1.0, .03)
    (WORK / 'ghost.job').write_text('\n'.join(L)); return_ = L
    base = next(q for q in (MESH / 'fx/shadowcleave.nif', *sorted((MESH / 'fx').glob('soul_wisp0.nif'))) if q.exists()); shapes = [l.split()[1] for l in S.run(T / 'nifshapes', base).splitlines() if l.startswith('shape')]
    write(L, base, gh, tuple(shapes)); print('ghost from', base.name)
    al = np.c_[rng.normal(0, 1.6, 500), rng.uniform(-50, 60, 500), rng.normal(0, 1.6, 500)]
    wk = [sysd('PSYS_wake_cyan', 'mote', al, 900, (.75, .25), (.20, .07), (26, 16), -8, CYAN, 1.0, 1.9, once=.09), sysd('PSYS_wake_gold', 'mote', al, 280, (.85, .25), (.18, .06), (22, 14), -8, GOLD, 1.0, 1.9, once=.09)]
    wn = MESH / 'fx/javelin_wake.nif'; S.run('cp', MESH / 'fx/soul_wisps.nif', wn); write([], wn, wn, ('Emit_', 'PSYS')); graft(wn, wk, 'jav_wake')
    np.savez_compressed(WORK / 'jav_masks.npz', glow=hg.astype(np.float16), grip=g_.astype(np.float16), win=np.clip(ws * 2 - 1, 0, 1).astype(np.float16)); print('javelin: %d window triangles' % n)


if __name__ == '__main__': {'wand': wand, 'javelin': javelin}[sys.argv[1]]()
