# The Curse of Alduin: the rules now

A Skyrim SE/AE mod by Noah Grove: Black Ops 3 style night rounds as Skyrim lore. Written Dec 25, 2026. This file holds only what is true **now**.

| Read | For |
|---|---|
| `HANDOFF.md` | where everything stands, what waits on Noah, what's next, how to build, install and test. **Read it first, every new session.** |
| `docs/MOD_BIBLE.md` | everything in the mod: story, classes, weapons, perks, trials, eggs, enemies, numbers. Made from the game's data: run `python3 tools/bible.py` after changing a sheet |
| `notes/decisions.md` | every decision he ever made, in his own words, by date (260 KB: **search it**, don't load it whole). Later dates win |
| `notes/` | playtests, requirements, sounds, prompts. `docs/history/` is **old**, history only |

When he makes a pick: add it with the date and his words to the end of `notes/decisions.md`, and change this file or `HANDOFF.md` if it changes a rule or the state. Never leave an outdated line standing in those two.

## Working with Noah
- **Ask, never assume.** "dont assume anything ask me as many questions as needed". Give multiple choice. Never invent a look, an ability or a new number and ship it unasked. Small sizes, speeds and brightness inside an approved look are yours; list them so he can overrule.
- **Preview first.** He sees a clip or picture and says Keep or what to change. Only then does it go in the game, and **the game must match the approved clip**: its numbers and timings come from the preview's own code.
- **Clips first, questions after**, in plain text. A question card sent along with a clip hides the clip from him.
- **Check every clip yourself** before he sees it: contact sheets, hands, sides, backs, first person and third.
- **One section at a time:** build it, send previews and decisions together, finish it, move on. Never a half-done item: log every point of a playtest in `notes/playtest_<date>.md`, one row each, his words and a status.
- **No in-game testing until everything is complete** (Dec 24: "you can instal whenver you need but dont test in game until everything is complete. then you can go through the entire mod one last time before release"). Installing is fine while Skyrim is **closed**. He often games on this PC: don't take over his screen.
- Plain words, short sentences, the answer first. Say what is done, installed, and not yet seen in the game. Never call something fixed that wasn't checked.

## Never
- Delete his files. Move them to a `_to_delete` folder. Leave the raw recordings in `SKSE\CurseOfAlduin-rec` alone.
- Print or commit a key, password or token (`Party.txt`, `D:\un_tmp\elevenlabs_key.txt`, his Melty token). **The GitHub repo is public.**
- Commit Skyrim's own files or another author's (they are git-ignored; keep it that way). They ship in the release zip only if they are Skyrim's own, edited.
- Spend money without asking. His ElevenLabs credits may be used freely, but they are **used up until about Jan 21**.
- Invite, post or send anything from his accounts. A blind Enter on the main menu once opened the co-op party.

## What every effect must be
- **Hyper realistic and 3D from every angle.** Solid bodies, real forked lightning, smoke carried by a flow, cracked ground, thrown stone, light on what is near. No flat cards, no blur, no colored balls. The one orb allowed is the calm orb of a spell held in the palm.
- **The standard:** the Arcane Serpents, Void Rift and Javelin burst, then the Doomcaller, "this is the direction I want to go".
- **Its shape comes from what it is**, and a weapon's effect follows the weapon's shape. Every weapon and spell has its own idea; never one effect recolored.
- **Punch, but never screen-filling.** The target is always visible. Screen shake is small. Nothing distracts while fighting.
- **The area hurt is the size of what is drawn.** Each element lays its own debuff with real numbers.
- **Its own sounds on every beat**, eased in and out, one theme, soft UI. All of it under Skyrim's volume sliders.
- 4K for the big pieces, 2K for the rest, 60 fps with slight motion blur. Class weapons and sets step up the same way: Base plain, Tier I its runes and cracks glow, Tier II mist and fine particles, Legendary its edges glow.
- **Hands and wrists never bend past what a real one can**; every movement smooth.
- **Models:** identical to his picture, sharp edges, textures never stretched on the sides, faces and skulls undistorted, nothing floating. Reference pictures are bare: plain background, no effects, front, side and back.
- **Every item** has its own model, centred over its card and big enough to see, with its stats and a true description.
- UI: one look, the altar's carved stone with the curse's green. Keyboard and controller both.

## Where the mod is going
- Quality like Nolvus, small. It feels like a DLC. "the best Zombies mod for Skyrim of all time a complete overhaul experience".
- **Requirements cut to:** SKSE64, Address Library, Experience, Inventory Interface Information Injector, Open Animation Replacer, SkyUI, plus the creature mods he chose to keep on Dec 25. Everything else is made by us, and each mod goes once ours replaces it.
- Single player first, co-op after. Release target about **Jan 6, 2027**. The archer class is pinned for the very last.

## Code rules that cost hours
- `src/Generated.h`, `src/Codex.h`, `data/CurseOfAlduin.esp` and `data/form_ids.json` are **generated**. Edit `sheets/*.json`, run `python3 tools/gen.py` **and** `python3 tools/gen_esp.py`, commit the outputs.
- **Never rename internal ids** (saves depend on them): `summoner` = Necromancer, `destruction` = Battle-mage, `alchemist`/`ranger` = Alchemist, `spellsword`/`madness` = Doomcaller, `touch_flame`..`touch_gale` = the six shouts.
- `far`, `near`, `IN`, `OUT` are Windows macros. Never use them as names.
- A mesh part holds at most 65,535 vertices or triangles and 80 bones (`tools/modelconv/meshaudit`, `tools/bonecheck.py`).
- Glow maps need Own_Emit (`ownemit`). A glow is multiplied by the paint under it. Black never shows on additive effects.
- Particle systems live in the model's own space with their controllers' phase zeroed (`psysgraft` does both); held ones must be started and always drawn.
- Loose files copied while the game runs aren't seen until it restarts.
- First-person arms have their own field of view: use `Gun::ViewmodelToWorld`, and check armour and hands in first person too.
- Check numbers are finite before giving them to sound or effects.

## Commits and builds
- `git -c commit.gpgsign=false commit`. `[skip ci]` for docs, tools and art. A push without it builds the plugin on GitHub (about 10 min) as release `build-<sha7>`; `[full]` builds the whole mod.
