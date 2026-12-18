# Noah's playtest, Dec 16 (16:18 - 18:04) - every note, with its status

[x] built and installed (f203dff, then build 2f7b672 - every [b] item installed Dec 16 evening), [b] built and installed this round, [ ] to do, [?] asked

## 16:18
- [x] Necromancer weapon showed the Tier 3 look in the inventory preview (class weapons now Base unlit .. Legendary full, in hand, put away and in the inventory model)
- [b] Right stick inspect moves the model off screen instead of rotating - all modded weapons (InvModelTouch never ran under Dear Diary's menus; now it does, particle/emitter bounds taken off the menu copy)
- [x] Spectral Wolves hand green -> dark violet, all six
- [x] Summon shot a projectile with a red explosion -> the dark blast removed
- [x] Spectral Wolves ran away and roamed -> own AI + follow package
- [x] D-pad fast scroll in the inventory after the test kit -> d-pad held to one pace in item menus (cause not found)
- [x] Crosshair hidden while navigating menus
- [x] Scythe Tier 3 look until drawn; Base no eye/rune glow, Tier 1 eyes+runes, Tier 2 + wisps, Tier 3 full - all class weapons
- [b] Tier dots on the item card under the name (his inventory is Dear Diary's: drawn on its card now - weapons, class armour, spells)
- [b] Summons: no line and A prompt - name and health over their heads (bars built; the prompt hidden for teammates in d5309aa)
- [x] Max summons 4
- [x] Crash: summon chasing a deleted zombie -> purge waits on combat targets + 2 s
- [x] Ghost Warrior a bandit mage -> real ghost templates

## 17:34 - 17:50
- [b] Quit to main menu opened the Load page -> the main menu starts on its front page each time it opens
- [b] Summon names singular (Spectral Wolf)
- [b] Echo Altar textures blurry -> 4K (tools/echoaltar4k.py) - preview approved ("Approve, put in game")
- [b] Heart stone: runes engraved, pulsing dark blue over 4 s; cracks glow slightly; its own 4K sheet (re-laid UVs) - approved
- [b] Necromancer spells showed as Destruction -> Conjuration
- [b] Line with the A still over summons (Bone Colossus) -> prompt hidden for teammates
- [b] Tier indicators on cards for weapons, armour, spells
- [b] Prompt shows on dead enemies ("Search / Zombie / Empty") -> none on empty bodies
- [b] Invisible in third person with any weapon of the mod, until unequipped (his answer): a weapon particle system whose bound goes wild (NaN / far past the hand) is taken off and logged - suspected cause, confirm in his next log
- [b] Scythes use the greatsword moveset
- [b] Inventory 3D models go invisible after ~2 s - "everything from my mod": the menu copy's particle systems taken off (their bounds), as for the hand

## 18:04
- [b] Bonelord's Greatblade: textures strange (normal map rippling at full strength, high shine - calmed to a third, shine halved, tools/calmnormals.py); [b] blade edge: his pick "Yes, rebuild with sharp edges" - the blade's two faces ground to a keen edge 1.6 units in (tools/edgegrind.py, its effects kept)
- [b] Bonelords: one from the greatblade and one from the spell at once
- [b] Spectral Javelin: impact a real frost-blue burst sized to the blast; the way home cuts every one of the dead it passes (once each); [ ] grip and throw: his picks "Wind-up looks stiff, Throw has no follow-through, Wrist bends wrong" - next
- [b] Catalyst Wand: handle 1.25x longer and thicker (tools/modelconv/handlegrow); a burst of its brews where the beam lands, 5 a second; the wand's turn to the aim eased (jitter); [b] the beam's lag - his pick "make the visuals of it give that lag effect so we get best of both worlds": Skyrim's beam still pours (co-op, the hurt) but hidden on your screen, our braid drawn trailing the aim
- [b] Alduin's Bane: textures calmed as the greatblade's; light a wave of ember flown by us (fx/ember_cleave.nif); heavy the Dragonborn's Fire Breath (VoiceFireBreath3)
- [b] The freeze at the end: the Catalyst beam's ticks started element sounds on everyone it held for minutes - Skyrim's audio wedged (the ringing), then the menu's click waited on it forever. Every sound of ours now keeps to a budget (8 a quarter second, 40 in 2 s)

## While he tests (Dec 16, 19:07-20:30, build e252c80 - INSTALLED, game closed)
His picks: all four - Easter eggs + Hrothgar, Spellsword polish, old leftover bugs, kit/icons/workshop.
- [b] The four wonder Easter eggs rethemed (sheets/eggs.json): Necromancer (Ghost Pride -> Bonelord's Greatblade, its risen undead do the
      killing), Battle-mage (Eye of Magnus -> Spectral Javelin), Alchemist (Elixir of Aetherius -> Catalyst Wand, played with its six spells:
      wrapped dead, braziers, the Matriarch hear Nightshade/Fire Salts/Frost Salts/Void Salts/Deathbell/Vampire Dust), Spellsword (Slayer's
      Oath -> Dragon Slayer, a touch ready in the other hand). Hints "Text only": the altar's Whispers tab back, a card shows its words;
      walking up to a freed altar shows its whisper as a lore card. Found: the first freed altar's voice line called g_say.back() on an
      empty queue since Felldir's removal (a crash waiting) - fixed.
- [b] High Hrothgar's hall: the Catalyst Wand floats in the Flask Lock Pistol's place (at its own size), the greyed Bane its 4K model.
- [b] Spellsword: a touch beside any blade lays its element along the blade (tools/imbuefx.py, imbue_<el>.nif, both views; the Rapier keeps
      its own); a flare and the touch's sound as it takes; imbued hits burst bigger on heavies with the element's sound; palm strikes roll out
      as a wave with a burst on each struck; the Rapier's Spellthrust / Spell Pillar / Spell Aegis lay the six touches.
- [b] Tester's Kit: no Ascend tiers (Base, I, II, Legendary), today's class names and kits, the Magic tabs Necromancer / Battle-mage /
      Alchemist / Spellsword with only the live spells.
- [ ] Coloured inventory/Magic icons from each item's art - not built: needs one in-game look first (Dear Diary's icons are tinted glyphs).
- Leftover bugs audited: every Dec 14 K item is built; K2 (javelin 50 m), K8 (Tablet reveal height), K13/K14 (controller) wait on his test.
- Workshop updated (Dec 13-16 builds, picks, wonders, what to test) and published.

## The Easter eggs remade, the wind (Dec 16, 20:01-20:45, build b587e02 - INSTALLED, game closed)
His picks: the Greatblade **The Ossuary**, the Dragon Slayer **The Forging**, the Javelin and the Catalyst Wand **BO3 build steps**
(Rebuild the Spear, Craft the Wand - approved as written); "playable at any freed altar once 6 are free, 1 text hint to start, a hint once a
step is completed"; Gale Touch **Build it as previewed**.
- [b] sheets/eggs.json: the four quests, five steps each (see CLAUDE.md for the steps). New counts in src/Eggs.cpp: `marked` (only the
      Death-Marked on the bone-ground), `souls` (Soul Rip - ClassMoves SoulRip calls Eggs::OnSoulRip), `ring` (a spell kill while you stand
      on the glowing ring), `heat` (5 imbued blade kills of each of the six touches), `temper` (40 blade kills, a wound starts it over). The
      Old Bone Colossus is Mihail's mihailbonecolossus (sheets/enemies.json eg_colossus).
- [b] Any freed altar: a step not yet begun follows you to the freed altar you're at; no signs to find, no city riddles. A lore card
      with the opening and the first step's hint once six are free; one with what was done and the next hint after each step.
- [b] Gale Touch: the palm strike flies our gust (fx/gale_gust.nif) forward its reach, streaks trailing, dust off the ground; the hand art
      fx/gale_hand.nif (air and motes round the palm) in place of Skyrim's frost hand; imbued gale hits kick dust, no wind card.

## The Echo Altar trials redesigned (Dec 16, 21:00-22:30, build d851a55 - INSTALLED, game closed)
His picks: a pool of **12**, **4 drawn at each altar**, **no repeats till all used**, **retry 30 s after a failure**, **all at night**,
the seals gone - **the Dragon Priest after the fourth**. The twelve (src/CurseTrials.inl; counts per difficulty in sheets/curse.json):
- [b] Hold the Light - kills inside the floating ring of runes fill it (tools/runering.py, preview build/trialfx/runering_preview.mp4 sent
      for his Keep / change).
- [b] Purge the Rot (3-5 rot-seals 9-28 m out, the dead crawl out of each; 5-8 blows each) - Defend the Altar (60-120 s, the dead sent
      for the stone by their own pathing, 2 %/s per zombie at it) - Capture the Stones (three runestones 7-19 m out, 15-30 s each, drains
      when you step away) - Shoot the Totems (6 skulls on roofs/ledges found by a ray down) - Blood Moon (Blood Fog's red sky, 2.2x the
      dead, small heals taken back) - Spirit Ravens (6-10, tools/ravenfx.py, wings beating) - The Wraiths (2-4 elites, healed whole outside
      the light) - The Marked One (an elite at 1.5x speed running 50-65 m out, 55-90 s) - The Altar's Challenge (steel only / magic only /
      untouched, 15-35 kills) - Carry the Souls (55% of kills drop a soul, carry up to 5, a wound drops them) - Echo Shards (35% drop a
      shard, 10 s, it blinks the last 3).
- My calls (his to overrule): the rot-seal is the old Priest's seal model; the totems Skyrim's dragon skull at 0.28 with the violet soul
      glow; the runestones the altar's own rune rock at 3.5x; the Marked One carries that rock over its head; the shards the Carian crystal.
- The journal names the four by order ("the altar's first trial"); the altar's menu and the line under the compass name each one.
- Co-op: each city's draw is its own global (cursedraw_<town>) - the party's sync of it still to check on the co-op test.
- Sent for his look: build/trialfx/runering_preview.mp4 (Hold the Light's ring) and build/palmpreview_touches.mp4 (the five touch
      palm strikes beside the wind - tools/palmpreview.py) - the touches are built only once he picks.
- notes/requirements.md: the requirements list from his load order (three questions in it).
- To test: Tester's Kit > "The twelve trials (the pool)" takes any one up in the city you stand in, at night.
- (22:39) Hold the Light's rune ring: "The ring looks great" - approved. The rot-seal, totem, runestone, Marked One's stone, Echo Shard and
      spirit raven looks wait on his ElevenLabs references (prompts given; the current ones are placeholders).
- (22:52) His ElevenLabs references in (references/eleven2/): the Spellsword's six touches, five of the Necromancer's six (necro_ghost not
      yet), rot_seal, trial_totem, trial_runestone, trial_markedstone, trial_echoshard, spirit_raven. "If you can make the 3D in game version
      look just as good as the reference I will be very happy. Please dont make any mistakes". Next: prompts for the rest (egg pieces etc.).

## Echo Altar remade - INSTALLED (Dec 17, ~02:00, build f24a48c, game closed)
- His seven stones from his pictures: the floating centre stone (smaller, bobbing, turning) and six rune stones over the columns.
- Cursed: runes and cracks dark green, faint flicker, fine green motes low round the platform. Freed: deep blue breathing over 4 s.
- The freeing (9.5 s): green embers lift off the runes, the blue climbs from the platform to the stones, blue motes stream from the six
  stones into the heart, a burst of fine sparks and a ring of sparkles over the ground at 3.25 s; the stones spin up ~30x and ease back.
- Gone (his "None - all new"): the six stones' lightning, the green explosion, the golden rune circle, the old motes, and the wayshrine
  light beam over a freed altar (not in the approved preview - tell me if you want the beam back).
- Compass orb and map icons: dark green cursed, deep blue freed.
- To test: an altar before freeing (green), free one (the 9.5 s freeing), a freed altar later (blue idle), the compass and the map.

## Echo Altar discovery - INSTALLED (Dec 17, ~13:15, build aa43b4c)
His approved preview built in (tools/altardiscoverpreview.py timings, src/AltarSync.h). To test on a new character (Riverwood's altar):
- [ ] Walk within 10 m: the platform pushes up out of the ground (dust off its rim, a ring of dust as it lands), then the six pillars one by one.
- [ ] The seven stones lift off the platform one by one, glowing green with a green spark trail, flaring as each locks in; the heart last.
- [ ] Sounds: the rise rumble, then the stones' discovery sound; the cursed hum fades in after; its green glow pulses with the hum.
- [ ] Freeing: the new freeing sound (no old charge / nuke / toll), the flare on its hit; then the freed loop, the blue breathing with it.
- [ ] Riverwood's Embry is no longer taken away on a new character (no red burst by the inn).


Back to [[Home]] · [[To-Do]]
