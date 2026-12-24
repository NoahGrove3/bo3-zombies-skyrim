import sys,struct,pathlib
from PIL import Image
n=sys.argv[1]; U=pathlib.Path('/home/claude/bo3-zombies-skyrim/assets/ui'); p=pathlib.Path('/tmp/bgc.png') if n=='@bg' else U/n
if not p.exists(): sys.exit()
i=Image.open(p).convert('RGBA'); sys.stdout.buffer.write(struct.pack('<ii',*i.size)+i.tobytes())
