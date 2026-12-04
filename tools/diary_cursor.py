"""Dear Diary's cursor, drawn by us on every screen (Noah, Dec 4: "the cursor used in the dear diary mod should be the
cursor for every part of the game including the main menu").

Run on Noah's PC, never in CI: it reads Dear Diary's own cursor file (Interface/cursormenu.swf, its "Animated" cursor)
and writes Data/Interface/CurseOfAlduin/cursor_diary.png - its two pictures side by side, the bronze arrow and the red
gem that pulses over it (58x65 each, straight alpha). The art is Dear Diary's, so the picture is made on his PC from
his copy and never goes in the project. The DLL draws it if the file is there (Hud.cpp, DrawPingCursor), else ours.

    python3 diary_cursor.py <cursormenu.swf> <out.png>
"""
import struct
import sys
import zlib

from PIL import Image


def tags(body, p, end):
    out = []
    while p < end:
        h = struct.unpack('<H', body[p:p + 2])[0]
        p += 2
        code, n = h >> 6, h & 0x3F
        if n == 0x3F:
            n = struct.unpack('<I', body[p:p + 4])[0]
            p += 4
        out.append((code, n, p))
        p += n
        if code == 0:
            break
    return out


def main(src, dst):
    d = open(src, 'rb').read()
    body = zlib.decompress(d[8:]) if d[:3] == b'CWS' else d[8:]
    nb = body[0] >> 3
    start = (5 + 4 * nb + 7) // 8 + 4
    pics = {}
    for code, n, p in tags(body, start, len(body)):
        if code == 36:  # DefineBitsLossless2: premultiplied ARGB
            cid, fmt, w, h = struct.unpack('<HBHH', body[p:p + 7])
            if fmt != 5:
                continue
            raw = zlib.decompress(body[p + 7:p + n])
            im = Image.new('RGBA', (w, h))
            px = im.load()
            for i in range(w * h):
                a, r, g, b = raw[4 * i:4 * i + 4]
                if a:
                    r, g, b = min(255, r * 255 // a), min(255, g * 255 // a), min(255, b * 255 // a)
                px[i % w, i // w] = (r, g, b, a)
            pics[cid] = im
    if len(pics) < 2:
        sys.exit(f'{src}: not the cursor file this reads (found {len(pics)} pictures)')
    base, gem = [pics[k] for k in sorted(pics)[:2]]
    out = Image.new('RGBA', (base.width + gem.width, max(base.height, gem.height)))
    out.paste(base, (0, 0))
    out.paste(gem, (base.width, 0))
    out.save(dst)
    print(f'{dst}: {out.width}x{out.height}')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
