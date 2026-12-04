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
import meshcap   # (Noah, Nov 29: "solid objects not hollow half made designs" - every cut closed)

SRC = [pathlib.Path('/mnt/user-data/uploads/un_tmp/scy/meshes'), ROOT / 'build' / 'van27' / 'meshes', ROOT / 'build' / 'vanilla' / 'meshes']
OUT = ROOT / 'build' / 'classweap'
MESHDIR = ROOT / 'assets' / 'fx' / 'Meshes' / 'CurseOfAlduin' / 'classweap'
GS = 'weapons/daedric/daedricgreatsword.nif'
AXE = 'weapons/ebony/ebonybattleaxe.nif'

TITLES = {'rapier': ("The Spellsword's Daedric Rapier", 'WeaponSword', "Built from Skyrim's Daedric Greatsword: a one-hand grip, its guard drawn in, the blade narrowed and drawn out (ours)"),
          'wand': ("The Battle-mage's Elder Wand", 'WeaponStaff', "Your note (Nov 29): like the Elder Wand - dark knotted wood from Skyrim's Dragon Priest staff, a run of knots up its length, a carved bulb for a pommel, a fine point (ours)"),
          'staff': ("The Summoner's Ebony Quarterstaff", 'WeaponBack', "Built from Skyrim's Ebony Battleaxe: its haft drawn out, its pommel capping both ends (ours)"),
          'frostmourn': ("Frostmourn Rapier", 'WeaponSword', "The Tablet's: built from Skyrim's Silver Greatsword - a one-hand grip, the blade narrowed and drawn out (ours)"),
          'wyrmspine': ("Wyrmspine", 'WeaponBack', "The Tablet's pike: the Dragonbone Battleaxe's haft drawn out, the Dragonbone Greatsword's guard as its collar and its point as the spearhead (ours)"),
          'soulcaller': ("The Soulcaller's Staff", 'WeaponStaff', "The Summoner's wonder: a Dragon Priest's staff with a soul gem held in its claws (ours)"),
          'hip_silver': ("Class sword: Silver", 'WeaponSword', "Skyrim's Silver Greatsword, its blade a little longer, worn at the hip (ours)"),
          'hip_daedric': ("Class sword: Daedric", 'WeaponSword', "Skyrim's Daedric Greatsword, its blade a little longer, worn at the hip (ours)"),
          'hip_nordic': ("Class sword: Ancient Nord", 'WeaponSword', "Skyrim's Ancient Nord Greatsword, its blade a little longer, worn at the hip (ours)"),
          'hip_stahlrim': ("Class sword: Dragonbone", 'WeaponSword', "Skyrim's Dragonbone Greatsword, its blade a little longer, worn at the hip (ours)")}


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


def make_rapier(rel, G0, G1, kb=0.34, top_to=99.0):
    sh = SC.subdivide(load(rel)[0], 3.0)
    V = sh['V'].copy(); y = V[:, 1]
    # the grip: one hand's length (the pommel kept), a touch slimmer
    yg = np.where(y < G0, G0 + (y - G0) * 0.72, y)
    # across: the guard drawn in to 75%, the blade to kb (eased over the ricasso, no step), a little thinner through
    kx = np.where(y < G0, 0.85, 0.75 + (kb - 0.75) * ramp(y, G1, G1 + 7))
    kz = np.where(y < G0, 0.9, 0.95 + (0.7 - 0.95) * ramp(y, G1, G1 + 7))
    # along: the blade drawn out to a rapier's reach (its point where the one it replaces has its own)
    top = y.max()
    yb = np.where(y > G1, G1 + (y - G1) * (top_to - G1) / (top - G1), yg)
    V = np.stack([V[:, 0] * kx, yb, V[:, 2] * kz], 1)
    blade = SC.keep(dict(sh, V=V), y > G1 - 0.5)
    hilt = SC.keep(dict(sh, V=V), y <= G1 + 0.5)
    return [dict(blade, role='Blade'), dict(hilt, role='Hilt')]


def rapier(): return make_rapier(GS, -8.0, 16.0)
def frostmourn(): return make_rapier('weapons/silver/silvergreatsword.nif', 0.0, 12.0, 0.55, 74.0)   # (the Tablet's Frostmourn Rapier, from the Silver Greatsword)


def hipblade(rel, G1, stretch=1.07):
    """(the class swords sheathed at the hip, Light Greatswords' until now - which are Skyrim's greatswords swung in one hand) a
    greatsword as it is, its blade a little longer"""
    out = []
    for sh in load(rel):
        V = sh['V'].copy(); y = V[:, 1]
        V[:, 1] = np.where(y > G1, G1 + (y - G1) * stretch, y)
        out.append(dict(sh, V=V, role='Blade' if True else 'Hilt'))
    sh = SC.subdivide(out[0], 4.0) if len(out) == 1 else out[0]
    y0 = load(rel)[0]['V'][:, 1]
    blade = SC.keep(sh, sh['V'][:, 1] > G1 - 0.5)
    hilt = SC.keep(sh, sh['V'][:, 1] <= G1 + 0.5)
    return [dict(blade, role='Blade'), dict(hilt, role='Hilt')]


def pike():
    """(the Tablet's Wyrmspine) the Dragonbone Battleaxe's haft drawn out to a pike's reach, the Dragonbone Greatsword's guard as
    its collar and the last 40 units of its blade as the spearhead"""
    out = []
    for sh in load('dlc01/weapons/dragonbone/battleaxe.nif'):   # (its haft: what stays within the pole's own width, as the staff's)
        V0 = sh['V']
        if not (V0[:, 1] < 0).any(): continue
        r0 = np.percentile(np.abs(V0[V0[:, 1] < 0][:, 0]), 96)
        k = SC.keep(sh, np.abs(V0[:, 0]) <= r0 * 1.35 + 0.4)
        k = SC.on_pole(k, r0) if k is not None else None
        if k is None: continue
        k = SC.keep(k, k['V'][:, 1] < 1.0)   # (the plain haft below the head: the rest of it is inside the axe's head)
        if k is None: continue
        k = SC.subdivide(k, 6.0)
        V = k['V'].copy(); y = V[:, 1]; y0, y1 = y.min(), y.max()
        # (its foot as it is; the rest drawn out so the top comes to 100)
        V[:, 1] = np.where(y < y0 + 12, -30.0 + (y - y0), -30.0 + 12 + (y - y0 - 12) * (98.0 - (-30.0 + 12)) / (y1 - y0 - 12))
        out.append(dict(k, V=V, role='Pole'))
    gs = SC.subdivide(load('dlc01/weapons/dragonbone/greatsword.nif')[0], 3.0)
    gy = gs['V'][:, 1]
    collar = SC.keep(gs, (gy > 3.0) & (gy < 14.0))
    C = collar['V'].copy(); C[:, 1] = 96.0 + (C[:, 1] - 3.0) * 0.8; C[:, 0] *= 0.42; C[:, 2] *= 1.1
    out.append(dict(collar, V=C, role='Pole'))
    top = gy.max()
    head = SC.keep(gs, gy > top - 42.0)
    Hd = head['V'].copy(); Hd[:, 1] = 103.0 + (Hd[:, 1] - (top - 42.0)) * 0.95; Hd[:, 0] *= 0.62
    out.append(dict(head, V=Hd, role='Blade'))
    return out


def soulcaller():
    """(the Summoner's wonder, Fulcimentum's Glass Staff until now) a Dragon Priest's staff with a soul gem held in its claws"""
    out = []
    st = load('weapons/dragonpriest/dragonprieststaff.nif')[0]
    V = st['V'].copy(); V[:, 1] = -61.6 + (V[:, 1] - V[:, 1].min()) * (124.6 / np.ptp(V[:, 1]))
    out.append(dict(st, V=V, role='Staff'))
    gem = load('clutter/soulgem/soulgempetty01.nif')[0]
    G = gem['V'].copy()
    G = np.stack([G[:, 0] - G[:, 0].mean(), G[:, 2] - G[:, 2].mean(), G[:, 1] - G[:, 1].mean()], 1) * 1.25   # (its long axis up the staff)
    band = V[(V[:, 1] > 36) & (V[:, 1] < 56)]
    G += np.array([(band[:, 0].min() + band[:, 0].max()) / 2 if len(band) else 0.0, 46.0, (band[:, 2].min() + band[:, 2].max()) / 2 if len(band) else 0.0])
    out.append(dict(gem, V=G, T=np.asarray(gem['T'])[:, [0, 2, 1]], role='Gem'))   # (that turn mirrors it: wound the other way)
    return out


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


def elderwand():
    """(Noah, Nov 29: "Give me a new more improved wand model ... OURS just looks like a cool dagger not a magical wand. Can you make it
    look like the Elder Wand") a long wand of dark knotted wood: the Dragon Priest staff's own wooden shaft (its foot the wand's pommel,
    its head left off), drawn in to a wand's length and thickness, tapering to a fine point, with the Elder Wand's run of knots - a
    swelling every few inches up its length, larger near the grip - and a carved bulb for a pommel"""
    out = []
    Y0, Y1, W0, W1 = -69.6, 8.0, -16.0, 40.0          # (the staff's shaft, and where it lies on the wand)
    KNOTS = [(-11.0, 1.7, 1.0), (-5.5, 1.5, 0.9), (1.0, 1.6, 1.0), (8.0, 1.5, 0.9), (15.0, 1.45, 0.85), (22.0, 1.4, 0.8), (29.0, 1.35, 0.75), (35.0, 1.3, 0.7)]   # (y, swelling, width)
    for sh in load('weapons/dragonpriest/dragonprieststaff.nif'):
        k = SC.keep(sh, sh['V'][:, 1] <= Y1)
        if k is None: continue
        k = SC.subdivide(k, 1.2)
        P = k['V'].copy()
        y = W0 + (P[:, 1] - Y0) * (W1 - W0) / (Y1 - Y0)
        u = (y - W0) / (W1 - W0)
        R = 1.0 - 0.7 * u ** 1.2                            # (the radius it should have: thick at the grip, a fine point at the tip)
        for ky, sw, wd in KNOTS: R = R * (1.0 + (sw - 1.0) * np.exp(-((y - ky) / wd) ** 2))
        R *= 1.0 + 0.8 * np.exp(-((y - (W0 + 1.2)) / 1.5) ** 2)   # (the pommel's bulb)
        # the shaft's own thickness evened out (its flare under the head taken away), its bark's bumps kept
        ro = np.hypot(P[:, 0], P[:, 2]); bins = np.round(P[:, 1] / 3.0)
        ref = np.array([ro[bins == b_].max() for b_ in bins]) + 1e-6
        k_ = R / ref
        P[:, 0] *= k_; P[:, 2] *= k_; P[:, 1] = y
        out.append(dict(k, V=P, role='Wand'))
    return out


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


BUILD = {'rapier': rapier, 'wand': elderwand, 'staff': staff, 'frostmourn': frostmourn, 'wyrmspine': pike, 'soulcaller': soulcaller,
         'hip_silver': lambda: hipblade('weapons/silver/silvergreatsword.nif', 12.0), 'hip_daedric': lambda: hipblade(GS, 16.0),
         'hip_nordic': lambda: hipblade('weapons/draugr/draugrgreatsword.nif', 14.0), 'hip_stahlrim': lambda: hipblade('dlc01/weapons/dragonbone/greatsword.nif', 14.0)}


def preview():
    """the workshop's turnable copy of each (the page's live/ format, as tools/scythes.py)"""
    import base64, gzip, io
    TEX = ROOT / 'build' / 'scythes' / 'tex'
    LIVE = ROOT / 'build' / 'preview' / 'live'; LIVE.mkdir(parents=True, exist_ok=True)
    info = []
    for k, f in BUILD.items():
        parts = [meshcap.cap(p)[0] for p in f()]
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
    fig, axs = plt.subplots(1, 2 * len(BUILD), figsize=(6 * len(BUILD), 8))
    for i, (k, f) in enumerate(BUILD.items()):
        for p in f():
            axs[2 * i].triplot(p['V'][:, 0], p['V'][:, 1], p['T'], lw=0.15)
            axs[2 * i + 1].triplot(p['V'][:, 2], p['V'][:, 1], p['T'], lw=0.15)
        for a in axs[2 * i:2 * i + 2]: a.set_aspect('equal'); a.axhline(0, c='k', lw=.4); a.set_ylim(-75, 150)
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
        parts = [meshcap.cap(p)[0] for p in f()]
        groups = {}
        mats = {}
        for p in parts:
            t = p['tex'].replace('/', '\\')
            t = t[9:] if t.lower().startswith('textures\\') else t
            m = p['role'].lower() + '_' + pathlib.Path(t).stem.lower().replace(' ', '')
            # (Dec 3: "the carian wand ... is just a blue stick with no textures" - the Dragon Priest staff's textures sit in
            # "weapons\dragon priest\", and the space cut the path to "weapons\dragon": spaces go to modelconv as '|')
            tq = t.replace(' ', '|')
            mats[m] = f'diffuse={tq} normal={tq[:-4]}_n.dds spec=0.3 gloss=20 alpha=0 doublesided=0'   # (Noah, Nov 29: "the textures are too shiny")
            e = groups.setdefault((p['role'], m), [[], [], [], [], 0])
            N = SC.normals(p['V'], p['T'])
            e[0].append(p['V']); e[1].append(N); e[2].append(p['UV']); e[3].append(np.asarray(p['T']) + e[4]); e[4] += len(p['V'])
        M = Mesh()
        seen = {}
        for (role, m), e in groups.items():
            n = seen.get(role, 0); seen[role] = n + 1
            M.groups.append((role if n == 0 else f'{role}{n + 1}', m, np.vstack(e[0]), np.vstack(e[1]), np.vstack(e[2]), np.vstack(e[3])))
        obj = WORK / f'{k}.obj'; M.write_obj(obj)
        nif = (MESHDIR.parent / 'hipblades' / f'{k[4:]}.nif') if k.startswith('hip_') else MESHDIR / f'{k}.nif'   # (the class swords: where their records look)
        nif.parent.mkdir(parents=True, exist_ok=True)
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
