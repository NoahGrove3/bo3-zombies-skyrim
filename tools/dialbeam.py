"""(Dec 19) The symbol dials' beam (his pick "Freed-altar blue"): a thin shaft of light 6000 units long along +Z (the game tilts it toward
the Throat of the World), three crossed cards, a soft white core in the freed altar's blue, fine streaks flowing up it, fading in from
nothing at its foot and out at its far end - no hard cuts.  python3 tools/dialbeam.py -> mainegg/dial_beam.nif"""
import pathlib, subprocess, sys
import numpy as np
from PIL import Image
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import assets
TEX = ROOT / 'assets' / 'fx' / 'Textures' / 'CurseOfAlduin' / 'mainegg'
OUT = ROOT / 'build' / 'mainegg'
L, W = 6000.0, 22.0


def texture():
    w, h = 64, 512
    x = (np.arange(w) + 0.5) / w * 2 - 1
    core = np.exp(-(x / 0.18) ** 2) + 0.35 * np.exp(-(x / 0.55) ** 2)
    rng = np.random.default_rng(7)
    streak = np.ones((h, w))
    for _ in range(40):   # fine streaks flowing along it (it tiles along: the shader slides it)
        cx, y0, ln = rng.uniform(-0.5, 0.5), rng.integers(0, h), rng.integers(30, 160)
        ys = (np.arange(h) - y0) % h
        a = np.exp(-((x - cx) / 0.05) ** 2)[None, :] * (np.sin(np.clip(ys / ln, 0, 1) * np.pi) * (ys < ln))[:, None]
        streak += 0.6 * a
    v = np.clip(core[None, :] * streak, 0, 1.6) / 1.6
    rgb = np.stack([v * 0.75 + v ** 3 * 0.25, v * 0.85 + v ** 3 * 0.15, v], -1)   # (white at the core, the freed blue round it)
    TEX.mkdir(parents=True, exist_ok=True)
    assets.write_dds_mips(Image.fromarray((rgb * 255).astype(np.uint8)), TEX / 'dial_beam.dds', 'DXT1')


def nif():
    OUT.mkdir(parents=True, exist_ok=True)
    lines = [f'out {ROOT / "assets/fx/Meshes/CurseOfAlduin/mainegg/dial_beam.nif"}']
    import math
    for k in range(3):
        a = k * math.pi / 3
        dx, dy = math.cos(a) * W, math.sin(a) * W
        lines.append(f'shape beam{k} tex=CurseOfAlduin\\mainegg\\dial_beam.dds color=0.35,0.62,1.0,1 scale=2.2 vscroll=-1.6 single=0 pulse=4,0.75,1.0')
        n = 24
        for i in range(n + 1):
            z = L * i / n
            f = min(1.0, z / 300.0) * (1 - (i / n) ** 2)   # (in from nothing at its foot, out at its end)
            for s in (-1, 1):
                lines.append(f'v {s * dx:.2f} {s * dy:.2f} {z:.1f} {0.5 + 0.5 * s:.3f} {z / 900.0:.4f} 1 1 1 {f:.3f}')
        for i in range(n):
            b = 2 * i
            lines.append(f't {b} {b + 1} {b + 3}'); lines.append(f't {b} {b + 3} {b + 2}')
    job = OUT / 'dial_beam.job'; job.write_text('\n'.join(lines) + '\n')
    r = subprocess.run(['/home/claude/tools/fxwrite', str(job)], capture_output=True, text=True)
    print((r.stdout + r.stderr).strip()[-300:])


if __name__ == '__main__':
    texture(); nif()
