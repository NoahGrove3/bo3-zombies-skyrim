"""(Noah, Dec 15: "The dragon slayer sword needs a weapon effect animation like the other legendary weapons") emitter nodes added to
a finished weapon NIF that wasn't cut by tools/outlineweapon.py: EME_ along its blade's two edges and point, EMC_ on its glowing
parts - where src/WeaponFx.cpp EmitTick sheds its particles. Reads the shapes' vertices (tools/modelconv/nifverts.cpp, built to
/home/claude/tools/nifverts), adds the nodes with fxwrite's base mode (the NIF's own space: the blade up +Y).

    python3 tools/addemitters.py <nif> <blade shape> [<glowing shape> ...]"""
import pathlib, subprocess, sys
import numpy as np

TOOLS = pathlib.Path('/home/claude/tools')


def verts(nif, shape):
    out = subprocess.run([str(TOOLS / 'nifverts'), nif, shape], capture_output=True, text=True, check=True).stdout.split('\n')
    root = out[0].split(' ', 1)[1]
    return root, np.array([[float(x) for x in l.split()] for l in out[1:] if l.strip()])


def main(nif, blade, hots, step=2.6):
    root, B = verts(nif, blade)
    L = []
    y0, y1 = B[:, 1].min(), B[:, 1].max()
    n = 0
    for yc in np.arange(y0 + 1.5, y1 - 0.5, step):
        sel = np.abs(B[:, 1] - yc) < step / 2
        if sel.sum() < 2: continue
        for xv in (B[sel, 0].min(), B[sel, 0].max()):
            L.append(f'node EME_{n:03d} {root} {xv:.3f} {yc:.3f} 0'); n += 1
    tip = B[B[:, 1] > y1 - 1.0]
    L.append(f'node EME_{n:03d} {root} {tip[:, 0].mean():.3f} {y1 - 0.3:.3f} 0'); n += 1
    k = 0
    for h in hots:
        _, H = verts(nif, h)
        kept = []
        for i in np.random.default_rng(1215).permutation(len(H)):
            if all(np.linalg.norm(H[i] - H[j]) > 2.2 for j in kept): kept.append(i)
            if len(kept) >= 60: break
        for i in kept: L.append(f'node EMC_{k:03d} {root} {H[i, 0]:.3f} {H[i, 1]:.3f} {H[i, 2]:.3f}'); k += 1
    job = pathlib.Path('/tmp') / (pathlib.Path(nif).stem + '_emit.job')
    job.write_text(f'out {nif}\nbase {nif}\n' + '\n'.join(L) + '\n')
    subprocess.run([str(TOOLS / 'fxwrite'), str(job)], check=True)
    print(nif, n, 'edge', k, 'glowing')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3:])
