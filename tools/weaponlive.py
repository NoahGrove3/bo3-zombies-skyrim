"""(Noah, Dec 15, 23:03: "now let's do the rest of the weapons then install them all. And make sure they're labeled with their tiers and
the different rarity tablet weapon looks"; his picks "All 24", "Rarity aura + own effect", the sickle's "Grows each tier", "One numbered
reel") the effect round each of the weapons not cut by tools/outlineweapon.py's newer path - the Tablet's, the Dragon Priests', the Dragon
Slayer and the sickle - each its own (tools/outlineweapon.py exterior), laid into its finished model with fxwrite's base mode; the Tablet's
also a rarity aura (Rare blue, Epic violet, Legendary gold - fainter for the commoner). The striking part is read off the model's own
emitter points (EME_), so the effect is round the head or blade, never the handle.

    python3 tools/weaponlive.py [key ...]        (default: all) - writes the models, and /tmp/<key>_*exterior.json + /tmp/<key>.obj for
                                                  tools/livepreview.py nif mode
A model is kept as it was before its first effect (build/weaponlive/src), so a rerun starts clean."""
import json, pathlib, shutil, subprocess, sys, tempfile
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
MESH = ROOT / 'assets/fx/Meshes/CurseOfAlduin'
KEEP = ROOT / 'build/weaponlive/src'
TMP = pathlib.Path(tempfile.gettempdir())
TOOLS = pathlib.Path('/home/claude/tools')
RARITY = {'rare': ((0.35, 0.6, 1.0), 0.9), 'epic': ((0.68, 0.32, 1.0), 1.3), 'legendary': ((1.0, 0.78, 0.3), 1.8)}

# key: (model, label, kind, colour, extra options, rarity or None)
W = {
    # the Herbalist's Sickle (acid; his pick "Grows each tier"): acid drops gathering and falling off the blade - none at Base, a few at
    # Tier I, more at Tier II, the full fall at Legendary (each tier its own set, src/WeaponFx.cpp _et<n>)
    'sickle': ('classweap/sickle.nif', "Herbalist's Sickle", 'wrap', (0.45, 1.0, 0.22), dict(tex='acidgap', turns=1.25, width=0.8, period=7.0, tiers=(0.6, 1.0, 1.6)), None),
    # the Dragon Slayer (holy gold): fine gold motes rising off the blade
    'dragonslayer': ('slayer/dragonslayer.nif', 'Dragon Slayer', None, (1.0, 0.7, 0.22), dict(drop=['_ext']), None),   # (Dec 16, 14:20: its gold runes glow, Skyrim's fire flows along its edge - both on the blade itself)
    'pistonlance': ('tablet/pistonlance.nif', 'Dwemer Piston Lance', 'wrap', (0.93, 0.95, 0.98), dict(tex='steamgap', turns=0.75, width=2.0, radius=1.5, period=7.5, gain=1.6), 'epic'),
    'gravebell': ('tablet/gravebell.nif', 'Gravebell Mace', 'edge', (1.0, 0.88, 0.62), dict(tex='mistgap', gain=0.9, top=0.3), 'rare'),
    'riverstone': ('tablet/riverstone.nif', 'Riverstone Halberd', 'edge', (0.5, 0.8, 1.0), dict(tex='watergap', gain=1.4, top=0.3), 'rare'),
    'lanternwick': ('tablet/lanternwick.nif', 'Rimewick Quarterstaff', 'wrap', (0.7, 0.9, 1.0), dict(tex='frostgap', turns=1.0, width=1.3, period=8.0, gain=2.0, ends=True), 'epic'),
    'eclipse': ('tablet/eclipse.nif', 'Eclipse Edge', None, (0.62, 0.88, 1.0), dict(drop=['_ext']), 'epic'),   # (Dec 16, 14:20: its frost cracks lit on the model, nothing outside)
    'bonereaper': ('reapers/Skeleton.nif', 'Bonereaper', 'wrap', (0.86, 0.88, 0.8), dict(tex='ashgap', turns=1.0, width=1.4, period=9.0, gain=2.4), 'rare'),
    'wyrmtooth': ('reapers/dragonTeeth.nif', 'Wyrmtooth Scythe', 'wrap', (0.85, 0.08, 0.05), dict(tex='veingap', turns=1.0, width=0.9, period=9.0, gain=1.2), 'rare'),
    'fushammer': ('tablet/fushammer.nif', 'Voice of the Mountain', 'wrap', (0.85, 0.92, 1.0), dict(tex='windgap', bands=3, turns=0.75, width=1.6, radius=1.2, period=3.5, gain=2.0), 'legendary'),
    'soulrender': ('tablet/soulrender.nif', 'Soulrender', 'wrap', (0.6, 0.4, 1.0), dict(tex='soulgap', turns=1.25, width=1.3, period=7.0, gain=1.5), 'legendary'),
    'bound': ('tablet/bound.nif', 'Mace of the Bound', 'wrap', (0.62, 0.18, 0.95), dict(tex='tongues', turns=1.0, width=1.3, period=5.0, gain=1.6, top=0.4), 'epic'),
    'giantclub': ('tablet/giantclub.nif', "Giant's Toe Club", 'wrap', (0.86, 0.76, 0.6), dict(tex='gritgap', turns=0.75, width=1.6, radius=1.15, period=8.0, gain=3.4, top=0.4), 'rare'),
    'whisperedge': ('tablet/whisperedge.nif', 'Whisper Edge', None, None, {}, 'epic'),
    'fallenstar': ('tablet/fallenstar.nif', "Azura's Fallen Star", None, None, {}, 'legendary'),
    'fetish': ('tablet/fetish.nif', "Hagraven's Fetish", None, None, {}, 'epic'),
    'keyhammer': ('priests/vahlok_keyhammer.nif', "Jailor's Keyhammer", 'wrap', (0.45, 1.0, 0.55), dict(tex='chaingap', turns=0.75, width=1.7, period=9.0, gain=1.8), None),
    'mistblade': ('priests/nahkriin_mistblade.nif', 'Mistblade', None, (0.7, 0.86, 1.0), dict(drop=['_ext']), None),   # (Dec 16, 14:20: its runes lit on the blade, nothing outside)
    'windcutter': ('priests/volsung_windcutter.nif', 'Windcutter', 'wrap', (0.75, 0.95, 1.0), dict(tex='galegap', turns=1.25, width=1.5, period=3.0, gain=2.3), None),
    'glacier': ('priests/zahkriisos_greatsword.nif', 'Glacier Greatsword', 'wrap', (0.7, 0.88, 1.0), dict(tex='snowgap', turns=1.0, width=1.5, period=10.0, gain=1.6), None),
    'stormblade': ('priests/otar_stormblade.nif', 'Storm Blade', 'wrap', (0.5, 0.7, 1.0), dict(tex='bolt', bands=3, turns=1.0, width=1.1, period=2.2, gain=1.8), None),
    'sacrifice': ('priests/rahgot_dagger.nif', 'Sacrifice Knife', 'wrap', (0.45, 1.0, 0.3), dict(tex='venomgap', turns=1.0, width=1.4, period=7.0, gain=1.5), None),
    'griefblade': ('priests/krosis_griefblade.nif', 'Grief Blade', None, (1.0, 0.22, 0.1), dict(drop=['_ext']), None),   # (Dec 16, 14:20: its runes and red lines lit on the blade, nothing outside)
    'sealbreaker': ('priests/hevnoraak_sealbreaker.nif', 'Sealbreaker', 'wrap', (0.4, 1.0, 0.45), dict(tex='runegap', turns=1.0, width=1.4, period=9.0, gain=1.6, top=0.45), None),
    'nightcaller': ('reapers/daedric.nif', "Nightcaller's Scythe", 'wrap', (0.55, 0.65, 1.0), dict(tex='dreamgap', turns=1.0, width=1.4, period=8.0, gain=1.8, top=0.3), None),
    'rapier': ('classweap/rapier.nif', 'Spellbound Rapier', 'wrap', (0.82, 0.85, 0.9), dict(bands=2, turns=1.0, width=1.0, period=6.0, gain=1.8, tiers=(0.55, 0.85, 1.2), top=0.78,
               elements={9: ('spellgap', (0.82, 0.85, 0.9), 2.2), 0: ('tongues', (1.0, 0.45, 0.12), 0.9), 1: ('frostgap', (0.55, 0.85, 1.0), 2.0), 2: ('bolt', (0.6, 0.7, 1.0), 1.8),
                         3: ('glintgap', (1.0, 0.85, 0.45), 2.2), 4: ('arcanegap', (0.45, 0.6, 1.0), 2.0), 5: ('galegap', (0.8, 0.95, 0.9), 2.2)}), None),
    'necroscythe': ('classweap/staff.nif', "Necromancer's Scythe", 'smoke', (0.42, 0.16, 0.7), dict(tiers=(0.15, 0.5, 1.0), drop=['_ext']), None),
    'carianwand': ('classweap/wand.nif', 'Carian Wand', 'cast_stars', (0.6, 0.75, 1.0), dict(tiers=(0.5, 0.8, 1.0), tiertag='cast_et{n}', drop=['_cast']), None),
    'javelin': ('wyrmspine/wyrmspine.nif', 'Spectral Javelin', None, None, dict(drop=['_ext']), None),   # (Dec 16, 13:27: "1 looks worse remove the outside effects")
    'wardshield': ('tablet/wardshield.nif', 'Dragonguard Ward-Shield', None, None, {}, None),
    'arcanemaul': ('priests/morokei_maul.nif', 'Arcane Maul', 'wrap', (0.4, 0.62, 1.0), dict(tex='arcanegap', bands=3, turns=0.75, width=1.3, radius=1.15, period=4.0, gain=1.8, top=0.35), None),
}


def read_obj(path):
    V, nodes, skip = [], [], False
    for ln in open(path):
        if ln.startswith('usemtl '): skip = any(w in ln.lower() for w in ('_scb_', 'sheath', 'scabbard'))   # (the blade, not its scabbard)
        if ln.startswith('v ') and not skip: V.append([float(q) for q in ln.split()[1:4]])
        elif ln.startswith('# node EME_'): nodes.append([float(q) for q in ln.split()[3:6]])
    return np.array(V), np.array(nodes)


def striking(V, E):
    """the model's vertices about its edge emitters (its head or blade), in the kit frame (across, through, up)"""
    if len(E) < 3:
        y0 = V[:, 1].min() + 0.6 * np.ptp(V[:, 1]); S = V[V[:, 1] >= y0]
    else:
        lo, hi = E.min(0) - 1.5, E.max(0) + 1.5
        S = V[np.all((V >= lo) & (V <= hi), axis=1)]
    return np.stack([S[:, 0], S[:, 2], S[:, 1]], 1)


def to_nif(lines):
    """kit frame (x, through, up) back to the NIF's own (x, up, through)"""
    out = []
    for l in lines:
        p = l.split(' ')
        if p[0] in ('v', 'n') and len(p) >= 4:
            p[1], p[2], p[3] = p[1], p[3], p[2]
        out.append(' '.join(p))
    return out


def build(key):
    import outlineweapon as ow, gauntlet as g
    model, label, kind, colour, opt, rarity = W[key]
    plain = rarity == 'rare'   # (Dec 16, 13:27: "common weapons from the tablet shouldn't have any visual effects only purple and legendary")
    if plain: kind = None
    if rarity and colour: colour = tuple(0.78 * a + 0.22 * b for a, b in zip(colour, RARITY[rarity][0]))
    nif = MESH / model
    keep = KEEP / model
    keep.parent.mkdir(parents=True, exist_ok=True)
    if not keep.exists(): shutil.copy(nif, keep)
    folder = pathlib.Path(model).parent.as_posix()
    g.WORK = ROOT / 'build' / 'priests'
    g.TEXDIR = ROOT / 'assets/fx/Textures/CurseOfAlduin' / folder; g.TEXREL = f'CurseOfAlduin\\{folder}\\'
    subprocess.run([str(TOOLS / 'nifobj'), str(keep), str(TMP / f'{key}.obj')], check=True)
    V, E = read_obj(TMP / f'{key}.obj')
    K = striking(V, E)
    name = pathlib.Path(model).stem
    L = []
    for f_ in TMP.glob(f'{key}_*exterior.json'): f_.unlink()
    drops = opt.get('drop', [])
    if opt.get('whole'): K = np.stack([V[:, 0], V[:, 2], V[:, 1]], 1)   # (the whole weapon, end to end - the javelin's spirals)
    if kind and opt.get('elements'):
        # (Dec 16: the Spellbound Rapier - "the color of whatever element is in the other hand ... if there is no spell in the other hand it
        # should be grey", his picks "Pale silver spell-light", "Colour and material", and every class weapon "One effect, grows each tier")
        o = dict(opt); tiers = o.pop('tiers'); els = o.pop('elements'); o.pop('drop', None); gn0 = o.pop('gain', 1.0)
        top = o.pop('top', None)
        if top: K = K[K[:, 2] >= K[:, 2].max() - top * np.ptp(K[:, 2])]   # (the blade only, not its swept guard)
        for f_ in list(TMP.glob(f'{key}_t*')) + list(TMP.glob(f'{key}_e*')): f_.unlink()
        for n_, gn_ in enumerate(tiers, 1):
            for code, (tx, col, ge) in els.items():
                o_ = dict(o); o_['tex'] = tx; o_['width'] = o.get('width', 1.0) * (0.55 + 0.25 * n_); o_['bands'] = n_
                L += ow.exterior(f'{key}_x', name, K, kind, col, gain=gn_ * gn0 * ge, tag=f'et{n_}_el{code}', **o_)
                src_ = TMP / f'{key}_x_et{n_}_el{code}_exterior.json'
                if not src_.exists(): continue
                if code == 9: shutil.copy(TMP / f'{key}.obj', TMP / f'{key}_t{n_}.obj'); src_.rename(TMP / f'{key}_t{n_}_exterior.json')
                elif n_ == 3: shutil.copy(TMP / f'{key}.obj', TMP / f'{key}_e{code}.obj'); src_.rename(TMP / f'{key}_e{code}_exterior.json')
                else: src_.unlink()
    elif kind and opt.get('tiers'):
        o = dict(opt); tiers = o.pop('tiers'); o.pop('drop', None); o.pop('whole', None); ttag = o.pop('tiertag', 'et{n}')
        for f_ in TMP.glob(f'{key}_t*'): f_.unlink()
        for n_, gn_ in enumerate(tiers, 1):
            o_ = dict(o); o_['width'] = o.get('width', 1.0) * (0.55 + 0.25 * n_); o_['bands'] = n_   # (one effect, growing each tier: more of it, wider, brighter)
            tg_ = ttag.format(n=n_)
            L += ow.exterior(f'{key}_t{n_}', name, K, kind, colour, gain=gn_, tag=tg_, **o_)
            shutil.copy(TMP / f'{key}.obj', TMP / f'{key}_t{n_}.obj')
            src_ = TMP / f'{key}_t{n_}_{tg_}_exterior.json'
            if src_.exists(): src_.rename(TMP / f'{key}_t{n_}_exterior.json')
    elif kind:
        o = dict(opt); ends = o.pop('ends', False); gn = o.pop('gain', 1.0); o.pop('drop', None); o.pop('whole', None)
        top = o.pop('top', None)
        if top: K = K[K[:, 2] >= K[:, 2].max() - top * np.ptp(K[:, 2])]   # (only the head)
        L += ow.exterior(key, name, K, kind, colour, gain=gn, **o)
        if ends:   # (a quarterstaff: "effects go only on its two heads, not the handle" - the lower head its own, flowing down to its end)
            zt0 = K[:, 2].min(); Vk = np.stack([V[:, 0], V[:, 2], V[:, 1]], 1); zmin = Vk[:, 2].min()
            Kb = Vk[Vk[:, 2] <= zmin + (K[:, 2].max() - zt0)]
            L += ow.exterior(key, name, Kb, kind, colour, gain=gn, tag='extb', down=True, **o)
    # (Dec 16, his pick "Faint colour in its glow": no separate aura - the weapon's own effect leans toward its rarity's colour)

    job = TMP / f'{key}_live.job'
    job.write_text(f'base {keep}\nout {nif}\n' + ''.join(f'drop {d}\n' for d in drops) + '\n'.join(g.fx_fix(to_nif(L))) + '\n')
    r = subprocess.run([str(TOOLS / 'fxwrite'), str(job)], capture_output=True, text=True)
    if r.returncode: print(r.stdout[-2000:], r.stderr[-2000:]); raise SystemExit('fxwrite failed: ' + key)
    subprocess.run([str(TOOLS / ('nifplain' if plain else 'fxbreathe')), str(nif)], check=True, capture_output=True)   # (Dec 16, 02:46: its painted light breathing slowly; a Rare one plain)
    # (Dec 16: the preview draws the model's own effect shapes too - the glow shells, the Catalyst's brews - from the finished NIF)
    subprocess.run([str(TOOLS / 'nifobj'), str(nif), str(TMP / f'{key}_final.obj'), str(TMP / f'{key}_fx.json')], check=True)
    for f_ in list(TMP.glob(f'{key}_t?.obj')) + list(TMP.glob(f'{key}_e?.obj')): shutil.copy(TMP / f'{key}_fx.json', TMP / f'{f_.stem}_fx.json')
    print(key, label, kind, rarity, '->', nif.relative_to(ROOT))


if __name__ == '__main__':
    import priestweapons as pw
    import outlineweapon as ow
    ow.pw = pw
    for k in (sys.argv[1:] or W): build(k)
