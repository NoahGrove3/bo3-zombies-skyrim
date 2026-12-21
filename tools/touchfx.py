"""(Noah, Dec 18, his picks: the five touch spells' palm strikes "remade like the wind", and "Yes, each its own" for the casting hands)
Each strike a gust of real Skyrim particle systems (tools/fxlib.py's kits) flown out of the palm by src/SwordSpells.inl SwordPalm, like
Gale Touch's (tools/galefx.py), and each casting hand its own small look:

  flame   "Flame jet + embers"   a short roaring tongue of Skyrim's fire, embers spraying (the scorch puff where it ends is its burst)
  frost   "Rime shards"          a spray of small ice shards flying out, glittering rime and a breath of cold mist
  shock   "Thunderclap"          one heavy bolt from the palm (Gun::LightningArc), a flash, blue sparks scattering
  sun     "Sunflare rays"        golden rays fanning out of the palm, bright motes drifting like dust in sunlight
  arcane  "Arcane filaments"     thin blue threads of force lashing out, fine motes and a small ring where they meet (blue, never red)

STYLES is read by tools/touchpreview.py too, so the preview runs on the game's numbers.

    python3 tools/touchfx.py            -> Meshes/CurseOfAlduin/fx/<elem>_gust.nif, <elem>_hand.nif
"""
import math, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import galefx

SPARK, FLAME, SMOKE, MIST, SHARD, GLINT = 0, 1, 2, 3, 4, 5
EMBER, FIREGOLD = (1.0, 0.55, 0.18), (1.0, 0.78, 0.35)
ICE, RIME = (0.50, 0.78, 1.0), (0.62, 0.84, 1.0)   # (Dec 21: frost light blue, never near-white)
VOLT, VOLTW = (0.45, 0.62, 1.0), (0.62, 0.75, 1.0)
GOLD, SUNW = (1.0, 0.80, 0.38), (1.0, 0.95, 0.78)
ARC, ARCW = (0.35, 0.58, 1.0), (0.72, 0.85, 1.0)

# per element: the gust's layers and the hand's layers - (kit, rate, life, life var, size, size var, speed, speed var, rise, end size,
# colour, alpha), as tools/galefx.py build() takes them
STYLES = {
    'flame': dict(gust=[(FLAME, 220, 0.42, 0.10, 7.5, 2.0, 10, 6, 6, 5.0, EMBER, 1.0),
                        (SPARK, 150, 0.6, 0.15, 1.0, 0.3, 30, 14, 12, 0.8, EMBER, 1.0)],
                  hand=[(FLAME, 26, 0.45, 0.1, 2.2, 0.5, 3, 2, 5, 1.5, EMBER, 1.0),
                        (SPARK, 20, 0.6, 0.2, 0.6, 0.2, 6, 3, 8, 0.6, EMBER, 1.0)]),
    'frost': dict(gust=[(SHARD, 120, 0.5, 0.12, 1.6, 0.5, 26, 10, -6, 1.0, ICE, 1.0),
                        (GLINT, 140, 0.55, 0.15, 0.9, 0.3, 20, 10, -2, 0.7, RIME, 1.0),
                        (MIST, 90, 0.6, 0.15, 6.0, 1.5, 8, 4, -1, 5.0, ICE, 0.35)],
                  hand=[(GLINT, 30, 0.7, 0.2, 0.6, 0.2, 2, 1, -1, 0.7, RIME, 0.95),
                        (MIST, 18, 0.8, 0.2, 2.4, 0.6, 2, 1, -2, 2.6, ICE, 0.3)]),
    'shock': dict(gust=[(SPARK, 260, 0.35, 0.1, 1.0, 0.3, 40, 20, -10, 0.6, VOLT, 1.0),
                        (SPARK, 70, 0.18, 0.05, 2.4, 0.6, 12, 6, 0, 1.0, VOLTW, 1.0)],
                  hand=[(SPARK, 36, 0.25, 0.08, 0.7, 0.2, 10, 5, 0, 0.5, VOLT, 1.0),
                        (SPARK, 10, 0.12, 0.04, 1.4, 0.3, 4, 2, 0, 0.8, VOLTW, 1.0)]),
    'sun': dict(gust=[(SPARK, 200, 0.5, 0.12, 1.1, 0.3, 34, 10, 2, 1.0, GOLD, 1.0),
                      (GLINT, 120, 1.0, 0.3, 0.7, 0.2, 6, 4, 4, 0.8, SUNW, 0.9)],
                hand=[(GLINT, 24, 0.9, 0.3, 0.6, 0.2, 2, 1, 3, 0.7, SUNW, 0.9),
                      (SPARK, 14, 0.5, 0.15, 0.9, 0.2, 4, 2, 2, 0.8, GOLD, 1.0)]),
    'arcane': dict(gust=[(SPARK, 240, 0.4, 0.1, 0.7, 0.2, 38, 16, 0, 0.6, ARC, 1.0),
                         (MIST, 60, 0.5, 0.12, 4.0, 1.0, 10, 4, 0, 3.0, ARC, 0.3),
                         (GLINT, 80, 0.6, 0.2, 0.6, 0.2, 14, 8, 1, 0.6, ARCW, 0.95)],
                   hand=[(SPARK, 30, 0.5, 0.15, 0.5, 0.15, 6, 3, 0, 0.5, ARC, 1.0),
                         (GLINT, 16, 0.7, 0.2, 0.5, 0.15, 2, 1, 1, 0.6, ARCW, 0.9)]),
}


def main():
    gust = [(x, 0.0, z) for x in range(-12, 13, 4) for z in (-8, -2, 4, 9)]
    ring = [(5 * math.cos(a), 5 * math.sin(a), 0.0) for a in [i * math.pi / 6 for i in range(12)]]
    for e, s in STYLES.items():
        galefx.build(f'{e}_gust', gust, s['gust'])
        galefx.build(f'{e}_hand', ring, s['hand'])


if __name__ == '__main__':
    main()
