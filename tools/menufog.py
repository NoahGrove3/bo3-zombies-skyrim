"""(Noah, Dec 19: "The fog layers need to blend to the landscape and the dark area on the left side better so it doesn't just look like
3 lines of fog") the new menu's fog: one seamless (wraps both ways) sheet of soft, flat-lying wisps, white with the shape in its alpha.
The menu lays it over the ground as a sheet following the picture, its thickness a field that rises out of the valleys - no bands."""
import os, numpy as np, cv2
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = 1024, 512
rng = np.random.default_rng(1219)
fy = np.fft.fftfreq(H)[:, None] * H; fx = np.fft.fftfreq(W)[None, :] * W
def layer(stretch, slope, seed):
    r = np.random.default_rng(seed)
    k = np.sqrt((fx * stretch) ** 2 + fy ** 2); k[0, 0] = 1
    spec = (r.normal(size=(H, W)) + 1j * r.normal(size=(H, W))) / k ** slope
    spec[0, 0] = 0
    n = np.real(np.fft.ifft2(spec)); n = (n - n.mean()) / n.std()
    return n
n = 0.65 * layer(1.8, 1.55, 1) + 0.35 * layer(2.5, 1.25, 2)   # flat-lying banks, finer wisps over them
n = (n - n.min()) / (n.max() - n.min())
a = np.clip((n - 0.30) / 0.55, 0, 1); a = a * a * (3 - 2 * a)   # soft gaps between the banks, never a hard rim
a = 0.18 + 0.82 * a                                            # never fully clear: a thin veil between
img = np.dstack([np.full((H, W), 235), np.full((H, W), 240), np.full((H, W), 245), (a * 255)]).astype(np.uint8)
cv2.imwrite(os.path.join(ROOT, 'assets/ui/menu2_fog.png'), img)
print('menu2_fog.png', img.shape, 'alpha mean', round(float(a.mean()), 3))
