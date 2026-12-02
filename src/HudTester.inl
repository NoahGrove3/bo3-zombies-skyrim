// (Noah, Nov 30: "I want the test kit to automatically update and contain all of the items, weapons, & magic of the most current
// version of every build. The test kit should also have its own UI and can be opened from equipping the spell and using the shout
// button as it does now. It should also let me control spawning enemies, freeing echo alters, spawning the bosses and everything I
// need to have access to in order to efficiently test my mod") the Tester's Kit's own page, in the Ember Tally's style, drawn over the
// paused game (the Journal menu holds it still and is hidden under ours). Its sections along the top (click, or LB / RB, Q / E), a
// section's lists under them, then the list: each row a name, what it is, a lit word for its state, and its buttons at the right.
// The keys and pad: up / down a row, left / right a button (on the lists' row: the list), A / Enter / E presses it, B / Esc closes.
// What it reads and does is src/TesterKit.cpp's (Tester::Rows), built afresh each frame from the game as it is.
// (included in Hud.cpp's unnamed namespace, after HudMenus.inl)

bool TesterPage(RE::UI* a_ui, ImVec2 size, int a_clicks, float dt)
{
	if (auto jm = a_ui ? a_ui->GetMenu(RE::JournalMenu::MENU_NAME) : nullptr; jm && jm->uiMovie) jm->uiMovie->SetVisible(false);
	auto* dl = ImGui::GetForegroundDrawList();
	const float u = TU(size), W = size.x, H = size.y;
	static double lastSeen = -10.0;
	static float  openA = 0.0f, scroll = 0.0f;
	static int    sec = 0, sub = 0, sel = 0, act = 0;   // sel: -1 the lists' row, else a row of the list
	static std::array<int, 8> subOf{};   // (one per page: eight since the Brews page, Dec 2)
	const bool fresh = ImGui::GetTime() - lastSeen > 0.3;
	lastSeen = ImGui::GetTime();
	if (fresh) openA = 0.0f, sel = 0, act = 0, scroll = 0.0f;
	openA = std::min(1.0f, openA + dt * 5.0f);
	dl->AddRectFilled({ 0, 0 }, size, IM_COL32(4, 2, 1, static_cast<int>(225 * openA)));
	TmIn in{ g_padMove.exchange(0), g_padAccept.exchange(0), g_padBack.exchange(0), g_padSide.exchange(0), g_wheel.exchange(0), g_padTab.exchange(0), g_padDel.exchange(0) };
	TmStick(in, dt);
	const ImVec2 cur = Cursor(size);
	bool click = a_clicks > 0;
	static TmMouse mouse;
	mouse.Note(cur, in);
	if (in.backs > 0) return false;

	TmHeading(dl, size, 2.0f * u, "TESTER'S KIT", openA);

	// the sections
	const auto secs = Tester::Sections();
	const int ns = static_cast<int>(secs.size());
	if (in.tabs) sec = (sec + (in.tabs > 0 ? 1 : ns - 1)) % ns, sel = 0, act = 0, scroll = 0.0f;
	{
		const float ty = 7.0f * u, px = 1.05f * u, gap = 2.6f * u;
		float total = 0;
		for (const auto& t : secs) total += TMeasure(HF(), px, t, 0.35f).x + gap;
		float x = W * 0.5f - (total - gap) * 0.5f;
		for (int i = 0; i < ns; ++i) {
			const float tw = TMeasure(HF(), px, secs[i], 0.35f).x;
			if (TmWord(dl, HF(), px, x + tw * 0.5f, ty, secs[i], i == sec, cur, click, 0.35f, openA)) sec = i, sel = 0, act = 0, scroll = 0.0f, click = false;
			if (i == sec) dl->AddRectFilled({ x, ty + 1.55f * u }, { x + tw, ty + 1.66f * u }, Fade(kTAcc, openA));
			x += tw + gap;
		}
	}
	// the section's lists
	const auto subs = Tester::Subs(sec);
	const int nsub = static_cast<int>(subs.size());
	sub = nsub ? std::clamp(subOf[sec], 0, nsub - 1) : 0;
	const float listTop = nsub ? 13.4f * u : 11.0f * u;
	if (nsub) {
		const float ty = 10.3f * u, px = 0.78f * u, gap = 2.0f * u;
		if (sel == -1 && in.sides) sub = std::clamp(sub + in.sides, 0, nsub - 1), scroll = 0.0f, in.sides = 0;
		float total = 0;
		for (const auto& t : subs) total += TMeasure(HF(), px, t, 0.3f).x + gap;
		float x = W * 0.5f - (total - gap) * 0.5f;
		for (int i = 0; i < nsub; ++i) {
			const float tw = TMeasure(HF(), px, subs[i], 0.3f).x;
			const bool on = i == sub;
			if (on) dl->AddRect({ x - 0.6f * u, ty - 0.35f * u }, { x + tw + 0.6f * u, ty + 1.25f * u }, Fade(sel == -1 ? kTAcc : kTGold, 0.8f * openA), 0.2f * u, 0, std::max(1.0f, 0.07f * u));
			if (TmWord(dl, HF(), px, x + tw * 0.5f, ty, subs[i], on, cur, click, 0.3f, openA, nullptr, kTLab)) sub = i, sel = 0, act = 0, scroll = 0.0f, click = false;
			x += tw + gap;
		}
		subOf[sec] = sub;
	}

	// the list
	auto rows = Tester::Rows(sec, sub);
	const int n = static_cast<int>(rows.size());
	auto selectable = [&](int i) { return i >= 0 && i < n && !rows[i].head; };
	if (in.moves) {
		int s = sel;
		const int dir = in.moves > 0 ? 1 : -1;
		for (int k = 0; k < std::abs(in.moves); ++k) {
			int t = s + dir;
			while (t >= 0 && t < n && !selectable(t)) t += dir;
			if (t < 0) { s = nsub ? -1 : s; break; }
			if (t >= n) break;
			s = t;
		}
		if (s != sel) sel = s, act = 0;
	}
	if (sel >= n) sel = n - 1;
	while (sel >= 0 && sel < n && !selectable(sel)) ++sel;
	if (sel >= n) sel = n ? n - 1 : 0;
	if (sel >= 0 && sel < n && in.sides) act = std::clamp(act + in.sides, 0, std::max(0, static_cast<int>(rows[sel].acts.size()) - 1));

	const float L = W * 0.1f, R = W * 0.9f, bottom = H - 6.0f * u, rowH = 2.55f * u, headH = 2.0f * u, view = bottom - listTop;
	std::vector<float> ys(n);
	float yy = 0;
	for (int i = 0; i < n; ++i) ys[i] = yy, yy += rows[i].head ? headH : rowH;
	const float maxScroll = std::max(0.0f, yy - view);
	if (in.wheel) scroll = std::clamp(scroll + in.wheel * rowH * 2.0f, 0.0f, maxScroll);
	if (sel >= 0 && sel < n && (in.moves || fresh)) {   // (the chosen one kept in sight)
		if (ys[sel] - scroll < 0) scroll = std::max(0.0f, ys[sel] - headH);
		if (ys[sel] + rowH - scroll > view) scroll = ys[sel] + rowH - view;
	}
	scroll = std::clamp(scroll, 0.0f, maxScroll);
	dl->AddRectFilledMultiColor({ L - 1.0f * u, listTop - 0.8f * u }, { R + 1.0f * u, bottom + 0.4f * u }, IM_COL32(20, 10, 6, static_cast<int>(150 * openA)), IM_COL32(20, 10, 6, static_cast<int>(90 * openA)), IM_COL32(20, 10, 6, static_cast<int>(90 * openA)), IM_COL32(20, 10, 6, static_cast<int>(150 * openA)));
	dl->PushClipRect({ L - 1.0f * u, listTop - 0.4f * u }, { R + 1.0f * u, bottom }, true);
	int pressRow = -1, pressAct = -1;
	for (int i = 0; i < n; ++i) {
		const float y = listTop + ys[i] - scroll;
		if (y < listTop - rowH || y > bottom) continue;
		const auto& r = rows[i];
		if (r.head) {
			TText(dl, HF(), 0.72f * u, { L + 0.4f * u, y + 0.6f * u }, Fade(kTGold, openA), TmUpper(r.name), 0.35f);
			const float sx = L + 0.4f * u + TMeasure(HF(), 0.72f * u, TmUpper(r.name), 0.35f).x + 0.8f * u;
			dl->AddRectFilledMultiColor({ sx, y + 1.05f * u }, { R, y + 1.11f * u }, IM_COL32(255, 255, 255, static_cast<int>(110 * openA)), IM_COL32(255, 255, 255, 0), IM_COL32(255, 255, 255, 0), IM_COL32(255, 255, 255, static_cast<int>(110 * openA)));
			continue;
		}
		const bool overRow = mouse.on && cur.x >= L && cur.x <= R && cur.y >= y && cur.y < y + rowH - 0.25f * u && cur.y >= listTop && cur.y <= bottom;
		if (overRow && sel != i) sel = i, act = std::clamp(act, 0, std::max(0, static_cast<int>(r.acts.size()) - 1));
		const bool on = i == sel;
		if (on) {
			dl->AddRectFilledMultiColor({ L, y }, { R, y + rowH - 0.25f * u }, IM_COL32(241, 200, 110, static_cast<int>(60 * openA)), IM_COL32(0, 0, 0, 0), IM_COL32(0, 0, 0, 0), IM_COL32(241, 200, 110, static_cast<int>(60 * openA)));
			dl->AddRectFilled({ L, y }, { L + 0.2f * u, y + rowH - 0.25f * u }, Fade(kTGold, openA));
		}
		// the buttons, right to left
		const float bpx = 0.72f * u, bpad = 0.55f * u, bgap = 0.45f * u, by = y + 0.55f * u, bh = 1.35f * u;
		float bx = R - 0.4f * u;
		std::vector<std::pair<float, float>> bxs(r.acts.size());
		for (int a = static_cast<int>(r.acts.size()) - 1; a >= 0; --a) {
			const float bw = TMeasure(HFB(), bpx, r.acts[a], 0.12f).x + bpad * 2;
			bx -= bw;
			bxs[a] = { bx, bw };
			bx -= bgap;
		}
		for (int a = 0; a < static_cast<int>(r.acts.size()); ++a) {
			const auto [x0, bw] = bxs[a];
			const bool over = cur.x >= x0 && cur.x <= x0 + bw && cur.y >= by && cur.y <= by + bh && cur.y >= listTop && cur.y <= bottom;
			const bool lit = over || (on && a == act && !mouse.on);
			if (lit) dl->AddRectFilled({ x0, by }, { x0 + bw, by + bh }, Fade(IM_COL32(232, 90, 40, 255), 0.35f * openA), 0.25f * u);
			dl->AddRect({ x0, by }, { x0 + bw, by + bh }, Fade(lit ? kTAcc : kTGold, 0.85f * openA), 0.25f * u, 0, std::max(1.0f, 0.07f * u));
			TText(dl, HFB(), bpx, { x0 + bpad, by + 0.27f * u }, Fade(lit ? kTInk : kTGold, openA), r.acts[a], 0.12f);
			if (over && click) pressRow = i, pressAct = a, click = false;
		}
		// the name, what it is, its state
		const float textR = (r.acts.empty() ? R : bxs.front().first) - 1.5f * u;
		std::string name = r.name;
		while (name.size() > 4 && TMeasure(HF(), 1.0f * u, name, 0.03f).x > textR - L - 1.2f * u) name = name.substr(0, name.size() - 4) + "...";
		TText(dl, HF(), 1.0f * u, { L + 0.9f * u, y + 0.12f * u }, Fade(on ? kTInk : kTTxt, openA), name, 0.03f);
		if (!r.sub.empty()) {
			std::string s = r.sub;
			while (s.size() > 4 && TMeasure(Inter(), 0.58f * u, s).x > textR - L - 1.2f * u) s = s.substr(0, s.size() - 4) + "...";
			TText(dl, Inter(), 0.58f * u, { L + 0.9f * u, y + 1.32f * u }, Fade(kTLab, 0.8f * openA), s);
		}
		if (!r.state.empty()) {
			const float sw = TMeasure(HFB(), 0.65f * u, r.state, 0.2f).x;
			TText(dl, HFB(), 0.65f * u, { textR - sw + 1.0f * u, y + 0.62f * u }, Fade(r.state == "ON" || r.state == "FREED" || r.state == "KNOWN" || r.state == "YOURS" || r.state == "NIGHT" ? kTAcc : kTGold, openA), r.state, 0.2f);
		}
	}
	dl->PopClipRect();
	if (maxScroll > 0) {
		const float bh = view * view / (yy + 1e-3f), by = listTop + (view - bh) * (scroll / maxScroll);
		dl->AddRectFilled({ R + 0.6f * u, by }, { R + 0.85f * u, by + bh }, Fade(kTGold, openA * 0.6f), 0.1f * u);
	}
	if (n == 0) TTextC(dl, Inter(), 1.0f * u, W * 0.5f, listTop + 3.0f * u, Fade(kTTxt, openA), "Nothing here in this build.");
	if (in.accepts > 0 && sel >= 0 && sel < n && !rows[sel].acts.empty()) pressRow = sel, pressAct = std::clamp(act, 0, static_cast<int>(rows[sel].acts.size()) - 1);
	if (pressRow >= 0 && rows[pressRow].run) {
		auto fn = rows[pressRow].run;
		const int a = pressAct;
		act = a;
		Tasks::Add([fn, a] { fn(a); });
	}

	// the foot: what was just done, what's on
	{
		const float fy = H - 4.2f * u;
		const std::string st = Tester::Status();
		if (!st.empty()) TText(dl, HF(), 0.9f * u, { L, fy }, Fade(kTInk, openA), "DONE:  " + st, 0.05f);
		const std::string tg = Tester::Toggles();
		const float tw = TMeasure(HFB(), 0.7f * u, tg, 0.2f).x;
		TText(dl, HFB(), 0.7f * u, { R - tw, fy + 0.15f * u }, Fade(kTGold, openA), tg, 0.2f);
		TTextC(dl, Inter(), 0.6f * u, W * 0.5f, H - 2.4f * u, Fade(kTLab, 0.6f * openA), "Click a button, or: up / down a row  -  left / right a button  -  A / Enter does it  -  LB / RB a section  -  B / Esc closes");
	}
	return true;
}
