"""(tools/movefx.py) each 3D move effect beside the workshop's preview of it, at the same moments from the same camera: the top row the
preview (its own shaders and bloom), the row under it ours as the game's effect shader draws it, grown and faded as src/ClassMoves.inl
grows it (MV_SEQ here is the same pieces, sizes and times as MoveFx there - keep the two together).

    python3 tools/movefx_check.py [impact|pillar|nova] [element...]   ->  build/movefx/check_<move>_<element>.png"""
import base64, io, json, pathlib, sys
from PIL import Image, ImageDraw

ROOT = pathlib.Path(__file__).resolve().parent.parent
WS = ROOT / 'docs' / 'workshop' / 'v2'
WORK = ROOT / 'build' / 'movefx'
THREE = pathlib.Path('/tmp/three_r128/build/three.min.js')

# (the pieces of each move as ClassMoves.inl MoveFx sets them: model, where (game units over the spot), s0 -> s1 over `grow` s, held,
# its light dying from `fade` to `life`)
MV_SEQ = {
    'impact': dict(role='impact', opt='core', size=1, eye=[0, 95, 330], look=[0, 38, 0], fov=50, times=[.06, .16, .32, .6],
                   pieces=[dict(model='mv_core_{el}', at=[0, 0, 80], s0=.45, s1=1.0, grow=.12, life=.7, fade=.16),
                           dict(model='mv_sparks_{el}', at=[0, 0, 80], s0=.4, s1=4.5, grow=.5, life=.75, fade=.22),
                           dict(model='mv_puff_{el}', at=[0, 0, 80], s0=.6, s1=1.4, grow=1.0, life=1.5, fade=.6, delay=.08)]),
    'pillar': dict(role='above', opt='pillar', size=1, eye=[0, 330, 1250], look=[0, 260, 0], fov=55, times=[.25, .7, 1.4, 2.1],
                   pieces=[dict(model='mv_pillar_{el}', at=[0, 0, 0], s0=.55, s1=1.0, grow=.3, life=2.4, fade=1.6)]),
    'nova': dict(role='burst', opt='nova', size=.8, eye=[0, 230, 640], look=[0, 20, 0], fov=55, times=[.08, .25, .5, .85],
                 pieces=[dict(model='mv_nova_{el}', at=[0, 0, 0], s0=.3, s1=4.0, grow=.9, life=1.1, fade=.45),
                         dict(model='mv_core_{el}', at=[0, 0, 60], s0=.6, s1=1.3, grow=.2, life=.4, fade=.1)]),
}
EL_PREVIEW = {'fire': 'fire', 'frost': 'frost', 'shock': 'shock', 'holy': 'holy', 'arcane': 'arcane', 'shadowfire': 'shadowfire', 'spirit': 'spirit'}


def main():
    from playwright.sync_api import sync_playwright
    moves = [a for a in sys.argv[1:] if a in MV_SEQ] or list(MV_SEQ)
    els = [a for a in sys.argv[1:] if a in EL_PREVIEW] or ['fire', 'frost', 'shock', 'holy', 'arcane']
    models = json.loads((WORK / 'models.json').read_text())
    page = WORK / 'check.html'
    page.write_text('<!doctype html><meta charset=utf8><body><script>window.MV_TEX = "file://' + str(WORK) + '/"; window.MV_MODELS = ' + json.dumps(models) + ';</script>' + ''.join(
        f'<script src="file://{p}"></script>' for p in [THREE, WS / 'viewer.js', WS / 'vfx.js', ROOT / 'tools' / 'fxbake' / 'movecheck.js']))
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--allow-file-access-from-files'])
        pg = b.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(page.as_uri()); pg.wait_for_function('window.checkReady === true', timeout=60000)
        print('textures', pg.evaluate('preloadTex()'))
        for mv in moves:
            for el in els:
                q = MV_SEQ[mv]
                job = dict(el=EL_PREVIEW[el], role=q['role'], opt=q['opt'], size=q['size'], w=480, h=360, eye=q['eye'], look=q['look'], fov=q['fov'], times=q['times'],
                           pieces=[dict(p, model=p['model'].format(el=el)) for p in q['pieces']])
                frames = pg.evaluate('j => checkFrames(j)', job)
                if errs: raise SystemExit(errs[:3])
                ims = [Image.open(io.BytesIO(base64.b64decode(d.split(',', 1)[1]))).convert('RGB') for d in frames]
                n = len(q['times']); sheet = Image.new('RGB', (480 * n, 360 * 2 + 20), (20, 20, 20))
                for i in range(n):
                    sheet.paste(ims[2 * i], (480 * i, 0)); sheet.paste(ims[2 * i + 1], (480 * i, 380))
                d = ImageDraw.Draw(sheet)
                for i, t in enumerate(q['times']): d.text((480 * i + 6, 362), f'{mv} {el}  t={t}s   (top: preview, bottom: ours)', fill=(220, 220, 220))
                out = WORK / f'check_{mv}_{el}.png'; sheet.save(out); print(out)
        b.close()


if __name__ == '__main__':
    main()
