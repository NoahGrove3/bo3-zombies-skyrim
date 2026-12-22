"""(Noah, Dec 21, 22:51: the Battle-mage's last three "also need sound effects") the raw ElevenLabs takes (build/voidsfx, flow "eGoPOaPM5E0OJ9oVLBkP") layered and
finished into assets/sound/v2/27_Dec21: a deep hit under a sharp crack on each, gently driven so the weight is heard on small speakers too, one loudness,
eased in and out (tools/sfxfades.py's own fades run after). Mono, 44.1 kHz - Skyrim places them in the world.

    python3 tools/voidsounds.py
"""
import pathlib, subprocess, wave
import numpy as np
from scipy.signal import butter, sosfilt
ROOT = pathlib.Path(__file__).resolve().parent.parent; RAW, OUT = ROOT / 'build/voidsfx', ROOT / 'assets/sound/v2/27_Dec21'; OUT.mkdir(parents=True, exist_ok=True); SR = 44100
def raw(n): a = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', RAW / f'{n}.mp3', '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True).stdout, 'f4').astype(float); return a / np.abs(a).max()
def trim(a, th=.02): i = np.argmax(np.abs(a) > th); return a[max(0, i - 60):]
def hp(a, f): return sosfilt(butter(2, f, 'high', fs=SR, output='sos'), a)
def lay(*p):   # (sound, gain, delay s)
    n = max(len(a) + int(d * SR) for a, g, d in p); o = np.zeros(n)
    for a, g, d in p: i = int(d * SR); o[i:i + len(a)] += a * g
    return o
def slow(a, k): return np.interp(np.arange(0, len(a) - 1, k), np.arange(len(a)), a)   # (deeper and longer)
def done(name, a, drive=2.2, rms=-15, loop=False):
    drive = 1 + (drive - 1) * .35; rms += 6
    a = hp(a, 32); a = a / np.abs(a).max(); a = np.tanh(a * drive) / np.tanh(drive); e = np.sqrt(np.convolve(a ** 2, np.ones(4410) / 4410, 'same')).max(); a = np.tanh(a * 10 ** (rms / 20) / e / .92) * .92 if not loop else a * 10 ** (-20 / 20) / np.sqrt((a ** 2).mean())
    if not loop:
        q = np.abs(a) > .004; a = a[:len(a) - np.argmax(q[::-1]) + 400]; f = min(len(a) // 3, 9000); a[-f:] *= np.cos(np.linspace(0, np.pi / 2, f))
    with wave.open(str(OUT / f'{name}.wav'), 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(a, -1, 1) * 32767).astype('<i2').tobytes())
    h = 441; v = np.array([np.abs(a[i:i + h]).max() for i in range(0, len(a) - h, h)]); print(f'{name:18s} {len(a) / SR:.2f}s  peak {np.abs(a).max():.2f}  loudest at {v.argmax() * .01:.2f}s')
if __name__ == '__main__':
    A, B = trim(raw('crack_a')), trim(raw('crack_b')); wa, wb = trim(raw('wail_a')), trim(raw('wail_b'))
    done('serpent_cast_1', lay((trim(raw('serpent_cast_a')), 1, 0), (hp(A, 900)[:16000], .22, 0))); done('serpent_cast_2', lay((trim(raw('serpent_cast_b')), 1, 0), (hp(B, 900)[:16000], .22, .01)))
    done('serpent_fly', trim(raw('serpent_fly_b')), 1.6, -22)
    done('serpent_bite_1', lay((trim(raw('serpent_bite_a')), 1, 0), (A, .34, .0))); done('serpent_bite_2', lay((trim(raw('serpent_bite_b')), 1, 0), (B, .34, .0)))
    done('rift_cast', lay((trim(raw('rift_cast_a')), 1, 0), (hp(B, 700), .30, .02), (trim(raw('serpent_fly_a')), .30, .05)), 2.6, -17)
    done('rift_open', lay((trim(raw('rift_open_a')), 1, 0), (A, .55, 0), (B, .35, .16)), 2.6)
    done('rift_loop', raw('rift_loop_a'), 1.4, loop=True)
    u = raw('rift_snap_b'); u = u[int(.45 * SR):int(1.42 * SR)] * np.linspace(.25, 1, int(1.42 * SR) - int(.45 * SR)) ** 1.6; u[-900:] *= np.linspace(1, 0, 900); H = len(u) / SR + .03   # (the breath drawn in, a beat of nothing, then the slam)
    done('rift_snap', lay((u, .5, 0), (slow(trim(raw('jav_ghost_a')), .72), 1, H), (slow(trim(raw('serpent_bite_a')), .8), .8, H), (A, .5, H), (slow(B, .7), .3, H + .05), (hp(slow(raw('rift_snap_b')[int(1.4 * SR):], .8), 300), .35, H + .03)), 2.4, -13); print('rift_snap slam at %.2f' % H)
    done('jav_ghost_1', lay((trim(raw('jav_ghost_a')), 1, 0), (hp(A, 1200), .20, 0), (wa, .30, .10)), 2.4, -14); done('jav_ghost_2', lay((trim(raw('jav_ghost_b')), 1, 0), (hp(B, 1200), .20, 0), (wb, .30, .02)), 2.4, -14)
