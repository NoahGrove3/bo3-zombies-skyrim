"""(Noah, Nov 29 night: "only the legendary weapons to have an animated look the other rarity weapons should just be the model. The
models need to be 4k hyper realistic textures so they look like real Skyrim weapons") the Tablet's own models finished as Skyrim's
own weapons are: their metal reflecting through Skyrim's environment-map shader (its steel cubemap, from the game itself - nothing of
it shipped), masked by each metal's own shine (the 4K normal map's specular: polished high places reflect, grime and rust don't) and
tinted by the metal's own colour (bronze reflects warm, steel cold); and on the Rare and Epic ones their built-in effect cards and
sleeves taken off - only the Legendary keep anything that moves.

    python3 tools/tabletfinish.py [names...]   (after tools/tabletweapons.py / tabletweapons2.py built the models)"""
import json, pathlib, subprocess, sys
import numpy as np
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
MESH = ROOT / 'assets' / 'fx' / 'Meshes' / 'CurseOfAlduin' / 'tablet'
TEX = ROOT / 'assets' / 'fx' / 'Textures' / 'CurseOfAlduin' / 'tablet'
TOOLS = pathlib.Path('/home/claude/tools')
CUBE = 'cubemaps\\ore_steel_e.dds'   # (Skyrim's own steel reflection - in every game's Skyrim - Textures)
RARITY = {w['id']: w.get('rarity', 'rare') for w in json.loads((ROOT / 'sheets' / 'tablet.json').read_text())['rows']}

# the built-in effects that come off the Rare and Epic models (a lantern's candle and a fuse's spark are the thing itself, and stay)
STRIP = {'gravebell': ['GraveDust'], 'eclipse': ['SunGlow', 'SunCore', 'MoonGlint', 'SunEdge'], 'lanternwick': ['LanternHalo'],
         'bound': ['Heat'], 'spriggan': ['Heart']}
# each model's metals: (its colour map's name, its normal map (whose alpha is its shine), reflection strength)
METAL = {
    'gravebell': [('w_gravebell_bronze', 'w_gravebell_bronze', 0.55), ('w_gravebell_iron', 'w_gravebell_iron', 0.3), ('w_gravebell_knot', 'w_gravebell_knot', 0.35)],
    'lanternwick': [('w_lanternwick_iron', 'w_lanternwick_iron', 0.3)],
    'eclipse': [('w_eclipse_blade', 'w_eclipse_base', 0.55), ('w_eclipse_gold', 'w_eclipse_gold', 0.55), ('w_eclipse_dark', 'w_eclipse_dark', 0.4)],
    'fushammer': [('w_fushammer_iron', 'w_fushammer_iron', 0.3)],
    'soulrender': [('w_soulrender_ebony', 'w_soulrender_ebony', 0.4)],
    'bound': [('w_bound_ebony', 'w_bound_ebony', 0.4)],
    'chaurus': [('w_chaurus_blade', 'w_chaurus_blade', 0.45)],
    'wardshield': [('w_wardshield_steel', 'w_wardshield_steel', 0.4), ('w_wardshield_brass', 'w_wardshield_brass', 0.5)],
}


def mask(diffuse, normal):
    """the reflection mask: the shine (the normal map's alpha) times the metal's own colour, brightened - 2K is enough for it"""
    out = TEX / f'{diffuse}_m.dds'
    n = Image.open(TEX / f'{normal}_n.dds').convert('RGBA').resize((2048, 2048), Image.BOX)
    d = Image.open(TEX / f'{diffuse}_d.dds').convert('RGB').resize((2048, 2048), Image.BOX)
    sh = np.asarray(n, np.float32)[..., 3:4] / 255.0
    col = np.asarray(d, np.float32) / 255.0
    tint = col / np.maximum(col.mean(-1, keepdims=True), 0.05)   # (its hue, not its darkness: dark steel still reflects)
    m = np.clip(sh * 1.6, 0, 1) * np.clip(0.55 + 0.45 * tint, 0, 1.4) * 255
    tmp = TEX / f'{diffuse}_m.png'
    Image.fromarray(np.clip(m, 0, 255).astype(np.uint8)).save(tmp)
    subprocess.run(['convert', str(tmp), '-define', 'dds:compression=dxt1', '-define', 'dds:mipmaps=11', str(out)], check=True)
    tmp.unlink()
    return f'CurseOfAlduin\\tablet\\{diffuse}_m.dds'


def finish(name):
    nif = MESH / f'{name}.nif'
    if RARITY.get(name) != 'legendary' and STRIP.get(name):
        r = subprocess.run([str(TOOLS / 'nifdrop'), str(nif), str(nif)] + STRIP[name], capture_output=True, text=True, check=True)
        print(name, r.stdout.strip())
    for d, n, k in METAL.get(name, []):
        if not (TEX / f'{d}_d.dds').exists() or not (TEX / f'{n}_n.dds').exists(): print(name, 'no', d); continue
        m = mask(d, n)
        r = subprocess.run([str(TOOLS / 'envnif'), str(nif), str(nif), f'{d}_d', CUBE, m, str(k)], capture_output=True, text=True)
        print(name, d, r.stdout.strip() or r.stderr.strip())


if __name__ == '__main__':
    for n in (sys.argv[1:] or sorted(set(STRIP) | set(METAL))):
        finish(n)
