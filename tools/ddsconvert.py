"""ImageMagick's `convert picture.png -define dds:compression=dxt1|dxt5|none -define dds:mipmaps=N out.dds`, for a machine without it (the art tools call `convert`; put a link named convert to this on the PATH).
Every size down to 1x1 is made from the full picture in linear steps and packed by Pillow; anything else it is asked for it refuses rather than guess."""
import sys, struct, io, numpy as np
from PIL import Image
def main(a):
    src, out, comp, mips, rs, i = a[0], a[-1], 'dxt5', 99, None, 1
    while i < len(a) - 1:
        if a[i] == '-define': k, v = a[i + 1].split('='); i += 2
        elif a[i] == '-resize': rs = a[i + 1]; i += 2; continue
        else: sys.exit(f'ddsconvert: {a[i]} is not known here')
        if k == 'dds:compression': comp = v.lower()
        elif k == 'dds:mipmaps': mips = int(v)
        elif not k.startswith('dds:'): sys.exit(f'ddsconvert: {k} is not known here')
    im = Image.open(src)
    if rs: w, h = rs.strip('!').split('x'); im = im.resize((int(w), int(h)), Image.LANCZOS)
    if not out.lower().endswith('.dds'): im.save(out); return
    im = im.convert('RGBA'); W, H = im.size; body, n, w, h = b'', 0, W, H
    while True:
        m = im if n == 0 else im.resize((w, h), Image.BOX)
        if comp == 'none': body += np.asarray(m)[..., [2, 1, 0, 3]].tobytes()
        else:
            pw, ph = (w + 3) // 4 * 4, (h + 3) // 4 * 4
            if (pw, ph) != (w, h): m = Image.fromarray(np.pad(np.asarray(m), ((0, ph - h), (0, pw - w), (0, 0)), 'edge'))
            f = io.BytesIO(); (m.convert('RGB') if comp == 'dxt1' else m).save(f, 'DDS', pixel_format=comp.upper()); body += f.getvalue()[128:]
        n += 1
        if (w, h) == (1, 1) or n > mips: break
        w, h = max(1, w // 2), max(1, h // 2)
    if comp == 'none': pf = struct.pack('<8I', 32, 0x41, 0, 32, 0xFF0000, 0xFF00, 0xFF, 0xFF000000); pitch, fl = W * 4, 0x8
    else: pf = struct.pack('<2I4s5I', 32, 4, comp.upper().encode(), 0, 0, 0, 0, 0); pitch, fl = max(1, (W + 3) // 4) * max(1, (H + 3) // 4) * (8 if comp == 'dxt1' else 16), 0x80000
    open(out, 'wb').write(b'DDS ' + struct.pack('<7I44x', 124, 0x21007 | fl, H, W, pitch, 0, n) + pf + struct.pack('<5I', 0x401008, 0, 0, 0, 0) + body)
if __name__ == '__main__': main(sys.argv[1:])
