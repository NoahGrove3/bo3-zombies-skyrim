// (Noah, Dec 24, 00:05: "1. C but make the lightning strike slower. 2. ill go with B 3. Ill go with C. 4. Ill go with C.") the light of the Echo Altar's
// picked moments, as their clips (tools/altaropts.py; the models tools/altarshow.py): its bolts, the ring burnt round it, the stones' beams, its runes'
// rolling light. When each happens is src/Shops.cpp. Included by Gun.cpp after MageSpells.inl.
namespace
{
	std::vector<Piece> AltarBolts(const char* a_kind)
	{
		std::vector<Piece> v;
		for (int i = 0; i < 4; ++i) v.emplace_back(fmt::format("{}{}", a_kind, i).c_str(), false);
		return v;
	}
	// one of them drawn, the rest put away
	void OneOf(Show& s, int a_n, int a_k, const RE::NiPoint3& a_a, const RE::NiPoint3& a_b, float a_roll, float a_w, float a_len, float a_light)
	{
		for (int i = 0; i < a_n; ++i) {
			if (i == a_k) s.p[i].Light(a_light), s.p[i].Place(a_a, Along(a_a, a_b, a_roll, a_w, a_len), 1.0f);
			else if (s.p[i].Root()) s.p[i].Root()->SetAppCulled(true);
			if (i == a_k && s.p[i].Root()) s.p[i].Root()->SetAppCulled(false);
		}
	}
	std::array<Piece, 6> g_altBeam;
	std::map<int, Piece> g_altRunes;
}

// a bolt out of the sky onto a point (or, blue, out of the heart into the sky)
void AltarSky(const RE::NiPoint3& a_a, const RE::NiPoint3& a_b, bool a_blue, float a_w, float a_life)
{
	Begin(0.0f, AltarBolts(a_blue ? "altar_skyb" : "altar_sky"), [a_a, a_b, a_w, a_life, a_blue, r = Rnd(0, 6.28f)](Show& s, float) {
		if (s.t >= a_life) return false;
		const int k = static_cast<int>(s.t * 23.0f);
		OneOf(s, 4, k % 4, a_a, a_b, r + k * 1.9f, a_w, 760.0f, (1.0f - s.t / a_life) * (a_blue || static_cast<int>(s.t * 30.0f) % 3 ? 1.0f : 0.55f));
		return true;
	});
}
// (cursed, at rest: "make the lightning strike slower") a bolt crawling out of a stone to the heart over a third of a second, holding there, turning
// over slowly, and dying away
void AltarArc(const RE::NiPoint3& a_a, const RE::NiPoint3& a_b)
{
	Begin(0.0f, AltarBolts("altar_arc"), [a_a, a_b, r = Rnd(0, 6.28f), k0 = std::rand() % 4](Show& s, float) {
		constexpr float kOut = 0.35f, kHold = 0.85f, kEnd = 1.25f;
		if (s.t >= kEnd) return false;
		const float g = std::max(0.05f, std::pow(std::min(1.0f, s.t / kOut), 0.7f));
		const int   k = static_cast<int>(s.t * 7.0f);
		const RE::NiPoint3 tip = a_a + (a_b - a_a) * g;
		if (s.At(1, 0.0f)) Smoke("altar_arcspark", a_a, 1.0f, 1.0f);
		if (s.At(2, kOut)) Smoke("altar_arcspark", a_b, 1.0f, 1.0f), FlashLight(gen::kLightCurse, (a_a + a_b) * 0.5f, 0.55f, 0.9f, 0.2f);
		OneOf(s, 4, (k0 + k) % 4, a_a, tip, r + k * 2.1f, 1.0f, 200.0f, (0.75f + 0.25f * std::sin(s.t * 19.0f)) * std::clamp((kEnd - s.t) / (kEnd - kHold), 0.0f, 1.0f));
		return true;
	});
}
// (the discovery) the ring of runes burnt round the ground from a_t0 seconds in, run round by its light, fading as the platform comes up
void AltarRing(const RE::NiPoint3& a_at, float a_yaw, float a_t0)
{
	Begin(a_t0, Pieces(Piece("altar_runering", false), Piece("altar_ringhead", false)), [a_at, a_yaw](Show& s, float) {
		constexpr float T0 = 0.65f, RI = 1.55f;
		const float h = std::clamp((s.t - T0) / 1.25f, 0.0f, 1.0f), k = 1.0f - Sm((s.t - RI - 0.8f) / 1.1f);
		if (s.t >= RI + 1.9f) return false;
		const RE::NiMatrix3 lie = LandLie(a_at, 150.0f), m = lie * Yaw(a_yaw);
		for (int i = 0; i < 48; ++i) s.p[0].Set(fmt::format("Seg{}", i), {}, RE::NiMatrix3{}, h * 48.0f > i ? 1.0f : 0.001f);
		s.p[0].Light(k * (1.25f + 0.15f * std::sin(s.t * 23.0f)));
		s.p[0].Place(a_at, m, 1.0f);
		if (h < 1.0f) {
			const float a = 6.2832f * h - 1.5708f;
			s.p[1].Place(a_at + m * RE::NiPoint3{ std::cos(a) * 146.0f, std::sin(a) * 146.0f, 4.0f }, m * Yaw(s.t * 17.0f), 0.85f + 0.25f * std::sin(s.t * 61.0f));
		} else if (s.At(1, 0.0f)) { s.p[1].Pour(false); s.p[1].Light(0.0f); }
		return true;
	});
}
// (the freeing) stone a_k's blue light driven into the heart: a_grown how far it has reached, a_light its strength (0: gone)
void AltarBeamLay(int a_k, const RE::NiPoint3& a_a, const RE::NiPoint3& a_b, float a_grown, float a_light, float a_t)
{
	if (a_k < 0 || a_k > 5) return;
	auto& p = g_altBeam[a_k];
	if (a_light <= 0.01f || a_grown <= 0.01f) { if (p.own.obj) p.Gone(), p = Piece{}; return; }
	if (!p.own.obj) p = Piece("altar_beam", false);
	const RE::NiPoint3 b = a_a + (a_b - a_a) * a_grown;
	p.Light(a_light * (0.85f + 0.15f * std::sin(a_t * 46.0f + a_k)));
	p.Place(a_a, Along(a_a, b, a_t * 24.0f + a_k, 0.9f + 0.2f * std::sin(a_t * 31.0f + a_k * 2), 200.0f), 1.0f);
}
void AltarSparks(const char* a_n, const RE::NiPoint3& a_at, float a_life) { Smoke(a_n, a_at, 1.0f, a_life); }
// the heart spitting where the beams strike it, until a_secs
void AltarHeartSpit(const RE::NiPoint3& a_at, float a_secs)
{
	Begin(0.0f, Pieces(Piece("altar_beamhit", false)), [a_at, a_secs](Show& s, float) {
		s.p[0].Place(a_at, RE::NiMatrix3{}, 1.0f);
		if (s.At(1, a_secs)) s.p[0].Pour(false);
		return s.t < a_secs + 0.7f;
	});
}
// the light rolling over a city's altar: ten rings from its middle out and six lengths of its edge, each at its own strength (none: put away)
void AltarRunes(int a_town, const RE::NiPoint3& a_at, float a_yaw, const std::array<float, 16>* a_lit, const RE::NiColor& a_c)
{
	auto it = g_altRunes.find(a_town);
	const bool any = a_lit && std::ranges::any_of(*a_lit, [](float f) { return f > 0.015f; });
	if (!any) {
		if (it != g_altRunes.end() && !a_lit) it->second.Gone(), g_altRunes.erase(it);
		else if (it != g_altRunes.end() && it->second.Root()) it->second.Root()->SetAppCulled(true);
		return;
	}
	if (it == g_altRunes.end()) it = g_altRunes.emplace(a_town, Piece("altar_runes", false)).first;
	auto& p = it->second;
	auto* o = p.Root();
	if (!o) return;
	o->SetAppCulled(false);
	RE::BSVisit::TraverseScenegraphGeometries(o, [&](RE::BSGeometry* g) {
		auto* ep = netimmerse_cast<RE::BSEffectShaderProperty*>(g->GetGeometryRuntimeData().shaderProperty.get());
		auto* m = ep ? static_cast<RE::BSEffectShaderMaterial*>(ep->material) : nullptr;
		if (!m) return RE::BSVisit::BSVisitControl::kContinue;
		const std::string_view n = g->name.c_str();
		const int   i = n.starts_with("Ring") ? n[4] - '0' : n.starts_with("Sec") ? 10 + n[3] - '0' : 0;
		const float k = (*a_lit)[std::clamp(i, 0, 15)];
		g->SetAppCulled(k <= 0.015f);
		m->baseColor = { a_c.red, a_c.green, a_c.blue, 1.0f };
		m->baseColorScale = 2.2f * k;
		return RE::BSVisit::BSVisitControl::kContinue;
	});
	p.Place(a_at, Yaw(a_yaw), 1.0f);
}
void AltarShowReset()
{
	for (auto& p : g_altBeam) if (p.own.obj) p.Gone(), p = Piece{};
	for (auto& [t, p] : g_altRunes) p.Gone();
	g_altRunes.clear();
}
