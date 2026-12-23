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
		SKSE::AllocTrampoline(512);  // (only the first call in the game sizes it: src/Events.cpp)
		Look::func = SKSE::GetTrampoline().write_call<5>(at, Look::thunk);
		g_on = true;
		logger::info("sight guard: on");
	}
	std::string Report()
	{
		return fmt::format("sight guard: {} runs of the sight job, it waited for us {} times, we for it {}, gave up {}", g_runs.load(), g_theyWaited.load(), g_weWaited.load(), g_gaveUp.load());
	}
}
