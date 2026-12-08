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
# key: (out name, length along its haft, grip (share of the length up from the foot), side, prn, texsize, gloss)
#  side (-z): the picture turned so its main blade points the way the game's own model's does (-x)
W = {
    # (the game's scythe, reapers/dragonpriest.nif: 128 long, foot at -50, the head at +78, the blade out to -x)
    'scythe': ('shadowflame_scythe', 128.0, 50 / 128, (0, 0, -1), 'WeaponBack', 2048, 90),
}


def build(key, glb, picture):
    out, length, grip, side, prn, texsize, gloss = W[key]
    g.TEXDIR = ROOT / 'assets' / 'fx' / 'Textures' / 'CurseOfAlduin' / 'ref'
    g.TEXREL = 'CurseOfAlduin\\ref\\'
    pw.MESHDIR = ROOT / 'assets' / 'fx' / 'Meshes' / 'CurseOfAlduin' / 'ref'
    M, mats = glb2kit.to_kit(glb, out, length, head=(0, 1, 0), grip=grip, side=side, texsize=texsize, spec=1.6, gloss=gloss,
                             picture=picture, shine_key=key)
    pw.ROUGH.pop('m0', None)     # (the shape is Hunyuan's, already forged - no extra noise pushed in)
    return pw.finish(M, out, mats, None, prn)


if __name__ == '__main__':
    build(*sys.argv[1:4])
