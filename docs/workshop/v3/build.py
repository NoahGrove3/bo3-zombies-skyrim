"""The workshop, v3 (Noah, Dec 7: "redesign the entire workshop doc with our most recent changes and our plan for the mod ...
Think of this as all the features I want are already in and we are going through everything to polish or change it").

His picks: phases first (the polish plan up front, each phase its own tab, every item a card: To polish / In progress / Ready to
test / Polished), each card with its status and next step, his reference beside our model or in-game shot, each tier's look and
numbers, his note box and Keep / Redo; the old history kept in an Archive tab; the test list, Nexus progress, the mod now, Rules
and To-Do kept.

    python3 docs/workshop/v3/build.py <out.html>
It reads docs/workshop/v2/data.json (the item lists, the archive), docs/workshop/modnow.json and nexus.json, and CLAUDE.md.
His notes, Keep / Redo and references live in the artifact's database: `refs` (his reference pictures and notes, by the old
Spells & Abilities ids), `polish` (this page's note and Keep / Redo per card), `marks` (the test list), `steps` (To-Do)."""
import json, pathlib, sys, html

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent.parent
D = json.loads((HERE.parent / 'v2' / 'data.json').read_text())
MODNOW = json.loads((HERE.parent / 'modnow.json').read_text())
NEXUS = json.loads((HERE.parent / 'nexus.json').read_text())
RULES = (ROOT / 'CLAUDE.md').read_text()
BUILD = '3889c96'          # (what's on his PC next)
UPDATED = 'Dec 13, 2026, 10:30 am'

SICKLE_REF = '/_blob/03389cd0589f13d8a9a8625bbc826d0d'
SICKLE_GAME = '/_blob/9b98743b711b2724b73720b8b28e6a9b'
SICKLE_MODEL = '/_blob/973269a34ab5ae6e89fffac7a24e0217'
SICKLE_ACID = '/_blob/351fc52755ba06da1af9205fd84ebfca'
SICKLE_VAPOR = '/_blob/36403d0289790a95c989849ad85148bd'
SICKLE_DEC8 = '/_blob/6a41312efb662a97f6d9c96c4a388ca6'      # (the outline model in the game, Dec 8)
SICKLE_TURN = '/_blob/b9e8133dffc5a58886b4bd982160a730'      # (its approved turntable's close-up)

TIERS = ['Base', 'Tier I', 'Tier II', 'Legendary']
SAB = {g['id']: g for g in D['sab']['groups']}
LOOK = {i['id']: i for i in SAB['looks']['items']}
MOVES = {i['id']: i for i in SAB['moves']['items']}
TAB = {t['id']: t for t in D['tabnew2']} if D.get('tabnew2') else {}


def item(id, name, kind, status, what, nxt, ref=None, imgs=None, tiers=None, numbers=None):
    return dict(id=id, name=name, kind=kind, st=status, what=what, next=nxt, ref=ref, imgs=imgs or [], tiers=tiers, numbers=numbers or [])


def look_tiers(base, grow):
    return [[TIERS[0], base], [TIERS[1], grow[0]], [TIERS[2], grow[1]], [TIERS[3], grow[2]]]


# ------------------------------------------------------------------------------------------------ phase 1: class weapons
def class_section(cid, name, col, weapon, moves, extra, wonder, now=False):
    return dict(id=cid, name=name, col=col, now=now, items=[weapon] + moves + extra + ([wonder] if wonder else []))


def old_moves(cls):
    out = []
    for slot, label in (('light', 'Light attack'), ('heavy', 'Heavy attack'), ('special', 'Special')):
        m = MOVES.get(f'mv_{cls}_{slot}')
        if not m: continue
        out.append(item(m['id'], m['name'], label + ' (move)', 'todo', m['what'][:1].upper() + m['what'][1:],
                        'Polished after the weapon: filmed at each tier, close and far, for your Keep / Redo.'))
    return out


def weapon_card(lid, name, kind, nxt):
    l = LOOK.get(lid, {})
    return item(lid, name, kind, 'todo', l.get('what') or 'Remade from your reference.', nxt, ref=lid,
                tiers=look_tiers('Its own model', ['Its look, faint', 'Its look, stronger', 'Its look, the most expressive']))


def alch_spell(id, name, how, what, numbers, legend):
    return item(id, name, 'Spell - ' + how, 'doing', what, 'Filmed in your game (build 135795f): in the Dec 10 clip reel for your Keep / Redo.',
                tiers=look_tiers('The spell', ['A quarter harder', 'Half again as hard' + (' (3 arcs)' if id == 'as_voidsalts' else ''), 'Three-quarters harder + ' + legend]),
                numbers=numbers)


ALCH = class_section('alchemist', 'Alchemist', '#4aa85c',
    item('cw_sickle', "Herbalist's Sickle", 'Class weapon - one-handed, either hand (swung as a mace)', 'done',
         "Cut on your ElevenLabs picture as one piece: a clean sharp blade, the engravings and skulls in its surface, a round grip. Its tier "
         "looks are final (Tier I the green enchantment glow, Tier II adds the poison mist, Legendary its glow map pulsing). Complete (Dec 9: "
         "\"the sickle is complete awesome work\"). Swung as a mace from Dec 9, 23:48 (your note: the sword swings didn't look right); it can go "
         "in either hand.",
         'Done. The mace swings are in the next build for you to try.',
         ref='wl_sickle', imgs=[[SICKLE_REF, 'Your reference']],
         tiers=look_tiers('Bare', ['Green enchantment glow', 'Glow + poison mist', 'Glow + mist + its glow map pulsing'])),
    [item('mv_alch_light', 'Hooking Slash', 'Light attack (move) - Tier I', 'done',
          "Each light blow that lands coats the dead in acid; the struck one wears Skyrim's own green poison effect.", 'Done (Keep).',
          numbers=[['Acid burn', "12% of a zombie's health a second for 5 s (your Dec 9 pick), renewed by every hit, never stacked"]]),
     item('mv_alch_ball', 'Acid Ball', 'Light attack (move) - Tier II', 'done',
          "A light swing throws a glob of acid straight where you look; it bursts on what it strikes into Skyrim's own poison gas.", 'Done (complete).',
          numbers=[['Cooldown', '2 s (a plain cut between)'], ['Burst', "5 m, a quarter of a zombie's health + the acid burn to each"]]),
     item('mv_alch_wave', 'Acid Shockwave', 'Heavy attack (move) - Legendary', 'done',
          'A heavy blow sends a green ring rolling 5 m along the ground round you, small bursts of acid breaking on its edge, knocking the dead down.', 'Done (complete).',
          numbers=[['Cooldown', '5 s (a plain heavy between)'], ['Reach', "5 m, half a zombie's health + the acid burn to each"]])],
    [alch_spell('as_nightshade', 'Nightshade Spray', 'hold (free)', "Pours a stream of nightshade poison (Skyrim's own poison spray) from the hand.",
                [['Stream', "30% of a zombie's health a second to all in it"], ['Poison', '6% a second for 4 s, renewed'], ['Reach', '5 m cone']], 'the poison jumps to the dead beside one that falls'),
     alch_spell('as_firesalts', 'Fire Salts', 'tap (2nd city)', 'Throws a handful of fire salts that bursts into a burning splash.',
                [['Splash', '45% over 2 m'], ['Burn', 'sets them alight (the fire debuff)']], 'a burning patch for 3 s'),
     alch_spell('as_frostsalts', 'Frost Salts', 'hold (4th city)', "Breathes a freezing mist (Skyrim's own frost spray) that slows the dead.",
                [['Mist', '18% a second'], ['Slow', 'half their speed while in it and 1 s after'], ['Reach', '5 m cone']], 'held 1.5 s in the mist, they freeze solid for 2 s'),
     alch_spell('as_voidsalts', 'Void Salts', 'tap (6th city)', 'A bolt of real lightning to the first of the dead along your aim, then arcing on.',
                [['Bolt', '45% to the first'], ['Arcs', '2 more (3 from Tier II) for 30% each, within 4.5 m']], 'the arcs reach twice as far (9 m)'),
     alch_spell('as_deathbell', 'Deathbell Cloud', 'tap (8th city)', "Lobs deathbell spores onto where you aim; a low cloud of Skyrim's own dark gas-trap gas lingers 4 s and the dead in it are weakened.",
                [['Cloud', '2.6 m, 4 s'], ['Weakened', 'take 35% more damage while in it and 3 s after']], 'the weakened burst into spores when they die'),
     alch_spell('as_vampiredust', 'Vampire Dust', 'hold (9th city)', "Drains the life of the dead into you (Skyrim's own drain spray, red hands).",
                [['Drain', '22% a second'], ['Heal', '6% of your health a second for each it drains (two at most)']], 'healing with nowhere to go becomes a ward for 5 s'),
     item('as_rules', 'How the six cast', 'All six', 'doing',
          "Skyrim's own casting (Goetia casting animations), Skyrim's own spell hands; magicka, no cooldowns; either hand holds the sickle or a spell, or a spell in each; the same spell in both hands cast together lands 80% harder and reaches a quarter farther.",
          'In the build; the set and brews now work on the spells (Tier I 15% less magicka, Tier II 20% wider, Tier III spell kills heal 2%; Quickhand 25% less, Volatile 25% wider, Catalyst 15% more taken).')],
    item('wl_mutagen', 'Catalyst Wand', "The Alchemist's wonder - one hand, a spell in the other", 'test',
         "The Shadowflame Scythe and its moves are removed (Dec 10, 22:18: \"scratch the whole scythe\"). In its place, your picks: a wand of "
         "dark wood with a leather-wrapped grip, brass bands, a brass pommel and a brass cup whose four claws hold a closed glass ball (all "
         "matte). Inside the ball the brew swirls and glows the colour of the next bolt - fire orange, frost blue, poison green - brighter "
         "while it pours, with fine sparks racing round the ball while you cast. Hold attack: Skyrim's own staff cast plays and a stream of "
         "brew bolts leaves the ball, each the next of fire, frost and poison, each its own touch. Any of the dead carrying two different "
         "brews explodes (the Catalyst reaction, automatic): 3 m round, and those it catches that carry a brew explode in turn. Shortened "
         "to a hand wand from its preview (Dec 11, your pick).",
         'Tried in your game (5f02f63 has the stream firing, one wand at a time). The shorter wand is built for the next install - you test it when your PC is free.',
         ref='wl_mutagen',
         numbers=[['A bolt', "12% of a zombie's health (one bolt every 0.15 s) + its brew"], ['Fire', 'sets them alight (the fire debuff: 6% a second for 2 s)'], ['Frost', 'half their speed for 2 s'], ['Poison', 'Nightshade\'s poison: 6% a second for 4 s'], ['Catalyst reaction', "two different brews within 4 s: 3 m, half a zombie's health to each; it chains to the caught carrying a brew"], ['Magicka', '2 a bolt (about 13 a second)']]),
    now=False)

SUMM = class_section('summoner', 'Summoner', '#b284ff',
    weapon_card('wl_summoner', 'Void Staff', 'Class weapon', 'Next class after the Alchemist: remade from your reference (one head, pieces attached).'),
    old_moves('summoner'), [],
    weapon_card('wl_soulcaller', "Soulcaller's Staff", "The Summoner's wonder", 'Remade from your reference with sharp, high-detail textures.'))
def dest_spell(id, name, how, what, numbers, legend):
    return item(id, name, 'Spell - ' + how, 'doing', what, 'Installed (51489e3); filmed in your game when your PC is free, close and far, for your Keep / Redo.',
                tiers=look_tiers('The spell', ['A quarter harder', 'Half again as hard', 'Three-quarters harder + ' + legend]), numbers=numbers)


DEST = class_section('destruction', 'Battle-mage', '#ff8a46',
    item('wl_destruction', 'Carian Wand', 'Class weapon - kept as it is (Dec 11)', 'done',
         'Hold attack: a spell leaves its tip every 0.5 s - Base the Glintstone Bolt, Tier I the Frost Lance, Tier II the Comet, Legendary Azur\'s Comet.',
         'Kept as is (your pick).', ref='wl_destruction'),
    [], [dest_spell('ds_fireball', 'Fireball', 'tap (free)', "Hurls Skyrim's own fireball; it bursts 3 m round where it strikes, setting the dead alight.",
                    [['Burst', "50% of a zombie's health over 3 m"], ['Burn', 'the fire debuff: 6% a second for 2 s']], 'a burning patch on the ground for 3 s'),
         dest_spell('ds_icelance', 'Ice Lance', 'tap (2nd city)', 'A lance of ice that pierces every one of the dead along a line and slows them.',
                    [['Each struck', '35%'], ['Slow', 'half their speed for 2 s']], 'one already slowed freezes solid 2 s; the next hit shatters it'),
         dest_spell('ds_chain', 'Chain Lightning', 'hold (4th city)', "Skyrim's own Lightning Bolt into the first of the dead ahead every 0.35 s, arcing on.",
                    [['First', '30% a bolt'], ['Arcs', '2 more within 4.5 m, 20% each']], 'it arcs to 4'),
         dest_spell('ds_missiles', 'Arcane Missiles', 'tap (6th city)', 'Three missiles of arcane light leave the hand and bend to the nearest of the dead.',
                    [['Each missile', '28%'], ['Missiles', '3']], 'five missiles, and each kill gives 5 magicka back'),
         dest_spell('ds_sunbeam', 'Sunbeam', 'hold (8th city)', "A stream of Dawnguard's sunlight from the hand to where you aim, burning all along it.",
                    [['Beam', "40% of a zombie's health a second to all along it"], ['Reach', '25 m']], 'its end scorches the ground, burning those who cross it'),
         dest_spell('ds_voidrift', 'Void Rift', 'tap (9th city)', 'A bolt of the void opens a rift where it lands; it drags the dead within 4 m in for 3 s, then implodes.',
                    [['In the rift', '9% a second'], ['Implosion', '60% over 2 m']], 'twice as big (8 m), holding them 5 s'),
         item('ds_rules', 'How the six cast', 'All six', 'doing',
              "Skyrim's own casting and spell hands; magicka; any spell in either hand, or one in each; the same spell in both hands cast together lands 80% harder and reaches a quarter farther. The old Destruction ladders are no longer offered.",
              'Built (a3887ad).')],
    weapon_card('wl_javelin', 'Spectral Javelin', "The Battle-mage's wonder", 'Kept and renamed (Dec 11). Head and butt spike mirrored so both sides match, the wings retraced on your picture, gold instead of glare, and every blade edge (wings too) bevelled sharp. Its gold sheet removed; a faint spectral sheen and ghost-mist on the head and butt (Dec 11). Installed - test it in game.'), now=True)
SPELL = class_section('spellsword', 'Spellsword', '#78b6ff',
    weapon_card('wl_spellsword', 'Spellbound Longsword', 'Class weapon', 'Remade from the green sword reference, a seamless hilt.'),
    old_moves('spellsword'), [],
    weapon_card('wl_slayer', 'Dragon Slayer', "The Spellsword's wonder", 'Remade from your reference.'))
BANE = dict(id='bane', name="Alduin's Bane", col='#e0a040', now=False, items=[
    weapon_card('wl_bane', "Alduin's Bane", 'The last weapon (4K)', 'Remade from your reference at 4K, after the four classes.')])

# ------------------------------------------------------------------------------------------------ phase 2
ARMORY = dict(id='armory', name='Echo Altar armory and upgrade tiers', col='#d2c8b4', now=False, items=[
    item('tier_ladder', 'The tier ladder', 'Upgrades', 'test',
         'Base, Tier I, Tier II, Legendary - the top. The Ascends are removed (your pick): no Ascend upgrade, no Ascend bonuses. An old save\'s Ascended items count as Legendary.',
         'In the build being made now; then you check the altar shows Legendary as the last step.',
         numbers=[['Tier I', '4,000 essence, from night 3'], ['Tier II', '6,000 essence, from night 7'], ['Legendary', '8,000 essence, from night 12']]),
    item('armory_shop', 'The Armory at the Echo Altar', 'Buying', 'todo', 'What each class buys at a freed altar, and the prices.', 'Polished after the class weapons.'),
    item('armor_sets', 'The four class armor sets', 'Armor', 'todo', 'Each class\'s set and its aura, growing to Legendary.', 'Polished after the Armory.',
         tiers=look_tiers('The set', ['A faint aura in the class colour', 'Stronger', 'Breathes and trails wisps'])),
])
TABLET = dict(id='tablet', name='Tablet of Mysteries weapons', col='#c9b16a', now=False, items=[
    item(t['id'].replace('tb_', 'wl_'), t['name'], 'Tablet weapon - ' + (t.get('sub') or ''), 'todo', t.get('what', ''),
         'Remade from your reference; its hits polished.', ref=t['id'].replace('tb_', 'wl_').replace('wl_lanternwick', 'wl_lanternwick'))
    for t in SAB['tablet']['items']])
PRIESTS = dict(id='relics', name='Dragon Priest weapons', col='#8fb3a0', now=False, items=[
    item('wl_' + r['id'], r['name'], f"{r['priest']} - {r['city']} ({r['kind']})", 'todo',
         f"Light: {r['hit']} Heavy: {r['heavy']}", 'Remade from your reference (or kept, where you said keep); its hits polished.',
         ref='wl_' + r['id'], numbers=[['Damage', str(r['dmg'])]]) for r in D['relics']])

# ------------------------------------------------------------------------------------------------ phase 3
spells = {}
for s in SAB['spells']['items']:
    spells.setdefault(s['grp'], []).append(item(s['id'], s['name'], s['sub'], 'todo', s.get('what', ''), 'Its own ability, casting animation and impact, then filmed.'))
SPELLS = [dict(id='sp_' + str(i), name=g, col='#a0a0ff', now=False, items=v) for i, (g, v) in enumerate(spells.items())]
CASTING = dict(id='casting', name='Casting animations', col='#c0a0ff', now=False, items=[
    item(c['id'], c['name'], c.get('sub') or 'Casting', 'todo', c.get('what', ''), 'Made, then filmed.') for c in SAB['casting']['items']])
IMPACTS = dict(id='impacts', name='Impacts by element', col='#ff9a6a', now=False, items=[
    item('im_' + e['id'], e['name'], 'Element', 'todo', e.get('about', ''), 'Its impact, burst, ground and on-the-dead look polished; its debuff numbers set.',
         numbers=[['Debuff', 'its own, with numbers (shown here when set)']]) for e in D['elements']])

PHASES = [
    dict(id='p1', n=1, name='Class weapons', now=True,
         about='Every class weapon remade from your reference, its look at each tier, then its light, heavy and special moves at each tier - and the rest of the class (flasks, its wonder) - one class at a time.',
         sections=[ALCH, DEST, SUMM, SPELL, BANE]),
    dict(id='p2', n=2, name='Armory, tiers, Tablet and Dragon Priests', now=False,
         about='The Echo Altar armory and the upgrade tiers, then the Tablet of Mysteries weapons and the ten Dragon Priest weapons.',
         sections=[ARMORY, TABLET, PRIESTS]),
    dict(id='p3', n=3, name='Spells, casting and impacts', now=False,
         about='Every spell its own ability, its casting animation and its impact - by class and ladder.',
         sections=SPELLS + [CASTING, IMPACTS]),
]

NOW = dict(
    doing="The Battle-mage (your picks, 00:19-00:40): its six spells built - Fireball, Ice Lance, Chain Lightning, Arcane Missiles, Sunbeam, Void Rift. Your PC in the background only (your movie).",
    next=['When your PC is free: the Alchemist\'s final tests (the shorter Catalyst Wand, its reaction) and the six new spells filmed close and far.', 'Then test the Spectral Javelin in game; then the Summoner.', 'Still open: the mouse feeling too fast.'],
    latest=[
        "<b>The Battle-mage's six spells</b> (Dec 11): Fireball, Ice Lance, Chain Lightning, Arcane Missiles, Sunbeam and Void Rift - each one spell growing to Legendary with a new effect there, Skyrim's own spell art, both hands together stronger, unlocked with the cities (Fireball free). The old Destruction ladders are no longer offered. The Carian Wand stays as it is.",
        "<b>The Catalyst Wand</b> is the Alchemist's wonder (your picks, Dec 10, 22:18): a dark-wood, brass and glass-ball wand in one hand, a spell in the other. Hold attack for a stream of brew bolts cycling fire, frost and poison; any of the dead carrying two different brews explodes 3 m round and the explosion chains. 2 magicka a bolt.",
        "<b>Its look</b> (23:14): matte wood, leather and brass; the tip a closed glass ball whose liquid swirls and glows the next bolt's colour, sparks racing round it while you cast. Shortened to a hand wand from its preview (00:10).",
        "<b>Fixed in game</b>: the stream never left the ball (the liquid wasn't named as the game looks for it); the stream now also follows Skyrim's own staff cast; one wand at a time (a revive had put one in each hand); a clearer glass so the colour shows.",
        "<b>The Shadowflame Scythe</b> and all its moves are removed - its files only in the project's history (and on your PC in Data\\_to_delete\\scythe_dec10).",
        "<b>The tally marks</b>: the glow behind them is gone and only the ember in each groove shows, with smooth pointed edges.",
        "<b>The class change</b> costs 10,000 Cursed Essence; the night counter has no dark background.",
    ])

STEPS = [
    dict(id='dec11_wand', what='Tell me when your PC is free to test', how='The shorter Catalyst Wand is built but not installed (you asked me to stay off your PC tonight). I install it with the game closed, then film the stream and the reaction.'),
    dict(id='dec11_scythe', what='Delete Data\\_to_delete\\scythe_dec10 when you like', how='The Shadowflame Scythe\'s model and textures, taken out of the game.'),
    dict(id='dec10_recdel', what='Delete My Games\\Skyrim Special Edition\\SKSE\\CurseOfAlduin-rec\\_to_delete when you like', how='Old raw video frames moved aside (deleting was off this session); Data\\_to_delete\\tornado_tests holds two test models.'),
    dict(id='dec10_spells', what='Try the six spells and the mace swings', how='Installed: each spell in either hand, both hands together, at each tier.'),
    dict(id='dec8_spellmods', what='Delete Data\\_to_delete\\spellmods_dec8 when you are sure', how='It holds the spell mods taken out today and the old Plugins.txt. To put one back, move its files into Data and add its line back.'),
    dict(id='dec8_refs', what='Send the reference pictures for the next class weapons', how='Each one is made the sickle\'s way from your picture: a clean side view on a plain background works best. Next up: the Summoner\'s Void Staff.'),
    dict(id='dec7_vortex', what='If Vortex says files changed outside it, keep the changes', how='Otherwise it may put the 4K textures back (the 2K ones are ours from Dec 7; the originals are in Data\\_to_delete\\textures_4k_dec7).'),
    dict(id='dec7_saves', what='Ignore the test character\'s saves', how='The new "Prisoner" saves from Dec 7 are my sickle test; your own character is untouched.'),
]

# the test list: what's ready to test, by system
SYS = {s['id']: s for s in D['systems']}
tests = {}
for f in D['features']:
    if f.get('old') or f['st'] not in ('ready', 'built'): continue
    tests.setdefault(f['sys'], []).append(dict(id=f['id'], t=f['t'], how=f.get('how', ''), look=f.get('look', '')))
TESTS = [dict(id=k, name=SYS.get(k, {}).get('name', k), items=v) for k, v in tests.items()]

ARCHIVE = dict(decided=D['decided'], builds=D['builds'][:300], notelog=D['notelog'])

DATA = dict(build=BUILD, updated=UPDATED, now=NOW, phases=PHASES, steps=STEPS, tests=TESTS, nexus=NEXUS, modnow=MODNOW, rules=RULES, archive=ARCHIVE)

if __name__ == '__main__':
    out = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else HERE / 'index.html')
    page = (HERE / 'page.html').read_text()
    js = json.dumps(DATA, ensure_ascii=False).replace('<', '\\u003c')
    out.write_text(page.replace('/*DATA*/null', js))
    n = sum(len(s['items']) for p in PHASES for s in p['sections'])
    print(out, round(out.stat().st_size / 1e6, 2), 'MB,', n, 'cards')
