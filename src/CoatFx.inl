// (Noah, Dec 24, 10:51: "Looks great use those") the sickle's twelve poison abilities: how every piece stands, grows and dies is the clips' own (tools/coatreel.py), number for
// number. What they do to the dead is src/CoatMoves.inl. Included by Gun.cpp after AcidFx.inl. Times are from the moment the blow lets it go.
namespace
{
	float OutP(float x, float p = 2.2f) { return 1 - std::pow(1 - std::clamp(x, 0.0f, 1.0f), p); }
	float OverP(float x) { x = std::clamp(x, 0.0f, 1.0f); return OutP(x, 2.4f) + 0.14f * std::sin(kPi * x) * (1 - x * 0.4f); }   // (up past its height and back)
	float Cl(float x) { return std::clamp(x, 0.0f, 1.0f); }
	RE::NiMatrix3 AboutY(float a) { return AboutAxis({ 0, 1, 0 }, a); }
	const RE::NiPoint3 kUp{ 0, 0, 1 };
	// one struck: where its middle is now (where it last was, once it is gone)
	struct Struck
	{
		RE::ActorHandle h;
		RE::NiPoint3    at, foot;
		explicit Struck(RE::Actor* a) : h(a->GetHandle()), at(FoeCentre(a)), foot(a->GetPosition()) {}
		RE::NiPoint3 Now() { if (auto a = h.get(); a && a->Is3DLoaded()) at = FoeCentre(a.get()), foot = a->GetPosition(); return at; }
		RE::NiPoint3 Foot() { Now(); return foot; }
		bool Up() const { auto a = h.get(); return a && !a->IsDead(); }
	};
	std::vector<Struck> Those(const std::vector<RE::Actor*>& a_f, std::size_t a_max)
	{
		std::vector<Struck> v;
		for (auto* f : a_f) if (f && v.size() < a_max) v.emplace_back(f);
		return v;
	}
	// liquid thrown up from a point: opens fast, stands, sinks (the clips' splash)
	void Splash(const char* a_n, const RE::NiPoint3& a_at, float a_life, float a_w, float a_h = 1.0f)
	{
		Begin(0.0f, Pieces(Piece(a_n, false)), [a_at, a_life, a_w, a_h, turn = Yaw(Rnd(0, 6.28f))](Show& s, float) {
			const float f = s.t / a_life;
			if (f >= 1) return false;
			const float e = OutP(f), w = (0.18f + 0.9f * e) * a_w;
			s.p[0].Light(AcidLit());
			s.p[0].Place(a_at - kUp * (140.0f * std::pow(std::max(0.0f, f - 0.5f), 1.3f)), Squashed(turn, w, w, (0.25f + 1.05f * std::sin(kPi * std::min(1.0f, 0.12f + f * 0.8f))) * a_h), 1.0f);
			return true;
		});
	}
	// what lies on the ground after it: runs out, stays, sinks away (the clips' pool)
	void Puddle(const char* a_n, const RE::NiPoint3& a_at, float a_stay, float a_w, float a_delay = 0.0f, float a_go = 0.8f, float a_grow = 0.34f, bool a_turned = true)
	{
		RE::NiPoint3 g;
		if (!Ground(a_at, g)) return;
		const RE::NiMatrix3 m = a_turned ? LandLie(g, 60.0f * a_w) * Yaw(Rnd(0, 6.28f)) : LandLie(g, 60.0f * a_w);
		Begin(-a_delay, Pieces(Piece(a_n, false)), [g, m, a_stay, a_w, a_go, a_grow](Show& s, float) {
			if (s.t < 0) return true;
			if (s.t > a_stay + a_go) return false;
			const float e = OutP(s.t / a_grow, 3), k = Cl((s.t - a_stay) / a_go), w = a_w * (0.06f + 0.94f * e);
			s.p[0].Light(AcidLit() * (1 - k));
			s.p[0].Place(g + kUp * 0.8f, Squashed(m, w, w, 1 - k), 1.0f);
			return true;
		});
	}
	// smoke or motes poured from a place for a while (their file one-shot or steady)
	void PourFx(const char* a_n, float a_secs, float a_tail, float a_scale, std::function<RE::NiPoint3()> a_at)
	{
		Begin(0.0f, Pieces(Piece(a_n, false)), [=](Show& s, float) {
			if (s.t > a_secs + a_tail) return false;
			s.p[0].Place(a_at(), RE::NiMatrix3{}, a_scale);
			if (s.At(1, a_secs)) s.p[0].Pour(false);
			return true;
		});
	}
	// one seized for a while: nerves standing out on it, set venom round its feet
	void Seized(RE::Actor* a_f, float a_secs, float a_delay)
	{
		if (!a_f) return;
		Begin(-a_delay, Pieces(Piece("pz_lock", false)), [st = Struck(a_f), a_secs, y = Yaw(Rnd(0, 6.28f)), k = a_f->GetScale()](Show& s, float) mutable {
			if (s.t < 0) return true;
			if (s.t > a_secs + 0.3f || !st.Up()) return false;
			const float o = Cl((s.t - a_secs) / 0.3f);
			s.p[0].Light((1 - o) * (1.25f - 0.25f * OutP(s.t / 0.5f)));
			s.p[0].Place(st.Foot(), Squashed(y, k, k, k * OutP(s.t / 0.16f) * (1 - o)), 1.0f);
			return true;
		});
	}
}
float ClearAhead(const RE::NiPoint3& a_from, const RE::NiPoint3& a_dir, float a_len) { return std::max(60.0f, std::min(1.0f, SolidHit(a_from, a_from + a_dir * a_len)) * a_len); }
RE::NiPoint3 SickleTip()
{
	auto* p = RE::PlayerCharacter::GetSingleton();
	const bool fp = FirstPerson();
	if (auto* o = p ? p->Get3D(fp) : nullptr) {
		bool left = false;
		for (bool l : { false, true }) if (auto* f = p->GetEquippedObject(l); f && Classes::SwordClass(f) == 2) { left = l; break; }
		if (auto* n = o->GetObjectByName(left ? "SHIELD" : "WEAPON")) {
			const RE::NiPoint3 at = n->world.translate + n->world.rotate * RE::NiPoint3{ 0, 34.0f, 0 };   // (out along the handle, at the blade)
			return fp ? ViewmodelToWorld(at) : at;
		}
	}
	return SwingFrom();
}
// ---- Bleed: Blood Crescent. A thick sickle of blood through a line; a_hit gives the time it reaches a distance
float CoatCrescentAt(float a_far) { return std::max(0.0f, a_far - 50.0f) / 1500.0f; }
void  CoatCrescent(const RE::NiPoint3& a_from, const RE::NiPoint3& a_dir, float a_range)
{
	Sfx(gen::Sound::sx_pz_crescent, &a_from, 1.0f, 0.05f);
	Begin(0.0f, Pieces(Piece("pz_crescent", false)), [a_from, a_dir, a_range, r = Spellcraft::Facing(a_dir) * AboutY(SwingRoll(a_dir))](Show& s, float) {
		const float te = a_range / 1500.0f, k = Cl(s.t / 0.07f), o = Cl((s.t - te) / 0.10f);
		const RE::NiPoint3 p = a_from + a_dir * std::min(a_range + 40.0f, 1500.0f * s.t);
		if (s.At(1, te)) { s.p[0].Pour(false); Smoke("pz_blood_spray", p, 0.8f, 1.4f); }
		if (s.t > te + 0.10f) { s.p[0].Gone(); return s.t < te + 0.7f; }
		s.p[0].Light(AcidLit() * (1 - o));
		s.p[0].Place(p, Squashed(r, (0.55f + 0.6f * k) * (1 + 0.3f * o), 0.5f + 0.65f * k, (1 - o) * 1.15f), 1.0f);
		return true;
	});
}
void CoatBloodHit(RE::Actor* a_f)
{
	if (!a_f) return;
	const RE::NiPoint3 c = FoeCentre(a_f);
	Burst("pz_blood_hit", c, Yaw(Rnd(0, 6.28f)), 0.35f, 1.25f, 0.42f, AcidLit());
	Smoke("pz_blood_spray", c, 1.0f, 1.4f);
	Sfx(gen::Sound::sx_pz_blood_hit, &c, 0.8f, 0.04f);
	Puddle("pz_blood_pool", a_f->GetPosition(), 2.0f, 0.9f, 0.28f);
}
// ---- Bleed: Open Veins, eight metres
float CoatVeinsAt(float a_far) { return 0.10f + 0.50f * (1 - std::pow(1 - Cl(a_far / 560.0f), 1 / 1.9f)); }
void  CoatVeins(const RE::NiPoint3& a_at, float a_k)
{
	const RE::NiPoint3 g = Floor(a_at);
	Sfx(gen::Sound::sx_pz_veins, &a_at, 1.0f, 0.05f);
	Shake(0.22f, a_at, 0.22f);
	Smoke("pz_blood_spray", g + kUp * 12.0f, 0.8f, 1.4f);
	FlashLight(gen::kLightBlood, g + kUp * 40.0f, 1.6f, 1.2f, 0.3f);
	Begin(0.0f, Pieces(Piece("pz_veins", false)), [g, a_k, m = LandLie(g, 400.0f) * Yaw(Rnd(0, 6.28f))](Show& s, float) {
		constexpr float END = 1.95f;
		if (s.t > END + 1.2f) return false;
		const float e = OutP(s.t / 0.50f, 1.9f), k = Cl((s.t - END) / 0.5f), w = (0.03f + 0.97f * e) * a_k;
		if (s.At(1, END - 0.4f)) s.p[0].Pour(false);
		s.p[0].Light(AcidLit() * (1 - k));
		s.p[0].Place(g - kUp * (9.0f * k), Squashed(m, w, w, (1 + 0.16f * std::sin(s.t * 11) * (1 - k)) * (1 - k)), 1.0f);
		return true;
	});
}
void CoatVeinBurst(RE::Actor* a_f)
{
	if (!a_f) return;
	const RE::NiPoint3 c = FoeCentre(a_f);
	Splash("pz_vein_burst", c - kUp * 14.0f, 0.62f, 0.95f);
	Smoke("pz_vein_spray", c, 1.0f, 1.8f);
	Sfx(gen::Sound::sx_pz_vein_burst, &c, 0.8f, 0.03f);
	Shake(0.10f, c, 0.12f);
	Puddle("pz_blood_pool", a_f->GetPosition(), 2.2f, 1.15f, 0.3f);
}
// ---- Weakness: Blight Flies. Each fly its own flight; on the first 0.30 s after the blow, the next two at 1.24 and 2.20
float CoatFliesAt(int a_i) { return a_i == 0 ? 0.30f : a_i == 1 ? 1.24f : 2.20f; }
void  CoatFlies(const RE::NiPoint3& a_from, const std::vector<RE::Actor*>& a_foes)
{
	struct Fly { RE::NiPoint3 ph, fr, rad; float lag; };
	std::vector<Fly> fl;
	const auto sgn = [] { return Rnd(0, 1) < 0.5f ? -1.0f : 1.0f; };
	for (int k = 0; k < 18; ++k) fl.push_back({ { Rnd(0, 6.28f), Rnd(0, 6.28f), Rnd(0, 6.28f) }, { Rnd(7, 15) * sgn(), Rnd(7, 15) * sgn(), Rnd(7, 15) * sgn() }, { Rnd(0.5f, 1.15f), Rnd(0.5f, 1.15f), Rnd(0.5f, 1.15f) }, Rnd(0, 0.10f) });
	Sfx(gen::Sound::sx_pz_flies, &a_from, 1.0f, 0.05f);
	Begin(0.0f, Pieces(Piece("pz_flies", false)), [a_from, fl, to = Those(a_foes, 3), again = false](Show& s, float) mutable {
		if (to.empty()) return false;
		static constexpr float A[3] = { 0.0f, 1.0f, 1.94f }, B[3] = { 0.30f, 1.24f, 2.20f };
		const int   n = static_cast<int>(to.size());
		const float end = B[n - 1] + 0.90f;
		if (s.t > end + 1.2f) return false;
		RE::NiPoint3 c[4];
		c[0] = a_from;
		for (int i = 0; i < n; ++i) c[i + 1] = to[i].Now() + kUp * 4.0f;
		const auto cen = [&](float t, float& go) {
			for (int k = 0; k < n; ++k) {
				if (t < A[k]) { go = 0; return c[k]; }
				if (t < B[k]) { const float u = Sm((t - A[k]) / (B[k] - A[k])); go = std::sin(kPi * u); return c[k] + (c[k + 1] - c[k]) * u + kUp * (26.0f * go); }
			}
			go = 0;
			return c[n];
		};
		const auto at = [&](const Fly& f, float t) {
			float go = 0;
			const RE::NiPoint3 m = cen(t - f.lag, go);
			const float q = 1 - 0.35f * go;
			return m + RE::NiPoint3{ 19 * q * f.rad.x * std::sin(f.fr.x * t + f.ph.x) + 2.2f * std::sin(31 * t + f.ph.x * 3), 15 * q * f.rad.y * std::sin(f.fr.y * t + f.ph.y) + 2.2f * std::sin(37 * t + f.ph.y * 3), 25 * q * f.rad.z * std::sin(f.fr.z * t + f.ph.z) + 2.2f * std::sin(43 * t + f.ph.z * 3) };
		};
		if (n > 2 && s.At(9, 1.7f)) Sfx(gen::Sound::sx_pz_flies, &c[2], 0.8f, 0.0f);
		if (s.At(8, end)) s.p[0].Pour(false);
		float go = 0;
		const RE::NiPoint3 o = cen(s.t, go);
		s.p[0].Place(o, RE::NiMatrix3{}, 1.0f);
		s.p[0].Light(AcidLit());
		const float k_ = Cl((s.t - end) / 0.4f);
		for (int k = 0; k < static_cast<int>(fl.size()); ++k) {
			const RE::NiPoint3 p = at(fl[k], s.t);
			RE::NiPoint3 d = at(fl[k], s.t + 0.004f) - p;
			if (d.Length() < 1e-4f) d = { 0, 1, 0 };
			s.p[0].Set(fmt::format("F{}", k), p - o + kUp * (90.0f * k_ * k_ * fl[k].rad.x), Spellcraft::Facing(d), 1.7f * Cl((s.t - fl[k].lag) / 0.08f) * (1 - k_));
		}
		return true;
	});
}
void CoatRotHit(RE::Actor* a_f) { if (a_f) Burst("pz_rot_hit", FoeCentre(a_f), Yaw(Rnd(0, 6.28f)), 0.3f, 1.0f, 0.4f, AcidLit()); }
// ---- Weakness: Rot Cloud, five metres, a_secs
void CoatRot(const RE::NiPoint3& a_at, float a_k, float a_secs)
{
	const RE::NiPoint3  g = Floor(a_at);
	const RE::NiMatrix3 m = LandLie(g, 250.0f) * Yaw(Rnd(0, 6.28f));
	Sfx(gen::Sound::sx_pz_rot, &a_at, 1.0f, 0.05f);
	Shake(0.18f, a_at, 0.2f);
	Smoke("pz_rot_burst", g + kUp * 4.0f, a_k, 2.6f);
	Puddle("pz_rot_ground", g, a_secs - 0.2f, a_k, 0.0f, 0.8f, 0.34f);
	PourFx("pz_rot_air", a_secs - 0.5f, 2.6f, a_k, [g] { return g; });
	Begin(0.0f, Pieces(Piece("pz_rot_blisters", false)), [g, m, a_k, a_secs](Show& s, float) {
		if (s.t > a_secs) return false;
		const auto pop = [](int k, int n) { return 0.95f + static_cast<float>(k * 5 % 12) * 0.145f + 1.85f * static_cast<float>(n); };
		s.p[0].Light(AcidLit());
		s.p[0].Place(g, m, a_k);
		for (int k = 0; k < 12; ++k) {
			const std::string  nm = fmt::format("B{}", k);
			const RE::NiPoint3 at = s.p[0].Rest(nm);
			float z = 0;
			for (int n : { 0, 1 }) {
				const float b0 = n == 0 ? 0.12f + static_cast<float>(k * 5 % 12) * 0.05f : pop(k, 0) + 0.25f, b1 = pop(k, n);
				if (s.t > b0 && s.t < b1) { const float u = (s.t - b0) / (b1 - b0); z = (0.25f + 0.75f * OutP(u * 1.6f)) * (1 + 0.05f * std::sin(s.t * 9 + k) + 0.20f * Cl((u - 0.85f) / 0.15f)) * std::min(1.0f, (s.t - b0) / 0.12f); }
				if (b1 < a_secs - 0.1f && s.At(100 + k * 2 + n, b1)) {
					const RE::NiPoint3 w = g + m * (at * a_k);
					Splash("pz_rot_pop", w + kUp * 12.0f, 0.5f, 0.8f);
					Sfx(gen::Sound::sx_pz_rot_pop, &w, 0.5f, 0.05f);
				}
			}
			s.p[0].Set(nm, at, RE::NiMatrix3{}, z * Cl((a_secs - s.t) / 0.5f));
		}
		return true;
	});
	for (float t = 1.2f; t < a_secs - 1.0f; t += 2.6f) Tasks::Later(t, [g] { Sfx(gen::Sound::sx_pz_rot_loop, &g, 0.7f, 0.0f); });
}
// ---- Fire Oil: Oil Splash. Eight lengths of 70 units ahead of you, alight one after another from 0.26 s; four seconds
constexpr float kOilLit = 0.26f;
float CoatOilAt(float a_far) { return kOilLit + a_far / 70.0f * 0.04f; }
void  CoatOil(const RE::NiPoint3& a_from, const RE::NiPoint3& a_foot, const RE::NiPoint3& a_dir, float a_len, float a_secs)
{
	RE::NiPoint3 f{ a_dir.x, a_dir.y, 0 };
	f.Unitize();
	const RE::NiPoint3  g = Floor(a_foot);
	const RE::NiMatrix3 r = Spellcraft::Facing(f);
	const int           n = std::clamp(static_cast<int>(a_len / 70.0f + 0.5f), 1, 8);
	Sfx(gen::Sound::sx_pz_oil, &a_from, 1.0f, 0.05f);
	Begin(0.0f, Pieces(Piece("pz_oil_lash", false)), [a_from, f, r, h = a_from.z - g.z](Show& s, float) {
		const float a = s.t / 0.34f;
		if (a >= 1) return false;
		s.p[0].Light(AcidLit());
		s.p[0].Place(a_from + f * (330.0f * OutP(a, 1.5f)) - kUp * (std::max(20.0f, h - 14.0f) * a * a), Squashed(r, 1 + 0.7f * a, 0.5f + 0.9f * a, 1 - 0.5f * a), 1.0f);
		return true;
	});
	// (the land under each length, so it lies on a slope)
	std::array<RE::NiPoint3, 8> at;
	for (int q = 0; q < 8; ++q) at[q] = Floor(g + f * (35.0f + 70.0f * static_cast<float>(q)));
	const RE::NiPoint3  mid = Floor(g + f * (0.5f * a_len));
	RE::NiPoint3        up = at[n - 1] - at[0];
	const float         slope = n > 1 ? std::atan2(up.z, std::max(1.0f, std::hypot(up.x, up.y))) : 0.0f;
	const RE::NiMatrix3 rl = r * AboutAxis({ 1, 0, 0 }, slope);
	const RE::NiPoint3  foot = at[0] - rl * RE::NiPoint3{ 0, 35, 0 };
	const float         END = kOilLit + a_secs, len = a_len / 560.0f;
	Begin(-0.08f, Pieces(Piece("pz_oil_line", false)), [foot, rl, END, len](Show& s, float) {
		if (s.t < 0) return true;
		const float k = Cl((s.t + 0.08f - END) / 0.6f), e = OutP(s.t / 0.30f, 1.6f);
		if (k >= 1) return false;
		s.p[0].Light(AcidLit() * (1 - k));
		s.p[0].Place(foot + kUp * 0.8f, Squashed(rl, 0.4f + 0.6f * e, (0.02f + 0.98f * e) * len, 1 - k), 1.0f);
		return true;
	});
	Begin(-kOilLit, Pieces(Piece("pz_oil_fire", false)), [foot, rl, g, at, n, a_secs](Show& s, float) {
		if (s.t < 0) return true;
		if (s.t > a_secs + 1.6f) return false;
		if (s.At(1, a_secs - 0.3f)) s.p[0].Pour(false);
		s.p[0].Place(foot, rl, 1.0f);
		for (int q = 0; q < 8; ++q) {
			const std::string nm = fmt::format("S{}", q);
			const float u = s.t - 0.04f * static_cast<float>(q);
			const float z = u > 0 && q < n ? OverP(u / 0.22f) * Cl((a_secs + 0.1f * static_cast<float>(q % 3) - s.t) / 0.5f) * (1 + 0.10f * std::sin(s.t * 9 + 2.0f * q)) : 0.0f;
			s.p[0].Set(nm, rl.Transpose() * (at[q] - foot), RE::NiMatrix3{}, z);
		}
		return true;
	});
	for (int q = 1; q < n; q += 3) FlashLight(gen::kLightFire, at[q] + kUp * 50.0f, a_secs, 1.0f, a_secs - 0.6f);
	Tasks::Later(kOilLit, [mid] { Shake(0.14f, mid, 0.2f); });
}
// ---- Fire Oil: Ring of Fire, five metres
constexpr float kRingRun = 0.36f;
float CoatRingAt(float a_far) { return kRingRun * (1 - std::pow(1 - Cl(a_far / 350.0f), 1 / 1.7f)); }
void  CoatRing(const RE::NiPoint3& a_at, float a_k, float a_secs)
{
	const RE::NiPoint3  g = Floor(a_at);
	const RE::NiMatrix3 m = LandLie(g, 300.0f) * Yaw(Rnd(0, 6.28f));
	Sfx(gen::Sound::sx_pz_ring, &a_at, 1.0f, 0.05f);
	Shake(0.26f, a_at, 0.24f);
	Smoke("pz_ring_burst", g, a_k, 2.6f);
	FlashLight(gen::kLightFire, g + kUp * 60.0f, a_secs, 1.4f, a_secs - 0.8f);
	Begin(0.0f, Pieces(Piece("pz_ring_roll", false)), [g, m, a_k](Show& s, float) {
		const float a = s.t / kRingRun, o = Cl((1.35f - a) / 0.35f);
		if (a >= 1.35f) return false;
		const float e = (0.06f + 0.97f * OutP(a, 1.7f)) * a_k;
		s.p[0].Light(o);
		s.p[0].Place(g, Squashed(m, e, e, (0.5f + 0.9f * std::sin(kPi * std::min(1.0f, a * 0.7f))) * o), 1.0f);
		return true;
	});
	Begin(-kRingRun * 0.55f, Pieces(Piece("pz_ring_fire", false), Piece("pz_oil_ring", false)), [g, m, a_k, a_secs](Show& s, float) {
		if (s.t < 0) return true;
		const float END = a_secs + kRingRun * 0.45f, k = Cl((s.t - END) / 0.6f);
		if (s.t > END + 2.0f) return false;
		if (s.At(1, END - 0.3f)) s.p[0].Pour(false);
		s.p[0].Light(1 - k), s.p[0].Place(g, Squashed(m, a_k, a_k, std::max(0.01f, OverP(s.t / 0.30f) * (1 - k) * (1 + 0.05f * std::sin(s.t * 7)))), 1.0f);
		s.p[1].Light(AcidLit() * (1 - k)), s.p[1].Place(g + kUp * 0.6f, Squashed(m, a_k, a_k, std::min(1.0f, s.t / 0.2f) * (1 - k)), 1.0f);
		return true;
	});
	Tasks::Later(3.0f, [g] { Sfx(gen::Sound::sx_mg_fire_patch, &g, 0.7f, 0.0f); });
}
// ---- Drain: Leech Lash. Out in 0.17 s, held 1.05 s, back in 0.26 s; what it drinks runs back along it
constexpr float kLashOut = 0.17f, kLashHold = 1.05f, kLashBack = 0.26f;
float CoatLashAt(int a_i) { return kLashOut * (1 + 0.25f * static_cast<float>(a_i)); }
void  CoatLash(std::function<RE::NiPoint3()> a_hand, const std::vector<RE::Actor*>& a_foes)
{
	const RE::NiPoint3 h0 = a_hand();
	Sfx(gen::Sound::sx_pz_lash, &h0, 1.0f, 0.05f);
	int i = 0;
	for (auto& st0 : Those(a_foes, 3)) {
		Begin(-0.04f * static_cast<float>(i), Pieces(Piece("pz_lash", false)), [a_hand, st = st0, i, hit = CoatLashAt(i) - 0.04f * static_cast<float>(i)](Show& s, float) mutable {
			if (s.t < 0) return true;
			constexpr int N = 26;
			const float   a = s.t - hit, e = std::pow(Cl(s.t / hit), 0.8f) * (1 - Sm((a - kLashHold) / kLashBack));
			if (a > kLashHold + kLashBack) return false;
			const RE::NiPoint3 p = a_hand(), q = st.Now() + kUp * 6.0f;
			RE::NiPoint3 d = q - p;
			const float  L = std::max(1.0f, d.Length());
			d = d * (1 / L);
			RE::NiPoint3 sd = d.Cross(kUp);
			if (sd.Length() < 1e-3f) sd = { 1, 0, 0 };
			sd.Unitize();
			const float sg = i == 1 ? -1.0f : 1.0f, sl = a > 0 ? std::exp(-a * 3) : 1.0f, w0 = std::min(L, 420.0f);
			const auto curve = [&](float u) {
				const float w = std::sin(kPi * u) * w0;
				return p + d * (L * u) + sd * (w * (0.10f * sg * std::sin(u * 5 - s.t * 17) * (0.25f + 0.75f * sl) + 0.05f * sg)) + kUp * (w * (0.05f + 0.06f * sl * std::sin(u * 7 - s.t * 23) + 0.012f * std::sin(s.t * 31 + u * 20)));
			};
			if (s.At(1, hit)) {
				Smoke("pz_lash_bite", q, 1.0f, 1.2f), Burst("pz_blood_hit", q, Yaw(Rnd(0, 6.28f)), 0.3f, 0.85f, 0.36f, AcidLit());
				Shake(0.06f, q, 0.1f);
			}
			for (int k = 0; k < 3; ++k) if (i == 0 && s.At(10 + k, 0.55f + 0.28f * static_cast<float>(k))) Smoke("pz_drink", p, 0.35f, 1.2f);
			s.p[0].Light(AcidLit());
			s.p[0].Place(p, RE::NiMatrix3{}, 1.0f);
			for (int k = 0; k < N; ++k) {
				const float f = static_cast<float>(k) / (N - 1), u = e * f;
				const RE::NiPoint3 c = curve(u);
				RE::NiPoint3 t = curve(u + 0.01f) - c;
				if (t.Length() < 1e-4f) t = d;
				float dr = 0;
				if (a > 0.12f) for (int n = 0; n < 3; ++n) { const float x = (f - (1.08f - (a - 0.12f - 0.28f * static_cast<float>(n)) / 0.42f)) / 0.055f; dr += std::exp(-x * x); }
				s.p[0].Set(fmt::format("S{}", k), c - p, Spellcraft::Facing(t), e < 0.02f ? 0.001f : std::clamp(L * e / (N - 1) / 16.5f, 0.35f, 1.15f) * (1 + 0.62f * dr));
			}
			return true;
		});
		++i;
	}
}
// ---- Drain: Blood Feast, six metres. Each one's blood drawn up out of it and round into you, 0.75 s on its way
float CoatFeastArrive() { return 0.85f; }
void  CoatFeast(const RE::NiPoint3& a_at, float a_k, const std::vector<RE::Actor*>& a_foes)
{
	const RE::NiPoint3 g = Floor(a_at);
	Sfx(gen::Sound::sx_pz_feast, &a_at, 1.0f, 0.05f);
	Shake(0.14f, a_at, 0.2f);
	FlashLight(gen::kLightBlood, g + kUp * 70.0f, 1.6f, 1.2f, 0.6f);
	Begin(0.0f, Pieces(Piece("pz_tide", false)), [g, a_k, m = LandLie(g, 300.0f) * Yaw(Rnd(0, 6.28f))](Show& s, float) {
		const float a = s.t / 0.55f;
		if (a >= 1) return false;
		const float e = (1 - 0.93f * std::pow(a, 1.6f)) * a_k;
		s.p[0].Light(AcidLit() * std::min(1.0f, (1 - a) * 4));
		s.p[0].Place(g + kUp * 0.6f, Squashed(m, e, e, std::pow(std::max(0.0f, std::sin(kPi * std::min(1.0f, 0.12f + a * 0.95f))), 0.6f) + 0.02f), 1.0f);
		return true;
	});
	int i = 0;
	for (auto& st0 : Those(a_foes, 8)) {
		const float t0 = 0.10f + 0.02f * static_cast<float>(i);
		Tasks::Later(t0, [h = st0.h] { if (auto a = h.get(); a && a->Is3DLoaded()) Smoke("pz_lash_bite", FoeCentre(a.get()), 1.0f, 1.2f), Puddle("pz_blood_pool", a->GetPosition(), 1.4f, 0.7f, 0.2f); });
		Begin(-t0, Pieces(Piece("pz_stream", false)), [st = st0, i](Show& s, float) mutable {
			if (s.t < 0) return true;
			constexpr int N = 24;
			if (s.t > 0.75f + 0.042f * N) return false;
			auto* pl = RE::PlayerCharacter::GetSingleton();
			const RE::NiPoint3 p = st.Now(), q = FirstPerson() ? RE::PlayerCamera::GetSingleton()->cameraRoot->world.translate - kUp * 42.0f : FoeCentre(pl);
			RE::NiPoint3 d = q - p, sd = d.Cross(kUp);
			if (sd.Length() < 1e-3f) sd = { 1, 0, 0 };
			sd.Unitize();
			const auto way = [&](float w) {
				const float u = Sm(w) * 0.55f + w * 0.45f, b = std::max(0.0f, std::sin(kPi * u));
				return p + d * u + kUp * ((62.0f + 9.0f * static_cast<float>(i % 5)) * std::pow(b, 0.9f)) + sd * (26.0f * b * std::sin(u * 5 + 1.7f * static_cast<float>(i)));
			};
			s.p[0].Light(AcidLit());
			s.p[0].Place(p, RE::NiMatrix3{}, 1.0f);
			for (int k = 0; k < N; ++k) {
				const float w = (s.t - 0.042f * static_cast<float>(k)) / 0.75f;
				const std::string nm = fmt::format("S{}", k);
				if (w <= 0 || w >= 1) { s.p[0].Set(nm, {}, RE::NiMatrix3{}, 0.001f); continue; }
				const RE::NiPoint3 c = way(w);
				RE::NiPoint3 t = way(w + 0.01f) - c;
				if (t.Length() < 1e-4f) t = d;
				s.p[0].Set(nm, c - p, Spellcraft::Facing(t), 1.05f * (1 - 0.5f * w) * std::pow(std::sin(kPi * w), 0.45f));
			}
			return true;
		});
		++i;
	}
	Tasks::Later(0.75f, [] { if (auto* p = RE::PlayerCharacter::GetSingleton()) Smoke("pz_drink", FoeCentre(p) - kUp * (FirstPerson() ? 30.0f : 0.0f), FirstPerson() ? 0.6f : 1.0f, 1.6f); });
}
// ---- Paralysis: Stinger. The barb flies, stays in the one it struck while that one is seized
constexpr float kStingV = 1900.0f;
void CoatStinger(const RE::NiPoint3& a_from, RE::Actor* a_foe, const RE::NiPoint3& a_to, float a_secs, std::function<void()> a_hit)
{
	Sfx(gen::Sound::sx_pz_stinger, &a_from, 1.0f, 0.05f);
	const RE::NiPoint3 to = a_foe ? FoeCentre(a_foe) + kUp * 6.0f : a_to;
	const float        fly = std::max(0.02f, a_from.GetDistance(to) / kStingV);
	std::optional<Struck> st;
	if (a_foe) st.emplace(a_foe);
	Begin(0.0f, Pieces(Piece("pz_stinger", false)), [a_from, to, fly, st, a_secs, a_hit](Show& s, float) mutable {
		const RE::NiPoint3 q = st ? st->Now() + kUp * 6.0f : to;
		RE::NiPoint3       d = q - a_from;
		if (d.Length() < 1) d = { 0, 1, 0 };
		d.Unitize();
		const RE::NiMatrix3 r = Spellcraft::Facing(d);
		s.p[0].Light(AcidLit());
		if (s.t < fly) { s.p[0].Place(a_from + (q - a_from) * (s.t / fly), r * AboutY(s.t * 26), 1.25f); return true; }
		const float a = s.t - fly;
		if (s.At(1, fly)) {
			s.p[0].Pour(false);
			Smoke("pz_lock_burst", q, 0.14f, 1.8f);
			Shake(0.08f, q, 0.12f);
			if (st) Sfx(gen::Sound::sx_pz_seize, &q, 0.9f, 0.03f);
			if (a_hit) a_hit();
		}
		const float end = st ? a_secs : 0.0f, k = Cl((a - end) / 0.3f);
		if (k >= 1 || (st && !st->Up() && a > 0.6f)) return false;
		s.p[0].Place(q - d * 16.0f + kUp * (0.6f * std::sin(a * 55) * std::exp(-a * 7)), r, 1.25f * (1 - k));
		return true;
	});
}
void CoatSeize(RE::Actor* a_f, float a_secs, float a_delay) { Seized(a_f, a_secs, a_delay); }
// ---- Paralysis: Lockdown, five metres
float CoatLockAt(float a_far) { return 0.05f + 0.30f * Cl(a_far / 350.0f); }
void  CoatLockdown(const RE::NiPoint3& a_at, float a_k, float a_secs)
{
	const RE::NiPoint3 g = Floor(a_at);
	Sfx(gen::Sound::sx_pz_lockdown, &a_at, 1.0f, 0.05f);
	Shake(0.26f, a_at, 0.24f);
	Smoke("pz_lock_burst", g, a_k, 2.2f);
	FlashLight(gen::kLightFrost, g + kUp * 60.0f, a_secs + 0.4f, 1.2f, a_secs - 0.3f);
	Tasks::Later(0.3f, [g] { Sfx(gen::Sound::sx_pz_seize, &g, 0.7f, 0.03f); });
	std::array<float, 18> lag, lift;
	const float y0 = Rnd(0, 6.28f);
	for (int k = 0; k < 18; ++k) {
		lag[k] = Rnd(0, 0.09f);
		const float a = y0 + static_cast<float>(k) * 0.349066f;
		const RE::NiPoint3 p = g + RE::NiPoint3{ std::sin(a), std::cos(a), 0 } * (335.0f * a_k), f = Floor(p);
		lift[k] = f.z - g.z;
		if (k % 2 == 0) Tasks::Later(0.16f + lag[k], [f, k] { Smoke("thorn_dust", f, 0.6f, 1.6f); if (k % 6 == 0) ThrowStones(f, 190.0f, 0.8f); });
	}
	const float END = 0.35f + a_secs;
	Begin(0.0f, Pieces(Piece("pz_web", false)), [g, a_k, END, m = LandLie(g, 250.0f) * Yaw(Rnd(0, 6.28f))](Show& s, float) {
		const float k = Cl((s.t - END) / 0.4f), e = (0.04f + 0.96f * OutP(s.t / 0.30f, 1.7f)) * a_k;
		if (k >= 1) return false;
		s.p[0].Light((0.55f + 0.7f * std::exp(-s.t * 3)) * (1 - k));
		s.p[0].Place(g + kUp, Squashed(m, e, e, 1), 1.0f);
		return true;
	});
	Begin(0.0f, Pieces(Piece("pz_tails", false)), [g, a_k, END, lag, lift, y0](Show& s, float) {
		const float k_ = Cl((s.t - END) / 0.4f);
		if (k_ >= 1) return false;
		s.p[0].Light(AcidLit());
		s.p[0].Place(g, Yaw(-y0), 1.0f);
		for (int k = 0; k < 18; ++k) {
			const std::string nm = fmt::format("T{}", k);
			const float a = s.t - 0.16f - lag[k], u = Cl(a / 0.15f), up = OverP(u) - 1.05f * std::pow(k_, 1.6f);
			const float cu = 0.34f * (1 - OutP((a - 0.08f) / 0.22f, 2.0f)) - 0.05f * std::sin(Cl((a - 0.30f) / 0.3f) * kPi) + 0.012f * std::sin(s.t * 5 + k);
			const RE::NiPoint3 at = s.p[0].Rest(nm);
			s.p[0].Set(nm, RE::NiPoint3{ at.x * a_k, at.y * a_k, lift[k] - 158.0f * (1 - up) }, Yaw(-static_cast<float>(k) * 0.349066f) * AboutAxis({ 1, 0, 0 }, -cu), u > 0 ? 1.0f : 0.001f);
		}
		return true;
	});
}
// ---- Frenzy: Mad Spore. Lobbed 0.36 s, bursts among them; what fumes off the maddened
void CoatSpore(const RE::NiPoint3& a_from, const RE::NiPoint3& a_to, std::function<void(const RE::NiPoint3&)> a_burst)
{
	Sfx(gen::Sound::sx_pz_spore_cast, &a_from, 1.0f, 0.05f);
	Begin(0.0f, Pieces(Piece("pz_pod", false), Piece("pz_husk", false)), [a_from, a_to, a_burst, tf = std::clamp(a_from.GetDistance(a_to) / 960.0f, 0.10f, 0.9f)](Show& s, float) {
		RE::NiPoint3 d = a_to - a_from;
		if (d.Length() < 1) d = { 0, 1, 0 };
		const RE::NiMatrix3 r = Spellcraft::Facing(d);
		if (s.t < tf) {
			const float u = s.t / tf;
			s.p[0].Light(AcidLit());
			s.p[0].Place(a_from + d * u + kUp * (58.0f * std::sin(kPi * u) * std::min(1.0f, tf / 0.36f)), r * AboutAxis({ 1, 0, 0 }, -7 * u), (0.6f + 0.5f * std::min(1.0f, u * 5)) * (1 + 0.06f * std::sin(s.t * 40)));
			return true;
		}
		const float a = s.t - tf, f = a / 0.55f;
		if (s.At(1, tf)) {
			s.p[0].Gone();
			Smoke("pz_spores", a_to, 1.0f, 3.2f);
			Sfx(gen::Sound::sx_pz_spore, &a_to, 1.0f, 0.04f);
			Shake(0.10f, a_to, 0.15f);
			FlashLight(gen::kLightVoid, a_to, 0.5f, 1.3f, 0.05f);
			if (a_burst) a_burst(a_to);
		}
		if (f >= 1) return false;
		s.p[1].Light(AcidLit());
		s.p[1].Place(a_to - kUp * (120.0f * f * f), Yaw(f * 0.8f), (0.5f + 2.0f * OutP(f)) * (1 - f * f * f * f));
		return true;
	});
}
void CoatMad(RE::Actor* a_f, float a_secs)
{
	if (!a_f) return;
	Begin(0.0f, Pieces(Piece("pz_mad", false)), [st = Struck(a_f), a_secs](Show& s, float) mutable {
		if (s.t > a_secs + 1.2f) return false;
		if (s.At(1, a_secs) || (!st.Up() && s.At(1, 0))) s.p[0].Pour(false);
		s.p[0].Place(st.Now() + kUp * 36.0f, RE::NiMatrix3{}, 1.0f);
		return true;
	});
}
// ---- Frenzy: Riot, six metres; the growth stands until they burst, a_secs on
constexpr float kRiotRun = 0.45f;
float CoatRiotAt(float a_far) { return 0.04f + kRiotRun * std::pow(Cl(a_far / 420.0f), 1.4f); }
void  CoatRiot(const RE::NiPoint3& a_at, float a_k, float a_secs)
{
	const RE::NiPoint3  g = Floor(a_at);
	const RE::NiMatrix3 y = Yaw(Rnd(0, 6.28f));
	Sfx(gen::Sound::sx_pz_riot, &a_at, 1.0f, 0.05f);
	Shake(0.24f, a_at, 0.24f);
	Smoke("pz_riot_burst", g, a_k, 2.4f);
	FlashLight(gen::kLightVoid, g + kUp * 50.0f, a_secs, 0.8f, a_secs - 1.0f);
	PourFx("pz_riot_air", a_secs - 0.2f, 2.4f, a_k, [g] { return g; });
	Begin(0.0f, Pieces(Piece("pz_riot", false)), [g, y, a_k, a_secs, set = false, off = std::array<float, 30>{}](Show& s, float) mutable {
		const float k_ = Cl((s.t - a_secs - 0.3f) / 0.7f);
		if (k_ >= 1) return false;
		s.p[0].Light(AcidLit() * (1 - k_));
		s.p[0].Place(g, y, 1.0f);
		for (int k = 0; k < 30; ++k) {
			const std::string  nm = fmt::format("C{}", k);
			const RE::NiPoint3 at = s.p[0].Rest(nm) * a_k;
			if (!set) off[k] = std::clamp(Floor(g + y * at).z - g.z, -90.0f, 90.0f);   // (each stands on its own ground)
			s.p[0].Set(nm, at + kUp * off[k], RE::NiMatrix3{}, OverP((s.t - CoatRiotAt(std::hypot(at.x, at.y) / a_k)) / 0.30f) * (1 + 0.05f * std::sin(s.t * 3 + k)) * (1 - k_));
		}
		set = true;
		return true;
	});
}
void CoatRiotBurst(RE::Actor* a_f)
{
	if (!a_f) return;
	const RE::NiPoint3 c = FoeCentre(a_f);
	Splash("pz_riot_pop", c - kUp * 10.0f, 0.6f, 1.0f);
	Smoke("pz_spores", c, 0.9f, 3.2f);
	Sfx(gen::Sound::sx_pz_riot_pop, &c, 0.9f, 0.03f);
	Shake(0.16f, c, 0.16f);
	FlashLight(gen::kLightVoid, c, 0.4f, 1.4f, 0.04f);
}
