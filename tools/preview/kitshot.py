"""Stills of the from-scratch weapons without writing them into the game (no modelconv here): the kit's own build function run
with its last step - finish(), the NIF - swapped for a render (tools/preview/wrender.py).

    python3 tools/preview/kitshot.py <module>:<function> <out.png> [turn] [tilt]
e.g. python3 tools/preview/kitshot.py priestweapons:zahkriisos build/refmodels/zahk.png
"""
import importlib, pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE))
import wrender
import gauntlet as g

SCRATCH = HERE.parent.parent / 'build' / 'refmodels'


def shoot(spec, out, turn=25.0, tilt=-38.0, size=1100, **kw):
    modname, fn = spec.split(':')
    mod = importlib.import_module(modname)
    work = SCRATCH / 'work' / modname
    work.mkdir(parents=True, exist_ok=True)
    g.TEXDIR = work / 'dds'; g.WORK = work
    if hasattr(mod, 'WORK'): mod.WORK = work
    got = {}

    def fake_finish(M, name, mats, fx_lines=None, prn='', root=None, **kw):
        got.update(M=M, name=name, mats=mats)
        return None
    for m in list(sys.modules.values()):
        if getattr(m, 'finish', None) is not None and getattr(m, '__file__', '') and 'tools' in str(getattr(m, '__file__', '')):
            try: m.finish = fake_finish
            except Exception: pass
    getattr(mod, fn)()
    wrender.render(got['M'], got['mats'], work, out, size=size, turn=turn, tilt=tilt, **kw)
    return got


if __name__ == '__main__':
    a = sys.argv[1:]
    pathlib.Path(a[1]).parent.mkdir(parents=True, exist_ok=True)
    shoot(a[0], a[1], *(float(x) for x in a[2:4]))
    print(a[1])
