#include "CurseOfAlduin.h"
#include <mutex>
#include "WorkshopPicks.h"
#include "CofferSpells.h"

// (Noah, 2026-11-26: "make the volume on all of the weapon sound effects 20% ... I assigned all the sound effects I want to use
// for the weapons. Can you finalize these?" - then "all my picks at once" for the in-game test) what he chose in the workshop doc,
// played in the game: each ability's own sound (Skyrim's, the DLCs', Apocalypse's, Mysticism's or ours) at 20%, Skyrim's own
// weapon sounds at 20% for every weapon, his hit feel by weight, a power attack's kill thrown, and the trials' new sounds.
namespace coa::Picks
{
	namespace
	{
		constexpr std::uint64_t kLoopHeld = 7101;   // (a held weapon's hum)
		RE::BGSSoundDescriptorForm* Form(const Snd& a_s)
		{
			auto* dh = RE::TESDataHandler::GetSingleton();
			return dh && a_s.plugin ? dh->LookupForm<RE::BGSSoundDescriptorForm>(a_s.id, a_s.plugin) : nullptr;
		}
		// one sound where it happens: carried on you, softer the further off it went off (as Gun::BlastSound)
		void PlayOne(const Snd& a_s, const RE::NiPoint3& a_at, float a_vol)
		{
			auto go = [s = a_s, at = a_at, a_vol]() {
				auto* p = RE::PlayerCharacter::GetSingleton();
				if (!p) return;
				const float d = p->GetPosition().GetDistance(at);
				const float v = std::clamp(1.0f - (d - 350.0f) / 2400.0f, 0.25f, 1.0f) * s.gain * a_vol;
				if (s.ours >= 0) {
					Audio::Mine(static_cast<gen::Sound>(s.ours), at, std::min(1.0f, v));
				} else if (auto* f = Form(s)) {
					Audio::Game(f->GetFormID(), p, std::min(1.0f, v));
				}
			};
			if (a_s.delay > 0.01f) Tasks::Later(a_s.delay, go);
			else go();
		}
		const CardSnd* Find(std::string_view a_card, std::string_view a_slot)
		{
			for (const auto& c : kCardSnd) if (a_card == c.card && a_slot == c.slot) return &c;
			return nullptr;
		}
		const char* CardOf(std::string_view a_owner)
		{
			for (const auto& [o, c] : kOwnerCard) if (a_owner == o) return c;
			return nullptr;
		}
		// a moment's sound once per beat (an ability's parts, several dead struck at once, all call it in the same moment)
		bool Fresh(std::string_view a_key)
		{
			static std::unordered_map<std::string, std::chrono::steady_clock::time_point> last;
			const auto now = std::chrono::steady_clock::now();
			auto& t = last[std::string(a_key)];
			if (now - t < std::chrono::milliseconds(110)) return false;
			t = now;
			return true;
		}
		int  g_crowd = 0;
		float g_crowdT = 0;

		// (Noah, 2026-11-26: "the enemies kind of teleport around when I'm hitting them, and it glitches my character out" -
		// the hit's hold slowed the whole world's clock, physics and all, every blow) the hold is now only the striker's and
		// the struck one's animation: theirs alone stands still for its moment (as Precision's hit-stop does); the world, its
		// physics and everyone else go on at full speed
		struct Hold { RE::FormID id; std::chrono::steady_clock::time_point until; };
		std::vector<Hold> g_hold;
		std::mutex g_holdLock;
		float HeldScale(RE::Actor* a_actor)
		{
			if (!a_actor) return 1.0f;
			std::lock_guard lk(g_holdLock);
			if (g_hold.empty()) return 1.0f;
			const auto now = std::chrono::steady_clock::now();
			std::erase_if(g_hold, [&](const Hold& h) { return h.until <= now; });
			for (const auto& h : g_hold) if (h.id == a_actor->GetFormID()) return 0.05f;
			return 1.0f;
		}
		template <int N>
		struct HoldAnim
		{
			static void thunk(RE::Actor* a_this, float a_delta) { func(a_this, a_delta * HeldScale(a_this)); }
			static inline REL::Relocation<decltype(thunk)> func;
		};
		void HoldFor(RE::Actor* a_actor, float a_seconds)
		{
			if (!a_actor || a_seconds <= 0.0f) return;
			std::lock_guard lk(g_holdLock);
			const auto until = std::chrono::steady_clock::now() + std::chrono::microseconds(static_cast<long long>(a_seconds * 1.0e6f));
			for (auto& h : g_hold) if (h.id == a_actor->GetFormID()) { h.until = std::max(h.until, until); return; }
			g_hold.push_back({ a_actor->GetFormID(), until });
		}
	}

	void Install()
	{
		REL::Relocation<std::uintptr_t> pc{ RE::VTABLE_PlayerCharacter[0] };
		HoldAnim<0>::func = pc.write_vfunc(0x7D, HoldAnim<0>::thunk);
		REL::Relocation<std::uintptr_t> ch{ RE::VTABLE_Character[0] };
		HoldAnim<1>::func = ch.write_vfunc(0x7D, HoldAnim<1>::thunk);
		logger::info("picks: the hit's hold on the striker's and the struck one's animation only (UpdateAnimation hooked)");
	}

	void OnDataLoaded()
	{
		// (Noah: "Every weapon in the game") Skyrim's own draw, sheathe, swing and impact sounds at 20% - about 14 dB down
		const auto down = static_cast<std::uint16_t>(std::lround(-20.0 * std::log10(kWeaponVol) * 100.0));
		int n = 0;
		auto* dh = RE::TESDataHandler::GetSingleton();
		for (const auto& [plugin, id] : kQuietSndr) {
			auto* f = dh ? dh->LookupForm<RE::BGSSoundDescriptorForm>(id, plugin) : nullptr;
			auto* sd = f ? skyrim_cast<RE::BGSStandardSoundDef*>(f->soundDescriptor) : nullptr;
			if (!sd) continue;
			sd->soundCharacteristics.staticAttenuation = static_cast<std::uint16_t>(std::min<int>(10000, sd->soundCharacteristics.staticAttenuation + down));
			++n;
		}
		logger::info("picks: {} of Skyrim's weapon sounds {:.1f} dB down (20%); {} ability sounds, {} trial sounds of Noah's", n, down / 100.0, std::size(kCardSnd), std::size(kTrialSnd));
		SpellSound(0, false, nullptr);   // (the altar's spells' own releases muted now, before the first cast)
	}

	bool Card(std::string_view a_card, std::string_view a_slot, const RE::NiPoint3& a_at)
	{
		const auto* c = Find(a_card, a_slot);
		if (!c) return false;
		if (Fresh(std::string(a_card) + ":" + std::string(a_slot))) {
			for (int i = 0; i < c->n; ++i) PlayOne(c->s[i], a_at, 1.0f);
		}
		return true;
	}
	bool Owner(std::string_view a_owner, std::string_view a_slot, const RE::NiPoint3& a_at)
	{
		const char* card = CardOf(a_owner);
		return card && Card(card, a_slot, a_at);
	}
	// the weapon in hand's key for its picked sounds ("w:<key>"), by the start of its name; nullptr for any other weapon
	const char* HeldWeaponKey()
	{
		auto* p = RE::PlayerCharacter::GetSingleton();
		auto* o = p ? p->GetEquippedObject(false) : nullptr;
		const char* nm = o ? o->GetName() : nullptr;
		if (!nm || !nm[0]) return nullptr;
		const std::string_view n(nm);
		for (const auto& [pre, key] : kWeaponKey) if (n.rfind(pre, 0) == 0) return key;
		return nullptr;
	}
	// (Noah, Nov 26: the Issues tab's "light and heavy swings sound the same" fixed) its swing, or its heavy, laid over Skyrim's
	void WeaponSwing(bool a_power)
	{
		auto* p = RE::PlayerCharacter::GetSingleton();
		if (const char* k = HeldWeaponKey(); k && p) {
			Card(k, a_power ? "heavy" : "swing", p->GetPosition());
			Audio::Ui(gen::Sound::sx_swing_trail, 0.3f);   // (his Sounds tab: the swing's trail of light, under the weapon's own)
		}
	}
	void WeaponHit(const RE::NiPoint3& a_at)
	{
		if (const char* k = HeldWeaponKey()) Card(k, "hit", a_at);
	}
	void Hold(RE::Actor* a_actor, float a_seconds) { HoldFor(a_actor, a_seconds); }
	void WeaponDrawn()
	{
		auto* p = RE::PlayerCharacter::GetSingleton();
		if (!p) return;
		if (const char* k = HeldWeaponKey()) Card(k, "draw", p->GetPosition());
		// (Noah, Nov 26 night: the held weapon's card - "I actually want to remove this") no card
	}
	// (Noah, Nov 26 evening: The dead, "Burn to ash") a kill by fire - a fire effect on it as it dies - burns, falls, and a moment on
	// crumbles to Skyrim's own pile of glowing ash (the body hidden under it; its loot through the ash, as the glider's fire leaves)
	void FireAsh(RE::Actor* a_dying)
	{
		if (!kFireAsh || !a_dying) return;
		static auto* kw = RE::TESForm::LookupByID<RE::BGSKeyword>(0x01CEAD);   // MagicDamageFire
		bool fire = false;
		if (auto* mt = a_dying->AsMagicTarget(); mt && kw) {
			if (auto* list = mt->GetActiveEffectList()) {
				for (auto* ae : *list) {
					auto* mg = ae ? ae->GetBaseObject() : nullptr;
					if (mg && mg->HasKeyword(kw)) { fire = true; break; }
				}
			}
		}
		if (!fire) return;
		Tasks::Later(1.15f, [h = a_dying->GetHandle()] {
			auto a = h.get();
			static auto* ashBase = RE::TESForm::LookupByID<RE::TESBoundObject>(0x0000001B);   // DefaultAshPile1
			if (!a || !a->IsDead() || !a->Is3DLoaded() || !ashBase || a->extraList.GetByType<RE::ExtraAshPileRef>()) return;
			if (auto ash = a->PlaceObjectAtMe(ashBase, false)) {
				a->extraList.Add(new RE::ExtraAshPileRef(ash->CreateRefHandle()));
				if (auto* r3 = a->Get3D()) r3->SetAppCulled(true);
				Audio::AtPoint(gen::Sound::sx_ash_pile, a->GetPosition(), 0.0f, 0.75f);   // (his Sounds tab: burnt to a pile of ash - in place of his old pick)
				// (Nov 26 night: "The ash piles need to disappear after 5s on the floor") the pile and the body under it, 5 s on
				Tasks::Later(5.0f, [hp = ash->CreateRefHandle(), hb = a->GetHandle()] {
					if (auto r = hp.get()) r->Disable(), r->SetDelete(true);
					if (auto b = hb.get()) b->Disable(), b->SetDelete(true);
				});
			}
		});
	}
	void SoulTorn(RE::Actor* a_dying)
	{
		if (!kSoulTorn || !a_dying) return;
		auto at = a_dying->GetPosition();
		at.z += 70.0f;
		Gun::QueueFx("CurseOfAlduin\\fx\\death_soul.nif", at, 1.0f, 0.15f, 0.0f, false);
		Audio::AtPoint(gen::Sound::sx_soul_torn, at, 0.0f, 0.75f);   // (his Sounds tab: the soul torn out)
	}
	bool OwnerHasSound(std::string_view a_owner)
	{
		const char* card = CardOf(a_owner);
		return card && Find(card, "impact");
	}

	bool Trial(std::string_view a_event, const RE::NiPoint3* a_at)
	{
		for (const auto& c : kTrialSnd) {
			if (a_event != c.card) continue;
			auto* p = RE::PlayerCharacter::GetSingleton();
			if (!p) return true;
			for (int i = 0; i < c.n; ++i) PlayOne(c.s[i], a_at ? *a_at : p->GetPosition(), 1.0f);
			return true;
		}
		return false;
	}
	bool HasTrial(std::string_view a_event)
	{
		for (const auto& c : kTrialSnd) if (a_event == c.card) return true;
		return false;
	}
	void TrialLoop(bool a_on)
	{
		static RE::BSSoundHandle h;
		static bool on = false;
		const CardSnd* c = nullptr;
		for (const auto& t : kTrialSnd) if (std::string_view("inside") == t.card) c = &t;
		if (!c) return;
		if (c->s[0].ours >= 0) {   // (his Sounds tab: Hold the Light's own hum, crossfading round)
			if (a_on && !on) Audio::LoopStart(Audio::kLoopRite + 100, static_cast<gen::Sound>(c->s[0].ours), RE::PlayerCharacter::GetSingleton()), on = true;
			else if (!a_on && on) Audio::LoopStop(Audio::kLoopRite + 100, 800), on = false;
			return;
		}
		if (a_on && !on) {
			auto* f = Form(c->s[0]);
			auto* am = RE::BSAudioManager::GetSingleton();
			auto* p = RE::PlayerCharacter::GetSingleton();
			if (f && am && p && am->GetSoundHandle(h, static_cast<RE::BSISoundDescriptor*>(f))) {
				h.SetPosition(p->GetPosition());
				if (auto* node = p->Get3D()) h.SetObjectToFollow(node);
				h.SetVolume(0.8f);
				h.Play();
				on = true;
			}
		} else if (!a_on && on) {
			h.FadeOutAndRelease(800);
			on = false;
		}
	}

	// (the workshop's Hit feel) a melee blow on one of the dead: the picture holds for a beat by the weapon's weight - longer on a
	// power attack, which also shakes the view; a power attack that kills throws the body
	void OnMeleeHit(RE::Actor* a_target, const RE::TESForm* a_source, bool a_heavy)
	{
		auto* w = a_source ? a_source->As<RE::TESObjectWEAP>() : nullptr;
		auto* p = RE::PlayerCharacter::GetSingleton();
		if (!w || !p || !a_target || w->IsBow() || w->IsCrossbow() || w->IsStaff()) return;
		if (w == p->GetEquippedObject(false)) WeaponHit(a_target->GetPosition() + RE::NiPoint3{ 0, 0, 70.0f });   // (its own hit sound, the workshop's)
		int k = 1;
		switch (w->GetWeaponType()) {
		case RE::WEAPON_TYPE::kHandToHandMelee:
		case RE::WEAPON_TYPE::kOneHandDagger: k = 0; break;
		case RE::WEAPON_TYPE::kTwoHandSword:
		case RE::WEAPON_TYPE::kTwoHandAxe: k = 2; break;
		default: k = 1; break;
		}
		static auto last = std::chrono::steady_clock::time_point{};
		const auto  now = std::chrono::steady_clock::now();
		if (now - last > std::chrono::milliseconds(140)) {
			last = now;
			if (const float ms = a_heavy ? kStopH[k] : kStopL[k]; ms > 0.5f && !Net::InLobby()) HoldFor(p, ms / 1000.0f), HoldFor(a_target, ms / 1000.0f);
			if (a_heavy && kShakeH[k] > 0.5f && Settings::ScreenShake()) RE::ShakeCamera(kShakeH[k] / 100.0f * 0.6f, p->GetPosition(), 0.25f);
		}
		// (The dead: "Heavies throw them") a power attack's killing blow hurls the body back - after the night's own damage for the
		// blow has landed (next on the main thread), before its death is dealt
		if (kHeavyThrows && a_heavy && Director::IsRoundUndead(a_target)) {
			Tasks::Add([h = a_target->GetHandle()] {
				auto a = h.get();
				auto* pl = RE::PlayerCharacter::GetSingleton();
				if (!a || !pl || a->IsDeleted()) return;
				if (a->AsActorValueOwner()->GetActorValue(RE::ActorValue::kHealth) > 0.0f && !a->IsDead()) return;
				if (auto* proc = pl->GetActorRuntimeData().currentProcess) {
					RE::NiPoint3 away = a->GetPosition() - pl->GetPosition();
					away.z = 0;
					if (away.Length() < 1.0f) away = { 0, 1, 0 };
					away.Unitize();
					proc->KnockExplosion(a.get(), a->GetPosition() - away * 60.0f + RE::NiPoint3{ 0, 0, 55.0f }, 5.0f * Gun::kRagdoll);
					Audio::At(gen::Sound::sx_body_thrown, a.get(), 0.8f);   // (his Sounds tab: a heavy throws a body)   // (from waist height behind, as every kill's fall - Director - but three times as hard; halved with all the rest)
				}
			});
		}
	}

	int Crowd() { return g_crowd; }
	// (Noah, Dec 2: his Sounds tab's class spells) each ladder of the altar's spells its own cast and its own landing, in place of
	// the spell's own release (muted once, as the data loads: tools never touch the other mods' files)
	void SpellSound(RE::FormID a_spell, bool a_land, const RE::NiPoint3* a_at)
	{
		static std::unordered_map<RE::FormID, std::pair<gen::Sound, gen::Sound>> by;
		static bool built = false;
		if (!built) {
			built = true;
			using S = gen::Sound;
			auto* dh = RE::TESDataHandler::GetSingleton();
			for (const auto& sp : coffer::kSpells) {
				const std::string_view lad = sp.ladderLabel ? sp.ladderLabel : "";
				std::optional<std::pair<S, S>> s;
				if (sp.cls == coffer::kSpellsword && (lad == "Fire" || lad == "Frost" || lad == "Shock" || lad == "Sun" || lad == "Arcane")) s = { S::sx_touch_spells_cast, S::sx_touch_spells_land };
				else if (lad == "Fire") s = { S::sx_fire_line_cast, S::sx_fire_line_land };
				else if (lad == "Frost") s = { S::sx_frost_line_cast, S::sx_frost_line_land };
				else if (lad == "Shock") s = { S::sx_shock_line_cast, S::sx_shock_line_land };
				else if (lad == "Sun") s = { S::sx_sun_line_cast, S::sx_sun_line_land };
				else if (lad == "Arcane") s = { S::sx_arcane_line_cast, S::sx_arcane_line_land };
				else if (lad == "Walls") s = { S::sx_walls_line_cast, S::sx_walls_line_land };
				else if (lad == "Storms") s = { S::sx_storms_line_cast, S::sx_storms_line_land };
				auto* f = dh ? dh->LookupForm<RE::SpellItem>(sp.id, sp.plugin) : nullptr;
				// (his Sounds tab's elements) its element's own charge, full charge, bolt in flight and burst, on the spell itself
				if (f && sp.cls != coffer::kSummoner) {
					static constexpr S kEl[coffer::kElements][4] = {   // charge loop, full charge (unused: Skyrim has no moment for it), in flight, burst - by coffer::Element
						{ S::sx_fire_charge_loop, S::sx_fire_charge_full, S::sx_fire_travel_loop, S::sx_fire_burst },
						{ S::sx_frost_charge_loop, S::sx_frost_charge_full, S::sx_frost_travel_loop, S::sx_frost_burst },
						{ S::sx_shock_charge_loop, S::sx_shock_charge_full, S::sx_shock_travel_loop, S::sx_shock_burst },
						{ S::sx_poison_charge_loop, S::sx_poison_charge_full, S::sx_poison_travel_loop, S::sx_poison_burst },
						{ S::sx_poison_charge_loop, S::sx_poison_charge_full, S::sx_poison_travel_loop, S::sx_poison_burst },
						{ S::sx_holy_charge_loop, S::sx_holy_charge_full, S::sx_holy_travel_loop, S::sx_holy_burst },
						{ S::sx_blood_charge_loop, S::sx_blood_charge_full, S::sx_blood_travel_loop, S::sx_blood_burst },
						{ S::sx_arcane_charge_loop, S::sx_arcane_charge_full, S::sx_arcane_travel_loop, S::sx_arcane_burst } };
					const auto& el = kEl[sp.element < coffer::kElements ? sp.element : coffer::kArcane];
					for (auto* e : f->effects) {
						auto* m = e ? e->baseEffect : nullptr;
						if (!m) continue;
						for (auto& snd : m->effectSounds) {
							if (snd.id == RE::MagicSystem::SoundID::kCastLoop || snd.id == RE::MagicSystem::SoundID::kReadyLoop) snd.sound = Audio::Descriptor(el[0]);   // (held, charged)
							else if (snd.id == RE::MagicSystem::SoundID::kHit) snd.sound = nullptr;   // (its landing is the ladder's own)
						}
						if (auto* pr = m->data.projectileBase) {
							pr->data.activeSoundLoop = Audio::Descriptor(el[2]);
							if (auto* ex = pr->data.explosionType) ex->data.sound1 = Audio::Descriptor(el[3]), ex->data.sound2 = nullptr;
						}
						if (auto* ex = m->data.explosion) ex->data.sound1 = Audio::Descriptor(el[3]), ex->data.sound2 = nullptr;
					}
				}
				if (!s || !f) continue;
				by[f->GetFormID()] = *s;
				for (auto* e : f->effects) {   // its own release and impact sounds silent: ours play instead
					if (auto* m = e ? e->baseEffect : nullptr) {
						for (auto& snd : m->effectSounds) {
							if (snd.id == RE::MagicSystem::SoundID::kRelease) snd.sound = nullptr;
						}
					}
				}
			}
			logger::info("picks: {} of the altar's spells cast and land with his Sounds tab's ladders", by.size());
		}
		const auto it = by.find(a_spell);
		if (it == by.end()) return;
		auto* p = RE::PlayerCharacter::GetSingleton();
		if (!p) return;
		if (a_land) Audio::Mine(it->second.second, a_at ? *a_at : p->GetPosition(), 0.8f);
		else Audio::Ui(it->second.first, 0.8f);
	}
	void WeaponSheathed()
	{
		auto* p = RE::PlayerCharacter::GetSingleton();
		if (const char* k = HeldWeaponKey(); k && p) Card(k, "sheathe", p->GetPosition());
	}
	// (Noah, Dec 2: his Sounds tab) a weapon's calm living hum while it's out in your hand - its own loop, faded in and out
	void TickHeld()
	{
		static std::string on;
		auto* p = RE::PlayerCharacter::GetSingleton();
		const char* k = p && p->AsActorState()->IsWeaponDrawn() && !p->IsDead() ? HeldWeaponKey() : nullptr;
		// (Noah, Dec 14, C3: "remove its idle hum while held") the Carian Wand keeps quiet in the hand
		const CardSnd* c = k && std::string_view(k) != "w:wand" ? Find(k, "idle") : nullptr;
		const std::string want = c && c->s[0].ours >= 0 ? std::string(k) : std::string();
		if (want == on) return;
		if (!on.empty()) Audio::LoopStop(kLoopHeld, 600);
		on = want;
		if (!on.empty()) {
			Audio::LoopStart(kLoopHeld, static_cast<gen::Sound>(c->s[0].ours), p);
			Audio::LoopVolume(kLoopHeld, c->s[0].gain);
		}
	}
	// (his Sounds tab) your shout fully recovered: ready to use again
	void TickShoutReady()
	{
		static float prev = 0;
		auto* p = RE::PlayerCharacter::GetSingleton();
		auto* proc = p ? p->GetActorRuntimeData().currentProcess : nullptr;
		const float cur = proc && proc->high ? proc->high->voiceRecoveryTime : 0.0f;
		if (prev > 0.5f && cur <= 0.0f && !p->IsDead()) Audio::Ui(gen::Sound::sx_shout_ready, 0.7f);
		prev = cur;
	}
	// (his Sounds tab's elements) one of the altar's spells charging in your hand: its element's full charge as it's ready, and its
	// fizzle if you let go before it is
	void TickCharge()
	{
		using S = gen::Sound;
		static std::unordered_map<RE::FormID, int> el;
		static bool built = false;
		if (!built) {
			built = true;
			auto* dh = RE::TESDataHandler::GetSingleton();
			for (const auto& sp : coffer::kSpells) {
				if (sp.cls == coffer::kSummoner) continue;
				if (auto* f = dh ? dh->LookupForm<RE::SpellItem>(sp.id, sp.plugin) : nullptr) el[f->GetFormID()] = sp.element;
			}
		}
		static constexpr S kFull[coffer::kElements] = { S::sx_fire_charge_full, S::sx_frost_charge_full, S::sx_shock_charge_full, S::sx_poison_charge_full,
			S::sx_poison_charge_full, S::sx_holy_charge_full, S::sx_blood_charge_full, S::sx_arcane_charge_full };
		static constexpr S kFizzle[coffer::kElements] = { S::sx_fire_fizzle, S::sx_frost_fizzle, S::sx_shock_fizzle, S::sx_poison_fizzle,
			S::sx_poison_fizzle, S::sx_holy_fizzle, S::sx_blood_fizzle, S::sx_arcane_fizzle };
		auto* p = RE::PlayerCharacter::GetSingleton();
		if (!p) return;
		static RE::MagicCaster::State was[2]{};
		static int wasEl[2]{ -1, -1 };
		for (int h = 0; h < 2; ++h) {
			auto* mc = p->GetMagicCaster(h ? RE::MagicSystem::CastingSource::kRightHand : RE::MagicSystem::CastingSource::kLeftHand);
			const auto st = mc ? mc->state.get() : RE::MagicCaster::State::kNone;
			const auto it = mc && mc->currentSpell ? el.find(mc->currentSpell->GetFormID()) : el.end();
			const int e = it != el.end() ? it->second : -1;
			if (was[h] == RE::MagicCaster::State::kCharging && st == RE::MagicCaster::State::kReady && e >= 0) Audio::Ui(kFull[e], 0.6f);
			if (was[h] == RE::MagicCaster::State::kCharging && (st == RE::MagicCaster::State::kNone || st == RE::MagicCaster::State::kUnk08 || st == RE::MagicCaster::State::kUnk09) && wasEl[h] >= 0) Audio::Ui(kFizzle[wasEl[h]], 0.6f);
			was[h] = st, wasEl[h] = e;
		}
	}
	void Tick(float a_delta)
	{
		TickHeld();
		TickCharge();
		TickShoutReady();
		if ((g_crowdT -= a_delta) > 0) return;
		g_crowdT = 0.5f;
		auto* p = RE::PlayerCharacter::GetSingleton();
		if (!p) return;
		int n = 0;
		const auto pp = p->GetPosition();
		for (auto h : Director::AliveHandles()) if (auto a = h.get(); a && !a->IsDead() && a->GetPosition().GetDistance(pp) < 3000.0f) ++n;
		g_crowd = n;
		// (Noah, 2026-11-26: "Some enemies float in the sky, alive and unkillable") one of the night's dead held high over the land
		// for four seconds running - not a dragon, not a body flying from a blow - set down on the ground under it, awake
		{
			static std::unordered_map<RE::FormID, float> high;
			std::unordered_map<RE::FormID, float> now;
			for (auto h : Director::AliveHandles()) {
				auto a = h.get();
				if (!a || a->IsDead() || a->IsDisabled() || !a->Is3DLoaded() || a->HasKeywordString("ActorTypeDragon") || a->IsInRagdollState()) continue;
				auto* cell = a->GetParentCell();
				if (!cell || cell->IsInteriorCell()) continue;
				auto at = a->GetPosition();
				float land = at.z;
				if (!RE::TES::GetSingleton()->GetLandHeight(at, land) || at.z - land < 600.0f) continue;
				// (Dec 4, the city tests: Solitude's streets stand on the arch some 2,000 over its land - every one of the dead walking
				// them was "held over the land" and dropped under the city, then raised again near you, over and over) only one
				// that is truly off the ground - Skyrim calls it in the air - counts; one on a street, a bridge or a roof is standing
				if (!a->IsInMidair()) continue;
				const float t = (high.contains(a->GetFormID()) ? high[a->GetFormID()] : 0.0f) + 0.5f;
				if (t >= 4.0f) {
					// set down on the first floor under its feet (a street under it before the land far below)
					at.z = Director::GroundAt({ at.x, at.y, at.z - 120.0f }, 0.0f).value_or(Director::GroundAt({ at.x, at.y, land }, 200.0f).value_or(land)) + 10.0f;
					a->SetPosition(at, true);
					a->EnableAI(true);
					logger::info("night: {} was held {:.0f} over the land - set down", a->GetName(), a->GetPosition().z - land);
					continue;
				}
				now[a->GetFormID()] = t;
			}
			high = std::move(now);
		}
		// (Noah, 2026-11-26: "Scale dragons to 50%") each dragon about at half the size it was made at - the bosses, the
		// mini-bosses, the three wyrms and the Echo of Alduin (Diverse Dragons' all) and Skyrim's own. Told by its own scale: one
		// at its full size or more (100+) is halved; one already under it (halved here, kept so in the save) is left be
		if (auto* pl = RE::ProcessLists::GetSingleton()) {
			for (auto& h : pl->highActorHandles) {
				auto a = h.get();
				if (!a || a->IsDead() || !a->HasKeywordString("ActorTypeDragon")) continue;
				// (Noah, Nov 26 night: "The dragons get stuck flying in the air") one aloft past 20 s is told it may not fly for
				// 12 s - it lands and fights on the ground - then may again
				{
					static std::unordered_map<RE::FormID, float> aloft, grounded;
					auto* st = a->AsActorState();
					const RE::FormID id = a->GetFormID();
					if (st) {
						if (grounded.contains(id)) {
							if ((grounded[id] -= 0.5f) <= 0) { st->actorState2.allowFlying = 1; grounded.erase(id); }
						} else if (st->IsFlying()) {
							if ((aloft[id] += 0.5f) > 20.0f) {
								st->actorState2.allowFlying = 0; grounded[id] = 12.0f; aloft.erase(id);
								logger::info("dragons: {} kept from flying for 12 s - it lands", a->GetName());
							}
						} else aloft.erase(id);
					}
				}
				const auto rs = a->GetReferenceRuntimeData().refScale;
				if (rs < 100) continue;
				if (Director::IsEchoOfAlduin(a.get())) continue;   // (Dec 20, his pick "Full size or bigger": the final boss keeps its 1.35)
				a->SetScale(rs / 100.0f * kDragonScale);
				logger::info("dragons: {} at half its size ({:.2f} -> {:.2f})", a->GetName(), rs / 100.0f, rs / 100.0f * kDragonScale);
			}
		}
	}
}
