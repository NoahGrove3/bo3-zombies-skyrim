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
BUILD = '7718554'          # (what's on his PC now)
UPDATED = 'Dec 8, 2026, 1 am'

SICKLE_REF = '/_blob/03389cd0589f13d8a9a8625bbc826d0d'
SICKLE_GAME = '/_blob/9b98743b711b2724b73720b8b28e6a9b'
SICKLE_MODEL = '/_blob/973269a34ab5ae6e89fffac7a24e0217'
SICKLE_ACID = '/_blob/351fc52755ba06da1af9205fd84ebfca'
SICKLE_VAPOR = '/_blob/36403d0289790a95c989849ad85148bd'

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
         "Made from your picture (Hunyuan3D-2, textured from the picture so it stays sharp): skull head, side spikes, wrapped grip, "
         "the green-glass edge that glows. The head and blade shine, the handle is matte. In your right hand; the other is free for flasks.",
         "Your Keep or Redo on its acid look (your pick, C vapor, remade as you asked). Its three moves are built below.",
         ref='wl_sickle', imgs=[[SICKLE_VAPOR, 'Its acid look, your pick: C vapor - the mist along the blade with acid particles, smaller at Legendary (in the game, Dec 8)'], [SICKLE_REF, 'Your reference'], [SICKLE_MODEL, 'Our model (right) beside your picture'], [SICKLE_GAME, 'In the game, Dec 7']],
         tiers=look_tiers('The glowing green edge only', ['A thin green acid mist along both edges, a few particles rising', 'The mist thicker, more particles', 'The fullest mist and particles - kept close to the blade'])),
    [item('mv_alch_light', 'Hooking Slash', 'Light attack (move) - Tier I', 'doing',
          'Each light blow that lands coats the dead in acid (your pick, fast burn): a strong burn for 2 s, renewed by every hit, never stacked. A small acid splash where it lands and a green film on the one it eats.',
          'Filming it at Tier I, II and Legendary for your Keep or Redo.',
          numbers=[['Acid burn', '12% of a zombie\'s health a second for 2 s at base (twice the fire burn), grown by the tier and your Arcana'], ['Renewed', 'each hit resets it to 2 s; no stacks']]),
     item('mv_alch_heavy', 'Reaping Spin', 'Heavy attack (move) - Tier II', 'doing',
          'The sickle swept round you: acid splashes out in a ring as the blade passes, and every one of the dead within 4 m is splashed (your pick).',
          'Filming it at Tier II and Legendary for your Keep or Redo.',
          numbers=[['Reach', '4 m all round you'], ['Damage', '50% of a zombie\'s health (your number), plus the acid burn'], ['Stagger', 'a light knock']]),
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
    doing='Fixing the sickle\'s moves after the test clips: the acid splash remade as fine droplets (three looks), and finding why real swings didn\'t set off the moves.',
    next=['Link your PC (open this chat in the desktop app) so I can test real swings and film the three droplet looks for your pick.', 'Then the moves filmed again at each tier, close and far.', 'Then the six flasks, then the Flask Lock Pistol.'],
    latest=[
        'No class weapon has an ultimate any more (your word): the kill meter, its bar and the four ultimates are gone; each weapon\'s Special at Legendary is its top move. The sickle\'s acid mist now fades from the blade to nothing - no hard edges.',
        'The sickle\'s moves (your picks): <b>Hooking Slash</b> at Tier I (acid fast burn, 2 s, renewed each hit), <b>Reaping Spin</b> at Tier II (a 4 m ring of acid splash), <b>Melt</b> at Legendary (every 25 kills, your next 5 hits melt the dead).',
        'The sickle\'s acid look: <b>C vapor</b> (your pick) - a green acid mist along the blade\'s edges with particles rising off it, growing from Tier I, smaller at Legendary than first shown.',
        'The Alchemist\'s weapon is now the <b>Herbalist\'s Sickle</b>, made from your picture - one-handed, war axe swings. The Shadowflame Scythe is gone.',
        'Weapon models are made from your reference with Hunyuan3D-2 on your PC and textured straight from your picture, so they stay sharp. Blades shine; handles and designs are matte.',
        'Tiers end at <b>Legendary</b>: Base, I, II, Legendary. The Ascends are removed.',
        'The character creator opens with the camera level (it pointed at the sky).',
        'DLSS and frame generation off (Skyrim\'s TAA instead) - no more after-images of the quests and compass. 503 of your 4K+ textures shrunk to 2K.',
    ])

STEPS = [
    dict(id='dec8_sickle', what='Try the sickle\'s moves and its softer mist', how='Build 7718554 is installed. Alchemist, sickle drawn: light hits (acid burn), heavy at Tier II (the 4 m acid spin), and at Legendary 25 kills charge Melt. Note what you see on each card.'),
    dict(id='dec7_acid', what='Keep or Redo the sickle\'s acid look', how='Phase 1 > Alchemist > Herbalist\'s Sickle: your pick (C vapor) remade along the blade with particles, smaller at Legendary.'),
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
