"""The 20 perks' rune stones, cut from their pictures (references/perkrunes, ElevenLabs, Dec 24) -> <out>/<perk>.png, 256 px, the stone on clear.
    python3 tools/perkicons.py [out dir = assets/ui/perks] [sheet.png]"""
import sys, json, pathlib
import numpy as np, cv2
ROOT = pathlib.Path(__file__).resolve().parent.parent; SRC = ROOT / 'references/perkrunes'
SETS = {'general': ('trollshide', 'stormrunner', 'giltongue', 'quickrevive'), 'alchemist': ('longcoat', 'volatile', 'plaguebearer', 'bloodletter'), 'destruction': ('twincast', 'overflow', 'emberecho', 'manafont'),
        'summoner': ('soulharvest', 'packleader', 'gravefury', 'boneburst'), 'doomcaller': ('dread', 'bladesong', 'darkecho', 'longbreath')}


def cut(im):
    """each stone's own outline: grabcut from the plain backdrop, the shadow under it left out"""
    m = np.full(im.shape[:2], cv2.GC_BGD, np.uint8); g = im.max(2).astype(int); d = np.abs(im.astype(int) - np.median(im.reshape(-1, 3), 0)).max(2); m[d > 26] = cv2.GC_PR_FGD; m[g < 62] = cv2.GC_FGD
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((3, 3))); b, f = np.zeros((1, 65)), np.zeros((1, 65)); cv2.grabCut(im, m, None, b, f, 5, cv2.GC_INIT_WITH_MASK); a = np.isin(m, (1, 3)).astype(np.uint8); a = cv2.morphologyEx(a, cv2.MORPH_OPEN, np.ones((7, 7)))
    c = sorted(cv2.findContours(a, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=cv2.contourArea)[-4:]; c.sort(key=lambda q: (cv2.boundingRect(q)[1] > im.shape[0] * .4, cv2.boundingRect(q)[0])); return c


def main(out, sheet=None):
    out.mkdir(parents=True, exist_ok=True); lab = {p['id']: p for p in json.loads((ROOT / 'sheets/perks.json').read_text())['rows']}; ic = {}
    for s, ids in SETS.items():
        im = cv2.imread(str(SRC / f'{s}.png'))
        for i, c in zip(ids, cut(im)):
            a = np.zeros(im.shape[:2], np.uint8); cv2.drawContours(a, [c], -1, 255, -1); k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (61, 61)); a = cv2.copyMakeBorder(a, 70, 70, 70, 70, cv2.BORDER_CONSTANT); a = cv2.morphologyEx(a, cv2.MORPH_CLOSE, k)[70:-70, 70:-70]; a = cv2.erode(((cv2.GaussianBlur(a, (0, 0), 1.5) > 127) * 255).astype(np.uint8), np.ones((3, 3)));   # (its lit upper edge had been taken for the backdrop)
            x, y, w, h = cv2.boundingRect(a); q = max(w, h) + 6; cx, cy = x + w / 2, y + h / 2; M = np.float32([[512 / q, 0, 256 - cx * 512 / q], [0, 512 / q, 256 - cy * 512 / q]])
            A = cv2.GaussianBlur(cv2.warpAffine(a, M, (512, 512), flags=cv2.INTER_CUBIC), (0, 0), 1.6); C = cv2.warpAffine(im, M, (512, 512), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); C = np.clip(C.astype(np.float32) * 1.18, 0, 255).astype(np.uint8)
            ic[i] = cv2.resize(np.dstack([C, A]), (256, 256), interpolation=cv2.INTER_AREA); cv2.imwrite(str(out / f'{i}.png'), ic[i])
    print(len(ic), 'icons ->', out)
    if sheet:
        from PIL import Image, ImageDraw, ImageFont
        S = Image.new('RGB', (1920, 1390), (17, 19, 23)); d = ImageDraw.Draw(S); F = lambda n, k: ImageFont.truetype(str(next((ROOT / 'assets/fonts').glob(n))), k)
        f0, f1, f2 = F('Philosopher*old*', 34), F('Philosopher*old*', 26), F('Philosopher*egular*', 19)
        for r, (s, ids) in enumerate(SETS.items()):
            y = 20 + r * 272; d.text((30, y + 88), {'general': 'Every class', 'alchemist': 'Alchemist', 'destruction': 'Battle-mage', 'summoner': 'Necromancer', 'doomcaller': 'Doomcaller'}[s], font=f0, fill=(210, 214, 222))
            for k, i in enumerate(ids):
                x = 260 + k * 415; q = Image.fromarray(cv2.cvtColor(ic[i], cv2.COLOR_BGRA2RGBA)).resize((170, 170), Image.LANCZOS); S.paste(q, (x, y), q); sm = q.resize((44, 44), Image.LANCZOS); S.paste(sm, (x + 185, y + 63), sm); d.text((x, y + 176), lab[i]['label'], font=f1, fill=(235, 236, 240)); t, ln = lab[i]['description'].split(' '), ['']
                for w in t: ln = ln + [w] if d.textlength(ln[-1] + ' ' + w, font=f2) > 385 else ln[:-1] + [(ln[-1] + ' ' + w).strip()]
                for n, l in enumerate(ln[:3]): d.text((x, y + 206 + n * 20), l, font=f2, fill=(160, 166, 178))
        S.save(sheet)


if __name__ == '__main__': main(pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'assets/ui/perks', sys.argv[2] if len(sys.argv) > 2 else None)
