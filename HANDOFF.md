# The Curse of Alduin: where everything stands

Written Dec 25, 2026, brought up to date about 1:45 PM Eastern. **All work continues in Claude Code from here** (Noah, 1:35 PM); nothing below was started in the old chat. Owner: Noah (GitHub `NoahGrove3`, **public** repo). Checked today against the code, the data and the files in his game, not from memory. Keep this file true: change it whenever something changes.

**Claude, start here:** read this whole file, then `CLAUDE.md`. Look things up in `docs/MOD_BIBLE.md` (what the mod holds) and search `notes/decisions.md` (why it is that way). Then tell Noah where it stands and what waits on him, and **change nothing until he says go**.

---

## 1. In one minute
- **The mod:** Black Ops 3 night rounds in Skyrim. Each night the dead walk out of green cursed portals. You earn Cursed Essence, upgrade at ten Echo Altars, free ten cities (3 trials, then a Dragon Priest), win four wonders through Easter eggs, and end Alduin's curse in a main story quest.
- **Four classes:** Necromancer, Battle-mage, Alchemist, Doomcaller. Each has a class weapon, six powers, an armour set, a signature and a wonder. All 8 perks a class sees, the altar, the menus and the armour are approved.
- **Installed in his game now:** plugin build **dc7a801** (Dec 25, 7:12 PM: the wand, Voice of the Mountain, the cloak, the harness, the books and altar pages, the five egg faults) and all 83 of its new meshes and textures, each checked against the repo. The plugin before it is in `D:\un_tmp\backup_cloak_dec25`.
- **Not seen in the game yet:** nearly everything since Dec 23. That is his rule: one complete test at the end (section 5).
- **Release target:** about January 6, 2027.

## 1b. The newest direction (Dec 25, 7:35 PM): read this before anything below
- **He is thinking of making this its own game** (Unreal or Source, not decided; worked out in another thread). Until he decides: looks, movement and previews that carry over; **no new plugin code, no Skyrim-only fixes**. Skyrim's own meshes and textures (its dragon, its dead, its armour) can't go into a game of its own.
- **The Dragonborn Cloak becomes a subtle aura of light**, no cloth, nothing to clip. The cloth cloak is still what is installed. Preview: `tools/aura.py`, three ways, waiting on his pick.
- **Previews waiting on his Keep or change:** the wonders over the altar (`tools/wonderbuild.py`), the bone urn, six braziers and the Temper (`tools/eggsteps.py`), the dragon glider's look and flight (`tools/dragonskin.py`, `tools/dragonfly.py`; its `Flyer` is written to be moved into a game), the aura, the Pillar of Time as a carving of our own (`tools/timepillar.py`), the four wonders' shrines (`tools/shrines.py`).
- **Not started:** the bosses' moves, the three-second moment when a wonder is first taken, Begin Again's curses (his picks: end of `notes/decisions.md`, 6:23 PM). The bosses' bodies are Skyrim's, so they wait on his choice of game or mod.

## 2. Noah's latest answers (Dec 25, 1:34 PM): build these first
**Where these stand (Dec 25, 7:12 PM): all four approved and installed. Nothing here is left to build.**
- **A:** he said Keep (6:24 PM). The wand is fixed in the hand and the hand does the pointing (`9b422e9b`). Installed, not seen in the game.
- **B:** the nine casts are installed, not seen in the game. The old casting mods are still in his game: tell him before taking them out.
- **C:** installed, FSMP is moved to `Data\_to_delete\fsmp_dec25`. Not seen in the game.
- **D:** he said Keep. Both blasts are in at a true 5 m and 12 m (`9b422e9b`). Installed, not seen in the game.

| # | What | His words | Do |
|---|---|---|---|
| A | **The wand's cast** | "Casting looks good but the wand movement needs some refinement it looks like the wand doesn't move with the players hand when looking around or holding the cast" | **Redo, new clip, his Keep, then into the game** |
| B | **The other nine casts:** Fireball, Ice Lance, Chain Lightning, Arcane Missiles, Sunbeam, Void Rift, Overcharge, the summon, the poison on the blade | "Casting looks good" | **Approved.** Put them in the game exactly as the clips |
| C | **Our own cloth**, all four sets | "Yes the cloth physics are perfect" | **Approved.** Wake it, retire FSMP |
| D | **Voice of the Mountain's heavy** | "The yell blast is good" | Use the approved yell blast |

### A. The wand: the cause is found, the fix isn't started
The hand and the wand are turned separately, so the wand swivels inside the fist. It's the same mistake in two places:
- **The clip:** `pose()` inside `wand()` in `tools/casting.py` turns the wand toward the target by itself. The hand's own pose is far off: while the cast is held, the wand in the hand would point about **95 degrees** away from the target in first person and about **123 degrees** in third. The swivel hid that.
- **The game:** `src/WonderProps.inl`, about lines 143 to 185 (the Catalyst Wand's aim), does the same, eased 9 a second. That is the lag he sees when he looks around. Check the Carian Wand and the Wandering Star for it too.

What to build:
1. **The wand fixed in the hand.** One constant grip for the whole cast, never turned on its own. Take out both swivels.
2. **The hand and forearm do the pointing.** New hold keys for `wand` in `MOVES` (`tools/castmove.py`), so the wand lies toward the target with the wrist inside `BEND`, `LEAN` and `ROLL`. A pointing grip, not a fist held upright.
3. **Looking around:** hand, sleeve and wand turn with the view as one piece. If there is any lag, all of it lags together. The beam leaves the tip along the wand.
4. **The new clip must show it:** hold the beam about 3 seconds while the view turns left, right and up, first person, then the side view. The last clip never turned the camera, so it couldn't show this. In the preview, turn `H.W`, `H.M` and `H.G` about the eye together with the camera.
5. Look at the grip up close from both sides before sending: fingers round the handle, nothing through it.

### B. The nine approved casts into the game
Bake them from `castmove.py` the way `tools/throwcast.py bake` writes `src/ThrowAnims.h`, and play them with `PoseClip` (`src/Gun.cpp`, about line 2023). Both hands, both views, and two-handed for Overcharge and the summon. The clip's gather plays while the spell charges and holds; the release lands on Skyrim's own spell-fire event (`MRh_SpellFire_Event`, `MLh_SpellFire_Event`). `PoseClip` knows only an "open" hand for fingers: the casts need each finger's own turn. Then Goetia, Dynamic Random Spell Idle and the Sigma first-person sets stop being needed: tell Noah before taking them out.

### C. The cloth
`src/ClothWear.cpp` sleeps while `hdtsmp64.dll` is loaded, and `Classes::ClothCloak` (`src/Classes.cpp`, about line 6365) hangs the FSMP meshes when it is. Make ours the only one, move FSMP out of his game (move, never delete), drop it from `notes/requirements.md`. First check whether any other mod of his uses FSMP.

### D. Voice of the Mountain
Its heavy (`src/Tablet.cpp`, `fushammer`) uses the old `shoutarea` blast. The approved one is `DoomYell` (`src/DoomFx.inl`, about line 227). FUS is a 5 m cone, the charged FUS RO DAH 12 m: the blast must be the size of what it hurts, so the charged one needs a bigger blast. **Preview that size before it goes in.**

## 3. What happened Dec 24 and 25
| Thing | State |
|---|---|
| Class picker, setup cards, Codex, altar menu in the altar's stone | approved, installed |
| 8 trials, three a city; 8 perks a class sees; the rune crush | approved, installed |
| All class weapons, wonders, Alduin's Bane, Tablet and Dragon Priest weapons remade | approved, installed |
| The sickle's twelve abilities, one light and one heavy per poison | approved, installed |
| Doomcaller: Grasping Dead, Black Tide, real yells with a torn front of air | approved, installed |
| Real throwing animations: Spectral Javelin, Azura's Fallen Star, Hagraven's Fetish | approved, installed |
| Every ability's hurt area matched to what is drawn (`notes/areas_dec24.md`) | done, installed |
| Ten Tablet and Dragon Priest heavies and the Bone Burst remade (`src/HeavyFx.inl`) | approved, installed |
| **Killing blows cut enemies apart**, or crush, shatter, burst or melt them, by weapon. 50% chance, 80% with heavy weapons. Every night enemy. Setting: Gameplay, "Dismemberment" (`src/Sever.cpp`) | look approved, installed |
| Our own cloth for capes and robes (`src/ClothWear.cpp`) | **approved Dec 25**; the only one now, FSMP is out of the game (2C) |
| Our own casting animations, first and third person (`tools/castmove.py`) | all ten **approved Dec 25** and written into the plugin, not seen in the game (2A, 2B) |
| **Our own enemies: STOPPED** (Dec 25, 9:48 AM: "keep the current mod for our enemies"). The Risen, Ironbound, Bloated One, the woman and `notes/enemy_roster.md` are kept but not in the game. Don't continue them unless he asks | stopped |

Windcutter's heavy now hits only the width of its wind blades (it was a very wide cone), and the Keyhammer chains the six nearest. He has been told both.

## 4. What to do next, in order
1. **Section 2: A, B, C and D: done Dec 25**, waiting only for the final test.
2. **Item texts: done Dec 25**, installed Dec 25 as `build-658d3c2` with the nearer models (old files in `D:/un_tmp/backup_items_dec25`), not yet seen in the game. Every card says what the code does, and none is longer than 170 letters: the card holds four lines, and a longer one once hung the game. `tools/gen_esp.py` stops if a card is too long; a Tablet weapon's short `card` text is beside its `power` in `sheets/tablet.json`.
3. **Every item's own model: approved Dec 25, 6:24 PM, and made** (`tools/itembake.py` bakes the approved pictures into models, `items/`): the harness itself, six book covers, ten altar pages, the Dragonborn Cloak. **The cloak is real cloth over whatever is worn** (`tools/cloakgame.py`, `src/ClothFit.h`, `CapeTick` in `src/ClothWear.cpp`): cut to the armour as it is put on; its back can't fall through the body; with a weapon or spell out its front is thrown back behind the arms; what is drawn is lifted clear of the armour (`Sim::Clear`). Tested over bare skin, ebony and Daedric only in our own viewer; small spots of armour can still show for a moment in a hard crouched turn. A class set's own cloak hides while it is worn. Not seen in the game.
   **New, his words:** "I also want the dragon glider to be refined as well for its looks and hyper realistic movement animations through the air." Preview first.
4. **The four Easter eggs, the bosses, the High Hrothgar room, the Pillar of Time:** he wants each gone over again. Offer ideas, ask, preview. **Dec 25, 6:23 PM: he answered all 15 questions** (`notes/decisions.md`, last entry; the doc: https://claude.ai/artifact/KezZkc7wtqLfqc5Fnbfg36). The five small faults are fixed and installed, not seen in the game. Next, one section at a time, previews first: the eggs, then the bosses, the hall, the Pillar.
5. **The mods still to replace:** movement, combat and casting animations, weapon movesets, gliding. Targets and the full list: `notes/requirements.md`.
6. **The whole-mod pass:** 4K, 60 fps, sound quality and levels, "no stone unturned".
7. **One complete in-game test** (section 5), with the real buttons, as a new player.
8. **Noah's full playthrough,** then his fixes.
9. **Release** (section 9).
10. **The archer class,** pinned for the very last. Co-op also comes after single player.

## 5. The final test: never seen in the game
**Whole systems:** altar discovery, cursed and freed idles, the freeing; every tab of the altar menu, the class picker and the Codex (keyboard and controller, 16:9 and 16:10); the crush and all 20 perks (buy, give back, change class, die); all 8 trials, a city from start to finish, a trial carried over two nights; the portals from every side; an hour of nights with sound.

**Fighting:** the dismemberment on every enemy type, first of all the creature mods' (a mesh it can't read is left whole and logged as `sever:`); every remade weapon in first and third person and in the inventory; the twelve sickle abilities; the ten heavies and the Bone Burst; the three throws; the yells; Grasping Dead and Black Tide.

**Story:** the four Easter eggs and the main story quest since their pieces changed; the 12 lore shards; the Echo of Alduin; an old save.

**Known faults to look at**
- "green and purple" flicker in the distance (Noah, Dec 23). Cause not found.
- **All sound turning into one high tone** (Dec 16 and Dec 24). Never proven. Limits were added in `src/Audio.cpp`. If it returns, read the log's `audio: the last minute` line first.
- The game closed while a save loaded, Dec 23: Skyrim's encounter zone 0000001E had been overwritten. Not traced to the end.
- The Carian Wand tells a wrong class nothing (its message is switched off).
- Zombies set down again as "caught on something" around Riverwood.
- Ground cracks and stones on slopes; the three newer armour sets on a woman; the 5th summon from Pack Leader.

## 6. The code
C++23 SKSE plugin on CommonLibSSE-NG (`extern/`, a submodule), Dear ImGui for menus and HUD. It builds **only on GitHub's Windows runner**.

| File | What lives there |
|---|---|
| `src/CurseOfAlduin.h` | every function the files share. Look here first |
| `src/Director.cpp` | nights, waves, portals, bosses, health |
| `src/Classes.cpp` | classes, tiers, armour, hits, debuffs, card texts |
| `src/ClassMoves.inl`, `CoatMoves.inl`, `AlchSpells.inl`, `DestSpells.inl`, `NecroSummons.inl`, `DoomShouts.inl` | what each class's moves do |
| `src/DoomFx.inl`, `MageFx.inl`, `MageSpells.inl`, `NecroFx.inl`, `AcidFx.inl`, `CoatFx.inl`, `HeavyFx.inl`, `WeaponFx.cpp`, `WonderProps.inl` | how they look. `Begin`, `Piece`, `Show` in `DoomFx.inl` are the kit every new effect uses |
| `src/Gun.cpp` | the effect engine, projectiles, poses, Dragon Priest weapons. Includes most `.inl` files |
| `src/Tablet.cpp`, `Perks.cpp`, `PerkCrush.inl` | Tablet weapons, perks, the crush |
| `src/Sever.cpp`, `ClothWear.cpp`, `ClothSim.h` | cutting enemies apart, our cloth |
| `src/Curse.cpp`, `CurseTrials.inl`, `CurseMain.inl`, `Eggs.cpp`, `Echo.cpp` | altars, trials, main quest, eggs, story acts |
| `src/Shops.cpp`, `AltarShow.inl`, `Hud*.inl`, `Hud.cpp` | altar, menus, HUD |
| `src/Audio.cpp`, `Picks.cpp`, `Settings.cpp`, `Watchdog.cpp`, `DevTools.cpp` | sound, settings, crash log, test commands |

**How approved work is made:** `tools/voidlook.py`, `glpreview.py` (effects and clips), `heavies.py` with `heaviesreel.py`, `castmove.py` with `castscenes.py`, `sculpt.py` and `remake*.py` (weapons), `doomarmour.py`, `magearmour.py`, `necroarmour.py`, `alcharmour.py` (sets), `clothsets.py`, `altarshow.py`, `uitest/run.sh` (draws a menu without the game). `STILL=t1,t2` makes stills, `FULL=1` makes 1080p at 60.

## 7. Building, installing, testing
**Build:** push to `main` without `[skip ci]`. About 10 minutes later the release `build-<sha7>` holds the plugin. Read a failure with `gh run view <id> --log-failed`.

**Install, only with Skyrim closed.** Keep a copy of what you replace, then compare every file.

| Repo | Game `Data` |
|---|---|
| the release zip | `CurseOfAlduin.esp`, `SKSE\Plugins\CurseOfAlduin.dll` |
| `assets/fx/*` | `Data\*` |
| `assets/ui/*`, `assets/ui/perks/*.png` | `Data\Interface\CurseOfAlduin\` |
| `assets/fonts/*` | `Data\Interface\CurseOfAlduin\fonts\` |
| `assets/sound/v2/*` | `Data\Sound\fx\CurseOfAlduin\v2\` |
| `assets/music/*` | `Data\Music\CurseOfAlduin\` |

Is it open? Try opening `CurseOfAlduin.dll` for writing: if that is refused, the game is running.

| On his PC | Where |
|---|---|
| Game | `D:\SteamLibrary\steamapps\common\Skyrim Special Edition` |
| Logs, crash logs, commands | `C:\Users\noahg\Documents\My Games\Skyrim Special Edition\SKSE` |
| Load order | `C:\Users\noahg\AppData\Local\Skyrim Special Edition\Plugins.txt` |
| Work folder, old installs' backups (`backup_*`), filming scripts | `D:\un_tmp` |
| Mods taken out Dec 24, with "Put everything back.bat" | `D:\Skyrim mods to delete (Dec 24)` |
| Art nothing uses, set aside | `Data\_to_delete\unused_dec25` |

**Test commands** go in `CurseOfAlduin-cmd.txt` in that SKSE folder while the game runs: `shot <name>`, `rec <name> <secs>`, `kit <class> <tier>`, `spawn zombie 1`, `hour 21`, `god on`. All of them: top of `src/DevTools.cpp`. The scripts in `D:\un_tmp` were written for the old cloud setup and use `~/mnt/...` paths.

## 8. Moving to Claude Code
**The chat:** in the Claude desktop app, right-click this chat in the sidebar and pick **Move to Claude Code**. It is rolling out gradually, so it may not be there yet. Without it, start a new Code session in the project folder: these files hold what's needed.

**The project folder:** GitHub has the code, the documents and most of the art. What can't be public is in `D:\The Curse of Alduin - Handoff\backup`:

| Archive | Holds | Needed? |
|---|---|---|
| `1_kept_assets` | finished models and textures that aren't on GitHub | **yes** |
| `2_helper_programs` | the small Linux programs the art tools call, upscaler models | **yes, for art** |
| `3_working_files_01` to `14` | `build/`: pictures, sculpts, depth maps, movement data | to remake or change a model |
| `4_clips` | every clip sent to Noah | to match the approved looks |
| `5_outside_the_repo` | files the tools read from other places (some go in `/tmp`; if Linux clears it, delete `~/.coa_done_5_outside_the_repo` and run `SETUP.sh` again) | for some tools |

`SETUP.sh` in that folder does it all in WSL (Ubuntu 24.04): checks every piece, clones the repo to `D:\CurseOfAlduin\bo3-zombies-skyrim`, unpacks, links the old paths, and installs Python 3.13 and its packages. The art tools need Linux; the code, building and installing work from Windows.

**What is different there:** the old setup was a cloud computer reaching this PC through a bridge. Claude Code works on the PC directly, so copying is plain. Connect ElevenLabs again if it's wanted (sounds and pictures were made in the flow `Th77ZpjFEi4Ffo2idOKC`).

## 9. Release checklist
- [ ] Sections 2, 4 and 5 done, then Noah's playthrough and fixes
- [ ] Nexus page text and pictures; `README.md` checked once more
- [ ] Requirements and links (`notes/requirements.md`): links still missing for Mihail's zombie pack and High Fantasy pack; confirm the Bone Colossus file
- [ ] Rights: nobody else's models inside the zip without permission. Old downloaded models, Elemental Mastery effects and Epidemic Sound files are named in `notes/requirements.md`
- [ ] Credits, including 100STYLE and CMU for the casting movement if it ships
- [ ] Old records out of play stay for old saves, but none can be got in the game
- [ ] A clean Skyrim, only the required mods, a new character
- [ ] Tester's Kit and test commands off for players, or decide with Noah
