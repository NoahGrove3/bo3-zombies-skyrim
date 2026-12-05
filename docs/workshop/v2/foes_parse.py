"""foes.json from the game's foeshow lines (one text file per enemy row, written on Noah's PC by un_tmp/foe.sh): python3 foes_parse.py <dir>"""
import json, pathlib, re, sys
HERE = pathlib.Path(__file__).resolve().parent
out = {}
for p in sorted(pathlib.Path(sys.argv[1]).glob('*.txt')):
    row = p.stem
    c = dict(hands=[], spells=[], shouts=[], attacks=[])
    seen_attack = set()
    for ln in p.read_text(errors='replace').splitlines():
        if not ln.startswith(f'foe: {row} '): continue
        t = ln[len(f'foe: {row} '):]
        if m := re.match(r"'(.*)' \| race (.*?) \| base (.*?) \[([0-9A-F]+)\] from (.*?) \| health ([\d.]+) \(night (\d+)\), speed ([\d.]+), scale ([\d.]+), damage x([\d.]+)", t):
            c.update(label=m[1], race=m[2], base=m[3], form=m[4], file=m[5], health=float(m[6]), night=int(m[7]), speedNow=float(m[8]), scale=float(m[9]), dmg=float(m[10]))
        elif m := re.match(r"(right|left) hand: (.*?) - damage (\d+), reach ([\d.]+), speed ([\d.]+), (\d+)( enchanted (.*))?$", t):
            c['hands'].append(dict(hand=m[1], name=m[2], damage=int(m[3]), reach=float(m[4]), speed=float(m[5]), enchant=m[8] or ''))
        elif m := re.match(r"(right|left) hand: (.*) \((\w+)\)$", t):
            c['hands'].append(dict(hand=m[1], name=m[2], kind=m[3]))
        elif m := re.match(r"(spell|its spell|race spell): (.*?) \[([0-9A-F]+)\] - (.*)$", t):
            if m[2].startswith('FEC '): continue   # (another mod's death-effects bookkeeping, on every NPC)
            fx = re.sub(r' \(archetype \d+, magnitude ([\d.]+)\)', lambda q: '' if float(q[1]) == 0 else f' ({float(q[1]):g})', m[4])
            if not any(s['name'] == m[2] for s in c['spells']): c['spells'].append(dict(how=m[1], name=m[2], fx=fx if fx.strip() != '-' else ''))
        elif m := re.match(r"shout: (.*)$", t):
            c['shouts'].append(m[1])
        elif m := re.match(r"attack \((\w+)\) (\S+) - damage x([\d.]+), chance ([\d.]+)(.*?), knock-down ([\d.]+), stagger ([\d.-]+)( spell (.*))?$", t):
            if m[2] in seen_attack: continue   # (the race's and its own: the first said is the one it uses)
            seen_attack.add(m[2])
            fl = m[5]
            c['attacks'].append(dict(whose=m[1], ev=m[2], dmg=float(m[3]), chance=float(m[4]), power='POWER' in fl, bash='bash' in fl, charge='charge' in fl, rot='rotating' in fl,
                                     knock=float(m[6]), stagger=float(m[7]), spell=m[9] or ''))
    if 'label' in c: out[row] = c
    else: print('no foe line for', row)
(HERE / 'foes.json').write_text(json.dumps(out, indent=1, ensure_ascii=False))
print(len(out), 'foes read')
