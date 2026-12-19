# DECIDED Dec 19 (his picks) - see CLAUDE.md 'The main story egg'; the acts below were NOT wanted

# The Curse of Alduin - main story Easter egg (proposal, Dec 19, for his picks)

Nothing here is decided. It layers BO3-style hidden steps onto the spine the mod already has:
nine Echo Altars freed -> four wonders -> the three dragons (SLEN, TIID, VO) -> the Echo of Alduin on the
Throat of the World -> High Hrothgar becomes the Hall of the Awakened.
Every step stays optional: players who never find a secret still finish the mod the normal way; the
secrets unlock the "true" ending, lore and rewards.

## The story beneath it (what the secrets slowly reveal)
When the ancient Tongues read the Elder Scroll and cast Alduin forward in time, he was not wholly sent.
A sliver of him - his Echo - stayed behind, buried in the stone of the old dragon cult's altars. It cannot
eat souls by day; at night it calls the dead up out of the ground to harvest them for it. Every soul a
zombie takes feeds the Echo until it is strong enough to wake its three Words (SLEN, TIID, VO) as dragons
and pull itself back into the world. The Dragonborn's return (Helgen) is what woke it.
The voice behind the curse, and the one figure who watches you, are the mysteries the player pieces together.

## Act I - The First Night (after Helgen / "Unbound")
- The Ember Tally: on the very first cursed night the tally marks on the HUD flicker one mark backwards
  for a moment - the first clue something is counting with you.
- Helgen's keep: at night, a cursed stone sits where Hadvar/Ralof's escape tunnel opens. Touch it: a line of
  text ("It woke when you did.") and the first rune of a 9-rune word.
- The Watcher appears for the first time, far off on a ridge, during the first night you survive.

## Act II - The Voice (Bleak Falls Barrow, the Dragonstone, the Greybeards)
- The Dragonstone's back shows, only at night, a constellation of nine stars - the nine Echo Altars' cities.
  Freeing them in the order the stars are numbered (not the order you find them) lights a hidden 10th star.
- Word Walls whisper: at night, each Word Wall you learn from also shows a cursed glyph. Three of them (Bleak
  Falls, Ustengrav, Korvanjund) spell SLEN, TIID, VO - the dragons' names - before the player ever meets them.
- High Hrothgar: Arngeir's room has a hidden cursed tablet that only reads when you return after freeing
  three altars ("You are not the first to hear it").

## Act III - Elder Knowledge (Sky Haven, Alduin's Wall, Blackreach, the Time-Wound)
- Alduin's Wall gains cursed glyphs at night: the order of the four wonders' quests, and the colour order
  for the final step (shown again nowhere else).
- Blackreach: the Tower of Mzark's orrery, after the lexicon, can be set a second way at night - it projects
  the true shape of the curse (a dragon made of the nine altar cities).
- The Time-Wound: reading the Elder Scroll at night shows a second vision - the Tongues reading, and a shard of
  Alduin's shadow sinking into the cult's stone. The Watcher is in that vision.

## Act IV - The Echo (Dragonreach, Skuldafn, Sovngarde, the Throat of the World)
- Trapping Odahviing: if every altar is free, Odahviing speaks one extra line - he fears "the Echo, not the
  Eater".
- Skuldafn: the portal guarded by the dragon priest also shows the three Words; the dragons SLEN, TIID, VO wake
  only after this.
- Sovngarde: after the vanilla Alduin fight, in the Hall of Valor's mist, Tsun hands over nothing - but the
  mist hides one last Echo Altar. Touching it with all the secrets done sends you back for the true ending:
  the Echo of Alduin fight on the Throat of the World changes into a BO3-style multi-phase boss
  ("Alduin's Echo", phases at 75/50/25% using the wonders, Alduin's Bane to finish).

## BO3 layers running through all acts
- The Watcher: a cloaked figure (BO3's Shadowman in Skyrim form) seen at the edge of the night after each
  milestone; never fights, taunts in text, vanishes when approached. Final reveal of who he is.
- Secret song: three hidden cursed objects across Skyrim; all three play "The Shadow of Alduin" over the night.
- Shootables: tiny glowing glyphs on landmarks (Throat of the World, Dragonsreach's trap, Helgen's tower, the
  Sky Haven bridge, the Skuldafn portal); all hit = a special night with a unique reward.
- The number: one number (BO3's 115) appearing everywhere - tally, loading hints, book pages - the code for the
  final step.
- Cursed Memory Stones: short text logs (or voiced, ElevenLabs) found in main-quest dungeons, each a piece of
  the Tongues' and the Watcher's story; collect all for a lore page in Dear Diary.
- Helgen's bell: ring it at night for a secret horde with a unique reward.

## Rewards to choose from
Lore pages, a cosmetic (the Watcher's cloak), Alduin's Bane variant look, a "Nightmare" night mode,
a perk point / power, the true ending cutscene and title.

## DECIDED Dec 19 (~11:00) - looks and mechanics
- Helgen's bell: **New picture** (prompt in notes/main_egg_prompts.md). Dials: **Dial picture, altar runes** (one dial
  picture, four dials; the nine city symbols from the altar's rune stones). Lore shards: **the trial's echo shard**,
  smaller, as an item. Song objects: **Cursed skulls** (three).
- Simon-says: **Stones light, you strike** (the six floating stones flash an order, hit them in it with any weapon
  or spell); wrong: **Restart that round** (a fizzle, try again at once). Solving it reveals that city's symbol.
- Dials: **Random per save, hinted** (each playthrough draws 4 of the 9 city symbols; the altar's Whispers tab hints).
- Helgen's bell: **Survive + elite at end** (2 minutes, then a red-beam elite must die).
- Soul fill: **The 7 altar stones** appear on the Throat of the World and fill in turn; **30** souls.
- Shootable glyphs: **5, visible only at night** (Throat of the World, Dragonsreach trap, Helgen tower, Sky Haven
  bridge, Skuldafn portal).
- Secret song: **Nordic metal** (heavy guitars, throat choir, war drums - ElevenLabs music, made by me).
- His pictures (10:47): references/mainegg/helgen_bell.png, symbol_dial.png, cursed_skull.png. Effects: the bell
  **Runes glow green, Faint mist at its foot**; the dials **All four set = beam** (a thin beam from each dial toward
  the Throat of the World); the skulls **Faint violet eyes, Whisper when near** (within 10 m).
- The three models **approved** (Dec 19, 11:36: "Good work those are approved") - tools/viewhull.py -> viewbake.py -> mainegg.py,
  CurseOfAlduin\mainegg\helgen_bell.nif, symbol_dial.nif, cursed_skull.nif. Next: the main quest's mechanics in game.
- Looks (Dec 19, ~12:10, his picks): the 9 city symbols **New ElevenLabs sheet** (prompt sent: 3x3 grid of carved rune discs); the
  glyphs **a city symbol, glowing green** (fine motes, shatters into sparks when hit); the Simon-says flash **each stone its own note**;
  the soul fill's souls **green wisp**; the dials' beams **freed-altar blue**. The Pillar of Time **locked until the Echo falls**; the 12
  lore shards **I write, he approves**; Simon-says uses **the six pillar stones** (the heart lights when won). Flow confirmed ("Yes, build it").
- (12:08-12:20) His nine city symbols: references/mainegg/city_symbols.png (3x3: fehu, uruz, thurisaz / ansuz, gebo, raido /
  hagalaz, algiz, othala). The 5th glyph **Western Watchtower** (in Skuldafn's place - unreachable after the main quest); the bell
  **Floating, cursed** (~2 m up, bobbing like the rot-seal); the dials **Strike to turn** (any weapon or spell, one step a hit).
