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
FIXA = None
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
            cols.append(np.array([min(1.0, c * s['hot']) for c in s['col']]) * a * (0.6 + 0.4 * sz) * (0.8 + 0.6 * min(s['size'][0], 1.5)))
        sz = np.array([q[5]['size'][0] * (q[5]['scale'][0] + (q[5]['scale'][1] - q[5]['scale'][0]) * q[3] / q[4]) for q in self.parts], np.float32)
        return dict(p=P.astype(np.float32), prev=Q.astype(np.float32), col=np.array(cols, np.float32), size=sz)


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
    out = (cv2.GaussianBlur(acc, (0, 0), 0.7) * 9.0 + cv2.GaussianBlur(acc, (0, 0), 3.5) * 2.5) * k
    # (round 2: soft mist and flame particles drawn their own size - a soft puff as wide as the particle is on screen)
    big = fr['size'] > 3.0
    if big.any():
        Q = cam.proj(fr['p'][big]); col = fr['col'][big]; sz = fr['size'][big]
        ok = (Q[:, 2] > 1) & (Q[:, 0] >= 1) & (Q[:, 0] < RW - 2) & (Q[:, 1] >= 1) & (Q[:, 1] < RH - 2)
        Q, col, sz = Q[ok], col[ok], sz[ok]
        rad = sz * cam.k / Q[:, 2]
        for lo, hi in ((0, 3), (3, 7), (7, 14), (14, 1e9)):
            m = (rad >= lo) & (rad < hi)
            if not m.any(): continue
            lay = np.zeros((RH, RW, 3), np.float32)
            np.add.at(lay, (Q[m, 1].astype(int), Q[m, 0].astype(int)), col[m])
            sig = max(1.0, float(np.median(rad[m])) * 0.6)
            puff = cv2.GaussianBlur(lay, (0, 0), sig) * (2.2 * sig * sig) * 0.5 * k
            if Z is not None:
                # (Dec 19: as the game draws them - each puff hidden where the model stands in front of it, never laid over a wall
                # that hides it)
                dz = np.zeros((RH, RW), np.float32); wz = np.zeros((RH, RW), np.float32)
                np.add.at(dz, (Q[m, 1].astype(int), Q[m, 0].astype(int)), Q[m, 2]); np.add.at(wz, (Q[m, 1].astype(int), Q[m, 0].astype(int)), 1.0)
                dz = cv2.GaussianBlur(dz, (0, 0), sig); wz = cv2.GaussianBlur(wz, (0, 0), sig)
                pd = dz / np.maximum(wz, 1e-6)
                puff *= (~(Z < pd - 2))[..., None]
            out += puff
    return out


# ------------------------------------------------------------------------------------------------ the solid pieces
def load_tex(name):
    d = np.asarray(Image.open(TP.OUT / f'{name}_d.png').convert('RGBA'))
    n = np.asarray(Image.open(TP.OUT / f'{name}_n.png').convert('RGBA'))
    g = np.asarray(Image.open(TP.OUT / f'{name}_g.png').convert('RGB')) if (TP.OUT / f'{name}_g.png').exists() else None
    return d, n, g


def solid_frames(name, ground, col, secs, out_frames, label):
    V, T, F, _ = TP.model_frame(name, ground)
    texs = {name: load_tex(name), f'{name}_side': load_tex(f'{name}_side')}
    meshes = [(V, T, F, 0)]
    runes = []; eyef = []; eyec = []
    if name == 'totem':
        eyef = TP.eye_flames(); eyec = TP.eye_cores()
        star = np.asarray(Image.open(TP.OUT / 'eye_star.png').convert('RGB'), np.float32) / 255 * np.array(TP.VIOLET, np.float32)
        fa = np.asarray(Image.open('/mnt/user-data/uploads/un_tmp/vrtex/textures/effects/fxfireanim04loop.dds').convert('RGBA'), np.float32) / 255
        fire = fa[..., :3] * fa[..., 3:4] * np.array(TP.VIOLET, np.float32) * 1.6
        fh, fw = fire.shape[0] // 4, fire.shape[1] // 8   # (round 3: Skyrim's own dragon skull on the stand - his game's copy, for the preview only)
        SV, ST, SF = TP.skull_native()
        SV = TP.to_totem(SV @ TP.skull_pitch().T)
        sk = TP.SKULL_SRC / 'textures' / 'actors' / 'dragon'
        texs[SF[0][0]] = (np.asarray(Image.open(sk / 'dragonskeleton.dds').convert('RGBA')), np.asarray(Image.open(sk / 'dragonskeleton_n.dds').convert('RGBA').resize((4096, 4096))), None)
        meshes.append((SV, ST, SF, 0))
        rt = np.asarray(Image.open(TP.OUT / 'totem_runes.png').convert('RGB'), np.float32) / 255
        for nm, Vs, Ts in TP.rune_strips():
            A = np.array(Vs, np.float32)
            runes.append((A[:, :3], A[:, 3:5], Ts, rt))
        V = np.vstack([V, SV])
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
        a = math.radians(-35 + 70 * t / secs) if FIXA is None else math.radians(FIXA)
        dist = size * 2.7
        eye = (mid[0] + math.sin(a) * dist, mid[1] - math.cos(a) * dist, mid[2] + size * 0.18)
        eye_ = eye
        cam = AP.Cam(eye, tuple(mid), 40, RW, RH)
        G = AP.gbuffer(cam, meshes, texs)
        Z, alb, nrm, spec, glow, mat = G
        L = np.array([0.4, -0.6, 0.7], np.float32); L /= np.linalg.norm(L)
        nd = np.clip((nrm * L).sum(-1), 0, 1)[..., None]
        moon = np.array([0.78, 0.80, 0.90], np.float32)
        img = alb * (moon * nd * 1.15 + 0.30)
        breathe = 0.8 + 0.35 * (0.5 - 0.5 * math.cos(2 * math.pi * t / 4.0))
        em = glow.max(-1)[..., None] * col * TP.EMIT.get(name, 1.2) * 0.85 * breathe
        img = img + em + cv2.GaussianBlur(em, (0, 0), 5) * 0.3 + cv2.GaussianBlur(em, (0, 0), 16) * 0.12
        img = np.where(np.isinf(Z)[..., None], bg, img)
        if runes:
            gr = np.asarray(Image.open(TP.OUT / 'totem_runegroove.png').convert('RGBA'), np.float32) / 255
            pre = np.dstack([gr[..., :3] * gr[..., 3:4], np.repeat(gr[..., 3:4], 3, -1)])   # (premultiplied colour, then its alpha)
            gc = np.zeros_like(img); ga = np.zeros_like(img)
            for RV, RU, RT, rt in runes:
                add_mesh(gc, cam, RV, RU, RT, pre[..., :3], 1.0, Zbuf=Z)
                add_mesh(ga, cam, RV, RU, RT, pre[..., 3:], 1.0, Zbuf=Z)
            img = img * (1 - np.clip(ga, 0, 1)) + gc
            acc = np.zeros_like(img)
            for RV, RU, RT, rt in runes: add_mesh(acc, cam, RV, RU, RT, rt, 0.95 * breathe, Zbuf=Z)
            # (the eye flames: Skyrim's fire flipbook, upright cards facing the camera)
            for (ex, ey, ez, w, hgt, fps, ph) in eyef:
                fi = int((t + ph) * fps) % 32; cx_, cy_ = fi % 8, fi // 8
                cell = fire[cy_ * fh:(cy_ + 1) * fh, cx_ * fw:(cx_ + 1) * fw]
                right = np.cross(np.array([0, 0, 1.0]), np.array(cam.target if hasattr(cam, 'target') else mid) - np.array(eye_))
                right = right / (np.linalg.norm(right) + 1e-9)
                c0 = np.array([ex, ey, ez])
                cs = [c0 - right * w / 2 + [0, 0, hgt * 0.8], c0 + right * w / 2 + [0, 0, hgt * 0.8], c0 + right * w / 2 - [0, 0, hgt * 0.2], c0 - right * w / 2 - [0, 0, hgt * 0.2]]
                fl = np.zeros_like(img); card(fl, cam, cs, cell, 1.0 * breathe)
                zc = float(cam.proj(c0[None].astype(np.float32))[0, 2])
                acc += fl * ((Z >= zc - 0.5) | np.isinf(Z))[..., None]   # (hidden behind the bone, as the game's depth test does)
            for (ex, ey, ez) in eyec:
                c0 = np.array([ex, ey, ez]); right = np.cross(np.array([0, 0, 1.0]), mid - np.array(eye_)); right /= np.linalg.norm(right) + 1e-9
                up_ = np.cross(right, mid - np.array(eye_)); up_ /= np.linalg.norm(up_) + 1e-9; up_ = -up_ if up_[2] < 0 else up_
                cs = [c0 - right * 1.8 + up_ * 1.8, c0 + right * 1.8 + up_ * 1.8, c0 + right * 1.8 - up_ * 1.8, c0 - right * 1.8 - up_ * 1.8]
                st = np.zeros_like(img); card(st, cam, cs, star, 2.2 * (0.95 + 0.25 * math.sin(t * 2.6)))
                zc = float(cam.proj(c0[None].astype(np.float32))[0, 2])
                acc += st * ((Z >= zc - 0.5) | np.isinf(Z))[..., None]
            img = img + acc + cv2.GaussianBlur(acc, (0, 0), 4) * 0.4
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


def add_mesh(acc, cam, V, UV, tris, tex, gain=1.0, Zbuf=None):
    """a mesh of light added into the frame (additive, no depth - as the game draws its spectral shapes): each triangle warped from
    its own corner of the texture"""
    S = cam.proj(np.asarray(V, np.float32))
    th, tw = tex.shape[:2]
    for a, b, c in tris:
        p = S[[a, b, c]]
        if (p[:, 2] < 1).any(): continue
        x0, y0 = np.floor(p[:, :2].min(0)).astype(int); x1, y1 = np.ceil(p[:, :2].max(0)).astype(int)
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, RW - 1), min(y1, RH - 1)
        if x1 < x0 or y1 < y0: continue
        yy, xx = np.mgrid[y0:y1 + 1, x0:x1 + 1].astype(np.float32) + 0.5
        (ax, ay, _), (bx, by, _), (cx, cy, _) = p
        den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(den) < 1e-9: continue
        l0 = ((by - cy) * (xx - cx) + (cx - bx) * (yy - cy)) / den
        l1 = ((cy - ay) * (xx - cx) + (ax - cx) * (yy - cy)) / den
        l2 = 1 - l0 - l1
        ins = (l0 >= -1e-4) & (l1 >= -1e-4) & (l2 >= -1e-4)
        if Zbuf is not None:   # (hidden behind what is solid)
            z = 1 / (l0 / p[0, 2] + l1 / p[1, 2] + l2 / p[2, 2])
            ins &= z < Zbuf[y0:y1 + 1, x0:x1 + 1] + 0.6
        if not ins.any(): continue
        uv = UV[a][None, None] * l0[..., None] + UV[b][None, None] * l1[..., None] + UV[c][None, None] * l2[..., None]
        tx = np.clip((uv[..., 0] * (tw - 1)).astype(int), 0, tw - 1); ty = np.clip((uv[..., 1] * (th - 1)).astype(int), 0, th - 1)
        acc[y0:y1 + 1, x0:x1 + 1] += tex[ty, tx] * ins[..., None] * gain


def raven_frames(secs, out_frames, label):
    """(round 2) the raven's own mesh: its body and its jointed wings, beating as src/CurseTrials.inl beats them"""
    if not TP.RAVEN_MESH: TP.build_raven()
    tex = light('raven_light')
    J = TP.RAVEN_MESH['_joints']
    parts = {k: (np.array([v[:3] for v in m[0]], np.float32), np.array([v[3:] for v in m[0]], np.float32), m[1], m[2])
             for k, m in TP.RAVEN_MESH.items() if not k.startswith('_')}
    trail = [(x, rng.uniform(-45, -15), 0.0) for x in rng.uniform(-TP.RAVEN_SPAN * 0.48, TP.RAVEN_SPAN * 0.48, 60)]
    sim = Sim([TP.sysdef('raven_trail', trail, 160, (1.3, 0.4), (1.2, 0.4), (6, 4), 2, (0.55, 0.78, 1.0), 0.6, fade=(0.08, 0.6), scale=(1.0, 2.2), world=True),
               TP.sysdef('raven_motes', trail, 60, (1.6, 0.5), (0.4, 0.12), (10, 6), 4, (0.65, 0.85, 1.0), 1.0, fade=(0.1, 0.6), hot=1.6, world=True)], None)
    Rr, Wr, SC = 260.0, 0.5, 1.3
    def pose(t):
        ang = t * Wr
        pos = np.array([math.cos(ang) * Rr, math.sin(ang) * Rr, 520 + 20 * math.sin(t * 0.7)], np.float32)
        fwd = np.array([-math.sin(ang), math.cos(ang), 0], np.float32)
        right = np.cross(fwd, [0, 0, 1]).astype(np.float32)
        bank = 0.25
        up = np.array([0, 0, 1], np.float32) * math.cos(bank) + right * math.sin(bank)
        right = np.cross(fwd, up)
        return np.stack([right, fwd, up], 1).astype(np.float32) * SC, pos
    sim.xf = pose
    cam = AP.Cam((0, -760, 120), (0, 0, 500), 50, RW, RH)
    bg = night_bg()
    def roty(a):
        c, s_ = math.cos(a), math.sin(a)
        return np.array([[c, 0, s_], [0, 1, 0], [-s_, 0, c]], np.float32)
    for k_ in range(int(1.5 * FPS)): sim.step(-1.5 + k_ / FPS, 1 / FPS)
    for i in range(int(secs * FPS)):
        t = i / FPS
        sim.step(t, 1 / FPS)
        R, pos = pose(t)
        amp = 0.5 + 0.25 * max(0.0, math.sin(t * 0.4))
        beat = math.sin(t * 5.5) * amp
        fold = math.sin(t * 5.5 - 0.9) * 0.8 * amp / 0.75
        # (the game's Euler Y turn, as NiMatrix3: positive lifts the right wing's tip)
        local = {'WR': (np.array(J['WR']), roty(-beat)), 'WL': (np.array(J['WL']), roty(beat)),
                 'WR2': (np.array(J['WR2']), roty(-fold)), 'WL2': (np.array(J['WL2']), roty(fold))}
        def xf(node):
            if node is None: return np.eye(3, dtype=np.float32), np.zeros(3, np.float32)
            parent = {'WR2': 'WR', 'WL2': 'WL'}.get(node)
            pr, pt = xf(parent)
            tr, rr = local[node]
            return pr @ rr, pr @ tr + pt
        acc = np.zeros((RH, RW, 3), np.float32)
        for k, (P, UV, T, par) in parts.items():
            lr, lt = xf(par)
            Wp = (R @ (P @ lr.T + lt).T).T + pos
            one = np.zeros_like(acc)
            add_mesh(one, cam, Wp, UV, T, tex, 1.3)
            acc = np.maximum(acc, one)   # (edges shared by two parts drawn once, as the game's rasteriser does)
        img = bg + acc * 1.05 + cv2.GaussianBlur(acc, (0, 0), 10) * 0.35 + splat(cam, None, sim.frame(), 0.8)
        out_frames(tone(img), t, label)


WISP_XF = {'BodyWrapFabric': (66.86, -31.46, -31.42), 'WispMeshMain': (0.07, 1.30, 97.35), 'WispMeshArms': (0.07, 1.30, 97.35),
           'hoodFabric': (139.82, -14.56, -31.16), 'SkirtFabric01': (140.24, -14.73, -25.54)}


def ghost_body():
    """(for the preview only) the wraith's body: Skyrim's Wispmother (his pick, Dec 17) from his own game, in its rest pose - each part
    set by its own offset in the game's file"""
    obj = TP.OUT / 'ghost_wisp.obj'
    if not obj.exists():
        src = TP.SKULL_SRC / 'meshes' / 'actors' / 'wisp' / 'character assets' / 'wisp.nif'
        subprocess.run([str(TP.TOOLS / 'nifobj'), str(src), str(obj)], check=True, capture_output=True)
    grp, g = [], None
    for l in open(obj):
        if l.startswith('g '): g = l[2:].strip()
        elif l.startswith('v '): grp.append(g)
    V, T, F = AP.read_obj(obj)
    for i, gn in enumerate(grp): V[i] += np.array(WISP_XF.get(gn, (0, 0, 0)), np.float32)
    keep = {i for i, gn in enumerate(grp) if gn in WISP_XF}
    F = [f for f in F if f[1][0] in keep and f[2][0] in keep and f[3][0] in keep]
    V = np.stack([V[:, 1], -V[:, 0], V[:, 2]], 1)      # (facing where it drifts, +x; its gown streaming behind)
    return V, T, F


def wraith_frames(secs, out_frames, label):
    """(round 3) the wraith: the zombie's body as the game draws it - see-through violet (its effect shader, alpha 0.35) - and the mist,
    wisps and motes it sheds, left hanging so they trail out behind it as it drifts"""
    pos_at = lambda t: np.array([-110 + 55 * t, 25 * math.sin(t * 0.8), 6 * math.sin(t * 1.7)], np.float32)
    sim = Sim(TP.wraith_systems(), lambda t: (np.eye(3, dtype=np.float32), pos_at(t)))
    cam = AP.Cam((0, -500, 140), (0, 0, 95), 45, RW, RH)
    bg = night_bg()
    GV, GT, GF = ghost_body()
    flatn = np.dstack([np.full((8, 8, 2), 128, np.uint8), np.full((8, 8, 1), 255, np.uint8), np.full((8, 8, 1), 255, np.uint8)])
    wt = TP.SKULL_SRC / 'textures' / 'actors' / 'wisp'
    tw = {'cloth': np.asarray(Image.open(wt / 'wispclothtile.dds').convert('RGBA')), 'body': np.asarray(Image.open(wt / 'wisp.dds').convert('RGBA'))}
    gl = {m: (tw['cloth' if 'cloth' in m.lower() else 'body'], flatn, None) for m in {f[0] for f in GF}}
    vio = np.array(TP.VIOLET, np.float32)
    for k_ in range(int(4 * FPS)): sim.step(-4 + k_ / FPS, 1 / FPS)
    for i in range(int(secs * FPS)):
        t = i / FPS
        sim.step(t, 1 / FPS)
        p = pos_at(t)
        Z, alb, nrm, spec, glow, mat = AP.gbuffer(cam, [(GV + p, GT, GF, 0)], gl)
        hit = ~np.isinf(Z)
        view = np.array(cam.eye if hasattr(cam, 'eye') else (30, -430, 130), np.float32)
        nd = np.abs(nrm[..., 1])                      # (facing the camera: faint; its edges: bright - a ghost's rim)
        rim = np.clip(1 - nd, 0, 1) ** 2 + 0.6 * alb.mean(-1) ** 1.5
        # (its legs lost in the mist: the body fades out below its knees - the world height of each pixel from its depth)
        ys_, xs_ = np.mgrid[0:RH, 0:RW]
        knee = cam.proj(np.array([[p[0], p[1], 55.0], [p[0], p[1], 15.0]], np.float32))[:, 1]
        legfade = np.clip((knee[1] - ys_) / max(1.0, knee[1] - knee[0]), 0, 1)
        ghost = (0.07 + 0.75 * rim)[..., None] * vio * (hit * legfade)[..., None]
        img = bg + ghost + cv2.GaussianBlur(ghost, (0, 0), 5) * 0.4
        img = img + splat(cam, None, sim.frame())
        out_frames(tone(img), t, label)


def scrolled(tex, off, reps=1.0):
    """the strip tiled `reps` times down and slid by `off` of one tile (as the game's vscroll)"""
    h = tex.shape[0]
    n = int(math.ceil(reps)) + 1
    big = np.concatenate([tex] * n, 0)
    o = int((off % 1.0) * h)
    big = np.roll(big, -o, 0)
    return big[:int(h * reps)]


def card_alpha(rgb_acc, a_acc, cam, corners, tex_rgba, alpha=1.0):
    """an alpha-blended card (the game's blend=alpha): laid over what is already in the layer"""
    Q = cam.proj(np.array(corners, np.float32))
    if (Q[:, 2] < 1).any(): return
    h, w = tex_rgba.shape[:2]
    src = np.float32([[0, 0], [w - 1, 0], [w - 1, h - 1], [0, h - 1]])
    M = cv2.getPerspectiveTransform(src, Q[:, :2].astype(np.float32))
    t = cv2.warpPerspective(tex_rgba, M, (RW, RH), flags=cv2.INTER_LINEAR, borderValue=0)
    al = t[..., 3:4] * alpha
    rgb_acc[:] = rgb_acc * (1 - al) + t[..., :3] * al
    a_acc[:] = a_acc * (1 - al) + al


def foot_fade(h, top=1.0):
    """the beam cards' vertex fade, as rows down the card: top..full..clear at the foot"""
    z = 1 - np.linspace(0, 1, h)          # (1 at the top row, 0 at the foot)
    f = np.where(z > TP.BEAM_FOOT, top + (1 - top) * (1 - (z - TP.BEAM_FOOT) / (1 - TP.BEAM_FOOT)), z / TP.BEAM_FOOT)
    return f.astype(np.float32)[:, None, None]


def beam_frames(secs, out_frames, label):
    sfx = '_green' if TP.BEAM_GREEN else ''
    core = light('beam_core' + sfx); gnd = light('beam_ground' + sfx); crk = light('beam_crackle' + sfx)
    smk = np.asarray(Image.open(TP.OUT / f'beam_smoke{sfx}.png').convert('RGBA'), np.float32) / 255
    sim = Sim(TP.beam_systems()); gsim = Sim(TP.beam_ground_systems())
    cam = AP.Cam((0, -1150, 200), (0, 0, 400), 52, RW, RH)
    bg = night_bg()
    DROP, STAND, LIFT = 0.4, 1.0, 2.5      # (Dec 17: a lightning-fast strike, then slowly drawn up - src/Gun.cpp kRed*)
    period = DROP + STAND + LIFT + 0.4
    speeds = ((-0.6, 0.11), (-0.9, 0.17), (-0.5, 0.23), (-0.75, 0.13))
    coref = core * foot_fade(core.shape[0])
    for i in range(int(secs * FPS)):
        t = i / FPS
        tc = t % period
        up, sq = 0.0, 1.0
        if tc < DROP: f = tc / DROP; up = 1800 * (1 - f) * (1 - f)
        elif tc > DROP + STAND: f = min(1.0, (tc - DROP - STAND) / LIFT); sq = max(0.002, 1 - f * f * (3 - 2 * f)); up = TP.BEAM_H * (1 - sq)
        if tc > DROP + STAND + LIFT: sq = 0.0
        # (what rides on the column moves with its foot; the sparks it sheds stay where they were let go, falling)
        sim.xf = (lambda u_, s_: (lambda tt: (np.diag([1, 1, s_]).astype(np.float32), np.array([0, 0, u_], np.float32))))(up, sq)
        sim.step(t, 1 / FPS)
        ground_on = DROP - 0.02 <= tc <= DROP + STAND + LIFT
        if ground_on: gsim.step(t, 1 / FPS)
        acc = np.zeros((RH, RW, 3), np.float32)
        Hh = TP.BEAM_H * sq
        # (the smoke first: alpha cards round the column, darkening what is behind them)
        srgb = np.zeros((RH, RW, 3), np.float32); sa = np.zeros((RH, RW, 1), np.float32)
        cards = []
        for ring, (rad, n, spd) in enumerate(((TP.BEAM_W * 1.7, 8, -7.0), (TP.BEAM_W * 2.6, 10, -10.0))):
            for j in range(n):
                a = 2 * math.pi * (j + 0.5 * ring) / n
                ox, oy = math.cos(a) * rad, math.sin(a) * rad; cw = rad * 0.9; c, s = math.cos(a + math.pi / 2), math.sin(a + math.pi / 2)
                cards.append((oy, [(ox - cw * c, oy - cw * s, up + Hh), (ox + cw * c, oy + cw * s, up + Hh), (ox + cw * c, oy + cw * s, up), (ox - cw * c, oy - cw * s, up)], TP.BEAM_H / (cw * 2 * 2), spd))
        cards = []
        for j in range(3):
            if sq < 0.003: continue
            a = math.pi * j / 3; c, s = math.cos(a), math.sin(a)
            cw = TP.BEAM_W * 1.1
            reps = TP.BEAM_H / (TP.BEAM_W * 1.6 * 6) * sq
            strip = scrolled(core, t / (0.45 + 0.1 * j), max(0.05, reps)) * foot_fade(int(core.shape[0] * max(0.05, reps)))
            cs = [(-cw * c, -cw * s, up + Hh), (cw * c, cw * s, up + Hh), (cw * c, cw * s, up), (-cw * c, -cw * s, up)]
            card(acc, cam, cs, strip, 1.15 / 1.4)
        for j, (spd, per) in enumerate(speeds):
            a = math.pi * j / 4 + math.pi / 8; c, s = math.cos(a), math.sin(a); cw = TP.BEAM_W * 2.4
            reps = TP.BEAM_H / (cw * 2 * 4) * sq
            if reps < 0.05: continue   # (the lightning stays with the beam - Dec 17, 17:29)
            fl = 0.1 + 1.4 * (0.5 - 0.5 * math.cos(2 * math.pi * (t / per)))
            fl *= 1.0 if rng.random() > 0.3 else 0.2
            strip = scrolled(crk, t / spd, max(0.05, reps)) * foot_fade(int(crk.shape[0] * max(0.05, reps)))
            cs = [(-cw * c, -cw * s, up + Hh), (cw * c, cw * s, up + Hh), (cw * c, cw * s, up), (-cw * c, -cw * s, up)]
            card(acc, cam, cs, strip, fl * 0.95)
        if ground_on:
            # (the ground's cracks stay on the ground; as the column is drawn up they close in on its middle and go)
            k = 1.0 if tc < DROP + STAND else max(0.0, 1 - (tc - DROP - STAND) / LIFT)
            gw = 300.0 * (0.3 + 0.7 * k)
            pul = 0.75 + 0.35 * (0.5 - 0.5 * math.cos(2 * math.pi * t / 1.6))
            card(acc, cam, [(-gw, gw, 2), (gw, gw, 2), (gw, -gw, 2), (-gw, -gw, 2)], gnd, pul * smooth(DROP - 0.02, DROP + 0.08, tc) * k)
        base = bg * (1 - sa) + srgb * sa
        img = base + acc * (1 - 0.6 * sa) + cv2.GaussianBlur(acc, (0, 0), 14) * 0.35 + splat(cam, None, sim.frame()) + splat(cam, None, gsim.frame())
        out_frames(tone(img), t, label)


def moon_frames(secs, out_frames, label):
    tex = light('blood_moon'); c1 = light('blood_cloud1'); c2 = light('blood_cloud2')
    yy = np.linspace(0, 1, RH)[:, None, None]
    sky = (np.array([0.05, 0.004, 0.004]) * (1 - yy) + np.array([0.18, 0.025, 0.02]) * yy).astype(np.float32) * np.ones((1, RW, 1), np.float32)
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
        for ct, y0, y1, spd, g in ((c1, -0.10, 0.45, 140.0, 0.8), (c2, -0.75, -0.25, -95.0, 0.6)):
            ch, cw_ = ct.shape[:2]
            off = int(((t * 8) / spd) % 1.0 * cw_)       # (sped up 8x in the preview so the drift shows in a few seconds)
            band = np.roll(np.concatenate([ct, ct, ct, ct], 1), -off, 1)[:, :int(cw_ * 3.6)]
            S = R_ * 1.6
            bh, bw = band.shape[:2]
            src = np.float32([[0, 0], [bw - 1, 0], [bw - 1, bh - 1], [0, bh - 1]])
            dst = np.float32([[cxm - S * 5, cym - S * y1], [cxm + S * 5, cym - S * y1], [cxm + S * 5, cym - S * y0], [cxm - S * 5, cym - S * y0]])
            acc += cv2.warpPerspective(band, cv2.getPerspectiveTransform(src, dst), (RW, RH)) * g
        img = sky + acc + cv2.GaussianBlur(acc, (0, 0), 30) * 0.25
        img = img * (1 - sil) + sil * np.array([0.015, 0.006, 0.006])
        out_frames(tone(img), t, label)


def sealring_frames(secs, out_frames, label):
    """(Dec 17, 17:36, his picks) the rot-seal floating over its band of green mist 5 m out, and its own dead coming: a green flare and
    dark green smoke on the ring, the zombie walking out as it clears (the game's zombie - not drawn here)"""
    import trialsolids as TS2
    V, T, F, _ = TP.model_frame('rotseal', True)
    V = V + np.array([0, 0, 140], np.float32)
    texs = {'rotseal': load_tex('rotseal'), 'rotseal_side': load_tex('rotseal_side')}
    g = TS2.fbm(1024, 1024, 77, 6, 24)
    g = (g - g.min()) / (g.max() - g.min() + 1e-6)
    earth = np.stack([0.10 + 0.10 * g, 0.09 + 0.08 * g, 0.07 + 0.06 * g], -1)
    gd = np.dstack([(earth * 255).astype(np.uint8), np.full(g.shape, 255, np.uint8)])
    gn = np.dstack([np.full(g.shape, 128, np.uint8), np.full(g.shape, 128, np.uint8), np.full(g.shape, 255, np.uint8), np.full(g.shape, 255, np.uint8)])
    texs['ground'] = (gd, gn, None)
    S = 900.0
    GV = np.array([[-S, -S, 0], [S, -S, 0], [S, S, 0], [-S, S, 0]], np.float32)
    GT = np.array([[0, 1], [1, 1], [1, 0], [0, 0]], np.float32)
    GF = [('ground', (0, 0), (1, 1), (2, 2)), ('ground', (0, 0), (2, 2), (3, 3))]
    meshes = [(V, T, F, 0), (GV, GT, GF, 0)]
    seal = Sim([dict(q, pts=[(p[0], p[1], p[2] + 140) + tuple(p[3:]) for p in q['pts']]) for q in TP.solid_systems('rotseal')])
    ring = Sim(TP.seal_ring_systems())
    emerges = []
    col = np.array((0.10, 0.55, 0.16), np.float32)
    W_ = 0.10     # (the band turns: radians a second)
    c, s_ = math.cos(W_ / FPS), math.sin(W_ / FPS)
    Rz = np.array([[c, -s_, 0], [s_, c, 0], [0, 0, 1]], np.float32)
    def turn():
        for q in ring.parts: q[0] = Rz @ q[0]; q[1] = Rz @ q[1]; q[2] = Rz @ q[2]
    for k in range(int(3 * FPS)):
        seal.step(-3 + k / FPS, 1 / FPS); ring.step(-3 + k / FPS, 1 / FPS); turn()
    nxt = 0.6
    bg = night_bg()
    for i in range(int(secs * FPS)):
        t = i / FPS
        seal.step(t, 1 / FPS); ring.step(t, 1 / FPS); turn()
        if t >= nxt:
            a, r = rng.uniform(0, 2 * math.pi), rng.uniform(150, 320)
            at = np.array([math.cos(a) * r, math.sin(a) * r, 0], np.float32)
            e = Sim(TP.seal_emerge_systems(), emit_xf=(lambda at_: (lambda tt: (np.eye(3, dtype=np.float32), at_)))(at))
            emerges.append([e, t]); nxt = t + 2.4
        a = math.radians(-18 + 36 * t / secs)
        eye = (math.sin(a) * 1050, -math.cos(a) * 1050, 430)
        cam = AP.Cam(eye, (0, 0, 70), 50, RW, RH)
        Z, alb, nrm, spec, glow, mat = AP.gbuffer(cam, meshes, texs)
        L = np.array([0.4, -0.6, 0.7], np.float32); L /= np.linalg.norm(L)
        nd = np.clip((nrm * L).sum(-1), 0, 1)[..., None]
        img = alb * (np.array([0.62, 0.66, 0.78], np.float32) * nd * 0.9 + 0.22)
        breathe = 0.8 + 0.35 * (0.5 - 0.5 * math.cos(2 * math.pi * t / 4.0))
        em = glow.max(-1)[..., None] * col * TP.EMIT['rotseal'] * 0.85 * breathe
        img = img + em + cv2.GaussianBlur(em, (0, 0), 5) * 0.3
        img = np.where(np.isinf(Z)[..., None], bg, img)
        img = img + splat(cam, Z, seal.frame()) + splat(cam, Z, ring.frame())
        for e in emerges:
            e[0].step(t - e[1], 1 / FPS)
            img = img + splat(cam, Z, e[0].frame())
        emerges = [e for e in emerges if t - e[1] < 3.2]
        out_frames(tone(img), t, label)


# ------------------------------------------------------------------------------------------------ the reel
PIECES = [
    ('rotseal', 'rot_seal.png', 'Purge the Rot - the rot-seal'),
    ('totem', 'trial_totem.png', 'Shoot the Totems - the dragon-skull totem'),
    ('runestone', 'trial_runestone.png', 'Capture the Stones - the runestone'),
    ('markedstone', 'trial_markedstone.png', 'The Marked One - the altar stone it carries'),
    ('echoshard', 'trial_echoshard.png', 'Echo Shards - a shard'),
    ('raven', 'spirit_raven.png', 'Spirit Ravens - circling overhead'),
    ('wraith', 'fx_wraith.png', 'The Wraiths - its mist (the body is the zombie itself, a see-through violet ghost)'),
    ('beam', 'fx_nightbeam.png', 'The night beam - the dead come down in it'),
    ('moon', 'fx_bloodmoon.png', 'Blood Moon - the red moon over the city'),
    ('sealring', 'rot_seal.png', 'Purge the Rot - its own dead: the mist band at 5 m, a green flare and smoke where each comes'),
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
                elif name == 'sealring': sealring_frames(SECS * 2.5, wr, label)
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
