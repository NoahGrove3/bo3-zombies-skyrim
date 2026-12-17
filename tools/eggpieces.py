"""(Dec 17) batch B: the Easter eggs' eleven pieces from his pictures (references/eleven2/egg_*.png), built the way batch A's were
(tools/trialpieces.py): the piece itself clean - the magic drawn round it cut out of its outline and painted back as the piece's own
material - and that magic made as real particle systems in the altar's style. His picks (Dec 17, 18:25-18:35): "Copy from pictures";
Skyrim's dragon emblem (spell ring, quench stone, brazier) replaced by our own winged dragon (the altar heart stone's); one reel of all 11.

    python3 tools/eggpieces.py build [names...]
    python3 tools/eggpieces.py preview [names...]   -> build/eggpieces/egg_preview.mp4"""
import math, os, pathlib, subprocess, sys
import numpy as np
import cv2
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import trialpieces as TP
import altarstones as AS
import trialsolids as TS

OUT = ROOT / 'build' / 'eggpieces'
OUT.mkdir(parents=True, exist_ok=True)
REF = ROOT / 'references' / 'eleven2'
MESHD = TP.MESHD
GT = 'CurseOfAlduin\\egg\\'
TEXD = TP.FX / 'Textures' / 'CurseOfAlduin' / 'egg'
rng = np.random.default_rng(1218)

GREEN = (0.30, 0.95, 0.25)
GOLD = (1.00, 0.62, 0.16)
VIOLET = TP.VIOLET
BLUE = TP.BLUE
ICE = (0.55, 0.85, 1.00)

# name, picture, height (game units), thickness, texture height, grid cells, hue of its drawn magic, its light's colour, glow cut,
# stands on its foot, fxcut (the drawn magic near its edge cut away), clean
FLAT = {
    'blackwood':  dict(pic='egg_blackwood.png', height=30.0, thick=0.55, texh=1024, cells=40, hue='green', col=GREEN, cut=0.10, ground=False,
                       fxcut=0.06, clean=dict(band=0.05, open=0.05)),
    'bladeshard': dict(pic='egg_bladeshard.png', height=26.0, thick=0.10, texh=1024, cells=40, hue='gold', col=GOLD, cut=0.16, ground=False,
                       fxcut=0.10, clean=dict(band=0.04, open=0.04)),
    'bonepillar': dict(pic='egg_bonepillar.png', height=260.0, thick=0.45, texh=2048, cells=50, hue='violet', col=VIOLET, cut=0.12, ground=True,
                       fxcut=None, clean=dict(band=0.04, open=0.05, foot=0.04), strip=0.05, detint=True),
    'spearice':   dict(pic='egg_spearhead_ice.png', height=60.0, thick=0.35, texh=1024, cells=40, hue='blue', col=ICE, cut=0.30, ground=False,
                       fxcut=None, clean=dict(band=0.02, open=0.03)),
    'spineshard': dict(pic='egg_spineshard.png', height=40.0, thick=0.45, texh=1024, cells=40, hue='blue', col=BLUE, cut=0.12, ground=False,
                       fxcut=None, clean=dict(band=0.04, open=0.04), strip=0.06, detint=True),
    'spiritstone': dict(pic='egg_spiritstone.png', height=150.0, thick=0.32, texh=2048, cells=50, hue='blue', col=BLUE, cut=0.10, ground=True,
                        fxcut=0.06, clean=dict(band=0.06, open=0.05, foot=0.10)),
    'chainstake': dict(pic='egg_colossus_chains.png', height=150.0, thick=0.40, texh=2048, cells=50, hue='violet', col=VIOLET, cut=0.12, ground=True,
                       fxcut=None, clean=dict(band=0.03, open=0.04, foot=0.03, cast=0.3), crop=(0.0, 0.33)),
}
EMIT = {'blackwood': 1.6, 'bladeshard': 2.0, 'bonepillar': 1.8, 'spearice': 1.2, 'spineshard': 1.4, 'spiritstone': 2.2, 'chainstake': 1.8}


def mask_for(name, cfg):
    img = np.asarray(Image.open(REF / cfg['pic']).convert('RGB'))
    m = np.load(OUT / (pathlib.Path(cfg['pic']).stem + '_mask.npy')) if (OUT / (pathlib.Path(cfg['pic']).stem + '_mask.npy')).exists() else AS.cutout(REF / cfg['pic'])[1]
    if cfg.get('crop'):   # (a part of the picture only: the chains' stake)
        a, b = cfg['crop']; W = m.shape[1]
        m = m.copy(); m[:, :int(W * a)] = 0; m[:, int(W * b):] = 0
        n, lab, st, _ = cv2.connectedComponentsWithStats(m)
        m = (lab == 1 + st[1:, 4].argmax()).astype(np.uint8)
    if cfg.get('strip'):   # (the drawn flames or mist round it cut off the outline before anything else: wherever the magic's hue is
        #  strong, opened away, and only the largest piece kept)
        f = img.astype(np.float32) / 255
        hz = cv2.GaussianBlur(AS.hue_of(f, cfg['hue']), (0, 0), 3) > cfg['strip']
        dt = cv2.distanceTransform(m, cv2.DIST_L2, 5)
        cutm = hz & (dt < 40)
        m = (m & ~cv2.dilate(cutm.astype(np.uint8), np.ones((7, 7), np.uint8)).astype(bool)).astype(np.uint8)
        m = cv2.morphologyEx(m, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15)))
        n, lab, st, _ = cv2.connectedComponentsWithStats(m)
        m = (lab == 1 + st[1:, 4].argmax()).astype(np.uint8)
    return img, m


def detint(png, hue):
    """(the drawn magic's colour cast on the piece's own surface - violet haze on the bones, blue flame-light on the spine - taken out:
    each cast texel's saturation pulled down to the piece's own tone, its light kept)"""
    im = cv2.imread(str(png), cv2.IMREAD_UNCHANGED)
    f = im[..., :3][..., ::-1].astype(np.float32) / 255
    cast = np.clip(AS.hue_of(f, hue) / 0.12, 0, 1)
    lum = f @ np.array([0.3, 0.59, 0.11], np.float32)
    tone = np.median(f[cast < 0.2], 0); tone = tone / max(1e-3, float(tone @ np.array([0.3, 0.59, 0.11])))
    neutral = np.clip(lum[..., None] * tone, 0, 1)
    out = f * (1 - cast[..., None]) + neutral * cast[..., None]
    im[..., :3] = (np.clip(out, 0, 1)[..., ::-1] * 255).astype(np.uint8)
    cv2.imwrite(str(png), im)


def dds(src, name, alpha=False, size=2048):
    TEXD.mkdir(parents=True, exist_ok=True)
    im = Image.open(src) if not isinstance(src, Image.Image) else src
    if size and max(im.size) > size:
        k = size / max(im.size); im = im.resize((max(4, int(im.width * k) // 4 * 4), max(4, int(im.height * k) // 4 * 4)), Image.LANCZOS)
    else:
        im = im.resize((max(4, im.width // 4 * 4), max(4, im.height // 4 * 4)), Image.LANCZOS)
    import assets
    assets.write_dds_mips(im, TEXD / name, 'DXT5' if alpha else 'DXT1')
    return GT + name


def build_flat(name):
    c = FLAT[name]
    info = AS.build(name, c['pic'], c['height'], c['thick'], c['texh'], c['cells'], hue=c['hue'], OUT=OUT, REF=REF, mask=mask_for(name, c),
                    glowcut=c['cut'], nscale=0.15, paint='glow', fxcut=c['fxcut'], clean=c['clean'])
    if c.get('detint'): detint(OUT / f'{name}_d.png', c['hue'])
    TS.vol(name, info, OUT, bulge=0.0, rimk=0.6, carve=0.10, lump=0.06, taper=0.2)
    TS.rock_side(name, OUT, grain=0.3, cracks=False)
    return info


def write_nif(name, col, ground, emit):
    d, n, g = dds(OUT / f'{name}_d.png', f'{name}_d.dds'), dds(OUT / f'{name}_n.png', f'{name}_n.dds', True), dds(OUT / f'{name}_g.png', f'{name}_g.dds')
    sd, sn = dds(OUT / f'{name}_side_d.png', f'{name}_side_d.dds'), dds(OUT / f'{name}_side_n.png', f'{name}_side_n.dds', True)
    nif = MESHD / 'egg' / f'{name}.nif'
    nif.parent.mkdir(parents=True, exist_ok=True)
    lines = [f'in {OUT / (name + ".obj")}', f'out {nif}', 'scale 1', f'ground {1 if ground else 0}',
             f'mat {name} diffuse={d} normal={n} glow={g} emit={col[0]},{col[1]},{col[2]} emitmult={emit} spec=0.25 gloss=28',
             f'mat {name}_side diffuse={sd} normal={sn} spec=0.2 gloss=24']
    jf = OUT / f'{name}.job'; jf.write_text('\n'.join(lines) + '\n')
    r = subprocess.run([str(TP.TOOLS / 'modelconv'), str(jf)], capture_output=True, text=True)
    print(name, '|', (r.stdout.strip() or r.stderr.strip())[-160:])
    if r.returncode: raise SystemExit('modelconv failed: ' + name)
    subprocess.run([str(TP.TOOLS / 'fxbreathe'), str(nif), '4'], capture_output=True)
    return nif


def build(only=None):
    for name in FLAT:
        if only and name not in only: continue
        build_flat(name)
        c = FLAT[name]
        write_nif(name, c['col'], c['ground'], EMIT[name])


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['build']: build(a[1:])
