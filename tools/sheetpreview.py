"""(Dec 18) a short clip of the simulated sprite sheets (tools/blendfx.py) played as the game plays them - a few particles each on its own
frame, through a colour ramp - for Noah to judge the new fire, smoke and mist before they go in game."""
import pathlib, subprocess
import numpy as np, cv2
from PIL import Image
ROOT = pathlib.Path(__file__).resolve().parent.parent
B = ROOT / 'build' / 'blendfx'; FR = B / 'prev'; FR.mkdir(parents=True, exist_ok=True)


def cells(kind, grid, cw):
    a = np.asarray(Image.open(B / f'{kind}_sheet.png')).astype(np.float32) / 255
    c, r = grid
    return [a[i // c * cw:(i // c + 1) * cw, (i % c) * cw:(i % c + 1) * cw] for i in range(c * r)]


def ramp(lum, cols):
    c0, c1, c2 = [np.array(x, np.float32) for x in cols]; t = lum[..., None]
    return np.where(t < 0.6, c0 + (c1 - c0) * (t / 0.6), c1 + (c2 - c1) * ((t - 0.6) / 0.4))


fire, smoke, mist = cells('fire', (8, 4), 256), cells('smoke', (4, 4), 256), cells('mist', (16, 8), 128)
panels = [('Fire - ember', fire, [(0.5, 0.08, 0.02), (1.0, 0.45, 0.1), (1.0, 0.95, 0.8)], True),
          ('Fire - violet shadow', fire, [(0.25, 0.05, 0.4), (0.62, 0.3, 1.0), (0.95, 0.85, 1.0)], True),
          ('Smoke - hex violet', smoke, [(0.12, 0.05, 0.2), (0.45, 0.25, 0.6), (0.8, 0.7, 0.95)], False),
          ('Mist - frost', mist, [(0.3, 0.45, 0.6), (0.7, 0.85, 1.0), (1, 1, 1)], False)]
W, H = 480, 540
for f in range(144):
    frame = np.zeros((H, W * 4, 3), np.float32) + 0.04
    for pi, (name, cl, cols, add) in enumerate(panels):
        for ox, oy, sc, ph in [(0.5, 0.62, 1.0, 0), (0.35, 0.7, 0.7, 11), (0.65, 0.72, 0.75, 23)]:
            c = cl[(f // 2 + ph) % len(cl)]; s = int(300 * sc); c = cv2.resize(c, (s, s))
            rgb = ramp(c[..., 0], cols); al = c[..., 3:4]
            x0, y0 = int(pi * W + ox * W - s / 2), int(oy * H - s / 2)
            reg = frame[y0:y0 + s, x0:x0 + s]
            frame[y0:y0 + s, x0:x0 + s] = reg + rgb * al if add else reg * (1 - al) + rgb * al
    img = (np.clip(frame, 0, 1) * 255).astype(np.uint8)
    for pi, p in enumerate(panels): cv2.putText(img, p[0], (pi * W + 14, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (225, 210, 170), 1, cv2.LINE_AA)
    cv2.imwrite(str(FR / f'{f:03d}.jpg'), img[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 92])
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', '24', '-i', str(FR / '%03d.jpg'), '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20',
                '-pix_fmt', 'yuv420p', str(B / 'sheets_preview.mp4')], check=True)
for p in FR.glob('*.jpg'): p.unlink()
print(B / 'sheets_preview.mp4')
