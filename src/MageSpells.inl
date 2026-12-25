// (Noah, Dec 22: "Keep the fireball it looks great", 18:57 "keep them ... less screen shake") the Battle-mage's Fireball, Ice Lance, Chain Lightning,
// Sunbeam and Overcharge as he approved them: how every piece stands, grows and dies is the clips' own (tools/magespells.py), each shake half of what it
// was. In the hands there is only the calm orb (tools/magehands.py; Classes::DestHands). What they do to the dead is src/DestSpells.inl. Included by
// Gun.cpp after DoomFx.inl.
namespace
{
	// a piece 256 long along +Y stretched from a to b, rolled about its line
	RE::NiMatrix3 Along(const RE::NiPoint3& a_a, const RE::NiPoint3& a_b, float a_roll, float a_w, float a_len = 256.0f)
	{
		RE::NiMatrix3 m = Spellcraft::Facing(a_b - a_a) * RotY(a_roll);
		const float   y = std::max(0.01f, (a_b - a_a).Length() / a_len);
		for (int i = 0; i < 3; ++i) m.entry[i][0] *= a_w, m.entry[i][1] *= y, m.entry[i][2] *= a_w;
		return m;
	}
	RE::NiMatrix3 Tall(float a_z) { RE::NiMatrix3 m; m.entry[2][2] = std::max(0.02f, a_z); return m; }
	// a point's ground, if there is any near enough beneath it
	bool Ground(const RE::NiPoint3& a_at, RE::NiPoint3& a_g) { return GroundUnder(a_at, 170.0f, a_g); }
	void ThrowIce(const RE::NiPoint3& a_at, float a_speed)
	{
		if (g_stones.size() >= 4) return;
		const auto n = g_stones.size();
		ThrowStones(a_at, a_speed, 1.0f);
		if (g_stones.size() == n + 1) g_stones.back().fx = WorldFx(VoidFx("ice_burst"));
	}
}

// ---- Fireball ----
void MageFireBlast(const RE::NiPoint3& a_at, float a_size, bool a_patch)
{
	RE::NiPoint3 g = a_at;
	const bool   ground = Ground(a_at, g);
	Burst("fire_flash", a_at, RE::NiMatrix3{}, 0.30f * a_size, 1.15f * a_size, 0.20f, 1.0f);
	Burst("fire_bloom", g, Yaw(Rnd(0, 6.28f)), 0.22f * a_size, 1.12f * a_size, 0.62f, 1.0f);
	Smoke("fire_burst", g, a_size, 2.8f);
	if (ground) {
		Burst("fire_ring", g, Yaw(Rnd(0, 6.28f)), 0.16f * a_size, 1.10f * a_size, 0.55f, 1.0f);
		SplitGround("fire_ground", g, a_size, 0.13f, a_patch ? 3.1f : 1.5f, 0.6f);
		ThrowStones(g, 330.0f, 1.0f);
	}
	FlashLight(gen::kLightFire, a_at + RE::NiPoint3{ 0, 0, 40.0f }, 0.55f, 2.8f, a_patch ? 0.0f : 0.1f);
	Shake(0.35f, a_at, 0.35f);
	Sfx(gen::Sound::sx_mg_fire_blast, &a_at, 1.0f, 0.05f);
	ThrowBack(a_at, 185.0f * a_size, 9.0f);
	if (a_patch && ground) MageFirePatch(g, a_size);
}
// (Legendary) the ground goes on burning 3 s
void MageFirePatch(const RE::NiPoint3& a_at, float a_size)
{
	RE::NiPoint3 g = a_at;
	if (!Ground(a_at + RE::NiPoint3{ 0, 0, 20.0f }, g)) return;
	Begin(0.0f, Pieces(Piece("fire_patch", false)), [g, a_size](Show& s, float) {
		const float t = s.t, b = std::min(1.0f, t / 0.3f) * std::clamp((3.6f - t) / 0.6f, 0.0f, 1.0f);
		if (s.At(1, 0.15f)) Sfx(gen::Sound::sx_mg_fire_patch, &g, 0.6f), FlashLight(gen::kLightFire, g + RE::NiPoint3{ 0, 0, 40.0f }, 0.6f, 1.5f, 2.6f);
		s.p[0].Light(b);
		s.p[0].Place(g + RE::NiPoint3{ 0, 0, 1.0f }, Tall(0.05f + 0.95f * b), a_size);
		if (s.At(2, 3.0f)) s.p[0].Pour(false);
		return t < 3.7f;
	});
}

// ---- Ice Lance ----
void MageIceShatter(const RE::NiPoint3& a_feet)
{
	const RE::NiPoint3 c = a_feet + RE::NiPoint3{ 0, 0, 70.0f };
	Burst("ice_flash", c, Yaw(Rnd(0, 6.28f)), 0.35f, 1.7f, 0.16f, 1.0f);
	Smoke("ice_shatter", a_feet, 1.0f, 2.4f);
	ThrowIce(a_feet + RE::NiPoint3{ 0, 0, 40.0f }, 330.0f);
	FlashLight(gen::kLightFrost, c, 0.4f, 2.2f, 0.0f);
	Shake(0.25f, c, 0.25f);
	Sfx(gen::Sound::sx_mg_ice_shatter, &c, 1.0f, 0.05f);
}
void MageIceHit(RE::Actor* a_f, const RE::NiPoint3& a_dir)
{
	if (!a_f) return;
	const RE::NiPoint3 c = FoeCentre(a_f), g = Floor(a_f->GetPosition());
	const RE::NiMatrix3 r = Spellcraft::Facing(a_dir);
	Burst("ice_flash", c, r, 0.35f, 1.1f, 0.16f, 1.0f);
	Smoke("ice_hit", c, 1.0f, 1.8f, a_dir);
	ThrowIce(g + RE::NiPoint3{ 0, 0, 14.0f }, 240.0f);
	FlashLight(gen::kLightFrost, c, 0.28f, 1.7f, 0.0f);
	Shake(0.14f, c, 0.2f);
	Sfx(gen::Sound::sx_mg_ice_hit, &c, 0.95f, 0.04f);
	Smoke("ice_chill", g, 1.0f, 2.4f);
	// (rime bristling out of the ground where it struck, drawn back into it 2.3 s later)
	const std::string rime = fmt::format("ice_rime{}", std::rand() % 3);
	Begin(0.0f, Pieces(Piece(rime.c_str(), false)), [g, y = Spellcraft::Facing({ a_dir.x, a_dir.y, 0.0f })](Show& s, float) {
		const float e = 1 - std::pow(1 - std::min(1.0f, s.t / 0.16f), 3.0f), k = std::clamp((s.t - 2.3f) / 0.4f, 0.0f, 1.0f);
		s.p[0].Place(g - RE::NiPoint3{ 0, 0, 34.0f * (1 - e) + 60.0f * k }, y, 1.0f);
		return k < 1.0f;
	});
}
// (Legendary) frozen solid where it stands, until a_frozen says no: broken by a blow before its time it shatters, left alone the ice sinks away
void MageIceTomb(RE::Actor* a_f, float a_secs, std::function<bool()> a_frozen)
{
	if (!a_f) return;
	const RE::NiPoint3 g = Floor(a_f->GetPosition());
	const RE::NiPoint3 c = g + RE::NiPoint3{ 0, 0, 60.0f };
	Sfx(gen::Sound::sx_mg_ice_freeze, &c, 0.95f, 0.1f);
	FlashLight(gen::kLightFrost, c, 0.5f, 1.6f, 0.2f);
	Begin(0.0f, Pieces(Piece("ice_tomb", false)), [g, a_secs, a_frozen, y = Rnd(0, 6.28f)](Show& s, float) {
		const float f = std::min(1.0f, s.t / 0.22f), e = 1 - std::pow(1 - f, 3.0f), k = std::clamp((s.t - a_secs) / 0.5f, 0.0f, 1.0f);
		if (s.t < a_secs - 0.08f && !a_frozen()) { MageIceShatter(g); return false; }
		s.p[0].Light(1.0f + 1.5f * std::exp(-s.t * 5.0f));
		s.p[0].Place(g - RE::NiPoint3{ 0, 0, 84.0f * (1 - e) + 130.0f * k }, Yaw(y), 0.72f + 0.28f * e);
		return k < 1.0f;
	});
}

// ---- Chain Lightning, while it is held ----
namespace
{
	struct LiveChain
	{
		bool on = false;
		float t = 0, wall = 0;
		int step = -1;
		std::array<Props::HBeam, 3> hand;         // (three bolts from the palm, one lit at a time)
		std::vector<Piece> link, crawl;           // (two to a jump; one on each of the struck)
		std::unordered_map<RE::FormID, float> born, burn;
	};
	LiveChain g_chain;
}
void MageChainOff()
{
	auto& c = g_chain;
	if (!c.on) return;
	c.on = false;
	for (auto& h : c.hand) Props::HBeamOff(h);
	for (auto& p : c.link) p.Gone();
	for (auto& p : c.crawl) p.Gone();
	c.link.clear(), c.crawl.clear(), c.born.clear(), c.burn.clear();
}
// a_on: the struck, each with the one it jumped from (-1: from the hand); none: it runs to a_to
void MageChain(const RE::NiPoint3& a_from, const RE::NiPoint3& a_to, const std::vector<std::pair<RE::ActorHandle, int>>& a_on, float a_delta)
{
	auto& c = g_chain;
	if (!c.on) {
		c.on = true, c.t = 0, c.step = -1, c.wall = 0;
		Sfx(gen::Sound::sx_mg_chain_strike, nullptr, 0.95f);
		Shake(0.18f, a_from, 0.25f);
		FlashLight(gen::kLightShock, a_from, 0.2f, 1.6f, 0.0f);
	}
	c.t += a_delta;
	Props::BeamSound(0, gen::Sound::sx_mg_chain_loop);
	const int  k = static_cast<int>(c.t * 20.0f);
	const bool fresh = k != c.step;
	c.step = k;
	static float roll[8]{}, pulse = 1.0f;
	if (fresh) { for (auto& r : roll) r = Rnd(0, 6.28f); pulse = Rnd(0.72f, 1.22f); }
	// from the hand
	const int n = std::clamp(static_cast<int>(std::ceil((a_to - a_from).Length() / 256.0f)), 1, 11);
	for (int v = 0; v < 3; ++v) {
		std::vector<std::string> names;
		for (int i = 0; i < n; ++i) names.push_back(VoidFx(fmt::format("chain_bolt{}", (v * 2 + i) % 6).c_str()));
		Props::HBeamLay(c.hand[v], names, a_from, a_to, RotY(roll[v]), 400.0f);
		if (c.hand[v].root) c.hand[v].root->SetAppCulled(v != k % 3);
	}
	if (a_on.empty() && (c.wall -= a_delta) <= 0) c.wall = 0.22f, Smoke("chain_spark", a_to, 0.7f, 0.9f);   // (earthing in the wall or the ground)
	std::vector<RE::NiPoint3> at(a_on.size());
	std::vector<RE::Actor*>   who(a_on.size(), nullptr);
	std::vector<RE::NiPointer<RE::Actor>> keep;
	for (std::size_t i = 0; i < a_on.size(); ++i) if (auto a = a_on[i].first.get()) at[i] = FoeCentre(a.get()), who[i] = a.get(), keep.push_back(a);
	while (c.link.size() < 8) c.link.emplace_back(fmt::format("chain_bolt{}", (c.link.size() * 5 + 1) % 6).c_str(), false);
	while (c.crawl.size() < 5) c.crawl.emplace_back(fmt::format("chain_crawl{}", c.crawl.size() % 4).c_str(), false);
	for (int i = 0; i < 5; ++i) {
		const bool live = i < static_cast<int>(a_on.size()) && who[i] && (i == 0 || c.t > 0.05f);
		if (!live) { c.crawl[i].Place(a_from, RE::NiMatrix3{}, 0.001f); if (i) c.link[i * 2 - 2].Place(a_from, RE::NiMatrix3{}, 0.001f), c.link[i * 2 - 1].Place(a_from, RE::NiMatrix3{}, 0.001f); continue; }
		const RE::NiPoint3 feet = who[i]->GetPosition();
		const auto id = who[i]->GetFormID();
		if (!c.born.count(id)) {
			c.born[id] = c.t, c.burn[id] = 0;
			Smoke("chain_spark", at[i], 1.0f, 1.2f);
			Burst("chain_flash", at[i], RE::NiMatrix3{}, 0.35f, 1.1f, 0.16f, 1.0f);
			if (i) Sfx(gen::Sound::sx_mg_chain_arc, &at[i], 0.75f, 0.05f);
			FlashLight(gen::kLightShock, at[i], 0.35f, 1.8f, 0.3f);
			RE::NiPoint3 g;
			if (Ground(feet + RE::NiPoint3{ 0, 0, 30.0f }, g)) SplitGround("chain_ground", g, 1.0f, 0.11f, 1.1f, 0.7f);
		}
		if ((c.burn[id] -= a_delta) <= 0) c.burn[id] = 0.55f, Smoke("chain_burn", feet, 1.0f, 1.0f);
		c.crawl[i].Light(pulse);
		c.crawl[i].Place(feet, Yaw(roll[i + 3 > 7 ? 7 : i + 3]), std::clamp(who[i]->GetScale(), 0.6f, 2.5f));
		if (!i) continue;
		const int pr = std::clamp(a_on[i].second, 0, static_cast<int>(at.size()) - 1);
		for (int v = 0; v < 2; ++v) {
			auto& p = c.link[(i - 1) * 2 + v];
			if (v != k % 2 || !who[pr]) { p.Place(a_from, RE::NiMatrix3{}, 0.001f); continue; }
			p.Light(pulse * 0.9f);
			p.Place(at[pr], Along(at[pr], at[i], roll[(i + v) % 8], 0.72f), 1.0f);
		}
	}
}

// ---- the Sunbeam, while it is held: grown out of the palm, and let go running on out of it to where it struck ----
namespace
{
	Props::HBeam g_msun;
	std::vector<Piece> g_msunEnd;   // (where it lands: its blaze, its spray)
	float g_msunT = 0;
}
void MageSunOff(const RE::NiPoint3& a_from, const RE::NiPoint3& a_to)
{
	Props::HBeamOff(g_msun);
	for (auto& p : g_msunEnd) if (&p != &g_msunEnd.back()) p.Gone();
	if (g_msunEnd.size() > 1) {
		std::vector<Piece> v;
		v.push_back(std::move(g_msunEnd.back()));
		v[0].Pour(false);
		Begin(0.0f, std::move(v), [](Show& s, float) { return s.t < 1.4f; });
	}
	g_msunEnd.clear(), g_msunT = 0;
	const RE::NiPoint3 d = a_to - a_from;
	const int n = std::clamp(static_cast<int>(std::ceil(d.Length() / 256.0f)), 1, 10);
	std::vector<Piece> v;
	for (int i = 0; i < n; ++i) v.emplace_back("sun_beam", false);
	Begin(0.0f, std::move(v), [a_from, a_to, d, n](Show& s, float) {
		const float a = std::min(1.0f, s.t / 0.30f);
		if (a >= 1) return false;
		const RE::NiPoint3 p0 = a_from + d * a, q = (a_to - p0) * (1.0f / n);
		for (int i = 0; i < n; ++i) s.p[i].Light(1 - a * 0.5f), s.p[i].Place(p0 + q * static_cast<float>(i), Along(p0, p0 + q, 0.0f, 1.0f - 0.4f * a), 1.0f);
		return true;
	});
}
void MageSun(const RE::NiPoint3& a_from, const RE::NiPoint3& a_to, float a_grown, bool a_struck, float a_delta)
{
	if (g_msunEnd.empty()) {
		g_msunEnd.emplace_back("sun_hit", false), g_msunEnd.emplace_back("sun_spray", false);
		Sfx(gen::Sound::sx_mg_sun_start, nullptr, 0.95f);
		FlashLight(gen::kLightSun, a_from, 0.4f, 1.4f, 0.1f);
	}
	g_msunT += a_delta;
	Props::BeamSound(1, gen::Sound::sx_mg_sun_loop);
	const RE::NiPoint3 d = a_to - a_from;
	const int n = std::clamp(static_cast<int>(std::ceil(d.Length() / 256.0f)), 1, 11);
	std::vector<std::string> names;
	for (int i = 0; i < n; ++i) names.push_back(VoidFx(i ? "sun_beam" : "sun_beam0"));
	Props::HBeamLay(g_msun, names, a_from, a_to, Props::NoRoll(), 400.0f);
	if (a_grown < 0.8f) return;
	const RE::NiMatrix3 f = Spellcraft::Facing(d);
	g_msunEnd[0].Place(a_to, f * RotY(g_msunT * 2.2f), (a_struck ? 0.85f : 0.62f) * (1 + 0.1f * std::sin(g_msunT * 61) * std::sin(g_msunT * 37)));
	g_msunEnd[1].Place(a_to, f, 1.0f);
	static float lit = 0;
	if ((lit -= a_delta) <= 0) lit = 0.35f, FlashLight(gen::kLightSun, a_to - d * (40.0f / std::max(40.0f, d.Length())) + RE::NiPoint3{ 0, 0, 26.0f }, 0.35f, 1.7f, 0.3f);
}
void MageSunSear(RE::Actor* a_f)
{
	if (!a_f) return;
	const RE::NiPoint3 c = FoeCentre(a_f);
	Sfx(gen::Sound::sx_mg_sun_sear, &c, 0.8f, 0.25f);
	Smoke("sun_burn", a_f->GetPosition(), 1.0f, 1.8f);
}
void MageSunScorch(const RE::NiPoint3& a_at, float a_size)
{
	RE::NiPoint3 g;
	if (!Ground(a_at + RE::NiPoint3{ 0, 0, 20.0f }, g)) return;
	Begin(0.0f, Pieces(Piece("sun_scorch", false), Piece("sun_flames", false)), [g, a_size, y = Rnd(0, 6.28f)](Show& s, float) {
		const float b = std::min(1.0f, s.t / 0.22f) * std::clamp((2.0f - s.t) / 0.4f, 0.0f, 1.0f);
		s.p[0].Light(0.7f * b), s.p[0].Place(g + RE::NiPoint3{ 0, 0, 1.0f }, Yaw(y), a_size * (0.35f + 0.65f * std::min(1.0f, s.t / 0.12f)));
		s.p[1].Light(b), s.p[1].Place(g, Yaw(y * 2) * Tall(0.05f + 0.95f * b), a_size);
		return s.t < 2.0f;
	});
}

// the Ice Lance in the hand while it is drawn back (Dec 25, the approved cast; tools/castscenes.py lance)
namespace { std::vector<Piece> g_mlance[2]; }
void MageLanceDrawn(int a_hand, const RE::NiPoint3& a_palm, const RE::NiPoint3& a_dir, float a_u, float a_t)
{
	auto& l = g_mlance[a_hand ? 1 : 0];
	if (l.empty()) l.emplace_back("ice_lance", false);
	const bool    fp = FirstPerson();
	const float   w = (fp ? 0.24f : 0.42f) * a_u, y = fp ? 0.10f + 0.42f * a_u : 0.12f + 0.55f * a_u;
	RE::NiMatrix3 m = Spellcraft::Facing(a_dir) * RotY(a_t * 3);
	for (int r = 0; r < 3; ++r) m.entry[r][0] *= w, m.entry[r][1] *= y, m.entry[r][2] *= w;
	l[0].Light(a_u);
	l[0].Place(a_palm + a_dir * 4.0f, m, 1.0f);
}
void MageLanceOff(int a_hand)
{
	auto& l = g_mlance[a_hand ? 1 : 0];
	for (auto& p : l) p.Gone();
	l.clear();
}

// ---- Overcharge: two different spells, one in each hand, drawn together before you and thrown as one ----
namespace
{
	const char* const kOverEl[4] = { "fire", "frost", "arcane", "void" };
	const char* const kOverBolt[4] = { "fire_ball", "ice_lance", "arcane_serpent", "rift_shard" };
	std::uint32_t OverLight(int e) { return e == 0 ? gen::kLightFire : e == 1 ? gen::kLightFrost : e == 2 ? gen::kLightArcane : gen::kLightVoid; }
	std::string OverN(const char* a_p, int a_e) { return fmt::format("over_{}_{}", a_p, kOverEl[std::clamp(a_e, 0, 3)]); }
}
// a_palm(left): where that palm is now; the two are wound into one over a_secs
void MageOverGather(int a_left, int a_right, float a_secs, std::function<RE::NiPoint3(bool)> a_palm)
{
	Sfx(gen::Sound::sx_mg_over_charge, nullptr, 0.95f);
	Begin(0.0f, Pieces(Piece(OverN("draw", a_left).c_str(), false), Piece(OverN("draw", a_right).c_str(), false), Piece(kOverBolt[a_left], false), Piece(kOverBolt[a_right], false), Piece("over_knot", false)),
		[=](Show& s, float) {
			const float t = s.t, u = std::min(1.0f, t / a_secs);
			if (t >= a_secs + 0.02f) return false;
			// (Dec 25, the approved cast) between the palms now, that the hands themselves bring together
			const RE::NiPoint3 L = a_palm(true), R = a_palm(false), f = SwingDir(), k = (L + R) * 0.5f + RE::NiPoint3{ 0, 0, 1.5f };
			const float q = std::min(1.0f, (t + 0.05f) / 0.25f), z = FirstPerson() ? 0.24f : 1.0f;
			for (int i = 0; i < 2; ++i) {
				const RE::NiPoint3 h = i ? R : L;
				s.p[i].Light(q * 0.8f);
				s.p[i].Place(h, Along(h, k, t * 7 * (i ? -1.0f : 1.0f), z, 100.0f), 1.0f);
				const float rr = (14 * std::pow(1 - u, 0.7f) + 7) * z, an = t * (9 + 16 * u) + i * kPi;
				s.p[2 + i].Place(k + Spellcraft::Facing(f) * RE::NiPoint3{ std::cos(an) * rr, 0, std::sin(an) * rr }, Spellcraft::Facing(f), (0.16f + 0.30f * u) * z);
			}
			s.p[4].Light(q * (0.4f + 0.6f * u));
			s.p[4].Place(k, Yaw(t * 5), (0.2f + 0.7f * u * u) * z);
			return true;
		});
}
// the two in flight, wound round each other; a_over: it has struck
void MageOverFly(int a_a, int a_b, const RE::NiPoint3& a_from, const RE::NiPoint3& a_dir, float a_speed, std::shared_ptr<bool> a_over)
{
	Sfx(gen::Sound::sx_mg_over_loose, nullptr, 1.0f);
	Shake(0.20f, a_from, 0.25f);
	FlashLight(OverLight(a_a), a_from + a_dir * 30.0f, 0.25f, 1.6f, 0.0f);
	const RE::NiMatrix3 f = Spellcraft::Facing(a_dir);
	Begin(0.0f, Pieces(Piece(kOverBolt[a_a], false), Piece(kOverBolt[a_b], false), Piece(OverN("helix", a_a).c_str(), false), Piece(OverN("helix", a_b).c_str(), false)), [=](Show& s, float) {
		if (*a_over || s.t > 3.0f) return false;
		const RE::NiPoint3 p = a_from + a_dir * (a_speed * s.t);
		const float an = s.t * 15, gr = std::min(1.0f, s.t / 0.12f);
		for (int i = 0; i < 2; ++i) {
			const float w = an + i * kPi;
			s.p[i].Place(p + f * RE::NiPoint3{ std::cos(w) * 13, 0, std::sin(w) * 13 }, f, 0.62f + 0.3f * gr);
			RE::NiMatrix3 h = f * RotY(-w);
			for (int r = 0; r < 3; ++r) h.entry[r][1] *= 0.2f + 0.8f * gr;
			s.p[2 + i].Place(p, h, 1.0f);
		}
		return true;
	});
}
void MageOverBlast(const RE::NiPoint3& a_at, const RE::NiPoint3& a_dir, int a_a, int a_b, float a_radius)
{
	const float k = a_radius / 262.0f;
	RE::NiPoint3 g = a_at;
	const bool   ground = Ground(a_at, g);
	const RE::NiMatrix3 f = Spellcraft::Facing(a_dir);
	Burst("over_flash", a_at, RE::NiMatrix3{}, 0.16f * k, 1.0f * k, 0.14f, 1.0f);
	Burst(OverN("wheel", a_a).c_str(), a_at, f, 0.16f * k, 1.35f * k, 0.34f, 1.0f);
	Burst(OverN("wheel", a_b).c_str(), a_at, f, 0.16f * k, 1.50f * k, 0.38f, 1.0f);
	for (int e : { a_a, a_b }) {
		if (e == 0) {
			Burst("fire_flash", a_at, RE::NiMatrix3{}, 0.2f * k, 1.4f * k, 0.20f, 1.0f), Burst("fire_bloom", g, Yaw(1.0f), 0.2f * k, 1.32f * k, 0.66f, 1.0f), Smoke("fire_burst", g, 1.1f * k, 2.8f);
			if (ground) Burst("fire_ring", g, Yaw(0.4f), 0.16f * k, 1.38f * k, 0.6f, 1.0f), SplitGround("fire_ground", g, 1.2f * k, 0.13f, 1.7f, 0.5f);
		} else if (e == 1) {
			Burst("ice_flash", a_at, f, 0.35f * k, 2.1f * k, 0.24f, 1.0f), Smoke("ice_shatter", g, 1.2f * k, 2.4f);
			if (ground) {
				ThrowIce(g, 460.0f);
				Begin(0.0f, Pieces(Piece("ice_rime0", false), Piece("ice_rime1", false), Piece("ice_rime2", false), Piece("ice_rime0", false), Piece("ice_rime1", false), Piece("ice_rime2", false), Piece("ice_rime0", false)), [g, k](Show& s, float) {
					const float up = 1 - std::pow(1 - std::clamp((s.t - 0.05f) / 0.18f, 0.0f, 1.0f), 3.0f), c = std::clamp((s.t - 1.7f) / 0.5f, 0.0f, 1.0f);
					for (int i = 0; i < 7; ++i) {
						const float an = i * 0.8976f, rr = 205.0f * k * (1 + 0.1f * std::sin(i * 5.0f));
						s.p[i].Place(g + RE::NiPoint3{ std::cos(an) * rr, std::sin(an) * rr, -44 * (1 - up) - 60 * c }, Yaw(an - kPi / 2), 1.05f);
					}
					return c < 1.0f;
				});
			}
		} else if (e == 2) Smoke("serpent_sparks", a_at, 1.6f * k, 1.8f), Smoke("serpent_motes", a_at, 1.6f * k, 1.4f);
		else Burst("rift_blast", a_at, RE::NiMatrix3{}, 0.28f * k, 1.1f * k, 0.30f, 1.0f), Smoke("rift_snap_motes", a_at, k, 1.8f);
	}
	if ((a_a == 0 && a_b == 1) || (a_a == 1 && a_b == 0)) Smoke("over_steam", g, k, 2.6f);
	if (ground) ThrowStones(g, 360.0f, 1.0f);
	FlashLight(OverLight(a_a), a_at + RE::NiPoint3{ 0, 0, 60.0f }, 0.5f, 3.0f, 0.0f), FlashLight(OverLight(a_b), a_at + RE::NiPoint3{ 0, 0, 40.0f }, 0.6f, 2.2f, 0.0f);
	Shake(0.5f, a_at, 0.45f);
	Sfx(gen::Sound::sx_mg_over_blast, &a_at, 1.0f);
	ThrowBack(a_at, a_radius, 12.0f);
}
