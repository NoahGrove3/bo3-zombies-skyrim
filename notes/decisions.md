# Every decision Noah made, in his own words, by date

This was `CLAUDE.md` until Dec 25, 2026, moved here **word for word**. It is the history: **where two entries disagree, the later date wins**, and `CLAUDE.md` (the rules now) and `HANDOFF.md` (where things stand) win over both.
Search it before touching anything ("why is it like this?"). Record new picks at the end, with the date and his words. Older things named here (flasks, touch spells, the Spellsword, the scythe wonder, the workshop, twelve trials, our own enemies) are gone or stopped.

---

# The Curse of Alduin: build rules and quality standards

This is Noah's standing context sheet. Read it before any change or new build, and follow
it without being reminded. When he adds a rule, it goes here, in the same words he used
where possible. The workshop's Rules tab shows this same sheet.

## 1. Every effect (spells, abilities, weapon looks, impacts, trials, auras)

Latest: Dec 6-7, 2026 ("I keep having to repeat myself").

- **Hyper realistic.** It should look like Skyrim with modern-level visuals. Build it from
  Skyrim's own full-resolution effect textures and models (or our own made to the same
  standard). Never blurry, low resolution, or flat-shaded.
- **The standard (Dec 21, 23:20):** the Battle-mage's Arcane serpents, Void Rift and Javelin hit (tools/voidlook.py) - "this is the direction I want to go" for
  all weapons and spells: 3D bodies, never paper thin; realistic; hits with a punch; its own sounds.
- **Small particle effects.** Use fine sparks, embers, snow, frost crystals, arcs, motes and
  wisps. Never colored orbs or glowing balls, and never flat cards that read as stickers.
- **Its shape comes from what it is.** Shape the effect to what makes most sense for the
  element or for the ability's description. Lightning has real lightning bolts and sparks
  with blue particles. Fire has real flame. Frost has ice crystals and rime. And so on.
- **A weapon's effect takes the weapon's shape.** It runs along the edges and form of the
  model itself. The scythe's shadowflame engulfs the whole blade (Dec 10, 20:35). It isn't a
  row of separate tiny flames sitting on top of the blade, and it isn't a sheet hung beside it.
  Quarterstaff effects go only on its two heads, not the handle. Effects come to a point
  in the weapon's shape, with no hard cut-offs.
- **No layered duplicates.** Each effect appears once. Never stack the same effect two or
  three times to make it look bigger.
- **Never screen-filling.** The target and what's happening must always be visible. No
  white-outs, no haze over the view, and no blast bigger than the area it hits.
- **Every weapon and spell gets its own effect.** Build it from that weapon's description
  and model. Never recycle one effect in a new color.
- **Effects do damage that matches them.** Each element applies its own debuff with real
  numbers. For example, Shadowflame applies the Shadowflame debuff: it burns for 2 s and
  does 2x the damage of the normal fire debuff. Frost slows, shock arcs, and so on. Every
  effect's numbers are listed in the workshop.
- **Ours replaces mods.** Where an effect or model comes from another mod, ours replaces it.
  It must match or beat the original's quality.

## 2. Previews: the workshop's Spells & Abilities tab

- Film every effect in the game. A preview counts only as footage from the game.
- **Two views for each one:** one close up in first person (Dec 9, his pick), where the effect fills the frame (the weapon's
  blade or the spell's hand), and one far away in third person, showing the whole move, the target and
  the result.
- The setting: a flat open area in daylight, grass hidden, and one zombie in front of you.
  Nothing blocks the view. The camera is third person (close behind the shoulder for the
  far view).
- Your character really performs the move: a real swing, a real cast, a real heavy.
  Never a block, never a pose. Each clip shows the move it's named for. Two clips must
  never show the same thing.
- **Film category by category, in order:** weapon looks, then class weapon moves (each
  class: light, heavy, special), then relics, Tablet weapons, wonders, flasks, spells
  (by class and ladder) and casting animations. Never in random order.
- **Test as the player (Dec 11, 18:26):** "When you're testing be thorough and put yourself in the players shoes so nothing looks or
  feels broken when it's released" - use the real buttons and the real flow (equip, draw, hold, let go, aim, run out of magicka), never
  only a dev shortcut, and check how it looks and feels, not just that it fires.
- **One shot, first person (Dec 11, 18:45):** "to make things quicker you can just film in first person one good shot of each thing you
  need to show me" - this replaces the close-and-far pair: one good first-person clip per thing.
- Check every clip myself before it goes into the workshop. Watch the frames and mark
  anything that breaks these rules as "to redo". Never present a clip that breaks them.
- Each clip gets Keep / Redo and a note box. Noah's notes are the next build's work.

## 3. Asking and deciding

- Ask multiple-choice questions. Never assume, and never decide for him. Ask as many
  questions as needed.
- **Speed without losing quality (Dec 9, his picks, "You've been at this one step for a long time now"):**
  - **I check it in game first:** before anything reaches him, I look at it in his game myself (hand, bottle, blade, close up)
    and fix whatever breaks these rules. He only sees what already passes.
  - **One candidate, not 2-3:** I build my best version from his words and show it; he says Keep or what to change.
  - **Small calls are mine:** sizes, speeds, brightness and the like, inside these rules - listed in the workshop for him to
    overrule. Anything new is still asked first.
  - **Whole batches:** all of a set (e.g. all six flasks, every tier) in one build and one test round, reviewed together.
- When an effect has no match in a mod or in vanilla Skyrim, ask first.
- **Never assume a look (Dec 16, 22:37):** "For any model or visual effect don't assume anything always ask me I can make you a
  reference for what I want or what would look good if you write me a prompt for those items" - every new model or effect: ask him
  first and give him an ElevenLabs prompt for its reference picture; no placeholder looks chosen by me (not even "small calls").
- Ask about every new change before it's built.

- **Usage (Dec 17, 13:15, replaces Dec 13's "work lean"):** "You also don't have to worry about my usage because I have the max plan now" -
  keep going through the work without stopping early to save usage (still one build per round of fixes).

## 4. The workshop (one permanent artifact)

- **Retired (Dec 16, 20:41):** "that workshop is very out of date but I think we are close enough to not need the workshop anymore" - no
  more workshop updates; status lives in notes/ and the chat. (The rules below stay for the record.)

https://claude.ai/code/artifact/YJ7GLd5KjbFKjMisq7ijUC

- Keep every tab current with every build, so nothing old is left over. Whatever it shows
  as confirmed must match what's in the game. Keep the Systems tab accurate: what's
  being built, and his ideas still to do.
- His picks are recorded in DECIDED (History > Decisions you've made). His notes are
  cleared from their boxes once built and kept in the build history with what was done.
- It holds an in-game test list grouped by category, a progress-to-Nexus tab and a
  "mod now" tab listing everything the mod includes.
- His steps for when he's away go on the To-Do tab.

## 5. Builds, his PC and his files

- **Speed (Dec 8, his picks):** a push builds only the plugin (quick, ~6 min); the full mod zip only with `[full]` in the
  commit or a hand-started build. Gather every fix from one test round into one build. After a test round, ask all his
  questions at once. Film each move with one command (`filmmove.sh`).
- Commit and push everything. Commit messages end with the attribution lines from the
  session's reminder. Doc-only commits get `[skip ci]`.
- Install only with the game closed. Close the game at the end of a session and tell him.
- Never delete his files. Move them to a `_to_delete` folder. (Raw video frames in
  SKSE\CurseOfAlduin-rec are the exception: he allowed deleting those once they're made
  into clips.)
- Never print or commit Party.txt or any key, token or password. The ElevenLabs key file
  is D:\un_tmp\elevenlabs_key.txt; never print it.
- Ask before anything that costs money.
- Don't commit other authors' assets. Name the game's own paths, or link to them.
- Never invite anyone, post, or send anything from his accounts. If the game opens a
  Steam invite or the co-op party by mistake, close it.

## 6. Quality bar and the mod's direction

- As high quality as Nolvus, just not as large. It feels like a DLC with a night-time
  game mode for a normal playthrough.
- As few other mods required as possible. Only very hard-to-replace mods stay required.
- Textures are 4K for the wonders and Alduin's Bane and 2K for the rest. Effects run at a
  smooth 30 fps or better.
- The whole UI uses one font (Philosopher) in the Ember Tally look. It must be playable
  on both keyboard/mouse and controller, switching automatically.
- Night enemies arrive in red beams of light from the sky and give no XP.
- Art direction (Dec 1): living motion and 4K creature-level detail. A calm idle that
  flares in fights. Like BO3 Zombies.
- **Weapon models (Dec 7): "The models you made need to look 99% identical to the
  references I gave you."** Every small detail in the reference goes on the model, every
  piece attached (nothing floating or clipping), sharp edges that read as one clean edge,
  and high-detail textures (never smooth or blocky). Made from his picture as one piece
  on its outline (Dec 8, section 8; Hunyuan3D-2 is dropped), approved from a turntable. Because the pictures are
  other people's art, the released models keep the reference's look with small changes so
  the design is ours (his pick).
- **Identical to his pictures (Dec 13, 01:52):** "For the models I give you I want you to make it identical to the photo
  references without losing any quality or small details! Mirror the front with the back and blend the sides so it looks
  right." Every model from his picture: the picture's full detail at full resolution on the front, the same mirrored on the
  back, and the sides (the thickness between them) blended from the two faces so no seam or stretched band shows.

## 7. Filming tools (for me)

- `D:\un_tmp\filmmove.sh <class> <tier> <light|heavy|special>`: one class weapon move, close and far, real swings
  (the right mouse button is the right hand: `hold 1`, never `hold 0`, for the class weapon). `pull`, `specialready`.
- On the PC: `D:\un_tmp\filmsetup.sh` (open meadow west of Whiterun, grass off, midday,
  HUD off, third person), `film.sh <name> <secs> "<actions>"`, `shoot.sh`, clips into
  `D:\un_tmp\clips`.
- Dev commands: `filmspot`, `filmcam <dist> <side> <up> <ahead> [lookUp]`, `pov 1|3`,
  `rec`, `spawn`, `face`, `kit <class> <tier>`, `equip`, `hold`, `wondergive`.
- `clearbodies` (Dec 9) takes the dead away between clips; `PULLD=350 filmmove.sh ...` sets the zombie farther off (projectiles).
  Three crashes (Dec 8-9) came from ragdoll penetration on zombies pulled close together while being knocked/killed - keep pulled
  zombies spread apart.
- `D:\un_tmp\filmspell.sh <spell id> <tap|hold> <name> [tier] [dual]` (Dec 10): one of the Alchemist's spells in the right hand (the
  sickle in the left), close and far. Spell ids FE034642 Nightshade, 645 Fire Salts, 648 Frost Salts, 64B Void Salts, 64E Deathbell, 651
  Vampire Dust. `hold 1` casts the right hand, `hold 0` the left. Four filming crashes (Dec 8-10) were in the zombies' combat AI moments
  after a `pull`: pull now ends the fight before the move and starts it again after (b17fa85). load.sh never presses Enter blind (a lost
  `mainlist 0` once opened the co-op party): it checks "main list 0 pressed" and only confirms the Continue box once it's shown.
- Never use `despawn` while filming (it crashed the game on Dec 6). Never use `mainlist`
  to pick from the main menu without checking the list first (it opened the co-op party
  and a Steam invite on Dec 6).

## 8. His references

- Before building or remaking an effect, check his reference images and notes for it.
  They're in Weapons & Effects > Effect references and on each Spells & Abilities card,
  in the workshop database collection `refs`, keyed by the effect's id. Build from the
  reference, under these rules.
- The order of work (Dec 7): wait until he has given all the reference images, then for each
  category build the effects from his references, test them in the game, then film them
  (close up and far). Never film before the references are in.
- **One class at a time (Dec 7):** "Let's go through every class completely before we move on to the next one." The
  Alchemist first: the scythe, then every tier of the scythe, then everything else in the class (the flasks, its wonder).
- **The Alchemist's weapon (Dec 7):** the Shadowflame Scythe is dropped ("it doesn't really match the class's color, and it
  doesn't really make sense with the Alchemist class"). His picks: the **Herbalist's Sickle**, one-handed (the other hand
  free for flasks), green-glass edge dripping **acid** (armor melts, damage over time grows each hit). New moves: light,
  quick hooking slashes that stack acid; heavy, a reaping spin that splashes acid round you; special, every 25 kills your
  next hits melt the dead outright. He sends the reference picture for the model.
- **Tiers (Dec 7):** "remove ascendant upgrade tiers so it's only base-3, three being legendary max level." Base, Tier I,
  Tier II, Legendary. The Ascends are removed entirely (his pick): no Ascend upgrade, no Ascend bonuses.
- **The sickle's acid look (Dec 7):** his pick: **C vapor**, "Smaller at Legendary", and "Make the effect more in the shape
  of the blade with particle effects and green acid mist coming off of it". Base has none; it grows from Tier I to Legendary.
- **The sickle's moves (Dec 8):** acid debuff a fast burn (2 s, renewed per hit, no stacks); Light at Tier I, Heavy at Tier II,
  Special at Legendary; the spin a 4 m ring (50% of a zombie's health); Melt: every 25 kills the next 5 hits melt the dead (a boss
  takes 2 zombies' worth). One spin per heavy. No class weapon has an ultimate any more.
- **The sickle, second pass (Dec 8, after seeing it in game):** the move effects "look cheap or flat", are the "wrong idea for
  acid", and "I don't like the big splash droplet effect": his pick **Sizzle on the zombie** (the struck hisses and smokes, eating
  in; no splash). The blade look: **Liquid acid coating** (a wet green film on the edge, drops gathering at the tip and falling)
  in place of the vapor. The skulls on the model "look distorted ... make sure the rest of the weapon model is just as high
  quality" as the blade, like the reference: his pick **Both** - regenerate the head close up with Hunyuan3D-2, then sharper
  detail maps on top.
- **New strategy (Dec 8, his picks):** "The sickle model still looks distorted and the weapon effects dont look right I think we need
  a new strategy that can make what I want quicker and higher quality. We've been working on this one weapon for 2 days now."
  Models: **Build from Skyrim parts** (assembled from the game's own high-quality meshes, reshaped and retextured; no more
  Hunyuan3D-2). Effects: **On the blade itself** (an animated material on the blade's own surface, plus Skyrim's real particle
  emitters for drips and mist; never a separate shape hung beside it). Approval: **Turntable first** (a spinning close-up render
  next to his reference; nothing goes into the game until he says it matches). The sickle is redone this way first.
- **Sickle direction (Dec 8, after two parts turntables):** ready-made parts were the "Wrong direction"; he wants it "Darker, near
  black" and "Make the blade part of the sickle blend better with the handle and head of the sickle just like how the reference
  looks". His pick: **Reference outline, Skyrim metal** - one continuous piece cut on the reference's exact outline, clean sharp
  edges, covered in Skyrim's own black metal and green glass, real Skyrim skulls set in (tools/outlineweapon.py).
- **Sickle approved, then in game (Dec 8):** the outline model "Looks very well done" (approved from its turntable). In game: "The
  models textures look stretched in between the faces of each side of the model. And the dripping effect on the weapon tip doesn't
  look right so let's remake the weapon effect visual for each tier on the sickle make it easy to use Skyrims effects so it doesn't
  get messed up again. The same process we're refining for making weapon models and effects will be how we make the rest of them.
  Also remove the enemy dismembering effect because it doesn't look the way I'd hoped it would." His picks: dismembering - **All of
  it** (limbs, bodies, head bursts); the drip - **Remove the drip**; the blade effect - candidates filmed from Skyrim's own effects
  only (**Enchantment glow, green**, **Poison mist particles**, **Glow plus mist**), he picks from the clips.
- **The weapon process from here (Dec 8):** every class weapon is made the sickle's way: the model cut on his reference's outline
  (tools/outlineweapon.py), approved from a turntable, then its effect from Skyrim's own effects laid on the blade's shape.
- **All weapons, his way (Dec 8):** "If you could make all the weapon models with just as high quality as we made the sickle and make
  their weapon animations incredibly good quality, just have me approve or deny them with a notes tab in the workshop. That way you
  could just build all of them and install them in my game, and then I can test play them." So: build every weapon the sickle's way,
  install it, and he approves or denies with notes in the workshop (this replaces waiting on a turntable before installing).
  "Animations": his pick **Both** (the effects' motion and the character's swing and attack moves). His references are artwork; each
  is cleaned to a flat side view on his PC first - his pick **After Rocket League** (never while he is playing).
- **Spell mods removed (Dec 8):** "uninstall and delete the spell and spell casting mods we have installed so its not confusing for
  what we are making" - his pick **All of them now**. Moved to Data\_to_delete\spellmods_dec8 (his to delete). Our own spells replace
  the borrowed ones; never build on those mods again.
- **The sickle's tiers and abilities from Skyrim's effects (Dec 8):** the outline model "looks good". "I want to do the [sickle]
  weapon effects for each tier. And the [sickle's] abilities." His picks: tiers - **A new layer each tier** (Tier I the green
  enchantment glow, Tier II adds the poison mist, Legendary adds a brighter pulse; Base none); the abilities' acid on a struck
  zombie - **Skyrim's poison hit** (the game's own green poison effect with wisps, no sizzle art of ours). He sees clips before
  anything is called final.
- **Weapon looks are pictures, moves are clips (Dec 8):** "For the weapon looks, don't use clips for those ... Make the weapon look
  for each tier a close-up picture of it or screenshot from both sides of it. You can use FreeCam and set yourself up for that. For
  the weapon's moves and abilities, use clips for those." (The clips showed the sickle at the hip during swings - the drawn-at-the-hip
  bug, fixed in src/Gun.cpp HandWatch.) The Legendary pulse "is going a little past the tip of the model so it leaves a point
  detached please fix this" - the pulse is now the blade's own glow map, not a second shader.
- **The sickle's moves, third pass (Dec 8):** "I'm not seeing any magical effects other than the magical effects that are on the
  enemy's body. I want this to have acid slashes as a projectile for the light attack at tier 2. And then the heavy will be the area
  slashes within 8 meters of the player." His picks: Tier I keeps **Hooking Slash**; the Tier II light's acid slash **pierces a line**
  (10 m, a quarter of a zombie's health to each, the acid burn); the 8 m area slashes **replace the spin, at Legendary** (Acid Storm:
  8 slashes out all round, half a zombie's health each; Melt stays); the slash's look - film **all three** candidates for his pick:
  green crescent arcs (tools/acidslash.py acid_crescent), Skyrim's Dragonborn poison spider spit, glowing cut lines (acid_cut)
  - dev `acidslash 0|1|2`.
- **The slashes, made new (Dec 8, 23:17):** "for the weapon slashes don't use our old ones you made. I want you to make new hyper
  realistic magical slashes that come from the blade at the same angle the blade is being swung and have a particle effect trail as
  they travel and disappear fading away after 10m make the flashes kind of fast moving through the air so it looks like it has some
  power". So: the three candidates above are dropped (and arcfx's crescents never reused for these); each slash leaves the blade at
  the swing's own angle, flies fast, sheds a particle trail, and fades out by 10 m.
- **Sickle tier looks final (Dec 9):** after the pictures of each tier: "Good work finalize the sickle weapon effect for the tiers and
  start on the moveset and abilites now send me clips of them for me to approve". The tier looks (blade shells: glow, + mist, + pulse)
  are kept as they are.
- **Hooking Slash kept; filming views (Dec 9):** "Great work the hooking slash looks good now time to work on the rest of the moves for
  the alchemist sickle. Can you make the close up version in first person and the far shot in 3rd person?" So from here every move's
  close clip is filmed in first person and its far clip in third person.
- **Acid Storm removed (Dec 9):** after it crashed the game while filmed: "Remove the acid storm so it's just the light attack acid
  effect from tier 1 then the slash at tier 2 and tier 3 will be the special". So the sickle: Tier I Hooking Slash (the acid on a
  light hit), Tier II Acid Slash (the light's flying slash), Legendary Melt (the special). Its heavy is a plain heavy blow.
- **The sickle's moves final (Dec 9):** from the clips: Acid Slash **A thin, Keep** (acid_slash_edge; acidslash 0 is the game's
  default), Melt **Keep**. The Herbalist's Sickle is done: model, tier looks, Hooking Slash, Acid Slash, Melt.
- **The slash's trail (Dec 9):** "Remake the trail effect on the slash to look more realistic instead of leaving green dots behind
  it" - his picks **Streak ribbon**, **Short (~0.3 s)**: one unbroken streak of the cut's curve swept along its path (overlapping
  half-lengths, src/Gun.cpp GrowTurned), fading out over 0.3 s; the glint cards are gone. From the clips: **Keep**.
- **The flasks, all new (Dec 8):** "Since the sickle is acid/posion I want to replace the poison flask and the void flask", then "I
  want new ideas for all of the flasks not just those 2". His six (Black Soul Gem dropped): **Dragonfire Flask** (a pool of
  dragon's-breath flame rolling across the ground a few seconds), **Stormcaller Flask** (a storm cloud dropping real lightning bolts
  on the dead below for 4 s), **Gravewell** (a small dark rift sucks the dead in and crushes them, like the Gersh Device),
  **Draugr's Breath** (ancient tomb frost: the dead freeze solid, the next hit shatters them), **Aetherium Shard** (Dwemer Aetherium
  shards orbit where it landed, slicing all who walk through), **Thu'um Flask** (shatters with Unrelenting Force, hurling every
  zombie back). They replace Fire, Frost, Shock, Acid, Holy Water and Voidglass. Built after the sickle, in the class order (ask
  their numbers and looks first).
- **The flasks, how they work (Dec 9, his picks, "let's do the flasks now"):** throwing - **Own cooldowns**, "remove the trajectory
  when aiming it so it's the one throwing way" = **Quick throw only** (one press throws it straight where you look; no aim mode, no
  arc, no landing circle); recharge **Short (5-10 s)** each (Gravewell and Thu'um 10 s), **a bit shorter each tier** (~10% a tier,
  ~30% at Legendary); strength **Crowd control** (less raw damage, the effect does the work); tiers **Both** (bigger and stronger each
  tier, plus a new layer at Legendary); lasting ones (Dragonfire pool, Stormcaller cloud, Aetherium shards, Gravewell rift) **3-4 s**;
  unlock order **as listed**: Dragonfire (free), Stormcaller (2nd city), Draugr's Breath (4th), Aetherium Shard (6th), Gravewell
  (8th), Thu'um (9th). Legendary layers: Dragonfire **Spreading fire** (a burning zombie lights others it touches); Stormcaller **Final
  strike** (one huge bolt at the end stuns all under it); Gravewell **Implodes** (a heavy hit on all still in it at the end);
  Draugr's Breath frozen **2 s**, **chain shatter** (a shattering's ice shards shatter the frozen next to it); Aetherium **Shards fly
  out** (at the end each shard pierces a line); Thu'um **Second shout** (a stronger push 1 s after). Looks: 2-3 candidates each from
  Skyrim's own effects, **all six filmed together** for his picks.
- **The flask bottles (Dec 9):** "Make sure to update the flask models with their new abilities and looks as well as make sure the
  flasks look good in the players hand when holding it." His picks: made from **Skyrim's own vessels** (the game's potion bottles,
  urns and Dwemer pieces, reshaped and retextured); the themes as written - Dragonfire dragon-bone-banded glass with glowing ember
  liquid; Stormcaller clear glass with a tiny storm cloud flickering inside; Draugr's Breath a frosted Nordic burial-urn flask with
  blue mist; Aetherium a Dwemer brass cage round a glowing Aetherium crystal; Gravewell black glass with a slow swirling void;
  Thu'um a stone-grey vial carved with dragon-language runes. "Make sure the model for them fits in the player's hand and you can
  actually see it visibly in the player's hand and during the throwing animation, as well as the projectile through the air. Maybe
  make the potion spin in the air to give it some realism. I would also like to give the potions a visual effect based on their
  upgraded tier." Held **cupped in the palm**; size **Larger, game-readable** (about 1.5x a real bottle, like BO3's Monkey Bomb);
  tier looks **a new layer each tier** (Base plain, Tier I the liquid glows, Tier II element wisps off the neck, Legendary a brighter
  pulse plus fine sparks); in flight **the tier look on the spinning bottle plus a short element trail from Tier II**; approval
  **Both** (turntables first, and the bottles in the effect clips).
- **The flask bottles, turntable round 1 (Dec 9):** all six approved, but "they should all be flask bottles": Draugr's Breath
  **frosted glass** (frost-crusted glass, blue tomb mist inside, a Nordic knot-work band), Aetherium **Dwemer-fitted** (glass with a
  Dwemer brass neck, base and straps, a glowing Aetherium crystal floating inside), Thu'um **rune-etched** (smoky grey glass etched
  with glowing dragon-script, pale shout-wind inside). Tiers: "Stronger difference" - **Both** (bigger layers each step: Tier I the
  inside glows bright; Tier II plus strong wisps and a glow on the glass; Legendary plus a big element aura and many sparks - and the
  glow hotter and brighter in colour each tier).
- **The flask bottles' quality (Dec 9, 13:59):** "Each of the bottles in game look hyper realistic with 4K textures, viewable from any
  angle without it looking distorted, and make the particle effects and visual effects of the flasks hyper realistic, no blurry lights
  or anything." So: every bottle texture 4K and our own (even-scaled UVs with no seam stretching), and their tier effects crisp
  particles and sharp patterns - no soft glow blobs.
- **The flask bottles, round 2 (Dec 9):** "Change first": shapes, colours/materials, inside effects, tier layers - and "Make our own
  custom flasks". His picks: **I design, you pick** (2-3 original designs per flask, modelled from scratch, he picks from turntables);
  style **Mix of both** (Skyrim materials with BO3-style bold shapes and glowing cores). The round-2 bottles (Skyrim potion shapes) are
  not approved; nothing goes in game until he picks.
- **The flask bottles, round 3 (Dec 9):** the custom designs were rejected ("Honestly I liked our original flask design more"): his picks
  **The old round flasks** (tools/flasks.py flask_mesh: the round belly, long neck, cork, a rag or wire coil) keeping **New 4K textures,
  New tier layers, Each flask's own colour**. Then: "For the bottle effects, can you make them in the actual bottle where the liquid is?
  The swirling liquid? Make the liquid glow. And make the outline of the bottle where the liquid is coming from glow ... Keep the
  elemental cork at the top of the bottle, and make the flask handle longer. So that players can actually see the bottom of the bottle
  when it's in hand in first person." His picks: the top **Both** (the cork lit, its wisps rising); **Drop the aura** (Legendary = the
  brightest liquid and glass glow plus a few fine sparks); **Liquid in all six** (each flask's inside - cloud, crystal, void, mist,
  runes - floating in its own swirling liquid); the neck **1.25x longer** (tools/flaskvessels.py build_round).
  From its turntable: "Change first" - the swirl **Near side only**, Legendary **Keep each colour** (as bright, never white), and "The
  cork elemental effect is doubled make it only 1 and make the neck part of the flask all have the metal coil instead of the cloth"
  (one wisp off the cork, Dragonfire's its burning wick; every neck wire-coiled - iron, the Aetherium's brass).
  Approved from the 3b turntable ("Approve, put in game"), then: "I have 40,000 more credits to use on 11 Labs ... Write me a [prompt] to
  use for our Flask designs, all 6 of them. I want to see what 11 Labs comes up with, and if you could use that for the model." His
  picks: **I'll run them myself** (he runs the six prompts and sends the pictures he likes), **Wait for pictures** (the approved bottles
  are held from install until he has seen them), and for the other classes' weapons **Yes, when we get there** (ElevenLabs concept
  pictures as references, per class; he picks, I build from it). ElevenLabs makes pictures, not 3D models: a picture is a reference.
- **The flask bottles from his ElevenLabs pictures (Dec 9, 15:34):** "When using these references, I need you to make the flasks in-game
  99% identical to the ones that I'm giving you." His picks: Dragonfire **the wire loop** picture, Stormcaller **one spiral**, Aetherium
  **the foot ring**, Gravewell **the wire over the belly**, Thu'um **the dragon plate**, Draugr's Breath its one picture with **the
  gravestones kept** in the mist; the neck **as in the pictures**; the tiers **picture = Legendary** (Base dimmer, the glow growing each
  tier up to the picture). Held: "instead of holding the flask head with the player's hand, it should hold it in the player's palm with
  the fingers wrapping around the bottom of the flask. So the player's palm should be facing up while holding it." The pictures are in
  references/flasks/ (his own ElevenLabs art). He also asked for an ElevenLabs prompt for the sickle (to see what it makes).
- **The sickle from his ElevenLabs picture (Dec 9, 15:40):** "Use this model for the sickle. Make it 99% identical. including all the
  detail and engravings, the wear on the blade, and the skulls." (references/sickle_eleven.png, his own ElevenLabs art.) His picks: the
  acid drips **Yes, and falling** (the picture's glass drips modelled on the edge, a few slowly falling off); the tiers **Picture = Base**
  (Base glows green as pictured; the tiers add the mist and the pulse on top); order **Flasks first** (the six bottles' turntable, then
  the sickle).
- **The bottles from his pictures, turntable (Dec 9, 16:40):** tools/flaskref.py (each round part on the picture's outline, the liquid the
  picture itself wrapped round in thirds, the wires and plates modelled and painted out of the liquid). His picks: **Put in game, then
  screenshots**; the gravestones and crystal **Fine as is** (in the liquid, from the picture); "I'm playing rocket league right now so
  install then test later".
- **The sickle from his picture, built (Dec 9):** tools/outlineweapon.py 'sickle' now cuts the model on his ElevenLabs picture
  (upscaled 4x, turned handle-down, 52 units long, grip at the origin): its own colours at 4K, the engravings raised from the picture's
  light, the three skulls raised as domes, the hanging drops in the outline; five drip points where a green drop swells, lets go and
  falls (an 8-frame card); Base glows green as pictured (its glow map), Tier I adds the enchantment glow shell, Tier II the mist,
  Legendary the pulse (unchanged). The old Dec 8 picture's settings stay as 'sickle_dec8'. Installed with the flasks for his test.
- **After Rocket League (Dec 9, 17:33):** "in the Flask Tier 3 animations ... the particle effect on the bottle needs to be much more
  higher quality. They just look like blurred circles that shimmer and are flat. They need to be 3D real particle effects coming from the
  bottle." His picks: **Film 2-3 and pick** (look 0: Skyrim's cloak hand effects, look 1: the bolt/storm hand effects - fxmap
  fl_<flask>a<look>_aura, dev `flaskaura 0|1`), **Off the whole bottle**; the flat spark cards are gone. The sickle: "it looks too rough.
  I need it to look smoother, and the handle looks broken and really sharp and pointy" - his picks **Smooth shape, detail in texture**
  (outline smoothed, engravings and skulls in the normal map only) and **Round grip** (the handle turned on a lathe, the picture's wrap
  and pommel laid round it).
  Then (18:40): "Remove the dripping from the blade please it's not falling the right way and looks wrong" - the falling drops are gone
  (the drops in the picture's outline stay). In game the bottles' liquid tops showed streaks (the level line stretched to the middle):
  the tops now take the swirl laid flat, the round parts are cut in thirds (UVs 0..1), and the liquid's added light is a third as
  strong (it blew out white). His saves from before Dec 8 need the removed spell mods: his pick "delete that save, make a new
  character" (the save moved to Saves\_to_delete; the test character's save is CurseOfAlduinFilm).
- **The bottles' life is inside (Dec 9, 19:30):** the Legendary particle candidates (Skyrim's hand effects hung on the bottle) were
  filmed; his answer: "Make the inside of the bottle have the cool animations", look 0 "Not what I want". His picks: **Each element
  alive** (Dragonfire flames licking up inside, Stormcaller small bolts flickering through its cloud, Draugr's Breath frost growing and
  mist drifting round the gravestones, Aetherium sparks circling the crystal, Gravewell the void turning into a dark core, Thu'um the
  runes lighting one after another as wind swirls); **Nothing outside** - "the [cork] wisp should be gone" (Dragonfire's wick unlit
  too); **Grows each tier** (Base still, Tier I slow, Tier II livelier, Legendary in full). tools/flaskinside.py, laid in by
  tools/flaskref.py. (Found then: the held bottle's root is named "Weapon  (<id>)" in game, so its tier layers had never been hidden.)
- **His test round, 19:47 (Dec 9):** "make the sickle blade a clean and sharp blade without the droplet parts on the model"; "make the
  flasks glass not as transparent it's literally invisible" - his pick **Like real thick glass**; "The flasks liquid needs to be
  animated"; "the flask size needs to be smaller so it fits in the players palm" - his pick **Fits the palm** (about 2/3 of before);
  "The hand should be holding the flask from the bottom with their fingers wrapped around it"; "the flask is shaking in my players hand
  ... my players fingers are straight when holding the flask"; "my mouse sensitivity is extremely high ... when I use controller
  anytime I hit left trigger it makes my camera spazz out"; "remove the element effect above the flask corks"; "For the sickle slashes
  make them fly in the direction the player is looking."
- **The grip, clean (Dec 9, 21:31):** "The flask bottle should be in the center of the hand but I don't want fingers clipping through the
  bottle it needs to look super clean and realistic" - the bottle's foot on the palm's middle, each finger closed round its belly and
  stopped at the glass (src/Gun.cpp BottleInHand, PoseFlaskHand; dev `flaskcurl <k> <along> <pad> <side>` to tune in game).
- **The sickle's moveset, remade (Dec 9, 21:51):** "change the sickle combat moveset to a single handed sword. It currently looks like
  daggers and move my opposite hand with it as if I'm holding 2 blades"; "The sickle slashes also feel broken and clunky can we make it
  shoot acid balls that explode on impact and give the acid debuff to enemies within 5m of the explosion make this acid ball a 2s
  cooldown. I also want to remove the sickle special attack and replace it with a heavy attack ability that creates an acid shockwave
  with a 5s cooldown." His picks: the acid ball on the **light attack from Tier II** (in Acid Slash's place; within its cooldown a
  plain cut); its look **a glob of liquid acid** (wobbling, glassy and wet, fine drops and a thin vapour trail; it bursts into a splash
  and acid mist); its hit **a quarter of a zombie's health + the acid burn** to all within 5 m; the shockwave **at Legendary, 5 m**,
  half a zombie's health and the burn to each (in Melt's place - Melt and the Acid Slash removed).
- **The acid burn 5 s (Dec 9, 21:56):** "Make the acid burn debuff last 5s for all the moves on the sickle" (kAcidSeconds; its strength a
  second unchanged, renewed by each hit, never stacked).
- **Six for every class (Dec 9):** "If there are 6 flasks, I want there to be 6 weapons for the other classes to choose from. So it's
  all evenly distributed. So destruction class would have 6 elemental spells to unlock And upgrade. Summoner class would have 6
  summons to unlock and upgrade. And spell sword class would have 6 touch spells to unlock and upgrade. Only for the spell sword class
  can the left hand element imbue with the right hand weapon, and vice versa." His picks: settle each class's six **when we reach it**
  (one class at a time); each of the six upgrades **like the flasks** (one spell or summon growing Base to Legendary, a new layer at
  Legendary - no ladders of different spells); unlocked **like the flasks** (first free, then the 2nd, 4th, 6th, 8th, 9th city);
  imbue **either hand to the other, Spellsword only**. (Today: Destruction 7 ladders, Summoner 9, Spellsword 5.)
- **The spells from the clip reel (Dec 10, 11:11):** Nightshade, Fire Salts, Void Salts, Vampire Dust and the mace swings **Keep**; Frost Salts
  **stronger** (a thicker, more visible frost spray); Deathbell **redo** - its cloud a **Dark spore haze** (fine dark-violet spore particles
  drifting low over the ground, thin enough to see the zombies through; no big gas puffs) and its cast flash **Small and dark** (a small puff
  of dark spores leaving the hand, no bright flash).
- **The Flask Lock Pistol, of the six spells (Dec 10):** the flasks being gone, his pick **Pistol of the six spells**: **One beam, all six**
  (one held beam that shifts through poison, fire, frost, shock, deathbell and drain while held, applying each spell's debuff as it passes),
  **All six always** (a wonder, every element from the start), the model from **his old reference** (its workshop card).
- **The wonder a great scythe (Dec 10, 12:21):** "Instead of the flask pistol what if we made the wonder a larger scythe with very strong
  abilities to match the other wonders?" His picks: **Shadowflame** (violet-black fire; its debuff burns 2 s at 2x the fire debuff),
  **Reaper's kit** (light swings fling scything waves; heavy a 6 m reaping spin; every 30 kills a held special sweeps a giant spectral
  scythe 15 m round you), **Two hands, battleaxe swings**, its model from **a new ElevenLabs picture** (he makes it from my prompt; I build
  it 99% identical). The Flask Lock Pistol is dropped (tools/pistol.py stays in the repo history).
- **The Shadowflame Scythe from his picture (Dec 10, 15:12):** "Use the first image for the new shadow flame scythe as the new alchemist
  class wonder" (references/scythe/scythe_eleven.png, his ElevenLabs art). tools/outlineweapon.py `gamescythe`: cut on its outline (the
  blade traced clean under the drawn flames, its tip one point), the shaft lathe-turned, the pommel's four spikes; its shadowflame Skyrim's
  own scrolling fire (Effects\fxfirescrolltilegrey.dds) in violet on a ribbon out from the blade's outline; the Reaper's Sweep's spectral
  scythe the same shape in that fire (greatscythe_spectral.nif). Its moves in src/ClassMoves.inl ReaperSwing.
- **The class change 10k (Dec 10, 15:28):** "Can you make the class change cost 10k cursed essence?" (Classes::SwitchCost).
- **His look at the scythe and the tally (Dec 10, 15:48):** "I noticed this oval outline behind the tally marks can you clean up that and
  make the tally mark edges more refined. Also show me the animation for the tally marks when they show up each night. The hand placement
  on the scythe needs to be a little higher up so the right hand is in the middle of the handle. The scythe model textures need to be much
  higher quality and fully filled not invisible parts. Make only the blade and metal parts shiny the rest should be Matt looking finish.
  The abilites for the shadow flame scythe should be the purple fireball on light attack and purple hyper realistic tornado that sucks
  zombies and lasts for 10s roaming towards the nearest zombie. Make sure the tornado can't go through objects so sucked in zombies don't
  get stuck in a building." His picks: the tornado **Heavy, 15 s cooldown** (in the reaping spin's place); the Reaper's Sweep **Removed**;
  the fireball **Bursts, small area** (about 3 m, the Shadowflame burn on each).
- **The Reaper's rift (Dec 10, 17:33):** the fireball "looks great but the tornado looks bad" - his pick **Reaper's rift** in its place on
  the heavy, cooldown **5 s**: a jagged tear of black void in the air ahead, its lips burning in shadowflame, embers drawn in; the dead
  within 5 m dragged in for 5 s (never through walls), then it snaps shut in a violet burst (tools/reaperrift.py). The tornado removed.
  Then (17:50): "Make the reapers rift slash appear from the angle the blade is being swung on the heavy attack so it looks like the scythe
  casts it" - the blade flings a cut of shadowflame at the swing's angle (reaper_cut.nif), and the tear opens 4.5 m out along that same
  line. Then (20:07): "Instead of making it the angle of the blade make it vertical and visibly sucking in particles and enemies within
  10m of the rift" - the tear always upright (reaper_rift.nif), streams of fine embers drawn into it from all round, the dead within 10 m
  pulled in.
- **Engulfed blade, black-hole rift (Dec 10, 20:35):** "For the scythe make the shadow flames engulf the blade instead of around the
  edges. It should look like the whole blade is on fire with shadow flame blades. For the rift sucking animations make it like a black
  hole so wind effects and individual purple glowing particles getting sucked through the rift portal." So the Shadowflame Scythe's fire
  covers both faces of the whole blade with tongues off its outline (this replaces "along the edges" for the scythe); the rift has a
  turning wind disc of Skyrim's swirl smoke pouring inward and single violet sparks spiralling into the tear.
- **Flames toward the tip; the rift a black hole (Dec 10, 21:22-21:23):** "Make the flames on the scythe blade move toward the tip of
  the blade instead of against the grain" (the fire's rising axis laid along the blade toward its tip). "Make the rift a black hole of
  shadow flame that sucks in all enemies within 10m then explodes with shadow flame. That should be easier to make than the rift
  portal" - a round black void, a corona of shadowflame falling into it, three arms of shadowflame spiralling in, single sparks drawn
  in; the dead within 10 m pulled in for 5 s, then it explodes in shadowflame 4 m round.
- **The Void Reaper (Dec 10, 21:43):** "The flames on the blade look like a bunch of lines this is the exact weapon effect I want on my
  scythe as in the imagine provided. The 2nd image is what I want the heavy attack to look like. The orb in the middle needs to look 3D
  and animated as well as the outside effect swirling around it following my rules." His picks: **Swap the model too** (the scythe
  rebuilt on his Void Reaper picture - head with the eye ring, spiked hook, crescent blade, spiked shaft, spear pommel; tools/outlineweapon.py
  `gamevoidreaper`), **Veins always, fire flares in combat** (the violet veins and eye ring its glow map, always lit; Skyrim's animated
  fire rolling off the blade, head and hook only in a fight - src/WonderProps.inl ReaperFlare), **Same job, new look** for the heavy
  (still pulls the dead within 10 m for 5 s, then explodes; now a churning 3D violet orb with a crackling ring inside and a wide swirl
  turning round it - tools/reapervortex.py).
- **The Catalyst Wand (Dec 10, 22:18):** "Alright scratch the whole scythe with their abilities let's do another weapon easier for you to
  make we've spent too long trying to correct this one" - the Shadowflame Scythe and its moves removed (its files only in the repo
  history). His picks: an alchemist wand, the **Catalyst wand**, **One hand, spell in other**, model **From Skyrim's parts** - **Dark
  wood, brass, glass tip** (the vial's liquid glows the next bolt's colour; tools/catalystwand.py); **Hold for a stream** of brew bolts
  cycling fire, frost and poison, each its touch (burn, slow, poison); the **Catalyst reaction** made **Automatic** - one of the dead
  carrying two different brews explodes, **3 m, half a zombie**, and those it catches carrying a brew explode in turn; ammo: "make it cost
  mana but not too much mana" (src/GauntletBeam.inl).
- **The Catalyst Wand's look (Dec 10, 23:14):** "make the want textures not shiny and remove the neck and cork so its just a glass ball
  with the color of the liquid inside. make the liquid swirling around and glowing with a casting animation visual" - the wood, leather
  and brass matte; the vial a closed glass ball; inside it two turning shells of Skyrim's swirl smoke in the brew's colour, lit at rest
  and brighter while it pours; while it casts, fine sparks race round the ball (tools/catalystwand.py, src/WonderProps.inl).
- **The Catalyst Wand shorter (Dec 11, from its preview):** his pick **Shorter wand** (about 3/4 the length, a hand wand: 35 units made
  26). Tonight (00:01): "dont use my pc for the rest of the night im going to be using it so lets get as much done then test later so show
  me previews for me to finalize" - previews rendered off his PC until he says; his picks for the night: **Update the workshop**,
  **Alchemist's last pieces**.
- **The Battle-mage next (Dec 11, 00:19):** "Now that alchemist class is done just a few final tests for it. Let's work on destruction class
  now" (his PC in the background only - "I'm watching a movie so don't mess with that"). His picks: the six **Fire Frost Shock Arcane Sun
  Void**, casting **Mixed, each its own**, **Set A** - Fireball (tap, a 3 m burst that sets them alight), Ice Lance (tap, pierces a line and
  slows), Chain Lightning (hold, arcs to 2 more), Arcane Missiles (tap, 3 seeking missiles), Sunbeam (hold, a beam of sunlight), Void Rift
  (tap, drags the dead in 3 s, then implodes); Legendary **Bigger + a new effect** - **These**: Fireball a burning patch 3 s, Ice Lance the
  slowed freeze solid and the next hit shatters them, Chain Lightning arcs to 4, Arcane Missiles 5 and a little magicka back per kill,
  Sunbeam scorches the ground where it ends, Void Rift twice as big holding them 5 s; looks **Skyrim's own spell art**; the old ladders
  **Replace them all** (never offered again; their places in the saves kept); dual-cast **Yes, like the Alchemist**; unlocks **As listed**
  (Fireball free, then the 2nd, 4th, 6th, 8th, 9th city); built **The six spells first** (src/DestSpells.inl). The Carian Wand: "Keep as
  is" (Base the Glintstone Bolt, Tier I the Frost Lance, Tier II the Comet, Legendary Azur's Comet - a held cast every 0.5 s).
- **The Battle-mage's wonder and the old spells (Dec 11):** the Wyrmspine Javelin **Keep it, remake the model** (the blade seated into the
  handle, sharper textures); the old Destruction spells already learned **Remove from Battle-mages** (src/DestSpells.inl DestRetire).
- **The Spectral Javelin (Dec 11):** the remade javelin (its blade seated in the gold head, his picture's 4K textures) - his pick
  **Keep it**, "and change the name to spectral javelin" (the Wyrmspine Javelin renamed everywhere in the game and the workshop).
- **The Spectral Javelin's head and butt (Dec 11, 11:11-11:18):** "make sure that the details and the design aren't smeared at all, and
  they're mirrored on each side of the blade so it's symmetrical ... The handle itself looks good. Just change the bottom part and the top
  part"; "Make sure the blade parts come to an edge, including the wings ... It needs to look sharp, like an actual blade." So: the head and
  the butt spike straightened onto one axis and mirrored from the picture's clean gold side (tools/outlineweapon.py sym_rows), the white
  glare painted back to gold, the wings retraced on the picture's own hooks, and the head and butt ground to a flat bevel meeting in one
  keen edge (`edge`); the handle unchanged.
- **Test round, Dec 11 (12:01-12:07):** "Can you make this the new cursed essence visual on the bottom right of the screen" (his own
  ElevenLabs video, a dark-blue vortex in a ring of runes - tools/essence_video.py, an 11x10 looping flipbook); "the hand grip on the wand
  looks wrong and my players hand is jittery when holding the wand" (the wand had taken the flask bottle's palm-up pose - now the staff's
  own grip); "The spells are being casted from my players mouth instead of the hand. It also looks like it's missing the hold and throw
  casting animations it's only doing the touch spell looking animation" (every spell of ours aimed through a modelless carrier so the
  throw and hold animations play, and every bolt leaves the casting hand's magic node).
- **Icons and the javelin's look (Dec 11, 12:14-12:29):** "update the inventory icons for all of our modded weapons so it actually shows
  what the weapon is" (tools/weaponicons.py: our own SWF of kinds, pointed at by tools/gen.py; his pick **Put it back** - Inventory
  Interface Information Injector restored to SKSE\Plugins, a requirement); "at the head of the javelin there is a gold hue please remove
  that and make the javelin have a spectral weapon effect that looks ethereal and magical but not overwhelming" (the old element sheet
  gone; a pale sheen and ghost-mist laid on the head and butt's own steel).
- **The Battle-mage's spells, filmed (Dec 11, 13:39-14:45):** Fireball passed; the rest barely showed. His picks: **Skyrim's real
  projectiles**, then **Bigger and slower** (Ice Lance's own ice spear at about half Ice Spike's speed and 1.4x its size, the missiles
  and the void bolt slower and larger, Chain Lightning Lightning Bolt's thicker beam, the Sunbeam half again as wide; filmed with the
  zombie held still 7 m off - film.sh `HOLDZ=1`), and hand art **Each its own** (Fireball firestorm, Ice Lance Ice Spike's frost bolt,
  Chain Lightning shock, Arcane absorb-blue, Sunbeam the light spell, Void Rift the Skull of Corruption's - none shared with the
  Alchemist's).
- **One more round (Dec 11, 15:20, his picks):** only Ice Lance passed the bigger-and-slower round. **Yes, one more round** on all eight
  (the Alchemist's Catalyst Wand, Frost Salts and Deathbell first, then the Battle-mage's five); the sickle's Acid Shockwave **Fix it**
  (its green band read as a flat dome over the view - now three rings of fine acid spray rolling out to 5 m, no band, no gas puffs);
  Deathbell's hand **Dark poison wisps** (Skyrim's reanimate wisps in place of the soul-trap orb). Small calls: Chain Lightning's beam the
  shock beam laid from the hand (no Skyrim beam showed held), Void Rift's hand the dark illusion art (the Skull of Corruption's whited out
  the view), the missiles smaller in the arcane colour, Frost Salts' spray puffs larger.
- **The Alchemist not final yet; the way on (Dec 11, ~16:00, his picks):** the Catalyst Wand's held attack swung it like a club with
  the real button (the stream had only been seen through the dev command) - **Fix it first**; the spells still failing (Deathbell,
  Frost Salts, Chain Lightning, Arcane Missiles, Sunbeam, Void Rift) - **One reel, I pick**: 2-3 of Skyrim's own options each, side
  by side in one reel, he picks by letter; the Summoner and Spellsword questions **asked now**, built while the reel is filmed.
- **The Summoner's six (Dec 11, his picks):** **Set A with Ash Spawn in the Dremora's place** - Wolf pack, Draugr, Ash Spawn,
  Atronach (one atronach whose element grows), Dwemer (Spider to Centurion), Spriggan; tiers **Both** (a stronger form each tier, plus
  a second one at Legendary); limits: "Times 60s and max summon slots is 4 or 8 if the summons are legendary because legendary adds
  an extra summon for that class" (each summon 60 s; 4 out at once, 8 when Legendary); unlocks **like the others**.
- **The Spellsword's six (Dec 11, his picks):** Fire, Frost, Shock, Sun, Arcane and **Wind** (Gale Touch: hurls the struck back);
  played **Tap for a palm strike** (a 2 m burst from the palm); imbue **Automatic while held** (a touch spell in one hand, a weapon in
  the other: the blade carries that element - its look on the blade, its debuff on each hit); tiers **Imbue gets stronger too** (more
  damage and reach each tier, a new effect at Legendary, and the imbued blade's debuff grows each tier).
- **Picks from the spell look reel (Dec 11, 19:15-19:20):** Deathbell **Our own spore puff** (no hand art; a small dark puff of fine
  spores leaves the hand - src/AlchSpells.inl, fxmap alch_deathbell_handpuff); Frost Salts **C** (mps\mpsfrostmagicespray); Void Rift's
  hand **C** (mass paralysis); Chain Lightning **B** (Skyrim's own Sparks beam), Arcane Missiles **A** (arcane colour); Sunbeam: "should
  be the normal Skyrim sun beam the one you made is too large and there is a hard cut on the visuals in between the hand and the beam" -
  his pick **Dawnguard light beam** (tools/sunbeam.py: a thin shaft of the Dawnguard light beam's own Effects\CloudTileLight.dds, the
  first segment fading in from nothing at the palm). And (19:20): "the wand casting looks completely wrong it should be pointing the wand
  forward while it casts not the hand casting with the wand stuck to the hand" - the Catalyst Wand plays no staff cast pose; while it
  pours it turns in the hand to point where you aim (src/WonderProps.inl).
- **Stability first (Dec 11, 20:29-20:45):** "This seems to happen a lot will this freezing persist when new players play after public
  release?" - his pick **Now, before more features**: a stability pass - the load-time freeze fixed first (the class armour taken off and
  put back on all at once, applied on the spot, as the save finished loading - now a moment later through Skyrim's equip queue), then
  long play sessions with the real buttons and none of the test commands, every freeze or crash from our code fixed, until they run clean.
  Found and fixed in the first sessions (Dec 11, 21:00-23:05): the load freeze (10 loads clean after); every spell of ours left its
  modelless carrier projectile behind for good, saved with the game (src/AlchSpells.inl CarrierSweep); the bodies waiting to be let go
  were each checked against all the game's process lists every frame - 11 s of every minute by a night's end, halving the frame rate
  (Director TickPurge, now twice a second). Dev `refcount` lists what piles up; the director's parts are timed in the log each minute.
  Dec 12 (play-testing every class with the real buttons): the Catalyst Wand crashed on its first pour (a null update in its aim turn) -
  fixed; the Spectral Javelin (and the Carian Wand, Wandering Star, Tablet throws) never answered the right mouse button since the
  hands were set the natural way round - fixed; the wand's pour still played the staff's cast pose - its attack now kept from the game.
  His notes (Dec 12, 10:49-11:02): the Sunbeam "looks like it's moving the wrong direction and it just looks like a rectangle" (the
  light now flows outward, soft-sided, brighter); Arcane Missiles "fire in a straight line then split off to home in on enemies" (they
  leave side by side, fly straight 4 m, then each bends hard onto its own); the Spellsword's third-person idle "keeps resetting and
  cutting off the end" - the Spellsword Moveset's animations had been left behind when its plugin was removed on Dec 8 (their combat
  and non-combat idles cut between each other with no blend); moved to Data\_to_delete\spellmods_dec8 with the rest.
  Dev channel: a command left in the file from before a crash is dropped at the next launch, and no held mouse press reaches the main
  menu (one had opened the co-op party - nothing hosted, closed at once).
  Then (Dec 12, 11:50-13:30, his picks): the Sunbeam's strip never showed by day (Dawnguard's CloudTileLight is a greyscale tile coloured
  by its gradient, Effects\Gradients\GradLightBeam.dds) - **Auriel's sun beam** tried (its model stands upright with a 14 m fan), then
  **Our beam, sun textures**: our own tube model in Dawnguard's sun-beam textures with their gradient, poured as a real Skyrim beam
  spell (tools/sunbeam_beam.py, PROJ COA_SunbeamBeam). From its clip (14:10): "that sun beam preview looks great approve that one" - **Keep**. The Catalyst Wand: "only the wand moves my players hand and arm stay in the same
  position" - **Staff cast + wand forward**; then "The staff cast looks like a restoration spell cast not a staff or wand cast": the
  Carian Wand's arm-out cast comes from its enchantment being aimed; the Catalyst Wand's was cast on yourself (the restoration
  self-cast) - now aimed too (tools/gen_esp.py mutagenstaff). Fulcimentum was briefly restored on a wrong guess of mine, then his pick
  **Remove it again** (back in Data\_to_delete\spellmods_dec8; not a requirement).
  The Sunbeam, from its clip (14:17): "Make it gradually grow to its full beam size then fade coming back to the hand so it's not so
  sudden when casting and stopping casting it" (grows from the palm over 0.35 s, draws back into the palm over 0.3 s; the whole beam
  laid by us - Skyrim's own beam kept its reach once poured).
- **Wands (Dec 12, 14:38):** "This is the wand casting animation I was looking for apply this to all the wand weapons currently in our
  mod. Also make the Catalyst Wand a beam of energy combining the element effects from alchemist classes spells. The wands should be
  able to be used on left or right hand." His picks: the beam **All six braided** (strands of poison, fire, frost, shock, deathbell
  spores and drain at once), its touch **Every debuff at once** (each element's own debuff while the beam holds on a target - the
  Catalyst reaction gone), **Yes, two wands** (a wand in each hand at once), **Every wand** gets the aimed cast.
  Built (Dec 12, 47d5768-de4112d): the beam six strands twisted together in Skyrim's own textures and gradients (tools/catalystbeam.py),
  laid in pieces from the glass ball (WonderProps CatBeamLay), growing out over 0.25 s and drawing back in; it holds up to 3 of the dead,
  each burning, slowed, poisoned, weakened and drained, the first arcing Skyrim's Lightning Bolt to a neighbour every 0.5 s; 12 magicka a
  second. The Carian Wand and the Wandering Star answer either hand (the left on its SHIELD node and caster). Found then: the first-person
  arms are drawn at their own narrower FOV (80 vs the world's), so anything leaving a first-person hand began in mid-air - the Catalyst
  ball and the wand tips are now mapped to where they show (Gun::ViewmodelToWorld); the spells' AlchFrom is not yet.
- **The Carian Wand remade, FOV, the hand fix (Dec 12, 17:07-17:40):** "The catalyst beam doesn't look like it's twisting the smaller
  beams together they look stationary" (the braid now turns round its own line, 1.5 turns a second); "I want to go over the powers of
  the carian wand ... the explosions look pretty bad". His picks: all four powers replaced - Base **Magic pebble** (one fast crystal,
  no homing, hits hard), Tier I **Moon slash** (a thin crescent through a line), Tier II **Spectral greatsword** "but make the cast
  speed on it 1/s instead of every 0.5s since it's stronger", Legendary **Star swarm** (a dozen homing stars); the hits **Tight burst
  of fine sparks** (only as big as the area hurt). The hand fix "Yes all the spells including the spellsword ... Can you also make the
  FOV slider apply to the arms in first person as well? Make the fov slider for first and third person 60-200 fov" - his picks
  **60-150** (past that the view stretches) and arms **Exactly the same FOV**. Built (becb89d-5272ff9): our own models for all four
  (tools/carianpebble.py, tools/moonslash.py - the crescent standing across its flight -, tools/carianfx.py greatsword and star); the
  sparks Skyrim's Shock impact only. Seen in game and dropped: Dragonborn's constellation burst and the metal sparks (each carried a
  light that bloomed into a sunburst), Absorb's impact (a glowing ball), Azura's Star crystals (a sunburst), the bound sword (never
  showed). Filming: the midday sun's glare bloomed behind casts - film.sh takes HOUR=16.
- **The Carian Wand's tiers again, FOV 120, debuff pips (Dec 12, 19:26):** "Keep the carian wand pebble that looks great so does the
  catalyst wand but for the catalyst make sure it gives the enemies the debuffs of the alchemist class. I want to give tier 1-3 for the
  carian wand different abilities that make more sense with a wand weapon. For the fov make the slider only go from 60-120 so the arms
  don't look too distorted." His picks: Tier I **Ricochet pebble** (bounces to 2 more), "Make storm of pebbles tier 2" (4 a second
  while held), "Make arcane ray the tier 3 ability" (held, a thin steady blue ray burning through a line; tools/arcaneray.py); the Moon
  slash, Spectral greatsword and Star swarm removed. The Catalyst: **Show each debuff on them** (each element's own look in turn on the
  held one) and **Show them on the enemy bar** - "Showing debuffs above the enemy health bar like a small circle of the debuffs element
  would be awesome make them centered and if there are multiple it stacks next to the other ones shown. Don't make them too large
  either" (every foe's debuffs from any source: Gun::MarkDebuff / DebuffsOf, drawn in src/Hud.cpp over the bar).
  Then (19:41): "make a thin white outline around the debuff emblem that drains smoothly for as long as the debuff lasts" (a thin white
  ring round each coin, from the top clockwise, as much as is left). Filmed (Dec 12, 21:20-21:36, build 1febcb4): the bursts' glow
  ball gone (impactshock01's flash card hidden - fxmap `nomesh`), the hits fine shock arcs only; the Catalyst's and Chain Lightning's
  zombie-to-zombie arcs were Skyrim's Lightning Bolt cast by the zombie, which flew where it faced (at you and the ground) - now
  Gun::LightningArc between the two bodies; the shock coin lightning yellow (a violet one read as the weakened).
- **Wands at the end of the cast, bigger pebbles, the essence pop (Dec 12, 22:09):** "It's very hard to see the tier 1 and 2 carian
  wand projectiles can you make them larger. For all wands can you make sure the projectil or beam casted from them doesn't shoot until
  right at the end of the wand casting animation? I want to change the pop up above enemies head when cursed essence is earned. Make it
  the cursed essence logo but smaller and the +(cursed essence amount earned)." Built (c91db7f-80833c5): every wand (Carian, Catalyst,
  Wandering Star) waits for the cast's own MRh/MLh_SpellFire_Event (0.31 s after BeginCast; 0.6 s if it never comes) - seen in the log,
  the first pebble 11 ms after it, the Catalyst beam at 0.33 s; the Ricochet and Storm pebbles leave the tip at 1.6x and swell as they
  fly (SlashSpec.farGrow, ~3.5x by 10 m) and fly a third slower (2400) - at a flat 3.5x the streak flared into a white laser at the
  tip; the kill pop read the Dec 11 emblem as the old 8x6 sheet - now the whole 11x10 emblem, about the number's height, centred
  with its +amount (not yet seen on film).
- **The Summoner's staff, filmed (Dec 12, 23:05, his ask "Can you also test the summoners staff abilities"):** never tested this way
  before (only Dec 6 stills). Radiant Strike (Tier I light) showed nothing on its hits; Pillar of Dawn (Tier II heavy) a white-violet
  pillar whiting out a third of the view (breaks "never screen-filling"); Radiant Orbit (Legendary) glowing violet orbs (breaks "no
  glowing balls"). Not changed yet - asked first.
  His answer (Dec 12, ~23:55): "Let's remake the moves and model for the summoner class and I want to change the class name to
  necromancer what weapon do you think best fits this class?" - the Summoner becomes the **Necromancer**; its weapon, model and moves
  remade (my suggestion asked as a question: a bone staff). His picks: the weapon **Necromancer's scythe** (over the bone staff and
  the ritual dagger); its magic **Bone and shadow** (black smoke, bone shards, a cold violet glow); the six summons **All undead** (the
  Dec 11 six - wolves, draugr, Ash Spawn, atronach, Dwemer, Spriggan - replaced; his six asked next); the model **Your ElevenLabs
  picture** (I write the prompt, he makes the picture, I build it 99% identical).
  The six (Dec 13, ~00:30): "Use set A but switch skeletons to spectral wolves" - **Spectral wolves, Draugr, Ghost warrior, Wrathman,
  Bonelord, Dragon Priest**. The scythe's moves: none of my first three ideas per tier - "tiers 1-3 need to make sense together".
  His pick (Dec 13): "Do soul but a different tier 3 ability" - Tier I light **Death Mark** (light hits mark the struck: they take more
  damage), Tier II heavy **Soul Rip** (the heavy tears the soul from every marked one within 8 m as a shadow wisp that heals you); the
  Legendary **Soul-fed blade** (each soul ripped feeds the scythe; at 10 it ignites in shadow for 8 s, and every hit marks and rips at
  once).
  His picture (Dec 13, 01:23): "Here is the model I want for the necromancer class weapon. Make the weapon animation the shadow effect
  seen In the image. Let's also remake the wonder for this class that fits better." (references/necroscythe/necro_eleven.png, his own
  ElevenLabs art: a skull-headed scythe - cracked skull with violet eyes, a vertebra spine down the blade's back, violet runes on the
  blade, a bone-and-leather bound shaft, a small skull and spike at the pommel; black smoke and bone shards trailing off the blade.) The
  model 99% identical to it; its effect the picture's shadow (black smoke, violet runes, bone shards). His picks: the tiers **Picture =
  Legendary** (Base the runes dark and the eyes faintly lit; Tier I the runes glow violet; Tier II + black smoke off the blade;
  Legendary + bone shards drifting, as pictured); the new wonder **Bonelord's Greatblade** (in the Soulcaller's Staff's place: a huge
  two-handed blade of fused bone - its swings throw bone spikes up from the ground ahead; every 20 kills a Bonelord rises to fight
  beside you for 20 s), its model from **Your ElevenLabs picture** (my prompt, his picture). His picture (Dec 13, 01:52): references/bonegreatblade/
  greatblade_eleven.png - a greatsword of fused bone: a ribcage lattice down the blade with a row of violet runes on its spine, small
  bone spikes along its back, a horned skull at the guard with violet eyes, two curved rib-horns as the crossguard bound with cord,
  a leather grip bound with knuckle bones, a vertebra pommel with a spike; black smoke and bone shards off the blade.
- **The two Necromancer models approved (Dec 13, ~02:15):** built from his pictures with tools/outlineweapon.py `necroscythe` and
  `bonegreatblade` (the outline his picture's own - references/<weapon>/outline.png, the grey surround and drawn smoke cut away with a
  matte, tools/refcut.py and rembg - the textures his picture at full 4x, front and mirrored back, the grip lathe-turned). The greatblade
  **Approve, put in game**; the scythe "Make the blade tip shorter" and the straps **Hang down the shaft** (laid along the turned shaft,
  front and back), then **Approve, put in game**.
  How they play (Dec 13, ~02:20, his picks): the scythe **Two hands, battleaxe swings** (summons cast with it sheathed); the greatblade
  **greatsword swings**; order **Models in game now, moves after** (swapped in for the quarterstaff and the Soulcaller's Staff, he tests
  the look, then the tier looks and Death Mark / Soul Rip / Soul-fed blade and the greatblade's bone spikes). Exported the same night
  (`outlineweapon.py gamenecro`: classweap/staff.nif the scythe at 2K, classweap/soulcaller.nif the greatblade at 4K); still to do before
  install: src/Classes.cpp OurLook for both (battleaxe / greatsword, no lent Animated Armoury or Fulcimentum look, the Soulcaller's
  enchantment and beam off, the old Radiant moves off), the names in the plugin, each shape checked under 65,535 triangles.
  Installed (Dec 13, ~10:15, build 3889c96, assets copied with it): the scythe battleaxe-swung with the Iron Battleaxe's sounds (shapes
  12-35k triangles each), the greatblade greatsword-swung (shapes 12-57k); the quarterstaff's Radiant Strike, Pillar of Dawn, Radiant
  Orbit, its void-light tier look and fitted art off; the Soulcaller's beam off (no enchantment). Seen in game (stills, first-person
  swing clips): both held right, hands on the grips. Filming note: a blind `key 28 menu` with the game window hidden behind File
  Explorer opened the co-op party screen (nothing hosted - closed at once); the game window must be granted and in front (computer
  use: Skyrimse) before load.sh.
  His look and picks (Dec 13, ~10:45): "Scythe is awesome but the skull on the sword looks flat not 3D" (the greatblade's guard
  skull raised in 3D); the bone spikes on **Every swing** (small on lights, a bigger line on heavies); the greatblade's look
  **Always on, calm** (faint black smoke and a few bone shards at rest, flaring in a fight); order **Scythe tiers + moves first**,
  then the greatblade.
  Then (11:00): "the handle on the greatsword looks too thick in my players hand" - the turned grip slimmed to 0.55 of the picture's
  width (about 2 units round, a Skyrim greatsword's; `grip_scale`).
- **Cleanup and the order on (Dec 13, 14:57):** the mod is 6.1 GB on his PC (5.5 GB textures) - his pick "Yes to the mod cleanup for
  old assets" (art of removed things - flasks, dropped scythes, old staffs - moved to _to_delete, never deleted, and kept out of the
  release). "After the final tests on the summoners wonder and class scythe we will polish the tablet and echo alter dragon Priest
  weapons." The Bonelord (Dec 13, 14:09-14:20, his picks): Mihail's ESO Bone Colossus (mihailesobonecolossus.esp, in his game) -
  **a fire version**: **Dragonfire**, its fire **Tint it violet**; the Bonelord summon of the six **Same creature**.
- **The road to release (Dec 13, 16:20):** "please finish them in the order you listed don't forget about the classes signature ability
  and their wonders plus Alduin's bane which should be the strongest and coolest weapon of all since it's the final reward. We're going to
  have to redo the Easter egg steps for unlocking the wonders and the high hrothgar room needs to be updated with the most recent finalized
  models." The order: (1) the Necromancer's scythe and Bonelord's Greatblade tested and finished; (2) the Tablet and Echo Altar Dragon
  Priest weapons polished; (3) the Alchemist, then the Battle-mage, tested and polished with the real buttons; (4) the Spellsword's six
  touch spells; (5) the Necromancer's six undead summons - each class with its signature ability and its wonder; (6) Alduin's Bane, the
  strongest and coolest weapon of all (the final reward); (7) the wonders' Easter egg steps redone; (8) the High Hrothgar room updated
  with the finalized models; and the Echo Altar and Felldir (trials, voice lines) polished - many of their fixes are built but not yet
  tested by him, and the trials' redesign is still an idea.
- **Then his playthrough, then release (Dec 13, 16:39):** "I want the fully polished version and 100% mod completion then I will do a
  full Skyrim playthrough with my mod as one big playtest and document anything I need fixed or changed then after that it will be full
  released".
- **Where step 1 stands (Dec 13, 18:10, build 14c9928 installed):** found in game - our effect-shader cards draw white or
  bright through alpha but never dark (the scythe's black smoke invisible on billboards and on crossed cards alike; Skyrim's own inky
  smoke drew only when white): black smoke needs lit (BSLightingShader) alpha cards next. The bone spike model draws when placed the
  world-effect way (dev `look`), now how GrowSink hangs it; not yet seen from a swing - in the last clip the greatblade's heavy never
  reached our swing hook (no "swing: heavy" in the log), to find first. Launching: the game starts from the Desktop folder's
  "_Play The Curse of Alduin - Shortcut" (open File Explorer, Desktop, double-click; the desktop itself is hidden behind an MSI
  window), and the game window is granted as Skyrimse by its full path.
- **Shadow, easier (Dec 13, 19:08):** "For the scythe smoke could you just use the mist effect like what's on the mist blade and paint it
  black? Also most of the tablet and dragon priest weapons should already be 90% done just gonna do one last skim over them when we get to
  it. Let's change the scythe and summoner wonder abilities to something that involves shadow or dark purple magic and is easier to make."
  His picks: the smoke **Dark violet mist** (the sickle's mist shell over the blade in deep violet - black can't draw); the scythe's moves
  **Keep Death Mark set** (Death Mark, Soul Rip, Soul-fed Blade - fixed, not replaced); the greatblade **Shadow Cleave** (heavies fling a
  big violet crescent of shadow through a 10 m line - tools/shadowcleave.py; the bone spikes dropped); the Bonelord **Keep it**.
- **Step 1 tested (Dec 13, 20:10-20:47, builds e1c9b36-81cd596):** the greatblade's hilt narrowed (his "reduce the size of the bone
  swords hilt": guard, skull and pommel 0.68 as wide, `hilt_scale`); Shadow Cleave seen and cutting (half a zombie's health to each on
  its line, its kills counted); Death Mark's film, Soul Rip on the struck one and the Soul-fed Blade's ignition seen in the log and clips;
  the Bonelord rises at 20 kills as Mihail's Bone Colossus, 7 m ahead (at 2.4 m its portal filled the view). Found: our own blows' kills
  come with no killer ("died to nobody") and never counted - now they do; mihailesobonecolossus.esp was installed but off in his load
  order - switched on (his pick of it; Plugins.txt before it kept as D:\un_tmp\Plugins_before_colossus.txt), a requirement now. Its
  being a light plugin moved ours from FE034 to FE035 (the greatblade FE035F12, the scythe FE035D10; the scripts in D:\un_tmp updated).
- **The Necromancer's look, round 2 (Dec 13, 21:10-21:12):** "Remove the floating bone effect from the scythe and the bone greatsword so
  it's just the dark purple mist effect [surrounding] the blade. The purple slash needs to be larger on the bone sword and it needs to look
  like a real slash currently it looks like ')' flying through the air not facing the right way. I also want the bone colossus to have
  purple flames if it's possible right now it has red. Make it so there can only be one colossus at a time"; "Also give the shadow cleave
  a dark purple mist trail". His pick for the cleave **Flat wave, curve forward**. Built (a9fb30e-ab47c4b): no shards on either blade, the
  greatblade wears the scythe's violet mist shell; the cleave a level wave 6.4 m across, its middle leading, swelling from a third as it
  flies (`keepRoll` - every slash had been re-turned to the blade's sweep in flight), its trail lengths of dark violet mist in its shape;
  one Bonelord at a time ("THE BONELORD STILL STANDS"); its body's effects and its fireballs laid on our violet ramp (pal_purple) - the
  fireballs' bursts still showed orange on film.
- **The Bonelord's fire (Dec 13, ~21:55):** his pick "Our violet shadow fire and it should apply to all the flame effects, the ones on
  the body and the spiral when it charges an attack". Built (c9f60be): its fireballs put out on leaving the hand (no burst) and our Shadow
  Fireball (shadowfireball.nif, burst_shadowfire.nif, 3 m, a third of a zombie + Shadowburn) flown in their place; its body and spiral on
  pal_purple ten times a second. On film (22:15): an orange flare still at its rise and the ramp swap not seen taking on its fire - next:
  log its fire shapes' shader flags and textures and find what colours them (not yet seen throwing a fireball on film).
  Then (22:28, his "go ahead and work on the colossus fix"; build e3dc7e7): the log named its fire - Skyrim's FireFXShader (0001B212) and
  the flame cloak's shader (0002ACD8) laid over its body, coloured by their own records, not a ramp; its art Magic\FXFireCloak01.nif and
  cast/charge shapes (EmbersHD's mx_ textures) all on pal_purple. Both shaders now put out and our Shadowburn violet fire laid on in their
  place. On film: no orange at its rise; a fireball was replaced (logged) but the fireball and its charging spiral not yet caught in frame.
- **His own playtest (Dec 14, 01:33):** 45 notes, kept item by item in notes/playtest_dec14.md (status per item) - "ORGANIZE ALL OF
  THESE IN NOTES SO YOU DONT MISS ANY OF THEM OR HALF ASS IT". From now: "don't use my pc to open the game ... I will playtest from now on
  so I save usage" - I build and install with the game closed; he tests. The Dragonslayer sword is "perfect", the damage reference.
- **Dec 14 playtest (his 45 notes, notes/playtest_dec14.md):** he tests from now on, I build and install with the game closed and never
  open it. His picks: skill XP **Skyrim's own by type**, kept low at night; difficulty **Adept = BO3**, 10% a step; tier icons **ring + pips**,
  the **3D model shows the tier look** and **the name shows the tier**; debuffs fire 4 s, Shadowflame 4 s, weakened 5 s, Death Mark 10 s,
  frost slow 10 s; the emblems in colour; the sickle **sword swings + sheath** again; the spells' Magic-menu models **our own per spell** -
  "hyper realistic and take form of what the spell does with animations and 4k textures and no large orbs or poorly done models".
- **Spell models, round 2 (Dec 14, 12:55):** the twelve I built (comets, ribbons, crystal clusters) were "the wrong direction" - too
  flat, too abstract, not realistic, too busy. His picks: each spell's Magic-menu model **like Skyrim's Fire Bolt** (one compact, solid,
  animated object of the element turning in place), from **his ElevenLabs pictures** (my prompt per spell, built 99% from his picture).
- **Alduin's Bane built; blade particles (Dec 14, 22:28-22:45, build 4655a03):** "Continue with building the models and the tablet
  weapons use the abilities from Nov 29th". The Bane cut on Picture 1 (tools/outlineweapon.py `gamebane`, 4K, CurseOfAlduin\wonder\bane.nif
  in Light Greatswords' Dragonbone's place; its ember cracks, runes, eyes and gem lit by its glow map; a dull blackened sheen). The 3D
  effect off the blade, the way every weapon will get it: emitter nodes on the model (EME_ edges, EMC_ glowing cracks; `emitters=True`)
  and src/WeaponFx.cpp EmitTick sheds pooled cards into the world from them (tools/bladeemit.py pe_ember / pe_flame - Skyrim's own fire
  flipbook / pe_smoke), each rising, slowing, wandering and fading on its own, calm out of a fight and flaring in one; the board's clip
  is tools/emitpreview.py (same numbers). Not yet seen in game; the Bane's new moves still to ask; the hall's greyed hg_bane still the old model.
- **Previews first, then one test of everything (Dec 14, 22:57-23:08):** "Make sure all the previews are animated how they would be in-game,
  so we can perfect it in the catch-up board and then install it in-game ... when I test, I want to test all the weapons in my mod" - every
  weapon (class weapons, wands, wonders, Tablet, Dragon Priest) gets an animated preview on the board per tier (tools/emitpreview.py, its
  numbers read from src/WeaponFx.cpp), he perfects them there, then one install and one test of all of them. The four Tablet weapons not yet
  in game - his picks **Approve as is** (Nov 29): Dwemer Piston Lance (steam thrusts that stagger; heavy fires a spike through a line,
  pinning 4 s), Whisper Edge (a kill hides you 2 s; heavy a shadow step 8 m cutting all passed), Azura's Fallen Star (throwable x3: pulls
  the dead into a spinning knot, bursts, souls drift to you), Hagraven's Fetish (throwable x3: 3 of the dead turn and fight for you 10 s).
  The Spectral Javelin: "remake the spectral javelin impact effect because currently it's kind of blurry and it needs to look cooler as a
  wonder weapon" - his picks **Spectral shatter** (a crack of light, fine shards and sparks, a thin shock ring, wisps rising;
  WeaponFx::Shatter) "and make sure the javelin can't be thrown through objects it should explode chain (if there are other zombies
  nearby) and return on impact with anything", and **Yes, spectral trail** (WeaponFx::Wake). Sickle, scythe, greatblade and javelin
  shells replaced by blade particles by tier (build 3868962; not installed - previews first).
- **His playtest, Dec 15 (00:22) and his picks:** "I approve the current weapon effects no need to add the rest just make them all as
  good as the ones currently shown in the other previews." Alduin's Bane **World-Eater** (light: every swing flings a fast ember slash
  8 m; heavy: Alduin's fire breath, an 8 m cone of dragonfire; every 20 kills a meteor storm round you 8 s), its hilt and pommel turned
  round and the dragon skull raised in 3D; the greatblade's skull no longer squashed; the Dragon Slayer gets golden blade particles.
  The old conjures **Remove them all** until the six undead summons are built (they also caused the night crash: a deleted conjured
  Wolf still in the movement controller). The trial's stuck last zombies: a watchdog (gone/no body 6 s - dropped; still and far 12 s -
  brought back near you; stuck twice - removed). Felldir's lore and voice lines removed from the mod entirely (not packaged). Sounds
  from ElevenLabs, his picks **Weapon impacts, Element impacts, Spell casts** (assets/sound/v2/22_Dec15, Gun::Sfx). "PLEASE MAKSE SURE
  EVERY WEAPON SPELL AND TIERS ON ALL MY MODS WEAPONS HAVE DESCRIPTIONS" - blank cards filled from the plugin's own descriptions.
  Also: the beam led on by your movement; the javelin's third-person wrist and the POV-switch blur. Built in 9593ff0.
  Then (Dec 15, 08:58, "Get as much of what's not done yet as possible"): blade particles on the 10 Tablet pool weapons and the 10 Dragon
  Priest weapons (tools/addemitters.py --spread, src/WeaponFx.cpp kSpecs); the arcane, sun and wind impacts hooked; the four Tablet
  weapons he kept built from his pictures #21/25/31/36 (tools/tabletnew.py, outlineweapon.py `gametablet`) with their Nov 29 abilities
  and put in the pool - installed (6309c77). The wands wait for their new pictures.
  Then (11:00): "Make sure for the models that have hanging things from the model aren't on the in game model and the steam on the Dwemer
  spear should be an effect not part of the model itself I already got you the wand reference models and effects I would want on them are
  shown in the reference images" - the Fetish's hanging charms cut off; the Lance's steam vents from its valves as particles; the three
  wands built from his pictures #1-3 (outlineweapon.py `gamewands`, lathe-turned, drawn sparks left off: the Carian's blue motes and the
  Star's gold sparks are particles, the Catalyst's brews glow in its ball, no tip orb). Installed (d30410a).
  Then (14:40): "add the 6 new spell sword touch spells and the necromancer's 6 undead summons. And each class's signature ability ...
  the catalyst wand, the back of it looks smeared ... the raven looking wand ... they don't look like feathers ... Make sure you don't smear
  any textures for the models." Built (6784706, installed): src/SwordSpells.inl (Flame/Frost/Shock/Sun/Arcane/Gale Touch - palm strike
  2 m, 3 m Legendary; imbue automatic while held), src/NecroSummons.inl (the six undead, 60 s, a stronger one each tier, two at
  Legendary, 4 out / 8 Legendary; Bound Pact - each kind out lends an ability: wolves speed, draugr armour, ghost magicka, wrathman
  crits, Bonelord health, Dragon Priest magic resistance), Acid Catalyst (AlchSpells.inl), Overcharge (DestSpells.inl). My calls for
  him to overrule: each touch's Legendary layer, the Pact gifts, the Bonelord summon lasting its 20 s rise. Lathe parts wrap the picture
  evenly (`wrap_lin`), long models' textures 1024x4096. Not yet: the imbued blade's own look (its hits burst the element).
- **His playtest, Dec 15 (15:54) and the new way of working (16:00-16:15, his picks):** Claude Max again for one month ("so we can
  finish the mod"). Found: none of the runtime particles of src/WeaponFx.cpp ever drew in game (the blade particles, the Bane's ember
  slash and breath, the javelin's shatter) - the log shows them born, he saw nothing; the new wand models also unseen by him. His picks:
  models **Depth from picture** - "all of the models need the 3D depth and details too": the exact outline kept, every carving, skull
  and rune raised from a depth map read off his picture (Depth Anything V2), a preview beside his picture before it goes in; backs
  **Mirror, backs where needed** (the front mirrored; he makes a back only for those I list where the back truly differs, with
  ElevenLabs' edit on his original picture); effects **Library + real spells** - one kit of real Skyrim particle files per element,
  built once and checked in a preview, each weapon picking from it (the particles part of the weapon's own model, so they are seen by
  other co-op players), and beams and projectiles real Skyrim spells cast from the weapon; the beam sound **Yes, spend credits**
  (a flowing magical laser: start, loop, end). His notes to fix: the wand fires on landing from a jump without the cast animation
  ("doesn't shoot until after the casting animation"); no effect on the wand or its casting; hand spells sit at the wrist, not the
  palm; two cast sounds layered on the wands and no projectile impact sound; the beam drawn on and not attached to the weapon, it
  should retract from the hand out to where it ended, and look stronger; the Dragon Slayer better effects; the Bone Colossus 90 s and
  "the normal one not the fire version"; the javelin's charging wrist looks broken, no sheath, and after sheathing every weapon
  spazzed with afterimages; Alduin's Bane's attacks invisible.
  Built (d050726, installed): every weapon's look grafted into its model as real Skyrim particle systems (tools/modelconv/psysgraft.cpp,
  tools/fxlib.py from src/WeaponFx.cpp kSpecs; nodes PSYS_t<tier>_<i|f>_<kind>, gated by tier and fight); the Bane's slash a missile the
  game flies (vis_baneslash) and its breath Skyrim's VoiceDragonFire01; the wand fires only on the cast's own fire event; the javelin's
  charge ends on sheath/swap; the Bone Colossus the plain one (SUMMONmihailbonecolossus 8D1), 90 s. Then ("Finish all of the not done
  yet tasks", 16:36): the Catalyst braid, the Arcane Ray and the Sunbeam poured by Skyrim as real beams (tools/beamproj.py: thicker,
  brighter, sparks along them), the magic node moved onto a held wand's tip so beams leave the tip; let go, each beam leaves the hand and
  runs out to where it struck; the beams' new sound (ElevenLabs: start, flowing loop, end - sx_beam_*); the Dragon Slayer holy gold
  (denser sparks, gold haze, glints). The depth-from-picture step (MiDaS v3.1 run here - Hugging Face is blocked) was
  stopped by a safety check before it ran.
  Then (17:20-18:20): Depth Anything V2 ran (he allowed Hugging Face; tools/depthmap.py detail, outlineweapon depth3d) on the 11 models
  from his pictures - his verdict "the models look like 10% better so I think we need better tools". His picks: **Hunyuan3D 2.1** for
  the models, on **his PC, low-memory mode** (his RTX 5070 laptop has 8 GB; 2.1's shape needs ~10 GB, so ComfyUI's own Hunyuan3D 2.1
  template with its memory offloading). Inputs ready in D:\un_tmp\hy3d\in (each model's clean front view on white; the sickle its
  picture cut out); he saves each result as D:\un_tmp\hy3d\out\<name>.glb, I fit it to the game (scale, grip, triangles, his
  picture's texture projected front and back, the emitters and particle systems) and show previews beside his picture first.
- **Magic in the pictures is effect, not paint (Dec 15, 19:06-20:57):** "Some of the reference images contain magical looks or effects
  those should be the visual effects for the weapon instead of painted on the models like the Catylist wand liquid should be animated
  inside of the glass orb not painted on the model". His pick then: **Keep current models** (Hunyuan stopped). Built (tools/outlineweapon.py
  live_layers, exterior, gem3d, catalyst_ball; previews tools/livepreview.py): the glowing cracks, runes and eyes left dark in the paint and
  lit by breathing and flowing layers on the model; the Catalyst's ball real glass with **all six brews swirling at once** ("the beam shoots
  all of them at once"); "I also want effects outside of the model effect like around the outside of the weapon" - **each its own** ("dont
  give all of them the same effect"): the Bane two spiral flame streaks, rising "slower and smoother disconnected", "faster when swinging
  then slow down" (src/WeaponFx.cpp: every _ext shape's scroll 2.6x through a swing); "the effects neeed to fade in and out smooth" (every
  particle system and cast effect eased, never cut); "no blurry effects they need to be clear 4k textures particles and lighting" (our own
  crisp tiles up to 1024x4096). His numbered notes (20:57): 1 Catalyst cast sparks fade slower; 2 Wandering Star wand and star shape like
  the picture (the star a cut 3D gem); 3 Carian crystal a cut gem, "tiny carian magic stars floating around the animated crystal as the
  casting animation"; 4 Bane wisps the cracks' fire colour, spirals without bumps; 5 Whisper Edge "identical to the reference" (outline cut
  from the backdrop, tools/bgmask.py) and "a more subtle weapon effect"; 6 Fallen Star "tiny pink particles that rotate the blade slowly";
  7 Fetish thicker, "skull eyes pulse dark purple ... feathers and tip pulse purple"; 8 javelin "spectral spiral star looking strains ...
  moving towards the blade tip"; 9 scythe "dark purple smoke trails like in the reference image ... animated"; 10 greatblade "dark purple
  smoke and glowing runes and skull eyes". "all of the visuals should be visible from every angle and look real not just painted on
  because I want all players to see the same stuff when multiplayer is in" - every effect lives in the weapon's own model.
  Then (21:33-22:28): the javelin's strands "separate strains not one connected spiral"; the Wandering Star's wand thinner, necked into
  the star, and the star a clean cut 8-point gold star (gem3d 'star') - **#2 approved**; no outside effects on Whisper Edge and the Fallen
  Star; the scythe's and greatblade's smoke "move around the blade not a line coming off of the blade detached" (bands wound round the
  blade's own middle line, flowing to the point).
  Then (22:45-23:03): the smoke strands spaced "like the Alduin's bane effect", "gaps larger", "slower when idle", moving "up towards the tip"
  (smokegap strands sliding up two bands) - **"YES THATS IT!! i approve those"**. "now let's do the rest of the weapons then install them all.
  And make sure they're labeled with their tiers and the different rarity tablet weapon looks" - his picks **All 24** (the sickle's tiers, the
  Dragon Slayer, the Tablet's and Dragon Priests'), **Rarity aura + own effect** (Rare blue, Epic violet, Legendary gold shimmer round it,
  stronger for rarer), the sickle **Grows each tier** (its own set per tier, `_et<n>`, never stacked), **One numbered reel** then install
  (tools/weaponlive.py; tools/livepreview.py --nif). (23:52): "Make sure you're using the new models with the references I gave you recently"
  - the 10 Tablet and 10 Dragon Priest weapons rebuilt from his pictures #5-26 and #41-50 (tools/refbuild.py -> outlineweapon `gamerefs`,
  their old models' size and grip kept); the Ward-Shield #40 and the Spellbound Rapier #4 not yet.
- **The rest remade to the twelve's standard (Dec 16, 01:24):** "Literally all of these weapon visual effects need to be remade. The 12
  we made before should be the standard when making the rest". His picks: **from each picture** (the magic drawn in it lit on the model,
  plus one outside effect of its own - never shared), rarity **Faint colour in its glow** (no separate aura; the effect leans toward
  blue/violet/gold), review **Batches of about 6**, the sickle **One effect, grows each tier**. Built as `wrap` (tools/outlineweapon.py
  exterior: bands wound round the blade or head, single strands with long gaps sliding up to the tip like the scythe's smoke), each its own
  material (ext_acidgap, glintgap, steamgap, incense, watergap, veingap, frostgap, windgap, soulgap, ashgap, chaingap, mistgap, galegap,
  snowgap, gritgap, venomgap, tearsgap, runegap, dreamgap, arcanegap, spellgap; the Bound's violet fire tongues, the Storm Blade's bolts).
  Batch 1 (sickle, Dragon Slayer, Piston Lance, Gravebell, Riverstone, Wyrmtooth) and batch 2 (Rimewick on both heads, Eclipse frost+sun,
  Bonereaper, Voice of the Mountain, Soulrender, Mace of the Bound) **approved**. Also "Also do #40 and #4": the Spellbound Rapier
  (classweap/rapier.nif) and the Dragonguard Ward-Shield (tablet/wardshield.nif - cut from #40, no grip, 2K square texture, bent to a
  heater shield's curve with tools/modelconv/nifbend 0.03; a shape over 65,535 triangles is now split, and the shield's grid is coarser).
  The Mistblade: his pick **ElevenLabs removes the mist** - one edit (references/eleven/42_clean.png) and the model rebuilt from it, its
  mist now the effect. The Giant's Toe Club's hanging feathers at the pommel cut off its outline (they left floating bits).
- **Breathing light (Dec 16, 02:46):** "make the visual effects on the actual weapon model breathe a glowing effect slowly in the color of
  the effect ... the storm blades blue bolt to have a glowing pulse effect and this should apply to all of my weapons" -
  tools/modelconv/fxbreathe: every <root>_glow shell eased from a tenth up to full over 5 s, and every glow-mapped part an emissive
  controller doing the same (run by tools/weaponlive.py after each build; run by hand on the wonders and wands). Then (02:47): he was
  asleep - "do your best to assume what I'm looking for ... send me the summary and video of all of them for me to review in the morning".
- **The morning review (Dec 16, 12:07):** "8,10,12,14,15,18,27,29,34 all need work on their model and weapon visual effects to match the higher
  standard I'm looking for. All the class weapons need base-legendary looks and the spellsword needs to have the color of whatever element is
  in the other hand if there is no spell in the other hand it should be grey in color." His picks: what falls short **Shapes don't match
  pictures, Textures blurry or smeared, Effects don't match pictures**; class weapons **One effect, grows each tier**; the Rapier empty-handed
  **Pale silver spell-light**, with an element **Colour and material** (Flame tongues, Frost crystals, Shock bolts, Sun glints, Arcane
  filaments, Gale gusts - names <model>_et<tier>_el<0-5|9>, gated in src/WeaponFx.cpp by Classes::SpellswordElement()); the Dragon Slayer
  **Give me a prompt** - his picture is references/eleven/51.png, the model rebuilt from it; Gravebell and Riverstone (no magic in their
  pictures) **Subtle, from its power** (a dim pale light along the bell's edge; a thin sheen of water off the axe edge). Also: "The catalyst
  wand also didn't have any visual effects in that video" - the previews drew only the solid model; now tools/modelconv/nifobj writes the
  effect shapes (third argument) and tools/livepreview.py fx_overlay draws them as the game does (scroll, pulse, vertex colours).
  Outlines from the picture's backdrop (tools/refbuild.py MASKFIX: the Grief Blade's red halo left out and its blade made straight and even,
  the Ward-Shield's rim one clean heater outline). fxwrite takes `drop <name part>` (an old outside effect replaced).
- **Round 2 review (Dec 16, 13:27-13:46):** "1 looks worse remove the outside effects" (the javelin: none outside, its glow kept); the class
  weapons' tiers **approved**; "common weapons from the tablet shouldn't have any visual effects only purple and legendary" - his pick
  **Nothing at all** for the Rare ones (tools/modelconv/nifplain: no effect shapes, no particle systems, glow maps out - Gravebell,
  Riverstone, Wyrmtooth, Bonereaper, Giant's Toe Club); "All of the dragon priest weapons should have visual effects". Models missing
  parts/edges: **Eclipse, Ward-Shield, Mistblade / Grief Blade** (outlines made whole from their mirrored halves - refbuild SYM; the shield
  its convex outline - MASKFIX 'hull'); effects poor: **Look like flat lines, Wrong idea for the weapon, Too busy or detached** (motes in
  sleeves round the blade in place of lines: Eclipse frost glints, Grief Blade embers, Mistblade mist curls). The Dragon Slayer: "a cool 2
  hand katana with golden rune engravings and golden fire" - his picture references/eleven/52.png, the drawn fire left off the outline
  (MASKFIX 'nofire', SMOOTHBLADE), its golden fire one unbroken band rooted on the edge (ext_edgefire).
- **Round 3 (Dec 16, 14:03):** "1,2,5,9,10,11,12 are approved. I want to use our old model for the gravebell mace and the dragon slayer
  swords blade needs to look cleaner with the gold fire effect reaching the whole blade." Approved: the javelin, the Catalyst Wand, the
  Ward-Shield, Riverstone, Wyrmtooth, Bonereaper, the Giant's Toe Club. The Gravebell back to its Nov 29 model (git 32081f16, plain - Rare);
  the Dragon Slayer's drawn fire painted out of its texture (the steel copied from the blade's other side) and its golden edge fire run
  from the guard to the point. Eclipse, Mistblade and Grief Blade still waiting for his word.
- **Round 4 (Dec 16, 14:20, his picks):** the Dragon Slayer "Blade still not clean, Fire looks wrong, Model shape off, Runes need to glow" -
  its blade rebuilt as one clean katana curve (the spine fitted off his picture, near a handle's width, a kissaki at the point; refbuild
  SMOOTHBLADE), its steel made new (dark blue-black, brushed, a pale tempered edge with its hamon) with only the picture's gold runes kept,
  the runes lit and Skyrim's fire flowing along the edge guard to point (outlineweapon GLOWMODE 'katana'; no outside strip, no particles);
  the Gravebell "Textures need sharpening" (tools/sharpentex.py on its five sheets); Eclipse, Mistblade, Grief Blade "I want them to be apart
  of the model in runes or cracks instead of an outside animation" - "Whatever fits each picture": Eclipse its frost cracks, the Mistblade
  and the Grief Blade the glyphs down their fuller, lit and flowing on the model (GLOWMODE 'veins' / 'runes'), nothing outside.
  Found: the gamerefs textures were 1024 along by 4096 across (the whole length squeezed into 1024 texels) - now 4096 along; only these
  four rebuilt so far.
- **All approved, installed (Dec 16, ~16:00):** round 4 all approved ("1 Dragon Slayer, 2 Gravebell, 3 Eclipse, 4 Mistblade + 5 Grief Blade");
  the sharpness fix on the other 18 picture-built weapons his pick **Yes, rebuild all** - approved from their reel. Installed with the game closed
  (his "Now, the game is closed"): every model, texture and sound changed since d050726 (496 files) and the plugin of build 937f52d (the
  Spellsword element gate). Next: his test of all the weapons in game.
- **His playtest, Dec 16 (16:18) and his picks:** summons - the Spectral Wolves' hand "should be the color of the spell": his pick **Dark
  violet for all six** (Skyrim's reanimate hand); the "red explosion on impact" (the dark blast where a summon rose) gone; the wolves ran off
  and roamed, the Ghost Warrior was "a normal guy casting spells" (bandit-mage templates) - every summon now on its own AI (aggressive,
  foolhardy, helps allies, follows you with Skyrim's HowlSummonedWolfFollowPlayer), the ghosts Skyrim's ghost warriors; "max summons out at a
  time should be 4" (Legendary too); "display the summon's name and their health above their head instead of the A in the line" (no
  activate prompt; a violet bar and name over each of yours); one cast no longer calls two. His crash: a summon chasing a zombie already
  let go - nothing is deleted while any actor still targets it, and only 2 s after the game lets it go. Tiers - "the base version should
  have no flaming skull eyes or rune glow. That should be tier 1, and then tier 2 would be the wisps ... tier 3 would be the full
  animation": his pick **Yes, all class weapons** (Base unlit; Tier I the glow map and glow shells; Tier II + its Tier II effect and
  particles; Legendary the full look), the same in the hand, put away and in the inventory's model; the inventory card **tier dots under
  the weapon name**; the inspect turned about the weapon's solid body (it swung off screen round its effects' bounds), for every modded
  weapon; the crosshair hidden while any menu is up. The D-pad fast scroll: his pick **Remove it**; he saw "one press moves several items", "holding it speeds up a lot" and the list
  sliding - its cause not found, so the d-pad's up and down in Skyrim's item menus are now held to one pace (one row a press, held one
  every 0.12 s after 0.4 s). Installed: build f203dff (all of the above).
- **His playtest, Dec 16 (17:34-18:18), kept item by item in notes/playtest_dec16.md:** quit to the main menu now opens its front page;
  summons named singular; the Necromancer's spells Conjuration; no prompt over your summons or empty bodies; Dear Diary's item cards
  (his menus) get the tier dots under the name - weapons, class armour, spells; scythes **greatsword moveset**; the Echo Altar at 4K and
  the heart stone re-laid on its own 4K sheet - runes and the sigil cut as V-grooves, cracks, the runes pulsing dark blue over 4 s, the
  cracks faintly - **Approve, put in game** (tools/echoaltar4k.py, preview tools/altarpreview.py); the Bonelord's Greatblade and Alduin's
  Bane normal maps calmed (they read as marbled chrome - tools/calmnormals.py); the greatblade edge **Yes, rebuild with sharp edges**
  (tools/edgegrind.py: its blade faces ground to a keen edge, effects kept); one Bonelord from the greatblade and one from the spell at
  once; the javelin a real frost-blue burst on impact and cutting the dead on its way home ("like thor's hammer as a spear"), its throw
  reworked (his picks: wind-up stiff, no follow-through, wrist bends wrong); the Catalyst Wand's handle 1.25x longer and thicker, bursts
  of its brews where the beam lands, the wand's aim eased (jitter), and "make the visuals of it give that lag effect so we get best of
  both worlds" - Skyrim's beam still pours (co-op, the hurt) but hidden on your screen, our braid drawn trailing the aim; the Bane's light
  a wave of ember we fly (fx/ember_cleave.nif), its heavy the Dragonborn's Fire Breath. Found: the freeze at the end of his test - the
  Catalyst beam started element sounds on all it held for minutes, Skyrim's audio wedged (the ringing) and the menu's click waited on it -
  every sound of ours now keeps a budget; a weapon particle system's bound gone wild is taken off (suspected cause of his body going
  invisible in third person with any mod weapon, and of the inventory models vanishing after 2 s).
- **While he tests, the rest (Dec 16, 19:07-19:30, his picks):** "what else do we have left to polish in my mod that you can do in the
  meantime?" - **all four**: the Easter eggs and the High Hrothgar room, the Spellsword polish, the old leftover bugs, the test kit /
  icons / workshop. The eggs **Retheme the four** (each quest's five steps and mechanics kept, rewritten for its class now - Necromancer,
  Battle-mage, Alchemist (its spells and acid, no flasks), Spellsword - each ending in today's wonder); the hints **Text only** (the
  altar's Whispers tab, no voice - Felldir gone); the imbued weapon **Element along the edge** (any weapon carries its element on the
  blade, as the Rapier does); the Spellsword round covers **Touch spells' looks, Rapier moves, How imbue feels** (he hasn't tried it
  yet: polished by the rules for his test).
- **The Easter eggs remade, the wind (Dec 16, 20:01-20:40, his picks):** "I want to remake the Easter eggs for the wonders so they fit the
  weapons better" - the Greatblade **The Ossuary** (Death-Mark the dead on the bone-ground for 6 bones, your undead hold the altar, 3 bone
  pillars struck with the scythe in rune order, Soul Rip 20 souls, slay the old Bone Colossus after its 3 chains), the Dragon Slayer **The
  Forging** (5 blade shards from their guardians, heat it with 5 imbued kills of each of the six touches, quench at 3 rune-stones in order,
  40 blade kills untouched, Thorgar with the blade alone), and **BO3 build steps** for the other two: the Javelin **Rebuild the Spear** (3
  falling dragon-spine pieces caught at night; the ice-bound spearhead melted with fire then shattered with frost within 20 s; 30 spell
  kills on the glowing ring; 4 spirit-stones struck with spells in order; the Spear's Ghost, hurt only by an element it isn't wearing) and
  the Catalyst Wand **Craft the Wand** (3 pieces of blackened wood at night; 4 Dwemer brass fittings, each guarded; six brew-wrapped dead
  killed with their own spell fill the glass ball; the braziers' formula with your spells; the Matriarch, never the same brew twice). "The
  wonders should be able to complete at any of the echo alters once 6 are free with 1 text hint to start the steps and a hint once a step
  is completed." The wind: Gale Touch from his preview (tools/galepreview.py) **Build it as previewed** - the palm strike's rushing
  streaks and kicked-up dust, and air swirling round the palm in place of the frost hand art.
- **What's left before his playthrough (Dec 16, 20:41-20:50, his picks):** the workshop retired; while he tests, **all four**: the other
  five touch spells' palm strikes remade like the wind (fire, frost, shock, sun, arcane - preview first), **12 Magic-menu models** (the
  Spellsword's six touches and the Necromancer's six summons - my ElevenLabs prompts, his pictures, built like tools/spellrefmodels.py),
  **coloured icons** (one test icon first for his look in game), **Echo Altar trials** (polish and the redesign he had as an idea); for
  release: **Requirements list** and a **Co-op test** (two PCs, a friend). Not wanted now: the full zip, the Nexus page text.
- **The Echo Altar trials redesigned (Dec 16, ~21:00-21:30, his picks):** **Redesign them** - "random from a pool of 12 different quests
  4 at each alter then the dragon priest fight"; the draw **No repeats till all used** (each altar draws 4 the others haven't had, the pool
  refills when all 12 have come up); failing **Retry right away** (progress reset, the trial can start again after 30 s the same night);
  **All at night**; the Seals gone - **Priest comes after** the fourth trial. The twelve: **Hold the Light** - "I like the soul box trial
  within the ring but the ring needs to be a 3D 4k floating circle of runic symbols attached to a spectral band that fills up smooth the
  closer the trial is to being completed" (kills inside the ring fill it); **Purge the Rot** (corruption nests round the city spawning the
  dead - destroy them); **Defend the Altar** (90 s, the altar has health, the dead go for it); **Capture the Stones** (3 runestones, stand
  in each 20 s while the dead rush you, step out and it drains); **Shoot the Totems** (6 small glowing dragon skulls on roofs and walls -
  hit each with an arrow, spell or throw); **Blood Moon** (90 s, red sky, a dense fast wave, no health regen); **Spirit Ravens** (8
  spectral ravens circling the city - shoot them down); **The Wraiths** (3 wraiths hurt only in the altar's light); **The Marked One** (an
  elite carrying an altar stone flees - kill it before it escapes); **Altar's Challenge** (25 kills under a random rule: class weapon only,
  spells only, or without being hit); **Carry the Souls** (kills drop a soul, carry it to the altar, a hit drops it); **Echo Shards** (kills
  sometimes drop a shard that fades in 10 s - grab 6). "give me more options to choose from that are easy to make in skyrim and feel like
  bo3" - the last eight were his picks from my second list.
- **The Echo Altar's freeing remade (Dec 16, 22:53, his picks):** "I also want to remake the echo alter free animation to something that
  matches its new look" - **Mix, from a reference** (my prompts, his ElevenLabs pictures, the animation built from them), **None - all new**
  (the six stones' lightning, the green explosion, the golden rune circle and the motes all go), **About 10 s**; the freed idle **Runes glow
  steady** (the dark-blue runes lit and breathing slowly); "before the echo alter is freed make the color of the echo alter dark green to
  make it look cursed then play the freeing animation and its freed idle. Change the echo alter compass and map icons to match the colors
  of a freed and a cursed alter" (cursed: dark green runes and icons; freed: dark blue).
- **His ElevenLabs references, all in (Dec 16, 22:52-23:05):** references/eleven2/ - the Spellsword's six touches and the Necromancer's six
  summons (Magic-menu models), the trial pieces (rot_seal, trial_totem, trial_runestone, trial_markedstone, trial_echoshard, spirit_raven,
  fx_wraith, fx_nightbeam, fx_bloodmoon), the egg pieces (egg_bonepillar, egg_colossus_chains, egg_spineshard, egg_spearhead_ice,
  egg_spellring, egg_spiritstone, egg_blackwood, egg_brassfitting, egg_brazier, egg_bladeshard, egg_quenchstone), tablet_of_mysteries and
  altar_free_1..4. "If you can make the 3D in game version look just as good as the reference I will be very happy. Please dont make any
  mistakes so we can get this done more efficiently." His picks (23:05): the altar **Light only, keep my altar** (the approved 4K altar
  model kept; the pictures give the green-to-blue light, cracks, motes and timing); Blood Moon **Add the red moon** (a big red moon low over
  the city with the red sky); the night beam **Yes, replace them** (every arriving zombie comes down in fx_nightbeam's beam); order **Altar
  first**, then the trials, eggs and menu models - each batch previewed beside his pictures before it goes in game.
- **The altar's stones (Dec 16, 23:10-23:18):** "write me a prompt for a new center stone you can make that matches the rest of the alter better
  also for the smaller floating rune stones above the pillars" - his pictures references/eleven2/altar_runestone_1..6.png ("6 different rune
  stones for the pillars so float and slowly rotate") and altar_heartstone.png; the heart stone's centre had Skyrim's dragon logo - "Ill send
  another one" - the new one (23:19) a winged dragon of our own in the rune circle (the logo one kept as altar_heartstone_logo_unused.png); backs **Same carving, mirrored**. Lit by the altar's state (green cursed, blue freed).
  The freeing preview (23:22): "make the new freeing preview higher quality and make the floating stones rotate faster during the animation
  the speed up and slow down to the idle should be smooth. the color change needs to look smoother with smaller higehr quality particles and
  visual effects so it feels magical" (tools/altarfreepreview.py: a soft front climbing ground to stones, fine embers and motes, the stones
  eased up to their peak spin and back). Then (23:54): "make the center stone a little smaller and it should be floating bobing and rotating
  slowly with the stones above the pillars" (150 tall, floating, bobbing, turning slowly and speeding up with them). Then (Dec 17, 00:56): "In between the stones
  textures look stretched can you blend it better?" - each stone's side wall now its own texture strip (tools/altarstones.py): plain rock
  of the stones' own (the rune stones' clean patch, two samplings mixed so no repeat shows), tinted to the rim's colour, blending into the
  face's own edge pixels at front and back; the rim a real wall (half the middle's thickness), not a knife edge. (01:31): "Perfect that's done and approved" - the stones and the freeing **approved**; next: built into the game. (01:32): "Those particle effects look the best you've ever
  made I would love to utilize those extremely high quality particles in other areas of my mod" - his picks: the same particle style
  (made as real in-game particles to match the preview) also for **Trial pieces, Spell and weapon impacts, Weapon looks, Easter egg
  pieces**; tonight **Yes, build and install** (built while he sleeps, installed with the game closed, he tests tomorrow). Built (Dec 17): the seven stones
  (tools/altarstones.py game: shrine/heartstone.nif at z 187 spinning 5, shrine/runestone1..6.nif on the columns), the altar's light set
  each frame from src/Shops.cpp AltarLook (green cursed, the front climbing platform 0.3 s -> heart 1.3 s -> stones 1.75 s+, the flare at
  the 3.25 s burst, the freed blue breathing over 4 s - only glow-mapped shapes), the freeing 9.5 s (no lightning, no green blast, no golden
  rune circle, no wayshrine beam), the stones' spin eased to ~30x and back; its particles real Skyrim systems (tools/altarfx.py:
  shrine/cursemotes.nif held, shrine/freemotes.nif freed, fx/altar_wake / altar_converge / altar_freed placed by AltarFxAt; psysgraft
  now takes `once`, `max`, `pointn` + `radial`); the compass orb and map icons dark green cursed, deep blue freed. (Dec 17, 09:30-09:55): "show me a preview of first
  discovering a cursed echo alter and the sound effects for the cursed and freed idle sounds and freeing animation sounds" - his picks: the
  discovery **Something new** -> **the stones assemble** "and include the center stone in the animation along with the small ones" (the
  seven stones lie fallen on the platform, lift one by one, float up to their places and light green as each locks in, the heart last;
  tools/altardiscoverpreview.py); sounds **New ElevenLabs sounds, I make them** (flow "Echo Altar sounds", build/altarsfx/: discover,
  cursed idle loop, freed idle loop, freeing - 2 takes each); idle **two different loops**. Then: "I need the audio to match the visuals on
  the echo alter so it lines up like the glow pulsing in rhythm with the idle sound and the freeing and idle sounds for cursed and freed" -
  tools/altarsound.py: each idle loop's loudness drives the glow, the freeing's burst lands on the sound's hit (3.28 s), the stones lock in
  on the discovery sound's thuds; src/AltarSync.h carries the same curves into the game.
  The freeing with its sounds **Keep** (Dec 17, ~10:45). The discovery (10:29): "add something to the start before that animation kind
  of like the rising out of the ground but cleaner and higher quality particles and effects also make the stones glow green as they
  travel through the air and glow brightest when set on in their place also make the movement for the stones as smooth and clean as
  possible and make them have a green trail" - his picks: **Platform, then pillars** rise (the platform first, then the pillars out of
  it one by one), **About 4 s** before the stones lift, its sound **New ElevenLabs sound** (my prompt, he makes it). Then (10:58) "Can you use 11labs to get the sounds yourself please?" - made by me
  (build/altarsfx/rise_a/b; rise_a used). (11:23) "make the reveal animation activate when a player reaches within 10m of the echo alter"
  (kRiseNear 700); and the red blast in front of Riverwood's inn on a new character: Embry (a placed NPC whose record is summonable) was
  put away as a "masterless summon" - only references made in play (FF......) count now (src/Classes.cpp).
  (12:50) "That is absolutely perfect. That's exactly what I want for the Echo Altar" - the discovery (rise + assembly + trails) **approved**.
  Next, his picks: "lets do them all A-D don't forgot any of them" - after the altar's in-game build (installed **as soon as it's built**),
  preview all four batches: trial pieces (+ Blood Moon's red moon, the night beam), the 11 egg pieces, the 12 Magic-menu models, and the
  five touch palm strikes (fire, frost, shock, sun, arcane) - each beside his pictures, in his altar-particle style.
  (13:15) "continue with the rest I want to build and include the visual effects for magic and abilities with the new particle textures
  you made, because those look really good. next to A, and then do B, C, and D." - every magic and ability effect in these batches made
  with the altar's particle style (fine motes, sparks, dust - tools/altarfx.py's kit), A then B, C, D.
- **Batch A, round 2 (Dec 17, ~15:00, from trial_preview.mp4):** none approved - "They all need more work". Solid pieces (rot-seal, totem,
  runestone, marked stone, echo shard): **Shape doesn't match picture, Textures blurry or flat, Glow / magic too weak, Missing the picture's
  effects**, and "In between the objects faces need to look more like what the object is made out of" (the side walls their own material, not
  a smear). Raven and wraith: **Look flat, not 3D, Raven needs flapping wings, Wraith needs to move / drift more, Smoke and particles too
  weak**; the raven **Bigger (about 1.5x)**. Runestone and marked stone runes **Brighter, like the picture**. Beam and moon: **Beam too plain,
  Beam ground impact weak, Moon too flat, Moon needs the red sky / clouds**. All nine: "Use the altars particle style more and instead of
  drawing on the reference image on the model actually make the assets for it so other players can see it and it overall looks better 3D" -
  the magic in a picture (mist, flame, fire at the base, smoke) made as real 3D effects and particles in the model, never left painted on.
  How (his picks): the five solid pieces "Anything that will get you 100% identical to the reference image"; the raven **Our own raven
  mesh** (a modelled body and two jointed wings that really flap, spectral blue feathers lit at the edges, a wispy trail); the wraith
  **Skyrim ghost body + our mist** (the zombie's own body a see-through violet ghost, its lower body fading into swirling violet mist and motes).
  Hunyuan3D on his PC: **"Don't use my PC, find another way"** - the solid pieces built by hand here from his pictures.
  Round 2 (tools/trialsolids.py: rolled-wall volumes, a cut crystal, the totem's turned drum, a jointed raven, wraith mist on a ghost
  body, crackling beam, sphere-shaded moon with drifting cloud) - "they all still need more work the sides of the 3D models look even
  worse than before and the beam for enemy spawns has a hard cut on the bottom of the visual when it goes back up into the sky"; the
  totem's skull **Skyrim's dragon skull** (meshes\clutter\deadanimals\dragonbonesskull01.nif or the mounted one, violet eyes, runes and
  flame added on it). Then (his picks): the runestone, marked stone and rot-seal **Keep my shapes, Skyrim rock on sides** (Skyrim's own
  high-res cliff/rock texture on the sides in place of the made-up rock); the beam's foot **Soft fade at the foot** (fades out softly as
  it lifts, embers falling from it); still to work: **Raven body/wings, Wraith mist, Beam lightning/ground** (the moon and clouds kept).
  His notes on those: the raven **Body looks like a blob, Too see-through / faint, Wings too stiff / flat** - "the first raven you made
  was closer to what I want" (his picture's own feathers on the parts, as round 1); the wraith mist **Too blobby, Should trail behind** -
  "I allso dont see the enemy model in the preview" (the preview must show the ghost body); the beam **Bolts too straight / like lines,
  Needs the dark smoke** (his picture's dark red smoke round it).
  Round 3 reel (Dec 17): **Beam + moon approved**. "The stones totem and shard all look strange in between and I can't see the back of
  the shard make sure the Shape on the front is the same on the back and make the in between the 2 faces thinner so it's not protruding
  out of the model." "The birds wings are separated and makes a line in the wings. The runic symbols and marks should be engraved instead
  of flat and make the dragon skull needs to sit better on the pedestal with purple flames in the eyes not the sparks".
  The beam's colour (Dec 17, 15:26): "Can you make the enemy beam a dark green color so it matches the cursed echo alter theme" - from
  the red/green clip, his pick: "Make the green the normal enemies and the red bosses and elites" (fx/night_beam_green.nif for the common
  dead, fx/night_beam.nif for elites and bosses - the red lightning strike no longer used for their arrival).
  Then (16:23): "Also remove the fog behind the beam or make it look better with higher quality like the echo alter particles" - the
  smoke cards removed; fine wisps and motes in the altar's style climb round the column (beam_systems).
  Round 3b (Dec 17, 16:51): **Beam look, spirit raven ("Those are perfect"), blood moon approved.** The beam: "come down a lot faster,
  like a lightning strike, and then slowly rise up. And the lightning should disappear as soon as it touches the ground. So it's just the
  beam and the particles that go up." The totem: "the dragon skull to be in the same position as the one in the reference image. With the
  whole skull showing", "the runic engravings in a better place on the dragon skull", "the flaming eyes should look like the one in the
  reference image", and "The dragon bones are also translucent, like I can see the eyeball effect through the dragon bones, which I
  shouldn't be able to." The runestone and the Marked One's stone: "the bottom of it and the side of it looks like you picked up some of
  the visual effects in the reference and put it on the model ... when it should be the clean stone and then the visual effects on top";
  the echo shard "part of it on the corner on the left side of it is black". The wraith: "if there's a wraith enemy in Skyrim we can use
  for that base and just change the color and visual effects to purple, that could be cool."
  Round 3c (Dec 17, 17:29): **approved - the moon, the wraith (Skyrim's Wispmother, his pick, violet), the spirit raven, the echo shard, the
  Marked One's stone, the runestone, the dragon-skull totem, and the seal** - but "The Purge the Rot seal should be green because that's the
  curse's color". The beam: "it's a little bit too fast and you can't even see the lightning bolts. So make the lightning bolts stay with
  the beam and slow it down a little bit. It also just looks like the picture of the beam with a pulsing red outline. Can you make the beam
  actually real instead of just painting it on? So what the beam looks like should be real, like visual effects." (This replaces 16:51's
  "the lightning should disappear as soon as it touches the ground".)
- **The rot-seal's own dead (Dec 17, 17:36, his picks):** "enemies are supposed to be coming from them, not a part of the night enemy
  waves. It should be in addition" - **Both** (a ring on the ground 5 m round the floating seal, and each of the dead walks out of a
  small portal on it), **Only from the seal** (no beam from the sky), **Extra, don't count** (never counted toward the night's waves).
  Built (b4bb56f1): every trial's dead are extras (Spawned::extra, Director WaveAlive) - they never hold a wave up, take its places or
  count in it; the seal's rise 2-4.5 m from it with no beam (RaiseTrial a_quiet). His looks (17:50): the ring **Band of mist** (no line on
  the ground: a low band of the curse's green mist and fine motes turning slowly round the seal at 5 m - fx/rotseal_ring.nif), the
  portal **Green flare + smoke** (a burst of green embers, then dark green smoke rolling up; the zombie walks out of it 0.6 s in -
  fx/seal_emerge.nif; black can't draw, so the smoke is the curse's darkest green); **Preview, then install A**.
  From clip_sealring.mp4 (18:10): **Approve, install A**; the real-effects night beam **Approved**. Installed with the game closed
  (Dec 17, ~18:15): build 15dc7af's plugin and all of batch A's models and textures (D:\un_tmp\instA). Next: batch B (the 11 egg pieces).
  Batch B's effects (18:25, his pick): **Copy from pictures** - each egg piece built clean, and the effects drawn in its picture made
  as real particle effects in the altar's style (his pictures already in references/eleven2/egg_*.png).
  The three pictures with Skyrim's dragon emblem (spell ring centre, quench stone plate, brazier front): **Our winged dragon** (the
  altar heart stone's own dragon carved there instead). Review: **One reel, all 11**.
  Clean pictures (18:40, his pick): **Yes, all 11** - ElevenLabs edits of each egg picture with its effects removed (flow "Egg pieces
  without effects"; he picks each file from D:\un_tmp\egg_refs in the upload widget), the models built from those.
- **Batch B, round 1 (Dec 17, 19:40-21:37):** built from the clean pictures (tools/eggpieces.py flat pieces with their original's light,
  tools/eggturn.py the round ones, tools/eggpreview.py the reel). His notes, item by item, in notes/eggs_batchB_round1.md: "All of these
  models need to look amazing from every single angle" - the slab sides between the faces (too thick, a black or blank band) and detail
  "just drawn on" fail everywhere; only the blade shard is close ("Other than that, that looks perfect"). His picks for round 2: **Real
  geometry + depth** (the real shapes modelled - brass teeth and clamps, chain links, basin, ring, the ice block with the spear inside it -
  and the rest raised from a depth map of his picture; thin edges, no slab sides); the bosses Spear's Ghost, the Matriarch and Thorgar
  **Skyrim creature + effects** (each a fitting Skyrim enemy recoloured with our particles - which creature asked first); also a
  **Bone-ground marker** (scattered bones and violet mist by the altar, the Ossuary) and the **Brew-wrapped look** (each of the six dead
  wrapped in its brew's fine particles). The bosses' bases (his picks): the Spear's Ghost **Dragon Priest, spectral**, the Matriarch
  **Spriggan Matron**, Thorgar the Skulltaker **Dremora Valkynaz**.
- **The seal floats; pieces on walkways; sounds tracked (Dec 17, 18:22-18:23):** "make the seal bob up and down slowly while it's
  floating" (40 units up, 10 up and down over ~5 s); "the placement for them in the game should be along, like in the middle of walkways or
  paths, so it doesn't phase in anything and that there's space" (Curse.cpp ClearSpot: nothing within 2.5-3.5 m at knee and head height,
  open air above, level ground - used for the seals and runestones, and for every ground piece placed from now on, the egg pieces too);
  "We're also going to need sound effects for all of these models that we're finalizing. So make sure that you keep track of which assets
  need sound effects" - notes/sfx_needed.md, a row for every approved model or effect.
  Installed with the game closed (Dec 17, ~18:36): build ba5c39d's plugin (the floating, bobbing seal and the walkway placement).
- **References without effects (Dec 17, 16:51):** "In the future, let's make the reference images not have the visual effects, and I will
  describe the visual effects that I want for the items." Every prompt I write for a model's reference picture asks for the bare object on
  a plain backdrop - no glow, fire, mist, smoke or particles - and he describes the effects in words.
- **Every view from ElevenLabs (Dec 18, 15:08):** "In the future let's make the 11labs generations front, back, and sides so we don't
  have to work as hard on the models" - every model's references come as front, back and side views (plus top where the shape needs
  it), each bare on plain grey with no effects; the model is carved where the views agree and each face textured from its own view.
  For the four still to fix (Dec 18, his pick **You make them**): side views of Voice of the Mountain, the Keyhammer, the Arcane Maul
  and Whisper Edge made by me from his pictures (flow "Hammer and Whisper Edge side views"), the head sides **Like the side views**.
  All four side views **approved** (references/views/*_side.png; upscaled 4x into build/views). Built (tools/outlineweapon.py SIDEVIEW,
  side_profile, side_view_texture, cross_plate): the depth at every point along each weapon read off its side view and every wall
  textured from the side view itself (colour matched to his front picture); a hammer head's top and underside walk into the head's own
  metal; the Keyhammer **crossed** - its front fins a plate and the side view's fins a second plate across it at the handle (a box
  between the two views read as a flat mushroom); the Arcane Maul's glow only on its blue-drawn runes (GLOWMODE 'hue'), its iron plain.
  His review (Dec 18, ~15:58): Whisper Edge (reel #17) **approved**; "the rest look pretty bad. The detail on the weapons look painted on and
  unrealistic and the heads look too blocky or don't make sense with the model" (Voice of the Mountain, Keyhammer, Arcane Maul); install
  **Not yet**.
  Then his picks: Whisper Edge **Yes, install it now** - installed with the game closed (Dec 18, ~21:07 UTC: tablet/whisperedge.nif and
  its nine textures); the three hammers **Skyrim hammer heads** (start from Skyrim's own sculpted warhammer and mace heads - real 3D
  carving - reshaped toward his picture and recoloured; no more heads built from a flat picture).
  His picks from the clay sheet of Skyrim's 18 heads (Dec 18, ~16:20): Voice of the Mountain **3 Dwarven warhammer**, the Keyhammer **17
  Orcish mace**, the Arcane Maul **3 Dwarven warhammer**; the finish **Skyrim carving, my colours** (Skyrim's sculpted head and its own
  normal map kept, recoloured to his picture's iron, bone and rune colours, his runes cut in). Skyrim-derived textures stay git-ignored.
  Built (Dec 18, tools/skyheads.py + tools/modelconv/headgraft): Skyrim's head cut off its haft, sized per axis to his picture's head and
  seated on our approved grip, its colour map recoloured to his picture's head colours, Skyrim's normal map kept. His picks then:
  heads **Approved as they are**; **Make them differ** (Voice of the Mountain wider, the Arcane Maul a taller, deeper block); runes
  **Cut your runes in**, then their places **Voice: on the front of the head** (two bands across front and back), **Maul: on the front
  of the block** (a column), **Keyhammer: on the shaft collar** (a ring on our grip's collar, its old key pattern worn smooth); glow
  **As in each picture** (Voice pale blue-white, Maul blue, Keyhammer green), **Soft, breathing** (fxbreathe). The old heads' outside
  effects dropped (shaped round the old outlines). **All approved**, installed with the game closed (Dec 18, ~22:16 UTC: the three
  nifs and their _sky_ and Keyhammer grip sheets). Next, his pick: **New ones for the new heads** - an outside effect each, its own
  idea, previewed first. The nifs hold Skyrim's geometry and stay uncommitted (like the _sky_ sheets).
  His picks for them (Dec 18): Voice **Mountain wind** (snow motes and pale wind round both drums), the Maul **Arcane crackle** (blue
  motes and fast filaments over the head), the Keyhammer **Iron sparks** (fine green sparks off the flange tips, more in a fight; no soot)
  - tools/weaponvfx.py, born on the Skyrim head itself ('drums', 'skyhead', 'fltips'). From the reel: **All approved**, installed with the
  game closed (Dec 18, ~22:30 UTC: the three nifs).
- **Release: Skyrim's own assets ship (Dec 18, 17:52):** "technically it's a Skyrim mod, so I don't see the issue there" - Skyrim's own
  meshes and textures (edited) ship in the release; they stay out of the public GitHub repo only (git-ignored) and the release zip pulls
  them in from the build. Before release: check every Skyrim-derived file against the vanilla/DLC archives only (my extractor reads all
  of his Data BSAs, so another mod's override could have slipped in), and keep other mod authors' files (Mihail, EmbersHD) as requirements.
- **While he tests (Dec 18, ~18:00, his picks):** **Magic-menu models, Touch spell palm strikes, Egg pieces round 2** (with the three
  bosses' looks). Menu models (tools/spellrefmodels.py, from references/eleven2/spellsword_*/necro_*): **All approved** - "none of them are
  3D but ... there is no option to view or rotate spells models in the inventory these should be perfect"; their motion "like a ripple or
  water" - his pick **Each element its own** (no warping: flame flicker, frost glint, shock flash, sun pulse, arcane orbit, gale rise,
  the undead's violet breathing); then "Stop making them spin ... keep them flat. Face up, because that's the way they would be viewed"
  (flat cards facing the viewer). Their spells now point at them (gen_esp: sm_spellsword_touch_<k>_1, sm_summoner_undead_<k>_1).
  Palm strikes (tools/touchfx.py, preview tools/touchpreview.py): Flame **Flame jet + embers**, Frost **Rime shards**, Shock
  **Thunderclap** (one bolt from the palm, Gun::LightningArc), Sun **Sunflare rays**, Arcane **Arcane filaments** (blue); the hands
  **Yes, each its own** (<elem>_hand.nif); flown like the Gale's gust (src/SwordSpells.inl SwordPalm). Preview sent; not installed.
  Egg pieces round 2 (built Dec 17-18, reel sent Dec 18): approved - blackened wood, blade shard, bone pillar, quench stone, chain, spine
  piece, spirit stone; to fix (notes/eggs_batchB_round1.md) - the brass fitting redone ("textures look stretched ... doesn't look like
  the reference"), the brazier's legs and its hanging trinkets removed ("they look like they're floating"), the chain stake's chain
  really wrapped round it (not painted) and its black strip between the faces, the spearhead's black strip, three spell-ring runes not
  glowing; "the faces ... flush and even with no gap in between them or super blurry textures. It's got to be fitted." The bosses: the
  Spear's Ghost **Pale spectral + element aura**, the Matriarch **Six brews swirling**, Thorgar **Golden-fire champion**.
- **His playtest, Dec 17 (23:11-23:23), item by item in notes/playtest_dec17.md:** the altar's rise silent, runes teal not green, no
  particles, the heart stone's sides thick and smeared ("4K, high quality, just like the Echo Altar base, which looks fantastic"); the
  Catalyst wand's charge bar (unlimited: no bar), smeared round its crystal; "all of our models need a fine polish so that they're all
  consistent"; every modded model centred over its inventory card; Gale Touch no visual; Arcane Touch's attack red (make it blue); the
  Rapier: his picks - light attack casts the spell in the other hand, ANY spell, **Both, by spell type** (projectiles fly from the
  blade, touch and the rest burst on the hit; the blade wears the element), plain steel with **No effect at all** when the hand is
  empty, heavy **Elemental wave** (a sweeping slash throwing a wave of the held element in a line ahead), its blade effect from hilt to
  tip with no hard cut, the inventory showing the tier you have, the model from **a new picture** (my prompt, bare); the Sickle's
  inventory model (no effects, inspect moving it not turning, scale, centring) and its "undefined" description.
- **Every weapon's effects remade in the altar's particle style (Dec 18, 00:23):** "we should remake the weapon visual effects for all
  of the weapons in my mod with your new skill making those 4k very high quality particle effects with the motion visuals also update the
  Dragonborn cloak with the updated VFX. The goal here and what I've been trying to do for the past month is give my mod extremely high
  quality and satisfying visuals with well structured gameplay. This has potential to be a big hit on nexus I'm shooting for 1mil+
  downloads". His picks: the ideas **Mix** (he marks which keep their approved idea, rebuilt in the new quality, and which get new ideas),
  **All at once**, review **One big reel**, the Dragonborn Cloak **Keep its idea, new quality** (its fire-embers drifting up round you).
  The Rare Tablet weapons stay plain (his Dec 16 pick). The Rapier's new picture prompt (Dec 18): "a simple but cool design with a blade
  thick enough to give it cracks and cool visual effects inside the model as well as around the outside of the blade". ElevenLabs makes
  images, video and sound - no 3D models (checked Dec 18). Then (01:05): "All of the above ask as many questions as you need don't
  assume anything and always show preview of final draft for approval" - every weapon a new idea, his 30 picks in
  notes/vfx_remake_dec18.md (Inside + outside, calm idle / flare in fight, class tiers as now, one reel beside his pictures).
- **Reel 1 of the remake (Dec 18, ~02:30, his picks):** **Good direction, go stronger** and **Inside glow missing** (light the cracks, runes and
  glyphs on the models too) - "Make the particles very fine tiny in larger quantity without costing a lot of fps I also like the motion blur
  when the particles are moving. The effects need more oomf now"; the mist effects **Both mixed** (thicker mist plus fine particles); the
  Dragonborn Cloak **Keep, put in game**.
- **Flat heads; polish every model (Dec 18, 02:40):** "some of the weapon models head of the weapon looks flat like a pancake but the handle is
  the size it should be. Make sure ALL of the weapon models get a polish to make sure they look as good as possible".
  His picks (Dec 18, ~03:00): the flat heads (Soulrender, Mace of the Bound, Hagraven's Fetish, Arcane Maul, Keyhammer, Voice of the
  Mountain, Sealbreaker - measured far thinner than their handles) **Real 3D heads** (each head a solid shape - block, ball or flanged mace -
  with his picture's detail on every face); the polish for every model **Smeared sides, Sharper textures, Edges and points, Turntable reel of
  all** (no effects, for him to mark). He asked whether Blender (and "Obsidian") would give higher quality - asked what he means first.
  His picks (Dec 18, ~03:15): **Yes, use Blender here** (Blender 5.3.1 as the bpy module in the workspace, headless - not his PC) for the
  flat heads and the polish; "Obsidian" = **the Obsidian notes app**; the effects: "Make the new effects in blender".
  Then: Blender effects **Both** (simulated fire/smoke/sparks/frost rendered into sprite sheets the game's particles play, and modelled
  effect meshes animating on the weapon); Obsidian **Make a vault folder** (linked index, a page per weapon, to-do checklists, put on his PC
  when connected); order **Everything at once** (flat heads, the polish of all models and the Blender effects together, one turntable reel).
  (02:58) "I'm going to sleep so let's get all this done tomorrow" - stopped there; nothing of reel 2 installed (not approved yet).
  Built (Dec 18, 09:31-, his "Alright you can start now"): the 7 heads given volume (tools/outlineweapon.py HEAD3D/head3d: the head pushed out
  by a distance-from-outline field with a round bevel; Soulrender and the Bound turned again round the shaft as flanges); the broad blades
  given a blade's section the same way (Grief Blade, Windcutter, Glacier, Storm Blade, Sacrifice, Eclipse, Mistblade, Nightcaller); every
  weapon's sheets sharpened once (tools/polishall.py); the Rapier rebuilt from his new picture (references/eleven/04_v2.png - "Element in the
  cracks": its cracks lit in the held touch's colour in game, src/WeaponFx.cpp, dark with no spell; its particles per element, _el<n>);
  Blender's own fluid solver (Mantaflow) fails in the bpy build here, so fire, smoke and mist simulated by our own solver
  (tools/c/fluid2d.c, tools/blendfx.py) into sheets the particle kits play (bl_fire/bl_smoke/bl_mist); real ice crystals modelled in
  Blender on the Rimewick's heads and Eclipse's frost edge (tools/blendcrystals.py); turntables rendered in Blender's Cycles
  (tools/blendturn.py); the Obsidian vault (tools/vault.py) on his PC at D:\The Curse of Alduin - Vault.
- **His review of the Blender turntables (Dec 18, ~11:00, his picks):** models "Some need work" - "A lot of the models look unfinished or
  refined like the side view shows a hard line from the hilt to the blade and the blade needs to come to a sharp edge since it's a blade and
  the handle should match the blade so it looks like a real usable weapon" - **Every bladed weapon** (tools/outlineweapon.py SOLID/solidify:
  the blade a ground section to one keen edge, the guard/fittings as thick as the turned grip with real side walls, a short ramp between,
  the lathe grip's end rings kept off the guard); the hammers (Voice of the Mountain, Keyhammer, Arcane Maul) **Still too thin / flat, Sides
  smeared, Edges too soft / blobby, Shape doesn't match picture** (true blocks on the picture's outline, walls folded from the picture's
  own material); the Ward-Shield's Skyrim emblem **Yes, our dragon** (the heart stone's winged dragon in the emblem's glowing gold -
  tools/shielddragon.py; his picture's emblem kept in build/wardshield/up4_skyrimlogo.png). The simulated fire/smoke/mist **Needs more work**:
  **Too soft / blurry, Motion looks wrong, Shape looks boxy, Want a different approach** and "The shape of the effect needs to match the
  model for exterior effects not individual small effects placed on the model" - then **Bring back the shaped ones** (the outside effects he
  approved Dec 15-16 - the Bane's spirals, the smoke bands up the scythe and greatblade, the edge wisps - textured from Skyrim's own fire,
  smoke and mist upscaled and sharpened; fine sparks and embers stay particles), motion **Too fast / jittery, Not like real fire, Loops
  visibly** and "Make the VFX 60fps". Install: **Wait for my notes first**, then **Start the fixes now**.
  Built (143c06aa): every bladed weapon made solid (SOLID/solidify), the three hammers true blocks, our dragon on the Ward-Shield
  (tools/shielddragon.py), the shaped outside effects back (_ext and the class tier wraps kept; tools/weaponvfx.py keeps only motes and
  streaks as particles) with Skyrim's own fire/smoke/mist detail (ext_textures skyd; build/skytex from his game, never committed - those
  ext tiles are git-ignored) flowing 1.7x slower (EXT_SLOW). His review (Dec 18, ~13:50): the shaped effects **All approved**; models
  "Some need work" - **Hammers still off** and "11,14,17,30 need work on their models" (Piston Lance, Voice of the Mountain, Whisper Edge,
  Arcane Maul; plus the Keyhammer). Installed with the game closed (Dec 18, 18:52 UTC): 274 models/textures and the plugin of build
  ef8f5bc7 (no src change since) - everything except those five, which stay as they were in his game until fixed.
  His notes on those (Dec 18, ~14:00, his picks): the Piston Lance and Whisper Edge **Shape doesn't match picture, Sides or textures
  smeared**; the hammers **Head too deep / boxy, Spikes and horns look wrong, Side walls look bad, Head not like the picture** - approach
  **Hand-model each head** (each hammer head shaped as a real 3D block in Blender - faces, bevels and spikes - with his picture's detail
  projected on).
  Built (Dec 18, ~14:30): Whisper Edge's outline taken fresh from its picture (the old one had lost the blade's steel edges - backup
  references/whisperedge/outline_dec15.png); the Piston Lance turned round from the spearhead's foot to the butt (housing and valves
  included, the picture's gaps painted as shadowed brass - build/pistonlance/up4_orig.png kept), its steam valves on the turned shape;
  the hammers: each head's outline cleaned to straight runs and crisp corners (references/<key>/outline_dec16.png kept), the head a
  block half as deep as it is tall (SOLID depth 0.5-0.55) with straight walls and a crisp chamfer, only the thin horns and spikes round in
  section, and the walls their own shape `<name>_side` in a plain forged-metal tile cut from the head's own metal (side_texture); the
  Arcane Maul's drawn blue halo taken off its iron (build/arcanemaul/up4_glow.png kept) - its glow is its shaped effect's job.
  From the five's turntables (Dec 18, ~14:05): the Piston Lance **approved** and installed (game closed, its model and textures);
  Voice of the Mountain, Whisper Edge, the Keyhammer and the Arcane Maul "need work": the hammers **Head shape still off, Sides look bad, Spikes or
  horns wrong, Textures blurry or smeared**; Whisper Edge **Sides or textures smeared, Handle / guard looks wrong**; the Arcane Maul
  **Plain iron, no blue**. Seen in the turntables: the walls' tile is a blurred blotch with a visible crossfade, and the Keyhammer's head is
  an openwork fan of fins and bone horns, not a block - one front picture can't say what the sides are.
- **The menu selection, soft UI sounds (Dec 19, 20:37-21:16, his picks):** "the menu selection look needs some elevation so it matches my
  mod better" - **Stone plate** (a carved bar of his title stone behind the chosen word, chamfered ends, a lit groove and two rune notches,
  its cracks breathing with the logo - tools/menuplate.py, assets/ui/menu2_plate*.png), the word **Silver, lit green**, **Slides to the
  word**, **Word steps right**, **Sound on move**; previewed, not yet installed. Then: "Remove the wind sound effects and only have the
  menu music. Also for the UI sounds I want it to be like Elden ring where it's very soft and subtle UI sound effect for all the UI in my
  mod" - the wind bed gone (Audio.cpp MenuMusic); a **New set, ElevenLabs** (25 sounds, ui_soft_*.wav: menus and inventory, the altar and
  essence, combat feedback, the night countdown), muted and quiet; the menu's move **Part of the soft set**. Sampler build/softui.
  Then (22:50): "I don't like this sound batch they don't go together very well. Make them satisfying and sound like the sounds are in a
  pack with the same theme. High quality modern sounds nothing tooney or annoying" - his picks: the pack **Cursed echo** (muted stone taps,
  short haunting reverb tails, faint breathy whisper-air, one shared prompt style) and the big moments **Clearly bigger** (level up, tier up,
  countdown's last second, NEW/CONTINUE, the tally, shout ready, essence spent); all 25 remade and run through one chain
  (tools/uisoundglue.py: one shared synthesised reverb, the same EQ and loudness per class) into the same ui_soft_*.wav names.
  His verdict (23:03): "PERFECT" - installed with the game closed (build c0e8f8e's plugin, the two plate pictures and the 26 sounds).
- **Every sound eased in and out (Dec 20):** "make sure all the sound effects in my mod fade in and out so it's not a hard pause or a hard
  start when hearing the sound effect. So it needs to be blended in a way where the sound effect is still heard." Every one-shot we ship
  (866 files, tools/sfxfades.py) a raised-cosine fade-in of 4% of its length (6-30 ms, so the hit still lands) and an equal-power fade-out
  over its tail (15%, 40-300 ms); loops untouched in the files but eased in by Audio.cpp over 0.35 s; every stop in code a fade (at least
  150 ms; all loops 300 ms on a stop-all; the glider's wind 400 ms, its breath 250 ms) - never Stop(). Installed with the game closed
  (build ad43ecd's plugin and the 866 sounds).
- **Lore-Based Loading Screens replaced; Survival a setting; the intro (Dec 20, 00:31-00:37, his picks):** "make sure all the images are
  matched with their descriptions" - every ElevenLabs set checked against its prompt (contact sheets): only load_01 and load_08 were
  swapped (01 the Echo of Alduin, 08 the dead rising - renamed; loading pictures are drawn at random, so nothing showed wrong). His 10 new
  pictures (references/cards/setup_*, codex_*; assets/ui *.jpg, 2560 x 1440) on the new character's setup cards and the Codex chapters;
  "I'm okay with reusing those 5" - the class guide's paintings are the class pictures, the old menu fallback is menu2_base.jpg. Nothing of
  Lore-Based Loading Screens is read any more (notes/requirements.md). "the survival mode option should be changeable in the future. So make
  it like a setting that people can toggle and it actually works" - **Mod Settings menu** (Gameplay, "Survival mode"), **Any time**: it
  really starts or stops Skyrim's Survival Mode for this character (Intro::SetSurvival; the setup card says so). The intro after the setup
  - "Logo reveal only", **Animated pictures**, **About 10 s**, **Music + sounds, text on screen**, **Rises from stone dust**, **THE CURSE OF
  ALDUIN**; then (00:37) "After a player selects survival mode, yes or no, the screen should fade black. For 3 seconds and then fade into
  our intro. And from our intro, the transition to the gameplay starting should be really smooth and seamless." Preview
  tools/intropreview.py (its TL table the timing): fade 0.8 s, black 3 s, then embers, stone dust spiralling in and landing centre first,
  cracks lit outward, runes round the ring, eyes flare, the title rising in, then the stone coming apart into green embers as the black
  lifts off the game. Sounds made by me (ElevenLabs flow "Curse of Alduin intro reveal sounds"): assets/sound/v2/26_Dec20 intro_music_1
  (its beat drop at 8.19 s, started 1.2 s before the intro so it lands at 6.99 s - "as soon as these eyes get lit up, that's when the text should show up as well, so that it's synced on the beat drop": the eyes and the title both on it), intro_dust_1, intro_runes_1. Then (01:00-01:04, his picks): the title **Burst of dust** (slams in whole on the drop, stone dust and green sparks blowing off it), **Green embers rising** off its letters, **Whole letters glow** with the eyes (then settling to the cracks), "the text should be slowly getting larger until they dissipate" (1.0 -> 1.07); the logo **Keep the logo's swirl**; "make the background fade first into the gameplay, and then the logo and fade just after it" (the game 8.6-10.2 s, the logo and title 10.0-11.6 s); the black hold "1.5 seconds instead of 3"; "make sure the sound for this fades in smoothly and fades out smoothly" (the music eased in over 1 s and out over its last 2.2 s, the dust 0.6/1.0 s, the runes 0.08/0.5 s - baked into the three files). Then (01:10): "I don't like particles coming off of the letters" - his picks **Light sweep** (a slow band of pale green light across the letters, just after the drop and again 3.2 s later) and **Low mist under the title** (a thin band of dark green mist drifting beneath the letters, never over them), "make the particles in the beginning fade in as well as the fog and the fog should fade in sync with the black background fading out" (the opening embers in over 1.8 s; the mist in with the title, out with the black lifting); the drop's burst **Keep the burst**; the title's end **Keep the embers** (it comes apart into rising embers). Then (01:25): "the sheen ... goes over the letters twice. It needs to be only once" (one sweep); "At 7 seconds, there's a high pitched chime sound ... Sounds like 3 high notes" - it was the rune sound's first 1.7 s: cut away, its deep whoosh kept on the eyes; "I want the runes to have a brighter glow when they're filling up, and then pulse when the eyes light up, so it all matches" (each rune flares as it lights, then they flare and pulse with the eyes); "I also want the Curse of Alduin logo to grow as the video is playing, just like the text. And the slow zooming effect for the text and the logo should be smooth and not suddenly start when they are fully visible" (one shared push, 1.0 -> 1.09, from the intro's first moment, its speed easing up from nothing - tools/intropreview.py zoom). Then (01:43): "make the [runes] start lighting up as soon as the rune band is visible ... then the timing should be all of the runes lit up. And then the eyes pulse, and so do all the runes on the beat drop" (the runes light round the ring from 3.5 s, as the ring's own stone lands, all lit by 6.85 s; on the drop they flare and pulse with the eyes); "remove the fog under the letters ... the fog would be in the background that slowly pours in when the particles start forming the logo at the very beginning" (a dark green fog of soft billows behind everything, pouring up from below as the dust starts, gone as the black lifts). Then (01:51): "make the fog quality more realistic" - his pick **Low ground fog** (thick along the ground, wisps curling up and thinning toward the logo: two full-size cloud-noise layers swirled by a slowly turning warp, lit softly from above - tools/intropreview.py groundfog); "all the animations on this should be 60 FPS, full resolution" - **Both** (the fog drawn at full size, and everything at 2560 x 1440, 60 fps); "make the logo and letters fade away half a second after the background fades" - **0.5 s after it starts** (the world 8.6-10.2 s, the logo and title 9.1-10.7 s). Then (02:16): "Everything is perfect other than ... the fog is under the black background so it makes a hard line across the bottom" (the fog's light read the empty top of the screen as lying under its bottom rows - fixed). (02:32) "perfect its done" - the intro preview **approved**. Built into the game (build df215a5, installed with the game closed Dec 20 ~07:55 UTC with intro_fog/intro_warp/intro_dot/menu2_title_mask.png and the three intro sounds): tools/introbake.py bakes the preview's own arrays (fog noise + warp textures, the logo and title grids, every grain and ember) into src/IntroReveal.h; src/IntroReveal.inl draws it from the survival choice (Intro::SetupChoose -> Hud::StartReveal) - the setup fading to black, black, then the reveal into two float targets (fog/stone/dust; light/embers with mip bloom) laid over the game through the preview's tone curve; input, HUD and the night held while it plays (IntroBusy, SetupEats). Not yet seen in game - his test. Installed with the game closed (Dec 20, ~05:55 UTC): build 5793673's plugin
  (the pictures, the Survival switch) and the 10 pictures + the swapped load_01/08 - not the intro (not built into the game yet).
- **The menu as built, a new picture (Dec 20, 12:43):** "I launched my game and the menu looks wrong. and the textures on the menu look very low quality can you write me a prompt for a new higher quality photo?" - his first launch since Dec 18: the Dec 19 words (left column under the logo, Cinzel silver lit green, the stone plate) had gone into TallyMenuWords, which the Ember Tally menu never uses - the words stood in the middle in orange on the black band. His picks: **Words in the middle, Orange highlight, Picture is blurry**; install **Wait for the picture** (one build with both). The layout now in HudTallyMenu.inl (g_menu2). His new picture from my prompt (same scene, the left third dark and empty for the logo and words; no text) - then tools/menuscene2.py redone on it (stones, runes, depth, fog). Also seen in his log: his first QUIT click went to Skyrim's hidden list still holding CO-OP PARTY (the second worked) - watch.
  His picture and logo (Dec 20, 13:05): "here is the new background image. I also noticed the images ive been sending are 720p so I upscaled
  the menu image and my logo so its as high quality as possible" - references/cards/menu_bg_eleven2.png and logo_eleven2.png (his own 2560 x
  1440 upscales), used as they are (tools/menuscene2.py, menulogo.py): seven rune stones, the two high in the open sky moving; the fog thinned
  over the near ground so the crawling draugr stay clear. "when I click the menu buttons I have to click it twice please fix that" - Skyrim's
  list took its choice too late for the same frame's press: the choice now set through the list's own doSetSelectedIndex, and Skyrim's words
  pressed only once the list reads them (at most 0.1 s later).
  (13:07) "are you able to upcale all the other images we got from 11laps so they all have 4k resolution and clear picture?" - his picks
  **All of them**, **You do it here**, **2560x1440**: tools/upscale_ui.py - the 58 shown in game (9 loading, 4 class, 10 setup/Codex, 12
  trial, 6 whisper, 5 Pillar, 12 lore pages) from their 1280 x 720 originals: Real-ESRGAN general-x4v3 (x4plus tried: as soft, 12x slower),
  down to 2560 x 1440, the original's own fine detail laid back on (the network alone smoothed the paintings' texture away); the lore pages
  stay 1024 x 576 DXT1 (a book page shows them small); the Alchemist's picture keeps its emblem swap (classart_emblems.py reads the same).
  Installed with the game closed (Dec 20, ~18:50 UTC): build 85f1dea's plugin (the new menu scene and the one-click fix), the nine menu
  layers and his logo's four, and all 58 upscaled pictures.
  (13:52) "at the main menu there are 7 stones and only 5 pillars visible" - his picks **Remove the 2 extra stones** (the two high ones painted
  out, FSR fill) and **All 5 move, I fix smearing** (each cut clean down to its capital, lifted up to 7 px and back, never into the pillar;
  its runes pulse with it - menu2_stones_glow.png). (13:54) "the main menu UI pop-ups still match the old main menu loading screen" and "I
  still have to double click all of the menu buttons" - the log: a click on QUIT read LOAD in Skyrim's hidden list (moved off sideways only,
  it still took the mouse's height) - now off below too, and the press waits until the list holds the choice 2 frames (logged "menu:
  pressing"). The pages - his picks **Question boxes, Load page, Settings page, Co-op party panel**, the questions on a **Stone panel, green
  cracks** (tools/menuplate.py PANEL=1: menu2_panel.png), choices **Like the menu words**: on the new menu (g_tmNew) HF/HFB are Cinzel (0.8
  size, half tracking, to keep the columns), the palette silver with the curse's green, the chosen word on the stone plate.
  From the two previews (the altar's 5 stones, the quit question on the stone panel): **Approve, install all** - installed with the game
  closed (Dec 20, ~19:10 UTC): build ba9062e's plugin, the menu's base/runes/stones layers, the stones' glow and the panel pair.
- **Sliders, the altar's stones, the book's pictures (Dec 20, 14:13-14:16):** "the settings tab still has the echo to your voice, and make
  sure changing any of the volume sliders applies to my modded sounds as well" - the Echo Altar's voice slider removed (the altar has no
  voice); our sounds' records each in the branch of Skyrim's sound tree its slider governs (tools/gen_esp.py): the undead's voices under
  Voice (AudioCategoryVOC), their footsteps under Footsteps (AudioCategoryFST), our music (mus_*, intro_music, the dance song) under Music
  (AudioCategoryMUS), the rest under Effects - all under Master; the menu track (played from its file, outside the tree) set by hand to
  Master x Music. "the echo alter green particle effect in the rune symbols aren't glowing" - the seven stones were built at a third of
  the platform's light and read dark by day: their light carried up 2.8x at run time (Shops.cpp). "none of the images in the Curse of
  Alduin book are shown" - every chapter had been sent to the two old altar renders' paths (moved to _to_delete on Dec 13); each chapter
  now reads its own Interface\CurseOfAlduin\codex_<name>.jpg (The Echo Altars and Waking an Altar: codex_echoaltars / codex_wakingaltar,
  no picture yet - asked).
- **His playtest, Dec 20 (14:17-14:31), and a full test while he works:** the sickle's blade invisible in first person and at the hip; his
  body going invisible; Alduin's Bane not 3D at the hilt, its textures bad in game, fingers through its handle, the inspect's right stick
  moving it instead of turning it; the Catalyst beam still disconnecting; the Dragon Slayer's yellow outline round the blade (remove) and
  its hilt's dragon circle - his pick **Keep circle, cleaner** (re-cut sharp and 3D); the Spectral Javelin's burst "terrible" - his pick
  **Altar-style motes** (the Echo Altar's fine particles bursting out in pale blue); Azura's Fallen Star and Hagraven's Fetish swing as
  daggers (must throw); the test kit out of date (all finalized and approved weapons only); the Piston Lance a **spear moveset**; the
  Giant's Toe Club, Voice of the Mountain and Whisper Edge textures bad; the Rimewick on its old model and no effects on it or the
  Frostmourn Rapier; the altar's reveal to carry the freeing's particles from its base, in green. "Ive gotta go to work so I want you to
  do all the testing you can for every single aspect of my mod from start to finish to its ready for me to play tonight" - his pick
  **"Yes, test in my game and test EVERYTHING not just what I found in today's playtest"** (I launch his game while he works, test with the
  real buttons, fix, and close it before he is home). His two altar chapter pictures: references/cards/codex_echoaltars.png,
  codex_wakingaltar.png (installed).
- **The Dec 20 test pass (while he worked), found and fixed:** none of our glow maps had ever lit in game - modelconv never set
  Own_Emit on the shader (vanilla glow meshes carry it): tools/modelconv/ownemit sets it on every glow-mapped shader (run on all
  assets and on his installed Meshes\CurseOfAlduin, 155 files; list in D:\un_tmp\backup_dec20_ownemit), modelconv sets it from now on
  (other tools that make glow-mapped parts: run ownemit after them). World-space particle systems on a held model pulled the body's
  bound to the world origin (the invisible sickle blade and his invisible body): src/WeaponFx.cpp LocalizePsys keeps every PSYS_/CoatLook
  system in its weapon's space, every frame, and takes the old EME_/EMC_ emitter points off. The old fitted art shells (ArtFor) never hang
  on models under CurseOfAlduin\ (the katana's yellow wash). Tablet throwables (Fallen Star, Fetish) found by the hand they're in
  (Tablet ThrowIndex). Tablet AdoptLooks treats every CurseOfAlduin\ model as ours (Rimewick/Riverstone/Eclipse were on lent models).
  The Piston Lance a pike (Dragonbone Pike's moveset). The test kit gives only the pool's weapons.
- **His answers, Dec 20 (16:44):** "The inspect should be the normal Skyrim inspect for all my weapons in my mod"; "Please test the
  catalyst beam and I think all of the beams are still broken in that way (disconnecting from the weapon when looking around)"; the full
  test - "You have 8hr until I get home which should be plenty of time for you to test my entire mod (don't worry about the co-op stuff
  because we gotta get single player finished before we setup co-op)" (night waves, altar trials, Easter eggs, main story egg, every
  class); "For Alduin's bane fix the hilt and textures"; "Show me a preview of dragon slayer with its fixes"; "Sharpen and fix Giant's Toe
  Club, Voice of the Mountain and Whisper Edge textures so it doesn't look bad"; the Frostmourn Rapier stays out ("Keep the forstmourn
  rapier weapon effect looks out").
- **The 8-hour test, found and fixed (Dec 20, evening):** the Tablet's four (Whisper Edge, Piston Lance, Fallen Star, Fetish) had their
  sheets 1024 along the weapon by 4096 across (gametablet tex) - rebuilt 4096 along, sharpened; the Bane's runes burned white once its
  glow lit (LIVE_GAIN bane 0.55); Chain Lightning's beam now hangs on the casting hand (its start sat 1-4 m off the first-person hand -
  HBeamAnchor reach 400 for hand beams); the Easter eggs' start and step hints went to the switched-off lore cards - now Hud::Whisper;
  an egg step's pieces could stand in one spot (2.5 m apart now); the Carian Wand's heavy still raised the old Destruction sword's storm
  cyclone (its art from the removed Apocalypse mod) - gone; the spell's Bonelord was never counted in the 4 summon places - it is now;
  Dear Diary's card drew the debuff rows over DAMAGE / WEIGHT - now above the card; stuck zombies crumble after 3 set-downs; the trial
  pieces' placement (Purge the Rot 5 of 5, Capture the Stones 3 of 3; Curse::Tick 3.6 s a minute -> 0.3 s). Played to the end: all four
  Easter eggs (eggnext), Riverwood's Simon-says (3 rounds, a wrong stone restarts), the Altar's Challenge count, Hold the Light, night 1.
  Dev: facestone <0-6>, mainto <bell|summit|glyphN|dialN|skullN>, turn. Still in fxmap.ini: 64 lines pointing at the removed Apocalypse
  spell mod (apocnew\...) - none seen firing after the Carian fix; to ask him.
  Later the same evening (builds 0c9d7d1-e7bcf5d, all installed): the Throat's main-quest hold stopped the soul fill (no dead came) - lifted
  while it is due (Curse::SoulFillDue); the whole main egg played through (Simon-says, bell lockdown + warden, a glyph, a dial turning, a
  skull, the soul fill, the Echo of Alduin slain, the curse broken and the sunrise); the Dragon Priest after four trials and the hand on
  the altar freeing it; Echo Shards counting; Voice of the Mountain's old grip glow/flow shells dropped (white blotches on the shaft);
  the Giant's Toe Club's backdrop filled from its wood (tools/debackdrop.py). Seen: the banners and lore cards being off means the main
  egg's wins and "THE CURSE OF ALDUIN IS BROKEN" never show on screen - to ask him; the Echo of Alduin is drawn at half size (0.68).
- **His answers after the test (Dec 20, ~21:30, his picks):** "Show main story moments as well as city freed and dragon priest falls" -
  Hud::Moment (a whisper card, shown with banners off): every main-egg banner (src/CurseMain.inl), the Echo of Alduin's waking and the
  ending card, "LAY A HAND ON <CITY>'S ECHO ALTAR" and "<CITY> IS FREE" (the Priest's fall already shows on its Slain card); the old
  Apocalypse stand-ins **Remove unused, list used** (29 commented out of fxmap.ini; the 35 still referenced listed for him); the Echo of
  Alduin **Full size or bigger** (keeps its 1.35 - Director::IsEchoOfAlduin skips the world's dragon halving); the Alchemist Set: "The
  alchemist set bonus is supposed to be every debuff caused from the sickle last 10s longer", then **Signature only** and **Grows: +4 / +7
  / +10 s**, Base **+2 s** - the signature's extra time now comes with the set (Gun::DebuffExtra: Base 2, I 4, II 7, III 10; no set, none).
- **The debuff audit (Dec 20, 21:42, his picks):** "I also want all of my mods debuffs to be audited and I think some weapons that aren't
  should give debuffs like the dragon slayer sword should give a Golden Fire debuff that does 2x fire damage for 5s and the dragon slayer
  sword should deal double damage to dragons". The Golden Fire (Gun::kDebuffGold): twice a burn a second, 5 s, renewed never stacked; its
  coin **Fire coin, made gold** (references/emblems/goldfire.png), its look **Skyrim's fire in gold** (EFSH goldburn); on dragons **All of
  it** doubled (blows, fireballs, gold rain, the burn). Alduin's Bane: "should do normal fire debuff damage from all of its attacks (light,
  heavy, special)". New: Javelin Slowed 5 s, Carian Wand Weakened 4 s, Riverstone Slowed 4 s, Soulrender Drained 3 s, Mace of the Bound
  Shadowflame 4 s, Whisper Edge Bleed 4 s, Voice of the Mountain Slowed 4 s, Giant's Toe Club Weakened 4 s, Ward-Shield bash Paralysis 1 s,
  Sunbeam and Sun Touch Burning 4 s, Arcane Missiles Weakened 4 s, Void Rift Shadowflame 4 s, Gale Touch Slowed 3 s (Classes::Lay*).
  Not picked: Wandering Star, Bonereaper.
- **Apocalypse stand-ins replaced (Dec 20, 22:22, his picks):** "any that aren't old I want them replaced in the alters particle style with
  fine high quality particles at 60fps for explosions impacts. My mod should have all its own weapon visuals not reliant on other mods and
  these visuals need to be the highest quality possible with 4k textures and 60fps with slight motion blur and make sense for what the
  weapon does" - **Build all 16 as listed** (15 live; the Arcane Familiar's burst is never reached), **Streaks on fast ones**
  (tools/impactfx.py; every apocnew line out of fxmap.ini; hooks in Gun.cpp PriestHit, Tablet riverstone/wyrmtooth/Rimewick). Filmed in
  his game (Dec 21, ~00:40): NONE of our psysgraft particle models render - not the new 15, not cyclone_frost, not shrine\cursemotes -
  while Skyrim's own donor nifs placed the same way (Gun::PsysFxAt, dev putfx) do. So the altar-style particles (psysgraft output) have
  likely never shown in game; tools/modelconv/psysgraft is the thing to fix next (compare a grafted nif with its donor block by block).
- **Why our particles never showed (Dec 21, found in his game):** every particle system tools/modelconv/psysgraft made was left in world
  space (the donors' setting), and in game a world-space system of ours is born at the world's origin, kilometres off - Skyrim's own effects
  drew, ours never did (the altar's motes, the impacts, the blade particles, trial and egg pieces). psysgraft now makes every system in its
  model's own space (`set world 1` only on request) and tools/modelconv/psyslocal flipped the 114 models already built (8ad4f81a). Also
  fixed: the emitter mesh left unhidden and the update controller as Skyrim has it. Seen in game after the fix: the sparks draw where
  placed, but faint and sparse - the sizes and burst counts were tuned in previews that never matched the game. Testing note: loose files
  copied into Data while the game runs are not seen until it restarts.
  Two more found the same day: every controller kept its donor's phase (~60 s), so a one-shot's emit window was over before its first
  frame (psysgraft and psyslocal now zero it - 134 models); and the altar's placed effects and the seal's portal ran on the game's clock
  (Gun::StartFromNow, build 912d8d9 installed). After all three, the impacts and altar motes fire in game but read as a few faint specks:
  their sizes, counts and brightness need calibrating against the approved previews (his pick "Match my previews", then a reel before
  the 114 other models go in). Seen too: the Riverwood altar's pillars and platform read pale/white at night, the preview's dark stone.
  The fourth cause (Dec 21, his "please continue until it's done"): the game never emitted from a mesh emitter of ours, of any kind (BSTriShape,
  BSDynamicTriShape, NiTriShape) - every birth at the system's middle, one bright blob. psysgraft now swaps it for a box emitter laid along
  the points' own spread (principal axes - a blade's points a thin box along the blade; `emitshape mesh` keeps the mesh), and applies an
  in-game calibration (`gamecal 0` off): the fine kinds (size under 6) 2.5x the size, 2.5x the brightness, 4x the count; the big soft ones
  as written (5x made the flame cores glowing balls and the cloak's embers soft balls near the camera). A system we colour no longer draws
  through its donor's palette gradient (the Glacier's rime mist came out vampire-red). All 114 particle models rebuilt and installed
  (e2ad9ec1); the altar's pillars and platform darkened again (x^1.6*0.52) - at Riverwood by night now charcoal with the blue runes standing
  out. In-game reel filmed (clips\reel_impacts.mp4): every effect fires and spreads; how big they should read is his call.
  His picks (Dec 21, 13:55-14:10): size **In between** (now 3.75x for the fine kinds, brightness 1.3x so colours hold); impact punch
  **Fine as they are**; "Make sure the visual effects match the weapon being used so frost should be light blue and fire should be
  red/orange" (frost ICE/RIME light blue, shock blue, never near-white). Installed (cf91f720), filmed (clips\reel_impacts2.mp4). Then:
  "Really really good work I think those particle effects you showed me could be amazing if they take the right shape and color for each
  weapon/spell in my mod" - his picks: an audit of every weapon and spell's particles for shape and colour, **Class by class** (one in-game
  reel per class: weapon tiers, its spells/abilities, its wonder; he marks Keep/Redo), and **Yes, use it now** (his PC for filming).
  His notes and picks (Dec 21, 14:21-14:32): "the Dragonborn cloak embers look blurry and move too fast" (smaller, slow drift up); the
  strip trails (healmyst/paralyze donors) scale 1.5x, not 3.75x (they drew laser lines off the sickle); the sickle's acid **Bubbling acid
  on blade** (fine green bubbles rising off the edge and popping, a thin green vapour, no streak lines); daylight brightness **Same as now**.
  Found filming the sickle: a weapon's particles never ran in the hand - a placed copy of the same model emitted, the held one never did
  (the game starts no controllers on a held weapon: src/WeaponFx.cpp now starts them once per model in the hand); and every psysgraft node
  was named PSYS_PSYS_<..>, so the tier/fight gate never matched (fixed in psysgraft) - build ad08849b.
  Then: the held weapon's systems hang deeper than the host's children (HandPsys finds them anywhere under WEAPON/SHIELD), and their
  the real cause (build 69228c9): a held system starts empty, its bound radius 0, so the engine never drew it and so never ran it -
  every held PSYS_ system is now drawn always (kAlwaysDraw, as the cloak is); in game they run (bound ~40, ticking). Seen on the first
  night clip: the sickle's bubbles drift off to one side of the blade (check the emitter box's place), and the struck zombie's acid shows
  as a big soft green blob (breaks "no glowing balls") - both still to fix.
- **The menu's question cards (Dec 21, 15:40):** "Can you make these cards on the main menu smaller and make sure the stone behind the
  selected choice is centered with the text and clearly visible. Make sure this change effects any other pop up cards that have this same
  look" - on the new menu TmAsk/TmChoose are smaller (title 1.5u, choices 1.3u, margins 2u, the slab ending under the choices); the stone
  bar's own middle (row 163 of its picture, not 145) on the capitals' middle everywhere it shows (the question cards, the menu words,
  every TmWord page), with a soft shadow under it, its glow steadier and a thin green edge so it stands off the dark panel.
- **Weapon effects, a new way (Dec 21, 16:23):** "the particles themselves don't look bad. The shape of them don't look good, and they're
  more on my hand than they're on the weapon. And the slowly circulating strings rotating around the blade, I want to get rid of ... One thing
  I do want to keep are the engravings on the weapons should glow. So if there's dragon language, they should glow, just like how the Dragon
  Slayer's runic symbols glow, and Alduin's Bane." His picks: the circling strands and bands gone from **Every weapon** (the Bane's spirals and
  the Necromancer smoke too); a weapon's effect made of **Glowing engravings, Particles off the edge** (staying on the blade as it moves),
  **Swing trail** (only while swinging) and **Element in cracks**; previews **Blender** ("Im gonna game so use C" - rendered here, not on his
  PC); each effect from **his words only** (he describes it, I build it, he marks Keep/Redo).
- **The Alchemist's looks, his words (Dec 21, 16:48):** the Herbalist's Sickle - "base should have no visual effect. It should be just
  the weapon. Tier 1 should be the symbols and cracks start pulsing a glow in the weapon's color. So it would be green. Tier 2 should make
  the blade start releasing acid mist and particles from the cracks and runic symbols. Legendary should make the blade edge glow in the color
  of the class. So it would be the acid green color. And make sure the edge on the sickle is a sharp blade. When you're making the visual
  effects, make sure you're using the model of the actual weapon in the game so that it looks good and is accurate." The six poison coats:
  "Should change the color of these effects. But keep the same visual effects." The Catalyst Wand: "should feel like a very powerful magic
  wand that gives the debuffs from all of the 6 poisons in the alchemist class and is a constant beam of energy mixing and intertwining all
  of the poison [coats]. So on the Catalyst['s] model inside of the glass ball at the head of the wand, it should have the 6 poison liquids
  mixing together, and they should mix faster and bubble when it's being casted. And I also think the particle effects should surround the
  outside of the glass ball in all 6 of the colors."
  Built (Dec 21, 7cfc2c4 - tools/sicklelook.py on the game's own sickle model; tools/catalystlook.py on the game's own wand): the sickle's
  strands and old particles gone; its glass's cutting edge one clean curve ground keen (`keen`); its glow map dark (Base just the weapon);
  Sickle_glow - the knotwork's outlines and the glass's veins read off its own texture, pulsing green (Tier I); PSYS_t2_* acid mist and
  fine motes born on those runes and cracks, in 7 small boxes (k-means of the glowing texels - one box over the whole crescent had put
  the births in its hollow, by the hand), in the blade's own space so they stay on it (Tier II); Sickle_edge_et3 the edge lit (Legendary);
  everything white, coloured by its shader's base colour - green, or the coat's (src/WeaponFx.cpp); the coats' own blade and particles
  (CoatLook) no longer hung. The struck one's acid: fine motes (fx/poison_acid_hit/body.nif) in place of the chaurus shader's green blob.
  The Catalyst: three nested liquid shells of the six poisons' colours (Flpswirl0..2) turning faster while it pours, bubbles inside only
  then (PSYS_cast_bubbles), each poison's motes round the ball; its beam's six strands the six poisons (grad_<poison>.dds); its touch the
  six poisons' own (AlchSpells PoisonTouch, every 0.5 s while held). Previews: tools/blendlook.py (Blender, the game's model, the same
  masks and emitter boxes - one turn rendered, every tier and colour composed from its passes).
  Reels sent (Dec 21, ~18:20): build/blendlook/sickle_reel.mp4 and catalyst_reel.mp4. Not installed yet (he is gaming): the install set
  is /mnt/user-data/outputs/alch_dec21.zip (build 7cfc2c4's plugin - also the menu cards' YES centring - and the 23 models/textures).
  His review (Dec 21, 18:12): "sickle is perfect but the Wands beam needs some work" - the sickle's tiers and coats **approved**.
  The beam (18:20, his picks): **Strands look like flat ribbons, Colours look washed out, Too thick / too wide, Not twisting together**, and
  "where the beam connects to the wand needs to look much cleaner like the particles floating around while idle should flow towards the
  beam smoothly"; its make-up **Core + strands round it** (a bright inner core, the six coloured strands wrapping round it); **Fine motes
  along it** (the six colours peeling off as it flows); the lightning arc **Remove it** (only the six poisons).
  Built (4f8ab34): a pale core (0.35) with the six strands (0.2, full colours) wound round it at 0.9 - 21 turns a 256-unit piece (a 6-turn
  braid read as straight stripes), opening out over 15 units from the ball; motes of the six colours along each piece; while it pours, the
  six colours' motes drawn in from round the ball to where the beam leaves (PSYS_cast_in_*, psysgraft `attract`: spherical gravity); held
  beams' particle systems started and always drawn (HBeamLay). Reel sent ("Catalyst Wand beam round 2.mp4"); install set alch_dec21.zip.
  Round 2 (18:35): "going in the right direction but make the beam strands look like magic not just a solid color string" - his picks
  **Flowing energy inside, Hot core with soft edges, Flicker and pulse**, colours **Blend where they cross**. Built (af76b2a1): each poison
  a soft-edged shell (falloff) of its own Skyrim magic tile flowing up the beam and swirling round it (gradf_<poison>: the tile's dark half
  clear, so wisps not a tube), a thin hot thread down its middle (grad_hot_<poison>: its colour a quarter of the way to white), each
  flickering on its own beat (0.23-0.43 s) and thicker/thinner along it (`lump`), the core dimmer; all additive, so crossings mix.
  Reel "Catalyst Wand beam round 3.mp4"; install set alch_dec21.zip (updated).
- **The Alchemist's looks settled (Dec 21, 19:02):** "Perfect. I think the Catalyst one is approved. So that should settle it for the Alchemist
  class. Let's do the next class now. And save this progress for the Alchemist class for when you install." The sickle's tiers and coats and
  the Catalyst Wand with its beam (round 3) **approved** from their previews; not installed or seen in game yet - waiting in
  D:\un_tmp\alch_dec21.zip (38 files, paths from Data\; extract with the game closed). Found while checking it: the sickle's sheets sharpened on
  Dec 18 (sickle_0_d/_n, sickle_grip_d/_n) had never been installed - git-ignored, so easily missed - now in the pack.
- **The Necromancer's looks, his words (Dec 21, 19:20-19:35):** next class **Necromancer**. The scythe: "I want the same visuals style we used
  for the alchemist per tier" - Base just the weapon; Tier I the runes, cracks and skull eyes pulse violet; Tier II dark violet mist and fine
  particles come off those runes and cracks; Legendary the blade's edge glows violet; a sharp edge; no circling strands. The Bonelord's
  Greatblade: "definitely something purple", his pick of my ideas **Soul cage** (violet soul light trapped inside the ribcage down the blade,
  wisps slipping out between the ribs; runes and skull eyes glowing), on a swing **Soul wisps thrown off** (not a trail, not a flare-up),
  its heavy Shadow Cleave **Rebuild it to match** (same wide wave, reach and damage, made of the soul cage's wisps and energy). The six
  summons: "The necromancer should use the Skyrim conjuration look and portal" - Skyrim's own conjuration hands and summon portal (this
  replaces Dec 16's dark violet reanimate hands and the portal-less rise).
  Built (Dec 21, 0ecbb72 - tools/necrolook.py, on the game's own models; previews tools/necropreview.py): the scythe Staff_glow / Staff_edge_et3 /
  PSYS_t2_*; the greatblade Soulcaller_glow, _cagelight, _cagesoul (soul light flowing between the ribs), PSYS_t0_*; a swing throws curling
  ribbons (fx/soul_wisp0-2.nif, src/WeaponFx.cpp SoulWisps); Shadow Cleave's body, edge and trail from the same souls. The summons: Skyrim's
  own portal opens first, the dead rises in it 0.6 s later (fx/soul_portal.nif, summon_hand.nif - copied from Skyrim's archive, git-ignored;
  soul_portal had been missing from the game, so the Bonelord's portal never showed). Reels sent, waiting on his Keep/Redo; nothing seen in game
  yet. One install pack for both classes: D:\un_tmp\alch_necro_dec21.zip (56 files, paths from Data\; replaces alch_dec21.zip).
  His review (Dec 21, ~20:35): the scythe's effects "are perfect. Keep it like that. But can you make the scythe's model not so blocky and flat?
  Because around the skull, in between the handle and the blade, it looks blocky. Can you round the edges?"; the Bonelord's Greatblade **Keep all of
  it**; a poison on a Base sickle **Yes, show the poison** (src/WeaponFx.cpp: the runes and cracks pulse in the poison's colour while it lasts). Both
  classes' pack installed with the game closed (~20:20; what it replaced kept in D:\un_tmp\backup_dec21). The scythe's head and pommel sculpted
  round (tools/scythehead.py): the outline cut again from his picture (the vertebrae's spikes and the skull's crown had been lost), the thickness
  from round forms plus the depth read off the picture, both faces meeting in one rounded rim with no side walls, the paint the picture at 4x on a
  2K sheet; the grip unchanged; the same effects on it (tools/necrolook.py scythe). Any other picture-cut weapon that reads flat can be done this way.
  Then (Dec 21, ~20:50, his picks): he couldn't see the rounded scythe's video (sent again with a still) - its Keep is still open, so its model waits in
  D:\un_tmp\scythe_round_dec21.zip; build 78a1919's plugin (the poison on a Base sickle) installed. The in-game test of both classes **You test and
  film** - not started: Rocket League was running. Next class **Battle-mage** (his words first).
  Then (20:50): "I see it now. It looks good. I approve." - the rounded scythe **approved** and installed (what it replaced kept in
  D:\un_tmp\backup_dec21_scythe). The Necromancer's looks are settled from their previews; the in-game test still to do.
- **The Battle-mage's looks, his words (Dec 21, 20:52):** "We can play test when all the classes are done." The Carian Wand: "make it the same tier
  steps looks as the sickle and scythe. And show me what that would look like in a preview." The Spectral Javelin: "I'm not sure. Can you just come up
  with something that you think makes the most sense and looks the best?" (my design, previewed for his Keep). "For Fireball and Ice Lance, use the
  Skyrim spells for that, as well as Chain Lightning. Arcane Missiles and Void Rift are the other changes that we have to make for the spells."
  Built (tools/wandmodel.py, javelinmodel.py, magelook.py; previews tools/magepreview.py; waiting on his Keep, nothing installed): the
  Carian Wand's model made again from his picture first (the old one's shaft dented, its crystal lopsided, the four silver claws missing), then
  the tiers: Wand_glow (stars, moons, constellations) and Wand_gem_glow (the crystal's cracks) pulsing blue, PSYS_t2_* mist and motes,
  Wand_edge_et3 / Wand_claw_et3 the crystal's cut edges and claw tips. The Spectral Javelin, my design: a spear out of the night sky - its
  paint made clean (the picture's light had been painted into the gold), every rune cut new and lit cyan, the dark windows in the blade full of
  stars drifting to the point, fine cyan and gold stars off the edge; thrown, it leaves its pale ghost and stars behind it (javelin_ghost,
  javelin_wake; WeaponFx::Wake - the old wake's cards never drew); its burst his Dec 20 one, unchanged.
  The wand's tiers **approved** (21:28), "but it needs casting visuals too in sync with the projectiles shot and the wand sound effects" - built
  (WandCastLight, tools/magelook.py cast_fx): the star-charts light from the hand up over the cast's 0.31 s, fine stars drawn in to the crystal, and on the
  frame each shot leaves with its sounds the crystal flares and its eight-pointed star opens at the tip with a throw of sparks; the ray holds the flare.
  From wand_cast.mp4 (21:47): **"PERFECT the carian wand is 100% done now."** The storm's release sound now plays on every shot, not every other. Fireball's hand now Skyrim's own
  (magic\fireball01handeffects.nif); its bolt and burst, Ice Lance and Chain Lightning were Skyrim's already. Arcane Missiles and Void
  Rift: asked.
- **Battle-mage's last looks; the Stormvoice (Dec 21, ~22:00-22:20, his picks):** the Spectral Javelin **Keep all of it**, but "Change the hit burst to look
  more spectral/ghostly and not as many particles as shown in the preview". Arcane Missiles **Arcane serpents** (thin ribbons of energy weaving through the
  air to each zombie); Void Rift **Torn reality** (a jagged crack in the air, dark inside with stars, its edges burning, debris pulled in, then it snaps
  shut), **Black and violet**. (22:03) "I also want to replace the spellsword class with another class I think having a class that uses a greatsword and
  shout magic could be pretty cool": the **Stormvoice** - signature **Rising Voice** (every sword kill shortens your shout cooldown); shouts on **Skyrim's
  shout button** (one at a time, each its own cooldown); the wonder the **Dragon Slayer, carried over**; the Spellbound Rapier and the six touch spells
  **Remove them completely** (when the Stormvoice is built); its class greatsword the **Word-Wall Blade** (ancient grey stone and iron, runes carved down the
  blade) from his ElevenLabs picture (my prompt given: front, back, side, bare). The shouts: "original shouts that aren't in base Skyrim", "Something that
  feels like Skyrim and bo3 zombies and isn't in base Skyrim and easy to make in Skyrim" - in so far **Raven Storm** (ghostly ravens each diving at a
  different zombie) and **Long Cut** (the next heavy swing throws a giant ghost blade through everything). Four still to pick, offered last: Giant's Club,
  Mammoth Charge, Axe Storm, Spear Rain (my four), Skull Hunter, Sabre Pounce, Shield Wall, Ghost Longship. Not picked (two batches): Tomb Chill, Grave Bell,
  Dead Man's Word, Circling Steel, Word of Passage, Sovngarde's Judgment, Crypt Call, Grave Runes, Giant's Step, Wisp's Veil, Blood Toll, Bone Harvest.
- **The Doomcaller (Dec 21, 22:27, his picks; replaces the Stormvoice above):** "I want to make the greatsword class a dark magic user with 6 different dark
  magic shouts that go together well" - the class in the Spellsword's place is the **Doomcaller**, its magic **Black smoke and cold white**, its six shouts
  the **Living Shadow** set: **Shadow Twin** (your shadow copies your swings), **Creeping Dark** (shadow spikes along the ground), **Maw** (a mouth opens in
  the floor and eats zombies), **Black Wings** (a dash through them), **Nightfall** (hides you), **Raven Storm** (black ravens each diving at a zombie). Long
  Cut is not in this set. Still as picked before: Rising Voice, Skyrim's shout button, the Dragon Slayer as its wonder, the Rapier and touch spells removed.
  Its greatsword the Word-Wall Blade in a **darker version** (black stone, dark iron, runes and cracks; prompt given 22:35 - waiting for his front, back and
  side pictures and his words for its magic). Still to ask: each shout's numbers, tiers and Legendary layer. Black never drew through effect-shader cards:
  its black must be opaque geometry or lit (BSLightingShader) alpha.
- **The Doomcaller's sword (Dec 21, 22:35-22:55):** his pictures references/doomcaller/sword_front/back/side.png (black stone blade in a dark iron frame, a
  column of claw-cut runes, tattered-wing guard with a stone mask, black leather grip with three silver bands, clawed stone pommel). His picks: **Mask on
  both sides** (as the side picture; the back picture's plain guard not used), the tiers the **same steps** as the sickle, scythe and wand, its look "Black
  smoke and cold white magic visuals on the sword". Its abilities (22:49, his pick **A, Shadow Edge**): Tier I light
  **Afterimage** (your shadow repeats the same cut half a second later), Tier II heavy **Long Cut** (a giant blade of black smoke with a cold white edge
  through everything ahead), Legendary **Doom** (every 15 kills the next shout costs no cooldown and hits twice as hard).
- **Clips and question cards (Dec 21, 22:55):** "I don't see the clips until after I answer these" - never ask Keep/Redo on a card in the same turn as the
  clips: send the clips, end the turn, and ask in the reply's own words.
  His word on the three (Dec 21, 22:51): "1-3 look good but they need to be hyper realistic and feel like it packs more of a punch they also need sound
  effects" - round 2: the same ideas, more real and harder hitting, with sound.
  Round 1's clips: arcane_serpents.mp4, void_rift.mp4, javelin_ghost_burst.mp4 (tools/voidlook.py, tools/glpreview.py). Their flight, opening and
  growth are only in the preview so far - src/Gun.cpp, DestSpells.inl, Classes.cpp and fxmap.ini still to be written once he keeps them.
  Then (23:04): "the visual effects need to be 3D no paper thin visuals" - every effect a body with depth (round tubes, volumes, solid stone, real smoke), never a flat
  sheet or crossed cards; holds for every effect from here. Round 2 built: tools/voidlook.py (tube, stone, star, dust), sounds tools/voidsounds.py
  (assets/sound/v2/27_Dec21, ElevenLabs), preview with sound tools/glpreview.py - waiting on his word; the game code (weave, ThrowStones, shake, the sounds' rows) after it.
  (23:20): "These are AMAZING fantastic work!!! Keep them as they are and approve them. If we can make all of the visual effects for my weapons and spells this is
  the direction I want to go" - all three **approved** with their sounds, nothing changed from the clips. **The standard for every weapon and spell effect from here:**
  round 2's kit - real forked lightning, smoke carried through a flow, bodies with depth, the ground cracking, stone and a wall of dust thrown, light on what's near,
  the dead thrown, camera shake, a layered sound on every beat - each effect still its own idea and colour. The game must match the clips.
  In code (88173d8a, compiles; not installed or seen in game): src/MageFx.inl and its callers; the poisons a self-cast. The Doomcaller's sword built from his
  three views (tools/doomsword.py: each round part turned from the front and side outlines, relief off a depth map) with its tier looks (tools/doomlook.py,
  its own solved smoke tools/doomsmoke.py) - previews sent (Dec 22, 01:08). (01:11) "It's perfect this is the level of quality I've been looking for", the tier looks
  "look perfect. Proceed with the swords moves" - model and tiers **approved, unchanged**; doomsword.py's way (three views, turned parts, depth relief) is how every
  picture-built weapon is made from here. Nothing of the class is in the plugin yet.
  The sword's moves (tools/doommoves.py, sounds tools/doomsounds.py, assets/sound/v2/28_Dec22): Afterimage (the shadow sword alone repeats the cut 0.5 s later, half your
  hit), Long Cut (half a zombie's health along a 9 m line, 5 s cooldown), Doom (the 15th kill wakes the sword, lit until the next shout) - from the clips (Dec 22, 01:36)
  "Those moves are approved". The game must match the clips.
  The six shouts (Dec 22, 01:39, his picks): upgraded **like the other classes** (each Base to Legendary, stronger each tier, a new effect at Legendary - no three-word
  hold), unlocked in this order: **Creeping Dark** (free), **Black Wings** (2nd city), **Raven Storm** (4th), **Nightfall** (6th), **Maw** (8th), **Shadow Twin** (9th).
  Their numbers and Legendary effects (01:43, "All of the above looks good"; damage a share of a zombie's health, Base -> Legendary):
  Creeping Dark - spikes in a line 8 -> 14 m, 50 -> 100%, 15 -> 10 s; Legendary **Impaled** (survivors pinned 3 s). Black Wings - a dash 8 -> 12 m on smoke wings, 40 -> 80% to all
  passed, unhurt meanwhile, 12 -> 8 s; **Second flight** (again within 3 s). Raven Storm - 5 -> 10 ravens, a zombie each, 50 -> 100%, 20 -> 14 s; **The flock returns** (a raven that kills
  dives at one more). Nightfall - hidden 5 -> 8 s, 40 -> 28 s; **From the dark** (the first hit out of hiding 4x). Maw - 3 -> 5 m wide, drags in for 4 s, swallows 4 -> 8 whole, bosses lose
  10 -> 20%, 45 -> 32 s; **Still hungry** (as it closes a blast of bone and shadow, 50% within 6 m). Shadow Twin - your full shadow copies every swing 10 -> 15 s at half your hit, 60 -> 42 s;
  **Twin's voice** (it copies your next shout). Rising Voice: each sword kill takes 2 s off the current shout cooldown. Doom on Nightfall doubles its time, on the Maw the number swallowed.
  Looks: solid black bodies with cold white edges, real black smoke, cracked ground, thrown stone, each its own sounds. His reference pictures from my prompts (notes/doomcaller_prompts.md):
  the Maw and the raven (3 views each), six Magic-menu pictures, the class picture.
  From the clips and pictures (Dec 22, 08:52): "I approve all of it really well done" - the six shouts (tools/doomshouts.py, shoutkit.py, shoutsounds.py), the six Magic-menu pictures and the
  class picture **approved**; the game must match the clips. Next: the class into the plugin, and its armour set (asked).
- **The Doomcaller Set (Dec 22, 09:01, his picks, "1. A 2. A 3. A 4. A"):** made from Skyrim's **Nightingale** armour, reshaped and retextured to the approved class picture (black leather, dark
  iron, a deep hood, a torn cloak); tiers the **same steps as the sword** (Base plain; Tier I the leather's runes glow cold white; Tier II black smoke off the cloak; Legendary the edges glow);
  bonuses **Voice** (5 / 10 / 15 / 20% less damage like every set; Tier I shouts recharge 10% faster, Tier II each sword kill takes 3 s off the shout instead of 2, Legendary shouts recharge 25%
  faster); **the face shows** under the hood. Order: front, back and side pictures (ElevenLabs, made by me) for his approval, then the model, then a turntable on a man and a woman, then in game.
  From the four pictures (references/doomcaller/armor_front/side/back/woman.png; Dec 22, 10:23, "1. Keep. 2. B 3. A"): the design **approved**; the leather a **truer black like
  the sword** (not the pictures' worn brown); the small metal charms hanging off the belt **removed**.
  (11:59) "2 after the armor is done install the whole class and replace anything spellsword that was old." Built and **installed with the game closed** (Dec 22, 13:19): the armour (tools/doomarmour.py:
  cuirass with hood, cloak and legs in one, gauntlets, boots; no RaceMenu body sliders), the class in the Spellsword's place with its record ids kept (internal keys still read spellsword / touch_flame..gale =
  Creeping Dark, Black Wings, Raven Storm, Nightfall, Maw, Shadow Twin; the sword is the 'madness' record, "Word-Wall Blade"), src/DoomShouts.inl (rules), src/DoomFx.inl (looks, the clips' own timings),
  tools/doomexport.py (thorns, Maw, raven, wings as lit jointed NIFs; src/DoomShapes.h). The shouts are lesser powers on the shout button, their own cooldowns shown on the shout meter. Shares of a zombie's
  health kept exactly on every night. The Dragon Slayer's quest (The Forging) had asked for kills with each touch: now 5 with each of the six shouts (my call, for him to overrule); Spellbinder's Draught now
  makes shouts hit 25% harder (my call). The Rapier, touches, imbue looks and old set moved to Data\_to_delete\spellsword_dec22. **Nothing of it seen in game yet.**
- **Coating the sickle, the cast (Dec 21, 22:55):** the arm sweep posed in code "feels clunky and not smooth" - his pick **A, Skyrim's own self-cast** with a
  one-handed weapon out (mlh/mrh_self*, as Oakflesh is cast): the free hand charges and releases, and on the release the coat lights the blade guard to tip.
  Movement::PoseCoatSweep goes.
- **A signature ability for every class (Dec 12, 14:50):** "so far only the spellsword has a special class ability that imbues the sword
  with a spell what kind of special ability could we add to the other classes to make them unique?" His picks: Alchemist **Acid
  catalyst** (any of your spells hitting a zombie that carries the sickle's acid burn bursts the acid out to the zombies round it);
  Battle-mage **Overcharge** (hold both hands' spells together: they fuse into one bigger spell); Summoner **Bound pact** (each summon out
  gives you a small bonus of its kind - wolves speed, an atronach its element's resistance, draugr armour); built **With each class's
  six** (the Summoner's with its six summons, and so on; the Alchemist's and Battle-mage's when their classes are next touched).
- **Weapon shine (Dec 7):** "the handle and designs shouldnt be shiny but the blade of the weapons should be shiny." For
  the scythe his pick is the whole metal head shining, only the handle matte (tools/weaponshine.json).
- **The flasks replaced by hand spells (Dec 9, 23:16):** "I'm about done with how long the flasks have been taking us" - then "For the
  alchemist kit I think I want to have the sickle as the class weapon that can be upgraded and 6 new alchemist style hand spells. The
  sickle and the spells should be able to be wielded on left or right hand." His picks: the six **Ingredient spells** - Nightshade Spray
  (poison stream), Fire Salts (burning splash), Frost Salts (freezing mist that slows), Void Salts (shock arcs), Deathbell Cloud (weakens:
  they take more damage), Vampire Dust (drains life to you); hands **Any mix** (each hand the sickle or a spell; a spell in each hand;
  never two sickles); casting **Magicka cost** (Skyrim's own casting, paid with magicka, no cooldowns); the six flasks **Removed** (out
  of the game and the workshop; their files only in the repo history). Unlocked and upgraded like the other classes' six (first free,
  then the 2nd, 4th, 6th, 8th, 9th city; Base to Legendary, a new layer at Legendary). (A blade-oils idea came first; superseded.)
- **Casting animations (Dec 9, 23:20-23:58):** "I'm thinking about bringing back the dynamic casting animations mod" - he meant the
  casting animations, not Dynamic Animation Casting (that one only casts spells off animation events; restored, then moved back to
  Data\_to_delete\spellmods_dec8). His pick **The casting anims**: the spells use Goetia Animations - Magic Spell Casting and Dynamic
  Random Spell Idle (OAR, both installed) - they stay as requirements. This replaces the Dec 6 plan of our own casting animations.
- **The sickle complete (Dec 9, 23:45):** "the sickle is complete awesome work" - model, tier looks, Hooking Slash, Acid Ball (Tier II
  light, 2 s), Acid Shockwave (Legendary heavy, 5 s: a green ring rolling 5 m along the ground with small acid bursts on its edge).
- **The six spells, how they play (Dec 9, 23:47, his picks):** cast styles **Mixed, as listed** - Nightshade Spray hold (a poison
  stream), Fire Salts tap (a thrown burning splash), Frost Salts hold (a freezing mist cone that slows), Void Salts tap (a bolt arcing
  to 2-3 nearby), Deathbell Cloud tap (a lobbed cloud lingering 4 s, weakens: they take more damage), Vampire Dust hold (drains life
  to you). Legendary layers **These**: Nightshade - the poison jumps to neighbours when one dies; Fire Salts - the splash leaves a
  burning patch; Frost Salts - the slowed long enough freeze solid; Void Salts - the arcs chain twice as far; Deathbell - the weakened
  burst into spores when they die; Vampire Dust - overflow healing becomes a short ward. Hands **Skyrim spell hands** (each spell's own
  hand effect from Skyrim's spell art). Both hands **Skyrim dual-cast** (the same spell in both hands cast together is stronger).
- **The sickle swung as a mace (Dec 9, 23:48):** "I want you to change the combat moves to a mace for the sickle please the one handed
  sword animations dont look right" - kOneHandMace, WeapTypeMace, the Iron Mace's sounds.
- **The set and brews carried over (Dec 10, 00:0x):** his pick **Carry over** - the Alchemist Set: Tier I spells cost 15% less
  magicka, Tier II they reach 20% wider, Tier III each spell kill heals 2%; Volatile Tincture spells reach 25% wider, Quickhand
  Elixir spells cost 25% less, Catalyst Philter the dead your spells hit take 15% more for 5 s. (src/AlchSpells.inl; the numbers of
  each spell are small calls, listed in the workshop for him to overrule.)
- **Alduin's Bane and the icons (Dec 14, evening, his picks):** Alduin's Bane from **Picture 1** of the ElevenLabs concepts
  (references/bane/bane_eleven.png: a black dragon-bone greatsword, ember cracks and gold runes down the blade, a serrated edge, a dragon
  skull with red eyes at a wing crossguard, a scaled grip with gold bands, a dragon claw holding an ember gem at the pommel) - built 99%
  identical, its new moves asked first. The coloured icons (inventory and Magic menu) **From the item's own art**: his approved reference
  pictures (the class weapons, wonders and the 12 spells) cut into icons; ElevenLabs sheets of 6 only for the Tablet and Dragon Priest
  weapons and the armour.
- **Weapon effects come off the blade (Dec 14, 19:17):** "for the weapon effects, it should be not directly attached and painted over the model
  like it currently is. It should be 3D and come from the weapon's blade. But not hard attached. So if you could imagine a sword blade on fire,
  the flames would be moving like fire does with hyper-realistic physics ... It would be coming off of the sword, from the sword." Every class
  weapon's and wonder's effect is redone this way (the new models changed their shapes). Alduin's Bane identical to Picture 1: the ember
  cracks, the smoke and embers, the glowing eyes and the glowing orb in the pommel. "go back through all of the finalized reference photos and
  make sure the in-game item is identical to the reference photo for the weapon model and visual effects around the weapon." Also still to do:
  the Spellsword class polish, the wands "much cooler and well done" (new ElevenLabs pictures - prompts on the catch-up board), and the beams
  not staying on the wand or hand while moving. He must see previews of each model and its blade effects beside the reference (99% identical)
  before they are final. The catch-up board (docs/workshop/catchup_dec14.html, https://claude.ai/artifact/WS6tTAvhQD6pTUSMAtyrRW) holds the
  to-do list, the last two days and 50 prompts; it becomes a workshop tab at the next full workshop build.
- **His weapon pictures and the Tablet's pool (Dec 14, 19:37):** he sends his ElevenLabs pictures in the catch-up board's prompt order
  (#1 to #50); each is saved as references/eleven/NN.png and shown on its prompt (tools/catchup_board.py rebuilds the board). "I want to
  remove number 7 from the Tablet of Mysteries loot pool, as well as number 8. 16. 14. 23. 24. 29. 30. 32. 33. 34. 35" - Frostmourn
  Rapier, Silver Reaping Scythe, The Wandering Star (Tablet copy), Bloodmoon Scythe, Aetherium Disc Blade, Harkon's Bloodbite, Razor of
  Dagon, Grasp of Apocrypha, Skyforge Thunder Maul, Spriggan's Heartroot, Frostbite Egg Sac, Tusk of the Herd - out of the pool at the
  next build. "at 9:30, we will complete the whole doc."
- **All the pictures in; more out of the pool; abilities on every swing (Dec 14, 21:48):** every weapon now has its picture
  (references/eleven/01-50). Also out of the Tablet's pool: "I want weapons 11 and 12 removed as well. I also want to remove 18 and 20. And
  I want to remove 27 and 28 and 37 also 38 and 39" (Talons of Woe, Wyrmspine Pike, The Jester's Cane, Chaurus Fang, Sweetroll of the
  Damned, Lil' Atronach, Soul Cairn Lantern, Stalhrim Shatter Axe, Daedra Heart Flail) - 15 stay. "For weapon abilities ... I want them to
  activate even if I'm not hitting an enemy with it. So a light attack ability should show on a light attack swing even if I'm not hitting
  an enemy, unless it is supposed to mark the enemy, like the summoner scythe, or it gives a debuff." Bugs: "only certain weapons would work
  to break the Echo Alter Trial seals. Like throwing the javelin wouldn't break the seal. So I need all magic and physical weapons including
  throwables, to be able to break the seal after the elite has fallen"; "the Inventory slide speed increasing only happens after I use the
  test kit."
- **The classes redrawn (Dec 18, 18:20-18:40, his picks):** "I need Alchemist to be more like of a melee support class. It's like a
  rogue." The Alchemist's six hand spells (Nightshade, Fire Salts, Frost Salts, Void Salts, Deathbell, Vampire Dust) **Removed from the
  Alchemist**; in their place six **blade poisons** for the sickle, **cast like a spell** from the other hand: each coats the sickle for
  60 s and replaces its acid ("there can only be one debuff applied on the sickle at one time"), then the blade goes back to the acid
  until a poison is cast again. Base sickle = the acid. Unlocks in this order: **Bleed** (free), **Weakness**, **Fire oil**, **Drain**,
  **Paralysis**, **Frenzy** (2nd, 4th, 6th, 8th, 9th city). Tiers **Stronger + new layer at Legendary**: Bleed - a bleeding zombie that
  dies sprays blood that bleeds those near; Weakness - the weakened take crits; Fire oil - leaves a burning patch; Drain - overflow
  healing becomes a short ward; Paralysis - freezes those near the struck too; Frenzy - the frenzied explode when killed. Look **each its
  own colour + particles** on the blade. Weapon **Keep the sickle**; wonder **Keep the Catalyst Wand**.
  Signatures (18:33): "I do think I want each class to have their signature ability." Spellsword - holding any spell in the other hand
  imbues it into the Spellbound Rapier, "Only that sword"; Alchemist - "debuffs last 10 seconds longer. All debuffs in the whole game"
  (every debuff an Alchemist puts on, from any source; **Replace Toxic chain**, Acid Catalyst gone); Necromancer **Raise the fallen**
  (zombies you kill have a chance to rise as your own undead for 15 s; replaces Bound Pact); Battle-mage **Keep Overcharge**.
  The details (Dec 18, ~18:45, his picks): Raise the fallen **10%, doesn't count toward the cap** (the risen dead never take one of the
  4 summon slots); the blade poisons **Magicka, low** (about 30 magicka a coat); the Alchemist's +10 s **only debuffs on enemies** (the
  60 s coating is not stretched); the egg and boss that leaned on the six brews **Six poisons instead** (Craft the Wand: the six
  poison-wrapped dead each killed with the matching blade poison; the Matriarch swirls the six poisons' colours).
  The looks (Dec 18, ~18:50, his picks): the coatings **my suggested set** - Bleed deep red drips, Weakness sickly yellow haze, Fire oil
  orange flame along the edge, Drain crimson-violet wisps drawn back to you, Paralysis pale cyan sparks, Frenzy hot magenta smoke; a
  poisoned zombie **matching fine particles** on its body (as the acid's poison hit); the risen dead **violet eyes + mist** (the
  Necromancer's dark violet mist off it, violet eyes, your violet bar over it); order **class redesign first**, then the egg fixes.
  (Dec 18, 18:42) "make a emblem. It looks really high quality for all of the debuff effects in the game, and any weapon that causes the
  debuff effect should have that little icon next to what the debuff does and how long it lasts, as well as the name of the debuff in
  the weapons card in the inventory, so that players know what the icons mean." CC (paralysis, frenzy, frozen solid) keeps its own time
  under the Alchemist's +10 s (his pick **Damage/slow only**).
  His picks (18:50): emblems from **ElevenLabs prompts** (mine, he makes the pictures, I cut the icons), style **Round rune-coin** (dark
  metal coin, rim, the symbol in its colour), shown **Over enemy bars, Weapon cards, Spell cards too, A legend page** (Dear Diary), card
  times **your real time** (e.g. "Burning 14 s (+10 Alchemist)"). Prompts in notes/debuff_emblem_prompts.md.
  His 13 emblem pictures (Dec 18, 19:09) in references/emblems/<debuff>.png, cut by tools/emblems.py into assets/ui/debuffs.png (4x4
  cells of 256, in Gun::DebuffKind order). Shown: over enemy bars (in place of the plain coins, 7 px radius at 1080p, the draining ring
  kept), on weapon and spell cards (our Inventory/Magic card: rows above it; Dear Diary's card: under its name - src/DebuffInfo.inl), and a
  Debuffs page in each class guide (Codex '@debuffs'). New debuff kinds: Bleed, Paralysis, Frenzy, Death Mark (was the Weakened pip) and
  Frozen (was the Slowed pip); the Dragon Priest weapons' effects now show theirs (Keyhammer paralysis, Mistblade slowed, Glacier frozen,
  Storm Blade shocked, Grief Blade and Sealbreaker weakened, Nightcaller paralysis/slowed); Wyrmtooth bleeds.
  The coats' first reel (Dec 18, ~19:25, "Sickle poison coats.mp4"): **Too faint / small** and **Blade's green clashes**; his picks then:
  the edge's green glass **Takes the coat's colour** (back to green on acid), and the coat cast **Hand passes over the blade**, **Posed in
  code** (the free hand sweeps guard to tip in ~0.6 s, the coat lighting along the blade behind it).
- **Class pictures and menu music (Dec 18, 19:52-20:32, his picks):** "I want to give my mod new menu music and new class pictures" -
  the class picker's cards **Hero in action**, his own ElevenLabs pictures (references/classart/, prompts notes/class_art_prompts.md),
  shipped as Data\Interface\CurseOfAlduin\class_<class>.jpg (2x, 2560 x 1440) in place of Lore-Based Loading Screens' paintings
  (src/Hud.cpp DrawClassPicker); the menu music **Nordic epic + BO3 Zombies feel**, **Skyrim main menu**: his "The Shadow of Alduin"
  (references/music/) as assets/music/mus_menu.wav (peak -2.4 dB, faded out over its last 4 s, looping) - installed Dec 18; the old
  Broken Clock track kept at D:\un_tmp\backup_dec18\mus_menu_brokenclock.wav.
- **While he gamed (Dec 18, 20:41-21:55, his picks):** commits now made without signing (his "Fix the commits"; the signing helper
  was lost). Poison coats round 2 (tools/coatfx.py, tools/modelconv/coatshell): each coat carries the sickle's blade with its glass in
  the coat's colour (the sickle's own blade hidden meanwhile), denser/brighter particles; the free hand sweeps guard to tip, posed in
  code (Movement::PoseCoatSweep), the coat's particles lighting along the blade behind it; the poisoned wear fine particles of their
  poison (poison_<k>_body.nif). His six poison pictures (references/eleven2/poison_<k>.png) are the poisons' Magic-menu models (flat).
  The Alchemist class picture: our dragon in place of Skyrim's emblem (tools/classart_emblems.py). Egg pieces round 3: spell ring runes
  all lit, the stake's chain real links wound round it, the brazier's trinkets gone and legs set right, the brass fitting's teeth/
  clamps/boss real blocks on a brass tile, side seams unwrapped (eggrelief `rim`, `unwrap`). The egg bosses' looks (src/Eggs.cpp).
  Installed with the game closed (build ddf5dd4 + coats, poison menu models, emblems, class pictures); the egg pieces wait for his look.
- **The Brewing's cauldron (Dec 18-19, his picks):** the brazier dropped ("looks terrible") for **Skyrim's cauldron** (tools/cauldron.py:
  Skyrim's cauldron smoothed, its textures 4x sharper with grain; egg/brazier.nif), "increase the textures and detail and make the edges
  smoother", and its fire "only visible if you're looking inside of the pot ... rising out of the middle" (deep in the pot, hidden by its
  wall). **Approved** (Dec 19, 01:10) and installed with the game closed.
- **The egg pieces in their steps (Dec 19):** every approved piece now stands where its step's relic stood (STAT egg_<name>, gen::kEggPiece,
  src/Eggs.cpp EggPieceOf): the Ossuary's bone pillars and the Colossus's chain stakes, the Spear's spine shards, spearhead, spell ring
  (the Binding's ground) and spirit-stones, the Wand's blackened wood, brass fittings and cauldrons, the Forging's blade shards and quench
  stones; the small ones (shards, spearhead, wood) hover 80 units up, the rest on clear walkway spots (Curse::SpotClear).
  Installed with the game closed (Dec 19, ~06:40 UTC): build a87c804's plugin and the six pieces not yet in game (blackened wood, blade
  shard, bone pillar, quench stone, spine shard, spirit stone) with their textures; also the five touch palm-strike gusts (flame, frost,
  shock, sun, arcane - fx/<elem>_gust.nif), which the plugin used but had never been copied over.
- **Release check (Dec 19):** all 262 Skyrim files our tools read are byte-identical to Skyrim's own archives (notes/requirements.md);
  the start-up mod check no longer lists the removed spell mods and names the Bone Colossus as required.
- **Dec 19 (01:51-02:25, his picks):** requirements - Experience, Skyrim Immersive Creatures and Diverse Dragons **required**; sounds
  **Make them all** (46 made with ElevenLabs - he added credits - in assets/sound/v2/24_Dec19, wired into the trial pieces, the egg
  pieces and the night beam: notes/sfx_needed.md) - installed with the game closed (build d131456); the Ossuary's bone-ground from his
  picture references/eleven2/egg_boneground.png (top and side views): "make the center have a runic summoner symbol and light purple mist
  over the ground" - not built yet (preview first). (02:25) "Stop after install I'm ready for bed and we'll continue in the morning"
- **The bone-ground's symbol (Dec 19, ~10:20, his pick):** **Necromancer's runes** (the centre slab's summoner symbol built from the
  violet runes on the Necromancer's scythe); light purple mist over the ground.
- **The main story egg (Dec 19, 09:53-10:45, his picks):** my four story acts **not wanted** ("Don't like the sound of this"); "I like the
  puzzles that bo3 has" - **Symbol dials, Simon-says runes, Lockdown / soul fill**; places **Mix** (altar cities and main-quest landmarks);
  lore **text only**: "echo shard with the lore on the items description", **about 12 hidden around Skyrim**; the secret song's three
  objects at **main-quest places**, playing **a new track**; shootable glyphs **part of the egg**. The main quest, confirmed ("Yes that's
  right"): free all 9 Echo Altars (each freed altar's floating stones play a **Simon-says** - solving it reveals **that city's symbol**) ->
  ring **Helgen's bell** and survive the lockdown -> hit the **shootable glyphs** on main-quest landmarks -> set the **four symbol dials**
  (Bleak Falls, Dragonsreach, Sky Haven, High Hrothgar) -> the **soul fill on the Throat of the World** -> **Alduin's Echo** -> the curse
  lifts (no more night spawns). The four wonders and the three dragons stay **side quests** (no longer gates). "the hall of the awakened
  should be accessible when a player learns their first shout and get called to high hrothgar. The pillar of time in there should be where
  you access the new game plus, endless nights, and get Alduin's bane".
- **The main egg's pieces (Dec 19, 10:47-11:36, his picks):** pictures references/mainegg/ (bell, dial, skull); looks: bell runes glow
  green + mist at its foot, dials a beam each toward the Throat once all four are set, skulls faint violet eyes + a whisper within 10 m;
  lore shards the trial's echo shard. Built by carving every view at once (tools/viewhull.py, viewbake.py, mainegg.py) - **approved**.
  Mechanics: Simon-says **stones light, you strike**, wrong = restart the round; dials **random per save, hinted** (4 of the 9 city
  symbols); Helgen **survive 2 min + an elite**; soul fill **the 7 altar stones on the Throat, 30 souls**; glyphs **5, night only**;
  song **Nordic metal** (ElevenLabs, made by me). Full list in notes/main_story_egg.md.
- **The main egg built and installed (Dec 19, ~13:30, build 7f46a02):** his picks then - 10 altars, so **Riverwood starts it** (its Simon-says
  gives the first whisper, the other nine a symbol each); his nine symbols (references/mainegg/city_symbols.png) cut into discs
  (tools/citysymbols.py: sym_<i> blue over a won altar, glyph_<i> green) and carved into the dial's turning face (tools/dialface.py) -
  **Keep all**; the 5th glyph **Western Watchtower** (Skuldafn can't be reached after the main quest); the bell **Floating, cursed**; the
  dials **Strike to turn**. src/CurseMain.inl (in Curse.cpp): Simon-says (strike the heart stone to begin), the bell (strike at night:
  2 min, up to 14 at once, then a red-beam elite), the glyphs (night only, 4 name a dial's city), the dials (answers per save from
  COA_MainSeed), the soul fill (7 stones on the summit, 30 souls, green wisps), the skulls (Kynesgrove, Ustengrav, Ivarstead) and the
  secret song (ElevenLabs music, mus_secret). The Echo of Alduin now waits on the soul fill (Echo.cpp Awake), its siege skipped; the
  Hall opens at MQ104's end (the Greybeards' call). Sounds: assets/sound/v2/25_Dec19 (9 ElevenLabs, 6 synthesized stone notes).
  Found and fixed: the whisper cards' words never showed (Hud::Lore was switched off) - Hud::Whisper shows a chosen card.
  Dev: mainstate, mainset <bit>, mainreset, maindials. Still to do: the 12 lore shards (draft in notes/lore_shards_draft.md, his
  approval), the 12 trial cards (his pictures), the Ossuary's bone-ground.
- **Trial cards and more pictures (Dec 19, his picks):** the 12 trial pictures (references/trialcards/) shown **Faded background** behind each
  trial's column in the altar's Trials section (assets/ui/trial_<id>.jpg, src/HudTally.inl) - installed with the game closed (build f2eb7c1).
  More pictures: whisper cards **one per quest (6)**, lore shards **painted scenes** at **the top of the shard's book page**, the Pillar of
  Time **its 4 rewards + Alduin's Bane** - prompts in notes/whisper_lore_pillar_prompts.md (he makes them; references/cards/<name>.png).
- **Whisper and lore pictures in (Dec 19):** his six whisper pictures (references/cards/whisper_*.png) shown as a banner over each open
  quest in the altar's Whispers tab (the curse's own cards get theirs where they begin) - assets/ui/whisper_*.jpg. His 12 lore shard
  pictures saved as references/cards/lore_01..12.png (in the draft's order), for the shards' book pages when the shards are built.
- **Lore shards and the Pillar's pictures built (Dec 19, his picks):** the lore texts **Yes, build with the draft** (sheets/lore.json); shard 7's
  picture **Keep as is** (Skyrim's emblem on its stone). The 12 shards: BOOK lore_01..12 (his painting at the top of the page,
  Textures\CurseOfAlduin\lore\lore_NN.dds), an Echo Shard hovering and turning near each place, walked into to take (COA_MainLore bits;
  src/CurseMain.inl TickLore). The Pillar of Time: Alduin's Bane its first row (taken or forged again from the Pillar), and the focused
  row's picture (references/cards/pillar_*.png -> assets/ui/pillar_*.jpg) under the menu's title.
- **Ragdolls by the killing blow (Dec 19, his picks):** "make the zombies ragdoll more effective on enemy kills" - **Force by weapon**, **Fix
  stiff/odd falls**, **Limp at once**: the death's push scaled by your last blow on it (src/Director.cpp DeathThrow, Classes::LastBlow):
  light 1H 0.6x low, heavy 1.7x, two-hander 1.5x / heavy 2.4x, dagger 0.5x, bow/crossbow 1.3x from the head, staff 1.2x, frost 0.6x low,
  fire 1.4x, shock 1.6x high, wind/Gale/shouts 3x; a body still standing knocked again after 0.3 s (was 0.6). Logged as "ragdoll:".
- **The new main menu (Dec 19, his picks):** his ElevenLabs picture with our cursed Echo Altar (references/cards/menu_bg_eleven.png; my
  reference still references/cards/echo_altar_reference.png) **Use it, I upscale**; animated **Aurora + dragon, Fog + snow, Altar alive**;
  layout **Title top, words left**. tools/menuscene2.py: 4x upscale to 2560x1440 (menu2_base.jpg), the aurora's light (menu2_aurora.png),
  the altar's runes (menu2_runes.png), the six floating stones cut out and the picture under them filled (menu2_stones.png), and
  src/MenuScene2.h (Depth Anything V2 depth and aurora weight on a 128x72 grid, the stones' boxes, the dragon's ellipse). src/Hud.cpp
  MenuScene2: the picture drawn as a mesh bent by its depth (parallax with the cursor), aurora folds rippling and breathing, the dragon
  drifting and swelling, the stones bobbing/swaying/turning, runes pulsing, three fog bands, falling snow (in place of the old embers),
  the title at the top, the words down the left. Preview tools/menu2preview.py. The old Alduin painting stays the fallback and the
  loading screens' picture.
- **The menu, cleaned (Dec 19, 14:35, his picks):** "clean up the smearing around the Echo Altar's rune stones above the pillars", the "white
  flickering lines on the bottom of the screen", and the type and colours to suit the new picture - **Cinzel** (title Cinzel Bold, words
  Cinzel Regular - assets/fonts, Interface\CurseOfAlduin\fonts) in **Pale silver + curse green** (silver letters, the chosen word, the title
  line and glows green). The two stones over the pillars now stay in the picture (nothing cut or filled - MOVES in tools/menuscene2.py); the
  four in the sky carry a feathered ring of their own sky. The lines were the fog texture's dense bottom row bleeding in at its v 0/1 edge -
  the bands' uvs kept inside (0.02-0.985). Installed with the game closed (build 932c335 + the four menu2 pictures + both Cinzel files).
  Next: his 10 loading pictures (notes/loading_screen_prompts.md) - our own loading screen, then Load Screen Compendium dropped.
- **The menu's fog, one sheet (Dec 19, 15:22):** "The fog layers need to blend to the landscape and the dark area on the left side better so it
  doesn't just look like 3 lines of fog" - the three bands gone; the fog is one sheet on the picture's own grid (it leans with the land), two
  seamless layers of flat wisps (assets/ui/menu2_fog.png, tools/menufog.py) drifting opposite ways, its thickness a field: a thin veil over the
  far valleys thickening into banks below the altar, its top rolling along the land, thinner over the altar's platform, carried right across
  into the dark left. Installed with the game closed (build 300999c + menu2_fog.png).
- **The menu's title, snow, gold, wind (Dec 19, 16:19-17:46, his picks):** snow "more fine particles instead of a blur" (tiny soft dots with a
  faint halo), then "too many" (500 flakes); the green-fire title tried and dropped ("I don't like the text effect"); "make 'The Curse Of
  Alduin' text 3D that look like stone with cracks and a green pulsing glow in the cracks" - ElevenLabs blocks any picture spelling "Alduin",
  so his pick **Stone sheet + my letters**: his stone picture (references/cards/title_stone_eleven.png) cut into the exact Cinzel Bold letters,
  each letter from its own patch of it, bevelled and cut deep (tools/titlestone.py -> menu2_title.png + menu2_title_glow.png, the green laid
  on as light pulsing over 3.2 s; Hud.cpp g_m2Title, AddOn additive blend), set closer (0.10 tracking) and 0.74 of the screen wide; "remove
  that line under the title" (gone on the new menu); "Make the selected menu button glow a brighter gold"; the old fire crackle bed gone -
  his pick **Cold wind + snow** (ElevenLabs, made by me: menu_wind_loop_1.wav as sx_menu_ambience_loop). Installed with the game closed
  (build 9ef58a4 + the two title pictures + the wind). Loading screen: his 9 pictures (references/loading, #5 not sent, #10 was a copy of
  #1's Hall) as assets/ui/load_NN.jpg and a preview (tools/loadpreview.py: silver rune ring, green arc of motes) - waiting on his OK.
- **The logo, the loading screens (Dec 19, 18:22-20:04, his picks):** the title tried lower, with a darker sky and green mist, then on his
  stone plaque (references/cards/title_plaque_eleven.png, tools/titleplaque.py; two lines in its band - kept in Hud.cpp, unused); then "a logo
  above the menu selections on the top left" - his ElevenLabs logo (references/cards/logo_eleven.png: a stone dragon skull in a rune ring,
  stone wings, its own transparency) **is the mod's logo** (tools/menulogo.py: menu2_logo.png, and its light in three layers -
  menu2_logo_glow.png the cracks, _runes the ring's runes, _eyes). On the menu: "smaller and centered with the menu buttons", cracks and runes
  breathing over 3.2 s, "make the green eyes pulse green" (1.6 s). The altar in the picture "pulse and glow a little bit" (its runes deeper,
  menu2_runes_glow.png laid on as light). Loading: **every** loading screen ours (Hud.cpp DrawBootScreen - the launch, a new game, a save,
  and doors/fast travel drawn over Skyrim's, g_doorCover): one of his 9 pictures per load (load_NN.jpg) pushing in, and the logo in the
  lower right as the loading ring - "make the runic symbols glow green in a circle indicating a loading circle", "glow brighter" (a fan of
  wedges round the ring's middle, each lit by how lately the turning head passed, laid on twice), the eyes pulsing, LOADING under it.
  Load Screen Compendium no longer needed (out of the start-up check and notes/requirements.md); Lore-Based Loading Screens still gives the
  new character's setup cards their paintings. Reddit avatar: build/logo/CurseOfAlduin_avatar_512/256.png. Installed with the game closed
  (build ed3552a + the logo layers, the altar glow and the 9 loading pictures).
- **No old loading screens (Dec 19, 23:35):** "If there is a risk of the old stuff showing just delete the old loading screens so everything
  is up to date with no risk of showing old content" - every loading-screen record in the load order set aside in code (src/Events.cpp
  NoOldLoadScreens); on his PC moved to Data\_to_delete\loadscreens_dec19 (never deleted): LoadScreenCompendium.esp (and taken out of
  Plugins.txt - the list before kept as D:\un_tmp\Plugins_before_loadscreens_dec19.txt), Meshes\loreloadscreens, and 455 of the 470
  paintings in Textures\loreloadscreens - the 15 our menus still show (the setup cards, the Codex chapters, the class guide, the old
  menu's fallback) stay. Installed with the game closed (build bbbca5c).
- **The armour kept, the cloak's physics, the other three classes (Dec 22, 13:44):** "Armor is fucking fantastic very well done", "Yes those changes are good" - the Doomcaller
  Set and its two changes (The Forging's 5 kills with each shout, Spellbinder's Draught) **approved**. "Also make the cape on the doomcaller armor have real physics when the player is
  moving around": its cloak on 56 cloth bones for FSMP (tools/doomcape.py; tested on Bullet with FSMP's own settings, tools/capesim.cpp, `doomarmour.py cape`), kept off the body by hidden
  shapes; the cloth meshes (armour/doomcaller/cloth) worn only where FSMP is installed (Classes::ClothCloak), the plain ones otherwise - no new requirement. "I think the best visually
  is the doomcaller class you just made. Can you make sure the other 3 classes have the same level of quality for the visuals, weapons and spells?" - the audit in notes/class_quality_dec22.md.
  The cape **installed with the game closed** (Dec 22, 14:06: build a304d6c's plugin, the 16 cloth meshes, DoomcallerCloak.xml; the plugin before it in D:\un_tmp\backup_dec22_cloth); its clip sent, **not seen in
  game yet**. Asked: Skyrim's own spell art remade too?, new armour for the three?, which class first.
- **The other three brought up to the Doomcaller (Dec 22, 14:27, his picks "1. A, 2. A, 3. A-C in that order. 4. Anytime is good"):** "Cape physics look amazing" - the cape **approved**. **Remake them all**,
  Skyrim's own spell art too (Fireball, Ice Lance, Chain Lightning, the Sunbeam, the summoning portal) - each ability's idea, damage and cooldown kept, its look and sound rebuilt to the Doomcaller's standard;
  **a new armour set for each of the three** the Doomcaller's way (pictures approved first); order **Battle-mage, Necromancer, Alchemist**; his PC **any time** for testing and filming (Dec 22).
  From the first clip and pictures (Dec 22, 18:07): the remade **Fireball** (tools/magespells.py, magefire.py, magesounds.py) "Keep the fireball it looks great" - **approved**, the game must match the clip;
  the Battle-mage's armour **B** (references/battlemage/armor_front_b.png: midnight robe with wide gold knotwork, engraved steel breastplate, star-carved shoulder plates, the long open robe).
  (18:08) "Make sure the cloths like robes or capes have physics on all the class armor sets": every class set's robes, capes, skirts and wide sleeves on cloth bones the Doomcaller cape's way (tools/doomcape.py, FSMP; plain meshes without FSMP).
  From the four clips and armour views (Dec 22, 18:57): Ice Lance, Chain Lightning, Sunbeam and Overcharge "keep them but the hand visuals around or in the palm of the players hands should look closer to skyrim
  casting a calmer orb of energy or elements around and in the hands. there needs to match the animations I have in my mod in game on skyrim. Give the effect preview less screen shake" - so in the HANDS only, a calm
  orb of the element held in the palm is what he wants (the "no orbs" rule stays for everything else), it follows the mod's own casting animations (Goetia, Dynamic Random Spell Idle), and every spell shakes the
  screen less. The armour's side, back and woman views **approved**; its tiers **the same steps as the Doomcaller's** (Base plain; Tier I its runes and stars glow blue; Tier II blue mist and fine sparks off the robe;
  Legendary the edges glow); its bonuses **approved**: 5 / 10 / 15 / 20% less damage, Tier I spells cost 10% less magicka, Tier II each spell kill gives back a little magicka, Legendary Overcharge hits 25% harder.
- **Enemy arrival, the Dragonborn Cloak, every item's model and card (Dec 22, 19:23):** "I also want to remake the enemy spawning visual effects and the dragon born cloak for a light source. Make sure all the items
  and spells in my mod have their own unique 3D model to preview in the Skyrim inventory as well as its inventory card showing its stats and have the items description for example what debuffs it does or special
  abilities like 5% less damage taken." (The first two: his looks asked before anything is built. The third: an audit of every item and spell - its own model, its stats, its description with real numbers.)
  His picks (Dec 22, 19:30): the dead arrive through a **cursed portal** (a ragged tear of green energy opens in the air, they stumble out of it, it snaps shut; bosses and elites red and bigger) - in place of the
  night beams; the Dragonborn Cloak **dragon souls** "but make it subtle so it's not too distracting while fighting" (calm streams of gold and white soul light drifting off your shoulders).
- **Physics seen working in the game; damage the size of its visual (Dec 22, 19:30):** "Also make sure the armor has physics on the parts that would make sense to move with the player like a cape or robe is actually
  working in the Skyrim game. Also make sure the area of damage on spells and abilities is the size of the visual animation of it." - every set's cloth checked on film in his game, not only in the preview; every spell's and
  ability's hurt radius/length the same as what is drawn.
  Built and tested in his game (Dec 22, evening): all six hand orbs, Chain Lightning, Overcharge and the Doomcaller's cape seen working; the Battle-mage Set (tools/magearmour.py, robecloth.py) seen on film with its robe
  trailing at a run and billowing on a jump. Found there: 84 bones on one shape crashed the game the moment the robe was drawn (Skyrim holds 80) - heavy shapes are cut in two and tools/bonecheck.py stops any build that breaks
  the limit; the robe read as plain black (lifted to a visible midnight blue); the bracers were a smear in first person (tools/magebracer.py engraves them clean). **Always look at armour in first person too.** Waiting on his
  Keep / change: the cursed portal (tools/deadportal.py) and the dragon-souls cloak (tools/dragonsouls.py), both previews only - not in the game.
  Later that night (Dec 22, 21:40): "I'm gonna game for a bit, so don't use my PC, but let's keep building stuff" - built and previewed off his PC until he says. The orange particles circling him are the old
  Dragonborn Cloak's embers (its dragon-souls replacement is a preview, waiting on his Keep). The Sunbeam ending a metre from the hand was its ray meeting the spell's own projectile - fixed, installed, not yet seen in game.
  From the Maw's clip: thrown stones hung in the air on a hillside and the ground cracks lay level and stayed black in mid-air - both now follow the land (src/MageFx.inl LandLie, OnLand), not yet seen in game.
  (Dec 22, 21:53) "I like the current Dragonborn cloak with the embers instead of the dragon souls, but just enhance the current one. So make it 4K, nothing blurry. And it should look really high quality. It
  shouldn't be distracting or get in the way of seeing what's going on. The clothing physics look really well done. Good job." - the dragon souls **dropped**; the embers remade as real solid flakes of char and splinters
  on a 4096 sheet (tools/embercloak.py, fx/embercloak.nif; flown by src/Gun.cpp TickLightOrb: slower, calmer, none before your eyes in first person); the class sets' cloth physics **approved**.
  The Necromancer's scythe moves remade, previews only (tools/necrospells.py, necrosounds.py): Death Mark three bone hooks in the chest bound by a soul thread; Soul Rip the dead one's own soul dragged out of its body into the
  blade; Soul-fed Blade ghost fire over the scythe's whole blade; the summons climb out of the split ground in place of Skyrim's portal - waiting on his Keep.
  (Dec 22, 22:09) "1. Dragonborn Cloak is approved. 2. all approved. 3. B 4. All approved." - the ember cloak, Death Mark, Soul Rip, Soul-fed Blade, the summons' rise and the cursed portal **approved** (the game must match the
  clips); the Necromancer's armour **B** (references/necromancer/armor_front_b.png: blackened iron with burial knotwork, a collar of rib bones, a horned skull shoulder, torn violet shroud cloth, a ragged cloak).
  (Dec 22, 22:28) the Necromancer armour's four views **approved** (no belt charms or straps); its tiers the **same steps as the others** (Base plain; Tier I the runes glow violet; Tier II violet mist off the cloak;
  Legendary the edges glow); its bonuses **approved**: 5 / 10 / 15 / 20% less damage, Tier I summons cost 10% less magicka, Tier II summons last 15 s longer, Legendary summons hit 25% harder.
- **A handful through each portal (Dec 23, 00:15):** "can you make it so the portal summons a handful of zombies that walk out instead of one per portal" - three to five of the common dead share one
  green portal: it stays open while they walk out one after another, then snaps shut (src/Director.cpp Gate, JoinGate, Squad). The night's count, how many walk at once and how many rise a minute unchanged; elites and
  bosses keep a red one each. (The rot-seal's dead still come out of its own green smoke.)
  (Dec 23, 09:09) "Necromancer armor is a keep and approved. Soul rip A. Pack leader Mead A. And make the necromancer armor ability be the damage reduction like the others and +1 summon slot per upgrade starting at
  1 base and max being 4 legendary and the perk can make it 5 total." - the Necromancer Set **approved**; its bonuses now 5 / 10 / 15 / 20% less damage and **1 / 2 / 3 / 4 summon slots** (this replaces the cheaper, longer
  and harder-hitting summons, and the flat 4), Pack Leader Mead one more, 5 at most (NecroSlots; the spell's Bonelord takes one, the greatblade's own and the risen dead none; a Legendary pair needs two slots); **Soul Rip**
  also takes the soul of the marked who died in the last 3 s - the bone hooks stay in the body meanwhile - and a light blow that kills outright marks as it lands.
  (Dec 23, 12:07) "I like B for the alchemist armor set" - the Alchemist's armour **B** (references/alchemist/armor_sheet_b.png: leaf bronze, a serpent-head shoulder, a vial strap, a green waist cloth). The portal "looks good but I
  think it needs some more oomf while it's sitting there open and enemies popping out of it, also make it a darker green color and instead of a solid image it should look like a real portal and the placement of the portals
  should be smart around the world so they aren't spawning surrounding the player within 10m" - a turning tunnel you look down into, a ring of stones round it, the mouth heaving as each comes out; never within 10 m, each wave
  from about one side of you. From its preview (12:24): "Very good I approve those portals" - **approved**, the game must match the clip. (12:15) "the necromancer summons look like they spawn floating in the air that needs to be fixed" - they rise on the floor under where you aim, never at a foe's chest height or up a wall.
  From the clip and the armour's views (14:53): "The summoning portal for enemies looks weird around its edges like static lightning and rough edges can you clean up the spawn portal? Please solve the zombies standing still bug." The
  Alchemist armour B's four views **approved**; its tiers the **same steps as the others** (Base plain; Tier I the engravings glow green; Tier II green mist off the cloth; Legendary the edges glow); its bonuses **approved**: 5 / 10 / 15 /
  20% less damage, and the debuffs last 2 / 4 / 7 / 10 s longer.
  (15:02) "Awesome the portal looks much better now. Can you also make sure all of my mods sound effects and the base Skyrim sound effects are all controlled from the same settings audio sliders?" - the cleaned-up portal **approved**
  (a smooth ring of flowing green, no lightning, no spikes); every sound, ours, Skyrim's and other mods', under Skyrim's own sliders (Audio::OneTree: those that hung outside put under Effects).
  (16:32) "Can you make sure the portal where enemies spawn from is 3D and visible 360 degrees so the back doesn't look terrible compared to the front" - its mouth always turns to whoever looks at it, its ground stays put; filmed from the
  front and from behind, the same; the tunnel's far end closed (built, not installed yet). The standing-still zombies: they had lost sight of you - each is now told where you are five times a second; a Riverwood wave of 36 came out and none stood still.
  (17:34) "Don't use my pc right now I'm going to game for a bit but I want you to keep working" - built and previewed here until he says. Waiting on his Keep: the Alchemist Set, and the sickle's **Acid Ball** and **Acid Shockwave** remade
  (tools/acidspells.py, acidsounds.py: real glossy liquid - a heavy glob that bursts into drops and puddles; a knee-high wave rolling to 5 m), previews only, not in the game.
  (17:44) The Alchemist Set "looks good, but make sure all of the clothing parts that would make sense to have real physics like the other armor sets. And make the snake on the shoulder, make its fangs sharper because they look really thick
  right now. And there also looks like there's a bunch of floating parts" - otherwise "it's perfect". (18:12) the Acid Ball and Acid Shockwave **approved** ("looks great", "keep that"; the game must match the clip).
  (18:46) his playtest and what comes next, item by item in notes/playtest_dec23.md: **perks** down to 8 (4 general, 4 class specific), 5 at most, taken by crushing the perk's rune in the hand, its magic drawn into you like a dragon's soul (this
  replaces the brew bottles); then every weapon gone over again once the armour is done; then the Easter eggs, boss fights, the High Hrothgar room and the Pillar of Time - the whole mod gone over again.
  (19:14) "I want to make new higher quality weapon models and visual effects for all of the weapons in my mod except for the doomcaller class. That one looks the most polished. Also make sure all the items weapons spells and armor in my mod
  have descriptions in their inventory card and the 3D model above the card should be the perfect size so it's centered with the card and not too small to see" - every weapon remade the Word-Wall Blade's way (his picture approved first, then the
  model, then its effects), the Doomcaller's kept. The sickle's green beams found (its rune glow over Skyrim's 65,535 limit, cut off: tools/modelconv/meshaudit checks every model; fxwrite welds and splits).
  (19:18) "I want to get my mod released within the next 2 weeks so please work as quickly as you can without making any mistakes or losing quality". (19:22) the armour textures refined up close (cloth weave, leather grain, brushed iron); "I also want to change doom
  callers abilities for light and heavy attack on the class sword weapon"; "I want to go through EVERYTHING in my mod no stone unturned so every single aspect of it is 4k 60fps visuals textures models and magic as well as quality consistency and audio effects."
  (22:10) the Echo Altar's idle motes **removed** ("bouncing, blurry green wisps"); the carvings of its base and all its floating stones **pulse green while cursed, blue once freed**. (22:11) "a few examples of an idle animation for the cursed and freed echo alter as well as freeing
  and discovery animations" - previews for his picks. (22:12) the way on: build a whole section, then send its previews **and the decisions he needs to make** together, finalise it, then the next section; ask, never assume.
- **The altar, the perks, the Doomcaller's sword, the weapons (Dec 24, 00:05, his picks from the clips and list):** the altar (tools/altaropts.py) - cursed idle **C, Restless** "but make the lightning strike slower"; freed idle **B, Light rolls
  outward**; discovery **C, Called down by lightning**; freeing **C, The stones break the curse** (the game must match the clips). The perk crush "looks like a good start but it needs to be more polished". The 8 perks **as listed** - general:
  Troll's Hide (+50 health), Stormrunner (15% faster), Quick Revive, Gilded Tongue (+15% essence); Alchemist: poisons last 120 s not 60, acid attacks 25% wider, a debuffed zombie that dies passes its debuffs on, killing a debuffed one heals 3%;
  Battle-mage: every 3rd spell free, spell kills explode, magicka 40% faster, 15% chance a spell casts twice; Necromancer: one more summon, summons hit 25% harder, summons explode as they die, Soul Rip heals double and gives magicka;
  Doomcaller: shouts hit 25% harder, shouts recharge 25% faster, sword hits heal 5%, kills stagger the dead within 4 m. His sword: light **B, Grasping Dead** (a shadow hand comes up and holds the struck one 1.5 s), heavy **C, Black Tide**
  (a low wave of black smoke knocks down everything 8 m ahead) - in Afterimage's and Long Cut's places. The weapon remake **A: the same designs**, rebuilt at the Doomcaller sword's quality. The Alchemist Set **kept, approved**.
  (00:09) "I also want better sound effects for the echo alter and rune crush animations and make the echo alter tranistions between aniamtions are as smooth and seamless as possible." - new ElevenLabs sounds for every altar moment and
  the crush; one altar state always melts into the next (never a jump in place, turn, light, colour or sound).
  (Dec 24, 01:05, his picks from the previews) "the echo alter cursed idle animation is way to slow and it doesnt match the rest of the animations" - to be remade quicker and livelier; the rune crush **approved** ("Its perfect"); the 20 rune
  stones **approved** ("Perfect"): "these new runes should be in the UI and echo alter UI which I also want to remake to better match my mods theme"; Grasping Dead and Black Tide **approved** (the game must match the clips). The crush holds
  **that perk's own stone**; Grasping Dead: the normal sword hit plus the 1.5 s hold, bosses only slowed; Black Tide: half a zombie's health, 5 s cooldown. **Testing:** "you can instal whenver you need but dont test in game until everything
  is complete. then you can go through the entire mod one last time before release."
  (Dec 24, 01:42) the cursed idle's second round **kept** ("Keep looks great"); the altar's stone menu **kept** ("keep looks amazing"), and **all** the other screens to match it (class picker, Codex, the perk row). "I also want the alchemist
  sickle to have different abilites based on the magic spell coated on it" - the six coats' abilities to be picked by him from a list. "I want to remake the trials for the echo alter with 8 total and each alter needs 3 then the boss to free
  the echo alter" - three a city built; which 8 (and how each is remade) his to pick. His playtest: the sound cut out to a constant high tone (found: a loop whose owner had no body yet was restarted every frame; src/Audio.cpp Room, MayLoop),
  and The Wraiths could never be finished (six killed, two counted; now counted in TickWraiths). (01:54) a sheet for moving to Claude Code was made (HANDOFF.md); (02:29) "scratch the claude code transfer its all good please continue with the mod".
  Then the class picker, the companion/survival cards and the Codex in the same stone (src/HudAltar.inl StoneCard, StoneRim, StoneTag; previews tools/uitest/run.sh pick0-3, setup00-11, book<b>_<section>) - **waiting on his Keep**; the Codex's
  words brought up to date with the game (portals, three trials, the main quest's five steps, the Battle-mage Set, the Tablet's 15 from its own sheet), and a page whose text fits is shown whole.
  (Dec 24, 02:52-03:02) "Get as much done as possible to finalize all of my classes and every aspect of them so when I wake up I can watch all the previews for everything on each class and finalize them. From weapon models to visual effects and weapon look
  visuals." and "Can you also make a shout casting animation for the doomcaller classes abilities?" - made in the night, **all waiting on his Keep, nothing of it in the game**: the class weapons and wonders remade from clean 4K views of
  the same designs (references/remake; tools/sculpt.py the shared sculptor, remake.py each weapon, remakelook.py the approved tier looks and the reels) and two real shout casts (tools/shoutcast.py: The Call - Creeping Dark, Black Wings,
  Raven Storm; The Raising - Nightfall, Maw, Shadow Twin; written as Skyrim animation files by its `hkx`).
  By the morning (Dec 24): all seven remade from the same designs - Herbalist's Sickle, Catalyst Wand (its cage modelled whole in brass, tools/catcage.py, clean glass, the six poisons filling it), Carian Wand (new shaft and bell;
  the crystal and claws he approved kept), Spectral Javelin, Necromancer's Scythe, Bonelord's Greatblade, Dragon Slayer (straight clean blade, brushed steel). Each one's game file is build/remake/<key>/game.nif - never installed until his Keep.
  (Dec 24, 10:51) "Great work." All seven remade class weapons and wonders **Keep** (the game must match the reels). The two shout casts **change**: "The doomcaller casting animations for the shouts should be a custom shouting animation instead of a
  hand cast" - a real shout with the body, chest, neck and mouth, no hand gesture. The class picker, setup cards and Codex in the altar's stone **Keep**. The 8 trials: "I'm cool with those" - Hold the Light, Purge the Rot, Defend the Altar, Shoot
  the Totems, Blood Moon, Spirit Ravens, The Marked One, Carry the Souls (The Wraiths, Capture the Stones, Altar's Challenge and Echo Shards cut), three a city, then the boss. The sickle's abilities per poison: "Looks great use those" - in the
  Acid Ball's and Acid Shockwave's places while that poison is on the blade, same tiers and cooldowns (light / heavy): Bleed **Blood Crescent** (an 8 m line) / **Open Veins** (everything bleeding within 8 m bursts for half its health); Weakness
  **Blight Flies** (jump to 2 more) / **Rot Cloud** (5 m, 5 s, those inside take crits); Fire Oil **Oil Splash** (an 8 m burning line, 4 s) / **Ring of Fire** (5 m, 5 s); Drain **Leech Lash** (the target and 2 more) / **Blood Feast** (6 m,
  heals 5% each); Paralysis **Stinger** (freezes one 2 s) / **Lockdown** (5 m, 2 s, bosses only slowed); Frenzy **Mad Spore** (3 fight each other 5 s) / **Riot** (6 m, 6 s, then they explode). The Echo Shard as the lore shards' inventory
  model: "is cool with me". "Don't forget to get done Alduin's bane, the tablet weapons and dragon priest weapons" - remade next, the same way.
  (Dec 24, 14:30) From the clips and the picture: the sickle's twelve poison abilities "all approved very good work" (the game must match the clips; installed Dec 24). The two shouts: "make it more of a yell quick shout animation instead of a
  stream of black smoke, also give it sound effects". Alduin's Bane: "the blade part looks good but the hilt and handle need some work there are smeared textures and the skull needs to look like a dragon skull also its a 2 hand weapon so make the
  handle a little longer so it can fit 2 hands. Make sure on all the weapons models anything that looks like a skull, mask or face doesn't look distorted." (every face: its paint laid straight, its relief even on both halves; every thick
  part's sides in plain metal or bone of its own, never the picture drawn down.) The last weapons are built by tools/remakemore.py from the clean 4K views (references/remake/views); the image service refused seven of the sheets, so eleven
  weapons are built from his own upscaled pictures instead.
  (Dec 24, 16:42) the yells: "Shout animations and sounds look amazing but make the sound rings more realistic instead of just shooting rings from the players mouth" - no rings: a torn blast front of air that only bends what
  is behind it, whitening for an instant where it is squeezed, dust jumping off the ground under it. (17:02) "Amazing work I approve all those models in the video you sent" - Alduin's Bane (Skyrim's dragon skull, two-hand grip) and
  the remade Tablet and Dragon Priest weapons **approved** (the game must match the reel).
  (17:06) "Can you make sure all of the weapons in my mod are built for how they are intended? For example the Acura's fallen star and Hargravens fetish both are throwable weapons so they need throwing animations for first and
  third person same goes for the throwing animation for the spectral spear and so on for the rest of the weapons. Last I played Alduin's banes abilities were perfect" - every weapon checked for how it is held, swung or thrown;
  the Bane's abilities are left exactly as they are.
  Built and installed (Dec 24, ~17:45; not seen in game, by his rule): real throwing animations made on Skyrim's own skeletons (tools/throwcast.py -> src/ThrowAnims.h, src/Gun.cpp PoseClip), first and third person, either hand - the
  Spectral Javelin spun to an overhand hold, thrown, and caught as it comes home; Azura's Fallen Star over the shoulder, end over end; the Fetish slung sidearm, spinning flat - from the reel **waiting on his Keep**. Every other
  weapon checked against how it is swung: the Nightcaller, Bonereaper and Wyrmtooth still swung as battleaxes, now the greatsword's way (his Dec 16 pick); the Mistblade was a dagger's length, now a sword's. The Bane untouched. The
  yells' new sound wave (no rings) previewed, waiting on his Keep, then into the game.
  (Dec 24, 18:00) From the reels: the catch "I really like"; the javelin "looks like it's throwing the weapon with the bottom facing forward instead of the blade going first" - the blade now leads from the first moment, the hand turning
  round the shaft; the Star and the Fetish "spin faster to match the throw speed and make them rotate vertically so it's not spinning at an angle" - end over end, upright, a turn every 3 m. The yell's new wave **"New shout look is
  perfect!"** - built into the game on Skyrim's own refraction (tools/yellfx.py, src/DoomFx.inl DoomYell). Both installed (Dec 24, ~18:22; not seen in game, by his rule); the throws' second reel **waiting on his Keep**. He allowed deleting the
  staged un_tmp copies and the old blendlook frames: done, but the 18 with no exact match on his PC were kept.
  (Dec 24, 20:46) "The 3 throws look good" - the Spectral Javelin's, Azura's Fallen Star's and the Hagraven's Fetish's throws **Keep** (the game must match the reel). "you can do spells and ability and I'd like to go over spell casting
  animations too": every spell's and ability's hurt area measured against its models and brought to the size drawn (notes/areas_dec24.md); the casting animations - his picks to come.
- **Six requirements only; a complete overhaul (Dec 24, 21:36, his words and picks):** "I want to try to cut it down to only SKSE64, Address Library For SKSE plugins, Experience, Inventory Interface Information Injector, Open Animation
  Replacer, and Skyrim SE. EVERYTHING else we should make ourselves even better than the mods we are currently using and have even more features. I want my mod to be the best Zombies mod for Skyrim of all time a complete overhaul experience.
  I'd say we're about 50% done currently for single player release." The enemies: "can you send me previews of enemy models and movement/attack animations? I think if your results are high enough quality we could make even better enemies than we
  currently have for all the night enemies, bosses, and elites" - previews first. "Definitely fix all of the old visuals in my mod including our own movement." "remove all the mods from my pc that aren't being used currently into a delete
  folder in my downloads so my game only has the required mods. Since we're going to change the current required mods remove and delete the mod as we replace it." "Remove the old weapon models and outdated assets like the bows and flasks from
  a long time ago. We can make a new archer class last once everything else is done so pin this for later" (**pinned: the archer class, last of all**). Casting animations: **our own, first and third person**, "even smoother and dynamic than
  before" - **one style per class**, their feel "a mix of A,B,C, & D so there's diversity" (fast and punchy, heavy and powerful, smooth and flowing, different by class). The 11 old Tablet and Dragon Priest heavies and Bone Burst **remade**:
  "Yes everything needs to meet the new standard for all assets in my mod."

  (Dec 24, 23:40, his picks from the Risen's first clip) "The risen dead should look and feel just like bo3 zombies with similar movement and attacks as well as different variations of the normal enemies. Make sure the fingers are not
  bend backwards and the animations of the models need to be much more refined and realistic." Wounds **B & C, diversified** (some torn skin and old blood, some heavy gore). The common dead **about 6 different Risen** (farmer, guard, woman,
  miner, noble, old Nord warrior) plus **special ones like BO3's**: a fire zombie "that walks slow and explodes on death". **Cutting the dead apart:** "model dismembering like in the Witcher 3 Remastered where on a killing blow the sword cuts
  through the enemy model in the direction the blade took ... add it for every weapon in my mod including spells so weapons feel like they do damage to the physical enemy" (this brings dismembering back, done properly; Dec 8's removal was of the
  old effect). **Our own cloth movement** for capes, robes and any hanging cloth (FSMP goes once ours exists). **SkyUI stays** a requirement (seven in all). Next: a new run of the Risen with these changes.
  (Dec 24, 23:58) ElevenLabs is out of credits until about Jan 21: his pick **D** - every new enemy's pictures made here by me, and he judges the first new person before the rest are made. No credits bought.
- **The Risen's looks kept; movement remade from real people (Dec 25, 02:33):** "the zombie models and dismembering looks good but the zombies movement/attacks animations need more refining." - the four looks and the cutting **kept**. When a
  body comes apart: "make it a 50% chance and 80% chance with heavy weapons" on a killing blow; **each weapon and spell its own way** (blades cut, maces crush, frost shatters, lightning bursts, acid melts). Next specials: **an exploding gas zombie**
  and **an armored brute**, "and come up with the rest of the whole roster of normal enemies special enemies, elites, bosses and so on" - drafted in notes/enemy_roster.md, waiting on his marks. The movement rebuilt on recorded human movement
  (tools/mocap.py, enemymocap.py, enemymoves.py; 100STYLE, CC BY 4.0 - its credit must ship with the mod - and Carnegie Mellon's free library), bent into the dead's posture, feet planted.
  (Dec 25, 03:14) "I'm going to sleep but I'm leaving my pc on so try to get all of any remaining tasks finished and send me previews to review when I wake up." Made that night, **all waiting on his Keep, none of it in the game**: how each kind
  of kill breaks a body (crush, frost, shock, acid), the Ironbound and the Bloated One (tools/enemyspecial*.py), the village woman (tools/enemywoman.py, enemywomanreel.py - his "D": the first new person), our casting animations
  (tools/casting.py, heromocap.py), our own cloth on the four sets (src/ClothSim.h; in the plugin as src/ClothWear.cpp + ClothSets.h from tools/clothsets.py, asleep while FSMP is installed, not seen in game), and the eleven old Tablet and Dragon
  Priest heavies with the Bone Burst remade (tools/heavies.py, heaviesreel.py: same idea, damage and reach). The art nothing uses any more taken out (tools/unused.py, notes/unused_assets.txt): 1.8 GB from the mod's files, 1.46 GB of it moved
  on his PC to Data\_to_delete\unused_dec25.
  (Dec 25, 09:48) "I love the killing effect and dismembering effects I do think we should keep the current mod for our enemies just so we don't have to do as much work because new enemies with animations would take a long time. So use the
  enemies from the couple mods we have them setup with and add the dismembering and death effects to all the enemies in my mod. For the casting animations these need a lot of work so they're smooth and the hands movement make sense with
  the cast." and "Make the spell casting like a AAA game highly polished and satisfying" - our own enemies **stopped** (the Risen, the Ironbound, the Bloated One, the woman and the rest of the roster; their files kept, nothing of them in the
  game), so the creature mods stay required; the cutting and the crush / frost / lightning / acid deaths go on every enemy we raise (src/Sever.cpp: any skinned mesh shared out at the blow, 50%, 80% with heavy weapons; Gameplay setting
  "Dismemberment"); the casts remade from nothing (tools/castmove.py: each spell its own gesture, keyed by hand and sprung; tools/castscenes.py) - previews **waiting on his Keep**.
  (Dec 25, 11:11) "make sure the players wrists and hands aren't being bent in strange or broken ways the players arms wrist and hand movements should be smooth" - every cast's wrist held inside a real one's reach (castmove.py BEND, LEAN,
  ROLL). (11:34) "The heavy attacks remade are perfect and approved" - the ten Tablet and Dragon Priest heavies in the reel and the Bone Burst **approved** (Voice of the Mountain was not in it); the game must match the reel (heavy_attacks_remade.mp4, tools/heaviesreel.py). The Mace of
  the Bound keeps his Nov 29 gate.

## Dec 25, 2026, from noon
- (12:06 PM) "can I turn this chat into a claude code? can you make ALL of the context story and EVERYTHING in my mod so the transfer doesnt miss any details and show outdated information": the rules cut to `CLAUDE.md`, this history kept word for word here, `HANDOFF.md` written new, `docs/MOD_BIBLE.md` made from the game's own data, the old papers moved to `docs/history/`, the backup on his PC made again (the Dec 24 one was missing its piece 07).
- The heavies approved at 11:34 AM were ten and the Bone Burst, not eleven: Voice of the Mountain was never in the reel. Asked: the approved yell blast, or something new.
- (1:34 PM) From the clips: "Casting looks good but the wand movement needs some refinement it looks like the wand doesn't move with the players hand when looking around or holding the cast" - nine casts (the six spells, Overcharge, the summon, the poison on the blade) **approved**, the game must match the clips; the **wand to be redone**: fixed in the hand, the hand itself does the pointing. "Yes the cloth physics are perfect" - our own cloth on the four sets **approved**, FSMP goes. "The yell blast is good" - the **yell blast** for Voice of the Mountain's heavy.
- (1:35 PM) "Before building add these to the Claude code transfer so we can work on there from now on": nothing of these was built in the old chat; the work goes on in Claude Code from `HANDOFF.md` section 2.
- (6:23 PM) His answers to the 15 questions on the eggs, bosses, hall and Pillar (https://claude.ai/artifact/KezZkc7wtqLfqc5Fnbfg36): "1. A 2. A, C, D 3. A for the bosses im not sure specifically but I know I want it to feel like bo3 zombies and skyrim combined. 4. A 5. A 6. A 7. A 8. A 9. A 10. C 11. A 12. A 13. A. 14. A 15. A". That is:
  **Eggs:** all twenty steps kept, the wonder builds itself over the altar a part per step (1A); the Soul Harvest's souls carried to a bone urn before they fade, the Heat as six cold braziers each lit by its own shout's kills, a wound in the Temper costs ten kills instead of all (2 A C D; the Binding stays as it is); the half-built wonder turns to point at the next piece, the hint stays in the Whispers tab (3A).
  **Bosses** (all to feel like "bo3 zombies and skyrim combined"): each Dragon Priest one big move from the weapon he drops (4A: Vahlok hammer slam and chains that hold; Nahkriin mist, strikes from behind; Volsung a long blade of wind; Zahkriisos a ridge of ice along the ground; Otar lightning three times on a marked spot; Rahgot cuts his own dead to heal; Krosis a wail that slows; Hevnoraak seals a ring round you; Vokun the light goes out, only his scythe glows; Morokei arcane orbs that circle then fly out one by one); each night boss its own opening, signature move and death (5A); the dragons fight like their words (6A: Slenvahrin heals by eating the dead near him, Tiidrah slows a wide ring, Vonahlok raises again those just killed); the Echo of Alduin in three parts, Flesh, Time, Undo, then the shout to be broken with the seven stones' light before he finishes the word (7A); the egg bosses keep their rule and gain one thing at half health (8A: the Colossus throws his ribs, the Ghost splits in two and one is real, the Matriarch poisons the ground in the colour she drank, Thorgar throws away his shield and fights faster).
  **High Hrothgar:** a shrine of its own for each wonder (9A), the wonder shown as itself, not greyed, its shrine lit one part per quest step (10C); a skippable three-second moment the first time one is taken (11A). **Pillar of Time:** cracked and asleep until the Echo falls, then its pieces lift and turn round a core of light (12A); Begin Again also lets you choose a curse that pays more Essence (13A); it keeps your best Endless night carved in the stone (14A). **The five small faults:** fix all (15A). Every new look is previewed first.
- (6:24 PM) His Keeps, in the project chat: "1. looks great I approve. 2. approved. 3. approved and I also want the dragon glider to be refined as well for its looks and hyper realistic movement animations through the air. 4. the cloak looks fantastic just make sure in game it has real physics over any armor the player has on or no armor it just needs to look real and high quality. 5. I like it approved."
  The numbers: 1 the wand cast (wand_dec25.mp4), 2 Voice of the Mountain's two blasts at a true 5 m and 12 m with the area hurt cut to match, 3 the Dragon Harness's card showing the harness itself, 4 the Dragonborn Cloak with ember edges and the mended clasp, 5 the carved books and the torn altar pages. **New:** the dragon glider's look and its movement through the air refined (preview first); the cloak real cloth in the game over any armour or none.
- (Dec 25, 7:35 PM) Noah, in the project chat: "I want the cloak to be a subtle magic aura that produces light and doesn't look distracting or risk clipping through armor or models. I think I want to stop mudding Skyrim and use everything we've made for my mod to use it for its own game but im not sure how we should host it on UE5 or Source Engine so really make this into the game I want without fighthing skyrims animations but I want to keep the same theme and assets from what weve made we would just have to reamke the story, title and anything related to skyrim."
  So: the cloth cloak is replaced by a subtle aura of light (preview first). He is thinking of a game of its own; the engine and plan are worked out in another thread. Until he decides, work that carries over comes first: looks, movement, previews. Skyrim's own meshes and textures (its dragon, draugr, armour) can't go into a game of its own.
