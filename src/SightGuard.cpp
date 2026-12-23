#include "CurseOfAlduin.h"

// (Dec 23, two crashes in one morning: a zombie's record of a summon just risen, broken as the game read it) once a frame, on a
// worker thread, Skyrim goes through everyone it owes a look at someone ("who sees whom") and calls each watcher in that pair's
// list. While it did, our own frame - on the main thread - started a fight against that same target: a watcher added, the list
// moved in memory, and Skyrim's place in it pointed at nothing. The two now take turns. Each waits only a moment for the other
// (never for ever: the game can't hang on it), and how often they would have met is counted.
namespace coa::SightGuard
{
	namespace
	{
		std::recursive_timed_mutex& Lock()
		{
			static auto* m = new std::recursive_timed_mutex();   // (never destroyed: the game's threads outlive our statics at exit)
			return *m;
		}
		std::atomic<std::uint32_t> g_runs{ 0 }, g_theyWaited{ 0 }, g_weWaited{ 0 }, g_gaveUp{ 0 };
		bool g_on = false;

		struct Look
		{
			static void thunk()
			{
				++g_runs;
				bool held = Lock().try_lock();
				if (!held) {
					++g_theyWaited;
					held = Lock().try_lock_for(std::chrono::milliseconds(30));
					if (!held) ++g_gaveUp;
				}
				func();
				if (held) Lock().unlock();
			}
			static inline REL::Relocation<decltype(thunk)> func;
		};
		// one pair looked over. (The crash made again at will, Dec 23 10:51: the list had room for four watchers and held five, moved
		// in memory while Skyrim stood in it - four summons and a horde fill it, and what a watcher does on seeing its target can add
		// one more.) Room for more before it is walked: a watcher added then never moves the list
		std::atomic<std::uint32_t> g_saved{ 0 };
		struct Pair
		{
			static void thunk(RE::ActorKnowledge* a_k)
			{
				if (!a_k) return func(a_k);
				auto&      l = a_k->listeners;
				const auto cap = l.capacity();
				if (!l.empty() && cap < l.size() + 12) l.reserve(l.size() + 24);
				RE::NiPointer<RE::ActorKnowledge> keep(a_k);
				func(a_k);
				if (l.size() > cap) ++g_saved;   // (it would have moved)
			}
			static inline REL::Relocation<decltype(thunk)> func;
		};
	}
	Turn::Turn()
	{
		if (!g_on) return;
		held = Lock().try_lock();
		if (!held) {
			++g_weWaited;
			held = Lock().try_lock_for(std::chrono::milliseconds(15));
			if (!held) ++g_gaveUp;
		}
	}
	Turn::~Turn()
	{
		if (held) Lock().unlock();
	}
	void Install()
	{
		// the call that goes through the pairs (AE 1.6.1170: the frame's sight job, +0x76), checked to be the one we expect
		const std::uintptr_t at = REL::ID(36592).address() + 0x76;
		const std::uintptr_t want = REL::ID(42703).address();
		const auto*          code = reinterpret_cast<const std::uint8_t*>(at);
		std::int32_t         rel = 0;
		std::memcpy(&rel, code + 1, 4);
		if (code[0] != 0xE8 || at + 5 + static_cast<std::intptr_t>(rel) != want) {
			logger::warn("sight guard: the sight job's call isn't where it was expected - no guard");
			return;
		}
		// and in it the call for each pair (+0x2B)
		const std::uintptr_t pat = want + 0x2B;
		const auto*          pc = reinterpret_cast<const std::uint8_t*>(pat);
		std::memcpy(&rel, pc + 1, 4);
		const bool pair = pc[0] == 0xE8 && pat + 5 + static_cast<std::intptr_t>(rel) == REL::ID(42710).address();
		SKSE::AllocTrampoline(512);  // (only the first call in the game sizes it: src/Events.cpp)
		Look::func = SKSE::GetTrampoline().write_call<5>(at, Look::thunk);
		if (pair) Pair::func = SKSE::GetTrampoline().write_call<5>(pat, Pair::thunk);
		g_on = true;
		logger::info("sight guard: on{}", pair ? "" : " (each pair's call not found: turns only)");
	}
	std::string Report()
	{
		return fmt::format("sight guard: {} runs of the sight job, it waited for us {} times, we for it {}, gave up {}; lists that would have moved under it: {}", g_runs.load(), g_theyWaited.load(), g_weWaited.load(), g_gaveUp.load(), g_saved.load());
	}
}
