"""The effect library (Noah, Dec 15, his pick "Library + real spells"): every weapon's look made of real Skyrim particle systems laid
into the weapon's own model, so the game itself runs them off the blade - and every co-op player sees them (the runtime cards of
src/WeaponFx.cpp never drew in game).

One kit per kind of particle, each taken from one of Skyrim's own effect files (proven in the game: its shader, its texture, its
modifiers), retuned to each weapon's numbers. The numbers are the ones the board's previews were approved with: src/WeaponFx.cpp kSpecs
(kind, tier, idle and fight births, edge share, life, size, speed up, lift, alpha, brightness, colour at birth and at the end).

Each Style becomes up to two systems in the model:
  PSYS_t<tier>_i_<name>   the calm births (always on from that tier)
  PSYS_t<tier>_f_<name>   the rest of the fight's births (shown only in a fight) - src/WeaponFx.cpp TierLook hides them

    python3 tools/fxlib.py [model substring ...]     (default: every weapon in kSpecs)

The donors are read from Skyrim's own archives on his PC (never committed): COA_VFX (default /tmp/claude-0/vfx) holds them extracted
by D:\\un_tmp\\vfxtool\\bsaget.py. Each weapon's model before any system is kept in build/fxlib/src (so a rerun starts clean)."""
import os, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VFX = os.environ.get('COA_VFX', '/tmp/claude-0/vfx') + '/meshes/'
TOOL = os.environ.get('PSYSGRAFT', '/home/claude/tools/psysgraft')
MESHES = os.path.join(ROOT, 'assets/fx/Meshes')
KEEP = os.path.join(ROOT, 'build/fxlib/src')

# kind -> (donor file, its particle system's index, colour by our numbers?)
KIT = {
    0: ('dlc02/effects/dlc2castlekarstaagtorch.nif', 2, True),        # spark / ember / mote: Skyrim's glow spot
    1: ('effects/bfxfirevol01.nif', 1, False),                         # flame: Skyrim's fire flipbook (its own colours)
    2: ('dlc02/effects/dlc2ashspawnparticleattach.nif', 2, True),      # smoke: Skyrim's soft smoke
    3: ('dlc01/magic/dlc1vamplordfloatfx.nif', 1, True),               # mist: the Vampire Lord's necro smoke (its light added)
    4: ('dlc01/effects/dlc1charusfrozeawakeexplosion.nif', 0, False),  # shard: Skyrim's ice shards
    5: ('dlc02/effects/dlc2castlekarstaagtorch.nif', 2, True),         # glint
}
NAMES = {0: 'spark', 1: 'flame', 2: 'smoke', 3: 'mist', 4: 'shard', 5: 'glint'}


def read_specs():
    src = open(os.path.join(ROOT, 'src/WeaponFx.cpp')).read()
    body = src[src.index('constexpr Spec kSpecs[] = {'):]
    body = body[:body.index('\n\t\t};')]
    out = []
    heads = list(re.finditer(r'\{ "(curseofalduin[^"]+)", (\d+), \{', body))
    for k, h in enumerate(heads):
        seg = body[h.end():heads[k + 1].start() if k + 1 < len(heads) else len(body)]
        model, styles = h.group(1).replace('\\\\', '/'), []
        for s in re.finditer(r'\{ (\d+), (\d+), ([^{]*?)\{ ([^}]*)\}, \{ ([^}]*)\} \}', seg):
            nums = [float(x.strip().rstrip('f')) for x in s.group(3).split(',') if x.strip()]
            c0 = [float(x.strip().rstrip('f')) for x in s.group(4).split(',')]
            c1 = [float(x.strip().rstrip('f')) for x in s.group(5).split(',')]
            keys = ['idle', 'fight', 'edge', 'life0', 'life1', 'size0', 'size1', 'up0', 'up1', 'side', 'lift', 'drag', 'wander', 'alpha', 'bright']
            styles.append(dict(zip(keys, nums), kind=int(s.group(1)), tier=int(s.group(2)), c0=c0, c1=c1))
        out.append((model, styles[:int(h.group(2))]))
    return out


def has_points(nif, prefix):
    r = subprocess.run([os.path.join(os.path.dirname(TOOL), 'probe'), nif], capture_output=True, text=True).stdout
    return f"'{prefix}" in r


def sys_lines(name, st, rate, nif):
    donor, idx, tint = KIT[st['kind']]
    edge, hot = has_points(nif, 'EME_'), has_points(nif, 'EMC_')
    mode = 'all' if edge and hot and 0.1 < st['edge'] < 0.9 else ('edge' if (edge and (st['edge'] >= 0.5 or not hot)) else 'hot')
    life = (st['life0'] + st['life1']) / 2
    up = (st['up0'] + st['up1']) / 2
    L = [f"sys {name} {VFX}{donor} {idx} {mode}",
         f"set rate {rate:.2f}",
         f"set life {life:.3f} {abs(st['life1'] - st['life0']) / 2:.3f}",
         f"set size {st['size0'] * 0.5:.3f} {st['size0'] * 0.15:.3f}",
         f"set speed {max(up, st['side']):.1f} {abs(st['up1'] - st['up0']) / 2 + st['side'] * 0.5:.1f}",
         f"set grav {st['lift']:.1f}",
         f"set scale 1.0 {st['size1']:.3f}"]
    if tint:
        a, b = st['c0'], st['c1']
        br = min(st['bright'], 1.6)
        L += [f"set c1 {a[0]:.3f} {a[1]:.3f} {a[2]:.3f} 0",
              f"set c2 {min(1, a[0] * br):.3f} {min(1, a[1] * br):.3f} {min(1, a[2] * br):.3f} {st['alpha']:.3f}",
              f"set c3 {b[0]:.3f} {b[1]:.3f} {b[2]:.3f} 0",
              "set fade 0.12 0.55"]
    return L


def build(model, styles):
    nif = os.path.join(MESHES, model.replace('curseofalduin/', 'CurseOfAlduin/'))
    if not os.path.exists(nif):
        # (the folders' own capitals on disk)
        for dp, _, fs in os.walk(MESHES):
            for f in fs:
                if os.path.join(dp, f).lower().endswith(model.lower().replace('curseofalduin/', 'curseofalduin/')): nif = os.path.join(dp, f)
    if not os.path.exists(nif):
        print('missing', model); return
    keep = os.path.join(KEEP, model)
    os.makedirs(os.path.dirname(keep), exist_ok=True)
    if not os.path.exists(keep): shutil.copy(nif, keep)
    lines = []
    for i, st in enumerate(styles):
        base = f"t{st['tier']}_%s_{NAMES[st['kind']]}{i}"
        lines += sys_lines(base % 'i', st, st['idle'], keep)
        extra = st['fight'] - st['idle']
        if extra > 0.5: lines += sys_lines(base % 'f', st, extra, keep)
    spec = keep + '.psys.txt'
    open(spec, 'w').write('\n'.join(lines) + '\n')
    r = subprocess.run([TOOL, keep, nif, spec], capture_output=True, text=True)
    print(model, '->', r.stdout.strip().splitlines()[-1] if r.returncode == 0 else 'FAILED ' + r.stderr.strip())


if __name__ == '__main__':
    want = sys.argv[1:]
    for model, styles in read_specs():
        if want and not any(w in model for w in want): continue
        build(model, styles)
