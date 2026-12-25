"""the dead cut apart where the blade went: Cut(posed body, planes) -> pieces with their insides, and a fall worked out on Bullet (joints, weight, the
muscles going slack over the first third of a second). plane = (point, normal, bones it may cut or None). Units are Skyrim's; Bullet runs in metres (/70)."""
import numpy as np, cv2, pybullet as B
from scipy.spatial import cKDTree, Delaunay
from scipy import ndimage as ND
import enemygore as X
MAIN = dict(pel=('Pelvis [Pelv]', 'COM', 'Root', 'Tail'), spn=('Spn0', 'Spn1'), chs=('Spn2',), hd=('Head', 'Neck', 'Jaw', 'pony', 'Brow'), Lua=('L UpperArm', 'L Upperarm'), Rua=('R UpperArm', 'R Upperarm'), Lfa=('L Forearm',), Rfa=('R Forearm',), Lhd=('L Hand', 'L Finger'), Rhd=('R Hand', 'R Finger'), Lth=('L Thigh',), Rth=('R Thigh',), Lcf=('L Calf',), Rcf=('R Calf',), Lft=('L Foot', 'L Toe'), Rft=('R Foot', 'R Toe'), Lcl=('L Clav', 'L Paul'), Rcl=('R Clav', 'R Paul'))
JOINT = [('pel', 'spn', 'Spn0', .32), ('spn', 'chs', 'Spn2', .25), ('chs', 'hd', '[Neck]', .7), ('chs', 'Lua', 'L UpperArm', 1.5), ('chs', 'Rua', 'R UpperArm', 1.5), ('Lua', 'Lfa', 'L Forearm [', 'h'), ('Rua', 'Rfa', 'R Forearm [', 'h'), ('Lfa', 'Lhd', 'L Hand', .8), ('Rfa', 'Rhd', 'R Hand', .8), ('pel', 'Lth', 'L Thigh', 1.1), ('pel', 'Rth', 'R Thigh', 1.1), ('Lth', 'Lcf', 'L Calf', 'h'), ('Rth', 'Rcf', 'R Calf', 'h'), ('Lcf', 'Lft', 'L Foot', .5), ('Rcf', 'Rft', 'R Foot', .5)]
BONES = [('Lth', 'L Thigh', 'L Calf', 1.55, 1), ('Rth', 'R Thigh', 'R Calf', 1.55, 1), ('Lcf', 'L Calf', 'L Foot', 1.35, 2), ('Rcf', 'R Calf', 'R Foot', 1.35, 2), ('Lua', 'L UpperArm', 'L Forearm [', 1.15, 1), ('Rua', 'R UpperArm', 'R Forearm [', 1.15, 1), ('Lfa', 'L Forearm [', 'L Hand', .72, 2), ('Rfa', 'R Forearm [', 'R Hand', .72, 2)]
def split(o, sd):
    """a mesh cut where sd changes sign -> for each side (V, UV, N, Q, F)"""
    out = []
    for sg in (1, -1):
        d = sd * sg; F = o['F']; k = d[F] > 0; n = k.sum(1); keep = [F[n == 3]]; add = {a: [] for a in ('V', 'UV', 'N', 'Q')}; base = len(d); cnt = 0
        for m in (1, 2):
            f, kk = F[n == m], k[n == m]
            if not len(f): continue
            lone = (kk if m == 1 else ~kk).argmax(1); r = np.arange(len(f)); a, b, c = f[r, lone], f[r, (lone + 1) % 3], f[r, (lone + 2) % 3]; t1, t2 = d[a] / (d[a] - d[b] + 1e-12), d[a] / (d[a] - d[c] + 1e-12); L = lambda x, i, j, t: x[i] * (1 - t[:, None]) + x[j] * t[:, None]
            for q in add: add[q] += [L(o[q], a, b, t1), L(o[q], a, c, t2)]
            p1, p2 = base + cnt + r, base + cnt + len(f) + r; cnt += 2 * len(f); keep += [np.c_[a, p1, p2]] if m == 1 else [np.c_[p1, b, c], np.c_[p1, c, p2]]
        F2 = np.vstack(keep); r_ = {q: np.vstack([o[q], *add[q]]) for q in add}; u = np.unique(F2); ren = np.full(len(r_['V']), -1); ren[u] = np.arange(len(u)); out.append(dict({q: r_[q][u] for q in add}, F=ren[F2]) if len(u) else None)
    return out
def loops(V, F, sd, frame):
    from shapely.geometry import LineString, Polygon; from shapely.ops import unary_union, polygonize
    f = F[(np.sign(sd[F]).min(1) < 0) & (np.sign(sd[F]).max(1) > 0)]; seg = []
    if not len(f): return []
    P = np.zeros((len(f), 2, 3)); c = np.zeros(len(f), int)
    for i, j in ((0, 1), (1, 2), (2, 0)):
        a, b = f[:, i], f[:, j]; m = np.where((sd[a] * sd[b] < 0) & (c < 2))[0]; t = sd[a[m]] / (sd[a[m]] - sd[b[m]]); P[m, c[m]] = V[a[m]] * (1 - t[:, None]) + V[b[m]] * t[:, None]; c[m] += 1
    P = P[c == 2]; q = (P - frame[0]) @ frame[1].T; ls = [LineString(x) for x in np.round(q[:, :, :2], 3) if np.linalg.norm(x[0] - x[1]) > 1e-4]; u = unary_union(ls).buffer(.09).buffer(-.085); g = list(getattr(u, 'geoms', [u])); out = [Polygon(x.exterior).buffer(0) for x in g if not x.is_empty and x.geom_type == 'Polygon']
    out = [x for x in out if x.area > 1.5]; out.sort(key=lambda x: -x.area); keep = []
    for x in out:
        if not any(y.contains(x.representative_point()) for y in keep): keep.append(x)
    return keep
def inside(poly, kind, pts, frame, seed, char=0.):
    """what the cut shows, painted on a square: skin, fat, muscle in its bundles, bone, ribs, gut or brain -> (picture BGRA, normals, height map, box)"""
    x0, y0, x1, y1 = poly.bounds; s = max(x1 - x0, y1 - y0) + .6; c0 = np.array([(x0 + x1) / 2, (y0 + y1) / 2]) - s / 2; n = 1024 if s > 12 else 512; px = n / s; rg = np.array(poly.exterior.coords); m = np.zeros((n, n), np.uint8); cv2.fillPoly(m, [((rg - c0) * px).astype(np.int32)], 1); d = ND.distance_transform_edt(m) / px; yy, xx = np.mgrid[0:n, 0:n]; P = np.c_[(xx.ravel() / px + c0[0]), (yy.ravel() / px + c0[1]), np.full(n * n, seed * 3.7)].astype('f4')
    N_ = lambda f, k=0: X.noise(P, f, 100 + k).reshape(n, n); fb = lambda f, k=0, o=4: X.fbm(P, f, 100 + k, o).reshape(n, n); f1, f2 = fb(.7, 1), fb(2.6, 2); e = X.cracks(P * [1, 1, 1], .85).reshape(n, n); C = X.C_
    mus = C(17, 18, 66) * (1 + .55 * f2[..., None] + .35 * f1[..., None]); fib = X.fbm(P * [1, .25, 1], 2.2, 160, 3).reshape(n, n); mus = mus + C(20, 22, 58) * np.clip(fib, 0, 1)[..., None]; sept = np.clip(1 - e / .05, 0, 1) * np.clip(.35 + f1, 0, 1); col = mus * (1 - .5 * sept[..., None]) + C(50, 66, 104) * (.5 * sept)[..., None]; h = .30 * np.clip(e, 0, .4) + .12 * f2 + .10 * fib; gl = np.clip(.75 + .4 * f1, .3, 1)
    th = np.maximum((.34 if kind in ('torso', 'belly') else .16) * (1 + 1.3 * fb(.30, 3) + .5 * f2), .04); lob = np.clip(fb(2.4, 4) + .5, 0, 1); ft = np.clip((th - d) / .10, 0, 1); col = col * (1 - ft[..., None]) + C(52, 76, 98) * (.45 + .55 * lob[..., None]) * (1 - .5 * np.clip(f1 + .3, 0, 1)[..., None]) * ft[..., None]; h += .12 * ft * lob; rim = np.clip(1 - d / .10, 0, 1); col = col * (1 - .55 * rim[..., None])
    if kind in ('torso', 'belly'):
        dep = d - 2.0 - .55 * f1; cav = np.clip(dep * 1.8, 0, 1); r_ = np.random.default_rng(seed * 7 + 3); org = (C(9, 9, 30) * (1 + .6 * f1[..., None] + .5 * f2[..., None])).astype('f4'); oh = (-1.3 + .28 * f1 + .14 * f2).astype('f4'); mid = np.array([n / 2, n / 2])
        if kind == 'belly':      # the gut: real coils laid over each other, each lit along its back
            for q in range(26):
                a0 = r_.uniform(0, 6.3); c_ = mid + r_.normal(0, n * .17, 2); t_ = np.linspace(0, 1, 60); ln = r_.uniform(.18, .42) * n; w_ = r_.uniform(1.15, 1.75) * px; an = a0 + np.cumsum(r_.normal(0, .10, 60)) + 2.6 * np.sin(t_ * r_.uniform(3, 7) + r_.uniform(0, 6)); xy = c_ + np.cumsum(np.c_[np.cos(an), np.sin(an)] * ln / 60, 0); pl = (xy * 8).astype(np.int32).reshape(-1, 1, 2); tone = C(46, 50, 104) * r_.uniform(.55, 1.15) * C(1, r_.uniform(.9, 1.15), 1)
                cv2.polylines(org, [pl], False, (3., 3., 12.), int(w_ * 1.22), cv2.LINE_AA, 3); lv = 7
                for k_ in range(lv): f_ = (k_ + 1) / lv; cv2.polylines(org, [pl], False, tuple(float(x) for x in tone * (.30 + .70 * f_ ** .8)), max(1, int(w_ * np.sqrt(1 - (f_ * .93) ** 2))), cv2.LINE_AA, 3); cv2.polylines(oh, [pl], False, float(-.9 + .9 * np.sqrt(1 - (1 - f_) ** 2) + q * .006), max(1, int(w_ * np.sqrt(1 - (f_ * .93) ** 2))), cv2.LINE_AA, 3)
        else:                    # two lungs and what lies between
            for sx, rr, tn in ((-.20, .205, C(26, 24, 62)), (.20, .195, C(24, 22, 58)), (.04, .085, C(12, 12, 52))):
                cc = mid + np.array([sx * n, (r_.uniform(-.02, .03) + (.06 if abs(sx) < .1 else 0)) * n]); q = np.hypot((xx - cc[0]) / 1.05, (yy - cc[1]) * 1.25) / (rr * n) + .16 * f1; k_ = np.clip((1 - q) * 5, 0, 1); dm = np.sqrt(np.clip(1 - q ** 2, 0, 1)); sp = np.clip(1 - X.cracks(P, 2.4).reshape(n, n) / .10, 0, 1); c_ = tn * (.35 + .95 * dm[..., None]) * (1 + .35 * f2[..., None] - .45 * sp[..., None]); org = org * (1 - k_[..., None]) + c_ * k_[..., None]; oh = oh * (1 - k_) + (-.75 + .8 * dm + .06 * f2) * k_
        org = org * (1 + .28 * f2[..., None]); sh = np.clip(dep / 1.6, 0, 1); org = org * (.25 + .75 * sh[..., None]); col = col * (1 - cav[..., None]) + org * cav[..., None]; h = h * (1 - cav) + cav * oh; gl = np.where(cav > .5, np.clip(.45 + .5 * (oh + .6) + .35 * f2, .12, 1), gl)
        if kind == 'torso':      # the ribs, cut through all round
            r_ = ((rg[1:] - rg[:-1]) ** 2).sum(1) ** .5; L = np.r_[0, np.cumsum(r_)]; ib = poly.buffer(-1.15); ib = max(getattr(ib, 'geoms', [ib]), key=lambda g: g.area) if not ib.is_empty else None
            if ib is not None:
                k = int(ib.exterior.length / 4.1); jr = np.random.default_rng(seed)
                for i in range(k): q_ = jr.uniform(-.28, .28); q = ib.exterior.interpolate((i + .5 + q_) * ib.exterior.length / k); q2 = ib.exterior.interpolate((i + .5 + q_) * ib.exterior.length / k + .2); u = np.array([q2.x - q.x, q2.y - q.y]); u /= np.linalg.norm(u) + 1e-9; a, b = (P[:, 0] - q.x), (P[:, 1] - q.y); al, ac = a * u[0] + b * u[1], -a * u[1] + b * u[0]; e_ = np.sqrt((al / .78) ** 2 + (ac / .36) ** 2).reshape(n, n); col, h, gl = bone(col, h, gl, e_, f2, .6)
    if kind == 'head':
        o = np.clip(1 - np.abs(d - .85) / .30, 0, 1); br = d > 1.15; g1 = X.fbm(P, .42, 150, 2).reshape(n, n); coil = np.abs(((g1 * 4.6) % 1) - .5) * 2; tb = np.sqrt(np.clip(1 - coil ** 2 * .98, 0, 1)); col = np.where(br[..., None], C(58, 62, 100) * (.25 + .75 * tb[..., None]) * (1 + .15 * f2[..., None]), col); h = np.where(br, .5 * tb - .45, h); k = (o > .15); col = np.where(k[..., None], X.BONE * (.62 + .30 * o[..., None]) * (1 + .10 * f2[..., None]), col); h = np.where(k, .25 + .1 * o, h)
    for q, r in pts:
        e_ = (np.hypot(P[:, 0] - q[0], P[:, 1] - q[1]) / r).reshape(n, n); col, h, gl = bone(col, h, gl, e_, f2, .55 if r < 1.9 else .34)
    bl = np.clip(fb(.38, 9, 5) * 1.9 - .10, 0, .88); col = col * (1 - bl[..., None]) + C(8, 9, 44) * bl[..., None]; gl = np.maximum(gl, bl)
    if char: ck = np.clip(char * (1.1 + .8 * f1 - .22 * np.clip(d, 0, 3)), 0, 1); col = col * (1 - ck[..., None]) + C(16, 18, 22) * (.6 + .7 * lob[..., None]) * ck[..., None]; gl = gl * (1 - ck)
    H = cv2.GaussianBlur(h.astype('f4'), (0, 0), 1.); dx, dy = cv2.Sobel(H, 5, 1, 0) / 8 * px * .55, cv2.Sobel(H, 5, 0, 1) / 8 * px * .55; nr = np.dstack([-dx, dy, np.ones_like(H)]); nr /= np.linalg.norm(nr, axis=2, keepdims=True); col = cv2.convertScaleAbs(np.clip(col, 0, 255)); return np.dstack([col, 255 - (np.clip(gl, 0, 1) * 118).astype(np.uint8)]), ((nr * .5 + .5) * 255).astype(np.uint8), h, (c0, s)
C_b = np.array([.74, .80, .84], 'f4')
def bone(col, h, gl, e, f, marrow):
    k = np.clip((1 - e) * 9, 0, 1); inn = np.clip((marrow - e) * 9, 0, 1); b = X.BONE * C_b * (.80 + .16 * f[..., None]) * (1 - .30 * np.clip((e - .7) * 3, 0, 1))[..., None]; mr = X.C_(30, 38, 92) * (1 + .35 * f[..., None]); c = b * (1 - inn[..., None]) + mr * inn[..., None]; hh = .42 - .35 * inn; return col * (1 - k[..., None]) + c * k[..., None], h * (1 - k) + hh * k, gl * (1 - .45 * k * (1 - inn))
class Cut:
    def __init__(s, rig, sk, W, planes, char=0., seed=1):
        s.rig = rig; names = rig.names; M = W @ rig.inv; bm = np.array([next((i for i, k in enumerate(MAIN) if any(q in n for q in MAIN[k])), 2) for n in names]); key = list(MAIN); bm[bm == key.index('Lcl')] = bm[bm == key.index('Rcl')] = key.index('chs'); s.nb = nb = len(key); Tm = np.zeros((len(names), nb)); Tm[np.arange(len(names)), bm] = 1; s.at = lambda k: W[next(i for i, n in enumerate(names) if k in n)][:3, 3].copy()
        ps = lambda V, Q: np.einsum('nij,nj->ni', (Q @ M[:, :3].reshape(len(M), 12)).reshape(-1, 3, 4), np.c_[V, np.ones(len(V))])
        rn = lambda N, Q: (lambda x: x / (np.linalg.norm(x, axis=1, keepdims=True) + 1e-9))(np.einsum('nij,nj->ni', (Q @ M[:, :3, :3].reshape(len(M), 9)).reshape(-1, 3, 3), N))
        import armview as A
        parts = [dict(name=a['name'], V=v, N=n, Q=np.asarray(a['Q'] @ Tm), UV=np.asarray(a['UV'], float), F=a['F'], src=i) for i, a in enumerate(sk.parts) for v, n in [(sk.now[i][0], sk.now[i][1])]]
        bV, bF, bQ = sk.body; body = dict(name='body', V=ps(bV, bQ), F=bF, Q=bQ @ Tm); body['N'] = A.normals(body['V'], bF); body['UV'] = np.zeros((len(bV), 2)); fr = []
        for p in parts: p['code'] = np.zeros(len(p['V']), int)
        pieces = [(p, 0) for p in parts]; bods = [(body, 0)]; caps = []; s.planes = []
        for j, (o, n, allow) in enumerate(planes):
            o, n = np.array(o, float), np.array(n, float); n /= np.linalg.norm(n); u = np.cross(n, [0, 0, 1.] if abs(n[2]) < .9 else [0, 1., 0]); u /= np.linalg.norm(u); frame = (o, np.stack([u, np.cross(n, u), n])); s.planes.append((o, n)); al = None if allow is None else [key.index(k) for k in allow]
            sd = lambda q: (lambda d: d if al is None else np.where(q['Q'][:, al].sum(1) > .5, d, -np.maximum(np.abs(d), .5)))(((q['V'] - o) @ n) + 1e-7)
            def go(L): return [(x, code | (b << j)) for q, code in L for b, x0 in enumerate(split(q, sd(q))) if x0 is not None for x in [{**q, **x0}]]     # bit 1: behind the plane
            for q, code in bods:
                d = sd(q)
                for poly in loops(q['V'], q['F'], d, frame):
                    c3 = lambda xy, z=0.: o + np.c_[np.asarray(xy), np.full(len(xy), z) if np.isscalar(z) else z] @ frame[1]; ctr = c3([poly.representative_point().coords[0]])[0]; near_ = cKDTree(q['V']).query(ctr, 30)[1]; dom = key[int(q['Q'][near_].sum(0).argmax())]; kind = 'head' if dom == 'hd' and (ctr - s.at('Head [Head]')) @ W[next(i for i, n_ in enumerate(names) if 'Head [Head]' in n_)][:3, :3] @ np.linalg.inv(rig.G[next(i for i, n_ in enumerate(names) if 'Head [Head]' in n_)][:3, :3])[:, 2] > 1.5 else 'torso' if dom == 'chs' and poly.area > 60 else 'belly' if dom in ('spn', 'pel') and poly.area > 60 else 'limb'; pts = []
                    if kind == 'limb' and dom != 'hd':
                        for k, a, b, r, two in BONES:
                            if k != dom: continue
                            a, b = s.at(a), s.at(b); t = ((o - a) @ n) / ((b - a) @ n + 1e-9); x = ((a + (b - a) * np.clip(t, 0, 1)) - o) @ frame[1].T; pts += [(x[:2], r)] if two == 1 else [(x[:2] + [.95 * r, 0], r), (x[:2] - [1.1 * r, .2], r * .72)]
                    if kind in ('torso', 'belly') or dom == 'hd' and kind == 'limb':
                        a, b = (s.at('Spn0'), s.at('Spn2')) if kind != 'limb' else (s.at('[Neck]'), s.at('Head [Head]')); a, b = (s.at('Pelvis [Pelv]') - [0, 4, 0], a) if (o - a) @ n * ((b - a) @ n) < 0 and kind != 'limb' else (a, b); t = ((ctr - a) @ n) / ((b - a) @ n + 1e-9); x = ((a + (b - a) * np.clip(t, -.6, 1.6)) - o) @ frame[1].T; from shapely.geometry import Point; ib = poly.buffer(-2.3); pt = Point(*x[:2]); pt = pt if ib.is_empty or ib.contains(pt) else ib.exterior.interpolate(ib.exterior.project(pt)) if ib.geom_type == 'Polygon' else pt; pts += [((pt.x, pt.y), 2.0 if kind != 'limb' else 1.5)]
                    tex, nrm, H, (c0, sz) = inside(poly, kind, pts, frame, seed + j + len(caps), char); st = .5 if poly.area > 60 else .33; b = np.array([poly.exterior.interpolate(x).coords[0] for x in np.arange(0, poly.exterior.length, st)]); g = np.stack(np.meshgrid(np.arange(c0[0], c0[0] + sz, st), np.arange(c0[1], c0[1] + sz, st)), -1).reshape(-1, 2); from shapely import contains_xy; ip = poly.buffer(-st * .45); g = g[contains_xy(ip, g[:, 0], g[:, 1])]; xy = np.vstack([b, g]); T = Delaunay(xy).simplices; cc = xy[T].mean(1); T = T[contains_xy(poly.buffer(.02), cc[:, 0], cc[:, 1])]; uv = (xy - c0) / sz; ii = np.clip((uv * tex.shape[0]).astype(int), 0, tex.shape[0] - 1); hz = cv2.GaussianBlur(H.astype('f4'), (0, 0), 2)[ii[:, 1], ii[:, 0]] * .8; hz[:len(b)] = 0
                    base = c3(xy); on = np.abs(d) < 2.5; tr = cKDTree(q['V'][on]); dd, i5 = tr.query(base, 12); w5 = 1 / (dd + .2) ** 2; Q5 = (q['Q'][on][i5] * w5[..., None]).sum(1) / w5.sum(1)[:, None]
                    for bit, sg in ((0, -1.), (1, 1.)):
                        v = base + n * (sg * hz)[:, None]; f = T.copy(); nn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]).sum(0); f = f if nn @ (n * sg) > 0 else f[:, ::-1]; caps.append((dict(name='cap', V=v, F=f, UV=uv, Q=Q5, N=A.normals(v, f), tex=tex, nrm=nrm, area=poly.area, kind=kind, out=n * sg), code | (bit << j), j)); caps[-1][0]['ctr'] = ctr
            # what an earlier cut left open is cut by this one too
            caps = [(x, code | (b << j), jj) if jj != j else (x, code, jj) for q, code, jj in caps for b, x in ([(0, q)] if jj == j else [(b_, {**q, **x0}) for b_, x0 in enumerate(split(q, sd(q))) if x0 is not None])]; pieces, bods = go(pieces), go(bods)
        s.caps = caps
        # the bodies: a bone on one side of the cuts is one body
        cnt = {}
        for q, code in bods:
            d = q['Q'].argmax(1)
            for k in np.unique(d):
                v = q['V'][d == k]
                if any(al is not None and not code >> j & 1 and key[k] not in al for j, (_, _, al) in enumerate(planes)): continue
                if len(v) > 45 and np.ptp(v, axis=0).max() > 2.2: cnt[(key[k], code)] = v
        s.nodes = list(cnt); ix = {k: i for i, k in enumerate(s.nodes)}; side = lambda p, codes: min(codes, key=lambda c: sum(max(0, (((p - o) @ n > 0) == bool(c >> j & 1)) * abs((p - o) @ n)) if al_ok else 0 for j, ((o, n), al_ok) in enumerate(zip(s.planes, [True] * len(s.planes)))))
        s.links = []; nb_of = {}
        for a, b, piv, lim in JOINT:
            P = s.at(piv); ca = {c for k, c in s.nodes if k == a}; cb = {c for k, c in s.nodes if k == b}; both = ca & cb
            for c in both:       # tied wherever flesh still runs from the one to the other: at the joint, or at the strip that's left
                ka, kb = key.index(a), key.index(b); cs = [q['V'][np.unique(f)] for q, cd in bods if cd == c for d in [q['Q'].argmax(1)] for f in [q['F'][(d[q['F']] == ka).any(1) & (d[q['F']] == kb).any(1)]] if len(f) > 5]
                if not cs: continue
                v = np.vstack(cs); own = all(((P - o) @ n > 0) == (not c >> j & 1) or (al is not None and key[ka] not in al and key[kb] not in al) for j, ((o, n), al) in enumerate(zip(s.planes, [x[2] for x in planes]))); s.links.append((ix[(a, c)], ix[(b, c)], P if own else v.mean(0), lim if own else .5, b)); nb_of.setdefault(a, []).append(b); nb_of.setdefault(b, []).append(a)
        adj = {}
        for a, b, *_ in JOINT: adj.setdefault(a, []).append(b); adj.setdefault(b, []).append(a)
        def find(k, code):
            seen, fr_ = {k}, [k]
            while fr_:
                for x in fr_:
                    if (x, code) in ix: return ix[(x, code)]
                fr_ = [y for x in fr_ for y in adj.get(x, []) if y not in seen and not seen.add(y)]
            return 0
        s.out = []
        for q, code in pieces + [(q, c) for q, c, _ in caps]:
            Q2 = np.zeros((len(q['V']), len(s.nodes)), 'f4')
            for k in np.where(q['Q'].sum(0) > 1e-4)[0]: Q2[:, find(key[k], code)] += q['Q'][:, k]
            Q2 /= Q2.sum(1, keepdims=True); s.out.append({**q, 'Q': Q2, 'code': code})
        s.hull = [cnt[k] for k in s.nodes]
    def fall(s, vel, dur=4., kick=(), tone=.28, hold=.05, fps=60):
        """vel(node, centre) -> its speed as it's struck (units/s); kick: [(time, node test, impulse)]. -> node transforms per frame"""
        c = B.connect(B.DIRECT); B.resetSimulation(c); B.setGravity(0, 0, -9.81 * 1.05, c); dt = 1 / 480.; B.setPhysicsEngineParameter(fixedTimeStep=dt, numSolverIterations=90, contactERP=.12, physicsClientId=c); K = 70.
        pl = B.createMultiBody(0, B.createCollisionShape(B.GEOM_PLANE, physicsClientId=c), physicsClientId=c); B.changeDynamics(pl, -1, lateralFriction=1., restitution=0., physicsClientId=c); ids, C0 = [], []
        for (k, code), v in zip(s.nodes, s.hull):
            ctr = v.mean(0); h = (v - ctr) * .86 / K; h = h[np.random.default_rng(1).permutation(len(h))[:60]]; vol = np.prod(np.maximum(np.ptp(h, axis=0), .03)) * .55; sh = B.createCollisionShape(B.GEOM_MESH, vertices=h.tolist(), physicsClientId=c); z = ctr[2] / K; b = B.createMultiBody(max(.35, vol * 900), sh, basePosition=(ctr / K).tolist(), physicsClientId=c); B.changeDynamics(b, -1, lateralFriction=.95, spinningFriction=.02, rollingFriction=.02, linearDamping=.05, angularDamping=.28, restitution=0., physicsClientId=c); B.changeDynamics(b, -1, localInertiaDiagonal=[max(q, .0035) for q in B.getDynamicsInfo(b, -1, physicsClientId=c)[2]], physicsClientId=c); V = np.asarray(vel((k, code), ctr), float); B.resetBaseVelocity(b, (V[:3] / K).tolist(), V[3:].tolist() if len(V) > 3 else (0, 0, 0), physicsClientId=c); ids.append(b); C0.append(ctr / K)
        for i in range(len(ids)):
            for j in range(i): B.setCollisionFilterPair(ids[i], ids[j], -1, -1, int(s.nodes[i][1] != s.nodes[j][1] and not {s.nodes[i][0], s.nodes[j][0]} & {'spn', 'chs', 'pel'} and s.nodes[i][0] != s.nodes[j][0]), physicsClientId=c)
        lk = []
        for a, b, P, lim, name in s.links:
            P = P / K; ax = [np.zeros(3)]
            if lim == 'h': ch = s.at({'Lfa': 'L Hand', 'Rfa': 'R Hand', 'Lcf': 'L Foot', 'Rcf': 'R Foot'}[name]) / K - P; up = P - s.at({'Lfa': 'L UpperArm', 'Rfa': 'R UpperArm', 'Lcf': 'L Thigh', 'Rcf': 'R Thigh'}[name]) / K; q = np.cross(up, ch); q = q / np.linalg.norm(q) if np.linalg.norm(q) > 1e-4 else np.array([1., 0, 0]); ax = [q * .035, -q * .035]; bend = np.arccos(np.clip(up @ ch / np.linalg.norm(up) / np.linalg.norm(ch), -1, 1)); lk.append((a, b, 'h', q, bend, name))
            else: lk.append((a, b, lim, None, 0, name))
            for d in ax: j = B.createConstraint(ids[a], -1, ids[b], -1, B.JOINT_POINT2POINT, (0, 0, 0), (P + d - C0[a]).tolist(), (P + d - C0[b]).tolist(), physicsClientId=c); B.changeConstraint(j, maxForce=4000, physicsClientId=c)
        rt = lambda i: np.array(B.getMatrixFromQuaternion(B.getBasePositionAndOrientation(ids[i], physicsClientId=c)[1])).reshape(3, 3); rv = lambda R: cv2.Rodrigues(R)[0].ravel(); out = []; T = int(dur / dt); kick = list(kick)
        for f in range(T + 1):
            t = f * dt
            if f % int(round(1 / fps / dt)) == 0:
                X_ = np.tile(np.eye(4), (len(ids), 1, 1))
                for i, b in enumerate(ids): p, _ = B.getBasePositionAndOrientation(b, physicsClientId=c); R = rt(i); X_[i, :3, :3] = R; X_[i, :3, 3] = np.array(p) * K - R @ (C0[i] * K)
                out.append(X_)
            if f == int(.16 / dt):
                for i in range(len(ids)):
                    for j in range(i): B.setCollisionFilterPair(ids[i], ids[j], -1, -1, int(s.nodes[i][1] != s.nodes[j][1]), physicsClientId=c)
            for k in [k for k in kick if k[0] <= t]:
                kick.remove(k)
                for i, nd in enumerate(s.nodes):
                    if k[1](nd): B.applyExternalForce(ids[i], -1, (np.array(k[2]) / dt).tolist(), B.getBasePositionAndOrientation(ids[i], physicsClientId=c)[0], B.WORLD_FRAME, physicsClientId=c)
            g = np.exp(-max(t - hold, 0) / tone)
            for a, b, lim, q, bend, name in lk:
                Ra, Rb = rt(a), rt(b); r = rv(Rb @ Ra.T); wa, wb = [np.array(B.getBaseVelocity(ids[i], physicsClientId=c)[1]) for i in (a, b)]; heavy = name in ('Lth', 'Rth', 'Lcf', 'Rcf', 'spn', 'chs', 'Lft', 'Rft'); kt = (150 if heavy else 14) * g; tq = -kt * r - (3.2 if heavy else .35) * (.35 + g) * (wb - wa)
                if lim == 'h':      # an elbow, a knee: one way only, and not past straight
                    x = Ra @ q; ang = r @ x + bend
                    if ang < .06: tq += x * (min(.06 - ang, .8) * 160)
                    if ang > 2.45: tq -= x * (min(ang - 2.45, .8) * 160)
                else:
                    L = np.linalg.norm(r)
                    if L > lim: tq -= r / L * (min(L - lim, .8) * (260 if heavy else 60)); 
                    if name in ('spn', 'chs', 'hd'): tq -= r * (70 if name != 'hd' else 7)
                m = np.linalg.norm(tq); tq = tq * min(1, 260 / max(m, 1e-6)); B.applyExternalTorque(ids[b], -1, tq.tolist(), B.WORLD_FRAME, physicsClientId=c); B.applyExternalTorque(ids[a], -1, (-tq).tolist(), B.WORLD_FRAME, physicsClientId=c)
            B.stepSimulation(physicsClientId=c)
        B.disconnect(c); s.X = np.array(out); return s.X
    def put(s, i, shapes):
        """frame i of the fall, written to the shapes (made once by shapes())"""
        X_ = s.X[min(i, len(s.X) - 1)].astype('f4')
        for o, S in zip(s.out, shapes):
            T = (o['Q'] @ X_[:, :3].reshape(len(X_), 12)).reshape(-1, 3, 4); v = np.einsum('nij,nj->ni', T[:, :, :3], o['V'].astype('f4')) + T[:, :, 3]; n = np.einsum('nij,nj->ni', T[:, :, :3], o['N'].astype('f4')); S.b.write(np.hstack([v, n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-9), o['UV']]).astype('f4').tobytes())
    def capat(s, i):
        """where each cut face is on frame i, and which way it looks"""
        X_ = s.X[min(i, len(s.X) - 1)]; r = []
        for o in s.out:
            if o['name'] == 'cap': T = np.tensordot(o['Q'].mean(0), X_, 1); r.append((T[:3, :3] @ o['V'].mean(0) + T[:3, 3], T[:3, :3] @ o['out'], o['area'], np.linalg.norm(T[:3, :3] @ (o['V'][0] - o['V'].mean(0)))))
        return r
