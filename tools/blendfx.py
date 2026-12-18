"""(Noah, Dec 18: "Make the new effects in blender" - his pick "Both": simulated textures and effect meshes) Real fire, smoke and mist
simulated (Blender's Mantaflow fails in the bpy build that runs here - "LevelsetGrid has no setConst", 5.3.1 and 5.2.6 alike - so our
own solver, tools/c/fluid2d.c) and shaded, frame by frame, into the sprite sheets the game's particles play - in the same grids as
Skyrim's own sheets they replace in our particle kits (tools/weaponvfx.py KIT), greyscale with alpha so each weapon's own colour and
Skyrim's colour ramps tint them:
    fire  8x4 cells (FXfireAnim04loop's grid)  - flame tongues
    smoke 4x4 cells (FXSmokeSoftSub01's grid) - soft rolling smoke
    mist  16x8 cells (FXSmokeNecroAnim's grid) - thin curling wisps
    python3 tools/blendfx.py [fire|smoke|mist ...]   -> build/blendfx/<kind>_sheet.png and assets textures CurseOfAlduin/fx/bl_<kind>.dds"""
import math, os, pathlib, sys
import numpy as np, cv2
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / 'build' / 'blendfx'
SPEC = {   # grid (cols, rows), cell px, solver mode, seeds (a few runs mixed so no two frames repeat)
    'fire': dict(grid=(8, 4), cell=256, mode=0, seeds=(1, 2), crop=(0.2, 1.0, 0.22, 0.78)),
    'smoke': dict(grid=(4, 4), cell=256, mode=1, seeds=(3, 4), crop=(0.15, 0.78, 0.15, 0.85)),
    'mist': dict(grid=(16, 8), cell=128, mode=2, seeds=(5, 6, 7, 8), crop=(0.12, 0.76, 0.12, 0.88)),
}
FLUID = pathlib.Path('/home/claude/tools/fluid2d')
N = 256


def frames_of(kind):
    """the fluid solved (tools/c/fluid2d.c) - density and temperature fields, frame by frame"""
    import subprocess, glob
    S = SPEC[kind]; work = OUT / kind; work.mkdir(parents=True, exist_ok=True)
    for f in work.glob('*.raw'): f.unlink()
    n = S['grid'][0] * S['grid'][1]; per = -(-n // len(S['seeds'])); every = 3 if kind == 'mist' else 4
    out = []
    for sd in S['seeds']:
        warm = 450
        total = warm + per * every + 1
        subprocess.run([str(FLUID), str(N), str(total), str(every), str(sd), str(S['mode']), str(work / f's{sd}'), str(warm)], check=True, capture_output=True)
        out += sorted(glob.glob(str(work / f's{sd}_*.raw')))[:per]
    return out[:n]


def shade(kind, raw):
    a = np.fromfile(raw, np.float32); d = a[:N * N].reshape(N, N)[::-1]; T = a[N * N:].reshape(N, N)[::-1]
    if kind == 'fire':
        t = T / max(1e-4, float(np.percentile(T, 99.9)))
        core = np.clip((t - 0.55) / 0.45, 0, 1); body = np.clip((t - 0.08) / 0.6, 0, 1)
        lum = np.clip(0.55 * body ** 1.5 + 0.6 * core, 0, 1); al = np.clip(lum * 1.5, 0, 1)
    else:
        dn = d / max(1e-4, float(np.percentile(d, 99.5)))
        k = 2.6 if kind == 'smoke' else 1.6
        # light from above: each cell lit by what lies over it (a cheap self-shadow so the smoke reads as volume)
        acc = np.cumsum(dn, axis=0) / N * 12.0
        L = np.exp(-acc * (1.0 if kind == 'smoke' else 0.6))
        lum = np.clip(0.35 + 0.65 * L, 0, 1)
        dn = np.clip((dn - 0.18) / 0.82, 0, 1)   # (the domain's thin left-over haze taken away: only the plume itself, never a square of fog)
        al = np.clip(1 - np.exp(-k * dn * 1.6), 0, 1) * (0.9 if kind == 'smoke' else 0.7)
    y0, y1, x0, x1 = SPEC[kind]['crop']
    sl = (slice(int(N * y0), int(N * y1)), slice(int(N * x0), int(N * x1)))
    return lum[sl], al[sl]


def sheet(kind):
    S = SPEC[kind]; cw = S['cell']; cols, rows = S['grid']
    big = np.zeros((rows * cw, cols * cw, 4), np.float32)
    for i, raw in enumerate(frames_of(kind)):
        lum, al = shade(kind, raw)
        # each frame fitted to its cell, its edges eased to nothing (no hard cut where a cell ends)
        lum = cv2.resize(lum, (cw, cw), interpolation=cv2.INTER_AREA); al = cv2.resize(al, (cw, cw), interpolation=cv2.INTER_AREA)
        e = np.minimum.outer(np.minimum(np.arange(cw), np.arange(cw)[::-1]), np.minimum(np.arange(cw), np.arange(cw)[::-1])) / (cw * 0.08)
        al = al * np.clip(e, 0, 1)
        if kind != 'fire':   # (the column's foot faded out over the cell's lower quarter - never a straight cut where the crop ends)
            al = al * np.clip((cw - 1 - np.arange(cw)) / (cw * 0.28), 0, 1)[:, None] * np.clip(np.arange(cw) / (cw * 0.3), 0, 1)[:, None] ** 1.5
        r, c = divmod(i, cols)
        big[r * cw:(r + 1) * cw, c * cw:(c + 1) * cw] = np.dstack([lum, lum, lum, al])
    big = (np.clip(big, 0, 1) * 255).astype(np.uint8)
    p = OUT / f'{kind}_sheet.png'; Image.fromarray(big, 'RGBA').save(p)
    sys.path.insert(0, str(ROOT / 'tools'))
    import gauntlet as g_
    g_.TEXDIR = ROOT / 'assets' / 'fx' / 'Textures' / 'CurseOfAlduin' / 'fx'; g_.TEXREL = 'CurseOfAlduin\\fx\\'
    rel = g_.save(big.astype(np.float32), f'bl_{kind}.dds', True)
    print(kind, 'sheet', p, '->', rel)
    return p


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    for k in (sys.argv[1:] or list(SPEC)):
        sheet(k)
