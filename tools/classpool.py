#!/usr/bin/env python3
"""The Echo Altar's spells, one pool per class (the classes overhaul, Noah 2026-10-21).

Each class's spells come in ladders: the altar rolls only a ladder's first rung (its base spell); the class's own
upgrade (Reforge for Destruction, Bind Pact for the Summoner, Imbue for the Spellsword) climbs it rung by rung, the last
rung being the Legendary one. The Ranger rolls bows, not spells, so it has no spell ladders here.

    python3 tools/classpool.py

Reads tools/data/*.json (each spell's cost, cast type and delivery, read from the mods' plugins) and writes
sheets/coffer_spells.json and src/CofferSpells.h.
"""
import json, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
D = ROOT / 'tools' / 'data'
MYST = 'MysticismMagic.esp'
COTC = 'Calling of the Conjurer.esp'
SPRIG = 'ConjureSpriggans.esp'
SKY = 'Skyrim.esm'
OURS = 'CurseOfAlduin.esp'
DB = 'Dragonborn.esm'
DG = 'Dawnguard.esm'
APOC = 'Apocalypse - Magic of Skyrim.esp'
# Skyrim's own bolts (not in a tome list): form id, cost, concentration, school
VANILLA = {'Firebolt': (0x012FD0, 45), 'Fireball': (0x01C789, 132), 'Incinerate': (0x10F7ED, 240), 'Ice Spike': (0x02B96C, 40), 'Ice Storm': (0x045F9C, 124),
           'Icy Spear': (0x10F7EC, 228), 'Lightning Bolt': (0x02DD29, 50), 'Chain Lightning': (0x045F9D, 144), 'Thunderbolt': (0x10F7EE, 252)}
CLASSES = ['summoner', 'destruction', 'alchemist', 'spellsword']

# (class, ladder id, label, element, [(plugin, spell name), ... rung 1 .. last])
LADDERS = [
    # (Noah: "the battle mage class should be ranged magic damage") the Battle-mage's ladders are all bolts, beams, cones
    # and runes, cast from afar; the close-range sprays and blasts went to the Spellsword (below)
    ('destruction', 'fire', 'Fire', 'fire', [(SKY, 'Firebolt'), (SKY, 'Fireball'), (SKY, 'Incinerate'), (MYST, 'Immolate')]),
    ('destruction', 'frost', 'Frost', 'frost', [(SKY, 'Ice Spike'), (SKY, 'Ice Storm'), (SKY, 'Icy Spear'), (MYST, 'Throat of the World')]),
    # (Noah: "Lightning Bolt stopped shooting after about ten casts - take it out of the Echo Altar") Chain Lightning is the
    # rung the altar rolls now; the ladder is three rungs, all bolts
    ('destruction', 'shock', 'Shock', 'shock', [(SKY, 'Chain Lightning'), (APOC, 'Shock Nova'), (MYST, 'Finger of the Mountain')]),   # (Noah, 2026-11-05: Thunderbolt -> Apocalypse's Shock Nova)
    ('destruction', 'sun', 'Sun', 'sun', [(MYST, 'Solar Flare'), (MYST, 'Sunbeam'), (APOC, 'Forbidden Sun'), (MYST, 'Daybreak')]),   # (Noah: Radiant Sunbeam -> Apocalypse's Forbidden Sun)
    ('destruction', 'blood', 'Arcane', 'arcane', [(OURS, 'Arcane Bolt'), (OURS, 'Mana Void'), (OURS, 'Lunar Tide'), (APOC, 'Apocalypse')]),
    # (the class review: every rune read as frost - the Elements trial counted one element, the seals missed them) each rung
    # its own element
    ('summoner', 'beasts', 'Beasts', 'arcane', [(OURS, 'Conjure Wolf'), (OURS, 'Conjure Ice Wolf'), (OURS, 'Conjure Alpha Wolf'), (OURS, 'Conjure Werebear')]),
    ('summoner', 'dead', 'The Dead', 'arcane', [(MYST, 'Conjure Skeleton'), (OURS, 'Conjure Draugr Wight'), (OURS, 'Conjure Draugr Deathlord Warrior'), (OURS, 'Conjure Draugr Death Overlord')]),
    ('summoner', 'daedra', 'Daedra', 'arcane', [(OURS, 'Conjure Dremora'), (OURS, 'Conjure Dremora Archer'), (OURS, 'Conjure Dremora Mage'), (MYST, 'Conjure Dremora Warlock')]),
    ('summoner', 'dwemer', 'Dwemer', 'arcane', [(OURS, 'Conjure Dwarven Spider'), (OURS, 'Conjure Dwarven Sphere'), (OURS, 'Conjure Dwarven Centurion'), (OURS, 'Conjure Dwarven Ballista Master')]),
    ('summoner', 'wild', 'The Wild', 'arcane', [(OURS, 'Conjure Spriggan'), (OURS, 'Conjure Spriggan Matron'), (OURS, 'Conjure Burnt Spriggan'), (OURS, 'Conjure Spriggan Earth Mother')]),
    ('spellsword', 'fire', 'Fire', 'fire', [(MYST, 'Burning Touch'), (MYST, 'Flame Touch'), (MYST, 'Fiery Grasp')]),
    ('spellsword', 'frost', 'Frost', 'frost', [(MYST, 'Chilling Touch'), (MYST, 'Icy Touch'), (MYST, 'Freezing Grasp')]),
    ('spellsword', 'shock', 'Shock', 'shock', [(MYST, 'Shocking Touch'), (MYST, 'Static Touch'), (MYST, 'Thundering Grasp')]),
    ('spellsword', 'sun', 'Sun', 'sun', [(MYST, 'Sunlight Touch'), (MYST, 'Radiant Touch'), (MYST, 'Searing Grasp')]),
    ('spellsword', 'blood', 'Arcane', 'arcane', [(OURS, 'Arcane Edge'), (OURS, 'Arcane Brand'), (OURS, 'Arcane Cascade')]),   # (Noah: Blood made Arcane - "Arcane blade, our own")
    # (Noah: "Remove the group and leave the poison stuff to the alchemist class") no Poison touches
    # (Noah: the breath ladders, the Runes and the Cloaks removed - never offered)
    # (Noah: Poison Breath and Blood Breath - "Remove both")
    # (Noah, the altar rework: "remove the summoner magic damage starting spell - only the summons and the Riftblade")
    # Reanimate is gone from the pool (its records stay in the plugin, unused)
    # (Noah: "I want them all to be 7" - every class's Armory seven items) the Summoner's four more and Destruction's three
    # (appended: a ladder's index is in the saves)
    ('summoner', 'atronachs', 'Atronachs', 'arcane', [(SKY, 'Conjure Flame Atronach'), (SKY, 'Conjure Frost Atronach'), (SKY, 'Conjure Storm Atronach'), (SKY, 'Conjure Storm Monarch')]),
    ('summoner', 'ash', 'Ash', 'arcane', [(DB, 'Conjure Ash Spawn'), (MYST, 'Conjure Ash Husk'), (OURS, 'Conjure Ash Spawn Immolator'), (MYST, 'Conjure Ash Guardian')]),
    ('summoner', 'night', 'The Night', 'arcane', [(MYST, 'Conjure Death Hound'), (MYST, 'Conjure Volkihar Hound'), (MYST, 'Conjure Gargoyle'), (MYST, 'Conjure Gargoyle Brute')]),
    ('summoner', 'wrath', 'The Wrath', 'arcane', [(DG, 'Conjure Mistman'), (DG, 'Conjure Wrathman'), (MYST, 'Conjure Wrathman Marksman'), (MYST, 'Conjure Wrathman Warlock')]),
    ('destruction', 'walls', 'Walls', 'fire', [(SKY, 'Wall of Flames'), (SKY, 'Wall of Frost', 'frost'), (SKY, 'Wall of Storms', 'shock')]),
    ('destruction', 'storms', 'Storms', 'shock', [(APOC, 'Frost Nova', 'frost'), (SKY, 'Lightning Storm'), (APOC, 'Multivortex', 'arcane')]),   # (Noah: Frost Nova, Multivortex, Cinder Storm and Lightning Storm, weakest first by cost)
]
# (the new ladders) Skyrim's and the DLCs' own spells (Mysticism reworks them): form id, cost, concentration
EXTRA = {(SKY, 'Conjure Flame Atronach'): (0x0204C3, 150, False), (SKY, 'Conjure Frost Atronach'): (0x0204C4, 260, False), (SKY, 'Conjure Storm Atronach'): (0x0204C5, 383, False),
         (SKY, 'Conjure Storm Monarch'): (0x07E5D7, 632, False), (DB, 'Conjure Ash Spawn'): (0x01CDF6, 240, False), (MYST, 'Conjure Ash Guardian'): (0xE7ADBD, 383, False),
         (DG, 'Conjure Mistman'): (0x0045B8, 358, False), (DG, 'Conjure Wrathman'): (0x0045B3, 661, False),
         (SKY, 'Flame Cloak'): (0x03AE9F, 268, False), (SKY, 'Frost Cloak'): (0x03AEA2, 243, False), (SKY, 'Lightning Cloak'): (0x03AEA3, 274, False),
         (SKY, 'Wall of Flames'): (0x035D7F, 96, True), (SKY, 'Wall of Frost'): (0x035D80, 88, True), (SKY, 'Wall of Storms'): (0x035D81, 101, True),
         (SKY, 'Lightning Storm'): (0x07E8E5, 184, True), (SKY, 'Blizzard'): (0x07E8E4, 520, False), (SKY, 'Fire Storm'): (0x07A82B, 665, False)}
# (Noah: "some of the spells don't go to tier 3 - new 4th spells where possible") the short Destruction ladders' fourth,
# Legendary rungs from Apocalypse - appended after every other spell (a spell's index is in the saves); their damage comes
# from the scripted spells they cast (PROCS: those hit as the rung itself)
APPEND = {('destruction', 'shock'): [(APOC, 'Lightning Strike')],
          ('destruction', 'walls'): [(SKY, 'Fire Storm', 'fire')], ('destruction', 'storms'): [(MYST, 'Cinder Storm', 'fire')]}   # (Noah: Volcano -> Inferno; Nov 27: "the spell I actually want to remove is inferno" - Skyrim's Fire Storm in its place, Immolate kept)
EXTRA.update({(APOC, 'Lightning Strike'): (0x002878, 361, False), (APOC, 'Ravaging Storm'): (0x15E728, 431, False),
              (APOC, 'Volcano'): (0x04733C, 636, False), (APOC, 'Flamestrike'): (0x02E0C0, 664, False),
              (APOC, 'Shock Nova'): (0x00186D, 375, False), (APOC, 'Forbidden Sun'): (0x044264, 610, False), (APOC, 'Inferno'): (0x022DAB, 180, False),
              (APOC, 'Frost Nova'): (0x1347EE, 136, False), (APOC, 'Multivortex'): (0x1A4A4A, 200, False), (MYST, 'Cinder Storm'): (0x4B065B, 658, False), (APOC, 'Apocalypse'): (0x023316, 800, False)})
PROCS = {}   # (Volcano and Flamestrike left the ladders)
ELEMENTS = ['fire', 'frost', 'shock', 'poison', 'corrosion', 'sun', 'blood', 'arcane']  # (corrosion took disease's place: nothing used it)


def load():
    out = {}
    for x in json.load(open(D / 'mysticism_tomes.json')):
        out[(MYST, x['name'])] = (int(x['spell'], 16), x['cost'], x['cast'] == 'concentration', x['school'])
    for x in json.load(open(D / 'cotc_tomes.json')):
        out.setdefault((COTC, x['name']), (int(x['spell'], 16), x['cost'], x['cast'] == 'concentration', 'Conjuration'))
    for x in json.load(open(D / 'spriggans_spells.json')):
        out[(SPRIG, x['name'])] = (int(x['fid'], 16), x['cost'], x['cast'] == 'concentration', 'Conjuration')
    import sys; sys.path.insert(0, str(ROOT / 'tools')); import esp_ids
    ids, _ = esp_ids.assign()
    for key, name, cost in (('reanimate_1', 'Reanimate', 90), ('reanimate_2', 'Raise the Fallen', 140), ('reanimate_3', 'Army of the Grave', 200),
                            ('arcane_bolt', 'Arcane Bolt', 120), ('arcane_orb', 'Mana Void', 240), ('arcane_tide', 'Lunar Tide', 360),
                            ('arcane_blade1', 'Arcane Edge', 80), ('arcane_blade2', 'Arcane Brand', 120), ('arcane_blade3', 'Arcane Cascade', 160)):
        out[(OURS, name)] = (ids[('SPEL', key)], cost, False, 'Destruction' if key.startswith('arcane') else 'Conjuration')
    # (Noah, 2026-11-21: Phase 2) the Summoner's conjurations, our own (tools/esp_ids.py CONJURE) - Calling of the Conjurer's and
    # Summonable Spriggans' no longer read
    for a in esp_ids.ALCH_SPELLS:   # (Dec 9: the Alchemist's six spells, our own)
        out[(OURS, a[1])] = (ids[('SPEL', 'alch_' + a[0])], a[4] * (4 if a[3] == 2 else 1), a[3] == 2, 'Alteration')
    for a in esp_ids.DEST_SPELLS:   # (Dec 11: the Battle-mage's six spells, our own)
        out[(OURS, a[1])] = (ids[('SPEL', 'dest_' + a[0])], a[4] * (4 if a[3] == 2 else 1), a[3] == 2, 'Destruction')
    for a in esp_ids.SWORD_SPELLS:   # (Dec 15: the Spellsword's six touches, our own)
        out[(OURS, a[1])] = (ids[('SPEL', 'sword_' + a[0])], a[4], False, 'Destruction')
    for a in esp_ids.NECRO_SUMMONS:   # (Dec 15: the Necromancer's six undead, our own)
        out[(OURS, a[1])] = (ids[('SPEL', 'necro_' + a[0])], a[3], False, 'Conjuration')
    for key, spell, label, tmpl, cost in esp_ids.CONJURE:
        out[(OURS, spell)] = (ids[('SPEL', 'conj_' + key)], cost, False, 'Conjuration')
    for n, (fid, cost) in VANILLA.items():
        out[(SKY, n)] = (fid, cost, False, 'Destruction')
    for key, (fid, cost, conc) in EXTRA.items():
        out.setdefault(key, (fid, cost, conc, 'Conjuration' if key[1].startswith('Conjure') else 'Destruction'))
    return out


def main():
    known = load()
    rows = []
    def row(cls, lad, label, elem, r, key, total):
        rel = key[2] if len(key) > 2 else elem
        key = key[:2]
        fid, cost, conc, school = known[key]
        last = r == total - 1
        return dict(id=f'{cls}_{lad}_{r + 1}', plugin=key[0], formId=f'{fid:06X}', name=key[1], mod=key[0], element=rel,
                    school=school.lower() if school else 'destruction', cast='concentration' if conc else 'fire-and-forget',
                    cls=cls, ladder=f'{cls}_{lad}', ladderLabel=label, rung=r + 1, rungs=total,
                    tier=3 if last else min(r, 2), baseCost=cost, cost=max(8, min(60, round(cost * 0.25))), power=1.0)
    for cls, lad, label, elem, rungs in LADDERS:
        total = len(rungs) + len(APPEND.get((cls, lad), []))
        for r, key in enumerate(rungs):
            rows.append(row(cls, lad, label, elem, r, key, total))
    for cls, lad, label, elem, rungs in LADDERS:
        for k, key in enumerate(APPEND.get((cls, lad), [])):
            rows.append(row(cls, lad, label, elem, len(rungs) + k, key, len(rungs) + len(APPEND[(cls, lad)])))
    # (Noah, Dec 9: the Alchemist's six spells - "each upgrades like the flasks": one spell, Base to Legendary on its own level, no
    # rungs of other spells) one-rung ladders, appended after every other spell (a spell's index is in the saves)
    import esp_ids
    for a in esp_ids.ALCH_SPELLS:
        r = row('alchemist', a[0], a[1], a[5], 0, (OURS, a[1]), 1)
        r['cost'], r['tier'] = a[4], 0   # (its tier is its own level, Base to Legendary)
        rows.append(r)
    # (Noah, Dec 11: the Battle-mage's six spells, the same way - "Replace them all": the old Destruction ladders stay in the list, their
    # places in the saves, never offered again: src/Kit.cpp)
    for a in esp_ids.DEST_SPELLS:
        r = row('destruction', a[0], a[1], a[5], 0, (OURS, a[1]), 1)
        r['cost'], r['tier'] = a[4], 0
        rows.append(r)
    # (Noah, Dec 15: the Spellsword's six touches and the Necromancer's six undead, the same way - the old ladders stay in the list, their
    # places in the saves, never offered again: src/Kit.cpp)
    for a in esp_ids.SWORD_SPELLS:
        r = row('spellsword', 'touch_' + a[0], a[1], a[5] if a[5] in ELEMENTS else 'arcane', 0, (OURS, a[1]), 1)   # (wind: none of the pool's elements)
        r['cost'], r['tier'] = a[4], 0
        rows.append(r)
    for a in esp_ids.NECRO_SUMMONS:
        r = row('summoner', 'undead_' + a[0], a[1], 'blood', 0, (OURS, a[1]), 1)
        r['cost'], r['tier'] = a[3], 0
        rows.append(r)
    sheet = dict(sheet='coffer_spells', about='The Echo Altar\'s spells, one pool per class (tools/classpool.py): the altar rolls a ladder\'s first rung; '
                 'the class\'s own upgrade climbs it, its last rung Legendary.', columns=list(rows[0].keys()), count=len(rows), rows=rows)
    (ROOT / 'sheets' / 'coffer_spells.json').write_text(json.dumps(sheet, indent=1, ensure_ascii=False) + '\n')
    ladders = []
    for r in rows:
        if r['ladder'] not in ladders:
            ladders.append(r['ladder'])
    h = ['// Generated by tools/classpool.py (the Echo Altar\'s spells, one pool per class). Do not edit.', '#pragma once', '#include <array>', '#include <cstdint>', '',
         'namespace coa::coffer', '{',
         '\tenum Element : std::uint8_t { ' + ', '.join(f'k{e.capitalize()}' for e in ELEMENTS) + ', kElements };',
         '\tinline constexpr const char* kElementName[kElements] = { ' + ', '.join(f'"{e}"' for e in ELEMENTS) + ' };',
         '\tenum Class : std::uint8_t { kSummoner, kDestruction, kAlchemist, kSpellsword, kClasses };',
         '\tinline constexpr const char* kClassName[kClasses] = { "Necromancer", "Battle-mage", "Alchemist", "Doomcaller" };',
         '\tstruct Spell { const char* plugin; std::uint32_t id; const char* name; Element element; std::uint8_t tier; std::uint16_t cost; bool concentration; float power;',
         '\t\tClass cls; std::uint8_t ladder, rung, rungs; const char* ladderLabel; };   // rung 1 is what the altar rolls; the last rung is Legendary',
         f'\tinline constexpr int kLadders = {len(ladders)};',
         f'\tinline constexpr std::array<Spell, {len(rows)}> kSpells{{ {{']
    for r in rows:
        name = r['name'].replace('"', '\\"')
        h.append(f'\t\t{{ "{r["plugin"]}", 0x{r["formId"]}, "{name}", k{r["element"].capitalize()}, {r["tier"]}, {r["cost"]}, {str(r["cast"] == "concentration").lower()}, 1.0f, '
                 f'k{r["cls"].capitalize()}, {ladders.index(r["ladder"])}, {r["rung"]}, {r["rungs"]}, "{r["ladderLabel"]}" }},')
    h += ['\t} };']
    procs = []
    for (plugin, name), ids in PROCS.items():
        idx = next(i for i, r in enumerate(rows) if r['plugin'] == plugin and r['name'] == name)
        procs += [(idx, plugin, pid) for pid in ids]
    h.append('\t// the spells a rung casts by script (their hits are the rung\'s): its index in kSpells, the proc\'s plugin and id')
    h.append('\tstruct Proc { int spell; const char* plugin; std::uint32_t id; };')
    if procs:
        h.append(f'\tinline constexpr std::array<Proc, {len(procs)}> kProcs{{ {{')
        h += [f'\t\t{{ {i}, "{pl}", 0x{pid:06X} }},' for i, pl, pid in procs]
        h += ['\t} };']
    else:
        h.append('\tinline constexpr std::array<Proc, 0> kProcs{};')
    h += ['}', '']
    (ROOT / 'src' / 'CofferSpells.h').write_text('\n'.join(h))
    print(f'classpool: {len(rows)} spells in {len(ladders)} ladders')


if __name__ == '__main__':
    main()
