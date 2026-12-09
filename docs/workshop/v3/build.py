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
BUILD = 'def9399'          # (what's on his PC now)
UPDATED = 'Dec 9, 2026, 6:40 pm'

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


ALCH = class_section('alchemist', 'Alchemist', '#4aa85c',
    item('cw_sickle', "Herbalist's Sickle", 'Class weapon - one-handed (war axe swings)', 'doing',
         "Remade your new way (Dec 8): one continuous piece cut on your reference's exact outline, so the blade flows out of the head as in "
         "the picture - clean edges, the designs raised on it, near-black metal with Skyrim's own metal and glass grain, and two real Skyrim "
         "skulls set in. You approved it from its turntable (\"Looks very well done\"). The blade shines, the handle is matte.",
         "Its tier looks are in the game, and pictures of each tier from two sides were sent to you on Dec 9 for your Keep or Redo (your note: pictures, not clips). Tier I the green enchantment glow, Tier II adds the poison mist, Legendary adds the blade's glow pulsing. The glow and mist are now the blade's own shape, using Skyrim's own effect textures, because laid on by the game they covered your whole body. Fixed: the sickle sitting at your hip while drawn (it is moved into your hand), and the pulse reaching past the tip.",
         ref='wl_sickle', imgs=[[SICKLE_DEC8, 'In the game, Dec 8 (before the sides\' texture fix and with the old acid film, now removed)'], [SICKLE_TURN, 'The turntable you approved'], [SICKLE_REF, 'Your reference']],
         tiers=look_tiers('Bare', ['Green enchantment glow', 'Glow + poison mist', 'Glow + mist + its glow map pulsing'])),
    [item('mv_alch_light', 'Hooking Slash', 'Light attack (move) - Tier I', 'doing',
          'Each light blow that lands coats the dead in acid (your pick, fast burn): a strong burn for 2 s, renewed by every hit, never stacked. The struck one wears Skyrim\'s own green poison effect with wisps (your pick, Skyrim\'s poison hit).',
          'Filmed close and far (sent Dec 8) - your Keep or Redo.',
          numbers=[['Acid burn', '12% of a zombie\'s health a second for 2 s at base (twice the fire burn), grown by the tier and your Arcana'], ['Renewed', 'each hit resets it to 2 s; no stacks']]),
     item('mv_alch_slash', 'Acid Slash', 'Light attack (move) - Tier II', 'doing',
          'Each light swing looses a slash of acid that flies 10 m and pierces a line (your picks), cutting every one of the dead it passes and leaving the acid burn on each.',
          'Made new to your spec: a thin hooked acid cut that leaves the blade, flies level and fast, leaves one unbroken acid streak behind it that fades in 0.3 s (your pick, Dec 9, in place of the green dots), and fades by 10 m. Your picks from the clips (Dec 9): A, the thin cut; the streak, Keep. Final.',
          numbers=[['Range', '10 m, through every one it passes'], ['Damage', 'a quarter of a zombie\'s health to each, plus the acid burn']]),
     item('mv_alch_special', 'Melt', 'Special (move) - Legendary', 'doing',
          'Every 25 kills, your next 5 hits melt the dead outright: they fall and run into a pool of green acid (your pick). A boss, a champion or a dragon takes a heavy wound instead.',
          'Filming it at Legendary for your Keep or Redo.',
          numbers=[['Charge', '25 kills with the sickle'], ['Melting hits', '5'], ['On a boss', '2 zombies\' worth of health - about 15% of a boss (your number), plus the acid burn']])],
    [item(f['id'], f['name'], 'Flask', 'todo', 'Thrown with an aim; bursts in its element where it lands.', 'Polished after the sickle and its moves (class by class).')
     for f in SAB['flasks']['items']],
    item('wl_mutagen', 'Flask Lock Pistol', "The Alchemist's wonder", 'todo',
         'Flask in, beam out: the beam and the bottle cycle every flask element\'s colour (your note).',
         'Remade from your reference after the flasks.', ref='wl_mutagen'),
    now=True)

SUMM = class_section('summoner', 'Summoner', '#b284ff',
    weapon_card('wl_summoner', 'Void Staff', 'Class weapon', 'Next class after the Alchemist: remade from your reference (one head, pieces attached).'),
    old_moves('summoner'), [],
    weapon_card('wl_soulcaller', "Soulcaller's Staff", "The Summoner's wonder", 'Remade from your reference with sharp, high-detail textures.'))
DEST = class_section('destruction', 'Battle-mage', '#ff8a46',
    weapon_card('wl_destruction', 'Carian Wand', 'Class weapon', 'Remade from your reference: high-detail wood, not crystal.'),
    old_moves('destruction'), [],
    weapon_card('wl_javelin', 'Wyrmspine Javelin', "The Battle-mage's wonder", 'Remade: the blade seated into the handle, high-detail textures.'))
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
         sections=[ALCH, SUMM, DEST, SPELL, BANE]),
    dict(id='p2', n=2, name='Armory, tiers, Tablet and Dragon Priests', now=False,
         about='The Echo Altar armory and the upgrade tiers, then the Tablet of Mysteries weapons and the ten Dragon Priest weapons.',
         sections=[ARMORY, TABLET, PRIESTS]),
    dict(id='p3', n=3, name='Spells, casting and impacts', now=False,
         about='Every spell its own ability, its casting animation and its impact - by class and ladder.',
         sections=SPELLS + [CASTING, IMPACTS]),
]

NOW = dict(
    doing='Installed for your test (build def9399): the six flask bottles made from your ElevenLabs pictures, held palm up, and the Herbalist\'s Sickle made from your ElevenLabs picture.',
    next=['Your test: the bottles in your hand and thrown at each tier, the sickle\'s look and its falling drips. Then screenshots and your Keep / Redo.', 'Then the six flasks\' effects filmed (2-3 Skyrim-effect candidates each) for your picks; the Flask Lock Pistol, the Alchemist\'s wonder, then the Summoner.'],
    latest=[
        '<b>The flask bottles from your pictures</b> (installed): each bottle\'s shape traced from your picture, its liquid your picture itself (the same from every side), the wires, Aetherium brass and medallion, Thu\'um\'s dragon plate and Draugr\'s knot pendant modelled. Your picture is Legendary; Base is dimmer. Held in your palm, palm up, fingers round the bottom.',
        '<b>The Herbalist\'s Sickle from your picture</b> (installed): cut on its outline in its own colours at 4K, the knotwork engravings and the three skulls raised, the drops on the edge, and drops that swell and fall from five points. Base glows green as pictured; Tier I adds the glow, Tier II the mist, Legendary the pulse.',
        '<b>Flask bottles approved</b> (round 3b): the old round flasks in new 4K textures, each filled with its own glowing, swirling liquid (its cloud, crystal, void, mist or runes floating in it), the glass lit where the liquid lies, one element effect off the cork (Dragonfire\'s burning wick), a wire coil on every neck, the neck 1.25x longer so the bottom shows in hand. Legendary keeps each colour. Held from your game until you see your ElevenLabs pictures.',
        '<b>ElevenLabs</b>: it makes pictures, not 3D models, so a picture you like becomes the reference I build from. Your picks: you run the six flask prompts yourself; for the other classes\' weapons, yes, when we get there.',
        '<b>Fixed: the sickle at your hip while drawn</b> (your "won\'t stay drawn"). Equipped while your hands were already out, it went onto its sheath and swung from there. Now it is put away and drawn again into your hand.',
        '<b>Fixed: the pulse past the tip</b> (your note). The Legendary pulse is now the blade\'s own glow swelling and easing. It cannot reach past the point.',
        '<b>The sickle\'s moves</b> (your picks): <b>Hooking Slash</b> at Tier I (kept, Dec 9), <b>Acid Slash</b> at Tier II (each light swing flies a piercing acid slash 10 m) and <b>Melt</b> at Legendary. The Acid Storm and the Reaping Spin are gone; its heavy is a plain blow.',
        'Filming: two crashes while filming Melt came from my filming script moving a zombie onto a fresh body. The script is fixed; Melt filmed cleanly after.',
        '<b>Spell mods removed</b> (your pick, all of them now): Apocalypse, Mysticism, Fulcimentum, Strange Runes, Deadly Spell Impacts, the Embers fire-magic add-on, Spell Sword, Spellsword and Dynamic Animation Casting are out of your game, in Data\\_to_delete\\spellmods_dec8. The classes\' borrowed spells are gone until ours are made. The game has not been started since - I check it starts cleanly next time I may run it.',
        '<b>All weapons next</b> (your word): each made the sickle\'s way and installed for you to test, with Keep / Redo and notes on its card. Their reference pictures are cleaned into flat side views on your PC first, after your Rocket League.',
        '<b>New way of making weapons (your picks, Dec 8):</b> the model is cut as one piece on your reference\'s exact outline, you approve it from a spinning turntable beside your reference, and only then does it go into the game. Its effect is made from Skyrim\'s own effects laid on the blade. Every class weapon will be made this way.',
        'The sickle\'s model: approved from its turntable and installed. The texture no longer stretches down its sides, and the drip at the tip is removed (your notes from the game).',
        '<b>Dismembering is removed entirely</b> (your pick, All of it): no limbs coming off, no bodies falling apart, no head bursts.',
        'No class weapon has an ultimate any more; each weapon\'s Special at Legendary is its top move.',
        'The Nights Survived counter stays hidden until your first night.',
        'Builds are quicker: a change to the plugin builds in about 8 minutes; fixes from one test round go into one build.',
        'Tiers end at <b>Legendary</b>: Base, I, II, Legendary. The Ascends are removed.',
    ])

STEPS = [
    dict(id='dec9_test', what='Test the new flask bottles and the sickle', how='Build def9399 is installed. Equip the Alchemist: hold each flask (palm up), throw it, and look at the sickle at each tier. Leave Keep / Redo and notes in the workshop, or tell me.'),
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
