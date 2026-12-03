"""(Noah, Dec 2: "I also finalized the sound workshop tab so build that") where each sound of the workshop's Sounds tab plays in the
game. Read by tools/sfx_install.py.

Each sound (folder/file, as in docs/workshop/v2/sfx.json) lists its places:
  'id:<sound>'               one of the game's sounds (sheets/sounds.json) that already plays at that moment: its files become his
                             Use takes (played in turn)
  'card:<card>:<slot>'       a weapon's or ability's moment (src/WorkshopPicks.h kCardSnd: "w:<weapon>" draw/swing/heavy/hit, or an
                             ability's impact/cast/linger) - his takes replace the Skyrim sound he picked there in November (his pick,
                             Dec 2: "New takes replace them")
  'trial:<event>'            a trial's moment (kTrialSnd: start, freed, soul, rise, found, inside, slip, break) - the same
  'new'                      a sound of its own (sx_<folder>_<file>); the code plays it by that name (gen::Sound::sx_...)
A sound with nothing here is made into the game's files but has no moment yet (tools/sfx_install.py lists them).
"""

# the Dragon Priests' relics, by the workshop's name: the priest whose relic it is (the cards' names)
RELIC = {'keyhammer': 'vahlok', 'mistblade': 'nahkriin', 'windcutter': 'volsung', 'glacier': 'zahkriisos', 'stormblade': 'otar',
         'sacrifice': 'rahgot', 'griefblade': 'krosis', 'sealbreaker': 'hevnoraak', 'nightcaller': 'vokun', 'arcanemaul': 'morokei'}
RELIC_HIT = {'volsung': 'volsung_light'}   # (a card named for its light swing)
CLASSW = {'radiant_quarterstaff': 'staff', 'carian_wand': 'wand', 'shadowflame_scythe': 'scythe', 'spellbound_rapier': 'rapier'}

M = {
    # ---- the HUD
    '01_UI_and_HUD/ui_move': ['id:ui_move'], '01_UI_and_HUD/ui_select': ['id:ui_select'], '01_UI_and_HUD/ui_back': ['id:ui_close'],
    '01_UI_and_HUD/hitmarker': ['id:hitmarker'], '01_UI_and_HUD/quest_new': ['id:quest_start'], '01_UI_and_HUD/quest_update': ['id:quest_step'], '01_UI_and_HUD/headshot': ['id:headshot'],
    # ---- nights
    '03_Nights_and_Rounds/night_falls': ['id:night_falls'], '03_Nights_and_Rounds/night_start': ['id:night_start'],
    '03_Nights_and_Rounds/round_start': ['id:round_start'], '03_Nights_and_Rounds/round_end': ['id:round_end'],
    '03_Nights_and_Rounds/night_end': ['id:night_end'], '03_Nights_and_Rounds/night_thunder': ['id:night_thunder'],
    '03_Nights_and_Rounds/beam_descend': ['new'],
    # ---- the dead
    '05_The_Dead/flesh_hit': ['id:flesh_hit'], '05_The_Dead/flesh_death': ['id:flesh_death'], '05_The_Dead/swing_claw': ['id:claw_swing'],
    '05_The_Dead/wailer_scream': ['id:wailer_scream'], '05_The_Dead/bloater_burst': ['id:bloater_burst'],
    # ---- bosses and champions
    '06_Bosses_and_Champions/grimmvar_arrive': ['id:boss_arrive'],
    '06_Bosses_and_Champions/boss_breath_in': ['id:boss_breath_wind'], '06_Bosses_and_Champions/boss_breath': ['id:boss_breath'],
    '06_Bosses_and_Champions/boss_claw_raise': ['id:boss_claw_wind'], '06_Bosses_and_Champions/boss_claw': ['id:boss_claw'],
    '06_Bosses_and_Champions/boss_leap': ['id:boss_leap_wind'], '06_Bosses_and_Champions/boss_land': ['id:boss_land'],
    '06_Bosses_and_Champions/boss_quake_warn': ['id:boss_quake_wind'], '06_Bosses_and_Champions/boss_quake': ['id:boss_quake'],
    '06_Bosses_and_Champions/boss_death': ['id:boss_death'], '06_Bosses_and_Champions/champ_arrive': ['id:champ_arrive'],
    '06_Bosses_and_Champions/champ_windup': ['id:champ_telegraph'], '06_Bosses_and_Champions/champ_chain': ['id:champ_chain'],
    '06_Bosses_and_Champions/champ_summon': ['id:champ_summon'], '06_Bosses_and_Champions/champ_enrage': ['id:champ_enrage'],
    # ---- the Echo Altar and its trials
    '08_Echo_Altar_and_Trials/altar_hum_loop': ['id:shrine_hum'], '08_Echo_Altar_and_Trials/altar_open': ['id:coffer_open'],
    '08_Echo_Altar_and_Trials/ring_fill_loop': ['id:rite_hum'], '08_Echo_Altar_and_Trials/trial_fail': ['id:rite_fail'],
    '08_Echo_Altar_and_Trials/trial_done': ['new'], '08_Echo_Altar_and_Trials/soul_taken': ['id:echo_tone_0', 'trial:soul'],
    '08_Echo_Altar_and_Trials/wisp_rise': ['id:wisp_rise', 'trial:rise'], '08_Echo_Altar_and_Trials/hold_reset': ['new', 'trial:slip'],
    '08_Echo_Altar_and_Trials/hold_hum_loop': ['new', 'trial:inside'], '08_Echo_Altar_and_Trials/seal_break': ['new', 'trial:break'],
    '08_Echo_Altar_and_Trials/city_freed': ['id:curse_lifted', 'trial:freed'], '08_Echo_Altar_and_Trials/shout_learned': ['id:shout_learned'],
    # ---- the Tablet of Mysteries
    '09_Tablet_of_Mysteries/tablet_tick': ['id:coffer_spin'], '09_Tablet_of_Mysteries/tablet_land': ['id:coffer_land'],
    '09_Tablet_of_Mysteries/tablet_take': ['id:coffer_take'],
    # ---- flasks
    '16_Flasks/flask_draw': ['id:alch_draw'], '16_Flasks/flask_uncork': ['id:alch_uncork'], '16_Flasks/flask_throw': ['id:alch_throw'],
    '16_Flasks/fire_break': ['new', 'card:ffire_land:impact'], '16_Flasks/frost_break': ['new', 'card:ffrost_land:impact'],
    '16_Flasks/shock_break': ['new', 'card:fshock_land:impact'], '16_Flasks/acid_break': ['new', 'card:facid_land:impact'],
    '16_Flasks/holy_break': ['new', 'card:fholy_land:impact'], '16_Flasks/voidglass_break': ['new', 'card:fvoid_land:impact'],
    '16_Flasks/tier_firestorm': ['new', 'card:ffire_power:impact'], '16_Flasks/tier_frostnova': ['new', 'card:ffrost_power:impact'],
    '16_Flasks/tier_lightningstrike': ['new', 'card:fshock_power:impact'], '16_Flasks/tier_manavoid': ['new', 'card:fvoid_power:impact'],
    # ---- the wonder weapons
    '17_Wonder_Weapons/javelin/draw': ['new', 'card:w:javelin:draw'], '17_Wonder_Weapons/javelin/throw': ['new', 'card:javelin_throw:cast'],
    '17_Wonder_Weapons/javelin/bounce': ['new', 'card:javelin_bounce:impact'],
    '17_Wonder_Weapons/soulcaller/draw': ['new', 'card:w:soulcaller:draw'], '17_Wonder_Weapons/mutagen/draw': ['new', 'card:w:mutagen:draw'],
    '17_Wonder_Weapons/slayer/draw': ['new', 'card:w:slayer:draw'], '17_Wonder_Weapons/slayer/fireball': ['new', 'card:slayer_light:cast'],
    '17_Wonder_Weapons/bane/draw': ['new', 'card:w:bane:draw'], '17_Wonder_Weapons/bane/pillar': ['new', 'card:bane_heavy:impact'],
    '17_Wonder_Weapons/bane/ash_pop': ['new', 'card:bane_light:impact'],
    **{f'17_Wonder_Weapons/{w}/idle_loop': ['new', f'card:w:{w}:idle'] for w in ('soulcaller', 'javelin', 'mutagen', 'slayer', 'bane')},
    # ---- the Tablet's weapons (by their own powers' cards)
    '19_Tablet_Weapons/gravebell/toll': ['new', 'card:gravebell_fifth:impact'],
    '19_Tablet_Weapons/wyrmspine/pierce': ['new', 'card:wyrmspine_pike_hit:impact'], '19_Tablet_Weapons/wyrmspine/heavy': ['new', 'card:wyrmspine_pike_heavy:impact'],
    '19_Tablet_Weapons/rimewick/freeze': ['new', 'card:lanternwick_light:impact'],
    '19_Tablet_Weapons/eclipse/frost_sun': ['new', 'card:eclipse_hit:impact'], '19_Tablet_Weapons/eclipse/heavy': ['new', 'card:eclipse_heavy:impact'],
    '19_Tablet_Weapons/frostmourn/slow': ['new', 'card:frostmourn_hit:impact'], '19_Tablet_Weapons/frostmourn/heavy': ['new', 'card:frostmourn_heavy:impact'],
}
for w, p in RELIC.items():
    M[f'18_Dragon_Priest_Relics/{w}/hit'] = ['new', f'card:{RELIC_HIT.get(p, p + "_hit")}:impact']
    M[f'18_Dragon_Priest_Relics/{w}/heavy'] = ['new', f'card:{p}_heavy:impact']
for w, k in CLASSW.items():
    M[f'13_Class_Weapons/{w}/idle_loop'] = ['new', f'card:w:{k}:idle']
    for slot in ('draw', 'sheathe', 'swing', 'heavy', 'hit'):
        M[f'13_Class_Weapons/{w}/{slot}'] = ['new', f'card:w:{k}:{slot}']


def places(label):
    """its places (see above); every sound with Use takes gets a record of its own unless it plays as one of the game's"""
    return M.get(label, ['new'])

# the sounds the code plays by their own name (gen::Sound::sx_<file>) - each where its moment is in src/
CODE = {'03_Nights_and_Rounds/beam_descend', '08_Echo_Altar_and_Trials/trial_done'}
CODE |= {f'04_Special_Nights/{k}_{s}' for k in ('pack', 'incursion', 'champions', 'bloodfog') for s in ('start', 'ambience_loop')}   # (sheets/events.json)
CODE |= {'01_UI_and_HUD/countdown_tick', '01_UI_and_HUD/countdown_last', '01_UI_and_HUD/style_tag'}
CODE |= {f'06_Bosses_and_Champions/{b}_arrive' for b in ('huntingking', 'gehenoth', 'grahzah', 'minotaur', 'giantbrute', 'ogrimlord', 'plaguedragon', 'echoalduin')} | {f'07_Dragons/{d}_arrive' for d in ('sanguine', 'aether', 'otherworld')}   # (src/Director.cpp ArriveOf)
CODE |= {'11_Movement/slide_start', '11_Movement/slide_loop', '11_Movement/land_heavy'}   # (src/Movement.cpp)

# (Noah, Dec 2: "Keep their own footsteps just delete mine for them" - then "Delete all eight") every kind of the dead walks on a
# requirement mod's body with that mod's own footsteps: his eight footstep sounds are left out of the game
SKIP = {f'05_The_Dead/step_{k}' for k in ('walker', 'runner', 'skeleton', 'draugr', 'hound', 'brute', 'ashspawn', 'hunger')}
CODE |= {'02_Main_Menu/menu_start', '02_Main_Menu/menu_slider', '02_Main_Menu/menu_save_load', '02_Main_Menu/menu_save_delete', '02_Main_Menu/menu_keybind'}   # (src/HudTallyMenu.inl, HudKeybinds.inl, Hud.cpp LoadSave)
CODE |= {'02_Main_Menu/menu_ambience_loop', '03_Nights_and_Rounds/last_kill_slowmo', '03_Nights_and_Rounds/night_wind_loop'}
CODE |= {f'08_Echo_Altar_and_Trials/{k}' for k in ('class_chosen', 'kit_claim', 'armory_buy', 'priest_called', 'priest_slain', 'relic_drop', 'soul_fly', 'felldir_appear')}
CODE |= {'09_Tablet_of_Mysteries/tablet_open', '09_Tablet_of_Mysteries/tablet_roll_loop', '09_Tablet_of_Mysteries/tablet_lowuses', '09_Tablet_of_Mysteries/tablet_break'}
CODE |= {'21_World/glider_open', '21_World/glider_loop', '21_World/glider_close', '20_Shouts/dragons_updraft', '20_Shouts/tiny_terrors', '01_UI_and_HUD/essence_gain', '01_UI_and_HUD/essence_spend', '01_UI_and_HUD/ui_error', '01_UI_and_HUD/kill_confirm', '01_UI_and_HUD/tier_up'}
CODE |= {'21_World/wait_clock', '21_World/save_game'}
CODE |= {f'15_Summons/summon_{k}' for k in ('beasts', 'dead', 'daedra', 'dwemer', 'wild', 'atronachs', 'ash', 'sabrecat', 'vanish')}
CODE |= {f'14_Class_Spells/{l}/{s}' for l in ('fire_line', 'frost_line', 'shock_line', 'sun_line', 'arcane_line', 'walls_line', 'storms_line', 'touch_spells') for s in ('cast', 'land')}   # (src/Picks.cpp SpellSound)
CODE |= {'05_The_Dead/body_thrown', '05_The_Dead/ash_pile', '05_The_Dead/soul_torn', '05_The_Dead/headless'}

# (the Tablet weapons' powers by their effects' owners, src/Tablet.cpp FxScope "tab_<id>_hit" / "_heavy": a card of the owner's own name)
for k, v in {'voiceofmountain/stagger': 'tab_fushammer_hit', 'voiceofmountain/fus': 'tab_fushammer_heavy', 'soulrender/storm': 'tab_soulrender_heavy',
             'chaurusfang/spray': 'tab_chaurus_heavy', 'chaurusfang/acidburst': 'tab_chaurus_hit', 'maceofbound/brand': 'tab_bound_hit',
             'gianttoe/launch': 'tab_giantclub_hit', 'gianttoe/stomp': 'tab_giantclub_heavy',
             'apocrypha/lash': 'tab_apocrypha_hit', 'apocrypha/ring': 'tab_apocrypha_heavy', 'eggsac/splat': 'tab_eggsac_hit',
             'eggsac/spiderlings': 'tab_eggsac_heavy'}.items():
    M[f'19_Tablet_Weapons/{k}'] = ['new', f'card:{v}:impact']
CODE |= {f'12_Elements/{e}/{s}' for e in ('fire', 'frost', 'shock', 'poison', 'holy', 'blood', 'arcane') for s in ('charge_loop', 'travel_loop', 'burst')}   # (src/Picks.cpp SpellSound: on the altar's spells themselves)
CODE |= {f'10_Brews/brew_{k}' for k in ('buy', 'drink', 'refund', 'trollshide', 'wellspring', 'stormrunner', 'bountyhunter', 'laststand', 'gildedtongue', 'dragonsblood', 'packleader', 'gravefury', 'boneburst', 'overflow', 'emberecho', 'manafont', 'volatile', 'quickhand', 'catalyst', 'bladesong', 'spellbinder', 'spellguard', 'quickrevive')}   # (src/Perks.cpp Grant)
CODE |= {f'13_Class_Weapons/{w}/ultimate' for w in ('radiant_quarterstaff', 'carian_wand', 'shadowflame_scythe', 'spellbound_rapier')} | {'17_Wonder_Weapons/slayer/heavy_loop'}
CODE |= {'17_Wonder_Weapons/mutagen/cycle', '17_Wonder_Weapons/mutagen/flask_throw'}
CODE |= {'17_Wonder_Weapons/javelin/charge_loop', '17_Wonder_Weapons/javelin/flight_loop', '17_Wonder_Weapons/javelin/return'}
CODE |= {f'17_Wonder_Weapons/soulcaller/{k}' for k in ('beam_start', 'beam_loop', 'beam_end', 'soul_gain', 'sabrecat')}
CODE |= {f'19_Tablet_Weapons/{k}' for k in ('sweetroll/boom', 'sweetroll/throw', 'sweetroll/song_loop', 'sweetroll/fuse_loop', 'rimewick/blizzard_loop', 'soulrender/trap', 'voiceofmountain/fusrodah', 'maceofbound/burst')}
CODE |= {'19_Tablet_Weapons/apocrypha/squirm_loop', '19_Tablet_Weapons/apocrypha/whisper', '19_Tablet_Weapons/soulrender/full_loop'}
CODE |= {'17_Wonder_Weapons/bane/ash_pull', '17_Wonder_Weapons/slayer/dragon_hit'}
CODE |= {'01_UI_and_HUD/level_up', '01_UI_and_HUD/shout_ready'}
CODE |= {'01_UI_and_HUD/night_tally'}
CODE |= {'01_UI_and_HUD/ui_tab_open', '01_UI_and_HUD/ui_tab_switch', '01_UI_and_HUD/ui_tab_close'}
CODE |= {'01_UI_and_HUD/ui_page'}
CODE |= {f'12_Elements/{e}/{s}' for e in ('fire', 'frost', 'shock', 'poison', 'holy', 'blood', 'arcane') for s in ('charge_full', 'fizzle')}   # (src/Picks.cpp TickCharge)

# (his Sounds tab's elements on the weapons' element arcs and cyclones - src/Gun.cpp FxScope owners arc_<el> / cyclone_<el>)
for el, arc, cyc in (('fire', 'fire', 'fire'), ('frost', 'frost', 'frost'), ('shock', 'shock', 'shock'), ('holy', 'sun', 'white'), ('blood', 'blood', 'blood'),
                     ('arcane', 'arcane', None), ('shadowfire', 'purple', 'violet'), ('wind', None, 'storm')):
    if arc: M[f'12_Elements/{el}/impact'] = ['new', f'card:arc_{arc}:impact']
    if cyc: M[f'12_Elements/{el}/burst'] = ['new', f'card:cyclone_{cyc}:impact']
CODE |= {'16_Flasks/tier_lunartide', '11_Movement/swing_trail'}
CODE |= {'01_UI_and_HUD/ui_equip'}
CODE |= {f'05_The_Dead/{k}' for k in ('limb_cut', 'limb_smash', 'limb_tear', 'limb_ash', 'limb_shatter', 'limb_blast', 'limb_land', 'legless_fall', 'crawl_bite')}   # (src/Limbs.cpp)
# (Noah, Dec 2: the bottle drink taken out - his pick, the altar's blessing with Skyrim's blessing sound) the bottle's and the drink's
# sounds no longer have a moment
SKIP |= {'10_Brews/brew_bottle_toss', '10_Brews/brew_bottle_break', '10_Brews/brew_drink', '10_Brews/brew_buy'}
# (Noah, Dec 3: "Reuse the menu-move takes") made from his menu-move takes by tools/sfx_reuse.py - sfx_install.py keeps them as they are
REUSE = {'01_UI_and_HUD/ui_select', '01_UI_and_HUD/ui_tab_open', '01_UI_and_HUD/ui_tab_switch'}
