"""Form IDs for CurseOfAlduin.esp. Frozen in data/form_ids.json (saves refer to them); new rows get the next free id."""
ELEMENTS = ['fire', 'frost', 'shock', 'poison', 'disease', 'sun', 'blood', 'arcane']
import json, pathlib
ROOT = pathlib.Path(__file__).parent.parent
IDFILE = ROOT / 'data' / 'form_ids.json'
# (Noah: "each sword should have an elemental animation that changes and grows ... tiers 1-3") the class swords' looks: the
# Alchemist's shadowflame, Destruction's Carian blue, the Summoner's white light, the Spellsword's by the spell in its other
# hand, the Dragon Slayer's gold dragonfire
CLASS_ARMOUR = ('summoner', 'destruction', 'alchemist', 'spellsword')   # (Noah: every class in the Black Mage set, its accents its own colour)
CLASS_PIECES = ('robes', 'hood', 'wraps', 'boots')
# (Noah, 2026-11-21: the class sets on Skyrim's own armour, refitted - tools/armoursets.py) each class's three pieces, body first,
# each with an addon per tier (Base, I, II, III)
CLASS_SET = {'summoner': ('robes', 'hood', 'boots'), 'destruction': ('robes', 'hood', 'boots'),
             'alchemist': ('cuirass', 'gauntlets', 'boots'), 'spellsword': ('cuirass', 'gauntlets', 'boots')}
CLASS_ARMAS = ('01413D', '014141', '014142', '014C0A', '018766', '018767', '014140')
BLADE_VIZ = ('alch', 'carian', 'radiant', 'ss_none', 'ss_fire', 'ss_frost', 'ss_shock', 'ss_sun', 'ss_blood', 'slayer')
# (Noah: "the 10 priest drop weapons ... all players receive the weapon") each city's Dragon Priest drops his weapon
# (docs/DRAGON_PRIEST_WEAPONS.md; models: tools/priestweapons.py, tools/priestbows.py): town -> key, name, model, kind,
# damage, its line in the inventory
PRIEST_WEAPONS = {
    # (Noah: "I want to remove bows ... out of the loot pool" - "New melee weapons") Vahlok's Keyhammer: the Stendarr warhammer
    # (Noah, after the Royal Guard's was unseen in the hands: "H3"; armor_replacer, read from the install); Vokun's Nightcaller's Scythe: Battle Scythe's Daedric scythe
    # (Noah, Dec 7: "I want to make this weapon a one handed hammer") a one-handed hammer now: its model shrunk to a hand's size
    'Riverwood': ('vahlok', "Jailor's Keyhammer", 'vahlok_keyhammer', 'mace', 30, "Vahlok's one-handed hammer. Hits shackle the dead in place. Heavy: chains drag up to 6 more of the dead within 6 m to the one you struck."),
    'Whiterun': ('nahkriin', 'Mistblade', 'nahkriin_mistblade', 'sword', 26, "Nahkriin's sword. Hits blind the dead: they slow and hit weaker. Heavy: a fog where they wander lost."),
    'Solitude': ('volsung', 'Windcutter', 'volsung_windcutter', 'sword', 26, "Volsung's sword. Light: a gust that staggers the dead 8 m ahead. Heavy: three blades of wind down a 12 m line that knock the dead down."),
    'Windhelm': ('zahkriisos', 'Glacier Greatsword', 'zahkriisos_greatsword', 'greatsword', 38, "Zahkriisos's greatsword. Hits freeze the dead until they die. Heavy: shatters every frozen one around you."),
    'Markarth': ('otar', 'Storm Blade', 'otar_stormblade', 'sword', 26, "Otar's sword. Hits chain lightning to 2 more of the dead. Heavy: lightning arcs to all around you."),
    'Riften': ('rahgot', 'Sacrifice Knife', 'rahgot_dagger', 'dagger', 20, "Rahgot's dagger. Hits poison, spreading to the next of the dead. Heavy: every poisoned one bursts."),
    'Falkreath': ('krosis', 'Grief Blade', 'krosis_griefblade', 'sword', 26, "Krosis's sword. Hits heal you 1%. Heavy: a wail that weakens the dead around you."),
    'Morthal': ('hevnoraak', 'Sealbreaker', 'hevnoraak_sealbreaker', 'battleaxe', 40, "Hevnoraak's battleaxe. Hits shatter armour. Heavy: a shockwave that staggers all around you."),
    'Dawnstar': ('vokun', "Nightcaller's Scythe", 'CurseOfAlduin\\reapers\\daedric.nif', 'scythe', 40, "Vokun's scythe. Hits put the dead to sleep. Heavy: a nightmare fog that slows them."),
    'Winterhold': ('morokei', 'Arcane Maul', 'morokei_maul', 'warhammer', 42, "Morokei's warhammer. Hits burst with magic. Heavy: a magicka shockwave that refills your magicka."),
}
# (Noah: "the mod that gives weapons effect animations ... properly assign each one for every weapon in our mod") Visual Animated
# Enchants' looks: each colour our own look-only enchantment (its shader and art taken at load from the mod's effect: src/Classes.cpp
# VaeWeapons), the mod's effect it copies; and every melee weapon's colour (Noah: Mistblade white, Sealbreaker green)
VAE_COL = {'white': 0x00438D, 'blue': 0x000D71, 'iceblue': 0x000D74, 'orange': 0x000D73, 'red': 0x000D70, 'green': 0x000D72, 'poison': 0x002892,
           'drainmagicka': 0x00288C, 'purple': 0x000D75, 'moon': 0x00438D, 'fear': 0x00288F, 'molag': 0x00BA3F, 'gold': 0x00184E}
VAE_WEAP = {'priest_nahkriin': 'white', 'priest_volsung': 'blue', 'priest_zahkriisos': 'iceblue', 'priest_otar': 'blue', 'priest_rahgot': 'poison',
            'priest_krosis': 'red', 'priest_hevnoraak': 'green', 'priest_morokei': 'drainmagicka', 'priest_vahlok': 'white', 'priest_vokun': 'purple',
            'tab_stormtalons': 'blue', 'tab_gravebell': 'white', 'tab_talons': 'red', 'tab_riverstone': 'green', 'tab_wyrmspine': 'fear',
            'tab_lanternwick': 'iceblue', 'tab_cinderclaws': 'orange', 'tab_eclipse': 'gold+iceblue', 'tab_frostmourn': 'iceblue', 'tab_silverscythe': 'moon',
            'tab_bonereaper': 'white', 'tab_wyrmtooth': 'orange', 'tab_bloodmoon': 'red', 'fang': 'orange'}
PRIEST_FIRST = {}   # (a first-person model of its own)
# (Noah, Dec 9, 23:16-23:47: the Alchemist's flasks replaced by six ingredient hand spells - his picks) key, name, card, cast (1 a tap,
# 2 held), magicka (a tap's, or a second's held), element (tools/classpool.py), the casting hand's art (Skyrim's own), the stream a
# held one pours (Skyrim's own spray, flown as Flames' is), cities freed to unlock (-1 the start)
# (Noah, Dec 18, 18:20-18:50: the Alchemist "a melee support class ... like a rogue" - the six spells' places, slot for slot (keys, form ids,
# the saves' places and the cities that open them kept), are now six blade poisons cast onto the sickle; src/AlchSpells.inl CoatSickle)
ALCH_SPELLS = [
    ('nightshade', 'Bleed', 'Coat your sickle for 60 s in place of its acid. Each blow bleeds them: 7% of one of the dead a second for 5 s. Light: Blood Crescent. Heavy: Open Veins. Legendary: a bleeding one that dies sprays blood that bleeds those near.', 1, 30, 'blood',
     'magic\\illusionmassredhandeffects.nif', '', -1),
    ('firesalts', 'Weakness', 'Coat your sickle for 60 s in place of its acid. Weakened: they take 35% more damage for 5 s. Light: Blight Flies. Heavy: Rot Cloud. Legendary: blows on the weakened land as crits (half again as hard).', 1, 30, 'poison',
     'magic\\absorbgreenhandfx01.nif', '', 2),
    ('frostsalts', 'Fire Oil', 'Coat your sickle for 60 s in place of its acid. Each blow sets them alight: burning for 4 s. Light: Oil Splash. Heavy: Ring of Fire. Legendary: a blow leaves a burning patch at their feet for 3 s.', 1, 30, 'fire',
     'magic\\fireball01handeffects.nif', '', 4),
    ('voidsalts', 'Drain', 'Coat your sickle for 60 s in place of its acid. Each blow drains them and heals you 2% of your health. Light: Leech Lash. Heavy: Blood Feast. Legendary: healing past full becomes a ward for 5 s.', 1, 30, 'blood',
     'magic\\absorbredhandfx01.nif', '', 6),
    ('deathbell', 'Paralysis', 'Coat your sickle for 60 s in place of its acid. A blow paralyses them for 1.5 s (once every 6 s each). Light: Stinger. Heavy: Lockdown. Legendary: those near the struck are paralysed too.', 1, 30, 'frost',
     'magic\\paralyzefxhand01.nif', '', 8),
    ('vampiredust', 'Frenzy', 'Coat your sickle for 60 s in place of its acid. A blow sends them into a frenzy for 6 s, attacking their own (once every 6 s each). Light: Mad Spore. Heavy: Riot. Legendary: the frenzied explode when killed.', 1, 30, 'corrosion',
     'magic\\illusionnegfxhand01.nif', '', 9),
]

# (Noah, Dec 11, 00:19-00:40: the Battle-mage's six - his picks "Fire Frost Shock Arcane Sun Void", "Mixed, each its own", "Set A",
# Legendary "Bigger + a new effect" ("These"), "Skyrim's own spell art", the old ladders "Replace them all", dual-cast "Yes, like the
# Alchemist", unlocks "As listed") as ALCH_SPELLS: key, name, card, cast (1 tap, 2 held), magicka, element, hand art, stream, cities
# (Noah, Dec 11: Deathbell's hand his pick "Dark poison wisps" - Skyrim's reanimate wisps, the soul-trap orb gone)
# (Noah, Dec 11: each its own hand art - Fireball, Ice Lance and Void Rift no longer share the Alchemist's)
# (Noah, Dec 22, 18:57: "a calmer orb of energy or elements around and in the hands") every hand art ours: tools/magehands.py
DEST_SPELLS = [
    ('fireball', 'Fireball', 'Hurl a ball of fire that bursts 3 m round where it strikes. Burning: fire damage for 4 s. Legendary: leaves a burning patch for 3 s.', 1, 30, 'fire',
     'CurseOfAlduin\\fx\\hand_fire.nif', '', -1),   # (Noah, Dec 21, 20:52: "use the Skyrim spells for that" - Fireball's own hand. Before: Dec 15, Fire Storm's art "sits at my wrist" - its flames run up the forearm: our own fire held in the palm, real Skyrim flames and embers - tools/fxlib.py)
    ('icelance', 'Ice Lance', 'Throw a lance of ice that pierces a line of the dead. Slowed for 10 s. Legendary: one already slowed freezes solid 2 s; the next hit shatters it.', 1, 26, 'frost',
     'CurseOfAlduin\\fx\\hand_frost.nif', '', 2),
    ('chainlightning', 'Chain Lightning', 'Hold to pour lightning into the dead ahead, arcing on to two more (four at Legendary). Shocked while it holds.', 2, 16, 'shock',
     'CurseOfAlduin\\fx\\hand_shock.nif', '', 4),
    ('arcanemissiles', 'Arcane Missiles', 'Loose three missiles of arcane magicka that seek out the nearest of the dead. Legendary: five, and each kill gives a little magicka back.', 1, 24, 'arcane',
     'CurseOfAlduin\\fx\\hand_arcane.nif', '', 6),
    ('sunbeam', 'Sunbeam', 'Hold to pour a beam of sunlight through the dead ahead. Legendary: it scorches the ground where it ends.', 2, 18, 'sun',
     'CurseOfAlduin\\fx\\hand_sun.nif', '', 8),
    ('voidrift', 'Void Rift', 'Open a rift of the void where you aim; it drags the dead within 4 m in for 3 s, then implodes. Legendary: twice as big, holding them 5 s.', 1, 40, 'arcane',
     'CurseOfAlduin\\fx\\hand_void.nif', '', 9),
]


# (Noah, Dec 15: "add the 6 new spell sword touch spells" - his Dec 11 picks: Fire, Frost, Shock, Sun, Arcane and Wind (Gale Touch: hurls
# the struck back), "Tap for a palm strike" (a 2 m burst from the palm), imbue "Automatic while held" (a touch spell in one hand, a weapon
# in the other: its element on each of the blade's hits), "Imbue gets stronger too") as DEST_SPELLS: key, name, card, cast, magicka,
# element, hand art, stream, cities freed to unlock
# (Dec 15, his pick "Library + real spells") missiles the game itself flies - their look real particle systems (tools/fxlib.py) - so
# every co-op player sees them; harmless in themselves (our code does the harm): key -> (model, speed, range)
VIS_MISSILES = {'baneslash': ('CurseOfAlduin\\fx\\bane_emberslash.nif', 2600.0, 600.0)}
# (Dec 18, 18:20, his: "the casting hand, when held on the palm animations, need to look like Skyrim magic, like the other spells" - the
# touches' hands back on Skyrim's own hand art; tools/touchfx.py's <elem>_hand.nif not used)
# (Dec 22, Noah: "I want to make the greatsword class a dark magic user with 6 different dark magic shouts") the Doomcaller's six shouts in the
# touches' places (their record ids kept, so the keys are too): lesser powers on the shout button, their cooldowns ours (src/DoomShouts.inl)
SWORD_SPELLS = [
    ('flame', 'Creeping Dark', 'Black stone thorns tear up through the ground in a line 8 m ahead (14 m at Legendary): half a zombie\'s health to each they catch, all of it at Legendary. 15 s, down to 10. Legendary - Impaled: whatever survives is pinned on them for 3 s.', 1, 0, 'dark', 'effects\\fxemptyobject.nif', '', -1),
    ('frost', 'Black Wings', 'Wings of black feathers carry you 8 m straight through the dead (12 m at Legendary). Nothing can hurt you on the way; each one passed loses 40% of a zombie\'s health, 80% at Legendary. 12 s, down to 8. Legendary - Second flight: fly again within 3 s.', 1, 0, 'dark', 'effects\\fxemptyobject.nif', '', 2),
    ('shock', 'Raven Storm', 'Five black ravens (ten at Legendary) each dive at a zombie of their own: half its health, all of it at Legendary. 20 s, down to 14. Legendary - The flock returns: a raven that kills dives at one more.', 1, 0, 'dark', 'effects\\fxemptyobject.nif', '', 4),
    ('sun', 'Nightfall', 'You turn to shadow for 5 s (8 at Legendary) and the dead lose you, until you strike. 40 s, down to 28. Legendary - From the dark: that first hit strikes four times as hard.', 1, 0, 'dark', 'effects\\fxemptyobject.nif', '', 6),
    ('arcane', 'Maw', 'A mouth of stone and fangs opens in the ground where you look, 3 m wide (5 at Legendary). It drags the dead in for 4 s and swallows 4 whole (8 at Legendary); bosses lose a tenth of their health, a fifth at Legendary. 45 s, down to 32. Legendary - Still hungry: it closes in a blast, half a zombie\'s health within 6 m.', 1, 0, 'dark', 'effects\\fxemptyobject.nif', '', 8),
    ('gale', 'Shadow Twin', 'Your whole shadow stands up beside you for 10 s (15 at Legendary) and copies every swing you make at half your hit. 60 s, down to 42. Legendary - Twin\'s voice: it repeats your next shout.', 1, 0, 'dark', 'effects\\fxemptyobject.nif', '', 9),
]

# (Noah, Dec 15: "add ... the necromancer's 6 undead summons" - his Dec 13 picks: Spectral wolves, Draugr, Ghost warrior, Wrathman,
# Bonelord, Dragon Priest; Dec 11: tiers "Both" (a stronger form each tier, a second one at Legendary), "Times 60s and max summon slots is
# 4 or 8 if the summons are legendary", unlocks like the others) key, name, card, magicka, the creature each tier stands on (Skyrim's own
# - the Bonelord is Mihail's Bone Colossus, called up in code), cities freed to unlock
NECRO_SUMMONS = [
    ('wolves', 'Spectral Wolves', 'Call a spectral wolf from the dark for 60 s. Each tier a stronger one. Legendary: two come.', 40, [0x000640B5] * 4, -1),
    ('draugr', 'Raise Draugr', 'Raise a draugr from its tomb for 60 s: a wight, then a deathlord, then a death overlord. Legendary: two rise.', 60, [0x0003B549, 0x0003B549, 0x0004247E, 0x0004247F], 2),
    ('ghost', 'Ghost Warrior', 'Call a ghost warrior of old for 60 s. Each tier a stronger one. Legendary: two come.', 60, [0x000DE517, 0x000DE519, 0x000CD643, 0x000CD643], 4),
    ('wrathman', 'Wrathman', 'Call a Wrathman out of the Soul Cairn for 60 s. Each tier stronger. Legendary: two come.', 80, [0x020045B4] * 4, 6),
    ('bonelord', 'Bonelord', 'Raise the Bonelord, a colossus of bone wreathed in violet fire. One at a time. Each tier stronger.', 120, [0] * 4, 8),
    ('dragonpriest', 'Dragon Priest', 'Call a Dragon Priest out of its barrow for 60 s. Each tier stronger. Legendary: two come.', 120, [0x0010FC15] * 4, 9),
]
# (Dec 15: each summon out lends you a small gift of its kind - the Necromancer's signature, Bound Pact) ability per kind: actor value
# index, magnitude
PACT = {'wolves': (30, 10.0), 'draugr': (39, 60.0), 'ghost': (25, 50.0), 'wrathman': (33, 10.0), 'bonelord': (24, 50.0), 'dragonpriest': (44, 15.0)}


def sheets():
    return {json.load(open(p))['sheet']: json.load(open(p)) for p in sorted((ROOT / 'sheets').glob('*.json'))}
def assign(S=None, write=False):
    S = S or sheets()
    store = json.load(open(IDFILE)) if IDFILE.exists() else {"about": "", "ids": {}}
    frozen = {k: int(v, 16) for k, v in store['ids'].items()}
    # (a light plugin holds ids 0x800-0xFFF only: new rows take the free ids there first - ids of records never written are
    # parked from 0x2000 up, out of the way) (Nov 27: 0x800-0xFFF full - the plugin's header is 1.71, so Skyrim 1.6.1130 and
    # later read its light records from 0x000 too: the next ones from 0x400)
    free = sorted(set(range(0x800, 0x1000)) - set(frozen.values())) + sorted(set(range(0x400, 0x800)) - set(frozen.values()))
    nxt = max([v for v in frozen.values() if v < 0x2000], default=0x7FF) + 1
    ids = {}
    wanted = [('MGEF', p['id']) for p in S['perks']['rows']] + [('ACTI', o['id']) for o in S['objects']['rows']] + \
             [('WEAP', w['id']) for w in S['weapons']['rows']] + [('ALCH', p['id']) for p in S['perks']['rows']] + \
             [('SNDR', s['id']) for s in S['sounds']['rows'] if s['plugin'] == PLUGIN] + \
             list(dressing(S)[0].keys()) + \
             [(k, c['id']) for c in S['creatures']['rows'] for k in ('ARMA', 'ARMO', 'NPC_')] + [('ARMA', 'eyes_' + c['id']) for c in S['creatures']['rows']] + [('WEAP', 'reaper_scythe'), ('WEAP', 'wyrm_claws'), ('WEAP', 'shadow_claws'), ('WEAP', 'zombie_claws')] + \
             [(k, 'bullet_' + p['id']) for p in S['projectiles']['rows'] for k in ('PROJ', 'MGEF', 'SPEL')] + [('LIGH', 'muzzle'), ('PROJ', 'castflame'), ('MGEF', 'wandcast'), ('MGEF', 'conjurerbolt'), ('FACT', 'undead')] + \
             [('ENCH', w['id']) for w in S['weapons']['rows'] if w.get('kind') == 'wand'] + \
             [(k, 'hand_' + w['id']) for w in S['weapons']['rows'] if w.get('kind') in ('tome', 'wonder') for k in ('SPEL', 'MGEF')] + \
             [(k, 'arrow_' + w['id']) for w in S['weapons']['rows'] if w.get('kind') == 'bow' for k in ('AMMO', 'PROJ')] + \
             [(k, 'shout_' + h['id'] + '_' + str(n)) for h in S['shouts']['rows'] for n in range(3) for k in ('WOOP', 'SPEL')] + [('SHOU', h['id']) for h in S['shouts']['rows']] + [('MGEF', 'shoutcast')] + [('GLOB', 'curse_' + c['town']) for c in S['curse']['cities']] + [('GLOB', 'cursedraw_' + c['town']) for c in S['curse']['cities']] + [('GLOB', 'curse_pool')] + [('GLOB', 'curse_intro'), ('GLOB', 'stand_layout'), ('BOOK', 'dirge'), ('BOOK', 'guide')] + \
             [('VTYP', 'silent'), ('MUST', 'boss'), ('MUSC', 'boss'), ('MUST', 'freed'), ('MUSC', 'freed'), ('MUST', 'intro'), ('MUSC', 'intro'), ('FSTS', 'silent'), ('STAT', 'ls_shrine'), ('STAT', 'ls_book')] + [('LSCR', f'ls_{i}') for i in range(16)] + \
             [(k, f"fx_{r['id']}_{n}") for r in S['spellcraft']['rows'] for k, n in (('ARTO', 'hand'), ('STAT', 'orb'), ('LIGH', 'light'))] + [('ARTO', 'fx_' + n) for n in ('iceshell', 'roots', 'burn', 'poison', 'portal', 'portal_big')] + [('QUST', 'mcm')] + [('QUST', 'rites_' + c['town']) for c in S['curse']['cities']] + \
             [(k, f'updraft_{n}') for n in range(3) for k in ('WOOP', 'SPEL')] + [('SHOU', 'updraft')] + [(k, f'dance_{n}') for n in range(3) for k in ('WOOP', 'SPEL')] + [('SHOU', 'dance'), ('SNDR', 'dance_song')] + \
             [(k, f"{n}_{b['id']}") for b in S.get('bows', {}).get('rows', []) for k, n in (('WEAP', 'bow'), ('AMMO', 'bowarrow'), ('PROJ', 'bowarrow'))] + \
             echo_ids(S) + \
             [('GLOB', 'egg_' + e['id']) for e in S.get('eggs', {}).get('rows', [])] + [('GLOB', 'egg_' + e['id'] + '_town') for e in S.get('eggs', {}).get('rows', [])] + [('GLOB', 'egg_gifts'), ('GLOB', 'altar_seen')] + [('GLOB', f'talk_heard_{i}') for i in range(6)] + [ ('GLOB', 'test_kit'), ('GLOB', 'ritual_souls'), ('GLOB', 'ritual_stand')] + [('MGEF', 'altarbeam'), ('SPEL', 'altarbeam')] + \
             [('PERK', f'summon_cap_{n}') for n in (2, 3, 4, 5, 6, 7, 8)] + [('MGEF', 'tomecast'), ('SPEL', 'wonder_tome')] + \
             [('WEAP', 'vortex'), ('AMMO', 'vortexarrow'), ('PROJ', 'vortexarrow'), ('ACTI', 'vortexfx'), ('ACTI', 'purplefire'), ('WEAP', 'slayer'), ('PROJ', 'throwdagger'), ('MGEF', 'throwdagger'), ('SPEL', 'throwdagger'), ('MGEF', 'throwdaggers'), ('SPEL', 'throwdaggers')] + [('EFSH', 'bowskin_' + e) for e in ('fire', 'frost', 'shock', 'wind', 'sun', 'blood', 'void')] + [('ACTI', 'burst_' + e) for e in ('fire', 'frost', 'shock', 'wind', 'sun', 'blood', 'void', 'poison', 'gold')] + [(k, 'flask_' + e) for e in ('fire', 'frost', 'shock', 'poison', 'sun', 'blood', 'philosopher') for k in ('PROJ', 'MGEF', 'SPEL')] + [('SPEL', 'throw_' + e) for e in ('fire', 'frost', 'shock', 'poison', 'sun', 'blood', 'philosopher')] + [('MGEF', 'flaskcast'), ('WEAP', 'alchknife'), ('SPEL', 'bonehorn')] + [('ALCH', 'flaskitem_' + e) for e in ('fire', 'frost', 'shock', 'poison', 'sun', 'blood', 'philosopher')] + [('EFSH', f'armglow_{c}_{t}') for c in range(4) for t in (1, 2, 3, 4, 5, 6)] + [('WEAP', 'flaskweap_' + e) for e in ('fire', 'frost', 'shock', 'poison', 'sun', 'blood', 'philosopher')] + [('BOOK', 'guide_' + c) for c in ('summoner', 'destruction', 'ranger', 'spellsword')] + [('PERK', 'steady'), ('CONT', 'classchest')] + [('MUST', 'night'), ('MUSC', 'night')] + [('WEAP', 'xbow_' + e) for e in ('fire', 'frost', 'shock')] + [('LIGH', 'lantern')] + [('WEAP', 'riftblade'), ('MGEF', 'reanimatebolt')] + [(k, f'rift{w}{n}') for n in (1, 2, 3) for k, w in (('EFSH', 'shader'), ('MGEF', 'fire'), ('ENCH', 'fire'))] + [('SPEL', f'reanimate_{n}') for n in (1, 2, 3)] + \
             [('WEAP', 'madness'), ('STAT', 'madness_1st'), ('ARMO', 'lantern'), ('ARMA', 'lantern'), ('MGEF', 'lanternlight'), ('SPEL', 'lanternlight')] + [(k, f'mad{w}{n}') for n in (1, 2, 3) for k, w in (('EFSH', 'shader'), ('MGEF', 'glow'), ('ENCH', 'glow'))] + [(k, 'tb_' + v) for v in ('mangled', 'foul', 'putrid', 'malignant', 'relentless', 'dread_putrid') for k in ('NPC_', 'ARMO', 'ARMA')] + [('MGEF', 'set_swift'), ('SPEL', 'set_swift')] + \
             [(k, f'cm_{c}_{a}') for c in CLASS_ARMOUR for a in CLASS_ARMAS for k in ('ARMA',)] + [('ARMO', f'cm_{c}_{pc}') for c in CLASS_ARMOUR for pc in CLASS_PIECES] + [('WEAP', 'carianblade')] + [(k, f'bv_{b}_{t}') for b in BLADE_VIZ for t in (1, 2, 3) for k in ('EFSH', 'MGEF', 'ENCH')] + [('EFSH', 'shadowburn'), ('EFSH', 'acidburn'), ('EFSH', 'goldburn')] + [('ARTO', f'acidsizzle_{k}{b}') for k in (1, 2, 3) for b in ('', '_big')] + [(k, f'vw_{b}') for b in BLADE_VIZ for k in ('LIGH', 'ARTO', 'MGEF', 'SPEL')] + [('EFSH', 'hallghost'), ('EFSH', 'spectral'), ('EFSH', 'soulpurple'), ('EFSH', 'tabletgreen'), ('EFSH', 'tabletgold'), ('EFSH', 'noglow'), ('KYWD', 'scythe'), ('MGEF', 'soulcall'), ('ENCH', 'soulcaller'), ('WEAP', 'soulcaller')] + [(k, 'vae_' + c) for c in VAE_COL for k in ('MGEF', 'ENCH')] + [('ENCH', 'vae_' + c.replace('+', '_')) for c in sorted(set(VAE_WEAP.values())) if '+' in c]   # (Noah: the four crystal swords and the Dragon Slayer - their tier looks)
    wanted += [(k, 'conj_' + c[0]) for c in CONJURE for k in ('NPC_', 'MGEF', 'SPEL')]   # (Phase 2: the Summoner's conjurations, our own)
    wanted += [('ARMA', 'underwear'), ('ARMO', 'underwear')]   # (Phase 2: our own underwear, tools/underwear.py)
    wanted += [('ARMO', f'ca_{c}_{p}') for c in CLASS_ARMOUR for p in CLASS_SET[c]] + [('ARMA', f'ca_{c}_{p}_t{t}') for c in CLASS_ARMOUR for p in CLASS_SET[c] for t in range(4)]   # (the class sets, tools/armoursets.py)
    wanted += [(k, 'alch_' + a[0]) for a in ALCH_SPELLS for k in ('MGEF', 'SPEL', 'ARTO')] + [('ARTO', 'alch_ward')] + [('PROJ', 'alchstream_' + a[0]) for a in ALCH_SPELLS if a[3] == 2]   # (Dec 9: the Alchemist's six spells)
    wanted += [(k, 'dest_' + a[0]) for a in DEST_SPELLS for k in ('MGEF', 'SPEL', 'ARTO')]   # (Dec 11: the Battle-mage's six spells)
    wanted += [(k, 'sword_' + a[0]) for a in SWORD_SPELLS for k in ('MGEF', 'SPEL', 'ARTO')]   # (Dec 15: the Spellsword's six touches)
    wanted += [(k, 'necro_' + a[0]) for a in NECRO_SUMMONS for k in ('MGEF', 'SPEL')] + [('ARTO', 'necro_hand')]   # (Dec 15: the six undead)
    wanted += [('NPC_', f'necro_{a[0]}_{t}') for a in NECRO_SUMMONS if a[4][0] for t in range(4)]
    wanted += [(k, 'vis_' + v) for v in VIS_MISSILES for k in ('PROJ', 'MGEF', 'SPEL')] + [('PROJ', 'beam_catalyst'), ('PROJ', 'beam_arcane')]   # (Dec 15, "Library + real spells": seen by every player)
    wanted += [(k, 'pact_' + a) for a in PACT for k in ('MGEF', 'SPEL')]   # (Dec 15: Bound Pact's gifts)
    wanted += [('EFSH', 'shaderim')]   # (Dec 22: a living shadow's cold outline)
    wanted += [('PROJ', 'castbolt'), ('PROJ', 'castheld')]   # (Dec 11, 12:07: the tap spells' modelless aimed carrier - the throw animation)
    wanted += [('PROJ', 'sunbeam_beam')]
    wanted += [('EFSH', 'deathmark')]   # (Dec 13: the Necromancer's Death Mark, a thin dark-violet film)   # (Dec 12, his pick: the Sunbeam pours Auriel's sun beam)
    wanted += [('KYWD', f'tier{t}') for t in range(4)]   # (Dec 14, B9: a weapon's tier, for its inventory icon - src/Kit.cpp Look)
    wanted += [('WEAP', 'javelin')]   # (Noah, 2026-11-21: Destruction's wonder, the Spectral Javelin - tools/wyrmspine.py)
    wanted += [('GLOB', 'main_egg'), ('GLOB', 'main_dials'), ('GLOB', 'main_seed')]
    wanted += [('GLOB', 'main_lore')] + [('BOOK', r['id']) for r in S['lore']['rows']]   # (Dec 19: the 12 lore shards)   # (Dec 19: the main story egg, src/CurseMain.inl)
    wanted += [('MGEF', 'testerkit'), ('SPEL', 'testerkit')]   # (Noah, 2026-11-26: the Tester's Kit - a power, only with CurseOfAlduin_Test.ini)
    # (Noah, Nov 29: every spell its own animated model in the Magic menu, tools/spellmenu.py - one per ladder and rung; the Grasp of
    # Apocrypha's book in Green Mist, and that mist on the casting hand)
    wanted += [('STAT', f"sm_{r['ladder']}_{r['rung']}") for r in S['coffer_spells']['rows']] + [('STAT', 'sm_apocrypha'), ('STAT', 'sm_testerkit'), ('ARTO', 'apoc_hand')]
    wanted += [('STAT', 'inv_loreshard')]   # (Dec 24: what the inventory shows for a lore shard - the shard, not a book)
    # (Dec 25, his Keep: "I like it approved") each book and altar page as itself over its card (tools/itembake.py)
    wanted += [('STAT', 'inv_dirge'), ('STAT', 'inv_guide')] + [('STAT', 'inv_guide_' + r['id']) for r in S['guides']['rows']] + [('STAT', 'inv_page_' + c['town']) for c in S['curse']['cities']]
    for kind, key in wanted:
        k = f'{kind}:{key}'
        if k not in frozen:
            if free: frozen[k] = free.pop(0)
            else: frozen[k] = nxt; nxt += 1
        ids[(kind, key)] = frozen[k]
    if write:
        store['ids'] = {k: hex(v) for k, v in frozen.items()}
        IDFILE.write_text(json.dumps(store, indent=1))
    return ids, nxt
PLUGIN = 'CurseOfAlduin.esp'
def echo_ids(S):
    """Stage 2 (sheet: echo): the cities' pages, the hunt's globals, the Reliquary's doors, pedestals, room and lights"""
    E = S.get('echo')
    if not E:
        return []
    ids = [('BOOK', 'page_' + c['town']) for c in S['curse']['cities']] + [('GLOB', 'echo_' + k) for k in ('pages', 'parts', 'forged', 'held', 'words')]
    ids += [('GLOB', 'echo_kill_' + p['id']) for p in E['parts'] if p['how'] == 'kill']
    ids += [('ACTI', 'rel_door_in'), ('ACTI', 'rel_door_out')] + [('ACTI', 'rel_ped_' + w['id']) for w in E['wonders']]
    ids += [('STAT', 'rel_room'), ('STAT', 'rel_relic'), ('STAT', 'rel_brazier'), ('STAT', 'rel_banner'), ('ACTI', 'rel_portal')] + [('STAT', 'rel_gem_' + w['id']) for w in E['wonders']]
    ids += [('LIGH', 'rel_blue'), ('LIGH', 'rel_warm'), ('LIGH', 'rel_relic'), ('LIGH', 'tablet_lamp'), ('ARTO', 'armaura')]
    ids += [('LIGH', 'fx_arcane'), ('LIGH', 'fx_void'), ('LIGH', 'fx_ghost')] + [('LIGH', 'fx_' + k) for k in ('fire', 'frost', 'shock', 'sun', 'curse', 'blood')]   # (Dec 21: the light an effect throws on what's near - src/MageFx.inl)
    # Stage 5: the Hall of the Awakened (the Reliquary once the curse is broken) and Alduin's Fang
    ids += [('ACTI', 'hall_' + k) for k in ('fang', 'robes', 'skull', 'endless', 'throne')]
    ids += [('STAT', 'hall_fang_show'), ('STAT', '1st_fang'), ('WEAP', 'fang')]
    # the wonders' charged looks and Alduin's Fang's tornado (Elemental Mastery Magic's models, placed and moved by code)
    ids += [('ACTI', 'emm_' + k) for k in ('summon', 'crystal', 'orb', 'storm', 'tornado')]
    ids += [('ACTI', 'tornado_' + k) for k in ('frost', 'shock', 'wind', 'sun', 'blood')]   # the bows' third tier
    # (Noah: the wonders and Alduin's Bane floating in High Hrothgar's great hall, a fiery pillar for the Hall's rewards)
    ids += [('ACTI', 'hf_' + k) for k in ('gravecaller', 'frostbinder', 'wolfcrown', 'barrowhorn', 'bane', 'glow', 'glowtall', 'pillar')]
    ids += [('ACTI', 'hg_' + k) for k in ('gravecaller', 'frostbinder', 'wolfcrown', 'barrowhorn', 'bane')]   # (Noah: each one greyed out where it will float, until it's yours to take)
    # (Noah, 2026-11-05: Blood made Arcane) the Destruction ladder's three spells of ours and the Spellsword's arcane blade
    ids += [(k, 'arcane_' + n) for n in ('bolt', 'orb', 'tide', 'blade1', 'blade2', 'blade3') for k in ('MGEF', 'SPEL')]
    ids += [('MGEF', 'mutagencast'), ('ENCH', 'mutagenstaff')]
    ids += [('WEAP', 'priest_' + v[0]) for v in PRIEST_WEAPONS.values()]   # (Noah: the Dragon Priests' drops)
    # (Noah: the Tablet of Mysteries) its donated weapons: a weapon each (the Codex: a hand spell and its effect), the bows'
    # arrows, and the model shown rising out of the tablet
    TB = S.get('tablet', {}).get('rows', [])
    ids += [('WEAP', 'tab_' + w['id']) for w in TB if w['type'] not in ('book', 'shield')] + [(k, 'tab_' + w['id']) for w in TB if w['type'] == 'book' for k in ('SPEL', 'MGEF')]
    ids += [('ARMO', 'tab_' + w['id']) for w in TB if w['type'] == 'shield']   # (Nov 27: the Dragonguard Ward-Shield - a shield, worn in the left hand)
    ids += [('AMMO', 'tab_arrow'), ('PROJ', 'tab_arrow')]
    ids += [('MGEF', 'tabstaffcast'), ('ENCH', 'tabstaff')]
    ids += [('ENCH', 'carianwand')]   # (Noah: Destruction's wands - their cast is ours, src/Classes.cpp WandCast)   # (the donated staffs' casts: ours, src/Tablet.cpp)
    ids += [(k, 'tabglove_' + w['id']) for w in TB if w.get('gloves') for k in ('ARMA', 'ARMO')]   # (the fists: gloves on the hands)
    ids += [('MGEF', 'wyrmcall')]   # (Noah: the Violet Wyrm made a summon spell: its cast's effect)
    ids += [('WEAP', 'wyrmhorn')]   # (Noah: the Horn of the Violet Wyrm - "Held in hand")   # (Noah: the Mutagen Gauntlet made a staff: its beam held as Skyrim's staff cast)
    ids += [('MGEF', 'wandhold')]   # (Noah: the Carian Wand pointed like a staff, its cast held - a bolt every 2 s)
    # (Noah, Nov 27 final - the armour sets' looks: Sheen, Embers, Mantle) the embers' art and a sheen in each class's colour
    ids += [('ARTO', 'armembers')] + [('EFSH', 'sheen_' + k) for k in ('sun', 'violet', 'purple', 'fire', 'frost', 'shock', 'iceblue', 'navy')]
    ids += [('EFSH', 'atrail_' + k) for k in ('sun', 'violet', 'purple', 'fire', 'frost', 'shock', 'iceblue', 'navy')]   # (Dec 3: the aura's trail - motes shed off you that lag behind)
    # (Dec 4 night, the test: "faint at Tier I, stronger each tier" - the sheen was one strength at every tier) a fainter sheen for Tier I and II
    ids += [('EFSH', f'sheen_{k}_t{t}') for t in (1, 2) for k in ('sun', 'violet', 'purple', 'fire', 'frost', 'shock', 'iceblue', 'navy')]
    # (Dec 5, his pick "Skyrim enchant shimmer") the armour's enchant shimmer, by tier, in each class's colour (the Alchemist's forest green)
    ids += [('EFSH', f'shim_{k}_t{t}') for t in (1, 2, 3) for k in ('sun', 'violet', 'purple', 'fire', 'frost', 'shock', 'iceblue', 'navy', 'forest')]
    return ids
def blasts():
    """Spell blasts: no-damage copies of Skyrim's explosions (tools/templates/expl/<name>.json)."""
    return sorted(q.stem for q in (ROOT / 'tools' / 'templates' / 'expl').glob('*.json'))
# (Noah, 2026-11-21: "start phase 2 for prepping our mod for nexus by making our own stuff") the Summoner's conjurations, our own -
# they were Calling of the Conjurer's (and Summonable Spriggans'): each is our own spell, effect and creature, the creature standing
# on one of Skyrim's own (its template - body, stats, gear and ways all Skyrim's). key, spell, creature, its Skyrim template (as
# our plugin names it: Skyrim 00, Dawnguard 02, Dragonborn 03), the spell's cost (the altar's price is a quarter of it)
CONJURE = [
    ('wolf', 'Conjure Wolf', 'Wolf', 0x00023ABE, 175),
    ('icewolf', 'Conjure Ice Wolf', 'Ice Wolf', 0x00023ABF, 175),
    ('alphawolf', 'Conjure Alpha Wolf', 'Alpha Wolf', 0x0010FE05, 175),
    ('werebear', 'Conjure Werebear', 'Werebear', 0x030322B1, 400),
    ('draugrwight', 'Conjure Draugr Wight', 'Draugr Wight', 0x0003B549, 250),
    ('draugrdeathlord', 'Conjure Draugr Deathlord Warrior', 'Draugr Deathlord', 0x0004247E, 400),
    ('draugroverlord', 'Conjure Draugr Death Overlord', 'Draugr Death Overlord', 0x0004247F, 500),
    ('dremora', 'Conjure Dremora', 'Dremora', 0x00023A95, 500),
    ('dremoraarcher', 'Conjure Dremora Archer', 'Dremora Archer', 0x00025D1C, 500),
    ('dremoramage', 'Conjure Dremora Mage', 'Dremora Mage', 0x00025D1D, 500),
    ('dwarvenspider', 'Conjure Dwarven Spider', 'Dwarven Spider', 0x00023A98, 250),
    ('dwarvensphere', 'Conjure Dwarven Sphere', 'Dwarven Sphere', 0x00023A97, 250),
    ('dwarvencenturion', 'Conjure Dwarven Centurion', 'Dwarven Centurion', 0x00023A96, 400),
    ('ballistamaster', 'Conjure Dwarven Ballista Master', 'Dwarven Ballista Master', 0x03033251, 500),
    ('ashimmolator', 'Conjure Ash Spawn Immolator', 'Ash Spawn Immolator', 0x0301B63A, 175),
    ('spriggan', 'Conjure Spriggan', 'Spriggan', 0x00023AB9, 120),
    ('sprigganmatron', 'Conjure Spriggan Matron', 'Spriggan Matron', 0x000F3905, 180),
    ('sprigganburnt', 'Conjure Burnt Spriggan', 'Burnt Spriggan', 0x0301B63F, 300),
    ('sprigganearthmother', 'Conjure Spriggan Earth Mother', 'Spriggan Earth Mother', 0x02013B74, 400),
]
MASTERS = ['Skyrim.esm', 'Update.esm', 'Dawnguard.esm', 'Dragonborn.esm', 'mihailzombies.esp']  # (the creature overhaul: the Thriceborn stand on Mihail's zombie race)

POWERUPS = [('instakill', 'FF3030'), ('double', 'FFD040'), ('kaboom', 'FF8A20'), ('firesale', 'B060FF'), ('maxammo', '46C8FF'), ('shadow', '8040E0'), ('thuum', 'D0E8FF'), ('mercy', '50E070')]

# (Noah, 2026-11-25: our own scythes, built from Skyrim's own weapons - tools/scythes.py; the glass one is still Battle Scythe's)
def scythe_model(n): return ('CurseOfAlduin\\scythes\\' if n == 'glass' else 'CurseOfAlduin\\reapers\\') + n + '.nif'
CLASS_WEAPONS = ['rapier', 'wand', 'staff', 'soulcaller', 'sickle']   # (Dec 7: the Alchemist's Herbalist's Sickle, tools/hyweapons.py)
SCYTHES = ['forsworn', 'falmer', 'dwarven', 'glass', 'dragonpriest', 'silver', 'Skeleton', 'dragonTeeth', 'vampire', 'daedric']


def dressing(S):
    """Expand the dressing sheet into concrete pieces: one per (dressing row x town object it applies to)
    for '$' rows, one shared record otherwise. Returns (records, pieces):
    records: {(kind, key): {'model'|'color'|'radius'}}; pieces: [(object_index, kind, key, row)]."""
    perks = {p['id']: p for p in S['perks']['rows']}
    records, pieces = {}, []
    for oi, o in enumerate(S['objects']['rows']):
        for r in S['dressing']['rows']:
            if r['for'] not in (o['kind'], 'objects:' + o['id']): continue
            perk = perks.get(o['refs'].split(':')[1]) if o['refs'].startswith('perks:') else None
            per_obj = r['model'] == '$potion' or r['color'] == '$perk'
            key = f"{r['id']}_{o['id']}" if per_obj else r['id']
            kind = 'STAT' if r['type'] == 'stat' else 'LIGH'
            records[(kind, key)] = {'model': perk['potionModel'] if r['model'] == '$potion' else r['model'],
                                    'color': perk['color'] if r['color'] == '$perk' else r['color'], 'radius': r['radius']}
            pieces.append((oi, kind, key, r))
    for r in S['dressing']['rows']:   # (the Ward trial's brazier: placed by the trial itself, on no altar object)
        if r['for'] == 'trial':
            records[('STAT' if r['type'] == 'stat' else 'LIGH', r['id'])] = {'model': r['model'], 'color': r['color'], 'radius': r['radius']}
    for w in S['weapons']['rows']:
        records[('STAT', '1st_' + w['id'])] = {'model': w.get('firstModel', w['standinModel']), 'color': '', 'radius': 0}
        sc_ids = {r['id'] for r in S['spellcraft']['rows']} if 'spellcraft' in S else set()
        records[('STAT', 'show_' + w['id'])] = {'model': f"CurseOfAlduin\\fx\\{w['id']}_icon.nif" if w['id'] in sc_ids else w['standinModel'], 'color': '', 'radius': 0}  # the roll shows the spell's logo
    for _e in ('fire', 'frost', 'shock', 'poison', 'sun', 'blood', 'philosopher'):   # (Noah: the flasks held in the hand)
        records[('STAT', '1st_flask_' + _e)] = {'model': 'CurseOfAlduin\\alchemist\\catalystwand.nif' if _e == 'philosopher' else 'CurseOfAlduin\\alchemist\\flask_' + {'fire': 'dragonfire', 'frost': 'storm', 'shock': 'draugr', 'poison': 'aetherium', 'sun': 'gravewell', 'blood': 'thuum'}[_e] + '_held.nif', 'color': '', 'radius': 0}
    for _t, (_k, _n, _m, _kind, _d, _x) in PRIEST_WEAPONS.items():   # (the Dragon Priests' weapons, held)
        records[('STAT', '1st_priest_' + _k)] = {'model': PRIEST_FIRST.get(_k, _m if '\\' in _m else 'CurseOfAlduin\\priests\\' + _m + '.nif'), 'color': '', 'radius': 0}
    records[('STAT', '1st_javelin')] = {'model': 'CurseOfAlduin\\wyrmspine\\wyrmspine.nif', 'color': '', 'radius': 0}   # (Noah, 2026-11-21) the Spectral Javelin
    records[('STAT', '1st_slayer')] = {'model': 'CurseOfAlduin\\slayer\\dragonslayer.nif', 'color': '', 'radius': 0}        # (Noah, 2026-11-20) the Dragon Slayer: our own dragonbone katana (tools/dragonslayer.py)
    records[('STAT', '1st_mace')] = {'model': 'CurseOfAlduin\\hipblades\\daedric.nif', 'color': '', 'radius': 0}  # (Noah) the Alchemist's Shadowflame Sword: Kv's purple crystal sword
    records[('STAT', '1st_kvred')] = {'model': 'CurseOfAlduin\\hipblades\\nordic.nif', 'color': '', 'radius': 0}  # the Spellsword's
    records[('STAT', '1st_kvblue')] = {'model': 'CurseOfAlduin\\hipblades\\stahlrim.nif', 'color': '', 'radius': 0}  # Destruction's Carian blade
    records[('STAT', '1st_riftblade')] = {'model': 'CurseOfAlduin\\hipblades\\silver.nif', 'color': '', 'radius': 0}  # (Noah) the Riftblade: Abyssal Heart   # the Ranger's wonder: the Subsuming Vortex
    for b in S.get('bows', {}).get('rows', []):   # the altar's bows: their first-person model
        records[('STAT', '1st_bow_' + b['id'])] = {'model': f"CurseOfAlduin\\bow\\{b['id']}.nif", 'color': '', 'radius': 0}
    records[('STAT', 'show_cheese')] = {'model': S['dressing']['show']['cheeseModel'], 'color': '', 'radius': 0}
    for el in ELEMENTS:   # the Coffer spells' element emblems (the shrine's roll in the world)
        records[('STAT', 'show_el_' + el)] = {'model': f"CurseOfAlduin\\fx\\el_{el}_icon.nif", 'color': '', 'radius': 0}
    records[('STAT', 'dragon_away')] = {'model': 'CurseOfAlduin\\fx\\dragon_away.nif', 'color': '', 'radius': 0}  # the glider's dragon, flying off
    # (Noah: the Tablet of Mysteries "a beacon of light that shoots high so it can be seen in the distance", in the tablet's own
    # glow; "a Dragon Priest mask rises" when it moves on) Skyrim's own wayshrine beam and Konahrik's mask
    # (Noah: "The scythes still don't have an inventory model same goes for the gravebell mace") the item menu shows a weapon by its
    # first-person model: the donated weapons wearing their own model, and every scythe, get one (the same model)
    for w in S['tablet']['rows']:
        if w['type'] not in ('book', 'shield') and w.get('model') and (not w.get('look') or w['model'].lower().startswith('curseofalduin\\classweap')):   # (Nov 28: our own models over the ones they wore)
            records[('STAT', '1st_tab_' + w['id'])] = {'model': w['model'], 'color': '', 'radius': 0}
    for n in SCYTHES:
        records[('STAT', '1st_scythe_' + n.lower())] = {'model': scythe_model(n), 'color': '', 'radius': 0}
    # (Noah, Nov 28: "all the models for our weapons to be made from us so we can drop those mods") our class weapons
    # (tools/classweapons.py): each its first-person STAT, the item menu's view and the hands'
    for n in CLASS_WEAPONS:
        records[('STAT', '1st_cw_' + n)] = {'model': 'CurseOfAlduin\\classweap\\' + {'rapier': 'doomblade'}.get(n, n) + '.nif', 'color': '', 'radius': 0}   # (Dec 22: the Doomcaller's sword in the Rapier's place)
    records[('STAT', 'tablet_beacon')] = {'model': 'DLC01\\Effects\\DLC1WayshrineLightBeam01.nif', 'color': '', 'radius': 0}
    records[('STAT', 'tablet_mask')] = {'model': 'Armor\\DragonPriestHelms\\dragonhelm_ultra_go.nif', 'color': '', 'radius': 0}
    # (Dec 19, the egg pieces approved Dec 17-19) each Easter-egg piece its own model, set out in place of the old relic
    for n in ('bonepillar', 'chainstake', 'spineshard', 'spearice', 'spellring', 'spiritstone', 'blackwood', 'brassfitting', 'brazier', 'bladeshard', 'quenchstone'):
        records[('STAT', 'egg_' + n)] = {'model': 'CurseOfAlduin\\egg\\' + n + '.nif', 'color': '', 'radius': 0}
    records[('STAT', 'main_dial')] = {'model': 'CurseOfAlduin\\mainegg\\symbol_dial.nif', 'color': '', 'radius': 0}   # (Dec 19: the main egg's symbol dial, his picture)
    records[('STAT', 'whirlwind')] = {'model': 'CurseOfAlduin\\fx\\whirlwind.nif', 'color': '', 'radius': 0}  # Bond II's Updraft shout: the whirlwind round you
    records[('STAT', 'rise_fx')] = {'model': S['dressing']['show']['riseFxModel'], 'color': '', 'radius': 0}
    # (Noah: "dust and debris coming from where they're clawing up from, like dirt") a cloud of dust with the ground's burst
    records[('STAT', 'rise_dust')] = {'model': S['dressing']['show']['riseDustModel'], 'color': '', 'radius': 0}
    for w in S.get('tablet', {}).get('rows', []):   # (the Tablet of Mysteries: each weapon's model, shown rising out of it)
        if w.get('show') or w['model']: records[('STAT', 'tabshow_' + w['id'])] = {'model': w.get('show') or w['model'], 'color': '', 'radius': 0}
    return records, pieces
