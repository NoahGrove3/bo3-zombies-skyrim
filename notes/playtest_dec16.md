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
