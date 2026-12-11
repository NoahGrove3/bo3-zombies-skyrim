#!/usr/bin/env python3
"""(Noah, Dec 11, 12:01: "Can you make this the new cursed essence visual on the bottom right of the screen" - his own ElevenLabs video
of a dark-blue curse vortex in a ring of runes) the Cursed Essence emblem from his video: the ring cropped round, each frame lifted out
of its black (alpha from its own light, inside the outer ring), brightened to read small, and its end crossfaded into its start so it
loops without a jump. 11x10 cells of 192 px (2112x1920), 109 frames at 24 a second (src/Hud.cpp).

    ffmpeg -i <video> -vf "crop=680:680:300:20,scale=384:384:flags=lanczos" <dir>/%03d.png
    python3 tools/essence_video.py <dir> assets/ui/essence.png
"""
import sys, pathlib
import numpy as np
from PIL import Image

COLS, ROWS, N, XF = 11, 10, 192, 12
src = sorted(pathlib.Path(sys.argv[1]).glob('*.png'))
F = [np.asarray(Image.open(p).convert('RGB')).astype(np.float32) / 255.0 for p in src]
L = len(F) - XF                                         # (109 of his 121)
out = []
for j in range(L):
    if j < XF:
        w = (j + 0.5) / XF; out.append(F[L + j] * (1 - w) + F[j] * w)
    else: out.append(F[j])
S = out[0].shape[0]
yy, xx = np.mgrid[0:S, 0:S]; r = np.hypot(xx - (S - 1) / 2, yy - (S - 1) / 2) / (S / 2)
disc = np.clip((1.0 - r) / 0.03, 0, 1)                  # (everything outside the outer ring dropped)
atlas = np.zeros((ROWS * N, COLS * N, 4), np.uint8)
for i, f in enumerate(out):
    f = np.clip(f * 1.9, 0, 1) ** 0.8                     # (lifted: his video is dark, the coin is small)
    lum = f.max(-1)
    a = np.clip((lum - 0.035) / 0.30, 0, 1) ** 0.85 * disc
    rgba = np.dstack([f, a])
    img = Image.fromarray((rgba * 255).astype(np.uint8), 'RGBA').resize((N, N), Image.LANCZOS)
    atlas[(i // COLS) * N:(i // COLS + 1) * N, (i % COLS) * N:(i % COLS + 1) * N] = np.asarray(img)
Image.fromarray(atlas, 'RGBA').save(sys.argv[2], optimize=True)
print('frames', L, 'atlas', atlas.shape)
