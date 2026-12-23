#include "CurseOfAlduin.h"

// Loaded two ways, same file:
//  - as CurseOfAlduin.asi by Ultimate ASI Loader (what Melty installs; no Script Extender on 1.7.104):
//    DllMain starts a thread and nothing else; the thread waits for the game's UI, then watches menus.
//  - as an SKSE plugin (CurseOfAlduin.dll in Data/SKSE/Plugins) for players who run SKSE.
// Only one copy may run in a game: a process-wide mutex says who came first. Older installs named the files
// UndyingNights / BO3Zombies .asi or .dll (older names): if one of those is loaded, it runs this time and its files are renamed out of the way so
// the next start is ours alone.
#include <fstream>
#include <filesystem>

namespace
{
	std::atomic_bool g_booted{ false };

	void SetupLog()
	{
		auto dir = SKSE::log::log_directory();
		if (!dir) {
			return;
		}
		auto path = *dir / "CurseOfAlduin.log";
		// (Noah: crashes the log lost) the last run's log is kept as CurseOfAlduin.prev.log, and one that ended in a crash
		// also as CurseOfAlduin-crash-<when>.log (the last 5), so a crash survives the next start
		{
			std::error_code ec;
			if (std::filesystem::exists(path, ec)) {
				const auto age = std::filesystem::file_time_type::clock::now() - std::filesystem::last_write_time(path, ec);
				if (!ec && age > std::chrono::seconds(2)) {   // (Dec 2: 30 s lost his playtest's log when he relaunched right after quitting)
					bool crashed = false;
					if (std::ifstream in(path); in) {
						std::string line;
						while (std::getline(in, line)) {
							if (line.find("[critical] crash") != std::string::npos) { crashed = true; break; }
						}
					}
					if (crashed) {
						const auto t = std::chrono::system_clock::to_time_t(std::chrono::system_clock::now());
						std::tm tm{};
						localtime_s(&tm, &t);
						char stamp[32];
						std::strftime(stamp, sizeof(stamp), "%Y%m%d-%H%M%S", &tm);
						std::filesystem::copy_file(path, *dir / (std::string("CurseOfAlduin-crash-") + stamp + ".log"), std::filesystem::copy_options::overwrite_existing, ec);
						std::vector<std::filesystem::path> old;
						for (auto& e : std::filesystem::directory_iterator(*dir, ec)) {
							if (e.path().filename().string().rfind("CurseOfAlduin-crash-", 0) == 0) old.push_back(e.path());
						}
						std::sort(old.begin(), old.end());
						for (std::size_t i = 0; i + 5 < old.size(); ++i) std::filesystem::remove(old[i], ec);
					}
					std::filesystem::copy_file(path, *dir / "CurseOfAlduin.prev.log", std::filesystem::copy_options::overwrite_existing, ec);
				}
			}
		}
		auto sink = std::make_shared<spdlog::sinks::basic_file_sink_mt>(path.string(), true);
		auto log = std::make_shared<spdlog::logger>("global", std::move(sink));
		log->set_level(spdlog::level::info);
		// (Dec 4, the FPS pass: every info line was written through to the disk at once, on the game's own thread - dozens a second
		// on a busy night) the log written out once a second, and at once for a warning, an error or a crash (Watchdog flushes too)
		log->flush_on(spdlog::level::warn);
		spdlog::set_default_logger(std::move(log));
		spdlog::flush_every(std::chrono::seconds(1));
		std::atexit([] { if (auto l = spdlog::default_logger()) l->flush(); });   // (and the last of it when the game closes)
		spdlog::set_pattern("[%H:%M:%S.%e] [%l] %v");
	}

	// The game window must fit the screen it is on: SkyrimPrefs.ini keeps the size of whatever monitor the game
	// was first set up on, and a 2560x1600 window on a 2560x1440 screen hides the bottom of every menu and HUD.
	// At start, if the saved size is bigger than the main screen, it is set to the screen's own size (the game
	// reads the file a moment later; if it was quicker, the next start is right).
	void FitResolution()
	{
		auto dir = SKSE::log::log_directory();
		if (!dir) {
			return;
		}
		const auto prefs = (dir->parent_path() / "SkyrimPrefs.ini").wstring();
		DEVMODEW   dm{};
		dm.dmSize = sizeof(dm);
		if (!::EnumDisplaySettingsW(nullptr, ENUM_CURRENT_SETTINGS, &dm) || dm.dmPelsWidth < 640 || dm.dmPelsHeight < 480) {
			return;
		}
		const UINT w = ::GetPrivateProfileIntW(L"Display", L"iSize W", 0, prefs.c_str());
		const UINT h = ::GetPrivateProfileIntW(L"Display", L"iSize H", 0, prefs.c_str());
		const UINT full = ::GetPrivateProfileIntW(L"Display", L"bFull Screen", 0, prefs.c_str());
		if (w == 0 || h == 0 || full || (w <= dm.dmPelsWidth && h <= dm.dmPelsHeight)) {
			logger::info("display: window {}x{} fits the main screen {}x{}", w, h, dm.dmPelsWidth, dm.dmPelsHeight);
			return;
		}
		const auto W = std::to_wstring(dm.dmPelsWidth), H = std::to_wstring(dm.dmPelsHeight);
		::WritePrivateProfileStringW(L"Display", L"iSize W", W.c_str(), prefs.c_str());
		::WritePrivateProfileStringW(L"Display", L"iSize H", H.c_str(), prefs.c_str());
		logger::info("display: window {}x{} was bigger than the main screen; set to {}x{}", w, h, dm.dmPelsWidth, dm.dmPelsHeight);
	}

	DWORD WINAPI BootThread(LPVOID)
	{
		SetupLog();
		FitResolution();
		logger::info("The Curse of Alduin {} loading as .asi", coa::kVersion);
		for (int i = 0; i < 6000 && !RE::UI::GetSingleton(); ++i) {  // up to 10 minutes
			if (i % 5 == 0) {
				coa::Audio::SetMenuMusic();  // as soon as the game's settings exist, before the main menu plays
			}
			::Sleep(100);
		}
		coa::Audio::SetMenuMusic();
		// (Dec 4) SKSE's copy loaded after all: it runs the mod, this one stands down
		if (HANDLE e = ::OpenEventW(SYNCHRONIZE, FALSE, (L"Local\\CurseOfAlduin.Skse." + std::to_wstring(::GetCurrentProcessId())).c_str())) {
			::CloseHandle(e);
			logger::info("the SKSE copy runs the mod - the .asi stands down");
			return 0;
		}
		if (!RE::UI::GetSingleton()) {
			logger::error("game UI never came up; not starting");
			return 0;
		}
		logger::info("game UI is up; Skyrim runtime {}", REL::Module::get().version().string());
		coa::Events::InstallMenuWatch();
		coa::Net::PatchTogether();
		coa::Watchdog::Start(false);
		return 0;
	}

	// The first copy in this game takes the mutex; any later copy stays quiet. An old CurseOfAlduin copy already
	// loaded wins this once, and its files are moved aside (*.old) for next time.
	bool FirstCopy(HMODULE a_module)
	{
		const std::wstring name = L"Local\\CurseOfAlduin.Plugin." + std::to_wstring(::GetCurrentProcessId());
		::CreateMutexW(nullptr, FALSE, name.c_str());  // (kept for the life of the game)
		if (::GetLastError() == ERROR_ALREADY_EXISTS) {
			return false;
		}
		for (const wchar_t* old : { L"UndyingNights.asi", L"UndyingNights.dll", L"BO3Zombies.asi", L"BO3Zombies.dll" }) {  // (the names older builds had)
			if (HMODULE h = ::GetModuleHandleW(old); h && h != a_module) {
				wchar_t path[MAX_PATH]{};
				if (const auto n = ::GetModuleFileNameW(h, path, MAX_PATH); n > 0) {
					const std::wstring p(path, n);
					::MoveFileExW(p.c_str(), (p + L".old").c_str(), MOVEFILE_REPLACE_EXISTING);
				}
				return false;
			}
		}
		return true;
	}

	bool IsAsi(HMODULE a_module)
	{
		wchar_t path[MAX_PATH]{};
		const auto n = ::GetModuleFileNameW(a_module, path, MAX_PATH);
		if (n < 4) {
			return false;
		}
		std::wstring p(path, n);
		std::transform(p.begin(), p.end(), p.begin(), ::towlower);
		return p.ends_with(L".asi");
	}
}

BOOL APIENTRY DllMain(HMODULE a_module, DWORD a_reason, LPVOID)
{
	// (Dec 4: started through skse64_loader, the .asi came up first and the SKSE copy stepped aside - SKSE then warned "CurseOfAlduin.dll:
	// reported as incompatible during load" and held the game at that box) where SKSE is in the game, the SKSE copy is the one: the .asi
	// stays quiet. It runs alone only where SKSE isn't loaded.
	const bool skseHere = ::GetModuleHandleW(L"skse64_1_6_1170.dll") || ::GetModuleHandleW(L"skse64_1_6_640.dll") || ::GetModuleHandleW(L"skse64_1_5_97.dll") || ::GetModuleHandleW(L"skse64_steam_loader.dll");
	if (a_reason == DLL_PROCESS_ATTACH && IsAsi(a_module) && !skseHere && !g_booted.exchange(true) && FirstCopy(a_module)) {
		::DisableThreadLibraryCalls(a_module);
		coa::PluginList::Ensure();  // before the game reads Plugins.txt
		coa::Display::FitScreen(false);  // (and its screen size, before its window)
		if (auto h = ::CreateThread(nullptr, 0, BootThread, nullptr, 0, nullptr)) {
			::CloseHandle(h);
		}
	}
	return TRUE;
}

SKSEPluginLoad(const SKSE::LoadInterface* a_skse)
{
	if (g_booted.exchange(true)) {
		return false;
	}
	// (Dec 4) a build under an older name already running: it keeps the game. Our own .asi come up first: this copy takes over (the
	// .asi waits for the game's UI before doing anything and stands down when it sees this) - never "incompatible" for SKSE to warn of
	if (!FirstCopy(nullptr) && !::GetModuleHandleW(L"CurseOfAlduin.asi")) {
		return false;
	}
	::CreateEventW(nullptr, TRUE, TRUE, (L"Local\\CurseOfAlduin.Skse." + std::to_wstring(::GetCurrentProcessId())).c_str());  // (kept for the life of the game)
	SKSE::Init(a_skse, { .log = false });
	coa::PluginList::Ensure();
	SetupLog();
	coa::Display::FitScreen(true);
#ifndef CA_BUILD
#	define CA_BUILD "local"
#endif
	logger::info("The Curse of Alduin {} (build {}) loading as SKSE plugin", coa::kVersion, CA_BUILD);
	coa::Save::InstallCoSave();
	coa::Save::InstallSaveGuard();
	coa::Events::InstallMenuWatch();
	coa::Events::InstallLoadGuard();
	coa::GrassGuard::Install();
	coa::SightGuard::Install();
	coa::Net::PatchTogether();  // (Skyrim Together loads us through SKSE: its menu must learn to follow the party here too)
	coa::Watchdog::Start(true);  // (SKSE loads plugins on the game's main thread)
	return true;
}
