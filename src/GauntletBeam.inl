	// ---- (Noah: the Mutagen Gauntlet "shoot a beam coming from the palm/glass ball while holding attack ... cycle through all
	// six left to right visibly showing the vials on the wrist drain going through the tubes to the glass ball in the palm, each
	// cycle should take 5 seconds for the vial to drain then to the next vial ... a charge up animation like a hand gesture
	// then a push ... 5 seconds for each vial 30 second total cast time before having to recharge the vials which should be a
	// 5 second cooldown animation with the vials refilling"; "if the attack is stopped before all vials are empty it should
	// recharge the used vials during the cooldown in between attacking") held: the gesture (0.66 s), then the beam from the
	// palm's orb - fire, frost, shock, acid, holy, void, each vial pouring for 5 s - piercing every one of the dead along it,
	// each element's touch on them; let go and the emptied vials fill again (the whole six in 5 s); all six emptied, it can't
	// be used again until they're full. Included by Classes.cpp (its anonymous namespace, after the flasks' helpers).
	struct GauntletBeamState
	{
		float fill[6]{ 1, 1, 1, 1, 1, 1 };
		int   phase = 0;          // 0 idle (refilling), 1 the gesture, 2 the beam
		float t = 0, since = 99, tick = 0, fxTick = 0, burst = 0;
		bool  held = false, left = false, locked = false;
		int   lastEl = -1;
	};
	GauntletBeamState g_gb;
	std::unordered_map<RE::FormID, std::chrono::steady_clock::time_point> g_gbSlow;   // (frost: slowed until)
	constexpr float kGbGesture = 0.66f, kGbVial = 5.0f, kGbRefill = 5.0f, kGbWidth = 0.55f;
	constexpr std::uint64_t kGbLoop = 0x6A07B0A1ull;
	int GbFirst() { for (int e = 0; e < 6; ++e) if (g_gb.fill[e] > 0.001f) return e; return -1; }
	void GauntletPress(bool a_left)
	{
		if (g_gb.locked) { Hud::Hint("The Flask Lock Pistol's vials are refilling", 1.5f); return; }
		g_gb.held = true, g_gb.left = a_left;
	}
	void GbStop()
	{
		if (g_gb.phase == 2) { g_gb.since = 0; Audio::LoopStop(kGbLoop, 250); Gun::GauntletBeamOff(); }
		g_gb.phase = 0, g_gb.t = 0, g_gb.lastEl = -1;
	}
	// (Noah, Dec 10: "Pistol of the six spells" - "One beam, all six", "All six always", "Keep 5 s each, 5 s refill") the beam pours
	// the six Alchemist spells in turn - poison, fire, frost, shock, deathbell, drain - each its own spell's look and its own touch
	// on every one of the dead it pierces (the spells' own debuffs, at their Legendary strength: a wonder)
	constexpr const char* kPistolEl[6] = { "poison", "fire", "frost", "shock", "deathbell", "drain" };
	void GbStrike(int e, const RE::NiPoint3& a_from, const RE::NiPoint3& a_to, float a_dt)
	{
		const float dps = 1.8f * FlaskShare(AfterSovngarde() ? 3 : 1);   // (about two of the old flasks' worth a second on everything in it)
		auto* p = RE::PlayerCharacter::GetSingleton();
		std::vector<RE::Actor*> hit;
		for (auto* f : Gun::LineHurt(a_from, a_to, 45.0f, 0.0f)) if (f && !f->IsDead()) hit.push_back(f);
		for (auto* f : hit) AlchHurt(f, dps * a_dt * (e == 5 ? 0.85f : 1.0f));
		const int t = 3;
		switch (e) {
		case 0: for (auto* f : hit) Poison(f, t); break;                 // poison: Nightshade's poison, renewed
		case 1: for (auto* f : hit) SetAlight(f, t); break;              // fire: set burning (the fire debuff)
		case 2: for (auto* f : hit) Slow(f, 1.0f); break;                // frost: half their speed while in it and 1 s after
		case 3: {                                                        // shock: Skyrim's Lightning Bolt along it, arcing to 2 more
			static float boltT = 0;
			if ((boltT -= a_dt) > 0) break;
			boltT = 0.35f;
			auto* lb = RE::TESForm::LookupByID<RE::SpellItem>(0x0002DD29);
			RE::Actor* first = nullptr;
			float best = 1e9f;
			for (auto* f : hit) if (const float d = f->GetPosition().GetDistance(a_from); d < best) best = d, first = f;
			if (lb && p) if (auto* c = p->GetMagicCaster(RE::MagicSystem::CastingSource::kInstant)) c->CastSpellImmediate(lb, false, first, 0.15f, false, 0.0f, p);
			if (!first) break;
			int n = 0;
			for (auto* o : NearFoes(first->GetPosition(), 450.0f, 8)) {
				if (o == first || o->IsDead() || std::find(hit.begin(), hit.end(), o) != hit.end() || n >= 2) continue;
				++n;
				if (lb) if (auto* c = first->GetMagicCaster(RE::MagicSystem::CastingSource::kInstant)) c->CastSpellImmediate(lb, false, o, 0.15f, false, 0.0f, p);
				AlchHurt(o, 0.3f * dps * 0.35f);
			}
			break;
		}
		case 4: for (auto* f : hit) Weaken(f, t); break;                 // deathbell: weakened, 35% more taken for 3 s
		case 5: {                                                        // drain: your life back, 6% of your health a second for each (two at most)
			if (hit.empty() || !p) break;
			auto* av = p->AsActorValueOwner();
			const float maxHp = av->GetPermanentActorValue(RE::ActorValue::kHealth);
			const float missing = std::max(0.0f, maxHp - av->GetActorValue(RE::ActorValue::kHealth));
			av->RestoreActorValue(RE::ActorValue::kHealth, std::min(maxHp * 0.06f * static_cast<float>(std::min<std::size_t>(hit.size(), 2)) * a_dt, missing));
			break;
		}
		default: break;
		}
	}
	// its look: the element's own spell poured from the barrel - fine puffs of Skyrim's own sprays flown one after another (poison,
	// fire, frost, the deathbell spores, the drain); the shock is Skyrim's own Lightning Bolt (GbStrike)
	void GbPour(int e, const RE::NiPoint3& a_from, const RE::NiPoint3& a_to)
	{
		if (e == 3) return;
		static constexpr int kSpell[6] = { kNightshade, kFireSalts, kFrostSalts, kVoidSalts, kDeathbell, kVampireDust };
		static std::mt19937 rr{ 131u };
		std::uniform_real_distribution<float> j(-0.035f, 0.035f);
		RE::NiPoint3 d = a_to - a_from;
		const float len = std::max(200.0f, d.Length());
		d.Unitize();
		d = d + RE::NiPoint3{ j(rr), j(rr), j(rr) * 0.6f };
		d.Unitize();
		Gun::SlashSpec sl;
		sl.model = AlchFx(kSpell[e], "spray");
		sl.from = a_from, sl.keepFrom = true, sl.dir = d;
		sl.speed = 1500.0f, sl.range = std::min(len, 2000.0f), sl.radius = 1.0f, sl.scale = 1.0f;
		sl.bolt = true, sl.throughWorld = true, sl.damage = 0.0f, sl.share = 0.0f;
		Gun::Slash(sl);
	}
	void TickGauntletBeam(float a_delta)
	{
		auto* p = RE::PlayerCharacter::GetSingleton();
		const int hand = FlaskHeld(false) == 6 ? 0 : (FlaskHeld(true) == 6 ? 1 : -1);
		auto* ui = RE::UI::GetSingleton();
		// (Noah, 2026-11-11: "make it so all the weapons/ wonders are usable for all classes") any class pours it
		const bool ok = p && hand >= 0 && FlaskInHand(hand == 1) && !p->IsDead() && !ItemMenusOpen() && !(ui && ui->GameIsPaused());
		if (hand >= 0) g_gb.left = hand == 1;
		if (!ok) g_gb.held = false;
		switch (g_gb.phase) {
		case 0:
			if (g_gb.held && !g_gb.locked && GbFirst() >= 0) {
				g_gb.phase = 1, g_gb.t = 0;
				Audio::At(gen::Sound::charge_up, p, 0.8f);
			}
			break;
		case 1:
			g_gb.t += a_delta;
			if (!g_gb.held) GbStop();
			else if (g_gb.t >= kGbGesture) {
				g_gb.phase = 2, g_gb.t = 0, g_gb.tick = 0, g_gb.fxTick = 0, g_gb.burst = 0;
				Audio::At(gen::Sound::release_power, p, 1.0f);
			}
			break;
		case 2: {
			g_gb.t += a_delta;
			if (!g_gb.held) { GbStop(); break; }
			const int e = GbFirst();
			if (e < 0) {
				GbStop();
				g_gb.locked = true;
				Hud::Hint("The Flask Lock Pistol's vials are spent - refilling", 2.0f);
				break;
			}
			g_gb.fill[e] = std::max(0.0f, g_gb.fill[e] - a_delta / kGbVial);
			RE::NiPoint3 from, to;
			if (Gun::GauntletBeam(e, -1.0f, from, to)) {   // (from the barrel's mouth to where you aim: WonderProps PalmOrb)
				if (e != g_gb.lastEl) {
					static constexpr const char* kSnd[6] = { "poisongas", "fireball", "frost", "runeshock", "poisongas", "fireball" };
					Gun::BlastSound(kSnd[e], from, 0.6f);
					g_gb.lastEl = e;
					logger::info("alchemist: the Flask Lock Pistol pours {}", kPistolEl[e]);
				}
				Audio::LoopAt(kGbLoop, gen::Sound::rite_hum, from, 0.9f);
				if ((g_gb.tick -= a_delta) <= 0) {
					g_gb.tick = 0.1f;
					GbStrike(e, from, to, 0.1f);
				}
				if ((g_gb.burst -= a_delta) <= 0) {   // (its spray, a puff every 0.05 s)
					g_gb.burst = 0.05f;
					GbPour(e, from, to);
				}
			}
			break;
		}
		default: break;
		}
		// the vials filling again whenever it isn't pouring: the emptied ones, in order, the whole six in 5 s
		if (g_gb.phase == 0) {
			g_gb.since += a_delta;
			// (Noah: "slow and very smooth so it looks like liquid") every emptied vial filling at once, slowly - the whole six
			// over the 5 s - easing in as it starts
			if (g_gb.since > 0.4f) {
				const float ramp = std::min(1.0f, (g_gb.since - 0.4f) / 0.6f);
				for (float& f : g_gb.fill) f = std::min(1.0f, f + a_delta * ramp / kGbRefill);
			}
			if (g_gb.locked && std::all_of(std::begin(g_gb.fill), std::end(g_gb.fill), [](float f) { return f >= 1.0f; })) {
				g_gb.locked = false;
				Hud::Hint("The Flask Lock Pistol is ready", 1.5f);
			}
		}
		Gun::GauntletState st;
		for (int e = 0; e < 6; ++e) st.fill[e] = g_gb.fill[e];
		st.phase = g_gb.phase, st.t = g_gb.t, st.left = g_gb.left;
		st.active = g_gb.phase >= 1 ? GbFirst() : -1;
		Gun::SetGauntlet(st);
	}
