"""(Noah, Dec 7: "The models you made need to look 99% identical to the references I gave you") the weapon models from his
references: the reference cleaned to a flat side view (Wan2GP, Qwen Image Edit, on his PC), its shape made by Hunyuan3D-2 (his
PC), then here: the clean picture laid on as its colour with fine grain (his pick "Clean picture + detail", the back mirroring
the front), shine where weaponshine.json says (the blades / the metal head), laid out the way the game's model for it is, and
written as a .nif.

    python3 tools/hyweapons.py <key> <textured_mesh.glb> <clean picture>   -> assets/fx/Meshes/CurseOfAlduin/ref/<out>.nif
The models and textures stay out of git (assets/*/CurseOfAlduin/ref/ is ignored) until his "small changes" make them ours.
"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np
import glb2kit, priestweapons as pw, gauntlet as g

ROOT = pathlib.Path(__file__).resolve().parent.parent
# key: (out name, length along its haft, grip (share of the length up from the foot), side, prn, texsize, gloss, pose)
#  pose (cx, cy, deg): (Noah, Dec 7: "The scythe does not look correct in the character's hand" - his pick, the hands on the
#  lower half of the handle) the handle's spot there (the model's own x, y) moved to the grip, the handle there turned upright
#  side (-z): the picture turned so its main blade points the way the game's own model's does (-x)
W = {
    # (the game's scythe, reapers/dragonpriest.nif: 128 long, foot at -50, the head at +78, the blade out to -x)
    # (Noah, Dec 7: the Alchemist's Herbalist's Sickle, from his picture - "Make it a one-handed weapon"; his picks: the length
    # of a war axe, war axe swings) the hand on the wrapped grip, the blade's crescent out to -x as the game's own blades
    'sickle': ('sickle', 64.0, 0.424, (0, 0, 1), 'WeaponAxe', 2048, 90, (6.4, 0.0, 0.0), (0.15, 1.0, 0.3)),
    'scythe': ('shadowflame_scythe', 128.0, 50 / 128, (0, 0, -1), 'WeaponBack', 2048, 90, (-31.0, -10.0, 35.0)),
}


# (Noah, Dec 8: "I think the blade point needs to be sharper") the generator rounds a fine point off: the last few units of the
# blade drawn in to a needle point - narrowed across, thinned through, and carried on a little further along its line.
# key: (tip x, tip y, back x, back y, reach) in the posed weapon's side view (tools/sickle_outline.json's frame)
TIPS = {'sickle': (-25.98, 12.13, -24.08, 18.13, 8.0)}


def sharpen(V, tip):
    V = np.array(V, float)
    tx, ty, bx, by, R = tip
    d = np.array([tx - bx, ty - by]); d /= np.linalg.norm(d)
    nrm = np.array([-d[1], d[0]])
    P = np.stack([V[:, 0], V[:, 2]], 1)                     # (the kit's x, z are the side view's x, y)
    rel = P - [tx, ty]
    along = rel @ d                                          # (0 at the point, negative back along the blade)
    across = rel @ nrm
    w = np.clip(1 + along / R, 0, 1)                         # (1 at the point, 0 a reach back)
    m = (along > -R) & (np.hypot(rel[:, 0], rel[:, 1]) < R * 1.3)
    f = 1 - 0.85 * w ** 1.5                                  # (narrowed most at the point)
    ext = 1.6 * w ** 2.5                                     # (and drawn out a little further)
    across2 = across * np.where(m, f, 1)
    along2 = along + np.where(m, ext, 0)
    P2 = np.array([tx, ty]) + np.outer(along2, d) + np.outer(across2, nrm)
    V[:, 0], V[:, 2] = P2[:, 0], P2[:, 1]
    V[:, 1] = V[:, 1] * np.where(m, 1 - 0.7 * w ** 1.5, 1)  # (thinned through, to an edge)
    return V


def build(key, glb, picture, posed=True):
    out, length, grip, side, prn, texsize, gloss = W[key][:7]
    pose = W[key][7] if len(W[key]) > 7 and posed else None
    glow = W[key][8] if len(W[key]) > 8 else None
    g.TEXDIR = ROOT / 'assets' / 'fx' / 'Textures' / 'CurseOfAlduin' / 'ref'
    g.TEXREL = 'CurseOfAlduin\\ref\\'
    pw.MESHDIR = ROOT / 'assets' / 'fx' / 'Meshes' / 'CurseOfAlduin' / 'ref'
    M, mats = glb2kit.to_kit(glb, out, length, head=(0, 1, 0), grip=grip, side=side, texsize=texsize, spec=1.6, gloss=gloss,
                             picture=picture, shine_key=key, glow=glow)
    pw.ROUGH.pop('m0', None)     # (the shape is Hunyuan's, already forged - no extra noise pushed in)
    if pose:   # (in the kit's frame the model's x, y are its x, z)
        cx, cy, deg = pose
        c, s_ = np.cos(np.radians(deg)), np.sin(np.radians(deg))
        def turn(A, move):
            A = np.array(A, float); x = A[:, 0] - (cx if move else 0); z = A[:, 2] - (cy if move else 0)
            A[:, 0], A[:, 2] = c * x - s_ * z, s_ * x + c * z
            return A
        M.groups = [(gn, m, turn(V, True), turn(N, False), UV, F) for gn, m, V, N, UV, F in M.groups]
    if posed and key in TIPS:
        M.groups = [(gn, m, sharpen(V, TIPS[key]), N, UV, F) for gn, m, V, N, UV, F in M.groups]
    if not posed: out = out + '_unposed'
    return pw.finish(M, out, mats, None, prn)


if __name__ == '__main__':
    # the model unposed (for its blade outline, tools/bladeoutline.py), then posed in the hand
    key, glb, pic = sys.argv[1:4]
    build(key, glb, pic, posed=False)
    build(key, glb, pic)
