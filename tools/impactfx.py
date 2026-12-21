"""(Noah, Dec 20, 22:22: "any that aren't old I want them replaced in the alters particle style with fine high quality particles at 60fps
for explosions impacts. My mod should have all its own weapon visuals not reliant on other mods" - his picks "Build all 16 as listed" and
"Streaks on fast ones") the Apocalypse stand-ins still in the game remade as our own one-shot effects: real Skyrim particle systems
(tools/modelconv/psysgraft, the altar's kit) so the game runs them and every co-op player sees them. Fast sparks, embers and shards are
Skyrim's own strip particles (magic\\paralyzetargetfx.nif's streaks: a short tail along their flight - the motion blur); slow motes,
mist and smoke stay soft points.

EFFECTS is read by tools/impactpreview.py too, so the preview runs on the game's numbers.

    python3 tools/impactfx.py [name ...]     -> Meshes/CurseOfAlduin/fx/<file>.nif
"""
import math, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VFX = os.environ.get('COA_VFX', '/tmp/claude-0/vfx') + '/meshes/'
TOOL = os.environ.get('PSYSGRAFT', '/home/claude/tools/psysgraft')
OUT = os.path.join(ROOT, 'assets/fx/Meshes/CurseOfAlduin/fx')
WORK = os.path.join(ROOT, 'build/impactfx')

SPARK, FLAME, SMOKE, MIST, SHARD, GLINT, STREAK = 0, 1, 2, 3, 4, 5, 6
KIT = {   # kind -> (donor, its psys index, coloured by our numbers)
    SPARK: ('dlc02/effects/dlc2castlekarstaagtorch.nif', 2, True),
    FLAME: ('effects/bfxfirevol01.nif', 1, True),
    SMOKE: ('dlc02/effects/dlc2ashspawnparticleattach.nif', 2, True),
    MIST: ('dlc01/magic/dlc1vamplordfloatfx.nif', 1, True),
    SHARD: ('dlc01/effects/dlc1charusfrozeawakeexplosion.nif', 0, False),
    GLINT: ('dlc02/effects/dlc2castlekarstaagtorch.nif', 2, True),
    STREAK: ('magic/paralyzetargetfx.nif', 0, True),
}
STREAKY = {STREAK}   # (drawn with a tail along their flight)
SIZEK = 3.5          # (the altar's in-game size for its fine motes: readable from the path, still fine)

# colours
BLUE, BLUEW, WHITE = (0.40, 0.62, 1.0), (0.62, 0.80, 1.0), (1.0, 1.0, 1.0)
GOLD, GOLDW, EMBERG = (1.0, 0.76, 0.28), (1.0, 0.93, 0.70), (1.0, 0.62, 0.20)
VIOLET, VIOLETW, VIOLETD = (0.62, 0.30, 1.0), (0.85, 0.70, 1.0), (0.30, 0.10, 0.55)
CRIMSON, BLOODD = (0.85, 0.08, 0.10), (0.40, 0.02, 0.04)
ICE, RIME = (0.45, 0.75, 1.0), (0.62, 0.84, 1.0)   # (Dec 21, his "frost should be light blue": never near-white)
DREAM, DREAMG = (0.78, 0.68, 0.95), (0.55, 0.50, 0.66)
ARCANE, ARCANEW = (0.30, 0.55, 1.0), (0.70, 0.85, 1.0)
DUST, GRIT, SEALGOLD = (0.55, 0.48, 0.40), (0.30, 0.26, 0.22), (1.0, 0.92, 0.70)
WATER, SPRAY = (0.78, 0.90, 1.0), (0.92, 0.96, 1.0)
REDDUST = (0.55, 0.22, 0.18)

rng_state = [20261220]


def rnd():
    rng_state[0] = (rng_state[0] * 1103515245 + 12345) & 0x7fffffff
    return rng_state[0] / 0x7fffffff


# ---- emitter point sets: (x, y, z, nx, ny, nz) - each birth flies along its point's direction ----
def sphere(n, r=4.0, z=0.0, up=0.0):
    out = []
    for i in range(n):   # (a Fibonacci sphere: even, no clumps)
        k = (i + 0.5) / n
        phi = math.acos(1 - 2 * k)
        th = math.pi * (1 + 5 ** 0.5) * i
        d = [math.sin(phi) * math.cos(th), math.sin(phi) * math.sin(th), math.cos(phi) + up]
        L = math.sqrt(sum(c * c for c in d))
        d = [c / L for c in d]
        out.append((d[0] * r, d[1] * r, z + d[2] * r, *d))
    return out


def hemi(n, r=4.0, z=0.0, up=0.6):
    return [p for p in sphere(n * 2, r, z, up) if p[5] > -0.05][:n]


def ring(n, r, z=2.0, lift=0.15):
    out = []
    for i in range(n):
        a = i / n * 2 * math.pi
        d = [math.cos(a), math.sin(a), lift]
        L = math.sqrt(sum(c * c for c in d))
        out.append((math.cos(a) * r, math.sin(a) * r, z, d[0] / L, d[1] / L, d[2] / L))
    return out


def disc_up(n, r, z=2.0, spread=0.25):
    out = []
    for i in range(n):
        a, rr = rnd() * 2 * math.pi, r * math.sqrt(rnd())
        d = [(rnd() - 0.5) * spread, (rnd() - 0.5) * spread, 1.0]
        L = math.sqrt(sum(c * c for c in d))
        out.append((math.cos(a) * rr, math.sin(a) * rr, z, d[0] / L, d[1] / L, d[2] / L))
    return out


def disc_out(n, r, z=6.0, lift=0.05):
    out = []
    for i in range(n):
        a, rr = rnd() * 2 * math.pi, r * math.sqrt(rnd())
        d = [math.cos(a), math.sin(a), lift]
        L = math.sqrt(sum(c * c for c in d))
        out.append((math.cos(a) * rr, math.sin(a) * rr, z, d[0] / L, d[1] / L, d[2] / L))
    return out


def helix(n, r, h, turns=3.0):
    out = []
    for i in range(n):
        f = i / n
        a = f * turns * 2 * math.pi
        rr = r * (0.55 + 0.45 * f)   # (a funnel: wider at the top)
        x, y, z = math.cos(a) * rr, math.sin(a) * rr, f * h
        d = [-math.sin(a), math.cos(a), 0.35]   # (along the swirl, rising)
        L = math.sqrt(sum(c * c for c in d))
        out.append((x, y, z, d[0] / L, d[1] / L, d[2] / L))
    return out


# a layer: kit, points, rate, once (s; 0 = for as long as the model lives), life, life var, size, size var, speed, speed var,
# rise (+ up / - falls), end size (x of birth), colour at its peak, alpha
def densify(pts, n=150, jit=0.16):
    """(a mesh emitter flies each birth exactly along its point's normal: a few points would read as spokes) the set filled out to n
    points, each copy's direction turned a little at random"""
    out = list(pts)
    i = 0
    while len(out) < n:
        x, y, z, a, b, c = pts[i % len(pts)]
        d = [a + (rnd() - 0.5) * 2 * jit, b + (rnd() - 0.5) * 2 * jit, c + (rnd() - 0.5) * 2 * jit]
        Ln = math.sqrt(sum(v * v for v in d)) or 1.0
        out.append((x + (rnd() - 0.5) * 2, y + (rnd() - 0.5) * 2, z + (rnd() - 0.5) * 2, d[0] / Ln, d[1] / Ln, d[2] / Ln))
        i += 1
    return out


def L(kit, pts, rate, once, life, lv, size, sv, speed, spv, rise, end, col, alpha=1.0):
    return dict(kit=kit, pts=densify(pts), rate=rate, once=once, life=life, lv=lv, size=size, sv=sv, speed=speed, spv=spv, rise=rise, end=end,
                col=col, alpha=alpha)


# ---- the fifteen still in the game (Noah's list, Dec 20; the 16th, the Arcane Familiar's burst, is never reached in the game) ----
EFFECTS = {
    # 1 every shock hit (ElemBurst 2: the Storm Blade, the Keyhammer, the Rapier's shock...)
    'burst_shock': dict(view_k=0.5, sizek=1.8, title='Shock impact', who='every shock hit - Storm Blade, Keyhammer, shock touches', secs=1.2, layers=[
        L(GLINT, sphere(6, 1), 70, 0.05, 0.10, 0.02, 3.2, 0.5, 0, 0, 0, 0.4, BLUEW),
        L(STREAK, sphere(40, 4), 900, 0.08, 0.26, 0.08, 0.55, 0.15, 520, 220, -120, 0.5, BLUEW),
        L(SPARK, sphere(24, 4), 280, 0.10, 0.50, 0.15, 0.35, 0.10, 120, 60, 20, 0.6, BLUE)]),
    # 2 the Dragon Slayer's Golden Fire and gold rain (ElemBurst 8)
    'burst_gold': dict(view_k=0.5, sizek=1.8, title='Gold impact', who='Dragon Slayer hits and gold rain', secs=1.4, layers=[
        L(FLAME, hemi(18, 3, 0, 0.9), 220, 0.12, 0.34, 0.08, 3.6, 0.8, 70, 30, 90, 0.5, GOLD),
        L(STREAK, hemi(30, 4, 0, 0.8), 520, 0.10, 0.45, 0.12, 0.45, 0.12, 380, 140, 80, 0.4, GOLDW),
        L(GLINT, sphere(16, 6), 140, 0.15, 0.70, 0.20, 0.30, 0.08, 60, 30, 30, 0.7, GOLDW)]),
    # 3 the Bonelord's Shadow Fireball and every shadowfire burst (ElemBurst 9)
    'burst_shadowfire': dict(view_k=0.5, sizek=1.8, title='Shadowfire impact', who="Bonelord's shadow fireballs", secs=1.6, layers=[
        L(FLAME, hemi(18, 3, 0, 0.9), 240, 0.14, 0.38, 0.08, 4.2, 0.9, 80, 30, 90, 0.5, VIOLET),
        L(STREAK, hemi(30, 4, 0, 0.7), 480, 0.10, 0.45, 0.12, 0.45, 0.12, 340, 120, 70, 0.4, VIOLETW),
        L(MIST, hemi(12, 6, 0, 1.2), 70, 0.25, 1.10, 0.25, 5.0, 1.0, 35, 15, 45, 2.2, VIOLETD, 0.55)]),
    # 4 blood (ElemBurst 5: the Sacrifice Knife's heavy, the bleeding)
    'burst_blood': dict(view_k=0.5, sizek=1.8, title='Blood impact', who="Sacrifice Knife heavy, Wyrmtooth's bleed", secs=1.4, layers=[
        L(SPARK, sphere(30, 4), 420, 0.08, 0.60, 0.15, 0.40, 0.10, 260, 110, -520, 0.7, CRIMSON),
        L(STREAK, sphere(24, 4), 320, 0.06, 0.24, 0.06, 0.40, 0.10, 360, 120, -300, 0.5, CRIMSON),
        L(MIST, sphere(10, 6), 60, 0.15, 0.90, 0.20, 4.4, 0.8, 50, 20, -10, 2.0, BLOODD, 0.55)]),
    # 5 the Mace of the Bound's gate and its brand bursting (Gun::PurpleFire)
    'purplefire': dict(title='Mace of the Bound - shadowfire', who='its Oblivion gate and its branded dead bursting', secs=2.0, ground=True, layers=[
        L(FLAME, disc_up(26, 40), 260, 0.35, 0.70, 0.15, 4.6, 1.0, 60, 25, 120, 0.4, VIOLET),
        L(STREAK, disc_up(20, 40, 4, 0.6), 220, 0.40, 0.90, 0.25, 0.40, 0.10, 220, 80, 140, 0.4, VIOLETW),
        L(SPARK, disc_up(20, 60), 120, 0.60, 1.40, 0.30, 0.30, 0.08, 50, 20, 90, 0.6, VIOLET)]),
    # 6 the Rimewick's blizzard (the cyclone carried along; it lives as long as the cyclone, ElemCyclone sizes it 3.2x)
    'cyclone_frost': dict(title='Rimewick - blizzard', who='its heavy: a spinning column of snow and frost, 6 s', secs=4.0, ground=True, loop=True, view_k=3.2, layers=[
        L(MIST, helix(36, 60, 220, 2.5), 90, 0, 1.10, 0.25, 6.0, 1.4, 80, 25, 30, 1.8, ICE, 0.40),
        L(SPARK, helix(60, 55, 240, 3.0), 520, 0, 0.90, 0.25, 0.22, 0.06, 160, 60, 40, 0.8, RIME),
        L(STREAK, helix(40, 50, 220, 3.0), 160, 0, 0.45, 0.10, 0.35, 0.08, 260, 80, 30, 0.6, ICE),
        L(SHARD, helix(20, 45, 180, 2.0), 30, 0, 0.80, 0.20, 1.10, 0.30, 140, 50, 10, 0.7, ICE)]),
    # 7 Zahkriisos' Glacier Greatsword - heavy: the frozen round you shatter
    'imp_glacier_heavy': dict(title='Glacier Greatsword - heavy', who='frost nova: ice shards along the ground, rime ring', secs=1.8, ground=True, layers=[
        L(SHARD, ring(48, 20, 6, 0.30), 520, 0.10, 0.70, 0.15, 1.30, 0.35, 520, 160, -380, 0.8, ICE),
        L(STREAK, ring(40, 20, 6, 0.20), 420, 0.08, 0.40, 0.10, 0.40, 0.10, 640, 160, -120, 0.5, RIME),
        L(MIST, ring(28, 30, 4, 0.05), 160, 0.12, 1.10, 0.20, 5.5, 1.2, 300, 60, 5, 2.4, RIME, 0.45),
        L(GLINT, disc_up(30, 250, 8, 1.2), 160, 0.40, 1.20, 0.30, 0.30, 0.08, 30, 15, 20, 0.6, RIME)]),
    # 8 Otar's Storm Blade - heavy: lightning arcs out all round you
    'imp_storm_heavy': dict(title='Storm Blade - heavy', who='sparks racing out along the ground, a blue flash', secs=1.4, ground=True, layers=[
        L(GLINT, sphere(6, 1, 40), 70, 0.05, 0.12, 0.03, 5.0, 0.8, 0, 0, 0, 0.4, BLUEW),
        L(STREAK, ring(60, 20, 8, 0.06), 1200, 0.10, 0.55, 0.12, 0.45, 0.12, 900, 260, -60, 0.4, BLUEW),
        L(SPARK, ring(40, 30, 6, 0.30), 380, 0.14, 0.70, 0.20, 0.30, 0.08, 300, 120, 40, 0.6, BLUE)]),
    # 9 Hevnoraak's Sealbreaker - heavy: a shockwave through the ground
    'imp_seal_heavy': dict(title='Sealbreaker - heavy', who='a ring of dust and stone grit, white-gold sparks of the broken seal', secs=2.0, ground=True, layers=[
        L(SMOKE, ring(36, 30, 4, 0.10), 220, 0.15, 1.40, 0.30, 7.0, 1.5, 380, 80, 20, 2.2, DUST, 0.60),
        L(SPARK, ring(40, 30, 6, 0.80), 420, 0.12, 0.90, 0.20, 0.45, 0.15, 340, 140, -700, 0.9, GRIT),
        L(STREAK, hemi(30, 10, 10, 0.9), 380, 0.10, 0.55, 0.15, 0.40, 0.10, 460, 160, -150, 0.4, SEALGOLD)]),
    # 10 Vokun's Nightcaller's Scythe - a hit: asleep
    'imp_nightcaller_hit': dict(title="Nightcaller's Scythe - hit", who='a soft puff of pale violet dream motes', secs=2.0, layers=[
        L(SPARK, sphere(24, 6), 160, 0.15, 1.40, 0.30, 0.32, 0.08, 70, 30, 25, 0.6, DREAM),
        L(MIST, sphere(8, 6), 40, 0.15, 1.20, 0.25, 3.6, 0.6, 25, 10, 10, 1.8, DREAMG, 0.35)]),
    # 11 Vokun's Nightcaller's Scythe - heavy: a nightmare fog
    'imp_nightcaller_heavy': dict(title="Nightcaller's Scythe - heavy", who='low violet-grey nightmare fog spreading out, drifting motes', secs=4.0, ground=True, layers=[
        L(MIST, disc_out(40, 160, 6, 0.0), 120, 1.00, 3.00, 0.50, 9.0, 2.0, 60, 20, 4, 1.8, DREAMG, 0.45),
        L(SPARK, disc_up(40, 300, 10, 0.6), 140, 1.50, 2.40, 0.50, 0.28, 0.08, 18, 8, 12, 0.6, DREAM)]),
    # 12 Morokei's Arcane Maul - a hit: magic bursts where it strikes
    'imp_maul_hit': dict(title='Arcane Maul - hit', who='fine blue motes and short arcane filaments, a small ring', secs=1.2, layers=[
        L(STREAK, sphere(28, 4), 360, 0.06, 0.22, 0.06, 0.35, 0.08, 420, 120, 0, 0.5, ARCANEW),
        L(SPARK, sphere(24, 4), 220, 0.10, 0.60, 0.15, 0.30, 0.08, 150, 60, 20, 0.6, ARCANE),
        L(SPARK, ring(24, 6, -20, 0.0), 260, 0.06, 0.40, 0.10, 0.28, 0.06, 220, 30, 0, 0.6, ARCANEW)]),
    # 13 Morokei's Arcane Maul - heavy: a magicka shockwave
    'imp_maul_heavy': dict(title='Arcane Maul - heavy', who='a blue ring of motes rolling out along the ground, sparks rising', secs=1.8, ground=True, layers=[
        L(SPARK, ring(64, 20, 6, 0.04), 900, 0.12, 0.80, 0.15, 0.35, 0.08, 560, 80, 10, 0.6, ARCANE),
        L(STREAK, disc_up(40, 200, 6, 0.4), 420, 0.25, 0.60, 0.15, 0.40, 0.10, 360, 120, 60, 0.4, ARCANEW),
        L(GLINT, disc_up(20, 120, 10, 1.0), 120, 0.30, 1.00, 0.25, 0.30, 0.08, 40, 20, 30, 0.6, ARCANEW)]),
    # 14 the Riverstone Halberd - heavy: the ground split in a line (one at each of its six points)
    'imp_riverstone_heavy': dict(title='Riverstone Halberd - heavy', who='fine water spray and mist along the split, dust', secs=1.8, ground=True, layers=[
        L(SPARK, disc_up(30, 30, 4, 0.7), 520, 0.12, 0.90, 0.20, 0.32, 0.08, 380, 120, -820, 0.8, WATER),
        L(STREAK, disc_up(24, 30, 4, 0.5), 260, 0.10, 0.40, 0.10, 0.32, 0.08, 480, 140, -600, 0.5, SPRAY),
        L(MIST, disc_up(12, 40, 6, 0.8), 70, 0.15, 1.20, 0.25, 5.0, 1.0, 80, 30, 15, 2.0, SPRAY, 0.40),
        L(SMOKE, disc_out(16, 40, 4, 0.1), 60, 0.15, 1.20, 0.25, 6.0, 1.0, 120, 40, 10, 1.8, DUST, 0.45)]),
    # 15 the Wyrmtooth Scythe - heavy: the shockwave, the dead within 8 m staggered
    'imp_wyrmtooth_heavy': dict(title='Wyrmtooth Scythe - heavy', who='a ring of red dust and crimson motes', secs=1.8, ground=True, layers=[
        L(SMOKE, ring(40, 30, 4, 0.08), 240, 0.15, 1.30, 0.30, 7.0, 1.5, 420, 80, 15, 2.2, REDDUST, 0.55),
        L(SPARK, ring(48, 30, 6, 0.30), 460, 0.12, 0.90, 0.20, 0.35, 0.10, 460, 140, 30, 0.6, CRIMSON),
        L(STREAK, ring(30, 20, 6, 0.12), 240, 0.10, 0.45, 0.10, 0.40, 0.10, 640, 160, -60, 0.4, CRIMSON)]),
}


def build(name):
    e = EFFECTS[name]
    lines = []
    for i, ly in enumerate(e['layers']):
        mode = f'm{i}'
        lines += ['pointn {} {:.2f} {:.2f} {:.2f} {:.4f} {:.4f} {:.4f}'.format(mode, *p) for p in ly['pts']]
    for i, ly in enumerate(e['layers']):
        donor, idx, tint = KIT[ly['kit']]
        c = ly['col']
        size = ly['size'] * SIZEK * e.get('sizek', 1.0)   # (a burst drawn at half size in the game: its motes kept readable)
        total = ly['life'] + ly['lv']
        alive = ly['rate'] * (min(ly['once'], total) if ly['once'] else total) * 1.4
        L2 = [f"sys {name}{i} {VFX}{donor} {idx} m{i}", f"set rate {ly['rate']}", f"set life {ly['life']} {ly['lv']}",
              f"set size {size:.3f} {ly['sv'] * SIZEK * e.get('sizek', 1.0):.3f}", f"set speed {ly['speed']} {ly['spv']}", f"set grav {ly['rise']}",
              f"set scale 1.0 {ly['end']}", 'set radial 1', f"set max {int(min(4000, max(64, alive)))}"]
        if ly['once']: L2.append(f"set once {ly['once']}")
        if tint:
            L2 += ['set c1 {:.3f} {:.3f} {:.3f} 0'.format(*c), 'set c2 {:.3f} {:.3f} {:.3f} {:.3f}'.format(*c, ly['alpha']),
                   'set c3 {:.3f} {:.3f} {:.3f} 0'.format(*c), 'set fade 0.10 0.55']
        if ly['kit'] in (SPARK, GLINT, STREAK): L2.append('set bright 2.2')   # (fine and bright, never a soft blob)
        lines += L2
    os.makedirs(WORK, exist_ok=True)
    spec = os.path.join(WORK, name + '.txt')
    open(spec, 'w').write('\n'.join(lines) + '\n')
    out = os.path.join(OUT, name + '.nif')
    r = subprocess.run([TOOL, 'NEW', out, spec], capture_output=True, text=True)
    ok = r.returncode == 0
    print(name, '->', r.stdout.strip().splitlines()[-1] if ok else 'FAILED ' + r.stderr.strip())
    return ok


if __name__ == '__main__':
    names = sys.argv[1:] or list(EFFECTS)
    bad = [n for n in names if not build(n)]
    sys.exit(1 if bad else 0)
