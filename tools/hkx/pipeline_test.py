"""(Nov 28 night) the first in-game test of our animation writer (tools/hkx/write.py): the bow's first-person jumps (minemiz's
archery, already in the game) decoded and written again by us, 1.6x slower, as an Open Animation Replacer folder of our own just
above theirs. In game: draw a bow in first person and jump - a slow, smooth jump means the game reads our files; a stiff or
broken pose means it doesn't. Another author's animation, so built on this machine into build/ and never committed.

    python3 tools/hkx/pipeline_test.py   -> build/animtest/Data/Meshes/actors/character/_1stperson/animations/OpenAnimationReplacer/CurseOfAlduin/PipelineTest
"""
import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from packfile import Packfile
from spline import decode
from write import write_hkx
ROOT = pathlib.Path(__file__).resolve().parents[2]
SRC = ROOT / 'assets/fx/Meshes/actors/character/_1stperson/animations/OpenAnimationReplacer/mzbw/J'
OUT = ROOT / 'build/animtest/Data/Meshes/actors/character/_1stperson/animations/OpenAnimationReplacer/CurseOfAlduin/PipelineTest'
OUT.mkdir(parents=True, exist_ok=True)
cfg = json.loads((SRC / 'config.json').read_text())
(OUT.parent / 'config.json').write_text(json.dumps({'name': 'The Curse of Alduin', 'author': 'The Curse of Alduin', 'description': 'Our own animations'}, indent=4))
cfg.update(name='Pipeline test: the bow jump 1.6x slower', priority=cfg['priority'] + 1)
(OUT / 'config.json').write_text(json.dumps(cfg, indent=4))
for f in sorted(SRC.glob('*.hkx')):
    pf = Packfile(f.read_bytes())
    a = decode(pf, pf.obj_of('hkaSplineCompressedAnimation')[0])
    n = write_hkx(OUT / f.name, [t[:3] for t in a['tracks']], a['duration'] * 1.6)
    print(f.name, a['frames'], 'frames', round(a['duration'] * 1.6, 2), 's', n, 'bytes')
