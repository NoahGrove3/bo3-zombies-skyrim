#!/usr/bin/env python3
"""(Noah, Dec 1: "trim and loop the sounds ... give me previews to approve for each one before you put it in game") every take of
every sound in docs/workshop/v2/sfx.json - his own (the 38 he saved into Downloads/<folder>/<what>.wav) and the ElevenLabs takes made
for the rest - trimmed, looped and levelled the same way, then laid end to end per folder into one preview (AAC, .mp4) for the workshop's
Sounds tab (the artifact holds at most 512 files), with where each take starts.

    python3 tools/sfx_process.py <raw dir> <his dir> <gens.txt> <out dir> [replaced.txt]

  raw dir   ElevenLabs takes, <folder>__<file>__<generation>.mp3
  his dir   his own files, <folder>/<what>.wav (03_Nights_and_Rounds's were saved inside 02_Main_Menu: matched by their title)
  out dir   sfx_<folder>.mp4 previews + sfxprev.json (each take: folder, file, id, who, start and length in the sprite) +
            sfxproc.json (the cut and gain each take got, so the game's copies are made exactly the same way once he approves)

What each take gets:
  one-shots - the silence before it cut (5 ms kept), the tail cut where it falls 50 dB under its peak (+40 ms), a 3 ms fade in
              and a short cosine fade out, so nothing clicks;
  loops     - the silence at either end cut, then the end crossfaded into the start (equal power, a fifth of its length, at most
              0.6 s), so it plays round without a seam;
  level     - by BS.1770 loudness (K-weighted), its loudest 400 ms for a one-shot and its whole length for a loop: the HUD and
              menus at -20 LUFS, loops and ambience at -24, everything else at -14; never above -1 dBFS peak, never lifted more
              than 24 dB (a take that came back nearly silent is marked quiet instead of being blown up into hiss).
The first thing in each sprite is a single click at 0.10 s: the page finds it and counts every start from it, so the encoder's own
delay can't shift the takes (and a loop's ends meet exactly).
"""
import json, pathlib, re, subprocess, sys
import numpy as np
from scipy.signal import lfilter

SR = 48000
GAP = 0.35          # seconds of silence between takes in a sprite
MARK = 0.10         # the click the page lines the takes up by


def load(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(path), '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).astype(np.float64)


def kweight(x):
    """BS.1770 K-weighting at 48 kHz (its high shelf then its high-pass)"""
    b1, a1 = [1.53512485958697, -2.69169618940638, 1.19839281085285], [1.0, -1.69065929318241, 0.73248077421585]
    b2, a2 = [1.0, -2.0, 1.0], [1.0, -1.99004745483398, 0.99007225036621]
    return lfilter(b2, a2, lfilter(b1, a1, x, axis=0), axis=0)


def lufs(x, whole):
    y = kweight(x); p = (y ** 2).sum(axis=1)
    if whole or len(p) < int(0.4 * SR):
        m = p.mean()
    else:
        w = int(0.4 * SR); c = np.concatenate([[0], np.cumsum(p)]); m = ((c[w:] - c[:-w]) / w).max()
    return -0.691 + 10 * np.log10(max(m, 1e-12))


def target(label, loop):
    if loop or 'ambience' in label or label.endswith('_loop'): return -24.0
    if label.startswith(('01_UI_and_HUD/', '02_Main_Menu/')): return -20.0
    return -14.0


def process(x, label, loop):
    a = np.abs(x).max(axis=1); pk = a.max()
    if pk <= 0: return x, {'empty': True}
    on = np.nonzero(a > pk * 10 ** (-40 / 20))[0]; off = np.nonzero(a > pk * 10 ** (-50 / 20))[0]
    s0 = max(0, on[0] - int(0.005 * SR)); s1 = min(len(x), off[-1] + int(0.04 * SR))
    info = {'cut_start': round(s0 / SR, 4), 'cut_end': round(s1 / SR, 4), 'orig': round(len(x) / SR, 4)}
    if loop:
        y = x[s0:s1].copy(); n = len(y); X = min(int(0.6 * SR), n // 5)
        t = np.linspace(0, np.pi / 2, X)[:, None]
        head = y[:X] * np.sin(t) + y[n - X:] * np.cos(t)          # (the end fading out over the start fading in)
        y = np.concatenate([head, y[X:n - X]]); info['xfade'] = round(X / SR, 4)
    else:
        y = x[s0:s1].copy(); fi = min(int(0.003 * SR), len(y) // 4)
        y[:fi] *= np.linspace(0, 1, fi)[:, None]
        fo = min(int(0.12 * SR), len(y) // 5)
        y[len(y) - fo:] *= (0.5 + 0.5 * np.cos(np.linspace(0, np.pi, fo)))[:, None]
    L = lufs(y, loop); T = target(label, loop); g = T - L
    peak = 20 * np.log10(max(np.abs(y).max(), 1e-9)); g = min(g, -1.0 - peak, 24.0)   # (a near-silent take isn't lifted into hiss)
    info.update({'lufs_in': round(float(L), 2), 'target': T, 'gain_db': round(float(g), 2), 'len': round(len(y) / SR, 4), 'quiet': bool(L < -45)})
    return y * 10 ** (g / 20), info


def main():
    raw, his, gens, out = map(pathlib.Path, sys.argv[1:5]); out.mkdir(parents=True, exist_ok=True)
    # (his redos: the takes he marked Redo that have been made again - generation ids, or <folder>/<file>#his - are left out)
    gone = set(pathlib.Path(sys.argv[5]).read_text().split()) if len(sys.argv) > 5 else set()
    S = json.loads((pathlib.Path(__file__).resolve().parents[1] / 'docs/workshop/v2/sfx.json').read_text())
    items = {f"{f['id']}/{i['file']}": i for f in S['folders'] for i in f['items']}
    by_what = {re.sub(r'[\\/:*?"<>|]', '', i['what']).strip(): k for k, i in items.items()}   # (Windows drops these from a name)
    takes = {}                                            # label -> [(id, who, path)]
    for p in sorted(his.rglob('*.wav')):
        k = by_what.get(p.stem)
        if not k: sys.exit(f'his file not matched to a sound: {p}')
        if f'{k}#his' not in gone: takes.setdefault(k, []).append(('his', 'his', p))
    order = [l.split()[2] for l in open(gens)]            # (the order they were made: take 1, 2, 3)
    files = {p.stem.rsplit('__', 1)[1]: p for p in raw.glob('*.mp3')}
    for g in order:
        if g in gone: continue
        p = files[g]; k = p.stem.rsplit('__', 1)[0].replace('__', '/')
        takes.setdefault(k, []).append((g, 'eleven', p))
    miss = [k for k in items if k not in takes and not items[k].get('own')]
    if miss: print('no takes yet (being made):', miss)
    prev, proc = {}, {}
    for f in S['folders']:
        fid = f['id']; parts = [np.zeros((int(MARK * SR), 2))]
        click = np.zeros((1, 2)); click[0] = 0.9; parts.append(click); parts.append(np.zeros((int(GAP * SR), 2)))
        pos = MARK + 1 / SR + GAP; rows = []
        for i in f['items']:
            k = f"{fid}/{i['file']}"
            for n, (tid, who, p) in enumerate(takes.get(k, []), 1):
                y, info = process(load(p), k, i['loop'])
                rows.append({'file': i['file'], 'id': tid, 'who': who, 'n': n, 't': round(pos - MARK, 5), 'len': info['len'], 'loop': i['loop']} | ({'quiet': 1} if info['quiet'] else {}))
                proc[f'{k}#{tid}'] = dict(info, src=p.name, loop=i['loop'])
                parts += [y, np.zeros((int(GAP * SR), 2))]; pos += len(y) / SR + GAP
        pcm = (np.clip(np.concatenate(parts), -1, 1) * 32767).astype('<i2').tobytes()
        dst = out / f'sfx_{fid[:2]}.mp4'     # (AAC in an .mp4: the artifact keeps these as assets, outside its 512 files)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 's16le', '-ar', str(SR), '-ac', '2', '-i', '-', '-vn', '-c:a', 'aac',
                        '-b:a', '128k', '-movflags', '+faststart', str(dst)], input=pcm, check=True)
        prev[fid] = {'sprite': f'snd/{dst.name}', 'mark': MARK, 'takes': rows}
        print(fid, len(rows), 'takes', round(pos, 1), 's', round(dst.stat().st_size / 1e6, 2), 'MB')
    (out / 'sfxprev.json').write_text(json.dumps(prev, separators=(',', ':')))
    (out / 'sfxproc.json').write_text(json.dumps(proc, indent=0))


if __name__ == '__main__':
    main()
