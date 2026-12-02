"""(Noah, Dec 1: "write me a well engineered Eleven prompt for anything that would need a sound effect in my entire mod and I will
get them for you in their own folders") every sound the mod needs, as an ElevenLabs Sound Effects prompt, grouped in the folders he
saves them into - written to docs/workshop/v2/sfx.json for the workshop's Sounds tab.

(Dec 1, his picks: Skyrim body, BO3 punch, with every signature of both - see PUNCH ... CRYPT below.)

How each prompt is built (what ElevenLabs' sound model answers best):
  - one sound event per prompt, named the way a sound designer would (source, action, material), then its shape in time (attack,
    body, tail) and its tone (pitch, weight, texture), then the perspective: world sounds dry and close (the game places them in
    3D and adds the room), menu and stinger sounds clean and centred;
  - the mod's own sound: Black Ops 3 Zombies punch on a Skyrim body - heavy, designed, a little larger than life, dark fantasy;
  - every element keeps one palette everywhere (fire roars and crackles, frost cracks like glass, ...) so a weapon, a spell and a
    flask of the same element sound related;
  - the settings beside each: its length in seconds, Loop on for anything that plays on and on, and prompt influence (higher = more
    literal; lower for atmospheres), and how many takes to keep (sounds heard over and over get 3 so the game can vary them).
"""
import json, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs' / 'workshop' / 'v2' / 'sfx.json'

DRY = 'Dry and close, no reverb, no music, no voices.'
CLEAN = 'Clean and centred, no music, no voices.'
STING = 'Cinematic, short natural tail, no melody, no voices.'
LOOPN = 'Seamless even loop, no music, no voices.'

# (Noah, Dec 1: "The sounds need to sound like bo3 and skyrim combined in the best way possible"; his picks: Skyrim body, BO3 punch -
# and every signature of both) the layers each prompt is given after its own description: Skyrim's materials, magic, Thu'um and
# crypts in the body; Black Ops 3 Zombies' mix, round-change stingers, wonder-weapon whine, Element 115 crackle and ghoulish gore on top
PUNCH = 'Punchy AAA zombies-game mix: hard transient, deep sub-bass, crisp detail.'
NORDIC = 'Nordic forged steel, leather and bone.'
MAGIC = 'Skyrim-style magic with a faint eerie occult electric crackle beneath.'
STINGER = 'A deep ominous bell toll over a heavy Nordic war drum.'
WONDER = 'An otherworldly rising whine and buzzing hum into a heavy discharge.'
GHOUL = 'Gnarly ghoulish flesh and gore.'
EPIC = 'Nordic war drums, an ancient horn, dragon-shout force.'
CRYPT = 'Dusty, hollow ancient-crypt air.'

F = []          # folders: {'id', 'name', 'about', 'lay', 'items': [...]}
cur = None


def folder(fid, name, about, lay=()):
    """a folder, and the layers every sound in it gets (Skyrim body, BO3 punch - in the proportions that folder wants)"""
    global cur
    cur = {'id': fid, 'name': name, 'about': about, 'lay': list(lay), 'items': []}
    F.append(cur)


def s(file, what, prompt, secs, tail=DRY, loop=False, infl=0.5, takes=1, lay=None, add=()):
    """one sound: its file name (saved as <file>.wav, or <file>_1.wav, _2... for several takes), what it is for, the prompt - its
    own description first (what ElevenLabs weighs most), then its layers, then its perspective"""
    base = list(cur['lay'] if lay is None else lay)
    L = (list(add) + [a for a in base if a not in add])[:3]      # (its own picks first; three layers at most, so the sound stays clear)
    prompt = prompt.strip(); prompt = prompt[0].upper() + prompt[1:]
    p = ' '.join([prompt] + L + ([tail] if tail else []))
    if len(p) > 450 and tail == DRY:                              # (ElevenLabs refuses prompts over 450 characters: the short tail)
        p = ' '.join([prompt] + L + ['Dry, no music, no voices.'])
    assert len(p) <= 450, (file, len(p))
    cur['items'].append({'file': file, 'what': what, 'prompt': p, 'secs': secs, 'loop': loop, 'infl': infl, 'takes': takes})


# ======================================================================================== the elements: one palette each
EL = {
    'fire': dict(name='Fire', pal='roaring flame, crackling embers and a gas-ignition whoomp',
                 cast='A fireball leaving the hand: sharp gas-ignition whoomp into a short roaring flame rush',
                 charge='Flames gathering and swirling in a cupped hand: low rolling fire roar with soft crackles, slowly building pressure',
                 travel='A fireball flying past: dense rushing flame roar with fluttering fire and spitting embers',
                 impact='A fireball hitting a body: punchy fiery thump, flame burst and a spray of crackling embers',
                 burst='A large fire explosion: deep concussive boom, rolling fireball roar, embers raining and crackling as it fades',
                 linger='A patch of ground burning: steady crackling fire with small pops and a low roar',
                 hit='A melee hit that bursts into flame on the target: quick flesh thud with a sharp fire flare and ember crackle',
                 kill='A zombie bursting into flames and collapsing into a pile of ash: fierce flame flare, crackling burn, dry ash crumbling and settling'),
    'frost': dict(name='Frost', pal='crystalline ice cracking like glass, a cold hissing wind and frost crunch',
                  cast='An ice spike fired from the hand: sharp crystalline crack and a cold whistling whoosh',
                  charge='Frost gathering in a hand: icy hissing wind, faint crystalline tinkles, ice slowly crackling as it forms',
                  travel='An ice shard flying past: cold whistling whoosh with glassy shimmering tinkles',
                  impact='An ice shard hitting a body: hard glassy crack, crunchy frost burst and small ice fragments scattering',
                  burst='A frost explosion: deep frozen boom, a ring of ice cracking outward, shards tinkling down',
                  linger='A patch of ground frozen over: faint cold wind hiss with occasional ice creaks and tiny cracks',
                  hit='A melee hit that freezes the target: dull flesh thud with a sharp ice crackle spreading over it',
                  kill='A frozen zombie shattering into ice: loud crystalline shatter, heavy ice chunks crashing and sliding on stone, tinkling shards settling'),
    'shock': dict(name='Shock', pal='high-voltage electric crackle, sharp arc zaps and a buzzing hum',
                  cast='A lightning bolt fired from the hand: sharp electric snap into a crackling zap',
                  charge='Electricity building in a hand: rising buzzing hum with skittering arcs and small static snaps',
                  travel='A ball of lightning flying past: fizzing high-voltage crackle with a buzzing doppler whoosh',
                  impact='A lightning bolt hitting a body: loud electric crack, sizzling zap and a short buzz',
                  burst='A lightning explosion: thunderous electric crack, branching arcs spitting outward, a rumbling thunder tail',
                  linger='A charged patch of ground: crackling arcs jumping and a low electrical buzz',
                  hit='A melee hit that arcs lightning: flesh thud with a sharp electric zap that jumps away',
                  kill='A zombie electrocuted until it drops: violent sputtering electric crackle, sizzling flesh, a charred pop and the body falling'),
    'shadowfire': dict(name='Shadowfire', pal='violet dark fire, a low demonic whoosh, reversed swells and a distorted sub rumble',
                       cast='Dark violet fire thrown from the hand: reversed swell into a hollow demonic whoosh',
                       charge='Dark fire gathering in a hand: low distorted rumble, hollow breathy swirl, a sinister rising tone',
                       travel='A bolt of dark fire flying past: hollow roaring whoosh with an eerie warbling undertone',
                       impact='Dark fire hitting a body: heavy muffled thump, a hiss of corrupted flame and a sub drop',
                       burst='A dark fire explosion: deep distorted boom, a sucking implosion then outward rush of hollow flame',
                       linger='Ground burning with dark violet fire: low ominous crackle and a deep pulsing drone',
                       hit='A melee hit branding the target with dark fire: thud with a sinister hiss and a short reversed swell',
                       kill='A zombie consumed by violet shadowfire, its soul torn out: hollow flame roar, a reversed sucking whoosh and a deep sub thump'),
    'holy': dict(name='Holy and sun', pal='bright radiant shimmer, a warm tonal swell and a solar-flare whoosh',
                 cast='A bolt of sunlight released from the hand: bright shimmering chime into a warm whoosh',
                 charge='Sunlight gathering in a hand: rising warm tonal hum with sparkling shimmer, growing brighter',
                 travel='A ball of radiant light flying past: airy bright whoosh with a sparkling shimmer trail',
                 impact='Holy light hitting a body: bright tonal ping, searing sizzle and a soft radiant burst',
                 burst='A burst of sunfire: brilliant swelling tone into a bright concussive flash boom and a shimmering fade',
                 linger='A pool of holy light on the ground: soft sustained shimmering tone with gentle sparkles',
                 hit='A melee hit that sears with light: thud with a bright ringing ping and a short sizzle',
                 kill='A zombie disintegrating into light: searing sizzle, a rising bright tone and the body crumbling into drifting sparkles'),
    'poison': dict(name='Poison and acid', pal='wet bubbling, an acidic sizzle, viscous splatter and hissing gas',
                   cast='A glob of acid flung from the hand: wet viscous splat-whoosh with a fizzing hiss',
                   charge='Poison gathering in a hand: thick bubbling and gurgling with a faint acidic fizz',
                   travel='A glob of venom flying past: wet wobbling whoosh with dripping sizzle',
                   impact='Acid hitting a body: wet splatter and an aggressive acidic sizzle',
                   burst='A poison explosion: wet bursting splat, a cloud of hissing gas spreading and dripping fizz',
                   linger='A pool of acid on the ground: constant bubbling, popping and sizzling',
                   hit='A melee hit that poisons: flesh thud with a wet squelch and a short acid hiss',
                   kill='A zombie melting into bubbling acid: heavy wet sizzle, flesh dissolving and collapsing, gurgling bubbles'),
    'arcane': dict(name='Arcane', pal='a deep resonant magical thrum, a glassy harmonic ring and crystalline sparkle',
                   cast='An arcane bolt fired from the hand: deep resonant thrum with a glassy harmonic ring',
                   charge='Arcane power gathering in a hand: pulsing sub thrum with shimmering glassy harmonics rising',
                   travel='An arcane orb flying past: humming resonant whoosh with a crystalline sparkle trail',
                   impact='An arcane bolt hitting a body: punchy magical thud with a ringing glass-harmonic burst',
                   burst='An arcane explosion: sucking implosion then a huge resonant boom with glassy shards of sound ringing out',
                   linger='A field of arcane energy on the ground: low pulsing hum with shimmering glassy overtones',
                   hit='A melee hit that bursts with magic: thud with a bright resonant magical ping',
                   kill='A zombie dissolving into arcane particles: resonant implosion, crystalline sparkle and a soft magical pop'),
    'blood': dict(name='Blood', pal='thick wet blood splatter, a visceral squelch, a heartbeat-like pulse and a draining slurp',
                  cast='A spray of blood magic thrown from the hand: wet visceral whoosh with a thick splash',
                  charge='Blood magic gathering in a hand: slow heavy heartbeat-like pulses under wet swirling liquid',
                  travel='A bolt of blood flying past: wet fluttering whoosh with dripping',
                  impact='A blood bolt hitting a body: thick wet splatter and a meaty thud',
                  burst='A blood explosion: violent wet burst, heavy splatter raining down and a deep thump',
                  linger='A pool of blood magic on the ground: slow thick bubbling and a faint heartbeat pulse',
                  hit='A melee hit that drains blood: flesh thud with a wet squelch and a short sucking slurp',
                  kill='A zombie bursting into a cloud of blood mist: wet explosive pop, heavy splatter and dripping'),
    'spirit': dict(name='Spirit', pal='an ethereal ghostly whoosh, an airy breath-like moan (not a human voice) and a glassy soul-gem hum',
                   cast='A spirit bolt released from the hand: airy ghostly whoosh with a glassy soul-gem chime',
                   charge='Spirit energy gathering in a hand: breathy ethereal swirl and a rising glassy hum',
                   travel='A wisp of soul light flying past: soft ghostly whoosh with a faint glassy shimmer',
                   impact='A spirit bolt hitting a body: hollow ethereal thump with a ghostly airy burst',
                   burst='A spirit explosion: rushing ghostly wind outward, a hollow boom and fading ethereal moans of air',
                   linger='A haunted patch of ground: low airy ghostly drone with faint ethereal swirls',
                   hit='A melee hit that pulls at the soul: thud with a short ghostly whoosh and glassy shimmer',
                   kill="A zombie's soul ripped out of its body: a sharp rising ethereal whoosh drawn upward, a glassy ring and the body slumping"),
    'wind': dict(name="Wind and Thu'um", pal='a powerful gust blast, an air-pressure shockwave and rushing wind',
                 cast='A blast of wind thrown from the hand: sharp air-pressure punch into a rushing gust',
                 charge='Wind gathering around a hand: swirling rising air, pressure building, a low whistle',
                 travel='A blade of wind flying past: fast rushing whoosh with a whistling edge',
                 impact='A wind blast hitting a body: hard air punch and a flapping gust',
                 burst='A shockwave of force: deep concussive air blast, debris and dust thrown outward, a rushing wind tail',
                 linger='A swirling vortex on the ground: steady whirling wind with dust and debris',
                 hit='A melee hit with a burst of wind: thud with a sharp air punch that knocks back',
                 kill='A zombie blown apart by a force blast: concussive air punch, the body thrown and tumbling, dust scattering'),
}

folder('12_Elements', 'The elements', 'The ten elements\' own sounds, used by every spell, weapon, flask and ability of that element: the cast, charge, '
       'flight, impact, explosion, burning ground, and (your picks) the hit burst on an enemy at each weapon hit and the element kill effect. '
       'Save each element in its own folder inside this one (12_Elements/fire/...).', lay=(MAGIC, PUNCH))
for el, e in EL.items():
    pre = f'Fantasy game magic, {e["pal"]}. '
    s(f'{el}/cast', f'{e["name"]}: a spell cast', pre + e['cast'] + '. Fast attack, about 0.8 seconds.', 0.8, takes=3)
    s(f'{el}/charge_loop', f'{e["name"]}: charging (loops while held)', pre + e['charge'] + '.', 3, tail=LOOPN, loop=True, infl=0.4)
    s(f'{el}/charge_full', f'{e["name"]}: full charge reached', pre + 'Full charge reached: a bright rising swell that peaks with a satisfying click-like flare. Short.', 1.0)
    s(f'{el}/fizzle', f'{e["name"]}: let go too early - the power gutters out', pre + 'The gathered power sputtering out: a falling deflating whoosh with a weak fizzle. Short.', 0.8)
    s(f'{el}/travel_loop', f'{e["name"]}: a bolt in flight (loops on the projectile)', pre + e['travel'] + '.', 2, tail=LOOPN, loop=True, infl=0.4)
    s(f'{el}/impact', f'{e["name"]}: a bolt lands', pre + e['impact'] + '. About 1 second.', 1.0, takes=3)
    s(f'{el}/burst', f'{e["name"]}: a big explosion / area burst', pre + e['burst'] + '.', 2.5, takes=2)
    s(f'{el}/linger_loop', f'{e["name"]}: its ground effect (loops while it lasts)', pre + e['linger'] + '.', 4, tail=LOOPN, loop=True, infl=0.35)
    s(f'{el}/hit_burst', f'{e["name"]}: the burst on an enemy at each weapon hit (your pick)', pre + e['hit'] + '. Under half a second of body.', 0.6, takes=3, add=(GHOUL,))
    s(f'{el}/kill', f'{e["name"]}: the kill effect - how an enemy dies to this element (your pick)', pre + e['kill'] + '.', 1.8, takes=2, add=(GHOUL,))

# ======================================================================================== UI and the HUD
folder('01_UI_and_HUD', 'UI and the HUD', 'The menus we draw in game (Tab ring, journal, inventory, Echo Altar menu) and the HUD\'s callouts.')
UIP = 'Fantasy game interface sound in carved stone and forged iron, crisp and rewarding like a zombies-shooter HUD. '
s('ui_move', 'Moving between menu choices', UIP + 'A soft short stone tick with a faint ember crackle. Very short and subtle.', 0.3, tail=CLEAN, takes=3)
s('ui_select', 'Choosing something', UIP + 'A firm stone clack with a warm metallic ring and a small ember flare. Short.', 0.5, tail=CLEAN)
s('ui_back', 'Backing out / closing', UIP + 'A soft low stone slide and a muffled thud. Short.', 0.4, tail=CLEAN)
s('ui_tab_open', 'The Tab ring opens', UIP + 'A heavy stone ring turning into place with a deep grinding whoosh and an ember flare. About 0.8 seconds.', 0.8, tail=CLEAN)
s('ui_tab_close', 'The Tab ring closes', UIP + 'A stone ring sliding shut with a short grind and a low thud.', 0.6, tail=CLEAN)
s('ui_tab_switch', 'Switching the Tab ring\'s four signs', UIP + 'A quick stone rotation click with a gold shimmer.', 0.4, tail=CLEAN)
s('ui_page', 'Turning a journal page', UIP + 'An old thick parchment page turning, a crisp leathery flip.', 0.6, tail=CLEAN, takes=2)
s('ui_equip', 'Equipping an item', UIP + 'A weapon grip settling into a gauntleted hand: leather creak and a metallic clink.', 0.5, tail=CLEAN)
s('ui_error', 'Not allowed / not enough essence', UIP + 'A dull low stone knock twice with a muted buzz, clearly negative. Short.', 0.5, tail=CLEAN)
s('essence_gain', 'Cursed Essence earned on a kill (the blue +10s flying in)', UIP + 'A small bright magical blip with a glassy blue shimmer, like a soul gem being touched. Very short.', 0.3, tail=CLEAN, takes=3)
s('essence_spend', 'Essence spent at the altar', UIP + 'Magical blue essence draining away in a quick swirling whoosh ending in a coin-like stone clink.', 0.8, tail=CLEAN)
s('hitmarker', 'The hit marker (a hit on one of the dead)', 'Game hit-marker sound: a crisp tight tick with a meaty undertone, satisfying and very short.', 0.2, tail=CLEAN, takes=3)
s('headshot', 'A head hit', 'Game headshot confirm: a sharp bony crack with a bright metallic ping, very satisfying and short.', 0.4, tail=CLEAN, takes=2)
s('kill_confirm', 'A kill (under the body\'s own sound)', 'Game kill-confirm: a deep punchy thump with a short low ring, felt more than heard.', 0.4, tail=CLEAN)
s('style_tag', 'A style callout pops (multi-kill and the like)', UIP + 'A punchy ember-flare whoosh and a bright stone clang. Short and rewarding.', 0.7, tail=CLEAN)
# (Dec 1 night: "This should be the shout fully charge sound not the ultimate meter since we don't have ultimate bars anymore")
s('shout_ready', 'A shout fully charged (ready to use again)', 'Thu\'um ready: a low rising draconic rumble swelling into a short resonant ancient horn note and a soft breath of wind.', 1.5, tail=STING, add=(EPIC,))
s('tier_up', 'A weapon climbs a tier (Tier I, II, III, Ascended)', 'Weapon upgrade: a heavy forge anvil strike, a magical rising shimmer and a deep resonant boom.', 2.0, tail=STING, add=(MAGIC, PUNCH))
s('level_up', 'Your level rises', 'Level up: a warm rising magical swell with a bright ringing finish.', 2.0, tail=STING, add=(MAGIC, EPIC))
s('perk_used', 'A perk used (its key)', UIP + 'A sharp magical activation: quick rising whoosh into a firm resonant pulse.', 0.8, tail=CLEAN)
s('quest_update', 'A quest step done (the quest list on the HUD)', UIP + 'A quill scratch and a soft warm chime.', 1.0, tail=CLEAN)
s('quest_new', 'A new quest begins', 'Quest start: a low ominous swell.', 2.5, tail=STING, add=(EPIC,))
s('night_tally', 'The night\'s tally mark carved in stone with sparks (the round counter)', 'A tally mark chiselled into stone: a sharp stone crack, sparks spitting, grit falling, like a zombies round-change hit.', 2.0, tail=STING, takes=2, add=(STINGER,))
s('countdown_tick', 'The 10-second countdown before a night', 'A deep heavy clock-like stone tick with a low thud, ominous.', 0.6, tail=CLEAN)
s('countdown_last', 'The countdown\'s last second', 'A deep heavy stone tick with a reverse swell building into a sudden cut.', 1.0, tail=CLEAN)

folder('02_Main_Menu', 'Main menu and loading', 'Our own main menu, Load, Settings and the character creator.', lay=(NORDIC,))
s('menu_ambience_loop', 'Behind the main menu (under the menu music)', 'Rising embers and sparks from a great fire: soft constant crackle and a distant low wind.', 10, tail=LOOPN, loop=True, infl=0.3)
s('menu_start', 'NEW / CONTINUE chosen', 'Game start: a deep cinematic boom, a distant dragon-like rumble and embers bursting.', 3, tail=STING, add=(EPIC, STINGER))
s('menu_slider', 'A settings slider dragged (each step)', 'A tiny stone click, very short and subtle.', 0.15, tail=CLEAN, takes=2)
s('menu_save_load', 'A save loading', 'A heavy stone door sliding open with a magical whoosh.', 2, tail=STING)
s('menu_save_delete', 'A save deleted', 'A page torn and burned: a quick paper rip and a flare of fire dying out.', 1.2, tail=CLEAN)
s('menu_keybind', 'A key rebound', 'A metal latch snapping into place with a faint magical ping.', 0.4, tail=CLEAN)

# ======================================================================================== nights
folder('03_Nights_and_Rounds', 'Nights and rounds', 'The night cycle: dusk, the night beginning and ending, the rounds within it, the dead arriving.', lay=(CRYPT,))
s('night_falls', 'Dusk: a night is coming (warning)', 'Dusk warning: a distant mournful Nordic horn, cold wind rising, a slow ominous swell.', 5, tail=STING, infl=0.4, add=(STINGER,))
s('night_start', 'The night begins: the dead rise', 'The night begins: a huge deep impact, a cracking thunderclap and a rising dissonant drone, like a zombies round-change stinger.', 5, tail=STING, add=(STINGER, PUNCH))
s('round_start', 'A new round within the night', 'Round change: a short scraping metallic shriek swell, ominous.', 3, tail=STING, add=(STINGER,))
s('round_end', 'A round survived', 'Round survived: a deep resonant release fading into hollow wind.', 3, tail=STING, add=(STINGER,))
s('night_end', 'Dawn: the night survived', 'Dawn, the night survived: a warm triumphant swell, a deep resonant bell and rising airy light, the dark lifting.', 5, tail=STING, add=(EPIC,))
s('last_kill_slowmo', 'The night\'s last kill (two seconds at a fifth, the view drawn in)', 'Slow-motion last kill: a deep pitched-down whoosh, a muffled heartbeat thump and a long reverse swell.', 2.5, tail=STING, add=(PUNCH,))
s('beam_descend', 'The dead come down a red beam of light from the sky', 'A beam of red light slamming down from the sky: a descending occult electric whine into a heavy thud and a crackling hum.', 2, takes=3, add=(PUNCH,))
# (Dec 1 night: "the enemies dont come from the ground anymore" - they come down a red beam: beam_descend) no rise_ground
s('night_thunder', 'Distant thunder in the night', 'Distant rolling thunder far away over mountains, low and long.', 6, tail='No music, no voices.', infl=0.35, takes=3)
s('night_wind_loop', 'The night air between fights', 'A cold eerie night wind over an empty town, faint distant creaks.', 15, tail=LOOPN, loop=True, infl=0.3)

folder('04_Special_Nights', 'Special nights', 'The four special nights: each a start stinger and its own ambience under the whole night.', lay=(CRYPT,))
for nid, nm, st, amb in [
        ('pack', 'The Pack', 'A pack of beasts arriving: overlapping feral howls in the distance and a heavy drum hit', 'Distant feral howls and snarls echoing through the night, wind'),
        ('incursion', 'Daedric Incursion', 'A daedric portal tearing open: a deep demonic rumble, a ripping roar and screeching wings', 'An oppressive daedric hum, distant screeches and flapping wings'),
        ('champions', 'Armored Champions', 'Heavy armour marching: a massive iron gate slamming and a deep war drum', 'A cold iron hum with distant clanking armour'),
        ('bloodfog', 'Blood Fog', 'A thick fog rolling in: a deep heartbeat thump and a rising wet whisper of air', 'A low droning fog with slow distant heartbeats and drifting ghostly airy roars')]:
    s(f'{nid}_start', f'{nm} begins', f'Special night begins: {st}.', 4, tail=STING, add=(STINGER,))
    s(f'{nid}_ambience_loop', f'{nm}: under the whole night', f'{amb}.', 15, tail=LOOPN, loop=True, infl=0.3)

# ======================================================================================== the dead
folder('05_The_Dead', 'The dead', 'The sounds the mod adds to the dead (their own models keep their voices): steps, swings, hits, deaths.', lay=(GHOUL, PUNCH))
Z = 'Undead horror game sound. '
for k, nm, step in [('walker', 'Walkers and shamblers', 'slow dragging footsteps of a rotting zombie on stone, one foot scraping'),
                    ('runner', 'Deranged runners', 'fast frantic bare footsteps of a running zombie on stone'),
                    ('skeleton', 'Skeletons', 'bony clattering footsteps of a skeleton on stone, rattling joints'),
                    ('draugr', 'Rag Draugr', 'heavy shuffling footsteps of an ancient armoured corpse, old metal and cloth'),
                    ('hound', 'The Feral Death Hound', 'heavy clawed paws of a large undead hound running on stone'),
                    ('brute', 'Hulking Draugr, Frost Brute, Ogrim', 'massive heavy stomping footsteps of a huge brute, ground thudding'),
                    ('ashspawn', 'Ash Spawn and Immolators', 'crunching footsteps of a creature made of ash and cinder, embers crackling'),
                    ('hunger', 'The Hunger', 'quick sinewy wet footsteps with claws clicking on stone')]:
    s(f'step_{k}', f'{nm}: a footstep', Z + step[0].upper() + step[1:] + '. One single footstep.', 0.5, takes=3, lay=(CRYPT, PUNCH))
s('swing_claw', 'One of the dead swings at you', Z + 'A fast claw swipe through the air, a sharp ragged whoosh.', 0.5, takes=3)
s('hit_player', 'The dead hit you', Z + 'A brutal claw hit on a person: a meaty slash and a heavy thud.', 0.6, takes=3)
s('flesh_hit', 'One of the dead takes a hit (under the weapon\'s own)', Z + 'A heavy wet hit into rotting flesh, a meaty thwack.', 0.4, takes=3)
s('flesh_death', 'One of the dead falls (the body gives way)', Z + 'A rotting body collapsing to the ground: bones cracking, a heavy limp thud.', 1.2, takes=3)
s('body_thrown', 'A heavy throws a body', Z + 'A body flung through the air: a whoosh and a heavy tumbling impact on stone.', 1.2, takes=2)
s('soul_torn', 'A kill by shadow, spirit or arcane tears the soul out (the white beam)', 'A soul ripped out of a body into a white beam: a sharp rising ethereal shriek of air (not a voice), a glassy ring and a hollow boom.', 2, takes=2, add=(MAGIC,))
s('ash_pile', 'A fire kill burns to a pile of ash', 'A burning body crumbling into ash: crackling embers, dry ash collapsing and hissing out.', 2, takes=2)
s('headless', 'A head knocked off', Z + 'A head torn off: a wet crunch and a bony pop, a thud as it lands.', 1.0, takes=2)
s('wailer_scream', 'A screamer calls the horde faster', 'A horrific inhuman shriek of an undead creature, distorted and piercing, echoing.', 2, tail='No music.')
# (Noah, Dec 1 night: "make it so all enemy limbs are able to fall off ... from spells bows or melee weapons" - every weapon its own
# way, during the fight and on the kill, legless ones crawling; and "Yes, make them" for their sounds)
s('limb_cut', 'A limb cut off by a blade', Z + 'A blade chopping clean through a rotting arm: a sharp wet slice, a bone snapping through and a spurt.', 0.8, takes=3)
s('limb_smash', 'A limb smashed off by a blunt weapon', Z + 'A heavy blunt blow smashing a rotten limb clean off: a deep bone crunch, splintering and a wet splatter.', 0.9, takes=3)
s('limb_tear', 'A limb torn off by an arrow or bolt', Z + 'An arrow thwacking into a rotting limb and ripping it away: a hard thunk, tearing sinew and a wet rip.', 0.8, takes=3)
s('limb_ash', 'A limb burnt to ash by fire', Z + 'A burning arm collapsing into ash: a sharp flare of flame, fast crackling and dry ash crumbling away.', 1.2, takes=3)
s('limb_shatter', 'A frozen limb shattering', Z + 'A frozen rotten arm shattering: a crisp ice crack, the limb bursting into icy chunks that clatter on stone.', 1.0, takes=3)
s('limb_blast', 'A limb blasted apart by shock', Z + 'Lightning blasting a rotten arm apart: a violent electric crack, a wet burst of flesh and a sizzle.', 0.9, takes=3)
s('limb_land', 'A severed limb hits the ground', Z + 'A severed rotting arm landing on stone: a heavy meaty slap, a small bounce and a wet roll.', 0.6, takes=3)
s('legless_fall', 'One of the dead falls as its legs go', Z + 'A body collapsing to the ground as its legs give way: a heavy fall, a meaty slam on stone and a scrape.', 1.0, takes=3)
s('crawl_drag_loop', 'A legless one dragging itself at you', Z + 'A rotting body dragging itself across stone by its hands: slow wet scrapes, fingers clawing, cloth and flesh sliding.', 4, tail=LOOPN, loop=True, infl=0.4, takes=3)
s('crawl_bite', 'A crawler bites at your ankles', Z + 'A crawling corpse lunging up to bite: a quick scrape forward and a hard snap of rotten teeth.', 0.7, takes=3)
s('bloater_burst', 'A bloated corpse bursts', 'A swollen corpse exploding: a wet gassy burst, splattering gore and a hissing cloud.', 1.5)

folder('06_Bosses_and_Champions', 'Bosses and champions', 'Arrival stingers and the big attacks.', lay=(PUNCH,))
for b, nm, st in [('grimmvar', 'Grimmvar (Vile dragon, every 10th night)', 'a vile dragon rising: a huge rotten roar, wet wings tearing the air and a massive impact'),
                  ('huntingking', 'The Hunting Ground King', 'a monstrous king arriving: a deep guttural bellow, heavy chains and a ground-shaking stomp'),
                  ('gehenoth', 'Gehenoth', 'a colossal daedric beast arriving: a cavernous roar, grinding stone and a deep sub boom'),
                  ('grahzah', 'Grahzah (Necro dragon)', 'a necromantic dragon arriving: a skeletal rattling roar, ghostly wind and a dark boom'),
                  ('minotaur', 'Minotaur Lord', 'a minotaur charging in: a furious bull snort-roar and hooves pounding'),
                  ('giantbrute', 'Giant Brute Berserker', 'a giant berserker arriving: a primal roar and massive footsteps shaking the ground'),
                  ('ogrimlord', 'Ogrim Lord', 'a huge ogrim arriving: a deep wet bellow and heavy belly-slapping stomps'),
                  ('plaguedragon', 'Plague Dragon', 'a plague dragon arriving: a choking gurgling roar and a cloud of hissing gas'),
                  ('echoalduin', 'The Echo of Alduin', 'the world-eater\'s echo arriving: an apocalyptic deep roar, the sky cracking with thunder and fire')]:
    s(f'{b}_arrive', f'{nm}: arrives', f'Boss arrival: {st}. Epic and terrifying.', 5, tail=STING, add=(EPIC, GHOUL))
s('boss_breath_in', 'A dragon boss breathes in (telegraph)', 'A huge dragon inhaling: a deep rushing suck of air rising in pitch, building menace.', 1.5)
s('boss_breath', 'A dragon boss\'s breath lands near you', 'A dragon fire breath blast hitting the ground: a massive roaring torrent of flame and crackling.', 3)
s('boss_claw_raise', 'A boss raises its claws (telegraph)', 'A giant creature rearing up: a heavy leathery stretch, a low growl rising and scraping claws.', 1.2)
s('boss_claw', 'A boss claw strike lands', 'A gigantic claw slamming into stone: crushing impact, rocks cracking, debris.', 1.5)
s('boss_leap', 'A boss crouches to leap (telegraph)', 'A huge beast crouching: heavy muscles tensing, ground crunching, a building growl.', 1.2)
s('boss_land', 'A boss lands from its leap', 'A massive creature landing: a thunderous ground-shaking impact and falling rubble.', 2)
s('boss_quake_warn', 'The ground rumbles before an eruption', 'A deep earthquake rumble building under the ground, stones rattling.', 2)
s('boss_quake', 'The ground bursts (eruption)', 'The ground exploding upward: a violent rock eruption, stone shattering and debris raining.', 2.5)
s('boss_death', 'A boss falls', 'A giant monster dying: a long agonized roar fading into a massive body crash and rubble.', 5, tail=STING, add=(STINGER,))
s('champ_arrive', 'A champion takes the field', 'Elite enemy arrival: a heavy armoured slam, a war horn blast and a rising drone.', 3, tail=STING, add=(NORDIC, STINGER))
s('champ_windup', 'A champion\'s ability wind-up', 'An ominous magical wind-up: a rising dark hum with clanking armour.', 1.2)
s('champ_chain', 'The Reaper\'s chain bites', 'A heavy spectral chain whipping and snapping tight with a metallic clang.', 1)
s('champ_summon', 'A champion raises the dead', 'Necromancy: the ground cracking open with a deep hollow whoosh and bones rattling.', 2, add=(GHOUL, MAGIC))
s('champ_enrage', 'A champion is enraged', 'An armoured brute enraged: a furious roar with a red-hot fire flare.', 2)

folder('07_Dragons', 'Dragons', 'Skyrim\'s dragons keep their own voices; these are the mod\'s word-dragons\' arrivals.', lay=(EPIC, PUNCH))
for d, nm, st in [('sanguine', 'Sanguine (flesh)', 'a dragon of flesh: wet tearing sinew, a deep throaty roar and a pounding heartbeat'),
                  ('aether', 'Aether (time)', 'a dragon of time: a reversed roar, a ticking warping drone and shimmering glass'),
                  ('otherworld', 'Otherworld (undoing)', 'a dragon of undoing: a roar that tears like ripping reality, a hollow void whoosh and static')]:
    s(f'{d}_arrive', f'{nm}: arrives', f'Dragon arrival: {st}. Epic.', 5, tail=STING, add=(WONDER,))
s('dragon_word', 'A word-dragon\'s word lands on you', 'A dragon shout\'s force wave hitting: a deep concussive air blast with a reverberant rumble (no words, no voice).', 2)

# ======================================================================================== the Echo Altar
folder('08_Echo_Altar_and_Trials', 'The Echo Altar and its trials', 'Each city\'s altar, its four trials and freeing the city.', lay=(MAGIC, CRYPT))
s('altar_hum_loop', 'The altar hums when you stand near it', 'An ancient stone altar humming with magic: a low warm resonant drone with faint glassy overtones.', 8, tail=LOOPN, loop=True, infl=0.35)
s('altar_open', 'The altar menu opens', 'Ancient stone grinding open with a magical blue flare and a deep resonant tone.', 1.2, tail=CLEAN)
s('class_chosen', 'Your class chosen (its kit goes into your pack)', 'A solemn vow: a deep bell-like boom, a magical surge and armour clanking into place.', 3, tail=STING, add=(EPIC, NORDIC))
s('kit_claim', 'Claiming your weapon, armour and spells', 'Weapons and armour gathered: metal and leather settling, a magical shimmer.', 1.5, tail=CLEAN)
s('armory_buy', 'Buying in the Armory', 'A heavy weapon taken off a rack: metal scrape and a firm clank.', 1, tail=CLEAN)
s('soul_fly', 'Lay the Restless to Rest: a soul flies to the stone as a white fireball', 'A white soul fireball flying: an airy ethereal whoosh with a glassy shimmer passing by.', 1.5, takes=3)
s('soul_taken', 'A soul taken by the altar stone', 'A soul absorbed into a stone: a soft whispered breath of air (not words) and a deep stone thunk with a glassy ring.', 1.2, takes=3)
s('ring_fill_loop', 'The altar\'s ring of light filling', 'A ring of magical light filling: a slowly rising warm hum with sparkles.', 4, tail=LOOPN, loop=True, infl=0.4)
s('trial_done', 'A trial completed', 'Trial complete: a deep resonant boom and a rising bright magical swell.', 3, tail=STING, add=(STINGER,))
s('hold_hum_loop', 'Hold the Light: the circle hums while you hold it', 'A protective circle of light: a steady bright humming drone with a pulsing warmth.', 6, tail=LOOPN, loop=True, infl=0.35)
s('hold_reset', 'Hold the Light: the dead broke the circle', 'A magical circle broken: a sharp glassy crack and a falling deflating whoosh.', 1.2, tail=CLEAN)
s('trial_fail', 'A trial failed', 'Trial failed: a low dissonant drone falling and a dull stone thud.', 2, tail=STING, add=(STINGER,))
s('seal_break', 'Break the Priest\'s Seals: a seal breaks', 'An ancient magical seal shattering: stone cracking, a burst of energy and glassy fragments.', 2, takes=2)
s('priest_called', 'The last seal calls the Dragon Priest', 'A dragon priest summoned: a deep reversed boom, ancient wind howling and a sinister dark swell.', 4, tail=STING, add=(EPIC, WONDER))
s('priest_slain', 'The Dragon Priest falls (his card)', 'A dragon priest destroyed: a ghostly dying wail of wind, a mask clattering on stone and a huge release boom.', 4, tail=STING, add=(PUNCH, STINGER))
s('relic_drop', 'His relic drops to every player', 'A legendary item dropping: a bright magical shimmer, a heavy metallic clang on stone.', 2)
s('city_freed', 'A city freed', 'A city freed from a curse: a huge warm swell, a deep bell and the dark lifting into bright air.', 6, tail=STING, add=(EPIC,))
s('shout_learned', 'A Thu\'um learned at the altar', 'A dragon word learned: a deep rushing wind into a powerful resonant boom and shimmering stone (no voice).', 4, tail=STING, add=(EPIC,))
s('felldir_appear', 'Felldir speaks from the centre stone (under his voice)', 'An ancient stone awakening: a low stone grind and a soft resonant ethereal hum.', 2, tail=CLEAN)
s('wisp_rise', 'A soul rises from the altar\'s light', 'A wisp of soul light rising: a soft ascending airy shimmer.', 2)

folder('09_Tablet_of_Mysteries', 'The Tablet of Mysteries', 'The gamble: the slab rolling a donated weapon, and the weapon wearing out.', lay=(MAGIC, NORDIC))
s('tablet_open', 'The Tablet opens', 'An ancient stone slab awakening: a deep grind and a mysterious magical shimmer.', 1.5, tail=CLEAN)
s('tablet_roll_loop', 'The Tablet rolling through the weapons', 'Mystical rolling: a rhythmic spinning magical whir with stone clicks, building tension.', 4, tail=LOOPN, loop=True, infl=0.4)
s('tablet_tick', 'A weapon passing on the Tablet (each tick)', 'A short stone tick with a faint shimmer.', 0.2, tail=CLEAN, takes=2)
s('tablet_land', 'The Tablet lands on a weapon', 'A mystery box reveal: a heavy stone slam and a bright magical burst. Satisfying.', 1.5, tail=STING, add=(PUNCH,))
s('tablet_take', 'You take the weapon', 'A weapon pulled from glowing stone: metal scraping free with a magical whoosh.', 1, tail=CLEAN)
s('tablet_lowuses', 'The weapon is nearly worn out', 'A weapon cracking under strain: a creaking metal stress sound and a faint crack.', 1)
s('tablet_break', 'The weapon breaks (its uses run out)', 'A weapon shattering apart: metal snapping, magical energy fizzling out, pieces falling.', 1.5)

folder('10_Brews', 'Brews', 'The Nordic brews: buying, drinking, and each one\'s effect kicking in.', lay=(NORDIC,))
s('brew_buy', 'A brew bought', 'A heavy clay bottle set down on wood with a coin clink.', 0.8, tail=CLEAN)
s('brew_drink', 'A brew drunk', 'Uncorking a bottle and gulping a drink: cork pop, three big swallows, a satisfied exhale (no words).', 2.5, tail=CLEAN)
s('brew_refund', 'A brew refunded', 'Coins poured back onto wood.', 1, tail=CLEAN)
s('brew_bottle_toss', 'The empty bottle tossed away (after drinking)', 'An empty glass bottle flicked away over the shoulder: a quick light whoosh of it spinning through the air, faint glass rattle.', 0.6, tail=DRY, takes=3, lay=())
s('brew_bottle_break', 'The tossed bottle shatters where it lands', 'An empty glass potion bottle hitting stone and shattering: a bright sharp glass smash, shards scattering and tinkling to rest.', 1.2, tail=DRY, takes=3, lay=())
for b, nm, fx in [('trollshide', "Troll's Hide Mead", 'thick tough skin hardening: a deep creaking leathery stretch and a low thud'),
                  ('wellspring', 'Wellspring Draught', 'a spring of energy welling up: bubbling water rising and a bright swell'),
                  ('stormrunner', 'Stormrunner Brew', 'speed surging: an electric crackle into a fast rushing whoosh'),
                  ('bountyhunter', "Bounty Hunter's Ale", 'coins and blades: a jingling coin purse and a blade sliding'),
                  ('laststand', 'Last Stand Ale', 'a heart steeling itself: a heavy heartbeat and a war-drum hit'),
                  ('gildedtongue', 'Gilded Tongue Tonic', 'gold shimmering: a bright golden chime cascade'),
                  ('dragonsblood', 'Dragonsblood Cider', 'dragon blood burning in the veins: a deep fiery whoomp and a distant roar'),
                  ('packleader', 'Pack Leader Mead', 'a wolf pack rallying: distant wolf howls and a deep thump'),
                  ('gravefury', 'Grave Fury Wine', 'rage rising: a deep growling swell and a dark pulse'),
                  ('boneburst', 'Bone Burst Brew', 'bones cracking with power: a bony crack-burst and rattle'),
                  ('overflow', 'Overflow Tea', 'magic overflowing: bubbling liquid and a shimmering magical overflow'),
                  ('emberecho', 'Ember Echo Ale', 'embers echoing: crackling embers that echo and flare'),
                  ('manafont', 'Mana Font Draught', 'a font of magicka: a deep resonant magical well and a rising hum'),
                  ('volatile', 'Volatile Tincture', 'unstable power: a fizzing sputtering hiss and a small pop'),
                  ('quickhand', 'Quickhand Elixir', 'hands moving fast: quick leather and metal flicks'),
                  ('catalyst', 'Catalyst Philter', 'a chemical reaction: glass clinks and a quick hissing reaction'),
                  ('bladesong', 'Bladesong Mead', 'blades singing: a long ringing blade shimmer'),
                  ('spellbinder', "Spellbinder's Draught", 'spells binding: a magical lock clicking with a resonant hum'),
                  ('spellguard', 'Spellguard Ale', 'a ward forming: a glassy barrier shimmer and a soft thump'),
                  ('quickrevive', 'Quick Revive Draught', 'life returning: a gasp of air (no voice), a heartbeat restarting and a warm swell')]:
    s(f'brew_{b}', f'{nm}: its effect kicks in', f'A perk potion\'s effect kicking in, {fx}. Short and distinct.', 1.5, tail=CLEAN, lay=(MAGIC, PUNCH))

folder('11_Movement', 'Movement', 'Our BO3 movement: sprint, slide, landing.', lay=(NORDIC, PUNCH))
s('sprint_start', 'The sprint winds up', 'A quick burst into a sprint: armour rustling, a sharp air whoosh past the ears.', 0.6, takes=2)
s('slide_start', 'A slide begins (sprint + crouch)', 'A person dropping into a slide on dirt and stone: a scuffing thump.', 0.5, takes=2)
s('slide_loop', 'Sliding', 'Sliding along stone and dirt: a steady scraping rush of armour and gravel.', 1.5, tail=LOOPN, loop=True, infl=0.4)
s('land_heavy', 'Landing from a jump', 'Landing on stone in armour: a heavy thud with a metal rattle.', 0.5, takes=3)
s('swing_trail', 'A swing\'s trail of light (under the weapon\'s own swing)', 'A soft magical whoosh with a bright shimmering tail.', 0.5, takes=3, lay=(MAGIC,))

# ======================================================================================== the classes
folder('13_Class_Weapons', 'Class weapons', 'The four class weapons: each in its own folder. Living motion (your pick): a calm idle hum that flares in a fight.', lay=(NORDIC, MAGIC))
for w, nm, mat, el, ult, ultp in [
        ('radiant_quarterstaff', 'Radiant Quarterstaff (Summoner)', 'a heavy ebony quarterstaff', 'holy', 'Aetherial Host', 'a host of radiant spirits descending: a vast airy rush, a brilliant swelling tone and a holy boom'),
        ('carian_wand', 'Carian Wand (Battle-mage)', 'a daedric wand', 'arcane', 'Starfall', 'stars falling from the sky: rising whistling streaks then a barrage of heavy magical impacts'),
        ('shadowflame_scythe', 'Shadowflame Scythe (Alchemist)', 'a huge curved scythe', 'shadowfire', 'Soul Harvest', 'souls ripped from every enemy around: many ethereal whooshes streaming inward and a deep dark boom'),
        ('spellbound_rapier', 'Spellbound Rapier (Spellsword)', 'a thin daedric rapier', 'arcane', 'Spell Lance', 'a lance of pure magic: a charging hum into a piercing beam blast that tears through')]:
    pal = EL[el]['pal']
    s(f'{w}/draw', f'{nm}: drawn', f'Drawing {mat}: a metallic ring and leather, with a short magical flare of {pal}.', 1.0)
    s(f'{w}/sheathe', f'{nm}: put away', f'Sheathing {mat}: a smooth leather slide and a soft click, the magic dimming.', 0.8)
    s(f'{w}/idle_loop', f'{nm}: its calm living hum while held', f'{mat} alive with magic, idle: a very quiet slow breathing pulse of {pal}. Subtle.', 6, tail=LOOPN, loop=True, infl=0.35)
    s(f'{w}/swing', f'{nm}: a light swing', f'A fast swing of {mat}: a sharp whoosh with a faint trail of {pal}.', 0.5, takes=3)
    s(f'{w}/heavy', f'{nm}: a heavy swing', f'A heavy two-handed swing of {mat}: a deep powerful whoosh and a surge of {pal}.', 0.9, takes=2, add=(PUNCH,))
    s(f'{w}/hit', f'{nm}: it hits one of the dead', f'{mat} striking rotting flesh: a solid meaty impact with a punchy flare of {pal}.', 0.6, takes=3, add=(PUNCH, GHOUL))
    s(f'{w}/ultimate', f'{nm}: its Tier III ultimate, {ult}', f'Ultimate ability, {ultp}. Huge and satisfying.', 4, tail=STING, add=(WONDER, EPIC))

folder('14_Class_Spells', 'Class spells', 'Each spell line\'s own cast and landing (the element sounds play under them).', lay=(MAGIC, PUNCH))
for sp, nm, c, h in [
        ('fire_line', 'Fire: Firebolt to Immolate', 'a fire spell growing from a bolt to an inferno: a roaring fire cast', 'a fiery explosion'),
        ('frost_line', 'Frost: Ice Spike to Throat of the World', 'a frost spell: a crystalline ice cast with freezing wind', 'ice shattering and freezing'),
        ('shock_line', 'Shock: Chain Lightning to Lightning Strike', 'a lightning spell: a crackling electric cast', 'lightning striking with a thunderclap'),
        ('sun_line', 'Sun: Solar Flare to Daybreak', 'a sun spell: a blinding radiant cast with a solar whoosh', 'a burst of searing sunlight'),
        ('arcane_line', 'Arcane: Arcane Bolt to Apocalypse', 'an arcane spell: a deep resonant magical cast', 'an arcane implosion and blast'),
        ('walls_line', 'Walls: Wall of Flames to Inferno', 'a wall of elemental energy rising from the ground: a long rushing eruption', 'the wall burning on with a roar'),
        ('storms_line', 'Storms: Frost Nova to Cinder Storm', 'a magical storm forming around the caster: swirling wind and elements', 'a storm raging with debris'),
        ('touch_spells', 'Spellsword touch spells', 'an elemental touch spell crackling on a blade: a close sizzling surge', 'a blade strike unleashing the element')]:
    s(f'{sp}/cast', f'{nm}: cast', f'Spell cast: {c}.', 1.2, takes=2)
    s(f'{sp}/land', f'{nm}: lands', f'Spell landing: {h}. Big and satisfying.', 1.8, takes=2)

folder('15_Summons', 'Summons', 'The Summoner\'s conjurations and the Soulcaller\'s beasts (Skyrim\'s portal stays; these play as each arrives).', lay=(MAGIC, CRYPT))
for su, nm, d in [('beasts', 'Wolves to Werebear', 'a spectral wolf leaping out of a portal: a ghostly snarl and paws landing'),
                  ('dead', 'Skeleton to Draugr Death Overlord', 'an undead warrior rising: bones assembling, old armour clanking'),
                  ('daedra', 'Dremora', 'a dremora stepping out of fire: a demonic whoosh and heavy armour'),
                  ('dwemer', 'Dwarven Spider to Ballista Master', 'a dwemer machine activating: steam hiss, gears whirring and metal clanking'),
                  ('wild', 'Spriggans', 'a spriggan forming from roots: creaking wood, rustling leaves and buzzing insects'),
                  ('atronachs', 'Atronachs', 'an elemental atronach forming: elemental energy coalescing with a heavy landing'),
                  ('ash', 'Ash Spawn and Husks', 'a creature rising from ash: crackling cinders and crumbling ash'),
                  ('sabrecat', 'The Soulcaller\'s spectral sabre cat', 'a huge spectral sabre cat appearing: a ghostly roar and a soul-glass shimmer')]:
    s(f'summon_{su}', f'{nm}: arrives', f'A conjured creature arriving: {d}.', 2)
s('summon_vanish', 'A summon\'s time runs out', 'A summoned creature fading: a soft reversed whoosh and a magical dissipating shimmer.', 1.2)

folder('16_Flasks', 'Flasks (Alchemist)', 'Drawing and throwing the flasks, each flask\'s break, and the tier powers.', lay=(NORDIC,))
s('flask_draw', 'A flask drawn', 'A glass flask pulled from a belt: glass clink and liquid sloshing.', 0.6, takes=2)
s('flask_uncork', 'The cork popped before a throw', 'A cork popped from a glass flask and a short fizzing hiss.', 0.5, takes=2)
s('flask_throw', 'A flask thrown', 'A glass flask thrown: a quick whoosh with liquid sloshing inside.', 0.5, takes=2)
for fl, nm, el in [('fire', 'Fire Flask', 'fire'), ('frost', 'Frost Flask', 'frost'), ('shock', 'Shock Flask', 'shock'), ('acid', 'Acid Flask', 'poison'),
                   ('holy', 'Holy Water', 'holy'), ('voidglass', 'Voidglass Flask', 'arcane')]:
    s(f'{fl}_break', f'{nm}: breaks where it lands', f'A glass flask shattering on stone and releasing {EL[el]["pal"]}: glass breaking then the element bursting out.', 1.5, takes=3, lay=(MAGIC, PUNCH))
for p, nm, d in [('firestorm', 'Firestorm', 'a storm of fire raining down: repeated fiery impacts and a roaring blaze'),
                 ('frostnova', 'Frost Nova', 'a ring of frost exploding outward: a freezing boom and ice cracking'),
                 ('lightningstrike', 'Lightning Strike', 'a massive lightning bolt from the sky: a blinding crack of thunder'),
                 ('manavoid', 'Mana Void', 'a void of magic opening: a deep sucking implosion and a hollow hum'),
                 ('lunartide', 'Lunar Tide', 'a tide of moonlight washing outward: a vast shimmering wave and a deep resonant boom')]:
    s(f'tier_{p}', f'The flasks\' tier power: {nm}', f'Alchemy power: {d}. Big.', 3, lay=(MAGIC, WONDER, PUNCH))

# ======================================================================================== the wonders
folder('17_Wonder_Weapons', 'Wonder weapons', 'The five wonders - the stars. Each in its own folder; living motion (your pick) as a calm idle that flares in a fight.', lay=(NORDIC, MAGIC, WONDER, PUNCH))
s('soulcaller/draw', "Soulcaller's Staff: drawn", 'A dragon priest staff with a glowing soul gem drawn: wood and metal, a glassy soul-gem chime and a ghostly breath of air.', 1.2)
s('soulcaller/idle_loop', "Soulcaller's Staff: its soul gem's living hum", 'A soul gem alive with trapped souls: a quiet glassy hum with faint ghostly airy swirls, slowly breathing.', 6, tail=LOOPN, loop=True, infl=0.35, lay=(MAGIC,))
s('soulcaller/beam_start', "Soulcaller's Staff: the soul beam starts", 'A beam of soul light igniting: a rising ethereal whoosh snapping into a glassy humming beam.', 1.0)
s('soulcaller/beam_loop', "Soulcaller's Staff: the soul beam held", 'A continuous beam of soul light draining life: a steady ethereal humming drone with ghostly airy swirls and crackles.', 3, tail=LOOPN, loop=True, infl=0.4, lay=(MAGIC, 'An otherworldly buzzing hum with a faint rising whine.'))
s('soulcaller/beam_end', "Soulcaller's Staff: the beam let go", 'A soul beam cutting off: a falling ethereal whoosh and a glassy click.', 0.8)
s('soulcaller/soul_gain', "Soulcaller's Staff: a soul gained", 'A soul flying into a gem: a short airy whoosh into a bright glassy chime.', 0.8, takes=2)
s('soulcaller/chain', "Soulcaller's Staff: the beam leaps to two more", 'A beam of soul light forking: two quick ethereal zaps with a glassy shimmer.', 0.8)
s('soulcaller/sabrecat', "Soulcaller's Staff: 20 souls - the spectral sabre cat", 'A spectral sabre cat bursting out of a soul gem: a ghostly roar, a rush of ethereal wind and heavy paws landing. Epic.', 3, tail=STING)
s('javelin/draw', 'Wyrmspine Javelin: drawn', 'A bone javelin drawn: bone creaking, dragon fire flaring along it.', 1.0)
s('javelin/idle_loop', 'Wyrmspine Javelin: its living hum', 'A bone javelin alive with dragon fire: a low slow breathing ember crackle with a faint pulse.', 6, tail=LOOPN, loop=True, infl=0.35, lay=(MAGIC,))
s('javelin/charge_loop', 'Wyrmspine Javelin: held to charge', 'A spear charging with elemental power: a rising roaring hum, building tension.', 2, tail=LOOPN, loop=True, infl=0.4, lay=(MAGIC, 'An otherworldly buzzing hum with a faint rising whine.'))
s('javelin/throw', 'Wyrmspine Javelin: thrown', 'A heavy javelin thrown hard: a powerful grunt-less whoosh with a fiery trail.', 0.8, takes=2)
s('javelin/flight_loop', 'Wyrmspine Javelin: in flight', 'A javelin streaking through the air: a fast spinning whistling whoosh with fire roaring.', 1.5, tail=LOOPN, loop=True, infl=0.4, lay=(NORDIC, MAGIC))
s('javelin/bounce', 'Wyrmspine Javelin: a kill sends it on', 'A javelin ricocheting off a body: a meaty hit and a sharp whip-like whoosh redirecting.', 0.8, takes=2)
s('javelin/return', 'Wyrmspine Javelin: flies back to your hand', 'A javelin flying back and caught: a rising whoosh and a firm slap into a gauntlet.', 1.0)
s('mutagen/draw', 'Mutagen Staff: drawn', 'An alchemist staff drawn: wood and glass vials clinking, a bubbling living mutagen.', 1.0)
s('mutagen/idle_loop', 'Mutagen Staff: its living mutagen bubbling', 'A living mutagen in a glass staff head: slow wet bubbling and gurgling, alive.', 6, tail=LOOPN, loop=True, infl=0.35, lay=(MAGIC,))
s('mutagen/flask_throw', 'Mutagen Staff: a flask lobbed (every 0.5 s while blocking)', 'A small potion flask lobbed out of a staff: a quick pop and a short sloshing whoosh.', 0.4, takes=3)
s('mutagen/cycle', 'Mutagen Staff: the element changes to the next of six', 'An alchemical element switching: a quick bubbling swirl and a glassy click.', 0.4)
s('slayer/draw', 'Dragon Slayer: drawn', 'A great dragonslaying blade drawn: a long ringing steel scrape and a golden fire flare.', 1.2)
s('slayer/idle_loop', 'Dragon Slayer: its golden fire breathing', 'A blade burning with golden holy fire, idle: a soft slow roaring flicker with a warm hum.', 6, tail=LOOPN, loop=True, infl=0.35, lay=(MAGIC,))
s('slayer/fireball', 'Dragon Slayer: a golden fireball each swing', 'A golden fireball launched from a sword swing: a sharp blade whoosh into a bright roaring fire launch.', 1.0, takes=2)
s('slayer/heavy_loop', 'Dragon Slayer: 5 s of golden fireballs on the dead around you', 'A barrage of golden fireballs raining down: rapid repeated fiery whooshes and impacts.', 5, tail=LOOPN, loop=True, infl=0.4, lay=(NORDIC, MAGIC))
s('slayer/dragon_hit', 'Dragon Slayer: a hit on a dragon (2x)', 'A massive blade hit on dragon scales: a huge metallic crunch and a golden fire blast.', 1.2)
s('bane/draw', "Alduin's Bane: drawn", 'A legendary dragon fang blade drawn: a deep ringing scrape, black fire and a distant dragon growl.', 1.5)
s('bane/idle_loop', "Alduin's Bane: its living fire", 'An ancient blade with Alduin\'s fire living in it: a low slow smouldering roar and a deep pulse.', 6, tail=LOOPN, loop=True, infl=0.35, lay=(MAGIC,))
s('bane/ash_pull', "Alduin's Bane: the fire pulled into the one struck", 'Fire being sucked into a body: a rising reversed roar of flame, tightening.', 1.0, takes=2)
s('bane/ash_pop', "Alduin's Bane: it pops, embers on the ground", 'A body bursting from fire within: a sharp fiery pop and embers scattering on stone.', 1.2, takes=2)
s('bane/pillar', "Alduin's Bane: the heavy's pillar of white wind", 'A towering tornado of white wind forming: a roaring vortex rising, debris and bodies thrown away.', 3, tail=STING)

# ======================================================================================== relics
folder('18_Dragon_Priest_Relics', 'Dragon Priest relics', 'The ten relics: a hit, a heavy and a calm idle each, in its own folder.', lay=(NORDIC, MAGIC))
for r, nm, mat, hit, heavy in [
        ('keyhammer', "Jailor's Keyhammer", 'a heavy iron warhammer', 'spectral chains snapping tight around the dead, shackles locking', 'chains whipping out and yanking bodies together with clanking iron'),
        ('mistblade', 'Mistblade', 'a sword wrapped in mist', 'a hiss of blinding mist and a disorienting warble', 'a thick fog rolling out with a hollow eerie swirl'),
        ('windcutter', 'Windcutter', 'a wind-forged sword', 'a gust blasting forward that staggers', 'a huge cone of wind knocking bodies down'),
        ('glacier', 'Glacier Greatsword', 'a huge ice greatsword', 'a body freezing solid with crackling ice', 'every frozen body around shattering at once'),
        ('stormblade', 'Storm Blade', 'a lightning sword', 'lightning chaining to two more targets with sharp zaps', 'lightning arcing everywhere around with a thunderclap'),
        ('sacrifice', 'Sacrifice Knife', 'a ritual dagger', 'poison spreading with a wet hiss', 'every poisoned body bursting in wet gassy pops'),
        ('griefblade', 'Grief Blade', 'a mournful sword', 'a thin draining whisper of air as life is stolen', 'a haunting wail-like wind (not a voice) that weakens all around'),
        ('sealbreaker', 'Sealbreaker', 'a massive battleaxe', 'armour shattering with metallic crunches', 'a ground shockwave that staggers everything'),
        ('nightcaller', "Nightcaller's Scythe", 'a dark scythe', 'a soft sleepy hum as the target drops asleep', 'a nightmare fog spreading with a deep slow drone'),
        ('arcanemaul', 'Arcane Maul', 'a heavy arcane maul', 'a burst of magic on impact', 'a magicka shockwave and a refilling magical swell')]:
    s(f'{r}/idle_loop', f'{nm}: its calm living hum while held', f'{mat}, an ancient dragon priest relic alive with power, idle: a quiet slow pulsing hum. Subtle.', 6, tail=LOOPN, loop=True, infl=0.35)
    s(f'{r}/hit', f'{nm}: its hit', f'{mat} hitting rotting flesh: a heavy meaty impact with {hit}.', 1.0, takes=3, add=(PUNCH, GHOUL))
    s(f'{r}/heavy', f'{nm}: its heavy', f'Relic power: {heavy}. Big.', 2.5, takes=2, add=(WONDER, PUNCH))

# ======================================================================================== the Tablet's weapons
BIG = {'fusrodah', 'strike', 'stampede', 'ring', 'rift', 'storm', 'fire', 'magma', 'boom'}   # (their big moments: the wonder-weapon whine)
# (Noah, Dec 1: "there are sound effects for old build stuff that aren't in the game anymore or they just never got made") the Tablet
# weapons the game doesn't have: the seven taken out (the two claws until our claws moveset, and the five he cut) and the thirteen
# suggested that he didn't pick - kept below for if they come back, left out of the list
# (Dec 1 night: "there are also weapons that arent in the game anymore like the wandering star wand") so the list never drifts from the
# game again: the Tablet weapons in it are exactly the ones the game rolls - the pool flag in src/Generated.h's kTabletWeapons (by its
# own id; the left side here is this list's name for it); every other one is kept below for if it comes back, but left out
import re as _re
_GAME_ID = {'voiceofmountain': 'fushammer', 'rimewick': 'lanternwick', 'chaurusfang': 'chaurus', 'maceofbound': 'bound', 'gianttoe': 'giantclub',
            'lilatronach': 'atronach', 'heartroot': 'spriggan'}
_POOL = {m.group(1) for m in _re.finditer(r'TabletWeapon\{ "([a-z_]+)", "[^"]*", [a-z]+, \d+, \d+, \d+, true', (ROOT / 'src' / 'Generated.h').read_text())}
def NOT_IN_GAME_(t): return _GAME_ID.get(t, t) not in _POOL
folder('19_Tablet_Weapons', 'Tablet weapons', 'Every weapon the Tablet gives: its special sound(s), in its own folder.', lay=(NORDIC, MAGIC, PUNCH))
for t, nm, lst in [
        ('stormtalons', 'Stormtalons', [('proc', 'every 3rd hit chains lightning', 'glass claws slashing then lightning chaining to two more with sharp zaps'), ('heavy', 'heavy stuns', 'a heavy claw strike with a stunning electric crack')]),
        ('gravebell', 'Gravebell Mace', [('toll', 'every 5th hit tolls the bell', 'a huge cursed bronze bell tolling once, deep and ominous, a shockwave stunning all near')]),
        ('talons', 'Talons of Woe', [('bleed', 'deep bleeding hits', 'dragonbone claws tearing flesh: a wet ripping slash and blood spray')]),
        ('riverstone', 'Riverstone Halberd', [('knock', 'hits knock back', 'a halberd blow knocking a body back with a heavy thud'), ('heavy', 'heavy splits the ground', 'the ground splitting in a line: rock tearing apart, rumbling')]),
        ('wyrmspine', 'Wyrmspine Pike', [('pierce', 'thrusts pierce a line', 'a pike thrust piercing through several bodies in a row: three quick wet stabs'), ('heavy', 'heavy shockwave', 'a shockwave from a pike slam that staggers')]),
        ('rimewick', 'Rimewick Quarterstaff', [('freeze', 'light freezes', 'a staff strike freezing a body solid with crackling ice'), ('blizzard_loop', 'heavy: a 10 m blizzard for 6 s', 'a raging blizzard: howling wind and ice pellets')]),
        ('cinderclaws', 'Cinderclaws', [('burn', 'every swipe sets them burning', 'ember claws slashing and igniting flesh with a fiery flare'), ('heavy', 'heavy fan of embers', 'a fan of embers blasting out with crackling fire')]),
        ('eclipse', 'Eclipse Edge', [('frost_sun', 'hits alternate frost and sun', 'a greatsword hit with a dual ice crack and radiant sizzle'), ('heavy', 'ice then sun shockwave', 'an ice shockwave followed by a radiant sun blast')]),
        ('wanderstar', 'The Wandering Star', [('star_cast', 'a gold star every 0.5 s', 'a small golden star cast from a wand with a bright chime'), ('star_bounce', 'the star bounces between the dead', 'a golden star pinging between targets: bright bouncing chimes')]),
        ('frostmourn', 'Frostmourn Rapier', [('slow', 'thrusts slow the dead', 'a rapier thrust with a chilling frost hiss'), ('heavy', 'heavy freezes a ring', 'a ring of ice freezing outward around the wielder')]),
        ('silverscythe', 'Silver Reaping Scythe', [('flash', 'every 4th hit a silver flash', 'a silver moonlight flash: a bright ringing shimmer')]),
        ('bonereaper', 'Bonereaper', [('raise', '1 kill in 4 rises to fight for you', 'a slain body rising again: bones cracking back into place with a dark magical whoosh')]),
        ('wyrmtooth', 'Wyrmtooth Scythe', [('bleed', 'hits bleed', 'a scythe slicing flesh: a wet ripping cut and blood spray'), ('heavy', 'heavy shockwave', 'a tail-stomp shockwave that staggers')]),
        ('bloodmoon', 'Bloodmoon Scythe', [('drain', 'hits drain blood to heal', 'a scythe draining blood: a wet slash and a thick sucking slurp'), ('heavy', 'heavy drains everything', 'a blood explosion draining all around with wet bursts')]),
        ('voiceofmountain', 'Voice of the Mountain', [('stagger', 'every hit staggers', 'a warhammer hit with a booming air punch'), ('fus', 'heavy: FUS', 'a short roaring force cone (no voice): a concussive air blast'), ('fusrodah', 'every 20 kills: FUS RO DAH', 'an enormous force blast hurling everything (no voice): a massive concussive boom and roaring wind')]),
        ('jestercane', "The Jester's Cane", [('fate', 'each bolt a random fate', 'a whimsical chaotic magic bolt: a twisting boing-like warble and sparkles'), ('cheese', 'one of the dead turns into a cheese wheel', 'a body turning into a cheese wheel with a comical pop and the wheel rolling away on stone'), ('laugh', 'Sheogorath laughs', 'a short maniacal male laugh, distant and echoing')]),
        ('soulrender', 'Soulrender', [('trap', 'a kill traps a soul', 'a soul sucked into a gem: a ghostly whoosh into a glassy ring'), ('full_loop', 'the gem hums when full', 'a full soul gem humming with power'), ('storm', 'heavy: soul storm', 'spectral warriors rising: a rush of ghostly wind and spectral armour clanking')]),
        ('chaurusfang', 'Chaurus Fang', [('spray', 'heavy: venom spray', 'a cone of venom sprayed: a wet hissing spray'), ('acidburst', 'the poisoned burst into acid', 'a body bursting into acid: a wet pop and sizzling')]),
        ('pistonlance', 'Dwemer Piston Lance', [('steam', 'thrusts hiss steam', 'a dwemer lance thrust with a sharp steam hiss and piston clank'), ('fire', 'heavy: the piston fires', 'a steam piston firing a spike: a huge pneumatic bang, a metal spike punching through flesh and pinning into the ground')]),
        ('maceofbound', 'Mace of the Bound', [('brand', 'hits brand a violet mark', 'a dark mace hit searing a violet brand: a thud and a sinister hiss'), ('burst', 'a branded one bursts', 'a body bursting into violet shadowfire: a hollow fiery whoomp')]),
        ('discblade', 'Aetherium Disc Blade', [('spin', 'a spinning slash', 'a spinning dwemer disc blade: a whirring metallic whoosh'), ('hover_loop', 'heavy: it hovers and spins through the dead', 'a hovering spinning disc blade: a constant high whirring hum with metal slicing'), ('return', 'it flies back', 'a disc blade returning: a rising whir and a metallic catch')]),
        ('bloodbite', "Harkon's Bloodbite", [('stab', 'fast stabs that drain', 'a quick dagger stab with a wet drain'), ('bats', 'heavy: a cloud of bats', 'a swarm of bats bursting out: frantic flapping wings and squeaks'), ('orb', 'a blood orb picked up', 'a blood orb absorbed: a wet pop and a warm swell')]),
        ('whisperedge', 'Whisper Edge', [('unseen', 'kills make you unseen', 'turning invisible: a soft hushing whoosh fading out'), ('blink', 'heavy: shadow step', 'a shadow blink through enemies: a sharp reversed whoosh and rapid cutting slashes'), ('whisper', 'the blade whispers on a kill', 'a faint eerie breathy whisper of air from a blade (no words)')]),
        ('gianttoe', "Giant's Toe Club", [('launch', 'every hit sends one flying into the sky', 'a massive club hit launching a body high into the sky: a huge thwack and a whistling whoosh fading upward'), ('stomp', 'heavy: ground stomp', 'a giant stomp: a ground-shaking thud and rubble')]),
        ('sweetroll', 'Sweetroll of the Damned', [('throw', 'thrown', 'a pastry thrown with a soft whoosh and a squishy landing'), ('song_loop', 'it sings a little Nord tune', 'a tiny tinny music-box jingle of a cheerful Nordic folk tune, played from inside a pastry, muffled and cute'), ('fuse_loop', 'its fuse burning', 'a lit fuse sizzling and spitting sparks'), ('boom', 'it explodes', 'a fireball explosion with pastry bits flying')]),
        ('lilatronach', "Lil' Atronach", [('pop', 'it pops out', 'a small flame atronach popping out: a fiery whoosh and a cute crackle'), ('spin_loop', 'spinning, blasting fire', 'a small flame creature spinning: whirling fire roar and blasts'), ('dance', 'it dances when done', 'a small fire creature dancing: playful crackling flame flickers')]),
        ('razorofdagon', 'Razor of Dagon', [('cut', 'quick cuts', 'a fast daedric dagger cut'), ('slay', '1 in 8 hits slays outright', 'a body split apart in violet fire: a vicious slice and a fiery whoomp'), ('rend', 'heavy: a rending slash in a line', 'a long tearing slash through many bodies')]),
        ('apocrypha', 'Grasp of Apocrypha', [('lash', 'a tentacle lashes up from the ground', 'a slimy tentacle bursting from the ground and lashing: wet slithering crack and a squelch'), ('ring', 'heavy: a ring of tentacles drags the dead under', 'many tentacles erupting in a ring and dragging bodies underground: wet slithering, stone cracking, sucking'), ('squirm_loop', 'the tentacles squirming on the book (Li\'l Arnie)', 'octopus tentacles squirming slowly: soft wet slithering and suction cups popping, quiet'), ('whisper', 'the book whispers', 'eerie breathy whispers of air and pages rustling from an ancient book (no words)')]),
        ('fallenstar', "Azura's Fallen Star", [('hang_loop', 'it hangs in the air pulling the dead in', 'a floating star pulling things in: a swirling vortex hum rising'), ('burst', 'it bursts', 'a star bursting: a bright radiant implosion then explosion'), ('motes', 'souls drift to you', 'soul motes drifting: soft airy shimmering chimes')]),
        ('skyforgemaul', 'Skyforge Thunder Maul', [('arc', 'hits arc to 2 more', 'a maul hit arcing lightning to two more'), ('strike', 'heavy: lightning on 5 of the dead', 'five lightning bolts striking the ground in quick succession'), ('thunder', 'thunder rolls over the city', 'thunder rolling across a city sky, long and heavy')]),
        ('heartroot', "Spriggan's Heartroot", [('heal', 'hits heal you', 'a wooden mace hit with a warm natural swell'), ('roots', 'heavy: roots hold the dead', 'roots bursting from the ground: cracking earth and creaking wood binding'), ('insects_loop', 'glowing insects circle it', 'a swarm of small glowing insects buzzing softly')]),
        ('eggsac', 'Frostbite Egg Sac', [('splat', 'it bursts into webs', 'an egg sac bursting: a wet splat and sticky webs stretching'), ('spiderlings', 'spiderlings bite', 'many small spiders skittering and biting')]),
        ('tusk', 'Tusk of the Herd', [('knock', 'thrusts knock the dead down', 'a heavy tusk-spear thrust knocking a body down'), ('stampede', 'heavy: a stampede of ghostly mammoths', 'a stampede of ghostly mammoths: thundering heavy footsteps, trumpeting and the ground shaking')]),
        ('hagravenfetish', "Hagraven's Fetish", [('curse', 'it curses 3 of the dead', 'a hagraven fetish cursing: a dark rattling bone charm and a sinister whoosh'), ('screech', 'they screech while turned', 'a hagraven-like bird screech, harsh and witchy')]),
        ('soulcairnlantern', 'Soul Cairn Lantern', [('thread', 'hits draw a thread of soul light', 'a thread of soul light drawn out: an airy ethereal pull'), ('rift', 'heavy: a rift to the Soul Cairn', 'a rift opening to the land of the dead: a deep ghostly rush and spirits dragging')]),
        ('stalhrim', 'Stalhrim Shatter Axe', [('freeze', 'hits freeze', 'an axe hit freezing a body with crackling ice'), ('shatter', 'a frozen one shatters', 'a frozen body shattering into ice chunks'), ('cleave', 'heavy: a freezing cleave', 'a freezing cleave: an ice wave cracking in a cone')]),
        ('daedraheart', 'Daedra Heart Flail', [('beat_loop', 'the heart still beats', 'a slow heavy wet heartbeat'), ('magma', 'heavy: a crack of magma runs ahead', 'the ground cracking open with flowing magma: rock splitting and lava hissing')]),
        ('wardshield', 'Dragonguard Ward-Shield', [('block', 'blocking', 'a heavy shield blocking a hit with a holy ward shimmer'), ('charge', 'heavy: a shield charge', 'a shield charge slamming through bodies: heavy thuds and a holy blast'), ('break', 'it breaks', 'a shield shattering: wood splintering and metal cracking')])]:
    if NOT_IN_GAME_(t): continue
    for f, what, d in lst:
        lp = f.endswith('_loop')
        tl = LOOPN if lp else DRY
        if f == 'song_loop': tl = 'Seamless loop, a tiny tune only, no singing voice.'    # (this one IS a little tune)
        if f == 'laugh': tl = 'A laugh only, no words, no music.'                         # (and this one a voice)
        s(f'{t}/{f}', f'{nm}: {what}', f'Weapon sound: {d}.', 4 if lp else 1.5, tail=tl, loop=lp, infl=0.4 if lp else 0.5, takes=1 if lp else 2, lay=((NORDIC, MAGIC) if lp else None), add=((WONDER,) if f in BIG else ()))

# ======================================================================================== shouts
folder('20_Shouts', 'Thu\'um (shouts)', 'The two shouts in the game - Tiny Terrors (Solitude) and Dragon\'s Updraft (Whiterun): their force (the words themselves are voice, not here).', lay=(EPIC, MAGIC, PUNCH))
for sh, nm, d in [('skyforge_volley', 'Skyforge Volley', 'a fan of spectral blades flying out and pinning: many metallic whooshes and thuds'),
                  ('thunder_lash', 'Thunder Lash', 'lightning striking several targets in sequence with thunder'),
                  ('raise_fallen', 'Raise the Fallen', 'the dead rising to fight: bones cracking and a dark surge'),
                  ('frost_nova', 'Frost Nova', 'a ring of frost freezing everything solid: a freezing boom'),
                  ('dwemer_quake', 'Dwemer Quake', 'the ground heaving: a deep earthquake boom and stones rising'),
                  ('shadow_step', 'Shadow Step', 'blinking through a crowd: a reversed whoosh and a shadow left behind'),
                  ('deaths_harvest', "Death's Harvest", 'a draining cone: a deep sucking drain and ghostly whooshes'),
                  ('mire_grasp', 'Mire Grasp', 'roots bursting from the ground: cracking earth and wet poison'),
                  ('nightmare_howl', 'Nightmare Howl', 'a wave of terror: a deep distorted roar of wind and a dark boom'),
                  ('arcane_singularity', 'Arcane Singularity', 'a vortex pulling everything in then detonating'),
                  ('tiny_terrors', 'Tiny Terrors', 'the dead shrinking to knee height: a comical descending warble and a pop'),
                  ('dragons_updraft', "Dragon's Updraft", 'a powerful updraft launching the shouter into the air: a rushing upward wind')]:
    if sh not in ('tiny_terrors', 'dragons_updraft'): continue   # (Dec 1 night: "we only have the 2 shouts right now" - the rest kept here for later)
    s(sh, f'{nm}', f'Dragon shout power (no voice): a concussive force blast, then {d}. Big.', 3)

folder('21_World', 'The world', 'Other sounds in the world.', lay=(NORDIC,))
s('glider_open', 'The glider opens (from Whiterun\'s altar)', 'A cloth glider snapping open: fabric unfurling and catching air.', 0.8)
s('glider_loop', 'Gliding', 'Gliding through the air: steady rushing wind and fluttering fabric.', 4, tail=LOOPN, loop=True, infl=0.4)
s('glider_close', 'The glider folds', 'A cloth glider folding: fabric collapsing and a clip.', 0.6)
s('wait_clock', 'Waiting to the hour you choose', 'Time passing quickly: a soft rushing whoosh with faint clock ticks.', 2, tail=CLEAN)
s('save_game', 'The game saves', 'A soft magical seal: a stone thunk and a short warm shimmer.', 1, tail=CLEAN)


# ======================================================================================== his redos (Dec 1 night, his notes in the Sounds tab)
# each: the new prompt (his note in it), its length, loop, influence - replacing what was above; the takes he marked Redo are made again
_CL, _DRY, _LP = 'Clean and centred, no music, no voices.', 'Dry and close, no reverb, no music, no voices.', 'Seamless even loop, no music, no voices.'
_SOFT = 'Very soft and subtle, a smooth fade in and out.'
REDO = {
    '01_UI_and_HUD/ui_move': ('Dark fantasy interface sound with a modern touch: a soft low warm hum with a gentle muted chime, like a rune lighting under a fingertip. ' + _SOFT + ' ' + _CL, 0.7, False, 0.5),
    '05_The_Dead/crawl_drag_loop': ('Undead horror game sound. A rotting body dragging itself over dirt and stone by its hands: soft wet fleshy drags, rotten fingers digging into dirt, torn cloth sliding, a faint wet slap as a hand reaches forward. Organic and fleshy, never metal scraping stone. Gnarly ghoulish flesh. ' + _LP, 4, True, 0.4),
    '05_The_Dead/flesh_death': ('Undead horror game sound. A rotting zombie body collapsing: wet heavy flesh slumping onto stone, a soft squelch of rotten meat and a dull meaty thud. Fleshy and wet, not bony - no bones cracking. Gnarly ghoulish flesh and gore. Punchy AAA zombies-game mix: deep sub-bass, crisp detail. ' + _DRY, 1.4, False, 0.5),
    '06_Bosses_and_Champions/boss_claw_raise': ('A giant creature raising its huge claws to strike: one heavy deep whoosh of air as the arm sweeps up high, a low rising growl under it. Big and menacing. Punchy AAA zombies-game mix: deep sub-bass, crisp detail. ' + _DRY, 1.4, False, 0.5),
    '08_Echo_Altar_and_Trials/altar_hum_loop': ('An ancient stone altar humming with magic: a low warm ethereal hum with soft glassy overtones, smooth and clean - no scratching, no grinding, no crackle in the background. Dusty, hollow ancient-crypt air. ' + _LP, 8, True, 0.35),
    '08_Echo_Altar_and_Trials/altar_open': ('Opening an ancient altar\'s menu: a soft low warm magical hum swelling gently and settling. Quiet, smooth and calm. ' + _CL, 1.4, False, 0.5),
    '08_Echo_Altar_and_Trials/kit_claim': ('Gear packed away: weapons, armour and spell tomes slid into a leather backpack - leather rustling, a buckle clinking, the soft thump of the full pack, a faint magical shimmer. ' + _CL, 1.6, False, 0.5),
    '08_Echo_Altar_and_Trials/ring_fill_loop': ('A ring of magical light slowly filling: a low, deep, warm hum gently rising, soft and full, with a faint shimmer. Low in tone. ' + _LP, 4, True, 0.4),
    '09_Tablet_of_Mysteries/tablet_roll_loop': ('A mystical stone tablet spinning through glowing weapons: a rhythmic magical whir of turning runes, soft glassy chimes on each pass, an arcane shimmer rising with tension. Magical, not mechanical. Skyrim-style magic with a faint eerie occult electric crackle beneath. ' + _LP, 4, True, 0.4),
    '09_Tablet_of_Mysteries/tablet_tick': ('One glowing weapon passing on a mystical tablet: a short soft magical chime with a glassy shimmer, like a rune flickering past. ' + _CL, 0.5, False, 0.5),
    '10_Brews/brew_buy': ('Buying at an ancient magical altar: a soft resonant chime as cursed essence is spent, a warm glow swelling, a clay bottle set down on stone. Dark fantasy. ' + _CL, 1.2, False, 0.5),
    '10_Brews/brew_drink': ('Opening a clay bottle and drinking: a cork pop, then three gulps of liquid. No breath, no exhale and no voice at the end. ' + _CL, 2.2, False, 0.5),
    '11_Movement/land_heavy': ('Landing softly on the ground after a jump: a gentle soft thud of boots on dirt and stone with a light rustle of cloth. ' + _SOFT + ' ' + _DRY, 1.0, False, 0.5),
    '11_Movement/slide_loop': ('Sliding along the ground: a very soft, gentle, steady scrape of cloth and leather over dirt and small stones. Quiet and subtle. ' + _LP, 3, True, 0.4),
    '11_Movement/slide_start': ('Dropping into a slide: a soft gentle scuff of boots and cloth meeting dirt. ' + _SOFT + ' ' + _DRY, 1.0, False, 0.5),
    '11_Movement/sprint_start': ('Breaking into a sprint: a soft quick whoosh of air and a gentle rustle of cloth and leather. ' + _SOFT + ' ' + _DRY, 1.0, False, 0.5),
    '11_Movement/swing_trail': ('A weapon\'s glowing trail of light: a very soft, gentle magical whoosh with a faint shimmering tail fading out. Skyrim-style magic. ' + _SOFT + ' ' + _DRY, 0.9, False, 0.5),
    '12_Elements/fire/charge_loop': ('Fantasy game magic, roaring flame and crackling embers. Fire gathering in a cupped hand and growing stronger: flames swirling and churning, a pulsing roar that keeps surging and building in power. Skyrim-style magic with a faint eerie occult electric crackle beneath. ' + _LP, 3, True, 0.4),
    '17_Wonder_Weapons/javelin/draw': ('Drawing a heavy spear from the back: a firm leather slide and the wooden shaft rattling, a bone spearhead scraping its holder, a faint flare of dragon fire. Nordic forged steel, leather and bone. ' + _DRY, 1.2, False, 0.5),
    '17_Wonder_Weapons/javelin/flight_loop': ('A heavy javelin released from the hand: one powerful fast whoosh with a fiery trail, fading away. A single throw, not repeating. Nordic forged steel, leather and bone. ' + _DRY, 1.2, False, 0.5),
    '17_Wonder_Weapons/soulcaller/idle_loop': ('A soul gem\'s very soft, quiet hum with faint distant ghostly whispering (no words), slow and calm. Very quiet. ' + _LP, 6, True, 0.35),
    '18_Dragon_Priest_Relics/griefblade/heavy': ('A sword draining life from everyone around it: a deep sucking pull of breath-like air, ghostly wisps streaming inward, a low hollow thrum as life is stolen. Big. Skyrim-style magic with a faint eerie occult electric crackle beneath. Punchy AAA zombies-game mix: deep sub-bass, crisp detail. ' + _DRY, 2.5, False, 0.5),
    '18_Dragon_Priest_Relics/mistblade/idle_loop': ('A faint, soft hiss of cold mist curling off a blade, very quiet and steady. ' + _LP, 6, True, 0.35),
    '18_Dragon_Priest_Relics/sacrifice/idle_loop': ('A faint, soft hiss of mist drifting off a ritual dagger, very quiet and steady. ' + _LP, 6, True, 0.35),
    '18_Dragon_Priest_Relics/sealbreaker/heavy': ('A magic seal breaking: an ancient glowing rune seal cracking like glass, a resonant magical shatter and a deep pulse of released power. Big. Skyrim-style magic with a faint eerie occult electric crackle beneath. Punchy AAA zombies-game mix: deep sub-bass, crisp detail. ' + _DRY, 2.5, False, 0.5),
    '18_Dragon_Priest_Relics/stormblade/idle_loop': ('Small lightning crackling softly along a sword blade: a steady faint electric crackle and buzz. No loud bang, no whoosh. ' + _LP, 6, True, 0.35),
    '19_Tablet_Weapons/apocrypha/whisper': ('Ethereal ghostly whispering from an ancient forbidden book: many soft breathy overlapping whispers with no clear words, drifting and eerie. ' + _LP, 6, True, 0.35),
    '19_Tablet_Weapons/eggsac/spiderlings': ('Small frost spiders biting: quick sharp fang bites, tiny snapping jaws and a wet nip, a skitter of little legs. Fang bites, not stone scraping. Gnarly ghoulish flesh. ' + _DRY, 1.2, False, 0.5),
    '19_Tablet_Weapons/sweetroll/fuse_loop': ('A lit fuse burning: a steady sizzling, spitting crackle of a burning fuse. ' + _LP, 4, True, 0.4),
    '21_World/glider_close': ('Putting a cloth glider away: fabric folding and rustling, wooden struts clicking together, strapped onto the back with a soft leather buckle. Nordic forged steel, leather and bone. ' + _DRY, 1.4, False, 0.5),
    # (his second round of notes, Dec 1 midnight)
    '01_UI_and_HUD/shout_ready': ('A faint, distant ethereal dragon shout: a soft breathy echo of the Thu\'um rising and fading, ghostly and quiet, no words. ' + _CL, 1.5, False, 0.5),
    '05_The_Dead/flesh_hit': ('Undead horror game sound. A heavy wet hit into rotting flesh: a meaty thwack and a squelch of soft rotten tissue. Fleshy, not bony - no bones cracking. Gnarly ghoulish flesh and gore. ' + _DRY, 0.7, False, 0.5),
    '05_The_Dead/swing_claw': ('A rotting zombie swiping its arm at you: a soft, quick whoosh of air with a faint flutter of torn cloth. Soft, not sharp. ' + _DRY, 0.7, False, 0.5),
    '08_Echo_Altar_and_Trials/armory_buy': ('A purchase at an ancient magical altar: a soft low warm ping, a gentle chime over a warm hum swelling and settling - the same theme as the altar\'s menu opening. ' + _CL, 1.0, False, 0.5),
    '08_Echo_Altar_and_Trials/hold_hum_loop': ('A low warm ethereal hum, a little brighter than an ancient altar\'s idle hum, pulsing slowly - a protective circle of light. Smooth and clean, no scratching. ' + _LP, 6, True, 0.35),
    '08_Echo_Altar_and_Trials/hold_reset': ('A low ethereal hum dropping away with a soft low error ping - a dull falling chime as the protective light breaks. ' + _CL, 1.2, False, 0.5),
    '08_Echo_Altar_and_Trials/kit_claim': ('Picking up an item: a very soft, quick equip sound - light leather and cloth rustle with a faint clink. ' + _CL, 0.8, False, 0.5),
    '08_Echo_Altar_and_Trials/ring_fill_loop': ('A low warm ethereal hum slowly swelling, deeper and fuller than an ancient altar\'s idle hum, with a faint rising shimmer. Smooth and clean. ' + _LP, 4, True, 0.4),
    '08_Echo_Altar_and_Trials/trial_fail': ('A trial failed: a low dissonant tone sinking down, a muffled dark thud and a hollow rumble fading out - sombre and defeated, nothing triumphant, no bell, no rising swell. ' + _CL, 2, False, 0.5),
    '10_Brews/brew_buy': ('A purchase at an ancient magical altar: a low warm ethereal hum with a soft low ping, and a potion\'s liquid gently sloshing in a glass bottle behind it. ' + _CL, 1.2, False, 0.5),
    '13_Class_Weapons/carian_wand/ultimate': ('A powerful magic wand\'s ultimate: deep arcane power gathering, then a resonant surge of crystalline blue sorcery - shimmering glassy overtones, a swirling magical whoosh and a heavy low pulse. Mystical, not an explosion or fireworks. Skyrim-style magic. ' + _CL, 4, False, 0.5),
}
# (his notes that aren't a new prompt: the sound is Skyrim's own)
OWN = {'05_The_Dead/hit_player': 'Skyrim\'s own: your character\'s pain grunt (male or female, by your character) - your note: "The player pain grunting should be the sound for this."'}
for f in F:
    for i in f['items']:
        k = f"{f['id']}/{i['file']}"
        if k in REDO:
            pr, sec, lp, inf = REDO[k]
            assert len(pr) <= 450, (k, len(pr))
            i.update(prompt=pr, secs=sec, loop=lp, infl=inf, redone=True)
        if k in OWN: i['own'] = OWN[k]

if __name__ == '__main__':
    n = sum(len(f['items']) for f in F)
    files = sum(i['takes'] for f in F for i in f['items'])
    F.sort(key=lambda f: f['id'])
    OUT.write_text(json.dumps({'about': __doc__.split('How each prompt')[0].strip(), 'folders': F, 'count': n, 'files': files}, ensure_ascii=False, indent=1))
    print(OUT, n, 'sounds,', files, 'files to download')
