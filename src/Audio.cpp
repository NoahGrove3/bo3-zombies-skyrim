#include "CurseOfAlduin.h"

// The Curse of Alduin audio (Spec 12): every sound the mod plays goes through here.
//  - one-shots: 2D (UI, the player's own casts) or 3D (at a reference, following it, or at a point), optionally
//    delayed (a bolt's impact when it lands);
//  - keyed loops (charge hums, the ward circle) that stop on request, and are stopped when their owner dies,
//    unloads or is disabled;
//  - rate limits: the same sound at most every 60 ms, at most 10 world one-shots in any 250 ms, each undead
//    voice event limited per body and idle chatter capped across the horde, so a 40-zombie round stays clear;
//  - voices: each kind of undead (and each champion and the boss) has its own idle, attack, hurt and death set;
//    dead and despawned bodies are never voiced;
//  - music through Skyrim's own music system (the music slider, ducking, fade-outs): the main menu track
//    (sMainMenuMusic), Grimmvar's fight and a city freed (our MUSC records).
// Sound is always local: in co-op each game plays the cues for what it sees (the host's night state arrives
// over the network, the sounds don't).
namespace coa::Audio
{
	namespace
	{
		using Clock = std::chrono::steady_clock;
		struct Loop
		{
			RE::BSSoundHandle   handle;
			RE::ObjectRefHandle owner;
			bool                owned{ false };
			// (Noah, Dec 20: "make sure all the sound effects in my mod fade in and out so it's not a hard pause or a hard start") a
			// loop starts silent and eases up to its volume over kLoopFadeIn (Tick), and every stop fades (never cut)
			float               target{ 1.0f };
			float               rampT{ 0.0f };
		};
		constexpr float kLoopFadeIn = 0.35f;
		constexpr std::uint16_t kMinFadeMs = 150;
		std::unordered_map<std::uint64_t, Loop>          g_loops;
		std::array<Clock::time_point, gen::kSounds.size()> g_last{};
		std::deque<Clock::time_point>                    g_world;  // recent world one-shots (the voice budget)
		struct Pending
		{
			gen::Sound   s;
			RE::NiPoint3 at;
			float        delay, vol;
		};
		std::vector<Pending> g_pending;
		struct VoiceState
		{
			Clock::time_point idle{}, attack{}, hurt{};
			Clock::time_point flesh{};
			bool              attacking{ false }, died{ false };
		};
		std::unordered_map<RE::FormID, VoiceState> g_voice;
		std::atomic<int> g_statSteps{ 0 }, g_statStepEvents{ 0 }, g_statFlesh{ 0 }, g_statPlays{ 0 }, g_statFails{ 0 };  // DevTools 'audio'
		std::deque<Clock::time_point>              g_idles;  // horde-wide idle chatter

		// (Noah, Dec 24, his playtest: "my audio completely cut off and heard a constant high pitch sound until I closed the game" - as on Dec
		// 16) what can wedge Skyrim's mixer, each now shut out here, for every sound of ours:
		//  - a loop asked for every frame that would not hold (its owner's body not there for a moment - a wraith still in its portal - or its
		//    voice taken by the game) was started afresh every frame, eighty a second, past every budget: a key waits longer after each
		//    failed start (RetryAt), and only kMostLoops play at once
		//  - footfalls and Skyrim's own sounds played by us went round the budget: every start now passes Room()
		//  - a volume or a place that is not a number (a ragdoll's bone thrown to infinity) poisons the whole mix: never handed on
		//  - footfalls came on the animation's own threads while the main one played: they are played on the main thread now
		constexpr std::size_t kMostLoops = 28;
		std::unordered_map<std::uint64_t, std::pair<Clock::time_point, float>> g_retry;   // (when a key may start again; how long it waits after that)
		std::atomic<int> g_statRefused{ 0 }, g_statBadNumber{ 0 }, g_statLoopStarts{ 0 }, g_statLoopHeld{ 0 };
		bool Sound3(const RE::NiPoint3& a_p) { return std::isfinite(a_p.x) && std::isfinite(a_p.y) && std::isfinite(a_p.z) && std::abs(a_p.x) < 1.0e7f && std::abs(a_p.y) < 1.0e7f && std::abs(a_p.z) < 1.0e7f; }
		float Vol(float a_v)
		{
			if (std::isfinite(a_v)) return std::clamp(a_v, 0.0f, 1.0f);
			++g_statBadNumber;
			return 0.0f;
		}
		// room for one more start in the mix: at most 24 of ours in any second (the small ones - footfalls - only while there's plenty)
		bool Room(bool a_small)
		{
			static std::deque<Clock::time_point> all;
			const auto now = Clock::now();
			while (!all.empty() && now - all.front() > std::chrono::seconds(1)) all.pop_front();
			if (all.size() >= (a_small ? 14u : 24u)) { ++g_statRefused; return false; }
			all.push_back(now);
			return true;
		}
		bool MayLoop(std::uint64_t a_key)
		{
			const auto now = Clock::now();
			auto& [at, wait] = g_retry[a_key];
			if (now < at || g_loops.size() >= kMostLoops) { ++g_statLoopHeld; return false; }
			// (a key that lasted a good while starts from the beginning again; one asked for again at once waits 0.5, 1, 2, then 4 s)
			wait = now - at > std::chrono::seconds(10) ? 0.5f : std::clamp(wait * 2.0f, 0.5f, 4.0f);
			at = now + std::chrono::milliseconds(static_cast<int>(wait * 1000.0f));
			++g_statLoopStarts;
			return true;
		}

		RE::BGSSoundDescriptorForm* Desc(gen::Sound a_s)
		{
			static std::array<RE::BGSSoundDescriptorForm*, gen::kSounds.size()> cache{};
			static std::array<bool, gen::kSounds.size()>                       tried{};
			const auto i = static_cast<std::size_t>(a_s);
			if (i >= cache.size()) {
				return nullptr;
			}
			if (!tried[i]) {
				// (Dec 2, his crash at launch: the main menu's bed asked for its sound on the launch's loading screen, before the game's
				// forms exist - the data handler not there yet) nothing until the forms are loaded, and asked again then
				// (Dec 2, his playtest: the menu's embers never played - asked for before our plugin was read, the miss was kept for
				// good) a miss is not kept: asked again next time, so it is found once the plugin is in
				auto* dh = RE::TESDataHandler::GetSingleton();
				if (!dh || !Hud::DataReady()) {   // (never while the game is still reading its plugins)
					return nullptr;
				}
				auto* f = dh->LookupForm(gen::kSounds[i].localId, gen::kSounds[i].plugin);
				cache[i] = f ? f->As<RE::BGSSoundDescriptorForm>() : nullptr;
				if (cache[i]) {
					tried[i] = true;
				} else {
					static std::array<bool, gen::kSounds.size()> told{};
					if (!told[i] && dh->LookupLoadedModByName(gen::kSounds[i].plugin)) told[i] = true, logger::warn("audio: {} missing", gen::kSounds[i].editorId);
				}
			}
			return cache[i];
		}

		bool Allow(gen::Sound a_s, bool a_world)
		{
			const auto now = Clock::now();
			auto&      last = g_last[static_cast<std::size_t>(a_s)];
			if (now - last < std::chrono::milliseconds(110)) {
				return false;  // the same sound twice in one beat (two events for one hit)
			}
			// (Dec 16, his playtest: "my entire audio cut off and it was a constant ringing sound then i went to the menu and it crashed" -
			// the Catalyst beam held on the horde for minutes, each of its ticks starting element impacts on every one it held: Skyrim's
			// voices ran out, its audio thread wedged, and the menu's next click waited on it for good) every sound of ours, not only
			// the horde's, keeps to a budget: 8 starts in any quarter second, 40 in any two seconds
			{
				static std::deque<Clock::time_point> ours;
				while (!ours.empty() && now - ours.front() > std::chrono::seconds(2)) ours.pop_front();
				int recent = 0;
				for (auto it = ours.rbegin(); it != ours.rend() && now - *it < std::chrono::milliseconds(250); ++it) ++recent;
				if (recent >= 8 || ours.size() >= 40) return false;
				ours.push_back(now);
			}
			if (a_world) {
				while (!g_world.empty() && now - g_world.front() > std::chrono::milliseconds(250)) {
					g_world.pop_front();
				}
				if (g_world.size() >= 10) {
					return false;  // the horde's budget is spent this instant
				}
				g_world.push_back(now);
			}
			if (!Room(false)) return false;
			last = now;
			return true;
		}

		// (Noah, Dec 1: "if i want to use multiple takes for a single action make the sounds alternate with the takes used") a sound
		// with several takes plays them in turn: its record keeps all of them, and just before each play only the next one is left
		// in it (Skyrim picks among a record's files at random as the sound is built)
		void NextTake(RE::BGSSoundDescriptorForm* a_d)
		{
			auto* sd = a_d ? skyrim_cast<RE::BGSStandardSoundDef*>(a_d->soundDescriptor) : nullptr;
			if (!sd) return;
			static std::unordered_map<RE::BGSStandardSoundDef*, std::pair<std::vector<RE::BSResource::ID>, std::size_t>> takes;
			auto it = takes.find(sd);
			if (it == takes.end()) {
				std::vector<RE::BSResource::ID> all;
				for (const auto& id : sd->soundFiles) all.push_back(id);
				it = takes.emplace(sd, std::make_pair(std::move(all), std::size_t{ 0 })).first;
			}
			auto& [all, n] = it->second;
			if (all.size() < 2) return;
			sd->soundFiles.resize(1);
			sd->soundFiles[0] = all[n++ % all.size()];
		}

		bool Start(RE::BSSoundHandle& a_h, gen::Sound a_s, RE::TESObjectREFR* a_follow, const RE::NiPoint3* a_at, float a_vol)
		{
			if (a_at && !Sound3(*a_at)) { ++g_statBadNumber; return false; }
			if (a_follow && !Sound3(a_follow->GetPosition())) { ++g_statBadNumber; return false; }
			auto* d = Desc(a_s);
			NextTake(d);
			if (!d || !RE::BSAudioManager::GetSingleton()->GetSoundHandle(a_h, static_cast<RE::BSISoundDescriptor*>(d))) {
				++g_statFails;
				return false;
			}
			++g_statPlays;
			if (a_follow) {
				a_h.SetPosition(a_follow->GetPosition());
				if (auto* node = a_follow->Get3D(); node && Sound3(node->world.translate)) {
					a_h.SetObjectToFollow(node);
				}
			} else if (a_at) {
				a_h.SetPosition(*a_at);
			}
			if (a_vol < 0.999f) {
				a_h.SetVolume(Vol(a_vol));
			}
			return a_h.Play();
		}

		bool Alive(RE::TESObjectREFR* a_r)
		{
			if (!a_r || a_r->IsDeleted() || a_r->IsDisabled() || !a_r->Is3DLoaded()) {
				return false;
			}
			auto* a = a_r->As<RE::Actor>();
			return !a || !a->IsDead();
		}
	}

	void Ui(gen::Sound a_s, float a_vol)
	{
		if (!Allow(a_s, false)) {
			return;
		}
		RE::BSSoundHandle h;
		Start(h, a_s, nullptr, nullptr, a_vol);
	}

	// The intro's narrator: one line at a time on its own handle, so a skip (or the film's end) cuts it off cleanly.
	void Voice(std::optional<gen::Sound> a_s, float a_vol)
	{
		static RE::BSSoundHandle h;
		if (h.IsValid()) {
			h.FadeOutAndRelease(250);
		}
		h = RE::BSSoundHandle{};
		if (a_s && a_vol > 0.001f) {
			Start(h, *a_s, nullptr, nullptr, a_vol);
		}
	}

	void At(gen::Sound a_s, RE::TESObjectREFR* a_ref, float a_vol)
	{
		if (!a_ref) {
			return Ui(a_s, a_vol);
		}
		if (!Allow(a_s, true)) {
			return;
		}
		RE::BSSoundHandle h;
		Start(h, a_s, a_ref, nullptr, a_vol);
	}

	void AtPoint(gen::Sound a_s, const RE::NiPoint3& a_at, float a_delay, float a_vol)
	{
		if (a_delay > 0.01f) {
			if (g_pending.size() < 48) {
				g_pending.push_back({ a_s, a_at, a_delay, a_vol });
			}
			return;
		}
		if (!Allow(a_s, true)) {
			return;
		}
		RE::BSSoundHandle h;
		Start(h, a_s, nullptr, &a_at, a_vol);
	}
	// (Noah: "I also wasn't able to hear the flask impact sound effects") your own sounds at a point - a flask breaking, thrown,
	// uncorked - never wait on the horde's budget (the undead's own sounds had spent it in every fight)
	void Mine(gen::Sound a_s, const RE::NiPoint3& a_at, float a_vol)
	{
		if (!Allow(a_s, false)) return;
		RE::BSSoundHandle h;
		// (Noah: "I'm still unable to hear the Flask sound effects" - they started, logged, and stayed silent: a sound set at a
		// bare point in the world plays to no one) carried on you instead, as loud as the break was near: full within 5 m,
		// fading to a quarter at 30 m
		auto* p = RE::PlayerCharacter::GetSingleton();
		const float d = p ? p->GetPosition().GetDistance(a_at) : 0.0f;
		const float nearV = std::clamp(1.0f - (d - 350.0f) / 2400.0f, 0.25f, 1.0f);
		if (!Start(h, a_s, p, p ? nullptr : &a_at, std::min(1.0f, a_vol * nearV))) logger::warn("audio: {} would not start", static_cast<int>(a_s));
	}

	void LoopStart(std::uint64_t a_key, gen::Sound a_s, RE::TESObjectREFR* a_owner)
	{
		if (auto it = g_loops.find(a_key); it != g_loops.end()) {
			// still ours (playing, or still loading: a sound isn't "playing" for its first frames): never start another.
			// (Restarting whenever it wasn't playing yet left every earlier copy looping, unstopped: in the shrine's
			// rite that stacked hundreds of hums into a roar, then static, and starved every other sound.)
			if (it->second.handle.IsValid()) {
				return;
			}
			it->second.handle.Stop();
			g_loops.erase(it);
		}
		// (an owner with no body yet, or none left: Tick would let the loop go at once, and it would be asked for again next frame)
		if ((a_owner && !Alive(a_owner)) || !MayLoop(a_key)) return;
		Loop l;
		if (Start(l.handle, a_s, a_owner, nullptr, 0.01f)) {
			l.owned = a_owner != nullptr;
			if (a_owner) {
				l.owner = a_owner->CreateRefHandle();
			}
			g_loops[a_key] = std::move(l);
		}
	}

	void LoopStop(std::uint64_t a_key, int a_fadeMs)
	{
		if (auto it = g_loops.find(a_key); it != g_loops.end()) {
			it->second.handle.FadeOutAndRelease(std::max(kMinFadeMs, static_cast<std::uint16_t>(std::max(0, a_fadeMs))));
			g_loops.erase(it);
		}
	}

	bool Looping(std::uint64_t a_key) { return g_loops.contains(a_key); }

	void LoopVolume(std::uint64_t a_key, float a_vol)
	{
		if (auto it = g_loops.find(a_key); it != g_loops.end()) {
			auto& l = it->second;
			l.target = Vol(a_vol);
			if (l.rampT >= kLoopFadeIn) l.handle.SetVolume(l.target);   // (still easing in: Tick carries it up to this)
		}
	}

	// a loop that plays at a point and is moved along by its owner (a spell bolt in flight)
	void LoopAt(std::uint64_t a_key, gen::Sound a_s, const RE::NiPoint3& a_at, float a_vol)
	{
		if (g_loops.contains(a_key)) {
			return;
		}
		if (!MayLoop(a_key)) return;
		Loop l;
		l.target = Vol(a_vol);
		if (Start(l.handle, a_s, nullptr, &a_at, 0.01f)) {
			g_loops[a_key] = std::move(l);
		}
	}
	void LoopMove(std::uint64_t a_key, const RE::NiPoint3& a_at)
	{
		if (auto it = g_loops.find(a_key); it != g_loops.end()) {
			if (Sound3(a_at)) it->second.handle.SetPosition(a_at);
		}
	}

	// ---- the undead's voices
	namespace
	{
		struct VoiceSet { gen::Sound idle, attack, hurt, death; };
		using S = gen::Sound;
		constexpr VoiceSet kVoices[] = {
			{ S::vo_shambler_idle, S::vo_shambler_attack, S::vo_shambler_hurt, S::vo_shambler_death },
			{ S::vo_runner_idle, S::vo_runner_attack, S::vo_runner_hurt, S::vo_runner_death },
			{ S::vo_wailer_idle, S::vo_wailer_attack, S::vo_wailer_hurt, S::vo_wailer_death },
			{ S::vo_bloater_idle, S::vo_bloater_attack, S::vo_bloater_hurt, S::vo_bloater_death },
			{ S::vo_stalker_idle, S::vo_stalker_attack, S::vo_stalker_hurt, S::vo_stalker_death },
			{ S::vo_reaper_idle, S::vo_reaper_attack, S::vo_reaper_hurt, S::vo_reaper_death },
			{ S::vo_necro_idle, S::vo_necro_attack, S::vo_necro_hurt, S::vo_necro_death },
			{ S::vo_knight_idle, S::vo_knight_attack, S::vo_knight_hurt, S::vo_knight_death },
			{ S::vo_king_idle, S::vo_king_attack, S::vo_king_hurt, S::vo_king_death },
			{ S::vo_lich_idle, S::vo_lich_attack, S::vo_lich_hurt, S::vo_lich_death },
			{ S::boss_growl, S::boss_claw_wind, S::vo_bloater_hurt, S::boss_death },
		};
		int VoiceOf(RE::Actor* a_actor)
		{
			const int row = Director::EnemyRow(a_actor);
			if (row < 0) {
				return -1;
			}
			// (Noah, the creature overhaul: "the creatures will have their own animations") a creature from the party's mods
			// keeps its own voice and footfalls; ours were for our own bodies
			if (!gen::kEnemies[row].rig) return -1;
			const std::string_view id = gen::kEnemies[row].id;
			if (id == "zombie") return 0;
			if (id == "runner") return 1;
			if (id == "wailer") return 2;
			if (id == "bloater") return 3;
			if (id == "shadow") return 4;
			if (id == "reaper") return 5;
			if (id == "necro" || id == "skeleton") return 6;
			if (id == "knight") return 7;
			if (id == "king") return 8;
			if (id == "lich") return 9;
			if (id == "boss") return 10;
			return 0;
		}
	}

	// ---- the body: wet flesh when a spell lands, the fall when it dies, and its own footsteps
	namespace
	{
		struct StepSet { gen::Sound walk, run; };
		constexpr StepSet kSteps[] = {  // the same order as kVoices
			{ S::step_shambler, S::step_shambler_run }, { S::step_runner, S::step_runner_run }, { S::step_wailer, S::step_wailer_run },
			{ S::step_bloater, S::step_bloater_run }, { S::step_stalker, S::step_stalker_run }, { S::step_reaper, S::step_reaper_run },
			{ S::step_necro, S::step_necro_run }, { S::step_knight, S::step_knight_run }, { S::step_king, S::step_king_run },
			{ S::step_lich, S::step_lich_run }, { S::step_boss, S::step_boss_run },
		};
		std::deque<Clock::time_point> g_steps;  // footfalls heard in the last moment (a horde must not drum)

		void Footfall(RE::ActorHandle a_h, bool a_ran)
		{
			auto  ap = a_h.get();
			auto* a = ap.get();
			if (!a || a->IsDead() || a->IsDisabled() || !Director::IsRoundUndead(a)) return;
			auto* player = RE::PlayerCharacter::GetSingleton();
			const float d = player ? a->GetPosition().GetDistance(player->GetPosition()) : 0.0f;
			const int   v = VoiceOf(a);
			if (v < 0 || d > (v == 10 ? 6000.0f : 2200.0f)) return;
			const auto now = Clock::now();
			while (!g_steps.empty() && now - g_steps.front() > 200ms) g_steps.pop_front();
			if (g_steps.size() >= (d < 700.0f ? 4u : 2u) || !Room(true)) return;  // the nearest few carry the horde's tread
			g_steps.push_back(now);
			const bool run = a_ran || a->AsActorState()->IsSprinting() || a->IsRunning();
			RE::BSSoundHandle h;
			Start(h, run ? kSteps[v].run : kSteps[v].walk, a, nullptr, d < 400.0f ? 1.0f : 0.8f);
			++g_statSteps;
		}

		// Skyrim tells every footfall of every animated body (the foot hitting the ground in the animation):
		// our undead step with the mod's own sounds (their skins carry a silent footstep set, so the race's are gone)
		class StepSink : public RE::BSTEventSink<RE::BGSFootstepEvent>
		{
		public:
			RE::BSEventNotifyControl ProcessEvent(const RE::BGSFootstepEvent* a_e, RE::BSTEventSource<RE::BGSFootstepEvent>*) override
			{
				if (!a_e) {
					return RE::BSEventNotifyControl::kContinue;
				}
				++g_statStepEvents;
				// (told on the animation's own threads: only noted here, played on the main one)
				static std::atomic<int> waiting{ 0 };
				if (waiting.load() >= 8) return RE::BSEventNotifyControl::kContinue;
				++waiting;
				const std::string_view tag = a_e->tag.c_str() ? a_e->tag.c_str() : "";
				const bool ran = tag.find("Sprint") != std::string_view::npos || tag.find("Run") != std::string_view::npos;
				Tasks::Add([h = a_e->actor, ran] { --waiting; Footfall(h, ran); });
				return RE::BSEventNotifyControl::kContinue;
			}
		};
	}

	RE::BGSSoundDescriptorForm* Descriptor(gen::Sound a_s) { return Desc(a_s); }

	std::string Stats()
	{
		return fmt::format("footfall events {}, steps played {}, flesh hits {}, sounds started {}, failed {}", g_statStepEvents.load(), g_statSteps.load(), g_statFlesh.load(),
			g_statPlays.load(), g_statFails.load());
	}

	// (his Sounds tab) your level rising
	struct LevelSink : public RE::BSTEventSink<RE::LevelIncrease::Event>
	{
		RE::BSEventNotifyControl ProcessEvent(const RE::LevelIncrease::Event* a_e, RE::BSTEventSource<RE::LevelIncrease::Event>*) override
		{
			if (a_e && a_e->player == RE::PlayerCharacter::GetSingleton()) Tasks::Add([] { Ui(gen::Sound::sx_level_up, 0.9f); });
			return RE::BSEventNotifyControl::kContinue;
		}
	};
	void InstallSteps()
	{
		static LevelSink levels;
		if (auto* src = RE::LevelIncrease::GetEventSource()) src->AddEventSink(&levels);
		static StepSink sink;
		if (auto* m = RE::BGSFootstepManager::GetSingleton()) {
			m->AddEventSink(&sink);
			logger::info("audio: undead footsteps on the animation footfalls");
		}
	}

	// one of Skyrim's own sound descriptors, at a reference (3D)
	void Game(RE::FormID a_sndr, RE::TESObjectREFR* a_at, float a_vol)
	{
		auto* d = RE::TESForm::LookupByID<RE::BGSSoundDescriptorForm>(a_sndr);
		auto* am = RE::BSAudioManager::GetSingleton();
		RE::BSSoundHandle h;
		{   // (the same of Skyrim's own sounds at most every 60 ms, and only while the mix has room)
			static std::unordered_map<RE::FormID, Clock::time_point> lastOf;
			auto& t = lastOf[a_sndr];
			if (Clock::now() - t < 60ms || !Room(false)) return;
			t = Clock::now();
		}
		if ((a_at && !Sound3(a_at->GetPosition())) || !d || !am || !am->GetSoundHandle(h, static_cast<RE::BSISoundDescriptor*>(d))) {
			return;
		}
		if (a_at) {
			h.SetPosition(a_at->GetPosition());
			if (auto* node = a_at->Get3D(); node && Sound3(node->world.translate)) h.SetObjectToFollow(node);
		}
		if (a_vol < 0.999f) h.SetVolume(Vol(a_vol));
		h.Play();
	}
	void Flesh(RE::Actor* a_actor, bool a_death)
	{
		if (!a_actor || a_actor->IsDisabled()) {
			return;
		}
		if (a_death) {
			At(gen::Sound::flesh_death, a_actor);
			return;
		}
		auto&      st = g_voice[a_actor->GetFormID()];
		const auto now = Clock::now();
		if (a_actor->IsDead() || now - st.flesh < 160ms) {
			return;  // a beam or a burst lands many times a second: the flesh answers a few
		}
		st.flesh = now;
		++g_statFlesh;
		At(gen::Sound::flesh_hit, a_actor, 0.9f);
	}

	void Voice(RE::Actor* a_actor, VoiceEvent a_ev)
	{
		if (!a_actor || a_actor->IsDisabled() || a_actor->IsDeleted()) {
			return;
		}
		const int v = VoiceOf(a_actor);
		if (v < 0) {
			return;
		}
		auto&      st = g_voice[a_actor->GetFormID()];
		const auto now = Clock::now();
		const auto& set = kVoices[v];
		switch (a_ev) {
		case VoiceEvent::kDeath:
			if (st.died) {
				return;
			}
			st.died = true;
			At(set.death, a_actor);
			return;
		case VoiceEvent::kHurt:
			if (a_actor->IsDead() || now - st.hurt < 1400ms) {
				return;
			}
			st.hurt = now;
			At(set.hurt, a_actor, 0.85f);
			return;
		case VoiceEvent::kAttack:
			if (a_actor->IsDead() || now - st.attack < 1100ms) {
				return;
			}
			st.attack = now;
			At(set.attack, a_actor);
			return;
		case VoiceEvent::kIdle:
			if (a_actor->IsDead()) {
				return;
			}
			while (!g_idles.empty() && now - g_idles.front() > 2s) {
				g_idles.pop_front();
			}
			if (g_idles.size() >= 3) {
				return;  // three moans in two seconds is a horde; more is noise
			}
			g_idles.push_back(now);
			st.idle = now;
			At(set.idle, a_actor, 0.8f);
			return;
		}
	}

	// ---- per frame: delayed impacts, loops whose owner is gone, idle chatter and attack swings of the horde
	void TickFreed(float a_delta);
	void TickNightMusic(float a_delta);
	// (Noah: "an audio mixing pass") the music steps back under a moment that matters - a night or wave beginning, a
	// wave cleared, a boss or mini-boss rising, your fall - then comes back up (9 dB down, eased both ways)
	namespace
	{
		float g_duck = 0, g_duckNow = 0;
		RE::BGSSoundCategory* MusicCategory()
		{
			static RE::BGSSoundCategory* cat = [] {
				// (Skyrim.esm's AudioCategoryMUS; the name lookup found nothing - categories keep no names in game)
				RE::BGSSoundCategory* found = RE::TESForm::LookupByID<RE::BGSSoundCategory>(0x00071E64);
				logger::info("audio: the music category {}", found ? "found (ducking on)" : "not found (no ducking)");
				return found;
			}();
			return cat;
		}
		void TickDuck(float a_delta)
		{
			auto* cat = MusicCategory();
			if (!cat) return;
			static const std::uint16_t base = cat->GetCategoryAttenuation();
			g_duck = std::max(0.0f, g_duck - a_delta);
			const float want = g_duck > 0 ? 1.0f : 0.0f;
			g_duckNow += (want - g_duckNow) * std::min(1.0f, a_delta * (want > g_duckNow ? 6.0f : 1.2f));
			const auto att = static_cast<std::uint16_t>(base + 900.0f * g_duckNow);
			if (att != cat->GetCategoryAttenuation()) cat->SetCategoryAttenuation(att);
		}
	}
	void Duck(float a_seconds) { g_duck = std::max(g_duck, a_seconds); }

	// (Noah, 2026-11-24: "during the curse of alduin loading screen when creating a new character there should be no in game
	// audio until it fully loads then fades the audio in" / "fade quickly into a black screen then fade out when everything is
	// loaded in, same with the audio") the whole game's sound held down under the black: Skyrim's master volume (_AudioCategoryMaster,
	// the slider's own) taken down and given back exactly as it was. (2026-11-24, Noah: "I can't hear my character's attack grunts or
	// the altar's sounds" - the first try set every category's attenuation back to what it read at the main menu, and Skyrim itself
	// holds its "paused during menu" categories down there: they stayed down. Only the master is touched now, and only while black)
	void GameMute(float a_level)
	{
		static RE::BGSSoundCategory* master = RE::TESForm::LookupByID<RE::BGSSoundCategory>(0x000EB803);
		static float base = -1.0f;   // (the master's own volume while we hold it: -1 not holding)
		if (!master) return;
		const float level = std::clamp(a_level, 0.0f, 1.0f);
		if (level >= 0.999f) {
			if (base >= 0.0f) {
				master->SetCategoryVolume(base);
				logger::info("audio: the game's sound back up ({:.2f})", base);
				base = -1.0f;
			}
			return;
		}
		if (base < 0.0f) {
			base = master->volumeMult;
			logger::info("audio: the game's sound held down under the black (master {:.2f})", base);
		}
		const float want = base * level;
		if (std::abs(master->volumeMult - want) > 0.002f) master->SetCategoryVolume(want);
	}

	void Tick(float a_delta)
	{
		TickDuck(a_delta);
		TickFreed(a_delta);
		TickNightMusic(a_delta);
		{   // (what the mix was asked for, once a minute: if the sound ever dies again the log says what led up to it)
			static float minute = 60.0f;
			static int   plays = 0, starts = 0, held = 0, refused = 0;
			if ((minute -= a_delta) <= 0) {
				minute = 60.0f;
				logger::info("audio: the last minute - {} started, {} refused for room, {} loops playing, {} loop starts ({} held back), {} bad numbers so far", g_statPlays - plays, g_statRefused - refused, g_loops.size(),
					g_statLoopStarts - starts, g_statLoopHeld - held, g_statBadNumber.load());
				plays = g_statPlays, starts = g_statLoopStarts, held = g_statLoopHeld, refused = g_statRefused;
				std::erase_if(g_retry, [](const auto& e) { return Clock::now() - e.second.first > 30s; });
			}
		}
		for (auto& p : g_pending) {
			p.delay -= a_delta;
		}
		std::vector<Pending> due;
		std::erase_if(g_pending, [&](const Pending& p) {
			if (p.delay <= 0) {
				due.push_back(p);
				return true;
			}
			return false;
		});
		for (const auto& p : due) {
			AtPoint(p.s, p.at, 0.0f, p.vol);
		}
		for (auto& [k, l] : g_loops) {   // each new loop eased in (a smooth S over kLoopFadeIn)
			if (l.rampT < kLoopFadeIn) {
				l.rampT = std::min(kLoopFadeIn, l.rampT + a_delta);
				const float x = l.rampT / kLoopFadeIn;
				l.handle.SetVolume(std::max(0.01f, l.target * x * x * (3.0f - 2.0f * x)));
			}
		}
		for (auto it = g_loops.begin(); it != g_loops.end();) {
			auto& l = it->second;
			const bool gone = l.owned && !Alive(l.owner.get().get());
			if (gone) {
				l.handle.FadeOutAndRelease(250);
			}
			it = gone ? g_loops.erase(it) : std::next(it);
		}
		static float scan = 0;
		if ((scan -= a_delta) > 0) {
			return;
		}
		scan = 0.15f;
		auto* player = RE::PlayerCharacter::GetSingleton();
		if (!player) {
			return;
		}
		const auto pp = player->GetPosition();
		static std::mt19937 rng{ std::random_device{}() };
		for (auto& h : RE::ProcessLists::GetSingleton()->highActorHandles) {
			auto a = h.get();
			if (!a || a->IsDead() || a->IsDisabled() || !Director::IsRoundUndead(a.get())) {
				continue;
			}
			const float dist = a->GetPosition().GetDistance(pp);
			if (dist > 2600.0f) {
				continue;
			}
			auto& st = g_voice[a->GetFormID()];
			// a swing begins: its voice (the claws' whoosh is the weapon's own sound)
			const bool attacking = a->AsActorState()->GetAttackState() != RE::ATTACK_STATE_ENUM::kNone;
			if (attacking && !st.attacking) {
				Voice(a.get(), VoiceEvent::kAttack);
			}
			st.attacking = attacking;
			// idle moans, now and then, more often when near
			const auto since = std::chrono::duration<float>(Clock::now() - st.idle).count();
			const float every = dist < 900.0f ? 5.0f : 9.0f;
			if (since > every && std::uniform_real_distribution<float>(0, 1)(rng) < 0.06f) {
				Voice(a.get(), VoiceEvent::kIdle);
			}
		}
		static float sweep = 0;
		if ((sweep += 0.15f) > 10.0f) {  // forget the gone
			sweep = 0;
			std::erase_if(g_voice, [](const auto& e) {
				auto* f = RE::TESForm::LookupByID<RE::Actor>(e.first);
				return !f || f->IsDeleted() || (f->IsDead() && e.second.died);
			});
		}
	}

	void StopAll()
	{
		for (auto& [k, l] : g_loops) {
			l.handle.FadeOutAndRelease(300);
		}
		g_loops.clear();
		g_pending.clear();
		g_voice.clear();
	}

	// ---- music
	namespace
	{
		RE::BGSMusicType* Music(std::string_view a_key)
		{
			const auto  id = a_key == "boss" ? gen::kMusicBoss : a_key == "intro" ? gen::kMusicIntro : a_key == "night" ? gen::kMusicNight : gen::kMusicFreed;
			auto*       f = RE::TESDataHandler::GetSingleton()->LookupForm(id, gen::kPlugin);
			return f ? f->As<RE::BGSMusicType>() : nullptr;
		}
		bool  g_bossMusic = false;
		float g_freedLeft = 0;  // the freed city's song plays alone: seconds left of it
	}

	void BossMusic(bool a_on)
	{
		if (a_on && g_freedLeft > 0) {
			return;
		}
		if (a_on == g_bossMusic) {
			return;
		}
		if (auto* m = Music("boss")) {
			if (a_on) {
				m->DoPlay();
			} else {
				m->DoFinish(true);
			}
			g_bossMusic = a_on;
		}
	}

	void IntroMusic(bool a_on)
	{
		if (auto* m = Music("intro")) {
			if (a_on) {
				m->DoPlay();
			} else {
				m->DoFinish(true);
			}
		}
	}

	// (Noah, Dec 23, 15:02: "make sure all of my mods sound effects and the base Skyrim sound effects are all controlled from the same settings
	// audio sliders") Skyrim's sliders each govern a branch of its sound tree: Effects (AudioCategorySFX - ours and the interface's too), Footsteps,
	// Voice, Music, and Master over all. Read through every plugin of his load order, 151 sounds of 4,367 hung outside them - creatures' voices,
	// doors, the Bone Colossus, a few with no branch at all - so no slider but Master (or none) moved them. Each is put under Effects
	void OneTree()
	{
		auto* dh = RE::TESDataHandler::GetSingleton();
		auto cat = [](RE::FormID id) { return RE::TESForm::LookupByID<RE::BGSSoundCategory>(id); };
		auto* master = cat(0x000EB803), *fx = cat(0x000172A1), *home = cat(0x0009F254);   // (home: under Effects, held while a menu is up, as the strays were)
		if (!dh || !master || !fx || !home) return;
		int trees = 0, moved = 0, all = 0;
		for (auto* c : dh->GetFormArray<RE::BGSSoundCategory>()) {   // (a mod's own branch that joins nothing: its slider kept, Effects and Master over it)
			if (!c || c == master) continue;
			auto* top = c;
			for (int k = 0; k < 16 && top->parentCategory; ++k) top = top->parentCategory;
			if (top != master) top->parentCategory = fx, ++trees;
		}
		for (auto* f : dh->GetFormArray<RE::BGSSoundDescriptorForm>()) {
			auto* d = f ? f->soundDescriptor : nullptr;
			if (!d) continue;
			++all;
			bool slider = false;
			int  k = 0;
			for (auto* c = d->category; c && k < 16; c = c->parentCategory, ++k) if (c != master && c->IsMenuCategory()) slider = true;
			if (!slider) d->category = home, ++moved;
		}
		logger::info("audio: every sound under Skyrim's sliders - {} of {} moved under Effects, {} loose branches joined", moved, all, trees);
	}

	// While the film plays the world is silent: the branches of Skyrim's sound tree that hold the world's effects,
	// ambience and voices go to zero (their parents carry the UI category our film sounds use, and the music, so
	// those stay); whatever Skyrim music was playing is finished so ours plays alone. Restored when the film ends.
	void FilmQuiet(bool a_on)
	{
		struct Cat { RE::FormID id; float saved{ -1 }; };
		static std::array<Cat, 2> cats{ { { 0x000E9E },     // AudioCategorySFXFadeDuringDialogue: footsteps, ambience, magic, the world's effects
			{ 0x0DDDC5 } } };                              // AudioCategoryPausedDuringMenu: voices (VOC)
		static bool on = false;
		if (a_on == on) {
			return;
		}
		for (auto& c : cats) {
			auto* cat = RE::TESForm::LookupByID<RE::BGSSoundCategory>(c.id);
			if (!cat) {
				continue;
			}
			if (a_on) {
				c.saved = cat->volumeMult;   // (its own part alone: what the game answers for a category can carry its parents' with it)
				cat->SetCategoryVolume(0.0f);
			} else if (c.saved >= 0) {
				cat->SetCategoryVolume(c.saved);
				c.saved = -1;
			}
		}
		if (a_on) {
			auto* mm = RE::BSMusicManager::GetSingleton();
			auto* ours = Music("intro");
			if (mm && mm->current && mm->current != static_cast<RE::BSIMusicType*>(ours)) {
				mm->current->DoFinish(true);  // Skyrim's own track fades out
			}
		}
		on = a_on;
		logger::info("audio: film quiet {}", a_on);
	}

	// A city freed: its song (faded in and out) plays alone - the boss's fight music and whatever Skyrim was
	// playing fade away, and nothing else may start until it's over (TickFreed).
	void FreedMusic()
	{
		auto* m = Music("freed");
		if (!m) {
			return;
		}
		BossMusic(false);
		if (auto* mm = RE::BSMusicManager::GetSingleton(); mm && mm->current && mm->current != static_cast<RE::BSIMusicType*>(m)) {
			mm->current->DoFinish(true);
		}
		m->DoPlay();
		g_freedLeft = 84.0f;
		logger::info("audio: the freed city's song");
	}

	// (Noah: "this song during nights - in the background, low but noticeable, fading in to the night and out") the
	// night's song plays from dusk to dawn under everything (the file is mixed down low; the music slider sets it),
	// fading in and out. Grimmvar's fight and a freed city's song take its place while they play; it comes back after.
	namespace
	{
		bool  g_nightWanted = false;
		float g_nightCheck = 0;
	}
	void NightMusic(bool a_on)
	{
		if (a_on == g_nightWanted) return;
		g_nightWanted = a_on;
		auto* m = Music("night");
		if (!m) return;
		if (a_on) {
			if (auto* mm = RE::BSMusicManager::GetSingleton(); mm && mm->current && mm->current != static_cast<RE::BSIMusicType*>(m) && !g_bossMusic && g_freedLeft <= 0) {
				mm->current->DoFinish(true);  // (Skyrim's own track fades out under it)
			}
			if (!g_bossMusic && g_freedLeft <= 0) m->DoPlay();
		} else {
			m->DoFinish(true);
		}
		logger::info("audio: the night's song {}", a_on ? "fades in" : "fades out");
	}
	void TickNightMusic(float a_delta)
	{
		if (!g_nightWanted || (g_nightCheck -= a_delta) > 0) return;
		g_nightCheck = 3.0f;
		if (g_bossMusic || g_freedLeft > 0) return;
		auto* m = Music("night");
		auto* mm = RE::BSMusicManager::GetSingleton();
		if (!m || !mm || mm->current == static_cast<RE::BSIMusicType*>(m)) return;
		if (mm->current) mm->current->DoFinish(true);  // (combat music, the hold's music: the night's song is the night's)
		m->DoPlay();
	}
	void TickFreed(float a_delta)
	{
		if (g_freedLeft <= 0) {
			return;
		}
		g_freedLeft -= a_delta;
		auto* ours = Music("freed");
		auto* mm = RE::BSMusicManager::GetSingleton();
		if (ours && mm && mm->current && mm->current != static_cast<RE::BSIMusicType*>(ours)) {
			mm->current->DoFinish(true);  // (combat music, the hold's music: they wait for the song to end)
		}
	}

	// The main menu plays our track instead of Skyrim's theme: the game reads this setting each time the menu
	// opens, so it is set as early as the settings exist (and again whenever we see the menu).
	// (Noah, 2026-11-24: "make the menu music start playing as soon as the curse of alduin loading screen launch to the main
	// menu then fades away when a game starts") the track is ours to play now (MenuMusic, below), from the launch's loading
	// screen on: Skyrim's own menu music is half a second of silence, so the two never play over each other
	void SetMenuMusic()
	{
		static const char kPath[] = "\\Data\\Music\\CurseOfAlduin\\mus_silence.wav";
		auto* ini = RE::INISettingCollection::GetSingleton();
		auto* s = ini ? ini->GetSetting("sMainMenuMusic:General") : nullptr;
		if (s && s->GetType() == RE::Setting::Type::kString && (!s->data.s || std::strcmp(s->data.s, kPath) != 0)) {
			s->data.s = const_cast<char*>(kPath);
			logger::info("audio: main menu music set to {}", kPath);
		}
	}

	// the menu track by its file (the launch has no forms yet): faded in as the launch's loading screen comes up, played again
	// each time it ends while it's wanted, faded out over three seconds when a game starts (and again from the main menu later)
	void MenuMusic(bool a_want)
	{
		// (his Sounds tab) the main menu's own bed under its music, faded out with it as a game starts
		// (Noah, Dec 19: "Since our new menu effect is snow remove the old fire sound from the old background embers") the fire crackle is
		// gone; his pick "Cold wind + snow": the bed is now a winter wind over the mountain (menu_wind_loop_1.wav)
		// (Noah, Dec 19, 21:16: "Remove the wind sound effects and only have the menu music") no bed under the music now; one left playing
		// from before is faded out
		if (Looping(kLoopMenu)) LoopStop(kLoopMenu, 1500);
		static RE::BSSoundHandle h;
		static auto startedAt = std::chrono::steady_clock::now() - std::chrono::hours(1), triedAt = startedAt;
		const auto now = std::chrono::steady_clock::now();
		// (Noah, Dec 20: "make sure changing any of the volume sliders applies to my modded sounds as well") the track plays from its
		// file, outside Skyrim's sound tree, so it is set by hand to Master x Music (read from the audio settings, and followed while it plays)
		const auto level = [] {
			auto* c = RE::INIPrefSettingCollection::GetSingleton();
			auto pref = [c](const std::string& n, float d) {
				auto* st = c ? c->GetSetting(n.c_str()) : nullptr;
				if (!st) return d;
				return n[0] == 'u' ? static_cast<float>(st->data.u) : st->data.f;
			};
			float music = 1.0f;
			for (int i = 0; i < 8; ++i)
				if (static_cast<RE::FormID>(pref("uID" + std::to_string(i) + ":AudioMenu", 0.0f)) == 0x00071E64) music = pref("fVal" + std::to_string(i) + ":AudioMenu", 1.0f);
			return 0.8f * std::clamp(pref("fAudioMasterVolume:AudioMenu", 1.0f), 0.0f, 1.0f) * std::clamp(music, 0.0f, 1.0f);
		};
		if (a_want && h.IsValid() && now - startedAt > std::chrono::milliseconds(2600)) {
			static float set = -1.0f;
			const float v = level();
			if (std::abs(v - set) > 0.004f) h.SetVolume(std::max(0.0f, v)), set = v;
		}
		if (!a_want) {
			if (h.IsValid()) {
				h.FadeOutAndRelease(3000);
				h = RE::BSSoundHandle{};
				logger::info("audio: menu music fading - a game is starting");
			}
			return;
		}
		auto* am = RE::BSAudioManager::GetSingleton();
		if (!am || !am->flags.all(RE::BSAudioManager::Flags::ManagerInitialized)) return;
		if (h.IsValid() && (now - startedAt < std::chrono::seconds(3) || h.IsPlaying())) return;   // (playing: a breath after Play before it reads as playing)
		if (now - triedAt < std::chrono::milliseconds(500)) return;
		triedAt = now;
		static int how = -1;   // which spelling of the path the game takes (found once, then kept)
		static constexpr const char* kRoot[3] = { "Music\\CurseOfAlduin\\", "Data\\Music\\CurseOfAlduin\\", "\\Data\\Music\\CurseOfAlduin\\" };
		const bool again = h.IsValid();
		h = RE::BSSoundHandle{};
		// (Noah, Dec 2: "Are you able to make a custom theme song for my mod that plays in the main menu that sounds like Black Ops 3
		// zombies and Skyrim combined?" - then his own ElevenLabs take, "Broken Clock Menu": "this is the one. Use this as the intro
		// music and make it fade in and fade out ... reduce the volume of it. So during the peak of the song, it's not super loud. And
		// trim the intro to start at 18 seconds and trim the end to fade out at 1 minute and 30, and then it loops after that") his
		// track, 0:18 to 1:30, faded in over 3 s and out over 5 s, its peak evened down (mus_menu.wav) - played again each time it
		// ends, in place of Skyrim's main theme (his November pick)
		for (int k = how < 0 ? 0 : how; k < 3 && !h.IsValid(); k = how < 0 ? k + 1 : 3) {
			RE::BSResource::ID id;
			id.GenerateFromPath((std::string(kRoot[k]) + "mus_menu.wav").c_str());
			am->GetSoundHandleByFile(h, id, 0x1A, 128);
			if (h.IsValid() && how < 0) how = k, logger::info("audio: menu music plays from '{}'", kRoot[k]);
		}
		if (!h.IsValid()) return;
		h.SetVolume(level());
		if (again) h.Play();
		else h.FadeInPlay(2500);
		startedAt = now;
	}

	// While the main menu is up its own interface sounds (focus, accept, back, start) are ours: Skyrim's menu
	// keeps calling its sound records, which play the Curse of Alduin clips until the menu closes.
	void MenuUiSounds(bool a_on)
	{
		struct Swap { RE::FormID vanilla; gen::Sound ours; RE::BGSSoundDescriptor* saved{ nullptr }; };
		static std::array<Swap, 5> swaps{ { { 0x03C759, gen::Sound::ui_move }, { 0x03C753, gen::Sound::ui_move }, { 0x03C751, gen::Sound::ui_select },
			{ 0x03C752, gen::Sound::ui_close }, { 0x0B5691, gen::Sound::coffer_land } } };
		static bool on = false;
		if (a_on == on) {
			return;
		}
		for (auto& sw : swaps) {
			auto* v = RE::TESForm::LookupByID<RE::BGSSoundDescriptorForm>(sw.vanilla);
			auto* o = Desc(sw.ours);
			if (!v || !o) {
				continue;
			}
			if (a_on) {
				sw.saved = v->soundDescriptor;
				v->soundDescriptor = o->soundDescriptor;
			} else if (sw.saved) {
				v->soundDescriptor = sw.saved;
				sw.saved = nullptr;
			}
		}
		on = a_on;  // the menu plays its song alone (no ambience under it)
	}
}
