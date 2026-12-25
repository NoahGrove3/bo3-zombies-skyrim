"""which of our models and textures nothing uses any more (Noah, Dec 24: "Remove the old weapon models and outdated assets like the bows and flasks").  python3 tools/unused.py
Used = named by the plugin's code or record file (a name put together in code counts for every file it could make), or by a model that is used. Writes notes/unused_assets.txt"""
import re, os, pathlib, collections
R = pathlib.Path(__file__).resolve().parents[1]; A = R / 'assets/fx'; files = {}
for d in ('Meshes', 'Textures'):
    for p in (A / d).rglob('*'):
        if p.is_file(): files[str(p.relative_to(A)).lower()] = p
print(len(files), 'files', sum(p.stat().st_size for p in files.values()) // 2**20, 'MB')
norm = lambda s: re.sub(r'\\+', '/', s.lower()).lstrip('/')
lits, pats = set(), set()
txt = [p for p in (R / 'src').iterdir() if p.suffix in ('.cpp', '.h', '.inl')] + list(R.glob('data/*.ini')) + list(R.glob('assets/**/*.ini')) + list(R.glob('assets/**/*.json')) + list(R.glob('assets/**/*.xml'))
for p in txt:
    s = p.read_text(errors='replace')
    if p.suffix in ('.ini', '.json', '.xml'): L = re.findall(r'[\w\\/ .{}%\-]+\.(?:nif|dds)', s, re.I)
    else: L = [x for x in re.findall(r'"((?:[^"\\\n]|\\.)*)"', s) if len(x) > 2] + re.findall(r'R"\w*\(([^)]*)\)', s)
    for x in L:
        x = norm(x)
        if '{' in x or '%' in x: pats.add(x)
        else: lits.add(x)
        if x.endswith('/') and x.count('/') >= 1: pats.add(x + '{}')     # (a folder a name is added to)
esp = b''.join(p.read_bytes() for p in (R / 'data').glob('*.es[pl]'))
for m in re.findall(rb'[\x20-\x7e]{4,}', esp):
    for x in re.findall(r'[\w\\/ .\-\']+\.(?:nif|dds)', m.decode()): lits.add(norm(x))
stem = lambda s: re.sub(r'^(meshes|textures)/', '', s)
used, why = set(), {}
def add(f, w):
    if f in files and f not in used: used.add(f); why[f] = w; todo.append(f)
todo = []; by = collections.defaultdict(list)
for f in files: by[stem(f)].append(f)
words = {l for l in lits if '/' not in l and '.' not in l}
for l in lits:
    k = stem(l)
    for f in by.get(k, []): add(f, 'named')
    if k.endswith(('.nif', '.dds')):
        for f in files:
            if f.endswith('/' + k): add(f, 'named end')
    elif '/' in k:
        for e in ('.nif', '.dds'):
            for f in files:
                if f.endswith('/' + k + e) or stem(f) == k + e: add(f, 'named, no ending')
rx = []
for x in pats:
    k = stem(x); q = re.escape(k); q = re.sub(r'\\\{[^}]*\\\}', '[^/]*', q); q = re.sub(r'%[\d.\\]*[a-z]', '[^/]*', q)
    if re.sub(r'\[\^/\]\*|\W', '', q) and ('/' in k or '.nif' in k or '.dds' in k): rx.append((re.compile(('(^|.*/)' + q + ('' if q.endswith(('nif', 'dds')) else r'(\.nif|\.dds)?')) + '$'), x))
for f in files:
    for r, x in rx:
        if r.match(stem(f)): add(f, 'made: ' + x); break
while todo:
    f = todo.pop()
    if f.endswith('.nif'):
        for m in re.findall(rb'[\w\\/ .\-\']+\.(?:dds|nif)', files[f].read_bytes(), re.I): k = norm(m.decode(errors='replace')); add(k if k.startswith('textures/') else 'textures/' + k, 'in ' + f); [add(g, 'in ' + f) for g in by.get(stem(k), [])]
        if f.endswith('_1.nif'): add(f[:-6] + '_0.nif', 'weight')
        if f.endswith('_0.nif'): add(f[:-6] + '_1.nif', 'weight')
rest = sorted(set(files) - used); g = collections.defaultdict(lambda: [0, 0, 0])
for f in files: q = g['/'.join(f.split('/')[:3])]; q[0] += 1; q[1] += f not in used; q[2] += files[f].stat().st_size * (f not in used)
print(len(rest), 'unused', sum(files[f].stat().st_size for f in rest) // 2**20, 'MB')
for k, (n, u, b) in sorted(g.items(), key=lambda x: -x[1][2])[:45]: print(f'{k:52s} {u:5d} of {n:5d}  {b / 2**20:7.0f} MB')
(R / 'notes/unused_assets.txt').write_text('\n'.join(str(files[f].relative_to(A)) for f in rest) + '\n')
import json; json.dump(why, open('/tmp/mc/why.json', 'w'))
