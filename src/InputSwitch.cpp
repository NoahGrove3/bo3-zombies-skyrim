// (Noah: "The mouse cursor still doesn't let me select the main menu buttons like continue, new, load, quit, and it's
// invisible when using the race menu") with a controller plugged in, Skyrim keeps every menu in its controller mode: no
// cursor, clicks ignored. Now whichever was used last wins - move the mouse or press a key and the game is in keyboard
// and mouse mode (the cursor back, the clicks taken); touch the controller and it's back in controller mode. The
// controller is watched directly (XInput), since Skyrim stops reading it while it is switched off.
#include "CurseOfAlduin.h"

#include <Xinput.h>

namespace coa::InputSwitch
{
	namespace
	{
		std::atomic<bool> g_kbm{ false };   // keyboard and mouse in use (the controller set aside)
		std::atomic<bool> g_changed{ false };
		std::atomic<std::chrono::steady_clock::time_point> g_lastKbm{ std::chrono::steady_clock::time_point{} };   // the mouse or a key, last
		// (Noah, Dec 5: "I am unable to select my map, inventory, magic, or skills menus with controller ... It also won't let me close the
		// nav menu" - the log: the Tab ring opened from the controller, and 20 ms later "keyboard and mouse mode (the mouse moved)" - the
		// menu opening sets the cursor, which Skyrim reports as a mouse move; the controller was then switched off and its buttons
		// ignored for the three quiet seconds) a menu opening or closing: the mouse's moves for a moment after are the game's, not his
		std::atomic<std::chrono::steady_clock::time_point> g_menuMoved{ std::chrono::steady_clock::time_point{} };
		// (Noah, Dec 5: "Have you found out why keyboard and mouse won't swap with controller? When I use controller it doesn't work and
		// vice versa" - his log, 13:43, 13:49, 13:55: the left trigger squeezed, and 10-50 ms later "the mouse moved" - the game (or a
		// mod on the trigger) sets the cursor as it squeezes, Skyrim reports that as a mouse move, the game went over to keyboard and
		// mouse and his controller was shut out for three seconds) the controller last in use: while it is, a few counts of "mouse"
		// are the game's own, not a hand on the mouse
		std::atomic<std::chrono::steady_clock::time_point> g_padUsed{ std::chrono::steady_clock::time_point{} };

		using GetState_t = DWORD(WINAPI*)(DWORD, XINPUT_STATE*);
		GetState_t g_getState = nullptr;
		std::atomic<std::uint32_t> g_kbmGen{ 0 };   // (each time the keyboard and mouse take over: the controller's resting place taken again)

		void Set(bool a_kbm, const char* a_why)
		{
			if (g_kbm.exchange(a_kbm) != a_kbm) {
				g_changed = true;
				if (a_kbm) ++g_kbmGen;
				static int told = 0;
				if (told++ < 40) logger::info("input: {} mode ({})", a_kbm ? "keyboard and mouse" : "controller", a_why);
			}
		}

		// (Noah, Dec 5: "I should be able to play fully with my keyboard and mouse and if I start using a controller it will switch
		// automatically for me to play fully with controller everything should work on both" - his DualSense through Steam Input)
		// while the keyboard and mouse are in use the controller is set aside (a controller lying idle sent the game stray stick and
		// d-pad reads - Nov 28, Dec 3); the moment it is really used it takes over, read straight from the controller as Skyrim
		// asks it for its input, so that very press, push or squeeze goes through - no waiting, no press lost:
		//  - any button newly pressed, the d-pad too
		//  - a trigger squeezed past half way
		//  - a stick pushed past half way from a resting place near its middle (one resting off-centre is ignored)
		// For a quarter second after a key or the mouse only a button counts (a knocked stick doesn't take the game back).
		std::mutex g_wakeLock;
		bool PadWakes()
		{
			if (!g_getState || !g_kbm.load()) return false;
			std::scoped_lock lk(g_wakeLock);
			static XINPUT_GAMEPAD rest[4]{};
			static std::uint32_t  restGen[4]{ ~0u, ~0u, ~0u, ~0u };
			const std::uint32_t   gen = g_kbmGen.load();
			const bool justKbm = std::chrono::steady_clock::now() - g_lastKbm.load() < std::chrono::milliseconds(250);
			for (DWORD i = 0; i < 4; ++i) {
				XINPUT_STATE st{};
				if (g_getState(i, &st) != ERROR_SUCCESS) { restGen[i] = ~0u; continue; }
				const auto& g = st.Gamepad;
				if (restGen[i] != gen) { rest[i] = g, restGen[i] = gen; continue; }   // (where it lay as the keyboard and mouse took over)
				auto& r = rest[i];
				const WORD fresh = g.wButtons & ~r.wButtons;
				r.wButtons &= g.wButtons;   // (a button held through the switch, once let go, counts when pressed again)
				const bool trig = (g.bLeftTrigger > 128 && r.bLeftTrigger < 60) || (g.bRightTrigger > 128 && r.bRightTrigger < 60);
				const auto pushed = [](SHORT a, SHORT b) { return std::abs(static_cast<int>(b)) < 9000 && std::abs(static_cast<int>(a)) > 16500; };
				const bool stick = pushed(g.sThumbLX, r.sThumbLX) || pushed(g.sThumbLY, r.sThumbLY) || pushed(g.sThumbRX, r.sThumbRX) || pushed(g.sThumbRY, r.sThumbRY);
				if (fresh || trig || (stick && !justKbm)) {
					static int told = 0;
					if (told++ < 20) logger::info("input: pad {} takes over - buttons {:04X} (resting {:04X}) triggers {} {} sticks L {},{} R {},{}", i, g.wButtons, r.wButtons, g.bLeftTrigger, g.bRightTrigger, g.sThumbLX, g.sThumbLY, g.sThumbRX, g.sThumbRY);
					Set(false, fresh ? "a controller button" : trig ? "a controller trigger" : "a controller stick");
					return true;
				}
				if (std::abs(static_cast<int>(g.sThumbLX)) < 9000 && std::abs(static_cast<int>(g.sThumbLY)) < 9000) r.sThumbLX = g.sThumbLX, r.sThumbLY = g.sThumbLY;
				if (std::abs(static_cast<int>(g.sThumbRX)) < 9000 && std::abs(static_cast<int>(g.sThumbRY)) < 9000) r.sThumbRX = g.sThumbRX, r.sThumbRY = g.sThumbRY;
				r.bLeftTrigger = std::min(r.bLeftTrigger, g.bLeftTrigger), r.bRightTrigger = std::min(r.bRightTrigger, g.bRightTrigger);
			}
			return false;
		}

		template <int N>
		struct PadEnabled
		{
			static bool thunk(RE::BSIInputDevice* a_this)
			{
				if (g_kbm.load()) PadWakes();   // (the controller used: it takes over before Skyrim reads it, its input kept)
				return !g_kbm.load() && func(a_this);
			}
			static inline REL::Relocation<decltype(thunk)> func;
		};
	}

	bool DropMouseLook();
	namespace
	{
		struct PlayerLookGate
		{
			static RE::BSEventNotifyControl thunk(RE::PlayerControls* a_this, RE::InputEvent* const* a_ev, RE::BSTEventSource<RE::InputEvent*>* a_src)
			{
				if (!a_ev || !*a_ev || !DropMouseLook()) return func(a_this, a_ev, a_src);
				std::array<RE::InputEvent*, 96> all{}, nexts{};
				std::size_t n = 0;
				bool any = false;
				for (auto* e = *a_ev; e && n < all.size(); e = e->next) all[n] = e, nexts[n] = e->next, any = any || e->GetEventType() == RE::INPUT_EVENT_TYPE::kMouseMove, ++n;
				if (!any) return func(a_this, a_ev, a_src);
				RE::InputEvent* head = nullptr;
				RE::InputEvent** tail = &head;
				for (std::size_t i = 0; i < n; ++i) {
					if (all[i]->GetEventType() == RE::INPUT_EVENT_TYPE::kMouseMove) continue;
					*tail = all[i], tail = &all[i]->next;
				}
				*tail = nullptr;
				RE::BSEventNotifyControl r = RE::BSEventNotifyControl::kContinue;
				if (head) { RE::InputEvent* const kept = head; r = func(a_this, &kept, a_src); }
				for (std::size_t i = 0; i < n; ++i) all[i]->next = nexts[i];
				return r;
			}
			static inline REL::Relocation<decltype(thunk)> func;
		};
	}

	void Install()
	{
		{
			REL::Relocation<std::uintptr_t> pc{ RE::VTABLE_PlayerControls[0] };
			PlayerLookGate::func = pc.write_vfunc(0x1, PlayerLookGate::thunk);
		}
		REL::Relocation<std::uintptr_t> xin{ RE::VTABLE_BSWin32GamepadDevice[0] };
		PadEnabled<0>::func = xin.write_vfunc(0x7, PadEnabled<0>::thunk);
		REL::Relocation<std::uintptr_t> ps{ RE::VTABLE_BSPCOrbisGamepadDevice[0] };
		PadEnabled<1>::func = ps.write_vfunc(0x7, PadEnabled<1>::thunk);
		for (const wchar_t* dll : { L"xinput1_4.dll", L"xinput1_3.dll", L"xinput9_1_0.dll" }) {
			if (auto* h = ::LoadLibraryW(dll)) {
				g_getState = reinterpret_cast<GetState_t>(::GetProcAddress(h, "XInputGetState"));
				if (g_getState) break;
			}
		}
		logger::info("input: keyboard/mouse and controller switch by last use (controller watched: {})", g_getState != nullptr);
	}

	bool KeyboardMouse() { return g_kbm.load(); }
	// (Noah, Dec 5: "after I used the test kit ... when I press up or down on the d pad instead of moving it by 1 it moves my selection by 5 or
	// more") our menus' stick read from the controller itself - the game's last stick report could stay pushed when a menu closed on it, and
	// the menus then kept stepping on their own
	bool PadLeftStick(float& a_x, float& a_y)
	{
		a_x = a_y = 0.0f;
		if (!g_getState) return false;
		for (DWORD i = 0; i < 4; ++i) {
			XINPUT_STATE st{};
			if (g_getState(i, &st) != ERROR_SUCCESS) continue;
			const float x = static_cast<float>(st.Gamepad.sThumbLX) / 32767.0f, y = static_cast<float>(st.Gamepad.sThumbLY) / 32767.0f;
			if (std::abs(x) + std::abs(y) > std::abs(a_x) + std::abs(a_y)) a_x = x, a_y = y;
			return true;
		}
		return false;
	}

	// any button, d-pad or trigger of a controller held down now
	bool PadHeld()
	{
		if (!g_getState) return false;
		for (DWORD i = 0; i < 4; ++i) {
			XINPUT_STATE st{};
			if (g_getState(i, &st) != ERROR_SUCCESS) continue;
			if (st.Gamepad.wButtons != 0 || st.Gamepad.bLeftTrigger > 60 || st.Gamepad.bRightTrigger > 60) return true;
		}
		return false;
	}
	// keyboard keys and the mouse (from the input sink)
	// (Noah, Dec 14, K14: the left trigger "still makes my camera spaz out ... only if I'm not looking anywhere" - his log: the trigger squeezed,
	// then "keyboard and mouse mode (a key or click)" half a second later. His PS5 pad through Steam sends a key or a click of its own
	// with the trigger (Steam's layout), which put the game into keyboard-and-mouse mode - and then the pad's gyro or the mouse it plays
	// turned the camera. A key or click within 0.7 s of the controller being used is the controller's, not a hand on the keyboard: it is
	// named in the log (to find which) and doesn't change the mode)
	void OnKeyboardOrMouse(bool a_moved, int a_code, bool a_mouse)
	{
		const auto now = std::chrono::steady_clock::now();
		if (!a_moved && !g_kbm.load() && now - g_padUsed.load() < std::chrono::milliseconds(700)) {
			static int told = 0;
			if (told++ < 40) logger::info("input: {} {} came with the controller - taken as the controller's (mode kept)", a_mouse ? "click" : "key", a_code);
			return;
		}
		g_lastKbm = now;
		Set(true, a_moved ? "the mouse moved" : "a key or click");
	}
	// (Dec 14, K14) the camera in controller mode turns only by the right stick: the mouse's movement (the pad's gyro or mouse emulation
	// through Steam, the cursor set by a menu) is kept from the player's look until the mouse really takes over (OnMouseMove)
	bool DropMouseLook() { return !g_kbm.load(); }
	// (the main menu: the mouse moved slowly, a count or two a frame, never reached one big step) its movement added up over
	// half a second - a real move, not a nudge of the desk
	void OnMouseMove(int a_dx, int a_dy)
	{
		static auto  since = std::chrono::steady_clock::now();
		static float acc = 0.0f;
		const auto   now = std::chrono::steady_clock::now();
		// (a menu just opened or closed - its cursor set - or one jump across the screen at once: the game's, not a hand on the mouse)
		if (now - g_menuMoved.load() < std::chrono::milliseconds(700) || std::abs(a_dx) + std::abs(a_dy) > 400 ||
			(!g_kbm.load() && now - g_padUsed.load() < std::chrono::milliseconds(1200))) {
			acc = 0.0f;
			return;
		}
		if (now - since > std::chrono::milliseconds(400)) acc = 0.0f, since = now;
		acc += static_cast<float>(std::abs(a_dx) + std::abs(a_dy));
		if (std::abs(a_dx) + std::abs(a_dy) > 0) g_lastKbm = now;
		// (Noah, Dec 6: "the D-pad scrolls continuously in the inventory lists") a button of the controller held as the mouse took over
		// was never let go in Skyrim's eyes - its menus went on stepping: while any is held, the mouse doesn't take the game
		if (!g_kbm.load() && acc > 40.0f && PadHeld()) {
			acc = 0.0f;
			return;
		}
		if (acc > 40.0f) {
			static int told = 0;
			if (!g_kbm.load() && told++ < 30) logger::info("input: the mouse moved {},{} (added up {:.0f})", a_dx, a_dy, acc);
			Set(true, "the mouse moved"), acc = 0.0f;
		}
	}

	// each frame: the controller read directly; a menu told when the mode changed (its buttons, its cursor)
	void Tick()
	{
		// (the log: keyboard-and-mouse, then 11 ms later "the controller was used" - a stick that never rests at the middle)
		// the controller counts only when it moves away from where it lay when the keyboard and mouse took over: a button
		// newly pressed, a trigger squeezed, a stick pushed well past where it sat
		if (g_getState) {
			// (Noah, Nov 28, the log: "keyboard and mouse mode (the mouse moved)", then "controller mode (a controller stick)" 40 ms
			// later, over and over - "menus ignore mouse, switches to pad, keys don't respond, cursor wrong") a controller lying on
			// the desk took the game back from the mouse many times a second. Now it must really be used: a stick pushed well
			// over (past 60%, away from where it lay) and held there a fifth of a second, or a button pressed and held two reads;
			// and for half a second after the mouse or keys were last used, only a button counts.
			// (Dec 5: the switch to the controller is PadWakes, above; here the controller's use is noted for the mouse's sake)
			const auto            tnow = std::chrono::steady_clock::now();
			const bool            kbm = g_kbm.load();
			for (DWORD i = 0; i < 4; ++i) {
				XINPUT_STATE st{};
				if (g_getState(i, &st) != ERROR_SUCCESS) continue;
				const auto& g = st.Gamepad;
				// (a button just pressed opens or closes a menu, and the cursor it sets is reported as a move a frame or two later -
				// often before this sees the menu: any new press holds the mouse's moves off a moment too)
				static WORD prevButtons[4]{};
				if ((g.wButtons & ~prevButtons[i]) != 0) g_menuMoved = std::chrono::steady_clock::now();
				// (the controller in use: a button or the d-pad changing, a trigger moving, a stick moving)
				static XINPUT_GAMEPAD prev[4]{};
				{
					const auto& q = prev[i];
					const auto  apart = [](SHORT a, SHORT b) { return std::abs(static_cast<int>(a) - static_cast<int>(b)) > 6000; };
					if (g.wButtons != q.wButtons || std::abs(g.bLeftTrigger - q.bLeftTrigger) > 40 || std::abs(g.bRightTrigger - q.bRightTrigger) > 40 ||
						apart(g.sThumbLX, q.sThumbLX) || apart(g.sThumbLY, q.sThumbLY) || apart(g.sThumbRX, q.sThumbRX) || apart(g.sThumbRY, q.sThumbRY) ||
						g.bLeftTrigger > 60 || g.bRightTrigger > 60) {
						g_padUsed = tnow;
					}
					prev[i] = g;
				}
				prevButtons[i] = g.wButtons;
				// (Noah, Dec 5: "when I hold left trigger on the controller the mouse cursor pops up") the left trigger's squeeze and the
				// mode then, in the log, to see what follows it
				static bool ltWas[4]{};
				if (const bool lt = g.bLeftTrigger > 120; lt != ltWas[i]) {
					ltWas[i] = lt;
					static int told = 0;
					if (told++ < 40) logger::info("input: pad {} left trigger {} ({} mode)", i, lt ? "squeezed" : "let go", kbm ? "keyboard and mouse" : "controller");
				}
			}
			if (kbm) PadWakes();
		}
		// (Noah, Dec 6: "the only thing that worked on keyboard and mouse is the TK dodge" - his log: the switch to the keyboard happened,
		// yet the game moved on none of the keys; TK Dodge, reading the keys itself, still did) Skyrim's own "ignore the keyboard and
		// mouse" switch (ControlMap, set when a controller is in use) is turned off whenever the keyboard and mouse are ours
		// (Dec 6, in the game: with the controller last used, keys sent to the game never arrived at all - not even to say "the keyboard
		// is in use" - so the switch could never happen) never ignored, whichever is in use: a key is always heard
		if (auto* cm = RE::ControlMap::GetSingleton()) {
			static int told = 0;
			if (cm->GetRuntimeData().ignoreKeyboardMouse) {
				cm->GetRuntimeData().ignoreKeyboardMouse = false;
				if (told++ < 10) logger::info("input: Skyrim was ignoring the keyboard and mouse ({} mode) - turned back on", g_kbm.load() ? "keyboard and mouse" : "controller");
			}
		}
		// (Noah, Nov 28: Skyrim's "This save relies on Creations... Activate now?" box over the main menu took no clicks) a menu
		// opened after the last switch came up on whichever platform Skyrim thought it was: each newly opened menu is told too
		// (Dec 6, his log: "the main menu told it's on keyboard and mouse" every frame for seconds while the Creations page was up - the
		// cursor's own menu, shown here, came and went and counted as a menu opening each time) only a real menu opening or closing counts,
		// by its name, the cursor's menu aside
		if (auto* ui = RE::UI::GetSingleton()) {
			static std::string lastOpen;
			std::string        open;
			for (auto& m : ui->menuStack) {
				if (!m) continue;
				for (auto& [name, entry] : ui->menuMap) {
					if (entry.menu.get() == m.get()) {
						if (name != RE::CursorMenu::MENU_NAME) open += name.c_str(), open += '|';
						break;
					}
				}
			}
			if (open != lastOpen) lastOpen = std::move(open), g_changed = true, g_menuMoved = std::chrono::steady_clock::now();
		}
		if (!g_changed.exchange(false)) return;
		SKSE::GetTaskInterface()->AddUITask([] {
			auto* ui = RE::UI::GetSingleton();
			if (!ui) return;
			bool cursor = false;
			const bool kbm = g_kbm.load();
			// (Noah, Dec 3, 19:26: the game crashed in the Creations store - Skyrim's own SearchResultsPage, its results not loaded yet -
			// the moment the mouse moved and this told every open menu the platform had changed) Bethesda's online pages and the
			// credits follow the mouse and controller themselves: they are left alone
			static constexpr std::array<std::string_view, 6> kLeave{ "Marketplace Menu", "Login Menu", "Creations Menu", "Mod Manager Menu", "Bethesda Net Login Menu", "Credits Menu" };
			for (auto& [name, entry] : ui->menuMap) {
				if (std::find(kLeave.begin(), kLeave.end(), std::string_view(name.c_str())) != kLeave.end()) continue;
				if (entry.menu && ui->IsMenuOpen(name)) {
					entry.menu->RefreshPlatform();
					// (the main menu was opened in controller mode: no cursor flag, its lists on the controller's platform) a
					// menu that follows the platform gets the cursor flag with it, and its own lists told directly
					if (entry.menu->menuFlags.any(RE::IMenu::Flag::kUpdateUsesCursor) || name == RE::MessageBoxMenu::MENU_NAME) {
						if (kbm) entry.menu->menuFlags.set(RE::IMenu::Flag::kUsesCursor);
						else entry.menu->menuFlags.reset(RE::IMenu::Flag::kUsesCursor);
					}
					if (name == RE::MainMenu::MENU_NAME && entry.menu->uiMovie) {
						RE::GFxValue mc;
						if (entry.menu->uiMovie->GetVariable(&mc, "_root.MenuHolder.Menu_mc") && mc.IsObject()) {
							RE::GFxValue args[2]{ RE::GFxValue(kbm ? 0.0 : 1.0), RE::GFxValue(false) };
							const bool ok = mc.Invoke("SetPlatform", nullptr, args, 2);
							for (const char* l : { "MainList", "MainListHolder.List_mc" }) {
								RE::GFxValue list;
								if (entry.menu->uiMovie->GetVariable(&list, (std::string("_root.MenuHolder.Menu_mc.") + l).c_str()) && list.IsObject()) {
									list.Invoke("SetPlatform", nullptr, args, 2);
									list.SetMember("bMouseDrivenNav", RE::GFxValue(kbm));
								}
							}
							logger::info("input: the main menu told it's on {} ({})", kbm ? "keyboard and mouse" : "controller", ok ? "done" : "no SetPlatform");
						}
					}
					if (entry.menu->UsesCursor()) cursor = true;
				}
			}
			// the cursor itself: Skyrim's own cursor menu, shown for the mouse, put away for the controller
			if (auto* q = RE::UIMessageQueue::GetSingleton(); q && cursor && ui->IsMenuOpen(RE::CursorMenu::MENU_NAME) != g_kbm.load()) {
				q->AddMessage(RE::CursorMenu::MENU_NAME, g_kbm.load() ? RE::UI_MESSAGE_TYPE::kShow : RE::UI_MESSAGE_TYPE::kHide, nullptr);
			}
		});
	}
}
