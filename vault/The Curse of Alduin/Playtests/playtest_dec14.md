# Noah's playtest, Dec 14 2026 (01:33) - every note, in his words where it matters

Status key: [ ] to do · [~] built, waiting for his test · [x] he confirmed · [?] waiting on his answer
Rules for this round: he playtests from now on (don't open his game); I build and install while the game is closed.

## A. Echo Altar UI
- [~] A1. Class cards out of date - "the necromancer class still says summoner when choosing a path". Update every class card.
      Built (3cd4c9c): Necromancer/Battle-mage on the class cards, the altar, the sets, every line.
- [~] A2. Bottom-right cursed essence: show the ONE animated emblem from the in-game HUD (now: many emblems sliding inside a box -
      Built (3cd4c9c): one frame of the 11x10 emblem at a time.
      the flipbook sheet shown whole instead of one frame at a time).
- [~] A3. Item logos don't match their items (the Herbalist's Sickle shows a flame emblem): each item gets its own emblem (the sickle a
      Built (3cd4c9c): tools/altaremblems.py: a sickle, scythe, greatsword, wand, javelin, sword, robe, skull and a glyph per spell element, centred in the circle.
      sickle), centred in its circle.
- [~] A4. The circle touches the item's name - leave a small gap.
      Built (3cd4c9c): the name starts 0.7 units clear of the circle.
- [~] A5. Perk, Trial, Armory and Kit tab descriptions are hard to read - make them readable.
      Built (3cd4c9c): descriptions larger, near-white, with a dark edge; perk cards three lines.
- [~] A6. Tab icons don't match: Your Kit and Armory are coloured, the rest aren't - one consistent style.
      Built (3cd4c9c): every tab its carved glyph in one tint.
- [~] A7. Your Kit tab, an owned perk: "Your brews" at the bottom of its box is cut off.
      Built (3cd4c9c): "Your brews" beside its icons, the row taller.
- [~] A8. "Collect Starting Kit" button under the class-change button in Your Kit. After picking a class the UI goes straight to
      Built (3cd4c9c): "Collect Starting Kit" is the first row under the class row; the altar opens on Your Kit after a class is picked.
      Your Kit. New players collect their starting kit there.
- [~] A9. Collecting the kit does NOT auto-equip it (auto-equip may be what's causing invisible weapons).
      Built (3cd4c9c): collecting puts things in the pack, never equips (and nothing is auto-claimed on a load).
- [~] A10. (controller only: both moving the selection and scrolling the list too fast) Class change after the test kit's 50k essence made menu scrolling/selection in the spell and inventory menus far too fast.

## B. Other UI
- [~] B1. The Curse of Alduin book: update it with the latest changes and lore.
- [~] B2. Night countdown: move it right under the compass (now in front of the crosshair).
      Built (3cd4c9c): just under the compass, smaller.
- [~] B3. Pause menu Stats tab: remove "your skills: the ring (Circle/B, or Tab - Skills".
      Built (3cd4c9c): the line removed.
- [~] B4. Quest UI, Curse of Alduin tab: remove "Survive Night 2 - it falls at dusk"; show only the main objectives (free every
      Built (3cd4c9c): the night line removed; "Free every city's Echo Altar" stays.
      city's Echo Altar from the curse, etc.).
- [~] B5. Boss health: remove the bar at the top of the screen; keep only the one over the boss's head.
      Built (3cd4c9c): the top bar off.
- [~] B6. Debuff icons show on boss health bars too.
      Built (3cd4c9c): the boss gets an over-head bar like the others, with its debuff icons.
- [~] B7. Every item description updated for every tier (weapons, spells, items).
- [~] B8. Every item that deals a debuff says what it does and how long it lasts.
- [~] B9. Each weapon tier changes its inventory 3D model and the small icon next to its name.

## C. Weapons and moves
- [~] C1. Sickle sheath/draw: sheathing teleports it back into the hand in third person; the sheath animation has the hand grab the
      blade and put it at the side. Wanted: mace attack animations, one-handed sword sheath/draw animations (if possible).
- [~] C2. Third person, sprinting with a weapon in the right hand: the left arm plays the unarmed run (looks fine with the weapon in
      the left hand).
- [~] C3. Carian Wand: remove its idle hum while held.
      Built (3cd4c9c): the Carian Wand's cast effect made silent (hum, cast loop, carrier) - please confirm the hum is gone.
- [~] C4. Carian Wand: damage lands only ~10% of the time - make it consistent.
- [~] C5. Carian Wand: too little damage (Tier III beam took ~5 s to kill a night-1 zombie).
- [~] C6. Carian Wand Tier III beam has no sound.
- [~] C7. Every beam ability needs sound and more damage.
- [~] C8. Every beam: where it joins the weapon/hand it drifts off when you move the stick - it must stay attached.
- [~] C9. Catalyst Wand: more damage.
- [~] C10. Balance all weapons, spells and abilities so damage is consistent and fun. The Dragonslayer sword hits hardest today and
      is "perfect - no changes".
- [~] C11. Spectral Javelin impact: a very light-blue spectral burst (now a cluster of random effects).
- [~] C12. Spectral Javelin: the hand faces the wrong way while just holding it (the hand doesn't change between holding and the
      charged throw hold).
- [ ] C13. Dragonslayer sword: no changes.

## D. Spells
- [~] D1. Every class spell gets a 3D model that fits what it does (as Ancestor's Wrath is an animated 3D fireball).
- [~] D2. Battle-mage spell inventory models are far too big.
- [~] D3. Fireball sits at the wrist, not the palm - every spell's hand visual centred in the palm.
- [~] D4. Void Rift: hand effect light blue, and its closing explosion light blue (now red).
- [ ] D5. Spellsword needs the most work - later (its own round).

## E. Progression
- [~] E1. Bring back XP and skill XP for every weapon and spell of ours.
- [~] E2. Each one levels the right skill (the Necromancer's scythe levelled One-Handed - it's two-handed).

## F. Bugs
- [~] F1. After dying and respawning the wrists went invisible again. Also: first autosave 10 s after choosing a class.
      Built (3cd4c9c): the class's save now 10 s after picking (the wrists: to watch on your next respawn).
- [ ] F2. PS5 controller: left trigger at any time sends the camera straight up and down very fast - left hand unusable
      (first reported Dec 9).
- [~] F3. Boss corpses open the loot window - hide it as for normal enemies.
      Built (3cd4c9c): the boss and Dragon Priest corpses can't be searched.
- [~] F4. Crash: Settings, "townsfolk disappearing" unticked, then talking to an NPC.
- [~] F5. NPCs repeat the same few lines over and over.

  Built (batch 3): A10 - a pad button's let-go and a stick back to the middle always reach Skyrim (the altar's menu and ours had eaten
  them, so Skyrim's own repeat ran on); C3 - the Carian Wand's held hum (our own idle loop) silenced too; C4 - blasts measure to the body
  (feet to head), not the feet, so a pebble on the chest lands every time; C5 - Carian pebbles x1.45, Storm x1.25, Arcane Ray x2.5;
  C6/C7 - every held beam its own loop (Arcane Ray, Catalyst, Sunbeam, Chain Lightning); C9 - Catalyst beam x2; C10 - difficulty: Adept
  1.0, 10% a step (the dead's health and blows 0.8-1.3), your damage the same on all; C11 - one pale-blue spectral burst; D4 - Void Rift
  hand, bolt and implosion on the ice-blue ramp; F4 - Crash Logger named Gerdur's path in Skyrim's path manager: townsfolk sent home at
  dusk no longer go through a load door by our hand (they step out of sight there, back at dawn).
  Still open: C8 (beams drifting off the hand), D2 (spell menu models), F2 (PS5 trigger), F5 (repeated lines) - see the questions.

  Built (batch 4): B1 - the Survivor's Guide (classes, tiers without Ascends, the six-spell Armory, every debuff and its time, the four
  wonders) and the class guides (the Necromancer's Path, the Battle-mage's six, each wonder as it is now); B7/B8 - the spells' cards say
  what each leaves and for how long, the Carian Wand's card current, the Catalyst Wand and the Bonelord's Greatblade given cards; C8 -
  what leaves a first-person hand turned and moved on by your look's change since the hands were posed (beams, wand tips, spells); C12 -
  the javelin held: its hand rolled palm toward you, as in the charged hold.
  Still open: C1 (sickle sheath - asked), C2 (sprint left arm), D1/D2 (3D spell models), D3 (palm centring), B9 (tier icons), F5.

## H. His answers (Dec 14)
- D1 3D spell model: **Inventory preview** (the model shown when the spell is highlighted in the magic menu).
- E1/E2 skill XP: **Skyrim's own by type** (two-handed -> Two-Handed, one-handed -> One-Handed, the javelin -> Archery, wands and
  spells -> their magic school).
- C10 balance: "Make the middle difficulty feel closest to bo3 zombies and for difficulty below the middle would decrease the
  difficulty by 10% each tier and plus 10% for the harder." (He played on Master and it was too hard.) his pick: **Adept** feels like BO3 (Expert +10%,
  Master +20%, Legendary +30%; Apprentice -10%, Novice -20%).
- B9 tier icons: **Both** - a coloured ring per tier (Base grey, Tier I green, Tier II blue, Legendary gold) and pips (none, 1, 2, 3).

## I. His notes, Dec 14 02:29
- [~] I1. Emblems "a lot higher quality with color instead of black and white"; "some of the shapes don't attach properly" (from emb.png).
- [~] I2. Tab icons in colour too.
- [~] I3. Debuffs: fire 4 s, Shadowflame 4 s, Weakened 5 s, Death Mark 10 s, frost slow 10 s.
- [~] I4. XP and skill XP: "Since there's a lot of zombies in the night, that needs to be low."
  Built (batch 2): the emblems repainted in colour (tools/altaremblems.py: each part its own gradient, a bevel and a dark outline, drawn at
  1024 px, every piece joined - the sickle's blade off its grip, the scythe's off its shaft, the wind's curls one stroke); the tabs use six
  new painted cells (shield, crossed swords, voice, hourglass, word, spiral), dimmed when not chosen; fire burns 4 s (every fire burn),
  Shadowflame 4 s with its own violet coin over the bar, Weakened 5 s, Death Mark 10 s, every frost slow 10 s (Ice Lance, Frost Salts, the
  Catalyst beam); XP from the dead a tenth kept, Skyrim's own skill use in a night 15% kept, and each kill of ours gives a little skill XP
  to its skill by type (two-handed weapons now level Two-Handed, the javelin Archery, wands and spells their school).

## G. Asked for now
- [x] G1. A list of every debuff: what it does and how long it lasts (sent Dec 14).

## J. His picks, Dec 14 (12:30)
- C1 sickle: **Sword swings + sheath** - built (batch 5): a one-handed sword again (its swings, draw and hip sheath, the Iron Sword's
  sounds); the hand fix no longer pulls it into the hand while a draw or sheathe is under way.
- D1/D2 spell models: **Our own per spell** - "make them hyper realistic and take form of what the spell does with animations and 4k
  textures and no large orbs or poorly done models". To build: one model for each of the 12 class spells (Alchemist's six, Battle-mage's
  six), each shaped as what it does.
- B9 tier looks: **Ring + pips icon**, **3D model shows tier look**, **Name shows the tier** (e.g. Carian Wand II).
- C2 sprint: the left arm **swings like fists** (the unarmed run) with a weapon in the right hand only.
  Built (batch 6): D1/D2 - the twelve class spells each their own Magic-menu model, shaped as what it does (tools/classspellmodels.py;
  looked at in tools/jobpreview.py before install): Fireball a comet of fire, Ice Lance a faceted spear of ice, Chain Lightning bolts
  leaping between three points, Arcane Missiles three seeking streaks, Sunbeam a shaft of light and its pool, Void Rift an upright
  light-blue tear; Nightshade jets of poison off three berries, Fire Salts burning crystals, Frost Salts crystals in a low mist, Void Salts
  crystals arcing, Deathbell a spore cloud, Vampire Dust motes spiralling into a drop - about 15 units across (the old orbs' glow ran 60).
  B9 - each tiered weapon's inventory icon in a ring with a pip per tier, tinted Base grey / I green / II blue / Legendary gold (a tier
  keyword laid in game, COA_Tier0-3); names already carry the tier (I, II, III); the 3D preview wears the tier's look as held (to confirm).
- D1 spell models, his look at the previews (12:55): "the wrong direction". His picks: **Like Skyrim's Fire Bolt** (one compact, solid,
  animated object of the element turning in place); what was off - too flat/thin, too abstract, not realistic enough, too busy;
  references **I'll make ElevenLabs pictures** (a prompt per spell; I build each 99% from his picture). The batch-6 models stay in game only
  until his pictures come.
- D1 spell models, round 2 built (Dec 14, 15:19): his twelve ElevenLabs pictures (I ran them, his "I approve all of them they look
  fantastic"; references/spells/) made into the models - tools/spellrefmodels.py: the picture cut to its object on a 2K sheet of 16
  frames gently alive (fire and sun shimmering, void/poison/spores/missiles turning, lightning flickering, crystals and blood glinting),
  laid on one relief of itself (pushed out where full, seen from both sides), 12 units tall. The batch-6 models and their textures
  (cs_bolt, cs_motes, cs_sporetile) moved out.
- F5 his pick (15:32): "just make them ignore the night enemies so they aren't in combat" - built: through a night every NPC who isn't
  against you, yours or the dead is unaggressive and helps nobody (its own values back from its record at dawn); any already fighting the
  dead lets go (Director TickCalm).
- C2 his answers: left hand **empty**, wanted **Like the weapon arm** - built: sprinting in third person, one-handed weapon right, left
  empty: the left arm takes the right arm's pose mirrored (Gun PoseSprintArm). D3 his answers: first and third person, "make sure all of
  them are good" - built: each hand's magic node set every frame on the middle of the palm (0.4 wrist, 0.6 knuckles; Gun PoseMagicNodes),
  so every spell's hand art and cast sit in the palm.


## K. His second playtest (Dec 14, 17:45) - "a lot of the fixes ... aren't actually fixed, and in fact, it's worse"
He asks for a full audit of every item in this file, each one checked as actually fixed (not only built).
- [ ] K1. Javelin held: the hand glitches all over the place, with after-images (from C12's idle roll - PoseJavIdle). Hand placement still
      broken both holding and charging the throw.
- [ ] K2. Javelin: a 50 m cap on its flight; at 50 m it returns to the hand by itself.
- [ ] K3. Spell effects still not in the palm (D3 - PoseMagicNodes did not do it).
- [ ] K4. Coloured icons for the inventory AND the spell inventory for all modded items (B9 / I1 not seen in the inventory).
- [ ] K5. Bonelord's Greatblade: the detail needs depth (it reads as a flat sword); the hilt skull looks distorted, hard to make out.
- [ ] K6. Update the whole test kit to the mod's current state (no old items).
- [ ] K7. Delete all his old saves.
- [ ] K8. Tablet of Mysteries: the revealed weapon sits too far in front of the tablet - it should be just above the tablet's face.
- [ ] K9. (offered) ElevenLabs pictures for the inventory, spell and Echo Altar icons, as high quality as the 3D models.
- [ ] K10. Alduin's Bane: polish and update - new moves, new look, new model.
- [ ] K11. Sickle invisible in the hand when equipped, shows after 2-3 swings; every weapon and equippable item of the mod must show when
      equipped and go when not.
- [ ] K12. The Tablet of Mysteries weapon's usage bar stays above the health bar when the weapon isn't held - it must go.
- [ ] K13. (A10 not fixed) D-pad scrolling far too fast on the PS5 controller in any spell or inventory menu.
- [ ] K14. (F2 not fixed) Left trigger still spins the camera - only when the right stick is idle; if he is already looking around, no
      spin.

### Audit, Dec 14 evening (I played it with the real buttons; builds ee9a85c to 511a4f6)
- K1 half done: in first person the charged javelin is now held in view, gripped, pointing ahead (seen). Third person still wrong (the arm
  goes up in front and the point faces back - that raised sleeve was the "after-image") - dev `javflip` in 511a4f6 to test the fix next.
  The idle roll (PoseJavIdle) is off.
- K2 built (50 m, then home to the hand), not yet thrown that far in game.
- K3 SEEN FIXED: the hand art cupped in front of the palm in first and third person (set in game with `magoff`, now the default).
- K4 / K9 not started: plan in the status message (icon sheets).
- K5 built: deeper ribs, a rounder guard skull, and its bone no longer chrome-shiny (it read as silver in game). To check.
- K6 SEEN FIXED: the kit forgets the retired Destruction/Alchemist ladders; the Magic menu shows only the current spells.
- K7 done: all saves but the newest deleted.
- K8 built (the reveal 34 units out, not 40+), not seen.
- K10 waiting: 4 ElevenLabs concepts made for his pick.
- K11 FOUND: the sickle's model sat on the axe's sheath node (WeaponAxe) while it now swings as a sword - every draw left it at the hip.
  The sheath fixed (WeaponSword) and any weapon of ours found on a sheath while drawn is put in the hand in 0.5 s.
- K12 SEEN FIXED: no usage bar while another weapon is held.
- K13/K14 need his controller: keys arriving with pad use are now logged and ignored for the mode switch; mouse look dropped in controller mode.
- Found: his 17:23 crash was in Scaleform under our HUD's 30 path sets a frame (cut to a tenth); his 16:40 crash came right after spell
  carriers were deleted from outside (they now end their own flight).

### Dec 14, late (build 995e5ba, installed)
- Tablet pool = his 11 (Gravebell, Riverstone, Wyrmtooth, Rimewick, Eclipse, Bonereaper, Voice of the Mountain, Soulrender, Mace of the
  Bound, Giant's Toe Club, Ward-Shield). Four he kept are not in the game yet and need building as new weapons: Dwemer Piston Lance,
  Whisper Edge, Azura's Fallen Star, Hagraven's Fetish (board #21, 25, 31, 36).
- A light swing that hits nothing still lets its power out (Voice of the Mountain's gust, Gravebell's toll on every 5th, Riverstone's
  split stone, Giant's Toe Club's thump); debuffs, freezes, bleeds, brands and souls only on a struck enemy. Class weapons and wonders
  already fire on the swing. Dragon Priest weapons: their lights are all debuffs (shackle, blind...) - to check their heavies.
- Trial seals: any blow in reach, or any cast, shot or throw aimed within 1.6 m of the seal from up to 30 m (javelin included).
- Not yet: the fast inventory scroll after the test kit (needs his controller log); javelin third person (dev javflip to try).



Back to [[Home]] · [[To-Do]]
