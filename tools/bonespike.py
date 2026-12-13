"""(Noah, Dec 13 - the Bonelord's Greatblade, his pick "Every swing": its swings throw bone spikes up from the ground ahead, small on
the lights, a bigger line on the heavies) one spike of bone, our own model: a long horn of bone, a little bent, its round uneven and
ridged, coming to one point - in the greatblade's own bone (its 4K picture map and normal map, a strip of the blade's pale cracked
edge wrapped round it), so the spikes are the blade's bone. The game raises each out of the ground, holds it and sinks it again
(src/Gun.cpp GrowSink).

    python3 tools/bonespike.py      -> assets/fx/Meshes/CurseOfAlduin/fx/bonespike.nif"""
import pathlib, sys
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import priestweapons as pw
from throwdagger import Mesh

# the greatblade's map is 2048 x 4096; the blade's pale right edge (cracked bone, no lattice) - u, v as fractions
U0, U1 = 1150 / 2048, 1300 / 2048
V0, V1 = 700 / 4096, 1600 / 4096
H, R, BEND, BURY = 62.0, 7.5, 9.0, 10.0
SEG, RINGS = 28, 26


def spike(seed=3):
    rng = np.random.default_rng(seed)
    ridge_ph = rng.uniform(0, 6.283, 3)
    V, N, UV = [], [], []
    for j in range(RINGS + 1):
        t = j / RINGS
        z = -BURY + (H + BURY) * t
        k = max(0.0, z) / H
        r = R * (1.0 - k) ** 0.85 + 0.15
        cx = BEND * k * k
        for i in range(SEG + 1):
            a = 2 * np.pi * i / SEG
            # uneven round: three shallow ridges running up it, a little twist
            w = 1.0 + 0.09 * sum(np.cos(3 * a + p + 2.0 * k) for p in ridge_ph[:1]) + 0.05 * np.cos(5 * a + ridge_ph[1] + 3 * k)
            x, y = cx + r * w * np.cos(a), r * w * np.sin(a)
            V.append((x, y, z))
            n = np.array([np.cos(a), np.sin(a), R / H * 0.9]); N.append(n / np.linalg.norm(n))
            UV.append((U0 + (U1 - U0) * i / SEG, V1 - (V1 - V0) * t))
    tip = len(V)
    V.append((BEND, 0.0, H + 1.5)); N.append((0, 0, 1.0)); UV.append(((U0 + U1) / 2, V0))
    F = []
    for j in range(RINGS):
        for i in range(SEG):
            a = j * (SEG + 1) + i; b = a + 1; c = a + SEG + 1; d = c + 1
            F += [(a, b, d), (a, d, c)]
    top = RINGS * (SEG + 1)
    F += [(top + i, top + i + 1, tip) for i in range(SEG)]
    return np.array(V), np.array(N), np.array(UV), np.array(F)


if __name__ == '__main__':
    pw.MESHDIR = ROOT / 'assets' / 'fx' / 'Meshes' / 'CurseOfAlduin' / 'fx'
    M = Mesh()
    V, N, UV, F = spike()
    # (finish turns a weapon's Z up into +Y; a thing stood on the ground keeps Z up - turned back first)
    back = lambda A: np.stack([A[:, 0], -A[:, 2], A[:, 1]], 1)
    M.add('bonespike', 'm0', back(V), back(N), UV, F)
    mats = {'m0': 'diffuse=CurseOfAlduin\\classweap\\soulcaller_d.dds normal=CurseOfAlduin\\classweap\\soulcaller_n.dds spec=0.7 gloss=45 alpha=0 doublesided=0'}
    pw.ROUGH.pop('m0', None)
    pw.finish(M, 'bonespike', mats, None, 'WeaponBack')
