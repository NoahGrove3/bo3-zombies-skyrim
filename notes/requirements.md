# The Curse of Alduin - requirements

**Now (Dec 25):** the target is SKSE64, Address Library, Experience, Inventory Interface Information Injector, Open Animation Replacer and SkyUI, **plus the creature mods**, which he chose to keep on Dec 25 (Mihail's zombie pack, Bone Colossus, Skyrim Immersive Creatures, Diverse Dragons and the others the nights use). Ours replace the rest: throws done; cloth approved Dec 25 (FSMP goes once ours is awake); nine of the ten casts approved Dec 25, the wand being redone, none in the game yet; movement, combat animations, weapon movesets and gliding still to make. The tables below are the Dec 16 to 24 working lists: right about what each mod does, older about what stays.

Checked against Noah's load order (Plugins.txt), his SKSE\Plugins, OAR folders and the archives in his Downloads (the Nexus ids
come from their file names). His rule (CLAUDE.md 6): as few other mods required as possible - only the very hard to replace.

## Required (the mod breaks or loses a core part without it)
| Mod | Nexus | Why |
|---|---|---|
| SKSE64 (for 1.6.1170 / 1.7.104) | skse.silverlock.org | our plugin is an SKSE plugin |
| Address Library for SKSE Plugins | 32444 | every offset the plugin uses |
| Mihail's zombie pack (`mihailzombies.esp`) | **link to confirm** (his "Scary Zombie Pack.zip" has no id) | our plugin's master - it will not load without it |
| Inventory Interface Information Injector | 85702 | our weapons' inventory icons and tier dots (his pick, Dec 11: "Put it back - a requirement") |
| Open Animation Replacer | 92109 | the casting animations below run through it |
| Goetia Animations - Magic Spell Casting | 70204 | every spell's cast (his pick, Dec 9: they stay as requirements) |
| Dynamic Random Spell Idle | 77025 | the spell idles (same pick) |
| Bone Colossus (SE) (`mihailesobonecolossus.esp`) | 24521 (to confirm it is the same file) | the Bonelord - the greatblade's rise and the Necromancer's summon (Dec 13: "a requirement now") |
| Experience | 17751 | levels come only from the trials and freed cities, handed to Experience (night kills give none) - without it you never level (his pick Dec 19: required) |
| Skyrim Immersive Creatures | 12680 | the full night roster (his pick Dec 19: required) - its 26 creatures |
| Diverse Dragons Collection SE | 695 | the dragon nights' named dragons and the herald (his pick Dec 19: required) |

## Used if present (optional - the mod plays without them)
| Mod | Nexus | Without it |
|---|---|---|
| Mihail's High Fantasy pack (`mihailhighfantasypack.esp`) | link to confirm | its sounds and one blade's look fall back |
| Animated Armoury (`NewArmoury.esp`) | 35978 | 8 Tablet weapons sit out; our class weapons swing as Skyrim's own |
| Light Greatswords | 123515 | the class swords worn at the hip can't be made |
| Skyrim's Paraglider | 53256 | no dragon glider |
| TK Dodge (+ its sound, 39689) | link to confirm | our own roll |
| Skyrim Together | - | no co-op |
| SkyUI | - | no MCM page (Esc > Settings has everything) |
| RaceMenu | - | Skyrim's own character creator |

## No longer used - taken out of the plugin's start-up check (Dec 19)
Lore-Based Loading Screens (Dec 20: its last 15 paintings replaced by his own pictures - the setup cards, the Codex chapters, the class guide and the old menu fallback; its textures can go to `_to_delete`), Load Screen Compendium (Dec 19: every loading screen is now ours; its plugin moved to `_to_delete`, and every loading-screen record in the load order is set aside in code), Apocalypse - Magic of Skyrim, Mysticism, Spellsword.esp, Fulcimentum (all moved to `_to_delete` Dec 8), Thunderchild. The Bone Colossus
plugin added to the check as required.

## Skyrim-derived files checked (Dec 19)
Every Skyrim file our tools read to make shipped models and textures (262 meshes and textures: the hammer heads, the cauldron, the
totem's dragon skull, the rock and metal sheets, the effect tiles, the old class-weapon parts) compared byte for byte against Skyrim's
own archives (Skyrim - *.bsa, Dawnguard, Dragonborn, HearthFires, Update): **all 262 identical** - none came from another mod's
override (his game has loose texture packs and USSEP over 83 of those paths, but none of them reached our files).

## Questions for Noah (before the Nexus page)
- Experience: **required** (his pick, Dec 19).
- Skyrim Immersive Creatures and Diverse Dragons: **required** for the full night roster (his pick, Dec 19).
- Mihail's zombie pack and High Fantasy pack: where players get them (Nexus or Mihail's Patreon) - needed for the links.

## Audit, Dec 24 evening (plugin header, code and his Data folder)
- Masters: the three DLCs, Update, mihailzombies.esp.
- Goetia's Magic Spell Casting and Dynamic Random Spell Idle hold **third-person** files only. The **first-person** casts he sees come from a set not on this list: `_1stperson\...\OpenAnimationReplacer\Sigma - Magic`
  (author Sigerious; one set per spell school) - players without it see Skyrim's own. The same author's sets (Sigma, SigmaBoy, SigmaBoy_Axe, SigmaDaggers, GA, GreatSword, Greathammer, Mace) and BFCO change his weapon swings
  too. No Nexus page confirmed. Our beam and hand timings run off Skyrim's own cast events, which every set carries.
- Optional and missing above: FSMP (cape and robe physics), Rogues 'n Raiders (extra enemies).
- Leftovers to clean out: references to Apocalypse, Mysticism, Spellsword.esp, Fulcimentum, Thunderchild, Elemental Mastery, mihailoldgod.esp; old bow, robe and staff records.
- Rights to settle before Nexus: other people's models only on his PC (the custom enemies and bosses, the old elemental bows, Elemental Mastery effects, the Black Mage robe copies, Epidemic Sound files).

## The target (Dec 24, 21:36, his words): only these
SKSE64, Address Library for SKSE Plugins, Experience, Inventory Interface Information Injector, Open Animation Replacer, Skyrim SE - and SkyUI (his pick, Dec 24, 23:40). Everything else is made by us, and each mod comes off his PC as ours replaces it.
Still on his PC until then: the zombie/creature mods (mihailzombies, Bone Colossus, high fantasy pack, Skyrim Immersive Creatures, Diverse Dragons) - ours: tools/enemy*.py; the movement, combat and casting animation mods (they go together, once ours exist); weapon-moveset mods; Paragliding; FSMP (the capes' cloth, until our own cloth movement is built); RaceMenu; Skyrim Together (co-op, later); Engine Fixes, Crash Logger (tools, never required).
Moved Dec 24 to D:\Skyrim mods to delete (Dec 24): 62 GB, 39,292 files, with "Put everything back.bat".

## Credits that must ship
- The Risen's movement is built on **100STYLE** by Ian Mason, Sebastian Starke and Taku Komura (CC BY 4.0, https://www.ianxmason.com/100style/ ; read from the SOMA conversion, huggingface.co/datasets/seu-zuxing/100STYLE-SOMA, npz/), changed by us.
- And on the **CMU Graphics Lab Motion Capture Database**, mocap.cs.cmu.edu (free for any use; funded by NSF EIA-0196217; BVH by Bruce Hahne, github.com/una-dinosauria/cmu-mocap).
