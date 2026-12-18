"""(Noah, Dec 18, "Make sure ALL of the weapon models get a polish" - his picks: Smeared sides, Sharper textures, Edges and points) the
texture half: every weapon's own colour and normal sheets sharpened once (tools/sharpentex.py), each sheet only once - a list of those
done kept in build/polish_sharpened.txt so a rebuild's fresh sheet is sharpened and an old one never twice.
    python3 tools/polishall.py [key ...]"""
import pathlib, subprocess, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import weaponvfx as WV, sharpentex as ST
DONE = ROOT / 'build' / 'polish_sharpened.txt'


def stems(key):
    obj = WV.WORK / f'{key}_pol.obj'
    subprocess.run([str(WV.TOOLS / 'nifobj'), str(WV.MESH / WV.WEAP[key][0]), str(obj)], check=True, capture_output=True)
    out = set()
    for ln in open(obj):
        if ln.startswith('usemtl '):
            t = ln.split(' ', 1)[1].strip().replace('\\', '/')
            if t.lower().startswith('textures/'): t = t[9:]
            if t.lower().startswith('curseofalduin/') and t.endswith('_d.dds'): out.add(t[len('CurseOfAlduin/'):-6])
    obj.unlink()
    return sorted(out)


if __name__ == '__main__':
    done = {l.split('\t')[0]: l.split('\t')[1].strip() for l in DONE.read_text().splitlines()} if DONE.exists() else {}
    for k in (sys.argv[1:] or list(WV.WEAP)):
        for s in stems(k):
            d = ST.TEX / f'{s}_d.dds'
            stamp = str(int(d.stat().st_mtime)) if d.exists() else ''
            if done.get(s) == stamp: continue
            ST.sharpen(s)
            done[s] = str(int(d.stat().st_mtime)) if d.exists() else ''
            DONE.write_text(''.join(f'{a}\t{b}\n' for a, b in done.items()))
