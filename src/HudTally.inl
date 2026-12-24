// (Noah, Nov 27 - the In-game UI direction he picked for every screen: "Ember Tally") the HUD and pop-ups drawn as his approved
// workshop screens (docs/workshop/v2/uiscreens.js + ui.css .dA): Barlow Condensed for the words in spaced capitals, Inter for
// the running text; ember orange and essence gold on warm parchment; no boxes - soft shadows behind the words. Sizes in the
// workshop's own unit (1u = 1% of a 16:10 screen's width = the screen's height / 62.5), so it scales with any screen's height
// and its places follow the corners.
// (included in Hud.cpp's unnamed namespace, after its drawing helpers)

ImFont* g_hf = nullptr;    // Barlow Condensed SemiBold: the words
ImFont* g_hfb = nullptr;   // Barlow Condensed Bold: the numbers and the titles
ImFont* g_cinzel = nullptr, *g_cinzelB = nullptr;   // (Dec 19, his pick "Cinzel") the new main menu's title and words
ImFont* g_inter = nullptr; // Inter: the running text
// (Noah, Dec 20: "the main menu UI pop-ups still match the old main menu loading screen" - his picks: the question boxes, Load page, Settings
// page and co-op party panel in the new look, the questions on a "Stone panel, green cracks", the choices "Like the menu words") while the
// new main menu draws its pages, the menu's words are Cinzel, silver lit in the curse's green (TallyMenu sets g_tmNew); Cinzel is far wider
// than Barlow Condensed, so the pages' words are set 0.8 the size with half the spacing to keep to their columns (g_tmWords: the main
// menu's own words, which keep the sizes he approved)
bool g_tmNew = false, g_tmWords = false;
ImFont* HF() { return g_tmNew && g_cinzel ? g_cinzel : g_hf ? g_hf : g_title; }
ImFont* HFB() { return g_tmNew && g_cinzelB ? g_cinzelB : g_hfb ? g_hfb : g_num; }
inline bool TmShrink(ImFont* f) { return g_tmNew && !g_tmWords && f && (f == g_cinzel || f == g_cinzelB); }
ImFont* Inter() { return g_inter ? g_inter : g_body; }

constexpr ImU32 kTAcc_ = IM_COL32(255, 122, 60, 255);
#define kTAcc (g_tmNew ? IM_COL32(120, 235, 145, 255) : kTAcc_)    // #ff7a3c ember
constexpr ImU32 kTEmb = IM_COL32(232, 112, 63, 255);    // #e8703f the bars' ember
constexpr ImU32 kTGold = IM_COL32(241, 200, 110, 255);  // #f1c86e essence gold
constexpr ImU32 kTInk_ = IM_COL32(245, 226, 184, 255);
#define kTInk (g_tmNew ? IM_COL32(236, 241, 245, 255) : kTInk_)   // #f5e2b8 titles
constexpr ImU32 kTTxt_ = IM_COL32(220, 207, 185, 255);
#define kTTxt (g_tmNew ? IM_COL32(205, 214, 220, 255) : kTTxt_)   // #dccfb9 words
constexpr ImU32 kTRead_ = IM_COL32(242, 234, 218, 255);
#define kTRead (g_tmNew ? IM_COL32(236, 240, 244, 255) : kTRead_)  // (Dec 14, "hard to read") the descriptions: near white
constexpr ImU32 kTLab_ = IM_COL32(230, 214, 187, 255);
#define TGR (g_tmNew ? 90 : 232)
#define TGG (g_tmNew ? 255 : 90)
#define TGB (g_tmNew ? 120 : 40)
#define kTLab (g_tmNew ? IM_COL32(200, 210, 216, 255) : kTLab_)   // #e6d6bb small labels
constexpr ImU32 kTRed = IM_COL32(192, 57, 43, 255);     // #c0392b blood

float TU(ImVec2 a_size) { return a_size.y / 62.5f; }

// a line with its letters spaced (a_track: of the type's size, as CSS letter-spacing in em)
ImVec2 TMeasure(ImFont* f, float px, const std::string& s, float a_track = 0.0f)
{
	if (TmShrink(f)) px *= 0.8f, a_track *= 0.5f;
	ImVec2 m = Measure(f, px, s);
	if (a_track != 0.0f && !s.empty()) {
		int n = 0;
		for (std::size_t i = 0; i < s.size(); ++i) n += (static_cast<unsigned char>(s[i]) & 0xC0) != 0x80 ? 1 : 0;
		m.x += a_track * px * static_cast<float>(std::max(0, n - 1));
	}
	return m;
}
// the text itself: a soft drop shadow under it, an optional glow round it (several faint copies), its letters spaced
void TText(ImDrawList* dl, ImFont* f, float px, ImVec2 p, ImU32 col, const std::string& s, float a_track = 0.0f, ImU32 a_glow = 0, float a_glowR = 0.0f, bool a_shadow = true)
{
	if (TmShrink(f)) px *= 0.8f, a_track *= 0.5f;
	if (s.empty() || !f) return;
	const float alpha = ((col >> IM_COL32_A_SHIFT) & 0xFF) / 255.0f;
	auto run = [&](ImVec2 at, ImU32 c) {
		if (a_track == 0.0f) { dl->AddText(f, px, at, c, s.c_str()); return; }
		float x = at.x;
		for (std::size_t i = 0; i < s.size();) {
			std::size_t j = i + 1;
			while (j < s.size() && (static_cast<unsigned char>(s[j]) & 0xC0) == 0x80) ++j;
			const std::string ch = s.substr(i, j - i);
			dl->AddText(f, px, { x, at.y }, c, ch.c_str());
			x += Measure(f, px, ch).x + a_track * px;
			i = j;
		}
	};
	if (a_glow && a_glowR > 0.0f) {
		const float r = std::min(a_glowR, std::max(1.0f, px * 0.05f));   // (a rim, never a smear: Noah, Nov 28 "the textures look blurry")
		for (const auto& o : { ImVec2{ -r, 0 }, ImVec2{ r, 0 }, ImVec2{ 0, -r }, ImVec2{ 0, r }, ImVec2{ -r * 0.7f, -r * 0.7f }, ImVec2{ r * 0.7f, r * 0.7f }, ImVec2{ r * 0.7f, -r * 0.7f }, ImVec2{ -r * 0.7f, r * 0.7f } }) {
			run({ p.x + o.x, p.y + o.y }, Fade(a_glow, 0.16f * alpha));
		}
	}
	if (a_shadow) run({ p.x, p.y + std::max(1.0f, px * 0.06f) }, IM_COL32(0, 0, 0, static_cast<int>(200 * alpha)));
	run(p, col);
}
void TTextC(ImDrawList* dl, ImFont* f, float px, float cx, float y, ImU32 col, const std::string& s, float a_track = 0.0f, ImU32 a_glow = 0, float a_glowR = 0.0f)
{
	TText(dl, f, px, { cx - TMeasure(f, px, s, a_track).x * 0.5f, y }, col, s, a_track, a_glow, a_glowR);
}
void TTextR(ImDrawList* dl, ImFont* f, float px, float rx, float y, ImU32 col, const std::string& s, float a_track = 0.0f, ImU32 a_glow = 0, float a_glowR = 0.0f)
{
	TText(dl, f, px, { rx - TMeasure(f, px, s, a_track).x, y }, col, s, a_track, a_glow, a_glowR);
}
// (Noah, Nov 28: "in the echo alter and menu selection UI the cursed essence balance should use that same blue UI look") your essence
// as the HUD's corner shows it: the turning blue soul, the number, CURSED ESSENCE in blue - a_align 0 left, 1 centred, 2 right of a_x
constexpr ImU32 kEssBlue = IM_COL32(120, 180, 255, 255);
void EssenceBadge(ImDrawList* dl, float a_x, float a_y, float u, int a_points, float a_alpha, int a_align)
{
	const std::string num = Num(a_points);
	const float nh = 1.15f * u, lh = 0.55f * u, cr = 0.95f * u;
	const float tw = std::max(TMeasure(HFB(), nh, num).x, TMeasure(HF(), lh, "CURSED ESSENCE", 0.35f).x);
	const float W = cr * 2.0f + 0.6f * u + tw;
	const float x0 = a_align == 0 ? a_x : a_align == 1 ? a_x - W * 0.5f : a_x - W;
	const ImVec2 coin{ x0 + cr, a_y + cr * 0.85f };
	if (auto* tex = g_essence) {
		// (Noah, Dec 14: "In the echo alter UI the cursed essence on the bottom right should be the one animated emblem ... Right now it shows a
		// bunch of them in a box sliding around" - it still read the old 8x6 sheet) one frame of the 11x10 flipbook at a time, as the HUD's
		const int fr = static_cast<int>(ImGui::GetTime() * 24.0) % 109;
		const float uu = (fr % 11) / 11.0f, vv = (fr / 11) / 10.0f, hh = cr * 1.55f;
		dl->AddCircleFilled(coin, cr * 1.05f, IM_COL32(0, 0, 0, static_cast<int>(110 * a_alpha)), 32);
		dl->AddImage(ImTextureID(reinterpret_cast<std::uintptr_t>(tex)), { coin.x - hh, coin.y - hh }, { coin.x + hh, coin.y + hh }, { uu, vv }, { uu + 1.0f / 11.0f, vv + 1.0f / 10.0f }, IM_COL32(255, 255, 255, static_cast<int>(255 * a_alpha)));
	} else {
		dl->AddCircleFilled(coin, cr * 0.8f, Fade(kEssBlue, a_alpha), 28);
	}
	const float tx = x0 + cr * 2.0f + 0.6f * u;
	TText(dl, HFB(), nh, { tx, a_y - 0.1f * u }, Fade(IM_COL32(232, 240, 255, 255), a_alpha), num, 0.0f, IM_COL32(90, 150, 255, 255), 0.06f * u);
	TText(dl, HF(), lh, { tx, a_y + nh + 0.05f * u }, Fade(kEssBlue, a_alpha * 0.95f), "CURSED ESSENCE", 0.35f);
}
// a box's soft fade (Noah: "make the transitions and visuals fade in and out smoothly"): in over a_in seconds, out over its last
// a_out of a_total
float TFade(float a_left, float a_total, float a_in = 0.35f, float a_out = 0.6f)
{
	if (a_total <= 0.0f) return std::clamp(a_left / a_out, 0.0f, 1.0f);
	const float shown = a_total - a_left;
	return std::clamp(std::min(shown / a_in, a_left / a_out), 0.0f, 1.0f);
}
// (Noah: "a soft gradient fade in and out on every pop-up box") any box drawn inside one of these fades in when it first appears:
// whatever it put in the draw list this frame is dimmed by its own alpha, which rises over 0.3 s from the frame it starts showing
// (a box gone for a moment starts again from clear). Keyed by name, so each box keeps its own.
struct BoxFade
{
	ImDrawList* dl;
	int         v0;
	const char* id;
	BoxFade(ImDrawList* a_dl, const char* a_id) : dl(a_dl), v0(a_dl ? a_dl->VtxBuffer.Size : 0), id(a_id) {}
	~BoxFade()
	{
		if (!dl) return;
		static std::unordered_map<std::string_view, float> alpha;
		float& a = alpha[id];
		const bool shown = dl->VtxBuffer.Size > v0;
		const float dt = std::clamp(ImGui::GetIO().DeltaTime, 0.0f, 0.1f);
		a = shown ? std::min(1.0f, a + dt / 0.3f) : 0.0f;
		if (!shown || a >= 0.999f) return;
		const float e = a * a * (3.0f - 2.0f * a);
		for (int i = v0; i < dl->VtxBuffer.Size; ++i) {
			ImU32& c = dl->VtxBuffer[i].col;
			const ImU32 A = (c >> IM_COL32_A_SHIFT) & 0xFF;
			c = (c & ~IM_COL32_A_MASK) | (static_cast<ImU32>(static_cast<float>(A) * e) << IM_COL32_A_SHIFT);
		}
	}
};
// a smoked shadow fading out on every side behind a block of words (no box)
// (Noah, Dec 6: "can you make the text background a smooth black gradient? it looks like a bunch of lines") a box of shade with
// no steps in it: full inside a..b, then thinning on a smooth curve to nothing fx out to the sides and fy above and below - one mesh,
// its colour carried smoothly between thin rings (the old way stacked faint boxes, and each box's edge showed as a line)
void TSoftBox(ImDrawList* dl, ImVec2 a, ImVec2 b, float fx, float fy, float r, ImU32 col, float a_alpha)
{
	constexpr int kRings = 16, kCorner = 12, M = 4 * kCorner;
	if (a_alpha <= 0.004f || b.x <= a.x || b.y <= a.y) return;
	const ImVec2 uv = ImGui::GetFontTexUvWhitePixel();
	const float  A = static_cast<float>((col >> IM_COL32_A_SHIFT) & 0xFF) * std::clamp(a_alpha, 0.0f, 1.0f);
	const ImU32  rgb = col & ~IM_COL32_A_MASK;
	r = std::clamp(r, 0.0f, std::min(b.x - a.x, b.y - a.y) * 0.5f);
	const ImVec2 ctr[4] = { { b.x - r, a.y + r }, { b.x - r, b.y - r }, { a.x + r, b.y - r }, { a.x + r, a.y + r } };
	const int    vc = 1 + (kRings + 1) * M, ic = 3 * M + 6 * M * kRings;
	dl->PrimReserve(ic, vc);
	const auto base = static_cast<ImDrawIdx>(dl->_VtxCurrentIdx);
	auto put = [&](ImVec2 p, float al) {
		dl->_VtxWritePtr->pos = p, dl->_VtxWritePtr->uv = uv;
		dl->_VtxWritePtr->col = rgb | (static_cast<ImU32>(std::clamp(al, 0.0f, 255.0f) + 0.5f) << IM_COL32_A_SHIFT);
		++dl->_VtxWritePtr;
	};
	put({ (a.x + b.x) * 0.5f, (a.y + b.y) * 0.5f }, A);
	for (int k = 0; k <= kRings; ++k) {
		const float t = static_cast<float>(k) / kRings, sm = t * t * (3.0f - 2.0f * t);
		const float ex = fx * t, ey = fy * t;
		for (int j = 0; j < M; ++j) {
			const int   c = j / kCorner;
			const float th = (static_cast<float>(c) - 1.0f + static_cast<float>(j % kCorner) / (kCorner - 1)) * 1.5707963f;
			put({ ctr[c].x + (r + ex) * std::cos(th), ctr[c].y + (r + ey) * std::sin(th) }, A * (1.0f - sm));
		}
	}
	auto idx = [&](int v) { *dl->_IdxWritePtr++ = static_cast<ImDrawIdx>(base + v); };
	for (int j = 0; j < M; ++j) idx(0), idx(1 + j), idx(1 + (j + 1) % M);
	for (int k = 0; k < kRings; ++k) {
		for (int j = 0; j < M; ++j) {
			const int i0 = 1 + k * M + j, i1 = 1 + k * M + (j + 1) % M, o0 = i0 + M, o1 = i1 + M;
			idx(i0), idx(o0), idx(o1), idx(i0), idx(o1), idx(i1);
		}
	}
	dl->_VtxCurrentIdx += vc;
}
void TShade(ImDrawList* dl, ImVec2 a, ImVec2 b, float a_pad, float a_alpha)
{
	// (Noah, Nov 28: "I noticed these black background boxes on the pop ups and I also see this behind the quest UI") no box: a soft
	// dark haze that thins out past its edges, round at the corners (Dec 6: one smooth gradient, TSoftBox)
	const float in = a_pad * 0.35f;
	if (b.x - a.x <= 2 * in || b.y - a.y <= 2 * in) return;
	TSoftBox(dl, { a.x + in, a.y + in }, { b.x - in, b.y - in }, a_pad * 1.35f, a_pad * 1.35f, a_pad * 0.6f, IM_COL32(8, 5, 3, 170), a_alpha);
}
// a thin bar: a dark trough and its fill
void TBar(ImDrawList* dl, ImVec2 a, float w, float h, float v, ImU32 fill, ImU32 trough = IM_COL32(255, 255, 255, 41), bool a_glow = false)
{
	dl->AddRectFilled(a, { a.x + w, a.y + h }, trough);
	const float fw = w * std::clamp(v, 0.0f, 1.0f);
	if (a_glow && fw > 0) dl->AddRectFilled({ a.x, a.y - h }, { a.x + fw, a.y + 2 * h }, Fade(fill, 0.18f));
	if (fw > 0) dl->AddRectFilled(a, { a.x + fw, a.y + h }, fill);
}
// a ring that fills clockwise from the top (the hold, the Tablet weapon's uses)
void TRing(ImDrawList* dl, ImVec2 c, float r, float w, float v, ImU32 col, ImU32 track = IM_COL32(255, 255, 255, 38))
{
	dl->AddCircle(c, r, track, 64, w);
	if (v <= 0.0f) return;
	const float a0 = -1.5707963f, a1 = a0 + 6.2831853f * std::clamp(v, 0.0f, 1.0f);
	dl->PathArcTo(c, r, a0, a1, std::max(8, static_cast<int>(64 * v)));
	dl->PathStroke(col, 0, w);
}
// BO3's round tally - four strokes and a slash through them - scratched like runes, in ember (the workshop's tallySvg): its
// strokes on a 62-high grid, a_h high on screen; a_new: how far the newest is cut in (0..1)
float TallyWidth(int n, float a_h)
{
	float x = 6;
	for (int i = 0; i < n; ++i) x += i % 5 == 4 ? 15.0f : 13.0f;
	return (x + 6) * a_h / 62.0f;
}
void TallyMarks(ImDrawList* dl, ImVec2 p, float a_h, int n, float a_new, float a_alpha)
{
	// (Noah, Nov 28: "The tally marks themselves needs to look higher quality and textured with cool animations when starting a new
	// night" - his picks: A, Carved runes; "Cut in with sparks") each mark a groove cut in stone with ember glowing deep in it
	// (tools/tallytex.py, four strokes), laid along its mark; the newest is cut in stroke by stroke, sparks flying off the chisel
	const float s = a_h / 62.0f;
	const auto r = [](int i) { const double v = std::sin(i * 12.9898 + 3.1) * 43758.5453; return static_cast<float>(v - std::floor(v)); };
	struct Seg { ImVec2 a, b; };
	std::vector<Seg> segs;
	float x = 6;
	for (int i = 0; i < n; ++i) {
		if (i % 5 == 4) {
			const float x0 = x - 4 * 13 - 3;
			segs.push_back({ { x0, 44 - r(i) * 5 }, { x - 8, 17 + r(i + 3) * 4 } });
			x += 15;
			continue;
		}
		segs.push_back({ { x + r(i) * 3, 8 + r(i + 1) * 5 }, { x + 2 - r(i + 2) * 3, 54 - r(i + 5) * 5 } });
		x += 13;
	}
	const float now = static_cast<float>(ImGui::GetTime());
	for (std::size_t i = 0; i < segs.size(); ++i) {
		const bool newest = i + 1 == segs.size() && a_new < 1.0f;
		const float cut = newest ? std::clamp(a_new, 0.0f, 1.0f) : 1.0f;
		const auto a = segs[i].a, b0 = segs[i].b;
		const ImVec2 b{ a.x + (b0.x - a.x) * cut, a.y + (b0.y - a.y) * cut };
		const ImVec2 A{ p.x + a.x * s, p.y + a.y * s }, B{ p.x + b.x * s, p.y + b.y * s };
		const float L = std::hypot(B.x - A.x, B.y - A.y);
		if (L < 0.5f) continue;
		// (Noah, Dec 10: "I noticed this oval outline behind the tally marks can you clean up that and make the tally mark edges more
		// refined") no glow lens behind the mark any more: the groove alone, its edges smooth (tally.png mip-mapped, tools/tallytex.py)
		if (g_tallyTex) {
			const ImVec2 d{ (B.x - A.x) / L, (B.y - A.y) / L }, nrm{ -d.y, d.x };
			const float T = 14.0f * s * 0.5f;
			const float v0 = static_cast<float>(i % 4) / 4.0f, v1 = v0 + 0.25f;
			// (the texture's stroke starts and ends in points: a cut half-way shows the stroke's first part, its tip still sharp)
			dl->AddImageQuad(ImTextureID(reinterpret_cast<std::uintptr_t>(g_tallyTex)),
				{ A.x - nrm.x * T, A.y - nrm.y * T }, { B.x - nrm.x * T, B.y - nrm.y * T }, { B.x + nrm.x * T, B.y + nrm.y * T }, { A.x + nrm.x * T, A.y + nrm.y * T },
				{ 0.0f, v0 }, { cut, v0 }, { cut, v1 }, { 0.0f, v1 }, IM_COL32(255, 255, 255, static_cast<int>(255 * a_alpha)));
		} else {
			dl->AddLine(A, B, Fade(kTAcc, a_alpha), 5.5f * s);
			dl->AddLine(A, B, IM_COL32(255, 224, 189, static_cast<int>(217 * a_alpha)), 1.6f * s);
		}
		if (newest) {   // the chisel's tip: a white-hot point and sparks thrown off it
			dl->AddCircleFilled(B, 3.2f * s, IM_COL32(255, 236, 200, static_cast<int>(230 * a_alpha)), 12);
			for (int k = 0; k < 18; ++k) {
				const float ph = std::fmod(now * 2.6f + static_cast<float>(k) * 0.0557f * 7.0f, 1.0f);
				const float ang = -1.5707963f + (r(k * 3 + 1) - 0.5f) * 3.2f;   // (up and out, mostly)
				const float dist = (8.0f + 26.0f * r(k * 5 + 2)) * s * ph;
				const ImVec2 q{ B.x + std::cos(ang) * dist, B.y + std::sin(ang) * dist + 14.0f * s * ph * ph };   // (falling as they cool)
				const ImVec2 q0{ q.x - std::cos(ang) * 3.0f * s, q.y - std::sin(ang) * 3.0f * s };
				const float al = (1.0f - ph) * a_alpha;
				dl->AddLine(q0, q, IM_COL32(255, static_cast<int>(200 - 110 * ph), static_cast<int>(120 - 100 * ph), static_cast<int>(240 * al)), std::max(1.0f, 1.3f * s));
			}
		}
	}
}

// ---- the night: NIGHT, its tally (from night 21 its number in ember), the wave and the dead left; returns the foot of the box
float TallyNight(ImDrawList* dl, const Hud::State& s, ImVec2 size, float a_flash)
{
	const float u = TU(size);
	const ImVec2 p{ size.x * 0.024f, size.y * 0.036f };
	// (Noah, Dec 8: "hide the Nights Survived counter until the first night - I don't want it to say nights survived 0")
	if (!s.nightActive && s.round <= 0) return p.y;
	const bool waveOn = s.nightActive && s.waves > 0 && s.sanctuary.empty();
	const bool ev = s.nightActive && s.nightEvent >= 0 && s.nightEvent < static_cast<int>(gen::kEvents.size());
	// (Dec 4, the play-test: "THE PACK" twice - the night's kind and the wave's theme were the same words) said once
	const bool theme = waveOn && !s.waveTheme.empty() && !(ev && Upper(s.waveTheme) == Upper(std::string(gen::kEvents[s.nightEvent].label)));
	const std::string lab = s.nightActive ? "NIGHT" : "NIGHTS SURVIVED";
	const std::string sub = waveOn && s.waveRest <= 0 ? fmt::format("WAVE {} \xC2\xB7 {} LEFT", s.wave, std::max(0, s.waveLeft)) : waveOn ? fmt::format("WAVE {} RISES", std::min(s.wave + 1, s.waves)) : std::string();
	const float th = 4.6f * u;
	const float shade = 1.0f;
	float y = p.y;
	const float wTally = s.round >= 1 && s.round <= 10 ? std::min(TallyWidth(s.round, th), 22.0f * u) : TMeasure(HFB(), th * 1.05f, std::to_string(s.round)).x;
	const float w = std::max({ wTally, TMeasure(HF(), 0.62f * u, lab, 0.45f).x, TMeasure(HF(), 0.72f * u, sub, 0.14f).x }) + 1.0f * u;
	const float foot = p.y + 0.62f * u + 0.25f * u + th + (sub.empty() ? 0.0f : 0.25f * u + 0.9f * u) + (ev ? 0.9f * u : 0.0f) + (theme ? 0.9f * u : 0.0f);
	// (Noah, Dec 6: "there's a black box behind the Nights Arrived. Can you fix that?" - a shade with hard right and bottom edges) a soft
	// shade fading out on every side
	// (Noah, Dec 10: "Can you remove the black background behind the night counter?") no shade behind it at all now
	(void)shade, (void)w;
	TText(dl, HF(), 0.62f * u, { p.x, y }, kTLab, lab, 0.45f);
	y += 0.62f * u + 0.25f * u;
	const float fl = std::clamp(a_flash, 0.0f, 1.0f);
	if (s.round >= 1 && s.round <= 10) {
		// (the newest cut in as its night begins: roundFlash runs 2 .. 0)
		const float cut = std::clamp(1.0f - (a_flash - 1.0f), 0.0f, 1.0f);
		TallyMarks(dl, { p.x, y }, th, s.round, s.round > 0 ? cut : 1.0f, 1.0f);
	} else {
		// (Noah, Dec 5: "make the night number after the tally marks centered with the Nights survived text") under the label's middle
		const std::string num = std::to_string(s.round);
		const float labW = TMeasure(HF(), 0.62f * u, lab, 0.45f).x, numW = TMeasure(HFB(), th * 1.05f, num).x;
		TText(dl, HFB(), th * 1.05f, { p.x + std::max(0.0f, (labW - numW) * 0.5f), y - th * 0.12f }, fl > 0 ? IM_COL32(255, 210, 170, 255) : kTAcc, num, 0.0f, IM_COL32(232, 90, 40, 255), 0.45f * u);
	}
	y += th;
	if (!sub.empty()) {
		y += 0.25f * u;
		TText(dl, HF(), 0.72f * u, { p.x, y }, kTLab, sub, 0.14f);
		y += 0.9f * u;
	}
	if (ev) {
		const auto  t = gen::kEvents[s.nightEvent].tint;
		const ImU32 c = IM_COL32(std::min(255, static_cast<int>(((t >> 24) & 0xFF) * 1.6f) + 60), std::min(255, static_cast<int>(((t >> 16) & 0xFF) * 1.6f) + 60), std::min(255, static_cast<int>(((t >> 8) & 0xFF) * 1.6f) + 60), 255);
		TText(dl, HF(), 0.7f * u, { p.x, y }, c, Upper(std::string(gen::kEvents[s.nightEvent].label)), 0.18f);
		y += 0.9f * u;
	}
	if (theme) {
		TText(dl, HF(), 0.7f * u, { p.x, y }, s.waveThemeColor ? s.waveThemeColor : kTAcc, Upper(s.waveTheme), 0.18f);
		y += 0.9f * u;
	}
	return foot;
}

// ---- the quests you track, under the night (the altar's trials float over their altar instead - Noah's note)
void TallyQuests(ImDrawList* dl, const Hud::State& s, ImVec2 size, float a_top)
{
	const float u = TU(size);
	const float x = size.x * 0.024f, w = 17.0f * u;
	float y = std::max(a_top + 1.0f * u, size.y * 0.175f);
	auto wrap = [&](ImFont* f, float px, const std::string& str) {
		std::vector<std::string> rows(1);
		for (std::size_t p0 = 0, p1; p0 < str.size(); p0 = p1 + 1) {
			p1 = str.find(' ', p0);
			if (p1 == std::string::npos) p1 = str.size();
			if (p1 <= p0) continue;
			const std::string wd = str.substr(p0, p1 - p0);
			if (!rows.back().empty() && Measure(f, px, rows.back() + " " + wd).x > w && rows.size() < 3) rows.emplace_back();
			rows.back() += (rows.back().empty() ? "" : " ") + wd;
		}
		return rows;
	};
	// (the trial under way floats over its altar while its circle stands - TallyAltarQuest; a trial with none stays here)
	std::vector<Hud::State::Tracked> list;
	if (!s.questTitle.empty() && !s.ringOn) {
		std::string line = s.questGoal;
		if (s.questTimer >= 0) {
			const int t = std::max(0, static_cast<int>(std::ceil(s.questTimer)));
			line += fmt::format("   {}:{:02d}", t / 60, t % 60);
		}
		// (Dec 4, the play-test: the Whisper's riddle, "Carved on the altar: ...", never reached this HUD) under the goal
		if (!s.questSub.empty()) list.push_back({ s.questTitle, { line, s.questSub } });
		else list.push_back({ s.questTitle, { line } });
	}
	for (const auto& t : s.tracked) if (s.questTitle.empty() || t.title != s.questTitle) list.push_back(t);
	for (const auto& t : list) {
		const float y0 = y;
		std::vector<std::vector<std::string>> gl;
		float h = 0.74f * u + 0.3f * u;
		for (const auto& g : t.goals) { gl.push_back(wrap(Inter(), 0.66f * u, g)); h += 0.95f * u * gl.back().size(); }
		// (Noah, Nov 28: "the quest border to look a lot cleaner than just a gradient black oval" - his pick B) a slim gold rule down
		// the left of each quest, fading at its ends, the words beside it with a soft shadow - no dark area
		{
			const float rx = x - 0.85f * u, ry0 = y0 - 0.15f * u, ry1 = y0 + h - 0.35f * u, rm = (ry0 + ry1) * 0.5f;
			dl->AddRectFilledMultiColor({ rx, ry0 }, { rx + 0.12f * u, rm }, IM_COL32(232, 178, 74, 40), IM_COL32(232, 178, 74, 40), IM_COL32(232, 178, 74, 230), IM_COL32(232, 178, 74, 230));
			dl->AddRectFilledMultiColor({ rx, rm }, { rx + 0.12f * u, ry1 }, IM_COL32(232, 178, 74, 230), IM_COL32(232, 178, 74, 230), IM_COL32(232, 178, 74, 40), IM_COL32(232, 178, 74, 40));
		}
		TText(dl, HF(), 0.74f * u, { x, y }, kTInk, Upper(t.title), 0.16f);   // (TText's own soft shadow under the words)
		y += 0.74f * u + 0.3f * u;
		for (const auto& rows : gl) {
			for (const auto& r : rows) {
				TText(dl, Inter(), 0.66f * u, { x, y }, kTTxt, r);
				y += 0.95f * u;
			}
		}
		y += 0.7f * u;
		if (y > size.y * 0.62f) break;
	}
}

// ---- (Noah, Nov 28: "Skyrim's combat but improved and flashy" - his pick: weapon trails) a streak of light behind every swing,
// in the colour of the look your weapon wears: the blade's line from its middle to its point, kept for 0.16 s and drawn on the
// screen as a ribbon fading behind it, brighter along the point's edge
[[maybe_unused]] void SwingTrail(ImDrawList* dl, ImVec2 size)
{
	struct Smp { RE::NiPoint3 a, b; double t; };
	static std::deque<Smp> trail;
	const double now = ImGui::GetTime();
	while (!trail.empty() && now - trail.front().t > 0.16) trail.pop_front();
	auto* p = RE::PlayerCharacter::GetSingleton();
	auto* cam = RE::Main::WorldRootCamera();
	auto* pc = RE::PlayerCamera::GetSingleton();
	if (!p || !cam || !pc || !Settings::WeaponTrails()) { trail.clear(); return; }
	auto* obj = p->GetEquippedObject(false);
	auto* wp = obj ? obj->As<RE::TESObjectWEAP>() : nullptr;
	auto* root = p->Get3D(pc->IsInFirstPerson());
	auto* wn = root ? root->GetObjectByName("WEAPON") : nullptr;
	const bool swinging = wp && p->IsAttacking() && !wp->IsBow() && !wp->IsCrossbow() && !wp->IsStaff();
	if (swinging && wn && wn->worldBound.radius > 1.0f) {
		const auto& R = wn->world.rotate;
		const RE::NiPoint3 dir{ R.entry[0][1], R.entry[1][1], R.entry[2][1] };   // (the model's +Y in the world: up the blade)
		const RE::NiPoint3 o = wn->world.translate;
		const float mid = (wn->worldBound.center - o).Dot(dir), r = wn->worldBound.radius;
		const float tip = std::max(10.0f, mid + r * 0.85f), base = std::max(3.0f, mid - r * 0.15f);
		if (trail.empty() || (trail.back().b - (o + dir * tip)).Length() > 0.5f) trail.push_back({ o + dir * base, o + dir * tip, now });
	} else if (!swinging && trail.size() > 0 && now - trail.back().t > 0.16) trail.clear();
	if (trail.size() < 2) return;
	ImU32 col = IM_COL32(255, 214, 170, 255);   // (no look: a warm white)
	switch (Classes::HandLookKey()) {
	case 0: col = IM_COL32(154, 59, 255, 255); break;                    // the scythe's shadowflame
	case 1: case 10: col = IM_COL32(165, 75, 255, 255); break;           // the wand's glintstone
	case 2: case 9: case 11: col = IM_COL32(255, 197, 74, 255); break;   // radiant gold, the Slayer
	case 3: case 12: col = IM_COL32(234, 241, 255, 255); break;
	case 4: case 7: case 13: case 16: col = IM_COL32(255, 122, 31, 255); break;
	case 5: case 6: case 14: case 15: col = IM_COL32(143, 216, 255, 255); break;
	case 8: case 17: col = IM_COL32(79, 139, 255, 255); break;
	default: break;
	}
	auto scr = [&](const RE::NiPoint3& a_w, ImVec2& a_out) {
		float x = 0, y = 0, z = 0;
		if (!cam->WorldPtToScreenPt3(a_w, x, y, z, 1e-5f) || z < 0) return false;
		a_out = { x * size.x, (1.0f - y) * size.y };
		return true;
	};
	auto with = [](ImU32 c, float a) { return (c & 0x00FFFFFF) | (static_cast<ImU32>(std::clamp(a, 0.0f, 1.0f) * 255.0f) << IM_COL32_A_SHIFT); };
	const ImVec2 uv = ImGui::GetFontTexUvWhitePixel();
	for (std::size_t i = 1; i < trail.size(); ++i) {
		ImVec2 a0, b0, a1, b1;
		if (!scr(trail[i - 1].a, a0) || !scr(trail[i - 1].b, b0) || !scr(trail[i].a, a1) || !scr(trail[i].b, b1)) continue;
		const float k0 = std::pow(1.0f - static_cast<float>((now - trail[i - 1].t) / 0.16), 1.5f), k1 = std::pow(1.0f - static_cast<float>((now - trail[i].t) / 0.16), 1.5f);
		dl->PrimReserve(6, 4);
		const auto v0 = static_cast<ImDrawIdx>(dl->_VtxCurrentIdx);
		dl->PrimWriteIdx(v0), dl->PrimWriteIdx(static_cast<ImDrawIdx>(v0 + 1)), dl->PrimWriteIdx(static_cast<ImDrawIdx>(v0 + 2));
		dl->PrimWriteIdx(v0), dl->PrimWriteIdx(static_cast<ImDrawIdx>(v0 + 2)), dl->PrimWriteIdx(static_cast<ImDrawIdx>(v0 + 3));
		dl->PrimWriteVtx(a0, uv, with(col, 0.0f)), dl->PrimWriteVtx(b0, uv, with(col, 0.55f * k0));
		dl->PrimWriteVtx(b1, uv, with(col, 0.55f * k1)), dl->PrimWriteVtx(a1, uv, with(col, 0.0f));
		dl->AddLine(b0, b1, with(IM_COL32(255, 255, 255, 255), 0.7f * k1), std::max(1.0f, size.y * 0.0018f));   // (the point's bright edge)
	}
}

// (Noah, Dec 6: "for the quest icons, like on the compass, instead of just an orange triangle or diamond, can you make it look like the
// Skyrim quest icon?") Skyrim's own quest mark: a downward arrowhead, its top notched, pale with a dark edge
void TQuestMark(ImDrawList* dl, ImVec2 c, float r, float a)
{
	const float px = c.x, my = c.y;
	const ImVec2 P[4] = { { px - r, my - 0.78f * r }, { px, my - 0.28f * r }, { px + r, my - 0.78f * r }, { px, my + r } };
	const ImVec2 Q[4] = { { P[0].x - 0.16f * r, P[0].y - 0.12f * r }, { P[1].x, P[1].y - 0.18f * r }, { P[2].x + 0.16f * r, P[2].y - 0.12f * r }, { P[3].x, P[3].y + 0.22f * r } };
	dl->AddTriangleFilled(Q[0], Q[1], Q[3], Fade(IM_COL32(0, 0, 0, 200), a));
	dl->AddTriangleFilled(Q[1], Q[2], Q[3], Fade(IM_COL32(0, 0, 0, 200), a));
	dl->AddTriangleFilled(P[0], P[1], P[3], Fade(IM_COL32(236, 230, 214, 255), a));
	dl->AddTriangleFilled(P[1], P[2], P[3], Fade(IM_COL32(236, 230, 214, 255), a));
}

// ---- the compass, top centre: the directions spaced along a hairline, the quest's mark in ember, the dead as red dots
void TallyCompass(ImDrawList* dl, const Hud::State& s, ImVec2 size)
{
	// (Noah, Nov 28: "The compass needs to be a bit larger and centered with the screen") a third larger and wider, laid out from the
	// screen's own middle, with a small ember notch under the line where you face
	if (!s.compassOn) return;
	const float u = TU(size) * 1.3f;
	const float cx = size.x * 0.5f, half = size.x * 0.21f, x0 = cx - half, x1 = cx + half, y = size.y * 0.024f;
	const float span = 1.5707963f;   // (a quarter turn each side of where you face)
	const float base = y + 1.2f * u;
	// the hairline (rgba(239,231,216,.5)), fading out at its ends
	dl->AddRectFilledMultiColor({ x0, base }, { cx, base + 0.06f * u }, IM_COL32(239, 231, 216, 0), IM_COL32(239, 231, 216, 128), IM_COL32(239, 231, 216, 128), IM_COL32(239, 231, 216, 0));
	dl->AddRectFilledMultiColor({ cx, base }, { x1, base + 0.06f * u }, IM_COL32(239, 231, 216, 128), IM_COL32(239, 231, 216, 0), IM_COL32(239, 231, 216, 0), IM_COL32(239, 231, 216, 128));
	{   // (where you face: the middle of the screen)
		const float ny = base + 0.12f * u, nr = 0.24f * u;
		dl->AddTriangleFilled({ cx - nr, ny + nr * 1.2f }, { cx + nr, ny + nr * 1.2f }, { cx, ny }, Fade(kTAcc, 0.9f));
	}
	// (the way you face, read off the camera as this frame is drawn)
	float hd = s.heading;
	if (auto* cam = RE::PlayerCamera::GetSingleton(); cam && cam->cameraRoot) {
		const auto& m = cam->cameraRoot->world.rotate;
		const float h = std::atan2(m.entry[0][1], m.entry[1][1]);
		if (std::isfinite(h)) hd = h;
	}
	auto place = [&](float a_ang, float& a_x, float& a_edge) {
		float d = std::remainder(a_ang - hd, 6.2831853f);
		a_edge = std::clamp(1.0f - (std::abs(d) - span * 0.8f) / (span * 0.2f), 0.0f, 1.0f);
		if (std::abs(d) > span) return false;
		a_x = cx + d / span * half;
		return true;
	};
	static const char* kDir[8] = { "N", "NE", "E", "SE", "S", "SW", "W", "NW" };
	for (int i = 0; i < 8; ++i) {
		float px, edge;
		if (i % 2) continue;   // (Noah, Nov 29: "remove the NW SW NE SE from the compass so it should only be N, S, E, W")
		if (!place(i * 0.7853982f, px, edge)) continue;
		const bool card = i % 2 == 0;
		const float fs = (card ? 0.78f : 0.58f) * u;
		TTextC(dl, HF(), fs, px, y + (card ? 0.0f : 0.15f * u), Fade(card ? IM_COL32(239, 231, 216, 255) : IM_COL32(239, 231, 216, 170), edge), kDir[i], 0.25f);
	}
	// (the marks: the quest in ember, altars and cities, the dead and bosses as red dots)
	// (Noah, Nov 28: smooth, and "should display the actual Skyrim map icons"; the Echo Altars the shrine, the Tablet a tablet) each
	// mark's bearing worked out as it is drawn, from where it stands and where you stand this frame; the places in the map's own icons
	const float dtc = std::clamp(ImGui::GetIO().DeltaTime, 0.0f, 0.1f);
	auto angOf = [&](const Hud::State::CompassMark& m) { return m.world ? std::atan2(m.wx - s.meX, m.wy - s.meY) : m.ang; };
	auto icon = [&](int a_icon, float px, float my, float r, float edge, ImU32 tint) {
		if (!g_mapIcons || a_icon <= 0 || a_icon >= 64) return false;
		const ImVec2 uv0{ (a_icon % 8) / 8.0f, (a_icon / 8) / 8.0f }, uv1{ uv0.x + 0.125f, uv0.y + 0.125f };
		const auto tex = ImTextureID(reinterpret_cast<std::uintptr_t>(g_mapIcons));
		dl->AddImage(tex, { px - r + 0.06f * u, my - r + 0.06f * u }, { px + r + 0.06f * u, my + r + 0.06f * u }, uv0, uv1, IM_COL32(0, 0, 0, static_cast<int>(170 * edge)));
		dl->AddImage(tex, { px - r, my - r }, { px + r, my + r }, uv0, uv1, Fade(tint, edge));
		return true;
	};
	auto questMark = [&](float px, float my, float r, float edge) { TQuestMark(dl, { px, my }, r, edge); };
	for (const auto& m : s.compass) {
		float px, edge;
		if (!place(angOf(m), px, edge)) continue;
		const float my = y + 0.42f * u;
		if (m.kind == 7) {
			dl->AddCircleFilled({ px, my }, 0.22f * u, Fade(IM_COL32(90, 167, 255, 255), edge), 12);
		} else if (m.kind == 2) {   // the Echo Altar (the shrine) and the Tablet (the slab), lit gold
			if (!icon(m.icon, px, my, 0.5f * u, edge, kTGold)) {
				const float r = 0.32f * u;
				dl->AddQuadFilled({ px, my - r }, { px + r, my }, { px, my + r }, { px - r, my }, Fade(kTGold, edge));
			}
		} else if (m.kind == 1) {
			questMark(px, my, 0.36f * u, edge);
		} else if (m.kind >= 3 && m.kind <= 6) {
			if (!icon(m.icon, px, my, (m.kind == 3 ? 0.46f : 0.4f) * u, edge * (m.known ? 1.0f : 0.55f), m.kind == 3 ? IM_COL32(255, 236, 196, 255) : IM_COL32(236, 232, 224, 230))) {
				dl->AddCircle({ px, my }, 0.22f * u, Fade(IM_COL32(239, 231, 216, 200), edge), 12, 0.08f * u);
			}
		}
	}
	// the dead: each eased toward where it is now (no step from one reading to the next)
	static std::unordered_map<std::uint32_t, float> shown;
	std::unordered_map<std::uint32_t, float> next;
	for (const auto& m : s.compassDead) {
		const float want = std::remainder(angOf(m) - hd, 6.2831853f);
		float rel = want;
		if (auto it = shown.find(m.id); it != shown.end()) rel = it->second + std::remainder(want - it->second, 6.2831853f) * (1.0f - std::exp(-dtc * 18.0f));
		next[m.id] = rel;
		float px, edge;
		if (!place(rel + hd, px, edge)) continue;
		dl->AddCircleFilled({ px, y + 0.42f * u }, (m.kind == 9 ? 0.32f : 0.2f) * u, Fade(kTRed, edge), 12);
	}
	shown.swap(next);
	if (s.objOn) {
		float px, edge;
		if (place(s.objAng, px, edge)) {
			questMark(px, y + 0.42f * u, 0.4f * u, edge);
		}
	}
}

// ---- Cursed Essence, bottom right: the small label, the number large in gold; what a kill gave rising over it
[[maybe_unused]] void TallyEssence(ImDrawList* dl, const Hud::State& s, ImVec2 size, float a_shown, bool a_rising)
{
	const float u = TU(size);
	const float rx = size.x * (1.0f - 0.026f), by = size.y * (1.0f - 0.032f);
	const std::string num = Num(static_cast<int>(std::lround(a_shown)));
	const float nh = 2.5f * u;
	const float lw = std::max(TMeasure(HFB(), nh, num).x, TMeasure(HF(), 0.55f * u, "CURSED ESSENCE", 0.4f).x);
	TShade(dl, { rx - lw - 0.5f * u, by - nh - 1.2f * u }, { rx + 0.3f * u, by }, 2.5f * u, 0.35f);
	TTextR(dl, HFB(), nh, rx, by - nh, a_rising ? IM_COL32(255, 228, 160, 255) : kTGold, num, 0.0f, IM_COL32(241, 170, 70, 255), 0.35f * u);
	TTextR(dl, HF(), 0.55f * u, rx, by - nh - 0.75f * u, kTLab, "CURSED ESSENCE", 0.4f);
	if (s.gainTime > 0 && s.lastGain != 0) {
		const std::string g = (s.lastGain > 0 ? "+" : "") + Num(s.lastGain);
		const float rise = (1.0f - std::clamp(s.gainTime, 0.0f, 1.0f)) * 1.2f * u;
		TTextR(dl, HFB(), 1.0f * u, rx, by - nh - 2.1f * u - rise, Fade(s.lastGain < 0 ? IM_COL32(230, 80, 60, 255) : IM_COL32(255, 217, 138, 255), std::min(1.0f, s.gainTime * 1.5f)), g, 0.0f, IM_COL32(241, 170, 70, 255), 0.25f * u);
	}
	if (s.styleTime > 0 && !s.styleTag.empty()) {   // (style: its tag over the essence)
		const float a = std::min(1.0f, s.styleTime / 0.4f);
		TTextR(dl, HF(), 0.8f * u, rx, by - nh - 3.3f * u, Fade(kTAcc, a), Upper(s.styleTag), 0.12f, IM_COL32(232, 90, 40, 255), 0.25f * u);
	}
}
// what each kill gave, rising where it fell (BO3's points): gold, fading as it climbs
[[maybe_unused]] void TallyKillPops(ImDrawList* dl, const Hud::State& s, ImVec2 size)
{
	const float u = TU(size);
	for (const auto& m : s.motes) {
		const float age = m[2];
		if (age > 1.3f) continue;
		// (Noah, Nov 29: "make them pop up above the head of the night enemy killed in the same blue theme for the cursed essence")
		// over the head of the one killed: a pop in (a little large, settling), a slow rise, a fade; the soul icon beside it as the HUD's
		// (Noah, Dec 12, 22:09: "Make it the cursed essence logo but smaller and the +(cursed essence amount earned)") the emblem is his
		// Dec 11 video now - an 11x10 sheet, 109 frames - and the pop still read it as the old 8x6 one (a wrong slice of the sheet): the
		// whole emblem, smaller than the HUD's, before the +amount
		const float a = std::clamp(1.0f - (age - 0.95f) / 0.35f, 0.0f, 1.0f) * std::clamp(age / 0.08f, 0.0f, 1.0f);
		const float pop = 1.0f + 0.35f * std::max(0.0f, 1.0f - age / 0.18f);
		const ImVec2 p{ m[0] * size.x, m[1] * size.y - age * 1.4f * u };
		const std::string t = "+" + std::to_string(static_cast<int>(m[3]));
		const float fs = 1.05f * u * pop, tw = TMeasure(HFB(), fs, t).x;
		const float r = g_essence ? 0.55f * u * pop : 0.0f, gap = g_essence ? 0.12f * u : 0.0f;   // (about the number's height)
		const float x0 = p.x - (2 * r + gap + tw) * 0.5f;   // (the emblem and its +amount centred together over the head)
		if (auto* tex = g_essence) {
			const ImVec2 ic{ x0 + r, p.y + fs * 0.52f };
			const int fr = static_cast<int>(ImGui::GetTime() * 24.0) % 109;
			const float uu = (fr % 11) / 11.0f, vv = (fr / 11) / 10.0f;
			dl->AddImage(ImTextureID(reinterpret_cast<std::uintptr_t>(tex)), { ic.x - r, ic.y - r }, { ic.x + r, ic.y + r }, { uu, vv }, { uu + 1.0f / 11.0f, vv + 1.0f / 10.0f }, Fade(IM_COL32(255, 255, 255, 255), a));
		}
		TTextC(dl, HFB(), fs, x0 + 2 * r + gap + tw * 0.5f, p.y, Fade(IM_COL32(200, 225, 255, 255), a), t, 0.0f, IM_COL32(90, 150, 255, 255), 0.25f * u);
	}
}

// ---- the brews you've drunk, bottom left: a row of glowing medallions, each its own icon (BO3's perk-a-colas)
void TallyBrews(ImDrawList* dl, const Hud::State& s, ImVec2 size, ID3D11ShaderResourceView* const* a_icons, std::size_t a_n)
{
	const float u = TU(size);
	const float d = 1.9f * u, gap = 0.45f * u;
	float x = size.x * 0.024f;
	const float cy = size.y * (1.0f - 0.034f) - d * 0.5f;
	// (Noah, Nov 29: "make sure the old brew empty and filled slots are where they are supposed to be on the bottom left of the screen.
	// make the perk limit 5") every slot shown: the ones you've drunk filled with their brew, the rest empty sockets after them
	int drawn = 0;
	const auto socket = [&](ImVec2 c, bool a_open) {
		// (Noah, Dec 24: the perk row in the altar's stone look) a dark socket cut in stone, a silver rim
		dl->AddCircleFilled(c, d * 0.5f, IM_COL32(9, 11, 12, a_open ? 170 : 90), 40);
		dl->AddCircle(c, d * 0.5f, IM_COL32(150, 158, 168, a_open ? 150 : 60), 40, 0.07f * u);
	};
	for (std::size_t q = 0; q < a_n && q < s.perkStacks.size(); ++q) {
		if (s.perkStacks[q] <= 0) continue;
		++drawn;
		const ImVec2 c{ x + d * 0.5f, cy };
		const std::uint32_t pc = q < gen::kPerkColor.size() ? gen::kPerkColor[q] : 0xC8B48CFF;   // (0xRRGGBBAA)
		const ImU32 glow = IM_COL32((pc >> 24) & 0xFF, (pc >> 16) & 0xFF, (pc >> 8) & 0xFF, 255);
		for (int g = 3; g >= 1; --g) dl->AddCircleFilled(c, d * 0.5f + g * 0.16f * u, Fade(glow, 0.09f), 32);
		dl->AddCircleFilled(c, d * 0.5f, IM_COL32(9, 11, 12, 200), 40);
		dl->AddCircle(c, d * 0.5f, IM_COL32(190, 197, 206, 210), 40, 0.07f * u);
		if (auto* icon = a_icons[q]) {
			const float r = d * 0.44f;   // (the rune's own stone, whole)
			dl->AddImage(ImTextureID(reinterpret_cast<std::uintptr_t>(icon)), { c.x - r, c.y - r }, { c.x + r, c.y + r });
		} else {
			dl->AddCircleFilled(c, d * 0.5f, glow, 32);
		}
		if (s.perkStacks[q] > 1) TTextR(dl, HFB(), 0.62f * u, c.x + d * 0.55f, c.y + d * 0.1f, kTInk, std::to_string(s.perkStacks[q]));
		x += d + gap;
	}
	for (int i = drawn; i < gen::kMaxPerks; ++i) {   // (the empty ones: open slots brighter than ones not open yet)
		socket({ x + d * 0.5f, cy }, i < s.perkSlots);
		x += d + gap;
	}
}

// ---- the boss: its name over its long bar, top centre under the compass
void TallyBoss(ImDrawList* dl, const Hud::State& s, ImVec2 size, float a_ghost)
{
	if (s.bossName.empty()) return;
	const float u = TU(size);
	const float x0 = size.x * 0.30f, x1 = size.x * 0.70f, y = size.y * 0.065f;
	TTextC(dl, HF(), 0.8f * u, size.x * 0.5f, y, s.bossEnraged ? IM_COL32(255, 140, 90, 255) : kTInk, Upper(s.bossName), 0.22f, s.bossEnraged ? IM_COL32(232, 90, 40, 255) : 0, 0.3f * u);
	const float by = y + 0.8f * u + 0.35f * u, h = 0.35f * u, w = x1 - x0;
	dl->AddRectFilled({ x0, by }, { x1, by + h }, IM_COL32(0, 0, 0, 140));
	dl->AddRect({ x0 - 0.06f * u, by - 0.06f * u }, { x1 + 0.06f * u, by + h + 0.06f * u }, IM_COL32(232, 112, 63, 153), 0.0f, 0, 0.06f * u);
	if (a_ghost > s.bossHp) dl->AddRectFilled({ x0 + w * s.bossHp, by }, { x0 + w * a_ghost, by + h }, IM_COL32(245, 226, 184, 120));
	dl->AddRectFilledMultiColor({ x0, by }, { x0 + w * std::clamp(s.bossHp, 0.0f, 1.0f), by + h }, IM_COL32(214, 72, 46, 255), IM_COL32(232, 112, 63, 255), IM_COL32(160, 30, 20, 255), IM_COL32(140, 24, 18, 255));
}

// ---- the hold at the Tablet and the altar: a gold ring filling, and what holding does - the key in a gold-edged cap, the price
void TallyHold(ImDrawList* dl, const Hud::State& s, ImVec2 size, bool a_pad)
{
	if (s.holdFrac < 0.0f || s.holdText.empty()) return;
	const float u = TU(size);
	const ImVec2 c{ size.x * 0.5f, size.y * 0.58f + 1.7f * u };
	TRing(dl, c, 1.45f * u, 0.3f * u, s.holdFrac, kTGold, IM_COL32(255, 255, 255, 36));
	// (the line: "Hold to roll the tablet  1,500" - the price's own figure in gold if the text carries one after a dash)
	std::string text = s.holdText, cost;
	if (const auto dash = text.rfind(" - "); dash != std::string::npos) cost = text.substr(dash + 3), text = text.substr(0, dash);
	const float fs = 0.9f * u, cap = 1.4f * u;
	const float tw = TMeasure(HF(), fs, text, 0.06f).x + (cost.empty() ? 0.0f : 0.6f * u + TMeasure(HF(), fs, cost).x);
	const float x0 = size.x * 0.5f - (cap + 0.5f * u + tw) * 0.5f, y = size.y * 0.64f;
	if (a_pad) {
		PadGlyph(dl, { x0 + cap * 0.5f, y + cap * 0.5f }, cap * 0.5f, "A");
	} else {
		dl->AddRect({ x0, y }, { x0 + cap, y + cap }, kTGold, 0.2f * u, 0, 0.08f * u);
		TTextC(dl, HFB(), 0.8f * u, x0 + cap * 0.5f, y + 0.28f * u, kTInk, "E");
	}
	TText(dl, HF(), fs, { x0 + cap + 0.5f * u, y + 0.2f * u }, kTInk, text, 0.06f);
	if (!cost.empty()) TText(dl, HF(), fs, { x0 + cap + 0.5f * u + TMeasure(HF(), fs, text, 0.06f).x + 0.6f * u, y + 0.2f * u }, kTGold, cost);
}

// ---- before the night: THE NIGHT BEGINS IN, the seconds large in ember
void TallyCountdown(ImDrawList* dl, const Hud::State& s, ImVec2 size)
{
	if (s.countdown <= 0.05f) return;
	const float u = TU(size);
	const int n = static_cast<int>(std::ceil(s.countdown));
	const float f = s.countdown - std::floor(s.countdown);   // (1 just ticked .. 0)
	const float pop = 1.0f + 0.12f * f * f;
	const float a = std::clamp((gen::kRounds.breakSeconds - s.countdown) / 0.5f, 0.0f, 1.0f);   // (it fades in)
	// (Noah, Dec 14: "Make the night countdown UI right under the compass instead of in front of my crosshair") its line just under the
	// compass, the seconds under it, smaller - never over the crosshair
	const float cy = size.y * 0.115f + 3.4f * u;
	TTextC(dl, HF(), 0.6f * u, size.x * 0.5f, cy - 3.4f * u, Fade(kTLab, a), "THE NIGHT BEGINS IN", 0.4f);
	// (Noah, Nov 28: "the night countdown for the numbers needs to be higher quality as well. The textures look blurry" - the clip: eight
	// faint copies of the digit spread 0.6 of a unit round it, a smear) the digit drawn once, sharp, at its size: a thin dark rim and a
	// soft ember light behind it (a round glow, not copies of the number)
	const float px = 3.2f * u * pop, y = cy - 2.6f * u - (pop - 1.0f) * 1.6f * u;
	const std::string d = std::to_string(n);
	const ImVec2 sz = TMeasure(HFB(), px, d, 0.0f);
	const ImVec2 c{ size.x * 0.5f, y + sz.y * 0.55f };
	for (int i = 0; i < 14; ++i) {   // (the light: wide and faint outside, warmer inside)
		const float t = static_cast<float>(i) / 13.0f;
		dl->AddCircleFilled(c, px * (0.95f - 0.6f * t), IM_COL32(232, 90, 40, static_cast<int>(10.0f * a * (0.4f + 0.6f * t))), 48);
	}
	const float x = size.x * 0.5f - sz.x * 0.5f, r = std::max(1.0f, px * 0.012f);
	for (const auto& o : { ImVec2{ -r, 0 }, ImVec2{ r, 0 }, ImVec2{ 0, -r }, ImVec2{ 0, r } }) dl->AddText(HFB(), px, { x + o.x, y + o.y }, IM_COL32(40, 10, 4, static_cast<int>(200 * a)), d.c_str());
	dl->AddText(HFB(), px, { x, y + std::max(2.0f, px * 0.04f) }, IM_COL32(0, 0, 0, static_cast<int>(170 * a)), d.c_str());
	dl->AddText(HFB(), px, { x, y }, Fade(kTAcc, a), d.c_str());
}

// ---- the Tablet weapon's uses (Noah, Nov 28: "the tablet weapons usage meter doesnt match the rest of the UI" - his pick: A, a thin bar,
// "lined up next to the health bar on the left side of the screen so to the left of the Magika bar") its name and uses over a thin
// bar in its rarity's colour - now centred over the health bar (Nov 29)
void TallyUses(ImDrawList* dl, const Hud::State& s, ImVec2 size)
{
	if (s.tabletWear < 0.0f) return;
	const float u = TU(size), k = size.y / 1080.0f;
	static constexpr ImU32 kRare[3] = { IM_COL32(61, 140, 255, 255), IM_COL32(168, 77, 255, 255), IM_COL32(255, 179, 41, 255) };
	const ImU32 col = kRare[std::clamp(s.tabletRarity, 0, 2)];
	// (Noah, Nov 29: "Since the perk slots are on the bottom left of the screen make this use bar centered above the healthbar") the
	// health bar is 360 wide in the middle of the bars' line (the plate in Hud.cpp): this one sits centred over it, as wide
	const float cx = size.x * 0.5f, w = 360.0f * k;
	const float by = size.y - 64.0f * k - 2.4f * u;
	const float x0 = cx - w * 0.5f, x1 = cx + w * 0.5f, bh = std::max(2.0f, 6.0f * k);
	const float f = std::clamp(s.tabletWear, 0.0f, 1.0f);
	const float blink = f < 0.1f ? 0.55f + 0.45f * std::sin(static_cast<float>(ImGui::GetTime()) * 9.0f) : 1.0f;
	const std::string name = s.tabletName.empty() ? std::string("TABLET WEAPON") : Upper(s.tabletName);
	TText(dl, HF(), 0.66f * u, { x0, by - 1.05f * u }, IM_COL32(245, 226, 184, 255), name, 0.18f);
	TTextR(dl, HFB(), 0.74f * u, x1, by - 1.12f * u, Fade(col, blink), Num(s.tabletUses), 0.04f);
	TBar(dl, { x0, by }, w, bh, f, Fade(col, blink), IM_COL32(255, 255, 255, 41), true);
	TTextR(dl, HF(), 0.5f * u, x1 - TMeasure(HFB(), 0.74f * u, Num(s.tabletUses), 0.04f).x - 0.3f * u, by - 0.98f * u, kTLab, "USES", 0.4f);
}

// ---- a card in the middle-top: a small ember line, the name large, a gold line (a Dragon Priest slain, the Tablet's win)
void TallyCard(ImDrawList* dl, ImVec2 size, const std::string& a_small, const std::string& a_big, const std::string& a_sub, float a_alpha, ImU32 a_smallCol = kTAcc)
{
	const float u = TU(size);
	const float cx = size.x * 0.5f, y = size.y * 0.16f;
	const float w = std::max({ TMeasure(HFB(), 2.2f * u, a_big).x, TMeasure(HF(), 0.62f * u, a_small, 0.4f).x, TMeasure(HF(), 0.8f * u, a_sub, 0.08f).x }) + 6.0f * u;
	// (a radial smoke behind it)
	for (int i = 6; i >= 1; --i) {
		const float t = i / 6.0f;
		dl->AddRectFilled({ cx - w * 0.5f * t, y - 0.6f * u * t }, { cx + w * 0.5f * t, y + 5.2f * u - 0.6f * u * (1 - t) + 0.6f * u * t }, IM_COL32(10, 6, 4, static_cast<int>(26 * a_alpha)), 3.0f * u * t);
	}
	TTextC(dl, HF(), 0.62f * u, cx, y + 0.4f * u, Fade(a_smallCol, a_alpha), a_small, 0.4f);
	TTextC(dl, HFB(), 2.2f * u, cx, y + 1.2f * u, Fade(kTInk, a_alpha), a_big, 0.0f, IM_COL32(232, 90, 40, 255), 0.4f * u * a_alpha);
	if (!a_sub.empty()) TTextC(dl, HF(), 0.8f * u, cx, y + 3.7f * u, Fade(kTGold, a_alpha), a_sub, 0.08f);
}

// ---- a message from the mod (the banner): spaced capitals in the middle-top, fading in and out
void TallyBanner(ImDrawList* dl, ImVec2 size, const std::string& a_text, float a_alpha)
{
	if (a_text.empty() || a_alpha <= 0.0f) return;
	const float u = TU(size);
	const float cx = size.x * 0.5f, y = size.y * 0.2f, fs = 1.0f * u;
	// (long lines broken in two at the dash)
	std::vector<std::string> rows{ a_text };
	if (TMeasure(HF(), fs, a_text, 0.08f).x > size.x * 0.6f) {
		if (const auto at = a_text.find("  -  "); at != std::string::npos) rows = { a_text.substr(0, at), a_text.substr(at + 5) };
	}
	float w = 0;
	for (const auto& r : rows) w = std::max(w, TMeasure(HF(), fs, Upper(r), 0.08f).x);
	TShade(dl, { cx - w * 0.5f - 0.6f * u, y - 0.3f * u }, { cx + w * 0.5f + 0.6f * u, y + rows.size() * 1.4f * u }, 3.0f * u, 0.45f * a_alpha);
	for (std::size_t i = 0; i < rows.size(); ++i) {
		TTextC(dl, HF(), i == 0 ? fs : fs * 0.82f, cx, y + i * 1.4f * u, Fade(i == 0 ? kTInk : kTTxt, a_alpha), Upper(rows[i]), 0.08f);
	}
}

// ---- falling: the world drains grey (drawn by the caller). (Noah, Nov 29: "change the text to just YOU DIED and Night X under it and
// remove the hold to rise replace it with X/A or Left click to Respawn that pops up when the load bar is finished ... Make it fade in
// smoothly and slowly grow") YOU DIED fades in slowly and keeps growing a little, the night under it, the bar fills, and only when it's
// full does the prompt come up; a press loads your most recent save
void TallyDeath(ImDrawList* dl, const Hud::State& s, ImVec2 size, float a_alpha)
{
	const float u = TU(size);
	const float cx = size.x * 0.5f, cy = size.y * 0.5f;
	const float g = 1.0f - (1.0f - std::clamp(s.deathT / 6.0f, 0.0f, 1.0f)) * (1.0f - std::clamp(s.deathT / 6.0f, 0.0f, 1.0f));
	const float big = 4.6f * u * (0.86f + 0.14f * g);
	TTextC(dl, HFB(), big, cx, cy - 1.2f * u - big, Fade(IM_COL32(210, 36, 28, 255), a_alpha), "YOU DIED", 0.16f, IM_COL32(120, 0, 0, 255), 0.9f * u * a_alpha);
	TTextC(dl, HF(), 1.0f * u, cx, cy - 0.6f * u, Fade(IM_COL32(239, 231, 216, 255), a_alpha), fmt::format("Night {}", std::max(1, s.deathNight)), 0.2f);
	const float bw = 16.0f * u, by = cy + 1.4f * u;
	TBar(dl, { cx - bw * 0.5f, by }, bw, 0.22f * u, s.deathRise, Fade(kTAcc, a_alpha), IM_COL32(255, 255, 255, static_cast<int>(38 * a_alpha)), true);
	static float popAt = -1.0f;   // (when the prompt came up)
	if (s.deathReady || s.deathLoading) {
		const float now = static_cast<float>(ImGui::GetTime());
		if (popAt < 0.0f) popAt = now;
		const float p = EaseOut(std::clamp((now - popAt) / 0.45f, 0.0f, 1.0f)) * a_alpha;
		const float py = by + 1.4f * u + (1.0f - p) * 0.4f * u;
		if (s.deathLoading) TTextC(dl, HF(), 0.7f * u, cx, py, Fade(kTLab, p), "RESPAWNING", 0.4f);
		else TTextC(dl, HF(), 0.75f * u, cx, py, Fade(kTInk, p), "Press Any Key To Continue", 0.1f);   // (Noah, Nov 29)
	} else popAt = -1.0f;
}

// ---- the Echo Altar's trial, over the altar in the world while its circle stands (Noah: "for the echo altar quests it should only
// show above the echo altar"): its name, what to do (the count or the clock), a thin ember bar
void TallyAltarQuest(ImDrawList* dl, const Hud::State& s, ImVec2 size)
{
	if (!s.ringOn || !s.ringLabelOn) return;
	const float u = TU(size);
	const ImVec2 c{ s.ringLabelX * size.x, s.ringLabelY * size.y };
	const bool warn = s.ringFlash > 0.01f || s.questWarn || (!s.ringHold && s.ringInside);
	std::string head = !s.questTitle.empty() ? s.questTitle : s.ringHead;
	if (head.empty()) head = s.ringHold ? (s.ringInside ? "STAND IN THE CIRCLE" : "HOLD THE CIRCLE") : (s.ringInside ? "THE DEAD ARE IN THE CIRCLE" : "KEEP THE DEAD OUT");
	std::string line = !s.ringSub.empty() ? s.ringSub : !s.questGoal.empty() ? s.questGoal : std::to_string(std::max(0, s.ringSeconds)) + "s";
	if (s.questTimer >= 0) {
		const int t = std::max(0, static_cast<int>(std::ceil(s.questTimer)));
		line += fmt::format("   {}:{:02d}", t / 60, t % 60);
	}
	const float w = std::max({ TMeasure(HF(), 0.8f * u, Upper(head), 0.22f).x, TMeasure(Inter(), 0.66f * u, line).x, 12.0f * u }) + 2.8f * u;
	TShade(dl, { c.x - w * 0.5f, c.y - 1.6f * u }, { c.x + w * 0.5f, c.y + 1.4f * u }, 2.5f * u, 0.55f);
	TTextC(dl, HF(), 0.8f * u, c.x, c.y - 1.25f * u, warn ? IM_COL32(255, 120, 100, 255) : kTInk, Upper(head), 0.22f);
	TTextC(dl, Inter(), 0.66f * u, c.x, c.y - 0.1f * u, kTTxt, line);
	const float frac = s.questFrac > 0 ? s.questFrac : s.ringFrac;
	TBar(dl, { c.x - 6.0f * u, c.y + 0.85f * u }, 12.0f * u, 0.18f * u, frac, kTAcc, IM_COL32(255, 255, 255, 46), true);
	// (Dec 4, the play-test) the riddle carved on the altar, two lines at most, under the bar
	if (!s.questSub.empty()) {
		const float px = 0.6f * u, maxW = 22.0f * u;
		std::vector<std::string> rows(1);
		for (std::size_t p0 = 0, p1; p0 < s.questSub.size(); p0 = p1 + 1) {
			p1 = s.questSub.find(' ', p0);
			if (p1 == std::string::npos) p1 = s.questSub.size();
			if (p1 <= p0) continue;
			const std::string wd = s.questSub.substr(p0, p1 - p0);
			if (!rows.back().empty() && TMeasure(Inter(), px, rows.back() + " " + wd).x > maxW) {
				if (rows.size() == 3) { rows.back() += "..."; break; }
				rows.emplace_back();
			}
			rows.back() += (rows.back().empty() ? "" : " ") + wd;
		}
		float rw = 0;
		for (const auto& r : rows) rw = std::max(rw, TMeasure(Inter(), px, r).x);
		float ry = c.y + 1.45f * u;
		TShade(dl, { c.x - rw * 0.5f - 1.4f * u, ry - 0.3f * u }, { c.x + rw * 0.5f + 1.4f * u, ry + 0.85f * u * rows.size() + 0.3f * u }, 2.0f * u, 0.45f);
		for (const auto& r : rows) {
			TTextC(dl, Inter(), px, c.x, ry, IM_COL32(190, 205, 235, 235), r);
			ry += 0.85f * u;
		}
	}
}

// ---- the Echo Altar (Noah, Nov 27: the new altar menu - "the class painting, the tab icons along the top, every brew with its own
// icon"): a wide panel over a dimmed world, its tabs along the top (Q / E or the shoulder buttons step between them), the open tab's
// rows under them; the row in focus lit with an ember bar at its left (the altar is driven by Shops' focus rows, as before)
// one of the altar's carved glyphs (tools/altaricons.py: 8 x 2), tinted; a soft dark shadow under it
bool AltarIcon(ImDrawList* dl, int a_idx, ImVec2 c, float r, ImU32 col)
{
	if (!g_altarIcons || a_idx < 0 || a_idx > 15) return false;
	const ImVec2 uv0{ (a_idx % 8) / 8.0f, (a_idx / 8) / 2.0f }, uv1{ uv0.x + 0.125f, uv0.y + 0.5f };
	const auto tex = ImTextureID(reinterpret_cast<std::uintptr_t>(g_altarIcons));
	const float al = ((col >> IM_COL32_A_SHIFT) & 0xFF) / 255.0f, o = std::max(1.0f, r * 0.06f);
	dl->AddImage(tex, { c.x - r + o, c.y - r + o }, { c.x + r + o, c.y + r + o }, uv0, uv1, IM_COL32(0, 0, 0, static_cast<int>(150 * al)));
	dl->AddImage(tex, { c.x - r, c.y - r }, { c.x + r, c.y + r }, uv0, uv1, col);
	return true;
}
// (Noah, Dec 6 pick: "painted, like the menu art") one of the painted icons (tools/paintedicons.py: 0 kit, 1 Armory, 2 weapon, 3 spell,
// 4 conjuring, 5 armour, 6 flask, 7 the Dragon Glider), in its own colours - a_alpha fades it (locked rows)
bool PaintedIcon(ImDrawList* dl, int a_idx, ImVec2 c, float r, float a_alpha)
{
	if (!g_paintedIcons || a_idx < 0 || a_idx > 7) return false;
	const ImVec2 uv0{ a_idx / 8.0f, 0.0f }, uv1{ (a_idx + 1) / 8.0f, 1.0f };
	dl->AddImage(ImTextureID(reinterpret_cast<std::uintptr_t>(g_paintedIcons)), { c.x - r, c.y - r }, { c.x + r, c.y + r }, uv0, uv1, IM_COL32(255, 255, 255, static_cast<int>(255 * std::clamp(a_alpha, 0.0f, 1.0f))));
	return true;
}
// (Noah, Dec 14: "the item logos don't make sense for example the herbalist sickle logo ... has a flame emblem ... it should be a sickle
// emblem centered with the circle") each row's own emblem by what it is (tools/altaremblems.py's cells), -1 where none fits
int Emblem(const std::string& a_name)
{
	auto has = [&](const char* w) { return a_name.find(w) != std::string::npos; };
	if (has("Sickle")) return 0;
	if (has("Scythe")) return 1;
	if (has("Draugr") || has("Ghost Warrior") || has("Wrathman") || has("Dragon Priest") || has("Bonelord")) { if (!has("Greatblade")) return 7; }   // (Dec 24: his six undead)
	if (has("Creeping Dark") || has("Black Wings") || has("Raven Storm") || has("Nightfall") || has("Maw") || has("Shadow Twin")) return 13;   // (the Doomcaller's shouts)
	if (has("Word-Wall") || has("Greatblade") || has("Dragon Slayer") || has("Greatsword") || has("Bane")) return 2;
	if (has("Wand")) return 3;
	if (has("Javelin")) return 4;
	if (has("Rapier") || has("Sword") || has("Blade")) return 5;
	if (has("Set") || has("Armor") || has("Armour") || has("Robe")) return 6;
	if (has("Conjure") || has("Summon") || has("Beasts") || has("The Dead") || has("Daedra") || has("Dwemer") || has("Atronach") || has("Ash") || has("Bonelord") || has("Wolves")) return 7;
	if (has("Void Rift")) return 13;
	if (has("Nightshade") || has("Frenzy")) return 14;   // (Dec 18: the blade poisons on the nearest emblems until theirs come)
	if (has("Weakness")) return 15;
	if (has("Bleed")) return 16;
	if (has("Paralysis")) return 9;
	if (has("Deathbell")) return 15;
	if (has("Vampire") || has("Blood") || has("Drain")) return 16;
	if (has("Fire") || has("Flame") || has("Burning")) return 8;
	if (has("Frost") || has("Ice")) return 9;
	if (has("Lightning") || has("Shock") || has("Void Salts") || has("Storm")) return 10;
	if (has("Arcane")) return 11;
	if (has("Sun")) return 12;
	if (has("Void")) return 13;
	if (has("Wind") || has("Gale")) return 17;
	if (has("Dragon")) return 18;
	if (has("Flask") || has("Brew")) return 19;
	return -1;
}
bool EmblemIcon(ImDrawList* dl, int a_idx, ImVec2 c, float r, ImU32 col)
{
	if (!g_itemEmblems || a_idx < 0 || a_idx > 31) return false;   // (Dec 14, 02:29: the sheet painted in colour, 8 x 4 - its tab cells 20-25)
	const ImVec2 uv0{ (a_idx % 8) / 8.0f, (a_idx / 8) / 4.0f }, uv1{ uv0.x + 0.125f, uv0.y + 0.25f };
	const auto tex = ImTextureID(reinterpret_cast<std::uintptr_t>(g_itemEmblems));
	const float al = ((col >> IM_COL32_A_SHIFT) & 0xFF) / 255.0f, o = std::max(1.0f, r * 0.07f);
	dl->AddImage(tex, { c.x - r + o, c.y - r + o }, { c.x + r + o, c.y + r + o }, uv0, uv1, IM_COL32(0, 0, 0, static_cast<int>(170 * al)));
	dl->AddImage(tex, { c.x - r, c.y - r }, { c.x + r, c.y + r }, uv0, uv1, col);
	return true;
}
// the altar glyph KitIcon names, as its painted icon (100: the Dragon Glider)
int PaintedFor(int a_altar) { return a_altar == 100 ? 7 : a_altar == 7 ? 2 : a_altar == 8 ? 3 : a_altar == 9 ? 4 : a_altar == 10 ? 5 : a_altar == 11 ? 6 : a_altar == 0 ? 0 : a_altar == 1 ? 1 : -1; }
// a kit or Armory item's glyph by what it is (its name says)
int KitIcon(const std::string& a_name)
{
	auto has = [&](const char* w) { return a_name.find(w) != std::string::npos; };
	if (has("Set") || has("Armor") || has("Armour")) return 10;
	if (has("Flask") || has("Brew")) return 11;
	if (has("Conjure") || has("Call of") || has("Summon") || has("Bound") || has("Wyrm")) return 9;
	if (has("Staff") || has("Sword") || has("Blade") || has("Scythe") || has("Rapier") || has("Wand") || has("Bow") || has("Mace") || has("Axe") || has("Dagger") || has("Hammer") || has("Spear") || has("Pike") || has("Quarterstaff") || has("Edge") || has("Fang")) return 7;
	return 8;
}
void TallyTabIcon(ImDrawList* dl, int a_sec, ImVec2 c, float r, ImU32 col)
{
	{   // (Noah, Dec 14, 02:29: "The tab icons should also have color") each tab its painted emblem in its own colours, dimmed when not chosen
		const int em = a_sec == 210 ? 20 : a_sec == 211 ? 21 : a_sec == 212 ? 19 : a_sec == 213 ? 22 : a_sec == 214 ? 23 : a_sec == 217 ? 24 : 25;
		const float al = ((col >> IM_COL32_A_SHIFT) & 0xFF) / 255.0f;
		if (EmblemIcon(dl, em, c, r * 1.25f, IM_COL32(255, 255, 255, static_cast<int>(255 * al)))) return;
	}
	{   // (Noah, Nov 28: "the icons ... need to be enhanced and polished") the carved glyphs, where they are installed
		const int idx = a_sec == 210 ? 0 : a_sec == 211 ? 1 : a_sec == 212 ? 2 : a_sec == 213 ? 3 : a_sec == 214 ? 4 : a_sec == 217 ? 5 : 6;
		// (Noah, Dec 14: "The tabs icons also don't match the your kit and armory tabs have color and the rest don't") every tab its carved
		// glyph, in the same tint - the painted Kit and Armory icons no longer on the tabs
		if (AltarIcon(dl, idx, c, r * 1.25f, col)) return;
	}
	const float w = std::max(1.0f, r * 0.16f);
	switch (a_sec) {
	case 210: {   // Your Kit: a shield
		const ImVec2 p[6] = { { c.x, c.y - r }, { c.x + r * 0.75f, c.y - r * 0.6f }, { c.x + r * 0.7f, c.y }, { c.x, c.y + r }, { c.x - r * 0.7f, c.y }, { c.x - r * 0.75f, c.y - r * 0.6f } };
		dl->AddPolyline(p, 6, col, ImDrawFlags_Closed, w);
		dl->AddLine({ c.x, c.y - r * 0.55f }, { c.x, c.y + r * 0.55f }, col, w);
		dl->AddLine({ c.x - r * 0.4f, c.y - r * 0.15f }, { c.x + r * 0.4f, c.y - r * 0.15f }, col, w);
		break;
	}
	case 211:   // the Armory: crossed blades
		dl->AddLine({ c.x - r, c.y + r }, { c.x + r * 0.9f, c.y - r * 0.9f }, col, w);
		dl->AddLine({ c.x + r, c.y + r }, { c.x - r * 0.9f, c.y - r * 0.9f }, col, w);
		dl->AddLine({ c.x - r * 0.55f, c.y + r * 0.15f }, { c.x - r * 0.15f, c.y + r * 0.55f }, col, w);
		dl->AddLine({ c.x + r * 0.55f, c.y + r * 0.15f }, { c.x + r * 0.15f, c.y + r * 0.55f }, col, w);
		break;
	case 212: {   // Brews: a flask
		const ImVec2 p[6] = { { c.x - r * 0.25f, c.y - r }, { c.x - r * 0.25f, c.y - r * 0.3f }, { c.x - r * 0.8f, c.y + r * 0.75f }, { c.x + r * 0.8f, c.y + r * 0.75f }, { c.x + r * 0.25f, c.y - r * 0.3f }, { c.x + r * 0.25f, c.y - r } };
		dl->AddPolyline(p, 6, col, 0, w);
		dl->AddLine({ c.x - r * 0.55f, c.y + r * 0.3f }, { c.x + r * 0.55f, c.y + r * 0.3f }, col, w);
		dl->AddLine({ c.x - r * 0.45f, c.y - r }, { c.x + r * 0.45f, c.y - r }, col, w);
		break;
	}
	case 213:   // Thu'um: the voice's waves
		for (int q = 0; q < 3; ++q) {
			const float yy = c.y - r * 0.6f + q * r * 0.6f;
			ImVec2 p[9];
			for (int i = 0; i < 9; ++i) p[i] = { c.x - r + i * r * 0.25f, yy + std::sin(i * 0.8f + q) * r * 0.22f };
			dl->AddPolyline(p, 9, col, 0, w);
		}
		break;
	case 214:   // Trials: a dial
		dl->AddCircle(c, r * 0.85f, col, 24, w);
		dl->AddLine(c, { c.x, c.y - r * 0.5f }, col, w);
		dl->AddLine(c, { c.x + r * 0.35f, c.y + r * 0.3f }, col, w);
		break;
	case 217: {   // Talk: a word-box
		const ImVec2 p[5] = { { c.x - r, c.y - r * 0.75f }, { c.x + r, c.y - r * 0.75f }, { c.x + r, c.y + r * 0.35f }, { c.x - r * 0.25f, c.y + r * 0.35f }, { c.x - r * 0.75f, c.y + r * 0.85f } };
		dl->AddPolyline(p, 5, col, 0, w);
		dl->AddLine({ c.x - r * 0.75f, c.y + r * 0.85f }, { c.x - r * 0.75f, c.y - r * 0.75f }, col, w);
		dl->AddLine({ c.x - r * 0.45f, c.y - r * 0.3f }, { c.x + r * 0.45f, c.y - r * 0.3f }, col, w);
		break;
	}
	default:   // Whispers: a spiral of three
		for (int q = 0; q < 3; ++q) dl->AddCircleFilled({ c.x + std::cos(q * 2.094f) * r * 0.55f, c.y + std::sin(q * 2.094f) * r * 0.55f }, r * 0.2f, col, 10);
		dl->AddCircle(c, r * 0.95f, Fade(col, 0.5f), 24, w * 0.7f);
		break;
	}
}
const char* TallyTabName(int a_sec)
{
	switch (a_sec) {
	case 210: return "YOUR KIT";
	case 211: return "ARMORY";
	case 212: return "BREWS";
	case 213: return "THU'UM";
	case 214: return "TRIALS";
	case 217: return "TALK";
	default: return "WHISPERS";
	}
}
// the class paintings (Lore-Based Loading Screens, from the player's own install, never shipped)
ID3D11ShaderResourceView* ClassPainting(int a_cls)
{
	// (Dec 20: his class pictures, the class picker's own - Lore-Based Loading Screens no longer needed)
	static constexpr const wchar_t* kPic[4] = { L"Data\\Interface\\CurseOfAlduin\\class_necromancer.jpg", L"Data\\Interface\\CurseOfAlduin\\class_battlemage.jpg",
		L"Data\\Interface\\CurseOfAlduin\\class_alchemist.jpg", L"Data\\Interface\\CurseOfAlduin\\class_doomcaller.jpg" };
	static ID3D11ShaderResourceView* pic[4]{};
	static bool tried[4]{};
	if (a_cls < 0 || a_cls > 3) return nullptr;
	if (!tried[a_cls] && g_device) {
		tried[a_cls] = true;
		if (FAILED(DirectX::CreateWICTextureFromFile(g_device, g_context, kPic[a_cls], nullptr, &pic[a_cls]))) pic[a_cls] = nullptr;
	}
	return pic[a_cls];
}
void TallyAltar(ImDrawList* dl, const Hud::State& s, ImVec2 size, float now)
{
	const float u = TU(size);
	const float dt = ImGui::GetIO().DeltaTime;
	static float openT = 0.0f, lastSeen = -10.0f;
	if (now - lastSeen > 0.5f) openT = 0.0f;
	lastSeen = now, openT += dt;
	const float fade = std::clamp(openT / 0.35f, 0.0f, 1.0f);
	// (Dec 4, the play-test: the HUD showed through the altar - the night's marks over its title, a second essence count and the brew
	// row under its own) the HUD drawn so far fades out as the altar comes up
	for (int i = 0; i < dl->VtxBuffer.Size; ++i) {
		auto& c = dl->VtxBuffer[i].col;
		const auto al = static_cast<ImU32>(static_cast<float>((c >> IM_COL32_A_SHIFT) & 0xFF) * (1.0f - fade));
		c = (c & ~IM_COL32_A_MASK) | (al << IM_COL32_A_SHIFT);
	}
	// the world dimmed behind it (radial: darker at the edges)
	dl->AddRectFilled({ 0, 0 }, size, IM_COL32(6, 5, 4, static_cast<int>(140 * fade)));
	const float e = size.y * 0.3f;
	const ImU32 edge = IM_COL32(6, 5, 4, static_cast<int>(70 * fade)), clr = IM_COL32(6, 5, 4, 0);
	dl->AddRectFilledMultiColor({ 0, 0 }, { size.x, e }, edge, edge, clr, clr);
	dl->AddRectFilledMultiColor({ 0, size.y - e }, size, clr, clr, edge, edge);
	const int cls = Classes::Get();
	// its tabs (as Shops orders them)
	std::vector<int> tabs;
	if (cls >= 0) {
		tabs.push_back(210);
		if (!s.armoryLines.empty()) tabs.push_back(211);
	}
	tabs.push_back(212);
	tabs.push_back(213);
	if (s.trialsOn) tabs.push_back(214);
	if (s.talkOn) tabs.push_back(217);
	if (!s.whispers.empty()) tabs.push_back(215);
	const int open = std::find(tabs.begin(), tabs.end(), s.altarOpen) != tabs.end() ? s.altarOpen : tabs.front();
	static int lastOpen = -1;
	static float tabT = 1.0f;
	if (open != lastOpen) lastOpen = open, tabT = 0.0f;
	tabT = std::min(1.0f, tabT + dt / 0.22f);
	const float bodyA = fade * (0.25f + 0.75f * tabT);
	const ImVec2 A{ size.x * 0.08f, size.y * 0.12f }, B{ size.x * 0.92f, size.y * 0.84f };
	// over the panel: THE ECHO ALTAR, your path, CURSE LIFTED
	{
		std::string head = "THE ECHO ALTAR";
		if (!s.trialCity.empty()) head += "  \xC2\xB7  " + Upper(s.trialCity);
		TText(dl, HF(), 1.0f * u, { A.x, A.y - 1.7f * u }, Fade(kTInk, fade), head, 0.26f);
		std::string right = cls >= 0 ? Upper(std::string(Classes::Name(cls))) + "'S ALTAR" : std::string("CHOOSE YOUR PATH");
		if (s.altarFreed) right = "CURSE LIFTED  \xC2\xB7  " + right;
		TTextR(dl, HF(), 0.7f * u, B.x, A.y - 1.4f * u, Fade(s.altarFreed ? kTGold : kTLab, fade), right, 0.3f);
	}
	// (Noah, Nov 28: "Towards the bottom of the Echo Alter UI, there's an extra black bar past the orange border" - its drop shadow, a
	// second box 2 units lower) no hard shadow: a soft one that fades out below the panel
	dl->AddRectFilledMultiColor({ A.x, B.y }, { B.x, B.y + 1.6f * u }, IM_COL32(0, 0, 0, static_cast<int>(60 * fade)), IM_COL32(0, 0, 0, static_cast<int>(60 * fade)), IM_COL32(0, 0, 0, 0), IM_COL32(0, 0, 0, 0));
	dl->AddRectFilled(A, B, IM_COL32(12, 7, 4, static_cast<int>(184 * fade)));
	dl->AddRect(A, B, IM_COL32(232, 112, 63, static_cast<int>(89 * fade)), 0.0f, 0, 0.08f * u);
	// the tabs
	const float tabH = 2.9f * u;
	{
		float x = A.x + 1.0f * u;
		// (the keys that step through them, at both ends)
		auto key = [&](float kx, const char* a_kb, const char* a_pad) {
			if (g_padLast) PadGlyph(dl, { kx + 0.7f * u, A.y + tabH * 0.5f }, 0.6f * u, a_pad, fade);
			else {
				dl->AddRect({ kx, A.y + tabH * 0.5f - 0.65f * u }, { kx + 1.3f * u, A.y + tabH * 0.5f + 0.65f * u }, Fade(kTGold, 0.8f * fade), 0.2f * u, 0, 0.07f * u);
				TTextC(dl, HFB(), 0.75f * u, kx + 0.65f * u, A.y + tabH * 0.5f - 0.45f * u, Fade(kTInk, fade), a_kb);
			}
		};
		key(x, "Q", "LB");
		x += 2.0f * u;
		for (int t : tabs) {
			const bool on = t == open;
			const std::string nm = TallyTabName(t);
			const float tw = 1.3f * u + 0.5f * u + TMeasure(HF(), 0.78f * u, nm, 0.2f).x + 2.4f * u;
			if (on) {
				dl->AddRectFilledMultiColor({ x, A.y }, { x + tw, A.y + tabH }, IM_COL32(255, 122, 60, 0), IM_COL32(255, 122, 60, 0), IM_COL32(255, 122, 60, static_cast<int>(52 * fade)), IM_COL32(255, 122, 60, static_cast<int>(52 * fade)));
				dl->AddRectFilled({ x, A.y + tabH - 0.22f * u }, { x + tw, A.y + tabH }, Fade(kTAcc, fade));
			}
			const ImVec2 ic{ x + 1.2f * u + 0.65f * u, A.y + tabH * 0.5f };
			if (on) dl->AddCircleFilled(ic, 1.0f * u, IM_COL32(255, 122, 60, static_cast<int>(40 * fade)), 20);
			TallyTabIcon(dl, t, ic, 0.62f * u, Fade(on ? kTAcc : kTTxt, fade * (on ? 1.0f : 0.7f)));
			TText(dl, HF(), 0.78f * u, { x + 1.2f * u + 1.3f * u + 0.5f * u, A.y + tabH * 0.5f - 0.5f * u }, Fade(on ? kTInk : kTTxt, fade), nm, 0.2f);
			x += tw + 0.2f * u;
		}
		key(B.x - 2.3f * u, "E", "RB");
		dl->AddRectFilled({ A.x, A.y + tabH }, { B.x, A.y + tabH + 0.08f * u }, IM_COL32(232, 112, 63, static_cast<int>(89 * fade)));
	}
	// the body
	const float L0 = A.x + 2.0f * u, R0 = B.x - 2.0f * u, top = A.y + tabH + 1.6f * u, foot = B.y - 1.4f * u;
	static float scroll = 0.0f, scrollGoal = 0.0f;
	if (tabT < 0.05f) scroll = scrollGoal = 0.0f;
	scroll += (scrollGoal - scroll) * std::min(1.0f, dt * 10.0f);
	dl->PushClipRect({ A.x, A.y + tabH + 0.1f * u }, { B.x, foot - 2.4f * u }, true);
	const float slide = (1.0f - EaseOut(tabT)) * 0.8f * u;
	float focusY0 = -1, focusY1 = -1;
	const auto rowBg = [&](int a_row, float x0, float y0, float x1, float y1, bool a_lock = false) {
		const bool on = s.altarFocus == a_row;
		if (on) {
			focusY0 = y0, focusY1 = y1;
			dl->AddRectFilledMultiColor({ x0, y0 }, { x1, y1 }, IM_COL32(255, 122, 60, static_cast<int>(77 * bodyA)), IM_COL32(0, 0, 0, static_cast<int>(51 * bodyA)), IM_COL32(0, 0, 0, static_cast<int>(51 * bodyA)), IM_COL32(255, 122, 60, static_cast<int>(77 * bodyA)));
			dl->AddRectFilled({ x0, y0 }, { x0 + 0.22f * u, y1 }, Fade(kTAcc, bodyA));
		} else {
			dl->AddRectFilled({ x0, y0 }, { x1, y1 }, IM_COL32(0, 0, 0, static_cast<int>((a_lock ? 40 : 71) * bodyA)));
		}
		return on;
	};
	const auto pips = [&](float x, float y, int n, int of, ImU32 col) {   // its tier as diamonds
		for (int q = 0; q < of; ++q) {
			const ImVec2 c{ x + q * 1.0f * u + 0.35f * u, y + 0.35f * u };
			const float r = 0.35f * u;
			if (q < n) dl->AddQuadFilled({ c.x, c.y - r }, { c.x + r, c.y }, { c.x, c.y + r }, { c.x - r, c.y }, Fade(col, bodyA));
			dl->AddQuad({ c.x, c.y - r }, { c.x + r, c.y }, { c.x, c.y + r }, { c.x - r, c.y }, Fade(kTGold, bodyA), 0.08f * u);
		}
	};
	auto rgb = [](std::uint32_t c) { return IM_COL32((c >> 16) & 255, (c >> 8) & 255, c & 255, 255); };
	float y = top - scroll + slide;
	auto price = [&](float rx, float py, int cost, bool can) {
		TTextR(dl, HF(), 0.9f * u, rx, py, Fade(can ? kTGold : IM_COL32(200, 90, 70, 255), bodyA), Num(cost));
	};
	auto line = [&](int a_row, float x0, float x1, ImU32 a_dot, const std::string& a_name, const std::string& a_sub, const std::string& a_right, ImU32 a_rightCol, int a_tier = -1, bool a_lock = false, int a_icon = -1) {
		const float h = (a_sub.empty() ? 2.2f : 3.2f) * u;
		rowBg(a_row, x0, y, x1, y + h, a_lock);
		// (Noah, Dec 14: "the circle is touching the words there needs to be a small gap there so it looks cleaner")
		const float tx = x0 + 1.0f * u + (a_dot ? 2.3f * u : 0.0f);
		if (a_dot) {
			const ImVec2 c{ x0 + 1.6f * u, y + h * 0.5f };
			// (the item's own glyph in its colour, in a soft ring of it; the old diamond where the glyphs are missing)
			dl->AddCircleFilled(c, 0.95f * u, Fade(a_dot, 0.16f * bodyA), 24);
			dl->AddCircle(c, 0.95f * u, Fade(a_dot, 0.45f * bodyA), 24, 0.06f * u);
			// its own emblem, centred in the circle, in a light tint of its colour
			const int em = a_icon == 100 ? 18 : Emblem(a_name);
			if (em >= 0 && EmblemIcon(dl, em, c, 0.66f * u, Fade(IM_COL32(255, 255, 255, 255), bodyA * (a_lock ? 0.5f : 1.0f)))) {
			} else if (PaintedFor(a_icon) >= 0 && PaintedIcon(dl, PaintedFor(a_icon), c, 0.92f * u, bodyA * (a_lock ? 0.5f : 1.0f))) {
			} else if (a_icon < 0 || a_icon == 100 || !AltarIcon(dl, a_icon, c, 0.72f * u, Fade(a_dot, bodyA * (a_lock ? 0.5f : 1.0f)))) {
				const float r = 0.45f * u;
				dl->AddQuadFilled({ c.x, c.y - r }, { c.x + r, c.y }, { c.x, c.y + r }, { c.x - r, c.y }, Fade(a_dot, bodyA));
			}
		}
		const float al = a_lock ? 0.45f : 1.0f;
		TText(dl, HF(), 1.0f * u, { tx, y + (a_sub.empty() ? 0.55f : 0.35f) * u }, Fade(kTInk, bodyA * al), a_name, 0.03f);
		if (a_tier >= 0) pips(tx + TMeasure(HF(), 1.0f * u, a_name, 0.03f).x + 0.8f * u, y + 0.55f * u, a_tier, 3, a_dot ? a_dot : kTAcc);
		// (Noah, Dec 14: "It's also hard to read the perk, trial, armory, and kit tabs descriptions") larger, brighter, a dark edge
		if (!a_sub.empty()) TText(dl, Inter(), 0.72f * u, { tx, y + 1.6f * u }, Fade(kTRead, bodyA * al), a_sub, 0.0f, IM_COL32(0, 0, 0, 190), 0.05f * u);
		if (!a_right.empty()) TTextR(dl, HF(), 0.9f * u, x1 - 1.0f * u, y + h * 0.5f - 0.6f * u, Fade(a_rightCol, bodyA * al), a_right);
		y += h + 0.5f * u;
	};
	if (open == 210 || cls < 0) {
		// Your Kit: the class's painting at the left, your class and kit at the right
		const float pw = 20.0f * u, px0 = L0, py0 = y, py1 = std::min(foot - 3.0f * u, py0 + 26.0f * u);
		if (cls >= 0) {
			if (auto* pic = ClassPainting(cls)) {
				// (cover: cropped to the panel's tall shape, its figure kept)
				static constexpr float kFocusX[4] = { 0.55f, 0.48f, 0.50f, 0.55f };   // (the class picker's own)
				const float ar = (pw / (py1 - py0)) / (16.0f / 9.0f);
				const float u0 = std::clamp(kFocusX[cls] - ar * 0.5f, 0.0f, 1.0f - ar);
				// (Noah, Nov 28: "the character class picture is stretched in the card under your kit" - the clip: a black band over a squashed
				// figure; the painting is only the middle 2048 x 1152 of its square texture, and the whole square was drawn) only the
				// painting's own rows, at its own shape
				constexpr float kV0 = 0.0f, kV1 = 1.0f;   // (Dec 20: our 16:9 pictures, whole)
				dl->AddImage(ImTextureID(reinterpret_cast<std::uintptr_t>(pic)), { px0, py0 }, { px0 + pw, py1 }, { u0, kV0 }, { u0 + ar, kV1 }, IM_COL32(255, 255, 255, static_cast<int>(255 * bodyA)));
			} else {
				dl->AddRectFilled({ px0, py0 }, { px0 + pw, py1 }, IM_COL32(30, 20, 14, static_cast<int>(220 * bodyA)));
			}
			const float sh = 8.0f * u;
			dl->AddRectFilledMultiColor({ px0, py1 - sh }, { px0 + pw, py1 }, IM_COL32(0, 0, 0, 0), IM_COL32(0, 0, 0, 0), IM_COL32(0, 0, 0, static_cast<int>(217 * bodyA)), IM_COL32(0, 0, 0, static_cast<int>(217 * bodyA)));
			dl->AddRect({ px0, py0 }, { px0 + pw, py1 }, IM_COL32(232, 112, 63, static_cast<int>(89 * bodyA)), 0.0f, 0, 0.08f * u);
			TText(dl, HFB(), 1.5f * u, { px0 + 1.2f * u, py1 - 3.4f * u }, Fade(kTInk, bodyA), Upper(std::string(Classes::Name(cls))), 0.2f);
			int tier = 0;
			for (const auto& l : s.kitLines) tier = std::max(tier, l.tier);
			TText(dl, Inter(), 0.7f * u, { px0 + 1.2f * u, py1 - 1.5f * u }, Fade(kTTxt, bodyA), fmt::format("Tier {}", tier <= 0 ? std::string("I") : tier == 1 ? std::string("I") : tier == 2 ? std::string("II") : std::string("III")));
		}
		const float lx0 = cls >= 0 ? px0 + pw + 2.0f * u : L0, lx1 = R0;
		line(30, lx0, lx1, 0, cls < 0 ? std::string("Choose your class") : "Class: " + std::string(Classes::Name(cls)), cls < 0 ? std::string("Necromancer, Battle-mage, Alchemist or Doomcaller - free, your first path") : std::string("Change class - your gear and spells stay with you"),
			cls >= 0 ? Num(Classes::SwitchCost()) : std::string("Choose"), cls >= 0 && s.points >= Classes::SwitchCost() ? kTGold : cls < 0 ? kTAcc : IM_COL32(200, 90, 70, 255));
		for (const auto& l : s.kitLines) {
			const bool all = l.tier < 0;
			const std::string right = !l.carried ? std::string(all ? (l.name == "Collect Starting Kit" ? "Collect" : "Claim all") : "Claim") : l.cost > 0 ? (l.cost > 0 ? Num(l.cost) : std::string()) : std::string();
			line(l.id, lx0, lx1, all ? 0 : rgb(l.color), l.name, l.info, right, !l.carried ? kTAcc : l.can ? kTGold : IM_COL32(200, 90, 70, 255), all ? -1 : std::clamp(l.tier, 0, 3), false, KitIcon(l.name));
		}
		if (cls >= 0) {   // the dragon glider (its bonds)
			static constexpr const char* kBond[4] = { "", "Wind-Rider", "Talon Strike", "Alduin's Thrall" };
			const int have = std::clamp(s.dragonBond, 0, 3);
			const bool maxed = have >= 3;
			const std::string nm = s.bondLocked ? std::string("Dragon Glider - locked") : maxed ? std::string("Dragon Bond: every bond made") : "Dragon Bond " + std::string(have == 0 ? "I" : have == 1 ? "II" : "III") + ": " + kBond[have + 1];
			const std::string sub = s.bondLocked ? fmt::format("Free Whiterun's Echo Altar to unlock it - bond {} of 3", have) : maxed ? std::string("It is yours to the end") : fmt::format("Bond {} of 3", have);
			const bool can = !maxed && !s.bondLocked && s.points >= Movement::kBondCost[std::min(have, 2)];
			line(5, lx0, lx1, IM_COL32(120, 190, 255, 255), nm, sub, maxed || s.bondLocked ? std::string() : Num(Movement::kBondCost[have]), can ? kTGold : IM_COL32(200, 90, 70, 255), have, s.bondLocked, 100);
		}
		if (cls >= 0) {   // your brews, as their icons
			float bx = lx0;
			bool any = false;
			for (std::size_t q = 0; q < gen::kPerks.size() && q < s.perkStacks.size(); ++q) {
				if (s.perkStacks[q] <= 0) continue;
				any = true;
				if (auto* icon = g_perkIcons[q]) {
					dl->AddCircleFilled({ bx + 1.2f * u, y + 1.2f * u }, 1.45f * u, IM_COL32(255, 122, 60, static_cast<int>(40 * bodyA)), 24);
					dl->AddImage(ImTextureID(reinterpret_cast<std::uintptr_t>(icon)), { bx, y }, { bx + 2.4f * u, y + 2.4f * u }, { 0, 0 }, { 1, 1 }, IM_COL32(255, 255, 255, static_cast<int>(255 * bodyA)));
				}
				bx += 3.0f * u;
			}
			// (Noah, Dec 14: "when a perk is owned it says Your brews at the bottom of the box but it's cut off") its words beside the
			// icons, centred on them, the row tall enough for both
			if (any) TText(dl, Inter(), 0.72f * u, { bx + 0.4f * u, y + 0.75f * u }, Fade(kTRead, bodyA), "Your brews", 0.0f, IM_COL32(0, 0, 0, 190), 0.05f * u);
			y += 3.6f * u;
		}
	} else if (open == 211) {   // the Armory: each with its colour, its tier as pips, the cost; locked ones faint
		for (const auto& l : s.armoryLines) {
			const bool lock = l.cost <= 0;
			line(l.id, L0, R0, rgb(l.color), l.name, l.info, lock ? std::string("Locked") : Num(l.cost), lock ? kTTxt : l.can ? kTGold : IM_COL32(200, 90, 70, 255), std::clamp(l.tier, 0, 3), lock, KitIcon(l.name));
		}
	} else if (open == 212) {   // Brews: every brew with its own icon, what it does, its price; the ones you have glow
		const auto menu = Perks::Menu();
		int owned = 0;
		for (std::size_t q = 0; q < gen::kPerks.size() && q < s.perkStacks.size(); ++q) owned += s.perkStacks[q] > 0 ? 1 : 0;
		const std::string rule = owned >= s.perkSlots ? (s.perkSlots < gen::kMaxPerks ? "All open slots full - more open with the nights" : "All slots full - refund one to take another") : fmt::format("{} of {} held - kept through death; select one you have to refund half", owned, s.perkSlots);
		TText(dl, Inter(), 0.7f * u, { L0, y }, Fade(kTTxt, bodyA), rule);
		y += 1.5f * u;
		const bool rowOn = s.altarFocus == 3;
		if (rowOn) focusY0 = y, focusY1 = y + 12 * u;
		const int cols = 5;
		const float gap = 0.8f * u, cw = (R0 - L0 - gap * (cols - 1)) / cols, ch = 10.8f * u;
		const int sel = menu.empty() ? -1 : menu[std::clamp(s.perkSel, 0, static_cast<int>(menu.size()) - 1)];
		for (int j = 0; j < static_cast<int>(menu.size()); ++j) {
			const int q = menu[j];
			const float x0 = L0 + (j % cols) * (cw + gap), y0 = y + (j / cols) * (ch + gap);
			const bool have = s.perkStacks[q] > 0, on = q == sel;
			if (on && rowOn) focusY0 = y0, focusY1 = y0 + ch;
			dl->AddRectFilled({ x0, y0 }, { x0 + cw, y0 + ch }, IM_COL32(0, 0, 0, static_cast<int>(77 * bodyA)));
			dl->AddRect({ x0, y0 }, { x0 + cw, y0 + ch }, on ? Fade(kTAcc, bodyA) : IM_COL32(232, 112, 63, static_cast<int>(89 * bodyA)), 0.0f, 0, (on ? 0.14f : 0.06f) * u);
			if (on) dl->AddRect({ x0 - 0.3f * u, y0 - 0.3f * u }, { x0 + cw + 0.3f * u, y0 + ch + 0.3f * u }, IM_COL32(255, 122, 60, static_cast<int>(60 * bodyA)), 0.0f, 0, 0.4f * u);
			const ImVec2 ic{ x0 + cw * 0.5f, y0 + 2.6f * u };
			if (have) for (int g = 3; g >= 1; --g) dl->AddCircleFilled(ic, 1.8f * u + g * 0.2f * u, IM_COL32(255, 122, 60, static_cast<int>(26 * bodyA)), 28);
			if (auto* icon = g_perkIcons[q]) dl->AddImage(ImTextureID(reinterpret_cast<std::uintptr_t>(icon)), { ic.x - 1.8f * u, ic.y - 1.8f * u }, { ic.x + 1.8f * u, ic.y + 1.8f * u }, { 0, 0 }, { 1, 1 }, IM_COL32(255, 255, 255, static_cast<int>((have || on ? 255 : 190) * bodyA)));
			TTextC(dl, HFB(), 0.82f * u, ic.x, y0 + 4.8f * u, Fade(kTInk, bodyA), std::string(gen::kPerks[q].label));
			{   // what it does: two short lines at most
				std::vector<std::string> rows(1);
				std::istringstream in{ std::string(gen::kPerkDesc[q]) };
				std::string wd;
				while (in >> wd) {
					if (!rows.back().empty() && Measure(Inter(), 0.66f * u, rows.back() + " " + wd).x > cw - 1.0f * u) { if (rows.size() >= 3) { rows.back() += "..."; break; } rows.emplace_back(); }
					rows.back() += (rows.back().empty() ? "" : " ") + wd;
				}
				for (std::size_t r = 0; r < rows.size(); ++r) TTextC(dl, Inter(), 0.66f * u, ic.x, y0 + 5.9f * u + r * 0.92f * u, Fade(kTRead, bodyA), rows[r], 0.0f, IM_COL32(0, 0, 0, 190), 0.05f * u);
			}
			TTextC(dl, HFB(), 0.8f * u, ic.x, y0 + ch - 1.3f * u, Fade(have ? kTAcc : s.points >= gen::kPerks[q].cost ? kTGold : IM_COL32(200, 90, 70, 255), bodyA), have ? (on ? "Drunk - refund +" + Num(gen::kPerks[q].cost / 2) : std::string("Drunk")) : Num(gen::kPerks[q].cost));
		}
		y += ((static_cast<int>(menu.size()) + cols - 1) / cols) * (ch + gap);
	} else if (open == 213) {   // Thu'um (Noah: "only for the dragon glider shout and the shout that makes everyone tiny")
		auto* p = RE::PlayerCharacter::GetSingleton();
		auto* up = RE::TESDataHandler::GetSingleton()->LookupForm<RE::TESShout>(gen::kUpdraftShout, gen::kPlugin);
		auto* tiny = RE::TESDataHandler::GetSingleton()->LookupForm<RE::TESShout>(gen::kDanceShout, gen::kPlugin);
		struct Sh { const char* name; const char* city; const char* w[3]; const char* how; bool known; };
		const Sh sh[2] = { { "DRAGON'S UPDRAFT", "Whiterun", { "VEN", "GAAR", "NOS" }, "Free Whiterun's Echo Altar: the dragon glider's shout - a whirlwind lifts you, then glide.", p && up && p->HasShout(up) },
			{ "TINY TERRORS", "Solitude", { "MAL", "DIIL", "KROH" }, "Free Solitude: its bards teach it - the dead shrink to a toddler's size and fall to one blow.", p && tiny && p->HasShout(tiny) } };
		const float cw = (R0 - L0 - 2.0f * u) * 0.5f;
		for (int i = 0; i < 2; ++i) {
			const float cx = L0 + cw * 0.5f + i * (cw + 2.0f * u), y0 = y + 1.0f * u;
			dl->AddRectFilled({ cx - cw * 0.5f, y0 }, { cx + cw * 0.5f, y0 + 14.0f * u }, IM_COL32(0, 0, 0, static_cast<int>(60 * bodyA)));
			TTextC(dl, HFB(), 1.8f * u, cx, y0 + 1.6f * u, Fade(kTInk, bodyA), sh[i].name, 0.2f);
			TTextC(dl, Inter(), 0.75f * u, cx, y0 + 4.0f * u, Fade(kTTxt, bodyA), std::string(sh[i].city) + (sh[i].known ? "  \xC2\xB7  learned" : "  \xC2\xB7  not yet learned"));
			for (int w = 0; w < 3; ++w) {
				const float wx = cx + (w - 1) * 5.5f * u;
				const ImU32 wc = sh[i].known ? kTAcc : IM_COL32(120, 106, 90, 255);
				TTextC(dl, HFB(), 2.0f * u, wx, y0 + 6.2f * u, Fade(wc, bodyA), sh[i].w[w], 0.1f, sh[i].known ? IM_COL32(232, 90, 40, 255) : 0, 0.4f * u);
			}
			std::vector<std::string> rows(1);
			std::istringstream in{ std::string(sh[i].how) };
			std::string wd;
			while (in >> wd) {
				if (!rows.back().empty() && Measure(Inter(), 0.8f * u, rows.back() + " " + wd).x > cw - 3.0f * u) rows.emplace_back();
				rows.back() += (rows.back().empty() ? "" : " ") + wd;
			}
			for (std::size_t r = 0; r < rows.size(); ++r) TTextC(dl, Inter(), 0.8f * u, cx, y0 + 9.6f * u + r * 1.2f * u, Fade(kTTxt, bodyA), rows[r]);
		}
		y += 16.0f * u;
	} else if (open == 214) {   // Trials: the four as a path, the one to take next lit; the Dragon Priest after them
		int done = 0;
		for (int q = 0; q < 4; ++q) done += (s.trialDone >> q) & 1;
		const bool full = done >= 4 || s.trialActive == 6;
		TTextC(dl, Inter(), 0.75f * u, (L0 + R0) * 0.5f, y, Fade(s.trialLock.empty() ? kTTxt : IM_COL32(200, 120, 100, 255), bodyA),
			!s.trialLock.empty() ? "Locked - " + s.trialLock : std::string(Party::FriendCount() > 0 ? "Three trials, shared with your party, one after another, at night" : "Three trials, one after another, at night"));
		y += 2.0f * u;
		static constexpr const char* kRoman[4] = { "I", "II", "III", "IV" };
		const float sw = 10.0f * u, gap = 3.0f * u, total = sw * 4 + gap * 3, x0 = (L0 + R0) * 0.5f - total * 0.5f;
		for (int q = 0; q < 4; ++q) {
			const float cx = x0 + sw * 0.5f + q * (sw + gap);
			const bool dn = (s.trialDone >> q) & 1, active = s.trialActive == q + 1, next = !dn && !active && !full && q == s.trialNext;
			const bool on = s.altarFocus == 10 + q;
			// (Noah, Dec 19: his twelve trial pictures, "Faded background") the slot's painting behind its column, cropped to fill,
			// dimmed - brighter for the one to take next, under way or picked; faded to the menu at its foot so the text reads
			if (const int kd = s.trialKind[q]; kd >= 0 && kd < 12 && g_trialCards[kd]) {
				const ImVec2 a0{ cx - sw * 0.5f, y - 0.6f * u }, a1{ cx + sw * 0.5f, y + 10.0f * u };
				const float bw = a1.x - a0.x, bh = a1.y - a0.y, fx = std::min(1.0f, (bw / bh) * (9.0f / 16.0f));
				const ImVec2 uv0{ 0.5f - fx * 0.5f, 0.0f }, uv1{ 0.5f + fx * 0.5f, 1.0f };
				const float lit = (next || active || on) ? 0.85f : dn ? 0.70f : 0.55f;   // (Noah, Dec 19: "a little brighter so players can actually see" it)
				dl->AddImageRounded(ImTextureID(reinterpret_cast<std::uintptr_t>(g_trialCards[kd])), a0, a1, uv0, uv1, IM_COL32(255, 255, 255, static_cast<int>(255 * lit * bodyA)), 0.5f * u);
				const ImU32 clear = IM_COL32(10, 8, 7, 0), deep = IM_COL32(10, 8, 7, static_cast<int>(170 * bodyA));
				dl->AddRectFilledMultiColor({ a0.x, y + 3.8f * u }, a1, clear, clear, deep, deep);   // (the foot under the words darkened)
				dl->AddRect(a0, a1, IM_COL32(241, 200, 110, static_cast<int>((on ? 90 : 35) * bodyA)), 0.5f * u, 0, 0.06f * u);
			}
			if (q < 3) dl->AddRectFilled({ cx + 2.2f * u, y + 1.65f * u }, { cx + sw * 0.5f + gap + sw * 0.5f - 2.2f * u, y + 1.75f * u }, IM_COL32(232, 112, 63, static_cast<int>(89 * bodyA)));
			const ImVec2 c{ cx, y + 1.7f * u };
			// (Noah, Nov 28: "The orange square to select the trial does not look right" - his pick: "Ember frame") the trial you're on:
			// a thin gold frame round its seal, glowing softly, breathing a little
			if (on) {
				focusY0 = y - 0.5f * u, focusY1 = y + 9.0f * u;
				const float br = 0.85f + 0.15f * std::sin(static_cast<float>(ImGui::GetTime()) * 3.2f);
				for (int g = 4; g >= 1; --g) dl->AddCircle(c, 2.35f * u + g * 0.14f * u, IM_COL32(241, 190, 100, static_cast<int>(16 * br * bodyA)), 48, 0.22f * u);
				dl->AddCircleFilled(c, 2.3f * u, IM_COL32(255, 150, 70, static_cast<int>(26 * br * bodyA)), 48);
				dl->AddCircle(c, 2.35f * u, Fade(kTGold, bodyA * br), 48, 0.1f * u);
				for (int q2 = 0; q2 < 4; ++q2) {   // (four small notches on the frame, as on the altar's seals)
					const float an = 0.7853982f + q2 * 1.5707963f;
					const ImVec2 o{ c.x + std::cos(an) * 2.35f * u, c.y + std::sin(an) * 2.35f * u };
					const float r = 0.2f * u;
					dl->AddQuadFilled({ o.x, o.y - r }, { o.x + r, o.y }, { o.x, o.y + r }, { o.x - r, o.y }, Fade(kTGold, bodyA));
				}
			}
			if (dn) dl->AddCircleFilled(c, 1.7f * u, IM_COL32(241, 200, 110, static_cast<int>(89 * bodyA)), 32);
			if (next || active) { dl->AddCircle(c, 1.7f * u + 0.1f * u, Fade(kTAcc, bodyA), 32, 0.16f * u); dl->AddCircleFilled(c, 2.6f * u, IM_COL32(255, 122, 60, static_cast<int>(30 * bodyA)), 32); }
			else if (!dn) dl->AddCircle(c, 1.7f * u, IM_COL32(220, 207, 185, static_cast<int>(90 * bodyA)), 32, 0.08f * u);
			const float al = dn || next || active ? 1.0f : 0.45f;
			if (!AltarIcon(dl, 12 + q, c, 1.15f * u, Fade(next || active ? kTAcc : dn ? kTGold : kTInk, bodyA * al)))
				TTextC(dl, g_title, 1.0f * u, c.x, c.y - 0.6f * u, Fade(next || active ? kTAcc : kTInk, bodyA * al), kRoman[q]);
			else TTextC(dl, HF(), 0.5f * u, c.x, c.y + 1.85f * u, Fade(kTLab, bodyA * al), kRoman[q], 0.3f);
			TTextC(dl, HFB(), 0.78f * u, cx, y + 4.0f * u, Fade(kTInk, bodyA * al), s.trialTitle[q]);
			TTextC(dl, Inter(), 0.58f * u, cx, y + 5.1f * u, Fade(kTTxt, bodyA * al), dn ? std::string("Done") : active ? std::string("Under way") : next ? std::string("Next - tonight") : std::string("Locked"));
			std::vector<std::string> rows(1);
			std::istringstream in{ s.trialDesc[q] };
			std::string wd;
			while (in >> wd) {
				if (!rows.back().empty() && Measure(Inter(), 0.64f * u, rows.back() + " " + wd).x > sw) { if (rows.size() >= 4) { rows.back() += "..."; break; } rows.emplace_back(); }
				rows.back() += (rows.back().empty() ? "" : " ") + wd;
			}
			for (std::size_t r = 0; r < rows.size(); ++r) TTextC(dl, Inter(), 0.64f * u, cx, y + 6.2f * u + r * 0.9f * u, Fade(kTRead, bodyA * std::max(al, 0.7f)), rows[r], 0.0f, IM_COL32(0, 0, 0, 190), 0.05f * u);
		}
		y += 10.0f * u;
		const bool bossUp = s.trialActive == 6;
		TTextC(dl, HFB(), 0.95f * u, (L0 + R0) * 0.5f, y, Fade(bossUp ? IM_COL32(255, 110, 80, 255) : kTInk, bodyA), "THE DRAGON PRIEST: " + Upper(s.trialBoss), 0.16f);
		TTextC(dl, Inter(), 0.7f * u, (L0 + R0) * 0.5f, y + 1.4f * u, Fade(kTTxt, bodyA), s.trialBossLine);
		y += 3.0f * u;
	} else if (open == 217) {   // Talk: Felldir's topics, each with how many you haven't asked; what you can ask under the open one
		static constexpr const char* kTopic[5] = { "", "The story so far", "This city", "Your path and wonder", "Who the voice is" };
		constexpr int kTopics = static_cast<int>(gen::kTalkTopics.size()) - 1;   // (Dec 6: one short list - no topic row then)
		for (int g = 1; g <= std::min(kTopics, 4); ++g) {
			const bool any = s.talkAny[g], op = s.talkTopic == g && any;
			const std::string nm = g == 4 && s.whisperNamed ? std::string("Who Felldir is") : std::string(kTopic[g]);
			if (kTopics > 1) line(500 + g, L0, R0, 0, (op ? "- " : "+ ") + nm, std::string(), !any ? std::string("nothing yet") : s.talkNew[g] ? fmt::format("{} new", s.talkNew[g]) : std::string("all asked"), s.talkNew[g] ? kTAcc : kTTxt, -1, !any);
			if (!op) continue;
			for (int q = 0; q < static_cast<int>(s.talkRows.size()); ++q) {
				const auto& tr = s.talkRows[q];
				const bool saying = s.talkSaying == tr.prompt;
				line(600 + q, L0 + 2.0f * u, R0, 0, "\"" + tr.ask + "\"", std::string(), saying ? std::string(s.whisperNamed ? "Felldir speaks..." : "The voice speaks...") : tr.heard ? std::string() : std::string("new"), saying ? IM_COL32(170, 200, 245, 255) : kTAcc);
			}
		}
	} else {   // Whispers: the voice, then the four wonders, each opening to its cards
		for (int g = 0; g < 5; ++g) {
			int n = 0;
			for (const auto& w : s.whispers) n += w.group == g ? 1 : 0;
			const bool op = s.whisperGroup == g && n > 0;
			line(400 + g, L0, R0, 0, (op ? "- " : "+ ") + Eggs::GroupName(g), std::string(), n == 0 ? std::string("not yet heard") : fmt::format("{} heard", n), kTTxt, -1, n == 0);
			if (!op) continue;
			// (Noah, Dec 19: his pictures, "One per quest") the open quest's painting as a banner over its cards; in the altar's own
			// group the curse's own cards (ids 7000 up) get their own banner where they begin
			float picFoot = y, wx = L0 + 2.0f * u;   // (where the picture ends, and where its words begin)
			auto banner = [&](int a_pic) {
				if (a_pic < 0 || a_pic > 5 || !g_whisperCards[a_pic]) return;
				// (his playtest, Dec 23: "There's also no text in the Echo Altar's Whisper tab. It's literally just the images") the picture took the whole
				// panel and pushed the words off its foot: whole, at the left, its words beside it
				y = std::max(y, picFoot);
				const float x0 = L0 + 2.0f * u, bw = (R0 - x0) * 0.44f, x1 = x0 + bw, bh = bw * 9.0f / 16.0f;
				const float vis = 1.0f, v0 = 0.0f;
				const ImVec2 a0{ x0, y + 0.4f * u }, a1{ x1, y + 0.4f * u + bh };
				dl->AddImageRounded(ImTextureID(reinterpret_cast<std::uintptr_t>(g_whisperCards[a_pic])), a0, a1, { 0.0f, v0 }, { 1.0f, v0 + vis }, IM_COL32(255, 255, 255, static_cast<int>(235 * bodyA)), 0.4f * u);
				const ImU32 clear = IM_COL32(10, 8, 7, 0), deep = IM_COL32(10, 8, 7, static_cast<int>(150 * bodyA));
				dl->AddRectFilledMultiColor({ a0.x, a1.y - bh * 0.35f }, a1, clear, clear, deep, deep);
				dl->AddRect(a0, a1, IM_COL32(241, 200, 110, static_cast<int>(50 * bodyA)), 0.4f * u, 0, 0.06f * u);
				y += 0.4f * u, picFoot = y + bh + 1.2f * u, wx = x1 + 1.0f * u;
			};
			banner(g);
			bool mainShown = false;
			for (int wi = 0; wi < static_cast<int>(s.whispers.size()); ++wi) {
				const auto& w = s.whispers[wi];
				if (w.group != g) continue;
				if (g == 0 && w.id >= 7000 && w.id < 7100 && !mainShown) mainShown = true, banner(5);
				const bool saying = s.whisperSpeaking == w.id;
				line(300 + wi, wx, R0, 0, w.title, saying ? std::string(s.whisperNamed ? "Felldir speaks..." : "The voice speaks...") : w.info, saying ? std::string("speaking") : std::string(), IM_COL32(170, 200, 245, 255));
				if (w.text.empty()) continue;
				// (Dec 23) its words, written out under it
				const float px = 0.84f * u, lead = px * 1.45f, tx0 = wx + 1.0f * u, tw = R0 - 1.0f * u - tx0;
				std::string row;
				auto put = [&] {
					if (row.empty()) return;
					TText(dl, Inter(), px, { tx0, y }, Fade(kTRead, bodyA), row, 0.0f, IM_COL32(0, 0, 0, 200), 0.05f * u);
					y += lead, row.clear();
				};
				for (std::size_t p0 = 0, p1; p0 < w.text.size(); p0 = p1 + 1) {
					p1 = std::min(w.text.find_first_of(" \n", p0), w.text.size());
					const std::string wd = w.text.substr(p0, p1 - p0);
					if (!row.empty() && Measure(Inter(), px, row + " " + wd).x > tw) put();
					if (!wd.empty()) row += (row.empty() ? "" : " ") + wd;
					if (p1 < w.text.size() && w.text[p1] == '\n') put();
				}
				put();
				y += 0.8f * u;
			}
			y = std::max(y, picFoot);
		}
	}
	const float contentH = y + scroll - slide - top;
	dl->PopClipRect();
	// keep the row in focus in view
	const float viewTop = top, viewBot = foot - 3.0f * u;
	if (focusY1 > viewBot) scrollGoal += focusY1 - viewBot;
	if (focusY0 >= 0 && focusY0 < viewTop) scrollGoal -= viewTop - focusY0;
	scrollGoal = std::clamp(scrollGoal, 0.0f, std::max(0.0f, contentH - (viewBot - viewTop)));
	// leave
	{
		const float ly = foot - 2.2f * u;
		const bool on = s.altarFocus == 20;
		if (on) {
			dl->AddRectFilledMultiColor({ L0, ly - 0.3f * u }, { L0 + 16.0f * u, ly + 1.9f * u }, IM_COL32(255, 122, 60, static_cast<int>(77 * fade)), IM_COL32(0, 0, 0, 0), IM_COL32(0, 0, 0, 0), IM_COL32(255, 122, 60, static_cast<int>(77 * fade)));
			dl->AddRectFilled({ L0, ly - 0.3f * u }, { L0 + 0.22f * u, ly + 1.9f * u }, Fade(kTAcc, fade));
		}
		TText(dl, HF(), 0.95f * u, { L0 + 0.8f * u, ly }, Fade(on ? kTInk : kTTxt, fade), "LEAVE THE ALTAR", 0.2f);
		EssenceBadge(dl, R0, ly - 0.7f * u, u, s.points, fade, 2);
	}
}
