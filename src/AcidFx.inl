// (Noah, Dec 23, 18:12: "Acid Ball looks great" - "keep that") the sickle's Acid Ball and Acid Shockwave as he approved them: how every piece stands, grows and dies is
// the clips' own (tools/acidspells.py reel_ball, reel_wave), number for number. What they do to the dead is src/ClassMoves.inl. Included by Gun.cpp after NecroFx.inl.
namespace
{
	RE::NiMatrix3 Squashed(RE::NiMatrix3 m, float a_x, float a_y, float a_z)
	{
		const float k[3] = { a_x, a_y, std::max(0.01f, a_z) };
		for (int i = 0; i < 3; ++i) for (int j = 0; j < 3; ++j) m.entry[i][j] *= k[j];
		return m;
	}
	// (Dec 23, seen in his game: by day the liquid read as black) its paint is made for daylight now; by night it is taken down so it doesn't shine
	float AcidLit()
	{
		auto* c = RE::Calendar::GetSingleton();
		const float h = c ? c->GetHour() : 12.0f;
		return 0.42f + 0.58f * std::clamp(std::min(h - 5.0f, 20.5f - h) / 2.0f, 0.0f, 1.0f);
	}
	constexpr float kAcidRoll = 0.52f;   // (the wave's run out to 5 m)
}
// the lash of it coming off the blade as it is flung
void AcidCast(const RE::NiPoint3& a_from, const RE::NiPoint3& a_dir)
{
	Burst("acid_cast", a_from, Spellcraft::Facing(a_dir), 0.45f, 1.2f, 0.22f, 1.0f);
	Sfx(gen::Sound::sx_acid_cast, &a_from, 1.0f, 0.05f);
}
// the ball bursts: its crown of liquid thrown up, the torn sheet under it, puddles running out to 5 m and hissing away
void AcidBurst(const RE::NiPoint3& a_at, float a_k)   // (a_k: Volatile Acid, its reach)
{
	RE::NiPoint3 g = a_at;
	const bool   ground = Ground(a_at, g);
	Smoke("acid_burst", g, a_k, 2.8f);
	Sfx(gen::Sound::sx_acid_burst, &a_at, 1.0f, 0.05f);
	Shake(0.22f, a_at, 0.2f);
	FlashLight(gen::kLightCurse, g + RE::NiPoint3{ 0, 0, 40.0f }, 0.9f, 1.7f, 0.05f);
	const RE::NiMatrix3 turn = Yaw(Rnd(0, 6.28f)), lie = LandLie(g, 200.0f);
	Begin(0.0f, Pieces(Piece("acid_crown", false), Piece("acid_sheet", false), Piece("acid_pool", false)), [g, ground, turn, lie, a_k](Show& s, float) {
		const float a = s.t;
		if (float f = a / 0.62f; f < 1) {
			const float e = 1 - std::pow(1 - f, 2.2f), w = (0.18f + 1.12f * e) * a_k;
			s.p[0].Light(AcidLit());
			s.p[0].Place(g + RE::NiPoint3{ 0, 0, 46.0f * (1 - f) * (1 - f) - 120.0f * std::pow(std::max(0.0f, f - 0.55f), 1.3f) }, Squashed(turn, w, w, 0.25f + 1.05f * std::sin(3.14159f * std::min(1.0f, 0.12f + f * 0.80f))), 1.0f);
		} else if (s.At(1, 0.62f)) s.p[0].Gone();
		if (float f = a / 0.32f; f < 1) {
			const float e = 1 - (1 - f) * (1 - f), w = (0.2f + 1.5f * e) * a_k;
			s.p[1].Light((1 - f * f) * AcidLit()), s.p[1].Place(g, Squashed(turn, w, w, 0.62f * std::sin(3.14159f * std::min(1.0f, 0.1f + f * 0.9f))), 1.0f);
		} else if (s.At(2, 0.32f)) s.p[1].Gone();
		if (!ground) return a < 0.7f;
		const float e = 1 - std::pow(1 - std::clamp(a / 0.34f, 0.0f, 1.0f), 3.0f), k = std::clamp((a - 2.1f) / 0.8f, 0.0f, 1.0f), w = (0.06f + 0.94f * e) * a_k;
		if (s.At(3, 2.1f)) s.p[2].Pour(false);
		s.p[2].Light(AcidLit() * (1 - k) * (0.55f + 0.45f * std::exp(-a * 2)));
		s.p[2].Place(g + RE::NiPoint3{ 0, 0, 0.8f }, Squashed(lie * turn, w, w, 1 - k), 1.0f);
		return a < 3.0f;
	});
}
// the Shockwave: a breaking wave of it, knee high, rolling out to 5 m, its puddles left behind it
void AcidWave(const RE::NiPoint3& a_at, float a_k)
{
	RE::NiPoint3 g = Floor(a_at);
	Smoke("acid_wave_burst", g, a_k, 2.4f);
	Sfx(gen::Sound::sx_acid_wave, &a_at, 1.0f, 0.05f);
	Shake(0.26f, a_at, 0.24f);
	FlashLight(gen::kLightCurse, g + RE::NiPoint3{ 0, 0, 40.0f }, 0.9f, 1.6f, 0.2f);
	const RE::NiMatrix3 turn = Yaw(Rnd(0, 6.28f)), lie = LandLie(g, 250.0f);
	Begin(0.0f, Pieces(Piece("acid_wave", false), Piece("acid_pool", false)), [g, turn, lie, a_k](Show& s, float) {
		const float a = s.t, f = std::min(1.0f, a / kAcidRoll), e = 1 - std::pow(1 - f, 1.7f), w = (0.10f + 0.90f * e) * a_k;
		static constexpr float T[5] = { 0, 0.10f, 0.34f, kAcidRoll, kAcidRoll + 0.26f }, H[5] = { 0.15f, 1.15f, 1.1f, 0.85f, 0.0f };
		float h = 0;
		for (int i = 0; i < 4; ++i) if (a >= T[i] && a < T[i + 1]) h = H[i] + (H[i + 1] - H[i]) * (a - T[i]) / (T[i + 1] - T[i]);
		if (a < kAcidRoll + 0.26f) s.p[0].Light(AcidLit() * std::min(1.0f, h * 1.3f)), s.p[0].Place(g, Squashed(lie * turn, w, w, h), 1.0f);
		else if (s.At(1, 0)) s.p[0].Gone();
		const float k = std::clamp((a - 2.3f) / 0.8f, 0.0f, 1.0f), pw = (0.08f + 0.92f * e) * a_k;
		if (s.At(2, 2.3f)) s.p[1].Pour(false);
		s.p[1].Light(AcidLit() * (1 - k) * (0.45f + 0.4f * std::exp(-a * 1.5f)));
		s.p[1].Place(g + RE::NiPoint3{ 0, 0, 0.8f }, Squashed(lie * turn, pw, pw, 1 - k), 1.0f);
		return a < 3.2f;
	});
}
// how long after the blow the wave reaches one that far off
float AcidWaveReach(float a_far) { return kAcidRoll * (1 - std::pow(1 - std::clamp(a_far / 350.0f, 0.0f, 1.0f), 1 / 1.7f)); }
