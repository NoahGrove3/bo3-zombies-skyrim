"""(Dec 17) batch B's reel: each Easter egg piece beside his original picture, turning slowly with its particles running on the numbers
the game's systems have (tools/eggpieces.py). The light on the piece is its glow map in its own colours, breathing as in the game.

    python3 tools/eggpreview.py [names...]        -> build/eggpieces/egg_preview.mp4
    STILL=1 python3 tools/eggpreview.py name       -> build/eggpieces/still_<name>.jpg (one frame, to check)"""
import math, os, subprocess, sys, pathlib
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import eggpieces as E
import trialpieces as TP
import trialpreview as TV
import altarpreview as AP

OUT = E.OUT
FPS = TV.FPS
SECS = float(os.environ.get('PSECS', '4.0'))

LABELS = {
    'blackwood': 'Craft the Wand - the blackened wood',
    'brassfitting': 'Craft the Wand - a Dwemer brass fitting',
    'brazier': "Craft the Wand - the brew cauldron",
    'bladeshard': 'The Forging - a blade shard',
    'quenchstone': 'The Forging - the quench stone',
    'bonepillar': 'The Ossuary - a bone pillar',
    'chainstake': "The Ossuary - the Colossus's chain stake",
    'chainrun': "The Ossuary - the chain itself (real 3D links)",
    'spineshard': 'Rebuild the Spear - a falling spine piece',
    'spearice': 'Rebuild the Spear - the ice-bound spearhead',
    'spellring': 'Rebuild the Spear - the spell ring',
    'spiritstone': 'Rebuild the Spear - a spirit-stone',
}
PICS = {'spearice': 'egg_spearhead_ice', 'chainstake': 'egg_colossus_chains', 'chainrun': 'egg_colossus_chains'}
ORDER = ['blackwood', 'brassfitting', 'brazier', 'bladeshard', 'quenchstone', 'bonepillar', 'chainstake', 'chainrun',
         'spineshard', 'spearice', 'spellring', 'spiritstone']


def ground_of(name):
    if name in E.FLAT: return E.FLAT[name]['ground']
    return E.ROUND[name]['ground'] if name in E.ROUND else True


def mats_of(name):
    V, T, F = TP.read_obj(OUT / f'{name}.obj')
    return sorted({m for m, *_ in F})


def frames(name, secs, out, fixa=None):
    g = ground_of(name)
    V, T, F, _ = TP.model_frame(name, g)
    texs = {m: TV.load_tex(m) for m in mats_of(name)}
    # (see-through materials - the ice: drawn after the solid ones, blended by their own alpha)
    clear = {m for m, t in texs.items() if t[0].shape[-1] == 4 and t[0][..., 3].min() < 250}
    meshes = [(V, T, [f for f in F if f[0] not in clear], 0)]
    cmesh = [(V, T, [f for f in F if f[0] in clear], 0)] if clear else None
    atex = {m: (np.repeat(t[0][..., 3:4], 3, -1), t[1], None) for m, t in texs.items() if m in clear}
    lo, hi = V.min(0), V.max(0)
    size = float(max(hi - lo)); mid = (lo + hi) / 2
    sim = TV.Sim(E.egg_systems(name))
    RW, RH = TV.RW, TV.RH
    yy = np.linspace(0, 1, RH)[:, None, None]
    bg = (np.array([0.010, 0.012, 0.022]) * (1 - yy) + np.array([0.035, 0.034, 0.040]) * yy).astype(np.float32) * np.ones((1, RW, 1), np.float32)
    emit = E.EMIT.get(name) or E.REMIT.get(name, 1.4)
    elev = E.ROUND[name].get('elev', 0.30) if name in E.ROUND else 0.18
    if os.environ.get('ELEV'): elev = float(os.environ['ELEV'])
    dk = E.ROUND[name].get('dist', 2.5) if name in E.ROUND else 2.5
    for k in range(int(1.5 * FPS)): sim.step(-1.5 + k / FPS, 1 / FPS)
    n = 1 if fixa is not None else int(secs * FPS)
    for i in range(n):
        t = i / FPS
        sim.step(t, 1 / FPS)
        a = math.radians(fixa if fixa is not None else -40 + 80 * t / secs)
        dist = size * dk
        eye = (mid[0] + math.sin(a) * dist, mid[1] - math.cos(a) * dist, mid[2] + size * elev)
        cam = AP.Cam(eye, tuple(mid), 40, RW, RH)
        Z, alb, nrm, spec, glow, mat = AP.gbuffer(cam, meshes, texs)
        L = np.array([0.4, -0.6, 0.7], np.float32); L /= np.linalg.norm(L)
        nd = np.clip((nrm * L).sum(-1), 0, 1)[..., None]
        img = alb * (np.array([0.78, 0.80, 0.90], np.float32) * nd * 1.15 + 0.30)
        breathe = 0.8 + 0.35 * (0.5 - 0.5 * math.cos(2 * math.pi * t / 4.0))
        em = glow * emit * 0.85 * breathe
        img = img + em + cv2.GaussianBlur(em, (0, 0), 5) * 0.3 + cv2.GaussianBlur(em, (0, 0), 16) * 0.12
        img = np.where(np.isinf(Z)[..., None], bg, img)
        if cmesh:
            Zc, albc, nrmc, specc, glowc, _ = AP.gbuffer(cam, cmesh, texs)
            _, al, _, _, _, _ = AP.gbuffer(cam, cmesh, atex)
            ndc = np.abs((nrmc * L).sum(-1))[..., None]
            ic = albc * (np.array([0.78, 0.80, 0.90], np.float32) * ndc * 1.15 + 0.30) + glowc * emit * 0.85 * breathe
            ic = ic + np.clip((nrmc * L).sum(-1), 0, 1)[..., None] ** 24 * 0.5        # (a glint off the ice)
            a = np.where((Zc < Z)[..., None], al[..., :1], 0)
            img = img * (1 - a) + ic * a
            Z = np.minimum(Z, Zc)
        img = img + TV.splat(cam, Z, sim.frame())
        out(TV.tone(img), t)


def writer(name, d):
    pic = PICS.get(name, f'egg_{name}')
    ref = Image.open(E.REF / f'{pic}.png').convert('RGB'); ref.thumbnail((TV.PW - 40, TV.H - 160))
    font = ImageFont.truetype(TV.FONT, 30); small = ImageFont.truetype(TV.FONT, 22)
    idx = [0]
    def out(img, t):
        canvas = Image.new('RGB', (TV.W, TV.H), (8, 8, 10))
        canvas.paste(ref, ((TV.PW - ref.width) // 2, (TV.H - ref.height) // 2))
        canvas.paste(Image.fromarray((img * 255).astype(np.uint8)), (TV.PW, 0))
        dr = ImageDraw.Draw(canvas)
        dr.text((30, 24), 'his picture', font=small, fill=(170, 170, 170))
        dr.text((TV.PW + 30, 24), 'in game', font=small, fill=(170, 170, 170))
        dr.text((30, TV.H - 60), LABELS.get(name, name), font=font, fill=(235, 225, 205))
        canvas.save(d / f'{idx[0]:05d}.jpg', quality=92)
        idx[0] += 1
    return out


def main(sel):
    if os.environ.get('STILL'):
        for name in sel:
            d = OUT / 'still'; d.mkdir(exist_ok=True)
            for a in [float(x) for x in os.environ.get('STILLA', '-35,35').split(',')]:
                frames(name, 1, writer(name, d), fixa=a)
                os.replace(d / '00000.jpg', OUT / f'still_{name}_{int(a)}.jpg')
        return
    jobs = int(os.environ.get('JOBS', '2')); pids = []
    for w in range(jobs):
        pid = os.fork()
        if pid == 0:
            for j, name in enumerate(sel):
                if j % jobs != w: continue
                d = OUT / f'clip_{name}'; d.mkdir(exist_ok=True)
                for f in d.glob('*.jpg'): f.unlink()
                frames(name, SECS, writer(name, d))
                tmp = OUT / f'clip_{name}.part.mp4'
                subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', str(d / '%05d.jpg'), '-c:v', 'libx264',
                                '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-crf', '17', str(tmp)], check=True)
                os.replace(tmp, OUT / f'clip_{name}.mp4')
                print('clip', name, flush=True)
            os._exit(0)
        pids.append(pid)
    for p in pids: os.waitpid(p, 0)
    lst = OUT / 'clips.txt'
    lst.write_text(''.join(f"file '{OUT / f'clip_{n}.mp4'}'\n" for n in ORDER if (OUT / f'clip_{n}.mp4').exists()))
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', str(lst), '-c', 'copy', str(OUT / 'egg_preview.mp4')], check=True)
    print(OUT / 'egg_preview.mp4')


if __name__ == '__main__':
    main(sys.argv[1:] or ORDER)
