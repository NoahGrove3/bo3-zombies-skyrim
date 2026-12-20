"""(Dec 8, Noah's pick: "Reference outline, Skyrim metal") a weapon cut as ONE continuous piece on his reference picture's exact
outline - head, blade and handle flowing together - with clean edges: a rounded body, the blade a thin wedge to one sharp edge,
the picture's designs raised on it; covered in the picture's colours sharpened with Skyrim's own metal and glass grain, and real
Skyrim skulls set into it (tools/kitbash.py). Drawn by tools/turntable.py for his approval before anything goes in game.

    python3 tools/outlineweapon.py sickle <picture.png> <out.npz>
"""
import os, sys, pathlib
import numpy as np, cv2
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import kitbash

ROOT = pathlib.Path(__file__).resolve().parent.parent
VAN = ROOT / 'build' / 'vanilla' / 'textures'
OUT = ROOT / 'build' / 'outline'

# key: (length in units, the grip's height from the foot (of the length), skulls [(picture x, y, width in picture pixels)],
#       body half-thickness, blade half-thickness, metal grain, glass grain)
W = {
     # (Noah, Dec 9, 15:40: "Use this model for the sickle. Make it 99% identical. including all the detail and engravings, the wear
     # on the blade, and the skulls.") his ElevenLabs picture (references/sickle_eleven.png), upscaled 4x (build/flaskref/up/sickle.png,
     # its crop x 0..1280, y 20..660) and turned so the handle hangs down; its own colours as they are (no grain over them), its three
     # skulls raised as domes, its engravings raised from the picture's own light
     'sickle': dict(length=52.0, foot=-11.5, skulls=[], body=1.45, blade=0.8, metal=None, glass=None, black=True, rot=-1,
                    src='build/flaskref/up/sickle.png', src_crop=(0, 20), src_scale=2.0,
                    domes=[(663, 205, 34, 2.2), (622, 243, 21, 1.5), (712, 238, 21, 1.5)], relief=0.32,
                    smooth=3.0, sdf_blur=2.5, geo_relief=0.0, grip=(785, 1262),   # (Dec 9: "too rough", "the handle looks broken and really sharp and pointy" - his picks "Smooth shape, detail in texture", "Round grip")
                    clean_edge={}, drips=[]),   # (Dec 9, 18:40: "Remove the dripping from the blade please it's not falling the right way and looks wrong")
     # (Noah, Dec 10, 15:12: "Use the first image for the new shadow flame scythe as the new alchemist class wonder" - his ElevenLabs
    # picture, references/scythe/scythe_eleven.png, upscaled 4x and turned shaft-down: build/scythe/up.png) two-handed, 130 units
    'greatscythe': dict(length=130.0, foot=-54.0, tex_full=True,   # (Dec 10: "the right hand is in the middle of the handle")
                    skulls=[], body=1.6, blade=0.9, metal=None, glass=None, black=True, rot=0,
                    src='build/scythe/up.png', src_crop=(0, 0), src_scale=2.0, violet=dict(blade_x=1150,
                    # (the blade's edges under the drawn flames, traced off the picture: its spine and its cutting edge, one sharp tip)
                    top=[(100, 670), (150, 550), (220, 450), (310, 362), (420, 282), (560, 228), (700, 200), (850, 193), (1000, 218), (1150, 250), (1230, 290)],
                    edge=[(100, 670), (175, 570), (262, 487), (380, 408), (530, 364), (700, 342), (880, 352), (1030, 396), (1150, 480), (1200, 570)]), relief=0.30,
                    smooth=0.0, sdf_blur=2.0, geo_relief=0.0, grip=(430, 0), spikes=(4, 3.2, 0.55)),
    # (Noah, Dec 10, 21:43: "this is the exact weapon effect I want on my scythe as in the imagine provided" - the Void Reaper picture,
    # his pick "Swap the model too": build/voidreaper/up.png, his picture upscaled 4x and turned 18 degrees so its shaft hangs straight
    # down) the metal near black on black, so its outline is traced by hand off the picture (in its quarter-size grid, x2 = worked px):
    # the head with its eye ring and spiked hook, the crescent blade, the shaft (turned round) and the spear-head pommel
    'voidreaper': dict(length=130.0, foot=-63.0, tex_full=True, skulls=[], body=1.6, blade=0.9, metal=None, glass=None, black=True, rot=0,
                    src='build/voidreaper/up.png', src_crop=(0, 0), src_scale=2.0, relief=0.30, smooth=2.0, sdf_blur=2.0, geo_relief=0.0,
                    grip=(345, 0, 830), grip_x=(278, 316),   # (the shaft's own columns: the hook's tip hangs down beside it)
                    polys=[[(281, 142), (262, 160), (233, 178), (200, 197), (175, 220), (146, 240), (125, 253), (108, 288), (90, 313),
                            (92, 347), (108, 380), (140, 410), (121, 384), (106, 351), (104, 326), (117, 313), (129, 305), (158, 284),
                            (183, 276), (212, 267), (233, 276), (242, 288), (258, 305), (272, 325), (287, 345), (306, 345), (312, 318),
                            (325, 295), (345, 280), (362, 268), (350, 158), (330, 160), (300, 162), (290, 155)],
                           [(287, 330), (306, 330), (306, 842), (287, 842)],
                           [(287, 830), (275, 843), (252, 856), (268, 866), (276, 880), (266, 900), (262, 935), (276, 960), (282, 1030),
                            (298, 975), (316, 945), (335, 925), (318, 905), (320, 880), (345, 850), (318, 842), (306, 830)],
                           [(398, 153), (405, 134), (428, 154)], [(493, 161), (499, 140), (522, 170)]],
                    bladepoly=[(345, 158), (400, 152), (450, 155), (500, 162), (540, 175), (575, 197), (610, 224), (640, 255), (668, 290),
                               (693, 330), (712, 368), (700, 345), (680, 315), (655, 290), (625, 268), (590, 250), (550, 235), (500, 226),
                               (455, 226), (415, 235), (385, 250), (362, 268), (350, 275)]),
    # (Noah, Dec 11: the Battle-mage's wonder, the Wyrmspine Javelin - "Keep it, remake the model"; his reference's note: "Where the blade
    # connects to the handle are clipping through the handle and the textures don't look nearly as high quality as the reference I gave
    # you") cut on his picture (the workshop's wl_javelin reference, turned upright: build/javelin/up.png) - one piece, the head on its
    # traced outline, the shaft turned round with the picture's bands, wraps and runes laid round it, the butt spike flat
    'javelin': dict(length=112.0, foot=-51.3, tex_full=True, skulls=[], body=1.4, blade=0.8, metal=None, glass=None, black=True, rot=0,
                    src='build/javelin/up.png', src_crop=(0, 0), src_scale=2.0, relief=0.30, smooth=1.5, sdf_blur=1.5, geo_relief=0.0,
                    grip=(436, 0, 1170), grip_x=(374, 422),
                    polys=[[(394.5, 35), (381.9, 67), (368.6, 113), (356, 167), (347.9, 226), (342, 263), (337.5, 271), (344, 281), (350, 292), (351, 306), (343, 299), (337, 290), (330.5, 282.5), (325, 300), (320, 317), (318, 332), (320, 350), (326, 365), (334, 377), (338.75, 382.5), (342, 372), (349, 361), (358, 357), (364, 361), (365, 372), (361, 388), (350, 400), (348, 410), (353.75, 418.75), (358, 412), (363, 408), (369, 411), (371, 424), (376, 434), (386, 440), (403, 440), (413, 434), (418, 424), (420, 411), (426, 408), (431, 412), (435.25, 418.75), (441, 410), (439, 400), (428, 388), (424, 372), (425, 361), (431, 357), (440, 361), (447, 372), (450.25, 382.5), (455, 377), (463, 365), (469, 350), (471, 332), (469, 317), (464, 300), (458.5, 282.5), (452, 290), (446, 299), (438, 306), (439, 292), (445, 281), (451.5, 271), (447, 263), (441.1, 226), (433, 167), (420.4, 113), (407.1, 67)],
                           [(384, 430), (410, 430), (410, 470), (408, 470), (408, 600), (411, 600), (411, 615), (404, 615), (404, 905),
                            (410, 905), (410, 925), (408, 925), (408, 1050), (410, 1050), (410, 1070), (404, 1070), (404, 1174),
                            (385, 1174), (385, 1070), (382, 1070), (382, 1050), (384, 1050), (384, 925), (382, 925), (382, 905),
                            (386, 905), (386, 615), (381, 615), (381, 600), (384, 600), (384, 470), (384, 430)],
                           [(387, 1150), (386.5, 1162), (384, 1172), (380, 1182), (372, 1189), (368.5, 1193), (371, 1200), (375, 1212), (380, 1228), (386, 1243), (391, 1255), (394.5, 1264), (398, 1255), (403, 1243), (409, 1228), (414, 1212), (418, 1200), (420.5, 1193), (417, 1189), (409, 1182), (405, 1172), (402.5, 1162), (402, 1150)]],
                    bladepoly=[(394.5, 35), (381.9, 67), (368.6, 113), (356, 167), (347.9, 226), (342, 263), (447, 263), (441.1, 226), (433, 167), (420.4, 113), (407.1, 67)], holes=[(429, 327, 10), (360, 327, 10)],
                    edge=(0.55, 1.25, [(20, 440), (1170, 1275)]),
                    sym=[(20, 440, [(35, 399.0), (167, 397.5), (263, 394.5), (440, 394.5)], 'left'), (1092, 1275, [(1092, 394.5), (1275, 394.5)], 'left')],
                    trim_cyan=(436, [[(394.5, 35), (381.9, 67), (368.6, 113), (356, 167), (347.9, 226), (342, 263), (447, 263), (441.1, 226), (433, 167), (420.4, 113), (407.1, 67)], [(394.5, 278), (411.5, 350), (394.5, 420), (377.5, 350)], [(342, 258), (447, 258), (440, 302), (349, 302)]])),
    # (Noah, Dec 13, 01:23: "Here is the model I want for the necromancer class weapon" - his ElevenLabs picture,
    # references/necroscythe/necro_eleven.png, upscaled 4x to build/necroscythe/up4.png; 01:52: "make it identical to the photo
    # references without losing any quality or small details! Mirror the front with the back and blend the sides so it looks right")
    # the outline is his picture's own (tools/refcut.py: the plain grey around it cut away, the drawn smoke and loose bone shards left
    # off; the blade's two edges and tip traced by hand under the smoke; the leather straps kept): references/necroscythe/outline.png.
    # Turned a quarter clockwise so the shaft hangs down; the shaft lathe-turned, the straps hanging from it flat
    'necroscythe': dict(length=125.0, foot=-52.0, tex_full=True, skulls=[], body=1.6, blade=0.9, metal=None, glass=None, black=True, rot=-1,
                    src='build/necroscythe/up4.png', src_crop=(0, 0), src_scale=2.0, mask='references/necroscythe/outline.png',
                    relief=0.30, smooth=1.2, sdf_blur=1.5, geo_relief=0.0, grip=(402, 0, 1122), grip_x=(513, 592), keep_frac=0.002, mask_erode=1,
                    straps=[(522, 550, 207, 272), (1044, 1090, 207, 320)], straps_src='build/necroscythe/up4.png', straps_alpha='references/necroscythe/matte.png',
                    bladepoly=[(719 - y, x) for x, y in [(95, 190), (70, 240), (50, 300), (40, 360), (40, 420), (48, 480), (62, 540),
                               (85, 600), (110, 650), (138, 690), (142, 690), (125, 650), (108, 600), (98, 550), (95, 500), (98, 450),
                               (105, 400), (118, 350), (138, 300), (165, 258), (200, 225), (240, 208), (270, 210)]]),
    # (Noah, Dec 13, 01:52: "Here is the model I want for the necromancer class wonder" - the Bonelord's Greatblade, his ElevenLabs
    # picture references/bonegreatblade/greatblade_eleven.png, its rows 100..600 upscaled 4x to build/bonegreatblade/up4.png) turned a
    # quarter anticlockwise so the point stands up; the leather grip lathe-turned, the vertebra pommel and the horned guard flat on
    # the picture's outline (references/bonegreatblade/outline.png)
    'bonegreatblade': dict(length=120.0, foot=-23.0, tex_full=True, skulls=[], body=2.5, blade=1.25, metal=None, glass=None, black=True, rot=1,
                    src='build/bonegreatblade/up4.png', src_crop=(0, 100), src_scale=2.0, mask='references/bonegreatblade/outline.png',
                    relief=0.45, smooth=1.2, sdf_blur=1.5, geo_relief=0.7, grip=(948, 0, 1182), grip_x=(205, 282), keep_frac=0.002, mask_erode=1, grip_scale=0.55,
                    hilt_scale=0.68, hilt_y=(24.0, 31.0),   # (Dec 13, 19:53: the hilt smaller)
                    skullrelief=[(398, 338, 70, 38, 2.2)], skullpow=2.2,   # (Dec 14, K5: 3.4 read as distorted - a lower, rounder mound)   # (Dec 13: the guard's skull raised in 3D, shaped by the picture's own light)
                    bladepoly=[(y - 100, 1279 - x) for x, y in [(470, 232), (700, 230), (900, 258), (1140, 276), (1268, 340),
                               (1140, 404), (900, 424), (700, 438), (470, 442)]]),
    # (Noah, Dec 14: "the in-game weapon should look identical to that. So the ember glowing cracks in the sword's blade and the smoke in the
    # embers, as well as the glowing eyes and the glowing orb in the bottom of the handle" - Alduin's Bane, his ElevenLabs Picture 1,
    # references/bane/bane_eleven.png; its columns 500..780 upscaled 4x to build/bane/up4.png) standing point-up as pictured; the outline
    # his picture's own (tools/refcut.py: the grey and the drawn smoke and embers left off - those are the effect, not the model); the
    # scaled grip lathe-turned between its gold bands
    'bane': dict(length=118.0, foot=-20.0, tex_full=True, skulls=[], body=2.4, blade=1.1, metal=None, glass=None, black=True, rot=0,
                    src='build/bane/up4.png', src_crop=(500, 0), src_scale=2.0, mask='references/bane/outline.png',
                    relief=0.40, smooth=1.0, sdf_blur=1.2, geo_relief=0.5, grip=(530, 0, 706), grip_x=(100, 178), keep_frac=0.002, mask_erode=1,
                    # (Noah, Dec 15: "the models hilt and handle looks very bad and the dragon skull is not 3D and it's distorted") the skull's
                    # mound was placed by crop-relative x (140) where the picture's own x is meant - it sat off the model; now on the skull
                    # (638, 480) and raised; the grip turned down through the claw and its ember orb so the pommel is round, not a flat slab
                    skullrelief=[(638, 480, 34, 42, 3.0)], skullpow=1.6,
                    bladepoly=[(139, 4), (96, 110), (94, 300), (96, 424), (182, 424), (184, 300), (182, 110)]),
    # (Noah, Dec 14: the four Tablet weapons he kept, "Approve as is" - their models from his ElevenLabs pictures references/eleven/21, 25,
    # 31, 36, stood point-up, cropped and upscaled 4x by tools/tabletnew.py; the outlines the pictures' own) the Dwemer Piston Lance: the
    # brass shaft lathe-turned between its collars, the spearhead and the piston housing flat on the picture's outline; the drawn steam puff cut off
    'pistonlance': dict(wrap_lin=True, length=112.0, foot=-46.0, tex_full=True, skulls=[], body=2.2, blade=0.9, metal=None, glass=None, black=True, rot=0,
                    src='build/pistonlance/up4.png', src_crop=(0, 0), src_scale=2.0, mask='references/pistonlance/outline.png',
                    relief=0.35, smooth=1.0, sdf_blur=1.2, geo_relief=0.4, grip=(252, 0, 1252), grip_x=(8, 150), keep_frac=0.002, mask_erode=1,   # (Dec 18: "Shape doesn't match picture, Sides or textures smeared" - the whole lance turned round below its spearhead, housing and butt too)
                    bladepoly=[(118, 249), (34, 249), (26, 239), (71, 18), (75, 10), (79, 11), (126, 237), (125, 242)]),
    # Whisper Edge: the black blade with its violet veins (lit by its glow map), the leather grip turned round
    'whisperedge': dict(wrap_lin=True, length=84.0, foot=-13.0, tex_full=True, skulls=[], body=1.8, blade=0.7, metal=None, glass=None, black=True, rot=0,
                    src='build/whisperedge/up4.png', src_crop=(0, 0), src_scale=2.0, mask='references/whisperedge/outline.png',
                    relief=0.35, smooth=1.0, sdf_blur=1.2, geo_relief=0.4, grip=(1000, 0, 1135), grip_x=(112, 156), keep_frac=0.002, mask_erode=1,
                    bladepoly=[(0, 880), (293, 880), (293, 0), (0, 0)]),
    # Azura's Fallen Star (thrown, 3 a find): the star-shot crystal blade and its silver crescent guard flat on the outline, the wrapped
    # grip turned round
    'fallenstar': dict(wrap_lin=True, length=48.0, foot=-9.0, tex_full=True, skulls=[], body=1.6, blade=0.8, metal=None, glass=None, black=True, rot=0,
                    src='build/fallenstar/up4.png', src_crop=(0, 0), src_scale=2.0, mask='references/fallenstar/outline.png',
                    relief=0.35, smooth=1.0, sdf_blur=1.2, geo_relief=0.4, grip=(900, 0, 1105), grip_x=(70, 152), keep_frac=0.002, mask_erode=1,
                    bladepoly=[(184, 559), (31, 559), (29, 480), (46, 306), (70, 154), (93, 48), (104, 10), (108, 10), (160, 212), (178, 323), (196, 495)]),
    # Hagraven's Fetish (thrown, 3 a find): bird skull, feathers, bones and twine flat on the outline, the bound bone shaft turned round
    'fetish': dict(pulse=[dict(poly=[(262, 4), (236, 205), (302, 205), (276, 4)], cond='any', rgb=(0.62, 0.25, 1.0), period=2.4),
                          dict(poly=[(238, 232), (302, 232), (302, 312), (238, 312)], cond='dark', rgb=(0.45, 0.1, 0.8), period=2.4),
                          dict(poly=[(60, 225), (228, 225), (228, 600), (30, 600)], cond='feather', rgb=(0.55, 0.2, 0.95), period=3.1),
                          dict(poly=[(298, 225), (476, 225), (476, 600), (298, 600)], cond='feather', rgb=(0.55, 0.2, 0.95), period=3.1)],
                   wrap_lin=True, step=6, length=56.0, foot=-16.0, tex_full=True, skulls=[], body=1.5, blade=0.75, metal=None, glass=None, black=True, rot=0,
                    src='build/fetish/up4.png', src_crop=(0, 0), src_scale=2.0, mask='references/fetish/outline.png',
                    relief=0.25, smooth=1.0, sdf_blur=0.8, geo_relief=0.3, grip=(780, 0, 1020), grip_x=(226, 314), keep_frac=0.002, mask_erode=1,
                    bladepoly=[(295, 149), (240, 149), (250, 78), (263, 10), (267, 10), (273, 34)]),
    # (Noah, Dec 15: "I already got you the wand reference models and effects I would want on them are shown in the reference images" - his
    # pictures #1-3; the drawn sparks, motes and glow left off the models: they are the effects) each wand turned round on the lathe from below
    # its head to its foot (the picture's front laid round, its mirror behind), the head - crystal, finial, star - flat on its outline
    'carianwand': dict(gem3d=(0.42, 0.02), wrap_lin=True, length=55.5, foot=-16.0, tex_full=True, skulls=[], body=1.6, blade=0.8, metal=None, glass=None, black=True, rot=0,
                    src='build/carianwand/up4.png', src_crop=(0, 0), src_scale=2.0, mask='references/carianwand/outline.png',
                    relief=0.35, smooth=1.0, sdf_blur=1.2, geo_relief=0.4, grip=(150, 0, 1235), grip_x=(0, 123), keep_frac=0.002, mask_erode=1,
                    bladepoly=[(100, 149), (24, 149), (11, 116), (10, 109), (32, 49), (57, 10), (61, 11), (86, 47), (106, 84), (112, 101), (111, 122)]),
    'catalystwand': dict(wrap_lin=True, length=26.0, foot=-7.5, tex_full=True, skulls=[], body=1.6, blade=0.8, metal=None, glass=None, black=True, rot=0,
                    src='build/catalystwand/up4.png', src_crop=(0, 0), src_scale=2.0, mask='references/catalystwand/outline.png',
                    relief=0.35, smooth=1.0, sdf_blur=1.2, geo_relief=0.4, grip=(45, 0, 1267), grip_x=(0, 332), keep_frac=0.002, mask_erode=1,
                    bladepoly=[(209, 44), (116, 44), (123, 34), (160, 9), (164, 9), (201, 33)]),
    'wanderstarwand': dict(gem3d=(0.34, 0.012, 'star'), grip_scale=0.72, grip_neck=(10.0, 0.3), defringe=10, star=((283, 292), [(0, 224), (45, 120), (90, 222), (135, 118), (180, 224), (225, 118), (270, 221), (315, 120)], 40, 380), star_holder_to=380, wrap_lin=True, length=77.0, foot=-20.0, tex_full=True, skulls=[], body=1.6, blade=0.8, metal=None, glass=None, black=True, rot=0,
                    src='build/wanderstarwand/up4.png', src_crop=(0, 0), src_scale=2.0, mask='references/wanderstarwand/outline.png',
                    relief=0.35, smooth=1.0, sdf_blur=1.2, geo_relief=0.4, grip=(96, 0, 1248), grip_x=(0, 141), keep_frac=0.002, mask_erode=1,
                    bladepoly=[(0, 0), (141, 0), (141, 95), (0, 95)]),   # (Dec 15, 20:57: the star alone - its holder below is the turned part)
    'sickle_dec8': dict(length=64.0, foot=-27.0, skulls=[(660, 178, 47), (647, 367, 32)], body=1.45, blade=0.8,
                    metal='weapons/daedric/daedricaxe.dds', glass='weapons/glass/glassgreatsword.dds')}
# (Dec 15, 23:52: "Make sure you're using the new models with the references I gave you recently") the Tablet's and the Dragon Priests'
# weapons from his pictures: their settings worked out by tools/refbuild.py (build/<key>/auto.json)
import json as _json
for _p in (pathlib.Path(__file__).resolve().parent.parent / 'build').glob('*/auto.json'):
    _k = _p.parent.name
    if _k not in W: W[_k] = {kk: (tuple(v) if isinstance(v, list) and kk in ('grip', 'grip_x', 'src_crop') else v) for kk, v in _json.loads(_p.read_text()).items()}
UP = 2          # the picture worked at twice its size (smoother outline)
STEP = 4        # the mesh's grid, in worked pixels


def rm1(img, xs, ys):
    """cv2.remap of a list of points, in pieces (it takes at most 32,767 at once)"""
    xs = np.asarray(xs, np.float32); ys = np.asarray(ys, np.float32); out = np.empty(len(xs), np.float32)
    for i in range(0, len(xs), 30000):
        out[i:i + 30000] = cv2.remap(np.asarray(img, np.float32), xs[None, i:i + 30000], ys[None, i:i + 30000], cv2.INTER_LINEAR)[0]
    return out


def grain(rel, size, crop=(700, 700, 512)):
    """a Skyrim texture's fine grain alone (its detail over its own blur), tiled to size: multiplies our colours"""
    from PIL import Image
    t = np.asarray(Image.open(VAN / rel).convert('L'), np.float32)
    x, y, n = crop; t = t[y:y + n, x:x + n]
    g = t / (cv2.GaussianBlur(t, (0, 0), 9) + 1.0)
    g = np.concatenate([g, g[:, ::-1]], 1); g = np.concatenate([g, g[::-1]], 0)      # (mirrored: tiles without seams)
    reps = (size[0] // g.shape[0] + 1, size[1] // g.shape[1] + 1)
    return np.clip(np.tile(g, reps)[:size[0], :size[1]], 0.78, 1.22)


def clean_edge(mask, big, k=25, tip=(66, 93), zone=130, sig=9.0):
    """the picture's hanging acid drops cut off the blade's edge, and its point brought to one sharp tip (no drop on it)"""
    r, g, b = big[..., 0], big[..., 1], big[..., 2]
    gr = ((g > r * 1.35) & (g > b * 1.2) & (g > 55)).astype(np.uint8)
    near = cv2.dilate(gr, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31))) > 0
    op = cv2.morphologyEx(mask, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    H, W = mask.shape; yy, xx = np.mgrid[0:H, 0:W]
    d = np.hypot(xx - tip[0], yy - tip[1])
    sm = (cv2.GaussianBlur(mask.astype(np.float32), (0, 0), sig) > 0.5).astype(np.uint8)
    out = np.where(near, sm & op | sm & (cv2.GaussianBlur(op.astype(np.float32), (0, 0), sig) > 0.5), mask).astype(np.uint8)
    out[d < zone] = op[d < zone]
    ring = (op > 0) & (d >= zone - 12) & (d < zone)
    ys, xs = np.where(ring)
    if len(xs):
        a = np.arctan2(ys - tip[1], xs - tip[0]); i, j = a.argmin(), a.argmax()
        tri = np.array([[tip[0], tip[1]], [xs[i], ys[i]], [xs[j], ys[j]]], np.int32)
        cv2.fillPoly(out, [tri], 1)
    n, lab, st, _ = cv2.connectedComponentsWithStats(out); out = (lab == 1 + st[1:, 4].argmax()).astype(np.uint8)
    return out


def sym_rows(img, spec, s):
    """(Noah, Dec 11: "make sure that the details and the design aren't smeared at all, and they're mirrored on each side of the blade so
    it's symmetrical") rows ya..yb of a picture (quarter-grid units; s pixels to a unit) straightened onto one upright axis - the
    picture's lean taken out, the axis through the (row, x) points given, ending upright - then its cleaner half mirrored onto the other"""
    ya, yb, axis_, keep = spec
    img = img.copy(); r0, r1 = int(round(ya * s)), int(round(yb * s)); ww = img.shape[1]
    A_ = np.array(axis_, float); ax = np.interp(np.arange(r0, r1) / s, A_[:, 0], A_[:, 1]) * s; c = A_[-1, 1] * s
    mx_, my_ = np.meshgrid(np.arange(ww, dtype=np.float32), np.arange(r0, r1, dtype=np.float32))
    mx_ = mx_ + (ax - c)[:, None].astype(np.float32)
    B = cv2.remap(img, mx_, my_, cv2.INTER_LANCZOS4 if img.ndim == 3 else cv2.INTER_LINEAR)
    ci = int(round(c)); half = min(ci, ww - ci - 1)
    if keep == 'right': B[:, ci - half:ci] = B[:, ci + 1:ci + half + 1][:, ::-1]
    else: B[:, ci + 1:ci + half + 1] = B[:, ci - half:ci][:, ::-1]
    img[r0:r1] = B
    return img


def build(key, picture, out):
    w = W[key]
    if w.get('sym') and not w.get('_sym'):   # (the full picture made symmetric once; every later read of it takes this copy)
        full_ = cv2.imread(str(ROOT / w['src'])).astype(np.float32)
        for spec_ in w['sym']: full_ = sym_rows(full_, spec_, 4.0)
        # (and the picture's white glare taken off: on the metal it turns back to the gold under it; inside the glowing stones and runes
        # it turns to their own cyan, so no white seam is left down their middles)
        bgr = full_; r_, g_, b_ = bgr[..., 2], bgr[..., 1], bgr[..., 0]
        cy = ((np.minimum(g_, b_) - r_) > 50) & (bgr.max(-1) > 110)
        cy[:, :int((394.5 - 17) * 4)] = False; cy[:, int((394.5 + 17) * 4):] = False   # (only the stones and the centre channel: never the sky)
        cyd = cv2.dilate(cy.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31))) > 0
        wht = np.clip((bgr.min(-1) - 165) / 45.0, 0, 1) * np.clip(1 - (bgr.max(-1) - bgr.min(-1) - 40) / 40.0, 0, 1)
        rows = np.zeros(wht.shape, bool)
        for spec_ in w['sym']: rows[int(spec_[0] * 4):int(spec_[1] * 4)] = True
        v = bgr.max(-1, keepdims=True)
        gold = v * np.array([0.42, 0.76, 0.98], np.float32); ice = v * np.array([1.0, 0.93, 0.55], np.float32)
        tgt = np.where(cyd[..., None], ice, gold); a_ = (wht * rows)[..., None]
        full_ = bgr * (1 - a_) + tgt * a_
        symp = (ROOT / w['src']).with_name('up_sym.png'); cv2.imwrite(str(symp), np.clip(full_, 0, 255).astype(np.uint8))
        w['src'] = str(symp.relative_to(ROOT)); w['_sym'] = True
    if w.get('src'):   # (the picture at 2x its own pixels, from its 4x upscale; turned so the handle hangs down)
        src = cv2.imread(str(ROOT / w['src']))[..., ::-1]
        big = cv2.resize(src, None, fx=w['src_scale'] / 4, fy=w['src_scale'] / 4, interpolation=cv2.INTER_AREA)
        big = np.ascontiguousarray(np.rot90(big, w['rot'])).astype(np.float32)
    else:
        pic = cv2.imread(str(picture))[..., ::-1]
        big = cv2.resize(pic, None, fx=UP, fy=UP, interpolation=cv2.INTER_CUBIC).astype(np.float32)
    if w.get('mask'):   # (Dec 13: a prepared outline of his picture, at its own size: cropped, scaled and turned as the picture is)
        mk_ = cv2.imread(str(ROOT / w['mask']), 0)
        cx0_, cy0_ = w['src_crop']; hs_, ws_ = src.shape[0] // 4, src.shape[1] // 4
        mk_ = mk_[cy0_:cy0_ + hs_, cx0_:cx0_ + ws_]
        if w.get('mask_erode'): mk_ = cv2.erode(mk_, np.ones((2 * w['mask_erode'] + 1,) * 2, np.uint8))   # (the picture's soft rim left off: no grey halo)
        mk_ = cv2.resize(mk_.astype(np.float32), (int(round(ws_ * w['src_scale'])), int(round(hs_ * w['src_scale']))), interpolation=cv2.INTER_LINEAR)
        mask = np.ascontiguousarray(np.rot90((mk_ > 127).astype(np.uint8), w['rot']))
        if w.get('star'):   # (Noah, Dec 15, 19:42: the star cut on its own eight points, not the glow round it - its glow is the effect's)
            (scx, scy), tips, rin, ycut = w['star']; f_ = w['src_scale'] / 4
            P_ = []
            for k_, (ang_, r_) in enumerate(tips):
                a0_ = np.radians(ang_); P_.append((scx + r_ * np.sin(a0_), scy - r_ * np.cos(a0_)))
                a1_ = np.radians(ang_ + 22.5); P_.append((scx + rin * np.sin(a1_), scy - rin * np.cos(a1_)))
            st_ = np.zeros(mask.shape, np.uint8); cv2.fillPoly(st_, [np.round(np.array(P_) * f_).astype(np.int32)], 1)
            mask = mask.copy(); yc_ = int(ycut * f_); mask[:yc_] = st_[:yc_]
            # (the holder just below it: the picture's grey backdrop and the star's soft glow round its claws cut away by colour)
            yc2_ = int(w['star_holder_to'] * f_)
            sat_ = big.max(-1) - big.min(-1); lum_ = big.mean(-1)
            bg_ = (sat_ < 72) & (lum_ > 88) & (lum_ < 168) & (big[..., 1] - big[..., 2] < 36)   # (the picture's warm grey backdrop)
            bg_[:yc_] = False; bg_[yc2_:] = False
            mask[bg_] = 0
            mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
            n_, lab_, st2_, _ = cv2.connectedComponentsWithStats(mask); mask = (lab_ == 1 + st2_[1:, 4].argmax()).astype(np.uint8)
        if w.get('defringe') and mask.shape == big.shape[:2]:   # (Noah, Dec 15, 19:42: "i can see the outline of the greay background around
            # the star it needs to be cut cleaner like the reference image") the picture's grey backdrop caught inside the outline's rim -
            # texels near the edge that are the backdrop's own colour (grey, unsaturated) - cut away, then the rim smoothed again
            bgc = np.median(big[mask == 0], axis=0)
            rim_ = (mask > 0) & (cv2.erode(mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * w['defringe'] + 1,) * 2)) == 0)
            sat_ = big.max(-1) - big.min(-1)
            bgl = (np.abs(big - bgc).max(-1) < 34) & (sat_ < 30)
            mask = mask.copy(); mask[rim_ & bgl] = 0
            mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
            print(key, 'defringe: cut', int((rim_ & bgl).sum()), 'backdrop texels off the rim')
    elif w.get('polys'):   # (traced by hand: the picture's quarter grid, x2 at the worked size)
        mask = np.zeros(big.shape[:2], np.uint8)
        for P_ in w['polys'] + [w['bladepoly']]: cv2.fillPoly(mask, [np.round(np.array(P_, float) * 2).astype(np.int32)], 1)
        for hx, hy, hr in w.get('holes', []): cv2.circle(mask, (int(hx * 2), int(hy * 2)), int(hr * 2), 0, -1)   # (the picture's open rings)
        if w.get('trim_cyan'):   # (the picture's glowing sky showing between the head's horns and hooks: cut away, but never the blade's
            # own glowing runes or its centre stone)
            y_end, keep_polys = w['trim_cyan']
            keep = np.zeros(mask.shape, np.uint8)
            for P_ in keep_polys: cv2.fillPoly(keep, [np.round(np.array(P_, float) * 2).astype(np.int32)], 1)
            bl_ = cv2.GaussianBlur(big, (0, 0), 1.5)
            sky = ((np.minimum(bl_[..., 1], bl_[..., 2]) - bl_[..., 0]) > 38).astype(np.uint8)
            sky[int(y_end * 2):] = 0
            sky = cv2.morphologyEx(sky, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
            mask[(sky > 0) & (keep == 0)] = 0
            mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    elif w.get('violet'):   # (the scythe's picture: its blade's edge drawn in violet flame - the blade is the metal and the flames' dense
        # core along it, the wisps and embers outside left off; the outline smoothed into clean curves)
        bb, gg_, rr_ = big[..., 2], big[..., 1], big[..., 0]
        mx_ = big.max(2); vio = (bb - gg_ > 28) & (rr_ - gg_ > 12)
        lit = (cv2.GaussianBlur(mx_, (0, 0), 1.2) > 20) & ~vio
        metal = cv2.morphologyEx(lit.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
        metal = cv2.morphologyEx(metal, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15)))
        n_, lab_, st_, _ = cv2.connectedComponentsWithStats(metal); metal = (lab_ == 1 + st_[1:, 4].argmax()).astype(np.uint8)
        core = vio & (cv2.GaussianBlur(mx_, (0, 0), 2) > 95)
        u = (metal | core).astype(np.uint8)
        u = cv2.morphologyEx(u, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (25, 25)))
        u = cv2.morphologyEx(u, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31))) | metal
        u = (cv2.GaussianBlur(u.astype(np.float32), (0, 0), 6) > 0.5).astype(np.uint8)
        from scipy.interpolate import splprep, splev
        def curve(P_, n=500):
            P_ = np.array(P_, float); tck, _ = splprep([P_[:, 0], P_[:, 1]], s=0, k=3); a_, b_ = splev(np.linspace(0, 1, n), tck)
            return np.stack([a_, b_], 1)
        T_ = curve(w['violet']['top']); E_ = curve(w['violet']['edge'])
        bl = np.zeros(u.shape, np.uint8); cv2.fillPoly(bl, [np.concatenate([T_, E_[::-1]]).astype(np.int32)], 1)
        u[:, :1050] = 0
        u = cv2.morphologyEx(bl | u, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
        w['_edge'] = E_
        n_, lab_, st_, _ = cv2.connectedComponentsWithStats(1 - u)
        for i in range(1, n_):
            if st_[i, 4] < 6000 and st_[i, 0] > 0 and st_[i, 1] > 0: u[lab_ == i] = 1
        mask = u
        w['_vio'] = np.clip(((bb - gg_) - 12) / 60.0, 0, 1) * np.clip((mx_ - 30) / 90.0, 0, 1)
    elif w.get('black'):   # (on black: the weapon where the picture has any light; the dark seams in it closed, its small dark gaps filled)
        mask = (cv2.GaussianBlur(big.max(2), (0, 0), 1.2) > 18).astype(np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
        n_, lab_, st_, _ = cv2.connectedComponentsWithStats(1 - mask)
        for i in range(1, n_):
            if st_[i, 4] < 3000 and st_[i, 0] > 0 and st_[i, 1] > 0: mask[lab_ == i] = 1
    else: mask = (cv2.GaussianBlur(big.min(2), (0, 0), 1.2) < 205).astype(np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(mask); mask = (lab == 1 + st[1:, 4].argmax()).astype(np.uint8)
    if w.get('sym'):
        n, lab, st, _ = cv2.connectedComponentsWithStats(mask); mask = (lab == 1 + st[1:, 4].argmax()).astype(np.uint8)
    if w.get('smooth'):   # (Noah, Dec 9: "it looks too rough. I need it to look smoother") the outline itself smoothed: no teeth or spikes
        mask = (cv2.GaussianBlur(mask.astype(np.float32), (0, 0), w['smooth']) > 0.5).astype(np.uint8)
        n, lab, st, _ = cv2.connectedComponentsWithStats(mask); mask = (lab == 1 + st[1:, 4].argmax()).astype(np.uint8)
    if w.get('clean_edge') is not None:   # (Noah, Dec 9, 19:47: "make the sickle blade a clean and sharp blade without the droplet parts on the model")
        mask = clean_edge(mask, big, **w['clean_edge'])
    ys, xs = np.where(mask); x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    k = w['length'] / (y1 - y0)                                     # units per worked pixel
    cx = np.median(xs[ys > y0 + 0.7 * (y1 - y0)])                    # the handle's axis
    full = mask.copy()
    gcut = None
    if w.get('grip'):   # (his pick "Round grip": the handle turned round on a lathe below; the flat cut-out stops at the ferrule)
        oc_ = w['src_crop'][1 if w.get('rot', 0) == 0 else 0]   # (rows: the picture's own rows when it stands as drawn, else its columns)
        gcut = int(round((w['grip'][0] - oc_) * w['src_scale']))
        gend = int(round((w['grip'][2] - oc_) * w['src_scale'])) if len(w['grip']) > 2 else None
        gx0, gx1 = [int(round(v * w['src_scale'])) for v in w.get('grip_x', (0, 1e5))]
        mask[gcut:gend, gx0:gx1] = 0
        n, lab, st, _ = cv2.connectedComponentsWithStats(mask)
        if gend is None: mask = (lab == 1 + st[1:, 4].argmax()).astype(np.uint8)
        else: mask = np.isin(lab, 1 + np.nonzero(st[1:, 4] > w.get('keep_frac', 0.02) * st[1:, 4].max())[0]).astype(np.uint8)   # (the pommel's spear head kept flat below it)
    sdf = cv2.distanceTransform(mask, cv2.DIST_L2, 5) - cv2.distanceTransform(1 - mask, cv2.DIST_L2, 5)
    sdf = cv2.GaussianBlur(sdf, (0, 0), w.get('sdf_blur', 1.0))
    # the blade: where the picture is green glass (the scythe: everything out past its head)
    r, g, b = big[..., 0], big[..., 1], big[..., 2]
    if w.get('bladepoly'):
        green = np.zeros(mask.shape, np.uint8); cv2.fillPoly(green, [np.round(np.array(w['bladepoly'], float) * 2).astype(np.int32)], 1)
        green = (cv2.GaussianBlur(green.astype(np.float32), (0, 0), 3) > 0.5).astype(np.float32) * mask
    elif w.get('violet'):
        green = np.zeros(mask.shape, np.float32); green[:, :w['violet']['blade_x']] = 1; green *= mask
    else:
        green = ((g > r * 1.35) & (g > b * 1.2) & (g > 55) & (mask > 0)).astype(np.uint8)
        green = cv2.morphologyEx(green, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (41, 41)))
        n, lab, st, _ = cv2.connectedComponentsWithStats(green); green = (lab == 1 + st[1:, 4].argmax()).astype(np.float32)
    wb = cv2.GaussianBlur(green, (0, 0), 14) / np.maximum(cv2.GaussianBlur(mask.astype(np.float32), (0, 0), 14), 0.05)   # (whole to the very rim and point)
    wb = np.clip(wb, 0, 1)
    # the height of one face over the picture
    d = np.maximum(sdf, 0) * k
    Rc = w['body']; zc = Rc * np.sqrt(np.clip(1 - (1 - np.minimum(d, Rc) / Rc) ** 2, 0, 1))
    zb = w['blade'] * (1 - np.exp(-d / 1.1))
    lum = cv2.GaussianBlur(big.max(2), (0, 0), 1.6)
    hp = (cv2.GaussianBlur(lum, (0, 0), 2.0) - cv2.GaussianBlur(lum, (0, 0), 11)) / 22.0
    relief = np.clip(hp, -1, 1) * w.get('relief', 0.20) * np.clip((d - 0.25) / 0.8, 0, 1) * (1 - 0.75 * wb)
    geo = w.get('geo_relief', 1.0)    # (his pick "Smooth shape, detail in texture": the designs in the normal map only, the shape smooth)
    Z = zc * (1 - wb) + zb * wb + relief * geo
    # (Noah, Dec 15: "all of the models need the 3D depth and details too" - his pick "Depth from picture", run with Depth Anything V2) the
    # fine depth of every carving, ridge, rune channel and skull read off his picture (tools/depthmap.py detail: in tiles, its slow rise
    # taken away), raised in the model itself - away from the very rim so the outline stays clean - and laid in the normal map too
    d3 = w.get('depth3d', 0.45)
    if d3 and os.environ.get('COA_NODEPTH') != '1':
        sys.path.insert(0, str(ROOT / 'tools')); import depthmap
        dd = depthmap.detail(np.ascontiguousarray(big.astype(np.uint8)), full, tile=518, overlap=140, sigma=14.0 * max(1.0, big.shape[0] / 2880.0))
        rim = np.clip((d - 0.15) / 0.6, 0, 1)
        add_ = dd * d3 * rim * (1 - 0.5 * wb)
        Z = Z + np.maximum(add_, -0.4 * Z)   # (a pit never sinks deeper than 40% of the face's own height: thin heads keep their body)
        relief = relief + dd * 0.18 * rim
        print('depth: raised', key, f'{d3:.2f} units')
    we = None
    if w.get('edge'):   # (Noah, Dec 11: "Make sure the blade parts come to an edge, including the wings on the javelin blade, so it doesn't look
        # dull or smooth. It needs to look sharp, like an actual blade") in these rows each face is a flat bevel rising straight from
        # the outline (both faces meeting there in one keen edge), up to a flat top: a ground edge, never a rounded one
        sl_, cap_, bands_ = w['edge']
        we = np.zeros(mask.shape, np.float32)
        for ya_, yb_ in bands_: we[int(ya_ * 2):int(yb_ * 2)] = 1
        we = cv2.GaussianBlur(we, (0, 0), 6)
        ze = np.minimum(d * sl_, cap_)
        Z = Z * (1 - we) + (ze + relief * geo) * we
    if w.get('domes'):   # (the skulls raised: a dome under each, in the picture's own skull)
        H_, W_ = mask.shape
        gy_, gx_ = np.mgrid[0:H_, 0:W_].astype(np.float32)
        for sx, sy, sr, sh in w['domes']:
            qx, qy = sx - w['src_crop'][0], sy - w['src_crop'][1]
            sc_ = w['src_scale']
            if w['rot'] == -1: px_, py_ = (big.shape[1] - 1) - qy * sc_, qx * sc_       # (turned a quarter clockwise)
            else: px_, py_ = qy * sc_, (big.shape[0] - 1) - qx * sc_
            rr = np.hypot(gx_ - px_, gy_ - py_) / (sr * sc_)
            dome = sh * np.sqrt(np.clip(1 - rr ** 2, 0, 1)) * (mask > 0)
            dg_ = max(geo, w.get('dome_geo', 0.0))   # (Dec 13: "the skull on the sword looks flat not 3D" - the dome in the shape even where the designs are texture only)
            Z = Z + dome * dg_; relief = relief + dome * 0.12 * (1 - dg_)
    if w.get('skullrelief'):   # (Dec 13: "the skull on the sword looks flat not 3D") the skull raised as an oval mound shaped by the
        # picture's own light: its brow, cheeks and snout stand out, its eye sockets and nose sink in (dark in the picture = deep)
        H_, W_ = mask.shape
        gy_, gx_ = np.mgrid[0:H_, 0:W_].astype(np.float32)
        lum = cv2.GaussianBlur(big.mean(-1), (0, 0), 4.0) / 255.0
        for sx, sy, rx, ry, sh in w['skullrelief']:
            qx, qy = sx - w['src_crop'][0], sy - w['src_crop'][1]
            sc_ = w['src_scale']
            if w['rot'] == -1: px_, py_, ax_, ay_ = (big.shape[1] - 1) - qy * sc_, qx * sc_, ry, rx
            else: px_, py_, ax_, ay_ = qy * sc_, (big.shape[0] - 1) - qx * sc_, ry, rx
            rr = np.hypot((gx_ - px_) / (ax_ * sc_), (gy_ - py_) / (ay_ * sc_))
            mound = np.clip(1 - rr ** 2, 0, 1) ** w.get('skullpow', 1.5)   # (a gentle rise from its rim: no steep wall for the picture to smear down)
            lit = np.clip((cv2.GaussianBlur(lum, (0, 0), 3.0) - 0.18) / 0.5, 0, 1)   # (Dec 15: "distorted" - the light's pits softened)
            Z = Z + sh * mound * (0.55 + 0.45 * lit) * (mask > 0)
    # the mesh: a grid over the shape, its rim pulled exactly onto the outline
    H, Wd = mask.shape
    STEP = w.get('step', 4)   # (Dec 15: the Fetish's wide feathers - a coarser grid keeps each shape under the game's 65,535 triangles)
    gy, gx = np.mgrid[max(0, y0 - 2 * STEP):min(H, y1 + 2 * STEP):STEP, max(0, x0 - 2 * STEP):min(Wd, x1 + 2 * STEP):STEP]
    s = sdf[gy, gx]
    inc = s > -STEP * 0.95
    gyy, gxx = np.gradient(sdf)
    px = gx.astype(np.float32).copy(); py = gy.astype(np.float32).copy()
    out_ = inc & (s < 0.6)
    for _ in range(3):                                              # (onto the zero line)
        sv = cv2.remap(sdf, px, py, cv2.INTER_LINEAR); ax = cv2.remap(gxx.astype(np.float32), px, py, cv2.INTER_LINEAR); ay = cv2.remap(gyy.astype(np.float32), px, py, cv2.INTER_LINEAR)
        l = np.maximum(np.hypot(ax, ay), 1e-3)
        px = np.where(out_, px - sv * ax / l, px); py = np.where(out_, py - sv * ay / l, py)
    zz = cv2.remap(Z.astype(np.float32), px, py, cv2.INTER_LINEAR); zz = np.where(out_, 0.0, zz)
    idx = -np.ones(inc.shape, int); idx[inc] = np.arange(inc.sum())
    q = inc[:-1, :-1] & inc[1:, :-1] & inc[:-1, 1:] & inc[1:, 1:] & (sdf[gy[:-1, :-1] + STEP // 2, gx[:-1, :-1] + STEP // 2] > -STEP * 0.35)
    a, b_, c, e = idx[:-1, :-1][q], idx[:-1, 1:][q], idx[1:, 1:][q], idx[1:, :-1][q]
    F = np.concatenate([np.stack([a, e, c], 1), np.stack([a, c, b_], 1)])
    # (the rim seen in the first turntable was saw-toothed: grid corners left standing inside the outline) every vertex on the
    # mesh's own open edge is pulled onto the outline and closed to the other face there
    E = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1)
    ue, cnt = np.unique(E, axis=0, return_counts=True); rim = np.unique(ue[cnt == 1])
    fx = px[inc].copy(); fy = py[inc].copy(); fz = zz[inc].copy()
    for _ in range(4):
        sv = rm1(sdf, fx[rim], fy[rim]); ax = rm1(gxx.astype(np.float32), fx[rim], fy[rim])
        ay = rm1(gyy.astype(np.float32), fx[rim], fy[rim]); l = np.maximum(np.hypot(ax, ay), 1e-3)
        fx[rim] -= sv * ax / l; fy[rim] -= sv * ay / l
    fz[rim] = 0.0
    X = (fx - cx) * k; Y = (y1 - fy) * k + w['foot']; Zv = fz
    pad = 8
    # (Noah, Dec 8, in game: "The models textures look stretched in between the faces of each side of the model") the picture
    # was laid straight through the body, so its rounded sides took a sliver of it pulled long. Each point now takes the picture
    # as far in from the outline as it lies ALONG the surface (the side's own arc), easing back to straight-through further in.
    dpx = np.maximum(rm1(sdf, fx, fy), 0); dU = dpx * k
    wbl = rm1(wb, fx, fy)
    arc_body = np.where(dU < Rc, Rc * np.arccos(np.clip(1 - dU / Rc, -1, 1)), dU + (np.pi / 2 - 1) * Rc * np.exp(-(dU - Rc) / (1.5 * Rc)))
    arc_blade = np.hypot(dU, w['blade'] * (1 - np.exp(-dU / 1.1)))
    arc_ = arc_body * (1 - wbl) + arc_blade * wbl
    if we is not None:   # (the bevel's own slope: the picture laid along it unstretched)
        sl_, cap_, _ = w['edge']; hy_ = np.hypot(1.0, sl_); dcap = cap_ / sl_
        arc_edge = np.where(dU < dcap, dU * hy_, dcap * hy_ + (dU - dcap))
        wev = rm1(we, fx, fy); arc_ = arc_ * (1 - wev) + arc_edge * wev
    extra = (arc_ - dU) / k                 # (worked pixels further in)
    gxv = rm1(gxx.astype(np.float32), fx, fy); gyv = rm1(gyy.astype(np.float32), fx, fy)
    gl = np.maximum(np.hypot(gxv, gyv), 1e-3)
    tx = fx + gxv / gl * extra; ty = fy + gyv / gl * extra
    U = (tx - (x0 - pad)) / (x1 - x0 + 2 * pad); Vv = (ty - (y0 - pad)) / (y1 - y0 + 2 * pad)
    nv = len(X)
    V = np.concatenate([np.stack([X, Y, Zv], 1), np.stack([X, Y, -Zv], 1)])
    UV = np.concatenate([np.stack([U, Vv], 1)] * 2)
    F = np.concatenate([F, F[:, ::-1] + nv])
    part = kitbash.renormal(dict(V=V, UV=UV, F=F, N=np.zeros_like(V)))
    # (in game the rim sparkled in teeth seen edge-on) each face keeps its own rim vertices (their texture runs mirrored), but the
    # two share one outward normal there
    nr = part['N'][rim] + part['N'][rim + nv]; nr /= np.maximum(np.linalg.norm(nr, axis=1, keepdims=True), 1e-6)
    part['N'][rim] = nr; part['N'][rim + nv] = nr
    # the colours: the picture, its white surround filled from its own rim, sharpened with Skyrim's grain
    OUT.mkdir(parents=True, exist_ok=True)
    crop = big[y0 - pad:y1 + pad, x0 - pad:x1 + pad]; cm = mask[y0 - pad:y1 + pad, x0 - pad:x1 + pad]; cw = wb[y0 - pad:y1 + pad, x0 - pad:x1 + pad]
    inner = cv2.erode(cm, np.ones((11, 11), np.uint8))
    fill = cv2.inpaint(np.clip(crop, 0, 255).astype(np.uint8), (1 - inner).astype(np.uint8), 5, cv2.INPAINT_TELEA).astype(np.float32)
    TH = 4096 if w.get('src') else 2048; TW = int(round(TH * crop.shape[1] / crop.shape[0] / 4)) * 4
    col = cv2.resize(fill, (TW, TH), interpolation=cv2.INTER_LANCZOS4); wbt = cv2.resize(cw, (TW, TH))[..., None]
    if w.get('tex_full'):   # (Noah, Dec 10: "The scythe model textures need to be much higher quality and fully filled") the colours from
        # the full 4x picture itself (the mesh works at half of it), its surround filled from its own rim at that size
        f_ = 4.0 / w['src_scale']
        srcF = np.ascontiguousarray(np.rot90(cv2.imread(str(ROOT / w['src']))[..., ::-1], w.get('rot', 0))).astype(np.float32)   # (turned as the worked picture is)
        Y0, Y1, X0, X1 = [int(round(v * f_)) for v in (y0 - pad, y1 + pad, x0 - pad, x1 + pad)]
        cropF = srcF[Y0:Y1, X0:X1]
        cmF = cv2.resize(cm.astype(np.uint8), (cropF.shape[1], cropF.shape[0]), interpolation=cv2.INTER_NEAREST)
        innerF = cv2.erode(cmF, np.ones((21, 21), np.uint8))
        fillF = cv2.inpaint(np.clip(cropF, 0, 255).astype(np.uint8), (1 - innerF).astype(np.uint8), 7, cv2.INPAINT_TELEA).astype(np.float32)
        col = cv2.resize(fillF, (TW, TH), interpolation=cv2.INTER_AREA)
        if w.get('violet'):   # (the picture's own flames: their measure at full size too)
            bbF, ggF, mxF = fillF[..., 2], fillF[..., 1], fillF.max(2)
            vF = np.clip(((bbF - ggF) - 12) / 60.0, 0, 1) * np.clip((mxF - 30) / 90.0, 0, 1)
            w['_vio'] = None; w['_vioF'] = cv2.resize(vF.astype(np.float32), (TW, TH), interpolation=cv2.INTER_AREA)
        lumF = cv2.resize(fillF.max(2), (TW, TH), interpolation=cv2.INTER_AREA)
        hpF = (cv2.GaussianBlur(lumF, (0, 0), 1.2) - cv2.GaussianBlur(lumF, (0, 0), 8)) / 22.0
        w['_relief_t'] = np.clip(hpF, -1, 1) * w.get('relief', 0.2) * cv2.resize(cm.astype(np.float32), (TW, TH))
    if w.get('metal'):
        gm = grain(w['metal'], (TH, TW))[..., None]; gg = grain(w['glass'], (TH, TW), (900, 300, 256))[..., None]
        col = col * ((gm ** 0.9) * 0.8 * (1 - wbt) + (gg ** 0.5) * wbt)   # (his note: "Darker, near black")
    else: gm = np.ones((TH, TW, 1), np.float32)
    if w.get('violet'):   # (the flames drawn on the blade painted out to its dark steel: the game lays real shadowflame on it)
        vio = w['_vioF'] if w.get('_vioF') is not None else cv2.resize(w['_vio'][y0 - pad:y1 + pad, x0 - pad:x1 + pad].astype(np.float32), (TW, TH))
        rng_ = np.random.default_rng(7)
        nz = cv2.GaussianBlur(rng_.standard_normal((TH, TW)).astype(np.float32), (0, 0), 1.2) * 9.0 + \
             cv2.GaussianBlur(rng_.standard_normal((TH, TW)).astype(np.float32), (0, 0), 6.0) * 10.0
        steel = (42.0 + nz)[..., None] * np.array([0.95, 0.93, 1.0])
        # (a sharp edge reads as one clean edge: a bright honed bevel along the cutting edge, narrowing to the tip)
        em = np.zeros((y1 - y0 + 2 * pad, x1 - x0 + 2 * pad), np.uint8)
        cv2.polylines(em, [(w['_edge'] - [x0 - pad, y0 - pad]).astype(np.int32)], False, 1, 1)
        ed = cv2.distanceTransform(1 - em, cv2.DIST_L2, 5)
        bev = np.clip(1 - ed / 9.0, 0, 1) ** 1.5
        bev = cv2.resize(bev.astype(np.float32), (TW, TH))[..., None]
        steel = steel * (1 - bev) + np.array([150.0, 148.0, 158.0]) * bev
        # (the drawn flames hide most of the blade: it is the dark steel through, out to the head; the picture's own steel from the
        # head in. Along its spine, as pictured, an engraved band: a groove and the picture's runes cut into it)
        hh_, ww_ = y1 - y0 + 2 * pad, x1 - x0 + 2 * pad
        ramp = np.clip((np.arange(ww_) + (x0 - pad) - 1000.0) / 120.0, 0, 1)[None, :].repeat(hh_, 0)
        T_ = np.array(w['violet']['top'], float)
        from scipy.interpolate import splprep, splev
        tck_, _ = splprep([T_[:, 0], T_[:, 1]], s=0, k=3); ta, tb = splev(np.linspace(0, 1, 600), tck_)
        tp = np.stack([ta, tb], 1) - [x0 - pad, y0 - pad]
        nrm_ = np.gradient(tp, axis=0); nrm_ = np.stack([-nrm_[:, 1], nrm_[:, 0]], 1); nrm_ /= np.linalg.norm(nrm_, axis=1, keepdims=True) + 1e-9
        if nrm_[300, 1] < 0: nrm_ = -nrm_   # (pointing into the blade)
        band = np.zeros((hh_, ww_), np.uint8)
        poly_ = np.concatenate([tp + nrm_ * 12, (tp + nrm_ * 52)[::-1]]).astype(np.int32)
        cv2.fillPoly(band, [poly_], 1)
        groove = np.zeros((hh_, ww_), np.uint8)
        cv2.polylines(groove, [(tp + nrm_ * 56).astype(np.int32)[60:]], False, 1, 2)
        src_c = big[y0 - pad:y1 + pad, x0 - pad:x1 + pad]
        xs_ = np.arange(ww_)[None, :] + (x0 - pad)
        rune = ((src_c.min(-1) > 100) & (src_c.max(-1) - src_c.min(-1) < 55) & (band > 0) & (xs_ > 420) & (xs_ < 1080)).astype(np.float32)
        rune = cv2.GaussianBlur(rune, (0, 0), 0.8)
        lineup = lambda A: cv2.resize(A.astype(np.float32), (TW, TH))
        ramp_t = lineup(ramp); band_t = lineup(band); gr_t = lineup(groove); ru_t = lineup(rune)
        vv = (1 - ramp_t)[..., None]
        steel = steel * (1 - 0.18 * band_t[..., None])                           # (the band sunk a shade)
        steel = steel * (1 - 0.55 * gr_t[..., None])                             # (its groove)
        steel = steel * (1 - ru_t[..., None]) + np.array([175.0, 168.0, 185.0]) * ru_t[..., None]   # (the runes, cut bright)
        w['_runes'] = ru_t
        # (the blade: the picture's own engraved steel in grey, no violet cast; where the flames covered it, the dark steel)
        lum_ = col.min(-1, keepdims=True) * 0.85
        grey = np.repeat(lum_, 3, -1) * np.array([0.97, 0.95, 1.0])
        bw = np.clip(wbt * 1.5, 0, 1)
        col = col * (1 - bw) + (grey * (1 - vv) + steel * vv) * bw
        w['_viot'] = vio
    col = np.clip(col, 0, 255).astype(np.uint8)
    tex = OUT / f'{key}_d.png'; cv2.imwrite(str(tex), col[..., ::-1])
    part.update(tex=np.array([str(tex), '']), tint=(1.0, 1.0, 1.0), glow=0.0, name='Body')
    P = [part]
    for sx, sy, sw in w['skulls']:
        ux = (sx * UP - cx) * k; uy = (y1 - sy * UP) * k + w['foot']; sc = sw * UP * k / 12.4
        zf = float(cv2.remap(Z.astype(np.float32), np.float32([[sx * UP]]), np.float32([[sy * UP]]), cv2.INTER_LINEAR)[0, 0])
        P += kitbash.skull((ux, uy + 0.1 * sc * 12, zf - 0.075 * sc * 9), sc, (0.12, 0.15, 0.135))
    wbv = rm1(wb, fx, fy); dv = np.maximum(rm1(sdf, fx, fy), 0) * k
    # (in game the rim sparkled in white teeth: the body's whole rounded height was in the normal map too, a cliff at the outline)
    # the map carries only the fine designs; the body's shape is in its mesh
    hcrop = (relief * (mask > 0))[y0 - pad:y1 + pad, x0 - pad:x1 + pad]
    if gcut is not None:   # the round grip: its outline read row by row off the picture's handle, smoothed round, turned on a lathe
        import flasks as fl_
        rows = np.arange(gcut - 6, min((gend + 6) if gend is not None else y1 + 1, full.shape[0]))
        cen, rad = [], []
        for wy in rows:
            c_ = np.nonzero(full[wy, gx0:gx1])[0] + gx0
            if len(c_) < 3: cen.append(np.nan); rad.append(0.0); continue
            cen.append((c_[0] + c_[-1]) / 2); rad.append((c_[-1] - c_[0]) / 2)
        cen = np.array(cen, float); rad = np.array(rad, float)
        ok = ~np.isnan(cen); cen[~ok] = np.interp(np.nonzero(~ok)[0], np.nonzero(ok)[0], cen[ok])
        from scipy.ndimage import median_filter, gaussian_filter1d; rad = gaussian_filter1d(median_filter(rad, 9), 4.0)
        cax = float(np.median(cen))
        Yv = (y1 - rows) * k + w['foot']
        print('grip: from', round(Yv[-1], 1), 'to', round(Yv[0], 1))
        # (every third row; at the scythe's 2x source every sixth: a Skyrim shape holds at most 65,535 triangles - Dec 10, the grip
        # turned on twice the rows overran it and the whole scythe went unseen in game)
        st = 3 * int(round(w.get('src_scale', 1.0)))
        pick = list(range(len(rows) - 1, -1, -st)) + ([0] if (len(rows) - 1) % st else [])
        gs_ = w.get('grip_scale', 1.0)   # (Dec 13: "the handle on the greatsword looks too thick in my players hand" - the turned grip slimmer than the picture's)
        def neck_(y):   # (Noah, Dec 15, 21:33: the Wandering Star "too thick especially right under the star, it needs to blend better")
            if not w.get('grip_neck'): return 1.0
            L_, mf_ = w['grip_neck']; t_ = np.clip((y - (Yv[0] - L_)) / L_, 0, 1); t_ = t_ * t_ * (3 - 2 * t_)
            return 1.0 - (1.0 - mf_) * t_
        prof = [(Yv[-1], 0.0)] + [(Yv[i], max(rad[i], 2.0) * k * gs_ * neck_(Yv[i])) for i in pick] + [(Yv[0] + 0.01, 0.0)]
        Vg, Ng, UVg, Fg = fl_.lathe(prof, 72)
        Vg = Vg + [(cax - cx) * k, 0, 0]
        UVg = np.stack([UVg[:, 0], (Yv[0] - Vg[:, 1]) / (Yv[0] - Yv[-1])], 1)
        # its texture: the picture's handle laid round it (each row its own width: the front as pictured, the back its mirror)
        TWg, THg = (2048, 4096) if w.get('tex_full') else (1024, 2048)
        th = np.linspace(0, 2 * np.pi, TWg, endpoint=False)
        ri = np.interp(np.linspace(0, len(rows) - 1, THg), np.arange(len(rows)), rad)
        ci = np.interp(np.linspace(0, len(rows) - 1, THg), np.arange(len(rows)), np.full(len(rows), cax))
        wyi = np.linspace(rows[0], rows[-1], THg)
        rin_ = 0.93 if w.get('mask_erode') else 1.0   # (Dec 13: the picture's soft rim kept off the grip's sides)
        # (Noah, Dec 15: "the back of it looks smeared. It needs to be properly mirrored on the other half ... Make sure you don't smear any
        # textures") round the lathe the picture's columns run evenly with the angle (a triangle wave: the front as pictured, the back its
        # mirror), not by its projection - cos() held the picture's two edge columns over a wide arc at each side, a smeared band
        wav_ = np.cos(th) if not w.get('wrap_lin') else 0.25 * np.cos(th) + 0.75 * (2.0 * np.abs(((th / np.pi) % 2.0) - 1.0) - 1.0)
        mx = (ci[:, None] + ri[:, None] * rin_ * wav_[None, :]).astype(np.float32); my = np.repeat(wyi[:, None], TWg, 1).astype(np.float32)
        if w.get('tex_full'):   # (the full 4x picture: twice the worked size)
            f_ = 4.0 / w['src_scale']
            srcF_ = np.ascontiguousarray(np.rot90(cv2.imread(str(ROOT / w['src']))[..., ::-1], w.get('rot', 0))).astype(np.float32)
            gtex = cv2.remap(srcF_, (mx + 0.5) * f_ - 0.5, (my + 0.5) * f_ - 0.5, cv2.INTER_CUBIC)
        else: gtex = cv2.remap(np.clip(big, 0, 255).astype(np.float32), mx, my, cv2.INTER_LINEAR)
        if w.get('straps'):   # (Noah, Dec 13: the picture's leather straps "Hang down the shaft": each laid flat against the turned shaft,
            # hanging from where it is tied, on the front and (mirrored) on the back - cut from the full picture with its outline)
            pic4 = cv2.imread(str(ROOT / w['straps_src']))[..., ::-1].astype(np.float32)
            rb4 = cv2.imread(str(ROOT / w['straps_alpha']), 0).astype(np.float32) / 255.0
            rb4 = cv2.resize(rb4, (pic4.shape[1], pic4.shape[0]), interpolation=cv2.INTER_LINEAR)
            sc_ = w['src_scale']
            for (sx0, sx1, sy0, sy1) in w['straps']:
                xc_ = (sx0 + sx1) / 2.0
                for th0 in (np.pi / 2 + 0.45, 3 * np.pi / 2 - 0.45):
                    # gtex row i <-> worked row wyi[i] (= picture x * sc); column j <-> angle th[j] round the shaft
                    py = (wyi / sc_ - xc_) + sy0                               # (down the shaft = down the strap)
                    rows_ = np.nonzero((py >= sy0) & (py <= sy1))[0]
                    if not len(rows_): continue
                    dth = (th[None, :] - th0 + np.pi) % (2 * np.pi) - np.pi
                    px = xc_ + dth * (ri[rows_][:, None] / sc_)                # (arc length on the shaft = the strap's width)
                    pyy = np.repeat(py[rows_][:, None], TWg, 1)
                    mxs, mys = (px * 4.0).astype(np.float32), (pyy * 4.0).astype(np.float32)
                    colr = cv2.remap(pic4, mxs, mys, cv2.INTER_CUBIC)
                    al = cv2.remap(rb4, mxs, mys, cv2.INTER_LINEAR)
                    al = al * ((px >= sx0) & (px <= sx1))
                    al = np.clip((al - 0.35) / 0.3, 0, 1)[..., None]
                    gtex[rows_] = gtex[rows_] * (1 - al) + colr * al
        gtex = np.clip(gtex, 0, 255).astype(np.uint8)
        gpath = OUT / f'{key}_grip_d.png'; cv2.imwrite(str(gpath), gtex[..., ::-1])
        lg = cv2.GaussianBlur(gtex.max(2).astype(np.float32), (0, 0), 1.4)
        ghp = (cv2.GaussianBlur(lg, (0, 0), 1.5) - cv2.GaussianBlur(lg, (0, 0), 9)) / 22.0
        if w.get('spikes'):   # (the pommel's spikes, as pictured: cones out round its widest ring, a little down - a lathe can't turn them)
            lo = len(rows) - int(len(rows) * 0.12)
            ib = lo + int(np.argmax(rad[lo:]))
            ry, rr = Yv[ib], rad[ib] * k
            n_s, L_s, R_s = w['spikes']
            cv_, cn_, cf_, cu_ = [], [], [], []
            seg = 12
            for j in range(n_s):
                a = 2 * np.pi * j / n_s + np.pi / 4
                d_ = np.array([np.cos(a), -0.35, np.sin(a)]); d_ /= np.linalg.norm(d_)
                base = np.array([(cax - cx) * k + np.cos(a) * rr * 0.85, ry, np.sin(a) * rr * 0.85])
                u_ = np.cross(d_, [0, 1, 0]); u_ /= np.linalg.norm(u_); v_ = np.cross(d_, u_)
                o = sum(len(x) for x in cv_)
                ring = [base + (u_ * np.cos(t) + v_ * np.sin(t)) * R_s for t in np.linspace(0, 2 * np.pi, seg, endpoint=False)]
                tip = base + d_ * L_s
                Vs = np.array(ring + [tip]); Ns = np.array([(r_ - base) / R_s * 0.8 + d_ * 0.2 for r_ in ring] + [d_])
                Fs = [(o + i, o + (i + 1) % seg, o + seg) for i in range(seg)]
                cv_.append(Vs); cn_.append(Ns); cf_ += Fs; cu_.append(np.tile([[0.5, (ib - 0) / max(1, len(rows) - 1)]], (seg + 1, 1)))
            Vg = np.concatenate([Vg] + cv_); Ng = np.concatenate([Ng] + cn_)
            UVg = np.concatenate([UVg] + cu_); Fg = np.concatenate([np.asarray(Fg), np.asarray(cf_) + len(Vg) - sum(len(x) for x in cv_)])
        P.append(dict(V=Vg, N=Ng, UV=UVg, F=np.asarray(Fg), tex=np.array([str(gpath), '']), tint=(1.0, 1.0, 1.0), glow=0.0, name='Grip',
                      gtex=gtex, gheight=np.clip(ghp, -1, 1) * 0.3))
    np.savez(out, n=len(P), **{f'{kk}{i}': np.array(p[kk]) for i, p in enumerate(P) for kk in ('V', 'N', 'UV', 'F')},
             **{f'tex{i}': np.array(p['tex'][:2]) for i, p in enumerate(P)}, **{f'tint{i}': np.array(p.get('tint', (1, 1, 1))) for i, p in enumerate(P)},
             **{f'glow{i}': np.array(p.get('glow', 0.0)) for i, p in enumerate(P)})
    print(key, len(V), 'vertices', len(F), 'triangles', np.round(V.min(0), 1), np.round(V.max(0), 1), 'texture', col.shape)
    def tf(ox, oy):   # (a point of the original picture to the model: X across, Y up, as the mesh)
        if w.get('src'):
            qx, qy = (ox - w['src_crop'][0]) * w['src_scale'], (oy - w['src_crop'][1]) * w['src_scale']
            wx, wy = ((big.shape[1] - 1) - qy, qx) if w['rot'] == -1 else (qy, (big.shape[0] - 1) - qx)
        else: wx, wy = ox * UP, oy * UP
        return (wx - cx) * k, (y1 - wy) * k + w['foot']
    bline = None
    if w.get('violet'):   # (the blade's outline in the model's frame, with its outward normals: the shadowflame runs along it)
        cs, _ = cv2.findContours(mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        c_ = max(cs, key=len)[:, 0, :].astype(np.float32)
        c_ = cv2.GaussianBlur(c_[None], (1, 0), 3)[0] if False else c_
        sel = c_[:, 0] < w['violet']['blade_x'] + 40
        # (the run of the contour that is the blade: rolled so it starts outside it)
        st0 = int(np.argmin(sel)); c_ = np.roll(c_, -st0, 0); sel = np.roll(sel, -st0)
        idx_ = np.nonzero(sel)[0]; c_ = c_[idx_[0]:idx_[-1] + 1][::3]
        tg = np.gradient(c_, axis=0); tg /= np.linalg.norm(tg, axis=1, keepdims=True) + 1e-9
        nrm2 = np.stack([tg[:, 1], -tg[:, 0]], 1)
        probe = c_ + nrm2 * 4
        inside = mask[np.clip(probe[:, 1].astype(int), 0, mask.shape[0] - 1), np.clip(probe[:, 0].astype(int), 0, mask.shape[1] - 1)] > 0
        nrm2[inside] *= -1
        bline = dict(P=np.stack([(c_[:, 0] - cx) * k, (y1 - c_[:, 1]) * k + w['foot']], 1), N=np.stack([nrm2[:, 0], -nrm2[:, 1]], 1),
                     tip=np.array([(w['violet']['top'][0][0] - cx) * k, (y1 - w['violet']['top'][0][1]) * k + w['foot']]))
    height = cv2.resize(hcrop.astype(np.float32), (TW, TH)) if w.get('_relief_t') is None else w['_relief_t']
    return dict(tf=tf, P=P, col=col, bline=bline, height_full=height, wbt=wbt[..., 0], height=cv2.resize(hcrop.astype(np.float32), (TW, TH)), grain=gm[..., 0], X=X, Y=Y, Z=Zv, wb=wbv, d=dv, F0=F[:len(F) // 2], UV0=np.stack([U, Vv], 1))


def emitter_lines(key, V, UV, bmask, gl, rootn, zr=None, nhot=90, sx=1.0, step=2.6, F=None):
    """(Noah, Dec 14, 19:17: the effect "3D and come from the weapon's blade. But not hard attached") the places a weapon's particles
    are born (src/WeaponFx.cpp EmitTick): empty nodes on the model - EME_ along its blade's two edges and point, EMC_ in the texels its
    glow map lights (cracks, runes, eyes, gems). V the kit frame (across, through, up); zr: only these heights (e.g. a javelin's head
    and butt). Also saved for the board's preview (tools/emitpreview.py) in the picture's own frame."""
    import tempfile
    nv = len(V)
    keep = (lambda z: any(a <= z <= b for a, b in zr)) if zr else (lambda z: True)
    L = []; n_e = 0
    if F is not None:   # the blade's own outline: the edges its faces use once, points kept about a step apart along it
        Fs = F[bmask[F].all(1)]
        E = np.sort(np.concatenate([Fs[:, [0, 1]], Fs[:, [1, 2]], Fs[:, [2, 0]]]), 1)
        u, c = np.unique(E, axis=0, return_counts=True)
        rim = np.unique(u[c == 1])
        rim = rim[[keep(V[i, 2]) for i in rim]]
        rng0 = np.random.default_rng(7); rng0.shuffle(rim)
        pts = []
        for i in rim:
            if all(abs(V[i, 0] - V[j, 0]) + abs(V[i, 2] - V[j, 2]) > step for j in pts): pts.append(i)
        for i in pts: L.append(f'node EME_{n_e:03d} {rootn} {V[i, 0]:.3f} 0.000 {V[i, 2]:.3f}'); n_e += 1
    else:
      yb = V[bmask, 2]; y0, y1 = yb.min(), yb.max()
      for yc in np.arange(y0 + 1.5, y1 - 0.5, step):
        if not keep(yc): continue
        sel = bmask & (np.abs(V[:, 2] - yc) < step / 2)
        if sel.sum() < 2: continue
        xs = V[sel, 0]
        for xv in (xs.min(), xs.max()):
            L.append(f'node EME_{n_e:03d} {rootn} {xv:.3f} 0.000 {yc:.3f}'); n_e += 1
    kept = []
    if gl is not None and nhot:
        uu = np.clip((UV[:, 0] * (gl.shape[1] - 1)).round().astype(int), 0, gl.shape[1] - 1)
        vv = np.clip((UV[:, 1] * (gl.shape[0] - 1)).round().astype(int), 0, gl.shape[0] - 1)
        hot = np.where((gl[vv, uu] > 0.5) & np.array([keep(z) for z in V[:, 2]]))[0]
        rng_ = np.random.default_rng(1214); rng_.shuffle(hot)
        for i in hot:
            if all(np.linalg.norm(V[i] - V[j]) > 2.2 for j in kept[-400:]): kept.append(i)
            if len(kept) >= nhot: break
        for k, i in enumerate(kept): L.append(f'node EMC_{k:03d} {rootn} {V[i, 0]:.3f} {V[i, 1]:.3f} {V[i, 2]:.3f}')
    print(key, 'emitters:', n_e, 'edge,', len(kept), 'glowing')
    rows = [[0 if l.split()[1].startswith('EME') else 1, float(l.split()[3]) * sx, float(l.split()[4]), float(l.split()[5])] for l in L]
    np.save(pathlib.Path(tempfile.gettempdir()) / f'{key}_emitters.npy', np.array(rows))
    return L


def game(key, picture):
    """(his approval, Dec 8: "Approved, put it in game ... Looks very well done") the approved model as the game's: its colour,
    normal and shine maps, the blade's glow, the skulls in dark metal - and the acid as the blade's own surface (his pick "On the
    blade itself"): the blade's very triangles again, a hair above them, in flowing liquid acid, more of the blade each tier"""
    import shutil, tempfile
    import priestweapons as pw, gauntlet as g, acidlook2
    from throwdagger import Mesh, height_to_normal
    from PIL import Image
    B = build(key, picture, pathlib.Path(tempfile.gettempdir()) / f'{key}_outline.npz')
    g.TEXDIR = ROOT / 'assets' / 'fx' / 'Textures' / 'CurseOfAlduin' / 'ref'; g.TEXREL = 'CurseOfAlduin\\ref\\'
    pw.MESHDIR = ROOT / 'assets' / 'fx' / 'Meshes' / 'CurseOfAlduin' / 'ref'
    kit = lambda A: np.stack([A[:, 0], A[:, 2], A[:, 1]], 1)        # (the kit's frame: across, through, up)
    M = Mesh(); body = B['P'][0]
    # (in game the rim showed gaps like teeth: one shape holds 65,535 triangles at most, and the body's 78,004 were cut off) the
    # two faces are a shape each
    nv = len(body['V']) // 2; nf = len(body['F']) // 2
    # (Noah, Dec 8: "make it easy to use Skyrims effects") the green blade is a shape of its own, so the game can lay Skyrim's own
    # effect shaders on the blade alone (src/Gun.cpp SickleLook)
    isb = (np.r_[B['wb'], B['wb']][body['F']].mean(1) > 0.5)
    def group(name, mat, sel):
        F = body['F'][sel]; ids = np.unique(F); re = -np.ones(len(body['V']), int); re[ids] = np.arange(len(ids))
        M.add(name, mat, kit(body['V'][ids]), kit(body['N'][ids]), body['UV'][ids], re[F])
    front = np.arange(len(body['F'])) < nf
    group(f'{key}_front', 'm0', front & ~isb); group(f'{key}_back', 'm2', ~front & ~isb); group(f'{key}_blade', 'm3', isb)
    grip = None
    for i, sk in enumerate(B['P'][1:]):
        if sk.get('name') == 'Grip': grip = sk; M.add(f'{key}_grip', 'm4', kit(sk['V']), kit(sk['N']), sk['UV'], sk['F']); continue
        M.add(f'{key}_skull{i}', 'm1', kit(sk['V']), kit(sk['N']), sk['UV'], sk['F'])
    TH, TW = 2048, 1024
    rs = lambda A, i=cv2.INTER_AREA: cv2.resize(A, (TW, TH), interpolation=i)
    col = rs(B['col']).astype(np.float32); wbt = rs(B['wbt']); hgt = rs(B['height']); gr = rs(B['grain'])
    nrm = height_to_normal(hgt * 110 + (gr - 1) * 5 * (1 - wbt), 1.0)
    # (Dec 7: "the handle and designs shouldnt be shiny but the blade of the weapons should be shiny")
    spec = 30 + 225 * np.clip(wbt * 1.2, 0, 1) + 40 * (1 - wbt) * np.clip(col.mean(-1) / 90, 0, 1)
    D = g.save(col, f'{key}_0_d.dds'); Nn = g.save(np.dstack([nrm, np.clip(spec, 0, 255)]), f'{key}_0_n.dds', True)
    f = col / 255.0; bright = np.clip((f.max(-1) - f.min(-1) - 0.25) / 0.35, 0, 1) * np.clip((f.max(-1) - 0.25) / 0.3, 0, 1)
    G = g.save(col * bright[..., None], f'{key}_0_g.dds')
    mats = {'m0': f'diffuse={D} normal={Nn} spec=1.6 gloss=90 alpha=0 doublesided=0 glow={G} emit=0.15,1.0,0.3 emitmult=1.2'}
    # the skulls: Skyrim's own skull, its texture darkened to the head's metal (made on his PC from his game's files, not committed)
    sk = np.asarray(Image.open(VAN / 'actors/skeleton/skeleton.dds').convert('RGB').resize((1024, 1024)), np.float32)
    skn = np.asarray(Image.open(VAN / 'actors/skeleton/skeleton_n.dds').convert('RGBA').resize((1024, 1024)), np.float32)
    skn[..., 3] = 70
    SD = g.save(sk * [0.16, 0.20, 0.18], f'{key}_1_d.dds'); SN = g.save(skn, f'{key}_1_n.dds', True)
    mats['m1'] = f'diffuse={SD} normal={SN} spec=0.8 gloss=60 alpha=0 doublesided=0'
    mats['m2'] = mats['m0']; mats['m3'] = mats['m0']
    if grip is not None:   # (the round grip: the picture's handle laid round it; matte - "the handle ... shouldnt be shiny")
        gt = grip['gtex'].astype(np.float32); gn = height_to_normal(cv2.resize(grip['gheight'], (gt.shape[1], gt.shape[0])) * 110, 1.0)
        GD = g.save(gt, f'{key}_grip_d.dds'); GN = g.save(np.dstack([gn, np.full(gt.shape[:2], 40.0)]), f'{key}_grip_n.dds', True)
        mats['m4'] = f'diffuse={GD} normal={GN} spec=0.5 gloss=30 alpha=0 doublesided=0'
    for m in ('m0', 'm1', 'm2', 'm3', 'm4'): pw.ROUGH.pop(m, None)
    # (Dec 8, in game: Skyrim's effect shaders laid by the game reached the whole body - "attach to" places only their particles; the
    # membrane covers the actor) the tier layers are the blade's own triangles again, a hair above them, in Skyrim's own effect
    # textures: the enchantment glow (EnchGreenFXShader's own fill, Effects\EnchFlameProject01.dds) and the poison mist
    # (ChaurusPoisonFXShader's own fill, Effects\CloudTileFrostSmall.dds), flowing along the blade. The game shows each from its
    # tier (src/Gun.cpp SickleLook): they can never leave the blade's shape
    Vb = kit(body['V']); Nb = kit(body['N']); Fb = body['F'][isb]; used = np.unique(Fb)
    re_ = -np.ones(len(Vb), int); re_[used] = np.arange(len(used)); TT = re_[Fb]
    P = Vb[used]; Nv = Nb[used] / (np.linalg.norm(Nb[used], axis=1, keepdims=True) + 1e-9)
    span = float(np.ptp(P, axis=0).max())
    fx = pw.Fx()
    # (Noah, Dec 14, 19:17: "not directly attached and painted over the model") the glow and mist shells are gone: the blade's edges
    # and its lit glass are emitters now, shedding acid motes and vapour into the world by tier (src/WeaponFx.cpp)
    bm_ = np.zeros(len(body['V']), bool); bm_[np.unique(body['F'][isb])] = True
    fx.L += emitter_lines(key, Vb, body['UV'], bm_, bright, ''.join(w.capitalize() for w in key.split('_')), F=body['F'][:nf])
    # (Noah, Dec 9: the drips "Yes, and falling") the picture's acid drops hang modelled on the edge; from the drip points along it a
    # drop swells, lets go and falls away (a crisp green glass drop, 8 frames)
    if W[key].get('drips'):
        H_, W_ = 128, 128
        fr = []
        for i in range(8):
            t_ = i / 7.0
            yy, xx = np.mgrid[0:H_, 0:W_].astype(np.float32); cxp = W_ / 2
            r = 7 + 5 * min(1, t_ * 2.2)
            cy = 18 + (0 if t_ < 0.45 else (t_ - 0.45) ** 1.6 * 240)
            neck = (t_ < 0.5) * np.clip(1 - np.abs(xx - cxp) / (3 + 4 * (0.5 - t_)), 0, 1) * (yy < cy) * (yy > 4)
            dd = np.hypot((xx - cxp) / r, (yy - cy) / (r * (1.25 if t_ > 0.45 else 1.0)))
            body = np.clip((1 - dd) * 6, 0, 1)
            rim = np.exp(-((dd - 0.85) / 0.08) ** 2) * (dd < 1.05)
            hi = np.exp(-(((xx - cxp + r * 0.35) / 2.2) ** 2 + ((yy - cy + r * 0.4) / 2.6) ** 2))
            fade = 1.0 if t_ < 0.75 else (1 - (t_ - 0.75) / 0.25)
            a = np.clip(np.maximum(body * 0.45 + rim * 0.9 + hi, neck * 0.6), 0, 1) * fade
            fr.append(np.dstack([a * 120, a * 255, a * 60]))
        sheet = np.concatenate(fr, 1)
        DT = g.save(sheet, f'{key}_drip.dds')
        for i, (ox, oy, ph) in enumerate(W[key]['drips']):
            X_, Y_ = B['tf'](ox, oy)
            at = kit(np.array([[X_, Y_ - 2.4, 0.0]]))[0]
            fx.card(f'{key}_drip{i}', DT, at, 2.6, '0.6,1,0.3,1', 1.4, flip=(8, 1, 5, ph))
    pw.finish(M, key, mats, fx.L, 'WeaponSword')   # (Dec 14, K11: swung as a sword now - its sheath the sword's, or a draw left it at the hip)
    MD = ROOT / 'assets' / 'fx' / 'Meshes' / 'CurseOfAlduin'
    shutil.copyfile(MD / 'ref' / f'{key}.nif', MD / 'classweap' / f'{key}.nif')     # (the file the game holds: src/Classes.cpp OurLook)
    # (Dec 8: the acid film and its drop are gone - "the dripping effect on the weapon tip doesn't look right"; the blade's look is
    # Skyrim's own effect shaders now, laid on the blade's shape by the game)


def game_scythe(key='greatscythe'):
    """(Noah, Dec 10: the Alchemist's wonder - a great Shadowflame scythe, from his ElevenLabs picture) the model as the game's: its
    colours at 4K, the engravings in its normal map, its violet emblems glowing; and the shadowflame (rule 1: "The scythe's shadowflame
    burns along the edges of the blade"): Skyrim's own scrolling fire (Effects\\fxfirescrolltilegrey.dds) in violet on a ribbon laid
    out from the blade's own outline in its plane, tapering to nothing at the tip - never a sheet hung beside it"""
    import tempfile
    import priestweapons as pw, gauntlet as g
    from throwdagger import Mesh, height_to_normal
    B = build(key, None, pathlib.Path(tempfile.gettempdir()) / f'{key}_outline.npz')
    g.TEXDIR = ROOT / 'assets' / 'fx' / 'Textures' / 'CurseOfAlduin' / 'alchemist'; g.TEXREL = 'CurseOfAlduin\\alchemist\\'
    pw.MESHDIR = ROOT / 'assets' / 'fx' / 'Meshes' / 'CurseOfAlduin' / 'alchemist'
    kit = lambda A: np.stack([A[:, 0], A[:, 2], A[:, 1]], 1)
    M = Mesh(); body = B['P'][0]
    nv = len(body['V']) // 2; nf = len(body['F']) // 2
    isb = (np.r_[B['wb'], B['wb']][body['F']].mean(1) > 0.5)
    def group(name, mat, sel):
        F = body['F'][sel]; ids = np.unique(F); re = -np.ones(len(body['V']), int); re[ids] = np.arange(len(ids))
        M.add(name, mat, kit(body['V'][ids]), kit(body['N'][ids]), body['UV'][ids], re[F])
    front = np.arange(len(body['F'])) < nf
    group(f'{key}_front', 'm0', front & ~isb); group(f'{key}_back', 'm0', ~front & ~isb)
    group(f'{key}_bladef', 'm3', front & isb); group(f'{key}_bladeb', 'm3', ~front & isb)
    grip = B['P'][1]
    M.add(f'{key}_grip', 'm4', kit(grip['V']), kit(grip['N']), grip['UV'], grip['F'])
    TH, TW = 4096, 2048
    rs = lambda A, i=cv2.INTER_AREA: cv2.resize(A, (TW, TH), interpolation=i)
    col = rs(B['col']).astype(np.float32); wbt = rs(B['wbt']); hgt = rs(B['height_full'])
    nrm = height_to_normal(hgt * 110, 1.0)
    # (Noah, Dec 10, 15:48: "Make only the blade and metal parts shiny the rest should be Matt looking finish") the blade and the grey
    # steel and iron shine; the brown wood and leather of the shaft are matte
    sat = (col.max(-1) - col.min(-1)); warm = np.clip((col[..., 0] - col[..., 2] - 6) / 18.0, 0, 1)
    metal = np.clip(1 - sat / 45.0, 0, 1) * (1 - warm) * np.clip((col.mean(-1) - 25) / 40.0, 0, 1)
    spec = 18 + 230 * np.clip(np.maximum(wbt * 1.2, metal), 0, 1)
    D = g.save(col, f'{key}_d.dds'); Nn = g.save(np.dstack([nrm, np.clip(spec, 0, 255)]), f'{key}_n.dds', True)
    f = col / 255.0
    vio = np.clip(((f[..., 2] - f[..., 1]) - 0.10) / 0.25, 0, 1) * np.clip((f.max(-1) - 0.25) / 0.3, 0, 1)
    G = g.save(col * vio[..., None], f'{key}_g.dds')
    # (Noah, Dec 10: "fully filled not invisible parts") every face drawn from both sides
    mats = {'m0': f'diffuse={D} normal={Nn} spec=1.8 gloss=100 alpha=0 doublesided=1 glow={G} emit=0.6,0.3,1.0 emitmult=1.4'}
    mats['m3'] = f'diffuse={D} normal={Nn} spec=2.6 gloss=160 alpha=0 doublesided=1 glow={G} emit=0.6,0.3,1.0 emitmult=1.4'
    gt = grip['gtex'].astype(np.float32); gn = height_to_normal(cv2.resize(grip['gheight'], (gt.shape[1], gt.shape[0])) * 110, 1.0)
    gsat = gt.max(-1) - gt.min(-1); gwarm = np.clip((gt[..., 0] - gt[..., 2] - 6) / 18.0, 0, 1)
    gmetal = np.clip(1 - gsat / 45.0, 0, 1) * (1 - gwarm) * np.clip((gt.mean(-1) - 25) / 40.0, 0, 1)
    GD = g.save(gt, f'{key}_grip_d.dds'); GN = g.save(np.dstack([gn, 15 + 220 * gmetal]), f'{key}_grip_n.dds', True)
    mats['m4'] = f'diffuse={GD} normal={GN} spec=1.6 gloss=90 alpha=0 doublesided=1'   # (its iron rings and pommel shine, the wood and leather matte)
    for m in mats: pw.ROUGH.pop(m, None)
    fx = pw.Fx()
    bl = B['bline']; P2, N2 = bl['P'], bl['N']
    seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P2, axis=0), axis=1))]
    dtip = np.linalg.norm(P2 - bl['tip'], axis=1)
    width = 2.6 * np.clip(dtip / 14.0, 0, 1) ** 0.8                     # (tapering to nothing at the tip: it comes to a point)
    inner = np.c_[P2[:, 0] - N2[:, 0] * 0.25, P2[:, 1] - N2[:, 1] * 0.25, np.zeros(len(P2))]
    outer = np.c_[P2[:, 0] + N2[:, 0] * width, P2[:, 1] + N2[:, 1] * width, np.zeros(len(P2))]
    Vr = np.concatenate([inner, outer]); n_ = len(P2)
    UVr = np.concatenate([np.c_[seg / 9.0, np.zeros(n_)], np.c_[seg / 9.0, np.ones(n_)]])
    Nr = np.tile([[0, 0, 1.0]], (2 * n_, 1))
    Fr = [(i, i + 1, n_ + i + 1) for i in range(n_ - 1)] + [(i, n_ + i + 1, n_ + i) for i in range(n_ - 1)]
    al = np.r_[np.clip(width / 2.6, 0, 1), np.zeros(n_)]               # (bright at the steel, gone at the flames' tips)
    # (Noah, Dec 10, 20:35: "make the shadow flames engulf the blade instead of around the edges. It should look like the whole blade
    # is on fire with shadow flame blades") the fire over the whole blade, both faces, and tall tongues off its whole outline - in the
    # blade's plane and standing out of it, so it burns seen from any side; fading where the blade meets the head, a point at its tip
    width = 9.0 * np.clip(dtip / 22.0, 0, 1) ** 0.8
    wav = 1.0 + 0.35 * np.sin(seg / 3.1) + 0.2 * np.sin(seg / 1.3 + 1.0)            # (tongues of different heights)
    width = width * wav
    jun = np.clip(np.minimum(np.arange(n_), n_ - 1 - np.arange(n_)) / 12.0, 0, 1)   # (gone at the open ends, by the head)
    # (Noah, Dec 10, 21:22: "Make the flames on the scythe blade move toward the tip of the blade instead of against the grain") the
    # fire's rising axis (the texture's v, scrolled) laid along the blade toward its tip: on the outline by the distance round it to
    # the tip, on the faces along the line from the blade's root to its tip
    ti = int(np.argmin(dtip)); along = seg[-1] - np.abs(seg - seg[ti])
    UVr = np.concatenate([np.c_[np.zeros(n_), along / 9.0], np.c_[np.ones(n_), along / 9.0]])
    outer = np.c_[P2[:, 0] + N2[:, 0] * width, P2[:, 1] + N2[:, 1] * width, np.zeros(n_)]
    Vr = np.concatenate([inner, outer])
    al = np.r_[jun * 0.95, np.zeros(n_)]
    fx.mesh(f'{key}_shadowflame tex=Effects\\fxfirescrolltilegrey.dds color=0.62,0.22,1.0,1 scale=1.8 blend=add vscroll=-1.1',
            kit(Vr), kit(Nr), UVr, Fr, alpha=al)
    for sgn in (-1, 1):   # (standing out of the blade's plane, both sides: flames seen edge-on)
        fin = np.c_[P2[:, 0] + N2[:, 0] * width * 0.4, P2[:, 1] + N2[:, 1] * width * 0.4, np.full(n_, sgn * 1.0) * width * 0.55]
        root = np.c_[P2[:, 0], P2[:, 1], np.full(n_, sgn * 0.8)]
        fx.mesh(f'{key}_shadowfin{"ab"[sgn > 0]} tex=Effects\\fxfirescrolltilegrey.dds color=0.62,0.22,1.0,1 scale=1.5 blend=add vscroll=-1.3',
                kit(np.concatenate([root, fin])), kit(np.tile([[0, 0, sgn * 1.0]], (2 * n_, 1))), UVr, Fr, alpha=np.r_[jun * 0.8, np.zeros(n_)])
    # the faces: the blade's whole surface burning - Skyrim's scrolling fire laid over both faces just off the steel
    from matplotlib.path import Path as _Path
    from scipy.spatial import Delaunay
    poly = _Path(P2)
    lo, hi = P2.min(0), P2.max(0)
    gx, gy = np.meshgrid(np.arange(lo[0], hi[0], 1.6), np.arange(lo[1], hi[1], 1.6))
    pts = np.c_[gx.ravel(), gy.ravel()]
    pts = np.concatenate([P2, pts[poly.contains_points(pts, radius=-0.8)]])
    tri = Delaunay(pts)
    cen = pts[tri.simplices].mean(1)
    keep = tri.simplices[poly.contains_points(cen)]
    from scipy.spatial import cKDTree
    dd, ii = cKDTree(P2).query(pts)
    fa = jun[ii] * np.clip(0.55 + 0.45 * np.clip(dd / 6.0, 0, 1), 0, 1) * 0.8       # (strongest in the blade's middle, its root fading)
    root0 = (P2[0] + P2[-1]) / 2.0; dir0 = bl['tip'] - root0; dir0 = dir0 / np.linalg.norm(dir0); side0 = np.array([-dir0[1], dir0[0]])
    for sgn in (-1, 1):
        Vf = np.c_[pts, np.full(len(pts), sgn * (W[key]['blade'] + 0.5))]
        Ff = [tuple(t) if sgn > 0 else (t[0], t[2], t[1]) for t in keep]
        fx.mesh(f'{key}_shadowface{"ab"[sgn > 0]} tex=Effects\\fxfirescrolltilegrey.dds color=0.62,0.22,1.0,1 scale=1.4 blend=add vscroll=-1.0',
                kit(Vf), kit(np.tile([[0, 0, sgn * 1.0]], (len(pts), 1))), np.c_[(pts - root0) @ side0 / 14.0, (pts - root0) @ dir0 / 14.0], Ff, alpha=fa)
    pw.finish(M, key, mats, fx.L, 'WeaponBack')
    Vb = kit(body['V']); Nb = kit(body['N']); span = float(np.ptp(Vb, axis=0).max())
    print('game:', key)


def _texel(img, UV):
    """img sampled (bilinear) at each UV"""
    H, Wd = img.shape[:2]
    x = np.clip(UV[:, 0] * (Wd - 1), 0, Wd - 1.001); y = np.clip(UV[:, 1] * (H - 1), 0, H - 1.001)
    x0, y0 = x.astype(int), y.astype(int); fx_, fy_ = x - x0, y - y0
    return (img[y0, x0] * (1 - fx_) * (1 - fy_) + img[y0, x0 + 1] * fx_ * (1 - fy_) + img[y0 + 1, x0] * (1 - fx_) * fy_ + img[y0 + 1, x0 + 1] * fx_ * fy_)


# (Noah, Dec 16, 14:20: Eclipse, Mistblade, Grief Blade - "I want them to be apart of the model in runes or cracks instead of an outside
# animation", "Whatever fits each picture"; the Dragon Slayer - "Runes need to glow") what lights up is read from the picture's own marks:
#   runes   the dark engraved glyphs down the blade's middle (the Mistblade; the Grief Blade with its red lines too)
#   veins   the pale frost cracks over the head and down the shaft (Eclipse)
#   katana  the gold runes down the blade lit; the fire flowing along the tempered edge (the flow layer only, never a painted stripe)
GLOWMODE = {'dragonslayer': 'katana', 'mistblade': 'runes', 'griefblade': 'runes', 'eclipse': 'veins',
            # (Dec 18, his "Inside glow missing" on reel 1 of the effects remake: the cracks, runes and glyphs of the ones that had none lit -
            # each mode tried on his picture first: the ice's rime cracks, the glyphs down a fuller, the green runes by their colour, the
            # carved runes of a head or shaft)
            'glacier': 'veins:0.12', 'lanternwick': 'veins:0.12', 'windcutter': 'runes', 'sacrifice': 'runes',
            'keyhammer': 'hue:0.3,1,0.6', 'sealbreaker': 'hue:0.3,1,0.3', 'nightcaller': 'carve:0.16', 'rapier': 'carve:0.14', 'arcanemaul': 'hue:0.25,0.55,1', 'fushammer': 'carve:0.22'}


def glow_mode(key, f, wbt=None):
    """(vio, flowmask or None) for a GLOWMODE weapon: f its colour 0..1 (RGB), wbt its blade weight (None on the turned grip)"""
    mode = GLOWMODE[key]; H_, W_ = f.shape[:2]; lum = f.mean(-1).astype(np.float32)
    mode, _, arg = mode.partition(':')
    if mode in ('hue', 'carve'):   # (Dec 18) by colour, or the carved grooves, on the blade/head and the turned shaft alike
        if mode == 'hue':
            c = f - f.mean(-1, keepdims=True); t = np.array([float(v) for v in arg.split(',')], np.float32); t = t - t.mean(); t /= np.linalg.norm(t)
            m = np.clip(((c * t).sum(-1) - 0.05) / 0.08, 0, 1) * np.clip((f.max(-1) - 0.22) / 0.2, 0, 1)
        else:
            k = max(5, int(round(max(H_, W_) / 90))) | 1
            bh = cv2.morphologyEx(lum, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))) - lum
            m = np.clip((bh - float(arg)) / 0.08, 0, 1)
            if wbt is not None: m = m * (wbt > 0.5)
        m = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 0.6)
        return m, cv2.GaussianBlur(m, (0, 0), 1.5) * 0.7
    if wbt is None:   # (the turned shaft: only Eclipse's cracks run down it)
        if mode != 'veins': return np.zeros((H_, W_), np.float32), None
        reg = np.ones((H_, W_), bool)
    else:
        reg = wbt > 0.5
        wd = reg.sum(1); med = np.median(wd[wd > 0]) if (wd > 0).any() else 0
        reg &= (wd < 1.6 * med)[:, None]   # (the blade's own rows - the guard and the head's wings left out)
    # each row's span across the blade: u 0..1 from its left side to its right
    xs = np.arange(W_)[None, :].astype(np.float32)
    lo = np.where(reg.any(1), reg.argmax(1), 0).astype(np.float32)[:, None]
    hi = np.where(reg.any(1), W_ - 1 - reg[:, ::-1].argmax(1), 0).astype(np.float32)[:, None]
    u = np.clip((xs - lo) / np.maximum(hi - lo, 1), 0, 1)
    k = max(5, int(round(W_ / 90))) | 1
    if mode == 'runes':
        bh = cv2.morphologyEx(lum, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))) - lum
        m = np.clip((bh - 0.09) / 0.08, 0, 1) * reg * ((u > 0.36) & (u < 0.64))   # (only the glyphs in the fuller down its middle)
        if False:   # (its red lines drawn glowing down the blade)
            m = np.maximum(m, np.clip(((f[..., 0] - f[..., 1]) - 0.20) / 0.2, 0, 1) * np.clip((f[..., 0] - 0.35) / 0.2, 0, 1) * cv2.erode(reg.astype(np.uint8), np.ones((5, 5), np.uint8)))
        m = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 0.6)
        return m, cv2.GaussianBlur(m, (0, 0), 1.5) * 0.7   # (the light flowing through the glyphs only, never washed over the blade)
    if mode == 'veins':
        th = lum - cv2.morphologyEx(lum, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
        cool = (f[..., 2] >= f[..., 0] - 0.03)   # (the white-blue cracks, not the gold)
        inner = cv2.erode(reg.astype(np.uint8), np.ones((9, 9), np.uint8)).astype(bool) if wbt is not None else ((u > 0.12) & (u < 0.88))
        t0 = (float(arg) if arg else 0.06) if wbt is not None else 0.13   # (the turned shaft: only its clearest cracks - its wrap's own highlights left dark)
        m = np.clip((th - t0) / 0.08, 0, 1) * cool * inner
        m = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 0.6)
        return m, cv2.GaussianBlur(m, (0, 0), 1.5) * 0.7
    # katana: the gold glyphs; the edge - the brighter, tempered side of each row - a band flowing with fire
    runes = np.clip((f[..., 0] - 0.5) / 0.2, 0, 1) * np.clip(((f[..., 0] - f[..., 2]) - 0.22) / 0.15, 0, 1) * reg
    l_side = np.where(reg & (u < 0.25), lum, 0).sum() / max(1, (reg & (u < 0.25)).sum())
    r_side = np.where(reg & (u > 0.75), lum, 0).sum() / max(1, (reg & (u > 0.75)).sum())
    ue = u if l_side > r_side else 1 - u   # (0 at the edge)
    rows = np.arange(H_, dtype=np.float32)[:, None]; r_ = np.where(reg.any(1))[0]
    alongt = np.clip((rows - r_.min()) / max(1, r_.max() - r_.min()), 0, 1) if len(r_) else rows * 0
    band = (np.clip(1 - ue / 0.42, 0, 1) ** 1.3) * reg * np.clip(alongt / 0.02, 0, 1)   # (guard to point, the whole edge)
    return cv2.GaussianBlur(runes.astype(np.float32), (0, 0), 0.6), cv2.GaussianBlur(band.astype(np.float32), (0, 0), 1.5)


LIVE_GAIN = {'bane': 0.55, 'wanderstarwand': 0.6, 'whisperedge': 0.5, 'bonegreatblade': 1.35, 'necroscythe': 1.2}


def live_layers(key, name, body, kit, vio, col, glow, emit, ball, tag='', extra=(), flowmask=None):
    """(Noah, Dec 15, 19:06: "Some of the reference images contain magical looks or effects those should be the visual effects for the
    weapon instead of painted on the models like the Catylist wand liquid should be animated inside of the glass orb not painted on the
    model") the light his picture draws, laid on the model as moving effect layers a hair above its own surface:
      <root>_glow  the glowing cracks, runes, eyes and gems themselves, breathing (their light eases up and down, each weapon its own beat)
      <root>_flow  light flowing through them toward the tip - Skyrim's own fire scroll for the ember ones, its frost-cloud tile in the
                   weapon's colour for the rest - only where they glow (each vertex's own glow)
    the Catalyst Wand's ball instead: the brews swirling inside the glass (Flpswirl0/1, turning round the ball's middle, coloured by the
    game with the brew it will pour - src/WonderProps.inl) and fine sparks racing round it while it casts (Flpcast)"""
    import priestweapons as pw, gauntlet as g
    V, N, UV, F = body['V'], body['N'], body['UV'], np.asarray(body['F'])
    Nn = N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-9)
    fx = pw.Fx(); root = ''.join(w.capitalize() for w in name.split('_'))
    import tempfile as _tf   # (for the board's preview, tools/livepreview.py: the same masks)
    np.save(pathlib.Path(_tf.gettempdir()) / f'{key}{tag}_vio.npy', vio.astype(np.float16))
    if ball is not None: return []   # (the Catalyst's ball is its lathe-turned part: catalyst_ball)
    span = float(np.ptp(V, axis=0).max())
    lift = 0.0006 * span + 0.006
    def shell(sname, opts, sel_v, uvf, alpha):
        Fs = F[sel_v[F].any(1)]
        ids = np.unique(Fs); re_ = -np.ones(len(V), int); re_[ids] = np.arange(len(ids))
        P = V[ids] + Nn[ids] * lift
        fx.mesh(f'{sname} {opts}', kit(P), kit(Nn[ids]), uvf(ids), re_[Fs], alpha[ids])
        return len(Fs)
    if ball is not None:
        bv = _texel(ball, UV)
        sel = bv > 0.25
        K = kit(V)
        c = K[sel][:, [0, 2]]; cen = (c.min(0) + c.max(0)) / 2; R = float(np.linalg.norm(c - cen, axis=1).max())
        rel = K[:, [0, 2]] - cen; ang = np.arctan2(rel[:, 1], rel[:, 0]) / (2 * np.pi); rr = np.linalg.norm(rel, axis=1) / R
        Fs = F[sel[F].all(1)]
        n_ = 0
        for sname, tex_, twist, us, vs, sc, a0, extra in (('Flpswirl0', 'Effects\\swirltile.dds', 1.0, 2.6, 4.0, 1.6, 0.95, 1.0),
                                                           ('Flpswirl1', 'Effects\\swirltile.dds', -1.4, -3.4, 5.5, 1.4, 0.85, 2.0),
                                                           ('Flpcast', 'Effects\\fxglowysparksmoving.dds', 2.0, 0.6, 1.1, 2.2, 0.95, 3.0)):
            # (each triangle its own corners, so the turn's seam - where the angle wraps - never smears across one)
            Vl, Nl, UVl, Al, Fl = [], [], [], [], []
            for t in Fs:
                u = ang[t] * 2 + twist * rr[t]
                if u.max() - u.min() > 1.0: u = np.where(u < u.mean(), u + 2, u)
                for k_, i in enumerate(t):
                    Vl.append(V[i] + Nn[i] * lift * extra); Nl.append(Nn[i]); UVl.append((u[k_], rr[i])); Al.append(float(np.clip(bv[i], 0, 1)) * a0)
                Fl.append((len(Vl) - 3, len(Vl) - 2, len(Vl) - 1))
            fx.mesh(f'{sname} tex={tex_} color=1,0.45,0.1,1 scale={sc} blend=add falloff=0 single=0 uscroll={us} vscroll={vs}',
                    kit(np.array(Vl)), kit(np.array(Nl)), np.array(UVl), Fl, Al)
            n_ += len(Fl)
        print(key, 'ball: centre', cen.round(2), 'radius %.2f' % R, n_, 'triangles of swirl and sparks')
        return fx.L
    gv = _texel(vio, UV)
    gsoft = _texel(cv2.GaussianBlur(vio, (0, 0), 6.0), UV)
    seed = sum(map(ord, key))
    period = 1.8 + (seed % 9) * 0.15
    M_ = g.save(col * vio[..., None], f'{name}{tag}_live.dds')
    gn_ = LIVE_GAIN.get(key, 1.0)
    for i_, (rgb_, msk_, per_) in enumerate(extra):   # (Noah, Dec 15, 20:57, the Fetish: "make the skull eyes pulse dark purple and make the
        # feathers and tip pulse purple as well") each its own region of the picture, breathing violet on its own beat
        T_ = g.save(np.clip(msk_[..., None] * np.array(rgb_) * 255, 0, 255), f'{name}{tag}_pulse{i_}.dds')
        gp_ = _texel(msk_, UV)
        shell(f'{root}{tag}_pulse{i_}', f'tex={T_} color=1,1,1,1 scale=1.0 blend=add single=0 pulse={per_:.2f},0.05,1.6', gp_ > 0.04, lambda ids: UV[ids], np.ones(len(V)))
    n1 = shell(f'{root}{tag}_glow', f'tex={M_} color=1,1,1,1 scale=1.0 blend=add single=0 pulse={period:.2f},{0.35 * gn_:.2f},{(1.45 if glow == "ember" else 2.1) * gn_:.2f}',
               gv > 0.05, lambda ids: UV[ids], np.ones(len(V)))
    K = kit(V)
    flowuv = lambda ids: np.stack([K[ids, 0] * 0.09, K[ids, 2] * 0.045], 1)
    a = np.clip(gsoft * 1.6, 0, 1) * 0.85 * min(1.0, gn_)
    if flowmask is not None: a = np.clip(_texel(flowmask, UV) * 1.2, 0, 1)   # (the katana: the fire on its edge, not its runes)
    if glow == 'ember':
        opts = 'tex=Effects\\FXFireScrollTileGrey.dds palette=Effects\\Gradients\\GradFireStream02.dds color=1,1,1,1 scale=1.3 blend=add single=0 vscroll=-1.6'
    else:
        # (Noah, Dec 15, 19:40: "alduins bane looks the best out of all of them. the other ones its way to hard to see the animated
        # effects") the rest flow the Bane's way too - Skyrim's own fire scroll licking through them - in each weapon's own colour
        opts = f'tex=Effects\\FXFireScrollTileGrey.dds color={emit},1 scale=2.6 blend=add single=0 vscroll=-1.6'
    n2 = shell(f'{root}{tag}_flow', opts, a > 0.05, flowuv, a)
    print(key, tag, 'live layers:', n1, 'glow +', n2, 'flow triangles')
    return fx.L


EXT_SLOW = 1.7


def ext_textures():
    """our own tiles for the effects round a weapon (procedural - nothing of Skyrim's copied), drawn crisp at full size (Noah, Dec 15,
    20:20: "no blurry effects they need to be clear 4k textures particles and lighting"): every one 1024 across and up to 4096 along,
    its detail drawn at the texel - fine filaments, hard little sparks - never a soft blob blown up.
      tongues  separate flame tongues up the tile, torn and streaked with fine filaments (grey = heat, for Skyrim's fire gradient)
      wisps    separate curls of smoke made of fine strands
      rings    thin bright rings across the tile, broken into runic dashes, with a faint haze each side
      sparks   hard pin-points of light, each with a short tail, scattered (they slide along the tile)"""
    import gauntlet as g, math
    rng = np.random.default_rng(41)
    def noise(H, Wd, gy, gx):   # tileable value noise: a random grid gy x gx, smoothly enlarged and wrapped
        n = rng.random((gy, gx)).astype(np.float32)
        n = np.vstack([n, n[:1]]); n = np.hstack([n, n[:, :1]])
        return cv2.resize(n, (Wd + Wd // gx, H + H // gy), interpolation=cv2.INTER_CUBIC)[:H, :Wd]
    def fbm(H, Wd, gy, gx, oct_=6, gain=0.55):
        out = np.zeros((H, Wd), np.float32); a = 1.0; tot = 0.0
        for o in range(oct_):
            out += a * noise(H, Wd, gy << o, gx << o); tot += a; a *= gain
        return out / tot
    # (Noah, Dec 18, ~11:30: the outside effects "Too soft / blurry ... Want a different approach" - his pick "Bring back the shaped ones",
    # textured from Skyrim's own fire, smoke and mist, upscaled and sharpened) each fire, smoke or mist tile keeps its own shape (the tongue,
    # the strand and its gap - drawn below) as an envelope, and its inside detail is Skyrim's own: fxfirescrolltile02 for fire, cloudtile for
    # smoke, fxfog01tile for mist and steam - each Real-ESRGAN x4 and sharpened (build/skytex, from his game's archives, never committed)
    SKYT = {}
    def skyd(A, src, keep=0.2):
        if src not in SKYT:
            f_ = ROOT / 'build' / 'skytex' / f'{src}.png'
            SKYT[src] = cv2.imread(str(f_), 0).astype(np.float32) / 255.0 if f_.exists() else None
        T_ = SKYT[src]
        if T_ is None: return A
        Hh, Ww = A.shape
        t_ = cv2.resize(T_, (Ww, int(round(T_.shape[0] * Ww / T_.shape[1]))), interpolation=cv2.INTER_AREA)
        # (read down the tile with a slow sideways drift, periodic over the whole tile: no seam, and no two repeats alike - no visible loop)
        th_ = t_.shape[0]; yy_ = np.arange(Hh, dtype=np.float32)
        off_ = (0.37 * Ww * np.sin(2 * np.pi * yy_ / Hh) + 0.21 * Ww * np.sin(4 * np.pi * yy_ / Hh + 1.3))
        mx_ = ((np.arange(Ww, dtype=np.float32)[None, :] + off_[:, None]) % Ww).astype(np.float32)
        my_ = np.repeat((yy_ % th_)[:, None], Ww, 1).astype(np.float32)
        col_ = cv2.remap(t_, mx_, my_, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
        D = np.clip((col_ - 0.08) / 0.62, 0, 1)
        E = cv2.GaussianBlur(A.astype(np.float32), (0, 0), max(2.0, Ww / 180.0)); E = E / max(1e-3, float(E.max()))
        return np.clip(E ** 0.85 * (0.1 + 1.25 * D) * (1 - keep) + A * keep, 0, 1)
    H, Wd = 4096, 1024
    y, x = np.mgrid[0:H, 0:Wd].astype(np.float32); u = x / Wd
    # tongues
    warp = (fbm(H, Wd, 8, 2) - 0.5) * 0.22
    fil = fbm(H, Wd, 6, 48, 4, 0.5)                                   # (filaments: fine across, long along)
    fil = np.clip((fil - 0.35) * 2.4, 0, 1)
    T = np.zeros((H, Wd), np.float32)
    for c0 in (0.0, 0.5):
        v = ((y / H - c0) % 1.0) / 0.42
        half = 0.40 * np.clip(v, 0, 1) ** 0.6
        d = np.abs(u - 0.5 + warp * (1 - 0.5 * np.clip(v, 0, 1))) / (half + 1e-4)
        base_ = 1 - np.clip((v - 0.72) / 0.28, 0, 1); base_ = base_ * base_ * (3 - 2 * base_)
        core = np.clip(1 - d, 0, 1)
        T = np.maximum(T, np.where(v <= 1.0, core ** 0.9 * np.clip(v * 3, 0, 1) * base_ * (0.45 + 0.75 * fil) * (0.7 + 0.3 * core), 0))
    T = skyd(T, 'fire', 0.15)
    tongues = g.save(np.dstack([np.clip(T, 0, 1) * 255] * 3 + [np.clip(T * 1.5, 0, 1) * 255]), 'ext_tongues.dds', True)
    # wisps
    strands = fbm(H, Wd, 4, 64, 4, 0.5); strands = np.clip((strands - 0.42) * 3.0, 0, 1) ** 1.4
    curl = (fbm(H, Wd, 6, 3) - 0.5) * 0.3
    Wp = np.zeros((H, Wd), np.float32)
    for c0 in (0.0, 0.5):
        v = ((y / H - c0) % 1.0)
        env = np.exp(-(((u - 0.5 + curl) / 0.30) ** 2 + ((v - 0.25) / 0.19) ** 2) * 1.6)
        Wp = np.maximum(Wp, env * (0.25 + 0.95 * strands))
    Wp = np.clip((Wp - 0.06) * 1.35, 0, 1)
    Wp = skyd(Wp, 'cloud')
    wisps = g.save(np.dstack([np.full((H, Wd), 255.0)] * 3 + [Wp * 255]), 'ext_wisps.dds', True)
    # rings (2048 along: four rings)
    Hr = 2048; yr = np.mgrid[0:Hr, 0:Wd][0].astype(np.float32)
    ph = (yr / Hr * 4) % 1.0
    dash = np.clip((noise(Hr, Wd, 4, 24) - 0.3) * 4, 0, 1)
    ring = np.exp(-((ph - 0.5) / 0.008) ** 2) * (0.55 + 0.45 * dash) + np.exp(-((ph - 0.5) / 0.04) ** 2) * 0.18
    rings = g.save(np.dstack([np.full((Hr, Wd), 255.0)] * 3 + [np.clip(ring, 0, 1) * 255]), 'ext_rings.dds', True)
    # sparks (2048 along u, 512 across): hard points, tails trailing behind their travel (toward -u)
    Hs, Ws = 256, 1024   # (seen on a weapon a sixth of a tile is a few units: each spark must stay a few texels wide there)
    S = np.zeros((Hs, Ws), np.float32)
    for _ in range(140):
        cx_, cy_ = rng.uniform(0, Ws), rng.uniform(0, Hs); r_ = rng.uniform(2.0, 4.5); br = rng.uniform(0.6, 1.0); tl = rng.uniform(20, 70)
        x0, x1 = int(cx_ - tl - 12), int(cx_ + 14); y0, y1 = int(cy_ - 14), int(cy_ + 15)
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        dd = np.sqrt((xx - cx_) ** 2 + (yy - cy_) ** 2)
        dot = np.clip(1.6 - dd / r_, 0, 1) ** 1.5 + 0.35 * np.exp(-dd ** 2 / (2 * (r_ * 2.2) ** 2))   # (a hard core, a thin halo)
        tail = np.exp(-((yy - cy_) ** 2) / (2 * (r_ * 0.6) ** 2)) * np.clip((xx - (cx_ - tl)) / tl, 0, 1) ** 2 * (xx <= cx_) * 0.55
        S[np.arange(y0, y1)[:, None] % Hs, np.arange(x0, x1)[None, :] % Ws] = np.maximum(S[np.arange(y0, y1)[:, None] % Hs, np.arange(x0, x1)[None, :] % Ws], (dot + tail) * br)
    sparks = g.save(np.dstack([np.full((Hs, Ws), 255.0)] * 3 + [np.clip(S, 0, 1) * 255]), 'ext_sparks.dds', True)
    # strand (Noah, Dec 15, 20:57, the javelin: "spectral spiral star looking strains"): a thin bright line down the tile with four-point star
    # glints strung on it and a faint haze round it (1024 across, 4096 along)
    Hd, Wdd = 4096, 256
    yy, xx = np.mgrid[0:Hd, 0:Wdd].astype(np.float32)
    line = np.exp(-((xx - Wdd / 2 + (noise(Hd, Wdd, 16, 1) - 0.5) * 18) / 3.0) ** 2) * (0.55 + 0.45 * noise(Hd, Wdd, 64, 1))
    St = line + 0.12 * np.exp(-((xx - Wdd / 2) / 26.0) ** 2)
    def star4(img, cx_, cy_, r_, br):
        y0, y1, x0, x1 = int(cy_ - r_ * 4), int(cy_ + r_ * 4) + 1, int(cx_ - r_ * 4), int(cx_ + r_ * 4) + 1
        Y, Xx = np.mgrid[y0:y1, x0:x1].astype(np.float32); dx, dy = np.abs(Xx - cx_), np.abs(Y - cy_)
        v = np.exp(-(dx * dy) / (r_ * 0.35) ** 2) * np.exp(-np.maximum(dx, dy) / (r_ * 1.4)) + np.exp(-(dx ** 2 + dy ** 2) / (2 * (r_ * 0.35) ** 2))
        ys_, xs_ = np.arange(y0, y1) % img.shape[0], np.clip(np.arange(x0, x1), 0, img.shape[1] - 1)
        img[ys_[:, None], xs_[None, :]] = np.maximum(img[ys_[:, None], xs_[None, :]], v * br)
    for _ in range(34): star4(St, Wdd / 2 + rng.uniform(-8, 8), rng.uniform(0, Hd), rng.uniform(5, 11), rng.uniform(0.7, 1.0))
    strand = g.save(np.dstack([np.full((Hd, Wdd), 255.0)] * 3 + [np.clip(St, 0, 1) * 255]), 'ext_strand.dds', True)
    # dust (the Fallen Star: "tiny pink particles"): fine hard points, many, no tails
    Du = np.zeros((1024, 1024), np.float32)
    for _ in range(420):
        cx_, cy_ = rng.uniform(0, 1024), rng.uniform(0, 1024); r_ = rng.uniform(1.0, 2.4)
        y0, x0 = int(cy_ - 6), int(cx_ - 6); Y, Xx = np.mgrid[y0:y0 + 13, x0:x0 + 13].astype(np.float32)
        dd = np.sqrt((Xx - cx_) ** 2 + (Y - cy_) ** 2)
        v = np.clip(1.5 - dd / r_, 0, 1) ** 1.5 + 0.25 * np.exp(-dd ** 2 / (2 * (r_ * 2) ** 2))
        Du[np.arange(y0, y0 + 13)[:, None] % 1024, np.arange(x0, x0 + 13)[None, :] % 1024] = np.maximum(Du[np.arange(y0, y0 + 13)[:, None] % 1024, np.arange(x0, x0 + 13)[None, :] % 1024], v * rng.uniform(0.5, 1.0))
    dust = g.save(np.dstack([np.full((1024, 1024), 255.0)] * 3 + [np.clip(Du, 0, 1) * 255]), 'ext_dust.dds', True)
    # stars (the Carian Wand: "those tiny carian magic stars"): small four-point stars, scattered, crisp
    Sr = np.zeros((512, 1024), np.float32)
    for _ in range(60): star4(Sr, rng.uniform(40, 984), rng.uniform(0, 512), rng.uniform(3, 7), rng.uniform(0.6, 1.0))
    stars = g.save(np.dstack([np.full((512, 1024), 255.0)] * 3 + [np.clip(Sr, 0, 1) * 255]), 'ext_stars.dds', True)
    # smoke (the scythe, the greatblade: "dark purple smoke trails"): one long unbroken trail of fine smoke strands, curling, thinning to
    # its sides - never puffs
    Hm, Wm = 4096, 512
    ym, xm = np.mgrid[0:Hm, 0:Wm].astype(np.float32)
    cw_ = (noise(Hm, Wm, 6, 1) - 0.5) * 0.35 + (noise(Hm, Wm, 24, 1) - 0.5) * 0.08
    env = np.exp(-((xm / Wm - 0.5 + cw_) / 0.26) ** 2)
    str_ = np.clip((fbm(Hm, Wm, 6, 40, 4, 0.5) - 0.38) * 2.6, 0, 1) ** 1.3
    Sm = np.clip(env * (0.3 + 0.9 * str_) - 0.04, 0, 1)
    Sm = skyd(Sm, 'cloud')
    smoke = g.save(np.dstack([np.full((Hm, Wm), 255.0)] * 3 + [Sm * 255]), 'ext_smoke.dds', True)
    # smokegap (22:51: "Make the gaps larger between the strains ... move up towards the tip of the blade like the Alduin's bane"): the same
    # smoke, one strand a tile with a long clear gap after it - slid along a band round the blade, each strand travels up it to the point
    vv_ = ym / Hm
    gap_ = np.clip(np.sin(np.pi * np.clip((vv_ - 0.08) / 0.38, 0, 1)), 0, 1) ** 0.8
    smokegap = g.save(np.dstack([np.full((Hm, Wm), 255.0)] * 3 + [Sm * gap_ * 255]), 'ext_smokegap.dds', True)
    # bolt (the Storm Blade): jagged forks of lightning down the tile, a hard white core and a thin glow, gaps between
    Hb, Wb = 2048, 512
    Bt = np.zeros((Hb, Wb), np.float32)
    for _ in range(5):
        y_ = rng.uniform(0, Hb); x_ = rng.uniform(80, Wb - 80); L_ = rng.uniform(250, 500)
        pts_ = [(x_, y_)]
        while pts_[-1][1] < y_ + L_:
            px_, py_ = pts_[-1]; pts_.append((float(np.clip(px_ + rng.uniform(-22, 22), 20, Wb - 20)), py_ + rng.uniform(10, 26)))
        P_ = np.array(pts_)
        for o_ in (0, Hb):
            cv2.polylines(Bt, [np.round(P_ - [0, o_]).astype(np.int32)], False, 1.0, 2, cv2.LINE_AA)
            if rng.random() < 0.8:
                i0 = int(rng.integers(1, len(P_) - 2)); br_ = [tuple(P_[i0])]
                for _ in range(8): bx, by = br_[-1]; br_.append((bx + rng.uniform(-24, 6), by + rng.uniform(8, 20)))
                cv2.polylines(Bt, [np.round(np.array(br_) - [0, o_]).astype(np.int32)], False, 0.7, 1, cv2.LINE_AA)
    Bt = np.clip(Bt + cv2.GaussianBlur(Bt, (0, 0), 4) * 0.8, 0, 1)
    bolt = g.save(np.dstack([np.full((Hb, Wb), 255.0)] * 3 + [Bt * 255]), 'ext_bolt.dds', True)
    # (Dec 16, 01:24: the rest remade to the standard of the first twelve) each weapon's own material for its bands round the blade - one
    # strand a tile, a long clear gap after it (as smokegap), drawn crisp at the texel; white, coloured by the shape (4096 along, 512 across)
    Hg, Wg = 4096, 512
    yg, xg = np.mgrid[0:Hg, 0:Wg].astype(np.float32); vg = yg / Hg; ug = xg / Wg
    gapenv = np.clip(np.sin(np.pi * np.clip((vg - 0.08) / 0.38, 0, 1)), 0, 1) ** 0.8
    wand = (noise(Hg, Wg, 6, 1) - 0.5) * 0.18 + (noise(Hg, Wg, 30, 1) - 0.5) * 0.04
    SKYG = {'ext_steamgap.dds': 'fog', 'ext_mistgap.dds': 'fog', 'ext_soulgap.dds': 'cloud', 'ext_venomgap.dds': 'cloud',
            'ext_incense.dds': 'cloud', 'ext_windgap.dds': 'fog', 'ext_galegap.dds': 'fog'}
    def save_g(a, nm):
        if nm in SKYG: a = skyd(a, SKYG[nm]) * gapenv / max(1e-3, float(gapenv.max()))   # (the strand's gap kept clear)
        return g.save(np.dstack([np.full((Hg, Wg), 255.0)] * 3 + [np.clip(a, 0, 1) * 255]), nm, True)
    # acid: a running stream of liquid acid - a bright wet core with a glossy edge, beads of it strung along and swelling
    d_ = np.abs(ug - 0.5 - wand)
    stream = np.clip(1 - d_ / 0.2, 0, 1) ** 0.6 * 0.7 + np.exp(-(d_ / 0.03) ** 2) * 0.45
    Bd = np.zeros((Hg, Wg), np.float32)
    for _ in range(26):
        cy_ = rng.uniform(0, Hg); cx_ = Wg * (0.5 + float(np.interp(cy_, np.arange(Hg), wand[:, 0])))
        ry, rx = rng.uniform(40, 90), rng.uniform(36, 70)
        y0, y1 = int(cy_ - ry * 2), int(cy_ + ry * 2); x0, x1 = int(cx_ - rx * 2), int(cx_ + rx * 2)
        Y, Xx = np.mgrid[y0:y1, x0:x1].astype(np.float32); e = ((Y - cy_) / ry) ** 2 + ((Xx - cx_) / rx) ** 2
        b_ = np.clip(1.25 - e, 0, 1) ** 0.6 * (0.7 + 0.5 * np.exp(-(((Y - cy_ + ry * 0.35) / (ry * 0.18)) ** 2 + ((Xx - cx_ - rx * 0.3) / (rx * 0.2)) ** 2)))
        ys_, xs_ = np.arange(y0, y1) % Hg, np.clip(np.arange(x0, x1), 0, Wg - 1)
        Bd[ys_[:, None], xs_[None, :]] = np.maximum(Bd[ys_[:, None], xs_[None, :]], b_)
    acidgap = save_g((np.maximum(stream, Bd)) * gapenv, 'ext_acidgap.dds')
    # glint: a stream of fine hard sparks of light, each a sharp point with a short trail, packed into the strand
    Gl = np.zeros((Hg, Wg), np.float32)
    for _ in range(520):
        cy_ = rng.uniform(0, Hg); cx_ = Wg * (0.5 + rng.normal(0, 0.17)); r_ = rng.uniform(2.4, 5.0); tl = rng.uniform(14, 60)
        y0, y1, x0, x1 = int(cy_ - 10), int(cy_ + tl + 10), int(cx_ - 10), int(cx_ + 11)
        Y, Xx = np.mgrid[y0:y1, x0:x1].astype(np.float32); dd = np.sqrt((Xx - cx_) ** 2 + (Y - cy_) ** 2)
        v_ = np.clip(1.6 - dd / r_, 0, 1) ** 1.5 + np.exp(-((Xx - cx_) ** 2) / (2 * (r_ * 0.5) ** 2)) * np.clip(1 - (Y - cy_) / tl, 0, 1) ** 2 * (Y >= cy_) * 0.5
        ys_, xs_ = np.arange(y0, y1) % Hg, np.clip(np.arange(x0, x1), 0, Wg - 1)
        Gl[ys_[:, None], xs_[None, :]] = np.maximum(Gl[ys_[:, None], xs_[None, :]], v_ * rng.uniform(0.5, 1.0))
    glintgap = save_g(Gl * gapenv * np.exp(-((ug - 0.5) / 0.42) ** 2), 'ext_glintgap.dds')
    # steam: billows of steam with crisp curling edges and fine filaments inside, thinning out to its sides
    bil = fbm(Hg, Wg, 10, 3, 5, 0.55); fl_ = np.clip((fbm(Hg, Wg, 8, 30, 4, 0.5) - 0.35) * 2.2, 0, 1)
    edge_ = np.clip((bil - 0.36) / 0.22, 0, 1) ** 1.3
    Stm = edge_ * (0.55 + 0.35 * fl_) * np.exp(-((ug - 0.5 - wand) / 0.36) ** 2) * 0.85
    steamgap = save_g(Stm * gapenv, 'ext_steamgap.dds')
    # water: a flowing sheet of water - long streamlines, bright running glints along them, a clean edge each side
    sl_ = fbm(Hg, Wg, 3, 60, 4, 0.5); sl_ = np.clip((sl_ - 0.4) * 3.0, 0, 1)
    gl_ = np.clip((fbm(Hg, Wg, 24, 40, 3, 0.5) - 0.62) * 8, 0, 1)
    sheet = np.clip(1 - np.abs(ug - 0.5 - wand) / 0.38, 0, 1) ** 0.5
    Wt = sheet * (0.3 + 0.55 * sl_ + 0.6 * gl_)
    watergap = save_g(Wt * gapenv, 'ext_watergap.dds')
    # veins: thin branching veins of blood-light creeping along, a hard core and a thin glow
    Vn = np.zeros((Hg, Wg), np.float32)
    for _ in range(9):
        y_ = rng.uniform(0, Hg); x_ = Wg * 0.5 + rng.uniform(-150, 150); pts_ = [(x_, y_)]
        while pts_[-1][1] < y_ + 1600:
            px_, py_ = pts_[-1]; pts_.append((float(np.clip(px_ + rng.uniform(-18, 18), 40, Wg - 40)), py_ + rng.uniform(14, 30)))
        P_ = np.array(pts_)
        for o_ in (0, Hg):
            cv2.polylines(Vn, [np.round(P_ - [0, o_]).astype(np.int32)], False, 1.0, 3, cv2.LINE_AA)
            for _ in range(4):
                i0 = int(rng.integers(1, len(P_) - 2)); br_ = [tuple(P_[i0])]; sd = rng.choice([-1, 1])
                for _ in range(6): bx, by = br_[-1]; br_.append((bx + sd * rng.uniform(4, 16), by + rng.uniform(8, 20)))
                cv2.polylines(Vn, [np.round(np.array(br_) - [0, o_]).astype(np.int32)], False, 0.75, 2, cv2.LINE_AA)
    Vn = np.clip(Vn + cv2.GaussianBlur(Vn, (0, 0), 5) * 0.7, 0, 1)
    veingap = save_g(Vn * gapenv, 'ext_veingap.dds')
    # toll: rings of the bell's toll - thin bright bands across, broken into runic dashes, three to a strand
    ph_ = (vg * 12) % 1.0; dash_ = np.clip((noise(Hg, Wg, 12, 16) - 0.3) * 4, 0, 1)
    Tl = (np.exp(-((ph_ - 0.5) / 0.035) ** 2) * (0.55 + 0.45 * dash_) + np.exp(-((ph_ - 0.5) / 0.12) ** 2) * 0.15) * np.exp(-((ug - 0.5) / 0.45) ** 2)
    tollgap = save_g(Tl * gapenv, 'ext_tollgap.dds')
    # incense (the Gravebell, a temple bell of Arkay): thin curling ribbons of incense smoke, two or three twisting round each other
    Ic = np.zeros((Hg, Wg), np.float32)
    for k_ in range(3):
        cw2 = (noise(Hg, Wg, 10, 1) - 0.5) * 0.5 + 0.12 * np.sin(vg * 2 * np.pi * (5 + k_) + k_ * 2.1)
        Ic = np.maximum(Ic, np.exp(-((ug - 0.5 - cw2) / 0.035) ** 2) * (0.5 + 0.5 * noise(Hg, Wg, 40, 1)))
    Ic = np.clip(Ic + cv2.GaussianBlur(Ic, (0, 0), 6) * 0.5, 0, 1)
    incense = save_g(Ic * gapenv, 'ext_incense.dds')
    def stamp(img, cy_, cx_, patch):
        h_, w_ = patch.shape; y0, x0 = int(cy_ - h_ // 2), int(cx_ - w_ // 2)
        ys_, xs_ = np.arange(y0, y0 + h_) % img.shape[0], np.clip(np.arange(x0, x0 + w_), 0, img.shape[1] - 1)
        img[ys_[:, None], xs_[None, :]] = np.maximum(img[ys_[:, None], xs_[None, :]], patch)
    # frost (Rimewick, the Eclipse's ice): needles of ice crystal growing off a frozen spine, fern-like, with rime glints - all hard-edged
    Fr = np.zeros((Hg, Wg), np.float32)
    spine = (Wg * (0.5 + wand[:, 0])).astype(np.float32)
    for yy0 in range(0, Hg, 3):
        cv2.circle(Fr, (int(spine[yy0]), yy0), 2, 0.9, -1, cv2.LINE_AA)
    for _ in range(420):
        y_ = rng.uniform(0, Hg); x_ = float(spine[int(y_) % Hg]); sd = rng.choice([-1, 1]); L_ = rng.uniform(25, 120); ang = rng.uniform(0.35, 0.9)
        ex, ey = x_ + sd * L_ * math.sin(ang), y_ - L_ * math.cos(ang)
        cv2.line(Fr, (int(x_), int(y_)), (int(ex), int(ey)), rng.uniform(0.55, 1.0), 2 if L_ > 60 else 1, cv2.LINE_AA)
        if L_ > 60:
            for t_ in (0.4, 0.7):
                bx, by = x_ + (ex - x_) * t_, y_ + (ey - y_) * t_; l2 = L_ * 0.3
                for s2 in (-1, 1):
                    cv2.line(Fr, (int(bx), int(by)), (int(bx + s2 * l2 * 0.5), int(by - l2 * 0.85)), 0.6, 1, cv2.LINE_AA)
    for _ in range(160):
        y_ = rng.uniform(0, Hg); x_ = float(spine[int(y_) % Hg]) + rng.normal(0, 60)
        r_ = rng.uniform(3, 7); P4 = np.zeros((int(r_ * 8) + 1, int(r_ * 8) + 1), np.float32); c4 = P4.shape[0] // 2
        Y, Xx = np.mgrid[0:P4.shape[0], 0:P4.shape[1]].astype(np.float32); dx, dy = np.abs(Xx - c4), np.abs(Y - c4)
        P4 = np.exp(-(dx * dy) / (r_ * 0.3) ** 2) * np.exp(-np.maximum(dx, dy) / (r_ * 1.2)) * rng.uniform(0.6, 1.0)
        stamp(Fr, y_, x_, P4)
    Fr = np.clip(Fr + cv2.GaussianBlur(Fr, (0, 0), 3) * 0.35, 0, 1) * np.exp(-((ug - 0.5) / 0.45) ** 2)
    frostgap = save_g(Fr * gapenv, 'ext_frostgap.dds')
    # wind (Voice of the Mountain): thin streamlines of rushing air, each its own length and brightness, curving together
    Wn = np.zeros((Hg, Wg), np.float32)
    for k_ in range(16):
        off = rng.uniform(-0.38, 0.38); y0_ = rng.uniform(0, Hg); L_ = rng.uniform(500, 1500); br = rng.uniform(0.4, 1.0)
        ys = np.arange(int(y0_), int(y0_ + L_)); xs = Wg * (0.5 + off + wand[ys % Hg, 0] * 1.4 + 0.04 * np.sin(ys / 180.0 + k_))
        env2 = np.clip(np.sin(np.pi * (ys - y0_) / L_), 0, 1) ** 1.5
        for y1_, x1_, e_ in zip(ys[::2], xs[::2], env2[::2]):
            cv2.circle(Wn, (int(x1_), int(y1_ % Hg)), 1, float(br * e_), -1, cv2.LINE_AA)
    Wn = np.clip(Wn + cv2.GaussianBlur(Wn, (0, 0), 4) * 0.6, 0, 1)
    windgap = save_g(Wn * gapenv, 'ext_windgap.dds')
    # soul (Soulrender): ghost-light tendrils - three thin twisting threads of soul light, a faint haze round them, star glints on them
    So = np.zeros((Hg, Wg), np.float32)
    for k_ in range(3):
        cw3 = (noise(Hg, Wg, 14, 1) - 0.5) * 0.45 + 0.08 * np.sin(vg * 2 * np.pi * (3 + k_) + k_)
        So = np.maximum(So, np.exp(-((ug - 0.5 - cw3) / 0.02) ** 2) * (0.45 + 0.55 * noise(Hg, Wg, 50, 1)))
    So = np.clip(So + cv2.GaussianBlur(So, (0, 0), 10) * 0.9, 0, 1)
    soulgap = save_g(So * gapenv, 'ext_soulgap.dds')
    # ash (the Bonereaper): flakes of grave ash and bone dust drifting - small torn flakes, hard-edged, a few catching the light
    As_ = np.zeros((Hg, Wg), np.float32)
    for _ in range(700):
        y_ = rng.uniform(0, Hg); x_ = Wg * (0.5 + rng.normal(0, 0.16)); r_ = rng.uniform(2.0, 6.0); n_ = int(rng.integers(4, 7))
        pts = np.array([(x_ + r_ * rng.uniform(0.6, 1.3) * math.cos(a_), y_ + r_ * rng.uniform(0.6, 1.3) * math.sin(a_)) for a_ in np.sort(rng.uniform(0, 2 * math.pi, n_))], np.int32)
        cv2.fillPoly(As_, [pts], float(rng.uniform(0.35, 1.0)), cv2.LINE_AA)
    ashgap = save_g(As_ * gapenv * np.exp(-((ug - 0.5) / 0.4) ** 2), 'ext_ashgap.dds')
    # chains (the Jailor's Keyhammer): a spectral chain of linked oval links running round the head - each link a hard bright outline
    Ch = np.zeros((Hg, Wg), np.float32)
    for j_ in range(0, Hg, 120):
        cxl = int(Wg * (0.5 + wand[j_ % Hg, 0] * 0.6))
        if (j_ // 120) % 2 == 0: cv2.ellipse(Ch, (cxl, j_ + 60), (46, 78), 0, 0, 360, 1.0, 9, cv2.LINE_AA)
        else: cv2.ellipse(Ch, (cxl, j_ + 60), (14, 78), 0, 0, 360, 1.0, 9, cv2.LINE_AA)
    Ch = np.clip(Ch + cv2.GaussianBlur(Ch, (0, 0), 8) * 0.6, 0, 1)
    chaingap = save_g(Ch * gapenv, 'ext_chaingap.dds')
    # mist (the Mistblade): a thick drifting bank of mist - soft body, fine torn filaments at its edges, flowing along
    mb = fbm(Hg, Wg, 6, 4, 6, 0.6); mf = np.clip((fbm(Hg, Wg, 5, 44, 4, 0.5) - 0.3) * 2.0, 0, 1)
    Mi = np.clip((mb - 0.32) / 0.3, 0, 1) * (0.5 + 0.5 * mf) * np.exp(-((ug - 0.5 - wand) / 0.42) ** 2)
    mistgap = save_g(Mi * gapenv, 'ext_mistgap.dds')
    # gale (the Windcutter): sharp crescents of cutting wind - thin curved slashes, bright at their middles, thinning to points
    Ga = np.zeros((Hg, Wg), np.float32)
    for _ in range(60):
        y_ = rng.uniform(0, Hg); x_ = Wg * (0.5 + rng.normal(0, 0.1)); R_ = rng.uniform(90, 220); a0 = rng.uniform(-40, 40)
        for t_ in np.linspace(-1, 1, 60):
            ang = math.radians(a0 + 70 * t_); px_ = x_ + R_ * math.sin(ang) * 0.5; py_ = y_ - R_ * (1 - math.cos(ang))
            cv2.circle(Ga, (int(px_), int(py_) % Hg), max(1, int(3 * (1 - abs(t_)))), float((1 - abs(t_)) ** 0.7), -1, cv2.LINE_AA)
    Ga = np.clip(Ga + cv2.GaussianBlur(Ga, (0, 0), 4) * 0.5, 0, 1)
    galegap = save_g(Ga * gapenv, 'ext_galegap.dds')
    # snow (the Glacier Greatsword): cold vapour sinking with fine six-point snow crystals caught in it
    Sn = np.clip((fbm(Hg, Wg, 8, 6, 5, 0.55) - 0.4) / 0.25, 0, 1) * 0.35 * np.exp(-((ug - 0.5 - wand) / 0.35) ** 2)
    for _ in range(300):
        y_ = rng.uniform(0, Hg); x_ = Wg * (0.5 + rng.normal(0, 0.15)); r_ = rng.uniform(4, 10); br = rng.uniform(0.6, 1.0)
        P6 = np.zeros((int(r_ * 2.6) * 2 + 1,) * 2, np.float32); c6 = P6.shape[0] // 2
        for k6 in range(3):
            a6 = math.pi * k6 / 3 + rng.uniform(0, 0.3)
            cv2.line(P6, (int(c6 - r_ * math.cos(a6)), int(c6 - r_ * math.sin(a6))), (int(c6 + r_ * math.cos(a6)), int(c6 + r_ * math.sin(a6))), br, 1, cv2.LINE_AA)
        stamp(Sn, y_, x_, P6)
    snowgap = save_g(Sn * gapenv, 'ext_snowgap.dds')
    # grit (the Giant's Toe Club): dust and chips of earth shaken loose - angular chips, a thin haze of dust behind them
    Gr = np.clip((fbm(Hg, Wg, 10, 8, 4, 0.55) - 0.45) / 0.2, 0, 1) * 0.3 * np.exp(-((ug - 0.5) / 0.35) ** 2)
    for _ in range(420):
        y_ = rng.uniform(0, Hg); x_ = Wg * (0.5 + rng.normal(0, 0.15)); r_ = rng.uniform(2.5, 7.0)
        pts = np.array([(x_ + r_ * rng.uniform(0.5, 1.2) * math.cos(a_), y_ + r_ * rng.uniform(0.5, 1.2) * math.sin(a_)) for a_ in np.sort(rng.uniform(0, 2 * math.pi, 4))], np.int32)
        cv2.fillPoly(Gr, [pts], float(rng.uniform(0.5, 1.0)), cv2.LINE_AA)
    gritgap = save_g(Gr * gapenv, 'ext_gritgap.dds')
    def star4p(r_, br):   # a small four-point star patch
        n4 = int(r_ * 8) | 1; Y, Xx = np.mgrid[0:n4, 0:n4].astype(np.float32); c4 = n4 // 2; dx, dy = np.abs(Xx - c4), np.abs(Y - c4)
        return (np.exp(-(dx * dy) / (r_ * 0.3) ** 2) * np.exp(-np.maximum(dx, dy) / (r_ * 1.3)) + np.exp(-(dx ** 2 + dy ** 2) / (2 * (r_ * 0.3) ** 2))) * br
    # venom (the Sacrifice Knife): curling vapour of poison - torn fine filaments, a few heavy drops hanging in it
    vb = np.clip((fbm(Hg, Wg, 8, 5, 5, 0.6) - 0.4) / 0.18, 0, 1); vf = np.clip((fbm(Hg, Wg, 6, 50, 4, 0.5) - 0.38) * 2.6, 0, 1)
    Ve = vb * (0.35 + 0.75 * vf) * np.exp(-((ug - 0.5 - wand * 1.5) / 0.3) ** 2)
    for _ in range(18):
        y_ = rng.uniform(0, Hg); x_ = Wg * (0.5 + rng.normal(0, 0.1)); ry, rx = rng.uniform(22, 40), rng.uniform(12, 20)
        Y, Xx = np.mgrid[0:int(ry * 3), 0:int(rx * 3)].astype(np.float32); e = ((Y - ry * 1.5) / ry) ** 2 + ((Xx - rx * 1.5) / rx) ** 2
        stamp(Ve, y_, x_, np.clip(1.2 - e, 0, 1) ** 0.5)
    venomgap = save_g(Ve * gapenv, 'ext_venomgap.dds')
    # tears (the Grief Blade): tears of red light running down - long thin streaks, each ending in a bright drop
    Te = np.zeros((Hg, Wg), np.float32)
    for _ in range(40):
        y_ = rng.uniform(0, Hg); x_ = Wg * (0.5 + rng.normal(0, 0.15)); L_ = rng.uniform(80, 260)
        cv2.line(Te, (int(x_), int(y_)), (int(x_), int(y_ + L_)), 0.45, 2, cv2.LINE_AA)
        cv2.ellipse(Te, (int(x_), int(y_ + L_)), (7, 12), 0, 0, 360, 1.0, -1, cv2.LINE_AA)
    Te = np.clip(Te + cv2.GaussianBlur(Te, (0, 0), 5) * 0.6, 0, 1)
    Te = np.vstack([Te[-Hg:], Te])[:Hg] if False else Te
    tearsgap = save_g(Te * gapenv, 'ext_tearsgap.dds')
    # runes (the Sealbreaker): broken seal-glyphs drifting - small angular rune strokes, hard lines, a thin glow
    Ru = np.zeros((Hg, Wg), np.float32)
    for _ in range(46):
        y_ = rng.uniform(40, Hg - 40); x_ = Wg * (0.5 + rng.normal(0, 0.12)); sz = rng.uniform(18, 30)
        for _ in range(int(rng.integers(2, 5))):
            a_ = (rng.uniform(-1, 1) * sz, rng.uniform(-1, 1) * sz); b_ = (rng.uniform(-1, 1) * sz, rng.uniform(-1, 1) * sz)
            cv2.line(Ru, (int(x_ + a_[0]), int(y_ + a_[1])), (int(x_ + b_[0]), int(y_ + b_[1])), 1.0, 3, cv2.LINE_AA)
    Ru = np.clip(Ru + cv2.GaussianBlur(Ru, (0, 0), 6) * 0.7, 0, 1)
    runegap = save_g(Ru * gapenv, 'ext_runegap.dds')
    # dream (the Nightcaller's Scythe): a trail of dream-dust - fine glittering motes with a faint haze trailing behind them
    Dr = np.clip((fbm(Hg, Wg, 6, 4, 4, 0.55) - 0.45) / 0.3, 0, 1) * 0.25 * np.exp(-((ug - 0.5 - wand) / 0.3) ** 2)
    for _ in range(380):
        stamp(Dr, rng.uniform(0, Hg), Wg * (0.5 + rng.normal(0, 0.14)), star4p(rng.uniform(1.6, 3.8), rng.uniform(0.4, 1.0)))
    dreamgap = save_g(Dr * gapenv, 'ext_dreamgap.dds')
    # arcane (the Arcane Maul): crackling arcane filaments - curling threads of force that loop and fork, a hard core and a glow
    Ar = np.zeros((Hg, Wg), np.float32)
    for _ in range(14):
        y_ = rng.uniform(0, Hg); x_ = Wg * 0.5 + rng.uniform(-90, 90); a_ = rng.uniform(0, 6.28); pts_ = []
        for j in range(70):
            a_ += rng.normal(0, 0.45); x_ = float(np.clip(x_ + 9 * math.sin(a_), 40, Wg - 40)); y_ += 6 + 4 * abs(math.cos(a_)); pts_.append((x_, y_))
        P_ = np.array(pts_)
        for o_ in (0, Hg): cv2.polylines(Ar, [np.round(P_ - [0, o_]).astype(np.int32)], False, 1.0, 2, cv2.LINE_AA)
    Ar = np.clip(Ar + cv2.GaussianBlur(Ar, (0, 0), 6) * 0.8, 0, 1)
    arcanegap = save_g(Ar * gapenv, 'ext_arcanegap.dds')
    # spell (the Spellbound Rapier): a thin line of spell-light along the blade, small four-point stars strung on it
    Sp = np.exp(-((ug - 0.5 - wand * 0.5) / 0.012) ** 2) * (0.35 + 0.4 * noise(Hg, Wg, 60, 1))
    for _ in range(70): stamp(Sp, rng.uniform(0, Hg), Wg * (0.5 + rng.normal(0, 0.05)), star4p(rng.uniform(3, 7), rng.uniform(0.6, 1.0)))
    Sp = np.clip(Sp + cv2.GaussianBlur(Sp, (0, 0), 8) * 0.5, 0, 1)
    spellgap = save_g(Sp * gapenv, 'ext_spellgap.dds')
    # (Dec 16, 13:27: "the visual effects look poor" - his picks "Look like flat lines, Wrong idea for the weapon, Too busy or detached")
    # motes in place of lines: tileable fields of single particles for the slow sleeves round a blade (the Fallen Star's way), each its own
    def save_m(a, nm): return g.save(np.dstack([np.full((1024, 1024), 255.0)] * 3 + [np.clip(a, 0, 1) * 255]), nm, True)
    Fm = np.zeros((1024, 1024), np.float32)   # frost: ice-crystal glints, six thin arms each, a few larger
    for _ in range(170):
        y_, x_ = rng.uniform(0, 1024), rng.uniform(0, 1024); r_ = rng.uniform(3, 9) if rng.random() < 0.85 else rng.uniform(10, 15)
        P6 = np.zeros((int(r_ * 2.4) * 2 + 1,) * 2, np.float32); c6 = P6.shape[0] // 2
        for k6 in range(3):
            a6 = math.pi * k6 / 3 + rng.uniform(0, 1.0)
            cv2.line(P6, (int(c6 - r_ * math.cos(a6)), int(c6 - r_ * math.sin(a6))), (int(c6 + r_ * math.cos(a6)), int(c6 + r_ * math.sin(a6))), 1.0, 1, cv2.LINE_AA)
        P6 = np.clip(P6 + cv2.GaussianBlur(P6, (0, 0), 1.5) * 0.6, 0, 1) * rng.uniform(0.5, 1.0); stamp(Fm, y_, x_, P6)
    frostmote = save_m(Fm, 'ext_frostmote.dds')
    Em = np.zeros((1024, 1024), np.float32)   # embers: hot points with a short streak behind, as sparks rising off a blade
    for _ in range(260):
        y_, x_ = rng.uniform(0, 1024), rng.uniform(0, 1024); r_ = rng.uniform(1.4, 3.2); tl = rng.uniform(8, 26)
        Y, Xx = np.mgrid[0:int(tl + 12), 0:13].astype(np.float32); cx6 = 6.0
        e_ = np.clip(1.5 - np.sqrt((Xx - cx6) ** 2 + (Y - 6) ** 2) / r_, 0, 1) + np.exp(-((Xx - cx6) ** 2) / (2 * (r_ * 0.45) ** 2)) * np.clip(1 - (Y - 6) / tl, 0, 1) * (Y > 6) * 0.55
        stamp(Em, y_ + tl / 2, x_, np.clip(e_, 0, 1) * rng.uniform(0.45, 1.0))
    embermote = save_m(Em, 'ext_embermote.dds')
    Mm = np.zeros((1024, 1024), np.float32)   # mist: small curls of mist, soft-bodied with a crisp torn rim
    mf2 = fbm(1024, 1024, 24, 24, 4, 0.55)
    for _ in range(70):
        y_, x_ = rng.uniform(0, 1024), rng.uniform(0, 1024); ry, rx = rng.uniform(18, 40), rng.uniform(10, 22)
        Y, Xx = np.mgrid[0:int(ry * 3), 0:int(rx * 3)].astype(np.float32); e = ((Y - ry * 1.5) / ry) ** 2 + ((Xx - rx * 1.5) / rx) ** 2
        stamp(Mm, y_, x_, np.clip(1.0 - e, 0, 1) ** 0.8 * rng.uniform(0.4, 0.9))
    Mm = Mm * np.clip((mf2 - 0.3) * 2.2, 0, 1)
    mistmote = save_m(Mm, 'ext_mistmote.dds')
    # edge fire (the Dragon Slayer's katana: "golden fire" clinging to its edge): one unbroken band of flame along the edge - its root a
    # bright line on the steel (u=0), its tips torn and flickering outward (u->1), continuous along the blade (v), crisp at the texel
    Hf, Wf = 2048, 512
    yf, xf = np.mgrid[0:Hf, 0:Wf].astype(np.float32); uf = xf / Wf
    tongue = fbm(Hf, Wf, 40, 3, 5, 0.55)   # (tall thin licks along the edge)
    reach = 0.25 + 0.75 * np.clip((tongue - 0.3) * 1.8, 0, 1)   # (how far out each lick reaches)
    body = np.clip(1 - uf / reach, 0, 1) ** 0.8
    root = np.exp(-(uf / 0.05) ** 2)
    detail = 0.65 + 0.35 * fbm(Hf, Wf, 12, 60, 4, 0.5)
    Ef = np.clip(body * detail * 0.85 + root * 0.6, 0, 1) * np.clip(uf / 0.012, 0, 1)
    edgefire = g.save(np.dstack([np.full((Hf, Wf), 255.0)] * 3 + [Ef * 255]), 'ext_edgefire.dds', True)
    return dict(tongues=tongues, wisps=wisps, rings=rings, sparks=sparks, strand=strand, dust=dust, stars=stars, smoke=smoke, smokegap=smokegap, bolt=bolt,
                acidgap=acidgap, glintgap=glintgap, steamgap=steamgap, watergap=watergap, veingap=veingap, tollgap=tollgap, incense=incense,
                frostgap=frostgap, windgap=windgap, soulgap=soulgap, ashgap=ashgap,
                chaingap=chaingap, mistgap=mistgap, galegap=galegap, snowgap=snowgap, gritgap=gritgap,
                venomgap=venomgap, tearsgap=tearsgap, runegap=runegap, dreamgap=dreamgap, arcanegap=arcanegap, spellgap=spellgap,
                frostmote=frostmote, embermote=embermote, mistmote=mistmote, edgefire=edgefire)


def _ramp(s_, a, b):
    """(Noah, Dec 15, 20:12: "the effects neeed to fade in and out smooth too") fade in over the first a, out over the last b - eased"""
    import math
    x = min(1.0, s_ / a) if a > 0 else 1.0; y = min(1.0, (1.0 - s_) / b) if b > 0 else 1.0
    e = lambda q: q * q * (3 - 2 * q)
    return e(max(0.0, x)) * e(max(0.0, y))


def exterior(key, name, K, kind, colour, gain=1.0, tex=None, speed=1.0, tag='ext', colour2=None, bands=2, turns=1.5, width=1.0, radius=1.0, period=6.0, palette=False, tex2=None, down=False):
    """(Noah, Dec 15, 20:00-20:20: effects "outside of the model effect like around the outside of the weapon"; the Bane's "2 flame streaks
    spiraling around the blade rising to just above the weapon then fading out and looping moving like real fire", "rise slower and
    smoother disconnected"; "dont give all of them the same effect"; "fade in and out smooth"; "no blurry effects") one effect round each
    weapon, its own, from what the weapon is:
      spiral_fire  Alduin's Bane: two ribbons wound round the blade, flame tongues rising up them one after another, fading out above it
      edge         Whisper Edge: shadow wisps streaming along both its edges out to the point
      drip         the Necromancer's Scythe: violet mist pouring down off its blade's lower edge and falling away
      rise         the Bonelord's Greatblade: dark violet smoke curling up off the blade in separate columns
      rings        the Spectral Javelin: thin spectral rings sliding up its head to the point and fading
      motes        the Carian Wand: hard blue motes drifting up off its crystal
      corona       the Wandering Star: a crown of sparks streaming out from the star
      vortex       Azura's Fallen Star: a swirl of wisps turning round the crystal, drawn inward (the knot it pulls the dead into)
      orbit        Hagraven's Fetish: two tilted rings of sparks circling its head, one each way
    K: the part it is round (kit frame, Z up). Each piece fades in and out at its ends. Saved for the board's preview (tools/livepreview.py)."""
    import math, json, tempfile
    X = ext_textures()
    z0, z1 = float(K[:, 2].min()), float(K[:, 2].max()); H_ = max(z1 - z0, 1e-3)
    cx = float(np.median(K[:, 0])); cy = float(np.median(K[:, 1]))
    col = ','.join(f'{c:.2f}' for c in colour)
    rng = np.random.default_rng(sum(map(ord, key)))
    L, strips = [], []
    tex_over, col_base = tex, col
    def strip(sname, tex, P, UV, A, scale, axis, period, palette=False, col=None):
        # (Dec 15, 23:03: the rest of the weapons - a texture or pace of their own, a second shape set (the rarity aura) named apart)
        tex = tex if (tex2 and tex == tex2) else (tex_over or tex)
        if tex_over: palette = palette and tex_over == 'tongues'
        col = col or col_base
        period = period / speed * EXT_SLOW   # (Dec 18: "Too fast / jittery" - every outside effect flows slower)
        sname = sname.replace(f'{name}_ext', f'{name}_{tag}')
        if kind == 'starorbit': sname = sname.replace('_cast', f'_{tag}')
        elif tag != 'ext' and '_cast' in sname and 'cast' in tag: sname = sname.replace(f'{name}_cast', f'{name}_{tag}')   # (the Carian's stars per tier: _cast_et<n>)
        nv, nu = A.shape
        scale = round(scale * gain, 2)
        if palette:
            L.append(f'shape {sname} tex={X[tex]} palette=Effects\\Gradients\\GradFireStream02.dds color=1,1,1,1 scale={scale} blend=add single=0 {axis}scroll={period:.2f}')
        else:
            L.append(f'shape {sname} tex={X[tex]} color={col},1 scale={scale} blend=add single=0 {axis}scroll={period:.2f}')
        for jv in range(nv):
            for iu in range(nu):
                L.append(f'v {P[jv, iu, 0]:.4f} {P[jv, iu, 1]:.4f} {P[jv, iu, 2]:.4f} {UV[jv, iu, 0]:.4f} {UV[jv, iu, 1]:.4f} 1 1 1 {A[jv, iu]:.3f}')
        for jv in range(nv - 1):
            for iu in range(nu - 1):
                a = jv * nu + iu; b = a + nu
                L.extend([f't {a} {b} {a + 1}', f't {a + 1} {b} {b + 1}'])
        strips.append(dict(cast=int('_cast' in sname), tex=tex, palette=int(palette), colour=[1, 1, 1] if palette else [float(q) for q in col.split(',')], scale=scale, axis=axis, period=period,
                           P=np.round(P, 4).tolist(), UV=np.round(UV, 4).tolist(), A=np.round(A, 4).tolist()))
    # (Noah, Dec 15, 20:57: "make the spirals smoother so there arent any bumps in them") the blade's width read at 48 heights and smoothed
    # hard (a serrated edge or a guard's horns never jog the path), then eased between
    zs_ = np.linspace(z0, z1, 48)
    hw_ = np.array([float(np.abs(K[np.abs(K[:, 2] - z) < H_ * 0.04, 0] - cx).max()) if (np.abs(K[:, 2] - z) < H_ * 0.04).any() else np.nan for z in zs_])
    hw_ = np.where(np.isnan(hw_), np.nanmedian(hw_), hw_)
    hw_ = np.convolve(np.pad(hw_, 8, mode='edge'), np.hanning(17) / np.hanning(17).sum(), mode='same')[8:-8]
    def halfw(z): return float(np.interp(z, zs_, hw_))
    def grid(nv, nu): return np.zeros((nv, nu, 3)), np.zeros((nv, nu, 2)), np.zeros((nv, nu))
    def column(at, up, side, length, width, nv=48, nu=5, curl=0.0, phase=0.0):
        """a ribbon from 'at' along 'up', its width along 'side', curling gently; v 1 at its foot to 0 at its end"""
        P, UV, A = grid(nv, nu)
        for jv in range(nv):
            s_ = jv / (nv - 1)
            wob = side * math.sin(phase + s_ * 3.0) * curl * s_
            for iu in range(nu):
                w_ = iu / (nu - 1) - 0.5
                P[jv, iu] = at + up * (length * s_) + side * (w_ * width * (1 + 0.6 * s_)) + wob
                UV[jv, iu] = (iu / (nu - 1), (1 - s_) * 1.5)
                A[jv, iu] = _ramp(s_, 0.18, 0.45) * math.sin(math.pi * (iu / (nu - 1))) ** 1.3
        return P, UV, A
    if kind == 'spiral_fire':
        nv, nu, turns = 200, 5, 1.5
        zt = z1 + H_ * 0.12
        for k in range(2):
            P, UV, A = grid(nv, nu)
            for jv in range(nv):
                s_ = jv / (nv - 1); z = z0 + (zt - z0) * s_
                r = max(halfw(min(z, z1)), 0.4) * 1.12 + H_ * 0.012 + H_ * 0.01 * s_
                th = 2 * math.pi * (turns * s_ + k / 2)
                d = np.array([math.cos(th), math.sin(th) * 0.6, 0.0]); d /= np.linalg.norm(d)
                wid = H_ * 0.05 * (1.0 - 0.45 * s_)
                for iu in range(nu):
                    w_ = iu / (nu - 1) - 0.5
                    P[jv, iu] = np.array([cx, cy, z]) + d * (r + w_ * wid * 0.6) + np.array([0, 0, w_ * wid * 0.8])
                    UV[jv, iu] = (iu / (nu - 1), (1.0 - s_) * 2.0)
                    A[jv, iu] = _ramp(s_, 0.22, 0.30) * math.sin(math.pi * iu / (nu - 1)) ** 1.3
            strip(f'{name}_ext{k}', 'tongues', P, UV, A, 2.4, 'v', 2.6 + 0.4 * k, palette=True)
    elif kind in ('edge', 'drip'):
        sc_ = 800.0 / max(np.ptp(K[:, 0]), H_)
        ox, oz = K[:, 0].min() - 2, z0 - 2
        img = np.zeros((int((H_ + 4) * sc_) + 4, int((np.ptp(K[:, 0]) + 4) * sc_) + 4), np.uint8)
        for x_, z_ in K[:, [0, 2]]: cv2.circle(img, (int((x_ - ox) * sc_), int((z_ - oz) * sc_)), max(2, int(sc_ * 0.5)), 1, -1)
        img = cv2.morphologyEx(img, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15)))
        cs, _ = cv2.findContours(img, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        c_ = max(cs, key=len)[:, 0, :].astype(np.float64) / sc_ + [ox, oz]
        c_ = cv2.GaussianBlur(c_.reshape(-1, 1, 2), (1, 0), 6).reshape(-1, 2) if len(c_) > 20 else c_
        n_ = len(c_); cen2 = c_.mean(0)
        tg = np.gradient(c_, axis=0); tg /= np.linalg.norm(tg, axis=1, keepdims=True) + 1e-9
        nr = np.stack([tg[:, 1], -tg[:, 0]], 1)
        if np.mean(np.sum(nr * (c_ - cen2), 1)) < 0: nr = -nr
        if kind == 'edge':
            base = int(np.argmax(c_[:, 1]) if down else np.argmin(c_[:, 1])); tip = int(np.argmax(np.linalg.norm(c_ - c_[base], axis=1)))   # (down: a staff's lower head, flowing to its own end)
            for k, path in enumerate([(base + np.arange((tip - base) % n_ + 1)) % n_, (base - np.arange((base - tip) % n_ + 1)) % n_]):
                Q = c_[path][::max(1, len(path) // 140)]; Nq = nr[path][::max(1, len(path) // 140)]
                if len(Q) < 8: continue
                nv, nu = len(Q), 4
                P, UV, A = grid(nv, nu)
                seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; Ls = seg[-1]
                for jv in range(nv):
                    s_ = seg[jv] / Ls; wid = H_ * 0.045 * (1 - 0.5 * s_)
                    for iu in range(nu):
                        w_ = iu / (nu - 1)
                        xz = Q[jv] + Nq[jv] * ((0.0 if tex_over == 'edgefire' else H_ * 0.008) + w_ * wid)
                        P[jv, iu] = (xz[0], cy, xz[1]); UV[jv, iu] = (w_, (1 - s_) * Ls / (H_ * 0.18))
                        A[jv, iu] = (_ramp(s_, 0.03, 0.05) if tex_over == 'edgefire' else _ramp(s_, 0.20, 0.30) * math.sin(math.pi * w_) ** 1.2)   # (edge fire: rooted on the steel, guard to point)
                strip(f'{name}_ext{k}', 'wisps', P, UV, A, 2.6, 'v', 2.2 + 0.3 * k)
        else:   # drip: from points along the blade's underside (outline points whose outward side faces down), mist falls away
            low = np.where(nr[:, 1] < -0.5)[0]
            if len(low) == 0: low = np.argsort(c_[:, 1])[:20]
            picks = low[np.linspace(0, len(low) - 1, 6).astype(int)]
            for k, ii in enumerate(picks):
                at = np.array([c_[ii, 0], cy, c_[ii, 1]])
                S_ = max(H_, float(np.ptp(K[:, 0])))   # (a scythe's blade lies across: its size is its length, not its height)
                P, UV, A = column(at, np.array([0, 0, -1.0]), np.array([1.0, 0, 0]), S_ * rng.uniform(0.16, 0.24), S_ * 0.05, curl=S_ * 0.02, phase=k)
                strip(f'{name}_ext{k}', 'wisps', P, UV, A, 2.4, 'v', -(2.8 + 0.25 * k))
    elif kind in ('rise', 'motes'):
        smoke = kind == 'rise'
        n = 7 if smoke else 5
        for k in range(n):
            z = z0 + H_ * (rng.uniform(0.1, 0.85) if smoke else rng.uniform(0.55, 0.95))
            sd = 1 if k % 2 else -1
            at = np.array([cx + sd * halfw(z) * rng.uniform(0.5, 1.0), cy, z])
            ang = rng.uniform(0, math.pi)   # (each its own turn about the upright: the pair reads from any side)
            side = np.array([math.cos(ang), math.sin(ang), 0.0])
            P, UV, A = column(at, np.array([sd * 0.15, 0, 1.0]) / 1.011, side, H_ * (rng.uniform(0.18, 0.28) if smoke else rng.uniform(0.5, 0.8)),
                              H_ * (0.06 if smoke else 0.05), curl=H_ * (0.03 if smoke else 0.01), phase=k * 1.7)
            strip(f'{name}_ext{k}', 'wisps' if smoke else 'sparks', P, UV, A, 2.6 if smoke else 3.2, 'v', 3.4 + 0.3 * k if smoke else 2.4 + 0.2 * k)
    elif kind == 'rings':
        nv, nu = 64, 49
        zt = z1 + H_ * 0.05
        P, UV, A = grid(nv, nu)
        for jv in range(nv):
            s_ = jv / (nv - 1); z = z0 + (zt - z0) * s_
            r = max(halfw(min(z, z1)), 0.3) * 1.25 + H_ * 0.02
            for iu in range(nu):
                th = 2 * math.pi * iu / (nu - 1)
                P[jv, iu] = (cx + r * math.cos(th), cy + r * math.sin(th) * 0.7, z)
                UV[jv, iu] = (iu / (nu - 1) * 2, (1 - s_) * 1.5)
                A[jv, iu] = _ramp(s_, 0.15, 0.35)
        strip(f'{name}_ext0', 'rings', P, UV, A, 3.6, 'v', 1.8)
    elif kind in ('corona', 'vortex'):
        cz = (z0 + z1) / 2; R = max(np.ptp(K[:, 0]), H_) * 0.5
        nv, nu = 24, 73
        r0, r1 = (0.55, 1.9) if kind == 'corona' else (0.45, 1.6)
        P, UV, A = grid(nv, nu)
        tilt = 0.0 if kind == 'corona' else 0.5
        for jv in range(nv):
            s_ = jv / (nv - 1); rr = R * (r0 + (r1 - r0) * s_)
            for iu in range(nu):
                th = 2 * math.pi * iu / (nu - 1)
                p0 = np.array([rr * math.cos(th), rr * math.sin(th), 0.0])
                if kind == 'corona': p0 = np.array([p0[0], 0.0, p0[1]])   # (facing you, round the star)
                else: p0 = np.array([p0[0], p0[1] * math.cos(tilt), p0[1] * math.sin(tilt)])
                P[jv, iu] = np.array([cx, cy, cz]) + p0
                if kind == 'corona': UV[jv, iu] = (iu / (nu - 1) * 1.0, 1 - s_)
                else: UV[jv, iu] = (iu / (nu - 1) * 2 + s_ * 0.6, s_ * 0.5)
                A[jv, iu] = _ramp(s_, 0.25, 0.5)
        if kind == 'corona': strip(f'{name}_ext0', 'sparks', P, UV, A, 3.4, 'v', 2.2)
        else: strip(f'{name}_ext0', 'wisps', P, UV, A, 2.4, 'u', -3.6)
    elif kind == 'strands':   # the javelin: spectral star strands wound round the head, running up to its point like the Bane's flames
        # (Noah, Dec 15, 21:33: "separate strains not one connected spiral") short strands, each its own piece of a turn, staggered up
        # the head - each fades in and out on its own as its stars run along it toward the point
        nv, nu, turns = 60, 4, 2.0
        zt = z1 + H_ * 0.08
        pieces = [(k, a) for k in range(3) for a in (0.0, 0.34, 0.68)]
        for n_, (k, a0) in enumerate(pieces):
            a0 = a0 + 0.11 * k
            P, UV, A = grid(nv, nu)
            for jv in range(nv):
                s_ = min(1.0, a0 + 0.3 * jv / (nv - 1)); q_ = jv / (nv - 1); z = z0 + (zt - z0) * s_
                r = halfw(min(z, z1)) * 1.1 + H_ * 0.03 * (1 - 0.6 * s_)
                th = 2 * math.pi * (turns * s_ + k / 3)
                d = np.array([math.cos(th), math.sin(th) * 0.8, 0.0]); d /= np.linalg.norm(d)
                wid = H_ * 0.075
                for iu in range(nu):
                    w_ = iu / (nu - 1) - 0.5
                    P[jv, iu] = np.array([cx, cy, z]) + d * r + np.array([0, 0, w_ * wid])
                    UV[jv, iu] = (iu / (nu - 1), (1.0 - s_) * 1.2)
                    A[jv, iu] = _ramp(q_, 0.3, 0.4)
            strip(f'{name}_ext{n_}', 'strand', P, UV, A, 2.6, 'v', 2.4 + 0.3 * k)
    elif kind == 'dust':   # the Fallen Star: tiny pink motes turning slowly round its blade (three sleeves, each its own pace)
        for k, (rk, per) in enumerate(((1.35, 9.0), (1.7, -12.0), (2.1, 15.0))):
            nv, nu = 40, 49
            P, UV, A = grid(nv, nu)
            for jv in range(nv):
                s_ = jv / (nv - 1); z = z0 + H_ * (0.02 + 0.98 * s_)
                r = halfw(z) * rk + H_ * 0.02
                for iu in range(nu):
                    th = 2 * math.pi * iu / (nu - 1)
                    P[jv, iu] = (cx + r * math.cos(th), cy + r * math.sin(th), z)
                    UV[jv, iu] = (iu / (nu - 1) * 2, s_ * H_ / (2 * math.pi * r) * 2)
                    A[jv, iu] = _ramp(s_, 0.15, 0.2)
            strip(f'{name}_ext{k}', 'dust', P, UV, A, 2.2, 'u', per)
    elif kind in ('smoke', 'wrap'):   # (the scythe, the greatblade: "dark purple smoke trails like in the reference image ... animated"; 22:28: "I want
        # their effects to move around the blade not a line coming off of the blade detached") smoke wound round the blade itself, hugging it:
        # the blade's own middle line and width read from its two edges (base to point, the scythe's curve followed), three bands of smoke
        # wrapping round it a little off the steel, flowing toward the point and thinning out there
        sc_ = 800.0 / max(np.ptp(K[:, 0]), H_)
        ox, oz = K[:, 0].min() - 2, z0 - 2
        img = np.zeros((int((H_ + 4) * sc_) + 4, int((np.ptp(K[:, 0]) + 4) * sc_) + 4), np.uint8)
        for x_, z_ in K[:, [0, 2]]: cv2.circle(img, (int((x_ - ox) * sc_), int((z_ - oz) * sc_)), max(2, int(sc_ * 0.5)), 1, -1)
        img = cv2.morphologyEx(img, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15)))
        cs, _ = cv2.findContours(img, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        c_ = max(cs, key=len)[:, 0, :].astype(np.float64) / sc_ + [ox, oz]
        c_ = cv2.GaussianBlur(c_.reshape(-1, 1, 2), (1, 0), 10).reshape(-1, 2)
        n_ = len(c_)
        base = int(np.argmax(c_[:, 1]) if down else np.argmin(c_[:, 1])); tip = int(np.argmax(np.linalg.norm(c_ - c_[base], axis=1)))   # (down: a staff's lower head, flowing to its own end)
        e1 = c_[(base + np.arange((tip - base) % n_ + 1)) % n_]; e2 = c_[(base - np.arange((base - tip) % n_ + 1)) % n_]
        def resample(Q, m=160):
            sg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; t_ = np.linspace(0, sg[-1], m)
            return np.stack([np.interp(t_, sg, Q[:, 0]), np.interp(t_, sg, Q[:, 1])], 1)
        A1, A2 = resample(e1), resample(e2)
        mid = (A1 + A2) / 2; hw = np.linalg.norm(A1 - A2, axis=1) / 2
        mid = cv2.GaussianBlur(mid.reshape(-1, 1, 2), (1, 0), 4).reshape(-1, 2)
        hw = np.convolve(np.pad(hw, 10, mode='edge'), np.hanning(21) / np.hanning(21).sum(), mode='same')[10:-10]
        tg = np.gradient(mid, axis=0); tg /= np.linalg.norm(tg, axis=1, keepdims=True) + 1e-9
        nr = np.stack([tg[:, 1], -tg[:, 0]], 1)
        seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(mid, axis=0), axis=1))]; Ls = seg[-1]
        thick = float(np.ptp(K[:, 1])) / 2 + Ls * 0.012
        turns = max(2.0, Ls / (np.mean(hw) * 2 * math.pi) * 0.35)
        # (22:32: "make separated strains at different timings rising around the blade instead of one connected string") each band broken
        # into short strands, staggered up the blade, each fading in and out on its own and flowing at its own pace
        nu, n_ = 5, 0
        sm = seg / Ls
        # (22:45-22:51: spaced "like the Alduin's bane effect", "gaps larger", "slower when idle", "move up towards the tip") two bands
        # half a turn apart, a turn and a half round the blade like the Bane's, each one unbroken ribbon whose smoke comes in single strands
        # with long gaps between (smokegap), sliding up it to the point - slow at rest (src/WeaponFx.cpp runs it 2.6x through a swing)
        # (Dec 16, 01:24: "all of these weapon visual effects need to be remade. The 12 we made before should be the standard when making
        # the rest") 'wrap': the same bands round any blade or head, each weapon its own material (tex), count, turns, width and pace
        wrap = kind == 'wrap'
        turns_ = turns if wrap else 1.5
        nb = bands if wrap else 2
        nu = 5
        sm = seg / Ls
        for k in range(nb):
            ss = np.linspace(0, 1, 160)
            P, UV, A = grid(len(ss), nu)
            for jv, s_ in enumerate(ss):
                mi = np.array([np.interp(s_, sm, mid[:, 0]), np.interp(s_, sm, mid[:, 1])])
                t_ = np.array([np.interp(s_, sm, tg[:, 0]), np.interp(s_, sm, tg[:, 1])]); t_ /= np.linalg.norm(t_) + 1e-9
                nrm = np.array([t_[1], -t_[0]])
                th = 2 * math.pi * (turns_ * s_ + k / nb)
                rr = (float(np.interp(s_, sm, hw)) * 1.06 + Ls * 0.012) * (radius if wrap else 1.0)
                wid = Ls * 0.05 * (1 - 0.4 * s_) * (width * 1.7 if wrap else 1.0)
                for iu in range(nu):
                    w_ = iu / (nu - 1) - 0.5
                    q = mi + t_ * w_ * wid + nrm * rr * math.cos(th)
                    P[jv, iu] = (q[0], cy + (max(thick * 1.6, rr * 0.5) if wrap else thick * 1.35) * math.sin(th), q[1])
                    UV[jv, iu] = (iu / (nu - 1), (1.0 - s_) * (float(np.clip(Ls / 28.0, 0.7, 2.5)) if wrap else 2.0) + (1.0 / nb) * k)
                    A[jv, iu] = _ramp(s_, 0.12, 0.22) * math.sin(math.pi * iu / (nu - 1)) ** 1.2
            if wrap and tex2 and k % 2:   # (the Eclipse: a second band of its other half, in its own material and colour)
                strip(f'{name}_ext{k}', tex2, P, UV, A, 4.2, 'v', period + 0.8 * k, col=','.join(f'{c:.2f}' for c in (colour2 or colour)))
            elif wrap: strip(f'{name}_ext{k}', tex or 'smokegap', P, UV, A, 4.2, 'v', period + 0.8 * k, palette=palette)
            else: strip(f'{name}_ext{k}', 'smokegap', P, UV, A, 4.2, 'v', 6.0 + 0.8 * k)
    elif kind in ('cast_stars', 'starorbit'):   # the Carian Wand: tiny carian stars drifting round its crystal while it casts (shown only then: _cast)
        R = max(np.ptp(K[:, 0]), H_ * 0.5) * 0.75
        cz = (z0 + z1) / 2
        for k, (tilt, per, rk) in enumerate(((0.3, 5.0, 1.0), (-0.6, -6.5, 1.25), (1.2, 7.5, 0.85))):
            nv, nu = 72, 4
            P, UV, A = grid(nv, nu)
            for jv in range(nv):
                th = 2 * math.pi * jv / (nv - 1)
                for iu in range(nu):
                    w_ = (iu / (nu - 1) - 0.5) * R * 0.6
                    rr = R * rk + w_
                    p0 = np.array([math.cos(th) * rr, math.sin(th) * rr, 0.0])
                    ct, st = math.cos(tilt), math.sin(tilt)
                    P[jv, iu] = np.array([cx, cy, cz]) + np.array([p0[0], p0[1] * ct, p0[1] * st + w_ * 0.5])
                    UV[jv, iu] = (jv / (nv - 1) * 2.0, iu / (nu - 1) * 0.5 + k * 0.25)
                    A[jv, iu] = math.sin(math.pi * iu / (nu - 1)) ** 1.2
            strip(f'{name}_cast{k}', 'stars', P, UV, A, 3.0, 'u', per)
    elif kind == 'ripple':   # the Gravebell: rings of its toll spreading flat round the head, out and gone
        cz = z0 + H_ * 0.45; R = max(np.ptp(K[:, 0]), np.ptp(K[:, 1])) * 0.5
        nv, nu = 20, 73
        P, UV, A = grid(nv, nu)
        for jv in range(nv):
            s_ = jv / (nv - 1); rr = R * (1.05 + 1.6 * s_)
            for iu in range(nu):
                th = 2 * math.pi * iu / (nu - 1)
                P[jv, iu] = (cx + rr * math.cos(th), cy + rr * math.sin(th) * 0.94, cz + rr * math.sin(th) * 0.34)   # (tipped a little toward you)
                UV[jv, iu] = (iu / (nu - 1) * 2, 1 - s_)
                A[jv, iu] = _ramp(s_, 0.15, 0.55)
        strip(f'{name}_ext0', 'rings', P, UV, A, 3.0, 'v', 2.4)
    elif kind == 'twin':   # the Eclipse Edge: a frost band and a sun band wound round the blade, half a turn apart, each rising
        zt = z1 + H_ * 0.06
        for k, (tx_, c_) in enumerate((('wisps', colour), ('sparks', colour2 or colour))):
            nv, nu = 160, 5
            P, UV, A = grid(nv, nu)
            for jv in range(nv):
                s_ = jv / (nv - 1); z = z0 + (zt - z0) * s_
                r = halfw(min(z, z1)) * 1.1 + H_ * 0.015
                th = 2 * math.pi * (1.5 * s_ + k / 2)
                d = np.array([math.cos(th), math.sin(th) * 0.6, 0.0]); d /= np.linalg.norm(d)
                wid = H_ * 0.05 * (1.0 - 0.4 * s_)
                for iu in range(nu):
                    w_ = iu / (nu - 1) - 0.5
                    P[jv, iu] = np.array([cx, cy, z]) + d * r + np.array([0, 0, w_ * wid])
                    UV[jv, iu] = (iu / (nu - 1), (1.0 - s_) * 2.0)
                    A[jv, iu] = _ramp(s_, 0.15, 0.25) * math.sin(math.pi * iu / (nu - 1)) ** 1.2
            strip(f'{name}_ext{k}', tx_, P, UV, A, 2.6, 'v', 4.0 + 0.6 * k, col=','.join(f'{q:.2f}' for q in c_))
    elif kind == 'aura':   # (his pick "Rarity aura + own effect") a fine shimmer of rarity-coloured motes rising slowly round the striking part
        for k, (rk, per) in enumerate(((1.3, 7.0), (1.6, 9.5))):
            nv, nu = 30, 49
            P, UV, A = grid(nv, nu)
            for jv in range(nv):
                s_ = jv / (nv - 1); z = z0 + H_ * (-0.02 + 1.1 * s_)
                r = halfw(min(max(z, z0), z1)) * rk + H_ * 0.03
                for iu in range(nu):
                    th = 2 * math.pi * iu / (nu - 1)
                    P[jv, iu] = (cx + r * math.cos(th), cy + r * math.sin(th), z)
                    UV[jv, iu] = (iu / (nu - 1) * 2 + 0.37 * k, (1 - s_) * H_ / (2 * math.pi * r) * 2)
                    A[jv, iu] = _ramp(s_, 0.2, 0.35)
            strip(f'{name}_ext{k}', 'dust', P, UV, A, 2.0, 'v', per)
    elif kind == 'orbit':
        R = max(np.ptp(K[:, 0]) * 0.5, np.ptp(K[:, 1]), H_ * 0.4) * 1.15   # (just clear of the head itself)
        cz = (z0 + z1) / 2
        for k, (tilt, per) in enumerate(((0.35, 3.2), (-0.5, -4.1))):
            nv, nu = 96, 3
            P, UV, A = grid(nv, nu)
            for jv in range(nv):
                th = 2 * math.pi * jv / (nv - 1)
                for iu in range(nu):
                    w_ = (iu / (nu - 1) - 0.5) * R * 0.32
                    p0 = np.array([math.cos(th) * (R + w_), math.sin(th) * (R + w_), 0.0])
                    ct, st = math.cos(tilt), math.sin(tilt)
                    P[jv, iu] = np.array([cx, cy, cz]) + np.array([p0[0], p0[1] * ct, p0[1] * st + w_ * 0.3])
                    UV[jv, iu] = (jv / (nv - 1) * 2.0, iu / (nu - 1) * 0.25); A[jv, iu] = math.sin(math.pi * iu / (nu - 1)) ** 1.6
            strip(f'{name}_ext{k}', 'sparks', P, UV, A, 3.4, 'u', per)
    pathlib.Path(tempfile.gettempdir(), f'{key}_exterior.json' if tag == 'ext' else f'{key}_{tag}_exterior.json').write_text(json.dumps(strips))
    print(key, 'exterior:', kind, len(strips), 'strips')
    return L


# (Dec 15, 20:57, his notes by number) 4 the Bane's spiral; 5 Whisper Edge "a more subtle weapon effect"; 6 the Fallen Star "tiny pink
# particles that rotate the blade slowly"; 8 the javelin "spectral spiral star looking strains ... twist around the weapon moving towards the
# blade tip"; 9 the scythe and 10 the greatblade "dark purple smoke trails like in the reference image ... animated"; 3 the Carian Wand
# "tiny carian magic stars floating around the animated crystal as the casting animation"; 2 the Wandering Star its corona (kept)
EXTERIOR = {'bane': ('spiral_fire', (1.0, 0.5, 0.15)), 'necroscythe': ('smoke', (0.42, 0.16, 0.7)),
            'bonegreatblade': ('smoke', (0.42, 0.16, 0.7)), 'javelin': ('strands', (0.55, 0.95, 1.0), 1.5), 'carianwand': ('cast_stars', (0.6, 0.75, 1.0)),
            'wanderstarwand': ('corona', (1.0, 0.82, 0.4))}


# (Noah, Dec 18, 02:40: "some of the weapon models head of the weapon looks flat like a pancake but the handle is the size it should be";
# his pick "Real 3D heads" - each head a solid with his picture's detail on its faces) the head (the picture's blade/head faces) given its
# volume: its front and back pushed out by a field of the distance in from its own outline - full depth inside, easing to the outline's
# edge over a bevel, so the picture's detail stays on the faces and on the bevels (never a stretched wall); a mace also gets its head again
# turned a quarter (and an eighth) round its shaft, flanges all round as a mace has
#   (depth as a share of the head's deepest distance in, bevel as a share of it, the extra turns in degrees)
HEAD3D = {'arcanemaul': (0.9, 0.35, (), 'flat'), 'keyhammer': (0.8, 0.35, (), 'flat'), 'fushammer': (0.7, 0.3, (), 'flat'),
          'soulrender': (0.75, 1.0, (90,)), 'bound': (0.7, 1.0, (45, 90, 135)),
          'sealbreaker': (0.4, 1.0, ()), 'fetish': (0.65, 1.0, ()),
          'rapier': (0.32, 1.0, ()),
          # (Dec 18, his "Make sure ALL of the weapon models get a polish": the broad blades read as sheets - 1.6 units thick across 15-34 -
          # given a blade's own section: thickest down the middle, ground straight down to one edge on each side)
          'griefblade': (0.14, 1.0, ()), 'windcutter': (0.14, 1.0, ()), 'glacier': (0.12, 1.0, ()), 'stormblade': (0.15, 1.0, ()),
          'sacrifice': (0.16, 1.0, ()), 'eclipse': (0.18, 1.0, ()), 'mistblade': (0.2, 1.0, ()), 'nightcaller': (0.14, 1.0, ())}   # (Dec 18, his prompt: "a blade thick enough to give it cracks" - a diamond-thick blade, ground to its edges)


def head3d(key, body, isb, nf, opt):
    import math
    depth_k, bevel_k, turns = opt[:3]; flat = len(opt) > 3 and opt[3] == 'flat'
    V, N, UV, F = body['V'].copy(), body['N'].copy(), body['UV'], np.asarray(body['F'])
    hv = np.unique(F[isb])
    if not len(hv): return body, isb, nf
    rng_ = np.ptp(V[hv], 0); th = int(np.argmin(rng_)); a0, a1 = [i for i in range(3) if i != th]
    P2 = V[:, [a0, a1]]
    lo = P2[hv].min(0) - 1; hi = P2[hv].max(0) + 1
    sc = 1600.0 / float((hi - lo).max())
    img = np.zeros((int((hi[1] - lo[1]) * sc) + 4, int((hi[0] - lo[0]) * sc) + 4), np.uint8)
    for t in F[isb]: cv2.fillPoly(img, [np.round((P2[t] - lo) * sc).astype(np.int32)], 1)
    img = cv2.morphologyEx(img, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    dist = cv2.distanceTransform(img, cv2.DIST_L2, 5) / sc
    dmax = float(dist.max()); T = depth_k * dmax; b = max(1e-3, bevel_k * dmax)
    q = np.clip(np.round((P2[hv] - lo) * sc).astype(int), 0, [img.shape[1] - 1, img.shape[0] - 1])
    d = dist[q[:, 1], q[:, 0]]
    u = np.clip(d / b, 0, 1); s_ = u if flat else np.sin(u * math.pi / 2)   # (a round bevel; a hammer's a straight chamfer up to flat faces - a block, never a lump)
    push = T * s_
    c0 = float(np.median(V[hv, th]))
    sgn = np.sign(V[hv, th] - c0); sgn[sgn == 0] = 1
    V[hv, th] += sgn * push
    # normals from the field's slope: tilted out toward the outline on the bevels
    gy, gx = np.gradient(cv2.GaussianBlur(dist, (0, 0), 2.0) * sc)
    du = ((u < 1) / b if flat else np.cos(u * math.pi / 2) * math.pi / 2 / b) * T
    gxq = gx[q[:, 1], q[:, 0]]; gyq = gy[q[:, 1], q[:, 0]]
    nrm = np.zeros((len(hv), 3)); nrm[:, th] = sgn; nrm[:, a0] = -gxq * du * sgn * sgn; nrm[:, a1] = -gyq * du * sgn * sgn
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-9
    N[hv] = nrm
    print(f'{key}: head3d depth {2 * T:.1f} (deepest {dmax:.1f}, bevel {b:.1f}), thickness axis {th}')
    body = dict(body); body['V'] = V; body['N'] = N
    if turns:
        # the head again, turned round the shaft (the length axis: the head's long axis across the turns is a0/a1 - the one through x = 0)
        ln = a1 if np.ptp(V[:, a1]) > np.ptp(V[:, a0]) else a0; ac = a0 if ln == a1 else a1
        front = np.arange(len(F)) < nf
        Fh = F[isb]; ids = np.unique(Fh); re = -np.ones(len(V), int); re[ids] = np.arange(len(ids))
        addV, addN, addUV, addFf, addFb = [], [], [], [], []
        base = len(V)
        for k_, ang in enumerate(turns):
            ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
            Vr = V[ids].copy(); Nr = N[ids].copy()
            for A_ in (Vr, Nr):
                x_, z_ = A_[:, ac].copy(), A_[:, th].copy()
                A_[:, ac] = x_ * ca - z_ * sa; A_[:, th] = x_ * sa + z_ * ca
            off = base + sum(len(a) for a in addV)
            addV.append(Vr); addN.append(Nr); addUV.append(UV[ids])
            addFf.append(re[F[front & isb]] + off); addFb.append(re[F[~front & isb]] + off)
        V2 = np.vstack([V] + addV); N2 = np.vstack([N] + addN); UV2 = np.vstack([UV] + addUV)
        Ff, Fb = F[front], F[~front]
        F2 = np.vstack([Ff] + addFf + [Fb] + addFb)
        isb2 = np.r_[isb[front], np.ones(sum(len(a) for a in addFf), bool), isb[~front], np.ones(sum(len(a) for a in addFb), bool)]
        nf = len(Ff) + sum(len(a) for a in addFf)
        body['V'], body['N'], body['UV'], body['F'] = V2, N2, UV2, F2
        isb = isb2
    return body, isb, nf



# (Noah, Dec 18, from the Blender turntables: "A lot of the models look unfinished or refined like the side view shows a hard line from the
# hilt to the blade and the blade needs to come to a sharp edge since it's a blade and the handle should match the blade so it looks like a
# real usable weapon" - his pick "Every bladed weapon"; and the hammers "Still too thin / flat, Sides smeared, Edges too soft / blobby, Shape
# doesn't match picture") the whole flat body made a solid, not a lens:
#   the blade (the picture's blade faces) a ground blade - straight bevels from one keen edge up to a ridge or flat, a set share of its width;
#   the hilt's fittings (guard, ferrule, pommel - everything flat that isn't blade or lathe-turned grip) as thick as the turned grip, with
#   real side walls and a small chamfer, never a paper-thin disc beside the round handle; the two ramp into each other over a short length
#   (a ricasso), no hard line between them; a hammer's head a true block (walls as tall as the head is deep, crisp chamfered corners).
#   The walls take the picture from just inside the outline, folded at their middle - the part's own material at its own scale, never a
#   smear of its rim pulled long.
#   mode 'blade': bk = blade half-thickness as a share of the blade's deepest distance in; mode 'block': depth the same for a head block
SOLID = {k: dict(mode='blade', bk=v) for k, v in {
    'necroscythe': 0.16, 'bonegreatblade': 0.18, 'bane': 0.18, 'javelin': 0.2, 'pistonlance': 0.3, 'whisperedge': 0.16, 'fallenstar': 0.2,
    'eclipse': 0.18, 'dragonslayer': 0.2, 'glacier': 0.14, 'sacrifice': 0.18, 'rapier': 0.3, 'mistblade': 0.2, 'windcutter': 0.15,
    'riverstone': 0.16, 'wyrmtooth': 0.2, 'bonereaper': 0.16, 'nightcaller': 0.15, 'griefblade': 0.15, 'stormblade': 0.16}.items()}
SOLID['bane'].update(hmax=6.5, hk=0.8)   # (Dec 20: the Bane's guard and skull given depth)
SOLID['dragonslayer']['fit'] = 0.7   # (a katana's tsuba: a plate, thinner than the grip; Dec 20 "Keep circle, cleaner" - thicker, so the ring and dragon read in 3D)
SOLID['pistonlance']['cut'] = 45.0; SOLID['javelin']['cut'] = 26.0; SOLID['fallenstar']['cut'] = 5.0   # (no guard: the spearhead's broad base and the dagger's swelling blade are blade)
SOLID.update({k: dict(mode='block', depth=v) for k, v in {'arcanemaul': 0.55, 'keyhammer': 0.5, 'fushammer': 0.55}.items()})   # (Dec 18: "Head too deep / boxy")


SIDEVIEW = {'fushammer': ('fushammer_side', 'top'), 'keyhammer': ('keyhammer_side', 'left'), 'arcanemaul': ('arcanemaul_side', 'left'),
            'whisperedge': ('whisperedge_side', 'right')}

SIDEVIEW_SECTION = {'keyhammer': 'cross'}


def side_profile(key, y0, y1):
    """(Noah, Dec 18, 15:08: "make the 11labs generations front, back, and sides so we don't have to work as hard on the models") the
    weapon's side view (references/views/<key>_side.png, its head at the end named): cut from its grey backdrop and turned head-up, its
    rows laid on the model's length y1 (head) .. y0 (foot). Returns (ys, half, mid, scale, img): for each row its y, the half-depth in
    model units, the row's middle column, units per pixel, and the turned picture (the walls' own texture)"""
    fn, end = SIDEVIEW[key]
    im = cv2.imread(str(ROOT / 'references' / 'views' / (fn + '.png')))
    if end == 'left': im = cv2.rotate(im, cv2.ROTATE_90_CLOCKWISE)
    elif end == 'right': im = cv2.rotate(im, cv2.ROTATE_90_COUNTERCLOCKWISE)
    cache = ROOT / 'build' / 'views' / (fn + '_up4.png')
    if cache.exists(): im = cv2.imread(str(cache))
    else:   # (cut close round the weapon and upscaled 4x, so its sides carry the picture's full detail - never a 1K render stretched)
        lab = cv2.cvtColor(im, cv2.COLOR_BGR2LAB).astype(np.float32); bg = np.median(np.concatenate([lab[:6].reshape(-1, 3), lab[-6:].reshape(-1, 3)]), 0)
        mm = np.linalg.norm(lab - bg, axis=-1) > 14; rr = np.nonzero(mm.any(1))[0]; cc = np.nonzero(mm.any(0))[0]
        im = im[max(0, rr.min() - 10):rr.max() + 11, max(0, cc.min() - 14):cc.max() + 15]
        import refbuild; im = refbuild.up4s(np.ascontiguousarray(im))
        cache.parent.mkdir(parents=True, exist_ok=True); cv2.imwrite(str(cache), im)
    lab = cv2.cvtColor(im, cv2.COLOR_BGR2LAB).astype(np.float32)
    bd = np.concatenate([lab[:6].reshape(-1, 3), lab[-6:].reshape(-1, 3), lab[:, :6].reshape(-1, 3), lab[:, -6:].reshape(-1, 3)])
    bg = np.median(bd, 0); d = np.linalg.norm(lab - bg, axis=-1)
    m = (d > max(9.0, np.percentile(np.linalg.norm(bd - bg, axis=-1), 99.5) + 3)).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((7, 7), np.uint8)); m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((13, 13), np.uint8))
    n_, lb_, st_, _ = cv2.connectedComponentsWithStats(m); m = (lb_ == 1 + int(np.argmax(st_[1:, cv2.CC_STAT_AREA]))).astype(np.uint8)
    ff = m.copy(); h_, w_ = m.shape; msk = np.zeros((h_ + 2, w_ + 2), np.uint8); cv2.floodFill(ff, msk, (0, 0), 2); m[ff == 0] = 1
    rows = np.nonzero(m.any(1))[0]; r0, r1 = rows.min(), rows.max()
    scale = (y1 - y0) / float(r1 - r0)
    half = np.zeros(h_); mid = np.full(h_, w_ / 2.0)
    for r in range(r0, r1 + 1):
        c = np.nonzero(m[r])[0]
        if len(c): half[r] = 0.5 * (c.max() - c.min() + 1) * scale; mid[r] = 0.5 * (c.max() + c.min())
    half = cv2.medianBlur(half.astype(np.float32).reshape(-1, 1), 5).ravel()
    half = np.convolve(half, np.ones(9) / 9, 'same')
    ys = y1 - (np.arange(h_) - r0) * scale
    print(f'{key}: side view {fn} rows {r0}-{r1}, depth up to {2 * half.max():.2f}')
    return ys, half, mid, scale, im


def side_view_texture(name, im, g, height_to_normal, ref=None):
    """the walls' texture: the side view itself, its fine detail kept and sharpened, at up to 1024 x 4096"""
    h_, w_ = im.shape[:2]; k = min(4096 / h_, 1024 / w_) * 2
    if ref is not None:   # (its colour matched to his front picture's: the same iron and bone, never a lighter render of them)
        def stats(a):
            a = a.astype(np.float32); e = np.concatenate([a[:8].reshape(-1, 3), a[-8:].reshape(-1, 3), a[:, :8].reshape(-1, 3), a[:, -8:].reshape(-1, 3)])
            bg = np.median(e, 0); a = a.reshape(-1, 3)
            sel = a[np.linalg.norm(a - bg, axis=1) > 18]; return sel.mean(0), sel.std(0) + 1e-3
        mr, sr = stats(ref); mi, si = stats(im)
        im = np.clip((im.astype(np.float32) - mi) * (sr / si) + mr, 0, 255)
    T = cv2.resize(im, (int(w_ * k) // 4 * 4 or 4, int(h_ * k) // 4 * 4 or 4), interpolation=cv2.INTER_LANCZOS4).astype(np.float32)
    T = cv2.resize(T, (min(1024, T.shape[1]), min(4096, T.shape[0])), interpolation=cv2.INTER_AREA)
    T = np.clip(T + 0.5 * (T - cv2.GaussianBlur(T, (0, 0), 1.5)), 0, 255)
    hgt = cv2.GaussianBlur(T.mean(-1), (0, 0), 1.0) / 255.0
    nrm = height_to_normal(hgt * 50, 1.0)
    SD = g.save(T, f'{name}_side_d.dds'); SN = g.save(np.dstack([nrm, np.full(hgt.shape, 120.0)]), f'{name}_side_n.dds', True)
    print(f'{name}: walls from its side view, {T.shape[1]}x{T.shape[0]}')
    return f'diffuse={SD} normal={SN} spec=1.0 gloss=45 alpha=0 doublesided=1'


def cross_plate(sv_, ytop, t, xa):
    """the side view's head as a plate across the front one: its outline from the side picture (above the grip's top), a front and back
    face t either side of the handle's axis, and its rim walls - textured from the side picture itself"""
    from scipy.spatial import Delaunay
    ys, half, mid, scl, im = sv_
    lab = cv2.cvtColor(im, cv2.COLOR_BGR2LAB).astype(np.float32)
    bd = np.concatenate([lab[:6].reshape(-1, 3), lab[-6:].reshape(-1, 3), lab[:, :6].reshape(-1, 3), lab[:, -6:].reshape(-1, 3)])
    bg = np.median(bd, 0); m = (np.linalg.norm(lab - bg, axis=-1) > max(9.0, np.percentile(np.linalg.norm(bd - bg, axis=-1), 99.5) + 3)).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((7, 7), np.uint8)); m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((13, 13), np.uint8))
    rows = np.arange(m.shape[0]); m[ys < ytop + 0.3] = 0
    n_, lb_, st_, _ = cv2.connectedComponentsWithStats(m); m = (lb_ == 1 + int(np.argmax(st_[1:, cv2.CC_STAT_AREA]))).astype(np.uint8)
    m = cv2.erode(m, np.ones((11, 11), np.uint8))   # (its rim a couple of pixels in: the picture's own metal, never the grey backdrop)
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); c = max(cs, key=cv2.contourArea)
    c = cv2.approxPolyDP(c, 3.0, True)[:, 0, :].astype(np.float64)
    gx, gy = np.meshgrid(np.arange(0, m.shape[1], 20), np.arange(0, m.shape[0], 20))
    gp = np.c_[gx.ravel(), gy.ravel()]; gp = gp[m[gp[:, 1], gp[:, 0]] > 0]
    gp = gp[np.array([cv2.pointPolygonTest(c.astype(np.float32), (float(a), float(b)), True) > 8 for a, b in gp])] if len(gp) else gp
    P = np.vstack([c, gp]); tri = Delaunay(P).simplices
    cen = P[tri].mean(1); keep = np.array([cv2.pointPolygonTest(c.astype(np.float32), (float(a), float(b)), False) >= 0 for a, b in cen])
    tri = tri[keep]
    r_ = P[:, 1]; yv = np.interp(r_, rows, ys); midv = np.interp(r_, rows, mid); zv = (P[:, 0] - midv) * scl
    uv = np.c_[P[:, 0] / im.shape[1], P[:, 1] / im.shape[0]]
    n = len(P); V = np.vstack([np.c_[np.full(n, xa + t), yv, zv], np.c_[np.full(n, xa - t), yv, zv]])
    N = np.vstack([np.tile([1.0, 0, 0], (n, 1)), np.tile([-1.0, 0, 0], (n, 1))]); U = np.vstack([uv, uv])
    F = [tri, tri[:, ::-1] + n]
    # rim walls along the outline (the first len(c) points, in order)
    k = len(c); a = np.arange(k); b = (a + 1) % k
    F.append(np.c_[a, b, a + n]); F.append(np.c_[b, b + n, a + n])
    F = np.vstack(F)
    # front faces wound to face +x
    e = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); want = np.where(np.arange(len(F)) < len(tri), 1.0, -1.0)
    flip = np.zeros(len(F), bool); flip[:2 * len(tri)] = (e[:2 * len(tri), 0] * np.r_[np.ones(len(tri)), -np.ones(len(tri))]) < 0
    F[flip] = F[flip][:, ::-1]
    print(f'cross plate: {len(tri)} face triangles, {k} rim points, {2 * t:.2f} thick')
    return V, N, U, F


def solidify(key, body, isb, nf, grip, cfg):
    import math
    w = W[key]
    V, N, UV, F = body['V'].copy(), body['N'].copy(), body['UV'].copy(), np.asarray(body['F'])
    nv = len(V) // 2
    assert len(V) == 2 * nv and len(F) == 2 * nf and F[:nf].max() < nv, 'solidify runs on the plain slab only'
    Ff = F[:nf]; isbf = isb[:nf]
    P2 = V[:nv, :2]
    lo = P2.min(0) - 2; hi = P2.max(0) + 2
    sc = min(32.0, 7000.0 / float((hi - lo).max()))
    Hh, Ww = int((hi[1] - lo[1]) * sc) + 4, int((hi[0] - lo[0]) * sc) + 4
    tri = lambda T: [np.round((P2[t] - lo) * sc).astype(np.int32) for t in T]
    img = np.zeros((Hh, Ww), np.uint8); cv2.fillPoly(img, tri(Ff), 1)
    img = cv2.morphologyEx(img, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    bim = np.zeros((Hh, Ww), np.uint8)
    if cfg['mode'] == 'blade':
        # the blade is what stands beyond the hilt: the picture's blade outline often takes in the guard too, so the guard is found from
        # the width along the length - above the grip's top, the widest band near it (a guard is wider than the blade past it); a weapon
        # with no guard (spear, scythe, axe head) keeps only a short socket band. Everything below the grip (the pommel) is a fitting.
        gtop = float(grip['V'][:, 1].max()) if grip is not None else float(P2[:, 1].min())
        cut = cfg.get('cut')
        if cut is None:
            ys = np.arange(gtop - 1.0, P2[:, 1].max(), 0.5)
            wid = np.array([np.ptp(P2[(P2[:, 1] >= y) & (P2[:, 1] < y + 0.5), 0]) if ((P2[:, 1] >= y) & (P2[:, 1] < y + 0.5)).sum() > 1 else 0.0 for y in ys])
            n3 = max(4, int(0.3 * len(ys))); i0 = int(np.argmax(wid[:n3])); wmax = wid[i0]
            beyond = wid[i0:][wid[i0:] > 0]
            cut = gtop + 1.5
            if wmax > 1.4 * np.median(beyond) if len(beyond) else False:
                after = np.nonzero(wid[i0:] < 0.65 * wmax)[0]
                if len(after): cut = float(ys[i0 + after[0]]) + 0.25
        cy_ = P2[Ff].mean(1)[:, 1]
        bsel = isbf & (cy_ > cut)
        print(f'{key}: blade from y {cut:.1f} (grip top {gtop:.1f})')
    else:
        bsel = isbf
    if bsel.any(): cv2.fillPoly(bim, tri(Ff[bsel]), 1)
    dist = cv2.distanceTransform(img, cv2.DIST_L2, 5) / sc
    s1 = max(1.0, 1.2 * sc)
    wr = np.clip(cv2.GaussianBlur(bim.astype(np.float32), (0, 0), s1) / np.maximum(cv2.GaussianBlur(img.astype(np.float32), (0, 0), s1), 0.05), 0, 1)
    wr = wr * wr * (3 - 2 * wr)
    r_ = max(1, int(1.6 * sc)); dloc = cv2.dilate(dist, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r_ + 1, 2 * r_ + 1)))
    # (the lathe's last rows reached into the guard's own width in the picture: a wide thin disc stood between the grip and the guard -
    # its end rings held to the grip's own radius just short of them, at both ends where a flat fitting meets it)
    if grip is not None:
        Gv = grip['V']; yy_ = np.round(Gv[:, 1], 3); uy = np.unique(yy_)
        cxr = {y: (Gv[yy_ == y, 0].mean(), np.hypot(Gv[yy_ == y, 0] - Gv[yy_ == y, 0].mean(), Gv[yy_ == y, 2]).max()) for y in uy}
        def clampend(sel_end, yref):
            ref = cxr[uy[np.argmin(np.abs(uy - yref))]][1]
            for y in uy[sel_end(uy)]:
                c_, r_ = cxr[y]
                if r_ > 1.1 * ref:
                    m_ = yy_ == y; f_ = 1.1 * ref / r_
                    Gv[m_, 0] = c_ + (Gv[m_, 0] - c_) * f_; Gv[m_, 2] *= f_
        gt_, gb_ = uy.max(), uy.min()
        clampend(lambda u: u > gt_ - 1.2, gt_ - 1.7)
        if P2[:, 1].min() < gb_ - 0.5: clampend(lambda u: u < gb_ + 1.2, gb_ + 1.7)
    # the grip's own radius (a turned ring's |z| has its median at 0.707 of it)
    if grip is not None: gr = float(np.median(np.abs(grip['V'][:, 2]))) / 0.707
    else: gr = w['body']
    # (Dec 20, his: Alduin's Bane "doesn't look 3D around the hilt" - its wide wing guard and dragon skull were a 4.6-unit plate, gone
    # edge-on) hmax/hk: fittings allowed thicker than the grip, their depth growing with the distance in from their outline - a domed
    # skull in the middle, the wings tapering thin to their tips
    Hg = float(np.clip(gr * 0.95, 0.8, cfg.get('hmax', 3.2))) * cfg.get('fit', 1.0)
    Hloc = np.clip(dloc * cfg.get('hk', 1.15), 0.4 * Hg, Hg)
    hr_f = 0.72 * Hloc; cf = 0.35
    hf = hr_f + (Hloc - hr_f) * np.clip(dist / cf, 0, 1)
    dmb = float(dist[bim > 0].max()) if bim.any() else 1.0
    if cfg['mode'] == 'blade':
        Hb = cfg['bk'] * dmb; sl = Hb / (0.9 * dmb)
        hb = np.minimum(dist * sl, Hb)
        tag = f'blade {2 * Hb:.2f} thick (width {2 * dmb:.1f})'
    else:
        # (Dec 18, ~14:00, his notes on the hammers: "Head too deep / boxy, Spikes and horns look wrong, Side walls look bad, Head not like
        # the picture" - his pick "Hand-model each head") the head split into its own body - what's left of it opened by a third of its
        # height - and the horns, spikes and fins off it: the body a block half as deep as the head is tall, with straight walls and a crisp
        # chamfer; every horn and spike round in section (as thick as it is wide, easing to its point), never a slab; the walls their own
        # metal (a tile cut from the head's plainest metal, at its true scale - game_voidreaper's _side shape), never the face stretched
        Hb = cfg['depth'] * dmb; cb = max(0.15, 0.06 * Hb)
        ro_ = max(1, int(cfg.get("open", 0.15) * dmb * sc))   # (only what is thinner than this is a horn or spike: the head keeps its own crisp corners)
        core_ = cv2.morphologyEx(bim, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * ro_ + 1, 2 * ro_ + 1)))
        cw_ = np.clip(cv2.GaussianBlur(core_.astype(np.float32), (0, 0), max(1.0, 0.15 * sc)) * 1.6 - 0.3, 0, 1)
        r1_ = max(1, int(1.2 * sc)); dl_ = cv2.dilate(dist * (bim > 0), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r1_ + 1, 2 * r1_ + 1)))
        horn_ = np.sqrt(np.clip(dist * (2 * dl_ - dist), 0, None)) * 0.95
        hr_c = 0.92 * Hb
        hcore_ = hr_c + (Hb - hr_c) * np.clip(dist / cb, 0, 1)
        hb = cw_ * hcore_ + (1 - cw_) * np.minimum(horn_, hcore_)
        hr_b = cw_ * hr_c
        tag = f'block {2 * Hb:.2f} deep (head {2 * dmb:.1f}), horns round'
    sv_ = None
    if key in SIDEVIEW and os.environ.get('COA_NOSIDE') != '1':
        # (Dec 18: the depth at every point along the weapon from his side view - where the two views agree - not guessed from the front)
        y0_ = float(P2[:, 1].min()); y1_ = float(P2[:, 1].max())
        if grip is not None: y0_ = min(y0_, float(grip['V'][:, 1].min())); y1_ = max(y1_, float(grip['V'][:, 1].max()))
        sv_ = side_profile(key, y0_, y1_)
        ry_ = lo[1] + (np.arange(Hh) + 0.5) / sc
        HS = np.maximum(np.interp(ry_, sv_[0][::-1], sv_[1][::-1]), 0.15)[:, None]
        if SIDEVIEW_SECTION.get(key) == 'cross':
            # (the Keyhammer's head is a fan of fins all round: the front picture's fins stay a thin plate, and the side view's fins are a
            # second plate across it - the two pictures each seen face-on from their own side, crossing at the handle)
            gy_ = float(grip['V'][:, 1].max()) if grip is not None else 0.0
            tf_ = float(np.interp(gy_ - 1.0, sv_[0][::-1], sv_[1][::-1])) * 0.7
            HS = np.where(ry_[:, None] > gy_ + 0.3, np.minimum(HS, tf_), HS)
        if SIDEVIEW_SECTION.get(key) == 'round':
            # (a head that flares out all round - the Keyhammer's fan of fins: where only front and side are known, each slice is the oval
            # that fits both, never the box between them, which reads as a flat mushroom)
            xs_ = np.arange(Ww)[None, :]; inside_ = img > 0
            l_ = np.where(inside_.any(1), np.argmax(inside_, 1), 0); r_ = np.where(inside_.any(1), Ww - 1 - np.argmax(inside_[:, ::-1], 1), 1)
            xc_ = (0.5 * (l_ + r_))[:, None]; hx_ = np.maximum(0.5 * (r_ - l_), 1)[:, None]
            HS = np.maximum(HS * np.sqrt(np.clip(1 - ((xs_ - xc_) / hx_) ** 2, 0.04, 1)), 0.15)
        if cfg['mode'] == 'blade':
            hb = np.minimum(dist * sl, HS)
        else:
            hcore_ = HS * (0.9 + 0.1 * np.clip(dist / cb, 0, 1)); hb = cw_ * hcore_ + (1 - cw_) * np.minimum(horn_, hcore_); hr_b = cw_ * 0.9 * HS
        hf = HS * (0.85 + 0.15 * np.clip(dist / cf, 0, 1)); hr_f = 0.85 * HS * np.ones_like(dist)
        tag += ', depth from its side view'
    Hr = (wr * hb + (1 - wr) * hf) * (img > 0)
    Hs = cv2.GaussianBlur(Hr, (0, 0), 0.6)
    gy, gx = np.gradient(Hs * 1.0); gx *= sc; gy *= sc   # (slope in units per unit)
    dgy, dgx = np.gradient(cv2.GaussianBlur(dist, (0, 0), 1.0))
    q = np.clip(np.round((P2 - lo) * sc).astype(int), 0, [Ww - 1, Hh - 1])
    hv = Hr[q[:, 1], q[:, 0]]; wv = wr[q[:, 1], q[:, 0]]
    # (the raised detail kept: skull domes, carvings - what stood above the old body's own plateau)
    oldZ = np.abs(V[:nv, 2]); base = wv * w['blade'] + (1 - wv) * w['body']
    extra = 0.8 * np.maximum(0, oldZ - base) * (1 - 0.6 * wv)
    E = np.sort(np.concatenate([Ff[:, [0, 1]], Ff[:, [1, 2]], Ff[:, [2, 0]]]), 1)
    ue, cnt = np.unique(E, axis=0, return_counts=True); rimv = np.unique(ue[cnt == 1])
    extra[rimv] = 0.0
    hv[rimv] = (wv * (hr_b[q[:, 1], q[:, 0]] if cfg['mode'] == 'block' else 0.0) + (1 - wv) * hr_f[q[:, 1], q[:, 0]])[rimv]
    hz = hv + extra
    V[:nv, 2] = hz; V[nv:, 2] = -hz
    nx = -gx[q[:, 1], q[:, 0]]; ny = -gy[q[:, 1], q[:, 0]]
    nrm = np.stack([nx, ny, np.ones(nv)], 1); nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
    N[:nv] = nrm; N[nv:] = nrm * [1, 1, -1]
    # the walls: along the front face's open rim, from its front vertex to its back one, folded picture
    A_ = np.c_[P2, np.ones(nv)]; J, *_ = np.linalg.lstsq(A_, UV[:nv], rcond=None)   # (uv from x, y: J[:2] the 2x2)
    nin = np.stack([dgx[q[:, 1], q[:, 0]], dgy[q[:, 1], q[:, 0]]], 1); nin /= np.linalg.norm(nin, axis=1, keepdims=True) + 1e-9
    # edges in the front faces' own winding
    Ed = np.concatenate([Ff[:, [0, 1]], Ff[:, [1, 2]], Ff[:, [2, 0]]])
    key_ = np.sort(Ed, 1); _, inv, c2 = np.unique(key_, axis=0, return_inverse=True, return_counts=True)
    redges = Ed[c2[np.asarray(inv).ravel()] == 1]
    ROWS = (0.0, 0.5, 1.0)
    newV, newN, newUV, newF, newB = [], [], [], [], []
    vmap = {}
    def wvert(a, t):
        k_ = (a, t)
        if k_ in vmap: return vmap[k_]
        h = hv[a]; s = 2 * h * min(t, 1 - t)
        uv = UV[a] + (J[:2].T @ (nin[a] * s))
        newV.append([P2[a, 0], P2[a, 1], h * (1 - 2 * t)]); newN.append([-nin[a, 0], -nin[a, 1], 0.0]); newUV.append(uv)
        vmap[k_] = nv * 2 + len(newV) - 1
        return vmap[k_]
    newW = []
    side = cfg['mode'] == 'block' or sv_ is not None
    arc = {}
    if side:   # (the rim walked loop by loop: each wall's u its distance round the rim, its v across the thickness - a tile repeating at its own scale)
        nxt = {int(a): int(b) for a, b in redges}
        for a0_ in list(nxt):
            if a0_ in arc: continue
            a_, L_ = a0_, 0.0
            while a_ not in arc and a_ in nxt:
                arc[a_] = L_; b_ = nxt[a_]; L_ += float(np.linalg.norm(P2[b_] - P2[a_])); a_ = b_
    TILE = 5.0
    def sidev(a, z, u):
        if sv_ is not None:   # (the side view's own pixel for this height along the weapon and this depth)
            ys_, _, mid_, svs_, im_ = sv_; r_ = float(np.interp(P2[a, 1], ys_[::-1], np.arange(len(ys_))[::-1]))
            if abs(nin[a, 1]) > 0.6 and cfg['mode'] == 'block':   # (a wall facing along the handle - a head's top or underside: the side view
                # shows it only as a line, so its texture walks into the head's own metal and back, never one row stretched)
                bnd_ = max(8.0, 0.8 * hv[a] / svs_); q_ = (u / svs_) % (2 * bnd_); r_ -= np.sign(nin[a, 1]) * (bnd_ - abs(q_ - bnd_))
            c_ = float(np.interp(r_, np.arange(len(mid_)), mid_)) + z / svs_
            uv_ = [c_ / im_.shape[1], r_ / im_.shape[0]]
        else: uv_ = [u / TILE, z / TILE]
        newV.append([P2[a, 0], P2[a, 1], z]); newN.append([-nin[a, 0], -nin[a, 1], 0.0]); newUV.append(uv_)
        return nv * 2 + len(newV) - 1
    for a, b in redges:
        if hv[a] < 0.03 and hv[b] < 0.03: continue
        if side and (sv_ is not None or (wv[a] > 0.5 and wv[b] > 0.5)):
            ua = arc.get(int(a), 0.0); ub = ua + float(np.linalg.norm(P2[b] - P2[a]))
            a0, b0, a1, b1 = sidev(a, hv[a], ua), sidev(b, hv[b], ub), sidev(a, -hv[a], ua), sidev(b, -hv[b], ub)
            newF += [[a0, a1, b0], [b0, a1, b1]]; newB += [True] * 2; newW += [True] * 2
            continue
        for t0, t1 in zip(ROWS[:-1], ROWS[1:]):
            a0, b0, a1, b1 = wvert(a, t0), wvert(b, t0), wvert(a, t1), wvert(b, t1)
            newF += [[a0, a1, b0], [b0, a1, b1]]
            newB += [bool(wv[a] > 0.5)] * 2; newW += [False] * 2
    if newF:
        NV = np.array(newV); NF = np.array(newF)
        # (wound outward: a wall's normal along its rim's outward direction)
        Vall = np.vstack([V, NV])
        e1 = Vall[NF[:, 1]] - Vall[NF[:, 0]]; e2 = Vall[NF[:, 2]] - Vall[NF[:, 0]]; fn = np.cross(e1, e2)
        on = np.array(newN)[NF[:, 0] - 2 * nv]
        flip = (fn * on).sum(1) < 0
        NF[flip] = NF[flip][:, ::-1]
        V = Vall; N = np.vstack([N, np.array(newN)]); UV = np.vstack([UV, np.array(newUV)])
        F = np.vstack([F, NF]); isb = np.r_[isb, np.array(newB, bool)]
    if sv_ is not None and SIDEVIEW_SECTION.get(key) == 'cross':
        CV, CN, CU, CF = cross_plate(sv_, gy_, tf_, float(grip['V'][:, 0].mean()) if grip is not None else 0.0)
        o_ = len(V); V = np.vstack([V, CV]); N = np.vstack([N, CN]); UV = np.vstack([UV, CU]); F = np.vstack([F, CF + o_])
        isb = np.r_[isb, np.zeros(len(CF), bool)]; newW += [True] * len(CF); newF += [None] * len(CF)
        tag += f', crossed by its side view ({len(CF)} triangles)'
    print(f'{key}: solid - {tag}, fittings {2 * Hg:.2f} thick (grip r {gr:.2f}), {len(newF)} wall triangles')
    body = dict(body); body['V'] = V; body['N'] = N; body['UV'] = UV; body['F'] = F
    if side and any(newW):
        body['iswall'] = np.r_[np.zeros(len(F) - len(newW), bool), np.array(newW, bool)]
        if cfg['mode'] == 'block':
            qc_ = np.clip(np.round((P2[F[:nf]].mean(1) - lo) * sc).astype(int), 0, [Ww - 1, Hh - 1])
            deep_ = (cw_[qc_[:, 1], qc_[:, 0]] > 0.9) & (dist[qc_[:, 1], qc_[:, 0]] > 0.35 * dmb)   # (well inside the head: its plain metal, never the inpainted surround)
            body['side_uv'] = UV[np.unique(F[:nf][deep_])]
        if sv_ is not None: body['side_img'] = np.ascontiguousarray(sv_[4][..., ::-1])
    return body, isb, nf



def side_texture(name, col, uvs, g, height_to_normal, n=600):
    """the walls' own metal: the plainest patch of the head's metal in his picture (least fine detail, a middle shade), made to repeat
    seamlessly (crossfaded with itself turned half a tile), sharpened at 1024 - a tile the walls repeat at their own scale"""
    col = np.asarray(col, np.float32); H, W = col.shape[:2]
    lum = col.mean(-1); hf = np.abs(lum - cv2.GaussianBlur(lum, (0, 0), 3))
    s = int(max(48, min(H, W) * 0.07)); s -= s % 2
    rng = np.random.default_rng(7); best = None
    pick = uvs[rng.choice(len(uvs), min(n, len(uvs)), replace=False)]
    lv_ = lum[np.clip((pick[:, 1] * H).astype(int), 0, H - 1), np.clip((pick[:, 0] * W).astype(int), 0, W - 1)]
    lo_, hi_ = np.percentile(lv_, 30), np.percentile(lv_, 80)   # (a middle shade of the head itself - never the surround's)
    for uv in pick:
        x, y = int(uv[0] * W) - s // 2, int(uv[1] * H) - s // 2
        if x < 0 or y < 0 or x + s > W or y + s > H: continue
        m_ = lum[y:y + s, x:x + s].mean()
        if not (lo_ <= m_ <= hi_): continue
        sat_ = (col[y:y + s, x:x + s].max(-1) - col[y:y + s, x:x + s].min(-1)).mean()   # (never a patch tinted by drawn glow)
        sc_ = hf[y:y + s, x:x + s].mean() + 0.02 * lum[y:y + s, x:x + s].std() + 0.08 * sat_
        if best is None or sc_ < best[0]: best = (sc_, x, y)
    if best is None: x, y = W // 2 - s // 2, H // 2 - s // 2
    else: _, x, y = best
    P = col[y:y + s, x:x + s]
    yy, xx = np.mgrid[0:s, 0:s] / s
    w_ = (np.sin(np.pi * yy) * np.sin(np.pi * xx))[..., None] ** 0.5
    # (Dec 18: a busy patch repeated read as stripes - the walls are plain forged metal: the patch's own colour, its fine grain kept faint)
    P = cv2.GaussianBlur(P, (0, 0), s / 6.0) + 0.35 * (P - cv2.GaussianBlur(P, (0, 0), 2.0))
    T = P * w_ + np.roll(np.roll(P, s // 2, 0), s // 2, 1) * (1 - w_)
    T = cv2.resize(T, (1024, 1024), interpolation=cv2.INTER_CUBIC)
    T = np.clip(T + 0.6 * (T - cv2.GaussianBlur(T, (0, 0), 2.0)), 0, 255)
    hgt = cv2.GaussianBlur(T.mean(-1), (0, 0), 1.2) / 255.0
    nrm = height_to_normal(hgt * 60, 1.0)
    SD = g.save(T, f'{name}_side_d.dds'); SN = g.save(np.dstack([nrm, np.full((1024, 1024), 120.0)]), f'{name}_side_n.dds', True)
    print(f'{name}: side metal from the picture at ({x}, {y}), {s} px')
    return f'diffuse={SD} normal={SN} spec=1.0 gloss=45 alpha=0 doublesided=1'


def gem3d(key, body, isb, nf, opt):
    """(Noah, Dec 15, 20:57: the Wandering Star "doesn't look like the reference models wand shape and star shape"; the Carian Wand "needs
    to look more like the reference in the shape") the head's crystal or star made a real cut gem, not a flat cut-out: its outline from
    his picture simplified to its own points (the star's eight, the crystal's facets), and from them facets rising to a ridge ring and a
    point on each face - each facet flat (hard light on each, as cut crystal catches it), coloured by his picture laid on from the front.
    opt: (depth as a share of its width, how closely the outline's points are kept)"""
    import math
    depth_k, eps_k = opt[:2]
    star = len(opt) > 2 and opt[2] == 'star'
    V, N, UV, F = body['V'], body['N'], body['UV'], np.asarray(body['F'])
    front = np.arange(len(F)) < nf
    Fr = F[front & isb]
    if len(Fr) == 0: return body, isb, nf
    P2 = V[:, :2]
    lo = P2[np.unique(Fr)].min(0) - 1; hi = P2[np.unique(Fr)].max(0) + 1
    sc = 1200.0 / float((hi - lo).max())
    img = np.zeros((int((hi[1] - lo[1]) * sc) + 4, int((hi[0] - lo[0]) * sc) + 4), np.uint8)
    for t in Fr: cv2.fillPoly(img, [np.round((P2[t] - lo) * sc).astype(np.int32)], 1)
    img = cv2.morphologyEx(img, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
    cs, _ = cv2.findContours(img, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    c_ = max(cs, key=len)
    poly = cv2.approxPolyDP(c_, eps_k * cv2.arcLength(c_, True), True)[:, 0, :].astype(np.float64) / sc + lo
    M_ = cv2.moments(c_); cen = np.array([M_['m10'] / M_['m00'], M_['m01'] / M_['m00']]) / sc + lo
    wdt = float((poly.max(0) - poly.min(0)).min())
    d = depth_k * wdt
    # the picture laid on from the front: uv as a plane fitted to the flat head's own (x, y) -> uv
    ids = np.unique(Fr); Afit = np.c_[P2[ids], np.ones(len(ids))]
    Muv, *_ = np.linalg.lstsq(Afit, UV[ids], rcond=None)
    uvof = lambda q: np.c_[q[:, :2], np.ones(len(q))] @ Muv
    ring = cen + (poly - cen) * 0.55
    nP = len(poly)
    tris = []
    if star:   # (Noah, Dec 15, 22:08: "The star model on 2 looks like a terrible cut out") a clean cut star, not his picture's outline:
        # four long points and four short ones between, every point a sharp ridge rising to the middle on each face - exact and even
        R_ = float(np.max(np.linalg.norm(poly - cen, axis=1)))
        tipsA = [(a, R_ * (1.0 if i % 2 == 0 else 0.52)) for i, a in enumerate(np.arange(8) * 45.0)]
        rim = []
        for a, r_ in tipsA:
            rim.append((a, r_)); rim.append((a + 22.5, R_ * 0.27))
        rimP = np.array([[cen[0] + r_ * math.sin(math.radians(a)), cen[1] + r_ * math.cos(math.radians(a))] for a, r_ in rim])
        d = R_ * 0.26
        for side in (1.0, -1.0):
            apex = np.array([cen[0], cen[1], side * d])
            for i in range(len(rimP)):
                j = (i + 1) % len(rimP)
                t = np.array([[*rimP[i], 0.0], [*rimP[j], 0.0], apex])
                n = np.cross(t[1] - t[0], t[2] - t[0])
                if np.dot(n, [0, 0, side]) < 0: t = t[[0, 2, 1]]; n = -n
                tris.append((t, n / (np.linalg.norm(n) + 1e-12), side))
        uvof = lambda q: np.c_[np.clip(np.linalg.norm(q[:, :2] - cen, axis=1) / R_, 0, 1), np.full(len(q), 0.5)]
    for side in ((1.0, -1.0) if not star else ()):
        apex = np.array([cen[0], cen[1], side * d])
        Po = np.c_[poly, np.zeros(nP)]; Pr = np.c_[ring, np.full(nP, side * d * 0.62)]
        for i in range(nP):
            j = (i + 1) % nP
            for t in ((Po[i], Po[j], Pr[j]), (Po[i], Pr[j], Pr[i]), (Pr[i], Pr[j], apex)):
                t = np.array(t)
                n = np.cross(t[1] - t[0], t[2] - t[0])
                if np.dot(n, [0, 0, side]) < 0: t = t[[0, 2, 1]]; n = -n
                tris.append((t, n / (np.linalg.norm(n) + 1e-12), side))
    keepF = ~isb
    Fk_front = F[front & keepF]; Fk_back = F[~front & keepF]
    Vg = np.concatenate([t for t, _, _ in tris]); Ng = np.repeat(np.array([n for _, n, _ in tris]), 3, 0)
    UVg = uvof(Vg)
    if not star:
        # (Dec 17, his game: the Carian Wand's "textures look really smeared, especially around the crystal" - his picture laid on from the
        # front ran in streaks down every facet that turns away from it) each facet reads only the small patch of the picture under its
        # own middle: cut crystal, every face its own clean colour and light, never a stretched streak
        ctr = UVg.reshape(-1, 3, 2).mean(1, keepdims=True)
        UVg = (ctr + (UVg.reshape(-1, 3, 2) - ctr) * 0.18).reshape(-1, 2)
    base = len(V)
    gidx = (np.arange(len(tris) * 3) + base).reshape(-1, 3)
    sides = np.array([sd for _, _, sd in tris])
    Fg_front, Fg_back = gidx[sides > 0], gidx[sides < 0]
    V2 = np.vstack([V, Vg]); N2 = np.vstack([N, Ng]); UV2 = np.vstack([UV, UVg])
    F2 = np.vstack([Fk_front, Fg_front, Fk_back, Fg_back])
    nf2 = len(Fk_front) + len(Fg_front)
    isb2 = np.r_[np.zeros(len(Fk_front), bool), np.ones(len(Fg_front), bool), np.zeros(len(Fk_back), bool), np.ones(len(Fg_back), bool)]
    print(key, 'gem: %s, %.2f deep, %d facets' % ('star' if star else f'{nP} points', d, len(tris)))
    b2 = dict(body); b2.update(V=V2, N=N2, UV=UV2, F=F2)
    return b2, isb2, nf2


def catalyst_ball(name, grip, kit, gt, gf, gvio, GN, M, mats, mirror):
    """(Noah, Dec 15, 19:06: "the Catylist wand liquid should be animated inside of the glass orb not painted on the model") the ball of
    his picture, lathe-turned, made glass: the brews painted in it taken out (clear, faintly smoky glass with its own highlights, the brass
    cage left as it is), and inside it the brews swirling - two turning spheres of Skyrim's swirl tile (Flpswirl0/1), coloured by the game
    with the brew it will pour next and brighter while it pours, and fine sparks racing round it while it casts (Flpcast) - the Dec 10
    swirl, now in his picture's ball (src/WonderProps.inl finds them by name). The glass writes no depth (tools/modelconv/glassz.cpp),
    so the swirl inside is seen from every side."""
    import priestweapons as pw, gauntlet as g
    import math
    # the glass: the band of the turned part that is the ball (its widest), less the brass cage (gold-brown: red over green over blue)
    Kg = kit(grip['V']); rad = np.linalg.norm(Kg[:, :2], axis=1); wide = rad > 0.6 * rad.max()
    Ht = gt.shape[0]; band = np.zeros(gt.shape[:2], bool)
    band[int(grip['UV'][wide, 1].min() * Ht):int(grip['UV'][wide, 1].max() * Ht) + 1] = True
    r_, g_, b_ = gf[..., 0], gf[..., 1], gf[..., 2]
    brass = (r_ >= g_ * 0.98) & (g_ >= b_) & (g_ > 0.55 * r_) & (b_ < 0.8 * g_) & (b_ > 0.22 * g_) & (gf.mean(-1) > 0.12)
    brass = cv2.morphologyEx(brass.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)).astype(bool)
    gl = cv2.morphologyEx((band & ~brass).astype(np.uint8), cv2.MORPH_OPEN, np.ones((7, 7), np.uint8))
    gl = cv2.morphologyEx(gl, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    nlab, lab, st, _ = cv2.connectedComponentsWithStats(gl)
    gl = np.isin(lab, [i for i in range(1, nlab) if st[i, cv2.CC_STAT_AREA] > 2000])
    gball = cv2.GaussianBlur(gl.astype(np.float32), (0, 0), 1.5)
    lum = gt.mean(-1, keepdims=True)
    glass = lum * np.array([0.30, 0.33, 0.38]) + np.clip(lum - 150, 0, 255) * np.array([0.9, 0.95, 1.0])
    rgb = gt * (1 - gball[..., None]) + glass * gball[..., None]
    Dg = g.save(np.dstack([rgb, 255 * (1 - 0.8 * gball)]), f'{name}_glass_d.dds', True)
    GG = g.save(gt * gvio[..., None] * 0.35 * (1 - gball[..., None]), f'{name}_grip_g.dds')
    mats['m4'] = mats['m4'].split(' glow=')[0] + f' glow={GG} ' + mats['m4'].split(' glow=')[1].split(' ', 1)[1]
    mats['m6'] = f'diffuse={Dg} normal={GN} spec=3.0 gloss=220 alpha=blend doublesided=1'
    pw.ROUGH.pop('m6', None)
    gv = _texel(gball, grip['UV'])
    i = next(j for j, gr in enumerate(M.groups) if gr[0] == f'{name}_grip')
    gname, m, V, N, UV, F = M.groups[i]
    isg = (gv[F] > 0.3).any(1)
    def part(sel):
        Fq = F[sel]; ids = np.unique(Fq); re_ = -np.ones(len(V), int); re_[ids] = np.arange(len(ids))
        return V[ids], N[ids], UV[ids], re_[Fq]
    M.groups[i] = (gname, m, *part(~isg))
    M.add(f'{name}_glass', 'm6', *part(isg))
    K = kit(grip['V'])[gv > 0.5]
    z0, z1 = K[:, 2].min(), K[:, 2].max()
    cen = np.array([(K[:, 0].min() + K[:, 0].max()) / 2, (K[:, 1].min() + K[:, 1].max()) / 2, (z0 + z1) / 2])
    R = min((z1 - z0) / 2, float(np.linalg.norm(K[:, :2] - cen[:2], axis=1).max()))
    print(name, 'glass ball: centre', cen.round(2), 'radius %.2f' % R, int(isg.sum()), 'glass triangles')
    L = []
    # (Noah, Dec 15, 19:40: "the catalyst wand should swirl all the colors at the same time in the glass ball because the beam shoots all of
    # them at once not cycling through them") the six brews round the ball at once, each its own sixth of each sphere blending into the next
    # (poison, fire, frost, shock, deathbell, drain - src/WonderProps.inl kGlobeCol), the two spheres turned apart so they weave
    brews = np.array([(0.35, 1.0, 0.25), (1.0, 0.42, 0.08), (0.45, 0.8, 1.0), (0.55, 0.65, 1.0), (0.6, 0.28, 1.0), (1.0, 0.12, 0.12)])
    def brew(a):
        x = (a % 1.0) * 6; i0 = int(x) % 6; w = x - int(x); w = w * w * (3 - 2 * w)
        return brews[i0] * (1 - w) + brews[(i0 + 1) % 6] * w
    def sphere(sname, tex, r, sc, us, vs, alpha, nu=36, nv=18, twist=0.0, turn=0.0):
        L.append(f'shape {sname} tex={tex} color=1,1,1,1 scale={sc} blend=add falloff=1 single=0 uscroll={us} vscroll={vs}')
        for j in range(nv + 1):
            ph = math.pi * j / nv
            for i_ in range(nu + 1):
                th = 2 * math.pi * i_ / nu
                d = np.array([math.sin(ph) * math.cos(th), math.sin(ph) * math.sin(th), math.cos(ph)])
                P = cen + r * d
                c_ = brew(i_ / nu + turn + 0.15 * j / nv)
                L.append(f'v {P[0]:.4f} {P[1]:.4f} {P[2]:.4f} {i_ / nu * 2 + twist * j / nv:.4f} {j / nv:.4f} {c_[0]:.3f} {c_[1]:.3f} {c_[2]:.3f} {alpha:.2f}')
                L.append(f'n {d[0]:.4f} {d[1]:.4f} {d[2]:.4f}')
        for j in range(nv):
            for i_ in range(nu):
                a = j * (nu + 1) + i_; b = a + nu + 1
                L.extend([f't {a} {b} {a + 1}', f't {a + 1} {b} {b + 1}'])
    sphere('Flpswirl0', 'Effects\\swirltile.dds', R * 0.84, 1.6, 2.6, 4.0, 0.9, twist=1.0)
    sphere('Flpswirl1', 'Effects\\swirltile.dds', R * 0.60, 1.4, -3.4, 5.5, 0.8, twist=-1.4, turn=0.5)
    sphere('Flpcast', 'Effects\\fxglowysparksmoving.dds', R * 1.12, 2.2, 0.6, 1.1, 0.95, twist=2.0)
    np.save(pathlib.Path(__import__('tempfile').gettempdir()) / 'catalystwand_ballgeo.npy', np.r_[cen, R])
    return L


def game_voidreaper(key='voidreaper', name='greatscythe', folder='alchemist', mirror=True, glow='violet', flare=True, prn='WeaponBack', emit='0.62,0.3,1.0', spectral=None, tex=(4096, 2048), split=False, necro=False, shards=True, emitters=False):
    """(Noah, Dec 10, 21:43: "The flames on the blade look like a bunch of lines this is the exact weapon effect I want on my scythe as
    in the imagine provided" - his picks "Swap the model too", "Veins always, fire flares in combat") the Void Reaper as the game's
    Shadowflame Scythe (same model path): cut on his picture's traced outline, its colours at 4K, its violet veins and eye ring its own
    glow map (always lit); and the violet smoke-fire rolling off the blade, the head and the hook as in the picture - Skyrim's own
    animated fire (Effects\\fxfireanim04loop.dds, 8x4 frames) in small flames standing upright along the outline, each its own frame
    and size, shown only in a fight (src/WonderProps.inl ReaperFlare: shapes vrflare_NN)"""
    import tempfile
    import priestweapons as pw, gauntlet as g
    from throwdagger import Mesh, height_to_normal
    B = build(key, None, pathlib.Path(tempfile.gettempdir()) / f'{key}_outline.npz')
    w = W[key]
    g.TEXDIR = ROOT / 'assets' / 'fx' / 'Textures' / 'CurseOfAlduin' / folder; g.TEXREL = f'CurseOfAlduin\\{folder}\\'
    pw.MESHDIR = ROOT / 'assets' / 'fx' / 'Meshes' / 'CurseOfAlduin' / folder
    # (his picture holds its blade to the right of the shaft; the scythe in game has always held it to the left (its cutting edge
    # toward the swing): mirrored across, as the old one stood)
    sx = -1.0 if mirror else 1.0
    kit = lambda A: np.stack([sx * A[:, 0], A[:, 2], A[:, 1]], 1)
    M = Mesh(); body = B['P'][0]
    if w.get('hilt_scale'):   # (Noah, Dec 13, 19:53: "reduce the size of the bone swords hilt") the guard, skull and pommel narrowed
        # toward the blade's own line - fully below hilt_y[0], blending back to full size at the blade's base (hilt_y[1]); its length kept
        k = w['hilt_scale']; y0_, y1_ = w['hilt_y']
        Vv = body['V'].copy(); yy = Vv[:, 1]   # (the body's axes: 0 across, 1 along its length, 2 its thickness)
        wgt = np.clip((y1_ - yy) / (y1_ - y0_), 0.0, 1.0); wgt = wgt * wgt * (3 - 2 * wgt)
        sc_ = 1.0 - (1.0 - k) * wgt
        # (Noah, Dec 15: "The bone lords greatsword is also distorted with the skull on that weapon being distorted") narrowed only
        # across, the skull was squashed: its middle (the skull, about 6 units either side of the blade's line) keeps its own width,
        # the horns and guard beyond it narrow as before
        mid_ = np.clip(1.0 - (np.abs(Vv[:, 0]) - 5.5) / 3.0, 0.0, 1.0)
        sc_ = sc_ + (1.0 - sc_) * mid_ * mid_ * (3 - 2 * mid_)
        Vv[:, 0] *= sc_; Vv[:, 2] *= 1.0 - (1.0 - k) * 0.5 * wgt * (1.0 - mid_)
        body = dict(body); body['V'] = Vv
    nf = len(body['F']) // 2
    isb = (np.r_[B['wb'], B['wb']][body['F']].mean(1) > 0.5)
    if w.get('gem3d'): body, isb, nf = gem3d(key, body, isb, nf, w['gem3d'])
    if key in SOLID and os.environ.get('COA_NOSOLID') != '1': body, isb, nf = solidify(key, body, isb, nf, B['P'][1] if len(B['P']) > 1 else None, SOLID[key])
    elif key in HEAD3D: body, isb, nf = head3d(key, body, isb, nf, HEAD3D[key])
    def group(gname, mat, sel):
        Fa = body['F'][sel]
        # (Dec 16: a shape holds 65,535 triangles at most - the Ward-Shield's face ran past it and lost half its lower triangles: in pieces)
        for c_ in range(0, max(1, len(Fa)), 60000):
            F = Fa[c_:c_ + 60000]
            if not len(F): continue
            ids = np.unique(F); re = -np.ones(len(body['V']), int); re[ids] = np.arange(len(ids))
            M.add(gname + (str(c_ // 60000 + 1) if c_ else ''), mat, kit(body['V'][ids]), kit(body['N'][ids]), body['UV'][ids], (re[F][:, ::-1] if mirror else re[F]))
    front = np.arange(len(body['F'])) < nf
    iswall = body.get('iswall', np.zeros(len(body['F']), bool))
    # (split: each face its own shape - one shape holds 65,535 triangles at most, and the greatblade's lattice runs past that on one face pair)
    group(f'{name}_front', 'm0', front & ~isb & ~iswall); group(f'{name}_back', 'm2' if split else 'm0', ~front & ~isb & ~iswall)
    group(f'{name}_bladef', 'm3', front & isb & ~iswall); group(f'{name}_bladeb', 'm5' if split else 'm3', ~front & isb & ~iswall)
    if iswall.any(): group(f'{name}_side', 'm8', iswall)
    grip = B['P'][1] if len(B['P']) > 1 else None   # (a shield has no handle turned on the lathe)
    if grip is not None: M.add(f'{name}_grip', 'm4', kit(grip['V']), kit(grip['N']), grip['UV'], (np.asarray(grip['F'])[:, ::-1] if mirror else np.asarray(grip['F'])))
    TH, TW = tex   # (Dec 13: 4K for the wonders, 2K for the class weapons)
    rs = lambda A, i=cv2.INTER_AREA: cv2.resize(A, (TW, TH), interpolation=i)
    col = rs(B['col']).astype(np.float32); wbt = rs(B['wbt']); hgt = rs(B['height_full'])
    nrm = height_to_normal(hgt * 110, 1.0)
    # (Dec 7 / Dec 10: the blade and the metal shine, the rest matte) the dark steel shines; the violet veins are light, not metal
    f = col / 255.0
    def glowmap(f):
        if glow == 'ember':   # (Alduin's Bane, Dec 14: the ember cracks, the red eyes and the pommel's ember gem - red-orange light)
            return np.clip(((f[..., 0] - f[..., 2]) - 0.30) / 0.25, 0, 1) * np.clip((f[..., 0] - 0.45) / 0.3, 0, 1)
        if glow == 'catalyst':   # (Dec 15, the Catalyst Wand's ball: its six bright brews lit, whatever their colour - the brass left dark)
            return np.clip((f.max(-1) - f.min(-1) - 0.42) / 0.2, 0, 1) * np.clip((f.max(-1) - 0.5) / 0.25, 0, 1)
        if glow == 'gold':   # (the Wandering Star's star: white-gold light - only its brightest, not the brass)
            return np.clip((f.min(-1) - 0.55) / 0.2, 0, 1) * np.clip((f[..., 0] - f[..., 2] + 0.05) / 0.15, 0, 1)
        if glow == 'cyan':   # (the javelin's runes: cyan light - green and blue high, red low)
            return np.clip(((np.minimum(f[..., 1], f[..., 2]) - f[..., 0]) - 0.22) / 0.25, 0, 1) * np.clip((f.max(-1) - 0.45) / 0.3, 0, 1)
        return np.clip(((f[..., 2] - f[..., 1]) - 0.12) / 0.25, 0, 1) * np.clip((f.max(-1) - 0.30) / 0.30, 0, 1)
    vio = glowmap(f); flowm = None; colg = col
    if key in GLOWMODE:
        vio, flowm = glow_mode(key, f, rs(B['wbt']))
        if GLOWMODE[key] != 'katana': colg = np.ones_like(col) * np.array([float(c_) for c_ in emit.split(',')], np.float32) * 255   # (the glyphs and cracks light in the weapon's own colour)
    sat = (col.max(-1) - col.min(-1))
    metal = np.clip(1 - sat / 70.0, 0, 1) * np.clip((col.mean(-1) - 12) / 40.0, 0, 1)
    if glow == 'cyan':   # (its gold shines: warm and bright)
        metal = np.maximum(metal, np.clip((f[..., 0] - f[..., 2] - 0.08) / 0.2, 0, 1) * np.clip((f.mean(-1) - 0.3) / 0.3, 0, 1))
    spec = 30 + 220 * np.clip(np.maximum(wbt * 1.1, metal), 0, 1) * (1 - 0.7 * vio)
    if key == 'bonegreatblade':   # (Dec 14, seen in game: its pale bone read as chrome - "metal" by its colour) bone: a soft sheen, never a mirror
        spec = 22 + 70 * np.clip(wbt, 0, 1) * (1 - 0.7 * vio)
    if key == 'bane':   # (Dec 14: the turntable's blade read silver beside his charcoal picture) blackened dragon bone: a dull sheen
        spec = 18 + 105 * np.clip(np.maximum(wbt * 0.8, metal * 0.6), 0, 1) * (1 - 0.7 * vio)
    # (Noah, Dec 15, 19:06: "Some of the reference images contain magical looks or effects those should be the visual effects for the
    # weapon instead of painted on the models like the Catylist wand liquid should be animated inside of the glass orb") what glows in his
    # picture is no longer the model's own paint: its grooves are left dark (the crack, rune or eye they are), a faint underglow only, and
    # the light itself is laid on as moving effect layers (live_layers below) plus the particles off them (EMC_ emitters)
    living = bool(emitters or spectral or necro)
    col_live = col
    ball = None
    if living:
        vsoft = cv2.GaussianBlur(vio, (0, 0), 2.0)
        if glow == 'catalyst':   # the ball's liquid: the glass left dark and smoky (its own highlights kept), the brew drawn by the game inside
            liq = cv2.morphologyEx((vio > 0.15).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((41, 41), np.uint8))
            brass = (f[..., 0] - f[..., 2] > 0.12) & (f.max(-1) < 0.78) & (vio < 0.2)   # (the cage's bars stay brass)
            ball = cv2.GaussianBlur((liq.astype(bool) & ~brass).astype(np.float32), (0, 0), 1.5)
            lum = col.mean(-1, keepdims=True)
            glass = lum * np.array([0.30, 0.33, 0.38]) + np.clip(lum - 150, 0, 255) * np.array([0.9, 0.95, 1.0])
            col_live = col * (1 - ball[..., None]) + glass * ball[..., None]
        else:
            col_live = col * (1 - 0.72 * vsoft[..., None])
    D = g.save(col_live, f'{name}_d.dds'); Nn = g.save(np.dstack([nrm, np.clip(spec, 0, 255)]), f'{name}_n.dds', True)
    G = g.save(colg * vio[..., None] * ((0.0 if ball is not None else 0.22) if living else 1.0), f'{name}_g.dds')   # (the veins and the eye ring: always lit)
    extra_ = []
    for rg_ in (w.get('pulse') or []):
        mo_ = cv2.imread(str(ROOT / w['mask']), 0); Ho_, Wo_ = mo_.shape
        th_, tw_ = col.shape[:2]
        pm_ = np.zeros((th_, tw_), np.uint8)
        cv2.fillPoly(pm_, [np.round(np.array(rg_['poly'], float) * [tw_ / Wo_, th_ / Ho_]).astype(np.int32)], 1)
        lum_ = col.mean(-1); sat_ = col.max(-1) - col.min(-1)
        cond_ = {'any': np.ones_like(lum_, bool), 'dark': lum_ < 70, 'feather': (lum_ < 125) & (sat_ < 90)}[rg_['cond']]
        mk_ = cv2.GaussianBlur((pm_.astype(bool) & cond_).astype(np.float32), (0, 0), 1.2)
        extra_.append((rg_['rgb'], mk_, rg_['period']))
    star_ = bool(w.get('gem3d') and len(w['gem3d']) > 2 and w['gem3d'][2] == 'star')
    live_L = live_layers(key, name, body, kit, vio, colg, glow, emit, ball, extra=extra_, flowmask=flowm) if living and not star_ else []
    if key in EXTERIOR:
        Kx = kit(body['V'])[np.unique(body['F'][isb])]
        if key == 'javelin' and spectral: Kx = Kx[Kx[:, 2] > spectral[0][0]]   # (its head only)
        live_L += exterior(key, name, Kx, *EXTERIOR[key])   # (kind, colour[, gain])
    mats = {'m0': f'diffuse={D} normal={Nn} spec=1.8 gloss=110 alpha=0 doublesided=1 glow={G} emit={emit} emitmult=1.6'}
    if key == 'bonegreatblade': mats['m0'] = f'diffuse={D} normal={Nn} spec=0.9 gloss=40 alpha=0 doublesided=1 glow={G} emit={emit} emitmult=1.6'
    mats['m3'] = f'diffuse={D} normal={Nn} spec=2.6 gloss=170 alpha=0 doublesided=1 glow={G} emit={emit} emitmult=1.6'
    if key == 'bonegreatblade': mats['m3'] = f'diffuse={D} normal={Nn} spec=1.2 gloss=60 alpha=0 doublesided=1 glow={G} emit={emit} emitmult=1.6'
    if key == 'bane':
        # (Dec 20: with Own_Emit set the glow map finally lights in game - at 2.2 its cracks blew out white) 1.2
        mats['m0'] = f'diffuse={D} normal={Nn} spec=1.0 gloss=55 alpha=0 doublesided=1 glow={G} emit={emit} emitmult=1.2'
        mats['m3'] = f'diffuse={D} normal={Nn} spec=1.4 gloss=80 alpha=0 doublesided=1 glow={G} emit={emit} emitmult=1.2'
    if grip is not None:
        gt = grip['gtex'].astype(np.float32); gn = height_to_normal(cv2.resize(grip['gheight'], (gt.shape[1], gt.shape[0])) * 110, 1.0)
        gf = gt / 255.0
        gvio = glowmap(gf); gtg = gt
        if key in GLOWMODE:
            gvio, _ = glow_mode(key, gf, None)
            gtg = np.ones_like(gt) * np.array([float(c_) for c_ in emit.split(',')], np.float32) * 255
        GD = g.save(gt, f'{name}_grip_d.dds'); GN = g.save(np.dstack([gn, 40 + 190 * (1 - gvio)]), f'{name}_grip_n.dds', True)
        GG = g.save(gtg * gvio[..., None] * (0.35 if living else 1.0), f'{name}_grip_g.dds')
        mats['m4'] = f'diffuse={GD} normal={GN} spec=1.8 gloss=110 alpha=0 doublesided=1 glow={GG} emit={emit} emitmult=1.6'
    if w.get('gem3d') and len(w['gem3d']) > 2 and w['gem3d'][2] == 'star':
        # the star's own gold: white-hot at its heart to deep gold at its points (u = from the middle out), lit as its own light and
        # breathing (a shell of its own facets, pulsing)
        u_ = np.linspace(0, 1, 512)[None, :, None]
        hot = np.array([255, 246, 214.0]); mid = np.array([255, 205, 96.0]); deep = np.array([205, 128, 30.0])
        gr_ = np.where(u_ < 0.35, hot + (mid - hot) * (u_ / 0.35), mid + (deep - mid) * ((u_ - 0.35) / 0.65)); gr_ = np.repeat(gr_, 32, 0)
        SD = g.save(gr_, f'{name}_star_d.dds'); SG = g.save(gr_ * 0.55, f'{name}_star_g.dds')
        SN = g.save(np.dstack([np.full((64, 64), 128.0), np.full((64, 64), 128.0), np.full((64, 64), 255.0), np.full((64, 64), 230.0)]), f'{name}_star_n.dds', True)
        mats['m7'] = f'diffuse={SD} normal={SN} spec=3.0 gloss=240 alpha=0 doublesided=1 glow={SG} emit=1.0,0.85,0.5 emitmult=0.9'
        pw.ROUGH.pop('m7', None)
        M.groups = [(gn_, 'm7' if gn_ in (f'{name}_bladef', f'{name}_bladeb') else m_, V_, N_, UV_, F_) for gn_, m_, V_, N_, UV_, F_ in M.groups]
        SP = g.save(gr_, f'{name}_star_p.dds')
        Fs_ = np.asarray(body['F'])[isb]; ids_ = np.unique(Fs_); re_ = -np.ones(len(body['V']), int); re_[ids_] = np.arange(len(ids_))
        Nb_ = body['N'][ids_] / (np.linalg.norm(body['N'][ids_], axis=1, keepdims=True) + 1e-9)
        fxs_ = pw.Fx(); fxs_.mesh(f'{name}_starpulse tex={SP} color=1,1,1,1 scale=1.0 blend=add single=0 pulse=2.2,0.1,0.55',
                                  kit(body['V'][ids_] + Nb_ * 0.02), kit(Nb_), body['UV'][ids_], re_[Fs_], None)
        live_L += fxs_.L
    if grip is None: pass
    elif living and glow == 'catalyst':
        live_L += catalyst_ball(name, grip, kit, gt, gf, gvio, GN, M, mats, mirror)
    elif living and gvio.max() > 0.3:   # (a wand's runes down its turned shaft: alive the same way)
        live_L += live_layers(key, name, {'V': grip['V'], 'N': grip['N'], 'UV': grip['UV'], 'F': np.asarray(grip['F'])}, kit, gvio, gtg, glow, emit, None, tag='_grip')
    if split: mats['m2'] = mats['m0']; mats['m5'] = mats['m3']
    if iswall.any(): mats['m8'] = side_view_texture(name, body['side_img'], g, height_to_normal, ref=cv2.imread(str(ROOT / W[key]['src']))[..., ::-1] if W[key].get('src') else None) if 'side_img' in body else side_texture(name, B['col'], body['side_uv'], g, height_to_normal)
    for m in mats: pw.ROUGH.pop(m, None)
    if spectral:   # (Noah, Dec 11, 12:29: "remove [the gold hue] and make the javelin have a spectral weapon effect that looks ethereal and
        # magical but not overwhelming") the head and the butt spike only - their own triangles again, a hair above them, in Skyrim's own
        # effect textures: a pale cold sheen flowing along the steel (EnchFlameProject01, ice-white) and a thin ghost-mist drifting off it
        # (CloudTileFrostSmall, spectral blue) - faint, always on, never past the steel's own shape
        # (Noah, Dec 14, 19:17: "not directly attached and painted over the model ... 3D and come from the weapon's blade") the two
        # shells are gone: the head's and the butt's edges are emitters now, shedding spectral wisps and motes (src/WeaponFx.cpp)
        bmask = np.ones(len(body['V']), bool)
        L = emitter_lines(key, kit(body['V']), body['UV'], bmask, vio, ''.join(w.capitalize() for w in name.split('_')), zr=spectral, nhot=30, sx=sx, F=body['F'][:nf])
        pw.finish(M, name, mats, L + live_L, prn); return
    if necro:   # (Dec 13, the Necromancer's scythe - his picks "Picture = Legendary": Tier II black smoke off the blade, Legendary bone
        # shards drifting, as pictured) both laid here and shown by their tier in game (src/Gun.cpp NecroLook):
        #   the smoke: Skyrim's own necromancy smoke (Effects\fxsmokenecroanim.dds, 16x8 frames, in its dark smoke ramp
        #   gradsmokedark) in small wisps standing off the blade's outline, each its own frame and size (necro_smoke_NN)
        #   the shards: small chips of the scythe's own bone, each its own shape (M6..M15) so the game can drift them off the blade
        X, Y = B['X'], B['Y']
        msk = np.zeros((4400, 4400), np.uint8)
        sc_ = 20.0; ox, oy = -X.min() + 5, -Y.min() + 5
        pts2 = np.c_[(X + ox) * sc_, (Y + oy) * sc_]
        F0 = B['F0']
        isb0 = B['wb'][F0].mean(1) > 0.5
        cv2.fillPoly(msk, [np.round(pts2[t]).astype(np.int32) for t in F0[isb0]], 1)
        msk = cv2.morphologyEx(msk, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
        cs, _ = cv2.findContours(msk, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        c_ = max(cs, key=len)[:, 0, :].astype(np.float32) / sc_ - [ox, oy]
        rng = np.random.default_rng(13)
        seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c_, axis=0), axis=1))]
        tg = np.gradient(c_, axis=0); tg /= np.linalg.norm(tg, axis=1, keepdims=True) + 1e-9
        nr = np.stack([tg[:, 1], -tg[:, 0]], 1)
        from matplotlib.path import Path as _Path
        ins = _Path(c_).contains_points(c_ + nr * 0.6); nr[ins] *= -1
        fx = pw.Fx(); n = 0; last = -99.0
        # (Dec 13, 19:08 - his pick "Dark violet mist": the sickle's own mist way - "use the mist effect like what's on the mist blade";
        # black itself never draws, our effect shells only add light) the blade's own triangles again, a hair above them, in Skyrim's
        # mist (ChaurusPoisonFXShader's fill, Effects\CloudTileFrostSmall.dds) in a deep shadow violet, flowing along the blade; it can
        # never leave the blade's shape (necro_smoke_mist; Tier II on, src/Gun.cpp NecroLook)
        Vb = kit(body['V']); Nb = kit(body['N']); Fb = body['F'][isb]; used = np.unique(Fb)
        re_ = -np.ones(len(Vb), int); re_[used] = np.arange(len(used)); TT = re_[Fb]
        P = Vb[used]; Nv = Nb[used] / (np.linalg.norm(Nb[used], axis=1, keepdims=True) + 1e-9)
        span = float(np.ptp(P, axis=0).max())
        Q = P + Nv * 0.11
        UV = np.stack([(Q[:, 0] + Q[:, 2]) / span * 1.2, Q[:, 1] / span * 2.4], 1)
        # (Noah, Dec 14, 19:17: "not directly attached and painted over the model") the mist shell is gone: the blade's edges and its
        # glowing runes and eyes are emitters now, shedding violet shadow mist and motes into the world (src/WeaponFx.cpp)
        bmask = np.zeros(len(body['V']), bool); bmask[np.unique(body['F'][isb])] = True
        fx.L += emitter_lines(key, kit(body['V']), body['UV'], bmask, vio, ''.join(w.capitalize() for w in name.split('_')), sx=sx, F=body['F'][:nf])
        for i in []:   # (the wisp cards of before - dark never drew)
            if seg[i] - last < 4.0: continue
            last = seg[i]
            hs = rng.uniform(2.2, 3.4); at = c_[i] + nr[i] * rng.uniform(0.6, 1.6)
            A = kit(np.array([[at[0], at[1] + hs * 0.5, rng.uniform(-0.8, 0.8)]]))[0]
            # (Dec 13 in game, twice: Skyrim's necromancy smoke sheet holds a faint curl a quarter of each cell - near nothing at this
            # size) Skyrim's own inky smoke (Effects\smokeinky01.dds: four swirls of fine dark strands), each card one swirl, near
            # black with the robe's violet in it; the game turns, swells and fades each one as it rises (src/Gun.cpp NecroLook)
            q = n % 4; u0, v0 = 0.5 * (q % 2), 0.5 * (q // 2)
            # (Dec 13 in game: on camera-facing billboard cards the wisps never drew on the weapon; a test of three ways showed crossed
            # cards drawing) each wisp three crossed cards of Skyrim's inky smoke, near black with the robe's violet in it
            quad = ((-hs, hs, u0, v0), (hs, hs, u0 + 0.5, v0), (hs, -hs, u0 + 0.5, v0 + 0.5), (-hs, -hs, u0, v0 + 0.5))
            if True:
                fx.L.append(f'shape necro_smoke_{n:02d} tex=Effects\\smokeinky01.dds color=0.07,0.045,0.09,1 scale=1.0 blend=alpha')
                k = 0
                for ang in (0.0, 1.047, 2.094):
                    ca, sa = np.cos(ang), np.sin(ang)
                    for Xv, Yv, uu, vv in quad:
                        fx.L.append(f'v {A[0] + Xv * ca:.3f} {A[1] + Yv:.3f} {A[2] + Xv * sa:.3f} {uu} {vv} 1 1 1 0.9')
                    fx.L.extend([f't {k} {k + 1} {k + 2}', f't {k} {k + 2} {k + 3}']); k += 4
            n += 1
        print('necro smoke wisps:', n)
        # the shards: chips of bone (an uneven long double point), along the blade's back, each its UVs on a bit of the picture's bone
        Vb = body['V']; nb = len(Vb) // 2
        cand = np.nonzero(isb0)[0]
        for j in (range(10) if shards else []):   # (Noah, Dec 13, 21:10: "Remove the floating bone effect" - none laid now)
            fi = F0[isb0][rng.integers(len(cand))]
            p0 = Vb[fi].mean(0)
            # (Dec 13 in game: a chip coloured from where it sat came out rune-violet - each takes its colour from a bit of the picture's
            # own pale bone: the palest, greyest of a few tries on the blade)
            colI = B['col']; Hc, Wc = colI.shape[:2]
            def boneness(uv):
                px = colI[int(np.clip(uv[1], 0, 0.999) * Hc), int(np.clip(uv[0], 0, 0.999) * Wc)].astype(float)
                return px.mean() - 1.5 * (px.max() - px.min())
            tries = [body['UV'][F0[isb0][rng.integers(len(cand))]].mean(0) for _ in range(40)]
            uv0 = max(tries, key=boneness)
            L_ = rng.uniform(2.8, 4.2); W_ = rng.uniform(0.6, 1.0)   # (Dec 13 in game: at 1-2 units they could not be seen)
            ax = np.array([rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.5, 0.5)]); ax /= np.linalg.norm(ax)
            up_ = np.cross(ax, [0, 0, 1.0]); up_ /= np.linalg.norm(up_) + 1e-9; sd_ = np.cross(ax, up_)
            ring = [up_ * W_ * rng.uniform(0.7, 1.2), sd_ * W_ * 0.7, -up_ * W_ * rng.uniform(0.6, 1.1), -sd_ * W_ * 0.8]
            ctr = p0 + np.array([0, 0, rng.choice([-1, 1]) * rng.uniform(2.6, 4.0)])
            Vs = np.array([ctr + ax * L_ * 0.55, ctr - ax * L_ * 0.45] + [ctr + r_ for r_ in ring])
            Fs = [(0, 2 + k, 2 + (k + 1) % 4) for k in range(4)] + [(1, 2 + (k + 1) % 4, 2 + k) for k in range(4)]
            Ns = Vs - ctr; Ns /= np.linalg.norm(Ns, axis=1, keepdims=True) + 1e-9
            UVs = np.tile(uv0, (len(Vs), 1)) + rng.uniform(-0.004, 0.004, (len(Vs), 2))
            M.add(f'{name}_shard{j}', f'm{6 + j}', kit(Vs), kit(Ns), UVs, np.array(Fs))
            mats[f'm{6 + j}'] = mats['m0'].replace('emitmult=1.6', 'emitmult=0.0')
            pw.ROUGH.pop(f'm{6 + j}', None)
        pw.finish(M, name, mats, fx.L + live_L, prn)
        print('game:', key, '->', name)
        return
    if emitters:
        # (Noah, Dec 14, 19:17: "It should be 3D and come from the weapon's blade. But not hard attached ... the flames would be moving
        # like fire does with hyper-realistic physics") the places its effect is born: small empty nodes on the model - EME_ along the
        # blade's two edges and its point, EMC_ in its glowing cracks, eyes and gem - where the game sheds its particles each frame,
        # into the world, so they rise, drift and trail behind a swing (src/WeaponFx.cpp Emit; tools/bladeemit.py the particles)
        bmask = np.zeros(len(body['V']), bool); bmask[np.unique(body['F'][isb])] = True
        L = emitter_lines(key, kit(body['V']), body['UV'], bmask, vio, ''.join(w.capitalize() for w in name.split('_')), sx=sx, F=body['F'][:nf])
        pw.finish(M, name, mats, L + live_L, prn)
        print('game:', key, '->', name)
        return
    if not flare:
        pw.finish(M, name, mats, None, prn)
        print('game:', key, '->', name)
        return
    # the outline the fire rolls off: the head, hook and blade (the shaft and pommel left bare), every ~3 units
    X, Y = B['X'], B['Y']
    msk = np.zeros((4400, 4400), np.uint8)
    sc_ = 20.0; ox, oy = -X.min() + 5, -Y.min() + 5
    pts2 = np.c_[(X + ox) * sc_, (Y + oy) * sc_]
    F0 = B['F0']
    cv2.fillPoly(msk, [np.round(pts2[t]).astype(np.int32) for t in F0], 1)
    cs, _ = cv2.findContours(msk, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    c_ = max(cs, key=len)[:, 0, :].astype(np.float32) / sc_ - [ox, oy]
    gtop = 36.9   # (the grip's top: below it, the bare shaft)
    rng = np.random.default_rng(21)
    seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c_, axis=0), axis=1))]
    tg = np.gradient(c_, axis=0); tg /= np.linalg.norm(tg, axis=1, keepdims=True) + 1e-9
    nr = np.stack([tg[:, 1], -tg[:, 0]], 1)
    cen = c_.mean(0)
    # (outward: away from the shape's own inside)
    probe = c_ + nr * 0.6
    from matplotlib.path import Path as _Path
    ins = _Path(c_).contains_points(probe); nr[ins] *= -1
    fx = pw.Fx(); n = 0; last = -99.0
    for i in range(len(c_)):
        if c_[i, 1] < gtop + 2.0 or seg[i] - last < 3.6: continue
        last = seg[i]
        hs = rng.uniform(1.8, 3.2); at = c_[i] + nr[i] * rng.uniform(0.3, 1.0)   # (Dec 10 in game: at 3-5.6 and bright they ran together into one pink-white cloud)
        z = rng.uniform(-1.0, 1.0)
        A = kit(np.array([[at[0], at[1] + hs * 0.55, z]]))[0]   # (its foot on the steel, it rises)
        cu, cv = 1 / 8, 1 / 4
        fr = rng.uniform(0, 1.33)
        col_ = f'{rng.uniform(0.36, 0.48):.2f},{rng.uniform(0.06, 0.12):.2f},0.95,1'
        fx.L.append(f'shape vrflare_{n:02d} tex=Effects\\fxfireanim04loop.dds color={col_} scale={rng.uniform(0.8, 1.1):.2f} blend=add '
                    f'billboard=2 at={A[0]:.3f},{A[1]:.3f},{A[2]:.3f} flip=8x4 fps={rng.uniform(20, 28):.1f} phase={fr:.2f}')
        for Xv, Yv, uu, vv in ((-hs, hs, 0, 0), (hs, hs, cu, 0), (hs, -hs, cu, cv), (-hs, -hs, 0, cv)):
            fx.L.append(f'v {Xv:.3f} {Yv:.3f} 0 {uu} {vv} 1 1 1 0.75')
        fx.L.extend(['t 0 1 2', 't 0 2 3'])
        n += 1
    print('flare flames:', n)
    pw.finish(M, name, mats, fx.L, 'WeaponBack')
    print('game:', key, '->', name)


if __name__ == '__main__':
    if sys.argv[1] == 'gamescythe': game_scythe(); sys.exit()
    if sys.argv[1] == 'gamevoidreaper': game_voidreaper(); sys.exit()
    if sys.argv[1] == 'gamejavelin': game_voidreaper('javelin', 'wyrmspine', 'wyrmspine', mirror=False, glow='cyan', flare=False, prn='WeaponBack', emit='0.35,0.95,1.0', spectral=[(23.5, 61.0), (-52.0, -40.0)]); sys.exit()
    # (Dec 13: the Necromancer's two, from his pictures - approved) the scythe in the Summoner's class weapon's file, the greatblade in
    # the Soulcaller's Staff's (the wonder it replaces); both violet-lit where the picture glows
    if sys.argv[1] == 'gamenecro':
        game_voidreaper('necroscythe', 'staff', 'classweap', mirror=False, flare=False, prn='WeaponBack', emit='0.62,0.3,1.0', tex=(2048, 1024), split=True, necro=True, shards=False)
        # (Noah, Dec 13, 21:10: "just the dark purple mist effect [surrounding] the blade") the greatblade takes the scythe's violet mist shell too
        game_voidreaper('bonegreatblade', 'soulcaller', 'classweap', mirror=False, flare=False, prn='WeaponBack', emit='0.62,0.3,1.0', tex=(4096, 2048), split=True, necro=True, shards=False)
        sys.exit()
    if sys.argv[1] == 'gamebane':   # (Dec 14: Alduin's Bane from his Picture 1, 4K, a greatsword on the back)
        game_voidreaper('bane', 'bane', 'wonder', mirror=False, glow='ember', flare=False, prn='WeaponBack', emit='1.0,0.35,0.08', tex=(4096, 2048), split=True, emitters=True)
        sys.exit()
    if sys.argv[1] == 'gamewands':   # (Dec 15: the three wands from his pictures #1-3, in the old ones' places; emitters for their motes)
        for k_, (name_, folder_, glow_, emit_) in {'carianwand': ('wand', 'classweap', 'violet', '0.45,0.65,1.0'),
                                                   'catalystwand': ('catalystwand', 'alchemist', 'catalyst', '1.0,1.0,1.0'),
                                                   'wanderstarwand': ('wanderstar', 'tablet', 'gold', '1.0,0.85,0.5')}.items():
            if len(sys.argv) > 2 and k_ not in sys.argv[2:]: continue
            game_voidreaper(k_, name_, folder_, mirror=False, glow=glow_, flare=False, prn='WeaponStaff', emit=emit_, tex=(4096, 1024), split=True, emitters=True)   # (Dec 17: "textures look really smeared" - 4096 along the wand, not across)
            if k_ == 'catalystwand':   # (the game finds the wand by a node named Flpliquid - src/WonderProps.inl: at its ball's middle)
                j_ = pathlib.Path('/tmp/catalyst_node.job'); nif_ = ROOT / 'assets/fx/Meshes/CurseOfAlduin/alchemist/catalystwand.nif'
                j_.write_text(f'out {nif_}\nbase {nif_}\nnode Flpliquid Catalystwand 0.000 15.800 0.000\n')
                import subprocess as sp_; sp_.run([str(pathlib.Path('/home/claude/tools/fxwrite')), str(j_)], check=True)
                sp_.run([str(pathlib.Path('/home/claude/tools/glassz')), str(nif_)], check=True)   # (its glass ball: no depth write)
        sys.exit()
    if sys.argv[1] == 'gametablet':   # (Dec 15: the four Tablet weapons he kept, from his pictures, 2K; blade emitters for their particles)
        for k_, glow_, emit_ in [(a, *b) for a, b in {'pistonlance': ('cyan', '0.35,0.95,1.0'), 'whisperedge': ('violet', '0.62,0.3,1.0'),
                                                     'fallenstar': ('violet', '0.55,0.6,1.0'), 'fetish': ('violet', '0.62,0.3,1.0')}.items()]:
            if len(sys.argv) > 2 and k_ not in sys.argv[2:]: continue
            game_voidreaper(k_, k_, 'tablet', mirror=False, glow=glow_, flare=False, prn={'whisperedge': 'WeaponSword', 'fallenstar': 'WeaponDagger', 'fetish': 'WeaponMace'}.get(k_, 'WeaponBack'), emit=emit_, tex=(4096, 1024), split=True, emitters=True)   # (Dec 20, his "textures look pretty terrible": they were 1024 along the weapon by 4096 across - its whole length squeezed into 1024 texels; now 4096 along, as gamerefs since Dec 16)
            if k_ == 'pistonlance':   # (Dec 15: its steam an effect - emitters on its two piston valves, numbered on from its own)
                import subprocess as sp_
                sp_.run(['python3', str(ROOT / 'tools' / 'addemitters.py'), '--spread', str(ROOT / 'assets/fx/Meshes/CurseOfAlduin/tablet/pistonlance.nif'),
                         '', 'M4@25@34@4.4', '0'], check=True)
        sys.exit()
    if sys.argv[1] == 'gamerefs':   # (Dec 15, 23:52) the Tablet's and Dragon Priests' weapons from his pictures, in their old models' places
        for k_ in (sys.argv[2:] or [k for k, v in W.items() if '_model' in v]):
            w_ = W[k_]; md_ = pathlib.Path(w_['_model'])
            import priestweapons as pw_; pw_.FIT.pop(md_.stem, None)   # (its size is the old model's, already fitted)
            game_voidreaper(k_, md_.stem, md_.parent.as_posix(), mirror=False, glow=w_['_glow'], flare=False, prn=w_['_prn'], emit=w_['_emit'], tex=((2048, 2048) if w_['_prn'] == 'SHIELD' else (4096, 1024)), split=True, emitters=True)   # (a shield's picture is near square; the rest 4096 along by 1024 across - Dec 16: it was the other way round, the whole length squeezed into 1024 texels)
        sys.exit()
    if sys.argv[1] == 'game': game(sys.argv[2], sys.argv[3])
    else: build(sys.argv[1], sys.argv[2], sys.argv[3])
