// (Noah, Dec 25, 11:34: "The heavy attacks remade are perfect and approved") the eleven Tablet and Dragon Priest heavies and the Bone Burst as the reel shows them: how every piece stands, grows and dies is
// the clips' own (tools/heaviesreel.py), number for number. What they do to the dead stays where it was: Gun.cpp PriestHit, Tablet.cpp, Perks.cpp. Included by Gun.cpp after CoatFx.inl.
namespace
{
	using P3 = RE::NiPoint3;
	const P3 kLost{ 0, 0, -400.0f };
	float Rn(int a_k, int a_s) { const float x = std::sin(static_cast<float>(a_k) * 12.9898f + static_cast<float>(a_s) * 78.233f) * 43758.547f; return x - std::floor(x); }   // (the same every time: 0..1)
	float Rs(int a_k, int a_s) { return (Rn(a_k, a_s) + Rn(a_k, a_s + 31) + Rn(a_k, a_s + 57) - 1.5f) * 2.0f; }                                                                    // (about a normal's)
	P3 Flat(P3 v) { v.z = 0; return v.Length() > 1e-3f ? v * (1.0f / v.Length()) : P3{ 0, 1, 0 }; }
	// broken ground opened at the blow: out in a moment, there a while, then sunk away
	void Crack(const char* a_n, const P3& a_g, const RE::NiMatrix3& a_r, float a_open, float a_stay, bool a_line = false)
	{
		Begin(0.0f, Pieces(Piece(a_n, false)), [=](Show& s, float) {
			if (s.t > a_stay + 0.7f) return false;
			const float e = std::max(0.03f, OutP(s.t / a_open)), k = Cl((s.t - a_stay) / 0.7f);
			s.p[0].Light(AcidLit());
			s.p[0].Place(a_g + kUp * (0.4f - 7.0f * k), Squashed(a_r, a_line ? 1.0f : e, e, 1.0f), 1.0f);
			return true;
		});
	}
	// a one-shot burst that grows through its life and goes (the clips' boom())
	void Boom(const char* a_n, const P3& a_at, float a_life, float a_from, float a_to)
	{
		Begin(0.0f, Pieces(Piece(a_n, false)), [=, y = Yaw(Rnd(0, 6.28f))](Show& s, float) {
			const float f = s.t / a_life;
			if (f >= 1) return false;
			const float e = OutP(f);
			s.p[0].Light(std::pow(1 - f, 1.4f));
			s.p[0].Place(a_at, y, a_from + (a_to - a_from) * e);
			return true;
		});
	}
}
// what it does to each of them, when it reaches them
void HvEach(const std::vector<RE::Actor*>& a_foes, const std::function<float(RE::Actor*)>& a_when, std::function<void(RE::Actor*)> a_do)
{
	for (auto* f : a_foes) if (f && !f->IsDead()) Tasks::Later(std::max(0.0f, a_when(f)), [h = f->GetHandle(), a_do] { if (auto x = h.get(); x && !x->IsDead()) a_do(x.get()); });
}
// ---- Jailor's Keyhammer: hooked chains out of the one struck, round each of the dead near it, drawn tight and hauled in. a_pull: when the haul begins
void HvChains(RE::Actor* a_struck, const std::vector<RE::Actor*>& a_held, float a_secs)
{
	if (!a_struck) return;
	const P3 c = FoeCentre(a_struck), g = Floor(a_struck->GetPosition());
	Sfx(gen::Sound::sx_keyhammer_heavy, &c, 1.0f, 0.05f);
	Smoke("hv_ironspark", c, 1.0f, 1.4f);
	Smoke("hv_dust_small", g, 1.0f, 2.0f);
	Shake(0.2f, c, 0.16f);
	FlashLight(gen::kLightCurse, c, 0.9f, 1.2f, 0.2f);
	Crack("hv_crack_small", g, LandLie(g, 80.0f), 0.15f, a_secs);
	Tasks::Later(0.42f, [c] { Sfx(gen::Sound::sx_keyhammer_hit, &c, 0.8f, 0.05f); });
	int i = 0;
	for (auto& who : Those(a_held, 6)) {
		++i;
		Begin(0.0f, Pieces(Piece("hv_chain", false), Piece("hv_hook", false)), [c, a_secs, i, st = who](Show& s, float) mutable {
			constexpr int N = 26;
			constexpr float LK = 21.0f;
			const float a = s.t, e = Cl(a / (0.20f * (0.75f + 0.07f * i))), k = Cl((a - a_secs) / 0.35f);
			if (k >= 1) return false;
			const P3 p0 = c, p1 = st.Now();
			P3 d = p1 - p0;
			const float L = std::max(1.0f, d.Length()), taut = Cl((a - 0.42f) / 0.10f);
			P3 sd = d.Cross(kUp);
			sd = sd * (1.0f / std::max(1.0f, sd.Length()));
			std::vector<P3> ln;
			for (int q = 0; q < 40; ++q) {
				const float u = q / 39.0f, w = std::sin(kPi * u);
				ln.push_back(p0 + d * (u * e) + kUp * (w * (46 * (1 - taut) * std::cos(a * 9 + i) - 16 * (1 - taut) - 5 * taut * (1 + std::sin(s.t * 40 + i) * 0.4f * (a < 0.95f)))) + sd * (w * std::sin(u * 11 - a * 26) * 20 * std::exp(-a * 5) * (1 - taut)));
			}
			if (e >= 1) {   // (it has them: the loops round the body)
				if (s.At(1, 0.0f)) Smoke("hv_ironspark", p1, 0.5f, 1.2f), Smoke("hv_dust_small", st.Foot(), 0.45f, 1.6f);
				ln.pop_back(), ln.pop_back();
				const float ap = std::atan2(p0.y - p1.y, p0.x - p1.x), tight = 25 - 3 * taut;
				for (int q = 0; q < 60; ++q) { const float b = q / 59.0f * 6.2832f * 1.7f; ln.push_back(p1 + P3{ std::cos(ap + b) * tight * 1.08f, std::sin(ap + b) * tight * 0.9f, 12 * std::sin(b * 0.5f) - 16 + 32 * q / 59.0f }); }
			}
			std::vector<float> at{ 0.0f };
			for (std::size_t q = 1; q < ln.size(); ++q) at.push_back(at.back() + ln[q].GetDistance(ln[q - 1]));
			const int n = std::max(3, std::min(N, static_cast<int>(at.back() / LK) + 1));
			std::vector<P3> pt;
			std::size_t j = 0;
			for (int q = 0; q < n; ++q) { const float x = at.back() * q / (n - 1); while (j + 2 < at.size() && at[j + 1] < x) ++j; const float f = Cl((x - at[j]) / std::max(1e-3f, at[j + 1] - at[j])); pt.push_back(ln[j] + (ln[j + 1] - ln[j]) * f); }
			s.p[0].Light(AcidLit() * (1 - k)), s.p[1].Light(AcidLit());
			for (int q = 0; q < N; ++q) {
				const std::string nm = fmt::format("S{}", q);
				if (q < n - 1) { const P3 v = pt[q + 1] - pt[q]; const float l = v.Length(); s.p[0].Set(nm, (pt[q] + pt[q + 1]) * 0.5f - p0 - kUp * (60 * k * k), Spellcraft::Facing(v * (1.0f / std::max(0.01f, l))), std::max(0.001f, 1 - k) * std::clamp(l / LK, 0.8f, 1.15f)); }
				else s.p[0].Set(nm, kLost, {}, 0.001f);
			}
			s.p[0].Place(p0, {}, 1.0f);
			P3 v = pt[n - 1] - pt[n - 2];
			v = v * (1.0f / std::max(0.01f, v.Length()));
			s.p[1].Place(k < 0.5f ? pt[n - 1] : pt[n - 1] - kUp * 400.0f, Spellcraft::Facing(v), 1.0f);
			return true;
		});
	}
}
// ---- Mace of the Bound: his gate. Two black horns break out of the ground, shadowfire turning between them for two seconds, then it snaps shut and a wall of shadowfire rolls out 5 m
void HvGate(const P3& a_at, const P3& a_fwd)
{
	const P3 g = Floor(a_at);
	const auto r = Spellcraft::Facing(Flat(a_fwd));
	const P3 x{ r.entry[0][0], r.entry[1][0], r.entry[2][0] };
	constexpr float SN = 2.0f;
	Sfx(gen::Sound::sx_td_slam, &g, 0.8f, 0.05f), Sfx(gen::Sound::sx_gr_burst, &g, 0.7f, 0.05f), Sfx(gen::Sound::sx_shadowfire_cast, &g, 0.8f, 0.05f);
	Shake(0.3f, g, 0.2f);
	ThrowStones(g - x * 80.0f, 230, 1.0f), ThrowStones(g + x * 80.0f, 230, 1.0f);
	Smoke("hv_bound_dust", g, 0.55f, 2.4f);
	Crack("hv_gate_crack", g, LandLie(g, 100.0f), 0.2f, 3.6f);
	FlashLight(gen::kLightVoid, g + kUp * 100.0f, SN + 0.3f, 1.8f, SN);
	Tasks::Later(0.3f, [g] { Audio::LoopAt(7131, gen::Sound::sx_shadowfire_charge_loop, g + kUp * 90.0f, 0.7f); });
	Begin(0.0f, Pieces(Piece("hv_gate", false), Piece("hv_gate_sheet", false), Piece("hv_bound_wall", false)), [g, r](Show& s, float) {
		const float a = s.t, b = a - SN, c = b / 0.36f;
		if (b > 1.6f) return false;
		if (s.At(1, SN)) {
			Audio::LoopStop(7131, 200);
			Sfx(gen::Sound::sx_maceofbound_burst, &g, 1.0f, 0.05f), Sfx(gen::Sound::sx_shadowfire_burst, &g, 0.9f, 0.05f);
			Shake(0.4f, g, 0.24f);
			Smoke("hv_shadowburst_p", g + kUp * 100.0f, 1.3f, 2.0f), Smoke("hv_bound_dust", g, 1.0f, 2.6f);
			FlashLight(gen::kLightVoid, g + kUp * 60.0f, 0.8f, 2.2f, 0.05f);
			s.p[1].Pour(false);
		}
		if (b < 0.5f) {
			const float u = OverP(a / 0.26f), sh = Sm(b / 0.12f), k = Cl((b - 0.10f) / 0.35f);
			for (int h = 0; h < 2; ++h) {
				const float sx = h ? 1.0f : -1.0f;
				s.p[0].Set(h ? "H1" : "H0", { sx * (92 - 44 * sh), 0, -240 * (1 - u) - 250 * std::pow(k, 1.5f) + 1.5f * std::sin(a * 45 + h) * std::exp(-a * 5) }, AboutAxis({ 0, 1, 0 }, -sx * (0.16f * sh + 0.10f * (1 - OutP(a / 0.4f)))), 1.0f);
			}
			s.p[0].Light(AcidLit());
			s.p[0].Place(g, r, 1.0f);
		} else s.p[0].Gone();
		if (a > 0.12f && b < 0.12f) { const float o = OutP((a - 0.12f) / 0.30f) * (1 - Cl(b / 0.12f)); s.p[1].Light(0.9f * o), s.p[1].Place(g, Squashed(r, 0.15f + 0.85f * o, 1.0f, 0.2f + 0.8f * o), 1.0f); }
		else if (b >= 0.12f && b < 1.5f) s.p[1].Light(0.0f);
		if (c > 0 && c < 1.5f) { const float e = OutP(c, 1.8f), k = Cl((1.5f - c) / 0.5f), w = (0.10f + 0.90f * e) * 0.833f; s.p[2].Light(std::pow(k, 1.5f)), s.p[2].Place(g, Squashed(LandLie(g, 200.0f), w, w, (0.5f + 0.7f * std::sin(kPi * std::min(1.0f, c * 0.62f))) * (0.5f + 0.5f * k)), 1.0f); }
		else if (c >= 1.5f) s.p[2].Gone();
		return true;
	});
}
// the brand on one of them: violet fire up its body while it lasts (it goes when it dies, and it bursts)
void HvBrand(RE::Actor* a_f, float a_secs)
{
	if (!a_f) return;
	Begin(0.0f, Pieces(Piece("hv_brand", false)), [st = Struck(a_f), a_secs, k = a_f->GetScale(), y = Yaw(Rnd(0, 6.28f)), ph = Rnd(0, 6), end = a_secs](Show& s, float) mutable {
		if (!st.Up() && s.t < end) end = s.t;
		if (s.t > end + 0.8f) return false;
		if (s.At(1, std::max(0.1f, end - 0.1f)) || s.t > end) s.p[0].Pour(false);
		const float o = OverP(s.t / 0.3f) * Cl((end + 0.25f - s.t) / 0.25f);
		s.p[0].Light(std::min(1.0f, o));
		s.p[0].Place(st.Foot(), Squashed(y, k, k, k * o * (1 + 0.06f * std::sin(s.t * 9 + ph))), 1.0f);
		return true;
	});
}
void HvBrandBurst(const P3& a_at)
{
	const P3 c = a_at + kUp * 70.0f;
	Smoke("hv_shadowburst_p", c, 1.0f, 1.8f);
	Boom("hv_shadowburst", c, 0.5f, 0.35f, 1.5f);
	Sfx(gen::Sound::sx_maceofbound_burst, &c, 0.9f, 0.05f);
	Shake(0.16f, c, 0.14f);
	FlashLight(gen::kLightVoid, c, 0.5f, 1.8f, 0.03f);
}
// ---- Giant's Toe Club: the ground itself jumps, ring after ring, out to 8 m (it reaches a distance at a_far / 1150)
void HvStomp(const P3& a_at)
{
	const P3 g = Floor(a_at);
	constexpr float SPD = 1150.0f;
	Sfx(gen::Sound::sx_gianttoe_stomp, &g, 1.0f, 0.05f), Sfx(gen::Sound::sx_long_slam, &g, 0.8f, 0.05f);
	Tasks::Later(0.15f, [g] { Sfx(gen::Sound::sx_gr_crumble, &g, 0.55f, 0.05f); });
	Shake(0.5f, g, 0.35f);
	Smoke("hv_stomp_dust", g, 1.0f, 3.2f), Smoke("hv_stomp_dirt", g, 1.0f, 2.4f);
	ThrowStones(g, 330, 1.0f), ThrowStones(g, 460, 1.0f);
	const auto lie = LandLie(g, 300.0f);
	Begin(0.0f, Pieces(Piece("hv_stomp_crack", false)), [g, lie](Show& s, float) {
		if (s.t > 4.4f) return false;
		const float e = std::max(0.04f, Cl(s.t * SPD / 520)), k = Cl((s.t - 3.6f) / 0.8f);
		s.p[0].Light(AcidLit());
		s.p[0].Place(g + kUp * (0.4f - 7 * k), Squashed(lie, e, e, 1), 1.0f);
		return true;
	});
	Begin(0.0f, Pieces(Piece("hv_slabs", false)), [g, lie](Show& s, float) {
		constexpr int   kN[4]{ 9, 15, 21, 26 };
		constexpr float kH[4]{ 40, 46, 44, 36 };
		if (s.t > 4.4f) return false;
		const float k = Cl((s.t - 3.6f) / 0.8f);
		int id = 0;
		for (int q = 0; q < 4; ++q) for (int j = 0; j < kN[q]; ++j, ++id) {
			const std::string nm = fmt::format("G{}_{}", q, j);
			const P3 p = s.p[0].Rest(nm);
			const float u = s.t - std::hypot(p.x, p.y) / SPD;
			if (u <= 0) { s.p[0].Set(nm, p - kUp * 40.0f, {}, 0.001f); continue; }
			const float T = 0.42f, x = std::min(u / T, 1.0f), h = kH[q] * (0.7f + 0.55f * Rn(id, 1)), z = x < 1 ? h * 4 * x * (1 - x) : 0, s0 = Rs(id, 2) * 0.5f, s1 = Rs(id, 3) * 0.5f, s2 = Rs(id, 4) * 0.5f;
			const float tl = (0.55f * std::sin(kPi * std::min(1.0f, x)) + 0.20f * OutP(x)) * (0.7f + 0.3f * s0), an = std::atan2(p.y, p.x);
			s.p[0].Set(nm, p + kUp * (z + (5 + 3 * s1) * OutP(x) + (u > T ? 1.5f * std::sin(u * 30) * std::exp(-(u - T) * 9) : 0) - 40 * k), AboutAxis({ std::sin(an), -std::cos(an), 0 }, tl) * Yaw(s2), 1.0f);
			if (j % 5 == q && s.At(100 + id, s.t)) Smoke("hv_slab_dust", g + lie * p, 0.5f, 1.8f);
		}
		s.p[0].Light(AcidLit());
		s.p[0].Place(g, lie, 1.0f);
		return true;
	});
}
// ---- Riverstone Halberd: the ground split in a line, a river standing up out of it (it reaches a distance at a_far / 1500)
void HvSplit(const P3& a_from, const P3& a_dir)
{
	const P3 d = Flat(a_dir), g = Floor(a_from);
	const P3 end = Floor(g + d * 600.0f + kUp * 40.0f);
	P3 along = end - g;
	if (std::abs(along.z) > 260.0f) along.z = 0;   // (a cliff or a wall there: it runs level)
	along = along * (1.0f / std::max(1.0f, along.Length()));
	const auto r = Spellcraft::Facing(along);
	constexpr float SPD = 1500.0f, LEN = 700.0f;
	Sfx(gen::Sound::sx_long_slam, &g, 0.9f, 0.05f), Sfx(gen::Sound::sx_acid_wave, &g, 0.9f, 0.05f), Sfx(gen::Sound::sx_gr_burst, &g, 0.6f, 0.05f);
	Shake(0.34f, g, 0.26f);
	ThrowStones(g + d * 60.0f, 260, 1.0f);
	Tasks::Later(0.25f, [q = g + along * 420.0f] { ThrowStones(q, 240, 1.0f); });
	Begin(0.0f, Pieces(Piece("hv_split_crack", false), Piece("hv_wet", false)), [g, r, along](Show& s, float) {
		if (s.t > 4.0f) return false;
		const float k = Cl((s.t - 3.2f) / 0.8f), w = s.t - 0.55f;
		s.p[0].Light(AcidLit()), s.p[0].Place(g + kUp * (0.4f - 7 * k), Squashed(r, 1, std::max(0.03f, Cl(s.t * SPD / LEN)), 1), 1.0f);
		if (w > 0) { const float e = OutP(w / 0.5f); s.p[1].Light(AcidLit() * e * (1 - k)), s.p[1].Place(g + along * 345.0f + kUp * 0.6f, Squashed(r, 0.3f + 0.7f * e, 1, e * (1 - k)), 1.0f); }
		return true;
	});
	Begin(0.0f, Pieces(Piece("hv_split_slabs", false), Piece("hv_river", false)), [g, r](Show& s, float) {
		if (s.t > 4.0f) return false;
		const float k = Cl((s.t - 3.2f) / 0.8f);
		int id = 0;
		for (int q = 0; q < 14; ++q) for (const char* sd : { "a0", "a1", "b0", "b1" }) {
			++id;
			const std::string nm = fmt::format("E{}_{}", q, sd);
			const P3 p = s.p[0].Rest(nm);
			const float u = s.t - std::max(0.0f, p.y - 40) / SPD;
			if (u <= 0) { s.p[0].Set(nm, p - kUp * 40.0f, {}, 0.001f); continue; }
			const float side = p.x > 0 ? 1.0f : -1.0f, x = std::min(1.0f, u / 0.16f), s0 = Rs(id, 2) * 0.35f, s1 = Rs(id, 3) * 0.35f, s2 = Rs(id, 4) * 0.35f;
			s.p[0].Set(nm, p + P3{ side * 9 * OutP(x), 0, 20 * OverP(x) * (0.6f + 0.7f * Rn(id, 1)) + 1.2f * std::sin(u * 31) * std::exp(-u * 8) - 44 * k }, AboutAxis({ s0, 1, 0 }, side * (0.50f + 0.15f * s1) * OverP(x)) * Yaw(s2), 1.0f);
		}
		s.p[0].Light(AcidLit()), s.p[0].Place(g, r, 1.0f);
		if (s.t < 1.6f) {
			for (int q = 0; q < 24; ++q) {
				const std::string nm = fmt::format("W{}", q);
				if (!s.p[1].Node(nm)) break;
				const P3 p = s.p[1].Rest(nm);
				const float t1 = std::max(0.0f, p.y - 40) / SPD, u = (s.t - t1 - 0.03f) / 0.78f;
				if (s.At(q + 1, t1 + 0.05f)) { const P3 w = g + r * p; Smoke("hv_spray", w, 1.0f, 1.6f); if (q % 2 == 0) Smoke("hv_slab_dust", w, 0.7f, 1.8f); }
				if (u > 0 && u < 1) { const float a = 0.45f + 0.65f * OutP(u, 1.6f), b = 0.5f + 0.6f * OutP(u, 1.6f); s.p[1].Set(nm, p - kUp * (74 * 2.2f * std::pow(std::max(0.0f, u - 0.45f), 1.4f)), Squashed(RE::NiMatrix3{}, a, b, 0.15f + 1.15f * std::sin(kPi * std::min(1.0f, 0.10f + 0.78f * u))), 1.0f); }
				else s.p[1].Set(nm, kLost, {}, 0.001f);
			}
			s.p[1].Light(AcidLit()), s.p[1].Place(g, r, 1.0f);
		} else s.p[1].Gone();
		return true;
	});
}
// ---- the Bone Burst: a fallen summon's own bones thrown out through the dead round it
void HvBones(const P3& a_at)
{
	const P3 g = Floor(a_at);
	const P3 c = g + kUp * 62.0f;
	Sfx(gen::Sound::sx_brew_boneburst, &c, 1.0f, 0.05f);
	Smoke("hv_bone_puff", c, 1.0f, 2.0f), Smoke("hv_dust_small", g, 0.7f, 1.8f);
	Shake(0.24f, g, 0.18f);
	FlashLight(gen::kLightVoid, g + kUp * 80.0f, 0.5f, 1.6f, 0.03f);
	Begin(0.0f, Pieces(Piece("hv_bones", false)), [g, sd = static_cast<int>(Rnd(0, 900))](Show& s, float) {
		if (s.t > 3.3f) return false;
		for (int k = 0; k < 30; ++k) {
			P3 v{ Rs(k, sd), Rs(k, sd + 3), Rs(k, sd + 5) * 0.55f };
			v = v * (1.0f / std::max(0.05f, v.Length()));
			v.z = std::abs(v.z) * 0.9f + 0.18f;
			v = v * (330 + 390 * Rn(k, sd + 7));
			const P3 p0{ Rs(k, sd + 9) * 8, Rs(k, sd + 11) * 7, 18 + 90 * Rn(k, sd + 13) }, ax{ Rs(k, 41), Rs(k, 43), Rs(k, 47) + 0.02f };
			const float air = (v.z + std::sqrt(v.z * v.z + 2 * 980 * p0.z)) / 980;
			float q = std::min(s.t, air);
			P3 p = p0 + v * q - kUp * (490 * q * q);
			if (s.t > air) { const float b = s.t - air, o = 0.16f * (1 - std::exp(-b * 5)); p.x += v.x * o, p.y += v.y * o, p.z = 3 + (b < 0.28f ? 16 * std::sin(b / 0.28f * kPi) : 0); q = air + 0.4f * (1 - std::exp(-b * 5)); }
			s.p[0].Set(fmt::format("N{}", k), p, AboutAxis(ax * (1.0f / ax.Length()), Rs(k, 53) * 9 * q), std::max(0.001f, 1 - Cl((s.t - 2.2f - 0.02f * k) / 0.4f)));
		}
		s.p[0].Light(AcidLit()), s.p[0].Place(g, {}, 1.0f);
		return true;
	});
}
// ---- Azura's Fallen Star: shards of twilight and long threads of it winding faster and faster round where it fell, for two seconds; then it bursts
void HvStar(const P3& a_at)
{
	const P3 g = Floor(a_at), c = g + kUp * 92.0f;
	constexpr float END = 2.0f, PULL = 0.25f;
	Sfx(gen::Sound::altar_surge, &c, 0.6f, 0.05f);
	Audio::LoopAt(7132, gen::Sound::sx_spirit_charge_loop, c, 0.7f);
	Smoke("hv_star_burst", c, 0.35f, 1.4f);
	FlashLight(gen::kLightArcane, c, END, 1.6f, END - 0.2f);
	Begin(0.0f, Pieces(Piece("hv_star_shards", false), Piece("hv_star_threads", false), Piece("hv_star_threads", false), Piece("hv_star_dust", false)), [c, g](Show& s, float) {
		const float a = s.t, b = a - END;
		if (b > 1.4f) return false;
		const float x = std::max(0.0f, a - PULL), spin = 2.0f * a + 2.3f * x * x, last = Sm((b + 0.35f) / 0.35f);
		if (s.At(1, END)) {
			Audio::LoopStop(7132, 120);
			Sfx(gen::Sound::sx_arcane_burst, &c, 1.0f, 0.05f), Sfx(gen::Sound::ice_shatter, &c, 0.9f, 0.05f), Sfx(gen::Sound::sx_spirit_burst, &c, 0.8f, 0.05f);
			Shake(0.36f, g, 0.22f);
			Smoke("hv_star_burst", c, 1.0f, 1.8f), Smoke("hv_dust_small", g, 1.2f, 2.0f);
			Boom("hv_star_flash", c, 0.32f, 0.4f, 1.6f);
			FlashLight(gen::kLightArcane, c, 0.6f, 2.2f, 0.03f);
			s.p[3].Pour(false);
		}
		if (b < 0.8f) {
			for (int k = 0; k < 26; ++k) {
				const float e = OutP(a / 0.4f), rad = 34 + 62 * Rn(k, 5), R = rad * e * (1 - 0.35f * last), q = 6.2832f * Rn(k, 7) + spin * (1.5f - rad / 130);
				P3 p{ std::cos(q) * R, std::sin(q) * R, R * (std::cos(q) * Rs(k, 9) * 0.5f + std::sin(q) * Rs(k, 11) * 0.5f) }, d{ -std::sin(q), std::cos(q), 0.2f };
				float z = e;
				if (b > 0) { P3 v{ Rs(k, 13), Rs(k, 15), Rs(k, 17) }; v = v * (1.0f / std::max(0.05f, v.Length())); p = v * (30 + 495 * OutP(b / 0.8f, 1.8f)) - kUp * (300 * b * b), d = v, z = Cl((0.75f - b) / 0.3f); }
				d = d * (1.0f / d.Length());
				s.p[0].Set(fmt::format("C{}", k), p, Spellcraft::Facing(d) * AboutAxis({ 0, 1, 0 }, a * 7 + k), std::max(0.001f, 1.15f * z));
			}
			s.p[0].Light(AcidLit()), s.p[0].Place(c, {}, 1.0f);
		} else s.p[0].Gone();
		const float o = 1 - Cl(b / 0.12f);
		s.p[1].Light(o * std::min(1.0f, a * 3)), s.p[2].Light(0.7f * o * std::min(1.0f, a * 3));
		s.p[1].Place(c, Yaw(spin), (0.25f + 0.75f * OutP(a / 0.6f)) * (1 - 0.3f * last));
		s.p[2].Place(c, AboutAxis({ 1, 0, 0 }, 0.9f) * Yaw(-1.4f * spin), 0.72f);
		s.p[3].Place(c, Yaw(-spin), 1.0f);
		return true;
	});
}
// ---- Grief Blade: nine mourners in torn shrouds rush out of the blow and through the dead (one reaches a distance at about a_far / 880)
void HvWail(const P3& a_at, const P3& a_fwd)
{
	const P3 g = Floor(a_at), f = Flat(a_fwd);
	const auto r = Spellcraft::Facing(f);
	Sfx(gen::Sound::sx_griefblade_heavy, &g, 1.0f, 0.05f), Sfx(gen::Sound::sx_yell_howl, &g, 0.30f, 0.05f);
	Shake(0.24f, g, 0.24f);
	Smoke("hv_wail_dust", g, 1.0f, 2.2f);
	Crack("hv_wail_crack", g, LandLie(g, 100.0f), 0.2f, 2.4f);
	FlashLight(gen::kLightGhost, g + f * 200.0f + kUp * 80.0f, 1.0f, 1.2f, 0.4f);
	constexpr int N = 9;
	static constexpr float kAn[N]{ 0, 0.34f, -0.34f, 0.72f, -0.72f, 1.2f, -1.2f, 2.0f, -2.0f }, kDl[N]{ 0, 0.05f, 0.09f, 0.12f, 0.03f, 0.10f, 0.07f, 0.02f, 0.11f };
	struct Way { P3 p; float y, u; };
	auto way = [g, r](int k, float t) {
		const float u = t - kDl[k], q = 880 * u * (1 - 0.18f * u);
		const P3 d{ std::sin(kAn[k]), std::cos(kAn[k]), 0 }, sd{ d.y, -d.x, 0 };
		return Way{ d * q + sd * (16 * std::sin(u * 8 + k)) + kUp * (7 + 6 * std::sin(u * 11 + k * 2)), std::atan2(-d.x, d.y) - 0.15f * std::cos(u * 8 + k), u };
	};
	std::vector<Piece> v;
	v.emplace_back("hv_mourners", false);
	for (int k = 0; k < 5; ++k) v.emplace_back("hv_mourn_trail", false);
	Begin(0.0f, std::move(v), [g, r, way](Show& s, float) {
		constexpr float LIFE = 0.96f;
		if (s.t > LIFE + 1.4f) return false;
		for (int k = 0; k < N; ++k) {
			const auto w = way(k, s.t);
			// (over the land as it lies)
			P3 at = g + r * w.p;
			if (float land = 0; RE::TES::GetSingleton()->GetLandHeight(at, land) && std::abs(land - g.z) < 220.0f && OnLand(g)) at.z = land + w.p.z;
			const float z = w.u > 0 && w.u < LIFE ? OutP(w.u / 0.18f) * Cl((LIFE - w.u) / 0.22f) : 0.0f;
			const P3 lp = r.Transpose() * (at - g);
			if (z > 0) s.p[0].Set(fmt::format("M{}", k), lp, Squashed(Yaw(w.y), 1.05f * z + 0.001f, 1.05f * (2 - z), 1.05f * std::pow(z, 0.7f)), 1.0f); else s.p[0].Set(fmt::format("M{}", k), kLost, {}, 0.001f);
			if (k < 5) { if (s.At(20 + k, LIFE - 0.1f + kDl[k])) s.p[1 + k].Pour(false); if (w.u > 0 && w.u < LIFE) s.p[1 + k].Place(at, r * Yaw(w.y), 1.0f); }
		}
		s.p[0].Light(AcidLit());
		s.p[0].Place(g, r, 1.0f);
		return true;
	});
}
// ---- Windcutter: three great blades of wind down one line, each larger than the last, what lies on the ground torn up behind them (0.06 + a_far / 1500)
void HvGust(const P3& a_at, const P3& a_fwd)
{
	const P3 g = Floor(a_at), f = Flat(a_fwd);
	const P3 end = Floor(g + f * 700.0f + kUp * 40.0f);
	P3 al = end - g;
	if (std::abs(al.z) > 260.0f) al.z = 0;
	al = al * (1.0f / std::max(1.0f, al.Length()));
	const auto r = Spellcraft::Facing(al);
	constexpr float SP = 1500.0f, LN = 840.0f;
	Sfx(gen::Sound::sx_windcutter_heavy, &g, 1.0f, 0.05f);
	struct W { float t, tilt, s; };
	for (const W w : { W{ 0, 0.22f, 2.4f }, W{ 0.13f, -0.30f, 3.1f }, W{ 0.27f, 0.08f, 3.9f } }) {
		Tasks::Later(w.t, [g] { Sfx(gen::Sound::sx_wind_burst, &g, 0.5f, 0.05f); Shake(0.14f, g, 0.12f); });
		Begin(-w.t, Pieces(Piece("hv_gust", false)), [g, r, w](Show& s, float) {
			if (s.t <= 0) return true;
			const float u = s.t * SP / LN;
			if (s.At(9, 0.94f * LN / SP)) s.p[0].Pour(false);
			for (int k = 0; k < 7; k += 2) if (s.At(20 + k, 0.05f + k * 0.07f)) Smoke("hv_dust_small", Floor(g + r * P3{ 0, 110.0f + k * 105, 20 }), 0.22f, 1.6f);
			if (u >= 1.12f) { s.p[0].Light(0.0f); return s.t < 1.5f; }
			const float k = Cl((1.12f - u) / 0.30f);
			s.p[0].Light(0.85f * k * std::min(1.0f, u * 9));
			s.p[0].Place(g + r * P3{ 0, 50 + LN * u, 74 }, r * AboutAxis({ 0, 1, 0 }, w.tilt), 0.55f + (w.s - 0.55f) * OutP(u, 1.2f) * 0.62f);
			return true;
		});
	}
	Begin(0.0f, Pieces(Piece("hv_torn", false)), [g, r](Show& s, float) {
		if (s.t > 2.5f) return false;
		for (int k = 0; k < 22; ++k) {
			const P3 v{ Rs(k, 3) * 190, 560 + 590 * Rn(k, 5), 150 + 270 * Rn(k, 7) }, r0{ Rs(k, 9) * 60, 60 + 400 * Rn(k, 11), 3 }, ax{ Rs(k, 13), Rs(k, 15), Rs(k, 17) + 0.02f };
			const float u = s.t - 0.03f - r0.y / SP, m = std::min(u, 1.1f);
			P3 p = u > 0 ? r0 + P3{ v.x * m, v.y * m * 0.75f, v.z * m - 330 * u * u } : r0;
			p.z = std::max(p.z, 2.0f);
			s.p[0].Set(fmt::format("D{}", k), p, AboutAxis(ax * (1.0f / ax.Length()), std::min(std::max(u, 0.0f), 1.2f) * 11), u > 0 && u < 2.0f ? 1.0f : 0.001f);
		}
		s.p[0].Light(AcidLit()), s.p[0].Place(g, r, 1.0f);
		return true;
	});
}
// ---- Mistblade: a cold bank of mist rolls out and lies there, the lost walking round in it
void HvFog(const P3& a_at, float a_secs)
{
	const P3 g = Floor(a_at);
	Sfx(gen::Sound::sx_mistblade_heavy, &g, 1.0f, 0.05f);
	Smoke("hv_fog_roll", g, 1.0f, 3.4f);
	Shake(0.1f, g, 0.12f);
	FlashLight(gen::kLightGhost, g + kUp * 120.0f, a_secs, 0.8f, a_secs - 0.6f);
	Tasks::Later(0.6f, [g, a_secs] { Audio::LoopAt(7133, gen::Sound::sx_spirit_linger_loop, g + kUp * 60.0f, 0.4f); Tasks::Later(a_secs - 0.8f, [] { Audio::LoopStop(7133, 900); }); });
	Begin(0.0f, Pieces(Piece("hv_lost", false), Piece("hv_fog", false)), [g, a_secs, sd = static_cast<int>(Rnd(0, 900))](Show& s, float) {
		if (s.t > a_secs + 3.0f) return false;
		if (s.At(1, a_secs - 0.8f)) s.p[1].Pour(false);
		if (s.t < a_secs) {
			for (int k = 0; k < 7; ++k) {
				const float u = s.t - 0.5f - 0.12f * k, z = Cl(u / 0.8f) * Cl((a_secs - 0.3f - s.t) / 0.8f), q = k * 0.8976f + (Rn(k, sd) - 0.5f) * 0.6f + 0.42f * u * (k % 2 ? -1 : 1), rr = 130 + 270 * Rn(k, sd + 3);
				s.p[0].Set(fmt::format("M{}", k), { std::cos(q) * rr, std::sin(q) * rr, 5 + 5 * std::sin(u * 2 + k) }, Yaw(q + (k % 2 ? kPi : 0.0f)), 0.96f * z + 0.001f);
			}
			s.p[0].Light(0.8f * AcidLit()), s.p[0].Place(g, LandLie(g, 260.0f), 1.0f);
		} else s.p[0].Gone();
		s.p[1].Place(g, LandLie(g, 260.0f), 1.0f);
		return true;
	});
}
// ---- Sacrifice Knife: the poison swells in one of them, its veins standing out, and at a_in it bursts out of the chest and lies round it
void HvVenom(RE::Actor* a_f, float a_in)
{
	if (!a_f) return;
	const P3 pp = RE::PlayerCharacter::GetSingleton()->GetPosition(), d = Flat(pp - a_f->GetPosition());
	Begin(0.0f, Pieces(Piece("hv_venom_veins", false)), [st = Struck(a_f), a_in, k = a_f->GetScale(), r = Spellcraft::Facing(d * -1.0f), ph = Rnd(0, 6)](Show& s, float) mutable {
		if (s.t >= a_in) return false;
		const float u = s.t / a_in, z = (0.92f + 0.10f * u + 0.02f * std::sin(s.t * 50)) * k;
		s.p[0].Light(AcidLit());
		s.p[0].Place(st.Foot() + P3{ 0.35f * std::sin(s.t * 61 + ph), 0, 0 }, Squashed(r, z, z, k), 1.0f);
		return true;
	});
	Tasks::Later(a_in, [st = Struck(a_f)]() mutable {
		const P3 c = st.Now(), foot = st.Foot();
		Smoke("hv_venom_spray", c, 1.0f, 1.8f);
		Splash("hv_venom_burst", c - kUp * 8.0f, 0.66f, 1.05f);
		Puddle("hv_venom_pool", foot, 2.0f, 1.1f, 0.28f);
		Sfx(gen::Sound::sx_pz_vein_burst, &c, 0.8f, 0.04f);
		Shake(0.14f, c, 0.12f);
	});
}
// ---- Gravebell Mace: a great verdigrised bell hangs over the struck, swings once and tolls (its toll at 0.42 s; it reaches a distance a_far / 900 after)
void HvToll(const P3& a_at)
{
	const P3 g = Floor(a_at), be = g + kUp * 150.0f;
	constexpr float TOLL = 0.42f, END = 2.6f;
	Sfx(gen::Sound::sx_spirit_cast, &be, 0.5f, 0.05f);
	const RE::NiMatrix3 r = [&] { auto* p = RE::PlayerCharacter::GetSingleton(); return Spellcraft::Facing(Flat(g - p->GetPosition())); }();
	Begin(0.0f, Pieces(Piece("hv_bell", false)), [g, be, r](Show& s, float) {
		const float a = s.t, k = Cl((a - END) / 0.4f), q = a - TOLL;
		if (k >= 1) { s.p[0].Light(0.0f); return a < END + 1.4f; }
		if (s.At(1, TOLL)) {
			Sfx(gen::Sound::sx_gravebell_toll, &be, 1.0f, 0.05f), Sfx(gen::Sound::sx_bell_toll, &be, 0.8f, 0.05f);
			Shake(0.26f, g, 0.4f);
			Smoke("hv_toll_dust", g, 1.0f, 2.4f);
			Crack("hv_toll_crack", g, LandLie(g, 100.0f), 0.15f, 2.4f);
			FlashLight(gen::kLightGhost, be, 0.9f, 1.8f, 0.05f);
		}
		if (s.At(2, TOLL + 0.75f)) Sfx(gen::Sound::sx_gravebell_toll, &be, 0.55f, 0.05f), Smoke("hv_toll_dust", g, 0.45f, 2.0f);
		if (s.At(4, END - 0.1f)) s.p[0].Pour(false);
		const float z = OutP(a / 0.3f) * (1 - k), sw = a < TOLL ? -0.42f * std::cos(a / TOLL * kPi / 2) : 0.40f * std::sin(q * 6.2832f / 1.5f) * std::exp(-q * 0.55f), rg = q > 0 ? 0.010f * std::sin(q * 95) * std::exp(-q * 5) : 0;
		const auto rt = r * AboutAxis({ 1, 0, 0 }, sw);
		const P3 piv{ 0, 0, 88 };
		s.p[0].Light((1 - k) * AcidLit());
		s.p[0].Place(be + piv - (rt * piv) * z + kUp * (30 * (1 - OutP(a / 0.35f, 3)) + 40 * k * k), Squashed(rt, 1 + rg, 1 - rg, 1), std::max(0.001f, z));
		return true;
	});
}
