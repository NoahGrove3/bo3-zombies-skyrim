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
    p.sheet(metal, 'classweap/sickle4k', nk=lambda mx, my: 1.3 - 1.05 * cv2.remap(gp, mx, my, cv2.INTER_LINEAR), paint=calm); return p


KEYS = dict(sickle=sickle)
if __name__ == '__main__':
    p = KEYS[sys.argv[1]](); src = {'sickle': C.MESH / 'classweap/sickle.nif'}[sys.argv[1]]; nif = p.work / 'new.nif'; shutil.copy(src, nif)
    names = [l.split("'")[1] for l in C.run(C.T / 'nifdump', nif).splitlines() if l.strip().startswith('shape ')]; like = next(n for n in names if n.startswith('M'))
    made = p.add(nif, like, 'RM', cuts=(7.0, 20.0)); C.run(C.T / 'nifdrop', nif, nif, *names, 'PSYS'); C.run(C.T / 'nifprune', nif, 'PSYS', 'EmitBox', 'EME_', 'EMC_'); print(made)
