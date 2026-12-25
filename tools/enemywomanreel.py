"""the village woman, shot by shot: python3 tools/enemywomanreel.py <shot> [still t1,..]"""
import sys, numpy as np, enemyreel3 as R3
from enemyspecialreel import turn, close
SHOTS = dict(turn=turn('w_turn', 'woman', 'stagger', 'The village woman', 'the first new one of the Risen', 5., dist=325), face=close('w_face', 'woman', 'stagger', 'The village woman', '', 3.6, 'NPC Head', np.array([0, 2, -3.]), 118, (-34, 30)),
    walk=R3.side('w_walk', 'woman', 'lurch', 'The village woman', '', 3.4), thrash=R3.strike('w_thrash', 'woman', 'thrash', 'She thrashes', '', .4, 2.4, slow=.5))
if __name__ == '__main__':
    st = [float(x) for x in sys.argv[3].split(',')] if len(sys.argv) > 3 else None
    for s in sys.argv[1].split(','): SHOTS[s](st)
