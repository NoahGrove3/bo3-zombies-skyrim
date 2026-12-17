"""(Dec 17) batch A's preview: each trial piece beside his picture, its particles running with the numbers the game's systems have
(tools/trialpieces.py). Solid pieces seen as the camera goes round them; the spectral ones doing what they do in the game - the raven
beating its wings as it circles overhead, the wraith gliding, the night beam coming down and standing, the Blood Moon over the city.

    python3 tools/trialpieces.py preview [names...]   -> build/trialpieces/trial_preview.mp4"""
import math, os, pathlib, subprocess, sys
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import altarpreview as AP
import trialpieces as TP

FPS = 30
W, H = 1920, 1080
PW = 840                 # his picture's panel
RW, RH = W - PW, H       # the render's panel
SECS = float(os.environ.get('PSECS', '4.0'))
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
rng = np.random.default_rng(5)


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


# ------------------------------------------------------------------------------------------------ particles (as the game runs them)
class Sim:
    def __init__(self, systems, emit_xf=None):
        self.S = systems
        self.parts = []
        self.xf = emit_xf     # (world-space systems: where the emitter is now - a function of t giving (R, T))

    def step(self, t, dt):
        R, Tr = self.xf(t) if self.xf else (np.eye(3, dtype=np.float32), np.zeros(3, np.float32))
        for s in self.S:
            if s['once'] and t > s['once']: continue
            n = rng.poisson(s['rate'] * dt)
            pts = s['pts']
            for _ in range(n):
                p = pts[rng.integers(len(pts))]
                pos = np.array(p[:3], np.float32) + rng.normal(0, 0.4, 3).astype(np.float32)
                sp = s['speed'][0] + rng.uniform(-1, 1) * s['speed'][1]
                if s['radial'] and len(p) == 6: d = np.array(p[3:], np.float32)
                elif s['axis'] is not None:
                    ax = np.array(s['axis'], np.float32); ax /= np.linalg.norm(ax)
                    dec = (s['decl'][0] if s['decl'] else 0) + rng.uniform(-1, 1) * (s['decl'][1] if s['decl'] else 0)
                    ph = rng.uniform(0, 2 * math.pi)
                    o = np.cross(ax, [1, 0, 0] if abs(ax[0]) < 0.9 else [0, 1, 0]); o /= np.linalg.norm(o); o2 = np.cross(ax, o)
                    d = ax * math.cos(dec) + (o * math.cos(ph) + o2 * math.sin(ph)) * math.sin(dec)
                else:
                    d = rng.normal(0, 1, 3); d /= np.linalg.norm(d)
                life = max(0.05, s['life'][0] + rng.uniform(-1, 1) * s['life'][1])
                pos = R @ pos + Tr
                vel = R @ (d * sp)
                self.parts.append([pos, pos.copy(), vel.astype(np.float32), 0.0, life, s])
        for q in self.parts:
            q[1] = q[0].copy()
            q[2] = q[2] + np.array([0, 0, q[5]['grav']], np.float32) * dt
            q[0] = q[0] + q[2] * dt
            q[3] += dt
        self.parts = [q for q in self.parts if q[3] < q[4]]

    def frame(self):
        if not self.parts: return None
        P = np.array([q[0] for q in self.parts]); Q = np.array([q[1] for q in self.parts])
        cols = []
        for q in self.parts:
            s = q[5]; f = q[3] / q[4]
            fi, fo = s['fade']
            a = min(1.0, f / max(1e-3, fi)) * min(1.0, (1 - f) / max(1e-3, fo)) * s['alpha']
            sz = s['scale'][0] + (s['scale'][1] - s['scale'][0]) * f
            cols.append(np.array([min(1.0, c * s['hot']) for c in s['col']]) * a * (0.6 + 0.4 * sz) * (0.8 + 0.6 * s['size'][0]))
        return dict(p=P.astype(np.float32), prev=Q.astype(np.float32), col=np.array(cols, np.float32))


def splat(cam, Z, fr, k=1.0):
    acc = np.zeros((RH, RW, 3), np.float32)
    if fr is None: return acc
    for j in range(6):
        f = j / 5
        P = fr['prev'] + (fr['p'] - fr['prev']) * (0.6 + 0.4 * f)
        Q = cam.proj(P)
        ok = (Q[:, 2] > 1) & (Q[:, 0] >= 1) & (Q[:, 0] < RW - 2) & (Q[:, 1] >= 1) & (Q[:, 1] < RH - 2)
        Q, col = Q[ok], fr['col'][ok] / 6
        xi, yi = Q[:, 0].astype(int), Q[:, 1].astype(int)
        if Z is not None:
            vis = Z[yi, xi] > Q[:, 2] - 4
            Q, col, xi, yi = Q[vis], col[vis], xi[vis], yi[vis]
        fx, fy = (Q[:, 0] - xi)[:, None], (Q[:, 1] - yi)[:, None]
        for dx, dy, w in ((0, 0, (1 - fx) * (1 - fy)), (1, 0, fx * (1 - fy)), (0, 1, (1 - fx) * fy), (1, 1, fx * fy)):
            np.add.at(acc, (yi + dy, xi + dx), col * w)
    return (cv2.GaussianBlur(acc, (0, 0), 0.7) * 9.0 + cv2.GaussianBlur(acc, (0, 0), 3.5) * 2.5) * k


# ------------------------------------------------------------------------------------------------ the solid pieces
def load_tex(name):
    d = np.asarray(Image.open(TP.OUT / f'{name}_d.png').convert('RGBA'))
    n = np.asarray(Image.open(TP.OUT / f'{name}_n.png').convert('RGBA'))
    g = np.asarray(Image.open(TP.OUT / f'{name}_g.png').convert('RGB')) if (TP.OUT / f'{name}_g.png').exists() else None
    return d, n, g


def solid_frames(name, ground, col, secs, out_frames, label):
    V, T, F, _ = TP.model_frame(name, ground)
    texs = {name: load_tex(name), f'{name}_side': load_tex(f'{name}_side')}
    lo, hi = V.min(0), V.max(0)
    size = float(max(hi - lo))
    mid = (lo + hi) / 2
    sim = Sim(TP.solid_systems(name))
    col = np.array(col, np.float32)
    yy = np.linspace(0, 1, RH)[:, None, None]
    bg = (np.array([0.010, 0.012, 0.022]) * (1 - yy) + np.array([0.035, 0.034, 0.040]) * yy).astype(np.float32) * np.ones((1, RW, 1), np.float32)
    n = int(secs * FPS)
    for k in range(int(1.5 * FPS)): sim.step(-1.5 + k / FPS, 1 / FPS)     # (its particles already going)
    for i in range(n):
        t = i / FPS
        sim.step(t, 1 / FPS)
        a = math.radians(-35 + 70 * t / secs)
        dist = size * 2.7
        eye = (mid[0] + math.sin(a) * dist, mid[1] - math.cos(a) * dist, mid[2] + size * 0.18)
        cam = AP.Cam(eye, tuple(mid), 40, RW, RH)
        G = AP.gbuffer(cam, [(V, T, F, 0)], texs)
        Z, alb, nrm, spec, glow, mat = G
        L = np.array([0.4, -0.6, 0.7], np.float32); L /= np.linalg.norm(L)
        nd = np.clip((nrm * L).sum(-1), 0, 1)[..., None]
        moon = np.array([0.78, 0.80, 0.90], np.float32)
        img = alb * (moon * nd * 1.05 + 0.22)
        breathe = 0.8 + 0.35 * (0.5 - 0.5 * math.cos(2 * math.pi * t / 4.0))
        em = glow.max(-1)[..., None] * col * 1.05 * breathe
        img = img + em + cv2.GaussianBlur(em, (0, 0), 5) * 0.3 + cv2.GaussianBlur(em, (0, 0), 16) * 0.12
        img = np.where(np.isinf(Z)[..., None], bg, img)
        img = img + splat(cam, Z, sim.frame())
        out_frames(tone(img), t, label)


def tone(img):
    return np.clip(img / (1 + 0.12 * img), 0, 1) ** (1 / 1.05)


# ------------------------------------------------------------------------------------------------ the spectral pieces (light cards)
def card(acc, cam, corners, tex, gain=1.0):
    """a card of light added into the frame: its four world corners, his picture on it (u right, v down)"""
    Q = cam.proj(np.array(corners, np.float32))
    if (Q[:, 2] < 1).any(): return
    h, w = tex.shape[:2]
    src = np.float32([[0, 0], [w - 1, 0], [w - 1, h - 1], [0, h - 1]])
    M = cv2.getPerspectiveTransform(src, Q[:, :2].astype(np.float32))
    acc += cv2.warpPerspective(tex, M, (RW, RH), flags=cv2.INTER_LINEAR, borderValue=0) * gain


def light(name):
    return np.asarray(Image.open(TP.OUT / f'{name}.png').convert('RGB'), np.float32) / 255


def night_bg(top=(0.008, 0.010, 0.022), bot=(0.03, 0.03, 0.04)):
    yy = np.linspace(0, 1, RH)[:, None, None]
    return (np.array(top) * (1 - yy) + np.array(bot) * yy).astype(np.float32) * np.ones((1, RW, 1), np.float32)


def raven_frames(secs, out_frames, label):
    rgb, PWd, PH, k, cx, bw, sh = TP.raven_parts()
    tex = light('raven_light')
    th, tw = tex.shape[:2]
    bu0, bu1 = int((cx - bw) / PWd * tw), int((cx + bw) / PWd * tw)
    body, wr, wl = tex[:, bu0:bu1], tex[:, bu1:], tex[:, :bu0]
    ys = lambda py: (sh - py) * k
    sx = (bw) * k
    top, botm = ys(0), ys(PH)
    span = TP.RAVEN_SPAN / 2 - sx
    sim = Sim([dict(s) for s in [TP.sysdef('raven_trail', [(x, rng.uniform(-30, -10), 0.0) for x in rng.uniform(-TP.RAVEN_SPAN * 0.45, TP.RAVEN_SPAN * 0.45, 40)],
                                           70, (1.1, 0.35), (0.8, 0.3), (5, 4), 2, (0.55, 0.78, 1.0), 0.7, fade=(0.08, 0.6), scale=(1.0, 1.8), world=True)]], None)
    Rr, Wr = 190.0, 0.6
    def pose(t):
        ang = t * Wr
        pos = np.array([math.cos(ang) * Rr, math.sin(ang) * Rr, 520 + 20 * math.sin(t * 0.7)], np.float32)
        fwd = np.array([-math.sin(ang), math.cos(ang), 0], np.float32)
        right = np.cross(fwd, [0, 0, 1]).astype(np.float32)
        bank = 0.25
        up = np.array([0, 0, 1], np.float32) * math.cos(bank) + right * math.sin(bank)
        right = np.cross(fwd, up)
        return np.stack([right, fwd, up], 1).astype(np.float32), pos
    sim.xf = pose
    cam = AP.Cam((0, -430, 250), (0, 0, 500), 56, RW, RH)
    bg = night_bg()
    for k_ in range(int(1.5 * FPS)): sim.step(-1.5 + k_ / FPS, 1 / FPS)
    for i in range(int(secs * FPS)):
        t = i / FPS
        sim.step(t, 1 / FPS)
        R, pos = pose(t)
        beat = math.sin(t * 5.5) * (0.35 + 0.3 * max(0.0, math.sin(t * 0.4)))
        acc = np.zeros((RH, RW, 3), np.float32)
        W_ = lambda p: R @ np.array(p, np.float32) + pos
        card(acc, cam, [W_((-sx, top, 0)), W_((sx, top, 0)), W_((sx, botm, 0)), W_((-sx, botm, 0))], body)
        for sgn, img, b in ((1, wr, beat), (-1, wl, -beat)):
            c, s_ = math.cos(b), math.sin(b)
            def wing(x, y):   # (turned about the shoulder line, along y)
                lx = x * c; lz = x * s_ * sgn
                return W_((sgn * sx + sgn * lx, y, lz))
            if sgn > 0: cs = [wing(0, top), wing(span, top), wing(span, botm), wing(0, botm)]
            else: cs = [wing(span, top), wing(0, top), wing(0, botm), wing(span, botm)]
            card(acc, cam, cs, img)
        img = bg + acc * 1.05 + cv2.GaussianBlur(acc, (0, 0), 10) * 0.35 + splat(cam, None, sim.frame(), 0.8)
        out_frames(tone(img), t, label)


def wraith_frames(secs, out_frames, label):
    tex = light('wraith_light')
    h, w = tex.shape[:2]
    hw = w * TP.WRAITH_H / h / 2
    systems = []
    body = [(rng.normal(0, hw * 0.35), rng.normal(0, 12), rng.uniform(10, TP.WRAITH_H * 0.8)) for _ in range(80)]
    feet = [(rng.normal(0, hw * 0.4), rng.normal(0, 20), rng.uniform(0, 40)) for _ in range(40)]
    systems = [TP.sysdef('wraith_mist', body + feet, 40, (2.0, 0.6), (1.6, 0.5), (8, 6), 4, TP.VIOLET, 0.4, fade=(0.2, 0.7), scale=(0.7, 2.0), world=True),
               TP.sysdef('wraith_motes', body, 16, (1.6, 0.5), (0.45, 0.15), (14, 6), 10, TP.VIOLET, 0.9, axis=(0, 0, 1), decl=(0.4, 0.3), hot=1.5)]
    pos_at = lambda t: np.array([-80 + 40 * t, 0, 8 + 6 * math.sin(t * 1.3)], np.float32)
    sim = Sim(systems, lambda t: (np.eye(3, dtype=np.float32), pos_at(t)))
    cam = AP.Cam((40, -520, 150), (40, 0, 120), 40, RW, RH)
    bg = night_bg()
    # (the ground: a faint dark plain)
    for k_ in range(int(1.5 * FPS)): sim.step(-1.5 + k_ / FPS, 1 / FPS)
    for i in range(int(secs * FPS)):
        t = i / FPS
        sim.step(t, 1 / FPS)
        p = pos_at(t)
        acc = np.zeros((RH, RW, 3), np.float32)
        # (always facing you, upright: across the camera's right)
        rx = cam.R[0] * np.array([1, 1, 0]); rx /= np.linalg.norm(rx)
        c = [p - rx * hw + [0, 0, TP.WRAITH_H], p + rx * hw + [0, 0, TP.WRAITH_H], p + rx * hw, p - rx * hw]
        card(acc, cam, c, tex, 0.95 + 0.1 * math.sin(t * 2.1))
        img = bg + acc + cv2.GaussianBlur(acc, (0, 0), 12) * 0.3 + splat(cam, None, sim.frame())
        out_frames(tone(img), t, label)


def beam_frames(secs, out_frames, label):
    core = light('beam_core'); gnd = light('beam_ground')
    strike = [(rng.normal(0, 12), rng.normal(0, 12), rng.uniform(2, 20)) for _ in range(30)]
    ring = [(math.cos(a) * r, math.sin(a) * r, 4.0) for a, r in zip(rng.uniform(0, 2 * math.pi, 60), rng.uniform(30, 180, 60))]
    systems = [TP.sysdef('beam_sparks', strike, 90, (0.6, 0.25), (0.45, 0.12), (220, 120), -260, TP.RED, 1.0, axis=(0, 0, 1), decl=(1.0, 0.4), hot=1.8, fade=(0.03, 0.5)),
               TP.sysdef('beam_embers', ring, 40, (1.6, 0.5), (0.55, 0.15), (28, 12), 16, TP.RED, 0.9, axis=(0, 0, 1), decl=(0.25, 0.2), hot=1.5)]
    sim = Sim(systems)
    cam = AP.Cam((0, -950, 230), (0, 0, 420), 52, RW, RH)
    bg = night_bg()
    period = 3.0
    for i in range(int(secs * FPS)):
        t = i / FPS
        tc = t % period
        # (as the game: let down out of the sky over a second, standing a second, its foot drawn up into it over the last)
        up, sq = 0.0, 1.0
        if tc < 1.0: f = tc; up = 1800 * (1 - f) * (1 - f)
        elif tc > 2.0: f = min(1.0, tc - 2.0); sq = max(0.002, 1 - f * f * (3 - 2 * f)); up = TP.BEAM_H * (1 - sq)
        standing = 1.0 <= tc <= 2.4
        if standing: sim.step(t, 1 / FPS)
        else:
            for q in sim.parts:
                q[1] = q[0].copy(); q[2] = q[2] + np.array([0, 0, q[5]['grav']], np.float32) / FPS; q[0] = q[0] + q[2] / FPS; q[3] += 1 / FPS
            sim.parts = [q for q in sim.parts if q[3] < q[4]]
        acc = np.zeros((RH, RW, 3), np.float32)
        for j in range(3):
            a = math.pi * j / 3; c, s = math.cos(a), math.sin(a)
            Hh = TP.BEAM_H * sq
            cs = [(-TP.BEAM_W * c, -TP.BEAM_W * s, up + Hh), (TP.BEAM_W * c, TP.BEAM_W * s, up + Hh), (TP.BEAM_W * c, TP.BEAM_W * s, up), (-TP.BEAM_W * c, -TP.BEAM_W * s, up)]
            card(acc, cam, cs, core, (1.0 + 0.15 * math.sin(t * 18)) / 1.6)
        if tc >= 0.95:
            gw = 260.0; gh = gw * gnd.shape[0] / gnd.shape[1] * 2.0
            card(acc, cam, [(-gw, gh / 2, 2), (gw, gh / 2, 2), (gw, -gh / 2, 2), (-gw, -gh / 2, 2)], gnd, smooth(0.95, 1.15, tc) * (1 - smooth(2.4, 3.0, tc)))
        img = bg + acc + cv2.GaussianBlur(acc, (0, 0), 14) * 0.35 + splat(cam, None, sim.frame())
        out_frames(tone(img), t, label)


def moon_frames(secs, out_frames, label):
    tex = light('blood_moon')
    yy = np.linspace(0, 1, RH)[:, None, None]
    sky = (np.array([0.05, 0.004, 0.004]) * (1 - yy) + np.array([0.18, 0.025, 0.02]) * yy).astype(np.float32) * np.ones((1, RW, 1), np.float32)
    # (the city's dark line against it: roofs and a tower)
    sil = np.zeros((RH, RW), np.uint8)
    xs = np.arange(0, RW + 40, 40)
    r2 = np.random.default_rng(3)
    pts = [(0, RH)] + [(int(x), int(RH * 0.80 - r2.uniform(0, 60) - (140 if 600 < x < 680 else 0))) for x in xs] + [(RW, RH)]
    cv2.fillPoly(sil, [np.array(pts, np.int32)], 255)
    sil = cv2.GaussianBlur(sil, (0, 0), 1.2)[..., None] / 255
    for i in range(int(secs * FPS)):
        t = i / FPS
        acc = np.zeros((RH, RW, 3), np.float32)
        R_ = 300 + 6 * t
        cxm, cym = RW * 0.62, RH * 0.36 + 4 * t
        h, w = tex.shape[:2]
        src = np.float32([[0, 0], [w - 1, 0], [w - 1, h - 1], [0, h - 1]])
        dst = np.float32([[cxm - R_, cym - R_], [cxm + R_, cym - R_], [cxm + R_, cym + R_], [cxm - R_, cym + R_]])
        acc += cv2.warpPerspective(tex, cv2.getPerspectiveTransform(src, dst), (RW, RH))
        img = sky + acc + cv2.GaussianBlur(acc, (0, 0), 30) * 0.25
        img = img * (1 - sil) + sil * np.array([0.015, 0.006, 0.006])
        out_frames(tone(img), t, label)


# ------------------------------------------------------------------------------------------------ the reel
PIECES = [
    ('rotseal', 'rot_seal.png', 'Purge the Rot - the rot-seal'),
    ('totem', 'trial_totem.png', 'Shoot the Totems - the dragon-skull totem'),
    ('runestone', 'trial_runestone.png', 'Capture the Stones - the runestone'),
    ('markedstone', 'trial_markedstone.png', 'The Marked One - the altar stone it carries'),
    ('echoshard', 'trial_echoshard.png', 'Echo Shards - a shard'),
    ('raven', 'spirit_raven.png', 'Spirit Ravens - circling overhead'),
    ('wraith', 'fx_wraith.png', 'The Wraiths - its spectral body'),
    ('beam', 'fx_nightbeam.png', 'The night beam - the dead come down in it'),
    ('moon', 'fx_bloodmoon.png', 'Blood Moon - the red moon over the city'),
]


def main(only):
    fr = TP.OUT / 'frames'; fr.mkdir(exist_ok=True)
    for f in fr.glob('*.jpg'): f.unlink()
    font = ImageFont.truetype(FONT, 30); small = ImageFont.truetype(FONT, 22)
    idx = [0]
    sel = [p for p in PIECES if not only or p[0] in only]

    jobs = int(os.environ.get('JOBS', '2'))
    # (each piece its own clip, rendered side by side in forked workers, then joined)
    clips = []
    pids = []
    for w_ in range(jobs):
        pid = os.fork()
        if pid == 0:
            for j, (name, pic, label) in enumerate(sel):
                if j % jobs != w_: continue
                d = TP.OUT / f'clip_{name}'; d.mkdir(exist_ok=True)
                for f in d.glob('*.jpg'): f.unlink()
                idx[0] = 0
                global_fr = d
                def writer_for(pic=pic, label=label, d=d):
                    ref = Image.open(TP.REF / pic).convert('RGB'); ref.thumbnail((PW - 40, H - 160))
                    def out(img, t, lab):
                        canvas = Image.new('RGB', (W, H), (8, 8, 10))
                        canvas.paste(ref, ((PW - ref.width) // 2, (H - ref.height) // 2))
                        canvas.paste(Image.fromarray((img * 255).astype(np.uint8)), (PW, 0))
                        dr = ImageDraw.Draw(canvas)
                        dr.text((30, 24), 'his picture', font=small, fill=(170, 170, 170))
                        dr.text((PW + 30, 24), 'in game', font=small, fill=(170, 170, 170))
                        dr.text((30, H - 60), lab, font=font, fill=(235, 225, 205))
                        canvas.save(d / f'{idx[0]:05d}.jpg', quality=93)
                        idx[0] += 1
                    return out
                wr = writer_for()
                solid = {s[0]: s for s in TP.SOLID}
                if name in solid:
                    s = solid[name]
                    solid_frames(name, s[9], s[7], SECS, wr, label)
                elif name == 'raven': raven_frames(SECS + 1, wr, label)
                elif name == 'wraith': wraith_frames(SECS, wr, label)
                elif name == 'beam': beam_frames(SECS * 1.5, wr, label)
                elif name == 'moon': moon_frames(SECS, wr, label)
                tmp = TP.OUT / f'clip_{name}.part.mp4'
                subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', str(d / '%05d.jpg'), '-c:v', 'libx264', '-preset', 'veryfast',
                                '-pix_fmt', 'yuv420p', '-crf', '17', str(tmp)], check=True)
                os.replace(tmp, TP.OUT / f'clip_{name}.mp4')
                print('clip', name, flush=True)
            os._exit(0)
        pids.append(pid)
    for p in pids: os.waitpid(p, 0)
    lst = TP.OUT / 'clips.txt'
    lst.write_text(''.join(f"file '{TP.OUT / f'clip_{p[0]}.mp4'}'\n" for p in PIECES if (TP.OUT / f'clip_{p[0]}.mp4').exists()))
    out = TP.OUT / 'trial_preview.mp4'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', str(lst), '-c', 'copy', str(out)], check=True)
    print(out)
