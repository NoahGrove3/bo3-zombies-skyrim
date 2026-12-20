"""(Noah, Dec 20) the new character's intro: after the survival choice the screen fades to black, holds black 3 s, then a 10 s
Curse of Alduin reveal - his picks: "Logo reveal only", "Animated pictures", "About 10 s", "Music + sounds, text on screen",
"Rises from stone dust", "THE CURSE OF ALDUIN" - then a seamless fade into the game.

The timing here is the game's (src/IntroReveal.inl reads the same numbers - kept in one table, TL below).

    python3 tools/intropreview.py [out.mp4]     (needs build/introsfx/*.wav for the sound; a stand-in world picture for the end)
"""
import math, os, subprocess, sys
import numpy as np, cv2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, FPS = 1920, 1080, 30
UI = os.path.join(ROOT, 'assets/ui')

# ---- the timeline, seconds from the survival choice (the game uses the same) ----
TL = dict(
    fadeOut=0.8,        # the setup screen fades to black
    black=3.0,          # then 3 s of black
    intro=10.0,         # the reveal
    embers=(0.0, 1.6),  # faint green embers drift in
    dust=(0.6, 4.6),    # stone dust spirals in and lands (centre first)
    cracks=(4.4, 5.6),  # the cracks light, centre outward
    runes=(5.4, 6.8),   # the ring's runes light round the ring from the top
    eyes=(6.99, 7.5),   # the eyes flare - on the music's beat drop (Noah, Dec 20 00:47: "as soon as these eyes get lit up, that's when
    title=(6.99, 7.6),  # the text should show up as well, so that it's synced on the beat drop") - THE CURSE OF ALDUIN with them
    out=(8.6, 10.0),    # the logo and title come apart into embers ...
    world=(8.9, 11.4),  # ... while the black lifts off the game
)
T_INTRO = TL['fadeOut'] + TL['black']
TOTAL = T_INTRO + TL['intro'] + 3.0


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
pick = rng.choice(len(xs), 14000, replace=False)
gx, gy = xs[pick].astype(np.float32), ys[pick].astype(np.float32)
gcol = np.clip(logo[gy.astype(int), gx.astype(int), :3] * 1.4 + 0.05, 0, 1)
gland = land[gy.astype(int), gx.astype(int)]
gdur = rng.uniform(1.6, 2.6, len(gx))
gr0 = rng.uniform(0.55, 1.1, len(gx)) * W * 0.55
gth0 = np.arctan2(gy - LCY, gx - LCX) + rng.uniform(1.8, 3.2, len(gx))
gsz = rng.choice([1, 1, 1, 2], len(gx))

# green embers (the opening drift, and the outro's lift)
NE = 420
ex, ey = rng.uniform(0, W, NE), rng.uniform(0, H, NE)
evx, evy = rng.normal(0, 8, NE), rng.uniform(-28, -10, NE)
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
    # the stone: each pixel there once its dust has landed, gone again as it comes apart
    vis = ease((T - land) / 0.35) * (1 - ease((T - leave) / 0.45))
    a = logo[..., 3] * vis
    lit = 0.82 + 0.18 * ease((T - TL['cracks'][0]) / 1.0)   # the stone itself warms a little as the cracks light
    img = img * (1 - a[..., None]) + logo[..., :3] * lit * a[..., None]
    # light: cracks spreading out from the centre, then breathing (3.2 s, as on the menu)
    c0, c1 = TL['cracks']
    breathe = 0.78 + 0.22 * math.sin((T - c1) * 2 * math.pi / 3.2)
    crack = ease((T - (c0 + (c1 - c0) * dist)) / 0.4) * (breathe if T > c1 else 1.0) * (1 - ease((T - leave) / 0.3))
    light = glow[..., :3] * (glow[..., 3] * crack)[..., None] * 2.2
    r0, r1 = TL['runes']
    rl = ease((T - (r0 + (r1 - r0) * ang)) / 0.25) * (breathe if T > r1 + 0.3 else 1.0) * (1 - ease((T - leave) / 0.3))
    light += runes[..., :3] * (runes[..., 3] * rl)[..., None] * 2.2
    e0, e1 = TL['eyes']
    ef = 0.0 if T < e0 else (1.0 + 1.4 * math.exp(-(T - e0) * 5.0)) * (0.8 + 0.2 * math.sin((T - e0) * 2 * math.pi / 1.6))
    ef *= 1 - ease((T - (o1 - 0.35)) / 0.35)
    light += eyes[..., :3] * (eyes[..., 3] * ef)[..., None] * 1.3
    # the title: rises 14 px into place as it fades in, its cracks lit and breathing
    t0, t1 = TL['title']
    ta = ease((T - t0) / (t1 - t0)) * (1 - ease((T - (o0 + 0.5)) / 0.7))
    if ta > 0:
        sh = int(14 * (1 - ease((T - t0) / (t1 - t0))))
        ti, tg = np.roll(title, sh, axis=0), np.roll(tglow, sh, axis=0)
        img = img * (1 - (ti[..., 3] * ta)[..., None]) + ti[..., :3] * 1.35 * (ti[..., 3] * ta)[..., None]
        light += tg[..., :3] * (tg[..., 3] * ta * (breathe + 1.3 * math.exp(-max(0.0, T - t0) * 4.0)))[..., None] * 2.0
    img += bloom(light, 0.9) * 1.0
    # the dust in flight: a spiral that tightens as it lands, the grains brightening as they slow
    p = (T - (gland - gdur)) / gdur
    fl = (p > 0) & (p < 1)
    if fl.any():
        q = ease(p[fl]) ** 0.8
        r = gr0[fl] * (1 - q) ** 1.6
        th = gth0[fl] - 2.6 * q
        x = gx[fl] + np.cos(th) * r
        y = gy[fl] + np.sin(th) * r * 0.8
        aa = np.minimum(1, p[fl] * 4) * (0.35 + 0.65 * q) * 0.85
        splat(img, x, y, gcol[fl], aa)
    # embers: the opening drift and the outro's lift (the stone breaking up into them)
    e = np.zeros((H, W, 3), np.float32)
    k0, k1 = TL['embers']
    ein = ease(T / 0.8) * (1 - ease((T - k1) / 1.2)) * 0.6
    tt = T
    x = (ex + evx * tt + 14 * np.sin(tt * 0.9 + eph)) % W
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
            bx = gx[sel][ok] + 22 * np.sin(ag * 1.7 + gth0[sel][ok]) * ag
            by = gy[sel][ok] - (60 + 40 * gdur[sel][ok]) * ag
            fade = np.exp(-ag * 1.4) * np.minimum(1, ag * 6)
            col = np.tile(GREEN, (ok.sum(), 1)) * 0.7 + gcol[sel][ok] * 0.3
            splat(e, bx, by, col, fade * 0.9)
    img += bloom(e, 0.6)
    return img


def main(out):
    tmp = out + '.v.mp4'
    pr = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
                           '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '17', '-pix_fmt', 'yuv420p', tmp], stdin=subprocess.PIPE)
    n = int(TOTAL * FPS)
    for i in range(n):
        f = frame(i / FPS)
        f = 1 - np.exp(-f * 1.15)   # (a soft shoulder: lights roll off, never clip flat)
        pr.stdin.write((np.clip(f, 0, 1) * 255).astype(np.uint8).tobytes())
        if i % 60 == 0: print(f'{i}/{n}', flush=True)
    pr.stdin.close(); pr.wait()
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
    else:
        main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'build/intro_preview.mp4'))
