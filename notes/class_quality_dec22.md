# The other three classes against the Doomcaller (Dec 22, his ask 13:44)

The standard: tools/voidlook.py + shoutkit.py - solid bodies, real forked lightning and carried smoke, ground cracking, thrown stone, light on what is near, a hit with
weight, a layered sound on every beat; weapons and armour from three views (tools/doomsword.py, doomarmour.py).

| class | already there | below it (what it is now) |
|---|---|---|
| Alchemist | Herbalist's Sickle and its tiers, the six coats, the Catalyst Wand and its beam | Acid Ball and Acid Shockwave (Skyrim's poison spray recoloured, fxmap); each poison on the struck, and its Legendary (blood spray, burning patch, frenzy burst: a few motes); the armour set (Morag Tong, retextured) |
| Battle-mage | Carian Wand and its cast, Spectral Javelin and its burst, Arcane Missiles, Void Rift | Fireball, Ice Lance, Chain Lightning (Skyrim's own - his Dec 21 pick), Sunbeam (Dawnguard textures, approved Dec 12), Overcharge, the pebbles' hits and the Arcane Ray (Dec 12); the armour set (Arch-Mage robes, retextured) |
| Necromancer | Necromancer's Scythe and its tiers, Bonelord's Greatblade, Shadow Cleave | Death Mark (a film), Soul Rip (two flat cards), Soul-fed Blade (no look of its own beyond the scythe's), the six undead's rising (Skyrim's portal - his Dec 21 pick) and their bodies (Skyrim's), Raise the Fallen (mist, eyes); the armour set (Necromancer robes, retextured) |

Asked Dec 22: remake the ones he chose Skyrim's art for?; new armour for the three?; which class first.

## Where it stands (Dec 22, ~16:00)
- Battle-mage: **Fireball** remade (tools/magefire.py the fire sheets, tools/magespells.py models + clip, tools/magesounds.py sounds) - clip sent, waiting on his Keep / Redo; not in the game code yet.
- Battle-mage armour: two front pictures (references/battlemage/armor_front_a / _b.png) sent - he picks one, then its side and back views.
- Still to remake: Ice Lance, Chain Lightning, Sunbeam, Overcharge, the wand's pebble hits, the Arcane Ray; then the Necromancer, then the Alchemist.
- In-game test of the Doomcaller, first pass: all six shouts were dead (the old-spell filter dropped them at startup) - fixed, seen working on the real shout button. Installed but NOT yet seen in game: the black
  bodies of Long Cut / Afterimage / ground cracks (shapes without normals were never drawn), the armour's lit runes, the wings', thorns' and Maw's colours, the tighter cloak.
- The freeze at 15:23 (console coc teleport while testing): the thread dump shows a Skyrim job thread stuck inside Precision.dll on a lock; no thread of ours or of the cloak's physics was in it.
- 34 files in his game differ from the repo; cause not checked yet.
- Lessons: an unblended effect-shader shape needs normals or the game never draws it; glow is multiplied by the paint under it (lit runes need pale paint); paint must be much darker than in previews (noon light);
  loose files copied while the game runs are not seen until it restarts.

## Evening of Dec 22 (~18:45)
- Seen working in his game: the black bodies draw (Long Cut's blade, the Afterimage, stones, cracks), the wings dark and pointed, the armour black by day with its runes lit, first-person sleeves, the cape close to the body on hard turns.
- Fixed after that, installed (plugin a4eb937 + thorns and Maw models), NOT yet seen in game: the Maw tilts with sloping ground (its low side had stood up like a drum); the thorns' and Maw's gold glitter taken down.
- Clips sent, waiting on Keep / Redo: Ice Lance, Chain Lightning, Sunbeam, Overcharge (tools/magespells.py, magesounds.py). None in the game code yet, nor the approved Fireball.
- Battle-mage armour B: side, back and woman pictures made (references/battlemage), sent. Then the model, its robe, cape and sleeves on cloth bones.
- Still to remake for the Battle-mage: the wand's pebble hits, the Arcane Ray.

## Dec 22, 22:25 - built, NOT installed (he was gaming)
- Plugin build 925606f (/mnt/user-data/outputs/ncp1.part00) and assets nca1.part00 (51 files: portal, ember cloak, Necromancer moves, grave rise, sounds). Install with the game closed, then see each in game.
- To check first in game: the summon's climb (SetPosition with its AI off), hooks on the chest, the soul reaching the blade in first person, fed_fire on the scythe, the portal's throat drawing, frame rate with a wave of portals, the ember cloak.
- Still from before: the Sunbeam's reach, the robe over the knee, stones and cracks on a slope; the silent close at the main menu (21:40); 34 files that differ from the repo.
- Necromancer armour B (views, tiers and bonuses approved 22:28): built - tools/necroarmour.py (cloth, plates), bonekit.py (the carved skull, rib and finger bones), necroparts.py (reel, look), shroudcloth.py (cloak 7 x 8
  and front strips 4 x 6 on FSMP). Plugin build f4727bd2 has its bonuses, violet light, Tier II mist (shroud_mist) and records (the summoner set's 'hood' piece is its gauntlets now). Meshes (309 MB) and textures (154 MB)
  exported, NOT installed, waiting on his Keep of the turntable. In game look at: the hood over hair and helmets off, finger bones in first person, the skull when the right arm is raised (scythe swings), strips over a raised knee,
  the horns against the camera in third person.
- To ask: Pack Leader Mead's extra summon slot does nothing for the six undead (4 out at most, his Dec 16 pick).

## Dec 23, 00:45 - tested in his game (build 1da304d installed)
- **Load crash found and fixed:** Precision's one list of swing trails is added to from the animation threads with no lock; two swings in the same instant broke it (3 of 3 loads of his save). src/Classes.cpp PrecisionGuard lets its listener in one thread at a time. The save loads since (3 of 3), a Riverwood night ran 80-94 fps with no crash.
- Seen working: the Necromancer Set worn by a man (cloth at a run, jump, strafe; first-person finger bones), Death Mark's hooks, Soul Rip, Soul-fed Blade, four of the six summons out of the ground (wolves, draugr, Wrathman, Dragon Priest), green portals at night.
- Changed after seeing it: bracers engraved clean (tools/necrobracer.py), violet deeper and cooler, glow calmer, a summon let go falls to violet soul shreds (was a red blast), your draugr no longer shout.
- Not seen: the set on a woman, a red boss portal, the Ghost Warrior, the Bonelord, the Sunbeam's reach, stones and cracks on slopes.
- The game takes no key or mouse input from the dev channel unless its window is in front (click into it first).
- Waiting on his Keep: the Necromancer Set's model (its meshes and textures are not committed until then).

## Dec 23, 01:06 - stopped for the night (his "Stop here for now")
- Portals with a handful each (src/Director.cpp Gate/JoinGate/Squad): build 051aee4 installed. Only the first seconds of one night seen: a portal opened for ONE and one came out. Next: film a wave in Riverwood, check three to five share a portal (log "riser: ... opens a portal ... N to come", "steps out of portal"), then show him the clip.
- Waiting on his answers: the Necromancer armour, Soul Rip on the just-dead (A/B), Pack Leader Mead (A/B/C). Then the Alchemist.
- The log at closing: four portals in a row opened for ONE each (two at the same spot) - the grouping does not work yet. Find why the squad's size or BesideSpot/JoinGate gives one (log the size, room and each refusal).

## Dec 23, late morning - portals, summon slots, and three crashes
- Handfuls through one portal: seen working in his game (3-5 a portal; quest and trial dead too). "One per portal" last night was a wrong test - Riverwood was a freed city in that save. Clip sent.
- Summon slots by tier seen in the log (1 / 2 / 3 / 4); Pack Leader Mead's 5th not tried in game. Soul Rip on the just-dead: souls taken in the log (2, 1, 1), not looked at on film.
- **The summon crash (09:46, 10:30, made at will in 27 s at 10:51):** Skyrim's sight job (function id 42710) walks a pair's list of watchers; a fifth watcher added meanwhile moved the list (it had room for four).
  src/SightGuard.cpp gives each list room before it is walked. Same stress after it: 281 s and 130 s with no crash of that kind. Test: D:\un_tmp\stress.sh <secs> (portals + wolves over and over).
- **The put-away crash (11:19, 11:24, the stress test's own clear-up):** Precision settles a blow a frame late; one put away by then has no process. src/PrecisionHits.cpp calls such blows off through Precision's own interface.
- load2.sh now stops when no save came up (a `tp` at the main menu starts a new game; it wrote one checkpoint, moved to My Games\...\_to_delete\stray_dec23).
- Dev: `bytes <rva> <len>` (the running game's code, for reading a crash), `sight` (the guard's counts); the crash log says what our frame was at and what the registers' records held.
- Alchemist armour designs A and B (references/alchemist/armor_sheet_a / _b.png) sent, waiting on his pick.

## Dec 23, 13:50 - the new portals and the summons in his game (build b377add installed, game closed)
- Portal look approved from its preview (12:24) and seen in game. Placement: >= 700 units from you, a wave's portals within about a third of the way round, renewed each wave (or after 2 minutes: quests and trials have no wave).
  Towns: the hand-placed points are used when one is near and on that side, else open ground there (RandomClearSpot a_side); quest and trial dead too (RaiseTrial). A relocated portal used to hang 120 up.
- Found: half of those that stepped out in Riverwood stood still and were set down again (17 of 40 before, 7 of 40 after). Far ones (2,300+) lose you at once; some spots have no way out (g_badSpots remembers them for the session).
  Still in the log for this: "rouse:" lines (Rouse(), four ways compared) - remove when no longer needed; no way tried got them walking by itself.
- Summons: on the ground aimed at a zombie (wolves, Bonelord). Not tried at a wall or on a steep slope. The rise's light halved after that clip (not seen since).
- Alchemist armour B views (references/alchemist/armor_front/side/back/woman.png) sent 13:33: waiting on views, tiers, bonuses.

## Dec 23, afternoon (14:53-17:15)
- The portal's edges cleaned (approved 15:02). Filmed from the side the tunnel behind it showed from outside like a horn: its mouth now always turns to whoever looks (src/NecroFx.inl).
- "Zombies standing still": the cause read from Skyrim's own fight records in game - one that came out far off had "lost" you before it ever saw you (detect -11, known false, lost true) and stood searching. Each
  one's fight is told where you are five times a second (Director KnowPlayer); one that still stands 3 s is brought back where it is (Renew). Old way: 17 of 40 set down again.
- Every sound under Skyrim's sliders (Audio::OneTree).
- The Alchemist Set built and seen in his game (tools/alcharmour.py, serpenthead.py, alchparts.py, leafcloth.py): waiting on his Keep.
- A weapon's particle systems that stood still (the other view's copy) lived all that time at once when seen again - a green clump at the fist, a line to the sky: they start from nothing now (src/WeaponFx.cpp).
- Test notes: `takeoff` is the glider's take-off, not undressing; a "Dawn" save made in mid-air killed the test character at each load (moved to Saves\_to_delete\test_dec23).
- Next: Acid Ball and Acid Shockwave looks and sounds, the six poisons' struck looks and Legendary layers (previews first).
