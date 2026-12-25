#!/usr/bin/env python3
"""Every item of ours a player can hold: its model measured as Skyrim stands it over the inventory card (tools/modelconv/invcheck.cpp).
    python3 tools/invsheet.py [game Data/Meshes]      form, name, model, sphere, seen, off-middle, nearness, turn, fill
"""
import sys, subprocess, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import itemaudit as A
OURS = A.ROOT / 'assets/fx/Meshes'
GAME = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else '/mnt/d/SteamLibrary/steamapps/common/Skyrim Special Edition/Data/Meshes')
def find(m):
    for r in (OURS, GAME):
        p = r
        for k in m.replace('\\', '/').split('/'):
            q = p / k
            if not q.exists(): q = next((x for x in p.iterdir() if x.name.lower() == k.lower()), None) if p.is_dir() else None
            if q is None: p = None; break
            p = q
        if p: return p, 'ours' if r is OURS else 'game'
    return None, 'missing'
if __name__ == '__main__':
    seen = {}
    for x in A.rows():
        if x['model'] and not x['model'].startswith('(') and not any(k in x['id'] for k in ('ShoutSpell', 'SwordArt')): seen.setdefault(x['model'].lower(), []).append(x)
    for m, xs in sorted(seen.items(), key=lambda q: (q[1][0]['type'], q[1][0]['id'])):
        p, w = find(m)
        o = subprocess.run(['/home/claude/tools/invcheck', str(p)], capture_output=True, text=True).stdout.rstrip().split('\t')[1:] if p else []
        print(f"{xs[0]['type']:6} {xs[0]['form']:06X} {xs[0]['name'][:30]:30} x{len(xs):<2} {w:7} {m[-44:]:44}", ' '.join(f'{a:>8}' for a in o))
