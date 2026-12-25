	// ---- the Catalyst Wand, the Alchemist's wonder (Noah, Dec 10, 22:18: "Catalyst wand", "One hand, spell in other", "make it cost mana
	// but not too much mana"). Included by Classes.cpp (its anonymous namespace, after the spells' helpers). The model: tools/catalystwand.py.
	// ---- (Noah, Dec 12, 14:38: "make the Catalyst Wand a beam of energy combining the element effects from alchemist classes spells" -
	// his picks "All six braided" and "Every debuff at once") held, one beam from the glass ball to where you aim: six strands twisted
	// together, one of each of the Alchemist's six spells (tools/catalystbeam.py). Each of the dead it holds on carries every one of
	// their debuffs at once - Fire Salts' burn, Frost Salts' slow, Nightshade's poison, Void Salts' arcs (a bolt leaps from it to one
	// beside it every half second), Deathbell's weakening (35% more taken) and Vampire Dust's drain (your life back). The beam grows
	// out from the ball and draws back into it. It costs a little magicka a second. (The bolt stream and the Catalyst reaction are gone.)
	struct CatalystState
	{
		int   phase = 0;          // 0 idle, 1 the cast's lift, 2 pouring
		float t = 0, next = 0, arc = 0, len = 0, back = 0;
		bool  held = false, left = false;
		int   el = 0;             // the glass ball's colour of the moment (fire, frost, poison in turn)
		RE::NiPoint3 dir{ 0, 1, 0 }, lastEnd{};
	};
	CatalystState g_gb;
	constexpr float kCatLift = 0.25f, kCatEvery = 0.1f, kCatCostSec = 12.0f, kCatGrow = 0.25f, kCatDraw = 0.25f, kCatRadius = 40.0f;
	constexpr int kCatGlobe[3] = { 1, 2, 0 };   // (WonderProps kGlobeCol: fire, frost, poison)
	float g_catClock = 0;
	void GauntletPress(bool a_left) { g_gb.held = true, g_gb.left = a_left; }
	void GbStop() { if (g_gb.phase == 2) g_gb.back = g_gb.len; g_gb.phase = 0, g_gb.t = 0, g_gb.len = 0; }
	int CatTier() { return AfterSovngarde() ? 3 : 1; }
	// the dead the beam holds on: along it, within its reach of the line (three at most, the nearest the wand)
	std::vector<RE::Actor*> CatHeld(const RE::NiPoint3& a_from, const RE::NiPoint3& a_to)
	{
		std::vector<std::pair<float, RE::Actor*>> on;
		RE::NiPoint3 dir = a_to - a_from;
		const float len = dir.Length();
		if (len < 1.0f) return {};
		dir.Unitize();
		for (auto* f : NearFoes(a_from + dir * (len * 0.5f), len * 0.5f + 150.0f, 32)) {
			float best = 1e9f, along = 0;
			for (float up : { 20.0f, 70.0f, 120.0f }) {
				const RE::NiPoint3 to = f->GetPosition() + RE::NiPoint3{ 0, 0, up } - a_from;
				const float a = std::clamp(to.x * dir.x + to.y * dir.y + to.z * dir.z, 0.0f, len);
				const float off = (to - dir * a).Length();
				if (off < best) best = off, along = a;
			}
			if (best <= kCatRadius + 30.0f) on.emplace_back(along, f);
		}
		std::sort(on.begin(), on.end(), [](auto& x, auto& y) { return x.first < y.first; });
		std::vector<RE::Actor*> out;
		for (auto& [a, f] : on) if (out.size() < 3) out.push_back(f);
		return out;
	}
	// every debuff of the six at once on one held, and its share of the beam's damage
	// (Noah, Dec 12, 19:26: "make sure it gives the enemies the debuffs of the alchemist class" - his pick "Show each debuff on them") the
	// held one wears each debuff's own look in turn, half a second each - Skyrim's own hit shaders: Firebolt's burning, Frostbite's rime,
	// Lightning Bolt's sparks, the chaurus poison's green, the soul-violet of Deathbell's weakening - and Vampire Dust's drain (one look at
	// a time, never six laid over one another; the pips over its bar show them all at once)
	RE::TESEffectShader* HitShaderOf(RE::FormID a_spell)
	{
		auto* sp = RE::TESForm::LookupByID<RE::SpellItem>(a_spell);
		auto* me = sp && !sp->effects.empty() && sp->effects[0] ? sp->effects[0]->baseEffect : nullptr;
		return me ? me->data.effectShader : nullptr;
	}
	[[maybe_unused]] void CatLook(RE::Actor* a_f, int a_step)
	{
		if (!a_f || a_f->IsDead() || !a_f->Is3DLoaded()) return;
		static RE::TESEffectShader* sh[5]{};
		static bool got = false;
		if (!got) {
			got = true;
			sh[0] = HitShaderOf(0x00012FD0);   // Firebolt
			sh[1] = HitShaderOf(0x0002B96B);   // Frostbite
			sh[2] = HitShaderOf(0x0002DD29);   // Lightning Bolt
			sh[3] = RE::TESForm::LookupByID<RE::TESEffectShader>(0x0010CC64);   // ChaurusPoisonFXShader
			sh[4] = RE::TESDataHandler::GetSingleton()->LookupForm<RE::TESEffectShader>(gen::kSoulPurple, gen::kPlugin);
			logger::info("alchemist: the Catalyst's looks - fire {} frost {} shock {} poison {} weaken {}", sh[0] != nullptr, sh[1] != nullptr, sh[2] != nullptr, sh[3] != nullptr, sh[4] != nullptr);
		}
		const int k = a_step % 6;
		if (k < 5) { if (sh[k]) a_f->ApplyEffectShader(sh[k], 0.55f, nullptr, false, false, nullptr, false); }
		else Gun::QueueFx(AlchFx(kVampireDust, "hit"), Gun::FoeCentre(a_f), 0.6f, 0.0f, 0.6f, false);
	}
	void CatTouch(RE::Actor* a_f, int a_t, bool a_arc, int& a_drained)
	{
		if (!a_f || a_f->IsDead()) return;
		AlchHurt(a_f, 0.14f * FlaskShare(a_t));   // (Dec 14, C9: twice the damage)
		// (Noah, Dec 21, 16:48: "a very powerful magic wand that gives the debuffs from all of the 6 poisons in the alchemist class") the six
		// blade poisons' own touches - Bleed, Weakness, Fire Oil, Drain, Paralysis, Frenzy - each with its own look on the body
		// (renewed every 0.5 s while held - each poison's own burst on the body, never sixty a second)
		static std::unordered_map<RE::FormID, float> poisonNext;
		if (float& nx = poisonNext[a_f->GetFormID()]; nx <= g_catClock) {
			nx = g_catClock + 0.5f;
			if (poisonNext.size() > 128) poisonNext.clear();
			for (int k = 0; k < 6; ++k) PoisonTouch(a_f, k, a_t);
		}
		if (constexpr bool kOldDrain = false; kOldDrain && a_drained < 2) {   // (the old Vampire Dust drain: the Drain poison's own now)   // (Vampire Dust's drain: 3% of your health a second from each, two at most)
			++a_drained;
			if (auto* p = RE::PlayerCharacter::GetSingleton()) {
				auto* av = p->AsActorValueOwner();
				const float missing = av->GetPermanentActorValue(RE::ActorValue::kHealth) - av->GetActorValue(RE::ActorValue::kHealth);
				if (missing > 0) av->RestoreActorValue(RE::ActorValue::kHealth, std::min(missing, av->GetPermanentActorValue(RE::ActorValue::kHealth) * 0.03f * kCatEvery));
			}
		}
		if (constexpr bool kArc = false; !kArc || !a_arc) return;   // (Dec 21, his pick: the lightning arc removed - only the six poisons)
		// (Void Salts' arc: Skyrim's own Lightning Bolt from the held one to the nearest beside it, 4.5 m at most)
		RE::Actor* next = nullptr;
		float nearest = 450.0f;
		for (auto* f : NearFoes(a_f->GetPosition(), 450.0f, 12)) {
			if (f == a_f) continue;
			const float d = f->GetPosition().GetDistance(a_f->GetPosition());
			if (d < nearest) nearest = d, next = f;
		}
		if (!next) return;
		// (filmed Dec 12: Skyrim's Lightning Bolt cast by a zombie flies where it faces - at you and the ground in front - never at its
		// neighbour) the bolt drawn from the one to the other
		Gun::LightningArc(Gun::FoeCentre(a_f), Gun::FoeCentre(next), 0.0f);
		AlchHurt(next, 0.15f * FlaskShare(a_t));
	}
	void TickGauntletBeam(float a_delta)
	{
		SetBeamCarrier(gen::kMgefMutagenCast, gen::kBeamCatalyst);
		g_catClock += a_delta;
		auto* p = RE::PlayerCharacter::GetSingleton();
		const int hand = FlaskHeld(false) == 6 ? 0 : (FlaskHeld(true) == 6 ? 1 : -1);
		auto* ui = RE::UI::GetSingleton();
		const bool paused = ui && ui->GameIsPaused();
		const bool ok = p && hand >= 0 && FlaskInHand(hand == 1) && !p->IsDead() && !ItemMenusOpen() && !paused;
		if (hand >= 0 && !g_gb.held) g_gb.left = hand == 1;
		if (!ok) g_gb.held = false;
		if (!g_gb.held) GbStop();
		else if (g_gb.phase == 0) g_gb.phase = 1, g_gb.t = 0, g_gb.back = 0;
		if (g_gb.phase == 1 && (g_gb.t += a_delta) >= kCatLift && Gun::CastPours(g_gb.left ? 0 : 1, kCastWand))   // (Dec 25: on the clip's own beat, the wand out on the aim)
			 g_gb.phase = 2, g_gb.next = 0, g_gb.arc = 0, g_gb.len = 0;
		if (g_gb.phase == 2) {
			auto* av = p->AsActorValueOwner();
			RE::NiPoint3 from, to;
			if (av->GetActorValue(RE::ActorValue::kMagicka) < kCatCostSec * a_delta + 0.5f) {
				if (static float told = 0; g_catClock - told > 2.0f) told = g_catClock, Hud::Hint("Not enough magicka", 1.2f);
				GbStop();
				g_gb.held = false;   // (run dry: the arm comes down till you press again)
			} else if (Gun::GauntletBeam(kCatGlobe[g_gb.el], -1.0f, from, to)) {   // (from the glass ball to where you aim: WonderProps PalmOrb)
				av->DamageActorValue(RE::ActorValue::kMagicka, kCatCostSec * a_delta);
				RE::NiPoint3 d = to - from;
				const float full = d.Length();
				if (full > 1.0f) {
					d.Unitize();
					g_gb.dir = d;
					// (it grows out from the ball over a quarter second, never all at once)
					g_gb.len = std::min(full, g_gb.len + full * a_delta / kCatGrow);
					const RE::NiPoint3 end = from + d * g_gb.len;
					// (Noah, Dec 15, his pick "Library + real spells") while held the braid is Skyrim's own beam poured from the glass ball
					// (the staff cast's carrier: tools/beamproj.py catalyst_beam_proj), seen by every player and fixed to the wand
					g_gb.lastEnd = end;
					// (Dec 16, his: "make the visuals of it give that lag effect so we get best of both worlds") Skyrim's own beam still pours
					// (every co-op player sees it, and it is what is hurt by) but on your screen it is hidden and our braid drawn in its place,
					// its far end trailing the aim a little - eased after it, never snapped - so it sways like magic
					static RE::NiPoint3 lagDir{};
					if (lagDir.Length() < 0.5f || g_gb.len < full * 0.3f) lagDir = d;
					lagDir += (d - lagDir) * std::clamp(a_delta * 7.0f, 0.0f, 1.0f);
					if (lagDir.Length() > 1e-3f) lagDir.Unitize();
					const RE::NiPoint3 lagEnd = from + lagDir * g_gb.len;
					if (static float look = 0; (look -= a_delta) <= 0) {
						look = 0.05f;
						static RE::TESForm* beamProj = nullptr;
						if (!beamProj) beamProj = RE::TESDataHandler::GetSingleton()->LookupForm(gen::kBeamCatalyst, gen::kPlugin);
						if (beamProj) RE::TES::GetSingleton()->ForEachReferenceInRange(p, 800.0f, [](RE::TESObjectREFR* r) {
							if (r && r->GetBaseObject() == beamProj) if (auto* r3 = r->Get3D(); r3 && !r3->GetAppCulled()) r3->SetAppCulled(true);
							return RE::BSContainer::ForEachResult::kContinue;
						});
					}
					// (Dec 16, his: "the beam needs to have an impact visual on objects and enemies") where it lands - on one of the dead, a
					// wall, the ground - a small burst of its brews in turn (poison, fire, frost, shock, spores, drain), five a second
					if (static float imp = 0; full <= g_gb.len + 1.0f && (imp -= a_delta) <= 0) {
						imp = 0.2f;
						static int k = 0;
						static constexpr int kEl[6] = { 7, 0, 1, 2, 6, 5 };
						Gun::ElemBurst(kEl[k++ % 6], lagEnd - lagDir * 12.0f, 0.32f, 0.0f, 0.6f);
					}
					Gun::CatBeamLay(from, lagEnd);
					Gun::BeamHum(2);
					if ((g_gb.next -= a_delta) <= 0) {
						g_gb.next = kCatEvery;
						const bool arc = (g_gb.arc -= kCatEvery) <= 0;
						if (arc) g_gb.arc = 0.5f;
						int drained = 0;
						const int t = CatTier();
						const auto held = CatHeld(from, end);
						for (std::size_t i = 0; i < held.size(); ++i) CatTouch(held[i], t, arc && i == 0, drained);
						if (static float said = 0; g_catClock - said > 2.0f && !held.empty()) said = g_catClock, logger::info("alchemist: the Catalyst beam holds {} (every debuff of the six)", held.size());
					}
				}
			}
		}
		// (it draws back into the ball after you let go)
		if (g_gb.phase != 2) {
			if (g_gb.back > 0 && !paused) {
				g_gb.back -= a_delta * std::max(g_gb.back, 300.0f) / kCatDraw;
				RE::NiPoint3 from, to;
				// (Noah, Dec 15: "When the spell ends its cast it should be retracted from the weapon to the end of where the beam last was")
				if (g_gb.back > 8.0f && Gun::GauntletBeam(kCatGlobe[g_gb.el], -1.0f, from, to)) Gun::CatBeamLay(g_gb.lastEnd - g_gb.dir * g_gb.back, g_gb.lastEnd);
				else g_gb.back = 0, Gun::CatBeamOff();
			} else if (g_gb.back <= 0) Gun::CatBeamOff();
		}
		// (the glass ball's colour turns through the brews while it pours)
		if (static float turn = 0; g_gb.phase == 2 && (turn -= a_delta) <= 0) turn = 0.4f, g_gb.el = (g_gb.el + 1) % 3;
		Gun::GauntletState st;
		st.phase = g_gb.phase, st.t = g_gb.t, st.left = g_gb.left;
		st.active = kCatGlobe[g_gb.el];
		Gun::SetGauntlet(st);
	}
