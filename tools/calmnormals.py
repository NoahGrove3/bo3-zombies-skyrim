"""(Dec 16, his: "the Bonelords greatblade ... the textures look strange in game" and "Alduins banes model also needs some work it looks
strange" - in game both read as marbled chrome) their normal maps had been raised from a depth read off his picture at full strength,
rippling every texel, and their shine was high: the ripple softened and laid at about a third of its slope, the shine halved - the
carvings and runes still raised, the steel no longer a liquid mirror.
    python3 tools/calmnormals.py <tex_n.dds> [strength] [shine]"""
import sys
import numpy as np, cv2
from PIL import Image

p = sys.argv[1]; k = float(sys.argv[2]) if len(sys.argv) > 2 else 0.35; sh = float(sys.argv[3]) if len(sys.argv) > 3 else 0.45
im = np.asarray(Image.open(p).convert('RGBA'), np.float32) / 255
n = im[..., :3] * 2 - 1
n[..., :2] = cv2.GaussianBlur(n[..., :2], (0, 0), 1.3) * k
n[..., 2] = np.abs(n[..., 2])
n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-6
out = np.dstack([n * 0.5 + 0.5, im[..., 3] * sh])
Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8), 'RGBA').save(p, pixel_format='DXT5')
print(p, 'calmed', k, sh)
