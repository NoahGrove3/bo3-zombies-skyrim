"""recorded human movement, read into one shape: 100STYLE (Mason et al. 2022, CC BY 4.0, from the SOMA conversion) and the CMU library (free for any use).
Clip: fps, P (T,J,3) joints in Skyrim's axes (x right, y ahead, z up; metres-free units, hips scaled later), R (T,J,3,3) world rotations from the T pose, N joint names (one set)"""
import numpy as np, re
from scipy.spatial.transform import Rotation as Ro
C = np.array([[-1., 0, 0], [0, 0, 1], [0, 1, 0]])
CMU = dict(Hips='hips', LowerBack='s0', Spine='s1', Spine1='s2', Neck='nk', Neck1='nk2', Head='head', **{f'{a}{k}': f'{a[0]}{v}' for a in ('Left', 'Right') for k, v in dict(Shoulder='cl', Arm='ua', ForeArm='fa', Hand='hd', UpLeg='th', Leg='cf', Foot='ft', ToeBase='toe').items()})
SOMA = dict(Hips='hips', Spine1='s0', Spine2='s1', Chest='s2', Neck1='nk', Neck2='nk2', Head='head', **{f'{a}{k}': f'{a[0]}{v}' for a in ('Left', 'Right') for k, v in dict(Shoulder='cl', Arm='ua', ForeArm='fa', Hand='hd', Leg='th', Shin='cf', Foot='ft', ToeBase='toe').items()})
KEYS = ['hips', 's0', 's1', 's2', 'nk', 'nk2', 'head'] + [a + k for a in 'LR' for k in ('cl', 'ua', 'fa', 'hd', 'th', 'cf', 'ft', 'toe')]
LINK = [('hips', 's0'), ('s0', 's1'), ('s1', 's2'), ('s2', 'nk'), ('nk', 'head')] + [(a + x, a + y) for a in 'LR' for x, y in (('cl', 'ua'), ('ua', 'fa'), ('fa', 'hd'), ('th', 'cf'), ('cf', 'ft'), ('ft', 'toe'))]
class Clip:
    def __init__(s, fps, P, R, rest): s.fps, s.P, s.R, s.rest = fps, P, R, rest; s.ix = {k: i for i, k in enumerate(KEYS)}; s.T = len(P)
    def cut(s, a, b): return Clip(s.fps, s.P[a:b].copy(), s.R[a:b].copy(), s.rest)
def fk(par, off, L, root):
    T, J = L.shape[:2]; G = np.empty_like(L); P = np.empty((T, J, 3))
    for j in range(J):
        p = par[j]
        if p < 0: G[:, j] = L[:, j]; P[:, j] = root
        else: G[:, j] = G[:, p] @ L[:, j]; P[:, j] = P[:, p] + np.einsum('tij,j->ti', G[:, p], off[j])
    return G, P
def finish(fps, names, par, off, L, root, M):
    G, P = fk(par, off, L, root); r = np.zeros((len(par), 3))
    for j, p in enumerate(par): r[j] = off[j] + (r[p] if p >= 0 else 0)
    pick = [names.index(next(n for n in names if M.get(n) == k)) for k in KEYS]; return Clip(fps, P[:, pick] @ C.T, C @ G[:, pick] @ C.T, r[pick] @ C.T)
def bvh(path):
    t = open(path).read().split('MOTION'); names, par, off, ch, st = [], [], [], [], []; cur = -1; end = False
    for l in t[0].splitlines():
        w = l.split()
        if not w: continue
        if w[0] in ('ROOT', 'JOINT'): names.append(w[1]); par.append(cur); off.append([0, 0, 0]); st.append(cur); cur = len(names) - 1; end = False
        elif w[0] == 'End': end = True; st.append(cur)
        elif w[0] == 'OFFSET' and not end: off[cur] = [float(x) for x in w[1:4]]
        elif w[0] == 'CHANNELS': ch.append((cur, w[2:]))
        elif w[0] == '}': cur = st.pop(); end = False
    m = t[1].splitlines(); dt = float(re.search(r'Frame Time:\s*(\S+)', t[1]).group(1)); i = next(k for k, l in enumerate(m) if 'Frame Time' in l) + 1; D = np.array([[float(x) for x in l.split()] for l in m[i:] if l.strip()]); D = D[1:]; T = len(D); L = np.tile(np.eye(3), (T, len(names), 1, 1)); root = np.zeros((T, 3)); k = 0
    for j, c in ch:
        e = ''.join(x[0] for x in c if 'rot' in x); n = len(c)
        if n == 6: root = D[:, k:k + 3]
        L[:, j] = Ro.from_euler(e, D[:, k + n - 3:k + n], degrees=True).as_matrix(); k += n
    return finish(1 / dt, names, par, np.array(off, float), L, root, CMU)
def soma(path):
    d = np.load(path); q = d['poses']; T, J = q.shape[:2]; r = d['rest_joints']; par = d['joint_parents'].astype(int); off = np.array([r[j] - (r[p] if p >= 0 else 0) for j, p in enumerate(par)]); off[0] = 0
    return finish(float(d['fps']), [str(x) for x in d['joint_names']], list(par), off, Ro.from_rotvec(q.reshape(-1, 3)).as_matrix().reshape(T, J, 3, 3), d['transl'].astype(float), SOMA)
def load(p): return soma(p) if str(p).endswith('npz') else bvh(p)
def norm(c, hip=68.):
    """hips to Skyrim's height, feet on the ground"""
    leg = np.linalg.norm(c.rest[c.ix['Lcf']] - c.rest[c.ix['Lth']]) + np.linalg.norm(c.rest[c.ix['Lft']] - c.rest[c.ix['Lcf']]); s = hip * .92 / leg; c.P = c.P * s; c.rest = c.rest * s; c.P[..., 2] -= np.percentile(np.minimum(c.P[:, c.ix['Ltoe'], 2], c.P[:, c.ix['Rtoe'], 2]), 4) - 2; return c
def strip(c, a, b, n=12, yaw=None, W=150, H=170):
    """n poses across a..b seconds: a side row and a front row, in the way he faces"""
    import cv2
    o = np.full((H * 2, W * n, 3), 28, np.uint8)
    for k, t in enumerate(np.linspace(a, b, n)):
        i = min(int(t * c.fps), c.T - 1); P = c.P[i]; f = c.R[i, 0] @ [0, 1, 0]; f[2] = 0; f /= np.linalg.norm(f) + 1e-9; r = np.array([f[1], -f[0], 0]); o_ = P[0] * [1, 1, 0]
        for row, ax in ((0, f), (1, -r)):
            p2 = lambda q: (int(W * k + W / 2 + (q - o_) @ ax * 1.1), int(H * (row + 1) - 12 - q[2] * 1.12))
            for x, y in LINK: cv2.line(o, p2(P[c.ix[x]]), p2(P[c.ix[y]]), (90, 170, 255) if x[0] == 'R' else (255, 170, 90) if x[0] == 'L' else (230, 230, 230), 2, cv2.LINE_AA)
            cv2.circle(o, p2(P[c.ix['head']] + [0, 0, 4]), 7, (230, 230, 230), 2, cv2.LINE_AA)
        cv2.putText(o, f'{t:.2f}', (W * k + 4, 12), 0, .4, (180, 180, 180), 1, cv2.LINE_AA)
    return o
