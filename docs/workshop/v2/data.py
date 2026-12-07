"""The permanent workshop's data (Noah, 2026-11-26 night: "completely redesign the Curse of Alduin workshop so it has everything
we need with a much stronger foundation ... use the workshop, test it in game, completed").

Everything the workshop shows is kept here and written to data.json by `python3 docs/workshop/v2/data.py`; the page itself never
holds a list of its own. Every feature of the mod is one row in SYSTEMS, with its status on the lifecycle Noah chose:

    idea -> building -> ready (in a build installed on his PC, waiting for his test) -> passed / failed -> done

His marks (pass / fail + note / skip, or a whole category passed at once) are saved in the workshop's own database; at each build
they are folded back here: a pass becomes done, a fail goes back to building with his note.
"""
import json, pathlib, subprocess

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent.parent

INSTALLED = {'sha': '5c40f43', 'date': '2026-11-30', 'label': 'Every spell model real 3D; the touch spells\' flame out of the orb; the Tab signs centred; the sweet roll\'s icing dollop; the spider egg sharp at 4K; Hermaeus Mora\'s own tentacles out of the Grasp of Apocrypha',
            'extra': 'With Skyrim\'s own 4K materials and the giant\'s club built from your install (kept by the installer)'}

# ------------------------------------------------------------------------------------------------ the systems (categories)
SYSTEMS = [   # (Noah, Nov 28: "organize the testing by category so the tests at the top are as close to the start of the game like the menu tests
    # would be first then following the other tests") in the order you meet them: the menu, the load, the HUD, then a night
    ('start', 'Before you start', 'Set up for a full test: the right build on your PC, the Tester\'s Kit, the settings that switch new things on.'),
    ('menu', 'Main menu, settings and controls', 'The first screen: the menu, Load, Settings and Keybinds, the party page; the keyboard, mouse and controller.'),
    ('loading', 'Loading and new game', 'Loading screens, the new-character flow.'),
    ('hud', 'HUD and menus', 'Everything drawn on screen in play and every menu of ours.'),
    ('movement', 'Movement', 'Sprint, slide, jump, the glider and the dragon ride: how it feels to move.'),
    ('altars', 'Echo Altars and trials', 'Freeing each city: the four trials and the priest.'),
    ('classes', 'Class weapons', 'The four classes\' weapons, their tiers and abilities.'),
    ('armour', 'Armour sets', 'The four class sets and their tiers.'),
    ('combat', 'Combat feel', 'Hits, deaths, bodies and ash, weapon sounds: what every blow feels like.'),
    ('spells', 'Class spells', 'The spells each class learns at the altar.'),
    ('flasks', 'Flasks', 'The Alchemist\'s six flasks.'),
    ('summons', 'Summons and thralls', 'What fights for you: conjurations, raised dead, the Soulcaller\'s pride.'),
    ('nights', 'Nights and the dead', 'Rounds, enemies, bosses, special nights, essence.'),
    ('tablet', 'Tablet of Mysteries', 'The gamble: donated weapons with limited uses.'),
    ('relics', 'Dragon Priest relics', 'The ten priests\' weapons, one per freed city.'),
    ('wonders', 'Wonders and secrets', 'The four wonders, the hidden quests and Alduin\'s Bane.'),
    ('dragons', 'Dragons', 'Dragon bosses and the three word-dragons.'),
    ('felldir', 'Felldir\'s voice', 'The altar\'s voice, its Talk and whispers.'),
    ('world', 'World and mod stack', 'Grass, light, the mods we run with, performance.'),
    ('stability', 'Stability', 'Crashes and anything that stops a night.'),
]

# ------------------------------------------------------------------------------------------------ every feature
# F(id, system, title, status, what, how=..., look=..., note=..., since=...)
FEATURES = []
def F(i, s, t, st, what, how='', look='', note='', since=''):
    FEATURES.append(dict(id=i, sys=s, t=t, st=st, what=what, how=how, look=look, note=note, since=since))

B = 'f922230'   # (the build installed now: the menu without prompts, Load's choose-then-load, the party page, carved tallies, on top of 168adac)
B0 = '168adac'   # (the one before it)

# ---- movement
F('mv_sprint', 'movement', 'Sprint winds up', 'done', 'The sprint builds over 180 ms to 440 and widens the view 7 degrees.', since='286a000')
F('mv_slide', 'movement', 'Slide from a sprint', 'ready', 'Crouch while sprinting (any time in it, the omni-sprint too): you slide, the view tilts, and a jump out of it keeps the speed. Fixed: Skyrim took the crouch key first, so the sprint had ended and you were sneaking before we heard it - no slide, and the sneak it left stood you up still sneaking. Now how you were a moment before the press is what counts.',
  how='Sprint for two or three seconds, then crouch. Then slide again and jump while sliding. Stand still and crouch once, then stand.',
  look='A slide every time from a sprint; after it you stand up and the sneak eye goes away. Crouching from a stand still sneaks normally.',
  note='Last test (3938d82): "now it wont slide at all and my sneak eye pops up while im standing".', since='f88dc6b')
F('mv_omni', 'movement', 'Sprint in any direction', 'done', 'Sprint sideways and backwards too, in first and third person (your pick: "Third person too").',
  how='Hold sprint and move sideways and back, in first person, then in third person.', look='Full sprint speed in every direction, both views.', since='3938d82')
F('mv_swing', 'movement', 'Quicker light swings', 'done', 'Light attacks 1.2x as fast; no early swing cancel (your pick: "the speed is enough").', since='286a000')

# ---- combat feel
F('cb_hitpause', 'combat', 'No hit pause', 'done', 'The hit pause is gone everywhere: ours was already 0, Precision\'s own pause is now off in its MCM settings.',
  how='Light and heavy hits on the dead with a sword and a greatsword.', look='No pause and no camera shake on any hit.', note='You asked: "remove the hit pause".', since='3938d82')
F('cb_soul', 'combat', 'No soul torn out', 'done', 'Shadow, spirit and arcane kills no longer tear the soul out (removed as you asked).',
  how='Kill the dead with the Shadowflame Scythe and the Soulcaller.', look='No white beam rising from the bodies.', since='3938d82')
F('cb_ash', 'combat', 'Ash piles gone after 5 s', 'done', 'Fire kills burn to ash; the ash pile and the body are cleared 5 s later.',
  how='Kill the dead with fire (a fire spell, the Fire Flask).', look='They burn to a pile of ash that disappears after about 5 seconds.', since='3938d82')
F('cb_sounds', 'combat', 'Every weapon its own sounds', 'done', 'Draw, swing, heavy and hit sounds per weapon, all at 20%.', since='15cfd57')
F('cb_ragdoll', 'combat', 'Bodies fly half as far', 'done', 'Heavy hits throw bodies at half strength; Alduin\'s Bane as before.', since='76167f7')
F('cb_marks', 'combat', 'No hit markers', 'done', 'No crosshair marks; the night\'s last kill in slow motion.', since='5865977')
F('cb_hitfeel', 'combat', 'Hit feel options', 'done', 'Removed as you asked ("Remove this").')

# ---- class weapons
F('cw_onemodel', 'classes', 'One model per class weapon', 'building', 'Your picks: the Dragon Priest scythe (Alchemist), the Ebony quarterstaff (Summoner), the Daedric wand (Destruction, changed from the Glass wand in your final picks), the Daedric rapier (Spellsword) - in the game; next, our own models from Skyrim\'s meshes.')
F('cw_tierlooks', 'classes', 'Tier looks: one look, stronger each tier', 'building', 'Your picks saved for all four. Now made in 3D on the model itself (its own surface glowing, particles born on it, a volume of light round each part) - never flat or an outline at any angle; the game gets the same from 4K baked textures with a 2K option.')
F('nov27_models', 'classes', 'One model per class weapon, in game', 'ready', 'The Dragon Priest scythe, the Daedric wand (your final pick), the Ebony quarterstaff and the Daedric rapier at every tier; your looks faint at Tier I and stronger each tier. (The wand\'s Tier I in Sorcery, your pick, comes with the looks build.)',
  how='Tester\'s Kit: each class weapon at Tier I, then III, then Legendary.', look='The same model every tier, the wand now the Daedric one; its glow faint at I, full at III, brightest at Legendary.', since='f88dc6b')
F('nov27_tablet', 'tablet', 'Tablet lineup and rarity', 'ready', 'Only your seven kept weapons roll (the seven cut ones never come up). Rare 60%, Epic 30%, Legendary 10% (Legendary from night 8); the glow blue, purple or gold; a Legendary win rings the bell.',
  how='Roll the Tablet several times (Tester\'s Kit: tablet roll).', look='Stormtalons, Rimewick and Eclipse come up purple, the rest blue; no Bloodmoon, Bonereaper, Riverstone, Silver Scythe, Talons, Wandering Star or Wyrmtooth.', since='3edd0b7')
F('nov27_firestorm', 'spells', 'Fire Storm replaces Immolate', 'ready', 'Destruction\'s Tier III fire spell is Skyrim\'s Fire Storm: a ring of flame bursting out round you.',
  how='Altar: Destruction\'s fire ladder at Tier III; cast it among the dead.', look='Fire Storm in the list where Immolate was; flames burst out all round you.', since='3edd0b7')
F('nov27_fixes', 'classes', 'Your fixes: javelin, auto-switch, class change', 'ready', 'The javelin is held and put away like a staff (over the shoulder, onto your back; the press only throws). Class weapons are no longer taken off and on when put away (the switching you saw). Changing class costs 20,000.',
  how='Draw and put away the javelin; carry two class weapons and put one away; change class at an altar.', look='The javelin goes onto your back with a matching animation; the weapon you held stays the one you hold; the altar asks 20,000.', since='3edd0b7')
F('nov27_small', 'hud', 'Gold class cards, menu music, Slay the Undead', 'ready', 'The class cards\' words in Ember Tally gold (the screen as it was); the main menu plays Skyrim\'s main theme; the first trial is Slay the Undead.',
  how='Start the game; open the class choice at an altar; look at a city\'s trials.', look='Dragonborn at the menu; gold names and words on the class cards; "Slay the Undead" first.', since='3edd0b7')
F('ui_coop', 'hud', 'Co-op UI', 'idea', 'The party list, a friend down and lifting them, you down, names over the party, the scoreboard, a shared trial, joins and falls - in the workshop to approve.')
F('ui_fades', 'hud', 'Every box fades in and out', 'idea', 'A soft gradient fade in and out on every pop-up box (your note); drawn by our HUD, so it goes in with the new direction.')
F('ui_scale', 'hud', 'The UI fits any screen', 'idea', 'Sizes follow the screen\'s height, places the corners: 2560x1600, 1920x1080, 2560x1440 and 3440x1440 all previewed. Loading screens fill the screen on any shape.')
F('ui_menus', 'hud', 'Inventory, Magic and Tab menus ours', 'idea', 'Recoloured (Untarnished UI\'s layout in our colours) or remade (our own pages): pick one of each in the workshop.')
F('tb_rarity', 'tablet', 'Rarity: Rare, Epic, Legendary', 'idea', 'Each Tablet weapon is Rare (blue), Epic (purple) or Legendary (gold) by strength; rarer ones roll less often (60/30/10 to start, yours to set). Uses rebalanced once the lineup is final.')
F('tb_roll', 'tablet', 'A new roll for the Tablet', 'idea', 'Four rolls to pick from in the workshop: The Reel, Pillar of Light, The Wheel, Soul Storm - each ending in the rarity\'s colour.')
F('cw_ownmodels', 'classes', 'Our own models from Skyrim\'s meshes', 'idea', 'Each class weapon (and later the Tablet\'s) built from Skyrim, Dawnguard and Dragonborn parts: no mod needed for it.')
F('cw_abilities', 'classes', 'Each class\'s own moves', 'done', 'In the game since 7eb037f: see the four tests below.', since='f88dc6b')
F('mv_summoner', 'classes', 'Summoner: Radiant Strike, Pillar of Dawn, Ancestor\'s Guard', 'ready', 'Light: each strike of the quarterstaff flares with sunlight that sears the dead and staggers them for a moment. Heavy: a pillar of sunlight falls where you strike. Special: every 20 kills, a ghost of light rises from the 20th body out of a pillar of light and fights beside you for 12 s.',
  how='Summoner, the quarterstaff at any tier: light hits, heavies, then 20 kills.', look='A small sun-flare and burn on each hit; the white pillar on heavies; a see-through warrior rising out of light on the 20th kill.', since='f88dc6b')
F('mv_destruction', 'classes', 'Destruction: Glintstone Bolt, Arcane Ray, Starfall', 'ready', 'The wand is Destruction\'s own now (no spell needed in the other hand). Tap attack: a glintstone bolt from the tip that bends a little toward the nearest of the dead, at most one every 0.5 s. Hold attack: the Arcane Ray from the tip, wider and hotter the longer you hold it, draining your magicka (it stops when you run out). Every 25th bolt: Starfall, twelve great bolts raining in front of you.',
  how='Destruction, the wand: tap attack quickly several times; then hold it for a few seconds; then tap 25 bolts.', look='Bolts no faster than every half second; the violet beam from the wand\'s tip with your magicka bar dropping; twelve bolts falling ahead on the 25th.', since='f88dc6b')
F('mv_alchemist', 'classes', 'Alchemist: Reaping Arc, Shadowfire Eruption, Philosopher\'s Edge', 'ready', 'Light: a wide violet sweep through every one of the dead in front of you, setting them smouldering in shadowfire; the burn stacks with each sweep (up to three). Heavy: geysers of shadowfire burst up in a ring round you. Special: every 10th kill, your next kill bursts into Cursed Essence (+150) and shadowfire.',
  how='Alchemist, the scythe: light swings into a crowd, a heavy among them, then 10 kills and one more.', look='A wide sweep hitting several at once; eight violet bursts in a ring on the heavy; a hint on the 10th kill and a burst with an Essence count on the next.', since='f88dc6b')
F('mv_spellsword', 'classes', 'Spellsword: Spellthrust, Spell Pillar, Elemental Wake', 'ready', 'All follow the spell in your other hand. Light: each thrust that lands carries it - fire burns, frost slows, shock arcs to one more of the dead. Heavy: a pillar of your element pours down on the one ahead. Special: your kills leave a patch of the element on the ground for 4 s that hurts the dead crossing it.',
  how='Spellsword with fire, then frost, then shock in the other hand: thrusts, heavies, kills.', look='Fire burns, frost slows, lightning jumping to a second; a pillar in the element on heavies; element patches where the dead fall.', since='f88dc6b')
F('cw_ults', 'classes', 'Ultimates and the kill meter removed', 'done', 'The Tier III ultimates and their meter are gone (Tier III keeps its cards as before).',
  how='Tester\'s Kit: a class weapon at Tier III; kill 30 of the dead.', look='No meter above the perks, nothing extra on a heavy.', since='3938d82')
F('cw_card', 'classes', 'Weapon card removed', 'done', 'The held weapon\'s card bottom right is gone.', how='Draw any weapon.', look='Nothing drawn bottom right.', since='3938d82')
F('cw_ascend', 'classes', 'Ascend grows the abilities', 'done', 'Each Ascend +15% damage and +10% size.', since='650d613')
F('cw_scythes', 'classes', 'Scythes solid (not inside out)', 'done', 'All nine scythes: patches of the blades faced inward and the cut poles were open, so you saw their inside and through them. Every piece now faces out; open cuts drawn from both sides.',
  how='Tester\'s Kit: the Shadowflame Scythe at each tier, the four Tablet scythes; look at each from every side, close.',
  look='Solid from every side: no seeing the inside of the texture, no see-through.', note='"the model was inside out, so I can see the inside of the textures, and at some angles I could see through".', since='2384ca5')
F('cw_mutagen1p', 'classes', 'Flask Lock Pistol in first person', 'done', 'A first-person model of its own, set lower in the hand so your hand no longer passes through its head.',
  how='Alchemist with the Flask Lock Pistol: first person, idle and swinging.', look='Your hand on the shaft, the head well above it.', note='"my players hand clipping through the head of the staff".', since='3938d82')
F('cw_sheath', 'classes', 'Sheathing the Flask Lock Pistol', 'building', 'It must stay the Flask Lock Pistol when drawn and sheathed.', note='Failed last test (no note).')
F('cw_rapiershock', 'classes', 'Spellbound Rapier shock look', 'building', 'Part of the tier-look rebuild.', note='"The shock effect on the spellbound rapier still looks wrong".')
F('cw_radiant', 'classes', 'Radiant Quarterstaff heavy pillar', 'building', 'Part of the abilities rebuild.', note='"looks like a poorly done white line standing vertically".')

# ---- class spells
F('sp_own', 'spells', 'Class spells play their own effects', 'done', 'Each spell plays its mod\'s own impact, nothing of ours over it.', since='9b0de93')
F('sp_immolate', 'spells', 'Fire Storm replaces Immolate', 'building', 'Your pick (Decisions): Skyrim\'s Fire Storm takes Immolate\'s place in the Destruction fire spells, in the next build.', note='"I want to replace the immolate from the spell pool".')

# ---- flasks
F('fl_fire', 'flasks', 'Fire Flask bursts in flames', 'done', 'Dragonfire\'s impact and a ball-of-fire burst: flames, not a flat explosion.',
  how='Throw the Fire Flask at the ground and at a group.', look='A burst of real flames.', note='"The Fire Flask explosion should be flames".', since='3938d82')
F('fl_holy', 'flasks', 'Holy Water leaves no glow behind', 'ready', 'The golden light it casts is cut back and its motes and burst now end with the beam, so no golden hue stays after it.',
  how='Throw Holy Water at Tier III (its sunbeam), then watch the ground after the beam is gone.', look='The beam and burst, then nothing: no golden tint left on the ground or the dead.', note='Last test (3938d82): "there was a lingering hue after the beam disappears".', since='f88dc6b')
F('fl_rest', 'flasks', 'The other flasks\' bursts', 'idea', 'Frost, Shock, Acid and Voidglass rebuilt on the element kits with the rest of the effects.')

# ---- relics
F('rl_abilities', 'relics', 'Relic abilities rebuilt', 'idea', 'The ten relics\' hits and heavies redone on the element kits.', note='Vahlok\'s chains and the real-parts effects failed your last test.')
F('rl_list', 'relics', 'The ten relics and what they do', 'done', 'Keyhammer, Mistblade, Windcutter, Glacier Greatsword, Storm Blade, Sacrifice Knife, Grief Blade, Sealbreaker, Nightcaller\'s Scythe, Arcane Maul.')

F('cw_flasklook', 'flasks', 'The flasks\' swirling potions', 'ready', 'Your picks for all six: a skin of light over the potion with its swirls turning round and climbing through it, in the flask\'s colour, so the liquid moves in the glass; the element\'s wisp still curls off the cork.',
  how='Hold each flask in your hand and look at it; throw one and watch it fly.', look='The potion swirling inside the glass, in its element\'s colour; a wisp off the cork.', since='f88dc6b')
F('fl_size', 'flasks', 'Flask bursts half the size, with a ring', 'ready', 'Your pick: the Ring impact at 50%. Each flask\'s burst is half its old size, and a low ring of its element runs out along the ground to the edge of what it catches. The glass shatter and the Legendary bursts are smaller too.',
  how='Throw each flask you have at a crowd, at its tier.', look='A small burst and a ring spreading on the ground, not a screen-filling explosion.', note='"the explosion size for the flasks needs to be much less its a bit overwhelming currently".', since='f88dc6b')
F('ui_bars', 'hud', 'The bars hide when full', 'ready', 'Your health, magicka and stamina plate keeps its look, and fades out once all three have been full for two seconds (and your shout is ready); it comes back the moment any drops or you shout.',
  how='Stand still with everything full; then take a hit, cast, sprint, shout.', look='The plate fades away when full and returns the moment a bar drops.', since='f88dc6b')
F('ui_cursor', 'hud', 'The Rune Arrow cursor', 'ready', 'Your pick: a Nordic arrowhead in dark iron with a gold edge and one rune cut in it, glowing - in every menu (it replaces the cursor drawn there before).',
  how='Open the main menu, the inventory, the map and the altar with the mouse.', look='The iron arrowhead with its gold edge and a slowly glowing rune, its point exactly where you click.', since='f88dc6b')
# ---- tablet
F('tb_lineup', 'tablet', 'The Tablet lineup redone', 'building', 'Your lineup: the seven you kept and the 11 you added (Voice of the Mountain, Soulrender, Chaurus Fang, Mace of the Bound, Giant\'s Toe Club, Sweetroll of the Damned, Lil\' Atronach, Grasp of Apocrypha, Frostbite Egg Sac, Spriggan\'s Heartroot, Dragonguard Ward-Shield), by rarity, rolled with the Wheel.')
F('tb_claws', 'tablet', 'Both claws from the Tester\'s Kit', 'ready', 'The kit gives each claw\'s left-hand twin too, and equipping a claw puts its twin in your other hand.',
  how='Tester\'s Kit: the Tablet weapons; equip Stormtalons and Cinderclaws from the inventory.', look='A claw in each hand every time.', note='"The test kit was only giving me one claw".', since='3edd0b7')
F('tb_storm', 'tablet', 'Stormtalons: lightning, not ice', 'ready', 'The heavy hit\'s stun no longer coats the dead in ice: a lightning arc and a shock burst.',
  how='Stormtalons: heavy hits, and three light hits in a row.', look='Lightning on the heavy and on every 3rd hit; no ice anywhere.', since='3edd0b7')
F('tb_bonereaper', 'tablet', 'Seven Tablet weapons cut', 'building', 'Your marks: Bloodmoon, Bonereaper, Riverstone, Silver Reaping, Talons of Woe, the Wandering Star and Wyrmtooth no longer roll (since 3938d82); the 11 new ones you added take their place in the next build.')

# ---- wonders
F('wd_javhand', 'wonders', 'Javelin held palm to you', 'ready', 'The hand turned so the palm faces you while charging and throwing; the charge effect over your head removed.',
  how='Destruction wonder: hold to charge, look around, throw.', look='Palm towards you on the shaft; nothing floating above your head.', note='"hand twisted ... palm facing towards the player"; "remove the charge element".', since='3edd0b7')
F('wd_bane', 'wonders', 'Alduin\'s Bane: Ash of Helgen', 'ready', 'Your pick for its Light: each hit sets the one struck burning, a patch of embers smoulders under it, and a moment later the fire spreads to those beside it (the meteors are gone). Its Heavy is still the white tornado.',
  how='Light hits on a crowd with Alduin\'s Bane; then a heavy.', look='Fire on the one hit and embers under it, then the ones next to it catch; the heavy\'s white tornado as before.', since='f88dc6b')
F('wd_javlook', 'wonders', 'The javelin\'s look follows your other hand', 'ready', 'Your pick, Elemental Edge with Dragonfire over it, now in the element of the spell in your other hand: fire orange, frost ice-blue, shock violet-blue.',
  how='Hold the javelin with a fire spell in your other hand, then frost, then shock.', look='Its look changes colour with the spell in your other hand.', since='f88dc6b')
F('wd_looks', 'wonders', 'The wonders\' looks, each with its second', 'ready', 'Your picks: the Soulcaller Spectral Mist + Soul Fire; the Flask Lock Pistol Transmutation Runes + Living Mutagen (on its orb); the Dragon Slayer Dragonfire Runes + Slayer\'s Runes; Alduin\'s Bane Words of Power + World-Eater\'s Fire.',
  how='Draw each wonder and look at it.', look='Each in your picked look with the second laid over it.', since='f88dc6b')
F('cw_layers', 'classes', 'Tier looks: Destruction\'s Tier I, the Legendary layers', 'ready', 'Your tier picks: the Destruction wand in Sorcery at Tier I, then Glintstone Mist; at Legendary (Ascend) the Summoner\'s quarterstaff adds Dawn Halo and the Spellsword\'s rapier adds Spellbound over its look; the Alchemist and Destruction at their brightest.',
  how='Tester\'s Kit: the wand at Tier I then II; the quarterstaff and rapier at Tier III then Ascend.', look='The wand\'s look changes from Tier I to II; the quarterstaff and rapier gain a second look at Ascend.', since='f88dc6b')
F('wd_soulmana', 'wonders', 'Soulcaller: the beam costs magicka; cats out of the portal', 'ready', 'Its held beam now drains your magicka (it stops when there\'s none left). Each spectral sabre cat comes out of Skyrim\'s purple conjuring portal: the portal opens, and the cat steps out of it.',
  how='Hold the Soulcaller\'s beam on the dead; let your magicka run out; take 20 souls.', look='Your magicka dropping while it runs; the purple portal, then the cat out of it.', note='"the spectral cat should spawn from skyrims purple portals. and the beam should cost mana."', since='f88dc6b')
F('wd_mutagenstrike', 'wonders', 'Flask Lock Pistol: Mutating Strike', 'ready', 'Your pick for its staff strike: each strike marks the one struck, and a second later the mark bursts as the next flask\'s element in turn - fire, frost, shock, acid, holy water, voidglass - like the block\'s flasks.',
  how='Strike the dead several times with the Flask Lock Pistol.', look='A burst a second after each strike, a different element each time, cycling through all six.', note='"got the mutating strike make it cycle through the flask effects like the block does."', since='f88dc6b')
F('wd_soulcaller', 'wonders', 'Soulcaller look', 'done', 'White soul wisps on its glass head.', since='76167f7')

# ---- summons
F('sm_portal', 'summons', 'Summons come out of the portal', 'building', 'Conjurations and the Soulcaller\'s pride should step out of Skyrim\'s conjuring portal.', note='"Doesn\'t come out of the Skyrim summon portal they just pop up".')
F('sm_thrall', 'summons', 'Raised thralls safe', 'ready', 'A thrall raised from a leveled enemy (the Frost Brute) used a temporary copy of its record that is thrown away with the body: the round 20 crash. Now made from the real record.',
  how='Any raise on many kinds of the dead, rounds 15 to 20 (the Bonereaper no longer rolls from the Tablet).', look='Thralls rise and fight; no crash.', since='3edd0b7')

# ---- armour
F('ar_ssbody', 'armour', 'Spellsword set shows your body', 'ready', 'The cuirass now uses a slot of its own, so the body slot stays free and your body shows under it.',
  how='Tester\'s Kit: Spellsword set at each tier; look at yourself in third person.', look='Your body under the cuirass. If the cuirass itself is missing now, tell me.',
  note='"Still makes my body invisible".', since='3edd0b7')
F('ar_looks', 'armour', 'Each set\'s own look', 'ready', 'Your picks, once the set is upgraded and worn: the Summoner a Sheen (a rim of light round you, sun-gold), Destruction Embers (ribbons of violet embers rising round you), the Alchemist a Mantle (a soft column of shadowfire light), the Spellsword a Sheen in its element\'s colour. At Legendary each adds its second: the Summoner and the Spellsword the Embers, Destruction and the Alchemist the Sheen. Hidden in first person (the Sheen\'s rim may show on your arms).',
  how='Tester\'s Kit: each class\'s set at Tier I, then III, then Ascend (Legendary); look in third person.', look='Faint at Tier I, stronger each tier; the second look joining at Legendary; nothing blocking your view in first person.', since='f88dc6b')
F('ar_inv', 'armour', 'Class sets in the inventory', 'done', 'Each piece has a model in the inventory and on the ground.', since='76167f7')

# ---- nights
F('nt_enemies', 'nights', 'Only the dead you kept', 'done', 'Your keep/remove picks of Nov 26.', since='e93f679')
F('nt_n5', 'nights', 'Night 5 mini-boss', 'done', 'One of your kept mini-bosses at random.', since='a4584e6')
F('nt_loot', 'nights', 'No loot on the night\'s dead', 'ready', 'Looking at a night enemy\'s body or ash shows no loot list.',
  how='Look at bodies and ash piles of the night\'s dead; then at a chest.', look='Nothing listed for the dead; chests still list their loot.', since='3edd0b7')
F('nt_float', 'nights', 'No floating dead', 'done', 'Any of the dead held in the air is set down.', since='76167f7')

# ---- dragons
F('dr_stuck', 'dragons', 'Dragons don\'t stay stuck flying', 'ready', 'A dragon aloft more than 20 s is made to land for 12 s, then may fly again.',
  how='Tester\'s Kit: night 20 (Grahzah), and a dragon in the wild.', look='Dragons come down to fight within about 20 seconds.', note='"The dragons get stuck flying in the air".', since='3edd0b7')
F('dr_half', 'dragons', 'Dragons at half size', 'done', 'Every dragon half size; the bosses\' breath and called dead on the ground.', since='76167f7')

# ---- altars
F('al_redesign', 'altars', 'Trials redesigned', 'idea', 'All four trials redone with their sounds and visuals: the rings you couldn\'t see, the souls, the seals that were only magic visuals.',
  note='"We are going to have to redesign these with their sounds and visuals".')
F('al_rings', 'altars', 'Trial rings visible', 'building', 'Part of the trials redesign.', note='"The ring is still invisible for all the quests".')
F('al_souls', 'altars', 'Lay the Restless to Rest', 'building', 'Part of the trials redesign.', note='"Very visually wrong, the circle is invisible ... the audio effects are overwhelming".')
F('al_seals', 'altars', 'Break the Priest\'s Seals', 'building', 'Part of the trials redesign.', note='"the seals for the last trial are just magic ability visuals".')

# ---- felldir
F('fd_finish', 'felldir', 'Answers play to the end', 'ready', 'A question asked while Felldir is speaking waits until the answer ends, instead of cutting it off.',
  how='At a freed altar, Talk: ask a question, then click another while he answers.', look='The first answer finishes, then the second starts.', note='"The Echo Altar\'s voice sometimes cuts out".', since='3edd0b7')
F('fd_four', 'felldir', 'Four questions a topic', 'ready', 'Each topic lists at most four questions, the ones you haven\'t asked first.',
  how='At a freed altar, open each Talk topic.', look='Four questions at most in each list.', note='"way too many dialogue options".', since='3edd0b7')
F('fd_quiet', 'felldir', 'The altar quiet during trials', 'done', 'No subtitles until the altar is freed.', since='76167f7')

# ---- hud
F('hd_night', 'hud', 'Bigger night counter and quests', 'ready', 'The night box and the quest list under it are larger.',
  how='Start a night; have a trial and a Skyrim quest tracked.', look='Easier to read at a glance, top left.', note='"Make it larger as well as the quests under it".', since='3edd0b7')
F('hd_banner', 'hud', 'Quest banner style', 'building', 'Goes into the In-game UI redesign.', note='"the banner looks off and the size needs to be a bit larger".')
F('hd_impacts2d', 'hud', 'Impact effects in 2D look', 'building', 'Impacts that look flat: part of the element kits rebuild.', note='"impact effects ... look really low quality in 2D".')

# ---- loading
F('ld_continue', 'loading', 'A save loads under our screen from the start', 'ready', 'Our Curse of Alduin loading screen whenever a save loads from the main menu (Continue or Load) or the Esc journal - now from the first moment: the HUD was skipping it behind Skyrim\'s own loading screen until the world was in.',
  how='From the main menu, Continue; then Load a save; then load from the Esc journal.', look='The painting with its embers from the first second, never Skyrim\'s screen with your level at the top.', note='Last test (168adac): "The painting with embers only shows at the end of the load not the begining. in the begining its the normal loading screens with the player level on the top right of the screen."', since=B)
F('ld_doors', 'loading', 'No loading screens for doors', 'done', 'Doors load in about a second: no screen needed (your note).')
F('ld_newchar', 'loading', 'New character flow', 'done', 'One smooth start, menu music from launch.', since='5865977')

# ---- world
F('wo_grass', 'world', 'Floating grass at Riverwood\'s water', 'building', 'One grass piece floating over the water at Riverwood.', note='"one grass piece that was floating over the water at riverwood other than that it\'s good".')
F('wo_world', 'world', 'One grass, Screen-Space GI', 'done', 'Folkvangr and the pine grass; Screen-Space GI\'s light bounce.', since='15cfd57')
F('wo_mods', 'world', 'The 20 mods off', 'done', 'No missing masters; the world as before.', since='a4584e6')

# ---- stability
F('st_r20', 'stability', 'Round 20 crash', 'ready', 'The game fell 0.6 s after a Bonereaper kill raised a Frost Brute. The raise is fixed; Crash Logger is installed to catch anything else.',
  how='Play to round 20, heavy attacks on big crowds.', look='No crash. If one comes, Crash Logger writes a log I can read.', note='"I crashed on round 20 when I did a heavy attack on a crowd using one of the tablet scythes".', since='3edd0b7')



# ---- (Nov 27, after your 3edd0b7 test) each mark folded in: a pass done, a fail fixed and back to test with your note
def U(i, **kw):
    for f in FEATURES:
        if f['id'] == i: f.update(kw); return
    raise SystemExit(f'no feature {i}')
T3 = '3edd0b7'
for i in ('nt_loot', 'tb_storm', 'wd_mutagenstrike'): U(i, st='done', since=T3)
U('mv_alchemist', st='ready', what='Reaping Arc (Tier I): the sweep itself catches every one of the dead in front of you - your Shadowfire impact on each, the burn stacking (as the preview: no ball). Shadowfire Eruption (Tier II): the preview\'s eruption, its geysers the reach of the blow. Philosopher\'s Edge (Tier III): every 10th kill, the next bursts into Essence and shadowfire.',
  how='Tester\'s Kit: the scythe at base (plain), Tier I (light), II (heavy), III (10 kills and one more).', look='Nothing extra at base; the sweep from I, the eruption from II, the burst from III.',
  note='Last test (3edd0b7): "it all works from base tier when it should be unlocked as it\'s fully upgraded"; "Light attack from base is shooting the purple fire ball but it explodes like 3m in front".', since='f88dc6b')
U('mv_destruction', st='ready', what='The tap is the Glintstone Bolt from base (your pick); the Arcane Ray from Tier II (hold attack), each start written to the log; Starfall from Tier III (every 25th bolt, the preview\'s arcane impact where each lands).',
  how='Wand at Tier II: hold attack 2-3 s. Tier III: tap 25 bolts.', look='The violet beam from the tip, magicka dropping; twelve bolts falling ahead.', note='Last test (3edd0b7): "Arcane ray doesn\'t work"; "doesn\'t cast the beam when holding attack".', since='f88dc6b')
U('mv_summoner', st='ready', what='Radiant Strike (Tier I): the preview\'s holy impact on each strike. Pillar of Dawn (Tier II): the preview\'s holy pillar on the one ahead (the old sunbeam gone). Ancestor\'s Guard (Tier III): every 20 kills.',
  how='Quarterstaff at Tier I, II, III: light hits, heavies, 20 kills.', look='The same golden impact and pillar as the workshop\'s preview.', note='Last test (3edd0b7): "I want the preview effects in this workshop to be exactly how it shows in game if not better"; "still using the old ... attacks".', since='f88dc6b')
U('mv_spellsword', st='ready', what='Spellthrust (Tier I) with the preview\'s impact in your element; Spell Pillar (Tier II): the preview\'s pillar, one beam; Elemental Wake (Tier III).',
  how='Rapier at Tier I, II, III with fire, frost, shock in the other hand.', look='One pillar in the element, as the preview.', note='Last test (3edd0b7): "The heavy attacks ... look very poor in game"; "casts the heavy attack at base tier"; "casting 2 beams instead of one".', since='f88dc6b')
U('mv_slide', st='ready', note='Last test (3edd0b7): "Nothing changed". Now also started by the crouch itself (sneaking a moment after a sprint), and every try written to the log.', since='f88dc6b')
U('nov27_models', st='ready', what='Every class weapon in your picked model at every tier, its look now with the preview\'s aura (a skin of light on the steel, motes rising, a glow); the wand\'s tip light at its tip at base too; your summons ignore your hits; the cards list each move as it unlocks.',
  how='Tester\'s Kit: each class weapon at base, I, III, Legendary; hit one of your summons.', look='The aura on the weapon from every side; the summon never turns on you.', note='Last test (3edd0b7): see History - the looks, the summons, the wand, the moves, the descriptions.', since='f88dc6b')
U('cw_layers', st='ready', note='Last test (3edd0b7): "it\'s the old preview selections ... the low quality 2D effects". The aura the preview draws is now in the game on every look.', since='f88dc6b')
U('cw_tierlooks', st='done', what='Your picks in the game with the preview\'s 3D aura: the skin of light on the model\'s own triangles, motes born on it, a glow round each part.', how='Each class weapon at I, III and Legendary.', look='Glowing from every side, never a flat card.', since='f88dc6b')
U('nov27_firestorm', st='ready', t='Fire Storm replaces Inferno', what='Your correction: Immolate stays Destruction\'s Tier III fire spell; Fire Storm takes Inferno\'s place (Walls, Tier III).',
  how='Altar: the fire ladder at Tier III, then the Walls ladder at Tier III.', look='Immolate in Fire; Fire Storm in Walls; no Inferno.', note='Last test (3edd0b7): "the spell I actually want to remove is inferno".', since='f88dc6b')
U('sp_immolate', st='done', t='Immolate kept', what='Immolate stays (your correction).', since='f88dc6b')
U('nov27_fixes', st='done', since=T3)
U('wd_javhand', st='ready', t='Javelin held overhand', what='While charging, the palm turns toward your head - the overhand grip of a javelin throw.', how='Hold to charge the javelin, look around, throw.', look='Overhand grip, palm toward your head.', note='Last test (3edd0b7): "My palm is facing the sky now".', since='f88dc6b')
U('wd_javlook', st='ready', note='Last test (3edd0b7): "It stays the same looking like a white flaming effect". The aura in the element\'s colour is new.', since='f88dc6b')
U('wd_looks', st='ready', note='Last test (3edd0b7): Soulcaller flat from some angles; the Flask Lock Pistol\'s look below its orb. Now the aura on each, and the Mutagen look on the orb in first person.', since='f88dc6b')
U('wd_bane', st='ready', t='Alduin\'s Bane as the preview', what='Your decision: the Heavy is the Wonders page\'s white tornado - a pillar of white wind 3 m before you, the dead near it hurled away, the rest staggering. The Light is Ash of Helgen as the preview plays it: the fire pulled into the one struck until it pops, the embers\' mist rolling over the ground under it, the fire spreading to the ones beside it.',
  how='Light hits on a crowd with Alduin\'s Bane; then a heavy.', look='The preview\'s pull-in pop and ember mist; the white tornado pillar ahead of you.', note='Your decision note: "Doesn\'t cast the tornado looking pillar from the preview and the light attack just does a fire explosion".', since='f88dc6b')
F('ld_menuwords', 'menu', 'The main menu: keys, pad and mouse', 'done', 'Your test of f88dc6b ("The menu UI isnt working when I try to navigate the menu and its tabs"): the word under a still mouse took the choice back from the keys every frame. Now the keys and the pad move the choice, and the mouse takes it only when it moves or clicks. Your binds: W up, S down, A left, D right and a click to select on keyboard and mouse (Enter, Space and E still select); the D-pad or the left stick (held, it repeats) and A / Cross on a controller. Skyrim\'s own cursor and ours are one now (the mouse\'s movement is never held back from it), so where you see the cursor is where it clicks.',
  how='Launch: W / S through the words, then move the mouse onto one and click; on a controller the D-pad, then the left stick (hold it), A to select. New, answer NO; Continue.', look='The keys move the choice even with the mouse resting on a word; the stick repeats while held; a click lands exactly under the cursor.', note='Passed your test of 168adac. Since: the prompts along the bottom are gone (right-click, Esc or B backs out).', since='168adac')
F('mn_msgbox', 'menu', 'Skyrim\'s own boxes take the mouse', 'done', 'Your screenshot: Skyrim\'s "This save relies on Creations... Activate now?" box over the menu took no clicks - the box came up on the controller\'s footing, and our cursor was drawn away from Skyrim\'s. Now each newly opened menu is told which you are using, a message box gets the mouse, and our cursor is Skyrim\'s own.',
  how='Load the save that asks about Creations (or any that asks a question); click Yes or No with the mouse.', look='The button under the cursor lights and takes the click.', note='Passed your test of 168adac.', since='168adac')
F('ld_menuembers', 'menu', 'The main menu: embers, title, line', 'done', 'Dense, real embers: sparks streaking up off the bottom, white-gold when born, cooling through orange to red as they climb, curled by a gusting wind (no circles, no blinking). The title\'s glow is a soft haze behind it (not eight blocky copies), and its orange line sits clear of the letters.',
  how='Launch and watch the menu for a while.', look='Fine sparks rising in drifts, not dots; a smooth glow behind the title; a gap between the letters and the line.', note='Passed your test of 168adac.', since='f88dc6b')
F('ld_menuload', 'menu', 'Load: choose a save, then load or delete it', 'ready', 'Your note on 168adac (it passed; then): a click, A / Cross or Enter chooses a save; the same again loads it. Once chosen, LOAD and DELETE stand under its picture (left / right or the mouse between them); DELETE asks first and puts the save aside in Saves\\Deleted. Square / Delete goes straight to the question; right-click, Esc or B lets the choice go, then leaves.',
  how='LOAD: click a save, then click it again; choose another and press DELETE, NO; with the pad A, A; A, right, A.', look='The chosen save lit with its bar, LOAD and DELETE under its picture; a second press loads.', note='Your note (Nov 28): "In the load menu left click on a save or X/A should select the save and pressing again should load it, that way players can select a save and choose to either load that save or delete the selected save".', since=B)
F('ld_menusettings', 'menu', 'Settings: sliders you drag', 'ready', 'Six tabs centred under SETTINGS, in the menu and from the Esc menu in game (passed on 168adac). New: hold the left button on a slider and it follows the cursor; the prompts at the foot are gone - click a tab to change it; right-click, Esc or B to leave.',
  how='SETTINGS: drag Brightness and a volume; click through the tabs; right-click out.', look='The slider moves smoothly with the cursor while held.', note='Your note (Nov 28): "make using the sliders with the cursor smooth by holding left click to drag the sliders".', since=B)
F('mn_keys', 'menu', 'Keybinds, keyboard & mouse and controller', 'done', 'Your picks: the Curse\'s keys (a perk, the Thu\'um, leaving and the dragon\'s bond at the altar, the Codex, the party) and Skyrim\'s controls (moving, jump, sprint, sneak, activate, attack and block, shout, the menus, the view, walk / run, quick save and load), each with a keyboard & mouse key and a controller button, every one changeable: choose it, press the new key (Esc cancels); Delete / X clears it; the same key twice shows red; RESET ALL TO DEFAULTS at the end. Skyrim\'s are kept in our file and put back each launch; the Mod Configuration menu shows the Curse\'s keyboard keys and stays in step. Moving on a controller stays the left stick.',
  how='Settings > KEYBINDS: change Jump to another key and the Codex to a controller button; play and use them; then RESET ALL.', look='The new keys work at once in game; Reset puts every key back.', note='Passed your test of 168adac.', since='168adac')
F('mn_switch', 'menu', 'Keyboard and mouse stay in charge', 'done', 'The log of your test showed the game flipping to the controller 40 ms after every mouse move - a controller lying on the desk. Now the controller counts only when really used (a stick pushed well over and held, or a button pressed and held); for half a second after the mouse or a key only a button does. That flipping was what you saw in game: menus ignoring the mouse, controller prompts, keys not answering and the cursor in the wrong place.',
  how='With the controller plugged in, play on keyboard and mouse: the inventory, the map, the Esc menu, the altar; then pick up the controller and press a button.', look='The mouse works everywhere and the prompts stay keyboard ones until the controller is used.', note='Passed your test of 168adac.', since='168adac')
F('ld_menuparty', 'menu', 'The co-op party page, cleaner', 'ready', 'Your note: the party is its own page now - the menu\'s title and words give way to it - laid out as the preview: the heading and line, your party\'s words in the middle, the night\'s table in even columns under a thin rule, last night and your records; no box. Right-click, Esc or B closes it.',
  how='CO-OP PARTY on the main menu; then P in the Esc journal.', look='Nothing of the menu behind it; the columns lined up under their headings.', note='Your note (Nov 28): "I want the stats part to look better and cleaner to match the UI in the Party Menu".', since=B)
F('edge_out', 'hud', 'Replacing Edge UI, then removing it', 'building', 'Your pick (Nov 28): Edge UI still draws these, and each becomes ours first (previewed in the UI tab, approved, built): 1. HUD leftovers - compass, shout meter, subtitles, quest / location / level-up notices, Activate prompts (all approved Nov 28; the subtitles in Philosopher - being built). 2. The Esc pause menu and journal - System, Quests, Stats (skills, level up). 3. Message boxes and dialogue. 4. Everyday menus - the Inventory remade (your pick: the item\'s 3D model in the right box), Favorites (Q), sleep / wait, containers and trading, the map. 5. The rest - crafting (smithing, alchemy, enchanting), lockpicking, books, training, tutorials, naming, the console. Then Edge UI comes out: its files moved aside (not deleted) and the SkyUI / Untarnished UI files it had replaced put back.', note='Your question (Nov 28): "Can we remove edges UI mod now since we have our own?"')
F('ws_media', 'hud', 'Pictures and clips on your tests', 'done', 'Each test in the To-Do tab has Add a picture or clip: pick screenshots or short clips (up to 20 MB each); they stay with that test and I see them with your notes.', note='Your note (Nov 27): "I wasnt able to add images or clips to the test tabs in the doc".')
F('ui_font', 'hud', 'One font for the whole UI: Philosopher', 'ready', 'Your note on the subtitles ("make the font nordic like how Edge UI\'s subtitles looked ... make sure the text font is consistent among the entire UI") and your picks: Philosopher - free to ship, the nearest to Edge UI\'s Berserker - for everything we draw: titles, the menu\'s words, numbers, subtitles and every line of text. (Skyrim\'s own menus that Edge UI still draws keep its font until each is replaced.)',
  how='Look over the main menu, Settings, the HUD on a night, the altar menu and a subtitle.', look='One Nordic face everywhere; nothing cut off or overlapping (it is wider than the old one - tell me where it is tight).', note='Your notes (Nov 28): Berserker first, then "give me more options this is not the look im going for" - Philosopher from the 19 free ones.', since='168adac')
F('ui_essence', 'hud', 'Cursed Essence: the old blue look', 'ready', 'Your note on the preview: the blue soul burning in its turning dragon-script, the number beside it and each kill\'s essence flying into it - bottom right now (the brews keep the left) - with the kill pops still rising where each of the dead fell.',
  how='Kill a few of the dead and watch the bottom right.', look='The blue soul and number in the corner; the motes flying in; the gold +10 pops where they fell.', note='Your note (Nov 28): "use the current Cursed essence UI our old blue look and kill pops".', since='168adac')
F('mn_prompts', 'menu', 'No prompts at the bottom of the menu', 'ready', 'Your note and pick: the key prompts along the bottom of the menu\'s pages are gone; right-click (or Esc / B) backs out of a page or a question. In Keybinds the chosen key has its own small x to clear it.',
  how='Go through Load, Settings, Keybinds and the party with the mouse only, backing out with right-click.', look='No prompts anywhere along the bottom; right-click always takes you back one step.', note='Your note (Nov 28): "I want to remove the control prompts that show up on the bottom of the screen in the menu"; your pick: "Right-click backs out".', since=B)
F('ui_shade', 'hud', 'No black boxes behind the words', 'ready', 'Your note: the dark backing behind questions, the quest list and the menu\'s pages was a box with notched corners. Now it is a soft haze that thins out past the words, round at the corners.',
  how='Press NEW on the main menu (the question); in game, track a quest (top left).', look='No box edges or corners anywhere - only a soft darkness behind the words.', note='Your note (Nov 28): "I noticed these black background boxes on the pop ups and I also see this behind the quest UI in game on the top left of my screen".', since=B)
F('ui_compass', 'hud', 'Compass larger and centred', 'ready', 'Your note: a third larger and wider, laid out from the screen\'s own middle, with a small ember notch under the line where you face.',
  how='Look at the compass in play; turn to face a quest marker.', look='Bigger letters, the marker sliding to the notch in the very middle.', note='Your note (Nov 28): "The compass needs to be a bit larger and centered with the screen".', since=B)
F('ui_tally', 'hud', 'The tallies as carved runes', 'ready', 'Your picks: A, Carved runes - each mark a groove cut in stone, ember glowing deep in it, its lip chipped - and "Cut in with sparks": when a night begins its new mark is cut in stroke by stroke, a white-hot tip throwing sparks.',
  how='Survive a night and watch the top left as the next begins.', look='Textured grooves, not lines; the new one cut in with sparks.', note='Your note (Nov 28): "The tally marks themselves needs to look higher quality and textured with cool animations when starting a new night".', since=B)
F('ui_uses', 'hud', 'The Tablet weapon\'s uses as a bar', 'ready', 'Your pick: A, a thin bar - the weapon\'s name and uses over a bar in its rarity colour, on the bars\' line just left of the magicka bar (shorter, or raised, to keep clear of your brews); it blinks when nearly spent.',
  how='Win a weapon at the Tablet and use it.', look='The bar beside magicka, draining as you use it.', note='Your note (Nov 28): "the tablet weapons usage meter doesnt match the rest of the UI so it stands out"; your pick: "A but make its placement lined up next to the health bar on the left side of the screen so to the left of the Magika bar".', since=B)
U('wd_soulmana', st='ready', note='Last test (3edd0b7): "No mana usage no purple spawn portal ... the cats blue holographic effect is only visible from certain angles". Fixed: the cast read in every state, the portal kept 2.5 s, the cat\'s body glowing blue.', since='f88dc6b')
U('cw_flasklook', st='ready', what='The potion\'s swirl seen from every side (the glass no longer hides it) and slow enough to read as moving; the neck 1.5x long (your pick).', note='Last test (3edd0b7): "the swirling animation is broken".', since='f88dc6b')
U('fl_holy', st='ready', t='Flask bursts as the preview', what='Every flask\'s burst is the preview\'s Ring (your pick), baked, its ring reaching exactly as far as the flask hurts, facing you from every side, played once; the Legendary rings too. No gold flickers, no line on the floor, no white flames.',
  how='Throw each flask at a crowd; look from the side and from above.', look='The same ring as the workshop, the size of what it catches.', note='Last test (3edd0b7): see History.', since='f88dc6b')
U('fl_size', st='done', t='Flask bursts half the size (folded into "Flask bursts as the preview")', since='f88dc6b')
U('ar_looks', st='ready', what='The Embers are motes rising all round you, from every side; the Sheen a flowing glow brightest at its edges. The Mantle as you approved it.', note='Last test (3edd0b7): "They don\'t look in game how they look in the preview".', since='f88dc6b')
U('ar_ssbody', st='ready', t='Spellsword legs: Black Mage trousers and greaves', what='Your picks: the Black Mage robe\'s trousers and greaves (cut B) in the Draugr boots\' place, fitted to your body in the set\'s tier looks; the cuirass\'s back cut off at the belt, so nothing hangs through your legs. Built from the Black Mage Armor in your install (another author\'s model: on your PC only, never in the mod\'s files).',
  how='Tester\'s Kit: the Spellsword set at Tier I, III and Ascend; walk, run and sprint in third person; look from behind.', look='Dark trousers and greaves, no skin showing, nothing through the legs; the inventory still shows the Draugr boots\' model.', note='Last test (3edd0b7): "the back is clipping through my legs and I don\'t like that my legs are visible".', since='f88dc6b')
U('nov27_tablet', st='ready', t='The Wheel', what='The Tablet turns six of its weapons round on a wheel of runes and eases the prize to the front; its rarity\'s colour.', how='Roll the Tablet.', look='The Wheel, not the old roll.', note='Last test (3edd0b7): "It\'s still using the old roll animation" (the Wheel came in build 3).', since='f88dc6b')
U('tb_claws', st='done', since=T3)
U('ld_continue', st='ready', what='The Ember Tally main menu (the Alduin painting, embers rising, the title); our loading screen for every save you load - from the menu, the journal, or after you fall - reading LOADING SAVE; Continue never taken for a new game.',
  how='Launch; Continue; then load from the journal.', look='The painting with embers; our screen with LOADING SAVE each time.', note='Last test (3edd0b7): see History.', since='f88dc6b')
U('tb_lineup', st='ready', how='Roll the Tablet many times; Tester\'s Kit: the Tablet weapons.', look='The 11 new weapons and your seven, by rarity; each with its uses ring.', since='f88dc6b')
U('tb_bonereaper', st='done', since='f88dc6b')
U('tb_rarity', st='ready', what='Rare 100 uses, Epic 60, Legendary 30 (your pick); blue, purple, gold.', how='Roll several Tablet weapons and look at their uses ring.', look='100 / 60 / 30 uses by rarity, in blue, purple or gold.', since='f88dc6b')
U('tb_roll', st='done', t='The Wheel (tested as "The Wheel" above)', what='Your pick: the Wheel.', since='f88dc6b')
U('ui_menus', st='ready', what='The Inventory recoloured (Untarnished UI\'s layout in our colours - your latest pick); the Magic menu remade (our categories and list); the Tab menu\'s four medallions.', how='Open the inventory, the magic menu, Tab.', look='Warm Ember Tally colours on the inventory; our list on magic.', since='f88dc6b')
U('hd_night', st='ready', t='Ember Tally HUD', what='The night\'s ember tally, quests under it (a trial over its altar), the compass, Essence with kill pops, brews, the boss bar, the hold prompt, the countdown, the Tablet uses ring, the priest\'s card, falling.', how='Play a night.', look='As the workshop\'s In-game UI.', since='f88dc6b')
U('hd_banner', st='ready', t='Banners and lore cards', what='Ember Tally banners and lore fading in and out.', how='Free a trial step; read a lore card.', look='Ember Tally words fading in and out.', since='f88dc6b')
U('hd_impacts2d', st='done', t='Impacts from the previews (tested with each class\'s moves)', what='The class moves\' impacts and pillars, the flasks and the Bane\'s fire are the workshop\'s own effects baked for the game.', since='f88dc6b')
F('st_crash27', 'stability', 'Random crash (Nov 27, 03:53)', 'ready', 'The dead heard one of our burst effects and the game fell reading its sound: every burst of ours is silent to the dead now.',
  how='Play nights as usual.', look='No crash.', note='"my game just randomly crashed".', since='f88dc6b')
F('fd_runes', 'felldir', 'Trial riddles carved on the altar', 'ready', 'Your pick: before an altar is freed, Felldir is silent - the Whisper trial\'s riddle is carved on the stone (quest line, journal, Codex), never his speech.',
  how='Take a city\'s Stone\'s Whisper trial.', look='"Carved on the altar: ..." - no quotes, no voice.', note='"the echo alter trials show Feldirs voice lines and hints ... but his voice is turned off until the echo alter is freed".', since='f88dc6b')
F('tb_new11', 'tablet', 'The 11 new Tablet weapons', 'ready', 'Voice of the Mountain, Soulrender, Chaurus Fang, Mace of the Bound, Giant\'s Toe Club, Spriggan\'s Heartroot, Grasp of Apocrypha, Dragonguard Ward-Shield (left hand, your right kept), Sweetroll of the Damned, Lil\' Atronach and the Frostbite Egg Sac (thrown).',
  how='Tester\'s Kit: the Tablet weapons; try each on the dead.', look='Each its own power as in the Tablet tab.', since='f88dc6b')
F('mv_tiers', 'classes', 'Moves unlock by tier', 'ready', 'Your pick: Light at Tier I, Heavy at Tier II, Special at Tier III (the wand\'s tap always its Glintstone Bolt).',
  how='Each class weapon at base, I, II, III.', look='Base plain; one more move each tier.', since='f88dc6b')
F('sm_ignore', 'summons', 'Your summons ignore your hits', 'ready', 'Your pick: your blows and spells pass without hurting them, and they never turn on you.', how='Hit your own summon a few times.', look='It keeps fighting the dead.', note='"my summons will fight me back if I hit them and I can\'t kill them".', since='f88dc6b')
F('tb_mend', 'tablet', 'The Tablet says when it mends', 'ready', 'Holding a worn Tablet weapon, the hold mends it: the prompt says "Hold to mend the <weapon>", and a hint shows it.', how='Hold a used Tablet weapon at the Tablet.', look='The mend prompt; to roll, put the weapon away.', note='"sometimes when I roll the tablet it takes my essence then doesn\'t roll".', since='f88dc6b')
F('br_drink', 'altars', 'Drinking a brew, BO3-style', 'building', 'Your picks (Dec 2): buy a brew and the altar menu closes; its bottle is in your hand - your note: a hyper-real BO3-style perk bottle (moulded glass, crimped crown cap, the brew glowing inside) with our own label in the brew\'s colour and its sign in a gold medallion - you thumb the cap off and drink it (about 2.5 s, walking slowly, no attacks or casting), flick it away and it shatters with the glass-break sound; made in code (Mixamo has no drink). Its preview is at the top of the Sounds tab with its sounds on their beats - your OK there, then it goes in the game. Its sounds already play when you buy one (bought, drunk, the brew kicking in).', note='"are we able to add a perk drink aniamtion like bo3 zombies?"')
F('cl_elements', 'classes', 'Blood, Spirit and Wind magic for the classes', 'idea', 'Your pick (Dec 2): each where it fits its class - for example Blood for the Alchemist, Spirit for the Summoner, Wind for the Spellsword - and all three as Destruction spell ladders at the Echo Altar. The spells and their looks go in the workshop for your OK before they\'re built.', note='"add if its not already in the game more elements for classes ... blood, Spirit, and wind magic"')
F('snd_ingame', 'world', 'The mod\'s own sounds in the game', 'building', 'Your Sounds tab, finalized Dec 2: only the takes you marked Use (610 takes of 400 sounds), each cut, looped and levelled exactly as you heard it in its preview; several takes of one sound play in turn; mono in the world (they move with what makes them, fading with distance), stereo for the menus and the HUD; loops crossfade round with no seam and fade in and out; nothing of the same sound piles up. 332 play at their moments now: the menus, the HUD (essence, kills, callouts, the countdown, level, shout ready, the Tab ring, the Codex pages, equipping), the nights, rounds and special nights, the dead and every boss\'s arrival and moves, the altar and its trials (yours and the ones that fail), the Tablet, the brews (bought, drunk, each one\'s kick-in), the summons by family, the flasks and their Legendary bursts, movement and the glider, the shouts, every weapon\'s draw, swings, hits, held hum and ultimate, the wonder and Tablet weapons\' powers, and the altar\'s spells (each ladder\'s cast and landing, their element\'s charge, full charge, fizzle, flight and burst). Waiting for their features (68): the limbs and the crawl (with Limbs), the bottle toss and shatter (with the brew drink), the element hit bursts and kill effects, the ground effects, Blood, Spirit and Wind magic (with that build), the Soulcaller\'s chain, a word-dragon\'s word and a perk used. Your eight footsteps are left out (your pick): every kind of the dead walks with its own mod\'s footsteps. Skyrim\'s own sounds that aren\'t the mod\'s are untouched.', how='Play a night: the menus, a buy at the altar, a brew, a trial, the Tablet, each weapon drawn, swung and landing, a spell charged and cast, a boss.', look='Every sound at its moment, in turn where it has several takes, no hard cuts, nothing piling up.', note='"I also finalized the sound workshop tab so build that"', since='70edae1')
F('cb_limbs', 'combat', 'Limbs coming off the dead', 'ready', 'Your picks (the fast version first, Dec 2): an arm or a leg comes off the night\'s dead where your blow lands - every enemy, the requirement mods\' too, folded away at its joint (no cut meshes yet), during the fight and on the killing blow; bosses and champions only as they die. Mod Configuration > Effects > Limbs: off / kills only / full (full by default). Every weapon its own way: blades cut, blunt weapons smash, arrows and bolts tear, fire burns it to ash, frost shatters it, shock blasts it apart - each with your Sounds-tab sound and its look (blood, or the element\'s burst); cut, smashed and torn limbs fall as Skyrim\'s bloody arm or leg (a bare bone off a skeleton), tumbling and thudding as they land. A body on the human skeleton that loses a leg while alive drops and crawls at you with your Mixamo Zombie Crawl, biting at your ankles; the others lose their legs only as they die. One-armed ones keep coming. The full version (each body\'s own mesh cut into real limbs on your PC) comes after.', how='Fight a night with a sword, then a mace, a bow and the fire, frost and shock spells; kill some with a power attack. Try MCM > Effects > Limbs on kills only and off.', look='Arms and legs folding away at the joint with blood or the element\'s burst, the limb falling and thudding; legless ones crawling and biting; nothing coming off a boss until it dies.', note='"are we able to make it so all enemy limbs are able to fall off like enemy body damage from spells bows or melee weapons"', since='2046392')
F('cb_jump', 'combat', 'The dead jumping when struck', 'building', 'A probe: any of the dead that moves more than 45 units right after your hit is written to the log, with why (ragdoll, stagger).', note='"when hitting enemies with the frostmourn rapier they twitch or teleport for a split second ... this needs to be fixed for all weapons".')

# ---- (Nov 28 evening) your test of f922230 folded in, and the build after it
NB = '10b1084'   # (the build installed now)
T4 = 'f922230'
for i in ('hd_banner', 'hd_night', 'ld_menuload', 'ld_menusettings', 'ui_bars', 'ui_cursor', 'ui_font', 'ui_tally', 'ui_shade', 'ui_compass'): U(i, st='done', since=T4) if any(f['id'] == i for f in FEATURES) else None
U('ld_continue', st='done', since=T4, note='Passed your test of f922230, with a note: "the loading bar is full from the beginning" - see "The loading bar fills" below.')
U('ui_essence', st='done', since=T4, note='Passed your test of f922230, with a note on the motes and the altar - see "Your essence in blue everywhere" below.')
U('ld_menuparty', st='done', since=T4, note='Passed your test of f922230; then your notes - see "The party page: trials, records, your save\'s name" below.')
U('mn_prompts', st='building', note='Your mark on f922230: fail (no note) - where do you still see prompts? It is a choice in Now > Decisions waiting for you.')
U('nov27_small', st='building', note='Your mark on f922230: fail (no note) - which part? It is a choice in Now > Decisions waiting for you.')
U('mv_slide', st='building', what='Crouch while sprinting slides you; a jump out of it keeps the speed.', note='Your test of f922230 (clip 1): no slide. The log shows the game never even received the crouch in that clip - another mod takes it first (True Directional Movement, SkyParkour and Better Jumping all read movement and the crouch). Tick those out under Mods: keep or take out, and the slide is tested again on a plainer stack.')
U('ui_menus', st='done', t='Inventory, Magic and Tab menus ours (superseded)', note='Your test of f922230: "Clicking on the options on controller or with the mouse doesnt do anything and when i click X with that menu upen it opens Edge\'s UI inventory" - rebuilt below: "The ring opens your menus", "Your journal", "The Inventory remade".')
U('edge_out', st='ready', t='Edge UI taken out', what='Your pick (Nov 28): "Build ours now", then Edge UI out. Its files for Skyrim\'s menus (inventory, magic, journal, map, HUD, the main menu, fonts and its own folders - 289 files) are moved aside to Skyrim Special Edition\\_to_delete\\EdgeUI, never deleted; SkyUI\'s own come back from its archive. Other mods\' Edge skins (TrueHUD, moreHUD, TDM) stay. Under our HUD, Skyrim\'s own bars, crosshair and floating markers are hidden.',
  how='Play a night; open every menu: Tab ring, Esc, the journal key, the inventory, magic, the map, a container, a shop, the Mod Configuration.', look='Ours where we made them; SkyUI / Skyrim\'s own elsewhere (no Edge look); nothing doubled on the HUD.', note='Your notes (Nov 28): "when I hit circle and then I click X, it brings up the Edges UI inventory, which I don\'t want"; "I also still see Edge\'s UI\'s quests, general stats, and system settings when I click start".', since=NB)
F('pt_trials', 'menu', 'The party page: trials, records, your save\'s name', 'ready', 'Your notes: TRIALS in the table (trials completed) where HEADS was; LAST NIGHT gone; your records as a grid of figures - best night, nights survived, kills, trials completed, best streak, mini-bosses, wonders, path secrets; your name as your saves know it ("Prisoner (you)"), read again from your saves each time the page opens - just "(you)" if this character has no save yet.',
  how='CO-OP PARTY on the main menu; then P in game; save, and open it again.', look='TRIALS column; the records grid; "<your character> (you)".', note='Your notes (Nov 28): "headshots shouldn\'t be on there. Should be trials completed"; "remove last night"; "like prisoner, and then you in parentheses, needs to auto update with active saves. And if there\'s not a new save for the character, it should just say (you)"; "look a lot better and more organized".', since=NB)
F('ui_ring', 'hud', 'The ring opens your menus', 'ready', 'The Tab ring is wholly ours now: the stick, the d-pad, W A S D or the arrows point at a medallion (the mouse lights the one under it); A / Cross, Enter, E or a click opens Skills, Magic, Items or the Map; B / Circle, Tab, Esc or a right click closes it. Skyrim\'s own Tab menu underneath never gets a key, so X never opens anything you didn\'t choose.',
  how='Circle / Tab: point at each and open it, with the pad, the keys and the mouse.', look='Each medallion lights as you point; the right menu opens.', note='Your note (Nov 28): "when I hit circle, I can\'t go into my magic menu, items, or skills, or the map".', since=NB)
F('ui_journal', 'hud', 'Your journal: Quests, Stats, System', 'ready', 'Your pick "Build ours now": Esc (Start) opens ours on SYSTEM, the journal key (Back) on QUESTS. QUESTS: what is under way, its goals (done ones struck through); accept or a click on the chosen one puts it on the compass or takes it off. STATS: you, the Curse (night, cities freed, essence, days) and your records. SYSTEM: Resume, Save (not at night), Load, Settings, Mod Configuration (SkyUI\'s pages), Co-op Party, Quit to the main menu or desktop (asked first). LB / RB or Q / E change the tab.',
  how='Esc, then each tab; save; load; Settings; Mod Configuration; the journal key; track a quest.', look='As the previews in the In-game UI tab (Your journal); Edge UI\'s journal never shows.', note='Your note (Nov 28): "I also still see Edge\'s UI\'s quests, general stats, and system settings when I click start".', since=NB)
F('ui_inv', 'hud', 'The Inventory remade', 'ready', 'Your pick: our list and categories over the inventory (as the Magic menu), the chosen item\'s card at the right under where the game turns its 3D model - its name in its rarity colour, damage or armour, weight, value, how many - and what you carry against what you can at the foot.',
  how='Open the inventory; go through the categories; equip something.', look='Our list and card; the item\'s 3D model above the card.', note='Your pick (Nov 28): "Remade - make sure this includes the item models on the right side too".', since=NB)
F('ui_wait', 'nights', 'Waiting to an hour', 'ready', 'Your note and clip: waiting to 9 PM ran to "RESTED" with the clock a minute on - the hours we wrote onto Skyrim\'s clock were put back every frame. Now Skyrim\'s own clock runs the wait (fast, for the seconds it takes), and what has passed is read off the clock itself.',
  how='At 6 PM, wait 3 hours; then wait from morning to dusk.', look='The hand sweeps round and the clock lands on the hour you chose (it stops at dusk if the night comes first).', note='Your note (Nov 28): "when I tried to rest to 9 p.m., it reverses the wait instead of just waiting until 9 p.m.".', since=NB)
F('cl_reload', 'classes', 'Your class after a fall', 'ready', 'Your pick "Save after the gear": choosing a class puts its starting kit in your pack and its set on you, then the save is made - so falling and loading it brings back the class with everything. A save from before that fix: what the class owns and isn\'t in your pack comes back a moment after the load.',
  how='New character: choose a class; die on night 1; look in your pack.', look='The class, its weapon, spells and set all there after the load.', note='Your note (Nov 28): "it still thinks I have the summoner class selected, but I don\'t, and I can\'t reselect it".', since=NB)
F('gl_start', 'movement', 'No glider at the start', 'ready', 'A test file from earlier (CurseOfAlduin-glider.flag, in your SKSE logs folder) gave every character the dragon glider. Your pick: the file moved to _to_delete and the mod no longer reads it - the glider is Whiterun\'s (or the Tester\'s Kit\'s).',
  how='Start a new character and look in your pack.', look='No dragon harness until Whiterun\'s altar is won.', note='Your note (Nov 28): "my character started with the dragon glider in its inventory at the base level".', since=NB)
F('kb_dodge', 'movement', 'Keyboard: dodge on Left Ctrl', 'ready', 'Left Alt is Skyrim\'s keyboard sprint and was our dodge too - each sprint dodged. Your pick: dodge on Left Ctrl; Sneak moved to C (Auto-move, C\'s own, unbound - both in Keybinds). The keys you choose in Keybinds now go on at launch, not only once the page is opened.',
  how='On the keyboard: sprint (Alt), dodge (Ctrl), sneak (C).', look='Sprinting no longer rolls you; Ctrl rolls; C sneaks.', note='Found in your log (Nov 28): a dodge after every key press on the keyboard.', since=NB)
F('kb_dead', 'menu', 'Keyboard dead with the controller connected', 'building', 'Your answers: nothing responds at all, and the PS5 controller was connected. The log shows the keys reaching the game; this build writes the first 40 keys you press in play to the log with what could have stopped them (paused, controls off, menus up, the movement it saw) to find where they are lost.',
  note='Your note (Nov 28): "it doesn\'t work when I use my laptop\'s keyboard and trackpad".')
F('ui_count', 'hud', 'The countdown\'s digits sharp', 'ready', 'Your note: the digits were blurry - eight faint copies of each spread round it. Now the digit is drawn once at its size, with a thin dark rim and a round ember light behind it; every glow in the HUD is a thin rim now, never a smear.',
  how='Wait for dusk: watch THE NIGHT BEGINS IN.', look='Crisp digits, a soft round glow behind.', note='Your note (Nov 28): "the night countdown for the numbers needs to be higher quality as well. The textures look blurry".', since=NB)
F('ui_tallytip', 'hud', 'Tally strokes come to a point', 'ready', 'Your note: each stroke had hard flat ends. Its glow is a lens now, closing to a point at each end, and the carved groove (twice as fine) tapers and fades out at both ends.',
  how='Look at the tally top left.', look='Every stroke pointed at both ends.', note='Your note (Nov 28): "The night tally marker has a hard line on the top and bottom of it instead of it coming to a point".', since=NB)
F('ui_compass2', 'hud', 'The compass smooth, in the map\'s icons', 'ready', 'Your notes: every mark is placed as it is drawn, from where it stands and where you stand this frame - turning and walking are smooth, and the dead ease along every frame (they were 15 a second). Places wear the world map\'s own icons; the Echo Altars the map\'s shrine; the Tablet the map\'s standing-stone slab - on the compass and as its own icon on the world map, following it from city to city.',
  how='Turn quickly near Riverwood\'s altar on a night; open the map.', look='Icons glide; the shrine on the altar, the slab on the Tablet, on both.', note='Your notes (Nov 28): "don\'t move smoothly when looking around"; "should display the actual Skyrim map icons"; "All of the enemy icons are at like 3 FPS"; "The Echo Altars icon ... should be the shrine logo ... the Tablet of Mysteries should be a tablet logo on the compass and the map".', since=NB)
F('al_fix', 'altars', 'The Echo Altar: painting, edge, trial pick, icons', 'ready', 'Your notes: the class painting at its own shape (only its picture, not the black above it); the hard dark bar under the panel gone (a soft shadow instead); the trial you\'re on in an ember frame (your pick) - a gold ring round its seal, glowing, breathing; carved glyphs (tools/altaricons.py) for the tabs, each kit and Armory item by what it is, and each trial (a skull, a standing stone with an eye, a lantern, a cracked seal).',
  how='Open an altar: Your Kit, the Armory, Brews, Trials.', look='The painting unsquashed; no bar under the frame; the ember frame on the chosen trial; the new icons.', note='Your notes (Nov 28): "the character class picture is stretched"; "the icons ... need to be enhanced and polished"; "there\'s an extra black bar past the orange border"; "The orange square to select the trial does not look right".', since=NB)
F('ui_essence2', 'hud', 'Your essence in blue everywhere', 'ready', 'Your note: the kills\' essence flying in and their pops are the essence\'s blue (they were gold), and the altar\'s and the ring\'s essence wear the HUD\'s blue look - the turning soul, the number, CURSED ESSENCE in blue.',
  how='Kill a few of the dead; open an altar and the ring.', look='Blue motes and pops; the blue essence in the altar\'s corner and over the ring.', note='Your note on f922230: "the motes flying in are gold instead of blue and in the echo alter and menu selection UI the cursed essence balance should use that same blue UI look".', since=NB)
F('ld_loadbar', 'loading', 'The loading bar fills', 'ready', 'Your note: the bar was full from the start. It fills as the save loads - quickly at first, slowing near the end - and runs to full once the world is in, then the screen fades.',
  how='Load a save from the menu and from the journal.', look='The bar filling, full just before the game appears.', note='Your note on f922230: "the loading bar is full from the beginning instead of filling up then when its full it loads into the game".', since=NB)
F('cc_modes', 'loading', 'Character creator: Sliders and Camera only', 'ready', 'Your note: the triggers still opened the hidden Presets and Sculpt (face-morphing) modes. They are taken out of RaceMenu\'s list of modes, so LT / RT step only between the sliders and the camera.',
  how='New character: press LT / RT a few times.', look='Only the sliders and the camera.', note='Your note (Nov 28): "when I hit R2 or left 2 ... it still brings up the hidden tabs ... I only want to keep the camera position tab".', since=NB)
F('uw_fit', 'armour', 'Underwear fitted', 'ready', 'Your pick "Fitted cloth": it lies on the skin at its thickness, vertex on vertex, on the same bones as the skin under it - so it bends exactly as the body does and never falls inside it as you run - a soft mound over the nipples, and straight across between the breasts and the legs.',
  how='A female character in underwear: walk, run, sprint; look from the side.', look='No gap under the bra, nothing poking through.', note='Your notes (Nov 28): "poking through the underwear a bit when sprinting and walking"; "there\'s a gap in between my character\'s bra and the actual player model. It needs to be flush".', since=NB)
F('mcm_only', 'menu', 'Mod Configuration: ours only, up to date', 'ready', 'Your pick "Hide the others now": SkyUI\'s list shows only The Curse of Alduin (the others keep working with their settings). Our pages up to date: Start Here as the game is now, Gameplay, View & Effects, Controls (the altar\'s keys today, the dodge and sneak keys, Keybinds in Settings).',
  how='Esc > SYSTEM > MOD CONFIGURATION.', look='One entry: The Curse of Alduin, its four pages current.', note='Your note (Nov 28): "make the Curse of Alduin mod configuration menu up to date ... I don\'t want [the others] to be visible".', since=NB)
F('ui_questback', 'hud', 'The quest list\'s backing', 'idea', 'Your note: cleaner than the black oval. Three previews in the In-game UI tab: A no backing (shadowed words), B an ember rule on the left, C a straight fade strip. Pick one there.', note='Your note (Nov 28): "I also want the quest border to look a lot cleaner than just a gradient black oval"; your pick: "Show me previews first".')

# ---- (Nov 28 night) your doc's choices and notes folded in, and the build after them: our own movement and combat, our own class
# weapon models, the fewest mods required
NB2 = '9296830'
U('mv_slide', st='done', t='Slide (superseded)', note='Rebuilt as our own below: "Our own BO3 movement".')
U('ui_questback', st='building', note='Your doc: B (an ember rule) and C (a straight fade) both marked OK - which one? Tell me in chat.')
F('mv_bo3', 'movement', 'Our own BO3 movement: slide, land sliding, slide-jump-slide', 'ready', 'Your note: "our own combat and movement ... bo3 movement. Fluid smooth sliding with the ability to land sliding and jump to keep momentum". No other mod\'s animations, behaviours or keys any more (True Directional Movement and Better Jumping are on your out list): crouch while sprinting slides you; crouch on the way down - or hold it as you land - and you land sliding at the speed you came down with; jump out of a slide and the speed carries, so slide, jump, slide keeps going. In third person you turn to face along the slide and your body takes the slide itself - leaned back, the leading leg out, the other folded under, a hand trailing on the ground - posed on your skeleton each frame (no animation files: the same way the glider holds you). First person: the view drops into the crouch, widens and tilts a little.',
  how='Sprint, crouch (C / the stick); sprint-jump and press crouch in the air; slide, jump, crouch as you land, again. In both views.', look='A slide from the sprint and from every landing; the speed kept through the chain; in third person the slide pose, not a sneak walk.', note='Your test of f922230 (clip 1): no slide - the crouch never reached us. With True Directional Movement and Better Jumping out, nothing else reads it first; SkyParkour (kept) still does, and the slide is also seen from the crouch itself.', since=NB2)
F('mv_dodge2', 'movement', 'Our own dodge', 'ready', 'TK Dodge is on your out list, so the dodge is ours: Left Ctrl (a quick tap of sprint on the pad) rolls you the way you push - tucked, once right round, forward, back or to the side, posed on your skeleton - untouchable for its length and about 4.5 m along. Mod Configuration > Gameplay > Dodge: Roll, Quick step (a lean and a dip, shorter), or TK Dodge\'s rolls (only while TK Dodge is installed). First person: the view rushes, a side dodge tips it.',
  how='Dodge each way in third person and in first; switch to Quick step and try again.', look='A tucked roll each way; nothing hits you through it.', since=NB2)
F('cb_slide', 'combat', 'Slide strike', 'ready', 'Your note: "Skyrim\'s combat but improved and flashy". Attack while sliding and everything just ahead of you is swept off its feet (a stagger and a sixth of one of the dead\'s health, your weapon\'s heavy sound and hit), and the slide runs a moment longer. Off in Mod Configuration > Gameplay if you don\'t want it.',
  how='Slide into a group of the dead and attack.', look='Those in front stagger; the slide carries on.', since=NB2)
F('cb_close', 'combat', 'Close call', 'ready', 'A blow that would have landed in the middle of a dodge: the dead round you are held still for a breath (0.8 s) and the view punches wide - your opening. Once every few seconds at most. Off in Mod Configuration > Gameplay.',
  how='Dodge just as one of the dead swings at you.', look='The dead freeze for a moment around you.', since=NB2)
F('cw_ours', 'classes', 'Our own class weapon models', 'ready', 'Your note: "all the models for our weapons to be made from us so we can drop those mods". Your three picks rebuilt from Skyrim\'s own weapons: the Spellsword\'s Daedric rapier (from the Daedric Greatsword - a one-hand grip, the guard drawn in, the blade narrowed and drawn out), the Battle-mage\'s Daedric wand (the greatsword\'s grip, its guard as the crown, its blade\'s point) and the Summoner\'s Ebony quarterstaff (the Ebony Battleaxe\'s haft drawn out, its collar and spike capping both ends - the two heads). Each wears your tier looks, refitted to it. The Alchemist\'s Dragon Priest scythe was ours already. While Animated Armoury and Fulcimentum are installed they still lend their swings (the quarterstaff\'s moveset); without them the staff swings as a greatsword, the rapier as a sword. See them in Weapons > Class weapons.',
  how='Each class\'s weapon: in the hand, sheathed, in the inventory, at each tier.', look='Our models; the looks on the rapier\'s blade, the staff\'s two heads, the whole wand; the wand\'s glowing tip at its point.', since=NB2)
F('ui_ring3', 'hud', 'The ring: your class and level at the top', 'ready', 'Your note on the ring: "Instead of the night counter and cursed essence balance at the top make it display my players level and current class". Your class large at the top, LEVEL under it and the level\'s progress bar.',
  how='Tab / Circle.', look='Your class and level over the medallions.', since=NB2)
F('ui_quests2', 'hud', 'Quests as good as Edge UI\'s', 'ready', 'Your note: "The quests tab needs to look as good as the edges UI look make sure it works for my mod as well as base Skyrim quests and lore". The list under its sections - THE CURSE OF ALDUIN (the Curse itself, the whisper you\'re following, your class\'s path), MAIN QUEST, FACTIONS, DAEDRIC, SIDE QUESTS, MISCELLANEOUS, LORE (the Greybeard\'s account and every freed city\'s page), COMPLETED - on a dark glass with an ember edge. The chosen one\'s page: its title, its kind, what accept does, a carved rule, then its objectives (done ones struck through) or the lore\'s text. Every mod\'s quests are Skyrim quests, so they show too.',
  how='Esc > QUESTS (or the journal key): scroll the list; put a quest on the compass; open a LORE page.', look='Sections, the page, the lore\'s text.', since=NB2)
F('ui_stats2', 'hud', 'Stats: Skyrim\'s and the Curse\'s', 'ready', 'Your note: "Make sure the base Skyrim information as well as my mods information is visible". SKYRIM: health, magicka, stamina (now / full), armour, what you carry, gold, dragon souls, days passed; YOUR BEST SKILLS (your four highest); THE CURSE: the night, cities freed, essence, your class set\'s tier; then your records.',
  how='Esc > STATS.', look='Skyrim\'s figures first, then the Curse\'s and your records.', since=NB2)
F('mods_out', 'world', 'The mods you ticked out', 'building', 'Your ticks in Now > Mods: Animation Motion Revolution, Black Mage Armor (the Spellsword\'s trousers are already ours in the Curse\'s own folder), Character Menu, Cover Animation, Crafting Categories, Dynamic Animation Casting, Edge UI\'s subtitles, the face mods, Better Jumping, the small extras, moreHUD, the NPC mods, the places, Dragon Races, Skyrim Souls, True Directional Movement, Thunderchild (the cities\' shouts are ours), TK Dodge (the dodge is ours), Tween Menu, the old Underwear, Modern Wait Menu. Ready to go (tools/modsout.py: switched off in your load order and moved to Data\\_to_delete, never deleted) - it runs as soon as your PC is linked to this chat again, with the game closed.',
  note='Your doc (Nov 28).')
F('mods_need', 'world', 'Which mods stay required', 'idea', 'Your note: "only the very difficult to replace or larger mods stay a requirement everything else is optional". The game now writes at load which of the mods it can use are there and what is missing without each. As it stands: REQUIRED - Mihail\'s zombies (our plugin is built on them), SKSE and Address Library, CBBE 3BA / HIMBO / XP32 (our armour and underwear are fitted to them). OPTIONAL, with what goes without it - Skyrim Immersive Creatures, Mihail\'s High Fantasy, Diverse Dragons (their creatures and dragons sit out of the night), Apocalypse and Mysticism (their spells leave the altar), Spellsword, Paragliding (no glider), Animated Armoury (our class weapons swing as Skyrim\'s; the Tablet\'s claws, pike and Frostmourn rapier are still its models), Fulcimentum, Light Greatswords (the class swords at the hip), MCO / SCAR / Precision / TrueHUD, Experience, SkyUI, RaceMenu, Load Screen Compendium, Skyrim Together. Tell me which of these you want required.', note='Your doc (Nov 28).')
# ---- (Nov 28 night, your answers in chat) the quest list's rule, weapon trails, the last kill, more of our own models, the required mods
NB3 = '81a961a'
U('ui_questback', st='ready', t='The quest list: a gold rule, no oval', what='Your pick B: a slim gold rule down the left of each quest, fading at its ends, the words beside it with a soft shadow - no dark area.', how='Take a quest; look top left.', look='The gold rule and the words; no black oval.', since=NB3)
U('mods_need', st='done', t='Which mods stay required (decided)', what='Your answer: REQUIRED - Mihail\'s zombies, Paragliding, the creature mods (Skyrim Immersive Creatures, Mihail\'s High Fantasy, Diverse Dragons) and the spell mods (Apocalypse, Mysticism, Spellsword); with SKSE, Address Library and the bodies our armour is fitted to. Everything else optional. Animated Armoury: optional, while we look at our own moveset (your question - answered in chat).')
F('cb_trails', 'combat', 'Weapon trails', 'ready', 'Your pick: a streak of light behind every swing, in the colour of the look your weapon wears (the scythe\'s shadowflame, the wand\'s glintstone, radiant gold, the rapier\'s spell...; a warm white otherwise) - a ribbon along the blade from its middle to its point, fading behind it in a sixth of a second, its point\'s edge brightest. Off in Mod Configuration > Gameplay (Weapon trails).',
  how='Swing each class weapon, light and heavy, in both views.', look='A short coloured streak following the blade, gone a moment after.', since=NB3)
F('cb_lastkill', 'combat', 'The night\'s last kill in slow motion', 'ready', 'Your pick: it was there (half a second at a quarter speed) - now two seconds at a fifth, the view drawn in on it, and also when the night ends with its Dragon Priest\'s fall. Solo only (in a party everyone\'s clock must agree).',
  how='Kill the last of a night\'s last wave; and an altar\'s Dragon Priest.', look='The world slows right down for two seconds, the view narrowing, then back.', since=NB3)
F('cw_ours2', 'tablet', 'More of our own models', 'ready', 'Your answer: rebuild them all from Skyrim\'s own. Ours now: the Tablet\'s Frostmourn Rapier (Skyrim\'s Silver Greatsword, narrowed to a rapier) and Wyrmspine (the Dragonbone Battleaxe\'s haft drawn out to a pike, the Dragonbone Greatsword\'s guard as its collar and its point as the spearhead); the Soulcaller\'s Staff (a Dragon Priest\'s staff with a soul gem held in its claws - its look on the gem and the head); the four class swords at the hip (Skyrim\'s Silver, Daedric, Ancient Nord and Dragonbone greatswords, a little longer). Each wears its look refitted. Still another mod\'s: the Tablet\'s claws (they need Animated Armoury\'s claw swings anyway). Next: making them more our own - your note: "make them look even better ... more unique weapons".',
  how='Roll the Tablet for Frostmourn and Wyrmspine; win the Soulcaller\'s Staff; look at each in hand, on your back or hip, and in the inventory.', look='Our models, their looks on them.', since=NB3)
# ---- (Nov 28, 20:16) "Can you remove the slide attack and dodge freeze? I didn't ask for those and I want to remove the dodge as well"
NB4 = '06f33da'
for i in ('mv_dodge2', 'cb_slide', 'cb_close'):
    U(i, st='done', t=next(f['t'] for f in FEATURES if f['id'] == i) + ' (taken out)', what='Taken out (your note, Nov 28): "I didn\'t ask for those ... so it\'s just Omni movement (sprinting in any direction) and the slide carrying momentum".', how='', look='', since=NB4)
F('mv_nododge', 'movement', 'No dodge: sprint any way and the slide', 'ready', 'Your note: no dodge, no slide strike, no close call - just sprinting in any direction (hold sprint while moving any way, casting or with a bow drawn too) and the slide carrying your momentum (from the sprint, landing into it, slide - jump - slide). Left Ctrl and a quick tap of sprint on the pad do nothing of ours now.',
  how='Sprint backwards and sideways; slide, jump, land sliding; tap Left Ctrl and the pad\'s sprint.', look='No roll anywhere; the sprint and slide as before.', since=NB4)
F('an_pipe', 'classes', 'Our animation files: the first test', 'ready', 'Your pick: our own movesets with real animation files. Step one built tonight: our own reader and writer for Skyrim\'s animation files. To prove the game reads ours, the bow\'s first-person jumps (already in your game) are written again by us 1.6x slower, as an Open Animation Replacer folder of our own just above them.',
  how='Draw a bow, first person, and jump - standing, running, and land.', look='The jump and landing play slow and smooth (about 1.6x slower). A stiff, frozen or broken pose means the game didn\'t take our file - send a clip.', since=NB4)

# ---- (Nov 29, your answers in the doc) the five decisions, applied
U('mn_prompts', st='done', note='Your answer (Nov 29): "This was a mistake on my part they\'re gone so it should be a pass" - passed.')
U('nov27_small', st='ready', note='Your answer (Nov 29): "I can\'t remember which test this was for" - back in the test list for you to confirm. It is the three small fixes from Nov 27 below.')
U('mods_out', st='ready', t='The mods you ticked out: gone', what='Done on your PC Nov 28 night (the game closed): the 21 mods you ticked switched off in your load order (47 plugins) and their 84 files moved to Data\\_to_delete - nothing deleted. FabFollowers_ImmCoW_Patch went with them (it needed College of Winterhold Immersive). Every other plugin still finds its masters.',
  how='Start Skyrim and load your save.', look='The game starts and loads as before; no box about a missing master; True Directional Movement, TK Dodge, moreHUD, Tween Menu and Modern Wait Menu are gone from your game (the Curse\'s own movement, HUD and menus in their place).')
# (old or remade: kept in History > Old and remade features, never in Systems - Noah, Nov 28: "anything old or remade should go into the history tab")
OLD = {
    'mv_slide': 'Remade as "Our own BO3 movement" (9296830).', 'ui_menus': 'Remade as the ring, the journal and the Inventory (10b1084).',
    'tb_roll': 'Tested as "The Wheel".', 'fl_size': 'Folded into "Flask bursts as the preview".', 'hd_impacts2d': 'Tested with each class\'s moves.',
    'mv_dodge2': 'Taken out (your note, Nov 28: "I didn\'t ask for those").', 'cb_slide': 'Taken out (your note, Nov 28).', 'cb_close': 'Taken out (your note, Nov 28).',
    'kb_dodge': 'The dodge was taken out, so Left Ctrl does nothing; Sneak stays on C (your pick, Nov 29).',
    'cw_onemodel': 'Remade as "Our own class weapon models" (9296830).', 'cw_ownmodels': 'Done as "Our own class weapon models".',
    'nov27_models': 'Remade as "Our own class weapon models": the models are ours now, not other mods\'.',
    'ui_compass': 'Remade as "The compass smooth, in the map\'s icons" (10b1084).', 'ui_essence': 'Remade as "Your essence in blue everywhere" (10b1084).',
    'tb_claws': 'Claws cut from the Tablet (your pick, Nov 29) until our own moveset has claws.', 'tb_storm': 'Claws cut from the Tablet (your pick, Nov 29).',
}
for _i, _why in OLD.items(): U(_i, old=_why)
# ---- (Nov 29, your doc: every note built - the game and the previews the same)
NB5 = '75c6d96'
F('tb_storm2', 'tablet', 'The Tablet rolls as the Storm', 'ready', 'Your pick: eight of the lineup\'s real weapons whirl up round the Tablet in a storm, each in its rarity\'s light, rising and falling as they circle; the last fifth the storm draws in and the won one settles at the front, where it\'s offered. The claws are out of the roll (your pick).',
  how='Turn the Tablet at night, a few times.', look='Real weapon models whirling round it in their colours (blue, purple, gold), never a claw; they shrink into the middle and the won one comes to the front.', since=NB5)
F('ui_death2', 'hud', 'YOU DIED, then Respawn', 'ready', 'Your note: YOU DIED and Night X under it, fading in slowly and growing a little the whole time, an eerie toll as it comes up; the bar fills, then "A / X or Left click to Respawn" - a press loads your most recent save; nothing happens on its own.',
  how='Alone, let the dead kill you.', look='The toll; YOU DIED growing slowly with the night under it; the bar fills; only then the Respawn line; Left click (A on a pad) loads your last save.', since=NB5)
F('co_bleed2', 'hud', 'Co-op: down, revive, dead', 'ready', 'Your note: down for 45 s on a bar draining green, yellow, then red; a friend reviving you holds it while they do (10 s, both of you see it fill; let go and it starts over); your friends see your bar and name over you from any range; empty, you\'re dead until the night ends, watching the others from behind; if everyone falls, every game loads the host\'s last dawn save.',
  how='In a party with a friend, go down at night; have them revive you once, and once let it run out.', look='Your bar draining green to red; their "REVIVING" bar and your "IS REVIVING YOU" bar filling together, the drain stopped; when it runs out you watch them until the night ends.', since=NB5)
F('ui_compass3', 'hud', 'Compass: N, E, S, W only', 'ready', 'Your note: the NE / SE / SW / NW are gone; small ticks between.', how='Look at the compass and turn round.', look='Only N, E, S and W, and the quest and altar marks.', since=NB5)
F('ui_esspop', 'hud', 'Essence over the head of the one killed', 'ready', 'Your note: what a kill gives pops up over its head in the essence\'s blue with the soul, rises a little and fades.', how='Kill some of the dead at night.', look='A blue "+N" with the turning soul over each one you kill.', since=NB5)
F('ui_brews5', 'hud', 'Five brew slots, bottom left', 'ready', 'Your note: the limit is 5; your brews glow in their slots and the empty ones show as carved sockets after them, bottom left.', how='Buy a brew or two at an altar.', look='Five slots bottom left: yours filled, the rest empty sockets.', since=NB5)
F('ui_uses2', 'hud', 'The uses bar over the health bar', 'ready', 'Your note: the Tablet weapon\'s uses bar centred over the health bar, as wide - its name left, uses right, in its rarity colour.', how='Take a weapon from the Tablet.', look='The bar sits just over your health bar, centred.', since=NB5)
F('ui_quests3', 'hud', 'Quests: gold, centred, every description', 'ready', 'Your notes: gold, not orange; the list and the page each half of the window and the page centred; no compass line; no Lore; every Skyrim quest with its description (its newest journal entry) and objectives.',
  how='Open the journal (J) on Quests; pick a few of Skyrim\'s quests.', look='Gold headings, the two halves even, each quest\'s journal paragraph over its objectives, no Lore section.', since=NB5)
F('ui_system2', 'hud', 'System: eight tiles', 'ready', 'Your note: not words stacked - eight tiles in two columns, each with its glyph, name and a line on what it does.', how='Esc to the journal\'s System.', look='Two columns of tiles; arrows or the mouse move between them; each still does what it did.', since=NB5)
F('ui_models', 'hud', 'Item and spell models larger', 'ready', 'Your notes: no words under the model and the model much larger (every item, Skyrim\'s and every mod\'s, and every spell\'s): 1.7x the size it had.',
  how='Open the Inventory and the Magic menu; look at a few weapons, armour and spells.', look='The turning model much larger at the right. Tell me if it\'s too big, too small or covers the card.', since=NB5)
F('cw_tiers2', 'classes', 'Tiers told apart at a glance', 'ready', 'Your note: less busy, and a bigger difference between the tiers. Each tier shows more of the look\'s own parts: I only light in the steel\'s faces, II and one clean line along the edges, III the whole look, Legendary the whole look and its second, brighter. The same in the game and in the workshop\'s ladders (pick your row there).',
  how='Use a class weapon at Tier I, then upgrade it through Tier II, III and Legendary at the altar.', look='Each tier clearly more than the last, as the ladder in Weapons > Class weapons shows.', since=NB5)
F('cw_elder', 'classes', 'The Elder Wand', 'ready', 'Your note: the Battle-mage\'s wand remade to look like the Elder Wand - dark knotted wood from Skyrim\'s Dragon Priest staff, a run of knots up its length, a bulb for a pommel, a fine point; its look fitted to it.',
  how='Play the Battle-mage; draw the wand, first and third person.', look='A long knotted wooden wand, not a dagger; the look sits on it.', since=NB5)
OLD.update({'ui_compass2': 'Remade as "Compass: N, E, S, W only" (Nov 29).', 'ui_uses': 'Remade as "The uses bar over the health bar" (Nov 29).', 'ui_quests2': 'Remade as "Quests: gold, centred, every description" (Nov 29).',
            'cw_tierlooks': 'Remade as "Tiers told apart at a glance" (Nov 29).', 'cw_layers': 'Remade as "Tiers told apart at a glance" (Nov 29).', 'tb_lineup': 'The lineup since: claws out, the Storm roll.'})
for _i in ('ui_compass2', 'ui_uses', 'ui_quests2', 'cw_tierlooks', 'cw_layers'): U(_i, old=OLD[_i])
# ---- (Nov 29 night, your doc: the abilities, the real movesets, the Storm, the altar's hand, the Dragonborn Cloak)
NB6 = 'd027ec3'
F('cw_moves6', 'classes', 'Six moves per tier, each in the weapon\'s own element', 'ready', 'Your note: more abilities for each weapon, unique to it and in its own element - the shadowflame scythe all shadowflame. Every class weapon now has 6 designs for each of Light, Heavy and Special (its 3 and 3 new), all its own. The ones you picked are what the game does, with each tier\'s card saying so.',
  how='Play each class; read the weapon\'s card in the inventory at each tier.', look='The card names the move the game plays at that tier (Summoner: Radiant Strike, Pillar of Dawn, Ancestor\'s Guard; Battle-mage: Glintstone Bolt, Arcane Ray, Starfall; Alchemist: Reaping Arc, Shadowfire Eruption, Philosopher\'s Edge; Spellsword: Spellthrust, Spell Pillar, Elemental Wake). The Battle-mage\'s card names the Elder Wand.', since=NB6)
F('tb_moves3', 'tablet', 'Three designs for each Tablet weapon\'s moves', 'idea', 'Your note: each Tablet weapon with 3 abilities for its light and heavy, or however it works (throwables: the throw and what it does after; the shield: block and bash). The first is what it does today. Pick in Tablet lineup > Each weapon\'s moves; the picks get built.', since=NB6)
F('mv_real', 'classes', 'Movesets from the game\'s own animations', 'idea', 'Your note: the previews too fast, weightless and choppy. They now play the real attack animations from your install (Skyrim\'s own, Animated Armoury\'s, the casting set, the MCO sets), at their real speed and weight, each attack running into the next where the game allows. Pick one per weapon in Weapons > Movesets.', since=NB6)
F('tb_storm3', 'tablet', 'The Storm: dimmer, its colour climbing to the rarity rolled', 'ready', 'Your note: the brightness lower; the aura fades slowly blue, purple, gold, then settles on the rarity rolled; the won weapon pulses lightly while it waits, and fades slowly after 10 s.',
  how='Turn the Tablet at night a few times, for each rarity if you can; once, leave the weapon there.', look='A dim storm whose one colour drifts blue to purple to gold and ends on the rarity won; the weapon breathing softly; left alone, it slowly fades after 10 s.', since=NB6)
F('alt_hand', 'altars', 'Lay a hand on the altar to free the city', 'ready', 'Your note: after the Dragon Priest falls (the trials done before him), the city is freed when any of you lays a hand on its Echo Altar: you kneel, then the freeing plays as it does now.',
  how='Beat a city\'s Dragon Priest; once the night ends, walk to its Echo Altar and Activate it.', look='"LAY A HAND ON ... ECHO ALTAR TO FREE IT"; Activate kneels you at the altar, then the charge, the burst and the runes. In a party, a friend can do it too.', since=NB6)
F('lt_cloak', 'world', 'The Dragonborn Cloak', 'ready', 'Your note: the Light Orb replaced by the Dragonborn Cloak - fire-embers drifting up round you from your feet to your shoulders, sparse, never in front of your eyes - an item you equip and unequip; worn it lights 15 m in ember-warm light.',
  how='Open the inventory: equip and unequip the Dragonborn Cloak, in first and third person, at night.', look='Embers round you in third person, a warm light round you; nothing over your eyes in first person; dark when taken off.', since=NB6)
F('ui_statbars', 'hud', 'The stat bars: three designs', 'idea', 'Your note: three well-made designs for health, magicka and stamina with the shout part of the same box, like now. Pick one in In-game UI > Every screen ("Stat bars").', since=NB6)
F('pz_bo3', 'altars', 'A BO3-style puzzle for each city', 'idea', 'Your note on every city: a third option for each that feels like BO3 Zombies - soul chests, stone dragons to feed, hidden ravens to shoot, a flame to defend and more. Pick in Lore > The puzzle trials.', since=NB6)
OLD.update({'tb_storm2': 'Remade as "The Storm: dimmer, its colour climbing to the rarity rolled" (Nov 29).'})
U('tb_storm2', old=OLD['tb_storm2'])
# (choices waiting on the other tabs - Noah, Nov 28: "easy for me to find what choices I need to make") each a link there
NB7 = '515a4b2'
NB8 = 'f33bb91'   # (the same night: the compass\'s icons and the Tablet moves, on top of 515a4b2)
# ---- (your doc notes and picks of Nov 29, 03:30, and your answers: puzzles optional with a reward, the Spellsword dark blue armour and
# sheen, the triple-element look as a choice) built in 515a4b2
U('mv_alchemist', t='Alchemist: Reaping Arc, Black Pyre, Essence Distillation', st='ready', what='Your picks. Reaping Arc (light): the sweep catches every one of the dead in front of you. Black Pyre (heavy): a wall of shadowfire rises across your front and burns for 5 s, burning whatever crosses it. Essence Distillation (special): every 25 kills arm it, essence motes drift off each kill, and your next heavy is the great eruption.',
  how='Tester\'s Kit: the scythe at Tier I (light), II (heavy), III (25 kills, then a heavy).', look='The sweep; a burning wall in front of you for 5 s; after 25 kills, a far bigger eruption.', since=NB7)
U('mv_destruction', t='Destruction: Seeker Motes, Forking Beam, Arcane Familiar', st='ready', what='Your picks and note. Seeker Motes: one homing mote of magicka every 0.75 s, two from Tier I on, each to a different foe. Forking Beam (heavy): the ray forks to two more of the dead near what it hits. Arcane Familiar (Tier III): every 25 kills a familiar orbits you for 15 s and adds a third mote.',
  how='Tester\'s Kit: the wand at base, I, II, III; hold the cast in a crowd.', look='Motes curving into the dead, one tap each 0.75 s; the beam splitting; a familiar circling you after 25 kills.', since=NB7)
U('mv_spellsword', t='Spellsword: Spellthrust, Spell Pillar, Spell Aegis', st='ready', what='Your picks (fire). Spell Aegis (Tier III): with the rapier drawn your block stops every blow; the 4th blow blocked bursts a nova of your element round you (6 s to come back).',
  how='Tester\'s Kit: the rapier at Tier III; block four hits from the dead.', look='No damage while blocking; on the 4th blow a ring of fire (or your element) throws them back.', since=NB7)
U('mv_summoner', t='Summoner: Radiant Strike, Pillar of Dawn, Radiant Orbit', st='ready', what='Your picks. Radiant Orbit (Tier III): with the staff drawn, three orbs of sunlight circle you and burn whatever they touch.',
  how='Tester\'s Kit: the staff at Tier III, drawn, in a crowd.', look='Three gold orbs circling you, burning and knocking back the dead they hit.', since=NB7)
F('cw_realfire', 'classes', 'Real fire on the Shadowflame Scythe and the Sunfire staff', 'ready', 'Your notes: "should look like real purple fire not pulses or waves" and the Summoner\'s looks "too shapey ... a bunch of circles". Both are now Skyrim\'s own filmed flames (with Ultimate HD Fire Effects), violet on the scythe and gold on the staff, standing up all along the edges, each turned to you; no waves. The doc draws them the same way, with the fire\'s own light on the steel.',
  how='Look at the Alchemist scythe at Tier II and III, and the Summoner staff at Legendary, in first and third person.', look='Licking violet flames along the blade; gold flames off both heads of the staff.', since=NB7)
F('cw_trinity', 'classes', 'A sixth Destruction look: the Elemental Trinity', 'idea', 'Your note: "a triple elemental version like frost fire and lightning intertwined". Added as a choice (your answer): fire, frost mist and crawling lightning together along the wand. Pick it in Weapons > Class weapons to put it in the game; your look stays o1 until then.', since=NB7)
F('cw_solid', 'classes', 'Every model of ours solid, less shiny', 'ready', 'Your note: "Our model looks see through ... make sure every weapon model we make are solid objects ... the textures are too shiny." Every open edge of our weapons is now capped closed, and the steel shines less, in the game and the doc.',
  how='Look at the wand, the rapier, the staff, the Soulcaller\'s Staff and the hip swords up close from every side.', look='No see-through holes; duller steel.', since=NB7)
F('fl_cork', 'flasks', 'Every flask burns with the cork flame', 'ready', 'Your picks: Blood, Fire, Frost, Poison, Shock and Sun flasks all with the flame at the cork, the nova impact and the swirling liquid at half size; the Philosopher keeps its wisp.',
  how='Throw each flask at the dead.', look='A small flame at the cork, a nova where it lands, the liquid swirling.', since=NB7)
F('ar_blue', 'armour', 'Spellsword dark blue, Destruction light blue', 'ready', 'Your notes and answer: the Spellsword set dark blue, armour and sheen; the Destruction set\'s sheen light blue.',
  how='Wear each set at each tier.', look='A dark blue Spellsword set with a blue sheen; a light blue sheen on the Destruction set.', since=NB7)
F('ui_death3', 'hud', '"Press Any Key To Continue"', 'ready', 'Your note: the death screen says "Press Any Key To Continue"; any key, button or click goes on.',
  how='Die once with the keyboard, once with the controller.', look='"Press Any Key To Continue"; any key or button carries on.', since=NB7)
F('ui_quests4', 'hud', 'White lines between quests', 'ready', 'Your note: the lines between the quests white.',
  how='Open the journal\'s Quests.', look='White lines between the quests.', since=NB7)
F('ui_compass4', 'hud', 'Every map icon on the compass, once discovered', 'ready', 'Your note and clarification: every one of Skyrim\'s map icons on the compass once it is on your map (none before), out to about 570 m (cities further); our Echo Altars and the Tablet as before. Whether the altars should also wait until found is a question in Now > Decisions.',
  how='Walk out of a city you know into country you have not explored; then discover a new place.', look='Icons only for places on your map; a new one appears on the compass once you discover it.', since=NB8)
U('tb_moves3', st='ready', what='Your picks built for the Tablet weapons in the game today: Gravebell - The Toll (light) and Grave Toll (heavy: the slam tolls at once, stunning the dead within 5 m); Wyrmspine - Spine Sweep (light: the pike swept wide, every one in front struck and staggered) and its Shockwave; Eclipse - Frost and Sun (light) and Twilight Beam (heavy: a frost beam freezes a line of the dead, then a sun beam burns it). The rest wait on their weapons\' models.',
  how='Roll the Gravebell, Wyrmspine and Eclipse from the Tablet (or the Tester\'s Kit); light and heavy attacks into a crowd.', look='Heavy Gravebell: an instant toll; Wyrmspine light: everyone in front staggered; Eclipse heavy: a blue beam then a gold one through the line.', since=NB8)
F('ui_inv3', 'hud', 'The inventory\'s model centred and moving', 'building', 'Your note: the model centred, and if the weapon has animations it shows them. A question on what to show is in Now > Decisions.', since=NB7)
F('ui_mag3', 'hud', 'Magic previews like Skyrim\'s own', 'building', 'Your note: the magic model previews look like the base Skyrim element inventory models.', since=NB7)
F('ui_tab3', 'hud', 'Animated category icons', 'building', 'Your note: each category\'s icon animated to suit it, the magic tab a high-quality magical one.', since=NB7)
U('ui_statbars', t='The stat bars: remade on yours', what='Your note (Nov 29 morning): "The current health bar still looks better than those ones." The three remade on yours: the same plate, sizes and places, the shout still in the rim - A Tempered (finer iron, glowing bar edges, numbers on magicka and stamina, a shout keystone), B Dragonbone (bone horns at the points, spines along the top, a claw-mark medallion for the shout), C Word Wall (dragon script cut in the plate, the shout\'s three words lighting as it comes back). Yours is shown beside them, drawn as the game draws it, to keep if you like it best.')
U('pz_bo3', st='building', what='Your picks: Riverwood soul chests (15 kills each), Falkreath graves, Markarth pylons, Morthal lily pads, Riften skulls, Solitude ravens, Whiterun sap, Windhelm defend, Winterhold lens, Dawnstar candles (6). Your answer: each is optional, with a reward - the reward is a question in Now > Decisions.')
U('mv_real', st='building', what='Your picks for every weapon, and your answer: we make our own animations, modelled on your picks, so nothing else is needed. Staffs and wands point where they fire; the Javelin keeps its throw.')
NB9 = 'd331bd6'
# ---- (your doc notes and answers of Nov 29 afternoon, and "all the stuff 1-7 in what else needs to be done") built in d331bd6
F('cw_livingflame', 'classes', 'The Alchemist: one living flame, Tier II to Legendary', 'ready', 'Your note: "The flame look should be one living flame on the blade and tier 2-legendary look the same. Legendary should look the most expressive." Shadowflame is now one row of Skyrim\'s filmed flames packed so close along the blade they burn as one sheet; Tier II, III and Legendary show that same flame, and Legendary burns it twice over, brighter. In the doc the flames share one field of fire, so they move as one.',
  how='The scythe at Tier II, III and Legendary.', look='One violet flame along the whole blade; at Legendary, bigger and brighter.', since=NB9)
F('cw_fumes', 'classes', 'Alchemist\'s Fumes (the Smoke made its own)', 'idea', 'Your answer: toxic fumes. The Alchemist\'s second look is now a green-violet poison vapour curling off the blade, spores drifting from it - nothing like the Shadowflame. Pick it in Weapons > Class weapons to wear it.', since=NB9)
F('cw_sselements', 'classes', 'The Spellsword: its look in each element, a clear ladder', 'ready', 'Your note: "The look from base-legendary [too] similar and the spellsword should have a different look depending on what element the spell on the other hand is." The rapier already changes its look by the spell in your other hand - the workshop now shows each (No spell, Fire, Frost, Shock, Sun, Arcane) with its own buttons. Every element is a ladder: Tier I its skin, Tier II a bright line along the edge, Tier III the element itself (one living flame for fire, ice needles and frost for frost, crawling lightning for shock, sunfire and rays for sun, wisps for arcane), Legendary its second look laid over. Your picks are now kept per element.',
  how='The rapier with a fire, a frost and a shock spell in your other hand, at each tier.', look='Each element plainly its own; each tier plainly more than the last.', since=NB9)
F('cw_trinity2', 'classes', 'The Elemental Trinity: now in the ladder', 'idea', 'Your note: "I don\'t see the fire, frost, and lightning look on the [Carian] wand." The ladder only showed three looks, so the sixth never appeared - it now has its own row, second. It is also wound tighter: a denser flame, stronger frost and lightning. Pick it to put it in the game.', since=NB9)
F('ui_bars_a', 'hud', 'The stat bars: A, Tempered', 'ready', 'Your pick. Your bars finished more finely: the iron shaded with a fine inner rim; a glow, a bevel and a bright leading edge on each bar; magicka and stamina show their numbers while they\'re down; bronze diamonds where the bars meet; a keystone at the top of the rim, frost-bright when your shout is ready.',
  how='Take a hit, cast, sprint and shout.', look='The numbers on magicka and stamina appear only while they\'re down; the keystone lights when the shout comes back.', since=NB9)
F('ui_compass5', 'hud', 'The Echo Altars and the Tablet on the compass once found', 'ready', 'Your answer: they show only once their city is discovered, like every other map icon.', how='Start a new game and look at the compass before and after finding a city.', look='No altar or Tablet on the compass until its city is found.', since=NB9)
U('ui_inv3', st='ready', what='Your note and answer: the model centred, and its look moving on it. The item\'s own model now turns about its middle, not its grip, and a weapon of ours wears its look on it (a class weapon as you hold it, at its tier).',
  how='Open the inventory on a weapon of ours, a Tablet weapon and one of Skyrim\'s.', look='The model centred in its space; ours glowing with their look.')
U('ui_mag3', st='ready', what='Your note: "the magic model previews needs to look like the base skyrim element inventory models." In the game the spell\'s model is Skyrim\'s own (the 3D the magic menu turns), now large; the workshop\'s preview is drawn to look like it - a ball of crackling lightning for Chain Lightning.',
  how='Open Magic on a spell of each element.', look='Skyrim\'s own spell model, large, at the bottom right.')
U('ui_tab3', st='ready', what='Your note: the Tab menu\'s signs are alive - Skills\' bars rising in turn, the Items pack swaying with a coin flashing out, the Map\'s route drawing itself under a swinging needle, and Magic an arcane circle turning round a living flame with sparks orbiting it. (The workshop\'s mock now shows the game\'s four: Skills, Items, Map, Magic.)',
  how='Press Tab and look at each medallion; hover each.', look='Each sign moving; Magic the richest.')
U('pz_bo3', st='ready', what='Your picks and answers: ten optional puzzles, 10,000 Cursed Essence each, once a game. Each wakes when you come near a found city\'s Echo Altar, its task in the tracker (no pop-ups): Riverwood\'s soul chests (15 kills each), Whiterun\'s sap (three carries), Solitude\'s seven ravens, Windhelm\'s flame (carry it, hold the altar 60 s), Markarth\'s pylons and lifts, Riften\'s five skulls (seen only under your aim), Falkreath\'s graves, Morthal\'s lily pads, Dawnstar\'s six candles, Winterhold\'s crystals. Their pieces are our altar stones, crystals, flames and lights, set round each altar - their places are a first guess and may want moving once you\'ve walked them.',
  how='Walk to a city you\'ve found and go near its Echo Altar; follow the tracker\'s line.', look='The pieces round the altar; 10,000 essence when it\'s solved.')
U('cw_rapiershock', st='ready', what='The rapier\'s shock look rebuilt as a ladder: a charged edge at Tier II, crawling lightning at Tier III, Live Wire laid over at Legendary.', how='A shock spell in your other hand, the rapier at each tier.', look='Lightning crawling along the blade from Tier III.')
U('cw_radiant', st='ready', what='Pillar of Dawn, your pick for the quarterstaff\'s heavy, built in 515a4b2.', how='A heavy attack with the quarterstaff.', look='A pillar of dawn light where you strike.')
U('fl_rest', st='ready', what='Every flask now bursts with the nova and burns with the cork flame (your picks), built in 515a4b2.', how='Throw each flask.', look='The nova where it lands.')
U('cw_onemodel', st='ready', what='Your picks - the Dragon Priest scythe, our own quarterstaff, wand and rapier - in the game, our own models made solid.', how='Pick each class and climb its tiers.', look='One model through every tier.')
U('mv_real', st='building', what='Your answer: all at once, our own animations. Most of your picks are Skyrim\'s own swings (the one- and two-handed sets, the bow, the fists) - the game already plays those, nothing needed. The staffs and wands cast pointing where they fire, and the Javelin throws, as now. Our own quarterstaff and pike sets come next with our animation writer; one question first in Now > Decisions.')
NB10 = '4c2537e'
# ---- (your doc notes of Nov 29 evening) built in 4c2537e
F('cw_oneflame', 'classes', 'One flame over the whole blade, flowing to the tip', 'ready', 'Your note on the Alchemist, the Summoner and the Spellsword\'s fire: "one flame covering the whole blade moving towards the blades tip. It should not be a bunch of different fire pieces." Each is now one sheet of fire standing out of the whole edge - fanned round it so it\'s a flame from every side - its tongues flowing tipward end to end, the steel burning faintly under it. The scythe\'s Legendary burns it twice over.',
  how='The scythe, the quarterstaff (Legendary) and the rapier with a fire spell, at each tier.', look='One flame along the whole edge, flowing toward the tip - no separate pieces.', since=NB10)
F('cw_wandtip', 'classes', 'The Carian Wand: one mist, brighter each tier, a glowing tip', 'ready', 'Your note: "one flame covering the whole blade moving towards the blades tip and gets brighter through the tiers remember to add the glowing tip on this new wand model that pulses lightly each cast with the cast sound effect." Glintstone Mist now wraps the whole wand, flowing to its tip; the wand wears all of it from Tier I and grows brighter each tier; a glowing star sits on the tip and swells with each cast, as the cast sounds.',
  how='Cast with the wand at each tier.', look='A purple mist wrapping the wand, brighter each tier; the tip\'s star pulsing with each cast.', since=NB10)
F('cw_ssbolt', 'classes', 'The Spellsword: one bolt hilt to tip, a holy glow that grows', 'ready', 'Your notes: shock "real lightning moving from the hilt to the blade tip as one piece"; sun "a holy glow that grows through the tiers". Storm-Bound is now one bolt the length of the blade, crackling; Sun-Bound is a holy golden glow - no flames - growing each tier. Your per-element picks are in: Arcane wears Mana Edge with Arcane-Bound over it at Legendary.',
  how='The rapier with a shock, a sun and an arcane spell in your other hand, at each tier.', look='One bolt down the blade; a golden glow growing; arcane beads along the edge.', since=NB10)
U('rl_abilities', st='building', what='Your answer: keep the relics\' moves as they are, their effects redone on the element kits. Next.')
U('pz_bo3', what='Your picks and answers: ten optional puzzles, 10,000 Cursed Essence each, once a game. Each wakes when you come near a found city\'s Echo Altar, its task in the tracker (no pop-ups): Riverwood\'s soul chests (15 kills each), Whiterun\'s sap (three carries), Solitude\'s seven ravens, Windhelm\'s flame (carry it, hold the altar 60 s), Markarth\'s pylons and lifts, Riften\'s five skulls (seen only under your aim), Falkreath\'s graves (they light in turn - your answer), Morthal\'s lily pads, Dawnstar\'s six candles, Winterhold\'s crystals. Their pieces stand round each altar - their places are a first guess and may want moving once you\'ve walked them.')
WAITING = [
    dict(tab='now', sub='decisions', where='Now > Decisions', what='The animation test', about='When you\'re home: draw a bow in first person and jump - tell me if the jump is slow and smooth.'),
    dict(tab='weapons', sub='classes', where='Weapons > Class weapons, tier looks', what='One flame, one bolt, the wand\'s tip', about='The fire looks are one flame flowing to the tip; the wand brighter each tier with its glowing tip.'),
    dict(tab='lore', sub='puzzles', where='Lore > Puzzles', what='The puzzles are in', about='Each optional, 10,000 Cursed Essence. Walk them and tell me where a piece should stand instead.'),
]
NB11 = 'bb017e8'
F('cw_wandthin', 'classes', 'The Carian Wand\'s mist thinner', 'ready', 'Your note: "Looks fantastic but make the effect thinner so it aligns with the wand shape better." The mist now hugs the wand, half as wide.',
  how='Draw the wand at each tier.', look='The mist close round the wand, following its shape.', since=NB11)
U('wd_javlook', what='Your pick (Nov 29 evening): Elemental Edge with Wyrm Ember laid over it, in the element of the spell in your other hand - fire orange, frost ice-blue, shock violet-blue. (It had Dragonfire over it before.)')
LATEST = dict(build=NB11, when='Nov 29, evening', title='Your doc notes: one flame over the whole blade, one bolt, the wand\'s glowing tip', changes=[
    'The Alchemist\'s, the Summoner\'s and the Spellsword\'s fire: one flame over the whole blade, flowing toward the tip - no separate pieces.',
    'The Spellsword\'s shock: one bolt hilt to tip. Its sun: a holy glow that grows each tier. Your per-element picks in.',
    'The Carian Wand: one mist wrapping it, brighter each tier, a glowing tip that pulses with each cast.',
    'The Carian Wand\'s mist thinner, hugging the wand; the javelin with Wyrm Ember over Elemental Edge in every element.',
    'Earlier today (d331bd6): the city puzzles, the Tempered bars, the Tab menu\'s signs, the inventory\'s model.',
])


# ------------------------------------------------------------------------------------------------ (Noah, Nov 29: "add one more trial to the echo alter
# that doesnt require killing enemies it should be a puzzle of some sort unique to each echo alter") each city's altar its own puzzle -
# two designs each, from that city's own place and story, to pick from; nothing to kill, and the night's dead leave you alone in it
PUZZLES = [   # (Nov 29, your note on every city: "give me another option for this that feels like bo3 zombies" - each city's third)
    ('Riverwood', [('stones', 'The River Stones', 'The altar chimes five notes; five flat stones in the river light up as they sound. Step on them in the order you heard - a wrong one and they go dark and the chimes start over, one note longer each time you get it right.'),
                   ('millwheel', 'The Mill\'s Runes', 'Four runes carved on the sawmill\'s wheel are out of turn. Turn the wheel (activate it) and set each rune under the altar\'s painting so the four read as the painting does.'),
                   ('soulchests', 'The Soul Chests (BO3)', 'Like Origins\' soul boxes: three carved chests open round the village, hungry. Kill the dead close to each until it has eaten 15 souls (your note) and snaps shut; when all three are full, their runes light the altar.')]),
    ('Whiterun', [('sap', 'The Gildergreen\'s Sap', 'Carry three lights of sap from the Gildergreen to the altar along its glowing roots; step off the roots and the light you carry dims and goes back to the tree.'),
                  ('banners', 'The Wind\'s Banners', 'Four banners on the Plains District\'s walls; the altar shows which way the wind blows. Turn each banner (activate it) to fly with the wind.'),
                   ('dragonheads', 'Feed the Stone Dragons (BO3)', 'Like Der Eisendrache: three stone dragon heads wake on Whiterun\'s walls. Kill the dead in front of each until it is fed and closes its jaws; then the skull in Dragonsreach opens and gives the altar its rune.')]),
    ('Solitude', [('refrain', 'The Bard\'s Refrain', 'The altar plays a four-note phrase on a lute; play it back on the four bells at the Bards College, in order. Each time, the phrase grows by one note, up to seven.'),
                  ('mirrors', 'The Blue Palace Mirrors', 'Three mirrors stand round the courtyard; turn each until the moonlight bounces from one to the next and onto the altar.'),
                   ('ravens', 'The Hidden Ravens (BO3)', 'Like BO3\'s hidden things to shoot: seven glowing ravens perch in hard-to-see places across the city. Shoot each with an arrow or a spell; each drops a feather, and the seven together free the altar.')]),
    ('Windhelm', [('shields', 'Ysgramor\'s Shields', 'Five clan shields hang in the Palace of Kings; the altar shows them in Ysgramor\'s order for a few seconds. Hang them back in that order on the altar\'s five hooks.'),
                  ('bells', 'The Frozen Bells', 'Five bells sheathed in ice round the Grey Quarter; the frost melts off them one by one. Ring each as it thaws, in the order they thawed.'),
                   ('defend', 'Hold Ysgramor\'s Flame (BO3)', 'Like a BO3 defend step: light the old brazier in the Palace of Kings, carry its flame to the altar, then hold the altar for 60 s while a horde pours in. Let the dead touch the flame and it goes out.')]),
    ('Markarth', [('dials', 'The Dwemer Lock', 'Three Dwemer dials beside the altar, each with eight symbols; three clues carved on the altar point to one symbol each. Set the three and the lock opens.'),
                  ('steam', 'The Steam Valves', 'Steam pipes run under the city; turn five valves so the steam reaches the altar and nowhere else - a wrong turn vents it with a hiss.'),
                   ('pylons', 'The Dwemer Pylons (BO3)', 'Like Ascension\'s landers: shock three Dwemer pylons with lightning (a spell or a weapon) to power their lifts, then ride the three lifts in order before they power down again.')]),
    ('Riften', [('lockbox', 'The Guild\'s Lockbox', 'A warded lockbox on the altar: turn its dial and listen - the tumbler hums louder as you near each number. Find the three numbers.'),
                ('canal', 'The Canal Lanterns', 'Six lanterns along the canal; their reflections show a pattern on the altar. Light and put out lanterns until the water shows the same.'),
                   ('skulls', 'The Skeever Skulls (BO3)', 'Like BO3\'s hidden collectibles: five skeever skulls glow only when you aim at them, hidden round the canals and rooftops. Shoot all five within one night.')]),
    ('Falkreath', [('graves', 'The Graveyard\'s Names', 'The altar carries a word; four graves in the Hall of the Dead\'s yard begin with its letters. Lay a candle on each, in the word\'s order.'),
                   ('fog', 'The Wisps in the Fog', 'Fog rolls in; a wisp of light leads you, but three false wisps flicker off it. Follow the true one (it never flickers) to a rune hidden in the trees, and bring it back.'),
                   ('thief', 'The Phantom Thief (BO3)', 'Like a BO3 runner step: a phantom child snatches the altar\'s rune and runs for the woods, leaving a trail of light. Chase it down and kill it before it reaches the trees, or it hides the rune until the next night.')]),
    ('Morthal', [('lilypads', 'The Swamp Lights', 'Wisps blink over the swamp in a pattern; step on the lily-pads under them in the same pattern. Miss one and you sink to your knees and start again.'),
                 ('reflection', 'The True Reflection', 'Four shimmering doubles of the altar rise from the marsh; only one casts a reflection in the water. Find it and touch it.'),
                   ('cauldron', 'The Witch\'s Brew (BO3)', 'Like BO3\'s part drops: three glowing swamp dead each carry a reagent. Kill them, bring the three to the old cauldron, and pour the brew onto the altar while the dead come for you.')]),
    ('Dawnstar', [('candles', 'The Nightmare\'s Candles', 'A dream shows the order candles go out; six candles round the altar (your note). Snuff them in that order - a wrong one and they all light again.'),
                  ('stars', 'The Star Chart', 'Three stone rings on the altar carry the stars; turn them until the constellation on the altar matches tonight\'s sky over Dawnstar.'),
                   ('totems', 'The Dream Totems (BO3)', 'Like Shadows of Evil\'s rituals: four totems ring the town. Kill the dead inside each totem\'s circle until it is fed, then Shout at it; the four in order wake the altar.')]),
    ('Winterhold', [('lens', 'The College\'s Lens', 'Three focusing crystals on the cliff; turn each so a beam of magicka passes through all three and strikes the altar.'),
                    ('tiles', 'The Frozen Rune', 'A rune broken into nine ice tiles, one missing: slide them back into the rune (a sliding puzzle) before the frost seals them.'),
                   ('cores', 'The Frozen Cores (BO3)', 'Like the Eisendrache bow quests: freeze three wisps over the cliffs with frost, carry each frozen core to the College\'s broken lens, and fight off the wave that comes as each is set in place.')]),
]

# ------------------------------------------------------------------------------------------------ the class weapons: one model each (his pick)
CLASSES = [
    dict(id='alchemist', lk='alch', name='Alchemist', weapon='Shadowflame Scythe', now='Forsworn at Tier I, Falmer II, Dwarven III, Dragon Priest Legendary',
         cands=[dict(key='cls_forsworn_alch', name='Forsworn scythe', src='Built from Skyrim\'s Forsworn axe and sword (ours)'),
                dict(key='cls_falmer_alch', name='Falmer scythe', src='Built from Skyrim\'s Falmer axe and longsword (ours)'),
                dict(key='cls_dwarven_alch', name='Dwarven scythe', src='Built from Skyrim\'s Dwarven battleaxe and greatsword (ours)'),
                dict(key='cls_dragonpriest_alch', name='Dragon Priest scythe', src='Built from a Dragon Priest staff and dagger (ours)')]),
    dict(id='summoner', lk='radiant', name='Summoner', weapon='Void Staff', now='Steel, Ebony, Daedric, Dragonbone by tier (Animated Armoury)',
         cands=[dict(key='cls_steelstaff_radiant', name='Steel quarterstaff', src='Animated Armoury - to be rebuilt from Skyrim\'s meshes'),
                dict(key='cls_ebonystaff_radiant', name='Ebony quarterstaff', src='Animated Armoury - to be rebuilt from Skyrim\'s meshes'),
                dict(key='cls_daedricstaff_radiant', name='Daedric quarterstaff', src='Animated Armoury - to be rebuilt from Skyrim\'s meshes'),
                dict(key='cls_dragonbonestaff_radiant', name='Dragonbone quarterstaff', src='Animated Armoury - to be rebuilt from Skyrim\'s meshes'),
                dict(key='cw_staff', ours='cls_ebonystaff_radiant', name='Ebony quarterstaff - ours', src='Your pick, rebuilt from Skyrim\'s Ebony Battleaxe: its haft drawn out, its collar and spike capping both ends (in the game from this build)')]),
    dict(id='destruction', lk='carian', name='Destruction', weapon='Carian Wand', now='Steel, Stalhrim, Glass, Daedric by tier (Fulcimentum)',
         cands=[dict(key='cls_steelwand_carian', name='Steel wand', src='Fulcimentum - to be rebuilt from Skyrim\'s meshes'),
                dict(key='cls_stahlrimwand_carian', name='Stalhrim wand', src='Fulcimentum - to be rebuilt from Skyrim\'s meshes'),
                dict(key='cls_glasswand_carian', name='Glass wand', src='Fulcimentum - to be rebuilt from Skyrim\'s meshes'),
                dict(key='cls_daedricwand_carian', name='Daedric wand', src='Fulcimentum - to be rebuilt from Skyrim\'s meshes'),
                dict(key='cw_wand', ours='cls_daedricwand_carian', name='Daedric wand - ours', src='Your pick, rebuilt from Skyrim\'s Daedric Greatsword: its grip, its guard as the crown, the point of its blade (in the game from this build)')]),
    dict(id='spellsword', lk='ss_none', name='Spellsword', weapon='Spellbound Rapier', now='Steel, Ebony, Daedric, Dragonbone by tier (Animated Armoury)',
         cands=[dict(key='cls_steelrapier_ss_none', name='Steel rapier', src='Animated Armoury - to be rebuilt from Skyrim\'s meshes'),
                dict(key='cls_ebonyrapier_ss_none', name='Ebony rapier', src='Animated Armoury - to be rebuilt from Skyrim\'s meshes'),
                dict(key='cls_daedricrapier_ss_none', name='Daedric rapier', src='Animated Armoury - to be rebuilt from Skyrim\'s meshes'),
                dict(key='cls_dragonbonerapier_ss_none', name='Dragonbone rapier', src='Animated Armoury - to be rebuilt from Skyrim\'s meshes'),
                dict(key='cw_rapier', ours='cls_daedricrapier_ss_none', name='Daedric rapier - ours', src='Your pick, rebuilt from Skyrim\'s Daedric Greatsword: a one-hand grip, its guard drawn in, the blade narrowed and drawn out (in the game from this build)')]),
]

# ------------------------------------------------------------------------------------------------ the Tablet's lineup today (keep / cut / rework, his marks)
TABLET = [
    dict(id='stormtalons', cut='Your pick, Nov 29: claws out of the Tablet until our claws moveset exists', key='tab_stormtalons', name='Stormtalons', kind='Glass claws - worn', does='Every 3rd hit chains lightning to 2 more. Heavy: a lightning stun.'),
    dict(id='gravebell', key='tab_gravebell', name='Gravebell Mace', kind='Mace - worn', does='Every 5th hit tolls the bell, stunning the dead within 5 m.'),
    dict(id='riverstone', key='tab_riverstone', name='Riverstone Halberd', kind='Halberd - worn', does='Hits knock the dead back. Heavy: splits the ground in a line ahead.'),
    dict(id='cinderclaws', cut='Your pick, Nov 29: claws out of the Tablet until our claws moveset exists', key='tab_cinderclaws', name='Cinderclaws', kind='Ember claws - worn', does='Every swipe sets the dead burning. Heavy: a fan of embers.'),
    dict(id='frostmourn', key='tab_frostmourn', name='Frostmourn Rapier', kind='Rapier - worn', does='Thrusts slow the dead. Heavy: freezes a ring of the dead round you.'),
    dict(id='silverscythe', key='tab_silverscythe', name='Silver Reaping Scythe', kind='Scythe - worn', does='Every 4th hit: a silver flash that briefly slows the dead.'),
    dict(id='wyrmtooth', key='tab_wyrmtooth', name='Wyrmtooth Scythe', kind='Scythe - worn', does='Hits make the dead bleed. Heavy: a shockwave that staggers within 8 m.'),
    dict(id='lanternwick', key='tab_lanternwick', name='Rimewick Quarterstaff', kind='Quarterstaff - battered', does='Light: freezes the dead for 3 s. Heavy: a 10 m blizzard for 6 s.'),
    dict(id='talons', key='tab_talons', name='Talons of Woe', kind='Dragonbone claws - battered', does='Their bleed runs twice as deep; kills heal you a little.'),
    dict(id='wyrmspine', key='tab_wyrmspine', name='Wyrmspine Pike', kind='Pike - battered', does='Thrusts pierce 2 more in a line. Heavy: a shockwave within 8 m.'),
    dict(id='eclipse', key='tab_eclipse', name='Eclipse Edge', kind='Glass pike - battered', does='Hits alternate frost and sun. Heavy: an ice shockwave, then a sun shockwave.'),
    dict(id='wanderstar', key='', name='The Wandering Star', kind='Wand - battered', does='Hold to cast a gold star every 0.5 s that bounces to up to 4 of the dead.'),
    dict(id='bonereaper', key='tab_bonereaper', name='Bonereaper', kind='Scythe - battered', does='1 kill in 4 rises to fight for you for 20 s. (Its raise caused the round 20 crash - fixed.)'),
    dict(id='bloodmoon', key='tab_bloodmoon', name='Bloodmoon Scythe', kind='Scythe - battered', does='Hits drain blood to heal you. Heavy: drains everything it touches.'),
]


# ------------------------------------------------------------------------------------------------ new Tablet weapons to choose from (Nov 26 night)
# (Noah: "give me new weapon ideas in the tablet lineup ... that really depict Skyrim and Black Ops 3 zombies" - 12 to choose from)
# each: built from Skyrim's own meshes, an element from the kits, and a nod to a BO3 Zombies wonder weapon or box item
TABLET_NEW = [
    dict(id='fushammer', name='Voice of the Mountain', kind='Nordic warhammer', el='wind', base='Skyrim\'s Nordic warhammer with a Word Wall\'s carved dragon-script round its head',
         light='Every hit staggers the dead back a step.', heavy='FUS: a short roaring cone (5 m) that knocks down the dead in front of you.',
         special='Every 20 kills it charges a full FUS RO DAH: the next heavy hurls every one of the dead 12 m ahead off their feet - always stronger than a heavy (your note: light < heavy < special).', bo3='The Thundergun'),
    dict(id='jester', name='The Jester\'s Cane', kind='Daedric staff', el='arcane', base='The Wabbajack\'s shape, reshaped as a twisted cane with a grinning head',
         light='Each bolt rolls a random fate: the dead shrink to knee height, turn into a cheese wheel that rolls off and bursts, fight each other, or pop in confetti fire.',
         heavy='A wide burst that gives every one of the dead around you its own random fate.', special='Sheogorath laughs now and then.', bo3='The Wave Gun and the Shrink Ray'),
    dict(id='soulrender', name='Soulrender', kind='Daedric mace', el='spirit', base='A Daedric mace whose head is a cracked black soul gem',
         light='Every kill traps a soul: the gem fills and glows brighter.', heavy='With a full gem: a soul storm - the trapped souls rise as spectral warriors and fight beside you for 12 s.',
         special='The gem hums when it is full.', bo3='The Wrath of the Ancients (its charged shots)'),
    dict(id='chaurus', name='Chaurus Fang', kind='Falmer sword', el='poison', base='A Falmer sword edged with chaurus chitin and dripping venom',
         light='Hits poison the dead.', heavy='A spray of venom in a cone.', special='The poisoned dead burst into acid when they die, poisoning the ones beside them - a chain through a crowd.', bo3='The Apothicon Servant\'s chain kills'),
    dict(id='piston', name='Dwemer Piston Lance', kind='Dwarven spear', el='earth', base='A Dwarven spear on a Centurion\'s piston, steam venting from its joints',
         light='Thrusts with a hiss of steam that staggers.', heavy='The piston fires: a spike punches through a line of the dead and pins them to the ground for 4 s.',
         special='Steam bursts from it on every heavy.', bo3='The Ragnarok DG-4 (pinning the horde)'),
    dict(id='bound', name='Mace of the Bound', kind='Daedric mace', el='shadowfire', base='The Mace of Molag Bal\'s spiked head on a Daedric haft',
         light='Hits brand the dead with a violet mark.', heavy='A slam that brands every one of the dead within 6 m.', special='A branded one that dies bursts into violet shadowfire, burning the dead around it.', bo3='The Kraken / the Thundergun\'s mass kills'),
    dict(id='aetherium', name='Aetherium Disc Blade', kind='Dwemer glaive', el='arcane', base='Dwemer metal round a glowing Aetherium core, a round blade',
         light='A spinning slash.', heavy='Thrown: the blade hovers ahead of you and spins through the dead for 5 s before flying back.', special='Its core lights the dead it cuts in blue.', bo3='The Apothicon Sword\'s spinning attack'),
    dict(id='bloodbite', name='Harkon\'s Bloodbite', kind='Vampire dagger', el='blood', base='A vampire\'s curved dagger with a blood-red gem',
         light='Fast stabs that drain a little health.', heavy='A cloud of bats bursts from you and tears at the dead around you for 4 s.', special='Kills leave blood orbs that heal you when you walk through them.', bo3='The Vril device\'s life drain'),
    dict(id='whisper', name='Whisper Edge', kind='Ebony sword', el='shadowfire', base='An Ebony sword wrapped in shadow, like the Ebony Blade',
         light='Kills make you unseen for 2 s: the dead lose you.', heavy='Shadow step: you blink 8 m forward through the dead, cutting every one you pass.', special='The blade whispers when it kills.', bo3='Who\'s Who and the Apothicon Sword\'s lunge'),
    dict(id='giantclub', name='Giant\'s Toe Club', kind='Giant\'s club', el='wind', base='A giant\'s club, a mammoth toe bound to its head',
         light='Every hit sends one of the dead flying into the sky.', heavy='A ground stomp that knocks down every one of the dead within 8 m.', special='Yes - the famous giant launch.', bo3='The Ragnarok DG-4\'s slam'),
    dict(id='sweetroll', name='Sweetroll of the Damned', kind='Throwable (5 throws)', el='fire', base='Skyrim\'s own sweet roll with a lit fuse built into it',
         light='Throw it: it sings a little Nord tune, and every one of the dead nearby runs to it.', heavy='-', special='After 6 s it explodes in a fireball. Someone always steals it first.', bo3='The Monkey Bomb'),
    dict(id='atronach', name='Lil\' Atronach', kind='Throwable (3 throws)', el='fire', base='A soul gem holding a tiny Flame Atronach',
         light='Throw it: a knee-high Flame Atronach pops out and spins, blasting the dead around it with fire for 10 s.', heavy='-', special='It dances when it\'s done.', bo3='Li\'l Arnie'),
]

# (Nov 26 late: "add the tablet suggested and give me more new ones") - 12 more, none like the five you said no to
TABLET_NEW2 = [
    dict(id='dagon', name='Razor of Dagon', kind='Daedric dagger', el='shadowfire', base='A Daedric dagger, its blade a sliver of Mehrunes Dagon\'s Razor',
         light='Quick cuts; 1 in 8 hits slays one of the ordinary dead outright.', heavy='A rending slash that cuts every one of the dead in a 6 m line.', special='Slain ones split apart in violet fire.', bo3='Insta-Kill'),
    dict(id='apocrypha', name='Grasp of Apocrypha', kind='Black Book (held)', el='poison', base='A Black Book of Hermaeus Mora, open in your hand',
         light='A tentacle lashes up from the ground at the one you aim at.', heavy='A ring of tentacles bursts round you and drags the dead within 6 m under for 5 s.', special='The book whispers in Hermaeus Mora\'s voice.', bo3='Revelations\' Apothicon tentacles'),
    dict(id='azura', name='Azura\'s Fallen Star', kind='Throwable (3 throws)', el='spirit', base='A shard of Azura\'s Star, dusk-light inside',
         light='Throw it: it hangs in the air and pulls every one of the dead near it into a spinning knot, then bursts.', heavy='-', special='The ones it takes leave their souls as motes that drift to you.', bo3='The Gersh Device'),
    dict(id='skyforge', name='Skyforge Thunder Maul', kind='Skyforge warhammer', el='shock', base='A Skyforge steel warhammer, its head ringed with copper and storm-glass',
         light='Hits arc to 2 more of the dead.', heavy='Calls lightning down on up to 5 of the dead around you.', special='Thunder rolls over the city when it strikes.', bo3='The Storm Bow (Kimat\'s Bite)'),
    dict(id='spriggan', name='Spriggan\'s Heartroot', kind='Living wood mace', el='poison', base='A gnarled mace of spriggan heartwood, its knot glowing green',
         light='Hits heal you a little.', heavy='Roots burst from the ground and hold every one of the dead within 6 m for 4 s.', special='Swarms of glowing insects circle it.', bo3='Zetsubou\'s KT-4 and its plants'),
    dict(id='eggsac', name='Frostbite Egg Sac', kind='Throwable (4 throws)', el='poison', base='Skyrim\'s own frostbite spider egg sac, baseball-sized in the palm',
         light='Throw it: it bursts into webs that stick the dead in place for 6 s while spiderlings bite them.', heavy='-', special='Webbed ones take double damage.', bo3='Widow\'s Wine'),
    dict(id='tusk', name='Tusk of the Herd', kind='Mammoth-tusk spear', el='wind', base='A spear with a mammoth\'s tusk for a head, bound in hide',
         light='Thrusts knock the dead down.', heavy='A stampede of ghostly mammoths tramples the street ahead.', special='The ground shakes as they pass.', bo3='The Thundergun\'s sweep, made Skyrim'),
    dict(id='hagraven', name='Hagraven\'s Fetish', kind='Throwable (3 throws)', el='shadowfire', base='A hagraven\'s feathered fetish of bones and twine',
         light='Throw it: it curses 3 of the dead - they turn and fight for you for 10 s.', heavy='-', special='They screech like hagravens while turned.', bo3='The GobbleGum "Turned"'),
    dict(id='soulcairn', name='Soul Cairn Lantern', kind='Lantern flail', el='spirit', base='A Soul Cairn lantern on a chain, a trapped soul burning inside',
         light='Hits draw a thread of soul light from the dead.', heavy='Opens a rift to the Soul Cairn: spirits drag the dead near it down.', special='The lantern brightens with every soul.', bo3='The Apothicon portals'),
    dict(id='stalhrim', name='Stalhrim Shatter Axe', kind='Stalhrim war axe', el='frost', base='A Stalhrim war axe, deathly cold to hold',
         light='Hits freeze the dead; a frozen one hit again shatters and freezes the ones beside it.', heavy='A cleave that freezes a cone in front of you.', special='Frost creeps over your gauntlet.', bo3='The Staff of Ice (Ull\'s Arrow)'),
    dict(id='daedraheart', name='Daedra Heart Flail', kind='Flail', el='fire', base='A flail with a burning daedra heart for a head',
         light='Hits burn.', heavy='Slams the heart down: a crack of magma runs ahead, burning a line of the dead.', special='The heart still beats.', bo3='The Staff of Fire (Kagutsuchi\'s Blood)'),
    dict(id='wardshield', name='Dragonguard Ward-Shield', kind='Shield (left hand)', el='holy', base='A Blades\' dragonguard shield with a ward glowing in its face',
         light='Hold it up: the dead can\'t hit you from the front.', heavy='A shield charge that flings the dead in your path.', special='It breaks after enough hits - the Tablet gives a fresh one.', bo3='The Rocket Shield'),
]

# rarity (Nov 26 late: "3 rarity weapons based on how strong their abilities are: Rare Blue, Purple Epic, Gold Legendary" -
# rarer rolls less often, his pick). These are my suggestion; he moves any of them in the workshop.
RARITY_DEFAULT = {
    'stormtalons': 'epic', 'cinderclaws': 'rare', 'frostmourn': 'rare', 'lanternwick': 'epic', 'wyrmspine': 'rare', 'eclipse': 'epic',
    'fushammer': 'legendary', 'soulrender': 'legendary', 'chaurus': 'rare', 'bound': 'epic', 'giantclub': 'rare', 'sweetroll': 'epic', 'atronach': 'epic',
    'dagon': 'legendary', 'apocrypha': 'legendary', 'azura': 'epic', 'skyforge': 'epic', 'spriggan': 'rare', 'eggsac': 'rare', 'tusk': 'legendary',
    'hagraven': 'epic', 'soulcairn': 'epic', 'stalhrim': 'rare', 'daedraheart': 'epic', 'wardshield': 'rare',
}
ODDS_DEFAULT = {'rare': 60, 'epic': 30, 'legendary': 10}
ROLLS = [
    dict(id='reel', name='The Reel', about='The design we have now, remade: the glyph ring grinds round, ghostly weapons flicker in the centre like a reel slowing down, and the won one rises out of the face in its rarity\'s light.'),
    dict(id='pillar', name='Pillar of Light', about='BO3\'s box beam: a column of the rarity\'s light shoots into the sky from the Tablet; the weapons flick up inside it, faster then slower, and the won one hangs in the beam.'),
    dict(id='wheel', name='The Wheel', about='The weapons circle the Tablet on a ring of runes, spinning fast and easing to a stop with the won one in front; it floats in to you.'),
    dict(id='storm', name='Soul Storm', about='Your pick, remade from your note: a dimmer vortex of souls rises off the Tablet with the weapons tumbling in it. Its colour fades slowly from blue to purple to gold, then settles on the rarity rolled. The won one pulses lightly while it waits; left 10 s, it slowly fades away.'),
]

# ------------------------------------------------------------------------------------------------ decisions waiting for Noah
DECISIONS = [   # (every choice open for you, in one place - each moves to History > Decisions you've made at the next build)
    dict(id='animtest', sys='classes', q='Our own animations: on Nov 28 a test went in - the bow\'s jump, in first person, 1.6 times slower, written by our own writer. You haven\'t tried it yet (your answer) - when you\'re home: draw a bow in first person and jump. What do you see?',
         opts=[('slow', 'The jump is slow and smooth', 'The game reads our files: our own quarterstaff and pike sets can be made the same way.'),
               ('broken', 'It looks stiff or broken', 'The writer needs fixing first.'),
               ('normal', 'The jump looks normal speed', 'Our files aren\'t being read.')]),
]



# ------------------------------------------------------------------------------------------------ decisions you've made (Nov 27: "save the older ones I make"):
# the question, your answer, where you gave it, and what was done with it - kept here for good, newest first. A pick you make in the
# workshop moves here at the next build.
DECIDED = [
    dict(when='2026-11-29', sys='altars', q='Falkreath\'s graves: carve the letters, or the graves lighting in turn?', pick='Keep the graves lighting in turn', where='doc', done='As built in d331bd6.'),
    dict(when='2026-11-29', sys='relics', q='The relics\' abilities on the element kits: how?', pick='Keep their moves, only new effects', where='doc', done='Next build.'),
    dict(when='2026-11-29', sys='altars', q='The city puzzles are optional. What should solving one give?', pick='A large Cursed Essence payout - "like 10k cursed essence"', where='doc', done='10,000 Cursed Essence each, built.'),
    dict(when='2026-11-29', sys='classes', q='The Alchemist\'s Smoke looks too much like Shadowflame. Which way?', pick='Toxic fumes', where='doc', done='Alchemist\'s Fumes: green-violet poison vapour and spores.'),
    dict(when='2026-11-29', sys='classes', q='Lighting effects on the Summoner\'s looks in the game too?', pick='Only the flames\' own glow', where='doc', done='No extra light, in the game or the doc.'),
    dict(when='2026-11-29', sys='hud', q='The inventory\'s model: what should animate?', pick='Its look effect moving', where='doc', done='A weapon of ours wears its look on the inventory model.'),
    dict(when='2026-11-29', sys='hud', q='Should the Echo Altars and the Tablet wait until their city is found?', pick='Only once that city is discovered', where='doc', done='Built.'),
    dict(when='2026-11-29', sys='classes', q='Our own animations: which first?', pick='All at once', where='doc', done='Planned; one question first (the Nov 28 test).'),
    dict(when='2026-11-29', sys='classes', q='Animations from other mods: require them, make our own, or only Skyrim\'s?', pick='We make our own, modelled on your pick', where='doc', done='Planned: our own animation files for every weapon, from your Movesets picks.'),
    dict(when='2026-11-29', sys='altars', q='The city puzzles: needed to free the city, or optional?', pick='Optional, with a reward', where='chat', done='Built into the plan; the reward is your next question.'),
    dict(when='2026-11-29', sys='armour', q='"Dark blue" for the Spellsword: what changes?', pick='Armour and its sheen', where='chat', done='Both recoloured dark blue in 515a4b2.'),
    dict(when='2026-11-29', sys='classes', q='The triple-element look: in place of today\'s, or a choice?', pick='Add it as a choice', where='chat', done='The Elemental Trinity, a sixth Destruction look to pick.'),
    dict(when='2026-11-29', sys='world', q='Your light source: five to pick from, in place of the Light Orb.', pick='Your own: the Dragonborn Cloak - embers of fire round you, not dense enough to blind, an item to equip', where='doc', done='Built in the game in place of the Light Orb, and shown in Weapons > Light source.'),
    dict(when='2026-11-29', sys='altars', q='Freeing an Echo Altar: four ways.', pick='Kneel and lay a hand - any player, after the Dragon Priest and all trials', where='doc', done='Built: once the Dragon Priest falls, a hand on the altar frees the city, then the freeing as before; the preview is on the real Echo Altar.'),
    dict(when='2026-11-29', sys='classes', q='Three more moves for the wonders and the Tablet weapons too?', pick='Yes, all of them - 6 per tier (3 + 3 new)', where='doc', done='Every class weapon now has 6 designs for each of Light, Heavy and Special, all in its own element (the 3 off-element extras replaced). Every Tablet weapon in the lineup has 3 designs for each of its two moves (Tablet lineup > Each weapon\'s moves). The wonders already had 3 for each of their moves.'),
    dict(when='2026-11-29', sys='tablet', q='The Tablet\'s claws (Stormtalons, Cinderclaws) swing only with Animated Armoury. Until our own moveset has claws:', pick='Take them out of the Tablet', where='doc', done='Both out of the Tablet\'s roll and its wheel; their models and moves kept for when our claws moveset is made.'),
    dict(when='2026-11-29', sys='classes', q='Four-hit combos need MCO. Use MCO, or Skyrim\'s own chains?', pick='Skyrim\'s own chains only', where='doc', done='Our movesets are planned on Skyrim\'s own two- and three-swing chains; MCO is not required.'),
    dict(when='2026-11-29', sys='movement', q='The dodge is gone, so Left Ctrl is free. Where should Sneak go?', pick='Keep it on C', where='doc', done='Nothing changed: Sneak on C, Left Ctrl free.'),
    dict(when='2026-11-29', sys='menu', q='You failed "Button prompts gone" with no note: where do you still see prompts?', pick='"This was a mistake on my part they\'re gone so it should be a pass"', where='doc', done='Marked passed.'),
    dict(when='2026-11-29', sys='menu', q='You failed the Nov 27 small fixes with no note: which part?', pick='"I can\'t remember which test this was for so just put it back in the test list for me to confirm it"', where='doc', done='Back in To-Do > Test (Gold class cards, menu music, Slay the Undead).'),
    dict(when='2026-11-28', sys='classes', q='Our own movesets: how, and for which weapons?', pick='"Let\'s do the animation keyed by code for all the new weapon types and polish the base Skyrim ones"', where='chat', done='Step one built: our own reader and writer for Skyrim\'s animation files, and a first in-game test (the bow\'s jump, slowed). The plan and every set\'s progress: Weapons > Movesets. The scythe first.'),
    dict(when='2026-11-28', sys='movement', q='Remove the slide strike, close call and dodge?', pick='"Remove the slide attack and dodge freeze ... remove the dodge as well so it\'s just Omni movement and the slide carrying momentum"', where='chat', done='All three taken out; sprinting any way and the slide stay.'),
    dict(when='2026-11-28', sys='hud', q='The quest list\'s backing: B (an ember rule) or C (a straight fade)?', pick='B: ember rule', where='chat', done='A slim gold rule down the left of each quest, no dark area.'),
    dict(when='2026-11-28', sys='world', q='Which other mods stay required?', pick='Paragliding, the creature mods, the spell mods - and "Can we make our own moveset mod for our weapons instead of using animated armory?"', where='chat', done='Those required with Mihail\'s zombies; Animated Armoury optional; our own moveset written up as the next question.'),
    dict(when='2026-11-28', sys='classes', q='Which weapon models next?', pick='All of them: the Tablet\'s claws, pike and rapier, the Soulcaller\'s Staff, the class swords at the hip - "make them look even better ... more unique weapons"', where='chat', done='Frostmourn, Wyrmspine, the Soulcaller\'s Staff and the four hip swords ours; the claws wait on our own moveset.'),
    dict(when='2026-11-28', sys='combat', q='Combat: what next to make it flashier?', pick='Slow-mo last kill, weapon trails', where='chat', done='The night\'s last kill two seconds at a fifth with the view drawn in; a coloured trail behind every swing.'),
    dict(when='2026-11-28', sys='hud', q='"The UFL screen quality needs to be better": which screen?', pick='The HUD and the Echo Altar screen', where='chat', done='The countdown and every glow in the HUD sharp (no smeared copies), the tallies twice as fine and pointed, the altar\'s icons carved and its painting at its own shape.'),
    dict(when='2026-11-28', sys='hud', q='The quest list\'s black oval: what should replace it?', pick='Show me previews first', where='chat', done='Three previews in the In-game UI tab: A no backing, B an ember rule, C a straight fade.'),
    dict(when='2026-11-28', sys='armour', q='The female underwear fit', pick='Fitted cloth', where='chat', done='Flush on the skin on the skin\'s own bones, a soft mound over the nipples, straight across between the breasts and legs.'),
    dict(when='2026-11-28', sys='classes', q='After dying, what should loading back do about your class?', pick='Save after the gear', where='chat', done='The kit and set go into your pack before the class\'s save; a load gives back anything missing.'),
    dict(when='2026-11-28', sys='world', q='Removing the mods our mod doesn\'t use: how?', pick='List in workshop, I tick', where='chat', done='Every mod in Now > Mods: keep or take out; your ticks are moved aside at the next build.'),
    dict(when='2026-11-28', sys='world', q='The looks mods (Lux, water, grass, weathers, Community Shaders)', pick='Keep them', where='chat', done='Listed as Looks (keeping).'),
    dict(when='2026-11-28', sys='menu', q='Mod Configuration: when should only ours show?', pick='Hide the others now', where='chat', done='Only The Curse of Alduin in SkyUI\'s list from this build; ours brought up to date.'),
    dict(when='2026-11-28', sys='movement', q='On the keyboard, how should the dodge work (Left Alt is Skyrim\'s sprint)?', pick='Its own key: Left Ctrl', where='chat', done='Dodge on Left Ctrl; Sneak moved to C; Auto-move unbound.'),
    dict(when='2026-11-28', sys='menu', q='When WASD doesn\'t move you on the laptop, what else is true?', pick='Nothing responds at all; the PS5 controller was connected', where='chat', done='The first 40 keys in play are written to the log with what could stop them - to find it from your next test.'),
    dict(when='2026-11-28', sys='hud', q='The ring\'s Items opens Edge UI\'s inventory: what should this build do?', pick='Build ours now', where='chat', done='The ring, the journal (Quests, Stats, System) and the Inventory ours; Edge UI taken out (moved aside).'),
    dict(when='2026-11-28', sys='movement', q='The test file that hands out the glider', pick='Move file + remove feature', where='chat', done='Moved to _to_delete; the mod no longer reads it.'),
    dict(when='2026-11-28', sys='altars', q='How should the selected trial look?', pick='Ember frame', where='chat', done='A thin gold ring round the trial\'s seal, glowing and breathing.'),
    dict(when='2026-11-28', sys='menu', q='With the bottom-of-screen prompts gone, how should mouse players go back from a menu page?', pick='Right-click backs out', where='chat', done='Right-click (or Esc / B) backs out of every page and question; no BACK word.'),
    dict(when='2026-11-28', sys='hud', q='The Tablet weapon\'s uses meter: which look?', pick='A, a thin bar - "lined up next to the health bar on the left side of the screen so to the left of the Magika bar"', where='chat', done='Its name and uses over a thin rarity bar, just left of magicka.'),
    dict(when='2026-11-28', sys='hud', q='What should happen to the tallies when a new night starts?', pick='Cut in with sparks', where='chat', done='The new mark is cut in stroke by stroke, a white-hot tip throwing sparks.'),
    dict(when='2026-11-28', sys='hud', q='Tally marks: which texture?', pick='A Carved runes', where='chat', done='Grooves cut in stone with ember glowing inside (tools/tallytex.py).'),
    dict(when='2026-11-28', sys='hud', q='The Cursed Essence preview, in its old blue look', pick='Approve', where='workshop', done='In the game since 168adac.'),
    dict(when='2026-11-28', sys='hud', q='Which font should the whole UI use? (19 free ones shown next to Berserker)', pick='1 Philosopher', where='chat', done='Every word we draw is Philosopher (titles, words, numbers, subtitles, running text); it ships with the mod (SIL Open Font License).'),
    dict(when='2026-11-28', sys='hud', q='"Consistent among the entire UI": which text should use that one font?', pick='Everything', where='chat', done='Titles, menu words, numbers, subtitles and running text all in it.'),
    dict(when='2026-11-28', sys='hud', q='Berserker is Edge UI\'s (Iconian Fonts\' freeware, not ours to ship). Which font instead? (Macondo, Uncial Antiqua, Metamorphous, Almendra shown)', pick='"give me more options this is not the look im going for"', where='chat', done='19 more free fonts shown; you picked Philosopher.'),
    dict(when='2026-11-28', sys='hud', q='The subtitles "nordic like how Edge UI\'s subtitles looked": which font did you mean?', pick='Berserker - "but make sure the text font is consistent among the entire UI"', where='chat', done='See the font picks above.'),
    dict(when='2026-11-28', sys='menu', q='"In game, using keyboard and mouse does not work properly." What goes wrong?', pick='Menus ignore mouse, Switches to pad, Keys don\'t respond, Cursor wrong', where='chat', done='All four were the game flipping to the controller after every mouse move (your log); the controller now counts only when really used.'),
    dict(when='2026-11-28', sys='menu', q='In game, where should the keybinds section live?', pick='Both - our Settings page, and the MCM page kept in step', where='chat', done='The Esc menu\'s Settings opens our page (KEYBINDS among its tabs); the MCM shows the Curse\'s keyboard keys from the same file.'),
    dict(when='2026-11-28', sys='menu', q='The Keybinds section: which keys should it list and let you change?', pick='Ours + Skyrim\'s', where='chat', done='The Curse\'s keys and Skyrim\'s controls, keyboard & mouse and controller, all rebindable.'),
    dict(when='2026-11-28', sys='hud', q='Inventory: recoloured or remade?', pick='Remade - "make sure this includes the item models on the right side too there is a nice space under the weapon information on the right box"', where='workshop', done='The preview shows the item\'s 3D model in the right box under its stats; built with the everyday menus (step 4 of replacing Edge UI).'),
    dict(when='2026-11-28', sys='hud', q='The Cursed Essence and kill pops preview (gold, bottom right)', pick='Change - "use the current Cursed essence UI our old blue look and kill pops"', where='workshop', done='The blue soul and its flying motes, bottom right, with the gold kill pops kept.'),
    dict(when='2026-11-28', sys='menu', q='The Settings page preview', pick='Change - "make the tab words Graphics Display Gameplay ect centered with the screen and the Settings word"', where='workshop', done='Centred; KEYBINDS added as the fifth tab.'),
    dict(when='2026-11-28', sys='hud', q='Edge UI\'s HUD leftovers: compass, shout meter, quest and level-up notices, Activate prompts', pick='OK (each)', where='workshop', done='Approved as previewed - being built next, then the next group (the Esc menu and journal).'),
    dict(when='2026-11-28', sys='hud', q='Which group of Edge UI\'s screens should we start with?', pick='HUD leftovers', where='chat', done='Compass, shout meter, subtitles, quest and level-up notices, Activate prompts - previewed in the UI tab to approve.'),
    dict(when='2026-11-28', sys='hud', q='Edge UI still draws about 20 screens: how should we make ours?', pick='Workshop first', where='chat', done='Each screen previewed in the UI tab in Ember Tally; you approve or note it, then it is built.'),
    dict(when='2026-11-28', sys='hud', q='Can we remove Edge UI now that the main menu is ours?', pick='Replace, then remove', where='chat', done='Its screens remade one group at a time, then Edge UI taken out (its files moved aside, and the SkyUI / Untarnished UI files it replaced put back).'),
    dict(when='2026-11-27', sys='hud', q='Our LOAD page (every save: character, level, place, date, time played): what else should it have?', pick='The save\'s picture, Delete a save, Filter by character', where='chat', done='All three: the picture read from the save itself; Delete asked first and put aside in Saves\\Deleted; the characters in turn.'),
    dict(when='2026-11-27', sys='hud', q='Resolution, display mode and shadow quality only change when Skyrim restarts. How should those settings work?', pick='Save, apply next launch', where='chat', done='Saved at once into SkyrimPrefs.ini, each marked RESTART.'),
    dict(when='2026-11-27', sys='hud', q='The new SETTINGS page on the main menu: how should it be laid out?', pick='Tabs on one page', where='chat', done='GRAPHICS, DISPLAY, GAMEPLAY, CONTROLS, AUDIO across the top; LB / RB or Q / E switch them.'),
    dict(when='2026-11-27', sys='wonders', q='Alduin\'s Bane\'s heavy, the preview\'s white tornado pillar: where should it land, and who gets flung?', pick='In front, like the preview', where='chat', done='The pillar 3 m before you; the dead near it hurled away, the rest stagger.'),
    dict(when='2026-11-27', sys='armour', q='The Draugr cuirass\'s back flap that clips through your legs: what should happen to it?', pick='Cut it off', where='chat', done='The cuirass ends at the belt behind; the trousers show there.'),
    dict(when='2026-11-27', sys='armour', q='Which cut of the Black Mage legs should the Spellsword set wear?', pick='B: Trousers + greaves', where='chat', done='The trousers and greaves in the Draugr boots\' place, in the set\'s tier looks.'),
    dict(when='2026-11-27', sys='wonders', q='Your note on Alduin\'s Bane: "It\'s still the old version". What feels old?', pick='The heavy\'s white tornado - "Doesn\'t cast the tornado looking pillar from the preview and the light attack just does a fire explosion"', where='workshop', done='Both now as the Wonders page plays them: the white tornado pillar for the Heavy, Ash of Helgen (the fire pulled in, the embers\' mist) for the Light.'),
    dict(when='2026-11-27', sys='hud', q='The main menu\'s words: ours, centred under the title in Ember Tally, or Edge UI\'s?', pick='Our centred words', where='workshop', done='Drawn by us under the title; Edge\'s list hidden but still working for keys and pad.'),
    dict(when='2026-11-27', sys='armour', q='Which full-length legs should the Spellsword set wear?', pick='Black Mage legs', where='workshop', done='The Black Mage robe\'s trousers and greaves, fitted to your body (cut picked in chat).'),
    dict(when='2026-11-27', sys='armour', q='The Spellsword pants clip at the back and show your legs. What should replace them?', pick='Show me options', where='chat', done='The options are in Decisions waiting for you.'),
    dict(when='2026-11-27', sys='flasks', q='How much longer should the flask\'s spout be?', pick='1.5x as long', where='chat', done='Held and thrown flasks, the neck from the shoulder to the lip half again as long.'),
    dict(when='2026-11-27', sys='felldir', q='Felldir is silent until an altar is freed, yet the Whisper trial showed his riddle as speech. How to close the gap?', pick='Runes on the altar', where='chat', done='Before an altar is freed its riddle is carved on the stone: the quest line, the journal, the Codex, the trial\'s words.'),
    dict(when='2026-11-27', sys='summons', q='What should happen when you hit your own summon?', pick='Ignore your hits', where='chat', done='Your blows and spells pass harmlessly and they never turn on you.'),
    dict(when='2026-11-27', sys='classes', q='Reaping Arc threw a ball that burst 3 m ahead; the preview has no ball. Which?', pick='Match the preview', where='chat', done='A sweep in front of you; each of the dead caught gets your Shadowfire impact.'),
    dict(when='2026-11-27', sys='classes', q='What does the Carian wand\'s tap do before its Light unlocks?', pick='Glintstone Bolt from base', where='chat', done='The tap is always the Glintstone Bolt; the Ray waits for Tier II, Starfall for Tier III.'),
    dict(when='2026-11-27', sys='classes', q='At which tiers do each class\'s Light, Heavy and Special unlock?', pick='Light I, Heavy II, Special III', where='chat', done='In the game; the weapon cards list each move as it unlocks.'),
    dict(when='2026-11-27', sys='hud', q='The co-op screens: now or later?', pick='Later, with co-op testing', where='chat', done='Kept for the co-op test (In-game UI keeps them).'),
    dict(when='2026-11-27', sys='hud', q='The HUD, the altar menu and the menus: in one build or in parts?', pick='All in one build', where='chat', done='Build 4 (installed with build 3, a2ffc6b).'),
    dict(when='2026-11-27', sys='tablet', q='Soulrender: how many kills, how many warriors?', pick='10 kills, 3 warriors', where='chat', done='In build 3.'),
    dict(when='2026-11-27', sys='tablet', q='Grasp of Apocrypha: its power when?', pick='Every cast, every 5th ring', where='chat', done='In build 3.'),
    dict(when='2026-11-27', sys='tablet', q='The Dragonguard Ward-Shield: what happens to your right hand?', pick='Keep my right-hand weapon', where='chat', done='The shield goes in your left hand only (build 3).'),
    dict(when='2026-11-27', sys='tablet', q='How many uses does a Tablet weapon have?', pick='By rarity: 100/60/30', where='chat', done='Rare 100, Epic 60, Legendary 30 (build 3).'),
    dict(when='2026-11-27', sys='tablet', q='The Bonereaper\'s raise caused the round 20 crash (fixed). Keep it in the Tablet?', pick='Cut it now', where='workshop', done='Cut with the six others in the lineup (since 3938d82).'),
    dict(when='2026-11-27', sys='loading', q='Which music for the launch screen and main menu?', pick='Dragonborn (the main theme)', where='workshop', done='In the game since 3938d82.'),
    dict(when='2026-11-27', sys='hud', q='Keep the altar menu you have, or the new one (class painting, tab icons, every brew\'s icon)?', pick='The new one', where='workshop', done='The new Echo Altar menu in Ember Tally (build 4).'),
    dict(when='2026-11-27', sys='spells', q='What replaces Immolate (the Destruction fire spell at Tier III)?', pick='Fire Storm - then corrected: Immolate stays, Fire Storm replaces Inferno', where='workshop and your test', done='Immolate is back; Fire Storm takes Inferno\'s place in Walls (this build).'),
]

# ------------------------------------------------------------------------------------------------ each class's own moves (Nov 27: "how can we set up the unique
# abilities each class has? not all of them cast the same spells or powers like the tablet weapon pool" - "Own moves, like the
# Tablet": a Light, a Heavy and a Special that only that class has; the element kits only decide how they look; each tier stronger)
# each option: id, name, what it does, and the kit part its preview plays (role:design) with how you move (swing / slam / cast / hold)
def A(a, t=.2, d=None): return dict(k='act', a=a, t=t, **({'d': d} if d else {}))
def FX(t, role, opt, at='t0', size=1, el=None): return dict(k='fx', t=t, role=role, opt=opt, at=at, size=size, **({'el': el} if el else {}))
def R(t, who, r='elem', **kw): return dict(k='react', t=t, who=who, r=r, **kw)
def BOLT(t, to='t0', d=.35, curve=False, hit=None, frm='hand', size=1, el=None): return dict(k='bolt', t=t, to=to, d=d, curve=curve, hit=hit, **{'from': frm}, size=size, **({'el': el} if el else {}))
def ARC(t, frm, to, d=.3): return dict(k='arc', t=t, **{'from': frm}, to=to, d=d)
def SMALL(role='impact', opt='core', size=.6): return dict(role=role, opt=opt, size=size)
# each class's own moves: (id, name, what it does, the script its preview plays - the description, beat by beat)
CLASS_MOVES = {
    'alchemist': dict(el='shadowfire', why='The Alchemist turns the dead into fuel: brands, catalysts and transmutation.', moves=[
        ('light', 'Light attack', [
            ('reaping', 'Reaping Arc', 'A wide sweep that cuts every one of the dead in front of you and sets them smouldering in shadowfire; the burn stacks with each swing.',
             [A('swing', .2), FX(.32, 'impact', 'spark', 't0', .8), FX(.36, 'impact', 'spark', 't4', .7), FX(.4, 'impact', 'spark', 't2', .7), R(.34, 't0'), R(.38, 't4'), R(.42, 't2')]),
            ('catalyst', 'Catalyst Cut', 'Each hit marks the dead with a violet catalyst; a marked one that dies bursts, burning the ones beside it.',
             [A('swing', .2), FX(.32, 'impact', 'core', 't0', .7), dict(k='mark', t=.35, at='t0', d=1.2), R(1.3, 't0', 'die'), FX(1.35, 'burst', 'big', 't0', .7), R(1.4, 'near:260@t0', 'burn')]),
            ('corrode', 'Corroding Edge', 'Hits leave a corroding brand that eats armour and spreads to the next of the dead it touches.',
             [A('swing', .2), FX(.32, 'impact', 'drain', 't0', .7), R(.34, 't0', 'poison'), ARC(.9, 't0', 't4', .5), FX(1.0, 'impact', 'drain', 't4', .6), R(1.0, 't4', 'poison')])]),
        ('heavy', 'Heavy attack', [
            ('eruption', 'Shadowfire Eruption', 'The blade driven into the ground: geysers of shadowfire burst up in a ring round you (your kit pick).', [A('slam', .2), FX(.42, 'burst', 'spikes', 'me', 1.1), R(.55, 'near:340@me', 'stagger'), R(.6, 'near:340@me')]),
            ('harvest', 'Grim Harvest', 'A full spinning reap that pulls the dead within 5 m in toward you and cuts them all.', [A('swing', .15), A('swing', .45), FX(.5, 'burst', 'nova', 'me', 1), R(.5, 'near:420@me', 'pull'), R(.9, 'near:420@me')]),
            ('transmute', 'Transmutation', 'The slam turns the dead within 4 m to burning ash statues that shatter when struck.', [A('slam', .2), FX(.42, 'ground', 'wave', 't0', 1), R(.6, 'near:300@t0', 'freeze'), R(1.6, 'near:300@t0', 'shatter')])]),
        ('special', 'Special', [
            ('philosopher', 'Philosopher\'s Edge', 'Every 10th kill transmutes: the next of the dead you kill bursts into Cursed Essence and shadowfire.', [A('swing', .2), R(.34, 't0', 'die'), FX(.36, 'burst', 'big', 't0', .8), dict(k='motes', t=.5, **{'from': 't0'}, to='me', d=.8, c=['#5a3a00', '#ffc54a', '#fff2c0'])]),
            ('volatile', 'Volatile Brew', 'Kills sometimes drop a cracked flask that bursts in shadowfire a second later.', [A('swing', .2), R(.34, 't0', 'die'), BOLT(.5, 't0', .4, True, None, 't0', .5), FX(1.4, 'burst', 'big', 't0', .7), R(1.45, 'near:260@t0', 'burn')]),
            ('reaper', 'Reaper\'s Shade', 'Every 4th hit, a violet ghost of the scythe slashes beside you on its own.', [A('swing', .2), FX(.32, 'impact', 'core', 't0', .6), R(.34, 't0'), dict(k='ghost', t=.5, d=1.8, at=[-120, -60], face='t4', swings=[.5, 1.1]), FX(1.05, 'impact', 'spark', 't4', .8), R(1.05, 't4', 'die')])]),
    ]),
    'summoner': dict(el='holy', why='The Summoner fights beside what it calls: marks for its servants, light from the sky, spirits on command.', moves=[
        ('light', 'Light attack', [
            ('radiant', 'Void Strike', 'Each strike flares with void-light that sears the dead and blinds them for a moment.', [A('swing', .2), FX(.32, 'impact', 'core', 't0', .9), R(.34, 't0', 'burn'), R(.5, 't0', 'lost')]),
            ('lash', 'Spirit Lash', 'Each strike sends a small spirit off the staff that seeks out another of the dead.', [A('swing', .2), FX(.32, 'impact', 'core', 't0', .6), R(.34, 't0'), BOLT(.45, 't1', .6, True, SMALL(), 't0', .6, 'spirit'), R(1.05, 't1', 'lost')]),
            ('command', 'Command', 'Each strike marks the dead: your summons go for the marked first, and hit them harder.', [A('swing', .2), FX(.32, 'impact', 'core', 't0', .6), dict(k='mark', t=.35, at='t0', d=1.8), dict(k='ghost', t=.6, d=1.6, at=[90, 120], face='t0', swings=[.6, 1.0]), R(1.2, 't0', 'die')])]),
        ('heavy', 'Heavy attack', [
            ('dawn', 'Pillar of the Void', 'Both heads driven down: a pillar of void-light pours onto the spot (your kit pick).', [A('slam', .2), FX(.42, 'above', 'pillar', 't0', 1), R(.6, 'near:300@t0', 'burn'), R(1.6, 't0', 'die')]),
            ('pack', 'Call the Pack', 'The slam calls two spectral wolves out of the light to hunt for 8 s.', [A('slam', .2), FX(.42, 'burst', 'nova', 'me', .8), dict(k='ghost', t=.55, d=1.9, at=[-60, 40], face='t0', swings=[.5, 1.1], el='spirit'), dict(k='ghost', t=.7, d=1.8, at=[-80, -90], face='t4', swings=[.6, 1.2], el='spirit'), R(1.2, 't0', 'die'), R(1.4, 't4', 'die')]),
            ('consecrate', 'Consecrate', 'A circle of runes where your summons heal and the dead burn.', [A('slam', .2), FX(.42, 'ground', 'rune', 'front', 1.1), R(.7, 'near:330@front', 'burn')])]),
        ('special', 'Special', [
            ('bond', 'Soul Bond', 'Every 15 kills, your summons blaze with light: half again as strong for 10 s.', [A('cast', .2), FX(.4, 'burst', 'big', 'me', .7), dict(k='ghost', t=.5, d=1.8, at=[40, 140], face='t0', swings=[.5, .9, 1.3]), R(1.0, 't0', 'die')]),
            ('ancestor', 'Ancestor\'s Guard', 'Every 20 kills, a spectral Nord warrior rises from the light and fights beside you for 12 s.', [A('cast', .2), FX(.3, 'above', 'pillar', [-60, 70], .7), dict(k='ghost', t=.6, d=2.4, at=[-60, 70], face='t0', swings=[.9, 1.5, 2.0]), FX(1.55, 'impact', 'core', 't0', .8), R(1.55, 't0', 'die'), R(2.05, 't4', 'stagger')]),
            ('orbit', 'Void Orbit', 'Three orbs of void-light circle you; one at a time they fly at the nearest of the dead and burst, each back 5 s later.', [dict(k='orbit', t=.1, d=2.4, n=3), BOLT(.8, 't4', .3, False, SMALL(), 'me', .5), R(1.1, 't4', 'burn'), BOLT(1.5, 't0', .35, False, SMALL(), 'me', .5), R(1.85, 't0', 'burn')])]),
    ]),
    'destruction': dict(el='arcane', why='The Battle-mage is the caster: a tap fires (0.5 s between shots), a hold channels a beam that costs magicka, and power builds the longer you keep it up.', moves=[
        ('light', 'Tap: the bolt (0.5 s between shots)', [
            ('glint', 'Glintstone Bolt', 'A tap fires a glintstone bolt that bends a little toward the nearest of the dead.', [A('cast', .2), BOLT(.25, 't0', .4, True, SMALL()), R(.66, 't0'), A('cast', .75), BOLT(.8, 't4', .4, True, SMALL()), R(1.2, 't4'), A('cast', 1.3), BOLT(1.35, 't2', .45, True, SMALL()), R(1.8, 't2', 'die')]),
            ('spread', 'Arcane Spread', 'A tap fires three smaller bolts in a fan.', [A('cast', .2), BOLT(.25, 't0', .4, False, SMALL(size=.5), size=.6), BOLT(.25, 't4', .4, False, SMALL(size=.5), size=.6), BOLT(.25, 't2', .45, False, SMALL(size=.5), size=.6), R(.66, 't0'), R(.66, 't4'), R(.7, 't2')]),
            ('pierce', 'Piercing Ray', 'A tap fires a narrow ray that passes through the first of the dead into the next.', [A('cast', .2), BOLT(.25, 't0', .25, False, SMALL(size=.5), size=.6), BOLT(.5, 't1', .25, False, SMALL(size=.5), 't0', .6), R(.5, 't0'), R(.75, 't1')])]),
        ('heavy', 'Hold: the beam (costs magicka)', [
            ('ray', 'Arcane Ray', 'Hold: a beam of raw magicka from the wand\'s tip that grows wider and hotter the longer you hold it, draining your magicka while it runs.', [A('hold', .2, 2.2), dict(k='beam', mana=1, t=.3, d=2.1, to='t0'), R(.4, 't0', 'shock'), R(2.2, 't0', 'die'), FX(2.25, 'impact', 'core', 't0', .8)]),
            ('fork', 'Forking Beam', 'Hold: a beam that forks to two more of the dead near the one it holds (it costs magicka while it runs).', [A('hold', .2, 2.2), dict(k='beam', mana=1, t=.3, d=2.1, to='t0', fork=['t1', 't4']), R(.4, 't0', 'shock'), R(.5, 't1', 'shock'), R(.5, 't4', 'shock'), R(2.2, 't0', 'die')]),
            ('disintegrate', 'Disintegrate', 'Hold: a beam that burns a line through the dead; what it kills bursts in magicka (it costs magicka while it runs).', [A('hold', .2, 2.2), dict(k='beam', mana=1, t=.3, d=2.1, to='t1'), R(.5, 'line', 'burn'), R(1.4, 't0', 'die'), FX(1.45, 'burst', 'big', 't0', .6), R(2.2, 't1', 'die'), FX(2.25, 'burst', 'big', 't1', .6)])]),
        ('special', 'Special', [
            ('starfall', 'Starfall', 'Every 25th bolt, twelve great bolts rain down in front of you.', [A('cast', .2), dict(k='rain', t=.4, n=12, d=1.4, at='t0', R=230, size=.9, hit=SMALL('impact', 'core', .7)), R(.9, 'near:260@t0', 'stagger'), R(1.6, 'near:260@t0', 'die')]),
            ('echo', 'Arcane Echo', 'Beam kills leave a rune that bursts a second later.', [A('hold', .2, 1.2), dict(k='beam', mana=1, t=.3, d=1.1, to='t0'), R(1.3, 't0', 'die'), dict(k='mark', t=1.35, at='t0', d=1.0), FX(2.3, 'burst', 'nova', 't0', .7), R(2.35, 'near:280@t0', 'stagger')]),
            ('surge', 'Mana Surge', 'Beam kills refill your magicka, and your next tap fires three bolts.', [A('hold', .2, 1.0), dict(k='beam', mana=1, t=.3, d=.9, to='t0'), R(1.1, 't0', 'die'), dict(k='motes', t=1.15, **{'from': 't0'}, to='me', d=.6), A('cast', 1.9), BOLT(1.95, 't4', .35, False, SMALL()), BOLT(1.95, 't2', .4, False, SMALL()), BOLT(1.95, 't1', .45, False, SMALL())])]),
    ]),
    'spellsword': dict(el='fire', els=['fire', 'frost', 'shock'], why='The Spellsword fuses blade and spell: the other hand\'s element rides every move.', moves=[
        ('light', 'Light attack', [
            ('spellthrust', 'Spellthrust', 'Each thrust carries the spell in your other hand: fire burns, frost slows, shock arcs to one more.', [A('swing', .2), FX(.32, 'impact', 'core', 't0', .7), R(.34, 't0'), ARC(.5, 't0', 't4', .3), R(.55, 't4')]),
            ('riposte', 'Riposte', 'Block a blow just in time and the counter-thrust strikes three times as hard in a burst of your element.', [R(.1, 't0', 'flinch'), A('swing', .45), FX(.58, 'impact', 'spark', 't0', 1.3), R(.6, 't0', 'die')]),
            ('flurry', 'Flurry', 'Every 3rd thrust is a quick double thrust.', [A('swing', .2), FX(.32, 'impact', 'core', 't0', .5), A('swing', .6), FX(.72, 'impact', 'core', 't0', .5), A('swing', .8), FX(.92, 'impact', 'core', 't0', .6), R(.95, 't0', 'die')])]),
        ('heavy', 'Heavy attack', [
            ('pillar', 'Spell Pillar', 'A pillar of your element pours down on the one you strike (your kit pick).', [A('slam', .2), FX(.42, 'above', 'pillar', 't0', 1), R(.6, 'near:300@t0'), R(1.5, 't0', 'die')]),
            ('lunge', 'Spell Lunge', 'You dash 6 m through the dead, leaving a trail of your element.', [dict(k='dash', t=.15, d=.35, to=[140, -60]), A('swing', .2), FX(.4, 'ground', 'wave', 't0', .8), R(.35, 't0'), R(.42, 't1')]),
            ('lance', 'Spell Lance', 'A long lance of your element pierces everything in a line.', [A('slam', .2), dict(k='beam', t=.4, d=.45, to='t1'), R(.5, 'line', 'die')])]),
        ('special', 'Special', [
            ('resonance', 'Resonance', 'Each spell cast with your other hand charges the blade: your next heavy is twice as strong.', [A('cast', .2), FX(.35, 'impact', 'drain', 'me', .6), A('slam', .9), FX(1.1, 'burst', 'big', 't0', 1.2), R(1.15, 'near:360@t0', 'die')]),
            ('wake', 'Elemental Wake', 'Kills leave a patch of your element on the ground that burns, freezes or shocks the dead that cross it.', [A('swing', .2), R(.34, 't0', 'die'), FX(.5, 'ground', 'mist', 't0', .7), R(1.0, 'near:240@t0')]),
            ('focus', 'Duelist\'s Focus', 'Go 5 s without being hit and your next thrust is a sure critical.', [FX(.1, 'impact', 'drain', 'me', .5), A('swing', .9), FX(1.02, 'impact', 'spark', 't0', 1.4), R(1.05, 't0', 'die')])]),
    ]),
}
# (Noah, Nov 29: "more weapon abilities to choose from for each weapon. not the same abilities across all weapons ... the shadowflame
# scythe should be 9 total shadowflame abilities"; answered "6 per tier (3 + 3 new)") three more designs for every class's Light, Heavy
# and Special, all in the class weapon's own element and unique to that weapon (the Spellsword's ride the element you pick); the one
# you pick gets built into the game
NEW_MOVES = {
    'alchemist': {
        'light': [
            ('cinderreap', 'Cinder Crescent', 'Each swing throws a crescent of shadowfire off the blade that flies 6 m ahead, burning every one of the dead it passes.',
             [A('swing', .2), BOLT(.3, 't1', .45, False, SMALL('impact', 'spark', .6), 'hand', .8), R(.42, 't0', 'burn'), R(.72, 't1', 'burn')]),
            ('hexbrand', 'Hexbrand', 'Every 3rd swing burns a violet hex into the one struck: for 6 s every hit on it, from anyone in the party, adds shadowfire.',
             [A('swing', .2), FX(.32, 'impact', 'core', 't0', .5), A('swing', .6), FX(.72, 'impact', 'core', 't0', .5), A('swing', 1.0), FX(1.12, 'impact', 'drain', 't0', .9), dict(k='mark', t=1.15, at='t0', d=1.3), R(1.15, 't0', 'burn'), R(2.2, 't0', 'die')]),
            ('ashwake', 'Ashen Step', 'Every swing leaves smouldering violet ash where you stand; the dead that walk through it catch shadowfire.',
             [A('swing', .2), FX(.32, 'impact', 'spark', 't0', .6), R(.34, 't0'), FX(.4, 'ground', 'mist', 'me', .8), R(1.1, 'near:260@me', 'burn')])],
        'heavy': [
            ('pyre', 'Black Pyre', 'The scythe dragged across the ground: a wall of shadowfire rises in front of you for 5 s and the dead burn walking through it.',
             [A('slam', .2), FX(.42, 'ground', 'wave', 'front', 1.1), FX(.5, 'burst', 'spikes', 'front', .8), R(.7, 'near:320@front', 'burn'), R(1.8, 'near:320@front', 'die')]),
            ('souleater', 'Soul Eater', 'A great reap; every one of the dead it kills feeds the blade, and your next heavy bursts in shadowfire for each (up to 3).',
             [A('swing', .2), FX(.36, 'impact', 'spark', 't0', .8), R(.38, 't0', 'die'), R(.42, 't4', 'die'), dict(k='motes', t=.5, **{'from': 't0'}, to='me', d=.6), A('slam', 1.3), FX(1.5, 'burst', 'big', 't2', 1.2), R(1.55, 'near:300@t2', 'die')])],
        'special': [
            ('wildfire', 'Wildfire', 'Shadowfire on a dying one leaps to the dead around it, and on from them, until it runs out of the dead within 3 m.',
             [A('swing', .2), R(.34, 't0', 'die'), FX(.38, 'impact', 'core', 't0', .7), ARC(.5, 't0', 't4', .3), R(.55, 't4', 'burn'), ARC(.8, 't4', 't2', .3), R(.85, 't2', 'burn'), R(1.6, 't4', 'die')]),
            ('blacksun', 'Black Sun', 'Every 30 kills a black sun opens over you for 8 s and rains shadowfire on the dead near you.',
             [A('cast', .2), FX(.35, 'above', 'sky', 'me', .8), dict(k='rain', t=.6, n=14, d=1.6, at='me', R=300, size=.6, hit=SMALL('impact', 'core', .6)), R(1.2, 'near:320@me', 'burn'), R(2.0, 'near:320@me', 'die')]),
            ('distill', 'Essence Distillation', 'Each kill drips Cursed Essence into the blade; at 25, your next heavy is a giant shadowfire eruption.',
             [A('swing', .2), R(.34, 't0', 'die'), dict(k='motes', t=.4, **{'from': 't0'}, to='me', d=.6, c=['#2a0a40', '#a050ff', '#ffd0ff']), A('slam', 1.2), FX(1.4, 'burst', 'spikes', 'me', 1.5), R(1.5, 'near:420@me', 'die')])],
    },
    'summoner': {
        'light': [
            ('smite', 'Smite', 'Every 4th strike calls a lance of sunlight straight down onto the one you hit.',
             [A('swing', .2), FX(.32, 'impact', 'core', 't0', .5), A('swing', .7), BOLT(.8, 't0', .15, False, SMALL('impact', 'core', 1), 'sky', .9), R(.95, 't0', 'die')]),
            ('sunflare', 'Sun Flare', 'Each strike throws a small orb of light off the staff that arcs onto the next of the dead and bursts.',
             [A('swing', .2), FX(.32, 'impact', 'core', 't0', .6), R(.34, 't0', 'burn'), BOLT(.42, 't4', .5, True, SMALL('burst', 'big', .5), 't0', .5), R(.95, 't4', 'burn')]),
            ('sunspear', 'Sunspear', 'The staff\'s end drives a short spear of light through the one you hit and into the one behind it.',
             [A('thrust', .2), dict(k='beam', t=.3, d=.3, to='t1'), R(.35, 't0', 'burn'), R(.45, 't1', 'burn')])],
        'heavy': [
            ('herald', 'Herald of Dawn', 'The slam calls a winged spirit of light that dives onto the spot and bursts, blinding the dead around it.',
             [A('slam', .2), dict(k='ghost', t=.35, d=.7, at=[-40, 60], face='t0', swings=[.5], el='holy'), FX(.9, 'burst', 'big', 't0', 1.1), R(.95, 'near:300@t0', 'lost'), R(1.4, 't0', 'die')]),
            ('sunbeam', 'Sunbeam', 'Both heads raised: a beam of sunlight pours down where you aim and follows the dead you look at for 3 s.',
             [A('raise', .2), FX(.4, 'above', 'pillar', 't0', .8), R(.6, 't0', 'burn'), FX(1.2, 'above', 'pillar', 't4', .8), R(1.4, 't4', 'burn'), R(1.6, 't0', 'die')])],
        'special': [
            ('aura', 'Aura of Dawn', 'Your summons and the party near you glow with light; the dead that touch any of them burn.',
             [A('cast', .2), FX(.35, 'burst', 'nova', 'me', .6), dict(k='ghost', t=.5, d=1.8, at=[60, 100], face='t0', swings=[.7, 1.2]), R(.8, 't0', 'burn'), R(1.3, 't0', 'die')]),
            ('beacon', 'Beacon', 'Every 15 kills a beacon of light stands where you aim for 8 s: the dead are drawn to it and burn.',
             [A('cast', .2), FX(.4, 'above', 'pillar', 'front', .7), R(.6, 'near:420@front', 'pull'), R(1.2, 'near:420@front', 'burn'), R(2.0, 'near:240@front', 'die')])],
    },
    'destruction': {
        'light': [
            ('seeker', 'Seeker Motes', 'A tap fires two small motes of magicka that loop out and each seek a different one of the dead.',
             [A('cast', .2), BOLT(.25, 't4', .6, True, SMALL(size=.4), size=.45), BOLT(.3, 't2', .65, True, SMALL(size=.4), size=.45), R(.85, 't4'), R(.95, 't2')]),
            ('runebolt', 'Rune Bolt', 'Each bolt writes a rune on the one it hits; the 3rd rune on the same one bursts on the dead around it.',
             [A('cast', .2), BOLT(.25, 't0', .35, False, SMALL()), A('cast', .7), BOLT(.75, 't0', .35, False, SMALL()), dict(k='mark', t=1.1, at='t0', d=.6), A('cast', 1.2), BOLT(1.25, 't0', .35, False, SMALL()), FX(1.62, 'burst', 'nova', 't0', .8), R(1.65, 'near:260@t0', 'stagger'), R(1.7, 't0', 'die')]),
            ('shard', 'Crystal Shard', 'A tap fires a slow, heavy crystal of magicka that shatters on the one it hits, cutting the dead beside it.',
             [A('cast', .2), BOLT(.25, 't0', .6, False, SMALL('burst', 'spikes', .6), size=.9), R(.86, 't0', 'stagger'), R(.9, 'near:220@t0')])],
        'heavy': [
            ('orb', 'Arcane Orb', 'Hold to grow a crackling orb on the wand\'s tip (it costs magicka); let go and it flies out and bursts.',
             [A('hold', .2, 1.4), FX(.3, 'impact', 'drain', 'me', .5), FX(.9, 'impact', 'core', 'me', .7), A('cast', 1.6), BOLT(1.65, 't0', .5, False, SMALL('burst', 'big', 1.1), size=1.3), R(2.2, 'near:320@t0', 'die')]),
            ('tether', 'Mana Tether', 'Hold: the beam lifts the one it holds off the ground; let go and it slams down, staggering the dead round it (it costs magicka).',
             [A('hold', .2, 1.8), dict(k='beam', mana=1, t=.3, d=1.7, to='t0'), R(.4, 't0', 'lift'), FX(2.05, 'burst', 'nova', 't0', .8), R(2.1, 'near:280@t0', 'stagger'), R(2.1, 't0', 'die')])],
        'special': [
            ('blink', 'Blink', 'Every 20th bolt charges a blink: your next dodge teleports you 6 m and leaves an arcane burst where you stood.',
             [A('cast', .2), FX(.3, 'burst', 'nova', 'me', .7), dict(k='dash', t=.32, d=.12, to=[-120, 80]), R(.4, 'near:280@me', 'stagger'), A('cast', 1.0), BOLT(1.05, 't0', .35, False, SMALL()), R(1.4, 't0', 'die')]),
            ('familiar', 'Arcane Familiar', 'Every 25 kills an arcane wisp joins you for 15 s and fires a bolt with every one of yours.',
             [dict(k='orbit', t=.1, d=2.0, n=1), A('cast', .5), BOLT(.55, 't0', .35, False, SMALL()), BOLT(.6, 't4', .4, True, SMALL(size=.4), 'me', .5), R(.9, 't0'), R(1.0, 't4'), A('cast', 1.3), BOLT(1.35, 't2', .35, False, SMALL()), BOLT(1.4, 't2', .4, True, SMALL(size=.4), 'me', .5), R(1.75, 't2', 'die')]),
            ('overcharge', 'Overcharge', 'Hold the beam 3 s on the same one and it overcharges, erupting in a nova round the one it holds.',
             [A('hold', .2, 2.3), dict(k='beam', mana=1, t=.3, d=2.2, to='t0'), R(.4, 't0', 'shock'), FX(2.3, 'burst', 'nova', 't0', 1.2), R(2.35, 'near:340@t0', 'die')])],
    },
    'spellsword': {
        'light': [
            ('fleche', 'Fleche', 'A darting lunge: you cross 3 m in a blink and the thrust leaves your element in the one struck.',
             [dict(k='dash', t=.15, d=.2, to=[60, -20]), A('thrust', .25), FX(.36, 'impact', 'spark', 't0', .8), R(.38, 't0')]),
            ('needle', 'Spell Needle', 'Each thrust flicks a needle of your element off the point at the next of the dead.',
             [A('thrust', .2), FX(.32, 'impact', 'core', 't0', .5), R(.34, 't0'), BOLT(.4, 't4', .3, False, SMALL('impact', 'spark', .5), 'hand', .4), R(.7, 't4')]),
            ('imbue', 'Imbued Point', 'Thrusts stack your element in the one struck; the 5th bursts it on the dead beside it.',
             [A('thrust', .2), A('thrust', .45), A('thrust', .7), A('thrust', .95), FX(1.0, 'impact', 'core', 't0', .5), A('thrust', 1.2), FX(1.3, 'burst', 'big', 't0', .9), R(1.32, 't0', 'die'), R(1.38, 'near:240@t0')])],
        'special': [
            ('swordrain', 'Spectral Rapiers', 'Every 20 kills five rapiers of your element hang over you; each of your next five thrusts sends one down on the one you hit.',
             [A('cast', .2), dict(k='orbit', t=.3, d=1.2, n=5), A('thrust', 1.0), BOLT(1.05, 't0', .2, False, SMALL('impact', 'spark', .8), 'sky', .5), R(1.25, 't0', 'die'), A('thrust', 1.5), BOLT(1.55, 't4', .2, False, SMALL('impact', 'spark', .8), 'sky', .5), R(1.75, 't4', 'die')])],
    },
}
# the ones from the first pass that were already in the weapon's own element stay as choices
KEEP_MOVES = {'alchemist': {'heavy': ['cauldron']}, 'summoner': {'heavy': ['sunburst'], 'special': ['halo']}, 'destruction': {'heavy': ['voidbeam']},
              'spellsword': {'heavy': ['crescent', 'starfall2', 'mirror'], 'special': ['aegis', 'sigil']}}
# the first pass (Nov 29: "can you also add 3 more awesome elemental & moves for all weapons abilities to choose from?") three more designs for
# every class's Light, Heavy and Special - each bringing another element into the class's own - shown in action like the first three;
# the one you pick gets built into the game
_FIRST_PASS = {
    'alchemist': {
        'light': [
            ('venomreap', 'Venom Reap', 'Each swing splashes a green venom off the blade: the dead it touches rot and slow, and a kill splashes the next one.',
             [A('swing', .2), FX(.32, 'impact', 'drain', 't0', .8, 'poison'), R(.34, 't0', 'poison'), FX(.55, 'ground', 'mist', 't0', .6, 'poison'), R(1.0, 'near:220@t0', 'poison')]),
            ('frostreap', 'Rime Reap', 'A cold sweep: the dead it cuts frost over, and the third swing shatters every frozen one in front of you.',
             [A('swing', .2), FX(.32, 'impact', 'spark', 't0', .8, 'frost'), R(.34, 't0', 'freeze'), A('swing', .8), FX(.92, 'impact', 'spark', 't4', .8, 'frost'), R(.94, 't4', 'freeze'), A('swing', 1.4), FX(1.5, 'burst', 'spikes', 't0', .7, 'frost'), R(1.55, 't0', 'shatter'), R(1.6, 't4', 'shatter')]),
            ('bloodreap', 'Blood Price', 'Every hit draws the dead\'s blood into the scythe and back into you, healing you a little.',
             [A('swing', .2), FX(.32, 'impact', 'drain', 't0', .8, 'blood'), R(.34, 't0'), dict(k='motes', t=.45, **{'from': 't0'}, to='me', d=.6, el='blood')])],
        'heavy': [
            ('plaguecloud', 'Plague Cloud', 'The slam bursts a choking green cloud that lingers 6 s: the dead in it rot and stagger.',
             [A('slam', .2), FX(.42, 'burst', 'nova', 'me', .9, 'poison'), FX(.6, 'ground', 'mist', 'me', 1.2, 'poison'), R(.8, 'near:360@me', 'poison'), R(1.6, 'near:360@me', 'stagger')]),
            ('stormreap', 'Storm Harvest', 'A spinning reap that throws lightning off the blade to every one of the dead around you.',
             [A('swing', .15), A('swing', .45), FX(.5, 'burst', 'nova', 'me', .8, 'shock'), ARC(.55, 'me', 't0', .3), ARC(.6, 'me', 't4', .3), ARC(.65, 'me', 't2', .3), R(.6, 't0', 'shock'), R(.65, 't4', 'shock'), R(.7, 't2', 'shock')]),
            ('cauldron', 'Witch\'s Cauldron', 'The blade drawn round in a circle: a bubbling pool of shadowfire opens under the dead and drags them down.',
             [A('slam', .2), FX(.42, 'ground', 'rune', 't0', 1.1), FX(.7, 'ground', 'wave', 't0', .9), R(.8, 'near:300@t0', 'pull'), R(1.7, 'near:300@t0', 'die')])],
        'special': [
            ('elixir', 'Philosopher\'s Elixir', 'Every 12th kill a golden elixir rises from the body: walk through it and every hit you deal burns gold for 8 s.',
             [A('swing', .2), R(.34, 't0', 'die'), FX(.45, 'above', 'pillar', 't0', .6, 'holy'), dict(k='motes', t=.8, **{'from': 't0'}, to='me', d=.7, el='holy'), FX(1.5, 'impact', 'core', 't4', .9, 'holy'), R(1.52, 't4', 'burn')]),
            ('mutagen', 'Mutagen Surge', 'Every 6th hit mutates the one struck: it swells and bursts in acid on the dead beside it.',
             [A('swing', .2), FX(.32, 'impact', 'drain', 't0', .7, 'poison'), dict(k='mark', t=.4, at='t0', d=1.0), R(1.3, 't0', 'die'), FX(1.35, 'burst', 'big', 't0', .9, 'poison'), R(1.4, 'near:260@t0', 'poison')]),
            ('soulstill', 'Soul Still', 'Kills feed a ghostly still at your side; full, it pours out three spirits that hunt the dead for you.',
             [A('swing', .2), R(.34, 't0', 'die'), dict(k='motes', t=.45, **{'from': 't0'}, to='me', d=.5, el='spirit'), BOLT(1.0, 't1', .6, True, SMALL(), 'me', .6, 'spirit'), BOLT(1.1, 't4', .6, True, SMALL(), 'me', .6, 'spirit'), BOLT(1.2, 't2', .6, True, SMALL(), 'me', .6, 'spirit'), R(1.6, 't1', 'die'), R(1.7, 't4'), R(1.8, 't2')])],
    },
    'summoner': {
        'light': [
            ('stormstaff', 'Thunder Staff', 'Each strike calls a thin bolt of lightning down onto the one you hit, and it leaps to one more.',
             [A('swing', .2), BOLT(.3, 't0', .12, False, SMALL('impact', 'spark', .8), 'sky', .8, 'shock'), R(.42, 't0', 'shock'), ARC(.5, 't0', 't4', .3), R(.6, 't4', 'shock')]),
            ('frostward', 'Frost Ward', 'Each strike leaves a frost glyph on the dead: struck again, it shatters in a ring of ice.',
             [A('swing', .2), FX(.32, 'impact', 'core', 't0', .6, 'frost'), dict(k='mark', t=.35, at='t0', d=.9), A('swing', 1.1), FX(1.25, 'burst', 'spikes', 't0', .8, 'frost'), R(1.3, 'near:240@t0', 'freeze')]),
            ('windstaff', 'Gale Staff', 'Every strike throws a gust: the dead you hit are knocked back and the ones behind them stagger.',
             [A('swing', .2), FX(.32, 'impact', 'spark', 't0', .8, 'wind'), R(.34, 't0', 'stagger'), FX(.45, 'ground', 'wave', 't0', .7, 'wind'), R(.55, 't1', 'stagger')])],
        'heavy': [
            ('sunburst', 'Sunburst', 'Both heads slammed down: a dome of sunlight blooms round you, burning the dead and lifting your summons.',
             [A('slam', .2), FX(.42, 'burst', 'nova', 'me', 1.2), FX(.5, 'above', 'sky', 'me', .8), R(.6, 'near:380@me', 'burn'), R(1.5, 'near:380@me', 'lost')]),
            ('spiritgate', 'Spirit Gate', 'The slam opens a gate of pale light; three spirits pour out of it to hunt the dead for 6 s.',
             [A('slam', .2), FX(.42, 'ground', 'rune', 'front', 1, 'spirit'), dict(k='ghost', t=.6, d=1.8, at=[60, 80], face='t0', swings=[.6, 1.1, 1.6], el='spirit'), BOLT(.7, 't4', .5, True, SMALL(), 'front', .6, 'spirit'), R(1.2, 't4'), R(1.5, 't0', 'die')]),
            ('earthwake', 'Stonecall', 'The staff driven into the earth: stone spikes burst up in a line ahead, throwing the dead.',
             [A('slam', .2), FX(.4, 'burst', 'spikes', 't0', 1), FX(.55, 'burst', 'spikes', 't1', .9), R(.45, 't0', 'stagger'), R(.6, 't1', 'stagger')])],
        'special': [
            ('stormcall', 'Storm Call', 'Every 15 kills a storm gathers over you for 8 s, striking the dead your summons fight.',
             [A('cast', .2), FX(.35, 'above', 'sky', 'me', .7, 'shock'), BOLT(.6, 't0', .12, False, SMALL('impact', 'spark', .8), 'sky', .8, 'shock'), BOLT(1.0, 't4', .12, False, SMALL('impact', 'spark', .8), 'sky', .8, 'shock'), BOLT(1.4, 't2', .12, False, SMALL('impact', 'spark', .8), 'sky', .8, 'shock'), R(.75, 't0', 'die'), R(1.15, 't4', 'shock'), R(1.55, 't2', 'die')]),
            ('guardian', 'Frost Guardian', 'Every 20 kills an ice warden rises at your side for 12 s, freezing the dead it strikes.',
             [A('cast', .2), FX(.3, 'burst', 'spikes', [-60, 70], .8, 'frost'), dict(k='ghost', t=.6, d=2.2, at=[-60, 70], face='t0', swings=[.9, 1.5], el='frost'), R(1.0, 't0', 'freeze'), R(1.6, 't0', 'shatter')]),
            ('halo', 'Halo of Wings', 'Kills grow a ring of light feathers round you; at twelve they fly out and pierce every one of the dead near you.',
             [dict(k='orbit', t=.1, d=1.4, n=6), BOLT(1.5, 't0', .3, False, SMALL(), 'me', .5), BOLT(1.5, 't4', .3, False, SMALL(), 'me', .5), BOLT(1.5, 't2', .3, False, SMALL(), 'me', .5), BOLT(1.5, 't1', .3, False, SMALL(), 'me', .5), R(1.8, 't0', 'die'), R(1.8, 't4', 'burn'), R(1.8, 't2', 'burn'), R(1.8, 't1', 'die')])],
    },
    'destruction': {
        'light': [
            ('frostbolt', 'Frost Needle', 'A tap fires a needle of ice; three in the same one of the dead freeze it solid.',
             [A('cast', .2), BOLT(.25, 't0', .3, False, SMALL('impact', 'spark', .5), size=.5, el='frost'), A('cast', .6), BOLT(.65, 't0', .3, False, SMALL('impact', 'spark', .5), size=.5, el='frost'), A('cast', 1.0), BOLT(1.05, 't0', .3, False, SMALL('impact', 'spark', .6), size=.5, el='frost'), R(1.4, 't0', 'freeze')]),
            ('embershot', 'Ember Shot', 'A tap fires a burning ember that sets the one it hits alight; the fire spreads to the next one it touches.',
             [A('cast', .2), BOLT(.25, 't0', .4, True, SMALL('impact', 'core', .6), size=.6, el='fire'), R(.66, 't0', 'burn'), ARC(.9, 't0', 't4', .4), R(1.0, 't4', 'burn')]),
            ('voltbolt', 'Volt Bolt', 'A tap fires a crackling bolt that chains to two more of the dead.',
             [A('cast', .2), BOLT(.25, 't0', .3, False, SMALL('impact', 'spark', .6), size=.6, el='shock'), R(.55, 't0', 'shock'), ARC(.6, 't0', 't4', .25), ARC(.75, 't4', 't2', .25), R(.7, 't4', 'shock'), R(.85, 't2', 'shock')])],
        'heavy': [
            ('frostbeam', 'Winter\'s Breath', 'Hold: a freezing beam that slows the dead more the longer it holds, then freezes them solid (it costs magicka).',
             [A('hold', .2, 2.2), dict(k='beam', mana=1, t=.3, d=2.1, to='t0', el='frost'), R(.6, 't0', 'freeze'), R(2.25, 't0', 'shatter')]),
            ('flamejet', 'Dragon\'s Breath', 'Hold: a cone of fire that sets every one of the dead in front of you burning (it costs magicka).',
             [A('hold', .2, 2.0), dict(k='beam', mana=1, t=.3, d=1.9, to='t0', fork=['t1', 't4'], el='fire'), R(.5, 't0', 'burn'), R(.6, 't1', 'burn'), R(.6, 't4', 'burn'), R(2.1, 't0', 'die')]),
            ('voidbeam', 'Void Rend', 'Hold: a beam that tears a rift where it holds; let go and the rift pulls the dead in and bursts (it costs magicka).',
             [A('hold', .2, 1.6), dict(k='beam', mana=1, t=.3, d=1.5, to='t0'), FX(1.8, 'ground', 'rune', 't0', .9), R(1.9, 'near:300@t0', 'pull'), FX(2.4, 'burst', 'nova', 't0', 1), R(2.45, 'near:300@t0', 'die')])],
        'special': [
            ('meteor', 'Meteor', 'Every 30th bolt, a burning star falls on the one you aim at and bursts in fire.',
             [A('cast', .2), BOLT(.4, 't0', .6, False, SMALL('burst', 'big', 1.2), 'sky', 1.6, 'fire'), R(1.05, 'near:320@t0', 'burn'), R(1.6, 'near:320@t0', 'die')]),
            ('blizzard', 'Blizzard', 'Every 25th bolt, ice rains for 4 s in front of you, freezing what it hits.',
             [A('cast', .2), dict(k='rain', t=.4, n=16, d=1.6, at='t0', R=240, size=.6, hit=SMALL('impact', 'spark', .6), el='frost'), R(1.0, 'near:260@t0', 'freeze'), R(2.0, 'near:260@t0', 'shatter')]),
            ('tempest', 'Tempest', 'Beam kills leave a ball of lightning that drifts and strikes the dead near it for 5 s.',
             [A('hold', .2, 1.0), dict(k='beam', mana=1, t=.3, d=.9, to='t0'), R(1.1, 't0', 'die'), FX(1.2, 'impact', 'core', 't0', .8, 'shock'), ARC(1.4, 't0', 't4', .3), ARC(1.8, 't0', 't2', .3), R(1.5, 't4', 'shock'), R(1.9, 't2', 'shock')])],
    },
    'spellsword': {
        'light': [
            ('bladedance', 'Blade Dance', 'Three quick thrusts in a row, each a different element - fire, frost, then shock.',
             [A('swing', .2), FX(.32, 'impact', 'core', 't0', .6, 'fire'), R(.34, 't0', 'burn'), A('swing', .55), FX(.66, 'impact', 'spark', 't0', .6, 'frost'), R(.68, 't0', 'freeze'), A('swing', .9), FX(1.0, 'impact', 'spark', 't0', .7, 'shock'), R(1.02, 't0', 'shock')]),
            ('ghostblade', 'Phantom Edge', 'Each thrust is followed by a spectral blade that strikes the same one a moment later.',
             [A('swing', .2), FX(.32, 'impact', 'core', 't0', .6), R(.34, 't0'), dict(k='ghost', t=.4, d=.8, at=[40, -40], face='t0', swings=[.5], el='spirit'), FX(.62, 'impact', 'spark', 't0', .6, 'spirit'), R(.64, 't0', 'die')]),
            ('windcut', 'Wind Cut', 'Every thrust sends a thin blade of wind 8 m ahead, cutting the dead in its path.',
             [A('swing', .2), BOLT(.3, 't1', .35, False, SMALL('impact', 'spark', .5), 'hand', .6, 'wind'), R(.4, 't0'), R(.6, 't1')])],
        'heavy': [
            ('crescent', 'Crescent Wave', 'A wide sweep that sends a crescent of your element rolling through the dead ahead.',
             [A('slam', .2), FX(.4, 'ground', 'wave', 't0', 1), R(.5, 't0', 'stagger'), R(.6, 't1', 'stagger'), R(.7, 't4')]),
            ('starfall2', 'Falling Star', 'You leap and come down blade first: your element bursts from where you land.',
             [dict(k='dash', t=.1, d=.4, to=[100, -40]), A('slam', .4), FX(.55, 'burst', 'big', 't0', 1.1), R(.6, 'near:320@t0', 'stagger'), R(1.2, 't0', 'die')]),
            ('mirror', 'Mirror Strike', 'Your heavy is struck twice: once by you, once by a mirror image of you in your element on the far side.',
             [A('slam', .2), FX(.42, 'impact', 'core', 't0', .9), dict(k='ghost', t=.3, d=1.0, at=[160, 40], face='t0', swings=[.45]), FX(.55, 'impact', 'spark', 't0', .9), R(.6, 't0', 'die')])],
        'special': [
            ('overload', 'Overload', 'Every 8th spell cast with your other hand overloads the blade: the next thrust explodes in all three elements.',
             [A('cast', .2), FX(.35, 'impact', 'drain', 'me', .6), A('swing', .9), FX(1.0, 'burst', 'big', 't0', .8, 'fire'), FX(1.05, 'burst', 'spikes', 't0', .7, 'frost'), ARC(1.1, 't0', 't4', .3), R(1.15, 'near:300@t0', 'die')]),
            ('aegis', 'Spell Aegis', 'Block with the rapier and your element forms a shield that bursts outward when it breaks.',
             [R(.1, 't0', 'flinch'), FX(.2, 'burst', 'nova', 'me', .6), A('swing', .9), FX(1.0, 'burst', 'nova', 'me', 1.0), R(1.05, 'near:300@me', 'stagger')]),
            ('sigil', 'Duelist\'s Sigil', 'Kills leave a sigil on the ground; step in it and your next three thrusts carry double your element.',
             [A('swing', .2), R(.34, 't0', 'die'), FX(.5, 'ground', 'rune', 't0', .7), A('swing', 1.2), FX(1.3, 'impact', 'spark', 't4', 1.2), R(1.32, 't4', 'die')])],
    },
}
for _c, _slots in KEEP_MOVES.items():
    for _slot, _ids in _slots.items():
        NEW_MOVES[_c].setdefault(_slot, []).extend(m for m in _FIRST_PASS[_c][_slot] if m[0] in _ids)
for _c, _slots in NEW_MOVES.items():
    for _slot in CLASS_MOVES[_c]['moves']:
        for _m in _slots.get(_slot[0], []):
            _slot[2].append((_m[0], _m[1], 'New: ' + _m[2], _m[3]))
# (Noah, Nov 29: "for the tablet weapons they should have 3 abilities to choose from for light and heavy attack or however the unique
# weapon works") each Tablet weapon in the lineup: its two moves (light and heavy, or block and bash, throw and what it does after),
# three designs each, each unique to that weapon; the first is what it does today, or (new) where it had none
def TS(t, at, size=1, el=None): return FX(t, 'burst', 'spikes', at, size, el)
TABLET_MOVES = [
    dict(id='frostmourn', cls='spellsword', el='frost', slots=[
        ('light', 'Light attack', [
            ('chill', 'Chilling Thrust (today)', 'Thrusts slow the dead.', [A('thrust', .2), FX(.32, 'impact', 'spark', 't0', .7), R(.34, 't0', 'slow'), A('thrust', .8), FX(.92, 'impact', 'spark', 't4', .7), R(.94, 't4', 'slow')]),
            ('rime', 'Rime Lunge', 'Every 3rd thrust is a lunge that freezes the one it strikes solid.', [A('thrust', .2), R(.34, 't0', 'slow'), A('thrust', .55), R(.68, 't0', 'slow'), dict(k='dash', t=.85, d=.2, to=[50, -10]), A('thrust', .9), TS(1.02, 't0', .6), R(1.04, 't0', 'freeze')]),
            ('icicle', 'Icicle Flick', 'Each thrust flicks an icicle off the point at the next of the dead, slowing it too.', [A('thrust', .2), R(.34, 't0', 'slow'), BOLT(.38, 't4', .3, False, SMALL('impact', 'spark', .5), 'hand', .4), R(.7, 't4', 'slow')])]),
        ('heavy', 'Heavy attack', [
            ('frostring', 'Frost Ring (today)', 'Freezes a ring of the dead round you.', [A('slam', .2), TS(.42, 'me', 1), R(.5, 'near:340@me', 'freeze')]),
            ('glacier', 'Glacier Lance', 'A thrust that drives a line of ice spikes 8 m ahead, freezing every one of the dead in it.', [A('thrust', .2), TS(.35, 't0', .8), TS(.5, 't1', .8), R(.4, 't0', 'freeze'), R(.55, 't1', 'freeze')]),
            ('shatterpoint', 'Shatter Point', 'The heavy shatters every frozen one within 6 m, and the shards cut the rest.', [A('slam', .2), FX(.42, 'burst', 'nova', 'me', 1), R(.48, 'near:360@me', 'shatter')])])]),
    dict(id='gravebell', cls='summoner', el='holy', slots=[   # (Noah, Nov 30: "This moves color needs to be gold not white")
        ('light', 'Light attack', [
            ('toll', 'The Toll (today)', 'Every 5th hit tolls the bell, stunning the dead within 5 m.', [A('swing', .2), R(.34, 't0'), A('swing', .7), FX(.82, 'burst', 'nova', 'me', .8), R(.85, 'near:360@me', 'stun')]),
            ('dirge', 'Dirge', 'Every 5th hit tolls a dirge: the dead within 5 m cower away from you for 3 s.', [A('swing', .2), R(.34, 't0'), A('swing', .7), FX(.82, 'burst', 'nova', 'me', .8), R(.85, 'near:360@me', 'cower')]),
            ('peal', 'Echoing Peal', 'Every 3rd hit rings a wave of sound out in a line ahead that staggers the dead in it.', [A('swing', .2), R(.34, 't0'), A('swing', .7), FX(.82, 'ground', 'wave', 't0', .9), R(.9, 't0', 'stagger'), R(1.0, 't1', 'stagger')])]),
        ('heavy', 'Heavy attack', [
            ('gravetoll', 'Grave Toll (new)', 'The slam rings the bell at once: the dead within 5 m are stunned.', [A('slam', .2), FX(.42, 'burst', 'nova', 'me', 1), R(.48, 'near:360@me', 'stun')]),
            ('funeral', 'Funeral March', 'The bell rings slow: the dead within 8 m sink to their knees for 4 s.', [A('overhead', .2), FX(.45, 'burst', 'nova', 'me', 1.2), R(.5, 'near:460@me', 'sleep')]),
            ('soultoll', 'Soul Toll', 'The toll pulls the spirits out of two of the dead near you; they fight for you for 6 s.', [A('slam', .2), FX(.42, 'burst', 'nova', 'me', .8), R(.5, 't0', 'die'), R(.55, 't4', 'die'), dict(k='ghost', t=.8, d=1.6, at=[60, 60], face='t2', swings=[.6, 1.1]), R(1.5, 't2', 'die')])])]),
    dict(id='lanternwick', cls='summoner', el='frost', slots=[
        ('light', 'Light attack', [
            ('freeze3', 'Freezing Strike (today)', 'Hits freeze the dead for 3 s.', [A('swing', .2), FX(.32, 'impact', 'spark', 't0', .8), R(.34, 't0', 'freeze')]),
            ('frostbite', 'Frostbite', 'Hits chill; three chills freeze, and the next hit shatters the frozen one.', [A('swing', .2), R(.34, 't0', 'slow'), A('swing', .55), R(.68, 't0', 'slow'), A('swing', .9), R(1.02, 't0', 'freeze'), A('swing', 1.4), TS(1.52, 't0', .6), R(1.54, 't0', 'shatter')]),
            ('snowdrift', 'Snowdrift', 'Hits throw a drift of snow ahead that slows every one of the dead in it.', [A('swing', .2), R(.34, 't0'), FX(.4, 'ground', 'mist', 't0', .9), R(.6, 'near:260@t0', 'slow')])]),
        ('heavy', 'Heavy attack', [
            ('blizzard', 'Blizzard (today)', 'A 10 m blizzard for 6 s.', [A('slam', .2), dict(k='rain', t=.4, n=16, d=1.8, at='me', R=320, size=.5, hit=SMALL('impact', 'spark', .5)), R(.8, 'near:360@me', 'slow'), R(1.8, 'near:360@me', 'freeze')]),
            ('icewall', 'Ice Wall', 'A wall of ice rises ahead for 5 s; the dead can\'t pass it, and it bursts into shards when it breaks.', [A('slam', .2), TS(.4, 'front', 1.2), R(.5, 'near:200@front', 'knock'), FX(1.8, 'burst', 'nova', 'front', .8), R(1.85, 'near:300@front', 'stagger')]),
            ('avalanche', 'Avalanche', 'A rolling wave of ice runs ahead, knocking the dead down and freezing them.', [A('slam', .2), FX(.4, 'ground', 'wave', 't0', 1.1), R(.5, 't0', 'knock'), R(.6, 't1', 'freeze')])])]),
    dict(id='wyrmspine', cls='summoner', el='earth', slots=[
        ('light', 'Light attack', [
            ('pierce', 'Piercing Thrust (today)', 'Thrusts pierce 2 more of the dead in a line.', [A('thrust', .2), dict(k='beam', t=.3, d=.25, to='t1'), R(.34, 't0'), R(.4, 't1')]),
            ('fang', 'Dragon Fang', 'Every 4th thrust is a long lunge that throws the one struck 6 m back.', [A('thrust', .2), R(.34, 't0'), A('thrust', .6), R(.72, 't0'), dict(k='dash', t=.95, d=.2, to=[50, 0]), A('thrust', 1.0), FX(1.12, 'impact', 'spark', 't0', .9), R(1.14, 't0', 'fling')]),
            ('sweep', 'Spine Sweep', 'The pike swept wide at full length, hitting every one of the dead in front of you.', [A('spin', .2), R(.4, 't0', 'stagger'), R(.45, 't4', 'stagger'), R(.5, 't2', 'stagger')])]),
        ('heavy', 'Heavy attack', [
            ('quake', 'Shockwave (today)', 'A shockwave that staggers the dead within 8 m.', [A('slam', .2), FX(.42, 'burst', 'nova', 'me', 1.1), R(.5, 'near:460@me', 'stagger')]),
            ('spines', 'Wyrm\'s Spines', 'Stone spines burst up in a ring round you, throwing the dead off their feet.', [A('slam', .2), TS(.42, 'me', 1.2), R(.5, 'near:360@me', 'fling')]),
            ('vault', 'Pole Vault', 'You vault 5 m forward on the pike and land in a shockwave.', [dict(k='dash', t=.15, d=.45, to=[120, -30]), A('slam', .45), FX(.62, 'burst', 'nova', 't0', 1), R(.66, 'near:320@t0', 'knock')])])]),
    dict(id='eclipse', cls='summoner', el='holy', slots=[
        ('light', 'Light attack', [
            ('alternate', 'Frost and Sun (today)', 'Hits alternate frost and sun.', [A('thrust', .2), FX(.32, 'impact', 'spark', 't0', .7, 'frost'), R(.34, 't0', 'freeze'), A('thrust', .8), FX(.92, 'impact', 'core', 't4', .7), R(.94, 't4', 'burn')]),
            ('equinox', 'Equinox', 'A frozen one struck with sun bursts in steam, burning the dead beside it.', [A('thrust', .2), FX(.32, 'impact', 'spark', 't0', .7, 'frost'), R(.34, 't0', 'freeze'), A('thrust', .8), FX(.92, 'burst', 'big', 't0', .8), R(.95, 'near:260@t0', 'burn')]),
            ('corona', 'Corona', 'Every hit adds a ring of light round the blade; at five they fly into the dead in front.', [dict(k='orbit', t=.1, d=1.2, n=5), A('thrust', .3), A('thrust', .7), BOLT(1.3, 't0', .3, False, SMALL(), 'me', .5), BOLT(1.3, 't4', .3, False, SMALL(), 'me', .5), BOLT(1.3, 't2', .3, False, SMALL(), 'me', .5), R(1.6, 't0', 'burn'), R(1.6, 't4', 'burn'), R(1.6, 't2', 'burn')])]),
        ('heavy', 'Heavy attack', [
            ('twinwave', 'Twin Shockwave (today)', 'An ice shockwave, then a sun shockwave.', [A('slam', .2), TS(.42, 'me', 1, 'frost'), R(.48, 'near:340@me', 'freeze'), FX(1.1, 'burst', 'nova', 'me', 1.1), R(1.15, 'near:340@me', 'burn')]),
            ('totality', 'Totality', 'The light goes out round you for 3 s - the dead lose you - then the sun flares back and burns them.', [A('raise', .2), FX(.4, 'above', 'sky', 'me', .8, 'shadowfire'), R(.5, 'near:420@me', 'lost'), FX(1.6, 'burst', 'big', 'me', 1.2), R(1.65, 'near:420@me', 'burn')]),
            ('twilight', 'Twilight Beam', 'A beam half frost, half sun burns a line through the dead ahead, freezing then burning them.', [A('thrust', .2), dict(k='beam', t=.3, d=.8, to='t1', el='frost'), R(.4, 'line', 'freeze'), dict(k='beam', t=1.0, d=.6, to='t1'), R(1.1, 'line', 'burn')])])]),
    dict(id='fushammer', cls='spellsword', el='wind', slots=[
        ('light', 'Light attack', [
            ('stagger', 'Weight of the Mountain (today)', 'Every hit staggers the dead back a step.', [A('overhead', .2), FX(.42, 'impact', 'spark', 't0', .8), R(.44, 't0', 'stagger')]),
            ('fuswhisper', 'Fus Whisper', 'Every 3rd hit lets out a small FUS that knocks the one struck flat.', [A('swing', .2), R(.34, 't0', 'stagger'), A('swing', .6), R(.74, 't0', 'stagger'), A('overhead', 1.0), FX(1.22, 'impact', 'core', 't0', .9), R(1.24, 't0', 'knock')]),
            ('galehammer', 'Gale Hammer', 'Each hit throws a gust through the one struck that pushes the dead behind it back too.', [A('swing', .2), FX(.32, 'impact', 'spark', 't0', .8), R(.34, 't0', 'stagger'), FX(.4, 'ground', 'wave', 't0', .6), R(.5, 't1', 'stagger')])]),
        ('heavy', 'Heavy attack (a Shout)', [
            ('fus', 'FUS (today)', 'A short roaring cone (5 m) that knocks down the dead in front of you.', [A('shout', .2), FX(.45, 'ground', 'wave', 'front', 1), R(.5, 'near:300@front', 'knock')]),
            ('yol', 'YOL', 'The hammer\'s head breathes the Fire Breath Shout: a cone of fire that sets the dead in front burning.', [A('shout', .2), dict(k='beam', t=.4, d=.8, to='t0', fork=['t1', 't4'], el='fire'), R(.5, 't0', 'burn'), R(.55, 't1', 'burn'), R(.55, 't4', 'burn')]),
            ('fo', 'FO', 'The Frost Breath Shout: a cone of frost that freezes the dead in front of you.', [A('shout', .2), dict(k='beam', t=.4, d=.8, to='t0', fork=['t1', 't4'], el='frost'), R(.5, 't0', 'freeze'), R(.55, 't1', 'freeze'), R(.55, 't4', 'freeze')])])]),
    dict(id='giantclub', cls='spellsword', el='wind', slots=[
        ('light', 'Light attack', [
            ('launch', 'Giant Launch (today)', 'Every hit sends one of the dead flying into the sky.', [A('overhead', .2), FX(.42, 'impact', 'core', 't0', .8), R(.44, 't0', 'fling', dist=900)]),
            ('bowl', 'Bowling', 'Every hit sends the one struck sliding back into the dead behind it, knocking them all down.', [A('swing', .2), FX(.32, 'impact', 'spark', 't0', .8), R(.34, 't0', 'fling', dist=300), R(.55, 't1', 'knock'), R(.6, 't3', 'knock')]),
            ('thump', 'Thump', 'Every hit drives the one struck into the ground to its knees; it is stuck there for 2 s.', [A('overhead', .2), FX(.42, 'impact', 'core', 't0', .8), R(.44, 't0', 'shrink'), R(.44, 't0', 'stun')])]),
        ('heavy', 'Heavy attack', [
            ('stomp', 'Giant Stomp (today)', 'A ground stomp that knocks down every one of the dead within 8 m.', [A('slam', .2), FX(.42, 'burst', 'nova', 'me', 1.2), R(.5, 'near:460@me', 'knock')]),
            ('mammoth', 'Mammoth Charge', 'You charge 6 m with the club out in front, flinging the dead in your path.', [dict(k='dash', t=.15, d=.5, to=[140, -40]), A('swing', .3), R(.4, 't0', 'fling'), R(.5, 't1', 'fling')]),
            ('skyfall', 'Skyfall', 'The club slammed so hard the dead within 5 m are thrown up into the air, then come crashing down.', [A('slam', .2), FX(.42, 'burst', 'nova', 'me', 1), R(.5, 'near:360@me', 'lift'), R(2.0, 'near:360@me', 'die')])])]),
    dict(id='soulrender', cls='summoner', el='spirit', slots=[
        ('light', 'Light attack', [
            ('trap', 'Soul Trap (today)', 'Every kill traps a soul: the gem fills and glows brighter.', [A('swing', .2), R(.34, 't0', 'die'), dict(k='motes', t=.45, **{'from': 't0'}, to='me', d=.6)]),
            ('siphon', 'Soul Siphon', 'Every hit draws a wisp of soul out of the one struck and into you, healing you a little.', [A('swing', .2), FX(.32, 'impact', 'drain', 't0', .7), R(.34, 't0', 'drain'), dict(k='motes', t=.4, **{'from': 't0'}, to='me', d=.5)]),
            ('soulburst', 'Soul Burst', 'Kills tear the soul out in a burst that staggers the dead round it.', [A('swing', .2), R(.34, 't0', 'die'), FX(.38, 'burst', 'big', 't0', .7), R(.42, 'near:260@t0', 'stagger')])]),
        ('heavy', 'Heavy attack (a full gem)', [
            ('storm', 'Soul Storm (today)', 'With a full gem: the trapped souls rise as spectral warriors and fight beside you for 12 s.', [A('raise', .2), FX(.4, 'burst', 'nova', 'me', .8), dict(k='ghost', t=.6, d=1.8, at=[60, 60], face='t0', swings=[.6, 1.1]), dict(k='ghost', t=.7, d=1.8, at=[-60, 80], face='t4', swings=[.7, 1.2]), R(1.3, 't0', 'die'), R(1.5, 't4', 'die')]),
            ('wraithwind', 'Wraith Wind', 'With a full gem: the souls stream out as a whirlwind round you for 6 s, cutting the dead that come close.', [A('raise', .2), dict(k='orbit', t=.3, d=1.8, n=8), R(.8, 'near:300@me', 'drain'), R(1.6, 'near:300@me', 'die')]),
            ('dremora', 'Dremora Lord', 'With a full gem: all the souls together call one great Dremora warrior to fight for you for 20 s.', [A('slam', .2), FX(.4, 'above', 'pillar', [-40, 90], .8), dict(k='ghost', t=.6, d=2.2, at=[-40, 90], face='t0', swings=[.9, 1.5, 2.0]), R(1.4, 't0', 'die'), R(2.1, 't4', 'die')])])]),
    dict(id='chaurus', cls='alchemist', el='poison', slots=[
        ('light', 'Light attack', [
            ('venom', 'Venom (today)', 'Hits poison the dead.', [A('swing', .2), FX(.32, 'impact', 'drain', 't0', .7), R(.34, 't0', 'poison')]),
            ('paralytic', 'Paralytic Bite', 'Three hits on the same one of the dead paralyse it for 2 s.', [A('swing', .2), R(.34, 't0', 'poison'), A('swing', .55), A('swing', .9), FX(1.02, 'impact', 'core', 't0', .7), R(1.04, 't0', 'stun')]),
            ('acidedge', 'Acid Edge', 'Hits eat through armour: the poison stacks twice as fast on armoured dead.', [A('swing', .2), FX(.32, 'impact', 'drain', 't0', .9), R(.34, 't0', 'poison'), FX(.5, 'ground', 'mist', 't0', .5)])]),
        ('heavy', 'Heavy attack', [
            ('spray', 'Venom Spray (today)', 'A spray of venom in a cone.', [A('swing', .2), dict(k='beam', t=.35, d=.5, to='t0', fork=['t1', 't4']), R(.45, 't0', 'poison'), R(.5, 't1', 'poison'), R(.5, 't4', 'poison')]),
            ('brood', 'Chaurus Brood', 'The slam bursts a sac of chaurus young that swarm and bite the dead near you.', [A('slam', .2), FX(.42, 'burst', 'big', 'me', .7), BOLT(.5, 't0', .5, True, SMALL('impact', 'drain', .5), 'me', .4), BOLT(.55, 't4', .5, True, SMALL('impact', 'drain', .5), 'me', .4), BOLT(.6, 't2', .5, True, SMALL('impact', 'drain', .5), 'me', .4), R(1.0, 't0', 'poison'), R(1.05, 't4', 'poison'), R(1.1, 't2', 'poison')]),
            ('spit', 'Hunter\'s Spit', 'A glob of venom flung 10 m that bursts into a pool the dead rot in.', [A('swing', .2), BOLT(.3, 't1', .5, True, SMALL('burst', 'big', .6), 'hand', .7), FX(.85, 'ground', 'mist', 't1', .9), R(.9, 'near:260@t1', 'poison')])])]),
    dict(id='bound', cls='alchemist', el='shadowfire', slots=[
        ('light', 'Light attack', [
            ('brand', 'Brand (today)', 'Hits brand the dead with a violet mark.', [A('swing', .2), FX(.32, 'impact', 'core', 't0', .6), dict(k='mark', t=.35, at='t0', d=1.4), R(.34, 't0')]),
            ('binding', 'Binding Chain', 'Each hit chains the one struck to the nearest other: whatever hurts one hurts both.', [A('swing', .2), FX(.32, 'impact', 'core', 't0', .6), ARC(.4, 't0', 't4', .9), R(.34, 't0', 'shackle'), R(.45, 't4', 'shackle')]),
            ('banish', 'Banish', 'The 4th hit on the same one banishes it back to Oblivion in a burst of violet fire.', [A('swing', .2), A('swing', .5), A('swing', .8), A('overhead', 1.1), FX(1.32, 'burst', 'big', 't0', .9), R(1.34, 't0', 'shrink'), R(1.36, 'near:240@t0', 'burn')])]),
        ('heavy', 'Heavy attack', [
            ('brandslam', 'Branding Slam (today)', 'A slam that brands every one of the dead within 6 m.', [A('slam', .2), FX(.42, 'ground', 'rune', 'me', 1.1), R(.5, 'near:400@me', 'burn')]),
            ('chains', 'Chains of Oblivion', 'Violet chains burst from the ground and hold every one of the dead within 6 m for 3 s.', [A('slam', .2), FX(.42, 'ground', 'rune', 'me', 1), R(.5, 'near:400@me', 'shackle')]),
            ('gate', 'Oblivion Gate', 'The slam tears a small gate open ahead that pulls the dead in for 2 s, then snaps shut in fire.', [A('slam', .2), FX(.42, 'ground', 'rune', 't0', .9), R(.5, 'near:340@t0', 'pull'), FX(1.6, 'burst', 'nova', 't0', 1), R(1.65, 'near:340@t0', 'die')])])]),
    dict(id='apocrypha', cls='summoner', el='poison', slots=[
        ('light', 'Cast (light)', [
            ('lash', 'Tentacle Lash (today)', 'A tentacle lashes up from the ground at the one you aim at.', [A('cast', .2), TS(.4, 't0', .7), R(.45, 't0', 'fling', dist=200)]),
            ('eye', 'Watcher\'s Eye', 'An eye of Hermaeus Mora opens over the one you aim at; the dead near it forget you for 3 s.', [A('cast', .2), FX(.4, 'above', 'sky', 't0', .5), R(.6, 'near:300@t0', 'lost')]),
            ('pages', 'Black Pages', 'Pages tear from the book and fly out, slicing the dead in front of you.', [A('cast', .2), BOLT(.25, 't0', .4, True, SMALL(size=.4), size=.4), BOLT(.3, 't4', .4, True, SMALL(size=.4), size=.4), BOLT(.35, 't2', .45, True, SMALL(size=.4), size=.4), R(.65, 't0', 'bleed'), R(.7, 't4', 'bleed'), R(.8, 't2', 'bleed')])]),
        ('heavy', 'Hold (heavy)', [
            ('ring', 'Drowning Ring (today)', 'A ring of tentacles bursts round you and drags the dead within 6 m under for 5 s.', [A('raise', .2), TS(.42, 'me', 1.1), R(.5, 'near:400@me', 'shrink'), R(.5, 'near:400@me', 'stun')]),
            ('seeker', 'Seeker', 'A Seeker rises beside you for 10 s and casts at the dead you fight.', [A('cast', .2), FX(.35, 'ground', 'mist', [-50, 60], .6), dict(k='ghost', t=.5, d=2.0, at=[-50, 60], face='t0', swings=[]), BOLT(.9, 't0', .4, True, SMALL(), [-50, 60], .6), BOLT(1.5, 't4', .4, True, SMALL(), [-50, 60], .6), R(1.3, 't0', 'poison'), R(1.9, 't4', 'poison')]),
            ('lurker', 'Lurker\'s Arm', 'One giant tentacle rises and sweeps a wide arc in front of you, knocking every one of the dead down.', [A('raise', .2), TS(.4, 't4', 1.1), FX(.6, 'ground', 'wave', 't0', 1), R(.6, 't4', 'knock'), R(.7, 't0', 'knock'), R(.8, 't2', 'knock')])])]),
    dict(id='spriggan', cls='summoner', el='poison', slots=[
        ('light', 'Light attack', [
            ('heartsap', 'Heartsap (today)', 'Hits heal you a little.', [A('swing', .2), FX(.32, 'impact', 'core', 't0', .6), R(.34, 't0'), dict(k='motes', t=.4, **{'from': 't0'}, to='me', d=.5, c=['#0a3a10', '#6aff7a', '#e8ffd0'])]),
            ('swarm', 'Swarm', 'Hits shake loose a swarm of glowing insects that keeps stinging the one struck.', [A('swing', .2), R(.34, 't0'), dict(k='orbit', t=.4, d=1.2, n=6), R(.6, 't0', 'poison')]),
            ('thorn', 'Thornlash', 'Hits leave thorns in the dead that make them bleed.', [A('swing', .2), FX(.32, 'impact', 'spark', 't0', .7), R(.34, 't0', 'bleed'), A('swing', .8), R(.94, 't4', 'bleed')])]),
        ('heavy', 'Heavy attack', [
            ('roots', 'Roots (today)', 'Roots burst from the ground and hold every one of the dead within 6 m for 4 s.', [A('slam', .2), TS(.42, 'me', 1, 'earth'), R(.5, 'near:400@me', 'shackle')]),
            ('grove', 'Spriggan\'s Grove', 'A ring of glowing growth spreads round you for 6 s: the party in it heals and the dead in it slow.', [A('slam', .2), FX(.42, 'ground', 'rune', 'me', 1.1), R(.6, 'near:380@me', 'slow')]),
            ('wildcall', 'Call of the Wild', 'A spectral bear charges out of the wood ahead, knocking the dead aside.', [A('slam', .2), dict(k='ghost', t=.4, d=1.2, at=[0, 80], face='t1', swings=[.4, .8]), R(.8, 't0', 'fling'), R(1.0, 't1', 'knock')])])]),
    dict(id='wardshield', cls='spellsword', el='holy', slots=[
        ('block', 'Block (hold)', [
            ('ward', 'Ward (today)', 'Hold it up: the dead can\'t hit you from the front.', [R(.1, 't0', 'flinch'), FX(.2, 'impact', 'core', 'front', .6), R(.6, 't0', 'flinch')]),
            ('reflect', 'Reflecting Ward', 'Blows you block flash back as light and burn the one that struck.', [R(.1, 't0', 'flinch'), FX(.2, 'impact', 'core', 'front', .6), BOLT(.3, 't0', .15, False, SMALL(), 'front', .5), R(.45, 't0', 'burn')]),
            ('dragonward', 'Dragonguard', 'Block a blow at the last moment and a flash stuns every one of the dead in front of you.', [R(.1, 't0', 'flinch'), FX(.25, 'burst', 'nova', 'front', .9), R(.3, 't0', 'stun'), R(.32, 't4', 'stun'), R(.34, 't2', 'stun')])]),
        ('bash', 'Bash (heavy)', [
            ('charge', 'Shield Charge (today)', 'A shield charge that flings the dead in your path.', [dict(k='dash', t=.15, d=.4, to=[120, -30]), A('punch', .2), R(.35, 't0', 'fling'), R(.45, 't1', 'fling')]),
            ('sunbash', 'Sun Bash', 'The bash bursts a ring of light that blinds the dead within 4 m.', [A('punch', .2), FX(.3, 'burst', 'nova', 'front', 1), R(.35, 't0', 'knock'), R(.4, 'near:300@front', 'blind')]),
            ('shieldwall', 'Shield Wall', 'Plant the shield: a wall of light stands in front of you for 4 s that the dead can\'t pass.', [A('slam', .2), FX(.4, 'above', 'pillar', 'front', .8), R(.5, 'near:260@front', 'knock'), R(1.2, 'near:260@front', 'burn')])])]),
    dict(id='sweetroll', cls='summoner', el='fire', slots=[
        ('throw', 'The throw', [
            ('sing', 'Singing Roll (today)', 'Throw it: it sings a little Nord tune, and every one of the dead nearby runs to it.', [A('throw', .2), BOLT(.3, 'front', .5, True, None, 'hand', .4), R(.9, 'near:500@front', 'pull')]),
            ('bounce', 'Bouncing Roll', 'It bounces three times, each bounce a little burst of fire.', [A('throw', .2), BOLT(.3, 't0', .35, True, SMALL('burst', 'big', .5), 'hand', .4), BOLT(.7, 't4', .35, True, SMALL('burst', 'big', .5), 't0', .4), BOLT(1.1, 't2', .35, True, SMALL('burst', 'big', .5), 't4', .4), R(.66, 't0', 'burn'), R(1.06, 't4', 'burn'), R(1.46, 't2', 'burn')]),
            ('sticky', 'Sticky Roll', 'It sticks to the one it hits, and the rest of the dead chase that one.', [A('throw', .2), BOLT(.3, 't0', .45, True, None, 'hand', .4), dict(k='mark', t=.8, at='t0', d=1.4), R(1.0, 'near:500@t0', 'pull')])]),
        ('end', 'What it does after', [
            ('fireball', 'Fireball (today)', 'After 6 s it explodes in a fireball. (Someone always steals it first.)', [FX(.2, 'impact', 'core', 'front', .4), R(.2, 'near:400@front', 'pull'), FX(1.4, 'burst', 'big', 'front', 1.2), R(1.45, 'near:340@front', 'die')]),
            ('sugarrush', 'Sugar Rush', 'It bursts into a sweet cloud that sends the dead in it running from you for 4 s.', [FX(.2, 'impact', 'core', 'front', .4), R(.2, 'near:400@front', 'pull'), FX(1.4, 'ground', 'mist', 'front', 1.1), R(1.5, 'near:340@front', 'cower')]),
            ('inferno', 'Cinnamon Inferno', 'It bursts into a ring of fire that burns for 5 s.', [FX(.2, 'impact', 'core', 'front', .4), R(.2, 'near:400@front', 'pull'), FX(1.4, 'ground', 'rune', 'front', 1), R(1.5, 'near:340@front', 'burn'), R(2.4, 'near:340@front', 'die')])])]),
    dict(id='atronach', cls='summoner', el='fire', slots=[
        ('throw', 'The throw', [
            ('flame', 'Flame Atronach (today)', 'Throw it: a knee-high Flame Atronach pops out and spins, blasting the dead round it with fire for 10 s.', [A('throw', .2), BOLT(.3, 'front', .5, True, SMALL('burst', 'big', .5), 'hand', .4), dict(k='ghost', t=.85, d=1.4, at=[0, 160], face='t0', swings=[.4, .8], el='fire'), R(1.2, 'near:260@front', 'burn')]),
            ('frostatro', 'Frost Atronach', 'A little Frost Atronach instead: it stamps the ground and freezes the dead round it.', [A('throw', .2), BOLT(.3, 'front', .5, True, SMALL('burst', 'spikes', .5, ), 'hand', .4, 'frost'), dict(k='ghost', t=.85, d=1.4, at=[0, 160], face='t0', swings=[.5], el='frost'), TS(1.3, 'front', .8, 'frost'), R(1.35, 'near:260@front', 'freeze')]),
            ('stormatro', 'Storm Atronach', 'A little Storm Atronach: it spins and throws lightning to the dead round it.', [A('throw', .2), BOLT(.3, 'front', .5, True, SMALL('impact', 'spark', .5), 'hand', .4, 'shock'), dict(k='ghost', t=.85, d=1.4, at=[0, 160], face='t0', swings=[.5], el='shock'), ARC(1.2, 'front', 't0', .3), ARC(1.3, 'front', 't4', .3), R(1.25, 't0', 'shock'), R(1.35, 't4', 'shock')])]),
        ('end', 'When it\'s done', [
            ('dance', 'The Dance (today)', 'It dances when it\'s done, then fades.', [dict(k='ghost', t=.1, d=1.6, at=[0, 160], face='me', swings=[.3, .6, .9, 1.2], el='fire'), FX(1.7, 'impact', 'core', 'front', .5)]),
            ('lastblast', 'Last Blast', 'When it\'s done it bursts in fire, burning every one of the dead round it.', [dict(k='ghost', t=.1, d=1.0, at=[0, 160], face='t0', swings=[.4], el='fire'), FX(1.1, 'burst', 'big', 'front', 1.1), R(1.15, 'near:300@front', 'burn')]),
            ('hopback', 'Hop Back', 'When it\'s done it hops back into your hand: one more throw.', [dict(k='ghost', t=.1, d=1.0, at=[0, 160], face='me', swings=[.4], el='fire'), BOLT(1.0, 'me', .5, True, None, 'front', .4)])])]),
    dict(id='eggsac', cls='summoner', el='frost', slots=[   # (Noah, Nov 30: "This should be an ice color")
        ('throw', 'The throw', [
            ('web', 'Webs (today)', 'Throw it: it bursts into webs that stick the dead in place for 6 s while spiderlings bite them.', [A('throw', .2), BOLT(.3, 't0', .5, True, SMALL('burst', 'big', .5), 'hand', .4), FX(.85, 'ground', 'rune', 't0', .9), R(.9, 'near:300@t0', 'shackle')]),
            ('broodmother', 'Brood Mother', 'One big frostbite spider bursts out instead and fights for you for 10 s.', [A('throw', .2), BOLT(.3, 't0', .5, True, SMALL('burst', 'big', .5), 'hand', .4), dict(k='ghost', t=.85, d=1.6, at=[40, 200], face='t0', swings=[.5, 1.0]), R(1.4, 't0', 'die'), R(1.9, 't4', 'poison')]),
            ('frostweb', 'Frostbite Web', 'The webs are rimed with frost: the dead stuck in them freeze solid.', [A('throw', .2), BOLT(.3, 't0', .5, True, SMALL('burst', 'spikes', .5), 'hand', .4, 'frost'), FX(.85, 'ground', 'rune', 't0', .9, 'frost'), R(.9, 'near:300@t0', 'freeze')])]),
        ('end', 'The webbed dead', [
            ('double', 'Double Damage (today)', 'The webbed dead take double damage.', [FX(.2, 'ground', 'rune', 't0', .9), R(.2, 'near:300@t0', 'shackle'), A('swing', .8), FX(.92, 'impact', 'core', 't0', 1), R(.95, 't0', 'die')]),
            ('venomburst', 'Venom Burst', 'When the web fades it bursts in venom on every one still in it.', [FX(.2, 'ground', 'rune', 't0', .9), R(.2, 'near:300@t0', 'shackle'), FX(1.4, 'burst', 'big', 't0', 1), R(1.45, 'near:300@t0', 'poison')]),
            ('cocoon', 'Cocoon', 'The dead that die in the web are wrapped up, and burst into more spiderlings.', [FX(.2, 'ground', 'rune', 't0', .9), R(.2, 'near:300@t0', 'shackle'), R(.9, 't0', 'die'), BOLT(1.1, 't4', .4, True, SMALL('impact', 'drain', .4), 't0', .4), BOLT(1.15, 't2', .4, True, SMALL('impact', 'drain', .4), 't0', .4), R(1.5, 't4', 'poison'), R(1.55, 't2', 'poison')])])]),
]
# the wonders (Nov 27: "the wonders aren't in the weapon & effects"): each its model, its look, and what its description says it does
def JAV(t, to, d, curve, frm, size=1.0): return dict(BOLT(t, to, d, curve, None, frm, size), model='javelin', len=150)
# the wonders (Nov 27: "the wonders aren't in the weapon & effects"; "it needs to look and have the more customizable options like the
# class weapons tab"): each its model, its five looks, how strong its look is, and each of its moves with three designs - the first
# what it does today - played as its description says
WONDERS = [
    dict(id='soulcaller', key='soulcaller', cls='summoner', name='Soulcaller\'s Staff', el='spirit', look='o2', who='Summoner\'s wonder (The Ghost Pride)',
         text='Hold to cast: each of the dead the beam kills gives a soul. Every 20 souls: a spectral sabre cat for 45 s (max 3).',
         slots=[('hold', 'Hold: the soul beam', [
             ('soulbeam', 'Soul Beam (today)', 'A beam of soul-light from the staff\'s head; each of the dead it kills gives you a soul.',
              [A('hold', .2, 2.3), dict(k='beam', t=.3, d=2.2, to='t0'), R(.4, 't0', 'drain'), R(1.6, 't0', 'die'), dict(k='motes', t=1.65, **{'from': 't0'}, to='me', d=.6)]),
             ('soulchain', 'Soul Chain', 'The beam leaps from the one it holds to two more; every kill on the chain gives a soul.',
              [A('hold', .2, 2.3), dict(k='beam', t=.3, d=2.2, to='t0', fork=['t1', 't4']), R(.4, 't0', 'drain'), R(.5, 't1', 'drain'), R(.5, 't4', 'drain'), R(1.7, 't1', 'die'), dict(k='motes', t=1.75, **{'from': 't1'}, to='me', d=.6), R(2.1, 't0', 'die')]),
             ('harvest', 'Soul Harvest', 'The beam tears souls out of every one of the dead near the one it holds, streaming back to you.',
              [A('hold', .2, 2.3), dict(k='beam', t=.3, d=2.2, to='t0'), R(.5, 'near:300@t0', 'drain'), dict(k='motes', t=.8, **{'from': 't0'}, to='me', d=1.4), dict(k='motes', t=1.0, **{'from': 't4'}, to='me', d=1.2), R(2.2, 'near:300@t0', 'die')])]),
           ('souls', 'Every 20 souls', [
             ('cat', 'Spectral sabre cat (today)', 'A spectral sabre cat leaps out of the light and hunts for 45 s (up to 3).',
              [FX(.2, 'burst', 'nova', 'me', .6), dict(k='ghost', t=.4, d=2.4, at=[-80, 60], face='t0', swings=[.8, 1.4, 2.0]), R(1.3, 't0', 'die'), R(1.9, 't4', 'die')]),
             ('pack', 'Spectral wolf pack', 'Two spectral wolves instead of one cat: faster, weaker, they bring the dead down together.',
              [FX(.2, 'burst', 'nova', 'me', .6), dict(k='ghost', t=.4, d=2.2, at=[-60, 40], face='t0', swings=[.7, 1.2]), dict(k='ghost', t=.55, d=2.2, at=[-90, -80], face='t4', swings=[.8, 1.3]), R(1.2, 't0', 'die'), R(1.4, 't4', 'die')]),
             ('storm', 'Soul storm', 'The souls burst out of you as a storm of spirits that circle you and strike the dead that come close.',
              [FX(.2, 'burst', 'big', 'me', .5), dict(k='orbit', t=.3, d=2.3, n=5), BOLT(.9, 't4', .3, False, SMALL(), 'me', .5), BOLT(1.3, 't0', .3, False, SMALL(), 'me', .5), BOLT(1.7, 't2', .35, False, SMALL(), 'me', .5), R(1.2, 't4', 'die'), R(1.6, 't0', 'die'), R(2.05, 't2', 'die')])])]),
    dict(id='javelin', key='javelin', cls='destruction', name='Wyrmspine Javelin', el='fire', els=['fire', 'frost', 'shock'], look='o5', who='Destruction\'s wonder (The Eye of Magnus)',
         text='Hold attack to charge, let go to throw: it bursts in your other hand\'s element, bigger the longer you held. A kill sends it on to the next enemy; then it flies back to you.',
         slots=[('throw', 'Hold, then throw', [
             ('bounce', 'Bursting throw (today)', 'It bursts in your other hand\'s element where it lands; a kill sends it on to the next of the dead.',
              [A('hold', .2, .9), FX(.3, 'impact', 'drain', 'me', .5), A('throw', 1.1), JAV(1.15, 't0', .35, False, 'hand'), FX(1.5, 'burst', 'big', 't0', .7), R(1.55, 't0', 'die'), JAV(1.7, 't1', .4, True, 't0', .8), FX(2.1, 'impact', 'spark', 't1', .8), R(2.1, 't1', 'die')]),
             ('pierce', 'Piercing throw', 'It flies straight through every one of the dead in a line, a trail of its element behind it.',
              [A('hold', .2, .9), FX(.3, 'impact', 'drain', 'me', .5), A('throw', 1.1), JAV(1.15, 't1', .5, False, 'hand'), R(1.35, 'line', 'die'), FX(1.65, 'ground', 'wave', 't1', .7)]),
             ('impale', 'Impaling throw', 'It pins the first of the dead to the ground and the element erupts round it a moment later.',
              [A('hold', .2, .9), FX(.3, 'impact', 'drain', 'me', .5), A('throw', 1.1), JAV(1.15, 't0', .35, False, 'hand'), R(1.5, 't0', 'freeze'), dict(k='mark', t=1.5, at='t0', d=.9), FX(2.3, 'burst', 'spikes', 't0', .8), R(2.35, 'near:300@t0', 'die')])]),
           ('back', 'Its return', [
             ('fly', 'Flies back (today)', 'It flies back to your hand.',
              [JAV(.3, 't0', .01, False, 't0', .6), JAV(.4, 'me', .6, True, 't0', .8), A('cast', 1.0)]),
             ('cleave', 'Cleaving return', 'On its way back it cuts through the dead between it and you.',
              [JAV(.4, 'me', .6, False, 't1', .8), R(.6, 'line', 'die'), A('cast', 1.0)]),
             ('storm', 'Storm return', 'Lightning follows it back, striking the dead it passes.',
              [JAV(.4, 'me', .7, True, 't0', .8), ARC(.5, 't0', 't4', .3), ARC(.7, 't4', 't2', .3), R(.55, 't4', 'shock'), R(.75, 't2', 'shock'), A('cast', 1.1)])])]),
    dict(id='mutagen', key='flaskweap_philosopher', cls='alchemist', name='Flask Lock Pistol', el='poison', look='o1', who='Alchemist\'s wonder (The Elixir of Aetherius)',
         text='Hold block: throws a flask every 0.5 s, cycling the six elements. Power attack: throws the next flask. And its normal staff attacks.',
         slots=[('block', 'Hold block: the flasks', [
             ('six', 'Six elements (today)', 'A flask every 0.5 s, each the next of the six elements.',
              [A('throw', .2), BOLT(.25, 't0', .5, True, SMALL('burst', 'big', .5), 'hand', .5, 'fire'), A('throw', .7), BOLT(.75, 't4', .5, True, SMALL('burst', 'nova', .5), 'hand', .5, 'frost'), A('throw', 1.2), BOLT(1.25, 't2', .5, True, SMALL('impact', 'spark', .7), 'hand', .5, 'shock'), A('throw', 1.7), BOLT(1.75, 't1', .5, True, SMALL('ground', 'rune', .5), 'hand', .5, 'poison'),
               R(.75, 't0', 'burn'), R(1.25, 't4', 'freeze'), R(1.75, 't2', 'shock'), R(2.25, 't1', 'poison')]),
             ('volley', 'Volley', 'Every second, three flasks at once in a fan, the same element, cycling.',
              [A('throw', .2), BOLT(.25, 't0', .5, True, SMALL('burst', 'big', .45), 'hand', .5, 'fire'), BOLT(.25, 't4', .5, True, SMALL('burst', 'big', .45), 'hand', .5, 'fire'), BOLT(.25, 't2', .55, True, SMALL('burst', 'big', .45), 'hand', .5, 'fire'), R(.75, 't0', 'burn'), R(.75, 't4', 'burn'), R(.8, 't2', 'burn'),
               A('throw', 1.2), BOLT(1.25, 't0', .5, True, SMALL('burst', 'nova', .45), 'hand', .5, 'frost'), BOLT(1.25, 't1', .5, True, SMALL('burst', 'nova', .45), 'hand', .5, 'frost'), BOLT(1.25, 't3', .55, True, SMALL('burst', 'nova', .45), 'hand', .5, 'frost'), R(1.75, 't0', 'freeze'), R(1.75, 't1', 'freeze'), R(1.8, 't3', 'freeze')]),
             ('mortar', 'Mortar', 'One big flask every 1.5 s, lobbed high, bursting wide where it lands.',
              [A('throw', .2), BOLT(.25, 't0', .8, True, SMALL('burst', 'big', 1.0), 'hand', .8, 'poison'), R(1.1, 'near:320@t0', 'poison'), R(1.9, 't0', 'die')])]),
           ('strike', 'Its staff strike', [
             ('strike', 'Staff strike (today)', 'The staff\'s normal strike: the dead stagger.', [A('swing', .2), FX(.32, 'impact', 'core', 't0', .6), R(.34, 't0', 'stagger')]),
             ('mutate', 'Mutating strike', 'Each strike marks the dead with a mutation that bursts a second later in the last flask\'s element.',
              [A('swing', .2), FX(.32, 'impact', 'core', 't0', .5), dict(k='mark', t=.35, at='t0', d=1.0), FX(1.35, 'burst', 'big', 't0', .6), R(1.4, 'near:240@t0', 'poison')]),
             ('splash', 'Acid splash', 'Each strike splashes acid off the staff\'s head over the dead in front of you.',
              [A('swing', .2), FX(.32, 'impact', 'spark', 't0', .9), R(.36, 'near:220@t0', 'poison')])])]),
    dict(id='slayer', key='cls_dragonslayer_slayer', cls='spellsword', name='Dragon Slayer', el='holy', look='o3', who='Spellsword\'s wonder (The Slayer\'s Oath)',
         text='Light: a golden fireball, 2x damage to dragons. Heavy: 5 s of golden fireballs on the dead within 20 m.',
         slots=[('light', 'Light attack', [
             ('fireball', 'Golden fireball (today)', 'Each swing looses a golden fireball; twice the damage to dragons.', [A('swing', .2), BOLT(.3, 't0', .35, False, SMALL('burst', 'big', .6), 'hand', .8), R(.66, 't0', 'die')]),
             ('wave', 'Golden wave', 'Each swing sends a crescent of golden fire along the ground through the dead in front of you.', [A('swing', .2), FX(.35, 'ground', 'wave', 'front', .9), R(.5, 'line', 'burn'), R(.9, 't0', 'die')]),
             ('brand', 'Dragonbane brand', 'Hits brand the dead in gold; the third brand on one bursts in golden fire.', [A('swing', .2), FX(.32, 'impact', 'core', 't0', .5), A('swing', .6), FX(.72, 'impact', 'core', 't0', .5), A('swing', 1.0), dict(k='mark', t=1.1, at='t0', d=.6), FX(1.15, 'burst', 'big', 't0', .8), R(1.2, 'near:260@t0', 'die')])]),
           ('heavy', 'Heavy attack', [
             ('rain', 'Golden rain (today)', '5 s of golden fireballs falling on the dead within 20 m.', [A('slam', .2), dict(k='rain', t=.4, n=14, d=2.2, at='t0', R=260, size=.7, hit=SMALL('burst', 'big', .45)), R(1.0, 'near:300@t0', 'burn'), R(2.3, 'near:300@t0', 'die')]),
             ('sovngarde', 'Light of Sovngarde', 'A pillar of golden light falls where you strike and the dead in it burn away.', [A('slam', .2), FX(.42, 'above', 'pillar', 't0', 1.1), R(.6, 'near:300@t0', 'burn'), R(1.6, 'near:300@t0', 'die')]),
             ('dragon', 'Spectral dragon', 'A spectral dragon\'s breath of golden fire sweeps across the dead in front of you.', [A('slam', .2), dict(k='beam', t=.4, d=1.4, to='t1'), R(.6, 'line', 'burn'), R(1.6, 'line', 'die'), FX(.5, 'ground', 'mist', 't0', .9)])])]),
    dict(id='bane', key='fang', cls='summoner', name='Alduin\'s Bane', el='fire', look='o2', who='The last weapon (the Hall of the Awakened)',
         text='Light: Ash of Helgen - the fire pulled into the one struck until it pops, embers on the ground, the fire spreading to those beside it. Heavy: a pillar of white wind 3 m before you that hurls the dead near it away.',
         slots=[('light', 'Light attack', [
             ('meteor', 'Meteor on each hit', 'A large meteor falls on each of the dead you hit.', [A('swing', .2), R(.34, 't0', 'flinch'), FX(.4, 'above', 'sky', 't0', 1), R(1.0, 'near:300@t0', 'die')]),
             ('shout', 'World-Eater\'s breath', 'Each swing breathes a short cone of Alduin\'s fire through the dead in front of you.', [A('swing', .2), dict(k='beam', t=.3, d=.6, to='t0'), R(.4, 'near:200@t0', 'burn'), R(1.0, 't0', 'die')]),
             ('ash', 'Ash of Helgen (today)', 'Hits burn the dead to ash that falls and smoulders, spreading to those next to them.', [A('swing', .2), FX(.32, 'impact', 'drain', 't0', .7), R(.4, 't0', 'burn'), FX(.9, 'ground', 'mist', 't0', .8), R(1.1, 'near:240@t0', 'burn'), R(1.6, 't0', 'die')])]),
           ('heavy', 'Heavy attack', [
             ('tornado', 'White tornado (today)', 'A pillar of white wind pours down before you and hurls the dead near it away; the rest stagger.', [A('slam', .2), FX(.4, 'above', 'pillar', 'front', 1.2, 'wind'), R(.7, 'near:420@front', 'fling'), R(1.6, 'all', 'stagger')]),
             ('firestorm', 'Firestorm', 'A ring of Alduin\'s fire bursts out round you and the ground burns.', [A('slam', .2), FX(.4, 'burst', 'nova', 'me', 1.3), FX(.6, 'ground', 'wave', 'me', 1.1), R(.6, 'near:420@me', 'burn'), R(1.5, 'near:420@me', 'die')]),
             ('timewound', 'Time-Wound', 'Time stops round the blade: the dead freeze where they stand, then shatter.', [A('slam', .2), FX(.4, 'burst', 'nova', 'front', 1.1, 'arcane'), R(.5, 'all', 'freeze'), R(1.7, 'all', 'shatter')])])]),
]

# ------------------------------------------------------------------------------------------------ the lore (Nov 26 late: "add one more tab in the workshop for
# the story for CoA, the easter eggs, and trials - all of the lore essentially"): read from the mod itself, so it is what the game says
def lore():
    import re
    gen = (ROOT / 'src' / 'Generated.h').read_text()
    trials = re.findall(r'TrialDef\{ "(\w+)", "([^"]+)", "([^"]+)", "[^"]*", "([^"]+)"', gen)
    vo = json.loads((ROOT / 'docs' / 'altarvo_lines.json').read_text())['lines']
    def asks(group):
        out = {}
        for l in vo:
            if l['group'] == group: out.setdefault(l['ask'], []).append(re.sub(r'\[[^\]]*\]\s*', '', l['text']))
        return [dict(q=q, a=a) for q, a in out.items()]
    eggs = json.loads((ROOT / 'sheets' / 'eggs.json').read_text())
    mn = json.loads((ROOT / 'docs' / 'workshop' / 'modnow.json').read_text())
    relics = next(items for t, items in mn['sections'] if 'Priest' in t)[:10]
    whisper = eggs.get('whisper', {})
    return [
        dict(id='curse', title='The Curse', lead='At Helgen, Alduin shouted SLEN TIID VO - his raising shout - into the earth, and every grave in Skyrim heard it. His voice now hangs like a mist over the road to Sovngarde: the dead cannot pass, and every night it throws them back down to Skyrim as red beams of light. The Echo Altars the old Tongues raised in every city went dark; wake them, city by city, and the dead sleep again. The questline ends right before Skyrim\'s own fight with Alduin.',
             qa=asks('The story so far')),
        dict(id='felldir', title='Felldir the Old', lead='The voice in the altar\'s centre stone - one of the three ancient Tongues who cast Alduin out of time. He speaks only from a freed altar, and his story opens as more cities are freed (his name is kept secret until six altars are free).',
             qa=asks('Who the voice is')),
        dict(id='trials', title='The Echo Altars and their four trials', lead='The same four trials in every city, each with the city\'s own places, one after another, all at night, the party sharing them. The last seal calls the city\'s Dragon Priest out at once; his fall frees the city.',
             items=[dict(t=n, s=sub, d=re.sub(r'\{n\}', 'a number of', d.replace('{city}', 'the city'))) for k, n, sub, d in trials]),
        dict(id='cities', title='The cities and their Dragon Priests', lead='Ten cities, each with its altar, its trials\' places and its Dragon Priest. Each priest drops his own relic to every player when he falls.',
             items=[dict(t=re.sub('<[^>]+>', '', r.split(':')[0]), d=re.sub('<[^>]+>', '', r.split(':', 1)[1]).strip()) for r in relics], qa=asks('This city')),
        dict(id='classes', title='Your class and its wonder', lead='Each class has its own place in the story and its own wonder, earned by a hidden quest that Felldir whispers.',
             qa=asks('Your class and wonder')),
        dict(id='eggs', title='The hidden quests (Easter eggs)', lead=whisper.get('asleep', '') + ' Each wonder\'s quest has five steps, whispered by Felldir one at a time; the reward waits in the great hall of High Hrothgar.',
             eggs=[dict(t=r['title'], cls=r['cls'], reward=r['rewardText'], open=r.get('open', ''), steps=[dict(t=st['title'], d=st['text'], hint=st.get('hint', '')) for st in r['steps']],
                        whispers=[re.sub(r'\[[^\]]*\]\s*', '', l['text']) for l in vo if l['group'] == 'Whispers: ' + r['title']]) for r in eggs['rows']],
             qa=asks('Whispers: cities') + asks('Whispers: signs') + asks('Whispers: reveals')),
        dict(id='end', title='The dragons and the end', lead='Every 10th night a dragon; the three word-dragons and the Echo of Alduin are the hardest fights of all (35x, 40x, 45x and 80x health, tougher waves, enrage phases). Alduin\'s Bane waits in the Hall of the Awakened: Ash of Helgen on every light hit, a white tornado on a heavy. The Curse of Alduin ends right before Skyrim\'s own battle with Alduin.',
             items=[dict(t='Dragons', d='A dragon comes every 10th night; its words teach the city\'s shout (Solitude\'s bards teach Tiny Terrors, Whiterun gives Dragon\'s Updraft).'),
                    dict(t='The three word-dragons', d='The last three dragons, each guarding a word: the hardest fights before the end.'),
                    dict(t='The Echo of Alduin', d='Alduin\'s own echo, the curse made flesh: 80 times the health of the dead, the last fight of the mod.'),
                    dict(t='Alduin\'s Bane', d='The last weapon, from the Hall of the Awakened.')]),
    ]


# ------------------------------------------------------------------------------------------------ his notes, kept with the build they went into
# (Noah, Nov 26 late: "clear my notes in the boxes for the build and save them in the build history so it's documented")
NOTE_LOG = json.loads((HERE / 'notes_log.json').read_text()) if (HERE / 'notes_log.json').exists() else []
PICK_LOG = json.loads((HERE / 'picks_log.json').read_text()) if (HERE / 'picks_log.json').exists() else []   # (picks.py: his picks and decisions, round by round)

# ------------------------------------------------------------------------------------------------ the design bible
BIBLE = dict(
    motto='Skyrim look, BO3 punch.',
    map=[   # (BO3 Zombies, The Curse of Alduin)
        ('Rounds', 'Nights and waves', 'Each night climbs; every 5th a boss, every 10th a dragon.'),
        ('Points', 'Cursed Essence', 'Earned on every kill, spent at the Echo Altar; +10s rise where the kill falls.'),
        ('Mystery Box', 'Tablet of Mysteries', 'The only gamble: a donated weapon with limited uses; the mask makes it fly to another city.'),
        ('Pack-a-Punch', 'Tier upgrades', 'One model per class weapon; each tier makes its look and ability visibly stronger.'),
        ('Perk-a-Colas', 'Nordic brews', 'Mead, ales and draughts bought at the altar, shown as a row of icons.'),
        ('Wonder Weapons', 'The four wonders', 'Soulcaller\'s Staff, Wyrmspine Javelin, Flask Lock Pistol, Dragon Slayer: each earned by a hidden quest.'),
        ('Easter eggs', 'Hidden quests and Felldir', 'Felldir the Old whispers the steps; his story opens as cities are freed.'),
        ('Map bosses', 'Dragon Priests and dragons', 'Each city\'s priest; the three word-dragons and the Echo of Alduin.'),
        ('Downed / revive', 'Fall and rise', 'In a party a fallen player can be lifted; alone, the night ends.'),
        ('Power-ups', 'Nordic boons (planned)', 'Short drops from the dead - to be designed.'),
    ],
    rules=[
        ('Reads in a split second', 'Every weapon, ability and enemy is clear by its shape, colour and sound before you think about it - BO3\'s clarity.'),
        ('Made of Skyrim', 'Everything is built from Skyrim\'s own meshes, textures and sounds (and the DLCs\'): nothing flat, nothing that looks 2D or pasted on.'),
        ('One element, one look', 'Fire, frost, shock, shadowfire, holy, poison, arcane and blood each have one kit - colour, textures, sounds - used by every weapon, spell and flask of that element. No purple bolt that burns red.'),
        ('Punch without clutter', 'A hit confirms with a sound and a short burst; no hit pause, no screen shake, no banners.'),
        ('Power you can see', 'Every tier is visibly stronger than the last on the same model; Legendary adds a signature you can spot across the field.'),
        ('Less on screen', 'Only what a BO3 player looks for: the night, the essence, the brews, the compass. Everything else appears when it matters.'),
        ('Thirty of the dead', 'Every effect is budgeted for a crowd of 30 or more; nothing that stutters the first time it plays.'),
        ('Our own, not borrowed', 'Fewer mod requirements over time: our own models from Skyrim\'s meshes, our own effects from Skyrim\'s parts.'),
    ],
    flow=[
        ('Idea', 'A change you ask for, or one I propose and you approve, written as a feature in its system.'),
        ('Building', 'I build it; previews go in the workshop where they help you decide.'),
        ('Test Range', 'Each new effect is played in the Test Range on dummies; you record it with NVIDIA, and the clip comes into the workshop.'),
        ('Ready to test', 'Installed on your PC; it appears in To-Do under its category with how to test it and what you should see.'),
        ('Passed / Failed', 'You mark it (or pass a whole category at once). A fail goes straight back to Building with your note.'),
        ('Done', 'Passed and unchanged since; it stays in its system so it never comes back as a suggestion.'),
    ],
)

# ------------------------------------------------------------------------------------------------ the element kits (the effects foundation, next)
ELEMENTS = [
    ('fire', 'Fire', '#ff7a2e', 'Skyrim\'s fire spells and Dragonfire: real flames, embers, scorch.'),
    ('frost', 'Frost', '#9fd6ff', 'Ice spikes, frost mist, rime on the dead; shatter bursts.'),
    ('shock', 'Shock', '#b9a8ff', 'Real branching lightning, sparks, a static crackle on the dead.'),
    ('shadowfire', 'Shadowfire', '#9a3bff', 'Violet-black flame that burns violet all the way through (the Shadowflame Scythe).'),
    ('holy', 'Holy and sun', '#ffd56a', 'Dawnguard\'s sunlight: beams from the sky, warm bursts, motes; never flat streaks.'),
    ('poison', 'Poison and acid', '#9be03a', 'Bubbling green, dripping, a lingering cloud low on the ground.'),
    ('arcane', 'Arcane', '#8fb4ff', 'Magicka itself: runes, blue-white light, a soft hum.'),
    ('blood', 'Blood', '#c0182a', 'Vampiric drain, blood mist and spray.'),
]
KIT_PARTS = [
    ('Projectile', 'What flies: a bolt, a ball, a thrown flask.'),
    ('Impact', 'Where it lands: one hit.'),
    ('Burst', 'A big one: a heavy, an explosion.'),
    ('Ground', 'What lingers on the ground for a few seconds.'),
    ('On the dead', 'Burning, frozen, shocked: the shader on the one hit.'),
    ('Weapon aura', 'Tier I, II, III and Legendary on a weapon of that element.'),
    ('Trail', 'Behind a swing or a projectile.'),
    ('Sounds', 'Cast, travel, impact, linger - one set per element.'),
]


# ------------------------------------------------------------------------------------------------ the element kits (Nov 26 night: "go ahead and make the element kits")
# each element: Skyrim's own 3D effects (Skyrim, Dawnguard, Dragonborn, Apocalypse, Mysticism - read from Noah's game by
# tools/realpreview.py) offered for each part of the kit, and Skyrim's own sounds for its cast, impact and burst
KIT_THEME = {'fire': 'fire', 'frost': 'frost', 'shock': 'shock', 'shadowfire': 'shadow', 'holy': 'sun', 'poison': 'poison', 'arcane': 'arcane',
             'blood': 'blood', 'spirit': 'spirit', 'earth': 'earth', 'wind': 'wind'}
KIT_ROLES = [('impact', 'Impact', 'One hit landing.', ['core', 'spark', 'drain']),
             ('burst', 'Burst', 'A heavy or an explosion.', ['big', 'nova', 'spikes']),
             ('ground', 'Ground', 'What lingers where it struck.', ['mist', 'rune', 'wave']),
             ('above', 'From above', 'A strike from the sky.', ['sky', 'pillar'])]
KIT_SOUNDS = {
    'fire': {'cast': ['WB_DestructionFire_Sound_Release_1', 'WB_DestructionFire_Sound_Release_Emberbolt', 'MAGFireboltFire2DSD'],
             'impact': ['MAGFireboltImpactSD', 'WB_DestructionFire_Sound_Impact_Fwoosh', 'WB_DestructionFire_Sound_Impact_Immolation'],
             'burst': ['MAGDestructionFireballExplosion', 'MAGDestructionFireStormExplosion', 'WB_DestructionFire_Sound_Explosion_FlashFireball']},
    'frost': {'cast': ['MAGIcicleFireSD', 'WB_DestructionFrost_Release_1_Sound_Tiny', 'MAGFrostBiteFireLPMSD'],
              'impact': ['MAGIcicleImpactBreakSD', 'MAGFrostBiteImpactSD', 'WB_DestructionFrost_Sound_Impact_Crystalize'],
              'burst': ['FXExplosionIceSD', 'WB_DestructionFrost_Sound_Explosion_Shatter', 'WB_DestructionFrost_Sound_Explosion_Cryoblast']},
    'shock': {'cast': ['MAGShockFFFireSD', 'WB_DestructionShock_Sound_Release_JoyBuzzer_2', 'MAGShockConcentrationFireLPMSD'],
              'impact': ['MAGShockImpactSD', 'MAGRuneImpactSD', 'WB_DestructionShock_Sound_Explosion_Thunderball'],
              'burst': ['WB_DestructionShock_Sound_Explosion_LightningStrike_2C', 'WB_DestructionShock_Sound_Explosion_ShockNova', 'VOCShoutImpactStormCallNearSD']},
    'shadowfire': {'cast': ['WB_IllusionNightmare_Sound_Release', 'WB_IllusionShadow_Sound_Release_Buff', 'MAGIllusionFireLPM'],
                   'impact': ['WB_IllusionShadow_Sound_Explosion_Vanish', 'WB_IllusionNightmare_Sound_Explosion_EnergyBall', 'MAGNightCloakBatsHitLPM'],
                   'burst': ['WB_IllusionNightmare_Sound_Explosion_PaleMoon_Howl', 'WB_Illusion_Sound_Explosion_Subsonic', 'WB_AlterationChaos_Sound_Explosion_Plasma']},
    'holy': {'cast': ['MAGLightFireSD', 'MAGRestorationTurnUndeadFire2DSD', 'WB_AlterationAlt_Sound_Release_IgniteLight'],
             'impact': ['MAGAurielShieldBlastA', 'MAGRestorationFFFireSD', 'WB_RestorationHeal_Sound_Release_MassiveTwinkles'],
             'burst': ['FXExplosionAurielsSunNear', 'FXExplosionAurielBowHarkon', 'WB_Restoration_Sound_Explosion_SubsonicEnergy']},
    'poison': {'cast': ['MAG_PoisonReleaseSFX', 'TRPHarvestBloomReleasePoison', 'MAG_PoisonFireLoopSFX'],
               'impact': ['MAG_PoisonImpactSFX', 'WB_AlterationEarth_Sound_Impact', 'coa:flesh_hit_2'],
               'burst': ['MAG_PoisonExplosionSFX', 'MAG_PoisonRitualExplosionSFX', 'WB_ConjurationDetonate_Sound_Explosion_Blast']},
    'arcane': {'cast': ['WB_DestructionGold_Sound_Release_MagicMissile', 'MAGAlterationReleaseSD', 'WB_AlterationMetamagic_Sound_Release'],
               'impact': ['MAGAetherialShieldImpact', 'WB_DestructionCantrip_Sound_Explosion_ArcaneBurst', 'WB_AlterationTelekinesis_Sound_Explosion_GlassJaw'],
               'burst': ['WB_AlterationTelekinesis_Sound_Explosion_Bwoom', 'MAGPowerSerpentStoneExplosion', 'WB_Restoration_Sound_Explosion_LowSwish']},
    'blood': {'cast': ['WB_RestorationBlood_Sound_Release_Big', 'MAGAlterationVampireDrainRelease', 'WB_RestorationBlood_Sound_Release_OrcishHealing'],
              'impact': ['MAGAlterationVampireDrainOnHit', 'coa:flesh_hit_1', 'WPNImpactBladeVsFleshSD'],
              'burst': ['WB_RestorationNecro_Sound_Explosion_Undead', 'WB_ConjurationDetonate_Sound_Explosion_Blast', 'WB_RestorationBlood_Sound_Release_Big']},
    'spirit': {'cast': ['WB_ConjurationBanish_Sound_Release_Hiss', 'MAGConjureFireSD', 'NPCWispConsciousLP'],
               'impact': ['WB_ConjurationGhosts_Sound_Impact_Wail', 'MAGConjureImpactSD', 'WB_ConjurationSpirit_Sound_Explosion_Whoom'],
               'burst': ['WB_ConjurationCommand_Sound_Explosion_EtherealCall', 'QSTAlduinDeathSoulsASD', 'WB_RestorationNecro_Sound_Explosion_Undead']},
    'earth': {'cast': ['WB_AlterationEarth_Sound_Release', 'WB_AlterationBaleful_Sound_Release_ArmorCrush', 'WPNSwing2Hand'],
              'impact': ['WB_AlterationEarth_Sound_Impact', 'WB_AlterationBaleful_Sound_Impact_Rumble', 'WPNImpactCrGiantClubVsFlesh'],
              'burst': ['WB_AlterationEarth_Sound_Explosion_TalonsOfNirn', 'WB_ConjurationDetonate_Sound_Explosion_Blast', 'MAGPowerSerpentStoneImpact']},
    'wind': {'cast': ['VOCShoutFXSprintFireSD', 'MAGWhirlwindLP', 'coa:sp_cold_whoosh'],
             'impact': ['VOCShoutImpactPushSD', 'WB_DestructionFrost_Sound_Explosion_HighWinds', 'WB_Illusion_Sound_Explosion_Subsonic'],
             'burst': ['VOCShoutImpactPushImpactDragonSD', 'WB_AlterationTelekinesis_Sound_Explosion_Bwoom', 'WB_DestructionFrost_Sound_Explosion_HighWinds']},
}


# (Nov 26 late: "make the previews as good or close to what they would look like in the actual game ... 4k textures and hyper
# realistic VFX made in 3D not flat or layered textures") - the Curse's own effects (vfx.js), each part three designs
EL_WORDS = {   # noun, what erupts, what lingers, what falls
    'fire': ('flame', 'flame geysers', 'flames', 'a meteor'), 'frost': ('ice', 'ice spikes', 'frost mist', 'an ice comet'),
    'shock': ('lightning', 'lightning forks', 'static', 'a lightning strike'), 'shadowfire': ('violet-black flame', 'shadowfire geysers', 'shadowfire', 'a falling shadow-star'),
    'holy': ('sunlight', 'pillars of light', 'sun-motes', 'a sunbeam'), 'poison': ('acid', 'acid geysers', 'poison fog', 'a falling acid globe'),
    'arcane': ('magicka', 'arcane spires', 'magicka haze', 'a beam of magicka'), 'blood': ('blood', 'blood geysers', 'blood mist', 'a falling blood orb'),
    'spirit': ('soul light', 'rising spirits', 'ghost mist', 'a beam of soul light'), 'earth': ('stone and dust', 'stone spikes', 'dust', 'a falling boulder'),
    'wind': ('wind', 'whirlwinds', 'a dust storm', 'a falling gust'),
}
KIT_DESIGNS = {
    'impact': [('core', 'Flare', 'A compact burst of {n} where it lands, sparks thrown out, a wisp left hanging.'),
               ('spark', 'Splash', '{N} spraying off the hit in the direction of the blow.'),
               ('drain', 'Drain', '{N} pulled into the one struck from all round, then a pop.')],
    'burst': [('big', 'Explosion', 'A full blast of {n} rolling up into smoke, debris thrown, the ground scorched.'),
              ('nova', 'Nova ring', 'A ring of {n} tearing outward along the ground from the heart of it.'),
              ('spikes', 'Eruption', '{E} bursting up from the ground in a ring round you.')],
    'ground': [('mist', 'Lingering', 'A low blanket of {m} rolling over the ground for a few seconds.'),
               ('rune', 'Rune circle', 'A circle of runes burned into the ground, {n} rising off it.'),
               ('wave', 'Spreading wave', 'A creeping ring of {m} running outward, leaving patches behind.')],
    'above': [('sky', 'From the sky', '{F} comes down on the spot and bursts.'),
              ('pillar', 'Pillar', 'A turning column of {n} pours down from the sky onto the spot.')],
}


def element_kits():
    snd = json.loads((ROOT / 'docs' / 'workshop' / 'sounds.json').read_text())['sounds']
    out = []
    for eid, name, col, about in ELEMENTS + EXTRA_ELEMENTS:
        n, e, m, f = EL_WORDS[eid]
        fill = lambda t: t.format(n=n, N=n[0].upper() + n[1:], E=e[0].upper() + e[1:], m=m, F=f[0].upper() + f[1:])
        parts = [dict(id=rid, name=rn, about=ra, opts=[dict(id=i, label=l, about=fill(a)) for i, l, a in KIT_DESIGNS[rid]]) for rid, rn, ra, roles in KIT_ROLES]
        sounds = [dict(id=k, name={'cast': 'Cast', 'impact': 'Impact', 'burst': 'Burst'}[k],
                       opts=[dict(id=n_, name=n_.replace('_', ' '), mp3=snd[n_]['mp3'][0], src=snd[n_].get('src', '')) for n_ in v if n_ in snd])
                  for k, v in KIT_SOUNDS[eid].items()]
        out.append(dict(id=eid, name=name, col=col, about=about, theme=KIT_THEME[eid], parts=parts, sounds=sounds))
    return out

# each class weapon's light and heavy, made from its element's kit on the weapon's own page
CLASS_ABIL = {
    'alchemist': dict(els=['shadowfire'], light=dict(act='swing', roles=['impact'], what='A scythe swing: shadowfire where the blade bites.'),
                      heavy=dict(act='slam', roles=['burst', 'ground', 'above'], what='The scythe brought down: shadowfire bursting round the blow.')),
    'summoner': dict(els=['holy', 'spirit'], light=dict(act='swing', roles=['impact'], what='A quarterstaff strike: radiant light on the hit.'),
                     heavy=dict(act='slam', roles=['burst', 'ground', 'above'], what='Both heads driven down: radiance bursting from the ground.')),
    'destruction': dict(els=['arcane'], light=dict(act='cast', cast=True, roles=['impact'], what='A glintstone bolt from the wand, bursting on the one it hits.'),
                        heavy=dict(act='cast', cast=True, roles=['burst', 'ground', 'above'], what='A charged cast: the wand\'s magicka unleashed where you aim.')),
    'spellsword': dict(els=['fire', 'frost', 'shock'], light=dict(act='swing', roles=['impact'], what='A rapier thrust carrying the spell in your other hand.'),
                       heavy=dict(act='slam', roles=['burst', 'ground', 'above'], what='A spell-charged heavy: your other hand\'s element bursting from the blow.')),
}

EXTRA_ELEMENTS = [
    ('spirit', 'Spirit', '#dfe8ff', 'Ghost light, souls and the dead raised: pale, cold, whispering.'),
    ('wind', 'Wind and Thu\'um', '#8fcbe8', 'The Voice: swirling sky-blue gusts, racing streaks, dust and leaves torn up - shockwaves that throw the dead. (Remade: your note.)'),
]

# ------------------------------------------------------------------------------------------------ our own movesets (Nov 28)
MOVESETS = dict(
    about='Your pick (Nov 28): real animation files, keyed by code, for every new weapon type - then Skyrim\'s own types polished. Each set is made here, shown to you, and fixed from your clips until it is right; then the next.',
    steps=['Keyed by code on Skyrim\'s own skeleton: each swing laid out as key poses - wind-up, strike, follow-through, recovery - with the weight moving through the hips, and the timing tuned frame by frame.',
           'Written as Skyrim\'s own animation files (tools/hkx: our own writer - no other tools) with the events the game needs in them: when the blade is live, when it swings, when the next attack can be chained.',
           'Played on our weapons by Open Animation Replacer by our own weapon keywords, in third and first person.',
           'You test it and send clips; I fix what looks off; then the next set.'],
    clipsAbout='About 30 per set: these, in third person and again in first (first person matters most for the BO3 feel).',
    clips=[('Draw', 'Taking it in hand'), ('Sheathe', 'Putting it away'), ('Idle', 'Standing with it drawn'), ('Light 1-4', 'A four-hit combo'),
           ('Power: standing', ''), ('Power: forward', ''), ('Power: left / right', ''), ('Power: back', ''), ('Sprint attack', ''),
           ('Block', 'Holding it up'), ('Block hit', 'Taking a blow on it'), ('Bash', ''), ('Walk / run held', 'How it is carried')],
    groups=[('Our weapon types (first)', [
                dict(name='Scythe', st='todo', note='First: the tools proved on it, then you judge the quality before the rest.'),
                dict(name='Quarterstaff', st='todo', note='Both heads used; spins.'),
                dict(name='Rapier', st='todo', note='Thrusts and quick cuts, the spell hand free.'),
                dict(name='Wand', st='todo', note='Casting from the wand: flicks and held casts.'),
                dict(name='Claws', st='todo', note='Then the Tablet\'s claws can be ours.'),
                dict(name='Pike', st='todo', note='Reach: thrusts and sweeps.'),
                dict(name='Javelin', st='todo', note='Jabs and the throw.')]),
            ('Skyrim\'s own types (polished after)', [
                dict(name=n, st='todo', note='') for n in ('One-handed sword', 'Dagger', 'War axe', 'Mace', 'Greatsword', 'Battleaxe and warhammer', 'Bow', 'Crossbow', 'Magic staff', 'Unarmed')])],
    now='Step one is done (Nov 28 night): our own reader and writer for Skyrim\'s animation files (tools/hkx), checked byte for byte on Skyrim-format files. The first in-game test is in tonight\'s install: draw a bow in first person and jump - our rewritten jump plays 1.6x slower. Next: Skyrim\'s skeleton files and its own attack animations copied from your PC (for the bone order and the events), then the scythe.')

# ------------------------------------------------------------------------------------------------ the builds (history)
def builds():
    out = []
    log = subprocess.run(['git', '-C', str(ROOT), 'log', '--since=2026-11-24 00:00 -0500', '--format=%h|%ad|%s', '--date=format:%Y-%m-%d %H:%M'], capture_output=True, text=True).stdout
    for line in log.splitlines():
        sha, when, subj = line.split('|', 2)
        if 'skip ci' in subj or subj.startswith('Workshop') or subj.startswith('The mod now'):
            continue
        out.append(dict(sha=sha, when=when, what=subj.replace('\n', ' ')[:400]))
    return out

INSTALLS = {   # (each build installed on Noah's PC, and when)
    '5dc5afa': '2026-11-30 01:15', 'f33bb91': '2026-11-29 04:32', 'd027ec3': '2026-11-29 02:25', '75c6d96': '2026-11-29 00:05', '06f33da': '2026-11-28 23:30', '10b1084': '2026-11-28 19:35', 'f922230': '2026-11-28 03:40', '168adac': '2026-11-28 02:00', 'f88dc6b': '2026-11-28 00:30',
    '3edd0b7': '2026-11-27 03:20',
    '3938d82': '2026-11-27 01:10',
    'f696bbb': '2026-11-26 20:00', '15cfd57': '2026-11-26 17:20', 'a4584e6': '2026-11-26 15:01', '5865977': '2026-11-26 01:30',
}


def class_looks():
    import sys
    sys.path.insert(0, str(ROOT / 'tools'))
    import weaponlooks
    for c in CLASSES:
        v = weaponlooks.W[c['lk']]
        c['looks'] = [dict(id=f'o{i + 1}', name=x['name'], desc=x['desc']) for i, x in enumerate(v[1])]
        if c['id'] == 'spellsword':   # (Nov 29 afternoon: its looks in each element, as the game switches them by the spell in your other hand)
            c['ellooks'] = {e: [dict(id=f'o{i + 1}', name=x['name'], desc=x['desc']) for i, x in enumerate(weaponlooks.W['ss_' + e][1])] for e in ('none', 'fire', 'frost', 'shock', 'sun', 'blood')}


def wonder_looks():
    import sys
    sys.path.insert(0, str(ROOT / 'tools'))
    import weaponlooks
    lk = {'soulcaller': 'soulcaller', 'javelin': 'javelin', 'mutagen': 'flaskweap_philosopher', 'slayer': 'slayer', 'bane': 'fang'}
    for w in WONDERS:
        w['looks'] = [dict(id=f'o{i + 1}', name=x['name'], desc=x['desc']) for i, x in enumerate(weaponlooks.W[lk[w['id']]][1])]


# ------------------------------------------------------------------------------------------------ (Noah, Nov 29: "For the new moveset tab can you make this
# include the echo alter freeing animations with new options to choose. The tablet animations as it has currently. The moveset tab should
# also have previews and options of what each weapon fighting style and attack animations they could have. for the class weapons, tablet,
# wonders and normal skyrim weapons") each a short played preview: you, holding it, against the night's dead; the light chain is Skyrim's
# own three swings (your pick: no MCO), then the heavy
def ACTS(*seq, el=None, fx=()):
    out, t = [], .2
    for a in seq:
        if isinstance(a, tuple): t = a[1]; a = a[0]
        out.append(dict(k='act', a=a, t=round(t, 2)))
        if a not in ('kneel', 'raise', 'shout', 'draw'): out.append(dict(k='react', t=round(t + .14, 2), who='t0', r='flinch'))
        t += .55 if a not in ('spin', 'overhead', 'kneel', 'raise') else .8
    return out + list(fx)
def STY(i, n, what, *seq, fx=()): return dict(id=i, name=n, what=what, acts=ACTS(*seq, fx=fx))
ALTAR_FREE = [   # (the moment an Echo Altar is freed: what you do before it)
    STY('kneel', 'Kneel and Lay a Hand (your pick - in the game now)', 'Any of you, once the Dragon Priest has fallen: you go down on one knee before the altar and lay your hand on its stone; a pillar of gold light climbs out of it, then the freeing as it is in the game.', 'kneel', fx=[FX(1.1, 'above', 'pillar', 'front', 1.0, 'holy'), FX(1.3, 'ground', 'rune', 'front', .8, 'holy'), dict(k='altarfree', t=1.6)]),
    STY('lift', 'Lift the Curse', 'You raise both hands and the curse is pulled up out of the altar as black smoke, then burns away gold.', 'raise', fx=[FX(.6, 'burst', 'nova', 'front', .7, 'shadowfire'), FX(1.2, 'above', 'pillar', 'front', .9, 'holy'), dict(k='altarfree', t=1.5)]),
    STY('shout', 'Shout It Free', 'You draw breath and Shout at the altar; the Thu\'um cracks the curse off it in a ring of light.', 'shout', fx=[FX(.45, 'burst', 'nova', 'front', 1.0, 'wind'), FX(.6, 'ground', 'wave', 'front', .9, 'holy'), dict(k='altarfree', t=1.0)]),
    STY('plunge', 'Drive the Weapon In', 'Your class weapon raised high and driven into the ground before the altar: runes race to it and it erupts in light.', 'overhead', fx=[FX(.5, 'ground', 'rune', 'front', 1.0, 'holy'), FX(1.0, 'above', 'pillar', 'front', 1.0, 'holy'), dict(k='altarfree', t=1.4)]),
]
MOVESTYLES = [
    ('Class weapons', [
        dict(id='cw_scythe', name='The Alchemist\'s scythe', cls='alchemist', key='cls_dragonpriest_alch', styles=[
            STY('reaper', 'Reaper', 'Wide reaping sweeps: right, back left, then a full turn; the heavy brings the blade down over your head.', 'swing', 'backhand', 'spin', 'overhead'),
            STY('harvester', 'Harvester', 'Low hooking cuts that pull the dead in: backhand, swing, swing; the heavy is a spinning reap.', 'backhand', 'swing', 'swing', 'spin'),
            STY('executioner', 'Executioner', 'Slow and heavy: two overhead chops and a sweep; the heavy a turning cut.', 'overhead', 'overhead', 'swing', 'spin')]),
        dict(id='cw_staff', name='The Summoner\'s quarterstaff', cls='summoner', key='cw_staff', styles=[
            STY('monk', 'Monk', 'Both ends in turn: a swing, a backhand, a thrust of the butt; the heavy both heads driven down.', 'swing', 'backhand', 'thrust', 'overhead'),
            STY('whirl', 'Whirlwind', 'The staff kept turning: swing, spin, backhand; the heavy a full spin.', 'swing', 'spin', 'backhand', 'spin'),
            STY('warden', 'Warden', 'Measured jabs and a sweep: thrust, thrust, swing; the heavy a crushing overhead.', 'thrust', 'thrust', 'swing', 'overhead')]),
        dict(id='cw_wand', name='The Battle-mage\'s Elder Wand', cls='destruction', key='cw_wand', styles=[
            STY('duelist', 'Duelist', 'A flick for every tap, the wand held out like a blade; the heavy held steady for the beam.', 'cast', 'cast', 'cast', 'thrust'),
            STY('conductor', 'Conductor', 'Wide sweeping casts as if conducting: swing, backhand, cast; the heavy raised overhead.', 'swing', 'backhand', 'cast', 'raise'),
            STY('gunslinger', 'Quick-draw', 'Short sharp jabs from the hip: punch, punch, thrust; the heavy a two-handed cast.', 'punch', 'punch', 'thrust', 'cast')]),
        dict(id='cw_rapier', name='The Spellsword\'s rapier', cls='spellsword', key='cls_daedricrapier_ss_none', styles=[
            STY('fencer', 'Fencer', 'Thrusts from guard: thrust, thrust, a cutting swing; the heavy a lunge.', 'thrust', 'thrust', 'swing', 'thrust'),
            STY('dancer', 'Blade Dancer', 'Flowing cuts: swing, backhand, spin; the heavy a leaping overhead.', 'swing', 'backhand', 'spin', 'overhead'),
            STY('duelmaster', 'Duel Master', 'Feint and strike: backhand, thrust, thrust; the heavy a turning slash.', 'backhand', 'thrust', 'thrust', 'spin')]),
    ]),
    ('Tablet weapons', [
        dict(id='tab_pike', name='Pikes (Wyrmspine, Eclipse)', cls='summoner', key='tab_wyrmspine', styles=[
            STY('phalanx', 'Phalanx', 'Long thrusts at reach: thrust, thrust, thrust; the heavy a sweeping arc.', 'thrust', 'thrust', 'thrust', 'swing'),
            STY('lancer', 'Lancer', 'A thrust, a sweep, a thrust; the heavy driven down overhead.', 'thrust', 'swing', 'thrust', 'overhead')]),
        dict(id='tab_scythe', name='Scythes (Silver Scythe, Wyrmtooth, Bonereaper, Bloodmoon)', cls='alchemist', key='tab_silverscythe', styles=[
            STY('reap', 'Reaper', 'As the Alchemist\'s: swing, backhand, spin; the heavy overhead.', 'swing', 'backhand', 'spin', 'overhead'),
            STY('scything', 'Scything', 'Low and wide: backhand, swing, backhand; the heavy a spin.', 'backhand', 'swing', 'backhand', 'spin')]),
        dict(id='tab_rapier', name='Rapier (Frostmourn)', cls='spellsword', key='tab_frostmourn', styles=[
            STY('fencer', 'Fencer', 'Thrust, thrust, swing; the heavy a lunge.', 'thrust', 'thrust', 'swing', 'thrust'),
            STY('slasher', 'Slasher', 'Swing, backhand, swing; the heavy a spin.', 'swing', 'backhand', 'swing', 'spin')]),
        dict(id='tab_mace', name='Mace and halberd (Gravebell, Riverstone)', cls='summoner', key='tab_gravebell', styles=[
            STY('crusher', 'Crusher', 'Heavy blows: overhead, swing, overhead; the heavy a turning smash.', 'overhead', 'swing', 'overhead', 'spin'),
            STY('bellringer', 'Bell-ringer', 'Swing, backhand, swing; the heavy brought down overhead.', 'swing', 'backhand', 'swing', 'overhead')]),
        dict(id='tab_staff', name='Quarterstaff (Lanternwick)', cls='summoner', key='tab_lanternwick', styles=[
            STY('monk', 'Monk', 'As the Summoner\'s: swing, backhand, thrust; the heavy overhead.', 'swing', 'backhand', 'thrust', 'overhead'),
            STY('whirl', 'Whirlwind', 'Swing, spin, backhand; the heavy a spin.', 'swing', 'spin', 'backhand', 'spin')]),
    ]),
    ('Wonders', [
        dict(id='wd_soulcaller', name='The Soulcaller\'s Staff', cls='summoner', key='soulcaller', styles=[
            STY('caller', 'Caller', 'The staff raised to call, then swung: cast, swing, cast; the heavy both hands raised for the beam.', 'cast', 'swing', 'cast', 'raise'),
            STY('shepherd', 'Shepherd', 'Sweeping the dead aside: swing, backhand, thrust; the heavy overhead.', 'swing', 'backhand', 'thrust', 'overhead')]),
        dict(id='wd_javelin', name='The Wyrmspine Javelin', cls='spellsword', key='javelin', styles=[
            STY('hunter', 'Hunter', 'Thrust, thrust, then thrown: the javelin flies and comes back.', 'thrust', 'thrust', 'throw', 'throw'),
            STY('skirmisher', 'Skirmisher', 'Swing, thrust, throw; the heavy a spinning throw.', 'swing', 'thrust', 'throw', 'spin')]),
        dict(id='wd_mutagen', name='The Flask Lock Pistol', cls='alchemist', key='flaskweap_philosopher', styles=[
            STY('brewer', 'Brewer', 'Flasks thrown overhand: throw, throw, swing; the heavy a slam.', 'throw', 'throw', 'swing', 'overhead'),
            STY('striker', 'Striker', 'Struck like a mace: swing, backhand, overhead; the heavy a thrown flask.', 'swing', 'backhand', 'overhead', 'throw')]),
        dict(id='wd_slayer', name='The Dragon Slayer', cls='spellsword', key='cls_dragonslayer_slayer', styles=[
            STY('cleaver', 'Cleaver', 'Two-handed: overhead, swing, spin; the heavy a leaping overhead.', 'overhead', 'swing', 'spin', 'overhead'),
            STY('juggernaut', 'Juggernaut', 'Swing, backhand, overhead; the heavy a full spin.', 'swing', 'backhand', 'overhead', 'spin')]),
        dict(id='wd_bane', name='Alduin\'s Bane', cls='spellsword', key='fang', styles=[
            STY('worldeater', 'World-Eater', 'Great sweeps: swing, backhand, overhead; the heavy a turning cleave.', 'swing', 'backhand', 'overhead', 'spin'),
            STY('dragonknight', 'Dragon Knight', 'Overhead, thrust, swing; the heavy a crushing overhead.', 'overhead', 'thrust', 'swing', 'overhead')]),
    ]),
    ('Skyrim\'s own weapons (polished)', [
        dict(id='sk_1h', name='One-handed swords, axes and maces', cls='spellsword', key='cw_hip_daedric', styles=[
            STY('vanilla', 'Skyrim\'s, smoother', 'Skyrim\'s own chain made smoother: swing, backhand, swing; the heavy overhead.', 'swing', 'backhand', 'swing', 'overhead'),
            STY('soldier', 'Soldier', 'Swing, thrust, backhand; the heavy a power thrust.', 'swing', 'thrust', 'backhand', 'thrust'),
            STY('berserker', 'Berserker', 'Swing, swing, spin; the heavy overhead.', 'swing', 'swing', 'spin', 'overhead')]),
        dict(id='sk_2h', name='Greatswords, battleaxes and warhammers', cls='spellsword', key='cw_hip_silver', styles=[
            STY('vanilla', 'Skyrim\'s, smoother', 'Skyrim\'s own two-handed chain made smoother: swing, backhand, overhead; the heavy a spin.', 'swing', 'backhand', 'overhead', 'spin'),
            STY('breaker', 'Breaker', 'Overhead, overhead, swing; the heavy a turning cleave.', 'overhead', 'overhead', 'swing', 'spin')]),
        dict(id='sk_dagger', name='Daggers (shown with the rapier)', cls='spellsword', key='cls_rapier_ss_none', styles=[
            STY('vanilla', 'Skyrim\'s, smoother', 'Quick stabs: punch, punch, thrust; the heavy a backhand.', 'punch', 'punch', 'thrust', 'backhand'),
            STY('assassin', 'Assassin', 'Backhand, thrust, punch; the heavy a spin.', 'backhand', 'thrust', 'punch', 'spin')]),
        dict(id='sk_bow', name='Bows and crossbows', cls='spellsword', key='', styles=[
            STY('vanilla', 'Skyrim\'s, smoother', 'Draw and loose, with a smoother draw and a quicker nock.', 'draw', ('draw', 1.2), ('draw', 2.2)),
            STY('hunter', 'Quick Shot', 'A faster, half-drawn shot, three in a row.', ('draw', .2), ('draw', .8), ('draw', 1.4))]),
        dict(id='sk_staff', name='Staves (Skyrim\'s)', cls='destruction', key='soulcaller', styles=[
            STY('vanilla', 'Skyrim\'s, smoother', 'The staff held out and cast; a bash to push the dead back.', 'cast', 'cast', 'thrust'),
            STY('channeler', 'Channeler', 'Raised high to cast; a sweep when the dead come close.', 'raise', 'cast', 'swing')]),
        dict(id='sk_fists', name='Unarmed', cls='spellsword', key='', styles=[
            STY('vanilla', 'Skyrim\'s, smoother', 'Jab, jab, cross; the heavy a haymaker.', 'punch', 'punch', 'thrust', 'swing'),
            STY('brawler', 'Brawler', 'Jab, hook, uppercut; the heavy a spinning backfist.', 'punch', 'swing', 'overhead', 'spin')]),
    ]),
]

# (Noah, Nov 29, every Movesets card: "the attack speed is too fast in the preview it make the weapon appear weightless and looks
# choppy these previews needs to look exactly how they would in game from an actual player") the movesets now are the game's own:
# the attack animations installed in your game (MCO, OAR and DAR movesets), read from your files and played on you at their own
# speed - each light attack runs into the next where the game lets it (its combo window), the body carried as far as the game
# carries it, then the power attack. tools/hkx/anim_export.py writes them for the page (other authors' work: built, never committed)
_D, _O = 'anims_mco/DynamicAnimationReplacer/_CustomConditions/', 'anims_mco/OpenAnimationReplacer/'
def _mco(folder, light, heavy, ext='hkx', pre='mco_'): return [f'{folder}/{pre}attack{i}.{ext}' for i in light], [f'{folder}/{pre}powerattack{i}.{ext}' for i in heavy]
ANIMSETS = [
    dict(id='scythe', name='MCO Scythe', src='DAR 31117046 (the scythe keyword)', **dict(zip(('light', 'heavy'), _mco(_D + '31117046', range(1, 9), [1], pre='MCO_')))),
    dict(id='wolong', name='Wo Long Quarterstaff', src='DAR 7001301 (Animated Armoury\'s quarterstaff keyword)', **dict(zip(('light', 'heavy'), _mco(_D + '7001301', range(1, 7), [1], ext='HKX')))),
    dict(id='spear', name='Spear', src='DAR 8900003 (spear and pike keywords)', **dict(zip(('light', 'heavy'), _mco(_D + '8900003', range(1, 5), [1])))),
    dict(id='rapier', name='Rapier', src='OAR RapierAnimaton (the rapier keyword)', **dict(zip(('light', 'heavy'), _mco(_O + 'RapierAnimaton/Rapier', range(1, 6), [1])))),
    dict(id='sword1h', name='MCO One-handed sword', src='DAR 21 (any one-handed sword)', **dict(zip(('light', 'heavy'), _mco(_D + '21', range(1, 4), [1])))),
    dict(id='dagger', name='MCO Dagger', src='DAR 22 (any dagger)', **dict(zip(('light', 'heavy'), _mco(_D + '22', range(1, 3), [1])))),
    dict(id='waraxe', name='MCO War axe', src='DAR 23 (any war axe)', **dict(zip(('light', 'heavy'), _mco(_D + '23', range(1, 3), [1])))),
    dict(id='mace', name='MCO Mace', src='DAR 24 (any mace)', **dict(zip(('light', 'heavy'), _mco(_D + '24', range(1, 3), [1])))),
    dict(id='lgs2', name='Light Greatsword (two hands)', src='OAR ERmoveset Light Greatswords 2hm (any greatsword)', light=[f'anims_er/017 ERmoveset_LightGreatswords2hm/Base/mco_attack{i}.hkx' for i in range(1, 6)], heavy=['anims_er/017 ERmoveset_LightGreatswords2hm/Base/mco_powerattack1.hkx']),
    dict(id='lgs1', name='Light Greatsword (one hand)', src='OAR ERmoveset Light Greatswords 1hm', light=[f'anims_er/016 ERmoveset_LightGreatswords1hm/Base/mco_attack{i}.hkx' for i in range(1, 6)], heavy=['anims_er/016 ERmoveset_LightGreatswords1hm/Base/mco_powerattack1.hkx']),
    dict(id='gs2h', name='MCO Greatsword', src='DAR 25 (greatswords, under the Light Greatswords)', **dict(zip(('light', 'heavy'), _mco(_D + '25', range(1, 3), [1])))),
    dict(id='axe2h', name='MCO Battleaxe and warhammer', src='DAR 26 (battleaxes and warhammers)', **dict(zip(('light', 'heavy'), _mco(_D + '26', range(1, 4), [1])))),
    # Skyrim's own chains (your pick, Nov 29: no MCO): two swings that alternate, then the power attack - Skyrim's own, or Animated
    # Armoury's for its own weapon types
    dict(id='van1h', name='Skyrim\'s one-handed chain', src='Skyrim\'s own (no MCO)', mco=0, light=[f'anims_van/meshes/actors/character/animations/1hm_attack{x}.hkx' for x in ('right', 'left', 'right')], heavy=['anims_van/meshes/actors/character/animations/1hm_attackpower.hkx']),
    dict(id='van2hm', name='Skyrim\'s greatsword chain', src='Skyrim\'s own (no MCO)', mco=0, light=[f'anims_van/meshes/actors/character/animations/2hm_attack{x}.hkx' for x in ('right', 'left', 'right')], heavy=['anims_van/meshes/actors/character/animations/2hm_attackpower.hkx']),
    dict(id='van2hw', name='Skyrim\'s battleaxe chain', src='Skyrim\'s own (no MCO)', mco=0, light=[f'anims_van/meshes/actors/character/animations/2hw_attack{x}.hkx' for x in ('right', 'left', 'right')], heavy=['anims_van/meshes/actors/character/animations/2hw_attackpower.hkx']),
    dict(id='aa_qstaff', name='Animated Armoury quarterstaff chain', src='Animated Armoury (no MCO)', mco=0, light=[f'anims_aa/2000000013/2hw_attack{x}.hkx' for x in ('right', 'left', 'right')], heavy=['anims_van/meshes/actors/character/animations/2hw_attackpower.hkx']),
    dict(id='aa_pike', name='Animated Armoury pike chain', src='Animated Armoury (no MCO)', mco=0, light=[f'anims_aa/2000000011/2hm_attack{x}.hkx' for x in ('right', 'left', 'right')], heavy=['anims_van/meshes/actors/character/animations/2hm_attackpower.hkx']),
    dict(id='aa_rapier', name='Animated Armoury rapier chain', src='Animated Armoury (no MCO)', mco=0, light=[f'anims_aa/2000000014/1hm_attack{x}.hkx' for x in ('right', 'left', 'right')], heavy=['anims_aa/2000000014/1hm_attackpower.hkx']),
    dict(id='aa_halberd', name='Animated Armoury halberd chain', src='Animated Armoury (no MCO)', mco=0, light=[f'anims_aa/2000000012/2hw_attack{x}.hkx' for x in ('right', 'left', 'right')], heavy=['anims_van/meshes/actors/character/animations/2hw_attackpower.hkx']),
    dict(id='staffcast', name='Staff cast (right hand)', src='OAR Magic Spell Casting (staves and wands; no MCO)', mco=0, light=['anims_mag/OpenAnimationReplacer/Magic Spell Casting/Main/mrh_Release.hkx'] * 3, heavy=['anims_mag/OpenAnimationReplacer/Magic Spell Casting/Main/mrh_preaimedcon.hkx', 'anims_mag/OpenAnimationReplacer/Magic Spell Casting/Main/mrh_aimedconcentration.hkx', 'anims_mag/OpenAnimationReplacer/Magic Spell Casting/Main/mrh_aimedconcentration.hkx']),
    dict(id='ritual', name='Ritual cast (both hands)', src='OAR Magic Spell Casting (ritual spells; no MCO)', mco=0, light=['anims_mag/OpenAnimationReplacer/Magic Spell Casting/Main/ritualspell_aimrelease.hkx'] * 2, heavy=['anims_mag/OpenAnimationReplacer/Magic Spell Casting/Main/ritualspell_release.hkx']),
    dict(id='fists', name='Fists', src='Skyrim\'s own (with SkySA; no MCO)', mco=0, light=['anims_mag/h2h_attackright.hkx', 'anims_mag/h2h_attackleft.hkx', 'anims_mag/h2h_attackright.hkx'], heavy=['anims_mag/skysa_power2hw1.hkx']),
]
# each weapon's choices: the first is the one your game plays now (by its type and keywords), the others installed sets that fit it
MOVESET_OF = {   # (first: Skyrim's own chain, your pick - no MCO; the MCO set your game plays now with MCO installed is last)
    'cw_scythe': ['van2hw', 'aa_halberd', 'scythe'], 'cw_staff': ['aa_qstaff', 'van2hw', 'wolong'], 'cw_wand': ['staffcast', 'ritual'],
    'cw_rapier': ['aa_rapier', 'van1h', 'rapier'], 'tab_pike': ['aa_pike', 'van2hm', 'spear'], 'tab_scythe': ['van2hw', 'scythe'],
    'tab_rapier': ['aa_rapier', 'van1h', 'rapier'], 'tab_mace': ['van1h', 'mace'], 'tab_staff': ['aa_qstaff', 'van2hw', 'wolong'],
    'wd_soulcaller': ['staffcast', 'ritual'], 'wd_javelin': ['staffcast', 'aa_pike'], 'wd_mutagen': ['staffcast', 'van1h'],
    'wd_slayer': ['van1h', 'aa_rapier', 'sword1h'], 'wd_bane': ['van2hm', 'lgs2'],
    'sk_1h': ['van1h', 'sword1h', 'mace'], 'sk_2h': ['van2hm', 'van2hw', 'lgs2'], 'sk_dagger': ['van1h', 'dagger'], 'sk_fists': ['fists'], 'sk_staff': ['staffcast', 'ritual'],
}
_AS = {a['id']: a for a in ANIMSETS}
for _g, _items in MOVESTYLES:
    for _it in _items:
        if _it['id'] not in MOVESET_OF: continue
        _it['styles'] = [dict(id=_sid, name=_AS[_sid]['name'] + (' - needs MCO (your game now)' if _AS[_sid].get('mco', 1) else ''), clips=[f'{_sid}_l{j}' for j in range(len(_AS[_sid]['light']))] + [f'{_sid}_h{j}' for j in range(len(_AS[_sid]['heavy']))], heavyAt=len(_AS[_sid]['light']),
                              what=f"{len(_AS[_sid]['light'])} light attacks in a row as the game chains them, then the power attack. From {_AS[_sid]['src']}.") for _i, _sid in enumerate(MOVESET_OF[_it['id']])]
        _it['real'] = True

# ================================================================================================ (Noah, Nov 29, 17:33: "make sure everything
# confirmed in the doc is actually what's seen in the game. I also don't see the dragon priest weapons on here and make sure in the systems
# tab is all up to date after each build so it's accurate information especially the being built as well as the ideas I want done")
NB12 = '74f52ce'   # (with 243679a: the game made to match the doc's picks)
SYSTEMS_CHECKED = NB12   # every feature's status checked against the game at this build (main() stops the build when a newer game commit isn't checked)
U('wd_looks', what='Your picks: the Soulcaller Conjurer\'s Runes + Soul Wisps; the Flask Lock Pistol Transmutation Runes + Living Mutagen (on its orb); the Dragon Slayer Golden Mist + Sovngarde Light; Alduin\'s Bane Words of Power + World-Eater\'s Fire; the Javelin Elemental Edge + Wyrm Ember. (The Soulcaller\'s and the Slayer\'s changed in the doc on Nov 29 morning; the game wears them from 243679a, your answer.)')
F('wd_docpicks', 'wonders', 'The Soulcaller, the Dragon Slayer and the Flask Lock Pistol as the doc has them', 'ready', 'Your answers (Nov 29 evening): the doc had saved new picks for three wonders that never reached the game. Now the game matches: the Soulcaller\'s Staff in Conjurer\'s Runes with Soul Wisps; the Dragon Slayer in Golden Mist with Sovngarde Light; the Flask Lock Pistol\'s strike is Acid Splash - each strike splashes acid off its head over the dead in front of you (it was Mutating Strike).',
  how='Draw the Soulcaller and the Dragon Slayer (the Tester\'s Kit); strike the dead with the Flask Lock Pistol.', look='Runes and wisps on the Soulcaller\'s head; a golden mist and light on the Slayer; an acid burst and pool in front of you with each Mutagen strike.', since=NB12)
F('tb_moves4', 'tablet', 'Your move picks for eight more Tablet weapons', 'ready', 'The doc showed these as your picks but the game still did the old ones; now built: Voice of the Mountain - Gale Hammer (each hit\'s gust pushes the dead behind back too); Chaurus Fang - Paralytic Bite (three bites on one paralyse it 2 s) and Hunter\'s Spit (a glob 10 m ahead bursts into a venom pool for 6 s); Mace of the Bound - Oblivion Gate (a gate tears open ahead, pulls the dead in for 2 s, snaps shut in fire); Grasp of Apocrypha - Lurker\'s Arm (every fifth cast one giant tentacle sweeps the front, knocking all down); Spriggan\'s Heartroot - Spriggan\'s Grove (6 s of growth round you: you heal, the dead slow); Lil\' Atronach - Last Blast (it bursts in fire when done); the Egg Sac - Cocoon (the dead that die webbed burst into more spiderlings; no more double damage). Every Tablet weapon now does what the doc marks (in the game).',
  how='The Tester\'s Kit: each of the eight, its light and heavy (the Atronach and the Egg Sac thrown).', look='Each as its card in Weapons > Tablet lineup describes.', since=NB12)
# ---- every status made true (his ask): what's done is done, what isn't started is an idea, and only what is actually under way is building
U('ui_statbars', st='done', t='The stat bars: remade on yours (you picked Tempered)', what='Three designs remade on your bars; you picked A, Tempered - see "The stat bars: A, Tempered".', since='')
U('cw_ownmodels', st='done', what='Done: our own Daedric rapier, Elder Wand and Ebony quarterstaff from Skyrim\'s own meshes, and the scythes (see "Our own class weapon models"); the Tablet\'s Frostmourn, Wyrmspine and the Soulcaller\'s Staff too ("More of our own models").')
U('cw_onemodel', st='done', what='The same as "One model per class weapon, in game" (kept there).')
U('cw_trinity', st='done', what='A choice in Weapons > Class weapons (the wand\'s sixth look). Not worn in the game: your Destruction look is Glintstone Mist.')
U('cw_trinity2', st='done', what='Its row shows in the wand\'s ladder. Not worn in the game: your Destruction look is Glintstone Mist.')
U('cw_fumes', st='done', what='A choice in Weapons > Class weapons (the scythe\'s second look). Not worn in the game: your Alchemist look is Shadowflame, twice over at Legendary.')
U('cw_layers', what='Your tier looks as the game has them now: one look through every tier, more of it and brighter each tier (Sorcery at Tier I was retired on Nov 29). At Legendary: the Alchemist\'s Shadowflame burns twice over; the Destruction wand\'s Glintstone Mist at its brightest; the Summoner\'s Sunfire with Dawn Halo over it; the Spellsword\'s rapier its element\'s second look (no spell: Bare Blade + Spellbound; fire: Searing Edge + Fire-Bound; frost: Frost-Bound + Cold Steel; shock: Storm-Bound + Live Wire; sun: Sun-Bound + Dawnguard; arcane: Mana Edge + Arcane-Bound).')
for _i in ('al_rings', 'al_souls', 'al_seals'): U(_i, st='idea', what='Part of the trials redesign (not started yet).')
U('al_redesign', what='Your note: all four trials redone with their sounds and visuals - the rings you couldn\'t see, the souls, the seals that were only magic visuals. Not started yet.')
U('sm_portal', st='idea', what='Your note: the Summoner\'s conjurations should step out of Skyrim\'s conjuring portal (the Soulcaller\'s cats already do). Not started yet.')
U('cw_sheath', st='idea', what='Your note: it must stay the Flask Lock Pistol when drawn and sheathed. Not started yet.')
U('wo_grass', st='idea', what='Your note: one grass piece floating over the water at Riverwood. Not started yet.')
U('cb_jump', what='In the game since f88dc6b as a probe: any of the dead that moves more than 45 units right after your hit is written to the log, with why. Waiting on a log from a night where you see it.')
U('kb_dead', what='In the game as a probe: the first 40 keys you press in play are written to the log. Waiting on a log from a game where the keyboard stops with the controller connected.')
U('rl_abilities', what='Your answer: keep the relics\' moves as they are, their effects redone on the element kits. Next build.')
U('mv_real', what='Your answer: our own animations for the movesets. Skyrim\'s own swings already play; our own quarterstaff and pike sets come next, after your animation test (Now > Decisions).')
U('rl_list', what='All ten in the game, each dropped to every player when its city\'s Dragon Priest falls, each our own model with its own look: see them in Weapons > Dragon Priest relics.')
for _i in ('pz_bo3', 'ui_inv3', 'ui_tab3'): U(_i, since='d331bd6')   # (built in 08f07a7, d331bd6's line)
for _i in ('fl_rest', 'cw_radiant', 'cw_rapiershock'): U(_i, since='515a4b2')
# ---- your asks not started yet, so they show in "Your ideas still to do"
F('tb_models', 'tablet', 'Models for the new Tablet weapons', 'idea', 'Your note: our own models for the weapons you added to the Tablet (they show without their model in the doc until each is made).')
F('cw_unique', 'classes', 'More unique weapons of our own', 'idea', 'Your note: "make them look even better when we remake all the weapon models as well as more unique weapons since we won\'t rely on weapon mods anymore".')
F('tb_ourclaws', 'tablet', 'Our own claws', 'idea', 'The Tablet\'s claws are still Animated Armoury\'s models; ours come with the claws\' own moveset.')
F('kt_2k', 'world', 'A 2K option for the effects', 'idea', 'Your pick: the effects ship in 4K with a 2K option in the MCM for weaker PCs. The 4K effects are in; the MCM option isn\'t built yet.')
F('pz_place', 'altars', 'The puzzle pieces where you want them', 'idea', 'The ten puzzles\' pieces stand where I guessed round each altar. Once you\'ve walked them, tell me where any should go.')
DECIDED += [
    dict(when='2026-11-29', sys='wonders', q='The Soulcaller\'s look: the game had Spectral Mist + Soul Fire, the doc Conjurer\'s Runes + Soul Wisps.', pick='Conjurer\'s Runes + Soul Wisps (the doc)', where='chat', done='The game wears it from 243679a.'),
    dict(when='2026-11-29', sys='wonders', q='The Dragon Slayer\'s look: the game had Dragonfire Runes + Slayer\'s Runes, the doc Golden Mist + Sovngarde Light.', pick='Golden Mist + Sovngarde Light (the doc)', where='chat', done='The game wears it from 243679a.'),
    dict(when='2026-11-29', sys='wonders', q='The Mutagen Staff\'s strike: the game had Mutating Strike, the doc Acid Splash.', pick='Acid Splash (the doc)', where='chat', done='Built in 74f52ce.'),
]
WAITING = [
    dict(tab='now', sub='decisions', where='Now > Decisions', what='The animation test', about='When you\'re home: draw a bow in first person and jump - tell me if the jump is slow and smooth.'),
    dict(tab='weapons', sub='relics', where='Weapons > Dragon Priest relics', what='The ten relics, as they are in the game', about='Each relic on its own model in its look, with what its hits and heavy do. Notes on any go in its box.'),
    dict(tab='lore', sub='puzzles', where='Lore > Puzzles', what='The puzzles are in', about='Each optional, 10,000 Cursed Essence. Walk them and tell me where a piece should stand instead.'),
]
LATEST = dict(build=NB12, when='Nov 29, evening', title='The doc and the game agree; the Dragon Priest relics; the Systems tab made accurate', changes=[
    'Checked every pick the doc shows as yours against the game. Four didn\'t match; your answers put the doc\'s picks in the game: the Soulcaller (Conjurer\'s Runes + Soul Wisps), the Dragon Slayer (Golden Mist + Sovngarde Light), the Mutagen Staff\'s Acid Splash.',
    'Eight Tablet move picks were only in the doc; now built: Gale Hammer, Paralytic Bite, Hunter\'s Spit, Oblivion Gate, Lurker\'s Arm, Spriggan\'s Grove, Last Blast, Cocoon. Each move in the doc is marked (in the game) where the game does it.',
    'Weapons > Dragon Priest relics: the ten priests\' weapons on their own models in the look they wear in the game, with what each does.',
    'Systems: every status checked. "Built - not on your PC yet" for what\'s built but not installed; "Being built now" only what is under way; "Your ideas still to do" for every ask not started.',
    'The Element kits page no longer says the 2K option is in the MCM - it isn\'t yet (it\'s in your ideas).',
])

# ---- (Noah: "I don't see the dragon priest weapons on here") the ten relics as the game has them: its own data (tools/esp_ids.py
# PRIEST_WEAPONS - name, kind, damage, its line), the look it wears (tools/weaponfx.py ALL), the priest who drops it (sheets/curse.json)
def relics():
    import sys
    sys.path.insert(0, str(ROOT / 'tools'))
    import esp_ids, weaponfx, weaponlooks
    boss = json.loads((ROOT / 'sheets' / 'curse.json').read_text())['bosses']
    out = []
    for city, (who, name, model, kind, dmg, line) in esp_ids.PRIEST_WEAPONS.items():
        k = 'priest_' + who
        look, col = weaponfx.ALL[k][3], weaponfx.ALL[k][4]
        names = [weaponlooks.W[k][1][int(x[1:]) - 1] for x in look.split('+')]
        hit, _, heavy = line.partition(' Heavy: ')
        hit = hit.split('. ', 1)[-1].removeprefix('Light: ')
        out.append(dict(id=who, key=k, name=name, priest=boss[city]['name'], city=city, kind=kind, dmg=dmg, hit=hit[:1].upper() + hit[1:], heavy=heavy[:1].upper() + heavy[1:],
                        look=look.split('+')[0], looks=[dict(name=n['name'], desc=n['desc']) for n in names], col=col))
    return out
RELICS = relics()
# ---- each move's design marked where the game does it (his picks, all built by 74f52ce), "(today)" no longer meaning anything
IN_GAME_TAB = {'frostmourn': ('chill', 'frostring'), 'gravebell': ('toll', 'gravetoll'), 'lanternwick': ('freeze3', 'blizzard'), 'wyrmspine': ('sweep', 'quake'),
               'eclipse': ('alternate', 'twilight'), 'fushammer': ('galehammer', 'fus'), 'giantclub': ('launch', 'stomp'), 'soulrender': ('trap', 'storm'),
               'chaurus': ('paralytic', 'spit'), 'bound': ('brand', 'gate'), 'apocrypha': ('lash', 'lurker'), 'spriggan': ('heartsap', 'grove'),
               'wardshield': ('ward', 'charge'), 'sweetroll': ('sing', 'fireball'), 'atronach': ('flame', 'lastblast'), 'eggsac': ('web', 'cocoon')}
IN_GAME_WD = {'soulcaller': ('soulbeam', 'cat'), 'javelin': ('bounce', 'fly'), 'mutagen': ('six', 'splash'), 'slayer': ('fireball', 'rain'), 'bane': ('ash', 'tornado')}
def mark_in_game():
    import re
    for rows, game in ((TABLET_MOVES, IN_GAME_TAB), (WONDERS, IN_GAME_WD)):
        for w in rows:
            g = game.get(w['id'], ())
            slots = []
            for i, (sl, sn, opts) in enumerate(w['slots']):
                new = []
                for o in opts:
                    o = list(o); o[1] = re.sub(r' \((today|new)\)$', '', o[1])
                    if i < len(g) and o[0] == g[i]: o[1] += ' (in the game)'
                    new.append(o)
                slots.append((sl, sn, new))
            w['slots'] = slots

# ---- (Noah, Nov 29 evening: "make the rest of the models for the new tablet weapons so I can see them with their look effects") each
# added weapon's five looks (tools/weaponlooks.py), its own model in the doc (live/tab_<id>.json)
def tab_looks():
    import sys
    sys.path.insert(0, str(ROOT / 'tools'))
    import weaponlooks
    return {i: [dict(id=f'o{k + 1}', name=l['name'], desc=l['desc']) for k, l in enumerate(weaponlooks.W['tab_' + i][1])]
            for i in ('fushammer', 'soulrender', 'chaurus', 'bound', 'giantclub', 'spriggan', 'wardshield', 'sweetroll', 'atronach', 'eggsac', 'apocrypha')}
TAB_LOOKS = tab_looks()

# ================================================================================================ (Noah, Nov 29, 21:08: "I made my changes on the
# doc and I want you to make the rest of the models for the new tablet weapons so I can see them with their look effects. Other than that
# what else can we do for the next 2hr until I'm back home?" - his answer: all four I offered)
NB13 = '085e490'   # (with dcd0b03, 0267db8 and 887f8ae; its release passed)
SYSTEMS_CHECKED = NB13
U('tb_models', st='ready', t='Our own models for the new Tablet weapons', what='All ten added weapons on our own models, 4K textures, each with five looks to pick from in Weapons > Tablet lineup (the first is worn until you pick): Voice of the Mountain (a Word Wall stone head), Soulrender (a cracked black soul gem in Daedric prongs), Chaurus Fang (a Falmer blade with fang teeth and chitin), Mace of the Bound (a spiked Daedric cage and horns), Giant\'s Toe Club (a trunk with a mammoth toe lashed on), Spriggan\'s Heartroot (three twisted roots and a glowing knot), the Sweetroll (with a lit fuse), Lil\' Atronach (a petty soul gem with a flame in it), the Egg Sac (frostbite eggs in webbing). The Ward-Shield is in the doc; the game keeps Skyrim\'s Blades shield until I check how ours sits on your arm.',
  how='Roll the Tablet (or the Tester\'s Kit) for each; draw it, look at it in first and third person and in the inventory.', look='Our models in the hand, each wearing its look.', since='dcd0b03')
F('rl_looks2', 'relics', 'The relics\' looks, subtle', 'ready', 'Your notes: the Mistblade only mist (no hilt sparks, no circling light); the Windcutter only wind; the Glacier Greatsword a calm ice; the Storm Blade the Spellsword\'s lightning; Rahgot\'s knife a green poison mist; the Grief Blade a subtle red aura; the Sealbreaker green runes glowing slightly; the Nightcaller\'s Scythe light blue and grey with slow drifting particles; the Arcane Maul a subtle blue arcane aura. The Keyhammer as it was (you said it looks right).',
  how='The Tester\'s Kit: draw each relic.', look='Each as its card in Weapons > Dragon Priest relics shows.', since='dcd0b03')
U('rl_abilities', st='ready', t='Relic effects on the element kits', what='Your answer: the moves as they were; their effects now the element kits\' own - each hit the kit\'s baked impact (spirit, holy, frost, shock, arcane), each heavy the kit\'s nova, pillar or burst (the Windcutter a pillar of wind, the knife the poison burst, the Grief Blade the blood burst).',
  how='Hit the dead with each relic, light and heavy.', look='The element kits\' impacts on each hit and their novas or pillars on each heavy.', since='dcd0b03', note='')
U('sm_portal', st='ready', what='Every summon of yours steps out of Skyrim\'s conjuring portal: the portal opens under it the moment it appears, for 2 s.', how='Cast your summons (and at the cap, the one called up in its place).', look='The purple conjuring portal under each summon as it comes.', since='dcd0b03')
U('kt_2k', st='ready', what='The MCM\'s Effects page: "2K effects" - the baked spell and ability effects from 2K textures instead of 4K, lighter on weaker PCs.', how='MCM > Effects > 2K effects on, then use a move with a nova or pillar.', look='The same effects, a little softer.', since='dcd0b03')
U('ui_fades', st='ready', what='Boxes fade in as they appear: the Tablet\'s hold, the countdown between nights, the altar\'s words, the weapon\'s uses, the weapon card - and the banners, cards and lore, which already faded in and out.', how='Hold E on the Tablet, wait for the countdown, draw a weapon.', look='Each box comes up softly over a third of a second.', since='0267db8')
F('ui_fadesout', 'hud', 'Every box fades out too', 'idea', 'The boxes above fade in; fading out needs each box kept on screen a moment after it ends - next, box by box.')
WAITING = [
    dict(tab='weapons', sub='tablet', where='Weapons > Tablet lineup', what='Pick a look for each new Tablet weapon', about='Each of the ten added weapons on our own model now, with five looks under it. The first is what the game wears until you pick.'),
    dict(tab='weapons', sub='relics', where='Weapons > Dragon Priest relics', what='The relics\' new looks', about='Each redone from your notes. Looks right / Change it again, as before.'),
    dict(tab='now', sub='decisions', where='Now > Decisions', what='The animation test', about='When you\'re home: draw a bow in first person and jump.'),
]
DECIDED += [dict(when='2026-11-29', sys='hud', q='What else to do in the 2 hours before you\'re home?', pick='All four: the relics\' effects on the kits, the summon portal, the 2K effects option, box fades and the UI fitting any screen', where='chat', done='Built in dcd0b03 and 0267db8 (fade-out and screen fitting still to do).')]
LATEST = dict(build=NB13, when='Nov 29, night', title='Our own models for the new Tablet weapons; the relics redone from your notes', changes=[
    'The ten weapons you added to the Tablet on our own models (4K), five looks each to pick from under each one in Weapons > Tablet lineup.',
    'The relics\' looks redone subtle from your notes: mist only, wind only, calm ice, the Spellsword\'s lightning, green poison mist, a red aura, green runes, a slow blue-grey sleep, a blue arcane aura.',
    'The doc\'s 3D looks were drawn far stronger than the game wears them; now each is drawn only as strong as its art in the game, so a subtle look reads subtle here too.',
    'The relics\' hits and heavies play the element kits\' own effects; their moves are the same.',
    'Your summons step out of Skyrim\'s conjuring portal.',
    'MCM > Effects > "2K effects" for weaker PCs.',
    'Boxes fade in as they appear (fading out is next).',
])
RELIC_FX = {'vahlok': ('the spirit kit\'s impact', 'a pillar of spirit'), 'nahkriin': ('the holy kit\'s impact', 'a holy nova'), 'volsung': ('a light gust', 'a pillar of wind'),
            'zahkriisos': ('the frost kit\'s impact', 'a frost nova'), 'otar': ('the shock kit\'s impact', 'a shock nova'), 'rahgot': ('a burst of poison', 'the poison flask\'s burst'),
            'krosis': ('a burst of spirit', 'the blood flask\'s burst'), 'hevnoraak': ('the spirit kit\'s impact', 'a holy nova'), 'vokun': ('the spirit kit\'s impact', 'a pillar of spirit'),
            'morokei': ('the arcane kit\'s impact', 'an arcane nova')}
for _r in RELICS: _r['fx'] = RELIC_FX.get(_r['id'], ('', ''))

# ================================================================================================ (Noah, Nov 29, 22:39: "For the new and existing
# tablet weapons I want only the legendary weapons to have an animated look the other rarity weapons should just be the model. The models
# need to be 4k hyper realistic textures so they look like real Skyrim weapons. And for the cake bomb make that look have sparks on its
# fuse." - textures: "Both"; and his doc notes and look picks of 22:34-22:37)
NB14 = '2f4f0d4'   # (with 32081f1)
SYSTEMS_CHECKED = NB14
F('tb_legendlook', 'tablet', 'Only the Legendary Tablet weapons wear a look', 'ready', 'Your note: the Voice of the Mountain and the Soulrender (the Legendary two) wear their animated look; every Rare and Epic weapon, new and old, is just its model - the Gravebell\'s dust, the Eclipse\'s sun and moon glow, the Lanternwick\'s halo, the Mace of the Bound\'s heat and the Heartroot\'s glowing heart taken off too. (The Lanternwick\'s candle and the Sweetroll\'s fuse stay: they are the thing itself.)',
  how='Roll the Tablet (or the Tester\'s Kit) and draw a Rare, an Epic and a Legendary weapon.', look='Only the Legendary one moves; the others are still models.', since='32081f1')
F('tb_lookpicks', 'tablet', 'Your looks for the Legendary two', 'ready', 'Your picks in the doc: the Voice of the Mountain in Mountain Wind, the Soulrender in Soul Mist. Your other picks (Chaurus Fang, Giant\'s Toe Club, Mace of the Bound, the Sweetroll) are kept: they would be worn if one became Legendary.',
  how='Draw the Voice of the Mountain and the Soulrender.', look='Wind round the hammer\'s head; a soul mist on the Soulrender\'s gem.', since=NB14)
F('tb_sparks', 'tablet', 'The Sweetroll\'s fuse throws sparks', 'ready', 'Your note: the Sweetroll remade - a baked bun with a glossy cracked glaze - and its fuse tip glowing and throwing sparks.',
  how='Roll the Sweetroll and draw it.', look='Sparks spitting off the lit fuse, a glow at its tip.', since='32081f1')
F('tb_metal', 'tablet', 'The Tablet\'s metal shines like Skyrim\'s', 'ready', 'Step one of "4K realistic": every metal on our Tablet models (the Gravebell, Lanternwick, Eclipse, Voice of the Mountain, Soulrender, Mace of the Bound, Chaurus Fang) now reflects through Skyrim\'s own steel shine, polished edges bright, grime and rust dull, bronze warm and steel cold.',
  how='Draw them in daylight and turn them.', look='Metal that catches the light as Skyrim\'s own weapons do.', since='32081f1')
F('tb_chaurus2', 'tablet', 'Chaurus Fang without the ovals', 'ready', 'Your note: the chitin ovals down the side of the blade taken off.', how='Draw the Chaurus Fang.', look='A plain curved blade with its fang teeth.', since=NB14)
F('tb_skyrimtex', 'tablet', 'Skyrim\'s own textures, 4K, on the weapons made from Skyrim\'s', 'building', 'Your answer "Both": the Voice of the Mountain (Nordic), the Soulrender and the Mace of the Bound (Daedric), the Chaurus Fang (Falmer) and the Ward-Shield (Blades) in Skyrim\'s own materials from your install, sharpened to 4K - built on your PC only (Skyrim\'s files never go in the repo). Needs your PC linked: it wasn\'t tonight.')
F('tb_photoreal', 'tablet', 'Our own textures remade photo-real', 'building', 'Your answer "Both": the models with no Skyrim original remade photo-real. Done: the Sweetroll. Next: the Lanternwick, the Eclipse, the Heartroot, the Egg Sac, Lil\' Atronach, the Gravebell.')
F('tb_giantclub', 'tablet', 'The Giant\'s Toe Club as Skyrim\'s own giant club', 'building', 'Your note: "This model should be the actual giants club from the Skyrim game". It will point at Skyrim\'s own club in your install (nothing of it copied); I need your PC linked to find its exact file. Until then it is our club.')
F('tb_apolook', 'tablet', 'The Grasp of Apocrypha\'s look in your hand', 'idea', 'It is Legendary and you picked Green Mist, but the book is a spell in the game, and spells don\'t wear weapon looks: it needs the look built as the spell\'s hand effect.')
U('tb_models', what='All ten added weapons on our own models with 4K textures: Voice of the Mountain (a Word Wall stone head), Soulrender (a cracked black soul gem in Daedric prongs), Chaurus Fang (a Falmer blade with fang teeth), Mace of the Bound (a spiked Daedric cage and horns), Giant\'s Toe Club (a trunk with a mammoth toe lashed on), Spriggan\'s Heartroot (three twisted roots and a knot), the Sweetroll (with a lit, sparking fuse), Lil\' Atronach (a petty soul gem with a flame in it), the Egg Sac (frostbite eggs in webbing). Only the Legendary ones wear a look. The Ward-Shield is in the doc; the game keeps Skyrim\'s Blades shield until I check how ours sits on your arm.')
WAITING = [
    dict(tab='now', sub='decisions', where='Now > Decisions', what='The animation test', about='When you\'re home: draw a bow in first person and jump - tell me if the jump is slow and smooth.'),
    dict(tab='weapons', sub='tablet', where='Weapons > Tablet lineup', what='The Tablet weapons as they are now', about='Only the Legendary wear a look; the Chaurus Fang without its ovals; the Sweetroll\'s sparking fuse. Notes go in each box.'),
    dict(tab='systems', sub='', where='Systems > Being built', what='Link your PC when you\'re home', about='Skyrim\'s own 4K textures and the giant\'s club come from your install, so they need your PC linked (open this chat in the Claude desktop app).'),
]
DECIDED += [dict(when='2026-11-29', sys='tablet', q='The 4K realistic textures: Skyrim\'s own materials, our own remade photo-real, or both?', pick='Both - Skyrim\'s own (from your install, never committed) for the weapons made from Skyrim\'s; ours photo-real for the rest', where='chat', done='Started in 32081f1 (the Sweetroll, the metal shine); Skyrim\'s own need your PC linked.')]
LATEST = dict(build=NB14, when='Nov 29, late night', title='Only the Legendary Tablet weapons wear a look; the Sweetroll\'s sparking fuse', changes=[
    'Every Rare and Epic Tablet weapon, new and old, is just its model now; the Voice of the Mountain and the Soulrender (Legendary) wear your picks, Mountain Wind and Soul Mist.',
    'The Sweetroll remade: a baked bun, a glossy cracked glaze, a fuse that glows and throws sparks (in the game and in the doc).',
    'The metal on our Tablet models now shines through Skyrim\'s own reflections - step one of the 4K realistic look.',
    'The Chaurus Fang without the ovals down its blade.',
    'Skyrim\'s own 4K textures and the giant\'s own club need your PC linked - they come from your install.',
])

# ================================================================================================ (Noah, Nov 29, 23:43: "Finish the still to do
# and for the grasp of apocrypha's since it will be a spell give it a skyrim magic model like when viewing the fire bolt spell in the base
# Skyrim UI it shows a 3D viewable model of the spell ... This model animation should apply to ALL spells I have in my mod like how the
# weapons get an inventory model that's 3D viable and animated." - his answers: one per ladder, growing each rung; ours on every spell;
# conjurations a soul orb; the Apocrypha both)
NB15 = '5dc5afa'   # (with 4d3424a; Skyrim's own materials and the giant's club straight onto his PC, 32f6fe6's tools)
SYSTEMS_CHECKED = NB15
F('sp_models', 'classes', 'Every spell its own animated model in the Magic menu', 'ready', 'Your note and picks: as Skyrim\'s Fire Bolt shows its flaming ball, every spell the Echo Altar gives - Skyrim\'s, Mysticism\'s, Apocalypse\'s and ours - shows its own animated model in the Magic menu, one per ladder (your pick), each rung bigger and fiercer: a fireball with flames rushing off a boiling core, a frost orb in drifting mist, a plasma orb crackling with arcs, a sun with a turning corona, an arcane spiral; a ring of the element for the Walls, a turning storm for the Storms; a blade of the element for the Spellsword\'s spells; a soul orb in its family\'s colour for every conjuration (your pick); the Tester\'s Kit a gold orb.',
  how='Open the Magic menu and pick a spell of each class; turn it; look at a rung 1 and a Legendary one.', look='Each spell\'s model playing as Weapons > Spell models shows it.', since='4d3424a')
U('tb_apolook', st='ready', t='The Grasp of Apocrypha: its model and its mist on your hand', what='Your answer "Both": in the Magic menu the black book in Green Mist (your look pick); and while it\'s readied, the same Green Mist curling round your casting hand.',
  how='Roll the Grasp of Apocrypha; open the Magic menu on it; ready it.', look='The book in mist in the menu; green mist round your hand.', since='4d3424a')
U('tb_skyrimtex', st='ready', what='Your answer "Both": the Voice of the Mountain\'s iron from the Nordic hammer, the Soulrender\'s and the Mace of the Bound\'s ebony from the Daedric mace, the Chaurus Fang\'s blade from the Falmer sword - your install\'s own textures, made seamless and sharpened to 4K over ours. On your PC only (Skyrim\'s files never go in the repo; the installer keeps them). The Ward-Shield is Skyrim\'s own Blades shield in the game already.',
  how='Draw the Voice of the Mountain, the Soulrender, the Mace of the Bound and the Chaurus Fang in daylight.', look='Their metal as Skyrim\'s own weapons\' metal.', since='')
U('tb_giantclub', st='ready', what='Your note: the Giant\'s Toe Club is now Skyrim\'s own giant club, brought down to your hands (60%), its textures at 4K. On your PC only, from your install.', how='Roll the Giant\'s Toe Club and draw it.', look='The giants\' own club in your hands.', since='')
U('tb_photoreal', st='ready', what='Your answer "Both": the models with no Skyrim original remade photo-real - the Gravebell\'s bronze greening in its recesses, the Lanternwick\'s and Heartroot\'s real wood grain, the Eclipse\'s worked gold and dark steel, iron with rust in its pits, woven cloth, grained leather, the Egg Sac\'s veined eggs; their metals\' shine rebuilt to match. (The Sweetroll was remade first.) Lil\' Atronach is a soul gem and stays one.',
  how='Draw the Gravebell, Lanternwick, Eclipse, Heartroot and the Egg Sac.', look='Worn, real surfaces instead of flat colour.', since=NB15)
WAITING = [
    dict(tab='weapons', sub='spells', where='Weapons > Spell models', what='Every spell\'s model', about='One per ladder, each rung bigger. Notes go in the box under them.'),
    dict(tab='weapons', sub='tablet', where='Weapons > Tablet lineup', what='The Tablet weapons as they are now', about='Skyrim\'s own materials and the giant\'s own club on your PC; the rest remade photo-real.'),
    dict(tab='now', sub='decisions', where='Now > Decisions', what='The animation test', about='Draw a bow in first person and jump - tell me if the jump is slow and smooth.'),
]
# (Dec 1: "Give me previews to approve for each one before you put it in game")
WAITING.insert(0, dict(tab='sounds', where='Sounds (top) and Sounds > Brews', what='The brew drink preview, and two new sounds', about='Play the brew drink at the top of the Sounds tab and mark Looks right or Change it; mark the bottle toss and glass break takes under Brews.'))
DECIDED += [
    dict(when='2026-11-29', sys='classes', q='How unique should each spell\'s Magic menu model be?', pick='One per ladder, growing each rung', where='chat', done='Built in 4d3424a.'),
    dict(when='2026-11-29', sys='classes', q='The other mods\' and Skyrim\'s spells: ours, or keep theirs?', pick='Ours on every spell', where='chat', done='Built in 4d3424a.'),
    dict(when='2026-11-29', sys='classes', q='What a Conjure spell\'s model shows', pick='A soul orb in its family\'s colour', where='chat', done='Built in 4d3424a.'),
    dict(when='2026-11-29', sys='tablet', q='The Grasp of Apocrypha: its menu model only, or the Green Mist on your hand too?', pick='Both', where='chat', done='Built in 4d3424a.'),
]
LATEST = dict(build=NB15, when='Nov 30, after midnight', title='Every spell its own animated model; Skyrim\'s own materials on your PC; the rest photo-real', changes=[
    'Every spell the Echo Altar gives shows its own animated model in the Magic menu, as the Fire Bolt does: one per ladder, each rung bigger - see Weapons > Spell models.',
    'The Grasp of Apocrypha: the black book in Green Mist in the menu, and the mist round your casting hand while it\'s readied.',
    'Skyrim\'s own materials at 4K on the Voice of the Mountain, the Soulrender, the Mace of the Bound and the Chaurus Fang; the Giant\'s Toe Club is Skyrim\'s own club - both from your install, on your PC only.',
    'The Gravebell, Lanternwick, Eclipse, Heartroot and Egg Sac remade photo-real.',
    'The doc showed the Lanternwick and the Eclipse on the old mod staffs; now on our own models, as the game has them.',
])

# ================================================================================================ (Noah, Nov 30, 01:28: "I want the test kit to
# automatically update and contain all of the items, weapons, & magic of the most current version of every build. The test kit should also
# have its own UI and can be opened from equipping the spell and using the shout button as it does now. It should also let me control
# spawning enemies, freeing echo alters, spawning the bosses and everything I need to have access to in order to efficiently test my mod.")
NB16 = 'd6c88f7'   # (with 369fbd7: the kit's page; 7728786 the spell models from his note)
SYSTEMS_CHECKED = NB16
F('tk_page', 'hud', 'The Tester\'s Kit: its own page, every build\'s newest in it', 'ready', 'Your note: cast the Tester\'s Kit as now (the shout button) and its own page opens over the paused game, in our menus\' style. Its lists are read from the game each time, so every build\'s newest weapons, armour, potions, spells, enemies and bosses are in it without anyone adding them. ITEMS: each class\'s kit at every tier, the wonders, relics and Tablet weapons, then every weapon, armour, potion, book and arrow of ours. MAGIC: every Echo Altar spell by class and ladder, learn or forget (Skyrim\'s and the other mods\' too), our own spells and powers, the two shouts. THE NIGHT: now, as night N, the next night, dawn, the event nights, the mini-boss, the dead held back or cleared, the hour, the sky. THE DEAD: every one of the dead, 1, 5 or 10 before you. BOSSES: each city\'s Dragon Priest (and his relic), the night bosses, the mini-bosses. ECHO ALTARS: each city freed, its Dragon Priest next, cursed again, or you there; every city at once; a trial here. YOU: god mode, endless magicka and stamina, Cursed Essence, healed, your class.',
  how='Cast the Tester\'s Kit. Click through each section; or up / down, left / right, A / Enter, LB / RB, B / Esc.', look='Our page over the paused game; what you press done, said at its foot.', since='369fbd7')
U('sp_models', what='Your note and picks: as Skyrim\'s Fire Bolt shows its flaming ball, every spell the Echo Altar gives - Skyrim\'s, Mysticism\'s, Apocalypse\'s and ours - shows its own animated model in the Magic menu, one per ladder (your pick), each rung bigger and fiercer. Your note (Nov 30): now at 60 fps - 120 frames to each 2-second loop, so they move smoothly. A fireball with flames rushing off a boiling core, a frost orb in drifting mist, a plasma orb crackling with arcs, a sun with a turning corona, an arcane spiral; a ring of the element for the Walls, a turning storm for the Storms; a blade of the element for the Spellsword\'s spells, its foot now rounded round the orb and fading into it (your note: no hard cut line); the Walls fading out from their middle (your note: no hard cut box); a soul orb in its family\'s colour for every conjuration; the Tester\'s Kit a gold orb.', since='7728786')
U('tb_apolook', what='Your notes: in the Magic menu the book alone - the white circle (its turning spell ring) and the green outline gone - with Mora\'s tentacles rising out of its pages and writhing. While it\'s readied, the Green Mist curls round your casting hand (your answer "Both"). The book in your hand keeps its turning rune circle (your answer: only the Magic menu model loses it).', since='7728786')
WAITING = [
    dict(tab='now', sub='', where='Now > To test', what='The Tester\'s Kit\'s new page', about='Cast it in game: every section, a few buttons in each.'),
] + WAITING
LATEST = dict(build=NB16, when='Nov 30, night', title='The Tester\'s Kit: its own page, always up to date', changes=[
    'Cast the Tester\'s Kit as before: its own page opens over the paused game - ITEMS, MAGIC, THE NIGHT, THE DEAD, BOSSES, ECHO ALTARS, YOU.',
    'Its lists come from the game itself, so each build\'s newest items, spells, enemies and bosses are in it automatically.',
    'Spawn any of the dead (1, 5 or 10), raise any boss or city\'s Dragon Priest, free or curse any city or all of them, go to any city, start the night as any night, end it, hold the dead back.',
    'Learn or forget every Echo Altar spell, our own spells and powers, and the two shouts; god mode, endless magicka and stamina, Cursed Essence.',
    'From your notes on the spell models: 60 fps; the Spellsword\'s blades rounded into their orb; the Apocrypha\'s book with Mora\'s tentacles writhing out of it, the circle and outline gone; the Walls fading out from their middle.',
])

# ================================================================================================ (Noah, Nov 30, his notes on the workshop:
# the relics, the javelin and the Soulcaller ok; Lil' Atronach, Spriggan's Heartroot and the Ward-Shield cut; the Sweetroll and the Egg Sac
# Skyrim's own; the Egg Sac's moves ice, the Gravebell's gold; the Magic menu's models; the Tab signs 4K 60 fps)
NB17 = 'f12f3cc'
SYSTEMS_CHECKED = NB17
F('tb_cut3', 'tablet', 'Lil\' Atronach, Spriggan\'s Heartroot and the Ward-Shield cut', 'ready', 'Your picks (no): the three are out of the Tablet\'s pool - it never rolls them - and out of the lineup and the move picks here.',
  how='Roll the Tablet a dozen times.', look='None of the three comes up.', since=NB17)
F('tb_skyclutter', 'tablet', 'The Sweetroll and the Egg Sac: Skyrim\'s own', 'ready', 'Your notes: the Sweetroll of the Damned is Skyrim\'s own sweet roll with our lit fuse set into the hole in its middle, its sparks still spitting; the Frostbite Egg Sac is Skyrim\'s own frostbite spider egg sac, the size of a baseball in your palm. Both from your install with their textures at 4K, on your PC only (Skyrim\'s files never go in the repo; the installer keeps them).',
  how='Roll the Sweetroll and the Egg Sac; hold each, look at it on the Tablet before you take it, and throw it.', look='Skyrim\'s sweet roll with the fuse burning in its top; a pale spider egg sac filling your palm.', since=NB17)
F('tb_mvcolour', 'tablet', 'The Egg Sac\'s moves in ice, the Gravebell\'s in gold', 'ready', 'Your notes: the Egg Sac\'s burst, the mist over the ground and the deaths in its web are frost now, not green acid (the webs and spiderlings as before); the Gravebell\'s toll - every 5th hit and the Grave Toll slam - all gold, the Sun Fire flash in it that was white coloured gold too.',
  how='Throw the Egg Sac into a crowd; let one die webbed. Hit the dead five times with the Gravebell, then slam.', look='Ice-blue bursts and frozen deaths; a gold shockwave and gold flash.', since=NB17)
U('ui_tab3', what='Your notes: the Tab menu\'s four signs alive, now drawn ahead at 4K quality and played at 60 fps (your note, Nov 30) - 120 frames to a 2-second loop, every motion in them turning a whole number of times so the loop never jumps: Skills\' three bars rising in turn under drifting embers, the Items pack swaying with a gold coin flipping out of it and a glint over its buckle, the Map\'s route drawing itself dash by dash to its mark under a swinging compass needle, Magic an arcane circle turning round a flickering flame with sparks trailing round it. Each plays faster while you point at it.',
  how='Press Tab and watch each medallion for a few seconds; point at each.', look='Smooth, sharp signs that loop without a jump.', since=NB17)
U('ui_mag3', what='Your notes: the spell\'s model in the Magic menu is our own animated one (Weapons > Spell models) - for Chain Lightning a plasma orb crackling with arcs, large beside its details. (Nov 30: the workshop\'s Magic menu now shows those same models, in the list and beside the chosen spell.)',
  look='The spell\'s own animated model, large, beside its details.')
WAITING = [w for w in WAITING if w['what'] != 'Every spell\'s model']
DECIDED += [
    dict(when='2026-11-30', sys='relics', q='The nine Dragon Priest relics as the doc shows them', pick='All ok', where='doc: Weapons > Relics', done='As built.'),
    dict(when='2026-11-30', sys='wonders', q='The Wyrmspine Javelin and the Soulcaller\'s Staff as the doc shows them', pick='Both ok', where='doc: Weapons > Wonders', done='As built.'),
    dict(when='2026-11-30', sys='tablet', q='Keep Lil\' Atronach, Spriggan\'s Heartroot and the Dragonguard Ward-Shield?', pick='No - cut all three', where='doc: Weapons > Tablet lineup', done='Cut in f12f3cc.'),
    dict(when='2026-11-30', sys='tablet', q='The Grasp of Apocrypha\'s look (it showed o1)', pick='Keep Green Mist', where='chat', done='Set back to Green Mist; the game had it already.'),
    dict(when='2026-11-30', sys='hud', q='The Tablet screen', pick='Ok', where='doc: UI > Screens', done='As built.'),
    dict(when='2026-11-30', sys='tablet', q='The Grasp of Apocrypha: should the book in your hand lose its rune circle too?', pick='Only the Magic menu model', where='chat', done='As built: the menu\'s book has none, the one in your hand keeps it.'),
]
LATEST = dict(build=NB17, when='Nov 30, early morning', title='Your notes: the Tab signs at 4K and 60 fps; Skyrim\'s own sweet roll and egg sac; ice and gold moves', changes=[
    'The Tab menu\'s four signs drawn ahead at 4K quality, 60 fps, 2-second loops that never jump.',
    'The Sweetroll is Skyrim\'s own sweet roll with our fuse burning in it; the Egg Sac is Skyrim\'s own frostbite spider egg sac, baseball-sized in your palm (on your PC).',
    'The Egg Sac\'s moves in ice instead of acid green; the Gravebell\'s toll all gold.',
    'Lil\' Atronach, Spriggan\'s Heartroot and the Ward-Shield cut from the Tablet.',
    'The workshop\'s Magic menu shows our own spell models, in the list and beside the chosen spell.',
])

# ================================================================================================ (Noah, Nov 30 morning, his notes on the
# workshop and his answers: real 3D spell models; Skyrim's own tentacles for the Apocrypha; an icing dollop on the sweet roll)
NB18 = '5c40f43'
SYSTEMS_CHECKED = NB18
U('sp_models', what='Your notes and picks: as Skyrim\'s Fire Bolt shows its flaming ball, every spell the Echo Altar gives - the other mods\' and Skyrim\'s too - shows its own model in the Magic menu, one per ladder, each rung bigger and fiercer. (Nov 30, your pick: real 3D shapes) each is real 3D now and turns whole with the menu: a ball of the element\'s own matter - its 4K surface (fire\'s turbulent lava-light, frost\'s crazed crystal, lightning\'s plasma filaments, the sun\'s granules, arcane flowing streams, a soul\'s wisps in its family\'s colour) sliding round it in two layers that boil through each other - inside a corona bright at its edge; fire and the sun with flames licking up off it all the way round; bands circling the higher rungs; the walls, storms and touch spells built round the same balls. The touch spells\' flame now rises straight out of the orb at its foot (your note).',
  how='Open the Magic menu on a few spells of each ladder and turn the model with the mouse.', look='A solid-looking ball of the element from every side, its surface moving; the touch spells\' flame rising out of the orb.', since=NB18)
U('ui_tab3', st='ready', what='Your notes: the Tab menu\'s four signs drawn ahead at 4K quality and played at 60 fps - 2-second loops that never jump - each now centred on its gold medallion (your note, Nov 30), its name under the circle.', since=NB18)
U('ui_mag3', st='ready', what='Your notes: the spell\'s model in the Magic menu is our own - real 3D now (your pick), filling the box under the spell\'s details. (The workshop\'s Magic menu shows the same models in 3D, turning, filling that box with no square behind them.)', since=NB18)
U('ui_inv3', st='ready', what='Your notes: the item\'s model turned about its own middle, so it stays centred in the box under its card, and one of our weapons wearing its look at the tier it\'s at. (Nov 30: the workshop\'s Inventory shows it so - Soulrender, Legendary, in the look you picked, turning in the middle of the box.)',
  how='Open the Inventory on one of our weapons with a look.', look='The weapon turning in the middle of the box, its look moving on it.', since=NB18)
U('tb_skyclutter', what='Your notes: the Sweetroll of the Damned is Skyrim\'s own sweet roll with our lit fuse set in its middle, its sparks still spitting - and (Nov 30, your pick) a swirl of the roll\'s own icing piped round the fuse, covering the hole; the Frostbite Egg Sac is Skyrim\'s own frostbite spider egg sac, the size of a baseball in your palm, its 4K sheet grown from Skyrim\'s small one (a cluster of glossy egg-beads with webbing over them, in its own colours) so it\'s sharp up close. Both from your install, on your PC only.', since=NB18)
F('tb_apotent', 'tablet', 'The Grasp of Apocrypha\'s tentacles: Hermaeus Mora\'s own', 'ready', 'Your notes and picks: in the Magic menu the book stands open toward you with Hermaeus Mora\'s own tentacles from Dragonborn (the Black Books\' - real, skinned 3D tentacles) coming out of the centre of its pages the way the pages face. (Dec 1) Short and thick like a green octopus\'s arms, parted at their roots and curled; they squirm like Li\'l Arnie\'s from Black Ops 3 Zombies - a slow wave running down each arm from root to tip, the tip circling, each arm in its own time, 3 s a loop (made to play by itself); their skin octopus green, mottled, and a skin of green light flowing along each, bright at its edges, green veins glowing within. From your install, on your PC only.', how='Open the Magic menu on the Grasp of Apocrypha; turn it, and watch the tentacles for a few seconds.', look='Three short green octopus arms curling out of the open pages, squirming slowly, glowing green. If they stand still, tell me - their loop is the one thing I can\'t check from here.', since=NB18)
DECIDED += [
    dict(when='2026-11-30', sys='spells', q='The spell models in 3D, turning 360: how?', pick='Real 3D shapes', where='chat', done='Built in 5c40f43.'),
    dict(when='2026-11-30', sys='tablet', q='The Grasp of Apocrypha\'s tentacles in 3D: whose?', pick='Skyrim\'s own (Dragonborn)', where='chat', done='Built from your install, on your PC (Nov 30 night).'),
    dict(when='2026-12-01', sys='tablet', q='The book\'s spine', pick='A real spell book\'s back, not the black cylinder', where='chat', done='A smooth rounded leather back with four raised bands and capped ends (the Grasp of Apocrypha\'s book, in your hand and in the menu).'),
    dict(when='2026-11-30', sys='tablet', q='The Grasp of Apocrypha\'s model: what\'s half as big, and what stands up?', pick='Just the tentacles half as big; both the book and the tentacles standing up', where='chat', done='On your PC (Nov 30 night).'),
    dict(when='2026-11-30', sys='tablet', q='What covers the hole in the sweet roll under the fuse?', pick='An icing dollop', where='chat', done='Built in 5c40f43 (your PC).'),
]
LATEST = dict(build=NB18, when='Nov 30, morning', title='Your notes: every spell model real 3D; icing round the fuse; a sharp spider egg', changes=[
    'Every spell model real 3D, turning with the menu: balls of the element\'s own matter in 4K surfaces, coronas, flames and bands.',
    'The touch spells\' flame rises straight out of the orb.',
    'The Tab signs centred on their gold medallions.',
    'The sweet roll\'s hole covered with a dollop of its own icing round the fuse; the spider egg sac sharp at 4K (on your PC).',
    'The workshop\'s Magic and Inventory menus: the real models, turning, filling the box with no square behind them.',
    'The Grasp of Apocrypha: Hermaeus Mora\'s own tentacles rising out of the book in 3D, writhing, green veins glowing (your PC).',
])

NB19 = 'c62b791'   # (Dec 1: the book's spine and the tentacles' look - gone over: only tb_apotent and the spine changed)
SYSTEMS_CHECKED = NB19
U('tb_apotent', what='Your notes and picks: in the Magic menu the book stands open toward you with Hermaeus Mora\'s own tentacles from Dragonborn (the Black Books\' - real, skinned 3D tentacles) coming out of the centre of its pages the way the pages face, their roots flush with the pages (Dec 1). Short and thick like a green octopus\'s arms, parted at their roots and curled; they squirm like Li\'l Arnie\'s from Black Ops 3 Zombies - a slow wave running down each arm from root to tip, the tip circling, each arm in its own time, 3 s a loop (made to play by itself); their skin octopus green, mottled, and a skin of green light flowing along each, bright at its edges, green veins glowing within. (Dec 1) Green mist and motes of green light rise off the pages and stream out along the tentacles. The workshop\'s Spells tab plays the same squirm (the game\'s own loop, frame by frame) and the mist flowing. From your install, on your PC only.',
  look='Three short green octopus arms curling out of the open pages from flush with them, squirming slowly, glowing green, green mist and motes streaming from the pages along them. If they stand still, tell me - their loop is the one thing I can\'t check from here.')

U('tb_apotent', what='Your notes and picks: in the Magic menu the book stands open toward you with Hermaeus Mora\'s own tentacles from Dragonborn (the Black Books\' - real, skinned 3D tentacles) coming out of the centre of its pages the way the pages face, their roots flush with the pages. Short and thick like a green octopus\'s arms, parted at their roots and curled; they squirm like Li\'l Arnie\'s from Black Ops 3 Zombies - a slow wave running down each arm from root to tip, the tip circling, each arm in its own time, 3 s a loop (made to play by itself); their skin octopus green, mottled, a skin of green light bright at its edges, green veins glowing within. (Dec 1, your picks) Two staggered rows of octopus suckers down the inside of each arm\'s curl - each a raised fleshy lip round a ribbed funnel and a dark central pit, dark purple, big at the root and shrinking to pinheads at the tip - on a 2048 x 8192 sheet (4K-class) with its own relief map so the lips and hollows catch the light. Green mist and motes of green light rise off the pages and stream out along the tentacles. The workshop\'s Spells tab plays the same squirm (the game\'s own loop, frame by frame), the suckers, and the mist and motes flowing. From your install, on your PC only.',
  look='Three short green octopus arms curling out of the open pages, two rows of dark purple suckers along the inside of each, squirming slowly, green mist and motes streaming from the pages along them. If they stand still, tell me - their loop is the one thing I can\'t check from here.')
DECIDED += [
    dict(when='2026-12-01', sys='tablet', q='The Grasp of Apocrypha\'s suckers: how laid out?', pick='Two rows, inner side', where='chat', done='Two staggered rows down the inside of each arm\'s curl (your PC).'),
    dict(when='2026-12-01', sys='tablet', q='The suckers: real 3D cups or 4K painted relief?', pick='4K painted relief', where='chat', done='Colour and relief maps at 2048 x 8192; the squirm untouched (your PC).'),
    dict(when='2026-12-02', sys='altars', q='The brew drink: how is it animated?', pick='Made in code (Mixamo has none) - previewed in the workshop first', where='chat', done='Planned (Systems > Echo Altars).'),
    dict(when='2026-12-02', sys='altars', q='The brew bottle in your hand', pick='One bottle of our own, glowing in each brew\'s colour with its sign', where='chat', done='Planned.'),
    dict(when='2026-12-02', sys='altars', q='While you drink', pick='Walk slowly, no attacks or casting', where='chat', done='Planned.'),
    dict(when='2026-12-02', sys='classes', q='Blood, Spirit and Wind magic: where?', pick='Each class where it fits, and all three as Destruction ladders', where='chat', done='Planned (Systems > Classes); the spells shown for your OK first.'),
    dict(when='2026-12-01', sys='combat', q='Limbs coming off the dead: when?', pick='Kills and while alive (legless ones crawl, one-armed ones keep coming)', where='chat', done='Planned (Systems > Combat).'),
    dict(when='2026-12-01', sys='combat', q='What can take a limb off?', pick='Every weapon its own way (blades cut, blunt smashes, arrows tear, fire to ash, frost shatters, shock blasts apart)', where='chat', done='Planned.'),
    dict(when='2026-12-01', sys='combat', q='Which of the dead lose limbs?', pick='All of the dead - every enemy in the mod, the requirement mods\' ones too; bosses and champions only on their death', where='chat', done='Planned.'),
    dict(when='2026-12-01', sys='combat', q='Controlling the gore', pick='A Mod Configuration menu setting: off / kills only / full', where='chat', done='Planned.'),
    dict(when='2026-12-01', sys='combat', q='This look (living, glowing, particles streaming - Black Ops 3 Zombies) as the art direction for every weapon: what now?', pick='Start restyling now - but ask me for everything you would change to enhance the gameplay feel; after this build, playtest and the test list', where='chat', done='The tentacles first; every weapon\'s restyle put to you, one by one, before it is built.'),
]

# ================================================================================================ (Noah, Dec 2, 00:14-00:20: "I also finalized the
# sound workshop tab so build that" ... "whats the best way I can make the trials more challenging so failing the trial is possible?")
NB20 = '70edae1'
NB21 = '5d405e8'   # (the fourth batch of moments: 332 of 400)
NB22 = '2046392'   # (limbs, the fast version; 341 of 400)   # (the second batch of moments; his footsteps left out)
SYSTEMS_CHECKED = NB22
F('tr_fail', 'altars', 'Trials can be failed', 'ready', 'Your picks (Dec 2): each trial its own way to fail - The Restless: the souls must be laid to rest before the night ends; The Stone\'s Whisper: out of the found place for 10 s while the night is fought (the ring counts it down); Hold the Light: once begun, the held time running all the way back to nothing; The Seals: all three broken in one night, and a seal left standing 30 s after its guard falls raises him again (the quest line counts it down). A failure loses the trial\'s progress (the Whisper\'s place stays found - only its count starts over), the altar\'s light goes out until the next night begins (nothing counts there till then), with your Trial failed sound and a HUD line saying why.', how='Take up The Restless, kill a few in the light, then let dawn come; or step out of Hold the Light until it drains; or leave a seal open 30 s.', look='The FAILED line with its reason, the dark burst at the altar, the Trial failed sound; the trial waits for the next night.', note='"whats the best way I can make the trials more challenging so failing the trial is possible?"', since=NB20)
DECIDED += [
    dict(when='2026-12-02', sys='altars', q='How should a trial be failed?', pick='Each trial its own way (the four rules in Systems > Trials can be failed)', where='chat', done=f'Built in {NB20}.'),
    dict(when='2026-12-02', sys='altars', q='What should failing a trial cost?', pick='Reset, retry next night - progress lost, the altar dark until the next night', where='chat', done=f'Built in {NB20}.'),
    dict(when='2026-12-02', sys='altars', q='How should a failure show?', pick='Your Trial failed sound, the altar\'s light snuffed out and a HUD line', where='chat', done=f'Built in {NB20}.'),
    dict(when='2026-12-02', sys='world', q='Where a new take covers a moment you gave a Skyrim sound in November, what plays?', pick='New takes replace them', where='chat', done=f'Built in {NB20}.'),
    dict(when='2026-12-02', sys='combat', q='Sounds for things not in the game yet (limbs, the crawl, the brew drink): wait, or build those now?', pick='Build those features now too', where='chat', done='Being built.'),
    dict(when='2026-12-02', sys='combat', q='Limbs: the fast version first, or cut each mod\'s body into real limbs?', pick='Fast version first', where='chat', done='Built in 2046392.'),
    dict(when='2026-12-02', sys='altars', q='The brew drink: a workshop preview first, or straight into the game?', pick='Preview first', where='chat', done='At the top of the Sounds tab.'),
    dict(when='2026-12-02', sys='combat', q='The fall into the crawl when one loses its legs', pick='Made in code - pitching forward to the ground, then your Zombie Crawl', where='chat', done='Being built.'),
    dict(when='2026-12-02', sys='world', q='The 6 Echo Altar remakes with no mark saved', pick='You marked them (all Use)', where='chat', done=f'In the game in {NB20}.'),
    dict(when='2026-12-02', sys='world', q='Your footsteps for the dead from the requirement mods: layer, replace theirs everywhere, or keep theirs?', pick='Keep their own footsteps - delete all eight of mine (every kind is a requirement mod\'s body)', where='chat', done='Left out of the game.'),
    dict(when='2026-12-02', sys='altars', q='The brew drink preview (second look)', pick='Change it: "the liquid should hold the shape of the glass when its being drunk so it flows down the snout of the bottle"', where='Sounds tab', done='The brew fills the glass and stays level, running down the neck as you drink - for your OK.'),
    dict(when='2026-12-02', sys='altars', q='The brew drink preview', pick='Change it: "hyper realistic like a bo3 zombies perk bottle with our own custom label with the perks logo on it"', where='Sounds tab', done='The new 3D bottle at the top of the Sounds tab for your OK.'),
    dict(when='2026-12-02', sys='altars', q='Bottle toss and glass break sounds: spend about 10 credits?', pick='Yes', where='chat', done='Made (3 takes each, 18 credits) - in the Sounds tab under Brews for your marks.'),
]
LATEST = dict(build=NB22, when='Dec 2, early morning', title='Your Sounds tab in the game; trials can be failed', changes=[
    'Your finalized Sounds tab: 610 Use takes of 400 sounds in the game files, levelled as previewed, several takes played in turn; 332 at their moments - the menus and HUD, the brews, the summons, the spells by ladder and element, every weapon\'s power, the glider and the shouts too (the rest wait for their features) - (the nights and the countdown, the special nights, the dead, every boss\'s arrival and moves, the altar and trials, the Tablet, the flasks, the slide and landings, the weapons and their held hums). The rest get their moments next.',
    'Your new takes replace the Skyrim sounds you picked for the weapons and abilities in November.',
    'Trials can be failed, each its own way; a failure resets it and the altar stays dark until the next night.',
    'Limbs, the fast version: arms and legs come off the night\'s dead every weapon its own way, legless ones crawl (your Zombie Crawl) - MCM > Effects > Limbs.',
    'The brew drink\'s preview is at the top of the Sounds tab for your OK - remade from your note as a real 3D BO3-style perk bottle with our own label and each brew\'s sign.',
    'New in the Sounds tab (Brews): the bottle toss and the glass break - 3 takes each to mark.',
])

# ---- Dec 2, afternoon: the brew drink in the game (his OK), his menu theme, the workshop down to his picks, the test list and kit in play order
NB23 = '1a84a08'   # (the brew drink, his menu theme, the Tester's Kit in play order)
SYSTEMS_CHECKED = 'e1e8cdd'
U('br_drink', st='ready', since='616b930', what='Your picks and notes (Dec 2), your OK on the 3D preview: buy a brew and its bottle is in your hand - our own BO3-style perk bottle (moulded glass, a crimped crown cap with the brew\'s sign on top, our label round it in the brew\'s colour with its sign in a gold medallion and its name either side, the brew glowing inside), held before your eyes in a gloved hand in first person, in your right hand in third. You thumb the cap off and tip it up to your mouth; the brew lies level in the glass and runs down the neck in three gulps (your note), about 2.5 s, walking slowly with no attacks, blocks or casting; then you flick it away ahead and to the right and it smashes where it lands with your bottle toss and glass break sounds; the brew\'s own kick-in sound after.',
  how='Buy a brew at an Echo Altar (or the Tester\'s Kit > Brews > DRINK, any of the 20); once in first person, once in third. Try to swing or cast while drinking.', look='The bottle in your hand, its label and colour the brew\'s; the cap flying off, the brew running down the neck as you gulp; the bottle flicked away and smashing; slow walking and no attacks until it\'s gone.')
U('snd_ingame', st='ready', since='616b930', what='Your Sounds tab, finalized Dec 2: only the takes you marked Use (613 takes of 402 sounds), each cut, looped and levelled exactly as you heard it in its preview; several takes of one sound play in turn; mono in the world (they move with what makes them, fading with distance), stereo for the menus and the HUD; loops crossfade round with no seam. 343 play at their moments now: the menus, the HUD, the nights, rounds and special nights, the dead and every boss, the altar and its trials (including the failed one), the Tablet, the brews (bought, drunk, the bottle tossed and smashing, each one\'s kick-in), the summons, the flasks, movement and the glider, the shouts, every weapon\'s draw, swings, hits, held hum and ultimate, the wonders\' and Tablet weapons\' powers, the altar\'s spells by ladder and element, the limbs and the crawl. 59 wait for their features (the element hit bursts and kill effects, ground effects, Blood, Spirit and Wind magic, the Soulcaller\'s chain, a word-dragon\'s word, a perk used). Your eight footsteps are left out (your pick).',
  how='Play a whole night start to finish with the sound up: the menus, an altar, a few weapons and spells, a brew, a boss.', look='Your marked takes at their moments, nothing silent where it shouldn\'t be, nothing too loud or stacking.')
F('mn_theme', 'menu', 'Your own main menu theme', 'ready', 'Your track (Dec 2, "Broken Clock Menu", made by you in ElevenLabs from the prompt we wrote off your Black Ops 2 reference): from the launch\'s loading screen and in the main menu, 0:18 to 1:30 of it, faded in over 3 s and out over 5 s, its peak evened down so it\'s never loud, then round again; it fades away as a game starts. In place of Skyrim\'s main theme (your November pick).',
  how='Launch the game and sit in the main menu past 1:15 so it loops; start a game.', look='The eerie broken-clock piano from the loading screen on, never loud, fading and starting over; gone as you load in.', note='"Use this as the intro music and make it fade in and fade out ... reduce the volume of it ... trim the intro to start at 18 seconds and trim the end to fade out at 1 minute and 30, and then it loops after that"', since='616b930')
U('nov27_small', what='The class cards\' words in Ember Tally gold (the screen as it was); the first trial is Slay the Undead. (The menu music is now your own theme - see "Your own main menu theme".)')
F('tk_order', 'start', 'The Tester\'s Kit for this test: in play order, with Brews', 'ready', 'Your ask (Dec 2): its pages now go in the order a test does - YOU (god mode, essence, your class), ITEMS, MAGIC, BREWS (new: every brew drunk as if bought - its bottle in your hand - or given back), ECHO ALTARS (free them, take up a trial, and new: fail the trial taken up here), THE NIGHT, THE DEAD, BOSSES. Everything else reads itself from the game as before, so this build\'s newest is in it.',
  how='Cast the Tester\'s Kit; go through the pages left to right as you test.', look='The eight pages in that order; Brews drinking each one; Fail it snuffing out a trial.', note='"make sure my test kit is correct and has everything that I need in the correct order with all of these new changes"', since=NB23)
F('st_build', 'start', 'This build is the one on your PC', 'ready', 'The top right of this page names the build on your PC; it should be this one (the brew drink, your menu theme) before you start. The Tester\'s Kit needs Data\\SKSE\\Plugins\\CurseOfAlduin_Test.ini (the installer keeps it).',
  how='Launch the game: your menu theme plays from the loading screen; in game the Tester\'s Kit power is yours.', look='Your theme at the menu; the Tester\'s Kit in your powers.', since=NB23)
F('st_mcm', 'start', 'The settings that switch the new things on', 'ready', 'Mod Configuration > The Curse of Alduin: Effects > Limbs on Full (the default) so arms and legs come off and the legless crawl; Blood on. Nothing else to change.',
  how='Open the Mod Configuration menu once at the start.', look='Limbs: Full; Blood: on.', since=NB23)
DECIDED += [
    dict(when='2026-12-02', sys='altars', q='The brew drink preview (third look)', pick='Approved - "I approved the preview for the drink"', where='chat', done=f'In the game in 616b930.'),
    dict(when='2026-12-02', sys='menu', q='A theme song for the main menu', pick='Your own "Broken Clock Menu" (ElevenLabs), 0:18 to 1:30, faded, quieter, looping', where='chat', done='In the game in 616b930.'),
    dict(when='2026-12-02', sys='world', q='The workshop\'s unused options', pick='"remove them out of the workshop and keep all of my selected stuff"', where='chat', done='Only your picks show now: the options you didn\'t pick are gone from every tab (looks, tier ladders, kit parts and sounds, lights, cursors, UI directions and menu versions, Tablet looks, the sound takes you didn\'t use).'),
    dict(when='2026-12-02', sys='altars', q='The bottle toss and glass break takes', pick='Marked (one toss, two breaks)', where='Sounds tab', done='In the game in 616b930.'),
]
WAITING = [w for w in WAITING if w.get('tab') != 'sounds']
LATEST = dict(build=NB23, when='Dec 2, afternoon', title='The brew drink and your menu theme in the game; the workshop down to your picks; ready for your big test', changes=[
    'The brew drink, from your approved preview: our perk bottle in your hand, the cap off, the brew running down the neck in three gulps, flicked away to smash (your toss and break sounds).',
    'Your own menu theme, Broken Clock, 0:18 to 1:30, faded in and out, quieter, looping from the launch.',
    'The workshop shows only your picks now: every option you didn\'t pick is gone, on every tab.',
    'The test list starts with "Before you start" and follows the game from the menu on; the Tester\'s Kit\'s pages go in that order too, with a new Brews page and Fail the trial.',
])

INSTALLED = {'sha': '1a84a08', 'date': '2026-12-02', 'label': 'The brew drink, your menu theme, your Sounds tab in the game, limbs and the crawl, trials that can fail, the Tester\'s Kit in play order',
             'extra': 'The Grasp of Apocrypha\'s tentacles and the Tablet\'s textures from your own install kept as they were'}
INSTALLS['1a84a08'] = '2026-12-02 17:30'
F('fx_launchcrash', 'stability', 'The crash at launch (Dec 2) fixed', 'ready', 'Your crash right after installing 1a84a08: the main menu\'s background sound asked for its record on the launch\'s loading screen, before Skyrim had read its data (the crash log, read against this build\'s symbols: the menu music, the sound loop, a form lookup on an empty data handler). Sounds now wait until the game\'s data is loaded.', how='Launch the game.', look='The loading screen and the main menu with your theme, no crash.', since='e1e8cdd')
INSTALLED['sha'] = 'e1e8cdd'
INSTALLED['label'] = 'The crash at launch fixed; with the brew drink, your menu theme, your Sounds tab in the game, limbs and the crawl, trials that can fail, the Tester\'s Kit in play order'
INSTALLS['e1e8cdd'] = '2026-12-02 18:00'

# ---- Dec 2, evening: his big playtest of e1e8cdd - what's fixed in 418fdf7, and everything else he found, on the list as being built
NB24 = '418fdf7'   # (the saves that crashed as they loaded, the altar's blessing, one QUIT, the old Tablet map icon gone; with 9526eb9's menu clicks and embers)
SYSTEMS_CHECKED = NB24
U('br_drink', t='A brew is the altar\'s blessing', st='ready', since=NB24, what='Your pick (Dec 2, after your test: "completely remove the perk drinking a bottle animation and model and come up with a better idea ... that can be integrated in Skyrim easier" - you chose the Altar blessing): no bottle and no drink - buy a brew and you are blessed as Skyrim\'s shrines bless you: the altar\'s blessing sound (Skyrim\'s own), a burst of light at your feet in the brew\'s colour and motes climbing you for a few seconds, then the brew\'s own kick-in sound; its sign joins your row of brews. Nothing in your hands, nothing to wait for, your controls never slowed. The bottle models are gone from the mod.',
  how='Buy a brew at an Echo Altar (or the Tester\'s Kit > Brews > BLESS, a few of the 20).', look='The blessing sound, the light in that brew\'s colour round you, the kick-in sound a moment later, its sign in your brew row - and no bottle anywhere.', note='"completely remove the perk drinking a bottle animation and model"')
F('fx_savecrash', 'stability', 'Saves that crashed as they loaded', 'ready', 'Your test: "Pr - Checkpoint" and "Pr - Dawn" crashed loading, "Pr - Night Begins" loaded. Read from the saves themselves: each held a few references (in Riverwood) to effect forms we make while the game runs - forms no save keeps - so the loader met a reference to nothing and fell over. Now, as a save is written, each such reference is saved as a bare invisible marker instead, and taken away when the save loads; nothing of ours a save can\'t hold goes into one. Your three broken saves are repaired as copies beside them in your Saves folder: "Pr - Checkpoint (repaired)" (two: the BE5BAFC5 one and tonight\'s), "Pr - Dawn (repaired)"; the originals are untouched.',
  how='Load "Pr - Dawn (repaired)" and "Pr - Checkpoint (repaired)". Then play a little, save during a night with effects on screen, quit to the main menu and load that save.', look='Every one loads; your own save from mid-night loads too.', note='"my first save with the character name PR works, but the second two saves, so the checkpoint and the dawn, won\'t load"', since=NB24)
F('hud_quitone', 'hud', 'One QUIT in the pause menu', 'ready', 'Your screenshot: the two quit tiles\' names ran past their edges. Now six tiles in two columns and one QUIT centred under them; pressing it asks QUIT - MAIN MENU or DESKTOP (B / Esc backs out). Every tile\'s name now shrinks to fit inside it if it ever had to.',
  how='Esc (or Start) > SYSTEM: move down to QUIT with the keys / pad and with the mouse; press it, try both answers on separate runs, and back out once.', look='QUIT centred at the bottom, nothing running past an edge; its question with MAIN MENU and DESKTOP.', note='"make it one centered quit button on the bottom there ... when they press it, it brings up the option to either quit to main menu or quit to desktop"', since=NB24)
F('hud_tabletmap', 'tablet', 'One Tablet icon on the map', 'ready', 'Your screenshot: two icons for the Tablet of Mysteries on the world map. The old drawn one (an amber ring with a little tablet) is gone; Skyrim\'s own marker (the standing-stone slab, named when you hover it) stays.',
  how='Open the map on a night the Tablet has come down.', look='Only the slab icon by its city.', note='"remove the old Tablet of Mysteries icon"', since=NB24)
F('mn_mainclicks', 'menu', 'Main menu buttons open what they say', 'ready', 'Your test: every main menu button opened the CO-OP PARTY page. A click was read before the menu had moved its choice to the clicked line, so the party page took it. Now only a click on the CO-OP PARTY line itself (or choosing it with the keys or pad) opens it.',
  how='Main menu: click each line - Continue, New, Load, Creations, Credits - and CO-OP PARTY last.', look='Each does its own thing; only CO-OP PARTY opens the party page.', note='"every button opened the co-op party UI"', since='9526eb9')
F('snd_embers', 'menu', 'The main menu\'s embers sound', 'ready', 'Your test: the menu\'s embers were silent. The sound was asked for before the game had read our plugin and was then never looked up again; now it\'s looked up until it\'s found.',
  how='Sit in the main menu with the sound up.', look='The soft crackle of the embers under your theme.', note='"I don\'t hear the sound effects ... the embers in the menu"', since='9526eb9')
# what he found that is being built now (his test of e1e8cdd)
for _i, _s, _t, _w, _n in [
    ('pt_movesets', 'movement', 'Movesets from the best mods', 'Your pick: Elden Ring style - BFCO, Elden Rim Moveset Collection, Edgemaster, Mixed Scythe and SCAR as requirements, in place of moves of our own.', '"I don\'t want us to create our own moves"'),
    ('pt_movemods', 'movement', 'The movement mods back', 'Your pick: all the movement ones back - True Directional Movement (with lock-on on the right stick), Animation Motion Revolution, Better Jumping, TK Dodge, Dynamic Animation Casting, SmoothCam - and Skyrim Souls RE and Tween Menu Overhaul for the menus. Put back from where they were set aside (Data\\_to_delete) with the game closed.', '"I lost the ability to lock on to enemies with clicking my right stick"'),
    ('pt_fps', 'world', 'Frame rate unlimited in play, 120 in the menus', 'Your test: 60 fps (140 before) on your 165 Hz monitor. A line every 10 s in the log now shows the frame rate, what our HUD costs and the cap, to find what holds it; the aim is no cap in play and 120 at the main menu.', '"It was running at 60 FPS"'),
    ('pt_sounds', 'combat', 'Sounds that miss or land off their moment', 'Your test: some sounds never played and some came before or after what made them. Every sound\'s moment is being checked against its action.', '"some sounds don\'t line up with actions"'),
    ('pt_uiflash', 'hud', 'Our menus every time, no Skyrim flash first', 'Your test: Skyrim\'s own menu sometimes shows, or flashes before ours.', '"our UI often not showing ... flickers Skyrim UI before ours"'),
    ('pt_wand', 'classes', 'The Carian wand: textures and tip at base; a bolt every half second', 'Your test: at base the wand is solid blue and its light isn\'t at its tip. And your ask: hold attack fires a spell every 0.5 s again, with a different spell each tier - eight options to choose from on the Weapons tab.', '"revert the wand back to the original casting when holding it fires a spell every half a second"'),
    ('pt_trails', 'classes', 'Weapon looks and armour auras as real particles', 'Your ask: every weapon look and armour aura made of real 3D particles in the world, leaving sharp trails behind the motion; the auras loosely attached, lagging smoothly behind you (a jump, a turn).', '"3D individual physical particles leaving high-quality non-blurry trails"'),
    ('pt_waitnight', 'nights', 'Waiting for the night', 'Your test: the countdown ran, no dead came and its sound kept starting over.', '"no enemies spawned, audio kept replaying"'),
    ('pt_inventory', 'hud', 'Inventory and the Tween menu: no zoom, no blur, no pause', 'Your test: the inventory zoomed and blurred and paused the game. With Skyrim Souls RE and Tween Menu Overhaul back, it keeps your view and the world running.', '"must match FOV, not zoom/blur, not pause"'),
    ('pt_trialsfx', 'altars', 'The trials\' visuals remade', 'Your ask: the trials\' look made again - a section on the Altars tab to build it with you there first.', '"Trials visuals completely remade"'),
    ('pt_light', 'armour', 'The light source: three more ideas', 'Your ask: three more fitting ideas beside the Dragonborn Cloak, each shown on a real in-game player model.', '"3 more genius fitting ideas"'),
    ('pt_review', 'stability', 'The full review of the mod', 'Your ask: every system, model, weapon effect and trial read through against the logs, the release history and the Systems tab - what\'s broken, out of date or doesn\'t agree - written up.', '"Full professional deep-dive analysis of everything"'),
]:
    F(_i, _s, _t, 'building', _w, note=_n, since=NB24)
DECIDED += [
    dict(when='2026-12-02', sys='altars', q='How a brew is given (after your test)', pick='The altar\'s blessing - no bottle', where='chat', done='In the game in 418fdf7.'),
    dict(when='2026-12-02', sys='movement', q='Movesets', pick='Elden Ring style: BFCO, Elden Rim Moveset Collection, Edgemaster, Mixed Scythe, SCAR', where='chat', done='Being added as requirements.'),
    dict(when='2026-12-02', sys='movement', q='Which movement mods come back', pick='All the movement ones; Skyrim Souls RE and Tween Menu Overhaul too', where='chat', done='Being put back (with the game closed).'),
    dict(when='2026-12-02', sys='loading', q='Loading screens', pick='Ours for the main menu and loading saves; the Load Screen Compendium for loading in game', where='chat', done='Already how it works (in game ones show on fast travel and doors).'),
]
LATEST = dict(build=NB24, when='Dec 2, evening', title='Your playtest: the broken saves fixed and repaired, the brew is a blessing, one QUIT', changes=[
    'Saves no longer crash as they load: nothing of ours a save can\'t keep goes into one. Your Checkpoint and Dawn saves repaired as copies ("(repaired)") in your Saves folder.',
    'A brew is now the altar\'s blessing - no bottle, no drink.',
    'The pause menu\'s SYSTEM: one centred QUIT, asking main menu or desktop.',
    'The world map shows only Skyrim\'s slab icon for the Tablet.',
    'From 9526eb9 (not on your PC before): the main menu buttons open what they say, and the menu\'s embers are heard.',
    'Everything else from your test is on the test list as being built (movesets and movement mods, frame rate, sounds, our menus, the wand, real particle trails, waiting for the night, the inventory, the trials\' look, light-source ideas, the full review).',
])

INSTALLED['sha'] = NB24
INSTALLED['date'] = '2026-12-02'
INSTALLED['label'] = 'Saves that crashed as they loaded fixed (your Checkpoint and Dawn repaired as copies), a brew is the altar\'s blessing, one QUIT, one Tablet map icon, the main menu buttons and its embers; the movement mods and Skyrim Souls RE / Tween Menu Overhaul back'
INSTALLED['extra'] = 'Only the game\'s DLL changed; the brew bottle models and textures moved to Data\\_to_delete\\coa_418_brews. Put back from Data\\_to_delete and switched on: True Directional Movement, Animation Motion Revolution, Better Jumping, TK Dodge (and its sound), Dynamic Animation Casting, Skyrim Souls RE, Tween Menu Overhaul.'
INSTALLS[NB24] = '2026-12-02 19:45'
U('pt_movemods', st='ready', what='Your pick: all the movement ones back - True Directional Movement (lock-on on the right stick), Animation Motion Revolution, Better Jumping, TK Dodge (and its sound), Dynamic Animation Casting - and Skyrim Souls RE and Tween Menu Overhaul for the menus. Put back from Data\\_to_delete and switched on in your load order (Dec 2). SmoothCam was never in your game - it needs downloading, with the moveset mods.',
  how='In third person with a weapon out: click the right stick on one of the dead; dodge (TK Dodge\'s key); jump; cast while walking. Open the inventory and the Tween menu mid-night.', look='The lock-on marker and the camera holding on it; the dodge roll; the jump; the world still moving behind the menus.')

SYSTEMS_CHECKED = 'bf13ab1'
F('al_stick', 'altars', 'The Echo Altar with the left stick', 'building', "Your ask (Dec 2): the altar's menu moved with the left stick as well as the D-pad - a push moves one row (left / right across, as the D-pad), held it repeats; while the menu is open the stick moves the menu and no longer walks you off the altar (B leaves). Built in bf13ab1 - it goes on your PC with the next install.",
  how='At an Echo Altar on a controller: push the left stick up and down through the rows, hold it, push left / right on a brew; B to leave.', look='The focus following the stick one row a push, repeating when held; you stay on the altar.', note='"I should be able to navigate the UI for the echo alter using my left stick on my controller"', since='bf13ab1')

# (Dec 2, his ask: "update the systems tab ... so it's up to date") statuses gone over at bf13ab1
U('al_stick', st='built')
U('mv_real', st='done', t='Movesets: the moveset mods instead of our own', what='Your pick (Dec 2): "I don\'t want us to create our own moves" - the movesets come from BFCO, Elden Rim Moveset Collection, Edgemaster, Mixed Scythe and SCAR (see "Movesets from the best mods"). Our own animation work stops here.', how='', look='')
U('pt_inventory', what='Your test: the inventory zoomed and blurred and paused the game. Skyrim Souls RE and Tween Menu Overhaul are back on your PC (Dec 2): the menus no longer pause; what\'s left of the zoom and blur is next.')

U('mv_nododge', st='done', t='Our own dodge stays out; TK Dodge\'s is back', what='Our own dodge, slide strike and close call stay out (Nov 28). Since Dec 2 TK Dodge is back with the movement mods (your pick), so the dodge is TK Dodge\'s; sprinting any way and the slide are ours.', how='', look='')
U('mv_bo3', what='Your note: "our own combat and movement ... bo3 movement. Fluid smooth sliding with the ability to land sliding and jump to keep momentum". Ours, on top of the movement mods (back Dec 2): the slide from a sprint, landing into it, the slide-jump keeping the speed.')
U('kb_dodge', st='done', what='Our own dodge is out (Nov 28); TK Dodge\'s key is its own (back Dec 2). Sneak stays on C.', how='', look='')
U('tk_order', what='Your ask (Dec 2): its pages go in the order a test does - YOU (god mode, essence, your class), ITEMS, MAGIC, BREWS (every brew given as if bought - BLESS - or given back), ECHO ALTARS (free them, take up a trial, fail the trial taken up here), THE NIGHT, THE DEAD, BOSSES. Everything else reads itself from the game, so each build\'s newest is in it.', look='The eight pages in that order; Brews blessing you with each; Fail it snuffing out a trial.')
U('st_build', what='The top right of this page names the build on your PC; it should be the newest before you start (418fdf7 now: the saves fixed, the blessing, one QUIT). The Tester\'s Kit needs Data\\SKSE\\Plugins\\CurseOfAlduin_Test.ini (the installer keeps it).', how='Launch the game: your menu theme plays from the loading screen; in game the Tester\'s Kit power is yours.')

# (Dec 2, 20:00-20:30) bf13ab1 installed; the moveset mods and SmoothCam installed from his downloads
INSTALLED['sha'] = 'bf13ab1'
INSTALLED['label'] = 'The Echo Altar with the left stick; with 418fdf7 (saves fixed, the blessing, one QUIT, one Tablet map icon); the movement mods, BFCO with Elden Rim and Mixed Scythe, and SmoothCam'
INSTALLS['bf13ab1'] = '2026-12-02 20:10'
U('al_stick', st='ready')
U('pt_movesets', st='ready', what='Your picks (Dec 2): BFCO (the attack framework, its 1.6.1170 support, the shield bash; the next attack queued from the hit; Skyrim\'s weapon speed x BFCO\'s), the Elden Rim moveset collection for every weapon type, Mixed Scythe for scythes - our class scythe included (its keyword added to Mixed Scythe\'s conditions) - all with SCAR; Edgemaster left out (your pick: it is in MCO\'s old format). MCO\'s attack behaviour is switched off in Nemesis in BFCO\'s place. Needs one Nemesis run before the game (see the chat).',
  how='After the Nemesis run: a sword, a greatsword, a dagger, a mace, a battleaxe and the class scythe in third person - light combos, power attacks, a sprint attack, a jump attack, a shield bash.', look='Elden Ring-style combos on each, the scythe swinging as Mixed Scythe; no T-pose or frozen swings.')
F('pt_smoothcam', 'movement', 'SmoothCam', 'ready', 'Your pick (Dec 2): SmoothCam 1.8.1 for your game version (1.6.1170), its ESL in your load order - the third-person camera eases after you instead of being bolted on.', how='Third person: run, turn hard, jump, lock on with the right stick; then a slide and the glider.', look='The camera easing smoothly; nothing fighting our slide tilt or the glider\'s camera.', note='"SmoothCam"', since='bf13ab1')

# (Dec 2, 22:41, his ask: "update the TO-DO and test list with the most recent changes")
DECISIONS = [x for x in DECISIONS if x['id'] != 'animtest']
WAITING = [w for w in WAITING if w['what'] != 'The animation test']
DECIDED += [dict(when='2026-12-02', sys='classes', q='Our own animations: the bow-jump test', pick='No longer needed - the movesets come from BFCO and its moveset mods (your pick)', where='chat', done='The test (the first-person bow jump, slowed) taken out of your game (moved to Data\\_to_delete\\coa_bowjump_test).')]
U('an_pipe', st='done', t='Our own animation files: the test, retired', what='The first test of our own animation files (the first-person bow jump, written by us 1.6x slower) is out of your game (Dec 2): the movesets come from BFCO and its moveset mods now, your pick. Our reader and writer stay in the tools in case they are ever wanted.', how='', look='')
MOVESETS['about'] = 'Replaced (Dec 2, your pick: "I don\'t want us to create our own moves"): the movesets come from BFCO with the Elden Rim moveset collection and Mixed Scythe (our class scythe too), with SCAR. The plan below for our own keyed sets is kept only as the record of what was planned; nothing more is being made.'
MOVESETS['now'] = 'Nothing being made here: see Movesets from the best mods on the To-Do test list.'
U('pt_inventory', st='ready', since='bf13ab1', what='Your test: the inventory zoomed and blurred and paused the game. Skyrim Souls RE (menus don\'t pause the night) and Tween Menu Overhaul (the Tween menu without its camera move) are back on your PC. Whether the zoom and blur are gone with them is what this test tells; whatever is left, I fix next.', how='Mid-night with the dead coming: open the inventory, the Tween menu (the one with Skills, Magic, Map, Items), the magic menu and the map.', look='The dead still moving behind every menu; no zoom in and no blur - and if either is still there, which menu.')
LATEST = dict(build='bf13ab1', when='Dec 2, night', title='Ready for your playtest: saves fixed, the blessing, one QUIT, the altar by left stick, and the movement and moveset mods', changes=[
    'Saves no longer crash as they load; your Checkpoint and Dawn saves are repaired as copies ("(repaired)") in your Saves folder.',
    'A brew is the altar\'s blessing - no bottle, no drink.',
    'The pause menu\'s SYSTEM: one centred QUIT that asks main menu or desktop. The world map: only Skyrim\'s slab icon for the Tablet.',
    'The Echo Altar\'s menu moves with the left stick.',
    'The main menu buttons open what they say; the menu\'s embers are heard.',
    'Back: True Directional Movement (lock-on on the right stick), TK Dodge, Better Jumping, Animation Motion Revolution, Dynamic Animation Casting, Skyrim Souls RE, Tween Menu Overhaul.',
    'New: BFCO with the Elden Rim moveset collection and Mixed Scythe (our class scythe too), with SCAR, and SmoothCam. Nemesis run with BFCO in MCO\'s place.',
    'Out: our own bow-jump animation test.',
    'Still being built from your last test: the frame rate, sounds off their moment, our menus showing late, the Carian wand, real particle trails, waiting for the night, the trials\' look, light-source ideas, the full review.',
])

# (Dec 2, 22:47, his ask: "update the tablet lineup with my finalized workshop selections and mark the to-do decision for that as completed")
WAITING = [w for w in WAITING if w['what'] != 'The Tablet weapons as they are now']
DECIDED += [dict(when='2026-12-02', sys='tablet', q='The Tablet weapons as they are now - your final lineup', pick='Eleven roll: Gravebell, Frostmourn Rapier, Lanternwick, Wyrmspine, Eclipse (kept); Voice of the Mountain, Soulrender, Grasp of Apocrypha (Legendary, in your picked looks), Chaurus Fang, Mace of the Bound, Giant\'s Toe Club (added). The Sweetroll of the Damned and the Frostbite Egg Sac: No. Odds 60 / 30 / 10, the Storm roll.', where='doc', done='In the game in aef0c22: the Sweetroll and the Egg Sac out of the pool (kept as forms so old saves load). Completed.')]
F('tb_final', 'tablet', 'The Tablet lineup: your final picks', 'built', 'Your final workshop lineup (Dec 2): eleven weapons roll - Gravebell, Frostmourn Rapier, Lanternwick, Wyrmspine and Eclipse (kept), Voice of the Mountain, Soulrender and Grasp of Apocrypha (Legendary, in Mountain Wind, Soul Mist and your third look), Chaurus Fang, Mace of the Bound and Giant\'s Toe Club. The Sweetroll of the Damned and the Frostbite Egg Sac are out of the roll (your No). Rare 60%, Epic 30%, Legendary 10%, rolled as the Storm. In the game since 78d4d78 (installed Dec 2, 23:55).',
  how='Roll the Tablet ten or more times (the Tester\'s Kit can give essence).', look='Only those eleven ever come up, Legendary rarely; never the Sweetroll or the Egg Sac.', note='"update the tablet lineup with my finalized workshop selections"', since='aef0c22')
SYSTEMS_CHECKED = 'aef0c22'   # (the only change since bf13ab1: the Tablet's pool)
U('tb_lineup', st='done', what='Done: your final lineup is "The Tablet lineup: your final picks" (Dec 2).', how='', look='')

# ---- Dec 2, night: his playtest of bf13ab1 (11 clips, the log, his marks) - fixed in 78d4d78; the rest asked about and being built
NB25 = '78d4d78'
SYSTEMS_CHECKED = NB25
F('ui_itemsctl', 'hud', 'Our Inventory and Magic on a controller', 'built', 'Your clips: on a controller Skyrim\'s (SkyUI\'s) inventory and magic lists showed, ours only after the mouse moved - "my UI is fighting Skyrim\'s UI". With no cursor up, the frame was given up before ours were drawn. They are drawn on their own now, keys or pad. In the game in 78d4d78.',
  how='On the controller: Tab ring > ITEMS, then MAGIC; then the same with the keyboard.', look='Our INVENTORY / MAGIC lists and card at once, Skyrim\'s never showing first.', note='"it still looks like my UI is fightning skyrims UI"', since=NB25)
F('ui_mcmdirect', 'hud', 'Mod Configuration straight to our settings', 'built', 'Your pick: Mod Configuration used to hand you Skyrim\'s whole journal (Quests, General Stats, Settings, Controls, Help). Now its pages stay hidden, SkyUI\'s settings page opens straight away with ours on it, and backing out of it brings our menu back. In the game in 78d4d78.',
  how='Esc > SYSTEM > MOD CONFIGURATION; pick The Curse of Alduin, change something, back out with B / Esc twice.', look='Only SkyUI\'s settings page, then our SYSTEM page again - never Skyrim\'s journal.', note='your Mod Configuration test (failed: the clip)', since=NB25)
F('ui_tabsigns', 'hud', 'The Tab ring\'s animated signs', 'built', 'From your log: the four animated signs (Skills, Magic, Items, Map) never loaded - a mistake in their file paths - so the plain stand-ins were drawn. Fixed in 78d4d78.',
  how='Open the Tab ring.', look='Each medallion\'s sign moving: the bars rising, the arcane circle turning, the pack swaying, the map\'s route drawing.', since=NB25)
F('mv_noslide', 'movement', 'The slide removed', 'built', 'Your pick (Dec 2): "remove our sliding animation, it looks broken" - removed completely: crouching in a sprint just crouches, no slide pose or sounds, no landing into a slide, no slide-jump. Its Mod Configuration switch is gone. In the game in 78d4d78.',
  how='Sprint and crouch; jump and crouch as you land.', look='Skyrim\'s own crouch; no slide.', note='"I need you to remove our sliding animation also it looks broken"', since=NB25)
F('pt_nobody', 'nights', 'The night stuck: the dead without bodies', 'building', 'Your test (23:06): the night kept raising the dead 2,000-4,000 away, Skyrim never gave them bodies, so none reached you and they were replaced again and again until you skipped the night. Before it, some stood still far off, "in combat" with you but not walking. Being found (with the full review): what stops Skyrim loading their bodies mid-night, and the night never spinning on it.', note='"it got stuck and enemies werent spawning anymore mid night"', since=NB25)
F('cc_stance', 'loading', 'The creator: no fighting stance', 'building', 'Your test: as the creator first opens you stand with your fists up until you change race.', note='your Character creator test (failed)', since=NB25)
F('ss_purple', 'armour', 'The Spellsword set\'s purple patches', 'building', 'Your clips: in third person the Spellsword set wears heavy purple-black patches - not your pick (your answer). Being found and fixed.', note='"No, that\'s wrong"', since=NB25)
F('ss_newset', 'armour', 'A new Spellsword armour set', 'building', 'Your ask: the trousers (another author\'s robe) cut through the body. Four full sets to choose from in the workshop, from light leather-and-steel to battlemage plate, built from Skyrim\'s own armour only (they fit every body and can go on Nexus), each shown on a real player model.', note='"the spellsword pants are cutting through the player model can we give spellsword a new armor set for me to choose from?"', since=NB25)
F('ui_ownscreens', 'hud', 'Skills and Map in our style', 'building', 'Your pick: the Skills and the Map designed in the workshop\'s In-game UI tab first, then built. (The Inventory and Magic are ours already - see "Our Inventory and Magic on a controller".)', note='"Yes, design them in the workshop first"', since=NB25)
U('mv_slide', st='done', what='Removed (Dec 2, your pick): see "The slide removed".', how='', look='')
U('mv_bo3', st='done', t='Our own BO3 movement (the slide removed)', what='The slide, landing into it and the slide-jump are removed (Dec 2, your pick). Sprinting any way (first person) stays; the dodge, lock-on and camera are the movement mods\'.', how='', look='')
U('pt_fps', what='Your test: a flat 58-59 the whole session, menus and play, on the laptop\'s own screen (2560x1600, 240 Hz, plugged in). Ours costs about 0.3 ms a frame; our cap is 165 and VSync is off, and Community Shaders\' own limiter is off - a flat 59 that never moves is a 60 cap from outside the game. To check: the NVIDIA App > Graphics > Global settings > Max Frame Rate (off), the laptop maker\'s app (performance / turbo mode, not silent / eco), and Windows > Display > the laptop screen at 240 Hz.')
U('cc_modes', what='Your test: LT / RT step only between the sliders and the camera - that part passed; the fighting stance at first open is its own fix ("The creator: no fighting stance").')
U('st_mcm', what='Your test: Mod Configuration showed Skyrim\'s journal (the clip) - now straight to our settings ("Mod Configuration straight to our settings", built in 78d4d78). Inside: The Curse of Alduin > Effects > Limbs Full; Blood on.')
DECIDED += [
    dict(when='2026-12-02', sys='movement', q='The slide', pick='Removed completely', where='chat', done='In 78d4d78.'),
    dict(when='2026-12-02', sys='hud', q='Mod Configuration', pick='Straight to our settings; back returns to our menu', where='chat', done='In 78d4d78.'),
    dict(when='2026-12-02', sys='hud', q='Map, Inventory, Magic, Skills in our style', pick='Design them in the workshop first', where='chat', done='Inventory and Magic were ours already (hidden on a controller - fixed); Skills and Map to the In-game UI tab.'),
    dict(when='2026-12-02', sys='armour', q='A new Spellsword set', pick='Four styles, from Skyrim\'s own armour only', where='chat', done='Being made for the Weapons tab.'),
]
LATEST = dict(build=NB25, when='Dec 2, late night', title='From your night test: our menus on a controller, Mod Configuration straight to ours, the slide out', changes=[
    'Our Inventory and Magic now show on a controller at once (Skyrim\'s showed until you moved the mouse).',
    'Mod Configuration opens straight to our settings; backing out returns to our menu.',
    'The Tab ring\'s animated signs load (a path mistake kept them plain).',
    'The slide is removed completely.',
    'On your PC now (installed 23:55), with the Tablet lineup to your final picks (the Sweetroll and the Egg Sac out of the roll).',
    'Being built: the night that got stuck (the dead without bodies), the creator\'s fighting stance, the Spellsword\'s purple patches, four new Spellsword sets, Skills and Map designs, and everything still open from earlier today.',
])

# (Dec 2, 23:55) 78d4d78 installed (with aef0c22's Tablet lineup)
INSTALLED['sha'] = NB25
INSTALLED['date'] = '2026-12-02'
INSTALLED['label'] = 'Our Inventory and Magic on a controller, Mod Configuration straight to ours, the Tab ring\'s signs, the slide removed, the Tablet lineup to your final picks; with everything since 418fdf7'
INSTALLED['extra'] = 'Only the game\'s DLL and the Mod Configuration page changed.'
INSTALLS[NB25] = '2026-12-02 23:55'
for _i in ('ui_itemsctl', 'ui_mcmdirect', 'ui_tabsigns', 'mv_noslide', 'tb_final'):
    U(_i, st='ready')

# ------------------------------------------------------------------------------------------------ (Dec 3, after midnight) his ask: "finish all
# the being built tasks so they aren't lingering on the workshop and in general" - and "previews for what the crosshair could look like"
NB26 = '785f91f'   # (with 6220179: the stuck night guarded, the wait-for-night loop, the creator's stance, the menus' flash, the wand)
SYSTEMS_CHECKED = NB26
U('pt_nobody', st='built', t='The night stuck: the dead without bodies', what='From your log: at 23:06 Skyrim stopped giving new bodies to anyone (the dead, and the Wyrmspine Pike you had just taken), and the night kept replacing the bodiless with more that never loaded. Before it, the dead raised 2,000-3,000 away stood still in combat with you. Now: they rise at the spawn points nearest you first (within 1,800 when there are any); a stall like that is watched for - three of the dead bodiless for 6 s - and while it lasts nothing is raised, replaced or set down (each made it worse), the log says what Skyrim was doing, and the night goes on the moment bodies come. If none come for 45 s the bodiless crumble and the wave counts; a second stall in one night brings dawn, and the night counts. In the game in 6220179.',
  how='Play a full night in Riverwood with the Tester\'s Kit as you did.', look='The dead coming from the near spawn points and reaching you; no endless "fell behind" replacing. If it ever stalls, the night carries on or dawn comes - never stuck.', since=NB26)
U('pt_waitnight', st='built', what='The likely cause: right after a wait the clock could slip a moment back over dusk, which ended the countdown (a dawn) and began it again the next frame - its sound with it, over and over. And Skyrim can keep calling you "in mid-air" after a wait, which held every spawn. Now a slip back over dusk during the countdown is set on dusk again, and "mid-air" for more than four seconds with the ground under your feet no longer holds the night; if nothing rises for 15 s the log says why. In the game in 6220179.',
  how='Wait until night at the rest screen, then stand still.', look='The countdown runs once, its sound once, and the dead come.', since=NB26)
U('cc_stance', st='built', what='As the creator opens your hands are lowered and you are set back to standing - again a moment later, once the menu\'s camera is up. In the game in 6220179.', how='Start a new game and open the creator.', look='Standing relaxed from the first moment, before you change race.', since=NB26)
U('pt_uiflash', st='built', what='Skyrim\'s Tab ring, Inventory, Magic and Esc journal are now hidden whole the moment Skyrim opens them, before their first frame is drawn; ours shows each again only once its own parts are out of sight (and if ours can\'t read the menu, Skyrim\'s is shown rather than nothing). In the game in 6220179.',
  how='Open the Tab ring, Inventory, Magic and Esc quickly, many times, on the pad and the keyboard.', look='Never a frame of Skyrim\'s menu before ours.', since=NB26)
U('pt_wand', st='built', t='The Carian Wand: hold to fire, no solid blue, the tip\'s light', what='Holding attack fires a bolt every 0.5 s again at every tier (a tap fires one; the Arcane Ray hold is retired). The solid blue at Base was Skyrim\'s default enchantment glow (the wand\'s cast had no shader of its own) - it wears one that draws nothing now. The tip\'s light is placed by measuring the wand you hold. In the game in 6220179. Which spell each tier fires is your pick: Weapons > Carian Wand spells.',
  how='Destruction, the wand at Base: hold attack, then tap.', look='No blue over the wand; the light at its very tip; a bolt every half second while held.', since=NB26)
U('ss_purple', st='ready', what='Found: the purple-black was the trousers\' missing normal maps - they came from the Black Mage Armor mod you took out. The two maps are back in your game (Data\\textures\\BlackMage, from the copy in un_tmp). Your new set (Weapons > Armour looks > Spellsword) replaces the trousers anyway.', how='Spellsword set, third person.', look='No purple-black patches.', since=NB26)
F('tb_glow', 'tablet', 'The Tablet reel\'s rarity glow; the Mace of the Bound\'s mark', 'built', 'From your log ("record F28 missing"): the reel\'s rarity glow and two violet marks (the Mace of the Bound\'s brand, one other) looked their shaders up the wrong way and never showed. Fixed in 6220179 and 785f91f.', how='Roll the Tablet; hit the dead with the Mace of the Bound.', look='The reel\'s weapon glowing in its rarity colour; a violet mark on the struck.', since=NB26)
U('ss_newset', st='idea', what='Four of Skyrim\'s own sets on you, read from your game: Elven, Glass, Stalhrim (light) and Nordic Carved. Pick one in Weapons > Armour looks > Spellsword; it\'s built after you pick.', since=NB26)
U('ui_ownscreens', st='idea', what='Designed: In-game UI > Skyrim\'s menus - Skills A (the stars kept) / B (our own page) and Map A (its frame ours) / B (with the cities). Pick one of each; built after you pick.', since=NB26)
U('pt_trialsfx', st='idea', what='Designed: Weapons > Trials remade - each of the four trials\' steps as they\'d play, and three looks for each on the real Echo Altar. Pick a look for each (and change any step); built after you pick.', since=NB26)
U('pt_light', st='idea', what='Three more on you in 3D (Weapons > Light source, at the bottom): Ember Halo, Kynareth\'s Motes and Ashen Wake, beside the Dragonborn Cloak as it is. Pick one or keep the Cloak.', since=NB26)
F('ui_crosshair', 'hud', 'A crosshair to choose', 'idea', 'Your ask (Dec 3): previews of what a crosshair could look like. Eight at true size over your own frames in In-game UI > During a night (the last eight): none (today), ember dot, four ticks, broken ring, dragon\'s eye, chevron, opening ticks, rune sigil. Built after you pick.', note='"can you also give me previews for what the crosshair could look like?"', since=NB26)
U('pt_sounds', st='idea', what='Checked: all 948 of the mod\'s sound files are in your game, so none is missing outright. Which ones were silent or early/late is the part I need from you: name the moment (or the clip and its time) and each is fixed on its own.', since=NB26)
U('cb_jump', st='ready', what='The probe is in your game: any of the dead that moves more than 45 units right after your hit is written to the log, with why.', how='When you see one twitch or jump, carry on playing and tell me roughly when.', look='Nothing to see: the log does the work.')
U('kb_dead', st='ready', what='The probe is in your game: the first 40 keys you press in play are written to the log.', how='Next time the keyboard stops with the controller connected, press a few keys and tell me roughly when.', look='Nothing to see: the log does the work.')
U('pt_fps', st='ready', how='Check the NVIDIA App (Graphics > Global settings > Max Frame Rate off), your laptop maker\'s app (performance mode) and Windows (Display > Advanced display at 240 Hz), then play.', look='Over 60 in play; 120 in menus.')
U('pt_review', what='First pass done (Dec 3): the stuck night\'s log read line by line (above); every one of the mod\'s models checked for textures your game lacks - only the Spellsword trousers\' normal maps (fixed) and four old wonder models nothing shows any more (Frostbinder, Wolf Crown, Barrowhorn, Fang: to be removed); every sound file checked (all 948 there); every lookup of our own records checked for the wrong kind - three effect shaders that never showed (fixed). Still to go: every system against the Systems tab, (Minemiz Archery\'s files, another author\'s, are out of the repository now; they stay in your game from his own mod).', since=NB26)
WAITING = [
    dict(tab='ui', sub='screens', where='In-game UI > Every screen > During a night (the last eight)', what='Pick a crosshair', about='Eight at true size over your own frames: none (today), ember dot, four ticks, broken ring, dragon\'s eye, chevron, opening ticks, rune sigil.'),
    dict(tab='weapons', sub='armour', where='Weapons > Armour looks > Spellsword', what='Pick the Spellsword\'s new set', about='Elven, Glass, Stalhrim (light) or Nordic Carved - Skyrim\'s own, on you, read from your game.'),
    dict(tab='ui', sub='screens', where='In-game UI > Every screen > Skyrim\'s menus (the last four)', what='Pick the Skills and the Map', about='Skills: the stars kept, or our own page. Map: its frame ours, or with the cities.'),
    dict(tab='weapons', sub='trials', where='Weapons > Trials remade', what='Pick a look for each trial', about='The four trials\' steps, and three looks each on the real Echo Altar.'),
    dict(tab='weapons', sub='wand', where='Weapons > Carian Wand spells', what='Pick the wand\'s spell at each tier', about='Eight at Base, I, II, III and Legendary.'),
    dict(tab='weapons', sub='light', where='Weapons > Light source (bottom)', what='Three more lights on you', about='Ember Halo, Kynareth\'s Motes, Ashen Wake - or keep the Cloak.'),
] + [w for w in WAITING if w.get('what') not in ('Pick a crosshair',)]
DECIDED += [
    dict(when='2026-12-03', sys='hud', q='Finish everything being built', pick='Fixed what could be fixed; the rest made ready for your picks', where='chat', done='The stuck night, the wait-for-night loop, the creator, the menus\' flash, the wand, the purple patches and the Tablet\'s glows fixed (6220179, 785f91f); the Spellsword sets, Skills and Map, the trials, three more lights, the wand\'s spells and a crosshair to pick in the workshop. Still building: the particle trails and the rest of the review.'),
]
LATEST = dict(build=NB26, when='Dec 3, after midnight', title='Everything being built: fixed, or ready for your pick - and a crosshair to choose', changes=[
    'The stuck night: the dead rise near you first; if Skyrim stops giving bodies, nothing is replaced in a loop and the night carries on (or dawn comes and it counts).',
    'Waiting for night: the countdown can\'t restart itself, and a body Skyrim wrongly calls mid-air no longer holds the dead.',
    'The creator opens with you standing relaxed; Skyrim\'s menus never flash before ours.',
    'The Carian Wand: hold fires every half second again; no solid blue at Base; the light at its tip.',
    'The Spellsword\'s purple patches: two missing textures put back on your PC.',
    'The Tablet reel\'s rarity glow and the Mace of the Bound\'s mark show (they never did).',
    'To pick: a crosshair, the Spellsword\'s new set, Skills and Map, the trials\' look, the wand\'s spells, three more lights.',
    'Still building: the particle trails, and the rest of the full review.',
])

# (Dec 3, 00:30) his word: "start with the items still not finished" - the trails begun
NB27 = '1f944f7'
SYSTEMS_CHECKED = NB27
F('wfx_trails', 'classes', 'Weapon trails: particles left behind the swing', 'built', 'The first part of your trails ask: the Summoner\'s quarterstaff and the Alchemist\'s scythe (Tier I up) now shed small particles born on the weapon itself, in the world - they stay where they were born as the weapon moves on, so a swing leaves a sharp streak behind it, bright fading to nothing in a third of a second, denser each tier. Its look on the weapon is unchanged. In the game in 1f944f7.',
  how='Summoner or Alchemist, class weapon at Tier I or higher: swing fast, in first and third person.', look='A crisp streak of the look\'s colour trailing each swing, gone a moment after - no glow over the blade itself.', since=NB27)
U('pt_trails', what='Begun (Dec 3): the Summoner\'s quarterstaff and the Alchemist\'s scythe leave particle trails ("Weapon trails", built). Next: the Spellbound Rapier, the wand, the Dragon Slayer and the Tablet\'s Legendary weapons, then the armour auras - motes shed off the set that lag behind you as you move.', since=NB27)
LATEST['changes'].insert(-1, 'Trails begun: the Summoner\'s quarterstaff and the Alchemist\'s scythe leave a sharp streak of particles behind each swing (1f944f7).')

# (Dec 3, 00:45) "keep going through everything else that needs to be built"
NB28 = 'dacdfff'
SYSTEMS_CHECKED = NB28
U('wfx_trails', t='Trails: the weapons\' and the armour aura\'s', what='Your trails ask: the Summoner\'s quarterstaff and the Alchemist\'s scythe (Tier I up) shed particles born on the weapon in the world, so a swing leaves a sharp streak behind it (1f944f7); the Carian Wand does the same from Tier I (dacdfff); and with any class\'s armour aura from Tier I, small motes shed off you stay where they were born and drift up, so they stream behind you as you move, jump or turn - in third person only, so they never cloud your first-person view (dacdfff). The looks on the weapons and the aura\'s art are unchanged.',
  how='Each class at Tier I or higher, third person: swing, run, jump, turn quickly.', look='A crisp streak behind each swing; motes trailing behind you as you move and settling round you when you stop.', since=NB28)
U('pt_trails', st='built', what='Built as "Trails: the weapons\' and the armour aura\'s". Not on the Spellbound Rapier or the Dragon Slayer (their looks were taken off at your notes - "the static red effect", "only the engravings") nor the Tablet\'s weapons: say if you want trails on them too.', since=NB28)
U('pt_review', what='Second pass (Dec 3): six old models nothing uses any more (the old Frostbinder, Wolf Crown, Barrowhorn, Fang and Gravecaller wonders) moved to Data\\_to_delete\\coa_old_wonder_models on your PC - the only models with textures missing. Your logs\' warnings read: when you closed the game at 23:08 its main thread had been frozen 12 s inside HDT-SMP (the physics for hair and capes), and the night\'s bodies had stopped loading 2 minutes before - the same loader; HDT-SMP is the first suspect for the stuck night, watched by the new stall log. Earlier: the first pass (three effect shaders that never showed, fixed; the trousers\' textures; all 948 sounds there; Minemiz Archery out of the repository). Still to go: every system against the Systems tab.', since=NB28)
LATEST['changes'][-1] = 'Still to do: the last part of the full review (every system against the Systems tab), and your picks.'
LATEST['changes'][-2] = 'Trails: the Summoner\'s quarterstaff, the Alchemist\'s scythe and the Carian Wand leave a sharp streak of particles behind each swing; with your armour\'s aura, motes trail behind you as you move (third person).'

# (Dec 3, 01:10) dacdfff installed - everything since 78d4d78
INSTALLED['sha'] = NB28
INSTALLED['date'] = '2026-12-03'
INSTALLED['label'] = 'The stuck night guarded, the wait-for-night loop, the creator standing, no flash of Skyrim\'s menus, the wand held to fire with no solid blue, the Tablet\'s glows, trails on the weapons and the armour aura'
INSTALLED['extra'] = 'Only the game\'s DLL and the plugin changed (the old ones in Data\\_to_delete\\before_dacdfff). The Spellsword trousers\' two textures put back in Data\\textures\\BlackMage; six unused old wonder models moved to Data\\_to_delete\\coa_old_wonder_models.'
INSTALLS[NB28] = '2026-12-03 01:10'
for _i in ('pt_nobody', 'pt_waitnight', 'cc_stance', 'pt_uiflash', 'pt_wand', 'tb_glow', 'wfx_trails'):
    U(_i, st='ready')
U('pt_trails', st='done')   # (its test is "Trails: the weapons\' and the armour aura\'s")
LATEST['changes'] = [c.replace(' (1f944f7)', '') for c in LATEST['changes']] + ['On your PC now (installed 01:10).']

# (Dec 3, 09:10) "Finish the still open builds"
NB29 = '8ae51ed'
SYSTEMS_CHECKED = NB29
U('wfx_trails', what='Your trails ask, every weapon now: the Summoner\'s quarterstaff, the Alchemist\'s scythe, the Spellbound Rapier with an element in your other hand and the Carian Wand (Tier I up) shed particles born on the weapon in the world, so a swing leaves a sharp streak behind it; the Dragon Slayer\'s saber (Tier I up) and the Tablet\'s weapons leave a gold one (8ae51ed); and with any class\'s armour aura from Tier I, small motes shed off you stream behind as you move, jump or turn - third person only. The looks themselves are unchanged (the bare Spellbound Rapier still wears nothing, as you asked).',
  how='Each class at Tier I or higher, and a Tablet weapon: swing fast in first and third person; run, jump and turn in third person.', look='A crisp streak behind each swing (gold on the Slayer\'s saber and the Tablet\'s weapons); motes trailing behind you as you move.', since=NB29, st='built')
U('cw_moves6', look='The card names the move the game plays at that tier (Summoner: Radiant Strike, Pillar of Dawn, Ancestor\'s Guard; Battle-mage: Glintstone Bolt, then holding fires a bolt every half second - the Arcane Ray is retired at your Dec 2 ask; Alchemist: Reaping Arc, Shadowfire Eruption, Philosopher\'s Edge; Spellsword: Spellthrust, Spell Pillar, Elemental Wake). The Battle-mage\'s card names the Elder Wand.')
U('pt_review', st='done', what='Done (Dec 3), in three passes. 1) Your stuck night\'s log read line by line: bodies stopped loading for everything at 23:06 - guarded now. 2) Every one of the mod\'s models checked for textures your game lacks (the Spellsword trousers\' two, put back; six old unused models, moved aside); all 948 sound files there; every lookup of our own records checked for the wrong kind (three effect shaders that never showed, fixed); Minemiz Archery\'s files out of the repository. 3) Every setting in Mod Configuration checked against the game\'s code (all read; the old slide switch is still read but does nothing), and every entry here that names something since taken out checked against what the game does now (the Battle-mage\'s card text, the wand, the slide - corrected). The one lead left open: when you closed the game at 23:08 it had been frozen 12 s inside HDT-SMP (hair and cape physics) - the first suspect for the bodies that stopped loading; the new stall log names it if it happens again.', since=NB29)

# (Dec 3, 09:35) 8ae51ed installed
INSTALLED['sha'] = NB29
INSTALLED['date'] = '2026-12-03'
INSTALLED['label'] = 'Trails on every weapon (gold on the Dragon Slayer\'s saber and the Tablet\'s weapons) and the armour aura; the stuck night guarded, the wait-for-night loop, the creator standing, no flash of Skyrim\'s menus, the wand, the Tablet\'s glows'
INSTALLED['extra'] = 'Only the game\'s DLL changed (the old one in Data\\_to_delete\\before_8ae51ed).'
INSTALLS[NB29] = '2026-12-03 09:35'
U('wfx_trails', st='ready')
LATEST = dict(build=NB29, when='Dec 3, morning', title='Every build finished: trails on every weapon, the review done', changes=[
    'Trails on every weapon: the Summoner\'s quarterstaff, the Alchemist\'s scythe, the Spellbound Rapier with an element, the Carian Wand - and, in gold, the Dragon Slayer\'s saber and the Tablet\'s weapons; motes trailing behind you with your armour\'s aura (third person).',
    'The full review done: the last pass checked every Mod Configuration setting against the game and every entry here against what the game does now.',
    'Still from last night, to test: the stuck night guarded, the wait-for-night loop, the creator standing, no flash of Skyrim\'s menus, the wand held to fire, the Tablet\'s glows.',
    'Waiting for your picks: a crosshair, the Spellsword\'s set, Skills and Map, the trials, the wand\'s spells, three more lights.',
    'On your PC now (installed 09:35).',
])

# (Dec 3, 10:25) his note: "you also forgot to add the optional echo alter trials for more cursed essence ... I need to see previews of
# the optional trials so I can make sure they look right"
U('pz_bo3', what='Your picks and answers: ten optional puzzles, 10,000 Cursed Essence each, once a game, each waking near a found city\'s Echo Altar with its steps in the tracker. Now previewed (Dec 3) at the bottom of Weapons > Trials remade: each drawn round the real Echo Altar playing through its steps - the soul chests, the Gildergreen\'s sap, the ravens, Ysgramor\'s flame, the pylons and lifts, the skulls, the graves, the lily pads, the candles and the crystals. Mark each right or say what to change.')
WAITING.insert(0, dict(tab='weapons', sub='trials', where='Weapons > Trials remade (bottom)', what='Check the ten optional trials', about='Your Nov 29 picks, 10,000 Cursed Essence each, drawn round the Echo Altar playing through: mark each right or say what to change.'))

# (Dec 3, 10:55) his note: "update the carian wand previews and spells to what I've selected on the carian wand spells tab"; "remove the
# bonus quests for now but make the echo alter trials give 1k cursed essence when completed"
NB30 = '9e17257'
SYSTEMS_CHECKED = NB30
CLASS_MOVES['destruction'] = dict(el='arcane', why='The Battle-mage is the caster: hold attack and the Carian Wand looses a spell every half second - each tier its own, your picks (Dec 3). A tap fires one.', moves=[
    ('t0', 'Base: Glintstone Bolt', [('glint', 'Glintstone Bolt', 'A small glintstone bolt that bends a little toward the nearest of the dead - one at Base, a pair from Tier I.', [A('cast', .2), BOLT(.25, 't0', .4, True, SMALL()), R(.66, 't0'), A('cast', .75), BOLT(.8, 't4', .4, True, SMALL()), R(1.2, 't4'), A('cast', 1.3), BOLT(1.35, 't2', .45, True, SMALL()), R(1.8, 't2', 'die')])]),
    ('t1', 'Tier I: Frost Lance', [('lance', 'Frost Lance', 'A lance of ice flown straight from the tip: it strikes the first of the dead and goes on through to the next.', [A('cast', .2), BOLT(.25, 't0', .22, False, SMALL(size=.5), size=.7, el='frost'), R(.47, 't0', 'elem'), BOLT(.5, 't1', .22, False, SMALL(size=.5), 't0', .6, el='frost'), R(.72, 't1', 'elem'), A('cast', .75), BOLT(.8, 't4', .22, False, SMALL(size=.5), size=.7, el='frost'), R(1.02, 't4', 'die')])]),
    ('t2', 'Tier II: Comet', [('comet', 'Comet', 'A slow, heavy star of magicka that bursts on the first of the dead it meets, throwing back all near it.', [A('cast', .2), BOLT(.25, 't0', .75, False, SMALL('burst', 'big', 1.0), size=1.6), R(1.0, 'near:220@t0', 'stagger'), R(1.05, 't0', 'die'), A('cast', 1.2), BOLT(1.25, 't4', .75, False, SMALL('burst', 'big', 1.0), size=1.6), R(2.0, 't4', 'die')])]),
    ('t3', 'Tier III: Azur\'s Comet', [('azur', 'Azur\'s Comet', 'A brighter, faster comet that bursts on the first of the dead and pierces on to burst again beyond it.', [A('cast', .2), BOLT(.25, 't0', .4, False, SMALL('burst', 'big', .9), size=1.4), R(.65, 'near:160@t0', 'stagger'), R(.68, 't0', 'die'), BOLT(.7, 't1', .35, False, SMALL('burst', 'big', .9), 't0', 1.4), R(1.05, 't1', 'die')])]),
    ('t4', 'Legendary: Carian Greatsword', [('greatsword', 'Carian Greatsword', 'A great sword of blue light swung where you aim: everything in a wide arc in front is cut and thrown back.', [A('swing', .2), FX(.32, 'ground', 'wave', 'front', 1.3), R(.4, 'near:380@front', 'stagger'), R(.45, 't0', 'die'), R(.5, 't4', 'die'), A('swing', 1.0), FX(1.12, 'ground', 'wave', 'front', 1.3), R(1.2, 't2', 'die')])]),
])
U('pt_wand', st='built', what='Holding attack looses your picked spell every half second (a tap, one): Base the Glintstone Bolt, Tier I the Frost Lance (through the first to the next), Tier II the Comet (slow, bursts and throws back), Tier III Azur\'s Comet (faster, bursts and pierces on), Legendary the Carian Greatsword (a sweep of blue light in front). No solid blue at Base; the tip\'s light at the tip; the look\'s trail from Tier I. In the game in 9e17257.',
  how='Destruction: hold attack with the wand at each tier (the Tester\'s Kit sets the tier).', look='Each tier its own spell, one every half second while held.', since=NB30)
U('pz_bo3', st='idea', what='Off for now (your note, Dec 3: "remove the bonus quests for now"): nothing wakes, nothing stands round the altars, nothing in the tracker; any pieces an older build laid are taken away. All ten are kept whole in the code, with their previews at the bottom of Weapons > Trials remade, to turn back on. In the game in 9e17257.', since=NB30)
F('al_trialpay', 'altars', 'Each Echo Altar trial pays 1,000 Cursed Essence', 'built', 'Your note (Dec 3): "make the echo alter trials give 1k cursed essence when completed" - each of a city\'s four trials pays 1,000 Cursed Essence as it\'s completed (before: 500, 1,000, 1,500, 2,000 as they went). In the game in 9e17257.', how='Complete a trial at an Echo Altar.', look='Your Cursed Essence goes up by 1,000 with the COMPLETE banner.', note='"make the echo alter trials give 1k cursed essence when completed"', since=NB30)
WAITING = [w for w in WAITING if w.get('what') not in ('Check the ten optional trials', 'Pick the wand\'s spell at each tier')]
DECIDED += [
    dict(when='2026-12-03', sys='altars', q='The ten optional city puzzles', pick='Off for now', where='chat', done='Turned off in 9e17257, kept whole to turn back on.'),
    dict(when='2026-12-03', sys='altars', q='What an Echo Altar trial pays', pick='1,000 Cursed Essence each', where='chat', done='Built in 9e17257.'),
    dict(when='2026-12-03', sys='classes', q='The Carian Wand\'s spell at each tier', pick='Glintstone Bolt, Frost Lance, Comet, Azur\'s Comet, Carian Greatsword', where='doc', done='Built in 9e17257; the Battle-mage\'s moves in the workshop show them.'),
]
LATEST = dict(build=NB30, when='Dec 3, late morning', title='The wand\'s spells, the trials\' pay, the bonus puzzles off', changes=[
    'The Carian Wand: held, each tier looses your pick every half second - Glintstone Bolt, Frost Lance, Comet, Azur\'s Comet, Carian Greatsword.',
    'Each Echo Altar trial pays 1,000 Cursed Essence when completed.',
    'The ten optional city puzzles are off for now (kept whole, to turn back on).',
    'The Battle-mage\'s moves in the workshop show the wand\'s new spells.',
])

# (Dec 3, 11:00) his answer: "Yes, build them all" - the crosshair, the Elven set, the trial looks, Skills A and Map B; his note (11:22):
# "Keep the 3D map as it looks now ... I like the paper map high quality look"
NB31 = '69e6fdd'
SYSTEMS_CHECKED = NB31
U('ui_crosshair', st='ready', what='Your pick, the ember dot: a small dot of ember gold with a dark edge in the middle of the screen, hidden in menus and while looting. In the game in d35d5af.',
  how='Play with a weapon or spell out.', look='A small ember-gold dot, dark-edged, dead centre.', since='d35d5af')
U('ss_newset', st='ready', t='The Spellsword\'s set: Skyrim\'s Elven armour', what='Your pick: Skyrim\'s Elven cuirass, gauntlets and boots, fitted to your body (3BA, HIMBO) with its weights, in the Spellsword\'s dark blue at each tier (worn at Base, deepening blue from Tier I, its trims in the class\'s metal from Tier II, glowing at Tier III). The cuirass covers the body and legs, so the Draugr armour, the Black Mage trousers and greaves and their own slots are gone; in first person through Skyrim\'s own Elven sleeves; Skyrim\'s Elven models on the ground. In the game in 7a11940.',
  how='Spellsword: put the set on at each tier (the Tester\'s Kit sets the tier); look in first and third person, as a man and a woman.', look='The Elven set in dark blue, your body whole under it, nothing cutting through.', since='7a11940')
U('ss_purple', st='done', what='The trousers whose textures went missing are gone with the Elven set (7a11940).')
U('pt_trialsfx', st='ready', t='The trials\' looks: your picks', what='Slay the Undead, the Whisper and Hold the Light (your picks: Ember ring, The same ring, Closing ring): the altar\'s ring now carries the carved runes across the whole circle as the preview shows them - a bright rim, a band of turning segments, a ring of dragon script, six spokes round the stone and the light pooled inside - turning slowly (faster as Hold the Light closes), over the 48 arcs that still light round as the trial fills. The Priest\'s Seals (your pick: Floating rune seal): a disc of dragon script standing upright and turning over cracked violet-lit ground, chained to it at three points. In the game in 08bdbb7.',
  how='Take each trial at an Echo Altar at night (the Tester\'s Kit can start each).', look='The carved ring plainly on the ground round the altar (or the Whisper\'s place), turning; the seals upright, chained, violet.', since='08bdbb7')
U('al_rings', st='ready', what='The ring was a thin band and read as invisible; it now carries the full carved rune disc across the circle (08bdbb7).', how='Any ring trial at night.', look='The ring of runes plain on the ground.', since='08bdbb7')
U('al_souls', st='ready', what='Its ring is the carved rune disc now (08bdbb7); the souls still fly to the stone as white fire, one chime at a time.', how='Lay the Restless to Rest at night.', look='The ring seen from far off; souls streaming into the stone.', since='08bdbb7')
U('al_seals', st='ready', what='Each seal is the floating rune seal (08bdbb7). While its guard lives a blow rings it and throws you back a step; once he falls, three blows - a crack at the first two - and the third shatters it (before: one blow).', how='Break the Priest\'s Seals at night.', look='The seal upright, turning, chained; it rings and rebuffs you while guarded, cracks twice and shatters.', since='08bdbb7')
U('ui_ownscreens', st='ready', t='Skills A and Map B', what='Skills (your pick A, Skyrim\'s own stars kept - your answer): Skyrim\'s sky and constellations as they are; its ring of skill names, perk card and bottom bar hidden (a level-up keeps its bar); ours instead - the skill with your level and perks to spend at the top, seven carved skill tablets along the bottom (the chosen one in the middle) with their levels and ember bars, and the perk you point at in a card at the right in Skyrim\'s own words. Map (your pick B; your note: the paper map stays exactly as it looks): over it, where you are and when the next night falls, a carved compass rose, every found Echo Altar marked (freed gold - your answer - cursed red), your quest\'s ember mark, a legend, and the ten cities at the left - pick a freed one to fast travel to its Echo Altar (your answer: as Skyrim\'s fast travel, not at night, in a fight or with enemies near). In the game in d32f9ab.',
  how='Open Skills, go into a few skills and point at perks; open the Map, read the cities, pick a freed one by day.', look='Skills: Skyrim\'s stars with our top, tablets and card, nothing of Skyrim\'s words over them. Map: the paper map, our parts round it, the cities at the left; travel by day only.', since='d32f9ab')
U('pt_light', st='done', what='Your pick (Dec 3): keep the Dragonborn Cloak as it is.')
U('pz_bo3', what='Off for now (your note, Dec 3: "remove the bonus quests for now"): nothing wakes, nothing stands round the altars, nothing in the tracker. All ten are kept whole in the code, with their previews at the bottom of Weapons > Trials remade, to turn back on. Your notes on them are kept for then: new quests for Markarth, Riften, Windhelm, Morthal, Dawnstar and Winterhold; Riverwood\'s chests translucent, opening as they fill and bursting when full; Whiterun from the Gildergreen along a glowing green line on the ground to the altar, which pulses as the line fades; Solitude\'s pillars and raven hyper-real; Falkreath right as it is.', since=NB30)
WAITING = [w for w in WAITING if w.get('what') not in ('Pick a crosshair', 'Pick the Spellsword\'s new set', 'Pick the Skills and the Map', 'Pick a look for each trial', 'Three more lights on you')]
DECIDED += [
    dict(when='2026-12-03', sys='hud', q='The crosshair', pick='Ember dot', where='doc', done='Built in d35d5af.'),
    dict(when='2026-12-03', sys='classes', q='The Spellsword\'s new set', pick='Elven', where='doc', done='Built in 7a11940, in the class\'s dark blue tiers.'),
    dict(when='2026-12-03', sys='altars', q='The trials\' looks', pick='The carved ring for the three ring trials; the floating rune seal', where='doc', done='Built in 08bdbb7.'),
    dict(when='2026-12-03', sys='hud', q='Skills and Map', pick='Skills A (Skyrim\'s own stars), Map B (the paper map kept, freed altars gold, travel as Skyrim\'s fast travel)', where='doc + chat', done='Built in d32f9ab.'),
    dict(when='2026-12-03', sys='hud', q='A light on you', pick='Keep the Dragonborn Cloak', where='doc', done='Nothing to change.'),
]
LATEST = dict(build=NB31, when='Dec 3, midday', title='Your picks built: the crosshair, the Elven set, the trials\' looks, Skills and Map', changes=[
    'The crosshair: your ember dot.',
    'The Spellsword wears Skyrim\'s Elven armour, fitted to you, in its dark blue tiers.',
    'The three ring trials carry the carved rune ring across the whole circle, turning; the Priest\'s Seals are floating rune seals, chained, three blows to shatter.',
    'Skills: Skyrim\'s stars with our top, skill tablets and perk card.',
    'Map: the paper map as it is, with our top, compass rose, altar marks, legend and the ten cities - a freed one travelled to by day.',
    'Kept: the Dragonborn Cloak (your pick).',
])

# (Dec 3, 12:00) installed on his PC (the game closed)
INSTALLED['sha'] = NB31
INSTALLED['date'] = '2026-12-03'
INSTALLED['label'] = 'Your picks: the ember-dot crosshair, the Spellsword in Skyrim\'s Elven armour, the carved rune ring and the floating rune seal, Skills A and Map B; with the wand\'s spells, the trials\' 1,000 pay and the bonus puzzles off (9e17257)'
INSTALLED['extra'] = '105 files changed: the game\'s DLL, the plugin, the Spellsword set\'s models and textures, the trial ring and seal (the old ones in Data\\_to_delete\\before_69e6fdd). The old set\'s Draugr and Black Mage textures moved to Data\\_to_delete\\coa_old_spellsword_textures.'
INSTALLS[NB31] = '2026-12-03 12:15'

# (Dec 3, 12:51) his Sounds tab notes: Select, Tab open and Tab switch "a low hum"; his answer: reuse the menu-move takes
NB32 = '824e1ba'
SYSTEMS_CHECKED = NB32
F('sfx_uihum', 'hud', 'Select, Tab open and Tab switch: low hums', 'built', 'Your notes (Sounds tab, Dec 3): Select "a low hum pulse", Tab open "a low hum opening something", Tab switch "a low hum for switching". Your answer: reuse the menu-move takes - Select is take 4 two semitones deeper, Tab open is take 1 gliding up as it swells in, Tab switch is take 2. In 824e1ba.',
  how='Open the Tab ring, switch between its pages, select something in a menu.', look='Low hums in the same family as moving through a menu: a deeper pulse on select, a rising swell on opening, a lighter hum on switching.', note='"This should be a low hum pulse" / "a low hum opening something" / "a low hum for switching"', since=NB32)
DECIDED += [dict(when='2026-12-03', sys='hud', q='New takes for Select, Tab open and Tab switch', pick='Reuse the menu-move takes', where='chat', done='Built in 824e1ba.')]
LATEST = dict(build=NB32, when='Dec 3, early afternoon', title='Three menu sounds as low hums', changes=[
    'Select, Tab open and Tab switch remade from your menu-move low hums (your Sounds tab notes).',
] + LATEST['changes'])

INSTALLED['sha'] = NB32
INSTALLED['label'] = 'Select, Tab open and Tab switch as low hums from your menu-move takes; with your picks of 69e6fdd (the crosshair, the Elven set, the trials\' looks, Skills A, Map B)'
INSTALLED['extra'] = 'Only the three sound files changed (the old ones in Data\\_to_delete\\before_824e1ba).'
INSTALLS[NB32] = '2026-12-03 13:20'
U('sfx_uihum', st='ready')

# (Dec 3, 13:44) his word: "My game just crashed when loading in" and his ask for slow zoom in and out on the painting
NB33 = '80a0099'
SYSTEMS_CHECKED = NB33
F('pt_menucrash', 'menu', 'The crash as the main menu came up', 'built', 'From your crash log (Dec 3, 13:43): it crashed inside Skyrim\'s menu code, under our main menu telling Skyrim\'s own list which word was chosen - on the menu\'s very first frame, while Skyrim was still filling the list. Now it is told only when your choice changes, and never in the menu\'s first second and a half. In 80a0099.',
  how='Launch the game a few times and let the main menu come up.', look='The menu comes up every time; choosing words works as before.', note='"My game just crashed when loading in"', since=NB33)
F('ui_paintmove', 'menu', 'The painting zooms slowly in and out', 'built', 'Your ask (Dec 3): the Alduin painting moves slowly on the launch\'s loading screen, the main menu, a new game\'s loading and a save\'s loading - it breathes in and out (about 4% to 13% in, once every 36 seconds) and drifts gently across and up and down. One clock for all of them, so it carries on unbroken from one screen to the next. In 80a0099.',
  how='Launch the game, wait on the main menu, start a new game, load a save.', look='The painting slowly zooming in and out and drifting a little, never jumping between screens.', note='"add a zoom in and zoom out effect that moves slowly ... I just want a little bit more movement in the background"', since=NB33)
LATEST = dict(build=NB33, when='Dec 3, early afternoon', title='The main menu crash fixed; the painting moves', changes=[
    'The crash as the main menu came up: fixed (our menu told Skyrim\'s list its choice on the first frame, while Skyrim was still filling it).',
    'The Alduin painting slowly zooms in and out and drifts on the launch, the main menu, and a new game\'s and a save\'s loading.',
] + LATEST['changes'])

INSTALLED['sha'] = NB33
INSTALLED['label'] = 'The main menu crash fixed and the painting slowly zooming in and out; with the menu hums (824e1ba) and your picks of 69e6fdd'
INSTALLED['extra'] = 'Only the game\'s DLL changed (the old one in Data\\_to_delete\\before_80a0099).'
INSTALLS[NB33] = '2026-12-03 14:15'
for _i in ('pt_menucrash', 'ui_paintmove'): U(_i, st='ready')

# (Dec 3, 18:30) his clip of the main menu and his ask for a black band behind the chosen word
NB34 = 'adccc8a'
SYSTEMS_CHECKED = NB34
F('mm_clicks', 'menu', 'Main menu: one click, the party only when picked', 'built', 'From your clip and the log (Dec 3, 18:27): since the launch-crash fix our menu told Skyrim\'s hidden list its choice only when ours changed - but that list moves its own choice under the mouse. So after the Load page a word took two clicks, and after the party every click opened the party. It is set back to ours on every frame again (past the menu\'s first second and a half, where the crash was). In adccc8a.',
  how='Open Load and back out, then click another word; open the party, back out, click other words.', look='Every word does what it says on one click; the party opens only from CO-OP PARTY.', note='"if I back out and try to click another button, I have to click it twice ... every other menu button I clicked opened the co-op party tab"', since=NB34)
F('mm_skyrimpages', 'menu', 'Credits and Creations open', 'built', 'They did open - Skyrim\'s credits, and Bethesda\'s sign-in and Creations store - but under our painting. While one of them is up our menu steps aside, and comes back when it closes. In adccc8a.',
  how='Click CREDITS, back out; click CREATIONS, back out.', look='Skyrim\'s credits roll; the sign-in or Creations store shows; our menu returns after.', note='"the creations and credits tabs in the main menu don\'t do anything when I click them"', since=NB34)
F('mm_hoverband', 'menu', 'A black band behind the chosen word', 'built', 'Your ask: a black gradient behind the chosen menu word, fading out to both sides and softly above and below, so no hard edge. In adccc8a.',
  how='Move through the main menu with the mouse and with the keys.', look='The chosen word sits on a soft black band that follows it.', note='"give the menu buttons a black background, a gradient, when hovering over the selected menu button"', since=NB34)
LATEST = dict(build=NB34, when='Dec 3, evening', title='The main menu\'s clicks, Credits and Creations, a band behind the chosen word', changes=[
    'One click per word again; the party only from CO-OP PARTY.',
    'Credits and Creations show (they were opening under our painting).',
    'A soft black band behind the chosen word.',
] + LATEST['changes'])

INSTALLED['sha'] = NB34
INSTALLED['label'] = 'The main menu: one click per word, the party only from CO-OP PARTY, Credits and Creations show, a black band behind the chosen word; with the painting\'s movement and the menu hums'
INSTALLED['extra'] = 'Only the game\'s DLL changed (the old one in Data\\_to_delete\\before_adccc8a).'
INSTALLS[NB34] = '2026-12-03 18:55'
for _i in ('mm_clicks', 'mm_skyrimpages', 'mm_hoverband'): U(_i, st='ready')

# (Dec 3, 18:58) his test: the party still opened from every word
NB35 = '4efe1a5'
SYSTEMS_CHECKED = NB35
U('mm_clicks', st='built', what='From your clip and the log (Dec 3, 18:27): after the Load page a word took two clicks - Skyrim\'s hidden list moves its own choice under the mouse, and since the launch-crash fix ours no longer set it back every frame; now it does again (past the menu\'s first 1.5 s). Your test at 18:57: the party still opened from every word - the log showed every press as CO-OP PARTY on Skyrim\'s list, none of ours. A click is also Skyrim\'s accept, read before our menu moved Skyrim\'s list to the word clicked, so the party opened and our menu never got the click. Now, with our menu up, only its own CO-OP PARTY word opens the party. In adccc8a and 4efe1a5.', since=NB35)

INSTALLED['sha'] = NB35
INSTALLED['label'] = 'The main menu: only CO-OP PARTY opens the party, one click per word, Credits and Creations show, a black band behind the chosen word'
INSTALLED['extra'] = 'Only the game\'s DLL changed (the old one in Data\\_to_delete\\before_4efe1a5).'
INSTALLS[NB35] = '2026-12-03 19:25'
U('mm_clicks', st='ready')

# (Dec 3, 19:26) "My game just crashed. Please view the crash log and fix it."
NB36 = 'da99c15'
SYSTEMS_CHECKED = NB36
F('mm_creationscrash', 'menu', 'The crash in the Creations store', 'built', 'From your crash log (Dec 3, 19:26): the game crashed inside Skyrim\'s own Creations store (its search results page, before its results had loaded) the moment you moved the mouse - our mouse/controller switch told every open menu the input had changed, and the store could not take it. The Creations store, Bethesda\'s sign-in, the mod manager and the credits are now left to follow the mouse and controller themselves. In da99c15.',
  how='Open CREATIONS from the main menu, move the mouse, use the controller, back out.', look='No crash; the store and sign-in work with either.', note='"My game just crashed. Please view the crash log and fix it."', since=NB36)

INSTALLED['sha'] = NB36
INSTALLED['label'] = 'The Creations store crash fixed; the main menu fixes (only CO-OP PARTY opens the party, one click per word, Credits and Creations show, the black band)'
INSTALLED['extra'] = 'Only the game\'s DLL changed (the old one in Data\\_to_delete\\before_da99c15).'
INSTALLS[NB36] = '2026-12-03 19:55'
U('mm_creationscrash', st='ready')

# (Dec 3, 19:55) "when I open the credits tab on the main menu, it doesn't let me back out of the credits"
NB37 = 'e9a0b1f'
SYSTEMS_CHECKED = NB37
U('mm_skyrimpages', st='built', what='They did open - Skyrim\'s credits, and Bethesda\'s sign-in and Creations store - but under our painting; while one is up our menu now steps aside (adccc8a). Your test (Dec 3, 19:55): the credits could not be backed out of - the log shows them closing and, in that same frame, CREDITS pressed again: our menu came back still on CREDITS and took the press that closed them. What is pressed while one of those pages is up, and for half a second after it closes, is let go now. In e9a0b1f.', since=NB37)

# (Dec 3, 20:09-20:25) his list: keyboard and mouse, the map, the journal, the wand, 60 FPS, the cloak, the crosshair - then "a
# couple weeks of just really refining and polishing", the class moves first
NB38 = '297fa46'
SYSTEMS_CHECKED = NB38
U('mn_switch', st='built', t='Keyboard and mouse take over by themselves', what='Your test (Dec 3): the keyboard and mouse could not play, work the menus or the map, and clicks did nothing. The log: the mouse took over, then a fraction of a second later the controller took it back - a resting stick, a d-pad knock. Now for 3 s after you use the keys or mouse nothing from the controller counts; after that only a real press does (a face, shoulder, Start or Back button or a trigger held a moment, not the d-pad) or a stick pushed far and held, from one resting near its middle. PS5 (through DualSenseX) and Xbox pads alike. In 451e345.',
  how='With the controller connected, play on keyboard and mouse: fight, the inventory, the map, the Esc menu; then pick up the controller and press a button; then back to the mouse.', look='The mouse and keys work everywhere until you press something on the controller; the controller takes over at once when you do.', note='"I\'m not able to use my keyboard and mouse to really play the game or navigate any menus or the map. My clicking isn\'t even working."', since=NB38)
F('hud_mapclean', 'hud', 'The map without our compass over it', 'built', 'Your screenshot: our panel lay over Skyrim\'s map and its own compass, and ours doubled it. Our compass rose, the bar across the top and the legend along the bottom are gone; where you are, when the next night falls, the ten cities and the legend sit in the narrow panel at the left, in the dark beside the map\'s frame. In 451e345.',
  how='Open the map by day and by night.', look='Only Skyrim\'s compass; nothing of ours over the map or its buttons; the cities list at the left.', note='"my UI is overlapping the map UI. And remove the compass because the map already has a compass built into it."', since=NB38)
F('ui_journalcurse', 'hud', 'Echo Altar quests under The Curse of Alduin', 'built', 'Your screenshot: each city\'s Echo Altar quest sat under Factions (the journal sorted it by its Dawnguard type). Every quest of ours is under The Curse of Alduin now, after the Curse\'s own entries; finished ones go to Completed as Skyrim\'s do. In 451e345.',
  how='Open the journal\'s Quests page with an Echo Altar trial taken up.', look='The altar\'s quest under THE CURSE OF ALDUIN, none of ours under FACTIONS.', note='"the echo alter quests shouldn\'t be under the factions tab. It should be under the Curse of Alduin tab."', since=NB38)
U('ui_crosshair', st='built', t='The crosshair: SmoothCam\'s and Skyrim\'s', what='Your call (Dec 3): our ember dot is gone - the crosshair you saw in third person beside it is SmoothCam\'s world crosshair. In first person, where SmoothCam is off, Skyrim\'s own crosshair shows again (your pick); in third person it stays hidden so the two never show together. In 451e345.',
  how='Draw a weapon in third person, then in first person.', look='One crosshair at a time: SmoothCam\'s in third person, Skyrim\'s in first; no ember dot.', note='"remove the dot crosshair that we added because I think the combat mod has its own crosshair"', since=NB38)
U('pt_wand', st='built', t='The Carian Wand: aims where you look, homes, textured', what='Your test (Dec 3): the bolts flew left of the crosshair, the wand was an untextured blue stick and its orb was not at its tip. Each cast now picks the nearest foe fighting you - the night\'s dead, anyone whose target you are, a dragon in the sky - in sight of the tip, and its bolt homes on the middle of its body; with none, it flies from the tip to the very point under the crosshair (it used to fly along your view from your chest, so over the shoulder it passed left). The wand\'s textures: the Dragon Priest staff\'s sit in a folder with a space in its name and the path was cut short - fixed (the Soulcaller\'s Staff had the same fault). The orb sits at the wand\'s real point (it had measured the longer glow round the wand). In 451e345 and e808d09.',
  how='Hold attack with the wand at each tier, with the dead near and with none; look at it in third person.', look='Bolts curve onto the nearest foe; with none they land on the crosshair; dark knotted wood; the orb on its point.', note='"the carian wand when casting is shooting to the left ... The orbs should be auto-tracking ... it\'s just a blue stick with no textures and the glowing orb is not at the tip of the wand."', since=NB38)
U('lt_cloak', st='built', t='The Dragonborn Cloak, as its preview', what='Your test (Dec 3): it did not look like its preview. Rebuilt to the preview: about 140 small warm embers born round you from your feet to your waist, rising steadily past your head and fading in and out as they go, a few flickering embers among them; its light the preview\'s orange (#ff9a4a) at your waist, flickering as the preview\'s does. In ee716fb.',
  how='Wear the cloak at night in third person, standing and walking.', look='Embers rising all round you from the ground to above your head, like the Lights tab\'s preview; warm flickering light on the ground.', note='"the Dragonborn cloak does not look how it does in the preview on the workshop"', since=NB38)
U('ss_newset', st='built', what='Your pick: Skyrim\'s Elven cuirass, gauntlets and boots in the Spellsword\'s dark blue at each tier. Your test (Dec 3): your body was invisible under it. The men\'s pieces had been fitted from old-format (LE) meshes that Skyrim SE does not draw, and the cuirass takes the body slot - so a man in the set showed nothing. They are converted and rebuilt (the women\'s gauntlets, boots and sleeves too). In 77e8740.',
  how='Wear the Spellsword set at each tier, in first and third person.', look='The Elven armour in blue on your body; nothing see-through.', note='"the spell sword class armor makes my character body model invisible under the armor"', since=NB38)
U('pt_fps', st='building', what='Still 55-60 on your test (Dec 3). Checked: the NVIDIA App\'s Max Frame Rate is off and VSync is left to the game; Battery Boost is on globally (it caps the frame rate on battery only); our cap is 165 and our VSync off. Your game window was on the Dell monitor (the log\'s "screen" read the laptop\'s). The game now writes, every minute, the screen it is really on and that screen\'s refresh rate, the graphics card it draws with and how its frames are handed over - the next session says what holds it at 60. In 451e345.', since=NB38)
F('pl_polish', 'stability', 'Polish weeks: no new features', 'building', 'Your call (Dec 3): a couple of weeks of refining and polishing what is made, every line of the mod gone over. Your order: class moves that don\'t show (Spellsword, Destruction, Summoner, Alchemist), then the blurry effects (glows, trails, bolts, impacts, abilities), then the crashes, then the Spellsword armour. Found so far: the Elder Wand and Soulcaller\'s Staff untextured; the Spellsword set invisible on men; the build\'s sheet check had silently stopped running for weeks (fixed: it checks again and a failed step stops the build). A test command lets me play-test each class at each tier on your PC.', note='"I want to take a break from adding any new features and just really polish what we\'ve already made."', since=NB38)
LATEST = dict(build=NB38, when='Dec 3, night', title='Polish starts: the wand, the cloak, the Spellsword armour, keyboard and mouse, the map and journal', changes=[
    'Keyboard and mouse take over by themselves; the controller only when really pressed.',
    'The map: no compass or bars of ours over Skyrim\'s; the cities at the left.',
    'The journal: Echo Altar quests under The Curse of Alduin.',
    'The crosshair: our dot gone - SmoothCam\'s in third person, Skyrim\'s in first.',
    'The Carian Wand: aims at the crosshair, homes on the nearest foe fighting you, textured, its orb at the point.',
    'The Dragonborn Cloak rebuilt to its preview.',
    'The Spellsword armour visible on men.',
] + LATEST['changes'])

INSTALLED['sha'] = NB38
INSTALLED['label'] = 'Polish, part 1: the Elder Wand textured and aiming (homing), the Dragonborn Cloak as its preview, the Spellsword armour on men, keyboard and mouse, the map and journal, the crosshair'
INSTALLED['extra'] = 'The game\'s DLL, the plugin, the wand, the Soulcaller\'s Staff, the cloak and the Spellsword armour changed (the old ones in Data\\_to_delete\\before_297fa46).'
INSTALLS[NB38] = '2026-12-03 21:40'
for _i in ('mn_switch', 'hud_mapclean', 'ui_journalcurse', 'ui_crosshair', 'pt_wand', 'lt_cloak', 'ss_newset'): U(_i, st='ready')

# (Dec 3, 21:40-22:30) after the first play-test of the polish: the cloak's sparks toned down (your OK), Skyrim's own VSync line off
# (your OK), test commands for the class moves; and Dear Diary Dark Mode instead of Untarnished UI, screen by screen (your call)
NB39 = 'd2ed433'
SYSTEMS_CHECKED = NB39
U('lt_cloak', st='built', since=NB39, what='Rebuilt to its preview in 297fa46: small warm embers on three thin rings round you, rising from your feet past your head and fading in and out. On the play-test in your game (Dec 3, 21:50) its sparks were too big and bright and a few flickering embers read as long streaks - your OK to tone it down: smaller, softer sparks (22 to a band, not 40), the streaks gone. In d2ed433, not on your PC yet.')
U('pt_fps', st='built', since=NB39, what='Still 58 on the play-test of 297fa46 (Dec 3), now on the laptop screen (2560x1600, 240 Hz, the RTX 5070 Laptop GPU), not in exclusive full screen. The NVIDIA App leaves VSync to the game, and its Max Frame Rate is off. What holds it at 60: Skyrim\'s own VSync line in SkyrimPrefs.ini (iVSyncPresentInterval=1), which our VSync setting being off did not undo. Your OK: at launch, while our VSync is off, the game sets that line to 0 itself (and the running game reads it). In d2ed433, not on your PC yet.',
  how='Play for a few minutes with the frame counter on (or tell me and I read the log).', look='Over 60 FPS (up to our cap of 165) where the game can run it.')
F('ui_dddm', 'hud', 'Dear Diary Dark Mode, screen by screen', 'building', 'Your call (Dec 3, 22:15): no Untarnished UI - Dear Diary Dark Mode (1.1.1, warm text, the file you downloaded) for the screens you choose. Its 29 choices, each with its own pictures of its version and the standard one, are in In-game UI > Dear Diary, with what in our mod meets each and what each needs. I install only what you pick, the old files moved aside first.',
  note='"skip Untarnished UI and just use Dear Diary Dark Mode but I want to choose which screens so add this to the workshop for me to choose which screens and UI are available for me to switch out my mods."', since=NB39)
WAITING.insert(0, dict(tab='ui', sub='diary', where='In-game UI > Dear Diary', what='Pick your Dear Diary screens', about='Its 29 choices, each with Dear Diary\'s picture beside the standard one: pick a version or Keep as it is. Anything you leave stays as it is.'))
LATEST = dict(build=NB39, when='Dec 3, late', title='The cloak toned down, 60 FPS lifted, Dear Diary to choose', changes=[
    'The Dragonborn Cloak\'s sparks smaller and softer, no streaks.',
    'Skyrim\'s own VSync line set to 0 at launch while ours is off (the 60 FPS cap).',
    'In-game UI > Dear Diary: pick Dear Diary Dark Mode screen by screen.',
] + LATEST['changes'])

# (Dec 3, 22:54) his Dear Diary picks: installed (its files), and ours stepping aside for them built as d3e6cd4
NB40 = 'd3e6cd4'
SYSTEMS_CHECKED = NB40
U('ui_dddm', st='built', since=NB40, what='Your picks (Dec 3) in: Dear Diary Dark Mode on the journal, the mod settings, the map\'s frame, the inventory, magic, crafting, trading and gifts, favourites, books, lockpicking, the skills screen, level up, the Tab menu, message boxes, dialogue, training, tutorials, the character sheet and the wheel menu; its animated cursor in Skyrim\'s menus, its map and compass markers, its font, menu sounds and 60 FPS console, the loading spinner gone; on the HUD its Activate prompts, subtitles, notices, sneak eye and TrueHUD\'s look (its HUD carries SkyHUD\'s own). Ours stay: the main menu and its dragon, loading screens, rest, the bars, compass, night, tally, shout meter, Cursed Essence, quick loot (your answer: QuickLoot RE not installed), the altar and every screen of the mod\'s own. Kept of yours: your TrueHUD settings (Dear Diary\'s would have wiped your enemy bars\' and could turn TrueHUD\'s own player bars on) and your SkyUI settings (Dear Diary\'s item card offsets added to them); SkyHUD\'s dot stays off. 336 files in; the 9 of yours they replaced are in Data\\_to_delete\\before_dddm. For Dear Diary\'s inventory, magic, Tab menu, skills screen, cursor and prompts to show, ours step aside (d3e6cd4).',
  how='Open each: the journal (Esc), the inventory, magic, Tab, skills, the map, favourites (Q), a book, a lock, a shop, a trainer, someone to talk to, a message box, the mod settings; look at a door, a body and the altar; sneak.', look='Dear Diary\'s dark paper on each, its glowing cursor; our HUD, quick loot, altar and main menu as before; nothing doubled.')
U('pl_polish', what=FEATURES[[f['id'] for f in FEATURES].index('pl_polish')]['what'] + ' The class moves\' effects remade as our own 3D effects (5587c75): the hit\'s flare, the pillar and the nova, each drawn beside the workshop\'s preview to match it.')
WAITING = [w for w in WAITING if w.get('what') != 'Pick your Dear Diary screens']
LATEST = dict(build=NB40, when='Dec 3, late night', title='Dear Diary on your screens, the moves\' effects in 3D', changes=[
    'Dear Diary Dark Mode on the screens you picked; ours everywhere else.',
    'The class moves\' hits, pillars and novas as our own 3D effects, matched to the previews.',
] + LATEST['changes'])

INSTALLED['sha'] = NB40
INSTALLED['label'] = 'Dear Diary on your screens; the class moves\' hits, pillars and novas in 3D; the cloak toned down; Skyrim\'s VSync line off'
INSTALLED['extra'] = 'The game\'s DLL changed (old in Data\\_to_delete\\before_d3e6cd4), the cloak (old in before_5587c75), 71 new 3D effects (Meshes and Textures\\CurseOfAlduin\\mv), Dear Diary\'s 336 files (yours they replaced in before_dddm).'
INSTALLS[NB40] = '2026-12-03 23:17'
for _i in ('ui_dddm', 'lt_cloak', 'pt_fps'): U(_i, st='ready')
U('lt_cloak', how='Wear the cloak at night in third person, standing and walking.', look='Small soft warm sparks rising round you, no streaks; warm light on the ground.')

# (Dec 3, his Dear Diary picks) our own Tab ring, Inventory and Magic step aside for Dear Diary's: their tests go to History
_dd = 'Your pick (Dec 3): Dear Diary\'s in its place - tested as "Dear Diary Dark Mode, screen by screen".'
OLD.update({k: _dd for k in ('ui_ring', 'ui_ring3', 'ui_tab3', 'ui_tabsigns', 'ui_inv', 'ui_inv3', 'ui_mag3', 'ui_itemsctl')})
for _i in ('ui_ring', 'ui_ring3', 'ui_tab3', 'ui_tabsigns', 'ui_inv', 'ui_inv3', 'ui_mag3', 'ui_itemsctl'): U(_i, old=_dd)
SYSTEMS_CHECKED = '5547a25'   # (the crash fix under Dear Diary's HUD: no feature's status changes)
U('ui_ownscreens', t='Map B (Skills: Dear Diary\'s now)', how='Open the Map, read the cities, pick a freed one by day.', look='The cities at the left of the map; a freed one\'s travel by day.')
U('pt_uiflash', how='Open the Esc journal quickly, many times, on the pad and the keyboard.', look='Our journal pages every time; no flash of Skyrim\'s first.')

# (Dec 4, 00:20-00:45) his chat notes: Dear Diary's cursor everywhere, its screens in proportion, the floating E, the FPS - built as
# 8675d14 and c202d2e (with 7d173a3's 3D effects on the scene) and installed 01:15; play-tested by Claude 01:16-01:26
NB41 = 'c202d2e'
SYSTEMS_CHECKED = NB41
U('ui_dddm', what=FEATURES[[f['id'] for f in FEATURES].index('ui_dddm')]['what'] + ' Dec 4 (c202d2e): Dear Diary\'s cursor - the bronze arrow and its red gem fading up and down - is now the cursor on every screen, the main menu and the mod\'s own too (drawn by us at its own size; the picture made on your PC from your Dear Diary file). Its screens were stretched on your 16:10 laptop: Skyrim stretches every menu to fill a screen that isn\'t 16:9, which Widescreen Scale Removed undid until you took out "Small extras" on Nov 28 - it is back in (only it), so the Inventory and Magic panels are Dear Diary\'s width again and the Tab box its shape; ours no longer stretches the Tab menu. Dear Diary\'s Activate prompt no longer shows a lone E for our effects\' nameless pieces.',
  how='Open the main menu, the Esc journal, the Tab menu, the Inventory, Magic and the Map; move the mouse on each.', look='Dear Diary\'s bronze arrow with the pulsing red gem everywhere; the Inventory panel about half the screen wide, letters not tall and thin; the Tab box square-ish, its icons round.')
U('pt_fps', st='building', since=NB41, what='Still 58 after the VSync line (Dec 4 play-test, plugged in): the NVIDIA App\'s Max Frame Rate, Whisper Mode and VSync override are off, Community Shaders\' limiter is off, our cap is 165 - and the main menu, with almost nothing to draw, runs at 59 too. The log now shows where a frame goes: 17.2 ms a frame, only 0.3 ms of it handing the picture over (Present) and none in our cap. So something inside the game holds each frame to 1/60 s before it is drawn - not the card, not Windows, not ours. Loaded in the game: Steam\'s and NVIDIA\'s overlays (neither limits), and Skyrim Together\'s client with its Chromium overlay - the prime suspect. Next: one launch through SKSE alone (without Skyrim Together) to see if the 60 goes.')
U('pl_polish', what=FEATURES[[f['id'] for f in FEATURES].index('pl_polish')]['what'] + ' Dec 4: the moves\' 3D effects were never drawn (placed as world objects the game skipped) - now hung on the scene (7d173a3): the fire pillar seen in the game (01:23).')
WAITING.append(dict(tab='now', sub='decisions', where='Now > Decisions', what='Keep Widescreen Scale Removed?', about='Dear Diary\'s screens were stretched on your laptop because Skyrim stretches every menu to a 16:10 screen. Widescreen Scale Removed (one of the "Small extras" you took out Nov 28) undoes that - I put it back in so they look right. Keep it, or I build the same fix into our mod and take it out again.'))
WAITING.append(dict(tab='now', sub='decisions', where='Now > Decisions', what='The 60 FPS: one test launch without Skyrim Together', about='Everything outside the game is ruled out. With your OK I launch once through SKSE alone (no co-op) to see whether Skyrim Together\'s client is what holds it at 60.'))
LATEST = dict(build=NB41, when='Dec 4, 01:15', title='Dear Diary\'s cursor everywhere, its screens in proportion, the 3D effects drawn', changes=[
    'Dear Diary\'s cursor (bronze arrow, pulsing red gem) on every screen, the main menu too.',
    'Dear Diary\'s screens in proportion on your 16:10 laptop (Widescreen Scale Removed back in; ours stops stretching the Tab menu).',
    'No lone E prompt on our effects\' pieces.',
    'The moves\' 3D effects drawn at last (hung on the scene).',
    'FPS: the 60 is held inside the game, not by the card or Windows - the log now shows where each frame goes.',
] + LATEST['changes'])
INSTALLED['sha'] = NB41
INSTALLED['label'] = 'Dear Diary\'s cursor everywhere; its screens in proportion; the moves\' 3D effects drawn; no lone E prompt'
INSTALLED['extra'] = 'The game\'s DLL changed (old in Data\\_to_delete\\before_c202d2e) with the 7 pillar effects; cursor_diary.png made from your Dear Diary cursor; Widescreen Scale Removed copied back into SKSE\\Plugins (its originals still in _to_delete\\misc).'
INSTALLS[NB41] = '2026-12-04 01:15'
U('ui_dddm', st='ready')

# (Dec 4, 11:18-) his answers: keep Widescreen Scale Removed; the test launch without Skyrim Together; the shards are the no-spell rapier's look
NB42 = '02b81bd'
SYSTEMS_CHECKED = NB42
WAITING = [w for w in WAITING if w.get('what') not in ('Keep Widescreen Scale Removed?', 'The 60 FPS: one test launch without Skyrim Together')]
U('pt_fps', st='built', since=NB42, what='Found (Dec 4): Skyrim\'s own frame lock, bLockFramerate. It is on unless an INI turns it off - the "90fps" mod (one of the Small extras you took out Nov 28) turned it off, so the 60 came back with it gone. Not Skyrim Together: the test launch through SKSE alone was 59 too. Turned off live in the game, the main menu went 59 -> 120 (our menu cap) and play 79. The mod now turns it off itself whenever our VSync setting is off (adbaca6).',
  how='Play a night with the FPS counter up; open a menu.', look='Over 60 in play (79 at Riverwood by day); 120 in menus.')
F('st_asiboth', 'stability', 'No "incompatible" box starting through SKSE', 'built', 'Started through skse64_loader (the way Nexus players start), both copies of the mod loaded: the .asi came up first, the SKSE copy stepped aside, and SKSE held the game at "CurseOfAlduin.dll: reported as incompatible during load". Now the .asi stays quiet wherever SKSE is loaded, and if it came up first anyway the SKSE copy takes over (0d3847c). Through Skyrim Together only the SKSE copy ever loaded - why you never saw it.',
  how='Start the game through skse64_loader.exe once.', look='No message box; the main menu as usual.', since=NB42)
F('cw_ssnone_smooth', 'classes', 'The Spellsword\'s no-spell glow: smooth white', 'built', 'Your answer (Dec 4, shown the Spellbound Rapier III in the game): the white shards were the rapier\'s no-spell look (your Nov 25 white) - its strips, motes and glow cloud made glitchy white clumps along the blade. Your pick, "Smooth white glow": now the steel\'s own skin of light alone, slow and even, brightest at its edges - no sparkles, no clumps. All five rapiers, both hands; the workshop\'s preview the same (02b81bd).',
  how='Tester\'s Kit: the Spellsword at each tier with no spell in your other hand; swing it.', look='A soft, even white glow along the blade; nothing flying off it.', since=NB42)
U('ui_dddm', what=FEATURES[[f['id'] for f in FEATURES].index('ui_dddm')]['what'] + ' Your answer (Dec 4): keep Widescreen Scale Removed. Seen on the map: Dear Diary\'s legend strip (Shift: Toggle Legend) stands open across the bottom of the map.')
LATEST = dict(build=NB42, when='Dec 4, midday', title='The 60 FPS found; the white shards gone; no "incompatible" box', changes=[
    'The 60 FPS: Skyrim\'s own frame lock, which the "90fps" mod had turned off - our mod turns it off now (59 -> 120 in menus).',
    'The white shards: the no-spell rapier\'s look, now a smooth white glow (your pick).',
    'Starting through SKSE no longer stops at an "incompatible" box.',
    'Widescreen Scale Removed kept (your answer).',
] + LATEST['changes'][:5])

INSTALLED['sha'] = 'adbaca6'
SYSTEMS_CHECKED = '249c4f5'
INSTALLED['label'] = 'The 60 FPS lock off; the no-spell rapier\'s smooth white glow; no "incompatible" box through SKSE'
INSTALLED['extra'] = 'The game\'s DLL and .asi changed (old in Data\\_to_delete\\before_adbaca6) with the 10 no-spell rapier looks. Seen in game at 12:05: 118 FPS in the main menu, 77-79 at Riverwood by day; the rapier\'s white glow even, no clumps; the moves\' 3D fire pillar drawn.'
INSTALLS['adbaca6'] = '2026-12-04 12:01'
for _i in ('pt_fps', 'cw_ssnone_smooth', 'st_asiboth'): U(_i, st='ready')

# (Dec 4, 12:14) his photo at night and note: the looks more subtle, clean, trails per weapon type; the E on the night's enemies
NB43 = '5547969'
SYSTEMS_CHECKED = NB43
F('wfx_glint', 'classes', 'Weapon looks: a thin edge glint, and a trail on every swing', 'building', 'Your note (Dec 4, in game): "the weapon looks need to be more subtle so it\'s not hard to see the actual blade. It should look super clean and simple animations with really good weapon trail effects made for each weapon type." Your picks: the class, Tablet, relic and wonder weapons; at rest a thin edge glint - the blade fully visible, a fine line of its colour round the steel\'s outline, slowly breathing, brighter each tier; on every swing a clean blade ribbon in that colour, the surface the edge swept, fading in about a quarter second - a heavy longer and brighter. By the weapon\'s kind: daggers short and quick, swords and the rapier the blade\'s length, axes, maces, scythes and hammers the head, quarterstaves and great blades wide and long, claws the whole claw. The old flames, mist, sparks and clouds are gone from them (5547969).',
  how='Draw each class weapon at each tier, then a Tablet weapon and a relic; swing light and heavy in third and first person.', look='The blade clear to see with a thin breathing line of colour round it; a smooth ribbon of that colour behind each swing, gone in a moment.', since=NB43)
U('ui_dddm', what=FEATURES[[f['id'] for f in FEATURES].index('ui_dddm')]['what'] + ' Dec 4 (5547969): no E and line on a living foe - your photo at night.')
LATEST = dict(build=NB43, when='Dec 4, 12:30', title='Clean weapons: an edge glint and a trail on every swing', changes=[
    'Every look of ours on the class, Tablet, relic and wonder weapons is now a thin edge glint; every swing leaves a clean ribbon, by the weapon\'s kind.',
    'No E and line on the night\'s enemies.',
] + LATEST['changes'][:6])

INSTALLED['sha'] = NB43
INSTALLED['label'] = 'Clean weapons: a thin edge glint at rest, a ribbon trail on every swing; no E on the night\'s enemies'
INSTALLED['extra'] = 'The DLL and .asi (old in Data\\_to_delete\\before_5547969) and 150 look files (every look remade as the glint; the 17 trail models). Seen in game 12:46: the white ribbon sweeping behind the rapier\'s light and heavy swings.'
INSTALLS[NB43] = '2026-12-04 12:44'
U('wfx_glint', st='ready')

# (Dec 4) the look tests your new direction replaced: every look is the thin edge glint now, the swing's trail in its place
_gl = 'Replaced by "Weapon looks: a thin edge glint, and a trail on every swing" (Dec 4, your note: more subtle, the blade clear to see).'
OLD.update({k: _gl for k in ('cw_rapiershock', 'cw_layers', 'cw_realfire', 'cw_livingflame', 'cw_sselements', 'cw_oneflame', 'cw_ssbolt',
                             'cw_wandthin', 'wd_javlook', 'wd_looks', 'rl_looks2', 'tb_legendlook', 'tb_lookpicks', 'cw_tiers2', 'wfx_trails', 'cb_trails')})
for _i in ('cw_rapiershock', 'cw_layers', 'cw_realfire', 'cw_livingflame', 'cw_sselements', 'cw_oneflame', 'cw_ssbolt', 'cw_wandthin', 'wd_javlook',
           'wd_looks', 'rl_looks2', 'tb_legendlook', 'tb_lookpicks', 'cw_tiers2', 'wfx_trails', 'cb_trails'):
    U(_i, old=OLD[_i])

# (Dec 4, afternoon) the whole test list, played by Claude while you were at work: what broke, fixed
NB44 = '75af99d'
SYSTEMS_CHECKED = NB44
F('st_tabletcrash', 'stability', 'No crash while the Tablet\'s won weapon waits', 'built', 'Found in the play-test: the game crashed 3-5 s into an offering, twice (an Epic, then a Rare). Crash Logger showed Skyrim\'s memory holding the won weapon\'s exact rarity colour where the game had already freed it: our glow was written straight into the weapon model\'s shaders. Those shaders are never written into now - the lamp before the slab, the motes and the rarity\'s effect shader carry the colour. Nine rolls after the fix, no crash.',
  how='Roll the Tablet ten times at night; wait out a few offerings.', look='The storm and the won weapon as before; no crash.', since=NB44)
F('nt_queue', 'nights', 'The dead waiting behind the crowd stay', 'built', 'Found in the play-test: with five of the dead round you, the sixth waiting its turn 300-600 away was called "caught on something" and set down at a spawn point 2,500 away - about ten a minute, each walking back and being taken again. One waiting behind a crowd at you is no longer called stuck; and one you are looking at is now seen as in sight (the sight line used to stop at your own body or the target\'s), so none is set down in plain view.',
  how='Stand still at night while the dead crowd round you.', look='The back ones wait their turn; no one vanishing and reappearing far off.', since=NB44)
F('cw_sight', 'classes', 'The wand and the moves find the nearest of the dead', 'built', 'Found in the play-test: "the nearest of the dead" came back empty with one two steps away - the line to it met its own body, so only far ones counted. The wand\'s bolts homed on far ones (or the crosshair) instead of the one in front of you. Fixed.',
  how='Hold attack with the wand with the dead close.', look='The bolts curve into the nearest one.', since=NB44)
F('ui_altarhud', 'hud', 'The HUD gone under the Echo Altar', 'built', 'Found in the play-test: the HUD showed through the altar page - the night\'s marks over its title, a second essence count and the brew row under its own. It fades out as the altar opens.',
  how='Open an Echo Altar.', look='Only the altar page over the dimmed world.', since=NB44)
U('ui_journal', what=FEATURES[[f['id'] for f in FEATURES].index('ui_journal')]['what'] + ' Dec 4 (play-test): Mod Configuration opened nothing under Dear Diary - it opens SkyUI\'s page now (5aa9f94); Esc from it left a blurred world and a cursor, and every later Esc too - it comes back to ours now (05afbef).')
LATEST = dict(build=NB44, when='Dec 4, afternoon', title='Fixes from the full test run: Tablet crash, Mod Configuration, the near dead', changes=[
    'No more crash while the Tablet\'s won weapon waits (two in the play-test).',
    'Mod Configuration opens SkyUI\'s page and Esc brings our journal back.',
    'The wand and the moves find the nearest of the dead; none set down in plain view.',
    'The dead waiting behind the crowd at you are no longer reburied far away.',
    'The HUD fades out under the Echo Altar.',
] + LATEST['changes'][:4])

INSTALLED['sha'] = NB44
INSTALLED['label'] = 'Fixes from the full test run: the Tablet crash, Mod Configuration, the near dead, the crowd'
INSTALLED['extra'] = 'The DLL and .asi (old in Data\\_to_delete\\before_75af99d). Played on it 14:52-: Mod Configuration opens and Esc comes back to our journal; 9 Tablet rolls, no crash; the wand homing on the nearest.'
INSTALLS[NB44] = '2026-12-04 14:52'
for _i in ('st_tabletcrash', 'nt_queue', 'cw_sight'): U(_i, st='ready')

U('ui_altarhud', st='ready')
# (Dec 4, afternoon, built after 75af99d) more from the test run
NB45 = 'f06c7ed'
SYSTEMS_CHECKED = NB45
F('ui_ashprompt', 'hud', 'No "Search - Ash Pile" over the ashes', 'built', 'Found in the play-test: the ashes of one of the dead the fire killed showed Skyrim\'s "E Search - Ash Pile" (the night\'s dead carry nothing). An empty ash or ice pile now gets no prompt; one with something in it still gets our quick loot.',
  how='Kill some of the dead with fire at night; look at the ashes.', look='No prompt over them.', since=NB45)
F('st_nightsave', 'stability', 'No "You cannot save right now" on a class switch at night', 'built', 'Found in the play-test: switching class at night tried a checkpoint save, and Skyrim answered "You cannot save right now" on screen. No save is tried while the night holds saving shut; dawn\'s checkpoint keeps it.',
  how='Switch class at an Echo Altar at night.', look='No message about saving.', since=NB45)
U('tb_rarity', what=FEATURES[[f['id'] for f in FEATURES].index('tb_rarity')]['what'] + ' Dec 4 (play-test): three didn\'t match - the Wyrmspine (Rare) had 30 uses, the Rimewick Quarterstaff and the Eclipse Edge (Epic) 30; now 100, 60 and 60 (184cf28).', st='built', since=NB45)
F('ui_mapnight', 'hud', 'The map: the right night, and Dear Diary\'s legend folded', 'built', 'Found in the play-test: the map\'s city list read "NIGHT 1 - THE DEAD WALK" on night 4 (it only knew the night while the rest screen was open) - it reads the night it is now. And Dear Diary\'s strip of every marker stood open across the bottom of the map each time; it is folded away as the map opens (Shift still brings it back).',
  how='Open the map at night, and by day.', look='The right night number; the bottom of the map clear.', since=NB45)
U('pt_inventory', what=FEATURES[[f['id'] for f in FEATURES].index('pt_inventory')]['what'] + ' Dec 4 (play-test): the dead kept moving behind the inventory, but it still blurred them - Skyrim\'s menu blur is now stopped behind the inventory, magic, Tab, map, containers and shops (f06c7ed).', st='built', since=NB45)

# (Dec 4, later afternoon) more from the test run
NB46 = '3364a68'
SYSTEMS_CHECKED = NB46
F('cl_setworn', 'classes', 'Your class\'s set goes on when you switch back to it', 'built', 'Found in the play-test: switching to a class you had played before, its set was already in your pack, so it was skipped - and the last class\'s set stayed on you (the Alchemist\'s green chitin over the Spellsword). The class\'s own set now goes on at every switch; the Tester\'s Kit also wears the set it gives, so each tier\'s look can be seen.',
  how='At an Echo Altar, switch class, then switch back.', look='Each time, that class\'s own set on you.', since=NB46)
F('al_freedtitle', 'altars', 'A freed altar keeps its city\'s name', 'built', 'Found in the play-test: once Riverwood was freed its altar\'s title read only "THE ECHO ALTAR" - it reads "THE ECHO ALTAR · RIVERWOOD" again.',
  how='Open a freed city\'s Echo Altar.', look='The city\'s name beside THE ECHO ALTAR.', since=NB46)

# (Dec 4, evening) the new-character run and what it turned up
NB47 = 'd2f7bb5'
SYSTEMS_CHECKED = NB47
F('al_ringdrawn', 'altars', 'The trial rings, seals and souls drawn', 'built', 'Found in the play-test: Slay the Undead\'s ring was laid down round Riverwood\'s altar but nothing showed, night or day, at 0 or 10 of 35 - the game had loaded the ring, lit it and left it out of the scene (its model hung from nothing). Now any placed model of ours the game leaves out is hung under its cell, where it is drawn: the rune rings, the Seals\' floating discs and the souls flying to the stone.',
  how='Take up Slay the Undead (or any trial) at night; look round the altar.', look='The carved rune ring burning round the altar, filling as the dead fall in its light.', since=NB47)
F('uw_drawn', 'armour', 'The underwear drawn at last', 'built', 'Found in the play-test: a female character with nothing on was bare - the fitted underwear was worn but never drawn, even with the body hidden. Its meshes were saved with a culling sphere round the bind pose, which got them culled (the same thing that once hid the forearms). Saved as Skyrim\'s own skinned armour is - so were the Tablet\'s claw gloves and the Bone-Wyrm dragon - and the tool that makes them now always does it.',
  how='A female character: take everything off; look in third person.', look='Her briefs and bandeau on.', since=NB47)
F('ui_riddle', 'hud', 'The Whisper\'s riddle on the HUD', 'built', 'Found in the play-test: the riddle carved on the altar showed nowhere - the quest only said "Find the place the altar\'s runes name". It is under the trial over the altar now, and in the quest list.',
  how='Take up the Stone\'s Whisper.', look='"Carved on the altar: ..." under the trial.', since=NB47)
F('ui_packonce', 'hud', 'The night\'s kind said once', 'built', 'Found in the play-test: "THE PACK" twice under the wave count (the night\'s kind and the wave\'s theme were the same words). Said once.',
  how='A night of the Pack.', look='THE PACK once.', since=NB47)
F('ui_setupnames', 'start', 'The new-game picker\'s names readable', 'built', 'Found in the play-test: "THE STORMCLOAKS" blue on Ralof\'s blue banner and "THE IMPERIAL LEGION" red on the dark were hard to read; both lifted toward white with a dark halo, and the veil behind the picker deeper (Skyrim\'s quest line showed through).',
  how='Start a new game.', look='Both side names clear.', since=NB47)
F('tb_clawpair', 'tablet', 'A claw always brings its twin', 'built', 'Found in the play-test: Stormtalons equipped came alone in the right hand. Equipping any Tablet claw now puts its left-hand twin in your other hand.',
  how='Equip Stormtalons or Cinderclaws.', look='A claw in each hand.', since=NB47)
U('ui_mapnight', what=FEATURES[[f['id'] for f in FEATURES].index('ui_mapnight')]['what'] + ' Dec 4 evening (play-test): still NIGHT 1 on night 3 - the night\'s number was only refreshed while the rest screen was open; now always. Dear Diary\'s legend is hidden whole (its "Shift - Toggle Legend" stood over our city list); ours names the altars, the Tablet and your quest.', st='built', since=NB47)

# (Dec 4, night) the fixes from the evening run, installed and seen in the game
NB48 = '78b31c9'
SYSTEMS_CHECKED = NB48
F('cl_hoodoff', 'classes', 'The last class\'s pieces come off as the new set goes on', 'ready', 'Found in the play-test: switching from Destruction to the Spellsword left the Destruction hood on over the Spellsword armour. Putting a class\'s set on now takes off any piece of another class\'s set you wear.',
  how='At an Echo Altar (or the Tester\'s Kit), play Destruction, then switch to the Spellsword.', look='The Spellsword set alone - your own hair, no purple hood.', since='0b39d47')
U('uw_drawn', st='ready', since=NB48, what='Found in the play-test: a female character with nothing on was bare - the fitted underwear was worn but never drawn. The real cause, found tonight: the tool that fits it to the body wrote each vertex\'s weights but left the skin\'s per-bone lists empty, so its skin partition held no bones and the game had nothing to move it with. The tool now fills both, and the underwear (and the Tablet\'s claw gloves, made the same way) are rebuilt. Seen in the game: the black knit bandeau and shorts, close to the body front and back.')
U('ar_blue', st='ready', since='5df7d94', what=FEATURES[[f['id'] for f in FEATURES].index('ar_blue')]['what'] + ' Dec 4 night: every set\'s sheen had come out violet and pink - the sheens copy a purple template whose "membrane greyscale colour" flag lets its palette override the colour; the flag is off for the eight armour sheens, so the Spellsword\'s is now its own indigo blue.')
INSTALLED = {'sha': NB48, 'date': '2026-12-04', 'label': 'The evening run\'s fixes: the underwear and claw gloves drawn, the trial rings drawn, the sheens in their own colours, the class switch taking the last set off, the riddle on the HUD, the map\'s night',
             'extra': 'The DLL and .asi from build 0b39d47 (old in Data\\_to_delete\\before_0b39d47), the plugin from 5df7d94 (old there too), the underwear and claw-glove meshes rebuilt (old in before_0b39d47\\uw and before_repart). Seen in game 23:05-23:25 UTC: the underwear on, the Spellsword set without the hood, Stormtalons with its twin, the riddle in the quest list, NIGHT 5 on the map.'}

# (Dec 4, night) the rest of the test list, played by Claude; what broke, fixed and seen
NB49 = '3175cce'
SYSTEMS_CHECKED = NB49
U('st_r20', since='1858a01', what=FEATURES[[f['id'] for f in FEATURES].index('st_r20')]['what'] + ' Dec 4 night: it came back once at night 6 (a crumbled body deleted while the game still moved it - Crash Logger named the SIC "Hunger"); a body is now only let go once the game has dropped it. Night 20 played for 8 minutes after: no crash.')
U('ar_looks', since='f748ee8', what=FEATURES[[f['id'] for f in FEATURES].index('ar_looks')]['what'] + ' Dec 4 night: the Sheen was one strength at every tier and drenched armour, hair, face and weapon in blotchy noise - toned down (your pick) and now faint at Tier I, stronger at II, full from III.')
F('al_soulcircles', 'altars', 'No square of blue circles over the altar', 'ready', 'Your note (Dec 4 night): "weird blue circles in a square shape" on the Echo Altar during the first trial. The souls\' flames and the stone\'s "taken" ring were flipbooks showing their whole 4 x 4 sheet at once - all sixteen frames hung round the stone. They play one frame at a time now: white fireballs streaming into the stone.',
  how='Slay the Undead at night: kill the dead in the altar\'s light.', look='White fireballs with trailing flames flying into the stone; no grid of circles.', since='3175cce')
F('al_ringdim', 'altars', 'The altar\'s ring of light at half its brightness', 'ready', 'Your ask (Dec 4 night): "make the ring of light around the altar dimmer or 50% translucent so it\'s easier to see". Every part of the ring - band, runes, curtain, motes, the turning disc - at half its light (it is added light, so half as opaque too), for all three ring sizes.',
  how='Take up any trial at night; look at the ring and through it.', look='The ring softer, the ground and the dead through it easy to see.', since='3175cce')
F('al_sealinn', 'altars', 'Riverwood\'s inn seal out on the street', 'ready', 'Found in the test: the Priest\'s seal at the Sleeping Giant Inn stood inside the inn\'s roof corner, a beam through it. It stands out front by the inn\'s sign now.',
  how='Break the Priest\'s Seals at Riverwood.', look='The inn\'s seal clear of the building.', since='719492b')
F('ui_laddericon', 'altars', 'A spell ladder\'s icon in its spell\'s colour', 'ready', 'Found in the test: Cinder Storm - fire - wore the frost-blue icon of its ladder\'s first rung. The icon follows the spell you have on the ladder now.',
  how='Destruction at Tier III: open the altar.', look='Cinder Storm with a fire icon.', since='1e13854')
OLD.update({'ar_ssbody': 'Replaced by "The Spellsword\'s set: Skyrim\'s Elven armour" (your pick).'})
U('ar_ssbody', old=OLD['ar_ssbody'])
INSTALLED = {'sha': NB49, 'date': '2026-12-04', 'label': 'The test list played through: the round-20 crash, the Sheen toned down and by tier, the souls over the altar, the ring at half brightness, the inn\'s seal moved, a ladder icon',
             'extra': 'The DLL and .asi from 719492b and its plugin (old in Data\\_to_delete\\before_719492b), the trial ring and soul meshes (old in before_trialfx), the underwear and claw gloves rebuilt (before_0b39d47\\uw, before_repart). Seen in game 01:45-02:06 UTC: the Sheen faint at Tier I and stronger by tier, the ring dimmer, the souls as white fireballs, the seal clear of the inn.'}

# ---- Dec 4 late night: every city tested, the two fails fixed, the polish pass (build NB50)
NB50 = '094ce9a'
SYSTEMS_CHECKED = '84d4c59'   # (after NB50: the log's last lines written when the game closes - pt_logflush)
U('tb_skyrimtex', what=FEATURES[[f['id'] for f in FEATURES].index('tb_skyrimtex')]['what'] + ' Dec 4 late: in the test the Voice of the Mountain\'s head was a glowing near-white block - its look\'s haze lay over the whole stone. Your pick, carved stone: the haze is off and the head is grey Nordic stone with three rows of runes cut in, only the cuts glowing a faint cold blue.')
F('tb_fusstone', 'tablet', 'Voice of the Mountain: carved stone, the runes glowing', 'ready', 'Your pick (Dec 4 late): "carved stone - grey Nordic stone with the dragon-script carving, a faint glow only in the runes". Its white haze look is off; the stone head carries its own rune glow (a glow map on the runes alone). Seen in the game: a grey stone head bound in iron, no white block.',
  how='Roll the Tablet until it gives the Voice of the Mountain (or the Tester\'s Kit), look at it in your hand in daylight.', look='A grey carved-stone head with iron straps; faint blue in the rune cuts, nothing white over it.', since='8020dd7')
U('ui_crosshair', st='ready', t='The crosshair: SmoothCam\'s', what='Your pick (Dec 4 late): SmoothCam\'s. In the test no crosshair showed in either view: SmoothCam\'s crosshair is Skyrim\'s own, moved and sized by SmoothCam, and we were hiding Skyrim\'s in third person - so SmoothCam\'s went with it. Skyrim\'s is shown again (once a load) and left to SmoothCam, which hides it itself while its own dot is up for a bow or a spell. Seen in third person: the crosshair in the middle of the view.',
  how='Third person and first person, a weapon out, then a spell out.', look='A crosshair in both views; with a spell or bow drawn in third person, SmoothCam\'s dot where you aim (never two at once).', since='8020dd7')
F('nt_houndnight', 'nights', 'Hound nights rise again', 'ready', 'Found in the city tests: night 22 in Whiterun - nothing rose all night (each wave let go after 2 minutes). Every 6th night from night 10 is a hound night, which draws only from the hound rows - and the hounds went with the 99 enemies taken out on Nov 26. With no hound left to raise it is an ordinary night now (nights 10, 16, 22, 28...).',
  how='Tester\'s Kit: start night 22 (or 10, 16).', look='The dead rise as on any night; the log says "a hound night, but no hound is left - an ordinary night".', since='ec81efc')
F('nt_raised', 'nights', 'Solitude\'s streets: the dead stay on them', 'ready', 'Found in the city tests: Solitude\'s streets stand on the arch some 2,000 over its land. Every one of the dead walking them was taken for "held up over the land" and dropped under the city, then raised again near you - over and over (16 times in a minute). Now only one Skyrim calls in the air counts, and a set-down one lands on the first floor under it. Seal guards and trial spots stand on the street floor too, not the land under it.',
  how='Fight a night in Solitude by the Blue Palace and the market.', look='The dead walk the streets to you; none vanish and pop back near you.', since='273aead')
F('al_citytest', 'altars', 'Every city\'s trial places checked', 'ready', 'Your ask (Dec 4): "test each city to make sure the trials, echo alter, and tablet locations are good". All ten: the altar and its two rings, the whisper\'s place (found at night in Whiterun, Solitude and Windhelm), the three seals (guards rise at all three in Whiterun) and the Tablet\'s spot - and each spot measured in the game (a new dev check, spotcheck: the floor under it, what hangs over it, the walls round it). What it found is fixed in this build: the seals with no room, spots set on roofs or trees over them, seals far across town settled before their ground loaded.',
  how='In each city: the altar by day, then each trial at night.', look='Every seal out in the open, the rings on the ground, the Tablet on its plinth.', since='094ce9a')
F('al_sealroom', 'altars', 'A seal with no room moves out into the open', 'ready', 'Found in the city tests: seals under eaves and porches, boxed in by walls - Riverwood\'s mill, Dengeir\'s Hall in Falkreath, Riften\'s Bee and Barb, Whiterun\'s Bannered Mare and Temple of Kynareth, Ranmir\'s house in Winterhold. The turning disc is 1.8 m across and 2.4 m tall, so it cut through them the way the inn\'s did. A seal with a roof under 3.2 m or walls on three sides is set on the nearest open ground on its own level within 7 m (and never through a wall).',
  how='Break the Priest\'s Seals in Riverwood, Falkreath, Riften and Whiterun.', look='Each seal clear of roofs and walls, near its building.', since='8cf71e8')
F('al_solid', 'altars', 'The altar\'s stone and the Tablet are solid', 'ready', 'Your ask (Dec 4 late): "give the echo alter and table physical models so players can\'t just walk through them". The altar\'s platform and columns were solid already; its floating heart stone now has a solid stone box in it (both its looks). The Tablet had no collision at all: its plinth is solid now. (Not the slab over it: the plinth stands in every city but the slab only where the Tablet is, so a box round the slab would be an invisible wall in the other nine.)',
  how='Walk into the altar\'s stone and into the Tablet\'s plinth.', look='You stop against them.', since='094ce9a')
F('al_kitdark', 'altars', 'The Tester\'s Kit wakes a dark altar', 'ready', 'Found in the test: a trial failed earlier in the night leaves the altar dark till the next night - and a trial taken up from the Tester\'s Kit after it never woke. The Kit\'s trial lights the altar again.',
  how='Fail a trial, then take up another from the Kit the same night.', look='The new trial starts.', since='273aead')
F('ui_journalnight', 'hud', 'The journal\'s night line', 'ready', 'Found in the polish pass: the Curse\'s quest said "Survive the night: wave 23" by day after night 23 was won. It says "Survive night 23" while the night is on and "Survive night 24 - it falls at dusk" by day.',
  how='Open the journal by day and at night.', look='The right night and no "wave".', since='dac056c')
F('pt_logflush', 'stability', 'The FPS pass', 'ready', 'Your ask: "fully optimize my mod to get the maximum fps possible". Measured in the game: the mod\'s own systems cost about 0.6 ms a frame and its HUD about 0.6 ms (about a tenth of a frame at 80 fps); the rest of the frame is Skyrim, your other mods and graphics. Changed: the log was written through to the disk on every line, on the game\'s own thread - now once a second (at once for a warning or a crash).',
  how='Play a busy night.', look='No change you can see - a little smoother where the log was busiest.', since='0969aa7')
INSTALLED = {'sha': NB50, 'date': '2026-12-04', 'label': 'Every city tested; the crosshair (SmoothCam\'s) and the Voice of the Mountain\'s stone head fixed; hound nights, Solitude\'s streets, seals with no room; the altar stone and Tablet solid',
             'extra': 'The DLL and .asi from 094ce9a, the Voice of the Mountain\'s model and stone textures, the altar\'s heart stone and the Tablet with collision (old ones in Data\\_to_delete\\before_8020dd7, before_2de8c79, before_dac056c, before_094ce9a).'}

# ---- Dec 5, after midnight: the Wonder Easter eggs gone through, the nights' lineup, the hound nights, your knockdown and wind-blast
# picks, the Summoner in dark purple (build NB51)
NB51 = '922da11'
SYSTEMS_CHECKED = '6d0c2c0'   # (after NB51: the staff's palette made darker - its texture already on his PC)
F('eg_pass', 'wonders', 'Every Wonder Easter egg step gone through', 'passed', 'Your ask (Dec 5): "go through every wonders Easter egg steps to ensure they are up to standard and don\'t break". All 20 steps of the four quests were set going in the game and played through: the Ghost Pride\'s cats, the escort, the Roaring Stones (walked in order), the Den (18 raised, cleared, done) and the Bone-Caller\'s three chains and him; the Eye\'s Three Seals (each struck with its element), the Falling Stars, the Prism (in order), the 40 elemental kills and the Anomaly; the Elixir\'s Before Dawn, the Steady Hand (16 raised) and the Matriarch; the Oath\'s Hallowed Ground (counted 5 at a time), the guarded Blade-Shards and Thorgar. Each quest\'s boss rose and, slain, its wonder went to the Reliquary. Checked by Claude in the game (Dec 5), except the four steps in the test below.',
  how='Take any Wonder quest from its sign and play each step at the altar it names.', look='Each step\'s things where the altar says, each counted, the next city named, the wonder at the end.', since='922da11')
F('eg_matriarch', 'wonders', 'The Elixir\'s Matriarch rises', 'passed', 'Found in the egg pass: the Elixir of Aetherius could never be finished - its last boss, a Winged Twilight, wears a cloak spell, and the game put any cloak-wearer away the moment it rose. A quest\'s boss, a mini-boss, a Dragon Priest or a trial\'s elite (raised through its portal) now keeps its cloak.',
  how='The Elixir\'s last step at night.', look='The Matriarch rises and fights; slain, the quest completes.', since='0e3a911')
F('eg_left', 'wonders', 'The four Easter egg steps Claude could not play', 'ready', 'Left from the egg pass (Dec 5): the Elixir\'s Wrapped Dead and Flask Order (the test couldn\'t land a flask on the wrapped dead), the Oath\'s Steel and Blade-and-Spell steps, and catching the Ghost Pride\'s cats (sneaking up on them).',
  how='The Elixir of Aetherius and the Dragon Slayer\'s Oath from their signs; the Ghost Pride\'s cats.', look='Each step counts and names the next city.', since='922da11')
F('eg_ground', 'wonders', 'Egg steps wait for the city to load', 'ready', 'Found in the egg pass: arriving in Winterhold, a step set out before the ground round the altar had loaded - the spirit cats and the roaring stones stood in a row by the altar, the Hallowed Ground on the altar itself. A step with no ground yet is set out again every 2 s (five tries) before the altar stands in.',
  how='Arrive at a step\'s city (fast travel straight in).', look='Its marks spread round the altar, not in a line beside it.', since='d6ec42e')
F('eg_den', 'wonders', 'A held altar never cleared by nobody', 'ready', 'Found in the egg pass: the Den and the Steady Hand count as won when every one of their dead is down - on a crowded night none could rise, and the empty den was won at once. It tries again in 4 s now. Also: "An ember seal" (it said "A ember"), and the Ghost Pride\'s lone spirit no longer searches twelve times a frame by Dawnstar\'s sea.',
  how='The Den on a crowded night.', look='Its dead rise and must be beaten.', since='0bff71d')
U('nt_houndnight', t='Hound nights: Death Hounds every 5th night', st='ready', since='005fd2f', what='Your picks (Dec 5): hound nights are Dawnguard\'s Death Hounds (and the Feral ones) and nothing else, every 5th night from night 5 - 2 waves the first time, one more each hound night after (night 10: 3, night 15: 4). The night\'s boss still comes the same nights.',
  how='Tester\'s Kit: start night 5, then 10.', look='Only Death Hounds rise, 2 waves on night 5, 3 on night 10; the boss comes partway in.')
U('nt_n5', st='ready', since='e1e9218', what='One of your kept mini-bosses as night 5\'s boss. Found tonight: it never came - the boss-night test read the mini-boss\'s own row, which has no boss pace and comes "from night 99". Night 5 now raises it (Giant Brute Berserker, Minotaur Lord, Ogrim Lord or Plague Dragon, in turn by save), then the three bosses from night 10.',
  how='Tester\'s Kit: start night 5.', look='The mini-boss rises about 10 s into the night, with the Death Hounds.')
F('nt_knock', 'nights', 'The Skeleton Reaper Berserker staggers, never knocks down', 'ready', 'Your note: "the stronger draugr have a move that knocks me on the ground over and over". Found with the new tracer: the Skeleton Reaper Berserker (a Draugr-race skeleton in armour) - its Grave Sweep every 7 s knocked you down. Your pick: a stagger instead; the damage and stamina drain stay. It comes as a seal\'s guard, in Armored Champions and in the egg dens.',
  how='Fight a Skeleton Reaper Berserker up close (a city\'s seals trial).', look='"SWEPT" and a stumble, never on the ground.', since='922da11')
F('nt_pound', 'nights', 'The Draman Brute\'s wind blasts only when it is nearly dead', 'ready', 'Your note: "the enemy that\'s making the wind blasts". Found: the Draman Brute\'s Ground Pound - a ring of eight shout-like wind bursts every 8 s. Your pick: only once it is below 30% health.',
  how='Fight a Draman Brute and wear it down.', look='No wind blasts until its health bar is under a third.', since='922da11')
F('nt_lineup', 'nights', 'The Nights & enemies tab', 'done', 'Your ask: "List every night and the enemies that come with them include special nights too" and "a model preview of the enemy and list what it does and what its attacks do, their full stats". A new tab: nights 1-40 (waves, health, speed, who rises with new ones marked, boss nights, hound nights, what else can come) and 55 enemies, each photographed in the game with its numbers read from it there.', since='922da11')
U('mv_summoner', t='Summoner: Void Strike, Pillar of the Void, Void Orbit', st='ready', since='b9a0788', what='Your picks (Dec 5): renamed for the dark purple. Void Orbit (Tier III): with the staff drawn, three orbs circle you; in a fight one at a time leaves the circle, flies to the nearest of the dead in reach and bursts on it, each fading back in 5 s later, one by one.',
  how='The Summoner at Tier III: draw the staff in a fight.', look='Purple orbs flying out one at a time, coming back one by one.')
F('cl_summonerpurple', 'classes', 'The Summoner in its robe\'s dark purple', 'ready', 'Your ask (Dec 5): "change the weapon and ability effect color from gold to dark purple to match the class color and armor" - everything, matched to the robe. The staff\'s glow and swing trail, its light bolt, Void Strike, the Pillar of the Void, the orbs, the heavy\'s beam and ring, the ultimate\'s ring, and the armour\'s sheen, mantle and embers. Its moves renamed (your picks) and the staff is the Void Staff. The Aetherial Host\'s wolves: see the purple ghosts below.',
  how='The Summoner at each tier: draw the staff, light and heavy attacks, the ultimate; look at the armour.', look='Dark purple everywhere gold was.', since='6d0c2c0')
F('ui_tallycentre', 'hud', 'The night\'s number centred under its label', 'ready', 'Your ask (Dec 5): "make the night number after the tally marks centered with the Nights survived text".',
  how='Look at the night counter past night 20.', look='The number centred under NIGHTS SURVIVED.', since='b9a0788')
INSTALLED = {'sha': NB51, 'date': '2026-12-05', 'label': 'The Easter eggs gone through (the Matriarch rises), hound nights every 5th night, night 5\'s boss, your knockdown and wind-blast picks, the Summoner in dark purple, the Void Orbit, the night number centred',
             'extra': 'The DLL and .asi from 922da11, the plugin, effects map, the Void Quarterstaff\'s looks and trail, the purple orb, Void Strike\'s and the Pillar\'s effects and their textures (old ones in Data\\_to_delete\\before_005fd2f, before_b9a0788).'}
INSTALLS[NB51] = '2026-12-05 02:22'
LATEST = dict(build=NB51, when='Dec 5, after midnight', title='The Easter eggs gone through; the Nights & enemies tab; your knockdown, wind-blast and Summoner picks', changes=[
    'Every Wonder Easter egg step played through: the Elixir\'s Matriarch could never rise - she does now; steps set out on arriving wait for the city to load.',
    'Hound nights: Death Hounds only, every 5th night from night 5, 2 waves then one more each time; night 5\'s boss comes (it never did).',
    'The knockdown was the Skeleton Reaper Berserker - a stagger now; the wind blasts were the Draman Brute - only below 30% health.',
    'The Summoner in its robe\'s dark purple; Void Strike, Pillar of the Void, Void Orbit; the Void Quarterstaff.',
    'Void Orbit\'s orbs fly at the dead one at a time and fade back in after 5 s.',
    'The night\'s number centred under NIGHTS SURVIVED.',
    'New tab: Nights & enemies - every night 1-40 and 55 enemies photographed with their numbers.',
])
KNOCK_ANSWER = [
    'The knockdown: the Skeleton Reaper Berserker (a Draugr-race skeleton in armour). Its Grave Sweep - every 7 s, 4.5 s once enraged - knocked you to the ground; seen in the game with the new tracer ("SWEPT", then "you are knocked down" the same instant). None of the enemies\' own Skyrim attacks carries a knockdown except the Hunting Ground King\'s sprinting swipes. Your pick: a stagger instead.',
    'The wind blasts: the Draman Brute\'s Ground Pound - a ring of eight shout-like wind bursts round it every 8 s. Your pick: only once it is below 30% health. It also casts a fear aura (Hysteria) on you up close.',
    'Both come as a city\'s seal guards, in Armored Champions nights and themed waves, and in the Easter egg dens - not in the ordinary night\'s crowd.',
]

# ---- Dec 5 morning: the night number after night 10, the Summoner's spectral beasts purple (built 1a6e068, not on his PC yet)
NB52 = '1a6e068'
U('ui_tallycentre', t='The night\'s number after night 10, centred under its label', st='built', since=NB52, what='Your asks (Dec 5): "make the night number after the tally marks centered with the Nights survived text" and "make the tally marks switch after night 10": ten nights of tally marks, then the number (it was after 20), centred under NIGHTS SURVIVED.',
  how='Tester\'s Kit: start night 11.', look='The number, not tally marks, centred under the label.')
F('cl_ghostcats', 'classes', 'The spectral cats and the Aetherial Host: purple ghosts', 'built', 'Your ask (Dec 5): "make the summoners Ethereal saber cats glow purple and are holographic see through like a ghost". The ghost glow is the robe\'s dark purple now (it was blue), spread from the outline over the whole body so it shows from every side (it lit only the edges), and the bodies more see-through (30%, was 38%). The same glow is on the Aetherial Host\'s three wolves and on the dead the Soulcaller\'s beam holds.',
  how='The Summoner\'s Tier III ultimate, and the Soulcaller: 20 souls for a cat. Walk round them.', look='Purple, see-through ghosts from every angle; no blue.', since=NB52)
SYSTEMS_CHECKED = NB52

# ---- Dec 5 morning: tests a later build replaced, cleared from To-do (his pick "Clear outdated ones"); each keeps what it said,
# the line in front says what replaced it
_GLINT = 'the weapon looks made subtle (Dec 4, 5547969): a thin edge glint and a blade ribbon on every swing - the old flames, mist, sparks and clouds are gone'
for _i, _by in (
    ('nov27_models', _GLINT), ('cw_layers', _GLINT), ('cw_tiers2', _GLINT), ('cw_realfire', _GLINT), ('cw_livingflame', _GLINT),
    ('cw_oneflame', _GLINT), ('cw_wandtip', _GLINT), ('cw_wandthin', _GLINT), ('cw_ssbolt', _GLINT), ('cw_sselements', _GLINT),
    ('cw_rapiershock', _GLINT), ('cw_ssnone_smooth', _GLINT), ('cb_trails', _GLINT), ('wd_looks', _GLINT), ('wd_docpicks', _GLINT),
    ('wd_javlook', _GLINT), ('rl_looks2', _GLINT), ('tb_legendlook', _GLINT), ('tb_lookpicks', _GLINT),
    ('nov27_tablet', 'the Storm (tb_storm2, tb_storm3): the Tablet no longer turns a wheel'),
    ('tb_new11', 'your final lineup (tb_final) and the three cut (tb_cut3)'),
    ('fl_holy', 'the nova burst and the cork flame (fl_cork)'),
    ('fl_rest', 'the same burst, tested as "Every flask burns with the cork flame"'),
    ('ui_uses', 'the uses bar over the health bar (ui_uses2)'),
    ('cw_radiant', 'the Pillar of the Void (Dec 5) - tested with the Summoner\'s moves'),
    ('ar_ssbody', 'the Spellsword\'s Elven set (ss_newset)'),
    ('st_build', 'the build named at the top right of the page, every build'),
):
    _f = next(f for f in FEATURES if f['id'] == _i)
    U(_i, st='replaced', what='Replaced by ' + _by + '. Before: ' + _f['what'])

# ---- Dec 5 midday: your video and pictures - the altar's prompt and grass, the controller in the Tab menu, Settings with a Save,
# Quick Revive's fall, the underwear reshaped and his to match (build NB53, with NB52's night number and purple ghosts)
NB53 = 'a4adbde'
DECIDED[:0] = [
    dict(when='2026-12-05', sys='armour', q='Her top\'s upper edge: which curve instead of the straight line?', pick='Sweetheart', where='chat', done='Rounds up over each breast and dips between them; built and seen in the game.'),
    dict(when='2026-12-05', sys='armour', q='How high should the shorts\' waistband go?', pick='Up to the navel', where='chat', done='Built and seen in the game.'),
    dict(when='2026-12-05', sys='altars', q='Grass grows up through the Echo Altar floors: which fix?', pick='Raise the altars - "but make it look good and no floating alters"', where='chat', done='The platform 40 higher on a sloping stone skirt into the ground, at every altar; seen at Riverwood.'),
    dict(when='2026-12-05', sys='menu', q='Settings, with the new Save button: backing out with changes unsaved?', pick='Ask: Save or Discard', where='chat', done='Built and checked in the game.'),
    dict(when='2026-12-05', sys='stability', q='The old tests a later build replaced?', pick='Clear outdated ones', where='chat', done='27 marked "Replaced by a later build"; passes now carry over between builds while a feature is unchanged.'),
]
F('al_prompt', 'altars', 'The Echo Altar\'s prompt on its stone only', 'passed', 'Your video (Dec 5): "the echo alter pop up shows when looking at the floor base. It should only show when looking at the center stone" - at every altar. The altar you commune with is now only an unseen solid round its heart stone; the platform under it is a piece of its own, with no prompt. Checked by Claude in the game at Riverwood: looking at the floor, nothing; at the stone, "Echo Altar".',
  how='Walk onto any Echo Altar; look at the floor, then the stone.', look='The prompt only while the crosshair is on the stone.', since=NB53)
F('al_grass', 'altars', 'The altars raised out of the grass', 'passed', 'Your note (Dec 5): "there is also grass poking through the echo alter base can you fix that for all the echo alters" - your pick: "Raise the altars ... but make it look good and no floating alters". Every altar\'s platform stands 40 higher on a sloping stone skirt that runs into the ground; its stone, the floating rocks, the lights, the freed beam and runes rise with it; the walk up is still a gentle ramp. Seen by Claude at Riverwood: no grass on the floor, the skirt in the ground.',
  how='Look at an altar in a grassy city (Riverwood, Falkreath); walk up onto it.', look='No grass through the floor; the altar sits in the ground, nothing floating; no snag walking up.', since=NB53)
F('ui_tabfix', 'menu', 'The Tab menu answers the controller, keys and mouse', 'ready', 'Your video (Dec 5): "I am unable to select my map, inventory, magic, or skills menus with controller ... It also won\'t let me close the nav menu". Found: since your Dec 3 pick the Tab menu is Dear Diary\'s, but the game still took it for our own ring and kept every key, button and click from it - the controller, the keyboard and the mouse alike. Also found in the log: opening a menu from the controller sets the cursor, which counted as moving the mouse - the controller was switched off for three seconds. Both fixed: the menu gets its input, and a menu opening is not the mouse. Checked by Claude in the game: Esc closes it now (before this, it stayed stuck open); picking each with the controller is yours to try.',
  how='Controller: open the Tab menu, pick each of the four and back out; the same with the keyboard and the mouse.', look='Each opens; B / Circle closes it; no cursor popping up.', since=NB53)
F('ui_lt', 'menu', 'The left trigger and the cursor (in the log)', 'ready', 'Your note (Dec 5): "when I hold left trigger on the controller the mouse cursor pops up and it lets me use my mouse but I can\'t click anything and my keyboard is unresponsive". The can\'t-click and dead keyboard were the Tab menu fix above. For the cursor: the log now says each squeeze of the left trigger and what the game switched to - if it still happens, it shows what did it (DualSenseX can drive the mouse from the controller too).',
  how='Hold the left trigger in play and in a menu.', look='No cursor; if one comes up, tell me - the log has it.', since=NB53)
F('set_save', 'menu', 'Settings: a Save button', 'passed', 'Your ask (Dec 5): "make sure the settings sliders and selections actually change in the game ... add a save button for any changes made in the settings so it actually applies" - your pick for leaving unsaved: "Ask: Save or Discard". A change shows at once with a mark by it and waits for SAVE CHANGES (X / Square, X on the keyboard, or a click), which puts them all into the game together and writes Skyrim\'s own into SkyrimPrefs.ini; backing out with changes asks SAVE or DISCARD. Checked by Claude: changed, discarded, saved and put back. Also: the difficulty is set in the game itself on save (not only its file), and the Compass switch now works on our compass. The ones marked RESTART still need a restart.',
  how='Settings: change the frame cap and brightness; back out; then save.', look='The question when backing out; after SAVE the frame cap and brightness change at once.', since=NB53)
F('qr_down', 'combat', 'Quick Revive downs you, then revives you', 'passed', 'Your ask (Dec 5): "the quick revive perk should make it so the player gets downed like they would in co-op then get revived from the perk ... the drain bar and the revive bar then the player gets back up. Make sure this actually works and doesn\'t glitch or load a save in the middle of being revived". Alone or in a party: YOU ARE DOWN, the bar draining a moment, then QUICK REVIVE IS REVIVING YOU with its bar (5 s), and up at full health with a breath of safety. Nothing hits you while you\'re down; no save is loaded; loading a save mid-way ends it cleanly. Checked by Claude in the game (solo).',
  how='Hold the Quick Revive Draught and fall in a night.', look='The co-op down screen, the revive bar, up again; the draught\'s slot empty after.', since=NB53)
F('uw_dec5', 'armour', 'Her underwear: sweetheart top, no nipple shape, shorts to the navel', 'passed', 'Your pictures (Dec 5): "I can still see the nipple indent and instead of making a hard line across the top ... make it a curve and raise the shorts part higher up". The top\'s edge is a sweetheart curve (your pick), the cups a smooth dome (the body\'s nipple sliders too, spread over the cup), and the shorts\' waistband at the navel (your pick). Seen by Claude in the game on a female character.',
  how='A female character with nothing on: look front, side, back; try RaceMenu\'s breast and nipple sliders.', look='No nipple shape; the curved edge; the waistband at the navel.', since=NB53)
F('uw_male', 'armour', 'His underwear: shorts matching hers', 'ready', 'Your ask (Dec 5): "I also want the male underwear to match the female in style and color but just the bottom part ... the male doesn\'t need a top". HIMBO\'s body is open where its boxers are, so his shorts are the boxers\' own shape in our black linen, hemmed the same, on their bones and with their sliders; HIMBO\'s own boxers are hidden under them. Not seen by Claude in the game (the character on your PC is female).',
  how='A male character with nothing on.', look='Black linen shorts like hers; no prisoner boxers showing.', since=NB53)
U('ui_tallycentre', st='ready')
U('cl_ghostcats', st='ready')
INSTALLED = {'sha': NB53, 'date': '2026-12-05', 'label': 'Your video and pictures: the altar prompt on the stone, the altars out of the grass, the Tab menu answering, Settings with Save, Quick Revive\'s fall, the underwear, the night number after 10, the purple ghosts',
             'extra': 'The DLL and .asi from a4adbde, the plugin, the altar\'s platform and its new solid, the underwear meshes, sliders and textures (old ones in Data\\_to_delete\\before_ce954f1).'}
INSTALLS[NB53] = '2026-12-05 13:40'
LATEST = dict(build=NB53, when='Dec 5, midday', title='Your video and pictures: altars, the Tab menu, Settings, Quick Revive, the underwear', changes=[
    'The Echo Altar\'s prompt shows only on its stone, at every altar.',
    'Every altar raised out of the grass on a stone skirt into the ground.',
    'The Tab menu answers the controller, keys and mouse again (it was being kept from all three).',
    'Settings: changes wait for SAVE; backing out asks Save or Discard; the difficulty and compass switch take effect.',
    'Quick Revive: down as in co-op, the revive bar, then up - no save loaded.',
    'Her top a sweetheart curve with no nipple shape, the shorts to the navel; his shorts to match.',
    'The night number after night 10; the Summoner\'s ghost cats and Aetherial Host purple and see-through.',
])
SYSTEMS_CHECKED = NB53

# ---- Dec 5 afternoon and evening (you away, about 8 hours): our own grass guard and the altars back down, the flasks thrown
# with an aim, the cloak's embers, Skyrim's own swing, the HUD's XP and night number, the scythe, the trial ring, the armour's
# shimmer, the Alchemist in green, the altar with the D-pad, every trial after the first moved, the crash, every look checked
NB54 = 'badab1f'
DECIDED[:0] = [
    dict(when='2026-12-05', sys='world', q='Our own grass blocker: keep grass out of which objects?', pick='Only our mod\'s objects', where='chat', done='Built: no grass inside an Echo Altar, its Echo Stone or a Tablet\'s plinth, at every one; the altars back on the ground. Seen in the game.'),
    dict(when='2026-12-05', sys='flasks', q='The flasks feel like daggers: how should a throw work?', pick='Both - tap to toss, hold to aim an arc', where='chat', done='A tap tosses it ahead; held, an arc of dots and a ring where it lands; the bottle spins, bursts in its element and leaves a pool. Seen in the game.'),
    dict(when='2026-12-05', sys='classes', q='The Alchemist\'s colour: which green?', pick='Deep forest', where='chat', done='The armour\'s shimmer, the HUD and the class colour; seen in the game.'),
    dict(when='2026-12-05', sys='armour', q='The armour aura: what should it be?', pick='Skyrim\'s enchant shimmer, in the class colour, on the armour only', where='chat', done='Built from Skyrim\'s own enchanted-armour shader at three strengths; seen in the game.'),
    dict(when='2026-12-05', sys='classes', q='(your note, 15:08) "the hand placement on the scythe should be further down the handle"', pick='Lower on the haft', where='chat', done='The scythe sits 24 further up in the hands, so they hold it lower down; both views, seen in the game.'),
]
F('gg_grass', 'world', 'Our own grass guard: no grass inside our objects', 'passed', 'Your ask (Dec 5): our own fix for grass growing through things - your pick: only our mod\'s objects. As Skyrim lays a cell\'s grass out, we take away every blade standing inside an Echo Altar, its Echo Stone or a Tablet\'s plinth - at every one in Skyrim - and keep the rest. A cell is cleared when it next loads. If another grass mod has changed the same place in the game, ours stands aside and says so in the log. Checked by Claude in the game: the altars at Riverwood and Falkreath clear, grass right up to their edge.',
  how='Look at an Echo Altar in a grassy city (Riverwood, Falkreath) and a Tablet.', look='No grass through the platform or the stones; grass right up to the edge.', since=NB54)
U('al_grass', st='replaced', what='Replaced by "Our own grass guard" (Dec 5): the altars are back on the ground as they were. Before: ' + next(f for f in FEATURES if f['id'] == 'al_grass')['what'])
F('al_dpad', 'altars', 'The Echo Altar with the D-pad: tabs left and right, rows up and down', 'ready', 'Your ask (Dec 5): the altar\'s menu all on the D-pad - left and right always change the tab; up and down move the rows, and in the Brews row one brew at a time, then on to the next row. Checked by Claude with controller presses sent to the game; the feel on your controller is yours to test.',
  how='Controller: open an Echo Altar; left and right through the tabs; up and down through every row, Brews too.', look='One step per press; left / right only change the tab; Brews one at a time.', since=NB54)
F('ui_stick5', 'menu', 'Menus: one step per press after the Tester\'s Kit', 'ready', 'Your note (Dec 5): after the Tester\'s Kit one press of the D-pad moved five or more rows. The left stick was read as still pushed after a menu closed and kept stepping; it is now read straight from the controller and let go whenever a menu opens or closes.',
  how='Controller: take the Tester\'s Kit, then open the altar, the Tab menu and Settings; press each direction once.', look='One row per press everywhere.', since=NB54)
F('fl_throw', 'flasks', 'Flasks thrown: tap to toss, hold to aim', 'ready', 'Your note (Dec 5): the flasks felt like daggers - your pick: both. A tap tosses the flask ahead; held a moment, an arc of dots in its colour shows where it flies and a ring where it lands; let go to throw it there. The bottle spins on its way. Checked by Claude in the game (the arc, the ring, the fire flask\'s burst); the feel is yours to test.',
  how='Alchemist with flasks: tap the throw; then hold it, aim, let go - each flask.', look='The arc and the ring while held; a spinning bottle landing on the ring.', since=NB54)
F('fl_burst2', 'flasks', 'Every flask bursts in its element and leaves a pool', 'ready', 'Your note (Dec 5): no explosion on impact, and only the holy and void flasks showed anything (and those broken). Every flask now bursts in its own element where it lands - a flash, sparks, a ring along the ground - and leaves a pool of its colour for a few seconds. The void flask\'s cloud is the shadowfire puff. Checked by Claude in the game for the fire flask; the rest built the same way.',
  how='Throw each of the six flasks at the ground and at the dead.', look='Each its own colour of burst and a pool where it landed.', since=NB54)
F('fl_hold2', 'flasks', 'Flasks held the right way up', 'passed', 'Your note (Dec 5): sometimes held upside down. In first person both hands now hold the flask upright by its belly. Checked by Claude in the game, both hands.',
  how='First person: draw a flask in each hand.', look='Both upright, cork at the top.', since=NB54)
F('fl_cork2', 'flasks', 'The cork flame only on the Fire Flask', 'passed', 'Your note (Dec 5): fire above every cork. The flame now burns only above the Fire Flask\'s cork. Checked by Claude in the game.',
  how='Draw each flask.', look='Fire above the Fire Flask\'s cork only.', since=NB54)
U('fl_cork', st='replaced', what='Replaced by "The cork flame only on the Fire Flask" (Dec 5).')
U('lt_cloak', st='ready', since=NB54, t='The Dragonborn Cloak: embers trailing behind you', what='Your note (Dec 5): fire embers that trail softly behind you. 48 small embers live in the world round you, rising and flickering; as you move they are left behind and drift after you, never in front of your eyes. Checked by Claude in the game, walking and running.',
  how='Wear the cloak; stand, walk and run at night.', look='Warm sparks rising round you and trailing softly behind as you move.')
F('wfx_off', 'combat', 'Skyrim\'s own swing - our trails gone', 'passed', 'Your ask (Dec 5): remove our swing trails and use Skyrim\'s. Our trails are off on every weapon and the "Weapon trails" setting is gone; what you see on a swing is Skyrim\'s own. Checked by Claude in the game.',
  how='Swing every class weapon.', look='No streak of our own behind the swing.', since=NB54)
for _i in ('wfx_trails', 'cb_trails'):
    U(_i, st='replaced', what='Replaced by "Skyrim\'s own swing - our trails gone" (Dec 5).')
F('ui_xp', 'hud', 'The XP pop-up at the right, middle of the screen', 'passed', 'Your ask (Dec 5): the XP pop-up moved to the middle of the screen at the far right. Experience\'s own messages are turned off (its settings file kept in Data\\_to_delete\\before_dec5_experience); ours shows "+N XP" at the right edge, half way down, adding up gains close together and fading. Checked by Claude in the game: a trial\'s +40 XP shown.',
  how='Kill a few of the dead in a row.', look='"+N XP" at the far right, half way down, adding up, then fading.', since=NB54)
F('hd_nightshow', 'hud', 'The night counter shows again', 'passed', 'Your note (Dec 5): the night counter was invisible. It shows from the moment you have a class: "0" before the first night, then the tally. Checked by Claude in the game.',
  how='Start or load; look at the top of the screen before and after a night.', look='The night counter always there.', since=NB54)
F('cw_scythe5', 'classes', 'The Shadowflame Scythe: purple flaming blade, held lower', 'passed', 'Your notes (Dec 5): a purple flaming blade, and "the hand placement on the scythe should be further down the handle". The blade burns with a ribbon of violet flame along its edge, fuller at each tier; your hands hold the haft lower down. Checked by Claude in the game, both views.',
  how='The Alchemist\'s scythe at base, I, III and Legendary, first and third person.', look='Violet fire along the blade; hands lower on the haft.', since=NB54)
F('cw_scythemoves', 'classes', 'The scythe\'s abilities and its card', 'ready', 'Your note (Dec 5): its abilities broken and "undefined" on its description. Every ability\'s look now draws (they called looks the game never drew: now each is a real 3D effect - Reaping Arc\'s impact, Shadowfire Eruption\'s spires, the Philosopher\'s pillar). The card\'s "undefined" was a number the card read after we had cleared it. Checked by Claude in the game: the Black Pyre\'s purple spires.',
  how='Alchemist: use each scythe ability; open the scythe\'s card.', look='Each ability its own effect; no "undefined" on the card.', since=NB54)
F('al_ring3', 'altars', 'The trial ring: soft blue, along the ground', 'passed', 'Your ask (Dec 5): a soft blue ring that doesn\'t go through things. The ring now follows the ground and paths round it, one unbroken line, softer and wider; where a wall or rock stands on it that part goes dark instead of running through. Checked by Claude in the game.',
  how='Start a trial with a ring in a city.', look='A soft blue line on the ground; nothing going through walls.', since=NB54)
F('ar_shimmer', 'armour', 'The armour aura: Skyrim\'s enchant shimmer', 'passed', 'Your pick (Dec 5): Skyrim\'s enchant shimmer in the class colour, on the armour only. At Tier I, II and III each worn set piece glows faintly with Skyrim\'s own enchanted-armour shimmer in your class colour; nothing on your skin, hair or weapon. Checked by Claude in the game.',
  how='Each class set at Tier I, II and III.', look='A faint shimmer on the armour only, in the class colour.', since=NB54)
F('cl_green', 'classes', 'The Alchemist in deep forest green', 'passed', 'Your pick (Dec 5): Deep forest. The Alchemist\'s armour shimmer, HUD and class colour are deep forest green. Checked by Claude in the game.',
  how='Play the Alchemist.', look='Deep forest green wherever the class colour shows.', since=NB54)
F('ar_wrists', 'armour', 'The Alchemist\'s wrists show', 'passed', 'Your note (Dec 5): the Alchemist\'s wrists were invisible. The chest piece and the gloves both claimed the forearms, so the game hid one; the chest piece now leaves them to the gloves. Checked by Claude in the game (Tier III, third person).',
  how='The Alchemist\'s set at each tier, first and third person.', look='Wrists and forearms all there.', since=NB54)
F('al_spots', 'altars', 'Every trial after the first in an open place to fight', 'ready', 'Your ask (Dec 5): every trial after the first, in every city, moved somewhere good to fight - not a door or a porch. Each was searched for in the game: flat open ground, away from doors, roofs and porches, apart from the other trials, near enough to walk to. 34 of the 40 moved; six had no better ground near their named place and stay where they were: Whiterun\'s Temple of Kynareth, Windhelm\'s Grey Quarter, Markarth\'s Temple of Dibella and Hall of the Dead, Riften\'s Ratway gate and Winterhold\'s Ranmir\'s house.',
  how='In each city, start the second, third and fourth trials.', look='Each in open flat ground, room to fight, no door or porch.', since=NB54)
F('fx_audit5', 'classes', 'Every weapon, spell and ability look checked', 'passed', 'Your ask (Dec 5): a full check of every weapon, spell, ability, look and impact. Found: many looks called a kind of effect the game never draws (flat cards) - nothing showed. Every one now uses a real 3D effect of its element. Checked by Claude in the game for the Black Pyre, the Summoner\'s Pillar of the Void, the Destruction storm, the Spellsword\'s pillar and the fire flask.',
  how='Use each class\'s moves and spells.', look='Every move shows its effect.', since=NB54)
F('st_crash5', 'stability', 'The crash (Dec 5, 13:59)', 'ready', 'Your note (Dec 5): a crash. The crash log points inside the game\'s own drawing threads with no line of ours on it, so no sure cause. Two suspects are gone: the fading arcs and the copying of those flat-card looks (none are used now). If it happens again, send me the newest crash log.',
  how='Play a few nights as usual.', look='No crash; if one comes, the crash log from Documents\\My Games\\Skyrim Special Edition\\SKSE.', since=NB54)
DECIDED[:0] = [
    dict(when='2026-12-05', sys='combat', q='Night enemies: what should killing or fighting them stop giving you?', pick='Both - no kill XP and no skill gains', where='chat', done='Built: the dead give 0 XP, and no skill rises from striking them, being struck by them or anything used at night.'),
    dict(when='2026-12-05', sys='altars', q='If the dead give nothing, where should your levels come from?', pick='Trials and freeing cities', where='chat', done='Built: each trial and each city freed gives XP.'),
    dict(when='2026-12-05', sys='hud', q='Keep the XP pop-up for whatever XP you still get?', pick='Keep it', where='chat', done='Kept at the far right, half way down.'),
    dict(when='2026-12-05', sys='altars', q='How many levels should freeing one city give?', pick='About 2 levels a city', where='chat', done='Built: two fifths of the level you are on for each of the 4 trials and the freeing.'),
    dict(when='2026-12-05', sys='altars', q='How should that split between the trials and the freeing?', pick='Even', where='chat', done='Built: the same for each trial and the freeing.'),
]
F('xp_dead', 'combat', 'The dead give no XP and no skill gains', 'ready', 'Your ask (Dec 5): "i want the night enemies to not drop any XP or skills experience i think it will make getting levels way too quickly" - your pick: both. Every kind the night raises gives 0 XP, and no skill rises from striking them, being struck by them, or anything you use while a night is on (checked in the game: the skill gains held back). Should Experience give a kill XP anyway, it is taken back the moment it arrives.',
  how='Fight a night; watch your skills and the XP bar.', look='No "+XP" from kills; no skill going up during the night.', since=NB54)
F('xp_trials', 'altars', 'Trials and freeing a city give XP: about 2 levels a city', 'passed', 'Your picks (Dec 5): levels from the trials and freeing cities, about 2 levels a city, split even. Each of a city\'s four trials and its freeing gives two fifths of the level you are on, through Experience - its bar and level-up as usual, and our "+N XP" at the right. Checked by Claude in the game: Hold the Light at Riften gave +40 (two fifths of the 100 level 1 needs).',
  how='Finish a trial; free a city.', look='"+N XP" at the right each time; about two levels over a whole city.', since=NB54)
F('ui_swap', 'menu', 'Play fully on keyboard and mouse or the controller, swapping by itself', 'ready', 'Your ask (Dec 5): "I should be able to play fully with my keyboard and mouse and if I start using a controller it will switch automatically for me to play fully with controller everything should work on both" (your DualSense through Steam Input). Found: after any mouse or key use the controller was shut out for up to three seconds and the press that should have taken it back was thrown away; and squeezing the left trigger nudged the cursor, which threw the game back to the mouse. Now the controller takes over the instant it is really used - any button, the D-pad too, a trigger or a stick past half way - and that very press goes through; a key, a click or a real mouse move takes it straight back (tiny cursor nudges while you hold the controller are ignored). Menus, the cursor and the button prompts follow whichever you used last. Not tested with a real controller by Claude - yours to test; if anything still doesn\'t answer, tell me where and the log will show why.',
  how='Play with the controller (move, fight, flasks, the Tab menu, an Echo Altar, the map); then pick up the mouse and keys and do the same; swap back and forth, in play and with a menu open.', look='Whichever you touch works at once, everything on both; the prompts and the cursor follow.', since=NB54)
INSTALLED = {'sha': NB54, 'date': '2026-12-05', 'label': 'While you were away: our own grass guard, flasks thrown with an aim, the cloak\'s trailing embers, Skyrim\'s own swing, the XP pop-up and night counter, the scythe, the soft blue ring, the shimmer and the Alchemist\'s green, the D-pad altar, the trials moved, no XP from the dead, the controller swap',
             'extra': 'The DLL and .asi from badab1f, the plugin, the flask, cloak, scythe, ring and armour shimmer files, and Experience\'s files (its messages off; the dead give 0 XP). What each replaced is in Data\\_to_delete\\before_<build>.'}
INSTALLS[NB54] = '2026-12-05 19:58'
LATEST = dict(build=NB54, when='Dec 5, evening', title='While you were away: grass, flasks, the cloak, the HUD, the scythe, the ring, the armour, the trials', changes=[
    'Our own grass guard keeps grass out of every altar, Echo Stone and Tablet plinth; the altars back on the ground.',
    'Flasks: tap to toss, hold to aim an arc; a spinning bottle, its element\'s burst and a pool; held upright; the cork flame only on fire.',
    'The Dragonborn Cloak\'s embers trail softly behind you.',
    'Our swing trails gone - Skyrim\'s own swing.',
    'The XP pop-up at the far right, half way down; the night counter shows again.',
    'The scythe: violet fire on the blade, held lower, its abilities\' looks drawn, no "undefined".',
    'The trial ring soft blue along the ground, nothing through walls.',
    'Armour: Skyrim\'s enchant shimmer in the class colour; the Alchemist deep forest green; the wrists back.',
    'The altar menu all on the D-pad; one step per press after the Tester\'s Kit.',
    'The dead give no XP and no skill gains; each trial and each city freed gives XP - about 2 levels a city.',
    'Keyboard and mouse or the controller, swapping by itself the instant you use one - every press goes through, nothing shut out.',
    'The second, third and fourth trials in every city moved to open flat ground near their named places (34 of 40; six had nowhere better and stay).',
])
SYSTEMS_CHECKED = NB54


# ---- Dec 6 (you away from 14:25): the crash, keyboard and mouse, the scythe and the balance, flasks, armour, the HUD, icons, the
# ring, the map, Felldir trimmed and speaking at dark altars
NB55 = '4135643'
DECIDED[:0] = [
    dict(when='2026-12-06', sys='hud', q='(your note, 13:34) the menu text background "looks like a bunch of lines"', pick='One smooth black gradient', where='chat', done='Built (08c7bdc): every text backing is one soft mesh fading smoothly; seen in the game.'),
    dict(when='2026-12-06', sys='flasks', q='The flasks\' bursts: what should they look like?', pick='Skyrim\'s own spell explosions, each its element\'s', where='chat', done='Built (5610f0b): Fireball\'s blast, the frost burst, the lightning rune with bolts, the poison cloud, the sun\'s light, the dark.'),
    dict(when='2026-12-06', sys='flasks', q='The corks: one look for all?', pick='Each cork shows its own element', where='chat', done='Built (5610f0b): flame, frost-mist, arcs, sunlight, green wisps, void smoke.'),
    dict(when='2026-12-06', sys='combat', q='Class weapons and tiers: how should damage scale?', pick='A full balance pass - on the night a tier opens, light 2 hits, heavy 1', where='chat', done='Built (8cf9ab5): a class weapon\'s blow is sized to the night its tier opens and falls behind gently until the next tier.'),
    dict(when='2026-12-06', sys='armour', q='The armour shimmer "looks like green paint" - what instead?', pick='A slow flowing magic ripple', where='chat', done='Built (0290e60).'),
    dict(when='2026-12-06', sys='hud', q='The kit, Armory and Dragon Glider icons: what style?', pick='Painted, like the menu art', where='chat', done='Built (aeb3d1e, tools/paintedicons.py).'),
    dict(when='2026-12-06', sys='felldir', q='Felldir\'s Talk is too much: how to cut it?', pick='One short list, no topics; keep the main story and Felldir\'s own story', where='chat', done='Built (77e4280): 18 questions, four at a time, new first; 131 answers out of the mod.'),
    dict(when='2026-12-06', sys='felldir', q='His whispers: which to cut?', pick='The 20 "step done" lines', where='chat', done='Built (77e4280): the quest strip shows the step done instead.'),
    dict(when='2026-12-06', sys='felldir', q='Lines before an altar is freed?', pick='Next-trial hints, said on their own as you come near; voiced', where='chat', done='Built (77e4280): five lines; Slay the Undead voiced - ElevenLabs ran out of credits (11 left), the other four show as subtitles until it renews.'),
]
F('ui_softbg', 'hud', 'Text backgrounds: one smooth black gradient', 'passed', 'Your note (Dec 6): the text backing looked like a bunch of lines. Every backing behind our words (menus, the question box, the night counter, the altar) is now one soft shape fading smoothly to nothing. Checked by Claude in the game.',
  how='Open the main menu, an Echo Altar and a question box.', look='A smooth soft black behind the words, no bands.', since='08c7bdc')
F('st_crash6', 'stability', 'The crash every play (Dec 4-6)', 'ready', 'Your note (Dec 6): "the crashes are a big issue they happen everytime I play". The crash logs all pointed at one of the dead being read by the game after we had deleted it. Now a body is deleted only once nothing of the game still holds it (no movement, no combat, not processed); one held longer than 10 minutes is left disabled instead. Every summon, egg spirit and corpse goes through the same safe path. Claude played nights since with no crash.',
  how='Play several nights as usual - kill lots, let corpses pile up.', look='No crash. If one comes, send the newest crash log from Documents\\My Games\\Skyrim Special Edition\\SKSE.', since='c8876d9')
U('st_crash5', st='replaced', what='Replaced by "The crash every play (Dec 4-6)".')
F('in_kbm6', 'menu', 'Keyboard and mouse answer again after the controller', 'ready', 'Your note (Dec 6): after the controller nothing on the keyboard worked but TK Dodge. Skyrim\'s own "ignore the keyboard and mouse" switch stayed on once a controller was used; it is now turned off every frame, so keys always reach the game. Checked by Claude: W, Enter and Tab work after the controller.',
  how='Play with the controller, then put it down and use the keys and mouse (moving, attacking, menus); swap back and forth.', look='Both work at once, every time.', since='da81350')
F('in_dpadhold', 'menu', 'The D-pad no longer scrolls on forever', 'ready', 'Your note (Dec 6): the D-pad kept scrolling in the inventory. A bump of the mouse while a D-pad button was held switched to keyboard and mouse, and Skyrim never heard the button let go. The mouse no longer takes over while any controller button is held. The Tab menu\'s cursor is now written to the log each time it changes, to find why it disappears on its entries.',
  how='Controller: scroll the inventory with the D-pad, with the mouse resting on the desk. Keyboard and mouse: open the Tab menu and point at each entry.', look='One step per press. (If the cursor still vanishes on the Tab menu, send the log.)', since='77e4280')
F('hd_questmark', 'hud', 'The quest mark like Skyrim\'s', 'ready', 'Your note (Dec 6): the compass and quest icons should look like Skyrim\'s quest mark. The compass, the mark over the target in the world and the map now draw Skyrim\'s notched arrowhead, pale with a dark edge.',
  how='Look at the compass and the world map with a quest target.', look='Skyrim\'s own kind of quest arrow.', since='da81350')
F('fl_spellburst', 'flasks', 'Each flask bursts in Skyrim\'s own spell explosion', 'ready', 'Your pick (Dec 6): Fireball\'s blast, the frost burst, the lightning rune with three bolts, the poison cloud, the sun\'s light, the dark - sized to the flask\'s reach.',
  how='Throw each flask.', look='Each its own Skyrim spell explosion.', since='5610f0b')
F('fl_corks3', 'flasks', 'Every cork shows its own element', 'ready', 'Your pick (Dec 6): flame on the Fire Flask, frost-mist, arcs, sunlight, green wisps and void smoke on the others.',
  how='Draw each flask, first and third person.', look='Each cork alive in its own element.', since='5610f0b')
U('fl_cork2', st='replaced', what='Replaced by "Every cork shows its own element" (Dec 6).')
F('cw_scythe6', 'classes', 'The Shadowflame Scythe: violet fireballs and pillars', 'ready', 'Your notes (Dec 6): light attack fires a Shadowflame fireball, heavy raises pillars of hyper-real purple fire, the burn purple, the card\'s "undefined". Every light swing (Tier I+) looses a ball of Skyrim\'s own fire in violet that seeks the nearest of the dead and bursts; the heavy (Tier II+) raises five columns of violet fire for 5 s, the great eruption a ring of them; its burn no longer ends in an orange fire death; the card reads in full. Claude saw the ball and the pillars made in the game.',
  how='Alchemist, scythe at Tier I, II and III: light swings with and without hitting; heavy swings; read the card.', look='A violet fireball every light swing; five violet fire columns on a heavy; purple burn; no "undefined".', since='8cf9ab5')
U('cw_scythemoves', st='replaced', what='Replaced by "The Shadowflame Scythe: violet fireballs and pillars" (Dec 6).')
F('bal_tiers', 'combat', 'Balance: class weapons sized to the night their tier opens', 'ready', 'Your pick (Dec 6): a full pass, "light 2, heavy 1". On the night a tier opens (I night 3, II night 7, III night 12, Ascend 18) a light blow takes about half of one of the dead with Skyrim\'s own hit on top - two to kill - and a heavy all of it. As the nights go on and the dead get tougher it falls behind gently (to about 3-4 light hits) until the next tier puts it back. Enemy health grows about 2x by night 5, 3.5x by 10.',
  how='Fight the night a tier opens and a few nights after.', look='About 2 light hits or 1 heavy to kill on the night it opens; never one-shotting, never a slog.', since='8cf9ab5')
F('ar_ripple', 'armour', 'The armour: a slow flowing magic ripple', 'ready', 'Your pick (Dec 6): the shimmer looked like green paint. Now a trace of colour with Skyrim\'s enchant texture flowing slowly up the armour, a soft swell every 3 seconds and a faint breathing rim.',
  how='Each class set at Tier I, II and III.', look='A slow ripple of magic over the armour, not paint.', since='0290e60')
U('ar_shimmer', st='replaced', what='Replaced by "The armour: a slow flowing magic ripple" (Dec 6).')
U('lt_cloak', st='ready', since='5610f0b', what='Your note (Dec 6): no wall of particles behind you when running. Each ember stays where it is born and fades once you leave it behind - shorter-lived while running - and new ones keep coming off you.',
  how='Wear the cloak; stand, walk and run at night.', look='Embers rising off you; behind you only a short fading trail, never a wall.')
F('ui_painted', 'altars', 'Painted icons: the kit, the Armory and the Dragon Glider', 'ready', 'Your pick (Dec 6): painted, like the menu art. The kit\'s weapon, spells, conjurings, armour and flasks, the Your Kit and Armory tabs and the Dragon Glider row each have a small lit, brush-grained painting (a shield, crossed swords on a shield, a sword, a flame, a rune ring, a helm, a green flask, a dragon\'s wing).',
  how='Open an Echo Altar: Your Kit, the Armory and the Dragon Glider row.', look='Full-colour painted icons in place of the white glyphs.', since='aeb3d1e')
F('al_ring4', 'altars', 'The trial ring: thin, light blue, on the ground', 'ready', 'Your note (Dec 6): the ring and the trial areas floated waist-high. The low haze that stood on the ring (it read as floating) is gone and its glow narrower: a thin light-blue line on the ground, half see-through. Claude checked it lies on the ground at Riverwood.',
  how='Start each trial in a city (the altar\'s ring, the Whisper\'s place, Hold the Light).', look='A thin half see-through light-blue line on the ground.', since='aeb3d1e')
U('al_ring3', st='replaced', what='Replaced by "The trial ring: thin, light blue, on the ground" (Dec 6).')
F('mp_oneicon', 'altars', 'One Echo Altar icon on the map', 'ready', 'Your note (Dec 6): one fast-travel icon, red while cursed and gold when freed, no second icon over it. Ours now covers Skyrim\'s own icon wholly (still clicked for fast travel).',
  how='Open the world map near a found city, cursed and freed.', look='One icon: red cursed, gold freed; clicking it fast-travels.', since='aeb3d1e')
F('fd_list', 'felldir', 'Felldir: one short list', 'ready', 'Your picks (Dec 6): less filler, more to the point. No topics: one list of 18 questions - the story\'s beats and Felldir\'s own story - opening as the story moves, four at a time, unasked first, straight under the header. 131 answers are out of the mod (kept in the repo\'s history).',
  how='Talk at a freed altar early and late in the story.', look='One short list, no topics; at most four questions.', since='77e4280')
U('fd_four', st='replaced', what='Replaced by "Felldir: one short list" (Dec 6).')
F('fd_dark', 'felldir', 'Felldir at a dark altar: the next trial', 'ready', 'Your picks (Dec 6): before an altar is freed, coming within 12 m of it, Felldir says one faint line on his own pointing at its next trial (Slay the Undead, the Whisper, Hold the Light, the Seals) or warning that its Dragon Priest is coming - once per city and step. Slay the Undead is voiced; the other four show as subtitles until your ElevenLabs credits renew (11 left).',
  how='Walk up to an altar not yet freed, at each trial step.', look='One faint line, with its subtitle, once.', since='77e4280')
U('fd_runes', what=next(f for f in FEATURES if f['id'] == 'fd_runes')['what'] + ' (Dec 6: he now also says a faint line at the dark altar - "Felldir at a dark altar".)')
F('fd_whcut', 'felldir', 'The "step done" whispers cut', 'ready', 'Your pick (Dec 6): the 20 whispers that said a wonder step was done are gone; the quest strip under the compass shows it.',
  how='Finish a step of your wonder quest.', look='No whisper after the step; the strip shows it done.', since='77e4280')
INSTALLED = {'sha': NB55, 'date': '2026-12-06', 'label': 'While you were away (Dec 6): the crash, keyboard and mouse, the scythe and the balance, flasks, armour, painted icons, the ring, the map, Felldir trimmed',
             'extra': 'The DLL and .asi from 4135643, the plugin, the flask, scythe-fire, ring and Felldir files. What each replaced is in Data\\_to_delete\\before_<build>.'}
INSTALLS[NB55] = '2026-12-06'
LATEST = dict(build=NB55, when='Dec 6, afternoon', title='While you were away: crashes, controls, the scythe, balance, flasks, icons, Felldir', changes=[
    'The crash every play: a body is deleted only once nothing of the game holds it.',
    'Keyboard and mouse always answer after the controller; the D-pad no longer scrolls on forever.',
    'The Shadowflame Scythe: violet fireballs on light, five violet fire pillars on heavy, purple burn, the card in full.',
    'Balance: class weapons sized to the night their tier opens - light 2 hits, heavy 1.',
    'Flasks burst in Skyrim\'s own spell explosions; every cork shows its element.',
    'Armour: a slow flowing magic ripple; the cloak\'s embers fade behind you, no wall when running.',
    'Smooth black text backings; Skyrim\'s quest mark on the compass and map; one Echo Altar icon on the map.',
    'Painted icons for the kit, the Armory and the Dragon Glider.',
    'The trial ring: thin, light blue, on the ground.',
    'Felldir: one short list of 18 questions; a faint line at each dark altar for its next trial; the "step done" whispers cut.',
])
SYSTEMS_CHECKED = NB55


# ---- Dec 6 evening: your answers (saves cleared, Felldir silent at dark altars) and the quality pass begun - one damage scale, one
# element style, every hit heard, the scythe's fire toned down, a night that stood still on a dragon
NB56 = '4634615'
DECIDED[:0] = [
    dict(when='2026-12-06', sys='start', q='Delete your old saves?', pick='All of them - and a save deleted in our Load menu is really deleted', where='chat', done='Your 24 saves and the 88 our menu had put aside moved to My Games\\Skyrim Special Edition\\_to_delete\\saves-2026-12-06; our Load menu now deletes for good (it asks first, No chosen).'),
    dict(when='2026-12-06', sys='felldir', q='The dark-altar lines without a voice?', pick='Remove all 5', where='chat', done='Felldir is silent at dark altars again.'),
    dict(when='2026-12-06', sys='combat', q='The quality pass for every weapon and spell: what should it include?', pick='One element style everywhere, every hit lands, one damage scale, a gallery to review - and abilities never all one look in another colour: each matches what it does', where='chat', done='Begun: the damage scale and the element impacts built; every hit heard; the gallery under way.'),
    dict(when='2026-12-06', sys='stability', q='What else should the polish cover?', pick='Stability soak, performance, the first hour, UI consistency', where='chat', done='Soak begun: one night-stall found and fixed (a dragon flown off).'),
]
F('bal_all', 'combat', 'One damage scale: weapons, spells, flasks and Tablet weapons', 'ready', 'Your pick (Dec 6): every weapon, spell and flask on one curve. On the night a tier opens (I night 3, II 7, III 12, Ascend 18 then every 6) a light blow or a cast takes just over half of one of the dead - two to kill - a heavy all of it, a flask\'s burst three quarters of every one it catches; a Tablet weapon sits a tier or two above your blade. As the dead get tougher each falls behind gently to three hits until the next tier. The dead\'s health: x1.5 by night 3, x2.6 by 7, x4 by 12, x6 by 18, x20 by 30. (The wonders stay above it all, as before.)',
  how='Fight with each weapon and spell on the night its tier opens, and a few nights later.', look='Two light hits or casts, one heavy, on its night; three a few nights on; never one-shots, never a slog.', since=NB56)
U('bal_tiers', st='replaced', what='Replaced by "One damage scale" (Dec 6, evening).')
F('fx_element', 'combat', 'One element style: Skyrim\'s own impact of each element', 'ready', 'Your pick (Dec 6): every class move, relic hit, nova and flask lands with Skyrim\'s own spell explosion of its element (real fire, frost, lightning, the Thu\'um\'s push, poison) and our sparks; the big glossy ball that sat in all of them (seen in the game, the weakest look) is gone - holy, arcane and shadowfire, which Skyrim has no explosion for, keep a brief small flash. Each ability keeps its own shape (a pillar, a chain, a ring), only the element\'s material is shared. Shadowfire pillars everywhere are the scythe\'s violet fire columns.',
  how='Use each class\'s light and heavy moves, the relics\' hits and the flasks.', look='Real Skyrim fire, frost, lightning on impact; no glossy ball; each move still its own shape.', since=NB56)
F('fx_hitsound', 'combat', 'Every hit heard', 'ready', 'Your pick (Dec 6, "every hit lands"): an element burst that had no sound of its own now plays its element\'s, quietly, never on top of a sound just played for it.',
  how='Hit the dead with the relics, Tablet weapons and class moves.', look='Each hit a soft sound of its element; nothing silent.', since=NB56)
F('cw_scythe7', 'classes', 'The scythe\'s fire no longer burns the screen white', 'ready', 'Seen in the game (Dec 6): the fireball and the pillars, many additive flames over one another, filled the screen with white. Each flame is a little under half as bright and the burst smaller; still Skyrim\'s fire in violet.',
  how='Alchemist, scythe Tier III: light and heavy close to the dead, third person.', look='Violet fire you can see through, no white screen.', since=NB56)
F('nt_dragonstall', 'nights', 'A night never stands still on a dragon', 'ready', 'Found in the soak test (Dec 6): a dragon mini-boss flew 20,000 away and the night stayed open forever with it "alive". After the stalled wave\'s wait it is set down near you and takes off again.',
  how='Fight nights with a dragon mini-boss.', look='The night always ends.', since=NB56)
F('st_loadcrash', 'stability', 'The crash on loading a save', 'ready', 'Found tonight (Dec 6): loading a save crashed in Skyrim\'s HUD code - our HUD wrote to Skyrim\'s HUD 40 ms after the world came up, with the loading screen still over it. It now waits until no loading screen is up and two seconds have passed. A save loaded cleanly after.',
  how='Load a save several times; die and let it reload.', look='No crash on loading.', since=NB56)
F('ui_savedel', 'start', 'Deleting a save deletes it', 'ready', 'Your ask (Dec 6): a save deleted in our Load menu is gone for good - the save, its SKSE file and Skyrim\'s backup. The menu asks first, No chosen.',
  how='Load menu: delete a save.', look='It disappears from the list and from Documents\\My Games\\Skyrim Special Edition\\Saves.', since=NB56)
U('fd_dark', st='replaced', what='Removed (Dec 6, your pick: "Remove all 5") - Felldir is silent at dark altars.')
INSTALLED = {'sha': NB56, 'date': '2026-12-06', 'label': 'The quality pass begun: one damage scale, Skyrim\'s own element impacts, every hit heard, the scythe\'s fire toned down, a dragon no longer stalls a night',
             'extra': 'The DLL and .asi from 4634615 and the scythe\'s fire files. Your saves are in My Games\\Skyrim Special Edition\\_to_delete\\saves-2026-12-06.'}
INSTALLS[NB56] = '2026-12-06'
LATEST = dict(build=NB56, when='Dec 6, evening', title='The quality pass begun: damage, element looks, sound, the scythe\'s fire', changes=[
    'Saves: yours cleared (moved to _to_delete); our Load menu\'s delete now really deletes.',
    'Felldir silent at dark altars again.',
    'One damage scale: weapons, spells, flasks and Tablet weapons - two light hits or casts, one heavy, on the night a tier opens.',
    'Skyrim\'s own impact of each element on every move, relic hit, nova and flask; the glossy ball gone; each move keeps its own shape.',
    'Every hit heard: a quiet sound of its element where there was none.',
    'The scythe\'s fireball and pillars no longer burn the screen white.',
    'A dragon flown off no longer holds a night open forever.',
    'A crash on loading a save fixed (our HUD waits for the loading screen to go).',
])
SYSTEMS_CHECKED = NB56


# ---- Dec 6, night: your answers (gallery, hit reactions, UI, soak; fps; our own spells) and what came of them
NB57 = 'f745781'
DECIDED[:0] = [
    dict(when='2026-12-06', sys='spells', q='Make our own spells from Skyrim\'s textures and ours instead of the spell mods?', pick='Everything ours - every spell, summons too', where='chat', done='Planned: the 34 combat spells first, then the summons; see "Our own spells" in Systems.'),
    dict(when='2026-12-06', sys='start', q='For 120+ fps: what should change?', pick='DLSS + Frame Generation, and lighter settings now', where='chat', done='Lighter settings made (shadows, grass, Screen Space GI, volumetric light): 77 to 91-94 fps at the same spot. DLSS waits on the Community Shaders Upscaling add-on (your steps).'),
]
DECISIONS += [
    dict(id='ui_skyrimmenus', sys='hud', q='UI consistency: checked every screen (Dec 6). Ours (Ember Tally): the pause menu, Settings, Load, the journal, the altar, the HUD, the map\'s cities panel (now in the same spaced capitals). Not ours: the Tab box (Tween Menu Overhaul), the inventory and the Mod Configuration pages (SkyUI), and the button bar under the map (Skyrim\'s). Make them match?',
         opts=[('fonts', 'Fonts only', 'Skyrim\'s own menu font swapped for our Philosopher everywhere (one font file, every menu, nothing else changes).'),
               ('full', 'Full Ember Tally', 'The Tab box and the inventory redrawn in our look like the journal - more work, the biggest change.'),
               ('leave', 'Leave them', 'They stay as they are.')]),
    dict(id='atonce', sys='nights', q='Frame rate with the night\'s crowd: night 12 put 54 of the dead on you at once (52 fps). Fewer at once, more waves?',
         opts=[('cap36', 'At most 36 at once', 'The same number each night, in more, shorter waves - steadier frame rate.'),
               ('cap45', 'At most 45 at once', 'A middle way.'),
               ('keep', 'Keep it as it is', 'The full crowd; DLSS Frame Generation carries it.')]),
]
# (Dec 6: "Everything ours" - the questions before the big build; 36 spells come from Mysticism and Apocalypse, 25 are ours already, 18 are Skyrim's own)
DECISIONS += [
    dict(id='sp_order', sys='spells', q='Our own spells: which ladders first? (79 spells in 21 ladders; 36 now come from Mysticism and Apocalypse)',
         opts=[('dest', 'Destruction first', 'Fire, Frost, Shock, Sun, Arcane, Walls, Storms - the ones you see most; then the touches, then the summons.'),
               ('touch', 'Spellsword touches first', 'The 15 touch spells (all Mysticism\'s today) - the smallest set, done fastest; then Destruction, then the summons.'),
               ('mods', 'The mods\' spells first', 'Only the 36 from Mysticism and Apocalypse, so the mods can come out soonest; Skyrim\'s own and ours after.')]),
    dict(id='sp_vanilla', sys='spells', q='Skyrim\'s own 18 spells (Firebolt, Fireball, Ice Spike, Chain Lightning, the walls, the atronachs): rebuild them too?',
         opts=[('ours', 'Rebuild them too', 'Every spell in our own look, matching the weapons - Skyrim\'s versions no longer used.'),
               ('base', 'Skyrim\'s as the base', 'Keep Skyrim\'s model and sound, add our element kit on top (impact, kill look, tier glow).'),
               ('keep', 'Leave them as Skyrim\'s', 'Only the mod spells are rebuilt.')]),
    dict(id='sp_names', sys='spells', q='Their names: the spells keep the names you know, or new ones in our world\'s words?',
         opts=[('keep', 'Keep the names', 'Firebolt, Throat of the World, Searing Grasp ... as now.'),
               ('new', 'New names', 'Each named for the Curse\'s world (I write a list for you to pick from).'),
               ('mix', 'New only for the mods\' ones', 'Skyrim\'s keep theirs; the 36 from the mods get our names.')]),
    dict(id='sp_streams', sys='spells', q='The held spells (Sunbeam, Daybreak, the three walls, Lightning Storm): keep them as streams you hold?',
         opts=[('hold', 'Keep them held', 'A stream or wall as long as you hold the button.'),
               ('burst', 'Cast and release', 'Each becomes one big cast: a beam that fires for a moment, a wall that stands a few seconds.')]),
    dict(id='sp_summons', sys='spells', q='The summons (40): what is ours about them?',
         opts=[('arrive', 'Our arrival and leaving', 'Skyrim\'s creatures; our own portal, rise from the ground and death burst for each ladder (the Dead from the earth, the Daedra through fire, the Dwemer in steam ...).'),
               ('look', 'Arrival plus a look on them', 'As that, and each wears its ladder\'s glow (the tier look, like the weapons), stronger at each rung.'),
               ('full', 'Our own creatures', 'New creatures built from Skyrim\'s meshes and textures - the biggest job by far.')]),
    dict(id='sp_preview', sys='spells', q='How you see them before they go in the game:',
         opts=[('ws', 'In the workshop first', 'Each spell as a 3D preview here to keep or redo, then built into the game.'),
               ('game', 'Straight into the game', 'Built in the game and photographed for the Gallery to keep or redo.')]),
]
F('fx_stagger', 'combat', 'Heavy blows stagger the dead', 'ready', 'Your pick (Dec 6, "every hit lands"): a heavy blow of any blade staggers the one struck (Skyrim\'s own stagger); light blows keep the dead\'s own flinch so they can\'t be stun-locked.',
  how='Heavy attacks on the dead with any blade.', look='Each heavy staggers its target.', since=NB57)
F('fx_relichits', 'relics', 'Every relic\'s light hit shows', 'ready', 'Found in the gallery (Dec 6): Windcutter\'s, the Sacrifice Knife\'s and the Grief Blade\'s light hits showed nothing; each now lands its element\'s impact. Holy, arcane and shadowfire impacts have their own burst again.',
  how='Light hits with each relic.', look='A visible hit of its element every time.', since=NB57)
F('fx_whiteout', 'combat', 'No more white screens from frost', 'ready', 'Found in the gallery (Dec 6): the Glacier Greatsword\'s and the Frostmourn Rapier\'s heavies filled the screen with white. No more than four of Skyrim\'s blasts start in any 0.15 s, and frost and the great light are held smaller.',
  how='Heavy with the Glacier Greatsword among many frozen dead; the Frostmourn\'s heavy.', look='Frost you can see through, never a white screen.', since=NB57)
F('st_soak2', 'stability', 'The soak test at night 12', 'passed', 'Dec 6: nights 2, 3 and 12 played through with fast kills (54 of the dead at once at night 12) - no crash.', since=NB57)
F('sp_ours', 'spells', 'Our own spells, every one', 'building', 'Your picks (Dec 6): the 35 spells from Mysticism (29) and Apocalypse (6) rebuilt as ours from Skyrim\'s textures and models and our element kit, so neither mod is needed - Skyrim\'s own and the DLCs\' stay as they are. The 25 combat spells keep what they do (held streams stay held) with new names you pick; the 10 summons keep Skyrim\'s creatures with our own arrival and leaving. Each shown here as a 3D preview first, to keep or redo, then built into the game.')
INSTALLED = {'sha': 'b9cf256', 'date': '2026-12-06', 'label': 'The scythe\'s fire on its blade; the cloak\'s embers tiny; the kill look per element; at most 45 at once; the wedged dead set down',
             'extra': 'The DLL and .asi from b9cf256 (the scythe\'s fire on its blade, the cloak\'s tiny embers, the filming commands; with everything since 09e1add). Tonight\'s test save moved to My Games\\Skyrim Special Edition\\_to_delete\\test-saves-2026-12-06-night, so New game starts clean. Graphics: Community Shaders\' settings and SkyrimPrefs.ini lightened (the old ones in D:\\un_tmp\\_backup_fps_dec6).'}
INSTALLS['e31fbd1'] = '2026-12-06'
INSTALLS['0e996d9'] = '2026-12-06'
INSTALLS['09e1add'] = '2026-12-06'
INSTALLS['b9cf256'] = '2026-12-06'
LATEST = dict(build=NB57, when='Dec 6, night', title='The gallery, hits that land, frame rate', changes=[
    'Your steps for when you get home, at the top of this page.',
    'The Gallery at the bottom: every class move, relic and Tablet weapon photographed in the game - keep or redo each.',
    'Every relic\'s light hit shows; holy, arcane and shadowfire impacts have their burst again.',
    'No white screens: at most four of Skyrim\'s blasts at once, frost and the great light smaller.',
    'Heavy blows stagger the dead.',
    'Frame rate: lighter shadows, grass, Screen Space GI and volumetric light - 77 to 91-94 fps at the same spot; DLSS + Frame Generation next (your step 1).',
    'Soak test at night 12 with 54 of the dead at once: no crash.',
])
SYSTEMS_CHECKED = NB57
NB58 = '8aaea46'
F('st_wedged', 'stability', 'No more of the dead wedged in stone', 'building', 'Found in the soak (Dec 6, night 4): the wave\'s last stood inside the shrine\'s pillar beside you for minutes, out of every blow\'s reach. One alone by you that stands 10 s without a swing (not a dancer, a gold statue or the paralysed) now rises again a few steps off; a crowd waiting its turn is left alone (fixed after the night-14 soak).', since='09e1add')
F('ui_mappanel', 'hud', 'The map\'s cities panel in the Ember Tally look', 'building', 'The UI pass (Dec 6): the place, the night and THE CITIES in the menus\' spaced capitals, the tabs\' ember underline, an ember edge.', since='e31fbd1')
F('fx_killlook', 'combat', 'A kill look for every element', 'ready', 'Your pick (Dec 6, "every hit lands"): a kill where an element has just burst - a class blade\'s, a relic\'s, a Tablet weapon\'s or a flask\'s impact, or any of Skyrim\'s blasts - dies that element\'s death (Frozen Electrocuted Combustion: burned, frozen to ice, shocked to char, sunlit, arcane), not only kills by our spells. Poison and blood have no death of their own in FEC yet. Seen in the game\'s log (Dec 6): the Glacier Greatsword\'s heavy kill died a frost death.',
  how='Kill the dead with each element\'s weapons (the Glacier Greatsword, Otar\'s storm relic, the Scythe\'s fire, the holy staff).', look='Each dies its element\'s way.', since=NB58)
LATEST['changes'].insert(3, 'A kill look for every element: what an element\'s impact kills dies its death (burned, frozen, shocked) - in the build after this one.')
SYSTEMS_CHECKED = 'e31fbd1'
# ---- Noah's answers in the workshop (Dec 6, 20:33-20:36)
_ANS = {'ui_skyrimmenus': 'Leave them', 'atonce': 'At most 45 at once', 'sp_order': '(no pick) "I want all of them done in no particular order first"',
        'sp_vanilla': 'Leave them as Skyrim\'s', 'sp_names': 'New only for the mods\' ones', 'sp_streams': 'Keep them held', 'sp_summons': 'Our arrival and leaving', 'sp_preview': 'In the workshop first'}
_DONE = {'ui_skyrimmenus': 'The Tab box, the inventory, Mod Configuration and the map\'s button bar stay as they are.',
         'atonce': 'Done (build after e31fbd1): never more than 45 of the dead walk at once; a night brings the same number, in more turns.',
         'sp_order': 'All 35 mod spells rebuilt, in whatever order is quickest.', 'sp_vanilla': 'Only the 35 from Mysticism (29) and Apocalypse (6) are rebuilt; Skyrim\'s and the DLCs\' stay.',
         'sp_names': 'New names for the 35 are in the Choices for you to pick (Spell names).', 'sp_streams': 'Sunbeam and Daybreak stay held streams.',
         'sp_summons': 'The 10 summons from Mysticism: Skyrim\'s creatures, our own arrival and leaving per ladder.', 'sp_preview': 'Each one a 3D preview here first, to keep or redo.'}
_DQ = {d['id']: d['q'] for d in DECISIONS}
DECIDED[:0] = [dict(when='2026-12-06', sys=('hud' if k == 'ui_skyrimmenus' else 'nights' if k == 'atonce' else 'spells'), q=_DQ[k], pick=v, where='workshop', done=_DONE[k]) for k, v in _ANS.items()]
DECISIONS[:] = [d for d in DECISIONS if d['id'] not in _ANS]
# (Dec 6, his pick "new names only for the mods' ones": a name for each of the 35 from Mysticism and Apocalypse, from the Curse's world)
_SPN = [   # (id, now, ladder and rung, what it does, name A (why), name B (why))
    ('immolate', 'Immolate', 'Fire, rung 4', 'a pillar of fire on the dead', 'Alduin\'s Pyre', 'the World-Eater\'s own fire', 'Ember Throne', 'the Ember Tally\'s fire, at its height'),
    ('throat', 'Throat of the World', 'Frost, rung 4', 'a storm of ice round you', 'Felldir\'s Winter', 'the winter that held Alduin', 'The Long Frost', 'a cold that does not end'),
    ('shocknova', 'Shock Nova', 'Shock, rung 2', 'a ring of lightning out from you', 'Thunder Ring', 'what it is', 'Storm Pulse', 'the storm\'s heartbeat'),
    ('finger', 'Finger of the Mountain', 'Shock, rung 3', 'one great bolt from the sky', 'Kyne\'s Spear', 'the sky-mother\'s bolt', 'Stormcrown Lance', 'the storm\'s crown, thrown'),
    ('lstrike', 'Lightning Strike', 'Shock, rung 4', 'bolts crashing down all round', 'Skyfall', 'the sky itself coming down', 'Kyne\'s Wrath', 'the sky-mother angered'),
    ('solarflare', 'Solar Flare', 'Sun, rung 1', 'a bolt of sunlight', 'Dawnshard', 'a splinter of morning', 'Sunspark', 'a spark of the sun'),
    ('sunbeam', 'Sunbeam', 'Sun, rung 2 (held)', 'a held beam of sunlight', 'Dawn\'s Thread', 'a line of morning, held', 'Lightwell', 'a well of light poured out'),
    ('forbiddensun', 'Forbidden Sun', 'Sun, rung 3', 'a burning sun dropped on the dead', 'Black Noon', 'a noon in the dead of night', 'The Sealed Sun', 'a sun the priests had locked away'),
    ('daybreak', 'Daybreak', 'Sun, rung 4 (held)', 'a vast held beam of dawn', 'First Light', 'the dawn the nights wait for', 'Dawn Unending', 'a morning that will not set'),
    ('apocalypse', 'Apocalypse', 'Arcane, rung 4', 'the sky torn open on the dead', 'World\'s End', 'Alduin\'s prophecy, turned on his dead', 'The Last Night', 'the night that ends the nights'),
    ('frostnova', 'Frost Nova', 'Storms, rung 1', 'a ring of frost out from you', 'Rimeburst', 'rime, bursting', 'Hoarfrost Ring', 'a ring of hoarfrost'),
    ('multivortex', 'Multivortex', 'Storms, rung 3', 'whirlwinds that wander the field', 'Twin Tempest', 'storms that walk in pairs', 'Storm Crown', 'a crown of whirlwinds'),
    ('cinderstorm', 'Cinder Storm', 'Storms, rung 4', 'a storm of burning ash', 'Ashfall', 'the sky raining ash', 'Ember Tempest', 'a tempest of embers'),
]
for i, now, lad, what, a, aw, b, bw in _SPN:
    DECISIONS.append(dict(id='spn_' + i, sys='spells', q=f'Spell names: {now} ({lad} - {what}). Its new name?',
        opts=[('a', a, aw), ('b', b, bw), ('keep', f'Keep "{now}"', 'its name as now')]))
_TOUCH = [   # (ladder, now 1-3, set A, set B)
    ('fire', 'Fire', ('Burning Touch', 'Flame Touch', 'Fiery Grasp'), ('Emberhand', 'Flame Brand', 'Pyre Grip'), ('Cinder Touch', 'Burning Brand', 'Alduin\'s Grasp')),
    ('frost', 'Frost', ('Chilling Touch', 'Icy Touch', 'Freezing Grasp'), ('Rimehand', 'Frost Brand', 'Winter\'s Grip'), ('Hoarfrost Touch', 'Rime Brand', 'Felldir\'s Grasp')),
    ('shock', 'Shock', ('Shocking Touch', 'Static Touch', 'Thundering Grasp'), ('Sparkhand', 'Storm Brand', 'Thunder Grip'), ('Static Palm', 'Arc Brand', 'Kyne\'s Grasp')),
    ('sun', 'Sun', ('Sunlight Touch', 'Radiant Touch', 'Searing Grasp'), ('Dawnhand', 'Sun Brand', 'Noon Grip'), ('Glowing Palm', 'Dawn Brand', 'Daybreak Grasp')),
]
for i, lad, now, a, b in _TOUCH:
    DECISIONS.append(dict(id='spn_touch_' + i, sys='spells', q=f'Spell names: the Spellsword\'s {lad} touches ({", ".join(now)}). Their new names, rungs 1-3?',
        opts=[('a', ' / '.join(a), 'Brand at rung 2, like Arcane Brand'), ('b', ' / '.join(b), 'the last one named for the Curse\'s world'), ('keep', 'Keep them', ' / '.join(now))]))
DECISIONS.append(dict(id='spn_summons', sys='spells', q='Spell names: the 10 summons from Mysticism (Conjure Skeleton, Ash Husk, Ash Guardian, Death Hound, Volkihar Hound, Gargoyle, Gargoyle Brute, Dremora Warlock, Wrathman Marksman, Wrathman Warlock)?',
    opts=[('keep', 'Keep "Conjure ..."', 'the same as the other 30 summons: you always know what comes'), ('new', 'New names', 'each named for how it arrives (I write a list for you to pick from)')]))
# ---- his name picks (Dec 6, 21:05) and the casting animations (his ask, 21:05; his answers 21:15)
_NP = {'apocalypse': 'a', 'cinderstorm': 'b', 'daybreak': 'a', 'finger': 'b', 'forbiddensun': 'b', 'frostnova': 'b', 'immolate': 'b', 'lstrike': 'a',
       'multivortex': 'a', 'shocknova': 'a', 'solarflare': 'b', 'sunbeam': 'a', 'throat': 'a', 'touch_fire': 'b', 'touch_frost': 'a', 'touch_shock': 'a', 'touch_sun': 'b', 'summons': 'keep'}
_byid = {d['id']: d for d in DECISIONS}
SPELL_NAMES = {}
for k, v in _NP.items():
    d = _byid['spn_' + k]; o = next(x for x in d['opts'] if x[0] == v)
    DECIDED.insert(0, dict(when='2026-12-06', sys='spells', q=d['q'], pick=o[1], where='workshop', done='Recorded; the spell is built under this name (docs/spells/PLAN.md).'))
    SPELL_NAMES[k] = o[1]
DECISIONS[:] = [d for d in DECISIONS if not d['id'].startswith('spn_')]
DECIDED[:0] = [
    dict(when='2026-12-06', sys='spells', q='Our own casting animations (your ask: better than the modded ones) - which?', pick='All of them', where='chat', done='Charge, release, held streams, dual cast, summon and the readied idle - Magic Spell Casting, Dynamic Random Spell Idle, the Spellsword Moveset and Dynamic Animation Casting all replaced.'),
    dict(when='2026-12-06', sys='spells', q='Their style?', pick='One per element', where='chat', done='Fire thrown, frost pushed out, shock snapped from the fingers, sun raised overhead, arcane drawn as a rune.'),
    dict(when='2026-12-06', sys='spells', q='By rung?', pick='A new motion at rung 4', where='chat', done='Rungs 1-3 share each element\'s motion; the Legendary rung its own.'),
    dict(when='2026-12-06', sys='spells', q='Where you see them first?', pick='In the workshop', where='chat', done='On your character in the 3D viewer with the spell\'s new effect, to keep or redo.'),
]
F('sp_castanims', 'spells', 'Our own casting animations', 'idea', 'Your ask and picks (Dec 6): every casting animation ours, one motion per element (fire thrown, frost pushed out, shock snapped from the fingers, sun raised overhead, arcane drawn as a rune), a new motion at each ladder\'s rung 4; charge, release, held streams, dual cast, summon and the readied idle. Shown in the workshop first; then the four casting animation mods come out.')
# ---- Dec 6, 21:15-21:27: the 0e996d9 build in the game
F('st_soak3', 'stability', 'The soak at night 14 with 45 at once', 'passed', 'Dec 6: night 14, 45 of the dead at once (your cap) for six minutes with steady kills - 73-80 fps (54 at once had been 52 fps), no crash.', since='0e996d9')
# (Noah, Dec 7: "in the workshop I noticed some old names for some of the weapons attacks") every move named as the game's weapon card names it
U('mv_summoner', t='Summoner: Void Strike, Pillar of the Void, Void Orbit', what='As the Void Staff\'s card names them. Void Strike (Tier I): each strike flares with void-light that sears the dead and blinds them for a moment. Pillar of the Void (Tier II): your heavy calls a pillar of void-light down on the one ahead. Void Orbit (Tier III): three orbs of void-light circle you while the staff is drawn, flying one at a time at the nearest of the dead.')
U('mv_alchemist', t='Alchemist: Shadowflame, Shadowflame Pillars, Essence Distillation', what='As the Shadowflame Scythe\'s card names them. Shadowflame (Tier I): every light swing looses a ball of violet fire that seeks the nearest of the dead and bursts. Shadowflame Pillars (Tier II): your heavy raises five columns of violet fire in a line for 5 s. Essence Distillation (Tier III): at 25 kills your next heavy is a great shadowfire eruption.')
U('cw_moves6', look='The card names the move the game plays at that tier (Summoner: Void Strike, Pillar of the Void, Void Orbit; Destruction: Seeker Motes, Forking Beam, Arcane Familiar; Alchemist: Shadowflame, Shadowflame Pillars, Essence Distillation; Spellsword: Spellthrust, Spell Pillar, Spell Aegis).')
# ---- Dec 7, 02:15-02:40: his references in, the weapon models to match them, new class moves (chat, his PC off)
DECIDED[:0] = [
    dict(when='2026-12-07', sys='classes', q='The Mutagen reference is a Flask Lock Pistol: how should the new Alchemist wonder work?', pick='Flask in, beam out - "the beam should cycle the colors of the flask elements and so should the bottle; the bottle should have the colors of all of the flasks"', where='chat', done='To build: the pistol model from your reference; today\'s beam from its barrel, cycling the flasks\' colours; its glass globe holding all of them.'),
    dict(when='2026-12-07', sys='classes', q='The Void Quarterstaff\'s reference (Singularity) has one head: one or two?', pick='One head, as the reference', where='chat', done='To build: the black-hole orb and spear point on top, a plain butt; its look on that head only.'),
    dict(when='2026-12-07', sys='classes', q='The Spellsword\'s reference is five longswords: which shape?', pick='Longsword, as the reference', where='chat', done='To build: the Spellbound Rapier becomes a longsword (a sword\'s moveset), its element along the blade as in the reference.'),
    dict(when='2026-12-07', sys='tablet', q='Two references don\'t match their weapon\'s type (Eclipse Edge, Rimewick Quarterstaff): what changes?', pick='Eclipse Edge becomes a greatsword; Rimewick becomes a trident', where='chat', done='To build from their references.'),
    dict(when='2026-12-07', sys='classes', q='The Alchemist\'s new moves?', pick='Volatile Brew: Catalyst Cut / Grim Harvest / Reaper\'s Shade', where='chat', done='To build: Catalyst Cut brands the dead, a branded one that dies bursts (3 m alight); Grim Harvest a 2-turn whirl pulling the dead 3 m in, burning; Reaper\'s Shade (25 kills) 10 s of crescent waves 10 m ahead with each swing.'),
    dict(when='2026-12-07', sys='classes', q='The Summoner\'s new moves?', pick='Event Horizon: Void Lash / Event Horizon / Void Thrall', where='chat', done='To build: Void Lash scars the dead, the next hit pulls those within 3 m in; Event Horizon a singularity 6 m ahead dragging the dead in for 3 s, then collapsing; Void Thrall (25 kills) a void Dremora for 20 s.'),
    dict(when='2026-12-07', sys='classes', q='Destruction\'s new moves?', pick='Origins Staff: Glintstone Shard / charged heavy (3 levels) / Starfall', where='chat', done='To build: a fast bolt piercing 2; hold to charge - a heavy bolt, a 4 m burst, a homing Glintstone Comet; Starfall (25 kills) shards on an 8 m circle for 4 s.'),
    dict(when='2026-12-07', sys='classes', q='The Spellsword\'s new moves?', pick='Bound Arsenal: Spellthrust / Spectral Blades / Bound Arsenal', where='chat', done='To build: Spellthrust kept; 3 bound swords of your element at the 3 nearest dead; Bound Arsenal (25 kills) 4 swords circling you for 15 s.'),
]
F('wm_refs', 'classes', 'Every weapon model remade from your reference images', 'building', 'Your ask (Dec 7): "I want the weapon models to look like the ones in the images attached as close as possible" - all 25 references in; the Gravebell Mace keeps its look (your note). Built from scratch here (no one else\'s mesh or art): the four class weapons (the Shadowflame Scythe, the one-headed Singularity quarterstaff, the Carian Wand, the Spellsword\'s longsword), the ten Dragon Priest relics, the Tablet weapons (Eclipse Edge now a greatsword, Rimewick now an ice trident), the Wyrmspine Javelin, the Soulcaller\'s Staff, the Dragon Slayer, Alduin\'s Bane and the new Alchemist wonder, the Flask Lock Pistol (in place of the Flask Lock Pistol). Each shown beside its reference here for your OK before it goes in.')
# ---- Dec 7, 13:13: his notes on the drafts in; renames and the one-handed Keyhammer done now (chat: "Yes, do them now")
DECIDED[:0] = [
    dict(when='2026-12-07', sys='classes', q='How should the weapon models be made to match your references?', pick='Free, on your PC (Hunyuan3D-2, image to 3D), then cleaned, textured and converted', where='chat', done='Waiting on Hunyuan3D-2 installed through Pinokio on your PC.'),
    dict(when='2026-12-07', sys='classes', q='The references are other people\'s artwork: how should the released models treat them?', pick='Close, with small changes', where='chat', done='Each model as close as possible in shape, detail and quality, with small changes so the design is ours.'),
    dict(when='2026-12-07', sys='classes', q='The renames (Void Staff, Flask Lock Pistol) and the one-handed Keyhammer: now or with the new models?', pick='Yes, do them now', where='chat', done='Built (see Systems): both renamed everywhere the game shows them, but the three voiced lines; the Keyhammer one-handed.'),
]
F('ren_dec7', 'classes', 'Renamed: the Void Staff and the Flask Lock Pistol', 'ready', 'Your notes (Dec 7): "Change the name to Void Staff", "Update the name to Flask Lock Pistol". Both renamed on the weapon, its card, hints, the codex, guides and the Echo Altar\'s label. The Flask Lock Pistol still wears the Mutagen Staff\'s model until its new one is made. Three voiced lines still say "Mutagen Staff" (the Elixir of Aetherius quest\'s opening and closing lines, and the Echo Altar\'s line), until they are re-voiced.',
  how='Take the Summoner and the Alchemist (the Tester\'s Kit): read the names in the inventory, the weapon cards and the hints.', look='"Void Staff" and "Flask Lock Pistol" everywhere.')
F('kh_onehand', 'classes', 'The Jailor\'s Keyhammer, one-handed', 'ready', 'Your note (Dec 7): "I want to make this weapon a one handed hammer". It is a one-handed mace now: 30 damage (one-handed swings, faster), its model shrunk to two-thirds and held near the haft\'s foot, hung at the hip. Its new model comes with the others.',
  how='Take the Keyhammer (Riverwood\'s relic): draw it, swing light and heavy, sheathe it.', look='Held in one hand at a mace\'s size; its green look and chains still on it.')
F('cm_new', 'classes', 'New class weapon moves (BO3 + Skyrim)', 'idea', 'Your picks (Dec 7): Alchemist - Catalyst Cut, Grim Harvest, Reaper\'s Shade. Summoner - Void Lash, Event Horizon, Void Thrall. Destruction - Glintstone Shard, a 3-level charged heavy (bolt, burst, Glintstone Comet), Starfall. Spellsword - Spellthrust, Spectral Blades, Bound Arsenal. Specials charge with 25 kills, like a BO3 Specialist. Still Light at Tier I, Heavy at II, Special at III.')
# (the new names, now -> new, for the Spells & Abilities tab)
SAB_NAMES = [('Immolate', 'Ember Throne'), ('Throat of the World', 'Felldir\'s Winter'), ('Shock Nova', 'Thunder Ring'), ('Finger of the Mountain', 'Stormcrown Lance'),
    ('Lightning Strike', 'Skyfall'), ('Solar Flare', 'Sunspark'), ('Sunbeam', 'Dawn\'s Thread'), ('Forbidden Sun', 'The Sealed Sun'), ('Daybreak', 'First Light'),
    ('Apocalypse', 'World\'s End'), ('Frost Nova', 'Hoarfrost Ring'), ('Multivortex', 'Twin Tempest'), ('Cinder Storm', 'Ember Tempest'),
    ('Burning Touch', 'Cinder Touch'), ('Flame Touch', 'Burning Brand'), ('Fiery Grasp', 'Alduin\'s Grasp'), ('Chilling Touch', 'Rimehand'), ('Icy Touch', 'Frost Brand'),
    ('Freezing Grasp', 'Winter\'s Grip'), ('Shocking Touch', 'Sparkhand'), ('Static Touch', 'Storm Brand'), ('Thundering Grasp', 'Thunder Grip'),
    ('Sunlight Touch', 'Glowing Palm'), ('Radiant Touch', 'Dawn Brand'), ('Searing Grasp', 'Daybreak Grasp')]
F('cw_scythealign', 'classes', 'The scythe\'s fire on its blade', 'replaced', 'Your note (Dec 6): "you haven\'t fixed the scythe weapon look to properly align with the scythe blade". It was hung on your hand, so when the scythe was slid down through your hands (Dec 5) the fire stayed where the blade had been. It now rides the scythe itself, and it is small tongues of real filmed fire along the edge instead of the glowing sheet.', since='bde4e75')
F('fx_cloaksmall', 'hud', 'The Dragonborn Cloak: tiny embers, not orbs', 'building', 'Your rule (Dec 6): "very small particle effects instead of those colored orbs". Its 48 embers were 3.6-7 units each in a wide glow and read as orange orbs; now 1-2 units, a hot point with a thin warm fringe.', since='97d2c29')
# ---- Dec 7, 00:22: his notes (the scythe's fire, the effects rule, previews, the rules sheet) and the DLSS add-on
F('cw_scytheedge', 'classes', 'The scythe burns along its blade\'s edges', 'building', 'Your note (Dec 7): "it should take the shape of the weapon so the scythe blade shadow flame effect should be along the edges of the blade part of the scythe model so it doesn\'t look like a bunch of individual tiny flames just placed on the top of the blade". The fire now follows the blade\'s own outline - its back and its cutting edge, heel to point, read off the model - unbroken real filmed flame rooted on the edge, leaning a little out of the blade for depth, lower at the heel and point, taller each tier.', since='b7acb3d')
F('cb_shadowdebuff', 'combat', 'The Shadowflame debuff: 2 s at twice the fire burn', 'building', 'Your rule (Dec 7): "the shadowflame should give enemies the shadowflame debuff which damages them for 2s and does 2x damage than the normal fire debuff". The scythe\'s hits and moves lay it: 12% of one of the night\'s dead a second (fire\'s burn is 6%) for 2 s, grown with the tier and your Arcana; caught again it\'s renewed, never stacked (was 5 s).', since='b7acb3d')
F('gfx_dlss', 'start', 'DLSS and Frame Generation on', 'building', 'Your pick (Dec 6) and the add-on you downloaded: Community Shaders\' Upscaling 1.4.0 installed in Data\\Shaders; DLSS Quality with Frame Generation already set in its settings. Checked in the game next.')
F('ws_rules', 'start', 'Your rules sheet', 'done', 'Your ask (Dec 7): every build rule and quality standard in one sheet that every change follows - the workshop\'s Rules tab (CLAUDE.md in the project).')
F('st_fgcrash', 'stability', 'No crash with Frame Generation on', 'building', 'Found Dec 7 with your Upscaling add-on: the game crashed two minutes in - our HUD asked Frame Generation\'s swap chain for a size it can\'t give, once every 600 frames. That check is gone.', since='2ad9844')
NB59 = 'e31fbd1'
F('nt_cap45', 'nights', 'At most 45 of the dead at once', 'ready', 'Your pick (Dec 6, for frame rate): never more than 45 walk at once (it was up to 96 in a late wave); the night still brings as many, in more turns.', how='Play a late night (12 or more) and let them gather.', look='Never more than 45 round you; the frame rate holds (73-80 fps at night 14 in my soak).', since='301ff9a')
SYSTEMS_CHECKED = '2ad9844'


# (Noah, Dec 6, 19:23: "Save all of the steps I need to complete to the workshop so I know what to do when I get home") the To-Do tab's
# checklist, in order (each tick saved in the workshop)
STEPS = [
    dict(id='dec6_upscaling', what='Download the Community Shaders "Upscaling" add-on (for DLSS and Frame Generation)',
         how='On Nexus open Community Shaders (mod 86492) and look under its Files (or its Requirements / optional features) for "Upscaling" made for version 1.8.4 - your installed version. Download it with "Manual download" into your Downloads folder and tell me; I install it and switch on DLSS Quality + DLSS Frame Generation. (Your Community Shaders log says the Upscaling feature is off because its files are missing.)'),
    dict(id='dec6_fps', what='Check the frame rate with the lighter settings I made',
         how='Shadows 2048 and 5000 far, grass to 5000, Screen Space GI at lower quality, volumetric light quality 1 - measured 77 to 91-94 fps at the same spot. If anything looks worse than you want, tell me which; the old files are in D:\\un_tmp\\_backup_fps_dec6. With your cap of 45 at once, night 14 held 73-80 fps in my soak.'),
    dict(id='dec6_newgame', what='Start a new game',
         how='Your saves are cleared (moved to My Games\\Skyrim Special Edition\\_to_delete\\saves-2026-12-06). New game - character, your Helgen companion, Survival on or off.'),
    dict(id='dec6_firsthour', what='Play the first hour: new game to the first freed city',
         how='Your item 3. Note anything confusing, slow or broken in a test\'s note box or tell me.'),
    dict(id='dec6_later', what='The four checks you saved for later',
         how='Wrists after a death and reload (third person); the cursor on the Tab menu\'s entries; the scythe\'s blade fire at base tier; the flask grips in first and third person.'),
    dict(id='dec6_tests', what='Go through "Test by category" below',
         how='Mark each pass or fail with a note - the newest: one damage scale, the element impacts, every hit heard, the scythe\'s fire, the crash on load.'),
    dict(id='dec6_gallery', what='Mark the gallery: keep or redo',
         how='The Gallery at the bottom of this page: every class move, relic hit and heavy, and Tablet weapon heavy, photographed in the game tonight. Keep or Redo each, with a note.'),
]


def main():
    class_looks()
    wonder_looks()
    mark_in_game()
    ids = [f['id'] for f in FEATURES]
    assert len(ids) == len(set(ids)), 'duplicate feature ids'
    sys_ids = {s[0] for s in SYSTEMS}
    for f in FEATURES:
        assert f['sys'] in sys_ids, f['id']
        if f['st'] == 'ready':
            assert f['how'] and f['look'], 'a ready feature needs how and look: ' + f['id']
    # (Noah: "make sure in the systems tab is all up to date after each build") a build of the game this file hasn't been checked
    # against stops here, so every feature's status is gone over before the workshop is published again
    game = subprocess.run(['git', 'log', '-1', '--format=%h', '--', 'src', 'sheets', 'assets', 'tools/weaponfx.py', 'tools/weaponlooks.py', 'tools/esp_ids.py'], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    if game and not subprocess.run(['git', 'merge-base', '--is-ancestor', game, SYSTEMS_CHECKED], cwd=ROOT, capture_output=True).returncode == 0:
        raise SystemExit(f'data.py: the game is at {game} but Systems was last checked at {SYSTEMS_CHECKED} - go over every feature status, then set SYSTEMS_CHECKED')
    # built but not on his PC yet: shown as such, not as ready to test
    for f in FEATURES:
        if f['st'] == 'ready' and f['since'] and subprocess.run(['git', 'merge-base', '--is-ancestor', f['since'], INSTALLED['sha']], cwd=ROOT, capture_output=True).returncode == 1:
            f['st'] = 'built'
    data = dict(installed=INSTALLED, systems=[dict(id=a, name=b, about=c) for a, b, c in SYSTEMS], features=FEATURES,
                decisions=[dict(d, opts=[dict(id=a, name=b, about=c) for a, b, c in d['opts']]) for d in DECISIONS],
                decided=DECIDED, latest=LATEST, waiting=WAITING,
                builds=builds(), installs=INSTALLS, bible=BIBLE,
                elements=[dict(id=a, name=b, col=c, about=d) for a, b, c, d in ELEMENTS], kit=[dict(name=a, about=b) for a, b in KIT_PARTS],
                classes=CLASSES, tablet=TABLET, tabnew=TABLET_NEW, kits=element_kits(), abil=CLASS_ABIL, tabnew2=TABLET_NEW2, rarity=RARITY_DEFAULT, odds=ODDS_DEFAULT, rolls=ROLLS, lore=lore(), notelog=NOTE_LOG, picklog=PICK_LOG, moves=CLASS_MOVES, tabmoves=TABLET_MOVES, wonders=WONDERS, relics=RELICS, altarfree=ALTAR_FREE, movestyles=[dict(group=g, items=it) for g, it in MOVESTYLES], animsets=[dict(id=a['id'], clips=[dict(id=f"{a['id']}_l{j}", src=x) for j, x in enumerate(a['light'])] + [dict(id=f"{a['id']}_h{j}", src=x) for j, x in enumerate(a['heavy'])]) for a in ANIMSETS if any(a['id'] in v for v in MOVESET_OF.values())], puzzles=[dict(city=c, opts=[dict(id=i, name=n, how=h) for i, n, h in o]) for c, o in PUZZLES])
    data['movesets'] = MOVESETS
    import lineup as _lu   # (Dec 5: the Nights tab - every night 1-40 and every enemy, its photo and numbers from the game)
    data['lineup'] = _lu.lineup()
    data['lineup']['answer'] = KNOCK_ANSWER
    data['checked'] = SYSTEMS_CHECKED
    data['steps'] = STEPS
    import sab
    data['rules'] = (HERE.parents[2] / 'CLAUDE.md').read_text()   # (Noah, Dec 7: "a context sheet containing all of my build rules and quality standards")
    data['sab'] = sab.build(data, {v_now: v_new for v_now, v_new in SAB_NAMES})
    # (Noah, Dec 7: the weapon models from his references) each first draft beside his picture (tools/refweapons.py, rendered by tools/preview/wrender.py)
    data['refdrafts'] = {'wl_bane': '/_blob/2994956a52cf94666b7e6d3c25a44d6a', 'wl_destruction': '/_blob/c8446b4128fec042787cd099723953d8', 'wl_eclipse': '/_blob/79fb6939913a7a8487fc53f53354e978', 'wl_frostmourn': '/_blob/04be7fcf41e1e217c291b046eda3dedc', 'wl_hevnoraak': '/_blob/b09132e028cca7f6e6ea382336ed5263', 'wl_javelin': '/_blob/e7b178a7228651413fe8e905c7bf43b2', 'wl_krosis': '/_blob/b538e39e19f9c2b8dd5845d1f994f7e3', 'wl_lanternwick': '/_blob/29711fa48debdc1d3145d7bbf6246d7f', 'wl_morokei': '/_blob/08ce2e22c200a806c3053aa2be9f7ba9', 'wl_mutagen': '/_blob/cd4f9317c0de63a0e0802130938939e8', 'wl_nahkriin': '/_blob/7d36e960c3714b5f36f551522210bb79', 'wl_otar': '/_blob/99a46ae7fd6b54c647c800ce7e2b7da8', 'wl_rahgot': '/_blob/71fad11c723e40ebd3d2a2a7477974ee', 'wl_scythe': '/_blob/3657c280f99aedc8baf91e010fb0aab8', 'wl_silverscythe': '/_blob/9729195f7f42cf7269f31bedff6f397e', 'wl_slayer': '/_blob/e2383634d4ae61e618e4cfc1e1504bad', 'wl_soulcaller': '/_blob/b6e17a1045d320afc965bb199f9db7f7', 'wl_spellsword': '/_blob/4a8231076f93b0f4b5b0803005555b49', 'wl_summoner': '/_blob/d5a2832c5ecd350c6d4aa822145683c3', 'wl_vahlok': '/_blob/134cad25f1f61de0c3c133521e46155e', 'wl_vokun': '/_blob/3a0f16f39ec8a062d3f4c2a865056c16', 'wl_volsung': '/_blob/1d08674f6cdf9775b50b55b97d7fbe8f', 'wl_wanderstar': '/_blob/b13acfb1e76c235baa7f8334fa1017db', 'wl_wyrmspine': '/_blob/4149b5d1bc0d9b675d3359194097d00b', 'wl_zahkriisos': '/_blob/7a338e17b1a461b4da150aae8c6e65c2'}
    data['gallery'] = json.loads((HERE / 'gallery.json').read_text())   # (Dec 6: every weapon's hit as it is in the game - keep or redo)
    # (Dec 5: marks made on an earlier build carry over while the feature hasn't changed since - app.js markOf) each commit's time
    _log = subprocess.run(['git', 'log', '--since=2026-10-01', '--format=%H %ct'], cwd=ROOT, capture_output=True, text=True).stdout.split()
    data['shaOrder'] = {_log[k][:7]: int(_log[k + 1]) for k in range(0, len(_log), 2)}
    data['tablooks'] = TAB_LOOKS
    data['spellmodels'] = json.loads((HERE / 'spellmodels.json').read_text())   # (Nov 29: every spell's Magic menu model - tools/spellmenu.py)
    data['sfx'] = json.loads((HERE / 'sfx.json').read_text())   # (Dec 1: every sound as an ElevenLabs prompt - tools/elevenlabs_sfx.py)
    _inst = json.loads((ROOT / 'tools' / 'data' / 'sfx_installed.json').read_text())   # (Dec 2: what of his Sounds tab is in the game - tools/sfx_install.py)
    data['sfxgame'] = {k: v['hooked'] for k, v in _inst['sounds'].items()} | {k: 'skip' for k in _inst.get('skipped', [])}
    data['perks'] = [dict(id=r['id'], label=r['label'], color=r.get('color', 'C08030')) for r in json.loads((ROOT / 'sheets' / 'perks.json').read_text())['rows']]   # (the brew drink's preview: each brew's colour)
    data['sfxprev'] = json.loads((HERE / 'sfxprev.json').read_text())   # (Dec 1: each take, trimmed, looped and levelled, where it sits in its folder's preview - tools/sfx_process.py)
    _blobs = json.loads((HERE / 'sfxblobs.json').read_text())   # (the previews are the artifact's stored assets, outside its 512 files: their urls)
    for fid, p in data['sfxprev'].items(): p['local'] = p['sprite']; p['sprite'] = _blobs[fid[:2]]
    data['mods'] = json.loads((HERE / 'mods.json').read_text())   # (Nov 28: every mod, used or not, for his ticks)
    for k in ('modstack', 'nexus', 'modnow'):
        data[k] = json.loads((ROOT / 'docs' / 'workshop' / f'{k}.json').read_text())
    (HERE / 'data.json').write_text(json.dumps(data, ensure_ascii=False, indent=1))
    print('data.json:', len(FEATURES), 'features,', sum(f['st'] == 'ready' for f in FEATURES), 'ready to test,', len(DECISIONS), 'decisions,', len(data['builds']), 'builds')


if __name__ == '__main__':
    main()

