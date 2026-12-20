"""(Noah, Dec 20) "make sure all the sound effects in my mod fade in and out so it's not a hard pause or a hard start when hearing the
sound effect. So it needs to be blended in a way where the sound effect is still heard."

Every one-shot sound we ship (assets/sound/un, v2, classvo) gets:
  - a short raised-cosine fade-in: 4% of its length, 6-30 ms - long enough that nothing clicks on, short enough that the hit still lands;
  - an equal-power (cosine) fade-out over its tail: 15% of its length, 40-300 ms - the end eases away instead of stopping.
Loops (sheets/sounds.json loop rows) are left alone - they must loop seamlessly; Audio.cpp eases them in (0.35 s) and fades every
stop. Music is not touched. Done files are stamped by content hash in tools/sfxfades_done.json, so running it again changes nothing.

    python3 tools/sfxfades.py            -> rewrites the files in place, prints the changed paths
"""
import hashlib, json, os, sys, wave
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIRS = ['assets/sound/un', 'assets/sound/v2', 'assets/sound/classvo']
STAMP = os.path.join(ROOT, 'tools/sfxfades_done.json')


def loops():
    rows = json.load(open(os.path.join(ROOT, 'sheets/sounds.json')))['rows']
    out = set()
    for r in rows:
        if r.get('loop'):
            for f in [r.get('file')] + list(r.get('files') or []):
                if f:
                    out.add(os.path.basename(f.replace('\\', '/')).lower())
    return out


def sha(path):
    return hashlib.sha256(open(path, 'rb').read()).hexdigest()


def fade(path):
    with wave.open(path, 'rb') as w:
        p = w.getparams()
        raw = w.readframes(p.nframes)
    if p.sampwidth != 2 or p.nframes < 64:
        return False
    a = np.frombuffer(raw, dtype='<i2').astype(np.float32).reshape(-1, p.nchannels)
    n, sr = len(a), p.framerate
    fi = int(np.clip(0.04 * n, 0.006 * sr, 0.030 * sr))
    fo = int(np.clip(0.15 * n, 0.040 * sr, 0.300 * sr))
    fi, fo = min(fi, n // 4), min(fo, n // 2)
    t = np.linspace(0, 1, fi, endpoint=False)
    a[:fi] *= (0.5 - 0.5 * np.cos(np.pi * t))[:, None]
    t = np.linspace(0, 1, fo)
    a[n - fo:] *= np.cos(0.5 * np.pi * t)[:, None]
    a[-1] = 0
    out = np.clip(np.round(a), -32768, 32767).astype('<i2').tobytes()
    with wave.open(path, 'wb') as w:
        w.setparams(p)
        w.writeframes(out)
    return True


def main():
    done = json.load(open(STAMP)) if os.path.exists(STAMP) else {}
    skip = loops()
    changed = []
    for d in DIRS:
        base = os.path.join(ROOT, d)
        if not os.path.isdir(base):
            continue
        for dp, _, fs in os.walk(base):
            for f in sorted(fs):
                if not f.lower().endswith('.wav') or f.lower() in skip or '_loop' in f.lower():
                    continue
                path = os.path.join(dp, f)
                rel = os.path.relpath(path, ROOT).replace('\\', '/')
                if done.get(rel) == sha(path):
                    continue
                if fade(path):
                    done[rel] = sha(path)
                    changed.append(rel)
    json.dump(done, open(STAMP, 'w'), indent=0, sort_keys=True)
    print('\n'.join(changed))
    print(f'{len(changed)} sounds faded, {len(skip)} loops left alone', file=sys.stderr)


if __name__ == '__main__':
    main()
