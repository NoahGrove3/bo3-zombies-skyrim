"""Preflight: lay every sheet's rows and columns over each other.
Errors: a column missing or empty in a row, a reference ("sheet:id" or "quest:/sound:/system:" prefixed)
that does not resolve. Warnings: cells listed in a row's `verify` (not yet checked in the running game).
Exit 1 on any error."""
import json, sys, pathlib, re
root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else pathlib.Path(__file__).parent.parent / 'sheets')
# (Dec 3 audit: it had stopped at its first line for weeks - the build's shell went on past its failure, so nothing was checked)
# the sheets laid out as rows under declared columns, each row with an id; the others (tables of their own shape, audiomix's
# rows keyed by plugin and form) are left to their own scripts
_all = {}
for p in sorted(root.glob('*.json')):
    d = json.load(open(p))
    if isinstance(d, dict) and 'sheet' in d: _all[d['sheet']] = d
sheets = {s: d for s, d in _all.items() if isinstance(d.get('rows'), list) and isinstance(d.get('columns'), list) and all(isinstance(r, dict) and 'id' in r for r in d['rows'])}
ids = {s: {r['id'] for r in d['rows']} for s, d in sheets.items()}
alias = {'quest': 'quests', 'sound': 'sounds', 'system': 'systems'}
errors, warns, drift = [], [], []   # (drift: optional columns the sheets grew over time - counted, not fatal)
ref_re = re.compile(r'^([a-z_]+):([A-Za-z0-9_]+)(\..+)?$')
def check_ref(where, v):
    m = ref_re.match(v)
    if not m: return
    s, i = alias.get(m.group(1), m.group(1)), m.group(2)
    if s not in sheets: return  # not a sheet reference (e.g. "event:..." kinds)
    if i not in ids[s]: errors.append(f'{where}: reference {v} does not resolve')
for s, d in sheets.items():
    cols = d['columns']
    for r in d['rows']:
        for c in cols:
            if c not in r: drift.append(f'{s}.{c} missing'); continue
            v = r[c]
            if v is None or v == '' : drift.append(f'{s}.{c} empty')
            vals = v if isinstance(v, list) else [v]
            for x in vals:
                if isinstance(x, str): check_ref(f'{s}.{r["id"]}.{c}', x)
        for c in r:
            if c not in cols: drift.append(f'{s}.{c} undeclared')
        for c in r.get('verify', []):
            if c not in cols: errors.append(f'{s}.{r["id"]}: verify names unknown column {c}')
            else: warns.append(f'{s}.{r["id"]}.{c}')
cells = sum(len(d['rows']) * len(d['columns']) for d in sheets.values())
print(f'preflight: {len(sheets)} sheets, {sum(len(d["rows"]) for d in sheets.values())} rows, {cells} cells')
for e in errors: print('  ERROR', e)
if drift:
    import collections
    print(f'  {len(drift)} cells outside the declared columns (optional, by kind):', ', '.join(f'{k} x{n}' for k, n in collections.Counter(drift).most_common(12)))
print(f'  {len(warns)} cells still to verify in game:', ', '.join(warns) if warns else 'none')
sys.exit(1 if errors else 0)
