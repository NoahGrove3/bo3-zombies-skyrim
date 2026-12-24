"""The remade weapons (Dec 24), each on tools/sculpt.py. python3 tools/remake.py <key> [look]   -> build/remake/<key>/new.nif + its sheets; previews tools/remakepreview.py"""
import sys, numpy as np, cv2, shutil
import sculpt as C
from sculpt import g, sm, dome


# ------------------------------------------------------------------ the Herbalist's Sickle
def sickle():
    p = C.Piece('sickle', dict(scale=70.2, origin=(2963, 775), K=36, sheet=dict(size=(4096, 2048), at=(-64, -84))))
    X, Y, d, M = p.X, p.Y, p.d, p.M; r, gr, b = [p.pic[..., i] / 255 for i in range(3)]
    T_ = C.thick(C.REF / 'sickle_side.png', (43 + 40.5 * 23.3, 23.3, -1))
    # the glass: a dark green strip along the inner curve
    gl = ((gr > r * 1.04) & (gr > b * 1.0) & (p.lum < .45) & M).astype(np.float32); gl = g(gl, 7) > .5; n, l, st, _ = cv2.connectedComponentsWithStats(gl.astype(np.uint8), 8); gl = l == 1 + np.argmax(st[1:, 4])
    ii = C.distance_transform_edt(~cv2.erode(M.astype(np.uint8), np.ones((9, 9))).astype(bool), return_distances=False, return_indices=True); gl = gl[ii[0], ii[1]]            # (carried out over the rim, so the glass is glass to its very edge)
    # the cutting edge: the outline's part that borders the glass
    ed = (d < .12) & M & (cv2.dilate(gl.astype(np.uint8), np.ones((9, 9))) > 0); de = np.maximum(0, g(C.distance_transform_edt(~ed) / p.K, 2.5) - .04)
    cv2.imwrite(str(p.work / 'glass.jpg'), np.hstack([p.pic[:, :, ::-1], np.dstack([gl * 255, ed * 255, M * 90]).astype(np.uint8)]))
    np.savez_compressed(p.work / 'zones.npz', gl=gl, ed=ed, de=de.astype(np.float16))
    blade = sm(17.5, 23.0, Y); head = sm(7.5, 9.2, Y) * (1 - blade); grip = 1 - sm(7.5, 9.2, Y)
    # its section: iron as thick as the side view says, its back rounded over, then the glass hollow-ground from under the iron's lip to a keen edge
    base = np.interp(Y, [8, 12, 16, 22, 30, 36, 39, 40.5], [1.55, 1.25, 1.15, 1.0, .80, .62, .48, .30]); xd = np.clip((3.5 - X) / 18, 0, 1); base = base * (1 - .62 * xd ** 1.2)
    iron = base * dome(d / np.minimum(p.R, .55)); iron = np.minimum(iron, .06 + .34 * np.minimum(de, 9) + 9 * (1 - blade) * sm(2.0, 0.2, Y * 0 + 1))
    gw = 2.7; gs = base * .60 * np.clip(de / gw, 0, 1) ** .85; gs = np.minimum(gs, .02 + .30 * de); lip = g(gl, 2.2)
    lie = np.maximum(gs, .02 + .30 * np.minimum(de, 3)); dg = C.distance_transform_edt(~gl) / p.K; iron = np.where(dg < 1.1, lie + (iron - lie) * np.clip(dg / 1.1, 0, 1) ** .72, iron)      # (the iron rises from the glass in a chamfer, never a wall)
    H = iron * (1 - lip) + gs * lip
    # the head's body swells toward the collar, the skulls and bands off the depth
    H = H * (1 - grip) + p.turned(.94) * grip
    det = p.relief(1.0, 7.0) * blade * (1 - lip) + p.relief(3.2, 8.5, -.7, 2.6) * head + p.relief(.8, 5.0, -.25, .3) * grip + p.relief(.5, 2.0, -.05, .05) * lip
    fine = np.clip(g(p.lum, .8) - g(p.lum, 5), -.2, .2) * .22
    H = np.maximum(H + (det + fine * (1 - lip)) * sm(0, .35, d) * np.clip(H / .5, 0, 1), np.minimum(H, .08))
    p.wrap(.65, keep=blade, H=H); p.mesh(H)
    def metal(I, L, X_, Y_):
        gls = cv2.remap(g(gl, 1.5), ((X_ - p.x0) * p.K - .5).astype(np.float32), ((p.y1 - Y_) * p.K - .5).astype(np.float32), cv2.INTER_LINEAR); hand = (Y_ < 7.2) & (Y_ > -7.6)
        s = .16 + .85 * np.clip(L - .10, 0, .7); s = np.where(hand, .05, s); return s * (1 - gls) + (.55 + .3 * L) * gls
    big = np.zeros(p.Mp.shape, np.float32); yy, xx = np.mgrid[0:big.shape[0], 0:big.shape[1]].astype(np.float32); Ys, Xs = p.sg * (p.cx - xx) / p.sc, (p.cy - yy) / p.sc
    gp = cv2.remap(g(gl, 1.5), ((Xs - p.x0) * p.K - .5).astype(np.float32), ((p.y1 - Ys) * p.K - .5).astype(np.float32), cv2.INTER_LINEAR); p.gp = gp
    def calm(I, mx, my):                                                    # (the glass: deep, clear green with its fine pale cracks, not a crumpled sheet)
        k = cv2.remap(gp, mx, my, cv2.INTER_LINEAR)[..., None]; S = np.dstack([g(I[..., i], 14) for i in range(3)]); return I * (1 - k) + (S * np.array([.66, 1.0, .74]) * .85 + (I - S) * .8) * k
    p.dev = p.at(de); p.dep = de; p.cuts = (7.0, 20.0)
    p.sheet(metal, 'classweap/sickle4k', nk=lambda mx, my: 1.3 - 1.05 * cv2.remap(gp, mx, my, cv2.INTER_LINEAR), paint=calm); return p



def inside(p, m):
    """how far in from a region's own rim, units"""
    return C.distance_transform_edt(m) / p.K


# ------------------------------------------------------------------ the Necromancer's Scythe
SC = (100, 200)          # (its shapes below were read off the picture from this corner)
SKULL = [(845, 150), (872, 85), (960, 42), (1060, 50), (1145, 130), (1170, 240), (1163, 330), (1130, 440), (1035, 520), (950, 490), (900, 440), (850, 365), (790, 310), (800, 270), (838, 250)]
EDGE = [(284, 1745), (262, 1660), (240, 1520), (236, 1400), (250, 1270), (280, 1150), (330, 1030), (400, 910), (480, 820), (560, 755), (636, 712)]
def scythe():
    p = C.Piece('scythe', dict(scale=29.15, origin=(2290, 690), K=26, reach=31, sheet=dict(size=(4096, 2048), at=(-100, 60)), mask=lambda U, M: (cv2.fillPoly(M.astype(np.uint8), [np.array([(180, 1100), (212, 1105), (205, 1175), (180, 1165)])], 0) > 0)))
    X, Y, d, M = p.X, p.Y, p.d, p.M; r, gr, b = [p.pic[..., i] / 255 for i in range(3)]
    ln = np.zeros(p.Mp.shape, np.uint8); cv2.polylines(ln, [np.array(EDGE) + SC], False, 1, 46); ln = cv2.remap(ln.astype(np.float32), p.px, p.py, cv2.INTER_LINEAR) > .5
    ed = (d < .10) & M & ln; de = np.maximum(0, g(C.distance_transform_edt(~ed) / p.K, 1.6) - .05)
    head = sm(35.0, 38.5, Y + .18 * X); sk = p.region(SKULL, SC) & M; ds = inside(p, sk); skull = 5.7 * dome(np.minimum(ds, 5.2) / 5.2); skull = skull * (1 - .48 * p.region([(870, 375), (930, 385), (1000, 420), (1075, 420), (1090, 540), (940, 540), (840, 480)], SC, .9))      # (the teeth stand in from the brow and cheeks)
    bone = sm(1.05, 1.20, g(r, 5) / (g(b, 5) + .02)) * M; steel = p.region([(700, 420), (790, 520), (640, 720), (420, 930), (300, 1200), (260, 1500), (290, 1760), (150, 1600), (85, 1300), (75, 1110), (130, 1060), (150, 850), (220, 720), (300, 660), (330, 580), (450, 490), (590, 500)], SC, .12); bone = np.maximum(bone * (1 - steel), 1 - steel) if 0 else 1 - steel
    rb = np.minimum(p.R, .95); H = steel * .55 * dome(d / .45) + bone * (rb * dome(d / rb) * 1.15); H = np.minimum(H, .02 + .42 * de)
    H = np.maximum(H, g(np.where(sk, skull, 0), 1.2)); H = H * head + (1 - head) * np.where(Y < -36.5, p.R * dome(d / p.R) * .95, p.shaft(3.0))
    skm = g(sk, .5 * p.K); fl = head * (1 - skm)
    det = p.relief(1.1, 7.5, -.35, 1.3) * fl * (1 - .55 * steel) + p.relief(2.2, 8.0, -1.9, 1.6) * skm + p.relief(.9, 6.0, -.35, .6) * (1 - head)
    fine = np.clip(g(p.lum, .7) - g(p.lum, 4), -.2, .2) * (.30 * (1 - steel) + .16 * steel)
    H = np.maximum(H + (det + fine) * sm(0, .3, d) * np.clip(H / .4, 0, 1) * np.clip(de / 1.1, 0, 1), np.minimum(H, .06))
    p.wrap(.88, lim=5.4, keep=head * (1 - skm), H=H); p.mesh(H, fine=.23, coarse=.46, ring=.24)
    def metal(I, L, X_, Y_):
        warm = np.clip((I[..., 0] - I[..., 2]) * 9, 0, 1); return np.where((Y_ < 34) & (Y_ > -36), .05, (.14 + .9 * np.clip(L - .12, 0, .8)) * (1 - warm) + .07 * warm)
    p.dev = p.at(de); p.dep = de; p.cuts = (-10.0, 41.0, 50.0); p.sheet(metal, 'classweap/scythe4k', nk=1.25); return p


# ------------------------------------------------------------------ the Bonelord's Greatblade
GB = (2500, 740)
GEDGE = [(-780, 548), (-300, 520), (0, 504), (270, 488), (590, 474), (725, 460), (870, 430), (1060, 384), (1302, 320), (1180, 288), (1000, 244), (852, 204)]
def greatblade():
    p = C.Piece('greatblade', dict(scale=31.4, origin=(756, 1064), flip=-1, K=26, reach=31, close=9, sheet=dict(size=(4096, 2048), at=(-120, 40))))
    X, Y, d, M = p.X, p.Y, p.d, p.M
    ln = np.zeros(p.Mp.shape, np.uint8); cv2.polylines(ln, [np.array(GEDGE) + GB], False, 1, 40); ln = cv2.remap(ln.astype(np.float32), p.px, p.py, cv2.INTER_LINEAR) > .5
    ed = (d < .10) & M & ln; de = np.maximum(0, g(C.distance_transform_edt(~ed) / p.K, 1.6) - .05)
    # the body: spine, ribs and hollows at the heights the picture's depth gives them, as thick as the side view says
    T_ = np.interp(Y, [6, 9, 13, 18, 30, 50, 70, 86, 97], [2.1, 3.1, 3.0, 2.2, 1.85, 1.45, 1.05, .75, .16]); mid = np.abs(X) < 1.1; D = np.where(M, p.D, np.nan)
    hi = np.array([np.nanpercentile(np.where(mid[r], D[r], np.nan), 70) if (M[r] & mid[r]).sum() > 5 else np.nan for r in range(M.shape[0])]); ok = np.isfinite(hi); hi = np.interp(np.arange(len(hi)), np.nonzero(ok)[0], hi[ok]); hi = C.gaussian_filter1d(C.median_filter(hi, 61), 40)[:, None].astype(np.float32)
    nd = np.clip(1 - (hi - p.D) * 2.6, .12, 1.12); blade = sm(4.6, 6.6, Y); wide = np.minimum(p.R, .8)
    Hb = T_ * nd * dome(d / wide); Hb = np.minimum(Hb, .02 + .40 * de)
    horn = sm(4.6, 5.8, np.abs(X)) * (1 - sm(12.0, 15.5, Y + .0 * X)) * sm(.5, 2, Y); Hh = np.minimum(p.R, 1.75) * dome(d / np.minimum(p.R, 1.75)); grip = p.shaft(3.0, q=35); pom = np.minimum(p.R, 2.4) * dome(d / np.minimum(p.R, 2.4)) * .95
    H = Hb * blade + (1 - blade) * np.where(Y < -14.6, pom, grip); H = H * (1 - horn) + np.maximum(Hh, 0) * horn
    det = p.relief(.7, 6.5, -.55, .8) * np.maximum(blade, horn) + p.relief(.9, 5.0, -.35, .5) * (1 - np.maximum(blade, horn)); fine = np.clip(g(p.lum, .7) - g(p.lum, 4), -.2, .2) * .30
    H = np.maximum(H + (det + fine) * sm(0, .3, d) * np.clip(H / .4, 0, 1) * np.clip(de / 1.0, 0, 1), np.minimum(H, .06))
    p.wrap(.75, keep=blade * (1 - horn), H=H); p.mesh(H, fine=.23, coarse=.46, ring=.24)
    def metal(I, L, X_, Y_): return np.where((Y_ < 3.5) & (Y_ > -14.5), .05, .07 + .16 * np.clip(L - .45, 0, .5))
    p.dev = p.at(de); p.dep = de; p.cuts = (6.0, 30.0, 58.0); p.sheet(metal, 'classweap/greatblade4k', nk=1.25); return p


# ------------------------------------------------------------------ the Dragon Slayer
RING = (2545, 1046, 143, 173, 5.6)          # (the tsuba's ring on the picture: middle, half width, half height, half its wire)
def goldguard(U, M):
    """the dragon in the ring is gold, what shows between them is backdrop: real openings; the ring itself is turned apart (goldring)"""
    x0, y0 = 2412, 700; q = np.s_[y0:1420, x0:2696]; w = g(U[q][..., 0].astype(np.float32) - U[q][..., 2], .8); lum = g(U[q].astype(np.float32).mean(-1), .8); m = cv2.morphologyEx(((w > 27) | ((lum < 44) & (w > 21))).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)); yy, xx = np.mgrid[y0:1420, x0:2696]; e = np.hypot((xx - RING[0]) / RING[2], (yy - RING[1]) / RING[3]); fat = cv2.dilate(cv2.morphologyEx(m, cv2.MORPH_OPEN, C.cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (17, 17))), np.ones((5, 5), np.uint8)); m[(e > .925) & (e < 1.07) & (fat == 0) & (xx > x0 + 34) & (xx < 2676)] = 0
    n, l, st, _ = cv2.connectedComponentsWithStats(m, 8); m = np.isin(l, 1 + np.nonzero(st[1:, 4] > 700)[0]); n, l, st, _ = cv2.connectedComponentsWithStats((~m).astype(np.uint8), 4)
    for i in range(1, n):
        if st[i, 4] < 200: m[l == i] = True
    M = M.copy(); M[q] = m; c = [np.nonzero(M[:, x])[0] for x in range(2300, 2330)]; lo, hi = int(np.median([v.max() for v in c])), int(np.median([v.min() for v in c]))
    for x in range(2325, 2404): M[hi:lo + 1, x] = True; M[:hi, x] = False; M[lo + 1:, x] = False                       # (the blade whole to the collar)
    cv2.imwrite('/tmp/im/guard.png', M[700:1420, 2280:2800].astype(np.uint8) * 255); return M
def goldring(p, nt=96, nr=12, r=.19):
    """the ring, whole: wire round an ellipse, its paint the picture's own ring where nothing stands before it"""
    cx, cy, a, b, w = RING; V, N, UV, F = [], [], [], []; at = p.spec['sheet']; q = p.U[900:1200, 2400:2760].astype(np.float32); w_ = g(q[..., 0] - q[..., 2], 3); sd = np.sqrt(np.maximum(g(q.mean(-1) ** 2, 4) - g(q.mean(-1), 4) ** 2, 0)); gy, gx = np.unravel_index(np.argmin(np.where((w_ > 95) & (g(q.mean(-1), 4) > 105), sd, 1e3)), sd.shape)      # (the evenest gold on it)
    for i in range(nt + 1):
        t = 2 * np.pi * i / nt; T_ = np.array([-np.sin(t) * a, np.cos(t) * b]); T_ /= np.linalg.norm(T_); out = np.array([T_[1], -T_[0]])
        for j in range(nr + 1):
            ph = 2 * np.pi * j / nr; c = np.array([cx + a * np.cos(t), cy + b * np.sin(t)]); n = np.array([(-1) * out[1] * np.cos(ph), -out[0] * np.cos(ph), np.sin(ph)]); P = np.array([(p.cy - c[1]) / p.sc, (p.cx - c[0]) / p.sc, 0]); V.append(P + n * r); N.append(n); k = np.array([gx + 2400 + 4 * np.sin(6 * t), gy + 900 + 5 * np.cos(ph)]); UV.append(((k[0] - at['at'][0]) / at['size'][0], (k[1] - at['at'][1]) / at['size'][1]))
    for i in range(nt):
        for j in range(nr): q0 = i * (nr + 1) + j; q1 = q0 + nr + 1; F += [[q0, q1, q0 + 1], [q0 + 1, q1, q1 + 1]]
    V, N, UV, F = np.array(V), np.array(N), np.array(UV), np.array(F); fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); F[(fn * N[F[:, 0]]).sum(1) < 0] = F[(fn * N[F[:, 0]]).sum(1) < 0][:, ::-1]; return V, N, UV, F
def dragonslayer():
    p = C.Piece('dragonslayer', dict(scale=35.9, origin=(3020, 1048), K=30, thr=34, close=0, edge=False, mask=goldguard, sheet=dict(size=(4096, 1024), at=(-120, 540))))
    X, Y, d, M = p.X, p.Y, p.d, p.M; r, gr, b = [p.pic[..., i] / 255 for i in range(3)]
    blade = Y > 17.6; low = np.full(M.shape[0], np.nan)
    for q in np.nonzero((M & blade).any(1))[0]: low[q] = X[q][M[q]].min()                   # (its tempered edge: the blade's lower line, guard to point)
    lo = np.where(np.isfinite(low), low, 1e3)[:, None]; ed = M & blade & (d < .10) & (X < lo + .35 + .8 * sm(78, 83, Y)); de = np.maximum(0, g(C.distance_transform_edt(~ed) / p.K, 1.4) - .05)
    Hb = np.minimum(.46 * dome(d / .22), .015 + np.where(de < .85, .30 * de, .255 + .075 * (de - .85))); ring = np.minimum(p.R, .95); Hg = ring * dome(d / ring) * (.62 + .30 * sm(.3, .9, p.R)); col = p.turned(.86); grip = (Y < 9.4) | ((Y > 16.6) & (Y < 17.6) & 0)
    k = g((Y > 17.0).astype(np.float32), 5); q = g((Y < 9.3).astype(np.float32), 5); H = Hb * k + (1 - k - q) * Hg + q * col
    gold = sm(.10, .22, g(r - b, 1.5)) * M; det = p.relief(.55, 5.0, -.35, .55) * (1 - k - q) + p.relief(.45, 3.2, -.16, .24) * q; fine = np.clip(g(p.lum, .6) - g(p.lum, 3), -.2, .2) * (.10 * k + .13 * (1 - k)) + .035 * k * g(sm(.12, .3, r - b), .7)
    H = np.maximum(H + (det + fine) * sm(0, .2, d) * np.clip(H / .3, 0, 1) * np.clip(de / .9, 0, 1), np.minimum(H, .05))
    p.wrap(.75, keep=k, H=H); p.mesh(H, fine=.15, coarse=.42, ring=.17)
    def metal(I, L, X_, Y_):
        go = np.clip((I[..., 0] - I[..., 2] - .08) * 6, 0, 1) * (I[..., 1] > I[..., 0] * .42); cloth = (Y_ < 7.0) & (Y_ > -19.8); return np.where(cloth, .04, go * (.35 + .5 * L) + (1 - go) * (.30 + .75 * np.clip(L - .15, 0, .8)))
    p.dev = p.at(np.where(Y > 17, de, 99)); p.dep = np.where(Y > 17, de, 99).astype(np.float32); p.cuts = (9.0, 17.6, 50.0); p.extra = [goldring(p)]; p.sheet(metal, 'slayer/dragonslayer4k', nk=1.1); return p


# ------------------------------------------------------------------ the Carian Wand
def belled(U, M):
    """the shaft and the bell only: cut where the crystal rises out of it, the claws' roots taken off its sides"""
    M = M.copy(); M[:, :568] = False; x = np.arange(568, 720); h = np.interp(x, [568, 610, 660, 690, 720], [112, 100, 92, 90, 88])
    for c, r in zip(x, h): v = np.arange(M.shape[0]); M[:, c] &= np.abs(v - 1074) < r
    return M
def carianwand():
    p = C.Piece('carianwand', dict(scale=66.6, origin=(2703, 1074), K=60, thr=30, edge=False, mask=belled, sheet=dict(size=(4096, 1024), at=(-120, 562))))
    X, Y, d, M = p.X, p.Y, p.d, p.M; r, gr, b = [p.pic[..., i] / 255 for i in range(3)]; blue = sm(.10, .24, g(b - r, 1.5)) * M
    H = p.shaft(1.2, k=1.0, q=50); ends = np.maximum(sm(26.0, 26.6, Y), 1 - sm(-9.6, -9.0, Y)); H = H * (1 - ends) + p.turned(1.0) * ends
    col = np.maximum(sm(25.5, 25.9, Y) * (1 - sm(29.6, 30.0, Y)), sm(-10.6, -10.2, Y) * (1 - sm(-8.0, -7.6, Y)))      # (the ringed collars are turned: their outline is their shape)
    det = p.relief(.30, 3.2, -.10, .16) * (1 - .92 * col); fine = np.clip(g(p.lum, .7) - g(p.lum, 5), -.2, .2) * (.16 - .10 * col); H = np.maximum(H + (det + fine) * sm(0, .15, d) * np.clip(H / .3, 0, 1), np.minimum(H, .05))
    p.wrap(.80, lathe=np.ones_like(X)); p.mesh(H, fine=.075, coarse=.17, ring=.09)
    def metal(I, L, X_, Y_):
        bl = np.clip((I[..., 2] - I[..., 0] - .10) * 7, 0, 1); wood = np.clip((.62 - 1.6 * np.abs(I.max(-1) - I.min(-1) - .05)) * 0, 0, 1); shaft = (Y_ < 25.4) & (Y_ > -8.4) & (np.abs(Y_ - 8.9) > 2.4); return np.where(shaft, .10, .40 + .35 * L) * (1 - bl) + bl * .75
    p.cuts = (5.0, 27.0); p.sheet(metal, 'classweap/carian4k', nk=1.1); return p


# ------------------------------------------------------------------ the Spectral Javelin
def javelin():
    p = C.Piece('javelin', dict(scale=33.24, origin=(2075, 1088), K=33, thr=34, edge=False, sheet=dict(size=(4096, 1024), at=(-120, 576))))
    X, Y, d, M = p.X, p.Y, p.d, p.M; r, gr, b = [p.pic[..., i] / 255 for i in range(3)]; H0 = p.half
    ed = (d < .10) & M & (Y > 33.6) & (np.abs(X) > .0) & (np.abs(np.abs(X) - p.half[:, None]) < .5); de = np.maximum(0, g(C.distance_transform_edt(~ed) / p.K, 1.4) - .05)
    head = sm(17.4, 18.4, Y); butt = 1 - sm(-42.0, -41.0, Y); mid = np.interp(Y, [17, 21, 26, 31, 34, 45, 56, 60.7], [1.5, 1.35, 1.45, 1.35, 1.15, .95, .60, .05]); x = np.clip(np.abs(X) / np.maximum(p.half[:, None], .2), 0, 1); w = np.minimum(p.R, 1.1)
    Hb = mid * (.45 + .55 * np.clip(1 - np.abs(X) / 2.0, 0, 1)) * dome(d / np.minimum(w, .5)); blade = sm(33.0, 34.0, Y); lens = np.minimum(mid * (1 - .72 * x), .02 + .42 * de); Hb = Hb * (1 - blade) + lens * blade
    pk = np.interp(Y, [-51.3, -48.6, -46, -42], [.04, 1.0, 1.25, 1.35]); Ht = np.minimum(pk * (.4 + .6 * np.clip(1 - np.abs(X) / 1.9, 0, 1)), .04 + .75 * d); H = p.shaft(2.0, k=1.0, q=50); H = H * (1 - head - butt) + Hb * head + np.maximum(Ht, np.where((np.abs(X) < 1.42) & (Y > -47), H * np.clip((Y + 47) / 3, 0, 1), 0)) * butt
    det = p.relief(.6, 3.6, -.26, .30) * np.maximum(head, butt) + p.relief(.5, 3.0, -.16, .16) * (1 - np.maximum(head, butt)); fine = np.clip(g(p.lum, .6) - g(p.lum, 4), -.2, .2) * .16
    H = np.maximum(H + (det + fine) * sm(0, .2, d) * np.clip(H / .3, 0, 1) * np.where(Y > 33.6, np.clip(de / .8, 0, 1), 1), np.minimum(H, .05))
    p.wrap(.80, keep=np.maximum(head, butt), H=H, lathe=(1 - np.maximum(head, butt))); p.mesh(H, fine=.17, coarse=.40, ring=.17)
    def metal(I, L, X_, Y_):
        go = np.clip((I[..., 0] - I[..., 2] - .10) * 6, 0, 1) * (I[..., 1] > I[..., 0] * .55); bl = np.clip((I[..., 2] - I[..., 0] - .06) * 9, 0, 1); return go * (.30 + .55 * L) + bl * .55 + (1 - np.clip(go + bl, 0, 1)) * .06
    p.dev = p.at(np.where(Y > 33.6, de, 99)); p.dep = np.where(Y > 33.6, de, 99).astype(np.float32); p.cuts = (-10.0, 18.0, 34.0); p.sheet(metal, 'wyrmspine/javelin4k', nk=1.15); return p


# ------------------------------------------------------------------ the Catalyst Wand
def brass(U, M):
    """the ball is painted plain grey: only the brass round it is the wand's (its glass and its liquid are their own shapes)"""
    q = np.s_[540:1610, 40:985]; I = U[q].astype(np.float32); w = g(I[..., 0] - I[..., 2], .8); l = g(I.mean(-1), .8); m = cv2.morphologyEx(((w > 17) | (l < 46)).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8)); n, lab, st, _ = cv2.connectedComponentsWithStats(m, 8); m = lab == 1 + np.argmax(st[1:, 4]); n, lab, st, _ = cv2.connectedComponentsWithStats((~m).astype(np.uint8), 4)
    for i in range(1, n):
        if st[i, 4] < 1500: m[lab == i] = True
    M = M.copy(); M[q] = m; cv2.imwrite('/tmp/im/brass.png', m.astype(np.uint8) * 255); return M
def catalystwand():
    p = C.Piece('catalystwand', dict(scale=144.6, origin=(2707, 1070), K=110, thr=34, edge=False, mask=brass, sheet=dict(size=(4096, 1024), at=(-120, 556))))
    X, Y, d, M = p.X, p.Y, p.d, p.M; r, gr, b = [p.pic[..., i] / 255 for i in range(3)]; cy, Rc = 14.93, 3.05
    rad = np.hypot(X, Y - cy); ball = (Y > 12.05) & (rad < Rc * 1.1); bars = ball & (rad < Rc * .90) & M; keep = M & ~bars
    # the wand itself, and the cage's outer hoop: round
    dk = C.distance_transform_edt(keep) / p.K; hoop = np.minimum(np.maximum(p.R * 0 + .16, 0), .16) * dome(dk / .13); nose = sm(17.55, 17.75, Y); H = p.shaft(.5, k=.98, q=50); H = np.where(Y < -5.1, p.turned(.98), H); neck = sm(9.6, 10.0, Y); Hn = p.turned(.92); H = H * (1 - neck) + Hn * neck; H = np.where(ball & (Y < 17.7), hoop, H); H = H * (1 - nose) + p.turned(.95) * nose
    det = p.relief(.14, 1.5, -.05, .07) + np.clip(g(p.lum, .8) - g(p.lum, 7), -.2, .2) * .085; H = np.maximum(H + det * sm(0, .06, dk) * np.clip(H / .12, 0, 1), np.minimum(H, .02)); H = np.where(keep, H, 0)
    p.wrap(.80, lim=1.6, keep=(ball & (Y < 17.6)).astype(np.float32), H=H, lathe=(Y < 11.6).astype(np.float32)); allM, alld = p.M, p.d; p.M, p.d = keep, np.where(keep, np.maximum(g(dk, 1.6) - .004, 0), 0).astype(np.float32); p.mesh(H, fine=.045, coarse=.11, ring=.055); main = (p.V, p.N, p.F, p.UV, p.H)
    # the cage's bars across the front and the back: a strap of brass lying on the ball, not a wall down to its middle
    fat = cv2.dilate(bars.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0; fat &= allM & ball; db = C.distance_transform_edt(fat) / p.K; p.M, p.d = fat, np.maximum(g(db, 1.4) - .004, 0).astype(np.float32); hb = .10 * dome(p.d / .09) + (det * .8) * sm(0, .05, p.d); p.mesh(np.maximum(hb, 0), fine=.05, coarse=.10, ring=.055); V, N, F, UV = p.V, p.N, p.F, p.UV; S_ = np.sqrt(np.clip(Rc ** 2 * .955 - V[:, 0] ** 2 - (V[:, 1] - cy) ** 2, .01, None)); q = np.c_[V[:, 0], V[:, 1] - cy, S_]; q /= np.linalg.norm(q, axis=1, keepdims=True); base = np.c_[V[:, 0], V[:, 1], S_]
    p.extra = []
    for face in (1, -1):
        for side in (1, -1):
            P = base + q * (V[:, 2:] * side); n = (N[:, :2] @ np.eye(2)[:, :]) if 0 else N[:, :2]; m = np.c_[n, np.zeros(len(n))] + q * (N[:, 2:] * side); m /= np.linalg.norm(m, axis=1, keepdims=True) + 1e-9; f = F if side > 0 else F[:, ::-1]; flip = np.array([1, 1, face]); p.extra.append((P * flip, m * flip, UV, f if face > 0 else f[:, ::-1]))
    p.V, p.N, p.F, p.UV, p.H = main; p.M, p.d = allM, alld
    def metal(I, L, X_, Y_):
        br = np.clip((I[..., 0] - I[..., 2] - .16) * 6, 0, 1) * np.clip((L - .18) * 6, 0, 1); lea = (Y_ > -3.9) & (Y_ < 2.35); return np.where(lea, .05, br * (.30 + .55 * L) + (1 - br) * .06)
    p.cuts = (2.4, 9.8); p.sheet(metal, 'alchemist/catalyst4k', nk=1.15); return p


BASE = dict(sickle='classweap/sickle.nif', scythe='classweap/staff.nif', greatblade='classweap/soulcaller.nif', dragonslayer='slayer/dragonslayer.nif', carianwand='classweap/wand.nif', javelin='wyrmspine/wyrmspine.nif', catalystwand='alchemist/catalystwand.nif')
KEYS = dict(sickle=sickle, scythe=scythe, greatblade=greatblade, dragonslayer=dragonslayer, carianwand=carianwand, javelin=javelin, catalystwand=catalystwand)
def build(key):
    p = KEYS[key](); nif = p.work / 'new.nif'; src = C.MESH / BASE[key]; keep = p.work / 'base.nif'
    if not keep.exists(): shutil.copy(src, keep)
    shutil.copy(keep, nif); names = [l.split("'")[1] for l in C.run(C.T / 'nifdump', nif).splitlines() if l.strip().startswith('shape ')]; like = next(n for n in names if n.startswith(('M', 'RM', 'JV', 'WD')) and 'Emit' not in n)
    made = p.add(nif, like, 'RM', cuts=p.cuts)
    if key == 'carianwand':                                                                  # (its crystal and claws, their lights, the cast's: approved Dec 21, stay; the shaft and the bell are new)
        shutil.copy(nif, p.work / 'part.nif'); C.run(C.T / 'nifdrop', p.work / 'part.nif', p.work / 'part.nif', 'MW_shaft', 'Wand_glow', 'Wand_charge'); C.run(C.T / 'nifdrop', nif, nif, 'MW_shaft', 'Wand_', 'PSYS', 'Emit_'); C.run(C.T / 'nifprune', nif, 'PSYS', 'EmitBox', 'EME_', 'EMC_')
    elif key == 'catalystwand': C.run(C.T / 'nifdrop', nif, nif, 'M3:0', 'M5:1', 'M4:2')          # (its glass, liquid and motes, approved Dec 21, stay as they are)
    else: C.run(C.T / 'nifdrop', nif, nif, *names, 'PSYS'); C.run(C.T / 'nifprune', nif, 'PSYS', 'EmitBox', 'EME_', 'EMC_')
    np.savez_compressed(p.work / 'piece.npz', V=p.V, N=p.N, F=p.F, UV=p.UV, de=getattr(p, 'dev', np.full(len(p.V), 99.0)), dep=getattr(p, 'dep', np.full(p.M.shape, 99.0)).astype(np.float16), view=np.array([p.x0, p.y1, p.K, p.sc, p.cx, p.cy, p.sg]), at=np.array(p.spec['sheet']['at']), size=np.array(p.spec['sheet']['size']), k=p.spec['sheet'].get('k', 1), Mp=p.Mp)
    print(key, made); return p


if __name__ == '__main__': build(sys.argv[1])
