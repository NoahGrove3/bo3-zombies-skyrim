#include <set>
#include <sstream>
#include "CurseOfAlduin.h"
#include "WorkshopPicks.h"

// Night rounds (sheet: rounds). Rounds run from nightStartHour to nightEndHour on Skyrim's clock.
// The round number saved on the player is the last round CLEARED; a round cut off by dawn starts
// again the next night.
namespace coa
{
	namespace
	{
		constexpr auto& R = gen::kRounds;

		enum class Phase { Day, Break, Fighting };

		struct Spawned
		{
			RE::ActorHandle handle;
			std::size_t     enemy;
			bool            inCombat{ false };
			float           combatRetry{ 0 };
			float           webbed{ 0 };
			float           webAmount{ 0 };
			float           behind{ 0 };       // seconds spent too far away / unloaded
			float           stall{ 0 };     // seconds spent not closing in
			float           stuck{ 0 };     // (Noah: "some hang out behind buildings") seconds loaded, out of reach and not getting closer
			float           lastDist{ -1 };
			RE::NiPoint3    lastPos{};      // (Noah: "stuck on porches and behind houses") where it stood a few seconds ago
			float           still{ 0 };     // seconds it has barely moved while out of reach
			RE::NiPoint3    born{};         // (Dec 23) where it came out, to tell a spot nothing can walk away from
			bool            bornSet{ false };
			bool            walked{ false };
			int             roused{ 0 };
			float           renewed{ 0 };   // seconds before it may be brought back again
			float           stood{ 0 };     // seconds it has stood there
			bool            freed{ false }; // (its graph already set back once from the emerge's animation-driven state)
			float           idleNear{ 0 };  // seconds it has stood by you without swinging (wedged in a rock or a pillar)
			int             reburied{ 0 };  // (Dec 20) times it has been set down again near you for being stuck
			float           ability{ 4.0f };   // Iron Reaper: next reap / Necromancer: next summon
			float           windup{ -1.0f };   // Iron Reaper: seconds until the telegraphed sweep lands
			float           mounted{ 0 };      // the extra speed it has while the player rides (MountChase)
			float           hook{ 6.0f };      // Iron Reaper: next chain hook (mid range)
			float           hookWind{ -1.0f }; // Iron Reaper: the hook is thrown
			bool            enraged{ false };
			bool            mute{ false };     // (Tame) held from shouting: its voice never recovers
			float           frenzy{ 0 };       // Mindbreaker: seconds left fighting its own kind
			float           tear{ 0 };
			float           loaded{ 0 };       // seconds it has had its body (nothing is taken off a body still being built)
			float           noBody{ 0 };       // (Dec 3) seconds without a body while its cell is loaded (WatchBodies)
			RE::FormID      fid{ 0 };          // (kept: once its handle is gone, its ID still leaves our books)
			bool            extra{ false };    // (Noah, Dec 17: a trial's dead "should be in addition") never counted in the night's waves
			// (Noah: "each brute its own unique ability" - the chain hook and the shared scythe gone) the brutes' moves
			float           dash{ -1.0f };     // a charge / a leap in flight: seconds left
			float           dashLen{ 0 };
			RE::NiPoint3    dashDir{}, dashFrom{}, dashTo{};
			float           stun{ 0 };         // (the Barrow Champion, into a wall) dazed: held, and hurt twice as hard
			RE::NiPoint3    stunAt{};
			float           breath{ -1.0f };   // (the Ettin) frost breath: seconds left
			float           breathTick{ 0 };
			float           gate{ 0 };         // (the Gatekeeper) its bone gate: seconds left
			RE::NiPoint3    gateAt{}, gateN{};
			float           gateFx{ 0 }, gateHp{ 0 };
			int             trophies{ 0 };     // (Thorgar) skulls taken
			bool            berserk{ false };  // (the Skeleton Mutant) past half: berserk
			std::vector<RE::ActorHandle> band; // (the Goblin Warlord) the goblins it called
			bool            straggler{ false };  // (the round flow) one of a wave's last three: sent straight at you
		};

		Phase                   g_phase = Phase::Day;
		int                     g_current = 0;   // round being fought
		bool                    g_skipped = false;  // (Noah) this night was passed by: its dawn is no night survived
		int                     g_toSpawn = 0;
		// (Noah: like BO3) a night is waves; the night holds (the clock stops short of dawn) until the last wave is cleared
		// (Noah: "make it fluid and fun") the first nights build up: fewer waves, smaller ones, fewer dead at once - a new
		// character finds its feet before the full horde (from night 5 on, as before)
		// (Noah: "from night one to night three the jump in enemies per wave is insane") a gentle climb, BO3's own pace:
		// 3 waves on the first night, one more every second night to 8; a night's first wave is 6 dead on night 1 and two
		// more each night after (to 40), and each wave after it brings a quarter more than the first:
		//   night 1: 6 8 9 (23)   night 2: 8 10 12 14 (44)   night 3: 10 13 15 18 (56)   night 5: 14 ... 28 (105)
		// (Noah: "the difference between night 1 and night 4 is so big ... pace it for longer nights to be slower from nights
		// 1-10, and pick up the pace gradually from 10-100") the night the dead are as strong as: from night 1 to 10 it climbs
		// at four tenths of a night a night (night 10 fights like the old 4.6), then a little faster every night after -
		// half a night a night at 10, about 1.2 a night by 100 (night 100 fights like the old 81). Their health, speed, how
		// fast they rise, how many at once and how many waves follow it; each wave's count keeps Noah's own +5 a night
		float Pace(int a_round)
		{
			const float n = static_cast<float>(std::max(1, a_round));
			if (n <= 10.0f) return 1.0f + 0.4f * (n - 1.0f);
			const float k = n - 10.0f;
			return 4.6f + 0.5f * k + (0.7f / 180.0f) * k * k;
		}
		int PaceRound(int a_round) { return std::max(1, static_cast<int>(std::lround(Pace(a_round)))); }
		int WavesFor(int a_round) { return std::min(8, 3 + PaceRound(a_round) / 2); }
		// (Noah: "there needs to be a lot more enemies per wave because the trials require a lot of kills. For the first night,
		// have the first wave 20, second wave 30, and third wave 40. And have each wave increase by 5 every night after the
		// first night") wave w of night n: 20 + 10 per wave before it + 5 per night before it
		int WaveStep() { return 20 + 5 * (std::max(1, g_current) - 1); }  // (the night's first wave)
		int AtOnceMin(int a_round) { return std::min(12, 4 + 2 * PaceRound(a_round)); }
		constexpr float kWaveRest = 8.0f;
		int   g_waves = 0, g_wave = 0, g_waveSize = 0, g_waveSpawned = 0;
		float g_waveRest = 0;
		bool  g_nightCleared = false;
		bool  g_sunriseOn = false;     // (the sunrise time-lapse running: the clock is being run forward by hand)
		bool  g_bossNight = false;  // tonight a boss walks (its dawn leaves a power-up)
		float                   g_spawnTimer = 0;
		float                   g_breakTimer = 0;
		bool                    g_special = false;
		std::vector<Spawned>    g_alive;
		// the night's own dead still standing (a trial's extras left out: they never hold a wave up or take its places)
		struct TimedFx { RE::ObjectRefHandle h; float left; };
		std::vector<TimedFx> g_timedFx;   // (one-shot effects of ours placed in the world: taken away when done)
		std::unordered_set<RE::FormID> g_quietArrive;   // (Dec 17, his pick: a rot-seal's dead come "only from the seal" - no beam from the sky)
		int WaveAlive() { return static_cast<int>(std::count_if(g_alive.begin(), g_alive.end(), [](const Spawned& z) { return !z.extra; })); }
		std::deque<RE::ActorHandle> g_corpses;
		std::vector<RE::ObjectRefHandle> g_ashPiles;  // (dawn's aftermath: the dead's ash, cleared by midday)
		struct Settle
		{
			RE::ActorHandle handle;
			float           age;
			int             tries = 0;
			float           force = 1.0f, zoff = 55.0f;   // (Dec 19, his picks "Force by weapon": how hard and from how high the death throws it)
		};
		std::vector<Settle> g_settle;
		// (Noah, Dec 19: "make the zombies ragdoll more effective on enemy kills" - his picks Force by weapon, Fix stiff/odd falls, Limp at
		// once) the killing blow sets the throw: light swings crumple them, heavies and two-handers throw them, daggers barely move them, arrows
		// snap them back from the head, spells by element (frost drops them, shock jolts, fire and sun throw, wind and shouts launch)
		Settle DeathThrow(RE::Actor* a_dead, RE::ActorHandle a_h)
		{
			Settle st{ a_h, 0.0f };
			RE::FormID src = 0;
			bool power = false;
			const char* why = "default";
			if (Classes::LastBlow(a_dead->GetFormID(), src, power, 1.5f)) {
				auto* f = RE::TESForm::LookupByID(src);
				if (auto* w = f ? f->As<RE::TESObjectWEAP>() : nullptr) {
					using T = RE::WEAPON_TYPE;
					switch (w->GetWeaponType()) {
					case T::kOneHandDagger: st.force = power ? 0.9f : 0.5f, st.zoff = 45.0f, why = "dagger"; break;
					case T::kTwoHandSword:
					case T::kTwoHandAxe:    st.force = power ? 2.4f : 1.5f, st.zoff = 70.0f, why = power ? "two-hander heavy" : "two-hander"; break;
					case T::kBow:
					case T::kCrossbow:      st.force = 1.3f, st.zoff = 120.0f, why = "arrow"; break;
					case T::kStaff:         st.force = 1.2f, why = "staff"; break;
					case T::kHandToHandMelee: st.force = power ? 1.4f : 0.8f, why = "fists"; break;
					default:                st.force = power ? 1.7f : 0.6f, st.zoff = power ? 60.0f : 40.0f, why = power ? "heavy" : "light"; break;
					}
				} else if (f && f->Is(RE::FormType::Shout)) {
					st.force = 3.0f, st.zoff = 40.0f, why = "shout";
				} else if (auto* m = f ? f->As<RE::MagicItem>() : nullptr) {
					const std::string nm = m->GetName();
					auto* e = m->GetCostliestEffectItem();
					const auto rv = e && e->baseEffect ? e->baseEffect->data.resistVariable : RE::ActorValue::kNone;
					if (nm.find("Gale") != std::string::npos || nm.find("Wind") != std::string::npos || nm.find("Force") != std::string::npos) st.force = 3.0f, st.zoff = 40.0f, why = "wind";
					else if (rv == RE::ActorValue::kResistFire) st.force = 1.4f, why = "fire";
					else if (rv == RE::ActorValue::kResistFrost) st.force = 0.6f, st.zoff = 35.0f, why = "frost";
					else if (rv == RE::ActorValue::kResistShock) st.force = 1.6f, st.zoff = 80.0f, why = "shock";
					else st.force = 1.2f, why = "spell";
				}
			}
			if (static int told = 0; told++ < 60) logger::info("ragdoll: {:08X} thrown by {} (force {:.1f}, from {:.0f} up)", a_dead->GetFormID(), why, st.force, st.zoff);
			return st;
		}
		struct Floater { RE::ActorHandle h; float age = 0; int stage = 0; };
		std::vector<Floater> g_floaters;   // (the dead watched a moment for a body left hanging in the air)
		std::unordered_map<RE::FormID, std::size_t> g_ours;  // every undead we raised -> enemy row
		bool IsOursRaw(RE::Actor* a) { return a && g_ours.contains(a->GetFormID()); }
		std::vector<std::pair<RE::ObjectRefHandle, float>> g_fx;
		struct Elite
		{
			RE::ActorHandle handle;
			float           lunge, shriek;
			bool            paid;
		};
		std::unordered_map<RE::FormID, Elite> g_elites;
		// (Noah: "elites, bosses and trial bosses should spawn with the summon animation, not coming from the ground") the
		// ones raised through a portal: set while a boss, champion, mini-boss or trial elite is being raised (g_summonRaise)
		std::unordered_set<RE::FormID> g_summoned;
		int                            g_summonRaise = 0;
		struct SummonScope
		{
			SummonScope() { ++g_summonRaise; }
			~SummonScope() { --g_summonRaise; }
		};
		float g_slowLeft = 0;  // Terror Shriek slow on the player  // short-lived effects (rise bursts)
		std::mt19937            g_rng{ std::random_device{}() };
		bool                    g_loggedBlocked = false;
		int                     g_event = -1;     // this night's event (sheet: events), -1 none
		// (Noah) themed waves: a wave of one theme (sheet: events) inside an ordinary night
		int  g_waveTheme = -1, g_themedCount = 0;
		bool g_lastThemed = false, g_finaleSpawned = false;
		int  ThemeNowImpl() { return g_event >= 0 ? g_event : g_waveTheme; }
		// (Noah) the mini-boss: 1 night in 5, halfway through, a great creature that always drops a wonder part
		int          g_miniWave = -1;   // the wave it comes with tonight (-1: not tonight)
		float        g_miniWarn = -1;   // seconds of warning left before it rises
		std::uint8_t g_miniSlain = 0;   // (counted for the party: each game gives its own part)
		int          g_miniPick = -1;
		bool                    g_weatherForced = false;
		float                   g_pause = 0;      // Nuke: seconds before the dead rise again
		bool                    g_bodyStall = false;  // (Dec 3) Skyrim has stopped giving the night's dead their bodies (WatchBodies)
		int                     g_bodyStalls = 0;     // (how many times tonight)
		float                   g_sanctuarySaid = 0;

		float Uniform(float a, float b) { return std::uniform_real_distribution<float>(a, b)(g_rng); }

		// (Noah: at most 2,000 dead a night for each player - 6,000 for three) the waves keep their rising shape (20, 40,
		// 60...) but are scaled down together when the night's total would pass the cap
		constexpr int kNightCapPerPlayer = 2000;
		int WaveSize(int a_wave)
		{
			const int   players = std::min(4, Net::InLobby() ? Net::Members() + 1 : 1);  // (co-op is 1-4 players)
			const float party = 1.0f + 0.5f * static_cast<float>(std::max(0, players - 1));  // (each friend: half again)
			const int   th = ThemeNowImpl();
			const float size = static_cast<float>(WaveStep() + 10 * (std::max(1, a_wave) - 1)) * party * (th >= 0 ? gen::kEvents[th].waveCount : 1.0f);
			return std::max(1, static_cast<int>(std::lround(std::min(size, static_cast<float>(kNightCapPerPlayer)))));
		}

		int TotalFor(int a_round, int a_players = 1)
		{
			// Black Ops III's zombie count for a round.
			float multiplier = std::max(1.0f, a_round / 5.0f);
			if (a_round >= 10) {
				multiplier *= a_round * 0.15f;
			}
			int max = R.aiMaxBase;
			if (a_players == 1) {
				max += static_cast<int>(0.5f * R.aiPerPlayer * multiplier);
			} else {
				max += static_cast<int>((a_players - 1) * R.aiPerPlayer * multiplier);
			}
			if (a_round <= static_cast<int>(R.earlyRoundScale.size())) {
				max = static_cast<int>(max * R.earlyRoundScale[a_round - 1]);
			}
			return std::max(1, max);
		}

		float HealthAt(int a_round);
		float HealthFor(int a_round)  // (the paced night: between its two whole nights' health)
		{
			const float e = Pace(a_round);
			const int   lo = static_cast<int>(std::floor(e));
			const float f = e - static_cast<float>(lo);
			return HealthAt(lo) * (1.0f - f) + HealthAt(lo + 1) * f;
		}
		float HealthAt(int a_round)
		{
			// Classic curve up to the cap round, then only gentle growth: the horde's size is the threat.
			const int cap = static_cast<int>(gen::kHpCapRound);
			float     hp = static_cast<float>(R.hpStart);
			for (int r = 2; r <= std::min(a_round, cap); ++r) {
				hp = r <= R.hpLinearUntil ? hp + R.hpLinearPerRound : hp * R.hpMultAfter;
			}
			if (a_round > cap) {
				hp *= std::pow(gen::kHpGrowthAfterCap, static_cast<float>(a_round - cap));
			}
			if (a_round > 10) {  // (Noah: harder to grow too strong) the dead grow 8% tougher every night after the tenth
				hp *= std::pow(1.08f, static_cast<float>(a_round - 10));
			}
			hp *= 1.0f + 0.5f * static_cast<float>(Echo::NewGamePlus());  // (Stage 5: each cycle begun again, the dead half again as tough)
			return hp / R.hpScale;  // design units -> Skyrim health
		}

		float SpawnDelay(int a_round)
		{
			return std::max(R.spawnDelayMin, R.spawnDelayStart * std::pow(R.spawnDelayDecay, Pace(a_round) - 1.0f));
		}

		// (Noah: the night starts the moment the sun sets) dusk is when the sun reaches the horizon in this place's
		// climate (the middle of its sunset), not a fixed hour; the sheet's nightStartHour stands in where none is known
		// (Noah: night starts at 9pm) a fixed hour now, wherever you are
		// (Noah, later: "nighttime to start as soon as daytime ends, till just before the sunrise") from the end of this
		// place's sunset to the start of its sunrise (Skyrim's climate timing, in ten-minute steps); the sheet's hours stand
		// in where no climate is known
		float ClimateHour(bool a_dusk)
		{
			auto* sky = RE::Sky::GetSingleton();
			auto* cl = sky ? sky->currentClimate : nullptr;
			if (!cl) return a_dusk ? 20.0f : 5.0f;
			const float h = (a_dusk ? cl->timing.sunset.end : cl->timing.sunrise.begin) / 6.0f;
			return a_dusk ? (h >= 16.0f && h <= 23.0f ? h : 20.0f) : (h >= 3.0f && h <= 8.0f ? h : 5.0f);
		}
		float DuskHour() { return ClimateHour(true); }
		float DawnHour() { return ClimateHour(false); }
		bool IsNight()
		{
			auto* cal = RE::Calendar::GetSingleton();
			if (!cal) {
				return false;
			}
			const float h = cal->GetHour();
			const float dusk = DuskHour();
			return dusk > DawnHour() ? (h >= dusk || h < DawnHour()) : (h >= dusk && h < DawnHour());
		}

		bool Allowed(RE::PlayerCharacter* a_player)
		{
			auto* intro = Forms::IntroQuest();
			if (!Forms::IntroDone()) {
				if (!g_loggedBlocked) {
					logger::info("rounds wait for the Helgen intro (MQ101) to finish");
					g_loggedBlocked = true;
				}
				return false;
			}
			g_loggedBlocked = false;
			if (Story::SceneHold()) {  // (the story's set pieces play out undisturbed)
				static auto told = std::chrono::steady_clock::now() - std::chrono::seconds(600);
				if (std::chrono::steady_clock::now() - told > std::chrono::seconds(300)) {
					told = std::chrono::steady_clock::now();
					logger::info("rounds hold: a main-quest scene is playing here");
				}
				return false;
			}
			// a new character's arrival (the black, the film, the black after it) and a grace after it: no night begins
			// on a player who cannot yet see or move (it used to start under the veil and kill the newcomer)
			static auto calm = std::chrono::steady_clock::now();
			if (Hud::IntroBusy()) {
				calm = std::chrono::steady_clock::now() + std::chrono::seconds(12);
				return false;
			}
			if (std::chrono::steady_clock::now() < calm) {
				return false;
			}
			return a_player->Is3DLoaded() && !a_player->IsDead() && a_player->GetParentCell();
		}

		int EliteCount()
		{
			int n = 0;
			for (auto& s : g_alive) {
				n += gen::kEnemies[s.enemy].elite ? 1 : 0;
			}
			return n;
		}
		// (Noah: "I noticed a skeleton with cloak magic an ice one can you remove enemies that use cloak spells as well?") a kind
		// found wrapped in a cloak spell (frost, flame, shock - from any form it is made from) rises no more
		std::set<std::size_t> g_cloakBanned;
		int Weight(const gen::Enemy& e)
		{
			if (g_cloakBanned.contains(static_cast<std::size_t>(&e - gen::kEnemies.data()))) return 0;
			if (e.elite && (!Story::ElitesOpen() || EliteCount() >= static_cast<int>(gen::elite::maxAlive))) {  // (elites from Dragon Rising on)
				return 0;
			}
			if (g_event >= 0 && (e.kind == 1 || e.kind == 2)) {  // Night of Iron: the champions march
				return static_cast<int>(std::lround(e.weight * gen::kEvents[g_event].championWeight));
			}
			return e.weight;
		}

		bool ThemeAvailable(int a_t)
		{
			if (a_t < 0) return false;
			const auto& ev = gen::kEvents[a_t];
			bool any = ev.members[0] < 0;
			for (int m : ev.members) any |= m >= 0 && Forms::Enemy(static_cast<std::size_t>(m)) != nullptr;
			return any;
		}
		std::optional<std::size_t> PickEnemy()
		{
			if (const int th = ThemeNowImpl(); th >= 0 && gen::kEvents[th].members[0] >= 0 && !g_special) {  // a theme's own
				std::vector<std::size_t> pool;
				for (int m : gen::kEvents[th].members) {
					if (m >= 0 && Forms::Enemy(static_cast<std::size_t>(m))) pool.push_back(static_cast<std::size_t>(m));
				}
				if (!pool.empty()) {
					return pool[std::uniform_int_distribution<std::size_t>(0, pool.size() - 1)(g_rng)];
				}
			}
			int total = 0;
			for (const auto& e : gen::kEnemies) {
				if (e.specialRound == g_special && (g_special || e.minRound <= g_current) && Forms::Enemy(static_cast<std::size_t>(&e - gen::kEnemies.data()))) {  // (a creature mod missing: its rows sit out)
					total += Weight(e);
				}
			}
			if (total <= 0) {
				return std::nullopt;
			}
			int roll = std::uniform_int_distribution<int>(1, total)(g_rng);
			for (std::size_t i = 0; i < gen::kEnemies.size(); ++i) {
				const auto& e = gen::kEnemies[i];
				if (e.specialRound == g_special && (g_special || e.minRound <= g_current) && Forms::Enemy(i) && Weight(e) > 0 && (roll -= Weight(e)) <= 0) {
					// (Noah: four Grave Witches at once early in night 2 - "it summoned itself") never more than two Witches
					// up at a time (one on the first nights): past that, a Risen Dead comes instead
					if (e.id == "mage") {
						int witches = 0;
						for (const auto& s : g_alive) {
							if (gen::kEnemies[s.enemy].id == "mage") {
								if (auto a = s.handle.get(); a && !a->IsDead()) ++witches;
							}
						}
						if (witches >= (g_current < 4 ? 1 : 2)) {
							for (std::size_t z = 0; z < gen::kEnemies.size(); ++z) {
								if (gen::kEnemies[z].id == "zombie" && Forms::Enemy(z)) return z;
							}
						}
					}
					return Forms::Enemy(i) ? std::optional{ i } : std::nullopt;
				}
			}
			return std::nullopt;
		}

		// A leveled list (LVLN) can't be placed as-is: resolve it to one NPC for the player's level, the
		// way the game does for encounter zones. Falls back to any NPC the list contains.
		RE::TESBoundObject* ResolveSpawnable(RE::TESBoundObject* a_base, RE::PlayerCharacter* a_player)
		{
			for (int depth = 0; depth < 6 && a_base; ++depth) {
				auto* lev = a_base->As<RE::TESLevCharacter>();
				if (!lev) {
					return a_base;
				}
				RE::BSScrapArray<RE::CALCED_OBJECT> picked;
				lev->CalculateCurrentFormList(a_player->GetLevel(), 1, picked, 0, true);
				RE::TESBoundObject* next = nullptr;
				for (auto& c : picked) {
					if (c.form && (next = c.form->As<RE::TESBoundObject>())) {
						break;
					}
				}
				if (!next) {
					std::vector<RE::TESBoundObject*> npcs;
					for (auto* f : lev->GetContainedForms()) {
						if (f && f->Is(RE::FormType::NPC)) {
							npcs.push_back(f->As<RE::TESBoundObject>());
						}
					}
					if (npcs.empty()) {
						return nullptr;
					}
					next = npcs[std::uniform_int_distribution<std::size_t>(0, npcs.size() - 1)(g_rng)];
				}
				a_base = next;
			}
			return a_base && a_base->Is(RE::FormType::NPC) ? a_base : nullptr;
		}

		// Mostly behind the player, like BO3 windows you can't see.
		// (Noah: like BO3) the dead climb out of the ground at set places: a ring of spawn points round the city's altar (in
		// a city) or round where you stood when they were laid out (in the wilds, laid out again if you go far)
		struct SpawnPoints
		{
			RE::TESWorldSpace*        ws{ nullptr };
			int                       town{ -2 };
			RE::NiPoint3              anchor{};
			std::vector<RE::NiPoint3> pts;
		} g_points;
		RE::NiPoint3 g_spotBase{};       // the hand-placed point SpawnSpot last chose (its marker spawns the next one)
		bool         g_spotBaseSet = false;
		// (the audit's suggestion: spawn markers) an XMarker stands at each hand-placed spawn point once it is used; the dead
		// are placed at it - Skyrim's own PlaceAtMe from a reference already in that spot's cell - so each one is made in
		// the right cell, on the right ground, in one step
		std::unordered_map<std::int64_t, RE::ObjectRefHandle> g_spawnMarks;
		RE::TESObjectREFR* SpawnMark(RE::PlayerCharacter* a_player, const RE::NiPoint3& a_at)
		{
			const std::int64_t key = (static_cast<std::int64_t>(std::lround(a_at.x / 8.0f)) << 32) ^ static_cast<std::int64_t>(std::lround(a_at.y / 8.0f) & 0xFFFFFFFF);
			if (auto it = g_spawnMarks.find(key); it != g_spawnMarks.end()) {
				if (auto m = it->second.get(); m && !m->IsDeleted() && m->GetWorldspace() == a_player->GetWorldspace() && m->GetParentCell() && m->GetParentCell()->IsAttached()) return m.get();
				g_spawnMarks.erase(it);
			}
			auto* xm = RE::TESForm::LookupByID<RE::TESBoundObject>(0x00003B);  // XMarker
			auto* cell = RE::TES::GetSingleton()->GetCell(a_at);
			if (!xm || !cell || !cell->IsAttached() || cell->IsInteriorCell()) return nullptr;
			auto h = RE::TESDataHandler::GetSingleton()->CreateReferenceAtLocation(xm, a_at, {}, cell, a_player->GetWorldspace(), nullptr, nullptr, {}, false, true);
			auto m = h.get();
			if (!m) return nullptr;
			g_spawnMarks[key] = h;
			return m.get();
		}
		std::optional<float> WalkTop(RE::TESObjectCELL* a_cell, const RE::NiPoint3& a_at, float a_above);
		// (Noah: "from the ground - on road and dirt, not inside houses or on their porches") a spot is good ground when
		// the first thing a ray from high above meets there is the land itself (nothing built over it or on it: no roof,
		// no porch, no house), and best when the land is road or dirt
		int GroundKind(RE::PlayerCharacter* a_player, const RE::NiPoint3& a_at, float a_land)
		{
			auto* cell = a_player->GetParentCell();
			if (const auto top = WalkTop(cell, { a_at.x, a_at.y, a_land }, 900.0f); top && std::abs(*top - a_land) > 24.0f) {
				return 0;  // something stands there (a house, a porch, a wall, a rock shelf)
			}
			switch (RE::TES::GetSingleton()->GetLandMaterialType({ a_at.x, a_at.y, a_land })) {
			case RE::MATERIAL_ID::kDirt:
			case RE::MATERIAL_ID::kGravel:
			case RE::MATERIAL_ID::kMud:
			case RE::MATERIAL_ID::kStoneBroken: return 2;  // road and dirt
			default: return 1;                            // open land
			}
		}
		void LayPoints(RE::PlayerCharacter* a_player, int a_town, const RE::NiPoint3& a_anchor)
		{
			g_points.ws = a_player->GetWorldspace(), g_points.town = a_town, g_points.anchor = a_anchor;
			g_points.pts.clear();
			const float turn = std::fmod(std::abs(a_anchor.x * 0.0013f + a_anchor.y * 0.0007f), 6.2832f);  // (the same layout every night in a place)
			// candidates all the way round, at three distances; the good ground kept - road and dirt first
			std::vector<RE::NiPoint3> road, open;
			constexpr int kAround = 24;
			for (int k = 0; k < kAround * 3; ++k) {
				const float ang = turn + 6.2832f * (k % kAround) / kAround + (k / kAround) * 0.13f;
				const float r = (k / kAround == 0 ? 1400.0f : k / kAround == 1 ? 2000.0f : 2600.0f);
				RE::NiPoint3 p{ a_anchor.x + std::cos(ang) * r, a_anchor.y + std::sin(ang) * r, a_anchor.z };
				float land = 0;
				if (!RE::TES::GetSingleton()->GetLandHeight(p, land)) continue;
				p.z = land;
				const int kind = GroundKind(a_player, p, land);
				if (kind == 2) road.push_back(p);
				else if (kind == 1) open.push_back(p);
			}
			// (12 at the most, spread round: road and dirt, topped up with open land when the roads are few)
			auto pick = [&](std::vector<RE::NiPoint3>& from, std::size_t want) {
				const std::size_t step = std::max<std::size_t>(1, from.size() / std::max<std::size_t>(1, want));
				for (std::size_t q = 0; q < from.size() && g_points.pts.size() < 12; q += step) g_points.pts.push_back(from[q]);
			};
			pick(road, 12);
			if (g_points.pts.size() < 8) pick(open, 12 - g_points.pts.size());
			logger::info("spawn: {} points laid round {} ({} on road or dirt, {} open ground found)", g_points.pts.size(), a_town >= 0 ? std::string(gen::kTowns[a_town]) : std::string("the wilds"), road.size(), open.size());
		}

		// a ray between two points meets something (the line-of-sight layer: the world's solid things)
		bool RayBlocked(RE::TESObjectCELL* a_cell, const RE::NiPoint3& a_from, const RE::NiPoint3& a_to)
		{
			auto* world = a_cell ? a_cell->GetbhkWorld() : nullptr;
			if (!world) return false;
			const float s = RE::bhkWorld::GetWorldScale();
			RE::bhkPickData pick;
			pick.rayInput.from = RE::hkVector4(a_from * s);
			pick.rayInput.to = RE::hkVector4(a_to * s);
			pick.rayInput.filterInfo.SetCollisionLayer(RE::COL_LAYER::kLOS);
			RE::BSReadLockGuard lock(world->worldLock);
			world->PickObject(pick);
			return pick.rayOutput.HasHit();
		}
		// a wall between two of the dead: the ray begins and ends clear of their own bodies (one from inside a body always met it)
		bool WallBetween(RE::TESObjectCELL* a_cell, const RE::NiPoint3& a_from, const RE::NiPoint3& a_to)
		{
			const auto d = a_to - a_from;
			const float n = d.Length();
			if (n < 110.0f) return false;
			return RayBlocked(a_cell, a_from + d * (50.0f / n), a_to - d * (50.0f / n));
		}
		// (Dec 4, the play-test: a ray from your chest to one of the dead met your own body or the one it was aimed at - every one was
		// "out of sight", so one called stuck was set down elsewhere even as you watched it) your eyes to one of the dead: your own body
		// not counted, and anything within its own reach of the far end taken for the body itself
		bool SightBlocked(RE::PlayerCharacter* a_player, const RE::NiPoint3& a_from, const RE::NiPoint3& a_to)
		{
			auto* world = a_player && a_player->GetParentCell() ? a_player->GetParentCell()->GetbhkWorld() : nullptr;
			if (!world) return false;
			const float s = RE::bhkWorld::GetWorldScale();
			RE::CFilter self{};
			a_player->GetCollisionFilterInfo(self);
			RE::bhkPickData pick;
			pick.rayInput.from = RE::hkVector4(a_from * s);
			pick.rayInput.to = RE::hkVector4(a_to * s);
			pick.rayInput.filterInfo.SetSystemGroup(self.GetSystemGroup());
			pick.rayInput.filterInfo.SetCollisionLayer(RE::COL_LAYER::kLOS);
			{
				RE::BSReadLockGuard lock(world->worldLock);
				world->PickObject(pick);
			}
			if (!pick.rayOutput.HasHit()) return false;
			const float d = a_from.GetDistance(a_to);
			return pick.rayOutput.hitFraction * d < d - 75.0f;
		}
		// (Noah, Dec 23, 12:07: "the placement of the portals should be smart around the world so they aren't spawning surrounding the player
		// within 10m") never nearer than ten metres; and never all round you: the wave comes from one side - a third of the way round, chosen anew
		// each wave - so there is always a way open behind you
		constexpr float kPortalNear = 760.0f;   // (10 m is 700: a pace over it, as you may be walking toward it)
		struct Side { int night = -1, wave = -1; float yaw = 0; std::chrono::steady_clock::time_point at{}; } g_side;
		float OffSide(const RE::NiPoint3& a_from, const RE::NiPoint3& a_at)   // (how far round from the wave's side it lies, 0 .. pi)
		{
			return std::abs(std::remainder(std::atan2(a_at.x - a_from.x, a_at.y - a_from.y) - g_side.yaw, 6.2831853f));
		}
		constexpr float kSideHalf = 1.05f;   // (60 degrees either way)
		// (Dec 23, Riverwood: all four that came out at one spot behind a fence stood there till they were set down again) a spot one of them could
		// not leave is not used again
		std::vector<RE::NiPoint3> g_badSpots;
		bool BadSpot(const RE::NiPoint3& a_at)
		{
			for (const auto& b : g_badSpots) if (std::hypot(b.x - a_at.x, b.y - a_at.y) < 260.0f && std::abs(b.z - a_at.z) < 200.0f) return true;
			return false;
		}
		// room for a portal: solid level ground under its whole width, nothing over it, nothing standing in its mouth, its tunnel not buried in a wall
		// close behind, and clear ground in front for them to walk out on toward you
		bool PortalRoom(RE::TESObjectCELL* a_cell, const RE::NiPoint3& a_at, const RE::NiPoint3& a_toward)
		{
			RE::NiPoint3 d = a_toward - a_at;
			d.z = 0;
			if (d.Length() < 1.0f) return true;
			d.Unitize();
			const RE::NiPoint3 r{ d.y, -d.x, 0 }, up{ 0, 0, 1 };
			for (const float h : { 45.0f, 115.0f }) {
				const auto m = a_at + up * h;
				for (const float sx : { -70.0f, 70.0f }) if (RayBlocked(a_cell, m, m + r * sx)) return false;
				if (RayBlocked(a_cell, m, m - d * 90.0f) || RayBlocked(a_cell, m, m + d * 230.0f)) return false;
			}
			if (RayBlocked(a_cell, a_at + up * 40.0f, a_at + up * 185.0f)) return false;
			for (const auto& o : { r * 48.0f, r * -48.0f, d * 70.0f, d * 160.0f }) {
				const auto f = WalkTop(a_cell, a_at + o, 70.0f);
				if (!f || std::abs(*f - a_at.z) > 42.0f) return false;
			}
			return true;
		}
		// (Noah: "in the wild or a dungeon the enemies should spawn randomly within 25 meters of the player on floor level
		// and not in any objects - only clear spaces") a spot 7-25 m from you on the floor you stand on: open above it
		// (no roof, table or shelf over it, room to stand), clear all round (no wall, rock or prop touching it), and not
		// shut off from you by a wall (a clear line from your chest, or else from your feet's level)
		// a_side: only from the wave's own side, with room for a portal, on open ground (a town's own points all taken or on another side of you)
		std::optional<RE::NiPoint3> RandomClearSpot(RE::PlayerCharacter* a_player, bool a_side = false, int a_tries = 56, float a_half = kSideHalf)
		{
			auto* cell = a_player->GetParentCell();
			if (!cell) return std::nullopt;
			const auto pp = a_player->GetPosition();
			const bool ways = NavReach::Ready(a_player);
			for (int tryN = 0; tryN < a_tries; ++tryN) {
				// (the wave's own side first, with room for a portal; then any side; at the last any clear floor ten metres off)
				const float ang = a_side || tryN < 30 ? g_side.yaw + Uniform(-a_half, a_half) : Uniform(0.0f, 6.2832f), dist = Uniform(kPortalNear, 1950.0f);
				RE::NiPoint3 c{ pp.x + std::sin(ang) * dist, pp.y + std::cos(ang) * dist, pp.z };
				const auto floor = WalkTop(cell, c, 160.0f);
				if (!floor || std::abs(*floor - pp.z) > (a_side ? 150.0f : 220.0f)) continue;  // (another floor, a pit, a ledge)
				c.z = *floor;
				if (BadSpot(c)) continue;
				if (float wh = 0; !cell->IsInteriorCell() && cell->GetWaterHeight(c, wh) && wh > c.z - 6.0f && wh < 1e6f) continue;   // (Dec 23: two came out in the river's bed below Riverwood and never found a way up)
				if (float land = 0; a_side && (!RE::TES::GetSingleton()->GetLandHeight(c, land) || std::abs(land - c.z) > 24.0f || GroundKind(a_player, c, land) == 0)) continue;   // (in a town: the ground itself, never a roof or a porch)
				if (ways) if (const auto w = NavReach::Way(c); !w || *w > std::max(1900.0f, dist * 1.7f)) continue;   // (no way from there to you, or a long way about)
				if (RayBlocked(cell, c + RE::NiPoint3{ 0, 0, 12.0f }, c + RE::NiPoint3{ 0, 0, 200.0f })) continue;  // (something over it)
				bool tight = false;
				for (int k = 0; k < 6 && !tight; ++k) {
					const float a = 6.2832f * k / 6.0f;
					const RE::NiPoint3 mid = c + RE::NiPoint3{ 0, 0, 55.0f };
					tight = RayBlocked(cell, mid, mid + RE::NiPoint3{ std::cos(a) * 55.0f, std::sin(a) * 55.0f, 0 });
				}
				if (tight) continue;
				if ((a_side || tryN < 46) && !PortalRoom(cell, c, pp)) continue;
				if (!(ways && a_half > kSideHalf) && RayBlocked(cell, pp + RE::NiPoint3{ 0, 0, 90.0f }, c + RE::NiPoint3{ 0, 0, 90.0f }) &&
					RayBlocked(cell, pp + RE::NiPoint3{ 0, 0, 30.0f }, c + RE::NiPoint3{ 0, 0, 30.0f })) continue;  // (behind a wall)
				if (Party::FriendDistance(c) < 400.0f) continue;
				bool crowded = false;
				for (const auto& z : g_alive) {
					if (auto za = z.handle.get(); za && !za->IsDead() && za->GetPosition().GetDistance(c) < 110.0f) crowded = true;
				}
				if (crowded) continue;
				c.z += R.spawnHeightOffset;
				return c;
			}
			return std::nullopt;
		}
		RE::NiPoint3 SpawnSpot(RE::PlayerCharacter* a_player)
		{
			// (a new wave, a new side: seldom straight behind you; a trial's or a quest's dead come with no wave to count by, so a side lasts two minutes at most)
			if (g_side.wave != g_wave || g_side.night != g_current || std::chrono::steady_clock::now() - g_side.at > std::chrono::seconds(120)) {
				float best = 0;
				int   most = -1;
				for (int k = 0; k < 5 && most < 3; ++k) {   // (a side with open ground on it: the first of five that has plenty, else the best of them)
					g_side = { g_current, g_wave, a_player->GetAngleZ() + Uniform(-2.2f, 2.2f), std::chrono::steady_clock::now() };
					int n = 0;
					for (int i = 0; i < 3; ++i) if (RandomClearSpot(a_player, true, 8)) ++n;
					if (n > most) most = n, best = g_side.yaw;
				}
				g_side.yaw = best;
				if (static int told = 0; told++ < 30) logger::info("night: from {:.0f} degrees of you now ({} of 3 open)", std::remainder(best - a_player->GetAngleZ(), 6.2831853f) * 57.2958f, most);
			}
			const bool  interior = a_player->GetParentCell() && a_player->GetParentCell()->IsInteriorCell();
			const auto& ring = interior ? R.spawnRingInterior : R.spawnRingExterior;
			// (Noah: "I have placed all my city echo altars and enemy spawn points within cities") in a city the dead climb
			// out at its hand-placed spots (sheet: spawnpoints); anywhere else - the wilds, a dungeon - at clear floor
			// near you (RandomClearSpot)
			int city = -1;
			if (!interior) {
				const auto pp = a_player->GetPosition();
				auto*      pws = a_player->GetWorldspace();
				for (int t = 0; t < static_cast<int>(gen::kStations.size()); ++t) {
					const auto& st = gen::kStations[t];
					if (st.fixed && pws && pws->GetFormID() == st.world && std::hypot(st.x - pp.x, st.y - pp.y) < 6500.0f) city = t;
				}
			}
			if (city < 0) {
				if (const auto spot = RandomClearSpot(a_player)) return *spot;
			}
			if (city >= 0) {
				if (g_points.town != city || g_points.ws != a_player->GetWorldspace()) {
					g_points.town = city, g_points.ws = a_player->GetWorldspace();
					g_points.pts.clear();
					for (const auto& sp : gen::kSpawnPoints) {
						if (sp.town == city) g_points.pts.push_back({ sp.x, sp.y, sp.z });
					}
					logger::info("spawn: {} hand-placed spawn points in {}", g_points.pts.size(), gen::kTowns[city]);
				}
				std::vector<const RE::NiPoint3*> ok;
				for (const auto& p : g_points.pts) {
					const float d = p.GetDistance(a_player->GetPosition());
					if (d > kPortalNear && d < gen::kChaseRelocateDist * 0.85f && Party::FriendDistance(p) > 400.0f) {  // (the audit: a point past the chase distance was "far behind" the moment it rose)
						ok.push_back(&p);
					}
				}
				static std::vector<std::pair<RE::NiPoint3, std::chrono::steady_clock::time_point>> used;
				const auto nowU = std::chrono::steady_clock::now();
				std::erase_if(used, [&](const auto& u) { return nowU - u.second > std::chrono::milliseconds(2500); });
				const auto recentlyUsed = [&](const RE::NiPoint3& q) {
					for (const auto& u : used) if (std::hypot(u.first.x - q.x, u.first.y - q.y) < 350.0f) return true;
					return false;
				};
				// (Dec 23, Riverwood by night 7: its ten points lie all round you, most of them 2,400-3,100 off, so the wave came from every side and the far
				// ones stood where they came out) one of the town's own points when one near enough is free on the wave's side; else open ground there
				const auto pn = a_player->GetPosition();
				if (NavReach::Ready(a_player)) {   // (only those with a way to you, if there are any)
					auto way = ok;
					std::erase_if(way, [&](const RE::NiPoint3* q) { const auto w = NavReach::Way(*q); return !w || *w > 2500.0f; });
					if (!way.empty()) ok = way;
				}
				bool sideHas = false;
				for (const auto* q : ok) if (!sideHas && !BadSpot(*q) && q->GetDistance(pn) < 1950.0f && OffSide(pn, *q) < kSideHalf && !recentlyUsed(*q) && PortalRoom(a_player->GetParentCell(), *q, pn)) sideHas = true;
				if (!sideHas) {
					auto spot = RandomClearSpot(a_player, true, 40);
					if (!spot) spot = RandomClearSpot(a_player, true, 40, 1.7f);   // (houses all along that side: a little further round before one far off, where they'd lose you)
					if (spot) {
						used.emplace_back(*spot, nowU);
						return *spot;
					}
				}
				if (!ok.empty()) {
					// (Noah: "hordes surround me instead of queuing up") the next one comes from the side the fewest are on now:
					// the dead round you counted in eight directions, each spawn point weighted against its own
					std::array<int, 8> crowd{};
					const auto         pp = a_player->GetPosition();
					const auto         bin = [&](const RE::NiPoint3& q) { return static_cast<int>(std::floor((std::atan2(q.y - pp.y, q.x - pp.x) + 3.14159265f) / 6.2831853f * 8.0f)) & 7; };
					for (const auto& z : g_alive) {
						if (auto za = z.handle.get(); za && !za->IsDead() && za->GetPosition().GetDistance(pp) < 4000.0f) ++crowd[bin(za->GetPosition())];
					}
					std::vector<float> wts;
					// (the performance pass: no pop-in) a spot close by and right before your eyes is used last
					const float yawP = a_player->GetAngleZ();
					const RE::NiPoint3 fwd{ std::sin(yawP), std::cos(yawP), 0.0f };
					// (the audit's suggestion) truly out of sight - a ray from your eyes to where it would step out meets a wall, a
					// house, a rock - and close is best; in view and in front of you is the last resort
					auto* pcell = a_player->GetParentCell();
					const RE::NiPoint3 eye = pp + RE::NiPoint3{ 0, 0, 120.0f };
					for (const auto* q : ok) {
						const float d = q->GetDistance(pp);
						const float face = d > 1.0f ? ((q->x - pp.x) * fwd.x + (q->y - pp.y) * fwd.y) / d : 0.0f;
						const bool  inView = face > 0.25f && !RayBlocked(pcell, eye, *q + RE::NiPoint3{ 0, 0, 100.0f });
						const float seen = inView ? (d < 2400.0f ? 0.08f : 0.4f) : (d < 2400.0f ? 1.6f : 1.0f);
						// (Dec 2, his night: the dead raised 2,000-3,000 away stood still there "in combat" with you, never walking, and
						// were set down again and again) the points within 1,800 strongly first; past 2,600 only when nothing nearer is free
						const float nearW = (d < 1950.0f ? 1.0f : d < 2300.0f ? 0.1f : d < 3200.0f ? 0.004f : 0.001f) * (BadSpot(*q) ? 0.01f : 1.0f);
						// (Dec 23) all of a wave from about one side; a place too tight for a portal only when there is no other
						const float side = OffSide(pp, *q) < kSideHalf ? 1.0f : OffSide(pp, *q) < 1.8f ? 0.04f : 0.004f;
						const float roomy = PortalRoom(pcell, *q, pp) ? 1.0f : 0.05f;
						wts.push_back(side * roomy * seen * nearW / (1.0f + 0.35f * static_cast<float>(crowd[bin(*q)])));  // (the near ones first)
					}
					// (Noah: "they spawn on top of each other") a spot just used rests a few seconds, and each one is set
					// where none of the dead already stands: tried round its point until it is clear by a body's width
					// (Noah: "the enemies spawn one at a time from each spawn point") a portal still open (the last 2.5 s) takes no
					// other: only when every point is busy does the least loaded one take a second
					bool anyFree = false;
					for (std::size_t k = 0; k < wts.size(); ++k) anyFree |= !recentlyUsed(*ok[k]);
					for (std::size_t k = 0; k < wts.size(); ++k) if (recentlyUsed(*ok[k])) wts[k] *= anyFree ? 0.0f : 0.05f;
					std::discrete_distribution<std::size_t> pickPt(wts.begin(), wts.end());
					const RE::NiPoint3 base = *ok[pickPt(g_rng)];
					const auto clearOf = [&](const RE::NiPoint3& q) {
						for (const auto& z : g_alive) {
							if (auto za = z.handle.get(); za && !za->IsDead()) {
								const auto zp = za->GetPosition();
								if (std::hypot(zp.x - q.x, zp.y - q.y) < 110.0f) return false;
							}
						}
						for (const auto& u : used) if (u.first.GetDistance(q) < 110.0f) return false;
						return true;
					};
					RE::NiPoint3 p = base;
					for (int tryN = 0; tryN < 10; ++tryN) {
						const float ang = Uniform(0.0f, 6.2832f), r = tryN == 0 ? Uniform(0.0f, 60.0f) : 90.0f + 25.0f * tryN;
						RE::NiPoint3 q{ base.x + std::cos(ang) * r, base.y + std::sin(ang) * r, base.z };
						float land = 0;
						if (tryN > 0 && (!RE::TES::GetSingleton()->GetLandHeight(q, land) || std::abs(land - base.z) > 60.0f || GroundKind(a_player, q, land) == 0)) continue;
						if (tryN > 0) q.z = land;
						p = q;
						if (clearOf(q)) break;
					}
					used.emplace_back(p, nowU);
					p.z += R.spawnHeightOffset;
					g_spotBase = base, g_spotBaseSet = true;  // (SpawnOne steps it out of this point's marker)
					return p;
				}
			}
			const auto  base = a_player->GetPosition();
			RE::NiPoint3 pos{};
			for (int tryN = 0; tryN < 8; ++tryN) {  // (in a party: never close to a friend either)
				const float angle = g_side.yaw + Uniform(-kSideHalf, kSideHalf);
				const float dist = Uniform(std::max(ring[0], kPortalNear), std::max(ring[1], kPortalNear + 500.0f));
				pos = { base.x + std::sin(angle) * dist, base.y + std::cos(angle) * dist, base.z + R.spawnHeightOffset };
				if (Party::FriendDistance(pos) > ring[0]) {
					break;
				}
			}
			float land = 0;
			// (Dec 4, the city tests) on a city's streets far over its land (Solitude's arch) the floor at your height, not the land
			if (!interior && RE::TES::GetSingleton()->GetLandHeight(pos, land)) {
				pos.z = land + R.spawnHeightOffset;
				if (base.z - land > 600.0f) {
					if (const auto floor = WalkTop(a_player->GetParentCell(), { pos.x, pos.y, base.z }, 120.0f); floor && std::abs(*floor - base.z) < 400.0f) pos.z = *floor + R.spawnHeightOffset;
				}
			}
			return pos;
		}

		// (Noah: the dead kept getting stuck in the floor) the top of whatever is walkable under a point - paving, a boardwalk,
		// a stair - by a ray from above, not the landscape's height under it
		// (Noah, again: "the enemies are still spawning in halfway in the ground" - the log: "sank 70-80 into the ground" a second
		// after each showed: SetPosition moved the reference, but its body's physics capsule - fallen through the floor while it
		// waited without collision - stayed below and pulled it back down) the reference AND its capsule set on the point, the
		// capsule's fall stopped
		void PlaceSolid(RE::Actor* a_actor, const RE::NiPoint3& a_to)
		{
			if (!a_actor) return;
			a_actor->data.location = a_to;
			if (auto* cc = a_actor->GetCharController()) {
				const float s = RE::bhkWorld::GetWorldScale();
				cc->SetPositionImpl(RE::hkVector4(a_to.x * s, a_to.y * s, a_to.z * s, 0.0f), false, true);
				RE::hkVector4 still{ 0.0f, 0.0f, 0.0f, 0.0f };
				cc->SetLinearVelocityImpl(still);
			}
			a_actor->Update3DPosition(true);
		}
		std::optional<float> WalkTop(RE::TESObjectCELL* a_cell, const RE::NiPoint3& a_at, float a_above = 350.0f)
		{
			auto* world = a_cell ? a_cell->GetbhkWorld() : nullptr;
			if (!world) {
				return std::nullopt;
			}
			const float s = RE::bhkWorld::GetWorldScale();
			const RE::NiPoint3 from{ a_at.x, a_at.y, a_at.z + a_above }, to{ a_at.x, a_at.y, a_at.z - 1500.0f };
			RE::bhkPickData pick;
			pick.rayInput.from = RE::hkVector4(from * s);
			pick.rayInput.to = RE::hkVector4(to * s);
			pick.rayInput.filterInfo.SetCollisionLayer(RE::COL_LAYER::kLOS);
			{
				RE::BSReadLockGuard lock(world->worldLock);
				world->PickObject(pick);
			}
			if (!pick.rayOutput.HasHit()) {
				return std::nullopt;
			}
			return from.z + (to.z - from.z) * pick.rayOutput.hitFraction;
		}

		// (Noah: the undead rising out of the ground) each one starts under the floor and climbs out over a second and a
		// half - collision and its mind off until it stands on the floor - the ground bursting, a rumble that shakes the
		// view when it is close
		struct Riser
		{
			RE::ActorHandle h;
			float           floorZ, t = 0;
			bool            burst = false;
			int             anim = 0;  // (Noah: Undead Summons Emerge from the Ground) 0 trying, 1 its emerge animation plays, -1 our climb
			bool            portal = false;  // its red portal opened
			bool            hidden = false;  // (Noah: it showed standing on the ground a moment before the emerge took it under) unseen till the emerge has begun
			float           standFor = 0;    // the stand-up clip's length (anim 3)
			int             resets = 0;      // times set back on the floor after rising
			bool            faded = false;   // (the stand-up) faded out until its clip has it
			float           delay = 0;       // (the bolt) when it strikes
			float           built = 0;       // seconds its body has been in
			bool            struck = false;
			bool            beamed = false;   // (came down a red beam: stood where it waited, never "set back")
			int             gate = 0;         // the portal it comes out of (Gate::id)
			bool            awake = false;    // (Dec 23) its mind on already, unseen in the mouth
			bool            stepping = false; // its turn: set in the portal's mouth, shown a moment later
			int             squad = 0;        // the handful it was raised with (0: alone) - they share a portal however far apart they were set down
		};
		std::vector<Riser> g_risers;
		// (Noah, Dec 23, 00:15: "make it so the portal summons a handful of zombies that walk out instead of one per portal") one portal for up
		// to five of the common dead raised close together: they wait unseen round it, and one after another is set in its mouth and walks out
		// of it; it stays open until the last is through. Elites and bosses keep a red one each
		struct Gate
		{
			int              id = 0, count = 0;      // (count: how many it was opened for so far)
			RE::NiPoint3     mouth;                  // where they step out (on the floor)
			float            t = 0, next = 0, busy = 0;   // its clock; when the next may come; the last moment it had anyone left
			unsigned         portal = 0;             // Gun::OpenPortal's
			RE::ActorHandle  last;                   // the one just out: the next waits till it has walked clear
			bool             great = false;
			int              squad = 0;              // the handful it is for
		};
		int               g_raisingSquad = 0;   // (the spawner: the handful the one being raised now belongs to)
		constexpr int     kGateMost = 5;
		constexpr float   kGateReach = 520.0f;
		std::vector<Gate> g_gates;
		int               g_gateIds = 0;
		Gate* GateOf(int a_id)
		{
			for (auto& g : g_gates) if (g.id == a_id) return &g;
			return nullptr;
		}
		// the portal one of the dead comes by, once its body is in: one open near it with room, or a new one where it stands
		int JoinGate(RE::Actor* a_a, float a_floor, bool a_great, int a_squad)
		{
			// (Dec 23, the first test: one came out of each) a handful's own portal first: held open for them while their bodies come in, and
			// each is set in its mouth, so where it was raised makes no difference
			if (!a_great && a_squad) for (auto& g : g_gates) if (g.squad == a_squad && !g.great) return ++g.count, g.id;
			const RE::NiPoint3 at{ a_a->GetPositionX(), a_a->GetPositionY(), a_floor };
			if (!a_great && !a_squad) {
				Gate* best = nullptr;
				for (auto& g : g_gates) {
					if (g.great || g.count >= kGateMost || g.t > 5.0f || g.t - g.busy > 0.4f || std::abs(g.mouth.z - a_floor) > 90.0f) continue;
					const float d = std::hypot(g.mouth.x - at.x, g.mouth.y - at.y);
					if (d < kGateReach && (!best || d < std::hypot(best->mouth.x - at.x, best->mouth.y - at.y)) &&
						!WallBetween(a_a->GetParentCell(), at + RE::NiPoint3{ 0, 0, 90.0f }, g.mouth + RE::NiPoint3{ 0, 0, 90.0f })) best = &g;   // (never through a wall)
				}
				if (best) return ++best->count, best->id;
			}
			Gate g;
			g.id = ++g_gateIds, g.count = 1, g.mouth = at, g.great = a_great, g.squad = a_great ? 0 : a_squad;
			g_gates.push_back(g);
			return g.id;
		}
		// (Noah: "I want there to be like dust and debris coming from where they're clawing up from, like dirt") where one of
		// the dead breaks the ground: the earth bursts (the draugr's own grave burst) and a cloud of dust and grit rolls off it
		void RiseDirt(RE::Actor* a_a, const RE::NiPoint3& a_at)
		{
			// (Noah: "the dirt effect ... needs to be a lot smaller, like just the size of their chest in radius on the surface of
			// where they're crawling up from" - scaled down, the grave burst's and the dust's smoke kept their size: he picked
			// Skyrim's arrow-in-dirt spray instead) three little sprays of earth round the hole, a chest's width, no smoke
			if (auto* fx = Forms::Ours(gen::kRiseFx)) {
				const float turn = Uniform(0.0f, 6.2832f);
				for (int k = 0; k < 3 && g_fx.size() < 32; ++k) {
					const float ang = turn + 2.0944f * static_cast<float>(k);
					if (auto puff = a_a->PlaceObjectAtMe(fx, false)) {
						puff->SetPosition({ a_at.x + std::cos(ang) * 22.0f, a_at.y + std::sin(ang) * 22.0f, a_at.z + 2.0f });
						puff->SetAngle({ 0.0f, 0.0f, ang });
						g_fx.push_back({ puff->CreateRefHandle(), 2.0f });
					}
				}
			}
			// (Noah: "give the enemy spawning a sound effect ... subtle but recognizable and makes sense with crawling out of the
			// ground" - the mudcrab's dig-out, his pick) the earth churns where it breaks
			Audio::At(gen::Sound::rise_dig, a_a, 0.7f);
			// (an elite lost its portal and the portal's warning with it) it still announces itself as it claws up
			if (g_elites.contains(a_a->GetFormID())) Forms::PlayAt(gen::Sound::champ_telegraph, a_a);
		}
		// (Dec 23, 14:53: "solve the zombies standing still bug") timed in his game: every one stood about two seconds in the mouth of its portal before its
		// first step - Skyrim's own time to take up a fight and draw. So each is woken and set on you while it is still unseen, and shows as it sets off
		constexpr float    kWakeBefore = 1.15f;
		constexpr float    kRiseDepth = 115.0f, kRiseTime = 1.5f, kSoulFallSecs = 0.8f, kRedBeamFall = 0.62f;   // (Dec 22: it steps out of its portal 0.62 s after the tear begins)   // (Dec 17: the beam strikes in 0.4 s; the dead show a second after)   // (Noah: "make the enemy spawn in a second after the beam touches the ground" - it lands 1 s after the call; 3 s in all)
		void StartRise(RE::Actor* a_actor, RE::PlayerCharacter* a_player)
		{
			if (!a_actor || g_risers.size() > 40) {
				return;  // (a flood of them: the rest simply stand there)
			}
			auto at = a_actor->GetPosition();
			float floor = at.z;  // (Noah: "some of them get stuck in the ground when spawning") the walkable top under it, if higher
			if (const auto top = WalkTop(a_actor->GetParentCell(), at, 45.0f); top && *top > floor - 40.0f && *top < floor + 40.0f) floor = *top;
			g_risers.push_back({ a_actor->GetHandle(), floor });
			g_risers.back().squad = g_raisingSquad;
			Undead::FreshStep(a_actor);
			// (Noah, a third time: "the enemies are still spawning in the floor" - the log still had each sinking 50-90 into the
			// ground: the body was sent 115 under the floor with its collision off - left from when the dead clawed up out of
			// the earth - and moved up again when it showed, its physics never catching up) now it waits where it stands, solid,
			// still and unseen, and nothing moves it: it only fades in when its beam has come
			a_actor->EnableAI(false);
			if (Settings::ScreenShake() && a_player && a_player->GetPosition().GetDistance(at) < 700.0f) {
				RE::ShakeCamera(0.25f, at, 0.6f);
			}
		}
		bool IsRising(RE::Actor* a_a)
		{
			for (const auto& r : g_risers) if (r.anim != 9 && r.h.get().get() == a_a) return true;
			return false;
		}
		// (Noah: stuck or left behind) set at a spawn point near you, on the navmesh, and climbs out of the ground there
		// like a fresh one - never a body popping into place
		void ShowRiser(RE::Actor* a_a, bool a_show);
		// (Noah: "they get stuck, and then they teleport underground" - the log: most of the "caught" ones still had the
		// emerge's bAnimationDriven set, combat package and target you, AI on: the behaviour graph never left the summon's
		// animation-driven state, so its legs couldn't move it) the graph forced back to its default state once it's out
		bool FreeFromEmerge(RE::Actor* a_a)
		{
			bool driven = false;
			if (!a_a || !a_a->Is3DLoaded() || !a_a->GetGraphVariableBool("bAnimationDriven", driven) || !driven) return false;
			a_a->NotifyAnimationGraph("IdleForceDefaultState");
			static int told = 0;
			if (told++ < 20) logger::info("riser: {:08X} {} still animation-driven after rising - its graph set back to default", a_a->GetFormID(), a_a->GetName());
			return true;
		}
		// (the risers' log: which way each came up, and how far over its floor it stood as it began)
		void RiserLog(RE::Actor* a_a, const char* a_how, const Riser& a_r)
		{
			static int told = 0;
			if (told++ < 40) logger::info("riser: {:08X} {} rises by {} (at {:.0f} over its floor, 3D {})", a_a->GetFormID(), a_a->GetName(), a_how, a_a->GetPositionZ() - a_r.floorZ, a_a->Is3DLoaded());
		}
		// (Noah, Dec 23, 14:53: "Please solve the zombies standing still bug") one that stands still with you well out of its reach, in your sight or not:
		// its mind has stopped - "in combat" with you, ready to walk, its feet never moving - and nothing given to it wakes it but being put away and
		// brought back. So it is, where it stands, a pace or two along its own way to you, in a breath of the curse's smoke, and it comes on
		// (Dec 23, 16:45) and the likely why of it: Skyrim's fighters only walk at one they can still sense. One that came out far off, with you standing quiet
		// behind a house, loses you - its fight goes to a search, a few steps here, a stand there. The night's dead always know where you are: what each
		// one's group knows of you is kept fresh. Says what it knew before
		std::string KnowPlayer(RE::Actor* a_a, RE::PlayerCharacter* a_player)
		{
			auto* c = a_a ? a_a->GetActorRuntimeData().combatController : nullptr;
			auto* g = c ? c->combatGroup : nullptr;
			if (!g || !a_player) return "no fight";
			const auto me = a_player->GetHandle();
			RE::BSWriteLockGuard guard(g->lock);
			if (g->targets.size() > 64) return "?";
			for (auto& t : g->targets) {
				if (t.targetHandle != me) continue;
				auto was = fmt::format("detect {} known {} lost {} search {} last seen {:.0f} off, {:.1f} s ago", t.detectLevel, t.flags.any(RE::CombatTarget::Flags::kTargetKnown), t.flags.any(RE::CombatTarget::Flags::kTargetLost), g->searchState,
					t.lastKnownLoc.pos.GetDistance(a_player->GetPosition()), RE::AITimer::QTimer() - t.lastKnownTimeStamp.timeStamp);
				t.flags.set(RE::CombatTarget::Flags::kTargetKnown), t.flags.reset(RE::CombatTarget::Flags::kTargetLost);
				t.detectLevel = std::max(t.detectLevel, 40);
				t.lastKnownLoc.pos = a_player->GetPosition();
				if (auto* w = a_player->GetWorldspace()) t.lastKnownLoc.space = w;
				else if (auto* k = a_player->GetParentCell()) t.lastKnownLoc.space = k;
				t.lastKnownTimeStamp.timeStamp = RE::AITimer::QTimer();
				g->searchState = 0;
				return was;
			}
			return fmt::format("you are none of its {} targets", g->targets.size());
		}
		void Renew(RE::Actor* a_a, RE::PlayerCharacter* a_player)
		{
			const auto here = a_a->GetPosition();
			RE::NiPoint3 to = here;
			if (NavReach::Ready(a_player)) if (const auto step = NavReach::Step(here, 110.0f); step && step->GetDistance(here) < 420.0f) to = *step;
			if (const auto f = WalkTop(a_player->GetParentCell(), to, 70.0f); f && std::abs(*f - to.z) < 80.0f) to.z = *f + 6.0f;
			if (static int told = 0; told++ < 60) logger::info("renew: {:08X} {} stood still {:.0f} away - brought back {:.0f} further on (cell {},{} stands in {},{}; you {},{}; Skyrim says a way {}, way {:.0f}; {})", a_a->GetFormID(), a_a->GetName(), here.GetDistance(a_player->GetPosition()), to.GetDistance(here),
				[&] { auto* c = a_a->GetParentCell(); auto* x = c ? c->GetCoordinates() : nullptr; return x ? static_cast<int>(x->cellX) : -999; }(), [&] { auto* c = a_a->GetParentCell(); auto* x = c ? c->GetCoordinates() : nullptr; return x ? static_cast<int>(x->cellY) : -999; }(),
				static_cast<int>(std::floor(here.x / 4096.0f)), static_cast<int>(std::floor(here.y / 4096.0f)), static_cast<int>(std::floor(a_player->GetPositionX() / 4096.0f)), static_cast<int>(std::floor(a_player->GetPositionY() / 4096.0f)),
				a_a->CanNavigateToPosition(here, a_player->GetPosition(), 2.0f, 35.0f), NavReach::Way(here).value_or(-1.0f), KnowPlayer(a_a, a_player));
			Gun::PsysFxAt("CurseOfAlduin\\fx\\seal_emerge.nif", here, 0.75f, 0.0f, 3.0f);
			EndCombat(a_a);
			a_a->EnableAI(false);
			const auto h = a_a->GetHandle();
			Tasks::Later(0.18f, [h, to] {
				auto a = h.get();
				if (!a || a->IsDead() || a->IsDeleted() || a->IsDisabled()) return;
				a->Disable();
				Tasks::Later(0.3f, [h, to] {
					auto b = h.get();
					if (!b || b->IsDead() || b->IsDeleted()) return;
					b->SetPosition(to, true);
					b->Enable(false);
					Tasks::Later(0.45f, [h] {
						auto c = h.get();
						auto* pc = RE::PlayerCharacter::GetSingleton();
						if (!c || !pc || c->IsDead() || c->IsDisabled() || c->IsDeleted()) return;
						c->EnableAI(true);
						if (!c->Is3DLoaded()) return;
						c->MoveToNearestNavmesh();
						c->SetCollision(true);
						const auto d = pc->GetPosition() - c->GetPosition();
						c->SetAngle({ 0.0f, 0.0f, std::atan2(d.x, d.y) });
						SafeCombat(c, pc);
						c->DrawWeaponMagicHands(true);
					});
				});
			});
		}
		void Resurface(RE::Actor* a_a, RE::PlayerCharacter* a_player)
		{
			std::erase_if(g_risers, [&](const Riser& r) { return r.h.get().get() == a_a; });
			// (Noah's crash at night 4, wave 5: a pathing worker thread read a freed path right after one of the dead "caught on
			// something" was set down near you) (and again, Nov 1: the same worker crash half a second after a set-down, with its
			// AI already stopped) - it is now taken out of the world altogether while it moves: AI stopped, the body disabled
			// (its path, its character controller and its havok let go cleanly), set down while disabled, enabled a moment
			// later and woken once its body is back
			EndCombat(a_a);
			a_a->EnableAI(false);
			a_a->Disable();
			const auto spot = SpawnSpot(a_player);
			const auto h = a_a->GetHandle();
			Tasks::Later(0.35f, [h, spot] {
				auto a = h.get();
				if (!a || a->IsDead() || a->IsDeleted()) return;
				a->SetPosition(spot, true);
				a->Enable(false);
				Tasks::Later(0.5f, [h] {
					auto a = h.get();
					auto* pc = RE::PlayerCharacter::GetSingleton();
					if (!a || !pc || a->IsDead() || a->IsDisabled() || a->IsDeleted()) return;
					if (!a->Is3DLoaded()) {
						a->EnableAI(true);  // (its body not back yet: awake, the chase finds it again)
						return;
					}
					a->MoveToNearestNavmesh();
					a->SetCollision(true);
					// (the deep review: its AI was woken and set hunting here, then stopped again at once by StartRise - two
					// switches in one frame on a body just moved) it comes back down a red beam like a fresh one, hidden and
					// still; the arrival wakes it and sets it on you
					StartRise(a.get(), pc);
				});
			});
		}
		void ShowRiser(RE::Actor* a_a, bool a_show)
		{
			if (auto* root = a_a ? a_a->Get3D() : nullptr) {
				if (a_show) root->GetFlags().reset(RE::NiAVObject::Flag::kHidden);
				else root->GetFlags().set(RE::NiAVObject::Flag::kHidden);
			}
		}
		void TickRisers(float a_delta)
		{
			for (auto& g : g_gates) {
				g.t += a_delta;
				if (!g.squad || g.t > 14.0f) continue;
				// (a handful's bodies come in one after another: its portal stays open while any of them is still to come)
				for (const auto& r : g_risers) if (r.squad == g.squad && (r.anim == 0 || r.anim == 4)) { g.busy = g.t; if (g.portal) Gun::HoldPortal(g.portal, 0.75f); break; }
			}
			std::erase_if(g_gates, [](const Gate& g) { return g.t - g.busy > 1.0f; });
			for (auto& r : g_risers) {
				auto a = r.h.get();
				// (Noah's crash: a freed city crumbled the dead as they rose, and one stepping out of its portal was sent after
				// you - StartCombat on a body already put away) a riser that was put away is let go
				if (!a || a->IsDisabled() || a->IsDeleted()) {
					if (static int told = 0; r.anim != 9 && told++ < 20) logger::info("riser: one of handful {} was put away before it came out", r.squad);
					r.t = 99;
					r.anim = 9;
					r.hidden = false;
					continue;
				}
				r.t += a_delta;
				if (r.hidden && a->IsDead()) ShowRiser(a.get(), true), r.hidden = false;   // (killed before it showed: never an unseen body)
				// the draugr's own summoned-from-the-grave animation (Undead Summons Emerge from the Ground replaces it):
				// any of the dead on a draugr skeleton (draugr, skeletons, ...) plays it standing on the floor; the rest climb
				// (Noah's plan: every one of the night's dead comes through the Curse's red portal; elites and bosses a bigger
				// one) - opened once it stands at the floor (Noah: "I hear the bubble but can't see it": it opened while the
				// body still lay under the ground, and had played out by the time it rose)
				const auto openPortal = [&] {
					if (r.portal) return;
					r.portal = true;
					// (the map crashed with a queue of art being built: only the near ones get a portal, a few at a time)
					static auto lastPortal = std::chrono::steady_clock::now() - std::chrono::seconds(5);
					auto* pc = RE::PlayerCharacter::GetSingleton();
					if (!pc || pc->GetPosition().GetDistance(a->GetPosition()) > 4500.0f || std::chrono::steady_clock::now() - lastPortal < std::chrono::milliseconds(120)) return;
					if (auto* ui = RE::UI::GetSingleton(); ui && ui->IsMenuOpen(RE::MapMenu::MENU_NAME)) return;
					lastPortal = std::chrono::steady_clock::now();
					if (auto* dh = RE::TESDataHandler::GetSingleton()) {
						const bool big = Director::IsBoss(a.get()) || g_elites.contains(a->GetFormID());
						if (auto* art = dh->LookupForm<RE::BGSArtObject>(big ? gen::kArtPortalBig : gen::kArtPortal, gen::kPlugin)) a->ApplyArtObject(art, big ? 3.0f : 2.4f);
					}
				};
				if (r.anim == 0) {
					if (a->Is3DLoaded()) {
						ShowRiser(a.get(), false), r.hidden = true;  // (unseen until it arrives)
					}
					// (Noah - the crawl out of the ground kept breaking: standing first, snapping under, frozen in its animation
					// after - then: "the lightning strikes are elites and bosses, a red lightning strike ... the normal enemies to be
					// the sunbeam from the sky animation that we made ... painted red instead of gold") each now stands on its floor
					// unseen and appears in the flash of its arrival: the Sky Beam in red for the common dead, a blood-red bolt of
					// lightning for the elites and bosses
					// (Noah's crash, 22:09: a worker thread fell over two seconds into a night, as the first arrivals' bodies came
					// in) a body is left a third of a second after it is built before it is moved and faded - its loading jobs
					// done - and its collision (off since it went under) is not touched again until it shows
					if (a->Is3DLoaded()) r.built += a_delta;
					if (r.built >= 0.35f) {
						// (Noah: "the enemies are frozen still when they first spawn in" - shown at alpha 0 to wait for its beam, it
						// could still be seen standing) kept wholly hidden until its beam has come
						const auto f = a->GetPosition();
						a->SetAlpha(0.0f);
						r.faded = true;
						const bool great = Director::IsBoss(a.get()) || g_elites.contains(a->GetFormID());
						r.t = 0;
						// (Dec 17, his pick: "Make the green the normal enemies and the red bosses and elites") every arrival comes
						// down in the night beam - the cursed altar's dark green for the common dead, his red one for elites and bosses
						(void)great;
						if (g_quietArrive.erase(a->GetFormID())) {
							// (Dec 17, his picks: "Green flare + smoke" on the seal's ring, no beam) the flare and smoke come now; it walks
							// out of the smoke 0.6 s in, as it clears
							Gun::PsysFxAt("CurseOfAlduin\\fx\\seal_emerge.nif", { a->GetPositionX(), a->GetPositionY(), r.floorZ }, 1.0f, 0.0f, 3.5f);   // (Dec 21: placed and counted from now, as every one-shot of ours)
							r.anim = 5, r.delay = 0.6f;
							continue;
						}
						r.gate = JoinGate(a.get(), r.floorZ, great, r.squad);
						if (static int told = 0; told++ < 40) logger::info("riser: {:08X} {} has its body - handful {}, portal {}", a->GetFormID(), a->GetName(), r.squad, r.gate);
						r.anim = 4, r.delay = 0.0f;
						continue;
					}
					if (r.t < 6.0f) continue;   // (its body not built yet: it waits, unseen)
					if (static int told = 0; told++ < 20) logger::info("riser: {:08X} {} had no body after 6 s - stands without an arrival", a->GetFormID(), a->GetName());
					// no body after 6 s: it simply stands there when it comes (nothing to show an arrival on)
					ShowRiser(a.get(), true), r.hidden = false;
					auto f = a->GetPosition();
					f.z = r.floorZ + 4.0f;
					a->SetPosition(f, true);
					a->SetCollision(true);
					a->EnableAI(true);
					r.anim = 9, r.t = 0;
					continue;
				}
				if (r.anim == 4 || r.anim == 5) {  // the red beam / the red bolt: it shows in the flash, and hunts at once
					// (Dec 23) its turn at the portal: the first opens it and steps out where it stood; each after it is set in the mouth, still
					// unseen and asleep, once the one before has walked clear, and shows a moment later
					bool shows = r.anim == 5 && r.t >= r.delay + 0.05f;
					if (r.anim == 4) {
						auto* g = GateOf(r.gate);
						if (!g) shows = r.t >= 0.5f;   // (its portal gone: it only fades in where it is)
						else {
							g->busy = g->t;
							Gun::HoldPortal(g->portal, 0.75f);
							if (!r.struck && g->portal == 0 && g->next <= 0.0f) {   // the first
								int waiting = 0;
								for (const auto& o : g_risers) if (&o != &r && o.anim == 0 && o.squad && o.squad == r.squad) ++waiting;
								const int most = std::min(kGateMost, g->count + waiting);
								r.struck = r.stepping = true, r.t = 0, r.delay = kRedBeamFall + kWakeBefore * 0.5f;
								g->next = 1e6f;
								// (Dec 23) you walked up to where it was to open: it opens somewhere else
								if (auto* pc = RE::PlayerCharacter::GetSingleton(); pc && std::hypot(pc->GetPositionX() - g->mouth.x, pc->GetPositionY() - g->mouth.y) < 700.0f) {
									auto to = SpawnSpot(pc);
									if (std::hypot(pc->GetPositionX() - to.x, pc->GetPositionY() - to.y) >= 700.0f) {
										to.z -= R.spawnHeightOffset;   // (SpawnSpot gives a point a little over the floor)
										if (const auto f = WalkTop(pc->GetParentCell(), to, 60.0f); f && std::abs(*f - to.z) < 80.0f) to.z = *f;
										if (static int told = 0; told++ < 20) logger::info("riser: you were too near portal {} - it opens at ({:.0f},{:.0f},{:.0f}) instead", g->id, to.x, to.y, to.z);
										g->mouth = to, r.floorZ = to.z;
										PlaceSolid(a.get(), to + RE::NiPoint3{ 0, 0, 6.0f });
									}
								}
								if (auto* pc = RE::PlayerCharacter::GetSingleton()) g->portal = Gun::OpenPortal(g->mouth, pc->GetPosition(), g->great, g->great ? 0.0f : 0.75f * static_cast<float>(most - 1));   // (Dec 22: the cursed portal, its mouth toward you)
								if (static int told = 0; told++ < 20) logger::info("riser: {:08X} {} opens a portal at ({:.0f},{:.0f},{:.0f}), {} to come", a->GetFormID(), a->GetName(), g->mouth.x, g->mouth.y, g->mouth.z, most);
							} else if (!r.struck && g->t >= g->next) {
								bool clear = true;
								if (auto l = g->last.get(); l && !l->IsDead() && !l->IsDisabled()) clear = std::hypot(l->GetPositionX() - g->mouth.x, l->GetPositionY() - g->mouth.y) > 58.0f;
								if (clear || g->t >= g->next + 0.8f) {   // (one that stands in the way: the next steps out beside it)
									r.struck = r.stepping = true, r.t = 0, r.delay = kWakeBefore;
									g->next = 1e6f;
									auto to = g->mouth;
									if (auto* pc = RE::PlayerCharacter::GetSingleton()) {
										auto d = pc->GetPosition() - to;
										const float n = std::max(1.0f, std::hypot(d.x, d.y)), side = clear ? Uniform(-16.0f, 16.0f) : (Uniform(0.0f, 1.0f) < 0.5f ? -58.0f : 58.0f);
										to.x += -d.y / n * side, to.y += d.x / n * side;
									}
									r.floorZ = g->mouth.z;
									to.z += 6.0f;
									PlaceSolid(a.get(), to);
								}
							}
							if (r.stepping && !r.awake && r.t >= 0.1f && !a->IsDead()) {
								r.awake = true;
								FreeFromEmerge(a.get());
								a->SetCollision(true);
								a->EnableAI(true);
								if (auto* pc = RE::PlayerCharacter::GetSingleton()) {
									const auto d = pc->GetPosition() - a->GetPosition();
									a->SetAngle({ 0.0f, 0.0f, std::atan2(d.x, d.y) });
									SafeCombat(a, pc);
									a->DrawWeaponMagicHands(true);
								}
							}
							// (it shows as it takes its first step, or when its time is up)
							shows = r.stepping && (r.t >= r.delay || (r.awake && r.t >= 0.5f && std::hypot(a->GetPositionX() - g->mouth.x, a->GetPositionY() - g->mouth.y) > 12.0f + (r.delay > kWakeBefore ? 0.0f : 60.0f)));
							if (!r.stepping && r.t > 14.0f) shows = true;   // (never left waiting: its turn never came)
							if (shows || a->IsDead()) {
								if (r.stepping) Gun::HeavePortal(g->portal);   // (Dec 23: the mouth heaves as one comes through)
								if (r.stepping) g->next = g->t + Uniform(0.05f, 0.25f);
								g->last = r.h;
								if (static int told = 0; told++ < 40) logger::info("riser: {:08X} {} steps out of portal {} ({:.1f} s after it opened)", a->GetFormID(), a->GetName(), g->id, g->t);
							}
						}
					}
					if (shows || a->IsDead()) {
						// (Noah: "they are half way into the ground then teleport to the surface then start moving ... make the enemies
						// fade in when they spawn so its not instant") still unseen as it's set on its floor; it fades in over the next
						// 0.6 s, a moment after the move has been made (anim 9)
						if (a->IsDead() && r.faded) a->SetAlpha(1.0f), r.faded = false;
						// (the log: "sank 50-80 into the ground" a moment after showing - with no collision while it waited it had
						// settled under the floor) set back on its floor as it shows, then solid
						a->SetCollision(true);   // (never off now; kept for one that was)
						if (r.hidden) a->SetAlpha(0.0f), ShowRiser(a.get(), true), r.hidden = false;   // (now in sight - at nothing, to fade in)
						if (!a->IsDead() && !r.awake) FreeFromEmerge(a.get());   // (no graph left mid-animation: it moves as it fades in)
						if (!r.awake) a->EnableAI(true);
						if (auto* pc = RE::PlayerCharacter::GetSingleton(); pc && !a->IsDead() && !r.awake) {
							const auto d = pc->GetPosition() - a->GetPosition();
							a->SetAngle({ 0.0f, 0.0f, std::atan2(d.x, d.y) });
							EndCombat(a);
							SafeCombat(a, pc);
						}
						if (g_elites.contains(a->GetFormID())) Forms::PlayAt(gen::Sound::champ_telegraph, a.get());
						r.anim = 9, r.t = 0, r.delay = 0.0f, r.beamed = true;   // (it fades in at once, over 0.6 s)
					}
					continue;
				}
				if (r.anim == 9) {  // risen: for two seconds more, anyone found sunk under the floor is set back on it
					if (r.faded) {   // (fading in: unseen for the first 0.15 s - its move made - then to whole over 0.6 s)
						const float al = std::clamp((r.t - r.delay) / (r.beamed ? 0.28f : 0.6f), 0.0f, 1.0f);
						a->SetAlpha(a->IsDead() ? 1.0f : al * al * (3.0f - 2.0f * al));
						if (al >= 1.0f || a->IsDead()) r.faded = false;
					}
					if ((r.t >= 2.0f && !r.faded) || r.t >= 3.5f || a->IsDead()) {
						if (r.faded) a->SetAlpha(1.0f), r.faded = false;
						if (!a->IsDead()) FreeFromEmerge(a.get());
						r.t = 99;
						continue;
					}
					// (Noah: "they disappear and then reappear a second later and then start moving" - the check below found them
					// "sunk" 60-80 though nothing had moved them, and hid them while it set them back) not for those that came
					// down a beam: they stand where they waited
					if (r.beamed) continue;
					// (Noah: "stuck in the floor for a moment") measured against the ground under it now - a ray from just over
					// its head - not the floor it rose from, and set back at most twice (a third time means the floor it
					// rose to was wrong: the body's own fall is right, and fighting it is the stutter)
					auto at = a->GetPosition();
					float ground = r.floorZ;
					if (const auto top = WalkTop(a->GetParentCell(), { at.x, at.y, r.floorZ }, 60.0f); top && std::abs(*top - r.floorZ) < 90.0f) ground = *top;
					// (Noah's tablet-night crash, 02:14: one body set back twice in two frames - two moves queued over each other
					// while its AI was being switched off and on, and a worker thread's job crashed 0.17 s later) once only now,
					// and the move given longer either side
					if (at.z < ground - 35.0f && r.resets < 1) {
						++r.resets;
						if (r.faded) r.delay = r.t + 0.6f, a->SetAlpha(0.0f);   // (still fading in: back to unseen until it's set back on the floor)
						const float sunk = ground - at.z;
						at.z = ground + 4.0f;
						// (Noah's crash: a worker thread's pathing/animation job read freed memory 0.7 s after one of these) set
						// back the way the stuck are: its AI stopped first (its path requests dropped), moved a moment later,
						// woken a moment after that
						a->EnableAI(false);
						const auto h = a->GetHandle();
						Tasks::Later(0.25f, [h, at] {
							auto b = h.get();
							if (!b || b->IsDead() || b->IsDisabled() || b->IsDeleted() || !b->Is3DLoaded()) { if (b && !b->IsDead() && !b->IsDisabled()) b->EnableAI(true); return; }
							PlaceSolid(b.get(), at);
							b->SetCollision(true);
							Tasks::Later(0.25f, [h] { if (auto c = h.get(); c && !c->IsDead() && !c->IsDisabled() && !c->IsDeleted()) c->EnableAI(true); });
						});
						static int told = 0;
						if (told++ < 30) logger::info("night: {:08X} {} sank {:.0f} into the ground {:.1f} s after rising - set back on the floor", a->GetFormID(), a->GetName(), sunk, r.t);
					}
					continue;
				}
				if (r.anim == 3) {  // getting up off the ground (unseen till the clip has it lying down)
					if (r.faded && (Undead::StandUpPosed(a.get()) >= 3 || r.t >= 0.6f || a->IsDead())) {
						a->SetAlpha(1.0f), r.faded = false;
						RiseDirt(a.get(), { a->GetPositionX(), a->GetPositionY(), r.floorZ });   // (the ground breaks as it shows)
					}
					if (r.t >= r.standFor || a->IsDead()) {
						if (r.faded) a->SetAlpha(1.0f), r.faded = false;
						a->EnableAI(true);
						r.anim = 9, r.t = 0;  // (then watched a moment: it must stay on the floor)
					}
					continue;
				}
				if (r.anim == 2) {  // through the portal: a moment to step out, then it hunts
					if (r.hidden && (r.t >= 0.35f || a->IsDead())) ShowRiser(a.get(), true), r.hidden = false;
					if (r.t >= 0.45f || a->IsDead()) {  // (Noah: "it takes them a few seconds before they chase me - make it instant") the moment it steps out
						a->EnableAI(true);
						// (Noah: "their AI gets confused and they just run in a random direction") it steps out facing you, its
						// hunt begun at once - no package of its own to wander off on first
						if (auto* pc = RE::PlayerCharacter::GetSingleton(); pc && !a->IsDead()) {
							const auto d = pc->GetPosition() - a->GetPosition();
							a->SetAngle({ 0.0f, 0.0f, std::atan2(d.x, d.y) });
							EndCombat(a);
							SafeCombat(a, pc);
						}
						r.anim = 9, r.t = 0;  // (then watched a moment: it must stay on the floor)
					}
					continue;
				}
				if (r.anim == 1) {
					if (r.hidden && (r.t >= 0.15f || a->IsDead())) ShowRiser(a.get(), true), r.hidden = false;  // (the emerge's first pose is under the ground)
					if (r.faded && (r.t >= 0.35f || a->IsDead())) a->SetAlpha(1.0f), r.faded = false;
					if (r.t >= 2.6f || a->IsDead()) {
						// (Noah: "I don't want any zombies to get stuck under the floor") stood on the floor, whatever the animation did
						if (r.faded) a->SetAlpha(1.0f), r.faded = false;
						if (static int told = 0; told++ < 30) logger::info("riser: {:08X} emerge ended {:.0f} from the floor", a->GetFormID(), a->GetPositionZ() - r.floorZ);
						FreeFromEmerge(a.get());
						if (auto at = a->GetPosition(); at.z < r.floorZ - 20.0f) {
							at.z = r.floorZ + 4.0f;
							a->SetPosition(at, true);
						}
						a->SetCollision(true);
						a->EnableAI(true);
						r.anim = 9, r.t = 0;  // (then watched a moment: it must stay on the floor)
					}
					continue;
				}
				const float u = std::clamp(r.t / kRiseTime, 0.0f, 1.0f), e = u * u * (3 - 2 * u);
				auto        at = a->GetPosition();
				if (u >= 1.0f || a->IsDead()) {
					at.z = r.floorZ + 4.0f;
					a->SetPosition(at, true);
					a->SetCollision(true);
					a->EnableAI(true);
					r.anim = 9, r.t = 0;  // (then watched a moment: it must stay on the floor)
					continue;
				}
				at.z = r.floorZ - kRiseDepth * (1.0f - e);
				a->SetPosition(at, true);
				if (!r.burst && u > 0.45f) {  // the second burst as the shoulders break the ground
					r.burst = true;
					RiseDirt(a.get(), { at.x, at.y, r.floorZ });
				}
			}
			for (auto& r : g_risers) {
				if (r.t >= 99 && (r.hidden || r.faded)) {
					if (auto a = r.h.get()) ShowRiser(a.get(), true), a->SetAlpha(1.0f);
					r.hidden = false, r.faded = false;
				}
			}
			std::erase_if(g_risers, [](const Riser& r) { return r.t >= 99; });
		}
		void EndRisers()  // (dawn, a load: anyone still under the ground is put on it)
		{
			for (auto& r : g_risers) {
				if (auto a = r.h.get(); a && !a->IsDisabled() && !a->IsDeleted()) {  // (the audit: not the ones just vanished)
					ShowRiser(a.get(), true);
					if (r.faded) a->SetAlpha(1.0f);
					auto at = a->GetPosition();
					at.z = r.floorZ + 4.0f;
					a->SetPosition(at, true);
					a->SetCollision(true);
					a->EnableAI(true);
				}
			}
			g_risers.clear(), g_gates.clear();
		}

		// (Noah: "stop the shield bashing - run straight at me instead of hesitating a few feet away and strafing") a
		// combat style made headlong in place: all offence, no circling, falling back, flanking, stalking or strafing,
		// no dueling or flanking stance, and no bashes
		void MakeHeadlong(RE::TESCombatStyle* cs)
		{
			if (!cs) return;
			cs->generalData.offensiveMult = 1.0f, cs->generalData.defensiveMult = 0.0f, cs->generalData.groupOffensiveMult = 1.0f;
			cs->generalData.avoidThreatChance = 0.0f, cs->generalData.meleeScoreMult = std::max(1.0f, cs->generalData.meleeScoreMult);
			cs->closeRangeData.circleMult = 0.0f, cs->closeRangeData.fallbackMult = 0.0f;
			cs->closeRangeData.flankDistanceMult = 0.0f, cs->closeRangeData.stalkTimeMult = 0.0f;
			cs->longRangeData.strafeMult = 0.0f;
			cs->meleeData.bashMult = 0.0f, cs->meleeData.bashRecoilMult = 0.0f, cs->meleeData.bashAttackMult = 0.0f, cs->meleeData.bashPowerAttackMult = 0.0f;
			cs->flags.reset(RE::TESCombatStyle::FLAG::kDuelingStyle, RE::TESCombatStyle::FLAG::kFlankingStyle);
			cs->flightData.groundAttackChance = 1.0f, cs->flightData.groundAttackTimeMult = 3.0f;
			cs->flightData.perchAttackChance = 0.0f, cs->flightData.diveBombChance = 0.0f, cs->flightData.hoverChance = 0.1f;
		}
		// (Noah: "when a restless ragdrogger spawns, it summons this really loud green orb ... it doesn't do anything"; "I don't
		// want them to use the disarm shout at all ... the push shout is okay for 1 in 5 Draugr at random") the mod creatures'
		// own extras trimmed: no conjuring (Immersive Creatures' Rag Draugr carry a rat-swarm summon that never comes), never
		// the disarming shout, never a ward (a Dragon Priest hid behind his while he backed away); of those left with a shout,
		// one in five may use it - the rest are held from it
		bool HasArchetype(RE::MagicItem* a_m, RE::EffectSetting::Archetype a_a)
		{
			if (!a_m) return false;
			for (auto* e : a_m->effects) if (e && e->baseEffect && e->baseEffect->GetArchetype() == a_a) return true;
			return false;
		}
		// a cloak spell anywhere on it: its own list, the forms it is made from, or handed to the body
		bool UsesCloak(RE::Actor* a_actor)
		{
			auto* base = a_actor ? a_actor->GetActorBase() : nullptr;
			std::vector<RE::TESNPC*> chain;
			auto add = [&](RE::TESNPC* n) { if (n && std::ranges::find(chain, n) == chain.end()) chain.push_back(n); };
			add(base);
			if (base) add(base->faceNPC);
			for (std::size_t i = 0; i < chain.size() && chain.size() < 12; ++i)
				if (auto* t = chain[i]->baseTemplateForm ? chain[i]->baseTemplateForm->As<RE::TESNPC>() : nullptr) add(t);
			for (auto* npc : chain)
				if (auto* list = npc->actorEffects)
					for (std::uint32_t i = 0; list->spells && i < list->numSpells; ++i)
						if (HasArchetype(list->spells[i], RE::EffectSetting::Archetype::kCloak)) return true;
			if (a_actor) for (auto* sp : a_actor->GetActorRuntimeData().addedSpells) if (HasArchetype(sp, RE::EffectSetting::Archetype::kCloak)) return true;
			return false;
		}
		bool Tame(RE::Actor* a_actor, int a_kind)
		{
			auto* base = a_actor ? a_actor->GetActorBase() : nullptr;
			bool  shouts = false;
			// (Noah: "the higher level Draugr are still doing the knockback effect") a levelled draugr's shouts can come from the
			// forms it was made from - its face, the templates it inherits its spells from - not its own list: every one of them
			// cleared, not just the body's own
			std::vector<RE::TESNPC*> chain;
			auto add = [&](RE::TESNPC* n) { if (n && std::ranges::find(chain, n) == chain.end()) chain.push_back(n); };
			add(base);
			if (base) add(base->faceNPC);
			for (std::size_t i = 0; i < chain.size() && chain.size() < 12; ++i)
				if (auto* t = chain[i]->baseTemplateForm ? chain[i]->baseTemplateForm->As<RE::TESNPC>() : nullptr) add(t);
			const bool dragon = a_actor && a_actor->HasKeywordString("ActorTypeDragon");
			std::size_t dropped = 0, silenced = 0;
			for (auto* npc : chain) {
				auto* list = npc->actorEffects;
				if (!list) continue;
				std::vector<RE::SpellItem*> drop;
				for (std::uint32_t i = 0; list->spells && i < list->numSpells; ++i) {
					auto* sp = list->spells[i];
					if (!sp) continue;
					if ((a_kind != 2 && HasArchetype(sp, RE::EffectSetting::Archetype::kSummonCreature)) || HasArchetype(sp, RE::EffectSetting::Archetype::kAccumulateMagnitude)) drop.push_back(sp);
				}
				for (auto* sp : drop) list->RemoveSpell(sp);
				std::vector<RE::TESShout*> gone;
				// (Noah: "i dont want any shout enemies either") at night no one but the dragons shouts: every shout taken
				for (std::uint32_t i = 0; list->shouts && i < list->numShouts; ++i) {
					auto* sh = list->shouts[i];
					if (!sh) continue;
					if (!dragon) { gone.push_back(sh); continue; }
					bool disarm = false;
					for (auto& v : sh->variations) disarm |= HasArchetype(v.spell, RE::EffectSetting::Archetype::kDisarm);
					if (disarm) gone.push_back(sh);
					else shouts = true;
				}
				for (auto* sh : gone) list->RemoveShout(sh);
				dropped += drop.size(), silenced += gone.size();
			}
			// (and a shout it was handed at its making - added to the body itself - taken off too)
			if (a_actor && !dragon) {
				auto& added = a_actor->GetActorRuntimeData().addedSpells;
				std::vector<RE::SpellItem*> voice;
				for (auto* sp : added) if (sp && sp->GetSpellType() == RE::MagicSystem::SpellType::kVoicePower) voice.push_back(sp);
				for (auto* sp : voice) a_actor->RemoveSpell(sp);
				silenced += voice.size();
			}
			if (dropped || silenced) {
				static int told = 0;
				if (told++ < 12) logger::info("night: {} - {} spells and {} shouts taken away (its {} forms)", a_actor->GetName(), dropped, silenced, chain.size());
			}
			// (the audit: the AI reads the high process's voice recovery time, not the actor's voiceTimer) held each pass in
			// KeepThemComing; dragons keep their breath
			return shouts && a_actor && !a_actor->HasKeywordString("ActorTypeDragon") && std::uniform_int_distribution<int>(1, 5)(g_rng) != 1;
		}
		void HoldVoice(RE::Actor* a_actor)
		{
			auto* proc = a_actor ? a_actor->GetActorRuntimeData().currentProcess : nullptr;
			if (proc && proc->high) proc->high->voiceRecoveryTime = 1.0e6f;
		}
		// (Noah: "The enemies got in the way of the tablet clip") dev calm: the night goes on (the Tablet stays down) but none
		// of the dead rise
		bool g_devCalm = false;
		std::unordered_set<RE::FormID> g_devShown;   // (foeshow's: never crumbled by day - they stand to be photographed)
		bool g_devShowing = false;                   // (foeshow raising one: any kind, a cloak and all)
		std::atomic<bool> g_lostYou{ false };   // (Nightfall: the dead don't know where you are)
		void Vanish(RE::Actor* a);   // (below)
		// (Noah, Dec 2: his Sounds tab) each boss, mini-boss and word-dragon arrives with its own sound
		std::optional<gen::Sound> ArriveOf(int a_row)
		{
			using S = gen::Sound;
			static constexpr std::pair<std::string_view, S> kArrive[] = { { "boss2", S::sx_huntingking_arrive }, { "boss3", S::sx_gehenoth_arrive },
				{ "boss4", S::sx_grahzah_arrive }, { "mb_minotaur_lord", S::sx_minotaur_arrive }, { "mb_giant_brute", S::sx_giantbrute_arrive },
				{ "mb_ogrim_lord", S::sx_ogrimlord_arrive }, { "mb_dragon", S::sx_plaguedragon_arrive }, { "echo_alduin", S::sx_echoalduin_arrive },
				{ "wyrm_slen", S::sx_sanguine_arrive }, { "wyrm_tiid", S::sx_aether_arrive }, { "wyrm_vo", S::sx_otherworld_arrive } };
			if (a_row < 0 || a_row >= static_cast<int>(gen::kEnemies.size())) return std::nullopt;
			for (const auto& [id, s] : kArrive) if (gen::kEnemies[a_row].id == id) return s;
			return std::nullopt;
		}
		RE::FormID g_spawnBase = 0;   // (a trial's own creature: Skyrim.esm's base in the night's row's place)
		bool SpawnOne(RE::PlayerCharacter* a_player, int a_force = -1, const RE::NiPoint3* a_at = nullptr)
		{
			if (g_devCalm) return false;
			auto pick = a_force >= 0 ? std::optional<std::size_t>(static_cast<std::size_t>(a_force)) : PickEnemy();
			if (!pick) {
				return false;
			}
			// (Noah: the four common kinds spread across the night by their own weights - the sheet - no longer re-rolled
			// out of the Risen Dead's row)
			std::optional<Undead::Type> rolled;
			auto* cell = a_player->GetParentCell();
			if (!cell) return false;  // (the audit: a trial's raise could come before you stand in a cell)
			const bool interior = cell->IsInteriorCell();
			RE::NiPoint3 pos = a_at ? *a_at : SpawnSpot(a_player);
			if (a_at && !interior) {
				// (Dec 4, the city tests: a seal's guard in Solitude rose on the land far under the arch's streets) the floor at the
				// spot first, the land only where there is none
				float land = 0;
				const bool gotLand = RE::TES::GetSingleton()->GetLandHeight(pos, land);
				if (!gotLand || pos.z - land > 400.0f) {   // (far over the land: the floor just under the spot)
					if (const auto floor = WalkTop(cell, pos, 80.0f)) pos.z = *floor + R.spawnHeightOffset;
					else if (gotLand) pos.z = land + R.spawnHeightOffset;
				} else {
					pos.z = land + R.spawnHeightOffset;
				}
			}

			auto* npc = g_spawnBase ? RE::TESDataHandler::GetSingleton()->LookupForm<RE::TESNPC>(g_spawnBase, "Skyrim.esm") : ResolveSpawnable(Forms::Enemy(*pick), a_player);
			if (!npc) {
				logger::warn("could not resolve {} to an NPC", gen::kEnemies[*pick].id);
				return false;
			}
			// (the audit: placed at you and slid to the spawn point, its parent cell stayed yours - its navmesh snap searched
			// your cell, and one set down in the next cell could sit there without ever getting a body) made where it stands,
			// in that spot's own cell
			RE::NiPointer<RE::TESObjectREFR> ref;
			const bool fromPoint = !a_at && g_spotBaseSet && !interior && std::hypot(g_spotBase.x - pos.x, g_spotBase.y - pos.y) < 400.0f;
			g_spotBaseSet = false;
			if (auto* mark = fromPoint ? SpawnMark(a_player, g_spotBase) : nullptr) {
				ref = mark->PlaceObjectAtMe(npc, false);
				if (auto* ac = ref ? ref->As<RE::Actor>() : nullptr) ac->SetPosition(pos, true);  // (a step off its point, clear of the others)
			} else if (auto* tcell = interior ? cell : RE::TES::GetSingleton()->GetCell(pos); tcell && tcell->IsAttached()) {
				const auto d = a_player->GetPosition() - pos;
				ref = RE::TESDataHandler::GetSingleton()->CreateReferenceAtLocation(npc, pos, { 0.0f, 0.0f, std::atan2(d.x, d.y) }, tcell, interior ? nullptr : a_player->GetWorldspace(), nullptr, nullptr, {}, false, true).get();
			}
			const bool placed = static_cast<bool>(ref);
			if (!ref) ref = a_player->PlaceObjectAtMe(npc, false);
			auto* actor = ref ? ref->As<RE::Actor>() : nullptr;
			if (!actor) {
				logger::warn("spawn failed for {}", gen::kEnemies[*pick].id);
				return false;
			}
			if (!placed) actor->SetPosition(pos, true);
			actor->MoveToNearestNavmesh();
			// on the floor itself: standing at floor level, never under it (a little over it, they settle)
			{
				auto at = actor->GetPosition();
				// (Noah: "stuck in the floor", "stuck on porches") the navmesh's height is the ground it walks on; a ray from
				// over its head only lifts it for a bump in the ground a step high, never onto a porch, a cart or a fence
				if (auto top = WalkTop(cell, at, 45.0f); top && *top > at.z - 40.0f && *top < at.z + 40.0f) {
					at.z = *top + 6.0f;
					actor->SetPosition(at, true);
				}
			}

			// Round health (BO3 curve). Permanent modifier so leveled base health doesn't matter.
			auto*       av = actor->AsActorValueOwner();
			const auto& kindRow = gen::kEnemies[*pick];
			// which of the new dead it is (Undead.cpp): its body, its gait and its own attacks
			const std::string_view rowId = kindRow.id;
			std::optional<Undead::Type> type;
			if (!kindRow.rig || g_spawnBase) {
				// a creature from the party's mods: its own body, animations and attacks (no rig, no Undying body type)
			} else if (rolled) {
				type = rolled;
			} else if (rowId == "zombie" || rowId == "runner" || rowId == "volatile") {
				type = Undead::Type::Runner;  // (Noah: the Risen Dead fast melee; the Brute's slowness is its row's)
			} else if (rowId == "wailer" || rowId == "mage") {
				type = Undead::Type::Wailer;  // (the Grave Witch: the summoning scream - Undead; her bolt: SetEyes)
			} else if (rowId == "girl") {
				type = Undead::Type::Shambler;  // (Noah: slower, a little more health, slower swings)
			} else if (rowId == "bloater") {
				type = Undead::Type::Bloater;
			} else if (rowId == "shadow") {
				type = Undead::Type::Stalker;
			} else if (rowId == "boss") {
				type = Undead::Type::Wyrm;
			} else if (kindRow.kind == 1) {
				type = Undead::Type::Reaper;
			} else if (kindRow.kind == 2) {
				type = Undead::Type::Necro;
			}
			const int   theme = ThemeNowImpl();
			const float want = HealthFor(g_current) * kindRow.healthMult * (type ? Undead::HealthMult(*type) : 1.0f) * Settings::UndeadHealthMult() * (theme >= 0 ? gen::kEvents[theme].waveHp : 1.0f);
			av->ModActorValue(RE::ACTOR_VALUE_MODIFIER::kPermanent, RE::ActorValue::kHealth, want - av->GetPermanentActorValue(RE::ActorValue::kHealth));

			// BO3 tuning: speed tier by round, damage comes from our hit rule (weapon damage turned down),
			// and no faction ties so they only go for players and NPCs leave them alone.
			float speed = 100.0f;
			for (const auto& tier : gen::kSpeedTiers) {
				if (Pace(g_current) >= tier[0]) {  // (the paced night)
					speed = tier[1];
				}
			}
			speed *= kindRow.speedMult * (g_event >= 0 ? gen::kEvents[g_event].speedMult : g_waveTheme >= 0 ? gen::kEvents[g_waveTheme].waveSpeed : 1.0f) * (type ? Undead::SpeedMult(*type) : 1.0f);
			av->ModActorValue(RE::ACTOR_VALUE_MODIFIER::kPermanent, RE::ActorValue::kSpeedMult, speed - av->GetBaseActorValue(RE::ActorValue::kSpeedMult));
			av->SetActorValue(RE::ActorValue::kAttackDamageMult, gen::kZombieWeaponDamageMult * (type ? Undead::DamageMult(*type) : 1.0f));
			av->SetActorValue(RE::ActorValue::kConfidence, 4);
			if (gen::kIgnoreNpcs) {
				if (auto* base = actor->GetActorBase()) {
					for (auto& f : base->factions) {
						if (f.faction) {
							actor->RemoveFromFaction(f.faction);
						}
					}
				}
				// One undead faction: allies to each other (no infighting), enemies of the player. Aggressive (not
				// very aggressive) so neutral townsfolk and each other are ignored; KeepThemComing keeps them on players.
				if (auto* fac = RE::TESDataHandler::GetSingleton()->LookupForm<RE::TESFaction>(gen::kUndeadFaction, gen::kPlugin)) {
					actor->AddToFaction(fac, 0);
				}
				av->SetActorValue(RE::ActorValue::kAggression, 1);
			}
			// Armed: an ancient Nord sword, an iron sword or a dagger (bare-handed undead swing slowly); the Iron
			// Reaper swings its scythe two-handed; necromancers fight with spells; raised skeletons keep their own.
			const std::string_view eid = gen::kEnemies[*pick].id;
			const std::uint32_t    own = !kindRow.rig ? 0 : eid == "bonebrute" ? gen::kZombieClaws : kindRow.kind == 1 ? gen::kReaperScythe : eid == "boss" ? gen::kWyrmClaws : eid == "shadow" ? gen::kShadowClaws : (eid == "zombie" || eid == "runner" || eid == "wailer" || eid == "bloater" || eid == "lich" || eid == "volatile" || eid == "mage" || eid == "girl") ? gen::kZombieClaws : 0;
			if (own) {  // their own fighting style: the Reaper's scythe, Grimmvar's raking claws, the Gloomstalker's quick slashes
				if (auto* w = RE::TESDataHandler::GetSingleton()->LookupForm<RE::TESObjectWEAP>(own, gen::kPlugin)) {
					// (Noah: "some of them carry weapons") nothing else in their hands or packs: every other weapon and
					// shield goes, so only their own (unseen) claws are swung
					auto other = actor->GetInventory([w](RE::TESBoundObject& a_obj) {
						if (&a_obj == w) return false;
						if (a_obj.IsWeapon() || a_obj.IsAmmo()) return true;
						auto* ar = a_obj.As<RE::TESObjectARMO>();
						return ar && ar->IsShield();
					});
					for (auto& [obj, data] : other) {
						if (data.first > 0) actor->RemoveItem(obj, data.first, RE::ITEM_REMOVE_REASON::kRemove, nullptr, nullptr);
					}
					if (auto* lh = actor->GetEquippedObject(true); lh && lh != w) {
						if (auto* b = lh->As<RE::TESBoundObject>()) RE::ActorEquipManager::GetSingleton()->UnequipObject(actor, b);
					}
					RE::ActorEquipManager::GetSingleton()->EquipObject(actor, w);
				}
			} else if (kindRow.rig && kindRow.kind == 0 && !actor->GetEquippedObject(false)) {
				static constexpr RE::FormID kBlades[] = { 0x02C66F, 0x012EB7, 0x01397E, 0x02C66F };
				if (auto* w = RE::TESForm::LookupByID<RE::TESObjectWEAP>(kBlades[std::uniform_int_distribution<int>(0, 3)(g_rng)])) {
					actor->AddObjectToContainer(w, nullptr, 1, nullptr);
					RE::ActorEquipManager::GetSingleton()->EquipObject(actor, w);
				}
			}
			// Close range only: bows, crossbows, staves, arrows and attack spells go; swords, axes and maces stay.
			// (Necromancers keep their spells: they are the ranged ones.)
			if (kindRow.kind != 2) {
				auto ranged = [](RE::TESBoundObject& a_obj) {
					if (a_obj.IsAmmo()) {
						return true;
					}
					auto* w = a_obj.As<RE::TESObjectWEAP>();
					return w && (!gen::kZombieMeleeWeapons || w->IsBow() || w->IsCrossbow() || w->IsStaff());
				};
				auto inv = actor->GetInventory(ranged);
				for (auto& [obj, data] : inv) {
					if (data.first > 0) {
						actor->RemoveItem(obj, data.first, RE::ITEM_REMOVE_REASON::kRemove, nullptr, nullptr);
					}
				}
				for (bool left : { false, true }) {
					if (auto* eq = actor->GetEquippedObject(left)) {
						if (auto* b = eq->As<RE::TESBoundObject>(); b && eq->IsWeapon() && ranged(*b)) {
							RE::ActorEquipManager::GetSingleton()->UnequipObject(actor, b);
						}
					}
				}
				if (auto* base = actor->GetActorBase(); base && base->actorEffects) {
					auto* list = base->actorEffects;
					for (std::uint32_t i = 0; list->spells && i < list->numSpells; ++i) {
						auto* sp = list->spells[i];
						if (sp && sp->GetCastingType() != RE::MagicSystem::CastingType::kConstantEffect && (sp->GetDelivery() != RE::MagicSystem::Delivery::kSelf || !kindRow.rig)) {  // (a mod's creature loses its cloaks too: its fire burns through the hit rule)
							actor->RemoveSpell(sp);
						}
					}
				}
				actor->GetActorRuntimeData().selectedSpells[0] = nullptr;
				actor->GetActorRuntimeData().selectedSpells[1] = nullptr;
			}
			if (!kindRow.rig && kindRow.kind == 2) {
				av->SetActorValue(RE::ActorValue::kDestruction, 10.0f);
				av->SetActorValue(RE::ActorValue::kConjuration, 10.0f);
				av->SetActorValue(RE::ActorValue::kArchery, 15.0f);
			}
			if (gen::kEnemies[*pick].elite) {
				const float want = HealthFor(g_current) * gen::elite::healthMult * Settings::UndeadHealthMult();
				av->ModActorValue(RE::ACTOR_VALUE_MODIFIER::kPermanent, RE::ActorValue::kHealth, want - av->GetPermanentActorValue(RE::ActorValue::kHealth));
				g_elites[actor->GetFormID()] = { actor->GetHandle(), 3.0f, 5.0f, false };
			}
			g_ours[actor->GetFormID()] = *pick;
			// (the audit: a combat style is shared - a vanilla human style edited here made followers and townsfolk fight
			// headlong too) a person's vanilla style is left alone; creatures' and the mods' own styles are made headlong
			if (auto* base = actor->GetActorBase()) {
				auto* cs = base->GetCombatStyle();
				auto* file = cs ? cs->GetFile(0) : nullptr;
				const std::string_view fn = file ? file->GetFilename() : std::string_view{};
				const bool vanilla = fn == "Skyrim.esm" || fn == "Update.esm" || fn == "Dawnguard.esm" || fn == "HearthFires.esm" || fn == "Dragonborn.esm";
				const bool person = actor->GetRace() && actor->GetRace()->GetPlayable();
				if (!(vanilla && person)) MakeHeadlong(cs);
			}
			// (Dec 5, the Easter egg pass: the Elixir's last step never came - its Matriarch, a Winged Twilight, wears a cloak spell and
			// was put away as she rose) a champion, a boss of a quest or a trial's elite, raised through its portal, keeps its cloak
			if (kindRow.bossEvery <= 0 && g_summonRaise == 0 && !g_devShowing && UsesCloak(actor)) {
				g_cloakBanned.insert(*pick);
				logger::warn("night: {} ({}) fights in a cloak spell - put away, its kind rises no more", actor->GetName(), kindRow.id);
				Vanish(actor);
				return false;
			}
			const bool tamed = Tame(actor, kindRow.kind);
			const bool mute = kindRow.bossEvery <= 0 && tamed;
			av->SetActorValue(RE::ActorValue::kConfidence, 4.0f);  // (foolhardy: never hangs back)
			av->SetActorValue(RE::ActorValue::kAggression, 2.0f);
			if (const float hm = Director::HarmMult(actor); hm < 0.999f) {  // (Noah: the harpies hit far too hard) its blows weaker too
				av->SetBaseActorValue(RE::ActorValue::kAttackDamageMult, hm);
			}
			g_alive.push_back({ actor->GetHandle(), *pick });
			if (const auto arr = ArriveOf(static_cast<int>(*pick))) Forms::Play(*arr);   // (his Sounds tab: its arrival)
			g_alive.back().fid = actor->GetFormID();
			g_alive.back().mute = mute;
			if (kindRow.kind == 2) g_alive.back().hook = Uniform(2.0f, 7.0f);  // (the audit: casters raised together hexed in step)
			if (mute) HoldVoice(actor);
			if (type) {
				Undead::Assign(actor, *type);
			}
			if (kindRow.rig && rowId != "death_hound" && rowId != "skeleton") {
				Undead::SetEyes(actor, rowId);
			}
			if (type) Undead::SetPace(actor, speed / 100.0f);  // (after its row's clips are known: the mage keeps the game's own pace)
			// (Noah: "something better for the spawns instead of coming from the ground - it's constantly looking broken; summon
			// portals with really low audio at the spawn points") every one of the night's dead steps out of the Curse's red
			// portal now, its whoosh barely above a breath (no ground burst, no climbing out)
			g_summoned.insert(actor->GetFormID());
			StartRise(actor, a_player);
			return true;
		}

		// (Dec 23) the handful being raised now: how many are left of how many, and where the first stands
		struct Squad { int id = 0, left = 0, size = 0; float waited = 0; bool placed = false; RE::NiPoint3 at; };
		Squad g_squad;
		int   g_squadIds = 0;
		// clear floor beside the first of a handful, on its level, nothing between them, a body's width from everyone
		std::optional<RE::NiPoint3> BesideSpot(RE::PlayerCharacter* a_player, const RE::NiPoint3& a_by)
		{
			auto* cell = a_player->GetParentCell();
			if (!cell) return std::nullopt;
			for (int n = 0; n < 16; ++n) {
				const float ang = Uniform(0.0f, 6.2832f), r = 95.0f + 12.0f * static_cast<float>(n);
				RE::NiPoint3 q{ a_by.x + std::cos(ang) * r, a_by.y + std::sin(ang) * r, a_by.z };
				const auto floor = WalkTop(cell, q, 70.0f);
				if (!floor || std::abs(*floor - a_by.z) > 60.0f) continue;
				q.z = *floor;
				if (WallBetween(cell, a_by + RE::NiPoint3{ 0, 0, 70.0f }, q + RE::NiPoint3{ 0, 0, 70.0f })) continue;
				bool clear = q.GetDistance(a_player->GetPosition()) > 260.0f;
				for (const auto& z : g_alive) {
					if (!clear) break;
					if (auto za = z.handle.get(); za && !za->IsDead() && std::hypot(za->GetPositionX() - q.x, za->GetPositionY() - q.y) < 75.0f) clear = false;
				}
				if (clear) return q;
			}
			return std::nullopt;
		}

		bool IsOurs(RE::Actor* a) { return a && g_ours.contains(a->GetFormID()); }

		// ---- telegraphed hazards: a mark on the ground, then it erupts; stand clear or be hurt (boss and champions) ----
		struct Hazard
		{
			RE::NiPoint3     at;
			float            t, radius, share;  // seconds to go, reach, share of the player's health
			std::string_view look;              // blast name (Gun::FxBlast)
			bool             stagger;
		};
		std::vector<Hazard> g_hazards;
		// (the stability audit: actors teleported with their AI running - the pathing crash on a worker thread) a blink: its AI
		// stopped first, set down a moment later, woken a moment after that (then a_after)
		void Blink(RE::Actor* a_a, RE::NiPoint3 a_at, bool a_wake = true, std::function<void(RE::Actor*)> a_after = {})
		{
			if (!a_a) return;
			a_a->EnableAI(false);
			Tasks::Later(0.05f, [h = a_a->GetHandle(), a_at, a_wake, after = std::move(a_after)]() mutable {
				auto a = h.get();
				if (!a || a->IsDead() || a->IsDisabled() || a->IsDeleted() || !a->Is3DLoaded()) {
					if (a && !a->IsDead() && !a->IsDisabled()) a->EnableAI(true);
					return;
				}
				a->SetPosition(a_at, true);
				if (!a_wake) return;
				Tasks::Later(0.1f, [h, after = std::move(after)] {
					auto b = h.get();
					if (!b || b->IsDead() || b->IsDisabled() || b->IsDeleted()) return;
					b->EnableAI(true);
					if (after) after(b.get());
				});
			});
		}
		void Hazards(RE::PlayerCharacter* a_player, float a_delta)
		{
			// (the audit: six casters' hexes and the Ash Fall's overlapping blasts landed together) one hazard's hurt every 0.35 s
			static float gap = 0;
			gap -= a_delta;
			for (auto& h : g_hazards) {
				if ((h.t -= a_delta) > 0) {
					continue;
				}
				Gun::FxBlast(h.look, h.at);
				const auto  pp = a_player->GetPosition();
				const float d = std::hypot(pp.x - h.at.x, pp.y - h.at.y);
				if (d < h.radius && std::abs(pp.z - h.at.z) < 220.0f && !a_player->IsDead() && gap <= 0) {
					gap = 0.35f;
					auto* pav = a_player->AsActorValueOwner();
					Perks::DamagePlayer(pav->GetPermanentActorValue(RE::ActorValue::kHealth) * h.share * Settings::UndeadDamageMult());
					if (h.stagger) {
						a_player->SetGraphVariableFloat("staggerMagnitude", 0.6f);
						a_player->NotifyAnimationGraph("staggerStart");
					}
					std::scoped_lock l(Hud::Lock());
					Hud::Edit().hurtTime = 0.9f;
				}
			}
			std::erase_if(g_hazards, [](const Hazard& h) { return h.t <= 0; });
		}
		RE::NiPoint3 OnGround(RE::NiPoint3 a_at)
		{
			float z = a_at.z;
			if (RE::TES::GetSingleton()->GetLandHeight(a_at, z) && std::abs(z - a_at.z) < 400.0f) {
				a_at.z = z;
			}
			return a_at;
		}

		// ---- Grimmvar, the Undying Wyrm (sheet: boss) ----
		struct BossState
		{
			RE::ActorHandle handle;
			float           spawnIn{ -1 };  // seconds until it rises this night (-1 = not tonight)
			float           breath{ 0 }, roar{ 0 }, summon{ 0 }, step{ 0 }, slam{ 0 }, eruption{ 0 }, meteors{ 0 }, slamWindup{ -1 }, breathWind{ -1 };
			float           combo{ 0 }, comboT{ 0 }, leapT{ -1 };  // Rending Flurry cooldown / time to the next rake; Wyrm Leap airtime
			int             comboLeft{ 0 };
			RE::NiPoint3    leapAt{};
			bool            enraged{ false };
			bool            slainTonight{ false };  // one Grimmvar a night: once he falls nothing calls him again before dawn
			float           maxHp{ 1 };
		} g_boss;

		// The bosses take turns: the first on night 10, the next on night 20, and round again (each time on a later,
		// harder night). Host and party agree, since the night number is shared.
		// (Noah: Grimmvar is one of Diverse Dragons' own) the Herald (row herald, the Dark Dragon) comes only on the
		// Fog Nights, once Alduin's Bane is done; the every-tenth-night bosses take turns without him
		bool g_wantHerald = false;
		int  HeraldRow()
		{
			for (int i = 0; i < static_cast<int>(gen::kEnemies.size()); ++i) {
				if (gen::kEnemies[i].id == std::string_view("herald")) return Forms::Enemy(i) ? i : -1;
			}
			return -1;
		}
		int BossEvery()   // (the boss rows' own: every 5th night)
		{
			for (const auto& e : gen::kEnemies) if (e.bossEvery > 0 && e.id != std::string_view("herald")) return e.bossEvery;
			return 5;
		}
		int BossRow()
		{
			if (g_wantHerald) {
				if (const int h = HeraldRow(); h >= 0) return h;
			}
			int rows[16], n = 0, every = 10;
			for (int i = 0; i < static_cast<int>(gen::kEnemies.size()) && n < 16; ++i) {
				if (gen::kEnemies[i].bossEvery > 0 && gen::kEnemies[i].id != std::string_view("herald") && Forms::Enemy(i)) {
					rows[n++] = i, every = gen::kEnemies[i].bossEvery;
				}
			}
			// (Noah, 2026-11-26, Decisions: "A kept mini-boss as the night-5 boss") the first boss night (night 5) is one of the
			// mini-bosses he kept - the Giant Brute Berserker, the Minotaur Lord, the Ogrim Lord or the Plague Dragon - in turn by save
			if (g_current < 2 * every) {
				static constexpr std::string_view kFirst[] = { "mb_giant_brute", "mb_minotaur_lord", "mb_ogrim_lord", "mb_dragon" };
				int ok[4], m = 0;
				for (auto id : kFirst)
					for (int i = 0; i < static_cast<int>(gen::kEnemies.size()); ++i)
						if (gen::kEnemies[i].id == id && gen::kEnemies[i].minRound < 999 && Forms::Enemy(i)) ok[m++] = i;
				static const int seed = static_cast<int>(std::random_device{}() % 997);   // (one pick a session: the same one all night)
				if (m > 0) return ok[(seed + g_current) % m];
			}
			if (n == 0) {
				return -1;
			}
			const int turn = std::max(0, g_current / std::max(1, every) - 2);
			return rows[turn % n];
		}

		std::string BossName()
		{
			const int row = BossRow();
			return row >= 0 ? std::string(gen::kEnemies[row].label) : std::string("The Herald");
		}

		void CastAt(RE::Actor* a_caster, int a_spell, RE::Actor* a_target, float a_strength = 1.0f)
		{
			auto* m = Forms::Spell(a_spell);
			if (m && a_caster) {
				if (auto* c = a_caster->GetMagicCaster(RE::MagicSystem::CastingSource::kInstant)) {
					c->CastSpellImmediate(m, false, a_target, a_strength, false, 0.0f, a_caster);
				}
			}
		}

		void PublishBoss(RE::Actor* a_boss)
		{
			std::scoped_lock l(Hud::Lock());
			auto& h = Hud::Edit();
			if (!a_boss || a_boss->IsDead()) {
				h.bossName.clear();
				return;
			}
			if (const int br = BossRow(); br >= 0 && br < static_cast<int>(gen::kEnemies.size())) h.bossName = std::string(gen::kEnemies[br].label);  // (the audit: no boss row - no name, no crash)
			h.bossHp = std::max(0.0f, a_boss->AsActorValueOwner()->GetActorValue(RE::ActorValue::kHealth)) / g_boss.maxHp;
			h.bossEnraged = g_boss.enraged;
		}

		// ---- the cities' champions (sheet: curse.rites, type champion): a named undead hunted for a rite ----
		struct Champion
		{
			RE::ActorHandle handle;
			int             town{ -1 };
			std::string     name;
			float           maxHp{ 1 };
			bool            slainTonight{ false };
			int             phase{ 0 };      // (Noah: the three dragons and the Echo of Alduin - "Enrage phases") 1 below half, 2 below a quarter
			float           rain{ 0 };       // seconds to its next fire rain (phase 1 and 2)
		} g_champ;
		// the mini-boss down: a wonder part for you - the next one you're missing - and the same for everyone in the party
		// (each game gives its own: NetFollow sees the host's count go up); all the parts already found: a reforge's worth
		std::uint8_t g_miniSeen = 0;
		void MiniBossReward()
		{
			const std::string got = Kit::MiniBossSpoils(g_current);
			if (!got.empty()) Hud::Banner("THE MINI-BOSS'S SPOILS: " + got, 5.0f);
		}
		void MiniBossSlain()
		{
			++g_miniSlain;
			g_miniSeen = g_miniSlain;
			Points::Add(1500);
			MiniBossReward();
			Stats::Note(Stats::kMiniBoss);
		}
		// (Noah: the boss's wonder part was lost when its body crumbled before you reached it) its death is heard the moment
		// it falls, and the reward is yours then - straight to you, wherever the body goes
		bool g_champDying = false;
		float g_champTickDt = 0.0f;  // (the frame's seconds, for the bearers' phases)
		// (Noah: "the dragon priest would spawn as the final enemy of the night that the trials were completed") the night's
		// last wave down with a city's trials done: the dawn waits for its Dragon Priest, who rises then; his fall brings it
		bool  g_priestHold = false;
		float g_priestHoldT = 0;
		// (Noah: "I want the final 3 dragons and Alduin's echo to be the hardest in the entire game" - "Enrage phases"): the
		// word-bearers (the three dragons, the Echo of Alduin: champions of no city) rage at half health and again at a
		// quarter - faster, harder hitting - and bring fire raining round the party; at the last, the dead rise round you too
		void TickBearerPhases(RE::Actor* a_c, float a_delta)
		{
			auto* p = RE::PlayerCharacter::GetSingleton();
			if (!a_c || !p || g_champ.town != -1 || a_c->IsDead()) return;
			auto*       av = a_c->AsActorValueOwner();
			const float frac = av->GetActorValue(RE::ActorValue::kHealth) / std::max(1.0f, g_champ.maxHp);
			const int   want = frac <= 0.25f ? 2 : frac <= 0.5f ? 1 : 0;
			std::string up = g_champ.name;
			for (auto& ch : up) ch = static_cast<char>(std::toupper(static_cast<unsigned char>(ch)));
			while (g_champ.phase < want) {
				++g_champ.phase;
				const bool last = g_champ.phase == 2;
				av->ModActorValue(RE::ACTOR_VALUE_MODIFIER::kPermanent, RE::ActorValue::kSpeedMult, last ? 20.0f : 25.0f);
				av->SetActorValue(RE::ActorValue::kAttackDamageMult, av->GetActorValue(RE::ActorValue::kAttackDamageMult) * (last ? 1.25f : 1.3f));
				Forms::PlayAt(gen::Sound::champ_enrage, a_c);
				Undead::CueFor(a_c, Undead::kCueRoar, 1.4f);
				if (Settings::ScreenShake()) RE::ShakeCamera(last ? 0.9f : 0.6f, p->GetPosition(), 1.6f);
				Hud::Banner(up + (last ? " MAKES ITS LAST STAND" : " IS ENRAGED"), 4.0f);
				g_champ.rain = last ? 2.0f : 4.0f;
				if (last) {   // the dead called up round the party
					const auto pp = p->GetPosition();
					for (int i = 0; i < 6 && static_cast<int>(g_alive.size()) < R.maxAlive; ++i) {
						const float a = i * 2.0f * RE::NI_PI / 6.0f;
						RE::NiPoint3 at{ pp.x + std::sin(a) * 450.0f, pp.y + std::cos(a) * 450.0f, pp.z + 40.0f };
						SpawnOne(p, 0, &at);
					}
				}
				logger::info("champion: {} phase {} ({:.0f}% health)", g_champ.name, g_champ.phase, frac * 100.0f);
			}
			// the fire rain: burning stars round the player, each marking the ground a moment before it lands
			if (g_champ.phase > 0 && (g_champ.rain -= a_delta) <= 0) {
				const bool last = g_champ.phase == 2;
				const auto pp = p->GetPosition();
				const int  n = last ? 10 : 7;
				for (int k = 0; k < n; ++k) {
					const float a = Uniform(0.0f, 6.2832f), r = k == 0 ? 0.0f : Uniform(120.0f, 600.0f);
					const auto  at = OnGround(pp + RE::NiPoint3{ std::cos(a) * r, std::sin(a) * r, 0 });
					Gun::FxBlast("dragonfire", at + RE::NiPoint3{ 0, 0, 10 }, 0.05f + 0.1f * k);
					g_hazards.push_back({ at, 1.3f + 0.12f * k, 160.0f, gen::boss::eruptionDamage * (last ? 1.3f : 1.0f), "fireball", false });
				}
				Hud::Banner("Fire rains from the sky!", 1.6f);
				Audio::AtPoint(gen::Sound::boss_quake, pp, 1.3f, 0.7f);
				g_champ.rain = last ? 7.0f : 10.0f;
			}
		}
		void TickChampion()
		{
			auto c = g_champ.handle.get();
			const bool died = g_champDying || (c && c->IsDead());
			if (!c && !died) {
				return;
			}
			if (!died) TickBearerPhases(c.get(), g_champTickDt);
			if (died) {
				g_champDying = false;
				Points::Add(1000);
				Forms::Play(gen::Sound::night_end);
				Hud::Banner(g_champ.name + " slain - +1,000 Cursed Essence", 5.0f);
				logger::info("champion: {} slain", g_champ.name);
				const int town = g_champ.town;
				std::string champName = g_champ.name;
				for (auto& ch : champName) ch = static_cast<char>(std::toupper(static_cast<unsigned char>(ch)));
				g_champ.handle = {};
				g_champ.slainTonight = true;
				{
					std::scoped_lock l(Hud::Lock());
					if (!g_boss.handle.get()) {
						Hud::Edit().bossName.clear();
					}
				}
				if (town >= 0) {
					Curse::OnChampionSlain(town);
					// (Noah: "the echo altar Dragon Priest should end the night after defeat") its fall frees the city and
					// brings the dawn at once - the rest of the night's waves are not needed
					g_priestHold = false;
					if (g_phase == Phase::Fighting && !g_nightCleared && !Coop::Client()) {
						g_nightCleared = true;
						g_waveTheme = -1;
						Curse::OnNightCleared();
						Forms::Play(gen::Sound::round_end);
						// (Noah, Nov 28: "slow-mo last kill") the night's last kill - its Dragon Priest - in slow time, the view drawn in
						Director::SlowTime(2.0f, 0.22f), Movement::FovPunch(-9.0f, 2.0f);
						Director::SkipToDawn(fmt::format("{} FALLS - DAWN BREAKS", champName).c_str());
					}
				} else if (town == -2) {
					MiniBossSlain();  // (Noah: the mini-boss's wonder part)
				} else if (town <= -10) {
					Eggs::OnBossSlain(-10 - town);  // (a hidden quest's named foe)
				} else {
					Echo::OnBearerSlain();  // (a word's bearer: Stage 4)
				}
				return;
			}
			if (!g_boss.handle.get()) {  // its own bar while Grimmvar is away
				std::scoped_lock l(Hud::Lock());
				auto& h = Hud::Edit();
				h.bossName = g_champ.name;
				h.bossHp = std::max(0.0f, c->AsActorValueOwner()->GetActorValue(RE::ActorValue::kHealth)) / g_champ.maxHp;
				h.bossEnraged = false;
			}
		}

		// ---- (Noah: "I like the volatiles concept - drawn by noise: spell impacts, running, shouts...") the Volatiles ----
		// The night listens. Noise builds a meter - a spell bursting, a shout, sprinting, running, a fight - and it fades
		// when you go quiet. Fill it and a Volatile hears you: an elite night-runner, far faster than the rest, many times
		// their health and hitting half again as hard, that comes out of the Curse's portal hunting you. One at a time
		// (two from the eighth night), never twice within a minute and a half, from the second night on.
		float g_noise = 0, g_volatileWait = 30.0f;
		std::vector<RE::ActorHandle> g_volatiles;
		constexpr float kNoiseFull = 100.0f;
		bool IsVolatile(RE::Actor* a) { return a && std::any_of(g_volatiles.begin(), g_volatiles.end(), [&](const RE::ActorHandle& h) { return h.get().get() == a; }); }
		void RaiseVolatile(RE::PlayerCharacter* a_player)
		{
			std::optional<std::size_t> row;
			for (std::size_t i = 0; i < gen::kEnemies.size(); ++i) {
				if (gen::kEnemies[i].id == "volatile" && gen::kEnemies[i].minRound < 999 && Forms::Enemy(i)) row = i;  // (Noah: the infected creep; taken out in the workshop: a Deranged Zombie comes instead)
			}
			for (std::size_t i = 0; !row && i < gen::kEnemies.size(); ++i) {
				if (gen::kEnemies[i].id == "runner" && Forms::Enemy(i)) row = i;
			}
			if (!row) return;
			RE::NiPoint3 at = SpawnSpot(a_player);
			{
				SummonScope summon;  // (through a portal, like every elite)
				if (!SpawnOne(a_player, static_cast<int>(*row), &at) || g_alive.empty()) return;
			}
			auto v = g_alive.back().handle.get();
			if (!v) return;
			auto* av = v->AsActorValueOwner();
			av->ModActorValue(RE::ACTOR_VALUE_MODIFIER::kPermanent, RE::ActorValue::kHealth, av->GetPermanentActorValue(RE::ActorValue::kHealth) * 1.4f);  // (the row is already a brute's 2.5x: ~6x a runner's)
			av->ModActorValue(RE::ACTOR_VALUE_MODIFIER::kPermanent, RE::ActorValue::kSpeedMult, 45.0f);                                              // far faster than the rest
			av->SetActorValue(RE::ActorValue::kAttackDamageMult, av->GetActorValue(RE::ActorValue::kAttackDamageMult) * 1.5f);
			// (Noah, the creature overhaul: "use the name the mod gives it") it keeps its own name
			Undead::SetVolatile(v.get());
			// (Noah: "remove any taunting or roaring - combat only") it comes through straight into the hunt, no scream
			g_summoned.insert(v->GetFormID());
			g_volatiles.push_back(v->GetHandle());
			{
				std::string nm = v->GetName() ? v->GetName() : "Something";
				for (auto& ch : nm) ch = static_cast<char>(std::toupper(static_cast<unsigned char>(ch)));
				Hud::Banner("A " + nm + " HEARS YOU", 3.5f);
			}
			if (Settings::ScreenShake()) RE::ShakeCamera(0.35f, a_player->GetPosition(), 0.8f);
			logger::info("night: a Volatile rises (noise {:.0f})", g_noise);
		}
		void TickVolatiles(RE::PlayerCharacter* a_player, float a_delta)
		{
			// (Noah: "leave the infected creep out") no Volatile hears you any more: the nights are the undead and creatures alone
			if (constexpr bool kVolatiles = false; !kVolatiles) { g_noise = 0; return; }
			// what you do is heard: running and sprinting; the rest comes through Director::Noise
			if (a_player->AsActorState()->IsSprinting()) g_noise += 7.0f * a_delta;
			else if (a_player->IsRunning()) g_noise += 1.5f * a_delta;
			g_noise = std::max(0.0f, g_noise - g_noise * 0.07f * a_delta - 1.0f * a_delta);  // (quiet a while and it fades)
			std::erase_if(g_volatiles, [](const RE::ActorHandle& h) {
				auto a = h.get();
				if (a && a->IsDead()) {
					Points::Add(500);
					Hud::Banner(std::string(a->GetName() ? a->GetName() : "Hunter") + " slain - +500 Cursed Essence", 2.5f);
				}
				return !a || a->IsDead() || a->IsDeleted();
			});
			g_volatileWait = std::max(0.0f, g_volatileWait - a_delta);
			const int most = g_current >= 8 ? 2 : 1;
			// (Noah: "I don't want noise to be an issue") the night no longer listens: no Volatile is drawn by noise
			if (false && g_current >= 2 && g_noise >= kNoiseFull && g_volatileWait <= 0 && static_cast<int>(g_volatiles.size()) < most && !Coop::Client()) {
				RaiseVolatile(a_player);
				g_noise = 25.0f;
				g_volatileWait = 90.0f;
			}
			std::scoped_lock l(Hud::Lock());
			Hud::Edit().noise = 0.0f;
		}

		// ---- Gloomstalkers (sheet: elite) ----
		void TickElites(RE::PlayerCharacter* a_player, float a_delta)
		{
			if (g_slowLeft > 0 && (g_slowLeft -= a_delta) <= 0) {
				a_player->AsActorValueOwner()->ModActorValue(RE::ACTOR_VALUE_MODIFIER::kTemporary, RE::ActorValue::kSpeedMult, gen::elite::shriekSlow);
			}
			for (auto it = g_elites.begin(); it != g_elites.end();) {
				auto& e = it->second;
				auto  a = e.handle.get();
				if (!a) {
					it = g_elites.erase(it);
					continue;
				}
				if (a->IsDead()) {
					if (!e.paid) {
						e.paid = true;
						Points::Add(static_cast<int>(gen::elite::killPoints));
						Hud::Banner(fmt::format("Gloomstalker banished - +{} Cursed Essence", static_cast<int>(gen::elite::killPoints)), 2.5f);
					}
					it = g_elites.erase(it);
					continue;
				}
				const float dist = a->GetPosition().GetDistance(a_player->GetPosition());
				// Shadow Lunge: blink to the player's side from mid range.
				if ((e.lunge -= a_delta) <= 0 && dist > gen::elite::lungeMin && dist < gen::elite::lungeMax) {
					const auto  p = a_player->GetPosition();
					const float ang = a_player->GetAngleZ() + Uniform(-1.8f, 1.8f);
					Blink(a.get(), { p.x + std::sin(ang) * 150.0f, p.y + std::cos(ang) * 150.0f, p.z + 20.0f }, true,
						[](RE::Actor* b) { b->NotifyAnimationGraph("attackPowerStartForward"); });
					Forms::PlayAt(gen::Sound::champ_telegraph, a.get());
					if (auto* fx = Forms::Ours(gen::kRiseFx)) {
						if (auto puff = a->PlaceObjectAtMe(fx, false)) {
							g_fx.push_back({ puff->CreateRefHandle(), 2.0f });
						}
					}
					// Umbral Pounce: out of the shadow straight into a flurry; the dark claws up where you stand
					g_hazards.push_back({ OnGround(p), 0.45f, 150.0f, 0.10f, "tentacle", false });  // (Noah: no movement-blocking hits)
					e.lunge = gen::elite::lungeEvery;
				}
				// Terror Shriek: slows and wounds the player nearby.
				if ((e.shriek -= a_delta) <= 0 && dist < gen::elite::shriekRange) {
					auto* pav = a_player->AsActorValueOwner();
					Perks::DamagePlayer(pav->GetPermanentActorValue(RE::ActorValue::kHealth) * gen::elite::shriekDamage * Settings::UndeadDamageMult());
					// (Noah: no movement-blocking attacks) it wounds, it no longer slows you
					Forms::PlayAt(gen::Sound::wailer_scream, a.get());
					{
						std::scoped_lock l(Hud::Lock());
						Hud::Edit().hurtTime = 0.8f;
					}
					Hud::Banner("A Gloomstalker shrieks!", 1.5f);
					e.shriek = gen::elite::shriekEvery;
				}
				++it;
			}
		}

		bool SpawnBoss(RE::PlayerCharacter* a_player)
		{
			const int row = BossRow();
			if (row < 0) {
				return true;  // (none to raise)
			}
			const auto p = a_player->GetPosition();
			const float a = a_player->GetAngleZ();
			RE::NiPoint3 at{ p.x + std::sin(a) * 900.0f, p.y + std::cos(a) * 900.0f, p.z + 60.0f };  // in front: you should see it rise
			if (!SpawnOne(a_player, row, &at)) {
				return false;
			}
			auto boss = g_alive.back().handle.get();
			if (!boss) {
				return false;
			}
			auto* av = boss->AsActorValueOwner();
			const float want = std::max(HealthFor(g_current) * gen::boss::healthMult, gen::boss::minHealth / R.hpScale) * Settings::UndeadHealthMult();
			av->ModActorValue(RE::ACTOR_VALUE_MODIFIER::kPermanent, RE::ActorValue::kHealth, want - av->GetPermanentActorValue(RE::ActorValue::kHealth));
			av->ModActorValue(RE::ACTOR_VALUE_MODIFIER::kPermanent, RE::ActorValue::kSpeedMult, 100.0f - av->GetActorValue(RE::ActorValue::kSpeedMult));
			g_boss.handle = boss->GetHandle();
			g_boss.maxHp = want;
			g_boss.enraged = false;
			g_boss.breath = 4, g_boss.roar = 7, g_boss.summon = 10, g_boss.step = gen::boss::stepEvery, g_boss.slam = 2, g_boss.eruption = 6, g_boss.meteors = 8, g_boss.slamWindup = -1;
			g_boss.combo = 3, g_boss.comboLeft = 0, g_boss.leapT = -1, g_boss.breathWind = -1;
			if (!ArriveOf(row)) Forms::Play(gen::Sound::boss_arrive);   // (Grimmvar's own; the others' play as they rise)
			Forms::PlayAt(gen::Sound::boss_growl, boss.get());
			Audio::BossMusic(true);
			Hud::Banner(std::string(gen::kEnemies[row].label).append(" rises!"), 5.0f);
			logger::info("boss: {} risen with {:.0f} health", gen::kEnemies[row].id, want);
			return true;
		}

		// Health bars over the wounded dead near you: the nearest twelve, a named, coloured bar for the great ones.
		void PublishEnemyBars(RE::PlayerCharacter* a_player)
		{
			std::vector<Hud::State::EnemyBar> bars;
			auto* cam = RE::Main::WorldRootCamera();
			if (cam) {
				struct Close { RE::Actor* a; float d; int row; };
				std::vector<Close> close;
				const auto pp = a_player->GetPosition();
				for (auto& s : g_alive) {
					auto a = s.handle.get();
					if (!a || a->IsDead() || a->IsDisabled() || !a->Is3DLoaded()) {
						continue;
					}
					auto* av = a->AsActorValueOwner();
					const float mx = av->GetPermanentActorValue(RE::ActorValue::kHealth);
					const float hp = av->GetActorValue(RE::ActorValue::kHealth);
					const bool  great = gen::kEnemies[s.enemy].kind == 1 || gen::kEnemies[s.enemy].kind == 2 || gen::kEnemies[s.enemy].elite;
					const float d = a->GetPosition().GetDistance(pp);
					if (d < 2200.0f && mx > 0 && (hp < mx * 0.999f || great) && a.get() != g_boss.handle.get().get()) {   // (the boss: its own row, below)
						close.push_back({ a.get(), d, static_cast<int>(s.enemy) });
					}
				}
				// anyone else fighting you (bandits, wolves, dragons): their bar sits over them too (Skyrim's own bar under the compass is hidden)
				for (auto& h : RE::ProcessLists::GetSingleton()->highActorHandles) {
					auto a = h.get();
					if (!a || a.get() == a_player || a->IsDead() || a->IsDisabled() || !a->Is3DLoaded() || IsOursRaw(a.get()) || a.get() == g_boss.handle.get().get()) {
						continue;
					}
					if (!a->IsInCombat() || !Director::IsFoe(a.get())) {
						continue;
					}
					auto* av = a->AsActorValueOwner();
					const float mx = av->GetPermanentActorValue(RE::ActorValue::kHealth), hp = av->GetActorValue(RE::ActorValue::kHealth);
					const float d = a->GetPosition().GetDistance(pp);
					if (d < 2600.0f && mx > 0 && hp < mx * 0.999f) {
						close.push_back({ a.get(), d, -1 });
					}
				}
				// (Dec 16, his: "display the summon's name and their health above their head") your own - summons, the Bonelord, anyone
				// on your side: name and bar always (row -3)
				for (auto& h : RE::ProcessLists::GetSingleton()->highActorHandles) {
					auto a = h.get();
					if (!a || a.get() == a_player || a->IsDead() || a->IsDisabled() || !a->Is3DLoaded() || !a->IsPlayerTeammate()) continue;
					const float d = a->GetPosition().GetDistance(pp);
					if (d < 2600.0f) close.push_back({ a.get(), d, -3 });
				}
				// (Noah, Dec 14: "remove the boss heath bar on the top of the screen only keep it above the enemies head" and "Make sure the
				// debuff icons show up for boss health bars too") the boss: its bar over its head, always, with its debuffs (row -2)
				if (auto b = g_boss.handle.get(); b && !b->IsDead() && !b->IsDisabled() && b->Is3DLoaded()) {
					close.push_back({ b.get(), b->GetPosition().GetDistance(pp) * 0.0f, -2 });
				}
				std::sort(close.begin(), close.end(), [](const Close& l, const Close& r) { return l.d < r.d; });
				if (close.size() > 12) {
					close.resize(12);
				}
				for (auto& n : close) {
					RE::NiPoint3 head = n.a->GetPosition();
					head.z += n.a->GetHeight() * 1.08f + 12.0f;
					float x = 0, y = 0, z = 0;
					cam->WorldPtToScreenPt3(head, x, y, z, 1e-5f);
					if (z <= 0 || x < 0 || x > 1 || y < 0 || y > 1) {
						continue;
					}
					auto*      av = n.a->AsActorValueOwner();
					const bool boss = n.row == -2;
					const bool ally = n.row == -3;
					const bool other = n.row < 0 && !boss && !ally;
					const bool champ = !other && !boss && g_champ.handle.get().get() == n.a;
					const bool great = boss || (!other && !ally && (gen::kEnemies[n.row].kind == 1 || gen::kEnemies[n.row].kind == 2 || gen::kEnemies[n.row].elite || champ));
					Hud::State::EnemyBar b;
					b.x = x, b.y = 1.0f - y;
					b.id = n.a->GetFormID();
					b.frac = std::clamp(av->GetActorValue(RE::ActorValue::kHealth) / std::max(1.0f, av->GetPermanentActorValue(RE::ActorValue::kHealth)), 0.0f, 1.0f);
					b.scale = std::clamp(900.0f / std::max(300.0f, n.d), 0.45f, 1.0f) * (great ? 1.25f : 1.0f);
					b.name = other || boss || ally ? std::string(n.a->GetDisplayFullName()) : champ ? g_champ.name : great ? std::string(gen::kEnemies[n.row].label) : std::string();
					b.rank = ally ? 4 : other ? 3 : champ || boss ? 2 : great ? 1 : 0;
					b.color = 0xC03028;  // every foe bleeds red; toughness shows as fire round the plate
					b.debuffs = Gun::DebuffsOf(b.id);
					for (int k = 0; k < Gun::kDebuffKinds; ++k) b.debuffLeft[k] = (b.debuffs & (1u << k)) ? Gun::DebuffLeft(b.id, k) : 0.0f;
					b.fury = other || ally ? 0 : champ || boss ? 3 : (gen::kEnemies[n.row].elite || gen::kEnemies[n.row].kind == 1) ? 2 : (gen::kEnemies[n.row].kind == 2 || gen::kEnemies[n.row].specialRound) ? 1 : 0;
					bars.push_back(std::move(b));
				}
			}
			std::scoped_lock l(Hud::Lock());
			Hud::Edit().enemyBars = std::move(bars);
		}

		void TickBoss(RE::PlayerCharacter* a_player, float a_delta)
		{
			Hazards(a_player, a_delta);
			if (g_boss.spawnIn > 0 && g_wantHerald && !Story::GrimmvarOpen()) {
				g_boss.spawnIn = -1, g_wantHerald = false;  // (the story: Grimmvar, Alduin's Herald, hunts only after Alduin's Bane)
			}
			if (g_boss.spawnIn > 0 && Curse::SafeHere(a_player)) {
				g_boss.spawnIn = std::max(g_boss.spawnIn, 3.0f);  // (Noah: the boss rose in a freed city) never in a sanctuary: it waits for you outside
			}
			if (g_boss.spawnIn > 0 && (g_boss.spawnIn -= a_delta) <= 0) {
				g_boss.spawnIn = -1;
				if (!SpawnBoss(a_player)) {
					g_boss.spawnIn = 3.0f;  // (Noah: the quest's boss sometimes never came) it couldn't rise just now: again shortly
					logger::info("boss: couldn't rise yet; trying again");
				}
			}
			auto boss = g_boss.handle.get();
			if (!boss || boss->IsDisabled()) {
				Audio::BossMusic(false);  // gone with the dawn (or never was)
				return;
			}
			if (boss->IsDead()) {
				Points::Add(static_cast<int>(gen::boss::killPoints));
				Forms::PlayAt(gen::Sound::boss_death, boss.get());
				Audio::BossMusic(false);
				Hud::Banner(fmt::format("{} slain - +{} Cursed Essence", BossName(), static_cast<int>(gen::boss::killPoints)), 6.0f);
				logger::info("boss: slain");
				g_boss.handle = {};
				g_boss.spawnIn = -1;
				g_boss.slainTonight = true;
				Curse::OnBossSlain();
				PublishBoss(nullptr);
				return;
			}
			auto* av = boss->AsActorValueOwner();
			const float hpFrac = av->GetActorValue(RE::ActorValue::kHealth) / std::max(1.0f, g_boss.maxHp);
			if (!g_boss.enraged && hpFrac <= gen::boss::enrageAt) {
				g_boss.enraged = true;
				av->ModActorValue(RE::ACTOR_VALUE_MODIFIER::kPermanent, RE::ActorValue::kSpeedMult, gen::boss::enrageSpeed);
				const auto bp = OnGround(boss->GetPosition());
				for (int k = 0; k < 10; ++k) {  // a ring of fire bursts out round him
					const float a = k * 0.6283f;
					Gun::FxBlast("dragonfire", OnGround(bp + RE::NiPoint3{ std::cos(a) * 260.0f, std::sin(a) * 260.0f, 0 }), 0.04f * k);
				}
				g_boss.summon = 0;  // and the dead answer his howl
				Undead::CueFor(boss.get(), Undead::kCueRoar, 1.6f);
				Forms::PlayAt(gen::Sound::boss_growl, boss.get());
				Hud::Banner(BossName() + " is ENRAGED!", 3.0f);
			}
			const float cd = g_boss.enraged ? gen::boss::enrageCooldownMult : 1.0f;
			const float dist = boss->GetPosition().GetDistance(a_player->GetPosition());
			// (Noah, 2026-11-26: "the necromantic dragon's breath is hard to see and its flight is broken") a dragon boss flies as
			// Skyrim flies it: none of the ground Wyrm's leaps into the sky, steps through the earth or lunges set it down; its
			// breath is ours, seen down every line of the cone
			const bool flier = boss->HasKeywordString("ActorTypeDragon");
			if (flier) g_boss.leapT = -1.0f, g_boss.roar = 1e6f, g_boss.step = 1e6f;
			// Fire Breath: he rears and draws breath (a second to get clear), then breathes a cone of fire at you
			if (g_boss.breathWind >= 0) {
				if ((g_boss.breathWind -= a_delta) < 0) {
					const auto pp = a_player->GetPosition();
					// (a dragon on the wing: its breath on the ground under it at your height - the ground near it, not its own
					// altitude, where the cone burned unseen in the air)
					const auto bp = flier ? OnGround({ boss->GetPosition().x, boss->GetPosition().y, pp.z + 200.0f }) : OnGround(boss->GetPosition());
					RE::NiPoint3 dir = pp - bp;
					dir.z = 0;
					dir.Unitize();
					const RE::NiPoint3 side{ -dir.y, dir.x, 0 };
					boss->SetHeading(std::atan2(dir.x, dir.y));
					boss->NotifyAnimationGraph("attackPowerStartForward");
					int k = 0;
					for (float t = 170.0f; t < gen::boss::breathRange && k < 12; t += 140.0f, ++k) {
						const float spread = t * 0.32f;  // the cone widens
						for (int j = -1; j <= 1; ++j) {
							const auto at = OnGround(bp + dir * t + side * (spread * j));
							g_hazards.push_back({ at, 0.12f + 0.07f * k, 90.0f + t * 0.12f, gen::boss::eruptionDamage * 0.6f, j == 0 || flier ? "dragonfire" : "", false });
							if (flier && j == 0) Gun::FxBlast("dragonfire", at + RE::NiPoint3{ 0, 0, 60.0f + 30.0f * k }, 0.12f + 0.07f * k);   // (the stream in the air too, down to where it lands)
						}
					}
					Forms::PlayAt(gen::Sound::boss_breath, boss.get());
				}
			} else if ((g_boss.breath -= a_delta) <= 0 && dist < gen::boss::breathRange && dist > gen::boss::slamRange && g_boss.leapT < 0 && g_boss.comboLeft == 0) {
				g_boss.breathWind = g_boss.enraged ? 0.75f : 1.05f;
				Undead::CueFor(boss.get(), Undead::kCueRoar, g_boss.breathWind);
				Forms::PlayAt(gen::Sound::boss_breath_wind, boss.get());
				Hud::Banner(BossName() + " draws breath - get out of the way!", 1.2f);
				g_boss.breath = gen::boss::breathEvery * cd;
			}
			// Rending Flurry: three (enraged, five) raking claw swipes, each lunging him forward; the last one rips the ground
			if (g_boss.comboLeft > 0) {
				if ((g_boss.comboT -= a_delta) <= 0) {
					const bool last = --g_boss.comboLeft == 0;
					const auto bp = boss->GetPosition(), pp = a_player->GetPosition();
					RE::NiPoint3 dir = pp - bp;
					dir.z = 0;
					const float len = dir.Length();
					if (len > 1.0f) {
						dir = dir * (1.0f / len);
						boss->SetHeading(std::atan2(dir.x, dir.y));
						const float lunge = std::clamp(len - 170.0f, 0.0f, 140.0f);  // closes in, never through you
						if (!flier) boss->SetPosition(bp + dir * lunge, true);
					}
					boss->NotifyAnimationGraph(last ? "attackPowerStartForward" : (g_boss.comboLeft % 2 ? "attackStart" : "attackStartLeft"));
					Undead::CueFor(boss.get(), last ? Undead::kCueRoar : (g_boss.comboLeft % 2 ? Undead::kCueSwipeR : Undead::kCueSwipeL), last ? 0.5f : 0.45f);
					const auto front = OnGround(boss->GetPosition() + dir * 170.0f);
					g_hazards.push_back({ front, last ? 0.35f : 0.22f, last ? 230.0f : 170.0f, last ? gen::boss::clawLast : gen::boss::clawHit, last ? "giantslam" : "", last });  // (the rakes hurt unseen; the finisher rips the ground)
					Audio::AtPoint(last ? gen::Sound::boss_land : gen::Sound::boss_claw, front, last ? 0.35f : 0.22f);  // when the claws land
					g_boss.comboT = g_boss.enraged ? 0.42f : 0.55f;
				}
			} else if ((g_boss.combo -= a_delta) <= 0 && dist < 520.0f && g_boss.slamWindup < 0 && g_boss.leapT < 0) {
				g_boss.comboLeft = g_boss.enraged ? 5 : 3;
				g_boss.comboT = 0.35f;
				g_boss.combo = gen::boss::comboEvery * cd;
				Forms::PlayAt(gen::Sound::boss_claw_wind, boss.get());
			}
			// Wyrm Leap: he springs into the air, his shadow follows you, then he crashes down where it falls
			if (g_boss.leapT >= 0) {
				if ((g_boss.leapT -= a_delta) < 0) {
					boss->SetPosition(g_boss.leapAt + RE::NiPoint3{ 0, 0, 30.0f }, true);  // (its AI off since the leap)
					Tasks::Later(0.1f, [h = boss->GetHandle()] {
						if (auto b = h.get(); b && !b->IsDead() && !b->IsDisabled()) {
							b->EnableAI(true);
							b->NotifyAnimationGraph("attackPowerStartForward");
						}
					});
					for (int k = 0; k < 6; ++k) {
						const float a = k * 1.0472f;
						Gun::FxBlast("dragonfire", OnGround(g_boss.leapAt + RE::NiPoint3{ std::cos(a) * 170.0f, std::sin(a) * 170.0f, 0 }), 0.05f + 0.03f * k);
					}
					Forms::PlayAt(gen::Sound::boss_land, boss.get());
				}
			} else if ((g_boss.roar -= a_delta) <= 0 && dist > 600.0f && dist < 1800.0f && g_boss.comboLeft == 0) {
				g_boss.leapAt = OnGround(a_player->GetPosition());
				g_boss.leapT = 1.1f;
				Undead::CueFor(boss.get(), Undead::kCueCrouch, 0.3f);
				g_hazards.push_back({ g_boss.leapAt, 1.1f, 240.0f, gen::boss::leapDamage, "giantslam", true });
				Gun::FxBlast("paralyze", g_boss.leapAt + RE::NiPoint3{ 0, 0, 8 }, 0.0f);  // where he will land
				if (auto* fx = Forms::Ours(gen::kRiseFx)) {
					if (auto puff = boss->PlaceObjectAtMe(fx, false)) {
						g_fx.push_back({ puff->CreateRefHandle(), 3.0f });
					}
				}
				Blink(boss.get(), boss->GetPosition() + RE::NiPoint3{ 0, 0, 2400.0f }, false);  // gone into the night sky (asleep till it lands)
				Hud::Banner(BossName() + " leaps - move!", 1.4f);
				Audio::AtPoint(gen::Sound::boss_leap_wind, g_boss.leapAt);  // from where he will land: the shadow growls
				g_boss.roar = gen::boss::roarEvery * cd;
			}
			// Grave Slam: rears up (a power attack), then the ground round it bursts; get out of reach in time
			if (g_boss.slamWindup >= 0) {
				if ((g_boss.slamWindup -= a_delta) < 0) {
					const auto bp = OnGround(boss->GetPosition());
					g_hazards.push_back({ bp, 0.0f, gen::boss::slamRange + 60.0f, gen::boss::slamDamage, "giantslam", true });
					for (int k = 0; k < 6; ++k) {
						const float a = k * 1.0472f;
						Gun::FxBlast("giantslam", OnGround(bp + RE::NiPoint3{ std::cos(a) * 200.0f, std::sin(a) * 200.0f, 0 }), 0.08f + 0.03f * k);
					}
					Forms::PlayAt(gen::Sound::boss_land, boss.get());
					Forms::PlayAt(gen::Sound::boss_quake, boss.get());
				}
			} else if ((g_boss.slam -= a_delta) <= 0 && dist < gen::boss::slamRange + 80.0f && g_boss.comboLeft == 0 && g_boss.leapT < 0) {
				g_boss.slamWindup = g_boss.enraged ? 0.6f : 0.9f;
				Undead::CueFor(boss.get(), Undead::kCueRoar, g_boss.slamWindup);
				boss->NotifyAnimationGraph("attackPowerStartForward");
				Forms::PlayAt(gen::Sound::boss_quake_wind, boss.get());
				g_boss.slam = gen::boss::slamEvery * cd;
			}
			// Grave Eruption: the earth splits in a line from the Wyrm to you, burst after burst; sidestep it
			if ((g_boss.eruption -= a_delta) <= 0 && dist > 380.0f && dist < 1800.0f) {
				const auto  bp = boss->GetPosition(), pp = a_player->GetPosition();
				RE::NiPoint3 dir = pp - bp;
				dir.z = 0;
				const float len = dir.Length();
				dir.Unitize();
				int k = 0;
				for (float t = 160.0f; t < len + 260.0f && k < 14; t += 150.0f, ++k) {
					g_hazards.push_back({ OnGround(bp + dir * t), 0.55f + 0.11f * k, 110.0f, gen::boss::eruptionDamage, "fireball", false });
				}
				Hud::Banner("The ground splits toward you!", 1.6f);
				Forms::PlayAt(gen::Sound::boss_quake_wind, boss.get());
				for (int q = 0; q < k; q += 3) {  // the bursts racing toward you
					Audio::AtPoint(gen::Sound::boss_quake, OnGround(bp + dir * (160.0f + 150.0f * q)), 0.55f + 0.11f * q, 0.8f);
				}
				g_boss.eruption = 11.0f * cd;
			}
			// Enraged, Ash Fall: burning stars fall round you; each marks the ground a moment before it lands
			if (g_boss.enraged && (g_boss.meteors -= a_delta) <= 0) {
				const auto pp = a_player->GetPosition();
				for (int k = 0; k < 7; ++k) {
					const float a = Uniform(0.0f, 6.2832f), r = k == 0 ? 0.0f : Uniform(120.0f, 520.0f);
					const auto  at = OnGround(pp + RE::NiPoint3{ std::cos(a) * r, std::sin(a) * r, 0 });
					Gun::FxBlast("dragonfire", at + RE::NiPoint3{ 0, 0, 10 }, 0.05f + 0.1f * k);   // the warning scorch
					g_hazards.push_back({ at, 1.3f + 0.12f * k, 150.0f, gen::boss::eruptionDamage, "fireball", false });
				}
				Hud::Banner("Ash falls from the Wyrm's sky!", 1.6f);
				Audio::AtPoint(gen::Sound::boss_quake, pp, 1.3f, 0.7f);
				g_boss.meteors = 13.0f;
			}
			if ((g_boss.summon -= a_delta) <= 0) {
				// (Noah, 2026-11-26: "some enemies float in the sky, alive and unkillable" - a dragon boss on the wing called its dead
				// at its own height) they rise on the ground under it, at your height
				auto bp = boss->GetPosition();
				if (flier) bp = OnGround({ bp.x, bp.y, a_player->GetPosition().z + 200.0f });
				// (the audit: no cap - about 21 of the dead a minute, each holding the wave) only while the field has room
				for (int i = 0; i < static_cast<int>(gen::boss::summonCount) && static_cast<int>(g_alive.size()) < R.maxAlive; ++i) {
					const float a = i * 2.0f * RE::NI_PI / gen::boss::summonCount;
					RE::NiPoint3 at{ bp.x + std::sin(a) * 220.0f, bp.y + std::cos(a) * 220.0f, bp.z + 40.0f };
					SpawnOne(a_player, 0, &at);
				}
				Hud::Banner(BossName() + " calls the dead!", 2.5f);
				Forms::PlayAt(gen::Sound::boss_growl, boss.get());
				Undead::CueFor(boss.get(), Undead::kCueRoar, 1.3f);
				g_boss.summon = gen::boss::summonEvery * cd;
			}
			if ((g_boss.step -= a_delta) <= 0 && dist > 500.0f && g_boss.leapT < 0) {
				// Wyrm Step: sinks away and bursts out of the ground beside you.
				const auto p = a_player->GetPosition();
				const float a = a_player->GetAngleZ() + Uniform(-2.5f, 2.5f);
				Blink(boss.get(), { p.x + std::sin(a) * 300.0f, p.y + std::cos(a) * 300.0f, p.z + 40.0f });
				if (auto* fx = Forms::Ours(gen::kRiseFx)) {
					if (auto puff = boss->PlaceObjectAtMe(fx, false)) {
						g_fx.push_back({ puff->CreateRefHandle(), 3.0f });
					}
				}
				Forms::PlayAt(gen::Sound::boss_quake, boss.get());
				g_boss.step = gen::boss::stepEvery * cd;
			}
			PublishBoss(boss.get());
		}

		void TickFx(float a_delta)
		{
			for (auto& [h, t] : g_fx) {
				if ((t -= a_delta) <= 0) {
					if (auto r = h.get()) {
						r->Disable();
						r->SetDelete(true);
					}
				}
			}
			std::erase_if(g_fx, [](const auto& e) { return e.second <= 0; });
		}

		// Fog Night's ground mist: Skyrim's own low mist (the swirling marsh fog of the Hjaalmarch) laid on the ground
		// in a ring round you, so the fog drifts at knee to chest height instead of greying the screen. The ring
		// follows you; every piece goes at dawn.
		std::vector<RE::ObjectRefHandle> g_mist;
		RE::NiPoint3                     g_mistAt{};
		float                            g_mistTimer = 0;
		void ClearMist()
		{
			for (auto& h : g_mist) {
				if (auto r = h.get()) {
					r->Disable();
					r->SetDelete(true);
				}
			}
			g_mist.clear();
		}
		// (Noah: night atmosphere) how far through the night's waves (0..1; -1 not fighting), and how thick its ground fog:
		// none for the first half, thickening to the last wave; thick all through Blood Fog. Effects: fog strength.
		float NightProgress()
		{
			if (g_phase != Phase::Fighting || g_waves <= 0) return -1.0f;
			const int   killed = std::max(0, g_waveSpawned - WaveAlive());
			const float frac = g_waveSize > 0 ? std::clamp(static_cast<float>(killed) / g_waveSize, 0.0f, 1.0f) : 0.0f;
			return std::clamp((std::max(0, g_wave - 1) + frac) / static_cast<float>(g_waves), 0.0f, 1.0f);
		}
		float MistAmount()
		{
			const float pr = NightProgress();
			if (pr < 0) return 0.0f;
			// (Noah, 2026-11-11: "remove the fog on the ground from the nights" - "Keep it on Blood Fog") Blood Fog's alone
			const float base = ThemeNowImpl() == gen::kEvent_bloodfog ? 1.3f : 0.0f;
			(void)pr;
			return base * Settings::FogStrength();
		}
		int g_mistRings = 0;
		void TickMist(float a_delta, float a_amount)
		{
			const int rings = std::clamp(static_cast<int>(std::lround(a_amount * 3.0f)), 0, 4);
			const bool a_on = rings > 0;
			if (rings != g_mistRings && !g_mist.empty()) {
				ClearMist();  // (thicker now: laid again)
			}
			g_mistRings = rings;
			auto* p = RE::PlayerCharacter::GetSingleton();
			if (!a_on || !p || !p->GetParentCell() || p->GetParentCell()->IsInteriorCell()) {
				if (!g_mist.empty()) {
					ClearMist();
				}
				return;
			}
			if ((g_mistTimer -= a_delta) > 0) {
				return;
			}
			g_mistTimer = 1.0f;
			const auto here = p->GetPosition();
			if (!g_mist.empty() && std::hypot(here.x - g_mistAt.x, here.y - g_mistAt.y) < 900.0f) {
				return;
			}
			ClearMist();
			g_mistAt = here;
			static const RE::FormID kMist[] = { 0x0B946C, 0x0B945E, 0x0B9466, 0x0B9456, 0x0B9468, 0x0B945B };  // FXMistLowSmokey/Swirls
			std::uniform_real_distribution<float> jitter(-220.0f, 220.0f), yaw(0.0f, 6.2832f);
			int placed = 0;
			for (int ring = 0; ring < g_mistRings; ++ring) {
				const float r = 250.0f + ring * 700.0f;
				const int   n = ring == 0 ? 3 : 6 + ring * 4;
				for (int k = 0; k < n; ++k) {
					const float a = (k + 0.5f * ring) * 6.2832f / n;
					RE::NiPoint3 at{ here.x + std::cos(a) * r + jitter(g_rng), here.y + std::sin(a) * r + jitter(g_rng), here.z };
					float land = at.z;
					if (RE::TES::GetSingleton()->GetLandHeight(at, land)) {
						at.z = land;
						if (here.z - land > 600.0f) {   // (the streets of a raised city before the land far under them)
							if (const auto floor = WalkTop(p->GetParentCell(), { at.x, at.y, here.z }, 120.0f); floor && std::abs(*floor - here.z) < 400.0f) at.z = *floor;
						}
					}
					auto* base = RE::TESForm::LookupByID<RE::TESBoundObject>(kMist[(k + ring) % std::size(kMist)]);
					auto  ref = base ? p->PlaceObjectAtMe(base, false) : nullptr;
					if (!ref) {
						continue;
					}
					ref->SetPosition(at + RE::NiPoint3{ 0, 0, 20.0f });
					ref->SetAngle({ 0, 0, yaw(g_rng) });
					ref->SetScale(1.6f);
					g_mist.push_back(ref->CreateRefHandle());
					++placed;
				}
			}
			static bool said = false;
			if (!said) {
				said = true;
				logger::info("event: fog night ground mist, {} pieces round the player", placed);
			}
		}

		// The night's sky and sound; Fog Night brings Grimmvar out of the mist.
		// (Noah: "Real red sky in game" - the Blood Fog's sky was its weather's own grey, its red only a haze at the screen's
		// edges) a night's sky recoloured for as long as it lasts - sky, horizon, fog, clouds, the light it casts - and the sky
		// turns to it over the weather's own change, not at a cut; the weather's own colours (and flags) come back after.
		// (Noah: "when it's a blood moon, make the rest of the sky red, but not too bright" - the Blood Fog nights; "the
		// Special Nights should get a Twilight Sky. Something else that looks cool") the special nights: deep indigo over a
		// violet-rose horizon, the aurora drawn across it
		enum class SkyLook { kBlood, kTwilight };
		RE::TESWeather* g_skyWeather = nullptr;
		RE::Color       g_skySaved[RE::TESWeather::ColorTypes::kTotal][RE::TESWeather::ColorTimes::kTotal]{};
		std::uint8_t    g_skyFlags = 0;
		void TintSky(RE::TESWeather* a_w, SkyLook a_look)
		{
			using CT = RE::TESWeather::ColorTypes;
			if (!a_w || g_skyWeather == a_w) return;
			if (g_skyWeather) {
				std::memcpy(g_skyWeather->colorData, g_skySaved, sizeof(g_skySaved));
				g_skyWeather->data.flags = static_cast<RE::TESWeather::WeatherDataFlag>(g_skyFlags);
			}
			g_skyWeather = a_w;
			std::memcpy(g_skySaved, a_w->colorData, sizeof(g_skySaved));
			g_skyFlags = static_cast<std::uint8_t>(a_w->data.flags.underlying());
			// (Noah, of the Blood Fog's sky: "make it not as red ... more transparent. So there's like a red hue, but it's not fully
			// red") the blood sky is a red laid over the weather's own colours, under half strength; twilight replaces them
			const float mix = a_look == SkyLook::kBlood ? 0.42f : 1.0f;
			const auto set = [&](CT::ColorType t, int r, int g, int b) {
				for (int tm = 0; tm < RE::TESWeather::ColorTimes::kTotal; ++tm) {
					const float k = tm == RE::TESWeather::ColorTimes::kDay ? 1.6f : tm == RE::TESWeather::ColorTimes::kNight ? 1.0f : 1.3f;
					auto& c = a_w->colorData[t][tm];
					const auto& o = g_skySaved[t][tm];
					const auto blend = [&](std::uint8_t was, int want) { return static_cast<std::uint8_t>(std::clamp(was * (1.0f - mix) + std::min(255.0f, want * k) * mix, 0.0f, 255.0f)); };
					c.red = blend(o.red, r), c.green = blend(o.green, g), c.blue = blend(o.blue, b);
				}
			};
			if (a_look == SkyLook::kBlood) {   // (a red hue over the night's own sky, never a wall of red)
				set(CT::kSkyUpper, 30, 3, 4);
				set(CT::kSkyLower, 80, 8, 7);
				set(CT::kHorizon, 100, 12, 9);
				set(CT::kFogNear, 60, 8, 7);
				set(CT::kFogFar, 76, 10, 8);
				set(CT::kCloudLODDiffuse, 72, 12, 10);
				set(CT::kCloudLODAmbient, 38, 6, 6);
				set(CT::kSkyStatics, 52, 10, 9);
				set(CT::kAmbient, 50, 26, 26);
				set(CT::kSunlight, 76, 26, 22);
				set(CT::kEffectLighting, 76, 26, 22);
				set(CT::kMoonGlare, 150, 26, 20);
			} else {                            // twilight: indigo above, violet and rose low on the horizon, the aurora on
				set(CT::kSkyUpper, 10, 8, 34);
				set(CT::kSkyLower, 46, 22, 78);
				set(CT::kHorizon, 92, 38, 104);
				set(CT::kFogNear, 30, 20, 56);
				set(CT::kFogFar, 52, 30, 82);
				set(CT::kCloudLODDiffuse, 70, 44, 110);
				set(CT::kCloudLODAmbient, 26, 18, 50);
				set(CT::kSkyStatics, 40, 30, 70);
				set(CT::kAmbient, 36, 32, 62);
				set(CT::kSunlight, 60, 48, 100);
				set(CT::kEffectLighting, 80, 60, 130);
				set(CT::kStars, 200, 190, 255);
				set(CT::kMoonGlare, 150, 40, 70);
				a_w->data.flags.set(RE::TESWeather::WeatherDataFlag::kPermAurora);
			}
			logger::info("sky: the night's sky turned {}", a_look == SkyLook::kBlood ? "blood red" : "to twilight");
		}
		void UntintSky()
		{
			if (!g_skyWeather) return;
			std::memcpy(g_skyWeather->colorData, g_skySaved, sizeof(g_skySaved));
			g_skyWeather->data.flags = static_cast<RE::TESWeather::WeatherDataFlag>(g_skyFlags);
			g_skyWeather = nullptr;
		}
		// the special night's twilight: Skyrim's clear sky, recoloured, the aurora across it
		void TwilightNight()
		{
			auto* w = RE::TESForm::LookupByID<RE::TESWeather>(0x0000081A);   // SkyrimClear
			auto* sky = RE::Sky::GetSingleton();
			if (!w || !sky) return;
			TintSky(w, SkyLook::kTwilight);
			sky->SetWeather(w, true, false);
			g_weatherForced = true;
		}
		void StartEvent(int a_event)
		{
			const auto& ev = gen::kEvents[a_event];
			if (auto* w = RE::TESDataHandler::GetSingleton()->LookupForm<RE::TESWeather>(ev.weatherId, ev.weatherPlugin)) {
				if (auto* sky = RE::Sky::GetSingleton()) {
					if (a_event == gen::kEvent_bloodfog) {
						TintSky(w, SkyLook::kBlood);
						sky->SetWeather(w, true, false);   // (the sky turns to it, not cut)
					} else {
						sky->ForceWeather(w, true);
					}
					g_weatherForced = true;
				}
			} else {
				logger::warn("event: weather {}|{:06X} not found", ev.weatherPlugin, ev.weatherId);
			}
			Forms::Play(ev.sound);
			{  // the night's own bed of sound, under everything until dawn
				Audio::LoopStart(Audio::kLoopNight, ev.bed);
			}
			if (ev.boss && !Coop::Client() && g_boss.spawnIn < 0 && !g_boss.handle.get() && !g_boss.slainTonight && Story::GrimmvarOpen()) {
				g_boss.spawnIn = 20.0f, g_wantHerald = true;
			}
			logger::info("event: {} night", ev.id);
		}
		void EndEvent()
		{
			Audio::LoopStop(Audio::kLoopNight, 2500);
			if (g_weatherForced) {
				if (auto* sky = RE::Sky::GetSingleton()) {
					sky->ReleaseWeatherOverride();
					sky->ResetWeather();
				}
				g_weatherForced = false;
			}
			UntintSky();
			g_event = -1;
		}

		// ---- co-op: the host's night, followed by the party's games ----
		void NetFillImpl(Net::State& s)
		{
			s.phase = g_phase == Phase::Fighting ? 2 : g_phase == Phase::Break ? 1 : 0;
			s.event = static_cast<std::int8_t>(g_phase == Phase::Fighting ? g_event : -1);
			s.pad[0] = static_cast<std::uint8_t>(g_phase == Phase::Fighting ? g_waveTheme + 1 : 0);  // (the themed wave, for the party's dials)
			s.pad[1] = g_miniSlain;                                                                   // (a mini-boss down: everyone's part)
			s.round = g_phase == Phase::Fighting ? g_current : Save::Get(gen::kAV_round);
			s.countdown = g_phase == Phase::Break ? g_breakTimer : 0.0f;
			auto boss = g_boss.handle.get();
			s.bossHp = boss && !boss->IsDead() ? std::max(0.0f, boss->AsActorValueOwner()->GetActorValue(RE::ActorValue::kHealth)) / std::max(1.0f, g_boss.maxHp) : -1.0f;
			s.bossEnraged = g_boss.enraged;
			s.nuke = g_pause;
		}

		// the clock moved by some hours (forward or back), the day of the month with it
		void ShiftClock(float a_hours)
		{
			auto* cal = RE::Calendar::GetSingleton();
			if (!cal || !cal->gameHour || !cal->gameDaysPassed) {
				return;
			}
			float nh = cal->gameHour->value + a_hours;
			while (nh >= 24.0f) {
				nh -= 24.0f;
				if (cal->gameDay) {
					cal->gameDay->value += 1.0f;
				}
			}
			while (nh < 0.0f) {
				nh += 24.0f;
				if (cal->gameDay && cal->gameDay->value > 1.0f) {
					cal->gameDay->value -= 1.0f;
				}
			}
			cal->gameHour->value = nh;
			cal->gameDaysPassed->value += a_hours / 24.0f;
			cal->rawDaysPassed += a_hours / 24.0f;   // (Skyrim's own count kept in step, or it puts the days back)
		}

		void StartRound(int a_round);
		void Dawn();
		void KeepTheDark();
		// A friend's game: the night, the event, the boss bar and the city quests follow the host's.
		void NetFollow()
		{
			const auto& s = Net::Last();
			g_waveTheme = s.phase == 2 && s.pad[0] > 0 && s.pad[0] <= gen::kEvents.size() ? s.pad[0] - 1 : -1;
			static bool primed = false;
			if (!primed) {
				primed = true, g_miniSeen = s.pad[1];  // (joined late: only what falls from now on)
			} else if (s.pad[1] != g_miniSeen) {
				g_miniSeen = s.pad[1];
				Hud::Banner("THE MINI-BOSS FALLS - SPOILS FOR THE PARTY", 5.0f);
				MiniBossReward();
			}
			if (s.phase == 2) {
				if (g_phase != Phase::Fighting || g_current != s.round) {
					Save::Set(gen::kAV_round, std::max(0, s.round - 1));
					StartRound(s.round);  // (raises nothing here: the host's undead come through Skyrim Together)
				}
				if (g_event != s.event) {
					EndEvent();
					g_event = s.event;
					if (g_event >= 0 && g_event < static_cast<int>(gen::kEvents.size())) {
						StartEvent(g_event);
						/* (Noah, Nov 26 doc: no night or wave banners - the night counter says it) */ ;
					}
				}
			} else if (s.phase == 1) {
				if (g_phase == Phase::Fighting) {
					Dawn();
				}
				if (g_phase == Phase::Day) {
					// (Noah: "two pop-ups when a night is starting") the night's own title under the circle says it - no banner over it
					Forms::Play(gen::Sound::night_falls);
				}
				g_phase = Phase::Break;
				g_breakTimer = s.countdown;
				std::scoped_lock l(Hud::Lock());
				Hud::Edit().countdown = s.countdown;
			} else if (g_phase != Phase::Day) {
				Dawn();
			}
			g_pause = std::max(g_pause, s.nuke);
			for (int t = 0; t < static_cast<int>(gen::kCurseCities.size()) && t < 10; ++t) {
				if (true) {  // (Curse::SetRaw takes only the Dragon Priest and the freeing: trials are each player's own)
					Curse::SetRaw(t, s.curse[t]);
				}
			}
			if (s.boxAv != Save::Get(gen::kAV_box)) {
				Save::Set(gen::kAV_box, s.boxAv);
			}
			// the host's clock: when it moves (the host waits or sleeps, an hour at a time), everyone's moves with it
			if (auto* cal = RE::Calendar::GetSingleton(); s.daysPassed > 0 && cal && cal->gameDaysPassed) {
				const float diff = (s.daysPassed - cal->gameDaysPassed->value) * 24.0f;
				if (std::abs(diff) > 0.2f) {
					ShiftClock(diff);
					if (std::abs(diff) > 0.9f) {
						logger::info("coop: the clock follows the host ({:+.1f} hours)", diff);
					}
				}
			}
			// the host's sky: the same weather here (checked every few seconds; a change blends in)
			if (static float wt = 0; (wt -= 0.25f) <= 0 && s.weather) {
				wt = 3.0f;
				auto* sky = RE::Sky::GetSingleton();
				// the same weather by its plugin; if that plugin isn't here (the host's weather mod), one of Skyrim's of
				// the same kind (rain for rain, snow for snow)
				RE::TESWeather* w = nullptr;
				if (s.weatherPlugin[0]) {
					const std::string plugin(s.weatherPlugin, strnlen(s.weatherPlugin, sizeof(s.weatherPlugin)));
					w = RE::TESDataHandler::GetSingleton()->LookupForm<RE::TESWeather>(s.weatherLocal, plugin);
				}
				if (!w && s.weatherClass) {
					for (auto* cand : RE::TESDataHandler::GetSingleton()->GetFormArray<RE::TESWeather>()) {
						auto* f = cand ? cand->GetFile(0) : nullptr;
						if (f && f->GetFilename() == "Skyrim.esm" && cand->data.flags.underlying() == s.weatherClass) {
							w = cand;
							break;
						}
					}
				}
				if (sky && w && sky->currentWeather != w && sky->mode.get() == RE::Sky::Mode::kFull) {
					sky->ForceWeather(w, false);
					logger::info("coop: weather follows the host ({:08X})", s.weather);
				}
			}
			std::scoped_lock l(Hud::Lock());
			auto& h = Hud::Edit();
			const int row = BossRow();
			if (s.bossHp >= 0 && row >= 0) {
				h.bossName = std::string(gen::kEnemies[row].label);
				h.bossHp = s.bossHp;
				h.bossEnraged = s.bossEnraged;
			} else if (!g_boss.handle.get()) {
				h.bossName.clear();
			}
		}

		void StartRound(int a_round)
		{
			g_current = a_round;
			g_special = a_round >= R.specialFirstRound && (a_round - R.specialFirstRound) % R.specialEveryRounds == 0;
			// (Dec 4, the city tests: night 22 in Whiterun - nothing rose for the whole night) a hound night draws only from the
			// sheet's hound rows (Dawnguard's Death Hounds, back on Dec 5 for hound nights alone): if none can be raised (their rows
			// taken out, the plugin missing) it's an ordinary night
			if (g_special) {
				bool any = false;
				for (std::size_t i = 0; i < gen::kEnemies.size() && !any; ++i) any = gen::kEnemies[i].specialRound && gen::kEnemies[i].weight > 0 && Forms::Enemy(i);
				if (!any) {
					g_special = false;
					logger::info("round {}: a hound night, but no hound is left in the sheet - an ordinary night", a_round);
				}
			}
			// One round per night: the dead keep coming until dawn. How many walk at once grows night by night.
			g_toSpawn = std::clamp(static_cast<int>(std::ceil(TotalFor(PaceRound(a_round)) * gen::kSpawnMultiplier / 3.0f)), AtOnceMin(a_round), PaceRound(a_round) < 4 ? AtOnceMin(a_round) : R.maxAlive);
			g_bodyStall = false, g_bodyStalls = 0;
			g_waves = WavesFor(a_round), g_wave = 1, g_waveSize = WaveSize(1), g_waveSpawned = 0, g_waveRest = 0, g_nightCleared = false, g_priestHold = false;
			// (Noah, Dec 5: "hounds only but make it only 2 waves and goes up 1 wave every hound night after that") a hound night is
			// short: 2 waves the first time, one more each hound night after
			if (g_special) g_waves = 2 + (a_round - R.specialFirstRound) / std::max(1, R.specialEveryRounds);
			Curse::OnWave(false);
			g_spawnTimer = 0;
			g_phase = Phase::Fighting;
			g_boss.slainTonight = false;
			g_champ.slainTonight = false;
			g_bossNight = false;
			if (!g_boss.handle.get()) g_wantHerald = false;
			// (Dec 5, the nights' lineup: night 5's kept mini-boss never came - its row has no bossEvery and comes "from night 99", so
			// the old test, the row's own minRound and bossEvery, let it by) a boss night is every boss row's 5th night: night 5 the
			// kept mini-boss, from night 10 the bosses in turn, each from its own first night
			if (const int row = BossRow(); !Coop::Client() && row >= 0 && a_round % BossEvery() == 0 && (a_round < 2 * BossEvery() || a_round >= gen::kEnemies[row].minRound)) {
				g_boss.spawnIn = gen::boss::spawnDelay;
				g_bossNight = true;  // (Noah: a boss night every 5th night - a power-up waits at its dawn)
			}
			{
				std::scoped_lock l(Hud::Lock());
				Hud::Edit().countdown = 0;
			}
			// (Noah) event nights: 1 in 8 from night 8 (never on a hound night) - Goblin Raid, Harpy Swarm, Armored
			// Champions, Blood Fog: the whole night themed, double septims, double the spawn rate
			g_event = -1;
			g_waveTheme = -1, g_themedCount = 0, g_lastThemed = false, g_finaleSpawned = false;
			if (!g_special && a_round >= gen::kEventMinNight && std::uniform_real_distribution<float>(0, 1)(g_rng) < gen::kEventChance) {
				std::vector<int> ok;
				for (int t = 0; t < static_cast<int>(gen::kEvents.size()); ++t) {
					if (ThemeAvailable(t)) ok.push_back(t);
				}
				if (!ok.empty()) g_event = ok[std::uniform_int_distribution<std::size_t>(0, ok.size() - 1)(g_rng)];
			}
			if (g_event >= 0) {
				g_waveSize = WaveSize(1);  // (the night's theme shapes its waves)
			}
			// the mini-boss: 1 night in 5 (not a boss's night), with the middle wave
			g_miniWave = -1, g_miniWarn = -1, g_miniPick = -1;
			if (!Coop::Client() && !g_special && g_boss.spawnIn < 0 && std::uniform_int_distribution<int>(1, 5)(g_rng) == 1) {
				g_miniWave = std::max(2, (g_waves + 1) / 2);
			}
			if (Coop::Client()) {
				g_event = -1;  // the host's game rolls the night
			}
			if (g_event >= 0) {
				StartEvent(g_event);
				const auto& ev = gen::kEvents[g_event];
				g_toSpawn = std::clamp(static_cast<int>(std::ceil(g_toSpawn * ev.spawnMult)), 8, R.maxAlive * 3 / 2);
				/* (Noah, Nov 26 doc: no night or wave banners - the night counter says it) */ ;
			} else {
				Forms::Play(g_special ? gen::Sound::event_bloodmoon : gen::Sound::night_start);
				Tasks::Later(2.5f, [] { Forms::Play(gen::Sound::sx_night_tally); });   // (his Sounds tab: the night's tally carved, after the night's own sound)
				if (g_special && !Coop::Client()) TwilightNight();
				/* (Noah, Nov 26 doc: no night or wave banners - the night counter says it) */ ;
			}
			Stats::NightBegins(a_round);
			logger::info("round {} starts: {} waves (the first of {}, 10 more each), up to {} undead at once, {:.0f} Skyrim health each{}", a_round, g_waves, g_waveSize, g_toSpawn, HealthFor(a_round), g_special ? " (hound night)" : "");
		}

		// Despawning: out of combat and hidden now, deleted a moment later (deleting an actor others are still
		// fighting mid-frame can crash the game).
		std::vector<std::pair<RE::ActorHandle, float>> g_purge;
		std::vector<std::pair<RE::ActorHandle, float>> g_fading;  // the fallen: seconds until the body crumbles
		void PurgeQueue(RE::Actor* a) { if (a) g_purge.push_back({ a->GetHandle(), 2.0f }); }
		void Vanish(RE::Actor* a)
		{
			std::erase_if(g_risers, [&](const Riser& r) { return r.h.get().get() == a; });  // (no longer rising: nothing more is done to it)
			g_ours.erase(a->GetFormID()), g_summoned.erase(a->GetFormID()), g_elites.erase(a->GetFormID());
			// (the audit: a champion put away at dawn or on your fall kept its slot - no dragon, priest or quest foe could rise after)
			if (auto c = g_champ.handle.get(); c && c.get() == a) g_champ.handle = {};
			EndCombat(a);
			// (the deep review) any shader or art still running on it - a portal's, a burn's, a soul's glow - ended before the
			// body is put away
			if (auto* pl = RE::ProcessLists::GetSingleton()) {
				pl->ForEachShaderEffect([a](RE::ShaderReferenceEffect* e) {
					if (e && e->target.get().get() == a) e->finished = true;
					return RE::BSContainer::ForEachResult::kContinue;
				});
				pl->ForEachModelEffect([a](RE::ModelReferenceEffect* e) {
					if (e && e->target.get().get() == a) e->finished = true;
					return RE::BSContainer::ForEachResult::kContinue;
				});
			}
			a->Disable();
			g_purge.push_back({ a->GetHandle(), 2.0f });
		}
		// (Dec 4 night, the round-20 crash: a movement worker read "Hunger" after it had been deleted - disabled and crumbled to
		// ash, it was still on the game's process lists with its movement controller running) a body is only let go once the game
		// has taken it off every process list and its 3D is gone; until then it waits (half a minute at most)
		bool StillProcessed(RE::Actor* a_a)
		{
			if (a_a->Is3DLoaded()) return true;
			auto* pl = RE::ProcessLists::GetSingleton();
			if (!pl) return false;
			for (auto* list : { &pl->highActorHandles, &pl->middleHighActorHandles, &pl->middleLowActorHandles, &pl->lowActorHandles })
				for (auto& h : *list)
					if (h.get().get() == a_a) return true;
			return false;
		}
		// (Noah, Dec 6: "the crashes are a big issue they happen everytime I play" - his crash logs, Dec 4 19:45, Dec 5 01:35, Dec 6 14:01:
		// a movement worker read a body already deleted ("Deranged Zombie", "Hunger", form 0, kDeleted); and Dec 4-5 three more in the
		// combat AI over the dead) a body was deleted after half a minute even if the game still had it moving or in a fight. Now it is
		// only let go once nothing of the game holds it - off every process list, its 3D gone, no movement controller, no combat
		// controller - however long that takes; one that never comes free stays put away (disabled), never deleted under the game
		bool SafeToDelete(RE::Actor* a_a)
		{
			if (StillProcessed(a_a)) return false;
			const auto& rd = a_a->GetActorRuntimeData();
			return !rd.movementController && !rd.combatController;
		}
		void TickPurge(float a_delta)
		{
			// (Dec 11, the stability pass: the frame rate halved over one night - every frame, each body waiting to be let go scanned all
			// of the game's process lists, and the waiting bodies grow through a night: 11 s of every minute spent here by its end) the
			// waiting bodies looked at twice a second, against one list of what the game still processes, built once for the lot
			static float acc = 0;
			acc += a_delta;
			if (g_purge.empty() || acc < 0.5f) return;
			const float step = acc;
			acc = 0;
			std::unordered_set<RE::Actor*> held;
			if (auto* pl = RE::ProcessLists::GetSingleton())
				for (auto* list : { &pl->highActorHandles, &pl->middleHighActorHandles, &pl->middleLowActorHandles, &pl->lowActorHandles })
					for (auto& h : *list)
						if (auto a = h.get()) {
							held.insert(a.get());
							// (Dec 16, his crash: a summon's movement still chasing a zombie already let go - "Deranged Zombie", FormID 0, in
							// MovementControllerNPC) whatever any actor still has as its combat target is still held
							if (auto tgt = a->GetActorRuntimeData().currentCombatTarget.get()) held.insert(tgt.get());
						}
			// (and once free, it stays free 2 s before it goes: nothing of the game's let go of it only this moment)
			static std::unordered_map<RE::Actor*, float> freeFor;
			std::erase_if(freeFor, [&](const auto& e) { return std::none_of(g_purge.begin(), g_purge.end(), [&](const auto& g) { auto x = g.first.get(); return x && x.get() == e.first; }); });
			auto safe = [&](RE::Actor* a) {
				const auto& rd = a->GetActorRuntimeData();
				if (a->Is3DLoaded() || held.contains(a) || rd.movementController || rd.combatController) { freeFor.erase(a); return false; }
				return (freeFor[a] += step) >= 2.0f;
			};
			for (auto& [h, t] : g_purge) {
				if (t <= -1.0e8f) continue;
				if ((t -= step) > 0) continue;
				auto a = h.get();
				if (a && !safe(a.get())) {
					if (t < -600.0f) {   // (ten minutes and still held: left disabled, never deleted)
						if (static int told = 0; told++ < 8) logger::info("purge: {:08X} still held by the game after ten minutes - left put away, not deleted", a->GetFormID());
						t = -1.0e9f;
					}
					continue;
				}
				if (a) {
					if (static int told = 0; t < -0.5f && told++ < 8) logger::info("purge: {:08X} let go after waiting {:.1f} s for the game to drop it", a->GetFormID(), -t);
					a->SetDelete(true);
				}
				t = -1.0e9f;
			}
			std::erase_if(g_purge, [](const auto& e) { return e.second <= -1.0e8f; });
			if (static int said = 0; g_purge.size() > 60 && said++ < 5) logger::info("purge: {} bodies waiting for the game to let them go", g_purge.size());
		}

		// (Noah: "smoother round flow") the wave's last kill: the world slows to a third for half a second, then back
		std::chrono::steady_clock::time_point g_slowUntil{};
		bool                                  g_slowOn = false;
		void SlowBeat(float a_realSeconds, float a_mult)
		{
			if (Net::InLobby()) return;  // (never in a party: everyone's clock must keep the same time)
			if (auto* t = RE::BSTimer::GetSingleton()) t->SetGlobalTimeMultiplier(a_mult, true);
			g_slowOn = true;
			g_slowUntil = std::chrono::steady_clock::now() + std::chrono::milliseconds(static_cast<int>(a_realSeconds * 1000.0f));
			logger::info("slow time: x{:.2f} for {:.2f} s", a_mult, a_realSeconds);
		}
		void TickSlow()
		{
			if (g_slowOn && std::chrono::steady_clock::now() >= g_slowUntil) {
				if (auto* t = RE::BSTimer::GetSingleton()) t->SetGlobalTimeMultiplier(1.0f, true);
				g_slowOn = false;
			}
		}
		// (the round flow) a wave's last three come straight for you: on your trail, a little quicker, and drawn up from
		// far off - no hunting the town for a straggler
		// (Noah, Dec 15 playtest: "when the red icons pop up following the last 4 zombies some nights the final zombies are gone and it gets
		// stuck ... the red diamond logo is showing but they don't move and there is no enemy in them") a last one that is gone (deleted,
		// or put away for more than a few seconds) is let go and the wave goes on; one that stands still out of reach is set down near
		// you again, and if it is still stuck after that, it crumbles - a wave can never hang on a straggler you can't find
		struct StuckWatch { RE::NiPoint3 at; float still = 0, off = 0; int moved = 0; };
		std::unordered_map<RE::FormID, StuckWatch> g_stuck;
		void Stragglers(RE::PlayerCharacter* a_player, float a_delta)
		{
			if (g_waveSpawned < g_waveSize || WaveAlive() == 0 || WaveAlive() > 4) { g_stuck.clear(); return; }
			bool drop = false;
			std::unordered_set<RE::FormID> gone;
			for (auto& s : g_alive) {
				if (s.extra) continue;  // (a trial's own dead: never a wave's straggler)
				auto a = s.handle.get();
				if (!a || a->IsDeleted()) { drop = true; continue; }
				if (a->IsDead() || Director::IsBoss(a.get()) || Director::IsGreat(a.get())) continue;
				auto& w = g_stuck[a->GetFormID()];
				if (a->IsDisabled() || !a->Is3DLoaded()) {
					if ((w.off += a_delta) > 6.0f) {
						logger::warn("night {}: a last one ({}) gone from the world {:.0f} s - let go, the wave goes on", g_current, a->GetName(), w.off);
						gone.insert(a->GetFormID()), Vanish(a.get()), drop = true;
					}
					continue;
				}
				w.off = 0;
				if (Director::Rising(a.get())) { w.at = a->GetPosition(), w.still = 0; continue; }
				const float apart = a->GetPosition().GetDistance(a_player->GetPosition());
				if (a->GetPosition().GetDistance(w.at) > 80.0f || apart < 400.0f) { w.at = a->GetPosition(), w.still = 0; }
				else if ((w.still += a_delta) > 12.0f) {
					w.still = 0;
					if (++w.moved > 2) {
						logger::warn("night {}: a last one ({}) still stuck {:.0f} away after being set down twice - it crumbles", g_current, a->GetName(), apart);
						gone.insert(a->GetFormID()), Vanish(a.get()), drop = true;
						continue;
					}
					logger::info("night {}: a last one ({}) stuck {:.0f} away - set down near you", g_current, a->GetName(), apart);
					Resurface(a.get(), a_player);
					w.at = {};
					continue;
				}
			}
			if (drop) std::erase_if(g_alive, [&](const Spawned& z) { auto a = z.handle.get(); return !a || a->IsDeleted() || gone.contains(a->GetFormID()); });
			if (WaveAlive() > 3) return;
			for (auto& s : g_alive) {
				if (s.extra) continue;
				auto a = s.handle.get();
				if (!a || a->IsDead() || Director::IsBoss(a.get()) || Director::Rising(a.get())) continue;
				if (!s.straggler) {
					s.straggler = true;
					a->AsActorValueOwner()->ModActorValue(RE::ACTOR_VALUE_MODIFIER::kTemporary, RE::ActorValue::kSpeedMult, 20.0f);
				}
				if (g_lostYou.load()) continue;   // (Nightfall)
				if (auto t = a->GetActorRuntimeData().currentCombatTarget.get(); !t || t.get() != a_player) {
					EndCombat(a);
					SafeCombat(a, a_player);
				}
			}
		}

		// the night's waves: each one's dead rise from the spawn points until its count is out; when every one of them is
		// down the next wave comes after a breath, and after the last the night breaks into dawn
		// (Noah) the mini-boss: a warning (a roar, the sky flashing, a banner), then it rises near you
		void RaiseMiniBoss(RE::PlayerCharacter* a_player)
		{
			// (Noah, the creature overhaul) the mini-bosses: Skyrim Immersive Creatures' greatest
			static constexpr std::string_view kRows[] = { "knight", "mb_deathlord", "lich", "mb_vargrbrute", "mb_minotaur_lord", "mb_giant_brute", "mb_daedroth_lord", "mb_ogrim_lord", "mb_bone_wrath", "mb_wrathman", "mb_mistman", "mb_nether_lich", "mb_dragon" };   // (Noah, 2026-11-26: the ones he took out never come; a Plague Dragon among them)
			std::vector<std::string_view> ok;
			for (auto r : kRows) {
				for (std::size_t i = 0; i < gen::kEnemies.size(); ++i) {
					if (gen::kEnemies[i].id == r && gen::kEnemies[i].minRound < 999 && Forms::Enemy(i)) ok.push_back(r);
				}
			}
			if (ok.empty()) return;
			const auto row = ok[std::uniform_int_distribution<std::size_t>(0, ok.size() - 1)(g_rng)];
			std::string name;
			for (const auto& e : gen::kEnemies) {
				if (e.id == row) name = std::string(e.label);
			}
			// at a spawn point toward you (not on top of you)
			RE::NiPoint3 at = a_player->GetPosition();
			float best = 1e9f;
			for (const auto& pt : g_points.pts) {
				const float d = std::abs(pt.GetDistance(at) - 1400.0f);
				if (d < best) best = d, at = pt;
			}
			if (Director::RaiseChampion(-2, row, name, 14.0f, at)) {
				Hud::Banner(name + " - A MINI-BOSS RISES!", 5.0f);
				Audio::Duck(4.0f);
			}
		}
		void TickMiniBoss(RE::PlayerCharacter* a_player, float a_delta)
		{
			if (g_miniWarn < 0) return;
			if ((g_miniWarn -= a_delta) <= 0) {
				g_miniWarn = -1;
				RaiseMiniBoss(a_player);
			}
		}

		// the night's waves: each one's dead rise from the spawn points until its count is out; when every one of them is
		// down the next wave comes after a breath, and after the last the night breaks into dawn
		void WaveBegins()
		{
			Forms::Play(gen::Sound::round_start);
			Audio::Duck(2.5f);
			if (g_waveTheme >= 0) {
				const auto& ev = gen::kEvents[g_waveTheme];
				Forms::Play(ev.sound);
				/* (Noah, Nov 26 doc: no night or wave banners - the night counter says it) */ ;
				Atmos::Lightning(0.8f);
			} else {
				/* (Noah, Nov 26 doc: no night or wave banners - the night counter says it) */ ;
				Atmos::Lightning(0.35f);
			}
			if (g_wave == g_miniWave && !Coop::Client() && g_champ.handle.get() && g_miniWave < g_waves) {
				++g_miniWave;  // (the audit: a champion already up silently cost the night its mini-boss) it waits a wave
			}
			if (g_wave == g_miniWave && !Coop::Client() && !g_champ.handle.get()) {  // the mini-boss's warning
				g_miniWarn = 3.0f;
				Audio::Game(0x0003F35F, RE::PlayerCharacter::GetSingleton(), 0.6f);  // (a roar out in the dark: a dragon's, far off)
				Hud::Banner("SOMETHING STIRS IN THE DARK...", 3.0f);
				Atmos::Lightning(1.0f);
			}
			Curse::OnWave(false);
		}
		void TickWaves(RE::PlayerCharacter* a_player, float a_delta)
		{
			TickMiniBoss(a_player, a_delta);
			if (g_nightCleared) {
				return;
			}
			if (g_waveRest > 0) {
				// (Noah: "a short countdown with a rising sound before each wave") the last three seconds tick, the rise beneath
				const float before = g_waveRest;
				g_waveRest -= a_delta;
				if (before > 3.0f && g_waveRest <= 3.0f) Forms::Play(gen::Sound::charge_up);
				for (int sec : { 3, 2, 1 }) {
					if (before > static_cast<float>(sec) && g_waveRest <= static_cast<float>(sec)) Audio::Ui(gen::Sound::ui_move, 0.8f);
				}
				if (g_waveRest <= 0) {
					WaveBegins();
				}
				return;
			}
			Stragglers(a_player, a_delta);
			// (the audit: saving is locked at night, so a wave that can't finish ends the run) the progress watchdog: should
			// neither a spawn nor a kill come for two minutes, the wave is helped along - the ones that can't be reached (no
			// body, or far off) crumble, and any still to come are let go - and why is logged. Those near you and whole are
			// left to you; a boss or a champion out holds it off.
			{
				static int   lastSpawned = -1, lastAlive = -1, lastWave = -1;
				static float still = 0;
				const int alive = WaveAlive();
				// (the audit: a champion out held the watchdog off for good) with the boss or a champion up it waits four minutes,
				// and the great are brought to you, never crumbled
				const bool great = g_boss.handle.get() || g_champ.handle.get();
				if (g_waveSpawned != lastSpawned || alive != lastAlive || g_wave != lastWave) {
					lastSpawned = g_waveSpawned, lastAlive = alive, lastWave = g_wave, still = 0;
				} else if ((still += a_delta) >= (great ? 240.0f : 120.0f)) {
					still = 0;
					int gone = 0;
					for (auto& z : g_alive) {
						auto a = z.handle.get();
						if (a && !a->IsDead() && Director::IsGreat(a.get())) {
							// (Dec 6, the soak test: a dragon mini-boss flew off 20,000 away and the night stood still for good with it "alive")
							// a dragon out past 6,000 is set down near you too - it takes to the air again from there
							const float apart = a->GetPosition().GetDistance(a_player->GetPosition());
							const bool  dragon = a->HasKeywordString("ActorTypeDragon");
							if (a->GetWorldspace() == a_player->GetWorldspace() && ((!dragon && a->Is3DLoaded() && apart >= 1500.0f) || (dragon && apart >= 6000.0f))) {
								logger::info("night {}: {} out of reach ({:.0f} away) - brought back", g_current, a->GetName(), apart);
								Resurface(a.get(), a_player);  // (only one out of reach)
							}
							continue;
						}
						if (a && !a->IsDead() && a->Is3DLoaded() && a->GetPosition().GetDistance(a_player->GetPosition()) < 1500.0f) continue;
						if (a) Vanish(a.get());
						++gone;
					}
					std::erase_if(g_alive, [&](const Spawned& z) { auto a = z.handle.get(); return !a || a->IsDisabled(); });
					logger::warn("night {}: wave {} made no progress for 2 minutes ({} of {} spawned, {} alive) - {} out of reach crumbled{}", g_current, g_wave,
						g_waveSpawned, g_waveSize, alive, gone, g_waveSpawned < g_waveSize ? ", the rest let go" : "");
					if (g_waveSpawned < g_waveSize) g_waveSpawned = g_waveSize;
					lastSpawned = -1;
				}
			}
			if (g_waveSpawned < g_waveSize) {
				const float boost = Curse::SpawnBoost() * (g_event >= 0 ? gen::kEvents[g_event].spawnMult : 1.0f);
				// (Noah: "each wave [should] spawn more zombies at a time ... the rotation of the spawn points should last longer
				// each wave, so there are more enemies in the field") how many walk at once: 10 on the night's first wave, 4 more
				// each wave after it, 2 more each night (and never fewer than the night's old count); they still rise one by one,
				// each at the next spawn point in turn
				const int   field = std::max(g_toSpawn, 10 + 4 * (std::max(1, g_wave) - 1) + 2 * (std::max(1, g_current) - 1));
				const int   want = std::min({ static_cast<int>(field * Curse::SpawnBoost()), R.maxAlive, g_waveSize });   // (Noah, Dec 6, for frame rate: at most 45 at once - the same number a night, in more of the waves' turns)
				// (Noah, filming night 10: "there's only like 4 zombies" - in the free camera your body isn't updated, and with its place
				// written under the camera Skyrim took it for in mid-air: no one was raised) in the free camera the mid-air rule is off
				const bool filmCam = RE::PlayerCamera::GetSingleton() && RE::PlayerCamera::GetSingleton()->IsInFreeCameraMode();
				// (Dec 2, his wait-for-night test: no dead came at all) a body Skyrim keeps marking "in the air" after a wait or a
				// rest - though you stand on the ground - held every spawn for good. A real fall or jump is over in a few
				// seconds: "in the air" for more than four, with the ground under your feet, no longer holds the night
				static float airborne = 0;
				airborne = a_player->IsInMidair() ? airborne + a_delta : 0.0f;
				bool inAir = a_player->IsInMidair();
				if (inAir && airborne > 4.0f) {
					const auto pp = a_player->GetPosition();
					if (const auto top = WalkTop(a_player->GetParentCell(), pp, 120.0f); top && pp.z - *top < 60.0f) {
						inAir = false;
						if (static int told = 0; told++ < 5) logger::warn("night: you have stood on the ground {:.0f} s that Skyrim still calls mid-air - spawning goes on", airborne);
					}
				}
				// (and why nothing rises, written once a wave if none has for 15 s)
				static float none = 0;
				static int   noneWave = -1;
				if (g_waveSpawned == 0 && g_wave != noneWave && (none += a_delta) > 15.0f) {
					noneWave = g_wave, none = 0;
					logger::warn("night {}: wave {} - nothing has risen in 15 s | pause {:.1f} timer {:.1f} alive {} of {} | gliding {} mid-air {} ({:.0f} s) film {}", g_current, g_wave,
						g_pause, g_spawnTimer, g_alive.size(), want, Movement::Gliding(), a_player->IsInMidair(), airborne, filmCam);
				}
				if (g_waveSpawned > 0) none = 0;
				// (his playtest, Dec 23, 18:32: the game went down as his save loaded after a fall - bodies were still being built for the portals as the load began)
				// while you lie fallen, and as your save comes up, no more are called
				if (g_pause <= 0 && !g_bodyStall && !Party::SoloFallen() && (g_spawnTimer -= a_delta) <= 0 && WaveAlive() < want && !Movement::Gliding() && (filmCam || !inAir)) {  // (none dropped in under you while you fly: the crash)
					const int th = ThemeNowImpl();
					const int fin = th >= 0 ? gen::kEvents[th].finale : -1;
					const bool last = g_waveSpawned == g_waveSize - 1;
					if (last && fin >= 0 && !g_finaleSpawned && Forms::Enemy(static_cast<std::size_t>(fin))) {  // the theme's own last one (the Goblin Warlord)
						g_finaleSpawned = true;
						if (SpawnOne(a_player, fin)) {
							++g_waveSpawned;
							Hud::Banner(std::string(gen::kEnemies[fin].label) + " leads them!", 3.0f);
						}
					} else {
						// (Noah, Dec 23: "a handful of zombies that walk out instead of one per portal") the dead rise three to five together, beside one
						// another, a breath apart (one body built at a time), and share a portal (JoinGate). The night's count, how many walk at once
						// and how many rise a minute are as they were: the pause after a handful is as long as they'd have taken one by one. With no
						// room for a handful it waits, 4 s at most, for more of them to fall
						if (g_squad.left <= 0) {
							const int remain = g_waveSize - g_waveSpawned - (fin >= 0 && !g_finaleSpawned ? 1 : 0), room = want - WaveAlive();
							const int size = std::max(1, std::min(static_cast<int>(Uniform(3.0f, 5.999f)), remain));
							if (room < std::min(size, 3) && (g_squad.waited += a_delta) < 4.0f) return;
							g_squad = { ++g_squadIds, std::min(size, room), std::min(size, room), 0.0f, false, {} };
							if (static int told = 0; told++ < 20) logger::info("night {}: handful {} of {} ({} still to come this wave, {} up of {})", g_current, g_squad.id, g_squad.size, remain, WaveAlive(), want);
						}
						if (g_squad.placed && g_squad.at.GetDistance(a_player->GetPosition()) > 3500.0f) g_squad.placed = false;   // (you have gone elsewhere meanwhile)
						const auto pick = PickEnemy();
						const bool great = pick && (gen::kEnemies[*pick].elite || gen::kEnemies[*pick].bossEvery > 0);   // (it comes alone, by its own red one)
						std::optional<RE::NiPoint3> beside = g_squad.placed && !great ? BesideSpot(a_player, g_squad.at) : std::nullopt;
						const bool room2 = beside.has_value();
						if (!beside && g_squad.placed && !great) beside = g_squad.at + RE::NiPoint3{ Uniform(-45.0f, 45.0f), Uniform(-45.0f, 45.0f), 0 };   // (no clear floor beside it: it waits where the first stands, unseen, for its turn)
						g_raisingSquad = great ? 0 : g_squad.id;
						const bool up = pick && SpawnOne(a_player, static_cast<int>(*pick), beside ? &*beside : nullptr);
						g_raisingSquad = 0;
						if (static int told = 0; told++ < 40) logger::info("night: handful {}, {} left: {} {} ({})", g_squad.id, g_squad.left, pick ? gen::kEnemies[*pick].id : "none", up ? "raised" : "NOT raised", great ? "alone" : room2 ? "beside the first" : beside ? "on the first's spot" : "the first");
						if (up) {
							++g_waveSpawned;
							if (!great && !beside && !g_alive.empty()) if (auto a = g_alive.back().handle.get()) g_squad.at = a->GetPosition(), g_squad.placed = true;   // (the first, or no room beside it: the rest gather here)
						}
						if (--g_squad.left > 0) {
							g_spawnTimer = 0.12f;
							return;
						}
						g_spawnTimer = SpawnDelay(g_current) * static_cast<float>(g_squad.size) / std::max(0.25f, boost);
						return;
					}
					g_spawnTimer = SpawnDelay(g_current) / std::max(0.25f, boost);
				}
				return;
			}
			if (WaveAlive() > 0) {
				return;
			}
			if (g_wave >= g_waves && Echo::SiegeActive()) {
				return;  // (the story audit: the night's last wave cleared between a siege's waves ended it before its dragon came)
			}
			if (g_priestHold) {  // (the night's last wave is down: its Dragon Priest is the last of it)
				static auto since = std::chrono::steady_clock::now();
				if (g_champ.handle.get() || g_priestHoldT < 0.01f) since = std::chrono::steady_clock::now(), g_priestHoldT = 1.0f;
				if (std::chrono::steady_clock::now() - since < std::chrono::minutes(4)) return;
				// (he never found ground to rise on, or you left the city: the dawn comes; he waits for the next night)
				g_priestHold = false;
				logger::info("night {}: the Dragon Priest never rose - the dawn comes", g_current);
				g_nightCleared = true;
				g_waveTheme = -1;
				Curse::OnNightCleared();
				Forms::Play(gen::Sound::round_end);
				Director::SkipToDawn(fmt::format("NIGHT {} CLEARED - DAWN BREAKS", g_current).c_str());
				return;
			}
			Curse::OnWave(true);
			Stats::Note(Stats::kWave);
			// (the last of the wave falls in slow time; Noah's workshop pick: the night's very last kill holds longer, slower)
			// (Noah, Nov 28: "slow-mo last kill" - longer and slower again, the view drawn in on it)
			if (const bool last = Picks::kLastKillSlow && g_wave >= g_waves && !Echo::SiegeActive(); last) SlowBeat(2.0f, 0.22f), Movement::FovPunch(-9.0f, 2.0f), Audio::Ui(gen::Sound::sx_last_kill_slowmo);   // (his Sounds tab)
			else SlowBeat(0.55f, 0.3f);
			Audio::Duck(3.0f);
			if (auto* pav = a_player->AsActorValueOwner(); pav && !a_player->IsDead() &&
				pav->GetActorValue(RE::ActorValue::kHealth) < 0.15f * pav->GetPermanentActorValue(RE::ActorValue::kHealth)) {
				Stats::Style("LAST STAND", 100);  // (Noah: style - a wave survived on the last of your health)
			}
			logger::info("night {}: wave {} of {} cleared{}", g_current, g_wave, g_waves, g_waveTheme >= 0 ? fmt::format(" ({})", gen::kEvents[g_waveTheme].id) : std::string());
			// (Noah: "the brazier of endless nights should just continue a new night after each wave is completed for the current
			// night") its night won, the next begins at once: the dark holds, a short breath, and the countdown starts again
			if (g_wave >= g_waves && Echo::EndlessNight() && !Coop::Client()) {
				g_waveTheme = -1;
				Curse::OnNightCleared();
				Forms::Play(gen::Sound::round_end);
				const int won = g_current;
				Dawn();
				KeepTheDark();
				Hud::Banner(fmt::format("NIGHT {} CLEARED - THE ENDLESS NIGHT GOES ON", won), 5.0f);
				return;
			}
			if (g_wave >= g_waves && Curse::PriestWaits() && !Coop::Client()) {
				g_priestHold = true, g_priestHoldT = 0.0f;
				Forms::Play(gen::Sound::quest_step);
				Hud::Banner(fmt::format("NIGHT {} - THE LAST WAVE FALLS   THE DRAGON PRIEST RISES", g_current), 6.0f);
				logger::info("night {}: the last wave is down - the night waits for its Dragon Priest", g_current);
				return;
			}
			if (g_wave >= g_waves) {
				g_nightCleared = true;
				g_waveTheme = -1;
				Curse::OnNightCleared();
				Forms::Play(gen::Sound::round_end);
				Director::SkipToDawn(fmt::format("NIGHT {} CLEARED - DAWN BREAKS", g_current).c_str());
				return;
			}
			++g_wave;
			// (Noah) a themed wave: 1 in 6 from wave 3, never two in a row, two a night at most, never the last; not on an
			// event night (the whole night is themed) or a hound night
			const bool wasThemed = g_waveTheme >= 0;
			g_waveTheme = -1;
			g_finaleSpawned = false;
			if (g_event < 0 && !g_special && !Coop::Client() && g_wave >= 3 && g_wave < g_waves && !wasThemed && g_themedCount < 2 &&
				std::uniform_real_distribution<float>(0, 1)(g_rng) < gen::kWaveThemeChance) {
				std::vector<int> ok;
				for (int t = 0; t < static_cast<int>(gen::kEvents.size()); ++t) {
					if (ThemeAvailable(t)) ok.push_back(t);
				}
				if (!ok.empty()) {
					g_waveTheme = ok[std::uniform_int_distribution<std::size_t>(0, ok.size() - 1)(g_rng)];
					++g_themedCount;
				}
			}
			g_waveSize = WaveSize(g_wave);
			g_waveSpawned = 0;
			g_waveRest = kWaveRest;
			Forms::Play(gen::Sound::round_end);
			/* (Noah, Nov 26 doc: no night or wave banners - the night counter says it) */ ;
		}

		// (the Endless Night) the clock set back to the evening's first dark hour, so the next night follows the last at once
		void KeepTheDark()
		{
			auto* cal = RE::Calendar::GetSingleton();
			if (!cal || !cal->gameHour) return;
			const float now = cal->gameHour->value;
			const float want = std::fmod(DuskHour() + 1.0f, 24.0f);
			const float ahead = std::fmod(want - now + 24.0f, 24.0f);  // (forward, never back: the days keep their count)
			cal->gameHour->value = want;
			if (cal->gameDaysPassed) cal->gameDaysPassed->value += ahead / 24.0f;
			if (want < now && cal->gameDay) cal->gameDay->value += 1.0f;  // (past midnight into the next day)
		}
		// the night holds while waves remain: the clock never reaches dawn (it slows near the end and stops just short)
		void HoldNight(RE::PlayerCharacter* a_player)
		{
			auto* cal = RE::Calendar::GetSingleton();
			if (!cal || !cal->gameHour || g_phase != Phase::Fighting || g_nightCleared || g_sunriseOn || Coop::Client() || Curse::SafeHere(a_player)) {
				return;
			}
			const float h = cal->GetHour();
			const float left = std::fmod(DawnHour() - h + 24.0f, 24.0f);
			if (left > 12.0f) {
				return;  // (not a night hour)
			}
			if (left < 0.25f) {
				const float back = 0.25f - left;
				cal->gameHour->value = std::fmod(cal->gameHour->value - back + 24.0f, 24.0f);
				if (cal->gameDaysPassed) {
					cal->gameDaysPassed->value -= back / 24.0f;
				}
			}
		}

		// the night's clock follows its waves: from dusk to just short of dawn as the waves fall (the sky darkens to
		// midnight halfway through the night's dead), never backward; dawn itself comes when the last one is down
		void PaceNight(RE::PlayerCharacter* a_player, float a_delta)
		{
			auto* cal = RE::Calendar::GetSingleton();
			if (!cal || !cal->gameHour || g_phase != Phase::Fighting || g_nightCleared || g_sunriseOn || Coop::Client() || Curse::SafeHere(a_player) || g_waves <= 0) {
				return;
			}
			const float nightHours = std::fmod(DawnHour() - DuskHour() + 24.0f, 24.0f);
			const float since = std::fmod(cal->GetHour() - DuskHour() + 24.0f, 24.0f);
			if (since > nightHours) {
				return;  // (not a night hour)
			}
			const int   killed = std::max(0, g_waveSpawned - WaveAlive());
			const float frac = g_waveSize > 0 ? std::clamp(static_cast<float>(killed) / static_cast<float>(g_waveSize), 0.0f, 1.0f) : 0.0f;
			const float p = std::clamp((static_cast<float>(std::max(0, g_wave - 1)) + frac) / static_cast<float>(g_waves), 0.0f, 0.97f);
			const float target = p * (nightHours - 0.3f);
			if (target > since) {
				ShiftClock(std::min(target - since, a_delta * 0.03f));  // (at most ~2 game minutes a second: the sky turns smoothly)
			}
		}

		void Dawn()
		{
			int n = 0;
			g_bodyStall = false;
			g_boss.spawnIn = -1, g_wantHerald = false;  // (the audit: a boss still waiting to rise came the next night, with no reward)
			// Anyone still fighting our undead lets go first.
			for (auto& h : RE::ProcessLists::GetSingleton()->highActorHandles) {
				if (auto npc = h.get(); npc && !IsOursRaw(npc.get()) && npc->IsInCombat()) {
					auto tgt = npc->GetActorRuntimeData().currentCombatTarget.get();
					if (tgt && IsOursRaw(tgt.get())) {
						EndCombat(npc);
					}
				}
			}
			// Dawn: the dead (standing or fallen) are gone with the light.
			// (Noah: "remove the ash piles at the end of the night") the dead simply go with the light
			for (auto& s : g_alive) {
				if (auto a = s.handle.get()) {
					Vanish(a.get());
					++n;
				}
			}
			g_alive.clear();
			for (auto& h : g_corpses) {
				if (auto a = h.get()) Vanish(a.get());
			}
			g_corpses.clear();
			g_settle.clear();
			EndRisers();
			Undead::Reset();  // no mind outlives the night (they reached for people while disabled)
			if (g_skipped) {
				// (Noah: "skip a night... it shouldn't count as a night survived; the following night is the one it would have been")
				logger::info("dawn: night {} passed by - not counted, {} undead crumbled", Save::Get(gen::kAV_round) + 1, n);
				Curse::OnWave(false);  // (a trial's count for the passed night starts over)
			} else if (g_phase == Phase::Fighting) {
				// Dawn ends the round: one more night survived (one more tally on the board).
				Save::Set(gen::kAV_round, g_current);
				Points::Add(gen::kPoints_round_survived);
				g_bossNight = false;
				Forms::Play(gen::Sound::night_end);
				Stats::NightEnds(g_current);
				logger::info("dawn: night {} survived, {} undead crumbled", g_current, n);
				Party::DawnSave(g_current);  // every game in the party saves at this same dawn
			}
			g_phase = Phase::Day;
			g_skipped = false;
			{
				std::scoped_lock l(Hud::Lock());
				Hud::Edit().countdown = 0;  // (Noah: the countdown stayed up after a skipped night)
			}
			g_toSpawn = 0;
			g_waves = 0, g_wave = 0, g_waveSpawned = 0, g_waveRest = 0;
			g_pause = 0;
			EndEvent();
		}

		// The player on a horse would leave the dead far behind: while they ride, every risen thing runs
		// faster to keep up (kMountChase SpeedMult); off the horse, they slow back to their own pace.
		constexpr float kMountChase = 70.0f;
		void MountChase(RE::PlayerCharacter* a_player)
		{
			const bool riding = a_player && Movement::Riding();
			for (auto& s : g_alive) {
				const float want = riding ? kMountChase : 0.0f;
				if (s.mounted == want) {
					continue;
				}
				if (auto a = s.handle.get(); a && !a->IsDead()) {
					auto* av = a->AsActorValueOwner();
					av->ModActorValue(RE::ACTOR_VALUE_MODIFIER::kTemporary, RE::ActorValue::kSpeedMult, want - s.mounted);
					av->ModActorValue(RE::ACTOR_VALUE_MODIFIER::kTemporary, RE::ActorValue::kCarryWeight, 0.01f);  // (so the new speed takes at once)
					av->ModActorValue(RE::ACTOR_VALUE_MODIFIER::kTemporary, RE::ActorValue::kCarryWeight, -0.01f);
				}
				s.mounted = want;
			}
			static bool was = false;
			if (riding != was) {
				was = riding;
				logger::info("director: player {} - the dead {}", riding ? "mounted" : "on foot", riding ? "run faster" : "back to their pace");
			}
		}

		void Prune()
		{
			for (auto it = g_alive.begin(); it != g_alive.end();) {
				auto a = it->handle.get();
				if (!a || a->IsDeleted()) {
					// (the audit: a reused FormID read as one of ours - the nuke struck it, the truce left it unguarded)
					if (it->fid) g_ours.erase(it->fid), g_summoned.erase(it->fid), g_elites.erase(it->fid);
					it = g_alive.erase(it);
				} else if (a->IsDead()) {
					g_corpses.push_back(it->handle);
					g_fading.push_back({ it->handle, Settings::CorpseSeconds() });  // the body lies there 10 s (MCM), then crumbles
					g_settle.push_back(DeathThrow(a.get(), it->handle));
					g_floaters.push_back({ it->handle });
					Sever::OnDeath(a.get());
					Curse::OnUndeadDeath(a.get());
					it = g_alive.erase(it);
				} else {
					++it;
				}
			}
			while (static_cast<int>(g_corpses.size()) > R.maxCorpses) {
				if (auto a = g_corpses.front().get()) {
					Vanish(a.get());
				}
				g_corpses.pop_front();
			}
		}

		// Corpses that died without going limp (killed mid-animation, the body stays standing): knock them over.
		void TickFading(float a_delta)
		{
			for (auto& [h, t] : g_fading) {
				if ((t -= a_delta) <= 0) {
					if (auto a = h.get(); a && !a->IsDisabled()) {
						if (auto* fx = Forms::Ours(gen::kRiseFx)) {  // a puff of grave-dust where it lay
							if (auto puff = a->PlaceObjectAtMe(fx, false)) {
								puff->SetPosition(a->GetPosition());
								g_fx.push_back({ puff->CreateRefHandle(), 2.0f });
							}
						}
						Vanish(a.get());
						std::erase_if(g_corpses, [&](const RE::ActorHandle& c) { return c == h; });
					}
				}
			}
			std::erase_if(g_fading, [](const auto& e) { return e.second <= 0; });
		}

		void SettleCorpses(RE::PlayerCharacter* a_player, float a_delta)
		{
			auto* proc = a_player->GetActorRuntimeData().currentProcess;
			for (auto& c : g_settle) {
				c.age += a_delta;
				auto a = c.handle.get();
				if (!a || !proc || !a->Is3DLoaded()) {
					c.age = 99.0f;
					continue;
				}
				// Every kill goes limp at once and is thrown back from the player (BO3 ragdolls); a body still
				// upright after that is knocked again, harder.
				RE::NiPoint3 away = a->GetPosition() - a_player->GetPosition();
				away.z = 0;
				away.Unitize();
				// pushed from waist height behind: they fold and drop (a push from below the feet floated them up)
				const RE::NiPoint3 from = a->GetPosition() - away * 60.0f + RE::NiPoint3{ 0, 0, c.zoff };
				if (c.tries == 0) {
					proc->KnockExplosion(a.get(), from, 1.6f * Gun::kRagdoll * c.force);   // (Noah, 2026-11-26: "they fling too far" - half as hard; Dec 19: scaled by the killing blow)
					++c.tries;
				} else if (c.age > 0.3f && !a->IsInRagdollState()) {   // (Dec 19, "Fix stiff/odd falls": a body still standing is knocked again sooner, 0.3 s not 0.6)
					proc->KnockExplosion(a.get(), a->GetPosition() - away * 60.0f + RE::NiPoint3{ 0, 0, 55.0f }, 3.0f + c.tries);
					if (c.tries++ == 1) {
						logger::info("night: knocked over a standing corpse");
					}
					c.age = 0.1f;
				} else if (c.age > 2.5f) {
					c.age = 99.0f;
				}
			}
			std::erase_if(g_settle, [](const Settle& c) { return c.age > 3.0f || c.tries > 5; });
		}

		// (Noah: "sometimes like every 10 zombies killed the body stays floating then despawns 10s later it just looks tacky") a
		// body still hanging over the ground 1.5 s after it fell is made solid again and pushed down from above; if it still
		// hangs a moment later it crumbles to dust there and then rather than float out its ten seconds
		void TickFloaters(RE::PlayerCharacter* a_player, float a_delta)
		{
			if (g_floaters.empty()) return;
			auto* proc = a_player->GetActorRuntimeData().currentProcess;
			for (auto& f : g_floaters) {
				f.age += a_delta;
				auto a = f.h.get();
				if (!a || a->IsDisabled() || !a->Is3DLoaded()) { f.stage = 9; continue; }
				if (f.age < 1.5f || (f.stage == 1 && f.age < 2.6f)) continue;
				auto* root = a->Get3D();
				auto* pelvis = root ? root->GetObjectByName("NPC Pelvis [Pelv]") : nullptr;
				const RE::NiPoint3 at = pelvis ? pelvis->world.translate : a->GetPosition();
				const auto top = WalkTop(a->GetParentCell(), at, 5.0f);
				if (!top || at.z - *top < 70.0f) { f.stage = 9; continue; }   // (on the ground)
				if (f.stage == 0) {
					a->SetCollision(true);
					if (proc) proc->KnockExplosion(a.get(), at + RE::NiPoint3{ 0, 0, 140.0f }, 2.0f);
					f.stage = 1;
					if (static int told = 0; told++ < 20) logger::info("night: {:08X} {} hangs {:.0f} over the ground after dying - pushed down", a->GetFormID(), a->GetName(), at.z - *top);
				} else {
					if (auto* fx = Forms::Ours(gen::kRiseFx)) {   // (a puff of grave-dust, as every body crumbles)
						if (auto puff = a->PlaceObjectAtMe(fx, false)) {
							puff->SetPosition({ at.x, at.y, *top });
							g_fx.push_back({ puff->CreateRefHandle(), 2.0f });
						}
					}
					if (static int told = 0; told++ < 20) logger::info("night: {:08X} {} still hanging - crumbled at once", a->GetFormID(), a->GetName());
					const auto h = f.h;
					Vanish(a.get());
					std::erase_if(g_corpses, [&](const RE::ActorHandle& c) { return c == h; });
					std::erase_if(g_fading, [&](const auto& e) { return e.first == h; });
					f.stage = 9;
				}
			}
			std::erase_if(g_floaters, [](const Floater& f) { return f.stage == 9 || f.age > 4.0f; });
		}

		// ---- night's champions: the Iron Reaper's sweep and the Necromancer's raised dead ----
		int KindIndex(int a_kind)
		{
			for (std::size_t i = 0; i < gen::kEnemies.size(); ++i) {
				if (gen::kEnemies[i].kind == a_kind) {
					return static_cast<int>(i);
				}
			}
			return -1;
		}

		// (Noah: "my character still doesn't take damage from the Curse's enemies") their swings never reached Skyrim's hit
		// (no hit was ever logged from one): within arm's reach and facing you, one of the dead that hasn't landed a blow in
		// a while swings, and the blow lands - the same share of your health as a Skyrim hit of theirs would take
		std::vector<std::pair<RE::ActorHandle, float>> g_queuedHits;  // (Skyrim's own blows, landing when the swing does)
		void TickReach(RE::PlayerCharacter* a_player, float a_delta)
		{
			static std::unordered_map<RE::FormID, float> swing;  // seconds until its next swing lands (<0: none coming)
			if (!a_player || a_player->IsDead() || Coop::Client()) return;
			const auto pp = a_player->GetPosition();
			for (auto& s : g_alive) {
				auto a = s.handle.get();
				if (!a || a->IsDead() || a->IsDisabled() || !a->Is3DLoaded() || s.frenzy > 0 || Undead::IsDancing(a.get())) continue;  // (a dancer lands no blow)
				const int kind = gen::kEnemies[s.enemy].kind;
				if (Director::IsBoss(a.get()) || s.dash > 0 || s.stun > 0 || (kind == 1 && s.windup >= 0)) continue;  // (the bosses have their own blows; a brute mid-move is busy)
				auto&       t = swing.try_emplace(a->GetFormID(), -1.0f).first->second;
				// (Noah: "Thunder Wall knocked enemies on the ground, but they could still swing at me while they were on the
				// ground - make them stand up before dealing damage") knocked down, getting up, or a moment after: no blow
				{
					static std::unordered_map<RE::FormID, std::chrono::steady_clock::time_point> downAt;
					const auto now = std::chrono::steady_clock::now();
					if (a->AsActorState()->GetKnockState() != RE::KNOCK_STATE_ENUM::kNormal || a->IsInRagdollState()) {
						downAt[a->GetFormID()] = now, t = -1.0f;
						continue;
					}
					if (auto it = downAt.find(a->GetFormID()); it != downAt.end()) {
						if (now - it->second < std::chrono::milliseconds(700)) { t = -1.0f; continue; }
						downAt.erase(it);
					}
				}
				const auto  ap = a->GetPosition();
				const float dist = std::hypot(ap.x - pp.x, ap.y - pp.y), dz = std::abs(ap.z - pp.z);
				// (Noah: "they can hit me before I'm in range to hit them with my sword - make their melee range closer") a
				// sword's reach, not a spear's: about the same distance your own blade lands from
				const float reach = 95.0f + a->GetBoundRadius() * 0.5f;
				// (Noah: "the enemies other than the wolves will start trying to attack me from 5 meters or so away which makes
				// them stationary swinging in the air instead of trying to hit me up close") Skyrim's own combat judges its
				// reach (Precision's reach hook, a long weapon, a big body): a swing it begins well out of ours is stopped, and
				// the body is carried on in to you at a run for a moment (its legs running, a wall stops it) - it swings again
				// once it's close
				{
					static std::unordered_map<RE::FormID, float> closing;  // seconds left of being carried in
					const bool aiSwing = a->AsActorState()->GetAttackState() != RE::ATTACK_STATE_ENUM::kNone;
					if (aiSwing && kind != 2 && t < 0 && dist > reach + 90.0f && dist < 900.0f && dz < 300.0f) {
						a->NotifyAnimationGraph("attackStop");
						Undead::HoldSwing(a.get(), 0.6f);
						if (!closing.contains(a->GetFormID()) && closing.size() < 400) {
							closing[a->GetFormID()] = 1.6f;
							if (static int said = 0; said++ < 12) {
								auto* race = a->GetRace();
								auto* eq = a->GetEquippedObject(false);
								auto* wpn = eq ? eq->As<RE::TESObjectWEAP>() : nullptr;
								logger::info("undead: {} began a swing {:.0f} away (our reach {:.0f}) - stopped, carried in (scale {:.2f}, weapon {} reach {:.2f}, race {} unarmed reach {:.0f})",
									a->GetName(), dist, reach, a->GetScale(), wpn ? wpn->GetName() : "none", wpn ? wpn->weaponData.reach : 0.0f,
									race && race->GetFormEditorID() ? race->GetFormEditorID() : "?", race ? race->data.unarmedReach : 0.0f);
							}
						}
					}
					if (auto it = closing.find(a->GetFormID()); it != closing.end()) {
						const RE::NiPoint3 dir{ (pp.x - ap.x) / std::max(1.0f, dist), (pp.y - ap.y) / std::max(1.0f, dist), 0.0f };
						const RE::NiPoint3 chest = ap + RE::NiPoint3{ 0, 0, 70 };
						if ((it->second -= a_delta) <= 0 || dist < reach - 10.0f || dz > 300.0f || RayBlocked(a->GetParentCell(), chest, chest + dir * 80.0f)) {
							closing.erase(it);
						} else {
							a->SetHeading(std::atan2(dir.x, dir.y));
							RE::NiPoint3 next = ap + dir * (std::min(320.0f, dist - reach + 20.0f) * a_delta * 1.0f);
							next = OnGround(next);
							if (std::abs(next.z - ap.z) > 60.0f) next.z = ap.z;
							a->SetPosition(next, true);
						}
					}
				}
				if (t >= 0) {
					if ((t -= a_delta) < 0) {
						// (Noah: "the damage at the end of their contact swing, not the beginning") it waits for the claws to meet you
						// (at most a third of a second more, once: a swing's clip begun again never holds it longer)
						if (static std::unordered_set<RE::FormID> waited; !waited.contains(a->GetFormID())) {
							if (const float wait = std::min(0.3f, Undead::HitDelay(a.get())); wait > 0.02f) {
								waited.insert(a->GetFormID());
								t = wait;
								continue;
							}
						} else {
							waited.erase(a->GetFormID());
						}
						if (dist < reach + 15.0f && dz < 160.0f && Perks::SinceZombieHit(a->GetFormID()) > 0.5f) {
							Perks::OnZombieHit(a.get());
							if (static int said = 0; said++ < 10) logger::info("hurt: {} reached you ({:.0f} away)", a->GetName(), dist);
						}
						t = -1.0f;
					}
					continue;
				}
				// (Noah: "delay their swinging and attacking frequency") a swing every 2.6 s or so each, give or take
				static std::unordered_map<RE::FormID, float> cool;  // seconds until it may swing again (landed or missed)
				auto& c = cool.try_emplace(a->GetFormID(), 0.0f).first->second;
				if ((c -= a_delta) > 0.0f) continue;
				if (dist > reach || dz > 160.0f || Perks::SinceZombieHit(a->GetFormID()) < 2.6f) continue;
				if (cool.size() > 400) cool.clear();
				const float face = std::atan2(pp.x - ap.x, pp.y - ap.y);
				float d = std::fmod(face - a->GetAngleZ() + 3.0f * RE::NI_PI, 2.0f * RE::NI_PI) - RE::NI_PI;
				if (std::abs(d) > 1.2f) continue;
				a->NotifyAnimationGraph("attackStart");  // (the swing shows; its blow lands a moment later)
				t = 0.55f;  // (a beat longer to see it coming)
				cool[a->GetFormID()] = (s.berserk ? 1.4f : 2.6f) + std::uniform_real_distribution<float>(0.0f, 0.9f)(g_rng);  // (the Skeleton Mutant berserk: swipe after swipe)
			}
			if (swing.size() > 400) std::erase_if(swing, [](const auto& e) { return e.second < 0; });
			// Skyrim's own blows from them, held until their swing's claws meet you
			for (auto& q : g_queuedHits) {
				if ((q.second -= a_delta) > 0) continue;
				q.second = -99.0f;
				auto z = q.first.get();
				if (!z || z->IsDead() || z->IsDisabled() || z->AsActorState()->GetKnockState() != RE::KNOCK_STATE_ENUM::kNormal || z->IsInRagdollState()) continue;  // (knocked down: no blow)
				const auto zp = z->GetPosition();
				if (std::hypot(zp.x - pp.x, zp.y - pp.y) < 95.0f + z->GetBoundRadius() * 0.5f + 80.0f && std::abs(zp.z - pp.z) < 180.0f && Perks::SinceZombieHit(z->GetFormID()) > 0.4f) Perks::OnZombieHit(z.get());
			}
			std::erase_if(g_queuedHits, [](const auto& q) { return q.second <= -98.0f; });
		}
		// (the Ettin's frost) you slowed a while; (its roar) the dead near it quicker a while
		float g_chill = 0;
		bool  g_chilled = false;
		void ChillPlayer(float a_seconds) { g_chill = std::max(g_chill, a_seconds); }
		std::vector<std::pair<RE::ActorHandle, float>> g_roused;
		void Rouse(const RE::NiPoint3& a_at, float a_r, RE::Actor* a_self)
		{
			for (auto& o : g_alive) {
				auto z = o.handle.get();
				if (!z || z.get() == a_self || z->IsDead() || z->GetPosition().GetDistance(a_at) > a_r) continue;
				if (std::any_of(g_roused.begin(), g_roused.end(), [&](const auto& e) { return e.first == o.handle; })) continue;
				z->AsActorValueOwner()->ModActorValue(RE::ACTOR_VALUE_MODIFIER::kTemporary, RE::ActorValue::kSpeedMult, 25.0f);
				g_roused.push_back({ o.handle, 6.0f });
			}
		}
		void TickBruteAfter(RE::PlayerCharacter* a_player, float a_delta)
		{
			auto* pav = a_player->AsActorValueOwner();
			g_chill = std::max(0.0f, g_chill - a_delta);
			if (g_chill > 0 && !g_chilled) {
				pav->ModActorValue(RE::ACTOR_VALUE_MODIFIER::kTemporary, RE::ActorValue::kSpeedMult, -30.0f), g_chilled = true;
				pav->ModActorValue(RE::ACTOR_VALUE_MODIFIER::kTemporary, RE::ActorValue::kCarryWeight, 0.01f), pav->ModActorValue(RE::ACTOR_VALUE_MODIFIER::kTemporary, RE::ActorValue::kCarryWeight, -0.01f);
			} else if (g_chill <= 0 && g_chilled) {
				pav->ModActorValue(RE::ACTOR_VALUE_MODIFIER::kTemporary, RE::ActorValue::kSpeedMult, 30.0f), g_chilled = false;
				pav->ModActorValue(RE::ACTOR_VALUE_MODIFIER::kTemporary, RE::ActorValue::kCarryWeight, 0.01f), pav->ModActorValue(RE::ACTOR_VALUE_MODIFIER::kTemporary, RE::ActorValue::kCarryWeight, -0.01f);
			}
			for (auto& [h, t] : g_roused) {
				if ((t -= a_delta) > 0) continue;
				if (auto z = h.get(); z && !z->IsDead()) z->AsActorValueOwner()->ModActorValue(RE::ACTOR_VALUE_MODIFIER::kTemporary, RE::ActorValue::kSpeedMult, -25.0f);
			}
			std::erase_if(g_roused, [](const auto& e) { return e.second <= 0; });
			// (the Goblin Warlord fallen) its goblins scatter, and are gone
			static std::vector<std::pair<RE::ActorHandle, float>> fleeing;
			for (auto& [h, t] : fleeing) {
				if ((t -= a_delta) > 0) continue;
				if (auto g = h.get(); g && !g->IsDead()) g->KillImmediate();
			}
			std::erase_if(fleeing, [](const auto& e) { return e.second <= 0; });
			for (auto& s : g_alive) {
				if (s.band.empty() || gen::kEnemies[s.enemy].id != "hf_goblin_warlord") continue;
				auto w = s.handle.get();
				if (w && !w->IsDead()) continue;
				for (auto& h : s.band) {
					if (auto g = h.get(); g && !g->IsDead()) {
						g->AsActorValueOwner()->SetActorValue(RE::ActorValue::kConfidence, 0);
						EndCombat(g);
						SafeCombat(g, a_player);  // (cowardly now: it runs)
						fleeing.push_back({ h, 5.0f });
					}
				}
				s.band.clear();
			}
		}
		void TickChampions(RE::PlayerCharacter* a_player, float a_delta)
		{
			// a necromancer raises our own dead (never Skyrim's skeletons with their swords and maces)
			static int  minionRow = [] { for (int i = 0; i < static_cast<int>(gen::kEnemies.size()); ++i) if (gen::kEnemies[i].id == "zombie") return i; return -1; }();
			static std::vector<RE::ActorHandle> raised;
			std::erase_if(raised, [](const RE::ActorHandle& h) { auto a = h.get(); return !a || a->IsDead() || a->IsDeleted(); });
			std::vector<RE::NiPoint3> raise;
			std::vector<std::pair<RE::ActorHandle, RE::NiPoint3>> calls;  // (the Goblin Warlord's horn)
			static int goblinRow = [] { for (int i = 0; i < static_cast<int>(gen::kEnemies.size()); ++i) if (gen::kEnemies[i].id == "hf_goblin") return i; return -1; }();
			int minions = static_cast<int>(raised.size());
			for (auto& s : g_alive) {
				const int kind = gen::kEnemies[s.enemy].kind;
				if (kind != 1 && kind != 2) {
					continue;
				}
				auto a = s.handle.get();
				if (!a || a->IsDead() || !a->Is3DLoaded()) {
					continue;
				}
				const float dist = a->GetPosition().GetDistance(a_player->GetPosition());
				auto*       av = a->AsActorValueOwner();
				if (kind == 1) {
					// (Noah: "I don't want brutes to have that snare ability - I want each brute to have their own unique
					// ability") no chain hook, no shared scythe: each its own move below, its blows otherwise its own (TickReach)
					const std::string_view id = gen::kEnemies[s.enemy].id;
					const float maxHp = av->GetPermanentActorValue(RE::ActorValue::kHealth), hp = av->GetActorValue(RE::ActorValue::kHealth);
					// enraged below a third of its health: faster, and its move comes round sooner
					if (!s.enraged && hp < maxHp * 0.35f) {
						s.enraged = true;
						av->ModActorValue(RE::ACTOR_VALUE_MODIFIER::kTemporary, RE::ActorValue::kSpeedMult, 35.0f);
						Forms::PlayAt(gen::Sound::champ_enrage, a.get());
					}
					const RE::NiPoint3 ap = a->GetPosition(), pp = a_player->GetPosition();
					const float  yaw = a->GetAngleZ();
					const RE::NiPoint3 fwd{ std::sin(yaw), std::cos(yaw), 0.0f };
					RE::NiPoint3 toP = pp - ap;
					toP.z = 0;
					const float  flat = toP.Length();
					const RE::NiPoint3 dirP = flat > 1.0f ? toP / flat : fwd;
					const float  dz = std::abs(pp.z - ap.z);
					const bool   up = a_player->IsInMidair();  // (jumped: the ground's blows miss you)
					const bool   alive = !a_player->IsDead();
					const float  cdm = s.enraged ? 0.65f : 1.0f;
					auto*        cell = a->GetParentCell();
					auto clear = [&] { bool l = false; return a->HasLineOfSight(a_player, l) && l; };
					auto ring = [&](const RE::NiPoint3& c, float r, int n, std::string_view look) {
						for (int k = 0; k < n; ++k) {
							const float t = 2.0f * RE::NI_PI * k / n;
							Gun::FxBlast(look, OnGround(c + RE::NiPoint3{ std::cos(t) * r, std::sin(t) * r, 0.0f }) + RE::NiPoint3{ 0, 0, 10 }, 0.02f * k);
						}
					};
					auto knock = [&](float mag) {
						if (auto* pr = a_player->GetActorRuntimeData().currentProcess) pr->KnockExplosion(a_player, ap, mag);
					};
					auto windUp = [&](float sec, const char* anim) {
						s.windup = sec;
						if (anim) a->NotifyAnimationGraph(anim);
						Forms::PlayAt(gen::Sound::champ_telegraph, a.get());
					};
					// a charge or a leap in flight (the body carried, its own legs running or its leap clip playing)
					if (s.dash > 0) {
						s.dash -= a_delta;
						if (id == "hf_minotaur") {  // (it bends its run toward you, but slowly: a side-step beats it)
							const float want = std::atan2(dirP.x, dirP.y), have = std::atan2(s.dashDir.x, s.dashDir.y);
							float d = std::fmod(want - have + 3.0f * RE::NI_PI, 2.0f * RE::NI_PI) - RE::NI_PI;
							d = std::clamp(d, -0.7f * a_delta, 0.7f * a_delta);
							s.dashDir = { std::sin(have + d), std::cos(have + d), 0.0f };
						}
						if (id == "bonebrute") {  // the leap: an arc onto where you stood
							const float u = std::clamp(1.0f - s.dash / s.dashLen, 0.0f, 1.0f);
							RE::NiPoint3 at = s.dashFrom + (s.dashTo - s.dashFrom) * u;
							// (the clip itself lifts the body: its jump attack's own arc, 1.3 m at the top)
							a->SetPosition(at, true);
							if (s.dash <= 0) {  // it lands: the ground cracks
								Gun::FxBlast("giantslam", s.dashTo);
								ring(s.dashTo, 200.0f, 6, "dark");
								Forms::PlayAt(gen::Sound::boss_quake, a.get());
								if (alive && pp.GetDistance(s.dashTo) < 300.0f && !up) {
									Director::HurtPlayer(0.15f, true);
									Hud::Banner("CRUSHED", 0.8f);
								}
								s.ability = 9.0f * cdm;
							}
						} else {
							const float speed = id == "hf_minotaur" ? 760.0f : 860.0f;
							const RE::NiPoint3 chest = ap + RE::NiPoint3{ 0, 0, 70 };
							a->SetHeading(std::atan2(s.dashDir.x, s.dashDir.y));
							if (alive && flat < 120.0f && dz < 150.0f) {  // it runs you down
								s.dash = -1.0f;
								if (id == "hf_minotaur") {
									Director::HurtPlayer(0.18f, false);
									knock(1.2f);
									Hud::Banner("GORED", 0.8f);
								} else {
									Director::HurtPlayer(0.16f, true);
									Hud::Banner("BASHED", 0.8f);
								}
								Forms::PlayAt(gen::Sound::boss_land, a_player);
							} else if (RayBlocked(cell, chest, chest + s.dashDir * 95.0f)) {  // into a wall
								s.dash = -1.0f;
								Forms::PlayAt(gen::Sound::boss_land, a.get());
								Gun::FxBlast("giantslam", ap + s.dashDir * 60.0f);
								if (id == "bloater") {  // the Barrow Champion: dazed for three seconds - your moment
									s.stun = 3.0f, s.stunAt = ap;
									a->NotifyAnimationGraph("staggerStart");
									if (flat < 2500.0f) Hud::Banner("STUNNED - STRIKE NOW", 1.2f);
								} else {
									s.stun = 1.0f, s.stunAt = ap;
									a->NotifyAnimationGraph("staggerStart");
								}
							} else {
								RE::NiPoint3 next = ap + s.dashDir * (speed * a_delta);
								next = OnGround(next);
								if (std::abs(next.z - ap.z) > 60.0f) next.z = ap.z;  // (indoors no land: the floor it is on)
								a->SetPosition(next, true);
							}
						}
						continue;
					}
					if (s.stun > 0) {  // dazed where it hit
						s.stun -= a_delta;
						a->SetPosition(s.stunAt, true);
						continue;
					}
					if (s.windup >= 0) {
						if ((s.windup -= a_delta) >= 0) continue;
						// the move it wound up for
						if (id == "reaper") {  // Thane of the Mound - Grave Sweep: a half circle in front of it
							for (int k = -2; k <= 2; ++k) {
								const float t = yaw + 0.38f * k;
								Gun::FxBlast("dark", OnGround(ap + RE::NiPoint3{ std::sin(t) * 220.0f, std::cos(t) * 220.0f, 0 }) + RE::NiPoint3{ 0, 0, 40 }, 0.03f * (k + 2));
							}
							Forms::PlayAt(gen::Sound::boss_claw, a.get());
							if (alive && flat < 340.0f && dz < 160.0f && (fwd.x * dirP.x + fwd.y * dirP.y) > -0.05f && !up) {
								Director::HurtPlayer(0.15f, false);
								auto* pav = a_player->AsActorValueOwner();
								pav->DamageActorValue(RE::ActorValue::kStamina, pav->GetActorValue(RE::ActorValue::kStamina) * 0.5f);
								// (Noah, Dec 5: "the stronger draugr have a move that knocks me on the ground over and over" - his pick: a
								// stagger, no knockdown) the sweep throws you off your feet no more: you stumble
								a_player->SetGraphVariableFloat("staggerMagnitude", 0.6f);
								a_player->NotifyAnimationGraph("staggerStart");
								Hud::Banner("SWEPT", 0.8f);
							}
							s.ability = 7.0f * cdm;
						} else if (id == "brute") {  // the Bone Jotunn - Ground Pound: a ring 6 m round
							Gun::FxBlast("giantslam", ap);
							ring(ap, 240.0f, 8, "shoutarea");
							Forms::PlayAt(gen::Sound::boss_quake, a.get());
							if (alive && flat < 420.0f && dz < 150.0f && !up) {
								// (Noah: "one of the stronger Draugr enemies keeps stunning me over and over") the pound hurts and
								// shakes the ground, but no longer staggers you
								Director::HurtPlayer(0.14f, false);
								Hud::Banner("QUAKE", 0.8f);
							}
							s.ability = 8.0f * cdm;
						} else if (id == "king") {  // the Gatekeeper - Sealed Gate: bones rise behind you
							s.gate = 4.0f, s.gateN = dirP, s.gateAt = pp + dirP * 220.0f, s.gateFx = 0, s.gateHp = hp;
							Forms::PlayAt(gen::Sound::champ_summon, a.get());
							if (flat < 2500.0f) Hud::Banner("THE GATE IS SEALED", 1.0f);
							s.ability = 15.0f * cdm;
						} else if (id == "knight") {  // Thorgar - Skull Toss: a burning skull where you stand, then a fire that lingers
							const RE::NiPoint3 at = OnGround(pp);
							Forms::PlayAt(gen::Sound::cast_heavy, a.get());
							g_hazards.push_back({ at, 0.7f, 150.0f, 0.08f, "fireball", false });
							for (int k = 1; k <= 5; ++k) g_hazards.push_back({ at, 0.7f + 0.5f * k, 130.0f, 0.025f, "atrofire", false });
							s.ability = 6.0f * cdm;
						} else if (id == "bloater" || id == "hf_minotaur") {  // Shield Charge / Gore Rush
							s.dashDir = dirP, s.dashLen = s.dash = id == "hf_minotaur" ? 1.8f : 1.2f;
							Forms::PlayAt(gen::Sound::boss_growl, a.get());
							s.ability = (id == "hf_minotaur" ? 10.0f : 9.0f) * cdm;
						} else if (id == "hf_ettin") {  // the frost head breathes
							s.breath = 1.5f, s.breathTick = 0;
							Forms::PlayAt(gen::Sound::boss_breath, a.get());
							s.ability = 8.0f * cdm;
						} else if (id == "bonebrute") {  // the Skeleton Mutant leaps
							s.dashFrom = ap, s.dashTo = OnGround(pp - dirP * 60.0f), s.dashLen = s.dash = 1.07f;  // (frames 16-48 of its jump attack: in the air)
						}
						continue;
					}
					// (the Gatekeeper) the gate's own bones: you cannot walk back through them
					if (s.gate > 0) {
						s.gate -= a_delta;
						const RE::NiPoint3 side{ -s.gateN.y, s.gateN.x, 0.0f };
						if ((s.gateFx -= a_delta) <= 0) {
							s.gateFx = 0.45f;
							for (int k = -3; k <= 3; ++k) Gun::FxBlast("paralyze", OnGround(s.gateAt + side * (110.0f * k)) + RE::NiPoint3{ 0, 0, 20 }, 0.02f * (k + 3));
						}
						const RE::NiPoint3 rel = pp - s.gateAt;
						const float past = rel.x * s.gateN.x + rel.y * s.gateN.y, along = std::abs(rel.x * side.x + rel.y * side.y);
						if (alive && past > -20.0f && along < 380.0f && std::abs(rel.z) < 250.0f) {
							a_player->SetPosition(pp - s.gateN * (past + 30.0f), true);
						}
						if (hp < s.gateHp - maxHp * 0.08f) {  // hurt it hard enough and the bones fall
							s.gate = 0;
							for (int k = -3; k <= 3; ++k) Gun::FxBlast("dark", OnGround(s.gateAt + side * (110.0f * k)) + RE::NiPoint3{ 0, 0, 40 });
							if (flat < 2500.0f) Hud::Banner("THE GATE BREAKS", 0.8f);
						}
					}
					// (the Ettin) frost breath in a cone before it: slows you
					if (s.breath > 0) {
						s.breath -= a_delta;
						if ((s.breathTick -= a_delta) <= 0) {
							s.breathTick = 0.25f;
							for (int k = 1; k <= 3; ++k) Gun::FxBlast("frost", ap + fwd * (150.0f * k) + RE::NiPoint3{ 0, 0, 90 });
							if (alive && flat < 540.0f && dz < 200.0f && (fwd.x * dirP.x + fwd.y * dirP.y) > 0.8f) {
								Director::HurtPlayer(0.02f, false);
								ChillPlayer(3.0f);
							}
						}
					}
					s.ability -= a_delta;
					s.hook -= a_delta;
					if (id == "bonebrute" && !s.berserk && hp < maxHp * 0.5f) {  // past half: it roars and goes berserk
						s.berserk = true;
						av->ModActorValue(RE::ACTOR_VALUE_MODIFIER::kTemporary, RE::ActorValue::kSpeedMult, 40.0f);
						Forms::PlayAt(gen::Sound::champ_enrage, a.get());
						if (flat < 2500.0f) Hud::Banner("BERSERK", 0.9f);
					}
					if (s.ability > 0 && !(id == "hf_ettin" && s.hook <= 0) && !(id == "hf_goblin_warlord")) continue;
					if (id == "reaper" && flat < 320.0f) windUp(0.8f, "attackPowerStartForward");
					else if (id == "brute" && flat < 600.0f && hp < maxHp * 0.3f) windUp(0.9f, "attackPowerStart");   // (Noah, Dec 5, the wind blasts: "make it happen only once the enemy's health is lower than 30%")
					else if (id == "king" && flat > 250.0f && flat < 1500.0f && clear()) windUp(0.6f, "attackStart");
					else if (id == "knight" && flat > 400.0f && flat < 1500.0f && clear()) windUp(0.6f, "attackStart");
					else if ((id == "bloater" || id == "hf_minotaur") && flat > 450.0f && flat < 1600.0f && clear()) windUp(0.8f, "attackPowerStartForward");
					else if (id == "bonebrute" && flat > 450.0f && flat < 1400.0f && clear()) {
						windUp(0.53f, nullptr);  // (its crouch: the clip's first 16 frames)
						Undead::CueFor(a.get(), Undead::kCueLeap, 0.3f);
					}
					else if (id == "hf_ettin") {
						if (s.hook <= 0 && flat < 2500.0f) {  // the other head roars: the dead near it come on faster
							s.hook = 13.0f * cdm;
							Gun::FxBlast("shoutarea", ap + RE::NiPoint3{ 0, 0, 80 });
							Forms::PlayAt(gen::Sound::boss_growl, a.get());
							Rouse(ap, 900.0f, a.get());
						} else if (s.ability <= 0 && flat < 480.0f && (fwd.x * dirP.x + fwd.y * dirP.y) > 0.6f) windUp(0.6f, "attackPowerStart");
					}
					else if (id == "hf_goblin_warlord" && s.ability <= 0 && flat < 3000.0f && goblinRow >= 0) {  // Rally Horn
						std::erase_if(s.band, [](const RE::ActorHandle& h) { auto g = h.get(); return !g || g->IsDead(); });
						s.ability = 20.0f;
						const int n = std::min(3, 4 - static_cast<int>(s.band.size()));
						if (n > 0) {
							Forms::PlayAt(gen::Sound::shout_toll, a.get());
							if (flat < 2500.0f) Hud::Banner("THE WAR HORN SOUNDS", 1.0f);
							for (int k = 0; k < n; ++k) {
								const float ang = Uniform(0.0f, 2.0f * RE::NI_PI);
								const RE::NiPoint3 at = ap + RE::NiPoint3{ std::cos(ang) * 160.0f, std::sin(ang) * 160.0f, 0.0f };
								calls.push_back({ s.handle, at });
							}
						}
					}
								} else if (kind == 2) {
					// Void Hex: a mark of dark fire under your feet a moment before it bursts (its own sound, no Skyrim spell)
					if ((s.hook -= a_delta) <= 0 && dist > 250.0f && dist < 1800.0f) {
						s.hook = s.enraged ? 3.0f : 4.5f;
						const auto at = OnGround(a_player->GetPosition());
						// (Noah: "these green pulses with like a red effect after ... pretty annoying") its mark is a small dark
						// ripple now, not the paralysis dome
						Gun::FxBlast("dark", at + RE::NiPoint3{ 0, 0, 8 }, 0.0f);
						g_hazards.push_back({ at, 0.9f, 120.0f, 0.07f, "dark", false });
						Forms::PlayAt(gen::Sound::vo_necro_attack, a.get());
						Audio::AtPoint(gen::Sound::boom_animunculi, at, 0.9f, 0.8f);
						Undead::CueFor(a.get(), Undead::kCueChannel, 0.8f);
					}
					if ((s.ability -= a_delta) <= 0 && dist < 3500.0f) {
						s.ability = 11.0f;
						if (minions < 8 && minionRow >= 0) {
							for (int k = 0; k < 2; ++k) {
								const float ang = Uniform(0.0f, 2.0f * RE::NI_PI);
								raise.push_back(a->GetPosition() + RE::NiPoint3{ std::cos(ang) * 140.0f, std::sin(ang) * 140.0f, 0.0f });
							}
							minions += 2;
							Forms::PlayAt(gen::Sound::champ_summon, a.get());
							Undead::CueFor(a.get(), Undead::kCueChannel, 1.5f);
						}
					}
				}
			}
			for (auto& at : raise) {
				if (SpawnOne(a_player, minionRow, &at) && !g_alive.empty()) {
					raised.push_back(g_alive.back().handle);
				}
			}
			for (auto& [boss, at] : calls) {
				if (SpawnOne(a_player, goblinRow, &at) && !g_alive.empty()) {
					const auto h = g_alive.back().handle;
					for (auto& o : g_alive) if (o.handle == boss) o.band.push_back(h);
				}
			}
		}

		RE::TESFaction* UndeadFaction() { return RE::TESDataHandler::GetSingleton()->LookupForm<RE::TESFaction>(gen::kUndeadFaction, gen::kPlugin); }

		// Mass Frenzy: out of the undead faction, set on the nearest of its kind, and the blows are real.
		void TickFrenzy(RE::PlayerCharacter* a_player, float a_delta)
		{
			for (auto& s : g_alive) {
				if (s.frenzy <= 0) {
					continue;
				}
				auto a = s.handle.get();
				if (!a || a->IsDead()) {
					s.frenzy = 0;
					continue;
				}
				if ((s.frenzy -= a_delta) <= 0) {  // back to the hunt
					if (auto* fac = UndeadFaction()) {
						a->AddToFaction(fac, 0);
					}
					EndCombat(a);
					SafeCombat(a, a_player);
					continue;
				}
				if ((s.tear -= a_delta) > 0) {
					continue;
				}
				s.tear = 0.5f;
				RE::Actor* best = nullptr;
				float      bd = 900.0f;
				for (auto& o : g_alive) {
					auto b = o.handle.get();
					if (b && b.get() != a.get() && !b->IsDead()) {
						if (const float d = b->GetPosition().GetDistance(a->GetPosition()); d < bd) {
							bd = d, best = b.get();
						}
					}
				}
				if (!best) {
					continue;
				}
				auto tgt = a->GetActorRuntimeData().currentCombatTarget.get();
				if (!tgt || tgt.get() != best) {
					EndCombat(a);
					SafeCombat(a, best);
				}
				if (bd < 220.0f) {  // in reach: it tears into the other one
					auto*       bav = best->AsActorValueOwner();
					const float hurt = bav->GetPermanentActorValue(RE::ActorValue::kHealth) * 0.12f;
					bav->DamageActorValue(RE::ActorValue::kHealth, hurt);
					if (bav->GetActorValue(RE::ActorValue::kHealth) <= 0 && !best->IsDead()) {
						best->KillImpl(a_player, hurt, true, false);
						Points::Add(gen::kPoints_hit * 5);
					}
				}
			}
		}

		// the nearest of your summons (or a friend's) within a_r of a_of
		RE::Actor* NearestSummon(RE::Actor* a_of, RE::PlayerCharacter* a_player, float a_r)
		{
			RE::Actor* best = nullptr;
			const auto at = a_of->GetPosition();
			for (auto& h : RE::ProcessLists::GetSingleton()->highActorHandles) {
				auto z = h.get();
				if (!z || z.get() == a_player || z->IsDead() || !z->Is3DLoaded() || IsOurs(z.get())) continue;
				if (!(z->IsCommandedActor() || Classes::IsOwnSummon(z.get())) || !Director::PlayerSide(z.get(), a_player)) continue;
				if (const float d = z->GetPosition().GetDistance(at); d < a_r) a_r = d, best = z.get();
			}
			return best;
		}
		// (Dec 2, his night at 23:06: from one moment Skyrim stopped giving the night's dead their bodies - every new one stood
		// bodiless 300 to 4,000 away, none reached him, and each was replaced by another that never loaded either, until he
		// skipped the night) watched here: three or more of ours without a body for 6 s while their cells are loaded is
		// Skyrim's loader stalled. Then nothing new is raised, replaced or set down (each would wait on the same loader and
		// make it worse); what it was doing is written to the log; the night carries on as soon as bodies come. Held 45 s,
		// the bodiless crumble and the wave counts as cleared; a second time in one night, dawn comes and the night counts.
		void WatchBodies(RE::PlayerCharacter* a_player, float a_delta)
		{
			static float tick = 0, stalled = 0;
			if ((tick -= a_delta) > 0) return;
			const float step = 0.5f + std::max(0.0f, -tick);
			tick = 0.5f;
			int bodiless = 0, whole = 0, fresh = 0;
			float nearest = 1e9f;
			for (auto& s : g_alive) {
				auto a = s.handle.get();
				if (!a || a->IsDead() || a->IsDisabled()) continue;
				auto* c = a->GetParentCell();
				if (a->Is3DLoaded()) {
					if (s.noBody > 0.0f) ++fresh;   // (one that was waiting got its body)
					s.noBody = 0, ++whole;
					continue;
				}
				if (!c || !c->IsAttached()) { s.noBody = 0; continue; }   // (its cell let go: the far are handled as ever)
				if ((s.noBody += step) >= 6.0f) ++bodiless, nearest = std::min(nearest, a->GetPosition().GetDistance(a_player->GetPosition()));
			}
			const bool was = g_bodyStall;
			if (!g_bodyStall && bodiless >= 3) {
				g_bodyStall = true, stalled = 0;
				++g_bodyStalls;
				std::size_t mem = 0;
				if (auto* ml = RE::ProcessLists::GetSingleton()) mem = ml->highActorHandles.size();
				logger::warn("night {}: Skyrim has stopped giving bodies - {} of ours bodiless 6 s+ (nearest {:.0f} away), {} whole, {} actors in high process | raising, replacing and setting down held (time {} tonight)",
					g_current, bodiless, nearest, whole, mem, g_bodyStalls);
			} else if (g_bodyStall && (bodiless == 0 || fresh > 0)) {
				g_bodyStall = false;
				logger::info("night {}: bodies come again after {:.0f} s ({} arrived) - the night goes on", g_current, stalled, fresh);
			}
			if (!g_bodyStall) return;
			stalled += step;
			if (stalled < 45.0f) return;
			// 45 s and still none: the bodiless crumble, the wave counts as cleared
			int gone = 0;
			for (auto& s : g_alive) {
				auto a = s.handle.get();
				if (a && !a->IsDead() && !a->Is3DLoaded()) Vanish(a.get()), ++gone;
			}
			std::erase_if(g_alive, [&](const Spawned& z) { auto a = z.handle.get(); return !a || a->IsDisabled(); });
			g_waveSpawned = std::max(g_waveSpawned, g_waveSize);
			g_bodyStall = false, stalled = 0;
			logger::warn("night {}: no bodies for 45 s - {} bodiless crumbled, wave {} counted as cleared", g_current, gone, g_wave);
			if (g_bodyStalls >= 2) {
				logger::warn("night {}: the second stall tonight - dawn comes, and the night counts", g_current);
				Director::SkipToDawn("THE DEAD CANNOT REACH YOU - DAWN COMES", false);
			}
			(void)was;
		}
		void KeepThemComing(RE::PlayerCharacter* a_player, float a_delta)
		{
			WatchBodies(a_player, a_delta);
			SettleCorpses(a_player, a_delta);
			TickFloaters(a_player, a_delta);
			TickFading(a_delta);
			// (Noah: crashes while gliding) the left-behind dead were being moved after you every frame you flew - a dozen
			// actors dropped into cells still loading under a gliding player. Now: never while you glide or fall, only once
			// you have stood on the ground a moment, and one at a time (a quarter second apart)
			static float grounded = 0, relocGap = 0;
			const bool   flying = Movement::Gliding() || a_player->IsInMidair();
			grounded = flying ? 0.0f : grounded + a_delta;
			relocGap = std::max(0.0f, relocGap - a_delta);
			std::vector<std::size_t> refill;  // (spawned after the loop: g_alive must not grow under it)
			struct Refill
			{
				std::vector<std::size_t>& v;
				RE::PlayerCharacter*      p;
				~Refill()
				{
					for (auto e : v) SpawnOne(p, static_cast<int>(e));
				}
			} refiller{ refill, a_player };
			// (Dec 4, the play-test: five of the dead round you, the sixth waiting behind them 300-600 away was called "caught on
			// something" every half minute and set down at a spawn point 2,500 away - it walked back, waited, and was taken again)
			// how many already stand at you: one waiting its turn behind a crowd is not stuck
			int atYou = 0;
			for (auto& c : g_alive) {
				auto ca = c.handle.get();
				if (ca && !ca->IsDead() && !ca->IsDisabled() && ca->Is3DLoaded() && ca->GetPosition().GetDistance(a_player->GetPosition()) < 330.0f) ++atYou;
			}
			// (Dec 23, 17:00, his game: "detect -11, known false, lost true, search 1" - every one that came out far off had lost you before it ever saw
			// you, and stood searching) five times a second each one's fight is told where you are again
			if (static float sense = 0.0f; (sense -= a_delta) <= 0) {
				sense = 0.2f;
				for (auto& s : g_alive) if (auto a = s.handle.get(); gen::kEnemies[s.enemy].forceCombat && a && !a->IsDead() && !a->IsDisabled() && a->Is3DLoaded() && a->IsAIEnabled()) KnowPlayer(a.get(), a_player);
			}
			for (auto& s : g_alive) {
				if (!gen::kEnemies[s.enemy].forceCombat || (s.combatRetry -= a_delta) > 0) {
					continue;
				}
				constexpr float kStep = 0.75f;
				s.combatRetry = kStep;
				auto a = s.handle.get();
				if (!a || a->IsDead() || a->IsDisabled()) {
					continue;
				}
				// (Noah: "some of them are carrying Nordic weapons - they shouldn't have any weapons at all") a weapon that
				// came back after the spawn (the body's outfit put on again as it loaded, a distributor's gift) is taken
				// away again, and its own unseen claws put back in its hands
				s.loaded = a->Is3DLoaded() ? s.loaded + kStep : 0.0f;
				// (the audit: the crash came the frame the outfit went back on, HDT-SMP still building it) only a body that
				// has stood whole for two seconds, out of its portal, is disarmed
				if (const std::string_view rid = gen::kEnemies[s.enemy].id; gen::kEnemies[s.enemy].rig && s.loaded >= 2.0f && !IsRising(a.get()) && (rid == "zombie" || rid == "runner" || rid == "wailer" || rid == "bloater" || rid == "volatile" || rid == "mage" || rid == "girl")) {
					auto* claws = RE::TESDataHandler::GetSingleton()->LookupForm<RE::TESObjectWEAP>(gen::kZombieClaws, gen::kPlugin);
					auto* em = RE::ActorEquipManager::GetSingleton();
					bool  armed = false;
					RE::TESForm* first = nullptr;
					for (bool left : { false, true }) {
						if (auto* eq = a->GetEquippedObject(left); eq && eq != claws && eq != first && (eq->IsWeapon() || (eq->Is(RE::FormType::Armor) && eq->As<RE::TESObjectARMO>()->IsShield()))) {
							first = eq;  // (a two-handed weapon fills both hands: unequipped once)
							armed = true;
							if (auto* b = eq->As<RE::TESBoundObject>()) em->UnequipObject(a.get(), b);
						}
					}
					if (armed && claws) {
						em->EquipObject(a.get(), claws);
						// (Noah: a crash 10 ms after this - HDT-SMP still held the weapon's 3D) the weapon leaves its pack only once the
						// unequip has played out, a second and a half later
						Tasks::Later(1.5f, [h = a->GetHandle(), claws] {
							auto b = h.get();
							if (!b || b->IsDisabled() || b->IsDeleted() || b->IsDead() || !b->Is3DLoaded()) return;
							auto other = b->GetInventory([claws](RE::TESBoundObject& o) {
								if (&o == claws) return false;
								auto* ar = o.As<RE::TESObjectARMO>();
								return o.IsWeapon() || o.IsAmmo() || (ar && ar->IsShield());
							});
							for (auto& [obj, data] : other) {
								if (data.first <= 0 || b->GetEquippedObject(false) == obj || b->GetEquippedObject(true) == obj) continue;  // (still in a hand: the next pass)
								b->RemoveItem(obj, data.first, RE::ITEM_REMOVE_REASON::kRemove, nullptr, nullptr);
							}
						});
						static int told = 0;
						if (told++ < 10) logger::info("night: a {} was holding a weapon again - taken away", rid);
					}
				}
				if (s.frenzy > 0) {
					continue;  // turned on its own kind (TickFrenzy)
				}
				// (Noah: "currently the enemies freeze and then disappear or respawn somewhere else" - the Dance Of Death's dancers,
				// standing still, were called caught on something and set down elsewhere) never moved while it dances
				if (Undead::IsDancing(a.get())) {
					s.still = 0, s.stuck = 0, s.behind = 0, s.lastDist = -1, s.lastPos = a->GetPosition();
					continue;
				}
				// (the audit: a Dragon Priest holding its range was "stuck" and set back down every 10 s - it looked like fleeing;
				// a champion out of its cell was replaced by a plain copy with no reward) champions and dragons are kept like the boss
				const bool  champ = static_cast<bool>(g_champ.handle) && g_champ.handle.get().get() == a.get();
				if (s.mute) {
					if (champ) {  // (a champion keeps its Thu'um)
						s.mute = false;
						if (auto* pr = a->GetActorRuntimeData().currentProcess; pr && pr->high) pr->high->voiceRecoveryTime = 0.0f;
					}
					else HoldVoice(a.get());
				}
				const bool  dragon = a->HasKeywordString("ActorTypeDragon");
				const bool  boss = gen::kEnemies[s.enemy].bossEvery > 0 || champ || dragon;
				const float dist = a->GetPosition().GetDistance(a_player->GetPosition());
				if (dragon && a->Is3DLoaded() && a->GetWorldspace() == a_player->GetWorldspace()) {
					s.behind = 0, s.stuck = 0, s.still = 0;
					continue;  // (a dragon circles and lands on its own: never set down through the ground)
				}
				// Left behind (too far, or its cell unloaded): climb out of the ground again near the player, BO3-style.
				// (Noah: "6 enemies left but they were nowhere to be seen" - the log: the dead replaced again and again, each
				// one "unloaded" though it stood a few steps away, its body still loading - a churn that never let one arrive)
				// one near you that hasn't loaded yet is given time (15 s) before it is replaced; only the far are moved at once
				const bool farOff = dist > gen::kChaseRelocateDist;
				// (the audit: a boss behind a door or caught in a wall held the night forever) out of reach ten seconds, it comes
				// to you: one still whole in your world is set down at a spawn point near you, one whose cell let it go is brought
				// to you first (and set down properly on the next pass)
				if (boss && !IsRising(a.get())) {
					const bool sameWorld = a->Is3DLoaded() && a->GetWorldspace() == a_player->GetWorldspace() && a->GetParentCell() && a_player->GetParentCell() &&
						a->GetParentCell()->IsInteriorCell() == a_player->GetParentCell()->IsInteriorCell();
					if (farOff || !sameWorld) {
						if ((s.behind += kStep) >= 10.0f && relocGap <= 0) {
							relocGap = 1.0f, s.behind = 0, s.stall = 0, s.lastDist = -1;
							if (sameWorld) Resurface(a.get(), a_player);
							else if (auto* bc = a->GetParentCell(); !a->Is3DLoaded() && bc && bc->IsAttached()) continue;  // (the audit: its body still loading - never dragged mid-load)
							else a->MoveTo(a_player);
							logger::info("night: the boss {} out of reach ({:.0f} away) - brought to you", gen::kEnemies[s.enemy].id, dist);
						}
						continue;
					}
				}
				if (!boss && !IsRising(a.get()) && (farOff || !a->Is3DLoaded())) {  // (one still in its portal is never "behind")
					if (g_bodyStall && !a->Is3DLoaded()) continue;   // (Dec 3: while Skyrim gives no bodies, none is replaced - each new one waited too)
					// (Noah: "on night two, halfway through, the enemies just stopped spawning" - the log: every new one stayed
					// bodiless, replaced every few seconds by another that never loaded either) one near you still without a body
					// after 4 s: why is logged, and whatever holds it back is undone (disabled, its AI off) and its body asked for
					if (!farOff && !a->Is3DLoaded() && s.behind < 4.0f && s.behind + kStep >= 4.0f) {
						auto* cell = a->GetParentCell();
						static int told = 0;
						if (told++ < 20) {
							logger::info("night: {} {:08X} has no body {:.0f} away - disabled {} ai {} cell {:08X} attached {} z {:.0f} (you {:.0f}) process {}",
								gen::kEnemies[s.enemy].id, a->GetFormID(), dist, a->IsDisabled(), a->IsAIEnabled(), cell ? cell->GetFormID() : 0,
								cell && cell->IsAttached(), a->GetPosition().z, a_player->GetPosition().z, a->GetActorRuntimeData().currentProcess ? static_cast<int>(a->GetActorRuntimeData().currentProcess->processLevel.get()) : -1);
						}
						if (a->IsDisabled()) a->Enable(false);
						if (!a->IsAIEnabled()) a->EnableAI(true);
						// (the night 4 freeze: the game hung for good inside Skyrim's own "pcb", which waits on the very loader
						// that was busy building these bodies) the cell buffers are never purged from here any more
					}
					static std::deque<std::chrono::steady_clock::time_point> recent;
					const auto nowR = std::chrono::steady_clock::now();
					while (!recent.empty() && nowR - recent.front() > std::chrono::seconds(30)) recent.pop_front();
					const float wait = farOff ? gen::kChaseRelocateSeconds : 15.0f;
					if ((s.behind += kStep) >= wait && grounded >= 1.5f && relocGap <= 0 && recent.size() < 8) {
						recent.push_back(nowR);
						// (crashes right after a burst of these: an actor dragged across cells with MoveTo and then set
						// down elsewhere the same frame, its body still loading on a worker thread) one a second; one still
						// loaded in your worldspace is only set down near you, one whose cell unloaded is taken away and a
						// fresh one climbs out instead
						relocGap = 1.0f;
						s.behind = 0, s.stall = 0, s.lastDist = -1;
						if (a->Is3DLoaded() && a->GetWorldspace() == a_player->GetWorldspace() && a->GetParentCell() && a_player->GetParentCell() &&
							a->GetParentCell()->IsInteriorCell() == a_player->GetParentCell()->IsInteriorCell() && (!a->GetParentCell()->IsInteriorCell() || a->GetParentCell() == a_player->GetParentCell())) {
							Resurface(a.get(), a_player);
							logger::info("night: {} that fell behind set down near you ({:.0f} away)", gen::kEnemies[s.enemy].id, dist);
						} else {
							refill.push_back(s.enemy);
							Vanish(a.get());
							logger::info("night: {} that fell behind replaced ({:.0f} away, unloaded)", gen::kEnemies[s.enemy].id, dist);
						}
					}
					continue;
				}
				s.behind = 0;
				if (!a->Is3DLoaded()) {
					continue;
				}
				// stuck behind a building or on a rock: out of reach and not getting closer for 10 s - it climbs out of the
				// ground again near you (out of sight is not checked: it simply comes back into the fight)
				// (Noah: "getting stuck in porches and behind houses - I constantly have to be looking for zombies") two
				// ways to tell: it has barely moved for three seconds while out of reach (caught on a porch rail, a corner),
				// or it has not got closer for six - either way it climbs out of the ground again at a spawn point near you
				const bool caster = gen::kEnemies[s.enemy].kind == 2;
				{
					const auto here = a->GetPosition();
					if (std::hypot(here.x - s.lastPos.x, here.y - s.lastPos.y) < 70.0f) s.still += kStep;
					else s.lastPos = here, s.still = 0;
					if (IsRising(a.get())) s.lastPos = here, s.still = 0, s.bornSet = false, s.walked = false, s.stood = 0, s.roused = 0;
					else if (!s.bornSet) s.born = here, s.bornSet = true;
				}
				if (!IsRising(a.get()) && a->IsInCombat()) {
					const auto was = KnowPlayer(a.get(), a_player);
					if (static int told = 0; was.find("lost true") != std::string::npos && told++ < 40) logger::info("sense: {:08X} {} had lost you, {:.0f} away: {}", a->GetFormID(), gen::kEnemies[s.enemy].id, dist, was);
				}
				if (s.bornSet && !s.walked) {   // (how long each stood where it came out: the log tells)
					s.stood += kStep;
					// (four of thirty-seven stood "in combat" with you, weapon never drawn: the fight they were given had not taken) given it again
					if (s.stood >= 2.2f && s.roused < 2 && s.still >= 1.4f && s.stood >= 2.2f * static_cast<float>(s.roused + 1) - 0.8f * static_cast<float>(s.roused) && a->IsAIEnabled()) {
						++s.roused;
						EndCombat(a);
						a->EvaluatePackage(true, false);
						Tasks::Later(0.3f, [h = a->GetHandle()] {
							auto b = h.get();
							auto* pc = RE::PlayerCharacter::GetSingleton();
							if (b && pc && !b->IsDead() && !b->IsDisabled() && b->Is3DLoaded()) SafeCombat(b, pc), b->DrawWeaponMagicHands(true);
						});
					}
					if (s.born.GetDistance(a->GetPosition()) > 25.0f || s.stood > 6.0f) {
						s.walked = true;
						if (static int told = 0; told++ < 120) {
							const auto w = NavReach::Way(s.born);
							logger::info("walk: {:08X} {} {} {:.1f} s after it came out ({:.0f} away, way {:.0f}, drawn {})", a->GetFormID(), gen::kEnemies[s.enemy].id, s.stood > 6.0f ? "STILL STANDS" : "set off", s.stood, dist, w ? *w : -1.0f,
								a->AsActorState()->IsWeaponDrawn());
						}
					}
				}
				// (Noah: "the spawn frequency and locations" - the log: one of the dead set back down every second or two) slower to
				// call one stuck, and never where you are looking: only one out of your sight is taken back to a spawn point
				const bool queued = atYou >= 3 && dist < 900.0f;   // (behind the crowd at you: waiting its turn, not caught)
				const bool pinned = !boss && !caster && !queued && dist > 260.0f && s.still >= 5.0f;
				if (queued) s.still = 0;   // (its turn has not come)
				if (!boss && !queued && dist > 400.0f && s.lastDist >= 0 && dist > s.lastDist - 30.0f) s.stuck += kStep;
				else s.stuck = 0;
				bool inView = false;
				{
					const auto pp = a_player->GetPosition(), zp = a->GetPosition();
					const float yaw = a_player->GetAngleZ();
					const float dx = zp.x - pp.x, dy = zp.y - pp.y, len = std::max(1.0f, std::hypot(dx, dy));
					const float facing = (dx * std::sin(yaw) + dy * std::cos(yaw)) / len;  // 1 straight ahead
					inView = facing > 0.45f && dist < 2500.0f && !SightBlocked(a_player, pp + RE::NiPoint3{ 0, 0, 110.0f }, zp + RE::NiPoint3{ 0, 0, 90.0f });
				}
				// (filming: in the free camera your body isn't updated and the dead can't always reach it - each one called stuck was
				// reburied and came again, over and over, "less of them spawning") no reburials while the free camera is out
				// (Dec 23) three seconds on its feet and going nowhere: brought back where it is; if it stands again it is set down afresh, as before
				s.renewed = std::max(0.0f, s.renewed - kStep);
				if (!boss && !caster && !queued && !g_bodyStall && s.renewed <= 0 && s.still >= 3.0f && dist > 300.0f && a->IsAIEnabled() && a->IsInCombat() && a->AsActorState()->GetAttackState() == RE::ATTACK_STATE_ENUM::kNone &&
					!Undead::IsDancing(a.get()) && !Classes::Gilded(a.get()) && a->AsActorValueOwner()->GetActorValue(RE::ActorValue::kParalysis) <= 0 && !a->IsBleedingOut() && !a->IsInMidair()) {
					Renew(a.get(), a_player);
					s.renewed = 9.0f, s.still = 0, s.stuck = 0, s.stall = 0, s.lastDist = -1;
					continue;
				}
				const bool filming = RE::PlayerCamera::GetSingleton() && RE::PlayerCamera::GetSingleton()->IsInFreeCameraMode();
				if (filming || g_bodyStall) s.still = 0, s.stuck = 0;   // (Dec 3: nor while Skyrim gives no bodies - a set-down takes its body away)
				if (!filming && pinned && !s.freed && FreeFromEmerge(a.get())) {
					s.freed = true, s.still = 0, s.lastPos = a->GetPosition();   // (its legs given back first: reburied only if it still won't move)
					continue;
				}
				// (Dec 6, the soak at night 4: one of the dead stood inside the shrine's pillar two steps from you, the wave's last, for minutes -
				// too near to be called caught, and no blow could reach it) one close by that hasn't moved for 8 s with stone between you and
				// its chest is set down again, even in sight
				{
					const bool swinging = a->AsActorState()->GetAttackState() != RE::ATTACK_STATE_ENUM::kNone;
					const bool held = Undead::IsDancing(a.get()) || Classes::Gilded(a.get()) || a->AsActorValueOwner()->GetActorValue(RE::ActorValue::kParalysis) > 0 || a->IsBleedingOut();   // (a dancer, a gold statue, the paralysed: held on purpose)
					if (dist <= 260.0f && !swinging && !caster && !held && !IsRising(a.get())) s.idleNear += kStep;
					else s.idleNear = 0;
				}
				const bool wedged = !boss && !queued && s.idleNear >= 10.0f && s.still >= 10.0f;   // (the soak at night 14: ten of a crowd round you, waiting their turn, were taken for wedged - only one with no crowd at you is)
				if (!filming && (((pinned || s.stuck >= 10.0f) && !inView) || wedged) && grounded >= 1.5f && relocGap <= 0 && !IsRising(a.get())) {
					// (Noah: "they get stuck, and then they teleport underground" - over a hundred a night: Find why they freeze)
					// what one called stuck was doing, for the first ones each session
					if (static int told = 0; told++ < 40) {
						auto*       ac = a.get();
						auto        tgt = ac->GetActorRuntimeData().currentCombatTarget.get();
						auto*       pkg = ac->GetCurrentPackage();
						bool        animDriven = false, bInJump = false;
						ac->GetGraphVariableBool("bAnimationDriven", animDriven);
						ac->GetGraphVariableBool("bInJumpState", bInJump);
						const auto  here = ac->GetPosition();
						auto*       nav = ac->GetParentCell();
						logger::info("stuck: {} {:08X} still {:.1f} s, {:.0f} away | ai {} combat {} target {} | package {:08X} type {} | alpha-faded {} hidden3D {} | anim-driven {} jump {} | sit {} | speed {:.0f} | z {:.0f} (you {:.0f}) cell {}",
							gen::kEnemies[s.enemy].id, ac->GetFormID(), s.still, dist, ac->IsAIEnabled(), ac->IsInCombat(),
							tgt ? (tgt.get() == a_player ? std::string("you") : fmt::format("{:08X}", tgt->GetFormID())) : std::string("none"),
							pkg ? pkg->GetFormID() : 0u, pkg ? static_cast<int>(pkg->packData.packType.get()) : -1,
							ac->Get3D() ? false : true, ac->Get3D() && ac->Get3D()->GetFlags().any(RE::NiAVObject::Flag::kHidden),
							animDriven, bInJump, static_cast<int>(ac->AsActorState()->GetSitSleepState()), ac->AsActorValueOwner()->GetActorValue(RE::ActorValue::kSpeedMult),
							here.z, a_player->GetPositionZ(), nav ? nav->GetFormEditorID() : "");
					}
					if (s.bornSet && !queued && s.born.GetDistance(a->GetPosition()) < 160.0f && !BadSpot(s.born) && g_badSpots.size() < 200) {
						g_badSpots.push_back(s.born);
						logger::info("night: nothing walks away from ({:.0f},{:.0f},{:.0f}) - not used again", s.born.x, s.born.y, s.born.z);
					}
					relocGap = 2.5f, s.stuck = 0, s.stall = 0, s.still = 0, s.idleNear = 0, s.lastDist = -1;  // (no more than one set down every 2.5 s)
					// (Dec 20, the test at Riverwood: the wave's last one, caught between its two cells, was set down near you and stuck again
					// over and over for minutes - the 2-minute watchdog leaves one near you alone, so the wave never ended) set down three
					// times already and stuck again: it crumbles, and the wave goes on without it
					if (++s.reburied > 3 && !boss) {
						logger::info("night: {} stuck again after {} set-downs - it crumbles", gen::kEnemies[s.enemy].id, s.reburied - 1);
						Vanish(a.get());
						continue;
					}
					Resurface(a.get(), a_player);
					s.lastPos = a->GetPosition();
					logger::info("night: {} {} ({:.0f} away) - risen again near you", gen::kEnemies[s.enemy].id, wedged ? "wedged in stone beside you" : pinned ? "caught on something" : "not getting closer", dist);
					continue;
				}
				if (g_lostYou.load()) {   // (Dec 22, Nightfall: they lose you - no target, looking about, until you strike or it runs out)
					if (auto lt = a->GetActorRuntimeData().currentCombatTarget.get(); a->IsInCombat() && (!lt || lt.get() == a_player)) EndCombat(a);
					s.stall = 0, s.still = 0, s.stuck = 0, s.idleNear = 0, s.lastDist = -1;
					continue;
				}
				// Not closing in while still out of reach: it lost track of the player, so re-target from scratch.
				const bool closing = s.lastDist < 0 || dist < s.lastDist - 30.0f || dist < 350.0f || (gen::kEnemies[s.enemy].kind == 2 && dist < 2600.0f);  // casters hold their range
				s.lastDist = dist;
				s.stall = closing ? 0 : s.stall + kStep;
				auto target = a->GetActorRuntimeData().currentCombatTarget.get();
				if (a->IsInCombat() && target.get() == a_player && s.stall < gen::kChaseStallSeconds) {
					s.inCombat = true;
					// (Noah: "the enemies aren't attacking my summons") a summon of yours at its throat: it turns on the summon
					if (auto sm = NearestSummon(a.get(), a_player, 260.0f)) {
						SafeCombat(a, sm);
					}
					continue;
				}
				// fighting one of your summons close by: it keeps at it
				if (a->IsInCombat() && target && !target->IsDead() && target.get() != a_player && Director::PlayerSide(target.get(), a_player) &&
					target->GetPosition().GetDistance(a->GetPosition()) < 900.0f) {
					s.inCombat = true;
					continue;
				}
				if (a->IsInCombat()) {
					EndCombat(a);  // fighting an NPC or searching: back to the player
				}
				s.stall = 0;
				SafeCombat(a, a_player);
				a->EvaluatePackage(true, false);
			}
			// NPCs that picked a fight with our undead drop it.
			if (gen::kIgnoreNpcs) {
				for (auto& h : RE::ProcessLists::GetSingleton()->highActorHandles) {
					auto npc = h.get();
					if (!npc || npc.get() == a_player || IsOurs(npc.get()) || !npc->IsInCombat() || Director::PlayerSide(npc.get(), a_player)) {  // (your summons and allies keep their fights)
						continue;
					}
					auto tgt = npc->GetActorRuntimeData().currentCombatTarget.get();
					if (tgt && IsOurs(tgt.get())) {
						EndCombat(npc);
					}
				}
			}
		}
	}

	namespace Director
	{
		void LoseYou(bool a_on)
		{
			if (g_lostYou.exchange(a_on) == a_on || !a_on) return;
			for (auto& s : g_alive) if (auto a = s.handle.get(); a && !a->IsDead() && !IsBoss(a.get())) EndCombat(a);
		}
		void PurgeLater(RE::Actor* a_a)
		{
			if (!a_a) return;
			EndCombat(a_a);
			a_a->Disable();
			PurgeQueue(a_a);
		}
		// A vanilla spell (sheet: spells) flung from the player at a target: the visible half of a perk.
		void CastFx(int a_spell, RE::Actor* a_target)
		{
			auto* player = RE::PlayerCharacter::GetSingleton();
			auto* m = Forms::Spell(a_spell);
			if (!player || !m || !a_target) {
				return;
			}
			// (Noah: "spamming the ice storm got really laggy - 3 FPS - and my other spells stopped working") the effect
			// spells the night casts for show (ice spikes, bolts) are held to eight a second: dozens at once choked the
			// game's magic and its frame rate
			static auto win = std::chrono::steady_clock::now();
			static int  inWin = 0;
			const auto  now = std::chrono::steady_clock::now();
			if (now - win > std::chrono::seconds(1)) win = now, inWin = 0;
			if (++inWin > 8) return;
			if (auto* caster = player->GetMagicCaster(RE::MagicSystem::CastingSource::kInstant)) {
				caster->CastSpellImmediate(m, false, a_target, 1.0f, false, 0.0f, player);
			}
		}

		void Web(const RE::NiPoint3& a_at, float a_radius, float a_seconds, float a_amount, bool a_frostFx)
		{
			int fx = 0;
			for (auto& s : g_alive) {
				if (auto a = s.handle.get(); a && !a->IsDead() && a->GetPosition().GetDistance(a_at) <= a_radius && s.webbed <= 0) {
					a->AsActorValueOwner()->ModActorValue(RE::ACTOR_VALUE_MODIFIER::kTemporary, RE::ActorValue::kSpeedMult, -a_amount);
					s.webbed = a_seconds;
					s.webAmount = a_amount;
					if (a_frostFx && fx++ < 8) {
						CastFx(gen::kSpell_icespike, a.get());  // Frostbite: ice spikes pin them
					}
				}
			}
		}

		void Shock(const RE::NiPoint3& a_at, float a_radius, float a_bo3Damage)
		{
			auto* player = RE::PlayerCharacter::GetSingleton();
			int   fx = 0;
			for (auto& s : g_alive) {
				auto a = s.handle.get();
				if (!a || a->IsDead() || a->GetPosition().GetDistance(a_at) > a_radius) {
					continue;
				}
				if (fx++ < 8) {
					CastFx(gen::kSpell_lightningbolt, a.get());  // Stormcrown: a bolt to each of them
				}
				auto* av = a->AsActorValueOwner();
				const float dmg = a_bo3Damage / R.hpScale;
				av->DamageActorValue(RE::ActorValue::kHealth, dmg);
				if (av->GetActorValue(RE::ActorValue::kHealth) <= 0) {
					a->KillImpl(player, dmg, true, false);
				}
			}
		}

		// (Noah: "make the ending of the night when killing the last enemy a smoother transition instead of it being so sudden"
		// - the sunrise time-lapse) the last of the night falls in slow time; a breath; then the hours run on over eight
		// seconds, slow to start and slow to settle, the sky lightening and the sun coming up over the hills; the fallen
		// crumble into light one by one as it comes, and the night's banner shows as the sun breaks
		struct Sunrise
		{
			bool        on = false;
			float       wait = 0, t = 0, hours = 0, done = 0;
			std::string banner;
			std::vector<std::pair<RE::ActorHandle, float>> crumble;   // (each fallen one, and when it goes)
			std::chrono::steady_clock::time_point last{};
		};
		Sunrise g_sunrise;
		constexpr float kSunriseBreath = 2.0f, kSunriseSeconds = 8.0f, kSunriseAfterDawn = 0.75f;
		// (Noah: "it needs to be a blood moon") while the Curse holds Skyrim its moons are blood red - Masser deep red,
		// Secunda a paler rose - their sky shader's colour held there every frame; white again once the curse is broken
		void TickBloodMoon()  // (Director::TintMoons, from the moons' own update)
		{
			auto* sky = RE::Sky::GetSingleton();
			if (!sky) return;
			const bool want = !Echo::CurseBroken() || Echo::EndlessNight();
			static bool was = false;
			if (!want && !was) return;
			for (auto* m : { sky->masser, sky->secunda }) {
				if (!m || !m->moonMesh) continue;
				auto* p = netimmerse_cast<RE::BSSkyShaderProperty*>(m->moonMesh->GetGeometryRuntimeData().shaderProperty.get());
				if (!p) continue;
				const bool big = m == sky->masser;
				p->kBlendColor.red = 1.0f;
				p->kBlendColor.green = want ? (big ? 0.16f : 0.30f) : 1.0f;
				p->kBlendColor.blue = want ? (big ? 0.10f : 0.24f) : 1.0f;
			}
			if (want && !was) logger::info("sky: the moons run red under the Curse");
			was = want;
		}
		void TickSunrise()
		{
			auto& r = g_sunrise;
			if (!r.on) return;
			const auto now = std::chrono::steady_clock::now();
			const float dt = std::clamp(std::chrono::duration<float>(now - r.last).count(), 0.0f, 0.1f);   // (real seconds: the slow beat doesn't stretch it)
			r.last = now;
			if (r.wait > 0) { r.wait -= dt; return; }
			r.t += dt;
			const float f = std::min(1.0f, r.t / kSunriseSeconds), e = f * f * (3.0f - 2.0f * f);
			if (const float want = r.hours * e; want > r.done) ShiftClock(want - r.done), r.done = want;
			for (auto& [h, at] : r.crumble) {
				if (at < 0 || r.t < at) continue;
				at = -1.0f;
				if (auto a = h.get(); a && !a->IsDisabled()) {
					Gun::ElemBurst(4, a->GetPosition() + RE::NiPoint3{ 0, 0, 40.0f }, 0.55f, 0.0f, 0.7f);   // (into light)
					std::erase_if(g_corpses, [&](const RE::ActorHandle& c) { return c == h; });
					Vanish(a.get());
				}
			}
			if (f >= 1.0f) {
				r.on = false, g_sunriseOn = false;
				r.crumble.clear();
				Hud::Banner(r.banner.c_str(), 5.0f);
				logger::info("night: the sunrise time-lapse is done ({:.1f} hours): {}", r.hours, r.banner);
			}
		}
		void Reset()
		{
			g_sunrise = {}, g_sunriseOn = false;   // (a load mid-sunrise: the clock it ran on is gone)
			Story::Reset();
			Eggs::Reset();
			Ground::Reset();   // (a save loaded: its trees and plants looked at again)
			Audio::BossMusic(false);
			g_phase = Phase::Day;
			EndRisers();
			g_alive.clear();
			g_corpses.clear();
			g_ours.clear();
			g_toSpawn = 0;
			g_boss = {};
			g_champ = {};
			g_elites.clear();
			g_volatiles.clear(), g_noise = 0, g_volatileWait = 30.0f;
			g_summoned.clear();
			g_slowLeft = 0;
			g_pause = 0;
			// (the audit: a hazard pending at the load erupted at the old spot on the first night's tick)
			g_hazards.clear(), g_purge.clear(), g_bossNight = false, g_fading.clear(), g_settle.clear(), g_fx.clear(), g_roused.clear();
			g_spawnMarks.clear(), g_spotBaseSet = false, g_squad = {};
			EndEvent();
			Undead::Reset();
			Curse::Reset();
			Limbs::Reset();
			Brew::Reset();
			Echo::Reset();
			std::scoped_lock l(Hud::Lock());
			Hud::Edit().bossName.clear();
		}

		void LogState()
		{
			logger::info("dev: director phase={} current={} toSpawn={} alive={} corpses={} special={} night={}", static_cast<int>(g_phase), g_current, g_toSpawn,
				g_alive.size(), g_corpses.size(), g_special, IsNight());
			for (auto& s : g_alive) {
				if (auto a = s.handle.get()) {
					const auto p = a->GetPosition();
					logger::info("dev:   {} {:08X} hp={:.0f} combat={} pos=({:.0f},{:.0f},{:.0f})", gen::kEnemies[s.enemy].id, a->GetFormID(),
						a->AsActorValueOwner()->GetActorValue(RE::ActorValue::kHealth), a->IsInCombat(), p.x, p.y, p.z);
				}
			}
		}

		float RoundHealth() { return HealthFor(std::max(1, g_current)); }
		float HealthOnNight(int a_night) { return HealthFor(std::max(1, a_night)); }
		// (Noah, 2026-11-08, the essence economy: "in later rounds when there's hundreds of enemies I think inflation will cause
		// unintended effects") the night's dead for one player (waves of 20, +10 a wave, +5 a night; capped as WaveSize is)
		static int SoloNightKills(int a_night)
		{
			const int n = std::max(1, a_night), w = WavesFor(n);
			int k = 0;
			for (int i = 0; i < w; ++i) k += std::min(kNightCapPerPlayer, 20 + 5 * (n - 1) + 10 * i);
			return k;
		}
		// a kill's essence after night 10 tapers as the nights' dead multiply: 86 until night 10, then 86 x the square root of
		// (night 10's dead / tonight's dead) - 51 at night 20, 36 at 50, 27 at 100 - never below 20
		float KillEssenceScale()
		{
			const int n = Save::Get(gen::kAV_round);
			if (n <= 10) return 1.0f;
			const float v = 86.0f * std::sqrt(static_cast<float>(SoloNightKills(10)) / static_cast<float>(SoloNightKills(n)));
			return std::max(20.0f, v) / 86.0f;
		}
		// the repeat buys (the altar's rolls, the Tablet) cost 3% more a night after night 10
		float PriceScale()
		{
			const int n = Save::Get(gen::kAV_round);
			return n <= 10 ? 1.0f : 1.0f + 0.03f * static_cast<float>(n - 10);
		}
		bool  IsElite(RE::Actor* a_actor) { return a_actor && g_elites.contains(a_actor->GetFormID()); }
		bool BossPos(RE::NiPoint3& a_at)
		{
			auto b = g_boss.handle.get();
			if (!b || b->IsDead()) {
				return false;
			}
			a_at = b->GetPosition() + RE::NiPoint3{ 0, 0, 260.0f };
			return true;
		}
		bool PriestHold() { return g_priestHold; }
		// (Noah, Dec 16: the trial pool's Blood Moon) the sky over the city turned blood red for the trial's length, as the Blood Fog's;
		// back to the night's own after (an event night's own weather kept)
		// (Dec 17, his pick "Add the red moon": a big red moon low over the city with the red sky - tools/trialpieces.py build_moon,
		// its face always to you; kept at the same bearing and height from wherever you stand, far off, as the sky's own moon is)
		RE::ObjectRefHandle g_bloodMoon;
		bool                g_bloodMoonOn = false;
		void TickRedMoon()
		{
			if (!g_bloodMoonOn) return;
			auto* pl = RE::PlayerCharacter::GetSingleton();
			if (!pl) return;
			const RE::NiPoint3 eye = pl->GetPosition() + RE::NiPoint3{ 0, 0, 120.0f };
			const float az = 0.785f, el = 0.24f, dist = 30000.0f;
			const RE::NiPoint3 at = eye + RE::NiPoint3{ std::cos(az) * std::cos(el), std::sin(az) * std::cos(el), std::sin(el) } * dist;
			if (!g_bloodMoon.get()) g_bloodMoon = Gun::PlaceModel("CurseOfAlduin\\fx\\blood_moon.nif", at);
			Gun::PoseModel(g_bloodMoon, at, RE::NiPoint3{}, 1.0f);
		}
		void TrialBloodSky(bool a_on)
		{
			g_bloodMoonOn = a_on;
			if (!a_on) Gun::RemoveModel(g_bloodMoon);
			static bool on = false;
			auto* sky = RE::Sky::GetSingleton();
			if (!sky || a_on == on) return;
			on = a_on;
			const auto& ev = gen::kEvents[gen::kEvent_bloodfog];
			if (a_on) {
				if (auto* w = RE::TESDataHandler::GetSingleton()->LookupForm<RE::TESWeather>(ev.weatherId, ev.weatherPlugin)) {
					TintSky(w, SkyLook::kBlood);
					sky->SetWeather(w, true, false);
				}
				logger::info("sky: the Blood Moon trial's red sky");
			} else if (g_event < 0) {
				UntintSky();
				sky->ReleaseWeatherOverride();
				sky->ResetWeather();
			}
		}
		bool ChampionActive(int a_town) { return g_champ.town == a_town && (g_champ.handle.get() || g_champ.slainTonight); }
		bool IsEchoOfAlduin(RE::Actor* a_actor) { auto c = g_champ.handle.get(); return a_actor && c && c.get() == a_actor && g_champ.name.find("Echo of Alduin") != std::string::npos; }
		bool ChampionAlive()
		{
			auto c = g_champ.handle.get();
			return c && !c->IsDead() && !c->IsDisabled();
		}
		RE::Actor* Champion() { return g_champ.handle.get().get(); }
		bool ChampionPos(RE::NiPoint3& a_at)
		{
			auto c = g_champ.handle.get();
			if (!c || c->IsDead()) {
				return false;
			}
			a_at = c->GetPosition() + RE::NiPoint3{ 0, 0, 170.0f };
			return true;
		}
		bool RaiseChampion(int a_town, std::string_view a_row, std::string_view a_name, float a_healthMult, const RE::NiPoint3& a_at)
		{
			auto* p = RE::PlayerCharacter::GetSingleton();
			if (!p || g_phase != Phase::Fighting || Coop::Client() || ChampionAlive()) {
				return false;
			}
			int row = -1;
			for (int i = 0; i < static_cast<int>(gen::kEnemies.size()); ++i) {
				if (gen::kEnemies[i].id == a_row) {
					row = i;
				}
			}
			SummonScope summon;  // (a champion steps out of a portal)
			if (row < 0 || !SpawnOne(p, row, &a_at)) {
				return false;
			}
			auto c = g_alive.back().handle.get();
			if (!c) {
				return false;
			}
			if (g_alive.back().mute) {  // (a champion keeps its Thu'um)
				g_alive.back().mute = false;
				if (auto* pr = c->GetActorRuntimeData().currentProcess; pr && pr->high) pr->high->voiceRecoveryTime = 0.0f;
			}
			auto*       av = c->AsActorValueOwner();
			const float want = std::max(HealthFor(g_current) * a_healthMult, 6000.0f / R.hpScale) * Settings::UndeadHealthMult();
			av->ModActorValue(RE::ACTOR_VALUE_MODIFIER::kPermanent, RE::ActorValue::kHealth, want - av->GetPermanentActorValue(RE::ActorValue::kHealth));
			c->SetScale(1.35f);
			// (Noah: "the Dragon Priest wasn't able to deal any damage to me ... then it started fleeing") a champion caster fights
			// at full strength - the night's casters are held to a novice's skill, he is not - and stands his ground
			if (gen::kEnemies[row].kind == 2) {
				for (auto skill : { RE::ActorValue::kDestruction, RE::ActorValue::kConjuration, RE::ActorValue::kAlteration }) av->SetActorValue(skill, 100.0f);
				av->ModActorValue(RE::ACTOR_VALUE_MODIFIER::kPermanent, RE::ActorValue::kMagicka, 2000.0f);
				av->SetActorValue(RE::ActorValue::kMagickaRate, 25.0f);
			}
			av->SetActorValue(RE::ActorValue::kConfidence, 4.0f);
			av->SetActorValue(RE::ActorValue::kAggression, 2.0f);
			g_champ = { c->GetHandle(), a_town, std::string(a_name), want, false };
			Forms::Play(gen::Sound::champ_arrive);
			Forms::PlayAt(gen::Sound::champ_enrage, c.get());
			Hud::Banner(std::string(a_name) + " walks the night!", 5.0f);
			logger::info("champion: {} risen in {} ({:.0f} health)", a_name, a_town >= 0 ? gen::kTowns[a_town] : std::string_view("the wilds"), want);
			return true;
		}
		void EndNight() { SkipToDawn("THE CITY IS FREE - DAWN BREAKS"); }
		void SkipToDawn(const char* a_banner, bool a_lapse)
		{
			auto* cal = RE::Calendar::GetSingleton();
			if (!cal || Coop::Client()) {
				return;
			}
			if (a_lapse) {
				if (g_sunrise.on || !IsNight()) return;
				const float h = cal->GetHour();
				auto& r = g_sunrise;
				r = {};
				r.on = true, r.wait = kSunriseBreath, r.last = std::chrono::steady_clock::now();
				g_sunriseOn = true;
				r.hours = std::fmod(DawnHour() - h + 24.0f, 24.0f) + kSunriseAfterDawn;
				r.banner = a_banner ? a_banner : "";
				std::uniform_real_distribution<float> when(0.4f, kSunriseSeconds * 0.8f);
				for (auto& c : g_corpses) r.crumble.push_back({ c, when(g_rng) });
				logger::info("night: ended - the sunrise time-lapse begins ({:.1f} hours over {:.0f} s)", r.hours, kSunriseSeconds);
				return;
			}
			if (g_sunrise.on) g_sunrise.on = false, g_sunriseOn = false, g_sunrise.crumble.clear();   // (skipped outright: no time-lapse after it)
			if (!IsNight()) {
				return;
			}
			// the clock jumps to first light; the night's round counts as survived (Dawn, from the Director's tick)
			const float h = cal->GetHour();
			const float hours = std::fmod(DawnHour() - h + 24.0f, 24.0f) + 0.05f;
			if (cal->gameHour && cal->gameDaysPassed) {
				float nh = cal->gameHour->value + hours;
				if (nh >= 24.0f) {
					nh -= 24.0f;
					if (cal->gameDay) {
						cal->gameDay->value += 1.0f;
					}
				}
				cal->gameHour->value = nh;
				cal->gameDaysPassed->value += hours / 24.0f;
				Hud::Banner(a_banner, 5.0f);
				logger::info("night: ended early ({:.1f} hours skipped): {}", hours, a_banner);
			}
		}
		void  Hazard(const RE::NiPoint3& a_at, float a_delay, float a_radius, float a_share, std::string_view a_look, bool a_stagger)
		{
			g_hazards.push_back({ a_at, a_delay, a_radius, a_share, a_look, a_stagger });
		}
		void HurtPlayer(float a_share, bool a_stagger)
		{
			auto* p = RE::PlayerCharacter::GetSingleton();
			if (!p || p->IsDead() || RE::PlayerCharacter::IsGodMode()) {
				return;
			}
			auto* pav = p->AsActorValueOwner();
			Perks::DamagePlayer(pav->GetPermanentActorValue(RE::ActorValue::kHealth) * a_share * Settings::UndeadDamageMult());
			if (a_stagger) {
				p->SetGraphVariableFloat("staggerMagnitude", 0.35f);
				p->NotifyAnimationGraph("staggerStart");
			}
			std::scoped_lock l(Hud::Lock());
			Hud::Edit().hurtTime = 0.9f;
		}
		void DevCalm(bool a_on)
		{
			g_devCalm = a_on;
			int n = 0;
			if (a_on) {
				for (const auto& s : g_alive) if (auto a = s.handle.get(); a && !a->IsDisabled()) Vanish(a.get()), ++n;
				if (auto a = g_boss.handle.get(); a && !a->IsDisabled()) Vanish(a.get()), ++n;
				if (auto a = g_champ.handle.get(); a && !a->IsDisabled()) Vanish(a.get()), ++n;
			}
			logger::info("dev: calm {} ({} put away)", a_on ? "on - no undead rise" : "off", n);
		}
		void DevSpawn(std::string_view a_row, int a_count)
		{
			auto* p = RE::PlayerCharacter::GetSingleton();
			for (std::size_t i = 0; p && i < gen::kEnemies.size(); ++i) {
				if (gen::kEnemies[i].id == a_row) {
					for (int k = 0; k < a_count; ++k) {
						const float a = p->GetAngleZ() + (k - a_count / 2) * 0.35f;
						const RE::NiPoint3 at = p->GetPosition() + RE::NiPoint3{ std::sin(a) * 450.0f, std::cos(a) * 450.0f, 30.0f };
						SpawnOne(p, static_cast<int>(i), &at);
						// (Dec 6, filming the Spells & Abilities clips by day: one raised by hand isn't crumbled by the sun)
						for (auto& [id, row] : g_ours) {
							if (auto* z = RE::TESForm::LookupByID<RE::Actor>(id); z && row == i && z->GetPosition().GetDistance(at) < 600.0f) g_devShown.insert(id);
						}
					}
					logger::info("dev: spawned {} x{}", a_row, a_count);
					return;
				}
			}
			logger::warn("dev: no enemy row '{}'", a_row);
		}
		// (dev: handful <n> [dist]) n of the common dead raised together before you, by one portal
		void DevHandful(int a_n, float a_dist)
		{
			auto* p = RE::PlayerCharacter::GetSingleton();
			if (!p) return;
			const float z = p->GetAngleZ();
			const RE::NiPoint3 at = p->GetPosition() + RE::NiPoint3{ std::sin(z) * a_dist, std::cos(z) * a_dist, 0 };
			g_raisingSquad = ++g_squadIds;
			int up = 0;
			for (int i = 0; i < std::clamp(a_n, 1, kGateMost); ++i) {
				const RE::NiPoint3 q = at + RE::NiPoint3{ 70.0f * static_cast<float>(i % 3), 70.0f * static_cast<float>(i / 3), 0 };
				if (const auto row = PickEnemy(); row && SpawnOne(p, static_cast<int>(*row), &q)) g_alive.back().extra = true, ++up;
			}
			g_raisingSquad = 0;
			logger::info("dev: a handful of {} raised", up);
		}
		void DevSpawnAt(std::string_view a_row, const RE::NiPoint3& a_at, float a_yawDeg)
		{
			auto* p = RE::PlayerCharacter::GetSingleton();
			for (std::size_t i = 0; p && i < gen::kEnemies.size(); ++i) {
				if (gen::kEnemies[i].id == a_row) {
					SpawnOne(p, static_cast<int>(i), &a_at);
					for (auto& [id, row] : g_ours) {  // the newest one: face it the way asked
						auto* a = RE::TESForm::LookupByID<RE::Actor>(id);
						if (a && row == i && a->GetPosition().GetDistance(a_at) < 120.0f) {
							a->SetAngle({ 0.0f, 0.0f, a_yawDeg * 0.0174533f });
						}
					}
					logger::info("dev: spawned {} at {:.0f},{:.0f},{:.0f}", a_row, a_at.x, a_at.y, a_at.z);
					return;
				}
			}
			logger::warn("dev: no enemy row '{}'", a_row);
		}
		// (Noah, Dec 5: "the enemy lineup ... a model preview of the enemy and list what it does and what its attacks do, their full stats")
		// foeshow <row>: one of that row raised 3.5 m before you, frozen in place to be looked at, and everything about it logged
		// ("foe:" lines): its race and health as the night sets it, its speed, its weapons, its spells and shouts, and every attack its
		// race (or itself) has - power, bash, the knock-down they carry
		void DevFoeShow(std::string_view a_row)
		{
			auto* p = RE::PlayerCharacter::GetSingleton();
			if (!p) return;
			const float yaw = p->GetAngleZ();
			const RE::NiPoint3 at = p->GetPosition() + RE::NiPoint3{ std::sin(yaw) * 350.0f, std::cos(yaw) * 350.0f, 0.0f };
			const bool calm = std::exchange(g_devCalm, false);
			g_devShowing = true;
			DevSpawnAt(a_row, at, yaw * 57.2958f + 180.0f);
			g_devShowing = false;
			g_devCalm = calm;
			RE::Actor* a = nullptr;
			for (auto& [id, row] : g_ours) {
				auto* x = RE::TESForm::LookupByID<RE::Actor>(id);
				if (x && gen::kEnemies[row].id == a_row && x->GetPosition().GetDistance(at) < 400.0f) a = x;
			}
			if (!a) { logger::info("foe: {} - none raised", a_row); return; }
			// (Dec 5: by day the one raised crumbled, and it came down a red beam a few metres off) it stands where asked, at once,
			// and stays by day
			g_devShown.insert(a->GetFormID());
			std::erase_if(g_risers, [&](const Riser& r) { return r.h.get().get() == a; });
			ShowRiser(a, true);
			a->SetPosition(at, true);
			logger::info("foe: {} ref {:08X} at ({:.0f},{:.0f},{:.0f})", a_row, a->GetFormID(), at.x, at.y, at.z);
			std::size_t ri = 0;
			for (std::size_t i = 0; i < gen::kEnemies.size(); ++i) if (gen::kEnemies[i].id == a_row) ri = i;
			Tasks::Later(1.5f, [h = a->GetHandle(), ri] {
				auto x = h.get();
				if (!x) return;
				x->EnableAI(false);   // (held still to be looked at)
				const auto& row = gen::kEnemies[ri];
				auto* npc = x->GetActorBase();
				auto* race = x->GetRace();
				auto* av = x->AsActorValueOwner();
				auto name = [](RE::TESForm* f) { return f && f->GetName() && *f->GetName() ? std::string(f->GetName()) : std::string("-"); };
				logger::info("foe: {} '{}' | race {} | base {} [{:08X}] from {} | health {:.0f} (night {}), speed {:.0f}, scale {:.2f}, damage x{:.2f} | sheet: from night {}, weight {}, health x{:.2f}, speed x{:.2f}{}",
					row.id, row.label, name(race), name(npc), npc ? npc->GetFormID() : 0, npc && npc->GetFile(0) ? npc->GetFile(0)->GetFilename() : "?",
					av->GetActorValue(RE::ActorValue::kHealth), g_current, av->GetActorValue(RE::ActorValue::kSpeedMult), x->GetScale(), av->GetActorValue(RE::ActorValue::kAttackDamageMult),
					row.minRound, row.weight, row.healthMult, row.speedMult, row.specialRound ? ", hound nights" : "");
				for (bool left : { false, true }) {
					auto* o = x->GetEquippedObject(left);
					if (auto* w = o ? o->As<RE::TESObjectWEAP>() : nullptr) {
						logger::info("foe: {} {} hand: {} - damage {}, reach {:.2f}, speed {:.2f}, {}{}", row.id, left ? "left" : "right", name(w), w->attackDamage, w->weaponData.reach, w->weaponData.speed,
							static_cast<int>(w->GetWeaponType()), w->formEnchanting ? " enchanted " + name(w->formEnchanting) : "");
					} else if (o) {
						logger::info("foe: {} {} hand: {} ({})", row.id, left ? "left" : "right", name(o), RE::FormTypeToString(o->GetFormType()));
					}
				}
				auto spells = [&](RE::SpellItem* sp, const char* how) {
					if (!sp) return;
					std::string fx;
					for (auto* e : sp->effects) if (e && e->baseEffect) fx += fmt::format("{} (archetype {}, magnitude {:.0f}), ", name(e->baseEffect), static_cast<int>(e->baseEffect->GetArchetype()), e->effectItem.magnitude);
					logger::info("foe: {} {}: {} [{:08X}] - {}", row.id, how, name(sp), sp->GetFormID(), fx);
				};
				for (auto* sp : x->GetActorRuntimeData().addedSpells) spells(sp, "spell");
				if (npc && npc->actorEffects) {
					for (std::uint32_t i = 0; i < npc->actorEffects->numSpells; ++i) spells(npc->actorEffects->spells[i], "its spell");
					for (std::uint32_t i = 0; i < npc->actorEffects->numShouts; ++i) if (auto* sh = npc->actorEffects->shouts[i]) logger::info("foe: {} shout: {}", row.id, name(sh));
				}
				if (race && race->actorEffects) for (std::uint32_t i = 0; i < race->actorEffects->numSpells; ++i) spells(race->actorEffects->spells[i], "race spell");
				auto attacks = [&](RE::BGSAttackDataMap* m, const char* whose) {
					if (!m) return;
					for (auto& [ev, ad] : m->attackDataMap) {
						if (!ad) continue;
						const auto& d = ad->data;
						logger::info("foe: {} attack ({}) {} - damage x{:.2f}, chance {:.2f}{}{}{}{}, knock-down {:.2f}, stagger {:.2f}{}", row.id, whose, ev.c_str(), d.damageMult, d.attackChance,
							d.flags.any(RE::AttackData::AttackFlag::kPowerAttack) ? ", POWER" : "", d.flags.any(RE::AttackData::AttackFlag::kBashAttack) ? ", bash" : "",
							d.flags.any(RE::AttackData::AttackFlag::kChargeAttack) ? ", charge" : "", d.flags.any(RE::AttackData::AttackFlag::kRotatingAttack) ? ", rotating" : "",
							d.knockDown, d.staggerOffset, d.attackSpell ? " spell " + name(d.attackSpell) : "");
					}
				};
				if (race) attacks(race->attackDataMap.get(), "race");
				if (npc) attacks(npc->attackDataMap.get(), "its own");
			});
		}
		void DevShowUndead(bool a_show)
		{
			int n = 0;
			for (auto& [id, row] : g_ours) {
				auto* a = RE::TESForm::LookupByID<RE::Actor>(id);
				if (auto* root = a ? a->Get3D() : nullptr) {
					root->GetFlags().set(RE::NiAVObject::Flag::kHidden);
					if (a_show) {
						root->GetFlags().reset(RE::NiAVObject::Flag::kHidden);
					}
					++n;
				}
			}
			logger::info("dev: undead {} ({})", a_show ? "shown" : "hidden", n);
		}
		void RaiseAt(const RE::NiPoint3& a_at)
		{
			auto* p = RE::PlayerCharacter::GetSingleton();
			if (p && g_phase == Phase::Fighting && !Coop::Client() && static_cast<int>(g_alive.size()) < R.maxAlive + 6) {
				// (Noah: "the Grave Witch summoned itself instead of more of the normal enemy") the sheet's first row is not
				// always the Risen Dead: the row is found by its name
				int row = 0;
				for (std::size_t i = 0; i < gen::kEnemies.size(); ++i) {
					if (gen::kEnemies[i].id == "zombie") row = static_cast<int>(i);
				}
				SpawnOne(p, row, &a_at);
			}
		}
		// a trial's wave (src/Curse.cpp): one of tonight's dead at a point (or a Thane of the Mound / Bone Jotunn when elite),
		// beyond the night's usual crowd
		RE::ActorHandle RaiseTrial(const RE::NiPoint3& a_at, bool a_elite, RE::FormID a_base, bool a_quiet)
		{
			auto* p = RE::PlayerCharacter::GetSingleton();
			if (!p || g_phase != Phase::Fighting || Coop::Client() || static_cast<int>(g_alive.size()) >= R.maxAlive + 24) {
				return {};
			}
			std::optional<std::size_t> row;
			if (a_elite) {
				// (the audit: "bonebrute" is no row - a third of the elites never rose) the sheet's four brutes
				static constexpr std::string_view kElite[] = { "reaper", "brute", "frost_brute", "wrath_brute" };
				const std::string_view pick = kElite[std::uniform_int_distribution<int>(0, 3)(g_rng)];
				for (std::size_t i = 0; i < gen::kEnemies.size(); ++i) {
					if (gen::kEnemies[i].id == pick) {
						row = i;
					}
				}
			} else {
				row = PickEnemy();
			}
			std::optional<SummonScope> summon;
			if (a_elite) summon.emplace();  // (a trial's elite steps out of a portal)
			// (Dec 23: his "a handful of zombies that walk out" - a quest's or a trial's dead too, not only the waves') those raised within a
			// breath of each other, near one another, are a handful and share a portal
			static auto last = std::chrono::steady_clock::now() - std::chrono::seconds(9);
			static int  hand = 0, count = 0;
			static RE::NiPoint3 first, asked;
			const auto now = std::chrono::steady_clock::now();
			RE::NiPoint3 at = a_at;
			const auto  away = std::hypot(a_at.x - p->GetPositionX(), a_at.y - p->GetPositionY());
			if (!a_elite && !a_quiet) {
				if (hand == 0 || count >= kGateMost || now - last > std::chrono::milliseconds(800) || asked.GetDistance(a_at) > 1500.0f) {
					hand = ++g_squadIds, count = 0, asked = first = a_at;
					// (Dec 23: these were raised in a ring round the altar, so round you) from the one side, ten metres off, as the night's own are
					if (!a_base && away < 2500.0f) first = SpawnSpot(p), first.z -= R.spawnHeightOffset;
				}
				if (!a_base) at = count == 0 ? first : BesideSpot(p, first).value_or(first);
				last = now, ++count;
				g_raisingSquad = hand;
			}
			if (a_elite && !a_base && !a_quiet && away < kPortalNear) at = SpawnSpot(p);
			g_spotBaseSet = false;
			g_spawnBase = a_base;
			const bool ok = row && SpawnOne(p, static_cast<int>(*row), &at);
			g_spawnBase = 0, g_raisingSquad = 0;
			if (!ok) {
				return {};
			}
			g_alive.back().extra = true;  // (beyond the night's waves: never counted in them, never holding one up)
			if (a_quiet) g_quietArrive.insert(g_alive.back().fid);
			auto a = g_alive.back().handle.get();
			return a ? a->GetHandle() : RE::ActorHandle{};
		}
		bool  IsBoss(RE::Actor* a_actor) { auto b = g_boss.handle.get(); return a_actor && b && b.get() == a_actor; }
		// (the audit) the boss, the champion of the moment (a Dragon Priest, a mini-boss, an Act III dragon, the Echo) or any
		// dragon: never taken by a Nuke, a sanctuary's crumbling or the chase's replacing
		bool  IsGreat(RE::Actor* a_actor)
		{
			if (!a_actor) return false;
			if (IsBoss(a_actor) || a_actor->HasKeywordString("ActorTypeDragon")) return true;
			auto c = g_champ.handle.get();
			return c && c.get() == a_actor;
		}
		// ---- (Noah, 2026-11-23: "remove the dance of death shout ... something funny that actually works" - "Tiny Terrors") the
		// shout Solitude's bards teach: every one of the night's dead within 60 m (4,200 units) shrinks to knee height for 20 s
		// and hits like a toddler (a sixth of its blow: Perks::OnZombieHit). Once a wave; then each grows back to its own size.
		// (It keeps the Dance Of Death's records - the shout, its words and spells - renamed: gen_esp.py)
		int g_tinyWave = -1;
		struct Tiny { RE::ActorHandle h; float t; float scale; };
		std::vector<Tiny> g_tiny;
		constexpr float   kTinyScale = 0.35f, kTinySecs = 20.0f, kTinyHit = 1.0f / 6.0f;
		bool TinyTerrors(RE::FormID a_spell)
		{
			auto* dh = RE::TESDataHandler::GetSingleton();
			bool ours = false;
			for (auto id : gen::kDanceSpells) {
				if (auto* f = dh->LookupForm(id, gen::kPlugin); f && f->GetFormID() == a_spell) ours = true;
			}
			if (!ours) return false;
			auto* p = RE::PlayerCharacter::GetSingleton();
			if (!p) return true;
			if (g_phase != Phase::Fighting) {
				logger::info("tiny terrors: by day - nothing to shrink");
				return true;
			}
			const int key = g_current * 1000 + g_wave;
			if (g_tinyWave == key) {
				logger::info("tiny terrors: already shouted this wave");
				return true;
			}
			g_tinyWave = key;
			int n = 0;
			for (auto& s : g_alive) {
				auto a = s.handle.get();
				if (!a || a->IsDead() || a->IsDisabled() || a->GetPosition().GetDistance(p->GetPosition()) > 4200.0f) continue;
				// (Noah, 2026-11-24: "only work for normal enemies not dragons elites or bosses") the Dragon Priests, the night's
				// bosses and champions, every dragon and the elites stand their full height
				if (IsBoss(a.get()) || IsGreat(a.get()) || IsElite(a.get()) || a->HasKeywordString("ActorTypeDragon")) continue;
				const auto it = std::find_if(g_tiny.begin(), g_tiny.end(), [&](const Tiny& t) { return t.h.get().get() == a.get(); });
				if (it != g_tiny.end()) { it->t = kTinySecs; ++n; continue; }
				const float was = a->GetScale();
				g_tiny.push_back({ a->GetHandle(), kTinySecs, was > 0.05f ? was : 1.0f });
				a->SetScale(g_tiny.back().scale * kTinyScale);
				++n;
			}
			logger::info("tiny terrors: {} of the dead shrunk (night {}, wave {})", n, g_current, g_wave);
			return true;
		}
		void TickTiny(float a_delta)
		{
			for (auto& t : g_tiny) {
				if ((t.t -= a_delta) > 0) continue;
				if (auto a = t.h.get(); a && !a->IsDisabled()) a->SetScale(t.scale);   // (grown back: dead or alive)
			}
			std::erase_if(g_tiny, [](const Tiny& t) { return t.t <= 0; });
		}
		// (Noah, 2026-11-24: "the small enemies die in one hit") a shrunk one struck by you or your side falls at once
		bool TinyStruck(RE::Actor* a_target, RE::Actor* a_by)
		{
			auto* p = RE::PlayerCharacter::GetSingleton();
			if (!a_target || !p || a_target->IsDead() || !a_by || (a_by != p && !PlayerSide(a_by, p))) return false;
			const bool tiny = std::any_of(g_tiny.begin(), g_tiny.end(), [&](const Tiny& t) { return t.t > 0 && t.h.get().get() == a_target; });
			if (!tiny) return false;
			auto* av = a_target->AsActorValueOwner();
			const float hp = std::max(1.0f, av->GetActorValue(RE::ActorValue::kHealth));
			av->DamageActorValue(RE::ActorValue::kHealth, hp + 1.0f);
			if (!a_target->IsDead()) a_target->KillImpl(p, hp + 1.0f, true, false);
			static int told = 0;
			if (told++ < 5) logger::info("tiny terrors: a shrunk one struck down in one blow");
			return true;
		}
		float TinyHitMult(RE::Actor* a_actor)
		{
			for (const auto& t : g_tiny) {
				if (t.t > 0 && t.h.get().get() == a_actor) return kTinyHit;
			}
			return 1.0f;
		}
		// (Noah: "I also noticed the static sound in white run from the water please fix this") Whiterun's small-rapids loops
		// (Skyrim.esm AMBWaterfallRapidsSmall, by its streams) hiss like static - silenced while you're there; found by hushing
		// them in game ("Static is gone")
		void TickWhiterunHiss(float a_delta)
		{
			static float t = 0;
			if ((t += a_delta) < 3.0f) return;
			t = 0;
			static constexpr RE::FormID kRefs[] = { 0x0F4C7D, 0x1095F7, 0x0F4C7B, 0x0F4C7A, 0x0F4C7C, 0x0F4C79, 0x0F4C75, 0x0E9E05 };
			int n = 0;
			for (auto id : kRefs) {
				auto* r = RE::TESForm::LookupByID<RE::TESObjectREFR>(id);
				if (!r || r->IsDisabled() || !r->GetBaseObject() || r->GetBaseObject()->GetFormID() != 0x0B73EB) continue;
				r->Disable();
				++n;
			}
			if (n > 0) logger::info("sound: {} of Whiterun's small-rapids hiss silenced", n);
		}
		// (Noah: "Can you turn down the wind sound effects" - "A quarter as loud") Skyrim's ambient wind loops and gusts
		// (Skyrim.esm AMBWind* / AMBrWind*; an audio mod's overrides of them too), 12 dB down
		void QuietWind()
		{
			static constexpr RE::FormID kWind[] = { 0x000F82, 0x000F81, 0x000F80, 0x000F7F, 0x10FEFB, 0x10CBCA, 0x0FF4C7, 0x0D78BF, 0x0C2936, 0x01646D,
				0x01646C, 0x0DCE87, 0x0DB6DF, 0x0DB6DE, 0x0DB6DD, 0x0D4046, 0x0D4045, 0x0D4044, 0x0D2067, 0x0D2066, 0x0D2065, 0x0CF2CA, 0x0CF2C7,
				0x09173F, 0x08F95D, 0x08F3DE, 0x08F3DD, 0x08D5E1, 0x04044E, 0x040435, 0x03F405, 0x03F3FD, 0x03F3FC, 0x03E606, 0x03E602, 0x03D0D1,
				0x03C891, 0x03C88E, 0x03C709 };
			static bool done = false;
			if (done) return;
			done = true;
			int n = 0;
			for (auto id : kWind) {
				auto* f = RE::TESForm::LookupByID<RE::BGSSoundDescriptorForm>(id);
				auto* sd = f && f->soundDescriptor ? skyrim_cast<RE::BGSStandardSoundDef*>(f->soundDescriptor) : nullptr;
				if (!sd) continue;   // (a compound or other kind: left)
				auto& ch = sd->soundCharacteristics;
				ch.staticAttenuation = static_cast<std::uint16_t>(std::min(10000, ch.staticAttenuation + 1200));
				++n;
			}
			logger::info("sound: {} wind sounds 12 dB quieter", n);
		}
		// (Noah: "give the dance of death and dragon updraft shout a viewable model in the inventory like the other shouts in
		// Skyrim") the Magic menu's model: Unrelenting Force's, the one every Skyrim shout shows
		void ShoutLooks()
		{
			auto* uf = RE::TESForm::LookupByID<RE::TESShout>(0x013E07);
			auto* look = uf ? uf->menuDispObject : nullptr;
			if (!look) {
				logger::warn("shouts: Unrelenting Force has no menu model - ours left bare");
				return;
			}
			auto* dh = RE::TESDataHandler::GetSingleton();
			int   n = 0;
			for (auto id : { gen::kDanceShout, gen::kUpdraftShout }) {
				if (auto* sh = dh->LookupForm<RE::TESShout>(id, gen::kPlugin); sh && !sh->menuDispObject) sh->menuDispObject = look, ++n;
			}
			logger::info("shouts: {} of ours given the shouts' menu model ({:08X})", n, look->GetFormID());
		}
		void TickDanceShout(float a_delta)
		{
			TickTiny(a_delta);
			static float t = 0;
			if ((t += a_delta) < 5.0f) return;
			t = 0;
			if (Curse::Freed(2)) LearnDance(true);  // (2: Solitude)
		}
		// (Noah: "make sure the test kit has all the echo alter rewards") Tiny Terrors, taught by Solitude's freeing, or by the
		// test kit (quietly)
		void LearnDance(bool a_announce)
		{
			auto* p = RE::PlayerCharacter::GetSingleton();
			auto* sh = RE::TESDataHandler::GetSingleton()->LookupForm<RE::TESShout>(gen::kDanceShout, gen::kPlugin);
			if (!p || !sh || p->HasShout(sh)) return;
			for (auto w : gen::kDanceWords) {
				if (auto* f = RE::TESDataHandler::GetSingleton()->LookupForm(w, gen::kPlugin)) {
					Gun::Console(fmt::format("player.teachword {:08X}", f->GetFormID()));
					Gun::Console(fmt::format("player.unlockword {:08X}", f->GetFormID()));
				}
			}
			p->AddShout(sh);
			if (!a_announce) {
				logger::info("testkit: Tiny Terrors");
				return;
			}
			logger::info("tiny terrors: learned");
			Hud::ShoutLearned("Tiny Terrors", "MAL DIIL KROH");
		}
		void  QueueZombieHit(RE::Actor* a_zombie, float a_seconds) { if (a_zombie && g_queuedHits.size() < 64) g_queuedHits.emplace_back(a_zombie->GetHandle(), a_seconds); }
		void  Noise(float a_amount) { if (g_phase == Phase::Fighting) g_noise = std::min(kNoiseFull * 1.5f, g_noise + a_amount); }
		// (Noah: the harpies do far too much damage) the mod creatures whose own attacks and spells were made for a
		// high-level hero, brought in line with the rest of the night
		float HarmMult(RE::Actor* a_actor)
		{
			const auto it = a_actor ? g_ours.find(a_actor->GetFormID()) : g_ours.end();
			if (it == g_ours.end()) return 1.0f;
			const std::string_view id = gen::kEnemies[it->second].id;
			if (id == "hf_harpy") return 0.1f;            // (Noah: still nearly one shot on Expert - a third of before)
			if (id == "mb_harpy_matriarch") return 0.15f;
			return 1.0f;
		}
		bool HarpyNear(const RE::NiPoint3& a_at, float a_r)
		{
			for (auto& z : g_alive) {
				auto a = z.handle.get();
				if (a && !a->IsDead() && HarmMult(a.get()) < 0.999f && a->GetPosition().GetDistance(a_at) < a_r) return true;
			}
			return false;
		}
		std::vector<RE::ActorHandle> AliveHandles()
		{
			std::vector<RE::ActorHandle> v;
			for (auto& z : g_alive) v.push_back(z.handle);
			return v;
		}
		// (Noah: "BO3-style death instead of reloading a save") you fell: the wave's dead are gone and the wave begins again
		// after a breath (a boss stays where it is)
		void RestartWave()
		{
			int n = 0;
			for (auto& s : g_alive) {
				if (auto a = s.handle.get(); a && !Director::IsBoss(a.get())) Vanish(a.get()), ++n;
			}
			std::erase_if(g_alive, [](const Spawned& s) { auto a = s.handle.get(); return !a || !Director::IsBoss(a.get()); });
			for (auto& h : g_corpses) {
				if (auto a = h.get()) Vanish(a.get());
			}
			g_corpses.clear();
			g_settle.clear();
			g_hazards.clear();
			EndRisers();
			if (g_phase == Phase::Fighting && g_wave > 0 && !g_nightCleared) {
				g_waveSize = WaveSize(g_wave);
				g_waveSpawned = 0;
				g_waveRest = kWaveRest + 2.0f;
			}
			logger::info("fallen: wave {} begins again ({} of the dead gone)", g_wave, n);
		}
		void SlowTime(float a_realSeconds, float a_mult) { SlowBeat(a_realSeconds, a_mult); }
		// (the Tester's Kit: "start the night now, or rounds 5/10/15/20") a night under way ends where it is, the next to fall is night
		// a_round (0: the one that's next anyway), and the clock goes to the first dark hour - it begins as any night does
		// (the trial rings: each arc on what you'd walk on - a platform, a path, the grass - not on the terrain under it)
		std::optional<float> GroundAt(const RE::NiPoint3& a_at, float a_above)
		{
			auto* p = RE::PlayerCharacter::GetSingleton();
			return WalkTop(p ? p->GetParentCell() : nullptr, a_at, a_above);
		}
		void DevNight(int a_round)
		{
			if (Coop::Client()) { Hud::Banner("Only the host's night can be moved", 3.0f); return; }
			if (g_phase != Phase::Day) Dawn();
			if (a_round > 0) Save::Set(gen::kAV_round, a_round - 1);
			KeepTheDark();
			logger::info("tester: the night now - night {}", a_round > 0 ? a_round : static_cast<int>(Save::Get(gen::kAV_round)) + 1);
		}
		// (Noah, Nov 30: the Tester's Kit's page - "everything I need to have access to in order to efficiently test my mod")
		void DevDawn()
		{
			if (Coop::Client()) { Hud::Banner("Only the host's night can be moved", 3.0f); return; }
			if (g_phase != Phase::Day) Dawn();
			logger::info("tester: dawn now");
		}
		bool DevNightUp() { return g_phase != Phase::Day; }
		void NormalTime() { g_slowUntil = std::chrono::steady_clock::now(); TickSlow(); }
		float TakenMult(RE::Actor* a_actor)
		{
			for (const auto& s : g_alive) {
				if (s.handle.get().get() != a_actor) continue;
				return s.stun > 1.05f || (s.stun > 0 && gen::kEnemies[s.enemy].id == "bloater") ? 2.0f : s.berserk ? 1.25f : 1.0f;
			}
			return 1.0f;
		}
		void OnDying(RE::Actor* a_actor)
		{
			// (Noah: "the armored warrior knights all had loot in their inventory - no items on the Curse's corpses, only
			// ours, not Skyrim's") one of ours that falls can't be searched, and whatever it carried that isn't on its body
			// is gone; what it wears stays for its look, out of reach (taken off a body mid-fall is what crashed HDT-SMP)
			// (Noah, Dec 14: "the bosses corpses show the looting UI to see their inventory I want that hidden like how it is for the normal
			// enemies") the night's boss and the Dragon Priests too
			if (a_actor && (IsOurs(a_actor) || IsBoss(a_actor))) {
				a_actor->SetActivationBlocked(true);
				Tasks::Later(0.8f, [h = a_actor->GetHandle()] {
					auto b = h.get();
					if (!b || b->IsDeleted()) return;
					b->SetActivationBlocked(true);
					int n = 0;
					for (auto& [obj, data] : b->GetInventory()) {
						if (data.first <= 0 || !obj || (data.second && data.second->IsWorn())) continue;
						b->RemoveItem(obj, data.first, RE::ITEM_REMOVE_REASON::kRemove, nullptr, nullptr);
						++n;
					}
					static int told = 0;
					if (n && told++ < 10) logger::info("night: {} things taken off a fallen {:08X} (none of the Curse's dead carry loot)", n, b->GetFormID());
				});
			}
			// (Thorgar the Skulltaker) a player or a summon falls near it: its trophy - it heals, grows and quickens
			if (auto* pl = RE::PlayerCharacter::GetSingleton(); a_actor && pl && PlayerSide(a_actor, pl)) {
				for (auto& s : g_alive) {
					if (gen::kEnemies[s.enemy].id != "knight" || s.trophies >= 5) continue;
					auto t = s.handle.get();
					if (!t || t->IsDead() || t->GetPosition().GetDistance(a_actor->GetPosition()) > 900.0f) continue;
					++s.trophies;
					auto* tav = t->AsActorValueOwner();
					tav->RestoreActorValue(RE::ActorValue::kHealth, tav->GetPermanentActorValue(RE::ActorValue::kHealth) * 0.15f);
					tav->ModActorValue(RE::ACTOR_VALUE_MODIFIER::kTemporary, RE::ActorValue::kSpeedMult, 6.0f);
					tav->SetActorValue(RE::ActorValue::kAttackDamageMult, tav->GetActorValue(RE::ActorValue::kAttackDamageMult) * 1.1f);
					t->SetScale(t->GetScale() * 1.06f);
					Forms::PlayAt(gen::Sound::champ_enrage, t.get());
					Hud::Banner("THE SKULLTAKER TAKES A TROPHY", 1.2f);
				}
			}
			if (a_actor && g_champ.handle.get().get() == a_actor) {
				g_champDying = true;
				TickChampion();  // (now: before the body can crumble away)
			}
		}
		bool IsRoundUndead(RE::Actor* a_actor)
		{
			if (!a_actor) {
				return false;
			}
			if (g_ours.contains(a_actor->GetFormID())) {
				return true;
			}
			if (Coop::Client()) {  // the host's undead, shown here by Skyrim Together
				auto* base = a_actor->GetActorBase();
				auto* file = base ? base->GetFile(0) : nullptr;
				return file && file->GetFilename() == gen::kPlugin;
			}
			return false;
		}
		int  EnemyRow(RE::Actor* a_actor)
		{
			if (auto it = a_actor ? g_ours.find(a_actor->GetFormID()) : g_ours.end(); it != g_ours.end()) {
				return static_cast<int>(it->second);
			}
			return -1;
		}
		void TintMoons() { TickBloodMoon(); }
		std::optional<float> GroundUnder(RE::TESObjectCELL* a_cell, const RE::NiPoint3& a_from) { return WalkTop(a_cell, a_from, 0.0f); }
		void DevSky(std::string_view a_look)   // (sky blood | twilight | off: the night skies, for filming and checks)
		{
			if (a_look == "off") {
				EndEvent();
				return;
			}
			if (a_look == "twilight") {
				TwilightNight();
				return;
			}
			const auto& ev = gen::kEvents[gen::kEvent_bloodfog];
			auto*       w = RE::TESDataHandler::GetSingleton()->LookupForm<RE::TESWeather>(ev.weatherId, ev.weatherPlugin);
			if (auto* sky = RE::Sky::GetSingleton(); w && sky) TintSky(w, SkyLook::kBlood), sky->SetWeather(w, true, false), g_weatherForced = true;
		}
		bool NightNow() { return IsNight(); }
		constexpr float kNightMinutes = 10.0f;  // a night's real minutes, dusk to the hold before dawn
		// ---- (Noah: "the wait screen in 12-hour time, the circle marking when the Curse wakes, when the dead start and
		// stop rising, and a Skip the Night button - only at night, after the countdown - that goes through the whole
		// night and doesn't count") the Curse's own rest screen, in place of Skyrim's wait menu once your nights have begun
		struct Bed { RE::ObjectRefHandle ref; RE::TESFurniture* base = nullptr; int stage = 0; float t = 0; bool flagOff = false; };
		Bed g_bed;
		struct Rest
		{
			bool  open = false, waiting = false, armed = false;
			int   hours = 1;
			float target = 0, done = 0, total = 0, from = 0, stall = 0;
		};
		std::atomic<bool> g_restRunning{ false };  // (the wait is moving the clock: TickClock leaves the timescale to it)
		Rest       g_rest;
		std::mutex g_restLock;
		RestView   g_restView;  // (built on the game's thread, read by the HUD's)
		RestView   BuildRestView();
		constexpr auto kRestControls = static_cast<RE::UserEvents::USER_EVENT_FLAG>(
			static_cast<std::uint32_t>(RE::UserEvents::USER_EVENT_FLAG::kMovement) | static_cast<std::uint32_t>(RE::UserEvents::USER_EVENT_FLAG::kLooking) |
			static_cast<std::uint32_t>(RE::UserEvents::USER_EVENT_FLAG::kFighting) | static_cast<std::uint32_t>(RE::UserEvents::USER_EVENT_FLAG::kJumping) |
			static_cast<std::uint32_t>(RE::UserEvents::USER_EVENT_FLAG::kSneaking) | static_cast<std::uint32_t>(RE::UserEvents::USER_EVENT_FLAG::kActivate) |
			static_cast<std::uint32_t>(RE::UserEvents::USER_EVENT_FLAG::kPOVSwitch) | static_cast<std::uint32_t>(RE::UserEvents::USER_EVENT_FLAG::kMenu) |
			static_cast<std::uint32_t>(RE::UserEvents::USER_EVENT_FLAG::kWheelZoom));
		std::chrono::steady_clock::time_point g_restClosed{};
		void RestControls(bool a_off)
		{
			static bool off = false;
			if (a_off == off && a_off) return;  // (handing them back is always done: never left locked)
			off = a_off;
			if (auto* cm = RE::ControlMap::GetSingleton()) cm->ToggleControls(kRestControls, !a_off, false);
		}
		void CloseRest()
		{
			{
				std::scoped_lock l(g_restLock);
				g_rest.open = false, g_rest.waiting = false, g_rest.armed = false;
				g_restView.open = false;
			}
			g_restClosed = std::chrono::steady_clock::now();
			RestControls(false);
			if (g_restRunning.exchange(false)) {  // (the wait's fast clock handed back: the day's own pace from the next tick)
				if (auto* ts = RE::TESForm::LookupByID<RE::TESGlobal>(0x3A)) ts->value = std::round(std::fmod(DuskHour() - DawnHour() + 24.0f, 24.0f) * 60.0f / gen::kDayMinutes);
			}
			// (the bed's bug) a sleep Skyrim began and never finished, with no bed of ours under way: you're set on your feet
			if (auto* p = RE::PlayerCharacter::GetSingleton(); p && !g_bed.stage) {
				const auto st = p->AsActorState()->GetSitSleepState();
				if (st == RE::SIT_SLEEP_STATE::kWantToSleep || st == RE::SIT_SLEEP_STATE::kWaitingForSleepAnim || st == RE::SIT_SLEEP_STATE::kIsSleeping || st == RE::SIT_SLEEP_STATE::kWantToWake) {
					p->AsActorState()->actorState1.sitSleepState = RE::SIT_SLEEP_STATE::kNormal;
					logger::warn("rest: a sleep left half-begun ({}) - set on your feet", static_cast<int>(st));
				}
			}
		}
		void AddHours(float a_hours)
		{
			auto* cal = RE::Calendar::GetSingleton();
			if (!cal || !cal->gameHour || !cal->gameDaysPassed || a_hours <= 0) return;
			float nh = cal->gameHour->value + a_hours;
			while (nh >= 24.0f) {
				nh -= 24.0f;
				if (cal->gameDay) cal->gameDay->value += 1.0f;
			}
			cal->gameHour->value = nh;
			cal->gameDaysPassed->value += a_hours / 24.0f;
			cal->rawDaysPassed += a_hours / 24.0f;
		}
		float NightScale() { return std::round(std::fmod(DawnHour() - DuskHour() + 24.0f, 24.0f) * 60.0f / kNightMinutes); }
		// when the first of the night's dead come up: the countdown after dusk, in game hours
		float RiseHour()
		{
			const float wait = g_phase == Phase::Break ? g_breakTimer : static_cast<float>(R.firstBreakSeconds);
			const float from = g_phase == Phase::Break && RE::Calendar::GetSingleton() ? RE::Calendar::GetSingleton()->GetHour() : DuskHour();
			return std::fmod(from + wait * NightScale() / 3600.0f, 24.0f);
		}
		void SkipNightNow()
		{
			if (Coop::Client() || g_phase != Phase::Fighting || !IsNight()) return;
			logger::info("night: night {} skipped from the rest screen - it will not count", g_current);
			g_skipped = true;
			SkipToDawn("THE NIGHT PASSES YOU BY - IT DOES NOT COUNT", false);
			if (!IsNight()) Dawn();
		}
		void TickRest()
		{
			Rest r;
			{
				std::scoped_lock l(g_restLock);
				r = g_rest;
			}
			// (Dec 4, the play-test again: the map still read "NIGHT 1" on night 3 - the view, the night's number with it, was only
			// built while the rest screen was open) built every tick, the screen open or shut
			{
				const auto v = BuildRestView();
				std::scoped_lock l(g_restLock);
				g_restView = v;
			}
			if (!r.open) return;
			auto* ui = RE::UI::GetSingleton();
			auto* pl = RE::PlayerCharacter::GetSingleton();
			if (!pl || pl->IsDead() || Party::SoloFallen() || (ui && ui->IsMenuOpen(RE::LoadingMenu::MENU_NAME))) {
				CloseRest();
				return;
			}
			// (the bed's bug) Skyrim's sleep menu, still up behind ours: shut again; and a rest screen left standing when the night
			// came (its countdown begun) is closed - nothing locks you in as the dead arrive
			if (ui && ui->IsMenuOpen(RE::SleepWaitMenu::MENU_NAME)) {
				if (auto* q = RE::UIMessageQueue::GetSingleton()) q->AddMessage(RE::SleepWaitMenu::MENU_NAME, RE::UI_MESSAGE_TYPE::kForceHide, nullptr);
			}
			if (g_phase == Phase::Break) {
				CloseRest();
				return;
			}
			RestControls(true);
			if (!r.waiting) return;
			// the hours run by in about two seconds (the hand sweeps the dial), stopping at dusk
			// (Noah, Nov 28: "when I tried to rest to 9 p.m., it reverses the wait" - the clip: WAITING until 9:00 PM, RESTED, and the
			// clock a minute on; the hours written straight onto Skyrim's clock were undone each frame) Skyrim's own clock runs them
			// now: its timescale raised for the wait, so the hours pass the way any hour passes, and what has passed is read back off
			// the clock itself
			const float dt = std::clamp(RE::GetSecondsSinceLastFrame(), 0.0f, 0.1f);
			auto* cal = RE::Calendar::GetSingleton();
			const float now = cal ? cal->GetHour() : r.from;
			const float was = r.done;
			r.done = std::fmod(now - r.from + 24.0f, 24.0f);
			if (r.done > r.total + 2.0f) r.done = 0;   // (a hair back from where it began reads as nearly a day: none yet)
			r.stall = r.done > was + 1e-5f ? 0.0f : r.stall + dt;
			if (r.stall > 1.5f) {   // (the clock refuses to move at all: our own hand once more, and said in the log)
				logger::warn("rest: the clock did not move for 1.5 s ({:.2f} of {:.2f} hours) - moved by hand", r.done, r.total);
				AddHours(r.total - r.done);
				r.done = r.total;
			}
			const float rate = std::max(2.0f, r.total / 1.8f);   // (hours a second)
			if (auto* ts = RE::TESForm::LookupByID<RE::TESGlobal>(0x3A); ts && r.done < r.total - 1e-3f) {
				const float left = r.total - r.done;
				ts->value = std::max(1.0f, std::min(rate, left / std::max(dt, 1.0f / 240.0f)) * 3600.0f);   // (never past the hour chosen)
				g_restRunning = true;
			}
			if (IsNight() || r.done >= r.total - 2e-3f) {
				logger::info("rest: waited {:.2f} of {:.2f} hours (from {:.2f} to {:.2f})", r.done, r.total, r.from, now);
				auto* av = pl->AsActorValueOwner();
				for (auto v : { RE::ActorValue::kHealth, RE::ActorValue::kMagicka, RE::ActorValue::kStamina }) {
					av->RestoreActorValue(v, av->GetPermanentActorValue(v));  // (rested)
				}
				CloseRest();
				if (!IsNight()) Hud::Banner("RESTED", 3.0f);  // (Noah: no pop-up when the night begins)
				return;
			}
			std::scoped_lock l(g_restLock);
			g_rest.done = r.done, g_rest.stall = r.stall;
		}
		void OpenRest()
		{
			if (Coop::Client()) {
				Hud::Banner("Only the host can rest. Their clock moves the whole party.", 3.5f);
				return;
			}
			if (g_phase == Phase::Break) {
				Hud::Banner("The countdown has begun - the night can be skipped once the dead rise", 3.5f);
				return;
			}
			std::scoped_lock l(g_restLock);
			if (g_rest.open) return;  // (the bed and the sleep menu both open it: once)
			g_rest = {};
			g_rest.open = true, g_rest.hours = 1;
			logger::info("rest: the rest screen opened ({})", g_phase == Phase::Fighting ? "night" : "day");
		}
		// (Noah: "I got 'you can't wait with enemies nearby' or 'you can't wait in this location'") Skyrim refused to open its
		// wait menu at all, so the Wait key is taken first: once your nights have begun it opens the rest screen anywhere
		bool WaitKey(RE::InputEvent* a_event)
		{
			auto* b = a_event ? a_event->AsButtonEvent() : nullptr;
			auto* ue = RE::UserEvents::GetSingleton();
			if (!b || !ue || b->QUserEvent() != ue->wait || !Save::Flag(Save::kFlagStarted)) return false;
			if (b->IsDown()) Tasks::Add([] { if (!RestOpen()) OpenRest(); });
			return true;
		}
		bool RestOpen()
		{
			std::scoped_lock l(g_restLock);
			return g_rest.open;
		}
		bool RestEats(RE::InputEvent* a_event)
		{
			if (!a_event || !a_event->AsButtonEvent()) return false;
			return RestOpen() || std::chrono::steady_clock::now() - g_restClosed < std::chrono::milliseconds(350);
		}
		RestView RestNow()
		{
			std::scoped_lock l(g_restLock);
			return g_restView;
		}
		RestView BuildRestView()
		{
			RestView v;
			Rest r;
			{
				std::scoped_lock l(g_restLock);
				r = g_rest;
			}
			v.open = r.open;
			// (Dec 4, the play-test: the map read "NIGHT 1 - THE DEAD WALK" on night 4) the clock and the night's number for everyone
			// who asks (the map's city list too), the rest screen open or not
			auto* cal = RE::Calendar::GetSingleton();
			v.now = cal ? cal->GetHour() : 12.0f;
			v.dusk = DuskHour(), v.dawn = DawnHour(), v.rise = RiseHour();
			v.night = g_phase == Phase::Fighting && IsNight();
			v.nightNo = g_phase == Phase::Fighting ? g_current : Save::Get(gen::kAV_round) + 1;
			if (!r.open) return v;
			v.canSkip = v.night && !Coop::Client();
			v.armed = r.armed, v.waiting = r.waiting, v.hours = r.hours;
			const float toDusk = std::fmod(v.dusk - v.now + 24.0f, 24.0f);
			v.target = r.waiting ? std::fmod(v.now + (r.total - r.done), 24.0f) : std::fmod(v.now + std::min<float>(static_cast<float>(r.hours), toDusk), 24.0f);
			v.stopsAtDusk = !v.night && static_cast<float>(r.hours) > toDusk;
			return v;
		}
		bool RestButton(const RE::ButtonEvent* a_b)
		{
			if (!a_b || !RestOpen()) return false;
			if (!a_b->IsDown()) return true;
			const auto id = a_b->GetIDCode();
			const auto dev = a_b->GetDevice();
			const bool pad = dev == RE::INPUT_DEVICE::kGamepad, key = dev == RE::INPUT_DEVICE::kKeyboard, mouse = dev == RE::INPUT_DEVICE::kMouse;
			const bool less = (pad && id == 0x0004) || (key && (id == 0xCB || id == 0x1E)) || (mouse && id == 9);
			const bool more = (pad && id == 0x0008) || (key && (id == 0xCD || id == 0x20)) || (mouse && id == 8);
			const bool accept = (pad && id == 0x1000) || (key && (id == 0x1C || id == 0x9C || id == 0x12));
			const bool skip = (pad && id == 0x4000) || (key && id == 0x13);
			const bool back = (pad && id == 0x2000) || (key && (id == 0x01 || id == 0x0E || id == 0x0F));
			bool doSkip = false, close = false;
			{
				std::scoped_lock l(g_restLock);
				const bool night = g_phase == Phase::Fighting && IsNight();
				if (back) {
					close = true;
				} else if (g_rest.waiting) {
					// (the hours running by: only Back stops them)
				} else if (night) {
					if (skip || accept) {
						if (g_rest.armed) doSkip = true;
						else g_rest.armed = true, Forms::Play(gen::Sound::rite_fail);
					}
				} else if (less || more) {
					g_rest.hours = std::clamp(g_rest.hours + (more ? 1 : -1), 1, 24);
				} else if (accept) {
					auto* cal = RE::Calendar::GetSingleton();
					const float toDusk = cal ? std::fmod(DuskHour() - cal->GetHour() + 24.0f, 24.0f) : 24.0f;
					g_rest.total = std::min<float>(static_cast<float>(g_rest.hours), toDusk), g_rest.done = 0, g_rest.stall = 0;
					g_rest.from = cal ? cal->GetHour() : 0.0f;
					g_rest.waiting = g_rest.total > 0.01f;
					if (g_rest.waiting) Audio::Ui(gen::Sound::sx_wait_clock);   // (his Sounds tab: waiting to the hour you chose)
				} else if (skip) {
					Hud::Banner("Skip the Night opens once the dead have risen", 2.5f);
				}
			}
			if (close) CloseRest();
			if (doSkip) {
				CloseRest();
				Tasks::Add([] { SkipNightNow(); });
			}
			return true;
		}
		// ---- (Noah: "My character got stuck after waiting at the bed ... I also want the sleep animation to be in the game where my
		// player goes into the bed and comes out of the bed") a bed's Activate is ours: Skyrim's own sleep is never begun (its menu,
		// closed under it for the rest screen, left you half asleep on your feet). You lie down in the bed - the bed's own
		// furniture, used as a seat for a moment so Skyrim plays its lying-down animation instead of its sleep menu - the rest
		// screen opens while you lie there, and when it closes you get up ----
		using SSS = RE::SIT_SLEEP_STATE;
		SSS SitState(RE::PlayerCharacter* a_p) { return a_p->AsActorState()->GetSitSleepState(); }
		void BedFlag(bool a_restore)
		{
			if (!g_bed.base) return;
			if (a_restore && g_bed.flagOff) g_bed.base->furnFlags.set(RE::TESFurniture::ActiveMarker::kCanSleep), g_bed.flagOff = false;
			else if (!a_restore && g_bed.base->furnFlags.all(RE::TESFurniture::ActiveMarker::kCanSleep)) g_bed.base->furnFlags.reset(RE::TESFurniture::ActiveMarker::kCanSleep), g_bed.flagOff = true;
		}
		RE::TESObjectREFR* BedInSights()
		{
			auto* pick = RE::CrosshairPickData::GetSingleton();
			auto  ref = pick ? pick->GetActiveTarget().get() : RE::NiPointer<RE::TESObjectREFR>{};
			auto* f = ref && ref->GetBaseObject() ? ref->GetBaseObject()->As<RE::TESFurniture>() : nullptr;
			return f && f->furnFlags.all(RE::TESFurniture::ActiveMarker::kCanSleep) ? ref.get() : nullptr;
		}
		void GoToBed(RE::ObjectRefHandle a_bed)
		{
			auto* p = RE::PlayerCharacter::GetSingleton();
			auto  bed = a_bed.get();
			if (!p || !bed || g_bed.stage || RestOpen()) return;
			if (g_phase != Phase::Day || IsNight() || p->IsInCombat()) {  // (at night: the rest screen alone - Skip the Night - no lying down)
				OpenRest();
				return;
			}
			g_bed = {};
			g_bed.ref = a_bed, g_bed.base = bed->GetBaseObject()->As<RE::TESFurniture>(), g_bed.stage = 1;
			BedFlag(false);
			bed->ActivateRef(p, 0, nullptr, 1, false);  // (as a seat: you walk to it and lie down)
			logger::info("rest: lying down in {}", bed->GetDisplayFullName());
		}
		void TickBed(float a_dt)
		{
			auto* p = RE::PlayerCharacter::GetSingleton();
			if (!g_bed.stage || !p) return;
			g_bed.t += a_dt;
			const auto st = SitState(p);
			if (g_bed.stage == 1) {  // lying down: the rest screen once you're in (or after a few seconds whatever happened)
				if (st == SSS::kIsSitting || st == SSS::kIsSleeping || g_bed.t > 4.5f) {
					BedFlag(true);
					logger::info("rest: {} in bed (state {})", st == SSS::kIsSitting || st == SSS::kIsSleeping ? "lying" : "not", static_cast<int>(st));
					OpenRest();
					g_bed.stage = 2, g_bed.t = 0;
				}
				return;
			}
			if (g_bed.stage == 2) {  // resting: when the screen closes, up you get
				if (RestOpen()) return;
				if (st != SSS::kNormal) p->AsActorState()->actorState1.sitSleepState = SSS::kWantToStand;
				g_bed.stage = 3, g_bed.t = 0;
				return;
			}
			if (st == SSS::kNormal || g_bed.t > 5.0f) {  // up (or, should anything hold you, set on your feet)
				if (st != SSS::kNormal) {
					p->AsActorState()->actorState1.sitSleepState = SSS::kNormal;
					logger::warn("rest: stood up by force (state {})", static_cast<int>(st));
				}
				BedFlag(true);
				g_bed = {};
			}
		}
		bool BedEats(RE::InputEvent* a_event)
		{
			auto* b = a_event ? a_event->AsButtonEvent() : nullptr;
			auto* ue = RE::UserEvents::GetSingleton();
			if (!b || !ue || b->QUserEvent() != ue->activate || !Save::Flag(Save::kFlagStarted) || Coop::Client()) return false;
			if (g_bed.stage) return true;  // (lying down or getting up: Activate does nothing more)
			auto* bed = BedInSights();
			if (!bed) return false;
			if (b->IsDown()) {
				auto h = bed->CreateRefHandle();
				Tasks::Add([h] { GoToBed(h); });
			}
			return true;
		}
		bool MayRest(std::string& a_why)
		{
			if (g_phase != Phase::Day || IsNight()) {
				a_why = "The dead walk. There is no rest until dawn.";
				return false;
			}
			if (Coop::Client()) {
				a_why = "Only the host can rest. Their clock moves the whole party.";
				return false;
			}
			return true;
		}
		int   EventNow() { return g_phase == Phase::Fighting ? g_event : -1; }
		float EventPointsMult()
		{
			if (g_phase != Phase::Fighting) return 1.0f;
			if (g_event >= 0) return static_cast<float>(gen::kEvents[g_event].pointsMult);
			return g_waveTheme >= 0 ? gen::kEvents[g_waveTheme].wavePoints : 1.0f;
		}
		int  ThemeNow() { return g_phase == Phase::Fighting ? ThemeNowImpl() : -1; }
		void DevTheme(int a_theme, bool a_night)
		{
			if (a_theme < 0 || a_theme >= static_cast<int>(gen::kEvents.size())) return;
			if (a_night) {
				EndEvent();
				g_event = a_theme;
				StartEvent(a_theme);
				Hud::Banner(std::string(gen::kEvents[a_theme].banner), 5.0f);
			} else {
				g_waveTheme = a_theme, g_finaleSpawned = false;
				g_waveSize = WaveSize(g_wave), g_waveSpawned = 0;
				WaveBegins();
			}
			logger::info("dev: theme {} ({})", gen::kEvents[a_theme].id, a_night ? "night" : "wave");
		}
		void DevMiniBoss()
		{
			if (auto* p = RE::PlayerCharacter::GetSingleton(); p && g_phase == Phase::Fighting) RaiseMiniBoss(p);
		}
		float EventDropMult() { return g_phase == Phase::Fighting && g_event >= 0 ? gen::kEvents[g_event].dropMult : 1.0f; }
		void  Pause(float a_seconds) { g_pause = std::max(g_pause, a_seconds); }
		float Paused() { return g_pause; }
		bool  Fighting() { return g_phase == Phase::Fighting; }
		void  NetFill(Net::State& a_state) { NetFillImpl(a_state); }
		// (a fallen boss counts until TickBoss has dealt with him, and once he has, nothing calls another this night)
		bool  BossAlive() { return g_boss.handle.get() || g_boss.spawnIn > 0 || g_boss.slainTonight; }
		void  CallHerald()
		{
			if (g_phase != Phase::Fighting || BossAlive() || Coop::Client()) {
				return;
			}
			const int fog = gen::kEvent_bloodfog;
			if (g_event != fog) {
				EndEvent();
				g_event = fog;
				StartEvent(fog);
			}
			if (!Story::GrimmvarOpen()) {
				Hud::Banner("THE FOG ROLLS IN - but Alduin's Herald does not answer yet (after Alduin's Bane)", 6.0f);
				return;
			}
			g_boss.spawnIn = 20.0f, g_wantHerald = true;
			Hud::Banner("THE FOG ROLLS IN - GRIMMVAR, ALDUIN'S HERALD, IS COMING", 6.0f);
		}
		// The curse lifted: a wave of light runs out from the shrine and each of the night's dead it reaches is struck
		// down (a flash of Turn Undead where it stands, the body falls), then crumbles to grave-dust a few seconds on -
		// nearest first, the far ones last. The corpses already lying about crumble with it.
		struct Lifted { RE::ActorHandle h; float strike, fade; bool struck; };
		std::vector<Lifted> g_lifted;

		void LiftWave(const RE::NiPoint3& a_from)
		{
			int  n = 0;
			// (Noah: every wave must still be slain to end the night) the light takes only the fallen; the living fight on
			(void)a_from;
			for (auto& h : g_corpses) {
				if (auto a = h.get(); a && !a->IsDisabled()) {
					g_lifted.push_back({ h, 0.0f, 0.5f + 0.1f * (n++ % 12), true });
				}
			}
			g_corpses.clear();
			g_settle.clear();
			logger::info("curse: the light runs out from the shrine ({} of the dead)", n);
		}

		void TickLifted(float a_delta)
		{
			for (auto& l : g_lifted) {
				auto a = l.h.get();
				if (!a || a->IsDisabled()) {
					l.fade = -1;
					continue;
				}
				if (!l.struck) {
					if ((l.strike -= a_delta) > 0) {
						continue;
					}
					l.struck = true;
					auto at = a->GetPosition();
					at.z += a->GetHeight() * 0.5f;
					Gun::FxBlast("turnundead", at);
					EndCombat(a);
					if (!a->IsDead()) {
						a->KillImmediate();
					}
					continue;
				}
				if ((l.fade -= a_delta) <= 0) {
					if (auto* fx = Forms::Ours(gen::kRiseFx)) {  // to grave-dust
						if (auto puff = a->PlaceObjectAtMe(fx, false)) {
							puff->SetPosition(a->GetPosition());
							g_fx.push_back({ puff->CreateRefHandle(), 3.0f });
						}
					}
					Vanish(a.get());
				}
			}
			std::erase_if(g_lifted, [](const Lifted& l) { return l.fade <= 0 && l.struck; });
		}

		void UndeadNear(const RE::NiPoint3& a_from, float a_range, std::vector<std::array<float, 5>>& a_out)
		{
			auto boss = g_boss.handle.get();
			auto champ = g_champ.handle.get();
			for (auto& sp : g_alive) {
				auto a = sp.handle.get();
				if (!a || a->IsDead() || a->IsDisabled()) {
					continue;
				}
				const auto  p = a->GetPosition();
				const float d = p.GetDistance(a_from);
				if (d < a_range) {
					a_out.push_back({ p.x - a_from.x, p.y - a_from.y, d, (a == boss || a == champ) ? 1.0f : 0.0f, std::bit_cast<float>(a->GetFormID()) });
				}
			}
		}

		void CrumbleNear(const RE::NiPoint3& a_at, float a_radius)
		{
			int  n = 0;
			auto boss = g_boss.handle.get();
			for (auto& sp : g_alive) {
				auto a = sp.handle.get();
				if (a && !a->IsDead() && a != boss && !Director::IsGreat(a.get()) && a->GetPosition().GetDistance(a_at) < a_radius) {
					if (auto* fx = g_fx.size() < 24 ? Forms::Ours(gen::kRiseFx) : nullptr) {  // (the audit: no flood of art in one frame)
						if (auto puff = a->PlaceObjectAtMe(fx, false)) {
							g_fx.push_back({ puff->CreateRefHandle(), 3.0f });
						}
					}
					Vanish(a.get());
					++n;
				}
			}
			std::erase_if(g_alive, [](const Spawned& sp) { auto a = sp.handle.get(); return !a || a->IsDisabled(); });
			if (n) {
				logger::info("curse: {} undead crumbled in a freed city", n);
			}
		}

		std::string_view HeadNodeFor(RE::Actor* a_actor)
		{
			if (a_actor) {
				if (auto it = g_ours.find(a_actor->GetFormID()); it != g_ours.end()) {
					return gen::kEnemies[it->second].headNode;
				}
			}
			return "NPC Head [Head]";
		}

		// ---- night truce: townsfolk can't be hurt or killed while the undead are out ----
		// One of our undead by its base record (CurseOfAlduin.esp), whether or not this session raised it.
		bool IsOurBase(RE::Actor* a)
		{
			auto* base = a ? a->GetActorBase() : nullptr;
			const auto ours = [](RE::TESForm* f) { auto* file = f ? f->GetFile(0) : nullptr; return file && file->GetFilename() == gen::kPlugin; };
			if (ours(base)) return true;
			// (Dec 23, 17:14, his game: four of the dead from a save stood round you for good, by day and night, and no sweep knew them) one made from
			// a template wears a base made up on the spot, of no file: what it was made from is asked instead
			if (!base || (base->GetFormID() >> 24) != 0xFF) return false;
			if (auto* x = a->extraList.GetByType<RE::ExtraLeveledCreature>(); x && (ours(x->originalBase) || ours(x->templateBase))) return true;
			RE::TESForm* f = base->baseTemplateForm;
			for (int k = 0; f && k < 8; ++k) {
				if (ours(f)) return true;
				auto* n = f->As<RE::TESNPC>();
				f = n ? n->baseTemplateForm : nullptr;
			}
			return false;
		}

		// Undead left over from a save (raised in an earlier session, so not on our books): they would be
		// immune to the night truce rules and fight followers forever. They crumble.
		void SweepStrays(RE::PlayerCharacter* a_player, float a_delta)
		{
			static float t = 0;
			if ((t -= a_delta) > 0) {
				return;
			}
			t = 2.0f;
			const bool party = Net::InLobby() || Coop::Client();  // in a party the other players' undead (Skyrim Together's copies) are here too: never ours to crumble
			int        n = 0;
			for (auto& h : RE::ProcessLists::GetSingleton()->highActorHandles) {
				if (party) {
					break;
				}
				// (Noah, 2026-11-23: "the wolf summon spawns a wolf then it disappears after 5 seconds") the Summoner's summons are
				// ours by their base record too: anything conjured, commanded or following you is never a stray
				if (static int told = 0; told < 12) if (auto a = h.get(); a && a.get() != a_player && !g_ours.contains(a->GetFormID()) && (a->GetFormID() >> 24) == 0xFF && !a->IsDisabled()) {
					static std::unordered_set<RE::FormID> said;
					auto* b = a->GetActorBase();
					auto* x = a->extraList.GetByType<RE::ExtraLeveledCreature>();
					if (said.insert(a->GetFormID()).second) ++told, logger::info("stray? {:08X} {} base {:08X} from {:08X} / {:08X} template {:08X} ours {} commanded {} teammate {} ai {}", a->GetFormID(), a->GetName(), b ? b->GetFormID() : 0,
						x && x->originalBase ? x->originalBase->GetFormID() : 0, x && x->templateBase ? x->templateBase->GetFormID() : 0, b && b->baseTemplateForm ? b->baseTemplateForm->GetFormID() : 0, IsOurBase(a.get()), a->IsCommandedActor(), a->IsPlayerTeammate(), a->IsAIEnabled());
				}
				if (auto a = h.get(); a && a.get() != a_player && !g_ours.contains(a->GetFormID()) && IsOurBase(a.get()) && !a->IsDisabled() &&
					!a->IsCommandedActor() && !a->IsPlayerTeammate()) {
					Vanish(a.get());
					++n;
				}
			}
			if (n) {
				logger::info("night: {} undead from an earlier session crumbled", n);
			}
			// (Noah: a dead one hung in the air in daylight) every body of ours near you is on the books to crumble -
			// the ones that died held, flung or frozen, out of the usual count - and none of ours outlives the night
			int late = 0, day = 0;
			const bool dark = IsNight();
			RE::TES::GetSingleton()->ForEachReferenceInRange(a_player, 8000.0f, [&](RE::TESObjectREFR* r) {
				auto* a = r ? r->As<RE::Actor>() : nullptr;
				if (!a || a == a_player || a->IsDisabled()) {
					return RE::BSContainer::ForEachResult::kContinue;
				}
				if (!g_ours.contains(a->GetFormID())) {
					// (Noah: after a load the bodies the freeing's light had felled stayed) a body of ours from before the
					// load is on no one's books: it crumbles
					if (a->IsDead() && IsOurBase(a)) {
						Vanish(a);
						++day;
					}
					return RE::BSContainer::ForEachResult::kContinue;
				}
				const auto h = a->GetHandle();
				if (g_devShown.contains(a->GetFormID())) return RE::BSContainer::ForEachResult::kContinue;   // (foeshow: held to be photographed by day)
				if (!dark && g_phase != Phase::Break && g_phase != Phase::Fighting) {
					Vanish(a);
					++day;
				} else if (a->IsDead() && std::none_of(g_fading.begin(), g_fading.end(), [&](const auto& f) { return f.first == h; })) {
					g_fading.push_back({ h, Settings::CorpseSeconds() });
					++late;
				}
				return RE::BSContainer::ForEachResult::kContinue;
			});
			if (late || day) {
				logger::info("night: {} stray bodies put on the books, {} undead left by day crumbled", late, day);
			}
		}

		struct Protected
		{
			RE::ActorHandle handle;
			bool            wasEssential;
			bool            spared = true;
		};
		std::vector<Protected> g_protected;
		float                  g_protectTimer = 0;

		// Night in a town: from the moment the countdown starts, everyone out in the streets goes indoors (they are taken
		// out of the world, so nothing of the night can hurt them), and walks back out at dawn. Followers, other players
		// and creatures stay. Every player's game does this for itself.
		// ---- (Noah: immersion) the belt lantern, dread, the townsfolk's words and offerings, the dawn's ash ----
		// (Noah: "the belt lantern should be an equipable item like the book for battle mage classes - when unequipped it
		// shouldn't give illumination, when equipped it should"; "a soft, warm light ... within 15 meters") while the Belt
		// Lantern is worn its light is on you: Candlelight's kind of light effect, which the game itself carries with you
		// (the old light, set down and moved after you, lagged a step behind and jumped). Snuffed by Shadow of Nocturnal.
		RE::ObjectRefHandle g_lantern;  // (the old placed light, from a save before: put out)
		void TickLantern(RE::PlayerCharacter* a_player, float a_delta)
		{
			if (auto l = g_lantern.get()) l->Disable(), l->SetDelete(true), g_lantern = {};
			static float wait = 0, sweep = 0;
			if ((wait -= a_delta) > 0) return;  // (a few times a second is plenty)
			wait = 0.5f;
			auto* dh = RE::TESDataHandler::GetSingleton();
			// (a save from before: the old light was saved where it last stood) any of it round you put out, every few seconds
			if ((sweep -= 0.5f) <= 0) {
				sweep = 45.0f;   // (the deep review: an 8000-unit sweep every 5 s for a light only an old save carries - once in a while is plenty)
				if (auto* old = dh->LookupForm<RE::TESObjectLIGH>(gen::kLanternLight, gen::kPlugin); old && RE::TES::GetSingleton()) {
					std::vector<RE::TESObjectREFR*> stray;
					RE::TES::GetSingleton()->ForEachReferenceInRange(a_player, 8000.0f, [&](RE::TESObjectREFR* a_r) {
						if (a_r && a_r->GetBaseObject() == old && !a_r->IsDisabled()) stray.push_back(a_r);
						return RE::BSContainer::ForEachResult::kContinue;
					});
					for (auto* r : stray) r->Disable(), r->SetDelete(true);
					if (!stray.empty()) logger::info("lantern: {} old light(s) put out", stray.size());
				}
			}
			auto* item = dh->LookupForm<RE::TESObjectARMO>(gen::kLanternItem, gen::kPlugin);
			auto* spell = dh->LookupForm<RE::SpellItem>(gen::kLanternSpell, gen::kPlugin);
			auto* fx = dh->LookupForm<RE::EffectSetting>(gen::kLanternEffect, gen::kPlugin);
			auto* mt = a_player->AsMagicTarget();
			if (!item || !spell || !fx || !mt) {
				if (static bool told = false; !told) told = true, logger::warn("lantern: its item, spell or effect not found");
				return;
			}
			// (Noah: "when I sheath my weapons, take them out or swap spells, it sometimes turns off my lantern ... the only way
			// to turn a lantern on or off is by equipping or unequipping it") an equip shuffle drops the worn armour for a
			// moment: the lantern only counts as taken off once it has been off for a second and a half
			static float offFor = 0;
			const bool wornNow = a_player->GetWornArmor(item->GetFormID()) != nullptr;
			offFor = wornNow ? 0.0f : offFor + 0.5f;
			const bool worn = wornNow || (offFor < 1.5f && a_player->GetItemCount(item) > 0);
			const bool want = worn && a_player->Is3DLoaded();
			if (static int was = -1; was != static_cast<int>(want)) {
				was = want;
				logger::info("lantern: {} (worn {})", want ? "lit" : "dark", worn);
			}
			// (an older build's light effect, still on you from a save: off)
			if (mt->HasMagicEffect(fx)) {
				if (auto* list = mt->GetActiveEffectList()) {
					std::vector<RE::ActiveEffect*> off;
					for (auto* ae : *list) if (ae && ae->GetBaseObject() == fx) off.push_back(ae);
					for (auto* ae : off) ae->Dispel(true);
				}
			}
			// (Noah: "the belt lantern isn't producing any light. It should produce light during the daytime and the
			// nighttime, as long as I have it equipped") the light effect never took. Now the lantern's light is hung on
			// you the way a torch's is: a real light, made from the lantern's LIGH (its radius, warmth and brightness), on
			// the body you're seen in (first or third person), at the left hip; taken down when the lantern comes off
			// (Noah: the belt lantern became the Light Orb) its light is carried in the orb over your head (Gun::TickLightOrb);
			// an older build's light hung at the hip is never made again
			Gun::SetLightOrb(want);
		}
		// (Noah: "I also want the magic spell visual effects to be smaller for the player") your spells' projectiles (bolts,
		// storms, clouds, the bursts they carry) are drawn at 60% of their size; each is shrunk once, the moment it is seen
		void ShrinkSpellFx(RE::PlayerCharacter* a_player)
		{
			auto* mgr = RE::Projectile::Manager::GetSingleton();
			if (!mgr) return;
			static std::unordered_set<std::uint32_t> done;
			if (done.size() > 2000) done.clear();
			RE::BSSpinLockGuard g(mgr->projectileLock);
			for (auto* arr : { &mgr->limited, &mgr->unlimited }) {
				for (auto& h : *arr) {
					auto pr = h.get();
					if (!pr) continue;
					auto& rd = pr->GetProjectileRuntimeData();
					if (!rd.spell || rd.shooter.get().get() != a_player) continue;
					auto* o = pr->Get3D();
					if (!o || !done.insert(h.native_handle()).second) continue;
					o->local.scale *= 0.6f;
				}
			}
		}
		// dread: six or more of the dead within 8 m - the screen's edges darken, slowly (really subtle)
		void TickDread(RE::PlayerCharacter* a_player, float a_delta)
		{
			static float now = 0;
			int n = 0;
			if (g_phase == Phase::Fighting) {
				const auto pp = a_player->GetPosition();
				for (auto& s : g_alive) {
					if (auto a = s.handle.get(); a && !a->IsDead() && a->GetPosition().GetDistance(pp) < 700.0f) ++n;
				}
			}
			// (Noah: "I'm not seeing how it's darker") from four of the dead within 10 m, full at nine
			const float want = std::clamp((static_cast<float>(n) - 3.0f) / 6.0f, 0.0f, 1.0f);
			now += (want - now) * std::min(1.0f, a_delta * (want > now ? 1.2f : 0.6f));
			std::scoped_lock l(Hud::Lock());
			Hud::Edit().dread = now;
		}
		// the townsfolk speak: a guard's warning as the countdown begins, thanks at dawn (subtitles)
		RE::Actor* NearestTownsperson(RE::PlayerCharacter* a_player, float a_range, bool a_guard)
		{
			static auto* npcKw = RE::TESForm::LookupByID<RE::BGSKeyword>(0x013794);  // ActorTypeNPC
			RE::Actor* best = nullptr;
			float      bestD = a_range;
			for (auto& h : RE::ProcessLists::GetSingleton()->highActorHandles) {
				auto a = h.get();
				if (!a || a.get() == a_player || a->IsDead() || a->IsDisabled() || a->IsPlayerTeammate() || IsOurs(a.get()) || Party::IsFriend(a.get())) continue;
				auto* race = a->GetRace();
				if (!race || (npcKw && !race->HasKeyword(npcKw)) || a->IsHostileToActor(a_player)) continue;
				const std::string_view nm = a->GetName() ? a->GetName() : "";
				if (nm.empty() || (a_guard && nm.find("Guard") == std::string_view::npos)) continue;
				const float d = a->GetPosition().GetDistance(a_player->GetPosition());
				if (d < bestD) bestD = d, best = a.get();
			}
			return best;
		}
		int Pick(int a_n) { static std::mt19937 rng{ std::random_device{}() }; return std::uniform_int_distribution<int>(0, a_n - 1)(rng); }
		void DuskWords(RE::PlayerCharacter* a_player)
		{
			static constexpr const char* kLines[] = { "Get inside! The dead are rising - bar your doors!", "Curse's waking! Everyone off the streets, now!",
				"To your homes! Shutters closed, and don't open them till dawn!", "They're coming up out of the ground again. Inside, all of you!" };
			if (auto* g = NearestTownsperson(a_player, 4000.0f, true)) Hud::Say(g->GetName(), kLines[Pick(4)], 5.0f);
		}
		void DawnWords(RE::PlayerCharacter* a_player)
		{
			static constexpr const char* kGuard[] = { "By the Nine... you held them off. Thank you.", "Dawn, at last. We owe you, friend.", "You fought them all night? Talos guide you.",
				"The dead are ash again. The city won't forget this." };
			static constexpr const char* kFolk[] = { "Is it over? Gods, it's over...", "I heard you out there all night. Thank you.", "The ash... is that all that's left of them?",
				"We barred the door and prayed. Looks like someone answered." };
			auto* g = NearestTownsperson(a_player, 2500.0f, true);
			const bool guard = g != nullptr;
			if (!g) g = NearestTownsperson(a_player, 2500.0f, false);
			if (g) Hud::Say(g->GetName(), guard ? kGuard[Pick(4)] : kFolk[Pick(4)], 5.0f);
		}
		// the ash of the night's dead: gone by midday
		void TickAsh()
		{
			auto* cal = RE::Calendar::GetSingleton();
			if (g_ashPiles.empty() || !cal) return;
			const float h = cal->GetHour();
			if (g_phase == Phase::Day && (h >= 12.0f && h < DuskHour())) {
				for (auto& r : g_ashPiles) if (auto a = r.get()) a->Disable(), a->SetDelete(true);
				logger::info("ash: the night's ash blown away by midday ({})", g_ashPiles.size());
				g_ashPiles.clear();
			}
		}
		// (Noah: "a freed city: its people leave offerings") once a day, the first time you come to a freed city's altar by
		// day, its people have left something for you there
		std::array<int, 16> g_offeredDay = [] { std::array<int, 16> a{}; a.fill(-1); return a; }();
		void TickOfferings(RE::PlayerCharacter* a_player)
		{
			auto* cal = RE::Calendar::GetSingleton();
			if (!cal || g_phase != Phase::Day || Coop::Client()) return;
			const int day = static_cast<int>(cal->GetDaysPassed());
			for (int t = 0; t < static_cast<int>(gen::kTowns.size()) && t < 16; ++t) {
				if (!Curse::Freed(t) || g_offeredDay[t] == day) continue;
				auto* altar = Shops::Placed(t, 0);
				if (!altar || altar->GetPosition().GetDistance(a_player->GetPosition()) > 600.0f) continue;
				g_offeredDay[t] = day;
				const int essence = 250 + 50 * Difficulty::Freed();
				Points::Add(essence);
				if (auto* gold = RE::TESForm::LookupByID<RE::TESBoundObject>(0x0000000F)) a_player->AddObjectToContainer(gold, nullptr, 100, nullptr);
				Forms::Play(gen::Sound::quest_step);
				Hud::Banner(fmt::format("The people of {} left an offering at their altar: {} Cursed Essence and 100 gold", gen::kTowns[t], essence), 5.0f);
				if (auto* g = NearestTownsperson(a_player, 1500.0f, false)) Hud::Say(g->GetName(), "We leave what we can at the altar. It's the least we owe you.", 5.0f);
			}
		}
		std::vector<std::pair<RE::ObjectRefHandle, float>> g_fading;  // townsfolk leaving at dusk: seconds till they fade from sight
		void FadeShow(RE::TESObjectREFR* a_ref, bool a_show)
		{
			auto* vm = RE::BSScript::Internal::VirtualMachine::GetSingleton();
			if (!vm || !a_ref) {
				if (a_ref) a_show ? a_ref->Enable(false) : a_ref->Disable();
				return;
			}
			const auto hd = vm->GetObjectHandlePolicy()->GetHandleForObject(a_ref->GetFormType(), a_ref);
			RE::BSTSmartPointer<RE::BSScript::IStackCallbackFunctor> none;
			vm->DispatchMethodCall(hd, "ObjectReference", a_show ? "Enable" : "Disable", RE::MakeFunctionArguments(true), none);  // (fading)
		}
		std::vector<RE::ObjectRefHandle> g_sheltered;
		bool  g_shelterOn = false;   // (the night's shelter under way)
		// (Noah: "people hurrying indoors, a door shuts" - "Build real run-home") at dusk the townsfolk near you run to the
		// nearest house door and go in through it; those with no door near them still fade
		struct Runner
		{
			RE::ObjectRefHandle who, door;
			float               t = 0.0f;
			bool                in = false;
		};
		std::vector<Runner> g_runners;
		RE::TESObjectREFR* NearestDoor(RE::Actor* a_who)
		{
			RE::TESObjectREFR* best = nullptr;
			float              bestD = 4000.0f;
			RE::TES::GetSingleton()->ForEachReferenceInRange(a_who, 4000.0f, [&](RE::TESObjectREFR* r) {
				if (!r || r->IsDisabled() || !r->GetBaseObject() || r->GetBaseObject()->GetFormType() != RE::FormType::Door ||
					!r->extraList.HasType(RE::ExtraDataType::kTeleport)) return RE::BSContainer::ForEachResult::kContinue;
				const float d = r->GetPosition().GetDistance(a_who->GetPosition());
				if (d < bestD) bestD = d, best = r;
				return RE::BSContainer::ForEachResult::kContinue;
			});
			return best;
		}
		void RunHome(RE::Actor* a_who, RE::TESObjectREFR* a_door)
		{
			auto* vm = RE::BSScript::Internal::VirtualMachine::GetSingleton();
			if (!vm) return;
			const auto hd = vm->GetObjectHandlePolicy()->GetHandleForObject(a_who->GetFormType(), a_who);
			RE::BSTSmartPointer<RE::BSScript::IStackCallbackFunctor> none;
			vm->DispatchMethodCall(hd, "Actor", "PathToReference", RE::MakeFunctionArguments(static_cast<RE::TESObjectREFR*>(a_door), 1.0f), none);
		}
		void TickRunners(float a_delta)
		{
			for (auto it = g_runners.begin(); it != g_runners.end();) {
				auto a = it->who.get();
				auto d = it->door.get();
				it->t += a_delta;
				if (!a || a->IsDisabled() || a->IsDead() || !d) { it = g_runners.erase(it); continue; }
				auto* actor = a->As<RE::Actor>();
				const bool there = a->GetPosition().GetDistance(d->GetPosition()) < 190.0f;
				if (there && !it->in) {
					it->in = true, it->t = 0.0f;
					// (Noah, Dec 14, F4: a crash talking to an NPC - Crash Logger: Gerdur in Riverwood, her path's cell gone, inside Skyrim's path
					// manager) a townsperson sent through a load door by our hand mid-path left her path pointing at a cell she'd left. At the
					// door now she steps out of sight there (as the faders do) and comes back at dawn with the rest - no door is worked for her
					FadeShow(a.get(), false);
					g_sheltered.push_back(a->CreateRefHandle());
					static int told = 0;
					if (told++ < 20) logger::info("shelter: {} reached a door - gone in", a->GetName());
				} else if ((it->in && it->t > 1.5f && a->GetParentCell() && !a->GetParentCell()->IsInteriorCell()) || (!it->in && it->t > 16.0f)) {
					FadeShow(a.get(), false);   // (still out: the door didn't take them, or they never reached it)
					it = g_runners.erase(it);
					continue;
				} else if (!it->in && actor && std::fmod(it->t, 3.0f) < a_delta) {
					RunHome(actor, d.get());   // (kept running: a package may have taken them back)
				}
				if (it->in && it->t > 1.5f) { it = g_runners.erase(it); continue; }
				++it;
			}
		}
		float g_duskFade = 0.0f;           // (its first seconds: those already out fade; later comers vanish at once)
		// (Noah, Dec 14, F5: NPCs "repeating ... 'you'll pay for that' or 'what was that?'" - "just make them ignore the night enemies so they
		// aren't in combat") through a night every NPC who isn't against you, isn't yours and isn't the dead is made unaggressive and helps
		// nobody (Skyrim's own aggression and assistance), so it never picks the dead as a fight to start or to join; at dawn - or the moment
		// the night is over - each is given back its own (read from its record, so a save made mid-night loses nothing)
		std::unordered_set<RE::FormID> g_calmed;
		void CalmRestore(RE::Actor* a)
		{
			auto* base = a ? a->GetActorBase() : nullptr;
			if (!base) return;
			const auto& d = base->aiData;
			a->AsActorValueOwner()->SetActorValue(RE::ActorValue::kAggression, static_cast<float>(d.aggression1 | (d.aggression2 << 1)));
			a->AsActorValueOwner()->SetActorValue(RE::ActorValue::kAssistance, static_cast<float>(d.assistance1 | (d.assistance2 << 1)));
		}
		void TickCalm(RE::PlayerCharacter* a_player, float a_delta)
		{
			static float scan = 0;
			if ((scan -= a_delta) > 0) return;
			scan = 0.5f;
			const bool night = g_phase == Phase::Break || g_phase == Phase::Fighting;
			if (!night) {
				if (!g_calmed.empty()) {
					for (const auto id : g_calmed) if (auto* a = RE::TESForm::LookupByID<RE::Actor>(id)) CalmRestore(a);
					logger::info("calm: {} townsfolk given back their own aggression", g_calmed.size());
					g_calmed.clear();
				}
				return;
			}
			for (auto& h : RE::ProcessLists::GetSingleton()->highActorHandles) {
				auto npc = h.get();
				if (!npc || npc.get() == a_player || IsOurs(npc.get()) || npc->IsDead() || Director::PlayerSide(npc.get(), a_player) || npc->IsHostileToActor(a_player)) continue;
				if (g_calmed.insert(npc->GetFormID()).second) {
					npc->AsActorValueOwner()->SetActorValue(RE::ActorValue::kAggression, 0.0f);
					npc->AsActorValueOwner()->SetActorValue(RE::ActorValue::kAssistance, 0.0f);
				}
				if (npc->IsInCombat()) {
					auto tgt = npc->GetActorRuntimeData().currentCombatTarget.get();
					if (tgt && IsOurs(tgt.get())) EndCombat(npc);
				}
			}
		}
		void TickShelter(RE::PlayerCharacter* a_player, float a_delta)
		{
			static float scan = 0;
			const bool   night = (g_phase == Phase::Break || g_phase == Phase::Fighting) && Settings::Shelter();
			static bool wasNight = false;
			static float dawnTalk = -1;
			if (night && !wasNight) DuskWords(a_player);
			wasNight = night;
			if (dawnTalk > 0 && (dawnTalk -= a_delta) <= 0) DawnWords(a_player);
			// (Noah: "the NPCs respawning delayed by like 15 seconds after a night has been completed - I killed the last zombie
			// and my lingering spell was hurting NPCs because they spawned in instantly") they wait 15 s after the night ends
			static float backIn = 0;
			if (night) backIn = 15.0f;
			else if (backIn > 0) backIn -= a_delta;
			if (!night && backIn > 0) return;
			if (!night) {
				g_shelterOn = false;
				if (!g_sheltered.empty()) {
					for (auto& h : g_sheltered) {
						if (auto r = h.get(); r && r->IsDisabled()) {
							// (a summoned creature sent indoors by an older build is let go, never walked back out masterless)
							if (auto* ra = r->As<RE::Actor>(); ra && ra->GetActorBase() && ra->GetActorBase()->IsSummonable()) {
								r->SetDelete(true);
								continue;
							}
							FadeShow(r.get(), true);  // (they step back out, fading in)
						}
					}
					logger::info("shelter: dawn, {} townsfolk back out", g_sheltered.size());
					g_sheltered.clear();
					dawnTalk = 4.0f;
				}
				g_fading.clear();
				g_runners.clear();
				return;
			}
			TickRunners(a_delta);
			// (Noah: townsfolk who live through it) those already told to go in fade out one by one, not all at once
			for (auto& f : g_fading) {
				if (f.second > -50.0f && (f.second -= a_delta) <= 0) {
					f.second = -60.0f;  // (faded; checked again in 4 s)
					if (auto r = f.first.get(); r && !r->IsDisabled()) FadeShow(r.get(), false);
				} else if (f.second <= -60.0f && f.second > -90.0f && (f.second -= a_delta) <= -64.0f) {
					f.second = -99.0f;
					// (Noah: "the guards didn't disappear when the night started - they kept walking around") one the fade
					// didn't take (Whiterun's guards) is taken out at once
					if (auto r = f.first.get(); r && !r->IsDisabled()) {
						r->Disable();
						if (static int told = 0; told++ < 20) logger::info("shelter: {} hadn't gone in - taken in now", r->GetName());
					}
				}
			}
			if (!g_shelterOn) g_duskFade = 12.0f;
			g_shelterOn = true;
			g_duskFade = std::max(0.0f, g_duskFade - a_delta);
			if ((scan -= a_delta) > 0) {
				return;
			}
			scan = 0.25f;
			static auto* npcKw = RE::TESForm::LookupByID<RE::BGSKeyword>(0x013794);  // ActorTypeNPC
			auto inTown = [](RE::Actor* a) {
				auto* cell = a->GetParentCell();
				if (!cell || cell->IsInteriorCell()) {
					return false;
				}
				auto* loc = a->GetCurrentLocation();
				for (int up = 0; loc && up < 4; ++up, loc = loc->parentLoc) {
					if (loc->HasKeywordString("LocTypeCity") || loc->HasKeywordString("LocTypeTown") || loc->HasKeywordString("LocTypeSettlement")) {
						return true;
					}
				}
				return false;
			};
			int n = 0;
			// (Noah, filming at Whiterun's gate: "The NPCs just disappeared ... they didn't try to run into the house") in the free
			// camera, near means near what you are looking from - your body may stand far back down the road - and the near
			// ones run for a door up to 40 m off
			RE::NiPoint3 eye = a_player->GetPosition();
			if (auto* pcam = RE::PlayerCamera::GetSingleton(); pcam && pcam->IsInFreeCameraMode() && pcam->cameraRoot) eye = pcam->cameraRoot->world.translate;
			int ran = 0, faded = 0, gone = 0;
			for (auto& h : RE::ProcessLists::GetSingleton()->highActorHandles) {
				auto a = h.get();
				if (!a || a.get() == a_player || a->IsDead() || a->IsDisabled() || a->IsPlayerTeammate() || IsOurs(a.get()) || Party::IsFriend(a.get()) ||
					a->IsCommandedActor() || (a->GetActorBase() && a->GetActorBase()->IsSummonable()) || Classes::IsOwnSummon(a.get()) || Director::PlayerSide(a.get(), a_player)) {
					// (Noah: "random Dremora spawn at the Echo Altar at dawn and attack me" - your own Conjure Dremora, a person
					// in town, was sent indoors for the night the moment it came, and walked back out at dawn its own master)
					continue;
				}
				auto* race = a->GetRace();
				// (Noah: "I can still hear NPC's talking during a night and i can sometimes see them when they walk into the city or
				// outside of a building") anyone near you is taken in too - on the road into town, just out of a door - not only
				// those standing inside a town's bounds
				const bool nearYou = a->GetParentCell() && !a->GetParentCell()->IsInteriorCell() && (a->GetPosition().GetDistance(a_player->GetPosition()) < 8000.0f || a->GetPosition().GetDistance(eye) < 8000.0f);
				if (!race || (npcKw && !race->HasKeyword(npcKw)) || a->IsHostileToActor(a_player) || (!inTown(a.get()) && !nearYou)) {
					if (const char* nm = a->GetName(); nm && std::string_view(nm).find("Guard") != std::string_view::npos) {
						static int told = 0;
						if (told++ < 12) logger::info("shelter: {} {:08X} stays out (race {}, hostile {}, in town {})", nm, a->GetFormID(), race && (!npcKw || race->HasKeyword(npcKw)), a->IsHostileToActor(a_player), inTown(a.get()));
					}
					continue;
				}
				EndCombat(a);
				// (the near ones hurry off and fade from sight over a few seconds as night falls; the far ones - and anyone who turns
				// up once the night is under way - are simply gone, silent)
				if (g_duskFade > 0.0f && std::min(a->GetPosition().GetDistance(a_player->GetPosition()), a->GetPosition().GetDistance(eye)) < 5000.0f) {
					if (std::any_of(g_runners.begin(), g_runners.end(), [&](const Runner& r) { return r.who.get().get() == a.get(); })) continue;
					if (auto* door = std::none_of(g_fading.begin(), g_fading.end(), [&](const auto& f) { return f.first.get().get() == a.get(); }) ? NearestDoor(a.get()) : nullptr) {
						g_runners.push_back({ a->CreateRefHandle(), door->CreateRefHandle(), 0.0f, false });
						RunHome(a.get(), door);
						++n, ++ran;
						continue;
					}
					if (std::none_of(g_fading.begin(), g_fading.end(), [&](const auto& f) { return f.first.get().get() == a.get(); })) {
						g_fading.push_back({ a->CreateRefHandle(), 1.0f + 6.0f * static_cast<float>(Pick(100)) / 100.0f });
						g_sheltered.push_back(a->CreateRefHandle());
						++n, ++faded;
						if (static int told = 0; told++ < 20) logger::info("shelter: {} has no door within 40 m - fades", a->GetName());
					}
					continue;
				}
				a->Disable();
				g_sheltered.push_back(a->CreateRefHandle());
				++n, ++gone;
			}
			if (n) {
				logger::info("shelter: {} townsfolk went indoors for the night ({} ran for a door, {} fade, {} far off gone at once)", n, ran, faded, gone);
			}
		}

		bool IsPerson(RE::Actor* a)
		{
			static auto* npcKw = RE::TESForm::LookupByID<RE::BGSKeyword>(0x013794);  // ActorTypeNPC
			auto*        race = a ? a->GetRace() : nullptr;
			return race && npcKw && race->HasKeyword(npcKw);
		}
		bool Spareable(RE::Actor* a, RE::PlayerCharacter* a_player)
		{
			if (a->IsPlayerTeammate() || Party::IsFriend(a)) {
				return true;
			}
			return IsPerson(a) && !a->IsHostileToActor(a_player) && a->AsActorValueOwner()->GetActorValue(RE::ActorValue::kAggression) < 2.0f;
		}

		void TickTruce(RE::PlayerCharacter* a_player, float a_delta)
		{
			if ((g_protectTimer -= a_delta) > 0) {
				return;
			}
			g_protectTimer = 0.2f;
			const bool night = IsNight();
			if (!night) {
				for (auto& p : g_protected) {
					if (auto a = p.handle.get(); a && p.spared && !p.wasEssential) {
						a->GetActorRuntimeData().boolFlags.reset(RE::Actor::BOOL_FLAGS::kEssential);
					}
				}
				g_protected.clear();
				return;
			}
			for (auto& h : RE::ProcessLists::GetSingleton()->highActorHandles) {
				auto a = h.get();
				if (!a || a.get() == a_player || a->IsDead() || g_ours.contains(a->GetFormID()) || IsOurBase(a.get())) {
					continue;
				}
				auto it = std::find_if(g_protected.begin(), g_protected.end(), [&](const Protected& p) { return p.handle.get() == a; });
				if (it == g_protected.end()) {
					// Townsfolk, followers and anyone friendly are spared for the night; Skyrim's own monsters and
					// bandits that are out for you stay fair game.
					const bool ess = a->GetActorRuntimeData().boolFlags.all(RE::Actor::BOOL_FLAGS::kEssential);
					g_protected.push_back({ a->GetHandle(), ess, false });
					it = std::prev(g_protected.end());
				}
				// Townsfolk, followers and friends are spared for the night; Skyrim's own monsters, predators and bandits
				// that are out for you stay fair game (Noah: wolves and the like were spared - they aren't faction-hostile,
				// only aggressive - and so never fought or took damage). Looked at again every pass.
				const bool spare = Spareable(a.get(), a_player);
				if (spare != it->spared) {
					it->spared = spare;
					if (spare) {
						a->GetActorRuntimeData().boolFlags.set(RE::Actor::BOOL_FLAGS::kEssential);
					} else if (!it->wasEssential) {
						a->GetActorRuntimeData().boolFlags.reset(RE::Actor::BOOL_FLAGS::kEssential);
					}
				}
				if (!it->spared) {
					continue;
				}
				auto*       av = a->AsActorValueOwner();
				const float missing = av->GetPermanentActorValue(RE::ActorValue::kHealth) - av->GetActorValue(RE::ActorValue::kHealth);
				if (missing > 0) {
					av->RestoreActorValue(RE::ActorValue::kHealth, missing);
				}
				if (a->IsInCombat()) {
					auto tgt = a->GetActorRuntimeData().currentCombatTarget.get();
					if (tgt && tgt.get() == a_player) {
						EndCombat(a);  // a stray shot doesn't start a fight at night
					}
				}
			}
		}

		// (Noah: Skyrim's creatures and ours never fight each other - they only go for players) Any fight between two
		// actors where neither side is a player, a follower, a party member or a wonder's summon, and either side is a
		// creature (not a person) or one of our undead, is dropped; our own undead are sent back after the player by the
		// chase loop. Followers and summons still fight anything that comes for the players.
		bool PlayerSide(RE::Actor* a, RE::PlayerCharacter* a_player)
		{
			// (Noah: "my summons were ignoring the Curse's enemies") a summon of yours is on your side: its fights are kept
			if (a && a->IsCommandedActor()) {
				if (auto c = a->GetCommandingActor(); c && (c.get() == a_player || Party::IsFriend(c.get()))) return true;
			}
			return a && (a == a_player || a->IsPlayerTeammate() || Party::IsFriend(a) || Echo::IsAlly(a) || Classes::IsOwnSummon(a));
		}
		void TickPeace(RE::PlayerCharacter* a_player, float a_delta)
		{
			// (Noah: the game crashed the moment Whiterun was freed) never while the night turns over - the dead crumbling,
			// the townsfolk walking back out - nor on anything half gone; each fighter looked at once in a while, and only
			// told to stop (it finds the player again by itself)
			static Phase   lastPhase = g_phase;
			static float   settle = 0, t = 0;
			static std::unordered_map<RE::FormID, float> recent;
			if (g_phase != lastPhase) {
				lastPhase = g_phase, settle = 6.0f;
			}
			if (!g_lifted.empty()) {
				settle = std::max(settle, 4.0f);
			}
			if ((settle -= a_delta) > 0 || (t -= a_delta) > 0) {
				return;
			}
			t = 0.5f;
			for (auto it = recent.begin(); it != recent.end();) {
				it = (it->second -= 0.5f) <= 0 ? recent.erase(it) : std::next(it);
			}
			auto alive = [](RE::Actor* x) { return x && !x->IsDead() && !x->IsDisabled() && !x->IsDeleted() && x->Is3DLoaded() && x->GetParentCell(); };
			int n = 0;
			for (auto& h : RE::ProcessLists::GetSingleton()->highActorHandles) {
				auto a = h.get();
				if (!alive(a.get()) || a.get() == a_player || !a->IsInCombat() || PlayerSide(a.get(), a_player) || recent.contains(a->GetFormID())) {
					continue;
				}
				auto tgt = a->GetActorRuntimeData().currentCombatTarget.get();
				if (!alive(tgt.get()) || PlayerSide(tgt.get(), a_player)) {
					continue;
				}
				const bool monsters = !IsPerson(a.get()) || !IsPerson(tgt.get()) || IsOurs(a.get()) || IsOurs(tgt.get()) || IsOurBase(a.get()) || IsOurBase(tgt.get());
				if (!monsters) {
					continue;  // people against people (guards and bandits) are Skyrim's own business
				}
				recent[a->GetFormID()] = 3.0f;
				EndCombat(a);
				if (++n >= 6) {
					break;  // (a few a pass)
				}
			}
			if (static int said = 0; n && said++ < 20) {
				logger::info("peace: {} creature fights dropped (only players are fair game)", n);
			}
		}

		RE::TESFaction* UndeadFactionForm() { return RE::TESDataHandler::GetSingleton()->LookupForm<RE::TESFaction>(gen::kUndeadFaction, gen::kPlugin); }
		void Frenzy(RE::Actor* a_actor, float a_seconds)
		{
			for (auto& s : g_alive) {
				if (auto a = s.handle.get(); a && a.get() == a_actor && !a->IsDead()) {
					if (s.frenzy <= 0) {
						if (auto* fac = UndeadFaction()) {
							a->RemoveFromFaction(fac);
						}
					}
					s.frenzy = a_seconds;
					s.tear = 0.2f;
				}
			}
		}

		bool IsFoe(RE::Actor* a)
		{
			auto* p = RE::PlayerCharacter::GetSingleton();
			if (!a || !p || a == p || a->IsDead() || a->IsPlayerTeammate() || Party::IsFriend(a) || Echo::IsAlly(a)) {
				return false;
			}
			if (IsRoundUndead(a)) {
				return true;
			}
			if (IsNight() && IsSpared(a)) {
				return false;
			}
			if (a->IsHostileToActor(p)) {
				return true;
			}
			if (a->IsInCombat()) {
				if (auto t = a->GetActorRuntimeData().currentCombatTarget.get(); t && t.get() == p) {
					return true;
				}
			}
			return !IsPerson(a) && a->AsActorValueOwner()->GetActorValue(RE::ActorValue::kAggression) >= 1.0f;  // predators and monsters
		}

		bool IsSpared(RE::Actor* a_actor)
		{
			return a_actor && std::any_of(g_protected.begin(), g_protected.end(), [&](const Protected& p) { return p.spared && p.handle.get().get() == a_actor; });
		}

		// Shorter days and nights (sheet: rounds.cycleMinutes): Skyrim's TimeScale global.
		void TickClock(float a_delta)
		{
			static float t = 0;
			if ((t -= a_delta) > 0) {
				return;
			}
			t = 5.0f;
			if (g_restRunning) return;   // (a wait is running the clock fast)
			static auto* ts = RE::TESForm::LookupByID<RE::TESGlobal>(0x3A);  // TimeScale
			// (Noah: 18 minutes of day; the night lasts as long as its waves) the day's hours (05:36-20:00, 14.4 of the 24)
			// pass in dayMinutes: 48 (whole numbers: Skyrim Together's server runs the same). While the night is fought
			// the clock all but stops (1) and PaceNight moves it with the waves cleared; a night with no fighting (a freed
			// city, before the intro) passes at 38, about 15 minutes. In a friend's party the shared clock keeps its pace.
			const float dayHours = std::fmod(DuskHour() - DawnHour() + 24.0f, 24.0f);
			float       want = std::round(dayHours * 60.0f / gen::kDayMinutes);
			if (IsNight() && !Coop::Client()) {
				// (Noah: the night passes by - about ten minutes - and pauses just before dawn until its last wave is down,
				// then the morning comes) near dawn while waves remain the clock all but stops (HoldNight keeps it there)
				auto* pl  = RE::PlayerCharacter::GetSingleton();
				auto* cal = RE::Calendar::GetSingleton();
				const float nightHours = std::fmod(DawnHour() - DuskHour() + 24.0f, 24.0f);
				const float left = cal ? std::fmod(DawnHour() - cal->GetHour() + 24.0f, 24.0f) : 12.0f;
				const bool  fighting = (g_phase == Phase::Fighting || g_phase == Phase::Break) && !g_nightCleared && !(pl && Curse::SafeHere(pl));
				want = fighting && left < 0.4f ? 1.0f : std::round(nightHours * 60.0f / kNightMinutes);
			}
			if (ts && std::abs(ts->value - want) > 0.01f) {
				logger::info("clock: timescale {:.1f} -> {:.1f} (a full day in {:.0f} minutes)", ts->value, want, gen::kCycleMinutes);
				ts->value = want;
			}
		}


		// (Noah: "I will pick all the spawn points per city ... I will fire an arrow where I want each one to be") scout mode:
		// you fly where you look and nothing hurts you; no undead rise and the night stands still; every arrow of yours that
		// comes to rest is a spawn point for the city you are in - a beam of light stands on it, and it is written to
		// SKSE/CurseOfAlduin-spawnpoints.txt. An arrow landing on a beam already there takes that point away again.
		// (Noah: "remove the scout mode so players can't use it - we can add it again later") off: no MCM page, no F10.
		// Set true (and put the MCM page back in tools/mcm.py) to lay out spawn points again.
		constexpr bool kScoutAvailable = false;
		struct ScoutMk
		{
			int                 town;
			RE::NiPoint3        p;
			RE::ObjectRefHandle beam;
		};
		std::vector<ScoutMk> g_marks;
		bool                 g_scoutOn = false, g_marksLoaded = false;
		bool                 g_devFly = false;   // (Noah: "give me flight super speed" for placing the Tablet) the scout's flight alone
		RE::NiPoint3         g_hover{};  // (scout flight) where you hang in the air
		struct ScoutArrow
		{
			RE::NiPoint3 last;
			float        still = 0;
			bool         marked = false, seen = true, moved = false;
		};
		std::unordered_map<std::uint32_t, ScoutArrow> g_scoutArrows;
		std::filesystem::path ScoutFile()
		{
			const auto d = SKSE::log::log_directory();
			return (d ? *d : std::filesystem::path{}) / "CurseOfAlduin-spawnpoints.txt";
		}
		std::string TownName(int t) { return t >= 0 && t < static_cast<int>(gen::kTowns.size()) ? std::string(gen::kTowns[t]) : std::string("Wilds"); }
		void SaveMarks()
		{
			std::ofstream out(ScoutFile(), std::ios::trunc);
			out << "# town x y z - spawn points marked in scout mode\n";
			for (const auto& m : g_marks) out << fmt::format("{} {:.0f} {:.0f} {:.0f}\n", TownName(m.town), m.p.x, m.p.y, m.p.z);
		}
		void LoadMarks()
		{
			g_marksLoaded = true;
			std::ifstream in(ScoutFile());
			std::string   line;
			while (std::getline(in, line)) {
				if (line.empty() || line[0] == '#') continue;
				std::istringstream ls(line);
				std::string        town;
				RE::NiPoint3       p;
				if (!(ls >> town >> p.x >> p.y >> p.z)) continue;
				int t = -1;
				for (int i = 0; i < static_cast<int>(gen::kTowns.size()); ++i) if (gen::kTowns[i] == town) t = i;
				g_marks.push_back({ t, p, {} });
			}
			logger::info("scout: {} spawn points read back", g_marks.size());
		}
		RE::TESBoundObject* ScoutBeamForm()
		{
			for (const auto& d : gen::kDress) {
				if (d.object == 0 && !d.light && d.z == 250.0f) return  /* (the freed beam) */ RE::TESDataHandler::GetSingleton()->LookupForm<RE::TESBoundObject>(d.formId, gen::kPlugin);
			}
			return nullptr;
		}
		void DropBeam(ScoutMk& m)
		{
			if (auto b = m.beam.get()) {
				b->Disable();
				b->SetDelete(true);
			}
			m.beam = {};
		}
		void ScoutConsole(const std::string& a_cmd)
		{
			if (auto* factory = RE::IFormFactory::GetConcreteFormFactoryByType<RE::Script>()) {
				if (auto* script = factory->Create()) {
					script->SetCommand(a_cmd);
					script->CompileAndRun(RE::PlayerCharacter::GetSingleton());
					delete script;
				}
			}
		}
		void ScoutBeams(RE::PlayerCharacter* a_player)
		{
			auto* form = ScoutBeamForm();
			for (auto& m : g_marks) {
				const bool close = m.p.GetDistance(a_player->GetPosition()) < 9000.0f;
				if (close && !m.beam.get() && form) {
					if (auto b = a_player->PlaceObjectAtMe(form, false)) {
						b->SetPosition(m.p);
						m.beam = b->CreateRefHandle();
					}
				} else if (!close && m.beam.get()) {
					DropBeam(m);
				}
			}
		}
		bool TickScout(RE::PlayerCharacter* a_player, float a_delta);
		void SetDevFly(bool a_on)
		{
			auto* p = RE::PlayerCharacter::GetSingleton();
			if (!p || a_on == g_devFly) return;
			g_devFly = a_on;
			g_hover = p->GetPosition() + RE::NiPoint3{ 0, 0, 40.0f };
			if (!a_on) if (auto* ctrl = p->GetCharController()) ctrl->gravity = 1.0f;
			logger::info("dev: fly {}", a_on ? "on" : "off");
		}
		bool TickScout(RE::PlayerCharacter* a_player, float a_delta)
		{
			const bool want = kScoutAvailable && Settings::Scout() && Save::Flag(Save::kFlagStarted);
			auto*      av = a_player->AsActorValueOwner();
			if (want != g_scoutOn) {
				g_scoutOn = want;
				if (want) {
					if (!RE::PlayerCharacter::IsGodMode()) ScoutConsole("tgm");
					av->ModActorValue(RE::ACTOR_VALUE_MODIFIER::kTemporary, RE::ActorValue::kSpeedMult, 200.0f);
					g_hover = a_player->GetPosition() + RE::NiPoint3{ 0, 0, 40.0f };
					// (Noah: "only really fast movement speed") the arrows already lying about are not marks: only ones shot now
					if (auto* mgr = RE::Projectile::Manager::GetSingleton()) {
						RE::BSSpinLockGuard lock(mgr->projectileLock);
						for (auto* list : { &mgr->limited, &mgr->unlimited, &mgr->pending }) {
							for (auto& h : *list) {
								if (auto pr = h.get(); pr && pr->GetFormType() == RE::FormType::ProjectileArrow) g_scoutArrows[pr->GetFormID()] = ScoutArrow{ pr->GetPosition(), 0, true };
							}
						}
					}
					av->ModActorValue(RE::ACTOR_VALUE_MODIFIER::kTemporary, RE::ActorValue::kCarryWeight, 0.1f), av->ModActorValue(RE::ACTOR_VALUE_MODIFIER::kTemporary, RE::ActorValue::kCarryWeight, -0.1f);  // (so the new speed takes)
					for (auto& z : g_alive) {
						if (auto a = z.handle.get(); a && !a->IsDead()) Vanish(a.get());
					}
					g_alive.clear();
					EndRisers();
					auto* dh = RE::TESDataHandler::GetSingleton();
					if (auto* bow = RE::TESForm::LookupByID<RE::TESBoundObject>(0x00013985); bow && a_player->GetItemCount(bow) == 0) a_player->AddObjectToContainer(bow, nullptr, 1, nullptr);
					if (auto* arrows = RE::TESForm::LookupByID<RE::TESBoundObject>(0x0001397D)) a_player->AddObjectToContainer(arrows, nullptr, 100, nullptr);
					(void)dh;
					if (!g_marksLoaded) LoadMarks();
					for (int t = 0; t < static_cast<int>(gen::kTowns.size()); ++t) {
						RE::NiPoint3       c;
						float              yaw = 0;
						RE::TESWorldSpace* ws = nullptr;
						if (Shops::StandFrame(t, c, yaw, ws)) logger::info("scout: the Echo Altar of {} stands at ({:.0f}, {:.0f}, {:.0f}) facing {:.0f} deg", TownName(t), c.x, c.y, c.z, yaw * 57.2958f);
					}
					Hud::Banner("SCOUT MODE - fly where you look - arrows or B mark spawn points - N moves the altar here", 6.0f);
					logger::info("scout: on");
				} else {
					if (RE::PlayerCharacter::IsGodMode()) ScoutConsole("tgm");
					av->ModActorValue(RE::ACTOR_VALUE_MODIFIER::kTemporary, RE::ActorValue::kSpeedMult, -200.0f);
					if (auto* ctrl = a_player->GetCharController()) ctrl->gravity = 1.0f;
					av->ModActorValue(RE::ACTOR_VALUE_MODIFIER::kTemporary, RE::ActorValue::kCarryWeight, 0.1f), av->ModActorValue(RE::ACTOR_VALUE_MODIFIER::kTemporary, RE::ActorValue::kCarryWeight, -0.1f);
					for (auto& m : g_marks) DropBeam(m);
					g_scoutArrows.clear();
					Hud::Banner("SCOUT MODE OFF", 2.5f);
					logger::info("scout: off");
				}
			}
			// (Noah: "make my movement speed even faster when using the test kit") on the ground too: three and a half times your
			// pace while the dev flight is on - taken off with it (and off a save that kept it)
			{
				static bool boosted = false, checked = false;
				constexpr float kBoost = 250.0f;
				if (g_devFly && !boosted) {
					av->ModActorValue(RE::ACTOR_VALUE_MODIFIER::kTemporary, RE::ActorValue::kSpeedMult, kBoost);
					av->ModActorValue(RE::ACTOR_VALUE_MODIFIER::kTemporary, RE::ActorValue::kCarryWeight, 0.1f), av->ModActorValue(RE::ACTOR_VALUE_MODIFIER::kTemporary, RE::ActorValue::kCarryWeight, -0.1f);
					boosted = true, checked = true;
				} else if (!g_devFly && (boosted || !checked)) {
					const float m = a_player->GetActorValueModifier(RE::ACTOR_VALUE_MODIFIER::kTemporary, RE::ActorValue::kSpeedMult);
					if (boosted || m >= kBoost - 1.0f) {
						av->ModActorValue(RE::ACTOR_VALUE_MODIFIER::kTemporary, RE::ActorValue::kSpeedMult, -kBoost);
						av->ModActorValue(RE::ACTOR_VALUE_MODIFIER::kTemporary, RE::ActorValue::kCarryWeight, 0.1f), av->ModActorValue(RE::ACTOR_VALUE_MODIFIER::kTemporary, RE::ActorValue::kCarryWeight, -0.1f);
					}
					boosted = false, checked = true;
				}
			}
			if (!g_scoutOn && !g_devFly) return false;
			if (g_scoutOn) TickPurge(a_delta);
			// flight: moving, you go where you look - up and down too - fast (sprint: faster); let go high up and you hang
			// there; let go near the ground and you come down onto it, on your feet (Noah: "stuck in the falling animation":
			// a bow can't be drawn in the air - B marks from up there instead)
			{
				auto* ui = RE::UI::GetSingleton();
				const bool paused = ui && ui->GameIsPaused();
				auto*      ctrl = a_player->GetCharController();
				if (a_player->GetPosition().GetDistance(g_hover) > 400.0f) g_hover = a_player->GetPosition();  // (a door, a load: start from there)
				RE::NiPoint2 in{};
				if (auto* pc = RE::PlayerControls::GetSingleton()) in = pc->data.moveInputVec;
				const bool moving = std::abs(in.x) + std::abs(in.y) > 0.05f;
				float      ground = g_hover.z - 5000.0f;
				if (const auto top = WalkTop(a_player->GetParentCell(), g_hover, 40.0f)) ground = *top;
				static bool landed = true;
				if (!paused) {
					if (moving) {
						const float yaw = a_player->data.angle.z, pitch = a_player->data.angle.x;
						const RE::NiPoint3 fwd{ std::sin(yaw) * std::cos(pitch), std::cos(yaw) * std::cos(pitch), -std::sin(pitch) };
						const RE::NiPoint3 right{ std::cos(yaw), -std::sin(yaw), 0.0f };
						const float speed = a_player->AsActorState()->IsSprinting() ? 10000.0f : 3600.0f;   // (Noah: "make my flight speed 2 times faster")
						const float dt = std::min(a_delta, 0.05f);
						RE::NiPoint3 next = g_hover + (fwd * in.y + right * in.x) * (speed * dt);
						if (const auto top = WalkTop(a_player->GetParentCell(), next, 60.0f); top && next.z < *top + 4.0f) next.z = *top + 4.0f;  // (never into the ground)
						const bool skim = next.z - ground < 120.0f && pitch >= -0.05f;  // (on the ground and not looking up: you just run, fast)
						if (skim) {
							landed = true, g_hover = a_player->GetPosition();
							if (ctrl) ctrl->gravity = 1.0f;
						} else {
							landed = false, g_hover = next;
							if (ctrl) ctrl->gravity = 0.0f, ctrl->fallTime = 0.0f;
							a_player->SetPosition(g_hover, true);
						}
					} else if (!landed && g_hover.z - ground > 300.0f) {  // hanging in the air
						if (ctrl) ctrl->gravity = 0.0f, ctrl->fallTime = 0.0f;
						a_player->SetPosition(g_hover, true);
					} else {  // near the ground: down onto it
						if (!landed) {
							landed = true;
							a_player->SetPosition({ g_hover.x, g_hover.y, ground + 6.0f }, true);
						}
						if (ctrl) ctrl->gravity = 1.0f;
						g_hover = a_player->GetPosition();
					}
				}
			}
			if (!g_scoutOn) return false;   // (the dev flight only: the night goes on)
			// arrows of yours at rest: each a mark (gathered under the projectiles' lock, marked after it)
			std::vector<RE::NiPoint3> rest;
			if (auto* mgr = RE::Projectile::Manager::GetSingleton()) {
				RE::BSSpinLockGuard lock(mgr->projectileLock);
				for (auto& [k, a] : g_scoutArrows) a.seen = false;
				for (auto* list : { &mgr->limited, &mgr->unlimited, &mgr->pending }) {
					for (auto& h : *list) {
						auto pr = h.get();
						if (!pr || pr->GetFormType() != RE::FormType::ProjectileArrow || pr->GetProjectileRuntimeData().shooter.get().get() != a_player) continue;
						const auto pos = pr->GetPosition();
						auto [it, fresh] = g_scoutArrows.try_emplace(pr->GetFormID(), ScoutArrow{ pos });
						auto& a = it->second;
						a.seen = true;
						if (!fresh) {
							if (pos.GetDistance(a.last) < 2.0f) a.still += a_delta;
							else a.still = 0, a.moved = true;
							a.last = pos;
						}
						if (!a.marked && a.moved && a.still >= 0.25f) a.marked = true, rest.push_back(pos);
					}
				}
				std::erase_if(g_scoutArrows, [](const auto& e) { return !e.second.seen; });
			}
			for (const auto& p : rest) ScoutMark(p);
			static float beams = 0;
			if ((beams -= a_delta) <= 0) beams = 1.0f, ScoutBeams(a_player);
			return true;
		}
		bool Scouting() { return g_scoutOn; }
		bool Rising(RE::Actor* a_actor) { return IsRising(a_actor); }
		// where the crosshair meets the world (from the camera, along where you look)
		std::optional<RE::NiPoint3> LookHit(RE::PlayerCharacter* a_player)
		{
			auto* cam = RE::PlayerCamera::GetSingleton();
			auto* cell = a_player->GetParentCell();
			auto* world = cell ? cell->GetbhkWorld() : nullptr;
			if (!cam || !cam->cameraRoot || !world) return std::nullopt;
			const RE::NiPoint3 from = cam->cameraRoot->world.translate;
			const float yaw = a_player->data.angle.z, pitch = a_player->data.angle.x;
			const RE::NiPoint3 dir{ std::sin(yaw) * std::cos(pitch), std::cos(yaw) * std::cos(pitch), -std::sin(pitch) };
			const RE::NiPoint3 to = from + dir * 25000.0f;
			const float s = RE::bhkWorld::GetWorldScale();
			RE::bhkPickData pick;
			pick.rayInput.from = RE::hkVector4(from * s);
			pick.rayInput.to = RE::hkVector4(to * s);
			pick.rayInput.filterInfo.SetCollisionLayer(RE::COL_LAYER::kLOS);
			{
				RE::BSReadLockGuard lock(world->worldLock);
				world->PickObject(pick);
			}
			if (!pick.rayOutput.HasHit()) return std::nullopt;
			return from + (to - from) * pick.rayOutput.hitFraction;
		}
		int NearestTown(const RE::NiPoint3& a_at, RE::TESWorldSpace* a_ws)
		{
			int best = -1;
			float bestD = 12000.0f;
			for (int t = 0; t < static_cast<int>(gen::kTowns.size()); ++t) {
				RE::NiPoint3 c;
				float yaw = 0;
				RE::TESWorldSpace* ws = nullptr;
				if (Shops::StandFrame(t, c, yaw, ws) && ws == a_ws && c.GetDistance(a_at) < bestD) bestD = c.GetDistance(a_at), best = t;
			}
			return best;
		}
		void ScoutKey(const RE::ButtonEvent* a_b)
		{
			if (!a_b || !a_b->IsDown() || a_b->GetDevice() != RE::INPUT_DEVICE::kKeyboard) return;
			auto* ui = RE::UI::GetSingleton();
			if (!ui || ui->GameIsPaused() || ui->IsMenuOpen(RE::Console::MENU_NAME) || !Save::Flag(Save::kFlagStarted)) return;
			const auto id = a_b->GetIDCode();
			// (Noah: "Im ready for the ... Tablet placements") with the test kit on, N saves a Tablet of Mysteries spot for the
			// city you're in: where you stand, its face looking the way you look - written to SKSE/CurseOfAlduin-tablets.txt
			// (one line per city: a city marked again is replaced), for sheets/locations.json
			// (Noah placed all ten with a save from before the kit loaded: nothing was written, and with the HUD hidden nothing said so)
			// the dev flight is enough too; a sound for each spot saved, another when no city is near
			if (id == 0x31 && (Gun::TestKitOn() || g_devFly) && !g_scoutOn) {
				Tasks::Add([] {
					auto* pl = RE::PlayerCharacter::GetSingleton();
					if (!pl) return;
					auto at = pl->GetPosition();
					if (const auto top = WalkTop(pl->GetParentCell(), at, 60.0f)) at.z = *top;
					const int t = NearestTown(at, pl->GetWorldspace());
					if (t < 0) {
						Hud::Banner("NO CITY NEAR ENOUGH FOR THE TABLET", 2.5f);
						Forms::Play(gen::Sound::coffer_cheese);
						logger::info("tablet spot: no city near enough at ({:.0f}, {:.0f}, {:.0f})", at.x, at.y, at.z);
						return;
					}
					float yawDeg = pl->data.angle.z * 57.2958f + 180.0f;   // (the tablet's face is its -y side: turned to look your way)
					while (yawDeg >= 360.0f) yawDeg -= 360.0f;
					const auto d = SKSE::log::log_directory();
					const auto file = (d ? *d : std::filesystem::path{}) / "CurseOfAlduin-tablets.txt";
					std::map<std::string, std::string> lines;
					{
						std::ifstream in(file);
						for (std::string l; std::getline(in, l);) {
							if (l.empty() || l[0] == '#') continue;
							lines[l.substr(0, l.find(' '))] = l;
						}
					}
					std::string town = TownName(t);
					std::replace(town.begin(), town.end(), ' ', '_');
					const bool again = lines.contains(town);
					auto* ws = pl->GetWorldspace();
					lines[town] = fmt::format("{} {:.0f} {:.0f} {:.0f} {:.0f} {:08X}", town, at.x, at.y, at.z, yawDeg, ws ? ws->GetFormID() : 0u);
					{
						std::ofstream out(file, std::ios::trunc);
						out << "# city x y z yawDeg worldspace - the Tablet of Mysteries' spots (N with the test kit on)\n";
						for (auto& [k, v] : lines) out << v << "\n";
					}
					Hud::Banner(fmt::format("TABLET SPOT {} FOR {} ({} OF {} CITIES)", again ? "REPLACED" : "SAVED", TownName(t), lines.size(), gen::kTowns.size()), 3.0f);
					logger::info("tablet spot: {} at ({:.0f}, {:.0f}, {:.0f}) facing {:.0f} deg{}", TownName(t), at.x, at.y, at.z, yawDeg, again ? " (replaced)" : "");
					Forms::Play(gen::Sound::coffer_open);
				});
				return;
			}
			if (!kScoutAvailable) return;
			if (id == 0x44) {  // F10: scout mode on / off
				Tasks::Add([] { Settings::SetScout(!Settings::Scout()); });
				return;
			}
			if (!g_scoutOn) return;
			if (id == 0x30) {  // B: a spawn point where you look
				Tasks::Add([] {
					auto* pl = RE::PlayerCharacter::GetSingleton();
					if (!pl) return;
					if (const auto at = LookHit(pl)) ScoutMark(*at);
					else Hud::Banner("NOTHING THERE TO MARK - LOOK AT THE GROUND", 2.0f);
				});
			} else if (id == 0x31) {  // N: this city's Echo Altar where you stand, facing the way you face
				Tasks::Add([] {
					auto* pl = RE::PlayerCharacter::GetSingleton();
					if (!pl) return;
					auto at = pl->GetPosition();
					if (const auto top = WalkTop(pl->GetParentCell(), at, 60.0f)) at.z = *top;
					const int t = NearestTown(at, pl->GetWorldspace());
					if (t < 0) {
						Hud::Banner("NO CITY NEAR ENOUGH FOR AN ALTAR", 2.5f);
						return;
					}
					const float yawDeg = pl->data.angle.z * 57.2958f;
					const auto d = SKSE::log::log_directory();
					std::ofstream out((d ? *d : std::filesystem::path{}) / "CurseOfAlduin-altars.txt", std::ios::app);
					out << fmt::format("{} {:.0f} {:.0f} {:.0f} {:.0f}\n", TownName(t), at.x, at.y, at.z, yawDeg);
					Hud::Banner(fmt::format("ECHO ALTAR SPOT SAVED FOR {}", TownName(t)), 3.0f);
					logger::info("scout: the Echo Altar of {} wanted at ({:.0f}, {:.0f}, {:.0f}) facing {:.0f} deg", TownName(t), at.x, at.y, at.z, yawDeg);
				});
			}
		}
		void ScoutMark(const RE::NiPoint3& a_at)
		{
			auto* pl = RE::PlayerCharacter::GetSingleton();
			if (!g_scoutOn || !pl) return;
			static auto        lastT = std::chrono::steady_clock::now() - std::chrono::seconds(5);
			static RE::NiPoint3 lastP{};
			const auto now = std::chrono::steady_clock::now();
			if (now - lastT < std::chrono::milliseconds(1200) && lastP.GetDistance(a_at) < 400.0f) return;  // (one arrow, seen twice)
			lastT = now, lastP = a_at;
			const int town = Curse::ZoneTown();
			for (std::size_t i = 0; i < g_marks.size(); ++i) {
				if (g_marks[i].p.GetDistance(a_at) < 110.0f) {
					DropBeam(g_marks[i]);
					const int t = g_marks[i].town;
					g_marks.erase(g_marks.begin() + static_cast<std::ptrdiff_t>(i));
					SaveMarks();
					const auto n = std::count_if(g_marks.begin(), g_marks.end(), [&](const ScoutMk& m) { return m.town == t; });
					Hud::Banner(fmt::format("SPAWN POINT REMOVED - {} LEFT IN {}", n, TownName(t)), 2.5f);
					logger::info("scout: removed the spawn point at ({:.0f}, {:.0f}, {:.0f}) in {}", a_at.x, a_at.y, a_at.z, TownName(t));
					return;
				}
			}
			g_marks.push_back({ town, a_at, {} });
			SaveMarks();
			ScoutBeams(pl);
			const auto n = std::count_if(g_marks.begin(), g_marks.end(), [&](const ScoutMk& m) { return m.town == town; });
			Hud::Banner(fmt::format("SPAWN POINT {} - {}", n, TownName(town)), 2.5f);
			logger::info("scout: spawn point {} in {} at ({:.0f}, {:.0f}, {:.0f})", n, TownName(town), a_at.x, a_at.y, a_at.z);
		}

		// (Dec 11, the stability pass: the director's cost a frame grew from 0.1 ms to 6 ms over one night) each of its parts timed, the
		// costliest named in the log once a minute
		struct DTAcc { double ms = 0; };
		inline std::unordered_map<std::string, DTAcc>& DTMap() { static std::unordered_map<std::string, DTAcc> m; return m; }
		struct DTScope
		{
			const char* name;
			std::chrono::steady_clock::time_point t0 = std::chrono::steady_clock::now();
			explicit DTScope(const char* a_n) : name(a_n) {}
			~DTScope() { DTMap()[name].ms += std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count(); }
		};
		inline void DTReport()
		{
			static auto last = std::chrono::steady_clock::now();
			if (std::chrono::steady_clock::now() - last < std::chrono::seconds(60)) return;
			last = std::chrono::steady_clock::now();
			std::vector<std::pair<double, std::string>> v;
			for (auto& [k, a] : DTMap()) v.push_back({ a.ms, k }), a.ms = 0;
			std::sort(v.rbegin(), v.rend());
			std::string line;
			for (std::size_t i = 0; i < v.size() && i < 6; ++i) line += fmt::format(" {} {:.0f}", v[i].second, v[i].first);
			logger::info("perf: the director's parts over the last minute (ms):{}", line);
		}
		void Tick(float a_delta)
		{
			TickRedMoon();
			for (auto& f : g_timedFx) if ((f.left -= a_delta) <= 0.0f) Gun::RemoveModel(f.h);
			std::erase_if(g_timedFx, [](const TimedFx& f) { return f.left <= 0.0f; });
			DTReport();
			DTScope dtAll_("(all)");
			// (Noah: "my game crashed after I died" - it froze loading back) dead for good, the game is about to load the
			// last save: nothing more is spawned, moved or posed meanwhile (the load waits on the world's work to finish)
			static bool quiet = false;
			if (auto* pl = RE::PlayerCharacter::GetSingleton(); pl && pl->IsDead()) {
				if (!quiet) {
					quiet = true;
					Undead::Reset();
					logger::info("death: the night held still until the save loads");
				}
				return;
			}
			quiet = false;
			if (auto* pl = RE::PlayerCharacter::GetSingleton(); pl && TickScout(pl, a_delta)) return;
			// (Noah: "I was able to save during the night ... it let me save and it crashed my game") no saving from nightfall
			// to dawn: Skyrim's own switch for it (the one its opening uses), set as the night begins and lifted at dawn
			{
				static int noSave = -1;
				const int want = (Save::Flag(Save::kFlagStarted) && (g_phase != Phase::Day || IsNight())) ? 1 : 0;
				if (Save::Flag(Save::kFlagStarted) && want != noSave) {
					noSave = want;
					if (auto* vm = RE::BSScript::Internal::VirtualMachine::GetSingleton()) {
						RE::BSTSmartPointer<RE::BSScript::IStackCallbackFunctor> none;
						vm->DispatchStaticCall("Game", "SetInChargen", RE::MakeFunctionArguments(static_cast<bool>(want), static_cast<bool>(want), false), none);
					}
					logger::info("night: saving {}", want ? "locked until dawn" : "allowed again");
				}
			}
			{ DTScope dt_("TickRest"); TickRest(); }
			{ DTScope dt_("TickBed"); TickBed(std::clamp(RE::GetSecondsSinceLastFrame(), 0.0f, 0.1f)); }
			Audio::NightMusic(g_phase != Phase::Day && !Scouting());  // (the night's song, from the countdown to dawn)
			// a rest that runs into dusk ends there (the countdown has begun)
			if (auto* ui = RE::UI::GetSingleton(); ui && g_phase != Phase::Day && ui->IsMenuOpen(RE::SleepWaitMenu::MENU_NAME)) {
				if (auto* q = RE::UIMessageQueue::GetSingleton()) {
					q->AddMessage(RE::SleepWaitMenu::MENU_NAME, RE::UI_MESSAGE_TYPE::kHide, nullptr);
				}
			}
			{ DTScope dt_("Settings::Tick"); Settings::Tick(); }
			{ DTScope dt_("TickFx"); TickFx(a_delta); }
			{ DTScope dt_("TickRisers"); TickRisers(a_delta); }
			{ DTScope dt_("Atmos::Tick"); Atmos::Tick(a_delta); }
			{ DTScope dt_("TickMist"); TickMist(a_delta, MistAmount()); }
			{ DTScope dt_("TickClock"); TickClock(a_delta); }  // (Skyrim Together's server sets the same uTimeScale, 48: 18 minutes of daylight)
			auto* player = RE::PlayerCharacter::GetSingleton();
			{ DTScope dt_("Undead::Tick"); Undead::Tick(player, a_delta); }
			{ DTScope dt_("PublishEnemyBars"); PublishEnemyBars(player); }
			// Regen: after a few seconds without taking damage, health surges back (day and night).
			if (player) {
				static float last = -1, quiet = 0;
				auto*        av = player->AsActorValueOwner();
				const float  hp = av->GetActorValue(RE::ActorValue::kHealth);
				const float  maxHp = av->GetPermanentActorValue(RE::ActorValue::kHealth);
				quiet = (last >= 0 && hp < last - 0.01f) ? 0 : quiet + a_delta;
				if (quiet >= gen::kRegenDelay && hp < maxHp && !player->IsDead() && Party::State() == Party::Life::Alive) {
					av->RestoreActorValue(RE::ActorValue::kHealth, std::min(maxHp - hp, maxHp * gen::kRegenPerSecond * a_delta));
				}
				last = av->GetActorValue(RE::ActorValue::kHealth);
			}
			if (!player) {
				return;
			}
			{ DTScope dt_("TickPurge"); TickPurge(a_delta); }
			{ DTScope dt_("TickLifted"); TickLifted(a_delta); }
			if (!Coop::Client()) {
				SweepStrays(player, a_delta);  // (on a client every undead is the host's)
			}
			{ DTScope dt_("TickTruce"); TickTruce(player, a_delta); }
			{ DTScope dt_("TickPeace"); TickPeace(player, a_delta); }
			{ DTScope dt_("TickShelter"); TickShelter(player, a_delta); }
			{ DTScope dt_("TickCalm"); TickCalm(player, a_delta); }
			{ DTScope dt_("TickLantern"); TickLantern(player, a_delta); }
			{ DTScope dt_("ShrinkSpellFx"); ShrinkSpellFx(player); }
			{ DTScope dt_("TickDread"); TickDread(player, a_delta); }
			{ DTScope dt_("TickAsh"); TickAsh(); }
			{ DTScope dt_("TickOfferings"); TickOfferings(player); }
			{ DTScope dt_("Prune"); Prune(); }
			{ DTScope dt_("Sever"); Sever::Tick(a_delta); }
			{ DTScope dt_("MountChase"); MountChase(player); }
			{
				std::scoped_lock l(Hud::Lock());
				auto& h = Hud::Edit();
				h.round = g_phase == Phase::Fighting ? g_current : Save::Get(gen::kAV_round);
				h.nightActive = g_phase == Phase::Fighting;
				h.nightEvent = g_phase == Phase::Fighting ? ThemeNowImpl() : -1;
				h.nightProgress = NightProgress();
				const int th = g_phase == Phase::Fighting ? g_waveTheme : -1;
				h.waveTheme = th >= 0 ? std::string(gen::kEvents[th].label) : (g_phase == Phase::Fighting && g_event >= 0 ? std::string(gen::kEvents[g_event].label) + " NIGHT" : std::string());
				const int tc = th >= 0 ? th : g_event;
				if (tc >= 0) {
					const auto c = gen::kEvents[tc].color;
					h.waveThemeColor = 0xFF000000u | ((c & 0xFFu) << 16) | (c & 0xFF00u) | ((c >> 16) & 0xFFu);  // (RGB -> ImGui's ABGR)
				}
				const bool waving = g_phase == Phase::Fighting && g_waves > 0;
				h.wave = waving ? g_wave : 0, h.waves = waving ? g_waves : 0, h.waveSize = g_waveSize;
				h.waveLeft = waving ? std::max(0, g_waveSize - g_waveSpawned) + WaveAlive() : 0;
				h.waveRest = g_waveRest;
				// the last of a wave: where each is (screen), for the HUD's markers
				h.lastDead.clear();
				if (waving && g_waveSpawned >= g_waveSize && WaveAlive() > 0 && WaveAlive() <= 3) {
					if (auto* cam = RE::Main::WorldRootCamera()) {
						for (auto& sp : g_alive) {
							if (sp.extra) continue;
							auto a = sp.handle.get();
							if (!a || a->IsDead() || a->IsDisabled() || !a->Is3DLoaded()) continue;   // (a mark only over one you can find)
							RE::NiPoint3 at = a->GetPosition();
							at.z += 120.0f;
							float x = 0, y = 0, z = 0;
							cam->WorldPtToScreenPt3(at, x, y, z, 1e-5f);
							h.lastDead.push_back({ x, 1.0f - y, z > 0.0f ? 1.0f : 0.0f, at.GetDistance(player->GetPosition()) });
						}
					}
				}
			}
			{ DTScope dt_("TickSlow"); TickSlow(); }
			{ DTScope dt_("TickSunrise"); TickSunrise(); }
			g_pause = std::max(0.0f, g_pause - a_delta);
			{ DTScope dt_("Curse::Tick"); Curse::Tick(a_delta); }
			{ DTScope dt_("Echo::Tick"); Echo::Tick(a_delta); }
			{ DTScope dt_("Eggs::Tick"); Eggs::Tick(a_delta); }
			{ DTScope dt_("TickDanceShout"); TickDanceShout(a_delta); }
			{ DTScope dt_("TickWhiterunHiss"); TickWhiterunHiss(a_delta); }
			if (!Allowed(player)) {
				return;
			}
			// (Noah: "the nights to be normal Skyrim nights no more curse of Alduin enemies spawn after defeating echo of Alduin")
			// the curse broken: no more of its nights - unless the Brazier of the Endless Night burns
			if (Echo::CurseBroken() && !Echo::EndlessNight() && !Net::Fresh()) {
				if (g_phase != Phase::Day) {
					Dawn();
				}
				return;
			}
			if (Net::Fresh()) {
				NetFollow();  // the host's night (its clock, its events)
				if (g_phase != Phase::Fighting) {
					return;
				}
			} else if (!IsNight()) {
				// (Dec 2, his wait-for-night test: "the countdown ran, no enemies spawned, audio kept replaying") a clock nudged a
				// hair back over dusk just after a wait - by the wait's own fast clock handing back, or another mod's - ended the
				// countdown (a dawn) and the next frame began it again, its sound with it, over and over. Within half an hour
				// before dusk the night that has begun stands: the clock is set back on dusk instead
				if (g_phase == Phase::Break) {
					auto* cal = RE::Calendar::GetSingleton();
					const float before = cal ? std::fmod(DuskHour() - cal->GetHour() + 24.0f, 24.0f) : 99.0f;
					if (before > 0.0f && before < 0.5f) {
						ShiftClock(before + 0.01f);
						if (static int told = 0; told++ < 10) logger::warn("night: the clock went {:.2f} h back over dusk during the countdown - set on dusk again", before);
						return;
					}
				}
				if (g_phase != Phase::Day) {
					logger::info("night: dawn at {:.2f} (phase {})", RE::Calendar::GetSingleton() ? RE::Calendar::GetSingleton()->GetHour() : -1.0f, static_cast<int>(g_phase));
					Dawn();
				}
				return;
			}
			switch (g_phase) {
			case Phase::Day:
				g_phase = Phase::Break;
				g_breakTimer = R.firstBreakSeconds;
				// (Noah: "two pop-ups when a night is starting") the night's own title under the circle says it - no banner over it
				Forms::Play(gen::Sound::night_falls);
				break;
			case Phase::Break:
				{
					std::scoped_lock l(Hud::Lock());
					Hud::Edit().countdown = std::max(0.0f, g_breakTimer - a_delta);
				}
				{   // (his Sounds tab: the 10-second countdown ticks, its last second its own)
					const int before = static_cast<int>(std::ceil(g_breakTimer)), after = static_cast<int>(std::ceil(g_breakTimer - a_delta));
					if (after != before && after >= 1 && after <= 10) Forms::Play(after == 1 ? gen::Sound::sx_countdown_last : gen::Sound::sx_countdown_tick);
				}
				if ((g_breakTimer -= a_delta) <= 0) {
					StartRound(Save::Get(gen::kAV_round) + 1);
				}
				break;
			case Phase::Fighting:
				HoldNight(player);
				(void)&PaceNight;  // (Noah: the night passes at its own pace and holds just before dawn: HoldNight)
				for (auto& s : g_alive) {
					if (s.webbed > 0 && (s.webbed -= a_delta) <= 0) {
						if (auto a = s.handle.get()) {
							a->AsActorValueOwner()->ModActorValue(RE::ACTOR_VALUE_MODIFIER::kTemporary, RE::ActorValue::kSpeedMult, s.webAmount);
						}
					}
				}
				KeepThemComing(player, a_delta);
				TickChampions(player, a_delta);
				TickBruteAfter(player, a_delta);
				TickReach(player, a_delta);
				TickFrenzy(player, a_delta);
				TickBoss(player, a_delta);
				g_champTickDt = a_delta;
				TickChampion();
				TickElites(player, a_delta);
				TickVolatiles(player, a_delta);
				if (Coop::Client()) {
					break;  // the host raises the dead; the night here is for counting and the HUD
				}
				if (Curse::SafeHere(player)) {
					// a freed city: the dead cannot enter (any that followed you in fall where they stand)
					if ((g_sanctuarySaid -= a_delta) <= 0 && !g_alive.empty() && !Eggs::WantsDead()) {
						CrumbleNear(player->GetPosition(), 1.0e9f);
						g_sanctuarySaid = 1.0f;
					}
					break;
				}
				TickWaves(player, a_delta);
				break;
			}
		}
	}

	namespace Director
	{
		std::vector<RE::FormID> Sheltered()
		{
			std::vector<RE::FormID> out;
			for (auto& h : g_sheltered) {
				if (auto r = h.get()) {
					out.push_back(r->GetFormID());
				}
			}
			return out;
		}
		void Unshelter(const std::vector<RE::FormID>& a_ids)
		{
			// (runs while the save loads: the references are re-enabled once they exist; the night hides them again)
			Tasks::Add([a_ids] {
				for (auto id : a_ids) {
					if (auto* r = id ? RE::TESForm::LookupByID<RE::TESObjectREFR>(id) : nullptr; r && r->IsDisabled()) {
						r->Enable(false);
					}
				}
			});
			g_sheltered.clear();
		}

		// The undead charge straight in and strike (Noah: they circled and strafed like draugr first): every one of
		// ours gets a combat style of its own with no circling, no falling back, no flanking, no stalking, no strafing.
		void HeadlongCombat()
		{
			// (Noah: "remove any taunting or roaring - the enemies' animations combat only") the taunts Skyrim's fighters
			// play with their combat taunt lines (a raised weapon, a beat of the chest) never come round
			if (auto* gs = RE::GameSettingCollection::GetSingleton()) {
				for (const char* n : { "fCombatDialogueTauntMinElapsedTime", "fCombatDialogueTauntMaxElapsedTime" }) {
					if (auto* st = gs->GetSetting(n)) st->data.f = 100000.0f;
				}
			}
			auto* factory = RE::IFormFactory::GetConcreteFormFactoryByType<RE::TESCombatStyle>();
			if (!factory) {
				return;
			}
			std::unordered_map<RE::TESCombatStyle*, RE::TESCombatStyle*> made;
			int n = 0;
			auto give = [&](RE::TESNPC* a_npc) {
				if (!a_npc) {
					return;
				}
				// (Noah: saves crashed as they loaded) no combat style is made at run time any more: a made form isn't in
				// the save, yet the night's levelled undead (their copies are saved) pointed at it. Their own style is
				// changed in place instead
				auto* old = a_npc->GetCombatStyle();
				if (!old) {
					return;
				}
				auto& cs = made[old];
				if (!cs) {
					cs = old;
					MakeHeadlong(cs);
				}
				++n;
			};
			for (std::size_t i = 0; i < gen::kEnemies.size(); ++i) {
				auto* f = Forms::Enemy(i);
				if (!f) {
					continue;
				}
				if (auto* npc = f->As<RE::TESNPC>()) {
					give(npc);
				} else if (auto* lv = f->As<RE::TESLevCharacter>()) {
					for (auto& e : lv->entries) {
						if (e.form) {
							give(e.form->As<RE::TESNPC>());
						}
					}
				}
			}
			logger::info("undead: {} of ours fight headlong (no circling or strafing)", n);
		}
		void DevFly(bool a_on) { SetDevFly(a_on); }
	}
}
