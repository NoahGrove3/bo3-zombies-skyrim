"""(Noah, Dec 18, 18:42: "make a emblem ... really high quality for all of the debuff effects in the game") his 13 ElevenLabs rune-coins (+ Dec 20: Golden Fire, his pick "Fire coin, made gold" - goldfire.png, the fire coin turned gold)
(references/emblems/<debuff>.png, from notes/debuff_emblem_prompts.md) cut out on their round rim, 256 px each, into one atlas in the
game's debuff order (src/CurseOfAlduin.h Gun::DebuffKind): assets/ui/debuffs.png, 4 x 4 cells.

    python3 tools/emblems.py
"""
import pathlib
import numpy as np
from PIL import Image, ImageFilter

ROOT = pathlib.Path(__file__).resolve().parent.parent
ORDER = ['fire', 'frost', 'shock', 'poison', 'weak', 'drain', 'acid', 'shadowflame', 'bleed', 'paralysis', 'frenzy', 'mark', 'frozen', 'goldfire']
CELL = 256


def cut(path):
    im = Image.open(path).convert('RGB')
    a = np.asarray(im).astype(np.float32)
    bg = np.median(np.concatenate([a[:8].reshape(-1, 3), a[-8:].reshape(-1, 3)]), 0)
    m = np.abs(a - bg).sum(-1) > 40
    ys, xs = np.nonzero(m)
    cx, cy = (np.percentile(xs, 1) + np.percentile(xs, 99)) / 2, (np.percentile(ys, 1) + np.percentile(ys, 99)) / 2
    r = max(np.percentile(xs, 99.5) - np.percentile(xs, 0.5), np.percentile(ys, 99.5) - np.percentile(ys, 0.5)) / 2 + 2
    box = (int(cx - r), int(cy - r), int(cx + r), int(cy + r))
    sq = im.crop(box).resize((CELL * 4, CELL * 4), Image.LANCZOS)
    yy, xx = np.mgrid[0:CELL * 4, 0:CELL * 4] + 0.5
    d = np.hypot(xx - CELL * 2, yy - CELL * 2)
    alpha = np.clip((CELL * 2 - 2 - d) / 4.0, 0, 1) * 255   # (a soft 1-px edge at the final size)
    out = sq.convert('RGBA'); out.putalpha(Image.fromarray(alpha.astype(np.uint8)))
    out = out.resize((CELL, CELL), Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.2, 60, 2))
    return out


def main():
    atlas = Image.new('RGBA', (CELL * 4, CELL * 4), (0, 0, 0, 0))
    for i, n in enumerate(ORDER):
        atlas.paste(cut(ROOT / 'references' / 'emblems' / f'{n}.png'), ((i % 4) * CELL, (i // 4) * CELL))
    out = ROOT / 'assets' / 'ui' / 'debuffs.png'
    atlas.save(out)
    print('wrote', out)


if __name__ == '__main__':
    main()
