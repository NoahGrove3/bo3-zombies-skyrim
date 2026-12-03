"""The Spellsword's new sets to choose from (Noah, Dec 2: "the spellsword pants are cutting through the player model can we give
spellsword a new armor set for me to choose from?" - his answers: "Show me several styles", "Skyrim's own pieces only"): four of
Skyrim's own armour sets (cuirass, gauntlets, boots - male, full weight), each worn on the same male Nord as the workshop's other
player pictures (Skyrim's head, eyes and hair from build/player). Read from Noah's game (build/ssets, never committed) and packed
as tools/playerpreview.py packs the class sets.

    python3 tools/spellswordsets.py    -> build/preview/live/plr_ss_<set>.json (+ live/tex/plr_*)
"""
import json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import zombiepreview as ZP
import playerpreview as PP

M = ROOT / 'build' / 'ssets' / 'meshes'
SETS = {
    'elven': ['armor/elven/m/cuirass_1.nif', 'armor/elven/m/gauntlets_1.nif', 'armor/elven/m/boots_1.nif'],
    'glass': ['armor/glass/m/cuirass_1.nif', 'armor/glass/m/gauntlets_1.nif', 'armor/glass/m/boots_1.nif'],
    'stalhrim': ['dlc02/armor/stahlrimlight/m/cuirass_1.nif', 'dlc02/armor/stahlrimlight/m/gauntlets_1.nif', 'dlc02/armor/stahlrimlight/m/boots_1.nif'],
    'nordic': ['dlc02/armor/nordiccarved/nordiccarvedcuirassm_1.nif', 'dlc02/armor/nordiccarved/nordiccarvedglovesm_1.nif', 'dlc02/armor/nordiccarved/nordiccarvedbootsm_1.nif'],
}


def build():
    for key, parts in SETS.items():
        shapes, extra = [], {}
        for rel in parts + ['HEAD', 'EYES', 'HAIR']:
            nif = PP.OWN.get(rel) or M / rel
            d = ZP.read(nif)
            for s in d['shapes']:
                if 'Boxers' in s['name'] or '1stperson' in s['name'].lower(): continue
                if 'stalhrimmisc' in s['tex'].lower(): continue   # (the stalhrim's ice layer is drawn by Skyrim's multi-layer shader: left out)
                shapes.append(s)
                if rel == 'HAIR': extra[s['name']] = {'tint': PP.HAIR_TINT}
        head, gz = PP.pack(shapes, extra)
        for h, s in zip(head, shapes):
            if s['name'].lower().startswith('hair') or 'hair' in s['tex'].lower(): h['tint'] = PP.HAIR_TINT
        out = PP.OUT / f'plr_ss_{key}.json'
        out.write_text(json.dumps({'key': 'ss_' + key, 'shapes': head, 'gz': gz}, separators=(',', ':')))
        print(key, len(head), 'shapes', [h['name'] + ':' + (h['map'] or '-') for h in head], out.stat().st_size // 1024, 'KB')


if __name__ == '__main__':
    build()
