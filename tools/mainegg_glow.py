"""(Dec 19) The glow sheets baked onto the main egg pieces with tools/viewbake.py (sheet space, the 4x upscale's size):
  helgen_bell  - his pick "Runes glow green": the cut runes of the waist band (the dark strokes between its two rims, rows 416-449 of
                 the sheet, in the front, back and side views) in the curse's green
  cursed_skull - his pick "Faint violet eyes": the eye sockets' deep dark in the front view, a dim violet"""
import pathlib, sys
import numpy as np, cv2
ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / 'build' / 'mainegg'


def strokes(lum, sig=6.0, delta=0.06):
    return np.clip((cv2.GaussianBlur(lum, (0, 0), sig) - lum - delta) / 0.08, 0, 1)


def bell():
    up = cv2.imread(str(OUT / 'helgen_bell_up4.png')).astype(np.float32) / 255
    lum = up @ np.array([0.11, 0.59, 0.3], np.float32)
    g = np.zeros(lum.shape, np.float32)
    r0, r1 = 416 * 4, 450 * 4
    s = strokes(lum[r0:r1, :950 * 4])
    s = cv2.morphologyEx(s, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    # (a strip of the runes only: fade the band's top and bottom rims out)
    fade = np.clip(np.minimum(np.arange(r1 - r0) - 14, (r1 - r0 - 1) - np.arange(r1 - r0) - 14) / 10, 0, 1)[:, None]
    g[r0:r1, :950 * 4] = cv2.GaussianBlur(s * fade, (0, 0), 1.2)
    col = np.array([0.30, 1.0, 0.25], np.float32)   # BGR: the curse's green (the cursed altar's runes)
    cv2.imwrite(str(OUT / 'helgen_bell_glowsheet.png'), (np.clip(g[..., None] * col, 0, 1) * 255).astype(np.uint8))


def skull():
    up = cv2.imread(str(OUT / 'cursed_skull_up4.png')).astype(np.float32) / 255
    lum = up @ np.array([0.11, 0.59, 0.3], np.float32)
    g = np.zeros(lum.shape, np.float32)
    # the front view only (x 9..294 of the sheet); the sockets: its darkest pools above the nose
    x0, x1, y0, y1 = 55 * 4, 250 * 4, 290 * 4, 386 * 4
    d = np.clip((0.16 - cv2.GaussianBlur(lum[y0:y1, x0:x1], (0, 0), 6)) / 0.1, 0, 1)
    g[y0:y1, x0:x1] = cv2.GaussianBlur(d, (0, 0), 10) * 0.55
    col = np.array([1.0, 0.25, 0.62], np.float32)   # BGR: violet
    cv2.imwrite(str(OUT / 'cursed_skull_glowsheet.png'), (np.clip(g[..., None] * col, 0, 1) * 255).astype(np.uint8))


if __name__ == '__main__':
    bell(); skull()
