"""our own casting animations (Noah, Dec 24: "Our own, first and third person, one style per class, diverse feels"), acted by recorded people (CMU mocap) and laid on Skyrim's own skeleton,
worn by the class in its armour with our own cloth.   PYTHONPATH=tools:tools/hkx python3 tools/casting.py <shot> [still t1,t2..]
  Battle-mage   fast and hard: a step and a straight palm (karate), the great spell wound up on one foot and thrown with both hands
  Necromancer   heavy: down to the ground, and the dead hauled up out of it with both arms
  Alchemist     smooth: tai chi - the poison drawn along the blade, the wand's hand rolled out and held"""
import sys, os, importlib, numpy as np, cv2, math
from PIL import Image
import enemymocap as E, heromocap as HM, clothplay as CP
from enemymocap import HZ, warp, Seq, Zr, sm, layer, ARMS
SETS = CP.SETS; FPS = 60
def still_(a, T=3.): return a.seq('Neutral_ID.npz', 2., 2. + T)
def guard(a, T=6.):
    """standing ready: the idle with the hands up in front, a spell in each"""
    q = still_(a, T); g = a.seq('12_04.bvh', 13.6, 13.6 + .5); g = E.facing(g); hold = Seq(np.repeat(g.Q[20:21], q.T, 0), np.repeat(g.root[20:21], q.T, 0)); q = E.facing(q); return layer(q, hold, ARMS('L') + ARMS('R'), .92)
LEGS = ['Lth', 'Rth', 'Lcf', 'Rcf', 'Lft', 'Rft', 'Ltoe', 'Rtoe']
def square(q, t):
    """turned so his chest faces what he aims at, at the blow"""
    f = E.Ro.from_quat(q.Q[:, E.IX['s2']]).as_matrix()[int(t * HZ), :, 1]; return E.aim(q, np.arctan2(f[0], f[1]))
def tame(s, g, legs, hips, spine, step, sink=1.):
    """the caster holds his ground (the game moves him, not the cast): how much of the recorded step, crouch and bow is kept"""
    o = s.copy(); T = s.T; r = g.Q[60:61]
    for ks, w in ((LEGS, legs), (['hips'], hips), (['s0', 's1'], spine), (['s2'], min(1, spine * 1.12))):
        i = [E.IX[k] for k in ks]; o.Q[:, i] = E.qblend(np.repeat(r[:, i], T, 0), s.Q[:, i], np.full(T, w))
    B = E.Ro.from_quat(o.Q[:, E.IX['s2']]) * E.Ro.from_quat(s.Q[:, E.IX['s2']]).inv()          # the arms and head go with the chest
    for k in ARMS('L') + ARMS('R') + ['nk', 'nk2', 'head']: o.Q[:, E.IX[k]] = ((B if k not in ('head', 'nk2') else E.Slerp([0, 1], E.Ro.from_quat(np.stack([[0, 0, 0, 1.], [0, 0, 0, 1.]])))(np.zeros(T))) * E.Ro.from_quat(s.Q[:, E.IX[k]])).as_quat()
    z0 = g.root[60, 2]; o.root[:, :2] = (s.root[:, :2] - s.root[0, :2]) * step; o.root[:, 2] = z0 + (s.root[:, 2] - s.root[:6, 2].max()) * sink; return o
def level(q, w):
    """the eyes kept on the target: the head's own nod and turn, this much of them"""
    o = q.copy(); T = q.T; I_ = np.tile([0, 0, 0, 1.], (T, 1, 1)); k = E.IX['head']; o.Q[:, [k]] = E.qblend(I_, q.Q[:, [k]], np.full(T, w)); k = E.IX['nk2']; o.Q[:, [k]] = E.qblend(I_, q.Q[:, [k]], np.full(T, .5 + .5 * w)); return o
def lay(G, s, t0, fade, out, tail):
    """the cast laid between two stretches of standing ready, everything facing the same way"""
    c = lambda a, b: Seq(G.Q[int(a * HZ):int(b * HZ)].copy(), G.root[int(a * HZ):int(b * HZ)].copy()); q = E.join(c(0, t0), s, fade); r = c(1., 1. + tail); q = E.join(q, r, out)
    return q
SPEC = dict(      # clip, its span, where the blow is, new timing [(new, old)], legs hips spine step sink, head, in, out, (first hand that opens)
    palm=('135_09.bvh', 5.78, 7.5, .74, [(0, 0), (.16, .24), (.29, .46), (.38, .60), (.50, .76), (.80, 1.15), (1.0, 1.4)], (.42, .60, .85, .30, .35), .35, .18, .40, .40),
    both=('120_03.bvh', 1.95, 4.45, 1.55, [(0, 0), (.30, .42), (.62, .74), (.84, 1.02), (.95, 1.26), (1.12, 1.5), (1.6, 2.0), (1.85, 2.35)], (.40, .50, .40, .28, .42), .10, .26, .55, .97),
    raise_=('120_04.bvh', 10.85, 13.0, .7, [(0, 0), (.30, .34), (.58, .64), (.86, .86), (1.14, 1.08), (1.44, 1.38), (2.0, 1.85), (2.25, 2.1)], (.75, .85, .95, .5, .72), .45, .28, .6, .86),
    coat=('12_04.bvh', 44.6, 49.6, 2.6, [(0, 0), (.28, .9), (.60, 2.0), (1.0, 3.2), (1.45, 4.7)], (.45, .6, .9, .35, .6), .5, .28, .5, .8),
    wand=('12_04.bvh', 36.4, 42.4, 4.2, [(0, 0), (.30, 1.3), (.58, 2.8), (.90, 4.0), (2.3, 5.2), (2.6, 5.9)], (.45, .6, .9, .35, .6), .4, .28, .5, .74))
# the hands: where the fingers point and the palm looks, for the right one (the left mirrored): x right, y ahead, z up. [(seconds from the cast's start, pose)]
HP = dict(cup=((-.30, .80, .30), (-.15, -.10, 1.)), push=((-.08, .42, .90), (0, 1., -.25)), pushr=((-.35, .40, .85), (0, 1., -.25)), back=((-.10, -.25, 1.), (-.1, 1., .2)), low=((-.10, .75, -.62), (-.25, .35, .85)), claw=((-.18, .35, .92), (-.45, -.55, .35)), over=((-.72, .62, -.10), (.05, -.35, -.95)), swept=((.35, .92, .10), (-.10, .10, -1.)), hold=((-.05, .87, -.50), (-1., 0, .10)), show=((.04, .97, -.25), (-1., 0, -.15)))
HANDS = dict(palm=dict(R=[(0, 'cup'), (.24, 'cup'), (.40, 'push'), (.78, 'push'), (1.1, 'cup')], L=[(0, 'cup')]), both=dict(R=[(0, 'cup'), (.12, 'cup'), (.55, 'back'), (.88, 'back'), (1.0, 'pushr'), (1.55, 'pushr'), (1.95, 'cup')]), raise_=dict(R=[(0, 'cup'), (.12, 'cup'), (.62, 'low'), (.90, 'low'), (1.40, 'claw'), (1.95, 'claw'), (2.5, 'cup')]),
    coat=dict(L=[(0, 'cup'), (.1, 'cup'), (.42, 'over'), (.70, 'over'), (1.05, 'swept'), (1.3, 'swept'), (1.7, 'cup')], R=[(0, 'hold'), (.1, 'hold'), (.45, 'show'), (1.15, 'show'), (1.55, 'hold')]), wand=dict(L=[(0, 'cup')], R=[(0, 'hold')]))
HANDS['both']['L'] = HANDS['both']['R']; HANDS['raise_']['L'] = HANDS['raise_']['R']
CURL = dict(cup=24, push=-20, pushr=-20, back=4, low=38, claw=42, over=-12, swept=-16, hold=66, show=66)
def hands(a, q, name, t0):
    """the wrists turned to the palm poses, eased from one to the next; -> curls"""
    a.rig.pose({}); o = q.copy(); T = q.T; t = np.arange(T) / HZ - t0; cu = np.full((T, 2), 66.)
    fr = lambda al, pa: (lambda x, z: np.stack([x, z, np.cross(x, z)], 1))(E.nz(np.asarray(al, float)), E.nz(np.asarray(pa, float) - E.nz(np.asarray(al, float)) * (np.asarray(pa, float) @ E.nz(np.asarray(al, float)))))
    for h, S in enumerate('LR'):
        ks = HANDS[name][S]
        if not ks: continue
        g = a.rig.G; b = a.rig.b; A0 = fr(g[b[S + 'f'][2][0]][:3, 3] - g[b[S + 'hd']][:3, 3], a.rig.palm[S]); m = np.array([1 if S == 'R' else -1, 1, 1.]); R = [E.Ro.from_matrix(fr(np.array(HP[k][0]) * m, np.array(HP[k][1]) * m) @ A0.T).as_quat() for _, k in ks]; Q = np.tile(R[0], (T, 1)); cv = np.full(T, float(CURL[ks[0][1]]))
        for i in range(1, len(ks)): w = sm((t - ks[i - 1][0]) / (ks[i][0] - ks[i - 1][0])); Q = E.qmix(Q[:, None], np.tile(R[i], (T, 1, 1)), w[:, None])[:, 0]; cv = cv * (1 - w) + CURL[ks[i][1]] * w
        f = o.Q[:, E.IX[S + 'fa']]; o.Q[:, E.IX[S + 'hd']] = E.qmix(f[:, None], Q[:, None], np.full((T, 1), .86))[:, 0]; cu[:, h] = cv
    return o, cu
def aside(q, deg):
    """the right arm carried out to his own side"""
    o = q.copy(); r = E.Ro.from_euler('z', -deg, degrees=True)
    for k in ('ua', 'fa', 'hd'): o.Q[:, E.IX['R' + k]] = (r * E.Ro.from_quat(o.Q[:, E.IX['R' + k]])).as_quat()
    return o
def mk(a, name):
    """-> (Seq, when it leaves the hand)"""
    G = E.facing(guard(a, 7.)); f, t0, t1, tb, kn, tm, hd, fi, fo, bt = SPEC[name]; s = square(a.seq(f, t0, t1), tb); s = warp(s, kn); s = level(tame(s, G, *tm), hd); s = s if name != 'x' else s; s = layer(s, Seq(np.repeat(G.Q[60:61], s.T, 0), np.repeat(G.root[60:61], s.T, 0)), ARMS('L'), .78) if name in ('palm', 'wand') else s; s = aside(s, 17.) if name == 'wand' else s; q, cu = hands(a, lay(G, s, .8, fi, fo, 1.7), name, .8 - fi); return q, .8 - fi + bt, cu
class Hero:
    """one class in its armour, as glpreview's scenes draw it"""
    def __init__(s, set_, name, first=False, warm=60):
        import doomshouts as D
        importlib.import_module(SETS[set_]); import doomarmour as DA; from pathlib import Path
        import castmove as CM; s.A = HM.HERO(); s.keyed = name in CM.MOVES; s.lead = 0
        if s.keyed: W, s.beat, s.lead, s.kick, s.act = CM.act(s.A, name, first, blade_line() if name == 'smear' else None)
        else: q, s.beat, cu = mk(s.A, name); s.play = E.Play(s.A, q, curl=cu, flex=(4, 4), v0=40); W = s.play.W[::HZ // FPS]
        s.names = s.A.rig.names; s.W = W; (s.stroke() if name == 'coat' else None); s.M = np.einsum('fnij,njk->fnik', W, s.A.rig.inv); s.T = len(W) / FPS
        K = DA.CLOTH; s.G = CP.run(K, s.names, s.M, tag='cast'); ix = {n: i for i, n in enumerate(s.names)}; s.ix = ix
        s.first = first; s.off = np.array([0, 16., 15.]) if first and not s.keyed else np.zeros(3)      # (the first-person arms ride higher and further out than a man's own do, as Skyrim's do)
        s.eyes = np.array([s.eye(i) for i in range(len(W))])
        for m in (s.M, s.W, s.G): m[..., :3, 3] += s.off
        rig = DA.Rig('m'); geo = DA.geometry('m', 1); s.col = np.array([ix[n] for n in rig.names]); s.O = []
        import armview as A, glpreview as GL; s.GL = GL; GL.C.__enter__()
        load = lambda p: GL.tex(p)
        def put(V, F, UV, N, tex, nrm, w4, b4, grid, rough): I = np.asarray(F).reshape(-1); s.O.append(dict(V=V, N=N, UV=UV, I=I, w=w4, b=b4, grid=grid, tex=tex, nrm=nrm, rough=rough, buf=None))
        def top(q): b = np.argsort(-q, 1)[:, :4]; w = np.take_along_axis(q, b, 1); return w / w.sum(1, keepdims=True), b
        TT = {pc: (load(DA.W / f'{pc}_d.png'), load(DA.W / f'{pc}_n.png')) for pc in DA.SHEETS}
        if first:
            up = []   # (the sleeve above the bracer as the game's own first-person cuirass has it: doomarmour's 1p, cut at the shoulder)
            for g in geo:
                if g['name'] in ('sleeve', 'sleeve_r'): k = g['V'][:, 2] < 101; f = np.asarray(g['F']).reshape(-1, 3); f = f[k[f].all(1)]; u = np.unique(f); r = np.zeros(len(k), int); r[u] = np.arange(len(u)); up.append(dict(g, V=g['V'][u], UV=g['UV'][u], N=g['N'][u], F=r[f], still=True))
            geo = [dict(g) for g in geo if g['piece'] == 'gauntlets' or g['name'].startswith(('finger', 'handplate'))] + up
        under = first
        for g in geo: w, b = top(rig.weigh(g, g['V'])); cw = None if g.get('still') else K.cloth(g['name'], g['V']); put(g['V'], g['F'], g['UV'], g['N'], *TT[g['piece']], w, b, (cw[1], cw[2], cw[0]) if cw else None, .35)
        hv, hf, hu, hn, hi = DA.hands('m'); Wt, nm = DA.hand_weights('m', 1); q_ = np.zeros((len(hv), len(rig.names)))
        for k, n in enumerate(nm): q_[:, rig.ix[n]] += Wt[hi, k]
        w, b = top(q_); put(hv, hf, hu, hn, *TT['gauntlets'], w, b, None, .35)
        if under:            # (the plain dark arm under the bracer, so its end is never seen open)
            import cv2 as _c; r_ = np.random.default_rng(4); nz_ = _c.GaussianBlur(r_.normal(0, 1, (512, 512)).astype(np.float32), (0, 0), 1.2); wv = (np.sin(np.arange(512) * np.pi / 4)[None] * np.sin(np.arange(512) * np.pi / 4)[:, None]); im = np.clip(np.array(dict(mage=(9, 12, 22), necro=(13, 10, 15), alch=(14, 15, 11), doom=(9, 9, 10))[set_]) * (1 + .12 * nz_[..., None] / nz_.std() + .16 * wv[..., None]), 0, 255).astype(np.uint8); Image.fromarray(im).save(f'/tmp/undercloth_{set_}.png')
            n_, m_ = 40, 26; gi = np.arange(n_ * (m_ + 1)).reshape(n_, m_ + 1); s.tube = dict(n=n_, m=m_, F=np.stack([gi[:-1, :-1], gi[1:, :-1], gi[1:, 1:], gi[:-1, :-1], gi[1:, 1:], gi[:-1, 1:]], -1).reshape(-1), tex=load(f'/tmp/undercloth_{set_}.png'), buf={})
        if not first:
            for V, F, UV in DA.skin_shapes(DA.ROOT / 'build/vanilla/meshes/actors/character/character assets/malehead.nif').values(): q_ = np.zeros((len(V), len(rig.names))); q_[:, rig.ix['NPC Head [Head]']] = 1; w, b = top(q_); put(V, F, UV, A.normals(V, F), load(DA.ROOT / 'build/ngt/g/MaleHead.dds'), None, w, b, None, .15)
        s.first = first; s.kk = [g['name'] for g in geo]
    def stroke(s):
        """the free hand really drawn up the blade, a finger's breadth off it, from the guard to the point"""
        rig, b = s.A.rig, s.A.rig.b; W = s.W; iw = s.names.index('WEAPON'); L1, L2 = (np.linalg.norm(rig.G[b['L' + x]][:3, 3] - rig.G[b['L' + y]][:3, 3]) for x, y in (('fa', 'ua'), ('hd', 'fa'))); kids = lambda r: [i for i in range(len(rig.par)) if s.play.under(i, r)]; ku, kf, kh = kids(b['Lua']), kids(b['Lfa']), kids(b['Lhd'])
        for f in range(len(W)):
            t = f / FPS; w = float(sm((t - (s.beat - .62)) / .32) * (1 - sm((t - (s.beat + .52)) / .40)))
            if w <= 0: continue
            u = float(np.clip((t - (s.beat - .30)) / .75, 0, 1)); u = u * u * (3 - 2 * u); M = W[f]; g = M[iw]; y = 13 + 27 * u; tg = g[:3, :3] @ np.array([-2.5 + 7 * u * u, y, 0]) + g[:3, 3]; c = M[b['s2'], :3, 3]; out = E.nz((c - tg) * [1, 1, .1]); tg = tg + out * 6.5 + np.array([-6., -1, -1.5]); o, e0, h0 = M[b['Lua'], :3, 3].copy(), M[b['Lfa'], :3, 3].copy(), M[b['Lhd'], :3, 3].copy(); tg = h0 + (tg - h0) * w
            v = tg - o; L = min(np.linalg.norm(v), (L1 + L2) * .985); d = E.nz(v); pp = (e0 - o) + np.array([-3., -3, -4]) * w; pp = E.nz(pp - d * (pp @ d)); ca = np.clip((L1 * L1 + L * L - L2 * L2) / (2 * L1 * L), -1, 1); e1 = o + d * L1 * ca + pp * L1 * np.sqrt(1 - ca * ca); h1 = o + d * L
            A, B = E.arc(e0 - o, e1 - o), E.arc(h0 - e0, h1 - e1)
            for i in ku:
                if i in kh: R, p0, p1 = np.eye(3), h0, h1
                elif i in kf: R, p0, p1 = B, e0, e1
                else: R, p0, p1 = A, o, o
                M[i, :3, 3] = p1 + R @ (M[i, :3, 3] - p0); M[i, :3, :3] = R @ M[i, :3, :3]
    def solids(s, f, tint=(.62, .62, .66)):
        C = s.GL.C; M, G = s.M[f], s.G[f]; o = []
        for q in s.O:
            m = M[s.col[q['b']]]; X = np.einsum('ni,nijk,nk->nj', q['w'], m[..., :3, :], np.c_[q['V'], np.ones(len(q['V']))]); Y = np.einsum('ni,nijk,nk->nj', q['w'], m[..., :3, :3], q['N'])
            if q['grid']: gi, gw, h = q['grid']; mg = G[gi]; X = X * (1 - h[:, None]) + np.einsum('ni,nijk,nk->nj', gw, mg[..., :3, :], np.c_[q['V'], np.ones(len(q['V']))]) * h[:, None]; Y = Y * (1 - h[:, None]) + np.einsum('ni,nijk,nk->nj', gw, mg[..., :3, :3], q['N']) * h[:, None]
            Y = np.nan_to_num(Y / (np.linalg.norm(Y, axis=1, keepdims=True) + 1e-9)); a = np.c_[X, q['UV'], np.ones((len(X), 4)), Y].astype('f4')
            if q['buf'] is None: q['buf'] = C.buffer(a.tobytes()); q['va'] = C.vertex_array(s.GL.LIT, [(q['buf'], '3f 2f 4f 3f', 'p', 'uv', 'c', 'n')], C.buffer(q['I'].astype('i4').tobytes()))
            else: q['buf'].write(a.tobytes())
            o.append((q['va'], q['tex'], tint, np.eye(4), q['rough'], *([q['nrm']] if q['nrm'] else [])))
        if s.first:          # (from inside the bracer, round the elbow and off below the view)
            import castmove as CM; V_ = CM.looked(s.act.name, f / FPS - s.lead) if s.keyed else np.eye(3); T = s.tube; n, m_ = T['n'], T['m']; b = s.A.rig.b; u = np.linspace(0, 1, n); th = np.linspace(0, 2 * np.pi, m_ + 1)
            for S, sg in (('L', -1), ('R', 1)):
                E_, H_ = s.W[f, b[S + 'fa'], :3, 3], s.W[f, b[S + 'hd'], :3, 3]; A_ = E_ + (H_ - E_) * .62; Z_ = s.eyes[f] + V_ @ [sg * 21, -34, -44]; B_ = Z_ + (E_ - Z_) * .30 + [0, 0, -4]; P0, P1, P2, P3 = A_, E_ + (E_ - A_) * 1.5, B_, Z_; C_ = ((1 - u) ** 3)[:, None] * P0 + (3 * u * (1 - u) ** 2)[:, None] * P1 + (3 * u * u * (1 - u))[:, None] * P2 + (u ** 3)[:, None] * P3; D_ = E.nz(np.gradient(C_, axis=0)); e1 = E.nz(np.cross(D_, [1., 0, .2])); e2 = np.cross(D_, e1); rr = np.interp(u, [0, .15, .27, .5, 1], [1.2, 2.0, 4.5, 5.5, 6.2] if s.keyed else [2.9, 3.55, 4.1, 4.7, 6.2]) + .16 * np.sin(u * 60) * np.exp(-((u - .42) / .16) ** 2)
                N_ = e1[:, None] * np.cos(th)[None, :, None] + e2[:, None] * np.sin(th)[None, :, None]; X = C_[:, None] + N_ * rr[:, None, None]; uv = np.stack(np.broadcast_arrays(th[None] / np.pi, u[:, None] * 4), -1); a = np.concatenate([X, uv, np.ones((*X.shape[:2], 4)), N_], -1).reshape(-1, 12).astype('f4')
                if S not in T['buf']: bf = C.buffer(a.tobytes()); T['buf'][S] = (bf, C.vertex_array(s.GL.LIT, [(bf, '3f 2f 4f 3f', 'p', 'uv', 'c', 'n')], C.buffer(T['F'].astype('i4').tobytes())))
                else: T['buf'][S][0].write(a.tobytes())
                o.append((T['buf'][S][1], T['tex'], tuple(x * (.42 if s.keyed else 1) for x in tint), np.eye(4), .05))
        return o
    def bone(s, f, n): return s.W[f][next(i for i, x in enumerate(s.names) if n in x)]
    def palm(s, f, S):
        """the middle of the cupped hand, and which way it faces"""
        i = s.A.rig.b[S + 'hd']; m = s.M[f, i]; b = s.A.rig; mid = (b.G[b.b[S + 'f'][2][0]][:3, 3] + b.G[b.b[S + 'hd']][:3, 3]) / 2 + b.palm[S] * 3.6 + (b.G[b.b[S + 'f'][2][0]][:3, 3] - b.G[b.b[S + 'hd']][:3, 3]) * .28; return m[:3, :3] @ mid + m[:3, 3], m[:3, :3] @ b.palm[S]
    def eye(s, f):
        i = s.A.rig.b['head']; return s.M[f, i, :3, :3] @ (s.A.rig.G[i][:3, 3] + [0, 6.5, 6.]) + s.M[f, i, :3, 3]
FIRE, FROST, VL = np.array([1., .46, .13]), np.array([.34, .66, 1.]), np.array([.52, .20, 1.])
SIX = [(.62, .05, .06), (.78, .72, .16), (1., .42, .10), (.62, .10, .42), (.22, .75, .82), (.95, .18, .70)]     # (bleed, weakness, fire oil, drain, paralysis, frenzy)
def weapon(GL, key):
    """a remade weapon off its own game model, for these scenes"""
    import subprocess; from PIL import Image; ROOT = HM.ROOT; ob = f'/tmp/{key}.obj'; subprocess.run(['/home/claude/tools/nifobj', str(ROOT / f'build/remake/{key}/game.nif'), ob], capture_output=True); V, T, G, cur = [], [], {}, None
    for l in open(ob):
        w = l.split()
        if not w: continue
        if w[0] == 'v': V.append(w[1:4])
        elif w[0] == 'vt': T.append(w[1:3])
        elif w[0] == 'usemtl': cur = G.setdefault(w[1], [])
        elif w[0] == 'f': cur.append([[int(z) if z else 1 for z in x.split('/')[:2]] for x in w[1:4]])
    V, T = np.array(V, float), np.array(T, float); o = []; tx = ROOT / 'assets/fx/Textures'
    for k, f in G.items():
        if not f or '_d' not in k.lower() or 'glass' in k.lower(): continue
        c = [x for x in tx.rglob('*') if x.name.lower() == k.lower().split('\\')[-1] or x.name.lower() == k.lower().split('/')[-1] + '.dds' or x.stem.lower() == k.lower().split('\\')[-1].replace('.dds', '')]
        if not c: print('no texture for', k); continue
        im = lambda q: (lambda a: a[:: max(1, a.shape[0] // 2048), :: max(1, a.shape[1] // 2048)])(np.array(Image.open(q).convert('RGB'))); f = np.array(f) - 1; P = V[f[..., 0]]; n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); N = np.zeros_like(V); [np.add.at(N, f[:, j, 0], n) for j in range(3)]; N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9; I = f.reshape(-1, 2)
        a = np.c_[V[I[:, 0]], T[I[:, 1]] * [1, -1] + [0, 1], np.ones((len(I), 4)), N[I[:, 0]]].astype('f4'); va = GL.C.vertex_array(GL.LIT, [(GL.C.buffer(a.tobytes()), '3f 2f 4f 3f', 'p', 'uv', 'c', 'n')]); d = im(c[0]); t = f'/tmp/{key}_{len(o)}.png'; Image.fromarray(d).save(t); nn = c[0].with_name(c[0].name.replace('_d.', '_n.')); tn = None
        if nn.exists(): tn = f'/tmp/{key}_{len(o)}n.png'; Image.fromarray(im(nn)).save(tn)
        o.append((va, GL.tex(t), GL.tex(tn) if tn else None))
    return o, V
def arc_of(V, y0=16.):
    """the middle line of a crescent: binned round the circle it lies on"""
    B = V[V[:, 1] > y0]; A = np.c_[2 * B[:, :2], np.ones(len(B))]; c = np.linalg.lstsq(A, (B[:, :2] ** 2).sum(1), rcond=None)[0][:2]; a = np.arctan2(B[:, 1] - c[1], B[:, 0] - c[0]); g = np.sort(a); k = np.argmax(np.diff(np.r_[g, g[0] + 2 * np.pi])); cut = g[k] + 1e-6; a = (a - cut) % (2 * np.pi); e = np.linspace(a.min(), a.max(), 41); P = np.array([B[(a >= e[i]) & (a <= e[i + 1])].mean(0) for i in range(40) if ((a >= e[i]) & (a <= e[i + 1])).sum() > 3]); P = P if P[0, 1] < P[-1, 1] and True else P[::-1]
    u = np.linspace(0, len(P) - 1, 200); return np.stack([np.interp(u, np.arange(len(P)), E.gf(P[:, d], 1.5, mode='nearest')) for d in range(3)], 1)
def blade_line():
    """the sickle's own back edge, guard to point, in the hand's weapon space"""
    import subprocess; ob = '/tmp/sk_line.obj'; subprocess.run(['/home/claude/tools/nifobj', str(HM.ROOT / 'build/remake/sickle/game.nif'), ob], capture_output=True); V = np.array([l.split()[1:4] for l in open(ob) if l.startswith('v ')], float); return arc_of(V)
def held(w, M, tint=(.72, .72, .74)): return [(va, t, tint, M, (.5, .10), *([n] if n else [])) for va, t, n in w]
class Stage:
    """a shot: the caster, and what he casts, filmed from beside him or through his own eyes"""
    def __init__(s, name, set_, move, first, curl=None):
        import doomshouts as D
        s.D = D; s.R = D.Run(name); s.H = Hero(set_, move, first); s.first = first; s.G = s.R.G; s.B = s.H.beat
    def fr(s, t): return int(np.clip(t * FPS, 0, len(s.H.W) - 1))
    def cam(s, t, aim, fov_lock=None):
        """the eyes: they ride with the head, but look where he aims"""
        H = s.H
        if H.keyed: import castmove as CM; q = H.kick[s.fr(t)]; c = H.act.c; V = CM.looked(H.act.name, s.fr(t) / FPS - H.lead); s.R.sc.look(c + V @ (q * [.8, .8, .6]), c + V @ (aim + np.array([q[0] * -9, 0, q[2] * 16 + q[1] * 3]) - c)); return
        k = [s.fr(t + d) for d in (-.10, -.05, 0, .05, .10)]; e = np.mean([H.eyes[i] for i in k], 0); e0 = H.eyes[s.fr(.4)]; e = e0 + (e - e0) * [.4, .9, .6]; s.R.sc.look(e + [0, 1.5, 0], aim)
def go(name, set_, move, first, title, cap, build, speed=1., t0=.42, t1=None, eye=None, at=None, fov=46):
    S = Stage(name, set_, move, first); G, R, H = S.G, S.R, S.H; sc = G.Scene(eye or (0, 0, 120), at or (0, 200, 90), 62 if first else fov); R.start(sc, t0, 5); step, draw = build(S)
    def dr(t, so, fx_, li, sh):
        if first: S.cam(t, np.array(at, float))
        f = S.fr(t); so += H.solids(f); c = H.W[f][H.A.rig.b['com']][:3, 3]; sh.append((c[0], c[1], 40, .75)); draw(t, f, so, fx_, li, sh)
    R.play(title, cap, speed, t1 or H.T - .3, step, dr); R.reel.end()
def fireball(S):
    import magespells as MS; G, R, H = S.G, S.R, S.H; ball, cast, fl, bl, rg, gd, orb = (G.Model(n) for n in ('fire_ball', 'fire_cast', 'fire_flash', 'fire_bloom', 'fire_ring', 'fire_ground', 'hand_fire')); Z = [G.zombie(a, i + 1) for i, a in enumerate((35, 20))]; st = [np.array([0, 470., 0]), np.array([115, 560., 0])]
    p0, _ = H.palm(S.fr(S.B), 'R'); p0 = p0 + [0, 6, 0]; hit = st[0] + [0, -16, 72]; d = (hit - p0) / np.linalg.norm(hit - p0); T0 = S.B; TH = T0 + np.linalg.norm(hit - p0) / 1500.; s = {}
    def step(t, dt):
        if R.at('c', T0 - .16): R.reel.snd('fire_cast_1', 1.)
        for h in 'LR': R.P.emit(orb.ps, G.trs(H.palm(S.fr(t), h)[0], None, .8), 0, dt * .6)
        if T0 <= t < TH: a = t * 9; s['M'] = G.trs(p0 + d * 1500 * (t - T0), G.facing(d) @ np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]]), (.9 if not S.first else .30 + .5 * min(1, (t - T0) / .2)) + .35 * min(1, (t - T0) / .12)); R.P.emit(ball.ps, s['M'], 0, dt, attach=lambda: s['M'])
        if R.at('f', T0): R.ev.append((t, .006, 9)); R.reel.snd('fire_fly', .7)
        if R.at('h', TH): R.P.b = [b for b in R.P.b if b[6]['name'] not in ('PSYS_burn', 'PSYS_soot', 'PSYS_spark')]; MS.once(R, 'fire_burst', G.trs(hit * [1, 1, 0])); R.S.append(G.Stones(hit * [1, 1, 0], 330, 5)); R.ev += [(t, .030, 5)]; R.reel.snd('fire_blast_1', 1.)
    def draw(t, f, so, fx_, li, sh):
        for h in 'LR':
            p, n = H.palm(f, h); a = t - T0; k = 1. if h == 'L' or a < -.35 else 1 + .7 * max(0, 1 + a / .35) if a < 0 else max(0, min(1, (a - .5) / .5)); (fx_.append((orb, G.trs(p, G.rotz(t * .6), .85 * k), t, min(1, k), {'Orb': np.eye(4)})) if k > .02 else None); li.append((p, FIRE * 1.7 * k))
        q = G.grown(t, T0 - .02, .22, .35, 1.0)
        if q: fx_.append((cast, G.trs(p0, G.facing(d), q[0] * (.55 if S.first else 1)), t, q[1], None)); li.append((p0, FIRE * 5 * q[1]))
        if T0 <= t < TH and 'M' in s: fx_.append((ball, s['M'], t, 1., None)); li.append((s['M'][:3, 3], FIRE * 5.5))
        a = t - TH; g0 = hit * [1, 1, 0]
        if a >= 0:
            for m, b0, life, x, y, pt, e in ((fl, 0, .20, .30, 1.15, hit, 1.), (bl, 0, .62, .22, 1.12, g0, 1.5), (rg, .03, .55, .16, 1.1, g0, 1.8)):
                q = G.grown(a, b0, life, x, y)
                if q: fx_.append((m, G.trs(pt, None, q[0]), t, min(1, q[1] * e), None))
            li.append((hit + [0, -60, 40], FIRE * 11 * np.exp(-a * 5))); e = 1 - (1 - np.clip(a / .13, 0, 1)) ** 3; fx_.append((gd, G.trs(g0, None, .05 + .95 * e), t, np.exp(-a * 1.3), None))
        for i, (z, p) in enumerate(zip(Z, st)): y, ln = R.wander(i, t); R.zed(so, sh, z, p + [y, 0, 0], np.pi, TH + .015 * i, p - hit if i else np.array([.1, 1, 0]), (300, 210)[i], (330, 270)[i], ln, t)
    return step, draw
def overcharge(S):
    import magespells as MS; G, R, H = S.G, S.R, S.H; N = ('over_draw_fire', 'over_draw_frost', 'over_helix_fire', 'over_helix_frost', 'over_wheel_fire', 'over_wheel_frost', 'over_knot', 'over_flash', 'fire_ball', 'ice_lance', 'fire_flash', 'fire_bloom', 'fire_ring', 'fire_ground', 'ice_flash', 'hand_fire', 'hand_frost'); m_ = {n: G.Model(n) for n in N}; Z = [G.zombie(a, i + 1) for i, a in enumerate((35, 20, 50))]; st = [np.array(p, float) for p in ([0, 680, 0], [-130, 740, 0], [130, 760, 0])]
    TF = S.B; T0 = TF - .85; f1 = S.fr(TF + .03); K1 = np.array([2., 74, 106]) if S.first else np.array([0, 66., 98]); KY = H.keyed; mid = lambda f: (H.palm(f, 'L')[0] + H.palm(f, 'R')[0]) / 2; K1 = mid(S.fr(TF + .02)) + [0, 6, 1] if KY else K1; z_ = .24 if S.first else 1.; hit = st[0] + [0, -16, 74]; d = (hit - K1) / np.linalg.norm(hit - K1); TH = TF + np.linalg.norm(hit - K1) / 1500.; s = {}
    mid = lambda f: (H.palm(f, 'L')[0] + H.palm(f, 'R')[0]) / 2
    def step(t, dt):
        if R.at('c', T0): R.reel.snd('over_charge', 1.)
        if R.at('f', TF): R.reel.snd('over_loose', 1.); R.ev.append((t, .018, 7))
        for h, n in (('L', 'hand_fire'), ('R', 'hand_frost')): R.P.emit(m_[n].ps, G.trs(H.palm(S.fr(t), h)[0], None, .8), 0, dt * (.6 if t < TF or t > TF + .8 else 0))
        if TF <= t < TH:
            p = K1 + d * 1500 * (t - TF); s['M'] = G.trs(p, G.facing(d), 1. if not (KY and S.first) else .26 + .74 * min(1, (t - TF) / .22)); a = t * 15
            for n, w in (('fire_ball', 0.), ('ice_lance', np.pi)): o = G.facing(d) @ np.array([np.cos(a + w) * 13, 0, np.sin(a + w) * 13]); R.P.emit(m_[n].ps, G.trs(p + o, G.facing(d), 1.), 0, dt * .8)
        if R.at('h', TH): g0 = hit * [1, 1, 0]; R.P.b = [b for b in R.P.b if b[6]['name'] not in ('PSYS_burn', 'PSYS_soot', 'PSYS_spark', 'PSYS_trail')]; MS.once(R, 'fire_burst', G.trs(g0, None, 1.15), .8); MS.once(R, 'ice_shatter', G.trs(g0, None, 1.3), .8); MS.once(R, 'over_steam', G.trs(g0)); R.S += [G.Stones(g0, 360, 5), G.Stones(g0, 460, 6)]; R.ev += [(t, .045, 4)]; R.reel.snd('over_blast', 1.)
    def draw(t, f, so, fx_, li, sh):
        u = np.clip((t - T0) / (TF - T0), 0, 1); a = t - TH; P = {h: H.palm(f, h)[0] for h in 'LR'}; k = K1 - [0, 9 * np.sin(u * np.pi), 0] if not KY else mid(f) + [0, 1.5, 0]
        for h, n, c in (('L', 'hand_fire', FIRE), ('R', 'hand_frost', FROST)):
            z = 1. if t < TF else max(0, min(1, (t - TF - .8) / .5)); (fx_.append((m_[n], G.trs(P[h], G.rotz(t * .6), .85 * z), t, z, {'Orb': np.eye(4)})) if z > .02 else None); li.append((P[h], c * 1.8 * z))
        if T0 - .05 < t < TF:
            q = min(1, (t - T0 + .05) / .25)
            for n, h, c, w in (('over_draw_fire', 'L', FIRE, 1), ('over_draw_frost', 'R', FROST, -1)): L_ = np.linalg.norm(k - P[h]); fx_.append((m_[n], G.trs(P[h], G.facing((k - P[h]) / L_)) @ np.diag([z_, L_ / 100, z_, 1.]) @ MS.roll(t * 7 * w), t * (1 + 2 * u), q, None)); li.append((P[h], c * 3 * q))
            for n, w in (('fire_ball', 0.), ('ice_lance', np.pi)): rr = (14 * (1 - u) ** .7 + 7) * z_; an = t * (9 + 16 * u) + w; fx_.append((m_[n], G.trs(k + [np.cos(an) * rr, 0, np.sin(an) * rr], G.facing(d), (.16 + .30 * u) * z_), t, .9 * q, None))
            fx_.append((m_['over_knot'], G.trs(k, G.rotz(t * 5), (.2 + .7 * u ** 2) * z_), t, q * (.4 + u), None)); li.append((k, (FIRE + FROST) * 4 * u * q))
        if TF <= t < TH and 'M' in s:
            an = t * 15; gr = min(1, (t - TF) / .12)
            for n, hx, w in (('fire_ball', 'over_helix_fire', 0.), ('ice_lance', 'over_helix_frost', np.pi)): o = np.array([np.cos(an + w) * 13, 0, np.sin(an + w) * 13]); fx_.append((m_[n], s['M'] @ G.trs(o * z_, None, (.62 + .3 * gr) * z_), t, .9, None)); fx_.append((m_[hx], s['M'] @ MS.roll(-(an + w)) @ np.diag([1, .2 + .8 * gr, 1, 1.]), t, 1., None))
            li.append((s['M'][:3, 3], (FIRE + FROST) * 4.5))
        g0 = hit * [1, 1, 0]
        if a >= 0:
            for n, b0, life, b, e_, pt, R_ in (('over_flash', 0, .14, 1.0, 1.4, hit, None), ('fire_flash', 0, .2, 1.4, 1., hit, None), ('ice_flash', .01, .24, 2.1, 1.2, hit, G.facing(d)), ('over_wheel_fire', .0, .34, 1.35, 1.1, hit, G.facing(d)), ('over_wheel_frost', .04, .38, 1.5, 1.2, hit, G.facing(d)), ('fire_bloom', .02, .66, 1.32, 1., g0, None), ('fire_ring', .05, .6, 1.38, 1., g0, None)):
                q = G.grown(a, b0, life, .16, b)
                if q: fx_.append((m_[n], G.trs(pt, R_, q[0]), t, min(1, q[1] * 1.5) ** 1.2 * e_, None))
            li.append((hit + [0, -80, 60], (FIRE * 14 + FROST * 9) * np.exp(-a * 6))); e = 1 - (1 - np.clip(a / .13, 0, 1)) ** 3; fx_.append((m_['fire_ground'], G.trs(g0, None, .05 + 1.2 * e), t, max(np.exp(-a * 1.2), .15), None))
        for i, (z, p) in enumerate(zip(Z, st)): y, ln = R.wander(i, t); R.zed(so, sh, z, p + [y, 0, 0], np.pi, TH + .015 * i, p - hit if i else np.array([.1, 1, 0]), (330, 260, 250)[i], (380, 330, 340)[i], ln, t)
    return step, draw
def grave(S):
    import magespells as MS; G, R, H = S.G, S.R, S.H; gd, gf, gm, orb = (G.Model(n) for n in ('grave_ground', 'grave_fire', 'grave_mound', 'hand_void')); mist = S.D.G_PS(R, 'grave_mist'); z = G.zombie(40, 1); p = np.array([6., 235, 0]); T = S.B - .02; climb = lambda a: np.interp(a, [0, .16, .40, .52, .95, 1.10, 1.45], [0, .22, .40, .43, .86, .90, 1.])
    def step(t, dt):
        if R.at('s', T - .26): R.reel.snd('necro_grave_1', 1.)
        if R.at('b', T): MS.once(R, 'grave_burst', G.trs(p)); R.S.append(G.Stones(p, 300, 3)); R.ev.append((t, .014, 7))
        if R.at('c', T + .62): R.S.append(G.Stones(p, 170, 13)); R.ev.append((t, .006, 9))
        if T < t < T + 1.7: R.P.emit(mist, G.trs(p), 0, dt)
        for h in 'LR': R.P.emit(orb.ps, G.trs(H.palm(S.fr(t), h)[0], None, .8), 0, dt * .6)
    def draw(t, f, so, fx_, li, sh):
        a = t - T; k = 1 + .5 * np.clip(1 + a / .5, 0, 1) * np.clip(1.5 - a, 0, 1)
        for h in 'LR': q, n = H.palm(f, h); fx_.append((orb, G.trs(q, G.rotz(t * .6), .85 * k), t, 1., {'Orb': np.eye(4)})); li.append((q, VL * .9 * k))
        if a < -.22: return
        e = 1 - (1 - np.clip((a + .22) / .24, 0, 1)) ** 3; fx_.append((gd, G.trs(p, None, .05 + .95 * e), t, .17 * np.exp(-max(0, a) * 1.1) + .05, None)); w = np.clip((a + .02) / .2, 0, 1) * np.clip((1.9 - a) / .8, 0, 1); li.append((p + [0, -30, 34], VL * (1.6 * w + 3 * np.exp(-max(0, a) * 7) * (a > 0)))); (fx_.append((gf, G.trs(p) @ np.diag([1, 1, .1 + .9 * w, 1.]), t, .36 * w, None)) if w > 0 else None); m = np.clip(a / .12, 0, 1)
        if m > 0: fx_.append((gm, G.trs(p), t, 1., {q: G.trs(n * [.55 + .45 * m, .55 + .45 * m, 1], G.rotz(j), .3 + .7 * m) for j, (q, n) in enumerate(gm.nodes.items())})); hh = climb(a); lean = -.62 * np.sin(np.pi * np.clip(hh, 0, 1)); y, l0 = R.wander(0, t); R.zed(so, sh, z, p + [3 * np.sin(a * 9) * (1 - hh) + y * hh, 10 * (1 - hh), -138 * (1 - hh)], .16 * np.sin(a * 8) * (1 - hh) + .15, None, None, 0, 0, lean + l0 * hh, t)
    return step, draw
def wmat(H, f): i = next(i for i, x in enumerate(H.names) if x == 'WEAPON'); return H.W[f][i]
def braid():
    """the Catalyst Wand's six poisons wound into one, for the held cast (the approved beam's idea: a hot thread, six streams round it)"""
    import voidlook as V; from voidlook import tube, f2, WHITE, WISP, FIL
    L = []; t = np.linspace(0, 1, 90); f = np.clip(np.minimum(t / .06, 1), 0, 1); L.append(f'shape Hot tex={WHITE} color=1,.95,.88,1 scale=.9 blend=add falloff=1'); tube(L, np.c_[0 * t, 400 * t, 0 * t], .34 + 0 * t, f, lambda i, q: (.5, .5), 8)
    for k, c in enumerate(SIX):
        a = 2 * np.pi * (k / 6 + 6.5 * t); r = 2.3 * (.12 + .88 * np.clip(t / .05, 0, 1)) * (1 + .12 * np.sin(t * 31 + k)); C = np.c_[np.cos(a) * r, 400 * t, np.sin(a) * r]; c2 = np.array(c) / max(c)
        L.append(f'shape Str{k} tex={WISP if k % 2 else FIL} color={f2(tuple(c2))},1 scale=1.5 blend=add falloff=1 vscroll={.32 + .05 * k} pulse={.23 + .035 * k},.75,1.15'); tube(L, C, 1.05 + .25 * np.sin(t * 40 + k * 2), f, lambda i, q, k=k: (q + k * .17, -t[i] * 14), 10)
    V.fx('cast_braid', L, [])
def tinted(m, c):
    c = np.array(c, float); c = c / c.max()
    for h in m.sh: g = max(h['col'][:3]); h['col'] = (*(c * g * .9 + .1 * g), 1.) if h['o'].get('blend') != 'opaque' else (*(c * .12), 1.); 
    return m
def coat(S):
    import magehands as MH; G, R, H = S.G, S.R, S.H; w, V = weapon(G, 'sickle'); col = np.array([1., .10, .08]); orb = tinted(G.Model('hand_sun'), col); T = S.B; blade = V[V[:, 1] > np.percentile(V[:, 1], 45)]; blade = blade[np.random.default_rng(2).choice(len(blade), 900)]; o = np.argsort(blade[:, 1]); blade = blade[o]; from voidlook import sysd
    s = {}
    def at(t): return float(np.clip((t - (T - .30)) / .75, 0, 1))
    def step(t, dt):
        f = S.fr(t); u = at(t); R.P.emit([dict(q, tint=[1., .16, .12]) for q in orb.ps], G.trs(H.palm(f, 'L')[0], None, .7), 0, dt * .8 * (u < 1))
        if u > 0: n = max(8, int(900 * u)); M = wmat(H, f); lo = max(0, n - 160) if u < 1 else 0; P = blade[lo:n]; R.P.emit([sysd('PSYS_coat', 'mote', P[::4], 26 if u < 1 else 14, (.9, .3), (.05, .02), (4, 2), -9, (1., .14, .10), 1.0, 2.0, fade=(.2, .5), scale=(1, .4))], M, 0, dt)
        if R.at('c', T - .34): R.reel.snd('necro_mark', .0) if 0 else None
    def draw(t, f, so, fx_, li, sh):
        u = at(t); M = wmat(H, f); so += held(w, M); p, n = H.palm(f, 'L'); k = max(0, 1 - max(0, t - T - .5) / .4) if t < H.T - 1 else 0; k = max(k, np.clip((t - T - 1.1) / .4, 0, 1)); fx_.append((orb, G.trs(p, G.rotz(t * .6), .8 * k + .01), t, k, {'Orb': np.eye(4)})); li.append((p, col * .8 * k))
        if u > 0: q = M[:3, :3] @ blade[int(899 * u)] + M[:3, 3]; li.append((q, col * (1.3 * np.exp(-max(0, t - T - .45) * 3) + .25))); mid = M[:3, :3] @ blade[int(450 * u)] + M[:3, 3]; li.append((mid, col * .35 * u))
    return step, draw
def wand(S):
    """the braided beam out of the wand's own tip, along it, wherever the hand points it - at what it meets, or on into the dark"""
    import castmove as CM; G, R, H = S.G, S.R, S.H; w, V = weapon(G, 'catalystwand'); liq = [tinted(G.Model('hand_sun'), c) for c in (SIX[2], SIX[4], SIX[5])]; br = G.Model('cast_braid'); m_ = CM.MOVES['wand']; T0, T1 = S.B - .05, H.lead + m_['end'] - .06; tip = V[V[:, 1].argmax()] * [0, 1, 0]
    c0 = H.act.c if S.first else np.array([0, -5.2, 106.5]); at0 = np.array([0, 330., 0]); Z = [G.zombie(a, i + 1) for i, a in enumerate((35, 20, 50))]; st = [(c0 + CM.looked('wand', x) @ (at0 - c0)) * [1, 1, 0] for x in (0, 1.8, 3.0)]
    from voidlook import sysd; r = np.random.default_rng(5); ps = [sysd(f'PSYS_m{k}', 'mote', np.c_[r.normal(0, 1.6, 80), r.uniform(0, 400, 80), r.normal(0, 1.6, 80)], 14, (.6, .2), (.06, .02), (10, 5), 0, tuple(np.array(c) / max(c)), 1.0, 1.8, fade=(.2, .5), scale=(1, .4)) for k, c in enumerate(SIX)]
    def beam(t):
        a, b = np.clip((t - T0) / .16, 0, 1), np.clip((t - T1) / .16, 0, 1)
        if a <= 0 or b >= 1: return None
        M = wmat(H, S.fr(t)); p = M[:3, :3] @ tip + M[:3, 3]; d = E.nz(M[:3, 1]); L, who = 1100., None
        if S.first: q = c0 + CM.looked('wand', S.fr(t) / FPS - H.lead) @ (np.array(m_['point'][2]) - c0); d = E.nz(q - p)
        for i, q in enumerate(st):
            v = q - p; u = (v[:2] @ d[:2]) / (d[:2] @ d[:2]); g = p + d * u
            if u > 0 and np.linalg.norm(g[:2] - q[:2]) < 17 and g[2] < 122 and u - 13 < L: L, who = u - 13, i
        return p, d, L, a, b, who
    def step(t, dt):
        z = beam(t)
        if z: p, d, L, a, b, _ = z; R.P.emit(ps, G.trs(p, G.facing(d)) @ np.diag([1, L * a / 400, 1, 1.]), 0, dt)
        if R.at('b', T0): R.reel.snd('beam_start_1', .8); R.reel.snd('beam_loop_1', .6, .12, T1 - T0 - .05); R.ev.append((t, .006, 9))
        if R.at('e', T1): R.reel.snd('beam_end_1', .7)
    def draw(t, f, so, fx_, li, sh):
        M = wmat(H, f); so += held(w, M); z = beam(t); bc = M[:3, :3] @ np.array([0, 14.9, 0]) + M[:3, 3]; hot = 1.1 if z else .55; [fx_.append((m, G.trs(bc, M[:3, :3] @ G.rotz(t * (1.1 + 1.6 * bool(z)) * (1, -1.3, .7)[i] + i * 2.1), (.66, .58, .50)[i]), t * (2.2 if z else 1) + i, hot * .8, {'Orb': np.eye(4)})) for i, m in enumerate(liq)]; li.append((bc, np.array([1., .5, .45]) * hot * .8)); who = z[5] if z and z[3] >= 1 else None
        if z:
            p, d, L, a, b, _ = z; s0 = L * b; fx_.append((br, G.trs(p + d * s0, G.facing(d)) @ np.diag([1, max(.01, (L * a - s0) / 400), 1, 1.]), t, 1., None)); c = np.array([1., .74, .62]) * (.9 + .1 * np.sin(t * 31)); li.append((p, c * .9)); li.append((p + d * min(L, 330) * .5, np.array([.9, .75, .6]) * .6)); (li.append((p + d * (L - 12), c * 1.6)) if who is not None else None)
        for i, (zb, q) in enumerate(zip(Z, st)): y, ln = R.wander(i, t); h = who == i; v = q - c0; R.zed(so, sh, zb, q + [y + (1.2 * np.sin(t * 47) if h else 0), 0, 0], np.pi + np.arctan2(-v[0], v[1]), None, None, 0, 0, ln - (.10 if h else 0), t)
    return step, draw
SHOTS = dict(
    cast_palm3=lambda: go('cast_palm3', 'mage', 'palm', False, 'Battle-mage: one hand', 'Fireball - a step and a straight palm', fireball, eye=(-178, 78, 112), at=(0, 74, 84), fov=54),
    cast_palm1=lambda: go('cast_palm1', 'mage', 'palm', True, 'Battle-mage: one hand', 'through your own eyes', fireball, at=(0, 470, 84)),
    cast_both3=lambda: go('cast_both3', 'mage', 'both', False, 'Battle-mage: both hands', 'Overcharge - wound up, then thrown', overcharge, eye=(-180, 80, 114), at=(0, 78, 86), fov=56),
    cast_both1=lambda: go('cast_both1', 'mage', 'both', True, 'Battle-mage: both hands', 'through your own eyes', overcharge, at=(0, 680, 90)),
    cast_raise3=lambda: go('cast_raise3', 'necro', 'raise_', False, 'Necromancer: summon', 'down to the ground, and the dead hauled up out of it', grave, eye=(-205, 70, 104), at=(0, 104, 72), fov=60),
    cast_raise1=lambda: go('cast_raise1', 'necro', 'raise_', True, 'Necromancer: summon', 'through your own eyes', grave, at=(4, 235, 74)),
    cast_coat3=lambda: go('cast_coat3', 'alch', 'coat', False, 'Alchemist: a poison on the blade', 'the free hand drawn along it', coat, eye=(-118, 128, 112), at=(0, 12, 92), fov=50),
    cast_coat1=lambda: go('cast_coat1', 'alch', 'coat', True, 'Alchemist: a poison on the blade', 'through your own eyes', coat, at=(0, 500, 86)),
    cast_wand3=lambda: go('cast_wand3', 'alch', 'wand', False, 'Alchemist: the wand, held', 'rolled out and held - tai chi', wand, eye=(-178, 78, 112), at=(0, 74, 84), fov=54),
    cast_wand1=lambda: go('cast_wand1', 'alch', 'wand', True, 'Alchemist: the wand, held', 'through your own eyes', wand, at=(0, 400, 86)),
    braid=braid)
if __name__ == '__main__':
    if len(sys.argv) > 3 and sys.argv[2] == 'still': os.environ['STILL'] = sys.argv[3]
    SHOTS[sys.argv[1]]()
