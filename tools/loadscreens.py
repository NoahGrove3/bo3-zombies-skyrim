"""(Dec 19) his 10 loading-screen pictures (references/loading/load_NN.png, ElevenLabs, 1280x720) made ours: each upscaled 4x
(Real-ESRGAN) and brought down to 2560x1440 with a touch of crispness, written as assets/ui/load_NN.jpg."""
import os, sys, glob
import numpy as np, cv2
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from refbuild import up4s
B = os.path.join(ROOT, 'build/loading'); os.makedirs(B, exist_ok=True)
for p in sorted(glob.glob(os.path.join(ROOT, 'references/loading/load_*.png'))):
    n = os.path.basename(p)[:-4]
    up = os.path.join(B, n + '_up4.png')
    if not os.path.exists(up): cv2.imwrite(up, up4s(cv2.imread(p), 180))
    big = cv2.resize(cv2.imread(up), (2560, 1440), interpolation=cv2.INTER_AREA).astype(np.float32)
    big = np.clip(big + 0.35 * (big - cv2.GaussianBlur(big, (0, 0), 1.4)), 0, 255).astype(np.uint8)
    cv2.imwrite(os.path.join(ROOT, 'assets/ui', n + '.jpg'), big, [cv2.IMWRITE_JPEG_QUALITY, 92])
    print(n, flush=True)
