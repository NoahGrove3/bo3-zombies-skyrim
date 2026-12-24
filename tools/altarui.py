"""(Noah, Dec 24, 01:05: the runes "should be in the UI and echo alter UI which I also want to remake to better match my mods theme") a picture of the Echo Altar's menu cut from the altar's own
stone - the look for his Keep, before src/HudTally.inl draws it.      python3 tools/altarui.py  ->  build/altarui/<page>.png"""
import json, pathlib, math, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
ROOT = pathlib.Path(__file__).resolve().parent.parent; UI = ROOT / 'assets/ui'; OUT = ROOT / 'build/altarui'; OUT.mkdir(parents=True, exist_ok=True)
F = {}
def font(n, s):
    if (n, s) not in F: F[n, s] = ImageFont.truetype(str(ROOT / 'assets/fonts' / {'t': 'Cinzel-Bold.ttf', 'h': 'Cinzel-Medium.ttf', 'b': 'Philosopher-Regular.ttf', 'B': 'Philosopher-Bold.ttf'}[n]), s)
    return F[n, s]
SIL, DIM, FAINT = (230, 235, 240), (190, 197, 206), (150, 158, 168); GREEN, BLUE = (92, 240, 128), (96, 170, 255); GOLD = (232, 198, 120)
ROWS = {p['id']: p for p in json.loads((ROOT / 'sheets/perks.json').read_text())['rows']}


class Page:
    def __init__(s, acc, state, open_):
        s.acc = acc; bg = Image.open('/tmp/bgc.png').convert('RGB').crop((0, 60, 1280, 720)).resize((2560, 1440), Image.LANCZOS).filter(ImageFilter.GaussianBlur(5)).point(lambda v: int(v * .55)); s.im = bg.convert('RGBA'); s.im.alpha_composite(Image.open(UI / 'altar_slab.png').convert('RGBA'), (180, 130)); s.light(Image.open(UI / 'altar_slab_glow.png').convert('RGBA'), (180, 130), acc, .46)
        v = Image.new('L', s.im.size, 0); e_ = ImageDraw.Draw(v); e_.rounded_rectangle((250, 170, 2310, 530), 40, fill=165); e_.rounded_rectangle((280, 1165, 2280, 1235), 20, fill=140); v = v.filter(ImageFilter.GaussianBlur(34)); s.im = Image.composite(Image.new('RGBA', s.im.size, (7, 9, 10, 255)), s.im, v)      # (the stone smoothed dark under the small words)
        s.d = ImageDraw.Draw(s.im); s.text(1280, 186, 'THE ECHO ALTAR', 't', 54, SIL, 'c', 8, glow=.35); s.text(1280, 252, state, 'h', 23, acc, 'c', 7)
        s.text(300, 196, 'NECROMANCER', 'h', 26, DIM, 'l', 5); s.text(300, 230, 'Night 14', 'b', 24, FAINT); e = Image.open(UI / 'essence.png').convert('RGBA').crop((0, 0, 192, 192)).resize((86, 86), Image.LANCZOS); s.im.alpha_composite(e, (2182, 178)); s.text(2170, 200, '24,650', 't', 34, SIL, 'r', 2)
        tabs = [('YOUR KIT', 20), ('ARMORY', 21), ('PERKS', 26), ("THU'UM", 22), ('TRIALS', 23), ('WHISPERS', 25)]; w = 306; x0 = 1280 - w * len(tabs) / 2; em = Image.open(UI / 'itememblems.png').convert('RGBA')
        s.line(300, 440, 2260)
        for i, (n, k) in enumerate(tabs):
            cx = x0 + w * (i + .5); on = n == open_; r = 38 if on else 33
            s.disc(cx, 338, r + 10, on)
            q = Image.open(UI / 'perks/trollshide.png').convert('RGBA') if n == 'PERKS' else em.crop(((k % 8) * 256, (k // 8) * 256, (k % 8) * 256 + 256, (k // 8) * 256 + 256)); q = q.resize((2 * r, 2 * r), Image.LANCZOS); g = q.convert('L').convert('RGB'); a = q.getchannel('A'); q = Image.blend(q.convert('RGB'), Image.composite(g, g, a), .15 if on else .85); q.putalpha(a.point(lambda v: int(v * (1 if on else .62)))); s.im.alpha_composite(q, (int(cx - r), 338 - r)); s.d = ImageDraw.Draw(s.im)
            s.text(cx, 398, n, 't' if on else 'h', 23, SIL if on else FAINT, 'c', 3, glow=.5 if on else 0)
            if on: s.gem(cx, 440, 11, 1)
        s.key(x0 - 40, 338, 'Q'); s.key(x0 + w * len(tabs) + 40, 338, 'E')
    def light(s, g, at, col, k):
        a = np.asarray(g.getchannel('A')).astype(np.float32)[..., None] / 255 * k; x, y = at; b = np.asarray(s.im.convert('RGB')).astype(np.float32).copy(); h, w = a.shape[:2]; h, w = min(h, b.shape[0] - y), min(w, b.shape[1] - x); b[y:y + h, x:x + w] += a[:h, :w] * np.array(col, np.float32); s.im = Image.fromarray(np.clip(b, 0, 255).astype(np.uint8)).convert('RGBA'); s.d = ImageDraw.Draw(s.im)
    def glow(s, draw, blur, k, col=None): m = Image.new('L', s.im.size, 0); draw(ImageDraw.Draw(m)); m = m.filter(ImageFilter.GaussianBlur(blur)); g = Image.new('RGBA', s.im.size, (255, 255, 255, 0)); g.putalpha(m); s.light(g, (0, 0), col or s.acc, k)
    def text(s, x, y, t, f, size, col, al='l', sp=0, glow=0):
        ft = font(f, size); w = sum(ft.getlength(c) + sp for c in t) - sp; x = x - w / 2 if al == 'c' else x - w if al == 'r' else x
        def run(d, fill, o=0):
            q = x + o
            if not sp: d.text((q, y + o), t, font=ft, fill=fill); return
            for c in t: d.text((q, y + o), c, font=ft, fill=fill); q += ft.getlength(c) + sp
        if glow: s.glow(lambda d: run(d, 255), 9, glow * 1.6)
        run(s.d, (0, 0, 0), max(1, size // 20)); run(s.d, col); return w
    def wrap(s, x, y, w, t, size, col, al='l', lead=1.22):
        ln = ['']
        for q in t.split(' '): n = (ln[-1] + ' ' + q).strip(); ln = ln[:-1] + [n] if font('b', size).getlength(n) <= w else ln + [q]
        for i, l in enumerate(ln): s.text(x, y + i * size * lead, l, 'b', size, col, al)
        return len(ln)
    def line(s, x0, y, x1): s.d.line((x0, y + 2, x1, y + 2), fill=(70, 74, 80), width=1); s.d.line((x0, y, x1, y), fill=(4, 5, 6), width=3); s.glow(lambda d: d.line((x0, y, x1, y), fill=255, width=2), 2, .5)
    def gem(s, x, y, r, full=1):
        p = [(x, y - r * 1.35), (x + r, y), (x, y + r * 1.35), (x - r, y)]
        if full: s.glow(lambda d: d.polygon(p, fill=255), 7, .9); s.d.polygon(p, fill=tuple(int(c * .85 + 30) for c in s.acc), outline=(230, 240, 235))
        else: s.d.polygon(p, fill=(8, 10, 11), outline=(110, 118, 126))
    def disc(s, x, y, r, on): s.d.ellipse((x - r, y - r, x + r, y + r), fill=(9, 11, 12), outline=(92, 98, 106) if not on else tuple(s.acc), width=2); (s.glow(lambda d: d.ellipse((x - r, y - r, x + r, y + r), outline=255, width=5), 9, .8) if on else None)
    def key(s, x, y, k): s.box(x - 21, y - 21, x + 21, y + 21, 7, (10, 12, 13), (120, 128, 136)); s.text(x, y - 15, k, 'h', 24, DIM, 'c')
    def poly(s, x0, y0, x1, y1, c): return [(x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1 - c), (x1 - c, y1), (x0 + c, y1), (x0, y1 - c), (x0, y0 + c)]
    def box(s, x0, y0, x1, y1, c, fill, line): s.d.polygon(s.poly(x0, y0, x1, y1, c), fill=fill, outline=line)
    def slot(s, x0, y0, x1, y1, on=False, c=22):
        """a field cut into the slab; lit: a raised plate of the same stone, its groove burning"""
        W, H = int(x1 - x0), int(y1 - y0); m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).polygon(s.poly(0, 0, W - 1, H - 1, c), fill=255); t = Image.open(UI / 'menu2_panel.png').convert('RGB').crop((150, 90, 1450, 600)).resize((max(W, 1300), max(H, int(510 * max(W, 1300) / 1300))), Image.LANCZOS).crop((0, 0, W, H)).point(lambda v: int(v * (.66 if on else .30)))
        s.im.paste(t, (int(x0), int(y0)), m); s.d = ImageDraw.Draw(s.im); p = s.poly(x0, y0, x1, y1, c)
        s.d.line(p + [p[0]], fill=(2, 3, 4), width=4); s.d.line([(a + 1, b + 3) for a, b in (p[5], p[4])], fill=(74, 80, 86), width=1)
        if on: q = s.poly(x0 + 7, y0 + 7, x1 - 7, y1 - 7, c - 3); s.glow(lambda d: d.line(q + [q[0]], fill=255, width=3), 5, 1.0); s.d.line(q + [q[0]], fill=tuple(int(v * .8 + 25) for v in s.acc), width=2)
    def pic(s, im, at): s.im.alpha_composite(im, (int(at[0]), int(at[1]))); s.d = ImageDraw.Draw(s.im)
    def foot(s, hints):
        s.line(300, 1170, 2260); x = 300
        for k, t in hints: w = 34 + font('h', 20).getlength(k); s.box(x, 1186, x + w, 1222, 7, (10, 12, 13), (120, 128, 136)); s.text(x + w / 2, 1191, k, 'h', 20, SIL, 'c'); x += w + 14; x += s.text(x, 1191, t, 'b', 24, DIM) + 46
    def save(s, n): s.im.convert('RGB').save(OUT / f'{n}.png'); print(n)


def stone(i, r, dim=1.): q = Image.open(UI / f'perks/{i}.png').convert('RGBA').resize((r, r), Image.LANCZOS); return q if dim == 1 else Image.merge('RGBA', [*[c.point(lambda v: int(v * dim)) for c in q.split()[:3]], q.getchannel('A')])


def perks(acc, state, name):
    p = Page(acc, state, 'PERKS'); own = ['trollshide', 'packleader', 'soulharvest']; ids = ['trollshide', 'stormrunner', 'giltongue', 'quickrevive', 'soulharvest', 'packleader', 'gravefury', 'boneburst']
    p.text(300, 474, 'Crush a rune in your hand and its power is yours, through death.', 'b', 27, DIM); p.text(1786, 474, 'YOUR RUNES', 'h', 21, FAINT, 'r', 4)
    for k in range(5):
        x = 1850 + k * 92; p.disc(x, 490, 39, k < 3); p.pic(stone(own[k], 64), (x - 32, 458)) if k < 3 else p.text(x, 474, '-', 'h', 26, FAINT, 'c')
    for k, i in enumerate(ids):
        r = ROWS[i]; x0, y0 = 300 + (k % 4) * 494, 552 + (k // 4) * 302; on = k == 6; have = i in own; c = tuple(int(r['color'][q:q + 2], 16) for q in (0, 2, 4)); p.slot(x0, y0, x0 + 478, y0 + 288, on)
        if on or have: p.glow(lambda d: d.ellipse((x0 + 32, y0 + 62, x0 + 168, y0 + 208), fill=255), 26, .42 if on else .26, c)
        p.pic(stone(i, 172 if on else 156, 1 if on or have else .8), (x0 + (14 if on else 22), y0 + (46 if on else 54))); p.text(x0 + 204, y0 + 40, r['label'].upper(), 't', 25, SIL, glow=.3 if on else 0); p.wrap(x0 + 204, y0 + 82, 254, r['description'], 23, DIM if not on else SIL)
        if have: p.gem(x0 + 212, y0 + 247, 7, 1); p.text(x0 + 230, y0 + 233, 'YOURS', 'h', 21, acc, sp=3)
        else: p.text(x0 + 204, y0 + 229, '3,000', 't', 27, GOLD)
    p.foot((('ENTER', 'Crush the rune'), ('A  D', 'Choose'), ('ESC', 'Leave the altar'))); p.save(name)


def kit(acc, state, name):
    p = Page(acc, state, 'YOUR KIT'); im = Image.open(UI / 'class_necromancer.jpg').convert('RGB'); W, H = 610, 676; sc = H / im.height; q = im.resize((int(im.width * sc), H), Image.LANCZOS); cx = int(q.width * .55); q = q.crop((cx - W // 2, 0, cx - W // 2 + W, H)); m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).polygon(p.poly(0, 0, W - 1, H - 1, 34), fill=255)
    sh = Image.new('L', (1, H), 0); [sh.putpixel((0, y), int(225 * max(0, (y - H * .62) / (H * .38)))) for y in range(H)]; q = Image.composite(Image.new('RGB', (W, H), (4, 6, 7)), q, sh.resize((W, H))); p.im.paste(q, (300, 474), m); p.d = ImageDraw.Draw(p.im); b = p.poly(300, 474, 910, 1150, 34); p.d.line(b + [b[0]], fill=(3, 4, 5), width=7); b = p.poly(306, 480, 904, 1144, 32); p.glow(lambda d: d.line(b + [b[0]], fill=255, width=2), 3, .7)
    p.text(605, 1046, 'NECROMANCER', 't', 42, SIL, 'c', 5, glow=.3); p.text(605, 1100, '3 summons at once, 10% of your kills rise again', 'b', 24, DIM, 'c')
    em = Image.open(UI / 'itememblems.png').convert('RGBA'); rows = [("Necromancer's Scythe", 'Tier II: Death Mark and Soul Rip. Next: Soul-fed Blade.', 2, '6,000', 1), ('Necromancer Set', '15% less damage, 3 summons at once. Next: 20%, 4 summons.', 2, '6,000', 6), ('Spectral Wolves', 'Tier III: two wolves for 60 seconds.', 3, 'LEGENDARY', 7), ('Dragon Glider', "Bond II, Talon Strike. Next: Alduin's Thrall.", 2, '9,000', 18), ('Change class', 'Your runes for this class are given back at half price.', -1, '10,000', 20)]
    for k, (n, t, tier, cost, e) in enumerate(rows):
        y0 = 474 + k * 137; on = k == 0; p.slot(936, y0, 2260, y0 + 126, on); p.disc(1010, y0 + 63, 42, on); q = em.crop(((e % 8) * 256, (e // 8) * 256, (e % 8) * 256 + 256, (e // 8) * 256 + 256)).resize((72, 72), Image.LANCZOS); p.pic(q, (974, y0 + 27)); w = p.text(1078, y0 + 24, n.upper(), 't', 29, SIL, sp=1, glow=.3 if on else 0)
        for g in range(3 if tier >= 0 else 0): p.gem(1078 + w + 34 + g * 28, y0 + 44, 8, g < tier)
        p.text(1078, y0 + 70, t, 'b', 26, SIL if on else DIM); p.text(2220, y0 + 45, cost, 't', 28, acc if cost == 'LEGENDARY' else GOLD, 'r', 1)
    p.foot((('ENTER', 'Upgrade'), ('W  S', 'Choose'), ('ESC', 'Leave the altar'))); p.save(name)


def trials(acc, state, name):
    p = Page(acc, state, 'TRIALS'); cards = sorted(UI.glob('trial_*.jpg')); pick = [('trial_hold', 'HOLD THE LIGHT', 'Kill the dead inside the ring of runes until its band is full.'), ('trial_rot', 'PURGE THE ROT', 'Destroy the nests of rot round the city. The dead climb out of them.'), ('trial_totems', 'SHOOT THE TOTEMS', 'Six dragon skulls on the roofs and walls. Hit each one from afar.'), ('trial_ravens', 'SPIRIT RAVENS', 'Eight spectral ravens circle the city. Bring them down.')]; names = [c.stem for c in cards]; print(names)
    p.text(1280, 472, 'Four trials, one after another, at night. Then the Dragon Priest comes.', 'b', 27, DIM, 'c')
    for k, (f, n, t) in enumerate(pick):
        c = UI / f'{f}.jpg'; c = c if c.exists() else next((x for x in cards if f.split('_')[1][:4] in x.stem), cards[k]); x0, y0 = 300 + k * 494, 526; on = k == 1; p.slot(x0, y0, x0 + 478, y0 + 474, on, 28); im = Image.open(c).convert('RGB'); W, H = 454, 256; q = im.resize((W, int(W * im.height / im.width)), Image.LANCZOS).crop((0, 0, W, min(H, int(W * im.height / im.width)))); H = q.height; m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).polygon([(20, 0), (W - 20, 0), (W, 20), (W, H), (0, H), (0, 20)], fill=255); q = q if k <= 1 else Image.blend(q, Image.new('RGB', q.size, (6, 8, 9)), .55); p.im.paste(q, (x0 + 12, y0 + 12), m); p.d = ImageDraw.Draw(p.im)
        p.gem(x0 + 239, y0 + 12 + H, 26, k == 0); p.text(x0 + 239, y0 + H - 3, ('I', 'II', 'III', 'IV')[k], 't', 21, (10, 20, 14) if k == 0 else SIL, 'c'); p.text(x0 + 239, y0 + H + 54, n, 't', 27, SIL if k <= 1 else FAINT, 'c', 1, glow=.3 if on else 0); p.wrap(x0 + 239, y0 + H + 96, 410, t, 24, DIM if k <= 1 else FAINT, 'c'); p.text(x0 + 239, y0 + 430, ('DONE', 'NEXT, TONIGHT', 'LOCKED', 'LOCKED')[k], 'h', 20, acc if k <= 1 else FAINT, 'c', 4)
    p.slot(300, 1016, 2260, 1150); p.text(1280, 1040, 'THE DRAGON PRIEST: KROSIS', 't', 34, SIL, 'c', 4); p.text(1280, 1094, 'He wakes when the fourth trial is won. Slay him, then lay a hand on the altar to free Whiterun.', 'b', 26, DIM, 'c')
    p.foot((('ENTER', 'Begin the trial'), ('A  D', 'Choose'), ('ESC', 'Leave the altar'))); p.save(name)


if __name__ == '__main__': perks(GREEN, 'WHITERUN  ·  CURSED', 'perks'); kit(GREEN, 'WHITERUN  ·  CURSED', 'kit'); trials(GREEN, 'WHITERUN  ·  CURSED', 'trials'); perks(BLUE, 'RIVERWOOD  ·  FREED', 'perks_freed')
