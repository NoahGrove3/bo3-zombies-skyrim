# Sound effects still needed for finalized models (Dec 17, 18:23)

His ask: "We're also going to need sound effects for all of these models that we're finalizing. So make sure that you keep track of
which assets need sound effects." Every model or effect that is approved gets a row here; a row is ticked only when its sounds are
made (ElevenLabs), installed and heard by him in game. Sounds already in the game that a piece uses now are noted so nothing doubles.

Status: [ ] none yet · [~] some in game, more needed · [x] done

## Batch A - Echo Altar trial pieces (approved Dec 17)

| Piece | Model / effect | In game now | Needed |
|---|---|---|---|
| [~] Rot-seal (Purge the Rot) | trial/rotseal.nif, fx/rotseal_ring.nif | sx_sealbreaker_hit (each blow), shout_shatter (broken) | idle: a low cursed hum / creak while it floats (loop, ~6 m); the mist band's soft whisper loop |
| [ ] Seal's dead coming out | fx/seal_emerge.nif | none | a short green flare burst + smoke whoosh as each zombie steps out |
| [~] Night beam (green / red) | fx/night_beam*.nif | sx_beam_descend | the strike hitting the ground (crack + thump); the slow rise back into the sky (fading hum); red (elite/boss) a heavier version |
| [ ] Blood Moon | fx/blood_moon.nif | none | a deep swell when the red moon rises; a low ominous loop while it holds |
| [ ] Dragon-skull totem (Shoot the Totems) | trial/totem.nif + vanilla skull | none | violet eye-fire crackle loop (quiet, near only); the skull shattering when struck |
| [~] Runestone (Capture the Stones) | trial/runestone.nif | rite_hum? (check) | blue fire loop at its foot; a rising charge while you stand in it; captured chime; draining sound when you step out |
| [ ] Marked One's altar stone | trial/markedstone.nif | none | a faint glint/hum loop on the fleeing elite; recovered sting |
| [ ] Echo shard | trial/echoshard.nif | none | a crystal chime when one drops; pickup chime; a fading tinkle as it vanishes |
| [~] Spirit raven | trial/raven.nif | wisp_rise? (check) | ghostly wing flaps loop; a spectral caw now and then; shot-down shriek + burst |
| [~] Wraith (violet Wispmother) | Skyrim Wispmother + wraith.nif mist | Wispmother's own | a violet whisper loop; hit only in the altar's light - a "warded" deflect sound outside it |

## Batch B - Easter egg pieces (being built)

| Piece | Needed |
|---|---|
| [ ] Blackened wood (Craft the Wand) | pickup; faint green smoulder loop |
| [ ] Blade shard (The Forging) | pickup ring; gold flame crackle loop |
| [ ] Bone pillar (The Ossuary) | struck with the scythe (bone crack + violet chime); idle mist moan |
| [ ] Brass fitting (Craft the Wand) | pickup clank; green gear-hum loop |
| [ ] Brazier (Craft the Wand) | brew-coloured fire loop; lit by a spell (whoomph); wrong-brew fizzle |
| [ ] Colossus chains (The Ossuary) | chain rattle/strain loop; each chain breaking |
| [ ] Quench stone (The Forging) | water hiss when the blade is quenched; steam loop |
| [ ] Ice-bound spearhead (Rebuild the Spear) | ice creak loop; melting hiss (fire); shattering (frost) |
| [ ] Spell ring (Rebuild the Spear) | blue rune hum loop; filling chime per kill; complete flare |
| [ ] Dragon-spine shard (Rebuild the Spear) | falling streak whoosh; landing thud; pickup |
| [ ] Spirit stone (Rebuild the Spear) | struck by a spell (each element's tone); wrong order sound; all lit |

## Already done (for reference)

- Echo Altar: discover/rise, cursed idle loop, freed idle loop, freeing (assets/sound/v2/23_Dec17).


## Made Dec 19 (ElevenLabs, flow "Trial and egg piece sounds") - in the game, waiting for his ear
46 sounds in assets/sound/v2/24_Dec19 (mono 44.1 kHz, levelled), each its own record in sheets/sounds.json, played from
src/CurseTrials.inl (trial pieces), src/Eggs.cpp (egg pieces) and src/Gun.cpp (the night beam):
- Night beam: beam_strike (green), beam_strike_heavy (red, elites and bosses), beam_rise (its lift) - soft, as he asked Dec 3.
- Rot-seal: seal_hum_loop on the seal, mist_whisper_loop on its ring, seal_emerge as each of its dead steps out.
- Runestone: bluefire_loop on the lit stone, stone_charge stepping in, stone_drain stepping out, runestone_captured.
- Totem: eyefire_loop (near ones only), totem_shatter. Blood Moon: bloodmoon_rise, bloodmoon_loop.
- Spirit raven: raven_wings_loop, raven_caw every 7-16 s, raven_shot. Wraith: wraith_whisper_loop, wraith_ward (struck in the dark).
- Marked One: relic_glint_loop on it, relic_recovered. Echo shards: echoshard_drop, relic_pickup, shard_fade.
- Egg pieces: loops - smoulder (wood), goldflame (blade shard), bone_moan (pillar), brass_hum (fitting), ice_creak (spearhead),
  cauldron_fire (cauldron), steam (quench stone), chain_strain (chain stakes), rune_hum (spell ring); pickups relic_pickup / brass_pickup;
  ice_melt / ice_shatter (the spearhead's seals), bonepillar_strike / spiritstone_strike / cauldron_ignite / quench in order, all_lit
  on the last, wrong_fizzle on a wrong one, chain_break, ring_tick / ring_complete (the Binding), spine_fall (a spine shard appearing).

(Dec 21, approved 23:20) Arcane serpents (cast, flight, bite), Void Rift (cast, tear, pull loop, snap) and the Javelin's strike: made (assets/sound/v2/27_Dec21, tools/voidsounds.py), wired in src/MageFx.inl.

(Dec 22, approved with their clips) the Doomcaller's sword (Afterimage, Long Cut, Doom) and six shouts: made (assets/sound/v2/28_Dec22, tools/doomsounds.py, shoutsounds.py), wired in src/DoomFx.inl.
