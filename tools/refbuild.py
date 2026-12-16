"""(Noah, Dec 15, 23:52: "Make sure you're using the new models with the references I gave you recently") the Tablet's and the Dragon
Priests' weapons rebuilt from his ElevenLabs pictures (references/eleven/NN.png, the catch-up board's numbers) the way the four new Tablet
weapons were (tools/tabletnew.py): each picture cut on its outline, stood point-up, upscaled 4x (Real-ESRGAN x4plus) - build/<key>/up4.png,
references/<key>/outline.png - and its settings for tools/outlineweapon.py worked out from the outline itself (build/<key>/auto.json):
the turned grip the narrow run down to the pommel, the head or blade above it, its length and foot the game model's own (so the hand and
the scale stay where they were).

    python3 tools/refbuild.py [key ...]"""
import json, pathlib, subprocess, sys
import cv2, numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).parent))
ROOT = pathlib.Path(__file__).resolve().parent.parent
MESH = ROOT / 'assets/fx/Meshes/CurseOfAlduin'
# key: (picture, quarter turns point-up, the game model it replaces, its Prn, glow kind, emit colour)
PICS = {
    'gravebell': ('05', -1, 'tablet/gravebell.nif', 'WeaponMace', 'gold', '1.0,0.8,0.45'),
    'riverstone': ('06', -1, 'tablet/riverstone.nif', 'WeaponBack', 'cyan', '0.45,0.75,1.0'),
    'wyrmtooth': ('09', 0, 'reapers/dragonTeeth.nif', 'WeaponBack', 'ember', '0.9,0.15,0.1'),
    'lanternwick': ('10', 1, 'tablet/lanternwick.nif', 'WeaponBack', 'cyan', '0.6,0.85,1.0'),
    'eclipse': ('13', -1, 'tablet/eclipse.nif', 'WeaponBack', 'cyan', '0.55,0.8,1.0'),
    'bonereaper': ('15', 0, 'reapers/Skeleton.nif', 'WeaponBack', 'violet', '0.8,0.85,0.8'),
    'fushammer': ('17', 0, 'tablet/fushammer.nif', 'WeaponBack', 'cyan', '0.85,0.9,0.95'),
    'soulrender': ('19', 0, 'tablet/soulrender.nif', 'WeaponMace', 'violet', '0.55,0.35,1.0'),
    'bound': ('22', 0, 'tablet/bound.nif', 'WeaponMace', 'violet', '0.6,0.2,0.95'),
    'giantclub': ('26', -1, 'tablet/giantclub.nif', 'WeaponBack', 'ember', '0.6,0.5,0.36'),
    'keyhammer': ('41', -1, 'priests/vahlok_keyhammer.nif', 'WeaponBack', 'cyan', '0.62,0.72,0.9'),
    'mistblade': ('42_clean', -1, 'priests/nahkriin_mistblade.nif', 'WeaponSword', 'cyan', '0.92,0.95,1.0'),
    'windcutter': ('43', -1, 'priests/volsung_windcutter.nif', 'WeaponSword', 'cyan', '0.6,0.95,1.0'),
    'glacier': ('44', -1, 'priests/zahkriisos_greatsword.nif', 'WeaponBack', 'cyan', '0.6,0.85,1.0'),
    'stormblade': ('45', 1, 'priests/otar_stormblade.nif', 'WeaponSword', 'cyan', '0.5,0.7,1.0'),
    'sacrifice': ('46', -1, 'priests/rahgot_dagger.nif', 'WeaponDagger', 'violet', '0.45,0.95,0.3'),
    'griefblade': ('47', -1, 'priests/krosis_griefblade.nif', 'WeaponSword', 'ember', '0.95,0.3,0.25'),
    'sealbreaker': ('48', 0, 'priests/hevnoraak_sealbreaker.nif', 'WeaponBack', 'violet', '0.45,1.0,0.45'),
    'nightcaller': ('49', 0, 'reapers/daedric.nif', 'WeaponBack', 'cyan', '0.5,0.42,1.0'),
    'arcanemaul': ('50', -1, 'priests/morokei_maul.nif', 'WeaponBack', 'cyan', '0.45,0.65,1.0'),
    'rapier': ('04', 1, 'classweap/rapier.nif', 'WeaponSword', 'cyan', '0.6,0.8,1.0'),   # (Dec 16: the Spellbound Rapier, #4)
    'wardshield': ('40', 0, 'tablet/wardshield.nif', 'SHIELD', 'gold', '1.0,0.8,0.4'),   # (Dec 16: the Dragonguard Ward-Shield, #40 - no grip: a shield)
}


def up4(img):
    """(Dec 16: the compact general-x4v3 - ten times quicker than x4plus on this CPU; tools/tabletnew.py's own did the first seven)"""
    import spandrel, torch, os
    m = spandrel.ModelLoader().load_from_file(os.environ.get('UP4_MODEL', '/home/claude/models/realesr-general-x4v3.pth')).model.eval()
    t = torch.from_numpy(img[..., ::-1].astype(np.float32) / 255.0).permute(2, 0, 1)[None]
    with torch.no_grad(): o = m(t)[0].permute(1, 2, 0).clamp(0, 1).numpy()
    return (o[..., ::-1] * 255).round().astype(np.uint8)


def up4s(c, strip=300):
    parts = []
    for a in range(0, c.shape[0], strip):
        b = min(c.shape[0], a + strip); a0, b0 = max(0, a - 8), min(c.shape[0], b + 8)
        parts.append(up4(c[a0:b0])[(a - a0) * 4:(a - a0) * 4 + (b - a) * 4])
    return np.concatenate(parts, 0)


def plain(im, t=20):
    f = im.astype(np.float32)
    bg = np.median(np.concatenate([f[:20].reshape(-1, 3), f[-20:].reshape(-1, 3)]), 0)
    m = (cv2.GaussianBlur(np.linalg.norm(f - bg, axis=2), (0, 0), 1.0) > t).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11)))
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    n_, lab, st, _ = cv2.connectedComponentsWithStats(m)
    return (lab == 1 + st[1:, 4].argmax()).astype(np.uint8)


DRAWN = set()   # (its picture draws the mist round the blade: the cut that leaves drawn smoke off, whatever it costs in area)


def bounds(nif):
    """its lit shapes' height (effects and particle systems left out)"""
    o = pathlib.Path('/tmp') / (nif.stem + '_bounds.obj')
    subprocess.run(['/home/claude/tools/nifobj', str(nif), str(o)], check=True)
    ys = [float(l.split()[2]) for l in open(o) if l.startswith('v ')]
    return min(ys), max(ys)


def settings(key, mc):
    """the outline's own reading: grip rows, its columns, the head above (outline pixels)"""
    H, Wd = mc.shape
    rows = np.where(mc.any(1))[0]; r0, r1 = rows.min(), rows.max()
    wd = mc.sum(1).astype(np.float32)
    sm = np.convolve(wd, np.ones(9) / 9, mode='same')
    # (the shaft's own width and line: the narrow quarter of the lower part, its middle column; the head or the guard: the last row, above
    # the pommel's tenth, that stands well wider than the shaft - counted only near the shaft's line, so a scythe's blade hanging beside it
    # stays the flat blade - the grip turned from just below it to the end, on the shaft's own columns)
    L_ = r1 - r0
    lowp = sm[r0 + int(0.4 * L_):r1 + 1]
    shaft = float(np.percentile(lowp[lowp > 0], 25)) if (lowp > 0).any() else 4.0
    cs_ = [np.mean(np.where(mc[r])[0]) for r in range(r0 + int(0.6 * L_), r1 + 1) if mc[r].any()]
    cc = float(np.median(cs_)) if cs_ else Wd / 2
    a_, b_ = int(max(0, cc - 3 * shaft)), int(min(Wd, cc + 3 * shaft + 1))
    smb = np.convolve(mc[:, a_:b_].sum(1).astype(np.float32), np.ones(9) / 9, mode='same')
    wide = np.where(smb[r0:r0 + int(0.9 * L_)] > max(2.2 * shaft, shaft + 12))[0]
    g0 = r0 + (int(wide.max()) + 3 if len(wide) else int(0.25 * L_))
    if g0 - r0 < 0.15 * L_: g0 = r0 + int(0.25 * L_)
    gx = (int(max(0, cc - 1.7 * shaft - 6)), int(min(Wd, cc + 1.7 * shaft + 7)))
    poly = [(0, int(g0)), (Wd, int(g0)), (Wd, 0), (0, 0)]
    return dict(grip=(int(g0), 0, int(r1)), grip_x=gx, bladepoly=poly)


def main(keys):
    from refcut import cut2
    for key in keys:
        n, k, model, prn, glow, emit = PICS[key]
        im = cv2.imread(str(ROOT / 'references' / 'eleven' / f'{n}.png'))
        m1 = cut2(im); m2 = plain(im, 20)
        m = m1 if (m1.sum() > 0.75 * m2.sum() or key in DRAWN) else m2
        ys, xs = np.where(m); pad = 10
        y0, y1, x0, x1 = max(0, ys.min() - pad), min(im.shape[0], ys.max() + pad + 1), max(0, xs.min() - pad), min(im.shape[1], xs.max() + pad + 1)
        c, mc = np.rot90(im[y0:y1, x0:x1], k).copy(), np.rot90(m[y0:y1, x0:x1], k).copy()
        (ROOT / 'build' / key).mkdir(parents=True, exist_ok=True); (ROOT / 'references' / key).mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(ROOT / 'references' / key / 'outline.png'), mc * 255)
        if not (ROOT / 'build' / key / 'up4.png').exists() or '--up' in sys.argv:
            cv2.imwrite(str(ROOT / 'build' / key / 'up4.png'), up4s(c))
        lo, hi = bounds(MESH / model)
        st = settings(key, mc)
        cfg = dict(wrap_lin=True, length=round(hi - lo, 1), foot=round(lo, 1), tex_full=True, skulls=[], body=1.8, blade=0.8, metal=None, glass=None,
                   black=True, rot=0, src=f'build/{key}/up4.png', src_crop=(0, 0), src_scale=2.0, mask=f'references/{key}/outline.png',
                   relief=0.35, smooth=1.0, sdf_blur=1.2, geo_relief=0.4, keep_frac=0.002, mask_erode=1, **st,
                   _model=model, _prn=prn, _glow=glow, _emit=emit)
        if prn == 'SHIELD':   # (a shield: no handle to turn, the whole face its plate)
            cfg.pop('grip', None); cfg.pop('grip_x', None); cfg['bladepoly'] = [[0, mc.shape[0]], [mc.shape[1], mc.shape[0]], [mc.shape[1], 0], [0, 0]]; cfg['blade'] = cfg['body']; cfg['geo_relief'] = 0.25; cfg['step'] = 6   # (no knife edge: a plate as thick at its rim as its middle)
        (ROOT / 'build' / key / 'auto.json').write_text(json.dumps(cfg))
        print(key, '#' + n, 'crop', c.shape[1], 'x', c.shape[0], 'grip', st['grip'], st['grip_x'], 'length', cfg['length'], 'foot', cfg['foot'])


if __name__ == '__main__':
    main([a for a in sys.argv[1:] if not a.startswith('--')] or list(PICS))
