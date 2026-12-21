"""(Dec 21, his pick "Match my previews") calibration copies of our particle effects: each spec's sizes, brightness and counts scaled,
written to Meshes/CurseOfAlduin/fx/_cal/<name>_<level>.nif for filming side by side in the game against the approved previews.
    python3 tools/fxcal.py <spec.txt> ... """
import os, re, subprocess, sys, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / 'build/fxcal/Meshes/CurseOfAlduin/fx/_cal'
TOOL = '/home/claude/tools/psysgraft'
LEVELS = {'a': (2.0, 2.0, 2.0), 'b': (3.0, 3.0, 3.0), 'c': (5.0, 4.0, 4.0)}   # size, brightness, count


def scaled(lines, s, b, r):
    out, seen_bright = [], False
    def close():
        if out and not seen_bright and any(l.startswith('sys ') for l in out): out.append(f'set bright {b}')
    for l in lines:
        t = l.split()
        if t and t[0] == 'sys':
            close(); seen_bright = False
        if t[:2] == ['set', 'size']: l = f'set size {float(t[2]) * s:.3f} {float(t[3]) * s:.3f}'
        elif t[:2] == ['set', 'rate']: l = f'set rate {float(t[2]) * r:.2f}'
        elif t[:2] == ['set', 'max']: l = f'set max {min(4000, int(float(t[2]) * r))}'
        elif t[:2] == ['set', 'bright']: l = f'set bright {float(t[2]) * b:.2f}'; seen_bright = True
        out.append(l)
    close()
    return out


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    for spec in sys.argv[1:]:
        name = pathlib.Path(spec).stem
        lines = open(spec).read().splitlines()
        for k, (s, b, r) in LEVELS.items():
            sp = ROOT / 'build/fxcal' / f'{name}_{k}.txt'
            sp.write_text('\n'.join(scaled(lines, s, b, r)) + '\n')
            o = OUT / f'{name}_{k}.nif'
            p = subprocess.run([TOOL, 'NEW', str(o), str(sp)], capture_output=True, text=True)
            print(o.name, 'ok' if p.returncode == 0 else p.stderr.strip())
