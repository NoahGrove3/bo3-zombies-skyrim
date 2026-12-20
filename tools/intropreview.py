"""(Noah, Dec 20) the new character's intro: after the survival choice the screen fades to black, holds black 3 s, then a 10 s
Curse of Alduin reveal - his picks: "Logo reveal only", "Animated pictures", "About 10 s", "Music + sounds, text on screen",
"Rises from stone dust", "THE CURSE OF ALDUIN" - then a seamless fade into the game.

The timing here is the game's (src/IntroReveal.inl reads the same numbers - kept in one table, TL below).

    python3 tools/intropreview.py [out.mp4]     (needs build/introsfx/*.wav for the sound; a stand-in world picture for the end)
"""
import math, os, subprocess, sys
import numpy as np, cv2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# (Dec 20, 01:51: "all the animations on this should be 60 FPS, full resolution") - 1440p (the menu pictures' size), 60 fps
W, H, FPS = 2560, 1440, 60
S = W / 1920.0   # (speeds and offsets below were set at 1080p)
UI = os.path.join(ROOT, 'assets/ui')

# ---- the timeline, seconds from the survival choice (the game uses the same) ----
TL = dict(
    fadeOut=0.8,        # the setup screen fades to black
    black=1.5,          # then black (Dec 20, 01:04: "fade in 1.5 seconds instead of 3")
    intro=11.8,         # the reveal
    embers=(0.0, 1.6),  # faint green embers drift in
    dust=(0.6, 4.6),    # stone dust spirals in and lands (centre first)
    cracks=(4.4, 5.6),  # the cracks light, centre outward
    runes=(3.5, 6.85),  # (01:43) the runes light round the ring from the moment the ring itself shows, all lit just before the drop
    eyes=(6.99, 7.5),   # the eyes flare - on the music's beat drop (Noah, Dec 20 00:47: "as soon as these eyes get lit up, that's when
    title=(6.99, 7.6),  # the text should show up as well, so that it's synced on the beat drop") - THE CURSE OF ALDUIN slams in with them
                        # in a burst of stone dust and green sparks (01:00, his picks "Burst of dust", "Green embers rising", "Whole letters glow"),
                        # "slowly getting larger until they dissipate"
    world=(8.6, 10.2),  # the black lifts off the game first (01:04: "make the background fade first into the gameplay, and then the logo
    out=(9.1, 10.7),    # and fade just after it") - then the logo and title come apart into embers over it; (01:51: "make the logo and
                        # letters fade away half a second after the background fades" - his pick "0.5 s after it starts")
)
T_INTRO = TL['fadeOut'] + TL['black']
TOTAL = T_INTRO + TL['intro'] + 1.5


def ease(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def load(name):
    im = cv2.imread(os.path.join(UI, name), cv2.IMREAD_UNCHANGED).astype(np.float32) / 255.0
    return im[..., [2, 1, 0, 3]] if im.shape[2] == 4 else im[..., ::-1]


def place(img, h_frac, cy_frac, w_max=None):
    h = int(H * h_frac)
    w = int(img.shape[1] * h / img.shape[0])
    if w_max and w > W * w_max:
        w = int(W * w_max); h = int(img.shape[0] * w / img.shape[1])
    im = cv2.resize(img, (w, h), interpolation=cv2.INTER_AREA)
    x0, y0 = (W - w) // 2, int(H * cy_frac - h / 2)
    full = np.zeros((H, W, 4), np.float32)
    full[y0:y0 + h, x0:x0 + w] = im
    return full


rng = np.random.default_rng(7)
logo = place(load('menu2_logo.png'), 0.50, 0.40)
glow = place(load('menu2_logo_glow.png'), 0.50, 0.40)
runes = place(load('menu2_logo_runes.png'), 0.50, 0.40)
eyes = place(load('menu2_logo_eyes.png'), 0.50, 0.40)
title = place(load('menu2_title.png'), 0.13, 0.75, w_max=0.64)
tglow = place(load('menu2_title_glow.png'), 0.13, 0.75, w_max=0.64)

TCX, TCY = W * 0.5, H * 0.75
tys, txs = np.nonzero(title[..., 3] > 0.5)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
LCX, LCY = W * 0.5, H * 0.40
dist = np.hypot(xx - LCX, (yy - LCY) * 1.25)
dist /= dist[logo[..., 3] > 0.1].max()
noise = cv2.GaussianBlur(rng.random((H // 8, W // 8)).astype(np.float32), (0, 0), 1.5)
noise = cv2.resize((noise - noise.min()) / (noise.max() - noise.min()), (W, H))
ang = (np.degrees(np.arctan2(xx - LCX, -(yy - LCY))) % 360) / 360.0   # 0 at the top, clockwise

# where each stone pixel lands (centre first, a little ragged)
d0, d1 = TL['dust']
land = d0 + 0.8 + (d1 - d0 - 1.0) * np.clip(dist * 0.85 + noise * 0.25, 0, 1)
# the outro: the stone comes apart from the edges in (so the centre - the eyes - goes last)
o0, o1 = TL['out']
leave = o0 + (o1 - o0 - 0.4) * np.clip((1 - dist) * 0.8 + noise * 0.3, 0, 1)

# ---- the dust: grains sampled from the logo's own stone, each flying a spiral in to its spot ----
alpha = logo[..., 3]
ys, xs = np.nonzero(alpha > 0.5)
pick = rng.choice(len(xs), 22000, replace=False)
gx, gy = xs[pick].astype(np.float32), ys[pick].astype(np.float32)
gcol = np.clip(logo[gy.astype(int), gx.astype(int), :3] * 1.4 + 0.05, 0, 1)
gland = land[gy.astype(int), gx.astype(int)]
gdur = rng.uniform(1.6, 2.6, len(gx))
gr0 = rng.uniform(0.55, 1.1, len(gx)) * W * 0.55
gth0 = np.arctan2(gy - LCY, gx - LCX) + rng.uniform(1.8, 3.2, len(gx))
gsz = rng.choice([1, 1, 1, 2], len(gx))

# (01:51: "make the fog quality more realistic" - his pick "Low ground fog", drawn at full resolution): thick fog hugging the ground,
# wisps curling up off it and thinning toward the logo. Two layers of many-octave cloud noise made once at full size (periodic, so they
# wrap with no seam), each slid sideways and swirled every frame by a slowly turning warp field, so the fog curls rather than scrolls.
def fbm(seed, beta, stretch):
    f = np.fft.fft2(np.random.default_rng(seed).standard_normal((H, W)))
    ky, kx = np.meshgrid(np.fft.fftfreq(H) * H, np.fft.fftfreq(W) * W, indexing='ij')
    k = np.sqrt((kx / stretch) ** 2 + ky ** 2); k[0, 0] = 1
    amp = k ** -beta; amp[k < 2.5] = 0          # (no screen-sized blobs)
    n = np.real(np.fft.ifft2(f * amp)).astype(np.float32)
    return (n - n.mean()) / n.std()
FOG_A, FOG_B = fbm(31, 1.85, 2.4), fbm(47, 1.6, 1.8)   # (steep spectra: soft billows with only a little fine grain)
def warpfield(seed):
    r = np.random.default_rng(seed).standard_normal((H // 32, W // 32)).astype(np.float32)
    r = cv2.GaussianBlur(np.tile(r, (3, 3)), (0, 0), 2.0)[H // 32:2 * H // 32, W // 32:2 * W // 32]
    return cv2.resize(r / r.std(), (W, H), interpolation=cv2.INTER_CUBIC)
WX1, WY1, WX2, WY2 = warpfield(5), warpfield(6), warpfield(8), warpfield(9)
HGT = (H - yy) / H                               # 0 at the bottom of the screen, 1 at the top


def groundfog(T, fa):
    # (01:43: "the fog would be in the background that slowly pours in when the particles start forming the logo")
    pour = ease((T - TL['dust'][0]) / 4.5)
    top = 0.05 + 0.50 * pour                     # how high the bank reaches
    c1, s1 = math.cos(T * 0.21), math.sin(T * 0.17)
    mx = xx + T * 22 * S + (WX1 * c1 + WX2 * s1) * 38 * S
    my = yy + T * 9 * S + (WY1 * c1 + WY2 * s1) * 26 * S      # (+y: the pattern rises through the screen - wisps lift)
    a = cv2.remap(FOG_A, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    mx = xx - T * 35 * S + (WX2 * c1 - WX1 * s1) * 30 * S
    my = yy + T * 16 * S + (WY2 * c1 - WY1 * s1) * 22 * S
    b = cv2.remap(FOG_B, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    n = 0.62 * a + 0.48 * b
    h = HGT / top                                # 0 at the ground, 1 at the bank's top
    # dense near the ground, breaking into wisps higher up: only the noise's strongest parts survive as it climbs
    dens = np.clip((0.55 * n + 1.15 - 2.4 * h) / 1.9, 0, 1) ** 1.6 + 0.22 * np.exp(-h * 5.0)   # (+ a thin haze lying on the ground)
    dens = np.clip(dens, 0, 1) * fa
    # its own light, soft: the tops of the billows a little brighter (lit from above, by the logo), measured on a blurred copy so it
    # shades the fog's volume, not its grain
    sm = cv2.resize(cv2.GaussianBlur(cv2.resize(dens, (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), 3), (W, H))
    # (02:16: "the bottom of the screen ... makes a hard line across the bottom") - a roll wrapped the empty top of the screen round
    # under its bottom rows, lighting them as billow tops; the rows below the screen now repeat its last row instead
    d = int(24 * S)
    below = np.concatenate([sm[d:], np.repeat(sm[-1:], d, axis=0)], axis=0)
    lit = np.clip((sm - below) * 2.2, -0.3, 0.6)
    col = np.array([0.05, 0.115, 0.075], np.float32)[None, None, :] * (1.0 + lit[..., None])
    return col * dens[..., None] * 1.9
# the title's burst on the drop: stone grains blown off its letters, a few green sparks among them
tp = rng.choice(len(txs), 5000, replace=False)
bx0, by0 = txs[tp].astype(np.float32), tys[tp].astype(np.float32)
bdir = np.arctan2(by0 - TCY, bx0 - TCX) + rng.normal(0, 0.5, len(tp))
bsp = rng.uniform(80, 420, len(tp)) * S
bvx, bvy = np.cos(bdir) * bsp, np.sin(bdir) * bsp * 0.6 - rng.uniform(20, 160, len(tp)) * S
bspark = rng.random(len(tp)) < 0.3
bcol = np.where(bspark[:, None], np.array([0.45, 1.0, 0.5], np.float32), np.clip(title[tys[tp], txs[tp], :3] * 1.5, 0, 1))
blife = rng.uniform(0.7, 1.6, len(tp))
# the title's own rising embers: each born on a letter at its own moment, drifting up and fading
NT = 1600
tq = rng.choice(len(txs), NT)
tex0, tey0 = txs[tq].astype(np.float32), tys[tq].astype(np.float32)
tborn = rng.uniform(0, 1, NT)
tlife = rng.uniform(1.4, 2.6, NT)
# where the title comes apart (the edges first, ragged)
tleave_x = np.abs(txs - TCX) / (np.abs(txs - TCX).max() + 1)
# green embers (the opening drift, and the outro's lift)
NE = 560
ex, ey = rng.uniform(0, W, NE), rng.uniform(0, H, NE)
evx, evy = rng.normal(0, 8, NE) * S, rng.uniform(-28, -10, NE) * S
eph = rng.uniform(0, 6.28, NE)


def splat(img, x, y, col, a, size=1):
    x = np.round(x).astype(int); y = np.round(y).astype(int)
    ok = (x >= 1) & (x < W - 2) & (y >= 1) & (y < H - 2) & (a > 0.002)
    x, y, col, a = x[ok], y[ok], col[ok], a[ok]
    for dx, dy, w in ((0, 0, 1.0), (1, 0, 0.35), (-1, 0, 0.35), (0, 1, 0.35), (0, -1, 0.35)):
        np.add.at(img, (y + dy, x + dx), col * (a * w)[:, None])


def bloom(layer, k=1.0):
    small = cv2.resize(layer, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    b = cv2.GaussianBlur(small, (0, 0), 6) * 1.4 + cv2.GaussianBlur(small, (0, 0), 18) * 0.9
    return layer + cv2.resize(b, (W, H)) * k


GREEN = np.array([0.35, 1.0, 0.45], np.float32)
world = cv2.resize(cv2.imread(os.path.join(ROOT, 'references/cards/setup_riverwood.png')), (W, H))[..., ::-1].astype(np.float32) / 255
setup = cv2.GaussianBlur(world * 0.35, (0, 0), 3)   # (a stand-in for the setup screen under its veil)


def zoom(T):
    # (01:25: "I also want the Curse of Alduin logo to grow as the video is playing, just like the text. And the slow zooming effect for
    # the text and the logo should be smooth and not suddenly start when they are fully visible") one slow push for both, running from
    # the intro's first moment: its speed eases up from nothing and is still growing when they come apart
    x = min(max(T / TL['out'][1], 0.0), 1.0)
    return 1.0 + 0.09 * x * x * (2.0 - x)


def frame(t):
    img = np.zeros((H, W, 3), np.float32)
    if t < T_INTRO:   # the setup screen fading to black, then black
        img += setup * (1 - ease(t / TL['fadeOut']))
        return img
    T = t - T_INTRO
    # the game underneath, lifting out of the black at the end
    w0, w1 = TL['world']
    if T > w0:
        img += world * ease((T - w0) / (w1 - w0))
    # (01:43: "remove the fog under the letters. I was thinking the fog would be in the background that slowly pours in when the particles
    # start forming the logo at the very beginning") a dark green fog behind everything, pouring up from below as the dust starts, rolling
    # slowly; it goes as the black lifts off the game (01:10: "the fog should fade in sync with the black background fading out")
    d0 = TL['dust'][0]; w0, w1 = TL['world']
    fa = ease((T - d0) / 1.2) * (1 - ease((T - w0) / (w1 - w0)))
    if fa > 0:
        img += groundfog(T, fa)
    # the stone: each pixel there once its dust has landed, gone again as it comes apart (drawn in the logo's own space, then zoomed)
    Z = zoom(T)
    vis = ease((T - land) / 0.35) * (1 - ease((T - leave) / 0.45))
    la = logo[..., 3] * vis
    lit = 0.82 + 0.18 * ease((T - TL['cracks'][0]) / 1.0)   # the stone itself warms a little as the cracks light
    lc = logo[..., :3] * lit * la[..., None]
    # light: cracks spreading out from the centre, then breathing (3.2 s, as on the menu)
    c0, c1 = TL['cracks']
    breathe = 0.78 + 0.22 * math.sin((T - c1) * 2 * math.pi / 3.2)
    crack = ease((T - (c0 + (c1 - c0) * dist)) / 0.4) * (breathe if T > c1 else 1.0) * (1 - ease((T - leave) / 0.3))
    ll = glow[..., :3] * (glow[..., 3] * crack)[..., None] * 2.2
    # the eyes: they flare when the last rune lights, then pulse (1.6 s)
    e0, e1 = TL['eyes']
    ef = 0.0 if T < e0 else (1.0 + 1.4 * math.exp(-(T - e0) * 5.0)) * (0.8 + 0.2 * math.sin((T - e0) * 2 * math.pi / 1.6))
    ef *= 1 - ease((T - (o1 - 0.35)) / 0.35)
    # the runes (01:25: "I want the runes to have a brighter glow when they're filling up, and then pulse when the eyes light up, so it
    # all matches"): each flares bright as it lights round the ring, they hold lit, then from the eyes on they flare and pulse with them
    r0, r1 = TL['runes']
    tl_ = np.maximum(r0 + (r1 - r0) * ang, land + 0.35)
    rl = ease((T - tl_) / 0.2) * (1.0 + 1.6 * np.exp(-np.maximum(T - tl_, 0) * 3.0))
    rl = rl * (ef if T >= e0 else 1.0) * (1 - ease((T - leave) / 0.3))
    ll += runes[..., :3] * (runes[..., 3] * rl)[..., None] * 3.0
    ll += eyes[..., :3] * (eyes[..., 3] * ef)[..., None] * 1.3
    Ml = np.float32([[Z, 0, LCX * (1 - Z)], [0, Z, LCY * (1 - Z)]])
    la_w = cv2.warpAffine(la, Ml, (W, H), flags=cv2.INTER_LINEAR)
    lc_w = cv2.warpAffine(lc, Ml, (W, H), flags=cv2.INTER_LINEAR)
    img = img * (1 - la_w[..., None]) + lc_w
    light = cv2.warpAffine(ll, Ml, (W, H), flags=cv2.INTER_LINEAR)
    # the title: on the drop it slams in whole, then grows slowly (1.0 -> 1.07) until it comes apart into embers with the logo
    t0, t1 = TL['title']
    if T > t0:
        k = Z
        pop = 1.0 + 0.05 * math.exp(-(T - t0) * 9.0)   # (a hard hit: a hair over-size for a moment, then home)
        sc = k * pop
        M = np.float32([[sc, 0, TCX * (1 - sc)], [0, sc, TCY * (1 - sc)]])
        ti = cv2.warpAffine(title, M, (W, H), flags=cv2.INTER_LINEAR)
        tg = cv2.warpAffine(tglow, M, (W, H), flags=cv2.INTER_LINEAR)
        tgone = o0 + 0.5 + (o1 - o0 - 0.9) * np.clip(np.abs(xx - TCX) / (W * 0.33) * 0.7 + noise * 0.4, 0, 1)
        ta = ease((T - t0) / 0.08) * (1 - ease((T - tgone) / 0.45))
        img = img * (1 - (ti[..., 3] * ta)[..., None]) + ti[..., :3] * 1.35 * (ti[..., 3] * ta)[..., None]
        # the whole letters lit green with the eyes, settling to their cracks
        whole = 1.3 * math.exp(-(T - t0) * 2.2)
        light += GREEN[None, None, :] * (ti[..., 3] * ta * whole)[..., None] * 0.8
        light += tg[..., :3] * (tg[..., 3] * ta * (breathe + 1.3 * math.exp(-(T - t0) * 4.0)))[..., None] * 2.0
        # (01:10, his pick A) a slow band of pale green light gliding across the letters left to right, like light catching carved
        # stone: once, just after the drop (01:25: "the sheen ... goes over the letters twice. It needs to be only once")
        x0, x1 = TCX - W * 0.34, TCX + W * 0.34
        for sw in (t0 + 0.45,):
            u = (T - sw) / 1.9
            if 0 < u < 1:
                cx = x0 + (x1 - x0) * ease(u)
                band = np.exp(-((xx - cx - (yy - TCY) * 0.35) / (W * 0.035)) ** 2) * math.sin(math.pi * u)
                light += np.array([0.75, 1.0, 0.8], np.float32)[None, None, :] * (ti[..., 3] * ta * band)[..., None] * 0.9
    img += bloom(light, 0.9) * 1.0
    # the dust in flight: a spiral that tightens as it lands, the grains brightening as they slow
    p = (T - (gland - gdur)) / gdur
    fl = (p > 0) & (p < 1)
    if fl.any():
        q = ease(p[fl]) ** 0.8
        r = gr0[fl] * (1 - q) ** 1.6
        th = gth0[fl] - 2.6 * q
        x = LCX + (gx[fl] + np.cos(th) * r - LCX) * Z
        y = LCY + (gy[fl] + np.sin(th) * r * 0.8 - LCY) * Z
        aa = np.minimum(1, p[fl] * 4) * (0.35 + 0.65 * q) * 0.85
        splat(img, x, y, gcol[fl], aa)
    # embers: the opening drift and the outro's lift (the stone breaking up into them)
    e = np.zeros((H, W, 3), np.float32)
    t0 = TL['title'][0]
    if T > t0:
        # the burst off the title on the drop
        a = T - t0
        al = np.clip(1 - a / blife, 0, 1) ** 1.5
        if (al > 0).any():
            splat(e, bx0 + bvx * a * (1 - 0.35 * a), by0 + bvy * a + 120 * S * a * a, bcol, al * 0.9)
        # (01:10: no embers rising off the letters while they stand - "I don't like particles coming off of the letters") only as the
        # title comes apart at the end (his pick "Keep the embers"): each point leaves the letters when its stone goes
        k = Z
        gone_at = o0 + 0.5 + (o1 - o0 - 0.9) * np.clip(np.abs(tex0 - TCX) / (W * 0.33) * 0.7 + noise[tey0.astype(int), tex0.astype(int)] * 0.4, 0, 1)
        age = T - gone_at
        ok = (age > 0) & (age < 2.2)
        if ok.any():
            ag = age[ok]
            ex_ = TCX + (tex0[ok] - TCX) * k + 18 * S * np.sin(ag * 1.9 + tborn[ok] * 20) * ag
            ey_ = TCY + (tey0[ok] - TCY) * k - 70 * S * ag
            fade = np.exp(-ag * 1.5) * np.minimum(1, ag * 6)
            splat(e, ex_, ey_, np.tile(GREEN, (int(ok.sum()), 1)), fade * 0.9)
    k0, k1 = TL['embers']
    ein = ease(T / 1.8)   # (01:10: "make the particles in the beginning fade in")
    ein = ein * (1 - ease((T - k1) / 1.2)) * 0.6
    tt = T
    x = (ex + evx * tt + 14 * S * np.sin(tt * 0.9 + eph)) % W
    y = (ey + evy * tt) % H
    tw = 0.5 + 0.5 * np.sin(tt * 3 + eph * 2)
    splat(e, x, y, np.tile(GREEN, (NE, 1)), ein * tw * 0.8)
    if T > o0:   # the outro's embers rise off the stone as it leaves
        oo = T - o0
        sel = np.arange(len(gx)) % 3 == 0
        born = leave[gy[sel].astype(int), gx[sel].astype(int)]
        age = T - born
        ok = (age > 0) & (age < 2.4)
        if ok.any():
            ag = age[ok]
            bx = LCX + (gx[sel][ok] - LCX) * Z + 22 * S * np.sin(ag * 1.7 + gth0[sel][ok]) * ag
            by = LCY + (gy[sel][ok] - LCY) * Z - (60 + 40 * gdur[sel][ok]) * S * ag
            fade = np.exp(-ag * 1.4) * np.minimum(1, ag * 6)
            col = np.tile(GREEN, (ok.sum(), 1)) * 0.7 + gcol[sel][ok] * 0.3
            splat(e, bx, by, col, fade * 0.9)
    img += bloom(e, 0.6)
    return img


def part(i, n, out):
    N = int(TOTAL * FPS); a, b = N * i // n, N * (i + 1) // n
    tmp = out[:-4] + '.tmp.mp4'
    pr = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
                           '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '16', '-pix_fmt', 'yuv420p', tmp], stdin=subprocess.PIPE)
    for k in range(a, b):
        f = frame(k / FPS)
        f = 1 - np.exp(-f * 1.15)   # (a soft shoulder: lights roll off, never clip flat)
        pr.stdin.write((np.clip(f, 0, 1) * 255).astype(np.uint8).tobytes())
        if k % 60 == 0: print(f'{k}/{N}', flush=True)
    pr.stdin.close()
    if pr.wait() == 0: os.replace(tmp, out)


def main(out, n=2):
    tmp = out + '.v.mp4'
    parts = [f'{out}.p{i}.mp4' for i in range(n)]
    procs = [subprocess.Popen([sys.executable, __file__, 'part', str(i), str(n), parts[i]]) for i in range(n)]
    assert all(p.wait() == 0 for p in procs) and all(os.path.exists(p) for p in parts)
    lst = out + '.txt'
    open(lst, 'w').write(''.join(f"file '{os.path.abspath(p)}'\n" for p in parts))
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', tmp], check=True)
    for p in parts + [lst]: os.remove(p)
    snd = os.path.join(ROOT, 'build/introsfx/intro_mix.wav')
    if os.path.exists(snd):
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', tmp, '-i', snd, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', out], check=True)
        os.remove(tmp)
    else:
        os.replace(tmp, out)


if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[1] == 'still':
        f = frame(float(sys.argv[2])); f = 1 - np.exp(-f * 1.15)
        cv2.imwrite(sys.argv[3], (np.clip(f, 0, 1) * 255).astype(np.uint8)[..., ::-1])
    elif len(sys.argv) > 4 and sys.argv[1] == 'part':
        part(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4])
    else:
        main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'build/intro_preview.mp4'))
