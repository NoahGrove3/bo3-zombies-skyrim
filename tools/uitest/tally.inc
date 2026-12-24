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
int KitIcon(const std::string& a_name)
{
	auto has = [&](const char* w) { return a_name.find(w) != std::string::npos; };
	if (has("Set") || has("Armor") || has("Armour")) return 10;
	if (has("Flask") || has("Brew")) return 11;
	if (has("Conjure") || has("Call of") || has("Summon") || has("Bound") || has("Wyrm")) return 9;
	if (has("Staff") || has("Sword") || has("Blade") || has("Scythe") || has("Rapier") || has("Wand") || has("Bow") || has("Mace") || has("Axe") || has("Dagger") || has("Hammer") || has("Spear") || has("Pike") || has("Quarterstaff") || has("Edge") || has("Fang")) return 7;
	return 8;
}
