"""Write data/CurseOfAlduin.esp (ESL-flagged) from the sheets and the template records in tools/templates.
Records: Perk-a-Cola magic effects (MGEF) and potions (ALCH), gun items (WEAP, stand-in crossbow models),
and activators (ACTI) for the Mystery Box, perk machines and wall-buys."""
import json, struct, pathlib
from esp_ids import ROOT, sheets, assign, PLUGIN, MASTERS, dressing, blasts, CONJURE, VIS_MISSILES
S = sheets(); IDS, NEXT = assign(S, write=True)
SELF = len(MASTERS) << 24
T = {n: json.load(open(ROOT / 'tools/templates' / (n + '.json'))) for n in ['npc_necro_tmpl', 'weap_draugr_gs', 'mgef', 'alch', 'weap_crossbow', 'weap_dwarven', 'acti', 'sndr_ui', 'sndr_3d', 'ligh', 'weap_staff', 'arma_skin', 'armo_skin', 'npc_draugr', 'proj_bullet', 'spel_firebolt', 'mgef_firebolt', 'weap_longbow', 'ammo_iron', 'proj_arrow', 'weap_daedricdagger', 'efsh_enchfire', 'mgef_enchfire', 'ench_fire05', 'weap_madness', 'stat_madness1st', 'efsh_enchpurple', 'efsh_ghostwolf', 'npc_mihailzombie', 'weap_daedricmace', 'mgef_summon', 'spel_conjure', 'armo_bladesshield']}
def tsub(t, name): return bytes.fromhex(dict(T[t]['subs'])[name])
def z(s): return s.encode('cp1252') + b'\0'
def sub(name, data):
    assert len(data) < 65536
    return name.encode() + struct.pack('<H', len(data)) + data
def record(rtype, fid, subs, flags=0):
    if rtype in ('WEAP', 'ARMO'):   # (the inventory's card holds four lines: a longer text runs off it, and one hung the game)
        for x in subs: assert x[:4] != b'DESC' or len(x) - 7 <= 170, ('card text too long', len(x) - 7, x[6:-1])
    body = b''.join(subs)
    return rtype.encode() + struct.pack('<IIIIHH', len(body), flags, fid, 0, 44, 0) + body
def group(label, recs):
    data = b''.join(recs)
    return b'GRUP' + struct.pack('<I', 24 + len(data)) + label.encode() + struct.pack('<iHHHH', 0, 0, 0, 44, 0) + data
fid = lambda kind, key: SELF | IDS[(kind, key)]
recs = {'EFSH': [], 'WOOP': [], 'SHOU': [], 'GLOB': [], 'FACT': [], 'AMMO': [], 'PROJ': [], 'ENCH': [], 'SPEL': [], 'ARMA': [], 'ARMO': [], 'NPC_': [], 'STAT': [], 'LIGH': [], 'SNDR': [], 'MGEF': [], 'ACTI': [], 'WEAP': [], 'ALCH': [], 'MUSC': [], 'MUST': [], 'VTYP': [], 'FSTS': [], 'LSCR': [], 'ARTO': [], 'QUST': [], 'PERK': []}

for p in S['perks']['rows']:
    data = bytearray(tsub('mgef', 'DATA'))
    struct.pack_into('<I', data, 0, 0x200 | 0x400 | 0x800)  # no duration / magnitude / area
    struct.pack_into('<I', data, 32, 0)                      # no effect shader
    struct.pack_into('<I', data, 64, 1)                      # archetype: Script (no script attached: a marker effect)
    struct.pack_into('<i', data, 68, -1)                     # no actor value
    struct.pack_into('<I', data, 96, 0)                      # no hit art
    recs['MGEF'].append(record('MGEF', fid('MGEF', p['id']), [
        sub('EDID', z('COA_Perk_' + p['id'])), sub('FULL', z(p['label'])), sub('MDOB', tsub('mgef', 'MDOB')),
        sub('DATA', bytes(data)), sub('DNAM', z(p['description']))]))  # (no SNDD: no Skyrim sounds on the brews)

def obnd(r): return struct.pack('<6h', -r, -r, 0, r, r, r * 2)
for o in S['objects']['rows']:
    radius = {'box': 50, 'perk': 40, 'wallbuy': 40, 'ammo': 40, 'perkmenu': 50, 'forge': 90, 'relic': 50, 'tablet': 70}[o['kind']]
    verb = f"{o['activateText']} ({o['cost']})" if o['cost'] else o['activateText']
    recs['ACTI'].append(record('ACTI', fid('ACTI', o['id']), [
        sub('EDID', z('COA_' + o['id'])), sub('OBND', obnd(radius)), sub('FULL', z(o['label'])),
        sub('MODL', z(o['model'])), sub('RNAM', z(verb)), sub('FNAM', b'\0\0')]))

# ---- casting: every weapon is cast natively (staff or hand animation), our code does the hits ----
# carrier projectile for the concentration casts: flame type, no model, no effect (our bolts are the visuals)
pd = bytearray(tsub('proj_bullet', 'DATA'))
struct.pack_into('<H', pd, 2, 0x08)                    # type: flame (concentration)
struct.pack_into('<f', pd, 4, 0.0); struct.pack_into('<f', pd, 8, 1500.0); struct.pack_into('<f', pd, 12, 300.0)
struct.pack_into('<I', pd, 16, 0); struct.pack_into('<I', pd, 20, 0)   # no light, no muzzle light
struct.pack_into('<I', pd, 36, 0); struct.pack_into('<I', pd, 40, 0)
recs['PROJ'].append(record('PROJ', fid('PROJ', 'castflame'), [
    sub('EDID', z('COA_CastCarrier')), sub('OBND', tsub('proj_bullet', 'OBND')), sub('MODL', z('')),
    sub('DATA', bytes(pd)), sub('NAM1', b'\0'), sub('VNAM', struct.pack('<I', 0))]))

# (Noah, Dec 11, 12:07: "The spells are being casted from my players mouth instead of the hand ... missing the hold and throw casting
# animations it's only doing the touch spell looking animation") the tap spells' carrier: aimed, so Skyrim (and the casting animations)
# play the throw - a missile with no model that ends a hand's breadth out (our code flies the real bolt from the hand)
pd = bytearray(tsub('proj_bullet', 'DATA'))
struct.pack_into('<H', pd, 2, 0x01)                    # type: missile
struct.pack_into('<f', pd, 4, 0.0); struct.pack_into('<f', pd, 8, 3000.0); struct.pack_into('<f', pd, 12, 12.0)
struct.pack_into('<I', pd, 16, 0); struct.pack_into('<I', pd, 20, 0)
struct.pack_into('<I', pd, 36, 0); struct.pack_into('<I', pd, 40, 0)
recs['PROJ'].append(record('PROJ', fid('PROJ', 'castbolt'), [
    sub('EDID', z('COA_CastBoltCarrier')), sub('OBND', tsub('proj_bullet', 'OBND')), sub('MODL', z('')),
    sub('DATA', bytes(pd)), sub('NAM1', b'\0'), sub('VNAM', struct.pack('<I', 0))]))

# (Dec 11, filmed: the held Battle-mage spells struck nothing - the shared flame carrier's own stream, 300 units long, stood in the
# line of the aim and every ray stopped on it 1.3 m out) their own carrier: a flame-type stream one unit long
pd = bytearray(tsub('proj_bullet', 'DATA'))
struct.pack_into('<H', pd, 2, 0x08)
struct.pack_into('<f', pd, 4, 0.0); struct.pack_into('<f', pd, 8, 1500.0); struct.pack_into('<f', pd, 12, 1.0)
struct.pack_into('<I', pd, 16, 0); struct.pack_into('<I', pd, 20, 0)
struct.pack_into('<I', pd, 36, 0); struct.pack_into('<I', pd, 40, 0)
recs['PROJ'].append(record('PROJ', fid('PROJ', 'castheld'), [
    sub('EDID', z('COA_CastHeldCarrier')), sub('OBND', tsub('proj_bullet', 'OBND')), sub('MODL', z('')),
    sub('DATA', bytes(pd)), sub('NAM1', b'\0'), sub('VNAM', struct.pack('<I', 0))]))

# (Noah, Dec 12: "Auriel's sun beam", then - its model stands upright with a 14 m fan - "Our beam, sun textures") the Sunbeam pours a real Skyrim beam:
# Dawnguard's own sun beam model (Auriel's Bow's, DLC01\Magic\DLC1AurielSunBeam01.nif) on a beam of our own, as long as the spell
# reaches (Auriel's own runs 19000 units into the sky), no light and no explosion of its own - our code does the burning
pd = bytearray(tsub('proj_bullet', 'DATA'))
struct.pack_into('<H', pd, 0, 0x200); struct.pack_into('<H', pd, 2, 0x04)   # (Skyrim's own aimed beams' flags) type: beam
struct.pack_into('<f', pd, 4, 0.0); struct.pack_into('<f', pd, 8, 20000.0); struct.pack_into('<f', pd, 12, 2500.0)   # (Dec 15, his pick "Library + real spells": Skyrim pours the whole beam, seen by every player; ours only draws it back out after)
struct.pack_into('<I', pd, 16, 0); struct.pack_into('<I', pd, 20, 0)
struct.pack_into('<I', pd, 36, 0); struct.pack_into('<I', pd, 40, 0)
recs['PROJ'].append(record('PROJ', fid('PROJ', 'sunbeam_beam'), [
    sub('EDID', z('COA_SunbeamBeam')), sub('OBND', tsub('proj_bullet', 'OBND')), sub('MODL', z('CurseOfAlduin\\fx\\sunbeam_beam_fx.nif')),
    sub('DATA', bytes(pd)), sub('NAM1', b'\0'), sub('VNAM', struct.pack('<I', 0))]))

# (Dec 15, the same) the Catalyst Wand's braid and the Carian Wand's Arcane Ray poured by Skyrim from the wand (tools/beamproj.py)
for bkey, bmodel, brange in (('beam_catalyst', 'CurseOfAlduin\\fx\\catalyst_beam_proj.nif', 2400.0), ('beam_arcane', 'CurseOfAlduin\\fx\\arcane_ray_proj.nif', 2600.0)):
    pd = bytearray(tsub('proj_bullet', 'DATA'))
    struct.pack_into('<H', pd, 0, 0x200); struct.pack_into('<H', pd, 2, 0x04)
    struct.pack_into('<f', pd, 4, 0.0); struct.pack_into('<f', pd, 8, 20000.0); struct.pack_into('<f', pd, 12, brange)
    struct.pack_into('<I', pd, 16, 0); struct.pack_into('<I', pd, 20, 0)
    struct.pack_into('<I', pd, 36, 0); struct.pack_into('<I', pd, 40, 0)
    recs['PROJ'].append(record('PROJ', fid('PROJ', bkey), [
        sub('EDID', z('COA_' + bkey)), sub('OBND', tsub('proj_bullet', 'OBND')), sub('MODL', z(bmodel)),
        sub('DATA', bytes(pd)), sub('NAM1', b'\0'), sub('VNAM', struct.pack('<I', 0))]))

def cast_mgef(key, label, cast=2, aimed=False):
    md = bytearray(tsub('mgef_firebolt', 'DATA'))
    struct.pack_into('<I', md, 0, 0x200 | 0x400 | 0x800)  # no magnitude/duration/area; not hostile (no crime, no aggro)
    struct.pack_into('<f', md, 4, 0.0)                 # base cost
    struct.pack_into('<I', md, 24, 0); struct.pack_into('<I', md, 32, 0); struct.pack_into('<I', md, 36, 0)
    struct.pack_into('<I', md, 64, 1); struct.pack_into('<i', md, 68, -1)   # script archetype: does nothing itself
    struct.pack_into('<I', md, 72, 0)                  # no projectile: the cast is only the animation (our bolts fly)
    struct.pack_into('<I', md, 76, 0)
    struct.pack_into('<I', md, 80, cast)               # 1 fire-and-forget (one cast per click), 2 concentration
    struct.pack_into('<I', md, 84, 0)                  # self (nothing launched natively)
    if aimed:   # (a staff's concentration aimed: the staff pointed, not the hand's cast - the carrier flies, unseen and harmless)
        struct.pack_into('<I', md, 72, fid('PROJ', 'castflame')); struct.pack_into('<I', md, 84, 2)
    for off in (92, 96, 100, 116): struct.pack_into('<I', md, off, 0)  # casting art set at runtime from the matching vanilla spell
    recs['MGEF'].append(record('MGEF', fid('MGEF', key), [
        sub('EDID', z('COA_' + key)), sub('FULL', z(label)), sub('MDOB', tsub('mgef_firebolt', 'MDOB')), sub('DATA', bytes(md)), sub('DNAM', z(''))]))
cast_mgef('wandcast', 'Wand Cast', 1)
# (Noah: the Carian Wand "point like a staff ... holding the attack should cast automatically every 2s") held: Skyrim's
# staff concentration keeps the wand pointed while the attack is held; src/Classes.cpp TickWand looses the bolts
cast_mgef('wandhold', 'Carian Bolt', 2, aimed=True)
cast_mgef('soulcall', 'Soul Call', 2, aimed=True)   # (Noah: the Summoner's wonder - the Soulcaller's Staff, held: its beam the Staff of Magnus's, src/Classes.cpp)
# (Noah: "lets just make it a summon spell") the Call of the Violet Wyrm's effect: a Conjuration cast (its look and sound
# taken at runtime from Skyrim's Conjure Familiar - src/Classes.cpp), the wyrm called by src/WyrmHorn.inl WyrmCast
cast_mgef('wyrmcall', 'Call of the Violet Wyrm', 1)

# (Noah: "replace the crossbows with ... throwing daggers") the Ranger's Throwing Daggers: a hand spell (fire-and-forget,
# self: only the throw's animation) - on each cast src/Classes.cpp ThrowDaggers launches the knives themselves: a spinning
# steel knife (tools/throwdagger.py) carrying an ember strike (Firebolt's burn on what it hits; its magnitude set by the
# daggers' tier at each throw, on the one damage curve every spell shares)
pd = bytearray(tsub('proj_bullet', 'DATA'))
struct.pack_into('<H', pd, 0, 0x0)                    # a plain magic missile
struct.pack_into('<f', pd, 4, 0.25)                   # a little drop
struct.pack_into('<f', pd, 8, 3800.0)                 # speed
struct.pack_into('<I', pd, 16, 0); struct.pack_into('<I', pd, 20, 0)
struct.pack_into('<I', pd, 36, 0); struct.pack_into('<I', pd, 40, 0)
struct.pack_into('<I', pd, 56, 0); struct.pack_into('<I', pd, 60, 0)
recs['PROJ'].append(record('PROJ', fid('PROJ', 'throwdagger'), [
    sub('EDID', z('COA_ThrowDaggerProj')), sub('OBND', tsub('proj_bullet', 'OBND')), sub('MODL', z('CurseOfAlduin\\ranger\\throwdagger.nif')),
    sub('DATA', bytes(pd)), sub('NAM1', b'\0'), sub('VNAM', struct.pack('<I', 0))]))
md = bytearray(tsub('mgef_firebolt', 'DATA'))
struct.pack_into('<I', md, 16, 0xFFFFFFFF)            # no resistance: steel and ember
struct.pack_into('<I', md, 24, 0)                     # no light in the hand
struct.pack_into('<I', md, 72, fid('PROJ', 'throwdagger'))
struct.pack_into('<I', md, 76, 0)
struct.pack_into('<I', md, 92, 0)                     # no casting art
recs['MGEF'].append(record('MGEF', fid('MGEF', 'throwdagger'), [
    sub('EDID', z('COA_ThrowDaggerHit')), sub('FULL', z('Throwing Dagger')), sub('MDOB', tsub('mgef_firebolt', 'MDOB')), sub('DATA', bytes(md)), sub('DNAM', z(''))]))
sp = bytearray(tsub('spel_firebolt', 'SPIT'))
struct.pack_into('<I', sp, 0, 0); struct.pack_into('<I', sp, 4, 0x1)
recs['SPEL'].append(record('SPEL', fid('SPEL', 'throwdagger'), [
    sub('EDID', z('COA_ThrowDaggerHitSpell')), sub('OBND', tsub('spel_firebolt', 'OBND')), sub('ETYP', tsub('spel_firebolt', 'ETYP')),
    sub('SPIT', bytes(sp)), sub('EFID', struct.pack('<I', fid('MGEF', 'throwdagger'))), sub('EFIT', struct.pack('<fII', 20.0, 0, 0))]))
cast_mgef('throwdaggers', 'Throwing Daggers', 1)

# (Dec 15, his pick "Library + real spells") the missiles the game itself flies, so every co-op player sees them: each harmless (our
# code does the harm along the same line), its look a model of real particle systems (tools/fxlib.py)
for vkey, (vmodel, vspeed, vrange) in VIS_MISSILES.items():
    pd = bytearray(tsub('proj_bullet', 'DATA'))
    struct.pack_into('<H', pd, 0, 0x0)                 # a plain magic missile
    struct.pack_into('<f', pd, 4, 0.0)                 # no drop
    struct.pack_into('<f', pd, 8, vspeed)
    struct.pack_into('<f', pd, 12, vrange)
    struct.pack_into('<I', pd, 16, 0); struct.pack_into('<I', pd, 20, 0)
    struct.pack_into('<I', pd, 36, 0); struct.pack_into('<I', pd, 40, 0)
    struct.pack_into('<I', pd, 56, 0); struct.pack_into('<I', pd, 60, 0)
    recs['PROJ'].append(record('PROJ', fid('PROJ', 'vis_' + vkey), [
        sub('EDID', z('COA_Vis_' + vkey)), sub('OBND', tsub('proj_bullet', 'OBND')), sub('MODL', z(vmodel)),
        sub('DATA', bytes(pd)), sub('NAM1', b'\0'), sub('VNAM', struct.pack('<I', 0))]))
    md = bytearray(tsub('mgef_firebolt', 'DATA'))
    struct.pack_into('<I', md, 0, 0x200 | 0x400 | 0x800)
    struct.pack_into('<I', md, 24, 0); struct.pack_into('<I', md, 32, 0)
    struct.pack_into('<I', md, 64, 1); struct.pack_into('<i', md, 68, -1)
    struct.pack_into('<I', md, 72, fid('PROJ', 'vis_' + vkey))
    for off in (76, 92, 96, 100): struct.pack_into('<I', md, off, 0)
    recs['MGEF'].append(record('MGEF', fid('MGEF', 'vis_' + vkey), [
        sub('EDID', z('COA_VisFlight_' + vkey)), sub('MDOB', tsub('mgef_firebolt', 'MDOB')), sub('DATA', bytes(md)), sub('DNAM', z(''))]))
    sp = bytearray(tsub('spel_firebolt', 'SPIT'))
    struct.pack_into('<I', sp, 0, 0); struct.pack_into('<I', sp, 4, 0x1)
    recs['SPEL'].append(record('SPEL', fid('SPEL', 'vis_' + vkey), [
        sub('EDID', z('COA_VisSpell_' + vkey)), sub('OBND', tsub('spel_firebolt', 'OBND')), sub('ETYP', tsub('spel_firebolt', 'ETYP')),
        sub('SPIT', bytes(sp)), sub('EFID', struct.pack('<I', fid('MGEF', 'vis_' + vkey))), sub('EFIT', struct.pack('<fII', 0.0, 0, 0))]))

# (Noah: "replace the Ranger class with the Alchemist") the Alchemist's flasks: each a hand spell (fire-and-forget, self:
# only the throw's animation) - src/Classes.cpp ThrowFlask lobs the flask itself (a tumbling glass flask, tools/flasks.py,
# carrying nothing: where it comes down our code bursts it); the Philosopher's Flask is the class's wonder
cast_mgef('flaskcast', 'Flask', 1)
# (Noah, 2026-11-21: the item descriptions redrafted and approved - every card in one voice, matched to the game as it plays now)
# (Noah, Dec 8-9: the six flasks made new - his picks; each keeps its slot's record, so a save's flasks carry over) slot key, name, card
FLASKS = [('fire', 'Dragonfire Flask', "A wave of dragon's-breath flame rolls across the ground for 3.5 s; the dead it crosses burn."),
          ('frost', 'Stormcaller Flask', 'A storm cloud hangs over where it breaks for 3.5 s, striking the dead below with lightning that stuns.'),
          ('shock', "Draugr's Breath", 'Ancient tomb frost freezes the dead solid for 2 s. The next blow shatters them.'),
          ('poison', 'Aetherium Shard', 'Aetherium shards orbit where it lands for 3.5 s, cutting and slowing all who cross them.'),
          ('sun', 'Gravewell', 'A dark rift drags the dead in for 3.5 s and crushes them.'),
          ('blood', "Thu'um Flask", 'It shatters with Unrelenting Force, hurling every one of the dead back.'),
          ('philosopher', "Catalyst Wand", "Hold attack: a beam of all six blade poisons into up to 3 of the dead - bled, burned, weakened, drained, paralysed and frenzied. Costs a little magicka a second.")]
# (Dec 9: the new bottles - tools/flaskvessels.py) each slot's model name
FLASK_MODEL = {'fire': 'dragonfire', 'frost': 'storm', 'shock': 'draugr', 'poison': 'aetherium', 'sun': 'gravewell', 'blood': 'thuum', 'philosopher': 'philosopher'}
FLASK_TIERS = ' Tier I: the burst reaches 50% wider. Tier II: its kills burst too. Legendary: a greater burst of its own.'
for e, label, text in FLASKS:
    pd = bytearray(tsub('proj_bullet', 'DATA'))
    struct.pack_into('<H', pd, 0, 0x0)                    # a plain magic missile
    struct.pack_into('<f', pd, 4, 1.0)                    # a full lob: it arcs
    struct.pack_into('<f', pd, 8, 1700.0 if e != 'philosopher' else 1500.0)
    struct.pack_into('<I', pd, 16, 0); struct.pack_into('<I', pd, 20, 0)
    struct.pack_into('<I', pd, 36, 0); struct.pack_into('<I', pd, 40, 0)
    struct.pack_into('<I', pd, 56, 0); struct.pack_into('<I', pd, 60, 0)
    recs['PROJ'].append(record('PROJ', fid('PROJ', 'flask_' + e), [
        sub('EDID', z('COA_FlaskProj_' + e)), sub('OBND', tsub('proj_bullet', 'OBND')), sub('MODL', z('CurseOfAlduin\\alchemist\\flask_' + (FLASK_MODEL[e] + '_t0' if e != 'philosopher' else e) + '.nif')),
        sub('DATA', bytes(pd)), sub('NAM1', b'\0'), sub('VNAM', struct.pack('<I', 0))]))
    md = bytearray(tsub('mgef_firebolt', 'DATA'))
    struct.pack_into('<I', md, 0, 0x200 | 0x400 | 0x800)  # not hostile: the flask itself does nothing (its burst is ours)
    struct.pack_into('<I', md, 24, 0); struct.pack_into('<I', md, 32, 0)
    struct.pack_into('<I', md, 64, 1); struct.pack_into('<i', md, 68, -1)
    struct.pack_into('<I', md, 72, fid('PROJ', 'flask_' + e))
    for off in (76, 92, 96, 100): struct.pack_into('<I', md, off, 0)
    recs['MGEF'].append(record('MGEF', fid('MGEF', 'flask_' + e), [
        sub('EDID', z('COA_FlaskFlight_' + e)), sub('MDOB', tsub('mgef_firebolt', 'MDOB')), sub('DATA', bytes(md)), sub('DNAM', z(''))]))
    sp = bytearray(tsub('spel_firebolt', 'SPIT'))
    struct.pack_into('<I', sp, 0, 0); struct.pack_into('<I', sp, 4, 0x1)
    recs['SPEL'].append(record('SPEL', fid('SPEL', 'flask_' + e), [
        sub('EDID', z('COA_FlaskFlightSpell_' + e)), sub('OBND', tsub('spel_firebolt', 'OBND')), sub('ETYP', tsub('spel_firebolt', 'ETYP')),
        sub('SPIT', bytes(sp)), sub('EFID', struct.pack('<I', fid('MGEF', 'flask_' + e))), sub('EFIT', struct.pack('<fII', 0.0, 0, 0))]))
    sp = bytearray(tsub('spel_firebolt', 'SPIT'))
    struct.pack_into('<IIIfIIffI', sp, 0, 100 if e == 'philosopher' else 25, 0x1, 0, 0.0, 1, 0, 0.0, 0.0, 0)  # (its magicka the code spends: the class spells' one cost)
    recs['SPEL'].append(record('SPEL', fid('SPEL', 'throw_' + e), [
        sub('EDID', z('COA_Throw_' + e)), sub('OBND', tsub('spel_firebolt', 'OBND')), sub('FULL', z(label)),
        sub('MDOB', tsub('spel_firebolt', 'MDOB')), sub('ETYP', tsub('spel_firebolt', 'ETYP')),
        sub('DESC', z(text)),
        sub('SPIT', bytes(sp)), sub('EFID', struct.pack('<I', fid('MGEF', 'flaskcast'))), sub('EFIT', struct.pack('<fII', 0.0, 0, 0))]))
# (Noah, 2026-11-05: "Arcane / Spectral" in Blood's place, blue-white) the Destruction ladder's first three rungs and the
# Spellsword's arcane blade: hand spells that only play the cast (cast_mgef) - src/Classes.cpp ArcaneCast does the rest
ARCANE = [('bolt', 'Arcane Bolt', 'A bolt of blue-white arcane light.', 30), ('orb', 'Mana Void', 'An orb of the void. It bursts where it lands and drags the dead in.', 60),
          ('tide', 'Lunar Tide', 'A ring of arcane light bursts out around you and throws the dead back.', 90),
          ('blade1', 'Arcane Edge', 'Each hit of your blade bursts in arcane light.', 20), ('blade2', 'Arcane Brand', 'Each hit of your blade bursts in wide arcane light.', 30),
          ('blade3', 'Arcane Cascade', 'Each hit of your blade bursts in arcane light that leaps to 2 more of the dead.', 40)]
for key, label, text, cost in ARCANE:
    cast_mgef('arcane_' + key, label, 1)
    sp = bytearray(tsub('spel_firebolt', 'SPIT'))
    struct.pack_into('<IIIfIIffI', sp, 0, cost, 0x1, 0, 0.0, 1, 0, 0.5, 0.0, 0)
    recs['SPEL'].append(record('SPEL', fid('SPEL', 'arcane_' + key), [
        sub('EDID', z('COA_Arcane_' + key)), sub('OBND', tsub('spel_firebolt', 'OBND')), sub('FULL', z(label)),
        sub('MDOB', tsub('spel_firebolt', 'MDOB')), sub('ETYP', tsub('spel_firebolt', 'ETYP')), sub('DESC', z(text)),
        sub('SPIT', bytes(sp)), sub('EFID', struct.pack('<I', fid('MGEF', 'arcane_' + key))), sub('EFIT', struct.pack('<fII', 0.0, 0, 0))]))

# (Noah: "I want the flasks to not use mana, and I want it to be an item that you actually throw, not a destruction spell")
# each flask an item in your pack (a potion to Skyrim, so a favourite and a hotkey): used, it is thrown - src/Classes.cpp
# sees it leave your pack, lobs it, and puts it back (an Alchemist's flasks never run out; a short breath between throws)
for e, label, text in FLASKS:
    enit = bytearray(tsub('alch', 'ENIT'))
    struct.pack_into('<iIIfI', enit, 0, 0, 0x1, 0, 0.0, 0)   # value 0, no auto-calc, no addiction, no drinking sound
    recs['ALCH'].append(record('ALCH', fid('ALCH', 'flaskitem_' + e), [
        sub('EDID', z('COA_FlaskItem_' + e)), sub('OBND', tsub('alch', 'OBND')), sub('FULL', z(label)),
        sub('KSIZ', tsub('alch', 'KSIZ')), sub('KWDA', tsub('alch', 'KWDA')), sub('MODL', z('CurseOfAlduin\\alchemist\\flask_' + (FLASK_MODEL[e] + '_held' if e != 'philosopher' else e) + '.nif')),
        sub('YNAM', tsub('alch', 'YNAM')), sub('ZNAM', tsub('alch', 'ZNAM')), sub('DATA', struct.pack('<f', 0.0)),
        sub('ENIT', bytes(enit)), sub('EFID', struct.pack('<I', fid('MGEF', 'flaskcast'))), sub('EFIT', struct.pack('<fII', 0.0, 0, 0))]))
# (Noah: "I want to be able to hold it in my left or right hand with an underhand throwing animation. It should feel like a
# weapon") each flask a weapon held in either hand (a dagger's record, the still flask its model): its attack throws it
# underhand (src/Gun.cpp catches the button and the arm's swing; src/Classes.cpp lobs it) - never used up
# (Noah: the Mutagen Gauntlet made a staff - "Hold attack, staff thrust") its enchantment: concentration, on yourself (nothing
# launched natively), a staff's, free - only so Skyrim plays its staff cast while the attack is held; the beam is ours
# (Noah, Dec 12, 13:18: "The staff cast looks like a restoration spell cast not a staff or wand cast") cast on yourself, Skyrim played
# the self-cast (the restoration look); the Carian Wand's is aimed - the arm thrust out, the wand pointed - and so is this now
cast_mgef('mutagencast', 'Mutagen Beam', 2, aimed=True)
recs['ENCH'].append(record('ENCH', fid('ENCH', 'mutagenstaff'), [
    sub('EDID', z('COA_MutagenStaffEnch')), sub('OBND', bytes(12)), sub('FULL', z('Mutagen Beam')),
    sub('ENIT', struct.pack('<iIIiIIfII', 0, 0x1, 2, 3000, 2, 0x0C, 0.0, 0, 0)),
    sub('EFID', struct.pack('<I', fid('MGEF', 'mutagencast'))), sub('EFIT', struct.pack('<fII', 0.0, 0, 0))]))
for e, label, text in FLASKS:
    subs = []
    if e == 'philosopher':   # (Noah, Dec 10, 22:18: the scythe scrapped - his pick the "Catalyst wand", "One hand, spell in other") Skyrim's
        # staff record, our model (tools/catalystwand.py) and the staff cast held (our enchantment: nothing launched natively); the same
        # form, so old saves keep it - its stream is ours (src/GauntletBeam.inl)
        for name, hx in T['weap_staff']['subs']:
            b = bytes.fromhex(hx)
            if name == 'EDID': b = z('COA_Flask_' + e)
            elif name == 'FULL': b = z('Catalyst Wand')
            elif name == 'MODL': b = z('CurseOfAlduin\\alchemist\\catalystwand.nif')
            elif name == 'EITM': b = struct.pack('<I', fid('ENCH', 'mutagenstaff'))
            elif name == 'EAMT': b = struct.pack('<H', 3000)
            elif name == 'WNAM': b = struct.pack('<I', fid('STAT', '1st_flask_' + e))
            elif name == 'DESC': b = z(text)
            elif name == 'MODT': continue
            elif name == 'DATA': b = struct.pack('<IfH', 0, 1.0, 20)
            subs.append(sub(name, b))
        recs['WEAP'].append(record('WEAP', fid('WEAP', 'flaskweap_' + e), subs))
        continue
    for name, hx in T['weap_daedricdagger']['subs']:
        b = bytes.fromhex(hx)
        if name == 'EDID': b = z('COA_Flask_' + e)
        elif name == 'FULL': b = z(label)
        elif name == 'MODL': b = z('CurseOfAlduin\\alchemist\\gauntlet_hold.nif' if e == 'philosopher' else 'CurseOfAlduin\\alchemist\\flask_' + FLASK_MODEL[e] + '_held.nif')   # (Noah: the Mutagen Gauntlet - "Glowing hand only")
        elif name in ('MODT', 'EITM', 'EAMT'): continue
        elif name == 'DESC': b = z(text + ('' if e == 'philosopher' else ' Never runs out.'))   # (Noah: short - its tier's line added by src/Classes.cpp TickItemCard)
        elif name == 'WNAM': b = struct.pack('<I', fid('STAT', '1st_flask_' + e))
        # (Noah: "it still makes dagger sound effects when drawing ... the alchemist class should have its own combat noises")
        # glass and liquid drawing and putting away (tools/alchsfx.py), no blade's failed-swing or steel impact set
        # (Noah: "the equip and unequip sound ... should be a potion noise, not a high-pitched chime") Skyrim's own potion
        # sounds: picking a potion up and putting it down
        elif name == 'NAM9': b = tsub('alch', 'YNAM')
        elif name == 'NAM8': b = tsub('alch', 'ZNAM')
        elif name in ('TNAM', 'INAM'): b = struct.pack('<I', 0)
        elif name == 'DATA': b = struct.pack('<IfH', 0, 0.5, 0)
        subs.append(sub(name, b))
    recs['WEAP'].append(record('WEAP', fid('WEAP', 'flaskweap_' + e), subs))
# (Noah: "the 10 priest drop weapons") each Dragon Priest's weapon (esp_ids.PRIEST_WEAPONS): Skyrim's own swings for
# its kind - one-handed blades on the dagger's record with a sword's swings, two-handers on the draugr greatsword's
# with a greatsword's or a battleaxe's / warhammer's, the bows on the longbow's (their models stand on the bow rig)
from esp_ids import PRIEST_WEAPONS
PW_KIND = {   # template, animation type, speed, reach, weight, its keywords (WeapType*, VendorItemWeapon)
    'sword': ('weap_daedricdagger', 1, 1.0, 1.0, 12.0, (0x01E711, 0x08F958)),
    'dagger': ('weap_daedricdagger', 2, 1.3, 0.7, 5.0, (0x01E713, 0x08F958)),
    'greatsword': ('weap_draugr_gs', 5, 0.75, 1.3, 18.0, (0x06D931, 0x08F958)),
    'battleaxe': ('weap_draugr_gs', 6, 0.7, 1.3, 24.0, (0x06D932, 0x08F958)),
    'warhammer': ('weap_draugr_gs', 6, 0.65, 1.3, 26.0, (0x06D930, 0x08F958)),
    'mace': ('weap_daedricmace', 4, 0.9, 1.0, 14.0, (0x01E714, 0x08F958)),   # (Dec 7: the Keyhammer, one-handed)
    'bow': ('weap_longbow', 7, 1.0, 1.0, 10.0, (0x01E715, 0x08F958)),
    # (Noah: the scythes - Battle Scythe's models, the MCO scythe moveset) a two-handed axe that carries our scythe keyword: the
    # moveset's DAR folders ask for it (tools/install_scythes), so other battleaxes and warhammers keep their own swings
    'scythe': ('weap_draugr_gs', 6, 0.75, 1.4, 22.0, (0x06D932, 0x08F958, fid('KYWD', 'scythe'))),
}
recs['KYWD'] = [record('KYWD', fid('KYWD', 'scythe'), [sub('EDID', z('COA_WeapTypeScythe')), sub('CNAM', struct.pack('<I', 0x00B0A0C0))])]
# (Noah, Dec 14, B9: "Ring + pips icon" by tier) a keyword for each tier, laid on our tiered weapons in game (src/Kit.cpp Look); the inventory icon's rule reads it
recs['KYWD'] += [record('KYWD', fid('KYWD', f'tier{t}'), [sub('EDID', z(f'COA_Tier{t}')), sub('CNAM', struct.pack('<I', 0x00B0A0C0))]) for t in range(4)]
for _town, (pk, plabel, pmodel, pkind, pdmg, ptext) in PRIEST_WEAPONS.items():
    tmpl, anim, spd, reach, wt, kws = PW_KIND[pkind]
    subs = []
    for name, hx in T[tmpl]['subs']:
        b = bytearray(bytes.fromhex(hx))
        if name == 'EDID': b = z('COA_Priest_' + pk)
        elif name == 'FULL': b = z(plabel)
        elif name == 'MODL': b = z(pmodel if '\\' in pmodel else 'CurseOfAlduin\\priests\\' + pmodel + '.nif')
        elif name in ('MODT', 'EITM', 'EAMT'): continue
        elif name == 'KSIZ': b = struct.pack('<I', len(kws))
        elif name == 'KWDA': b = struct.pack(f'<{len(kws)}I', *kws)
        elif name == 'DESC': b = z(ptext)
        elif name == 'WNAM': b = struct.pack('<I', fid('STAT', '1st_priest_' + pk))
        elif name == 'DATA': b = struct.pack('<IfH', 0, wt, pdmg)
        elif name == 'DNAM':
            if pkind != 'bow': b[0] = anim; struct.pack_into('<ff', b, 4, spd, reach)
        subs.append(sub(name, bytes(b)))
    recs['WEAP'].append(record('WEAP', fid('WEAP', 'priest_' + pk), subs))
# (Noah: the Tablet of Mysteries) its donated weapons (sheet: tablet): Skyrim's own swings for each kind; the fists a hand-to-
# hand weapon (punches, nothing in the hand); the staffs on the staff's record (their casts are ours); the Codex a hand
# spell (its casts are ours, src/Tablet.cpp); the bows' arrows are their uses. Lost if you fall.
TB_KIND = dict(PW_KIND, mace=('weap_daedricmace', 4, 0.9, 1.0, 14.0, (0x01E714, 0x08F958)), fists=('weap_daedricdagger', 0, 1.0, 0.7, 1.0, (0x01E712,)),
               staff=('weap_staff', 8, 1.0, 1.0, 8.0, (0x01E716, 0x08F958)),
               # (Nov 27: the Sweetroll, Lil' Atronach, the Egg Sac) held like the Alchemist's flasks and thrown underhand
               # (src/Tablet.cpp ThrowPress): a dagger's record that never strikes
               throw=('weap_daedricdagger', 2, 1.0, 0.7, 0.5, (0x01E713,)))
# the donated staffs' enchantment: fire and forget, on yourself (nothing launched natively), a staff's, free - only so Skyrim
# plays its staff cast; what it casts is ours (src/Tablet.cpp: the Lanternwick's orb, the Wandering Star)
cast_mgef('tabstaffcast', 'Donated Staff', 1)
recs['ENCH'].append(record('ENCH', fid('ENCH', 'tabstaff'), [
    sub('EDID', z('COA_TabletStaffEnch')), sub('OBND', bytes(12)), sub('FULL', z('Donated Staff')),
    sub('ENIT', struct.pack('<iIIiIIfII', 0, 0x1, 1, 3000, 0, 0x0C, 0.0, 0, 0)),
    sub('EFID', struct.pack('<I', fid('MGEF', 'tabstaffcast'))), sub('EFIT', struct.pack('<fII', 0.0, 0, 0))]))
# (Noah: "Destruction - Carian Wands, one per hand") the wands' enchantment: fire and forget on yourself, free - only so Skyrim
# plays the cast; its Carian bolt is ours (src/Classes.cpp WandCast)
recs['ENCH'].append(record('ENCH', fid('ENCH', 'soulcaller'), [
    sub('EDID', z('COA_SoulcallerEnch')), sub('OBND', bytes(12)), sub('FULL', z('Soul Call')),
    sub('ENIT', struct.pack('<iIIiIIfII', 0, 0x1, 2, 3000, 2, 0x0C, 0.0, 0, 0)),
    sub('EFID', struct.pack('<I', fid('MGEF', 'soulcall'))), sub('EFIT', struct.pack('<fII', 0.0, 0, 0))]))
recs['ENCH'].append(record('ENCH', fid('ENCH', 'carianwand'), [
    sub('EDID', z('COA_CarianWandEnch')), sub('OBND', bytes(12)), sub('FULL', z('Carian Bolt')),
    sub('ENIT', struct.pack('<iIIiIIfII', 0, 0x1, 2, 3000, 2, 0x0C, 0.0, 0, 0)),
    sub('EFID', struct.pack('<I', fid('MGEF', 'wandhold'))), sub('EFIT', struct.pack('<fII', 0.0, 0, 0))]))
# (Noah: "change the summoner class wonder to a staff from the weapons mod and the same casting animation as the staff of magnus" -
# "Soulcaller's Staff") its look Fulcimentum's Glass Staff (src/Classes.cpp SoulcallerLook), its cast ours
_sc = []
for name, hx in T['weap_staff']['subs']:
    b = bytes.fromhex(hx)
    if name == 'EDID': b = z('COA_SoulcallerStaff')
    elif name == 'FULL': b = z("Bonelord's Greatblade")   # (Dec 13: the Necromancer's wonder, his picture's model; a greatsword in game - src/Classes.cpp)
    elif name in ('MODT', 'EAMT'): continue
    elif name == 'EITM': b = struct.pack('<I', fid('ENCH', 'soulcaller'))
    elif name == 'DESC': b = z("Heavy blows fling a wave of shadow through a 10 m line. Every 20 kills a Bonelord rises to fight beside you for 20 s.")
    elif name == 'DATA': b = struct.pack('<IfH', 0, 18.0, 24)   # (a greatsword's weight and blow)
    _sc.append(sub(name, b))
    if name == 'MODL': _sc.append(sub('EAMT', struct.pack('<H', 0)))
recs['WEAP'].append(record('WEAP', fid('WEAP', 'soulcaller'), _sc))
for w in S['tablet']['rows']:
    if w['type'] == 'shield':   # (Nov 27) the Dragonguard Ward-Shield: Skyrim's Blades shield (its record's own data and armature), ours by name
        subs = []
        for name, hx in T['armo_bladesshield']['subs']:
            b = bytes.fromhex(hx)
            if name == 'EDID': b = z('COA_Tablet_' + w['id'])
            elif name == 'FULL': b = z(w['label'])
            elif name == 'MOD2': b = z(w['model'])   # (Dec 23: its card over the inventory showed Skyrim's own Blades shield)
            elif name in ('MO2T', 'BIDS', 'BAMT'): continue
            elif name == 'DESC': b = z(w.get('card', w['power']) + ' Wears with use; lost if you fall.')
            elif name == 'KSIZ': b = struct.pack('<I', 1)
            elif name == 'KWDA': b = struct.pack('<I', 0x0965B2)   # (ArmorShield only: not for sale)
            subs.append(sub(name, b))
        recs['ARMO'].append(record('ARMO', fid('ARMO', 'tab_' + w['id']), subs))
for w in S['tablet']['rows']:
    if w['type'] in ('book', 'shield'): continue
    tmpl, anim, spd, reach, wt, kws = TB_KIND[w['type']]
    desc = w.get('card', w['power']) + ' Wears with use; lost if you fall.'   # (Noah, 2026-11-12: "short and to the point")
    subs = []
    for name, hx in T[tmpl]['subs']:
        b = bytearray(bytes.fromhex(hx))
        if name == 'EDID': b = z('COA_Tablet_' + w['id'])
        elif name == 'FULL': b = z(w['label'])
        elif name == 'MODL':
            if not w['model']: continue
            b = z(w['model'])
        elif name in ('MODT', 'EAMT', 'BIDS', 'BAMT', 'INAM'): continue
        elif name == 'EITM':
            if w['type'] != 'staff': continue
            b = struct.pack('<I', fid('ENCH', 'carianwand' if w['id'] == 'wanderstar' else 'tabstaff'))   # (its cast is ours: the orb; the Wandering Star a held wand's cast)
        elif name == 'KSIZ': b = struct.pack('<I', len(kws))
        elif name == 'KWDA': b = struct.pack(f'<{len(kws)}I', *kws)
        elif name == 'DESC': b = z(desc)
        elif name == 'WNAM':
            if not (w.get('model') and (not w.get('look') or w['model'].lower().startswith('curseofalduin\\classweap'))): continue
            b = struct.pack('<I', fid('STAT', '1st_tab_' + w['id']))   # (its first-person model: the item menu shows it by this)
        elif name == 'DATA': b = struct.pack('<IfH', 0, wt, 0 if w['type'] == 'throw' else 20)
        elif name == 'DNAM':
            if w['type'] not in ('bow', 'staff'): b[0] = anim; struct.pack_into('<ff', b, 4, spd, reach)
        subs.append(sub(name, bytes(b)))
    recs['WEAP'].append(record('WEAP', fid('WEAP', 'tab_' + w['id']), subs))
# (Noah: "real hand wraps or elemental brass knuckles") the fists' gloves: worn in the hands' slot (33) with the weapon, on
# every race the belt lantern's armour piece is, their first-person model the hands' own (tools/tabletgloves.py)
LANTERN_RACES = '40370100 3a880800 41370100 3c880800 3d7a0900 42370100 3d880800 d87c0600 ba820a00 43370100 40880800 44370100 44880800 45370100 45880800 0a761000 46370100 94870800 47370100 b9820a00 48370100 46880800 49370100 84880800'
for w in S['tablet']['rows']:
    if not w.get('gloves'): continue
    third, first = w['gloves']
    recs['ARMA'].append(record('ARMA', fid('ARMA', 'tabglove_' + w['id']), [sub('EDID', z('COA_TabletGlovesAA_' + w['id'])), sub('BOD2', struct.pack('<II', 1 << 3, 2)),
        sub('RNAM', struct.pack('<I', 0x19)), sub('DNAM', bytes.fromhex('0a0a00000000000000000000')),
        sub('MOD2', z(third)), sub('MOD3', z(third)), sub('MOD4', z(first)), sub('MOD5', z(first))] +
        [sub('MODL', bytes.fromhex(h)) for h in LANTERN_RACES.split()]))
    recs['ARMO'].append(record('ARMO', fid('ARMO', 'tabglove_' + w['id']), [sub('EDID', z('COA_TabletGloves_' + w['id'])), sub('OBND', struct.pack('<6h', -6, -6, 0, 6, 6, 6)),
        sub('FULL', z(w['label'])), sub('MOD2', z(w['show'])), sub('BOD2', struct.pack('<II', 1 << 3, 2)), sub('RNAM', struct.pack('<I', 0x19)),
        sub('KSIZ', struct.pack('<I', 1)), sub('KWDA', struct.pack('<I', 0x08F95B)),   # (ArmorClothing)
        sub('DESC', z(w.get('card', w['power']) + ' Wears with use; lost if you fall.')),   # (Noah, 2026-11-12: "short and to the point")
        sub('MODL', struct.pack('<I', fid('ARMA', 'tabglove_' + w['id']))), sub('DATA', struct.pack('<If', 0, 0.5)), sub('DNAM', struct.pack('<I', 0))]))
pd = bytearray(tsub('proj_arrow', 'DATA'))
recs['PROJ'].append(record('PROJ', fid('PROJ', 'tab_arrow'), [
    sub('EDID', z('COA_TabletArrowProj')), sub('OBND', tsub('proj_arrow', 'OBND')), sub('FULL', z('Donated Arrow')),
    sub('MODL', z('Weapons\\Iron\\IronArrowProjectile.nif')), sub('DATA', bytes(pd)), sub('NAM1', b'\0'), sub('VNAM', tsub('proj_arrow', 'VNAM'))]))
recs['AMMO'].append(record('AMMO', fid('AMMO', 'tab_arrow'), [
    sub('EDID', z('COA_TabletArrow')), sub('OBND', tsub('ammo_iron', 'OBND')), sub('FULL', z('Donated Arrow')),
    sub('MODL', z('Weapons\\Iron\\IronArrow.nif')), sub('YNAM', tsub('ammo_iron', 'YNAM')), sub('ZNAM', tsub('ammo_iron', 'ZNAM')),
    sub('KSIZ', tsub('ammo_iron', 'KSIZ')), sub('KWDA', tsub('ammo_iron', 'KWDA')), sub('DATA', struct.pack('<IIfIf', fid('PROJ', 'tab_arrow'), 0x4, 12.0, 0, 0.0))]))
for w in S['tablet']['rows']:
    if w['type'] != 'book': continue
    md = bytearray(tsub('mgef_firebolt', 'DATA'))
    # (its chapters are ours, src/Tablet.cpp: no firebolt) cast on yourself, fire and forget, no projectile, no burst, no
    # fire in the hand or on the struck
    for off, val in ((72, 0), (76, 0), (80, 1), (84, 0), (92, 0), (96, 0), (100, 0)): struct.pack_into('<I', md, off, val)
    if w['id'] == 'apocrypha':   # (Noah, Nov 29: its Green Mist curling round the casting hand while it's readied - tools/spellmenu.py)
        struct.pack_into('<I', md, 92, fid('ARTO', 'apoc_hand'))
    _mdob = struct.pack('<I', fid('STAT', 'sm_' + w['id'])) if ('STAT', 'sm_' + w['id']) in IDS else tsub('mgef_firebolt', 'MDOB')   # (Nov 29: its own model in the Magic menu)
    recs['MGEF'].append(record('MGEF', fid('MGEF', 'tab_' + w['id']), [
        sub('EDID', z('COA_TabletMgef_' + w['id'])), sub('FULL', z(w['label'])), sub('MDOB', _mdob), sub('DATA', bytes(md)),
        sub('DNAM', z(''))]))
    sp = bytearray(tsub('spel_firebolt', 'SPIT'))
    struct.pack_into('<I', sp, 0, 0)   # (no magicka: its pages are its cost)
    struct.pack_into('<II', sp, 16, 1, 0)   # (fire and forget, on yourself: the chapter goes where you aim, src/Tablet.cpp)
    recs['SPEL'].append(record('SPEL', fid('SPEL', 'tab_' + w['id']), [
        sub('EDID', z('COA_Tablet_' + w['id'])), sub('OBND', tsub('spel_firebolt', 'OBND')), sub('FULL', z(w['label'])),
        sub('MDOB', _mdob), sub('ETYP', tsub('spel_firebolt', 'ETYP')),
        sub('DESC', z(w.get('card', w['power']) + ' Wears with use; lost if you fall.')),   # (Noah, 2026-11-12: "short and to the point")
        sub('SPIT', bytes(sp)), sub('EFID', struct.pack('<I', fid('MGEF', 'tab_' + w['id']))), sub('EFIT', struct.pack('<fII', 0.0, 0, 0))]))
# (Noah: the Summoner's new wonder, "Horn of the Violet Wyrm: an undead bone dragon that lands and fights beside you") a hand spell
# at 100 magicka: src/Classes.cpp calls the dragon up itself (Skyrim's skeletal dragon) and keeps it on the ground
sp = bytearray(tsub('spel_firebolt', 'SPIT'))
struct.pack_into('<IIIfIIffI', sp, 0, 100, 0x1, 0, 0.25, 1, 0, 0.0, 0.0, 0)
recs['SPEL'].append(record('SPEL', fid('SPEL', 'bonehorn'), [
    sub('EDID', z('COA_BoneThroneHorn')), sub('OBND', tsub('spel_firebolt', 'OBND')), sub('FULL', z('Call of the Violet Wyrm')),
    sub('MDOB', tsub('spel_firebolt', 'MDOB')), sub('ETYP', tsub('spel_firebolt', 'ETYP')),
    sub('DESC', z('')),   # (retired: the Soulcaller's Staff is the Summoner's wonder now)
    sub('SPIT', bytes(sp)), sub('EFID', struct.pack('<I', fid('MGEF', 'wyrmcall'))), sub('EFIT', struct.pack('<fII', 0.0, 0, 0))]))
sp = bytearray(tsub('spel_firebolt', 'SPIT'))
struct.pack_into('<IIIfIIffI', sp, 0, 0, 0x1, 0, 0.0, 1, 0, 0.0, 0.0, 0)   # no magicka (a throw spends stamina), no charge, fire-and-forget, self
recs['SPEL'].append(record('SPEL', fid('SPEL', 'throwdaggers'), [
    sub('EDID', z('COA_ThrowingDaggers')), sub('OBND', tsub('spel_firebolt', 'OBND')), sub('FULL', z('Throwing Daggers')),
    sub('MDOB', tsub('spel_firebolt', 'MDOB')), sub('ETYP', tsub('spel_firebolt', 'ETYP')),
    sub('DESC', z('')),   # (retired with the Ranger)
    sub('SPIT', bytes(sp)), sub('EFID', struct.pack('<I', fid('MGEF', 'throwdaggers'))), sub('EFIT', struct.pack('<fII', 0.0, 0, 0))]))

# ---- the Echo Altar's roll (src/Shops.cpp): each column's rune stone strikes the heart stone with Skyrim's own lightning
# bolt beam (Skyrim.esm ShockBoltAim, its MAGShock02 impacts), cast from a marker at the stone to a marker in the heart;
# ShockDamageFFAimed's data with no sounds (Shops plays a vanilla trap bolt once, on each strike), no harm, no hit art
md = bytearray(bytes.fromhex('050820100000c03f00000000140000002a00000000000000687c05000ad7233c677c05000000000019000000000000000000003f00000000cdcccc3d0000003f05000000180000009c8e0500000000000100000002000000190000009b8e050000000000d99e05000000803f000000000000803f000000000000000000000000000000000000000000000000000000000000000000000000'))
struct.pack_into('<I', md, 0, 0x200 | 0x400 | 0x800)  # not hostile, no magnitude / duration / area
struct.pack_into('<f', md, 4, 0.0)
struct.pack_into('<I', md, 32, 0); struct.pack_into('<I', md, 36, 0)   # no shaders on what it touches
struct.pack_into('<I', md, 64, 1); struct.pack_into('<i', md, 68, -1)  # script archetype: does nothing itself
struct.pack_into('<I', md, 80, 1); struct.pack_into('<I', md, 84, 2)    # fire-and-forget, aimed
for off in (88, 92, 96): struct.pack_into('<I', md, off, 0)             # no second value, casting art or hit art
recs['MGEF'].append(record('MGEF', fid('MGEF', 'altarbeam'), [
    sub('EDID', z('COA_AltarBeam')), sub('FULL', z('Altar Beam')), sub('MDOB', bytes.fromhex('a5350400')), sub('DATA', bytes(md)), sub('DNAM', z(''))]))
recs['SPEL'].append(record('SPEL', fid('SPEL', 'altarbeam'), [
    sub('EDID', z('COA_AltarBeamSpell')), sub('OBND', tsub('spel_firebolt', 'OBND')), sub('FULL', z('Altar Beam')),
    sub('MDOB', bytes.fromhex('a5350400')), sub('ETYP', tsub('spel_firebolt', 'ETYP')), sub('DESC', z('')),
    sub('SPIT', struct.pack('<IIIfIIffI', 0, 0x1, 0, 0.0, 1, 2, 0.0, 0.0, 0)), sub('EFID', struct.pack('<I', fid('MGEF', 'altarbeam'))), sub('EFIT', struct.pack('<fII', 0.0, 0, 0))]))

# ---- (Noah, 2026-11-26: "come up with a kit that I could use to test everything in all of the different tiers of weapons") the
# Tester's Kit: a lesser power that does nothing itself - src/TesterKit.cpp opens its menus when it's cast, and gives it to you
# only while Data/SKSE/Plugins/CurseOfAlduin_Test.ini is there
cast_mgef('testerkit', "Tester's Kit", 1)
recs['SPEL'].append(record('SPEL', fid('SPEL', 'testerkit'), [
    sub('EDID', z('COA_TesterKit')), sub('OBND', tsub('spel_firebolt', 'OBND')), sub('FULL', z("Tester's Kit")),
    sub('MDOB', struct.pack('<I', fid('STAT', 'sm_testerkit'))), sub('ETYP', struct.pack('<I', 0x025BEE)),
    sub('DESC', z('Any class at any tier, the night at any round, god mode and points, the dead on call and any trial.')),
    sub('SPIT', struct.pack('<IIIfIIffI', 0, 0x1, 3, 0.0, 1, 0, 0.0, 0.0, 0)),   # free, a lesser power, fire-and-forget, self
    sub('EFID', struct.pack('<I', fid('MGEF', 'testerkit'))), sub('EFIT', struct.pack('<fII', 0.0, 0, 0))]))

# ---- (Noah: each class its own wonder) the Destruction class's Tome of the Six Fires: a spell that does nothing itself -
# Classes::OnCast looses the six element ladders' top spells when it is cast
cast_mgef('tomecast', 'Six Fires', 1)   # (Noah: 100 magicka, no cooldown)
recs['SPEL'].append(record('SPEL', fid('SPEL', 'wonder_tome'), [
    sub('EDID', z('COA_WonderTomeSixFires')), sub('OBND', tsub('spel_firebolt', 'OBND')), sub('FULL', z('Tome of the Six Fires')),
    sub('MDOB', tsub('spel_firebolt', 'MDOB')), sub('ETYP', tsub('spel_firebolt', 'ETYP')),
    sub('DESC', z('')),   # (retired: the Staff of Magnus is the Battle-mage's wonder now)
    sub('SPIT', struct.pack('<IIIfIIffI', 100, 0x1, 0, 0.25, 1, 0, 0.0, 0.0, 0)), sub('EFID', struct.pack('<I', fid('MGEF', 'tomecast'))), sub('EFIT', struct.pack('<fII', 0.0, 0, 0))]))

# ---- the cities' shouts (sheet: shouts): our own words of power, a voice spell per word count (it does nothing
# itself: Gun::Shout does the effect when the spell is cast), recovery per word count
cast_mgef('shoutcast', 'Thu\'um', 1)
for h in S['shouts']['rows']:
    for n in range(3):
        recs['WOOP'].append(record('WOOP', fid('WOOP', f"shout_{h['id']}_{n}"), [
            sub('EDID', z(f"COA_Word_{h['id']}_{n}")), sub('FULL', z(h['words'][n])), sub('TNAM', z(h['translations'][n]))]))
        sp = struct.pack('<IIIfIIffI', 0, 0x1, 11, 0.0, 1, 0, 0.0, 0.0, 0)   # free, voice, fire-and-forget, self
        recs['SPEL'].append(record('SPEL', fid('SPEL', f"shout_{h['id']}_{n}"), [
            sub('EDID', z(f"COA_ShoutSpell_{h['id']}_{n}")), sub('OBND', tsub('spel_firebolt', 'OBND')), sub('FULL', z(h['label'])),
            sub('ETYP', struct.pack('<I', 0x025BEE)), sub('DESC', z('')), sub('SPIT', sp),
            sub('EFID', struct.pack('<I', fid('MGEF', 'shoutcast'))), sub('EFIT', struct.pack('<fII', 0.0, 0, 0))]))
    snam = [sub('SNAM', struct.pack('<IIf', fid('WOOP', f"shout_{h['id']}_{n}"), fid('SPEL', f"shout_{h['id']}_{n}"), float(h['recovery'][n]))) for n in range(3)]
    recs['SHOU'].append(record('SHOU', fid('SHOU', h['id']), [sub('EDID', z('COA_Shout_' + h['id'])), sub('FULL', z(h['label'])), sub('DESC', z(h['text'] + '.'))] + snam))

# ---- Bond II's shout (src/Movement.cpp Updraft): a whirlwind lifts you high, then you open the glider. Every word
# count does the same; taught whole when the bond is bought
UPDRAFT_WORDS = [('VEN', 'Wind'), ('GAAR', 'Unleash'), ('NOS', 'Strike')]
for n, (w, tr) in enumerate(UPDRAFT_WORDS):
    recs['WOOP'].append(record('WOOP', fid('WOOP', f'updraft_{n}'), [sub('EDID', z(f'COA_Word_updraft_{n}')), sub('FULL', z(w)), sub('TNAM', z(tr))]))
    sp = struct.pack('<IIIfIIffI', 0, 0x1, 11, 0.0, 1, 0, 0.0, 0.0, 0)
    recs['SPEL'].append(record('SPEL', fid('SPEL', f'updraft_{n}'), [
        sub('EDID', z(f'COA_ShoutSpell_updraft_{n}')), sub('OBND', tsub('spel_firebolt', 'OBND')), sub('FULL', z("Dragon's Updraft")),
        sub('ETYP', struct.pack('<I', 0x025BEE)), sub('DESC', z('')), sub('SPIT', sp),
        sub('EFID', struct.pack('<I', fid('MGEF', 'shoutcast'))), sub('EFIT', struct.pack('<fII', 0.0, 0, 0))]))
recs['SHOU'].append(record('SHOU', fid('SHOU', 'updraft'), [sub('EDID', z('COA_Shout_updraft')), sub('FULL', z("Dragon's Updraft")),
    sub('DESC', z('A whirlwind lifts you high into the air. Open your glider and your dragon carries you.'))] +
    [sub('SNAM', struct.pack('<IIf', fid('WOOP', f'updraft_{n}'), fid('SPEL', f'updraft_{n}'), 5.0)) for n in range(3)]))

# ---- (Noah, 2026-11-23: Dance of Death out - "Tiny Terrors" in its place, on the same records) the dead within 60 m
# shrink to knee height for 20 s and hit like toddlers; every word count does the same (Director::TinyTerrors); once a
# wave; learned when Solitude's altar wakes (the Bards' city)
DANCE_WORDS = [('MAL', 'Small'), ('DIIL', 'Dead'), ('KROH', 'Weak')]
for n, (w, tr) in enumerate(DANCE_WORDS):
    recs['WOOP'].append(record('WOOP', fid('WOOP', f'dance_{n}'), [sub('EDID', z(f'COA_Word_dance_{n}')), sub('FULL', z(w)), sub('TNAM', z(tr))]))
    sp = struct.pack('<IIIfIIffI', 0, 0x1, 11, 0.0, 1, 0, 0.0, 0.0, 0)
    recs['SPEL'].append(record('SPEL', fid('SPEL', f'dance_{n}'), [
        sub('EDID', z(f'COA_ShoutSpell_dance_{n}')), sub('OBND', tsub('spel_firebolt', 'OBND')), sub('FULL', z('Tiny Terrors')),
        sub('ETYP', struct.pack('<I', 0x025BEE)), sub('DESC', z('')), sub('SPIT', sp),
        sub('EFID', struct.pack('<I', fid('MGEF', 'shoutcast'))), sub('EFIT', struct.pack('<fII', 0.0, 0, 0))]))
recs['SHOU'].append(record('SHOU', fid('SHOU', 'dance'), [sub('EDID', z('COA_Shout_dance')), sub('FULL', z('Tiny Terrors')),
    sub('DESC', z("The common dead within 60 m shrink to knee height for 20 s, hit like toddlers and fall to a single blow. Dragons, elites and bosses are untouched. Once a wave."))] +
    [sub('SNAM', struct.pack('<IIf', fid('WOOP', f'dance_{n}'), fid('SPEL', f'dance_{n}'), 5.0)) for n in range(3)]))

SCRAFT = {r['id']: r for r in S['spellcraft']['rows']}
def arto(key, model, kind):
    recs['ARTO'].append(record('ARTO', fid('ARTO', key), [sub('EDID', z('COA_Art_' + key)), sub('OBND', struct.pack('<6h', -20, -20, -20, 20, 20, 20)),
        sub('MODL', z(model)), sub('DNAM', struct.pack('<I', kind))]))
# (Noah: "The Aura needs to look like a super Saiyan around the player but not blinding thats fully animated" - "Flame Cloak")
# Skyrim's Flame Cloak hung on you as a hit effect's art (src/Classes.cpp TickArmour paints it in the class's colour)
# (Noah, Nov 29: every spell its own animated model in the Magic menu, as Skyrim's Fire Bolt has - tools/spellmenu.py, one per
# ladder and rung; src/SpellMenu.cpp hangs them on the Echo Altar's spells, the other mods' too)
for _sm in sorted(k for (kind, k) in IDS if kind == 'STAT' and k.startswith('sm_')):
    recs['STAT'].append(record('STAT', fid('STAT', _sm), [sub('EDID', z('COA_SpellMenu_' + _sm[3:])), sub('OBND', struct.pack('<6h', -30, -30, -30, 30, 30, 30)),
        sub('MODL', z('CurseOfAlduin\\spellmenu\\' + _sm[3:] + '.nif')), sub('DNAM', struct.pack('<fI', 90.0, 0))]))
arto('apoc_hand', 'CurseOfAlduin\\spellmenu\\apocrypha_hand.nif', 0)   # (the Grasp of Apocrypha's Green Mist on the casting hand)
arto('armaura', 'dlc01\\magic\\dlc01_sunaurabodyfx.nif', 1)   # (then: "too overwhelming" - "Dawnguard Sun Aura")
arto('armembers', 'CurseOfAlduin\\fx\\aura_embers.nif', 1)
# (Noah, Dec 9: the Alchemist's flasks replaced by six ingredient hand spells, tools/esp_ids.py ALCH_SPELLS) each a hand spell that
# casts with Skyrim's own casting, its hand wearing Skyrim's own spell art; a tap only plays the cast (src/AlchSpells.inl throws the
# salts, the bolt, the cloud), a held one pours Skyrim's own spray as Flames pours its fire (a flame-type stream, harmless - the
# poison, frost and drain are ours, src/AlchSpells.inl)
from esp_ids import ALCH_SPELLS
arto('alch_ward', 'magic\\wardbodyfx.nif', 1)   # (Vampire Dust at Legendary: its overflow held as a ward round you)
for key, label, text, cast, cost, elem, hand, stream, at in ALCH_SPELLS:
    arto('alch_' + key, hand, 0)
    if stream:
        pd = bytearray(tsub('proj_bullet', 'DATA'))
        struct.pack_into('<H', pd, 2, 0x08)                    # a flame-type stream (concentration)
        struct.pack_into('<f', pd, 4, 0.0); struct.pack_into('<f', pd, 8, 1400.0); struct.pack_into('<f', pd, 12, 520.0)
        struct.pack_into('<I', pd, 16, 0); struct.pack_into('<I', pd, 20, 0)
        struct.pack_into('<I', pd, 36, 0); struct.pack_into('<I', pd, 40, 0)
        recs['PROJ'].append(record('PROJ', fid('PROJ', 'alchstream_' + key), [
            sub('EDID', z('COA_AlchStream_' + key)), sub('OBND', tsub('proj_bullet', 'OBND')), sub('MODL', z(stream)),
            sub('DATA', bytes(pd)), sub('NAM1', b'\0'), sub('VNAM', struct.pack('<I', 0))]))
    md = bytearray(tsub('mgef_firebolt', 'DATA'))
    struct.pack_into('<I', md, 0, 0x200 | 0x400 | 0x800)  # no magnitude/duration/area; not hostile itself (our code strikes)
    struct.pack_into('<f', md, 4, 0.0)
    struct.pack_into('<I', md, 24, 0); struct.pack_into('<I', md, 32, 0); struct.pack_into('<I', md, 36, 0)
    struct.pack_into('<I', md, 64, 1); struct.pack_into('<i', md, 68, -1)   # script archetype: does nothing itself
    struct.pack_into('<I', md, 72, 0)
    struct.pack_into('<I', md, 76, 0)
    struct.pack_into('<I', md, 80, cast)               # 1 fire-and-forget, 2 concentration
    struct.pack_into('<I', md, 84, 0)                  # on yourself (Dec 21, his pick: Skyrim's own self-cast - these are the blade poisons now)
    for off in (96, 100, 108, 116): struct.pack_into('<I', md, off, 0)
    struct.pack_into('<I', md, 92, fid('ARTO', 'alch_' + key) if hand else 0)   # its hand's look (Skyrim's own spell art; none for Deathbell - its puff is ours)
    _mdob = struct.pack('<I', fid('STAT', f'sm_alchemist_{key}_1')) if ('STAT', f'sm_alchemist_{key}_1') in IDS else tsub('mgef_firebolt', 'MDOB')
    recs['MGEF'].append(record('MGEF', fid('MGEF', 'alch_' + key), [
        sub('EDID', z('COA_Alch_' + key)), sub('FULL', z(label)), sub('MDOB', _mdob), sub('DATA', bytes(md)), sub('DNAM', z(''))]))
    sp = bytearray(tsub('spel_firebolt', 'SPIT'))
    struct.pack_into('<IIIfIIffI', sp, 0, cost, 0x1, 0, 0.0, cast, 0, 0.35 if cast == 1 else 0.0, 0.0, 0)
    recs['SPEL'].append(record('SPEL', fid('SPEL', 'alch_' + key), [
        sub('EDID', z('COA_Alch_' + key)), sub('OBND', tsub('spel_firebolt', 'OBND')), sub('FULL', z(label)),
        sub('MDOB', _mdob), sub('ETYP', tsub('spel_firebolt', 'ETYP')), sub('DESC', z(text)),
        sub('SPIT', bytes(sp)), sub('EFID', struct.pack('<I', fid('MGEF', 'alch_' + key))), sub('EFIT', struct.pack('<fII', 0.0, 0, 0))]))

# (Noah, Dec 11: the Battle-mage's six spells, tools/esp_ids.py DEST_SPELLS) made as the Alchemist's are: Skyrim's own casting and hand art;
# a tap only plays the cast, a held one is held (what each does is ours: src/DestSpells.inl)
from esp_ids import DEST_SPELLS
for key, label, text, cast, cost, elem, hand, stream, at in DEST_SPELLS:
    arto('dest_' + key, hand, 0)
    md = bytearray(tsub('mgef_firebolt', 'DATA'))
    struct.pack_into('<I', md, 0, 0x200 | 0x400 | 0x800)
    struct.pack_into('<f', md, 4, 0.0)
    struct.pack_into('<I', md, 24, 0); struct.pack_into('<I', md, 32, 0); struct.pack_into('<I', md, 36, 0)
    struct.pack_into('<I', md, 64, 1); struct.pack_into('<i', md, 68, -1)
    # (Noah, Dec 11: "Skyrim's real projectiles") Ice Lance launches Skyrim's own Ice Spike spear, Chain Lightning pours Sparks' own
    # lightning beam; the rest through our modelless carriers (their flight drawn by src/DestSpells.inl)
    # (Dec 11, his pick "Bigger and slower": the spear now ours, flown slower and larger - src/DestSpells.inl; the beam Lightning
    # Bolt's thicker one in place of Sparks')
    # (Dec 11, filmed: Lightning Bolt's beam drew nothing poured as a held spell - Chain Lightning's beam is laid by src/DestSpells.inl)
    _native = {}   # (Dec 22: both beams ours, hung on the hand - src/MageSpells.inl; before:   # (Dec 11, his pick B from the reel: Skyrim's own Sparks beam; Dec 12 the Sunbeam Auriel's)
    struct.pack_into('<I', md, 72, _native.get(key) or fid('PROJ', 'castheld' if cast == 2 else 'castbolt')); struct.pack_into('<I', md, 76, 0)
    struct.pack_into('<I', md, 80, cast)
    struct.pack_into('<I', md, 84, 2)                  # aimed through a carrier with no model (Dec 11: the throw and hold animations)
    for off in (96, 100, 108, 116): struct.pack_into('<I', md, off, 0)
    struct.pack_into('<I', md, 92, fid('ARTO', 'dest_' + key))
    _mdob = struct.pack('<I', fid('STAT', f'sm_destruction_{key}_1')) if ('STAT', f'sm_destruction_{key}_1') in IDS else tsub('mgef_firebolt', 'MDOB')
    recs['MGEF'].append(record('MGEF', fid('MGEF', 'dest_' + key), [
        sub('EDID', z('COA_Dest_' + key)), sub('FULL', z(label)), sub('MDOB', _mdob), sub('DATA', bytes(md)), sub('DNAM', z(''))]))
    sp = bytearray(tsub('spel_firebolt', 'SPIT'))
    struct.pack_into('<IIIfIIffI', sp, 0, cost, 0x1, 0, 0.0, cast, 2, 0.35 if cast == 1 else 0.0, 0.0, 0)
    recs['SPEL'].append(record('SPEL', fid('SPEL', 'dest_' + key), [
        sub('EDID', z('COA_Dest_' + key)), sub('OBND', tsub('spel_firebolt', 'OBND')), sub('FULL', z(label)),
        sub('MDOB', _mdob), sub('ETYP', tsub('spel_firebolt', 'ETYP')), sub('DESC', z(text)),
        sub('SPIT', bytes(sp)), sub('EFID', struct.pack('<I', fid('MGEF', 'dest_' + key))), sub('EFIT', struct.pack('<fII', 0.0, 0, 0))]))
# (Noah, Dec 15: the Spellsword's six touches, tools/esp_ids.py SWORD_SPELLS) made as the Battle-mage's are: a tap that plays the throw cast
# through the modelless carrier (what the palm strike and the imbued blade do is ours: src/SwordSpells.inl)
from esp_ids import SWORD_SPELLS, NECRO_SUMMONS, PACT
def _hand_spell(pre, key, label, text, cast, cost, hand_fid, mdob_key, school=None, power=False):
    md = bytearray(tsub('mgef_firebolt', 'DATA'))
    if school is not None:   # (Dec 16, his: "the necromancers spells show up as destruction") its own school, no fire resistance
        struct.pack_into('<ii', md, 12, school, -1)
    struct.pack_into('<I', md, 0, 0x200 | 0x400 | 0x800)
    struct.pack_into('<f', md, 4, 0.0)
    struct.pack_into('<I', md, 24, 0); struct.pack_into('<I', md, 32, 0); struct.pack_into('<I', md, 36, 0)
    struct.pack_into('<I', md, 64, 1); struct.pack_into('<i', md, 68, -1)
    struct.pack_into('<I', md, 72, fid('PROJ', 'castheld' if cast == 2 else 'castbolt')); struct.pack_into('<I', md, 76, 0)
    struct.pack_into('<I', md, 80, cast)
    struct.pack_into('<I', md, 84, 2)
    for off in (96, 100, 108, 116): struct.pack_into('<I', md, off, 0)
    struct.pack_into('<I', md, 92, hand_fid)
    if power:   # (a lesser power, spoken with the shout button: on yourself, nothing carried, no hand)
        struct.pack_into('<I', md, 72, 0); struct.pack_into('<I', md, 84, 0); struct.pack_into('<ii', md, 12, -1, -1)
    _mdob = struct.pack('<I', fid('STAT', mdob_key)) if ('STAT', mdob_key) in IDS else tsub('mgef_firebolt', 'MDOB')
    recs['MGEF'].append(record('MGEF', fid('MGEF', pre + key), [
        sub('EDID', z('COA_' + pre + key)), sub('FULL', z(label)), sub('MDOB', _mdob), sub('DATA', bytes(md)), sub('DNAM', z(''))]))
    sp = bytearray(tsub('spel_firebolt', 'SPIT'))
    struct.pack_into('<IIIfIIffI', sp, 0, cost, 0x1, 0, 0.0, cast, 2, 0.35 if cast == 1 else 0.0, 0.0, 0)
    if power: struct.pack_into('<IIIfIIffI', sp, 0, 0, 0x1, 3, 0.0, 1, 0, 0.0, 0.0, 0)
    recs['SPEL'].append(record('SPEL', fid('SPEL', pre + key), [
        sub('EDID', z('COA_' + pre + key)), sub('OBND', tsub('spel_firebolt', 'OBND')), sub('FULL', z(label)),
        sub('MDOB', _mdob), sub('ETYP', struct.pack('<I', 0x00025BEE) if power else tsub('spel_firebolt', 'ETYP')), sub('DESC', z(text)),
        sub('SPIT', bytes(sp)), sub('EFID', struct.pack('<I', fid('MGEF', pre + key))), sub('EFIT', struct.pack('<fII', 0.0, 0, 0))]))
for key, label, text, cast, cost, elem, hand, stream, at in SWORD_SPELLS:
    arto('sword_' + key, hand, 0)
    _hand_spell('sword_', key, label, text, cast, cost, 0, f'sm_spellsword_touch_{key}_1', power=True)   # (Dec 22: the Doomcaller's shouts; the sheet's ladder names are the touches' old ones, their ids kept)
# (Noah, Dec 15: the Necromancer's six undead, tools/esp_ids.py NECRO_SUMMONS) each a tap cast (the throw, its hand in Skyrim's dark
# paralysis art); what it calls up and for how long is ours (src/NecroSummons.inl) - each tier's creature our own record on Skyrim's own
arto('necro_hand', 'CurseOfAlduin\\fx\\summon_hand.nif', 0)   # (Dec 21: "The necromancer should use the Skyrim conjuration look and portal" - Skyrim's own summoning hand, tools/necrolook.py portal; Dec 16's reanimate hand before)
for key, label, text, cost, tiers, at in NECRO_SUMMONS:
    _hand_spell('necro_', key, label, text, 1, cost, fid('ARTO', 'necro_hand'), f'sm_summoner_undead_{key}_1', school=19)   # Conjuration
    if not tiers[0]: continue
    for t, tmpl in enumerate(tiers):
        acbs = bytearray(tsub('npc_draugr', 'ACBS'))
        struct.pack_into('<I', acbs, 0, 0x4010)
        # (Dec 16, his test: the ghost "a normal guy casting spells", the wolves running off and roaming) their factions, AI and
        # packages no longer the template's: ours - aggressive, foolhardy, helps friends and allies, following you (Skyrim's
        # HowlSummonedWolfFollowPlayer); the ghosts Skyrim's own ghost warriors, not bandit mages
        struct.pack_into('<H', acbs, 18, 0x1F3F & ~(0x4 | 0x10 | 0x20 | (0x8 if key == 'draugr' else 0)))   # (Dec 23, his game: your own draugr shouted you off your feet, Fus Ro Da - no shouts for them)
        recs['NPC_'].append(record('NPC_', fid('NPC_', f'necro_{key}_{t}'), [sub('EDID', z(f'COA_Necro_{key}_{t}')), sub('OBND', tsub('npc_draugr', 'OBND')), sub('ACBS', bytes(acbs)),
             sub('TPLT', struct.pack('<I', tmpl)), sub('RNAM', tsub('npc_draugr', 'RNAM')), sub('AIDT', struct.pack('<8BIII', 1, 4, 50, 0, 0, 2, 0, 0, 0, 0, 0)),
             sub('PKID', struct.pack('<I', 0x0010ACD1)), sub('CNAM', tsub('npc_draugr', 'CNAM')), sub('FULL', z({'wolves': 'Spectral Wolf'}.get(key, label.replace('Raise ', '')))), sub('DATA', b''), sub('DNAM', tsub('npc_draugr', 'DNAM')),
             sub('NAM5', tsub('npc_draugr', 'NAM5')), sub('NAM6', struct.pack('<f', 1.0)), sub('NAM7', tsub('npc_draugr', 'NAM7')),
             sub('NAM8', tsub('npc_draugr', 'NAM8')), sub('QNAM', tsub('npc_draugr', 'QNAM'))]))
# (Dec 15: Bound Pact - each kind of undead out lends you its gift, an ability of ours, given and taken by src/NecroSummons.inl)
for key, (av, mag) in PACT.items():
    md = bytearray(tsub('mgef_firebolt', 'DATA'))
    struct.pack_into('<I', md, 0, 0x2)                 # recover (its gift goes when it is taken)
    struct.pack_into('<f', md, 4, 0.0)
    struct.pack_into('<I', md, 24, 0); struct.pack_into('<I', md, 32, 0); struct.pack_into('<I', md, 36, 0)
    struct.pack_into('<I', md, 64, 0); struct.pack_into('<i', md, 68, av)   # a value modifier of that actor value
    struct.pack_into('<I', md, 72, 0); struct.pack_into('<I', md, 76, 0)
    struct.pack_into('<I', md, 80, 0); struct.pack_into('<I', md, 84, 0)   # constant, on yourself
    for off in (92, 96, 100, 108, 116): struct.pack_into('<I', md, off, 0)
    recs['MGEF'].append(record('MGEF', fid('MGEF', 'pact_' + key), [
        sub('EDID', z('COA_Pact_' + key)), sub('FULL', z('Bound Pact')), sub('MDOB', tsub('mgef_firebolt', 'MDOB')), sub('DATA', bytes(md)), sub('DNAM', z(''))]))
    sp = bytearray(tsub('spel_firebolt', 'SPIT'))
    struct.pack_into('<IIIfIIffI', sp, 0, 0, 0x1, 4, 0.0, 0, 0, 0.0, 0.0, 0)   # an ability, constant, self
    recs['SPEL'].append(record('SPEL', fid('SPEL', 'pact_' + key), [
        sub('EDID', z('COA_Pact_' + key)), sub('OBND', tsub('spel_firebolt', 'OBND')), sub('FULL', z('Bound Pact')),
        sub('MDOB', tsub('mgef_firebolt', 'MDOB')), sub('ETYP', tsub('spel_firebolt', 'ETYP')), sub('DESC', z('')),
        sub('SPIT', bytes(sp)), sub('EFID', struct.pack('<I', fid('MGEF', 'pact_' + key))), sub('EFIT', struct.pack('<fII', mag, 0, 0))]))
   # (Nov 27 final: the armour look "Embers" - tools/auraembers.py, painted in the class's colour)
for r in SCRAFT.values():
    arto('fx_' + r['id'] + '_hand', 'CurseOfAlduin\\fx\\' + r['id'] + '_hand.nif', 0)          # magic casting art
    recs['STAT'].append(record('STAT', fid('STAT', 'fx_' + r['id'] + '_orb'), [sub('EDID', z('COA_Orb_' + r['id'])), sub('OBND', struct.pack('<6h', -30, -30, -30, 30, 30, 30)),
        sub('MODL', z('CurseOfAlduin\\fx\\' + r['id'] + '_icon.nif')), sub('DNAM', struct.pack('<fI', 90.0, 0))]))  # the Magic menu shows the spell's logo
    data = bytearray(tsub('ligh', 'DATA')); c = int(r['color'], 16)
    struct.pack_into('<I', data, 4, 160); struct.pack_into('<BBBB', data, 8, c >> 16, (c >> 8) & 255, c & 255, 0)
    recs['LIGH'].append(record('LIGH', fid('LIGH', 'fx_' + r['id'] + '_light'), [sub('EDID', z('COA_SpellLight_' + r['id'])), sub('OBND', tsub('ligh', 'OBND')), sub('DATA', bytes(data)), sub('FNAM', struct.pack('<f', 1.0))]))
for n in ('iceshell', 'roots', 'burn', 'poison'):
    arto('fx_' + n, 'CurseOfAlduin\\fx\\status_' + n + '.nif', 1)                             # magic hit effect art
for _k in (1, 2, 3):   # (Noah, Dec 8: "Sizzle on the zombie" - the sickle's acid hissing and smoking on the struck, tools/acidlook2.py)
    for _b in ('', '_big'):
        arto(f'acidsizzle_{_k}{_b}', f'CurseOfAlduin\\fx\\acid_sizzle_{_k}{_b}.nif', 1)
arto('fx_portal', 'CurseOfAlduin\\fx\\portal_red.nif', 1)        # (the night's dead come through a conjuring portal: KittyVFX - Portals' summon mesh, in the Curse's red -
arto('fx_portal_big', 'CurseOfAlduin\\fx\\portal_red_big.nif', 1)  #  tools/modelconv/fxtint, shipped with the Party Pack; elites and bosses get the big one)
# (Noah: "remake the staff - a green orb, three meters of splash damage, one-time damage that sets the target for the
# summons") the Conjurer's Staff's bolt: Skyrim's own staff cast launching the frostbite spider's green spit; it does next
# to nothing itself - Classes::ConjurerStaffHit does the damage round it and marks the target
md = bytearray(tsub('mgef_firebolt', 'DATA'))
struct.pack_into('<I', md, 24, 0)                     # no light
struct.pack_into('<I', md, 32, 0)                     # no hit shader
struct.pack_into('<I', md, 72, 0x0004600A)            # MAGSpiderSpitProjectile: a green glob
struct.pack_into('<I', md, 76, 0)                     # no explosion (ours is the splash)
for off in (92, 96, 100): struct.pack_into('<I', md, off, 0)   # no fire in the hand, no fire on the target
recs['MGEF'].append(record('MGEF', fid('MGEF', 'conjurerbolt'), [
    sub('EDID', z('COA_ConjurerBolt')), sub('FULL', z("Conjurer's Bolt")), sub('MDOB', tsub('mgef_firebolt', 'MDOB')), sub('DATA', bytes(md)), sub('DNAM', z(''))]))
for w in S['weapons']['rows']:
    kind = w.get('kind', 'wand')
    if kind == 'wand':
        # enchantment: concentration, aimed, staff-type, free (infinite casts)
        # staff cast (point and release), aimed: Skyrim launches the wand's own element bolt from the tip
        if w.get('nativeEnch'):
            # (Noah: the Falmer staffs cast for real) Skyrim's own staff spell - its projectile, its staff casting animation -
            # with the vanilla staff's effects (Skyrim.esm MGEFs), free of charge; our code adds its numbers on the hit
            enit = struct.pack('<iIIiIIfII', 0, 0x1, 1, 3000, 2, 0x0C, 0.35, 0, 0)  # fire-and-forget, aimed, staff enchantment, free; (Noah: "30% shorter charge on all staffs") 0.35 s, was 0.5
            effs = []
            for mg, mag, area, dur in w['nativeEnch']:
                mgid = fid('MGEF', mg[5:]) if mg.startswith('ours:') else int(mg, 16)
                effs += [sub('EFID', struct.pack('<I', mgid)), sub('EFIT', struct.pack('<fII', float(mag), area, dur))]
            recs['ENCH'].append(record('ENCH', fid('ENCH', w['id']), [
                sub('EDID', z('COA_WandEnch_' + w['id'])), sub('OBND', bytes(12)), sub('FULL', z(w['label'])), sub('ENIT', enit)] + effs))
        else:
            enit = struct.pack('<iIIiIIfII', 0, 0x1, 1, 3000, 0, 0x0C, 0.0, 0, 0)  # fire-and-forget, self (nothing launched natively), staff enchantment, free
            recs['ENCH'].append(record('ENCH', fid('ENCH', w['id']), [
                sub('EDID', z('COA_WandEnch_' + w['id'])), sub('OBND', bytes(12)), sub('FULL', z(w['label'])), sub('ENIT', enit),
                sub('EFID', struct.pack('<I', fid('MGEF', 'wandcast'))), sub('EFIT', struct.pack('<fII', 0.0, 0, 0))]))  # staff cast look only: the bolt is ours (one per click)
        subs = []
        for name, hx in T['weap_staff']['subs']:
            b = bytes.fromhex(hx)
            if name == 'EDID': b = z('COA_Wand_' + w['id'])
            elif name == 'FULL': b = z(w['label'])
            elif name == 'MODL': b = z(w['standinModel'])
            elif name == 'EITM': b = struct.pack('<I', fid('ENCH', w['id']))
            elif name == 'EAMT': b = struct.pack('<H', 3000)
            elif name == 'WNAM': b = struct.pack('<I', fid('STAT', '1st_' + w['id']))
            elif name in ('MODT', 'DESC'): continue
            elif name == 'DATA': b = struct.pack('<IfH', 0, 1.0, 0)
            # DNAM stays Skyrim's staff (a mace grip left the staff at the feet in third person, unseen in first):
            # Skyrim's own staff cast never plays; our code animates the charge, the thrust and the shot.
            subs.append(sub(name, b))
        recs['WEAP'].append(record('WEAP', fid('WEAP', w['id']), subs))
    elif kind == 'bow':
        # elemental bows: Skyrim's bow (draw animation, nocked arrow) with our model; arrows fly as elemental bolts.
        # Damage 0 on bow and arrow: our code does the hits (the arrow is the look).
        pd = bytearray(tsub('proj_arrow', 'DATA'))
        struct.pack_into('<f', pd, 4, 0.0)                 # no drop: flies straight where you aim
        struct.pack_into('<f', pd, 8, 5200.0)              # speed
        struct.pack_into('<I', pd, 16, int(w['arrowLight'], 16))   # glows in flight
        recs['PROJ'].append(record('PROJ', fid('PROJ', 'arrow_' + w['id']), [
            sub('EDID', z('COA_ArrowProj_' + w['id'])), sub('OBND', tsub('proj_arrow', 'OBND')), sub('FULL', z(w['label'] + ' Arrow')),
            sub('MODL', z(w['arrowFlight'])), sub('DATA', bytes(pd)), sub('NAM1', b'\0'), sub('VNAM', tsub('proj_arrow', 'VNAM'))]))
        ad = struct.pack('<IIfIf', fid('PROJ', 'arrow_' + w['id']), 0x4, 0.0, 0, 0.0)   # projectile, flags (arrow, not bolt), damage, value, weight
        recs['AMMO'].append(record('AMMO', fid('AMMO', 'arrow_' + w['id']), [
            sub('EDID', z('COA_Arrow_' + w['id'])), sub('OBND', tsub('ammo_iron', 'OBND')), sub('FULL', z(w['label'] + ' Arrow')),
            sub('MODL', z(w['arrowModel'])), sub('YNAM', tsub('ammo_iron', 'YNAM')), sub('ZNAM', tsub('ammo_iron', 'ZNAM')),
            sub('KSIZ', tsub('ammo_iron', 'KSIZ')), sub('KWDA', tsub('ammo_iron', 'KWDA')), sub('DATA', ad)]))
        subs = []
        for name, hx in T['weap_longbow']['subs']:
            b = bytes.fromhex(hx)
            if name == 'EDID': b = z('COA_Bow_' + w['id'])
            elif name == 'FULL': b = z(w['label'])
            elif name == 'MODL': b = z(w['standinModel'])
            elif name == 'WNAM': b = struct.pack('<I', fid('STAT', '1st_' + w['id']))
            elif name in ('MODT', 'DESC'): continue
            elif name == 'DATA': b = struct.pack('<IfH', 0, 1.0, 0)
            subs.append(sub(name, b))
        recs['WEAP'].append(record('WEAP', fid('WEAP', w['id']), subs))
    else:
        # tomes and grimoires: a spell in the hand (fire-and-forget), magicka is spent by our code per shot
        cast_mgef('hand_' + w['id'], w['label'], 1)
        if w['id'] in SCRAFT:  # the ten spells: their own glow on the hands, light and spell-menu orb (tools/spellfx.py)
            m = recs['MGEF'][-1]
            body = bytearray(m[24:])
            i = 0
            while i < len(body):
                name = bytes(body[i:i + 4]); ln = struct.unpack_from('<H', body, i + 4)[0]
                if name == b'DATA':
                    struct.pack_into('<I', body, i + 6 + 24, fid('LIGH', 'fx_' + w['id'] + '_light'))   # casting light
                    struct.pack_into('<I', body, i + 6 + 92, 0)     # no casting art: the code turns a ball of the spell in each hand (Spellcraft.inl)
                    struct.pack_into('<I', body, i + 6 + 108, 0)    # (nor dual-cast art)
                if name == b'MDOB':
                    struct.pack_into('<I', body, i + 6, fid('STAT', 'fx_' + w['id'] + '_orb'))          # the spell menu shows its logo
                i += 6 + ln
            recs['MGEF'][-1] = m[:24] + bytes(body)
        sp = bytearray(tsub('spel_firebolt', 'SPIT'))
        struct.pack_into('<IIIfIIffI', sp, 0, int(round(w.get('mana', 0) or 0)), 0x1, 0, 0.0, 1, 0, 0.0, 0.0, 0)  # its real magicka cost shown in the Magic menu (the code spends it; the engine's own charge is handed back), fire-and-forget (one push per click), self
        recs['SPEL'].append(record('SPEL', fid('SPEL', 'hand_' + w['id']), [
            sub('EDID', z('COA_Hand_' + w['id'])), sub('OBND', tsub('spel_firebolt', 'OBND')), sub('FULL', z(w['label'])),
            sub('MDOB', struct.pack('<I', fid('STAT', 'fx_' + w['id'] + '_orb')) if w['id'] in SCRAFT else tsub('spel_firebolt', 'MDOB')), sub('ETYP', tsub('spel_firebolt', 'ETYP')), sub('DESC', z('')),
            sub('SPIT', bytes(sp)), sub('EFID', struct.pack('<I', fid('MGEF', 'hand_' + w['id']))), sub('EFIT', struct.pack('<fII', 0.0, 0, 0))]))
        # a WEAP still exists (kept form id, box/wall display); never handed out
        subs = []
        for name, hx in T['weap_staff']['subs']:
            b = bytes.fromhex(hx)
            if name == 'EDID': b = z('COA_Tome_' + w['id'])
            elif name == 'FULL': b = z(w['label'])
            elif name == 'MODL': b = z(w['standinModel'])
            elif name == 'WNAM': b = struct.pack('<I', fid('STAT', '1st_' + w['id']))
            elif name in ('MODT', 'DESC', 'EITM', 'EAMT'): continue
            elif name == 'DATA': b = struct.pack('<IfH', 0, 1.0, 0)
            subs.append(sub(name, b))
        recs['WEAP'].append(record('WEAP', fid('WEAP', w['id']), subs))

# the Echo Altar's bows (sheets/bows.json): Skyrim's bow (its draw animation - and any bow animation mod), our model, an
# arrow on the string; the shot that does the work is ours (src/Bows.inl: the element's energy arrow, its trail and burst),
# the bow's own arrow (no damage) flies beside it so there is an arrow to see
# (Noah's download: Elemental Arrows, by its author) each bow's arrow: the quiver model on the string and at the hip, the
# flight model the one you see fly - it flies with our energy shot (same speed, no drop), harmless, so the arrow is seen
BOW_TIERS = {  # what each reforge adds (src/Bows.inl OnHit/Impact; every tier's impact is the last one, grown)
    'fire': 'Base: burns. I Flare Shot: bursts into a fireball. II Scorch Arrow: Scorch bursts where it strikes. III Immolation: a full draw seeks the nearest of the dead and Immolate engulfs them.',
    'frost': 'Base: slows. I Deep Freeze: freezes solid. II Flash Freeze: Flash Freeze where it strikes, and the frozen burst into shards. III Throat of the World: a full draw seeks the nearest of the dead and bursts into killing cold.',
    'shock': 'Base: leaps to one more. I Chain Lightning: leaps to three. II Finger of the Mountain: lightning from the strike, and the struck shock those round them. III Electrocution: a full draw casts Electrocute and leaves a storm ball hunting the dead.',
    'wind': 'Base: knocks back. I Gale Burst: the dead round its impact are hurled back. II Cyclone Arrow: a whirlwind where it lands. III Cinder Gale: a full draw hurls every one of the dead round it far away inside a Cinder Storm.',
    'sun': 'Base: sears and staggers. I Radiant Burst: light bursts round it. II Solar Flare: Solar Flare bursts from the strike. III Eclipse: a full draw casts Eclipse and a tornado of sunfire hunts the dead.',
    'blood': 'Base: heals you a little. I Hemorrhage: they bleed. II Vampiric Bolt: a bolt of blood feeds you from the strike. III Blood Lance: a full draw seeks the dead with Blood Lance, and kills burst into orbs of blood.'}
NOCK = {'fire': 'flaming', 'frost': 'frost', 'shock': 'thunder', 'wind': 'swarm', 'sun': 'gust', 'blood': 'crimson'}
for bw in S['bows']['rows']:
    pd = bytearray(tsub('proj_arrow', 'DATA'))
    struct.pack_into('<f', pd, 4, 0.0)                 # no drop
    struct.pack_into('<f', pd, 8, 4800.0)              # speed: alongside our energy shot (src/Bows.inl Fire)
    struct.pack_into('<f', pd, 12, 9000.0)             # range
    struct.pack_into('<I', pd, 16, 0)                  # no light
    recs['PROJ'].append(record('PROJ', fid('PROJ', 'bowarrow_' + bw['id']), [
        sub('EDID', z('COA_BowArrowProj_' + bw['id'])), sub('OBND', tsub('proj_arrow', 'OBND')), sub('FULL', z(bw['label'] + ' Arrow')),
        sub('MODL', z('CurseOfAlduin\\arrows\\arrow' + NOCK[bw['element']] + 'flight.nif')), sub('DATA', bytes(pd)), sub('NAM1', b'\0'), sub('VNAM', tsub('proj_arrow', 'VNAM'))]))
    ad = struct.pack('<IIfIf', fid('PROJ', 'bowarrow_' + bw['id']), 0x4, 0.0, 0, 0.0)   # projectile, flags (an arrow, not a bolt), damage 0
    recs['AMMO'].append(record('AMMO', fid('AMMO', 'bowarrow_' + bw['id']), [
        sub('EDID', z('COA_BowArrow_' + bw['id'])), sub('OBND', tsub('ammo_iron', 'OBND')), sub('FULL', z(bw['label'] + ' Arrow')),
        sub('MODL', z('CurseOfAlduin\\arrows\\arrow' + NOCK[bw['element']] + 'quiver.nif')), sub('YNAM', tsub('ammo_iron', 'YNAM')), sub('ZNAM', tsub('ammo_iron', 'ZNAM')),
        sub('KSIZ', tsub('ammo_iron', 'KSIZ')), sub('KWDA', tsub('ammo_iron', 'KWDA')), sub('DATA', ad)]))
    subs = []
    for name, hx in T['weap_longbow']['subs']:
        b = bytes.fromhex(hx)
        if name == 'EDID': b = z('COA_Bow_' + bw['id'])
        elif name == 'FULL': b = z(bw['label'])
        elif name == 'MODL': b = z('CurseOfAlduin\\bow\\' + bw['id'] + '.nif')
        elif name == 'WNAM': b = struct.pack('<I', fid('STAT', '1st_bow_' + bw['id']))
        elif name == 'MODT': continue
        elif name == 'DESC': b = z('')   # (retired: bows left the loot pool)
        elif name == 'DATA': b = struct.pack('<IfH', 0, 1.0, 0)
        subs.append(sub(name, b))
    recs['WEAP'].append(record('WEAP', fid('WEAP', 'bow_' + bw['id']), subs))

# (Noah: "replace the madness sword ... replace the rift blade with the new white sword ... change the shadowflame mace to be a
# shadowflame sword with a model from one of our mods ... destruction should get an elemental upgradable sword too") the four
# class swords are Kv's Crystal Sword (its four colours; the Party Pack carries its models and textures loose), on the
# Madness Sword's record (a one-handed sword); the Dragon Slayer is its white greatsword on the Draugr greatsword's. Their tier
# looks are the bv_* enchantments below; their abilities src/Classes.cpp (the tier ladder)
def crystal_weapon(key, edid, full, model, first, desc, data, tmpl='weap_madness', speed=None):
    subs = []
    for name, hx in T[tmpl]['subs']:
        b = bytes.fromhex(hx)
        if name == 'EDID': b = z(edid)
        elif name == 'FULL': b = z(full)
        elif name == 'MODL': b = z(model)
        elif name in ('MODT', 'EITM', 'EAMT'): continue
        elif name == 'DESC': b = z(desc)
        elif name == 'KSIZ' and tmpl == 'weap_madness': b = struct.pack('<I', 2)
        elif name == 'KWDA' and tmpl == 'weap_madness': b = bytes.fromhex(hx)[:8]
        elif name == 'WNAM': b = struct.pack('<I', fid('STAT', first))
        elif name == 'DATA': b = struct.pack('<IfH', *data)
        elif name == 'DNAM' and speed: b = bytearray(b); struct.pack_into('<f', b, 4, speed); b = bytes(b)
        subs.append(sub(name, b))
        if name == 'MODL': subs.append(sub('EAMT', struct.pack('<H', 0)))   # (no charge bar: its looks never run down)
    if tmpl == 'weap_draugr_gs' and not any(n == 'WNAM' for n, _ in T[tmpl]['subs']):
        subs.append(sub('WNAM', struct.pack('<I', fid('STAT', first))))
    recs['WEAP'].append(record('WEAP', fid('WEAP', key), subs))
KV = 'kv\\crystalsword\\'
# (Noah: "all of the swords needs real work and attention to detail for inventory view and descriptions") what each sword is
# and what each of its tiers does - its description, and (TIER_TEXT) the tier's own line on the item card
SWORD_DESC = {   # (Noah, 2026-11-12: "update all the weapons descriptions so they are short and to the point"; each tier's line added by src/Classes.cpp TickItemCard)
    'radiant': "The Necromancer's scythe of bone and shadow, swung in two hands.",   # (Dec 13: his picture's model)
    'carian': "The Battle-mage's wand, held in either hand. Hold attack to cast: a magic pebble, a fast crystal that strikes hard, twice a second.",
    'alch': "The Alchemist's sickle, its green-glass edge dripping acid. Swung in either hand; the other stays free for a spell.",
    'ss_none': "The Doomcaller's greatsword, black stone in a dark iron frame, the old words cut down its blade. Each kill with it takes 2 s off a cooling shout.",
    'slayer': "Hits lay Golden Fire: twice a fire's burn for 5 s. Light: a golden fireball. Heavy: golden fireballs on the dead within 20 m for 5 s. Double damage to dragons.",
}
TIER_TEXT = {   # (the look's enchantment on the item card: what this tier adds)
    'radiant': ("Death Mark: light blows mark the dead for 10 s - marked, they take 25% more damage.", "Soul Rip: a heavy tears the soul from every marked one within 8 m; each heals you.", "Soul-fed Blade: ten souls ripped ignite the scythe for 8 s - every hit marks and rips."),   # (Dec 13: the Necromancer's scythe)
    'carian': ("The pebble ricochets from the one it strikes to two more nearby.", "A storm of pebbles: four a second while held, each bouncing once.", "Hold for the Arcane Ray: a thin, steady ray of blue light that burns through every one of the dead along it."),
    'alch': ("Hooking Slash: each light blow coats the dead in acid - acid burn: damage over time for 5 s.", "Acid Ball: a light swing throws a glob of acid that bursts 5 m round - a quarter of a zombie's health and the 5 s acid burn (every 2 s).", "Acid Shockwave: a heavy blow sends a ring of acid 5 m round you - half a zombie's health and the 5 s acid burn (every 5 s)."),
    'ss': ("Light attacks fire bolts of that element.", "Heavy attacks raise a tornado that casts your spell on all it hits.", "Heavy attacks raise a great tornado."),
    'slayer': ("Light: golden fireballs. Heavy: a rain of golden fireballs.",) * 3,
}
TIER_NAME = {'radiant': 'Void Light', 'carian': 'Carian Sorcery', 'alch': 'Acid', 'ss': 'Spellbound', 'slayer': 'Golden Dragonfire'}
# (Noah: "use the swords from Light Greatswords"; "make them required") the swords are Light Greatswords' own models, read from
# that mod (a requirement): the class swords drawn at 85% by src/Classes.cpp (one-handed), the Bane and the Slayer as they are
LGS = {'radiant': 'silver', 'carian': 'stahlrim', 'shadowflame': 'daedric', 'spellbound': 'nordic', 'bane': 'dragonbone', 'slayer': 'akaviri'}
def lgs(k): return f'Light Greatswords\\{LGS[k]}\\LightGreatsword.nif'
BANE = 'CurseOfAlduin\\wonder\\bane.nif'   # (Dec 14: Alduin's Bane from his Picture 1, in Light Greatswords' Dragonbone's place)
# (Noah: "hang them at the hip") the four class swords: our copies sheathed at the hip (src/ArmorForge.cpp BuildHipBlades)
def hip(k): return f'CurseOfAlduin\\hipblades\\{LGS[k]}.nif'
crystal_weapon('riftblade', 'COA_Riftblade', "Necromancer's Scythe", hip('radiant'), '1st_riftblade',
    SWORD_DESC['radiant'],
    (900, 10.0, 10))
crystal_weapon('carianblade', 'COA_CarianBlade', 'Carian Wand', hip('carian'), '1st_kvblue',
    SWORD_DESC['carian'],
    (900, 10.0, 10))

crystal_weapon('alchknife', 'COA_AlchemistKnife', "Herbalist's Sickle", hip('shadowflame'), '1st_mace',
    SWORD_DESC['alch'],
    (900, 10.0, 10))


# (Noah: "the weapon effects when upgrading should enhance the current detail - the Riftblade is black and red with a red
# ember breathing effect: make that brighter or a different colour") the Riftblade's fire enchantment's own shader,
# three times over: brighter and steadier each tier; from Tier II its embers fly off the blade; Legendary burns gold-white
# into crimson (src/Kit.cpp swaps the blade's enchantment to its tier's)
RIFT_TIERS = [
    dict(persist=0.75, pulse=0.6, particles=False),
    dict(persist=0.95, pulse=0.45, particles=True, birth=55.0, alpha=(0.05, 0.30, 0.05), scale2=8.0, keys=((255, 236, 210), (255, 190, 130), (250, 140, 80))),
    dict(persist=1.15, pulse=0.3, particles=True, birth=95.0, alpha=(0.10, 0.55, 0.10), scale2=10.0, life=0.75, keys=((255, 250, 235), (255, 196, 70), (235, 50, 40)), edge=(255, 70, 30)),
]
for n, t in enumerate(RIFT_TIERS, start=1):
    d = bytearray(tsub('efsh_enchfire', 'DATA'))
    if t['particles']: d[0] &= ~0x08                       # its embers on (the vanilla shader keeps them off)
    struct.pack_into('<f', d, 0x20, t['persist'])           # the fill's glow, brighter
    struct.pack_into('<f', d, 0x24, t['pulse'])             # its breathing, steadier
    if t['particles']:
        struct.pack_into('<f', d, 0x7C, t['birth'])
        struct.pack_into('<fff', d, 0xC8, *t['alpha'])
        struct.pack_into('<f', d, 0xB0, t['scale2'])
        for k, rgb in enumerate(t['keys']): d[0xBC + 4 * k:0xBC + 4 * k + 3] = bytes(rgb)
        if 'life' in t: struct.pack_into('<f', d, 0x84, t['life'])
    if 'edge' in t:
        d[0x38:0x3B] = bytes(t['edge'])
    subs = [sub('EDID', z(f'COA_RiftShader{n}'))]
    for name, hx in T['efsh_enchfire']['subs']:
        if name == 'EDID': continue
        subs.append(sub(name, bytes(d) if name == 'DATA' else bytes.fromhex(hx)))
    recs['EFSH'].append(record('EFSH', fid('EFSH', f'riftshader{n}'), subs))
    md = bytearray(tsub('mgef_enchfire', 'DATA'))
    struct.pack_into('<I', md, 36, fid('EFSH', f'riftshader{n}'))   # its enchantment shader: ours
    recs['MGEF'].append(record('MGEF', fid('MGEF', f'riftfire{n}'), [sub('EDID', z(f'COA_RiftFire{n}')), sub('FULL', z('Fire Damage')), sub('MDOB', tsub('mgef_enchfire', 'MDOB')),
        sub('KSIZ', tsub('mgef_enchfire', 'KSIZ')), sub('KWDA', tsub('mgef_enchfire', 'KWDA')), sub('DATA', bytes(md)), sub('DNAM', z('Burns the target for <mag> points.'))]))
    recs['ENCH'].append(record('ENCH', fid('ENCH', f'riftfire{n}'), [sub('EDID', z(f'COA_RiftEnch{n}')), sub('OBND', bytes(12)), sub('FULL', z('Fire Damage')),
        sub('ENIT', tsub('ench_fire05', 'ENIT')), sub('EFID', struct.pack('<I', fid('MGEF', f'riftfire{n}'))), sub('EFIT', tsub('ench_fire05', 'EFIT'))]))

# (Noah: "use the Madness Sword for the Spellsword's weapon") Saints & Seducers' Madness Sword as a record of our own: its
# stats and look, its first-person model a static of ours, so the class needs only the model and its textures (the
# Party Pack carries them loose), not the Creation Club plugin itself
MAD_GLOW = [  # its tiers: the blade's own fire, brighter each tier (src/Kit.cpp TickMadGlow); no damage of its own
    # (Noah: "make it look like it's flaming in a dark red color") dark red flame from the base blade up, hotter each tier
    dict(persist=1.0, pulse=0.4, particles=True, birth=70.0, alpha=(0.08, 0.45, 0.08), scale2=8.0, fill=(170, 20, 12), keys=((255, 120, 60), (200, 30, 15), (90, 0, 0)), edge=(200, 25, 10)),
    dict(persist=1.1, pulse=0.35, particles=True, birth=100.0, alpha=(0.10, 0.55, 0.10), scale2=9.5, fill=(190, 25, 14), keys=((255, 140, 70), (215, 35, 18), (100, 0, 0)), edge=(220, 30, 12)),
    dict(persist=1.3, pulse=0.3, particles=True, birth=140.0, alpha=(0.12, 0.65, 0.12), scale2=11.0, life=0.8, fill=(215, 35, 18), keys=((255, 170, 90), (230, 45, 20), (120, 0, 0)), edge=(240, 40, 15)),
]
# (the audit: the Madness Sword's first-person static pointed at Saints & Seducers' model - Creation Club content, never required: gone)
crystal_weapon('madness', 'COA_MadnessSword', 'Word-Wall Blade', hip('spellbound'), '1st_kvred',
    SWORD_DESC['ss_none'],
    (900, 10.0, 10))

# (Noah: "make the Dragon Slayer sword one-handed ... use the sword I attached") the Spellsword's wonder: a one-handed sword (the
# Madness Sword's record) with the Ayleid Crystal Saber's model (tools/wonderprops.py slayer); its spell-on-hit, lightning
# slashes and tier in src/Classes.cpp and src/WonderProps.inl
# (Noah, 2026-11-20: approved "our own Dragon Slayer" - tools/dragonslayer.py) our dragonbone sword; (2026-11-21) two-handed, its own
# greatsword record as it is (src/Classes.cpp SlayerLook no longer gives it a katana's look)
SLAYER_NIF = 'CurseOfAlduin\\slayer\\dragonslayer.nif'
crystal_weapon('slayer', 'COA_DragonSlayer', 'Dragon Slayer', SLAYER_NIF, '1st_slayer',
    SWORD_DESC['slayer'],
    (6000, 16.0, 26), 'weap_draugr_gs', 0.75 * 1.5)   # (Noah: "make 2hand attacks faster by 50% only while holding those 2 weapons")
# (Noah, 2026-11-21: Destruction's wonder, "Spectral Javelin" - in place of the Staff of Magnus, which Skyrim gives anyone) a
# one-handed record held as a spear and carried on the back (tools/wyrmspine.py); its throw, charge, blast and ricochet are
# src/Classes.cpp's (TickJavelin) - its attack is never swung
crystal_weapon('javelin', 'COA_WyrmspineJavelin', 'Spectral Javelin', 'CurseOfAlduin\\wyrmspine\\wyrmspine.nif', '1st_javelin',
    "Hold attack to charge, let go to throw: a blast that slows the dead for 5 s. It leaps on to up to 3 more, then flies home, cutting all in its way.",
    (6000, 8.0, 30))

# (Noah: "I want the armor kits for all classes to stay the same visually through all the upgrades ... the upgraded version
# to make the item look enchanted") each class's set glows with its colour from Tier I, stronger each tier (Classes::TickArmour
# lays it on you): Summoner violet, Destruction ember-orange, Alchemist green, Spellsword blue
# (Noah, 2026-11-08: "give the player an aura when the armor is upgraded" - "faint to blazing", in the class's colour) the glow
# grows into an aura: Tier I a faint sheen; Tier II wisps of the class's light rise off you; Tier III a full aura of them;
# each Ascend (up to three steps) burns brighter and thicker - Skyrim's own enchantment shader (its flame-wisp particles)
ARM_COL = [((150, 90, 255), (210, 170, 255)), ((255, 110, 30), (255, 190, 110)), ((90, 230, 60), (190, 255, 150)), ((80, 150, 255), (170, 210, 255))]
for c, (fill, edge) in enumerate(ARM_COL):
    for t in (1, 2, 3, 4, 5, 6):
        d = bytearray(tsub('efsh_enchpurple', 'DATA'))
        g = min(1.0, 0.16 + 0.11 * t)
        d[0x10:0x13] = bytes(min(255, int(x * g)) for x in fill)               # its fill, brighter each step
        d[0x38:0x3B] = bytes(min(255, int(x * min(1.0, 0.4 + 0.12 * t))) for x in edge)   # its edge glow
        struct.pack_into('<f', d, 0x20, 0.75 + 0.15 * t)                    # (persistence)
        struct.pack_into('<f', d, 0x24, max(0.1, 0.5 - 0.08 * t))           # (pulse)
        if t < 2: d[0] = d[0] | 0x08                                        # Tier I: no wisps yet
        else:
            d[0] = d[0] & ~0x08
            struct.pack_into('<f', d, 0x7C, (12.0, 40.0, 55.0, 70.0, 90.0)[t - 2])   # wisps born a second: a few, then a blaze
            struct.pack_into('<f', d, 0x84, 1.4 + 0.15 * (t - 2))           # (each lives ~1.5 s)
            struct.pack_into('<f', d, 0x88, 0.4)
            struct.pack_into('<f', d, 0x8C, 3.0)                            # (off the body)
            struct.pack_into('<3f', d, 0x94, 0.0, 0.0, 6.0 + 2.0 * t)       # (and up)
            struct.pack_into('<3f', d, 0xA0, 0.0, 0.0, 18.0 + 4.0 * t)      # (rising faster as they go)
            struct.pack_into('<2f', d, 0xAC, 1.5 + 0.3 * t, 5.0 + 1.2 * t)  # (their size: born small, swelling)
            for k, rgb in enumerate((edge, fill, tuple(x // 3 for x in fill))): d[0xBC + 4 * k:0xBC + 4 * k + 3] = bytes(rgb)
            struct.pack_into('<3f', d, 0xC8, 0.0, min(1.0, 0.35 + 0.12 * t), 0.0)   # (they fade in and out)
        subs = [sub('EDID', z(f'COA_ArmGlow_{c}_{t}'))]
        for name, hx in T['efsh_enchpurple']['subs']:
            if name == 'EDID': continue
            subs.append(sub(name, bytes(d) if name == 'DATA' else bytes.fromhex(hx)))
        recs['EFSH'].append(record('EFSH', fid('EFSH', f'armglow_{c}_{t}'), subs))
for n, t in enumerate(MAD_GLOW, start=1):
    d = bytearray(tsub('efsh_enchpurple', 'DATA'))
    d[0] = d[0] & ~0x08 if t['particles'] else d[0]
    struct.pack_into('<f', d, 0x20, t['persist'])
    struct.pack_into('<f', d, 0x24, t['pulse'])
    d[0x10:0x13] = bytes(c // 3 for c in t['fill'])       # (Skyrim's purple enchantment's fill, violet through it)
    if t['particles']:
        struct.pack_into('<f', d, 0x7C, t['birth'])
        struct.pack_into('<fff', d, 0xC8, *t['alpha'])
        struct.pack_into('<f', d, 0xB0, t['scale2'])
        for k, rgb in enumerate(t['keys']): d[0xBC + 4 * k:0xBC + 4 * k + 3] = bytes(rgb)
        if 'life' in t: struct.pack_into('<f', d, 0x84, t['life'])
    d[0x38:0x3B] = bytes(t.get('edge', t['fill']))       # its edge glow
    subs = [sub('EDID', z(f'COA_MadShader{n}'))]
    for name, hx in T['efsh_enchpurple']['subs']:
        if name == 'EDID': continue
        subs.append(sub(name, bytes(d) if name == 'DATA' else bytes.fromhex(hx)))
    recs['EFSH'].append(record('EFSH', fid('EFSH', f'madshader{n}'), subs))
    md = bytearray(tsub('mgef_enchfire', 'DATA'))
    struct.pack_into('<I', md, 24, 0)                     # no light of its own
    struct.pack_into('<I', md, 32, 0)                     # nothing on the struck
    struct.pack_into('<I', md, 36, fid('EFSH', f'madshader{n}'))
    struct.pack_into('<I', md, 96, 0)
    struct.pack_into('<I', md, 0, struct.unpack_from('<I', md, 0)[0] | 0x8000)   # hidden in the effects list
    recs['MGEF'].append(record('MGEF', fid('MGEF', f'madglow{n}'), [sub('EDID', z(f'COA_MadGlow{n}')), sub('FULL', z('Madfire')), sub('MDOB', tsub('mgef_enchfire', 'MDOB')),
        sub('DATA', bytes(md)), sub('DNAM', z(''))]))
    en = bytearray(tsub('ench_fire05', 'ENIT'))
    struct.pack_into('<I', en, 0, 0); struct.pack_into('<I', en, 4, struct.unpack_from('<I', en, 4)[0] | 0x1)   # costs no charge
    recs['ENCH'].append(record('ENCH', fid('ENCH', f'madglow{n}'), [sub('EDID', z(f'COA_MadGlowEnch{n}')), sub('OBND', bytes(12)), sub('FULL', z('Madfire')),
        sub('ENIT', bytes(en)), sub('EFID', struct.pack('<I', fid('MGEF', f'madglow{n}'))), sub('EFIT', struct.pack('<fII', 0.0, 0, 0))]))


# (Noah: "each sword should have an elemental animation that changes and grows as the sword grows in strength from the tiers
# 1-3") each sword's look per tier: an enchantment of nothing but looks - Visual Animated Enchants' art spilling off the blade
# (set on these effects when the game loads, src/Kit.cpp: our plugin needs no master of theirs) and a glow of the sword's colour
# over it, fuller each tier; from Tier II its sparks fly off the blade
BV_COL = {   # fill, edge, spark keys (bright, mid, dark)
    'alch':     ((150, 40, 255), (200, 110, 255), ((245, 220, 255), (185, 90, 255), (90, 10, 190))),
    'carian':   ((70, 130, 255), (150, 200, 255), ((235, 245, 255), (120, 180, 255), (40, 70, 220))),
    'radiant':  ((122, 48, 200), (175, 120, 245), ((235, 215, 255), (150, 80, 230), (70, 15, 130))),   # (Noah, Dec 5: the Summoner's dark purple, its robe's)
    'ss_none':  ((220, 30, 20), (255, 80, 50), ((255, 210, 180), (240, 60, 30), (140, 0, 0))),
    'ss_fire':  ((255, 110, 20), (255, 170, 60), ((255, 240, 200), (255, 150, 40), (220, 50, 10))),
    'ss_frost': ((120, 200, 255), (190, 235, 255), ((240, 250, 255), (150, 215, 255), (60, 140, 230))),
    'ss_shock': ((150, 120, 255), (200, 190, 255), ((250, 245, 255), (175, 160, 255), (90, 70, 240))),
    'ss_sun':   ((255, 210, 80), (255, 235, 150), ((255, 252, 230), (255, 215, 90), (230, 150, 20))),
    'ss_blood': ((120, 160, 255), (210, 230, 255), ((245, 250, 255), (170, 200, 255), (70, 110, 230))),   # (Blood made Arcane: blue-white)
    'slayer':   ((255, 190, 70), (255, 225, 140), ((255, 250, 220), (255, 190, 70), (220, 90, 20))),
}
for bkey, (fill, edge, keys) in BV_COL.items():
    for n in (1, 2, 3):
        d = bytearray(tsub('efsh_enchpurple', 'DATA'))
        # (Dec 3, his ask: "3D individual physical particles leaving high-quality non-blurry trails") the look's own trail: no
        # membrane on the blade any more (its look is the fitted art), only particles born on the weapon's own surface in the world,
        # so a swing leaves a sharp streak of them behind - short-lived, shrinking, bright to dark; denser each tier
        trail = True
        sparks = True
        d[0:4] = struct.pack('<I', (struct.unpack_from('<I', d, 0)[0] & ~0x08) | 0x01)
        # (Dec 4, the play-test: from Tier I these particles drew as huge white shards fanning out of the blade and piling up over the
        # screen - Noah: "white glitchy textures coming from the weapon") off until the trail is remade as our own 3D effect: no
        # particles, no membrane - the look is its fitted art alone
        d[0:4] = struct.pack('<I', struct.unpack_from('<I', d, 0)[0] | 0x08 | 0x01)
        struct.pack_into('<f', d, 0x20, (0.55, 0.85, 1.15)[n - 1])     # its glow, fuller each tier
        struct.pack_into('<f', d, 0x24, (0.6, 0.45, 0.3)[n - 1])       # its breathing, steadier
        d[0x10:0x13] = bytes(int(c * (0.22, 0.32, 0.42)[n - 1]) for c in fill)
        d[0x38:0x3B] = bytes(edge)
        if sparks:
            struct.pack_into('<f', d, 0x70, 0.0); struct.pack_into('<f', d, 0x74, 0.0); struct.pack_into('<f', d, 0x78, 0.0)
            struct.pack_into('<f', d, 0x7C, (45.0, 90.0, 150.0)[n - 1])                 # births a second, denser each tier
            struct.pack_into('<f', d, 0x80, 0.0)
            struct.pack_into('<ff', d, 0x84, 0.32, 0.08)                                # short lives: a sharp streak, not a cloud
            struct.pack_into('<ff', d, 0x8C, 0.0, 0.0)                                  # (no push off the blade: they stay where born)
            struct.pack_into('<fff', d, 0x94, 0.0, 0.0, 0.0); struct.pack_into('<fff', d, 0xA0, 0.0, 0.0, 0.0)
            struct.pack_into('<ffff', d, 0xAC, (2.2, 2.6, 3.0)[n - 1], 0.4, 0.0, 1.0)   # (each shrinks to a point as it dies)
            for k, rgb in enumerate(keys): d[0xBC + 4 * k:0xBC + 4 * k + 3] = bytes(rgb)
            struct.pack_into('<fff', d, 0xC8, 0.95, 0.55, 0.0)                          # bright, fading to nothing
            struct.pack_into('<fff', d, 0xD4, 0.0, 0.45, 1.0)
            struct.pack_into('<f', d, 0xE0, 0.0)
        subs = [sub('EDID', z(f'COA_BladeLook_{bkey}{n}'))]
        for name, hx in T['efsh_enchpurple']['subs']:
            if name == 'EDID': continue
            subs.append(sub(name, bytes(d) if name == 'DATA' else bytes.fromhex(hx)))
        recs['EFSH'].append(record('EFSH', fid('EFSH', f'bv_{bkey}_{n}'), subs))
        md = bytearray(tsub('mgef_enchfire', 'DATA'))
        struct.pack_into('<I', md, 24, 0); struct.pack_into('<I', md, 32, 0); struct.pack_into('<I', md, 96, 0); struct.pack_into('<I', md, 100, 0)
        struct.pack_into('<I', md, 36, fid('EFSH', f'bv_{bkey}_{n}'))
        struct.pack_into('<I', md, 64, 1)                     # a script effect with no script: looks only, nothing done on a hit
        struct.pack_into('<I', md, 68, 0xFFFFFFFF)
        struct.pack_into('<I', md, 0, struct.unpack_from('<I', md, 0)[0] | 0x8000)   # hidden in the effects list
        # (Noah: "attention to detail for inventory view and descriptions") the look shows on the item card: its name and what
        # this tier adds (no magnitude, duration or area to print)
        tk = 'ss' if bkey.startswith('ss_') else bkey
        struct.pack_into('<I', md, 0, (struct.unpack_from('<I', md, 0)[0] & ~0x8000) | 0x200 | 0x400 | 0x800)
        recs['MGEF'].append(record('MGEF', fid('MGEF', f'bv_{bkey}_{n}'), [sub('EDID', z(f'COA_BladeLookFx_{bkey}{n}')), sub('FULL', z(TIER_NAME[tk] + ' ' + 'I' * n)), sub('MDOB', tsub('mgef_enchfire', 'MDOB')),
            sub('DATA', bytes(md)), sub('DNAM', z(TIER_TEXT[tk][n - 1]))]))
        en = bytearray(tsub('ench_fire05', 'ENIT'))
        struct.pack_into('<I', en, 0, 0); struct.pack_into('<I', en, 4, struct.unpack_from('<I', en, 4)[0] | 0x1)
        recs['ENCH'].append(record('ENCH', fid('ENCH', f'bv_{bkey}_{n}'), [sub('EDID', z(f'COA_BladeLookEnch_{bkey}{n}')), sub('OBND', bytes(12)), sub('FULL', z(TIER_NAME[tk] + ' ' + 'I' * n)),
            sub('ENIT', bytes(en)), sub('EFID', struct.pack('<I', fid('MGEF', f'bv_{bkey}_{n}'))), sub('EFIT', struct.pack('<fII', 0.0, 0, 0))]))

# (Noah: Visual Animated Enchants on every melee weapon) a look-only enchantment per colour: a script effect with no script, nothing
# done on a hit, hidden from the card; its shader and art are the mod's own effect's, taken at load (src/Classes.cpp VaeWeapons)
from esp_ids import VAE_COL, VAE_WEAP
for c in VAE_COL:
    md = bytearray(tsub('mgef_enchfire', 'DATA'))
    for off in (24, 32, 36, 96, 100): struct.pack_into('<I', md, off, 0)
    struct.pack_into('<I', md, 64, 1); struct.pack_into('<I', md, 68, 0xFFFFFFFF)
    struct.pack_into('<I', md, 0, struct.unpack_from('<I', md, 0)[0] | 0x8000)
    recs['MGEF'].append(record('MGEF', fid('MGEF', 'vae_' + c), [sub('EDID', z('COA_VaeLookFx_' + c)), sub('FULL', z('')), sub('MDOB', tsub('mgef_enchfire', 'MDOB')),
        sub('DATA', bytes(md)), sub('DNAM', z(''))]))
    en = bytearray(tsub('ench_fire05', 'ENIT'))
    struct.pack_into('<I', en, 0, 0); struct.pack_into('<I', en, 4, struct.unpack_from('<I', en, 4)[0] | 0x1)
    recs['ENCH'].append(record('ENCH', fid('ENCH', 'vae_' + c), [sub('EDID', z('COA_VaeLook_' + c)), sub('OBND', bytes(12)), sub('FULL', z('')),
        sub('ENIT', bytes(en)), sub('EFID', struct.pack('<I', fid('MGEF', 'vae_' + c))), sub('EFIT', struct.pack('<fII', 0.0, 0, 0))]))
for combo in sorted(set(v for v in VAE_WEAP.values() if '+' in v)):   # (Noah: the Eclipse Edge "gold and light blue") two looks at once
    en = bytearray(tsub('ench_fire05', 'ENIT'))
    struct.pack_into('<I', en, 0, 0); struct.pack_into('<I', en, 4, struct.unpack_from('<I', en, 4)[0] | 0x1)
    efs = []
    for c in combo.split('+'): efs += [sub('EFID', struct.pack('<I', fid('MGEF', 'vae_' + c))), sub('EFIT', struct.pack('<fII', 0.0, 0, 0))]
    recs['ENCH'].append(record('ENCH', fid('ENCH', 'vae_' + combo.replace('+', '_')), [sub('EDID', z('COA_VaeLook_' + combo.replace('+', '_'))), sub('OBND', bytes(12)), sub('FULL', z('')),
        sub('ENIT', bytes(en))] + efs))

# (Noah: "make them required") Vibrant Weapons' own art (its files, read from the mod): the one-handed swords its sword art, the
# Dragon Slayer its greatsword art - each look the element nearest its colour
# (Noah, 2026-11-18: "our own element art for the class weapons") ours now (tools/bladeart.py) - Vibrant Weapons no longer used
VW_ART = {k: 'CurseOfAlduin\\fx\\blade_' + v + '.nif' for k, v in {'alch': 'shock', 'carian': 'shock', 'radiant': 'frost', 'ss_none': 'fire',
          'ss_fire': 'fire', 'ss_frost': 'frost', 'ss_shock': 'shock', 'ss_sun': 'fire', 'ss_blood': 'frost', 'slayer': 'fire'}.items()}
# (Noah: "for the weapon effects around the swords in hand use the effects mod we downloaded for that" - "Both layered") each
# look also wears Vibrant Weapons' art along the blade and a
# small light of its colour: an ability of a light effect carrying the art, laid on you while the sword is in your hand
# (src/Classes.cpp TickSwords) - Visual Animated Enchants' shader and art ride on the enchantment above
for bkey, (fill, edge, keys) in BV_COL.items():
    data = bytearray(tsub('ligh', 'DATA'))
    struct.pack_into('<I', data, 4, 180); struct.pack_into('<BBBB', data, 8, *edge, 0)
    recs['LIGH'].append(record('LIGH', fid('LIGH', f'vw_{bkey}'), [sub('EDID', z(f'COA_SwordLight_{bkey}')), sub('OBND', tsub('ligh', 'OBND')), sub('DATA', bytes(data)), sub('FNAM', struct.pack('<f', 0.6))]))
    arto(f'vw_{bkey}', VW_ART[bkey], 1)   # (a hit-effect art, as theirs)
    md = bytearray(bytes.fromhex('001040000000003f58fa030012000000ffffffff00000000091f040000000000000000000000000000000000000000000000003f0000000000000000000000000c000000ffffffff00000000000000000100000000000000ffffffff081f0400061f0400000000008fc2f53d000000000000803f000000000000000000000000000000000000000000000000000000000000000000000000'))
    struct.pack_into('<I', md, 0, struct.unpack_from('<I', md, 0)[0] | 0x8000)   # hidden
    struct.pack_into('<I', md, 8, fid('LIGH', f'vw_{bkey}'))
    struct.pack_into('<I', md, 24, 0)
    struct.pack_into('<I', md, 80, 0)                                              # constant effect
    struct.pack_into('<I', md, 84, 0)                                              # on yourself
    struct.pack_into('<I', md, 92, 0)
    struct.pack_into('<I', md, 96, fid('ARTO', f'vw_{bkey}'))                      # the art on you (Vibrant's: hung on the WEAPON node)
    recs['MGEF'].append(record('MGEF', fid('MGEF', f'vw_{bkey}'), [sub('EDID', z(f'COA_SwordArtFx_{bkey}')), sub('FULL', z('Blade')), sub('MDOB', struct.pack('<I', 0)),
        sub('DATA', bytes(md)), sub('DNAM', z(''))]))
    recs['SPEL'].append(record('SPEL', fid('SPEL', f'vw_{bkey}'), [sub('EDID', z(f'COA_SwordArt_{bkey}')), sub('OBND', bytes(12)), sub('FULL', z('Blade')),
        sub('DESC', z('')), sub('SPIT', struct.pack('<IIIfIIffI', 0, 0, 4, 0.0, 0, 0, 0.0, 0.0, 0)),   # an ability, constant, on yourself
        sub('EFID', struct.pack('<I', fid('MGEF', f'vw_{bkey}'))), sub('EFIT', struct.pack('<fII', 0.0, 0, 0))]))

# (the Reliquary's grey likenesses of the Bane and the Slayer: their models are Light Greatswords' own, so not greyed in the file -
# a pale ghostly membrane laid over them instead, src/Echo.cpp)
d = bytearray(tsub('efsh_enchpurple', 'DATA'))
d[0] |= 0x08                                     # no particles
struct.pack_into('<f', d, 0x20, 1.6)             # a full, steady fill
struct.pack_into('<f', d, 0x24, 0.0)
d[0x10:0x13] = bytes((150, 155, 165))
d[0x38:0x3B] = bytes((210, 215, 225))
subs = [sub('EDID', z('COA_HallGhostShader'))]
for name, hx in T['efsh_enchpurple']['subs']:
    if name == 'EDID': continue
    subs.append(sub(name, bytes(d) if name == 'DATA' else bytes.fromhex(hx)))
recs['EFSH'].append(record('EFSH', fid('EFSH', 'hallghost'), subs))
# (Noah: the Soulcaller's wolves "should look like spectral wolves not normal ones") a pale blue ghost's membrane, bright and
# steady, laid over the whole wolf (src/Classes.cpp SoulLook)
d = bytearray(tsub('efsh_enchpurple', 'DATA'))
d[0] |= 0x08
struct.pack_into('<f', d, 0x20, 2.4)
struct.pack_into('<f', d, 0x24, 0.0)
d[0x10:0x13] = bytes((90, 190, 255))
d[0x38:0x3B] = bytes((170, 235, 255))
subs = [sub('EDID', z('COA_SpectralWolfShader'))]
for name, hx in T['efsh_enchpurple']['subs']:
    if name == 'EDID': continue
    subs.append(sub(name, bytes(d) if name == 'DATA' else bytes.fromhex(hx)))
recs['EFSH'].append(record('EFSH', fid('EFSH', 'spectral'), subs))
# (Noah: the Soulcaller's wolves "glow red, and it looks really good. But can you make them glow purple? Same with the glow
# effect that it gives the enemies") Skyrim's own wolf-spirit shader (GhostWolfSpiritFXShader, red) copied, its red ghost
# gradient swapped for Skyrim's violet one and its red edge turned violet (src/Classes.cpp SoulLook)
# (Noah, 2026-11-19: the Soulcaller's spectral sabre cats, "blue flames to match the color of the translucent effect" - "All
# blue") the glow made blue: the cats, and the dead its beam holds (the record keeps its old key, so its form id stays)
# (Noah, Dec 5: "make the summoners Ethereal saber cats glow purple and are holographic see through like a ghost") the robe's dark
# purple, and the glow spread from the rim over the whole body (a softer fall-off, the edge held brighter) so it reads from every side
d = bytearray(tsub('efsh_ghostwolf', 'DATA'))
d[0x38:0x3B] = bytes((150, 80, 240))
struct.pack_into('<f', d, 0x34, 0.9)    # edge fall-off: 2.0 lit only the outline, edge-on
struct.pack_into('<f', d, 0x48, 0.9)    # edge persistent alpha (0.5)
struct.pack_into('<f', d, 0x58, 0.9)    # edge full alpha ratio (0.5)
subs = [sub('EDID', z('COA_SoulPurpleShader'))]
for name, hx in T['efsh_ghostwolf']['subs']:
    if name == 'EDID': continue
    # (Noah: "the spectral wolves kind of change colors. Can you just make it a solid one color, purple?") our one violet ramp,
    # not Skyrim's violet ghost gradient (pink through blue)
    b = bytes(d) if name == 'DATA' else z('CurseOfAlduin\\fx\\pal_void.dds') if name == 'ICON' else bytes.fromhex(hx)
    subs.append(sub(name, b))
recs['EFSH'].append(record('EFSH', fid('EFSH', 'soulpurple'), subs))
# (Noah, Dec 12-13: the Necromancer's magic "Bone and shadow (black smoke, bone shards, a cold violet glow)") the Death Mark on the
# struck: a thin dark-violet film over the body, its rim a cold violet - a tint you read, not a glow that hides it (the Soulcaller's
# soulpurple, bright pink-violet over the whole body, read as a glowing figure; src/ClassMoves.inl DeathMark)
d = bytearray(tsub('efsh_enchpurple', 'DATA'))
d[0] |= 0x08                                     # no particles
struct.pack_into('<f', d, 0x20, 0.7)             # a thin film
struct.pack_into('<f', d, 0x24, 0.1)
d[0x10:0x13] = bytes((70, 25, 120))
d[0x38:0x3B] = bytes((150, 100, 235))
subs = [sub('EDID', z('COA_DeathMarkShader'))]
for name, hx in T['efsh_enchpurple']['subs']:
    if name == 'EDID': continue
    subs.append(sub(name, bytes(d) if name == 'DATA' else bytes.fromhex(hx)))
recs['EFSH'].append(record('EFSH', fid('EFSH', 'deathmark'), subs))
# (Dec 22) a living shadow's outline (Shadow Twin, Nightfall: src/DoomFx.inl ShadeBody): no film over the black, a thin cold white rim
struct.pack_into('<f', d, 0x20, 0.0); struct.pack_into('<f', d, 0x24, 0.0)
d[0x10:0x13] = bytes((0, 0, 0)); d[0x38:0x3B] = bytes((120, 160, 205))
subs = [sub('EDID', z('COA_ShadeRimShader'))] + [sub(name, bytes(d) if name == 'DATA' else bytes.fromhex(hx)) for name, hx in T['efsh_enchpurple']['subs'] if name != 'EDID']
recs['EFSH'].append(record('EFSH', fid('EFSH', 'shaderim'), subs))
# (Noah: the Tablet's roll "with green being a common weapon and gold being a legendary") the reel's little weapons glow in
# their rarity: worn green, battered gold (src/Tablet.cpp)
for key, fill, edge in (('tabletgreen', (40, 110, 255), (150, 200, 255)), ('tabletgold', (235, 165, 30), (255, 225, 120))):
    d = bytearray(tsub('efsh_enchpurple', 'DATA'))
    d[0] |= 0x08
    struct.pack_into('<f', d, 0x20, 2.0)
    struct.pack_into('<f', d, 0x24, 0.15)
    d[0x10:0x13] = bytes(fill)
    d[0x38:0x3B] = bytes(edge)
    subs = [sub('EDID', z('COA_Tablet_' + key))]
    for name, hx in T['efsh_enchpurple']['subs']:
        if name == 'EDID': continue
        subs.append(sub(name, bytes(d) if name == 'DATA' else bytes.fromhex(hx)))
    recs['EFSH'].append(record('EFSH', fid('EFSH', key), subs))

# (Dec 2, his test: "at base the wand is solid blue") an enchanted weapon whose effect has no shader of its own wears Skyrim's
# default enchantment glow - the Carian Wand's carried cast did, a solid blue over the whole wand at its base tier. This shader
# draws nothing (no membrane, no particles): the wand's effect wears it instead (src/Classes.cpp TickWand)
d = bytearray(tsub('efsh_enchpurple', 'DATA'))
d[0:4] = struct.pack('<I', 0x09)
subs = [sub('EDID', z('COA_NoGlow'))]
for name, hx in T['efsh_enchpurple']['subs']:
    if name == 'EDID': continue
    subs.append(sub(name, bytes(d) if name == 'DATA' else bytes.fromhex(hx)))
recs['EFSH'].append(record('EFSH', fid('EFSH', 'noglow'), subs))

# (Noah, Nov 27 final - the armour sets' looks: "Sheen: the set itself glows from inside ... brightest at its edges") a rim of
# light round you in your class's colour: the membrane's edge lit, its fill all but clear (src/Classes.cpp TickArmour)
for key, fill, edge in (('sun', (255, 190, 70), (255, 230, 150)), ('violet', (130, 60, 255), (200, 160, 255)), ('purple', (150, 40, 220), (220, 130, 255)),
                        ('fire', (255, 110, 30), (255, 190, 110)), ('frost', (80, 170, 255), (190, 230, 255)), ('shock', (120, 120, 255), (200, 210, 255)),
                        # (Noah, Nov 29: Destruction's look "a light blue", the Spellsword's armour and look "dark blue")
                        ('iceblue', (110, 200, 255), (200, 240, 255)), ('navy', (20, 45, 170), (70, 110, 240))):
    # (Noah, Nov 27 test of 3edd0b7: the Sheen "looks poor" next to the preview's - light flowing slowly over the cloth and steel, brightest
    # at its edges) its fill our own flowing noise (tools/weaponfx.py aura), drifting up and across, stronger, breathing a little; its
    # edge brighter
    d = bytearray(tsub('efsh_enchpurple', 'DATA'))
    d[0] |= 0x08
    # (Dec 4 night, his pick: "tone it down" - the fill had drenched armour, hair, face and the weapon in blotchy noise) the flowing
    # fill about a third as strong, the rim at the edges brighter
    struct.pack_into('<f', d, 0x20, 0.75)    # (the fill's lasting strength)
    struct.pack_into('<f', d, 0x24, 0.18)    # (its breath)
    struct.pack_into('<f', d, 0x28, 0.55)
    struct.pack_into('<f', d, 0x2C, 0.04)    # (the noise drifting across)
    struct.pack_into('<f', d, 0x30, -0.11)   # (and up)
    struct.pack_into('<f', d, 0x48, 3.0)     # (the edge's lasting strength)
    d[0x10:0x13] = bytes(fill)
    d[0x38:0x3B] = bytes(edge)
    # (Dec 4, the play-test: every set's sheen came out violet and pink - the Spellsword's "dark blue", Destruction's "light blue" - the
    # template's membrane takes its colour from its purple palette, "Membrane Grayscale Color") its own colour used instead
    d[0x180] &= ~0x02 & 0xFF
    subs = [sub('EDID', z('COA_ArmourSheen_' + key))]
    for name, hx in T['efsh_enchpurple']['subs']:
        if name == 'EDID': continue
        subs.append(sub(name, bytes(d) if name == 'DATA' else z('CurseOfAlduin\\wfx\\aura_noise.dds') if name == 'ICON' else bytes.fromhex(hx)))
    recs['EFSH'].append(record('EFSH', fid('EFSH', 'sheen_' + key), subs))
    # (Dec 4 night, the test: "faint at Tier I, stronger each tier") the same sheen fainter for Tier I and II - Tier III and up wear the
    # full one above
    for t, k in ((1, 0.3), (2, 0.6)):
        dt = bytearray(d)
        struct.pack_into('<f', dt, 0x20, 0.75 * k)
        struct.pack_into('<f', dt, 0x48, 3.0 * k)
        subs = [sub('EDID', z(f'COA_ArmourSheen_{key}_T{t}'))]
        for name, hx in T['efsh_enchpurple']['subs']:
            if name == 'EDID': continue
            subs.append(sub(name, bytes(dt) if name == 'DATA' else z('CurseOfAlduin\\wfx\\aura_noise.dds') if name == 'ICON' else bytes.fromhex(hx)))
        recs['EFSH'].append(record('EFSH', fid('EFSH', f'sheen_{key}_t{t}'), subs))
    # (Dec 3, his ask: the auras "loosely attached, lagging smoothly behind you (a jump, a turn)") the aura's trail: particles only, no
    # membrane - small motes born on you that stay where they were born in the world and drift up, so they stream behind as you move
    d = bytearray(tsub('efsh_enchpurple', 'DATA'))
    d[0:4] = struct.pack('<I', (struct.unpack_from('<I', d, 0)[0] & ~0x08) | 0x01)
    struct.pack_into('<fff', d, 0x70, 0.0, 0.0, 0.0)
    struct.pack_into('<ff', d, 0x7C, 22.0, 0.0)               # births a second (sparse: never a cloud round you)
    struct.pack_into('<ff', d, 0x84, 1.5, 0.5)                # each lives a second and a half
    struct.pack_into('<ff', d, 0x8C, 3.0, 0.0)                # a nudge off you
    struct.pack_into('<fff', d, 0x94, 0.0, 0.0, 0.0); struct.pack_into('<fff', d, 0xA0, 0.0, 0.0, 9.0)   # (and up, slowly)
    struct.pack_into('<ffff', d, 0xAC, 1.6, 0.3, 0.0, 1.0)
    d[0xBC:0xBF] = bytes(min(255, c + 60) for c in edge); d[0xC0:0xC3] = bytes(edge); d[0xC4:0xC7] = bytes(fill)
    struct.pack_into('<fff', d, 0xC8, 0.0, 0.7, 0.0); struct.pack_into('<fff', d, 0xD4, 0.0, 0.25, 1.0)
    struct.pack_into('<f', d, 0xE0, 2.0)
    d[0:4] = struct.pack('<I', struct.unpack_from('<I', d, 0)[0] | 0x08 | 0x01)   # (Dec 4: the same particles as the blades' trails, the white shards - off until remade)
    subs = [sub('EDID', z('COA_AuraTrail_' + key))]
    for name, hx in T['efsh_enchpurple']['subs']:
        if name == 'EDID': continue
        subs.append(sub(name, bytes(d) if name == 'DATA' else bytes.fromhex(hx)))
    recs['EFSH'].append(record('EFSH', fid('EFSH', 'atrail_' + key), subs))

# (Noah, Dec 5: "The armor aura is too overwhelming I want to change it to look like enchanted armor instead of a full aura" - his pick,
# "Skyrim enchant shimmer": in the class colour, on the armour only, never the skin) Skyrim's own enchantment shimmer - its flowing
# enchant texture, membrane only - in each class's colour, fainter at Tier I, fuller at II, full from III; src/Classes.cpp lays it on
# each worn piece's own model, so the body under it is never touched
SHIM = (('sun', (255, 190, 70), (255, 232, 160)), ('violet', (130, 60, 255), (205, 170, 255)), ('purple', (150, 60, 240), (215, 160, 255)),
        ('fire', (255, 110, 30), (255, 196, 120)), ('frost', (80, 170, 255), (196, 232, 255)), ('shock', (120, 120, 255), (205, 212, 255)),
        ('iceblue', (110, 200, 255), (205, 240, 255)), ('navy', (30, 60, 200), (90, 130, 245)), ('forest', (30, 135, 55), (120, 225, 135)))
for key, fill, edge in SHIM:
    for t, k in ((1, 0.45), (2, 0.72), (3, 1.0)):
        d = bytearray(tsub('efsh_enchpurple', 'DATA'))
        d[0] |= 0x08                                             # (no particles: the shimmer alone)
        # (Dec 5, seen in the game at Tier III: the first strengths turned the armour to white chrome) a light shimmer over it, the
        # piece's own colours through it
        # (Noah, Dec 6: "the armor effect ... looks really blurry, and it just looks like there's green paint on the armor instead of a
        # magic effect" - his pick, "Slow flowing magic ripple") barely any standing fill: the enchant texture flowing slowly up over the
        # piece and swelling now and then in a slow pulse, a light rim breathing with it - magic passing over the armour, not a coat on it
        struct.pack_into('<f', d, 0x20, 0.05 * k)                # (its fill: a trace at rest)
        struct.pack_into('<f', d, 0x24, 0.26 * k)                # (the swell)
        struct.pack_into('<f', d, 0x28, 0.33)                    # (once every 3 s)
        struct.pack_into('<f', d, 0x2C, 0.0)                     # (the texture flowing up, slowly)
        struct.pack_into('<f', d, 0x30, 0.16)
        struct.pack_into('<f', d, 0x48, 0.22 * k)                # (its rim, faint)
        struct.pack_into('<f', d, 0x4C, 0.3 * k)                 # (breathing with the swell)
        struct.pack_into('<f', d, 0x50, 0.33)
        d[0x10:0x13] = bytes(fill)
        d[0x38:0x3B] = bytes(edge)
        d[0x180] &= ~0x02 & 0xFF                                 # (its own colour, not the template's purple palette)
        subs = [sub('EDID', z(f'COA_ArmourShimmer_{key}_T{t}'))]
        for name, hx in T['efsh_enchpurple']['subs']:
            if name == 'EDID': continue
            subs.append(sub(name, bytes(d) if name == 'DATA' else bytes.fromhex(hx)))
        recs['EFSH'].append(record('EFSH', fid('EFSH', f'shim_{key}_t{t}'), subs))

# (Noah: "shadowflame ... should set enemies on fire with purple flames") Shadowflame on its victim: Skyrim's enchantment fire
# wrapped round the whole body in violet - a burning membrane and a thick stream of violet flames rising off it - for as
# long as it burns (src/Classes.cpp Shadowburn lays it on)
d = bytearray(tsub('efsh_enchfire', 'DATA'))
d[0] &= ~0x08                                   # its flames on
struct.pack_into('<f', d, 0x20, 1.4)            # the membrane bright
struct.pack_into('<f', d, 0x24, 0.25)
d[0x10:0x13] = bytes((150, 40, 255))
d[0x38:0x3B] = bytes((200, 90, 255))
struct.pack_into('<f', d, 0x7C, 260.0)          # many flames
struct.pack_into('<fff', d, 0xC8, 0.2, 0.9, 0.2)
struct.pack_into('<f', d, 0xB0, 14.0)
struct.pack_into('<f', d, 0x84, 0.9)
for k, rgb in enumerate(((245, 215, 255), (170, 70, 255), (80, 0, 170))): d[0xBC + 4 * k:0xBC + 4 * k + 3] = bytes(rgb)
subs = [sub('EDID', z('COA_ShadowburnShader'))]
for name, hx in T['efsh_enchfire']['subs']:
    if name == 'EDID': continue
    subs.append(sub(name, bytes(d) if name == 'DATA' else bytes.fromhex(hx)))
recs['EFSH'].append(record('EFSH', fid('EFSH', 'shadowburn'), subs))

# (Noah, Dec 7: the Herbalist's Sickle's acid on the one it eats) a thin green film over the body, glistening, with fine droplets
# and wisps of acid vapour rising off it - not fire: few, small, slow particles (src/Classes.cpp Acidburn lays it on, 2 s)
d = bytearray(tsub('efsh_enchfire', 'DATA'))
d[0] &= ~0x08
struct.pack_into('<f', d, 0x20, 0.9)            # the film, a sheen not a glow
struct.pack_into('<f', d, 0x24, 0.35)
d[0x10:0x13] = bytes((60, 200, 30))
d[0x38:0x3B] = bytes((150, 255, 80))
struct.pack_into('<f', d, 0x7C, 90.0)           # fewer particles than a fire
struct.pack_into('<fff', d, 0xC8, 0.08, 0.35, 0.08)   # and small
struct.pack_into('<f', d, 0xB0, 5.0)            # rising slowly, like vapour
struct.pack_into('<f', d, 0x84, 0.8)
for k, rgb in enumerate(((220, 255, 170), (110, 230, 50), (30, 110, 10))): d[0xBC + 4 * k:0xBC + 4 * k + 3] = bytes(rgb)
subs = [sub('EDID', z('COA_AcidburnShader'))]
for name, hx in T['efsh_enchfire']['subs']:
    if name == 'EDID': continue
    subs.append(sub(name, bytes(d) if name == 'DATA' else bytes.fromhex(hx)))
recs['EFSH'].append(record('EFSH', fid('EFSH', 'acidburn'), subs))

# (Noah, Dec 20: the Dragon Slayer's Golden Fire - "2x fire damage for 5s", his pick "Skyrim's fire in gold") the enchantment fire's
# flames over the body in gold (src/Classes.cpp GoldBurn lays it on, 5 s)
d = bytearray(tsub('efsh_enchfire', 'DATA'))
d[0] &= ~0x08
struct.pack_into('<f', d, 0x20, 1.3)
struct.pack_into('<f', d, 0x24, 0.25)
d[0x10:0x13] = bytes((255, 190, 40))
d[0x38:0x3B] = bytes((255, 225, 120))
struct.pack_into('<f', d, 0x7C, 220.0)
struct.pack_into('<fff', d, 0xC8, 0.2, 0.9, 0.2)
struct.pack_into('<f', d, 0xB0, 14.0)
struct.pack_into('<f', d, 0x84, 0.9)
for k, rgb in enumerate(((255, 248, 200), (255, 200, 60), (190, 110, 10))): d[0xBC + 4 * k:0xBC + 4 * k + 3] = bytes(rgb)
subs = [sub('EDID', z('COA_GoldburnShader'))]
for name, hx in T['efsh_enchfire']['subs']:
    if name == 'EDID': continue
    subs.append(sub(name, bytes(d) if name == 'DATA' else bytes.fromhex(hx)))
recs['EFSH'].append(record('EFSH', fid('EFSH', 'goldburn'), subs))

# (Noah: "for all the bows' animations in hand they should be high quality and flow with the model of the bow, not circulating
# orbs") each bow's element as a living skin over the whole bow - the enchantment shader's membrane and its particles running
# over the model as it bends (src/Bows.inl TickSkin lays it on the bow in your hands)
BOW_SKIN = {
    'fire':  dict(fill=(255, 110, 30), edge=(255, 70, 10), keys=((255, 230, 150), (255, 120, 30), (160, 20, 0))),
    'frost': dict(fill=(140, 210, 255), edge=(90, 180, 255), keys=((240, 250, 255), (150, 210, 255), (40, 110, 220))),
    'shock': dict(fill=(150, 170, 255), edge=(120, 140, 255), keys=((255, 255, 255), (170, 190, 255), (70, 80, 240))),
    'wind':  dict(fill=(170, 255, 225), edge=(120, 240, 210), keys=((240, 255, 250), (160, 245, 220), (60, 170, 150))),
    'sun':   dict(fill=(255, 215, 110), edge=(255, 190, 60), keys=((255, 255, 220), (255, 210, 100), (200, 120, 20))),
    'blood': dict(fill=(200, 10, 20), edge=(230, 20, 30), keys=((255, 120, 120), (200, 20, 30), (90, 0, 5))),
    'void':  dict(fill=(170, 60, 255), edge=(190, 80, 255), keys=((240, 210, 255), (170, 70, 255), (60, 0, 140))),
}
for el, t in ((k, v) for k, v in BOW_SKIN.items() if k == 'void'):   # (only the void skin is left: the Violet Wyrm's glow)
    d = bytearray(tsub('efsh_enchpurple', 'DATA'))
    d[0] = d[0] & ~0x08
    struct.pack_into('<f', d, 0x20, 1.1)
    struct.pack_into('<f', d, 0x24, 0.35)
    d[0x10:0x13] = bytes(c // 3 for c in t['fill'])
    struct.pack_into('<f', d, 0x7C, 80.0)
    struct.pack_into('<fff', d, 0xC8, 0.08, 0.5, 0.08)
    struct.pack_into('<f', d, 0xB0, 6.5)
    struct.pack_into('<f', d, 0x84, 0.7)
    for k, rgb in enumerate(t['keys']): d[0xBC + 4 * k:0xBC + 4 * k + 3] = bytes(rgb)
    d[0x38:0x3B] = bytes(t['edge'])
    subs = [sub('EDID', z(f'COA_BowSkin_{el}'))]
    for name, hx in T['efsh_enchpurple']['subs']:
        if name == 'EDID': continue
        subs.append(sub(name, bytes(d) if name == 'DATA' else bytes.fromhex(hx)))
    recs['EFSH'].append(record('EFSH', fid('EFSH', f'bowskin_{el}'), subs))

recs['ACTI'].append(record('ACTI', fid('ACTI', 'purplefire'), [sub('EDID', z('COA_PurpleFire')), sub('OBND', struct.pack('<6h', -120, -120, -40, 120, 120, 140)),   # (the Horn's dragon's violet breath)
    sub('MODL', z('CurseOfAlduin\\fx\\purplefire.nif')), sub('FNAM', b'\0\0')]))
for e in ('fire', 'frost', 'shock', 'wind', 'sun', 'blood', 'void', 'poison', 'gold'):  # (Noah: the arrows land as impact grenades, in the bow's own colour - tools/elemburst.py)
    recs['ACTI'].append(record('ACTI', fid('ACTI', 'burst_' + e), [sub('EDID', z('COA_Burst_' + e)), sub('OBND', struct.pack('<6h', -130, -130, -20, 130, 130, 140)),
        sub('MODL', z('CurseOfAlduin\\fx\\burst_' + e + '.nif')), sub('FNAM', b'\0\0')]))

# (the classes overhaul) the Summoner's command: hidden perks that set how many summons you may hold (2, 3, 4) -
# Twin Souls' own entry point (Mod Commanded Actor Limit, Set Value), without its conditions, above it in priority
# (Noah: 2 to start, one more for every 2 freed altars, up to 7; 8 with the Conjurer's Command Mead)
for n in (2, 3, 4, 5, 6, 7, 8):
    recs['PERK'].append(record('PERK', fid('PERK', f'summon_cap_{n}'), [
        sub('EDID', z(f'COA_SummonCap{n}')), sub('FULL', z(f'Command of {n}')), sub('DESC', z(f'You can hold {n} summons at once.')),
        sub('DATA', bytes([0, 0, 1, 0, 1])), sub('PRKE', bytes([2, 0, 10 + n])), sub('DATA', bytes([68, 1, 2])),
        sub('EPFT', bytes([1])), sub('EPFD', struct.pack('<f', float(n))), sub('PRKF', b'')]))

# (Noah: "I don't want stagger and lurch - it's annoying to get spammed with movement blocking attacks") the night's
# dead never stagger you: Mod Incoming Stagger (entry point 33), Multiply Value x0, when the attacker is in the undead
# faction (tab 1: the attacker). Given to the player at load (src/Director.cpp)
_ctda = struct.pack('<B3xfHHIIIIi', 0, 1.0, 71, 0, fid('FACT', 'undead'), 0, 0, 0, -1)  # GetInFaction(COA_UndeadFaction) == 1, run on the subject (the attacker)
recs['PERK'].append(record('PERK', fid('PERK', 'steady'), [
    sub('EDID', z('COA_SteadyAgainstTheDead')), sub('FULL', z('Steady')), sub('DESC', z("The night's dead never stagger you.")),
    sub('DATA', bytes([0, 0, 1, 0, 1])), sub('PRKE', bytes([2, 0, 0])), sub('DATA', bytes([33, 3, 2])),
    sub('PRKC', bytes([1])), sub('CTDA', _ctda),
    sub('EPFT', bytes([1])), sub('EPFD', struct.pack('<f', 0.0)), sub('PRKF', b'')]))

for p in S['perks']['rows']:
    enit = bytearray(tsub('alch', 'ENIT'))
    struct.pack_into('<iIIf', enit, 0, 0, 0x1, 0, 0.0)       # value 0, no auto-calc, no addiction
    recs['ALCH'].append(record('ALCH', fid('ALCH', p['id']), [
        sub('EDID', z('COA_PerkCola_' + p['id'])), sub('OBND', tsub('alch', 'OBND')), sub('FULL', z(p['label'])),
        sub('KSIZ', tsub('alch', 'KSIZ')), sub('KWDA', tsub('alch', 'KWDA')), sub('MODL', z(p['potionModel'])),
        sub('YNAM', tsub('alch', 'YNAM')), sub('ZNAM', tsub('alch', 'ZNAM')), sub('DATA', struct.pack('<f', 0.5)),
        sub('ENIT', bytes(enit)), sub('EFID', struct.pack('<I', fid('MGEF', p['id']))), sub('EFIT', struct.pack('<fII', 0.0, 0, 0))]))

for s in S['sounds']['rows']:
    if s['plugin'] != PLUGIN: continue
    tpl = 'sndr_3d' if s['space'] == '3d' else 'sndr_ui'
    files = s.get('files') or [s['file']]
    # category: UI sounds in Skyrim's UI category, everything else in SFX (so the effects slider governs it)
    # (Noah, Dec 20: "make sure changing any of the volume sliders applies to my modded sounds as well") each sound in the branch of
    # Skyrim's sound tree its slider governs: voices under Voice (AudioCategoryVOC), the undead's footsteps under Footsteps
    # (AudioCategoryFST), our music under Music (AudioCategoryMUS), the rest under Effects; all of them under Master
    sid = s['id']
    if sid.startswith('vo_') or sid.startswith('wh_voice'):
        gnam = struct.pack('<I', 0x000876BB)
    elif sid.startswith('step_'):
        gnam = struct.pack('<I', 0x000F5FFC)
    elif sid.startswith('mus_') or sid == 'intro_music':
        gnam = struct.pack('<I', 0x00071E64)
    else:
        gnam = tsub('sndr_ui', 'GNAM') if s.get('cat') == 'ui' else struct.pack('<I', 0x000172A1)
    lnam = bytearray(tsub(tpl, 'LNAM'))
    if s.get('loop'):
        lnam[1] = 0x08                                  # loop (charge hums, the ritual circle)
    # engine pitch shift (percent) for variety; random variance only when there are several takes
    bnam = struct.pack('<bBBBH', int(s.get('shift', 0)), 6 if len(files) > 1 else 3, 128, 0, int(float(s.get('atten', 0)) * 100))  # static attenuation in dB*100
    recs['SNDR'].append(record('SNDR', fid('SNDR', s['id']), [
        sub('EDID', z(s['editorId'])), sub('CNAM', tsub(tpl, 'CNAM')), sub('GNAM', gnam)] +
        [sub('ANAM', z(fl)) for fl in files] + [sub('ONAM', tsub(tpl, 'ONAM')), sub('LNAM', bytes(lnam)), sub('BNAM', bnam)]))

# (Noah) the Dance Of Death's song: 20 s cut from a track Noah supplied - not shipped with the mod (his own copy is
# installed beside it: Data\Sound\fx\CurseOfAlduin\dance\dance_of_death.wav); the record plays nothing when it's absent
recs['SNDR'].append(record('SNDR', fid('SNDR', 'dance_song'), [
    sub('EDID', z('COA_dance_song')), sub('CNAM', tsub('sndr_ui', 'CNAM')), sub('GNAM', struct.pack('<I', 0x00071E64)),
    sub('ANAM', z('fx\\CurseOfAlduin\\dance\\dance_of_death.wav')), sub('ONAM', tsub('sndr_ui', 'ONAM')), sub('LNAM', tsub('sndr_ui', 'LNAM')),
    sub('BNAM', struct.pack('<bBBBH', 0, 3, 128, 0, 0))]))

# music: Grimmvar's fight and a city freed play through Skyrim's own music system (music slider, ducking, no clash
# with the combat music: higher priority), from tracks cut out of the supplied library
for key, edid, track, flags, prio, fade in (('boss', 'COA_MUSBoss', 'Data\\Music\\CurseOfAlduin\\mus_boss.wav', 0x24, 1, 3.0),
                                           ('freed', 'COA_MUSFreed', 'Data\\Music\\CurseOfAlduin\\mus_freed.wav', 0x01, 1, 1.5),
                                           ('intro', 'COA_MUSIntro', 'Data\\Music\\CurseOfAlduin\\mus_intro.wav', 0x21, 1, 2.0),
                                           ('night', 'COA_MUSNight', 'Data\\Music\\CurseOfAlduin\\mus_night.wav', 0x04, 5, 6.0)):  # (Noah: the night's own song, low under it all; the file is his, deployed only)
    recs['MUST'].append(record('MUST', fid('MUST', key), [sub('EDID', z(edid + 'Track')), sub('CNAM', struct.pack('<I', 0x6ED7E048)), sub('ANAM', z(track))]))
    recs['MUSC'].append(record('MUSC', fid('MUSC', key), [sub('EDID', z(edid)), sub('FNAM', struct.pack('<I', flags)),
        sub('PNAM', struct.pack('<HH', prio, 10000)), sub('WNAM', struct.pack('<f', fade)), sub('TNAM', struct.pack('<I', fid('MUST', key)))]))
# the undead step only with the mod's own footsteps (Audio.cpp plays them on each footfall): their skins carry an empty
# footstep set, so the race's own (vanilla) steps stay quiet
recs['FSTS'].append(record('FSTS', fid('FSTS', 'silent'), [sub('EDID', z('COA_SilentFootsteps')), sub('XCNT', struct.pack('<5I', 0, 0, 0, 0, 0)), sub('DATA', b'')]))
# loading screens of our own among Skyrim's: the shrine or the lore book turning, and a hint
LOADING_TIPS = [
    "As Alduin flew from burning Helgen he shouted three words into the earth - SLEN TIID VO, Flesh, Time, Undo - and every barrow answered.",
    "Alduin's shout lies like a mist across the road to Sovngarde. The dead cannot pass to Shor's hall, so they rise instead.",
    "Free six cities and your path's secret wakes. When it is won, the Greybeards call - your wonder waits beneath High Hrothgar.",
    "An Echo Altar stands in every city. Upgrade your kit, take a relic or a perk - the night does not wait while you bargain.",
    "Gloomstalkers shriek to wound everyone near them. Kill them first.",
    "Necromancers hang back and raise more dead. Kill them first.",
    "Hold right mouse to gather a spell's full power in both hands. Let go too soon and the power gutters out.",
    "The dead you slay in an Echo Altar's light do not rise again: their souls slip through Alduin's mist to Sovngarde.",
    "At midnight an altar's stones sing. Touch them in the order they light, and the altar answers you.",
    "Solitude's bards know a shout that makes the dead very small. Free their city and Tiny Terrors is yours.",
    "Wake a city's Echo Altar and its dead sleep again: no curse-dead rise inside a freed city, by night or by day.",
    "Three dragons carry Alduin's words. Slay them and only his echo is left, on the summit of the Throat of the World.",
    "The altars take no gold - only the Cursed Essence the dead leave behind.",
    "Every spell the Echo Altar gives is the echo of a fallen mage's last. Carry it well.",
    "The violet fire in the altar is Alduin's own Thu'um, caught and turned back. The blue runes hold it there.",
    "Win Whiterun's altar and a dragon will answer your call: jump, then Activate in mid-air.",
]
for key, model in (('ls_shrine', 'CurseOfAlduin\\shrine\\shrine.nif'), ('ls_book', 'Clutter\\Books\\Book02LowPoly02.nif')):
    recs['STAT'].append(record('STAT', fid('STAT', key), [sub('EDID', z('COA_LoadScreen_' + key)), sub('OBND', struct.pack('<6h', -60, -60, 0, 60, 60, 200)),
        sub('MODL', z(model)), sub('DNAM', struct.pack('<fI', 90.0, 0))]))
for i, tip in enumerate(LOADING_TIPS):
    shrine = i % 2 == 0
    recs['LSCR'].append(record('LSCR', fid('LSCR', f'ls_{i}'), [sub('EDID', z(f'COA_LoadScreen{i:02d}')), sub('DESC', z(tip)),
        sub('NNAM', struct.pack('<I', fid('STAT', 'ls_shrine' if shrine else 'ls_book'))), sub('SNAM', struct.pack('<f', 0.55 if shrine else 2.2)),
        sub('RNAM', struct.pack('<3h', -10 if shrine else 20, 0, 0)), sub('ONAM', struct.pack('<2h', -180, 180)),
        sub('XNAM', struct.pack('<3f', 0.0, 0.0, -40.0 if shrine else 0.0))]))
# the undead speak only with the mod's own voice: a voice type no dialogue uses (Skyrim's draugr groans stay out)
recs['VTYP'].append(record('VTYP', fid('VTYP', 'silent'), [sub('EDID', z('COA_SilentVoice')), sub('DNAM', b'\0')]))

DREC, _ = dressing(S)
for (kind, key), r in DREC.items():
    if kind == 'STAT':
        recs['STAT'].append(record('STAT', fid('STAT', key), [
            sub('EDID', z('COA_' + key)), sub('OBND', struct.pack('<6h', -30, -30, 0, 30, 30, 60)),
            sub('MODL', z(r['model'])), sub('DNAM', struct.pack('<fI', 90.0, 0))]))
    else:
        data = bytearray(tsub('ligh', 'DATA'))
        c = int(r['color'], 16)
        struct.pack_into('<I', data, 4, int(r['radius']))
        struct.pack_into('<BBBB', data, 8, c >> 16, (c >> 8) & 255, c & 255, 0)
        recs['LIGH'].append(record('LIGH', fid('LIGH', key), [
            sub('EDID', z('COA_' + key)), sub('OBND', tsub('ligh', 'OBND')), sub('DATA', bytes(data)), sub('FNAM', struct.pack('<f', 1.0))]))

# bullet tracers: fast missiles that do nothing themselves (hitscan does the damage)
for p in S['projectiles']['rows']:
    key = 'bullet_' + p['id']
    pd = bytearray(tsub('proj_bullet', 'DATA'))
    struct.pack_into('<H', pd, 0, 0x0)                # plain magic missile: not a supersonic bullet (those draw no model)
    struct.pack_into('<f', pd, 4, 0.0)                # no drop
    struct.pack_into('<f', pd, 8, float(p['speed']))  # speed
    struct.pack_into('<I', pd, 36, 0)                 # no explosion
    struct.pack_into('<I', pd, 40, 0)                 # no flight sound
    struct.pack_into('<I', pd, 56, 0); struct.pack_into('<I', pd, 60, 0)   # no countdown / disable sounds
    recs['PROJ'].append(record('PROJ', fid('PROJ', key), [
        sub('EDID', z('COA_' + key)), sub('OBND', tsub('proj_bullet', 'OBND')), sub('MODL', z(p['model'])),
        sub('DATA', bytes(pd)), sub('NAM1', b'\0'), sub('VNAM', struct.pack('<I', 0))]))
    md = bytearray(tsub('mgef_firebolt', 'DATA'))
    struct.pack_into('<I', md, 0, 0x200 | 0x400 | 0x800)  # not hostile: a stray bolt is no crime
    struct.pack_into('<I', md, 24, 0)                 # no light
    struct.pack_into('<I', md, 32, 0)                 # no hit shader
    struct.pack_into('<I', md, 64, 1)                 # archetype: script (no effect)
    struct.pack_into('<i', md, 68, -1)
    struct.pack_into('<I', md, 72, fid('PROJ', key))  # our tracer
    struct.pack_into('<I', md, 76, 0)                 # no explosion
    struct.pack_into('<I', md, 92, 0)                 # no casting art in the hand
    struct.pack_into('<I', md, 96, 0)                 # no hit art
    struct.pack_into('<I', md, 100, 0)                # no impact data
    recs['MGEF'].append(record('MGEF', fid('MGEF', key), [
        sub('EDID', z('COA_' + key + 'Effect')), sub('MDOB', tsub('mgef_firebolt', 'MDOB')), sub('DATA', bytes(md)), sub('DNAM', z(''))]))
    sp = bytearray(tsub('spel_firebolt', 'SPIT'))
    struct.pack_into('<I', sp, 0, 0)                  # cost 0
    struct.pack_into('<I', sp, 4, 0x1)                # manual cost, no auto-calc
    recs['SPEL'].append(record('SPEL', fid('SPEL', key), [
        sub('EDID', z('COA_' + key + 'Spell')), sub('OBND', tsub('spel_firebolt', 'OBND')), sub('ETYP', tsub('spel_firebolt', 'ETYP')),
        sub('SPIT', bytes(sp)), sub('EFID', struct.pack('<I', fid('MGEF', key))), sub('EFIT', struct.pack('<fII', 0.0, 0, 0))]))
# muzzle flash light
ld = bytearray(tsub('ligh', 'DATA'))
struct.pack_into('<I', ld, 4, 320); struct.pack_into('<BBBB', ld, 8, 255, 170, 70, 0)
recs['LIGH'].append(record('LIGH', fid('LIGH', 'muzzle'), [sub('EDID', z('COA_MuzzleFlash')), sub('OBND', tsub('ligh', 'OBND')), sub('DATA', bytes(ld)), sub('FNAM', struct.pack('<f', 1.0))]))

RACES = {'draugr': 0x000D53, 'breton': 0x013741}
# the Iron Reaper's weapon: a draugr greatsword's two-handed swings, no visible blade (the scythe is part of its body)
ws = []
for name, hx in T['weap_draugr_gs']['subs']:
    b = bytes.fromhex(hx)
    if name == 'EDID': b = z('COA_ReaperScythe')
    elif name == 'FULL': b = z('Reaper Scythe')
    elif name == 'MODL': b = z('CurseOfAlduin\\reaper\\scythe_hidden.nif')
    elif name in ('MODT', 'DESC'): continue
    ws.append(sub(name, b))
recs['WEAP'].append(record('WEAP', fid('WEAP', 'reaper_scythe'), ws))
# Grimmvar's claws (one-handed rakes: a draugr's one-hand swings with nothing in the hand read as claw swipes) and the Gloomstalker's (quick dagger slashes): hidden weapons
# that give each its own native swing set; the scripted moves are in Director.cpp
for key, edid, label, anim, speed, reach, dmg in (('wyrm_claws', 'COA_WyrmClaws', 'Wyrm Claws', 1, 0.9, 1.6, 20),
                                                  ('shadow_claws', 'COA_ShadowClaws', 'Shadow Claws', 2, 1.45, 1.1, 14),
                                                  ('zombie_claws', 'COA_ZombieClaws', 'Grave Hands', 1, 1.15, 0.85, 6)):
    ws = []
    for name, hx in T['weap_draugr_gs']['subs']:
        b = bytearray(bytes.fromhex(hx))
        if name == 'EDID': b = z(edid)
        elif name == 'FULL': b = z(label)
        elif name == 'MODL': b = z('CurseOfAlduin\\reaper\\scythe_hidden.nif')
        elif name in ('MODT', 'DESC'): continue
        elif name == 'DNAM': b[0] = anim; struct.pack_into('<ff', b, 4, speed, reach)
        elif name == 'DATA': struct.pack_into('<H', b, 8, dmg)
        elif name in ('TNAM', 'NAM9', 'NAM8'): b = struct.pack('<I', 0)   # no Skyrim weapon sounds
        elif name == 'INAM': b = struct.pack('<I', 0)                     # no Skyrim impact set (its sounds)
        ws.append(sub(name, bytes(b)))
    ws.insert(ws.index(next(x for x in ws if x[:4] == b'WNAM')) + 1, sub('SNAM', struct.pack('<I', fid('SNDR', 'claw_swing'))))  # the swing: ours
    recs['WEAP'].append(record('WEAP', fid('WEAP', key), ws))

def tmpl_sub(t, name):
    return [bytes.fromhex(h) for n, h in T[t]['subs'] if n == name]

for c in S['creatures']['rows']:
    model = z(c['model'])
    race = RACES[c.get('race', 'draugr')]
    human = c.get('race', 'draugr') != 'draugr'
    bodt = bytearray(tsub('arma_skin', 'BODT'))
    if human:  # the whole figure is the skin: head, hair, body, hands, feet (the race's own parts stay hidden)
        struct.pack_into('<I', bodt, 0, 0x1 | 0x2 | 0x4 | 0x8 | 0x80)
    recs['ARMA'].append(record('ARMA', fid('ARMA', c['id']), [
        sub('EDID', z('COA_' + c['id'] + 'AA')), sub('BODT', bytes(bodt)), sub('RNAM', struct.pack('<I', race)),
        sub('DNAM', tsub('arma_skin', 'DNAM')), sub('MOD2', model), sub('MOD3', model), sub('SNDD', struct.pack('<I', fid('FSTS', 'silent')))]))
    # glowing eyes (tools/eyes.py): a second addon in slot FX01, skinned to the head
    eyes = z(f"CurseOfAlduin\\eyes\\{c['id']}_eyes.nif")
    ebodt = bytearray(tsub('arma_skin', 'BODT')); struct.pack_into('<I', ebodt, 0, 1 << 31)
    recs['ARMA'].append(record('ARMA', fid('ARMA', 'eyes_' + c['id']), [
        sub('EDID', z('COA_' + c['id'] + 'EyesAA')), sub('BODT', bytes(ebodt)), sub('RNAM', struct.pack('<I', race)),
        sub('DNAM', tsub('arma_skin', 'DNAM')), sub('MOD2', eyes), sub('MOD3', eyes)]))
    abodt = bytearray(bodt); struct.pack_into('<I', abodt, 0, struct.unpack_from('<I', abodt, 0)[0] | (1 << 31))
    recs['ARMO'].append(record('ARMO', fid('ARMO', c['id']), [
        sub('EDID', z('COA_Skin_' + c['id'])), sub('OBND', tsub('armo_skin', 'OBND')), sub('BODT', bytes(abodt)),
        sub('RNAM', struct.pack('<I', race)), sub('MODL', struct.pack('<I', fid('ARMA', c['id']))), sub('MODL', struct.pack('<I', fid('ARMA', 'eyes_' + c['id']))),
        sub('DATA', tsub('armo_skin', 'DATA')), sub('DNAM', tsub('armo_skin', 'DNAM'))]))
    src = 'npc_necro_tmpl' if human else 'npc_draugr'
    acbs = bytearray(tsub(src, 'ACBS'))
    struct.pack_into('<H', acbs, 8, int(c['level']))   # level
    struct.pack_into('<H', acbs, 18, 0)                # no template: everything comes from this record
    struct.pack_into('<I', acbs, 0, struct.unpack_from('<I', acbs, 0)[0] & ~0x1)  # male (DraugrRace has no female body)
    aidt = bytearray(tsub(src, 'AIDT')); aidt[0] = 2; aidt[1] = 4   # very aggressive, foolhardy
    subs = [sub('EDID', z('COA_' + c['id'])), sub('OBND', tsub(src, 'OBND')), sub('ACBS', bytes(acbs)),
            sub('VTCK', struct.pack('<I', fid('VTYP', 'silent'))), sub('RNAM', struct.pack('<I', race)), sub('WNAM', struct.pack('<I', fid('ARMO', c['id'])))]
    if False:  # (no Skyrim spells on our undead: their sounds are Skyrim's; the Voidbound cast our Void Hex instead) (frost, conjuration) and caster combat style
        spl = tmpl_sub(src, 'SPLO')
        subs += [sub('SPCT', struct.pack('<I', len(spl)))] + [sub('SPLO', b) for b in spl]
    wkey = {'scythe': 'reaper_scythe', 'wyrmclaws': 'wyrm_claws', 'shadowclaws': 'shadow_claws'}.get(c.get('weapon', 'none'))
    if wkey:
        subs += [sub('COCT', struct.pack('<I', 1)), sub('CNTO', struct.pack('<Ii', fid('WEAP', wkey), 1))]
    subs += [sub('AIDT', bytes(aidt)), sub('CNAM', tsub(src, 'CNAM')), sub('FULL', z(c['label'])), sub('DATA', b''),
             sub('DNAM', tsub(src, 'DNAM')), sub('ZNAM', tsub(src, 'ZNAM')), sub('NAM5', tsub(src, 'NAM5')),
             sub('NAM6', struct.pack('<f', float(c['heightScale']))), sub('NAM7', tsub(src, 'NAM7')), sub('NAM8', tsub(src, 'NAM8')),
             sub('QNAM', tsub(src, 'QNAM'))]
    recs['NPC_'].append(record('NPC_', fid('NPC_', c['id']), subs))

# The Mod Configuration menu's page (SkyUI + MCM Helper): a quest running from the start with our MCM script
# (CurseOfAlduin_MCM, a bare MCM_ConfigBase: tools/mcm.py) and SkyUI's reload watcher on the player. The page itself
# is Data/MCM/Config/CurseOfAlduin/config.json.
def wstr(t): b = t.encode('cp1252'); return struct.pack('<H', len(b)) + b
vmad = (struct.pack('<hhH', 5, 2, 1) + wstr('CurseOfAlduin_MCM') + b'\x01' + struct.pack('<H', 1) + wstr('ModName') + b'\x02\x01' + wstr('The Curse of Alduin') +
        b'\x02\x00\x00\x00\x00\x01\x00\x00\x00\x00\x00\x00\x08\x00\x01\x05\x00\x02\x00\x01\x00' + wstr('SKI_PlayerLoadGameAlias') + b'\x00\x00\x00')
recs['QUST'].append(record('QUST', fid('QUST', 'mcm'), [
    sub('EDID', z('CurseOfAlduin_MCM_Quest')), sub('VMAD', vmad), sub('FULL', z('The Curse of Alduin MCM')),
    sub('DNAM', bytes.fromhex('110100ff0000000000000000')), sub('NEXT', b''), sub('ANAM', struct.pack('<I', 1)),
    sub('ALST', struct.pack('<I', 0)), sub('ALID', z('PlayerAlias')), sub('FNAM', struct.pack('<I', 0)),
    sub('ALFR', struct.pack('<I', 0x14)), sub('VTCK', struct.pack('<I', 0)), sub('ALED', b'')]))

# Each city's Echo Altar in Skyrim's Quests journal: one quest per city (Dawnguard's crest). Stage 10 tells the altar's
# call; stage 20+i the story of trial i when it is taken up (any three, in any order); stage 100 the city's Dragon Priest; stage
# 200 when the city is freed. Objectives: 0 choose a trial at the altar, 1-5 the trials, 6 slay the Dragon Priest (src/Curse.cpp
# Journal shows and ticks them). One alias, the Target, which the game points at where the trial wants you: its compass and
# map marker. (Counts and seconds follow Skyrim's difficulty, so the log gives them in the trial's own HUD line instead.)
CU = S['curse']
def fill(t, c):
    return t.replace('{city}', c['town']).replace('{landmark}', c.get('landmark', ''))
def unnumbered(t):  # the journal can't know the difficulty: "{n} of the risen" -> "the risen", "{s} seconds" -> "the time the altar asks"
    return t.replace('Put {n} of the risen', 'Put the risen').replace('Slay {n} of the risen', 'Slay the risen').replace('{n} waves', 'Wave upon wave').replace('Clear {n} whole waves', 'Clear whole waves').replace('clear {n} waves', 'clear the waves') \
            .replace('before {s} seconds pass', 'before the altar\'s time runs out').replace('Hold the circle for {s} seconds.', 'Hold the circle until the runes blaze.')
for c in CU['cities']:
    boss = CU['bosses'][c['town']]
    subs = [sub('EDID', z('COA_Rites_' + c['town'])), sub('FULL', z('The Echo Altar: ' + c['town'])),
            sub('DNAM', struct.pack('<HBBII', 0x0000, 60, 0xFF, 0, 10)), sub('NEXT', b'')]
    # (Noah: "update the Echo Altar's quest description") the journal shows the latest entry only: each one opens with what
    # the altar asks as a whole, then the trial in hand
    # (Noah: "much shorter text, and the steps you still need to do in view - no check mark until it's done") a line or two;
    # the steps themselves are the objectives below (ticked only once won)
    # (Noah, 2026-11-23: the trials remade to the story) four, one after another, the last calling the Dragon Priest out
    # (Noah, Dec 16: the trials redesigned - four drawn from a pool of twelve at each altar, then the Dragon Priest) the journal can't
    # know which four: it names them by their place in the order; the altar's menu and the line under the compass name each one
    overview = (f"Win the three trials the Echo Altar of {c['town']} sets, one after another, at night. Then {boss['name']}, "
                f"its Dragon Priest, comes for you - slay it to free the city.")
    stages = [(10, overview)]
    ordn = ('first', 'second', 'third')
    stages += [(20 + i, overview + f"\n\nNow: the altar's {ordn[i]} trial - its task is carved on the altar, and shown under the compass at night.") for i in range(3)]
    stages += [(100, f"The three trials are won. {boss['name']} walks the night in {c['town']} - slay it and the altar wakes.")]
    for st, text in stages:
        assert '{' not in text, text
        subs += [sub('INDX', struct.pack('<HBB', st, 0, 0)), sub('QSDT', b'\x00'), sub('CNAM', z(text))]
    subs += [sub('INDX', struct.pack('<HBB', 200, 0, 0)), sub('QSDT', b'\x01'), sub('CNAM', z(c['town'] + ' is free. ' + CU['liftedText'].replace('{city}', c['town'])))]
    objectives = [f"Take up the trials at the Echo Altar of {c['town']}"] + [f"Win the altar's {o} trial" for o in ('first', 'second', 'third')] + [f"Slay {boss['name']}, the Dragon Priest"]
    for i, text in enumerate(objectives):
        subs += [sub('QOBJ', struct.pack('<H', i)), sub('FNAM', struct.pack('<I', 0)), sub('NNAM', z(text)),
                 sub('QSTA', struct.pack('<iI', 0, 1))]
    subs += [sub('ANAM', struct.pack('<I', 1)), sub('ALST', struct.pack('<I', 0)), sub('ALID', z('Target')),
             sub('FNAM', struct.pack('<I', 0x2 | 0x10)), sub('VTCK', struct.pack('<I', 0)), sub('ALED', b'')]
    recs['QUST'].append(record('QUST', fid('QUST', 'rites_' + c['town']), subs))

# the night's undead: one faction, allies to each other (no infighting), enemies of the player
recs['FACT'].append(record('FACT', fid('FACT', 'undead'), [
    sub('EDID', z('COA_UndeadFaction')), sub('FULL', z('Undying')),
    sub('XNAM', struct.pack('<IiI', fid('FACT', 'undead'), 0, 2)),     # self: ally
    sub('XNAM', struct.pack('<IiI', 0x00000DB1, -100, 1)),             # PlayerFaction: enemy
    sub('DATA', struct.pack('<I', 0))]))

# the Curse of Alduin: each city's progress (step*1000 + progress) and whether the prologue was read; saved with the game
for key, edid in [('curse_' + c['town'], 'COA_Curse_' + c['town']) for c in S['curse']['cities']] + [('cursedraw_' + c['town'], 'COA_CurseDraw_' + c['town']) for c in S['curse']['cities']] + [('curse_pool', 'COA_CursePool')] + [('curse_intro', 'COA_CurseIntro'), ('stand_layout', 'COA_StandLayout')]:
    recs['GLOB'].append(record('GLOB', fid('GLOB', key), [sub('EDID', z(edid)), sub('FNAM', b'f'), sub('FLTV', struct.pack('<f', 0.0))]))

# The Curse of Alduin: the lore book, and A Survivor's Guide (both in the pack when a character is made)
def lore_text():
    # (Noah: "clean up and simplify ... the Curse of Alduin lore book so it's easier to understand") short chapters, plain
    # words: what happened, what rises, what to do about it, and how it ties to the Dragonborn's own story
    img = lambda n, w, h: f"<p align='center'><img src='img://Textures/CurseOfAlduin/Book/{n}.png' width='{w}' height='{h}'></p>"
    out = [f"<font face='$HandwrittenFont'>", img('sigil', 200, 200),
           "<p align='center'><font size='30'>THE CURSE OF ALDUIN</font></p>",
           "<p align='center'>Written at High Hrothgar by a Greybeard who broke his silence, for whoever lived through Helgen</p>",
           "[pagebreak]", "<p align='center'><font size='24'>I. What Happened</font></p>", img('helgen', 300, 176),
           "<p>Alduin attacked Helgen, but he did not stay to finish it. As he flew north he shouted three Words into the earth: <b>SLEN TIID VO</b> - Flesh, Time, Undo. "
           "It is the shout he uses to raise his dragons from their burial mounds. This time it fell on every grave in Skyrim.</p>",
           "<p>His shout also hangs like a mist across the road to <b>Sovngarde</b>, so the dead of Skyrim cannot pass on. They lie restless in the ground. "
           "By day they sleep. When the sun goes down, they rise.</p>",
           "[pagebreak]", "<p align='center'><font size='24'>II. The Dead</font></p>", img('graves', 300, 176),
           "<p>Each night the dead come in <b>waves</b>, more of them and harder to kill as the nights go on. They walk out of <b>torn portals</b> of green fire, a handful from each, "
           "on open ground - roads and fields, never inside a house, and never within ten metres of you. Dawn comes only when the last wave falls.</p>",
           "<p>The first nights belong to the dead and the beasts: the walking dead and the Thriceborn, the Rag Draugr, rotten skeletons and plague wolves. "
           "Then come Bonemen and the draugr warlords, Draman Brutes, Ash Spawn and werewolves. From the tenth night the <b>nightwalkers</b> join them, far faster than the rest, "
           "and at the last the Daedra - Clannfear, Daedroth, Dremora - and the Overlords.</p>",
           "<p>The night's dead never cast spells, loose arrows or shout; they come at you with tooth and blade. "
           "Every fifth night a great <b>boss</b> walks with them; it and the champions come alone, each through a red portal greater than the rest.</p>",
           "[pagebreak]", "<p align='center'><font size='24'>III. The Echo Altars</font></p>", img('wards', 300, 176),
           # (Noah, 2026-11-19: "make the reveal to who rose the altars and who the voice is slowly as the echo altars are freed so it
           # feels like a mystery unfolding") a paragraph opening {freed>=N} shows in the Codex only once N altars are free
           "<p>No one living remembers who raised the <b>Echo Altars</b>. One stands in every hold, older than the city around it. "
           "Every mage who fell in the Dragon War gave a last spell to them, which is why an altar can still make your weapons and spells stronger, "
           "give you the runes you crush for their power, and call your dragon.</p>",
           "<p>Alduin's return woke the altars only halfway. Each one is held silent by a <b>Dragon Priest</b>, still bound by his old oath to Alduin.</p>",
           "<p>{freed>=2}The altars are older than the Empire, older than the first Emperor's grandfathers. They were raised while dragons still ruled the sky.</p>",   # (Dec 15: Felldir's lore removed)
           "[pagebreak]", "<p align='center'><font size='24'>IV. Waking an Altar</font></p>",
           "<p>Stand at an altar and it sets you three <b>trials</b>, one after another, chosen from those the Tongues left behind - no two altars "
           "the same until all have been asked. Fill its ring of runes with souls, break the rot it has spread, hold it against the dead, "
           "chase down the one that stole its stone. When the third is won its Dragon Priest comes for you. Kill him and the altar wakes.</p>",
           "<p>A woken altar makes its city a <b>sanctuary</b>: none of the curse's dead rise inside it, by night or by day. Step outside its walls and they find you again.</p>",
           "[pagebreak]", "<p align='center'><font size='24'>V. The Dragonborn's Road</font></p>",
           "<p>The Curse walks beside your own story; it does not replace it. Your own road against Alduin - the Greybeards, Paarthurnax, Sovngarde - is still ahead of you.</p>",
           "<p>Even if Alduin himself falls in Sovngarde, the Curse does not die with him. A shout, once spoken, keeps its own voice: his three Words still ring in the earth, "
           "and his <b>Echo</b> still circles the Throat of the World. Only the altars can silence it.</p>",
           "<p><b>Riverwood's</b> altar, nearest Helgen, wakes first. <b>Whiterun's</b> answers once your first dragon is slain, and gives you a dragon to ride - and its Thu'um, "
           "<i>Dragon's Updraft</i>. <b>Solitude's</b> bards give you <i>Tiny Terrors</i>.</p>",
           "<p>Free six cities and the four paths' <b>secrets</b> wake, one at a time. Win one and the Greybeards call you to <b>High Hrothgar</b>: its <b>wonder</b> floats waiting "
           "in the great hall, and any path may take it up.</p>",
           "<p>Each woken altar still sings. Answer its stones and it burns with a <b>sign</b> of its city. When all ten have answered, ring <b>Helgen's bell</b> by night and live through what comes; "
           "break the five <b>glyphs</b> that burn on Skyrim's landmarks after dark; turn the four <b>dials</b> to the signs they name. Then the seven stones wait on the Throat of the World. "
           "Fill them with souls and Alduin's <b>Echo</b> comes. End it, and the Curse is broken.</p>",
           "<p>Three of his Words walk as <b>dragons</b> once all four wonders are won: <b>SLEN</b> in the Reach, <b>TIID</b> at Labyrinthian and <b>VO</b> on Mount Anthor. You need not face them - but each leaves its power to the one who does.</p>",
           "[pagebreak]", "<p align='center'><font size='24'>VI. The Voices of the Holds</font></p>",
           "<p><b>Whiterun</b>: <i>Dragon's Updraft</i>. A whirlwind lifts you high - and a dragon to carry you.</p>",
           "<p><b>Solitude</b>: <i>Tiny Terrors</i>. The common dead near you shrink to knee height for twenty seconds, hit like toddlers and fall to a single blow - dragons, elites and bosses are untouched. Once a wave.</p>"]
    out += [
            "[pagebreak]", f"<p>{S['curse']['freedAll']}</p>", "<p align='right'><i>- written in the silence of High Hrothgar</i></p>", "</font>"]
    return '\n'.join(out)

def guide_text():
    p = lambda t: f"<p>{t}</p>"
    h = lambda t: f"<p align='center'><font size='24'>{t}</font></p>"
    out = ["<font face='$HandwrittenFont'>", "<p align='center'><font size='28'>A SURVIVOR'S GUIDE TO THE LONG NIGHT</font></p>",
           "<p align='center'>Notes left at the Sleeping Giant Inn by one who made it this far. Read them before dusk.</p>",
           "[pagebreak]", h("Day and Night"),
           p("A day lasts about twenty minutes. By day the dead sleep: rest, explore, spend what you earned. "
             "At dusk they come in <b>waves</b>, out of green portals torn open round you (the strongest through red ones). Each wave brings a few more than the last, and each night a few more again: "
             "the first night is three small waves, and a wave is added every second night, up to eight. The night does not end until the last wave is down - then dawn breaks."),
           p("You cannot rest while the dead walk - but once they have risen, the wait menu can skip the whole night (it does not count)."),
           "[pagebreak]", h("Cursed Essence"),
           p("Every risen thing you kill leaves Cursed Essence. A headshot leaves more, and a kill with a blade or a spell more still. "
             "Cursed Essence is the only coin the Echo Altars take."),
           "[pagebreak]", h("The Echo Altar"),
           p("Every city has one. Look into its star and press Activate. Its menu does not stop the night. Move through it with the D-pad (or W and S) and take a row with A (or Enter); B leaves."),
           p("<b>Your class</b> - Necromancer, Battle-mage, Alchemist or Doomcaller, chosen at the top of the altar (a change costs 10,000 Cursed Essence). Each keeps its own gear and spells when you change; collect your starting kit from the Kit tab."),
           p("<b>Your kit</b> - every item your class carries, with its tier and the price of its next upgrade: Base, Tier I, Tier II, then Legendary - each tier a new power."),
           p("<b>The Armory</b> - each class has six spells (or summons, poisons or shouts) of its own: the first is free, the rest open with your 2nd, 4th, 6th, 8th and 9th city freed, and each grows from Base to Legendary."),
                      p("<b>Relics</b> - every Dragon Priest you slay leaves a relic for your class: take it at any altar."),
           p("<b>Perks</b> - one of each a life: death takes them all."),
           p("<b>Trials</b> - the quest that wakes the altar. It sets three, drawn from a pool, won one after another (take up the first in its Trials section). "
             "After the third the city's Dragon Priest comes. Slay it and the night ends at once - dawn breaks and the city is safe for good. Skyrim's difficulty sets how hard the trials are."),
           "[pagebreak]", h("The Twelve Trials"),
           p("Every trial is won at night, and your party shares them. A failed trial begins again 30 s later."),
           p("<b>Hold the Light</b> - slay the dead inside the ring of runes round the altar; it fills with their souls. <b>Purge the Rot</b> - break the rot-seals out in the city before more dead crawl from them. "
             "<b>Defend the Altar</b> - the dead go for the stone, not you: keep it standing. <b>Capture the Stones</b> - stand at each lit runestone until it wakes."),
           p("<b>Shoot the Totems</b> - small dragon skulls hide on roofs and ledges: hit each with anything. <b>Blood Moon</b> - survive a red sky, twice the dead and no wound healing on its own. "
             "<b>Spirit Ravens</b> - bring down the ravens circling the city. <b>The Wraiths</b> - nothing hurts them outside the altar's light: lure them in."),
           p("<b>The Marked One</b> - kill the one running off with the altar's stone before it escapes. <b>The Altar's Challenge</b> - kill by its rule: steel only, magic only, or untouched. "
             "<b>Carry the Souls</b> - walk through the souls of the slain and bring them to the altar; a wound drops them. <b>Echo Shards</b> - grab the shards the dead drop before they fade."),
           "[pagebreak]", h("Spells"),
           p("Each spell casts in its own way: some are a tap - a fireball, a lance of ice - and some are held, pouring a stream or a beam for as long as you hold. "
             "The same spell in both hands casts together, stronger and wider. Magicka comes back fast."),
           p("<b>What they leave on the dead</b> - a small coin over a foe's health bar shows each: <b>Burning</b> (fire, 4 s), <b>Shadowflame</b> (violet fire, twice as hot, 4 s), "
             "<b>Slowed</b> (frost, 10 s), <b>Shocked</b> (lightning, a moment), <b>Poisoned</b> (4 s), <b>Acid</b> (the sickle's burn, 5 s), "
             "<b>Weakened</b> (they take 35% more, 5 s), <b>Death Mark</b> (they take 25% more, 10 s) and <b>Drained</b> (their life flows to you)."),
           "[pagebreak]", h("Shouts"),
           p("Two cities teach a Thu'um of their own. Free <b>Whiterun</b> and <i>Dragon's Updraft</i> is yours; free <b>Solitude</b> and its bards give you <i>Tiny Terrors</i>. Equip them like any shout. A shout's cooldown shows on the rim of your stat plate."),
           "[pagebreak]", h("The Dragon"),
           p("Wake Whiterun's altar and a dragon will answer you. Jump and press Activate in mid-air: it swoops down and you take hold of its harness."),
           p("Steer with the stick or WASD. Forward dives, back climbs. Attack to make it breathe fire on the dead below - only the dead, never your friends. "
             "At the altar you can make deeper bonds with it."),
           "[pagebreak]", h("The Reliquary"),
           p("In the great hall of <b>High Hrothgar</b> the Greybeards keep the Reliquary of the Tongues: a place over each bench for each path's wonder, "
             "and Alduin's Bane above the fire. Each wonder shows there, waiting, until it is won."),
           p("Win one of the four secrets and the Greybeards' shout rolls across Skyrim - its <b>wonder</b> waits for you in the great hall. Go and take it up. "
             "Every wonder answers to every class: win them all and mix your own build."),
           "[pagebreak]", h("The Wonder Weapons"),
           p("<b>Bonelord's Greatblade</b> (Necromancer) - a greatsword of fused bone; its heavy blows fling a wave of shadow through a line of the dead, and every 20 kills a Bonelord rises to fight beside you."),
           p("<b>Spectral Javelin</b> (Battle-mage) - charge it overhand and throw: it bursts in a spectral blast, leaps on to others nearby, then flies back to you through all in its way."),
           p("<b>Catalyst Wand</b> (Alchemist) - a beam of all six blade poisons braided together: every one it holds carries them all at once."),
           p("<b>Dragon Slayer</b> (Doomcaller) - a dragonbone greatsword; its blows loose golden fireballs, and its heavy calls a rain of them down."),
           p("When the three dragons fall, every wonder wakes to its <b>Legendary</b> form."),
           "[pagebreak]", h("The Three Dragons"),
           p("With all four wonders won (a party pools theirs), Alduin's three words wake as dragons, each at its own place: <b>SLEN</b> - Slenvahrin, at the cult's old shrine in the Reach; "
             "<b>TIID</b> - Tiidrah, in the courtyard of Labyrinthian; <b>VO</b> - Vonahlok, on Mount Anthor. Your compass marks them."),
           p("Go there at night. The dead rise round you in waves; when the last wave falls, the dragon comes. Slay it and its word is silenced for good, its power yours: "
             "<b>SLEN</b> - everything you wield hits 15% harder; <b>TIID</b> - the night's blows hurt you 20% less; <b>VO</b> - your magicka returns 50% faster."),
           p("Leave the place, or let dawn come, and the siege falls quiet until you return."),
           "[pagebreak]", h("The Echo of Alduin"),
           p("With the three dragons dead and every Echo Altar awake, the <b>Echo of Alduin</b> waits on the summit of the Throat of the World. Climb it at night: the dead of all Skyrim answer him one last time. "
             "Kill the Echo and the Curse of Alduin is broken - the nights are only nights again."),
           "[pagebreak]", h("The Hall of the Awakened"),
           p("With the curse broken, the Reliquary becomes the <b>Hall of the Awakened</b>. Its stations:"),
           p("<b>Alduin's Bane</b> - a black blade of dragon bone, its cracks glowing like embers: every swing flings a slash of embers and flame 8 m down the line, and a heavy swing pours Alduin's own fire breath over the dead before you. Its kills fill it with souls; at twenty, meteors storm down round you for 8 s. "
             "<b>The First Dragonborn's Regalia</b> - while you wear its robes, everything you wield hits 25% harder, every blow on you is 25% softer, and your magic costs a quarter less and returns faster. "
             "<b>The Bone-Wyrm's Skull</b> - your dragon wears Alduin's bones (touch it again to change back)."),
           p("<b>Brazier of the Endless Night</b> - while it burns the curse comes back and never sleeps: each night's last wave brings the next night at once. A freed city is still safe. "
             "<b>Seat of the Awakened</b> - begin again: every city falls back under the curse and the nights start over, the dead 50% tougher each cycle. "
             "Your wonders, powers and gear stay yours; free the altars again and the Echo returns."),
           "[pagebreak]", h("Whispers of the Altars"),
           p("Each path keeps a secret, and it is the only road to the path's <b>wonder</b>. The secrets wake once six cities are free, "
             "and each begins with a sign of its own that only that path will see. Listen at the altars: the voice in the stone hints at yours. "
             "Once a secret has begun, walk up to any altar and the voice tells you which city the next step waits in, in a riddle; at that city's altar "
             "it tells you what to do there, and when a step is done it says so. Everything it has said stays in the altar's Whispers. "
             "Win a secret and the Greybeards call you to High Hrothgar. The four secrets are "
             + ', '.join(f"<i>{e['title']}</i>" for e in S['eggs']['rows'][:-1]) + f" and <i>{S['eggs']['rows'][-1]['title']}</i>."),
           ] + [
           "[pagebreak]", h("Event Nights and Themed Waves"),
           p("From night 8, about one night in eight is an <b>event night</b>: a Goblin Raid, a Harpy Swarm, Armored Champions or a Blood Fog. The whole night belongs to it - and it pays <b>double Cursed Essence</b>, with the dead coming twice as fast."),
           p("On ordinary nights, from the third wave, about one wave in six is <b>themed</b> the same way. Its name shows on the wave dial under the compass."),
           p("About one night in five, halfway through, <b>something stirs in the dark</b>: a mini-boss, with spoils for everyone in the party."),
           "[pagebreak]", h("Falling"),
           p("At every dawn, and whenever an altar wakes, the day is saved. If you fall, you wake at that dawn. In a party, stand over a fallen friend and hold Activate to lift them."),
           p("Good luck. Stay out of the barrows after dark."), "</font>"]
    return '\n'.join(out)

def inv_model(key, nif):
    """(Dec 25, his Keep: the books and altar pages) what the inventory stands over a book's card: its own model. MODL stays Skyrim's book: the reading menu opens that one's covers"""
    recs.setdefault('STAT', []).append(record('STAT', fid('STAT', key), [sub('EDID', z('COA_' + ''.join(w.capitalize() for w in key.split('_')))), sub('OBND', struct.pack('<6h', -10, -4, -12, 10, 4, 12)),
        sub('MODL', z(f'CurseOfAlduin\\items\\{nif}.nif')), sub('DNAM', struct.pack('<fI', 90.0, 0))]))
    return fid('STAT', key)
for key, edid, name, text, model in (('dirge', 'COA_UndyingDirgeBook', 'The Curse of Alduin', __import__('re').sub(r'\{freed>=\d+\}', '', lore_text()), 'Clutter\\Books\\Book02LowPoly02.nif'),
                                     ('guide', 'COA_SurvivorsGuide', "A Survivor's Guide to the Long Night", guide_text(), 'Clutter\\Books\\Book02LowPoly02.nif')):
    recs.setdefault('BOOK', []).append(record('BOOK', fid('BOOK', key), [
        sub('EDID', z(edid)), sub('OBND', bytes.fromhex('f5fff1fffdff0b000f000300')), sub('FULL', z(name)),
        sub('MODL', z(model)), sub('DESC', z(text)),
        sub('KSIZ', struct.pack('<I', 1)), sub('KWDA', struct.pack('<I', 0x000937A2)),
        sub('DATA', struct.pack('<BBHIIf', 0, 0, 0, 0, 25, 1.0)), sub('INAM', struct.pack('<I', inv_model('inv_' + key, {'dirge': 'book_curse', 'guide': 'book_survivor'}[key]))), sub('CNAM', struct.pack('<I', 0))]))

# ---- (Noah: "a guide book for each class that tracks progression") the four class guides (sheet: guides), given when the
# class is chosen; read in the Codex (src/Hud.cpp), which adds the live 'Your Progress' page. The book's own text is the
# same chapters, should the Codex ever not show.
# (Dec 24: the class guides' Tablet page listed weapons cut from its pool weeks ago) its weapons, from sheets/tablet.json itself
import re
for _c in S['guides']['shared']:
    if '@weapons' in _c['paras']:
        _k = _c['paras'].index('@weapons')
        _w = [r for r in S['tablet']['rows'] if r['pool']]
        _c['paras'][_k:_k + 1] = [f"<b>{r['label']}</b> ({r['rarity'].capitalize()}, {r['uses']} {'throws' if r['type'] == 'throw' else 'uses'}) - " + re.sub(r'^An? ([^.]*)\. ([A-Z0-9])', lambda m: m.group(0)[0].lower() + m.group(0)[1:-3] + ': ' + m.group(2).lower(), r['power']) for q in ('rare', 'epic', 'legendary') for r in _w if r['rarity'] == q]
G = S['guides']
GUIDE_KEEP = ['The Dragon', 'The Reliquary', 'The Wonder Weapons', 'The Three Dragons', 'The Echo of Alduin', 'The Hall of the Awakened',
              'Whispers of the Altars', 'Event Nights and Themed Waves', 'Falling']   # (the old Survivor's Guide's chapters still true)
def guide_chapters(cls):
    out = [(c['title'], '', c['paras']) for c in cls['chapters']]
    out.insert(1, (G['progressTitle'], '@progress', []))   # (second: right after who you are)
    out.insert(2, ('Debuffs', '@debuffs', []))   # (Dec 18, his pick "A legend page": every debuff's emblem, name and what it does - drawn by src/Hud.cpp)
    out += [(c['title'], '', c['paras']) for c in G['shared'][:-1]]
    return out
def guide_tail():
    return [(c['title'], '', c['paras']) for c in G['shared'][-1:]]
def class_book_text(cls, extra):
    out = ["<font face='$HandwrittenFont'>", f"<p align='center'><font size='28'>{cls['book'].upper()}</font></p>"]
    for title, image, paras in guide_chapters(cls) + extra + guide_tail():
        if image in ('@progress', '@debuffs'):
            continue
        out += ['[pagebreak]', f"<p align='center'><font size='24'>{title}</font></p>"] + [f'<p>{q}</p>' for q in paras]
    return '\n'.join(out + ['</font>'])

# ---- Stage 2 (sheet: echo, src/Echo.cpp): the Echo Stones' pages, the hunt's globals, the Reliquary under High Hrothgar
E = S['echo']
WON = {w['id']: w for w in E['wonders']}
for key in ['echo_pages', 'echo_parts', 'echo_forged', 'echo_held', 'echo_words'] + ['echo_kill_' + q['id'] for q in E['parts'] if q['how'] == 'kill']:
    recs['GLOB'].append(record('GLOB', fid('GLOB', key), [sub('EDID', z('COA_' + ''.join(w.capitalize() for w in key.split('_')))), sub('FNAM', b'f'), sub('FLTV', struct.pack('<f', 0.0))]))

# ---- (Noah) the hidden quests (sheet: eggs, src/Eggs.cpp): a global per quest (its step and progress), one for the gifts
# won, and a lesser power for each summon (and Winterhold's beam) - the power does nothing itself: Eggs::OnSpellCast does
for e in S['eggs']['rows']:
    for k, ed in (('egg_' + e['id'], 'COA_Egg_' + e['id']), ('egg_' + e['id'] + '_town', 'COA_Egg_' + e['id'] + '_Town')):
        recs['GLOB'].append(record('GLOB', fid('GLOB', k), [sub('EDID', z(ed)), sub('FNAM', b'f'), sub('FLTV', struct.pack('<f', 0.0))]))
recs['GLOB'].append(record('GLOB', fid('GLOB', 'egg_gifts'), [sub('EDID', z('COA_EggGifts')), sub('FNAM', b'f'), sub('FLTV', struct.pack('<f', 0.0))]))
# (Noah, 2026-11-19: "give the echo altar an entrance when first discovering it") the altars risen so far, a bit a city
recs['GLOB'].append(record('GLOB', fid('GLOB', 'altar_seen'), [sub('EDID', z('COA_AltarSeen')), sub('FNAM', b'f'), sub('FLTV', struct.pack('<f', 0.0))]))
for _i in range(6):   # (Noah, 2026-11-24: the altar's Talk) the prompts already asked, 24 to a global (kept in the save)
    recs['GLOB'].append(record('GLOB', fid('GLOB', f'talk_heard_{_i}'), [sub('EDID', z(f'COA_TalkHeard{_i}')), sub('FNAM', b'f'), sub('FLTV', struct.pack('<f', 0.0))]))
for k, e in (('ritual_souls', 'COA_RitualSouls'), ('ritual_stand', 'COA_RitualStand')):   # (the staffs' last step: souls fed to each, the one on its stand)
    recs['GLOB'].append(record('GLOB', fid('GLOB', k), [sub('EDID', z(e)), sub('FNAM', b'f'), sub('FLTV', struct.pack('<f', 0.0))]))
for k, e in (('main_egg', 'COA_MainEgg'), ('main_dials', 'COA_MainDials'), ('main_seed', 'COA_MainSeed')):   # (Dec 19: the main story egg - src/CurseMain.inl)
    recs['GLOB'].append(record('GLOB', fid('GLOB', k), [sub('EDID', z(e)), sub('FNAM', b'f'), sub('FLTV', struct.pack('<f', 0.0))]))
recs['GLOB'].append(record('GLOB', fid('GLOB', 'main_lore'), [sub('EDID', z('COA_MainLore')), sub('FNAM', b'f'), sub('FLTV', struct.pack('<f', 0.0))]))   # (Dec 19) the lore shards found, a bit each
recs['STAT'].append(record('STAT', fid('STAT', 'inv_loreshard'), [sub('EDID', z('COA_InvLoreShard')), sub('OBND', struct.pack('<6h', -12, -12, -30, 12, 12, 30)),
    sub('MODL', z('CurseOfAlduin\\trial\\echoshard.nif')), sub('DNAM', struct.pack('<fI', 90.0, 0))]))
for _n, r in enumerate(S['lore']['rows'], 1):   # (Dec 19, his pictures) the 12 lore shards: his painting at the top, the shard's words under it
    _txt = '\n'.join(["<font face='$HandwrittenFont'>", f"<p align='center'><img src='img://Textures/CurseOfAlduin/lore/{r['id']}.dds' width='290' height='163'></p>",
                      f"<p align='center'><font size='24'>{r['title'].upper()}</font></p>", f"<p align='center'><font size='16'><i>Echo Shard {_n} of 12</i></font></p>",
                      f"<p>{r['text']}</p>", "</font>"])
    recs.setdefault('BOOK', []).append(record('BOOK', fid('BOOK', r['id']), [
        sub('EDID', z('COA_Lore_' + r['id'])), sub('OBND', bytes.fromhex('f5fff1fffdff0b000f000300')), sub('FULL', z('Echo Shard: ' + r['title'])),
        sub('MODL', z('CurseOfAlduin\\trial\\echoshard.nif')), sub('DESC', z(_txt)),
        sub('KSIZ', struct.pack('<I', 1)), sub('KWDA', struct.pack('<I', 0x000937A2)),
        sub('DATA', struct.pack('<BBHIIf', 0, 0, 0, 0, 0, 0.1)), sub('INAM', struct.pack('<I', fid('STAT', 'inv_loreshard'))), sub('CNAM', struct.pack('<I', 0))]))
recs['GLOB'].append(record('GLOB', fid('GLOB', 'test_kit'), [sub('EDID', z('COA_TestKit')), sub('FNAM', b'f'), sub('FLTV', struct.pack('<f', 0.0))]))  # (Noah's test characters)

def how_text(q):
    w = WON[q['wonder']]['label']
    if q['how'] == 'boss':
        return f"<b>{q['label']}</b> (for {w}): it falls from {q['town']}'s Dragon Priest when the altar there is freed."
    if q['how'] == 'relic':
        return (f"<b>{q['label']}</b> (for {w}): a reliquary burning with blue Tongue-fire waits at <b>{q['site']}</b>. It wakes only at night: "
                f"come near after dusk and its guardians rise. Kill them all, then walk up to the reliquary and the part is yours.")
    return (f"<b>{q['label']}</b> (for {w}): at <b>{q['site']}</b>, at night, kill the dead that come for you near its door. "
            f"A counter shows how many more it needs; when it is full, the part is yours.")

def page_text(town):
    # (the story) each freed altar's page is a Tongue's own writing: Jurgen Windcaller's followers, on the city's Dragon Priest
    # and the words cut into its altar's heart-stone (the staffs' parts hunt it once described is retired)
    pg = E['pages'][town]
    boss = S['curse']['bosses'].get(town, {})
    sh = next((h for h in S['shouts']['rows'] if h.get('town') == town), None)
    out = ["<font face='$HandwrittenFont'>", f"<p align='center'><font size='26'>THE BROKEN WORDS</font></p><p align='center'><font size='22'>{town}</font></p>",
           f"<p><i>{pg['echo']}</i></p>", "<p align='center'>~</p>"]
    if boss:
        out.append(f"<p>The Dragon Priest of {town}: <b>{boss['name']}</b>. {boss['text']}</p>")
    if sh:
        out.append(f"<p>The words on the heart-stone: <b>{' '.join(sh['words'])}</b> ('{' '.join(sh['translations'])}') - <i>{sh['label']}</i>. "
                   "Activate the woken altar and choose <b>Learn the Thu'um</b>: the runes give the shout up to you, as a Word Wall would.</p>")
    out += [f"<p align='right'><i>- {pg['by']}</i></p>", "</font>"]
    return '\n'.join(out)

for _pg, c in enumerate(S['curse']['cities']):   # (each city's page torn its own way: page_0..9)
    t = c['town']
    recs.setdefault('BOOK', []).append(record('BOOK', fid('BOOK', 'page_' + t), [
        # (Noah: the game crashed opening a page) a two-page note crashes the note menu: the pages are small books now,
        # read like the guide (book type, its inventory art)
        sub('EDID', z('COA_EchoPage_' + t)), sub('OBND', bytes.fromhex('f5fff1fffdff0b000f000300')), sub('FULL', z('The Broken Words: ' + t)),
        sub('MODL', z('Clutter\\Books\\Book02LowPoly02.nif')), sub('DESC', z(page_text(t))),
        sub('KSIZ', struct.pack('<I', 1)), sub('KWDA', struct.pack('<I', 0x000937A2)),
        sub('DATA', struct.pack('<BBHIIf', 0, 0, 0, 0, 0, 0.5)), sub('INAM', struct.pack('<I', inv_model('inv_page_' + t, f'page_{_pg}'))), sub('CNAM', struct.pack('<I', 0))]))

RQ = 'CurseOfAlduin\\reliquary\\'
def rel_acti(key, name, verb, model, r):
    recs['ACTI'].append(record('ACTI', fid('ACTI', key), [sub('EDID', z('COA_' + key)), sub('OBND', struct.pack('<6h', -r, -r // 3, 0, r, r // 3, int(r * 1.4))),
        sub('FULL', z(name)), sub('MODL', z(RQ + model)), sub('RNAM', z(verb)), sub('FNAM', b'\0\0')]))
rel_acti('rel_door_in', 'Sealed Door of the Tongues', 'Enter', 'door.nif', 190)
rel_acti('rel_door_out', 'Sealed Door of the Tongues', 'Leave', 'door.nif', 190)
for w in E['wonders']:
    rel_acti('rel_ped_' + w['id'], w['label'], 'Take', 'pedestal.nif', 60)   # (Act II: each class's wonder waits here once its secret is won)
for key, model, r in [('rel_room', 'room.nif', 640), ('rel_relic', 'relic.nif', 80), ('rel_brazier', 'tonguefire.nif', 60), ('rel_banner', 'banner.nif', 120)] + [('rel_gem_' + w['id'], f"gem_{w['id']}.nif", 8) for w in E['wonders']]:
    recs['STAT'].append(record('STAT', fid('STAT', key), [sub('EDID', z('COA_' + key)), sub('OBND', struct.pack('<6h', -r, -r, 0, r, r, r)),
        sub('MODL', z(RQ + model)), sub('DNAM', struct.pack('<fI', 90.0, 0))]))
# (Noah: "I'm still not seeing the portal") the Reliquary's portal: an activator with no name (nothing to press - you walk in), so it
# draws the way the flask bursts do
recs['ACTI'].append(record('ACTI', fid('ACTI', 'rel_portal'), [sub('EDID', z('COA_rel_portal')), sub('OBND', struct.pack('<6h', -130, -20, 0, 130, 20, 360)),
    sub('MODL', z(RQ + 'portal.nif')), sub('FNAM', b'\0\0')]))
# (Noah: "just use High Hrothgar's building") the wonders and Alduin's Bane float in the great hall to be taken up, each in a soft
# glow, and a fiery pillar holds the Hall's rewards: nameless activators (no prompt of Skyrim's - src/Echo.cpp aims and takes them)
# (Dec 16: the hall's five the finalized models - Bonelord's Greatblade, Spectral Javelin, Catalyst Wand, Dragon Slayer, Alduin's Bane)
# (Noah, 2026-11-18: the old wonders' leftovers out) each class's wonder floats as itself: the Summoner's Soulcaller's Staff
# (Fulcimentum's Glass Staff), the Alchemist's Flask Lock Pistol; their greyed likenesses made by tools/modelconv/ghostnif.cpp
for key, model, r in (('hf_gravecaller', 'CurseOfAlduin\\classweap\\soulcaller.nif', 80), ('hf_frostbinder', 'CurseOfAlduin\\wyrmspine\\wyrmspine.nif', 80),
                      ('hf_wolfcrown', 'CurseOfAlduin\\alchemist\\catalystwand.nif', 60), ('hf_barrowhorn', 'CurseOfAlduin\\slayer\\dragonslayer.nif', 60),
                      ('hf_bane', BANE, 90), ('hf_glow', 'CurseOfAlduin\\fx\\hall_glow.nif', 60),
                      ('hf_glowtall', 'CurseOfAlduin\\fx\\hall_glow_tall.nif', 120), ('hf_pillar', 'CurseOfAlduin\\reliquary\\pillar_runes.nif', 170)):
    recs['ACTI'].append(record('ACTI', fid('ACTI', key), [sub('EDID', z('COA_' + key)), sub('OBND', struct.pack('<6h', -r, -r, -r, r, r, r * 2)),
        sub('MODL', z(model)), sub('FNAM', b'\0\0')]))
for k in ('gravecaller', 'frostbinder', 'wolfcrown', 'barrowhorn', 'bane'):  # (greyed out, until it's yours: tools/modelconv/ghostnif.cpp; the Staff of Magnus's made on the machine from the game's own)
    recs['ACTI'].append(record('ACTI', fid('ACTI', 'hg_' + k), [sub('EDID', z('COA_hg_' + k)), sub('OBND', struct.pack('<6h', -80, -80, -80, 80, 80, 160)),
        sub('MODL', z({'bane': BANE, 'frostbinder': 'CurseOfAlduin\\wyrmspine\\wyrmspine.nif', 'barrowhorn': 'CurseOfAlduin\\slayer\\dragonslayer.nif', 'gravecaller': 'CurseOfAlduin\\classweap\\soulcaller.nif', 'wolfcrown': 'CurseOfAlduin\\alchemist\\catalystwand.nif'}.get(k, 'CurseOfAlduin\\wonder\\ghost_' + k + '.nif'))), sub('FNAM', b'\0\0')]))   # (the Bane and the Slayer: Light Greatswords' models)
# Stage 5 (src/Echo.cpp Hall): the Hall of the Awakened's stations, and Alduin's Fang
for key, name, verb in (('hall_fang', "Alduin's Bane", 'Take'), ('hall_robes', "The First Dragonborn's Regalia", 'Take'),
                        ('hall_skull', "The Bone-Wyrm's Skull", 'Bind'), ('hall_endless', 'Brazier of the Endless Night', 'Kindle'),
                        ('hall_throne', 'Seat of the Awakened', 'Begin again')):
    rel_acti(key, name, verb, 'pedestal.nif', 60)
for key, model, r in (('hall_fang_show', BANE, 70), ('1st_fang', BANE, 70)):
    recs['STAT'].append(record('STAT', fid('STAT', key), [sub('EDID', z('COA_' + key)), sub('OBND', struct.pack('<6h', -r, -r, 0, r, r, r)),
        sub('MODL', z(model)), sub('DNAM', struct.pack('<fI', 90.0, 0))]))
for key, model in (('summon', 'emptysummonfx_instant.nif'), ('crystal', 'diamondwallspawnexp.nif'), ('orb', 'lightningrail_orb.nif'),
                   ('storm', 'elementalmasterystormhazard.nif'), ('tornado', 'unused\\tornado.nif')):
    recs['ACTI'].append(record('ACTI', fid('ACTI', 'emm_' + key), [sub('EDID', z('COA_emm_' + key)), sub('OBND', struct.pack('<6h', -120, -120, 0, 120, 120, 300)),
        sub('MODL', z('kittyspellpack02\\' + model)), sub('FNAM', b'\0\0')]))
for key in ('frost', 'shock', 'wind', 'sun', 'blood'):   # the bows' tornadoes: Elemental Mastery Magic's, recoloured (tools/modelconv/fxrepal)
    recs['ACTI'].append(record('ACTI', fid('ACTI', 'tornado_' + key), [sub('EDID', z('COA_tornado_' + key)), sub('OBND', struct.pack('<6h', -120, -120, 0, 120, 120, 300)),
        sub('MODL', z('CurseOfAlduin\\fx\\tornado_' + key + '.nif')), sub('FNAM', b'\0\0')]))
ws = []
for name, hx in T['weap_draugr_gs']['subs']:
    b = bytearray(bytes.fromhex(hx))
    if name == 'EDID': b = z('COA_AlduinsFang')
    elif name == 'FULL': b = z("Alduin's Bane")
    elif name == 'MODL': b = z(BANE)   # (Dec 14: his Picture 1, our own model - tools/outlineweapon.py gamebane)
    elif name == 'MODT': continue
    elif name == 'DESC': b = z("Light: a slash of embers 8 m ahead. Heavy: an 8 m cone of dragonfire. Every 20 kills, meteors for 8 s. Kills heal you a little; shouts return twice as fast.")
    elif name == 'DNAM': struct.pack_into('<f', b, 4, 0.75 * 1.5)   # (Noah: "make 2hand attacks faster by 50% only while holding those 2 weapons")
    elif name == 'WNAM': b = struct.pack('<I', fid('STAT', '1st_fang'))
    elif name == 'DATA': b = bytearray(struct.pack('<IfH', 5000, 16.0, 38))
    ws.append(sub(name, bytes(b)))
recs['WEAP'].append(record('WEAP', fid('WEAP', 'fang'), ws))
for key, col, radius in (('rel_blue', '5AA8FF', 620), ('rel_warm', 'FFD9A0', 1100), ('rel_relic', '6AB8FF', 700), ('lantern', 'FF9A4A', 700), ('tablet_lamp', 'FFEBD2', 240),
                         ('fx_arcane', '6E90FF', 520), ('fx_void', '9A4CFF', 680), ('fx_ghost', '7CD0F4', 720), ('fx_fire', 'FF8636', 720), ('fx_frost', '86C2FF', 620), ('fx_shock', '7CA4FF', 620), ('fx_sun', 'FFC46A', 620), ('fx_curse', '3CFF68', 520), ('fx_blood', 'FF3A1E', 760)):  # (Noah: the Tablet "needs more lighting so you can see what you roll")  # (Noah, 2026-11-11: the Light Orb "radius to 10 meters around the player and make it slightly dimmer")  # (Noah: "a soft, warm light that makes everywhere around me visible, but not blindingly bright, within 15 meters")
    data = bytearray(tsub('ligh', 'DATA')); c = int(col, 16)
    struct.pack_into('<I', data, 4, radius); struct.pack_into('<BBBB', data, 8, c >> 16, (c >> 8) & 255, c & 255, 0)
    # (the Light Orb: a steady light, no flicker. Its omnidirectional shadows (0x1000, added with the orb) went with the crash
    # that came after a while in a lamp-heavy interior (Dragonsreach, three times): a plain dynamic light, as the belt lantern's was)
    if key in ('lantern', 'tablet_lamp', 'fx_arcane', 'fx_void', 'fx_ghost', 'fx_fire', 'fx_frost', 'fx_shock', 'fx_sun', 'fx_curse', 'fx_blood'): struct.pack_into('<I', data, 12, 0x1)
    recs['LIGH'].append(record('LIGH', fid('LIGH', key), [sub('EDID', z('COA_' + key)), sub('OBND', tsub('ligh', 'OBND')), sub('DATA', bytes(data)), sub('FNAM', struct.pack('<f', 1.2 if key == 'lantern' else 0.65 if key == 'tablet_lamp' else 1.0))]))  # (soft: a warm fill, not a glare)

# (Noah: "the belt lantern should be an equipable item like the book for battle mage classes - when unequipped it shouldn't
# give illumination, when equipped it should"; "a Skyrim-looking smaller lantern attached by a chain from your body at your
# hip") the Belt Lantern: a small iron candle lantern hung on a chain at the left hip (tools/lantern.py builds its model),
# worn in slot 60. While it is worn src/Director.cpp keeps its light on you: Candlelight's own kind of light effect (the
# game carries it with you, so it never lags behind), hidden, an hour at a time
md = bytearray(bytes.fromhex('001040000000003f58fa030012000000ffffffff00000000091f040000000000000000000000000000000000000000000000003f0000000000000000000000000c000000ffffffff00000000000000000100000000000000ffffffff081f0400061f0400000000008fc2f53d000000000000803f000000000000000000000000000000000000000000000000000000000000000000000000'))  # (Skyrim's LightFFSelf, Candlelight's effect)
struct.pack_into('<I', md, 0, struct.unpack_from('<I', md, 0)[0] | 0x8000)   # hidden in the effects list
struct.pack_into('<I', md, 8, fid('LIGH', 'lantern'))                         # its light: the lantern's
struct.pack_into('<I', md, 24, 0)                                              # no casting light
for off in (92, 96): struct.pack_into('<I', md, off, 0)                        # no orb, no hand art
recs['MGEF'].append(record('MGEF', fid('MGEF', 'lanternlight'), [sub('EDID', z('COA_LanternLightFX')), sub('FULL', z('Belt Lantern')), sub('MDOB', struct.pack('<I', 0)),
    sub('KSIZ', struct.pack('<I', 1)), sub('KWDA', struct.pack('<I', 0x0A9B1E)), sub('DATA', bytes(md)), sub('DNAM', z(''))]))
recs['SPEL'].append(record('SPEL', fid('SPEL', 'lanternlight'), [sub('EDID', z('COA_LanternLight')), sub('OBND', bytes(12)), sub('FULL', z('Belt Lantern')),
    sub('ETYP', struct.pack('<I', 0x013F44)), sub('DESC', z('')),
    sub('SPIT', struct.pack('<IIIfIIffI', 0, 0x1 | 0x200000, 0, 0.0, 1, 0, 0.0, 0.0, 0)),   # (no cost, no charge time: fire and forget, on yourself)
    sub('EFID', struct.pack('<I', fid('MGEF', 'lanternlight'))), sub('EFIT', struct.pack('<fII', 5.0, 0, 3600))]))
LANTERN_NIF = 'CurseOfAlduin\\lantern\\beltlantern.nif'
recs['ARMA'].append(record('ARMA', fid('ARMA', 'lantern'), [sub('EDID', z('COA_BeltLanternAA')), sub('BOD2', struct.pack('<II', 1 << 30, 2)), sub('RNAM', struct.pack('<I', 0x19)),
    sub('DNAM', bytes.fromhex('0a0a00000000000000000000'))] +   # (Noah: the Light Orb - nothing worn on the body: the orb floats over your head, src/Gun.cpp)
    [sub('MODL', bytes.fromhex(h)) for h in '40370100 3a880800 41370100 3c880800 3d7a0900 42370100 3d880800 d87c0600 ba820a00 43370100 40880800 44370100 44880800 45370100 45880800 0a761000 46370100 94870800 47370100 b9820a00 48370100 46880800 49370100 84880800'.split()]))
recs['ARMO'].append(record('ARMO', fid('ARMO', 'lantern'), [sub('EDID', z('COA_BeltLantern')), sub('OBND', struct.pack('<6h', -6, -6, 0, 6, 6, 18)), sub('FULL', z('Dragonborn Cloak')),
    sub('MOD2', z('CurseOfAlduin\\items\\cloak.nif')), sub('BOD2', struct.pack('<II', 1 << 30, 2)), sub('RNAM', struct.pack('<I', 0x19)),
    sub('KSIZ', struct.pack('<I', 1)), sub('KWDA', struct.pack('<I', 0x08F95B)),   # (ArmorClothing)
    sub('DESC', z('Charred wool clasped with a bronze dragon, its torn hem still burning. Worn over anything, it lights everything within 15 m; taken off, it goes dark.')),
    sub('MODL', struct.pack('<I', fid('ARMA', 'lantern'))), sub('DATA', struct.pack('<If', 25, 1.0)), sub('DNAM', struct.pack('<I', 0))]))

# (Noah: the creature overhaul - "combine both zombie mods") the Thriceborn: Mihail's CC Zombies' bodies (its plugin needs
# the Creation Club's Zombies, so its records are ours) on Mihail's own zombie race (mihailzombies.esp), its claws, its AI.
# No script: they do not rise again (Noah: "the coming back to life up to 3 times should be turned off")
MZ = 4 << 24   # (mihailzombies.esp's place among our masters; Dragonborn.esm is 3)
def mz_fid(v):  # one of mihailzombies.esp's form ids, as our plugin sees it
    hi = v >> 24
    return v if hi <= 2 else ((3 << 24) | (v & 0xFFFFFF)) if hi == 4 else (MZ | (v & 0xFFFFFF)) if hi == 5 else v
CCZ = 'Mihail Monsters and Animals\\CC stuff\\Zombies\\actors\\zombies\\'
THRICEBORN = [('mangled', 'Thriceborn Mangled Zombie', 'zombie01.nif'), ('foul', 'Thriceborn Foul Zombie', 'zombie02.nif'),
              ('putrid', 'Thriceborn Putrid Zombie', 'zombie03putrid.nif'), ('malignant', 'Thriceborn Malignant Zombie', 'zombie02dread.nif'),
              ('relentless', 'Thriceborn Relentless Zombie', 'zombie03.nif'), ('dread_putrid', 'Thriceborn Dread Putrid Zombie', 'zombie01putrid.nif')]
for key, label, nif in THRICEBORN:
    recs['ARMA'].append(record('ARMA', fid('ARMA', 'tb_' + key), [sub('EDID', z('COA_tb_' + key + 'AA')), sub('BOD2', struct.pack('<II', 4, 2)), sub('RNAM', struct.pack('<I', MZ | 0x800)),
        sub('DNAM', bytes.fromhex('000000000000001100000000')), sub('MOD2', z(CCZ + nif)), sub('MOD3', z(CCZ + nif)), sub('SNDD', struct.pack('<I', 0x0C0D36))]))
    recs['ARMO'].append(record('ARMO', fid('ARMO', 'tb_' + key), [sub('EDID', z('COA_tb_' + key + 'Skin')), sub('OBND', bytes(12)), sub('BOD2', struct.pack('<II', 4, 2)),
        sub('RNAM', struct.pack('<I', MZ | 0x800)), sub('MODL', struct.pack('<I', fid('ARMA', 'tb_' + key))), sub('DATA', bytes(8)), sub('DNAM', bytes(4))]))
    subs = []
    for name, hx in T['npc_mihailzombie']['subs']:
        b = bytearray(bytes.fromhex(hx))
        if name == 'EDID': b = z('COA_tb_' + key)
        elif name == 'FULL': b = z(label)
        elif name == 'WNAM': b = struct.pack('<I', fid('ARMO', 'tb_' + key))
        elif name in ('SNAM', 'CNTO') or (name in ('VTCK', 'RNAM', 'ATKR', 'CNAM', 'ZNAM', 'CSCR', 'DPLT') and len(b) == 4):
            struct.pack_into('<I', b, 0, mz_fid(struct.unpack_from('<I', b, 0)[0]))
        subs.append(sub(name, bytes(b)))
    recs['NPC_'].append(record('NPC_', fid('NPC_', 'tb_' + key), subs))

# (Noah, 2026-11-21: Phase 2 - "start phase 2 for prepping our mod for nexus by making our own stuff") the Summoner's conjurations, our
# own (tools/esp_ids.py CONJURE): Calling of the Conjurer's and Summonable Spriggans' left behind. Each creature is our own record on
# one of Skyrim's own - its template gives it everything (body, stats, gear, spells, factions, ways) but its name and its being
# summonable; its effect is Skyrim's Summon Familiar's (the portal, the sounds), calling ours; its spell Skyrim's Conjure
# Familiar's (fire and forget, aimed where you look) - an hour long, as Calling of the Conjurer's were (the Summoner's own cap
# and swaps, src/Classes.cpp NoteCast, end them sooner)
for key, spell, label, tmpl, cost in CONJURE:
    acbs = bytearray(tsub('npc_draugr', 'ACBS'))
    struct.pack_into('<I', acbs, 0, 0x4010)    # summonable, its stats worked out by level
    struct.pack_into('<H', acbs, 18, 0x1F3F)   # its template's everything but its name (base data) and the unused model flag
    nsubs = [sub('EDID', z('COA_Conj_' + key)), sub('OBND', tsub('npc_draugr', 'OBND')), sub('ACBS', bytes(acbs)),
             sub('TPLT', struct.pack('<I', tmpl)), sub('RNAM', tsub('npc_draugr', 'RNAM')), sub('AIDT', struct.pack('<8BIII', 1, 4, 50, 0, 0, 2, 0, 0, 0, 0, 0)),
             sub('PKID', struct.pack('<I', 0x0010ACD1)), sub('CNAM', tsub('npc_draugr', 'CNAM')), sub('FULL', z(label)), sub('DATA', b''), sub('DNAM', tsub('npc_draugr', 'DNAM')),
             sub('NAM5', tsub('npc_draugr', 'NAM5')), sub('NAM6', struct.pack('<f', 1.0)), sub('NAM7', tsub('npc_draugr', 'NAM7')),
             sub('NAM8', tsub('npc_draugr', 'NAM8')), sub('QNAM', tsub('npc_draugr', 'QNAM'))]
    recs['NPC_'].append(record('NPC_', fid('NPC_', 'conj_' + key), nsubs))
    md = bytearray(tsub('mgef_summon', 'DATA'))
    struct.pack_into('<I', md, 8, fid('NPC_', 'conj_' + key))   # what it calls
    recs['MGEF'].append(record('MGEF', fid('MGEF', 'conj_' + key), [
        sub('EDID', z('COA_ConjEffect_' + key)), sub('FULL', z(spell)), sub('KSIZ', tsub('mgef_summon', 'KSIZ')), sub('KWDA', tsub('mgef_summon', 'KWDA')),
        sub('DATA', bytes(md)), sub('SNDD', tsub('mgef_summon', 'SNDD')),
        sub('DNAM', z(f"Summons a {label} for <dur> seconds wherever the caster is pointing."))]))
    spit = bytearray(tsub('spel_conjure', 'SPIT'))
    struct.pack_into('<I', spit, 0, cost)
    recs['SPEL'].append(record('SPEL', fid('SPEL', 'conj_' + key), [
        sub('EDID', z('COA_Conj_' + key + 'Spell')), sub('OBND', tsub('spel_conjure', 'OBND')), sub('FULL', z(spell)),
        sub('MDOB', tsub('spel_conjure', 'MDOB')), sub('ETYP', tsub('spel_conjure', 'ETYP')), sub('DESC', z('')), sub('SPIT', bytes(spit)),
        sub('EFID', struct.pack('<I', fid('MGEF', 'conj_' + key))), sub('EFIT', struct.pack('<fII', 0.0, 0, 3600))]))

# (Noah, 2026-11-21: Phase 2 - our own underwear, "permanently attached ... under clothing and armor", never taken off) her
# briefs and bandeau (tools/underwear.py), in slot 52 - worn whenever nothing covers the body (src/Classes.cpp DressUnder);
# non-playable, so never in the inventory. (Him: the male bodies wear their own - HIMBO's boxers, Skyrim's loincloth.) Every
# playable race and the vampires', as Skyrim lists them
UW_SLOT = 1 << (52 - 30)
UW_RACES = [0x013740, 0x013741, 0x013742, 0x013743, 0x013744, 0x013745, 0x013746, 0x013747, 0x013748, 0x013749,
            0x067CD8, 0x088794, 0x08883A, 0x08883C, 0x08883D, 0x088840, 0x088844, 0x088845, 0x088846, 0x088884, 0x0A82B9, 0x0A82BA, 0x10760A]
uw = z('CurseOfAlduin\\underwear\\female_underwear_1.nif')
uwm = z('CurseOfAlduin\\underwear\\male_underwear_1.nif')   # (Noah, Dec 5: his shorts, matching hers)
recs['ARMA'].append(record('ARMA', fid('ARMA', 'underwear'), [
    sub('EDID', z('COA_UnderwearAA')), sub('BOD2', struct.pack('<II', UW_SLOT, 2)), sub('RNAM', struct.pack('<I', 0x19)),
    sub('DNAM', bytes.fromhex('050502020000001700000000')), sub('MOD2', uwm), sub('MOD3', uw)] + [sub('MODL', struct.pack('<I', r)) for r in UW_RACES]))
recs['ARMO'].append(record('ARMO', fid('ARMO', 'underwear'), [
    sub('EDID', z('COA_Underwear')), sub('OBND', bytes(12)), sub('FULL', z('Underwear')), sub('BOD2', struct.pack('<II', UW_SLOT, 2)),
    sub('RNAM', struct.pack('<I', 0x19)), sub('MODL', struct.pack('<I', fid('ARMA', 'underwear'))),
    sub('DATA', struct.pack('<If', 0, 0.1)), sub('DNAM', struct.pack('<I', 0))], flags=0x4))

# (Noah, 2026-11-21: the class sets "hyper realistic" on Skyrim's own armour, refitted to 3BA and HIMBO - tools/armoursets.py;
# "the appearance of the armor sets needs to change each upgraded tier") each piece an armour of ours wearing its Base look;
# an addon per tier (Base, I, II, III) that src/Classes.cpp swaps in as the set is upgraded. A robe or cuirass also wears
# Skyrim's own NakedTorso addon: the player's installed body (whatever it is) shows under it - none of it is in our meshes
from esp_ids import CLASS_SET
CS_SLOT = {'robes': 1 << 2, 'cuirass': 1 << 2, 'hood': 1 << 1, 'gauntlets': 1 << 3, 'boots': 1 << 7}
CS_KW = {'robes': 0x06C0EC, 'cuirass': 0x06C0EC, 'hood': 0x06C0EE, 'gauntlets': 0x06C0EF, 'boots': 0x06C0ED}   # ArmorCuirass, Helmet, Gauntlets, Boots
CS_NAME = {'summoner': 'Necromancer', 'destruction': 'Battle-mage', 'alchemist': 'Alchemist', 'spellsword': 'Doomcaller'}
NAKED_TORSO = 0x000D67
# (2026-11-24, Noah's first-person shot: the hands floating, the sleeves stopping short) a robe's or cuirass's sleeve below the
# elbow is its mesh's forearm partition (34), its legs below the knee the calves (38): Skyrim draws a partition only where the
# addon claims that slot, as its own robes' addons do (body, forearms, calves - 0x114); the armour itself still takes the body slot
# (Noah: "my legs are invisible too" - the robe's calves and the boots' own calf wraps) every piece's addon claims what
# Skyrim's own addon for that mesh does: body+forearms+calves, the hood's hair, long hair and ears, the gauntlets' hands and
# forearms, the boots' feet and calves
# (Noah, Dec 5: "my characters wrists are invisible when using the alchemist class") a cuirass worn with gauntlets left the forearms to
# the cuirass too - both claimed slot 34, and the gauntlets' bracers (the wrists) went undrawn: a cuirass claims body and calves only
CS_AA_SLOT = {'robes': 0x114, 'cuirass': 0x104, 'hood': 0x2802, 'gauntlets': 0x18, 'boots': 0x180}
# (Noah, 2026-11-26: the Spellsword's set made the body under it vanish - its addon and NakedTorso both on the body slot, and
# Skyrim draws one) the Spellsword's cuirass is worn on slot 58 (tools/armoursets.py OWN_SLOT), the body left to NakedTorso
CS_OWN_SLOT = {}   # (Dec 3: the Elven set is worn on the body slot)
# (Noah, Nov 27 decision: the Spellsword's legs - the Black Mage trousers and greaves, tools/sslegs.py) its 'boots' are worn on the
# leg's slot (53) as well as the feet: the mesh is all slot 53 (tools/armoursets.py OWN_SLOT), its addon claims 53 with the feet
# and calves, so the body's own feet aren't drawn through the greaves
CS_EXTRA_SLOT = {('spellsword', 'cuirass'): 0x2802, ('summoner', 'cuirass'): 0x2802, ('alchemist', 'cuirass'): 0x2802}   # (Dec 22: the Doomcaller's hood is one with its cuirass: hair, long hair, ears)
# (Noah, 2026-11-26: "the class sets when viewing them in the inventory, they don't have a model") each piece's look on the
# ground and in the inventory: Skyrim's own for the armour it was made from (the Necromancer's and Arch-Mage's robes and boots,
# a mage's hood for the hoods, which Skyrim only has on its hooded robes; the Morag Tong's chitin; the Draugr's)
CS_GND = {
    ('summoner', 'cuirass'): ('CurseOfAlduin\\armour\\necromancer\\cuirass_gnd.nif',) * 2,
    ('summoner', 'gauntlets'): ('CurseOfAlduin\\armour\\necromancer\\gauntlets_gnd.nif',) * 2,
    ('summoner', 'boots'): ('CurseOfAlduin\\armour\\necromancer\\boots_gnd.nif',) * 2,
    ('destruction', 'cuirass'): ('CurseOfAlduin\\armour\\battlemage\\cuirass_gnd.nif',) * 2,
    ('destruction', 'gauntlets'): ('CurseOfAlduin\\armour\\battlemage\\gauntlets_gnd.nif',) * 2,
    ('destruction', 'boots'): ('CurseOfAlduin\\armour\\battlemage\\boots_gnd.nif',) * 2,
    ('alchemist', 'cuirass'): ('CurseOfAlduin\\armour\\alchemist\\cuirass_gnd.nif',) * 2,
    ('alchemist', 'gauntlets'): ('CurseOfAlduin\\armour\\alchemist\\gauntlets_gnd.nif',) * 2,
    ('alchemist', 'boots'): ('CurseOfAlduin\\armour\\alchemist\\boots_gnd.nif',) * 2,
    ('spellsword', 'cuirass'): ('CurseOfAlduin\\armour\\doomcaller\\cuirass_gnd.nif',) * 2,
    ('spellsword', 'gauntlets'): ('CurseOfAlduin\\armour\\doomcaller\\gauntlets_gnd.nif',) * 2,
    ('spellsword', 'boots'): ('CurseOfAlduin\\armour\\doomcaller\\boots_gnd.nif',) * 2,
}
# (Dec 22, evening: the Battle-mage Set from his picture B, tools/magearmour.py - a robe with its plates, bracers with gloves, greaved boots) its records keep
# their ids (a save's own pieces stay): 'robes' wears the new cuirass meshes, 'hood' is the gauntlets now
CS_AS = {(c, a): b for c in ('destruction', 'summoner') for a, b in (('robes', 'cuirass'), ('hood', 'gauntlets'))}   # (and, 22:28, the Necromancer Set, tools/necroarmour.py)
CS_FULL = ('spellsword', 'destruction', 'summoner', 'alchemist')                                       # (sets that cover the whole body and bring their own first-person gloves)
for _c, _ps in CLASS_SET.items():
    for _p0 in _ps:
        _p = CS_AS.get((_c, _p0), _p0)
        for _t in range(4):
            _d = {'spellsword': 'doomcaller', 'destruction': 'battlemage', 'summoner': 'necromancer'}.get(_c, _c)   # (Dec 22: the Doomcaller Set, tools/doomarmour.py)
            m = lambda sx: z(f'CurseOfAlduin\\armour\\{_d}\\{_p}_{sx}_t{_t}_1.nif')
            # (2026-11-23: the forearm unseen in first person) a robe or cuirass is seen in first person through Skyrim's own
            # first-person piece in the tier's look (tools/armoursets.py first_person); the rest keep their own model
            fp = (lambda sx: z(f'CurseOfAlduin\\armour\\{_d}\\{_p}_{sx}_1p_t{_t}_1.nif')) if CS_SLOT[_p] == 1 << 2 or (_c in CS_FULL and _p == 'gauntlets') else m
            recs['ARMA'].append(record('ARMA', fid('ARMA', f'ca_{_c}_{_p0}_t{_t}'), [
                sub('EDID', z(f'COA_CS_{_c}_{_p}_T{_t}AA')), sub('BOD2', struct.pack('<II', ((1 << (CS_OWN_SLOT[(_c, _p)] - 30)) if (_c, _p) in CS_OWN_SLOT else CS_AA_SLOT.get(_p, CS_SLOT[_p])) | CS_EXTRA_SLOT.get((_c, _p), 0), 0)), sub('RNAM', struct.pack('<I', 0x19)),
                sub('DNAM', bytes.fromhex('000002020000001700000000')),
                sub('MOD2', m('m')), sub('MOD3', m('f')), sub('MOD4', fp('m')), sub('MOD5', fp('f'))] + [sub('MODL', struct.pack('<I', r)) for r in UW_RACES]))
        # (Noah, Nov 26 night: "Still makes my body invisible" - NakedTorso carried in the cuirass did not bring the body back) a
        # piece on its own slot claims only that slot, never the body's: the body stays the skin's, as if nothing were worn there
        addons = [fid('ARMA', f'ca_{_c}_{_p0}_t0')] + ([NAKED_TORSO] if CS_SLOT[_p] == 1 << 2 and (_c, _p) not in CS_OWN_SLOT and _c not in CS_FULL else [])   # (the Doomcaller's cuirass covers the whole body)
        recs['ARMO'].append(record('ARMO', fid('ARMO', f'ca_{_c}_{_p0}'), [
            sub('EDID', z(f'COA_CS_{_c}_{_p}')), sub('OBND', bytes(12)), sub('FULL', z(f'{CS_NAME[_c]} Set {_p.title()}')),
            sub('MOD2', z(CS_GND[(_c, _p)][0])), sub('MOD4', z(CS_GND[(_c, _p)][1])),
            sub('BOD2', struct.pack('<II', ((1 << (CS_OWN_SLOT[(_c, _p)] - 30)) if (_c, _p) in CS_OWN_SLOT else CS_SLOT[_p]) | CS_EXTRA_SLOT.get((_c, _p), 0), 0)), sub('RNAM', struct.pack('<I', 0x19)),
            sub('KSIZ', struct.pack('<I', 2)), sub('KWDA', struct.pack('<II', CS_KW[_p], 0x06BBD3))] +
            [sub('MODL', struct.pack('<I', a)) for a in addons] +
            [sub('DATA', struct.pack('<If', 0, 1.0)), sub('DNAM', struct.pack('<I', 0))]))

# (Noah: the class sets' powers) the Gondorian Ranger's set, Tier I: 10% faster on your feet (an ability while the
# Ranger's set has its first tier: src/Classes.cpp)
md = bytearray(tsub('mgef', 'DATA'))
struct.pack_into('<I', md, 0, 0x2)       # recover: off again when taken away
struct.pack_into('<I', md, 32, 0)        # no shader
struct.pack_into('<I', md, 64, 0)        # value modifier
struct.pack_into('<i', md, 68, 30)       # SpeedMult
struct.pack_into('<I', md, 80, 0)        # constant
struct.pack_into('<I', md, 84, 0)        # self
recs['MGEF'].append(record('MGEF', fid('MGEF', 'set_swift'), [sub('EDID', z('COA_SetSwiftFX')), sub('FULL', z('Ranger\'s Stride')), sub('MDOB', tsub('mgef', 'MDOB')),
    sub('DATA', bytes(md)), sub('DNAM', z('You move 10% faster.'))]))
recs['SPEL'].append(record('SPEL', fid('SPEL', 'set_swift'), [sub('EDID', z('COA_SetSwift')), sub('OBND', bytes(12)), sub('FULL', z('Ranger\'s Stride')),
    sub('ETYP', struct.pack('<I', 0x013F44)), sub('DESC', z('')), sub('SPIT', struct.pack('<IIIfIIffI', 0, 0x1, 4, 0.0, 0, 0, 0.0, 0.0, 0)),
    sub('EFID', struct.pack('<I', fid('MGEF', 'set_swift'))), sub('EFIT', struct.pack('<fII', 10.0, 0, 0))]))

# (spell blasts are cloned from Skyrim's explosions at runtime: EXPL records in an ESL crashed the game at load)
# (the Codex's chapter parser, shared by the class guides' book text and src/Codex.h below)
import re as _re
def codex_chapters(html, first, last):
    pages = html.replace('</font>', '').split('[pagebreak]')
    out = []
    for n, pg in enumerate(pages):
        title, image, paras = None, '', []
        for m in _re.finditer(r"<p[^>]*>(.*?)</p>", pg, _re.S):
            body = m.group(1)
            im = _re.search(r"img://Textures/CurseOfAlduin/Book/(\w+)\.png", body)
            if im:
                image = image or im.group(1)
                continue
            ft = _re.match(r"\s*<font size='(\d+)'>(.*)$", body, _re.S)
            if ft and title is None and 'align=' in m.group(0):
                title = _re.sub(r'<[^>]+>', '', ft.group(2)).strip()
                continue
            body = _re.sub(r"<font[^>]*>", '', body).strip()
            if body:
                paras.append(body)
        if not paras and not image:
            continue
        if title is None or title.isupper():  # (the title page: the book's own name is the window's tab)
            title = first if n == 0 else last
        out.append((title, image, paras))
    return out
_GUIDE_OLD = {t: (t, im, ps) for t, im, ps in codex_chapters(guide_text(), 'Before Dusk', 'Good Luck')}
GUIDE_EXTRA = []  # (Noah: "make the guide book simpler - way too much information spread out") the old guide's chapters left out
_unused_extra = [_GUIDE_OLD[t] for t in GUIDE_KEEP if t in _GUIDE_OLD]
for cls in G['rows']:
    recs['BOOK'].append(record('BOOK', fid('BOOK', 'guide_' + cls['id']), [
        sub('EDID', z('COA_ClassGuide_' + cls['id'])), sub('OBND', bytes.fromhex('f5fff1fffdff0b000f000300')), sub('FULL', z(cls['book'])),
        sub('MODL', z('Clutter\\Books\\Book02LowPoly02.nif')), sub('DESC', z(class_book_text(cls, GUIDE_EXTRA))),
        sub('KSIZ', struct.pack('<I', 1)), sub('KWDA', struct.pack('<I', 0x000937A2)),
        sub('DATA', struct.pack('<BBHIIf', 0, 0, 0, 0, 25, 1.0)), sub('INAM', struct.pack('<I', inv_model('inv_guide_' + cls['id'], 'book_' + {'summoner': 'necromancer', 'destruction': 'battlemage', 'ranger': 'alchemist', 'spellsword': 'doomcaller'}[cls['id']]))), sub('CNAM', struct.pack('<I', 0))]))

count = sum(len(v) for v in recs.values())
hdr = [sub('HEDR', struct.pack('<fiI', 1.71, count, NEXT)), sub('CNAM', z('Noah Grove')), sub('SNAM', z('The Curse of Alduin: round-based undead survival for Skyrim'))]

# (Noah: "have all the classes have the same armor (dark mage set the one given in the destruction and alchemist class) set
# with different accent colors matching their color class") the Black Mage robes copied for each class (no master of theirs:
# their records' own data, tools/templates/blackmage_set.json), worn with our copies of its models whose colour maps have
# the class's accents (built on the player's PC, src/ArmorForge.cpp); the ground models stay theirs
from esp_ids import CLASS_ARMOUR, CLASS_PIECES
_BM = json.load(open(ROOT / 'tools' / 'templates' / 'blackmage_set.json'))['pieces']
# (Noah: "the names for the armor sets should be different to match the class")
CLASS_ARMOUR_NAMES = {'summoner': "Conjurer's Violet", 'destruction': "Battlemage's Ember", 'alchemist': "Alchemist's Verdant", 'spellsword': "Doomcaller's Black"}
for _c in CLASS_ARMOUR:
    for _pc in CLASS_PIECES:
        _p = _BM[_pc]
        for _a in _p['armas']:
            subs = []
            for name, hx in _a['subs']:
                b = bytes.fromhex(hx)
                if name == 'EDID': b = z(f'COA_CA_{_c}_{_a["id"]}')
                elif name in ('MOD2', 'MOD3', 'MOD4', 'MOD5'):
                    base = b.rstrip(b'\0').decode('latin1').split('\\')[-1]
                    b = z('CurseOfAlduin\\classarmor\\' + _c + '\\' + base)
                elif name[:2] == 'MO' and name[3] in 'TS': continue   # (their texture hashes and texture swaps: not ours)
                subs.append(sub(name, b))
            recs['ARMA'].append(record('ARMA', fid('ARMA', f'cm_{_c}_{_a["id"]}'), subs))
        subs = []
        for name, hx in _p['subs']:
            b = bytes.fromhex(hx)
            if name == 'EDID': b = z(f'COA_CA_{_c}_{_pc}')
            elif name == 'FULL': b = z(CLASS_ARMOUR_NAMES[_c] + ' ' + {'robes': 'Robes', 'hood': 'Hood', 'wraps': 'Handwraps', 'boots': 'Boots'}[_pc])
            elif name == 'MODL' and len(b) == 4:
                aid = '%06X' % (struct.unpack('<I', b)[0] & 0xFFFFFF)
                b = struct.pack('<I', fid('ARMA', f'cm_{_c}_{aid}'))
            elif name[:2] == 'MO' and name[3] in 'TS': continue
            subs.append(sub(name, b))
        recs['ARMO'].append(record('ARMO', fid('ARMO', f'cm_{_c}_{_pc}'), subs))

for m in MASTERS: hdr += [sub('MAST', z(m)), sub('DATA', struct.pack('<Q', 0))]
out = record('TES4', 0, hdr, flags=0x200)  # ESL flag
# (Noah: "switching classes - an inventory swap, saveable") the hidden chest each class's gear waits in while another
# class is played (src/Classes.cpp places one per class, persistent and disabled, and keeps its id in the co-save)
recs['CONT'] = [record('CONT', fid('CONT', 'classchest'), [
    sub('EDID', z('COA_ClassChest')), sub('OBND', bytes(12)), sub('FULL', z('Class Chest')), sub('MODL', z('Clutter\\Containers\\Chest01.nif')),
    sub('DATA', struct.pack('<Bf', 0, 0.0))])]
# (the effect shaders were made but never written into the plugin - every one of them looked up as nothing in game) those
# Noah has asked to see are written now: the Soulcaller's violet glow and the Tablet reel's green and gold. The rest (the
# blade, bow and armour glows, Shadowflame's burn, the rift and madness shaders, the hall ghost) wait for his word, since
# turning them on changes how those things look today
# (the armour sets' glows were written for a night - Noah: "the marks on the armor are actually on my players skin" - "Remove it,
# aura only": the aura is the Flame Cloak's art now)
_efsh_on = {fid('EFSH', k) for k in ('soulpurple', 'tabletgreen', 'tabletgold', 'noglow', 'acidburn', 'deathmark')} | {fid('EFSH', f'bv_{b}_{n}') for b in BV_COL for n in (1, 2, 3)} | {fid('EFSH', 'atrail_' + k) for k in ('sun', 'violet', 'purple', 'fire', 'frost', 'shock', 'iceblue', 'navy')}   # (Dec 3: the looks' trails - particles only, no membrane)
_efsh_on = _efsh_on | {fid('EFSH', 'sheen_' + k) for k in ('sun', 'violet', 'purple', 'fire', 'frost', 'shock', 'iceblue', 'navy')}
_efsh_on = _efsh_on | {fid('EFSH', f'sheen_{k}_t{t}') for t in (1, 2) for k in ('sun', 'violet', 'purple', 'fire', 'frost', 'shock', 'iceblue', 'navy')}   # (Dec 4 night: Tier I and II fainter)
_efsh_on = _efsh_on | {fid('EFSH', f'shim_{k}_t{t}') for t in (1, 2, 3) for k, _, _ in SHIM}   # (Dec 5: the armour's enchant shimmer)
out += group('EFSH', [r for r in recs['EFSH'] if struct.unpack_from('<I', r, 12)[0] in _efsh_on])
for k in ['KYWD', 'GLOB', 'FACT', 'VTYP', 'FSTS', 'LSCR', 'MUSC', 'MUST', 'ARTO', 'MGEF', 'BOOK', 'ENCH', 'SPEL', 'WOOP', 'SHOU', 'ACTI', 'ARMO', 'LIGH', 'STAT', 'WEAP', 'AMMO', 'NPC_', 'ALCH', 'PROJ', 'PERK', 'ARMA', 'SNDR', 'QUST', 'CONT']: out += group(k, recs[k])  # (PERK: the Summoner's command - it was never written before)  # Bethesda's group order: effects load before the spells that use them
(ROOT / 'data').mkdir(exist_ok=True)
def _written_ids(d):
    got = []
    def walk(o, end):
        while o + 24 <= end:
            size, = struct.unpack_from('<I', d, o + 4)
            if d[o:o + 4] == b'GRUP': walk(o + 24, o + size); o += size
            else: got.append((d[o:o + 4].decode('latin1'), struct.unpack_from('<I', d, o + 12)[0])); o += 24 + size
    hs, = struct.unpack_from('<I', d, 4); walk(24 + hs, len(d)); return got
# (a light plugin's records must be 0x000-0xFFF (header 1.71; 0x800 up before it): past it they wrap onto other ids in game - tools/esp_ids.py fills the gaps first)
_bad = [(t, hex(f)) for t, f in _written_ids(out) if (f >> 24) == len(MASTERS) and (f & 0xFFFFFF) > 0xFFF]
if _bad: raise SystemExit(f'{len(_bad)} records past the light plugin\'s 0xFFF: {_bad[:8]}')
(ROOT / 'data' / PLUGIN).write_bytes(out)
print('wrote', PLUGIN, len(out), 'bytes,', count, 'records')

# ---- (Noah: the lore and the guide read in a window of their own, not a book) src/Codex.h: both books as chapters
# (title, picture, paragraphs with <b>/<i> kept) for the Codex (src/Hud.cpp DrawCodex), shown when either book is read
import re as _re
_page_towns = []
for _l in S['locations']['rows']:   # (src/Generated.h kTowns' order)
    if _l['town'] not in _page_towns: _page_towns.append(_l['town'])
def _page_paras(town):
    html = page_text(town)
    out = []
    for m in _re.finditer(r'<p[^>]*>(.*?)</p>', html, _re.S):
        t = _re.sub(r'</?font[^>]*>', '', m.group(1)).strip()
        if not t or t == '~' or 'THE BROKEN WORDS' in t: continue
        if t == town: continue
        out.append(t)
    return out
def _cs(s):
    return '"' + s.replace('\\', '\\\\').replace('"', '\\"').replace('\n', ' ') + '"'
_cx = ['// generated by tools/gen_esp.py from the lore book and the guide - do not edit', '#pragma once', '#include <array>', '#include <string_view>', '#include <vector>',
       'namespace coa::codex', '{', '\tstruct Chapter { int book; std::string_view title, image; std::vector<std::string_view> paras; };',
       '\tinline constexpr std::array<std::string_view, %d> kBooks{ "The Curse of Alduin", ' % (5 + len(_page_towns)) + ', '.join(_cs(c['book']) for c in G['rows']) + ''.join(', ' + _cs('The Broken Words: ' + t) for t in _page_towns) + ' };  // 0 the lore, 1-4 the class guides (Summoner, Destruction, Ranger, Spellsword), 5+ a freed city\'s page (kTowns order)',
       '\tinline const std::vector<Chapter> kChapters{']
for title, image, paras in codex_chapters(lore_text(), 'The Greybeard\'s Account', 'Epilogue'):
    _cx.append('\t\t{ %d, %s, %s, { %s } },' % (0, _cs(title), _cs(image), ', '.join(_cs(p) for p in paras)))
for b, cls in enumerate(G['rows'], 1):   # (each class guide: its chapters, the live page (image '@progress'), the shared ones, the old guide's still-true ones, Settings)
    for title, image, paras in guide_chapters(cls) + GUIDE_EXTRA + guide_tail():
        _cx.append('\t\t{ %d, %s, %s, { %s } },' % (b, _cs(title), _cs(image), ', '.join(_cs(p) for p in paras)))
for _i, _t in enumerate(_page_towns):   # (Noah: the freed altars' pages in the same window as the lore and the guides)
    if _t in E['pages']:
        _cx.append('\t\t{ %d, %s, %s, { %s } },' % (5 + _i, _cs('The Broken Words: ' + _t), _cs(''), ', '.join(_cs(p) for p in _page_paras(_t))))
_cx += ['\t};', '}', '']
(ROOT / 'src' / 'Codex.h').write_text('\n'.join(_cx), encoding='utf-8')
print('wrote src/Codex.h')
