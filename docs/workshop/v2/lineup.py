"""The Nights tab (Noah, Dec 5: "List every night and the enemies that come with them include special nights too all of it so I can
see the lineup" - "make sure it includes a model preview of the enemy and list what it does and what its attacks do, their full
stats essentially"). Worked out from the game's own rules (src/Director.cpp: Pace, WavesFor, WaveSize, HealthFor, StartRound,
PickEnemy, BossRow, the events) and its sheets; each enemy's own numbers read in the game (foeshow: foes.json), its photo taken
there (foe_imgs.json: the artifact's assets)."""
import json, math, pathlib
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent.parent
SH = lambda n: json.loads((ROOT / 'sheets' / f'{n}.json').read_text())
EN = {r['id']: r for r in SH('enemies')['rows']}
R = SH('rounds')['rows'][0]
EV = SH('events')
BOSS = {r['id']: r['value'] for r in SH('boss')['rows']}
CURSE = SH('curse')
CAP = json.loads((HERE / 'foes.json').read_text()) if (HERE / 'foes.json').exists() else {}
IMG = json.loads((HERE / 'foe_imgs.json').read_text()) if (HERE / 'foe_imgs.json').exists() else {}
LAST = 40


def pace(n):
    n = max(1, n)
    if n <= 10: return 1 + 0.4 * (n - 1)
    k = n - 10
    return 4.6 + 0.5 * k + (0.7 / 180) * k * k


def pace_round(n): return max(1, int(math.floor(pace(n) + 0.5)))
def waves_for(n): return min(8, 3 + pace_round(n) // 2)


def health_at(r):
    hp = R['hpStart']
    for i in range(2, min(r, R['hpCapRound']) + 1):
        hp = hp + R['hpLinearPerRound'] if i <= R['hpLinearUntil'] else hp * R['hpMultAfter']
    if r > R['hpCapRound']: hp *= R['hpGrowthAfterCap'] ** (r - R['hpCapRound'])
    if r > 10: hp *= 1.08 ** (r - 10)
    return hp / R['hpScale']


def health_for(n):
    e = pace(n); lo = math.floor(e); f = e - lo
    return health_at(lo) * (1 - f) + health_at(lo + 1) * f


def speed_for(n):
    s = 100
    for at, v in R['speedTiers']:
        if pace(n) >= at: s = v
    return s


EVERY, FIRST = R['specialEveryRounds'], R['specialFirstRound']
BOSS_ROWS = [r['id'] for r in SH('enemies')['rows'] if r.get('bossEvery', 0) > 0 and r['id'] != 'herald' and not r.get('removed')]
KEPT = ['mb_giant_brute', 'mb_minotaur_lord', 'mb_ogrim_lord', 'mb_dragon']   # (Director BossRow kFirst / RaiseMiniBoss: the ones he kept)
NIGHT_POOL = [r for r in SH('enemies')['rows'] if not r.get('removed') and r['weight'] > 0 and not r['specialRound'] and r['minRound'] < 99]
HOUNDS = [r for r in SH('enemies')['rows'] if not r.get('removed') and r['weight'] > 0 and r['specialRound']]


def boss_of(n):
    if n % EVERY: return None
    if n < 2 * EVERY: return dict(kind='kept', rows=KEPT, note='one of the four kept mini-bosses, in turn by save')
    rows = [b for b in BOSS_ROWS]
    row = rows[max(0, n // EVERY - 2) % len(rows)]
    return dict(kind='boss', rows=[row], note='') if n >= EN[row]['minRound'] else None


def nights():
    out, seen = [], set()
    for n in range(1, LAST + 1):
        hound = n >= FIRST and (n - FIRST) % EVERY == 0
        waves = 2 + (n - FIRST) // EVERY if hound else waves_for(n)
        first = 20 + 5 * (n - 1)
        sizes = [first + 10 * w for w in range(waves)]
        pool = HOUNDS if hound else [r for r in NIGHT_POOL if r['minRound'] <= n]
        tot = sum(r['weight'] for r in pool) or 1
        ids = [r['id'] for r in pool]
        new = [i for i in ids if i not in seen]
        seen.update(ids)
        b = boss_of(n)
        out.append(dict(n=n, hound=hound, waves=waves, sizes=sizes, total=sum(sizes), hp=round(health_for(n)), speed=speed_for(n),
                        pace=round(pace(n), 1), pool=[dict(id=r['id'], share=round(100 * r['weight'] / tot)) for r in pool], new=new,
                        boss=b, mini=(not hound and not b), event=(not hound and n >= EV['minNight']), themed=(not hound and waves >= 4),
                        early=round(min(1.0, 0.75 + 0.03125 * n) * 100)))
    return out


# what each one does beyond its blows - from the game's own code (src/Director.cpp TickChampions, TickBoss; Perks.cpp OnZombieHit)
BLOW = 'Each blow takes 30% of your health (a quarter less on night 1, full from night 8); a shield held toward it stops 80%, a raised weapon half. Only one blow lands every 0.45 s, whoever strikes.'
MOVES = {
    'reaper': [('Grave Sweep', 'Every 7 s when you are within 3 m: an 0.8 s wind-up (a power-attack start and a warning sound), then a dark half-circle sweep 3.4 m in front of it. Caught in it: 15% of your health, half your stamina, and you stagger (your pick, Dec 5 - it used to knock you to the ground: the knockdown you saw over and over). Jump, or get behind it, and it misses.'),
               ('Enraged', 'Below 35% health: 35% faster, and the sweep comes every 4.5 s.')],
    'brute': [('Ground Pound', 'Only once it is below 30% health (your pick, Dec 5 - these are the wind blasts you saw): every 8 s within 6 m, an 0.9 s wind-up, then it slams the ground - a ring of eight wind blasts 2.4 m round it. Within 4.2 m: 14% of your health, no stagger. Jump and it misses.'),
              ('Fear aura', 'Its own Draman Fear Aura casts Hysteria on you up close.'),
              ('Enraged', 'Below 35% health: 35% faster, the pound every 5.2 s.')],
    'bloater': [('Shield Charge', 'Every 9 s, from 4.5 to 16 m with a clear line to you: an 0.8 s wind-up, then it charges straight at you for 1.2 s. Runs you down: 16% of your health and a stagger. Runs into a wall: stunned for 3 s - your moment.'),
                ('Enraged', 'Below 35% health: 35% faster, the charge every 5.9 s.')],
    'frost_brute': [('Enraged', 'Below 35% health: 35% faster. No move of ours - its own swings (below).')],
    'wrath_brute': [('Enraged', 'Below 35% health: 35% faster. No move of ours - its own swings (below).')],
    'ogrim': [('Enraged', 'Below 35% health: 35% faster. No move of ours - its own swings (below).')],
}
BOSSKIT = [('Fire Breath', f'From {BOSS["slamRange"]/100:.1f} to {BOSS["breathRange"]/100:.0f} m: it rears a second ("draws breath - get out of the way!"), then breathes a widening cone of fire.'),
           ('Rending Flurry', f'Up close: three raking claw swipes (five enraged), each lunging it forward - {BOSS["clawHit"]*100:.0f}% of your health a rake, the last {BOSS["clawLast"]*100:.0f}% and it rips the ground.'),
           ('Wyrm Leap', f'Every {BOSS["roarEvery"]:.0f} s from 6 to 18 m: it springs into the sky, its shadow follows you, and it crashes down where it falls ("leaps - move!"). Not for a flier.'),
           ('Grave Slam', f'Every {BOSS["slamEvery"]:.0f} s within {BOSS["slamRange"]/100:.1f} m: it rears up (0.9 s, 0.6 enraged) and the ground round it bursts - {BOSS["slamDamage"]*100:.0f}% of your health and a stagger.'),
           ('Grave Eruption', f'From 3.8 to 18 m: the earth splits in a line from it to you, burst after burst - {BOSS["eruptionDamage"]*100:.0f}% each. Sidestep.'),
           ('Summons', f'Every {BOSS["summonEvery"]:.0f} s: {BOSS["summonCount"]:.0f} of the dead rise round it.'),
           ('Enraged', f'At {BOSS["enrageAt"]*100:.0f}% health: a ring of fire bursts round it, the dead answer, it is {BOSS["enrageSpeed"]:.0f}% faster and its moves come {100-BOSS["enrageCooldownMult"]*100:.0f}% sooner; Ash Fall - burning stars fall round you, each marked on the ground a moment first.'),
           ('Health', f'{BOSS["healthMult"]:.0f} times a zombie\'s health that night (at least {BOSS["minHealth"]/R["hpScale"]:.0f}); each of its blows {BOSS["meleeShare"]*100:.0f}% of your health. Slain: +{BOSS["killPoints"]:.0f} Cursed Essence and a power-up at dawn.')]

GROUPS = [
    ('night', 'The night\'s dead', 'They rise on every ordinary night, from the night shown on; the chance is each one\'s share of the night\'s risen on the last night of this list.'),
    ('hound', 'Hound nights', f'Every {EVERY}th night from night {FIRST}: Death Hounds and nothing else - 2 waves the first time, one more each hound night after. The night\'s boss still comes.'),
    ('boss', 'Bosses', f'Every {EVERY}th night, about {BOSS["spawnDelay"]:.0f} s into it, in front of you. Night 5: one of the four kept mini-bosses; then the three bosses in turn.'),
    ('mini', 'Mini-bosses', 'One night in five (not a boss or hound night), with the middle wave: a roar, the sky flashes, a banner, and one of the four kept rises 14 m away. Slain: a wonder part.'),
    ('event', 'Event nights and themed waves', f'From night {EV["minNight"]}, 1 night in 8 (never a hound night) is an event night: the whole night themed, double Cursed Essence, twice as many at once. And on an ordinary night from wave 3 (not the last), 1 wave in 6 is a themed wave of the same (two a night at most).'),
    ('elite', 'The Priest\'s Seals\' guards', 'Each city\'s third trial: a guard stands over each of its three seals - one of these four, stepping out of a portal.'),
    ('priest', 'Dragon Priests', 'The last of each city\'s trials calls out its Dragon Priest; slaying him frees the city.'),
    ('egg', 'The Wonder quests\' bosses', 'The last step of each class\'s Wonder Easter egg.'),
]
THEMES = {r['id']: r for r in EV['rows']}


def foes():
    out = {}
    def add(i, group, where, **kw):
        r = EN[i]
        f = out.setdefault(i, dict(id=i, name=r['label'], plugin=r['plugin'], groups=[], where=[], hp=r['healthMult'], speed=r['speedMult'],
                                   kind=['zombie', 'reaper', 'necro', 'minion'].index(r.get('kind', 'zombie')), moves=[]))
        if group not in f['groups']: f['groups'].append(group)
        f['where'].append(where)
        f.update(kw)
    tot = sum(r['weight'] for r in NIGHT_POOL if r['minRound'] <= LAST)
    for r in sorted(NIGHT_POOL, key=lambda r: (r['minRound'], -r['weight'])):
        add(r['id'], 'night', f'From night {r["minRound"]} ({100 * r["weight"] / tot:.0f}% of the night\'s risen by night {LAST})', first=r['minRound'])
    ht = sum(r['weight'] for r in HOUNDS)
    for r in HOUNDS: add(r['id'], 'hound', f'Hound nights ({100 * r["weight"] / ht:.0f}% of the pack)', first=FIRST)
    for i in KEPT: add(i, 'boss', 'Night 5\'s boss (one of four, in turn)', first=5)
    for k, i in enumerate(BOSS_ROWS): add(i, 'boss', f'Boss of nights {", ".join(str(n) for n in range(EN[i]["minRound"], LAST + 1, EVERY * len(BOSS_ROWS)))} ...', first=EN[i]['minRound'])
    for i in KEPT: add(i, 'mini', 'A mini-boss (1 night in 5)', first=1)
    for t in EV['rows']:
        for m in t['members']: add(m, 'event', f'{t["label"].title()} (event night / themed wave)')
        if t['finale'] and t['finale'] != 'none': add(t['finale'], 'event', f'{t["label"].title()}: rises last, at the end of its wave')
    for i in ('reaper', 'brute', 'frost_brute', 'wrath_brute'): add(i, 'elite', 'A seal\'s guard (the Priest\'s Seals)')
    for city, b in CURSE['bosses'].items(): add(b['row'], 'priest', f'{b["name"]} - {city}', title=b['name'])
    for q in SH('eggs')['rows']:
        for s in q['steps']:
            if s['type'] == 'boss' and s['row'] in EN: add(s['row'], 'egg', f'{s["name"]} - {q["title"] if "title" in q else q["id"]}', title=s['name'])
    for f in out.values():
        f['moves'] = [dict(n=a, t=b) for a, b in MOVES.get(f['id'], [])]
        if 'boss' in f['groups']: f['bosskit'] = True
        f['cap'] = CAP.get(f['id'])
        f['img'] = IMG.get(f['id'], '')
    return list(out.values())


def lineup():
    return dict(nights=nights(), foes=foes(), groups=[dict(id=a, name=b, about=c) for a, b, c in GROUPS], blow=BLOW,
                bosskit=[dict(n=a, t=b) for a, b in BOSSKIT],
                themes=[dict(id=t['id'], name=t['label'].title(), members=t['members'], finale=t['finale'] if t['finale'] != 'none' else '',
                             count=t['waveCount'], hp=t['waveHp'], speed=t['waveSpeed'], color=t['color']) for t in EV['rows']],
                rules=dict(every=EVERY, first=FIRST, event=EV['minNight'], last=LAST))


if __name__ == '__main__':
    L = lineup()
    for n in L['nights'][:12]: print(n['n'], 'hound' if n['hound'] else '', n['waves'], n['sizes'], n['hp'], n['speed'], n['boss'], [p['id'] for p in n['pool']][:4], n['new'])
    print(len(L['foes']), 'foes:', [f['id'] for f in L['foes']])
