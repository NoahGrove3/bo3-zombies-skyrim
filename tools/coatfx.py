"""(Noah, Dec 18, ~18:50: the Alchemist's six blade poisons - his pick "my suggested set" for their looks: Bleed deep red drips, Weakness
sickly yellow haze, Fire Oil orange flame along the edge, Drain crimson-violet wisps drawn back to you, Paralysis pale cyan sparks, Frenzy
hot magenta smoke; and on a struck one "Matching fine particles")
Each coat: real Skyrim particle systems born on the sickle's own edge and crack points (its EME_ / EMC_ nodes), made as a model of its own
(fx/coat_<poison>.nif) that src/AlchSpells.inl TickCoatLook hangs on the sickle's hand node while the coat lasts - the sickle's acid looks put
out meanwhile (src/WeaponFx.cpp). Each poison's strike: fx/poison_<poison>_hit.nif (and _coat at the hand as it is cast, Bleed's _spray and
Frenzy's _burst at Legendary).

    python3 tools/coatfx.py build      the game's models
    python3 tools/coatfx.py preview    the reel: the sickle turning with each coat (build/coatfx/reel.mp4)"""
import os, pathlib, subprocess, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import weaponvfx as W

ROOT = W.ROOT
OUT = ROOT / 'assets/fx/Meshes/CurseOfAlduin/fx'
WORK = ROOT / 'build' / 'coatfx'; WORK.mkdir(parents=True, exist_ok=True)
W.BLSHEET = {}   # (the donors' own Skyrim textures - his simulated sheets were turned down)
S = W.S
RED, YEL, ORG, CRIM, CYAN, MAG = (0.62, 0.03, 0.04), (0.86, 0.80, 0.26), (1.0, 0.5, 0.14), (0.72, 0.1, 0.4), (0.55, 0.95, 1.0), (0.95, 0.16, 0.62)
HILT = (0, -1, 0)
COATS = {
    'bleed': [S('mote', 'edge', 14, 14, (0.9, 0.3), (0.2, 0.06), (1, 1), -40, RED, 1.0, hot=1.0, world=True, name='drips'),
              S('mote', 'crack', 10, 10, (0.6, 0.2), (0.14, 0.04), (2, 1), -10, (0.8, 0.08, 0.06), 0.9, hot=1.2, name='beads')],
    'weakness': [S('mist', 'edge', 6, 6, (1.4, 0.4), (1.0, 0.3), (2, 1), 3, YEL, 0.22, world=True, name='haze'),
                 S('mote', 'edge', 12, 12, (1.2, 0.3), (0.16, 0.05), (2, 1), 3, YEL, 0.85, hot=1.3, world=True, name='motes')],
    'fireoil': [S('flame', 'edge', 24, 24, (0.4, 0.1), (0.55, 0.15), (4, 2), 5, ORG, 0.8, axis=(0, 1, 0), decl=(0.25, 0.2), name='flame'),
                S('mote', 'edge', 14, 14, (0.8, 0.3), (0.16, 0.05), (5, 3), 9, ORG, 1.0, hot=1.6, world=True, name='embers')],
    'drain': [S('mist', 'edge', 6, 6, (1.2, 0.3), (0.8, 0.2), (8, 3), 0, CRIM, 0.24, axis=HILT, decl=(0.15, 0.1), name='wisps'),
              S('streak', 'edge', 8, 8, (0.5, 0.15), (0.1, 0.03), (12, 4), 0, CRIM, 1.0, axis=HILT, decl=(0.1, 0.1), hot=1.5, world=True, name='drawn')],
    'paralysis': [S('mote', 'edge', 26, 26, (0.18, 0.06), (0.14, 0.04), (16, 8), 0, CYAN, 1.0, hot=2.0, name='sparks'),
                  S('streak', 'crack', 8, 8, (0.25, 0.08), (0.1, 0.03), (18, 6), 0, CYAN, 1.0, hot=2.0, name='arcs')],
    'frenzy': [S('smoke', 'edge', 6, 6, (1.4, 0.4), (0.9, 0.3), (3, 2), 5, MAG, 0.3, world=True, name='smoke'),
               S('mote', 'crack', 12, 12, (1.0, 0.3), (0.18, 0.05), (3, 2), 6, MAG, 0.95, hot=1.5, world=True, name='motes')],
}
COL = {'bleed': RED, 'weakness': YEL, 'fireoil': ORG, 'drain': CRIM, 'paralysis': CYAN, 'frenzy': MAG}


def coat_systems(key, pts):
    out = []
    for s in COATS[key]:
        # (from my own look at the first reel: too faint to read against the blade - denser and a little larger)
        rate = s['idle'] * (25.0 if s['kit'] == 'mote' else 5.0 if s['kit'] in ('mist', 'smoke') else 4.0)
        sz = (s['size'][0] * 1.6, s['size'][1] * 1.6)
        out.append(dict(s, name='PSYS_' + s['name'], rate=rate, size=sz, alpha=min(1.0, s['alpha'] * 1.6), P=pts[s['pts']]))
    return out


def sickle_points():
    V, nodes = W.obj_of(W.MESH / 'classweap/sickle.nif', WORK / 'sickle.obj')
    return W.points('sickle', V, nodes)


def burst(key, part, n, life, size, speed, grav, kit='mote', r=22.0, once=0.25):
    """a one-shot burst round a point (a struck one's middle): fine particles of the poison's colour"""
    rng = np.random.default_rng(len(key) * 7 + len(part))
    P = rng.normal(size=(120, 3)); P /= np.linalg.norm(P, axis=1, keepdims=True); P *= r * rng.uniform(0.3, 1.0, (120, 1))
    s = S(kit, 'x', n, n, life, size, speed, grav, COL[key], 0.95, hot=1.5, world=True, name=f'{part}')
    sy = [dict(s, name='PSYS_' + part, rate=n, P=P)]
    L = W.spec_lines(sy) + [f'set once {once}']
    spec = WORK / f'{key}_{part}.txt'; spec.write_text('\n'.join(L) + '\n')
    out = OUT / f'poison_{key}_{part}.nif'
    r_ = subprocess.run([str(W.TOOLS / 'psysgraft'), 'NEW', str(out), str(spec)], capture_output=True, text=True)
    if r_.returncode: raise SystemExit(f'psysgraft {key} {part}: ' + r_.stderr[-300:])


def build():
    pts = sickle_points()
    for key in COATS:
        spec = WORK / f'coat_{key}.txt'; spec.write_text('\n'.join(W.spec_lines(coat_systems(key, pts))) + '\n')
        out = OUT / f'coat_{key}.nif'
        r = subprocess.run([str(W.TOOLS / 'psysgraft'), 'NEW', str(out), str(spec)], capture_output=True, text=True)
        if r.returncode: raise SystemExit(f'psysgraft coat {key}: ' + r.stderr[-300:])
        burst(key, 'hit', 260, (0.7, 0.2), (0.18, 0.05), (6, 3), -6 if key == 'bleed' else 4)
        burst(key, 'coat', 160, (0.6, 0.2), (0.14, 0.04), (5, 2), 3, r=8.0)
        print(key, 'built')
    burst('bleed', 'spray', 500, (0.9, 0.3), (0.2, 0.06), (14, 5), -30, r=30.0)
    burst('frenzy', 'burst', 600, (0.8, 0.2), (0.2, 0.06), (22, 6), 2, r=40.0)


def preview():
    for key in COATS:
        W.WEAP['coat_' + key] = ('classweap/sickle.nif', 'references/sickle_eleven.png', f"Herbalist's Sickle - {key.title()} coat")
        W.LOOK['coat_' + key] = COATS[key]
    real = W.systems
    real_png = W.dds_png   # (a coated sickle in game has its acid glow put out - src/WeaponFx.cpp - so the preview's is dark too)
    W.dds_png = lambda rel, name, kind: real_png(rel, name, kind) if kind != 'g' else __import__('PIL.Image', fromlist=['Image']).new('RGB', (4, 4)).save(__import__('eggpieces').OUT / f'{name}_g.png')
    W.systems = lambda key, pts: coat_systems(key[5:], pts) if key.startswith('coat_') else real(key, pts)
    W.WORK = WORK
    clips = W.preview(['coat_' + k for k in COATS])
    lst = WORK / 'list.txt'; lst.write_text(''.join(f"file '{c}'\n" for c in clips))
    out = WORK / 'reel.mp4'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', str(lst), '-c', 'copy', str(out)], check=True)
    print('reel', out)


if __name__ == '__main__':
    {'build': build, 'preview': preview}[sys.argv[1]]()
