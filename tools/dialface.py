"""(Dec 19) The symbol dial's turning face: the face of his dial picture (references/mainegg/symbol_dial.png, front view: centre 255, 241
and radius 182 of its 498 x 614 box) cut round, with his nine city symbols (tools/citysymbols.py's stroke masks) carved one into each of
its nine segments, upright toward the rim - segment k's middle at 20 + 40k degrees clockwise from the top. A thin disc set just proud
of the dial's own face (y 11.3..12.3 on mainegg/symbol_dial.nif, centred at x -1.07, z 66.8 of it): the game turns it about its own
middle (his pick "Strike to turn") so the chosen symbol sits under the plinth's notch.
  python3 tools/dialface.py   -> mainegg/dial_face.nif (centred on its own middle; placed at the dial's face point)"""
import math, pathlib, sys
import numpy as np, cv2
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import mainegg as M

SYM = ROOT / 'build' / 'mainegg' / 'sym'
K = 110.0 / 614.0
CX, CY, RPX = 13 + 255, 58 + 241, 182           # his sheet's pixels
R = RPX * K * 0.92                                # the face's radius in game units (~30: inside the ring's inner bevel)
UVR = 0.46                                        # (its texture read to 0.92 of the picture's face)
Y0, Y1 = 11.3, 12.4                               # back and front of the disc (in front of the dial's face at ~11.8)
FACE_AT = (-(255 - 249) * K, 0.0, (614 - 241) * K)  # where its middle sits on the dial (x, y, z)
N, S = 128, 2048


def face_texture():
    up = cv2.imread(str(ROOT / 'build' / 'mainegg' / 'symbol_dial_up4.png'))
    x0, y0, rr = (CX - RPX) * 4, (CY - RPX) * 4, RPX * 4
    c = cv2.resize(up[y0:y0 + 2 * rr, x0:x0 + 2 * rr], (S, S), interpolation=cv2.INTER_AREA).astype(np.float32)
    yy, xx = np.mgrid[:S, :S].astype(np.float32)
    # the plinth's notch reaches over the face at the top, and the ring shows round its edge: neither may turn with the face - the
    # notch is painted out and the edge band filled from the face's own stone just inside it
    rho0 = np.hypot(xx - S / 2, yy - S / 2) / (S / 2)
    notch = ((np.abs(xx - S / 2) < S * 0.07) & (yy < S * 0.2)) | (rho0 > 0.92)
    c = cv2.inpaint(np.clip(c, 0, 255).astype(np.uint8), notch.astype(np.uint8), 9, cv2.INPAINT_TELEA).astype(np.float32)
    for k in range(9):
        m = np.load(SYM / f'mask_{k}.npy').astype(np.float32)
        ys, xs = np.nonzero(m > 0)
        m = m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        h = int(S * 0.20)                         # the rune's height: a fifth of the face across
        w = max(4, int(m.shape[1] * h / m.shape[0]))
        m = cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA)
        # its place: the segment's middle at 0.60 of the radius, turned so its top points out
        ang = math.radians(20 + 40 * k)
        px, py = S / 2 + math.sin(ang) * S / 2 * 0.60, S / 2 - math.cos(ang) * S / 2 * 0.60
        pad = np.zeros((S, S), np.float32)
        Mx = cv2.getRotationMatrix2D((w / 2, h / 2), -math.degrees(ang), 1.0)
        Mx[0, 2] += px - w / 2; Mx[1, 2] += py - h / 2
        pad = cv2.warpAffine(m, Mx, (S, S), flags=cv2.INTER_LINEAR)
        # carve it: dark in the groove, its far wall catching the light from the top left
        soft = cv2.GaussianBlur(pad, (0, 0), 3.0)
        gy, gx = np.gradient(cv2.GaussianBlur(pad, (0, 0), 5.0))
        lit = np.clip((gx * -0.7 + gy * -0.7) * 18, -1, 1)
        c *= (1 - 0.55 * soft)[..., None]
        c += (np.clip(lit, 0, 1) * 70)[..., None] - (np.clip(-lit, 0, 1) * 35)[..., None]
    rho = np.hypot(xx - S / 2, yy - S / 2) / (S / 2)
    c = np.clip(c, 0, 255).astype(np.uint8)
    return c[..., ::-1].copy(), rho


def mesh(path, name):
    V, UV, F = [], [], []
    def v(p, uv):
        V.append(p); UV.append(uv); return len(V) - 1
    c = v((0, Y1, 0), (0.5, 0.5))
    ring = [v((R * math.sin(2 * math.pi * i / N), Y1, R * math.cos(2 * math.pi * i / N)),
              (0.5 + UVR * math.sin(2 * math.pi * i / N), 0.5 - UVR * math.cos(2 * math.pi * i / N))) for i in range(N)]
    for i in range(N): F.append((c, ring[i], ring[(i + 1) % N]))
    top, bot = [], []
    for i in range(N + 1):
        a = 2 * math.pi * i / N
        x, z = R * math.sin(a), R * math.cos(a)
        top.append(v((x, Y1, z), (0.5 + (UVR - 0.005) * math.sin(a), 0.5 - (UVR - 0.005) * math.cos(a))))
        bot.append(v((x, Y0, z), (0.5 + (UVR - 0.02) * math.sin(a), 0.5 - (UVR - 0.02) * math.cos(a))))
    for i in range(N):
        F.append((top[i], bot[i], bot[i + 1])); F.append((top[i], bot[i + 1], top[i + 1]))
    with open(path, 'w') as f:
        for p in V: f.write('v %.4f %.4f %.4f\n' % (-p[0], p[1], p[2]))   # (seen from +Y, +X is on the left: mirrored so the picture reads true)
        for t in UV: f.write('vt %.5f %.5f\n' % (t[0], 1 - t[1]))
        f.write(f'usemtl {name}\n')
        for a, b, cc in F: f.write(f'f {a+1}/{a+1} {cc+1}/{cc+1} {b+1}/{b+1}\n')


if __name__ == '__main__':
    name = 'dial_face'
    rgb, rho = face_texture()
    Image.fromarray(rgb).save(M.OUT / f'{name}_bake.png')
    (M.OUT / f'{name}_bake_1.png').unlink(missing_ok=True)
    M.maps(name, 0.12)
    mesh(M.OUT / f'{name}.obj', name)
    M.nif(name, 2048, 0.12, 12, 1.0)
    print('face radius', round(R, 2), 'at', [round(x, 2) for x in FACE_AT])
