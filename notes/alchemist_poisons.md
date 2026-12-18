# The Alchemist redrawn (Dec 18) - built, not yet installed

His picks are in CLAUDE.md ("The classes redrawn"). The numbers below are my small calls - overrule any of them.

## Blade poisons (src/AlchSpells.inl CoatSickle / SickleTouch)
Each takes one of the old six spells' places slot for slot (same form, same city to open it): Bleed (free), Weakness (2nd), Fire Oil (4th),
Drain (6th), Paralysis (8th), Frenzy (9th). Cast (a tap, 30 magicka) coats the sickle for 60 s, replacing the acid; one coat at a time; worn off,
the acid comes back. Every blow the sickle lands now carries it, from Base (before, the acid only came with Tier I's Hooking Slash).

| Poison | Each blow | Legendary |
|---|---|---|
| Bleed | 7% of a zombie a second for 5 s | a bleeding one that dies bleeds all within 3 m |
| Weakness | they take 35% more for 5 s | blows on the weakened are crits: 1.5x |
| Fire Oil | burning 4 s | a burning patch at their feet 3 s (once per 2 s each) |
| Drain | 6% of a zombie, heals you 2% (+0.5% a tier) | healing past full becomes a ward 5 s |
| Paralysis | held 1.5 s (+0.25 s a tier), once per 6 s each, never bosses | those within 2 m of the struck too |
| Frenzy | turns on its own kind 6 s (+1 s a tier), once per 6 s each, never bosses | explodes when killed: 2.5 m, 40% of a zombie |

Each tier hits a quarter harder (AlchPow). Cast: the tap's throw animation from the other hand (as the other classes' spells) - to ask.
Hand art: Skyrim's own as stand-ins (illusion red, absorb green, fireball, absorb red, paralyze, illusion dark) - part of the looks preview.

## Signatures
- Alchemist: +10 s on every debuff you lay (Gun::DebuffExtra) - burns, poison, acid, bleed, slow, weakness; none on paralysis, frenzy,
  frozen solid (his pick), none on shock and drain (they last only as long as the strike or the beam). A burn already on them is drawn out,
  never doubled. Acid Catalyst removed.
- Necromancer: Raise the fallen - 10% of your kills rise for 15 s with a zombie's health, Skyrim's own reanimate look (ReanimateFXShader
  00075272 + ReanimateTargetFX 00075271: violet film, violet eyes, wisps), outside the 4 summon slots. Bound Pact removed (its gifts taken off).
- Spellsword: imbue on the Spellbound Rapier only.
- Battle-mage: Overcharge kept.

## Eggs
Craft the Wand's wrapped dead, braziers and the Matriarch now take the six poisons (sheets/eggs.json, src/Eggs.cpp).

## Still to do
- The six coatings' looks on the sickle, each poison's hit on the body, the risen's look - preview reel first.
- Debuff emblems (his ElevenLabs pictures from notes/debuff_emblem_prompts.md) on enemy bars, weapon and spell cards, a legend page.
- Magic-menu models for the six poisons (the old spells' models still show).
