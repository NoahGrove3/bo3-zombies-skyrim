"""the last weapons' light (Dec 24), the class weapons' way: their engravings, cracks, eyes and gems breathe in their own colour, fine motes come off them, more in a fight; no strands round
the blade. The five Rare Tablet weapons stay plain (his Dec 16 pick). python3 tools/remakemorelook.py <key> masks|build   -> build/remake/<key>/game.nif, never installed from here"""
import sys, json, shutil, numpy as np, cv2
import sculpt as C, remakemore as RM, remakelook as RL, necrolook as NL
from sculpt import g, sm
from necrolook import el
PLAIN = ('riverstone', 'wyrmtooth', 'bonereaper', 'giantclub')
# colour, its mist, and where the light is: (what, box t0 v0 t1 v1, strength): lip = strokes with pale lips; cut = dark strokes; hue = what the picture drew lit; gem = a stone, lit from inside
BL, IC, GR, VI, RD, GO, EM, WD = (.30, .55, 1.0), (.50, .80, 1.0), (.30, 1.0, .40), (.56, .26, 1.0), (1.0, .16, .10), (1.0, .72, .28), (1.0, .34, .07), (.55, 1.0, .92)
G = dict(
    bane=(EM, (.40, .12, .04), [('rune', 0.2738, .462, 0.5476, .548, 1.0), ('lipthin', 0.0183, .30, 0.5476, .70, .95), ('gem', 0.9312, .43, 0.9769, .60, .85)]),
    glacier=(IC, (.14, .24, .34), [('rune', .17, .468, .612, .534, 1.0), ('gem', .95, .44, .998, .56, .9), ('eye', .67, .42, .735, .50, 1.0)]),
    stormblade=(BL, (.10, .20, .45), [('rune', .172, .402, .565, .452, 1.0), ('rune', .252, .5475, .565, .5985, 1.0), ('gem', .93, .43, .985, .57, 1.0), ('eye', .715, .50, .76, .60, 1.0)]),
    windcutter=(WD, (.16, .34, .30), [('rise', .265, .466, .67, .534, 1.0), ('wind', .08, .39, .63, .61, .42)]),
    sacrifice=(GR, (.12, .36, .10), [('rune', .118, .464, .49, .560, 1.0), ('gem', .925, .40, .985, .60, .9), ('eye', .59, .43, .645, .50, 1.0)]),
    griefblade=(RD, (.40, .06, .04), [('rune', .19, .465, .59, .546, 1.0), ('eye', .678, .435, .714, .482, .9), ('eye', .676, .535, .714, .580, .9)]),
    mistblade=(IC, (.20, .26, .32), [('rise', .262, .475, .592, .532, 1.0), ('eye', .675, .462, .73, .507, 1.0)]),
    whisperedge=(VI, (.22, .08, .36), [('hue', .0, 0, 1, 1, 1.2)]),
    fallenstar=((.86, .56, 1.0), (.30, .18, .40), [('hot', .0, 0, .72, 1, .9), ('hot', .93, .2, 1, .8, 1.0)]),
    pistonlance=(EM, (.36, .16, .05), [('amber', .47, .3, .90, .7, 1.1), ('amber', .05, .2, .2, .8, .8), ('amber', .92, .1, 1, .9, 1.0)]),
    eclipse=(IC, (.16, .28, .36), [('lipthin', .03, .1, .185, .9, .6), ('vein', .325, .42, .55, .58, .95), ('vein', .585, .42, .87, .58, .95)]),
    lanternwick=(IC, (.18, .28, .38), [('rise', .012, .2, .085, .8, 1.0), ('vein', .152, .12, .385, .88, .95), ('vein', .615, .12, .845, .88, .95), ('rise', .487, .28, .513, .72, 1.0), ('rise', .915, .2, .988, .8, 1.0)]),
    fushammer=((.78, .90, 1.0), (.24, .28, .32), [('rune', .125, .03, .158, .40, 1.0), ('rune', .125, .60, .158, .97, 1.0), ('eye', .065, .53, .075, .56, .6)]),
    sealbreaker=(GR, (.12, .36, .12), [('cut', .095, .088, .25, .152, 1.0), ('cut', .095, .862, .25, .928, 1.0)]),
    arcanemaul=(BL, (.10, .18, .45), [('hue', .06, .1, .115, .9, 1.3), ('hue', .41, .4, .69, .6, 1.3)]),
    keyhammer=(GR, (.10, .36, .14), [('hue', 0, 0, 1, 1, 1.2), ('rune', .09, .462, .235, .54, 1.0), ('rune', .345, .455, .60, .54, 1.0)]),
    soulrender=(VI, (.24, .10, .42), [('hot', .0, .15, .31, .85, 1.1), ('hot', .89, .3, 1, .7, 1.1)]),
    bound=(VI, (.24, .08, .40), [('hue', 0, 0, 1, 1, 1.4)]),
    fetish=(VI, (.22, .08, .34), [('hue', .18, 0, .50, 1, .75), ('eye', .465, .48, .545, .62, 1.0)]),
    nightcaller=((.40, .62, 1.0), (.12, .18, .40), [('hue', 0, 0, 1, 1, 1.2)]),
    wardshield=(GO, (.36, .24, .08), [('ward', .2, .15, .6, .85, 1.0)]),
)


class Look(RL.Look):
    def __init__(s, key):
        s.key = key; s.work = C.ROOT / 'build/remake' / key; z = np.load(s.work / 'piece.npz'); s.z = {k: z[k] for k in z.files}; s.x0, s.y1, s.K, s.sc, s.cx, s.cy, s.sg = s.z['view']; s.U = cv2.imread(str(s.work / 'front.png'))[:, :, ::-1]; s.M = s.z['Mp']; s.D = cv2.resize(np.load(s.work / 'depth.npy').astype(np.float32), s.M.shape[::-1])
        s.L = s.U @ np.array([.3, .59, .11], np.float32) / 255; s.at, s.size, s.k = s.z['at'], s.z['size'], float(s.z['k']); yy, xx = np.mgrid[0:s.M.shape[0], 0:s.M.shape[1]].astype(np.float32); s.Y, s.X = (s.sg * (s.cx - xx) / s.sc).astype(np.float32), ((s.cy - yy) / s.sc).astype(np.float32); s.extra = {}


def light(s):
    col, _, L_ = G[s.key]; H, Wd = s.M.shape; xs = np.nonzero(s.M.any(0))[0]; a, b = xs[0], xs[-1]; L8 = (s.L * 255).astype(np.uint8); I = s.U.astype(np.float32); out = np.zeros(s.M.shape, np.float32); inn = cv2.erode(s.M.astype(np.uint8), el(13)) > 0
    top = g(cv2.morphologyEx(L8, cv2.MORPH_TOPHAT, el(17)), .9) / 255; hole = g(cv2.morphologyEx(L8, cv2.MORPH_BLACKHAT, el(17)), .9) / 255; r, gn, bl = [g(I[..., i], 1.0) for i in range(3)]
    for what, t0, v0, t1, v1, k in L_:
        q = np.s_[int(v0 * H):int(v1 * H), int(a + t0 * (b - a)):int(a + t1 * (b - a))]; T, B, N = top[q], hole[q], inn[q]
        if what == 'lip': m = np.clip((T - .07) / .10, 0, 1); c = cv2.morphologyEx((m > .3).astype(np.uint8), cv2.MORPH_CLOSE, el(7)); n, l, st, _ = cv2.connectedComponentsWithStats(c, 8); ok = [i for i in range(1, n) if st[i, 4] > 160 and max(st[i, 2], st[i, 3]) > 22 and st[i, 2] < 260 and st[i, 3] < 260]; m = m * np.isin(l, ok)
        elif what in ('rune', 'rise', 'vein'):         # (a rune whole: its pale lips and the dark between them, never what runs out of its band)
            P = g(s.L[q], .9); lo = min(P.shape); Q = cv2.medianBlur((cv2.resize(P, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA) * 255).astype(np.uint8), int(lo / 4 * .9) | 1).astype(np.float32) / 255; dv = P - cv2.resize(Q, P.shape[::-1]); mad = np.median(np.abs(dv)); e = np.where(dv > 0, dv, -dv * (1.35 if what == 'rune' else 0)); th = max(.035, 2.6 * mad); c = (e > th).astype(np.uint8); n, l, st, _ = cv2.connectedComponentsWithStats(c, 8); c = np.isin(l, [i for i in range(1, n) if st[i, 4] > 25]).astype(np.uint8); c = cv2.morphologyEx(c, cv2.MORPH_CLOSE, el(5)); n, l, st, _ = cv2.connectedComponentsWithStats(c, 8); wide = c.shape[1] > c.shape[0]
            def good(i): x, y, w_, h_, ar = st[i]; ac, al_ = (h_, w_) if wide else (w_, h_); edge = (y <= 1 or y + h_ >= c.shape[0] - 1) if wide else (x <= 1 or x + w_ >= c.shape[1] - 1); return ar > 200 and max(w_, h_) > .9 * lo and ar < .5 * w_ * h_ if what == 'vein' else ar > 90 and max(w_, h_) > .24 * lo and al_ < 3.4 * lo and not (edge and ac < .34 * lo)
            m = np.isin(l, [i for i in range(1, n) if good(i)]).astype(np.float32); m = g(m, .8) * (.30 + .70 * np.clip((e - .6 * th) / (1.2 * th), 0, 1))
        elif what == 'ward':         # (the shield: its dragon, and the runes round it)
            c0, r0 = a + .3985 * (b - a), .5 * H; yy, xx = np.mgrid[q[0].start:q[0].stop, q[1].start:q[1].stop].astype(np.float32); R_ = np.hypot(xx - c0, yy - r0); dr = np.clip((g(s.L, 2.2)[q] - .395) / .06, 0, 1) * (R_ < 222); k_ = cv2.morphologyEx((dr > .4).astype(np.uint8), cv2.MORPH_OPEN, el(9)); n, l, st, _ = cv2.connectedComponentsWithStats(k_, 8); k_ = cv2.dilate((l == 1 + np.argmax(st[1:, 4])).astype(np.uint8), el(9)); dr = dr * g(k_, 1) * .72; wr = np.clip((r[q] - bl[q] - 34) / 22, 0, 1) * (R_ > 286) * (R_ < 350) * (np.abs(xx - c0) > 48) * (np.abs(yy - r0) > 100); m = np.maximum(dr, wr)
        elif what == 'dark':         # (one rune cut dark, inside its own small window)
            P = g(s.L[q], 1.0); m = np.clip((np.percentile(P, 58) - P - .025) / .045, 0, 1); n, l, st, _ = cv2.connectedComponentsWithStats((m > .3).astype(np.uint8), 8); k_ = [i for i in range(1, n) if st[i, 4] > 60]; m = m * np.isin(l, k_); yy, xx = np.mgrid[-1:1:m.shape[0] * 1j, -1:1:m.shape[1] * 1j]; m = m * np.clip((1.05 - np.maximum(np.abs(xx), np.abs(yy))) / .15, 0, 1)
        elif what == 'cut': m = np.clip((B - .09) / .10, 0, 1); n, l, st, _ = cv2.connectedComponentsWithStats((m > .3).astype(np.uint8), 8); m = m * np.isin(l, [i for i in range(1, n) if st[i, 4] > 90 and max(st[i, 2], st[i, 3]) > 18 and st[i, 2] < 200])
        elif what == 'lipthin':      # (cracks and veins: long and crooked; the blade's own straight mouldings are not)
            m = np.clip((T - .045) / .085, 0, 1); ln = cv2.morphologyEx((m > .3).astype(np.uint8), cv2.MORPH_OPEN, np.ones((1, 61), np.uint8)); m = m * (1 - np.clip(g(cv2.dilate(ln, el(7)), 1.5), 0, 1)); n, l, st, _ = cv2.connectedComponentsWithStats((m > .3).astype(np.uint8), 8); m = m * np.isin(l, [i for i in range(1, n) if np.hypot(st[i, 2], st[i, 3]) > 60 and st[i, 4] < .30 * st[i, 2] * st[i, 3] + 500]); m = m * np.clip(1.75 - 2.6 * g(m, 16), .25, 1)
        elif what == 'wind': bb = np.clip((T - .065) / .10, 0, 1); ln = cv2.morphologyEx((bb > .2).astype(np.uint8), cv2.MORPH_OPEN, np.ones((1, 13), np.uint8)); n, l, st, _ = cv2.connectedComponentsWithStats(ln, 8); m = bb * np.isin(l, [i for i in range(1, n) if st[i, 2] > 90]) * np.clip(np.minimum(np.arange(bb.shape[1]), np.arange(bb.shape[1])[::-1]) / 160, 0, 1)
        elif what == 'gem': m = np.clip((r[q] - .9 * gn[q] - 10) / 60, 0, 1) if col is EM else np.clip((np.maximum(bl[q], gn[q]) - r[q] - 6) / 22, 0, 1); m = g(m, 4) * (.35 + .65 * np.clip(s.L[q] * 2.2, 0, 1)); m = np.clip(m * 1.4, 0, 1)
        elif what == 'eye': m = np.clip((.13 - g(s.L, 2)[q]) / .06, 0, 1); n, l, st, _ = cv2.connectedComponentsWithStats((m > .4).astype(np.uint8), 8); o_ = sorted(range(1, n), key=lambda i: -st[i, 4])[:2]; m = np.clip(g(np.isin(l, o_).astype(np.float32), 5) * 1.3, 0, 1)
        elif what == 'hue':
            c = np.array(col) / max(col); dom = dict(b=bl[q] - r[q], v=np.minimum(bl[q], r[q] * 1.6) - gn[q], g=gn[q] - np.maximum(r[q], bl[q]))['g' if col is GR else 'v' if s.key in ('whisperedge', 'bound', 'fetish') else 'b']; m = np.clip((dom - 14) / 40, 0, 1) * np.clip((s.L[q] - .10) / .22, 0, 1)
            if s.key in ('nightcaller', 'keyhammer', 'arcanemaul'): m = np.maximum(m * np.clip((s.L[q] - .30) / .25, 0, 1), np.clip((s.L[q] - .55) / .2, 0, 1) * np.clip((dom - 4) / 16, 0, 1))
        elif what == 'hot': m = np.clip((g(s.L, 1)[q] - .42) / .35, 0, 1) * np.clip((np.maximum(bl[q], r[q]) - gn[q] - 12) / 26, 0, 1)
        elif what == 'amber': m = np.clip((r[q] - bl[q] - 62) / 40, 0, 1) * np.clip((T - .05) / .08, 0, 1) * (cv2.GaussianBlur(r - bl, (0, 0), 22)[q] < 52)
        out[q] = np.maximum(out[q], k * m * N)
    m = np.clip(RL.soft(out), 0, 1.0) * s.M; np.save(s.work / 'glow.npy', m.astype(np.float16)); cv2.imwrite(str(s.work / 'glow.jpg'), np.clip(s.U[:, :, ::-1] * .5 + m[..., None] * np.array(col[::-1]) * 255, 0, 255).astype(np.uint8)[::2, ::2]); return m


import baneskull as BS
EYES = dict(bane=[(sx * BS.place([BS.EYE])[0][0], BS.place([BS.EYE])[0][1], BS.place([BS.EYE])[0][2], .36) for sx in (1, -1)])     # (the skull's eyes: embers in its hollows, on both faces)
def register(key):
    col, mist, _ = G[key]; L = RM.W[key]['y'][1] - RM.W[key]['y'][0]; f = L / 80; z = .8 + .2 * f
    RL.LOOKS[key] = dict(out=RM.W[key]['nif'], base=key.capitalize(), col=col, edge=col, masks=lambda s: (light(s), np.zeros(s.M.shape, np.float32)), mist=mist, mistk=.5, wonder=True, clusters=5, eyes=EYES.get(key, ()), kits=(('mist', 4 * f, 11 * f, (1.4, .4), (.85 * z, .25), (.9, .5), 1.4, .28, 1.0, None), ('mote', 22 * f, 70 * f, (1.3, .4), (.095 * z, .035), (1.3, .8), 2.0, 1.0, 1.6, None)))


def build(key):
    s = Look(key)
    if key in PLAIN: shutil.copy(s.work / 'new.nif', s.work / 'game.nif'); print(key, 'plain'); return
    register(key); RL.build(s)
    if key == 'wardshield': C.run(C.T / 'nifbend', s.work / 'game.nif', '0.012')      # (a heater shield's curve, its face bowed out)


if __name__ == '__main__':
    for k in sys.argv[2:]:
        if sys.argv[1] == 'masks': light(Look(k)); print(k)
        else: build(k)
