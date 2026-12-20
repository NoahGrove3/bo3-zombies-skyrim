"""(Noah, Dec 20: "are you able to upcale all the other images we got from 11laps so they all have 4k resolution and clear picture?" - his
picks: All of them, You do it here, 2560x1440) every one of his ElevenLabs pictures the game shows, from its 1280 x 720 original: Real-ESRGAN
general-x4v3 (tools/refbuild.py up4s) to 5120 x 2880, brought down to 2560 x 1440 - and, since the network smooths the paintings' fine
texture away (snow grain, wood, window frames), the original's own fine detail laid back on it (its Lanczos 2x less a 1.6 px blur) and a
light final crispening. Checked on load_01 against the old (the original stretched 2x and sharpened: white halos) and the plain network
(soft): build/upui/cmp3.png. The 4x result is cached in build/upui/<name>.png. The Alchemist's class picture keeps its emblem swap (tools/classart_emblems.py
reads the same cache). The lore pages stay 1024 x 576 DXT1 (a book page shows them small) but are made from the clean upscale.
    python3 tools/upscale_ui.py [name-filter]"""
import os, sys, glob, cv2, numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from refbuild import up4s
C = os.path.join(ROOT, 'build/upui'); os.makedirs(C, exist_ok=True)
UI = os.path.join(ROOT, 'assets/ui')
R = lambda *p: os.path.join(ROOT, 'references', *p)

JOBS = []   # (source, cache name, destination or None)
for f in sorted(glob.glob(R('loading', 'load_*.png'))):
    n = os.path.basename(f)[:-4]; JOBS.append((f, n, os.path.join(UI, n + '.jpg')))
for k in ('alchemist', 'battlemage', 'necromancer', 'spellsword'):
    JOBS.append((R('classart', k + '.png'), 'class_' + k, None if k == 'alchemist' else os.path.join(UI, f'class_{k}.jpg')))
for f in sorted(glob.glob(R('trialcards', '*.png'))):
    n = os.path.basename(f)[:-4]; JOBS.append((f, 'trial_' + n, os.path.join(UI, f'trial_{n}.jpg')))
for pre in ('setup_', 'codex_', 'whisper_', 'pillar_'):
    for f in sorted(glob.glob(R('cards', pre + '*.png'))):
        n = os.path.basename(f)[:-4]; JOBS.append((f, n, os.path.join(UI, n + '.jpg')))
for f in sorted(glob.glob(R('cards', 'lore_*.png'))):
    n = os.path.basename(f)[:-4]; JOBS.append((f, n, 'LORE'))


def hybrid(src, big, w, h):
    lz = cv2.resize(cv2.imread(src)[..., :3], (w, h), interpolation=cv2.INTER_LANCZOS4).astype(np.float32)
    esr = cv2.resize(big, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32)
    out = esr + 0.9 * (lz - cv2.GaussianBlur(lz, (0, 0), 1.6 * w / 2560))
    out = np.clip(out, 0, 255)
    out = out + 0.35 * (out - cv2.GaussianBlur(out, (0, 0), 0.8))
    return np.clip(out, 0, 255).astype(np.uint8)


def up(src, name):
    p = os.path.join(C, name + '.png')
    if not os.path.exists(p):
        cv2.imwrite(p, up4s(cv2.imread(src)[..., :3], 180))
    return cv2.imread(p)


if __name__ == '__main__':
    filt = sys.argv[1] if len(sys.argv) > 1 else ''
    for src, name, dst in JOBS:
        if filt not in name or dst is None and filt == 'x': continue
        big = up(src, name)
        if dst is None:
            print('cached', name); continue
        if dst == 'LORE':
            from assets import write_dds_mips
            im = hybrid(src, big, 1024, 576)
            from PIL import Image; write_dds_mips(Image.fromarray(im[..., ::-1].copy()), os.path.join(ROOT, f'assets/fx/Textures/CurseOfAlduin/lore/{name}.dds'), 'DXT1')
        else:
            cv2.imwrite(dst, hybrid(src, big, 2560, 1440), [cv2.IMWRITE_JPEG_QUALITY, 94])
        print('done', name)
