#pragma once
// BO3 Zombies x Skyrim. Every number comes from Generated.h (built from sheets/*.json).
#include "Generated.h"

namespace coa
{
	inline constexpr auto kVersion = "0.2.0";

	// Forms read from the player's own Skyrim and from CurseOfAlduin.esp.
	namespace Forms
	{
		// (Noah: "the magic tied to the bow and the sword keeps firing until I'm out of mana") a spell cast once from a
		// ref's instant caster - a concentration spell (Flames, a torrent) is let go of a moment later instead of being held
		void                 CastOnce(RE::TESObjectREFR* a_from, RE::SpellItem* a_spell, RE::TESObjectREFR* a_target, float a_strength = 1.0f, RE::Actor* a_blame = nullptr);
		bool                 Resolve();  // after data loaded
		RE::TESBoundObject*  Enemy(std::size_t a_index);
		RE::TESQuest*        IntroQuest();
		std::array<RE::TESQuest*, 3> MQ102();  // MQ102A (Hadvar), MQ102B (Ralof), MQ102
		bool                 IntroDone();
		std::string          IntroDebug();
		RE::TESGlobal*       Quickstart();
		RE::TESObjectREFR*   RiverwoodMarker();
		RE::AlchemyItem*     PerkPotion(int a_perk);
		int                  PerkIndexOfEffect(RE::FormID a_mgef);    // -1
		RE::TESObjectACTI*   Object(int a_object);
		int                  ObjectIndexOf(const RE::TESForm* a_base); // -1
		RE::TESBoundObject*  Ours(std::uint32_t a_localId);              // any record in our plugin
		void                 Give(RE::Actor* a_to, RE::TESBoundObject* a_obj, int a_count);  // into the pack as a pickup is (the HUD's item feed shows it)
		RE::MagicItem*       Spell(int a_spell);                         // sheet: spells (a WEAP row = its enchantment)
		void                 Play(gen::Sound a_sound);
		void                 PlayAt(gen::Sound a_sound, RE::TESObjectREFR* a_at);  // 3D, follows the reference
		inline gen::Sound    Brew(int a_perk) { return static_cast<gen::Sound>(static_cast<int>(gen::Sound::brew_trollshide) + a_perk % 9); }  // (nine jingles: the later perks share them)
	}

	// Plugins.txt: make sure CurseOfAlduin.esp is enabled (called from DllMain, before the game reads it).
	namespace Display
	{
		void FitScreen(bool a_memory);   // (a_memory: SKSE's loaded - the game's settings in memory too)   // SkyrimPrefs.ini's size to the screen's own resolution, before the window's made
	}
	namespace PluginList
	{
		void Ensure();
	}

	// State kept on the player (sheet: persistence).
	namespace Save
	{
		int  Get(int a_av);
		void Set(int a_av, int a_value);
		int  Flags();
		void SetFlags(int a_flags);
		bool Flag(int a_bit);
		void SetFlag(int a_bit, bool a_on);
		bool HasPerk(int a_perk);
		void SetPerk(int a_perk, bool a_on);
		int  PerkCount();
		std::uint32_t PerkBits();
		bool PerkBit(int a_perk);  // the old flags' bit (the first nine perks)
		void Guard();           // every tick: puts the mod's values back if something wiped them (see Forms.cpp)
		void ForgetSnapshot();  // a load or the main menu: the next values are a different game's
		void OnWorldReady();
		float SinceWorldReady();  // seconds since the save came up (huge before the first)
		void InstallCoSave();  // SKSE serialization: the values live in the co-save
		// (Noah, Dec 2: two of his saves crashed as they loaded) the models we stand in the world are worn by forms made while the game
		// runs - forms no save keeps. A save made while one stood held a reference to a form the next session never has, and the
		// loader fell over it. NoteMade marks each such form; as a save is written each reference wearing one is saved as a bare
		// X-marker instead (its own form back the next frame), and after that save is loaded again those markers are taken away
		void NoteMade(RE::TESForm* a_form);
		void InstallSaveGuard();   // (SKSE's messages: as a save is written, after one is loaded)
		int  PerkStacks(int a_perk);
		int  StaminaBonus();  // extra stamina already given to this character
		void SetStaminaBonus(int a_n);  // blessings stack: how many of this one
		void SetPerkStacks(int a_perk, int a_n);
		int  Setup();                    // (Noah, 2026-11-23) a new character's choices after the creator: the bits below
		void SetSetup(int a_bits);
		inline constexpr int kSetupDone = 1, kSetupImperial = 2, kSetupSurvival = 4;
		int  DragonBond();               // the glider's dragon: 0 none, 1-3 the Echo Altar's bonds (kept for the whole game)
		void SetDragonBond(int a_bond);
		inline constexpr int kFlagInit = 0, kFlagReserveV2 = 4, kFlagStarted = 5, kFlagMoved = 11, kPerkShift = 14, kFlagPerksV2 = 23, kOldPerkBits = 9;  // bits: init | (the old crew 1-3) | (old perks 4-10) | moved 11 | (the old weapon slot 12-13) | perks 14-22 | v2 23
	}

	namespace Puzzles   // (src/Puzzles.cpp, Noah's Nov 29 picks) the cities' optional puzzles, 10,000 Cursed Essence each
	{
		void          Tick(float a_delta);
		void          OnKill(RE::Actor* a_dying);
		std::uint32_t Bits();                    // the cities solved (the co-save's 'PUZL')
		void          SetBits(std::uint32_t a_bits);
		bool          Solved(int a_town);
		std::pair<std::string, std::string> Tracker();   // the waking puzzle's name and what it asks now (empty: none)
	}

	namespace Ground   // (src/Ground.cpp) trees, plants and rocks hanging over nothing set down onto what's under them
	{
		void Tick(float a_delta);
		void Reset();
	}

	namespace Points
	{
		void Add(int a_points);
		void Refund(int a_points);
		bool Spend(int a_points);
		int  Get();
	}

	namespace Net { struct State; }
	namespace Hud { struct State; }

	// (the audit: inventories changed with the inventory open crash Skyrim - and with Skyrim Souls the world goes on while
	// it is) any menu that shows items or spells, or the game paused: no adding, removing or equipping now
	inline bool ItemMenusOpen()
	{
		auto* ui = RE::UI::GetSingleton();
		if (!ui) return true;
		for (const auto& n : { RE::InventoryMenu::MENU_NAME, RE::ContainerMenu::MENU_NAME, RE::BarterMenu::MENU_NAME, RE::GiftMenu::MENU_NAME,
				 RE::FavoritesMenu::MENU_NAME, RE::MagicMenu::MENU_NAME, RE::LoadingMenu::MENU_NAME }) {
			if (ui->IsMenuOpen(n)) return true;
		}
		return false;
	}

	// (Noah: "each weapon, spell, bow, crossbow - anything from the Echo Altar - should have the same base damage per
	// upgrade: 10, then 25 reforged, then 50, then 65, and so on") the one curve every altar item grows by: what it does
	// unforged, times this for the upgrades it has had (a spell's rungs and Ascends, a bow's or crossbow's reforges, a
	// summon family's rungs and Ascends, a spell-weapon's steel)
	// (the audit: 12000 here, 12,000 in the guides) a count as people write it
	inline std::string Num(long long a_v)
	{
		std::string s = std::to_string(a_v < 0 ? -a_v : a_v);
		for (int i = static_cast<int>(s.size()) - 3; i > 0; i -= 3) s.insert(static_cast<std::size_t>(i), ",");
		return (a_v < 0 ? "-" : "") + s;
	}
	// (Noah: "the wonders should have more damage than max upgrade by 2x") the class wonders hit on the curve's 30th step -
	// about twice an item at its highest tier (13: 5.2x -> 10.3x); 31 once the three dragons fall
	inline constexpr int kWonderUps = 30;
	// (Noah: "each spell the Curse of Alduin uses should have the same base level damage and spell cost") one cost for every
	// spell at a tier: 25 magicka at the base, 9 more each step up, never past 150
	inline int TierSpellCost(int a_ups) { return std::min(150, 25 + 9 * std::max(0, a_ups)); }
	// (Noah: "all the spells' costs are very very high - the max for the strongest spells should be 150") a spell's magicka on
	// one gentle curve: cheap spells as they are, dearer ones drawn in, nothing above 150
	inline int CapSpellCost(float a_cost)
	{
		if (a_cost <= 50.0f) return std::max(1, static_cast<int>(std::lround(a_cost)));
		return static_cast<int>(std::lround(std::min(150.0f, 50.0f + (a_cost - 50.0f) * 0.19f)));
	}
	namespace PrecisionHits { void Install(); }   // (Dec 23) a blow by one already put away is called off (src/PrecisionHits.cpp)
	// (Dec 23) our work on the actors and Skyrim's sight job take turns (src/SightGuard.cpp): held for as long as this stands
	// (src/NavReach.cpp) the ways to you over Skyrim's own navmesh: Ready first (it looks them up afresh as you move), then Way - how long the walk
	// from there is, or nothing when there is none
	namespace NavReach
	{
		bool                 Ready(RE::PlayerCharacter* a_player);
		std::optional<float> Way(const RE::NiPoint3& a_at);
		std::optional<RE::NiPoint3> Step(const RE::NiPoint3& a_at, float a_far);   // a place that far along the way from there to you
	}
	namespace SightGuard
	{
		struct Turn
		{
			Turn();
			~Turn();
			Turn(const Turn&) = delete;
			Turn& operator=(const Turn&) = delete;
			bool held = false;
		};
		void        Install();
		std::string Report();
	}
	// (the crash of 2 Nov: a straggler moved under the ground - disabled for its move - was sent into combat: StartCombat on an
	// actor with no 3D / process reads null) combat started only on an actor that is really there
	inline void SafeCombat(RE::Actor* a_actor, RE::Actor* a_target)
	{
		if (!a_actor || !a_target || a_actor->IsDisabled() || a_target->IsDisabled() || !a_actor->Is3DLoaded() || a_actor->IsDead()) return;
		auto* proc = a_actor->GetActorRuntimeData().currentProcess;
		if (!proc || !proc->middleHigh || !a_actor->GetParentCell()) return;
		// (Dec 23's crash: a detection job on a worker thread found one of the dead's list of who watches it broken in the middle of a change -
		// the same kind as three combat crashes before it: a list changed by two threads at once. Our fights were started and stopped from inside
		// the player's own update, which Skyrim runs beside its combat and detection jobs) queued now, as Skyrim's own scripts do it: carried out
		// when the game takes its tasks, with none of those jobs at work
		if (auto* ti = SKSE::GetTaskInterface()) {
			ti->AddTask([h = a_actor->GetHandle(), t = a_target->GetHandle()] {
				SightGuard::Turn turn;
				auto a = h.get();
				auto b = t.get();
				if (!a || !b || a->IsDisabled() || b->IsDisabled() || a->IsDeleted() || b->IsDeleted() || !a->Is3DLoaded() || a->IsDead() || b->IsDead()) return;
				auto* pr = a->GetActorRuntimeData().currentProcess;
				if (pr && pr->middleHigh && a->GetParentCell()) a->StartCombat(b.get());
			});
		}
	}
	// a fight dropped, the same way (in the order asked: stop, then start, stay so)
	inline void EndCombat(RE::Actor* a_actor)
	{
		if (!a_actor) return;
		if (auto* ti = SKSE::GetTaskInterface()) {
			ti->AddTask([h = a_actor->GetHandle()] {
				SightGuard::Turn turn;
				if (auto a = h.get(); a && !a->IsDeleted() && a->GetActorRuntimeData().currentProcess) a->StopCombat();   // (one just put away too: its fight must end or it is never let go)
			});
		}
	}
	inline void EndCombat(const RE::NiPointer<RE::Actor>& a_actor) { EndCombat(a_actor.get()); }
	inline void SafeCombat(const RE::NiPointer<RE::Actor>& a_actor, RE::Actor* a_target) { SafeCombat(a_actor.get(), a_target); }
	inline void SafeCombat(RE::Actor* a_actor, const RE::NiPointer<RE::Actor>& a_target) { SafeCombat(a_actor, a_target.get()); }
	inline void SafeCombat(const RE::NiPointer<RE::Actor>& a_actor, const RE::NiPointer<RE::Actor>& a_target) { SafeCombat(a_actor.get(), a_target.get()); }
	inline float UpgradeMult(int a_upgrades)
	{
		// (Noah: "I was pretty much unstoppable by night three - even with just one upgrade on the spell I was obliterating
		// everything ... the upgrades need to be more balanced") a gentler curve: Tier I 1.3x, II 1.7x, III 2.2x, +0.3 an Ascend
		static constexpr float kCurve[4] = { 1.0f, 1.3f, 1.7f, 2.2f };
		return a_upgrades <= 0 ? 1.0f : a_upgrades <= 3 ? kCurve[a_upgrades] : 2.2f + 0.3f * static_cast<float>(a_upgrades - 3);
	}

	namespace WeaponFx
	{
		void Tick();   // (Noah, 2026-11-24) the weapon in your hand wears its own effect art (src/WeaponFx.cpp)
		std::string_view ItemArt(const RE::TESForm* a_w);                 // the look an item wears (the inventory's model)
		void             Pulse();   // a cast: the wand's glowing tip swells and settles
		void             CullForTier(RE::NiAVObject* a_obj, const RE::TESForm* a_w);   // its parts for the tier it's at
		void             ClassTierModel(RE::NiAVObject* a_root, const RE::TESForm* a_w);   // (Dec 16) a class weapon's own model at its tier (Base unlit .. Legendary)
		void             SpellModels();   // (Nov 29) every spell of ours its own animated model in the Magic menu (data loaded)
		void             Shatter(const RE::NiPoint3& a_at, float a_radius);   // (Dec 14) the Spectral Javelin's burst
		void             Wake(const RE::NiPoint3& a_at, const RE::NiPoint3& a_v, float a_dt);   // its wake in flight
		void             FireBreath(const RE::NiPoint3& a_from, const RE::NiPoint3& a_dir, float a_dt);   // (Dec 15) Alduin's Bane's breath
		void             EmberSlash(const RE::NiPoint3& a_at, const RE::NiPoint3& a_dir, const RE::NiPoint3& a_right, float a_half, float a_dt);   // its ember slash
		void             Shatter(const RE::NiPoint3& a_at, float a_radius);   // (Dec 14) the Spectral Javelin's burst
		void             Wake(const RE::NiPoint3& a_at, const RE::NiPoint3& a_v, float a_dt);   // its wake in flight
	}

	namespace Director
	{
		void LoseYou(bool a_on);           // (Dec 22, Nightfall) the night's dead lose you while on
		void PurgeLater(RE::Actor* a_a);   // (Dec 6, the crashes) an actor put away now, deleted only once nothing of the game holds it
		void LearnDance(bool a_announce);  // Tiny Terrors taught (Solitude freed, or the test kit)
		bool  TinyStruck(RE::Actor* a_target, RE::Actor* a_by);  // (Tiny Terrors) a shrunk one struck by your side: dead in one blow (true: it was)
		float TinyHitMult(RE::Actor* a_actor);  // (Tiny Terrors) a shrunk one's blow: a sixth; anyone else's: 1
		void QuietWind();                   // (data loaded) the ambient wind 12 dB down
		void ShoutLooks();                  // (data loaded) our shouts shown in the Magic menu as Skyrim's are
		void             Tick(float a_delta);
		bool             Scouting();
		bool             Rising(RE::Actor* a_actor);    // still climbing out of the ground (not to be fought yet)                     // (Noah) scout mode: flying, unhurt, no undead - arrows mark spawn points
		void             ScoutMark(const RE::NiPoint3& a_at);  // an arrow of the player's came to rest here
		void             ScoutKey(const RE::ButtonEvent* a_b);  // F10 scout mode on / off; while scouting B marks where you look, N puts the city's altar where you stand
		void             Reset();
		bool             IsRoundUndead(RE::Actor* a_actor);
		float            HarmMult(RE::Actor* a_actor);
		bool  HarpyNear(const RE::NiPoint3& a_at, float a_r);  // a living harpy this close (the per-hit cap)
		std::vector<RE::ActorHandle> AliveHandles();
		bool             PlayerSide(RE::Actor* a, RE::PlayerCharacter* a_player);  // the player, a friend, a follower, an Echo ally or a summon of yours
		void             RestartWave();   // (the BO3 fall, solo) the wave's dead gone, the wave begins again
		void             SlowTime(float a_realSeconds, float a_mult);  // the world slowed for a beat (solo only)
		std::optional<float> GroundAt(const RE::NiPoint3& a_at, float a_above);   // the top of what one walks on there (a ray down)
		void             DevNight(int a_round);  // (the Tester's Kit) the night begins now, as night a_round (0: the next)
		void             DevDawn();               // (the Tester's Kit) the night ends now: dawn
		bool             DevNightUp();            // (the Tester's Kit) a night under way
		void             NormalTime();
		float            TakenMult(RE::Actor* a_actor);  // how much harder one of ours is hurt (a dazed Barrow Champion 2, a berserk Skeleton Mutant 1.25)
		void             OnDying(RE::Actor* a_actor);    // any death: a champion or mini-boss pays out at once  // how hard this one of the night's dead hits you, its spells too (1 = as made)
		void             HeadlongCombat();  // data loaded: the undead charge straight in
		std::vector<RE::FormID> Sheltered();                       // townsfolk sent indoors for the night (co-save 'SHLT')
		void             Unshelter(const std::vector<RE::FormID>& a_ids);  // a save loaded: everyone back out
		int              EnemyRow(RE::Actor* a_actor);  // sheet row of one of ours, -1 otherwise
		bool             IsSpared(RE::Actor* a_actor);
		bool             IsFoe(RE::Actor* a_actor);  // the night's undead, or anything of Skyrim's out to hurt you (bandits, wolves, trolls...) - never townsfolk, followers or friends
		void             Frenzy(RE::Actor* a_actor, float a_seconds);  // Mindbreaker: turns on its own kind  // night truce: townsfolk and followers can't be hurt
		bool             NightNow();  // night hours (the undead are out)
		void             TintMoons(); // (the blood moon) the moons' colour, after the sky's own update
		void             DevSky(std::string_view a_look);  // dev: blood | twilight | off
		std::optional<float> GroundUnder(RE::TESObjectCELL* a_cell, const RE::NiPoint3& a_from);  // the first thing a ray straight down from a point meets
		float            RoundHealth();  // a zombie's full health this round (Skyrim units)
		float            HealthOnNight(int a_night);  // (the balance pass) a zombie's full health on that night
		float            KillEssenceScale();  // (the essence economy) a kill's essence after night 10: tapering as the dead multiply
		float            PriceScale();        // the repeat buys' prices: 3% more a night after night 10
		RE::TESFaction*  UndeadFactionForm();  // the Curse's own faction (the night's dead)
		bool             IsElite(RE::Actor* a_actor);
		bool             IsBoss(RE::Actor* a_actor);
		bool             IsGreat(RE::Actor* a_actor);  // the boss, the champion of the moment, or any dragon
		struct RestView
		{
			bool  open = false, night = false, canSkip = false, armed = false, waiting = false, stopsAtDusk = false;
			int   hours = 1, nightNo = 1;
			float now = 12, target = 12, dusk = 20, dawn = 5.6f, rise = 20.4f;
		};
		void             OpenRest();                       // the Curse's rest screen (in place of Skyrim's wait menu)
		bool             RestOpen();
		bool             WaitKey(RE::InputEvent* a_event);  // the Wait key: the rest screen (true: taken)
		bool             RestEats(RE::InputEvent* a_event);
		bool             BedEats(RE::InputEvent* a_event);  // Activate on a bed: ours (you lie down in it, the rest screen, you get up)
		bool             RestButton(const RE::ButtonEvent* a_b);  // its keys (true: taken)
		RestView         RestNow();
		void             QueueZombieHit(RE::Actor* a_zombie, float a_seconds);  // its blow lands when its swing does
		void             Noise(float a_amount);  // the night hears you (spells bursting, shouts, fights): enough draws a Volatile
		bool             TinyTerrors(RE::FormID a_spell);  // (Noah, 2026-11-23) Tiny Terrors spoken: the dead near you shrink for 20 s (true: it was that shout)
		std::string_view HeadNodeFor(RE::Actor* a_actor);
		void             LogState();
		void             Web(const RE::NiPoint3& a_at, float a_radius, float a_seconds, float a_amount = 60.0f, bool a_frostFx = false);   // Widow's Wine / wand slows
		void             Shock(const RE::NiPoint3& a_at, float a_radius, float a_bo3Damage);  // Electric Cherry
		// event nights (sheet: events) and the nuke
		int              EventNow();          // -1 none, else gen::kEvents index (this night)
		float            EventPointsMult();   // an event night: 2; a themed wave: its own (Blood Fog 1.5, Champions 2)
		int              ThemeNow();          // the theme being fought (event night or themed wave), -1 none
		void             DevTheme(int a_theme, bool a_night);  // dev: the next wave themed (or tonight an event night)
		void             DevMiniBoss();
		void             DevFly(bool a_on);   // the scout's flight alone, for placing things (dev: fly on|off)
		float            EventDropMult();
		void             Pause(float a_seconds);  // Nuke: no undead rise for a while
		float            Paused();
		bool             Fighting();          // a night is being fought
		bool             BossAlive();
		void             CallHerald();        // the Herald quest: fog rolls in and Grimmvar rises
		void             CrumbleNear(const RE::NiPoint3& a_at, float a_radius);  // a freed city: its undead fall
		void             LiftWave(const RE::NiPoint3& a_from);
		void             UndeadNear(const RE::NiPoint3& a_from, float a_range, std::vector<std::array<float, 5>>& a_out);  // (dx, dy, dist, 1 boss/champion, its form id's bits)  // the curse lifted: a wave of light from the shrine strikes the dead down
		void             NetFill(Net::State& a_state);  // host: the night as the party should see it
		// for the new dead (Undead.cpp): a telegraphed blow on the ground, a hit on the player, one more risen
		void             Hazard(const RE::NiPoint3& a_at, float a_delay, float a_radius, float a_share, std::string_view a_look, bool a_stagger);
		void             HurtPlayer(float a_share, bool a_stagger);
		void             RaiseAt(const RE::NiPoint3& a_at);
		RE::ActorHandle  RaiseTrial(const RE::NiPoint3& a_at, bool a_elite, RE::FormID a_base = 0, bool a_quiet = false);  // a trial's wave: one more of tonight's dead (or an elite); a_base: Skyrim's own creature in its place (Skyrim.esm)
		void             DevSpawn(std::string_view a_row, int a_count);  // DevTools: raise that undead in front of you
		void             DevCalm(bool a_on);  // DevTools (filming): no undead rise while on, those up now put away; the night goes on
		void             DevSpawnAt(std::string_view a_row, const RE::NiPoint3& a_at, float a_yawDeg);  // DevTools: ...at a point, facing yaw
		void DevHandful(int a_n, float a_dist);   // (dev: handful <n> [dist])
		void             DevFoeShow(std::string_view a_row);  // (Dec 5) foeshow <row>: one raised before you, held still, everything about it logged (foe:)
		void             DevShowUndead(bool a_show);  // DevTools: hide/show every undead we raised (clean plates for art captures)
		void             EndNight();
		void             SkipToDawn(const char* a_banner, bool a_lapse = true);  // first light: a sunrise time-lapse (a_lapse false: the clock jumps)  // the clock jumps to first light (the night counts as survived)
		bool             MayRest(std::string& a_why);  // waiting / sleeping: not at night, and only the host's clock moves
		bool             BossPos(RE::NiPoint3& a_at);  // Grimmvar, if he walks
		bool             RaiseChampion(int a_town, std::string_view a_row, std::string_view a_name, float a_healthMult, const RE::NiPoint3& a_at);  // a city's named champion
		bool             ChampionActive(int a_town);  // walking, or slain this night
		bool             IsEchoOfAlduin(RE::Actor* a_actor);   // (Dec 20) the final boss, walking now
		bool             PriestHold();                // the night's last wave is down and its Dragon Priest is still to come (the night waits for it)
		void             TrialBloodSky(bool a_on);    // (Dec 16) the Blood Moon trial's red sky, on and off
		bool             ChampionPos(RE::NiPoint3& a_at);          // a city freed: dawn comes now, the next night brings the next round
		bool             ChampionAlive();  // a champion (a city's, a dragon's) is up and alive
		RE::Actor*       Champion();       // that champion (null none)
	}

	// The new dead (Undead.cpp): body language and attacks of our own on the draugr skeleton
	// Sound (Audio.cpp): one-shots with rate limits, keyed loops, undead voices, music
	namespace Audio
	{
		enum class VoiceEvent { kIdle, kAttack, kHurt, kDeath };
		void Ui(gen::Sound a_s, float a_vol = 1.0f);                                   // 2D (menus, your own casts)
		void Voice(std::optional<gen::Sound> a_s, float a_vol = 1.0f);                                     // the intro narrator (one line at a time; nullopt stops it)
		void At(gen::Sound a_s, RE::TESObjectREFR* a_ref, float a_vol = 1.0f);         // 3D, follows the reference
		void AtPoint(gen::Sound a_s, const RE::NiPoint3& a_at, float a_delay = 0.0f, float a_vol = 1.0f);
		void Mine(gen::Sound a_s, const RE::NiPoint3& a_at, float a_vol = 1.0f);         // your own sound at a point (never held back by the horde's budget)
		void LoopStart(std::uint64_t a_key, gen::Sound a_s, RE::TESObjectREFR* a_owner = nullptr);
		void LoopStop(std::uint64_t a_key, int a_fadeMs = 200);
		void LoopVolume(std::uint64_t a_key, float a_vol);  // a playing loop's loudness (0..1)
		bool Looping(std::uint64_t a_key);
		void LoopAt(std::uint64_t a_key, gen::Sound a_s, const RE::NiPoint3& a_at, float a_vol = 1.0f);  // a moving loop (a bolt's flight)
		void LoopMove(std::uint64_t a_key, const RE::NiPoint3& a_at);
		void Voice(RE::Actor* a_actor, VoiceEvent a_ev);
		void Flesh(RE::Actor* a_actor, bool a_death);
		void Game(RE::FormID a_sndr, RE::TESObjectREFR* a_at, float a_vol = 1.0f);  // one of Skyrim's own sounds (SNDR id)  // the wet hit of a spell landing (rate-limited per body), the fall when it dies
		void InstallSteps();
		std::string Stats();
		RE::BGSSoundDescriptorForm* Descriptor(gen::Sound a_s);                            // our undead's footsteps, on their animation's footfalls
		void Duck(float a_seconds);  // the music 9 dB down for a moment (a wave, a boss, your fall)
		void Tick(float a_delta);
		void StopAll();
		void BossMusic(bool a_on);
		void FreedMusic();
		void NightMusic(bool a_on);  // the night's song, dusk to dawn
		void IntroMusic(bool a_on);  // the intro's music (our MUSC: the music slider applies, the hold's music waits)
		void FilmQuiet(bool a_on);   // Skyrim's own sound (world, voices, its music) silent while the intro film plays
		void SetMenuMusic();
		void OneTree();   // (every sound under Skyrim's own sliders)
		void GameMute(float a_level);  // (every frame) every sound held down by the black over the screen: 1 as made, 0 silent
		void MenuMusic(bool a_want);  // (every frame, from the launch on) the menu track: playing while wanted, faded out when a game starts
		void MenuUiSounds(bool a_on);  // the main menu's own focus/accept/back sounds play ours while it is up
		inline constexpr std::uint64_t kLoopCharge = 1, kLoopRite = 2, kLoopNight = 3, kLoopMenu = 4, kLoopShrine = 5, kLoopSpell = 6;  // (kLoopSpell: Spellcraft's own hum - the gun pose stopped kLoopCharge every frame under it)
	}

	// (Noah, Dec 1-2) limbs coming off the dead, every weapon its own way (src/Limbs.cpp)
	namespace Limbs
	{
		void OnHit(RE::Actor* a_target, RE::TESForm* a_source, bool a_power, bool a_projectile, const RE::NiPoint3& a_from);
		void Tick();
		void Reset();
	}

	// (Noah, Dec 2) a brew drunk BO3-style: its bottle in your hand, drunk, flicked away (src/Brew.cpp)
	namespace Brew
	{
		void Start(int a_perk);
		void Tick(float a_delta);
		void Reset();
		bool Drinking();
	}

	namespace Undead
	{
		void InstallHooks();  // the animation graph's update, hooked where it begins (once, at the main menu)
		enum class Type { Shambler, Runner, Crawler, Wailer, Bloater, Stalker, Reaper, Necro, Wyrm };
		enum Cue { kCueNone = 0, kCueRoar, kCueScream, kCueGrab, kCueSwipeL, kCueSwipeR, kCueCrouch, kCueChannel, kCueStandUp, kCueCast, kCueLeap };
		bool  HasClips(RE::Actor* a_actor);    // moves by the Mixamo clips (Data/SKSE/Plugins/CurseOfAlduin/anims)
		float StandUpSeconds();                 // the stand-up clip's length as it plays
		int   StandUpPosed(RE::Actor* a_actor); // frames it has been posed in the stand-up clip so far
		void  OnHit(RE::Actor* a_actor);       // a hit landed on it: its flinch (now and then)
		void  SetVolatile(RE::Actor* a_actor); // the Volatile: its own fast claws, and it pounces
		void  Assign(RE::Actor* a_actor, Type a_type);
		void  Forget(RE::Actor* a_actor);
		bool  CanCrawl(RE::Actor* a_actor);   // its skeleton has the Zombie Crawl baked (Limbs)
		bool  Crawl(RE::Actor* a_actor);      // legless from now on: it crawls at you (false: it can't)
		bool  TakeBite(RE::Actor* a_actor);   // a crawler's bite begun since last asked
		void  CueFor(RE::Actor* a_actor, int a_cue, float a_seconds);
		void  SetEyes(RE::Actor* a_actor, std::string_view a_id);  // its glowing eyes (meshes/CurseOfAlduin/eyes/<id>_glow.nif), and its row's own trick (the Risen Dead turn, the Bride leaps, the Volatile is armoured)
		bool  IsBrute(RE::Actor* a_actor);    // the Volatile's armoured hide
		bool  Dance(RE::Actor* a_actor, float a_seconds);  // (the Dance Of Death) it dances, mind stopped, for a_seconds
		bool  IsDancing(RE::Actor* a_actor);  // (its blows land half again as hard)
		Type  Roll(int a_round);         // which of the risen dead this one is
		float SpeedMult(Type a_type);
		float HitDelay(RE::Actor* a_actor);   // seconds until its swing's claws meet you (0: none coming)
		void  HoldSwing(RE::Actor* a_actor, float a_secs);  // a swing begun out of reach, stopped: no swing clip for it
		void  FreshStep(RE::Actor* a_actor);  // its first steps (out of a portal) walked before it takes its own gait
		void  SetPace(RE::Actor* a_actor, float a_scale);  // its round's pace (1 = round one): walker, runner or sprinter, its speed held at its gait's clip
		float HealthMult(Type a_type);
		float DamageMult(Type a_type);
		void  Tick(RE::PlayerCharacter* a_player, float a_delta);
		void  Reset();
	}

	// Co-op, our own layer over Steam (Net.cpp): a friends-only lobby, the host's zombies game sent to the party
	namespace Net
	{
#pragma pack(push, 1)
		struct State  // host -> everyone, 4 times a second
		{
			std::uint8_t  type, version, phase;  // phase: 0 day, 1 dusk (countdown), 2 fighting
			std::int8_t   event;                 // gen::kEvents index, -1 none
			std::int32_t  round;
			float         countdown;
			float         bossHp;                // 0..1, -1 no boss
			std::uint8_t  bossEnraged, pad[3];
			float         nuke;                  // seconds the dead still lie low
			std::int32_t  boxAv;                 // the Coffer's town and spins (save AV)
			std::int32_t  curse[10];             // the Curse in every city
			std::uint32_t weather;               // the host's sky (form id): everyone sees the same rain
			std::uint32_t weatherLocal;          // the same, by its plugin (load orders differ) ...
			char          weatherPlugin[48];
			std::uint8_t  weatherClass;          // ... and its kind (pleasant / cloudy / rain / snow) if that plugin isn't here
			float         daysPassed;            // the host's clock (GameDaysPassed): it moves everyone's
		};
#pragma pack(pop)
		struct FriendGame { std::uint64_t id, lobby; std::string name; };
		bool        Available();     // Steam is there
		void        PatchTogether(); // once at start: Skyrim Together's menu follows the party
		void        Tick(float a_delta);
		bool        InLobby();
		bool        IsHost();
		bool        IsClient();
		bool        Fresh();         // a client with recent word from the host
		const State& Last();
		std::string Status();
		std::string HostName();
		int         Members();       // others in the party
		void        HostLobby();     // open a party and the Steam invite dialog
		void        InviteFriends();
		bool        OverlayBusy();   // the Steam overlay is up (or just closed): clicks are its own
		void        JoinLobby(std::uint64_t a_lobby);
		void        LeaveLobby();
		std::vector<FriendGame> FriendsInParties();  // friends in Skyrim with a party open
		void        TellClass(int a_cls);   // (the altar rework) your class, for the party's auras
		void        TellWord(int a_w);      // (host) a word silenced: the party's games silence it too
		void        EggDone(int a_town);  // a hidden quest finished: the party near that altar shares it
		void        PriestSlain(int a_town);  // (host) a city's Dragon Priest fell: every game in the party receives his weapon
	}

	// The Coffer's spells: 150 spells from the spell mods, handed out by the shrine (Arcana.cpp, src/CofferSpells.h)
	// The four classes (the classes overhaul): 0 Summoner, 1 Destruction, 2 Ranger, 3 Spellsword (coffer::Class)
	// The Curse follows the main story (src/Story.cpp)
	namespace Story
	{
		int  Stage();             // 0 Helgen .. 7 Alduin fallen in Sovngarde
		void Reset();             // a load / a new game
		bool SceneHold();         // a set piece of the main quest is playing out here: no night begins
		bool TrialsOpen(int a_town, std::string* a_why = nullptr);
		std::string_view CityQuestName(int a_town);  // the quest that wakes a city's Echo Altar (empty: Riverwood)
		bool BarrowJarlsOpen();   // after Bleak Falls Barrow
		bool ElitesOpen();        // after Dragon Rising
		bool AlduinFallen();      // after Sovngarde
		bool GrimmvarOpen();      // after Alduin's Bane: the Undying Wyrm can be hunted
	}

	enum CastMove : int { kCastFire, kCastLance, kCastChain, kCastDart, kCastSun, kCastRift, kCastOver, kCastRaise, kCastSmear, kCastWand };   // (tools/castbake.py ORDER)
	namespace Classes
	{
		void PrecisionSafe();                                        // (once) Precision's swings kept from crashing
		bool DeathMarked(RE::Actor* a_a);   // (Dec 16, the Ossuary) one of the dead carries the Necromancer's Death Mark
		int HandLookKey();     // (Noah, 2026-11-24) the look the class weapon in your right hand wears, or -1 (src/WeaponFx.cpp)
		int JavelinLook(const RE::TESForm* a_w, bool a_left);   // the Spectral Javelin's look by its other hand's element (0 fire 1 frost 2 shock), or -1 if not it
		bool HeldCard(std::string& a_title, std::string& a_text);   // the weapon in hand's card (its name, what it does at its tier)
		void TickMagicCard();   // (Dec 15) a spell card that reads "undefined" filled with its own words
		void TickItemCard();   // (Noah: the swords' item cards "way too long" - each tier's card tells only what it is and what that tier does; the charge bar hidden)
		int              Get();            // -1 none chosen yet
		int              SickleCoat();     // (Dec 18) the blade poison on the sickle now (0 Bleed .. 5 Frenzy), -1 its acid
		RE::TESObjectARMO* Underwear();    // (Noah: no bare body) Underwear.esp's bra and underwear
		void             DressUnder(bool a_anySex = false);  // nothing on the body slot: the underwear goes on (women; anyone with a_anySex)
		bool             Open();           // the class picker is up
		int              Selected();
		bool             Switching();      // the picker was opened at an altar (a switch, for septims)
		std::string_view Name(int a_cls);
		int              SwitchCost();
		void             OpenPicker(bool a_switch);
		void             Choose(int a_cls);
		void             Hover(int a_cls);
		void             OnNewCharacter();
		void             OnWorldReady();
		bool             OnButton(const RE::ButtonEvent* a_b);
		bool             MenuEats(RE::InputEvent* a_event);
		std::vector<std::uint8_t> State();  // co-save 'CLAS'
		void             SetState(const std::vector<std::uint8_t>& a_v);
		void             Revert();
		void             Tick();                   // the Summoner's summon cap, once a second
		// (Noah: the altar's rows keep their roll) what a class row won, given when it is taken off the altar after the roll
		// a class row's win: its name, how it is given, and what the altar's reel turns through before landing on it (reel[at])
		void             OnKill(bool a_bySummon, RE::Actor* a_dying, RE::Actor* a_killer = nullptr);  // you (or your summon) killed a foe: what you hold trains, the wonder trial counts
		void             NoteHit(RE::Actor* a_target, RE::FormID a_source, bool a_power);
		bool             LastBlow(RE::FormID a_foe, RE::FormID& a_src, bool& a_power, float a_within);   // (Dec 19) your last blow on it, if within the seconds  // your blow (what killed it; the wonders' on-hit)
		bool             OnCast(RE::FormID a_spell);   // the Tome of the Six Fires
		int              CastMoveOf(RE::FormID a_spell);      // the casting animation a spell has (CastMove), or -1
		bool             CastFuses(int a_a, int a_b);         // two spells' casts that make one Overcharge
		void             NoteCast(RE::FormID a_spell); // a summon spell: called up here if Skyrim's own didn't come
		bool             IsOwnSummon(RE::Actor* a_actor);
		int              SummonFamily(RE::Actor* a_actor);  // the Summoner spell (kSpells index) that called it up (-1)
		float            TierPace(int a_tier);   // (Dec 6, one damage scale) how far a thing at this tier keeps up tonight: 1 on the night its tier opens, falling gently (0.3-1.6)
		float            BladeShare(const RE::TESObjectWEAP* a_w);  // one light blow of a blade: its share of one of the night's dead, at its tiers (before the night's power)
		int              AltarGearUpgrades(const RE::TESForm* a_w);  // an altar spell-weapon's steel as upgrades (0..3), -1 when it isn't altar gear
		int              BladeSpell();  // the Spellsword spell your blade carries (in a hand, or the last held with a two-handed blade; -1)
		void             RiftHit(RE::Actor* a_target);     // (the Summoner's Riftblade) every fifth strike: a Flame Atronach for 10 s
		bool             IsRiftblade(RE::FormID a_source);
		bool             IsRiftSummon(RE::Actor* a_actor);  // one of the Riftblade's atronachs
		// (the altar rework: Kit.cpp) the pieces a class's kit is made of
		void             GiveGear(RE::TESForm* a_form, int a_count, bool a_equip);
		void             LearnSpell(RE::SpellItem* a_sp);  // taught and kept with your class (it goes with it when you switch)
		void             QueueThrall(RE::Actor* a_struck, int a_level);  // should it fall now, it rises as your thrall
		bool             KitGiven(int a_cls);         // that class's starting kit has been handed over
		RE::TESNPC*      RealBase(RE::Actor* a_a);    // the record a body was placed from (never a temporary one made for it)
		RE::Actor*       RaiseFor(RE::TESNPC* a_base, const RE::NiPoint3& a_at, float a_seconds, float a_health, int a_cap, bool a_spirit);   // an ally for a while (a_spirit: a ghost of light)
		RE::TESObjectWEAP* Riftblade();
		float               AlchTakenMult(RE::Actor* a_actor);   // (Dec 9: Deathbell Cloud's weakened take more)
		// (Dec 20, the debuff audit - his picks) each debuff laid for real by any weapon or spell of ours: its effect, its emblem, its time
		void                LaySlow(RE::Actor* a_a, float a_secs);       // half speed
		void                LayWeak(RE::Actor* a_a, float a_secs);       // takes more damage
		void                LayDrain(RE::Actor* a_a, float a_secs);      // its life drawn to you
		void                LayShadow(RE::Actor* a_a, int a_tier);       // the Shadowflame (4 s, twice a burn)
		void                LayBleed(RE::Actor* a_a, float a_secs);      // bleeds over time
		void                LayParalysis(RE::Actor* a_a, float a_secs);  // held fast (never a boss)
		void                PassDebuffs(RE::Actor* a_from, std::uint32_t a_on, const RE::NiPoint3& a_at, float a_r);   // (Plaguebearer)
		void                LayBurn(RE::Actor* a_a);                     // the fire debuff (4 s), renewed near its end, never stacked
		bool                NecroFed();   // (Dec 13) the Necromancer's Soul-fed Blade burning
		void                NecroSouls(int a_n);   // (filming: dev necrosouls) souls already fed toward the Soul-fed Blade
		float               AlchWard(float a_amount);            // (Vampire Dust at Legendary: its ward takes a blow first - what's left)
		RE::TESBoundObject* FlaskItem(int a_el);  // the Alchemist's flasks, items in the pack (0 fire 1 frost 2 shock 3 acid 4 holy water 5 bloodbloom 6 the Philosopher's Flask)
		void               GiveFlask(int a_el);   // put in your pack
		bool               ArcaneBladeHit(RE::Actor* a_target, RE::SpellItem* a_spell);   // the Spellsword's arcane rung on a blade hit (false: not one)
		bool               Gilded(RE::Actor* a_a);    // turned to gold by the Philosopher's Flask (held fast, every blow twice as hard)
		bool               FlaskInHand(bool a_left);  // a flask held, drawn, in that hand
		bool               JavelinInHand(bool a_left);  // the Spectral Javelin drawn in that hand
		void               JavelinButton(bool a_left, bool a_down);  // its attack pressed (charge) / let go (throw)
		bool               JavelinEats(bool a_left, const RE::ButtonEvent* a_b);  // its attack held past a jab: the charge starts, the button kept from Skyrim
		void               JavelinLook();
		int                FlaskElementInHand(bool a_left);  // which flask that hand holds (drawn or not): 0-6, -1 none
		void               FlaskAttack(bool a_left);  // its throw
		void               FlaskAttackUp(bool a_left);  // the attack let go (the Mutagen Gauntlet's beam stops)
		bool               FlaskAimPath(std::vector<RE::NiPoint3>& a_out);   // (Dec 5) a held flask's aimed arc, while it's held: its points to where it lands
		int                FlaskAimElement();   // (the flask being aimed, -1 none)
		float              FlaskAimRadius();    // (its burst's reach)
		void               DevWyrm(std::string_view a_what, std::string_view a_plugin, RE::FormID a_id);   // (dev: wyrm base|play|call)
		void               DevGauntletHold(bool a_on, bool a_left);  // (dev: gbeam) the Gauntlet's attack held down / let go
		// (Noah: "make the mutagen staff just like a quarter staff ... holding block should fire the beam and heavy attack should
		// throw flasks cycling through each flask") Animated Armoury's Dwarven Quarterstaff's look and swings; block held: a 2 s
		// piercing beam, the next vial's element each; a power attack throws the next flask
		void               DevClawRot(float a_x, float a_y, float a_z, bool a_on, bool a_third);
		void               SlayerLook();   // (data loaded) the Dragon Slayer as Animated Armoury's Glass Katana
		const char*        SlayerModel();  // the Dragon Slayer's model as worn (its Reliquary display wears the same)
		void               SetEyeFlames(float a_ahead, float a_up, float a_side);
		RE::Actor*         SpiritCat(const RE::NiPoint3& a_at, bool a_ally, float a_seconds);  // (the Summoner's secret) a spectral sabre cat: an ally, or a shy untouchable one  // (dev) where the Soulcaller's cats' blue eye flames sit
		void               DevClawForm(RE::FormID a_local, float a_x, float a_y, float a_z);  // one claw's own turn (its NewArmoury id)
		void               DevFlaskRot(bool a_left, float a_x, float a_y, float a_z, float a_grip = -999.0f);   // (Dec 5) a held flask's turn in first person
		void               DevScytheSlide(float a_units);   // (Dec 5) how far the Shadowflame Scythe sits up through the hands
		void               WandButton(bool a_down);   // the attack pressed / let go with the Carian Wand drawn
		bool               WandCasting();             // the wand's attack held (its cast pouring)
		int                WandShots();               // how many shots the Carian Wand has loosed (counted as each leaves)
		bool               WandRayOn();               // its Legendary ray pouring
		bool               ShoutMeter(const RE::TESForm* a_pw, float& a_left, float& a_most);   // (Dec 22) a Doomcaller's shout: its own cooldown (true: it is one)
		int                ElementOfSpell(RE::SpellItem* a_sp);   // (Dec 17) any spell's element, as the Rapier wears it: 0 fire 1 frost 2 shock 3 sun 4 arcane 5 wind
		void               WandSpellFire(bool a_fired);  // (Dec 12) the wand cast's own spell-fire moment came (true) / a cast began or stopped (false)
		bool               WandCastReady(float a_heldFor);  // a held wand may loose its shot: the cast's arm has come to its end
		void               WandKick(int a_slot);      // a wand's cast: its tip flares, the hand kicks (0 the class wand, 1 the Wandering Star)
		RE::NiPoint3       WandTipAt(float a_tipY, bool a_left = false);   // a wand's tip (along its model's +Y) in the body you're seen in
		void               WandOrb(int a_slot, float a_tipY, bool a_inHand, bool a_held, float a_delta, bool a_left = false);   // its tip's blue orb, every frame
		void               PoseWand(RE::PlayerCharacter* a_p);   // (Gun's pose hook) the kick
		bool               WandInHand();              // the Carian Wand drawn in either hand
		bool               WandInHand(bool a_left);
		void               WandReady();   // (data loaded) the Carian Wand carries its cast at every tier   // (dev: clawrot) the claws' turn in first person
		// (Noah: the Codex redesign - "progress first") the class book's live page: your nights, cities, Essence, wonder and
		// kit, read once a second on the game's thread (Tick) and drawn by the Codex
		struct CodexKit { std::string name, info; int tier{ 0 }, asc{ 0 }, cost{ -1 }; bool can{ false }, carried{ true }; std::uint32_t color{ 0xC8B48C }; };
		struct CodexSnap { int cls{ -1 }, nights{ 0 }, freed{ 0 }, points{ 0 }; std::string wonder; std::vector<CodexKit> kit; };
		CodexSnap          Codex();
		void               MutagenLook();                        // (data loaded: the look taken)
		bool               MutagenInHand();                      // the Flask Lock Pistol drawn in your hands
		void               MutagenBlock(bool a_down);            // the block button pressed / let go with it drawn
		void               MutagenPower();                       // a power attack swung with it
		void               CatalystCast(bool a_left, bool a_on);  // (Dec 10) Skyrim's staff cast begun / stopped: the Catalyst Wand's stream held / let go
		bool               ScytheInHand();             // (Dec 10) the Alchemist's wonder, the Shadowflame Scythe, drawn
		void               ScytheSwing(bool a_power);
		void               MaceSwing(bool a_power);  // a swing of a class sword (any swing: hit or miss) - its tier's arc, burst and Tier III
		void               SlayerSwing(bool a_power);  // the Dragon Slayer's swing: a charged one spends its dragon embers (Dragonbreaker)
		void               SlayerKill();              // a kill by the Dragon Slayer: an ember
		int                SlayerEmbers();
		RE::TESObjectWEAP* CarianBlade();             // Destruction's Carian Wand
		RE::TESObjectWEAP* ClassWeapon(int a_cls);    // a class's weapon (0 Summoner .. 3 Spellsword)
		int                SwordClass(const RE::TESForm* a_w);   // whose class sword (0 Summoner, 1 Destruction, 2 Alchemist, 3 Spellsword; -1 none)
		bool                 ScytheLook(RE::TESObjectWEAP* a_w, const char* a_model);   // a scythe held and swung the greatsword's way
		bool                 AdoptLook(RE::TESObjectWEAP* a_w, const RE::TESObjectWEAP* a_src);   // an Animated Armoury weapon's look and feel on ours
		bool                 OurLook(RE::TESObjectWEAP* a_w, const char* a_model, std::uint32_t a_first, RE::TESObjectWEAP* a_kin, RE::WEAPON_TYPE a_type, bool a_twoHands);   // our own model (its kin's swings lent while that mod is installed)
		void                 NameSetPieces();   // the class sets' pieces named for their class ("Alchemist Set Hood")
		bool                 AdoptTierLook(RE::TESObjectWEAP* a_w, int a_tier);   // a class weapon's material for its tier
		void                 WhipEquipped(RE::Actor* a_a, bool a_left);   // a whip's chain told it's in hand
		RE::EnchantmentItem* BladeLook(const RE::TESObjectWEAP* a_w, int a_tier);   // a sword's look at a tier (nullptr: bare)
		void               TickShadowflame(float a_delta);
		float WeaponBlock(RE::Actor* a_by);   // (Noah, Nov 29: the Spellsword's Spell Aegis takes a blocked blow - how much gets through, -1 not its)
		void               DevSpecialReady();   // (dev: specialready) every class weapon's Special one kill from charged
		void               DevAcidSlash(int a_look);   // (dev: acidslash <0|1>) the sickle's acid slash candidate: the thin hooked cut, the heavy one
		void DevFlaskLook(int a_el, int a_look);   // dev: flasklook <slot 0-5> <look>
		void DevFlaskHold(float a_x, float a_y, float a_z, float a_rx, float a_ry, float a_rz, float a_s);   // dev: flaskhold
		bool               FlaskSwingBlocked(bool a_left);  // a flask in that hand whose next throw isn't ready (its swing held back)
		RE::TESObjectWEAP* AlchemistKnife();
		std::string        ArmourSetName(int a_cls, int a_tier);   // (the class armour sets) its name at that tier
		bool               ArmourCarried(int a_cls, int a_tier);   // a piece of it in your pack
		void               GiveArmourSet(int a_cls, int a_tier, bool a_wear);  // handed over (the Battle-mage's earlier look taken back)
		void               TickArmour();                           // its pieces' armour, light and weightless; the Ranger's stride
		RE::TESObjectWEAP* SpellswordBlade();         // the Spellsword's one-handed sword
		int              TwoHanderCount();            // the Spellsword's relic two-handers
		RE::TESObjectWEAP* TwoHander(int a_i);
		void             TickFast(float a_delta);      // the other spells' costs on the one curve
		bool             WonderEarned();               // any class's wonder won
		int              WonderState(int a_cls);       // 0 shut, 1-3 its secret under way, 4 taken up, 5 won and waiting in the Reliquary
		std::string_view WonderName(int a_cls);
		int              WonderMask();                 // bit per class: its wonder won (waiting in the Reliquary or taken up)
		void             DevWonder(int a_cls, int a_st);  // dev: set a wonder's state (5 = won now, with the call)
		void             KitWonders();                    // the test kit: the Staff of Magnus and the Philosopher's Flask
		void             DevGiveWonder(int a_cls);        // dev (trailer filming): the class's wonder straight into your hands, no Reliquary
		bool             TakeWonder(int a_cls);        // (the Reliquary's pedestal) a waiting wonder taken up - or a lost one given again
		RE::TESBoundObject* WonderItem(int a_cls);     // the wonder's own thing in the pack
		bool             CarriesWonder(int a_cls);     // it's in your pack
		void             LendWonder(int a_cls);        // a friend's wonder taken up from our pedestal (its quest stays theirs)
		bool             PutBackWonder(int a_cls);     // set back on its pedestal: out of the pack, waiting there again
		bool             WonderOpen();                 // your class's secret quest is open (six cities freed) and the wonder not yet won
		void             EarnWonder(int a_cls);        // (Eggs) the quest done: the wonder
		std::string      WonderLine();                 // the altar's line: your class wonder's trial
		std::vector<std::string> Progress(int& a_cls);  // the class guide's live page (paragraphs, <b> kept) and the class it is for
		int              Mastery(int a_index);     // kills its ladder has earned toward the next rung
		int              MasteryNeed(int a_index);
		void             SpendMastery(int a_index);
	}

	namespace Arcana
	{
		inline constexpr int kIdBase = 1000;   // HUD ids: a Coffer spell shows as kIdBase + its index (weapons keep 0..)
		void               Load();                       // data loaded: find them, set their costs and charge
		int                Count();
		int                SchoolOf(int a_index);        // 0 destruction, 1 conjuration, 2 restoration, 3 alteration, 4 illusion
		float              Power();                      // the spells', bows' and shouts' power for the night (0.5 .. 1.5)
		void               RefreshPower();               // a new night (or a save loaded): the power follows
		std::vector<int>   Carried();                    // the altar's spells you carry (in hand first) - two at most
		std::vector<int>   Carried(int a_cls);           // the same, counting only that class's (-1: every one)
		std::size_t        CarryCap();                   // spells you may carry: 2, the Summoner 3
		bool               Rollable(int a_index);           // the altar still rolls it (the Spellsword: touches only)
		void               Forget(int a_index);          // gone for good: unequipped, out of the Magic menu, reforging lost
		void               Replace(int a_old, int a_new);  // the new spell in the old one's place (and hands)
		RE::SpellItem*     Spell(int a_index);
		int                IndexOf(const RE::TESForm* a_form);
		int                IndexOfEffect(RE::FormID a_effect);  // the Coffer spell a magic effect belongs to (-1: none)
		bool               Damages(int a_index);         // one of its own effects takes health
		bool               Known(int a_index);
		int                Next(int a_after);            // the next in the pool (the roll flickers through them)
		void               Give(int a_index, bool a_equip);
		void               GiveStarter();
		std::string_view   Name(int a_index);
		int                ElementOf(int a_index);
		int                CostOf(int a_index);
		int                TierOf(int a_index);          // 0 common .. 3 the strongest (3 = a ladder's last rung: Legendary)
		int                ClassOf(int a_index);         // coffer::Class
		int                RungOf(int a_index);          // 1 = what the altar rolls
		int                Rungs(int a_index);           // how many rungs its ladder has
		int                Ups(int a_index);             // (the altar rework) its tier on the one curve: its rung's, plus its steps on it
		int                TierOfRung(int a_index);      // its rung's tier alone (4 rungs 0..3, 3 rungs 0 2 3, 2 rungs 0 3)
		int                NextRung(int a_index);        // the same ladder one rung up (-1: the top)
		std::string_view   LadderName(int a_index);
		bool               Concentration(int a_index);
		std::uint32_t      ElementColor(int a_element);
		std::string_view   ElementName(int a_element);
		int                Elements();
		std::array<int, 2> Hands();                      // the Coffer spell in each hand (0 left, 1 right; -1 none)
		int                Level(int a_index);           // reforged 0..gen::kForgeMax
		void               SetLevel(int a_index, int a_level);
		void               ReapplyAll();                 // every spell's power and cost set again (a party aura came or went)
		std::vector<std::uint8_t> Levels();               // for the co-save
		void               SetLevels(const std::vector<std::uint8_t>& a_levels);
	}

	// The Echo Altar's bows (sheet: bows; src/Bows.inl): one carried at a time, its shots the element's spell
	// The player's settings (CurseOfAlduin.ini [Settings]; the panel in the System menu)
	namespace Settings
	{
		void HideOtherMcms();   // (Noah, Nov 28) only The Curse of Alduin's page in Mod Configuration: the others' names blanked in SkyUI's list
		inline constexpr float kFovMin = 60.0f, kFovMax = 120.0f;   // (Noah, Dec 12, 19:26: "For the fov make the slider only go from 60-120 so the arms don't look too distorted")
		inline constexpr int   kShrineKeys = 7;    // the shrine's keys: roll, reforge, perk, shout, leave, bond the dragon, call a bow
		inline constexpr int   kKeys = 9;          // ... and (Noah, Nov 28: the Keybinds tab) the Codex and the co-op party
		inline constexpr int   kKeyCodex = 7, kKeyParty = 8;
		float       FovFirst();
		float       FovThird();
		void        SetFov(bool a_first, float a_v);
		inline constexpr float kBrightMin = 0.5f, kBrightMax = 2.0f;
		float       Brightness();                 // the scene's brightness (1 = as Skyrim made it)
		void        SetBrightness(float a_v);
		inline constexpr float kAdsSensMin = 0.1f, kAdsSensMax = 2.0f;
		float       AdsSensitivity();             // (Noah) the look's speed aiming down sights, times Skyrim's own (1 = the same)
		void        SetAdsSensitivity(float a_v);
		float       FpsCap();                     // (Noah, Nov 27: main menu Settings) the frame cap in play (0 = none; menus keep 120)
		bool        VSync();
		float       Number(const wchar_t* a_section, const wchar_t* a_key, float a_def);    // any of ours from the MCM's file
		void        SetNumber(const wchar_t* a_section, const wchar_t* a_key, float a_v, bool a_int);   // ... written and in use at once
		bool        Shelter();                    // townsfolk go indoors at night
		bool        Blood();                      // headshot blood bursts (MCM: Effects)
		int         Limbs();                      // limbs coming off: 0 off, 1 kills only, 2 full (MCM: Effects)
		bool        Scout();                      // (Noah) scout mode, for laying out each city's spawn points (MCM: 6. Scout, or F10)
		void        SetScout(bool a_on);
		float       FogStrength();                // the night's fog, 0 .. 1.5
		bool        ScreenShake();
		bool        LandSlide();     // crouch held (or pressed) in the air lands you into a slide
		bool        WeaponTrails();  // a streak of light behind every swing
		bool        ReduceFlashes();              // softer lightning, fewer white flashes
		bool        Effects2K();                  // the baked effects from their 2K atlases (CurseOfAlduin\\baked2k) - for weaker PCs
		bool        Subtitles();                  // (MCM: View & Effects) the Echo Altar's voice and your character's lines subtitled
		float       SubtitleSize();               // their size, 0.5 .. 2 (1 = Edge UI's own)
		float       AltarVoiceVolume();           // the Echo Altar's voice's volume, 0 .. 1
		bool        PlayStationIcons();           // controller prompts drawn as PlayStation buttons (a PS5 pad looks like an Xbox one to Skyrim)
		bool        DragonBankReverse();          // the dragon leans out of its turns instead of into them (Noah's choice)
		bool        DragonInvertDive();           // forward pulls up, back dives
		float       CorpseSeconds();
		bool        Dismember();                  // the dead cut and broken apart by a killing blow
		float MeleeSpeed();     // melee weapons' swing speed (1.0 - 2.0)
		float DrawSpeed();      // bows' draw and crossbows' reload speed (1.0 - 2.0)
		int         Difficulty();                 // Skyrim's difficulty, 0 Novice .. 5 Legendary (the trials follow it)
		bool        FollowDifficulty();           // the Mod Configuration menu's 'Follow Skyrim's difficulty'
		float       UndeadHealthMult();           // Skyrim's difficulty (if followed) x the MCM's own
		float       UndeadDamageMult();
		int         Key(int a_action);
		std::string KeyName(int a_action);
		int         PadKey(int a_action);          // its controller button (Skyrim's gamepad code), -1 none
		void        SetKey(int a_action, bool a_pad, int a_code);   // (Noah, Nov 28: the Keybinds tab) -1 clears it
		int         DefaultKey(int a_action, bool a_pad);
		std::string CodeName(int a_code, int a_device);   // a key's name: 0 keyboard, 1 mouse, 2 controller (its own button names)
		void        Tick();                       // re-read the MCM's file when it changes
		void        ApplyMods();                  // the Other mods page into those mods' own files (game start)
	}

	// Co-op life and death: down, revive, spectate, and the party wipe (Party.cpp)
	namespace Compass
	{
		void Tick(float a_delta);  // game thread: the heading and the marks round you, for the HUD's compass
		void Heading();            // game thread, every frame: just the heading
		// (Noah, Nov 28: our own journal) every quest under way with its goals as Skyrim's journal shows them
		// (Nov 28: the journal's QUESTS as Edge UI's were) its section, a done one, our own (the Curse's, not Skyrim's) and a lore page's paragraphs
		struct JournalQuest { RE::TESQuest* quest = nullptr; std::string title, kind, section; bool active = false, done = false, ours = false; std::vector<std::pair<std::string, bool>> goals; std::vector<std::string> text; };  // goal, done
		std::vector<JournalQuest> Journal();
		void Track(RE::TESQuest* a_quest, bool a_on);   // the journal's "show on the compass" (Papyrus Quest.SetActive)
		void OnCast(RE::FormID a_spell);  // a spell you cast: one of your equipped shout's words starts its cooldown
		void ClearShout();                // (Thu'um Unbound, Refill Stats) the shout ready again
	}

	// (Noah: everything balanced by Skyrim's own difficulty setting) what the mod scripts itself - bows, staffs, shouts,
	// Alduin's Bane, the altar's spells' cost, the night's blows - follows the game's difficulty the way Skyrim's own
	// damage does, gentler at the ends (src/Gun.cpp)
	namespace Difficulty
	{
		int   Level();  // 0 Novice .. 5 Legendary
		float Dealt();  // your damage: 1.4 .. 0.7
		float Taken();  // damage to you: 0.5 .. 2.0
		float Mana();   // magicka costs: 0.8 .. 1.25
		int   Freed();  // Echo Altars freed (checked every few seconds)
		float FoeToughness();  // Skyrim's own foes against your class's weapons: 1 .. 2.2, more with each altar freed
		void  TickFoeDamage();  // Skyrim's damage-to-you settings raised with your progress
	}

	namespace Party
	{
		void  ReviveAt(const RE::NiPoint3& a_at, float a_radius);  // (an upgraded staff's bolt) a fallen friend there gets up
		float FriendDistance(const RE::NiPoint3& a_at);  // the nearest friend in the party (1e9 alone)
		bool  IsFriend(RE::Actor* a_actor);              // another player's figure (Skyrim Together)
		RE::Actor* FriendFigure(std::uint64_t a_steamId); // that friend's figure in our world (nullptr: not near)
		bool  SoloFallen();                              // alone and on the death screen
		bool  HoldsDeath();                              // the player falls instead of dying (a killing blow is turned aside)
		inline constexpr std::uint32_t kGhostRoll = 1, kGhostFall = 2, kGhostShadow = 4;
		void  Ghost(std::uint32_t a_why, bool a_on);     // untouchable while any reason holds (setghost, counted)
		enum class Life : std::uint8_t { Alive = 0, Down = 1, Dead = 2 };
		inline constexpr float kDownSeconds = 45.0f, kReviveSeconds = 10.0f;   // (Noah, Nov 29: "the bleed out time should be 45 seconds and take 10s to revive")
		struct Fallen { std::string name; float left, dist; };
		struct View
		{
			Life                life{ Life::Alive };
			float               left{ 0 };        // down: seconds to bleed out
			std::string         watching;         // dead: whom you watch
			float               reviveFrac{ -1 };  // reviving a friend: 0..1 (-1 none near)
			float               helpFrac{ -1 };    // down: a friend reviving us, 0..1 (-1 nobody)
			std::string         helpName;          // down: who
			float               helpSeconds{ kReviveSeconds };  // down: how long that revive takes in all
			std::string         reviveName;
			std::vector<Fallen> fallen;           // friends down right now
			struct Mark { std::string name; float x, y, dist; bool front; Life life; float hp{ 1.0f }; float ang{ 0 }; int cls{ -1 }; float left{ 0 }; float help{ -1 }; };  // left: down, seconds to bleed out; help: being revived 0..1  // cls: their class  // hp: 0..1 from their figure
			std::vector<Mark>   marks;            // where each friend is (screen 0..1)
		};
		struct Out { std::uint8_t life; RE::NiPoint3 at; float left; std::uint64_t revive; std::int8_t wonder; std::int8_t cls{ -1 }; std::int8_t held{ 0 }; std::uint64_t helping{ 0 }; float helpFrac{ 0 }; };  // helping: the friend we're reviving now, and how far
		void OnLoad();                                 // a save is loading: the fall's screen and hold let go
		void Tick(float a_delta);                      // game thread
		bool OnButton(const RE::ButtonEvent* a_b);     // Activate held (revive); arrows switch whom you watch
		bool ActivateHeld();                           // Activate (E / A) is down right now
		Life State();
		View Now();
		bool QuickReviving();                          // (Quick Revive Draught) down, its draught reviving you
		Out  Outgoing();                               // Net: what to tell the party
		void Heard(std::uint64_t a_from, const std::string& a_name, std::uint8_t a_life, const RE::NiPoint3& a_at, float a_left, std::int8_t a_wonder = -1, std::int8_t a_cls = -1, std::uint32_t a_credit = 0, std::int8_t a_held = 0, std::uint64_t a_helping = 0, float a_helpFrac = 0, std::uint64_t a_me = 0);
		int  FriendsShort(int a_town, int a_need, std::string* a_names = nullptr);  // (co-op altars) friends in the party with fewer than a_need own trials there
		int  FriendCount();                                // other players in the party now
		std::string WonderHolder(int a_wonder);         // (retired: always '')
		void        SetWonder(int a_mask);              // the class wonders we have won (bits): told to the party
		int         PartyWonders();                     // the class wonders our friends have won (bits, pooled while this game is played)
		void        ResetWonders();                     // (a load or a new game: the pool starts empty)
		void        SetHeld(int a_mask);                // (Noah, 2026-11-21) the wonders we carry out of the Reliquary (bits): told to the party
		int         PartyHeld();                        // the wonders our friends carry out of theirs right now (their pedestals stand empty in ours too)
		void Revived(std::uint64_t a_by);
		void Forget(std::uint64_t a_who);
		// The party's save points: every dawn (and the dawn a freed city brings) each game saves itself a few seconds
		// later, all at the same moment (the host's night ends on every game at once); a wiped party loads exactly that
		void DawnSave(int a_night);
		void CityFreed(int a_town);  // the coming dawn's save is named for the freed city
		void CheckpointSave(const std::string& a_what);  // (a class chosen) this character's save, written over each time
	}

	// Co-op with Skyrim Together (CurseOfAlduin.ini: Role=host|client|solo)
	namespace Coop
	{
		enum class Role { Solo, Host, Client };
		Role Get();
		bool Client();          // a friend's game: the host raises the dead
		bool TogetherLoaded();  // Skyrim Together runs the clock
	}

	// Alduin's Curse (sheet: curse): four night quests per city; a freed city is a sanctuary.
	namespace Curse
	{
		bool  SpotClear(const RE::NiPoint3& a_floor, float a_rad, float a_high);   // (Dec 17) nothing round it, open air above, level ground
		// (Dec 19) the main story egg (src/CurseMain.inl)
		std::vector<std::pair<std::string, std::string>> MainWhispers();   // its whisper cards: title, words
		bool  MainEchoCalled();                 // the soul fill is done: the Echo of Alduin waits on the summit
		bool  MainHallOpen();                   // the Hall of the Awakened opens: your first shout, the Greybeards' call
		bool  SimonOn(int a_town);                  // its Simon-says is being played
		float SimonGlow(int a_town, int a_piece);   // an altar piece's extra light from its Simon-says (1: none) - 0 platform, 1 heart, 2-7 stones
		void  MainDev(std::string_view a_cmd, std::string_view a_arg);   // mainegg <step> (dev)
		void  DevSet(int a_town, int a_value);  // dev (trailer filming): a city's curse value as is (1010000 = Ward under way, 3760000 = its Dragon Priest walks)
		void  Tick(float a_delta);
		void  Reset();
		void  OnUndeadDeath(RE::Actor* a_actor);
		void  OnBossSlain();
		void  OnWave(bool a_cleared);       // the night's waves: one begins (false) or is cleared (true)
		void  OnChampionSlain(int a_town);  // a city's champion fell (Director)
		bool  PriestWaits();        // here, a city whose trials are done waits for its Dragon Priest (the night's last foe)
		void  OnNightCleared();     // the night's last wave fell: a city whose Dragon Priest fell tonight waits for a hand on its altar
		void  PriestFell(int a_town);                        // (a friend's Dragon Priest fell: the city waits for a hand here too)
		bool  WaitsForHand(int a_town);                      // its Dragon Priest fallen: a hand on its Echo Altar frees it
		bool  LayHand(RE::PlayerCharacter* a_p, int a_town); // (Noah, Nov 29) you kneel and lay a hand on it: the freeing
		void  ForgetPendingLift();  // a load: no Jarl's fall is waiting
		void  MigrateRites();               // a save from the four-rite cities: freed stays freed, the rest begin the trials
		void  NewGamePlus();                // Stage 5, the Seat of the Awakened: every city back under the curse, the nights start over
		bool  Freed(int a_town);            // its Echo Altar is awake (four trials and its Dragon Priest)
		std::uint32_t CreditBits();          // (co-op) your own trials per city, 3 bits a city: told to the party
		std::vector<std::uint8_t> MineState();               // the co-save: which trials you did yourself, per city
		void                      SetMineState(const std::vector<std::uint8_t>& a_s);
		bool  SafeHere(RE::PlayerCharacter* a_player);  // in a freed city: no undead rise here
		float SpawnBoost();                              // holding a shrine: the night pushes harder
		bool SoulFillDue();                        // (Dec 20) the main egg's soul fill is the next step (the dials set, the souls not yet)
		int   ZoneTown();                                // city the player is in (-1)
		int   ClaimableShout(int a_town);                // the freed city's Thu'um not yet learned (-1)
		int   Raw(int a_town);                           // the city's progress value (1000000 + done*100000 + active*10000 + progress; 9000000 freed)
		void  SetRaw(int a_town, int a_value);
		int   Steps(int a_town);                         // trials done (0-4), 5 when freed
		void  StartTrial(int a_town, int a_trial);       // the altar's menu: take up the next of the four trials (gen::kTrials, in order)
		void  DevTrial(int a_trial);                     // (the Tester's Kit) that trial taken up now in the city you're in
		void  DevRingDiag();                             // (Dec 4) what the game holds of the trial ring's model, shape by shape
		void  DevOpenSpot(int a_which);                  // (Dec 5) open ground for a fight near the whisper's place (0) or a seal (1-3), logged
		void  DevSpotCheck();                            // (Dec 4) every trial spot of the city you're in measured: floor, walkable ground, roof over it, walls round it
		void  DevFailTrial();                            // (the Tester's Kit) the trial taken up in the city you're in failed now
		void  NoteHit(RE::FormID a_target, bool a_melee);  // the player's last blow on one of the dead (Trial of Steel)
		void  OnClassKill(int a_how, int a_element, float a_dist);  // the class trial: 0 summon, 1 Destruction spell, 2 bow/crossbow, 3 melee
		std::string TrialTitle(int a_kind);              // (Dec 16) one of the pool's twelve trials, by its kind
		int         TrialKinds();                        // how many kinds the pool holds
		void        OnHurt();                            // (Dec 16) you took a wound (Carry the Souls, the Altar's Challenge)
		struct AltarView
		{
			bool                       on{ false };  // the city is still held (its trials are offered)
			int                        done{ 0 }, active{ 0 }, next{ 0 };  // bits of trials done; 0 none, 1-4 a trial, 6 the Dragon Priest; next: the one to take up (0-3, 4 none)
			std::array<std::string, 5> desc;         // each trial with tonight's numbers
			std::array<std::string, 5> title;        // (Dec 16) each slot's trial, drawn from the pool
			std::array<int, 5>         kind{ -1, -1, -1, -1, -1 };   // (Dec 19) each slot's gen::TrialId (its card picture)
			std::string                boss, bossLine;
		};
		AltarView Altar(int a_town);
	}

	// Stage 2 (src/Echo.cpp): the Echo Stones, the wonder weapons' parts, the Reliquary under High Hrothgar
	namespace Echo
	{
		void DevGiveBane();  // dev (trailer filming): Alduin's Bane into your hands
		void Tick(float a_delta);
		void HeardWords(int a_mask, bool a_live);  // (Net) the host's silenced words: dragons always, the Echo only as it falls
		int  DragonMask();                         // the three dragons slain (bits 0-2)
		bool SiegeActive();                        // a dragon's (or the Echo's) siege under way
		bool EchoAwake();                          // the Echo of Alduin waits on the Throat (not slain this cycle)
		void Reset();
		void OnUndeadDeath(RE::Actor* a_actor);                // a kill near a barrow that wants the dead
		bool OnActivate(RE::TESObjectREFR* a_ref);             // the Reliquary's doors and pedestals (true: handled)
		bool OnButton(const RE::ButtonEvent* a_b);             // High Hrothgar's hall: taking a floating wonder / the Bane, the pillar's menu (true: handled)
		bool Eats(RE::InputEvent* a_event);                    // those keys kept from Skyrim (no swing, no Activate prompt of its own)
		bool StoneWaits(int a_town);                           // a freed city whose Echo Stone still holds its page
		bool Target(RE::PlayerCharacter* a_player, RE::NiPoint3& a_at, std::string& a_label);  // where the story wants you
		bool Strip(std::string& a_title, std::string& a_goal, float& a_frac);                  // a hunt under way (under the compass)
		void Allies(int a_kind, int a_count, float a_seconds, const RE::NiPoint3& a_at);       // the wonders' summons: 0 the barrow's bone warriors, 1 the Queen's spirit-wolves
		bool IsAlly(RE::Actor* a_actor);
		bool WordSilenced(int a_w);                            // a word's dragon slain: 0 SLEN (flesh remade), 1 TIID (borrowed time), 2 VO (the curse undone); 3 the Echo of Alduin
		bool DragonsSlain();                                   // Act III done: the three dragons dead (the wonders' Legendary form)
		bool WondersAll();                                     // Act III open: all four class wonders won (yours, or pooled with your party)
		bool CurseBroken();                                    // the Echo of Alduin slain this cycle: the curse's nights are over (unless the Brazier burns)
		bool HallOpen();                                       // the Hall of the Awakened's rewards (once the Echo has fallen in any cycle)
		void OnBearerSlain();                                  // a word's dragon (or the Echo) fell (Director's champion with no city)
		bool AwardNextPart();                                  // (retired: the parts are gone - always false)
		std::vector<RE::ActorHandle> Summon(std::string_view a_plugin, RE::FormID a_id, int a_count, const RE::NiPoint3& a_at);  // allies for the night (the hidden quests' summons)
		void Thralls(RE::TESNPC* a_npc, int a_count, float a_seconds, const RE::NiPoint3& a_at, int a_max);  // (Alduin's Bane, the Summoner) raised for a while, a_max at once
		bool BoneDragon();                                     // the Hall: the glider's dragon wears Alduin's bones
		bool EndlessNight();                                   // the Hall: the curse's nights never end while the brazier burns
		int  NewGamePlus();                                    // cycles begun again at the Seat of the Awakened (0 = the first)
		float SetDamageMult();                                 // the First Dragonborn's Regalia worn: 1.25
		bool WearsRobes();                                     // the First Dragonborn's Regalia (its robes) are on
	}

	namespace Intro
	{
		void OnMainMenu();  // the next new game moves its character again
		bool FreshGame();  // this is a new game's new character (seen starting since the main menu, or level 1 on its first days)
		bool NewGameThisSession();  // a new game was started from the main menu and its character made (not Continue / Load)
		void Install();                 // data loaded: set MQQuickstart
		void Tick();
		bool OnButton(const RE::ButtonEvent* a_event);  // true = consumed
		void OnRaceMenu(bool a_opening);  // the character creator opened or closed (whoever opened it)
		// (Noah, 2026-11-23) after the creator, a new character chooses who brought them out of Helgen (Ralof's Stormcloaks or
		// Hadvar's Legion) and whether Skyrim's Survival Mode is on
		bool SetupOpen();
		int  SetupStep();   // 0 the side, 1 survival
		bool SurvivalOn();        // (Dec 20) this character has Skyrim's Survival Mode on
		bool SurvivalSettable();  // a character is in the world past its setup
		void SetSurvival(bool a_on);   // the Mod Settings switch: on or off any time
		int  SetupSel();
		void SetupHover(int a_i, bool a_moved);
		bool SetupButton(const RE::ButtonEvent* a_b);   // true = consumed
		bool SetupEats(RE::InputEvent* a_e);
		bool CreatorAtRiverwood();   // the creator is up at Riverwood's gate (the new game's own, after the skip)
	}

	namespace Gun
	{
		inline int  g_riftTest = 0;      // (dev riftfx <bits>: finding the rift's crash - 1 no pull, 2 no beat harm, 4 no Shadowburn on touch)
		inline bool g_chainBeam = false;  // (Dec 11, the look reel: Chain Lightning's laid shock beam - dev chainbeam 0|1, to film it against Skyrim's own)
		inline int  g_acidSizzle = 1;    // (Noah, Dec 8: "Sizzle on the zombie" - three to film: 1 fizz+smoke, 2 smoke, 3 fizz+smoke+drips; dev: acidsizzle 1|2|3)
		void DevWfDiag();   // dev: wfdiag
		inline char g_acidLook = 'd';  // (Dec 8: "Liquid acid coating" - d film, e runs, f sheen, to film for his pick; was c vapor)   // (Noah, Dec 7: his pick, C vapor - the mist along the blade with rising acid particles; dev: acidlook a|b|c to compare)
		// (Noah, 2026-11-26: "reduce the amount of ragdoll enemies receive by about half ... other than Alduin's Bane") every push
		// on the dead - a kill's fall, a blast's force, an ability's knock - at half its strength (the Bane's own throw keeps its)
		inline constexpr float kRagdoll = 0.5f;
		RE::NiPointer<RE::NiAVObject> LoadModel(const std::string& a_path);   // one of our models (a fresh copy), by its path under Meshes
		std::vector<RE::Actor*> FoesNear(const RE::NiPoint3& a_at, float a_radius);   // the night's dead (and your other foes) round a point
		void                  HitShare(RE::Actor* a_target, float a_share);           // a blow of a share of one of the night's dead's health
		void                  Freeze(RE::Actor* a_target, float a_seconds);           // held fast (frozen solid, rooted)
		void                  Singularity(const RE::NiPoint3& a_at, float a_radius, float a_crush, float a_share, bool a_dark);   // draws the dead in for a_crush seconds, then bursts (dark: the void's look; else light's)
		void                  Tick(float a_delta);
		void                  Reset();
		void                  TestKitOff();  // dev: the kit off - the spells cost their own again
		void                  PaintAura(RE::NiAVObject* a_root, const char* a_pal, float a_strength);   // an art painted in one of our colour ramps, dimmed
		void                  TestKit();  // dev: every mod's attack spell (named by element), every bow and shout, the glider, 150,000 septims
		bool                  TestKitOn();         // a test character (COA_TestKit): the glider unlocked, its spells named by element
		void                  TestKitIfFlagged();  // a new character: the kit, if CurseOfAlduin-testkit.flag is beside the log
		void                  EyeBeam();  // Winterhold's hidden quest: a beam of the Eye's light through the dead ahead
		bool                  OnButton(const RE::ButtonEvent* a_event);
		std::pair<bool, bool> RecentHit(RE::FormID a_actor);  // {a blow of ours, headshot}
		void                  Console(const std::string& a_cmd);  // a console command, run as the player
		bool                  KnowsShout(int a_shout);        // the cities' shouts (sheet: shouts)
		void                  LearnShout(int a_shout);
		int                   ShoutOfSpell(RE::FormID a_spell, int& a_level);
		void                  StormHit(RE::Actor* a_target);
		void                  PriestHit(RE::Actor* a_target, RE::FormID a_source, bool a_power);  // a Dragon Priest's weapon struck it: its theme, and on a power attack (a bow's sixth arrow) its signature
		void                  FangHit(RE::Actor* a_target, bool a_power);  // Alduin's Fang struck it (Stage 5)   // a blow you landed: Stormblast's charge goes off on it
		void                  Shout(int a_shout, int a_level);
		bool                  Reforge();      // the class spell in hand climbs its ladder (Reforge, Bind Pact, Imbue)
		int                   ReforgeCost();  // -1 no class spell in hand, 0 at the top
		void                  FxBlast(std::string_view a_name, const RE::NiPoint3& a_at, float a_delay = 0.0f);  // a no-damage Skyrim explosion (look only)
		void                  FxBlastSized(std::string_view a_name, const RE::NiPoint3& a_at, float a_scale, float a_delay = 0.0f);  // the same, at a size
		// (Noah, 2026-11-25: every weapon's, spell's and flask's abilities their own - "not just recycling the same effect with a
		// different color") whose effect is being shown: while a scope stands, each effect looks first for that owner's own
		// entry in the effects map (CurseOfAlduin\fx\w\<owner>_<model>.nif, then _<kind>.nif: burst, ring, ground, blast...)
		struct FxScope
		{
			explicit FxScope(std::string a_owner);
			~FxScope();
			FxScope(const FxScope&) = delete;
			FxScope& operator=(const FxScope&) = delete;
			std::string prev;
		};
		const std::string&    FxOwner();
		void                  FxFrom(RE::BGSExplosion* a_src, const RE::NiPoint3& a_at, float a_scale);  // any mod's burst, quieted (look only), at a_scale
		RE::BGSExplosion*     Quiet(RE::BGSExplosion* a_src);  // that burst's quiet copy (no damage, no knockdown, no tint)
		void                  AreaHurt(const RE::NiPoint3& a_at, float a_radius, float a_share, std::string_view a_blast);
		void                  HurtOne(RE::Actor* a_a, float a_share);   // one struck (a share of one of the dead's health)
		void                  Burn(RE::Actor* a_target, float a_perSecond, float a_seconds, int a_fec = 0);  // damage over time (a_fec: the element its kill dies in - 0 fire, 3 poison, -1 none; 10 the Golden Fire: dies in fire, its own time, renewed never stacked)
		// (the class swords) a crescent flying out from a swing, cutting through every one of the dead it passes (share: of one
		// of the night's dead's health); its angle, where it flies; and the Summoner's circling blades of light
		struct SlashSpec { std::string model; RE::NiPoint3 from, dir; float roll = 0, speed = 1700, range = 1500, radius = 110, share = 0.3f, scale = 1.0f, damage = 0; bool sideways = false, stopOnHit = false, bolt = false, keepFrom = false, keepRoll = false;  /* keepRoll: flies at .roll, never turned to the blade's sweep */  /* keepFrom: it sets out from .from (a wand's tip, a bounce), never from where you swing */  /* bolt: a spell bolt - its full size the whole way (no crescent's growing) */ float flingKill = 0; int fec = -1;  /* the element its kills die by (FEC) */ std::function<void(RE::Actor*, bool)> onHit; std::function<void(const RE::NiPoint3&)> onBurst;  /* onBurst: where it burst - on what it struck, or at the end of its flight */ float shatter = 1.0f; std::string shatterFx; RE::ActorHandle seek; float turn = 0.0f; float seekAfter = 0.0f;  /* seekAfter: it flies straight this far before it starts to home */ std::string trail; float trailEvery = 30.0f, trailScale = 1.0f; bool throughWorld = false;  /* throughWorld: it passes the ground and rocks (a cut of acid, not a thrown thing) */  /* trail: a model left hanging every trailEvery units of its flight, faded in place */  /* seek: it homes on that one (turn: how fast it bends, in turns of its heading a second) */  /* its burst where it strikes: that much the size, or that model in place of its colour's */ float farGrow = 0.0f;  /* farGrow: it swells this much more for every 10 m flown, so a far bolt still reads */ int segs = 0; float segGap = 15.0f, phase = 0.0f;  /* (Dec 21, the Arcane serpents) a body of that many lengths on nodes S0.. following the head's weaving path */ float spin = 0.0f;  /* turns about its flight, radians a second */ };  // (flingKill: a blow that kills throws the body that hard)
		void                  Slash(const SlashSpec& a_s);
		std::vector<RE::Actor*> FoesNearest(const RE::NiPoint3& a_from, float a_range, int a_count);   // the nearest fighting you (the night's dead, anyone whose target you are - in the sky too), in sight of a_from, nearest first
		RE::NiPoint3          FoeCentre(RE::Actor* a_a);   // the middle of one's body (a dragon's too, wherever it flies)
		RE::NiPoint3          CrosshairPoint(float a_range);   // where the crosshair lands: the first wall, ground or body along your view
		RE::NiPoint3          SwingDir();
		RE::NiPoint3          SweepDir(const RE::NiPoint3& a_dir);   // the way the blade really swept, across that line
		bool                  FloorUnder(const RE::NiPoint3& a_at, float a_reach, RE::NiPoint3& a_out);
		void                  GorePool(const char* a_n, const RE::NiPoint3& a_at, float a_stay, float a_wide);   // blood or acid run out on the ground
		RE::NiPoint3          SwingFrom();  // where a swing's slash starts: ahead of your eyes (first person), your chest (third)
		float                 SwingRoll(const RE::NiPoint3& a_dir);
		void                  Halo(int a_count, const std::string& a_model, float a_scale, float a_period, std::function<void(RE::Actor*)> a_strike);
		void                  BlastSound(std::string_view a_name, const RE::NiPoint3& a_at, float a_vol = 1.0f);  // a Skyrim spell explosion's own impact sound
		void                  Meteor(const RE::NiPoint3& a_at, bool a_gold, float a_scale, std::function<void(const RE::NiPoint3&)> a_land);
		void                  MeteorAt(RE::Actor* a_target, bool a_gold, float a_scale, std::function<void(const RE::NiPoint3&)> a_land);   // a fireball from the sky chasing one of the dead
		void                  Grow(const std::string& a_model, const RE::NiPoint3& a_at, float a_yaw, float a_s0, float a_s1, float a_grow, float a_life, float a_fadeFrom);  // a shape of light set on the ground: grown, held, faded
		void                  MeteorImpact(const RE::NiPoint3& a_at, bool a_gold, float a_size);  // a meteor's landing: flash, shockwave ring, burning scorch (no damage)
		void                  Ring(const char* a_colour, const RE::NiPoint3& a_at, float a_r0, float a_r1, float a_life);
		void                  GrowEx(const std::string& a_model, const RE::NiPoint3& a_at, float a_yaw, float a_s0, float a_s1, float a_grow, float a_life, float a_fadeFrom, bool a_ground);   // a model grown from one size to another and faded (a_ground: set on the ground beneath)  // a shockwave ring growing across the ground (ring_<colour>.nif)
		void                  Sweep(const std::string& a_model, const RE::NiPoint3& a_at, const RE::NiPoint3& a_fwd, float a_from, float a_to, float a_secs, float a_scale);   // (Dec 12) a model held out flat from a_at, its +Y swept round from a_from to a_to radians off a_fwd (left positive) over a_secs, shrinking away at the end
		void                  GrowSink(const std::string& a_model, const RE::NiPoint3& a_at, const RE::NiMatrix3& a_turn, float a_scale, float a_rise, float a_life, float a_depth);   // (Dec 13) driven up out of the ground, held, drawn back down
		void                  GrowTurned(const std::string& a_model, const RE::NiPoint3& a_at, const RE::NiMatrix3& a_turn, float a_scale, float a_life, float a_light, float a_from = -1.0f);   // (a_from: it grows from this size over its life)   // a model held at a full turn, faded out over its life
		RE::NiPointer<RE::NiAVObject> FxClone(const std::string& a_model);   // one of our effect models (by the effects map: Skyrim's own) as a live copy to hang on a node - tinted, sized, its animation started
		void                  Orbit(const std::string& a_model, const RE::NiPoint3& a_c, int a_n, float a_r, float a_h, float a_period, float a_life, float a_scale);   // models circling a point
		RE::NiPoint3          OrbitAt(const RE::NiPoint3& a_c, float a_r, float a_h, float a_period, int a_i, int a_n, float a_t);   // where one of them is a_t seconds in
		void                  Knock(RE::Actor* a_a, float a_mag);  // a stagger
		void                  FireDeath(RE::Actor* a_a, int a_elem);  // the element's touch laid on one about to die, so FEC gives it that death (0 fire)
		int                   ElemNear(RE::Actor* a_a);   // the element that burst on it this moment (FEC's numbering), -1 none
		void                  NoteElem(const RE::NiPoint3& a_at, std::string_view a_name);   // an element (by its effect's name) burst here: a kill on it dies that death
		int                   FecElem(int a_elem);  // the element the blows struck from now on kill with (FEC's death effects: 0 fire 1 frost 2 shock ...); returns the one before
		struct CycloneSpec
		{
			std::string model; RE::NiPoint3 from, fwd; float dist, life, share, size = 1.0f; int fec = 0; bool dragons = false; bool noPull = false;   /* (a blizzard: it stands, it doesn't drag the dead in) */
			std::function<void(RE::Actor*)> touch; std::function<void(const RE::NiPoint3&)> burst;
			bool follow = false, push = false;   /* (Alduin's Bane: it spins on you, and throws the dead out rather than drawing them in) */
			float roam = 0.0f;   /* (Dec 10, the Shadowflame Scythe's tornado: it roams toward the nearest of the dead at this speed, never through walls or objects) */
			float pullR = 0.0f;  /* (its pull's reach; 0: 420 x size) */
			bool still = false;  /* (Dec 10, the Reaper's rift: it hangs where it was torn, unturned - its look faces you) */
			bool tear = false;   /* (Dec 21, the Void Rift: src/MageFx.inl's torn reality - opened, its stones flown, snapped shut) */
		};
		void                  ElemCyclone(CycloneSpec a_s);
		// (Dec 21, src/MageFx.inl) the approved looks' own helpers - every later effect may use them
		void                  Shake(float a_strength, const RE::NiPoint3& a_at, float a_secs);   // the camera shaken, less the farther off (the ScreenShake setting)
		bool                  GroundUnder(const RE::NiPoint3& a_at, float a_reach, RE::NiPoint3& a_out);   // the floor or ground below a point
		void                  ThrowStones(const RE::NiPoint3& a_at, float a_speed, float a_size);   // broken stone thrown out of the ground
		void                  ThrowBack(const RE::NiPoint3& a_at, float a_radius, float a_mag);   // the dead thrown off their feet away from a point
		void                  FlashLight(std::uint32_t a_ligh, const RE::NiPoint3& a_at, float a_life, float a_peak, float a_hold);   // a real light flaring (held a_hold s first)
		// (Dec 22, src/MageSpells.inl) the Battle-mage's spells, as approved from their clips
		void                  MageFireBlast(const RE::NiPoint3& a_at, float a_size, bool a_patch);
		void                  MageFirePatch(const RE::NiPoint3& a_at, float a_size);
		void                  MageIceHit(RE::Actor* a_f, const RE::NiPoint3& a_dir);
		void                  MageIceTomb(RE::Actor* a_f, float a_secs, std::function<bool()> a_frozen);
		void                  MageChain(const RE::NiPoint3& a_from, const RE::NiPoint3& a_to, const std::vector<std::pair<RE::ActorHandle, int>>& a_on, float a_delta);
		void                  MageChainOff();
		void                  MageSun(const RE::NiPoint3& a_from, const RE::NiPoint3& a_to, float a_grown, bool a_struck, float a_delta);
		void                  MageSunOff(const RE::NiPoint3& a_from, const RE::NiPoint3& a_to);
		// (Dec 24, src/AltarShow.inl) the Echo Altar's picked moments
		void                  AltarSky(const RE::NiPoint3& a_a, const RE::NiPoint3& a_b, bool a_blue, float a_w, float a_life);   // a bolt between the sky and a point
		void                  PerkCrush(int a_perk);   // (Dec 24, src/PerkCrush.inl) a bought perk's rune in your hand, crushed, its light drawn into you
		void                  PoseCrush(RE::PlayerCharacter* a_p, float a_delta);
		bool                  Crushing();
		void                  CrushReset();
		void                  AltarArc(const RE::NiPoint3& a_a, const RE::NiPoint3& a_b);   // a bolt snapping from a stone to another, or to the heart
		void                  AltarRing(const RE::NiPoint3& a_at, float a_yaw, float a_t0);   // the ring of runes burnt round the ground
		void                  AltarBeamLay(int a_k, const RE::NiPoint3& a_a, const RE::NiPoint3& a_b, float a_grown, float a_light, float a_t);   // a stone's light driven into the heart
		void                  AltarHeartSpit(const RE::NiPoint3& a_at, float a_secs);
		void                  AltarSparks(const char* a_n, const RE::NiPoint3& a_at, float a_life);   // one of its spark or dust kits
		void                  AltarRunes(int a_town, const RE::NiPoint3& a_at, float a_yaw, const std::array<float, 16>* a_lit, const RE::NiColor& a_c);   // the light rolling over its runes
		void                  AltarShowReset();
		void                  MageSunSear(RE::Actor* a_f);
		void                  MageSunScorch(const RE::NiPoint3& a_at, float a_size);
		void                  MageLanceDrawn(int a_hand, const RE::NiPoint3& a_palm, const RE::NiPoint3& a_dir, float a_u, float a_t);   // the Ice Lance grown out through the hand
		void                  MageLanceOff(int a_hand);
		void                  MageOverGather(int a_left, int a_right, float a_secs, std::function<RE::NiPoint3(bool)> a_palm);
		void                  MageOverFly(int a_a, int a_b, const RE::NiPoint3& a_from, const RE::NiPoint3& a_dir, float a_speed, std::shared_ptr<bool> a_over);
		void                  MageOverBlast(const RE::NiPoint3& a_at, const RE::NiPoint3& a_dir, int a_a, int a_b, float a_radius);
		// (Dec 22, src/DoomFx.inl) the Doomcaller's sword and shouts, as approved from their clips
		using DoomHitFn = std::function<void(const RE::NiPoint3&, const RE::NiPoint3&, const RE::NiMatrix3&)>;
		void                  DoomAfterimage(DoomHitFn a_hit);   // the shadow's cut half a second after yours; a_hit(where it stands, ahead, its turn) as it bites
		void                  DoomBite(RE::Actor* a_f, const RE::NiMatrix3& a_r, bool a_first);
		void                  DoomGrasp(RE::Actor* a_f, float a_hold);   // (Dec 24) the dead hand up out of the ground round the struck one
		void                  DoomTide(std::function<void(const RE::NiPoint3&, const RE::NiPoint3&, float, float)> a_over);   // the black wave; a_over(from, ahead, how far its front was, how far it is) as it runs
		void                  DoomTideTook(RE::Actor* a_f);
		void                  DoomLongCut(std::function<void(const RE::NiPoint3&, const RE::NiPoint3&)> a_slam);
		void                  DoomAwake(bool a_on);
		void                  DoomThorns(const RE::NiPoint3& a_from, const RE::NiPoint3& a_fwd, int a_n, float a_hold, std::function<void(int, const RE::NiPoint3&)> a_rise);
		void                  DoomThornBite(RE::Actor* a_f);
		void                  DoomWings(float a_dist, std::function<void(const RE::NiPoint3&, const RE::NiPoint3&, const RE::NiPoint3&)> a_pass, std::function<void()> a_end);
		void                  DoomWingBite(RE::Actor* a_f, float a_side);
		void                  DoomRavens(const std::vector<RE::ActorHandle>& a_on, std::function<RE::ActorHandle(RE::Actor*, bool)> a_strike);
		void                  DoomNight(std::function<bool()> a_on);
		void                  DoomAmbush(RE::Actor* a_f, bool a_deep);
		void                  DoomMaw(const RE::NiPoint3& a_at, float a_size, float a_open, bool a_hungry, std::shared_ptr<std::vector<float>> a_gulps, std::function<void(float)> a_tick, std::function<void()> a_bite);
		RE::Actor*            DoomTwin();
		void                  DoomTwinStand(std::function<bool()> a_on);
		RE::NiPoint3          DoomFloor(const RE::NiPoint3& a_at);   // the ground there, whatever body stands on it
		void                  DoomReset();
		void                  SetMist(const char* a_fx);   // a class set's mist off its cloak or robe (told every frame)
		void                  YellBlast(bool a_big, const RE::NiPoint3& a_ground, const RE::NiPoint3& a_fwd);   // Voice of the Mountain's heavy: 5 m, or the charged 12 m
		float                 YellReaches(bool a_big, float a_dist);   // when its front has come that far (seconds)
		void                  DoomYell(bool a_howl, float a_in, RE::Actor* a_who);   // the yell's front of air, a_in seconds from now (no one: you)
		void                  DoomTwinSwing(bool a_power, DoomHitFn a_hit);
		void                  SerpentCast(const RE::NiPoint3& a_from, const RE::NiPoint3& a_dir);
		void                  SerpentBite(const RE::NiPoint3& a_at, bool a_coil);
		void                  RiftOpen(const RE::NiPoint3& a_at, float a_size, float a_life);
		void                  RiftBlast(const RE::NiPoint3& a_at, float a_size, float a_reach);
		void                  RiftFizzle(const RE::NiPoint3& a_at);
		void                  JavelinStrike(const RE::NiPoint3& a_at, float a_radius, float a_charge);
		// (Noah: the Mutagen Gauntlet "shoot a beam coming from the palm/glass ball while holding attack") its state, set by
		// Classes every frame for the glove's look (the vials' levels, which one pours, the orb's colour) and the arm's pose
		struct GauntletState { float fill[6]{ 1, 1, 1, 1, 1, 1 }; int active = -1; int phase = 0; float t = 0; bool left = false; };   // phase: 0 idle, 1 the charge's gesture, 2 the beam
		void                  SetGauntlet(const GauntletState& a_s);
		bool                  GauntletBeam(int a_el, float a_width, RE::NiPoint3& a_from, RE::NiPoint3& a_to);   // the beam laid from the palm's orb to where you aim (false: no glove in sight)
		bool                  StaffBeam(int a_el, float a_width, const RE::NiPoint3& a_from, RE::NiPoint3& a_to);   // a beam drawn from a point to where you aim
		void                  BeamLay(int a_el, float a_width, const RE::NiPoint3& a_from, const RE::NiPoint3& a_to);   // the beam laid between two points (Sunbeam)
		void                  GauntletBeamOff();
		void                  SunBeamLay(float a_width, const RE::NiPoint3& a_from, const RE::NiPoint3& a_to);   // (Dec 11) the Sunbeam: the Dawnguard light beam's light
		void                  SunBeamOff();
		void                  CatBeamLay(const RE::NiPoint3& a_from, const RE::NiPoint3& a_to);   // (Dec 12) the Catalyst Wand's braided beam
		void                  BeamHum(int a_i);   // (Dec 15) a held beam's surge, flowing hum and release (0 chain, 1 sun, 2 catalyst, 3 arcane ray)
		void                  CatBeamOff();
		void                  ArcaneRayLay(const RE::NiPoint3& a_from, const RE::NiPoint3& a_to);   // (Dec 12) the Carian Wand's Legendary ray
		void                  ArcaneRayOff();
		// (Dec 12) the debuffs on a foe, for the pips over its bar: fire, frost (slowed or frozen), shock, poison, weakened, drained, acid
		// (Dec 18: + the Alchemist's Bleed, Paralysis, Frenzy, the Necromancer's Death Mark and frozen solid, each its own emblem)
		enum DebuffKind : int { kDebuffFire, kDebuffFrost, kDebuffShock, kDebuffPoison, kDebuffWeak, kDebuffDrain, kDebuffAcid, kDebuffShadow,
			kDebuffBleed, kDebuffParalysis, kDebuffFrenzy, kDebuffMark, kDebuffFrozen, kDebuffGold, kDebuffKinds };   // (Dec 20: + the Dragon Slayer's Golden Fire)
		float                 DebuffExtra(int a_kind);   // (Dec 18, the Alchemist's signature) seconds added to a debuff you lay: +10 as an Alchemist, none on crowd control
		void                  Hold(RE::Actor* a_a, float a_secs);   // held where they stand (paralysed), no frost on them
		void                  MarkDebuff(RE::Actor* a_a, int a_kind, float a_secs);
		std::uint32_t         DebuffsOf(RE::FormID a_id);
		float                 DebuffLeft(RE::FormID a_id, int a_kind);   // how much of that debuff's time is left (1 just laid, 0 gone)
		RE::NiPoint3          LeadOn(const RE::NiPoint3& a_at);
		void                  Sfx(gen::Sound a_s, const RE::NiPoint3* a_at, float a_vol = 1.0f, float a_gap = 0.0f);   // (Dec 15) an ElevenLabs sound, at most once a_gap s (no point: 2D)   // (Dec 15) a beam's start led on by your own movement so it stays on the hand
		RE::NiPoint3          ViewmodelToWorld(const RE::NiPoint3& a_at);   // a point on the first-person arms where it shows on screen in the world's view
		void                  DevPistolPose(float a_rx, float a_ry, float a_rz, float a_ox, float a_oy, float a_oz);   // (the Flask Lock Pistol in the hand: its turn in degrees and offset, tuned in game)
		float BodyDist(RE::Actor* a_a, const RE::NiPoint3& a_at);   // from a point to the nearest of a body, its girth taken off
		std::vector<RE::Actor*> LineHurt(const RE::NiPoint3& a_from, const RE::NiPoint3& a_to, float a_radius, float a_share);   // every one of the dead along a line struck (share of one's health); those struck
		bool                  SkyBeam(const RE::NiPoint3& a_at, float a_secs, bool a_white = false);   // Mysticism's Sunbeam down out of the sky onto a point (false: not installed - the sunlit pillar instead)
		// (Noah, Nov 27: the preview's effects exactly in the game) one of the workshop's own effects, baked (tools/fxbake.py): played once at a
		// point, facing you; a_k the game's units for one of the workshop's (kBakedScale its everyday size)
		inline constexpr float kBakedScale = 2.1f;
		bool                  BakedAt(std::string_view a_name, const RE::NiPoint3& a_at, float a_k = kBakedScale, float a_delay = 0.0f);
		float                 BakedHalfWidth(std::string_view a_name);   // (the workshop's units: to size one to a reach)
		void                  StartFromNow(RE::NiAVObject* a_root);   // (Dec 21) a placed model's controllers counted from now
		void                  SummonGone(const RE::NiPoint3& a_feet);   // (Dec 23: one of your undead let go - its body falls to shreds of violet soul, src/NecroFx.inl)
		void                  PsysFxAt(const std::string& a_model, const RE::NiPoint3& a_at, float a_scale, float a_delay, float a_life, const RE::NiPoint3& a_dir = { 0, 1, 0 });   // (Dec 20) one of our particle effects placed for a while
		void                  QueueFx(std::string a_path, const RE::NiPoint3& a_at, float a_scale, float a_delay, float a_life, bool a_flat);   // one of our effect models (or its effects-map stand-ins) set off at a point   // a cyclone of an element carried along the ground (FireCyclone's, any look)
		void                  FireCyclone(const RE::NiPoint3& a_from, const RE::NiPoint3& a_fwd, float a_dist, float a_life, float a_share, std::function<void(RE::Actor*)> a_touch, std::function<void(const RE::NiPoint3&)> a_burst);  // a tornado of violet fire carried along the ground
		void                  RedStrike(const RE::NiPoint3& a_at);                 // (elites and bosses arrive) a blood-red bolt of lightning onto the ground
		// (Dec 22, src/NecroFx.inl) the cursed portal each of the night's dead arrives by (red and bigger for elites and bosses), and the Necromancer's moves, as approved
		unsigned              OpenPortal(const RE::NiPoint3& a_at, const RE::NiPoint3& a_toward, bool a_great, float a_longer = 0.0f);   // the night's dead arrive (Dec 22); a_longer: seconds it stands open past one arrival's; 0 when none was opened
		void                  HeavePortal(unsigned a_id);   // (Dec 23) one comes through it now: the mouth heaves
		RE::NiPoint3          SummonFloor(const RE::NiPoint3& a_aim);   // (Dec 23) the floor under where you aim, for one called up there: never on a body or in the air
		void                  HoldPortal(unsigned a_id, float a_secs);
		void                  NecroMarkOn(RE::Actor* a_a, float a_secs);   // Death Mark's three hooks, for so long
		void                  NecroMarkOff(RE::Actor* a_a);
		void                  NecroMarkFallen(RE::Actor* a_a, float a_secs);   // (Dec 23) it died marked: the hooks hold its soul in it so much longer
		void                  NecroRipSoul(RE::Actor* a_a);   // its soul wrenched out and into the scythe
		void                  NecroFedOn(bool a_on);   // the Soul-fed Blade alight (told every frame)
		void                  GraveRise(const RE::NiPoint3& a_at, float a_size, std::function<RE::Actor*()> a_who);   // a summon climbs out of the split ground
		void                  NecroFxReset();
		// (Dec 23, src/AcidFx.inl) the sickle's Acid Ball and Acid Shockwave, as approved from their clips
		void                  AcidCast(const RE::NiPoint3& a_from, const RE::NiPoint3& a_dir);
		void                  AcidBurst(const RE::NiPoint3& a_at, float a_k = 1.0f);
		void                  AcidWave(const RE::NiPoint3& a_at, float a_k = 1.0f);
		float                 AcidWaveReach(float a_far);   // seconds until the wave reaches one that far off
		// (Dec 24, src/CoatFx.inl) the sickle's twelve poison abilities; the ..At functions: seconds until it reaches one that far off
		// (Dec 25, src/HeavyFx.inl) the Tablet and Dragon Priest heavies and the Bone Burst
		void                  HvEach(const std::vector<RE::Actor*>& a_foes, const std::function<float(RE::Actor*)>& a_when, std::function<void(RE::Actor*)> a_do);
		void                  HvChains(RE::Actor* a_struck, const std::vector<RE::Actor*>& a_held, float a_secs);
		void                  HvGate(const RE::NiPoint3& a_at, const RE::NiPoint3& a_fwd);
		void                  HvBrand(RE::Actor* a_f, float a_secs);
		void                  HvBrandBurst(const RE::NiPoint3& a_at);
		void                  HvStomp(const RE::NiPoint3& a_at);
		void                  HvSplit(const RE::NiPoint3& a_from, const RE::NiPoint3& a_dir);
		void                  HvBones(const RE::NiPoint3& a_at);
		void                  HvStar(const RE::NiPoint3& a_at);
		void                  HvWail(const RE::NiPoint3& a_at, const RE::NiPoint3& a_fwd);
		void                  HvGust(const RE::NiPoint3& a_at, const RE::NiPoint3& a_fwd);
		void                  HvFog(const RE::NiPoint3& a_at, float a_secs);
		void                  HvVenom(RE::Actor* a_f, float a_in);
		void                  HvToll(const RE::NiPoint3& a_at);
		float                 ClearAhead(const RE::NiPoint3& a_from, const RE::NiPoint3& a_dir, float a_len);   // how far before a wall
		RE::NiPoint3          SickleTip();   // the sickle in your hand, where it shows
		float                 CoatCrescentAt(float a_far);
		void                  CoatCrescent(const RE::NiPoint3& a_from, const RE::NiPoint3& a_dir, float a_range);
		void                  CoatBloodHit(RE::Actor* a_f);
		float                 CoatVeinsAt(float a_far);
		void                  CoatVeins(const RE::NiPoint3& a_at, float a_k);
		void                  CoatVeinBurst(RE::Actor* a_f);
		float                 CoatFliesAt(int a_i);
		void                  CoatFlies(const RE::NiPoint3& a_from, const std::vector<RE::Actor*>& a_foes);
		void                  CoatRotHit(RE::Actor* a_f);
		void                  CoatRot(const RE::NiPoint3& a_at, float a_k, float a_secs);
		float                 CoatOilAt(float a_far);
		void                  CoatOil(const RE::NiPoint3& a_from, const RE::NiPoint3& a_foot, const RE::NiPoint3& a_dir, float a_len, float a_secs);
		float                 CoatRingAt(float a_far);
		void                  CoatRing(const RE::NiPoint3& a_at, float a_k, float a_secs);
		float                 CoatLashAt(int a_i);
		void                  CoatLash(std::function<RE::NiPoint3()> a_hand, const std::vector<RE::Actor*>& a_foes);
		float                 CoatFeastArrive();
		void                  CoatFeast(const RE::NiPoint3& a_at, float a_k, const std::vector<RE::Actor*>& a_foes);
		void                  CoatStinger(const RE::NiPoint3& a_from, RE::Actor* a_foe, const RE::NiPoint3& a_to, float a_secs, std::function<void()> a_hit);
		void                  CoatSeize(RE::Actor* a_f, float a_secs, float a_delay);
		float                 CoatLockAt(float a_far);
		void                  CoatLockdown(const RE::NiPoint3& a_at, float a_k, float a_secs);
		void                  CoatSpore(const RE::NiPoint3& a_from, const RE::NiPoint3& a_to, std::function<void(const RE::NiPoint3&)> a_burst);
		void                  CoatMad(RE::Actor* a_f, float a_secs);
		float                 CoatRiotAt(float a_far);
		void                  CoatRiot(const RE::NiPoint3& a_at, float a_k, float a_secs);
		void                  CoatRiotBurst(RE::Actor* a_f);
		void                  SoulFall(const RE::NiPoint3& a_at, float a_secs);    // (elites and bosses arrive) a red falling star from the sky, landing in a_secs
		void                  LightningArc(const RE::NiPoint3& a_from, const RE::NiPoint3& a_to, float a_delay);  // a bolt of lightning between two points  // a meteor of ours (tools/meteorfx.py) falling from high above onto a point
		void                  PurpleFire(const RE::NiPoint3& a_at, float a_scale, float a_delay, float a_life);
		void                  Motes(int a_elem, const RE::NiPoint3& a_at, float a_scale, float a_life);  // fine motes rising off the ground over an area (the ElemBurst elements)
		bool                  PlayerPowerAttack();   // your swing now a power attack (its attack data; the hit's own flag never comes with Precision)
		void                  ElemBurst(int a_elem, const RE::NiPoint3& a_at, float a_scale, float a_delay, float a_life);  // an element's impact burst (0 fire 1 frost 2 shock 3 wind 4 sun 5 blood 6 void), 11 crimson (red), here a moment  // the Horn's dragon's violet flame, here a moment  // the night's dead round a point lose a share of a whole zombie's health
		void                  Puddle(int a_elem, const RE::NiPoint3& a_at, float a_scale, float a_life);  // a pool of an element on the ground (0 fire 1 frost 2 shock 3 acid 4 sun 5 blood)
		void                  SetLightOrb(bool a_on);
		bool                  CloakWorn();   // (the Dragonborn Cloak is on: ClothWear.cpp hangs it)
		void                  DevFx(const std::string& a_path, const std::string& a_root, float a_side);
		void                  DevNodes();
		void                  DevLook(const std::string& a_model, const std::string& a_mode, float a_scale, const std::string& a_pal, float a_secs);
		void                  DevElemCmp(int a_elem, float a_scale);   // (Dec 6, the quality pass) one element's three impact looks side by side, ahead of you
		void                  DevFxReload();
		void                  PreloadFx();   // every effect model in the map in memory (at data load)
		void                  TintRef(RE::TESObjectREFR* a_ref, float a_r, float a_g, float a_b);  // a placed model's effect shaders in a colour
		void                  SetSwingFrom(const RE::NiPoint3* a_at);   // (a wand's cast) SwingFrom is this point until cleared (nullptr)
		void                  Fling(RE::Actor* a_target, const RE::NiPoint3& a_from, float a_mag);   // thrown from a point (ragdolled)
		void                  TintGold(RE::NiAVObject* a_root);   // every effect shader under a node in gold (once)
		void                  TintPal(RE::NiAVObject* a_root, const std::string& a_pal, bool a_hideFlames);   // ... in any palette
		void                  DevSwing(int a_power);
		void                  TickLooks(float a_delta);
		void                  ThrowClip(bool a_left, int a_clip, std::function<void()> a_release);  // a thrown weapon's own animation (src/ThrowAnims.h: 2 the star, 3 the fetish)
		void                  JavelinCatch(bool a_left, float a_ahead);  // the spear caught, a_ahead seconds from the hand
		void                  LobUprightLast(float a_phase);  // the last lob turns over upright in the plane it flies in, from that angle
		void                  JavelinDraw(bool a_left);  // the javelin's overhand throw drawn back, held there
		void                  JavelinLoose(std::function<void()> a_release);  // ...and whipped through: a_release as it leaves the hand
		void                  LobChaseLast(RE::Actor* a_target);  // the last thing lobbed steers onto that one
		void                  LobHomeLast(RE::Actor* a_to);  // the last thing lobbed flies home to that one, through anything
		void                  LobTrailLast(std::function<void(const RE::NiPoint3&, const RE::NiPoint3&, float)> a_fn);   // (Dec 14) called each frame of the last lob's flight
		void                  LobReachLast(float a_units, std::function<void(const RE::NiPoint3&)> a_far);  // (Dec 14, K2) past this far from where it left: its far call, not a landing
		void                  StartThrow(bool a_left, std::function<void()> a_release);  // the underhand throw on that arm; a_release at the top of the swing
		bool                  Throwing();  // the Light Orb over your head, lit or put away
		// the casting animations (src/CastPlay.inl; hands: 0 left, 1 right)
		void                  CastGo(int a_hand, int a_move, float a_at, std::function<void()> a_fn);   // the cast let go: the clip runs on, a_fn at that second of it
		void                  CastKeep(int a_hand, float a_secs);                                       // held at the wind-up that long yet (the other hand's may join it)
		float                 CastAt(int a_hand);                                                       // how far into its clip that hand is
		bool                  CastPours(int a_hand, int a_move);                                        // a held spell's hand has come to where it pours
		bool                  CastWind(int a_hand, int a_move, float& a_t, bool& a_loose);              // that cast is winding up (or just let go) in that hand
		void                  DevFlaskCurl(float a_k, float a_along, float a_pad, float a_side);   // dev: flaskcurl <k> <along> <pad> <side> - the held flask's grip and seat
		void                  DevJavFlip(bool a_on);
		void                  DevJavAxis(int a_k);   // dev: javaxis <0-5>
		void                  DevMagOff(bool a_on, float a_x, float a_y, float a_z);   // dev: magoff <x> <y> <z> | off - the magic nodes in the hand's frame
		void                  Lob(const std::string& a_model, const RE::NiPoint3& a_from, const RE::NiPoint3& a_vel, float a_scale, std::function<void(const RE::NiPoint3&)> a_land, float a_spin = 12.0f, float a_grav = 900.0f);  // (a_spin 0: it flies nose first - a meteor)  // a thrown thing flown on its arc; a_land where it comes down
		void                  Hazard(const std::string& a_model, const RE::NiPoint3& a_at, float a_scale, float a_life, float a_yaw = 0.0f, std::vector<RE::ObjectRefHandle>* a_placed = nullptr);  // a model of light lingering a_life seconds where it's set (drawn as the flasks' ground fires are)
		RE::ObjectRefHandle   PlaceAt(RE::TESBoundObject* a_obj, const RE::NiPoint3& a_at, float a_yaw);  // a placed object made at the point itself (its 3D drawn there, not made at the player and moved)
		RE::ObjectRefHandle   PlaceModel(const std::string& a_model, const RE::NiPoint3& a_at);   // one of our models standing in the world (moved by PoseModel)
		void                  PoseModel(const RE::ObjectRefHandle& a_h, const RE::NiPoint3& a_at, const RE::NiPoint3& a_dir, float a_scale);   // set where it is, its +Y along a_dir (none: unturned)
		void                  PoseModelFacing(const RE::ObjectRefHandle& a_h, const RE::NiPoint3& a_at, const RE::NiPoint3& a_dir, const RE::NiPoint3& a_eye, float a_scale);   // +Y along a_dir, turned about it to face a_eye
		void                  RemoveModel(RE::ObjectRefHandle& a_h);
	}

	namespace ArmorForge
	{
		void BuildHipBlades();  // the four class swords' models, sheathed at the hip (from Light Greatswords' files on this PC)
	}

	// (Noah: the mystery box) the Tablet of Mysteries: one freed city at a time; its roll animated on its model (Tablet.cpp)
	namespace InputSwitch
	{
		void Install();                          // keyboard/mouse or controller mode, by whichever was used last
		void OnKeyboardOrMouse(bool a_moved, int a_code = 0, bool a_mouse = false);    // a key, a click or the mouse moving
		void OnMouseMove(int a_dx, int a_dy);    // the mouse's movement, added up
		void Tick();                             // the controller read; menus told of a change
		bool KeyboardMouse();                    // keyboard and mouse mode now
		bool PadLeftStick(float& a_x, float& a_y);   // (Dec 5) the controller's left stick as it is now (false: no controller read)
	}

	namespace RaceTidy
	{
		void Tick();   // RaceMenu's tabs and sliders regrouped while the character creator is open
		void Keys(RE::InputEvent* a_ev);   // its keyboard: WASD to move, Enter done, Q light, E zoom
		void Mouse(float a_dx, float a_dy);   // the mouse turns the head there
	}

	namespace Tablet
	{
		bool StarWandInHand();      // the Wandering Star (a wand now) drawn in either hand
		bool StarWandInHand(bool a_left);
		void StarButton(bool a_down);   // its attack held or let go (Gun's buttons)
		void AdoptLooks();   // Tablet weapons that wear another mod's weapon (the Eclipse Edge: the Glass Pike)
		int  Town();                                   // the city it stands in (Riverwood first; the Dragon Priest's mask moves it on)
		bool Present();                                // down in its city now (from the night's first wave to dawn)
		int  Price();                                  // a spin (or a repair) now
		void OnActivate(RE::TESObjectREFR* a_ref);
		void Tick(float a_delta);
		std::vector<std::uint8_t> State();             // (saved with the altars' rolls)
		void SetState(const std::uint8_t* a_v, std::size_t a_n);
		void Dev(std::string_view a_what, int a_town);
		// the donated weapon you carry
		void  OnHit(RE::FormID a_source);              // your blow landed (melee and fists: a use)
		void  OnCast(RE::FormID a_spell);              // your cast (staffs and the Codex: a use)
		void  OnFell();                                // (lost if you fall)
		void  DevKit();                                // (the test kit) every donated weapon, at its full uses and never wearing
		void  PairClaw(RE::FormID a_right);            // a claw put in the right hand: its left-hand twin in the other (the kit's too)
		void  OnStrike(RE::Actor* a_target, RE::FormID a_source, bool a_power, bool a_arrow);   // its power on a blow or an arrow
		float TakenMult(RE::Actor* a_actor);           // (the Saltrice Sickle's salt: 30% more taken)
		bool  IsTablet(const RE::TESForm* a_w);        // the donated weapon you carry?
		bool  IsTabletSpell(const RE::TESForm* a_f);   // its spell (a staff's enchantment, the Codex)?
		float Share();                                 // its blow's share of the night's health: one or two tiers over your sword
		float Wear();                                  // its uses left 0..1 (-1: none carried)
		// (Nov 27: the eleven new ones)
		void  OnSwing(bool a_power);                   // any swing of the weapon in hand (hit or miss): the heavies' powers
		void  OnDeath(RE::Actor* a_dying, bool a_mine);   // one of the dead fell (the Chaurus Fang's acid, the Bound's shadowfire, kills counted)
		void  OnWardBlock();                           // a blow stopped on the Ward-Shield (a use)
		void  OnSwingTag(std::string_view a_tag);      // the animation graph's tags (the Ward-Shield's power bash)
		bool  ThrowInHand(bool a_left);                // a Tablet throwable drawn in that hand (the Sweetroll, Lil' Atronach, the Egg Sac)
		void  ThrowPress(bool a_left);                 // its attack: thrown underhand
	}

	namespace Shops
	{
		void  BeforeLoad();  // a save is loading over this world: our hand-made map-marker records come off first
		std::vector<std::uint8_t> RollState();                    // each altar's rolls tonight (the co-save)
		void  SetRollState(const std::vector<std::uint8_t>& a_s);
		void  DevAltarHide();   // (dev: altarhide) every altar not yet freed sinks again, to rise when found
		void Tick(float a_delta);
		void Reset();
		void OnActivate(RE::TESObjectREFR* a_ref);
		bool OnButton(const RE::ButtonEvent* a_event);  // the shrine menu's keys (true = used)
		void DevAct(int a_action);
		bool MenuEats(RE::InputEvent* a_event);          // Skyrim's own handlers must not see this key (the shrine menu has it)
		std::string BoxTown();
		bool        StandFrame(int a_town, RE::NiPoint3& a_center, float& a_yaw, RE::TESWorldSpace*& a_world);  // true: the station is placed
		RE::TESObjectREFR* Placed(int a_town, int a_kind);
		void               FreedPulse(int a_town);   // the city's last rite: the shrine sends out a wave of light and sound  // the town's machine of that object kind (6 = relic shrine), if placed
		void                DevFreed(int a_town, bool a_on);   // (dev freeloop) a city's freed look shown though it isn't freed (-1: none)
		int         TownOfRef(RE::TESObjectREFR* a_ref);
		bool        StationTarget(int a_town, RE::NiPoint3& a_at);  // where to head for the town's station, in your current world (a walled city from outside: its gate)
		bool        Discovered(int a_town);
		bool        AltarStone(int a_town, int a_q, RE::NiPoint3& a_at);   // (Dec 19) an altar's stone where it shows now: 0-5 the pillar stones, 6 the heart
	}

	namespace Perks
	{
		void OnEffect(RE::FormID a_mgef);
		bool Grant(int a_perk);    // bought: applied at once (one of each)
		bool Refund(int a_perk);   // given back at the altar: off you, half its price back
		int  RefundOtherClasses(int a_keep);  // (a class switch) the other classes' brews off you, half their price back; the shared ones stay
		int  SlotsNow();        // the perk slots open tonight (the nights open them: gen::kPerkSlotNights)
		int  NextSlotNight();   // the night the next opens (0: all open)
		std::vector<std::uint8_t> TakeAll();                         // (a class left) its brews off you
		void                      GiveBack(const std::vector<std::uint8_t>& a_stacks);  // (a class taken up again) back on
		void OnZombieHit(RE::Actor* a_zombie);  // a round zombie hit the player
		float SinceZombieHit(RE::FormID a_zombie);  // seconds since this one's blow last landed (large: never)
		void Tick();
		bool SelfRevive();         // just risen: a killing blow is caught for a moment
		bool QuickReady();         // (Quick Revive Draught) held: a fall will be caught
		bool TakeQuickRevive();    // ... a fall: the draught spent (its slot opens), true if it was held
		void QuickRevived();       // ... its revive done: on your feet, whole, a moment of grace
		float ReviveSecondsMult(); // (Quick Revive Draught) reviving a friend takes half as long
		void SelfHit();            // your own spell hit you: what it took is given back
		void RearmAfterLoad();     // a moment after a load: the first-person hands rebuilt
		void DamagePlayer(float a_amount);
		void Dodged(float a_seconds);  // a dodge: the night's blows miss you this long
		float ManaMult();          // magicka cost
		float RegenMult();         // magicka returns faster (Mana Font Draught)
		std::vector<int> Menu();          // the altar's brews for your class: your class's, then the shared ones
		int   MenuAt(int a_pos);
		bool  Live(int a_perk);           // carried, and (a class brew) you are of its class
		float FlaskRadiusMult();          // (the Alchemist) Volatile Acid
		bool  SummonMight();              // Grave Fury Wine
		float SummonMightMult();
		float BladeSpellMult();           // Spellbinder's Draught: the blade's spell harder
		float KillEssenceMult(RE::Actor* a_dying);  // Gilded Tongue Tonic, Bounty Hunter's Ale
		float CoatSecs(float a_plain);    // Long Coat: how long a blade poison lasts
		float ShoutRechargeMult();        // Long Breath
		float SoulHealMult();             // Soul Harvest (1: not carried)
		bool  TwinCast();                 // Twin Cast: this spell goes twice
		bool  FreeCast();                 // Overflow: this spell is free
		void  OnFell(RE::Actor* a_dying, bool a_sword);   // Plaguebearer, Bloodletter, Dread
		void  OnSummonDied(RE::Actor* a_summon);  // Bone Burst Brew
		void  OnClassKill(int a_how, RE::Actor* a_dying);  // 0 summon, 1 Destruction spell, 3 melee
		void  OnMeleeHit();               // Bladesong Mead
	}

	namespace Fantasy
	{
		void Inject();  // the High Fantasy Pack's creatures into Skyrim's wilderness and bandit encounters (data loaded)
		void TameSpellSounds();  // every magic effect sound quieter (the drawn / readied drones most)
		void HushAltarEchoes();  // the altar's spells: their effects' doubled sounds silenced (after Arcana::Load)
	}

	namespace Movement
	{
		bool Dodging();  // a dodge roll under way
		void Shove(const RE::NiPoint3& a_vel, float a_seconds);  // you carried along the ground at that speed for a while (a shield charge)
		float FovKick();  // (Noah's BO3 movement) degrees the view widens now: sprinting, sliding, the jump out of a slide
		bool  PowerSwing();   // a power attack under way (the light swing's speed boost is held off)
		void  OnSwingTag(std::string_view a_tag);   // the animation graph's attack tags
		bool Gliding();  // on the dragon glider (or just landed from a dive)
		void DevFpGlide(std::string_view a_mode);   // (dev: fpglide [third]) first person glides as it is, or turns to third (the old way); logs the graphs
		RE::NiMatrix3 SlerpRot(const RE::NiMatrix3& a_from, const RE::NiMatrix3& a_to, float a_t);

		void OnButton(const RE::ButtonEvent* a_event);  // crouch/jump keys (Skyrim ignores crouch while sprinting)
		void OnStick(const RE::ThumbstickEvent* a_event);  // the left stick (the dragon glide's steering)
		void Tick(float a_delta);
		void Reset();
		bool Riding();  // on a horse
		void PoseGlideArms(RE::PlayerCharacter* a_player);
		void SwingBody(RE::PlayerCharacter* a_player);
		void PoseMoves(RE::PlayerCharacter* a_player);   // (Gun's pose hook, last) the slide's own body: our movement, no animation files
		// (Noah, Dec 18: a blade poison's cast - his picks "Hand passes over the blade", "Posed in code") the free hand sweeps over the
		// sickle from its guard to its tip in about 0.6 s; while it does, CoatSweepAt gives the point on the blade under the hand
		void  CoatSweep(bool a_sickleLeft);
		void  TickCoatSweep(RE::PlayerCharacter* a_player, float a_delta);
		float CoatSweepDone();                      // 0..1 along the blade, or -1 when no sweep is on
		bool  CoatSweepAt(RE::NiPoint3& a_out);     // the blade point under the hand, where it shows (first person mapped)
		void FovPunch(float a_deg, float a_seconds);   // the view widened (+) or drawn in (-) a while, eased in and out (real seconds)
		void DevChase(bool a_on, float a_dist, float a_yaw, float a_pitch, float a_height, float a_spin);  // dev: a camera following you  // hanging from the dragon's harness, your body swings
		// the Echo Altar's dragon bonds: I Wind-Rider, II Talon Strike, III Alduin's Thrall (kept for the whole game)
		inline constexpr int kBondCost[3] = { 5000, 9000, 14000 };
		void BuyBond(RE::TESObjectREFR* a_shrine);
		bool BondLocked();  // the bonds wait for Whiterun's Echo Altar to be won
		void DevBreath(int a_element);  // dev: Bond III breath (0 fire, 1 frost, 2 lightning)
		void DevFlap();
		void DevBreathProj(int a_element, RE::FormID a_proj, float a_scale, float a_beamSign);
		void DevTakeOff();  // dev: Bond II's Updraft shout
		bool OnSpellCast(RE::FormID a_spell);  // the Updraft shout spoken: true if it was
		void TestKit();     // dev: Dragon's Updraft and all three bonds
		void DevUnlockGlider();  // dev: the glider unlocked on this computer (a flag file) and Dragon's Updraft
		void GiveUpdraft();
		bool DevGliderFlag();
		void DevFlyOff();   // dev: the fly-off dragon, in front of you  // after the animation: arms down until the glider's dragon reaches you
	}

	// Quick loot in the game's style (src/Loot.cpp): a body's or a container's things beside the crosshair
	namespace Loot
	{
		void Tick(float a_delta);
		bool Eats(RE::InputEvent* a_event);           // Skyrim's own handlers must not see this key (the loot list has it)
		bool OnButton(const RE::ButtonEvent* a_event);
	}

	// (Noah) the hidden quests, one per Echo Altar (src/Eggs.cpp, sheet: eggs)
	namespace Eggs
	{
		void  Tick(float a_delta);
		void  OnHurt();                          // (a coin step: taken unhurt)
		void  OnUndeadDeath(RE::Actor* a_actor); // (marked ground)
		void  OnShoutKill(int a_k);   // (Dec 22, The Forging) one slain by a Doomcaller's shout (0-5)
		void  OnClassKill(int a_how, int a_element);  // (Classes) a kill by summons 0, Destruction 1 (coffer element), flask 2, blade 3
		void  OnPlayerHit(RE::Actor* a_target, RE::TESForm* a_source);  // (Events) your blow or spell landed
		void  OnSoulRip(RE::Actor* a_from);   // (Dec 16, the Ossuary) a soul torn out by Soul Rip
		void  OnFlask(int a_element, const RE::NiPoint3& a_at);          // (Classes) a flask burst: 0 fire 1 frost 2 shock 3 acid 4 holy 5 blood
		bool  WantsDead();                       // a secret's step in this freed city wants the dead about (they don't crumble)
		void  OnBossSlain(int a_town);           // its named foe fell (Director's champion, town -10 - city)
		bool  OnSpellCast(RE::FormID a_spell);   // notes the cast's element and where (false: never claims it)
		void  Heard(int a_town);                 // (retired)
		void  Reset();                           // a save loaded or a new game: the live step forgotten
		struct Whisper { std::string title, info; int id; int group = 0; std::string text; };  // a card in the altar's Whispers: its title, a short note, what a click replays, its sub-tab (0 the voice, 1-4 a wonder)
		bool  Named();                           // the voice has said its name (Felldir) - six altars awake
		std::string GroupName(int a_group);      // a Whispers sub-tab's name
		std::vector<Whisper> Whispers(int a_town);  // the altar's whispers: a card more for each step found
		void  Replay(int a_id);                  // a whisper card clicked: Felldir says it again
		bool  Strip(std::string& a_title, std::string& a_goal, float& a_frac, float& a_timer);  // the step under way in this city (under the compass)
		int   Speaking();                        // the card whose whisper is being said (-1 none)
		// (Noah, 2026-11-24) the altar's Talk: the topics 1-4 (0 is the greetings), what you can ask now, and Felldir's answers
		struct TalkRow { int prompt; std::string ask; bool heard; };
		std::vector<TalkRow> TalkRows(int a_town, int a_topic);  // what you can ask now, in this topic
		int   TalkNew(int a_town, int a_topic);   // how many of them not yet asked
		void  TalkOpen(int a_town);               // the Talk section opened: a greeting
		void  TalkTopic(int a_town, int a_topic); // a topic opened (all of it heard: "nothing more... not yet")
		void  TalkAsk(int a_town, int a_prompt);  // asked: its lines, one after another
		void  TalkBye(int a_town);                // leaving an altar you talked at: a goodbye
		int   TalkSaying();                       // the prompt whose answer is being said (-1 none)
		std::string Line();                      // your class's quest, for the guide
		float DamageMult();                      // (retired: 1)
		bool  ShadowStep();                      // (retired: false)
		void  DevStep(int a_town);
		bool  DevOpen();                         // (dev: egg) the wonders' quests open whatever the freed cities
		void  Dev(std::string_view a_cmd, std::string_view a_arg);  // egg <pride|eye|stone|oath>, eggjump <n>, eggnext, eggto, eggsay, eggsign, eggreset
	}

	// (Noah) the night's atmosphere (src/Atmos.cpp)
	namespace Atmos
	{
		void Lightning(float a_intensity);  // a flash over the sky, thunder after it (0..1)
		void Tick(float a_delta);
	}

	// (Noah) the night's score, records and style points (src/Stats.cpp)
	namespace Stats
	{
		struct Line { int kills = 0, heads = 0, best = 0, septims = 0, revives = 0, style = 0, waves = 0, minis = 0, night = 0, trials = 0; };
		struct Records { int bestNight = 0, kills = 0, heads = 0, nights = 0, minis = 0, bestStreak = 0, quests = 0, wonders = 0, trials = 0; };
		struct Friend { std::string name; Line line; };
		enum Kind { kMiniBoss, kRevive, kWave, kQuest, kWonder, kTrial };
		void OnKill(RE::Actor* a_dying, bool a_gun, bool a_head, bool a_melee, bool a_bow, float a_dist);
		void Style(std::string_view a_tag, int a_points);  // a style bonus: the points and the tag by the septims
		void OnHurt();                                     // the streak ends
		void OnEarned(int a_septims);
		void Note(Kind a_kind);
		void NightBegins(int a_night);
		void NightEnds(int a_night);
		Line Tonight();
		Line LastNight();
		Records Lifetime();
		void Heard(std::uint64_t a_from, const std::string& a_name, const Line& a_line);
		std::vector<Friend> Party();
	}

	namespace Tasks
	{
		void Add(std::function<void()> a_task);    // on the main thread (SKSE's queue, or ours when loaded as the .asi)
		void AddUI(std::function<void()> a_task);
		void Drain();                              // ours: from the Present hook
		void Later(float a_seconds, std::function<void()> a_task);  // on the main thread, after a while (one timer thread for all)
		void Retire(RE::Actor* a_actor, float a_deleteAfter = 1.5f); // an actor of ours put away: effects ended, fight ended, turned off now, deleted later
	}

	namespace Watchdog
	{
		void Beat();   // a frame was drawn (from Present)
		void WorldLoaded();   // a load finished: the player should update soon
		void PlayerTicked();  // it did
		void Doing(const char* a_what);   // (Dec 23) what our frame is at, for the crash log
		void KeepZone(bool a_first);   // (Dec 23) Skyrim's own "no zone" record: its beginning kept (true, once the data is in) or set right again (before a load)
		void WatchZone();              // (dev) names whoever writes over it
		void Start(bool a_onMainThread);  // the thread that logs where the game is stuck when frames stop
	}

	namespace Hud
	{
		void DevInvX(float a_x);   // (Dec 23) the inventory model's sideways nudge, tried live
		bool DataReady();   // Skyrim has read its data (our plugin's forms can be looked up)
		// (Noah: Edge UI is the game's UI) our compass, vitals, equip cards, health and boss bars, quest list and markers,
		// crosshair and party panel stand down: Skyrim's own HUD (Edge UI, TrueHUD) shows them
		inline constexpr bool kEdgeHud = true;
		inline constexpr bool kOwnBars = true;
		inline constexpr bool kTally = true;    // (Noah, Nov 27: his In-game UI direction, Ember Tally - src/HudTally.inl)  // (Noah: our own health, stamina and magicka plate instead of Edge UI's bars - with the shout's cooldown round it)
		// (Noah, Dec 3: "skip Untarnished UI and just use Dear Diary Dark Mode" for the screens he picks, "use my mods UI for the rest of
		// them" - his picks in the workshop's In-game UI > Dear Diary) where he picked Dear Diary's, ours steps aside for Skyrim's own
		// screen in Dear Diary's look: the Inventory and Magic, the Tab menu, the Skills screen's frame, the cursor in Skyrim's menus,
		// and Skyrim's own Activate prompt (its button and line too). Ours stay: the main menu, loading, rest, the HUD's bars, compass,
		// night and tally, shout meter and Cursed Essence, quick loot, the altar and every screen of the mod's own.
		inline constexpr bool kDiaryItems = true, kDiaryTween = true, kDiarySkills = true, kDiaryCursor = true, kDiaryPrompt = true;
		struct State
		{
			bool        inGame{ false };
			// the nearest shrine's orb on screen (x, y 0..1; r its radius in screen heights): its flame aura is drawn there
			bool        orbOn{ false };
			float       orbX{ 0 }, orbY{ 0 }, orbR{ 0 }, orbFade{ 0 };
			bool        orbAim{ false };  // the orb is in the crosshair: Activate opens the shrine
			int         round{ 0 };
			bool        nightActive{ false };
			int         wave{ 0 }, waves{ 0 }, waveLeft{ 0 }, waveSize{ 0 };  // (Noah: BO3 waves) this night's wave, how many, the dead still to kill in it
			float       waveRest{ 0 };    // seconds until the next wave rises
			std::vector<std::array<float, 4>> lastDead;  // (the round flow) a wave's last three: screen x, y, in front (1/0), distance
			std::string waveTheme;          // a themed wave's name ("GOBLIN RAID"), else empty
			std::uint32_t waveThemeColor{ 0 };
			// a night (round) is being fought; otherwise round = nights survived
			int         points{ 0 };
			std::string banner;
			float       bannerTime{ 0 };
			float       bannerTotal{ 0 };
			std::string sayWho, sayLine;  // (a townsperson speaks: a subtitle)
			float       sayTime{ 0 };
			float       dread{ 0 };       // (surrounded: 0..1, the screen's edges darken a little)
			int         lastGain{ 0 };
			float       gainTime{ 0 };
			float       hitTime{ 0 };
			bool        hitKill{ false };
			bool        hitHead{ false };  // (hit feedback) a headshot: the marker in gold
			float       hurtDirT{ 0 }, hurtDir{ 0 };  // (hit feedback) a blow from where you can't see: its side (radians from your facing), and its fade
			float       kickT{ 0 };                   // (hit feedback) a big blow: the screen's edge flinches
			// (Noah: "BO3 death instead of reloading a save") the fall's screen: seconds since you fell (-1 none), the night as it
			// stood, and how near you are to rising (0..1)
			float       deathT{ -1 };
			int         deathNight{ 0 }, deathWave{ 0 }, deathWaves{ 0 }, deathKills{ 0 }, deathHeads{ 0 }, deathBest{ 0 }, deathSeptims{ 0 }, deathPerks{ 0 };
			float       deathRise{ 0 };
			bool        deathReady{ false };  // (a press rises now)
			bool        deathLoading{ false };  // (your last save is being loaded)
			float       headBurstT{ 0 };  // a headshot kill's white flash at the crosshair
			float       lightningT{ 0 }, lightningI{ 0 };  // the sky's flash (seconds left, strength)
			bool        eggDark{ false };                 // a hidden quest's dark (Riften's, Dawnstar's dream)
			std::vector<Eggs::Whisper> whispers;          // the altar's hidden quest: its whispers, as cards (empty: none yet)
			int         whisperSpeaking{ -1 };         // the card being said now
			int         whisperGroup{ -1 };            // the Whispers sub-tab open (-1 none)
			bool        whisperNamed{ false };         // the voice has said who it is
			// (Noah, 2026-11-24) the altar's Talk: its four topics (each with how many not yet asked), the one open, what it lists
			bool        talkOn{ false };
			std::array<int, 5> talkNew{};              // topics 1-4: not yet asked (0 unused)
			std::array<bool, 5> talkAny{};             // topics 1-4: anything to ask at all
			int         talkTopic{ 0 };                // the topic open (1-4; 0 none)
			std::vector<Eggs::TalkRow> talkRows;       // the open topic's prompts
			int         talkSaying{ -1 };              // the prompt being answered now
			float       nightProgress{ -1 };              // 0..1 through the night's waves (-1: not fighting)
			std::string styleTag;         // a style bonus ("+40 MULTI-KILL") by the septims
			float       styleTime{ 0 };
			std::uint32_t perks{ 0 };    // bitmask
			int           perkSlots{ 4 };   // the slots open tonight (the rest shown faint, locked)
			std::array<int, 32> perkStacks{};  // how many of each blessing (they stack)
			float       countdown{ 0 };  // seconds until the next night starts (0 = none)
			float       hp{ 0 }, hpMax{ 0 }, mp{ 0 }, mpMax{ 0 }, sp{ 0 }, spMax{ 0 };
			float       hurtTime{ 0 };   // red vignette after taking a hit
			float       noise{ 0 };      // how loud you've been tonight (0..1: full, a Volatile hears you)
			bool        perkMenu{ false };
			std::string bossName;  // empty = no boss
			float       bossHp{ 0 };
			bool        bossEnraged{ false };
			int         perkSel{ 0 };
			int         altarFocus{ 0 };   // the altar's focused row (Shops Row)
			int         altarOpen{ 210 };  // the Echo Altar's open section (210 kit, 211 Armory, 212 perks, 213 Thu'um and dragon, 214 trials, 215 whispers, 217 talk; 0 none)
			int         shrineShout{ -1 };   // a Thu'um to learn at the altar
			// (the altar rework) your kit and the Armory (Kit.cpp)
			struct KitLine { int id{ 0 }; std::string name, info; int tier{ 0 }, asc{ 0 }, cost{ -1 }; bool can{ false }, carried{ true }; std::uint32_t color{ 0xC8B48C }; };
			std::vector<KitLine> kitLines, armoryLines;
			float                armorBonus{ 0 };   // the class's armour from its upgrades (0..0.3)
			int         dragonBond{ 0 };   // the glider's dragon: its bond (0-3)
			bool        bondLocked{ false };
			std::vector<std::array<float, 4>> motes;  // (Noah: the dead give up their essence) screen x, y (0-1) over the head of the one killed, its age in seconds, the essence it gave
			int         freedCount{ 0 }, forgeAt{ 3 };  // Echo Altars freed; the reforge opens at this many
			// the altar's trials (the city still held): which are done, the one under way, the controller's pick, each with tonight's numbers
			bool        trialsOn{ false };
			bool        altarFreed{ false };  // (Noah: "Curse Lifted") this altar's city is freed
			std::vector<std::array<float, 3>> freedAltars;  // the freed cities' Echo Altar map icons (world x, y, z): gold on the world map
			bool                  tabletOn{ false };   // the Tablet of Mysteries: where it stands (its map icon)
			std::array<float, 3>  tabletAt{};
			// (Noah, Dec 3 pick: "Map B, with the cities" - Skyrim's paper map kept as it is, our parts over it) the ten cities for the
			// map's side panel and its markers, where you are, and when the next night falls
			struct MapCity { std::string name; bool freed{ false }, found{ false }, placed{ false }; int steps{ 0 }; std::array<float, 3> at{}; };
			std::vector<MapCity>  mapCities;
			std::string           mapPlace, mapHold, mapNight;
			bool                  objWorldOn{ false };
			std::array<float, 3>  objWorld{};          // the objective's world point (its ember mark on the map)
			float                 tabletWear{ -1.0f }; // the donated weapon's uses left 0..1 (-1: none) - its durability bar
			int                   souls{ -1 };         // (the Soulcaller's Staff) souls gathered, of soulsMax (-1: not drawn)
			int                   soulsMax{ 8 };
			std::string           tabletName;
			int                   tabletRarity{ 0 }, tabletUses{ 0 };   // (its uses ring: the rarity's colour, the uses left)
			float                 holdFrac{ -1.0f };   // (the Tablet: hold Activate) 0..1 while held (-1: not drawn)
			std::string           holdText;            // what holding does ("to roll the tablet")
			int         trialDone{ 0 }, trialActive{ 0 }, trialSel{ 0 }, trialNext{ 0 };  // trialNext: the one to take up next (in order)
			std::array<std::string, 5> trialDesc;
			std::array<std::string, 5> trialTitle;   // (Dec 16) the altar's four, drawn from the pool
			std::array<int, 5>         trialKind{ -1, -1, -1, -1, -1 };   // (Dec 19) their gen::TrialId - the card's picture
			std::string trialCity, trialBoss, trialBossLine, trialLock;  // (trialLock: why the altar's trials are shut)
			float       questTimer{ -1 };  // the trial under way: seconds left on its clock (-1 none)
			bool        questWarn{ false };  // ...and it is in danger (time short, health low)
			float       pulseT{ 0 }, pulseX{ 0.5f }, pulseY{ 0.5f };  // a freed shrine's wave (seconds left, its screen spot)
			bool        pulseOn{ false };
			int         nightEvent{ -1 };   // gen::kEvents index while it runs
			std::string questCity, questTitle, questGoal;  // the city's current curse quest (empty = none)
			std::string questSub;                          // (the trials remade) a second line under it: the altar voice's riddle
			float       questFrac{ 0 };
			int         questStep{ 0 };
			std::string sanctuary;         // in a freed city at night: its name
			std::string loreTitle, loreText;
			std::string slainTitle, slainLine;  // (Noah) a Dragon Priest slain: "<name> has been slain" / "<weapon> received"
			float       slainTime{ 0 }, slainTotal{ 0 };
			float       loreTime{ 0 }, loreTotal{ 0 };
			// (Noah: no Word Walls) the altar's heart-stone teaching its city's Thu'um: the three words rise from its runes one by one
			std::string revealW[3], revealT[3], revealName;
			bool        skipHint{ false };  // Helgen can be skipped now: its line shows (Intro)
			float       skipFrac{ 0 };      // how far the hold has come
			float       revealTime{ 0 };
			std::uint32_t revealColor{ 0 };
			float       wardFrac{ 0 };     // kindling a ward-fire
			std::string questNote;        // quest news in the tracker
			// the quest's objective marker: where on screen (0..1), in front of you or not, how far (units), what
			// floating health bars over the wounded undead near you (screen x, y 0..1, health 0..1, a name for the great ones)
			struct EnemyBar { float x, y, frac, scale; std::string name; std::uint32_t color; std::uint32_t id{ 0 }; int rank{ 0 }; int fury{ 0 }; std::uint32_t debuffs{ 0 }; float debuffLeft[16]{}; };  // rank 0 risen, 1 elite / great, 2 champion, 3 another foe; fury: the fire round it (0 none, 1 special, 2 elite, 3 champion)
			std::vector<EnemyBar> enemyBars;
			// the ritual circle (Circle / Hold rites): its words over the altar, progress, reset flash
			bool        ringOn{ false }, ringHold{ false };
			bool        ringLabelOn{ false };  // where its words stand on the screen: over the altar, fixed (not chasing the ring)
			float       ringLabelX{ 0 }, ringLabelY{ 0 };
			float       ringFrac{ 0 }, ringFlash{ 0 };
			int         ringSeconds{ 0 }, ringInside{ 0 };
			std::string ringHead, ringSub;    // (the trials remade) its words, when a trial counts the dead rather than seconds
			bool        objOn{ false }, objFront{ false };
			float       objX{ 0 }, objY{ 0 }, objDist{ 0 };
			std::string objLabel;
			float       objAng{ 0 };  // the objective's bearing from you (radians, 0 north, clockwise)
			// the compass (The Curse of Alduin's own, over Skyrim's hidden one): which way you face, and what lies around you
			struct CompassMark { float ang, dist; int kind; std::string label; int icon = -1; bool known = true; float wx = 0, wy = 0; bool world = false; std::uint32_t id = 0; int tint = 0; };  // tint: an Echo Altar's state (1 cursed green, 2 freed blue)  // icon: the map marker type (its map icon)  // kind: 1 rite, 2 shrine, 3 city, 4 town, 5 dungeon, 6 place, 7 friend, 8 undead, 9 boss
			bool        compassOn{ false };
			float       heading{ 0 };
			float       shoutCd{ 0 };     // your shout's cooldown still to run (1 just shouted .. 0 ready), on the shout card
			float       shoutReady{ 0 };  // a flash on it the moment it is ready again (1 .. 0)
			float       shoutLeft{ 0 };   // ... in seconds
			std::string shoutName;        // the shout (or power) you have equipped - the shout card under the spell dock
			std::vector<CompassMark> compass;
			std::vector<CompassMark> compassDead;   // the dead round you, every frame (their places, not bearings)
			float       meX{ 0 }, meY{ 0 };       // where you stand, every frame (the marks' bearings are worked out from it as drawn)
			struct QuestMark { float x, y, dist; bool front; std::string label; };  // a quest's target on the screen (0..1), drawn in our style
			std::vector<QuestMark> qmarks;
			// the quests chosen in the journal (Skyrim's and the Echo Altar's rites alike), top left: name and open goals
			struct Tracked { std::string title; std::vector<std::string> goals; };
			std::vector<Tracked> tracked;
			// sneaking (our own detection meter, in place of Skyrim's eye): how aware the most watchful one is, and who
			struct Watcher { float ang, aware; bool seen; };  // ang: bearing from where you look (radians); aware 0..1
			bool        sneaking{ false };
			float       aware{ 0 };       // 0 hidden .. 1 seen
			bool        seen{ false };
			std::vector<Watcher> watchers;
			struct LootItem { std::string name; int count, value; float weight; int kind; };  // kind: 0 misc, 1 gold, 2 weapon, 3 armor, 4 potion, 5 ingredient, 6 book, 7 scroll, 8 ammo, 9 soul gem, 10 key
			bool        lootOn{ false };
			bool        ownAim{ false };   // something of ours under the crosshair: Skyrim's own prompt hidden
			// (Noah: High Hrothgar's hall - the wonders and Alduin's Bane floating to be taken up, the fiery pillar's menu)
			std::string hallAim;            // the floating thing in your sights: what Activate / left click does ("" none)
			struct HallRow { std::string title, desc, state; bool live; int pic = -1; };   // (pic: Dec 19, his Pillar pictures - 0 Bane, 1 Regalia, 2 Bones, 3 Endless, 4 Again)
			bool        hallMenu{ false };
			std::string hallTitle;
			std::vector<HallRow> hallRows;  // the last is Leave
			int         hallFocus{ 0 };
			std::string lootTitle, lootNote;
			std::vector<LootItem> loot;
			int         lootSel{ 0 };
			std::uint32_t objColor{ 0xD6B260 };
			float       questNoteTime{ 0 };
			// (Noah: Skyrim's own and other mods' weapons and spells shown too) what is in each hand when it is not ours:
			// kind 0 none, 1 weapon, 2 bow / crossbow, 3 spell, 4 shield, 5 staff, 6 torch or other; its name, and its damage
			// (weapons) or magicka cost (spells); both hands the same two-handed thing: shown once
			std::array<int, 2>         skyKind{ 0, 0 };
			std::array<std::string, 2> skyName;
			std::array<int, 2>         skyValue{ 0, 0 };
			std::array<std::uint32_t, 2> skyColor{ 0, 0 };
			std::array<int, 2> handSpell{ -1, -1 };   // the Coffer spell in each hand (Arcana index; 0 left, 1 right)
			std::array<int, 2> handCost{ 0, 0 };      // what each costs you now (magicka; a second, for a channelled one)
		};
		State&      Edit();
		std::mutex& Lock();
		void        Banner(std::string a_text, float a_seconds = 4.0f);
		int         TakeMapTravel();   // (Map B) a freed city picked in the map's panel to travel to (-1: none) - the game thread takes it
		void        QuestBanner(std::string a_text, float a_seconds);  // (log only, 2026-11-23: no quest lines across the screen)
		void        Subtitle(std::string a_text, float a_seconds);     // a spoken line in the HUD's own subtitle line (Edge UI), if the MCM's subtitles are on
		void        WeaponCard(std::string a_title, std::string a_text, float a_seconds);   // (Noah, Nov 26 doc) the held weapon's lore card, bottom right
		void        Edge(std::uint32_t a_rgb, float a_k);   // (a crushed perk rune's light going into you) a breath of its colour at the screen's edge, now
		void        Shade(float a_k);   // (Dec 22, Nightfall) how deep in your own shadow you are: the view's edges dim and cold
		void        Hint(std::string a_text, float a_seconds);         // a weapon's hint across the screen (the Carian Wand, the Flask Lock Pistol - the only ones left)
		void        ShoutLearned(std::string_view a_name, std::string_view a_words);  // the shout-learned pop-up (the one banner still shown)
		void        Say(std::string a_who, std::string a_line, float a_seconds = 4.5f);  // a townsperson's words, as a subtitle
		void        Essence(const RE::NiPoint3& a_at);  // a kill's essence flies from the body to your count
		void        Lore(std::string a_title, std::string a_text, float a_seconds = 14.0f);
		void        Whisper(std::string a_title, std::string a_text, float a_seconds = 12.0f);
		void        Moment(std::string a_line, std::string a_text, float a_seconds = 5.0f);
		inline void Moment(std::string a_line, float a_seconds) { Moment(std::move(a_line), std::string{}, a_seconds); }   // (Dec 20, his pick: the main story's moments, a city freed) shown as a whisper card even with banners off   // (Dec 19) a whisper card chosen: shown even with the lore cards off
		void        Slain(std::string a_title, std::string a_line, float a_seconds = 7.0f);  // a Dragon Priest's fall and his weapon received (never switched off)
		void        SetPopups(bool a_on);  // the one-time cards on or off (kept across restarts)
		void        ClearMessages();  // the Banner, the Lore card and their queues emptied (a load)
		void        WordReveal(int a_shout);
		bool        PadLast();                                // the last input was a controller (prompts follow it)
		void        NotePad();                                // a stick moved: the player is on a controller
		std::string PadWord(std::string_view a_xbox);         // a pad button's name as the player's pad prints it (A -> Cross with PlayStation icons)  // the altar's runes give up a shout's three words (Curse::ClaimRelic)  // a scroll of the Curse
		void        Install(bool a_dataLoaded = true);   // the Present hook (early: at the first menu, the launch's loading screen only)
		void        OnClick();  // a left click (menus: the party panel's buttons)
		void        OnMouseMove(float a_dx, float a_dy);  // raw mouse movement (the menu cursor never sticks)
		void        OnMenuButton(const RE::ButtonEvent* a_b);
		void        InstallInputGate();
		void        OnLeftStick(float a_x, float a_y);  // the world map: the left stick moves the cursor  // main menu: pad / arrow keys over our words
		std::pair<float, float> LeftStick();   // (the left stick now: the altar's menu steps through it)
		void        DevMenuPick(const std::string& a_text);  // dev: press a main-menu word
		void        IntroStart();             // the Curse of Alduin intro film (once, for a new character)
		bool        IntroActive();
		bool        IntroBusy();
		void        StartReveal();   // (Dec 20) the new character's intro, after the survival choice
		void        DevAnswer(bool a_yes);   // dev 'mainlist -1|-2'
		bool        RevealOn();
		void        DevMain(int a_index);              // DevTools: press a main-list entry
		void        DevParty(const std::string& a_what);  // DevTools: host / invite / leave  // the film, or the black before or after it (a new character's arrival)
		void IntroVeil(float a_seconds, bool a_instant = false);  // black over the game for a while (a new character's trip to Riverwood, before the film)
		void AfterCharacterMade();  // the race menu closed on a new character: a moment of black, then the game, and the first save
		void        IntroSkipHeld(bool a_held);
	}

	namespace DevTools
	{
		void PollFromRender();
		void CaptureIfRequested(ID3D11DeviceContext* a_context, IDXGISwapChain* a_swap);
		void RunQueuedOnMain();
		void RunQueuedInGame();
		bool HudOff();  // DevTools 'hud 0': our overlay draws nothing (art captures)
		void PressKey(RE::INPUT_DEVICE a_device, std::uint32_t a_id, float a_hold);  // through Skyrim's input queue, as if pressed
	}

	// (Noah, Dec 5) no grass in our own objects: the Echo Altars, their Echo Stones and the Tablets' plinths (src/GrassGuard.cpp)
	namespace GrassGuard
	{
		void        Install();
		std::string Report();
	}

	namespace Events
	{
		void InstallMenuWatch();
		void InstallLoadGuard();  // (a save holding an extra twice no longer crashes as it loads)
		void NoteLevelShare();    // (Dec 5) XP given for a trial or a city freed - the kill guard lets it through
		void OurSkillXp(RE::ActorValue a_av, float a_points);   // (Dec 14, E1/E2) skill XP for a kill by one of our weapons or spells (Skyrim's own use path)
		bool OurKillXpWindow();   // (Dec 5) one of ours just died, no trial XP due: XP now is the kill's, and is taken back
		void FreeCamTick();       // (the free camera: the mod's frame from the screen's frame, since Skyrim stops updating you)
		// (Noah: "I wasn't getting Cursed Essence from every kill") who last laid a blow on one of the dead: 1 you, 2 your
		// summons and allies. A death whose killer isn't ours (none, one of the dead's own blasts, a guard) still pays its
		// toucher, if the blow was within a few seconds.
		void NoteTouch(RE::Actor* a_z, int a_who);
		int  Toucher(RE::Actor* a_z, float a_secs);
	}

	// (Noah: "each class has its set starting gear that can be scaled as the player progresses") the altar rework: your
	// class's kit and Armory, every item on one tier curve (Base, I, II, III Legendary, then Ascends), gated by cities freed;
	// your armour from your upgrades (Kit.cpp)
	namespace Kit
	{
		void  OnKitGiven(int a_cls);              // a class's starting kit handed over: those items are owned
		int   ClaimAll(int a_cls);                // every owned thing not in your pack, into it (-1: a menu in the way)
		void  Fill(Hud::State& a_h);              // the altar's lines (under the Hud lock)
		std::vector<int> Rows();                  // the altar's rows for the kit (their ids, in order: kit, Armory)
		bool  Select(int a_id, RE::TESObjectREFR* a_altar);  // a kit row taken: upgrade (or take it out of the chest); an Armory row: buy
		int   NightGate(int a_next);              // the night a tier opens (1 Tier I: 3, 2: 7, 3 Legendary: 12, 4+ Ascend: 18)
		bool  NightLocked(int a_next);            // that tier not yet open tonight (the test kit: never)
		void  OnPriestSlain();                    // a Dragon Priest fell: 3,000 Essence
		int   Tier(int a_item);                   // its upgrades (0 Base .. 3 Legendary, then Ascends); -1 not owned
		int   TierOfWeapon(const RE::TESForm* a_w);   // a kit weapon's upgrades (-1: not one)
		void  SyncWeapons(bool a_reequip);            // the kit's weapons as their tiers make them (names, damage, looks)
		int   FlaskTier(int a_el);  // an Alchemist's flask's tier (-1: not owned)
		int   MadTier();     // the Madness Sword drawn in your hand: its tier (-1: not drawn)
		int   RiftTier();                         // the Riftblade's upgrades (0..)
		int   ArmourTier(int a_cls);              // (the class armour sets) the set's upgrades (0..), -1 not owned
		int   ArmourRating(int a_cls);            // 10, and 10 more for each of its upgrades
		float ArmorResist();                      // 0 .. 0.20 of the night's blows taken off (5% a set tier)
		std::string MiniBossSpoils(int a_night);  // a mini-boss's spoils by where your class stands: an open Armory item, else a free upgrade, else essence
		float ArmorAscendMult();                  // 1 + 5% for each Ascend of the class's armor set (on all your side deals the dead)
		float AuraCostMult();                     // (co-op) a Destruction mage in the party: spells cost less
		float AuraMeleeTaken();                   // (co-op) a Spellsword in the party: blows land softer
		bool  PartyHas(int a_cls);                // another player in the party plays that class
		void  HeardClass(std::uint64_t a_from, int a_cls);
		void  OnPlayerHit(RE::Actor* a_target, const RE::TESForm* a_source);  // your blow landed (the Spellsword set's magicka)
		void  Tick(float a_delta);
		std::vector<std::uint8_t> State();        // co-save 'KIT1'
		void  SetState(const std::vector<std::uint8_t>& a_v);
		void  Revert();
		void  DevAll();                          // dev: every class's whole kit at its highest tier
		void  DevBase();                         // dev: every class's whole kit owned, at Base
		void  DevTestKit();                      // the test kit: every class's whole kit at Tier III
		bool  LadderLive(int a_cls, std::string_view a_label);   // that class still offers that ladder
		bool  Loaded();                           // this save carries the rework's record
		void PriestDrop(int a_town);  // (Noah: "all players receive the weapon") a city's Dragon Priest slain: his weapon to you, and the card
		void  DevGiveClass(int a_cls, int a_tier);  // (the Tester's Kit) one class's whole kit at a tier (0 Base, 1-3 Tier I-III, 4-13 its Ascends)
	}

	// (Noah, 2026-11-26: his workshop picks in the game - src/Picks.cpp, the values in src/WorkshopPicks.h)
	namespace Picks
	{
		void  Install();                                             // the hit's hold: the striker's and struck one's animation only
		void  OnDataLoaded();                                        // Skyrim's own weapon sounds to 20%
		bool  Card(std::string_view a_card, std::string_view a_slot, const RE::NiPoint3& a_at);   // an ability's picked sound, if he chose one
		bool  Owner(std::string_view a_owner, std::string_view a_slot, const RE::NiPoint3& a_at); // the same, by the effect's owner (Gun::FxScope)
		bool  OwnerHasSound(std::string_view a_owner);              // its impact replaced (the old shared blast left out)
		bool  Trial(std::string_view a_event, const RE::NiPoint3* a_at = nullptr);   // a trial moment's picked sound
		void  TrialLoop(bool a_on);                                  // Hold the Light: standing inside
		void  WeaponDrawn();
		void  WeaponSheathed();                                      // its picked sheathe sound
		void  SpellSound(RE::FormID a_spell, bool a_land, const RE::NiPoint3* a_at);   // (his Sounds tab) one of the altar's spells: its ladder's cast or landing
		void  WeaponSwing(bool a_power);                             // its picked swing or heavy sound
		void  WeaponHit(const RE::NiPoint3& a_at);                   // its picked hit sound                                         // the weapon in hand's picked draw sound (the Spectral Javelin's fire)
		void  FireAsh(RE::Actor* a_dying);                           // (Noah's death pick) a kill by fire: burned to a pile of ash
		void  SoulTorn(RE::Actor* a_dying);                          // (Noah's death pick) a kill by shadow, spirit or arcane: its soul rises out of it
		bool  HasTrial(std::string_view a_event);                    // a trial moment he gave a sound of its own
		void  OnMeleeHit(RE::Actor* a_target, const RE::TESForm* a_source, bool a_heavy);   // hit-stop, shake, a heavy kill's throw
		void  Hold(RE::Actor* a_actor, float a_seconds);              // that one's animation held still a while (the close call)
		int   Crowd();                                               // the dead near you (counted twice a second)
		void  Tick(float a_delta);
	}

	// (Noah, 2026-11-26) the Tester's Kit: a power that's yours only while CurseOfAlduin_Test.ini sits in SKSE\Plugins (src/TesterKit.cpp)
	namespace Tester
	{
		bool  OnCast(RE::FormID a_spell);
		void  DevOpen();   // (play-tests) the kit's page opened as its cast would
		void  Tick(float a_delta);
		// (Noah, Nov 30: "I want the test kit to automatically update and contain all of the items, weapons, & magic of the most current
		// version of every build. The test kit should also have its own UI ... let me control spawning enemies, freeing echo alters,
		// spawning the bosses and everything I need") its own page (src/HudTester.inl draws it over the paused game): sections, each
		// with its lists, each row with its buttons - built from the plugin itself and the generated tables, so every build's newest
		// items, spells, enemies and bosses are there without anyone adding them
		struct Row
		{
			std::string              name, sub, state;   // state: a short word lit at the right (KNOWN, FREED, ON...)
			std::vector<std::string> acts;               // its buttons
			std::function<void(int)> run;                // a button pressed (on the main thread)
			bool                     head = false;       // a heading between rows (no buttons)
		};
		bool                     UiOpen();     // the page is wanted (the Journal menu opened for it)
		void                     UiClose();
		std::vector<std::string> Sections();
		std::vector<std::string> Subs(int a_section);
		std::vector<Row>         Rows(int a_section, int a_sub);
		std::string              Status();     // the last thing done, for the page's foot
		std::string              Toggles();    // god mode, endless, calm: what's on
	}

	// (Noah, Dec 24-25) the dead cut apart by the killing blow, and broken their own way by frost, lightning, acid and fire (src/Sever.cpp)
	namespace Sever
	{
		void OnDeath(RE::Actor* a_dead);
		void Tick(float a_dt);
		void Clear();
	}
	// (Noah, Dec 24: "Build our own cloth movement") the class sets' capes and robes moved by our own cloth, once FSMP is gone (src/ClothWear.cpp)
	namespace ClothWear
	{
		void Tick(RE::Actor* a_actor, float a_dt);
		void Clear();
	}
}
