"""(Noah, Dec 17, 09:55) "I need the audio to match the visuals on the echo alter so it lines up like the glow pulsing in rhythm with
the idle sound and the freeing and idle sounds for cursed and freed" - the Echo Altar's sounds (his ElevenLabs takes, build/altarsfx/)
and the light that follows them:

  - each idle loop's loudness, smoothed (0.15 s), is the glow's pulse: the runes swell and ebb with the hum (cursed and freed alike);
  - the freeing's burst (the loudest moment of its sound) is when the heart flares and the sparks fly;
  - the discovery's thuds are when the stones lock in.

The same curves go into the game (src/AltarSync.h, written by `python3 tools/altarsound.py header`), so the game's glow follows the loop
it is playing.
    from altarsound import Env, PICK"""
import pathlib, sys, wave
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
SFX = ROOT / 'build' / 'altarsfx'
# his takes, picked by their shape: the freeing's that swells three seconds then bursts; the loops with the clearest pulse
PICK = {'discover': 'discover_b', 'cursed': 'cursed_a', 'freed': 'freed_a', 'freeing': 'freeing_b', 'rise': 'rise_a'}
RATE = 100   # envelope samples a second


def read(name):
    w = wave.open(str(SFX / f'{PICK.get(name, name)}.wav'))
    sr = w.getframerate()
    x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32).reshape(-1, w.getnchannels()) / 32768
    return x, sr


class Env:
    """a sound's loudness over time, 0..1 (its own quiet to its own loud), smoothed; looped ones wrap"""
    def __init__(self, name, smooth=0.15, loop=False):
        x, sr = read(name)
        m = x.mean(1)
        hop = sr // RATE
        e = np.sqrt(np.convolve(m * m, np.ones(hop) / hop, 'same'))[::hop]
        k = max(1, int(smooth * RATE))
        if loop:   # (smoothed round the seam too)
            e2 = np.concatenate([e[-k:], e, e[:k]])
            e = np.convolve(e2, np.ones(k) / k, 'same')[k:-k]
        else:
            e = np.convolve(e, np.ones(k) / k, 'same')
        lo, hi = np.percentile(e, 5), np.percentile(e, 98)
        self.e = np.clip((e - lo) / max(1e-6, hi - lo), 0, 1).astype(np.float32)
        self.loop = loop
        self.secs = len(self.e) / RATE
        self.peak = float(np.argmax(np.convolve(e, np.ones(10) / 10, 'same')) / RATE)
        raw = np.sqrt(np.convolve(m * m, np.ones(hop) / hop, 'same'))[::hop]
        self.flux = np.maximum(0, np.diff(raw, prepend=raw[0]))
        # (its hit: where the loudness first climbs past 70% of its loudest - the front of the burst, not its tail)
        sm = np.convolve(raw, np.ones(5) / 5, 'same')
        self.attack = float(np.argmax(sm >= 0.7 * sm.max()) / RATE)

    def __call__(self, t):
        i = t * RATE
        if self.loop: i = i % len(self.e)
        i = min(max(i, 0), len(self.e) - 1)
        a = int(i); b = min(a + 1, len(self.e) - 1) if not self.loop else (a + 1) % len(self.e); f = i - a
        return float(self.e[a] * (1 - f) + self.e[b] * f)


def mix(parts, secs, out):
    """parts: (name, start, gain, fade_in, fade_out_at, fade_out_len, loop) - mixed to a 44.1 kHz stereo wav of secs"""
    sr = 44100
    acc = np.zeros((int(secs * sr), 2), np.float32)
    for name, start, gain, fin, fo_at, fo_len, loop in parts:
        x, xsr = read(name)
        if x.shape[1] == 1: x = np.repeat(x, 2, 1)
        n0 = int(start * sr)
        n = len(acc) - n0
        if n <= 0: continue
        y = np.tile(x, (n // len(x) + 1, 1))[:n] if loop else x[:n]
        g = np.full(len(y), gain, np.float32)
        tt = np.arange(len(y)) / sr
        if fin > 0: g *= np.clip(tt / fin, 0, 1)
        if fo_at is not None: g *= np.clip(1 - (tt + start - fo_at) / fo_len, 0, 1)
        acc[n0:n0 + len(y)] += y * g[:, None]
    acc = np.clip(acc, -1, 1)
    with wave.open(str(out), 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((acc * 32767).astype(np.int16).tobytes())
    return out


def header():
    """src/AltarSync.h: the idle loops' pulse curves (20 a second) and the freeing's burst time, for the game's glow"""
    out = ROOT / 'src' / 'AltarSync.h'
    L = ['// written by tools/altarsound.py header - the Echo Altar\'s light follows its sounds (Noah, Dec 17)', '#pragma once', '#include <array>', '',
         'namespace AltarSync', '{']
    for key in ('cursed', 'freed'):
        e = Env(key, loop=True)
        n = int(e.secs * 20)
        vals = [e(i / 20) for i in range(n)]
        L.append(f'\tinline constexpr float k{key.title()}Secs = {e.secs:.3f}f;')
        L.append(f'\tinline constexpr std::array<float, {n}> k{key.title()}Pulse = {{ ' + ', '.join(f'{v:.3f}f' for v in vals) + ' };')
    f = Env('freeing')
    L.append(f'\tinline constexpr float kFreeingBurst = {f.attack:.3f}f;   // (the freeing sound\'s burst: the heart flares then)')
    L.append(f'\tinline constexpr float kFreeingSecs = {f.secs:.3f}f;')
    # (the approved discovery, tools/altardiscoverpreview.py: the same timings) the rise, then the stones assembling
    import altardiscoverpreview as D
    plat, pil = D.rise_times()
    locks = D.lock_times()
    L.append(f'\tinline constexpr float kRise = {D.RISE:.3f}f;   // (the discovery sound starts here)')
    L.append(f'\tinline constexpr float kPlatLand = {plat:.3f}f;   // (the platform lands on the rise sound\'s thump)')
    L.append('\tinline constexpr std::array<float, 6> kPillarLand{ ' + ', '.join(f'{x:.3f}f' for x in pil) + ' };')
    L.append('\tinline constexpr std::array<float, 7> kLock{ ' + ', '.join(f'{x:.3f}f' for x in locks) + ' };   // (the six stones, then the heart)')
    L.append(f'\tinline constexpr float kLift = {D.LIFT:.3f}f, kIdleAt = {D.IDLE_T:.3f}f, kPlatDrop = {D.PLAT_DROP:.1f}f, kPillarDrop = {D.PILLAR_DROP:.1f}f;')
    L.append('\tinline constexpr std::array<std::array<float, 3>, 7> kFallen{ { ' + ', '.join('{ %.1ff, %.1ff, %.1ff }' % tuple(f) for f in D.FALLEN + [D.HEART_FALLEN]) + ' } };   // (x, y, yaw deg on the platform)')
    L.append(f'\tinline constexpr float kTop = {D.TOP:.1f}f;')
    L += ['\tinline float Pulse(const float* a_v, int a_n, float a_secs, float a_t)', '\t{',
          '\t\tfloat i = a_t / a_secs * a_n; i -= static_cast<float>(static_cast<int>(i / a_n)) * a_n; if (i < 0) i += a_n;',
          '\t\tconst int a = static_cast<int>(i) % a_n, b = (a + 1) % a_n; const float f = i - static_cast<float>(static_cast<int>(i));',
          '\t\treturn a_v[a] * (1 - f) + a_v[b] * f;', '\t}', '}']
    out.write_text('\n'.join(L) + '\n')
    print(out)


if __name__ == '__main__':
    if sys.argv[1:] == ['header']: header()
    else:
        for k in ('discover', 'freeing'): e = Env(k); print(k, 'peak', e.peak, 'attack', e.attack, 'secs', e.secs)
        for k in ('cursed', 'freed'): print(k, 'secs', Env(k, loop=True).secs)
