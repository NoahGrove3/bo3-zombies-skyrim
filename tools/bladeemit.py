"""(Noah, Dec 14, 19:17: "for the weapon effects, it should be not directly attached and painted over the model like it currently is.
It should be 3D and come from the weapon's blade. But not hard attached. So if you could imagine a sword blade on fire, the flames would
be moving like fire does with hyper-realistic physics ... coming off of the sword, from the sword.") the particles the game sheds off a
weapon's blade (src/WeaponFx.cpp Emit): pools of small camera-facing cards, each its own shape and material, that the game moves one by
one in the world - born on the weapon's emitter nodes (EME_ its edges, EMC_ its glowing cracks; tools/outlineweapon.py emitters=True),
then rising, drifting, cooling and fading on their own, so a swing leaves them behind.

  pe_ember   fine sparks (our own sharp point of light)                 64 cards
  pe_flame   tongues of Skyrim's own animated fire (fxfireanim04loop)   48 cards
  pe_smoke   thin wisps of our own smoke                                 20 cards

    python3 tools/bladeemit.py   ->  assets/fx/Meshes/CurseOfAlduin/fx/pe_*.nif, assets/fx/Textures/CurseOfAlduin/fx/pe_*.dds"""
import pathlib, random, subprocess, sys
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
MESH = ROOT / 'assets' / 'fx' / 'Meshes' / 'CurseOfAlduin' / 'fx'
WORK = ROOT / 'build' / 'bladeemit'
TOOLS = pathlib.Path('/home/claude/tools')
FX = 'CurseOfAlduin\\fx\\'
POOLS = {'ember': 64, 'flame': 48, 'smoke': 20}


def textures():
    import gauntlet as g
    g.TEXDIR = ROOT / 'assets' / 'fx' / 'Textures' / 'CurseOfAlduin' / 'fx'; g.TEXREL = FX; g.WORK = WORK
    # a spark: a hard white core a few texels across and a thin halo - a point of light, never a soft ball
    n = 64
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32) - (n - 1) / 2
    r = np.hypot(xx, yy)
    a = np.clip(1.0 - (r - 6.0) / 2.0, 0, 1) + 0.35 * np.exp(-np.maximum(r - 6.0, 0) / 4.5)
    a = np.clip(a, 0, 1) * (r < n / 2 - 1)
    g.save(np.dstack([np.full((n, n, 3), 255, np.float32), a * 255]), 'pe_spark.dds', True)
    # smoke: four wisps (2x2), each curling fractal noise drawn out upward inside a soft oval, its edges torn by the noise
    n = 512; h = n // 2
    rng = np.random.default_rng(1214)
    def fbm(s, seed):
        rr = np.random.default_rng(seed); out = np.zeros((s, s), np.float32); amp = 1.0
        for oc in range(6):
            k = 2 ** (oc + 2)
            base = rr.random((k + 1, k + 1)).astype(np.float32)
            from PIL import Image
            up = np.asarray(Image.fromarray(base).resize((s, s), Image.BICUBIC), np.float32)
            out += amp * up; amp *= 0.55
        return (out - out.min()) / (out.max() - out.min() + 1e-6)
    atlas = np.zeros((n, n), np.float32)
    for i in range(4):
        f = fbm(h, 50 + i)
        f2 = fbm(h, 90 + i)
        yy, xx = np.mgrid[0:h, 0:h].astype(np.float32) / (h - 1) * 2 - 1
        xx = xx + 0.25 * (f2 - 0.5)   # (curled sideways by a second field)
        oval = np.clip(1 - np.hypot(xx * 1.25, yy * 0.95), 0, 1) ** 0.9
        wisp = np.clip((f - 0.38) / 0.4, 0, 1) ** 1.3 * oval
        atlas[(i // 2) * h:(i // 2 + 1) * h, (i % 2) * h:(i % 2 + 1) * h] = wisp
    g.save(np.dstack([np.full((n, n, 3), 255, np.float32), atlas * 255]), 'pe_smoke.dds', True)


def pools():
    MESH.mkdir(parents=True, exist_ok=True); WORK.mkdir(parents=True, exist_ok=True)
    rnd = random.Random(1214)
    for kind, count in POOLS.items():
        out = MESH / f'pe_{kind}.nif'
        rows = [f'out {out}']
        for i in range(count):
            if kind == 'ember':
                rows.append(f'shape p{i:02d} tex={FX}pe_spark.dds color=1,0.7,0.35,1 scale=1.0 blend=add billboard=1')
                quad = ((-0.5, 0.5, 0, 0), (0.5, 0.5, 1, 0), (0.5, -0.5, 1, 1), (-0.5, -0.5, 0, 1))
            elif kind == 'flame':
                rows.append(f'shape p{i:02d} tex=Effects\\fxfireanim04loop.dds color=1,0.62,0.3,1 scale=1.0 blend=add billboard=2 '
                            f'flip=8x4 fps={rnd.uniform(24, 34):.1f} phase={rnd.uniform(0, 1.33):.2f}')
                cu, cv = 1 / 8, 1 / 4
                quad = ((-0.5, 0.8, 0, 0), (0.5, 0.8, cu, 0), (0.5, -0.2, cu, cv), (-0.5, -0.2, 0, cv))   # (its foot near where it's born)
            else:
                rows.append(f'shape p{i:02d} tex={FX}pe_smoke.dds color=0.5,0.47,0.45,1 scale=1.0 blend=alpha billboard=1')
                u0, v0 = (i % 2) * 0.5, ((i // 2) % 2) * 0.5
                quad = ((-0.5, 0.5, u0, v0), (0.5, 0.5, u0 + 0.5, v0), (0.5, -0.5, u0 + 0.5, v0 + 0.5), (-0.5, -0.5, u0, v0 + 0.5))
            for X, Y, u, v in quad: rows.append(f'v {X:.3f} {Y:.3f} 0 {u:.4f} {v:.4f}')
            rows += ['t 0 1 2', 't 0 2 3']
        jf = WORK / f'pe_{kind}.job'
        jf.write_text('\n'.join(rows) + '\n')
        r = subprocess.run([str(TOOLS / 'fxwrite'), str(jf)], capture_output=True, text=True)
        if r.returncode: raise SystemExit(f'fxwrite failed: {r.stderr[-400:]}')
        print(out.name, count, 'cards')


if __name__ == '__main__':
    textures()
    pools()
