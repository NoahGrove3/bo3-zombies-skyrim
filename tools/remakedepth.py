"""the slow part ahead of time: python3 tools/remakedepth.py <key> ...  (build/remake/<key>/depth.npy, ~50 s a tile)"""
import sys, cv2, sculpt as C
for k in sys.argv[1:]:
    w = C.ROOT / 'build/remake' / k; w.mkdir(parents=True, exist_ok=True); U = cv2.imread(str(C.REF / f'{k}_front.png'))[:, :, ::-1]; print(k, flush=True); C.deep(U, C.outline(U, 50, 31), w)
