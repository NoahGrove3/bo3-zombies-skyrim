#include "CurseOfAlduin.h"
#include "LoadScreens.h"
#include "CofferSpells.h"
#include "Perf.h"
#include "WorkshopPicks.h"

namespace coa
{
	namespace
	{
		void OnDataLoaded();

		// SkyUI's "N new menu(s) registered" (and its other start-up notes) don't reach the top-left corner
		struct NoticeFilter
		{
			static bool Drop(std::string_view t)
			{
				if (t.starts_with("$SKI")) {
					return true;
				}
				std::string l(t);
				std::ranges::transform(l, l.begin(), [](unsigned char c) { return static_cast<char>(std::tolower(c)); });
				return l.find("menu(s) registered") != std::string::npos || l.find("new menu") != std::string::npos ||
				       l.find("menus registered") != std::string::npos || l.find("mcm helper") != std::string::npos ||
				       l.find("skyui") != std::string::npos;
			}
			static RE::UI_MESSAGE_RESULTS thunk(RE::IMenu* a_this, RE::UIMessage& a_msg)
			{
				static REL::Relocation<std::uintptr_t> hudData{ RE::VTABLE_HUDData[0] };
				if (a_msg.type == RE::UI_MESSAGE_TYPE::kUpdate && a_msg.data && *reinterpret_cast<std::uintptr_t*>(a_msg.data) == hudData.address()) {
					auto* d = static_cast<RE::HUDData*>(a_msg.data);
					// (Noah: "there's a pop-up that flashes really quickly, and then it says, I receive an iron War Axe") nothing
					// shown while the new character's black is up
					if (d->type == RE::HUD_MESSAGE_TYPE::kNotification && d->text.c_str() && (Drop(d->text.c_str()) || Hud::IntroBusy())) {
						logger::info("hid notification: {}", d->text.c_str());
						return RE::UI_MESSAGE_RESULTS::kHandled;
					}
				}
				return func(a_this, a_msg);
			}
			static inline REL::Relocation<decltype(thunk)> func;
		};

		// (Noah) no spell ever hurts the one who cast it - you or anyone else: a harmful effect whose caster is its own target
		// (a fireball bursting at your feet, a mage caught in its own blast) is never applied. And (Noah: "walking over an
		// electrocuted body hurts me") nothing hurts you but a living foe: a harmful effect on you from yourself, from no one,
		// from a corpse or a hazard, or from someone not fighting you is dropped (the night's dead always count as foes, even
		// as they burst). Your own spells only hurt those who are fighting you (and the night's dead): townsfolk, followers
		// and anyone not hostile are spared.
		std::unordered_map<RE::FormID, float> g_summonHp;  // your summons' health a moment ago (SnapshotSummons, each frame)
		bool SelfHarm(RE::MagicTarget* a_this, const RE::MagicTarget::AddTargetData& a_data)
		{
			auto* me = a_this ? a_this->GetTargetStatsObject() : nullptr;
			if (!me || !a_data.effect || !a_data.effect->baseEffect) {
				return false;
			}
			auto* mg = a_data.effect->baseEffect;
			if (!(mg->IsHostile() || mg->IsDetrimental())) {
				return false;
			}
			if (a_data.caster && a_data.caster == me) {
				return true;
			}
			auto* player = RE::PlayerCharacter::GetSingleton();
			auto* caster = a_data.caster ? a_data.caster->As<RE::Actor>() : nullptr;
			// (Noah: "the summons shouldn't take damage from their owner") your harmful spells never land on your own summons
			if (player && caster == player && me != player) {
				if (auto* sm = me->As<RE::Actor>(); sm && ((sm->IsCommandedActor() && sm->GetCommandingActor().get() == player) || Classes::IsOwnSummon(sm))) return true;
			}
			if (player && me == player) {
				if (!caster) {
					return true;  // a hazard, a trap, a lingering field with no one behind it
				}
				if (Director::IsRoundUndead(caster) && !caster->IsDead()) {
					if (const float hm = Director::HarmMult(caster); hm < 0.999f) {  // (the harpies' spells, toned down)
						auto& d = const_cast<RE::MagicTarget::AddTargetData&>(a_data);
						d.power *= hm;
						if (d.magnitude > 0) d.magnitude *= hm;
					}
					return false;
				}
				return caster->IsDead() || !Director::IsFoe(caster);
			}
			if (player && caster == player) {
				auto* target = me->As<RE::Actor>();
				return target && !Director::IsFoe(target);
			}
			// (Noah: "the summons are too strong ... they deal too much damage") a summon's own spells barely scratch the
			// night's dead - what its blows and bolts do to them is the share counted on the hit (TESHitEvent below), by the
			// rung of your summon spells; and the night's dead's spells hurt your summons by that same rule the other way
			if (player && caster && caster != player && Director::PlayerSide(caster, player)) {
				if (auto* target = me->As<RE::Actor>(); target && Director::IsRoundUndead(target)) {
					auto& d = const_cast<RE::MagicTarget::AddTargetData&>(a_data);
					d.power *= 0.1f;
					if (d.magnitude > 0) d.magnitude *= 0.1f;
				}
			}
			return false;
		}
		template <int N>
		struct NoSelfHarm
		{
			static bool thunk(RE::MagicTarget* a_this, RE::MagicTarget::AddTargetData& a_data)
			{
				if (SelfHarm(a_this, a_data)) {
					static int said = 0;
					if (said++ < 40) {
						logger::info("magic: {} spared its own {}", a_this->GetTargetStatsObject()->GetName(), a_data.effect->baseEffect->GetName());
					}
					return false;
				}
				return func(a_this, a_data);
			}
			static inline REL::Relocation<decltype(thunk)> func;
		};
		// the vtable of a class's MagicTarget part: the one whose object locator says it sits 0x98 into the actor
		template <std::size_t M>
		std::uintptr_t MagicTargetVtbl(const std::array<REL::VariantID, M>& a_vtbls)
		{
			for (const auto& id : a_vtbls) {
				const std::uintptr_t v = id.address();
				if (!v) continue;
				const auto* col = *reinterpret_cast<const std::uint32_t* const*>(v - sizeof(void*));
				if (col && col[1] == 0x98) return v;
			}
			return 0;
		}
		// The Address Library's vtable ids can miss on this game version: the vtables are then read off live objects
		// (the player's own MagicTarget part, and the first plain Character met in the world).
		bool g_harmHooked[2] = { false, false };
		void HookHarm(int a_which, std::uintptr_t a_vtbl)
		{
			if (g_harmHooked[a_which] || !a_vtbl) {
				return;
			}
			g_harmHooked[a_which] = true;
			REL::Relocation<std::uintptr_t> mt{ a_vtbl };
			if (a_which == 0) {
				NoSelfHarm<0>::func = mt.write_vfunc(0x1, NoSelfHarm<0>::thunk);
			} else {
				NoSelfHarm<1>::func = mt.write_vfunc(0x1, NoSelfHarm<1>::thunk);
			}
			logger::info("hooked {} magic (live vtable): no self-harm", a_which == 0 ? "the actors'" : "your");
		}
		void HookHarmLive(RE::PlayerCharacter* a_player)
		{
			if (!g_harmHooked[1] && a_player) {
				HookHarm(1, *reinterpret_cast<std::uintptr_t*>(static_cast<RE::MagicTarget*>(a_player)));
			}
			if (!g_harmHooked[0]) {
				static const std::uintptr_t playerTop = a_player ? *reinterpret_cast<std::uintptr_t*>(a_player) : 0;
				for (auto& h : RE::ProcessLists::GetSingleton()->highActorHandles) {
					auto a = h.get();
					if (a && a.get() != a_player && a->GetFormType() == RE::FormType::ActorCharacter &&
						*reinterpret_cast<std::uintptr_t*>(a.get()) != playerTop) {
						HookHarm(0, *reinterpret_cast<std::uintptr_t*>(static_cast<RE::MagicTarget*>(a.get())));
						break;
					}
				}
			}
		}

		// (Noah: "sometimes when I die I don't get the death screen at all - just the normal Skyrim death") a blow that
		// lands in the instant the essential flag is off (something clears it each frame; it is set back) killed you for
		// real. Skyrim's kill itself is turned aside now: you are left on 1 health and the fall takes it from there.
		// (Noah: "the visual effects are still overwhelming, especially when casting spells at the feet from the explosion")
		// the explosions your own spells set off are drawn at half size, their flash a little dimmer and tighter (the
		// damage and its reach are untouched)
		struct SmallExplosions
		{
			static void thunk(RE::Explosion* a_this, float a_delta)
			{
				func(a_this, a_delta);
				if (!a_this) return;
				auto& rd = a_this->GetExplosionRuntimeData();
				auto* player = RE::PlayerCharacter::GetSingleton();
				bool mine = rd.actorOwner.get().get() == player;
				if (!mine && rd.actorCause) mine = rd.actorCause->actor.get().get() == player;
				if (!mine) return;
				auto* o = a_this->Get3D();
				if (!o) return;
				// (held every update: the game puts the model back to the ref's own size)
				const float want = std::max(0.1f, a_this->GetReferenceRuntimeData().refScale / 100.0f) * 0.5f;
				if (std::abs(o->local.scale - want) > 0.01f) o->local.scale = want;
				static std::mutex                        m;
				static std::unordered_set<std::uint32_t> dimmed;
				{
					std::scoped_lock l(m);
					if (dimmed.size() > 500) dimmed.clear();
					if (!dimmed.insert(a_this->GetFormID()).second) return;
				}
				if (rd.light) {
					auto& ld = rd.light->GetLightRuntimeData();
					ld.diffuse.red *= 0.6f, ld.diffuse.green *= 0.6f, ld.diffuse.blue *= 0.6f;
					rd.light->SetLightAttenuation(ld.radius.x * 0.6f);
				}
				if (static int said = 0; said++ < 5) logger::info("explosions: one of yours drawn at half size");
			}
			static inline REL::Relocation<decltype(thunk)> func;
		};
		// (Noah: "our modded enemies ... should drop very little skill point XP") skill progress won fighting one of the night's
		// kinds (the enemies sheet's - at night or met in the wilds) is a quarter of Skyrim's
		std::atomic<std::int64_t> g_ourFoeAt{ 0 };   // when you last struck one of ours (ms)
		std::unordered_set<RE::FormID> g_ourBases;
		bool OurEnemy(RE::Actor* a)
		{
			if (!a) return false;
			if (g_ourBases.empty()) {
				auto* dh = RE::TESDataHandler::GetSingleton();
				for (const auto& e : gen::kEnemies) if (auto* f = dh->LookupForm(e.form.localId, e.form.plugin)) g_ourBases.insert(f->GetFormID());
				g_ourBases.insert(0);
			}
			auto* b = a->GetActorBase();
			if (b && g_ourBases.contains(b->GetFormID())) return true;
			if (auto* tb = a->GetTemplateBase(); tb && g_ourBases.contains(tb->GetFormID())) return true;
			return false;
		}
		std::int64_t NowMs() { return std::chrono::duration_cast<std::chrono::milliseconds>(std::chrono::steady_clock::now().time_since_epoch()).count(); }
		// (Noah, Dec 5: "i want the night enemies to not drop any XP" - Experience is told 0 for every kind of ours, and in case a 0
		// falls back to its race's XP) XP that comes in the moment one of ours dies, other than our own trial or city XP, is taken back
		std::atomic<std::int64_t> g_ourDiedAt{ 0 }, g_shareAt{ 0 };
		constexpr float kNightXpShare = 0.1f, kNightSkillShare = 0.15f;   // (Dec 14, I4: the night's XP and skill XP kept low - small calls, in the workshop)
		thread_local bool g_ourSkillGrant = false;
		void KillXpGuard(RE::PlayerCharacter* a_p)
		{
			auto* sk = a_p ? a_p->GetInfoRuntimeData().skills : nullptr;
			if (!sk || !sk->data) return;
			static float          last = -1.0f;
			static std::uint16_t  lastLvl = 0;
			const float           xp = sk->data->xp;
			const auto            lvl = a_p->GetLevel();
			const std::int64_t    now = NowMs();
			if (last >= 0.0f && lvl == lastLvl && xp > last + 0.01f && now - g_ourDiedAt.load() < 1500 && now - g_shareAt.load() > 3000) {
				// (Noah, Dec 14: "Bring back XP" - "Since there's a lot of zombies in the night, that needs to be low") a tenth of it kept
				if (static int told = 0; told++ < 8) logger::info("xp: {:.1f} from one of the dead, a tenth kept", xp - last);
				sk->data->xp = last + (xp - last) * kNightXpShare;
				return;
			}
			last = xp, lastLvl = lvl;
		}
		struct PlayerUseSkill
		{
			static void thunk(RE::PlayerCharacter* a_this, RE::ActorValue a_av, float a_points, RE::TESForm* a_arg3)
			{
				bool ours = NowMs() - g_ourFoeAt.load() < 1500;
				if (!ours && a_this) if (auto t = a_this->GetActorRuntimeData().currentCombatTarget.get(); t && OurEnemy(t.get())) ours = true;
				// (Noah, Dec 5: "i want the night enemies to not drop any XP or skills experience" - his pick: both) no skill rises from
				// fighting the dead: striking them, being struck, or anything used while a night is under way
				if (!ours && Director::DevNightUp()) ours = true;
				// (Noah, Dec 14, E1/E2/I4: skill XP back for every weapon and spell, each its own skill, but low) a small share kept
				if (ours && !g_ourSkillGrant) {
					if (static int told = 0; told++ < 6) logger::info("skills: {:.1f} toward skill {} - {:.0f}% kept (a night of the dead)", a_points, static_cast<int>(a_av), kNightSkillShare * 100);
					a_points *= kNightSkillShare;
				}
				func(a_this, a_av, a_points, a_arg3);
			}
			static inline REL::Relocation<decltype(thunk)> func;
		};
		struct PlayerKill
		{
			static void thunk(RE::Actor* a_this, RE::Actor* a_attacker, float a_damage, bool a_sendEvent, bool a_ragdollInstant)
			{
				if (a_this && !a_this->IsDead() && Party::HoldsDeath()) {
					auto*       av = a_this->AsActorValueOwner();
					const float hp = av->GetActorValue(RE::ActorValue::kHealth);
					if (hp < 1.0f) av->RestoreActorValue(RE::ActorValue::kHealth, 1.0f - hp);
					a_this->GetActorRuntimeData().boolFlags.set(RE::Actor::BOOL_FLAGS::kEssential);
					if (static int said = 0; said++ < 10) logger::info("death: a killing blow ({} , {:.0f}) turned aside - you fall instead", a_attacker ? a_attacker->GetName() : "none", a_damage);
					return;
				}
				func(a_this, a_attacker, a_damage, a_sendEvent, a_ragdollInstant);
			}
			static inline REL::Relocation<decltype(thunk)> func;
		};
		// (Noah: "make any of my attacks deal zero damage to my summons") one of your summons (Skyrim's own, ours called up
		// here, the risen and the Riftblade's atronachs) is never hurt by you: what your blow took is given straight back,
		// and a killing blow of yours is turned aside
		bool MySummon(RE::Actor* a_this)
		{
			auto* p = RE::PlayerCharacter::GetSingleton();
			if (!a_this || !p || a_this == p) return false;
			if (a_this->IsCommandedActor()) {
				if (auto c = a_this->GetCommandingActor(); c && c.get() == p) return true;
			}
			return Classes::IsOwnSummon(a_this);
		}
		bool ByPlayer(RE::Actor* a_attacker)
		{
			auto* p = RE::PlayerCharacter::GetSingleton();
			return a_attacker && p && a_attacker == p;
		}
		struct SummonHarm
		{
			static void thunk(RE::Actor* a_this, RE::Actor* a_attacker, float a_damage)
			{
				// (Noah: "the bone dragon started fighting me - make sure it can't hurt the host or other players") a summon of
				// yours never harms a friend of the party: the blow does nothing, and its fight with them is dropped
				if (a_this && a_attacker && a_damage != 0.0f && Party::IsFriend(a_this) && MySummon(a_attacker)) {
					a_attacker->StopCombat();
					return;
				}
				func(a_this, a_attacker, a_damage);
				if (ByPlayer(a_attacker) && MySummon(a_this) && !a_this->IsDead()) {
					auto* av = a_this->AsActorValueOwner();
					av->RestoreActorValue(RE::ActorValue::kHealth, std::abs(a_damage));  // (the blow given back)
					// (Noah, Nov 27: "my summons will fight me back if I hit them" - his pick, "Ignore your hits") Skyrim's own count of
					// friendly hits is switched off for it (Papyrus's IgnoreFriendlyHits), and a fight it picked with you is dropped
					a_this->formFlags |= RE::TESObjectREFR::RecordFlags::kIgnoreFriendlyHits;
					Tasks::Later(0.05f, [h = a_this->GetHandle()] {
						auto a = h.get();
						auto* pc = RE::PlayerCharacter::GetSingleton();
						if (!a || !pc || a->IsDead()) return;
						auto t = a->GetActorRuntimeData().currentCombatTarget.get();
						if (a->IsHostileToActor(pc) || (t && t.get() == pc)) {
							a->StopCombat();
							if (static int said = 0; said++ < 10) logger::info("summons: {} let your blow go (no fight with you)", a->GetName());
						}
					});
				}
			}
			static inline REL::Relocation<decltype(thunk)> func;
		};
		// (Noah: "I died to my own spell when using the fully upgraded ice bow") whatever of yours lands on you - a bow's strike
		// spell, its blast, its frost - is given straight back: nothing you loose can hurt you
		struct PlayerSelfHarm
		{
			static void thunk(RE::Actor* a_this, RE::Actor* a_attacker, float a_damage)
			{
				if (a_this && a_attacker && a_attacker != a_this && MySummon(a_attacker)) {  // (your own summons - the Bone-Throne's dragon - never hurt you)
					a_attacker->StopCombat();
					if (static int said = 0; said++ < 10) logger::info("hurt: {}'s blow on you turned aside (your summon)", a_attacker->GetName());
					return;
				}
				func(a_this, a_attacker, a_damage);
				if (a_this && a_attacker == a_this && !a_this->IsDead() && a_damage != 0.0f) {
					a_this->AsActorValueOwner()->RestoreActorValue(RE::ActorValue::kHealth, std::abs(a_damage));
					if (static int said = 0; said++ < 10) logger::info("hurt: your own {:.0f} damage given back", std::abs(a_damage));
				}
			}
			static inline REL::Relocation<decltype(thunk)> func;
		};
		struct SummonKill
		{
			static void thunk(RE::Actor* a_this, RE::Actor* a_attacker, float a_damage, bool a_sendEvent, bool a_ragdollInstant)
			{
				if (a_this && !a_this->IsDead() && ByPlayer(a_attacker) && MySummon(a_this)) {
					auto*       av = a_this->AsActorValueOwner();
					const float hp = av->GetActorValue(RE::ActorValue::kHealth), top = av->GetPermanentActorValue(RE::ActorValue::kHealth);
					if (hp < top * 0.5f) av->RestoreActorValue(RE::ActorValue::kHealth, top * 0.5f - hp);
					if (static int said = 0; said++ < 10) logger::info("summons: your blow on {} turned aside", a_this->GetName());
					return;
				}
				func(a_this, a_attacker, a_damage, a_sendEvent, a_ragdollInstant);
			}
			static inline REL::Relocation<decltype(thunk)> func;
		};
		// (Noah, Dec 5: "the stronger draugr have a move that knocks me on the ground over and over - find out which enemy is doing that, as
		// well as the enemy that's making the wind blasts") the last blow and the last spell effect that reached you from the night's
		// dead, so a knockdown can name them (log: "knockdown:", "hit you:", "effect on you:")
		struct LastOnYou { std::string what; std::chrono::steady_clock::time_point at{}; };
		LastOnYou g_lastHitOnYou, g_lastEffectOnYou;
		std::string FormLabel(RE::TESForm* a_f)
		{
			if (!a_f) return "nothing";
			auto* file = a_f->GetFile(0);
			const char* name = a_f->GetName();
			return fmt::format("{} [{:08X} {} {}]", name && *name ? name : "(no name)", a_f->GetFormID(), RE::FormTypeToString(a_f->GetFormType()), file ? file->GetFilename() : "?");
		}
		std::chrono::steady_clock::time_point g_playerTicked{};
		// (Noah: "it needs to be a blood moon") the moons coloured right after the sky's own update of them, so its colour is
		// the last word each frame (Director::TintMoons)
		struct MoonUpdate
		{
			static void thunk(RE::Moon* a_this, RE::Sky* a_sky, float a_arg)
			{
				func(a_this, a_sky, a_arg);
				Director::TintMoons();
			}
			static inline REL::Relocation<decltype(thunk)> func;
		};
		struct PlayerUpdate
		{
			static void thunk(RE::PlayerCharacter* a_this, float a_delta)
			{
				if (!g_harmHooked[0] || !g_harmHooked[1]) {
					HookHarmLive(a_this);
				}
				// (a trace of the first ticks after each load: if the game ever stops there, the log shows where)
				static int trace = 0;
				if (auto* ui = RE::UI::GetSingleton(); ui && ui->IsMenuOpen(RE::LoadingMenu::MENU_NAME)) {
					trace = 0;
				}
				const bool tr = trace < 240;
				auto       T = [&](const char* a_what) {
                    if (tr) {
                        logger::info("tick {} {}", trace, a_what);
                    }
				};
				++trace;
				Watchdog::PlayerTicked();
				KillXpGuard(a_this);
				T("game");
				g_playerTicked = std::chrono::steady_clock::now();
				func(a_this, a_delta);
				{   // (Noah, Dec 5) you knocked off your feet: what last struck you, what last hit you with a spell, who's close
					static bool down = false;
					const bool now = a_this && (a_this->IsInRagdollState() || a_this->AsActorState()->GetKnockState() != RE::KNOCK_STATE_ENUM::kNormal);
					if (now && !down) {
						const auto t = std::chrono::steady_clock::now();
						auto ago = [&](const LastOnYou& l) { return l.what.empty() ? std::string("none") : fmt::format("{} ({:.1f} s before)", l.what, std::chrono::duration<float>(t - l.at).count()); };
						std::string nearBy;
						if (auto* pl = RE::ProcessLists::GetSingleton()) {
							for (auto& h : pl->highActorHandles) {
								auto a = h.get();
								if (a && !a->IsDead() && a.get() != a_this && a->GetPosition().GetDistance(a_this->GetPosition()) < 600.0f) nearBy += fmt::format("{} {:.0f}, ", a->GetName(), a->GetPosition().GetDistance(a_this->GetPosition()));
							}
						}
						logger::info("knockdown: you are knocked down - last blow: {} | last spell on you: {} | close by: {}", ago(g_lastHitOnYou), ago(g_lastEffectOnYou), nearBy.empty() ? "nobody" : nearBy);
					}
					down = now;
				}
				Ours(a_this, a_delta, T);
			}
			// everything of ours each frame, after the game's own update of you
			template <class Trace>
			static void Ours(RE::PlayerCharacter* a_this, float a_delta, Trace& T)
			{
				// (Noah: crashes at the loading screen after dying) nothing of ours runs while a load is under way (the world
				// is being torn down under it), and once you are dead only the party, the HUD's sound and the audio go on
				if (auto* ui = RE::UI::GetSingleton(); ui && ui->IsMenuOpen(RE::LoadingMenu::MENU_NAME)) {
					return;
				}
				if (a_this && a_this->IsDead()) {
					try {
						Party::Tick(a_delta);
						Audio::Tick(a_delta);
					} catch (const std::exception& e) {
						logger::error("tick (dead): {}", e.what());
					}
					return;
				}
				try {
					using Perf::Scope;
					static std::uint64_t frames = 0;
					Perf::Report(++frames);
					T("save");
					{ Scope q(Perf::kSave); Save::Guard(); DevTools::RunQueuedInGame(); }
					T("intro");
					{ Scope q(Perf::kIntro); Intro::Tick(); }
					T("director");
					{ Scope q(Perf::kDirector); Director::Tick(a_delta); }
					T("gun");
					{ Scope q(Perf::kGun); Gun::Tick(a_delta); }
					T("shops");
					{ Scope q(Perf::kShops); Shops::Tick(a_delta); Kit::Tick(a_delta); Tablet::Tick(a_delta); WeaponFx::Tick(); Puzzles::Tick(a_delta); }
					{ Scope q(Perf::kClasses); Classes::Tick(); Classes::TickFast(a_delta); }
					{  // (your summons' health this frame: a blow of yours on one is given back - HitWatch)
						g_summonHp.clear();
						auto* pc = RE::PlayerCharacter::GetSingleton();
						for (auto& h : RE::ProcessLists::GetSingleton()->highActorHandles) {
							auto a = h.get();
							if (a && pc && a.get() != pc && !a->IsDead() && ((a->IsCommandedActor() && a->GetCommandingActor().get() == pc) || Classes::IsOwnSummon(a.get())))
								g_summonHp[a->GetFormID()] = a->AsActorValueOwner()->GetActorValue(RE::ActorValue::kHealth);
						}
					}
					T("perks");
					{ Scope q(Perf::kPerks); Perks::Tick(); }
					T("party");
					{ Scope q(Perf::kParty); Party::Tick(a_delta); }
					T("compass");
					{  // (the audit's performance pass) the compass's marks are world bearings - turning is drawn each frame by the
						// HUD - so they are worked out 15 times a second, not every frame
						static float acc = 0;
						Compass::Heading();
						if ((acc += a_delta) >= 1.0f / 15.0f) {
							Scope q(Perf::kCompass);
							Compass::Tick(acc);
							acc = 0;
						}
					}
					T("loot");
					{ Scope q(Perf::kLoot); Loot::Tick(a_delta); }
					T("movement");
					{ Scope q(Perf::kMovement); Movement::Tick(a_delta); }
					T("audio");
					{ Scope q(Perf::kAudio); Audio::Tick(a_delta); }
					T("ground");
					Ground::Tick(a_delta);   // (Noah: "anything that is floating should be fixed for the whole map")
					T("done");
				} catch (const std::exception& e) {
					logger::error("tick: {}", e.what());
				}
			}
			static inline REL::Relocation<decltype(thunk)> func;
		};

		// (Noah: "The night never started" / "the echo altar stones aren't moving. They're frozen" - both in the free camera)
		// Skyrim stops updating you while its free camera (tfc) is on, and the whole mod ran from that update: the night's
		// clock, the altars, the dead all stood still. With the free camera on, the mod's frame runs from the screen's frame
		// instead (never while a menu pauses the game or a load is under way)
		void FreeCamTickImpl()
		{
			auto* cam = RE::PlayerCamera::GetSingleton();
			auto* pc = RE::PlayerCharacter::GetSingleton();
			auto* ui = RE::UI::GetSingleton();
			if (!cam || !pc || !ui || !cam->IsInFreeCameraMode() || ui->GameIsPaused() || ui->IsMenuOpen(RE::LoadingMenu::MENU_NAME)) return;
			const auto now = std::chrono::steady_clock::now();
			if (now - g_playerTicked < std::chrono::milliseconds(150)) return;   // (the game still updates you: nothing to stand in for)
			static auto last = now;
			const float dt = std::clamp(std::chrono::duration<float>(now - last).count(), 0.0f, 0.1f);
			last = now;
			static bool told = false;
			if (!told) told = true, logger::info("free camera: the mod's frame runs from the screen's frame while you aren't updated");
			auto T = [](const char*) {};
			PlayerUpdate::Ours(pc, dt * RE::BSTimer::QGlobalTimeMultiplier(), T);
		}

		class MenuWatch : public RE::BSTEventSink<RE::MenuOpenCloseEvent>
		{
		public:
			static MenuWatch* Get()
			{
				static MenuWatch s;
				return &s;
			}
			RE::BSEventNotifyControl ProcessEvent(const RE::MenuOpenCloseEvent* a_event, RE::BSTEventSource<RE::MenuOpenCloseEvent>*) override
			{
				if (!a_event) {
					return RE::BSEventNotifyControl::kContinue;
				}
				Audio::SetMenuMusic();  // the main menu plays our track (read by the game when the menu opens)
				// (Noah: the launch's own loading screen) the first menu Skyrim opens: our Present hook goes in now, drawing only
				// the loading screen until the data has loaded
				if (static bool early = false; !early && a_event->opening) {
					early = true;
					Hud::Install(false);
				}
				if (a_event->opening && a_event->menuName == RE::JournalMenu::MENU_NAME) Settings::HideOtherMcms();
				if (a_event->opening && a_event->menuName == RE::TutorialMenu::MENU_NAME) {
					// Skyrim's tutorial pop-ups (low health, low stamina, low magicka...) close the moment they open
					if (auto* q = RE::UIMessageQueue::GetSingleton()) {
						q->AddMessage(RE::TutorialMenu::MENU_NAME, RE::UI_MESSAGE_TYPE::kHide, nullptr);
					}
				}
				if (a_event->opening && a_event->menuName == RE::SleepWaitMenu::MENU_NAME && dataLoaded && !Save::Flag(Save::kFlagStarted)) {
					// (Noah: "I can wait all the way through the night, and it resets to day") before a class is chosen the
					// clock holds at day - said so, rather than a night that silently turns back to morning
					Hud::Banner("The nights begin once you choose your class at an Echo Altar - until then it stays day", 5.0f);
				}
				if (a_event->opening && a_event->menuName == RE::SleepWaitMenu::MENU_NAME && dataLoaded && Save::Flag(Save::kFlagStarted)) {
					// (Noah) once the nights have begun the Curse's own rest screen takes the wait menu's place
					if (auto* q = RE::UIMessageQueue::GetSingleton()) q->AddMessage(RE::SleepWaitMenu::MENU_NAME, RE::UI_MESSAGE_TYPE::kHide, nullptr);
					Tasks::Add([] { Director::OpenRest(); });
				} else if (a_event->opening && a_event->menuName == RE::SleepWaitMenu::MENU_NAME && dataLoaded) {
					if (std::string why; !Director::MayRest(why)) {
						if (auto* q = RE::UIMessageQueue::GetSingleton()) {
							q->AddMessage(RE::SleepWaitMenu::MENU_NAME, RE::UI_MESSAGE_TYPE::kHide, nullptr);
						}
						Hud::Banner(why, 3.5f);
					}
				}
				if (a_event->menuName == RE::MainMenu::MENU_NAME) {
					Audio::MenuUiSounds(a_event->opening);
					Save::ForgetSnapshot();
					Intro::OnMainMenu();
				}
				// "Data loaded" without the Script Extender: the first menu event once the player form exists.
				if (!dataLoaded && RE::TESForm::LookupByID(0x7)) {
					dataLoaded = true;
					OnDataLoaded();
				}
				if (dataLoaded) {
					Intro::Install();  // keep MQQuickstart at 3 for the next new game
				}
				// (Noah, 2026-11-23: "it looks normal on my monitor but my laptop screen it looks off" - the character creator and the
				// pause menu) their pictures are made for 16:9; on a 16:10 screen Skyrim shows them whole with bands above and below,
				// so the creator's panel runs past its bottom bar. On a screen of another shape they are stretched to fill it
				// (16:10 is 11% taller - hardly seen); on 16:9 nothing changes
				// (Dec 2, his clips: "our UI often not showing ... flickers Skyrim UI before ours") the menus we draw over - the Tab
				// ring, the Inventory, the Magic, the Esc journal - are hidden whole the moment Skyrim opens them, before their first
				// frame is drawn; ours shows each again only once its own parts are out of sight (HudMenus.inl)
				if (a_event->opening && Hud::kTally) {
					const auto& n = a_event->menuName;
					auto*       ui = RE::UI::GetSingleton();
					if (ui && !ui->IsMenuOpen(RE::MainMenu::MENU_NAME) &&
						(((n == RE::InventoryMenu::MENU_NAME || n == RE::MagicMenu::MENU_NAME) && !Hud::kDiaryItems) || (n == RE::TweenMenu::MENU_NAME && !Hud::kDiaryTween) || n == RE::JournalMenu::MENU_NAME)) {   // (Dear Diary's, his picks: shown as they open)
						if (auto m = ui->GetMenu(n); m && m->uiMovie) m->uiMovie->SetVisible(false);
					}
				}
				// (Noah, Dec 4: "the dear diary UI windows are stretched") Dear Diary's Tab menu is made to be shown whole: no longer stretched
				if (a_event->opening && (a_event->menuName == RE::RaceSexMenu::MENU_NAME || (a_event->menuName == RE::TweenMenu::MENU_NAME && !Hud::kDiaryTween))) {
					const std::string name{ a_event->menuName.c_str() };
					Tasks::AddUI([name] {
						auto* ui = RE::UI::GetSingleton();
						auto  menu = ui ? ui->GetMenu(name) : nullptr;
						if (!menu || !menu->uiMovie) return;
						auto*       mc = RE::MenuCursor::GetSingleton();
						const auto  sw = mc ? static_cast<float>(mc->GetRuntimeData().screenWidthX) : 0.0f, sh = mc ? static_cast<float>(mc->GetRuntimeData().screenWidthY) : 0.0f;
						const float aspect = sw > 1 && sh > 1 ? sw / sh : 16.0f / 9.0f;
						if (std::abs(aspect - 16.0f / 9.0f) > 0.02f) {
							menu->uiMovie->SetViewScaleMode(RE::GFxMovieView::ScaleModeType::kExactFit);
							static int told = 0;
							if (told++ < 4) logger::info("menus: {} stretched to fill a {:.2f}:1 screen", name, aspect);
						}
					});
				}
				// (Noah) making your character: your armour comes off while the menu is up (you see the body and face you are
				// shaping), and goes back on as it closes
				if (a_event->menuName == RE::RaceSexMenu::MENU_NAME) {
					static std::vector<RE::TESBoundObject*> worn;
					auto* pl = RE::PlayerCharacter::GetSingleton();
					auto* em = RE::ActorEquipManager::GetSingleton();
					if (pl && em && a_event->opening) {
						worn.clear();
						auto* under = Classes::Underwear();
						for (auto& [obj, e] : pl->GetInventory([](RE::TESBoundObject& o) { return o.IsArmor(); })) {
							if (obj && obj != under && e.second && e.second->IsWorn()) {
								worn.push_back(obj);
							}
						}
						for (auto* o : worn) {
							em->UnequipObject(pl, o, nullptr, 1, nullptr, false, false, false, true);
						}
						Classes::DressUnder(true);  // (Noah: her bra and underwear on while you shape her, not bare)
						// (Noah's creator test, Dec 2: "as the creator first opens you stand with your fists up until you change race")
						// hands lowered and the body set back to standing as the menu opens, and again a moment later (the menu's own
						// camera puts the graph back once it is up)
						const auto calm = [] {
							auto* p = RE::PlayerCharacter::GetSingleton();
							if (!p) return;
							if (p->AsActorState()->IsWeaponDrawn()) p->DrawWeaponMagicHands(false);
							p->AsActorState()->actorState2.weaponState = RE::WEAPON_STATE::kSheathed;
							p->NotifyAnimationGraph("IdleForceDefaultState");
						};
						calm();
						Tasks::Later(0.3f, calm);
						Tasks::Later(1.0f, calm);
						// (Noah, 2026-11-23: "my female character is naked in the race menu") a change of sex or race inside the
						// creator rebuilds you and drops what you wear, and nothing dressed you again while it was up: every half
						// second the menu is open, the underwear goes back on if it isn't
						static std::atomic<bool> watching{ false };
						if (!watching.exchange(true)) {
							std::thread([] {
								for (int i = 0; i < 20 * 60 * 60; ++i) {   // (an hour at most)
									std::this_thread::sleep_for(std::chrono::milliseconds(500));
									auto* ui = RE::UI::GetSingleton();
									if (!ui || !ui->IsMenuOpen(RE::RaceSexMenu::MENU_NAME)) break;
									SKSE::GetTaskInterface()->AddTask([] {
										if (auto* ui2 = RE::UI::GetSingleton(); ui2 && ui2->IsMenuOpen(RE::RaceSexMenu::MENU_NAME)) Classes::DressUnder(true);
									});
								}
								watching = false;
							}).detach();
						}
						logger::info("character menu: {} pieces of armour taken off", worn.size());
					} else if (pl && em && !a_event->opening) {
						if (auto* under = Classes::Underwear(); under && !(pl->GetActorBase() && pl->GetActorBase()->IsFemale()) && pl->GetItemCount(under) > 0) {
							em->UnequipObject(pl, under, nullptr, 1, nullptr, false, false, false, true);  // (a man keeps HIMBO's own)
						}
						for (auto* o : worn) {
							em->EquipObject(pl, o, nullptr, 1, nullptr, false, false, false, true);
						}
						logger::info("character menu: {} pieces of armour put back on", worn.size());
						worn.clear();
					}
				}
				// (Noah: too dark to see her) the menu lights you like a portrait: a warm key light in front of your face, a soft
				// fill from the side (Skyrim's own load-screen lights), and midday for as long as the menu is up
				if (a_event->menuName == RE::RaceSexMenu::MENU_NAME) {
					static std::vector<RE::ObjectRefHandle> lamps;
					static float                            hourWas = -1;
					auto*                                   pl = RE::PlayerCharacter::GetSingleton();
					auto*                                   cal = RE::Calendar::GetSingleton();
					for (auto& h : lamps) {
						if (auto r = h.get()) {
							r->Disable();
							r->SetDelete(true);
						}
					}
					lamps.clear();
					if (a_event->opening && pl && pl->Is3DLoaded()) {
						// (Noah: "the character creation lighting is very bright, it's hard to see") no midday and no key light
						// any more: only the soft fill from the side, over RaceMenu's own light
						(void)cal;
						const float        yaw = pl->GetAngleZ();
						const RE::NiPoint3 F{ std::sin(yaw), std::cos(yaw), 0 }, R{ std::cos(yaw), -std::sin(yaw), 0 };
						const RE::NiPoint3 at = pl->GetPosition();
						struct L { RE::FormID id; RE::NiPoint3 off; };
						const L kLamps[1] = { { 0x105305, F * 90.0f - R * 220.0f + RE::NiPoint3{ 0, 0, 120 } } };
						for (const auto& l : kLamps) {
							auto* base = RE::TESForm::LookupByID<RE::TESBoundObject>(l.id);
							if (!base) continue;
							if (auto ref = pl->PlaceObjectAtMe(base, false)) {
								ref->SetPosition(at + l.off);
								lamps.push_back(ref->CreateRefHandle());
							}
						}
						logger::info("character menu: lit ({} lights)", lamps.size());
					} else if (!a_event->opening && cal && cal->gameHour && hourWas >= 0) {
						cal->gameHour->value = hourWas;
						hourWas = -1;
					}
				}
				if (a_event->menuName == RE::RaceSexMenu::MENU_NAME) Intro::OnRaceMenu(a_event->opening);
				if (a_event->menuName == RE::RaceSexMenu::MENU_NAME && !a_event->opening) {
					// a character just made in a new game: black from here until the film (no glimpse of the road first)
					auto* pl = RE::PlayerCharacter::GetSingleton();
					auto* cal = RE::Calendar::GetSingleton();
					const float days = cal && cal->gameDaysPassed ? cal->gameDaysPassed->value : 99.0f;
					if (pl && (Intro::FreshGame() || (pl->GetLevel() <= 1 && days < 2.0f))) {
						if (Intro::NewGameThisSession()) {
							Hud::AfterCharacterMade();  // (already in Riverwood: just a moment of black)
						} else {
							Hud::IntroVeil(6.0f, true);  // (a cap: the move to Riverwood ends it sooner)
							logger::info("intro: character made: black until the move");
						}
					}
				}
				if (a_event->menuName == RE::LoadingMenu::MENU_NAME && a_event->opening) {
					Save::ForgetSnapshot();  // whatever comes next may be another game
					Shops::BeforeLoad();     // (the crash on every in-game load: our hand-made map markers off first)
					Hud::ClearMessages();    // (the review: the last game's messages never replay in the next)
				}
				if (a_event->menuName == RE::LoadingMenu::MENU_NAME && !a_event->opening && dataLoaded) {
					// After a new game, a save from the main menu, or a save loaded in game.
					Save::OnWorldReady();
					static int loads = 0;
					if (loads++ > 0) {
						Watchdog::WorldLoaded();  // (into the world - not the first, which is the main menu's own at start)
					}
				}
				return RE::BSEventNotifyControl::kContinue;
			}
			bool dataLoaded{ false };
		};

		class LoadWatch : public RE::BSTEventSink<RE::TESLoadGameEvent>
		{
		public:
			static LoadWatch* Get()
			{
				static LoadWatch s;
				return &s;
			}
			RE::BSEventNotifyControl ProcessEvent(const RE::TESLoadGameEvent*, RE::BSTEventSource<RE::TESLoadGameEvent>*) override
			{
				Audio::StopAll();
				Save::ForgetSnapshot();
				Director::Reset();
				Gun::Reset();
				Shops::Reset();
				Movement::Reset();
				return RE::BSEventNotifyControl::kContinue;
			}
		};

		bool SummonStruckLast(RE::Actor* a_z);
		bool PlayerStruckLast(RE::Actor* a_z);
		int  Touched(RE::Actor* a_z, float a_secs);
		class DeathWatch : public RE::BSTEventSink<RE::TESDeathEvent>
		{
		public:
			static DeathWatch* Get()
			{
				static DeathWatch s;
				return &s;
			}
			RE::BSEventNotifyControl ProcessEvent(const RE::TESDeathEvent* a_event, RE::BSTEventSource<RE::TESDeathEvent>*) override
			{
				// the first word of a death (dying), not the last (dead): a body crumbles a second after it falls, often
				// before Skyrim would call it fully dead, and the kill must still count. Once per body.
				if (!a_event || !a_event->actorDying) {
					return RE::BSEventNotifyControl::kContinue;
				}
				{
					static std::unordered_map<RE::FormID, std::chrono::steady_clock::time_point> seen;
					const auto now = std::chrono::steady_clock::now();
					std::erase_if(seen, [&](const auto& e) { return now - e.second > std::chrono::seconds(3); });  // (a short window: a reused FormID's death must count)
					const auto id = a_event->actorDying->GetFormID();
					if (seen.contains(id)) {
						return RE::BSEventNotifyControl::kContinue;
					}
					seen[id] = now;
				}
				if (auto* dying = a_event->actorDying->As<RE::Actor>(); dying && OurEnemy(dying)) g_ourDiedAt = NowMs();
				auto* dying = a_event->actorDying->As<RE::Actor>();
				auto* player = RE::PlayerCharacter::GetSingleton();
				if (dying && dying == player) {  // who or what killed you (a new character's first minutes are watched closely)
					auto*       k = a_event->actorKiller.get();
					const auto  p = player->GetPosition();
					auto*       cell = player->GetParentCell();
					logger::info("death: the player died (killer {:08X} {}, at {:.0f},{:.0f},{:.0f} in {}, level {}, hp max {:.0f})", k ? k->GetFormID() : 0, k ? k->GetName() : "none",
						p.x, p.y, p.z, cell ? cell->GetFormEditorID() : "?", player->GetLevel(), player->AsActorValueOwner()->GetPermanentActorValue(RE::ActorValue::kHealth));
				}
				if (dying && dying != player && Classes::IsOwnSummon(dying)) {
					Perks::OnSummonDied(dying);  // (Bone Burst Brew)
				}
				if (dying) {
					Director::OnDying(dying);
				}
				if (dying && dying != player && Director::IsFoe(dying)) {  // (the classes overhaul) a kill by you or your summons trains what you hold
					auto* killer = a_event->actorKiller.get() ? a_event->actorKiller->As<RE::Actor>() : nullptr;
					// (a killing blow of ours lands a task pass late: should Skyrim take the body first, with no killer, it was
					// still yours when you struck it last)
					const bool mine = killer == player || (!killer && PlayerStruckLast(dying));
					bool summon = killer && killer != player && ((killer->IsCommandedActor() && killer->GetCommandingActor().get() == player) || Classes::IsOwnSummon(killer));
					// (Noah: "the Pact of the Host isn't progressing when my summons kill") a death Skyrim gives no killer, or
					// gives you, while one of your summons struck it last (and you didn't since): your summon's kill
					if (!summon && (!killer || killer == player) && SummonStruckLast(dying)) summon = true;
					static int told = 0;
					if (summon && told < 6) ++told, logger::info("classes: a summon's kill ({}, killer {})", dying->GetName(), killer ? killer->GetName() : "none");
					if (mine || summon) Classes::OnKill(summon, dying, killer);
					if (mine || summon) Puzzles::OnKill(dying);   // (Riverwood's soul chests)
					Tablet::OnDeath(dying, mine);   // (Nov 27: the Chaurus Fang's acid, the Bound's shadowfire, the Soulrender's souls, FUS RO DAH's count)
				}
				if (!dying || !Director::IsRoundUndead(dying)) {
					return RE::BSEventNotifyControl::kContinue;
				}
				Audio::Voice(dying, Audio::VoiceEvent::kDeath);
				Audio::Flesh(dying, true);
				{
					auto* killer = a_event->actorKiller.get() ? a_event->actorKiller->As<RE::Actor>() : nullptr;
					const bool friendKill = killer && killer != player && Net::InLobby() && Party::IsFriend(killer);
					bool       summonKill = killer && killer != player && ((killer->IsCommandedActor() && killer->GetCommandingActor().get() == player) || Classes::IsOwnSummon(killer) || Echo::IsAlly(killer));
					bool       playerKill = killer == player;
					bool       late = false;
					if (!playerKill && !summonKill && !friendKill) {
						// (Noah: "I wasn't getting Cursed Essence from every kill") no killer, or one not ours: whoever of
						// us struck it in the last 6 seconds made the kill (dawn's crumbling and the dead's own quarrels,
						// untouched, still pay nothing)
						const int t = Touched(dying, 6.0f);
						playerKill = t == 1, summonKill = t == 2, late = t != 0;
					}
					static int told = 0;
					if (late && told < 12) ++told, logger::info("essence: {} died to {} - paid as {} kill", dying->GetName(), killer ? killer->GetName() : "nobody", playerKill ? "your" : "a summon's");
					if (friendKill) {
						// a party member's kill counts for everyone (each player gets the points: nobody goes without)
						Points::Add(static_cast<int>(std::lround(gen::kPoints_kill * Director::KillEssenceScale())));
						return RE::BSEventNotifyControl::kContinue;
					}
					if (summonKill) {
						// (the audit: since a summon's kill became the summon's, it paid nothing) your summons' and allies' kills pay
						Points::Add(static_cast<int>(std::lround(gen::kPoints_kill * Director::KillEssenceScale() * Perks::KillEssenceMult(dying))));
						Hud::Essence(dying->GetPosition() + RE::NiPoint3{ 0, 0, dying->GetHeight() + 18.0f });   // (Nov 29: over its head)
						return RE::BSEventNotifyControl::kContinue;
					}
					if (!playerKill) {
						return RE::BSEventNotifyControl::kContinue;  // dawn, followers, guards: no points
					}
				}
				const auto [gun, head] = Gun::RecentHit(dying->GetFormID());
				Points::Add(static_cast<int>(std::lround((gun ? (head ? gen::kPoints_headshot_kill : gen::kPoints_kill) : gen::kPoints_melee_kill) * Director::KillEssenceScale() * Perks::KillEssenceMult(dying))));
				Hud::Essence(dying->GetPosition() + RE::NiPoint3{ 0, 0, dying->GetHeight() + 18.0f });   // (Nov 29: over its head)
				Stats::OnKill(dying, gun, head, !gun, false, dying->GetPosition().GetDistance(player->GetPosition()));
				return RE::BSEventNotifyControl::kContinue;
			}
		};

		class InputWatch : public RE::BSTEventSink<RE::InputEvent*>
		{
		public:
			static InputWatch* Get()
			{
				static InputWatch s;
				return &s;
			}
			RE::BSEventNotifyControl ProcessEvent(RE::InputEvent* const* a_event, RE::BSTEventSource<RE::InputEvent*>*) override
			{
				if (!a_event) {
					return RE::BSEventNotifyControl::kContinue;
				}
				for (auto* e = *a_event; e; e = e->next) {
					if (e->GetEventType() == RE::INPUT_EVENT_TYPE::kMouseMove) {
						if (auto* mm = static_cast<RE::MouseMoveEvent*>(e)) {
							Hud::OnMouseMove(static_cast<float>(mm->mouseInputX), static_cast<float>(mm->mouseInputY));
							RaceTidy::Mouse(static_cast<float>(mm->mouseInputX), static_cast<float>(mm->mouseInputY));
							InputSwitch::OnMouseMove(mm->mouseInputX, mm->mouseInputY);
						}
					}
					if (e->GetEventType() == RE::INPUT_EVENT_TYPE::kThumbstick) {
						Movement::OnStick(static_cast<RE::ThumbstickEvent*>(e));
						if (auto* ts = static_cast<RE::ThumbstickEvent*>(e); ts && ts->IsLeft()) Hud::OnLeftStick(ts->xValue, ts->yValue);
						if (auto* ts = static_cast<RE::ThumbstickEvent*>(e); ts && std::abs(ts->xValue) + std::abs(ts->yValue) > 0.35f) Hud::NotePad();
					}
					if (auto* b = e->AsButtonEvent()) {
						if ((b->GetDevice() == RE::INPUT_DEVICE::kKeyboard || b->GetDevice() == RE::INPUT_DEVICE::kMouse) && b->IsDown()) InputSwitch::OnKeyboardOrMouse(false, static_cast<int>(b->GetIDCode()), b->GetDevice() == RE::INPUT_DEVICE::kMouse);
						// (Noah, Nov 28: with the PS5 controller connected "nothing responds at all" on the laptop's keyboard) the first
						// keys in play written down with what could have stood in their way, to find where they are lost
						if (b->GetDevice() == RE::INPUT_DEVICE::kKeyboard && b->IsDown()) {
							static int told = 0;
							auto* ui = RE::UI::GetSingleton();
							auto* cm = RE::ControlMap::GetSingleton();
							auto* pc = RE::PlayerControls::GetSingleton();
							if (ui && !ui->IsMenuOpen(RE::MainMenu::MENU_NAME) && told < 40) {
								++told;
								logger::info("keys: {:02X} '{}' - paused {} movement on {} looking on {} menus {} kbm {} move ({:.2f},{:.2f})", b->GetIDCode(), b->QUserEvent().c_str() ? b->QUserEvent().c_str() : "",
									ui->GameIsPaused(), cm && cm->IsMovementControlsEnabled(), cm && cm->IsLookingControlsEnabled(), ui->menuStack.size(), InputSwitch::KeyboardMouse(),
									pc ? pc->data.moveInputVec.x : 0.0f, pc ? pc->data.moveInputVec.y : 0.0f);
							}
						}
						if (b->GetDevice() == RE::INPUT_DEVICE::kMouse && b->GetIDCode() == 0 && b->IsDown()) {
							Hud::OnClick();
						}
						Hud::OnMenuButton(b);
						Director::ScoutKey(b);
						if (Director::RestButton(b)) {  // the rest screen has the keys while it is up
							continue;
						}
						if (Intro::SetupButton(b)) {  // a new character's setup has the keys while it is up
							continue;
						}
						if (Classes::OnButton(b)) {  // the class picker has the keys while it is up
							continue;
						}
						if (!Intro::OnButton(b) && !Party::OnButton(b)) {  // (down or dead: your hands are still)
							if (Echo::OnButton(b) || Shops::OnButton(b) || Loot::OnButton(b)) {
								continue;
							}
							Movement::OnButton(b);
							Gun::OnButton(b);
						}
					}
				}
				return RE::BSEventNotifyControl::kContinue;
			}
		};

		class ActivateWatch : public RE::BSTEventSink<RE::TESActivateEvent>
		{
		public:
			static ActivateWatch* Get()
			{
				static ActivateWatch s;
				return &s;
			}
			RE::BSEventNotifyControl ProcessEvent(const RE::TESActivateEvent* a_event, RE::BSTEventSource<RE::TESActivateEvent>*) override
			{
				if (a_event && a_event->actionRef.get() == RE::PlayerCharacter::GetSingleton() && a_event->objectActivated) {
					if (auto* base = a_event->objectActivated->GetBaseObject()) {
						logger::info("activate: {} ({:08X})", base->GetName(), base->GetFormID());
					}
					if (!Echo::OnActivate(a_event->objectActivated.get())) {
						Shops::OnActivate(a_event->objectActivated.get());
					}
				}
				return RE::BSEventNotifyControl::kContinue;
			}
		};

		// one hit a quarter second on each body (a spell's several effects and its hit all land at once)
		// (the audit: one window per body swallowed your blows while your summons bit it) one window per attacker and body
		bool Limit(RE::Actor* a_actor, RE::Actor* a_by = nullptr, std::uint32_t a_salt = 0)
		{
			static std::unordered_map<std::uint64_t, std::chrono::steady_clock::time_point> last;
			const auto now = std::chrono::steady_clock::now();
			if (last.size() > 512) std::erase_if(last, [&](const auto& e) { return now - e.second > 2s; });
			const std::uint64_t key = (static_cast<std::uint64_t>((a_by ? a_by->GetFormID() : 0x14) ^ (a_salt << 24)) << 32) | a_actor->GetFormID();
			auto&      t = last[key];
			if (now - t <= 250ms) {
				return false;
			}
			t = now;
			return true;
		}

		// (Noah: "I wasn't getting Cursed Essence from every kill - it was random") every blow on the dead, yours or your
		// summons', with its time: a kill Skyrim credits to nobody (a blow's death taken by the engine before ours lands, a
		// Bloater's burst, a fire left burning) or to someone not ours still pays whoever struck it last
		std::unordered_map<RE::FormID, std::pair<int, std::chrono::steady_clock::time_point>> g_touch;
		void Touch(RE::Actor* a_z, int a_who)
		{
			if (!a_z || a_who <= 0) return;
			const auto now = std::chrono::steady_clock::now();
			if (g_touch.size() > 600) std::erase_if(g_touch, [&](const auto& e) { return now - e.second.second > std::chrono::seconds(15); });
			g_touch[a_z->GetFormID()] = { a_who, now };
		}
		int Touched(RE::Actor* a_z, float a_secs)
		{
			auto it = a_z ? g_touch.find(a_z->GetFormID()) : g_touch.end();
			if (it == g_touch.end()) return 0;
			return std::chrono::steady_clock::now() - it->second.second < std::chrono::duration<float>(a_secs) ? it->second.first : 0;
		}
		// who struck each of the dead last: one of your summons, or you (the Pact of the Host's kills)
		std::unordered_map<RE::FormID, std::pair<bool, std::chrono::steady_clock::time_point>> g_struckBy;
		void NoteStruck(RE::Actor* a_z, bool a_bySummon)
		{
			if (!a_z) return;
			if (g_struckBy.size() > 400) g_struckBy.clear();
			g_struckBy[a_z->GetFormID()] = { a_bySummon, std::chrono::steady_clock::now() };
			Touch(a_z, a_bySummon ? 2 : 1);
		}
		bool SummonStruckLast(RE::Actor* a_z)
		{
			auto it = a_z ? g_struckBy.find(a_z->GetFormID()) : g_struckBy.end();
			return it != g_struckBy.end() && it->second.first && std::chrono::steady_clock::now() - it->second.second < std::chrono::seconds(3);
		}
		bool PlayerStruckLast(RE::Actor* a_z)
		{
			auto it = a_z ? g_struckBy.find(a_z->GetFormID()) : g_struckBy.end();
			return it != g_struckBy.end() && !it->second.first && std::chrono::steady_clock::now() - it->second.second < std::chrono::seconds(3);
		}
		void HurtUndead(RE::Actor* a_actor, float a_damage, RE::Actor* a_by = nullptr, int a_fec = -1)
		{
			// (Noah: "the class quests aren't progressing - summon kills don't count") the blow's own maker is the killer: a
			// summon's kill is the summon's (it was always counted as yours, and so never as a summon's)
			auto* player = a_by ? a_by : RE::PlayerCharacter::GetSingleton();
			auto* av = a_actor->AsActorValueOwner();
			if (auto* pc = RE::PlayerCharacter::GetSingleton(); player == pc) Touch(a_actor, 1);
			else if (player && ((player->IsCommandedActor() && player->GetCommandingActor().get() == pc) || Classes::IsOwnSummon(player) || Echo::IsAlly(player))) Touch(a_actor, 2);
			if (Undead::IsDancing(a_actor)) a_damage *= 1.5f;  // (the Dance Of Death: half again as hard)
			a_damage *= Director::TakenMult(a_actor) * Kit::ArmorAscendMult() * Echo::SetDamageMult() * Perks::TakenMult(a_actor) * Tablet::TakenMult(a_actor) * Classes::AlchTakenMult(a_actor);  // (Catalyst Philter) (the Saltrice Sickle's salt)  // (a brute dazed or berserk; your armor's Ascends; the First Dragonborn's Regalia)
			av->DamageActorValue(RE::ActorValue::kHealth, a_damage);
			if (av->GetActorValue(RE::ActorValue::kHealth) <= 0) {
				// (the stability audit: a kill from inside the hit event - one per magic effect, mid-apply - can tear down the
				// effect list the engine is walking) the killing blow lands on the next task pass, with its maker
				if (player == RE::PlayerCharacter::GetSingleton()) NoteStruck(a_actor, false);
				Tasks::Add([h = a_actor->GetHandle(), k = player ? player->GetHandle() : RE::ActorHandle{}, a_damage, a_fec] {
					auto a = h.get();
					if (!a || a->IsDead() || a->IsDeleted() || a->IsDisabled()) return;
					auto by = k.get();
					if (const int fe = a_fec >= 0 ? a_fec : Gun::ElemNear(a.get()); fe >= 0) Gun::FireDeath(a.get(), fe);   // (Noah: the Shadowflame's dead burn to char - FEC's fire death; any other blow, the element that just burst on it)
					a->KillImpl(by ? by.get() : nullptr, a_damage, true, false);
				});
			}
		}

		// (Noah: "better feedback when I hit enemies") your blade, your bow and your spells mark a hit on one of the dead as
		// the wands do: the cross at the crosshair (red and larger on a kill) and its tick (a kill's own sound)
		void MarkHit(RE::Actor* a_z)
		{
			if (!a_z || !Picks::kHitMarks) return;   // (Noah's workshop pick: the hit marker off)
			static auto last = std::chrono::steady_clock::time_point{};
			const auto  now = std::chrono::steady_clock::now();
			const bool  kill = a_z->IsDead() || a_z->AsActorValueOwner()->GetActorValue(RE::ActorValue::kHealth) <= 0;
			if (!kill && now - last < std::chrono::milliseconds(90)) return;
			last = now;
			Forms::Play(kill ? gen::Sound::headshot : gen::Sound::hitmarker);
			std::scoped_lock l(Hud::Lock());
			Hud::Edit().hitTime = kill ? 0.3f : 0.2f;
			Hud::Edit().hitKill = kill;
			Hud::Edit().hitHead = false;
		}

		// A Coffer spell reached an actor (its hit, or one of its effects taking hold - some, like Paralyze or Magicka
		// Void, never hit). Noah: every spell from the shrine hurts every enemy. The night's undead lose a share of
		// their round health (rarer spells more, a reforge adds its step, each Twin Strike Ale half again - their own
		// magnitudes don't reach the dead); any other enemy is hurt by the spell's own effects, and a spell with none
		// that take health (paralysis, a drain of magicka...) takes a part of its health instead.
		// (Noah: the Splitting Draught) a bolt spell of the altar's flies in pairs: a second copy at another of the foes in
		// front of you, and while the pair is in the air each lands at half its damage (no second foe: one, at full)
		std::chrono::steady_clock::time_point g_splitUntil{};
		bool                                   g_splitting = false;
		void SplitCast(RE::SpellItem* a_spell)
		{
			auto* p = RE::PlayerCharacter::GetSingleton();
			if (!p || !a_spell || g_splitting || true /* (Noah: "remove splitting draught from the perks. I think it's too strong") */) return;
			if (a_spell->GetCastingType() != RE::MagicSystem::CastingType::kFireAndForget || a_spell->GetDelivery() != RE::MagicSystem::Delivery::kAimed) return;
			auto* cam = RE::PlayerCamera::GetSingleton();
			if (!cam || !cam->cameraRoot) return;
			const auto& w = cam->cameraRoot->world;
			const RE::NiPoint3 eye = w.translate, fwd{ w.rotate.entry[0][1], w.rotate.entry[1][1], w.rotate.entry[2][1] };
			RE::Actor* best = nullptr;
			float      bestAng = 0.0f;
			int        seen = 0;
			for (auto& h : RE::ProcessLists::GetSingleton()->highActorHandles) {
				auto a = h.get();
				if (!a || a->IsDead() || a.get() == p || !Director::IsFoe(a.get())) continue;
				RE::NiPoint3 d = a->GetPosition() + RE::NiPoint3{ 0, 0, 80 } - eye;
				const float len = d.Length();
				if (len < 100.0f || len > 2200.0f) continue;
				const float c = (d.x * fwd.x + d.y * fwd.y + d.z * fwd.z) / len;
				if (c < 0.92f) continue;  // (within about 23 degrees of where you look)
				++seen;
				if (c > 0.995f) continue;  // (the one in the crosshair takes the first)
				if (c > bestAng) bestAng = c, best = a.get();
			}
			if (!best) return;
			auto* mc = p->GetMagicCaster(RE::MagicSystem::CastingSource::kInstant);
			if (!mc) return;
			g_splitting = true;
			mc->CastSpellImmediate(a_spell, false, best, 1.0f, false, 0.0f, p);
			g_splitting = false;
			g_splitUntil = std::chrono::steady_clock::now() + std::chrono::milliseconds(1500);
			(void)seen;
		}
		// (the altar's Cloaks) a cloak strikes through a spell of its own (the cloak effect's associated spell): its blows
		// are its cloak's, a stream's share at a time
		int CloakOf(const RE::TESForm* a_src)
		{
			static std::unordered_map<RE::FormID, int> map;
			static bool built = false;
			if (!built) {
				built = true;
				for (int i = 0; i < static_cast<int>(coffer::kSpells.size()); ++i) {
					auto* sp = Arcana::Spell(i);
					if (!sp) continue;
					for (auto* e : sp->effects) {
						auto* m = e ? e->baseEffect : nullptr;
						if (m && m->GetArchetype() == RE::EffectSetting::Archetype::kCloak && m->data.associatedForm) map[m->data.associatedForm->GetFormID()] = i;
					}
				}
				logger::info("arcana: {} cloak spells known", map.size());
			}
			if (!a_src) return -1;
			auto it = map.find(a_src->GetFormID());
			return it == map.end() ? -1 : it->second;
		}
		// (the class audit: the spell riding the Spellsword's blade took the blade's own quarter-second window, so one of the
		// two never landed) a foe the blade just struck: the spell it carries has its own window
		std::unordered_map<RE::FormID, std::chrono::steady_clock::time_point> g_rider;
		void CofferHit(RE::Actor* a_actor, int a_index, bool a_cloak = false)
		{
			auto* player = RE::PlayerCharacter::GetSingleton();
			if (!a_actor || !player || a_actor == player || a_actor->IsDead()) {
				return;
			}
			// (Noah, 2026-11-25: "I want the class spells and flasks done too. using skyrim spells and effects as the base") each
			// class spell's own impact over the spell's own: one of Skyrim's effects chosen for it (fxmap w\spell_<name>_spell_hit),
			// no more than one a third of a second on any one of the dead (a stream lands many times a second)
			if (!a_cloak) {
				static std::unordered_map<std::uint64_t, std::chrono::steady_clock::time_point> last;
				const auto now = std::chrono::steady_clock::now();
				auto& t = last[(static_cast<std::uint64_t>(a_actor->GetFormID()) << 8) | static_cast<std::uint64_t>(a_index & 0xFF)];
				if (now - t > std::chrono::milliseconds(330)) {
					t = now;
					if (last.size() > 512) last.clear();
					std::string slug = "spell_";
					for (const char c : Arcana::Name(a_index)) slug += std::isalnum(static_cast<unsigned char>(c)) ? static_cast<char>(std::tolower(static_cast<unsigned char>(c))) : '_';
					Gun::FxScope fxs(slug);
					Gun::QueueFx("CurseOfAlduin\\fx\\spell_hit.nif", a_actor->GetPosition() + RE::NiPoint3{ 0, 0, 70.0f }, 1.0f, 0.0f, 0.7f, false);
				}
			}
			// (Noah: the one upgrade curve) its rung and its Ascends are its upgrades
			const int   ups = Arcana::Ups(a_index);  // (the altar rework: its tier on the one curve)
			// (Dec 6, one damage scale: "light 2" on the night its tier opens) a cast takes half of one of the dead then, falling behind gently
			const float grow = Classes::TierPace(ups) * (0.6f / gen::kShareSpell) * (0.7f + 0.3f * Arcana::Power());
			// (Noah's plan, Destruction) dual-casting one element: the same spell in both hands hits a third harder
			const auto  hands = Arcana::Hands();
			const float twin = (Classes::Get() == 1 && hands[0] == a_index && hands[1] == a_index ? 1.35f : 1.0f) * (std::chrono::steady_clock::now() < g_splitUntil ? 0.5f : 1.0f);
			const auto riderIt = g_rider.find(a_actor->GetFormID());
			const bool rider = riderIt != g_rider.end() && std::chrono::steady_clock::now() - riderIt->second < std::chrono::milliseconds(600);
			if (Director::IsRoundUndead(a_actor)) {
				if (rider ? Limit(a_actor, nullptr, 0x5) : Limit(a_actor)) {
					// (the balance pass) a concentration spell lands four times a second: each touch takes a third of a
					// cast's share, so a stream and a bolt kill about as fast for the magicka
					const float stream = (Arcana::Concentration(a_index) || a_cloak) ? 0.25f : 1.0f;  // (the balance pass 2: storms and streams a little gentler)
					HurtUndead(a_actor, Director::RoundHealth() * gen::kShareSpell * grow * twin * stream);
				}
				return;
			}
			if (Arcana::Damages(a_index) || !Director::IsFoe(a_actor) || !Limit(a_actor)) {
				return;
			}
			const float max = a_actor->AsActorValueOwner()->GetPermanentActorValue(RE::ActorValue::kHealth);
			HurtUndead(a_actor, std::max(8.0f, max * std::min(0.6f, 0.07f * grow * twin)));  // (Skyrim's own foes: a share of their health, on the same curve)
		}

		class HitWatch : public RE::BSTEventSink<RE::TESHitEvent>
		{
		public:
			static HitWatch* Get()
			{
				static HitWatch s;
				return &s;
			}
			RE::BSEventNotifyControl ProcessEvent(const RE::TESHitEvent* a_event, RE::BSTEventSource<RE::TESHitEvent>*) override
			{
				auto* player = RE::PlayerCharacter::GetSingleton();
				static const RE::FormID fangId = RE::TESDataHandler::GetSingleton()->LookupFormID(gen::kFangWeap, gen::kPlugin);
				const bool fangHit = a_event && player && a_event->cause.get() == player && fangId && a_event->source == fangId;
				if (fangHit && a_event->target) {
					if (auto* t = a_event->target->As<RE::Actor>(); t && t != player && Director::IsFoe(t)) {
						Gun::FangHit(t, a_event->flags.any(RE::TESHitEvent::Flag::kPowerAttack) || Gun::PlayerPowerAttack());
					}
				}
				if (a_event && player && a_event->cause.get() == player && a_event->target && a_event->target.get() != player) {
					const auto at = a_event->target->GetPosition() + RE::NiPoint3{ 0, 0, 60.0f };
					// (his Sounds tab) the Dragon Slayer biting a dragon (it hits them twice as hard)
					static const RE::FormID slayer = RE::TESDataHandler::GetSingleton()->LookupFormID(gen::kSlayerWeap, gen::kPlugin);
					if (slayer && a_event->source == slayer) {
						if (auto* t = a_event->target->As<RE::Actor>(); t && t->HasKeywordString("ActorTypeDragon")) Audio::Mine(gen::Sound::sx_slayer_dragon_hit, at, 0.9f);
					}
					Picks::SpellSound(a_event->source, true, &at);   // (his Sounds tab: the class spells landing)
					if (auto* t = a_event->target->As<RE::Actor>()) {   // (Noah, Dec 1-2: limbs - the blow's own way)
						Limbs::OnHit(t, RE::TESForm::LookupByID(a_event->source), a_event->flags.any(RE::TESHitEvent::Flag::kPowerAttack) || Gun::PlayerPowerAttack(),
							a_event->projectile != 0, player->GetPosition());
					}
				}
				// (Noah, Dec 5: the knockdowns) a blow on you from one of the night's dead: who, with what, how
				if (a_event && player && a_event->target.get() == player && a_event->cause && a_event->cause.get() != player) {
					auto* src = a_event->source ? RE::TESForm::LookupByID(a_event->source) : nullptr;
					auto* proj = a_event->projectile ? RE::TESForm::LookupByID(a_event->projectile) : nullptr;
					std::string ench;
					if (auto* w = src ? src->As<RE::TESObjectWEAP>() : nullptr; w && w->formEnchanting) ench = " enchanted " + FormLabel(w->formEnchanting);
					g_lastHitOnYou = { fmt::format("{} with {}{}{}{}", a_event->cause->GetName(), FormLabel(src), ench, proj ? " projectile " + FormLabel(proj) : std::string(),
						a_event->flags.any(RE::TESHitEvent::Flag::kPowerAttack) ? " (power attack)" : ""), std::chrono::steady_clock::now() };
					if (static int said = 0; said++ < 40) logger::info("hit you: {}", g_lastHitOnYou.what);
				}
				// (Tiny Terrors) a shrunk one falls to a single blow of yours, your summons' or your party's
				if (a_event && a_event->target && a_event->cause) {
					if (auto* t = a_event->target->As<RE::Actor>(); t && t != player) {
						if (auto* by = a_event->cause->As<RE::Actor>()) Director::TinyStruck(t, by);
					}
				}
				// (Noah: "my summons start to kill me if I am damaging them") your blow on your own summon: it doesn't hold it
				// against you (just after the hit, when the fight it picked would begin)
				if (a_event && player && a_event->cause.get() == player && a_event->target) {
					if (auto* sm = a_event->target->As<RE::Actor>(); sm && sm != player && ((sm->IsCommandedActor() && sm->GetCommandingActor().get() == player) || Classes::IsOwnSummon(sm))) {
						// (Noah: no damage from their owner) a blade or an arrow of yours: what it took is given straight back
						if (auto it = g_summonHp.find(sm->GetFormID()); it != g_summonHp.end()) {
							auto* av = sm->AsActorValueOwner();
							if (const float now = av->GetActorValue(RE::ActorValue::kHealth); now < it->second && !sm->IsDead()) av->RestoreActorValue(RE::ActorValue::kHealth, it->second - now);
						}
						Tasks::Add([h = sm->GetHandle()] {
							auto* pc = RE::PlayerCharacter::GetSingleton();
							if (auto a = h.get(); a && pc && !a->IsDead()) {
								if (auto t = a->GetActorRuntimeData().currentCombatTarget.get(); t && Director::PlayerSide(t.get(), pc)) a->StopCombat();
							}
						});
					}
				}
				// (struck by one of ours: the armour and block skills don't rise from it either)
				if (a_event && player && a_event->target.get() == player) {
					if (auto c = a_event->cause; c) if (auto* ca = c->As<RE::Actor>(); ca && OurEnemy(ca)) g_ourFoeAt = NowMs();
				}
				if (a_event && player && a_event->cause.get() == player && a_event->target && a_event->target.get() != player) {
					if (auto* t = a_event->target->As<RE::Actor>(); t && OurEnemy(t)) g_ourFoeAt = NowMs();
					if (auto* t = a_event->target->As<RE::Actor>(); t && Classes::IsRiftblade(a_event->source)) Classes::RiftHit(t);
					if (auto* t = a_event->target->As<RE::Actor>(); t && a_event->source) Kit::OnPlayerHit(t, RE::TESForm::LookupByID(a_event->source));  // (the Spellsword set's magicka)
					if (auto* t = a_event->target->As<RE::Actor>()) Classes::NoteHit(t, a_event->source, a_event->flags.any(RE::TESHitEvent::Flag::kPowerAttack) || Gun::PlayerPowerAttack());
					if (a_event->source && !a_event->projectile) Tablet::OnHit(a_event->source);  // (a donated weapon's use)
					const bool heavyHit = a_event->flags.any(RE::TESHitEvent::Flag::kPowerAttack) || Gun::PlayerPowerAttack();
					if (auto* t = a_event->target->As<RE::Actor>(); t && a_event->source) Tablet::OnStrike(t, a_event->source, heavyHit, a_event->projectile != 0);   // (its power)
					if (auto* t = a_event->target->As<RE::Actor>(); t && a_event->source) Gun::PriestHit(t, a_event->source, heavyHit);  // (the Dragon Priests' weapons)
					auto* src = a_event->source ? RE::TESForm::LookupByID(a_event->source) : nullptr;
					if (auto* t = a_event->target->As<RE::Actor>()) Eggs::OnPlayerHit(t, src);   // (the wonders' secrets: who struck what, how)
					if (auto* t = a_event->target->As<RE::Actor>(); t && !a_event->projectile && Director::IsFoe(t)) Picks::OnMeleeHit(t, src, heavyHit);   // (his hit feel)
					// (Noah, Nov 27: "when hitting enemies with the frostmourn rapier they twitch or teleport for a split second in reaction to
					// my hits ... for all weapons") a probe: where the one struck stands a moment after the blow - a jump says what moved it
					if (auto* t = a_event->target->As<RE::Actor>(); t && Director::IsFoe(t)) {
						const RE::NiPoint3 at0 = t->GetPosition();
						Tasks::Later(0.12f, [h = t->GetHandle(), at0, heavyHit] {
							auto a = h.get();
							if (!a) return;
							const RE::NiPoint3 d = a->GetPosition() - at0;
							const float moved = std::hypot(d.x, d.y);
							if (moved > 45.0f) {
								static int said = 0;
								if (said++ < 40) logger::info("hit probe: {} moved {:.0f} in 0.12 s after your {} (ragdoll {}, staggered {}, dead {})", a->GetName(), moved, heavyHit ? "heavy" : "blow",
									a->IsInRagdollState(), a->AsActorState()->IsStaggered(), a->IsDead());
							}
						});
					}
					const bool spellHit = src && src->As<RE::MagicItem>();  // (the charge's own lightning never sets off another charge)
					if (auto* t = a_event->target->As<RE::Actor>(); t && !spellHit && Director::IsFoe(t)) {
						Gun::StormHit(t);  // (a blade, a fist or Skyrim's own bow: the Stormblast charge goes off too)
					}
					// (Noah: "nothing I try lets me imbue my sword with a spell") the Spellsword's blade carries the spell in
					// the other hand by itself - no storing, no keys: each blade hit on one of the dead also strikes it with
					// that spell (a moment apart, for free). The Spellsword mod's own "contains one spell" slot is not used.
					if (auto* t = a_event->target->As<RE::Actor>(); t && !spellHit && !t->IsDead() && Director::IsFoe(t) && src && src->As<RE::TESObjectWEAP>() &&
						Classes::Get() == 3) {  // (3: the Spellsword - src/CofferSpells.h)
						static auto last = std::chrono::steady_clock::time_point{};
						const auto  now = std::chrono::steady_clock::now();
						if (now - last > std::chrono::milliseconds(350)) {
							// (the Spellsword review: a shell or cloak in hand was cast at the foe) only the altar's Spellsword spells ride
							// the blade - the one in a hand, or the last held with a two-handed blade
							auto*          bw = src->As<RE::TESObjectWEAP>();
							const int      bi = bw && (bw->IsTwoHandedSword() || bw->IsTwoHandedAxe()) ? -1 : Classes::BladeSpell();  // (a two-handed wonder casts its own)
							RE::SpellItem* sp = bi >= 0 ? Arcana::Spell(bi) : nullptr;
							if (sp && sp->GetSpellType() == RE::MagicSystem::SpellType::kSpell) {
								last = now;
								if (g_rider.size() > 256) g_rider.clear();
								g_rider[t->GetFormID()] = now;
								if (!Classes::ArcaneBladeHit(t, sp)) Forms::CastOnce(player, sp, t, Perks::BladeSpellMult(), player);  // (Spellbinder's Draught: harder)
								// (Noah: "remove twin resonance from the spellsword class") only the one spell rides the blade
								static int told = 0;
								if (told++ < 5) logger::info("spellsword: the blade struck with {}", sp->GetName());
							}
						}
					}
				}
				if (a_event && player && a_event->cause.get() == player && a_event->target.get() == player) {
					Perks::SelfHit();  // (your own spells never hurt you)
				}
				// Skyrim weapons and spells keep up with the rounds: each hit takes a share of a zombie's round health.
				if (a_event && a_event->cause.get() == player && a_event->target) {
					auto* z = a_event->target->As<RE::Actor>();
					auto* src = RE::TESForm::LookupByID(a_event->source);
					if (z && Director::IsRoundUndead(z)) Touch(z, 1);
					if (z && Director::IsRoundUndead(z)) {  // Trial of Steel: was it a blade, an axe, a mace or a fist?
						auto*      w = src ? src->As<RE::TESObjectWEAP>() : nullptr;
						const bool melee = !a_event->projectile && (src ? (w && !w->IsBow() && !w->IsCrossbow() && !w->IsStaff()) : true);
						Curse::NoteHit(z->GetFormID(), melee);
					}
					if (const int ci = Arcana::IndexOf(src); z && ci >= 0) {
						CofferHit(z, ci);  // the Coffer's spells: every one of them hurts every enemy
						if (Director::IsRoundUndead(z)) MarkHit(z);
					} else if (const int cl = CloakOf(src); z && cl >= 0) {
						CofferHit(z, cl, true);
						if (Director::IsRoundUndead(z)) MarkHit(z);
					} else if (z && !z->IsDead() && Director::IsRoundUndead(z)) {
						bool ourSpell = false;
						for (int i = 0; i < static_cast<int>(gen::kSpells.size()); ++i) {
							if (auto* m = Forms::Spell(i); m && src == m) {
								ourSpell = true;
							}
						}
						if (src && !ourSpell && !(fangId && src->GetFormID() == fangId) && Limit(z, nullptr, src->Is(RE::FormType::Spell) ? 0x6u : 0u)) {  // (a spell its own window beside the blade's)  // (the Fang's blows are FangHit's alone)
							float share = gen::kShareSpell;
							if (auto* w = src->As<RE::TESObjectWEAP>()) {
								share = Classes::BladeShare(w);  // (Noah: the one upgrade curve) an altar spell-weapon by its steel
								// (Dec 6, the balance pass: "Light 2, heavy 1") a class weapon's heavy blow lands twice a light one
								if (Kit::TierOfWeapon(w) >= 0 && (a_event->flags.any(RE::TESHitEvent::Flag::kPowerAttack) || Gun::PlayerPowerAttack())) share *= 2.0f;
							} else if (Tablet::IsTabletSpell(src)) {
								share = Tablet::Share();  // (a donated staff's or the Codex's cast)
							} else if (src->Is(RE::FormType::Spell)) {
								if (auto* sp = src->As<RE::SpellItem>(); sp && sp->GetCastingType() == RE::MagicSystem::CastingType::kConcentration) share *= 0.25f;  // (a stream or a wall lands many times a second - as CofferHit)
							}
							NoteStruck(z, false);
							const auto* bw = src->As<RE::TESObjectWEAP>();
							// (Noah, Dec 6: "every hit lands" - a reaction on every hit) a heavy blow of any blade staggers the one struck
							// (Skyrim's own stagger; a light blow keeps the dead's own flinch - no stun-lock)
							if (bw && !bw->IsBow() && !bw->IsCrossbow() && !bw->IsStaff() && (a_event->flags.any(RE::TESHitEvent::Flag::kPowerAttack) || Gun::PlayerPowerAttack())) {
								Gun::Knock(z, 0.45f);
							}
							HurtUndead(z, Director::RoundHealth() * share * (0.7f + 0.3f * Arcana::Power()), nullptr, bw && Classes::SwordClass(bw) == 2 ? 0 : -1);  // (the night's power curve; the Shadowflame Whip's dead die by fire)
							Undead::OnHit(z);
							MarkHit(z);
						}
					}
				}
				// the wonders' summons (Echo::Allies) keep up with the rounds too: a share of a zombie's round health a blow
				if (a_event && a_event->cause && a_event->target) {
					auto* ally = a_event->cause->As<RE::Actor>();
					auto* z = a_event->target->As<RE::Actor>();
					auto* pl = RE::PlayerCharacter::GetSingleton();
					const bool mySummon = ally && pl && ally != pl && ((ally->IsCommandedActor() && ally->GetCommandingActor().get() == pl) || Classes::IsOwnSummon(ally));  // (Noah's plan: the Summoner's summons scale with the night's round)
					if (ally && z && !z->IsDead() && (Echo::IsAlly(ally) || mySummon) && Director::IsRoundUndead(z) && Limit(z, ally)) {
						// (the balance pass) your summons hit by the highest rung of the summon spells you carry (0.3x of a
						// blade at the first rung, up to 0.51x at the Legendary), a third again with Bonebinder's Brew
						float tierMult = 0.9f;
						if (mySummon) {
							// (the classes' growth) its own family's rung and Ascends - the best you carry if it isn't the altar's
							int best = 1, asc = 0;
							if (const int fam = Classes::SummonFamily(ally); fam >= 0) {
								best = Arcana::RungOf(fam), asc = Arcana::Level(fam);
								for (int i : Arcana::Carried()) if (Arcana::ClassOf(i) == 0 && Arcana::LadderName(i) == Arcana::LadderName(fam)) best = std::max(best, Arcana::RungOf(i)), asc = std::max(asc, Arcana::Level(i));
							} else if (Classes::IsRiftSummon(ally)) {
								best = 1, asc = Kit::RiftTier();  // (the Riftblade's atronachs: its tiers)
							} else {
								for (int i : Arcana::Carried()) if (Arcana::ClassOf(i) == 0) best = std::max(best, Arcana::RungOf(i)), asc = std::max(asc, Arcana::Level(i));
							}
							tierMult = 0.55f * UpgradeMult(std::max(0, best - 1) + std::max(0, asc)) * Perks::SummonMightMult();  // (Noah: the one upgrade curve - rungs past the first and Ascends)  // (the Brew: its own half again, as it says)
						}
						// (Noah: "summons are too strong") a summon lands its share at most once every 0.7 s, however fast it bites
						// or how many bolts it throws, and that share is a third of a blade's at the first rung
						static std::unordered_map<RE::FormID, std::chrono::steady_clock::time_point> beat;
						auto&      b = beat[ally->GetFormID()];
						const auto now = std::chrono::steady_clock::now();
						if (beat.size() > 300) beat.clear();
						if (!mySummon || now - b >= std::chrono::milliseconds(550)) {  // (Noah: "my summons should deal more damage": 0.55x a blade, every 0.55 s)
							b = now;
							if (mySummon) NoteStruck(z, true);
							HurtUndead(z, Director::RoundHealth() * gen::kShareMelee * tierMult * (0.7f + 0.3f * Arcana::Power()), ally);
						}
					}
				}
				// (Noah: "my summons have way too much health") the night's dead hurt your summons for real: each blow a share
				// of the summon's own health (a brute's, an elite's or a boss's twice that), by the difficulty's damage
				if (a_event && a_event->cause && a_event->target) {
					auto* z = a_event->cause->As<RE::Actor>();
					auto* sm = a_event->target->As<RE::Actor>();
					auto* pl = RE::PlayerCharacter::GetSingleton();
					if (z && sm && pl && sm != pl && !sm->IsDead() && Director::IsRoundUndead(z) && Director::PlayerSide(sm, pl) &&
						((sm->IsCommandedActor() && sm->GetCommandingActor().get() == pl) || Classes::IsOwnSummon(sm)) && Limit(sm)) {
						const int   row = Director::EnemyRow(z);
						const bool  big = Director::IsBoss(z) || Director::IsElite(z) || (row >= 0 && gen::kEnemies[row].kind == 1);
						auto*       sav = sm->AsActorValueOwner();
						// (the Summoner review: every summon fell in a dozen blows whatever its rung) a higher pact takes its blows better
						int best = 1;
						for (int i : Arcana::Carried()) if (Arcana::ClassOf(i) == 0) best = std::max(best, Arcana::RungOf(i));
						const float hurt = sav->GetPermanentActorValue(RE::ActorValue::kHealth) * 0.08f / (1.0f + 0.35f * static_cast<float>(best - 1)) * (big ? 2.0f : 1.0f) * Settings::UndeadDamageMult() *
						                   (Kit::ArmourTier(0) >= 1 && Classes::Get() == 0 ? 0.8f : 1.0f);  // (the Arcane Conjurer's robes, Tier I: your summons take a fifth less)
						sav->DamageActorValue(RE::ActorValue::kHealth, hurt);
						if (sav->GetActorValue(RE::ActorValue::kHealth) <= 0 && !sm->IsDead()) {
							Tasks::Add([h = sm->GetHandle(), k = z->GetHandle(), hurt] {
								auto a = h.get();
								if (!a || a->IsDead() || a->IsDeleted()) return;
								auto by = k.get();
								a->KillImpl(by ? by.get() : nullptr, hurt, true, false);
							});
						}
					}
				}
				if (a_event && a_event->target.get() == RE::PlayerCharacter::GetSingleton() && a_event->cause) {
					if (auto* z = a_event->cause->As<RE::Actor>(); z && z != RE::PlayerCharacter::GetSingleton() && Director::IsFoe(z)) {
						const bool ours = Director::IsRoundUndead(z);
						static int saidOurs = 0, saidOther = 0;
						if ((ours ? saidOurs++ : saidOther++) < 15) logger::info("hurt: hit by {} (ours {}, foe {})", z->GetName(), ours, Director::IsFoe(z));
					}
					if (auto* z = a_event->cause->As<RE::Actor>(); z && Director::IsRoundUndead(z)) {
						// (Noah: "I hear the contact sound, then the damage 2 seconds later") Skyrim's own blow IS the contact:
						// its damage lands with it, never held
						Perks::OnZombieHit(z);
					}
				}
				return RE::BSEventNotifyControl::kContinue;
			}
		};

		// The player's shout spells: one of the cities' Thu'ums was spoken (its word count is the spell)
		class CastWatch : public RE::BSTEventSink<RE::TESSpellCastEvent>
		{
		public:
			static CastWatch* Get()
			{
				static CastWatch s;
				return &s;
			}
			RE::BSEventNotifyControl ProcessEvent(const RE::TESSpellCastEvent* a_event, RE::BSTEventSource<RE::TESSpellCastEvent>*) override
			{
				if (a_event && a_event->object && a_event->object.get() == RE::PlayerCharacter::GetSingleton()) {
					int level = 0;
					// (the Volatiles) the night hears you: a shout most of all, any spell a little
					{
						auto* sp = RE::TESForm::LookupByID<RE::SpellItem>(a_event->spell);
						const bool shout = sp && sp->GetSpellType() == RE::MagicSystem::SpellType::kVoicePower;
						Director::Noise(shout ? 35.0f : 5.0f);
						Picks::SpellSound(a_event->spell, false, nullptr);   // (his Sounds tab: the class spells' casts)
					}
					Compass::OnCast(a_event->spell);
					Classes::NoteCast(a_event->spell);
					Tablet::OnCast(a_event->spell);  // (a donated staff's or the Codex's use)
					Eggs::OnSpellCast(a_event->spell);  // (the wonders' secrets hear its element: never claims it)
					if (Tester::OnCast(a_event->spell)) {
						// (the Tester's Kit: its menus)
					} else if (Classes::OnCast(a_event->spell)) {
						// (the Tome of the Six Fires)
					} else if (Director::TinyTerrors(a_event->spell)) {
						Audio::Ui(gen::Sound::sx_tiny_terrors);   // (his Sounds tab)
					} else if (Movement::OnSpellCast(a_event->spell)) {
						// (Bond II's Updraft)
					} else if (const int sh = Gun::ShoutOfSpell(a_event->spell, level); sh >= 0) {
						Gun::Shout(sh, level);
					} else if (Arcana::IndexOf(RE::TESForm::LookupByID(a_event->spell)) >= 0) {
						Perks::OnDestructionCast(RE::TESForm::LookupByID<RE::SpellItem>(a_event->spell));  // (Overflow Tea)
						SplitCast(RE::TESForm::LookupByID<RE::SpellItem>(a_event->spell));
					}
				}
				return RE::BSEventNotifyControl::kContinue;
			}
		};

		class EffectWatch : public RE::BSTEventSink<RE::TESMagicEffectApplyEvent>
		{
		public:
			static EffectWatch* Get()
			{
				static EffectWatch s;
				return &s;
			}
			RE::BSEventNotifyControl ProcessEvent(const RE::TESMagicEffectApplyEvent* a_event, RE::BSTEventSource<RE::TESMagicEffectApplyEvent>*) override
			{
				if (a_event && a_event->target.get() == RE::PlayerCharacter::GetSingleton()) {
					// (Noah, Dec 5: the knockdowns and the wind blasts) a spell effect on you from someone else: whose, which
					if (auto* c = a_event->caster.get(); c && c != RE::PlayerCharacter::GetSingleton()) {
						auto* mgef = RE::TESForm::LookupByID<RE::EffectSetting>(a_event->magicEffect);
						g_lastEffectOnYou = { fmt::format("{} cast {} (archetype {})", c->GetName(), FormLabel(mgef), mgef ? static_cast<int>(mgef->GetArchetype()) : -1), std::chrono::steady_clock::now() };
						if (static int said = 0; said++ < 40) logger::info("effect on you: {}", g_lastEffectOnYou.what);
					}
					Perks::OnEffect(a_event->magicEffect);
				} else if (a_event && a_event->caster.get() == RE::PlayerCharacter::GetSingleton() && a_event->target) {
					if (const int ci = Arcana::IndexOfEffect(a_event->magicEffect); ci >= 0) {
						// (the audit: a kill inside the engine's own effect-apply can dispel the list it is walking) the hit
						// lands just after, on the main thread's task queue
						if (auto* t = a_event->target->As<RE::Actor>()) {
							Tasks::Add([h = t->GetHandle(), ci] { if (auto a = h.get(); a && !a->IsDeleted()) CofferHit(a.get(), ci); });
						}
					}
				}
				return RE::BSEventNotifyControl::kContinue;
			}
		};

		// The nights are a little darker (Noah: 'make night time a little bit darker'): every weather's night light -
		// ambient, moon light, the directional ambient, fog, sky and horizon - turned down once at start-up. Day,
		// dusk and dawn are untouched; whatever weather mod is installed is darkened the same way.
		// (Noah: "use Load Screen Compendium for all the loading screens - random") with its plugin on, every other loading
		// screen (Skyrim's, the DLCs', other mods', our own) gets a condition that is never true, so the engine picks
		// at random among the Compendium's alone
		void OnlyCompendiumScreens()
		{
			auto* dh = RE::TESDataHandler::GetSingleton();
			if (!dh || !dh->LookupModByName("LoadScreenCompendium.esp")) return;
			int off = 0, on = 0;
			for (auto* ls : dh->GetFormArray<RE::TESLoadScreen>()) {
				if (!ls) continue;
				auto* f = ls->GetFile(0);
				if (f && std::string_view(f->GetFilename()) == "LoadScreenCompendium.esp" &&
					std::find(std::begin(gen::kLoadScreensUsed), std::end(gen::kLoadScreensUsed), ls->GetLocalFormID()) != std::end(gen::kLoadScreensUsed)) {
					++on;   // (Noah, Nov 26: only the ones that fit the Curse - the workshop's Loading screens tab)
					continue;
				}
				auto* never = new RE::TESConditionItem();
				never->data.functionData.function = RE::FUNCTION_DATA::FunctionID::kGetRandomPercent;
				never->data.functionData.params[0] = nullptr, never->data.functionData.params[1] = nullptr;
				never->data.comparisonValue.f = -1.0f;
				never->data.flags.opCode = RE::CONDITION_ITEM_DATA::OpCode::kLessThan;
				never->data.flags.isOR = false;
				never->data.object = RE::CONDITIONITEMOBJECT::kSelf;
				never->next = ls->conditions.head;
				ls->conditions.head = never;
				++off;
			}
			logger::info("world: loading screens - {} from the Compendium, {} others set aside", on, off);
		}
		// (Noah: "Are you able to remove taunting from the night enemies?") Skyrim's combat and stagger taunts - the dead
		// flinging their arms and calling you on instead of coming - each given a condition: not one of the night's
		void NoUndeadTaunts()
		{
			auto* dh = RE::TESDataHandler::GetSingleton();
			auto* fac = dh ? dh->LookupForm<RE::TESFaction>(gen::kUndeadFaction, gen::kPlugin) : nullptr;
			if (!fac) return;
			static constexpr std::uint32_t kTaunts[] = { 0x0BE3C8, 0x0BE3C9, 0x0BE3CA, 0x0BE3CB, 0x0BE3CC, 0x0BE3CD, 0x0BE3CE, 0x0BE3CF,
				0x0BE3D1, 0x0BE3D2, 0x0BE3D3, 0x0BE3D4, 0x0BE3D5, 0x0BE3D6, 0x0BE3D7, 0x0BE3D8, 0x0D5F1A, 0x050CE9, 0x0A82AE, 0x0A82AF };
			int n = 0;
			auto gate = [&](RE::TESIdleForm* idle) {
				auto* c = new RE::TESConditionItem();
				c->data.functionData.function = RE::FUNCTION_DATA::FunctionID::kGetInFaction;
				c->data.functionData.params[0] = fac, c->data.functionData.params[1] = nullptr;
				c->data.comparisonValue.f = 0.0f;
				c->data.flags.opCode = RE::CONDITION_ITEM_DATA::OpCode::kEqualTo;
				c->data.flags.isOR = false;
				c->data.object = RE::CONDITIONITEMOBJECT::kSelf;
				c->next = idle->conditions.head;
				idle->conditions.head = c;
				++n;
			};
			for (auto id : kTaunts) if (auto* idle = dh->LookupForm<RE::TESIdleForm>(id, "Skyrim.esm")) gate(idle);
			// (and any mod's idle whose animation event names a taunt)
			for (auto* idle : dh->GetFormArray<RE::TESIdleForm>()) {
				if (!idle || idle->GetFormID() >> 24 == 0) continue;
				std::string ev(idle->animEventName.c_str() ? idle->animEventName.c_str() : "");
				std::transform(ev.begin(), ev.end(), ev.begin(), [](unsigned char ch) { return static_cast<char>(std::tolower(ch)); });
				if (ev.find("taunt") != std::string::npos) gate(idle);
			}
			logger::info("world: {} taunts kept from the night's dead", n);
		}
		void DarkenNights()
		{
			auto  scale = [](RE::Color& c, float f) { c.red = static_cast<std::uint8_t>(c.red * f), c.green = static_cast<std::uint8_t>(c.green * f), c.blue = static_cast<std::uint8_t>(c.blue * f); };
			// (Noah: "make nighttime a little brighter - it's really hard to see even at 1.5 brightness") the night's light
			// raised and given a cool moonlit floor, so the dark still reads as night but the ground and the dead show
			auto  lift = [](RE::Color& c, float f, int floorR, int floorG, int floorB) {
				c.red = static_cast<std::uint8_t>(std::clamp(static_cast<int>(c.red * f) + floorR, 0, 255));
				c.green = static_cast<std::uint8_t>(std::clamp(static_cast<int>(c.green * f) + floorG, 0, 255));
				c.blue = static_cast<std::uint8_t>(std::clamp(static_cast<int>(c.blue * f) + floorB, 0, 255));
			};
			using CT = RE::TESWeather::ColorTypes;
			constexpr auto N = RE::TESWeather::ColorTimes::kNight;
			int n = 0;
			for (auto* w : RE::TESDataHandler::GetSingleton()->GetFormArray<RE::TESWeather>()) {
				if (!w) {
					continue;
				}
				for (auto t : { CT::kAmbient, CT::kEffectLighting, CT::kCloudLODAmbient }) {
					lift(w->colorData[t][N], 1.45f, 16, 20, 30);
				}
				for (auto t : { CT::kSunlight, CT::kCloudLODDiffuse, CT::kSkyStatics }) {
					lift(w->colorData[t][N], 1.35f, 10, 12, 18);
				}
				for (auto t : { CT::kFogNear, CT::kFogFar, CT::kSkyLower, CT::kHorizon }) {
					lift(w->colorData[t][N], 1.15f, 4, 5, 8);
				}
				auto& d = w->directionalAmbientLightingColors[N].directional;
				for (auto* c : { &d.x.max, &d.x.min, &d.y.max, &d.y.min, &d.z.max, &d.z.min }) {
					lift(*c, 1.45f, 14, 18, 26);
				}
				// and the day a little dimmer too (it was glaring with the graphics mods)
				for (auto tm : { RE::TESWeather::ColorTimes::kDay, RE::TESWeather::ColorTimes::kSunrise, RE::TESWeather::ColorTimes::kSunset }) {
					const float f = tm == RE::TESWeather::ColorTimes::kDay ? 0.82f : 0.9f;
					for (auto t : { CT::kAmbient, CT::kSunlight, CT::kEffectLighting, CT::kCloudLODAmbient, CT::kCloudLODDiffuse }) {
						scale(w->colorData[t][tm], f);
					}
					auto& dd = w->directionalAmbientLightingColors[tm].directional;
					for (auto* c : { &dd.x.max, &dd.x.min, &dd.y.max, &dd.y.min, &dd.z.max, &dd.z.min }) {
						scale(*c, f);
					}
				}
				++n;
			}
			logger::info("world: nights brightened, days dimmed, in {} weathers", n);
		}

		// (Noah: full movement while drawing any bow) the bow's movement types (Skyrim slows you while it is drawn) move at
		// the default type's speeds - every bow, the player's and everyone's
		void FreeBowMovement()
		{
			auto* dh = RE::TESDataHandler::GetSingleton();
			if (!dh) {
				return;
			}
			const RE::BGSMovementType* def = RE::TESForm::LookupByID<RE::BGSMovementType>(0x03580D);  // Skyrim.esm NPC_Default
			for (auto* mt : dh->GetFormArray<RE::BGSMovementType>()) {
				if (mt && mt->movementTypeData.typeName.c_str()) {
					const std::string_view n(mt->movementTypeData.typeName.c_str());
					if (!def && (n == "NPC_Default_MT" || n == "NPC_Default" || n == "Default" || n == "NPCDefault")) {
						def = mt;
					}
				}
			}
			if (!def) {  // (Noah: the default's name differs here) a bow held but not drawn moves at full pace: drawing matches it
				for (auto* mt : dh->GetFormArray<RE::BGSMovementType>()) {
					if (mt && mt->movementTypeData.typeName.c_str() && std::string_view(mt->movementTypeData.typeName.c_str()) == "NPCBow") {
						def = mt;
					}
				}
			}
			for (auto* mt : dh->GetFormArray<RE::BGSMovementType>()) {
				if (!mt || !mt->movementTypeData.typeName.c_str()) {
					continue;
				}
				const std::string_view n(mt->movementTypeData.typeName.c_str());
				if (def && mt != def && n.find("Bow") != std::string_view::npos && n.find("Horse") == std::string_view::npos && n.find("Sneak") == std::string_view::npos) {
					auto& sp = mt->movementTypeData.defaultData.speeds;
					const float was = sp[RE::Movement::SPEED_DIRECTIONS::kForward][RE::Movement::MaxSpeeds::kRun];
					for (int d = 0; d < RE::Movement::SPEED_DIRECTIONS::kRotations; ++d) {
						for (int m = 0; m < RE::Movement::MaxSpeeds::kTotal; ++m) {
							sp[d][m] = std::max(sp[d][m], def->movementTypeData.defaultData.speeds[d][m]);
						}
					}
					logger::info("bows: {} no longer slows you (run {:.0f} -> {:.0f})", n, was, sp[RE::Movement::SPEED_DIRECTIONS::kForward][RE::Movement::MaxSpeeds::kRun]);
				}
			}
			if (!def) {
				logger::warn("bows: no default movement type found - drawing a bow still slows you");
			}
		}

		// (Noah: "the spells I was using went invisible when I switched from one spell to the other") Skyrim drops a
		// hand's magic art now and then when a spell is swapped in: a moment after any spell goes into your hand it is put
		// in again (the same spell, the same hand), which brings its art back. (Its own re-equip is not answered.)
		class EquipWatch : public RE::BSTEventSink<RE::TESEquipEvent>
		{
		public:
			static EquipWatch* Get()
			{
				static EquipWatch w;
				return &w;
			}
			static inline std::atomic_bool s_mine{ false };
			RE::BSEventNotifyControl ProcessEvent(const RE::TESEquipEvent* a_event, RE::BSTEventSource<RE::TESEquipEvent>*) override
			{
				// (Noah: "if i unequip my cloths i can see my naked body through my inventory background and for a few seconds after
				// exiting the inventory my character is naked until it puts the underwear on") the moment the body's armour comes off -
				// in the inventory too - the underwear goes on, the very next frame
				// (Phase 2: and off the moment one goes on - ours is in its own slot)
				if (a_event && a_event->actor && a_event->actor->IsPlayerRef() && a_event->equipped && !s_mine.load()) {
					// (his Sounds tab) an item you equip yourself, in the inventory or favourites - not the mod's own changes
					if (auto* ui = RE::UI::GetSingleton(); ui && (ui->IsMenuOpen(RE::InventoryMenu::MENU_NAME) || ui->IsMenuOpen(RE::FavoritesMenu::MENU_NAME)))
						Tasks::Add([] { Audio::Ui(gen::Sound::sx_ui_equip, 0.6f); });
				}
				if (a_event && a_event->actor && a_event->actor->IsPlayerRef()) {
					if (auto* ar = RE::TESForm::LookupByID<RE::TESObjectARMO>(a_event->baseObject); ar && ar != Classes::Underwear() && ar->HasPartOf(RE::BGSBipedObjectForm::BipedObjectSlot::kBody)) {
						SKSE::GetTaskInterface()->AddTask([] { Classes::DressUnder(); });
					}
				}
				if (a_event && a_event->equipped && a_event->actor && a_event->actor->IsPlayerRef()) {
					// (Dec 4, the play-test: Stormtalons in the right hand, the left left empty - a claw isn't always typed hand-to-hand)
					// every weapon equipped asks; PairClaw itself only acts for a Tablet weapon that has a left-hand twin
					if (auto* w = RE::TESForm::LookupByID<RE::TESObjectWEAP>(a_event->baseObject); w) {
						const RE::FormID wid = w->GetFormID();
						Tasks::Later(0.25f, [wid] { Tablet::PairClaw(wid); });
					}
				}
				if (!a_event || !a_event->equipped || s_mine.load() || !a_event->actor || !a_event->actor->IsPlayerRef()) {
					return RE::BSEventNotifyControl::kContinue;
				}
				auto* sp = RE::TESForm::LookupByID<RE::SpellItem>(a_event->baseObject);
				if (!sp || sp->GetSpellType() != RE::MagicSystem::SpellType::kSpell) {
					return RE::BSEventNotifyControl::kContinue;
				}
				const RE::FormID id = sp->GetFormID();
				Tasks::Later(0.3f, [id] {
						auto* pl = RE::PlayerCharacter::GetSingleton();
						auto* sp = RE::TESForm::LookupByID<RE::SpellItem>(id);
						auto* em = RE::ActorEquipManager::GetSingleton();
						if (!pl || !sp || !em || pl->IsDead()) return;
						for (bool left : { false, true }) {
							if (pl->GetEquippedObject(left) != sp) continue;
							auto* slot = RE::TESForm::LookupByID<RE::BGSEquipSlot>(left ? 0x013F43 : 0x013F42);
							s_mine = true;
							em->EquipSpell(pl, sp, slot);
							s_mine = false;
						}
				});
				return RE::BSEventNotifyControl::kContinue;
			}
		};

		void OnDataLoaded()
		{
			Picks::OnDataLoaded();   // (Noah's workshop picks: Skyrim's weapon sounds at 20%)
			WeaponFx::SpellModels();   // (Nov 29: every spell its own model in the Magic menu)
			// (Noah, Nov 28: "only the very difficult to replace or larger mods stay a requirement everything else is optional") which
			// of the mods the Curse can use are here, and what is missing without each - for the log, so a test shows at once
			if (auto* dh = RE::TESDataHandler::GetSingleton()) {
				static constexpr std::pair<const char*, const char*> kMods[] = {
					{ "mihailzombies.esp", "REQUIRED - the night's zombies (our plugin's master)" },
					{ "Skyrim Immersive Creatures Special Edition.esp", "its creatures sit out of the night" },
					{ "mihailhighfantasypack.esp", "its monsters sit out of the night" },
					{ "DiverseDragonsCollectionSE.esp", "the dragon nights' named dragons sit out" },
					{ "Apocalypse - Magic of Skyrim.esp", "its spells are left out of the altar and the kits" },
					{ "MysticismMagic.esp", "its spells are left out of the altar" },
					{ "Spellsword.esp", "the Spellsword's own spells and blades from it are left out" },
					{ "Paragliding.esp", "no dragon glider" },
					{ "NewArmoury.esp", "our class weapons swing as Skyrim's own; the Tablet's claws and pike unseen" },
					{ "Fulcimentum - More Staves and Wands of Skyrim.esp", "the Soulcaller's staff falls back" },
					{ "Light Greatswords.esp", "the class swords at the hip can't be made" },
					{ "Thunderchild - Epic Shout Package.esp", "the cities' shouts are our own" },
					{ "TKDodge.esp", "our own roll (its rolls only if picked)" },
					{ "LoadScreenCompendium.esp", "the loading screens' paintings are Skyrim's" },
					{ "SkyrimTogether.esp", "no co-op" },
					{ "SkyUI_SE.esp", "no Mod Configuration menu (our Esc > Settings has everything)" },
					{ "RaceMenu.esp", "Skyrim's own character creator" },
				};
				int missing = 0;
				for (const auto& [plugin, without] : kMods) {
					const bool here = dh->LookupModByName(plugin) != nullptr;
					if (!here) ++missing;
					logger::info("mods: {} {}{}", plugin, here ? "here" : "MISSING - ", here ? "" : without);
				}
				logger::info("mods: {} of {} the Curse can use are missing (none of them stops it but the first)", missing, std::size(kMods));
			}
			Gun::PreloadFx();        // (Big nights: every effect model in memory before the first night)
			// (the class-coloured Black Mage robes are gone - each class wears its lookbook set as its mod made it - so ArmorForge::Build no longer runs)
			ArmorForge::BuildHipBlades();
			Tablet::AdoptLooks();
			// (Noah: "the projectile started breaking instantly after casting but it wasnt hitting anything") the night's dead
			// lying about (their ragdolls: Skyrim's DeadBip layer) stopped every bolt, arrow and spell short - shots now pass
			// through bodies, as they always should have in a horde
			if (auto* cf = RE::bhkCollisionFilter::GetSingleton()) {
				const auto dead = static_cast<std::uint32_t>(RE::COL_LAYER::kDeadBip);
				for (const auto l : { RE::COL_LAYER::kProjectile, RE::COL_LAYER::kSpell, RE::COL_LAYER::kConeProjectile }) {
					const auto i = static_cast<std::uint32_t>(l);
					cf->layerBitfields[i] &= ~(1ull << dead);
					cf->layerBitfields[dead] &= ~(1ull << i);
				}
				logger::info("events: shots pass through the dead's bodies now");
			}
			Classes::NameSetPieces();
			// (Noah: "a random sword on his hip ... It said I had the quarterstaff equipped") the class weapons wear their
			// Base look from the start - before any is given or equipped (their tiers' looks follow on a load)
			for (int c = 0; c < 4; ++c) if (auto* w = Classes::ClassWeapon(c)) Classes::AdoptTierLook(w, 0);
			Classes::MutagenLook();
			Classes::JavelinLook();
			Classes::WandReady();
			Director::QuietWind();
			Classes::SlayerLook();
			Director::ShoutLooks();
			FreeBowMovement();
			Undead::InstallHooks();
			Hud::InstallInputGate();
			InputSwitch::Install();
			// (Noah: "the hoarfrost casting animation is very bright, hard to see when casting") Mysticism's Hoarfrost
			// wears Skyrim's own Frostbite in the hands (its art and its light), not its blinding own
			if (auto* dh = RE::TESDataHandler::GetSingleton()) {
				auto* frost = RE::TESForm::LookupByID<RE::SpellItem>(0x0002B96C);  // Frostbite
				RE::BGSArtObject* art = nullptr;
				RE::TESObjectLIGH* light = nullptr;
				if (frost) {
					for (auto* e : frost->effects) {
						if (e && e->baseEffect) { art = e->baseEffect->data.castingArt, light = e->baseEffect->data.light; break; }
					}
				}
				if (auto* hf = dh->LookupForm<RE::SpellItem>(0x445FFD, "MysticismMagic.esp"); hf && frost) {
					int n = 0;
					for (auto* e : hf->effects) {
						if (!e || !e->baseEffect) continue;
						e->baseEffect->data.castingArt = art, e->baseEffect->data.light = light, ++n;
					}
					logger::info("spells: Hoarfrost's hands dimmed to Frostbite's ({} effects)", n);
				}
			}
			// (Noah: "the light is working so can you make everything darker at night so the light is more helpful?") every
			// weather's night is dimmed: the moonlight, the ambient and its six directions, the effect lighting and the fog
			// to 40%, the sky itself to 65% (still a sky, not a black ceiling). Lights - the lantern, torches, fires, the
			// altar's glow - aren't touched, so they carry further against the dark. Dawn and dusk are left as they were
			{
				constexpr float kLit = 0.40f, kSky = 0.65f;
				using CT = RE::TESWeather::ColorTypes::ColorType;
				constexpr auto kN = RE::TESWeather::ColorTimes::kNight;
				auto dim = [](RE::Color& c, float f) {
					c.red = static_cast<std::uint8_t>(c.red * f), c.green = static_cast<std::uint8_t>(c.green * f), c.blue = static_cast<std::uint8_t>(c.blue * f);
				};
				int n = 0;
				auto* data = RE::TESDataHandler::GetSingleton();
				if (data) for (auto* w : data->GetFormArray<RE::TESWeather>()) {
					if (!w) continue;
					for (auto t : { CT::kAmbient, CT::kSunlight, CT::kEffectLighting, CT::kFogNear, CT::kFogFar, CT::kSkyStatics, CT::kCloudLODDiffuse, CT::kCloudLODAmbient }) dim(w->colorData[t][kN], kLit);
					for (auto t : { CT::kSkyUpper, CT::kSkyLower, CT::kHorizon }) dim(w->colorData[t][kN], kSky);
					auto& d = w->directionalAmbientLightingColors[kN].directional;
					for (auto* mm : { &d.x, &d.y, &d.z }) dim(mm->max, kLit), dim(mm->min, kLit);
					++n;
				}
				logger::info("night: {} weathers' nights darkened", n);
			}
			// (Noah: "the volume of all magic sound effects turned down for players and enemies") Skyrim's magic sound
			// category (AudioCategoryMAG: every spell's cast, flight and impact, whoever casts it) at 55% of its own level
			if (auto* mag = RE::TESForm::LookupByID<RE::BGSSoundCategory>(0x0001A0BD)) {
				// (set, never multiplied again: at every load it was taken down another 45% - in a long session it reached nothing)
				mag->SetStaticVolumeMultiplier(0.55f);
				logger::info("audio: magic sounds at {:.2f}", mag->GetStaticVolumeMultiplier());
			}
			// Skyrim's own floating quest markers give way to ours (src/Hud.cpp: drawn in the game's style)
			if (auto* prefs = RE::INIPrefSettingCollection::GetSingleton()) {
				if (auto* st = prefs->GetSetting("bShowFloatingQuestMarkers:GamePlay")) {
					st->data.b = Hud::kEdgeHud;  // (Edge UI: Skyrim's own markers; they were off for ours)
					logger::info("quests: Skyrim's floating quest markers {}", Hud::kEdgeHud ? "on (Edge UI)" : "off (ours instead)");
				}
			}
			// (no blood splattered over the screen when you are hit - the red edges of the HUD say it: wiped each frame in
			// Movement::Tick, never switched off - with bBloodSplatterEnabled off the game never builds its splatter node, and
			// opening the map, which hides that node, crashed the game)
			DarkenNights();
			// (Noah: "Can you remove the flinch screen effect when I get hit?") Skyrim's own get-hit image-space flash (GetHit,
			// and its older GetHitOLD) given no time to play
			for (const RE::FormID id : { 0x00000162u, 0x000639A8u }) {
				if (auto* m = RE::TESForm::LookupByID<RE::TESImageSpaceModifier>(id)) {
					m->data.duration = 0.0f;
					logger::info("hit: Skyrim's get-hit screen flash {:08X} switched off", id);
				}
			}
			OnlyCompendiumScreens();
			NoUndeadTaunts();
			// (Noah: "Obtain the Spellsword Manual" still in the journal) the Spellsword mod's start quest never starts on a
			// new game at all (stopping it once it ran didn't hold) - the class gives the Spellsword's kit
			if (auto* q = RE::TESDataHandler::GetSingleton()->LookupForm<RE::TESQuest>(0x009A24, "Spellsword.esp")) {
				q->data.flags.reset(RE::QuestFlag::kStartsEnabled);
				logger::info("quests: the Spellsword mod's manual quest no longer starts with a new game");
			}
			logger::info("data loaded");
			if (!Forms::Resolve()) {
				logger::error("a form the mashup needs is missing; rounds stay off");
			}
			Audio::InstallSteps();
			Fantasy::Inject();
			Arcana::Load();
			Fantasy::HushAltarEchoes();
			Fantasy::TameSpellSounds();
			Director::HeadlongCombat();
			Settings::ApplyMods();
			if (auto* ini = RE::INIPrefSettingCollection::GetSingleton()) {  // (and no tutorials at all)
				if (auto* t = ini->GetSetting("bShowTutorials:Interface")) {
					t->data.b = false;
				}
			}
			REL::Relocation<std::uintptr_t> vtbl{ RE::VTABLE_PlayerCharacter[0] };
			PlayerUpdate::func = vtbl.write_vfunc(0xAD, PlayerUpdate::thunk);
			{
				REL::Relocation<std::uintptr_t> moon{ RE::VTABLE_Moon[0] };
				MoonUpdate::func = moon.write_vfunc(0x3, MoonUpdate::thunk);
			}
			PlayerKill::func = vtbl.write_vfunc(0x10E, PlayerKill::thunk);
			Picks::Install();
			PlayerUseSkill::func = vtbl.write_vfunc(0xF7, PlayerUseSkill::thunk);
			PlayerSelfHarm::func = vtbl.write_vfunc(0x104, PlayerSelfHarm::thunk);
			{
				REL::Relocation<std::uintptr_t> ex{ RE::VTABLE_Explosion[0] };
				SmallExplosions::func = ex.write_vfunc(0xA3, SmallExplosions::thunk);
			}
			logger::info("hooked PlayerCharacter::Update");
			{
				REL::Relocation<std::uintptr_t> ch{ RE::VTABLE_Character[0] };
				SummonHarm::func = ch.write_vfunc(0x104, SummonHarm::thunk);
				SummonKill::func = ch.write_vfunc(0x10E, SummonKill::thunk);
				logger::info("hooked Character::HandleHealthDamage / Kill: your summons never take your blows");
			}
			REL::Relocation<std::uintptr_t> hud{ RE::VTABLE_HUDMenu[0] };
			NoticeFilter::func = hud.write_vfunc(0x4, NoticeFilter::thunk);
			if (const auto v = MagicTargetVtbl(RE::VTABLE_Character)) {
				HookHarm(0, v);
			} else {
				logger::warn("no Character MagicTarget vtable found: reading it off a live actor instead");
			}
			if (const auto v = MagicTargetVtbl(RE::VTABLE_PlayerCharacter)) {
				HookHarm(1, v);
			} else {
				logger::warn("no PlayerCharacter MagicTarget vtable found: reading it off you instead");
			}

			auto* events = RE::ScriptEventSourceHolder::GetSingleton();
			events->AddEventSink<RE::TESDeathEvent>(DeathWatch::Get());
			events->AddEventSink<RE::TESLoadGameEvent>(LoadWatch::Get());
			events->AddEventSink<RE::TESActivateEvent>(ActivateWatch::Get());
			events->AddEventSink<RE::TESMagicEffectApplyEvent>(EffectWatch::Get());
			events->AddEventSink<RE::TESSpellCastEvent>(CastWatch::Get());
			events->AddEventSink<RE::TESHitEvent>(HitWatch::Get());
			events->AddEventSink<RE::TESEquipEvent>(EquipWatch::Get());
			Intro::Install();
			RE::BSInputDeviceManager::GetSingleton()->AddEventSink(InputWatch::Get());
			Hud::Install();
			logger::info("all hooks installed");
		}
	}

	namespace
	{
		// (Noah: every save crashed as it loaded) a save can hold a reference's extra data twice over (an ExtraGlobal the
		// reference already got from its plugin): the game's loader adds a new one, the list refuses it and hands back
		// nothing, and the loader writes through that nothing. Refused, the one already there is handed back instead -
		// the loader fills that in, and the spare is freed.
		struct LoadExtraAdd
		{
			static RE::BSExtraData* thunk(RE::ExtraDataList* a_list, RE::BSExtraData* a_new)
			{
				auto* r = func(a_list, a_new);
				if (!r && a_list && a_new) {
					const auto type = a_new->GetType();
					if (auto* have = a_list->GetByType(type)) {
						static int said = 0;
						if (said++ < 10) logger::warn("load: a saved extra (type {}) was already on its reference - the one there is used", static_cast<int>(type));
						delete a_new;
						return have;
					}
				}
				if (!r && a_new) {
					// (Noah: "my game crashed after I died" - in this loader, writing through nothing: the list refused the
					// new one and had none of its kind) the new one is handed back unadded - the loader fills it in and
					// it is simply left aside, rather than written through nothing
					static int said = 0;
					if (said++ < 10) logger::warn("load: a saved extra (type {}) had no list to go into - set aside", static_cast<int>(a_new->GetType()));
					return a_new;
				}
				return r;
			}
			static inline REL::Relocation<decltype(thunk)> func;
		};
		// (Noah: the game crashed loading back after every death) the same loader's other branch: the save says the
		// reference already carries its ExtraGlobal, the loader asks the list for it, gets nothing, and writes through
		// that nothing. Missing, a fresh one is made and added for the loader to fill in.
		struct LoadExtraGet
		{
			static RE::BSExtraData* thunk(RE::ExtraDataList* a_list, RE::ExtraDataType a_type)
			{
				auto* r = func(a_list, a_type);
				if (!r && !a_list) {  // (no list at all: the loader fills a spare that belongs to nothing)
					static RE::BSExtraData* spare = RE::BSExtraData::Create<RE::ExtraGlobal>();
					return spare;
				}
				if (!r && a_list) {
					auto* e = RE::BSExtraData::Create<RE::ExtraGlobal>();
					if (e) {
						e->global = nullptr;
						if (!a_list->Add(e)) {
							static int said2 = 0;
							if (said2++ < 10) logger::warn("load: a fresh ExtraGlobal was refused by its list - the loader fills a spare");
						}
						r = e;
						static int said = 0;
						if (said++ < 10) logger::warn("load: a saved ExtraGlobal was missing from its reference (type {}) - a fresh one made", static_cast<int>(a_type));
					}
				}
				return r;
			}
			static inline REL::Relocation<decltype(thunk)> func;
		};
	}

	namespace Events
	{
		void NoteTouch(RE::Actor* a_z, int a_who) { Touch(a_z, a_who); }
		int  Toucher(RE::Actor* a_z, float a_secs) { return Touched(a_z, a_secs); }
		void FreeCamTick() { FreeCamTickImpl(); }
		void NoteLevelShare() { g_shareAt = NowMs(); }
		void OurSkillXp(RE::ActorValue a_av, float a_points)
		{
			auto* pc = RE::PlayerCharacter::GetSingleton();
			if (!pc || a_points <= 0.0f || !PlayerUseSkill::func.address()) return;
			g_ourSkillGrant = true;
			PlayerUseSkill::func(pc, a_av, a_points, nullptr);
			g_ourSkillGrant = false;
		}
		bool OurKillXpWindow() { const auto n = NowMs(); return n - g_ourDiedAt.load() < 1500 && n - g_shareAt.load() > 3000; }
		void InstallLoadGuard()
		{
			// the ExtraGlobal branch of the reference loader (ID 12095): its call that adds the new extra
			const std::uintptr_t at = REL::ID(12095).address() + 0x55A;
			if (*reinterpret_cast<const std::uint8_t*>(at) != 0xE8) {
				logger::warn("load: the extra-data loader isn't where it was expected - no guard");
				return;
			}
			SKSE::AllocTrampoline(512);  // (the load guard's two calls, the animation graph's hook: src/Undead.cpp, the grass guard: src/GrassGuard.cpp - the first call sizes it)
			LoadExtraAdd::func = SKSE::GetTrampoline().write_call<5>(at, LoadExtraAdd::thunk);
			// ... and its call that fetches the one already there (+0x522)
			const std::uintptr_t get = REL::ID(12095).address() + 0x522;
			if (*reinterpret_cast<const std::uint8_t*>(get) == 0xE8) {
				LoadExtraGet::func = SKSE::GetTrampoline().write_call<5>(get, LoadExtraGet::thunk);
				logger::info("load: guard on saved extra data installed (add and fetch)");
			} else {
				logger::info("load: guard on saved extra data installed (add only)");
			}
		}
		void InstallMenuWatch()
		{
			RE::UI::GetSingleton()->AddEventSink<RE::MenuOpenCloseEvent>(MenuWatch::Get());
			logger::info("watching menus");
		}
	}
}
