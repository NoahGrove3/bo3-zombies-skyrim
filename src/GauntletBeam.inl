	// ---- (Noah, Dec 10, 22:18: the scythe scrapped for "another weapon easier for you to make" - his picks: the "Catalyst wand", "One
	// hand, spell in other", "Hold for a stream", the "Catalyst reaction" made "Automatic", its blast "3 m, half a zombie", and "make it
	// cost mana but not too much mana") the Alchemist's wonder: held, a stream of brew bolts from the vial at its tip, each the next of
	// fire, frost and poison, each its own touch - fire sets them burning, frost slows them, poison sickens them. Any of the dead
	// carrying two different brews bursts (the Catalyst reaction): 3 m round, half a zombie's health to each, and any it catches that
	// already carry a brew burst in turn. Each bolt costs a little magicka. Included by Classes.cpp (its anonymous namespace, after the
	// flasks' helpers). The model: tools/catalystwand.py (its vial's liquid "Flpliquid" lit the colour of the next bolt - WonderProps).
	struct CatalystState
	{
		int   phase = 0;          // 0 idle, 1 the cast's lift, 2 pouring
		float t = 0, next = 0;
		bool  held = false, left = false;
		int   el = 0;             // the next bolt's brew: 0 fire, 1 frost, 2 poison
	};
	CatalystState g_gb;
	constexpr float kCatLift = 0.25f, kCatEvery = 0.15f, kCatCost = 2.0f, kCatBrewSecs = 4.0f, kCatBlast = 210.0f;
	constexpr const char* kCatName[3] = { "fire", "frost", "poison" };
	constexpr int kCatGlobe[3] = { 1, 2, 0 };   // (WonderProps kGlobeCol: fire, frost, poison)
	struct CatMark { std::uint8_t brews = 0; float until = 0; float burstAt = -99; };
	std::unordered_map<RE::FormID, CatMark> g_catMarks;
	float g_catClock = 0;
	void GauntletPress(bool a_left) { g_gb.held = true, g_gb.left = a_left; }
	void GbStop() { g_gb.phase = 0, g_gb.t = 0; }
	int CatTier() { return AfterSovngarde() ? 3 : 1; }
	void CatReact(RE::Actor* a_f, int a_depth);
	// a brew lands on one of the dead: its touch, its mark; two different brews on it and it bursts
	void CatBrew(RE::Actor* a_f, int a_el)
	{
		if (!a_f || a_f->IsDead()) return;
		const int t = CatTier();
		AlchHurt(a_f, 0.16f * FlaskShare(t));
		switch (a_el) {
		case 0: SetAlight(a_f, t); break;
		case 1: Slow(a_f, 2.0f); break;
		default: Poison(a_f, t); break;
		}
		if (g_catMarks.size() > 400) g_catMarks.clear();
		auto& m = g_catMarks[a_f->GetFormID()];
		if (m.until < g_catClock) m.brews = 0;
		m.brews |= static_cast<std::uint8_t>(1u << a_el);
		m.until = g_catClock + kCatBrewSecs;
		if ((m.brews & (m.brews - 1)) != 0) CatReact(a_f, 0);   // (two brews or more)
	}
	// the Catalyst reaction: a burst of the brews it carries, 3 m round, half a zombie's health to each; any it catches already carrying
	// a brew bursts in turn a moment after (never the same one twice within a second)
	void CatReact(RE::Actor* a_f, int a_depth)
	{
		if (!a_f) return;
		auto& m = g_catMarks[a_f->GetFormID()];
		if (g_catClock - m.burstAt < 1.0f) return;
		m.burstAt = g_catClock, m.brews = 0, m.until = 0;
		const RE::NiPoint3 at = Gun::FoeCentre(a_f);
		Gun::QueueFx("CurseOfAlduin\\fx\\catalyst_react.nif", at, 1.0f, 0.0f, 1.2f, false);
		Gun::BlastSound("fireball", at, 0.75f);
		std::vector<RE::ActorHandle> chain;
		for (auto* f : NearFoes(at, kCatBlast, 24)) {
			AlchHurt(f, 0.5f);
			if (f == a_f || f->IsDead() || a_depth >= 6) continue;
			if (auto it = g_catMarks.find(f->GetFormID()); it != g_catMarks.end() && it->second.brews && it->second.until > g_catClock) chain.push_back(f->GetHandle());
		}
		if (a_depth == 0) logger::info("alchemist: catalyst reaction ({} more caught carrying a brew)", chain.size());
		for (auto& h : chain) Tasks::Later(0.15f, [h, a_depth]() { if (auto a = h.get()) CatReact(a.get(), a_depth + 1); });
	}
	// one bolt of the brew from the vial's mouth toward where you aim: Skyrim's own bolt in that brew's colour (effects map catalyst_*)
	void CatBolt(int a_el, const RE::NiPoint3& a_from, const RE::NiPoint3& a_to)
	{
		static std::mt19937 rr{ 977u };
		std::uniform_real_distribution<float> j(-0.02f, 0.02f);
		RE::NiPoint3 d = a_to - a_from;
		if (d.Length() < 1.0f) return;
		d.Unitize();
		d = d + RE::NiPoint3{ j(rr), j(rr), j(rr) * 0.6f };
		d.Unitize();
		Gun::SlashSpec sl;
		sl.model = fmt::format("CurseOfAlduin\\fx\\catalyst_{}.nif", kCatName[a_el]);
		sl.from = a_from, sl.keepFrom = true, sl.dir = d;
		sl.speed = 2200.0f, sl.range = 2400.0f, sl.radius = 45.0f, sl.scale = 1.0f;
		sl.bolt = true, sl.stopOnHit = true, sl.throughWorld = false, sl.damage = 0.0f, sl.share = 0.0f;
		sl.shatterFx = fmt::format("CurseOfAlduin\\fx\\catalyst_{}_hit.nif", kCatName[a_el]);
		sl.onHit = [a_el](RE::Actor* a, bool) { CatBrew(a, a_el); };
		Gun::Slash(sl);
	}
	void TickGauntletBeam(float a_delta)
	{
		g_catClock += a_delta;
		auto* p = RE::PlayerCharacter::GetSingleton();
		const int hand = FlaskHeld(false) == 6 ? 0 : (FlaskHeld(true) == 6 ? 1 : -1);
		auto* ui = RE::UI::GetSingleton();
		const bool ok = p && hand >= 0 && FlaskInHand(hand == 1) && !p->IsDead() && !ItemMenusOpen() && !(ui && ui->GameIsPaused());
		if (hand >= 0) g_gb.left = hand == 1;
		// (his pick "One hand, spell in other"; seen in game: a revive re-armed both hands with it) one wand at a time, the other hand free
		if (static float check = 0; p && (check -= a_delta) <= 0) {
			check = 0.5f;
			auto* w = FlaskItem(6);
			if (w && p->GetEquippedObject(false) == w && p->GetEquippedObject(true) == w && !ItemMenusOpen())
				if (auto* em = RE::ActorEquipManager::GetSingleton()) {
					em->UnequipObject(p, w, nullptr, 1, RE::TESForm::LookupByID<RE::BGSEquipSlot>(0x013F43), false, true, false, true);
					logger::info("alchemist: the Catalyst Wand in both hands - the left let go (one wand, a spell in the other hand)");
				}
		}
		if (!ok) g_gb.held = false;
		if (!g_gb.held) GbStop();
		else if (g_gb.phase == 0) g_gb.phase = 1, g_gb.t = 0;
		if (g_gb.phase == 1 && (g_gb.t += a_delta) >= kCatLift) g_gb.phase = 2, g_gb.next = 0;
		if (g_gb.phase == 2 && (g_gb.next -= a_delta) <= 0) {
			g_gb.next = kCatEvery;
			auto* av = p->AsActorValueOwner();
			if (av->GetActorValue(RE::ActorValue::kMagicka) < kCatCost) {
				if (static float told = 0; g_catClock - told > 2.0f) told = g_catClock, Hud::Hint("Not enough magicka", 1.2f);
			} else {
				RE::NiPoint3 from, to;
				if (Gun::GauntletBeam(kCatGlobe[g_gb.el], -1.0f, from, to)) {   // (from the vial's mouth to where you aim: WonderProps PalmOrb)
					av->DamageActorValue(RE::ActorValue::kMagicka, kCatCost);
					CatBolt(g_gb.el, from, to);
					g_gb.el = (g_gb.el + 1) % 3;
				}
			}
		}
		Gun::GauntletState st;
		st.phase = g_gb.phase, st.t = g_gb.t, st.left = g_gb.left;
		st.active = kCatGlobe[g_gb.el];
		Gun::SetGauntlet(st);
	}
