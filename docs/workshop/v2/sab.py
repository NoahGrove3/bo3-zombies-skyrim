"""(Noah, Dec 6: "make a new tab in the workshop titled Spells & Abilities to show all of them including the casting animations" - each
filmed in the game: a flat open place, one of the dead, a close third-person camera, nothing in the way) every spell, class move,
relic, Tablet weapon, wonder, flask and casting animation; its clip (sabclips.json: id -> the uploaded clip's url) or where it stands."""
import json, pathlib, re

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]

STATUS = {
    'filmed': 'Filmed in the game',
    'film': 'To be filmed next',
    'rebuild': 'Being rebuilt as ours (small realistic particles), then filmed',
    'making': 'Being made, then filmed',
}


def spells(names):
    s = (ROOT / 'src' / 'CofferSpells.h').read_text()
    rows = re.findall(r'\{ "([^"]+)", 0x([0-9A-F]+), "([^"]+)", k(\w+), \d+, \d+, (\w+), [\d.]+f, k(\w+), \d+, (\d+), (\d+), "([^"]*)" \}', s)
    out = []
    cls_name = {'Summoner': 'Summoner', 'Destruction': 'Destruction', 'Alchemist': 'Alchemist', 'Spellsword': 'Spellsword'}
    for i, (plugin, fid, nm, el, conc, cls, rung, rungs, ladder) in enumerate(rows):
        mod = plugin.startswith('Mysticism') or plugin.startswith('Apocalypse')
        src = 'ours' if plugin.startswith('CurseOfAlduin') else ('Skyrim' if plugin == 'Skyrim.esm' else plugin.split('.')[0] if not mod else 'mod')
        new = names.get(nm)
        out.append(dict(id=f'sp{i}', name=new or nm, was=nm if new else '', grp=f'{cls_name[cls]}: {ladder}', sub=f'Rung {rung} of {rungs}' + (' - held' if conc == 'true' else ''),
                        what=('From ' + ('Skyrim' if src == 'Skyrim' else src) + (' (Skyrim\'s own, kept as you picked)' if src in ('Skyrim', 'Dawnguard', 'Dragonborn') else '')) if not mod else f'Now from {plugin.split(".")[0].split(" -")[0]}; being rebuilt as ours',
                        status='rebuild' if mod else 'film'))
    return out


def cardmoves():
    """each class weapon's Light, Heavy and Special as its card in the game names them: ("Tier I - Name: what it does")"""
    src = (ROOT / 'src' / 'Classes.cpp').read_text()
    rows = re.findall(r'"Tier (I{1,3})(?: - Legendary)? - ([^:"]+): ([^"]+)"', src)
    order = ['Summoner', 'Destruction', 'Alchemist', 'Spellsword']
    out, i = {}, 0
    for c in order:
        three = rows[i:i + 3]
        i += 3
        out[c] = [(k, n.strip(), w.strip()) for k, (_, n, w) in zip(('light', 'heavy', 'special'), three)]
    return out


def build(data, names):
    # (Noah, Dec 7: "I noticed some old names for some of the weapons attacks") the names and words the game's own weapon card
    # shows at each tier (Classes.cpp), read from there so they can't fall behind again
    moves = cardmoves()
    slot = {'light': 'Light attack (Tier I)', 'heavy': 'Heavy attack (Tier II)', 'special': 'Special (Tier III)'}
    G = []
    G.append(dict(id='spells', title='Class spells', about='All 79 altar spells, by class and ladder. Skyrim\'s own stay as they are; the 35 from Mysticism and Apocalypse are being rebuilt as ours under the names you picked.', items=spells(names)))
    looks = [dict(id='wl_scythe', name='Shadowflame Scythe', grp='Class weapons', sub='Alchemist', what='Shadowflame along the blade\'s edges, stronger each tier.', status='film')]
    for cid, nm, w in (('summoner', 'Void Quarterstaff', 'Its look on the two heads only.'), ('destruction', 'Carian Wand', 'Its look on the wand\'s crown.'), ('spellsword', 'Spellbound Rapier', 'The element of the spell in your other hand, along the blade.')):
        looks.append(dict(id=f'wl_{cid}', name=nm, grp='Class weapons', sub=cid.title(), what=w, status='film'))
    looks += [dict(id=f'wl_{r["id"]}', name=r['name'], grp='Dragon Priest relics', sub=r['priest'], what='', status='film') for r in data['relics']]
    looks += [dict(id=f'wl_{t["id"]}', name=t['name'], grp='Tablet weapons', sub=t.get('kind', ''), what='', status='film')
              for t in data['tablet'] if not t.get('cut') and t['id'] not in ('talons', 'riverstone', 'bonereaper', 'wyrmtooth', 'bloodmoon')]
    looks += [dict(id=f'wl_{w["id"]}', name=w['name'], grp='Wonders', sub=w.get('who', ''), what='', status='film') for w in data['wonders']]
    G.append(dict(id='looks', title='Weapon looks', about='Each weapon\'s look on the weapon itself, in its shape, as you see it in your hands.', items=looks))
    G.append(dict(id='moves', title='Class weapon moves', about='Each class weapon\'s own Light, Heavy and Special.', items=[
        dict(id=f'mv_{c.lower()}_{k}', name=n, grp=c, sub=slot[k], what=w, status='film') for c, l in moves.items() for k, n, w in l]))
    G.append(dict(id='relics', title='Dragon Priest relics', about='Each relic\'s light hit and heavy.', items=[
        dict(id=f'rl_{r["id"]}_{k}', name=f'{r["name"]}: {"light hit" if k == "light" else "heavy"}', grp=r['priest'], sub=r['city'], what=r['hit'] if k == 'light' else r['heavy'], status='film')
        for r in data['relics'] for k in ('light', 'heavy')]))
    G.append(dict(id='tablet', title='Tablet of Mysteries weapons', about='Every weapon the Tablet can roll.', items=[
        dict(id=f'tb_{t["id"]}', name=t['name'], grp='Tablet', sub=t.get('kind', ''), what=t.get('does', ''), status='film')
        for t in data['tablet'] if not t.get('cut') and t['id'] not in ('talons', 'riverstone', 'bonereaper', 'wyrmtooth', 'bloodmoon')]))
    G.append(dict(id='wonders', title='Wonders', about='The four class wonders and Alduin\'s Bane.', items=[
        dict(id=f'wd_{w["id"]}', name=w['name'], grp=w.get('who', ''), sub='', what=w.get('text', ''), status='film') for w in data['wonders']]))
    G.append(dict(id='flasks', title='The Alchemist\'s flasks', about='Thrown flasks, each breaking in its element.', items=[
        dict(id=f'fl_{e}', name=f'{e.title()} flask', grp='Flasks', sub='Thrown', what='', status='film') for e in ('fire', 'frost', 'shock', 'poison', 'sun', 'blood')]))
    ca = []
    for el, how in (('Fire', 'thrown'), ('Frost', 'pushed out from the chest'), ('Shock', 'snapped from the fingers'), ('Sun', 'raised overhead'), ('Arcane', 'drawn in the air as a rune')):
        ca.append(dict(id=f'ca_{el.lower()}_13', name=f'{el}: rungs 1-3', grp='Casting by element', sub='Charge and release', what=f'{el} {how}.', status='making'))
        ca.append(dict(id=f'ca_{el.lower()}_4', name=f'{el}: rung 4', grp='Casting by element', sub='Its own Legendary motion', what='', status='making'))
    for k, n, w in (('hold', 'Held streams', 'Dawn\'s Thread, First Light, the walls, Lightning Storm.'), ('dual', 'Dual cast', 'Both hands at once.'),
                    ('summon', 'Summon', 'Calling a creature.'), ('idle', 'Spell readied', 'The idle with a spell in hand.')):
        ca.append(dict(id=f'ca_{k}', name=n, grp='Casting', sub='', what=w, status='making'))
    G.append(dict(id='casting', title='Casting animations', about='Ours, replacing Magic Spell Casting, Dynamic Random Spell Idle, the Spellsword Moveset\'s casting and Dynamic Animation Casting: one motion per element, its own at rung 4.', items=ca))
    ORDER = ['looks', 'moves', 'relics', 'tablet', 'wonders', 'flasks', 'spells', 'casting']   # (Noah, Dec 7: "by category in an organized fashion")
    G.sort(key=lambda g: ORDER.index(g['id']))
    clips = json.loads((HERE / 'sabclips.json').read_text()) if (HERE / 'sabclips.json').exists() else {}
    for g in G:
        for it in g['items']:
            c = clips.get(it['id'])
            if c:
                # (Noah, Dec 7: "make sure there is two view one up close and 1 far away") the close view and the far one
                it['clips'] = [[k, c[k]] for k in ('close', 'far') if c.get(k)] or ([['far', c['url']]] if c.get('url') else [])
                it['clip'] = it['clips'][0][1] if it['clips'] else ''
                it.update(status='filmed', filmed=c.get('build', ''), check=c.get('check', ''))
    return dict(status=STATUS, groups=G, rig='Filmed in the game, two views each - close up on the effect, and far enough to see the whole move and the one it hits: a flat open meadow in daylight, grass hidden, one of the dead before you, the HUD off. Filmed category by category, in this order.')
