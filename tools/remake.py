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


BASE = dict(sickle='classweap/sickle.nif', scythe='classweap/staff.nif', greatblade='classweap/soulcaller.nif')
KEYS = dict(sickle=sickle, scythe=scythe, greatblade=greatblade)
def build(key):
    p = KEYS[key](); nif = p.work / 'new.nif'; src = C.MESH / BASE[key]; keep = p.work / 'base.nif'
    if not keep.exists(): shutil.copy(src, keep)
    shutil.copy(keep, nif); names = [l.split("'")[1] for l in C.run(C.T / 'nifdump', nif).splitlines() if l.strip().startswith('shape ')]; like = next(n for n in names if n.startswith(('M', 'RM', 'JV', 'WD')) and 'Emit' not in n)
    made = p.add(nif, like, 'RM', cuts=p.cuts); C.run(C.T / 'nifdrop', nif, nif, *names, 'PSYS'); C.run(C.T / 'nifprune', nif, 'PSYS', 'EmitBox', 'EME_', 'EMC_')
    np.savez_compressed(p.work / 'piece.npz', V=p.V, N=p.N, F=p.F, UV=p.UV, de=getattr(p, 'dev', np.full(len(p.V), 99.0)), dep=getattr(p, 'dep', np.full(p.M.shape, 99.0)).astype(np.float16), view=np.array([p.x0, p.y1, p.K, p.sc, p.cx, p.cy, p.sg]), at=np.array(p.spec['sheet']['at']), size=np.array(p.spec['sheet']['size']), k=p.spec['sheet'].get('k', 1), Mp=p.Mp)
    print(key, made); return p


if __name__ == '__main__': build(sys.argv[1])
