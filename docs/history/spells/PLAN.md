# Our own spells (Noah's picks, Dec 6)

What gets rebuilt: the 35 altar spells that come from MysticismMagic.esp (29) and
Apocalypse - Magic of Skyrim.esp (6). The 18 from Skyrim.esm and the 3 from the
DLCs stay as they are. Once all 35 are ours, both mods can come out of the load order.

What each one is made of today: `mod_spells_inventory.txt` (made by `tools/spinv.py`
from the installed plugins: every effect, projectile, explosion, hand art and impact set).

## Noah's answers

- Order: all of them, in no particular order.
- Names: new names for these 35 only. He picks them in the workshop (Choices > Spell names).
- Held spells (Sunbeam, Daybreak): they stay held streams.
- Summons (10): Skyrim's creatures, with our own arrival and leaving for each ladder.
- Preview: each spell is shown in the workshop as a 3D preview first (keep or redo),
  and only then built into the game.

## How each spell is built

1. Records: new SPEL and MGEF records in CurseOfAlduin.esp (tools/gen_esp.py), at the
   same ladder and rung in `src/CofferSpells.h`. Cost, charge time, delivery, area and
   magnitude stay the same as now, so the balance doesn't change.
2. Look: our element kit, not the mod's models. That means the baked effects (tools/fxbake.py),
   ElemBurst, MvImpact, MvNova and MvPillar, with a hand effect and projectile per element made
   from Skyrim's own textures (`textures/effects/...`). Each spell's look follows what the spell
   does, so they aren't the same effect in different colors.
3. Kill look: every damage effect keeps Skyrim's element keyword (MagicDamageFire, Frost,
   Shock, and the Sun one from the DLC), so FEC still gives the right death.
   `Gun::FecMark` casts the Spellsword's rung-1 touch. Those touches are rebuilt too, so the
   new touches must keep these keywords.
4. Summons: NPC records copied into our esp. They use Skyrim's own meshes (the gargoyles,
   death hounds and wrathmen are from Dawnguard, the ash creatures from Dragonborn, and the
   skeleton and dremora are vanilla). Our arrival and leaving effects go per ladder.
5. The workshop preview comes first. After Noah keeps it, it goes into the game and gets
   photographed for the Gallery.

## The names Noah picked (Dec 6)

| Now | New |
|---|---|
| Immolate | Ember Throne |
| Throat of the World | Felldir's Winter |
| Shock Nova | Thunder Ring |
| Finger of the Mountain | Stormcrown Lance |
| Lightning Strike | Skyfall |
| Solar Flare | Sunspark |
| Sunbeam | Dawn's Thread |
| Forbidden Sun | The Sealed Sun |
| Daybreak | First Light |
| Apocalypse | World's End |
| Frost Nova | Hoarfrost Ring |
| Multivortex | Twin Tempest |
| Cinder Storm | Ember Tempest |
| Burning Touch / Flame Touch / Fiery Grasp | Cinder Touch / Burning Brand / Alduin's Grasp |
| Chilling Touch / Icy Touch / Freezing Grasp | Rimehand / Frost Brand / Winter's Grip |
| Shocking Touch / Static Touch / Thundering Grasp | Sparkhand / Storm Brand / Thunder Grip |
| Sunlight Touch / Radiant Touch / Searing Grasp | Glowing Palm / Dawn Brand / Daybreak Grasp |
| the 10 summons | keep "Conjure ..." |

## Casting animations (Noah's ask and picks, Dec 6)

- All of them are ours: charge, release, held streams, dual cast, summon, and the idle
  while a spell is readied. This replaces Magic Spell Casting, Dynamic Random Spell Idle,
  the Spellsword Moveset's casting and Dynamic Animation Casting.
- One motion per element: fire is thrown, frost is pushed out, shock is snapped from the
  fingers, sun is raised overhead, arcane is drawn as a rune.
- Rungs 1-3 of a ladder share the element's motion. Rung 4 (Legendary) gets its own.
- They're shown in the workshop first, on his character in the 3D viewer with the spell's
  new effect.

## Also before the two mods can come out

79 of the 226 effect stand-ins in `assets/fx/SKSE/Plugins/CurseOfAlduin/fxmap.ini` use
Apocalypse (64) or Mysticism (16) models. These are relic, Tablet and class-move impacts.
They get rebuilt as ours alongside the 35 spells. After that, the required list is
10 entries (Dec 6), or 9 once our own Alduin's Bane model replaces Light/Ultra Greatswords.
