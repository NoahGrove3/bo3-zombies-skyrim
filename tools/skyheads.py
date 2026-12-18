"""The three hammers on Skyrim's own heads (Noah, Dec 18: "Skyrim hammer heads"; Voice of the Mountain and the Arcane Maul on the
Dwarven warhammer's, the Keyhammer on the Orcish mace's; "Skyrim carving, my colours").

Skyrim's sculpted head is cut off its haft (tools/modelconv/headgraft), sized per axis to the head in his picture and seated on our
approved grip; its colour map recoloured to his picture's own head colours (each channel's spread matched to the picture's, by the
texel's brightness), its normal map kept as Skyrim made it. The donor files come from his game's archives (staged from
D:\\un_tmp\\vfxtool\\hm and hmtex): the recoloured sheets are Skyrim-derived, so they stay git-ignored (build/skyheads, and the
*_sky_* names under assets/fx/Textures) and are only ever copied to his game.

    python3 tools/skyheads.py            # all three  ->  assets/fx/Meshes/CurseOfAlduin/... (the nif) + the sheets
"""
import subprocess, sys
from pathlib import Path
import numpy as np, cv2
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
from assets import write_dds_mips

HM = Path('/mnt/user-data/uploads/un_tmp/vfxtool/hm')
HT = Path('/mnt/user-data/uploads/un_tmp/vfxtool/hmtex')
TOOL = '/home/claude/tools/headgraft'
MESH = ROOT / 'assets/fx/Meshes/CurseOfAlduin'
TEX = ROOT / 'assets/fx/Textures/CurseOfAlduin'

DW = dict(nif='dwarven_dwarvenwarhammer.nif', shape='DwarvenWarhammer:0', cut=-545.0, c=(1.09, -534.0, -45.03),
          size=(292.4, 186.1, 131.7), tex='dwarvenwarhammer')
OM = dict(nif='orcish_orcishmace.nif', shape='OrcishMace:0', cut=27.5, c=(0.06, 28.17, 0.03), size=(15.1, 17.7, 15.0),
          tex='orcishmace')

# key: (folder, nif stem, our old head shapes to take out, donor, head width along x, head height along the shaft, its depth scale
#       relative to (sx+sy)/2 - None: as wide as it is across, seat y (top of our grip))
JOBS = {
    'fushammer': ('tablet', 'fushammer', ['M0:0', 'M2:1', 'M3:2', 'M5:3', 'M8:4', 'Fushammer_glow', 'Fushammer_flow'], DW, 70.0, 30.2, 1.0, 33.0),
    'arcanemaul': ('priests', 'morokei_maul', ['M3:0', 'M5:1', 'M8:2', 'MorokeiMaul_glow', 'MorokeiMaul_flow'], DW, 38.1, 17.7, 1.0, 42.0),
    'keyhammer': ('priests', 'vahlok_keyhammer', ['M3:0', 'M5:1', 'M8:2', 'VahlokKeyhammer_glow', 'VahlokKeyhammer_flow'], OM, 30.0,
                  23.4, None, 19.0),
}


def picture_quantiles(key):
    """His picture's head colours: per channel, the brightness quantiles of the head's top 30 % inside its outline."""
    im = cv2.imread(str(ROOT / f'build/{key}/up4.png'))
    m = cv2.imread(str(ROOT / f'references/{key}/outline.png'), 0)
    m = cv2.resize(m, (im.shape[1], im.shape[0])) > 127
    ys = np.where(m.any(1))[0]
    m[ys[0] + int((ys[-1] - ys[0]) * 0.3):] = False
    px = im[m].reshape(-1, 3)[:, ::-1].astype(np.float32)               # RGB
    lum = px @ np.float32([0.3, 0.59, 0.11])
    order = np.argsort(lum)
    qs = np.linspace(0, 1, 33)
    return np.stack([np.interp(qs, np.linspace(0, 1, len(order)), px[order, c]) for c in range(3)], 1)   # 33 x RGB, by brightness


def recolour(src, key, out):
    rgba = np.asarray(Image.open(src).convert('RGBA')).astype(np.float32)
    lum = rgba[..., :3] @ np.float32([0.3, 0.59, 0.11])
    flat = np.sort(lum.ravel())
    rank = np.interp(lum, flat, np.linspace(0, 1, flat.size))           # each texel's place in Skyrim's own brightness spread
    q = picture_quantiles(key)
    rgb = np.stack([np.interp(rank, np.linspace(0, 1, len(q)), q[:, c]) for c in range(3)], -1)
    write_dds_mips(Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)), out, 'DXT1')


def main(keys):
    for key in keys:
        folder, stem, drop, d, w, h, zr, seat = JOBS[key]
        sx, sy = w / d['size'][0], h / d['size'][1]
        sz = sx if zr is None else (sx + sy) / 2 * zr
        (TEX / folder).mkdir(parents=True, exist_ok=True)
        recolour(HT / f"{d['tex']}.dds", key, TEX / folder / f'{stem}_sky_d.dds')
        write_dds_mips(Image.open(HT / f"{d['tex']}_n.dds").convert('RGBA'), TEX / folder / f'{stem}_sky_n.dds', 'DXT5')  # unchanged
        has_m = (HT / f"{d['tex']}_m.dds").exists()
        if has_m:
            write_dds_mips(Image.open(HT / f"{d['tex']}_m.dds").convert('RGB'), TEX / folder / f'{stem}_sky_m.dds', 'DXT1')
        nif = MESH / folder / f'{stem}.nif'
        base = ROOT / 'build/skyheads' / f'{stem}_base.nif'       # our model before any graft (so a re-run starts clean)
        if not base.exists():
            base.parent.mkdir(parents=True, exist_ok=True); base.write_bytes(nif.read_bytes())
        rel = f'CurseOfAlduin\\{folder}\\{stem}_sky'
        env = {'HG_TEX4': 'cubemaps\\ShinyDefault_e.dds'}
        args = [TOOL, str(base), str(HM / d['nif']), str(nif), d['shape'], str(d['cut']), f'{sx:.5f}', f'{sy:.5f}', f'{sz:.5f}',
                *map(str, d['c']), '0', str(seat), '0', rel + '_d.dds', rel + '_n.dds', (rel + '_m.dds') if has_m else '-', *drop]
        r = subprocess.run(args, capture_output=True, text=True, env={**__import__('os').environ, **env})
        print(key, r.stdout.strip().replace('\n', ' | '), r.stderr.strip())


if __name__ == '__main__':
    main(sys.argv[1:] or list(JOBS))
