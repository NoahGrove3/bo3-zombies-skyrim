// (Noah, Dec 8: "I want new ideas for all of the flasks" - his six) the Alchemist's flasks, made new (Dec 9, his picks: crowd control,
// less raw damage - the effect does the work; bigger and stronger each tier, a new layer at Legendary; the lasting ones 3-4 s). Each
// slot keeps its place in the Armory's unlock order (his pick, "as listed"): 0 Dragonfire (free), 1 Stormcaller (2nd city), 2 Draugr's
// Breath (4th), 3 Aetherium Shard (6th), 4 Gravewell (8th), 5 Thu'um (9th).
//
// Every look is built only from Skyrim's own effects (the effects map's CurseOfAlduin\fx\fl_* names stand for them), two or three
// for each, for his pick from the clips (dev: flasklook <slot> <0|1|2>).

int g_flaskLook[6] = { 0, 0, 0, 0, 0, 0 };
constexpr const char* kFlaskKey[6] = { "dragonfire", "storm", "draugr", "aetherium", "gravewell", "thuum" };
constexpr int kFlaskLooks[6] = { 3, 2, 2, 2, 2, 3 };

float FlaskReach(int a_t) { return 1.0f + 0.15f * static_cast<float>(std::clamp(a_t, 0, 3)); }                 // (each tier 15% wider)
float FlaskHit(int a_t) { return TierPace(a_t) * (0.7f + 0.3f * Arcana::Power()) * (1.0f + 0.25f * static_cast<float>(std::clamp(a_t, 0, 3))); }  // (and a quarter stronger)
// (his pick: "Short (5-10 s)", Gravewell and Thu'um 10 s; "a bit shorter each tier": ~10% a tier, ~30% at Legendary)
float FlaskRecharge(int a_el, int a_t)
{
	static constexpr float kBase[6] = { 6.0f, 8.0f, 7.0f, 8.0f, 10.0f, 10.0f };
	return kBase[std::clamp(a_el, 0, 5)] * (1.0f - 0.1f * static_cast<float>(std::clamp(a_t, 0, 3))) * (Kit::ArmourTier(coffer::kAlchemist) >= 1 ? 0.85f : 1.0f) * Perks::FlaskCostMult();
}
std::string FlaskFx(int a_el, const char* a_part) { return fmt::format("CurseOfAlduin\\fx\\fl_{}{}_{}.nif", kFlaskKey[a_el], g_flaskLook[a_el], a_part); }
float WholeHealth() { return Director::RoundHealth() * gen::kRounds.hpScale; }

// ---- 0  Dragonfire Flask: "a pool of dragon's-breath flame rolling across the ground a few seconds" ----
struct RollingFire { RE::NiPoint3 at, dir; float t = 0, step = 0; int tier = 0; };
std::vector<RollingFire> g_rollFire;
std::unordered_map<RE::FormID, float> g_onFire;   // (who's burning, until when on g_flaskClock)
float g_flaskClock = 0;
constexpr float kRollSecs = 3.5f, kRollDist = 420.0f;
void SetAlight(RE::Actor* a_f, int a_t)
{
	if (!a_f || a_f->IsDead()) return;
	auto& until = g_onFire[a_f->GetFormID()];
	if (until > g_flaskClock + 0.4f) return;   // (still burning: renewed near its end, never stacked)
	// the fire debuff: 6% of one of the dead a second for 2 s (Shadowflame burns twice this)
	Gun::Burn(a_f, WholeHealth() * 0.06f * FlaskHit(a_t), 2.0f, 0);
	until = g_flaskClock + 4.0f;   // (Dec 20, the audit: every fire burn lasts 4 s since Dec 14 - renewed at 2 s it was laid twice over)
}
void TickRollingFire(float a_delta)
{
	for (auto& r : g_rollFire) {
		r.t += a_delta;
		const float rad = 150.0f * FlaskReach(r.tier);
		const RE::NiPoint3 front = r.at + r.dir * (kRollDist * FlaskReach(r.tier) * std::min(1.0f, r.t / kRollSecs));
		if ((r.step -= a_delta) <= 0 && r.t < kRollSecs) {
			r.step = 0.3f;
			Gun::QueueFx(FlaskFx(0, "roll"), front, FlaskReach(r.tier), 0.0f, 1.4f, true);
		}
		static float tick = 0;
		if ((tick -= a_delta) <= 0) {
			tick = 0.25f;
			// everything the flame has crossed and is still burning on (the last 1.4 s of its path)
			const float back = kRollDist * FlaskReach(r.tier) * std::min(1.0f, 1.4f / kRollSecs);
			for (auto* f : NearFoes(front - r.dir * (back * 0.5f), rad + back * 0.5f, 24)) {
				RE::NiPoint3 d = f->GetPosition() - front; d.z = 0;
				const float along = -(d.x * r.dir.x + d.y * r.dir.y);
				const float across = std::abs(d.x * r.dir.y - d.y * r.dir.x);
				if (along > -rad && along < back + rad * 0.5f && across < rad) SetAlight(f, r.tier);
			}
		}
	}
	std::erase_if(g_rollFire, [](const RollingFire& r) { return r.t > kRollSecs + 1.4f; });
	// (Legendary, his pick "Spreading fire": a burning zombie lights others it touches)
	static float spread = 0;
	if ((spread -= a_delta) <= 0) {
		spread = 0.5f;
		const int t0 = std::clamp(Kit::FlaskTier(0), 0, 3);
		if (t0 >= 3) {
			std::vector<RE::Actor*> lit;
			for (auto& [id, until] : g_onFire) if (until > g_flaskClock) if (auto* a = RE::TESForm::LookupByID<RE::Actor>(id); a && !a->IsDead()) lit.push_back(a);
			for (auto* a : lit) for (auto* f : NearFoes(a->GetPosition(), 110.0f, 6)) if (f != a && g_onFire[f->GetFormID()] < g_flaskClock) {
				SetAlight(f, t0);
				Gun::QueueFx(FlaskFx(0, "catch"), f->GetPosition(), 0.6f, 0.0f, 1.0f, false);
			}
		}
	}
	if (g_onFire.size() > 200) std::erase_if(g_onFire, [](const auto& e) { return e.second < g_flaskClock; });
}

// ---- 1  Stormcaller Flask: "a storm cloud dropping real lightning bolts on the dead below for 4 s" ----
struct Storm { RE::NiPoint3 at; float t = 0, next = 0.3f; int tier = 0; bool final = false; };
std::vector<Storm> g_storms;
constexpr float kStormSecs = 3.5f, kStormHigh = 520.0f;
void StormBolt(const RE::NiPoint3& a_from, const RE::NiPoint3& a_to, float a_size)
{
	Gun::LightningArc(a_from, a_to, 0.0f);
	Gun::QueueFx(FlaskFx(1, "strike"), a_to, a_size, 0.0f, 0.8f, false);
	Gun::BlastSound("runeshock", a_to, 0.7f);
}
void TickStorms(float a_delta)
{
	static std::mt19937 rng{ 99u };
	for (auto& s : g_storms) {
		s.t += a_delta;
		const float rad = 300.0f * FlaskReach(s.tier);
		const RE::NiPoint3 cloud = s.at + RE::NiPoint3{ 0, 0, kStormHigh };
		if (s.t < kStormSecs && (s.next -= a_delta) <= 0) {
			s.next = 0.55f - 0.05f * static_cast<float>(s.tier);
			// a bolt onto one of the dead under it (the nearest few, in turn), or the ground if none: a stun and a share of one
			auto foes = NearFoes(s.at, rad, 6);
			RE::NiPoint3 to;
			RE::Actor* hit = nullptr;
			if (!foes.empty()) hit = foes[std::uniform_int_distribution<std::size_t>(0, foes.size() - 1)(rng)], to = hit->GetPosition();
			else {
				const float an = std::uniform_real_distribution<float>(0.0f, 6.2832f)(rng), rr = std::uniform_real_distribution<float>(0.2f, 0.9f)(rng) * rad;
				to = s.at + RE::NiPoint3{ rr * std::cos(an), rr * std::sin(an), 0.0f };
			}
			StormBolt(cloud + RE::NiPoint3{ std::uniform_real_distribution<float>(-60.0f, 60.0f)(rng), std::uniform_real_distribution<float>(-60.0f, 60.0f)(rng), 0.0f }, to + RE::NiPoint3{ 0, 0, 8.0f }, 0.8f);
			if (hit) {
				Gun::HurtOne(hit, 0.15f * FlaskHit(s.tier));
				Gun::Knock(hit, 0.7f);   // (the shock's stun: they reel)
			}
		}
		// (Legendary, his pick "Final strike": one huge bolt at the end that stuns everything under it)
		if (s.tier >= 3 && !s.final && s.t >= kStormSecs) {
			s.final = true;
			for (int k = 0; k < 3; ++k) Gun::LightningArc(cloud + RE::NiPoint3{ k * 30.0f - 30.0f, 0, 0 }, s.at + RE::NiPoint3{ 0, 0, 6.0f }, 0.04f * k);
			Gun::QueueFx(FlaskFx(1, "final"), s.at, 1.6f * FlaskReach(s.tier), 0.0f, 1.2f, false);
			Gun::BlastSound("lightmassive", s.at, 0.9f);
			for (auto* f : NearFoes(s.at, rad, 20)) { Gun::HurtOne(f, 0.3f * FlaskHit(s.tier)); Gun::Knock(f, 1.2f); }
		}
	}
	std::erase_if(g_storms, [](const Storm& s) { return s.t > kStormSecs + 0.6f; });
}

// ---- 2  Draugr's Breath: "ancient tomb frost: the dead freeze solid, the next hit shatters them" ----
std::unordered_map<RE::FormID, std::pair<float, int>> g_frozen;   // (frozen until, by the flask's tier)
constexpr float kFrozenSecs = 2.0f;   // (his pick: 2 s)
void Shatter(RE::Actor* a_a, int a_t, int a_depth)
{
	if (!a_a || a_a->IsDead()) return;
	g_frozen.erase(a_a->GetFormID());
	const RE::NiPoint3 at = a_a->GetPosition();
	if (a_t > 0) {   // (tier 0: Ice Lance's - its ice bursts as src/MageSpells.inl has it)
		Gun::QueueFx(FlaskFx(2, "shatter"), at + RE::NiPoint3{ 0, 0, 60.0f }, 0.8f, 0.0f, 1.0f, false);
		Gun::BlastSound("frost", at, 0.8f);
	}
	if (Director::IsGreat(a_a)) Gun::HurtOne(a_a, 2.0f);   // (a boss, a champion, a dragon: a heavy wound, not a shattering)
	else Gun::HurtOne(a_a, 50.0f);
	// (Legendary, his pick "Chain shatter": a shattering's ice shards shatter the frozen next to it)
	if (a_t >= 3 && a_depth < 6) {
		std::vector<RE::ActorHandle> next;
		for (auto* f : NearFoes(at, 200.0f, 8)) if (f != a_a && g_frozen.count(f->GetFormID()) && g_frozen[f->GetFormID()].first > g_flaskClock) next.push_back(f->GetHandle());
		Tasks::Later(0.15f, [next, a_t, a_depth]() { for (auto& h : next) if (auto a = h.get()) Shatter(a.get(), a_t, a_depth + 1); });
	}
}
void DraugrHit(RE::Actor* a_target)
{
	if (!a_target) return;
	auto it = g_frozen.find(a_target->GetFormID());
	if (it == g_frozen.end() || it->second.first < g_flaskClock) return;
	const int t = it->second.second;
	logger::info("flasks: Draugr's Breath - {} shattered", a_target->GetName());
	Shatter(a_target, t, 0);
}

// ---- 3  Aetherium Shard: "Dwemer Aetherium shards orbit where it landed, slicing all who walk through" ----
struct Shards { RE::NiPoint3 at; float t = 0, tick = 0; int tier = 0, n = 5; bool flown = false; std::unordered_map<RE::FormID, float> slowed; };
std::vector<Shards> g_shards;
constexpr float kShardSecs = 3.5f, kShardPeriod = 1.3f, kShardHigh = 55.0f;
void TickShards(float a_delta)
{
	for (auto& s : g_shards) {
		s.t += a_delta;
		const float r = 170.0f * FlaskReach(s.tier);
		if (s.t < kShardSecs && (s.tick -= a_delta) <= 0) {
			s.tick = 0.25f;
			for (int i = 0; i < s.n; ++i) {
				const RE::NiPoint3 p = Gun::OrbitAt(s.at, r, kShardHigh, kShardPeriod, i, s.n, s.t);
				for (auto* f : NearFoes(p - RE::NiPoint3{ 0, 0, kShardHigh }, 70.0f, 6)) {
					Gun::HurtOne(f, 0.06f * FlaskHit(s.tier));
					// the cut slows them (40% for a second, renewed while they're in the ring)
					auto& until = s.slowed[f->GetFormID()];
					if (until <= s.t) {
						f->AsActorValueOwner()->ModActorValue(RE::ACTOR_VALUE_MODIFIER::kTemporary, RE::ActorValue::kSpeedMult, -40.0f);
						Tasks::Later(1.0f, [h = f->GetHandle()]() { if (auto a = h.get()) a->AsActorValueOwner()->ModActorValue(RE::ACTOR_VALUE_MODIFIER::kTemporary, RE::ActorValue::kSpeedMult, 40.0f); });
					}
					until = s.t + 1.0f;
				}
			}
		}
		// (Legendary, his pick "Shards fly out": at the end each shard pierces a line of the dead)
		if (s.tier >= 3 && !s.flown && s.t >= kShardSecs) {
			s.flown = true;
			for (int i = 0; i < s.n; ++i) {
				const RE::NiPoint3 p = Gun::OrbitAt(s.at, r, kShardHigh, kShardPeriod, i, s.n, s.t);
				RE::NiPoint3 d = p - s.at; d.z = 0;
				if (d.Length() < 1.0f) continue;
				d.Unitize();
				Gun::SlashSpec sl;
				sl.model = FlaskFx(3, "shard"); sl.from = p; sl.dir = d; sl.keepFrom = true; sl.bolt = true; sl.throughWorld = true;
				sl.speed = 1800.0f; sl.range = 800.0f; sl.radius = 60.0f; sl.share = 0.35f * FlaskHit(s.tier); sl.scale = 1.0f;
				Gun::Slash(sl);
			}
			Gun::BlastSound("frost", s.at, 0.6f);
		}
	}
	std::erase_if(g_shards, [](const Shards& s) { return s.t > kShardSecs + 0.2f; });
}

// ---- 4  Gravewell: "a small dark rift sucks the dead in and crushes them, like the Gersh Device" ----
struct Well { RE::NiPoint3 at; float t = 0, tick = 0, fx = 0; int tier = 0; bool imploded = false; };
std::vector<Well> g_wells;
constexpr float kWellSecs = 3.5f;
void TickWells(float a_delta)
{
	for (auto& w : g_wells) {
		w.t += a_delta;
		const float rad = 420.0f * FlaskReach(w.tier);
		if (w.t < kWellSecs && (w.tick -= a_delta) <= 0) {
			w.tick = 0.1f;
			// (drawn in on their feet, step by step - never flung into each other: three crashes came from ragdolls piled together)
			for (auto* f : NearFoes(w.at, rad, 20)) {
				RE::NiPoint3 d = w.at - f->GetPosition(); d.z = 0;
				const float dist = d.Length();
				if (dist < 70.0f) continue;
				d.Unitize();
				const float pull = std::min(dist - 65.0f, (60.0f + 140.0f * (1.0f - dist / rad)) * 0.1f * 3.0f);
				f->SetPosition(f->GetPosition() + d * pull, true);
			}
			static float crush = 0;
			if ((crush -= 0.1f) <= 0) {
				crush = 0.5f;
				for (auto* f : NearFoes(w.at, 140.0f, 20)) Gun::HurtOne(f, 0.06f * FlaskHit(w.tier));
			}
		}
		// (Legendary, his pick "Implodes": a heavy hit on everything still in it at the end)
		if (w.tier >= 3 && !w.imploded && w.t >= kWellSecs) {
			w.imploded = true;
			Gun::QueueFx(FlaskFx(4, "implode"), w.at + RE::NiPoint3{ 0, 0, 40.0f }, 1.2f, 0.0f, 1.0f, false);
			Gun::BlastSound("lightmassive", w.at, 0.9f);
			for (auto* f : NearFoes(w.at, 250.0f, 20)) Gun::HurtOne(f, 0.8f * FlaskHit(w.tier));
		}
	}
	std::erase_if(g_wells, [](const Well& w) { return w.t > kWellSecs + 0.3f; });
}

// ---- 5  Thu'um Flask: "shatters with Unrelenting Force, hurling every zombie back" ----
void ThuumPush(const RE::NiPoint3& a_at, float a_rad, float a_mag, float a_share, int a_part)
{
	Gun::QueueFx(FlaskFx(5, a_part ? "shout2" : "shout"), a_at + RE::NiPoint3{ 0, 0, 30.0f }, a_rad / 400.0f, 0.0f, 1.0f, false);
	Gun::BlastSound("shoutarea", a_at, 1.0f);
	for (auto* f : NearFoes(a_at, a_rad, 16)) {
		Gun::HurtOne(f, a_share);
		Gun::Fling(f, a_at, a_mag);   // (thrown outward, away from each other)
	}
}

void TickNewFlasks(float a_delta)
{
	g_flaskClock += a_delta;
	TickRollingFire(a_delta);
	TickStorms(a_delta);
	TickShards(a_delta);
	TickWells(a_delta);
	if (g_frozen.size() > 200) std::erase_if(g_frozen, [](const auto& e) { return e.second.first < g_flaskClock; });
}

// a flask of the six bursts where it came down
RE::NiPoint3 g_lastThrowDir{ 0, 1, 0 };
void NewFlaskBurst(int a_el, int a_t, const RE::NiPoint3& a_at)
{
	const float reach = FlaskReach(a_t);
	Audio::Mine(gen::Sound::alch_glass, a_at, Picks::kWeaponVol);   // (the glass shattering)
	logger::info("flasks: {} (tier {}, look {}) at ({:.0f},{:.0f},{:.0f})", kFlaskKey[a_el], a_t, g_flaskLook[a_el], a_at.x, a_at.y, a_at.z);
	switch (a_el) {
	case 0: {
		RE::NiPoint3 d = g_lastThrowDir; d.z = 0;
		if (d.Length() < 0.1f) d = { 0, 1, 0 };
		d.Unitize();
		Gun::QueueFx(FlaskFx(0, "burst"), a_at, reach, 0.0f, 1.0f, false);
		Gun::BlastSound("fireball", a_at, 0.8f);
		g_rollFire.push_back({ a_at, d, 0.0f, 0.0f, a_t });
		{   // (the flames heard for as long as they roll)
			static std::uint64_t n = 0;
			const std::uint64_t key = 0xF1A5C100ull + (n++ % 64);
			Audio::LoopAt(key, gen::Sound::alch_fireloop, a_at, 0.85f * Picks::kWeaponVol);
			Tasks::Later(kRollSecs + 0.8f, [key]() { Audio::LoopStop(key, 700); });
		}
		break;
	}
	case 1:
		Gun::QueueFx(FlaskFx(1, "cloud"), a_at + RE::NiPoint3{ 0, 0, kStormHigh }, reach, 0.0f, kStormSecs + 0.5f, true);
		g_storms.push_back({ a_at, 0.0f, 0.3f, a_t });
		break;
	case 2: {
		Gun::QueueFx(FlaskFx(2, "burst"), a_at, reach, 0.0f, 1.2f, false);
		Gun::QueueFx(FlaskFx(2, "rime"), a_at, reach, 0.0f, kFrozenSecs + 1.0f, true);
		Gun::BlastSound("frost", a_at, 0.9f);
		for (auto* f : NearFoes(a_at, 250.0f * reach, 16)) {
			Gun::HurtOne(f, 0.1f * FlaskHit(a_t));
			Gun::Freeze(f, kFrozenSecs);
			g_frozen[f->GetFormID()] = { g_flaskClock + kFrozenSecs, a_t };
		}
		break;
	}
	case 3:
		Gun::QueueFx(FlaskFx(3, "burst"), a_at, reach, 0.0f, 0.8f, false);
		Gun::Orbit(FlaskFx(3, "shard"), a_at, 5, 170.0f * reach, kShardHigh, kShardPeriod, kShardSecs, 1.0f);
		g_shards.push_back({ a_at, 0.0f, 0.0f, a_t, 5 });
		Gun::BlastSound("frost", a_at, 0.6f);
		break;
	case 4:
		Gun::QueueFx(FlaskFx(4, "rift"), a_at + RE::NiPoint3{ 0, 0, 45.0f }, reach, 0.0f, kWellSecs, true);
		Gun::BlastSound("dark", a_at, 0.9f);
		g_wells.push_back({ a_at, 0.0f, 0.0f, 0.0f, a_t });
		break;
	case 5: {
		const float rad = 400.0f * reach;
		ThuumPush(a_at, rad, 1.1f, 0.1f * FlaskHit(a_t), 0);
		// (Legendary, his pick "Second shout": a stronger push 1 s after)
		if (a_t >= 3) Tasks::Later(1.0f, [a_at, rad, a_t]() { ThuumPush(a_at, rad * 1.3f, 1.7f, 0.2f * FlaskHit(a_t), 1); });
		break;
	}
	default: break;
	}
}
