"""Our own class weapons, built from Skyrim's own weapons (Noah, Nov 28: "I also want all the models for our weapons to be made
from us so we can drop those mods") - his picks in the workshop's Weapons > Classes tab, until now Animated Armoury's and
Fulcimentum's models:

  rapier  the Spellsword's Daedric rapier   Skyrim's Daedric Greatsword: its grip shortened to one hand, its guard drawn in,
                                            its blade narrowed to a rapier's and drawn out to a rapier's length
  wand    the Battle-mage's Daedric wand    the same greatsword's grip (shorter still), its guard made the wand's crown and
                                            the last stretch of its blade the wand's point
  staff   the Summoner's Ebony quarterstaff Skyrim's Ebony Battleaxe: its haft (the head taken off) drawn out to a
                                            quarterstaff's length, the axe's own pommel capping both ends - the two heads

Each in the frame of the model it replaces (+Y along it, the grip at the origin), its steel named for the looks (tools/
weaponfx.py fits them to it): the rapier's Blade, the wand's Wand, the staff's two Heads. Skyrim's own meshes and textures,
read from Noah's game (staged to /mnt/user-data/uploads/un_tmp - never committed as they are); the textures by their paths.

    python3 tools/classweapons.py preview  -> build/preview/live/cw_<name>.json (the workshop's turnable preview)
    python3 tools/classweapons.py game     -> assets/fx/Meshes/CurseOfAlduin/classweap/<name>.nif
"""
import json, pathlib, sys
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools' / 'preview'))
sys.path.insert(0, str(ROOT / 'tools'))
import scythes as SC   # (its mesh helpers: subdivide, keep, on_pole, normals)

SRC = [pathlib.Path('/mnt/user-data/uploads/un_tmp/scy/meshes'), ROOT / 'build' / 'van27' / 'meshes']
OUT = ROOT / 'build' / 'classweap'
MESHDIR = ROOT / 'assets' / 'fx' / 'Meshes' / 'CurseOfAlduin' / 'classweap'
GS = 'weapons/daedric/daedricgreatsword.nif'
AXE = 'weapons/ebony/ebonybattleaxe.nif'

TITLES = {'rapier': ("The Spellsword's Daedric Rapier", 'WeaponSword', "Built from Skyrim's Daedric Greatsword: a one-hand grip, its guard drawn in, the blade narrowed and drawn out (ours)"),
          'wand': ("The Battle-mage's Daedric Wand", 'WeaponStaff', "Built from Skyrim's Daedric Greatsword: its grip, its guard as the crown, the blade's point (ours)"),
          'staff': ("The Summoner's Ebony Quarterstaff", 'WeaponBack', "Built from Skyrim's Ebony Battleaxe: its haft drawn out, its pommel capping both ends (ours)")}


def load(rel):
    import export_live as E
    for base in SRC:
        if (base / rel).exists():
            out = []
            for s in E.read_model(base / rel):
                t = s['tex'].lower()
                if s['kind'] != 'lit' or 'blood' in t or 'scabbard' in t or not s['t']: continue
                out.append(dict(name=s['name'], tex=s['tex'], V=np.array(s['v'], float), UV=np.array(s['uv'], float), T=np.array(s['t'], int)))
            return out
    raise SystemExit(f'{rel}: not staged (stage it from Noah\'s Skyrim - Meshes0.bsa)')


def ramp(y, a, b):
    """0 below a, 1 above b, smooth between"""
    x = np.clip((y - a) / max(1e-6, b - a), 0, 1)
    return x * x * (3 - 2 * x)


def rapier():
    sh = SC.subdivide(load(GS)[0], 3.0)
    V = sh['V'].copy(); y = V[:, 1]
    G0, G1 = -8.0, 16.0              # (the greatsword's guard)
    # the grip: one hand's length (the pommel kept), a touch slimmer
    yg = np.where(y < G0, G0 + (y - G0) * 0.72, y)
    # across: the guard drawn in to 75%, the blade to 34% (eased over the ricasso, no step), a little thinner through
    kx = np.where(y < G0, 0.85, 0.75 + (0.34 - 0.75) * ramp(y, G1, G1 + 7))
    kz = np.where(y < G0, 0.9, 0.95 + (0.7 - 0.95) * ramp(y, G1, G1 + 7))
    # along: the blade drawn out to a rapier's reach (its point at 99, as the one it replaces)
    top = y.max()
    yb = np.where(y > G1, G1 + (y - G1) * (99.0 - G1) / (top - G1), yg)
    V = np.stack([V[:, 0] * kx, yb, V[:, 2] * kz], 1)
    blade = SC.keep(dict(sh, V=V), y > G1 - 0.5)
    hilt = SC.keep(dict(sh, V=V), y <= G1 + 0.5)
    return [dict(blade, role='Blade'), dict(hilt, role='Hilt')]


def wand():
    sh = SC.subdivide(load(GS)[0], 3.0)
    V = sh['V']; y = V[:, 1]
    G0, G1 = -8.0, 16.0
    parts = []
    # the grip and pommel: from -26 up to the crown
    g = SC.keep(sh, y < G0 + 0.5)
    P = g['V'].copy(); P[:, 1] = G0 * 0.55 + (P[:, 1] - G0) * 0.78; P[:, 0] *= 0.82; P[:, 2] *= 0.82
    parts.append(dict(g, V=P, role='Wand'))
    # the crown: the guard, 55% across, set on the grip
    c = SC.keep(sh, (y >= G0 - 0.5) & (y <= G1 + 0.5))
    P = c['V'].copy(); y0 = G0 * 0.55; P[:, 1] = y0 + (P[:, 1] - G0) * 0.62; P[:, 0] *= 0.55; P[:, 2] *= 0.8
    parts.append(dict(c, V=P, role='Wand'))
    crown_top = y0 + (G1 - G0) * 0.62
    # the point: the blade's last 30 units, narrowed, rising out of the crown
    top = y.max()
    b = SC.keep(sh, y > top - 30.0)
    P = b['V'].copy(); P[:, 1] = crown_top - 1.0 + (P[:, 1] - (top - 30.0)) * 0.95; P[:, 0] *= 0.6; P[:, 2] *= 0.85
    parts.append(dict(b, V=P, role='Wand'))
    return parts


def staff():
    """the axe's haft as it stands (its head taken off): a pommel spike, a plain shaft, bound rings, an ornate collar and a
    spike at the top. The collar and its spike are each end's head (the top one as it is, the foot's turned end over end),
    the rings bind the shaft just inside each head, the plain shaft drawn out between"""
    out = []
    FOOT, TOP, HK, WK = -51.0, 88.0, 0.9, 1.5          # (its ends, the heads' length and width against the axe's)
    H0, H1, R0, R1, S0, S1 = 38.0, 75.5, 10.5, 22.5, -30.0, 10.5   # (the axe's: collar+spike, rings, plain shaft)
    for sh in load(AXE):
        V = sh['V']
        r0 = np.percentile(np.abs(V[V[:, 1] < 0][:, 0]), 96)
        k = SC.keep(sh, np.abs(V[:, 0]) <= r0 * 1.35 + 0.4)
        k = SC.on_pole(k, r0) if k is not None else None
        if k is None: continue
        k = SC.subdivide(k, 6.0)
        y = k['V'][:, 1]
        head, rings, shaft = SC.keep(k, (y >= H0 - 0.5)), SC.keep(k, (y >= R0 - 0.5) & (y <= R1 + 0.5)), SC.keep(k, (y >= S0 - 0.5) & (y <= S1 + 0.5))
        def place(part, y0, k_, flip, role, wk):
            P = part['V'].copy()
            base = part['V'][:, 1].min()
            yy = (P[:, 1] - base) * k_
            P[:, 1] = (y0 + yy) if not flip else (y0 - yy)
            P[:, 0] *= (-wk if flip else wk); P[:, 2] *= wk
            T = np.asarray(part['T'])[:, [0, 2, 1]] if flip else part['T']   # (turned end over end: wound the other way to face out)
            return dict(part, V=P, T=T, role=role)
        ext = lambda part: (part['V'][:, 1].max() - part['V'][:, 1].min())
        hl = ext(head) * HK if head is not None else 0.0
        rl = ext(rings) if rings is not None else 0.0
        if head is not None:
            out.append(place(head, TOP - hl, HK, False, 'Head', WK))
            out.append(place(head, FOOT + hl, HK, True, 'Head', WK))
        if rings is not None:   # (each set tucked a little into its head)
            out.append(place(rings, TOP - hl - rl + 0.8, 1.0, False, 'Pole', 1.12))
            out.append(place(rings, FOOT + hl + rl - 0.8, 1.0, True, 'Pole', 1.12))
        if shaft is not None:
            a, b = FOOT + hl + rl - 1.6, TOP - hl - rl + 1.6
            P = shaft['V'].copy(); s0, s1 = P[:, 1].min(), P[:, 1].max()
            P[:, 1] = a + (P[:, 1] - s0) * (b - a) / max(1e-6, s1 - s0); P[:, [0, 2]] *= 1.05
            out.append(dict(shaft, V=P, role='Pole'))
    return out


BUILD = {'rapier': rapier, 'wand': wand, 'staff': staff}


def preview():
    """the workshop's turnable copy of each (the page's live/ format, as tools/scythes.py)"""
    import base64, gzip, io
    TEX = ROOT / 'build' / 'scythes' / 'tex'
    LIVE = ROOT / 'build' / 'preview' / 'live'; LIVE.mkdir(parents=True, exist_ok=True)
    info = []
    for k, f in BUILD.items():
        parts = f()
        merged = {}
        for p in parts:
            m = merged.get(p['tex'])
            if m is None: merged[p['tex']] = dict(p)
            else: m['T'] = np.concatenate([m['T'], p['T'] + len(m['V'])]); m['V'] = np.concatenate([m['V'], p['V']]); m['UV'] = np.concatenate([m['UV'], p['UV']])
        parts = list(merged.values())
        allp = np.concatenate([p['V'] for p in parts])
        lo, hi = allp.min(0) - 1, allp.max(0) + 1; span = np.maximum(hi - lo, 1e-3)
        buf = io.BytesIO(); head = []
        for p in parts:
            t = p['tex'].lower().replace('textures\\', '', 1).replace('\\', '__').replace(' ', '_')[:-4] + '.jpg'
            fpath = TEX / t
            m = {'k': 'm', 'n': len(p['V']), 'nt': len(p['T']), 'i32': len(p['V']) >= 65536}
            if fpath.exists(): m['map'] = 'data:image/jpeg;base64,' + base64.b64encode(fpath.read_bytes()).decode()
            else: m['color'] = '#8a8a8a'
            head.append(m)
            buf.write(np.round((p['V'] - lo) / span * 65535 - 32768).clip(-32768, 32767).astype('<i2').tobytes())
            buf.write(np.round(p['UV'] * 2048).clip(-32768, 32767).astype('<i2').tobytes())
            buf.write(np.asarray(p['T'], dtype='<u2').tobytes())
        rec = {'key': 'cw_' + k, 'c1': 'white', 'scale': 1.0, 'lo': lo.round(4).tolist(), 'span': span.round(4).tolist(), 'shapes': head,
               'looks': {'o1': []}, 'gz': base64.b64encode(gzip.compress(buf.getvalue(), 9)).decode()}
        (LIVE / f'cw_{k}.json').write_text(json.dumps(rec, separators=(',', ':')))
        print(k, (LIVE / f'cw_{k}.json').stat().st_size // 1024, 'KB', 'y', lo[1].round(1), (lo + span)[1].round(1), 'x', lo[0].round(1), (lo + span)[0].round(1))
        info.append(dict(id=k, title=TITLES[k][0], built=TITLES[k][2]))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / 'info.json').write_text(json.dumps(info, indent=1))


def sheet():
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    fig, axs = plt.subplots(1, 6, figsize=(18, 8))
    for i, (k, f) in enumerate(BUILD.items()):
        for p in f():
            axs[2 * i].triplot(p['V'][:, 0], p['V'][:, 1], p['T'], lw=0.15)
            axs[2 * i + 1].triplot(p['V'][:, 2], p['V'][:, 1], p['T'], lw=0.15)
        for a in axs[2 * i:2 * i + 2]: a.set_aspect('equal'); a.axhline(0, c='k', lw=.4); a.set_ylim(-60, 105)
        axs[2 * i].set_title(k)
    OUT.mkdir(parents=True, exist_ok=True); plt.savefig(OUT / 'sheet.png', dpi=60)


def game():
    """each for the game: its steel and the rest their own shapes, Skyrim's textures by their paths (none copied)"""
    import subprocess
    from throwdagger import Mesh, rename_root
    import throwdagger
    TOOLS = pathlib.Path('/home/claude/tools')
    MESHDIR.mkdir(parents=True, exist_ok=True)
    WORK = OUT / 'game'; WORK.mkdir(parents=True, exist_ok=True)
    throwdagger.WORK.mkdir(parents=True, exist_ok=True)
    for k, f in BUILD.items():
        parts = f()
        groups = {}
        mats = {}
        for p in parts:
            t = p['tex'].replace('/', '\\')
            t = t[9:] if t.lower().startswith('textures\\') else t
            m = p['role'].lower() + '_' + pathlib.Path(t).stem.lower().replace(' ', '')
            mats[m] = f'diffuse={t} normal={t[:-4]}_n.dds spec=0.7 gloss=40 alpha=0 doublesided=0'
            e = groups.setdefault((p['role'], m), [[], [], [], [], 0])
            N = SC.normals(p['V'], p['T'])
            e[0].append(p['V']); e[1].append(N); e[2].append(p['UV']); e[3].append(np.asarray(p['T']) + e[4]); e[4] += len(p['V'])
        M = Mesh()
        seen = {}
        for (role, m), e in groups.items():
            n = seen.get(role, 0); seen[role] = n + 1
            M.groups.append((role if n == 0 else f'{role}{n + 1}', m, np.vstack(e[0]), np.vstack(e[1]), np.vstack(e[2]), np.vstack(e[3])))
        obj = WORK / f'{k}.obj'; M.write_obj(obj)
        nif = MESHDIR / f'{k}.nif'
        job = [f'in {obj}', f'out {nif}', 'scale 1', 'ground 0', 'origin 1', 'offset 0 0 0'] + [f'mat {a} {b}' for a, b in mats.items()]
        (WORK / f'{k}.job').write_text('\n'.join(job) + '\n')
        r = subprocess.run([str(TOOLS / 'modelconv'), str(WORK / f'{k}.job')], capture_output=True, text=True)
        if r.returncode: print(r.stdout, r.stderr); raise SystemExit('modelconv failed')
        rename_root(nif, 'CW' + k[0].upper() + k[1:])
        subprocess.run([str(TOOLS / 'addprn'), str(nif), str(nif), TITLES[k][1]], check=True)
        subprocess.run([str(TOOLS / 'orientfix'), str(nif), str(nif)], check=True)
        print(nif.name, nif.stat().st_size // 1024, 'KB', [g[0] for g in M.groups])


if __name__ == '__main__':
    a = sys.argv[1:]
    if a == ['preview']: preview()
    elif a == ['game']: game()
    else: sheet()
