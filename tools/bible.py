"""bible.py - docs/MOD_BIBLE.md: everything the mod holds NOW, written from its own data (sheets/*.json, data/CurseOfAlduin.esp, src/Generated.h, src/DebuffInfo.inl), so it can't fall behind. Run it after
changing a sheet:   python3 tools/bible.py       (Noah, Dec 25: "make ALL of the context story and EVERYTHING in my mod so the transfer doesnt miss any details and show outdated information")"""
import json, re, subprocess, pathlib, datetime
R = pathlib.Path(__file__).resolve().parent.parent; L = lambda n: json.load(open(R / f'sheets/{n}.json')); O = []
w = O.append
def clean(s): return re.sub(r'<[^>]+>', lambda m: '**' if m.group(0) in ('<b>', '</b>') else '', str(s)).replace('\n', ' ').strip()
def table(cols, rows): w('| ' + ' | '.join(cols) + ' |'); w('|' + '---|' * len(cols)); [w('| ' + ' | '.join(clean(c).replace('|', '/') for c in r) + ' |') for r in rows]; w('')
rev = subprocess.run(['git', '-C', str(R), 'log', '-1', '--format=%h %ad', '--date=format:%b %d %Y'], capture_output=True, text=True).stdout.strip()
w('# The Curse of Alduin: everything in the mod'); w(''); w(f'Written by `tools/bible.py` from the mod\'s own data at commit {rev}. **Don\'t edit this file by hand:** change the sheet, then run the script again. For what is waiting, unfinished or unseen, read `HANDOFF.md`.'); w('')
c = L('curse'); e = L('echo'); eg = L('eggs'); g = L('guides'); lo = L('lore')
w('## 1. The story'); w(''); w(f"**{clean(c['prologueTitle'])}.** {clean(c['prologue'])}"); w(''); w(f"**When every city is free:** {clean(c['freedAll'])}"); w(''); w(f"**Each city freed:** {clean(c['liftedBanner'])}. {clean(c['liftedText'])}"); w('')
w('### The story\'s pages, as the player reads them'); w('')
def dump(d, t):
    for k, v in (d.items() if isinstance(d, dict) else enumerate(d)):
        if isinstance(v, (dict, list)) and not all(isinstance(x, (int, float)) for x in (v.values() if isinstance(v, dict) else v)): dump(v, f'{t} {k}')
        elif k != 'by' and isinstance(v, str) and len(v) > 24 and ' ' in v and '\\' not in v: w(f'- *{t} {k}:* {clean(v)}')
dump(e['pages'], 'page'); w('')
w('### The 12 lore shards'); w(''); table(['Shard', 'Where', 'What it says'], [(r['title'], r['place'], r['text']) for r in lo['rows']])
w('## 2. The cities and their Dragon Priests'); w('')
gen = (R / 'src/Generated.h').read_text(); drops = dict((m[0], m[1]) for m in re.findall(r'CityBoss\{ "([^"]+)".*?0x[0-9A-F]+, "([^"]+)" \}', gen))
table(['City', 'Priest', 'He drops', 'Story', 'The city\'s whisper'], [(t['town'], c['bosses'].get(t['town'], {}).get('name', ''), drops.get(c['bosses'].get(t['town'], {}).get('name', ''), ''), c['bosses'].get(t['town'], {}).get('text', ''), t.get('whisper', {}).get('riddle', '')) for t in c['cities']])
w('## 3. The trials'); w(''); live = [t for t in c['trials'] if t.get('pool', True)]; w(f'{len(live)} are drawn, three a city, then the Dragon Priest. The numbers go by how many cities are already free.'); w('')
table(['Trial', 'What you do', 'How many', 'Seconds'], [(t['title'], t['text'], ' / '.join(map(str, t['n'])), ' / '.join(map(str, t['seconds'])) if any(t['seconds']) else 'no limit') for t in live]); w('Kept only so old saves still load, never drawn: ' + ', '.join(t['title'] for t in c['trials'] if not t.get('pool', True)) + '.'); w('')
w('## 4. The four classes and the player guide'); w(''); w('This is the in-game Codex, word for word. Internal ids: `summoner` = Necromancer, `destruction` = Battle-mage, `ranger` = Alchemist, `madness` = Doomcaller.'); w('')
def chap(ch, h):
    w(f"{h} {clean(ch['title'])}"); w('')
    for p in ch.get('paras', []): w(clean(p) if not str(p).startswith('@') else f'(The page shows the {str(p)[1:]} list.)'); w('')
for r in g['rows']:
    w(f"### {clean(r['book'])}"); w(''); [chap(ch, '####') for ch in r['chapters']]
w('### Chapters every class shares'); w(''); [chap(ch, '####') for ch in g['shared']]
pk = L('perks'); w('## 5. Perks'); w(''); w('Limits: ' + ', '.join(f'{k} {v}' for k, v in pk['limits'].items()) + '. Bought at the altar and taken by crushing the rune in your hand.'); w('')
CL = dict(summoner='Necromancer', destruction='Battle-mage', alchemist='Alchemist', ranger='Alchemist', madness='Doomcaller', spellsword='Doomcaller'); table(['Perk', 'For', 'Cost', 'What it does'], [(r['label'], CL.get(r['cls'], r['cls'] or 'Everyone'), r['cost'], r['description']) for r in pk['rows']])
t = L('tablet'); pool = [r for r in t['rows'] if r.get('pool', True)]; w('## 6. The Tablet of Mysteries'); w(''); w(f'{len(pool)} weapons are in the draw.'); w('')
table(['Weapon', 'Rarity', 'Kind', 'Uses', 'Power', 'Who left it'], [(r['label'], r.get('rarity', ''), r['type'], r['uses'], r['power'], r['owner']) for r in pool]); w('Out of the draw, kept as records so old saves load: ' + ', '.join(r['label'] for r in t['rows'] if not r.get('pool', True)) + '.'); w('')
w('## 7. The Easter eggs'); w(''); w('### The four wonder quests (open after 6 freed cities)'); w('')
for r in eg['rows']:
    w(f"#### {r['title']} ({CL.get(r['cls'], r['cls'])})"); w(''); w(f"Reward: {clean(r['rewardText'])}"); w('')
    for i, s in enumerate(r['steps']): w(f"{i + 1}. **{clean(s.get('title', ''))}**: {clean(s.get('text', ''))}. Hint: \"{clean(s.get('hint', ''))}\"")
    w('')
w('### The main story egg'); w(''); w('Free the altars and win each one\'s Simon-says (Riverwood gives the first whisper, the other nine a symbol each), ring Helgen\'s bell and survive the lockdown, strike the 5 night glyphs, set the 4 dials, fill the 7 stones on the Throat of the World with 30 souls, then beat the Echo of Alduin. Three hidden skulls play the secret song. Code: `src/CurseMain.inl`. Picks and history: `notes/main_story_egg.md`.'); w('')
en = L('enemies'); w('## 8. Enemies'); w(''); w(clean(en['about'])); w(''); table(['Enemy', 'From', 'First night', 'Weight', 'Health', 'Speed', 'Notes'], [(r['label'], r['plugin'], r['minRound'], r['weight'], r.get('healthMult', ''), r.get('speedMult', ''), ', '.join(x for x in (('elite' if r.get('elite') else ''), (f"boss every {r['bossEvery']}" if r.get('bossEvery') else ''), ('special round' if r.get('specialRound') else ''), r.get('kind', '')) if x)) for r in en['rows']])
for n, h in (('elite', 'Elites'), ('boss', 'The night\'s boss')): d = L(n); w(f'### {h}: numbers'); w(''); w(clean(d['about'])); w(''); table(['Setting', 'Value'], [(r['id'], r['value']) for r in d['rows']])
ev = L('events'); w('### Themed nights'); w(''); w(clean(ev['about'])); w(''); table(['Theme', 'Banner', 'Who comes', 'Finale'], [(r['label'], r['banner'], ', '.join(r['members']), r['finale']) for r in ev['rows']])
r = L('rounds'); w('## 9. How nights are tuned'); w(''); w(clean(r['about'])); w(''); table(['Setting', 'Value'], [(k, json.dumps(v)) for k, v in r['rows'][0].items() if k not in ('id', 'verify')])
ec = L('economy'); w('### Cursed Essence'); w(''); table(['For', 'Essence'], [(x['event'], x['points']) for x in ec['rows']])
w('## 10. Debuffs'); w(''); di = (R / 'src/DebuffInfo.inl').read_text(); K = re.findall(r'\{ "([^"]+)", "([^"]+)" \}', di.split('kDebuffNames')[1].split('};')[0]); table(['Debuff', 'What it does'], K)
w('Which weapon or spell lays which, and for how long (seconds; 0 = while it holds):'); w(''); table(['Source', 'Debuffs'], [(m[0], ', '.join(f'{k} {float(s):g}' for k, s in re.findall(r'kDebuff(\w+), ([\d.]+)f', m[1]))) for m in re.findall(r'\{ "([^"]+)", \{ \{(.*?)\} \}, \d+ \}', di.split('kDebuffSources[]')[1])])
w('## 11. Every item and spell record in the plugin'); w(''); w('From `tools/itemaudit.py`: kind, form id, editor id, name, how many share the model, model, words on the card. Old flasks, touch spells and unused pieces are still listed: they are **kept only so old saves load** and can\'t be got in the game.'); w(''); w('```'); w(subprocess.run(['python3', str(R / 'tools/itemaudit.py')], capture_output=True, text=True).stdout.rstrip()); w('```')
(R / 'docs/MOD_BIBLE.md').write_text('\n'.join(O) + '\n'); print(len('\n'.join(O)), 'characters')
