"""(Noah, Dec 17, 01:31-01:32: the freeing "approved"; "Those particle effects look the best you've ever made") the approved preview's
particles (tools/altarfreepreview.py) made as real Skyrim particle systems (tools/modelconv/psysgraft, the effect library's glow-spot
kit), so the game itself runs them and every co-op player sees them:

  shrine/cursemotes.nif   cursed idle: fine green motes drifting low round the platform, a few green embers lifting off the runes
                          (the dressing sheet's 'curse_motes', held: gone once freed)
  shrine/freemotes.nif    freed idle: a few blue motes rising slowly off the runes (the dressing sheet's 'heart_motes')
  fx/altar_wake.nif       the awakening (3 s): tiny green embers lifting off the runes, fine blue sparks among them
  fx/altar_converge.nif   fine blue motes streaming from the six rune stones into the heart (1.4 s)
  fx/altar_freed.nif      the freeing: a burst of fine blue sparks from the heart and a ring of sparkles rolling out over the ground

Every point is in the altar's own frame (its platform's rune glow read off its own model and glow map).
    python3 tools/altarfx.py"""
import math, os, pathlib, subprocess, sys
import numpy as np
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
import altarpreview as AP

TOOL = '/home/claude/tools/psysgraft'
DONOR = os.environ.get('COA_VFX', '/tmp/claude-0/vfx') + '/meshes/dlc02/effects/dlc2castlekarstaagtorch.nif'   # (the kit's glow spot)
MESH = ROOT / 'assets' / 'fx' / 'Meshes' / 'CurseOfAlduin'
WORK = ROOT / 'build' / 'altarfx'; WORK.mkdir(parents=True, exist_ok=True)
GREEN = (0.16, 0.80, 0.26)
BLUE = (0.10, 0.36, 1.00)
HEART = (0.0, 0.0, 187.0)          # the heart stone's middle (the dressing sheet)
STONES = [(194, 0, 204.6), (96.5, -168, 231.6), (-96.6, -167.5, 282.0), (-193.4, 0, 231.6), (-96.6, 167.5, 282.0), (97.6, 168, 282.0)]
rng = np.random.default_rng(1217)


def rune_points(n):
    """points on the platform's glowing runes: its own triangles where its glow map is bright"""
    obj = ROOT / 'build' / 'altarpreview' / 'shrine.obj'
    if not obj.exists():
        subprocess.run(['/home/claude/tools/nifobj', str(MESH / 'shrine' / 'shrine.nif'), str(obj)], check=True, capture_output=True)
    V, T, F = AP.read_obj(obj)
    g = np.asarray(Image.open(ROOT / 'build' / 'echoaltar4k' / 'altar_platform_g.png').convert('L'), np.float32) / 255
    tris = [(a, b, c) for m, a, b, c in F if 'platform' in m]
    out = []
    while len(out) < n:
        a, b, c = tris[rng.integers(len(tris))]
        u, v = rng.random(), rng.random()
        if u + v > 1: u, v = 1 - u, 1 - v
        w = 1 - u - v
        uv = T[a[1]] * w + T[b[1]] * u + T[c[1]] * v
        if g[int((1 - uv[1] % 1) * (g.shape[0] - 1)), int((uv[0] % 1) * (g.shape[1] - 1))] < 0.35: continue
        p = V[a[0]] * w + V[b[0]] * u + V[c[0]] * v
        out.append((float(p[0]), float(p[1]), float(p[2]) + 0.5))
    return out


def heart_points(n):
    return [(rng.uniform(-45, 45), rng.uniform(-14, 14), HEART[2] + rng.uniform(-65, 65)) for _ in range(n)]


def col(c, k=1.0, add=0.0):
    return [min(1.0, x * k + add) for x in c]


SIZEK = 3.5


def sys(name, mode, rate, life, size, speed, grav, c0, cpk, alpha, fade=(0.12, 0.6), scale=(1.0, 0.5), axis=None, decl=None, once=None, radial=False, world=False):
    # (Dec 17, his game: "I also don't see the particles" - a radius of 1 unit is a centimetre or two, a pixel from a few metres
    #  off; the preview drew every mote at least a few pixels wide) radii 3.5x in the game, still fine motes, readable from the path
    size = (size[0] * SIZEK, size[1] * SIZEK)
    L = [f'sys {name} {DONOR} 2 {mode}', f'set rate {rate}', f'set life {life[0]} {life[1]}', f'set size {size[0]} {size[1]}',
         f'set speed {speed[0]} {speed[1]}', f'set grav {grav}', f'set scale {scale[0]} {scale[1]}',
         'set c1 {:.3f} {:.3f} {:.3f} 0'.format(*c0), 'set c2 {:.3f} {:.3f} {:.3f} {:.3f}'.format(*cpk, alpha),
         'set c3 {:.3f} {:.3f} {:.3f} 0'.format(*c0), f'set fade {fade[0]} {fade[1]}']
    if axis: L.append('set axis {} {} {}'.format(*axis))
    if decl: L.append(f'set declination {decl[0]} {decl[1]}')
    if once: L.append(f'set once {once}')
    # (the donor's buffer holds 102: room for every birth alive at once)
    L.append(f'set max {int(min(4000, max(64, rate * (min(once, life[0] + life[1]) if once else life[0] + life[1]) * 1.3)))}')
    if radial: L.append('set radial 1')
    if world: L.append('set world 1')
    return L


def write(out, points, systems):
    spec = WORK / (pathlib.Path(out).stem + '.txt')
    lines = []
    for kind, pts in points.items():
        for p in pts:
            if len(p) == 6: lines.append('pointn {} {:.2f} {:.2f} {:.2f} {:.4f} {:.4f} {:.4f}'.format(kind, *p))
            else: lines.append('point {} {:.2f} {:.2f} {:.2f}'.format(kind, *p))
    for s in systems: lines += s
    spec.write_text('\n'.join(lines) + '\n')
    out = MESH / out
    out.parent.mkdir(parents=True, exist_ok=True)
    r = subprocess.run([TOOL, 'NEW', str(out), str(spec)], capture_output=True, text=True)
    print(out.name, '|', (r.stdout.strip().splitlines() or [''])[-1] if r.returncode == 0 else 'FAILED ' + r.stderr.strip())
    if r.returncode: raise SystemExit(1)


def main():
    runes = rune_points(500)
    ring = [(math.cos(a) * r, math.sin(a) * r, rng.uniform(44, 60)) for a, r in zip(rng.uniform(0, 2 * math.pi, 80), rng.uniform(160, 370, 80))]
    # the cursed idle (the "edge" points: low round the platform; "hot": on its runes)
    write('shrine/cursemotes.nif', {'edge': ring, 'hot': runes[:200]}, [
        sys('curse_motes', 'edge', 22, (3.5, 1.0), (0.9, 0.3), (6, 3), 1.5, GREEN, col(GREEN, 0.9), 0.55, scale=(1.0, 0.6)),
        sys('curse_embers', 'hot', 12, (1.6, 0.5), (0.6, 0.2), (14, 6), 6, GREEN, col(GREEN, 1.3), 0.8, axis=(0, 0, 1), decl=(0.3, 0.3))])
    # the freed idle
    write('shrine/freemotes.nif', {'hot': runes[200:400] + heart_points(60)}, [
        sys('free_motes', 'hot', 14, (3.5, 0.8), (0.6, 0.2), (15, 6), 2, BLUE, col(BLUE, 1.2, 0.1), 0.75, axis=(0, 0, 1), decl=(0.25, 0.25))])
    # the awakening: green embers off the runes and the heart, fine blue sparks among them (3 s)
    write('fx/altar_wake.nif', {'hot': runes + heart_points(150)}, [
        sys('wake_embers', 'hot', 60, (1.4, 0.4), (0.7, 0.2), (30, 15), 12, GREEN, col(GREEN, 1.6), 0.9, axis=(0, 0, 1), decl=(0.45, 0.3), once=3.0),
        sys('wake_sparks', 'hot', 30, (0.7, 0.3), (0.55, 0.15), (25, 14), 4, BLUE, col(BLUE, 1.8, 0.25), 1.0, once=3.0)])
    # the streams: from each stone toward the heart, each birth living just long enough to reach it
    conv = []
    for x, y, z in STONES:
        for _ in range(8):
            p = np.array([x, y, z]) + rng.normal(0, 4, 3)
            d = np.array(HEART) - p
            conv.append(tuple(p) + tuple(d / np.linalg.norm(d)))
    write('fx/altar_converge.nif', {'edge': conv}, [
        sys('converge', 'edge', 90, (0.85, 0.08), (0.45, 0.1), (230, 12), 0, BLUE, col(BLUE, 1.7, 0.2), 1.0, fade=(0.1, 0.3), scale=(1.0, 0.6), once=1.4, radial=True)])
    # the freeing: the burst from the heart (all directions) and the ring of sparkles rolling out over the ground
    burst = [tuple(np.array(HEART) + rng.normal(0, 10, 3)) for _ in range(24)]
    ringn = [(math.cos(a) * 150, math.sin(a) * 150, 46.0, math.cos(a), math.sin(a), 0.02) for a in np.linspace(0, 2 * math.pi, 120, endpoint=False)]
    write('fx/altar_freed.nif', {'hot': burst, 'edge': ringn}, [
        sys('freed_burst', 'hot', 5000, (1.5, 0.6), (0.55, 0.15), (260, 130), -60, BLUE, col(BLUE, 1.9, 0.3), 1.0, once=0.12),
        sys('freed_ring', 'edge', 6000, (1.3, 0.15), (0.5, 0.1), (360, 12), 0, BLUE, col(BLUE, 1.6, 0.2), 1.0, fade=(0.05, 0.5), once=0.1, radial=True)])



DUST = (0.20, 0.18, 0.15)


def discovery():
    """(Dec 17, 12:50: "That is absolutely perfect" - the approved discovery, tools/altardiscoverpreview.py) its particles:
    fx/altar_risedust.nif     fine dust rolling off the platform's rim as it pushes up, a few faint green motes from the cracks (1.8 s)
    fx/altar_landdust.nif     the ring of dust as the platform lands
    fx/altar_pillardust.nif   dust round a pillar's socket as it rises (0.55 s), placed at the pillar; altar_pillarpuff its landing
    fx/altar_trail.nif        a flying stone's green trail - world-space fine sparks, shed for the flight (1.05 s); _heart the heart's
    fx/altar_lock.nif         the crackle of fine green sparks as a stone locks in; _heart the heart's"""
    rim = [(math.cos(a) * 205, math.sin(a) * 205, 38.0, math.cos(a), math.sin(a), 0.25) for a in np.linspace(0, 2 * math.pi, 96, endpoint=False)]
    cracks = [(math.cos(a) * r, math.sin(a) * r, 38.0) for a, r in zip(rng.uniform(0, 2 * math.pi, 60), rng.uniform(150, 230, 60))]
    write('fx/altar_risedust.nif', {'edge': rim, 'hot': cracks}, [
        sys('rise_dust', 'edge', 780, (1.4, 0.5), (0.9, 0.3), (30, 20), -14, DUST, col(DUST, 1.0), 0.75, fade=(0.1, 0.7), scale=(0.8, 1.4), once=1.75, radial=True),
        sys('rise_motes', 'hot', 18, (1.9, 0.5), (0.5, 0.15), (20, 8), 2, GREEN, col(GREEN, 0.5), 0.6, axis=(0, 0, 1), decl=(0.2, 0.2), once=1.75)])
    write('fx/altar_landdust.nif', {'edge': rim}, [
        sys('land_dust', 'edge', 4200, (1.2, 0.4), (1.0, 0.3), (85, 55), -14, DUST, col(DUST, 1.0), 0.8, fade=(0.08, 0.7), scale=(0.8, 1.6), once=0.1, radial=True)])
    sock = [(math.cos(a) * 18, math.sin(a) * 18, 65.0, math.cos(a), math.sin(a), 0.3) for a in np.linspace(0, 2 * math.pi, 24, endpoint=False)]
    write('fx/altar_pillardust.nif', {'edge': sock}, [
        sys('pillar_dust', 'edge', 300, (1.1, 0.4), (0.8, 0.25), (24, 16), -12, DUST, col(DUST, 1.0), 0.75, fade=(0.1, 0.7), scale=(0.8, 1.4), once=0.55, radial=True)])
    write('fx/altar_pillarpuff.nif', {'edge': sock}, [
        sys('pillar_puff', 'edge', 900, (1.2, 0.4), (0.9, 0.3), (70, 40), -14, DUST, col(DUST, 1.0), 0.8, fade=(0.08, 0.7), scale=(0.8, 1.5), once=0.1, radial=True)])
    for tag, spread, rate, size in (('', 3.0, 1200, 0.45), ('_heart', 5.0, 1800, 0.55)):
        pts = [tuple(rng.normal(0, spread, 3)) for _ in range(40)]
        write(f'fx/altar_trail{tag}.nif', {'hot': pts}, [
            sys('stone_trail', 'hot', rate, (0.3, 0.12), (size, size * 0.3), (4, 3), -4, GREEN, col(GREEN, 1.35, 0.05), 0.9,
                fade=(0.05, 0.6), scale=(1.0, 0.4), once=1.05, world=True)])
    for tag, n, spread in (('', 50, 8.0), ('_heart', 90, 14.0)):
        pts = [tuple(rng.normal(0, spread, 3)) for _ in range(30)]
        write(f'fx/altar_lock{tag}.nif', {'hot': pts}, [
            sys('lock_sparks', 'hot', n / 0.08, (0.55, 0.25), (0.5, 0.15), (140, 80), -40, GREEN, col(GREEN, 2.0, 0.2), 1.0, fade=(0.05, 0.6), scale=(1.0, 0.4), once=0.08)])


def reveal():
    """(Dec 20, his: "The echo alter reveal aniamtion needs to have the same particle effects as the freeing animation coming from the base
    of the alter but in green since its still cursed on reveal") the freeing's own base particles, green:
    fx/altar_reveal.nif       the awakening's embers and fine sparks lifting off the platform's runes (3 s), as the platform lands
    fx/altar_reveal_ring.nif  the freeing's burst from the heart and its ring of sparkles rolling out over the ground, as the heart locks in
    and (his pick "Altar-style motes") the Spectral Javelin's burst where it strikes:
    fx/javelin_burst.nif      the freeing's burst and ring in pale spectral blue, sized to the javelin's 4 m"""
    runes = rune_points(500)
    write('fx/altar_reveal.nif', {'hot': runes}, [
        sys('reveal_embers', 'hot', 60, (1.4, 0.4), (0.7, 0.2), (30, 15), 12, GREEN, col(GREEN, 1.6), 0.9, axis=(0, 0, 1), decl=(0.45, 0.3), once=3.0),
        sys('reveal_sparks', 'hot', 30, (0.7, 0.3), (0.55, 0.15), (25, 14), 4, GREEN, col(GREEN, 1.9, 0.25), 1.0, once=3.0)])
    burst = [tuple(np.array(HEART) + rng.normal(0, 10, 3)) for _ in range(24)]
    ringn = [(math.cos(a) * 150, math.sin(a) * 150, 46.0, math.cos(a), math.sin(a), 0.02) for a in np.linspace(0, 2 * math.pi, 120, endpoint=False)]
    write('fx/altar_reveal_ring.nif', {'hot': burst, 'edge': ringn}, [
        sys('reveal_burst', 'hot', 5000, (1.5, 0.6), (0.55, 0.15), (260, 130), -60, GREEN, col(GREEN, 1.9, 0.3), 1.0, once=0.12),
        sys('reveal_ring', 'edge', 6000, (1.3, 0.15), (0.5, 0.1), (360, 12), 0, GREEN, col(GREEN, 1.6, 0.2), 1.0, fade=(0.05, 0.5), once=0.1, radial=True)])
    PALE = (0.62, 0.82, 1.0)
    core = [tuple(rng.normal(0, 6, 3) + np.array([0, 0, 30])) for _ in range(24)]
    jring = [(math.cos(a) * 30, math.sin(a) * 30, 8.0, math.cos(a), math.sin(a), 0.02) for a in np.linspace(0, 2 * math.pi, 96, endpoint=False)]
    write('fx/javelin_burst.nif', {'hot': core, 'edge': jring}, [
        sys('jav_burst', 'hot', 4000, (1.1, 0.45), (0.5, 0.15), (230, 120), -50, PALE, col(PALE, 1.9, 0.3), 1.0, once=0.12),
        sys('jav_ring', 'edge', 5000, (1.1, 0.15), (0.45, 0.1), (320, 12), 0, PALE, col(PALE, 1.6, 0.2), 1.0, fade=(0.05, 0.5), once=0.1, radial=True),
        sys('jav_motes', 'hot', 40, (1.8, 0.5), (0.45, 0.12), (40, 20), 6, PALE, col(PALE, 1.4, 0.15), 0.85, axis=(0, 0, 1), decl=(0.4, 0.3), once=0.8)])


if __name__ == '__main__':
    import sys as _s
    if _s.argv[1:] == ['reveal']:
        reveal()
        raise SystemExit
    if _s.argv[1:] == ['discovery']:
        discovery()
        raise SystemExit
    main()
