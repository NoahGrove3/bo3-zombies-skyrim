#include "CurseOfAlduin.h"
#include "WorkshopPicks.h"

// The Curse of Alduin (sheet: curse). At Helgen, Alduin shouted SLEN TIID VO (his raising shout) into the earth and every barrow in
// Skyrim answered; the Echo Altars the Tongues raised in every city have woken only half. (Noah, 2026-11-23: the trials remade to
// the story - the same four in every city, each with the city's own places; one after another, all at night, the party sharing them)
//   restless  Lay the Restless to Rest: n of the risen slain in the altar's light - their souls rise through Alduin's mist
//   whisper   The Stone's Whisper (Felldir's Whisper once six altars are free): the altar's runes glow with a riddle naming a place in
//             the city; find it at night, then slay n of the risen there
//   echo      Repeat the Echo: at midnight (and each hour after, until dawn) the altar sings n notes on six stones round it;
//             touch the stones in the same order
//   seals     Break the Priest's Seals: three seals at the city's landmarks, each kept by an elite; kill the guard, strike the
//             seal. The last calls the city's Dragon Priest (curse.bosses) out at once
// Slaying the Dragon Priest frees the city (and ends the night): a sanctuary where no undead rise. Counts follow Skyrim's
// difficulty (Novice..Legendary). Progress: one global per city, 5000000 + doneBits*100000 + active*10000 + progress (active 0
// none, 1-4 a trial, 6 the Dragon Priest), 9000000 freed; a value from the old trials (1000000..4999999) starts the city fresh.
// Every step only grows the value, so the party's sync (the biggest wins) carries it.
namespace coa
{
	namespace
	{
		// (Noah, Dec 16: the trials redesigned - "random from a pool of 12 different quests 4 at each alter then the dragon priest
		// fight") four slots a city, each holding one of the pool's twelve kinds (its draw: KindOf)
		constexpr int kKinds = static_cast<int>(gen::kTrials.size());
		// (Noah, Dec 24: "I want to remake the trials for the echo alter with 8 total and each alter needs 3 then the boss to free the echo
		// alter") three slots a city; the pool: the sheet's trials with "pool" on (curse.json)
		constexpr int kTrialCount = 3;        // the three slots
		constexpr int kNeeded = kTrialCount;  // trials won before the Dragon Priest (all three, in order)
		constexpr int kFreed = kNeeded + 1;   // steps: three trials and the Dragon Priest
		constexpr int kOldBase = 1'000'000;   // (the old trials' values: a city part-way through them starts fresh - Noah)
		constexpr int kBase = 5'000'000, kFreedValue = 9'000'000, kBossActive = 6;
		static_assert(kKinds == 12);

		float Rand01()
		{
			static std::mt19937 r{ std::random_device{}() };
			return std::uniform_real_distribution<float>(0.0f, 1.0f)(r);
		}

		RE::TESGlobal* Global(std::uint32_t a_id)
		{
			return RE::TESDataHandler::GetSingleton()->LookupForm<RE::TESGlobal>(a_id, gen::kPlugin);
		}
		int Value(int a_town)
		{
			auto* g = Global(gen::kCurseCities[a_town].global);
			return g ? static_cast<int>(std::lround(g->value)) : 0;
		}
		void SetValue(int a_town, int a_v)
		{
			if (auto* g = Global(gen::kCurseCities[a_town].global)) {
				g->value = static_cast<float>(a_v);
			}
		}

		struct St
		{
			bool freed{ false };
			int  done{ 0 }, active{ 0 }, prog{ 0 };
			int  Count() const { return std::popcount(static_cast<unsigned>(done & ((1 << kTrialCount) - 1))); }
			int  Trial() const { return active >= 1 && active <= kTrialCount ? active - 1 : -1; }
			bool Boss() const { return !freed && active == kBossActive; }
		};
		St Decode(int a_v)
		{
			St s;
			if (a_v >= kFreedValue) {
				s.freed = true;
			} else if (a_v >= kBase) {
				const int r = a_v - kBase;
				s.done = (r / 100000) & 15, s.active = (r / 10000) % 10, s.prog = r % 10000;
			}
			return s;
		}
		int Encode(const St& s) { return s.freed ? kFreedValue : kBase + (s.done & 15) * 100000 + std::clamp(s.active, 0, 9) * 10000 + std::clamp(s.prog, 0, 9999); }
		St   Get(int a_town) { return Decode(Value(a_town)); }
		void Put(int a_town, const St& s) { SetValue(a_town, Encode(s)); }
		int  Step(int a_town)
		{
			const St s = Get(a_town);
			return s.freed ? kFreed : s.Count();
		}

		// ---- (Dec 16) the draw: the four of the pool's twelve each altar sets, never one another altar has had until all twelve have come
		// up ("No repeats till all used" - his pick); a city's draw in its own global (1 + the four in base 12), the pool's used kinds in one
		int GlobInt(std::uint32_t a_id) { auto* g = Global(a_id); return g ? static_cast<int>(std::lround(g->value)) : 0; }
		void GlobSet(std::uint32_t a_id, int a_v) { if (auto* g = Global(a_id)) g->value = static_cast<float>(a_v); }
		std::array<int, 4> DrawFor(int a_town)
		{
			std::array<int, 4> d{ -1, -1, -1, -1 };
			if (a_town < 0 || a_town >= static_cast<int>(gen::kCurseDrawGlobals.size())) return d;
			int v = GlobInt(gen::kCurseDrawGlobals[a_town]);
			if (v >= 1 && v <= 20736) {
				v -= 1;
				for (int i = 0; i < 4; ++i) d[i] = v % 12, v /= 12;
				// (Dec 24) a draw from before the pool was cut: a slot whose trial has left it gets one the city doesn't have, the same each time
				for (int i = 0; i < kTrialCount; ++i)
					for (int k = 0; k < kKinds && !gen::kTrials[d[i]].pool; ++k) {
						const int q = (d[i] + 1 + k + a_town) % kKinds;
						if (gen::kTrials[q].pool && std::find(d.begin(), d.begin() + kTrialCount, q) == d.begin() + kTrialCount) d[i] = q;
					}
				return d;
			}
			// drawn now: the kinds not yet used first; when fewer than three are left the pool refills for the rest
			static std::mt19937 r{ std::random_device{}() };
			int used = GlobInt(gen::kCursePoolGlobal) & 0xFFF;
			std::vector<int> fresh;
			for (int k = 0; k < kKinds; ++k) if (gen::kTrials[k].pool && !((used >> k) & 1)) fresh.push_back(k);
			std::shuffle(fresh.begin(), fresh.end(), r);
			int n = 0;
			for (int k : fresh) if (n < kTrialCount) d[n++] = k;
			if (n < kTrialCount) {
				used = 0;
				std::vector<int> rest;
				for (int k = 0; k < kKinds; ++k) if (gen::kTrials[k].pool && std::find(d.begin(), d.begin() + n, k) == d.begin() + n) rest.push_back(k);
				std::shuffle(rest.begin(), rest.end(), r);
				for (int k : rest) if (n < kTrialCount) d[n++] = k;
			}
			d[3] = d[0];   // (the old fourth place, kept in the number so older saves still read)
			for (int k : d) used |= 1 << k;
			GlobSet(gen::kCursePoolGlobal, used);
			GlobSet(gen::kCurseDrawGlobals[a_town], 1 + d[0] + 12 * d[1] + 144 * d[2] + 1728 * d[3]);
			logger::info("curse: {} draws its three trials: {}, {}, {} (the pool's used: {:03X})", gen::kTowns[a_town], gen::kTrials[d[0]].id, gen::kTrials[d[1]].id, gen::kTrials[d[2]].id, used);
			return d;
		}
		int KindOf(int a_town, int a_slot) { return a_slot >= 0 && a_slot < kTrialCount ? DrawFor(a_town)[a_slot] : -1; }

		// (co-save 'MINE') the trials you were there for, per city
		std::array<std::uint8_t, 16> g_mine{};
		// (Noah, 2026-11-23: the trials remade - "shared") every trial is the party's: anyone's work counts for all
		constexpr int kSharedMask = (1 << kTrialCount) - 1;
		int  Mine(int) { return 1; }  // (told to the party: no class trial left to wait on, nobody is ever short of one)
		[[maybe_unused]] bool InParty() { return Party::FriendCount() > 0; }
		// the first trial not yet won (kTrialCount: all four)
		int NextTrial(const St& a_s)
		{
			for (int t = 0; t < kTrialCount; ++t) if (!((a_s.done >> t) & 1)) return t;
			return kTrialCount;
		}
		int  g_waveSerial = 0;
		bool PriestReady(int, const St& a_s) { return a_s.Count() >= kNeeded; }

		// Skyrim's difficulty picks each trial's numbers
		int Diff() { return std::clamp(Settings::Difficulty(), 0, 5); }
		int N(int a_trial) { return gen::kTrials[a_trial].n[Diff()]; }
		[[maybe_unused]] int Secs(int a_trial) { return gen::kTrials[a_trial].seconds[Diff()]; }
		constexpr float kBossHealth[6] = { 1.0f, 1.0f, 1.0f, 1.0f, 1.0f, 1.0f };       // the Dragon Priest's health (the difficulty is applied once: Settings::UndeadHealthMult)

		std::string Upper(std::string s)
		{
			for (auto& c : s) {
				c = static_cast<char>(std::toupper(static_cast<unsigned char>(c)));
			}
			return s;
		}
		void Replace(std::string& s, std::string_view what, const std::string& with)
		{
			for (std::size_t p = 0; (p = s.find(what, p)) != std::string::npos; p += with.size()) {
				s.replace(p, what.size(), with);
			}
		}
		std::string Fill(std::string_view a_text, int a_town, int a_n = 0, int a_s = 0)
		{
			std::string s(a_text);
			const std::string city(gen::kTowns[a_town]);
			Replace(s, "{city}", city);
			Replace(s, "{CITY}", Upper(city));
			Replace(s, "{landmark}", std::string(gen::kCurseCities[a_town].landmark));
			Replace(s, "{n}", std::to_string(a_n));
			Replace(s, "{s}", std::to_string(a_s));
			return s;
		}
		int FreedCount()
		{
			int n = 0;
			for (int t = 0; t < static_cast<int>(gen::kCurseCities.size()); ++t) n += Value(t) >= kFreedValue ? 1 : 0;
			return n;
		}
		// (Noah: "The Stone's Whisper" - the Codex keeps Felldir's name until six altars are free; then the trial wears it)
		std::string_view KTitle(int a_kind) { return a_kind >= 0 && a_kind < kKinds ? gen::kTrials[a_kind].title : std::string_view{}; }
		std::string_view Title(int a_town, int a_slot) { return KTitle(KindOf(a_town, a_slot)); }
		std::string_view BossName(int a_town) { return gen::kCityBosses[a_town].name; }

		// Quest news lives in the tracker (top right): a line under the goal for a few seconds. No pop-ups.
		void Note(std::string a_text, float a_seconds = 5.0f)
		{
			// (the UI audit: the tracker this wrote to is off - every city freed, every book notice went unseen) a card under the Banner
			Hud::Lore("", std::move(a_text), std::max(5.0f, a_seconds));
		}

		// The lore lives in a book, "The Curse of Alduin", in the player's pack from the moment the character is made;
		// (Noah: two books) how to play is in the class guide, given when a class is chosen (src/Classes.cpp)
		bool GiveBook(RE::PlayerCharacter* a_player)
		{
			bool gave = false;
			for (auto id : { gen::kDirgeBook }) {
				auto* book = RE::TESDataHandler::GetSingleton()->LookupForm<RE::TESObjectBOOK>(id, gen::kPlugin);
				if (!book || !a_player) {
					continue;
				}
				auto inv = a_player->GetInventory([&](RE::TESBoundObject& o) { return &o == book; });
				if (!inv.empty() && inv.begin()->second.first > 0) {
					continue;
				}
				a_player->AddObjectToContainer(book, nullptr, 1, nullptr);
				gave = true;
			}
			return gave;
		}

		int   g_zone = -1;
		std::array<int, 16> g_journalKey{};  // the journal (Journal below): the progress value each city's quest last showed
		bool                g_journalFresh = true;
		RE::ObjectRefHandle g_marker;        // the quest Target's marker
		float g_zoneTimer = 0;
		float g_normDelay = 3.0f;            // a moment after a load before old saves' values are read (MigrateRites goes first)
		// ---- the trial under way (not saved: a load starts a song, a seal's guard or a riddle again)
		std::unordered_map<RE::FormID, std::pair<std::chrono::steady_clock::time_point, bool>> g_lastBlow;
		bool g_testerForce = false;   // (the Tester's Kit: a trial taken up whatever the story says)
		// (Noah, Dec 16: a failed trial - "Retry right away") its progress lost and the altar's light out for 30 s, then the trial goes on
		// the same night; the seconds left per city
		std::array<float, 32> g_retry{};
		bool Dark(int a_town) { return a_town >= 0 && a_town < 32 && g_retry[a_town] > 0.0f; }
		RE::NiPoint3 g_priestAt{};           // where the Dragon Priest steps out (a little out from the altar, after the fourth trial)
		bool         g_priestCall = false;
		RE::ObjectRefHandle g_probe;

		void Gone(RE::ObjectRefHandle& h)
		{
			if (auto r = h.get()) {
				r->Disable();
				r->SetDelete(true);
			}
			h = {};
		}
		void ClearTrialRun();   // (CurseTrials.inl: the trial under way's pieces taken away)
		void ClearRun() { ClearTrialRun(); }

		// The city the player is in: its own location (streets and interiors), or within reach of its station.
		int ComputeZone(RE::PlayerCharacter* a_player)
		{
			if (auto* loc = a_player->GetCurrentLocation()) {
				for (int t = 0; t < static_cast<int>(gen::kTowns.size()); ++t) {
					auto* city = RE::TESForm::LookupByID<RE::BGSLocation>(gen::kCurseCities[t].location);
					for (auto* l = loc; l && city; l = l->parentLoc) {
						if (l == city) {
							return t;
						}
					}
				}
			}
			auto*       ws = a_player->GetWorldspace();
			const auto  p = a_player->GetPosition();
			int         best = -1;
			float       bestD = gen::kCurseZone;
			for (int t = 0; ws && t < static_cast<int>(gen::kTowns.size()); ++t) {
				RE::NiPoint3        c;
				float               yaw = 0;
				RE::TESWorldSpace*  w = nullptr;
				Shops::StandFrame(t, c, yaw, w);
				if (w != ws) {
					continue;
				}
				const float d = std::hypot(c.x - p.x, c.y - p.y);
				if (d < bestD) {
					bestD = d, best = t;
				}
			}
			return best;
		}

		// Nearest walkable ground (navmesh) to a point: city streets have paving the land height knows nothing of.
		std::optional<RE::NiPoint3> Walkable(RE::PlayerCharacter* a_player, const RE::NiPoint3& a_at, float a_maxShift = 400.0f)
		{
			auto probe = g_probe.get();
			if (!probe || probe->GetWorldspace() != a_player->GetWorldspace()) {
				auto* xm = RE::TESForm::LookupByID<RE::TESBoundObject>(0x3B);
				auto  ref = xm ? a_player->PlaceObjectAtMe(xm, false) : nullptr;
				if (!ref) {
					return std::nullopt;
				}
				g_probe = ref->CreateRefHandle();
				probe = ref;
			}
			RE::NiPoint3 at = a_at;
			float        land = 0;
			// (Dec 4, the city tests) the land under the spot - unless the spot stands far over it (Solitude's arch, Markarth's stone
			// stairs): there the floor just under the spot (a ray from a little over it - from high above it would meet a roof or a
			// tree over the spot first)
			const bool gotLand = RE::TES::GetSingleton()->GetLandHeight(at, land);
			if (!gotLand || a_at.z - land > 400.0f) {
				if (const auto floor = Director::GroundAt(a_at, 80.0f)) at.z = *floor;
				else if (gotLand) at.z = land;
			} else {
				at.z = land;
			}
			probe->SetPosition(at);
			probe->MoveToNearestNavmesh();
			const auto got = probe->GetPosition();
			if (std::hypot(got.x - at.x, got.y - at.y) > a_maxShift) {
				return std::nullopt;
			}
			return got;
		}

		// a ray between two points: how far along it something solid is (the line-of-sight layer)
		std::optional<float> RayHit(RE::TESObjectCELL* a_cell, const RE::NiPoint3& a_from, const RE::NiPoint3& a_to)
		{
			auto* world = a_cell ? a_cell->GetbhkWorld() : nullptr;
			if (!world) return std::nullopt;
			const float s = RE::bhkWorld::GetWorldScale();
			RE::bhkPickData pick;
			pick.rayInput.from = RE::hkVector4(a_from * s);
			pick.rayInput.to = RE::hkVector4(a_to * s);
			pick.rayInput.filterInfo.SetCollisionLayer(RE::COL_LAYER::kLOS);
			{
				RE::BSReadLockGuard lock(world->worldLock);
				world->PickObject(pick);
			}
			if (!pick.rayOutput.HasHit()) return std::nullopt;
			return a_from.GetDistance(a_to) * pick.rayOutput.hitFraction;
		}
		// (Dec 4, the city tests: the seals at Riverwood's mill, Dengeir's Hall in Falkreath and Riften's Bee and Barb stood under
		// eaves and porches, boxed in by walls - the turning disc, 1.8 m across and 2.4 m tall, cut through them, as the inn's did)
		// a spot's room: its floor (a ray from just over it), what is over it, and how many of eight sides a wall closes within 1.3 m
		struct Room { RE::NiPoint3 floor; float up; int walls; };
		std::optional<Room> RoomAt(RE::TESObjectCELL* a_cell, const RE::NiPoint3& a_at)
		{
			const auto down = RayHit(a_cell, a_at + RE::NiPoint3{ 0, 0, 80.0f }, a_at - RE::NiPoint3{ 0, 0, 600.0f });
			if (!down) return std::nullopt;
			Room r{ a_at, 9999.0f, 0 };
			r.floor.z = a_at.z + 80.0f - *down;
			if (const auto up = RayHit(a_cell, r.floor + RE::NiPoint3{ 0, 0, 20.0f }, r.floor + RE::NiPoint3{ 0, 0, 600.0f })) r.up = *up + 20.0f;
			for (int k = 0; k < 8; ++k) {
				const float a = 6.2832f * k / 8.0f;
				const RE::NiPoint3 mid = r.floor + RE::NiPoint3{ 0, 0, 120.0f };
				r.walls += RayHit(a_cell, mid, mid + RE::NiPoint3{ std::cos(a) * 130.0f, std::sin(a) * 130.0f, 0 }).has_value();
			}
			return r;
		}
		bool Roomy(const Room& a_r) { return a_r.up > 320.0f && a_r.walls <= 2; }
		// the nearest open ground to a boxed-in spot (on its own level, within 7 m), or none when it has room already
		std::optional<RE::NiPoint3> OpenGroundNear(RE::TESObjectCELL* a_cell, const RE::NiPoint3& a_at)
		{
			const auto here = RoomAt(a_cell, a_at);
			if (!here || Roomy(*here)) return std::nullopt;
			for (float rad = 100.0f; rad <= 700.0f; rad += 60.0f) {
				for (int k = 0; k < 16; ++k) {
					const float a = 6.2832f * (k + (static_cast<int>(rad) / 60 % 2) * 0.5f) / 16.0f;
					const RE::NiPoint3 q{ a_at.x + std::cos(a) * rad, a_at.y + std::sin(a) * rad, here->floor.z };
					const auto r = RoomAt(a_cell, q);
					if (r && std::abs(r->floor.z - here->floor.z) < 120.0f && Roomy(*r) && !RayHit(a_cell, here->floor + RE::NiPoint3{ 0, 0, 60.0f }, r->floor + RE::NiPoint3{ 0, 0, 60.0f })) return r->floor;
				}
			}
			return std::nullopt;
		}

		// (Dec 17, 18:23, his ask: trial and egg pieces placed "in the middle of walkways or paths, so it doesn't phase in anything and
		// that there's space") a spot with nothing round it: no wall, fence, cart or tree within a_rad at knee and head height in 16
		// directions, a_high of open air above, and the ground level all round it (a path or a street, not a slope or a doorway)
		bool ClearSpot(RE::TESObjectCELL* a_cell, const RE::NiPoint3& a_floor, float a_rad, float a_high)
		{
			if (!a_cell) return true;
			if (RayHit(a_cell, a_floor + RE::NiPoint3{ 0, 0, 20.0f }, a_floor + RE::NiPoint3{ 0, 0, a_high })) return false;
			for (int k = 0; k < 16; ++k) {
				const float a = 6.2832f * k / 16.0f;
				const RE::NiPoint3 d{ std::cos(a) * a_rad, std::sin(a) * a_rad, 0.0f };
				for (const float h : { 40.0f, 150.0f }) {
					const RE::NiPoint3 from = a_floor + RE::NiPoint3{ 0, 0, h };
					if (RayHit(a_cell, from, from + d)) return false;
				}
				if (k % 2 == 0) {   // (level: the ground at the edge within half a metre of the middle's)
					const RE::NiPoint3 e = a_floor + d;
					const auto down = RayHit(a_cell, e + RE::NiPoint3{ 0, 0, 120.0f }, e - RE::NiPoint3{ 0, 0, 200.0f });
					if (!down || std::abs(120.0f - *down) > 35.0f) return false;
				}
			}
			return true;
		}

		[[maybe_unused]] float HealthFrac(RE::PlayerCharacter* a_player)
		{
			auto*       av = a_player->AsActorValueOwner();
			const float mx = std::max(1.0f, av->GetPermanentActorValue(RE::ActorValue::kHealth));
			return av->GetActorValue(RE::ActorValue::kHealth) / mx;
		}

		// The city's shout (sheet: shouts): what freeing it earns, claimed at the Echo Altar.
		// (Noah: "remove the shouts from the echo alter rewards but keep the dance of death shout and dragons updraft") no
		// altar teaches a shout now: Whiterun's Dragon's Updraft comes with the dragon (src/Movement.cpp EnsureUpdraft) and
		// Solitude's Tiny Terrors from its bards (once the Dance of Death) (src/Director.cpp TickDanceShout), both the moment the city is freed
		int ShoutOf(int)
		{
			return -1;
		}

		// what each trial asks tonight, in a line (the altar's menu and the trial's HUD line) - by its kind
		std::string Ask(int a_kind, int a_town = -1)
		{
			(void)a_town;
			if (a_kind < 0 || a_kind >= kKinds) return {};
			const int n = N(a_kind), sec = Secs(a_kind);
			switch (a_kind) {
			case gen::kTrial_hold: return fmt::format("Slay {} of the risen inside the ring of runes round the altar", n);
			case gen::kTrial_rot: return fmt::format("Destroy the {} rot-seals spreading the dead through the city", n);
			case gen::kTrial_defend: return fmt::format("Keep the dead off the altar for {} s - if it breaks, the trial fails", sec);
			case gen::kTrial_stones: return fmt::format("Stand at each of the three runestones for {} s while the dead come", sec);
			case gen::kTrial_totems: return fmt::format("Find and strike the {} dragon-skull totems hidden on roofs and walls", n);
			case gen::kTrial_bloodmoon: return fmt::format("Survive the Blood Moon for {} s - more dead, faster, and no wound heals on its own", sec);
			case gen::kTrial_ravens: return fmt::format("Shoot down the {} spirit ravens circling the city", n);
			case gen::kTrial_wraiths: return fmt::format("Slay {} wraiths - nothing hurts them outside the altar's light", n);
			case gen::kTrial_marked: return fmt::format("Kill the Marked One before it escapes the city ({} s)", sec);
			case gen::kTrial_challenge: return fmt::format("Slay {} of the risen by the rule the altar sets - break it and the count starts over", n);
			case gen::kTrial_carry: return fmt::format("Carry {} souls of the slain to the altar - a wound drops the souls you carry", n);
			case gen::kTrial_shards: return fmt::format("Grab {} Echo Shards the dead drop before they fade", n);
			default: return {};
			}
		}

		// (Noah, Dec 5: "i want the night enemies to not drop any XP or skills experience" - his picks: levels from the trials and freeing
		// cities, "About 2 levels a city", split "Even") each of a city's four trials and its freeing gives two fifths of the level you are on:
		// five steps, two levels a city. Handed to Experience (its own AddExperience), so its meter and level-up follow as for any XP.
		void GiveLevelShare(const char* a_why)
		{
			auto* pl = RE::PlayerCharacter::GetSingleton();
			auto* sk = pl ? pl->GetInfoRuntimeData().skills : nullptr;
			const float need = sk && sk->data && sk->data->levelThreshold > 1.0f ? sk->data->levelThreshold : 100.0f;
			const auto  pts = static_cast<std::int32_t>(std::max(1L, std::lround(need * 0.4f)));
			Events::NoteLevelShare();
			auto*       vm = RE::BSScript::Internal::VirtualMachine::GetSingleton();
			RE::BSTSmartPointer<RE::BSScript::IStackCallbackFunctor> none;
			if (vm) vm->DispatchStaticCall("Experience", "AddExperience", RE::MakeFunctionArguments(static_cast<std::int32_t>(pts), true), none);
			logger::info("curse: +{} XP for {} (two fifths of the {:.0f} this level needs)", pts, a_why, need);
		}

		void Lift(RE::PlayerCharacter* a_player, int a_town)
		{
			Put(a_town, St{ true });
			ClearRun();
			if (!Picks::Trial("freed")) Forms::Play(gen::Sound::curse_lifted);
			Shops::FreedPulse(a_town);
			Audio::FreedMusic();
			std::string text = Fill(gen::kCurseLiftedBanner, a_town);
			if (const int sh = ShoutOf(a_town); sh >= 0) {
				// its shout waits on the Echo Altar at the station (nothing is forced into your hands)
				text += " - its Thu'um, " + std::string(gen::kShouts[sh].label) + ", waits in the runes of the city's altar (" + (Hud::PadLast() ? std::string("its LEARN THE THU'UM row") : Settings::KeyName(3) + " in its menu") + ")";
			}
			Note(text, 10.0f);
			Party::CityFreed(a_town);  // (the dawn that follows saves under the city's name)
			// (Noah: a night is won by slaying all of its waves, not by the Dragon Priest's fall) the night goes on
			auto* shrine = Shops::Placed(a_town, 0);
			Director::LiftWave(shrine ? shrine->GetPosition() : a_player->GetPosition());
			Points::Add(5000);
			GiveLevelShare("freeing a city");
			logger::info("curse: {} is freed", gen::kTowns[a_town]);
			bool all = true;
			for (int t = 0; t < static_cast<int>(gen::kTowns.size()); ++t) {
				all &= Get(t).freed;
			}
			if (all) {
				// (the story audit: it pointed to the Echo while the dragons still flew)
				Note(Echo::DragonsSlain() ? std::string(gen::kCurseFreedAll)
				                          : std::string("Every Echo Altar in Skyrim is awake. Alduin's three dragons still fly - silence them, and his echo will wait for you on the Throat of the World."),
					12.0f);
			}
		}

		// a trial done: the next one begins at once (in order); after the fourth, the Dragon Priest comes
		void CompleteTrial(int a_town)
		{
			St s = Get(a_town);
			const int tr = s.Trial();
			if (tr < 0) {
				return;
			}
			const int kind = KindOf(a_town, tr);
			s.done |= 1 << tr;
			s.prog = 0;
			if (a_town >= 0 && a_town < 16) g_mine[a_town] |= static_cast<std::uint8_t>(1 << tr);
			const int next = NextTrial(s);
			s.active = next < kTrialCount ? next + 1 : PriestReady(a_town, s) ? kBossActive : 0;
			Put(a_town, s);
			ClearRun();
			Forms::Play(gen::Sound::sx_trial_done);   // (his Sounds tab: a trial completed)
			Points::Add(1000);   // (Noah, Dec 3: "make the echo alter trials give 1k cursed essence when completed")
			GiveLevelShare("a trial");
			if (next < kTrialCount) {
				Hud::QuestBanner(Upper(std::string(KTitle(kind))) + " - COMPLETE   next: " + Upper(std::string(Title(a_town, next))), 6.0f);
			} else {
				// (Noah, Dec 16: "Priest comes after") the fourth won: the Dragon Priest steps out a little way from the altar
				RE::NiPoint3 c{};
				float yaw = 0;
				RE::TESWorldSpace* ws = nullptr;
				if (Shops::StandFrame(a_town, c, yaw, ws)) {
					const float a = Rand01() * 6.2832f;
					g_priestAt = c + RE::NiPoint3{ std::cos(a) * 1100.0f, std::sin(a) * 1100.0f, 0 }, g_priestCall = true;
				}
				Tasks::Later(1.5f, [] { Forms::Play(gen::Sound::sx_priest_called); });
				Hud::QuestBanner(Upper(std::string(KTitle(kind))) + " - COMPLETE   " + std::string(BossName(a_town)) + " comes", 6.0f);
			}
			Stats::Note(Stats::kTrial);   // (the party page: trials completed, tonight and for good)
			logger::info("curse: {} trial {} ({}) done ({} of {}), next {}", gen::kTowns[a_town], tr + 1, kind >= 0 ? gen::kTrials[kind].id : std::string_view("?"), s.Count(), kNeeded, next < kTrialCount ? std::string(Title(a_town, next)) : std::string("the Dragon Priest"));
		}
		RE::NiPoint3 PlaceAt(const gen::CursePlace& a_p) { return { a_p.x, a_p.y, a_p.z }; }
		RE::NiPoint3 TrialTargetAt(int a_town, int a_kind, RE::PlayerCharacter* a_p, std::string& a_label, bool& a_has);   // (CurseTrials.inl)

		// Where the quest wants you now (in your current world): the altar to choose a trial or hold its circle, the
		// nearest of the dead to kill, the Dragon Priest, a freed city's waiting shout, or from the wilds the nearest held city.
		RE::TESQuest* RiteQuestOf(int a_town)
		{
			return a_town >= 0 && a_town < static_cast<int>(gen::kRiteQuests.size()) ? RE::TESDataHandler::GetSingleton()->LookupForm<RE::TESQuest>(gen::kRiteQuests[a_town], gen::kPlugin) : nullptr;
		}
		// (Noah: the quest marker only for the quest selected in the journal) a city's marks show only while its rite is
		// the active quest; the Echo hunt (no journal quest of its own) only while none of Skyrim's quests is selected
		bool RiteSelected(int a_town)
		{
			auto* q = RiteQuestOf(a_town);
			return q && q->IsActive();
		}
		bool AnyQuestSelected()
		{
			for (auto* q : RE::TESDataHandler::GetSingleton()->GetFormArray<RE::TESQuest>()) {
				if (q && q->IsActive()) return true;
			}
			return false;
		}
		bool ObjectiveTarget(RE::PlayerCharacter* a_player, RE::NiPoint3& a_at, std::string& a_label)
		{
			const int z = g_zone;
			// (the audit: a freed city's quest is completed and can't be selected - its shout and Echo markers never showed)
			if (z >= 0 && !Get(z).freed && !RiteSelected(z)) {
				return false;
			}
			if (z >= 0) {
				const St s = Get(z);
				if (s.freed) {
					const int sh = ShoutOf(z);
					if (sh >= 0 && !Gun::KnowsShout(sh)) {
						if (auto* altar = Shops::Placed(z, 0)) {
							a_at = altar->GetPosition() + RE::NiPoint3{ 0, 0, 200.0f };
							a_label = "Claim " + std::string(gen::kShouts[sh].label);
							return true;
						}
					}
					return Echo::Target(a_player, a_at, a_label);  // its Echo Stone, then the hunt
				}
				const int tr = s.Trial();  // (Noah: the ping stays over the altar - it doesn't chase the dead - save for the places a trial sends you)
				if (tr >= 0 && !Dark(z)) {
					bool has = false;
					const auto at = TrialTargetAt(z, KindOf(z, tr), a_player, a_label, has);
					if (has) { a_at = at; return true; }
				}
				if (Shops::StationTarget(z, a_at)) {
					a_label = s.Boss() ? std::string(BossName(z)) : tr >= 0 ? std::string(Title(z, tr)) : "Take up the trials";
					return true;
				}
				return false;
			}
			// out in the wilds: the nearest discovered city still held, or whose shout waits
			float best = FLT_MAX;
			for (int t = 0; t < static_cast<int>(gen::kTowns.size()); ++t) {
				const St   s = Get(t);
				const int  sh = ShoutOf(t);
				const bool wants = !s.freed || (sh >= 0 && !Gun::KnowsShout(sh));
				RE::NiPoint3 at;
				if (!wants || !(s.freed || RiteSelected(t)) || !Shops::Discovered(t) || !Shops::StationTarget(t, at)) {
					continue;
				}
				if (const float d = at.GetDistance(a_player->GetPosition()); d < best) {
					best = d, a_at = at;
					a_label = std::string(gen::kTowns[t]) + ": " + (s.freed ? std::string("its shout waits") : s.Boss() ? std::string(BossName(t)) : s.Trial() >= 0 ? std::string(Title(t, s.Trial())) : std::string("take up the trials"));
				}
			}
			// stage 2: a wonder's part, the Reliquary - whichever is nearer
			RE::NiPoint3 eat;
			std::string  elabel;
			static float anyT = 0;
			static bool  any = false;
			if ((anyT -= 0.016f) <= 0) anyT = 1.0f, any = AnyQuestSelected();
			if (!any && Echo::Target(a_player, eat, elabel) && eat.GetDistance(a_player->GetPosition()) < best) {
				a_at = eat, a_label = std::move(elabel);
				return true;
			}
			return best < FLT_MAX;
		}

		// The floating runic circle of the Ward of the Tongues: a ring of runes drawn on the ground round the altar
		// (projected to the screen here, drawn by the HUD) and how far the trial has come.
		struct RingState
		{
			bool         on{ false };
			RE::NiPoint3 center{};
			float        radius{ 0 }, frac{ 0 }, flash{ 0 };
			int          seconds{ 0 }, inside{ 0 };
			bool         hold{ false };
			std::string  head, sub;  // (the trials remade) its words: what it asks, and the count
			bool         runes{ true };  // (Noah, 2026-11-24: Lay the Restless to Rest not the old ward's ring of runes) the words only, when false
			int          model{ 0 };     // the world ring's model (its radius as built, tools/trialfx.py), 0: the nearest to radius
		} g_ring;
		// (Noah, Dec 2: trials can be failed - his picks) the trial's progress lost (the Whisper's place stays found: only its count
		// starts over), the altar's light snuffed out and dark until the next night begins, the Trial failed sound and a line on the HUD
		void FailTrial(int a_town, std::string_view a_why)
		{
			St s = Get(a_town);
			const int tr = s.freed ? -1 : s.Trial();
			if (tr < 0 || Dark(a_town)) return;
			const int kind = KindOf(a_town, tr);
			// (Noah, Dec 16: "Retry right away") its progress lost - a hunt keeps what it found (the rot-seals broken, the totems struck,
			// the stones woken, the ravens and wraiths down): only what this run was holding starts over - and the light out for 30 s
			const bool keeps = kind == gen::kTrial_rot || kind == gen::kTrial_totems || kind == gen::kTrial_stones || kind == gen::kTrial_ravens || kind == gen::kTrial_wraiths;
			if (!keeps) s.prog = 0;
			Put(a_town, s);
			if (a_town < 32) g_retry[a_town] = 30.0f;
			ClearRun();
			g_ring.on = false;
			Audio::LoopStop(Audio::kLoopRite, 400);
			Forms::Play(gen::Sound::rite_fail);
			RE::NiPoint3 c{};
			float yaw = 0;
			RE::TESWorldSpace* ws = nullptr;
			if (auto* alt = Shops::Placed(a_town, 0)) Gun::FxBlastSized("dark", alt->GetPosition() + RE::NiPoint3{ 0, 0, 170.0f }, 1.2f);
			else if (Shops::StandFrame(a_town, c, yaw, ws)) Gun::FxBlastSized("dark", c + RE::NiPoint3{ 0, 0, 170.0f }, 1.2f);
			Hud::QuestBanner(Upper(std::string(KTitle(kind))) + " - FAILED   " + std::string(a_why) + " - it begins again in 30 s", 6.0f);
			logger::info("curse: {} trial {} ({}) failed ({})", gen::kTowns[a_town], tr + 1, kind >= 0 ? gen::kTrials[kind].id : std::string_view("?"), a_why);
		}
		// (Noah, 2026-11-24: "make sure the ring for the first quest around the altar is hyper realistic ... anything that is supposed
		// to be glowing or illuminated should look like real light, not a circle in a color") the ring is light lying in the world now,
		// not lines over the screen: tools/trialfx.py's ring, 48 arcs each set down on the ground under it, lit round as the trial fills
		struct WorldRing { RE::ObjectRefHandle ref; int R = 0; RE::NiPoint3 c{}; int lit = -1; bool painted = false, told = false; float groundT = 0, shown = 0, lead = -1, spin = 0; std::unordered_map<RE::BSEffectShaderProperty*, float> base; std::array<bool, 96> blocked{}; } g_wring;
		// (Noah, 2026-11-24: "the souls that come from the enemies for killing trials should be light blue wisps that go into the echo
		// altar's center stone, not a magic effect or a little burst") each of the restless put down sends its soul up out of the body
		// and across to the altar's centre stone on a soft arc - a pale blue wisp with a fading tail - where the stone takes it with a
		// small glow and a chime
		// (Noah, 2026-11-24: "hyper realistic and really refined"; then "Make it like a fireball that's white. So the flames would be
		// falling behind it") the soul is a model in the world - a white fireball, its flames streaming back on the wind of its flight
		// (tools/trialfx.py soul.nif) - not a dot drawn over the screen; the stone takes it with a flash and a ring of light
		// (soul_take.nif), a whisper and a muffled thunk ("Whisper + thunk")
		struct Soul { RE::NiPoint3 a, c, b; float t = 0, dur = 1.5f; RE::ObjectRefHandle ref; bool green = false; };
		struct Taken { RE::NiPoint3 at; float t = 0; };
		std::vector<Soul>  g_souls;
		std::vector<Taken> g_taken;
		RE::NiPoint3 SoulAt(const Soul& a_s, float a_t)
		{
			float u = std::clamp(a_t / a_s.dur, 0.0f, 1.0f);
			u = u * u * (3.0f - 2.0f * u);   // (eases away from the body and into the stone)
			const float v = 1.0f - u;
			return a_s.a * (v * v) + a_s.c * (2.0f * v * u) + a_s.b * (u * u);
		}
		void SendSoul(const RE::NiPoint3& a_from, const RE::NiPoint3& a_stone, bool a_green = false)
		{
			if (g_souls.size() >= 24) return;
			Audio::AtPoint(gen::Sound::sx_soul_fly, a_from, 0.0f, 0.6f);   // (his Sounds tab: the soul flies to the stone)
			Soul so;
			so.a = a_from + RE::NiPoint3{ 0, 0, 70.0f };
			so.b = a_stone;
			const float dist = so.a.GetDistance(so.b);
			const float side = (static_cast<float>(std::rand() % 200) - 100.0f) * 1.2f;
			RE::NiPoint3 dir = so.b - so.a;
			const RE::NiPoint3 across{ -dir.y, dir.x, 0 };
			const float al = std::max(1.0f, std::hypot(across.x, across.y));
			so.c = (so.a + so.b) * 0.5f + RE::NiPoint3{ across.x / al * side, across.y / al * side, 220.0f + dist * 0.18f };
			so.dur = std::clamp(dist / 520.0f, 1.5f, 3.6f);   // (slow enough to follow it with the eye)
			so.green = a_green;   // (Dec 19: the main egg's soul fill - his pick "Green wisp")
			so.ref = Gun::PlaceModel(a_green ? "CurseOfAlduin\\trial\\soul_green.nif" : "CurseOfAlduin\\trial\\soul.nif", so.a);
			g_souls.push_back(so);
		}
		int RingModelFor(float a_r) { return a_r > 1000.0f ? 1400 : a_r > 700.0f ? 750 : 650; }
		// a node's light scaled (each effect shader's own strength under it, kept the first time it is touched)
		void ScaleLight(RE::NiAVObject* a_node, float a_k, std::unordered_map<RE::BSEffectShaderProperty*, float>& a_base)
		{
			if (!a_node) return;
			RE::BSVisit::TraverseScenegraphGeometries(a_node, [&](RE::BSGeometry* g) {
				auto* ep = netimmerse_cast<RE::BSEffectShaderProperty*>(g->GetGeometryRuntimeData().shaderProperty.get());
				if (auto* m = ep ? static_cast<RE::BSEffectShaderMaterial*>(ep->material) : nullptr) {
					auto it = a_base.find(ep);
					if (it == a_base.end()) it = a_base.emplace(ep, m->baseColorScale).first;
					m->baseColorScale = it->second * a_k;
				}
				return RE::BSVisit::BSVisitControl::kContinue;
			});
		}
		// (Noah, Dec 16: Hold the Light - "a 3D 4k floating circle of runic symbols attached to a spectral band that fills up smooth the
		// closer the trial is to being completed") tools/runering.py's ring, floating round the altar and turning slowly; its 96 steps lit
		// round as the trial fills, the one it is passing through faded in by how far into it the trial is; a step where something stands
		// taller than the band (a wall, a house) is hidden rather than cut through it
		void RuneRing(float a_delta)
		{
			auto& W = g_wring;
			constexpr float kBuilt = 700.0f;
			constexpr int kSegs = 96;
			const float sc = std::max(0.05f, g_ring.radius / kBuilt);
			if (!W.ref.get() || W.R != -1 || W.c.GetDistance(g_ring.center) > 40.0f) {
				if (W.ref) Gun::RemoveModel(W.ref);
				W = {};
				W.ref = Gun::PlaceModel("CurseOfAlduin\\trial\\runering.nif", g_ring.center);
				W.R = -1, W.c = g_ring.center;
				logger::info("curse: the ring of runes raised ({:.0f} out)", g_ring.radius);
			}
			auto r = W.ref.get();
			auto* o = r ? r->Get3D() : nullptr;
			if (!o) return;
			W.spin += a_delta * (0.05f + 0.1f * W.shown);   // (faster as it fills)
			Gun::PoseModel(W.ref, W.c, RE::NiPoint3{ std::cos(W.spin), std::sin(W.spin), 0.0f }, sc);
			if ((W.groundT -= a_delta) <= 0) {
				W.groundT = 0.5f;
				for (int i = 0; i < kSegs; ++i) {
					auto* n = o->GetObjectByName(fmt::format("S{:02d}", i));
					if (!n) continue;
					const float a = (i + 0.5f) * 6.2832f / kSegs + W.spin - 1.5708f;   // (the model's +Y faces along the pose's direction)
					const RE::NiPoint3 on = W.c + RE::NiPoint3{ std::cos(a) * g_ring.radius, std::sin(a) * g_ring.radius, 0.0f };
					const auto top = Director::GroundAt({ on.x, on.y, W.c.z + 260.0f * sc }, 400.0f);
					W.blocked[i] = top && *top > W.c.z + 40.0f * sc;
					n->SetAppCulled(W.blocked[i]);
				}
			}
			const float want = std::clamp(g_ring.frac, 0.0f, 1.0f);
			W.shown += (want - W.shown) * std::min(1.0f, a_delta * 2.2f);
			if (std::abs(want - W.shown) < 0.0005f) W.shown = want;
			const float f = W.shown * static_cast<float>(kSegs);
			const int lit = std::clamp(static_cast<int>(f), 0, kSegs);
			const float k = f - static_cast<float>(lit);
			if (lit != W.lit) {
				if (W.lit >= 0 && W.lit < kSegs) ScaleLight(o->GetObjectByName(fmt::format("S{:02d}L", W.lit)), 1.0f, W.base);
				W.lit = lit;
				for (int i = 0; i < kSegs; ++i) {
					if (auto* L = o->GetObjectByName(fmt::format("S{:02d}L", i))) L->SetAppCulled(i > lit || (i == lit && lit >= kSegs));
					if (auto* D = o->GetObjectByName(fmt::format("S{:02d}D", i))) D->SetAppCulled(i < lit);
				}
			}
			if (lit < kSegs) ScaleLight(o->GetObjectByName(fmt::format("S{:02d}L", lit)), std::max(0.02f, k), W.base);
			RE::NiUpdateData ud;
			o->Update(ud);
		}
		void RingWorld(float a_delta)
		{
			auto& W = g_wring;
			if (g_ring.on && g_ring.model == -1) {
				RuneRing(a_delta);
				return;
			}
			if (!g_ring.on || !g_ring.runes) {
				if (W.ref) Gun::RemoveModel(W.ref);
				W = {};
				return;
			}
			if (W.R == -1 && W.ref) Gun::RemoveModel(W.ref), W = {};
			const int R = g_ring.model ? g_ring.model : RingModelFor(g_ring.radius);
			const float sc = std::max(0.05f, g_ring.radius / static_cast<float>(R));
			if (!W.ref.get() || R != W.R || W.c.GetDistance(g_ring.center) > 40.0f) {
				if (W.ref) Gun::RemoveModel(W.ref);
				W = {};
				W.ref = Gun::PlaceModel(fmt::format("CurseOfAlduin\\trial\\ring_{}.nif", R), g_ring.center);
				W.R = R, W.c = g_ring.center;
				logger::info("curse: the altar's ring of light laid down ({} out)", R);
			}
			auto r = W.ref.get();
			auto* o = r ? r->Get3D() : nullptr;
			if (!o) return;
			if (!W.painted) {   // (Noah's workshop pick: Hold the Light's ring in blue)
				W.painted = true;
				if (R == 1400 && *Picks::kHoldPal) Gun::PaintAura(o, Picks::kHoldPal, 1.0f);
			}
			Gun::PoseModel(W.ref, W.c, {}, sc);
			if (!W.told) {   // (what the game made of it, once: where it stands, how far it reaches, whether it is drawn)
				W.told = true;
				int arcs = 0;
				for (int i = 0; i < 96; ++i) arcs += o->GetObjectByName(fmt::format("S{:02d}", i)) ? 1 : 0;
				logger::info("curse: the ring ({}) at ({:.0f},{:.0f},{:.0f}) scale {:.2f}: {} arcs, world bound r {:.0f} at ({:.0f},{:.0f},{:.0f}), culled {}, alpha-culled {}",
					R, o->world.translate.x, o->world.translate.y, o->world.translate.z, sc, arcs, o->worldBound.radius,
					o->worldBound.center.x, o->worldBound.center.y, o->worldBound.center.z, o->GetAppCulled(), r->IsDisabled());
			}
			// (Noah, Dec 5: "the rings cut into the floor and are elevated in some areas above grass breaking the circle. Make the trial
			// area visual a soft blue light ring that doesn't phase through objects") 96 short arcs, each set down on what lies under its
			// middle - the ground, a path, a step - and tilted along the ring to the slope between its two ends, so it lies along the
			// ground unbroken
			constexpr int kSegs = 96;
			// (Dec 5, seen in the game: arcs stood up on a fence and a bridge's rail, others sank, so the ring broke into dashes) every arc
			// now runs exactly between the two points it shares with its neighbours - one unbroken line along the ground - each point on
			// the land, or on a path or step a little over it; where something taller stands on the ring (a fence, a rock, a wall) the
			// arcs touching it go dark rather than cut through it or climb over it
			auto pointAt = [&](float a_ang, bool& a_blocked) {
				const RE::NiPoint3 on = W.c + RE::NiPoint3{ std::cos(a_ang) * g_ring.radius, std::sin(a_ang) * g_ring.radius, 0.0f };
				float land = W.c.z;
				const bool gotLand = RE::TES::GetSingleton()->GetLandHeight(on, land) && std::abs(land - W.c.z) < 500.0f;
				if (!gotLand) land = W.c.z;
				a_blocked = false;
				float z = land;
				if (const auto top = Director::GroundAt({ on.x, on.y, land }, 130.0f); top && std::abs(*top - land) < 400.0f) {   // (from knee-high and a little more: a fence, a rock, a cart - not a roof or branches overhead)
					if (*top > land + 45.0f) a_blocked = true;            // (something stands there, taller than a step)
					else if (*top > land - 25.0f) z = std::max(land, *top);   // (a path, a step: on top of it)
				} else if (!gotLand) {
					if (const auto top2 = Director::GroundAt({ on.x, on.y, W.c.z + 60.0f }, 200.0f); top2 && std::abs(*top2 - W.c.z) < 400.0f) z = *top2;
				}
				return z;
			};
			if ((W.groundT -= a_delta) <= 0) {
				W.groundT = 0.5f;
				const float da = 2.0f * RE::NI_PI / kSegs;
				const float chord = 2.0f * g_ring.radius * std::sin(da * 0.5f);
				std::array<float, kSegs + 1> hz{};
				std::array<bool, kSegs + 1> hb{};
				for (int i = 0; i < kSegs; ++i) { bool bl = false; hz[i] = pointAt(i * da, bl); hb[i] = bl; }
				hz[kSegs] = hz[0], hb[kSegs] = hb[0];
				for (int i = 0; i < kSegs; ++i) {
					auto* n = o->GetObjectByName(fmt::format("S{:02d}", i));
					if (!n) continue;
					bool midBlocked = false;
					(void)pointAt((i + 0.5f) * da, midBlocked);
					W.blocked[i] = hb[i] || hb[i + 1] || midBlocked;
					const float a = (i + 0.5f) * da;
					const float z0 = hz[i], z1 = hz[i + 1];
					n->local.translate = RE::NiPoint3{ std::cos(a) * R, std::sin(a) * R, ((z0 + z1) * 0.5f - W.c.z + 2.0f) / sc };
					// tilted round its outward line by the slope along it (a turn about the radial axis lifts the arc's +tangent end)
					const float th = std::atan2(z1 - z0, std::max(1.0f, chord));
					const float ux = std::cos(a), uy = std::sin(a), c = std::cos(th), sn = std::sin(th), t1 = 1.0f - c;
					RE::NiMatrix3 m;
					m.entry[0][0] = c + ux * ux * t1, m.entry[0][1] = ux * uy * t1, m.entry[0][2] = uy * sn;
					m.entry[1][0] = uy * ux * t1, m.entry[1][1] = c + uy * uy * t1, m.entry[1][2] = -ux * sn;
					m.entry[2][0] = -uy * sn, m.entry[2][1] = ux * sn, m.entry[2][2] = c;
					n->local.rotate = m;
					n->SetAppCulled(W.blocked[i]);
				}
				W.lit = -1;   // (and the light set again below, with the update)
			}
			// the arcs the trial has reached burn; the rest a faint thread. What is shown eases after the trial (no jumps), and the arc it
			// is passing through grows in by how far into it it is (its light only scaled - the shader itself is never touched)
			const float want = std::clamp(g_ring.frac, 0.0f, 1.0f);
			W.shown += (want - W.shown) * std::min(1.0f, a_delta * 2.2f);
			if (std::abs(want - W.shown) < 0.0005f) W.shown = want;
			const float f = W.shown * static_cast<float>(kSegs);
			const int lit = std::clamp(static_cast<int>(f), 0, kSegs);
			const int lead = lit < kSegs ? lit : -1;
			const float k = f - static_cast<float>(lit);
			if (lit != W.lit || lead != static_cast<int>(W.lead)) {
				W.lit = lit;
				for (int i = 0; i < kSegs; ++i) {
					if (auto* L = o->GetObjectByName(fmt::format("S{:02d}L", i))) {
						L->SetAppCulled(i > lit || (i == lit && lead < 0));
						L->local.scale = 1.0f;
					}
					if (auto* D = o->GetObjectByName(fmt::format("S{:02d}D", i))) D->SetAppCulled(i < lit);
				}
				W.lead = static_cast<float>(lead);
			}
			if (lead >= 0) if (auto* L = o->GetObjectByName(fmt::format("S{:02d}L", lead))) L->local.scale = std::max(0.02f, k);
			{
				RE::NiUpdateData ud;
				o->Update(ud);
			}
		}
		void PublishRing(float a_delta)
		{
			g_ring.flash = std::max(0.0f, g_ring.flash - a_delta);
			auto* cam = RE::Main::WorldRootCamera();
			// the souls on their way: flown along their arcs, nose first, the stone taking each
			for (auto it = g_souls.begin(); it != g_souls.end();) {
				it->t += a_delta;
				if (it->t >= it->dur) {
					Gun::RemoveModel(it->ref);
					Gun::QueueFx(it->green ? "CurseOfAlduin\\trial\\soul_take_green.nif" : "CurseOfAlduin\\trial\\soul_take.nif", it->b, 1.0f, 0.0f, 0.8f, false);
					if (!it->green && !Picks::Trial("soul", &it->b)) Audio::Mine(static_cast<gen::Sound>(static_cast<int>(gen::Sound::echo_tone_0) + std::rand() % 6), it->b, 0.55f);   // (the soul's whisper and the stone's thunk: tools/soulsfx.py)
					it = g_souls.erase(it);
					continue;
				}
				const auto at = SoulAt(*it, it->t), ahead = SoulAt(*it, std::min(it->dur, it->t + 0.03f));
				RE::NiPoint3 dir = ahead - at;
				if (dir.Length() < 0.01f) dir = it->b - at;
				Gun::PoseModelFacing(it->ref, at, dir, cam ? cam->world.translate : at + RE::NiPoint3{ 0, -100.0f, 0 }, 1.0f);
				++it;
			}
			RingWorld(a_delta);
			bool  labelOn = false;
			float lx = 0, ly = 0;
			if (g_ring.on && cam) {  // (Noah: the words stay put over the altar)
				float zc = 0;
				cam->WorldPtToScreenPt3(g_ring.center + RE::NiPoint3{ 0, 0, 330.0f }, lx, ly, zc, 1e-5f);
				ly = 1.0f - ly;
				labelOn = zc > 0.0f;
			}
			std::scoped_lock l(Hud::Lock());
			auto& h = Hud::Edit();
			h.ringLabelOn = labelOn, h.ringLabelX = lx, h.ringLabelY = ly;
			h.ringOn = g_ring.on;   // (its words only: the ring itself is in the world - RingWorld)
			h.ringFrac = g_ring.frac;
			h.ringFlash = g_ring.flash;
			h.ringSeconds = g_ring.seconds;
			h.ringInside = g_ring.inside;
			h.ringHold = g_ring.hold;
			h.ringHead = g_ring.head, h.ringSub = g_ring.sub;
		}

		void PublishObjective(RE::PlayerCharacter* a_player)
		{
			RE::NiPoint3 at;
			std::string  label;
			const bool   on = ObjectiveTarget(a_player, at, label);
			float        x = 0, y = 0, zc = 0;
			bool         front = false;
			if (on) {
				if (auto* cam = RE::Main::WorldRootCamera()) {
					cam->WorldPtToScreenPt3(at, x, y, zc, 1e-5f);
					front = zc > 0.0f;
					y = 1.0f - y;  // (Skyrim's screen y runs up)
				}
			}
			std::scoped_lock l(Hud::Lock());
			auto& h = Hud::Edit();
			h.objOn = on;
			h.objFront = front;
			h.objX = x, h.objY = y;
			h.objDist = on ? at.GetDistance(a_player->GetPosition()) : 0.0f;
			h.objAng = on ? std::atan2(at.x - a_player->GetPosition().x, at.y - a_player->GetPosition().y) : 0.0f;
			h.objLabel = label;
			h.objWorldOn = on, h.objWorld = { at.x, at.y, at.z };
		}

		void PublishTrial(Hud::State& h, int a_zone, const St& s, int a_kind, bool a_here, const RE::NiPoint3& a_c, RE::PlayerCharacter* a_p);   // (CurseTrials.inl)
		bool TrialOwns(RE::TESObjectREFR* a_r);   // (CurseTrials.inl: a piece of the trial under way)
		// The trial under way, as a slim line under the compass at night (its count and its clock)
		void Publish(int a_zone, bool a_night)
		{
			auto* player = RE::PlayerCharacter::GetSingleton();
			std::scoped_lock l(Hud::Lock());
			auto& h = Hud::Edit();
			h.questCity.clear(), h.questTitle.clear(), h.questGoal.clear(), h.questSub.clear(), h.sanctuary.clear();
			h.questFrac = 0, h.questTimer = -1, h.questWarn = false;
			if (a_zone < 0) {
				Echo::Strip(h.questTitle, h.questGoal, h.questFrac);  // out in the wilds: a hunt for a wonder's part
				return;
			}
			if (Eggs::Strip(h.questTitle, h.questGoal, h.questFrac, h.questTimer)) return;  // a wonder's secret, its step here
			const St s = Get(a_zone);
			if (s.freed) {
				if (a_night) {
					h.sanctuary = Upper(std::string(gen::kTowns[a_zone]));
				}
				return;
			}
			if (!a_night || (s.Trial() < 0 && !s.Boss())) {
				return;
			}
			h.questCity = Upper(std::string(gen::kTowns[a_zone]));
			h.questStep = s.Count();
			if (s.Boss()) {
				h.questTitle = "THE DRAGON PRIEST";
				// (Noah: "the Dragon Priest never spawned at the end of my night") it only wakes once the story reaches Bleak
				// Falls Barrow - now it says so, wherever it waits
				h.questGoal = Director::PriestHold() ? "Slay " + std::string(BossName(a_zone)) : std::string(BossName(a_zone)) + (Director::Fighting() ? " rises when the night's last wave falls" : " rises at the end of the next night");
				h.questWarn = false;
				return;
			}
			const int tr = s.Trial(), kind = KindOf(a_zone, tr);
			h.questTitle = Upper(std::string(KTitle(kind)));
			if (Dark(a_zone)) {   // (Noah, Dec 16: a failed trial - "Retry right away")
				h.questGoal = fmt::format("Failed - it begins again in {} s", static_cast<int>(std::ceil(g_retry[a_zone])));
				h.questWarn = true;
				return;
			}
			RE::NiPoint3 c{};
			float yaw = 0;
			RE::TESWorldSpace* ws = nullptr;
			const bool here = player && Shops::StandFrame(a_zone, c, yaw, ws) && ws == player->GetWorldspace();
			PublishTrial(h, a_zone, s, kind, here, c, player);
		}

		// ---- (Noah, 2026-11-23) the four trials, run each frame in the city whose trial is under way
		// a static of ours placed at a point, or nothing
		RE::ObjectRefHandle PlaceStat(RE::PlayerCharacter* a_p, std::uint32_t a_id, const RE::NiPoint3& a_at, float a_scale, float a_yaw)
		{
			auto* base = Forms::Ours(a_id);
			auto  ref = base ? a_p->PlaceObjectAtMe(base, false) : nullptr;
			if (!ref) return {};
			ref->SetPosition(a_at);
			ref->SetAngle({ 0.0f, 0.0f, a_yaw });
			ref->SetScale(a_scale);
			return ref->CreateRefHandle();
		}
		// statics never move by their angle while loaded: their 3D node is turned (and bobbed) directly, as the altar's own stones
		void TurnNode(const RE::ObjectRefHandle& h, float a_ang, float a_bob)
		{
			auto r = h.get();
			if (!r || !r->Is3DLoaded()) return;
			auto* node = r->Get3D() ? r->Get3D()->AsNode() : nullptr;
			if (!node) return;
			node->local.rotate.SetEulerAnglesXYZ(0.0f, 0.0f, -a_ang);
			node->local.translate.z = r->GetPosition().z + std::sin(a_ang * 1.7f) * a_bob;
			RE::NiUpdateData ud;
			node->Update(ud);
		}
		// (placed pieces are kept in the save, but a load forgets them) the trials' stones and seals left from before - away from the
		// altar's own (its dressing uses the same stones) and not ours now - are cleared from round you every few seconds
		void SweepStrays(RE::PlayerCharacter* a_p, const RE::NiPoint3& a_altar)
		{
			std::vector<RE::TESBoundObject*> bases;
			for (auto id : gen::kPillarRock) bases.push_back(Forms::Ours(id));
			bases.push_back(Forms::Ours(gen::kFreedRunes));
			bases.push_back(Forms::Ours(gen::kHeartStone));
			auto mine = [&](RE::TESObjectREFR* r) { return TrialOwns(r); };
			std::vector<RE::TESObjectREFR*> stray;
			RE::TES::GetSingleton()->ForEachReferenceInRange(a_p, 12000.0f, [&](RE::TESObjectREFR* r) {
				if (r && !r->IsDisabled() && (r->GetFormID() >> 24) == 0xFF && std::find(bases.begin(), bases.end(), r->GetBaseObject()) != bases.end() &&
					r->GetPosition().GetDistance(a_altar) > 450.0f && !mine(r)) {
					stray.push_back(r);
				}
				return RE::BSContainer::ForEachResult::kContinue;
			});
			for (auto* r : stray) r->Disable(), r->SetDelete(true);
			if (!stray.empty()) logger::info("curse: {} stray trial stones cleared", stray.size());
		}

#include "CurseTrials.inl"
#include "CurseMain.inl"
	}

	namespace Curse
	{
		bool SpotClear(const RE::NiPoint3& a_floor, float a_rad, float a_high) { return ClearSpot(RE::TES::GetSingleton()->GetCell(a_floor), a_floor, a_rad, a_high); }

		int  ZoneTown() { return g_zone; }
		// (Dec 19) the main story egg (CurseMain.inl)
		std::vector<std::pair<std::string, std::string>> MainWhispers() { return MGlob(gen::kMainEgg) ? MainWhisperCards() : std::vector<std::pair<std::string, std::string>>{}; }
		bool  MainEchoCalled() { return MBit(kMSouls); }
		bool  MainHallOpen() { return MGlob(gen::kMainEgg) && HallCalled(); }
		bool SimonOn(int a_town) { return g_simon.town == a_town || g_simon.winGlow > 0; }
		float SimonGlow(int a_town, int a_piece)
		{
			const auto& S = g_simon;
			if (a_piece == 1) return 1.0f + (S.town == -1 && S.winGlow > 0 ? S.winGlow : 0.0f) * 1.2f;
			if (S.town != a_town || a_piece < 2 || a_piece > 7) return 1.0f;
			const int q = a_piece - 2;
			return 1.0f + (S.lit == q ? 2.6f : 0.0f) + S.hit[q] * 1.8f;
		}
		bool SoulFillDue() { return MBit(kMDials) && !MBit(kMSouls); }
		void MainDev(std::string_view a_cmd, std::string_view a_arg)
		{
			const int n = a_arg.empty() ? -1 : std::atoi(std::string(a_arg).c_str());
			if (a_cmd == "mainstate") {
				logger::info("main: bits {:#x} dials {:#x} seed {} answers {} {} {} {} (pos {} {} {} {})", MRead(gen::kMainEgg), MRead(gen::kMainDials), MRead(gen::kMainSeed),
					DialAnswer(0), DialAnswer(1), DialAnswer(2), DialAnswer(3), DialPos(0), DialPos(1), DialPos(2), DialPos(3));
			} else if (a_cmd == "mainset" && n >= 0 && n < 24) {
				MSet(n);
				logger::info("main: dev - bit {} set", n);
			} else if (a_cmd == "mainreset") {
				MWrite(gen::kMainEgg, 0), MWrite(gen::kMainDials, 0);
				logger::info("main: dev - reset");
			} else if (a_cmd == "mainto") {   // (Dec 20 tests) mainto <bell|summit|glyph0-4|dial0-3|skull0-2>: to that place, if it's in Tamriel
				const std::string a(a_arg);
				const MSite* st = a == "bell" ? &kBellSite : a == "summit" ? &kSummit : nullptr;
				if (a.rfind("glyph", 0) == 0) st = &kGlyphSite[std::clamp(std::atoi(a.c_str() + 5), 0, 4)];
				if (a.rfind("dial", 0) == 0) st = &kDialSite[std::clamp(std::atoi(a.c_str() + 4), 0, 3)];
				if (a.rfind("skull", 0) == 0) st = &kSkullSite[std::clamp(std::atoi(a.c_str() + 5), 0, 2)];
				auto* p = RE::PlayerCharacter::GetSingleton();
				if (st && p && st->world == kWTamriel && InWorld(p, kWTamriel)) {
					RE::NiPoint3 at = SiteAt(*st) + RE::NiPoint3{ 0, -300.0f, 300.0f };
					RE::NiPoint3 look = SiteAt(*st);
					std::optional<RE::NiPoint3> piece;   // (the piece itself, once it is set out: stood 2.5 m from it on open ground, facing it)
					if (a == "bell" && g_bell.bell.placed) piece = g_bell.bell.at + RE::NiPoint3{ 0, 0, 180.0f };
					if (a.rfind("glyph", 0) == 0) if (auto& P = g_glyph[std::clamp(std::atoi(a.c_str() + 5), 0, 4)]; P.placed) piece = P.at;
					if (a.rfind("dial", 0) == 0) if (auto& D = g_dial[std::clamp(std::atoi(a.c_str() + 4), 0, 3)]; D.placed) piece = D.at + RE::NiPoint3{ 0, 0, 67.0f };
					if (a.rfind("skull", 0) == 0) if (auto& P = g_skull[std::clamp(std::atoi(a.c_str() + 5), 0, 2)]; P.placed) piece = P.at;
					if (piece) {
						look = *piece;
						RE::NiPoint3 foot{ piece->x, piece->y, piece->z - 260.0f };
						at = foot + RE::NiPoint3{ 0, -250.0f, 0 };
						if (const auto g = ClearNear(foot, 200.0f, 450.0f)) at = *g;
					}
					p->SetPosition(at, true);
					const RE::NiPoint3 eye = at + RE::NiPoint3{ 0, 0, 120.0f }, v = look - eye;   // (facing it)
					p->SetAngle({ -std::atan2(v.z, std::hypot(v.x, v.y)), 0.0f, std::atan2(v.x, v.y) });
				}
				logger::info("main: dev - to {} ({})", a, st ? st->name : "no such place");
			} else if (a_cmd == "maindials") {
				for (int d = 0; d < 4; ++d) SetDialPos(d, DialAnswer(d));
				logger::info("main: dev - the dials set to their answers");
			}
		}
		int ClaimableShout(int a_town)
		{
			const int sh = a_town >= 0 ? ShoutOf(a_town) : -1;
			// (Noah: "when I freed the altar I didn't see an option to retrieve the shout") no story gate: a freed city's shout waits at its altar at once
			return sh >= 0 && Get(a_town).freed && !Gun::KnowsShout(sh) ? sh : -1;
		}
		bool  SafeHere(RE::PlayerCharacter*) { return g_zone >= 0 && Get(g_zone).freed; }
		float SpawnBoost() { return TrialSpawnBoost(); }  // (Dec 16: the Blood Moon trial's swarm)
		int   Steps(int a_town) { return a_town >= 0 && a_town < static_cast<int>(gen::kCurseCities.size()) ? Step(a_town) : 0; }

		void StartTrial(int a_town, int a_trial);
		// (the Tester's Kit: "start any of the 4 trials at the nearest altar") the city you're in: the trials before it counted done,
		// that one taken up now - whatever the story says
		void DevTrial(int a_trial)
		{
			const int z = ZoneTown();
			if (z < 0) { Hud::Banner("Stand in one of the ten cities for its Echo Altar's trials", 3.0f); return; }
			if (a_trial < 0 || a_trial >= kKinds) return;
			// (Dec 16: the pool) that kind made the city's first trial (swapped with the slot that held it), the rest kept
			auto d = DrawFor(z);
			if (const auto it = std::find(d.begin(), d.end(), a_trial); it != d.end()) std::swap(*it, d[0]);
			else d[0] = a_trial;
			GlobSet(gen::kCurseDrawGlobals[z], 1 + d[0] + 12 * d[1] + 144 * d[2] + 1728 * d[3]);
			St s;
			s.done = 0, s.active = 0, s.prog = 0;
			Put(z, s);
			ClearRun();
			g_retry[z] = 0;   // (Dec 4, the city tests: a trial failed earlier this night left the altar dark - the kit's trial never woke)
			g_testerForce = true;
			StartTrial(z, 0);
			g_testerForce = false;
			logger::info("tester: {} - trial {} taken up", gen::kTowns[z], gen::kTrials[a_trial].id);
		}
		// (Dec 4, Noah: "test each city to make sure the trials, echo altar and tablet locations are good") every spot of the city you
		// stand in, measured: the floor under it (and how far that is from the sheet's height), the nearest walkable ground (how far
		// the trial would slide it), what hangs over it (a roof or beam the seal or the ring would cut through - Riverwood's inn) and
		// how many of eight sides a wall closes within 1.5 m. One log line a spot: "spotcheck: <town> <spot> ..."
		void DevSpotCheck()
		{
			auto* p = RE::PlayerCharacter::GetSingleton();
			const int z = ZoneTown();
			auto* cell = p ? p->GetParentCell() : nullptr;
			if (!p || z < 0 || !cell) { logger::info("spotcheck: stand in one of the ten cities"); return; }
			auto* world = cell->GetbhkWorld();
			const float s = RE::bhkWorld::GetWorldScale();
			auto ray = [&](const RE::NiPoint3& a, const RE::NiPoint3& b) -> std::optional<float> {   // how far along a->b something solid is
				if (!world) return std::nullopt;
				RE::bhkPickData pick;
				pick.rayInput.from = RE::hkVector4(a * s);
				pick.rayInput.to = RE::hkVector4(b * s);
				pick.rayInput.filterInfo.SetCollisionLayer(RE::COL_LAYER::kLOS);
				{
					RE::BSReadLockGuard lock(world->worldLock);
					world->PickObject(pick);
				}
				if (!pick.rayOutput.HasHit()) return std::nullopt;
				return a.GetDistance(b) * pick.rayOutput.hitFraction;
			};
			auto check = [&](const std::string& a_name, RE::NiPoint3 a_at) {
				const float away = std::hypot(a_at.x - p->GetPosition().x, a_at.y - p->GetPosition().y);
				// measured where the game itself sets it: the sheet's spot slid onto the nearest walkable ground (Walkable), and the
				// floor there by a ray from just over it (never from high above: a roof or a tree over the spot would be taken for it)
				const auto walk = Walkable(p, a_at, 350.0f);
				const RE::NiPoint3 at = walk ? *walk : a_at;
				const float slide = walk ? std::hypot(walk->x - a_at.x, walk->y - a_at.y) : -1.0f;
				const auto down = ray(at + RE::NiPoint3{ 0, 0, 80.0f }, at - RE::NiPoint3{ 0, 0, 600.0f });
				if (!down) { logger::info("spotcheck: {} {} - no floor found ({:.0f} away: not loaded?)", gen::kTowns[z], a_name, away); return; }
				RE::NiPoint3 f = at;
				f.z = at.z + 80.0f - *down;
				const auto up = ray(f + RE::NiPoint3{ 0, 0, 20.0f }, f + RE::NiPoint3{ 0, 0, 600.0f });
				int walls = 0;
				for (int k = 0; k < 8; ++k) {
					const float a = 6.2832f * k / 8.0f;
					const RE::NiPoint3 mid = f + RE::NiPoint3{ 0, 0, 120.0f };
					walls += ray(mid, mid + RE::NiPoint3{ std::cos(a) * 150.0f, std::sin(a) * 150.0f, 0 }).has_value();
				}
				std::string moved;
				if (a_name.rfind("seal", 0) == 0) {
					if (const auto open = OpenGroundNear(cell, at)) moved = fmt::format(" | NO ROOM - the seal goes {:.0f} away to ({:.0f},{:.0f},{:.0f})", open->GetDistance(at), open->x, open->y, open->z);
					else if (const auto rm = RoomAt(cell, at); rm && !Roomy(*rm)) moved = " | NO ROOM - and no open ground within 7 m";
				}
				logger::info("spotcheck: {} {} - set at ({:.0f},{:.0f},{:.0f}), {} | floor {:+.0f} from the sheet | overhead {} | walls {}/8 within 1.5 m | {:.0f} from you{}",
					gen::kTowns[z], a_name, f.x, f.y, f.z, slide < 0 ? std::string("no walkable ground within 3.5 m") : fmt::format("slid {:.0f} onto walkable ground", slide),
					f.z - a_at.z, up ? fmt::format("something {:.0f} up", *up + 20.0f) : std::string("open sky"), walls, away, moved);
			};
			const auto& c = gen::kCurseCities[z];
			check(fmt::format("place '{}'", c.whisper.place), PlaceAt(c.whisper));
			for (int i = 0; i < 3; ++i) check(fmt::format("seal '{}'", c.seals[i].place), PlaceAt(c.seals[i]));
			RE::NiPoint3 st;
			float yaw = 0;
			RE::TESWorldSpace* ws = nullptr;
			if (Shops::StandFrame(z, st, yaw, ws)) check(ws == p->GetWorldspace() ? "altar stand" : "altar stand (another worldspace)", st);
			for (const auto& l : gen::kLocations) {
				if (l.town == z && l.fixed) check("tablet", { l.x, l.y, l.z });
			}
		}
		// (Noah, Dec 5: "go through all of the trial locations for the trials after the first one and place them in more convenient places
		// for combat instead of right in front of a door or porch") open ground for a fight near a place: on the same level, flat, clear
		// sky over it, open to every side for 5 m, no door within 6 m, reachable on foot from the place - the best of them, about 5-9 m
		// out from it; a_which 0 the whisper's place, 1..3 the seals (log: openspot:)
		void DevOpenSpot(int a_which)
		{
			auto* p = RE::PlayerCharacter::GetSingleton();
			const int z = ZoneTown();
			auto* cell = p ? p->GetParentCell() : nullptr;
			static int takenTown = -1;
			static std::vector<RE::NiPoint3> taken;
			if (a_which < 0) { taken.clear(); logger::info("openspot: the chosen spots forgotten"); return; }
			if (!p || z < 0 || !cell || a_which > 3) { logger::info("openspot: stand in one of the ten cities"); return; }
			if (takenTown != z) takenTown = z, taken.clear();
			const auto& c = gen::kCurseCities[z];
			const RE::NiPoint3 at0 = a_which == 0 ? PlaceAt(c.whisper) : PlaceAt(c.seals[a_which - 1]);
			const std::string name = a_which == 0 ? std::string(c.whisper.place) : std::string(c.seals[a_which - 1].place);
			// (the spot's own floor: from a little over the sheet's height, down)
			auto here = RoomAt(cell, at0 + RE::NiPoint3{ 0, 0, 40.0f });
			if (float land = 0; here && RE::TES::GetSingleton()->GetLandHeight(at0, land) && here->floor.z - land > 20.0f && here->floor.z - land < 300.0f) here->floor.z = land;   // (a porch's spot: the street under it)
			if (!here) { logger::info("openspot: {} {} '{}' - not loaded ({:.0f} away)", gen::kTowns[z], a_which, name, at0.GetDistance(p->GetPosition())); return; }
			std::vector<RE::NiPoint3> doors;
			RE::TES::GetSingleton()->ForEachReferenceInRange(p, 6000.0f, [&](RE::TESObjectREFR* r) {
				auto* b = r ? r->GetBaseObject() : nullptr;
				if (b && b->Is(RE::FormType::Door) && r->GetPosition().GetDistance(at0) < 2600.0f) doors.push_back(r->GetPosition());
				return RE::BSContainer::ForEachResult::kContinue;
			});
			struct Best { RE::NiPoint3 at; float score = -1e9f; int open = 0; float door = 0, flat = 0; int pass = 0; };
			Best best;
			int tried = 0;
			// three passes, each asking a little less: a wide open yard first; then a smaller one; then any clear ground near it
			struct Ask { float apart, door, flat; int open; float up; };
			static constexpr Ask kAsk[3] = { { 1000.0f, 600.0f, 110.0f, 13, 700.0f }, { 750.0f, 420.0f, 150.0f, 11, 450.0f }, { 550.0f, 300.0f, 190.0f, 9, 320.0f } };
			for (int pass = 0; pass < 3 && best.score < -1e8f; ++pass) {
				const auto& A = kAsk[pass];
				for (float rad = 200.0f; rad <= 1300.0f; rad += 75.0f) {
					for (int k = 0; k < 24; ++k) {
						const float ang = 6.2832f * (k + 0.5f * (static_cast<int>(rad / 75.0f) % 2)) / 24.0f;
						const RE::NiPoint3 q{ at0.x + std::cos(ang) * rad, at0.y + std::sin(ang) * rad, here->floor.z + 150.0f };
						const auto r = RoomAt(cell, q);
						++tried;
						if (!r || std::abs(r->floor.z - here->floor.z) > 260.0f || r->up < A.up || r->walls > 0) continue;
						// (on the ground itself - never a roof, a porch or a cart, which are as open to the sky: the land under it, or where
						// a city is built over the land - Markarth, Riften - no higher than the place's own street)
						if (float land = 0; RE::TES::GetSingleton()->GetLandHeight(r->floor, land) && std::abs(r->floor.z - land) < 400.0f) {
							if (std::abs(r->floor.z - land) > 50.0f) continue;
						} else if (r->floor.z > here->floor.z + 40.0f) continue;
						if (std::any_of(taken.begin(), taken.end(), [&](const RE::NiPoint3& t) { return std::hypot(t.x - r->floor.x, t.y - r->floor.y) < A.apart; })) continue;
						float dd = 1e9f;
						for (const auto& d : doors) dd = std::min(dd, std::hypot(d.x - r->floor.x, d.y - r->floor.y));
						if (dd < A.door) continue;
						int open = 0;
						const RE::NiPoint3 mid = r->floor + RE::NiPoint3{ 0, 0, 110.0f };
						for (int j = 0; j < 16; ++j) {
							const float b = 6.2832f * j / 16.0f;
							open += !RayHit(cell, mid, mid + RE::NiPoint3{ std::cos(b) * 500.0f, std::sin(b) * 500.0f, 0 }).has_value();
						}
						if (open < A.open) continue;
						float flat = 0;
						bool  ok = true;
						for (int j = 0; j < 8 && ok; ++j) {
							const float b = 6.2832f * j / 8.0f;
							const auto rr = RoomAt(cell, r->floor + RE::NiPoint3{ std::cos(b) * 320.0f, std::sin(b) * 320.0f, 60.0f });
							if (!rr) { ok = false; break; }
							flat = std::max(flat, std::abs(rr->floor.z - r->floor.z));
						}
						if (!ok || flat > A.flat) continue;
						// (reachable on foot from the place: nothing solid on the straight way there, knee to head high)
						if (pass < 2 && RayHit(cell, here->floor + RE::NiPoint3{ 0, 0, 140.0f }, r->floor + RE::NiPoint3{ 0, 0, 140.0f })) continue;   // (over a porch's rail; the last pass asks only for the ground itself)
						const float away = std::hypot(r->floor.x - at0.x, r->floor.y - at0.y);
						const float score = open * 3.0f - flat / 20.0f - std::abs(away - 600.0f) / 120.0f + std::min(dd, 1500.0f) / 300.0f;
						if (score > best.score) best = { r->floor, score, open, dd, flat, pass };
					}
				}
			}
			if (best.score < -1e8f) { logger::info("openspot: {} {} '{}' - none found ({} tried)", gen::kTowns[z], a_which, name, tried); return; }
			taken.push_back(best.at);
			logger::info("openspot: {} {} '{}' -> ({:.0f},{:.0f},{:.0f}) {:.0f} from it, open {}/16, flat {:.0f}, door {:.0f} away, pass {} ({} tried)",
				gen::kTowns[z], a_which, name, best.at.x, best.at.y, best.at.z, std::hypot(best.at.x - at0.x, best.at.y - at0.y), best.open, best.flat, best.door, best.pass + 1, tried);
		}
		// (Dec 4: the trial ring still not seen in the game) what the game holds of the ring's model, shape by shape: drawn or culled,
		// its shader's flags and material, its textures loaded, its alpha, where it is
		void DevRingDiag()
		{
			auto r = g_wring.ref.get();
			auto* o = r ? r->Get3D() : nullptr;
			if (!o) { logger::info("ringdiag: no ring in the world (trial ring on {})", g_ring.on); return; }
			const auto* rt = o->GetRTTI();
			logger::info("ringdiag: root '{}' {} fade {} parent '{}' world ({:.0f},{:.0f},{:.0f}) scale {:.2f} disabled {} culled {} hidden {}", o->name.c_str(), rt ? rt->GetName() : "?",
				o->AsFadeNode() ? o->AsFadeNode()->GetRuntimeData().currentFade : -1.0f, o->parent ? o->parent->name.c_str() : "-",
				o->world.translate.x, o->world.translate.y, o->world.translate.z, o->world.scale, r->IsDisabled(), o->GetAppCulled(), o->GetFlags().any(RE::NiAVObject::Flag::kHidden));
			int n = 0;
			RE::BSVisit::TraverseScenegraphGeometries(o, [&](RE::BSGeometry* g) {
				if (n++ > 14) return RE::BSVisit::BSVisitControl::kStop;
				std::string chain;
				for (auto* q = g->parent; q && q != o; q = q->parent) chain += std::string(q->name.c_str()) + (q->GetAppCulled() ? "(culled)" : "") + "<";
				auto& rd = g->GetGeometryRuntimeData();
				auto* ep = netimmerse_cast<RE::BSEffectShaderProperty*>(rd.shaderProperty.get());
				auto* m = ep ? static_cast<RE::BSEffectShaderMaterial*>(ep->material) : nullptr;
				const auto& b = g->worldBound;
				logger::info("ringdiag: '{}' under {} culled {} | alpha {} flags {:04X} | shader {} flags {:016X} | base ({:.2f},{:.2f},{:.2f},{:.2f}) x{:.2f} tex {} '{}' pal {} '{}' falloff {:.2f}..{:.2f} soft {:.1f} | render {} | bound ({:.0f},{:.0f},{:.0f}) r {:.0f}",
					g->name.c_str(), chain, g->GetAppCulled(), rd.alphaProperty ? "yes" : "no", rd.alphaProperty ? rd.alphaProperty->alphaFlags : 0,
					ep ? "effect" : (rd.shaderProperty ? "other" : "none"), rd.shaderProperty ? rd.shaderProperty->flags.underlying() : 0,
					m ? m->baseColor.red : 0.0f, m ? m->baseColor.green : 0.0f, m ? m->baseColor.blue : 0.0f, m ? m->baseColor.alpha : 0.0f, m ? m->baseColorScale : 0.0f,
					m && m->sourceTexture ? "loaded" : "NONE", m && m->sourceTexture ? m->sourceTexture->name.c_str() : "", m && m->greyscaleTexture ? "loaded" : "NONE",
					m && m->greyscaleTexture ? m->greyscaleTexture->name.c_str() : "", m ? m->falloffStartOpacity : 0.0f, m ? m->falloffStopOpacity : 0.0f, m ? m->softFalloffDepth : 0.0f,
					rd.rendererData ? "yes" : "NO", b.center.x, b.center.y, b.center.z, b.radius);
				return RE::BSVisit::BSVisitControl::kContinue;
			});
		}
		// (the Tester's Kit, Dec 2) the trial taken up in the city you're in failed now, as its own rule would fail it
		void DevFailTrial()
		{
			const int z = ZoneTown();
			if (z < 0) { Hud::Banner("Stand in one of the ten cities with a trial taken up", 3.0f); return; }
			FailTrial(z, "failed from the Tester's Kit");
			logger::info("tester: {} - its trial failed", gen::kTowns[z]);
		}
		void StartTrial(int a_town, int a_trial)
		{
			if (a_town < 0 || a_town >= static_cast<int>(gen::kCurseCities.size()) || a_trial < 0 || a_trial >= kTrialCount) {
				return;
			}
			St s = Get(a_town);
			const int kind = KindOf(a_town, a_trial);
			const std::string title(KTitle(kind));
			if (s.freed) {
				Hud::QuestBanner("The Echo Altar of " + std::string(gen::kTowns[a_town]) + " is awake", 2.5f);
				return;
			}
			if ((s.done >> a_trial) & 1) {
				Hud::QuestBanner(title + " is done", 2.5f);
				return;
			}
			if (std::string why; !g_testerForce && !Story::TrialsOpen(a_town, &why)) {
				Hud::Banner(why.empty() ? std::string("The altar sleeps until the story moves on") : why, 4.0f);
				return;
			}
			if (s.Boss() || s.Count() >= kNeeded) {
				Hud::Banner("The three trials are done - " + std::string(BossName(a_town)) + " must fall", 3.0f);
				return;
			}
			if (s.Trial() == a_trial && Dark(a_town)) {
				Hud::QuestBanner(title + fmt::format(" failed - it begins again in {} s", static_cast<int>(std::ceil(g_retry[a_town]))), 3.0f);
				return;
			}
			if (s.Trial() == a_trial) {
				Hud::QuestBanner(title + " is under way", 2.5f);
				return;
			}
			// (Noah: "fixed order") only the first not yet won can be taken up
			if (const int next = NextTrial(s); a_trial != next) {
				Hud::Banner("First: " + std::string(Title(a_town, next)), 3.0f);
				return;
			}
			s.active = a_trial + 1, s.prog = 0;
			Put(a_town, s);
			ClearRun();
			if (!Picks::Trial("start")) Forms::Play(gen::Sound::quest_start);
			Hud::QuestBanner(Upper(title) + ": " + Ask(kind) + (Director::Fighting() ? "" : " (at night)"), 6.0f);
			logger::info("curse: {} trial {} ({}) taken up (difficulty {})", gen::kTowns[a_town], a_trial + 1, kind >= 0 ? gen::kTrials[kind].id : std::string_view("?"), Diff());
		}

		AltarView Altar(int a_town)
		{
			AltarView v;
			if (a_town < 0 || a_town >= static_cast<int>(gen::kCurseCities.size())) {
				return v;
			}
			const St s = Get(a_town);
			v.on = !s.freed;
			v.done = s.done, v.active = s.active, v.next = NextTrial(s);
			for (int i = 0; i < kTrialCount; ++i) {
				const int k = KindOf(a_town, i);
				v.desc[i] = Ask(k, a_town);
				v.title[i] = std::string(KTitle(k));
				v.kind[i] = k;
			}
			v.boss = std::string(BossName(a_town));
			v.bossLine = s.Boss() ? std::string(Director::ChampionActive(a_town) ? "Out in the city - slay it to wake the altar" : "Called by the three trials - it comes for you at night") : fmt::format("Comes when the three trials are won ({} of {})", s.Count(), kNeeded);
			return v;
		}

		void NoteHit(RE::FormID a_target, bool a_melee)
		{
			const auto now = std::chrono::steady_clock::now();
			if (g_lastBlow.size() > 256) {
				std::erase_if(g_lastBlow, [&](const auto& e) { return now - e.second.first > std::chrono::seconds(30); });
			}
			g_lastBlow[a_target] = { now, a_melee };
		}

		void Reset()
		{
			ClearRun();
			g_zone = -1, g_zoneTimer = 0, g_normDelay = 3.0f;
			g_journalFresh = true, g_marker = {};
			g_lastBlow.clear();
		}

		void OnUndeadDeath(RE::Actor* a_actor)
		{
			Echo::OnUndeadDeath(a_actor);  // (a barrow that wants the dead: stage 2's hunt)
			Eggs::OnUndeadDeath(a_actor);  // (a hidden quest's marked ground)
			FillDeath(a_actor);            // (Dec 19: the main egg's soul fill on the Throat)
			if (!a_actor || !Director::Fighting() || g_zone < 0) {
				return;
			}
			const int z = g_zone;
			if (Dark(z)) return;   // (a failed trial: the altar's light is out for a moment)
			const St s = Get(z);
			const int tr = s.freed ? -1 : s.Trial();
			if (tr >= 0) TrialDeath(z, KindOf(z, tr), a_actor);
		}

		std::string TrialTitle(int a_kind) { return std::string(KTitle(a_kind)); }
		int         TrialKinds() { return kKinds; }
		// (Dec 16: The Altar's Challenge) what made each kill: 0 summon, 1 Destruction spell, 2 alchemy, 3 blade
		void        OnClassKill(int a_how, int, float)
		{
			if (!Director::Fighting() || g_zone < 0 || Dark(g_zone)) return;
			const St s = Get(g_zone);
			const int tr = s.freed ? -1 : s.Trial();
			if (tr >= 0 && KindOf(g_zone, tr) == gen::kTrial_challenge) ChallengeKill(g_zone, a_how);
		}
		void        OnHurt() { TrialHurt(); }

		// the night's waves (Director): each wave begun is counted (the old trials counted whole waves; none do now)
		void OnWave(bool a_cleared)
		{
			if (!a_cleared) ++g_waveSerial;
		}

		void OnBossSlain() {}  // (the old Herald: the Dragon Priests are the cities' champions now)

		// (Noah: killing the Dragon Priest freed the shrine at once - it isn't freed until every wave of that night is slain)
		// the Jarl's fall is held; the city is freed the moment the night's last wave falls (OnNightCleared)
		int g_pendingLift = -1;
		void OnChampionSlain(int a_town)
		{
			if (a_town >= 0 && Get(a_town).Boss()) {
				Forms::Play(gen::Sound::quest_step);
				g_pendingLift = a_town;
				Forms::Play(gen::Sound::sx_priest_slain);   // (his Sounds tab: the Dragon Priest falls)
				Kit::OnPriestSlain();  // (Noah: the Dragon Priest's relic)
				Kit::PriestDrop(a_town);  // (Noah: his weapon - to you, and to everyone in the party)
				Net::PriestSlain(a_town);
				// (the audit: the kill lived only in memory - a save and load raised the Priest again) kept in the city's own
				// value: the Boss state with its progress 1 means "fallen, the night's last wave still to go"
				St fs = Get(a_town);
				fs.prog = 1;
				Put(a_town, fs);
				Hud::QuestBanner(Upper(std::string(BossName(a_town))) + " FALLS - " + Upper(std::string(gen::kTowns[a_town])) + " IS FREE", 5.0f);
				logger::info("curse: {}'s Dragon Priest slain - the night ends, the city is freed", gen::kTowns[a_town]);
			}
		}
		bool PriestWaits()
		{
			if (g_zone < 0) return false;
			const St s = Get(g_zone);
			RE::NiPoint3 c; float yaw = 0; RE::TESWorldSpace* ws = nullptr;
			auto* p = RE::PlayerCharacter::GetSingleton();
			return !s.freed && s.Boss() && s.prog == 0 && p && Shops::StandFrame(g_zone, c, yaw, ws) && ws == p->GetWorldspace();
		}
		// (Noah, Nov 29: "I like the idea of placing a hand from any of the players to free the alter after the dragon priest is
		// defeated and all trials are done") the night won, the city waits: it is freed when one of you lays a hand on its Echo
		// Altar (LayHand) - you kneel, your hand on its stone, a pillar of gold light climbs out of it, then the freeing as before
		void OnNightCleared()
		{
			auto* player = RE::PlayerCharacter::GetSingleton();
			if (!player) return;
			for (int t = 0; t < static_cast<int>(gen::kCurseCities.size()); ++t) {
				if (St st = Get(t); st.Boss() && (st.prog >= 1 || t == g_pendingLift)) {
					st.prog = 2;
					Put(t, st);
					Hud::Moment("LAY A HAND ON " + Upper(std::string(gen::kTowns[t])) + "'S ECHO ALTAR", "Its Dragon Priest has fallen - step onto the altar and lay your hand on it to free the city.", 9.0f);
					logger::info("curse: {} waits for a hand on its altar", gen::kTowns[t]);
				}
			}
			g_pendingLift = -1;
		}
		// (a friend's Dragon Priest fell: the city waits for a hand here too)
		void PriestFell(int a_town)
		{
			if (a_town < 0 || a_town >= static_cast<int>(gen::kCurseCities.size())) return;
			if (St st = Get(a_town); st.Boss() && st.prog == 0) st.prog = 1, Put(a_town, st);
		}
		bool WaitsForHand(int a_town) { return a_town >= 0 && a_town < static_cast<int>(gen::kCurseCities.size()) && Get(a_town).Boss() && Get(a_town).prog >= 1; }
		// the kneel: Skyrim's own kneeling idle (found by its animation event; a crouch or a prayer if not), held, then the freeing
		bool g_laying = false;
		bool LayHand(RE::PlayerCharacter* a_p, int a_town)
		{
			if (!a_p || g_laying || !WaitsForHand(a_town)) return false;
			g_laying = true;
			static std::string kneel;
			if (kneel.empty()) {
				int best = 9;
				if (auto* dh = RE::TESDataHandler::GetSingleton()) for (auto* idle : dh->GetFormArray<RE::TESIdleForm>()) {
					if (!idle || idle->GetFormID() >> 24 != 0 || !idle->animEventName.c_str()) continue;
					std::string ev = idle->animEventName.c_str(), lo = ev;
					std::transform(lo.begin(), lo.end(), lo.begin(), [](unsigned char ch) { return static_cast<char>(std::tolower(ch)); });
					const int rank = lo.find("kneel") != std::string::npos ? 0 : lo.find("pray") != std::string::npos ? 1 : lo.find("crouch") != std::string::npos ? 2 : 9;
					if (rank < best) best = rank, kneel = ev;
				}
				logger::info("curse: the altar's kneel plays '{}'", kneel);
			}
			if (!kneel.empty()) a_p->NotifyAnimationGraph(kneel);
			Forms::Play(gen::Sound::quest_step);
			Hud::Banner("You lay your hand on the Echo Altar...", 2.0f);
			Tasks::Later(1.8f, [a_town] {
				auto* p = RE::PlayerCharacter::GetSingleton();
				if (p) p->NotifyAnimationGraph("IdleForceDefaultState");
				if (p && WaitsForHand(a_town)) Lift(p, a_town);
				g_laying = false;
			});
			return true;
		}
		void ForgetPendingLift() { g_pendingLift = -1; }

		int  Raw(int a_town) { return a_town >= 0 && a_town < static_cast<int>(gen::kCurseCities.size()) ? Value(a_town) : 0; }
		void SetRaw(int a_town, int a_value)
		{
			if (a_town < 0 || a_town >= static_cast<int>(gen::kCurseCities.size()) || a_value < kBase) {
				return;  // (an older party member's numbers mean nothing here)
			}
			const St before = Get(a_town);
			// (Noah, 2026-11-23: the trials remade - "shared") every trial and its progress come over from the party: the
			// trials won, the one under way (its count, the seals broken), the Dragon Priest's call and the freeing
			{
				const St in = Decode(a_value);
				if (before.freed) return;
				St mine = before;
				if (in.freed) {
					mine.freed = true;
				} else if (in.Boss() && !before.Boss()) {
					mine.done |= in.done & kSharedMask;
					mine.active = kBossActive, mine.prog = 0;
				} else {
					mine.done |= in.done & kSharedMask;  // (the trials a friend won)
					const int it = in.Trial();
					if (it >= 0 && !((mine.done >> it) & 1) && !mine.Boss()) {  // (the trial under way: its count is the party's)
						if (mine.active == in.active) {
								const int k = KindOf(a_town, it);   // (the hunts' found pieces are bits: the party's put together)
								mine.prog = (k == gen::kTrial_rot || k == gen::kTrial_totems || k == gen::kTrial_stones) ? (mine.prog | in.prog) : std::max(mine.prog, in.prog);
							}
						else if (mine.Trial() < it) mine.active = in.active, mine.prog = in.prog;  // (the party is further on)
					}
					if (mine.Trial() >= 0 && ((mine.done >> mine.Trial()) & 1)) {  // (won by a friend: on to the next, or the Dragon Priest)
						const int next = NextTrial(mine);
						mine.active = next < kTrialCount ? next + 1 : kBossActive, mine.prog = 0;
					}
				}
				if (Encode(mine) == Encode(before)) return;
				SetValue(a_town, Encode(mine));
			}
			const St after = Get(a_town);
			// a friend did a trial: it completes here too, with its reward (the party shares the quests)
			for (int i = 0; i < kTrialCount && !after.freed; ++i) {
				if (((after.done >> i) & 1) && !((before.done >> i) & 1)) {
					if (g_zone == a_town) g_mine[a_town] |= static_cast<std::uint8_t>(1 << i);  // (you were there: it is yours too)
					Forms::Play(gen::Sound::quest_step);
					Hud::QuestBanner(Upper(std::string(Title(a_town, i))) + " - COMPLETE (your party)", 5.0f);
					Points::Add(500 * after.Count());
					GiveLevelShare("a trial (your party)");
					Stats::Note(Stats::kTrial);
					logger::info("curse: {} trial {} done by the party", gen::kTowns[a_town], i + 1);
				}
			}
			if (after.active != before.active || after.done != before.done) {
				ClearRun();
			}
			if (!before.freed && after.freed) {
				if (!Picks::Trial("freed")) Forms::Play(gen::Sound::curse_lifted);
				Shops::FreedPulse(a_town);  // (the altar's freeing: the charge, the burst, the runes grow - for the party too)
				Audio::FreedMusic();
				std::string text = Fill(gen::kCurseLiftedBanner, a_town);
				if (const int sh = ShoutOf(a_town); sh >= 0) {
					text += " - its Thu'um, " + std::string(gen::kShouts[sh].label) + ", waits at the city's altar";
				}
				Note(text, 10.0f);
				Points::Add(5000);
				GiveLevelShare("freeing a city (your party)");
				Party::CityFreed(a_town);
				if (!Net::IsClient()) {  // the host's nights: the light runs out over the fallen (the night goes on to its last wave)
					if (auto* pl = RE::PlayerCharacter::GetSingleton()) {
						auto* shrine = Shops::Placed(a_town, 0);
						Director::LiftWave(shrine ? shrine->GetPosition() : pl->GetPosition());
					}
				}
				logger::info("curse: {} freed by the party", gen::kTowns[a_town]);
			}
		}

		void DevSet(int a_town, int a_value)
		{
			if (a_town < 0 || a_town >= static_cast<int>(gen::kCurseCities.size())) return;
			const bool was = Get(a_town).freed;
			SetValue(a_town, a_value);
			if (!was && Get(a_town).freed) Shops::FreedPulse(a_town);   // (its waking still plays - at once if you are there, else when you come)
			logger::info("dev: curse {} set to {}", gen::kTowns[a_town], a_value);
		}
		bool Freed(int a_town) { return a_town >= 0 && a_town < static_cast<int>(gen::kCurseCities.size()) && Get(a_town).freed; }
		std::uint32_t CreditBits()
		{
			std::uint32_t b = 0;
			for (int t = 0; t < 10; ++t) b |= static_cast<std::uint32_t>(std::min(7, Mine(t))) << (3 * t);
			return b;
		}
		std::vector<std::uint8_t> MineState() { return { g_mine.begin(), g_mine.end() }; }
		void SetMineState(const std::vector<std::uint8_t>& a_s)
		{
			g_mine.fill(0);
			for (std::size_t i = 0; i < a_s.size() && i < g_mine.size(); ++i) g_mine[i] = a_s[i];
		}

		void NewGamePlus()
		{
			for (int t = 0; t < static_cast<int>(gen::kCurseCities.size()); ++t) {
				SetValue(t, kBase);
				Gun::Console("resetquest COA_Rites_" + std::string(gen::kTowns[t]));
			}
			Save::Set(gen::kAV_round, 0);
			g_mine.fill(0);
			logger::info("curse: begun again - every city under the curse, night 1 next");
		}

		void MigrateRites()
		{
			for (int t = 0; t < static_cast<int>(gen::kCurseCities.size()); ++t) {
				const int v = Value(t);
				if (v > 0 && v < kOldBase) {  // (the four rites: under the old trials' values)
					SetValue(t, v / 1000 >= 4 ? kFreedValue : kBase);
					if (v / 1000 < 4) {
						Gun::Console("resetquest COA_Rites_" + std::string(gen::kTowns[t]));
					}
				}
			}
			logger::info("curse: a four-rite save moved to the trials");
		}

		// ---- the journal: each city's altar as a quest in Skyrim's Quests tab (tools/gen_esp.py) ----
		// A city's quest begins the first time you walk into it. Stage 10 is the altar's call, 20+i a trial taken up,
		// 100 the Dragon Priest, 200 freed. Objectives: 0 choose a trial, 1-5 the trials, 6 the Dragon Priest - shown, hidden and
		// ticked to follow the city's progress. Its Target alias (the compass and map marker) sits on an unseen marker
		// moved to wherever the trial wants you.
		RE::TESQuest* RiteQuest(int a_town)
		{
			return a_town >= 0 && a_town < static_cast<int>(gen::kRiteQuests.size()) ? RE::TESDataHandler::GetSingleton()->LookupForm<RE::TESQuest>(gen::kRiteQuests[a_town], gen::kPlugin) : nullptr;
		}
		void Journal(RE::PlayerCharacter* a_player)
		{
			if (g_journalFresh) {
				g_journalKey.fill(-1);
				g_journalFresh = false;
			}
			for (int t = 0; t < static_cast<int>(gen::kRiteQuests.size()); ++t) {
				auto* q = RiteQuest(t);
				if (!q) {
					continue;
				}
				const std::string edid = "COA_Rites_" + std::string(gen::kTowns[t]);
				const St  s = Decode(Value(t));
				const int v = s.freed ? kFreedValue : Encode(St{ false, s.done, s.active, 0 });  // (its state, not each kill or second: no churn)
				if (!q->IsEnabled() && !q->IsCompleted()) {
					if (t != g_zone && !s.freed && s.done == 0 && s.active == 0) {
						continue;  // not been there yet
					}
					// (the audit: a quest that won't start was asked again every second, fights and all - and starting one
					// waits on its aliases) three tries a town a session, never in the night's fighting
					static std::array<int, 32> tries{};
					if (t >= static_cast<int>(tries.size()) || tries[t] >= 3 || Director::NightNow()) continue;
					++tries[t];
					Gun::Console("startquest " + edid);
					g_journalKey[t] = -1;
					continue;  // (the stages follow once it runs)
				}
				if (g_journalKey[t] == v || q->IsCompleted()) {
					continue;
				}
				// (Noah: "no check mark until it's completed") each objective's state set on the quest itself: shown and open,
				// shown and ticked, or hidden
				auto shown = [&](int i, bool on, bool done) {
					for (auto* o : q->objectives) {
						if (!o || o->index != i) continue;
						o->state = !on ? RE::QUEST_OBJECTIVE_STATE::kDormant : done ? RE::QUEST_OBJECTIVE_STATE::kCompletedDisplayed : RE::QUEST_OBJECTIVE_STATE::kDisplayed;
					}
				};
				Gun::Console(fmt::format("setstage {} 10", edid));
				if (s.freed) {
					shown(0, false, false);
					shown(kTrialCount + 1, true, true);
					Gun::Console(fmt::format("setstage {} 200", edid));
				} else {
					if (s.Trial() >= 0) {
						Gun::Console(fmt::format("setstage {} {}", edid, 20 + s.Trial()));
					} else if (s.Boss()) {
						Gun::Console(fmt::format("setstage {} 100", edid));
					}
					shown(0, s.active == 0 && s.Count() < kNeeded, false);
					for (int i = 0; i < kTrialCount; ++i) {
						const bool done = (s.done >> i) & 1;
						// (Noah: every trial listed from the start - open until done, ticked once done)
						shown(1 + i, true, done);
					}
					shown(kTrialCount + 1, s.Boss(), false);
				}
				g_journalKey[t] = v;
				logger::info("journal: {} - {} trials done, active {}", gen::kTowns[t], s.Count(), s.active);
			}
			// the marker: where the quest wants you, for the city you're in
			RE::NiPoint3 at;
			std::string  label;
			auto*        q = RiteQuest(g_zone);
			if (q && q->IsEnabled() && !q->IsCompleted() && ObjectiveTarget(a_player, at, label)) {
				auto m = g_marker.get();
				if (m && (m->GetWorldspace() != a_player->GetWorldspace() || m->GetParentCell() == nullptr)) {
					// (the audit: placed once near Riverwood, it was only slid to Whiterun's coordinates, still in Tamriel)
					m->Disable(), m->SetDelete(true);
					g_marker = {}, m = nullptr;
				}
				if (!m) {
					if (auto* xm = RE::TESForm::LookupByID<RE::TESBoundObject>(0x00003B)) {  // XMarker
						if (auto r = a_player->PlaceObjectAtMe(xm, false)) {
							g_marker = r->CreateRefHandle();
							m = r;
						}
					}
				}
				if (m) {
					if (m->GetPosition().GetDistance(at) > 50.0f) {
						m->SetPosition(at);
					}
					q->ForceRefIntoAlias(0, m.get());
				}
			}
		}

		void Tick(float a_delta)
		{
			auto* player = RE::PlayerCharacter::GetSingleton();
			if (!player || !player->Is3DLoaded()) {
				return;
			}
			if ((g_zoneTimer -= a_delta) <= 0) {
				g_zoneTimer = 0.5f;
				const int z = ComputeZone(player);
				if (z != g_zone) {
					logger::info("curse: entered {}", z >= 0 ? std::string(gen::kTowns[z]) : std::string("the wilds"));
				}
				g_zone = z;
				// the four trials won (a friend's, say) with no Dragon Priest called yet: he is called now
				if (z >= 0) {
					// (Dec 24: a save from when there were four: the fourth under way is no trial now)
					if (St cs = Get(z); !cs.freed && cs.active > kTrialCount && cs.active != kBossActive) {
						const int nx = NextTrial(cs);
						cs.active = nx < kTrialCount ? nx + 1 : 0, cs.prog = 0;
						Put(z, cs);
						logger::info("curse: {} - the old fourth trial let go", gen::kTowns[z]);
					}
					if (St cs = Get(z); !cs.freed && cs.active == 0 && PriestReady(z, cs)) {
						cs.active = kBossActive;
						Put(z, cs);
						Forms::Play(gen::Sound::quest_step);
						logger::info("curse: {} - the three trials are won: the Dragon Priest", gen::kTowns[z]);
					}
				}
				Arcana::RefreshPower();  // (the spells grow with the altars woken)
				// saves from the ten-rite cities: a freed city stays freed, the rest begin the trials
				if (g_normDelay > 0) {
					g_normDelay -= 0.5f;
				} else {
					for (int t = 0; t < static_cast<int>(gen::kCurseCities.size()); ++t) {
						if (const int v = Value(t); v >= kOldBase && v < kBase) {
							// (Noah, 2026-11-23: "start fresh") a city part-way through the old trials begins the new ones
							SetValue(t, kBase);
							if (t < 16) g_mine[t] = 0;
							Gun::Console("resetquest COA_Rites_" + std::string(gen::kTowns[t]));
							logger::info("curse: {} begins the new trials (it was part-way through the old ones)", gen::kTowns[t]);
						} else if (v < kOldBase) {
							SetValue(t, v / 1000 >= 10 ? kFreedValue : kBase);
							if (v > 0 && v / 1000 < 10) {
								Gun::Console("resetquest COA_Rites_" + std::string(gen::kTowns[t]));
								logger::info("curse: {} moved from the rites to the trials", gen::kTowns[t]);
							}
						}
					}
				}
			}
			const bool fighting = Director::Fighting();
			{   // (Noah, Dec 2) a night begins: every failed altar's light returns; dawn: the trials that had to be done in one night fail
				static bool was = false;
				if (fighting && !was) g_retry.fill(0.0f);
				if (!fighting && was) {
					// (Dec 16: all at night) dawn: what a trial was holding this night ends with it (the souls carried, the shards on the
					// ground, a defence or a Blood Moon under way, the challenge's count); what the hunts found stays
					for (int t = 0; t < static_cast<int>(gen::kCurseCities.size()); ++t) {
						St st = Get(t);
						const int tr = st.freed ? -1 : st.Trial();
						const int k = KindOf(t, tr);
						if (tr >= 0 && k == gen::kTrial_challenge) st.prog = (st.prog / 1000) * 1000, Put(t, st);
					}
					ClearRun();
				}
				was = fighting;
				// (his Sounds tab) the night air between the fights: under a night with no event's own bed, faded in and out
				const bool air = fighting && Director::EventNow() < 0;
				if (air && !Audio::Looping(7103)) Audio::LoopStart(7103, gen::Sound::sx_night_wind_loop, nullptr), Audio::LoopVolume(7103, 0.5f);
				else if (!air && Audio::Looping(7103)) Audio::LoopStop(7103, 4000);
			}
			Publish(g_zone, fighting);
			PublishObjective(player);
			static float journal = 0;
			if ((journal -= a_delta) <= 0) {
				journal = 1.0f;
				Journal(player);
			}
			// (Noah: no Word Walls) a freed altar whose Thu'um you haven't learned calls to you as a Word Wall does: its
			// heart-stone whispers while you're near it
			{
				static RE::BSSoundHandle whisper;
				static float             check = 0;
				static bool              nearAltar = false;
				if ((check -= a_delta) <= 0) {
					check = 0.5f;
					nearAltar = false;
					RE::NiPoint3        at;
					float               yaw = 0;
					RE::TESWorldSpace*  ws = nullptr;
					if (g_zone >= 0 && ClaimableShout(g_zone) >= 0 && Shops::StandFrame(g_zone, at, yaw, ws) && player->GetWorldspace() == ws) {
						nearAltar = player->GetPosition().GetDistance(at) < 1400.0f;
					}
				}
				if (nearAltar && !whisper.IsValid()) {
					auto* d = RE::TESForm::LookupByID<RE::BGSSoundDescriptorForm>(0x00021705);  // QSTWordWallWhisper2DLPSD (a loop)
					if (auto* am = RE::BSAudioManager::GetSingleton(); d && am && am->GetSoundHandle(whisper, static_cast<RE::BSISoundDescriptor*>(d))) {
						whisper.SetVolume(0.5f);
						whisper.Play();
					}
				} else if (!nearAltar && whisper.IsValid()) {
					whisper.FadeOutAndRelease(1200);
				}
			}
			// The prologue: as soon as the new character is made (out of Helgen, at Riverwood), the books are in the pack
			if (Save::Flag(Save::kFlagStarted)) {
				if (auto* intro = Global(gen::kCurseIntroGlobal); intro && intro->value < 1.5f) {  // (1 = an older save saw the pop-up: it gets the books too)
					const bool fresh = intro->value < 0.5f && player->GetLevel() <= 1 && Intro::NewGameThisSession();  // a character made just now (never on Continue or Load)
					intro->value = 2.0f;
					if (fresh) {
						Hud::IntroStart();
					}
					GiveBook(player);
					Forms::Play(gen::Sound::quest_start);
					Note("The Curse of Alduin is in your pack (Books, or F1): the lore, and every class's path as a tab", 8.0f);
					return;
				}
			}
			const int z = g_zone;
			const St  s = z >= 0 ? Get(z) : St{ true };
			{
				std::scoped_lock l(Hud::Lock());
				Hud::Edit().wardFrac = 0;
			}
			for (auto& r : g_retry) r = std::max(0.0f, r - a_delta);
			g_ring.on = false;
			RE::NiPoint3       c;
			float              yaw = 0;
			RE::TESWorldSpace* ws = nullptr;
			const bool         here = z >= 0 && Shops::StandFrame(z, c, yaw, ws) && ws == player->GetWorldspace();
			const int          tr = here && !s.freed && !Dark(z) ? s.Trial() : -1;
			if (here) {
				static float sweep = 0;
				if ((sweep -= a_delta) <= 0) sweep = 3.0f, SweepStrays(player, c);
			}
			TickTrial(player, z, s, tr >= 0 ? KindOf(z, tr) : -1, c, fighting, a_delta);
			// (the Dragon Priest: after the fourth trial, a little out from the altar; after a load, or if another champion held the night,
			// anywhere out in the city while the night lasts, until he falls)
			if (here && fighting && s.Boss() && s.prog == 0 && !Director::ChampionActive(z)) {
				static float retry = 0;
				if ((retry -= a_delta) <= 0) {
					retry = 4.0f;
					std::optional<RE::NiPoint3> at;
					if (g_priestCall) at = Walkable(player, g_priestAt, 600.0f);
					if (!at) {
						const float a = Rand01() * 6.2832f, r = 1500.0f + 700.0f * Rand01();
						at = Walkable(player, c + RE::NiPoint3{ std::cos(a) * r, std::sin(a) * r, 0 }, 800.0f);
					}
					const auto& b = gen::kCityBosses[z];
					if (at && Director::RaiseChampion(z, b.row, b.name, b.health * kBossHealth[Diff()], *at + RE::NiPoint3{ 0, 0, 40.0f })) {
						g_priestCall = false;
						logger::info("curse: {} - {} comes out", gen::kTowns[z], b.name);
					}
				}
			}
			TickMain(player, z, a_delta);   // (Dec 19: the main story egg)
			PublishRing(a_delta);
		}
	}
}
