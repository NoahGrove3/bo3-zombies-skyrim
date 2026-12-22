"""(Noah, Dec 18, 00:23-01:30) every weapon's effects remade in the Echo Altar's particle style - his 30 picks, notes/vfx_remake_dec18.md.
Each weapon: its own inside light kept (the glowing cracks, runes and eyes already in its model, breathing - tools/modelconv/fxbreathe)
and, off it, real Skyrim particle systems laid into its own model (tools/modelconv/psysgraft: seen by every co-op player), born on the
model's own emitter points (EME_ its edges, EMC_ its glowing cracks), calm at rest and flaring in a fight (PSYS_t<tier>_i_ / _f_ -
src/WeaponFx.cpp gates them; the class weapons' tiers as now: Base none, Tier I the inside glow, Tier II the particles, Legendary all).
The old outside effects (the _ext strips, the tier shells, the Dec 15 systems) are taken off first.

    python3 tools/weaponvfx.py build [key ...]     the game's models (from the kept originals in build/weaponvfx/src)
    python3 tools/weaponvfx.py preview [key ...]   the reel: each weapon turning beside his picture (build/weaponvfx/reel.mp4)"""
import math, os, pathlib, shutil, subprocess, sys
import numpy as np
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
TOOLS = pathlib.Path('/home/claude/tools')
MESH = ROOT / 'assets/fx/Meshes/CurseOfAlduin'
TEXR = ROOT / 'assets/fx/Textures'
WORK = ROOT / 'build' / 'weaponvfx'; (WORK / 'src').mkdir(parents=True, exist_ok=True)
VFX = os.environ.get('COA_VFX', '/tmp/claude-0/vfx') + '/meshes/'
KIT = {'mote': ('dlc02/effects/dlc2castlekarstaagtorch.nif', 2),     # fine sparks, embers, motes, dust (the altar's)
       'flame': ('effects/bfxfirevol01.nif', 1),                     # Skyrim's own fire flipbook
       'smoke': ('dlc02/effects/dlc2ashspawnparticleattach.nif', 2),  # soft smoke
       'mist': ('dlc01/magic/dlc1vamplordfloatfx.nif', 1),            # thin mist / wisps
       'streak': ('magic/healmystcontargetfx01.nif', 0)}              # (Dec 18) a strip system: each spark draws its own short trail - the motion blur he liked
BLSHEET = {'flame': 'textures\\CurseOfAlduin\\fx\\bl_fire.dds', 'smoke': 'textures\\CurseOfAlduin\\fx\\bl_smoke.dds', 'mist': 'textures\\CurseOfAlduin\\fx\\bl_mist.dds'}
STREAK_TEX = 'textures\\effects\\FXGlowSpotLinearAlpha.dds'          # (the motes' own fine spot, drawn along the trail)
rng = np.random.default_rng(1218)

# key: (model, his picture, label)
PICFILL = {'riverstone': 'references/eleven/06.png', 'wyrmtooth': 'references/eleven/09.png', 'lanternwick': 'references/eleven/10.png', 'eclipse': 'references/eleven/13.png', 'bonereaper': 'references/eleven/15.png', 'fushammer': 'references/eleven/17.png', 'soulrender': 'references/eleven/19.png', 'bound': 'references/eleven/22.png', 'giantclub': 'references/eleven/26.png', 'keyhammer': 'references/eleven/41.png', 'mistblade': 'references/eleven/42_clean.png', 'windcutter': 'references/eleven/43.png', 'glacier': 'references/eleven/44.png', 'stormblade': 'references/eleven/45.png', 'sacrifice': 'references/eleven/46.png', 'griefblade': 'references/eleven/47.png', 'sealbreaker': 'references/eleven/48.png', 'nightcaller': 'references/eleven/49.png', 'arcanemaul': 'references/eleven/50.png', 'rapier': 'references/eleven/04_v2.png', 'dragonslayer': 'references/eleven/52.png', 'wardshield': 'references/eleven/40.png', 'pistonlance': 'references/eleven/21.png', 'whisperedge': 'references/eleven/25.png', 'fallenstar': 'references/eleven/31.png', 'fetish': 'references/eleven/36.png', 'javelin': 'build/javelin/up.png'}
WEAP = {
    'doomblade': ('classweap/doomblade.nif', 'references/doomcaller/sword_front.png', "Doomcaller's greatsword"),
    'sickle': ('classweap/sickle.nif', 'references/sickle_eleven.png', "1 Herbalist's Sickle - Acid boil"),
    'rapier': ('classweap/rapier.nif', 'references/eleven/04_v2.png', '3 Spellbound Rapier - Element in the cracks'),
    'carianwand': ('classweap/wand.nif', 'references/eleven/01.png', '2 Carian Wand - Starfall dust'),
    'necroscythe': ('classweap/staff.nif', 'references/necroscythe/necro_eleven.png', "4 Necromancer's Scythe - Soul wisps"),
    'greatblade': ('classweap/soulcaller.nif', 'references/bonegreatblade/greatblade_eleven.png', "5 Bonelord's Greatblade - Bone dust + runes"),
    'catalyst': ('alchemist/catalystwand.nif', 'references/eleven/02.png', '6 Catalyst Wand - the swirl + brew sparks'),
    'javelin': ('wyrmspine/wyrmspine.nif', None, '7 Spectral Javelin - Spectral strands'),
    'wanderstar': ('tablet/wanderstar.nif', 'references/eleven/03.png', '8 Wandering Star - Comet tail'),
    'bane': ('wonder/bane.nif', 'references/bane/bane_eleven.png', "9 Alduin's Bane - Molten cracks + embers"),
    'dragonslayer': ('slayer/dragonslayer.nif', 'references/eleven/52.png', '10 Dragon Slayer - Gold fire edge'),
    'pistonlance': ('tablet/pistonlance.nif', None, '11 Dwemer Piston Lance - Steam + sparks'),
    'lanternwick': ('tablet/lanternwick.nif', None, '12 Rimewick Quarterstaff - Ice crystal growth'),
    'eclipse': ('tablet/eclipse.nif', None, '13 Eclipse Edge - Half frost, half sun'),
    'fushammer': ('tablet/fushammer.nif', None, '14 Voice of the Mountain - Mountain wind'),
    'soulrender': ('tablet/soulrender.nif', None, '15 Soulrender - Soul wisps'),
    'bound': ('tablet/bound.nif', None, '16 Mace of the Bound - Spectral shimmer'),
    'whisperedge': ('tablet/whisperedge.nif', None, '17 Whisper Edge - Shadow wisps'),
    'fallenstar': ('tablet/fallenstar.nif', None, "18 Azura's Fallen Star - Starfall"),
    'fetish': ('tablet/fetish.nif', None, "19 Hagraven's Fetish - Hex smoke"),
    'wardshield': ('tablet/wardshield.nif', None, '20 Dragonguard Ward-Shield - Ward runes'),
    'keyhammer': ('priests/vahlok_keyhammer.nif', None, "21 Jailor's Keyhammer - Iron sparks"),
    'mistblade': ('priests/nahkriin_mistblade.nif', 'references/eleven/42_clean.png', '22 Mistblade - Glyphs + mist'),
    'windcutter': ('priests/volsung_windcutter.nif', None, '23 Windcutter - Wind streaks'),
    'glacier': ('priests/zahkriisos_greatsword.nif', None, '24 Glacier Greatsword - Ice cracks'),
    'stormblade': ('priests/otar_stormblade.nif', None, '25 Storm Blade - Crawling lightning'),
    'sacrifice': ('priests/rahgot_dagger.nif', None, '26 Sacrifice Knife - Toxic vapour'),
    'griefblade': ('priests/krosis_griefblade.nif', None, '27 Grief Blade - Ember glyphs'),
    'sealbreaker': ('priests/hevnoraak_sealbreaker.nif', None, '28 Sealbreaker - Rune motes'),
    'nightcaller': ('reapers/daedric.nif', None, "29 Nightcaller's Scythe - Dream dust"),
    'arcanemaul': ('priests/morokei_maul.nif', None, '30 Arcane Maul - Arcane crystal pulse'),
}
CLASS = {'sickle', 'carianwand', 'necroscythe', 'rapier'}     # (tiered: particles from Tier II, the extra layer at Legendary)
KEEP_EXT = {'stormblade'}                           # (his "crawling lightning": its real bolts strip kept, sparks added)


def S(kit, pts, idle, fight, life, size, speed, grav, col, alpha, tier=2, world=False, axis=None, decl=None, hot=1.3, fade=(0.15, 0.6),
      scale=(1.0, 0.5), name=None):
    return dict(kit=kit, pts=pts, idle=idle, fight=fight, life=life, size=size, speed=speed, grav=grav, col=col, alpha=alpha, tier=tier,
                world=world, axis=axis, decl=decl, hot=hot, fade=fade, scale=scale, name=name or kit)


UP = (0, 1, 0)   # (the model's own frame: +y up the blade to its tip)
GREEN, VIOLET, BLUE, GOLD = (0.35, 1.0, 0.3), (0.62, 0.3, 1.0), (0.5, 0.7, 1.0), (1.0, 0.78, 0.3)
EMBER, PALE, ICE = (1.0, 0.45, 0.12), (0.88, 0.93, 1.0), (0.50, 0.80, 1.0)

# his picks, one look each (Dec 18) - the numbers are mine to tune from the reel
LOOK = {
    # (Dec 18, his pick "Element in the cracks" on his new picture: the held touch's element lit in the blade's cracks - tinted in game -
    # and its own particles off the blade; nothing at all with no spell in the other hand. el<n>: 0 Flame, 1 Frost, 2 Shock, 3 Sun,
    # 4 Arcane, 5 Gale - src/WeaponFx.cpp shows only the one in hand)
    'rapier': [S('mote', 'crack', 8, 20, (1.0, 0.3), (0.22, 0.07), (3, 2), 7, EMBER, 1.0, world=True, hot=1.7, name='el0embers'),
               S('flame', 'edge', 3, 8, (0.45, 0.1), (0.9, 0.25), (3, 1), 6, (1.0, 0.55, 0.2), 0.7, tier=3, world=True, name='el0tongues'),
               S('streak', 'edge', 4, 10, (0.45, 0.15), (0.12, 0.04), (9, 4), 6, (1.0, 0.6, 0.25), 1.0, world=True, hot=1.6, name='el0streaks'),
               S('mote', 'crack', 8, 18, (1.3, 0.3), (0.2, 0.06), (1.5, 1), -4, ICE, 1.0, world=True, hot=1.6, name='el1glints'),
               S('mist', 'edge', 4, 9, (1.2, 0.3), (0.8, 0.2), (2, 1), -3, PALE, 0.22, tier=3, world=True, name='el1cold'),
               S('streak', 'edge', 3, 8, (0.45, 0.15), (0.12, 0.04), (7, 3), -2, ICE, 1.0, world=True, hot=1.5, name='el1streaks'),
               S('streak', 'edge', 8, 20, (0.25, 0.08), (0.1, 0.03), (16, 8), 0, (0.55, 0.72, 1.0), 1.0, world=True, hot=2.2, name='el2arcs'),
               S('mote', 'crack', 6, 16, (0.3, 0.1), (0.16, 0.05), (8, 5), 0, (0.7, 0.85, 1.0), 1.0, tier=3, hot=2.0, name='el2sparks'),
               S('mote', 'crack', 8, 18, (1.0, 0.3), (0.22, 0.07), (2.5, 1.5), 3, GOLD, 1.0, world=True, hot=1.8, name='el3glints'),
               S('streak', 'edge', 3, 8, (0.45, 0.15), (0.12, 0.04), (8, 3), 2, (1.0, 0.85, 0.45), 1.0, tier=3, world=True, hot=1.6, name='el3rays'),
               S('mote', 'crack', 8, 18, (1.2, 0.3), (0.2, 0.06), (2, 1.5), 2, (0.55, 0.5, 1.0), 1.0, world=True, hot=1.7, name='el4motes'),
               S('streak', 'edge', 3, 8, (0.5, 0.15), (0.12, 0.04), (7, 3), 1, (0.65, 0.55, 1.0), 1.0, tier=3, world=True, hot=1.6, name='el4filaments'),
               S('streak', 'edge', 6, 14, (0.4, 0.12), (0.1, 0.03), (12, 5), 0, (0.88, 0.92, 0.95), 0.8, world=True, axis=UP, decl=(0.1, 0.1), name='el5gusts'),
               S('mote', 'edge', 5, 12, (0.9, 0.3), (0.14, 0.05), (6, 3), 0, (0.8, 0.78, 0.72), 0.8, tier=3, world=True, name='el5dust')],
    # (Dec 21, his pick "Bubbling acid on blade": fine green bubbles rising off the edge and popping, a thin green vapour; grows each tier)
    'sickle': [S('mote', 'edge', 12, 26, (1.1, 0.3), (0.5, 0.15), (1.2, 0.8), 5, GREEN, 1.0, world=True, axis=UP, decl=(0.5, 0.3), hot=1.6, name='bubbles'),
               S('mist', 'edge', 4, 9, (1.4, 0.3), (0.9, 0.25), (1.5, 1), 3, (0.45, 0.95, 0.35), 0.16, world=True, name='vapour'),
               S('mote', 'edge', 8, 18, (0.25, 0.08), (0.35, 0.1), (5, 3), 0, (0.7, 1.0, 0.5), 1.0, tier=3, hot=1.8, name='pops')],
    'carianwand': [S('mote', 'top', 14, 30, (1.5, 0.4), (0.22, 0.08), (2, 1.5), -9, BLUE, 0.95, world=True, name='starfall'),
                   S('mote', 'top', 5, 12, (0.5, 0.2), (0.4, 0.1), (1, 1), 0, (0.85, 0.92, 1.0), 1.0, tier=3, hot=2.0, name='glints')],
    'necroscythe': [S('mist', 'edge', 7, 18, (1.4, 0.3), (0.9, 0.25), (8, 3), 0, VIOLET, 0.3, axis=UP, decl=(0.25, 0.2), name='soulwisps'),
                    S('mote', 'crack', 6, 15, (1.0, 0.3), (0.25, 0.08), (4, 2), 5, VIOLET, 0.9, tier=3, world=True, hot=1.6, name='soulmotes')],
    'greatblade': [S('smoke', 'edge', 6, 16, (1.4, 0.4), (0.8, 0.25), (3, 2), 3, (0.85, 0.8, 0.72), 0.3, tier=0, world=True, name='bonedust'),
                   S('mote', 'crack', 8, 20, (1.0, 0.3), (0.25, 0.08), (4, 2), 7, VIOLET, 0.95, tier=0, world=True, hot=1.6, name='embers')],
    'catalyst': [S('mote', 'top', 3, 7, (0.7, 0.2), (0.2, 0.06), (5, 2), 4, c, 1.0, tier=0, world=True, axis=UP, decl=(0.3, 0.2), hot=1.6, name=n)
                 for n, c in (('fire', EMBER), ('frost', ICE), ('shock', (0.75, 0.75, 1.0)), ('poison', GREEN), ('spore', (0.55, 0.35, 0.8)),
                              ('drain', (0.9, 0.15, 0.2)))],
    'javelin': [S('mote', 'edge', 16, 34, (1.2, 0.3), (0.22, 0.06), (14, 4), 0, (0.6, 0.95, 1.0), 0.9, tier=0, axis=UP, decl=(0.05, 0.05), name='strands'),
                S('mote', 'crack', 4, 10, (1.0, 0.3), (0.18, 0.05), (2, 1), 2, PALE, 0.7, tier=0, world=True, name='motes')],
    'wanderstar': [S('mote', 'top', 30, 60, (0.6, 0.15), (0.24, 0.08), (1, 1), 0, GOLD, 0.95, tier=0, world=True, hot=1.6, name='comet')],
    'bane': [S('mote', 'crack', 14, 34, (1.3, 0.4), (0.24, 0.08), (4, 3), 10, EMBER, 1.0, tier=0, world=True, hot=1.8, name='embers'),
             S('smoke', 'edge', 4, 10, (1.6, 0.4), (1.0, 0.3), (2, 1), 5, (0.28, 0.25, 0.23), 0.35, tier=0, world=True, name='ash')],
    'dragonslayer': [S('flame', 'edge', 14, 30, (0.5, 0.15), (0.6, 0.15), (5, 2), 4, (1.0, 0.82, 0.4), 0.8, tier=0, axis=UP, decl=(0.2, 0.2), name='goldfire'),
                     S('mote', 'tip', 4, 12, (0.6, 0.2), (0.2, 0.06), (8, 4), 3, GOLD, 1.0, tier=0, world=True, hot=1.8, name='sparks')],
    'pistonlance': [S('smoke', 'crack', 6, 14, (1.0, 0.3), (0.9, 0.3), (9, 4), 6, (0.9, 0.9, 0.92), 0.35, tier=0, world=True, name='steam'),
                    S('mote', 'crack', 2, 7, (0.4, 0.15), (0.16, 0.05), (14, 6), -25, EMBER, 1.0, tier=0, world=True, hot=1.8, name='sparks')],
    'lanternwick': [S('mote', 'ends', 6, 14, (0.9, 0.3), (0.16, 0.05), (0.5, 0.5), 0, ICE, 1.0, tier=0, hot=1.8, name='rime'),
                    S('mist', 'ends', 4, 10, (1.4, 0.4), (1.0, 0.3), (1, 1), -5, PALE, 0.25, tier=0, world=True, name='coldmist')],
    'eclipse': [S('mote', 'edgeL', 8, 18, (0.9, 0.3), (0.18, 0.05), (1, 1), -2, ICE, 1.0, tier=0, hot=1.6, name='frost'),
                S('mote', 'edgeR', 8, 18, (0.8, 0.3), (0.2, 0.06), (4, 2), 5, GOLD, 1.0, tier=0, world=True, hot=1.8, name='sun')],
    'fushammer': [S('mote', 'drums', 10, 24, (1.0, 0.3), (0.2, 0.06), (12, 5), -3, (0.95, 0.97, 1.0), 0.9, tier=0, world=True, name='snow'),
                  S('mist', 'drums', 4, 10, (0.8, 0.2), (1.0, 0.3), (14, 5), 0, PALE, 0.2, tier=0, world=True, name='wind')],
    'soulrender': [S('mist', 'edge', 6, 14, (1.2, 0.3), (0.8, 0.2), (3, 2), 1, (0.6, 0.8, 1.0), 0.28, tier=0, name='wisps'),
                   S('mote', 'crack', 4, 10, (0.8, 0.2), (0.18, 0.05), (2, 1), 2, (0.7, 0.85, 1.0), 0.9, tier=0, world=True, name='motes')],
    'bound': [S('mist', 'head', 5, 12, (1.0, 0.3), (1.0, 0.3), (1, 1), 1, VIOLET, 0.18, tier=0, name='shimmer'),
              S('mote', 'head', 6, 14, (0.9, 0.3), (0.2, 0.06), (3, 2), 4, VIOLET, 0.9, tier=0, world=True, hot=1.6, name='motes')],
    'whisperedge': [S('smoke', 'edge', 3, 8, (1.4, 0.4), (0.7, 0.2), (2, 1), 2, (0.16, 0.15, 0.18), 0.3, tier=0, world=True, name='shadow')],
    'fallenstar': [S('mote', 'edge', 8, 18, (1.3, 0.4), (0.2, 0.06), (1, 1), -10, (1.0, 0.55, 0.85), 0.95, tier=0, world=True, hot=1.6, name='starfall')],
    'fetish': [S('smoke', 'head', 4, 10, (1.6, 0.4), (0.9, 0.3), (2, 1), 4, (0.32, 0.15, 0.45), 0.35, tier=0, world=True, name='hexsmoke')],
    'wardshield': [S('mote', 'crack', 3, 10, (1.2, 0.3), (0.18, 0.05), (2, 1), 3, GOLD, 0.8, tier=0, world=True, name='ward')],
    # (Dec 18, on its Skyrim head, his pick "Iron sparks": fine green-tinted sparks shed off the flange tips, more in a fight - no soot)
    'keyhammer': [S('mote', 'fltips', 8, 22, (0.7, 0.2), (0.16, 0.05), (6, 3), -25, (0.6, 1.0, 0.45), 1.0, tier=0, world=True, hot=1.8, name='sparks')],
    'mistblade': [S('mist', 'edge', 6, 14, (1.5, 0.4), (1.0, 0.3), (1, 1), -5, ICE, 0.25, tier=0, world=True, name='coldmist')],
    'windcutter': [S('mote', 'edge', 14, 30, (0.5, 0.15), (0.18, 0.05), (26, 6), 0, PALE, 0.8, tier=0, axis=UP, decl=(0.1, 0.1), scale=(2.0, 0.6), name='streaks'),
                   S('smoke', 'edge', 2, 6, (1.0, 0.3), (0.6, 0.2), (8, 3), 0, (0.7, 0.66, 0.58), 0.2, tier=0, world=True, name='dust')],
    'glacier': [S('mist', 'edge', 5, 12, (1.5, 0.4), (1.0, 0.3), (1, 1), -5, ICE, 0.22, tier=0, world=True, name='coldmist'),
                S('mote', 'edge', 4, 10, (0.9, 0.3), (0.16, 0.05), (1, 1), -3, ICE, 1.0, tier=0, hot=1.8, name='frost')],
    'stormblade': [S('mote', 'edge', 14, 34, (0.18, 0.06), (0.18, 0.05), (18, 8), 0, (0.6, 0.75, 1.0), 1.0, tier=0, hot=2.2, name='sparks')],
    'sacrifice': [S('mist', 'edge', 5, 12, (1.2, 0.3), (0.7, 0.2), (2, 1), 4, (0.4, 1.0, 0.3), 0.22, tier=0, world=True, name='vapour')],
    'griefblade': [S('mote', 'crack', 10, 24, (1.1, 0.3), (0.2, 0.06), (3, 2), 8, (1.0, 0.25, 0.12), 1.0, tier=0, world=True, hot=1.8, name='embers')],
    'sealbreaker': [S('mote', 'head', 8, 18, (1.2, 0.3), (0.2, 0.06), (3, 2), 6, (0.45, 1.0, 0.5), 0.95, tier=0, world=True, hot=1.6, name='runemotes')],
    'nightcaller': [S('mote', 'edge', 10, 22, (1.5, 0.4), (0.18, 0.05), (2, 1), 1, (0.6, 0.6, 1.0), 0.9, tier=0, world=True, name='dreamdust')],
    'arcanemaul': [S('mote', 'skyhead', 8, 20, (0.9, 0.3), (0.2, 0.06), (3, 2), 3, (0.4, 0.62, 1.0), 0.95, tier=0, world=True, hot=1.6, name='motes'),
                   S('mote', 'skyhead', 10, 24, (0.12, 0.04), (0.14, 0.04), (20, 8), 0, (0.7, 0.85, 1.0), 1.0, tier=0, hot=2.2, name='filaments')],
}


def obj_of(nif, out):
    subprocess.run([str(TOOLS / 'nifobj'), str(nif), str(out)], check=True, capture_output=True)
    V, nodes, groups, T, cur = [], {}, {}, [], None
    for ln in open(out):
        if ln.startswith('v '): V.append([float(q) for q in ln.split()[1:4]])
        elif ln.startswith('# node '):
            p = ln.split(); nodes[p[2]] = [float(q) for q in p[3:6]]
        elif ln.startswith('usemtl '): cur = ln.split(' ', 1)[1].strip()
    return np.array(V, np.float32), nodes


def densify(P, n=240):
    """the emitter points filled in between neighbours (each to its two nearest), a little scattered"""
    P = np.asarray(P, np.float32)
    if len(P) < 2: return P
    out = list(P)
    d = np.linalg.norm(P[:, None] - P[None], axis=-1); np.fill_diagonal(d, 1e9)
    lim = np.median(d.min(1)) * 3.0
    while len(out) < n:
        i = rng.integers(len(P)); j = np.argsort(d[i])[rng.integers(2)]
        if d[i, j] > lim: continue
        out.append(P[i] + (P[j] - P[i]) * rng.uniform(0.1, 0.9))
    return np.array(out, np.float32)


def points(key, V, nodes):
    E = np.array([v for k, v in nodes.items() if k.startswith('EME_')], np.float32).reshape(-1, 3)
    C = np.array([v for k, v in nodes.items() if k.startswith('EMC_')], np.float32).reshape(-1, 3)
    lo, hi = V[:, 1].min(), V[:, 1].max(); L = hi - lo
    if len(E) < 3: E = V[rng.choice(len(V), 400)]
    edge = densify(E)
    crack = densify(C) if len(C) >= 3 else edge
    top_v = V[V[:, 1] > hi - 0.14 * L]
    head_v = V[V[:, 1] > hi - 0.30 * L]
    pick = lambda A, n=240: A[rng.choice(len(A), min(n, len(A)), replace=False)] if len(A) else edge
    ends = np.concatenate([pick(top_v, 120), pick(V[V[:, 1] < lo + 0.14 * L], 120)])
    # (Dec 18: the three hammers on Skyrim heads - their particles born on the head itself: Voice's round its drums, the
    # Keyhammer's off its flange tips, the Maul's over its whole head)
    seat = {'fushammer': 33.0, 'arcanemaul': 42.0, 'keyhammer': 19.0}.get(key)
    sky = V[V[:, 1] > seat + 0.5] if seat is not None else head_v
    if not len(sky): sky = head_v
    r_ = np.hypot(sky[:, 0], sky[:, 2])
    drums = sky[np.abs(sky[:, 0]) > 0.35 * np.abs(sky[:, 0]).max()]
    fltips = sky[r_ > 0.62 * r_.max()]
    return {'skyhead': pick(sky), 'drums': pick(drums) if len(drums) else pick(sky), 'fltips': pick(fltips) if len(fltips) else pick(sky),
            'edge': edge, 'crack': crack, 'top': pick(top_v), 'head': pick(head_v), 'tip': edge[edge[:, 1] > hi - 0.2 * L] if (edge[:, 1] > hi - 0.2 * L).any() else edge,
            'ends': ends, 'edgeL': edge[edge[:, 0] <= np.median(edge[:, 0])], 'edgeR': edge[edge[:, 0] > np.median(edge[:, 0])]}


def systems(key, pts):
    """the look as game systems: an idle one (always, from its tier) and the fight's extra births.
    (Dec 18, his notes on reel 1: "Make the particles very fine tiny in larger quantity without costing a lot of fps I also like the motion
    blur when the particles are moving. The effects need more oomf now" - and for the mist "Both mixed")
      motes: fine (about the size they were first drawn, half reel 1's) and ten times as many, a little hotter;
      every weapon gets a streak layer: fewer, faster sparks, each a strip that draws its own short trail (the blur, real in game);
      mist and smoke: denser, plus a fine-mote layer drifting in them;
      the whole weapon's living particles held to about 900 at once in a fight, so two in hand stay light."""
    out = []
    # (Noah, Dec 18, ~11:30: "The shape of the effect needs to match the model for exterior effects not individual small effects placed on
    # the model" - his pick "Bring back the shaped ones") fire, smoke and mist are the model's own shaped outside effects again (the _ext and
    # tier wraps, textured from Skyrim's own, sharpened); the particles are only the fine sparks, embers, motes and streaks
    looks = [l for l in LOOK[key] if l['kit'] not in ('flame', 'smoke', 'mist')]
    fine = []
    for l in [l for l in LOOK[key] if l['kit'] in ('mist', 'smoke')]:   # (fine motes drifting where the mist or smoke is)
        if not any(m['kit'] == 'mote' and m['pts'] == l['pts'] for m in looks):
            fine.append(dict(l, kit='mote', idle=l['idle'] * 1.0, fight=l['fight'] * 1.0, life=(l['life'][0] * 0.9, 0.3), size=(0.2, 0.06),
                             alpha=0.9, hot=1.5, world=True, name=l['name'] + 'fine'))
    looks += fine
    if not looks: return out
    first = next((l for l in looks if l['kit'] == 'mote'), looks[0])
    # (the sickle's acid: no streak lines - Dec 21)
    adds = [] if key in ('rapier', 'sickle') else [dict(first, kit='streak', idle=max(3, first['idle'] * 0.8), fight=max(8, first['fight'] * 1.6), life=(0.5, 0.15),
                 size=(first['size'][0] * 0.55, first['size'][1] * 0.3), speed=(first['speed'][0] * 2.2 + 5, first['speed'][1] * 1.5 + 2),
                 alpha=1.0, hot=first['hot'] + 0.3, world=True, name='streaks')]
    for s in looks + adds:
        P = pts[s['pts']]
        for when, rate in (('i', s['idle']), ('f', s['fight'] - s['idle'])):
            if rate <= 0: continue
            k = s['kit']
            if k == 'mote':
                r_, sz, a_, hot = rate * 10.0, (s['size'][0] * 1.1, s['size'][1] * 1.1), s['alpha'], s['hot'] * 1.15
            elif k in ('mist', 'smoke'):
                r_, sz, a_, hot = rate * 2.4, (s['size'][0] * 1.8, s['size'][1] * 1.8), min(0.6, s['alpha'] * 2.0), s['hot']
            elif k == 'streak':
                r_, sz, a_, hot = rate * 2.0, s['size'], s['alpha'], s['hot']
            else:
                r_, sz, a_, hot = rate * 2.0, (s['size'][0] * 1.4, s['size'][1] * 1.4), s['alpha'], s['hot']
            out.append(dict(s, name=f"PSYS_t{s['tier']}_{when}_{s['name']}", rate=r_, P=P, size=sz, alpha=a_, hot=hot))
    alive = sum(o['rate'] * o['life'][0] for o in out)
    if key == 'rapier': alive /= 6   # (one element's set shows at a time)
    if alive > 900:
        for o in out: o['rate'] *= 900 / alive
    return out


def spec_lines(sys_):
    L = []
    for k, s in enumerate(sys_):
        for p in s['P']: L.append('point m{} {:.2f} {:.2f} {:.2f}'.format(k, *p))
    for k, s in enumerate(sys_):
        donor, idx = KIT[s['kit']]
        c = s['col']; pk = [min(1.0, x * s['hot']) for x in c]
        if s['kit'] == 'streak': L.append(f"sys {s['name']} {VFX}{donor} {idx} m{k}"); L.append(f"set tex {STREAK_TEX}"); L.append(f"set rate {s['rate']}")
        else:
            L += [f"sys {s['name']} {VFX}{donor} {idx} m{k}", f"set rate {s['rate']}"]
            # (Dec 18, his "Make the new effects in blender": the flame, smoke and mist play our own simulated sheets - tools/blendfx.py - in
            # the donors' own grids, so their frames line up)
            if s['kit'] in BLSHEET: L.append(f"set tex {BLSHEET[s['kit']]}")
        L += [ 'set life {} {}'.format(*s['life']),
              'set size {} {}'.format(*s['size']), 'set speed {} {}'.format(*s['speed']), f"set grav {s['grav']}",
              'set scale {} {}'.format(*s['scale']), 'set c1 {:.3f} {:.3f} {:.3f} 0'.format(*c),
              'set c2 {:.3f} {:.3f} {:.3f} {:.3f}'.format(*pk, s['alpha']), 'set c3 {:.3f} {:.3f} {:.3f} 0'.format(*c), 'set fade {} {}'.format(*s['fade'])]
        if s['axis']: L.append('set axis {} {} {}'.format(*s['axis']))
        if s['decl']: L.append('set declination {} {}'.format(*s['decl']))
        L.append(f"set max {int(min(4000, max(64, s['rate'] * (s['life'][0] + s['life'][1]) * 1.4)))}")
        if s['world']: L.append('set world 1')
    return L


def build(key):
    model = WEAP[key][0]
    nif = MESH / model
    src = WORK / 'src' / (key + '.nif')
    if not src.exists(): shutil.copy(nif, src)     # (his approved model as it stood before this remake)
    # (Dec 18: the class weapons' tiers "Same as now" - each tier's own inner glow shell (_et<n>0) and the Carian Wand's casting stars kept;
    # only the old outside wraps of a tier (_et<n>1, _et<n>2) give way to the particles)
    # (Dec 18, his pick "Bring back the shaped ones": the shaped outside effects (_ext, the class weapons' tier wraps _et<n>) stay)
    drops = ['Emit_', 'PSYS']
    drops += [f't{t}_{w}_' for t in range(4) for w in 'if']   # (Dec 18: the Dec 15 systems were named t<n>_<i|f>_<kind> - they had stayed, stacked under the new)
    job = WORK / f'{key}_drop.job'
    job.write_text(f'base {src}\nout {nif}\n' + ''.join(f'drop {d}\n' for d in drops))
    r = subprocess.run([str(TOOLS / 'fxwrite'), str(job)], capture_output=True, text=True)
    if r.returncode: raise SystemExit(f'fxwrite failed {key}: ' + r.stderr[-400:])
    V, nodes = obj_of(nif, WORK / f'{key}.obj')
    sy = systems(key, points(key, V, nodes))
    spec = WORK / f'{key}_psys.txt'; spec.write_text('\n'.join(spec_lines(sy)) + '\n')
    r = subprocess.run([str(TOOLS / 'psysgraft'), str(nif), str(nif), str(spec)], capture_output=True, text=True)
    if r.returncode: raise SystemExit(f'psysgraft failed {key}: ' + r.stderr[-400:])
    print(key, '|', len(sy), 'systems |', (r.stdout.strip().splitlines() or [''])[-1])
    return sy


# ------------------------------------------------------------------------------------------------ the reel
def prev_xf(P):
    """the model's frame (x, up the blade, through) to the preview's (x, y, z up)"""
    P = np.asarray(P, np.float32)
    return np.stack([P[..., 0], -P[..., 2], P[..., 1]], -1)


def dds_png(rel, name, kind):
    from PIL import Image as I
    rel = rel.replace('\\', '/')
    if rel.lower().startswith('textures/'): rel = rel[9:]
    cand = TEXR / rel
    if not cand.exists():
        hits = [q for q in TEXR.rglob('*.dds') if q.as_posix().lower().endswith(rel.lower())]
        cand = hits[0] if hits else None
    import eggpieces as E
    if kind == 'g':
        g = cand.with_name(cand.name.replace('_d.dds', '_g.dds')) if cand else None
        im = I.open(g).convert('RGB') if g and g.exists() else I.new('RGB', (4, 4))
        # (Dec 18: in game the lit cracks and runes are the glow shells laid over this faint underglow, breathing up to full; the preview
        # draws the solid model only, so its underglow is raised to the shells' light at the top of a breath)
        im = I.eval(im, lambda v: min(255, v * 4))
    elif kind == 'n':
        nn = cand.with_name(cand.name.replace('_d.dds', '_n.dds')) if cand else None
        im = I.open(nn).convert('RGBA') if nn and nn.exists() else I.new('RGBA', (4, 4), (128, 128, 255, 60))
    else:
        im = I.open(cand).convert('RGB') if cand else I.new('RGB', (4, 4), (110, 110, 110))
    if max(im.size) > 2048: im = im.resize((max(4, im.width * 2048 // max(im.size)), max(4, im.height * 2048 // max(im.size))), Image.LANCZOS)
    im.save(E.OUT / f'{name}_{kind}.png')


def prep_preview(key):
    """the finished model as a preview piece (build/eggpieces/wv_<key>.obj, its textures), and its systems in the preview's frame"""
    import eggpieces as E
    name = 'wv_' + key
    tmp = WORK / f'{key}_final.obj'
    subprocess.run([str(TOOLS / 'nifobj'), str(MESH / WEAP[key][0]), str(tmp)], check=True, capture_output=True)
    lines, mats, cur, out = open(tmp).read().splitlines(), {}, None, []
    for ln in lines:
        if ln.startswith('v '):
            x, y, z = [float(q) for q in ln.split()[1:4]]
            out.append(f'v {x:.4f} {-z:.4f} {y:.4f}')
        elif ln.startswith('vn '):
            x, y, z = [float(q) for q in ln.split()[1:4]]
            out.append(f'vn {x:.4f} {-z:.4f} {y:.4f}')
        elif ln.startswith('usemtl '):
            tex = ln.split(' ', 1)[1].strip()
            if any(w in tex.lower() for w in ('_scb_', 'sheath', 'scabbard')): cur = None
            else:
                cur = mats.setdefault(tex, f'{name}_m{len(mats)}')
            out.append(f'usemtl {cur or name + "_skip"}')
        elif ln.startswith('# node'): continue
        else: out.append(ln)
    (E.OUT / f'{name}.obj').write_text('\n'.join(out) + '\n')
    for tex, m in mats.items():
        for k in ('d', 'n', 'g'): dds_png(tex, m, k)
    for k in ('d', 'n', 'g'): Image.new('RGBA' if k == 'n' else 'RGB', (4, 4)).save(E.OUT / f'{name}_skip_{k}.png')
    V, nodes = obj_of(MESH / WEAP[key][0], WORK / f'{key}_p.obj')
    sy = systems(key, points(key, V, nodes))
    return name, sy


def preview(keys):
    import eggpieces as E, eggpreview as P, trialpieces as TP, fastgbuf
    fastgbuf.install()
    clips = []
    for key in keys:
        if key == 'cloak':
            # (the cloak: no model of its own - a dark disc where you stand and a pillar your height, its embers round them)
            name = 'wv_cloak'
            L = []
            for i in range(24):
                a0, a1 = 2 * math.pi * i / 24, 2 * math.pi * (i + 1) / 24
                L += [f'v 0 0 0', f'v {44*math.cos(a0):.2f} {44*math.sin(a0):.2f} 0', f'v {44*math.cos(a1):.2f} {44*math.sin(a1):.2f} 0']
            L += ['vt 0.5 0.5', 'vn 0 0 1', f'usemtl {name}_m0'] + [f'f {3*i+1}/1/1 {3*i+2}/1/1 {3*i+3}/1/1' for i in range(24)]
            L += ['v -6 0 0', 'v 6 0 0', 'v 6 0 128', 'v -6 0 128', f'f 73/1/1 74/1/1 75/1/1', f'f 73/1/1 75/1/1 76/1/1']
            (E.OUT / f'{name}.obj').write_text('\n'.join(L) + '\n')
            Image.new('RGB', (4, 4), (22, 20, 18)).save(E.OUT / f'{name}_m0_d.png'); Image.new('RGBA', (4, 4), (128, 128, 255, 30)).save(E.OUT / f'{name}_m0_n.png')
            Image.new('RGB', (4, 4)).save(E.OUT / f'{name}_m0_g.png')
            WEAP['cloak'] = (None, None, 'C Dragonborn Cloak - fire-embers round you')
            sy = [dict(s, P=s['P']) for s in cloak_systems()]
            V, T, F, off = TP.model_frame(name, False)
        else:
            name, sy = prep_preview(key)
            V, T, F, off = TP.model_frame(name, False)
        S_ = []
        for s in sy:
            pv = (np.asarray(s['P'], np.float32) if key == 'cloak' else prev_xf(s['P'])) + off
            ax = tuple(prev_xf(np.array(s['axis'], np.float32))) if s['axis'] else None
            rate = s['rate']
            S_.append(dict(name=s['name'], pts=[tuple(map(float, p)) for p in pv], rate=rate, life=s['life'], size=s['size'], speed=s['speed'],
                           grav=s['grav'], col=s['col'], alpha=s['alpha'], fade=s['fade'], scale=s['scale'], axis=ax, decl=s['decl'], once=None,
                           radial=False, world=s['world'], hot=s['hot']))
        E.egg_systems = lambda n, _S=S_: _S
        E.ROUND[name] = dict(ground=False, elev=0.08, dist=1.75)   # (a weapon close up, nearly side-on)
        P.ground_of = lambda n: False
        P.PICS[name] = None
        P.LABELS[name] = WEAP[key][2]
        pic = WEAP[key][1] or PICFILL.get(key)
        if pic:
            dst = E.REF / f'wvref_{key}.png'
            if not dst.exists(): shutil.copy(ROOT / pic, dst)
            P.PICS[name] = f'wvref_{key}'
        else:
            # (no picture of his on file for it: its own model from the front as the left panel's stand-in)
            dst = E.REF / 'wvref_none.png'
            if not dst.exists():
                from PIL import ImageDraw
                im = Image.new('RGB', (1280, 720), (12, 12, 14)); ImageDraw.Draw(im).text((470, 350), 'worn effect - no picture', fill=(150, 150, 150)); im.save(dst)
            P.PICS[name] = 'wvref_none'
        d = WORK / f'clip_{key}'; d.mkdir(exist_ok=True)
        for f in d.glob('*.jpg'): f.unlink()
        P.frames(name, float(os.environ.get('PSECS', '4')), P.writer(name, d))
        clip = WORK / f'clip_{key}.mp4'
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(P.FPS), '-i', str(d / '%05d.jpg'), '-c:v', 'libx264', '-preset', 'veryfast',
                        '-pix_fmt', 'yuv420p', '-crf', '18', str(clip)], check=True)
        shutil.rmtree(d)
        for f in E.OUT.glob(f'{name}*'): f.unlink()   # (its preview textures: the disk is small)
        print('clip', key, flush=True)
        clips.append(clip)
    return clips


# ------------------------------------------------------------------------------------------------ the Dragonborn Cloak
# (his pick "Keep its idea, new quality": fire-embers drifting up round you, faint enough to see through) one world-space particle system
# in the altar's style hung on your body's root at your feet (src/Gun.cpp TickLightOrb places fx/dragoncloak.nif there each frame): fine
# white-gold embers born round you from your feet to your head, rising and slowly turning, staying where they were born as you move on
# (his Dec 6: no wall of embers dragged behind you), a few softer orange glows among them
def cloak_points(n=360):
    P = []
    for _ in range(n):
        a = rng.uniform(0, 2 * math.pi); r = 16 + 26 * math.sqrt(rng.uniform()); z = rng.uniform(6, 126)
        P.append((math.cos(a) * r, math.sin(a) * r, z))
    return np.array(P, np.float32)


# (Dec 18, from its frame: the embers read as faint white specks and the glows as soft balls - the embers larger, three times as many and
# kept orange (less white-hot), the glow balls dropped, a few bigger flecks for depth)
# (Dec 21, his "the Dragonborn cloak embers look blurry and move too fast": smaller, crisper and a slow drift up)
CLOAK = [S('mote', 'ring', 90, 90, (2.6, 0.7), (0.38, 0.12), (1.5, 1.0), 6, (1.0, 0.5, 0.16), 1.0, tier=0, world=True, hot=1.3, name='embers'),
         S('mote', 'ring', 14, 14, (2.2, 0.5), (0.6, 0.15), (1.0, 0.6), 4, (1.0, 0.4, 0.1), 0.9, tier=0, world=True, hot=1.2, name='flecks')]


def cloak_systems():
    P = cloak_points()
    return [dict(s, name=f"PSYS_t0_i_{s['name']}", rate=s['idle'], P=P) for s in CLOAK]


def build_cloak():
    nif = MESH / 'fx' / 'dragoncloak.nif'
    src = WORK / 'src' / 'dragoncloak.nif'
    if not src.exists() and nif.exists(): shutil.copy(nif, src)
    spec = WORK / 'cloak_psys.txt'; spec.write_text('\n'.join(spec_lines(cloak_systems())) + '\n')
    r = subprocess.run([str(TOOLS / 'psysgraft'), 'NEW', str(nif), str(spec)], capture_output=True, text=True)
    if r.returncode: raise SystemExit('psysgraft failed cloak: ' + r.stderr[-400:])
    print('cloak |', (r.stdout.strip().splitlines() or [''])[-1])


if __name__ == '__main__':
    cmd, keys = sys.argv[1], (sys.argv[2:] or list(LOOK) + ['cloak'])
    if cmd == 'build':
        for k in keys:
            if k == 'cloak': build_cloak()
            else: build(k)
    elif cmd == 'preview':
        preview(keys)
