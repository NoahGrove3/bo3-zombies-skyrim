"""(Noah, Dec 10, 21:43: "The 2nd image is what I want the heavy attack to look like. The orb in the middle needs to look 3D and animated
as well as the outside effect swirling around it following my rules." His pick: same job, new look - it still pulls the dead in from
10 m for 5 s, then explodes in shadowflame.) The Shadowflame Scythe's heavy, after his picture (build/voidreaper/vortex_ref.jpg):
a glowing violet orb at the heart with a crackling ring of light inside it, and a wide violet swirl turning round it.

  the orb     a real sphere of Skyrim's swirl smoke (textures\\effects\\swirltile.dds), additive violet, its surface scrolling so it
              churns; Skyrim's soft falloff thins it at its edges so it reads as a volume, not a disc - plus its bright rim (ours,
              CurseOfAlduin\\fx\\vortex_limb.dds, a thin edge of light) facing you
  the ring    inside it, Skyrim's ward-edge lightning (textures\\effects\\wardedgebolt.dds) run round a ring, crackling as it scrolls
  the swirl   round it, Skyrim's swirl smoke on a wide disc wound into spiral arms, turning and drawing inward, soft at its rim
  the sparks  single violet sparks (textures\\effects\\fxsparkfieldparticles.dds) carried in along spiral lanes

Everything but the sphere faces you (billboard 2). Its middle 2.4 m above the ground.

    python3 tools/reapervortex.py  ->  assets/fx/Meshes/CurseOfAlduin/fx/reaper_rift.nif (+ assets/fx/Textures/CurseOfAlduin/fx/vortex_limb.dds)"""
import math, pathlib, random, subprocess
import numpy as np
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
MESH = ROOT / 'assets' / 'fx' / 'Meshes' / 'CurseOfAlduin' / 'fx'
TEX = ROOT / 'assets' / 'fx' / 'Textures' / 'CurseOfAlduin' / 'fx'
WORK = ROOT / 'build' / 'reapervortex'
SWIRL, BOLT, SPARKS = 'Effects\\swirltile.dds', 'Effects\\wardedgebolt.dds', 'Effects\\fxsparkfieldparticles.dds'
VIOLET, PINK, DEEP = '0.62,0.26,1.0', '0.95,0.55,1.0', '0.35,0.12,0.75'
MID, ORB = 170.0, 70.0          # (its middle's height; the orb's radius - about 2 m across)


def limb_tex():
    W = 512
    y, x = np.mgrid[-1:1:W * 1j, -1:1:W * 1j]
    d = np.hypot(x, y)
    rim = np.exp(-((d - 0.93) / 0.035) ** 2)                       # (a thin edge of light where the sphere turns away)
    inner = np.clip(1 - d, 0, 1) ** 0.5 * 0.18 * (d < 0.93)        # (a faint haze over its face)
    a = np.clip(rim + inner, 0, 1)
    img = np.dstack([0.85 * a, 0.55 * a, 1.0 * a, a]) * 255
    TEX.mkdir(parents=True, exist_ok=True); WORK.mkdir(parents=True, exist_ok=True)
    tmp = WORK / 'vortex_limb.png'; Image.fromarray(img.astype(np.uint8), 'RGBA').save(tmp)
    subprocess.run(['convert', str(tmp), '-define', 'dds:compression=dxt5', '-define', 'dds:mipmaps=8', str(TEX / 'vortex_limb.dds')], check=True)
    return 'CurseOfAlduin\\fx\\vortex_limb.dds'


def body_tex():
    """(Dec 10 in game: Skyrim's swirl smoke carries almost no alpha, so blended over the scene it vanished and the vortex washed out
    to white against the sky) ours: a dark violet churn with real coverage - fine fractal noise, tiling, its alpha the smoke's density"""
    rng = np.random.default_rng(5); W = 512; acc = np.zeros((W, W), np.float32)
    for o, amp in ((8, 1.0), (16, 0.55), (32, 0.3), (64, 0.18), (128, 0.1)):
        n = rng.standard_normal((o, o)).astype(np.float32)
        acc += amp * np.asarray(Image.fromarray(n).resize((W, W), Image.BICUBIC), np.float32) if False else amp * np.kron(n, np.ones((W // o, W // o), np.float32))
    import cv2
    acc = cv2.GaussianBlur(acc, (0, 0), 6)
    acc = (acc - acc.min()) / (np.ptp(acc) + 1e-6)
    a = np.clip(0.55 + 0.6 * (acc - 0.5), 0.25, 0.95)
    lum = 0.6 + 0.8 * acc
    img = np.dstack([0.20 * lum, 0.05 * lum, 0.40 * lum, a]) * 255
    tmp = WORK / 'vortex_body.png'; Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), 'RGBA').save(tmp)
    subprocess.run(['convert', str(tmp), '-define', 'dds:compression=dxt5', '-define', 'dds:mipmaps=8', str(TEX / 'vortex_body.dds')], check=True)
    return 'CurseOfAlduin\\fx\\vortex_body.dds'


def head(L, name, tex, col, scale, blend='add', bb=True, extra=''):
    L.append(f'shape {name} tex={tex} color={col},1 scale={scale} blend={blend} single=0 falloff=0 at=0,0,{MID}'
             + (' billboard=2' if bb else '') + extra)


def quads(L, rows, cols):
    for j in range(rows):
        for i in range(cols):
            a0 = j * (cols + 1) + i; b0 = a0 + cols + 1
            L.extend([f't {a0} {a0 + 1} {b0}', f't {a0 + 1} {b0 + 1} {b0}'])


def build():
    L = [f'out {MESH / "reaper_rift.nif"}']
    limb = limb_tex(); body = body_tex()
    # the swirl round it, drawn first (behind): a disc wound into spiral arms (its texture laid along log-spiral lines), turning
    # (scrolled round) and drawing in (scrolled toward the middle), soft at its rim and where it meets the orb
    nu, nv, R0, R1 = 96, 14, ORB * 0.9, 430.0
    # (in daylight, Dec 10: the swirl added light alone and the sky washed it out) a dark violet body under it, Skyrim's swirl smoke
    # blended over the scene (not added), turning with it, so it reads against bright sky as in his picture
    head(L, 'swirlbody', body, '1,1,1', 1.0, blend='alpha', extra=' uscroll=0.18 vscroll=0.55')
    for j in range(nv + 1):
        t = j / nv
        r = R0 * 0.5 + (R1 * 0.9 - R0 * 0.5) * t ** 1.3
        for i in range(nu + 1):
            th = 2 * math.pi * i / nu
            u = i / nu * 2.0 + 0.9 * math.log(max(r, 1.0) / R0)
            al = (1 - t) ** 1.4 * 0.85
            L.append(f'v {r * math.cos(th):.2f} {r * math.sin(th) * 0.82:.2f} 0 {u:.4f} {t * 1.6:.4f} 1 1 1 {al:.3f}')
    quads(L, nv, nu)
    head(L, 'swirl', SWIRL, VIOLET, 4.0, extra=' uscroll=0.18 vscroll=0.55')
    for j in range(nv + 1):
        t = j / nv
        r = R0 + (R1 - R0) * t ** 1.3
        for i in range(nu + 1):
            th = 2 * math.pi * i / nu
            u = i / nu * 2.0 + 0.9 * math.log(r / R0)                 # (wound: each arm turns as it nears the middle)
            al = math.sin(math.pi * min(1.0, t * 1.15)) ** 0.9 * (1 - t) ** 0.6
            L.append(f'v {r * math.cos(th):.2f} {r * math.sin(th) * 0.82:.2f} 0 {u:.4f} {t * 1.6:.4f} 1 1 1 {al:.3f}')
    quads(L, nv, nu)
    # a second, finer turn of it, darker and slower, so the swirl has depth rather than one flat sheet
    head(L, 'swirldeep', SWIRL, VIOLET, 2.6, extra=' uscroll=0.09 vscroll=0.3')
    for j in range(nv + 1):
        t = j / nv
        r = R0 + (R1 * 0.8 - R0) * t ** 1.2
        for i in range(nu + 1):
            th = 2 * math.pi * i / nu + 0.4
            u = i / nu * 3.0 + 1.4 * math.log(r / R0)
            al = math.sin(math.pi * min(1.0, t * 1.2)) * (1 - t) ** 0.8 * 0.8
            L.append(f'v {r * math.cos(th):.2f} {r * math.sin(th) * 0.82:.2f} 0 {u:.4f} {t * 2.4:.4f} 1 1 1 {al:.3f}')
    quads(L, nv, nu)
    # the sparks drawn in along spiral lanes
    rnd = random.Random(7)
    for n in range(16):
        th0 = rnd.uniform(0, 2 * math.pi); r0 = rnd.uniform(240.0, 600.0); curl = rnd.uniform(1.2, 2.2); wid = rnd.uniform(2.5, 4.0)
        head(L, f'motes{n}', SPARKS, PINK, rnd.uniform(3.0, 4.0), extra=f' uscroll={rnd.uniform(-2.6, -1.2):.2f}')
        segs = 30
        for i in range(segs + 1):
            s_ = i / segs
            r = r0 * (1 - s_) ** 1.5 + ORB * 0.8 * s_
            th = th0 + curl * s_ ** 1.6
            cx, cy = r * math.cos(th), r * math.sin(th) * 0.82
            tx, ty = -math.sin(th), math.cos(th) * 0.82
            nr = math.hypot(tx, ty) or 1.0
            w = wid * (0.5 + 0.5 * (1 - s_))
            al = min(1.0, s_ / 0.15) * min(1.0, (1 - s_) / 0.12)
            for jj, side in enumerate((-1, 1)):
                L.append(f'v {cx + side * w * tx / nr:.2f} {cy + side * w * ty / nr:.2f} 0 {s_ * r0 / 220:.3f} {0.45 + 0.1 * jj:.2f} 1 1 1 {al:.3f}')
        for i in range(segs):
            a0 = 2 * i
            L.extend([f't {a0} {a0 + 2} {a0 + 1}', f't {a0 + 1} {a0 + 2} {a0 + 3}'])
    # the orb: a real sphere of churning swirl smoke, thinned at its edges by Skyrim's soft falloff so it reads as a volume
    nu, nv = 48, 24
    for nm, col, sc, bl, rad, us, vs in (('orbbody', '1,1,1', 1.0, 'alpha', ORB * 0.97, 0.2, 0.12),
                                         ('orb', VIOLET, 3.4, 'add', ORB, 0.35, 0.22)):
        L.append(f'shape {nm} tex={body if bl == "alpha" else SWIRL} color={col},1 scale={sc} blend={bl} single=0 falloff=0 at=0,0,{MID} uscroll={us} vscroll={vs}')
        for j in range(nv + 1):
            ph = math.pi * j / nv
            for i in range(nu + 1):
                th = 2 * math.pi * i / nu
                x, y, z = rad * math.sin(ph) * math.cos(th), rad * math.sin(ph) * math.sin(th), rad * math.cos(ph)
                L.append(f'v {x:.2f} {y:.2f} {z:.2f} {i / nu * 2:.4f} {j / nv:.4f} 1 1 1 {0.95 if bl == "alpha" else 0.9}')
        quads(L, nv, nu)
    # its rim of light, facing you
    head(L, 'limb', limb, VIOLET, 2.2)
    R = ORB * 1.04
    L += [f'v {-R} {-R} 0 0 1', f'v {R} {-R} 0 1 1', f'v {R} {R} 0 1 0', f'v {-R} {R} 0 0 0', 't 0 1 2', 't 0 2 3']
    # the ring of crackling light inside it: Skyrim's ward-edge lightning run round, scrolling, a little ragged in radius
    head(L, 'ring', BOLT, PINK, 4.5, extra=' uscroll=0.9')
    nu = 64
    for j, (dr, a) in enumerate(((-7.0, 0.0), (0.0, 1.0), (7.0, 0.0))):
        for i in range(nu + 1):
            th = 2 * math.pi * i / nu
            r = ORB * 0.42 * (1 + 0.06 * math.sin(th * 5) + 0.04 * math.sin(th * 11 + 1)) + dr
            L.append(f'v {r * math.cos(th):.2f} {r * math.sin(th):.2f} 0 {i / nu * 4:.4f} {0.15 + 0.35 * j:.3f} 1 1 1 {a:.2f}')
    quads(L, 2, nu)
    WORK.mkdir(parents=True, exist_ok=True)
    jf = WORK / 'reaper_rift.job'; jf.write_text('\n'.join(L) + '\n')
    r = subprocess.run(['/home/claude/tools/fxwrite', str(jf)], capture_output=True, text=True)
    print(r.stdout.strip()[-200:], r.stderr.strip()[-300:])
    if r.returncode: raise SystemExit('fxwrite failed')


if __name__ == '__main__':
    build()
