"""(Noah, Dec 12, 19:26: the Carian Wand's Legendary - his pick "Arcane ray": held, a thin, steady blue ray from the wand tip that burns
through a line of zombies) the ray's pieces, 256 units along +Y, laid end to end from the wand's tip by src/WonderProps.inl ArcaneRayLay
(head fading in from nothing at the tip, plain middles, the far end fading out, a lone short one). Thin - a hard bright core no thicker
than a finger, a cold sheath round it and fine motes streaming along it - from Skyrim's own effect textures: Effects\\CloudTileLight.dds
in Skyrim's frost-enchantment gradient (the core), Effects\\MagicCausticTile.dds in its shock-enchantment gradient (the sheath, rippling
violet-blue - arcane, not lightning: no bolts), Effects\\fxsparkfieldparticles02wht.dds (the motes). Each flows away from the wand.

    python3 tools/arcaneray.py"""
import math, pathlib, subprocess
ROOT = pathlib.Path(__file__).resolve().parent.parent
MESH = ROOT / 'assets' / 'fx' / 'Meshes' / 'CurseOfAlduin' / 'fx'
WORK = ROOT / 'build' / 'arcaneray'
LEN = 256.0
# name, texture, gradient, radius, colour, brightness, scroll
TUBES = (('RayCore', 'Effects\\CloudTileLight.dds', 'Effects\\Gradients\\GradFrostEnch.dds', 1.4, '1,1,1,1', 3.2, 0.5),
         ('RaySheath', 'Effects\\MagicCausticTile.dds', 'Effects\\Gradients\\GradShockEnch.dds', 4.2, '1,1,1,0.55', 1.3, 0.9),
         ('RayMotes', 'Effects\\fxsparkfieldparticles02wht.dds', None, 6.0, '0.6,0.75,1,0.6', 1.4, 1.8))


def write(out, fade_in, fade_out):
    L = [f'out {out}']
    sides, rows = 10, 7
    for name, tex, grad, r, col, sc, vs in TUBES:
        L.append(f'shape {name} tex={tex}' + (f' palette={grad}' if grad else '') + f' color={col} scale={sc} blend=add vscroll={vs}')
        for j in range(rows):
            t = j / (rows - 1)
            y = LEN * t
            a = (min(1.0, y / 30.0) if fade_in else 1.0) * (min(1.0, (1.0 - t) / 0.15) if fade_out else 1.0)
            rr = r * (0.4 + 0.6 * min(1.0, y / 40.0)) if fade_in else r
            for i in range(sides + 1):
                th = 2 * math.pi * i / sides
                L.append(f'v {rr * math.cos(th):.3f} {y:.3f} {rr * math.sin(th):.3f} {i / sides:.4f} {2.0 * y / LEN:.4f} 1 1 1 {a:.3f}')
        for j in range(rows - 1):
            for i in range(sides):
                a0 = j * (sides + 1) + i
                b0 = a0 + sides + 1
                L += [f't {a0} {a0 + 1} {b0 + 1}', f't {a0} {b0 + 1} {b0}']
    # (Noah, Dec 23: "doesn't shoot anything when holding down the attack" - it did, but the ray was a hair of white, lost against a bright sky) two threads of
    # it winding round the core, one turn every 85 units, and a deep-blue body behind it all that shows on any background
    for name, tex, r, ph, col, sc, blend, vs in (('RayBack', 'CurseOfAlduin\\fx\\doom_smoke.dds', None, 0, '0.06,0.16,0.80,0.85', 1.0, 'alpha', 1.1),
                                                 ('RayWindA', 'CurseOfAlduin\\fx\\void_wisp.dds', 1.15, 0, '0.35,0.62,1,1', 3.0, 'add', 2.2), ('RayWindB', 'CurseOfAlduin\\fx\\void_wisp.dds', .95, math.pi, '0.55,0.45,1,1', 2.6, 'add', 1.7)):
        n = 7 if r is None else int(LEN / 5); m = 14 if r is None else 6; L.append(f'shape {name} tex={tex} color={col} scale={sc} blend={blend} vscroll={vs}')
        for j in range(n + 1):
            y = LEN * j / n; a = (min(1.0, y / 30.0) if fade_in else 1.0) * (min(1.0, (LEN - y) / (LEN * .15)) if fade_out else 1.0); t = 2 * math.pi * y / (LEN / max(1, round(LEN / 85))) + ph; q = 5.2 * (min(1.0, y / 40) if fade_in else 1); cx, cz = (q * math.cos(t), q * math.sin(t)) if r else (0, 0); w = (r if r else 6.4) * (min(1.0, .35 + y / 60) if fade_in else 1)
            L += [f'v {cx + w * math.cos(2 * math.pi * i / m):.3f} {y:.3f} {cz + w * math.sin(2 * math.pi * i / m):.3f} {i / m:.4f} {y / 64:.4f} 1 1 1 {a:.3f}' for i in range(m + 1)]
        L += [x for j in range(n) for i in range(m) for a0 in (j * (m + 1) + i,) for x in (f't {a0} {a0 + 1} {a0 + m + 2}', f't {a0} {a0 + m + 2} {a0 + m + 1}')]
    WORK.mkdir(parents=True, exist_ok=True)
    jf = WORK / (out.stem + '.job'); jf.write_text('\n'.join(L) + '\n')
    r = subprocess.run(['/home/claude/tools/fxwrite', str(jf)], capture_output=True, text=True)
    if r.returncode: print(r.stdout, r.stderr); raise SystemExit('fxwrite failed')
    print('wrote', out.name)


if __name__ == '__main__':
    for nm, fi, fo in (('head', True, False), ('mid', False, False), ('tip', False, True), ('one', True, True)):
        write(MESH / f'arcane_ray_{nm}.nif', fi, fo)
