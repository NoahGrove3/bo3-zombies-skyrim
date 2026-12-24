// ---- the Echo Altar's menu, cut from the altar's own stone (Noah, Dec 24: the runes "should be in the UI and echo alter UI which I also want to
// remake to better match my mods theme"; from its pictures, tools/altarui.py: "keep looks amazing") drawn where those pictures put everything, in
// their 2560 x 1440: a slab of the cracked stone, silver Cinzel on it, what you can choose sunk into it and the chosen one raised and lit - the
// curse's green while the altar is held, blue once it is freed. Shops' focus rows drive it, as before.
ID3D11ShaderResourceView *g_slab = nullptr, *g_slabGlow = nullptr;
struct StoneUi
{
	ImDrawList* dl;
	float       m, ox, oy, al = 1.0f, now;
	ImU32       acc;
	static constexpr ImU32 kSil = IM_COL32(230, 235, 240, 255), kDim = IM_COL32(196, 203, 212, 255), kFaint = IM_COL32(156, 164, 174, 255), kGoldS = IM_COL32(232, 198, 120, 255), kPoor = IM_COL32(222, 112, 92, 255);
	ImVec2 P(float x, float y) const { return { ox + x * m, oy + y * m }; }
	ImU32  C(ImU32 c, float a = 1.0f) const { return Fade(c, al * a); }
	static ImFont* T() { return g_cinzelB ? g_cinzelB : HFB(); }
	static ImFont* H() { return g_cinzel ? g_cinzel : HF(); }
	static ImFont* B() { return g_body; }
	static ImTextureID Tex(ID3D11ShaderResourceView* a_t) { return ImTextureID(reinterpret_cast<std::uintptr_t>(a_t)); }
	// a_sp: the space between letters, in the picture's pixels
	float W(ImFont* f, float px, const std::string& t, float a_sp = 0) const { return TMeasure(f, px * m, t, a_sp / px).x / m; }
	float Text(float x, float y, const std::string& t, ImFont* f, float px, ImU32 col, char a_al = 'l', float a_sp = 0, float a_glow = 0)
	{
		const float w = W(f, px, t, a_sp);
		x -= a_al == 'c' ? w * 0.5f : a_al == 'r' ? w : 0.0f;
		TText(dl, f, px * m, P(x, y), C(col), t, a_sp / px, a_glow > 0 ? Fade(acc, a_glow) : 0, a_glow > 0 ? 3.0f * m : 0.0f);
		return w;
	}
	std::vector<std::string> Rows(const std::string& t, ImFont* f, float px, float w) const
	{
		std::vector<std::string> r(1);
		for (std::size_t a = 0, b; a <= t.size(); a = b + 1) {
			b = std::min(t.find_first_of(" \n", a), t.size());
			const std::string wd = t.substr(a, b - a);
			if (!r.back().empty() && W(f, px, r.back() + " " + wd) > w) r.emplace_back();
			if (!wd.empty()) r.back() += (r.back().empty() ? "" : " ") + wd;
			if (b < t.size() && t[b] == '\n' && !r.back().empty()) r.emplace_back();
		}
		if (r.size() > 1 && r.back().empty()) r.pop_back();
		return r;
	}
	// words kept to a_most lines by drawing them a little smaller before anything is left off
	int Wrap(float x, float y, float w, const std::string& t, float px, ImU32 col, char a_al = 'l', int a_most = 99)
	{
		auto r = Rows(t, B(), px, w);
		for (int k = 0; k < 5 && static_cast<int>(r.size()) > a_most; ++k) px *= 0.94f, r = Rows(t, B(), px, w);
		for (std::size_t i = 0; i < r.size(); ++i) Text(x, y + static_cast<float>(i) * px * 1.22f, r[i], B(), px, col, a_al);
		return static_cast<int>(r.size());
	}
	void Oct(float x0, float y0, float x1, float y1, float c, ImVec2* p) const
	{
		const ImVec2 q[8] = { P(x0 + c, y0), P(x1 - c, y0), P(x1, y0 + c), P(x1, y1 - c), P(x1 - c, y1), P(x0 + c, y1), P(x0, y1 - c), P(x0, y0 + c) };
		std::copy(q, q + 8, p);
	}
	void Box(float x0, float y0, float x1, float y1, float c, ImU32 a_fill, ImU32 a_line)
	{
		ImVec2 p[8];
		Oct(x0, y0, x1, y1, c, p);
		dl->AddConvexPolyFilled(p, 8, C(a_fill));
		dl->AddPolyline(p, 8, C(a_line), ImDrawFlags_Closed, 1.5f * m);
	}
	// a picture in a shape with cut corners (three bands of it, so no corner is drawn over)
	void Cut(ID3D11ShaderResourceView* a_t, float x0, float y0, float x1, float y1, float c, ImVec2 a, ImVec2 b, ImU32 a_tint)
	{
		if (!a_t) { ImVec2 p[8]; Oct(x0, y0, x1, y1, c, p); dl->AddConvexPolyFilled(p, 8, C(IM_COL32(16, 19, 21, 255))); return; }
		const float w = x1 - x0, h = y1 - y0;
		auto uv = [&](float x, float y) { return ImVec2{ a.x + (b.x - a.x) * (x - x0) / w, a.y + (b.y - a.y) * (y - y0) / h }; };
		auto q = [&](float ax0, float ax1, float ay, float bx0, float bx1, float by) {
			dl->AddImageQuad(Tex(a_t), P(ax0, ay), P(ax1, ay), P(bx1, by), P(bx0, by), uv(ax0, ay), uv(ax1, ay), uv(bx1, by), uv(bx0, by), a_tint);
		};
		q(x0 + c, x1 - c, y0, x0, x1, y0 + c), q(x0, x1, y0 + c, x0, x1, y1 - c), q(x0, x1, y1 - c, x0 + c, x1 - c, y1);
	}
	// a field cut into the slab; lit: a raised plate of the same stone, its groove burning
	void Slot(float x0, float y0, float x1, float y1, bool on, float c = 22)
	{
		const float w = std::min(1.0f, (x1 - x0) / 1300.0f), h = std::min(1.0f, (y1 - y0) / 510.0f);
		const int   lum = on ? 168 : 77;
		const float br = 0.84f + 0.16f * std::sin(now * 2.6f);
		Cut(g_m2Panel, x0, y0, x1, y1, c, { 150.0f / 1600.0f, 90.0f / 720.0f }, { (150.0f + 1300.0f * w) / 1600.0f, (90.0f + 510.0f * h) / 720.0f }, C(IM_COL32(lum, lum, lum, 255)));
		ImVec2 p[8];
		Oct(x0, y0, x1, y1, c, p);
		dl->AddPolyline(p, 8, C(IM_COL32(2, 3, 4, 255)), ImDrawFlags_Closed, 4.0f * m);
		dl->AddLine({ p[5].x, p[5].y + 2.5f * m }, { p[4].x, p[4].y + 2.5f * m }, C(IM_COL32(74, 80, 86, 255)), std::max(1.0f, m));
		if (!on) return;
		Oct(x0 + 7, y0 + 7, x1 - 7, y1 - 7, c - 3, p);
		for (int g = 4; g >= 1; --g) dl->AddPolyline(p, 8, C(acc, 0.10f * br), ImDrawFlags_Closed, (2.0f + 3.4f * static_cast<float>(g)) * m);
		dl->AddPolyline(p, 8, C(acc, 0.95f * br), ImDrawFlags_Closed, 2.2f * m);
	}
	void Line(float x0, float y, float x1)
	{
		dl->AddRectFilled(P(x0, y - 1.5f), P(x1, y + 1.5f), C(IM_COL32(4, 5, 6, 255)));
		dl->AddRectFilled(P(x0, y + 1.5f), P(x1, y + 2.6f), C(IM_COL32(70, 74, 80, 255)));
		dl->AddRectFilled(P(x0, y - 0.7f), P(x1, y + 0.7f), C(acc, 0.45f));
	}
	void Gem(float x, float y, float r, bool a_full, bool a_soft = true)
	{
		const ImVec2 p[4] = { P(x, y - r * 1.35f), P(x + r, y), P(x, y + r * 1.35f), P(x - r, y) };
		if (a_full && a_soft) for (int g = 3; g >= 1; --g) dl->AddQuadFilled(P(x, y - (r + 4.0f * g) * 1.35f), P(x + r + 4.0f * g, y), P(x, y + (r + 4.0f * g) * 1.35f), P(x - r - 4.0f * g, y), C(acc, 0.10f));
		dl->AddQuadFilled(p[0], p[1], p[2], p[3], a_full ? C(acc, 0.95f) : C(IM_COL32(8, 10, 11, 255)));
		dl->AddQuad(p[0], p[1], p[2], p[3], C(a_full ? IM_COL32(230, 240, 235, 255) : IM_COL32(110, 118, 126, 255)), 1.5f * m);
	}
	void Disc(float x, float y, float r, bool on)
	{
		if (on) for (int g = 3; g >= 1; --g) dl->AddCircle(P(x, y), (r + 1.0f) * m, C(acc, 0.13f), 48, (3.0f + 5.0f * static_cast<float>(g)) * m);
		dl->AddCircleFilled(P(x, y), r * m, C(IM_COL32(9, 11, 12, 255)), 48);
		dl->AddCircle(P(x, y), r * m, on ? C(acc) : C(IM_COL32(92, 98, 106, 255)), 48, 2.0f * m);
	}
	void Key(float x, float y, const char* a_kb, const char* a_pad)
	{
		if (g_padLast) { PadGlyph(dl, P(x, y), 22.0f * m, a_pad, al); return; }
		const float w = std::max(21.0f, W(H(), 21, a_kb) * 0.5f + 13.0f);
		Box(x - w, y - 21, x + w, y + 21, 7, IM_COL32(10, 12, 13, 255), IM_COL32(120, 128, 136, 255));
		Text(x, y - 13, a_kb, H(), 21, kDim, 'c');
	}
	void Icon(ID3D11ShaderResourceView* a_t, float x, float y, float r, ImVec2 a, ImVec2 b, float a_lum = 1.0f, float a_a = 1.0f)
	{
		const int l = static_cast<int>(255 * std::clamp(a_lum, 0.0f, 1.0f));
		if (a_t) dl->AddImage(Tex(a_t), P(x - r, y - r), P(x + r, y + r), a, b, C(IM_COL32(l, l, l, 255), a_a));
	}
	void Emblem8(int a_i, float x, float y, float r, float a_lum = 1.0f, float a_a = 1.0f)
	{
		if (a_i < 0) return;
		const ImVec2 a{ static_cast<float>(a_i % 8) / 8.0f, static_cast<float>(a_i / 8) / 4.0f };
		Icon(g_itemEmblems, x, y, r, a, { a.x + 0.125f, a.y + 0.25f }, a_lum, a_a);
	}
	void Halo(float x, float y, float r, ImU32 col, float k)
	{
		for (int g = 7; g >= 1; --g) dl->AddCircleFilled(P(x, y), r * (0.35f + 0.65f * static_cast<float>(g) / 7.0f) * m, C(col, k / 7.0f), 40);
	}
};

// the stone every screen in this look shares (the altar's menu, the class picker, the Codex)
void LoadStone()
{
	static bool tried = false;
	if (!tried && g_device) {
		tried = true;
		DirectX::CreateWICTextureFromFile(g_device, g_context, L"Data\\Interface\\CurseOfAlduin\\altar_slab.png", nullptr, &g_slab);
		DirectX::CreateWICTextureFromFile(g_device, g_context, L"Data\\Interface\\CurseOfAlduin\\altar_slab_glow.png", nullptr, &g_slabGlow);
		if (!g_m2Panel) DirectX::CreateWICTextureFromFile(g_device, g_context, L"Data\\Interface\\CurseOfAlduin\\menu2_panel.png", nullptr, &g_m2Panel);
		logger::info("hud: the altar's stone menu - slab {} light {} plate {}", g_slab != nullptr, g_slabGlow != nullptr, g_m2Panel != nullptr);
	}
}
// (Noah, Dec 24: "A Yes all of them" - every screen in the altar's stone) a card of it drawn from the screen's own pixels
void StoneCard(ImDrawList* dl, ImVec2 a, ImVec2 b, float k, bool a_on, float a_al = 1.0f, ImU32 a_acc = IM_COL32(92, 240, 128, 255), float a_c = 12.0f)
{
	StoneUi p{ dl, k * 0.75f, 0, 0, a_al, static_cast<float>(ImGui::GetTime()), a_acc };
	const float m = 1.0f / p.m;
	p.Slot(a.x * m, a.y * m, b.x * m, b.y * m, a_on, a_c);
}
// a class's colour lifted toward white, for words over a picture
ImU32 StoneLift(ImU32 c)
{
	const auto ch = [&](int s) { const int v = (c >> s) & 0xFF; return static_cast<ImU32>(v + (255 - v) * 55 / 100) << s; };
	return ch(IM_COL32_R_SHIFT) | ch(IM_COL32_G_SHIFT) | ch(IM_COL32_B_SHIFT) | (0xFFu << IM_COL32_A_SHIFT);
}
// the number key of a card, on a small plate of its frame
void StoneTag(ImDrawList* dl, ImVec2 c, float k, const std::string& t, ImU32 a_col, float a_on, float a_al = 1.0f)
{
	StoneUi p{ dl, k * 0.75f, 0, 0, a_al, 0, a_col };
	const float x = c.x / p.m, y = c.y / p.m;
	p.Box(x - 24, y - 21, x + 24, y + 21, 10, IM_COL32(9, 11, 12, 255), Fade(a_col, 0.45f + 0.5f * a_on));
	p.Text(x, y - 13, t, StoneUi::T(), 22, StoneUi::kSil, 'c');
}
// a picture's corners cut like its frame's (the stone laid back over them) and its edge drawn
void StoneRim(ImDrawList* dl, ImVec2 a, ImVec2 b, float k, ImU32 a_col, float a_on, float a_al = 1.0f)
{
	const float ct = 20 * k;
	const int   l = 77 + static_cast<int>(91 * a_on);
	if (g_m2Panel) for (int q = 0; q < 4; ++q) {
		const ImVec2 o{ q % 2 ? b.x : a.x, q / 2 ? b.y : a.y };
		const float  sx = q % 2 ? -ct : ct, sy = q / 2 ? -ct : ct;
		const ImVec2 u{ q % 2 ? 0.60f : 0.30f, q / 2 ? 0.60f : 0.30f };
		dl->PushTexture(StoneUi::Tex(g_m2Panel));
		dl->PrimReserve(3, 3);
		const auto ix = static_cast<ImDrawIdx>(dl->_VtxCurrentIdx);
		const ImU32 c = Fade(IM_COL32(l, l, l, 255), a_al);
		dl->PrimWriteIdx(ix), dl->PrimWriteIdx(static_cast<ImDrawIdx>(ix + 1)), dl->PrimWriteIdx(static_cast<ImDrawIdx>(ix + 2));
		dl->PrimWriteVtx(o, u, c), dl->PrimWriteVtx({ o.x + sx, o.y }, { u.x + 0.015f, u.y }, c), dl->PrimWriteVtx({ o.x, o.y + sy }, { u.x, u.y + 0.03f }, c);
		dl->PopTexture();
	}
	const ImVec2 p[8] = { { a.x + ct, a.y }, { b.x - ct, a.y }, { b.x, a.y + ct }, { b.x, b.y - ct }, { b.x - ct, b.y }, { a.x + ct, b.y }, { a.x, b.y - ct }, { a.x, a.y + ct } };
	dl->AddPolyline(p, 8, IM_COL32(3, 4, 5, static_cast<int>(255 * a_al)), ImDrawFlags_Closed, 4.0f * k);
	dl->AddPolyline(p, 8, Fade(a_col, (0.25f + 0.45f * a_on) * a_al), ImDrawFlags_Closed, 1.2f * k);
}
// the slab itself, its cracks breathing
void StoneSlab(ImDrawList* dl, ImVec2 a, ImVec2 b, ImU32 a_acc, float a_al = 1.0f)
{
	if (!g_slab) { dl->AddRectFilled(a, b, IM_COL32(18, 21, 23, static_cast<int>(250 * a_al))); return; }
	dl->AddImage(StoneUi::Tex(g_slab), a, b, { 0, 0 }, { 1, 1 }, Fade(IM_COL32_WHITE, a_al));
	if (!g_slabGlow) return;
	const float br = 0.5f + 0.5f * std::sin(static_cast<float>(ImGui::GetTime()) * 6.2831853f / 4.0f);
	dl->AddCallback(AddOn, nullptr);
	dl->AddImage(StoneUi::Tex(g_slabGlow), a, b, { 0, 0 }, { 1, 1 }, Fade(a_acc, a_al * (0.30f + 0.20f * br)));
	dl->AddCallback(ImDrawCallback_ResetRenderState, nullptr);
}

void StoneAltar(ImDrawList* dl, const Hud::State& s, ImVec2 size, float now)
{
	// (Cinzel at the sizes the pictures set it: not the pop-ups' smaller cut)
	struct Words { bool a = g_tmNew, b = g_tmWords; Words() { g_tmNew = g_tmWords = true; } ~Words() { g_tmNew = a, g_tmWords = b; } } words;
	LoadStone();
	const float dt = std::clamp(ImGui::GetIO().DeltaTime, 0.0f, 0.1f);
	static float openT = 0.0f, lastSeen = -10.0f;
	if (now - lastSeen > 0.5f) openT = 0.0f;
	lastSeen = now, openT += dt;
	const float fade = EaseOut(openT / 0.4f);
	for (int i = 0; i < dl->VtxBuffer.Size; ++i) {   // (the HUD drawn so far fades out as the altar comes up)
		auto&      c = dl->VtxBuffer[i].col;
		const auto a = static_cast<ImU32>(static_cast<float>((c >> IM_COL32_A_SHIFT) & 0xFF) * (1.0f - fade));
		c = (c & ~IM_COL32_A_MASK) | (a << IM_COL32_A_SHIFT);
	}
	StoneUi p{ dl, std::min(size.x / 2560.0f, size.y / 1440.0f), 0, 0, fade, now, s.altarFreed ? IM_COL32(96, 170, 255, 255) : IM_COL32(92, 240, 128, 255) };
	p.ox = (size.x - 2560.0f * p.m) * 0.5f, p.oy = (size.y - 1440.0f * p.m) * 0.5f + (1.0f - fade) * 14.0f * p.m;
	using U = StoneUi;
	const float m = p.m;
	dl->AddRectFilled({ 0, 0 }, size, IM_COL32(3, 4, 5, static_cast<int>(150 * fade)));
	if (g_slab) dl->AddImage(U::Tex(g_slab), p.P(180, 130), p.P(2380, 1320), { 0, 0 }, { 1, 1 }, p.C(IM_COL32_WHITE));
	else p.Box(200, 150, 2360, 1300, 40, IM_COL32(18, 21, 23, 250), IM_COL32(90, 96, 102, 255));
	if (g_slabGlow) {   // the light in its cracks, breathing slowly
		const float br = 0.5f + 0.5f * std::sin(now * 6.2831853f / 4.0f);
		dl->AddCallback(AddOn, nullptr);
		dl->AddImage(U::Tex(g_slabGlow), p.P(180, 130), p.P(2380, 1320), { 0, 0 }, { 1, 1 }, p.C(p.acc, 0.34f + 0.22f * br));
		dl->AddCallback(ImDrawCallback_ResetRenderState, nullptr);
	}
	// (the stone darkened, softly, under the small words)
	auto dusk = [&](float x0, float y0, float x1, float y1, float f, int a) {
		const ImU32 c = p.C(IM_COL32(7, 9, 10, a)), z = IM_COL32(7, 9, 10, 0);
		dl->AddRectFilledMultiColor(p.P(x0, y0 - f), p.P(x1, y0), z, z, c, c);
		dl->AddRectFilled(p.P(x0, y0), p.P(x1, y1), c);
		dl->AddRectFilledMultiColor(p.P(x0, y1), p.P(x1, y1 + f), c, c, z, z);
		dl->AddRectFilledMultiColor(p.P(x0 - f, y0), p.P(x0, y1), z, c, c, z);
		dl->AddRectFilledMultiColor(p.P(x1, y0), p.P(x1 + f, y1), c, z, z, c);
	};
	dusk(290, 200, 2270, 500, 34, 150);
	dusk(290, 1180, 2270, 1226, 16, 130);

	const int cls = Classes::Get();
	p.Text(1280, 186, "THE ECHO ALTAR", U::T(), 54, U::kSil, 'c', 8, 0.5f);
	{
		const std::string state = s.altarFreed ? "FREED" : "CURSED";
		p.Text(1280, 252, s.trialCity.empty() ? state : Upper(s.trialCity) + "  \xC2\xB7  " + state, U::H(), 23, p.acc, 'c', 7);
	}
	p.Text(300, 196, cls >= 0 ? Upper(std::string(Classes::Name(cls))) : std::string("CHOOSE YOUR CLASS"), U::H(), 26, U::kDim, 'l', 5);
	if (g_essence) {
		const int   fr = static_cast<int>(ImGui::GetTime() * 24.0) % 109;
		const float uu = static_cast<float>(fr % 11) / 11.0f, vv = static_cast<float>(fr / 11) / 10.0f;
		p.Icon(g_essence, 2225, 221, 45, { uu, vv }, { uu + 1.0f / 11.0f, vv + 0.1f });
	}
	p.Text(2170, 200, Num(s.points), U::T(), 34, U::kSil, 'r', 2);

	std::vector<int> tabs;
	if (cls >= 0) {
		tabs.push_back(210);
		if (!s.armoryLines.empty()) tabs.push_back(211);
	}
	tabs.push_back(212), tabs.push_back(213);
	if (s.trialsOn) tabs.push_back(214);
	if (!s.whispers.empty()) tabs.push_back(215);
	const int open = std::find(tabs.begin(), tabs.end(), s.altarOpen) != tabs.end() ? s.altarOpen : tabs.front();
	static int   lastOpen = -1;
	static float tabT = 1.0f;
	if (open != lastOpen) lastOpen = open, tabT = 0.0f;
	tabT = std::min(1.0f, tabT + dt / 0.25f);
	{
		const float tw = 306.0f, x0 = 1280.0f - tw * static_cast<float>(tabs.size()) * 0.5f;
		p.Line(300, 440, 2260);
		for (std::size_t i = 0; i < tabs.size(); ++i) {
			const int   t = tabs[i];
			const bool  on = t == open;
			const float cx = x0 + tw * (static_cast<float>(i) + 0.5f), r = on ? 38.0f : 33.0f;
			p.Disc(cx, 338, r + 10, on);
			if (t == 212) {   // the Perks: a rune stone (your class's first)
				const auto menu = Perks::Menu();
				const int  q = menu.empty() ? 0 : menu.front();
				p.Icon(g_perkIcons[q], cx, 338, r, { 0, 0 }, { 1, 1 }, on ? 1.0f : 0.6f);
			} else p.Emblem8(t == 210 ? 20 : t == 211 ? 21 : t == 213 ? 22 : t == 214 ? 23 : 25, cx, 338, r, on ? 1.0f : 0.55f);
			p.Text(cx, 398, t == 210 ? "YOUR KIT" : t == 211 ? "ARMORY" : t == 212 ? "PERKS" : t == 213 ? "THU'UM" : t == 214 ? "TRIALS" : "WHISPERS", on ? U::T() : U::H(), 23, on ? U::kSil : U::kFaint, 'c', 3, on ? 0.6f : 0);
			if (on) p.Gem(cx, 440, 11, true);
		}
		p.Key(x0 - 40, 338, "Q", "LB");
		p.Key(x0 + tw * static_cast<float>(tabs.size()) + 40, 338, "E", "RB");
	}

	// ---- the open tab (it slides when it is longer than the slab)
	const float top = 466.0f, bot = 1158.0f;
	static float scroll = 0.0f, goal = 0.0f;
	if (tabT < 0.05f) scroll = goal = 0.0f;
	scroll += (goal - scroll) * std::min(1.0f, dt * 11.0f);
	p.al = fade * (0.15f + 0.85f * EaseOut(tabT));
	dl->PushClipRect(p.P(280, top - 8), p.P(2280, bot + 4), true);
	float y = 474.0f - scroll, f0 = -1, f1 = -1;
	auto  focus = [&](int a_row, float a_y0, float a_y1) { const bool on = s.altarFocus == a_row; if (on) f0 = a_y0, f1 = a_y1; return on; };
	auto  rgb = [](std::uint32_t c) { return IM_COL32((c >> 16) & 255, (c >> 8) & 255, c & 255, 255); };
	// one thing you can choose: its emblem, its name and tier, its words, its price
	auto row = [&](int a_id, float x0, float x1, int a_em, int a_icon, const std::string& a_name, const std::string& a_sub, int a_tier, const std::string& a_right, ImU32 a_rc, bool a_lock = false, float a_h = 126.0f) {
		const bool on = focus(a_id, y, y + a_h);
		p.Slot(x0, y, x1, y + a_h, on);
		const float mid = y + a_h * 0.5f, dim = a_lock ? 0.5f : 1.0f;
		float tx = x0 + 34;
		if (a_em >= 0 || a_icon >= 0) {
			p.Disc(x0 + 74, mid, 42, on);
			if (a_em >= 0) p.Emblem8(a_em, x0 + 74, mid, 35, on ? 1.0f : 0.88f * dim);
			else if (g_altarIcons && a_icon < 16) p.Icon(g_altarIcons, x0 + 74, mid, 32, { static_cast<float>(a_icon % 8) / 8.0f, static_cast<float>(a_icon / 8) / 2.0f }, { static_cast<float>(a_icon % 8) / 8.0f + 0.125f, static_cast<float>(a_icon / 8) / 2.0f + 0.5f }, dim);
			tx = x0 + 142;
		}
		const float rw = a_right.empty() ? 0.0f : p.W(U::T(), 28, a_right, 1) + 70.0f;
		float px = 29;
		const std::string nm = Upper(a_name);
		while (px > 20 && p.W(U::T(), px, nm, 1) > x1 - tx - rw - (a_tier >= 0 ? 130.0f : 20.0f)) px -= 1.0f;
		const float w = p.Text(tx, a_sub.empty() ? mid - px * 0.62f : y + 22, nm, U::T(), px, a_lock ? U::kFaint : U::kSil, 'l', 1, on ? 0.5f : 0);
		if (a_tier >= 0) for (int g = 0; g < 3; ++g) p.Gem(tx + w + 34 + static_cast<float>(g) * 28, (a_sub.empty() ? mid : y + 42), 8, g < a_tier);
		if (!a_sub.empty()) p.Wrap(tx, y + 66, x1 - tx - rw - 10, a_sub, 26, on ? U::kSil : a_lock ? U::kFaint : U::kDim, 'l', a_h > 110 ? 2 : 1);
		if (!a_right.empty()) p.Text(x1 - 40, mid - 18, a_right, U::T(), 28, a_rc, 'r', 1);
		y += a_h + 11;
	};
	auto itemEm = [](const std::string& n) { return Emblem(n); };

	const char* act = "Choose";
	if (open == 210 || cls < 0) {
		const float py = y, pyb = y + 676;
		float lx = 300;
		if (cls >= 0) {
			lx = 936;
			static constexpr float kFocusX[4] = { 0.55f, 0.48f, 0.50f, 0.55f };
			const float ar = (610.0f / 676.0f) / (16.0f / 9.0f), u0 = std::clamp(kFocusX[cls] - ar * 0.5f, 0.0f, 1.0f - ar);
			p.Cut(ClassPainting(cls), 300, py, 910, pyb, 34, { u0, 0 }, { u0 + ar, 1 }, p.C(IM_COL32_WHITE));
			dl->AddRectFilledMultiColor(p.P(304, pyb - 300), p.P(906, pyb - 34), IM_COL32(4, 6, 7, 0), IM_COL32(4, 6, 7, 0), p.C(IM_COL32(4, 6, 7, 215)), p.C(IM_COL32(4, 6, 7, 215)));
			dl->AddQuadFilled(p.P(304, pyb - 34), p.P(906, pyb - 34), p.P(874, pyb - 3), p.P(336, pyb - 3), p.C(IM_COL32(4, 6, 7, 215)));
			ImVec2 o[8];
			p.Oct(300, py, 910, pyb, 34, o);
			dl->AddPolyline(o, 8, p.C(IM_COL32(3, 4, 5, 255)), ImDrawFlags_Closed, 7 * m);
			p.Oct(306, py + 6, 904, pyb - 6, 32, o);
			dl->AddPolyline(o, 8, p.C(p.acc, 0.6f), ImDrawFlags_Closed, 2 * m);
			int tier = 0;
			for (const auto& l : s.kitLines) tier = std::max(tier, l.tier);
			p.Text(605, pyb - 104, Upper(std::string(Classes::Name(cls))), U::T(), 42, U::kSil, 'c', 5, 0.5f);
			p.Text(605, pyb - 48, tier <= 0 ? "Base" : tier == 1 ? "Tier I" : tier == 2 ? "Tier II" : "Legendary", U::B(), 25, U::kDim, 'c');
			act = "Take or upgrade";
		}
		for (const auto& l : s.kitLines) {
			const bool all = l.tier < 0;
			const std::string right = !l.carried ? std::string(all ? (l.name == "Collect Starting Kit" ? "COLLECT" : "CLAIM ALL") : "CLAIM") : l.cost > 0 ? Num(l.cost) : l.tier >= 3 ? std::string("LEGENDARY") : std::string();
			row(l.id, lx, 2260, all ? -1 : itemEm(l.name), all ? -1 : KitIcon(l.name), l.name, l.info, all ? -1 : std::clamp(l.tier, 0, 3), right, !l.carried || l.cost <= 0 ? p.acc : l.can ? U::kGoldS : U::kPoor);
		}
		if (cls >= 0) {   // the dragon glider (its bonds)
			static constexpr const char* kBond[4] = { "", "Wind-Rider", "Talon Strike", "Alduin's Thrall" };
			static constexpr const char* kNum[4] = { "", "I", "II", "III" };
			const int  have = std::clamp(s.dragonBond, 0, 3);
			const bool maxed = have >= 3, can = !maxed && !s.bondLocked && s.points >= Movement::kBondCost[std::min(have, 2)];
			const std::string sub = s.bondLocked ? std::string("Free Whiterun's Echo Altar to unlock it.") : maxed ? std::string("Every bond made. It is yours to the end.") : have == 0 ? std::string("Next: ") + kBond[1] + "." : fmt::format("Bond {}, {}. Next: {}.", kNum[have], kBond[have], kBond[have + 1]);
			row(5, lx, 2260, 18, -1, "Dragon Glider", sub, have, s.bondLocked ? std::string("LOCKED") : maxed ? std::string("LEGENDARY") : Num(Movement::kBondCost[have]), s.bondLocked ? U::kFaint : maxed ? p.acc : can ? U::kGoldS : U::kPoor, s.bondLocked);
		}
		row(30, lx, 2260, 20, -1, cls < 0 ? "Choose your class" : "Change class", cls < 0 ? "Necromancer, Battle-mage, Alchemist or Doomcaller. Your first is free." : "Your gear and spells stay with you.", -1,
			cls >= 0 ? Num(Classes::SwitchCost()) : std::string("CHOOSE"), cls < 0 ? p.acc : s.points >= Classes::SwitchCost() ? U::kGoldS : U::kPoor);
		if (cls >= 0) y = std::max(y, pyb);
	} else if (open == 211) {
		act = "Buy or upgrade";
		for (const auto& l : s.armoryLines) {
			const bool lock = l.cost <= 0;
			row(l.id, 300, 2260, itemEm(l.name), KitIcon(l.name), l.name, l.info, std::clamp(l.tier, 0, 3), lock ? std::string("LOCKED") : Num(l.cost), lock ? U::kFaint : l.can ? U::kGoldS : U::kPoor, lock);
		}
	} else if (open == 212) {   // Perks: every rune on its own stone, what it does, its price; yours lit
		const auto menu = Perks::Menu();
		std::vector<int> own;
		for (std::size_t q = 0; q < gen::kPerks.size() && q < s.perkStacks.size(); ++q) if (s.perkStacks[q] > 0) own.push_back(static_cast<int>(q));
		const int held = static_cast<int>(own.size());
		p.Text(300, y + 10, held >= s.perkSlots ? (s.perkSlots < gen::kMaxPerks ? "Every open place is full. More open as the nights go on." : "Every place is full. Give a rune back to take another.") : "Crush a rune in your hand and its power is yours, through death.", U::B(), 27, U::kDim);
		p.Text(1786, y + 14, "YOUR RUNES", U::H(), 21, U::kFaint, 'r', 4);
		for (int k = 0; k < gen::kMaxPerks; ++k) {
			const float x = 1850 + static_cast<float>(k) * 92;
			p.Disc(x, y + 28, 35, k < held);
			if (k < held) p.Icon(g_perkIcons[own[k]], x, y + 28, 30, { 0, 0 }, { 1, 1 });
			else if (k >= s.perkSlots) p.Text(x, y + 14, "\xC2\xB7", U::H(), 26, U::kFaint, 'c');
		}
		const float y0g = y + 82;
		const int   sel = menu.empty() ? -1 : menu[std::clamp(s.perkSel, 0, static_cast<int>(menu.size()) - 1)];
		const bool  rowOn = s.altarFocus == 3;
		act = "Crush the rune";
		for (int j = 0; j < static_cast<int>(menu.size()); ++j) {
			const int   q = menu[j];
			const float x0 = 300 + static_cast<float>(j % 4) * 494, y0 = y0g + static_cast<float>(j / 4) * 302;
			const bool  have = s.perkStacks[q] > 0, on = rowOn && q == sel;
			if (on) f0 = y0, f1 = y0 + 288;
			p.Slot(x0, y0, x0 + 478, y0 + 288, on);
			const std::uint32_t pc = static_cast<std::size_t>(q) < gen::kPerkColor.size() ? gen::kPerkColor[q] : 0xC8B48CFF;
			if (on || have) p.Halo(x0 + 100, y0 + 134, 104, IM_COL32((pc >> 24) & 255, (pc >> 16) & 255, (pc >> 8) & 255, 255), on ? 0.55f : 0.36f);
			p.Icon(g_perkIcons[q], x0 + 100, y0 + 132, on ? 86.0f : 78.0f, { 0, 0 }, { 1, 1 }, on || have ? 1.0f : 0.8f);
			const std::string nm = Upper(std::string(gen::kPerks[q].label));
			const auto nr = p.Rows(nm, U::T(), 25, 258);
			for (std::size_t r = 0; r < nr.size(); ++r) p.Text(x0 + 204, y0 + 36 + static_cast<float>(r) * 29, nr[r], U::T(), 25, U::kSil, 'l', 0, on ? 0.5f : 0);
			const float dy = y0 + 50 + static_cast<float>(nr.size()) * 29;
			p.Wrap(x0 + 204, dy, 258, std::string(gen::kPerkDesc[q]), 23, on ? U::kSil : U::kDim, 'l', static_cast<int>((y0 + 224 - dy) / 27.0f));
			if (have) {
				p.Gem(x0 + 212, y0 + 247, 7, true);
				p.Text(x0 + 230, y0 + 234, on ? "GIVE BACK  +" + Num(gen::kPerks[q].cost / 2) : std::string("YOURS"), U::H(), 21, p.acc, 'l', on ? 1.0f : 3.0f);
				if (on) act = "Give the rune back";
			} else p.Text(x0 + 204, y0 + 229, Num(gen::kPerks[q].cost), U::T(), 27, s.points >= gen::kPerks[q].cost ? U::kGoldS : U::kPoor);
		}
		y = y0g + static_cast<float>((menu.size() + 3) / 4) * 302 - 14;
	} else if (open == 213) {
		auto* pl = RE::PlayerCharacter::GetSingleton();
		auto* up = RE::TESDataHandler::GetSingleton()->LookupForm<RE::TESShout>(gen::kUpdraftShout, gen::kPlugin);
		auto* tiny = RE::TESDataHandler::GetSingleton()->LookupForm<RE::TESShout>(gen::kDanceShout, gen::kPlugin);
		struct Sh { const char *name, *city, *w[3], *how; bool known; };
		const Sh sh[2] = { { "DRAGON'S UPDRAFT", "WHITERUN", { "VEN", "GAAR", "NOS" }, "The dragon glider's shout. A whirlwind lifts you, then you glide.", pl && up && pl->HasShout(up) },
			{ "TINY TERRORS", "SOLITUDE", { "MAL", "DIIL", "KROH" }, "The dead shrink to a toddler's size and fall to one blow.", pl && tiny && pl->HasShout(tiny) } };
		if (s.shrineShout >= 0 && s.shrineShout < static_cast<int>(gen::kShouts.size())) row(4, 300, 2260, 22, -1, "Learn " + std::string(gen::kShouts[s.shrineShout].label), "This altar's shout waits for you, freely given.", -1, "LEARN", p.acc), act = "Learn";
		for (int i = 0; i < 2; ++i) {
			const float x0 = 300 + static_cast<float>(i) * 994, x1 = x0 + 966, cx = (x0 + x1) * 0.5f;
			p.Slot(x0, y, x1, y + 520, false, 30);
			p.Text(cx, y + 48, sh[i].name, U::T(), 42, U::kSil, 'c', 4, sh[i].known ? 0.5f : 0);
			p.Text(cx, y + 108, std::string(sh[i].city) + "  \xC2\xB7  " + (sh[i].known ? "LEARNED" : "NOT YET LEARNED"), U::H(), 21, sh[i].known ? p.acc : U::kFaint, 'c', 4);
			for (int w = 0; w < 3; ++w) {
				const float wx = cx + static_cast<float>(w - 1) * 250;
				p.Text(wx, y + 208, sh[i].w[w], U::T(), 62, sh[i].known ? p.acc : IM_COL32(96, 104, 112, 255), 'c', 3, sh[i].known ? 0.8f : 0);
				if (w < 2) p.Gem(wx + 125, y + 246, 7, sh[i].known);
			}
			p.Wrap(cx, y + 360, 760, sh[i].known ? std::string(sh[i].how) : std::string(sh[i].how) + (i ? " Free Solitude's Echo Altar to learn it." : " Free Whiterun's Echo Altar to learn it."), 27, U::kDim, 'c');
		}
		y += 520;
	} else if (open == 214) {   // Trials: three as a path, the one to take next lit; the Dragon Priest after them
		constexpr int kN = 3;
		int done = 0;
		for (int q = 0; q < kN; ++q) done += (s.trialDone >> q) & 1;
		const bool full = done >= kN || s.trialActive == 6;
		p.Text(1280, y - 2, !s.trialLock.empty() ? "Locked - " + s.trialLock : std::string(Party::FriendCount() > 0 ? "Three trials, shared with your party, one after another, at night. Then the Dragon Priest comes." : "Three trials, one after another, at night. Then the Dragon Priest comes."), U::B(), 27, s.trialLock.empty() ? U::kDim : U::kPoor, 'c');
		act = "Begin the trial";
		const float cw = 638, gap = 23, y0 = y + 52;
		static constexpr const char* kRoman[4] = { "I", "II", "III", "IV" };
		for (int q = 0; q < kN; ++q) {
			const float x0 = 300 + static_cast<float>(q) * (cw + gap), cx = x0 + cw * 0.5f;
			const bool  dn = (s.trialDone >> q) & 1, active = s.trialActive == q + 1, next = !dn && !active && !full && q == s.trialNext, live = dn || active || next;
			const bool  on = focus(10 + q, y0, y0 + 474);
			p.Slot(x0, y0, x0 + cw, y0 + 474, on, 28);
			constexpr float ph = 262;
			const float iw = cw - 24, vv = (ph / iw) * (16.0f / 9.0f);
			if (const int kd = s.trialKind[q]; kd >= 0 && kd < 12 && g_trialCards[kd]) {
				const int l = live ? 255 : 118;
				p.Cut(g_trialCards[kd], x0 + 12, y0 + 12, x0 + 12 + iw, y0 + 12 + ph, 20, { 0, (1 - vv) * 0.45f }, { 1, (1 - vv) * 0.45f + vv }, p.C(IM_COL32(l, l, l, 255)));
			}
			p.Gem(cx, y0 + 12 + ph, 26, dn, dn);
			p.Text(cx, y0 + ph - 1, kRoman[q], U::T(), 21, dn ? IM_COL32(10, 20, 14, 255) : U::kSil, 'c');
			p.Text(cx, y0 + ph + 52, Upper(s.trialTitle[q]), U::T(), 29, live ? U::kSil : U::kFaint, 'c', 1, on ? 0.5f : 0);
			p.Wrap(cx, y0 + ph + 94, cw - 70, s.trialDesc[q], 25, live ? U::kDim : U::kFaint, 'c', 2);
			p.Text(cx, y0 + 430, dn ? "DONE" : active ? "UNDER WAY" : next ? "NEXT, TONIGHT" : "LOCKED", U::H(), 20, live ? p.acc : U::kFaint, 'c', 4);
		}
		const bool bossUp = s.trialActive == 6;
		p.Slot(300, y0 + 490, 2260, y0 + 624, bossUp);
		p.Text(1280, y0 + 512, "THE DRAGON PRIEST: " + Upper(s.trialBoss), U::T(), 34, bossUp ? IM_COL32(255, 150, 126, 255) : U::kSil, 'c', 4);
		p.Text(1280, y0 + 566, s.trialBossLine, U::B(), 26, U::kDim, 'c');
		y = y0 + 624;
	} else {   // Whispers: the altar's own, then each wonder's, every one opening to its cards
		act = "Open or close";
		for (int g = 0; g < 5; ++g) {
			int n = 0;
			for (const auto& w : s.whispers) n += w.group == g ? 1 : 0;
			const bool op = s.whisperGroup == g && n > 0;
			row(400 + g, 300, 2260, -1, -1, Eggs::GroupName(g), std::string(), -1, n == 0 ? std::string("NOT YET HEARD") : fmt::format("{} HEARD", n), n == 0 ? U::kFaint : p.acc, n == 0, 84);
			if (!op) continue;
			float foot = y, wx = 340;
			auto  pic = [&](int a_pic) {
				if (a_pic < 0 || a_pic > 5 || !g_whisperCards[a_pic]) return;
				y = std::max(y, foot);
				p.Cut(g_whisperCards[a_pic], 340, y + 6, 1100, y + 6 + 427, 26, { 0, 0 }, { 1, 1 }, p.C(IM_COL32_WHITE));
				ImVec2 o[8];
				p.Oct(340, y + 6, 1100, y + 433, 26, o);
				dl->AddPolyline(o, 8, p.C(IM_COL32(3, 4, 5, 255)), ImDrawFlags_Closed, 5 * m);
				p.Oct(345, y + 11, 1095, y + 428, 24, o);
				dl->AddPolyline(o, 8, p.C(p.acc, 0.45f), ImDrawFlags_Closed, 1.6f * m);
				y += 6, foot = y + 446, wx = 1130;
			};
			pic(g);
			bool mainShown = false;
			for (int wi = 0; wi < static_cast<int>(s.whispers.size()); ++wi) {
				const auto& w = s.whispers[wi];
				if (w.group != g) continue;
				if (g == 0 && w.id >= 7000 && w.id < 7100 && !mainShown) mainShown = true, pic(5);
				row(300 + wi, wx, 2260, -1, -1, w.title, std::string(), -1, std::string(), 0, false, 74);
				if (w.text.empty()) continue;
				y += 4;
				y += static_cast<float>(p.Wrap(wx + 24, y, 2236 - wx - 24, w.text, 27, U::kSil)) * 27 * 1.22f + 18;
			}
			y = std::max(y, foot);
		}
	}
	const float len = y + scroll - 474.0f;
	dl->PopClipRect();
	if (f1 > bot) goal += f1 - bot;
	if (f0 >= 0 && f0 < 474.0f) goal -= 474.0f - f0;
	goal = std::clamp(goal, 0.0f, std::max(0.0f, len - (bot - 474.0f)));
	if (len > bot - 474.0f + 4) {   // (longer than the slab: how far down you are, on its right edge)
		const float h = bot - 474.0f, bh = h * h / len, by = 474.0f + (h - bh) * scroll / std::max(1.0f, len - h);
		dl->AddRectFilled(p.P(2284, 474), p.P(2288, bot), p.C(IM_COL32(6, 8, 9, 200)));
		dl->AddRectFilled(p.P(2283, by), p.P(2289, by + bh), p.C(p.acc, 0.7f), 3 * m);
	}

	// ---- the foot: what the buttons do, and the way out
	p.al = fade;
	p.Line(300, 1170, 2260);
	{
		float x = 300;
		const bool leave = s.altarFocus == 20;
		auto hint = [&](const char* a_kb, const char* a_pad, const std::string& t) {
			const float w = g_padLast ? 22.0f : std::max(21.0f, p.W(U::H(), 21, a_kb) * 0.5f + 13.0f);
			p.Key(x + w, 1204, a_kb, a_pad);
			x += w * 2 + 14;
			x += p.Text(x, 1190, t, U::B(), 24, U::kDim) + 46;
		};
		hint("ENTER", "A", leave ? "Leave" : act);
		hint("W  S", "DU", "Choose");
		hint("A  D", "DR", "Tabs");
		const float w = p.W(U::H(), 24, "LEAVE THE ALTAR", 3);
		if (leave) p.Slot(2260 - w - 60, 1180, 2260, 1230, true, 12);
		p.Text(2260 - (leave ? 30.0f : 0.0f), 1190, "LEAVE THE ALTAR", U::H(), 24, leave ? U::kSil : U::kFaint, 'r', 3, leave ? 0.5f : 0);
	}
}
