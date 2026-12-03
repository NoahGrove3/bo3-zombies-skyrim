#!/usr/bin/env python3
"""(Noah, Dec 2: "I also finalized the sound workshop tab so build that") his Sounds-tab choices put in the game: only the takes he
marked Use, each cut, looped and levelled exactly as its preview was (tools/sfx_process.py), at 44.1 kHz - mono for a sound placed in
the world (Skyrim moves it with its source), stereo for the menus and the HUD - into assets/sound/v2/<folder>/ (the release copies them
to Data\\Sound\\fx\\CurseOfAlduin\\v2\\), and each sound's record pointed at its takes (several are played in turn: src/Audio.cpp).

    python3 tools/sfx_install.py <raw dir> <his dir> <gens.txt> <decisions dir> [replaced.txt]

  decisions dir   the workshop's sfxok rows, one JSON file each (<folder>__<file>@<take>.json, as ArtifactData saves them); a copy
                  is kept in tools/data/sfx_decisions.json so the build can be made again
Where each sound plays: tools/sfx_map.py. Writes sheets/sounds.json (his takes in the records; a record of its own, sx_..., for
every sound that doesn't play as one of the game's), tools/data/sfx_cards.json (the weapon and trial moments, for
tools/workshoppicks.py) and tools/data/sfx_installed.json (what went where, and what has no moment in the game yet).
"""
import glob, json, os, pathlib, re, subprocess, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import sfx_process as P
import sfx_map

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / 'assets' / 'sound' / 'v2'
SR_GAME = 44100
GAME_DIR = 'fx\\CurseOfAlduin\\v2'
FLAT = ('01', '02', '03', '04', '08', '09', '10', '20')   # (the menus, the HUD, the night's stingers, the altar's and the brews': not placed in the world)


def slug(label):
    return re.sub(r'[^a-z0-9_]', '_', label.split('/', 1)[1].replace('/', '_').lower())


def main():
    raw, his, gens, dec = map(pathlib.Path, sys.argv[1:5])
    gone = set(pathlib.Path(sys.argv[5]).read_text().split()) if len(sys.argv) > 5 else set()
    S = json.loads((ROOT / 'docs/workshop/v2/sfx.json').read_text())
    items = {f"{f['id']}/{i['file']}": i for f in S['folders'] for i in f['items']}
    # his choices
    D = {}
    for f in glob.glob(str(dec / '*.json')):
        d = json.load(open(f))
        D[os.path.basename(f)[:-5].replace('@', '~')] = {'v': d.get('v'), 'note': d.get('note', '')}
    (ROOT / 'tools/data/sfx_decisions.json').write_text(json.dumps(dict(sorted(D.items())), indent=0))
    # every take, as the previews had them (his own first, then the made ones in the order they were made)
    by_what = {re.sub(r'[\\/:*?"<>|]', '', i['what']).strip(): k for k, i in items.items()}
    takes = {}
    for p in sorted(his.rglob('*.wav')):
        k = by_what.get(p.stem)
        if k and f'{k}#his' not in gone: takes.setdefault(k, []).append(('his', p))
    files = {p.stem.rsplit('__', 1)[1]: p for p in raw.glob('*.mp3')}
    for l in open(gens):
        g = l.split()[2]
        if g in gone or g not in files: continue
        k = files[g].stem.rsplit('__', 1)[0].replace('__', '/')
        if k in items: takes.setdefault(k, []).append((g, files[g]))
    sheet = json.loads((ROOT / 'sheets/sounds.json').read_text())
    rows = [r for r in sheet['rows'] if not r['id'].startswith('sx_')]
    byid = {r['id']: r for r in rows}
    cards, trials, done, unhooked, silent, skipped = {}, {}, {}, [], [], []
    for k, it in items.items():
        use = [(tid, p) for tid, p in takes.get(k, []) if D.get(f"{k.replace('/', '__')}~{tid}", {}).get('v') == 'use']
        if k in sfx_map.REUSE:   # (made from other takes of his: tools/sfx_reuse.py - kept as they were)
            prev = json.loads((ROOT / 'tools/data/sfx_installed.json').read_text())['sounds'].get(k)
            if prev:
                done[k] = prev
                continue
        if k in sfx_map.SKIP:   # (his pick: left out of the game)
            for f in (OUT / k.split('/', 1)[0]).glob(f'{slug(k)}_*.wav'): f.unlink()
            skipped.append(k)
            continue
        if not use:
            if not it.get('own'): silent.append(k)
            continue
        fid = k[:2]
        pl = sfx_map.places(k)
        ids = [x[3:] for x in pl if x.startswith('id:')]
        space = byid[ids[0]]['space'] if ids else ('2d' if fid in FLAT else '3d')
        paths = []
        made = json.loads((ROOT / 'tools/data/sfx_installed.json').read_text()).get('sounds', {}).get(k, {}) if (ROOT / 'tools/data/sfx_installed.json').exists() else {}
        same = made.get('ids') == [tid for tid, _ in use] and all((OUT / k.split('/', 1)[0] / f'{slug(k)}_{n}.wav').exists() for n in range(1, len(use) + 1))
        for n, (tid, p) in enumerate(use, 1):
            if same:   # (the same takes as last time: already made)
                paths.append(f'{GAME_DIR}\\{k.split("/", 1)[0]}\\{slug(k)}_{n}.wav'); continue
            y, info = P.process(P.load(p), k, it['loop'])
            if space == '3d': y = y.mean(axis=1, keepdims=True)
            dst = OUT / k.split('/', 1)[0] / f'{slug(k)}_{n}.wav'
            dst.parent.mkdir(parents=True, exist_ok=True)
            pcm = (np.clip(y, -1, 1) * 32767).astype('<i2').tobytes()
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 's16le', '-ar', str(P.SR), '-ac', str(y.shape[1]), '-i', '-',
                            '-af', 'aresample=resampler=soxr', '-ar', str(SR_GAME), '-c:a', 'pcm_s16le', str(dst)], input=pcm, check=True)
            paths.append(f'{GAME_DIR}\\{dst.parent.name}\\{dst.name}')
        sid = None
        for x in ids:   # one of the game's own records: his takes in it
            r = byid[x]
            if not r.get('was') and not r['files'][0].startswith(GAME_DIR):   # (the old clips' names, so the picks made by them still find it)
                r['was'] = sorted({f.split('\\')[-1][:-4] for f in r['files']})
            r.update(files=paths, file=paths[0], shift=0, atten=0, layer='none', loop=bool(it['loop']))
            r['use'] = re.sub(r'^\(his Sounds tab\) ', '', r.get('use', ''))
            r['use'] = '(his Sounds tab) ' + r['use']
            sid = sid or x
        if 'new' in pl or not sid:
            nid = 'sx_' + slug(k)
            rows.append({'id': nid, 'plugin': 'CurseOfAlduin.esp', 'localId': 'auto', 'editorId': 'COA_' + nid, 'verify': [],
                         'space': space, 'cat': 'ui' if fid in ('01', '02') else 'sfx', 'file': paths[0], 'files': paths, 'shift': 0,
                         'layer': 'none', 'atten': 0, 'loop': bool(it['loop']), 'use': f"(his Sounds tab) {it['what']}"})
            sid = sid or nid
            if 'new' in pl and nid != sid: sid = nid
        for x in pl:
            if x.startswith('card:'):
                q = x.split(':'); cards.setdefault(':'.join(q[1:-1]), {})[q[-1]] = sid
            elif x.startswith('trial:'):
                trials[x[6:]] = sid
        hooked = bool(ids) or any(x.startswith(('card:', 'trial:')) for x in pl) or k in sfx_map.CODE
        done[k] = {'sound': sid, 'takes': len(use), 'ids': [tid for tid, _ in use], 'files': paths, 'hooked': hooked}
        if not hooked: unhooked.append(k)
        print(f'{k}: {len(use)} take(s) -> {sid}{"" if hooked else "  (no moment yet)"}')
    sheet['rows'] = rows
    (ROOT / 'sheets/sounds.json').write_text(json.dumps(sheet, indent=1) + '\n')
    (ROOT / 'tools/data/sfx_cards.json').write_text(json.dumps({'cards': cards, 'trials': trials}, indent=1))
    (ROOT / 'tools/data/sfx_installed.json').write_text(json.dumps({'sounds': done, 'unhooked': unhooked, 'silent': silent, 'skipped': skipped}, indent=0))
    mb = sum(f.stat().st_size for f in OUT.rglob('*.wav')) / 1e6
    print(f'{len(done)} sounds in the game ({sum(d["takes"] for d in done.values())} takes, {mb:.0f} MB); '
          f'{len(done) - len(unhooked)} with their moment, {len(unhooked)} waiting for one; {len(silent)} with no take to use')


if __name__ == '__main__':
    main()
