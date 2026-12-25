"""the approved casts (tools/castmove.py; Noah, Dec 25, 13:34: "Casting looks good") as the game lays them on: src/CastAnims.h, played by src/CastPlay.inl.   PYTHONPATH=tools:tools/hkx python3 tools/castbake.py

Thirty rows a second. Each bone's turn is kept as its turn away from the skeleton's own standing pose (x your right, y ahead, z up), so the left-handed cast is simply its mirror; a finger's is kept from its hand's.
Through your own eyes everything is from the eye as the clip's camera had it - its small kick and nod too - so the hands sit in the view just where they sat in the clip. The hand held (the wand's) is in the
hand's own turns: nothing here ever turns a weapon by itself."""
import sys, numpy as np, castmove as CM, enemymocap as E, casting as K, castscenes as CS, heromocap as HM
ORDER = ['fire', 'lance', 'chain', 'dart', 'sun', 'rift', 'over', 'raise_', 'smear', 'wand']
# where a cast waits while the spell is held ready, where a held one goes round, and how much of your aim's rise the arms take (a hand to the ground or along a blade takes none)
WAIT = dict(fire=.31, lance=.37, chain=.21, dart=.19, sun=.44, rift=.30, over=.90, raise_=.26, smear=.24, wand=.21)
LOOP = dict(chain=(.60, 1.60), sun=(.90, 1.80), wand=(.75, 1.60)); TILT = dict(raise_=0., smear=0., wand=1.)
B3 = ['NPC Spine [Spn0]', 'NPC Spine1 [Spn1]', 'NPC Spine2 [Spn2]', 'NPC Neck [Neck]', 'NPC Head [Head]']; ARM = ['NPC R Clavicle [RClv]', 'NPC R UpperArm [RUar]', 'NPC R Forearm [RLar]', 'NPC R ForearmTwist1 [RLt1]', 'NPC R ForearmTwist2 [RLt2]', 'NPC R Hand [RHnd]']
left = lambda n: n.replace('NPC R ', 'NPC L ').replace('[R', '[L'); FING = [f'NPC R Finger{a}{b} [RF{a}{b}]' for a in range(5) for b in range(3)]
def quat(M): return E.Ro.from_matrix(M).as_quat()
def cut(name):
    """the wand's long look round left out: its hold is a loop here"""
    m = CM.MOVES[name]
    if name != 'wand': return
    a = 1.75; d = m['end'] - a
    for k in ('R', 'L', 'twist', 'lean', 'hip', 'cam'): m[k] = [(r[0] - d if r[0] >= m['end'] else r[0], *r[1:]) for r in m[k]]
    m['len'] -= d; m['end'] -= d; s = m['shake']; m['shake'] = (s[0], s[1] - d, *s[2:]); p = m['point']; m['point'] = (p[0], p[1] - d, *p[2:])
def main():
    CM.LOOK.clear(); A = HM.HERO(); N = list(A.rig.names); ix = {n: i for i, n in enumerate(N)}; blade = K.blade_line(); A.rig.pose({}); G = np.array(A.rig.G); o = ['// written by tools/castbake.py: the casting animations, both views (src/CastPlay.inl plays them)', '#pragma once', '#include <cstdint>', 'namespace castanim', '{']; rows = []
    one = [*ARM[1:], *map(left, ARM[1:])]; three = [*B3, *ARM, *map(left, ARM)]; fing = [*FING, *map(left, FING)]
    for name in ORDER:
        cut(name); m = CM.MOVES[name]; n = int(np.ceil(m['len'] * 30)) + 1; D = {}
        for first in (False, True):
            W, _, lead, cam, act = CM.act(A, name, first, blade if name == 'smear' else None); fr = [min(int(round((lead + min(i / 30, m['len'])) * CM.FPS)), len(W) - 1) for i in range(n)]; T = act.tr
            if not first:
                D['hip'] = np.array([T['hip'][min(int(f * CM.HZ / CM.FPS), T['n'] - 1)] for f in fr]); D['q3'] = np.stack([quat(np.stack([W[f, ix[b], :3, :3] @ G[ix[b], :3, :3].T for f in fr])) for b in three], 1); q = []
                for b in fing: h = ix[ARM[5] if ' R ' in b else left(ARM[5])]; q.append(quat(np.stack([(W[f, h, :3, :3] @ G[h, :3, :3].T).T @ (W[f, ix[b], :3, :3] @ G[ix[b], :3, :3].T) for f in fr])))
                D['qf'] = np.stack(q, 1)
            else:
                at = np.array(CS.SH[name][4], float); C = []
                for f in fr: k = cam[f]; e = act.c + k * [.8, .8, .6]; y = E.nz(at + np.array([k[0] * -9, 0, k[2] * 16 + k[1] * 3]) - e); x = E.nz(np.cross(y, [0, 0, 1.])); C.append((e, np.stack([x, y, np.cross(x, y)], 1)))
                D['q1'] = np.stack([quat(np.stack([c[1].T @ W[f, ix[b], :3, :3] @ G[ix[b], :3, :3].T for f, c in zip(fr, C)])) for b in one], 1); D['p1'] = np.concatenate([np.stack([c[1].T @ (W[f, ix[b], :3, 3] - c[0]) for f, c in zip(fr, C)]) for b in (ARM[5], left(ARM[5]))], 1)
        for k in ('q3', 'q1', 'qf'):
            q = D[k]
            for i in range(1, n): s = np.sign((q[i] * q[i - 1]).sum(-1)); q[i] *= np.where(s == 0, 1, s)[:, None]
            assert np.isfinite(q).all(); worst = np.degrees(2 * np.arccos(np.clip(np.abs((q[1:] * q[:-1]).sum(-1)), -1, 1))).max(); print(name, k, q.shape, 'most a bone turns in a thirtieth: %.0f deg' % worst)
            o.append(f'inline constexpr std::int16_t k{name}_{k}[] = {{' + ','.join(map(str, np.round(q * 32767).astype(int).ravel())) + '};')
        for k in ('hip', 'p1'): o.append(f'inline constexpr std::int16_t k{name}_{k}[] = {{' + ','.join(map(str, np.round(D[k] * 256).astype(int).ravel())) + '};')
        lp = LOOP.get(name, (0, 0)); rows.append('\t{ %d, %.3ff, %.3ff, %.3ff, %.3ff, %.3ff, %.3ff, %.2ff, %s },' % (n, m['len'], WAIT[name], m['beat'], *lp, m.get('end', 0.) if name in LOOP else 0., TILT.get(name, .55), ', '.join(f'k{name}_{k}' for k in ('q3', 'q1', 'qf', 'hip', 'p1'))))
    f_ = lambda v: ', '.join('%.6ff' % x for x in v); q0 = lambda b: f_(quat(G[ix[b], :3, :3]))
    o.append('// (each bone by its name on the right and its other hand\'s, and how it stands)'); o.append('struct Bone { const char* name; const char* other; float stand[4]; float standOther[4]; };'); ot = lambda b: left(b) if ' R ' in b else b.replace('NPC L ', 'NPC R ').replace('[L', '[R')
    for v, L in (('3', three), ('1', one), ('F', fing)): o.append(f'inline constexpr Bone kBones{v}[] = {{'); o += ['\t{ "%s", "%s", { %s }, { %s } },' % (b, ot(b), q0(b), q0(ot(b))) for b in L]; o.append('};')
    h = ix[ARM[5]]; w = ix['WEAPON']; g = CM.GRIP['wand']; M = np.linalg.inv(G[h]) @ G[w]; o.append('// what is held, in its hand: as it stands, and the wand\'s slantwise hold (turn, place)')
    for nm, X in (('kHeld', M), ('kWandHeld', M @ g)): o.append(f'inline constexpr float {nm}[7] = {{ {f_(quat(X[:3, :3]))}, {f_(X[:3, 3])} }};')
    o += ['enum Move : int { ' + ', '.join('k' + x.strip('_').capitalize() for x in ORDER) + ', kMoves };', '// wait: held here while the spell is ready; beat: it leaves the hand; loopA..loopB: gone round while a held one pours, end: let go; tilt: how much of the aim\'s rise the arms take', 'struct Clip { int frames; float len, wait, beat, loopA, loopB, end, tilt; const std::int16_t *q3, *q1, *qf, *hip, *p1; };', 'inline constexpr Clip kClips[] = {', *rows, '};', '}']
    t = '\n'.join(o) + '\n'; (HM.ROOT / 'src/CastAnims.h').write_text(t); print('src/CastAnims.h', len(t) // 1024, 'KB')
if __name__ == '__main__': main()
