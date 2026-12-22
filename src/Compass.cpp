#include "CurseOfAlduin.h"

// The compass of The Curse of Alduin (drawn by the HUD, src/Hud.cpp DrawCompass, over Skyrim's own, which is hidden):
// which way you face, and what lies around you - the rite you are on, the cities' shrines, the places of the
// map (discovered ones from afar, the rest once you are near), your friends, and at night the dead closing in.
namespace coa::Compass
{
	namespace
	{
		struct Place { RE::NiPoint3 at; int kind; std::string name; bool known; int type; };
		std::vector<Place> g_places;
		RE::TESWorldSpace* g_world = nullptr;
		float              g_cdLeft = 0;      // your shout's cooldown, counted by us from when you spoke it (seconds)
		bool               g_cdFresh = false;  // ... just spoken

		int KindOf(RE::MARKER_TYPE a_t)
		{
			using T = RE::MARKER_TYPE;
			const auto v = static_cast<int>(a_t);
			if (a_t == T::kCity || (v >= static_cast<int>(T::kRiftenCastle) && v <= static_cast<int>(T::kDawnstarCapitol))) {
				return 3;
			}
			switch (a_t) {
			case T::kTown:
			case T::kSettlement:
			case T::kFarm:
			case T::kOrcStronghold:
				return 4;
			case T::kCave:
			case T::kFort:
			case T::kNordicRuin:
			case T::kDwemerRuin:
			case T::kShipwreck:
			case T::kDragonLair:
			case T::kMine:
			case T::kImperialTower:
			case T::kNordicTower:
			case T::kGiantCamp:
			case T::kCamp:
				return 5;
			case T::kDoor:
			case T::kQuestTarget:
			case T::kMultipleQuestTarget:
			case T::kPlayerSet:
			case T::kYouAreHere:
			case T::kNone:
				return 0;
			default:
				return 6;
			}
		}

		// a goal's text with its <Alias=...> names filled in (as Skyrim's journal does)
		std::string Fill(RE::TESQuest* a_q, std::string a_t)
		{
			for (std::size_t at; (at = a_t.find('<')) != std::string::npos;) {
				const auto end = a_t.find('>', at);
				if (end == std::string::npos) {
					break;
				}
				std::string tag = a_t.substr(at + 1, end - at - 1), put;
				if (const auto eq = tag.find('='); eq != std::string::npos && tag.rfind("Alias", 0) == 0) {
					const std::string name = tag.substr(eq + 1);
					RE::BSReadLockGuard lk(a_q->aliasAccessLock);
					for (auto* al : a_q->aliases) {
						if (al && _stricmp(al->aliasName.c_str(), name.c_str()) == 0) {
							if (auto it = a_q->refAliasMap.find(al->aliasID); it != a_q->refAliasMap.end()) {
								if (auto r = it->second.get()) {
									const char* n = r->GetDisplayFullName();
									put = n ? n : "";
								}
							}
							break;
						}
					}
				}
				a_t.replace(at, end - at + 1, put);
			}
			return a_t;
		}

		std::vector<Hud::State::Tracked> Tracked()
		{
			std::vector<Hud::State::Tracked> out;
			auto* dh = RE::TESDataHandler::GetSingleton();
			if (!dh) {
				return out;
			}
			// (the deep review's performance pass: "compass 5 ms" at its worst, every minute, from walking every quest the load
			// order holds - thousands - twice a second) the running ones gathered a few hundred at a time across the calls,
			// the journal's few read from them
			static std::vector<RE::TESQuest*> running, gathering;
			static std::size_t                next = 0;
			{
				const auto& all = dh->GetFormArray<RE::TESQuest>();
				if (next == 0) gathering.clear();
				const std::size_t end = std::min<std::size_t>(all.size(), next + 400);
				for (std::size_t i = next; i < end; ++i) {
					if (auto* q = all[i]; q && q->IsRunning() && !q->IsCompleted()) gathering.push_back(q);
				}
				next = end;
				if (next >= all.size()) running.swap(gathering), next = 0;
			}
			for (auto* q : running) {
				if (!q || !q->IsActive() || !q->IsRunning() || q->IsCompleted()) {
					continue;
				}
				Hud::State::Tracked t;
				const char* n = q->GetName();
				t.title = n ? n : "";
				for (auto* o : q->objectives) {
					if (o && o->state.get() == RE::QUEST_OBJECTIVE_STATE::kDisplayed && !o->displayText.empty() && t.goals.size() < 3) {
						t.goals.push_back(Fill(q, o->displayText.c_str()));
					}
				}
				if (!t.title.empty() && !t.goals.empty()) {
					out.push_back(std::move(t));
					if (out.size() >= 3) {
						break;
					}
				}
			}
			return out;
		}

		// the map's places in this worldspace (read once each time you enter one)
		void ReadPlaces(RE::TESWorldSpace* a_world)
		{
			g_places.clear();
			g_world = a_world;
			auto* cell = a_world ? a_world->persistentCell : nullptr;
			if (!cell) {
				return;
			}
			for (auto& ref : cell->GetRuntimeData().references) {
				if (!ref) {
					continue;
				}
				auto* mm = ref->extraList.GetByType<RE::ExtraMapMarker>();
				if (!mm || !mm->mapData) {
					continue;
				}
				const int kind = KindOf(mm->mapData->type.get());
				if (kind == 0) {
					continue;
				}
				const char* name = mm->mapData->locationName.GetFullName();
				g_places.push_back({ ref->GetPosition(), kind, name ? name : "", mm->mapData->flags.all(RE::MapMarkerData::Flag::kVisible), static_cast<int>(mm->mapData->type.get()) });
			}
			logger::info("compass: {} places in {}", g_places.size(), a_world->GetFormEditorID());
		}
	}

	void ClearShout()
	{
		g_cdLeft = 0;
		if (auto* pl = RE::PlayerCharacter::GetSingleton()) pl->GetActorRuntimeData().voiceTimer = 0.0f;
	}
	void OnCast(RE::FormID a_spell)
	{
		auto* pl = RE::PlayerCharacter::GetSingleton();
		auto* pw = pl ? pl->GetActorRuntimeData().selectedPower : nullptr;
		auto* sh = pw ? pw->As<RE::TESShout>() : nullptr;
		if (!sh || !a_spell) {
			return;
		}
		for (const auto& v : sh->variations) {
			if (v.spell && v.spell->GetFormID() == a_spell) {
				float mult = pl->AsActorValueOwner()->GetActorValue(RE::ActorValue::kShoutRecoveryMult);
				if (mult <= 0.0f) mult = 1.0f;
				g_cdLeft = v.recoveryTime * mult;
				g_cdFresh = true;
				logger::info("shout: {} spoken - {:.1f} s to recover", sh->GetName(), g_cdLeft);
				return;
			}
		}
	}

	// every frame: the way you face (the marks round you are worked out 15 times a second, in Tick)
	void Heading()
	{
		auto* cam = RE::PlayerCamera::GetSingleton();
		if (!cam || !cam->cameraRoot) return;
		const auto& m = cam->cameraRoot->world.rotate;
		const float heading = std::atan2(m.entry[0][1], m.entry[1][1]);
		// (Noah, Nov 28: "All of the enemy icons are at like 3 FPS on the compass ... nice and smooth"; the altar and Tablet "don't move
		// smoothly when looking around") every frame: where you stand and where each of the dead stands - the HUD works out every mark's
		// bearing from them as it draws, so turning and walking and the dead moving all show at once
		auto* pl = RE::PlayerCharacter::GetSingleton();
		std::vector<Hud::State::CompassMark> dead;
		RE::NiPoint3 me{};
		if (pl && pl->Is3DLoaded()) {
			me = pl->GetPosition();
			std::vector<std::array<float, 5>> ring;   // (not "near": Windows defines it)
			Director::UndeadNear(me, 4500.0f, ring);
			dead.reserve(ring.size());
			for (const auto& u : ring) {
				Hud::State::CompassMark k{ 0.0f, u[2], u[3] > 0.5f ? 9 : 8, std::string() };
				k.wx = me.x + u[0], k.wy = me.y + u[1], k.world = true, k.id = std::bit_cast<std::uint32_t>(u[4]);
				dead.push_back(std::move(k));
			}
		}
		std::scoped_lock l(Hud::Lock());
		auto& h = Hud::Edit();
		h.heading = heading;
		if (pl) h.meX = me.x, h.meY = me.y, h.compassDead = std::move(dead);
	}
	void Tick(float a_delta)
	{
		static float scan = 0, settle = 0;
		auto*        pl = RE::PlayerCharacter::GetSingleton();
		auto*        cam = RE::PlayerCamera::GetSingleton();
		auto*        ui = RE::UI::GetSingleton();
		if (!pl || !cam || !cam->cameraRoot || !ui || !pl->Is3DLoaded()) {
			return;
		}
		// (never while a load is under way: the world's places are still being read in on another thread)
		if (ui->IsMenuOpen(RE::LoadingMenu::MENU_NAME) || ui->IsMenuOpen(RE::MainMenu::MENU_NAME)) {
			settle = 0;
			return;
		}
		if ((settle += a_delta) < 3.0f) {
			return;
		}
		const auto&        m = cam->cameraRoot->world.rotate;
		const float        heading = std::atan2(m.entry[0][1], m.entry[1][1]);
		const RE::NiPoint3 me = pl->GetPosition();
		std::vector<Hud::State::CompassMark> marks;
		std::vector<Hud::State::QuestMark>   qmarks;
		auto bearing = [&](const RE::NiPoint3& a) { return std::atan2(a.x - me.x, a.y - me.y); };
		auto* world = pl->GetWorldspace();
		if (world != g_world || (scan -= a_delta) <= 0) {
			scan = 30.0f;  // (and again now and then: places get discovered)
			ReadPlaces(world);
		}
		int shownPlaces = 0;
		const Place* nearest = nullptr;
		float        nearD = 1e9f;
		for (const auto& p : g_places) {
			const float d = p.at.GetDistance(me);
			if (d < nearD) nearD = d, nearest = &p;
			// (Noah, Nov 29: "make sure all the skyrim map icons show on the compass as well ... my mods structures and skyrims base",
			// and "showing every map icon once the location is discovered not everywhere unlocked from the start") every one of the
			// map's icons, Skyrim's and ours, once it is on your map - none before
			if (!p.known) continue;
			const float reach = p.kind == 3 ? 60000.0f : 40000.0f;
			if (d < reach && d > 300.0f) {
				marks.push_back({ bearing(p.at), d, p.kind, p.name, p.type, p.known, p.at.x, p.at.y, true });
				++shownPlaces;
			}
		}
		static float logT = 0;
		if ((logT -= a_delta) <= 0) {
			logT = 20.0f;
			logger::info("compass: {} places on it (of {}); nearest {} ({:.0f}, type {}, known {}) at ({:.0f},{:.0f}) - you at ({:.0f},{:.0f})", shownPlaces, g_places.size(),
				nearest ? nearest->name : "-", nearD, nearest ? nearest->type : -1, nearest ? nearest->known : false, nearest ? nearest->at.x : 0.0f, nearest ? nearest->at.y : 0.0f, me.x, me.y);
		}
		if (world) {  // the shrines of the cities
			for (std::size_t t = 0; t < gen::kTowns.size(); ++t) {
				// (Noah's answer, Nov 29 afternoon: the Echo Altars and the Tablet too, "only once that city is discovered")
				if (!Shops::Discovered(static_cast<int>(t))) continue;
				if (auto* s = Shops::Placed(static_cast<int>(t), 0); s && s->GetWorldspace() == world) {
					const float d = s->GetPosition().GetDistance(me);
					if (d < 40000.0f && d > 150.0f) {
						// (Noah, Nov 28: "The Echo Altars icon on the compass should be the shrine logo") Skyrim's Shrine icon (the map's own)
						marks.push_back({ bearing(s->GetPosition()), d, 2, "Echo Altar", 34, true, s->GetPosition().x, s->GetPosition().y, true });
						// (Noah, Dec 16: "Change the echo alter compass and map icons to match the colors of a freed and a cursed alter")
						marks.back().tint = Curse::Freed(static_cast<int>(t)) ? 2 : 1;
					}
				}
			}
			if (auto* tb = Tablet::Town() >= 0 && Shops::Discovered(Tablet::Town()) ? Shops::Placed(Tablet::Town(), 7) : nullptr; tb && tb->GetWorldspace() == world) {
				const float d = tb->GetPosition().GetDistance(me);
				if (d < 40000.0f && d > 150.0f) marks.push_back({ bearing(tb->GetPosition()), d, 2, "Tablet of Mysteries", 18, true, tb->GetPosition().x, tb->GetPosition().y, true });   // (a tablet: the map's standing-stone slab)
			}
		}
		// (Noah: my map markers on the compass) the marker you placed on the map yourself: a quest-style mark there, and over
		// the spot on the screen when it is in view
		if (auto mm = pl->GetPlayerRuntimeData().playerMapMarker.get(); mm && mm->GetWorldspace() == world) {
			const auto  at = mm->GetPosition();
			const float d = std::hypot(at.x - me.x, at.y - me.y);
			if (d > 150.0f) {
				marks.push_back({ bearing(at), d, 1, "Your marker", -1, true, at.x, at.y, true });
				if (auto* wc = RE::Main::WorldRootCamera(); wc && d < 12000.0f) {
					float x = 0, y = 0, z = 0;
					wc->WorldPtToScreenPt3(at + RE::NiPoint3{ 0, 0, 120.0f }, x, y, z, 1e-5f);
					qmarks.push_back({ x, 1.0f - y, d, z > 0, "Your marker" });
				}
			}
		}
		// (the dead: every frame, in Heading)
		// Skyrim's own quests: their targets (what its compass would have shown) among our marks, as the rite's are
		{
			RE::BSSpinLockGuard guard(pl->GetQuestTargetsLock());
			int shown = 0;
			for (auto& [quest, targets] : pl->GetQuestTargets()) {
				if (!quest || !targets || !quest->IsActive()) {
					continue;  // (Noah: only the quest you have selected in the journal shows its marker)
				}
				for (auto* t : *targets) {
					if (!t || shown >= 6) {
						continue;
					}
					RE::ObjectRefHandle h;
					t->GetTrackingRef(h, quest);
					if (!h) {
						t->GetTargetRef(h, true, quest);
					}
					auto ref = h.get();
					if (!ref || ref.get() == pl || ref->GetWorldspace() != world) {
						continue;
					}
					if (const float d = ref->GetPosition().GetDistance(me); d > 150.0f) {
						const char* qn = quest->GetName();
						marks.push_back({ bearing(ref->GetPosition()), d, 1, qn ? qn : "", -1, true, ref->GetPosition().x, ref->GetPosition().y, true });
						++shown;
						// and over the target itself, on the screen (Skyrim's floating marker, in our style)
						if (auto* cam = RE::Main::WorldRootCamera(); cam && d < 12000.0f) {
							auto at = ref->GetPosition();
							at.z += ref->As<RE::Actor>() ? 150.0f : 70.0f;
							float x = 0, y = 0, z = 0;
							cam->WorldPtToScreenPt3(at, x, y, z, 1e-5f);
							qmarks.push_back({ x, 1.0f - y, d, z > 0, qn ? qn : "" });
						}
					}
				}
			}
		}
		// who is looking for you (while you sneak): Skyrim's own detection level for each one near
		static float detT = 0;
		static std::vector<Hud::State::Watcher> watchers;
		static float aware = 0;
		static bool  seen = false;
		const bool   sneaking = pl->IsSneaking() && !pl->IsDead();
		if (!sneaking) {
			watchers.clear(), aware = 0, seen = false;
		} else if ((detT -= a_delta) <= 0) {
			detT = 0.2f;
			watchers.clear(), aware = 0, seen = false;
			if (auto* lists = RE::ProcessLists::GetSingleton()) {
				for (auto& hnd : lists->highActorHandles) {
					auto a = hnd.get();
					if (!a || a.get() == pl || a->IsDead() || a->IsPlayerTeammate() || Party::IsFriend(a.get()) || Director::EnemyRow(a.get()) >= 0) {
						continue;
					}
					const float d = a->GetPosition().GetDistance(me);
					if (d > 4000.0f) {
						continue;
					}
					const std::int32_t lv = a->RequestDetectionLevel(pl, RE::DETECTION_PRIORITY::kNormal);
					// (below -100 they have no idea; from -100 they grow suspicious; at 0 and above they see you)
					const float f = std::clamp((static_cast<float>(lv) + 100.0f) / 100.0f, 0.0f, 1.0f);
					if (f <= 0.02f) {
						continue;
					}
					float rel = std::atan2(a->GetPosition().x - me.x, a->GetPosition().y - me.y) - heading;
					rel = std::remainder(rel, 6.2831853f);
					watchers.push_back({ rel, f, lv >= 0 });
					aware = std::max(aware, f);
					seen = seen || lv >= 0;
				}
			}
		}
		static float trackT = 0;
		static std::vector<Hud::State::Tracked> tracked;
		if ((trackT -= a_delta) <= 0) {
			trackT = 0.5f;
			tracked = Tracked();
		}
		for (const auto& f : Party::Now().marks) {
			marks.push_back({ f.ang, f.dist, 7, f.name });
		}
		std::scoped_lock l(Hud::Lock());
		auto& h = Hud::Edit();
		if (h.objOn) {
			marks.push_back({ h.objAng, h.objDist, 1, h.objLabel });
		}
		// (Noah, Dec 5: "make sure the settings sliders and selections actually change in the game") Settings' Compass switch: ours
		// follows Skyrim's own compass setting
		{
			static RE::Setting* show = RE::INIPrefSettingCollection::GetSingleton() ? RE::INIPrefSettingCollection::GetSingleton()->GetSetting("bShowCompass:Interface") : nullptr;
			h.compassOn = !show || show->GetBool();
		}
		h.heading = heading;
		{  // the shout you have equipped and its cooldown (Noah: a shout card under the spell icons, bottom right) - the
			// game's own recovery time, or our own count from when you spoke it, whichever is longer
			static float most = 0, ready = 0, last = 0;
			// (Noah: every shout back within 30 s at most - the whirlwind, Dragon's Updraft, within 5) whatever the
			// shout's record, perks or other mods say
			if (pl) {
				auto*       cur = pl->GetActorRuntimeData().selectedPower;
				static auto* updraft = RE::TESDataHandler::GetSingleton()->LookupForm<RE::TESShout>(gen::kUpdraftShout, gen::kPlugin);
				const float cap = cur && cur == updraft ? 5.0f : 30.0f;
				auto&       vt = pl->GetActorRuntimeData().voiceTimer;
				if (vt > cap) vt = cap;
				g_cdLeft = std::min(g_cdLeft, cap);
			}
			g_cdLeft = std::max(0.0f, g_cdLeft - a_delta);
			float rec = std::max(pl ? std::max(0.0f, pl->GetVoiceRecoveryTime()) : 0.0f, g_cdLeft);
			float dcMost = 0;   // (Dec 22: a Doomcaller's shout has a cooldown of its own)
			static const RE::TESForm* dcWas = nullptr;
			const RE::TESForm* dcNow = pl ? pl->GetActorRuntimeData().selectedPower : nullptr;
			const bool dc = Classes::ShoutMeter(dcNow, rec, dcMost);
			if (dc && dcWas != dcNow) last = rec;   // (another shout chosen: no flash of ready)
			dcWas = dcNow;
			if (g_cdFresh) most = std::max(rec, 0.1f), g_cdFresh = false;
			if (rec > last + 0.25f || rec > most) most = rec;  // (a new shout: its full cooldown)
			if (dc) most = dcMost;
			if (last > 0.05f && rec <= 0.0f) ready = 1.0f;
			last = rec;
			ready = std::max(0.0f, ready - a_delta * 1.6f);
			h.shoutCd = most > 0.05f ? std::clamp(rec / most, 0.0f, 1.0f) : 0.0f;
			h.shoutReady = ready;
			h.shoutLeft = rec;
			auto* pw = pl ? pl->GetActorRuntimeData().selectedPower : nullptr;
			h.shoutName = pw && pw->GetName() ? pw->GetName() : "";
		}
		h.compass = std::move(marks);
		h.qmarks = std::move(qmarks);
		h.tracked = tracked;
		// (Noah's picks, Nov 29: the cities' puzzles) the one waking near you, in the tracker with what it asks now (the banners
		// across the screen are his "no pop ups" - this is the quest list's own line)
		if (auto [pt, pg] = Puzzles::Tracker(); !pt.empty()) h.tracked.push_back({ std::move(pt), { std::move(pg) } });
		h.sneaking = sneaking;
		h.aware = aware;
		h.seen = seen;
		h.watchers = watchers;
	}
}

namespace coa::Compass
{
	std::vector<JournalQuest> Journal()
	{
		std::vector<JournalQuest> out;
		auto* dh = RE::TESDataHandler::GetSingleton();
		if (!dh) return out;
		using T = RE::QUEST_DATA::Type;
		// (Noah, Nov 29: "the quest window needs to include ALL of Skyrims quests, quest descriptions ... and everything base skyrim has
		// on their quest menu") each quest's description is its newest entry in your quest log - the paragraph Skyrim's own journal
		// shows - read from the player's log (each entry's owner, its text read by the game)
		std::unordered_map<RE::TESQuest*, std::pair<int, std::string>> desc;
		if (auto* pl = RE::PlayerCharacter::GetSingleton()) {
			for (auto* it : pl->GetQuestLog()) {
				if (!it || !it->owner || !it->hasLogEntry) continue;
				const int stage = it->owningStage ? static_cast<int>(it->owningStage->data.index) : 0;
				auto& d = desc[it->owner];
				if (!d.second.empty() && stage < d.first) continue;   // (the newest: the furthest stage reached)
				if (const char* e = it->GetLogEntry(it->owner); e && *e) d = { stage, e };
			}
		}
		for (auto* q : dh->GetFormArray<RE::TESQuest>()) {
			if (!q) continue;
			const bool done = q->IsCompleted();
			if (!done && !q->IsRunning()) continue;
			JournalQuest j;
			for (auto* o : q->objectives) {
				if (!o || o->displayText.empty()) continue;
				const auto st = o->state.get();
				if (st == RE::QUEST_OBJECTIVE_STATE::kDisplayed) j.goals.emplace_back(Fill(q, o->displayText.c_str()), false);
				else if (st == RE::QUEST_OBJECTIVE_STATE::kCompletedDisplayed || (done && st == RE::QUEST_OBJECTIVE_STATE::kCompleted)) j.goals.emplace_back(Fill(q, o->displayText.c_str()), true);
			}
			const char* n = q->GetName();
			if (const auto d = desc.find(q); d != desc.end()) j.text.push_back(Fill(q, d->second.second));
			if (!n || !*n || (j.goals.empty() && j.text.empty())) continue;
			j.quest = q, j.title = n, j.active = !done && q->IsActive(), j.done = done;
			const auto t = q->GetType();
			j.kind = t == T::kMainQuest ? "Main quest" : t == T::kSideQuest ? "Side quest" : t == T::kMiscellaneous ? "Miscellaneous" : t == T::kDaedric ? "Daedric" :
			         t == T::kCivilWar ? "Civil War" : t == T::kMagesGuild ? "College of Winterhold" : t == T::kThievesGuild ? "Thieves Guild" : t == T::kDarkBrotherhood ? "Dark Brotherhood" :
			         t == T::kCompanionsQuest ? "Companions" : t == T::kDLC01_Vampire ? "Dawnguard" : t == T::kDLC02_Dragonborn ? "Dragonborn" : "Quest";
			// (Noah, Dec 3: "the echo altar quests shouldn't be under the factions tab. It should be under the Curse of Alduin tab")
			// our own quests (CurseOfAlduin.esp: each city's Echo Altar) sit with the Curse's, not by their Dawnguard type
			const auto* file = q->GetFile(0);
			const bool  ours = file && file->GetFilename() == gen::kPlugin;
			if (ours) j.kind = "Echo Altar";
			j.section = done ? "COMPLETED" : ours ? "THE CURSE OF ALDUIN" : t == T::kMainQuest ? "MAIN QUEST" : t == T::kDaedric ? "DAEDRIC" : t == T::kSideQuest ? "SIDE QUESTS" :
			            (t == T::kMiscellaneous || t == T::kNone) ? "MISCELLANEOUS" : "FACTIONS";
			std::reverse(j.goals.begin(), j.goals.end());   // (the newest goal first, as Skyrim's journal lists them)
			out.push_back(std::move(j));
		}
		static constexpr const char* kOrder[] = { "THE CURSE OF ALDUIN", "MAIN QUEST", "FACTIONS", "DAEDRIC", "SIDE QUESTS", "MISCELLANEOUS", "COMPLETED" };
		auto rank = [](const std::string& a) { for (int i = 0; i < 7; ++i) if (a == kOrder[i]) return i; return 7; };
		std::stable_sort(out.begin(), out.end(), [&](const JournalQuest& a, const JournalQuest& b) {
			const int ra = rank(a.section), rb = rank(b.section);
			return ra != rb ? ra < rb : a.active != b.active ? a.active : a.title < b.title;
		});
		return out;
	}
	void Track(RE::TESQuest* a_quest, bool a_on)
	{
		auto* vm = RE::BSScript::Internal::VirtualMachine::GetSingleton();
		auto* policy = vm ? vm->GetObjectHandlePolicy() : nullptr;
		if (!a_quest || !policy) return;
		const auto h = policy->GetHandleForObject(RE::TESQuest::FORMTYPE, a_quest);
		if (!h) return;
		RE::BSTSmartPointer<RE::BSScript::IStackCallbackFunctor> none;
		auto* args = RE::MakeFunctionArguments(static_cast<bool>(a_on));
		vm->DispatchMethodCall2(h, "Quest", "SetActive", args, none);
		logger::info("journal: {} {}", a_quest->GetName(), a_on ? "shown on the compass" : "taken off the compass");
	}
}
