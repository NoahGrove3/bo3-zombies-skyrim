"""(Noah, Dec 24, 00:09: "I also want better sound effects for the echo alter and rune crush animations") the altar's four moments and the rune's crushing, from ElevenLabs takes (build/sfx24,
flow Th77ZpjFEi4Ffo2idOKC) laid on their animations' own beats, one stone hall round all of them -> assets/sound/v2/30_Dec24.      python3 tools/altarmix.py"""
import math, pathlib, subprocess, wave
import numpy as np
from scipy.signal import fftconvolve, butter, sosfilt
ROOT = pathlib.Path(__file__).resolve().parent.parent; S = ROOT / 'build/sfx24'; OUT = ROOT / 'assets/sound/v2/30_Dec24'; SR = 44100; C = {}
def take(n):
    """a take, its silence kept, brought to a peak of 1"""
    if n not in C: a = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', str(S / f'{n}.mp3'), '-ac', '1', '-ar', str(SR), '-f', 's16le', '-'], capture_output=True, check=True).stdout, '<i2') / 32768.; C[n] = a / np.abs(a).max()
    return C[n]
def pitch(a, k): return np.interp(np.arange(0, len(a) - 1, k), np.arange(len(a)), a)
def band(a, lo=None, hi=None):
    if lo: a = sosfilt(butter(2, lo, 'hp', fs=SR, output='sos'), a)
    if hi: a = sosfilt(butter(2, hi, 'lp', fs=SR, output='sos'), a)
    return a
_r = np.random.default_rng(9); _t = np.arange(int(2.6 * SR)) / SR; HALL = band(_r.normal(0, 1, len(_t)) * np.exp(-_t / .55), 90, 3200) * np.minimum(1, _t / .012); HALL /= math.sqrt((HALL ** 2).sum())
class Mix:
    def __init__(s, dur): s.T = np.zeros(int(dur * SR)); s.dur = dur
    def put(s, a, at, v=1., k=1., fi=.004, fo=.12, dur=None, lo=None, hi=None, peak=False):
        """at: when it starts - or, with peak, when its loudest moment lands"""
        a = pitch(a, k) if k != 1 else a.copy(); a = band(a, lo, hi) if lo or hi else a; i = int((at if not peak else at - np.abs(a).argmax() / SR) * SR); a = a[: int(dur * SR)] if dur else a
        q = int(fi * SR); a[:q] *= np.linspace(0, 1, q) ** 1.5; q = min(len(a), int(fo * SR)); a[-q:] *= np.cos(np.linspace(0, math.pi / 2, q))
        if i < 0: a, i = a[-i:], 0
        a = a[: max(0, len(s.T) - i)]; s.T[i:i + len(a)] += a * v
    def out(s, name, wet=.22, peak=.80, end=.6, drive=1.15):
        a = s.T + fftconvolve(s.T, HALL)[: len(s.T)] * wet; a = np.tanh(a * drive); q = int(end * SR); a[-q:] *= np.cos(np.linspace(0, math.pi / 2, q)) ** 1.5; a *= peak / np.abs(a).max(); save(name, a); return a
def save(name, a):
    w = wave.open(str(OUT / f'{name}.wav'), 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(a, -1, 1) * 32767).astype('<i2').tobytes()); w.close(); print(name, round(len(a) / SR, 2), 's  peak', round(float(np.abs(a).max()), 2), 'rms', round(float(np.sqrt((a ** 2).mean())), 3))


def discovery():
    m = Mix(10.5); T1, RI, TP, TH = .55, 1.55, [3.55 + .3 * i for i in range(6)], 5.75
    m.put(take('al_strike_1'), T1, .85, peak=True); m.put(take('al_burst_2'), T1, .55, 1.1, peak=True, fo=1.); m.put(take('al_ring_1'), .52, .42, fo=.5); m.put(take('al_ring_2'), .75, .22, .9, fo=.5)
    m.put(take('al_rise_1'), RI - .45, .55, .95, fi=.4, fo=.4); m.put(take('al_rise_2'), RI - .2, .50, .8, fi=.5, fo=.5)
    for i, t in enumerate(TP): k = (1.04, .96, 1.0, .92, .98, .88)[i]; m.put(take(f'al_pillar_{1 + i % 2}'), t + .24, .55 + .04 * i, k, peak=True); m.put(take('al_strike_2'), t + .02, .30 + .02 * i, 1.12 - .04 * i, peak=True, dur=1.1, fo=.7, lo=500)
    m.put(take('al_strike_2'), TH, .85, .9, peak=True); m.put(take('al_burst_1'), TH + .02, .70, peak=True); m.put(take('al_heart_1'), TH + .12, .34, .5, fo=2., hi=1500); m.put(take('al_heart_2'), TH + .10, .14, .75, fo=2., hi=2200)
    m.put(cursed_bed(), TH + .3, .22, fi=2., fo=1.6, dur=4.4); return m.out('altar_rise_3', .26, .86, 1.5)
def cursed_bed(): a = take('al_cursed_2'); return a
def loop(name, a, rms, peak=.5):   # (its end laid over its start, so it goes round with no seam)
    q = int(1.5 * SR); u = np.linspace(0, math.pi / 2, q); b = a[q:].copy(); b[-q:] = b[-q:] * np.cos(u) + a[:q] * np.sin(u); a = b; a = a - a.mean(); a = a * rms / np.sqrt((a ** 2).mean()); a = np.tanh(a / peak) * peak; save(name, a)
def loops():
    a = take("al_cursed_2"); b = np.resize(pitch(take("al_cursed_1"), .75), len(a))
    f = np.hanning(len(a)) ** .5; n = lambda x: x / np.sqrt((x ** 2).mean()); loop('altar_cursed_loop_2', n(a) + .5 * n(np.roll(a, len(a) // 2)) + .55 * n(b) * f, .042)
    a, b = take('al_freed_2'), take('al_freed_1'); b = band(b, 200, 4000)[: len(a)]; a = a[: len(b)]; f = np.hanning(len(a)) ** .5; loop('altar_freed_loop_2', n(a) + .30 * n(b) * f + .5 * n(np.roll(a, len(a) // 2)), .026)
def freeing():
    m = Mix(11.); BU = 3.28; TS = [.55 + .36 * k for k in range(6)]
    m.put(take('al_charge_1'), BU - .12, .55, .92, peak=True, fi=.6, fo=.1); m.put(take('al_charge_2'), BU - .10, .50, .85, peak=True, fi=.6, fo=.1)
    for i, t in enumerate(TS): m.put(take(f'al_beam_{1 + i % 2}'), t + .14, .46 + .05 * i, .84 + .055 * i, peak=True); m.put(take('al_pillar_1'), t + .13, .16 + .02 * i, 1.3, peak=True, hi=900)
    m.put(take('al_burst_1'), BU + .03, 1., peak=True); m.put(take('al_burst_2'), BU, .7, .8, peak=True, fo=2.); m.put(take('al_strike_1'), BU, .42, 1.1, peak=True, lo=250, dur=2.2, fo=1.4)
    m.put(take('al_heart_1'), BU + .15, .26, .75, fo=2.5, fi=.05); m.put(take('al_heart_2'), BU + .22, .12, 1.0, fo=2.5, fi=.1); m.put(take('al_roll_1'), BU + .1, .30, .7, fi=.2, fo=1.); m.put(take('al_roll_2'), BU + .5, .30, .8, fi=.3, fo=1.)
    m.put(take('al_freed_2'), BU + .9, .26, fi=2.4, fo=2.4, dur=6.6); return m.out('altar_freeing_3', .28, .88, 1.8)
def bits():
    for i in (1, 2): m = Mix(2.); m.put(take(f'al_arc_{i}'), .0, .8, .55, fi=.05, fo=.5, hi=3600); m.put(take(f'al_arc_{3 - i}'), .05, .35, .8, fi=.05, fo=.4, hi=5000); m.put(take('al_ring_1'), 0, .25, 1.4, fi=.2, fo=.6, hi=700); m.out(f'altar_arc_{i}', .30, .42, .5, 1.)
    m = Mix(3.6); m.put(take('al_roll_1'), .1, .45, .75, fi=.5, fo=1.2, hi=3800); m.put(take('al_roll_2'), 0, .8, .8, fi=.5, fo=1.2); m.put(take('al_freed_2'), .3, .22, 1.5, fi=1., fo=1.4, dur=3.); m.out('altar_roll_1', .35, .22, 1.2, 1.)
def doom():        # the Doomcaller's two sword moves (tools/doomgrasp.py)
    global OUT; keep, OUT = OUT, ROOT / 'assets/sound/v2/28_Dec22'
    m = Mix(1.7); m.put(take('dm_burst0'), .05, .9, .82, peak=True, fo=.4); m.put(take('dm_burst1'), .09, .45, .62, peak=True, fo=.5, hi=2400); m.out('gr_burst', .16, .84, .5)
    m = Mix(2.0); m.put(take('dm_clench0'), .04, .9, .86, peak=True, fo=.5); m.put(take('dm_clench1'), .07, .5, .66, peak=True, fo=.6, hi=2600); m.put(take('dm_burst1'), .05, .3, .5, peak=True, hi=500); m.out('gr_clench', .18, .84, .6)
    m = Mix(1.9); m.put(take('dm_crumble0'), 0, .8, .85, fi=.03, fo=.7); m.put(take('dm_crumble1'), .06, .5, .65, fi=.05, fo=.7, hi=2800); m.out('gr_crumble', .20, .50, .8)
    m = Mix(2.6); m.put(take('dm_wave0'), 0, .8, .92, fi=.06, fo=.9); m.put(take('dm_wave1'), .04, .55, .68, fi=.06, fo=.9, hi=2200); m.out('td_wave', .16, .74, 1.)
    m = Mix(2.0); m.put(take('dm_slam0'), .03, .9, .88, peak=True, fo=.5); m.put(take('dm_slam1'), .05, .55, .6, peak=True, fo=.7, hi=1500); m.out('td_slam', .18, .86, .7); OUT = keep
def quick():       # (Noah, Dec 24, 01:05: the cursed idle "is way to slow and it doesnt match the rest of the animations") its bolts snap, and every few seconds a surge runs round the ring into the heart
    for i in (1, 2): m = Mix(1.1); m.put(take(f'al_arc_{i}'), .02, .8, 1.05, peak=True, fo=.3, dur=.7); m.put(take('al_strike_2'), .02, .30, 1.5 + .1 * i, peak=True, dur=.6, fo=.4, lo=400); m.out(f'altar_arc_{i + 2}', .24, .50, .4)
    m = Mix(3.0)
    for k in range(6): m.put(take(f'al_arc_{1 + k % 2}'), .05 + .10 * k, .40 + .05 * k, .85 + .07 * k, peak=True, dur=.5, fo=.3); m.put(take('al_strike_2'), .05 + .10 * k, .14 + .02 * k, 1.3 + .05 * k, peak=True, dur=.5, fo=.3, lo=500)
    m.put(take('al_charge_2'), .68, .30, 1.4, peak=True, fi=.3, fo=.05); m.put(take('al_strike_1'), .70, .60, 1.1, peak=True, dur=1.2, fo=.7); m.put(take('al_burst_2'), .72, .50, 1.05, peak=True, dur=1.8, fo=1.2); m.put(take('al_roll_1'), .72, .40, .95, fi=.1, fo=1.); m.out('altar_surge_1', .26, .72, 1.)
def crush():
    C_ = 1.95; m = Mix(5.4); hum = take('al_freed_2')
    m.put(hum, .1, .10, .75, fi=.5, fo=.12, dur=C_ - .12); m.put(take('pk_rune_1'), .15, .30, .6, fi=.3, fo=.3, hi=6500); m.put(take('al_charge_2'), C_ - .06, .26, 1.6, peak=True, fi=.4, fo=.05)
    m.put(take('pk_crush_2'), C_ - .30, .30, 1.1, peak=True); m.put(take('pk_crush_1'), C_, .95, peak=True); m.put(take('al_burst_2'), C_ + .01, .55, 1.35, peak=True, dur=1.6, fo=1.); m.put(take('al_beam_2'), C_ + .03, .35, .8, peak=True)
    m.put(take('pk_absorb_1'), C_ + .72, .55, 1.0, peak=True, fi=.25, fo=.8); m.put(take('pk_absorb_2'), C_ + 1.45, .50, .9, peak=True, fi=.4, fo=.8); m.put(take('al_roll_1'), C_ + .3, .16, .8, fi=.3, fo=1.)
    m.put(take('al_burst_1'), C_ + 2.25, .38, 1.2, peak=True, fi=.1, fo=1.); m.put(take('al_heart_1'), C_ + 2.25, .12, .75, fi=.02, fo=1.2, dur=2.); return m.out('perk_crush_1', .14, .82, .7)


if __name__ == '__main__': discovery(); loops(); freeing(); bits(); quick(); crush()
