"""the remade weapons' tier looks and their previews (Dec 24) - the looks he approved Dec 21, on the new models: Base just the weapon; Tier I its engravings and
cracks pulse in its colour; Tier II mist and fine motes come out of them; Legendary its edges glow.
    python3 tools/remakelook.py <key> masks | build | passes | reel      (build/remake/<key>; the game's nif is written by `build` to build/remake/<key>/game.nif, never installed from here)"""
import json, math, os, pathlib, shutil, subprocess, sys
import numpy as np, cv2
import sculpt as C, necrolook as NL, doomlook as DL, weaponvfx as W
from sculpt import g, sm
from necrolook import f2, el, sysd, clusters
from scipy.ndimage import map_coordinates
rng = np.random.default_rng(77)


class Look:
    def __init__(s, key):
        s.key = key; s.work = C.ROOT / 'build/remake' / key; z = np.load(s.work / 'piece.npz'); s.z = {k: z[k] for k in z.files}; s.x0, s.y1, s.K, s.sc, s.cx, s.cy, s.sg = s.z['view']; s.U = cv2.imread(str(C.REF / f'{key}_front.png'))[:, :, ::-1]
        s.D = np.load(s.work / 'depth.npy').astype(np.float32); s.M = s.z['Mp']; s.L = s.U @ np.array([.3, .59, .11], np.float32) / 255; s.at = s.z['at']; s.size = s.z['size']; s.k = float(s.z['k'])
        yy, xx = np.mgrid[0:s.M.shape[0], 0:s.M.shape[1]].astype(np.float32); s.Y, s.X = (s.sg * (s.cx - xx) / s.sc).astype(np.float32), ((s.cy - yy) / s.sc).astype(np.float32)
    def pic(s, A):                       # a field in cells -> the picture
        return cv2.remap(A.astype(np.float32), ((s.X - s.x0) * s.K - .5).astype(np.float32), ((s.y1 - s.Y) * s.K - .5).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    def sheet(s, A):                     # the picture -> the sheet
        w, h = s.size; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); return cv2.remap(A.astype(np.float32), xx / s.k + float(s.at[0]), yy / s.k + float(s.at[1]), cv2.INTER_AREA if 0 else cv2.INTER_LINEAR, borderValue=0)
    def poly(s, pts, soft=0):
        m = np.zeros(s.M.shape, np.uint8); cv2.fillPoly(m, [np.array(pts, np.int32)], 1); return g(m, soft) if soft else m.astype(np.float32)
    def groove(s, sig=34, lo=.012, hi=.05):    # what is cut in, deepest brightest
        d = s.D - C.mblur(s.D, s.M, sig); return np.clip((-d - lo) / (hi - lo), 0, 1)


def soft(m): m = np.clip(m, 0, 1); return np.clip(m + .30 * g(m, 6) + .22 * g(m, 20), 0, 1)


def sickle_masks(s):
    z = np.load(s.work / 'zones.npz'); gl = s.pic(g(z['gl'], 1.5)); th = cv2.morphologyEx((s.L * 255).astype(np.uint8), cv2.MORPH_TOPHAT, el(15)).astype(np.float32) / 255; ck = np.clip((g(th, .8) - .035) / .07, 0, 1) * np.clip((gl - .6) / .3, 0, 1) * np.clip((s.pic(z['de'].astype(np.float32)) - .35) / .3, 0, 1); k = NL.comps(ck > .35, 70, 26); ck = ck * cv2.dilate(k.astype(np.uint8), el(5))
    P = s.poly([(1090, 345), (1300, 262), (1500, 208), (1690, 200), (1800, 235), (1880, 330), (1850, 470), (1700, 505), (1500, 420), (1250, 415), (1110, 390)], 6); d = s.D - C.mblur(s.D, s.M, 30); band = g((d > .004).astype(np.float32), 1.5) > .5; ring = np.exp(-np.clip(cv2.distanceTransform((~band).astype(np.uint8), cv2.DIST_L2, 5), 0, 60) / 6.0) * ~band; kn = ring * P * np.clip((-d + .012) / .02, 0, 1)
    return soft(kn), soft(ck * .9)


def trace(s, lines, off, w, amp=26):
    """a crack followed along its own darkest line between the points it was read at"""
    out = np.zeros(s.M.shape, np.float32); cost = .02 + np.clip(g(s.L, 1.2), 0, 1) ** 1.5
    for q in lines:
        q = (np.array(q) + off).astype(int)
        for A, B in zip(q, q[1:]):
            lo, hi = np.minimum(A, B) - amp, np.maximum(A, B) + amp; sub = cost[lo[1]:hi[1] + 1, lo[0]:hi[0] + 1]; path, _ = NL.route_through_array(sub, tuple((A - lo)[::-1]), tuple((B - lo)[::-1]), fully_connected=True, geometric=True); cv2.polylines(out, [np.array([(x + lo[0], y + lo[1]) for y, x in path], np.int32)], False, 1.0, w, cv2.LINE_AA)
    return g(out, w * .28)
def strokes(s, boxes, off, big=11, lo=.05, hi=.12, ln=26):
    """runes cut with pale lips: what stands off the ground inside its box, the long strokes only"""
    out = np.zeros(s.M.shape, np.float32); L = (s.L * 255).astype(np.uint8); hat = np.maximum(cv2.morphologyEx(L, cv2.MORPH_TOPHAT, el(big)), 0).astype(np.float32) / 255; hat = g(hat, 1.0)
    for x0, y0, x1, y1 in boxes:
        q = np.s_[y0 + off[1]:y1 + off[1], x0 + off[0]:x1 + off[0]]; m = np.clip((hat[q] - lo) / (hi - lo), 0, 1); c = cv2.morphologyEx((m > .35).astype(np.uint8), cv2.MORPH_CLOSE, el(7)); k = NL.comps(c > 0, ln * 5, ln); out[q] = np.maximum(out[q], np.clip(g(k.astype(np.float32), 1.2) * 1.3, 0, 1))
    return out
def drawn(s, lines, off, w):
    """strokes read off the picture, laid as smooth lines"""
    m = np.zeros(s.M.shape, np.uint8)
    for q in lines: cv2.polylines(m, [np.round((np.array(q, float) + off) * 8).astype(np.int32)], False, 255, w, cv2.LINE_AA, 3)
    return g(m.astype(np.float32) / 255, w * .22)
SRUNES = [[(447, 538), (445, 708)], [(388, 603), (505, 604), (512, 597)], [(446 + 28 * math.cos(a), 597 + 29 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 40)], [(440, 626), (420, 648), (415, 662)], [(453, 626), (468, 643), (482, 660)],
    [(345, 706), (345, 800)], [(346, 715), (370, 741)], [(347, 744), (375, 767)], [(343, 742), (327, 750)], [(284, 762), (283, 855)], [(286, 770), (300, 790), (315, 816)], [(287, 801), (302, 792)],
    [(198, 919), (246, 890), (256, 901), (237, 922)], [(198, 919), (268, 922)], [(210, 924), (252, 966)], [(157, 1067), (201, 1022), (221, 1042), (158, 1091)], [(170, 1082), (196, 1108)], [(133, 1169), (163, 1146), (190, 1173), (160, 1184)], [(143, 1168), (185, 1213)], [(155, 1166), (152, 1182), (143, 1214)],
    [(129, 1298), (127, 1272), (145, 1290)], [(146, 1272), (144, 1327)], [(146, 1290), (176, 1284)], [(157, 1265), (161, 1281)], [(172, 1288), (157, 1307), (167, 1328)], [(136, 1386), (151, 1366), (170, 1384), (138, 1386)], [(163, 1386), (138, 1418)]]
def scythe_masks(s):
    o = (100, 200); r = drawn(s, SRUNES, o, 7)
    c = trace(s, [[(330, 640), (345, 658), (370, 665), (395, 690), (398, 740), (412, 775), (380, 808), (340, 842), (318, 870)], [(412, 775), (437, 768)], [(540, 610), (585, 598), (605, 640), (605, 690)], [(585, 598), (590, 560), (580, 530)], [(605, 600), (635, 645)], [(690, 450), (692, 520), (640, 565)]], o, 6)
    k = trace(s, [[(990, 50), (985, 100), (965, 130), (985, 190), (985, 240)], [(965, 130), (905, 140), (850, 180)], [(985, 100), (1035, 75)]], o, 6)
    e = np.zeros(s.M.shape, np.float32)
    for (x, y), (a, b), w in (((985, 292), (44, 32), 1.), ((1112, 335), (17, 24), .9)):
        yy, xx = np.mgrid[0:e.shape[0], 0:e.shape[1]].astype(np.float32); q = ((xx - x - o[0]) / a) ** 2 + ((yy - y - o[1]) / b) ** 2; e = np.maximum(e, w * np.clip(1.05 - q, 0, 1) ** 1.3)
    return soft(np.maximum(r, .85 * c)), np.maximum(soft(.8 * k), e)


def silver(s, at, r=38):
    """runes inlaid in grey on warm bone: whatever in their small window has lost its warmth"""
    out = np.zeros(s.M.shape, np.float32); warm = g(s.U[..., 0].astype(np.float32) - s.U[..., 2], .8)
    for x, y in at: q = np.s_[y - r - 4:y + r + 4, x - r:x + r]; bg = np.median(warm[q]); m = np.clip((bg * .62 - warm[q]) / (bg * .25 + 1), 0, 1) * (s.L[q] > .33); out[q] = m * NL.comps(m > .3, 40, 24)
    return np.clip(cv2.dilate(g(out, .8), el(3)) * 1.25, 0, 1)
def greatblade_masks(s):
    r = silver(s, [(1568, 1065), (1784, 1065), (1971, 1066), (2190, 1068), (2286, 1063), (2560, 1065), (2698, 1063), (2908, 1062), (3088, 1064)]); e = np.zeros(s.M.shape, np.float32); yy, xx = np.mgrid[0:e.shape[0], 0:e.shape[1]].astype(np.float32)
    for x, y in ((1090, 1006), (1090, 1125)): e = np.maximum(e, np.clip(1.15 - ((xx - x) / 23) ** 2 - ((yy - y) / 23) ** 2, 0, 1) ** 1.2)
    # the hollows between the ribs: what lies deep and dark, never on the spine
    a = s.M & (s.Y > 9) & (s.Y < 88); up_ = C.mblur(s.D, s.M, 26); dk = np.clip((.30 - g(s.L, 3)) / .12, 0, 1); h = a & ((s.D < up_ - .012) | (g(s.D, 2) < up_ - .03)) & (dk > .25) & (np.abs(s.X) > .95); h = cv2.morphologyEx(h.astype(np.uint8), cv2.MORPH_OPEN, el(5)); h = NL.comps(cv2.morphologyEx(h, cv2.MORPH_CLOSE, el(9)), 260); q = cv2.distanceTransform(h.astype(np.uint8), cv2.DIST_L2, 5); cage = g(np.clip(q / 9, 0, 1), 2.5) * cv2.dilate(h.astype(np.uint8), el(5)); s.extra = dict(cage=cage, soul=cage); return np.maximum(soft(r), e), np.zeros_like(e)
def dragonslayer_masks(s):
    b = s.M & (s.Y > 17.9); w = s.U[..., 0].astype(np.float32) - s.U[..., 2]; m = np.clip((w - 28) / 40, 0, 1) * b; m = m * NL.comps(m > .4, 20, 8); de = np.maximum(s.pic(s.z['dep'].astype(np.float32)), 0); s.extra = dict(fire=np.clip(np.exp(-de / .85) * 1.25, 0, 1) * b * sm(17.9, 20.5, s.Y)); return soft(g(cv2.dilate(m, el(3)), .8)), np.zeros_like(m)


def carianwand_masks(s):
    """the star charts: the stars' blue steel, the lines cut between them, the medallion's stars and moons on their enamel"""
    I = s.U.astype(np.float32); bl = g(I[..., 2] - I[..., 0], .8); L8 = (s.L * 255).astype(np.uint8); hole = g(cv2.morphologyEx(L8, cv2.MORPH_BLACKHAT, el(13)).astype(np.float32) / 255, .8); sh = s.M & (((s.Y > 2.0) & (s.Y < 25.0)) | ((s.Y > -8.0) & (s.Y < 2.0))); sh &= (np.abs(s.X) < .82); x_ = np.arange(s.M.shape[1]); med = np.broadcast_to(((x_ > 1640) & (x_ < 2430)).astype(np.float32), s.M.shape); en = np.clip((g(bl, 16) - 10) / 12, 0, 1)
    line = np.clip((hole - .16) / .16, 0, 1); k = NL.comps(cv2.morphologyEx((line > .25).astype(np.uint8), cv2.MORPH_CLOSE, el(5)) > 0, 130, 62); line = line * cv2.dilate(k.astype(np.uint8), el(5)) * sh * (1 - med); star = np.clip((bl - 14) / 16, 0, 1) * NL.comps(bl > 16, 50, 14) * sh * (1 - med)
    pale = np.zeros(s.M.shape, np.uint8); pt = lambda P: [np.round(np.array(P) * 8).astype(np.int32)]
    for x, y, r, sml in ((2023, 1072, 66, 0), (1842, 1070, 24, 1), (2196, 1070, 24, 1)): n = 4 if sml else 8; cv2.fillPoly(pale, pt([(x + q * math.sin(k * math.pi / n), y - q * math.cos(k * math.pi / n)) for k in range(2 * n) for q in [(r if k % 4 == 0 or sml else r * .70) if k % 2 == 0 else r * .20]]), 255, cv2.LINE_AA, 3)
    for x, dx in ((1772, -17), (2271, 17)): m = np.zeros_like(pale); cv2.circle(m, (x, 1072), 35, 255, -1, cv2.LINE_AA); cv2.circle(m, (x + dx, 1072), 29, 0, -1, cv2.LINE_AA); pale = np.maximum(pale, m)
    pale = g(pale.astype(np.float32) / 255, 1.2) * (.45 + .75 * np.clip((s.L - .3) / .3, 0, 1)); s.extra = {}; ease = 1 - sm(1500, 1640, x_) * (1 - sm(2430, 2570, x_)); line, star = line * ease, star * ease; line = np.clip(1.5 * g(cv2.dilate(line, el(5)), 1.0), 0, 1); return np.clip(soft(np.maximum(line, star)) + soft(.9 * pale), 0, 1), np.zeros_like(line)


JRUNES = [[(77, 843), (208, 838)], [(94, 776), (98, 838)], [(108, 776), (127, 836)], [(152, 790), (167, 836)], [(325, 775), (294, 819), (347, 854)], [(410, 772), (350, 815), (410, 852)], [(585, 769), (517, 812), (517, 850), (652, 842)], [(545, 792), (592, 840)], [(766, 770), (890, 768), (768, 850), (890, 850), (766, 770)],
          [(1030, 812), (1030, 766), (1108, 803), (1003, 816)], [(1004, 826), (1032, 864), (1060, 838), (1130, 832)], [(1256, 786), (1212, 811), (1228, 850), (1262, 836), (1242, 818)], [(1312, 802), (1295, 790), (1330, 775), (1350, 800), (1318, 816), (1343, 838), (1310, 850), (1290, 826)], [(1478, 768), (1595, 778), (1492, 845), (1595, 842)], [(1512, 772), (1550, 806)], [(1762, 830), (1718, 772), (1672, 838), (1820, 832)]]
def javelin_masks(s):
    """every rune: the gold ones in the blade's dark windows, the small black ones down its two gold bands, the deep ones along the shaft; and the windows, for the stars"""
    I = s.U.astype(np.float32); warm = g(I[..., 0] - I[..., 2], .8); L8 = (s.L * 255).astype(np.uint8); blue = (g(warm, 1.5) < 4) & s.M & (s.L < .42); xx = np.arange(s.M.shape[1])[None]; bz = ((xx > 370) & (xx < 1330)) | ((xx > 3520) & (xx < 3680)); win = NL.comps(cv2.morphologyEx((blue & bz).astype(np.uint8), cv2.MORPH_OPEN, el(5)) > 0, 900, 40); win = cv2.morphologyEx(win.astype(np.uint8), cv2.MORPH_CLOSE, el(25))
    inner = cv2.erode(win, el(5)) > 0; r1 = np.clip((warm - 12) / 22, 0, 1) * inner; r1 = r1 * cv2.dilate(NL.comps(r1 > .3, 24, 12).astype(np.uint8), el(3))
    hole = g(cv2.morphologyEx(L8, cv2.MORPH_BLACKHAT, el(17)).astype(np.float32) / 255, .7); yy = np.arange(s.M.shape[0])[:, None]; off_ = lambda P: np.abs(yy - np.interp(xx, *np.array(P, float).T)); band = np.maximum(*(1 - sm(8.5, 10.0, off_(P)) for P in ([(380, 1052), (500, 1041), (560, 1034), (680, 1032), (740, 1027), (800, 1023), (860, 1018), (920, 1004)], [(380, 1112), (440, 1125), (500, 1133), (560, 1140), (680, 1143.5), (740, 1145.5), (800, 1148), (860, 1156), (920, 1166), (940, 1168)]))) * ((xx > 380) & (xx < 938)); r2 = np.clip((hole - .12) / .14, 0, 1) * np.clip(band, 0, 1)
    n, lab, st, _ = cv2.connectedComponentsWithStats((r2 > .25).astype(np.uint8), 8); bad = st[:, 4] < 12; bad[0] = False; r2 = r2 * ~cv2.dilate(bad[lab].astype(np.uint8), el(5)).astype(bool) * sm(385, 480, xx); r1[1068:1112, 818:905] = 0      # (the mouldings' long lines are no runes)
    sh = drawn(s, [[(x / 2.2286 + 2040, (y - 678) / 2.2286 + 1030) for x, y in q] for q in JRUNES], (0, 0), 6)
    e = edgemask(s) ** 2.2 * (s.Y > 34) * sm(34, 38, s.Y); s.extra = dict(stars=g(cv2.erode(win, el(5)).astype(np.float32), 3), rim=e); return soft(np.maximum(np.maximum(1.0 * r1, .8 * r2), .95 * g(sh, 1.0))), np.zeros_like(e)


V, DV, PV = NL.VIOLET, NL.DEEP, NL.PALE
GOLD, PGOLD = (1.0, .66, .16), (1.0, .82, .38)
import magelook as ML
CY, GH, JG = ML.CYAN, ML.GHOST, ML.GOLD
LOOKS = dict(
    javelin=dict(out='wyrmspine/wyrmspine.nif', base='Wyrmspine', col=CY, edge=GH, masks=javelin_masks, mist=(.10, .34, .48), mistk=.45, wonder=True, clusters=6, faces=True, kits=(('mote', 34, 90, (1.5, .5), (.105, .035), (1.6, 1.0), 1.4, 1.0, 1.9, None, 'cyan', CY), ('mote', 11, 30, (1.6, .5), (.10, .03), (1.4, .9), 1.2, 1.0, 1.9, None, 'gold', JG), ('mist', 5, 12, (1.6, .4), (1.2, .3), (.9, .5), 1.4, .34, 1.0, None, 'ghost', (.10, .34, .48))), src='rim',
                 more=(('window', 'stars', dict(color=(1, 1, 1), scale=1.5, tex='@stars', vscroll=9.0), (5.0, 10.0)), ('edge', 'rim', dict(color=GH, scale=1.4, pulse='4.3,0.6,1.15'), None)), extra=(('stars', 2.0, (5.1, .75, 1.15), (.55, .92, 1.0)), ('rim', .95, (4.3, .6, 1.15), GH)),
                 focus=(5, 122), close=(43, 40), shift=0, cshift=0, title='Spectral Javelin', say=('runes lit, stars drifting in the blade', 'it sheds more of its stars')),
    carianwand=dict(out='classweap/wand.nif', base='Wand', col=ML.BLUE, edge=ML.PALE, masks=carianwand_masks, mist=(.12, .22, .60), mistk=.5, part=True, clusters=0, kits=(), focus=(12, 62), close=(31, 21), shift=0, cshift=0, title='Carian Wand', say=('just the wand', 'the star charts and the crystal pulse', '+ blue mist and fine stars', '+ the crystal\'s edges and the claws glow')),
    greatblade=dict(out='classweap/soulcaller.nif', base='Soulcaller', col=V, edge=PV, masks=greatblade_masks, mist=(.34, .14, .60), mistk=.55, wonder=True, clusters=5, faces=True, kits=(('mist', 11, 24, (1.6, .4), (1.6, .4), (1.5, .6), 2.0, .34, 1.1, None), ('mote', 40, 95, (1.4, .4), (.13, .05), (1.7, .9), 2.6, 1.0, 1.5, None)), src='cage',
                more=(('cagelight', 'cage', dict(color=DV, scale=.9, pulse='4.6,0.55,1.15'), None), ('cagesoul', 'soul', dict(color=(1, 1, 1), scale=1.7, tex='Effects\\CloudTile.dds', palette=1, vscroll=5.5), (13.0, 22.0))), extra=(('cage', .9, (4.6, .55, 1.15), DV), ('soul', 1.7, (4, 1, 1), (.70, .36, 1.0))),
                focus=(37, 128), close=(21, 46), shift=0, cshift=0, title="Bonelord's Greatblade", say=('souls caged between the ribs', 'more wisps escape')),
    dragonslayer=dict(out='slayer/dragonslayer.nif', base='Dragonslayer', col=GOLD, edge=PGOLD, masks=dragonslayer_masks, mist=(.62, .40, .12), mistk=.35, wonder=True, clusters=6, kits=(('mist', 5, 14, (1.0, .3), (.7, .2), (2.0, .7), 3.0, .22, 1.0, None), ('mote', 60, 150, (1.0, .35), (.10, .04), (2.6, 1.2), 3.4, 1.0, 1.7, None)), src='fire',
                more=(('flow', 'fire', dict(color=(1.0, .60, .14), scale=2.4, tex='Effects\\FXFireScrollTileGrey.dds', vscroll=1.6), (4.0, 14.0)),), extra=(('fire', 2.6, (4, 1, 1), (1.0, .60, .14)),),
                focus=(30, 112), close=(26, 26), shift=0, cshift=0, title="Dragon Slayer", say=('gold runes breathe, golden fire runs up the edge', 'the fire throws more sparks')),
    scythe=dict(out='classweap/staff.nif', base='Staff', col=V, edge=PV, masks=scythe_masks, mist=(.30, .12, .55), mistk=.6, clusters=8, kits=(('mist', 9, 20, (1.7, .4), (1.9, .5), (1.2, .6), 1.8, .34, 1.0, None), ('mote', 44, 110, (1.4, .4), (.13, .05), (1.3, .8), 2.8, 1.0, 1.6, None)),
                focus=(11, 134), close=(52, 50), shift=-5.5, cshift=7, title="Necromancer's Scythe", say=('just the weapon', 'runes, cracks and the skull\'s eyes pulse', '+ violet mist and motes out of them', '+ the cutting edge glows')),
    sickle=dict(out='classweap/sickle.nif', base='Sickle', col=(0.42, 1.0, 0.22), edge=(0.55, 1.0, 0.35), masks=sickle_masks, mist=(.20, .52, .13), mistk=.55, clusters=7, kits=(('mist', 7, 16, (1.6, .4), (1.1, .3), (.9, .5), 1.5, .30, 1.0, None), ('mote', 34, 90, (1.3, .4), (.10, .04), (1.0, .7), 2.5, 1.0, 1.6, None)),
                focus=(14.5, 60), close=(24, 26), shift=-1.2, cshift=8, title="Herbalist's Sickle", say=('just the weapon', 'the knotwork and the glass cracks pulse', '+ acid mist and motes out of them', '+ the cutting edge glows')),
)


def edgemask(s): return np.exp(-np.maximum(s.pic(s.z['dep'].astype(np.float32)), 0) / .16) * cv2.dilate(s.M.astype(np.uint8), el(9)) * (s.pic(s.z['dep'].astype(np.float32)) < 1)
def masks(s):
    a, b = LOOKS[s.key]['masks'](s); m = np.clip(np.maximum(a, b), 0, 1) * s.M; np.save(s.work / 'glow.npy', m.astype(np.float16)); cv2.imwrite(str(s.work / 'glow.jpg'), np.clip(s.U[:, :, ::-1] * .45 + m[..., None] * np.array(LOOKS[s.key]['col'][::-1]) * 255, 0, 255).astype(np.uint8)[::2, ::2]); return m


def build(s):
    q = LOOKS[s.key]; m = masks(s); sh = s.sheet(m); nm = q['out'][:-4].replace('/', '_'); TEX = C.TEX / 'remake'; TEX.mkdir(exist_ok=True); NL.WORK = s.work
    gt = NL.dds(sh, TEX / f'{s.key}_glow.dds'); wt = NL.dds(np.ones((32, 32), np.float32), TEX / 'edgeline.dds', mips=1); fat = cv2.dilate(sh, el(31)); V, N, F, UV, de = [s.z[k] for k in ('V', 'N', 'F', 'UV', 'de')]; L = []; out = s.work / 'game.nif'
    px = lambda uv: (np.clip((uv[:, 1] * s.size[1]).astype(int), 0, s.size[1] - 1), np.clip((uv[:, 0] * s.size[0]).astype(int), 0, s.size[0] - 1))
    def shell(name, opts, keep, al, lift, uv2=None):
        f = F[keep]; u, inv = np.unique(f, return_inverse=True); f = inv.reshape(-1, 3)
        for sg, t in ((1, ''), (-1, 'b')):
            UV_ = UV if uv2 is None else np.c_[V[:, 0] / uv2[0] + (.37 if sg > 0 else 0), V[:, 1] / uv2[1]]
            L.append(f'shape {name}{t} {opts}'); fc = f if sg > 0 else f[:, ::-1]
            for p, n, uv, a in zip(V[u], N[u], UV_[u], al[u]): p = p + n * lift; L.append('v %.4f %.4f %.4f %.5f %.5f 1 1 1 %.3f' % (p[0], p[1], p[2] * sg, *uv, a)); L.append('n %.4f %.4f %.4f' % (n[0], n[1], n[2] * sg))
            L.extend('t %d %d %d' % tuple(t_) for t_ in fc)
        return len(f)
    lit = fat[px(UV)]; b = q['base']; a = shell(f'{b}_glow', f"tex={gt} color={f2(q['col'])},1 scale=1.3 blend=add single=0 pulse=2.80,0.15,1.25", (lit[F] > .03).any(1), np.ones(len(V)), .012)
    e = shell(f'{b}_edge_et3', f"tex={wt} color={f2(q['edge'])},1 scale=1.7 blend=add single=0 pulse=3.6,0.75,1.25", (de[F] < .7).any(1), np.exp(-np.maximum(de, 0) / .16) * (de < .7), .010) if (de < 1).any() and not q.get('wonder') else 0
    for nm, src, o, uv2 in q.get('more', ()):
        ms = s.sheet(s.extra[src]); f2_ = cv2.dilate(ms, el(21)); al = ms[px(UV)] if uv2 else np.ones(len(V)); o = dict(o); t_ = o.pop('tex', None); t_ = ML.dds(ML.star_tile(), TEX / 'javelin_stars.dds') if t_ == '@stars' else t_ or NL.dds(ms, TEX / f'{s.key}_{src}.dds'); pal = f' palette={NL.grad_soul()}' if o.pop('palette', None) else ''; c_ = o.pop('color'); shell(f'{b}_{nm}', f"tex={t_}{pal} color={f2(c_)},1 blend=add single=0 " + ' '.join(f'{k}={v}' for k, v in o.items()), (f2_[px(UV)][F] > .04).any(1), al, .014 if uv2 else .009, uv2)
    for x_, y_, z_, r_ in q.get('eyes', ()):
        for sg in (1, -1):
            L.append(f"shape {b}_eye{len(L)} tex={wt} color={f2(q['edge'])},1 scale=1.5 blend=add single=0 pulse=2.80,0.45,1.25"); n1, n2 = 12, 8
            for i in range(n2 + 1):
                for j in range(n1 + 1): th, ph = math.pi * i / n2, 2 * math.pi * j / n1; n_ = (math.sin(th) * math.cos(ph), math.cos(th), math.sin(th) * math.sin(ph)); L.append('v %.4f %.4f %.4f %.5f %.5f 1 1 1 1' % (x_ + r_ * n_[0], y_ + r_ * 1.35 * n_[1], (z_ + r_ * n_[2]) * sg, j / n1, i / n2)); L.append('n %.4f %.4f %.4f' % (n_[0], n_[1], n_[2] * sg))
            for i in range(n2):
                for j in range(n1): a_ = i * (n1 + 1) + j; c_ = a_ + n1 + 1; L.extend(('t %d %d %d' % t_) if sg > 0 else ('t %d %d %d' % t_[::-1]) for t_ in ((a_, a_ + 1, c_), (a_ + 1, c_ + 1, c_)))
    if q.get('part'):
        lit_ = (lit[F] > .03).any(1); y_ = V[F][:, :, 1].mean(1)
        for i in range(6): shell(f'{b}_charge{i}', f'tex={gt} color={f2(ML.CAST)},1 scale=0.0 blend=add single=0', lit_ & (y_ >= 2.6 + i * 5) & (y_ < 7.6 + i * 5), np.ones(len(V)), .018)
        NL.write(L, s.work / 'part.nif', out); G_ = gemmesh(); t3 = G_[0][G_[2]]; gm = t3[rng.integers(len(t3), size=900)]; u = np.sort(rng.random((900, 2)), 1); gm = gm[:, 0] * u[:, :1] + gm[:, 1] * (u[:, 1:] - u[:, :1]) + gm[:, 2] * (1 - u[:, 1:]); c_ = V[F].mean(1); st_ = c_[(sh[px(UV[F].mean(1))] > .3) & (c_[:, 1] > 9)]; sy = []      # (the systems it keeps, for the preview: magelook's own numbers)
        for tag, Ps, w_ in (('gem', clusters(gm[gm[:, 1] > 33], 3), 1.0), ('star', clusters(np.r_[st_, st_ * [1, 1, -1]], 5), .55)):
            for j, c in enumerate(Ps):
                for kit, idle, fight, life, size, speed, grav, al, hot in (('mist', 6, 15, (1.7, .4), (.75, .2), (.7, .4), 1.0, .40, 1.1), ('mote', 30, 80, (1.4, .4), (.085, .03), (1.1, .7), 1.4, 1.0, 1.8)): sy.append(dict(name=f'PSYS_t2_i_{kit}_{tag}{j}', kit=kit, P=np.round(c, 2).tolist(), rate=idle * w_ / len(Ps), life=life, size=size, speed=speed, grav=grav, axis=(0, 1, 0) if kit == 'mist' else None, decl=(.6, .4) if kit == 'mist' else None, alpha=al, fade=(.2, .55), scale=(.7, 1.5) if kit == 'mist' else (1.0, .6)))
        json.dump(sy, open(s.work / 'psys.json', 'w')); print(s.key, 'glow', a, 'faces |', C.run(C.T / 'meshaudit', out).strip().splitlines()[-1]); return
    NL.write(L, s.work / 'new.nif', out); cen = V[F].mean(1); w = (s.sheet(s.extra[q['src']]) if 'src' in q else sh)[px(UV[F].mean(1))]; P = cen[w > .22]; P = np.r_[P, P * [1, 1, -1]]; P = P[rng.choice(len(P), min(3600, len(P)), replace=False)]; sy = []
    for i, c in enumerate(clusters(P, q['clusters'])):
        r = len(c) / len(P)
        for kit, idle, fight, life, size, speed, grav, al, hot, sc, *own in q['kits']:
            for when, rt in (('i', idle), ('f', fight - idle)): sy.append(sysd(f"PSYS_t{0 if q.get('wonder') else 2}_{when}_{own[0] if own else kit}{i}", kit, c, rt * r, life, size, speed, grav, own[1] if own else q['col'], al, hot, (0, 1, 0) if kit != 'mote' else None, (.6, .4) if kit != 'mote' else None, (.2, .55), sc))
    W.BLSHEET = q.get('sheets', {}); NL.graft(out, sy, s.key); tn = {k_[10]: k_[11] for k_ in q['kits'] if len(k_) > 10}; json.dump([dict(name=t['name'], kit=t['kit'], tint=next((list(v) for k_, v in tn.items() if f'_{k_}' in t['name']), None), P=np.asarray(t['P']).tolist(), rate=t['rate'], life=t['life'], size=t['size'], speed=t['speed'], grav=t['grav'], axis=t['axis'], decl=t['decl'], alpha=t['alpha'], fade=t['fade'], scale=t['scale']) for t in sy], open(s.work / 'psys.json', 'w'))
    print(s.key, 'glow', a, 'edge', e, 'faces; systems', len(sy), '|', C.run(C.T / 'meshaudit', out).strip().splitlines()[-1])


# ------------------------------------------------------------------ previews
FLOW = dict(soul=((13.0, 22.0), 5.5, 'cloud'), fire=((4.0, 14.0), 1.6, 'fire'), stars=((5.0, 10.0), 9.0, '@stars')); _fl = {}
def flowing(s, k, m, t):
    """Skyrim's own tile running up the blade inside the mask, as the game's shader scrolls it"""
    (a, b), per, tl = FLOW[k]
    if k not in _fl or _fl[k][0].shape != m.shape:
        c = ML.star_tile().max(2).astype(np.float32) if tl == '@stars' else cv2.imread(str(C.ROOT / f'build/skytex/{tl}.png'), 0).astype(np.float32) / 255; c = np.interp(c, np.linspace(0, 1, 256), np.clip((np.linspace(0, 1, 256) - .30) / .45, 0, 1) ** 1.5).astype(np.float32) if k == 'soul' else c
        h, w = s.size[1], s.size[0]; X, Y = s.sheet(np.where(True, s.X, 0) + 100) - 100, s.sheet(s.Y + 100) - 100; _fl[k] = (X / a * c.shape[1], Y / b * c.shape[0], c)
    X, Y, c = _fl[k]; H, W_ = c.shape; return m * cv2.remap(c, np.mod(X, W_).astype(np.float32), np.mod(Y - t / per * H, H).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
def gemmesh():
    """the Carian crystal as it is in the game: points, sheet places, faces; its cracks and its cut edges as light"""
    f = C.ROOT / 'build/remake/carianwand/gem.obj'
    if not f.exists(): C.run(C.T / 'nifobj', C.ROOT / 'build/remake/carianwand/base.nif', f)
    import sicklelook as S; V, Tc, N, G = S.load_obj(f); q = np.concatenate([G[k].reshape(-1, 3) for k in G if k.startswith('MW_gem')]); c = np.concatenate([G[k].reshape(-1, 3) for k in G if k.startswith('MW_claw')]); return V[q[:, 0]], np.c_[Tc[q[:, 1], 0], 1 - Tc[q[:, 1], 1]], np.arange(len(q)).reshape(-1, 3), V[c[:, 0]]
def gemlight():
    import wandmodel as M; w = 2048 / 6; ed = np.zeros((2048, 2048), np.float32); ytex = lambda y: (39.5 - y) / (39.5 - M.RING[0][0]) * 1022
    for f in range(6):
        for i in range(3): h = [M.RING[i][1] / 1.4, M.RING[i + 1][1] / 1.4]; p = [((f + .5 + s_ * h[z] / 2 * .985) * w, ytex(M.RING[i + z][0])) for z, s_ in ((0, -1), (0, 1), (1, 1), (1, -1))]; cv2.polylines(ed[:1024], [np.round(np.array(p) * 8).astype(np.int32)], True, 1.0, 7, cv2.LINE_AA, 3)
    return cv2.imread(str(C.ROOT / 'build/magelook/wand_gemglow.png'), 0).astype(np.float32) / 255, np.clip(ed + .9 * g(ed, 12), 0, 1)
def lights(s, clips, rx, ry, layers, out, stamp):
    """what glows, drawn from the model itself for each view (its own faces, depth and all, eight samples a dot): name -> mask, or a function of the frame"""
    import moderngl; ctx = moderngl.create_standalone_context(backend='egl') if 0 else __import__('armview').C; V, UV, F = s.z['V'], s.z['UV'], s.z['F']; n = len(V); P = np.r_[V, V * [1, 1, -1]].astype('f4'); U = np.r_[UV, UV].astype('f4'); I = np.r_[F, F[:, ::-1] + n].astype('i4')
    pr = ctx.program(vertex_shader='#version 330\nuniform mat4 M; in vec3 p; in vec2 u; out vec2 t; void main(){ t=u; gl_Position=M*vec4(p,1); }', fragment_shader='#version 330\nuniform sampler2D T; in vec2 t; out vec4 o; void main(){ o=vec4(vec3(texture(T,t).r),1); }'); vb = ctx.buffer(np.c_[P, U].astype('f4').tobytes()); va = ctx.vertex_array(pr, [(vb, '3f 2f', 'p', 'u')], ctx.buffer(I.tobytes()))
    
    def tex_(m): m = (np.clip(m, 0, 1) * 255).astype(np.uint8); t = ctx.texture(m.shape[::-1], 1, m.tobytes(), alignment=1); t.build_mipmaps(); t.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR); t.anisotropy = 8; return t
    ms = ctx.framebuffer([ctx.renderbuffer((rx, ry), 4, samples=4)], ctx.depth_renderbuffer((rx, ry), samples=4)); rs = ctx.framebuffer([ctx.renderbuffer((rx, ry), 4)]); tx = {}
    for k, m in layers.items(): m = (np.clip(m, 0, 1) * 255).astype(np.uint8); t = ctx.texture(m.shape[::-1], 1, m.tobytes(), alignment=1); t.build_mipmaps(); t.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR); t.anisotropy = 8; tx[k] = t
    ctx.enable(moderngl.DEPTH_TEST); ctx.disable(moderngl.CULL_FACE | moderngl.BLEND)
    more = {}
    if s.key == 'carianwand': gv, gu, gf, cv_ = gemmesh(); vb3 = ctx.buffer(np.c_[cv_, np.full((len(cv_), 2), .999)].astype('f4').tobytes()); claw = ctx.vertex_array(pr, [(vb3, '3f 2f', 'p', 'u')]); dark = tex_(np.zeros((8, 8), np.float32)); vb2 = ctx.buffer(np.c_[gv, gu].astype('f4')[gf.ravel()].tobytes()); va2 = ctx.vertex_array(pr, [(vb2, '3f 2f', 'p', 'u')]); more = {k: (va2, tex_(m)) for k, m in zip(('glow', 'edge'), gemlight())}
    for f, M in enumerate(clips):
        for k in layers:
            if stamp and k not in FLOW and any(np.allclose(M, clips[j]) for j in range(f)): j = next(j for j in range(f) if np.allclose(M, clips[j])); shutil.copy(out / f'{k}{j:03d}.png', out / f'{k}{f:03d}.png'); continue
            if k in FLOW: m = (np.clip(flowing(s, k, layers[k], f / 30), 0, 1) * 255).astype(np.uint8); tx[k].write(m.tobytes(), alignment=1); tx[k].build_mipmaps()
            ms.use(); ms.clear(0, 0, 0, 1); pr['M'].write(np.asarray(M).T.astype('f4').tobytes()); tx[k].use(0); va.render(); (dark.use(0), claw.render(), more[k][1].use(0), more[k][0].render()) if k in more else 0; ctx.copy_framebuffer(rs, ms); a = np.frombuffer(rs.read(components=1), np.uint8).reshape(ry, rx)[::-1]; cv2.imwrite(str(out / f'{k}{f:03d}.png'), np.dstack([a, a, a, np.full_like(a, 255)]))
def passes(s, name, n, res, rx, foc, ang, spp=10, layers=True, shift=0, tilt=0):
    """the model itself in Blender; its lights (lights()) from the same eye"""
    import bpy, blendturn as BT, weaponvfx as WV
    os.environ['FOCUS'] = '%g,%g' % foc; BT.RES, BT.SPP, BT.OUT = res, spp, C.ROOT / 'build/remake/_pv'; BT.OUT.mkdir(parents=True, exist_ok=True); rel = f'_pv_{s.key}.nif'; shutil.copy(s.work / 'new.nif', WV.MESH / rel); piv, w = BT.scene_for(f'{s.key}_{name}', rel); (WV.MESH / rel).unlink(); sc = bpy.context.scene; sc.render.resolution_x = rx
    sc.render.film_transparent = True; sc.render.use_persistent_data = True; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'; sc.world.node_tree.nodes['Background'].inputs[0].default_value = (.16, .17, .19, 1); sc.camera.location.x += shift
    parts = [o for o in sc.objects if o.type == 'MESH']; clip = []; fr = w / 'p'; fr.mkdir(exist_ok=True); sc.cycles.samples = spp; sc.cycles.use_denoising = True; sc.cycles.denoising_quality = 'FAST'; sc.cycles.denoising_prefilter = 'NONE'; sc.cycles.max_bounces = 2; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    for f in range(n):
        piv.rotation_euler = (0, 0, math.radians(ang(f))); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); cam = sc.camera; clip.append(np.array(cam.calc_matrix_camera(dg, x=rx, y=res)) @ np.array(cam.matrix_world.inverted()) @ np.array(parts[0].matrix_world))
        twin = next((k for k in range(f) if abs(ang(k) - ang(f)) < 1e-6), None)
        if twin is not None: shutil.copy(fr / f'b{twin:03d}.png', fr / f'b{f:03d}.png'); continue
        sc.render.filepath = str(fr / f'b{f:03d}.png'); bpy.ops.render.render(write_still=True)
    np.save(w / 'clip.npy', np.array(clip))
    if layers: ls = dict(glow=s.sheet(np.load(s.work / 'glow.npy').astype(np.float32))); ls.update({k: s.sheet(v) for k, v in s.extra.items()} if LOOKS[s.key].get('wonder') else dict(edge=np.zeros((8, 8), np.float32) if LOOKS[s.key].get('part') else s.sheet(edgemask(s)))); lights(s, clip, rx, res, ls, fr, True)
    return w


N1, N2, N3 = 60, 84, 72
def allpasses(s, which='tiers close turn'):
    q = LOOKS[s.key]; sw = lambda a, b=0: (lambda f: round(b + a * math.sin(2 * math.pi * f / N2), 4))
    if 'tiers' in which: passes(s, 'tiers', N2, 1080, 960 if q.get('wonder') else 480, q['focus'], sw(32), shift=q.get('shift', 0))
    if 'close' in which: passes(s, 'close', N3, 900, 1600, q['close'], lambda f: round(6 + 34 * math.sin(2 * math.pi * f / N3), 4), spp=10, shift=q.get('cshift', q.get('shift', 0)))
    if 'turn' in which: passes(s, 'turn', N1, 1080, 960, q['focus'], lambda f: 360 * f / N1, layers=False)


def systems(s, fight=False):
    import blendlook as B; out = []
    for t in json.load(open(s.work / 'psys.json')):
        if '_f_' in t['name'] and not fight: continue
        c, ax, half = B.box_of(np.array(t['P'])); t = dict(t, c=c, ax=ax, half=half, kind=t['kit'], decl=(t['decl'] or (0, 0))[0]); t.pop('P'); out.append(t)
    return out


def reel(s):
    q = LOOKS[s.key]; DL.COLD, DL.PALE, DL.SMOKE = q['col'], q['edge'], q['mist']; DL.WORK = C.ROOT / 'build/doomsword'; pv = C.ROOT / 'build/remake/_pv'; ld = lambda n: (pv / f'{s.key}_{n}', np.load(pv / f'{s.key}_{n}/clip.npy')); (wt, ct), (wc, cc), (wu, cu) = ld('tiers'), ld('close'), ld('turn')
    DL.EXTRA = q.get('extra', ()); won = q.get('wonder'); fix = lambda live: [[(p, z, a * (q['mistk'] if k != 'mote' else 1), 'mote' if k == 'mote' else 'smoke', d) for p, z, a, k, d in fr] for fr in live]; live = fix(DL.sim(systems(s), 2 * N2, 5)); hot = fix(DL.sim(systems(s, True), 2 * N2, 6)) if won else live; T_ = (('At rest', q['say'][0], 0), ('In a fight', q['say'][1], 1)) if won else tuple(); T_ = T_ or tuple(zip(('Base', 'Tier I', 'Tier II', 'Legendary'), q['say'], range(4)))
    pic = s.U[::2, ::2, ::-1].astype(np.float32) / 255; y, x = np.nonzero(s.M[::2, ::2]); a = pic[max(y.min() - 40, 0):y.max() + 40, max(x.min() - 40, 0):x.max() + 40]; a = cv2.rotate(a, cv2.ROTATE_90_CLOCKWISE if s.sg > 0 else cv2.ROTATE_90_COUNTERCLOCKWISE); k = min(1040 / a.shape[0], 900 / a.shape[1]); a = cv2.resize(a, None, fx=k, fy=k, interpolation=cv2.INTER_AREA); left = np.full((1080, 960, 3), a[2, 2], np.float32); oy, ox = (1080 - a.shape[0]) // 2, (960 - a.shape[1]) // 2; left[oy:oy + a.shape[0], ox:ox + a.shape[1]] = a; left = DL.label(left, q['title'], 'the clean 4K view of your design')
    def gen():
        for f in range(2 * N1):
            b = cv2.imread(str(wu / 'p' / f'b{(f // 2):03d}.png'), -1).astype(np.float32) / 255; al = b[..., 3:]; yield np.hstack([left, DL.label(DL.backdrop(1080, 960) * (1 - al) + b[..., :3] * al, 'The new 3D model', 'no effects')]).copy()
        for f in range(2 * N2): yield np.hstack([DL.label(DL.compose(wt, f % N2, 1 if won else t, (hot if t else live)[f] if won or t >= 2 else None, f / 30, ct[f % N2]), a_, b_) for a_, b_, t in T_]).copy()
        for t, a_, b_ in ((3, 'At rest, close', q['say'][0]), (4, 'In a fight, close', q['say'][1])) if won else ((1, 'Tier I, close', q['say'][1]), (3, 'Legendary, close', q['say'][3])):
            for f in range(N3 if t == 1 else 2 * N3): yield DL.label(np.clip(cv2.resize(DL.compose(wc, f % N3, 1 if won else t, (hot if t == 4 else live)[f] if t >= 2 else None, f / 30, cc[f % N3]), (1920, 1080), interpolation=cv2.INTER_CUBIC), 0, 1), a_, b_, 1.2).copy()
    o = C.ROOT / f"build/remake/{q['title']}.mp4"; DL.reel(o, gen()); shutil.copy(o, f"/mnt/user-data/outputs/{q['title'].replace(chr(39), '')}.mp4"); print(o)


if __name__ == '__main__':
    s = Look(sys.argv[1]); a = sys.argv[2:]
    if LOOKS[s.key].get('wonder'): masks(s)
    if 'masks' in a: masks(s)
    if 'build' in a: build(s)
    if 'passes' in a: allpasses(s)
    if 'still' in a:
        q = LOOKS[s.key]; [passes(s, n, 1, 1080, rx, q[c], lambda f: 12, shift=q.get('cshift' if n == 'close' else 'shift', q.get('shift', 0))) for n, rx, c in (('tiers', 960 if q.get('wonder') else 480, 'focus'), ('close', 1920, 'close'))]
    if 'reel' in a: reel(s)
