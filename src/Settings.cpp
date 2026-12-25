#include "CurseOfAlduin.h"

// The player's own settings for The Curse of Alduin. They live where Skyrim's Mod Configuration menu (SkyUI + MCM Helper)
// keeps them: Data/MCM/Settings/CurseOfAlduin.ini over the defaults in Data/MCM/Config/CurseOfAlduin/settings.ini
// (the MCM page itself: Data/MCM/Config/CurseOfAlduin/config.json, built by tools/mcm.py). The main menu's own
// Settings rows (field of view) write the same file, so both always agree. The file is read again whenever it changes
// (the MCM writes it as you close the menu).
//   [General]    fFovFirst, fFovThird (degrees), bShelter (townsfolk go indoors at night), fCorpseSeconds, bDismember
//   [Difficulty] bFollowSkyrim (Skyrim's difficulty slider applies to the night too), fUndeadHealth, fUndeadDamage
//   [Keys]       iShrineRoll, iShrineReforge, iShrineBless, iShrineShout, iShrineLeave (DirectInput scancodes)
namespace coa::Settings
{
	namespace
	{
		float g_melee = 1.3f, g_draw = 1.0f, g_fovFirst = 120.0f, g_fovThird = 120.0f, g_corpse = 10.0f, g_hp = 1.0f, g_dmg = 1.0f, g_bright = 1.5f;  // (Noah's own: 120 (130 before the slider stopped at 120) / 120 / 1.5)
		bool  g_shelter = true, g_follow = true, g_padPS = false, g_bankRev = false, g_diveInv = false, g_dismember = true;
		bool  g_landSlide = true, g_trails = true;
		int   g_limbs = 2;   // (Noah, Dec 1: limbs off / kills only / full - his MCM pick)
		bool  g_blood = true, g_shake = true, g_softFlash = false, g_scout = false, g_fx2k = false;
		bool  g_subs = true;      // (Noah, 2026-11-23) subtitles for the Echo Altar's voice and your character's lines
		float g_subSize = 1.0f;   // their size, against Edge UI's own
		float g_altarVoVol = 1.0f;  // the Echo Altar's voice's volume (0..1)
		float g_fog = 1.0f;
		float g_adsSens = 1.0f;  // (Noah) the look's speed while aiming down sights, against Skyrim's own sensitivity
		float g_fpsCap = 0.0f;   // (Noah, Nov 27: the main menu's Settings) the frame cap in play, 0 = none
		bool  g_vsync = false;   // ... and VSync (off: the frame rate unlimited, as before)
		constexpr int kDefaultKeys[kKeys] = { 0x02, 0x03, 0x04, 0x05, 0x0E, 0x06, 0x30, 0x3B, 0x19 };       // (F1 the Codex, P the party)
		constexpr int kDefaultPad[kKeys] = { -1, -1, -1, -1, -1, -1, -1, -1, 0x8000 };                      // (Y / Triangle the party)
		int   g_keys[kKeys] = { 0x02, 0x03, 0x04, 0x05, 0x0E, 0x06, 0x30, 0x3B, 0x19 };
		int   g_pad[kKeys] = { -1, -1, -1, -1, -1, -1, -1, -1, 0x8000 };
		constexpr const wchar_t* kKeyIds[kKeys] = { L"iShrineRoll", L"iShrineReforge", L"iShrineBless", L"iShrineShout", L"iShrineLeave", L"iShrineBond", L"iShrineBow", L"iCodex", L"iParty" };
		bool  g_loaded = false;
		std::filesystem::file_time_type g_stamp{};

		std::filesystem::path Data()
		{
			wchar_t exe[MAX_PATH]{};
			::GetModuleFileNameW(nullptr, exe, MAX_PATH);
			return std::filesystem::path(exe).parent_path() / "Data";
		}
		std::filesystem::path UserIni() { return Data() / "MCM" / "Settings" / "CurseOfAlduin.ini"; }
		std::filesystem::path DefaultIni() { return Data() / "MCM" / "Config" / "CurseOfAlduin" / "settings.ini"; }

		// The ini is read and written by hand: MCM Helper saves it as UTF-8 with a byte-order mark, which Windows'
		// own profile functions don't understand (they then miss the first section and every value in it).
		std::string Lower(std::string a_s)
		{
			std::ranges::transform(a_s, a_s.begin(), [](unsigned char c) { return static_cast<char>(std::tolower(c)); });
			return a_s;
		}
		std::string Trim(std::string_view a_s)
		{
			const auto b = a_s.find_first_not_of(" \t\r\n");
			if (b == std::string_view::npos) {
				return {};
			}
			return std::string(a_s.substr(b, a_s.find_last_not_of(" \t\r\n") - b + 1));
		}
		std::vector<std::string> Lines(const std::filesystem::path& a_file, bool* a_bom = nullptr)
		{
			std::ifstream in(a_file, std::ios::binary);
			std::string all((std::istreambuf_iterator<char>(in)), std::istreambuf_iterator<char>());
			const bool bom = all.size() >= 3 && static_cast<unsigned char>(all[0]) == 0xEF && static_cast<unsigned char>(all[1]) == 0xBB && static_cast<unsigned char>(all[2]) == 0xBF;
			if (a_bom) {
				*a_bom = bom;
			}
			if (bom) {
				all.erase(0, 3);
			}
			std::vector<std::string> out;
			std::size_t at = 0;
			while (at <= all.size() && !all.empty()) {
				const auto nl = all.find('\n', at);
				std::string line = all.substr(at, nl == std::string::npos ? std::string::npos : nl - at);
				if (!line.empty() && line.back() == '\r') {
					line.pop_back();
				}
				out.push_back(std::move(line));
				if (nl == std::string::npos) {
					break;
				}
				at = nl + 1;
			}
			return out;
		}
		std::string Narrow(const wchar_t* a_w)
		{
			std::string s;
			for (; *a_w; ++a_w) {
				s.push_back(static_cast<char>(*a_w));
			}
			return s;
		}
		bool Find(const std::filesystem::path& a_file, const std::string& a_section, const std::string& a_key, std::string& a_out)
		{
			std::string sec;
			for (const auto& raw : Lines(a_file)) {
				const auto line = Trim(raw);
				if (line.empty() || line[0] == ';' || line[0] == '#') {
					continue;
				}
				if (line.front() == '[' && line.back() == ']') {
					sec = Lower(Trim(std::string_view(line).substr(1, line.size() - 2)));
					continue;
				}
				const auto eq = line.find('=');
				if (eq != std::string::npos && sec == a_section && Lower(Trim(std::string_view(line).substr(0, eq))) == a_key) {
					a_out = Trim(std::string_view(line).substr(eq + 1));
					return true;
				}
			}
			return false;
		}

		float Read(const wchar_t* a_section, const wchar_t* a_key, float a_def)
		{
			const auto sec = Lower(Narrow(a_section)), key = Lower(Narrow(a_key));
			for (const auto& f : { UserIni(), DefaultIni() }) {
				std::string v;
				if (Find(f, sec, key, v) && !v.empty()) {
					try {
						return std::stof(v);
					} catch (...) {
					}
				}
			}
			return a_def;
		}

		void Write(const wchar_t* a_section, const wchar_t* a_key, float a_v, bool a_int)
		{
			std::error_code ec;
			std::filesystem::create_directories(UserIni().parent_path(), ec);
			const auto sec = Narrow(a_section), key = Narrow(a_key);
			const std::string val = a_int ? std::to_string(std::lround(a_v)) : fmt::format("{:.6f}", a_v);
			bool bom = false;
			auto lines = std::filesystem::exists(UserIni(), ec) ? Lines(UserIni(), &bom) : std::vector<std::string>{};
			std::string cur;
			int  secEnd = -1, found = -1;
			bool inSec = false;
			for (int i = 0; i < static_cast<int>(lines.size()); ++i) {
				const auto line = Trim(lines[i]);
				if (!line.empty() && line.front() == '[' && line.back() == ']') {
					inSec = Lower(Trim(std::string_view(line).substr(1, line.size() - 2))) == Lower(sec);
					if (inSec) {
						secEnd = i + 1;
					}
					continue;
				}
				if (inSec) {
					if (!line.empty()) {
						secEnd = i + 1;
					}
					const auto eq = line.find('=');
					if (eq != std::string::npos && Lower(Trim(std::string_view(line).substr(0, eq))) == Lower(key)) {
						found = i;
					}
				}
			}
			const std::string entry = key + " = " + val;
			if (found >= 0) {
				lines[found] = entry;
			} else if (secEnd >= 0) {
				lines.insert(lines.begin() + secEnd, entry);
			} else {
				if (!lines.empty() && !Trim(lines.back()).empty()) {
					lines.emplace_back();
				}
				lines.push_back("[" + sec + "]");
				lines.push_back(entry);
			}
			std::ofstream out(UserIni(), std::ios::binary | std::ios::trunc);
			if (bom) {
				out << "\xEF\xBB\xBF";
			}
			for (std::size_t i = 0; i < lines.size(); ++i) {
				out << lines[i];
				if (i + 1 < lines.size() || !lines[i].empty()) {
					out << "\r\n";
				}
			}
			out.close();
			g_stamp = std::filesystem::last_write_time(UserIni(), ec);
		}

		void Load()
		{
			g_loaded = true;
			// (an older install kept the field of view next to SkyrimSE.exe: carried over once)
			wchar_t exe[MAX_PATH]{};
			::GetModuleFileNameW(nullptr, exe, MAX_PATH);
			const auto old = std::filesystem::path(exe).parent_path() / "UndyingNights.ini";  // (the name it had then)
			std::error_code ec;
			if (std::filesystem::exists(old, ec) && !std::filesystem::exists(UserIni(), ec)) {
				wchar_t buf[32]{};
				for (auto [from, to] : { std::pair{ L"FovFirst", L"fFovFirst" }, std::pair{ L"FovThird", L"fFovThird" } }) {
					if (::GetPrivateProfileStringW(L"Settings", from, L"", buf, 32, old.wstring().c_str()) && buf[0]) {
						Write(L"General", to, std::wcstof(buf, nullptr), false);
					}
				}
			}
			g_fovFirst = std::clamp(Read(L"General", L"fFovFirst", 120.0f), kFovMin, kFovMax);
			g_fovThird = std::clamp(Read(L"General", L"fFovThird", 120.0f), kFovMin, kFovMax);
			// (Noah: the field-of-view slider's pop-up crashed the game) the Mod Configuration menu steps it instead, in 5s
			// from 60: a step, when there, is the one the menu set (our own Esc menu writes both)
			if (const float st = Read(L"General", L"iFovFirstStep", -1.0f); st >= 0) g_fovFirst = std::clamp(60.0f + 5.0f * std::round(st), kFovMin, kFovMax);
			if (const float st = Read(L"General", L"iFovThirdStep", -1.0f); st >= 0) g_fovThird = std::clamp(60.0f + 5.0f * std::round(st), kFovMin, kFovMax);
			g_bright = std::clamp(Read(L"General", L"fBrightness", 1.5f), kBrightMin, kBrightMax);
			g_adsSens = std::clamp(Read(L"General", L"fAdsSensitivity", 1.0f), kAdsSensMin, kAdsSensMax);
			g_fpsCap = std::clamp(Read(L"Display", L"fFpsCap", 0.0f), 0.0f, 500.0f);
			g_vsync = Read(L"Display", L"bVSync", 0.0f) != 0.0f;
			g_shelter = Read(L"General", L"bShelter", 1.0f) != 0.0f;
			g_blood = Read(L"Effects", L"bBlood", 1.0f) != 0.0f;
			g_limbs = std::clamp(static_cast<int>(std::lround(Read(L"Effects", L"iLimbs", 2.0f))), 0, 2);
			g_scout = Read(L"Scout", L"bScout", 0.0f) != 0.0f;
			g_fog = std::clamp(Read(L"Effects", L"fFogStrength", 1.0f), 0.0f, 1.5f);
			g_shake = Read(L"Effects", L"bScreenShake", 1.0f) != 0.0f;
			g_softFlash = Read(L"Effects", L"bReduceFlashes", 0.0f) != 0.0f;
			g_fx2k = Read(L"Effects", L"bEffects2K", 0.0f) != 0.0f;   // (Noah's pick: the effects in 4K, 2K for weaker PCs)
			g_subs = Read(L"Subtitles", L"bSubtitles", 1.0f) != 0.0f;
			g_subSize = std::clamp(Read(L"Subtitles", L"fSubtitleSize", 1.0f), 0.5f, 2.0f);
			g_altarVoVol = std::clamp(Read(L"Voices", L"fAltarVoiceVolume", 100.0f), 0.0f, 100.0f) / 100.0f;
			g_padPS = Read(L"Controls", L"bPlayStationIcons", 0.0f) != 0.0f;
			g_bankRev = Read(L"Dragon", L"bBankReverse", 0.0f) != 0.0f;
			g_landSlide = Read(L"Movement", L"bLandSlide", 1.0f) != 0.0f;
			g_trails = Read(L"Movement", L"bWeaponTrails", 1.0f) != 0.0f;
			g_diveInv = Read(L"Dragon", L"bInvertDive", 0.0f) != 0.0f;
			g_dismember = Read(L"General", L"bDismember", 1.0f) != 0.0f;
			g_corpse = std::clamp(Read(L"General", L"fCorpseSeconds", 10.0f), 3.0f, 60.0f);
			g_melee = 1.0f + 0.1f * std::clamp(std::round(Read(L"General", L"iMeleeSpeedStep", 3.0f)), 0.0f, 10.0f);  // (Noah: faster melee swings) 1.0x to 2.0x
			g_draw = 1.0f + 0.1f * std::clamp(std::round(Read(L"General", L"iDrawSpeedStep", 0.0f)), 0.0f, 10.0f);  // (Noah: a bow and crossbow draw speed beside it) 1.0x to 2.0x
			g_follow = Read(L"Difficulty", L"bFollowSkyrim", 1.0f) != 0.0f;
			g_hp = std::clamp(Read(L"Difficulty", L"fUndeadHealth", 1.0f), 0.25f, 4.0f);
			g_dmg = std::clamp(Read(L"Difficulty", L"fUndeadDamage", 1.0f), 0.25f, 4.0f);
			for (int i = 0; i < kKeys; ++i) {
				const int k = static_cast<int>(Read(L"Keys", kKeyIds[i], static_cast<float>(kDefaultKeys[i])));
				g_keys[i] = k == -1 ? -1 : k > 0 && k < 0x200 ? k : kDefaultKeys[i];   // (-1: unbound; 0x100 + n: a mouse button)
				const int pk = static_cast<int>(Read(L"PadKeys", kKeyIds[i], static_cast<float>(kDefaultPad[i])));
				g_pad[i] = pk > 0 && pk <= 0xFFFF ? pk : pk == -1 ? -1 : kDefaultPad[i];
			}
			g_stamp = std::filesystem::last_write_time(UserIni(), ec);
			logger::info("settings: fov {:.0f}/{:.0f}, shelter {}, corpses {:.0f} s, difficulty follows Skyrim {}, undead health x{:.2f} damage x{:.2f}",
				g_fovFirst, g_fovThird, g_shelter, g_corpse, g_follow, g_hp, g_dmg);
		}

		void Ensure()
		{
			if (!g_loaded) {
				Load();
			}
		}

		// Skyrim's difficulty (Settings > Gameplay): how hard you hit and how hard you are hit, the game's own steps
		int GameDifficulty()
		{
			if (auto* ini = RE::INIPrefSettingCollection::GetSingleton()) {
				if (auto* s = ini->GetSetting("iDifficulty:GamePlay")) {
					return std::clamp(static_cast<int>(s->GetInteger()), 0, 5);
				}
			}
			return 2;
		}
		// (Noah: "balance everything so it blends together, using Skyrim's difficulty from Novice to Legendary") the
		// difficulty is applied ONCE: the night's dead get tougher here, their blows harder in Difficulty::Taken
		// (src/Gun.cpp). (Before, each was counted twice - Legendary's dead took 5.7x the hits and hit 6x as hard.)
		// (Noah: "Novice very easy, Apprentice easy, Adept normal, Expert hard, Master very hard, Legendary almost
		// impossible") the dead's health; and as your gear climbs the one upgrade curve (x6.5 at three upgrades) the dead
		// hold on with your progress: 30% more for each Echo Altar freed (to ten)
		// (Noah: "Novice very easy, Apprentice normal, Adept hard, Expert very hard, Master extremely hard, Legendary nearly
		// impossible" - his table: enemy health 0.6 / 1 / 1.4 / 1.9 / 2.6 / 3.5)
		constexpr float kUndeadHp[6] = { 0.8f, 0.9f, 1.0f, 1.1f, 1.2f, 1.3f };   // (Noah, Dec 14: Adept is BO3's, 10% a step either way)
	}

	float Brightness() { Ensure(); return g_bright; }
	void  SetBrightness(float a_v)
	{
		Ensure();
		g_bright = std::clamp(std::round(a_v * 20.0f) / 20.0f, kBrightMin, kBrightMax);
		Write(L"General", L"fBrightness", g_bright, false);
	}
	float AdsSensitivity() { Ensure(); return g_adsSens; }
	void  SetAdsSensitivity(float a_v)
	{
		Ensure();
		g_adsSens = std::clamp(std::round(a_v * 20.0f) / 20.0f, kAdsSensMin, kAdsSensMax);
		Write(L"General", L"fAdsSensitivity", g_adsSens, false);
	}
	float FovFirst() { Ensure(); return g_fovFirst; }
	float FovThird() { Ensure(); return g_fovThird; }
	float FpsCap() { Ensure(); return g_fpsCap; }
	bool  VSync() { Ensure(); return g_vsync; }
	// (Noah, Nov 27: the main menu's own Settings page) any of ours by its key in the MCM's file - written, then read back so the
	// game uses it at once
	float Number(const wchar_t* a_section, const wchar_t* a_key, float a_def) { Ensure(); return Read(a_section, a_key, a_def); }
	void  SetNumber(const wchar_t* a_section, const wchar_t* a_key, float a_v, bool a_int)
	{
		Ensure();
		Write(a_section, a_key, a_v, a_int);
		Load();
	}
	bool  Shelter() { Ensure(); return g_shelter; }
	bool  Blood() { Ensure(); return g_blood; }
	// (Noah, Dec 8: "remove the enemy dismembering effect because it doesn't look the way I'd hoped it would" - his pick "All of
	// it") no limbs come off the dead and none of them fall apart, whatever the setting says
	int   Limbs() { return 0; }
	bool  Scout() { Ensure(); return g_scout; }
	void  SetScout(bool a_on)
	{
		Ensure();
		g_scout = a_on;
		Write(L"Scout", L"bScout", a_on ? 1.0f : 0.0f, true);
	}
	float FogStrength() { Ensure(); return g_fog; }
	bool  ScreenShake() { Ensure(); return g_shake; }
	bool  ReduceFlashes() { Ensure(); return g_softFlash; }
	bool  Effects2K() { Ensure(); return g_fx2k; }
	bool  Subtitles() { Ensure(); return g_subs; }
	float SubtitleSize() { Ensure(); return g_subSize; }
	float AltarVoiceVolume() { Ensure(); return g_altarVoVol; }
	bool  PlayStationIcons() { Ensure(); return g_padPS; }
	bool  DragonBankReverse() { Ensure(); return g_bankRev; }
	bool  LandSlide() { Ensure(); return g_landSlide; }
	bool  WeaponTrails() { Ensure(); return g_trails; }
	bool  DragonInvertDive() { Ensure(); return g_diveInv; }
	bool  Dismember() { Ensure(); return g_dismember; }
	float CorpseSeconds() { Ensure(); return g_corpse; }
	float MeleeSpeed() { Ensure(); return g_melee; }
	float DrawSpeed() { Ensure(); return g_draw; }
	int   Key(int a_action) { Ensure(); return a_action >= 0 && a_action < kKeys ? g_keys[a_action] : 0; }

	int Difficulty() { return GameDifficulty(); }
	bool FollowDifficulty() { Ensure(); return g_follow; }

	// the night's dead: their health against your hits, and their hits against you
	float UndeadHealthMult()
	{
		Ensure();
		return g_hp * (g_follow ? kUndeadHp[GameDifficulty()] : 1.0f) * (1.0f + 0.3f * static_cast<float>(std::min(coa::Difficulty::Freed(), 10)));
	}
	float UndeadDamageMult()
	{
		Ensure();
		return g_dmg;  // (the difficulty's share: Difficulty::Taken, in Perks::DamagePlayer)
	}

	void SetFov(bool a_first, float a_v)
	{
		Ensure();
		const float v = std::clamp(std::round(a_v), kFovMin, kFovMax);
		(a_first ? g_fovFirst : g_fovThird) = v;
		Write(L"General", a_first ? L"fFovFirst" : L"fFovThird", v, false);
		Write(L"General", a_first ? L"iFovFirstStep" : L"iFovThirdStep", std::clamp(std::round((v - 60.0f) / 5.0f), 0.0f, 12.0f), true);
	}

	int  PadKey(int a_action) { Ensure(); return a_action >= 0 && a_action < kKeys ? g_pad[a_action] : -1; }
	int  DefaultKey(int a_action, bool a_pad) { return a_action >= 0 && a_action < kKeys ? (a_pad ? kDefaultPad : kDefaultKeys)[a_action] : -1; }
	void SetKey(int a_action, bool a_pad, int a_code)
	{
		if (a_action < 0 || a_action >= kKeys) return;
		Ensure();
		Write(a_pad ? L"PadKeys" : L"Keys", kKeyIds[a_action], static_cast<float>(a_code), true);
		Load();
	}
	std::string CodeName(int a_code, int a_device)
	{
		if (a_code < 0 || a_code == 0xFF) return "-";
		if (a_device == 2) {
			static const std::pair<int, const char*> kPad[] = { { 0x0001, "D-PAD UP" }, { 0x0002, "D-PAD DOWN" }, { 0x0004, "D-PAD LEFT" }, { 0x0008, "D-PAD RIGHT" },
				{ 0x0010, "START" }, { 0x0020, "BACK" }, { 0x0040, "LS" }, { 0x0080, "RS" }, { 0x0100, "LB" }, { 0x0200, "RB" }, { 0x1000, "A" }, { 0x2000, "B" },
				{ 0x4000, "X" }, { 0x8000, "Y" }, { 0x0009, "LT" }, { 0x000A, "RT" } };
			for (const auto& [c, n] : kPad) {
				if (c == a_code) {
					const std::string_view x = n;
					if (!PlayStationIcons()) return std::string(x == "BACK" ? "VIEW" : x == "START" ? "MENU" : x);
					return x == "A" ? "CROSS" : x == "B" ? "CIRCLE" : x == "X" ? "SQUARE" : x == "Y" ? "TRIANGLE" : x == "LB" ? "L1" : x == "RB" ? "R1" : x == "LT" ? "L2" : x == "RT" ? "R2" :
					       x == "LS" ? "L3" : x == "RS" ? "R3" : x == "BACK" ? "CREATE" : x == "START" ? "OPTIONS" : std::string(x);
				}
			}
			return fmt::format("BUTTON {:X}", a_code);
		}
		if (a_device == 1 || a_code >= 0x100) {
			const int m = a_code & 0xFF;
			static constexpr const char* kMouse[10] = { "LEFT CLICK", "RIGHT CLICK", "MIDDLE CLICK", "MOUSE 4", "MOUSE 5", "MOUSE 6", "MOUSE 7", "MOUSE 8", "WHEEL UP", "WHEEL DOWN" };
			return m < 10 ? kMouse[m] : fmt::format("MOUSE {}", m + 1);
		}
		static const std::unordered_map<int, const char*> kNames{ { 0x01, "ESC" }, { 0x0E, "BACKSPACE" }, { 0x0F, "TAB" }, { 0x1C, "ENTER" }, { 0x39, "SPACE" },
			{ 0x1D, "L CTRL" }, { 0x9D, "R CTRL" }, { 0x2A, "L SHIFT" }, { 0x36, "R SHIFT" }, { 0x38, "L ALT" }, { 0xB8, "R ALT" }, { 0x3A, "CAPS LOCK" },
			{ 0xC8, "UP" }, { 0xD0, "DOWN" }, { 0xCB, "LEFT" }, { 0xCD, "RIGHT" }, { 0xD2, "INSERT" }, { 0xD3, "DELETE" }, { 0xC7, "HOME" }, { 0xCF, "END" },
			{ 0xC9, "PAGE UP" }, { 0xD1, "PAGE DOWN" }, { 0x29, "`" }, { 0x9C, "NUM ENTER" }, { 0x57, "F11" }, { 0x58, "F12" } };
		if (auto it = kNames.find(a_code); it != kNames.end()) return it->second;
		static constexpr const char* kRow = "??1234567890-=??QWERTYUIOP[]??ASDFGHJKL;'??\\ZXCVBNM,./";
		if (a_code >= 0x02 && a_code < static_cast<int>(std::strlen(kRow)) && kRow[a_code] != '?') return std::string(1, kRow[a_code]);
		if (a_code >= 0x3B && a_code <= 0x44) return "F" + std::to_string(a_code - 0x3A);
		if (a_code >= 0x47 && a_code <= 0x53) return fmt::format("NUM {}", a_code);
		return fmt::format("KEY {}", a_code);
	}
	std::string KeyName(int a_action)
	{
		const int k = Key(a_action);
		static const std::unordered_map<int, const char*> kNames{ { 0x0E, "Backspace" }, { 0x0F, "Tab" }, { 0x1C, "Enter" }, { 0x39, "Space" },
			{ 0x1D, "Ctrl" }, { 0x2A, "Shift" }, { 0x38, "Alt" }, { 0xC8, "Up" }, { 0xD0, "Down" }, { 0xCB, "Left" }, { 0xCD, "Right" },
			{ 0xD2, "Insert" }, { 0xD3, "Delete" }, { 0xC7, "Home" }, { 0xCF, "End" }, { 0xC9, "PgUp" }, { 0xD1, "PgDn" } };
		if (auto it = kNames.find(k); it != kNames.end()) {
			return it->second;
		}
		static constexpr const char* kRow = "??1234567890-=??QWERTYUIOP[]??ASDFGHJKL;'`?\\ZXCVBNM,./";
		if (k >= 0x02 && k < static_cast<int>(std::strlen(kRow)) && kRow[k] != '?') {
			return std::string(1, kRow[k]);
		}
		if (k >= 0x3B && k <= 0x44) {
			return "F" + std::to_string(k - 0x3A);
		}
		return fmt::format("Key {}", k);
	}

	// Mods with no menu of their own get their settings from the Other mods page: written into their files at start
	// (they read them as they load, so a change counts from the next launch). Only what the player set is written.
	void ApplyMods()
	{
		Ensure();
		std::error_code ec;
		if (!std::filesystem::exists(UserIni(), ec)) {
			return;
		}
		auto has = [](const wchar_t* a_sec, const wchar_t* a_key) {
			std::string v;
			return Find(UserIni(), Lower(Narrow(a_sec)), Lower(Narrow(a_key)), v) && !v.empty();
		};
		// QuickLoot RE: SKSE/Plugins/QuickLootRE/config.toml, "key = value  # comment" lines
		const auto toml = Data() / "SKSE" / "Plugins" / "QuickLootRE" / "config.toml";
		if (std::filesystem::exists(toml, ec)) {
			std::ifstream in(toml);
			std::vector<std::string> lines;
			for (std::string l; std::getline(in, l);) {
				lines.push_back(l);
			}
			in.close();
			const std::pair<const wchar_t*, const char*> keys[] = { { L"bCloseInCombat", "closeInCombat" }, { L"bCloseOnEmpty", "closeOnEmpty" },
				{ L"fScale", "scale" }, { L"fHorizontal", "horizontalAdjust" }, { L"fVertical", "verticalAdjust" } };
			bool changed = false;
			for (auto [ours, theirs] : keys) {
				if (!has(L"QuickLoot", ours)) {
					continue;
				}
				const float v = Read(L"QuickLoot", ours, 0.0f);
				const std::string val = ours[0] == L'b' ? (v != 0.0f ? "true" : "false") : fmt::format("{:+.2f}", v);
				for (auto& l : lines) {
					if (l.rfind(std::string(theirs) + " ", 0) == 0 || l.rfind(std::string(theirs) + "=", 0) == 0) {
						const auto hash = l.find('#');
						l = std::string(theirs) + " = " + (ours[1] == 'S' && ours[0] == L'f' ? fmt::format("{:.2f}", v) : val) + (hash != std::string::npos ? "\t" + l.substr(hash) : "");
						changed = true;
					}
				}
			}
			if (changed) {
				std::ofstream out(toml, std::ios::trunc);
				for (auto& l : lines) {
					out << l << "\n";
				}
				logger::info("settings: QuickLoot's config written");
			}
		}
		// Character Menu SE: Data/Character Menu SE.ini
		const auto cm = (Data() / "Character Menu SE.ini").wstring();
		if (has(L"CharacterMenu", L"iOpenMenu")) {
			::WritePrivateProfileStringW(L"General", L"iOpenMenuKeycode", std::to_wstring(static_cast<int>(Read(L"CharacterMenu", L"iOpenMenu", 49.0f))).c_str(), cm.c_str());
		}
		if (has(L"CharacterMenu", L"bBlur")) {
			::WritePrivateProfileStringW(L"General", L"iEnableBlur", Read(L"CharacterMenu", L"bBlur", 1.0f) != 0.0f ? L"1" : L"0", cm.c_str());
		}
	}

	void Tick()
	{
		// (Noah: a brightness slider under the field of view) the scene's own brightness (the image space the weather or
		// the room lays over it), scaled by ours - each image space remembered as it was, so ours never piles up
		if (auto* ism = RE::ImageSpaceManager::GetSingleton()) {
			static std::unordered_map<RE::ImageSpaceBaseData*, float> orig;
			if (auto* bd = ism->GetCurrentBaseData()) {
				auto [it, fresh] = orig.try_emplace(bd, bd->cinematic.brightness);
				const float want = it->second * Brightness();
				if (std::abs(bd->cinematic.brightness - want) > 1e-4f) bd->cinematic.brightness = want;
			}
		}
		static auto next = std::chrono::steady_clock::now();
		const auto  now = std::chrono::steady_clock::now();
		if (now < next) {
			return;
		}
		next = now + std::chrono::seconds(2);
		Difficulty::TickFoeDamage();
		std::error_code ec;
		const auto t = std::filesystem::last_write_time(UserIni(), ec);
		if (!g_loaded || (!ec && t != g_stamp)) {
			Load();  // the Mod Configuration menu saved new values
		}
	}
}

namespace coa::Settings
{
	// (Noah, Nov 28: "I only want that mod configuration menu to show up ... the other menus like immersive creatures or diverse dragons,
	// I don't want to be visible" - his pick: "Hide the others now") SkyUI's list of pages is the names its config manager keeps: every
	// name but ours is blanked as the journal opens (SkyUI shows no page for an empty name, and the others keep their places, so
	// ours still opens its own page). The other mods keep working with their settings as they are.
	void HideOtherMcms()
	{
		auto* vm = RE::BSScript::Internal::VirtualMachine::GetSingleton();
		auto* dh = RE::TESDataHandler::GetSingleton();
		if (!vm || !dh) return;
		static RE::VMHandle manager = 0;
		if (!manager) {
			auto* policy = vm->GetObjectHandlePolicy();
			for (auto* q : dh->GetFormArray<RE::TESQuest>()) {
				auto* f = q ? q->GetFile(0) : nullptr;
				if (!f || std::string_view(f->GetFilename()).find("SkyUI") == std::string_view::npos) continue;
				const auto h = policy ? policy->GetHandleForObject(RE::TESQuest::FORMTYPE, q) : 0;
				RE::BSTSmartPointer<RE::BSScript::Object> obj;
				if (h && vm->FindBoundObject(h, "SKI_ConfigManager", obj) && obj) { manager = h; break; }
			}
			if (!manager) {
				static bool said = false;
				if (!said) said = true, logger::info("mcm: SkyUI's config manager not found - the other menus stay");
				return;
			}
		}
		RE::BSTSmartPointer<RE::BSScript::Object> obj;
		if (!vm->FindBoundObject(manager, "SKI_ConfigManager", obj) || !obj) return;
		auto* names = obj->GetVariable("_modNames");
		if (!names || !names->IsArray()) return;
		auto arr = names->GetArray();
		if (!arr) return;
		int hidden = 0, ours = 0;
		for (std::uint32_t i = 0; i < arr->size(); ++i) {
			auto& v = (*arr)[i];
			if (!v.IsString()) continue;
			const std::string n(v.GetString());
			if (n.empty()) continue;
			if (n.find("Curse of Alduin") != std::string::npos) { ++ours; continue; }
			v.SetString("");
			++hidden;
		}
		static int told = 0;
		if (hidden && told++ < 6) logger::info("mcm: {} other mods' menus hidden ({} of ours left)", hidden, ours);
	}
}
