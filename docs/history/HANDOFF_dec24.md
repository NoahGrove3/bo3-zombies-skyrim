# The Curse of Alduin: handoff to Claude Code

Written Dec 24, 2026, about 2 AM Eastern. Owner: Noah (GitHub NoahGrove3). This sheet, `CLAUDE.md` and `notes/` together hold everything decided and built so far.

## 0. Start here

**Noah's first message in Claude Code can be:**

> Read HANDOFF.md and CLAUDE.md completely, then the newest files in notes/. Tell me where the mod stands, what's waiting on my answer, and what you'll do next. Don't change anything until I say go.

**For Claude, in order:**
1. Read this file. It says what is true now.
2. Read `CLAUDE.md`, all of it. It holds every rule and every pick Noah has made, in his own words, by date. Where two entries disagree, **the later date wins**. Where it disagrees with this file on current status, this file wins as of Dec 24, 2 AM.
3. Read `notes/playtest_dec23.md` (his open list) and `notes/class_quality_dec22.md` (technical findings).
4. `NEXT.md`, `MODLOG.md`, `README.md` and `docs/` are **old** (October and November). Useful as history only. The README still describes the first version of the mod and has to be rewritten before release.

**Five rules that matter most:**
- **Ask, never assume.** Give Noah multiple choice questions. Never invent a look, an ability or a number and ship it without asking.
- **Preview first.** He sees a clip or picture, says Keep or what to change, then it goes in the game. The game must match the clip he approved.
- **Clips first, questions after.** Send the clip, then ask in plain text. A question card sent with a clip hides the clip from him.
- **Don't launch or test the game until everything is complete** (Dec 24: "you can instal whenver you need but dont test in game until everything is complete. then you can go through the entire mod one last time before release"). Installing is fine, but only while Skyrim is closed.
- **Never delete his files.** Move them to a `_to_delete` folder. Never print or commit keys, passwords or tokens.

**Installed on his PC right now:** plugin build 5dfb27b (Dec 24, 2:10 AM) and all art up to that commit.

**Release target: about January 6, 2027** (Dec 23: "within the next 2 weeks").

---

## 1. What the mod is

A Skyrim SE/AE mod (game version 1.7.104) that puts Black Ops 3 style round-based zombies into a normal playthrough. It should feel like a DLC, with Nolvus-level quality, as few required mods as possible, 4K art and smooth effects.

- **Night:** the dead come through green cursed portals in groups of 3 to 5, never within 10 m of you. Elites and bosses get a red portal each. One round a night, made of waves. Kills give **Cursed Essence**, not XP.
- **Echo Altars:** one in each of 10 cities (Riverwood is the first). It is the shop (kit, armory, perks), the trial giver, and the thing you free.
- **Freeing a city:** 3 trials at night, then that city's Dragon Priest, then lay a hand on the altar. Freed altars glow blue, cursed ones green.
- **Four classes**, each with a class weapon, six powers, an armour set, a signature and a wonder weapon.
- **Tablet of Mysteries:** the mystery box. Gives temporary weapons (Rare, Epic, Legendary).
- **Wonders:** won through four Easter egg quests that open after 6 freed cities. They wait in the High Hrothgar hall.
- **Main story egg:** Simon-says at the altars, Helgen's bell, glyphs, dials, a soul fill, then the Echo of Alduin. Beating it ends the curse.
- **After the end:** the Pillar of Time (new game plus, endless nights, Alduin's Bane).

---

## 2. The classes as they stand

Internal ids are older than the names. **Never rename the ids, saves depend on them.** Class 0 `summoner` = Necromancer, 1 `destruction` = Battle-mage, 2 `alchemist` (guides use `ranger`) = Alchemist, 3 `spellsword` / `madness` = Doomcaller. The Doomcaller's shouts are still keyed `touch_flame` to `touch_gale`.

Tiers for everything: Base, Tier I, Tier II, Legendary. Damage 1 / 1.3 / 1.7 / 2.2.

### Necromancer
- **Scythe** (two-handed): Tier I light Death Mark, Tier II heavy Soul Rip (also takes the soul of marked dead from the last 3 s), Legendary Soul-fed Blade (10 souls, 8 s).
- **Six undead:** Spectral Wolves, Draugr, Ghost Warrior, Wrathman, Bonelord, Dragon Priest. 60 s each. They climb out of split ground.
- **Set:** 5/10/15/20% less damage and 1/2/3/4 summon slots.
- **Signature:** Raise the Fallen, 10% of kills rise for 15 s.
- **Wonder:** Bonelord's Greatblade (Shadow Cleave; a Bonelord every 20 kills).

### Battle-mage
- **Carian Wand:** pebble, ricochet, storm of pebbles, Arcane Ray.
- **Six spells:** Fireball, Ice Lance, Chain Lightning, Arcane Missiles, Sunbeam, Void Rift.
- **Set:** 5/10/15/20% less damage; Tier I spells 10% cheaper, Tier II magicka back per spell kill, Legendary Overcharge +25%.
- **Signature:** Overcharge (both hands fused).
- **Wonder:** Spectral Javelin.

### Alchemist (melee and support)
- **Herbalist's Sickle:** acid burn 5 s; Tier II light Acid Ball (5 m, quarter of a zombie's health, 2 s cooldown), Legendary heavy Acid Shockwave (5 m, half, 5 s cooldown).
- **Six blade poisons**, cast onto the sickle for 60 s, each replacing the acid: Bleed, Weakness, Fire Oil, Drain, Paralysis, Frenzy.
- **Set:** 5/10/15/20% less damage; debuffs last +2/4/7/10 s.
- **Wonder:** Catalyst Wand (six-poison braided beam).
- **NEW, waiting on Noah:** different light and heavy abilities per poison (section 4).

### Doomcaller
- **Word-Wall Blade.** Tier I light **Grasping Dead** (normal hit plus a 1.5 s hold; bosses only slowed; same foe not again for 3 s; at most 3 at once). Tier II heavy **Black Tide** (8 m wave, half a zombie's health, 5 s cooldown, breaks on walls). Legendary **Doom** (15th kill wakes the sword: next shout free and twice as strong).
- **Six shouts:** Creeping Dark, Black Wings, Raven Storm, Nightfall, Maw, Shadow Twin.
- **Signature:** Rising Voice (sword kills shorten the shout cooldown).
- **Set:** 5/10/15/20% less damage plus shout recharge bonuses.
- **Wonder:** Dragon Slayer katana (Golden Fire, double damage to dragons).
- **This class is the quality standard** for every other class.

### Perks (20 in all; you see 8, hold 5 at most, 3,000 each)
You crush the perk's rune stone in your hand and its light runs into you.
- **Everyone:** Troll's Hide, Stormrunner, Gilded Tongue, Quick Revive.
- **Necromancer:** Soul Harvest, Pack Leader, Grave Fury, Bone Burst.
- **Battle-mage:** Twin Cast, Overflow, Ember Echo, Mana Font.
- **Alchemist:** Long Coat, Volatile Acid, Plaguebearer, Bloodletter.
- **Doomcaller:** Dread, Bladesong, Dark Echo, Long Breath.

---

## 3. What happened in the last session (Dec 23 to 24)

| Thing | State |
|---|---|
| Echo Altar: cursed idle round 2, freed idle B, discovery C, freeing C, new sounds, smooth blends between them | **Approved, installed**, not yet seen in the game |
| Perk system: 20 rune stones, the crush, 8 perks a class | **Approved, installed**, not yet seen in the game |
| Grasping Dead, Black Tide | **Approved, installed**, not yet seen in the game |
| Alchemist Set | **Approved, installed** |
| Altar menu cut from the altar's stone (`src/HudAltar.inl`) | Look **approved**. Built in commit 5dfb27b8, **installed**, not yet seen in the game |
| On-screen perk row in the stone look | Same commit, **installed**, not yet seen |
| Three trials a city instead of four | Same commit, **installed**, not yet seen |
| Stuck trial and audio cut-out fixes | Same commit, **installed**, need a real play session to confirm |

### Bug: all sound cuts out to a constant high tone
Noah hit it on Dec 24 at about 1:38 AM and once before on Dec 16. **The cause is not proven.** It never shows in the log directly. What the code review found and fixed in `src/Audio.cpp`:
- A looping sound whose owner had no body yet (a wraith still inside its portal) was started and dropped every frame, about 80 times a second, outside every limit. Now `MayLoop` makes a failed loop wait 0.5, 1, 2, then 4 s, and at most 28 loops play at once.
- Footsteps and Skyrim's own sounds played by us skipped the limit. Now every start passes `Room()` (24 a second, 14 for footsteps).
- A volume or position that isn't a real number can poison the whole mix. Now refused.
- Footsteps were played from the animation threads. Now on the main thread.
- The log writes one line a minute: `audio: the last minute - ...`. **If it happens again, read that line first.** If the counts are low, the cause is elsewhere (another mod, or Skyrim's own frost and dragon breath sounds).

### Bug: stuck on the trials
The Wraiths counted only 2 of the 6 he killed, because the death was reported after the list had already dropped the dead one. Wraiths from the night before also stayed alive and counted for nothing. Fixed in `TickWraiths` (`src/CurseTrials.inl`). A save stuck on the old fourth trial is moved on by itself.

---

## 4. Waiting on Noah's answers

### A. The 8 trials (each altar draws 3, then the Dragon Priest)
His words: "I want to remake the trials for the echo alter with 8 total and each alter needs 3 then the boss to free the echo alter."
Suggested 8: Hold the Light, Purge the Rot, Defend the Altar, Shoot the Totems, Blood Moon, Spirit Ravens, The Marked One, Carry the Souls.
Suggested to cut: The Wraiths, Capture the Stones, The Altar's Challenge, Echo Shards.
Still to ask: are the 8 kept and polished, or does he want new ideas in place of some?
**How to switch one off once he picks:** add `"pool": false` to its row in `sheets/curse.json`, run `python3 tools/gen.py` and `python3 tools/gen_esp.py`, commit the outputs. Until then all 12 are still in the draw.

### B. Sickle abilities per poison
His words: "I also want the alchemist sickle to have different abilites based on the magic spell coated on it."
The idea offered: with no poison the sickle keeps Acid Ball and Acid Shockwave. A poison swaps both, at the same tiers and cooldowns.

| Poison | Light (Tier II) | Heavy (Legendary) |
|---|---|---|
| Bleed | **Blood Crescent:** a blade of blood flies 8 m through a line, all hit bleed | **Open Veins:** every bleeding enemy within 8 m bursts, half a zombie's health |
| Weakness | **Blight Flies:** a swarm hits one enemy and jumps to 2 more, weakening each | **Rot Cloud:** a low sickly cloud 5 m wide for 5 s, everyone inside takes crits |
| Fire Oil | **Oil Splash:** burning oil thrown in an 8 m line that keeps burning 4 s | **Ring of Fire:** flames roll out 5 m and burn 5 s |
| Drain | **Leech Lash:** a crimson lash pulls life from the target and 2 beside it | **Blood Feast:** drains everyone within 6 m, heals 5% for each |
| Paralysis | **Stinger:** a thrown spine freezes one enemy 2 s | **Lockdown:** a pulse freezes everyone within 5 m for 2 s, bosses slowed |
| Frenzy | **Mad Spore:** 3 enemies attack each other for 5 s | **Riot:** everyone within 6 m turns on each other for 6 s, then explodes |

These are ideas, **not picks**. After his answer: previews first, then code.

### C. Still open from before
- The class picker and the Codex in the stone look: he said yes to "all of them". Make pictures for his Keep, then build. Nothing is made yet.
- Hall of the Awakened / High Hrothgar room, the four Easter eggs, the boss fights and the Pillar of Time: he wants each gone over again. Offer ideas and ask.

---

## 5. The plan to release, in order

1. **Get the answers in section 4.**
2. **Class picker and Codex** in the stone look: preview, Keep, build.
3. **Trials:** final 8, each tested from start to finish, able to carry on the next night.
4. **Sickle abilities per poison:** 12 effects, previews, build, sounds.
5. **Every weapon remade** (his Dec 23 and 24 picks: the **same designs**, rebuilt to the Word-Wall Blade's quality, not the Doomcaller's sword). Previews first. Order told to him:
   - Herbalist's Sickle, Necromancer's Scythe, Carian Wand
   - Bonelord's Greatblade, Spectral Javelin, Catalyst Wand, Dragon Slayer
   - Alduin's Bane (the strongest and coolest weapon in the mod)
   - The Tablet's weapons, then the ten Dragon Priest weapons
   - The method that got approved: front, side and back pictures, then the model carved from the three views (`tools/doomsword.py`), then tier looks (`tools/doomlook.py`)
6. **The six poisons on a struck enemy**, and each one's Legendary layer, to the new standard.
7. **Easter eggs, boss fights, High Hrothgar room, Pillar of Time.**
8. **Whole mod pass:** 4K, 60 fps, sound quality and levels, every item's description, 3D model size and position in the inventory.
9. **One complete in-game test** of everything, with the real buttons, as a new player. List in section 6.
10. **Noah's full playthrough**, then fixes.
11. **Release:** section 11.

---

## 6. Never seen in the game yet (the final test list)

**From Dec 24:** altar discovery, cursed idle, freed idle, freeing; every tab of the new menu on keyboard and controller, at 16:9 and 16:10; the crush and all 20 perks (buy, give back, change class, die); Grasping Dead; Black Tide; three trials then the priest; a trial carried over two nights; an old save with four trials; an hour of nights with sound.

**From before:**
- "green and purple" visual glitches in the distance (Noah, Dec 23, still open)
- The Carian Wand says nothing when a non Battle-mage tries it (the message is switched off)
- Magic menu cards, armour numbers on cards, model position over the inventory card
- Piston Lance, Eclipse, Rimewick, Riverstone in the inventory
- The Acid Ball and Shockwave: do the hurt areas match what's drawn
- A red boss portal, the Ghost Warrior and the Bonelord summons, all three newer armour sets on a woman
- Ground cracks and stones on slopes; the Maw on sloping ground
- The 5th summon slot from Pack Leader
- The main story egg and the four Easter eggs since their pieces changed

**Known small faults:**
- `tablet/bound.nif` (Mace of the Bound) has a part over Skyrim's 65,535 limit and is cut off. Check any model with `tools/modelconv/meshaudit`.
- The Dragon Harness model is too small in the inventory. The Echo Shard shows a book.
- One silent close while loading a save on Dec 23, not repeated.
- Zombies are often set down again as "caught on something" in Riverwood. Watch it.

---

## 7. The code

C++23 SKSE plugin on CommonLibSSE-NG (`extern/`, a submodule), Dear ImGui for all menus and the HUD, DirectX 11.

| File | What lives there |
|---|---|
| `src/CurseOfAlduin.h` | every namespace and function the files share. Look here first |
| `src/Director.cpp` | nights, waves, spawning, portals, bosses, health scaling |
| `src/Classes.cpp` | the four classes, tiers, armour, hits, debuffs, card texts |
| `src/ClassMoves.inl`, `AlchSpells.inl`, `DestSpells.inl`, `NecroSummons.inl`, `DoomShouts.inl` | each class's moves and rules |
| `src/DoomFx.inl`, `MageFx.inl`, `MageSpells.inl`, `NecroFx.inl`, `WeaponFx.cpp`, `WonderProps.inl` | their looks |
| `src/Gun.cpp` | the effect engine, projectiles, debuffs. Includes most `.inl` files. `PoseHook` poses bones after animation |
| `src/PerkCrush.inl`, `Brew.cpp`, `Perks.cpp` | the rune crush and the perks |
| `src/Curse.cpp`, `CurseTrials.inl`, `CurseMain.inl` | altars, trials, journal, main story egg |
| `src/Shops.cpp`, `AltarShow.inl`, `AltarSync.h` | altar menu input, the altar's animations and light |
| `src/HudAltar.inl` | the new altar menu. `TallyAltar` in `HudTally.inl` is the old one, no longer called |
| `src/Hud.cpp`, `HudTally.inl`, `HudMenus.inl`, `HudTallyMenu.inl` | HUD, class picker, Codex, main menu, settings |
| `src/Tablet.cpp`, `Echo.cpp`, `Eggs.cpp` | mystery box, story acts, Easter eggs |
| `src/Audio.cpp`, `Picks.cpp` | all sound |
| `src/SightGuard.cpp`, `PrecisionHits.cpp`, `Watchdog.cpp` | crash fixes and the crash log |
| `src/DevTools.cpp` | test commands |

**Generated, never edit by hand:** `src/Generated.h`, `src/Codex.h`, `data/CurseOfAlduin.esp`, `data/form_ids.json`. They come from `sheets/*.json` through `tools/gen.py` and `tools/gen_esp.py`. After changing a sheet run both and commit the outputs, or the build fails.

**Lessons that cost hours:**
- `far` and `near` are Windows macros. Never use them as names.
- A mesh part may have at most 65,535 vertices or triangles, and at most 80 bones (`tools/bonecheck.py` stops the build).
- An effect-shader part with no normals is never drawn unless it blends. Black never shows on additive effects; use solid or lit shapes.
- A glow is multiplied by the paint under it, so lit runes need pale paint.
- Particle systems must be in the model's own space and their controllers' phase zeroed (`psysgraft` does both).
- Files copied while the game runs aren't seen until it restarts.
- A `tp` or `kit` command at the main menu starts a new game. Never press Enter blind on the main menu: it once opened the co-op party.
- First-person arms are drawn at their own field of view. Always check armour and hands in first person too.
- Test positions for finite numbers before handing them to sound or effects.

---

## 8. Building and installing

**Build:** push to `main`. GitHub Actions builds the plugin in about 10 minutes and makes a release `build-<first 7 of the commit>`. Put `[skip ci]` in commits that change only docs or art. `[full]` builds the whole mod. Read a failed build with `gh run view <id> --log-failed`.

**Commit** with `git -c commit.gpgsign=false commit`.

**Install, only with Skyrim closed:**
1. Download the release's zip. It holds `Data/CurseOfAlduin.esp` and `Data/SKSE/Plugins/CurseOfAlduin.dll`.
2. Copy both to `D:\SteamLibrary\steamapps\common\Skyrim Special Edition\Data`.
3. Copy changed art. Repo path to Data path:

| Repo | Game `Data` |
|---|---|
| `assets/fx/*` | `Data/*` (so `assets/fx/Meshes/...` is `Data/Meshes/...`) |
| `assets/ui/*` and `assets/ui/perks/*.png` | `Data/Interface/CurseOfAlduin/` |
| `assets/fonts/*` | `Data/Interface/CurseOfAlduin/fonts/` |
| `assets/sound/v2/*` | `Data/Sound/fx/CurseOfAlduin/v2/` |
| `assets/music/*` | `Data/Music/CurseOfAlduin/` |

4. Keep a copy of what you replace, then compare every file afterwards. `D:\un_tmp\inst.sh` and `vf.py` do this for a zip whose paths start at `Data`; they were written for the old setup's folder names (`~/mnt/...`), so fix the paths first.

To see if Skyrim is open: try to open `CurseOfAlduin.dll` for writing. If it refuses, the game is running.

---

## 9. Moving to Claude Code on this PC

**Get the repo.** The full history is about 10 GB and the art is 11 GB. This skips old versions:
```
git clone --filter=blob:none --recurse-submodules https://github.com/NoahGrove3/bo3-zombies-skyrim D:\CurseOfAlduin\bo3-zombies-skyrim
```

**Then unpack the backup.** About 430 finished files are deliberately not on GitHub (made partly from Skyrim's own files or other people's art). They are in `D:\The Curse of Alduin - Handoff`:
- `kept_assets.tgz.00` to `.02`: the finished models and textures missing from GitHub. **Needed.**
- `working_files.tgz.*`: the `build/` folder (cleaned pictures, upscales, depth maps, in-between models). Needed to rebuild or remake a model.
- `helper_programs.tgz`: the small Linux programs the art tools call (`modelconv`, `psysgraft`, `fxwrite` and so on). Unpack this **outside** the repo.
- `SHA256.txt`: check the copies with it.

In Git Bash, from the repo folder:
```
cat "/d/The Curse of Alduin - Handoff"/kept_assets.tgz.* | tar -xzf -
cat "/d/The Curse of Alduin - Handoff"/working_files.tgz.* | tar -xzf -
```
The helper programs go to `/home/claude/tools` in WSL (`sudo mkdir -p /home/claude && tar -xzf helper_programs.tgz -C /home/claude`), where the art tools look for them. Their source is in `tools/modelconv/*.cpp` and `tools/c/`; they use the nifly library. If one won't start, build it again from source.

**Two ways to work:**
- **Recommended: Claude Code inside WSL (Ubuntu)** on this PC. The tools are Python 3 and Linux programs and work there as they are. The game is at `/mnt/d/SteamLibrary/...`.
- Plain Windows works for the C++ code, builds and installs, but the art tools would need their programs rebuilt.

**Paths to fix:** many tools have `/home/claude/bo3-zombies-skyrim` or `/home/claude/tools` written in them. The easiest fix is to make `/home/claude/bo3-zombies-skyrim` in WSL a link to the real repo folder.

**Python needs:** numpy, scipy, pillow, opencv, moderngl, bpy (Blender 5.3 as a module), torch for the depth maps, and ffmpeg.

**What the old setup did that's different now:**
- It ran in a cloud computer and reached this PC through a bridge. `D:\un_tmp` was its drop folder. The scripts there (`load2.sh`, `film.sh`, `shot.sh`, `stress.sh`, `w.sh`) use `~/mnt/un_tmp` for `D:\un_tmp`.
- It sent clips in the chat. Claude Code can save clips to a folder and give Noah the path.
- ElevenLabs was a connected app. Connect it in Claude Code too if it's offered. Pictures and sounds were made in the flow called `Th77ZpjFEi4Ffo2idOKC`. Noah said his plan's credits can be used without asking; anything that costs extra money must be asked first.
- Old raw recordings in `SKSE\CurseOfAlduin-rec` must be left alone. Noah can delete them himself.

**Useful places on this PC**
| What | Where |
|---|---|
| Game | `D:\SteamLibrary\steamapps\common\Skyrim Special Edition` |
| Logs, crash logs, test commands | `C:\Users\noahg\Documents\My Games\Skyrim Special Edition\SKSE` (`CurseOfAlduin.log`, `.prev.log`, `CurseOfAlduin-crash-*.log`) |
| Load order | `C:\Users\noahg\AppData\Local\Skyrim Special Edition\Plugins.txt` |
| Files each install replaced | `D:\un_tmp\backup_*` |
| Obsidian vault (weapon pages, Dec 18) | `D:\The Curse of Alduin - Vault` |

**Test commands:** write lines to `CurseOfAlduin-cmd.txt` in that SKSE folder while the game runs: `shot <name>`, `rec <name> <seconds>`, `kit <class> <tier>`, `spawn zombie 1`, `hour 21`, `god on`, `tp`, and more at the top of `src/DevTools.cpp`.

**CLAUDE.md is very big (about 250 KB).** Claude Code loads it at the start of every session, which uses up a lot of each session's room. Suggested first job, **ask Noah before doing it**: move the dated history, word for word, to `notes/decisions.md`, and keep `CLAUDE.md` to the current rules, the current state of each class and a pointer to both files. Lose nothing: check that every line is in one of the two.

---

## 10. How approved effects are made

**The standard** (Dec 21): the Arcane Serpents, Void Rift and Javelin burst, "this is the direction I want to go". That means solid 3D bodies, real forked lightning, smoke carried by a flow, cracked ground, thrown stone, light on nearby things, a hit with weight and a layered sound on every beat. No flat cards, no glowing balls (a calm orb held **in the hand** is the one exception), nothing that fills the screen, strong shakes only rarely, and the damage area the same size as the effect.

| Job | Tools |
|---|---|
| Effect kit and clips | `tools/voidlook.py`, `glpreview.py`, `shoutkit.py` |
| Weapon from 3 pictures | `tools/doomsword.py`, `doomlook.py` |
| Armour and cloth | `tools/doomarmour.py`, `doomcape.py`, `magearmour.py`, `necroarmour.py`, `alcharmour.py` |
| Altar animations and sounds | `tools/altarshow.py`, `altarseq.py`, `altarmix.py`, `altarstones.py` |
| Perk stones and icons | `tools/perkstones.py`, `perkicons.py` |
| Menu stone and pictures | `tools/menuplate.py` (`ALTAR=1`), `altarui.py` |
| **Seeing a menu without the game** | `tools/uitest/run.sh kit perks trials ...` compiles the real `HudAltar.inl` and draws it with the real art |
| Checks | `tools/preflight.py`, `bonecheck.py`, `itemaudit.py`, `cardaudit.py`, `areaaudit.py`, `modelconv/meshaudit` |

Reference pictures Noah gave or approved are in `references/`. Every new reference is asked for bare: plain background, no effects, front, side and back.

---

## 11. Release checklist

- [ ] Sections 4 and 5 done, section 6 tested
- [ ] Noah's full playthrough and his fixes
- [ ] Rewrite `README.md` (it describes the October version) and write the Nexus page
- [ ] Requirements and links: `notes/requirements.md`. Still missing links for Mihail's zombie pack and High Fantasy pack; confirm the Bone Colossus file is the right one
- [ ] No other mod author's files inside the zip (the Bone Colossus and zombies stay requirements)
- [ ] Credits and licences for every downloaded model still used; the README's list is old
- [ ] Remove unused art from the package (flasks, dropped scythes, old staffs, the old spellsword set)
- [ ] Test on a clean Skyrim with only the required mods, on a new character
- [ ] Turn off the Tester's Kit and test commands for players, or decide with Noah
- [ ] Check what the public GitHub repo shows. **Co-op comes after single player is finished** (Dec 20)

---

## 12. Working with Noah

- He tests at night and sends notes in one message. Log every point in `notes/playtest_<date>.md`, one row each, with his words and a status. Don't drop any.
- Record every pick in `CLAUDE.md` with the date and his own words.
- Work section by section: build it, send previews and the decisions together, finish it, move on.
- Plain words, short sentences, answer first. Say clearly what's done, what's installed and what hasn't been seen in the game. Never call something fixed that hasn't been checked.
- He may be gaming. Don't use his PC for testing unless he says so.
