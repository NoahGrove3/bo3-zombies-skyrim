#pragma once
// (Dec 25, his Keep of the Dragonborn Cloak: "real physics over any armor the player has on or no armor") the cloak cut to whoever wears it, once, as it is put on:
// every point of the cloth stands clear of the armour under it, and the round shapes it lies against grow to that armour's own bulk. Plain C++, no game headers: the
// plugin runs it on what the player wears, tools/clothfit.cpp on the armours of the previews.
#include "ClothSim.h"
namespace Cloth
{
	// the outermost points of what is worn, round each round shape: what the drawn cloth is held clear of. (a_arm: which bones are a lower arm or a hand)
	inline std::vector<Under> Outer(const std::vector<Skin>& a_skin, const std::vector<Ball>& a_ball, const std::vector<char>& a_arm)
	{
		std::vector<int> best(a_ball.size() * 72, -1); std::vector<float> how(best.size(), 0.f);
		for (std::size_t i = 0; i < a_skin.size(); ++i) {
			const auto& q = a_skin[i]; if (q.bone < 0 || q.at.z > 103.f || q.at.z < 6.f) continue; int b = -1; float near_ = 1e9f; for (std::size_t k = 0; k < a_ball.size(); ++k) if (a_ball[k].bone == q.bone) if (const float l = len(q.at - a_ball[k].at); l < near_) near_ = l, b = int(k);
			if (b < 0) continue; const V d = q.at - a_ball[b].at; const int s = b * 72 + std::clamp(int(d.z / 2.5f + 3.f), 0, 5) * 12 + std::clamp(int((std::atan2(d.y, d.x) + 3.14159f) / 6.28319f * 12), 0, 11); const float r = d.x * d.x + d.y * d.y; if (best[s] < 0 || r > how[s]) best[s] = int(i), how[s] = r;
		}
		std::vector<Under> o; for (int i : best) if (i >= 0) o.push_back({ a_skin[i], a_arm[a_skin[i].bone] != 0 }); return o;
	}
	// a_cols x a_rows, row by row (row 0 the collar) -> how far each point moves from where it was cut. a_bare: how far bare skin reaches round each ball (empty: a_ball's r becomes that)
	inline std::vector<V> Fit(const std::vector<V>& a_at, int a_cols, const std::vector<Skin>& a_skin, std::vector<Ball>& a_ball, const std::vector<float>& a_bare, float a_gap = 1.6f, float a_most = 15.f)
	{
		const int n = int(a_at.size()), rows = n / a_cols; std::vector<float> off(n, 0.f), was; std::vector<V> d(n), o(n);
		for (int i = 0; i < n; ++i) {
			V h = { a_at[i].x, (a_at[i].y + 4.f) * 1.35f, 0 }; h = unit(h); const int r = i / a_cols;
			const float up = r == 0 ? .9f : r == 1 ? .75f : 0.f;  // (over the shoulders it is lifted as much as pushed out)
			d[i] = unit(V{ h.x, h.y, up });
			for (const auto& q : a_skin) {
				const V e = q.at - a_at[i]; if (std::abs(e.z) > (r < 2 ? 9.f : 7.f)) continue;
				const float out = dot(e, d[i]); const V side = e - d[i] * out; if (dot(side, side) > 36.f || out < off[i] - a_gap) continue;
				if (dot(V{ q.at.x, (q.at.y + 4.f) * 1.35f, 0 }, h) < 0) continue;     // (the far side of the body is not under this point)
				off[i] = std::min(a_most, std::max(off[i], out + a_gap));
			}
		}
		// no point alone: its neighbours come out with it, and what hangs below a plate hangs from the plate
		for (int k = 0; k < 4; ++k) {
			was = off;
			for (int r = 0; r < rows; ++r) for (int c = 0; c < a_cols; ++c) {
				const int i = r * a_cols + c; float s = was[i] * 2, w = 2; if (c) s += was[i - 1], ++w; if (c + 1 < a_cols) s += was[i + 1], ++w; if (r) s += was[i - a_cols], ++w; if (r + 1 < rows) s += was[i + a_cols], ++w;
				off[i] = std::max({ was[i], s / w, r ? was[i - a_cols] * .72f : 0.f });
			}
		}
		for (int i = 0; i < n; ++i) o[i] = d[i] * off[i];
		// the round shapes: all but the last few points of what each stands for lie inside it
		std::vector<std::vector<float>> far_(a_ball.size());
		for (const auto& q : a_skin) {
			int b = -1; float best = 1e9f;
			for (std::size_t k = 0; k < a_ball.size(); ++k) if (a_ball[k].bone == q.bone) if (const float l = len(q.at - a_ball[k].at); l < best) best = l, b = int(k);
			if (b >= 0) far_[b].push_back(best);
		}
		for (std::size_t k = 0; k < a_ball.size(); ++k) if (auto& f = far_[k]; f.size() > 12) { const auto m = f.begin() + int(f.size() * .93f); std::nth_element(f.begin(), m, f.end()); if (a_bare.empty()) a_ball[k].r = *m; else a_ball[k].r += std::clamp(*m - a_bare[k], 0.f, a_ball[k].r < 7.f ? 3.f : 7.f); } else if (a_bare.empty()) a_ball[k].r = 99.f;
		return o;
	}
}
