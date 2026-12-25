(Statuses brought up to date Dec 25, 1:30 PM.)

# His playtest, Dec 23 (~18:22-18:46, build 2218a7a) - his words, item by item

| # | His words | Status |
|---|---|---|
| 1 | "seeing just random visual glitches in the distance whenever I'm looking around, and it's like a green and purple" | open |
| 2 | "I see the summon portals floating randomly" | fixed in code (the swirl, tunnel and stones were left behind by every load), to check in game |
| 3 | "the alchemist class sickle, whenever I'm holding it, there's like a billion green laser beams" | **fixed**, seen in his game: Sickle_glow had 65,535+ vertices, cut off and drawn with no texture coordinates |
| 4 | "There's also no text in the Echo Altar's Whisper tab. It's literally just the images" | built: each whisper's words under its title, to check in game |
| 5 | "update all of the perks ... only be 8 to choose from. Five being the max a player can have ... 4 class specific perks and 4 general perks" | done Dec 24, installed, not seen in game |
| 6 | "Instead of BO3 having like you drinking a bottle, when a player buys a perk, they should have the perk rune in their hand and then crush it in their hand and then magic coming from the hand and into the player, like absorbing a dragon's soul" | done Dec 24 (approved), installed, not seen in game |
| 7 | "go through all the weapons again in my mod as soon as we're finished with all the armor" | done Dec 24 with 11 |
| 8 | "go over all of the Easter eggs, boss fights, the High Hrothgar room with our wonders, and the Pillar of Time" | **open** - next big section |
| 9 | "I want to go over my entire mod with this new model" | running: see HANDOFF.md section 4 |
| 10 | (found in his log, 18:32) the game went down as his save loaded after a fall | reproduced; Skyrim's own encounter zone 0000001E is written over - being traced |
| 11 | (19:14) "new higher quality weapon models and visual effects for all of the weapons in my mod except for the doomcaller class" | done Dec 24 (approved, all weapons), installed, not seen in game |
| 12 | (19:14) "all the items weapons spells and armor in my mod have descriptions in their inventory card" | open |
| 13 | (19:14) "the 3D model above the card should be the perfect size so it's centered with the card and not too small to see" | open |
| 14 | (19:18) "I want to get my mod released within the next 2 weeks so please work as quickly as you can without making any mistakes or losing quality" | target: Jan 6, 2027 |
| 15 | (19:22) "the armor texture quality looks blurry up close can you please refine the textures" | open |
| 16 | (19:22) "change doom callers abilities for light and heavy attack on the class sword weapon" | done Dec 24: Grasping Dead, Black Tide, installed, not seen in game |
| 17 | (19:22) "the carian wand doesn't cast properly and doesn't shoot anything when holding down the attack" | he was a Doomcaller: the wand answers only a Battle-mage, and the line saying so is switched off; to fix |
| 18 | (19:22) "go through EVERYTHING in my mod no stone unturned so every single aspect of it is 4k 60fps visuals textures models and magic as well as quality consistency and audio effects" | the release pass |
| 19 | (19:23) "the echo alter doesn't glow green on the stones cracks and runic symbols on the floating stones" | built Dec 24 with the new altar, not seen in game |

## Dec 23, 22:10-22:12 (his words)
- "I noticed the Echo Alter has these bouncing, blurry green wisps at the bottom of it. Can you remove that? And just make the runic colors that are green, so the engravings in all of the floating stones and the altar's base should be pulsing green. And then when it's freed, it'll be pulsing blue. I also want you to test the Echo Alter freeing animation and discovery animation to make sure all of that is looking good." - BUILT: the idle motes gone (cursed and freed), the carvings' paint plain grey so the light's own colour shows, the pulse three times as deep. In-game test of discovery and freeing: waits for his PC.
- "if you can come up with a few examples of an idle animation for the cursed and freed echo alter as well as freeing and discovery animations that would be cool." - previews, his picks.
- "Don't use my PC right now. I'm going to game for a bit. So I want you to just continue to build everything and fully polish my mod. No stone left unturned. No mistakes. And if you have any questions on how things should be, please ask me. Don't assume anything. And when everything is built, send me the previews and the decisions I need to make so you can finalize that section of the mod, and then we'll move on to the next."
- Checked in game before he took the PC back: the Carian Wand's ray seen from tip to aim (PASS), its card no longer hangs the game (PASS), Alduin's Bane / Catalyst / Dragon Slayer cards (PASS). The Piston Lance, Eclipse, Rimewick, Riverstone had no first-person model, which the item menu shows a weapon by: fixed in Tablet::AdoptLooks (not yet seen). The models' place over the card: now through Skyrim's own setting (not yet seen).
- Seen: one start of the game died silently while the save loaded (no crash log), the next was fine - to watch.
