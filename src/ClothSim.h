#pragma once
// Our own cloth (Noah, Dec 24: "Build our own cloth movement like the capes robes and any hanging clothing parts"): the sets' capes, robes, shrouds and cuffs,
// moved without FSMP. Points stand at the cloth's bones; the top ones are carried by the body, the rest hang, stream and settle: weight, the air's push on the
// cloth's face (so it billows at a run and flutters), lengths that hold, a memory of its cut, the body's round shapes to lie against. Plain C++, no game headers:
// the plugin runs it on the armour's own bones, and tools/clothsim.cpp runs the same file for the previews.
#include <cmath>
#include <cstdint>
#include <vector>
#include <algorithm>
namespace Cloth
{
	struct V { float x = 0, y = 0, z = 0; };
	inline V operator+(V a, V b) { return { a.x + b.x, a.y + b.y, a.z + b.z }; }
	inline V operator-(V a, V b) { return { a.x - b.x, a.y - b.y, a.z - b.z }; }
	inline V operator*(V a, float k) { return { a.x * k, a.y * k, a.z * k }; }
	inline float dot(V a, V b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
	inline V cross(V a, V b) { return { a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x }; }
	inline float len(V a) { return std::sqrt(dot(a, a)); }
	inline V unit(V a) { const float l = len(a); return l > 1e-6f ? a * (1 / l) : V{ 0, 0, 1 }; }
	struct M { V a, b, c, t; V at(V p) const { return { dot(a, p) + t.x, dot(b, p) + t.y, dot(c, p) + t.z }; } V turn(V p) const { return { dot(a, p), dot(b, p), dot(c, p) }; } };   // (rows; rest pose -> world)
	inline M mix(const M& p, const M& q, float k)
	{
		M o; o.a = p.a * (1 - k) + q.a * k, o.b = p.b * (1 - k) + q.b * k, o.t = p.t * (1 - k) + q.t * k; o.a = unit(o.a); o.b = unit(o.b - o.a * dot(o.a, o.b)); o.c = cross(o.a, o.b); return o;
	}
	struct Bone { V rest; int parent; int group; };      // parent < 0: the body's bone (-1 - parent)
	struct Link { int a, b; float lo, hi; };
	struct Ball { int bone; V at; float r; int group; };
	struct Skin { V at; int bone; };                      // a point of the body or its armour in the standing pose; which carrying bone moves it most (-1: another)
	struct Under : Skin { bool arm = false; };            // (arm: a lower arm or hand, that may rightly be out in front of the cloth)
	struct Feel
	{
		float gravity = 686.f, air = .0042f, skin = .55f, inner = 9.f, memory = 60.f, flutter = .10f, side = .35f; int substeps = 4, rounds = 7;
	};
	class Sim
	{
	public:
		std::vector<Bone> bone; std::vector<Link> link; std::vector<Ball> ball; Feel feel; float floor = -1e9f;   // (the ground under the feet, in the world)
		int trunk = 0; float sweep = 0;                    // (a cloak open in front, see Guard; how far its front is swept back behind the arms, 0 to 1)
		std::vector<M> out;                               // each cloth bone's move from the rest pose
		void Build(int a_kin)
		{
			const int n = int(bone.size()); x.assign(n, {}), v = x, p = x, nrm = x, acc = x; child.assign(n, -1), left = child, right = child, L.assign(n, 0.f), depth.assign(n, 0), root.assign(n, 0); out.resize(n); kin0.resize(a_kin); kinS.resize(a_kin); fresh = true; seg.clear();
			for (int i = 0; i < n; ++i) { const int q = bone[i].parent; if (q >= 0) child[q] = i, L[i] = len(bone[i].rest - bone[q].rest), depth[i] = depth[q] + 1, root[i] = root[q], seg.push_back({ i, q }); else root[i] = -1 - q; }
			for (auto& k : link) { rest.push_back(len(bone[k.a].rest - bone[k.b].rest)); if (depth[k.a] == depth[k.b]) { if (right[k.a] < 0) right[k.a] = k.b; if (left[k.b] < 0) left[k.b] = k.a; seg.push_back({ k.a, k.b }); } }
			for (int i = 0; i < n; ++i) if (depth[i] == 0) for (int j = i; child[j] >= 0; j = child[j]) if (right[i] < 0 && right[child[j]] >= 0) { int q = right[child[j]]; while (depth[q] > 0) q = bone[q].parent; right[i] = q; if (left[q] < 0) left[q] = i; }
			for (int i = 0; i < n; ++i) R0.push_back(Frame(i, [&](int j) { return bone[j].rest; }));
		}
		// a_kin: the body's bones now (rest pose -> world); a_wind in units a second
		void Step(float a_dt, const M* a_kin, V a_wind)
		{
			const int n = int(bone.size()), nk = int(kin0.size()); a_dt = std::clamp(a_dt, 1 / 240.f, 1 / 20.f); time += a_dt;
			if (!fresh) for (int k = 0; k < nk; ++k) if (len(a_kin[k].t - kin0[k].t) > 260.f) { fresh = true; break; }     // (a jump through a door, a load)
			if (fresh) { for (int k = 0; k < nk; ++k) kin0[k] = a_kin[k]; for (int i = 0; i < n; ++i) x[i] = a_kin[root[i]].at(bone[i].rest), v[i] = {}; fresh = false; }
			const float h = a_dt / feel.substeps;
			for (int s = 1; s <= feel.substeps; ++s) {
				for (int k = 0; k < nk; ++k) kinS[k] = mix(kin0[k], a_kin[k], float(s) / feel.substeps);
				for (int i = 0; i < n; ++i) nrm[i] = Frame(i, [&](int j) { return x[j]; }).c;
				for (int i = 0; i < n; ++i) {
					p[i] = x[i]; if (depth[i] == 0) continue;
					// the air: hard on the face of the cloth, light along it; behind a running body it's never still
					const V r = v[i] - a_wind; const float sp = len(r), q = float(i) * 1.7f; const float gust = feel.flutter * sp * (std::sin(time * 9.1f + q) + .7f * std::sin(time * 14.3f - q * 1.9f + x[i].z * .05f)) * std::min(1.f, depth[i] / 4.f); const float vn = dot(r, nrm[i]) + gust; V f = nrm[i] * (-feel.air * std::abs(vn) * vn) - r * feel.skin; const float fm = len(f); if (fm > 2600.f) f = f * (2600.f / fm);
					// neighbours drag on each other: no jitter between threads
					V m; int c = 0; for (int j : { bone[i].parent, child[i], left[i], right[i] }) if (j >= 0) m = m + v[j], ++c; if (c) f = f + (m * (1.f / c) - v[i]) * feel.inner;
					{   // its cut: each piece leans back toward where it was sewn to hang from the one above, the nearer the seam the firmer, and settles without ringing
						const int q_ = bone[i].parent; const float k = feel.memory * (depth[i] == 1 ? 6.f : depth[i] == 2 ? 2.5f : 1.f), c_ = 1.1f * std::sqrt(k); const V want = x[q_] + kinS[root[i]].turn(bone[i].rest - bone[q_].rest); f = f + (want - x[i]) * k + (v[q_] - v[i]) * c_;
					}
					if (sweep > 0 && trunk) f = f + kinS[root[i]].turn(V{ bone[i].rest.x > 0 ? .5f : -.5f, -1.f, 0 }) * (900.f * sweep * front[i]);
					f.z -= feel.gravity; v[i] = v[i] + f * h; x[i] = x[i] + v[i] * h;
				}
				for (int i = 0; i < n; ++i) if (depth[i] == 0) { const V w = kinS[root[i]].at(bone[i].rest); v[i] = (w - x[i]) * (1 / h); x[i] = w; }
				for (int it = 0; it < feel.rounds; ++it) {
					for (int i = 0; i < n; ++i) if (depth[i] > 0) { const int q = bone[i].parent; V d = x[i] - x[q]; const float l = len(d); if (l < 1e-4f) continue; d = d * ((l - L[i]) / l); if (depth[q] == 0) x[i] = x[i] - d; else x[i] = x[i] - d * .62f, x[q] = x[q] + d * .38f; }
					for (std::size_t k = 0; k < link.size(); ++k) { const auto& q = link[k]; V d = x[q.a] - x[q.b]; const float l = len(d), lo = rest[k] * q.lo, hi = rest[k] * q.hi, e = l > hi ? l - hi : l < lo ? l - lo : 0.f; if (e == 0 || l < 1e-4f) continue; const float wa = depth[q.a] ? 1.f : 0.f, wb = depth[q.b] ? 1.f : 0.f; if (wa + wb == 0) continue; d = d * (e / l / (wa + wb)); x[q.a] = x[q.a] - d * wa, x[q.b] = x[q.b] + d * wb; }
					Touch(it == feel.rounds - 1);
				}
				for (int i = 0; i < n; ++i) if (depth[i] > 0) { v[i] = (x[i] - p[i]) * (1 / h); const float s_ = len(v[i]); if (s_ > 1500.f) v[i] = v[i] * (1500.f / s_); }
			}
			for (int k = 0; k < nk; ++k) kin0[k] = a_kin[k];
			Clear(a_kin, a_dt);
			for (int i = 0; i < n; ++i) { const M f = Frame(i, [&](int j) { return shown[j]; }); const M& r = R0[i]; M o; auto col = [&](V fa, V fb, V fc) { return V{ fa.x, fb.x, fc.x }; }; (void)col;
				// o = f^T r : the rest frame's axes laid on the frame now
				const V ax[3] = { { r.a.x, r.b.x, r.c.x }, { r.a.y, r.b.y, r.c.y }, { r.a.z, r.b.z, r.c.z } }; auto g = [&](V e) { return f.a * e.x + f.b * e.y + f.c * e.z; }; const V cx = g(ax[0]), cy = g(ax[1]), cz = g(ax[2]); o.a = { cx.x, cy.x, cz.x }, o.b = { cx.y, cy.y, cz.y }, o.c = { cx.z, cy.z, cz.z }; o.t = {}; const V q = o.at(bone[i].rest); o.t = shown[i] - q; out[i] = o; }
		}
		// a whole cloak round the body: against the first a_trunk round shapes (the trunk's own) no point ever comes out on the far side from where it hangs, however hard an arm drags it
		void Guard(int a_trunk) { trunk = a_trunk; side.clear(); front.clear(); cell.clear(); for (int i = 0; i < int(bone.size()); ++i) if (const int q = child[i], g = right[i]; q >= 0 && g >= 0 && child[g] >= 0) cell.push_back({ i, q, g, child[g] }); for (auto& b : bone) side.push_back(unit(V{ b.rest.x, (b.rest.y + 4.f) * 1.35f, 0 })), front.push_back(std::clamp((b.rest.y + 8.f) / 14.f, 0.f, 1.f)); }
		std::vector<Under> worn;                           // (the outermost points of what is worn under a whole cloak: ClothFit.h's Outer)
		void Reset() { fresh = true; }                    // (it hangs from the body again, at rest)
		void Shift(V a_by) { for (auto& q : x) q = q + a_by; for (auto& m : kin0) m.t = m.t + a_by; floor += a_by.z; }    // (the numbers' own origin moved)
	private:
		struct Seg { int a, b; }; struct Cell { int q[4]; };
		std::vector<V> x, v, p, nrm, acc, side, shown; std::vector<float> lift; std::vector<float> front; std::vector<int> child, left, right, depth, root; std::vector<float> L, rest; std::vector<M> kin0, kinS, R0; std::vector<Seg> seg; std::vector<Cell> cell; bool fresh = true; float time = 0;
		template <class P> M Frame(int i, P at) const
		{
			const int q = bone[i].parent, c = child[i]; V d = c >= 0 && q >= 0 ? at(c) - at(q) : c >= 0 ? at(c) - at(i) : q >= 0 ? at(i) - at(q) : V{ 0, 0, -1 }; const int l = left[i], r = right[i]; V a = l >= 0 && r >= 0 ? at(r) - at(l) : r >= 0 ? at(r) - at(i) : l >= 0 ? at(i) - at(l) : V{ 1, 0, 0 };
			M m; m.b = unit(d); a = a - m.b * dot(a, m.b); m.a = unit(a); m.c = cross(m.a, m.b); return m;       // (a: across, b: down, c: the face)
		}
		// what is drawn is held clear of the armour's own points, plate by plate; the cloth that moves never feels it, so nothing can catch on it
		void Clear(const M* a_kin, float a_dt)
		{
			const int n = int(x.size()); shown = x; if (worn.empty() || cell.empty()) return; lift.resize(n, 0.f); std::vector<float> want(n, 0.f); std::vector<V> face(n);
			for (int i = 0; i < n; ++i) { const float s = dot(R0[i].c, side[i]) < 0 ? -1.f : 1.f; face[i] = Frame(i, [&](int j) { return x[j]; }).c * s; }
			std::vector<V> at(worn.size()); for (std::size_t k = 0; k < worn.size(); ++k) at[k] = a_kin[worn[k].bone].at(worn[k].at);
			for (const auto& s : cell) {
				const V a = x[s.q[0]], b = x[s.q[1]], c = x[s.q[2]], d = x[s.q[3]], m = (a + b + c + d) * .25f, dn = (b - a + d - c) * .5f, ac = (c - a + d - b) * .5f; const V f = unit(face[s.q[0]] + face[s.q[1]] + face[s.q[2]] + face[s.q[3]]);
				const float dd = dot(dn, dn), aa = dot(ac, ac), da = dot(dn, ac), det = dd * aa - da * da, reach = dd + aa + 36.f; if (det < 1.f) continue;
				for (std::size_t j = 0; j < at.size(); ++j) {
					const V& p_ = at[j]; if (worn[j].arm && sweep > .2f) continue; const V e = p_ - m; if (dot(e, e) > reach) continue; const float ed = dot(e, dn), ea = dot(e, ac), v_ = (ed * aa - ea * da) / det + .5f, u_ = (ea * dd - ed * da) / det + .5f; if (u_ < -.05f || u_ > 1.05f || v_ < -.05f || v_ > 1.05f) continue;
					const float w[4] = { (1 - u_) * (1 - v_), (1 - u_) * v_, u_ * (1 - v_), u_ * v_ }; const float over = dot(p_ - (a * w[0] + b * w[1] + c * w[2] + d * w[3]), f) + 1.3f; if (over <= 0 || over > (worn[j].arm ? 5.f : 7.f)) continue;
					const float ww = w[0] * w[0] + w[1] * w[1] + w[2] * w[2] + w[3] * w[3]; for (int k = 0; k < 4; ++k) want[s.q[k]] = std::max(want[s.q[k]], std::min(over * w[k] / ww, 7.f));
				}
			}
			for (int i = 0; i < n; ++i) { lift[i] = want[i] > lift[i] ? std::min(want[i], lift[i] + 90.f * a_dt) : std::max(want[i], lift[i] - 25.f * a_dt); shown[i] = x[i] + face[i] * lift[i]; }
		}
		void Touch(bool a_last)
		{
			for (std::size_t i = 0; i < x.size(); ++i) if (depth[i] && x[i].z < floor + 1.2f) x[i].z = floor + 1.2f;
			int nth = 0;
			for (const auto& b : ball) {
				const bool own = nth++ < trunk; const V c = kinS[b.bone].at(b.at);
				auto right_way = [&](V d, V s) { const V o = kinS[b.bone].turn(s); const float k = dot(d, o), least = b.r * .35f; return k < least ? d + o * (least - k) : d; };
				for (std::size_t i = 0; i < x.size(); ++i) { if (depth[i] == 0 || bone[i].group != b.group) continue; V d = x[i] - c; float l = len(d); if (l < b.r) { if (own) d = right_way(d, side[i]), l = len(d); x[i] = c + d * (std::max(b.r, l) / std::max(l, 1e-3f)); if (a_last) p[i] = p[i] + (x[i] - p[i]) * .15f; } }
				for (const auto& s : seg) { if (bone[s.a].group != b.group) continue; const V m = (x[s.a] + x[s.b]) * .5f; V d = m - c; float l = len(d); if (l < b.r) { if (own) { const V g = right_way(d, side[s.a]), t = g - d; if (dot(t, t) > 0) { if (depth[s.a]) x[s.a] = x[s.a] + t; if (depth[s.b]) x[s.b] = x[s.b] + t; d = g, l = len(d); } if (l >= b.r) continue; } d = d * ((b.r - l) / std::max(l, 1e-3f)); const float wa = depth[s.a] ? 1.f : 0.f, wb = depth[s.b] ? 1.f : 0.f; x[s.a] = x[s.a] + d * wa, x[s.b] = x[s.b] + d * wb; } }
			}
		}
	};
}
