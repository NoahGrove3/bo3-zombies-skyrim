#!/usr/bin/env python3
"""(Noah, Dec 3: his Sounds tab - Select "should be a low hum pulse", Tab open "a low hum opening something", Tab switch "a low hum
for switching"; his answer: "Reuse the menu-move takes") three menu sounds made from the low-hum takes he picked for menu move
(assets/sound/v2/01_UI_and_HUD/ui_move_<n>.wav), each cut to its moment, written over the old takes with the same names (so the
records in sheets/sounds.json are unchanged):

  ui_select      ui_move 4, two semitones deeper: a heavier pulse than moving
  ui_tab_open    ui_move 1, gliding up three semitones to its own pitch as it swells in: something opening
  ui_tab_switch  ui_move 2 (the brighter of the four) as it is

    python3 tools/sfx_reuse.py      (tools/sfx_install.py leaves these three alone: sfx_map.REUSE)"""
import json, pathlib, wave
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
D = ROOT / 'assets' / 'sound' / 'v2' / '01_UI_and_HUD'
GAME_DIR = 'fx\\CurseOfAlduin\\v2\\01_UI_and_HUD'
PLAN = {'ui_select': (4, -2.0, -2.0, 0.0), 'ui_tab_open': (1, -3.0, 0.0, 0.06), 'ui_tab_switch': (2, 0.0, 0.0, 0.0)}   # (take, semitones at start, at end, fade-in s)


def load(p):
    w = wave.open(str(p)); sr, ch, n = w.getframerate(), w.getnchannels(), w.getnframes()
    return np.frombuffer(w.readframes(n), '<i2').reshape(-1, ch).astype(np.float64) / 32768, sr


def save(p, y, sr):
    w = wave.open(str(p), 'wb'); w.setnchannels(y.shape[1]); w.setsampwidth(2); w.setframerate(sr)
    w.writeframes((np.clip(y, -1, 1) * 32767).astype('<i2').tobytes()); w.close()


def glide(x, s0, s1):
    """played at a rate that moves from s0 to s1 semitones over its length (lower: slower and longer)"""
    n = len(x); t, out = 0.0, []
    while t < n - 1:
        k = t / n
        r = 2 ** ((s0 + (s1 - s0) * k) / 12)
        i = int(t); f = t - i
        out.append(x[i] * (1 - f) + x[i + 1] * f)
        t += r
    return np.array(out)


def main():
    made = {}
    for name, (take, s0, s1, fin) in PLAN.items():
        x, sr = load(D / f'ui_move_{take}.wav')
        y = glide(x, s0, s1) if (s0 or s1) else x.copy()
        if fin:
            k = int(fin * sr); y[:k] *= np.linspace(0, 1, k)[:, None]
        y *= 0.35 / max(1e-6, np.abs(y).max())
        save(D / f'{name}_1.wav', y, sr)
        made[name] = {'from': f'ui_move_{take}', 'semitones': [s0, s1], 'fade_in': fin, 'seconds': round(len(y) / sr, 3)}
        print(name, made[name])
    inst = ROOT / 'tools' / 'data' / 'sfx_installed.json'
    d = json.loads(inst.read_text())
    for name in PLAN:
        k = f'01_UI_and_HUD/{name}'
        d['sounds'][k].update(ids=[f'reuse:{made[name]["from"]}'], files=[f'{GAME_DIR}\\{name}_1.wav'], takes=1)
    inst.write_text(json.dumps(d, indent=0))


if __name__ == '__main__':
    main()
