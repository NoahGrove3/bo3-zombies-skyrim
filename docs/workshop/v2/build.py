"""Puts the permanent workshop together: python3 docs/workshop/v2/build.py <site dir>
index.html + its CSS and scripts in one page, data.json inlined; the 3D models it shows copied from the last workshop's site
(live/ - built from Noah's own install by tools/preview/export_live.py, never committed)."""
import json, pathlib, shutil, sys
HERE = pathlib.Path(__file__).resolve().parent
_SP = pathlib.Path('/tmp/claude-0/-home-claude/0ec68033-d637-57d9-8f95-48d7c09e98c8/scratchpad')
LIVE = next((p for p in (_SP / 'build12/site/live', _SP / 'build15/site/live') if (p / 'zom_skel.json').exists()), _SP / 'build12/site/live')   # (Dec 1: build12 was cleared for disk; build15 holds the same files)


def cp(a, b):
    """copy, unless it's the very file already there (building into the site LIVE is read from)"""
    b = pathlib.Path(b); b = b / pathlib.Path(a).name if b.is_dir() else b
    if pathlib.Path(a).resolve() != b.resolve(): shutil.copy(a, b)

out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
data = json.loads((HERE / 'data.json').read_text())
page = (HERE / 'index.html').read_text()
page = page.replace('__UICSS__', (HERE / 'ui.css').read_text()).replace('__REAL__', (HERE / 'real.js').read_text())
page = page.replace('__DATA__', json.dumps(data, ensure_ascii=False).replace('<', '\\u003c'))
page = page.replace('__VIEWER__', (HERE / 'viewer.js').read_text()).replace('__VFX__', (HERE / 'vfx.js').read_text()).replace('__ZOMBIES__', (HERE / 'zombies.js').read_text()).replace('__ACTION__', (HERE / 'action.js').read_text() + '\n' + (HERE / 'tablet.js').read_text() + '\n' + (HERE / 'armour.js').read_text() + '\n' + (HERE / 'flasks.js').read_text() + '\n' + (HERE / 'ideas.js').read_text()).replace('__UISCREENS__', (HERE / 'uiscreens.js').read_text()).replace('__APP__', (HERE / 'app.js').read_text())
(out / 'index.html').write_text(page)
keys = [m['key'] for c in data['classes'] for m in c['cands']] + [w['key'] for w in data['tablet'] if w['key'] and not w.get('cut') and w['id'] not in ('talons', 'riverstone', 'bonereaper', 'wyrmtooth', 'bloodmoon')]   # (the ones he cut show nowhere in the doc - room for the new ones in the artifact's 512 files)
keys += [w['key'] for w in data['wonders']] + ['flask_' + e for e in ('fire', 'frost', 'shock', 'poison', 'sun', 'blood')] + ['tablet']   # (Nov 29: these had slipped into the comment above)
keys += ['altar', 'alt_heartstone', 'alt_pillarrock', 'alt_runecircle']   # (Nov 29: the real Echo Altar for the Movesets' freeing)
keys += ['cls_staff_radiant', 'cls_wand_carian', 'cw_hip_daedric', 'cw_hip_silver'] + ['cls_rapier_ss_' + e for e in ('none', 'fire', 'frost', 'shock', 'sun', 'blood')]   # (Nov 29 afternoon: the Spellsword's look in each element)   # (Nov 29: our own models' own art, for the tier ladders - app.js ART_OF)
keys += [r['key'] for r in data.get('relics', [])] + ['tab_' + i for i in data.get('tablooks', {})]   # (Nov 29 evening: the Dragon Priests' relics)
FRESH = HERE.parent.parent.parent / 'build' / 'preview' / 'live'   # (re-exported from the game's models now: tools/preview/export_live.py)
(out / 'live').mkdir(exist_ok=True)
texs = set()
for k in keys:
    srcj = FRESH / f'{k}.json' if (FRESH / f'{k}.json').exists() else LIVE / f'{k}.json'
    cp(srcj, out / 'live' / f'{k}.json')
    d = json.loads(srcj.read_text())
    for look in d['looks'].values():
        for s in look:
            if s['tex'] != 'fxfireanim04loop': texs.add(s['tex'])   # (Skyrim's own fire: drawn as flames by vfx.js Flames, no texture)
    for s in d['shapes']:
        if s.get('map') and not s['map'].startswith('data:'): texs.add('MAP:' + s['map'])
(out / 'live' / 'tex').mkdir(exist_ok=True)
# (Nov 29: the spells' Magic menu models - their flipbooks small, tools/spellmenu.py doc)
cp(FRESH / 'spellmenu.jpg', out / 'live' / 'spellmenu.jpg')
cp(FRESH / 'tabicons.webp', out / 'live' / 'tabicons.webp')   # (Nov 30: the Tab menu's four signs, tools/tabicons.py)
cp(FRESH / 'spell_apocrypha.json', out / 'live' / 'spell_apocrypha.json')   # (Nov 30: the Grasp of Apocrypha's model with Hermaeus Mora's own tentacles, as his PC has it; its old tentacle sheet gone - the artifact holds at most 512 files)
# the game's own attack animations for the Movesets (tools/hkx/anim_export.py, from Noah's install - never committed)
(out / 'live' / 'anim').mkdir(exist_ok=True)
for a in data.get('animsets', []):
    for c in a['clips']: cp(FRESH / 'anim' / f"{c['id']}.json", out / 'live' / 'anim' / f"{c['id']}.json")
# the night's dead and you (Mihail's zombies, the Nord in each class set - tools/zombiepreview.py, playerpreview.py): bodies, skeletons, their textures
for k in ['zom_skel', 'plr_skel'] + ['zom_' + z for z in ('mangled', 'foul', 'putrid')] + ['plr_' + c for c in ('alchemist', 'summoner', 'destruction', 'spellsword')]:
    jsrc = FRESH / f'{k}.json' if k.startswith('plr_') and (FRESH / f'{k}.json').exists() else LIVE / f'{k}.json'   # (Dec 3: a class set rebuilt - the Spellsword's Elven - comes fresh)
    cp(jsrc, out / 'live' / f'{k}.json')
    d = json.loads(jsrc.read_text())
    for sh in d.get('shapes', []):
        for f in ('map', 'nrm'):
            if sh.get(f):
                ext = sh.get('ext', 'jpg') if f == 'map' else 'jpg'
                src = FRESH / 'tex' / f"{sh[f]}.{ext}"
                if not src.exists(): src = LIVE / 'tex' / f"{sh[f]}.{ext}"
                if src.exists(): cp(src, out / 'live' / 'tex' / src.name)
                else: print('missing body tex', src.name)
# (Dec 3: the Spellsword's four new sets to choose from, Skyrim's own armour on the same Nord - tools/spellswordsets.py)
for k in [] and ['plr_ss_' + x for x in ('elven', 'glass', 'stalhrim', 'nordic')]:   # (Dec 3: uploaded as the artifact's assets instead - ideas.js LIVE_ASSET)
    if not (FRESH / f'{k}.json').exists(): print('missing set', k); continue
    cp(FRESH / f'{k}.json', out / 'live' / f'{k}.json')
    for sh in json.loads((FRESH / f'{k}.json').read_text()).get('shapes', []):
        if sh.get('map'):
            src = FRESH / 'tex' / f"{sh['map']}.{sh.get('ext', 'jpg')}"
            if not src.exists(): src = LIVE / 'tex' / src.name
            if src.exists(): cp(src, out / 'live' / 'tex' / src.name)
            else: print('missing set tex', src.name)
maps = []
for t in texs:
    if t.startswith('MAP:'): maps.append(t[4:]); continue
    srct = FRESH / 'tex' / f'{t}.png' if (FRESH / 'tex' / f'{t}.png').exists() else LIVE / 'tex' / f'{t}.png'
    cp(srct, out / 'live' / 'tex' / f'{t}.png')
for m in maps:   # (a model's own texture, at the path its json names, relative to the page)
    src = LIVE.parent / m; dst = out / m; dst.parent.mkdir(parents=True, exist_ok=True)
    if src.exists(): cp(src, dst)
    else: print('missing map', m)
# (the element kits are the Curse's own 3D effects now - vfx.js - drawn live; no effect files to copy)
# the sounds the kits offer
(out / 'snd').mkdir(exist_ok=True)
for k in data['kits']:
    for s in k['sounds']:
        for o in s['opts']: cp(LIVE.parent / 'snd' / o['mp3'], out / 'snd' / o['mp3'])
# (every take of every sound, one preview per folder - tools/sfx_process.py, build/sfx/prev, never committed: uploaded as the artifact's
# assets, sfxblobs.json, so they aren't among its 512 files)
(out / 'art').mkdir(exist_ok=True)
for f in (pathlib.Path(LIVE.parent.parent.parent) / 'uiart').glob('*'): cp(f, out / 'art' / f.name)
# the real stills behind the in-game UI previews (Noah's own clips, our old HUD painted out - never committed)
(out / 'frames').mkdir(exist_ok=True)
for f in (pathlib.Path(LIVE.parent.parent.parent) / 'uiframes').glob('*.jpg'): cp(f, out / 'frames' / f.name)
for c in data.get('clips', []):
    src = HERE / 'clips' / pathlib.Path(c['file']).name
    (out / 'clips').mkdir(exist_ok=True); cp(src, out / 'clips' / src.name)
n = sum(1 for _ in out.rglob('*') if _.is_file())
print('site:', out, n, 'files', round(sum(f.stat().st_size for f in out.rglob('*') if f.is_file()) / 1e6, 1), 'MB; page', round((out / 'index.html').stat().st_size / 1e3), 'KB')
