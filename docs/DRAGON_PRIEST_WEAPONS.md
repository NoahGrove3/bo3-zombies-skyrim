# Dragon Priest weapons

Noah's design (Nov 2026). Each of the ten Dragon Priests drops its own weapon the first time it is killed.

- **Who:** any class can wield them.
- **Power:** stronger than Echo Altar weapons, below the class wonders.
- **Abilities:** every hit carries the priest's theme (a passive), and the heavy attack is a signature power.
- **Kept:** for the rest of the run, like wonders.
- **Look:** "Our own models with 2k textures and hyper realistic detail and effects. I want each weapon to feel and play as good as they look."
  Modelled from scratch in `tools/priestweapons.py` (the bows in `tools/priestbows.py`, on Skyrim's bow rig), a render of each approved before it goes in.
- Miraak does not drop one: the ten only.

As the game has them (Nov 29: tools/esp_ids.py PRIEST_WEAPONS, looks in tools/weaponfx.py; the workshop's Weapons > Dragon Priest relics shows each). The bows of the first design became the Keyhammer and the Nightcaller's Scythe (Noah: "remove bows ... out of the loot pool").

| Priest | Where | Weapon | On every hit | Heavy attack | Its look |
|---|---|---|---|---|---|
| Vahlok the Jailor | Riverwood | Jailor's Keyhammer (warhammer, 42) | Hits shackle the dead in place. | Chains yank the nearby dead together. | Jailor's Iron |
| Nahkriin, Warden of Skuldafn | Whiterun | Mistblade (sword, 26) | Hits blind the dead: they slow and hit weaker. | A fog where they wander lost. | Blinding Mist |
| Volsung of Volskygge | Solitude | Windcutter (sword, 26) | A gust that staggers the dead 8 m ahead. | A 12 m cone that knocks them down. | Gale Smoke |
| Zahkriisos the Frost-Priest | Windhelm | Glacier Greatsword (greatsword, 38) | Hits freeze the dead until they die. | Shatters every frozen one around you. | Sea of Ghosts |
| Otar the Mad | Markarth | Storm Blade (sword, 26) | Hits chain lightning to 2 more of the dead. | Lightning arcs to all around you. | Ragnvald's Seal |
| Rahgot of Forelhost | Riften | Sacrifice Knife (dagger, 20) | Hits poison, spreading to the next of the dead. | Every poisoned one bursts. | Forelhost Rot |
| Krosis of Shearpoint | Falkreath | Grief Blade (sword, 26) | Hits heal you 1%. | A wail that weakens the dead around you. | Mourning Blade |
| Hevnoraak of Valthume | Morthal | Sealbreaker (battleaxe, 40) | Hits shatter armour. | A shockwave that staggers all around you. | Broken Seal |
| Vokun of High Gate | Dawnstar | Nightcaller's Scythe (scythe, 40) | Hits put the dead to sleep. | A nightmare fog that slows them. | Dreamer's Veil |
| Morokei of Labyrinthian | Winterhold | Arcane Maul (warhammer, 42) | Hits burst with magic. | A magicka shockwave that refills your magicka. | Arcane Radiance |

The cities are where each priest walks (sheets/curse.json).
