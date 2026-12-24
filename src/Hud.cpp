#include "CurseOfAlduin.h"
#include "Codex.h"
#include "MenuScene2.h"
#include "IntroReveal.h"   // (Dec 20: the new character's intro, baked from its approved preview)
#include <sstream>
#include <unordered_set>

#include <imgui.h>
#include <imgui_impl_dx11.h>
#include <WICTextureLoader.h>
#include <DDSTextureLoader.h>
#include <d3dcompiler.h>

// BO3-style HUD (sheet: hud), drawn with Dear ImGui over Skyrim's frame from a Present hook
// (the hook itself follows SkyCraft's Overlay.cpp, MIT, chasmlol).
namespace coa::Hud { void DrawWeaponCard(ImDrawList* dl, ImVec2 size, float k); }
namespace coa
{
	namespace
	{
		// (Noah: "make the shout meter ... a smoother animation so it's not draining in jitters") the cooldown comes in a few
		// times a second: what's drawn glides to it every frame (a new shout's full rim at once)
		float ShoutCdShown(float a_target)
		{
			static float shown = 0;
			static int   frame = -1;
			if (const int f = ImGui::GetFrameCount(); f != frame) {
				frame = f;
				const float dt = std::clamp(ImGui::GetIO().DeltaTime, 0.0f, 0.1f);
				if (a_target > shown + 0.02f) shown = a_target;
				else shown += (a_target - shown) * std::min(1.0f, dt * 9.0f);
				if (a_target <= 0.0f && shown < 0.004f) shown = 0.0f;
			}
			return shown;
		}

		using PresentFn = HRESULT(WINAPI*)(IDXGISwapChain*, UINT, UINT);
		PresentFn            g_present = nullptr;
		std::atomic<float>   g_edge{ 0 };   // (Hud::Edge)
		std::atomic<std::uint32_t> g_edgeRgb{ 0 };
		std::chrono::steady_clock::time_point g_edgeAt{};
		std::mutex           g_lock;
		float                g_loadCover = 0;   // (a saved game from the main menu) our loading screen's alpha
		float                g_doorCover = 0;   // (Dec 19) every other loading screen - doors, fast travel - ours over Skyrim's: its alpha
		float                g_loadP = 0;       // its bar: filling while Skyrim loads, full as the world comes in
		Hud::State           g_state;
		std::deque<std::pair<std::string, float>>                    g_bannerQ;  // (messages waiting their turn)
		std::deque<std::tuple<std::string, std::string, float>>     g_loreQ;
		bool                                                       g_drewHud = false;  // the HUD (and its messages) drawn last frame
		bool                 g_init = false, g_failed = false;
		ID3D11Device*        g_device = nullptr;
		ID3D11DeviceContext* g_context = nullptr;
		ImFont*              g_font = nullptr;
		std::array<ID3D11ShaderResourceView*, gen::kPerks.size()> g_perkIcons{};
		std::array<ID3D11ShaderResourceView*, 8>                  g_elementIcons{};  // the Coffer spells' element emblems (el_<element>.png)
		std::array<std::array<ID3D11ShaderResourceView*, 8>, 5>   g_schoolIcons{};
		ID3D11ShaderResourceView* g_menuBg = nullptr;   // the main menu's backdrop (tools/cover.py, MENU=1)
		ID3D11ShaderResourceView* g_menuFog = nullptr;  // a tileable fog layer that drifts over it
		ID3D11ShaderResourceView* g_mapIcons = nullptr;  // the world map's marker icons, an 8x8 atlas (tools/mapicons.py)
		ID3D11ShaderResourceView* g_itemEmblems = nullptr;    // (Noah, Dec 14: each altar row its own emblem - tools/altaremblems.py, 8 x 4, in colour, with the tabs)
		ID3D11ShaderResourceView* g_paintedIcons = nullptr;   // (Noah, Dec 6 pick: painted kit, Armory and Dragon Glider icons - tools/paintedicons.py, 8 x 1)
		ID3D11ShaderResourceView* g_pillarCards[5]{};       // (Dec 19, his pictures) the Pillar of Time's rows: 0 Bane, 1 Regalia, 2 Bones, 3 Endless Night, 4 Begin Again
		ID3D11ShaderResourceView* g_whisperCards[6]{};      // (Dec 19, his pictures) the Whispers' quests: 0 the altar's own, 1-4 the wonders' (Eggs order), 5 the curse's own
		ID3D11ShaderResourceView* g_trialCards[12]{};       // (Dec 19, his pictures) each trial's card painting, faded behind its column (trial_<id>.jpg)
		ID3D11ShaderResourceView* g_altarIcons = nullptr;   // (Noah, Nov 28: the altar's icons polished) 16 carved glyphs (tools/altaricons.py)
		ID3D11ShaderResourceView* g_tallyTex = nullptr;   // (Noah, Nov 28: the tallies as carved runes) 4 groove strokes (tools/tallytex.py)
		ID3D11ShaderResourceView* g_debuffIcons = nullptr;  // (Dec 18) his 13 debuff rune-coins, 4x4 cells of 256 (tools/emblems.py)
		ID3D11ShaderResourceView* g_essence = nullptr;  // the Cursed Essence emblem: 11x10 flipbook of his video (tools/essence_video.py)
		ID3D11ShaderResourceView* g_moon = nullptr;     // the night box's blood moon: 8x6 flipbook (tools/bloodmoon.py)
		ID3D11ShaderResourceView* g_fire = nullptr;     // the shrine orb's purple magic fire: 16x8 flipbook (tools/magicfire.py)
		ID3D11ShaderResourceView* g_flame = nullptr;    // the aura round a spell emblem: 4x4 atlas of a looping white flame ring (tools/flameaura.py)
		ID3D11ShaderResourceView* g_frame = nullptr;
		double g_presentMs = 0.0, g_capMs = 0.0;   // (Dec 4) time spent in the real Present and in our cap's wait, these 10 s (the perf line)
		ID3D11ShaderResourceView* g_ddCursorTex = nullptr;  // (Noah, Dec 4) Dear Diary's cursor: its arrow and its pulsing gem side by side, 58x65 each (cursor_diary.png, made on his PC by tools/diary_cursor.py)
		ID3D11ShaderResourceView* g_cursorTex = nullptr;  // Noah's cursor: Moonlit Spirit, 8 frames of 128 px side by side (cursor_moonlit.png)    // nine-slice panel: black field, iron and bronze border (tools/uiart.py)
		ID3D11ShaderResourceView* g_divider = nullptr;  // bronze line with a winged diamond
		std::atomic<int>          g_clicks{ 0 };        // left clicks since the last frame (menus)
		std::atomic<bool>         g_mouseHeld{ false }; // (Noah, Nov 28: the sliders dragged) the left button held down now
		std::atomic<int>          g_cxScroll{ 0 }, g_cxChapter{ 0 }, g_cxBook{ 0 };  // the Codex: wheel / keys since the last frame
		std::atomic<float>        g_shade{ 0.0f };   // (Nightfall: how deep in the shadow you are)
		std::atomic<bool>         g_padLast{ false };   // the last thing touched was a controller: show its buttons
		std::chrono::steady_clock::time_point g_menuQuietUntil{};   // (until then the main menu lets presses go: Skyrim's page just closed)
		std::atomic<int>          g_devAnswer{ -1 };   // dev 'mainlist -1|-2': the main menu's question answered (1 yes, 0 no)
		std::atomic<int>          g_padMove{ 0 }, g_padAccept{ 0 }, g_padBack{ 0 }, g_padSide{ 0 }, g_wheel{ 0 };  // main menu: pad / arrow keys since the last frame
		std::atomic<int>          g_padTab{ 0 }, g_padDel{ 0 };   // (Noah, Nov 27) the main menu's pages: LB / RB, Q / E a tab; X / Delete a save
		std::atomic<bool>         g_menuOwn{ false };   // the Ember Tally main menu is ours entirely: Skyrim's (Edge UI's) menu under it takes no keys
		std::atomic<bool>         g_tmSettings{ false };   // its Settings page is up (E turns its tabs there, not a press)
		std::atomic<bool>         g_tmGame{ false };       // (Noah, Nov 28) our Settings page in game, over the Esc menu (its Settings opens it)
		std::atomic<int>          g_sysSettings{ -1 };     // where Skyrim's Settings is in the Esc menu's list
		std::string               g_sysPath;               // ... the list (for the input gate)
		std::string               g_devPick;            // dev: a main-menu word to press as a click would (menupick)
		std::mutex                g_devPickLock;
		// Skyrim's main-menu buttons are kept over our picture: the frame as Skyrim drew it is copied, and in the
		// buttons' corner only its bright pixels (the words) are laid back on top (a luma key; the cursor is ours).
		ID3D11Texture2D*          g_frameCopy = nullptr;
		ID3D11ShaderResourceView* g_frameSrv = nullptr;
		UINT                      g_frameW = 0, g_frameH = 0;
		ID3D11PixelShader*        g_keyPs = nullptr;
		ID3D11Buffer*             g_keyCb = nullptr;
		ImVec2                    g_keyCursor{ -1000, -1000 };
		// (Noah: Edge UI's main menu over our painting) Edge UI's own buttons and load list are laid over our picture as
		// they are (keyed by brightness, the whole screen); our word list, CO-OP PARTY entry and question panel stand down
		constexpr bool            kEdgeMenu = true;

		constexpr const char* kKeyHlsl = R"(
cbuffer K : register(b0) { float2 cursor; float2 pad; };
sampler s0 : register(s0);
Texture2D t0 : register(t0);
float4 main(float4 pos : SV_POSITION, float4 col : COLOR0, float2 uv : TEXCOORD0) : SV_Target
{
	float4 c = t0.Sample(s0, uv);
	float l = dot(c.rgb, float3(0.299, 0.587, 0.114));
	// (Edge UI: everything Skyrim drew over its black, empty menu scene - buttons, panels and pop-ups whole - lies over
	// our painting; the old way kept only the bright words)
	float a = pad.x > 0.5 ? smoothstep(0.004, 0.03, max(c.r, max(c.g, c.b))) : smoothstep(0.20, 0.40, l);
	// (Noah: Edge UI's floating embers belong on its loading screen, not over our painting) the menu's orange sparks - hot,
	// strongly saturated orange, unlike Edge's white words and pale gold rules - are keyed out
	if (pad.x > 0.5 && c.r > 0.45 && c.b < 0.5 * c.r && c.g < 0.85 * c.r) a = 0;  // (orange to amber, bright: Edge's dark gold bar and pale gold words stay)
	float2 d = pos.xy - cursor;
	if (d.x > -6 && d.x < 46 && d.y > -6 && d.y < 56) a = 0;
	// only the lower right (the buttons and their yes/no prompts): Skyrim's emblem, the Bethesda mark and the
	// Anniversary banner are never laid over the picture
	// (Edge UI's menu: its words may stand anywhere, so the whole screen is keyed - pad.x = 1)
	if (pad.x < 0.5 && (uv.x < 0.62 || uv.y < 0.58)) a = 0;
	return float4(c.rgb, a * col.a);
}
)";

		void MakeKeyShader()
		{
			if (g_keyPs || !g_device) {
				return;
			}
			HMODULE dc = ::LoadLibraryW(L"d3dcompiler_47.dll");
			auto*   compile = dc ? reinterpret_cast<pD3DCompile>(::GetProcAddress(dc, "D3DCompile")) : nullptr;
			if (!compile) {
				logger::warn("hud: no d3dcompiler_47; the menu keeps Skyrim's buttons uncovered");
				return;
			}
			ID3DBlob *code = nullptr, *err = nullptr;
			if (FAILED(compile(kKeyHlsl, std::strlen(kKeyHlsl), nullptr, nullptr, nullptr, "main", "ps_4_0", 0, 0, &code, &err)) || !code) {
				logger::warn("hud: key shader: {}", err ? static_cast<const char*>(err->GetBufferPointer()) : "?");
				if (err) err->Release();
				return;
			}
			g_device->CreatePixelShader(code->GetBufferPointer(), code->GetBufferSize(), nullptr, &g_keyPs);
			code->Release();
			D3D11_BUFFER_DESC bd{};
			bd.ByteWidth = 16;
			bd.Usage = D3D11_USAGE_DYNAMIC;
			bd.BindFlags = D3D11_BIND_CONSTANT_BUFFER;
			bd.CPUAccessFlags = D3D11_CPU_ACCESS_WRITE;
			g_device->CreateBuffer(&bd, nullptr, &g_keyCb);
		}

		// (Dec 19: the stone title) its carved letters and the green light in their cracks, and the light-adding blend that light is laid on with
		ID3D11ShaderResourceView *g_m2Title = nullptr, *g_m2TitleGlow = nullptr, *g_m2Fog = nullptr, *g_m2Plaque = nullptr, *g_m2PlaqueGlow = nullptr, *g_m2Logo = nullptr, *g_m2LogoGlow = nullptr, *g_m2LogoRunes = nullptr, *g_m2LogoEyes = nullptr, *g_m2Plate = nullptr, *g_m2PlateGlow = nullptr, *g_m2Panel = nullptr, *g_m2PanelGlow = nullptr;
		ID3D11BlendState* g_addBlend = nullptr;
		void AddOn(const ImDrawList*, const ImDrawCmd*)
		{
			if (!g_addBlend && g_device) {
				D3D11_BLEND_DESC bd{};
				auto& rt = bd.RenderTarget[0];
				rt.BlendEnable = TRUE, rt.SrcBlend = D3D11_BLEND_SRC_ALPHA, rt.DestBlend = D3D11_BLEND_ONE, rt.BlendOp = D3D11_BLEND_OP_ADD;
				rt.SrcBlendAlpha = D3D11_BLEND_ZERO, rt.DestBlendAlpha = D3D11_BLEND_ONE, rt.BlendOpAlpha = D3D11_BLEND_OP_ADD;
				rt.RenderTargetWriteMask = D3D11_COLOR_WRITE_ENABLE_ALL;
				g_device->CreateBlendState(&bd, &g_addBlend);
			}
			if (g_addBlend) { const float f[4]{ 0, 0, 0, 0 }; g_context->OMSetBlendState(g_addBlend, f, 0xffffffff); }
		}

		void KeyOn(const ImDrawList*, const ImDrawCmd*)
		{
			if (!g_keyPs) {
				return;
			}
			D3D11_MAPPED_SUBRESOURCE m{};
			if (g_keyCb && SUCCEEDED(g_context->Map(g_keyCb, 0, D3D11_MAP_WRITE_DISCARD, 0, &m))) {
				const float v[4]{ g_keyCursor.x, g_keyCursor.y, kEdgeMenu ? 1.0f : 0.0f, 0 };
				std::memcpy(m.pData, v, sizeof(v));
				g_context->Unmap(g_keyCb, 0);
			}
			g_context->PSSetShader(g_keyPs, nullptr, 0);
			g_context->PSSetConstantBuffers(0, 1, &g_keyCb);
		}

		// The frame as Skyrim drew it (menus included), for the key.
		void CopyFrame(ID3D11Texture2D* a_back)
		{
			D3D11_TEXTURE2D_DESC d{};
			a_back->GetDesc(&d);
			if (d.SampleDesc.Count != 1) {
				return;
			}
			if (!g_frameCopy || d.Width != g_frameW || d.Height != g_frameH) {
				if (g_frameSrv) g_frameSrv->Release(), g_frameSrv = nullptr;
				if (g_frameCopy) g_frameCopy->Release(), g_frameCopy = nullptr;
				d.BindFlags = D3D11_BIND_SHADER_RESOURCE;
				d.Usage = D3D11_USAGE_DEFAULT;
				d.CPUAccessFlags = 0;
				d.MiscFlags = 0;
				if (FAILED(g_device->CreateTexture2D(&d, nullptr, &g_frameCopy)) || FAILED(g_device->CreateShaderResourceView(g_frameCopy, nullptr, &g_frameSrv))) {
					return;
				}
				g_frameW = d.Width, g_frameH = d.Height;
			}
			g_context->CopyResource(g_frameCopy, a_back);
		}
		auto                 g_last = std::chrono::steady_clock::now();

		ImU32 Col(std::uint32_t a_rgba, float a_alpha = 1.0f)
		{
			const auto a = static_cast<std::uint32_t>(((a_rgba & 0xFF) / 255.0f) * std::clamp(a_alpha, 0.0f, 1.0f) * 255.0f);
			return IM_COL32((a_rgba >> 24) & 0xFF, (a_rgba >> 16) & 0xFF, (a_rgba >> 8) & 0xFF, a);
		}

		ImVec2 Anchor(const gen::HudItem& a_item, ImVec2 a_size, float a_scale)
		{
			const float ox = a_item.ox * a_scale, oy = a_item.oy * a_scale;
			switch (a_item.anchor) {
			case 0: return { ox, a_size.y + oy };                   // bottom_left
			case 1: return { a_size.x + ox, a_size.y + oy };        // bottom_right
			case 2: return { a_size.x * 0.5f + ox, a_size.y * 0.5f + oy };  // center
			case 4: return { a_size.x * 0.5f + ox, a_size.y + oy };  // bottom_center
			default: return { a_size.x * 0.5f + ox, oy };           // top_center
			}
		}

		void Text(ImDrawList* dl, const gen::HudItem& it, ImVec2 size, float scale, const std::string& s, float align, float alpha = 1.0f, std::uint32_t rgba = 0)
		{
			const float px = it.fontPx * scale;
			const auto  ts = g_font ? g_font->CalcTextSizeA(px, FLT_MAX, 0.0f, s.c_str()) : ImGui::CalcTextSize(s.c_str());
			auto        p = Anchor(it, size, scale);
			p.x -= ts.x * align;
			p.y -= ts.y * 0.5f;
			dl->AddText(g_font, px, { p.x + 2 * scale, p.y + 2 * scale }, IM_COL32(0, 0, 0, static_cast<int>(160 * alpha)), s.c_str());
			dl->AddText(g_font, px, p, Col(rgba ? rgba : it.rgba, alpha), s.c_str());
		}

		// ---- The Curse of Alduin HUD: dark glass panels, gold trim, serif titles, soft glows ----
		ImFont* g_title = nullptr;  // Georgia Bold
		ImFont* g_num = nullptr;    // Segoe UI Semibold
		ImFont* g_body = nullptr;   // Segoe UI

		// (Noah: Edge UI is the game's UI now) our screens in Edge UI's look: charcoal glass, translucent bronze bands and
		// rules, warm off-white lettering; colour only where it means something - septims, Legendary gold, blood, elements
		constexpr ImU32 kGold = IM_COL32(196, 170, 112, 255);    // Edge bronze (the old name kept: every accent follows)
		constexpr ImU32 kGoldDim = IM_COL32(196, 170, 112, 105);
		constexpr ImU32 kCoin = IM_COL32(222, 190, 92, 255);     // septims and the rare
		constexpr ImU32 kBlood = IM_COL32(178, 22, 22, 255);
		constexpr ImU32 kParch = IM_COL32(232, 226, 214, 255);   // Edge's warm off-white text
		constexpr ImU32 kLockedCol = IM_COL32(118, 112, 104, 215);  // (an altar row not yet open: greyed)
		constexpr ImU32 kGlass = IM_COL32(16, 15, 13, 170);
		constexpr ImU32 kRune = IM_COL32(150, 134, 98, 255);     // bronze rules and borders
		constexpr ImU32 kRuneDim = IM_COL32(150, 134, 98, 90);
		constexpr ImU32 kIce = IM_COL32(244, 240, 232, 255);
		constexpr ImU32 kNavy = IM_COL32(18, 17, 15, 210);  // (Edge's charcoal panels - the name kept)

		ImU32 Fade(ImU32 c, float a) { return (c & 0x00FFFFFF) | (static_cast<ImU32>(((c >> 24) & 0xFF) * std::clamp(a, 0.0f, 1.0f)) << 24); }

		float EaseOut(float t) { t = std::clamp(t, 0.0f, 1.0f); return 1.0f - (1.0f - t) * (1.0f - t) * (1.0f - t); }
		ImVec2 Measure(ImFont* f, float px, const std::string& s) { return f ? f->CalcTextSizeA(px, FLT_MAX, 0, s.c_str()) : ImVec2{ px * s.size() * 0.5f, px }; }


		// Text with a soft dark shadow; glow > 0 adds a coloured halo.
		void Txt(ImDrawList* dl, ImFont* f, float px, ImVec2 p, ImU32 col, const std::string& s, float glow = 0, ImU32 glowCol = 0)
		{
			if (glow > 0) {
				for (int i = 0; i < 8; ++i) {
					const float a = i * 0.785f;
					dl->AddText(f, px, { p.x + std::cos(a) * glow, p.y + std::sin(a) * glow }, Fade(glowCol, 0.18f), s.c_str());
				}
			}
			dl->AddText(f, px, { p.x + px * 0.04f, p.y + px * 0.05f }, IM_COL32(0, 0, 0, static_cast<int>(((col >> 24) & 0xFF) * 0.7f)), s.c_str());
			dl->AddText(f, px, p, col, s.c_str());
		}

		// words wrapped to a width (at most a_maxLines lines); returns the lines drawn
		int TxtWrap(ImDrawList* dl, ImFont* f, float px, ImVec2 at, ImU32 col, const std::string& s, float width, int a_maxLines = 3)
		{
			std::vector<std::string> lines;
			std::string              line, word;
			std::istringstream       in(s);
			while (in >> word) {
				const std::string tryLine = line.empty() ? word : line + " " + word;
				if (!line.empty() && Measure(f, px, tryLine).x > width) {
					lines.push_back(line), line = word;
				} else {
					line = tryLine;
				}
			}
			if (!line.empty()) {
				lines.push_back(line);
			}
			const int n = std::min(static_cast<int>(lines.size()), a_maxLines);
			for (int i = 0; i < n; ++i) {
				Txt(dl, f, px, { at.x, at.y + i * px * 1.25f }, col, lines[i]);
			}
			return n;
		}
		std::string Upper(std::string a_s)
		{
			for (auto& c : a_s) {
				c = static_cast<char>(std::toupper(static_cast<unsigned char>(c)));
			}
			return a_s;
		}
		void TxtC(ImDrawList* dl, ImFont* f, float px, float cx, float y, ImU32 col, const std::string& s, float glow = 0, ImU32 glowCol = 0)
		{
			Txt(dl, f, px, { cx - Measure(f, px, s).x * 0.5f, y }, col, s, glow, glowCol);
		}
		// (Noah: Legendary spells' lettering glowing gold) a warm halo that breathes, a bright gold face and a pale
		// highlight across its top - on the altar's roll, its offer, and the rune banner bottom right
		void TxtGold(ImDrawList* dl, ImFont* f, float px, ImVec2 p, const std::string& s, float al = 1.0f)
		{
			const float t = static_cast<float>(ImGui::GetTime());
			const float breathe = 0.75f + 0.25f * std::sin(t * 2.4f);
			const float glow = px * 0.16f;
			for (int ring = 0; ring < 2; ++ring) {
				const float rr = glow * (ring ? 1.0f : 0.55f);
				for (int i = 0; i < 12; ++i) {
					const float a = i * 0.5236f;
					dl->AddText(f, px, { p.x + std::cos(a) * rr, p.y + std::sin(a) * rr }, IM_COL32(255, 170, 40, static_cast<int>((ring ? 26 : 44) * breathe * al)), s.c_str());
				}
			}
			dl->AddText(f, px, { p.x + px * 0.04f, p.y + px * 0.05f }, IM_COL32(40, 20, 0, static_cast<int>(200 * al)), s.c_str());
			dl->AddText(f, px, p, IM_COL32(255, 206, 92, static_cast<int>(255 * al)), s.c_str());
			// the highlight: the face again, paler, clipped to its upper half
			const ImVec2 sz = Measure(f, px, s);
			dl->PushClipRect({ p.x - 2, p.y }, { p.x + sz.x + 2, p.y + sz.y * 0.48f }, true);
			dl->AddText(f, px, p, IM_COL32(255, 244, 196, static_cast<int>(190 * al)), s.c_str());
			dl->PopClipRect();
		}
		void TxtGoldC(ImDrawList* dl, ImFont* f, float px, float cx, float y, const std::string& s, float al = 1.0f)
		{
			TxtGold(dl, f, px, { cx - Measure(f, px, s).x * 0.5f, y }, s, al);
		}
		bool Legendary(int id) { return id >= Arcana::kIdBase && Arcana::TierOf(id - Arcana::kIdBase) >= 3; }

		// Panel: a smoky black field in an iron-and-bronze frame with Nordic corner brackets (nine-slice of
		// frame.png: 80px corners of 256), or, without the art, dark glass with gold ticks.
		// A spell's emblem (256x256 medallion, rim at 104/128 of its half-width) wrapped in its living aura: the flame
		// ring (rim at 0.62 of the frame's half-width) tinted with the spell's colour, a hotter inner pass in its accent,
		// 16 frames a second; then the medallion on top. R is the medallion's rim radius on screen.
		// what a HUD id names: one of the Coffer's spells (Arcana::kIdBase + its index)
		std::string ArmsName(int id) { return id >= Arcana::kIdBase ? std::string(Arcana::Name(id - Arcana::kIdBase)) : std::string(); }
		// what kind it is, under its name on the roll: "Fire  -  Destruction"
		std::string ArmsType(int id)
		{
			const auto cap = [](std::string_view v) { std::string o(v); if (!o.empty()) o[0] = static_cast<char>(std::toupper(static_cast<unsigned char>(o[0]))); return o; };
			if (id >= Arcana::kIdBase) {
				static constexpr std::array<std::string_view, 5> kSchool{ "Destruction", "Conjuration", "Restoration", "Alteration", "Illusion" };
				const int i = id - Arcana::kIdBase;
				return cap(Arcana::ElementName(Arcana::ElementOf(i))) + "  -  " + std::string(kSchool[std::clamp(Arcana::SchoolOf(i), 0, 4)]) + (Arcana::TierOf(i) >= 3 ? "  -  Legendary" : "");
			}
			return {};
		}
		std::uint32_t ArmsColor(int id) { return id >= Arcana::kIdBase ? Arcana::ElementColor(Arcana::ElementOf(id - Arcana::kIdBase)) : 0xC8A060; }

		struct OrbTex { ID3D11ShaderResourceView* crystal[4]; ID3D11ShaderResourceView* soft; };
		OrbTex MenuOrbTextures();  // (the menu's heart stone renders and soft light, defined with them below)
		void DrawEmblem(ImDrawList* dl, int gun, ImVec2 c, float R, float alpha, float now, float flame = 1.0f)
		{
			ID3D11ShaderResourceView* iconTex = nullptr;
			std::uint32_t             col = 0, acc = 0xFFFFFF;
			if (gun >= Arcana::kIdBase) {  // a Coffer spell: its element's emblem
				const int el = Arcana::ElementOf(gun - Arcana::kIdBase);
				col = Arcana::ElementColor(el);
				acc = ((std::min(255u, ((col >> 16) & 0xFF) + 90)) << 16) | ((std::min(255u, ((col >> 8) & 0xFF) + 90)) << 8) | std::min(255u, (col & 0xFF) + 90);
				const int sc = std::clamp(Arcana::SchoolOf(gun - Arcana::kIdBase), 0, 4);
				iconTex = el >= 0 && el < 8 ? (g_schoolIcons[sc][el] ? g_schoolIcons[sc][el] : g_elementIcons[el]) : nullptr;  // (Noah: the school, not the element)
			} else {
				return;
			}
			const auto rgb = [](std::uint32_t v, float a) { return IM_COL32((v >> 16) & 0xFF, (v >> 8) & 0xFF, v & 0xFF, static_cast<int>(255 * std::clamp(a, 0.0f, 1.0f))); };
			// A Coffer spell's emblem shows how far it is reforged: unforged, the bare medallion (no flame, no glow); once, its
			// flame; twice, a brighter, faster flame in a glow; three times (the last), all of that with a ring of runes
			// turning round it and sparks circling, the whole emblem breathing.
			int forge = 1;
			if (gun >= Arcana::kIdBase) {
				forge = std::clamp(Arcana::Level(gun - Arcana::kIdBase), 0, 3);
				if (forge == 0) {
					flame = 0.0f;
				}
			}
			if (forge == 3) {
				R *= 1.0f + 0.035f * std::sin(now * 3.2f);
			}
			if (forge >= 2) {  // the glow behind it
				dl->AddCircleFilled(c, R * (forge == 3 ? 1.75f : 1.5f), rgb(col, (forge == 3 ? 0.26f : 0.18f) * alpha * (0.85f + 0.15f * std::sin(now * 2.4f))), 40);
				dl->AddCircleFilled(c, R * 1.18f, rgb(acc, 0.16f * alpha), 40);
			}
			if (g_flame && flame > 0.0f) {
				const auto tex = ImTextureID(reinterpret_cast<std::uintptr_t>(g_flame));
				const float fps = forge >= 3 ? 26.0f : forge == 2 ? 21.0f : 16.0f;
				const auto frame = [&](float t, float h, ImU32 tint) {
					const int   f = static_cast<int>(t * fps) % 16;
					const float u = (f % 4) * 0.25f, v = (f / 4) * 0.25f;
					dl->AddImage(tex, { c.x - h, c.y - h }, { c.x + h, c.y + h }, { u, v }, { u + 0.25f, v + 0.25f }, tint);
				};
				const float h = R / 0.62f, hot = forge >= 2 ? 1.0f : 0.95f;
				if (forge >= 3) {
					frame(now + 0.25f, h * 1.2f, rgb(col, 0.6f * alpha * flame));   // a taller outer blaze
				}
				frame(now, h * (forge >= 2 ? 1.1f : 1.04f), rgb(col, hot * alpha * flame));         // the flame, the spell's colour
				frame(now + 0.5f, h * 0.93f, rgb(acc, (forge >= 2 ? 0.8f : 0.55f) * alpha * flame));  // a hotter tongue inside
				if (forge >= 2) {
					frame(now + 0.75f, h * 0.82f, IM_COL32(255, 248, 230, static_cast<int>(110 * alpha * flame)));  // a white-hot heart
				}
			}
			if (forge == 3) {  // the ring of runes and the circling sparks
				const float rr = R * 1.32f;
				for (int q = 0; q < 12; ++q) {
					const float a0 = q * 0.5236f + now * 0.6f;
					dl->PathArcTo(c, rr, a0, a0 + 0.3f, 6);
					dl->PathStroke(rgb(acc, 0.85f * alpha), 0, 2.2f);
				}
				for (int q = 0; q < 6; ++q) {
					const float a0 = q * 1.0472f - now * 1.8f, sr = R * (1.45f + 0.06f * std::sin(now * 4.0f + q));
					const ImVec2 sp{ c.x + std::cos(a0) * sr, c.y + std::sin(a0) * sr };
					dl->AddCircleFilled(sp, 3.2f, IM_COL32(255, 244, 210, static_cast<int>(230 * alpha)), 10);
					dl->AddCircleFilled(sp, 7.0f, rgb(col, 0.35f * alpha), 12);
				}
			}
			if (auto* icon = iconTex) {
				const float h = R * 128.0f / 104.0f;
				dl->AddImage(ImTextureID(reinterpret_cast<std::uintptr_t>(icon)), { c.x - h, c.y - h }, { c.x + h, c.y + h }, { 0, 0 }, { 1, 1 }, IM_COL32(255, 255, 255, static_cast<int>(255 * std::clamp(alpha, 0.0f, 1.0f))));
			}
		}

		// A controller button as the pad shows it: the face buttons as coloured discs with their letter (A green, B red,
		// X blue, Y yellow), the d-pad as a cross with the pressed arm lit, the bumpers and triggers as pills.
		// a_name: A B X Y | DU DD DL DR | LB RB LT RT | START BACK. c is the centre, r the radius.
		void PadGlyph(ImDrawList* dl, ImVec2 c, float r, std::string_view a_name, float alpha = 1.0f)
		{
			const auto F = [&](ImU32 col) { return Fade(col, alpha); };
			if (a_name.size() == 1 && Settings::PlayStationIcons()) {  // Cross, Circle, Square, Triangle in their own colours
				const char  ch = a_name[0];
				const ImU32 col = ch == 'A' ? IM_COL32(124, 178, 232, 255) : ch == 'B' ? IM_COL32(255, 102, 102, 255) : ch == 'X' ? IM_COL32(232, 154, 216, 255) : IM_COL32(64, 224, 176, 255);
				dl->AddCircleFilled({ c.x, c.y + r * 0.08f }, r, F(IM_COL32(0, 0, 0, 150)), 28);
				dl->AddCircleFilled(c, r, F(IM_COL32(24, 24, 28, 245)), 28);
				dl->AddCircle(c, r, F(IM_COL32(255, 255, 255, 40)), 28, 1.0f);
				const float s = r * 0.46f, t = r * 0.15f;
				if (ch == 'A') {
					dl->AddLine({ c.x - s, c.y - s }, { c.x + s, c.y + s }, F(col), t);
					dl->AddLine({ c.x - s, c.y + s }, { c.x + s, c.y - s }, F(col), t);
				} else if (ch == 'B') {
					dl->AddCircle(c, s * 1.05f, F(col), 24, t);
				} else if (ch == 'X') {
					dl->AddRect({ c.x - s * 0.9f, c.y - s * 0.9f }, { c.x + s * 0.9f, c.y + s * 0.9f }, F(col), 0, 0, t);
				} else {
					dl->AddTriangle({ c.x, c.y - s * 1.05f }, { c.x + s, c.y + s * 0.75f }, { c.x - s, c.y + s * 0.75f }, F(col), t);
				}
				return;
			}
			if (a_name.size() == 1) {
				const char  ch = a_name[0];
				const ImU32 col = ch == 'A' ? IM_COL32(92, 186, 60, 255) : ch == 'B' ? IM_COL32(214, 58, 52, 255) : ch == 'X' ? IM_COL32(52, 120, 220, 255) : IM_COL32(236, 186, 40, 255);
				dl->AddCircleFilled({ c.x, c.y + r * 0.08f }, r, F(IM_COL32(0, 0, 0, 150)), 28);              // its shadow
				dl->AddCircleFilled(c, r, F(IM_COL32(24, 24, 28, 245)), 28);
				dl->AddCircle(c, r * 0.86f, F(col), 28, r * 0.16f);
				dl->AddCircle(c, r, F(IM_COL32(255, 255, 255, 40)), 28, 1.0f);
				TxtC(dl, g_num, r * 1.25f, c.x, c.y - r * 0.66f, F(col), std::string(1, ch));
				return;
			}
			if (a_name.size() == 2 && a_name[0] == 'D') {   // the d-pad
				const float w = r * 0.42f, L = r;
				dl->AddRectFilled({ c.x - w, c.y - L }, { c.x + w, c.y + L }, F(IM_COL32(30, 30, 34, 245)), r * 0.15f);
				dl->AddRectFilled({ c.x - L, c.y - w }, { c.x + L, c.y + w }, F(IM_COL32(30, 30, 34, 245)), r * 0.15f);
				const ImU32 lit = F(IM_COL32(240, 226, 196, 255));
				const char  d = a_name[1];
				if (d == 'U') dl->AddRectFilled({ c.x - w * 0.7f, c.y - L * 0.92f }, { c.x + w * 0.7f, c.y - w }, lit, r * 0.1f);
				if (d == 'D') dl->AddRectFilled({ c.x - w * 0.7f, c.y + w }, { c.x + w * 0.7f, c.y + L * 0.92f }, lit, r * 0.1f);
				if (d == 'L') dl->AddRectFilled({ c.x - L * 0.92f, c.y - w * 0.7f }, { c.x - w, c.y + w * 0.7f }, lit, r * 0.1f);
				if (d == 'R') dl->AddRectFilled({ c.x + w, c.y - w * 0.7f }, { c.x + L * 0.92f, c.y + w * 0.7f }, lit, r * 0.1f);
				dl->AddRect({ c.x - w, c.y - L }, { c.x + w, c.y + L }, F(IM_COL32(255, 255, 255, 50)), r * 0.15f, 0, 1.0f);
				dl->AddRect({ c.x - L, c.y - w }, { c.x + L, c.y + w }, F(IM_COL32(255, 255, 255, 50)), r * 0.15f, 0, 1.0f);
				return;
			}
			// pills: bumpers, triggers, start / back
			const float  hw = r * (a_name.size() > 2 ? 1.6f : 1.25f), hh = r * 0.68f;
			const bool   trig = a_name == "LT" || a_name == "RT";
			if (Settings::PlayStationIcons()) {  // L1 / R1 / L2 / R2, Options / Create
				a_name = a_name == "LB" ? "L1" : a_name == "RB" ? "R1" : a_name == "LT" ? "L2" : a_name == "RT" ? "R2" : a_name == "Start" ? "Options" : a_name == "Back" ? "Create" : a_name;
			}
			dl->AddRectFilled({ c.x - hw, c.y - hh }, { c.x + hw, c.y + hh }, F(IM_COL32(24, 24, 28, 245)), trig ? r * 0.25f : hh);
			dl->AddRect({ c.x - hw, c.y - hh }, { c.x + hw, c.y + hh }, F(IM_COL32(220, 210, 190, 200)), trig ? r * 0.25f : hh, 0, 1.4f);
			TxtC(dl, g_num, r * 0.95f, c.x, c.y - r * 0.5f, F(IM_COL32(240, 230, 210, 255)), std::string(a_name));
		}

		void Panel(ImDrawList* dl, ImVec2 a, ImVec2 b, float k, float alpha = 1.0f)
		{
			if (Hud::kEdgeHud) {  // (Noah: Edge UI's look) a dark smoked pane, darker toward its foot, a gold hairline over and under that
				// fades out at both ends, the faintest edge - no corners, no glow
				const float w = b.x - a.x;
				dl->AddRectFilledMultiColor(a, b, Fade(IM_COL32(12, 12, 12, 205), alpha), Fade(IM_COL32(12, 12, 12, 205), alpha), Fade(IM_COL32(5, 5, 5, 230), alpha), Fade(IM_COL32(5, 5, 5, 230), alpha));
				dl->AddRect(a, b, Fade(IM_COL32(255, 255, 255, 14), alpha), 0, 0, 1.0f * k);
				for (const float y : { a.y, b.y }) {
					dl->AddRectFilledMultiColor({ a.x, y - 0.6f * k }, { a.x + w * 0.5f, y + 0.6f * k }, Fade(IM_COL32(196, 170, 112, 0), alpha), Fade(IM_COL32(196, 170, 112, 190), alpha), Fade(IM_COL32(196, 170, 112, 190), alpha), Fade(IM_COL32(196, 170, 112, 0), alpha));
					dl->AddRectFilledMultiColor({ a.x + w * 0.5f, y - 0.6f * k }, { b.x, y + 0.6f * k }, Fade(IM_COL32(196, 170, 112, 190), alpha), Fade(IM_COL32(196, 170, 112, 0), alpha), Fade(IM_COL32(196, 170, 112, 0), alpha), Fade(IM_COL32(196, 170, 112, 190), alpha));
				}
				return;
			}
			{  // the modpack's look (Noah: black and a blue accent): black glass, a rune-blue border with a soft glow, a rune mark at each corner
				dl->AddRectFilledMultiColor(a, b, Fade(IM_COL32(10, 10, 12, 235), alpha), Fade(IM_COL32(10, 10, 12, 235), alpha), Fade(IM_COL32(2, 2, 3, 242), alpha), Fade(IM_COL32(2, 2, 3, 242), alpha));
				for (int g = 3; g >= 1; --g) {
					dl->AddRect({ a.x - g * k, a.y - g * k }, { b.x + g * k, b.y + g * k }, Fade(IM_COL32(196, 170, 112, 24), alpha), 3 * k, 0, 2.0f * k);
				}
				dl->AddRect(a, b, Fade(IM_COL32(150, 134, 98, 220), alpha), 2 * k, 0, 1.8f * k);
				const float t = 12 * k;
				for (auto [x, y, sx, sy] : { std::tuple{ a.x, a.y, 1.f, 1.f }, { b.x, a.y, -1.f, 1.f }, { a.x, b.y, 1.f, -1.f }, { b.x, b.y, -1.f, -1.f } }) {
					dl->AddLine({ x, y }, { x + sx * t, y }, Fade(IM_COL32(170, 215, 255, 255), alpha), 2 * k);
					dl->AddLine({ x, y }, { x, y + sy * t }, Fade(IM_COL32(170, 215, 255, 255), alpha), 2 * k);
					dl->AddLine({ x + sx * 4 * k, y + sy * 4 * k }, { x + sx * 8 * k, y + sy * 8 * k }, Fade(IM_COL32(170, 215, 255, 200), alpha), 1.5f * k);  // (a rune's stroke)
				}
				return;
			}
			if (g_frame) {
				const auto  tex = ImTextureID(reinterpret_cast<std::uintptr_t>(g_frame));
				const float c = std::min({ 40.0f * k, (b.x - a.x) * 0.5f, (b.y - a.y) * 0.5f });
				const float u = 80.0f / 256.0f;
				const float xs[4] = { a.x, a.x + c, b.x - c, b.x }, ys[4] = { a.y, a.y + c, b.y - c, b.y };
				const float us[4] = { 0, u, 1 - u, 1 };
				const ImU32 tint = Fade(IM_COL32(255, 255, 255, 255), alpha);
				for (int i = 0; i < 3; ++i) {
					for (int j = 0; j < 3; ++j) {
						dl->AddImage(tex, { xs[i], ys[j] }, { xs[i + 1], ys[j + 1] }, { us[i], us[j] }, { us[i + 1], us[j + 1] }, tint);
					}
				}
				return;
			}
			dl->AddRectFilledMultiColor(a, b, Fade(kGlass, alpha), Fade(kGlass, alpha), Fade(IM_COL32(4, 4, 6, 210), alpha), Fade(IM_COL32(4, 4, 6, 210), alpha));
			dl->AddRect(a, b, Fade(kGoldDim, alpha), 0, 0, 1.2f * k);
			const float t = 10 * k;
			for (auto [x, y, sx, sy] : { std::tuple{ a.x, a.y, 1.f, 1.f }, { b.x, a.y, -1.f, 1.f }, { a.x, b.y, 1.f, -1.f }, { b.x, b.y, -1.f, -1.f } }) {
				dl->AddLine({ x, y }, { x + sx * t, y }, Fade(kGold, alpha), 2 * k);
				dl->AddLine({ x, y }, { x, y + sy * t }, Fade(kGold, alpha), 2 * k);
			}
		}

		// Ornamental divider: line - diamond - line.
		void Divider(ImDrawList* dl, float cx, float y, float half, float k, float alpha = 1.0f)
		{
			if (Hud::kEdgeHud) {  // (Edge UI) a gold hairline fading out to both ends, a small diamond at its heart
				dl->AddRectFilledMultiColor({ cx - half, y - 0.6f * k }, { cx, y + 0.6f * k }, Fade(IM_COL32(196, 170, 112, 0), alpha), Fade(IM_COL32(196, 170, 112, 200), alpha), Fade(IM_COL32(196, 170, 112, 200), alpha), Fade(IM_COL32(196, 170, 112, 0), alpha));
				dl->AddRectFilledMultiColor({ cx, y - 0.6f * k }, { cx + half, y + 0.6f * k }, Fade(IM_COL32(196, 170, 112, 200), alpha), Fade(IM_COL32(196, 170, 112, 0), alpha), Fade(IM_COL32(196, 170, 112, 0), alpha), Fade(IM_COL32(196, 170, 112, 200), alpha));
				const float d = 3.2f * k;
				dl->AddQuadFilled({ cx, y - d }, { cx + d, y }, { cx, y + d }, { cx - d, y }, Fade(IM_COL32(222, 196, 132, 235), alpha));
				return;
			}
			if (g_divider) {
				const float h = std::max(14.0f * k, half * 48.0f / 512.0f);
				dl->AddImage(ImTextureID(reinterpret_cast<std::uintptr_t>(g_divider)), { cx - half, y - h / 2 }, { cx + half, y + h / 2 }, { 0, 0 }, { 1, 1 }, Fade(IM_COL32(255, 255, 255, 255), alpha));
				return;
			}
			dl->AddLine({ cx - half, y }, { cx - 8 * k, y }, Fade(kGoldDim, alpha), 1.2f * k);
			dl->AddLine({ cx + 8 * k, y }, { cx + half, y }, Fade(kGoldDim, alpha), 1.2f * k);
			dl->AddQuadFilled({ cx, y - 5 * k }, { cx + 5 * k, y }, { cx, y + 5 * k }, { cx - 5 * k, y }, Fade(kGold, alpha));
		}
#include "HudTally.inl"
#include "HudAltar.inl"

		// Slim stat bar with a lagging "ghost" that shows recent loss.
		// A red fire licking round a health bar's border: tier 1 (the specials) a low smoulder, 2 (elites) a steady
		// blaze, 3 (champions) tall tongues and embers, 4 (bosses) a roaring crown. a..z is the plate's box.
		void FlameBorder(ImDrawList* dl, ImVec2 a, ImVec2 z, int tier, float t, float alpha, float k)
		{
			if (tier <= 0 || alpha <= 0.01f) {
				return;
			}
			const float T = static_cast<float>(tier);
			const float w = z.x - a.x, hgt = z.y - a.y;
			const float reach = (3.0f + 2.6f * T) * k;          // how tall the tongues stand
			const float fps = 1.0f + 0.35f * T;
			const auto  nz = [](float x) { return 0.5f + 0.5f * std::sin(x) * std::cos(x * 0.73f + 1.3f); };
			const auto  col = [&](int r, int g, int b, float a0) { return IM_COL32(r, g, b, static_cast<int>(std::clamp(a0 * alpha, 0.0f, 1.0f) * 255)); };
			// the heat haze behind the plate
			for (int q = 3; q >= 1; --q) {
				const float g = q * (1.4f + 0.9f * T) * k;
				dl->AddRectFilled({ a.x - g, a.y - g * 1.3f }, { z.x + g, z.y + g * 0.6f }, col(200, 20, 10, (0.05f + 0.025f * T) * (1.0f + 0.25f * std::sin(t * 3.0f + q))), g + hgt * 0.5f);
			}
			// tongues along the top edge (outer dark red, inner orange, a hot yellow heart from the blaze up)
			const float step = std::max(3.0f * k, (7.5f - 0.9f * T) * k);
			const int   n = std::max(4, static_cast<int>(w / step));
			for (int layer = 0; layer < (tier >= 2 ? 3 : 2); ++layer) {
				const float lh = layer == 0 ? 1.0f : layer == 1 ? 0.62f : 0.34f;
				const ImU32 c = layer == 0 ? col(150, 12, 8, 0.55f + 0.08f * T) : layer == 1 ? col(235, 60, 18, 0.6f + 0.08f * T) : col(255, 190, 90, 0.55f + 0.1f * T);
				for (int i = 0; i <= n; ++i) {
					const float x = a.x + w * i / n + (layer == 1 ? step * 0.5f : 0.0f);
					if (x > z.x + 1) continue;
					const float ph = i * 1.917f + layer * 2.3f;
					const float fl = nz(ph + t * fps * 5.0f) * 0.75f + 0.25f * nz(ph * 1.7f - t * fps * 8.0f);
					const float h = reach * lh * (0.35f + 0.9f * fl);
					const float half = step * (0.55f + 0.1f * layer);
					const float sway = std::sin(t * 4.0f + ph) * step * 0.45f;
					dl->AddTriangleFilled({ x - half, a.y + 1.0f * k }, { x + sway, a.y - h }, { x + half, a.y + 1.0f * k }, c);
				}
			}
			// licks up the two ends, and a faint fringe under the bar
			for (int sd = 0; sd < 2; ++sd) {
				const float ex = sd == 0 ? a.x : z.x, dir = sd == 0 ? -1.0f : 1.0f;
				for (int j = 0; j < 2 + tier; ++j) {
					const float yy = z.y - hgt * (j + 0.5f) / (2 + tier);
					const float fl = nz(j * 2.1f + sd * 4.0f + t * fps * 6.0f);
					const float L = reach * (0.45f + 0.6f * fl);
					dl->AddTriangleFilled({ ex, yy + 2.0f * k }, { ex + dir * L * 0.55f, yy - L * 0.85f }, { ex, yy - 2.0f * k }, sd == 0 ? col(220, 40, 14, 0.55f) : col(220, 40, 14, 0.55f));
				}
			}
			dl->AddLine({ a.x, z.y + 0.5f * k }, { z.x, z.y + 0.5f * k }, col(255, 70, 30, 0.25f + 0.08f * T), 1.2f * k);
			// embers rising (champions and bosses)
			if (tier >= 3) {
				const int m = tier == 3 ? 7 : 14;
				for (int i = 0; i < m; ++i) {
					const float life = std::fmod(t * (0.7f + 0.13f * (i % 5)) + i * 0.618f, 1.0f);
					const float x = a.x + w * std::fmod(i * 0.381f + 0.13f * std::sin(t + i), 1.0f);
					const float y = a.y - reach * 0.4f - life * reach * 2.2f;
					dl->AddCircleFilled({ x + std::sin(t * 3.0f + i) * 3.0f * k, y }, (1.0f + 0.5f * (1 - life)) * k, col(255, 150 - static_cast<int>(90 * life), 60, (1.0f - life) * 0.9f), 6);
				}
			}
			// the border itself glows hot
			dl->AddRect({ a.x - 1.0f * k, a.y - 1.0f * k }, { z.x + 1.0f * k, z.y + 1.0f * k }, col(255, 80 + 20 * tier, 30, 0.35f + 0.1f * T * (0.8f + 0.2f * std::sin(t * 6.0f))), 2.0f * k, 0, (0.8f + 0.3f * T) * k);
		}

		void Bar(ImDrawList* dl, ImVec2 a, float w, float h, float frac, float ghost, ImU32 col, float k)
		{
			const ImVec2 b{ a.x + w, a.y + h };
			dl->AddRectFilled({ a.x - 2 * k, a.y - 2 * k }, { b.x + 2 * k, b.y + 2 * k }, IM_COL32(0, 0, 0, 150), 3 * k);
			dl->AddRectFilled(a, { a.x + w * std::clamp(ghost, 0.0f, 1.0f), b.y }, IM_COL32(255, 240, 200, 90), 2 * k);
			const ImU32 top = Fade(col, 1.0f), bot = Fade(IM_COL32((col & 0xFF) * 6 / 10, ((col >> 8) & 0xFF) * 6 / 10, ((col >> 16) & 0xFF) * 6 / 10, 255), 1.0f);
			dl->AddRectFilledMultiColor(a, { a.x + w * std::clamp(frac, 0.0f, 1.0f), b.y }, top, top, bot, bot);
			dl->AddRect({ a.x - 2 * k, a.y - 2 * k }, { b.x + 2 * k, b.y + 2 * k }, kGoldDim, 3 * k, 0, 1.0f * k);
		}

		// The compass, in the mod's iron and bronze: a chamfered plate across the top, rune ticks every 15 degrees,
		// the four winds (north in blood), and the marks of what lies around you - your rite (a burning diamond), the
		// shrines (a blue orb), cities, towns and dungeons, friends, and at night the dead (red, nearer = bigger).
		// The nearest mark at the middle shows its name and distance under the plate.
		void DrawCompass(ImDrawList* dl, const Hud::State& s, ImVec2 size, float k, float now)
		{
			const float W = 640 * k, H = 30 * k, cx = size.x * 0.5f, top = 38 * k, cy = top + H * 0.5f;
			const float span = 1.40f;  // radians each side of the middle
			const ImVec2 a{ cx - W / 2, top }, b{ cx + W / 2, top + H };
			const float e = H * 0.5f + 8 * k;
			const ImVec2 plate[6] = { { a.x - e, cy }, { a.x, a.y }, { b.x, a.y }, { b.x + e, cy }, { b.x, b.y }, { a.x, b.y } };
			dl->AddConvexPolyFilled(plate, 6, IM_COL32(4, 4, 6, 225));
			dl->AddRectFilledMultiColor(a, { b.x, cy }, IM_COL32(40, 80, 140, 30), IM_COL32(40, 80, 140, 30), IM_COL32(0, 0, 0, 0), IM_COL32(0, 0, 0, 0));
			dl->AddPolyline(plate, 6, Fade(kGold, 0.9f), ImDrawFlags_Closed, 1.4f * k);
			auto rel = [&](float ang) {
				float d = ang - s.heading;
				if (!std::isfinite(d)) d = 0.0f;
				while (d > RE::NI_PI) d -= 2 * RE::NI_PI;
				while (d < -RE::NI_PI) d += 2 * RE::NI_PI;
				return d;
			};
			auto xAt = [&](float d) { return cx + d / span * (W / 2 - 14 * k); };
			auto edgeFade = [&](float d) { return std::clamp((span - std::abs(d)) / 0.25f, 0.0f, 1.0f); };
			dl->PushClipRect({ a.x, a.y - 30 * k }, { b.x, b.y + 4 * k }, true);
			// ticks and winds
			for (int i = 0; i < 24; ++i) {
				const float ang = i * RE::NI_PI / 12, d = rel(ang);
				if (std::abs(d) > span) continue;
				const float x = xAt(d), f = edgeFade(d);
				if (i % 6 == 0) {
					static const char* kW[4] = { "N", "E", "S", "W" };
					const ImU32 c = i == 0 ? IM_COL32(220, 50, 40, 255) : kParch;
					TxtC(dl, g_title, 20 * k, x, cy - 11 * k, Fade(c, f), kW[i / 6], i == 0 ? 2 * k : 0, IM_COL32(255, 40, 20, 255));
				} else {   // (Nov 29: N, S, E, W only - the in-betweens are ticks)  // a rune tick
					dl->AddLine({ x, b.y - 8 * k }, { x, b.y - 3 * k }, Fade(kGold, 0.6f * f), 1.2f * k);
					dl->AddLine({ x - 2 * k, b.y - 6 * k }, { x + 2 * k, b.y - 6 * k }, Fade(kGold, 0.4f * f), 1.0f * k);
				}
			}
			// the marks: places first (under), then the living things, the rite on top
			std::vector<const Hud::State::CompassMark*> order;
			for (const auto& m : s.compass) order.push_back(&m);
			std::sort(order.begin(), order.end(), [](auto x, auto y) {
				auto rank = [](int kd) { return kd >= 3 && kd <= 6 ? 0 : kd == 8 || kd == 9 ? 1 : kd == 7 ? 2 : kd == 2 ? 3 : 4; };
				return rank(x->kind) != rank(y->kind) ? rank(x->kind) < rank(y->kind) : x->dist > y->dist;
			});
			const Hud::State::CompassMark* centre = nullptr;
			float best = 0.09f;
			for (const auto* m : order) {
				const float d = rel(m->ang);
				if (std::abs(d) > span) continue;
				const float  x = xAt(d), f = edgeFade(d);
				const ImVec2 c{ x, cy + 1 * k };
				const float  nr = std::clamp(1.0f - m->dist / 6000.0f, 0.0f, 1.0f);
				// the map's places: the world map's own icon for each (Noah: the compass should match the map)
				if (m->kind >= 3 && m->kind <= 6 && g_mapIcons && m->icon > 0 && m->icon < 64) {
					const float  r = (m->kind == 3 ? 12.0f : m->kind == 4 ? 10.0f : 8.5f) * k;
					const ImVec2 uv0{ (m->icon % 8) / 8.0f, (m->icon / 8) / 8.0f }, uv1{ uv0.x + 0.125f, uv0.y + 0.125f };
					const int    a8 = static_cast<int>(255 * f * (m->known ? 1.0f : 0.55f));
					dl->AddImage(ImTextureID(reinterpret_cast<std::uintptr_t>(g_mapIcons)), { c.x - r + 1 * k, c.y - r + 1 * k }, { c.x + r + 1 * k, c.y + r + 1 * k }, uv0, uv1, IM_COL32(0, 0, 0, a8 * 3 / 4));
					dl->AddImage(ImTextureID(reinterpret_cast<std::uintptr_t>(g_mapIcons)), { c.x - r, c.y - r }, { c.x + r, c.y + r }, uv0, uv1, m->kind == 3 ? IM_COL32(255, 236, 196, a8) : IM_COL32(236, 232, 224, a8));
				} else switch (m->kind) {
				case 1: {  // the rite: a burning diamond
					const float r = 9 * k, pu = 0.75f + 0.25f * std::sin(now * 3.0f);
					for (int i = 3; i >= 1; --i) {
						const float g = r * (1.0f + 0.4f * i);
						dl->AddQuadFilled({ c.x, c.y - g }, { c.x + g * 0.7f, c.y }, { c.x, c.y + g }, { c.x - g * 0.7f, c.y }, Fade(IM_COL32(236, 168, 72, 255), 0.08f * pu * f));
					}
					dl->AddQuadFilled({ c.x, c.y - r }, { c.x + r * 0.7f, c.y }, { c.x, c.y + r }, { c.x - r * 0.7f, c.y }, Fade(IM_COL32(20, 12, 8, 240), f));
					dl->AddQuad({ c.x, c.y - r }, { c.x + r * 0.7f, c.y }, { c.x, c.y + r }, { c.x - r * 0.7f, c.y }, Fade(IM_COL32(236, 168, 72, 255), f), 1.8f * k);
					const float q = r * 0.42f;
					dl->AddQuadFilled({ c.x, c.y - q }, { c.x + q * 0.7f, c.y }, { c.x, c.y + q }, { c.x - q * 0.7f, c.y }, Fade(IM_COL32(255, 214, 130, 255), pu * f));
					break;
				}
				case 2: {  // a shrine: the orb in its ring - an Echo Altar's dark green while cursed, its deep blue once freed
					const float r = 6.5f * k, pu = 0.5f + 0.5f * std::sin(now * 1.6f);
					const bool  g = m->tint == 1;
					dl->AddCircleFilled(c, r * 2.0f, g ? IM_COL32(50, 170, 80, static_cast<int>((30 + 30 * pu) * f)) : IM_COL32(60, 120, 255, static_cast<int>((30 + 30 * pu) * f)), 20);
					dl->AddCircle(c, r * 1.45f, Fade(g ? IM_COL32(110, 220, 130, 255) : IM_COL32(120, 175, 255, 255), 0.8f * f), 20, 1.2f * k);
					dl->AddCircleFilled(c, r, Fade(g ? IM_COL32(70, 190, 100, 255) : m->tint == 2 ? IM_COL32(70, 130, 255, 255) : IM_COL32(150, 210, 255, 255), f), 20);
					dl->AddCircleFilled({ c.x - r * 0.3f, c.y - r * 0.3f }, r * 0.35f, Fade(IM_COL32(240, 250, 255, 255), f), 10);
					break;
				}
				case 3: {  // a city: a bronze keep
					const float w = 7 * k, h = 9 * k;
					dl->AddRectFilled({ c.x - w, c.y - h * 0.4f }, { c.x + w, c.y + h }, Fade(IM_COL32(20, 16, 12, 230), f));
					dl->AddRect({ c.x - w, c.y - h * 0.4f }, { c.x + w, c.y + h }, Fade(kGold, f), 0, 0, 1.2f * k);
					for (int t = -1; t <= 1; ++t) {
						dl->AddRectFilled({ c.x + t * w * 0.7f - w * 0.22f, c.y - h }, { c.x + t * w * 0.7f + w * 0.22f, c.y - h * 0.4f }, Fade(kGold, f));
					}
					break;
				}
				case 4: {  // a town: a roof
					const float w = 6 * k;
					dl->AddTriangleFilled({ c.x - w, c.y }, { c.x, c.y - w }, { c.x + w, c.y }, Fade(kGold, 0.9f * f));
					dl->AddRectFilled({ c.x - w * 0.7f, c.y }, { c.x + w * 0.7f, c.y + w * 0.8f }, Fade(IM_COL32(150, 120, 80, 255), 0.9f * f));
					break;
				}
				case 5: {  // a dungeon: a dark arch
					const float w = 6 * k;
					dl->PathArcTo({ c.x, c.y }, w, RE::NI_PI, 2 * RE::NI_PI, 10);
					dl->PathLineTo({ c.x + w, c.y + w });
					dl->PathLineTo({ c.x - w, c.y + w });
					dl->PathFillConvex(Fade(IM_COL32(30, 24, 22, 230), f));
					dl->PathArcTo({ c.x, c.y }, w, RE::NI_PI, 2 * RE::NI_PI, 10);
					dl->PathStroke(Fade(IM_COL32(180, 150, 110, 255), f), 0, 1.3f * k);
					break;
				}
				case 6:  // any other place: a small rune
					dl->AddQuadFilled({ c.x, c.y - 4 * k }, { c.x + 3 * k, c.y }, { c.x, c.y + 4 * k }, { c.x - 3 * k, c.y }, Fade(kGoldDim, f));
					break;
				case 7: {  // a friend: a green shield
					const float w = 6 * k;
					const ImVec2 sh[5] = { { c.x - w, c.y - w }, { c.x + w, c.y - w }, { c.x + w, c.y + w * 0.2f }, { c.x, c.y + w * 1.2f }, { c.x - w, c.y + w * 0.2f } };
					dl->AddConvexPolyFilled(sh, 5, Fade(IM_COL32(90, 200, 110, 255), f));
					dl->AddPolyline(sh, 5, Fade(IM_COL32(220, 255, 220, 255), f), ImDrawFlags_Closed, 1.2f * k);
					break;
				}
				case 8:  // the dead: red, nearer = bigger and brighter
					dl->AddCircleFilled(c, (2.0f + 3.0f * nr) * k, Fade(IM_COL32(220, 40, 30, 255), (0.45f + 0.55f * nr) * f), 10);
					break;
				case 9: {  // a boss or champion: a red skull
					const float r = 7 * k, pu = 0.6f + 0.4f * std::sin(now * 5.0f);
					dl->AddCircleFilled(c, r * 1.8f, IM_COL32(255, 40, 20, static_cast<int>(50 * pu * f)), 16);
					dl->AddCircleFilled({ c.x, c.y - r * 0.2f }, r, Fade(IM_COL32(230, 60, 40, 255), f), 16);
					dl->AddRectFilled({ c.x - r * 0.55f, c.y + r * 0.4f }, { c.x + r * 0.55f, c.y + r }, Fade(IM_COL32(230, 60, 40, 255), f));
					dl->AddCircleFilled({ c.x - r * 0.38f, c.y - r * 0.25f }, r * 0.25f, Fade(IM_COL32(10, 4, 4, 255), f), 8);
					dl->AddCircleFilled({ c.x + r * 0.38f, c.y - r * 0.25f }, r * 0.25f, Fade(IM_COL32(10, 4, 4, 255), f), 8);
					break;
				}
				}
				if (std::abs(d) < best && m->kind != 8 && !m->label.empty()) {
					best = std::abs(d), centre = m;
				}
			}
			dl->PopClipRect();
			if (centre) {
				const int m = static_cast<int>(centre->dist * 0.01428f);
				const std::string t = centre->label + "   " + std::to_string(m) + " m";
				TxtC(dl, g_body, 15 * k, cx, b.y + 6 * k, IM_COL32(236, 222, 190, 235), t, 1.5f * k, IM_COL32(0, 0, 0, 255));
			}
			// (Noah: a 12-hour clock, easier to read) the time of day at the compass's right end
			if (auto* cal = RE::Calendar::GetSingleton(); cal && cal->gameHour) {
				const float h = std::fmod(cal->gameHour->value, 24.0f);
				int         hh = static_cast<int>(h), mm = static_cast<int>((h - hh) * 60.0f);
				const bool  pm = hh >= 12;
				hh %= 12;
				if (hh == 0) hh = 12;
				const std::string t = fmt::format("{}:{:02} {}", hh, mm, pm ? "PM" : "AM");
				Txt(dl, g_title, 17 * k, { b.x + e + 10 * k, cy - 10 * k }, IM_COL32(236, 222, 190, 230), t, 1.5f * k, IM_COL32(0, 0, 0, 255));
			}
		}

		ImVec2 Cursor(ImVec2);
		void   DrawPingCursor(ImDrawList* a_dl, ImVec2 a_tip, float k, float a_now, bool a_always);
		// (the classes overhaul) the class picker: four cards across the screen, the chosen one lit in its colour
		void DrawClassPicker(ImDrawList* dl, ImVec2 size, float k, float now)
		{
			k = std::min(k, size.x / 1760.0f);   // (a narrower screen: every card still on it)
			LoadStone();
			ImFont* const g_title = StoneUi::T();   // (Dec 24: the altar's stone look - silver Cinzel, each class in its own colour)
			constexpr ImU32 kParch = IM_COL32(230, 235, 240, 255);
			struct Card { const char* name; const char* lore; ImU32 col; const char* tag; const char* arms; const char* grow; const char* kit; };
			// (Noah, 2026-11-21: "update the wording of the class descriptions and have the text centered and match the UI theme text font
			// design" - the drafts approved) a motto, then what it fights with, how it grows, what it starts with
			static const Card kCards[4] = {
				// (Noah, Dec 14: "the class cards need to be updated ... the necromancer class still says summoner")
				{ "NECROMANCER", "Conjurer of the College of Winterhold", IM_COL32(170, 120, 255, 255), "Never fight alone.",
				  "The Necromancer's Scythe - it marks the living dead and tears out their souls - and the dead you raise to fight for you",
				  "Each freed city opens new undead; 1 in 10 of the dead you kill rises to fight for you for 15 s",
				  "Necromancer's Scythe \xC2\xB7 Spectral Wolves \xC2\xB7 Necromancer Set" },
				{ "BATTLE-MAGE", "Battle-mage of the College of Winterhold", IM_COL32(255, 120, 60, 255), "Unmake the dead with the elements.",
				  "Six spells of fire, frost, lightning, arcane, sunlight and void, and the Carian Wand",
				  "Freed cities open a new spell each; every spell and the wand climb to Legendary",
				  "Fireball \xC2\xB7 Carian Wand \xC2\xB7 Battle-mage Set" },
				{ "ALCHEMIST", "A wanderer of the Drifter's road", IM_COL32(150, 230, 90, 255), "Every cut carries a poison.",
				  "A rogue's acid sickle, six blade poisons cast onto it, and the Catalyst Wand",
				  "Freed cities open a new poison each; every debuff you lay lasts longer - up to 10 s with the Alchemist Set",
				  "Herbalist's Sickle \xC2\xB7 Bleed \xC2\xB7 Alchemist Set" },
				{ "DOOMCALLER", "A voice out of the dark", IM_COL32(190, 215, 240, 255), "A greatsword, and shouts of living shadow.",
				  "A blade of black stone, six shouts - thorns, wings, ravens, nightfall, the Maw and your own shadow - and the Dragon Slayer",
				  "Freed cities open a new shout each; every kill of the sword brings them back sooner",
				  "Word-Wall Blade \xC2\xB7 Creeping Dark \xC2\xB7 Doomcaller Set" } };
			// (Noah: "the background for each class a photo of a character from the modded loading screens ... the selected box
			// to grow bigger when hovering over it and hide the text unless it's being hovered ... smooth like the echo alter
			// nav animations") each card wears a Lore-Based Loading Screens painting (read from the player's own install, never
			// shipped): the Conjurer, the Destruction mage's fire orb, the Alchemist, the Battlemage. The card in focus - under
			// the mouse, or chosen by keys / pad - eases wider and taller, its words fading in over a darkened foot; the others
			// ease back to the painting and their name
			// (Noah, Dec 18: "I want to give my mod new menu music and new class pictures ... 11 lab pictures for each one that fit the
			// class and what they use in class" - his pick "Hero in action", his own ElevenLabs pictures, references/classart/) our own
			// paintings now, shipped with the mod (16:9, 2560 x 1440): Lore-Based Loading Screens is no longer needed for them
			static constexpr const wchar_t* kPic[4] = { L"Data\\Interface\\CurseOfAlduin\\class_necromancer.jpg", L"Data\\Interface\\CurseOfAlduin\\class_battlemage.jpg",
				L"Data\\Interface\\CurseOfAlduin\\class_alchemist.jpg", L"Data\\Interface\\CurseOfAlduin\\class_doomcaller.jpg" };
			static constexpr float kFocusX[4] = { 0.55f, 0.48f, 0.50f, 0.55f };   // where in each painting its figure stands
			static ID3D11ShaderResourceView* pic[4]{};
			static bool tried = false;
			if (!tried && g_device) {
				tried = true;
				for (int i = 0; i < 4; ++i) {
					if (FAILED(DirectX::CreateWICTextureFromFile(g_device, g_context, kPic[i], nullptr, &pic[i]))) pic[i] = nullptr;
					logger::info("hud: class card {} painting {}", i, pic[i] ? "loaded" : "missing - a plain card");
				}
			}
			dl->AddRectFilled({ 0, 0 }, size, IM_COL32(3, 4, 5, 222));
			TxtC(dl, g_title, 46 * k, size.x * 0.5f, size.y * 0.09f, kParch, Classes::Switching() ? "CHANGE YOUR PATH" : "CHOOSE YOUR PATH", 3 * k, Fade(IM_COL32(92, 240, 128, 255), 0.5f));
			const std::string sub = Classes::Switching() ? "Switching costs " + Num(Classes::SwitchCost()) + " Cursed Essence. Your gear and spells stay with you."
			                                             : "Each player picks their own path. Duplicates are allowed.";
			TxtC(dl, g_body, 20 * k, size.x * 0.5f, size.y * 0.09f + 58 * k, IM_COL32(196, 203, 212, 240), sub);
			const float cwS = 336 * k, cwB = 520 * k, gap = 50 * k, chS = 520 * k, chB = 620 * k;
			const float total = cwS * 3 + cwB + gap * 3;
			const float x0 = size.x * 0.5f - total * 0.5f, cy0 = size.y * 0.5f + 74 * k;
			const int   cur = Classes::Get();
			static ImVec2 lastMouse{ -1, -1 };
			static float  ease[4] = { 0, 0, 0, 0 };
			static float  shownAt = -100.0f;
			if (now - shownAt > 0.5f) for (int i = 0; i < 4; ++i) ease[i] = i == Classes::Selected() ? 1.0f : 0.0f;   // (just opened: no slide in)
			shownAt = now;
			const ImVec2 m = Cursor(size);
			const bool   moved = lastMouse.x >= 0 && m.x >= 0 && std::abs(m.x - lastMouse.x) + std::abs(m.y - lastMouse.y) > 0.5f;
			lastMouse = m;
			const float dt = std::clamp(ImGui::GetIO().DeltaTime, 0.0f, 0.1f);
			// the layout from the eased weights, so the cards never jump: they slide as the focus moves
			float wsum = 0;
			for (const float e : ease) wsum += e;
			const float norm = 1.0f / std::max(1.0f, wsum);
			float xs[5];
			xs[0] = x0 + (cwB - cwS) * std::max(0.0f, 1.0f - wsum) * 0.5f;
			for (int i = 0; i < 4; ++i) xs[i + 1] = xs[i] + cwS + (cwB - cwS) * ease[i] * norm + gap;
			// the mouse: the card under it takes the focus (keys and pad move it too)
			if (moved && !g_padLast) {
				for (int i = 0; i < 4; ++i) {
					const float h = chS + (chB - chS) * ease[i] * norm;
					if (m.x >= xs[i] && m.x <= xs[i + 1] - gap && m.y >= cy0 - h * 0.5f && m.y <= cy0 + h * 0.5f) Classes::Hover(i);
				}
			}
			const int   sel = Classes::Selected();
			const float rate = 1.0f - std::exp(-dt * 11.0f);   // (the altar's own easing pace)
			for (int i = 0; i < 4; ++i) ease[i] += ((i == sel ? 1.0f : 0.0f) - ease[i]) * rate;
			for (int i = 0; i < 4; ++i) {
				const Card&  c = kCards[i];
				const float  e = std::clamp(ease[i] * norm, 0.0f, 1.0f), eo = EaseOut(e);
				const float  w = xs[i + 1] - xs[i] - gap, ch = chS + (chB - chS) * e;
				const ImVec2 a{ xs[i], cy0 - ch * 0.5f }, b{ a.x + w, a.y + ch };
				StoneCard(dl, { a.x - 14 * k, a.y - 14 * k }, { b.x + 14 * k, b.y + 14 * k }, k, e > 0.5f, 1.0f, c.col, 34.0f);   // (its frame of the altar's stone, the groove lit in the class's colour)
				if (pic[i]) {   // the painting (16:9, its whole height), cropped to the card round its figure
					const float v0 = 0.0f, v1 = 1.0f, picAsp = 16.0f / 9.0f, asp = w / ch;
					const float uw = std::min(1.0f, asp / picAsp);
					const float u0 = std::clamp(kFocusX[i] - uw * 0.5f, 0.0f, 1.0f - uw);
					const int   lit = static_cast<int>(140 + 115 * eo);
					dl->AddImage(ImTextureID(reinterpret_cast<std::uintptr_t>(pic[i])), a, b, { u0, v0 }, { u0 + uw, v1 }, IM_COL32(lit, lit, lit, 255));
					// the foot darkened under the words (deeper as they fade in); the top shaded for the name
					// (a shade that is solid under the words, so they read over the brightest painting)
					const float fy = a.y + ch * (0.70f - 0.40f * eo), fy2 = a.y + ch * (1.0f - 0.46f * eo);
					const int   fa = static_cast<int>(150 + 90 * eo);
					dl->AddRectFilledMultiColor({ a.x, fy }, { b.x, fy2 }, IM_COL32(6, 5, 5, 0), IM_COL32(6, 5, 5, 0), IM_COL32(6, 5, 5, fa), IM_COL32(6, 5, 5, fa));
					if (fy2 < b.y) dl->AddRectFilled({ a.x, fy2 }, b, IM_COL32(6, 5, 5, fa));
					dl->AddRectFilledMultiColor(a, { b.x, a.y + 110 * k }, IM_COL32(6, 5, 5, 200), IM_COL32(6, 5, 5, 200), IM_COL32(6, 5, 5, 0), IM_COL32(6, 5, 5, 0));
					StoneRim(dl, a, b, k, c.col, e);
				}
				const float cx = (a.x + b.x) * 0.5f;
				// always: its number and name (every card still told apart); the rest only on the card in focus
				StoneTag(dl, { cx, a.y - 7 * k }, k, std::to_string(i + 1), c.col, e);
				// (Noah, Nov 27 workshop: "keep this screen as it is ... but make the text gold like in this preview") Ember Tally's gold
				TxtC(dl, g_title, (28 + 6 * eo) * k, cx, a.y + 32 * k, kParch, c.name, 2.5f * k * eo, Fade(c.col, 0.7f));
				if (const float ta = std::clamp((eo - 0.35f) / 0.65f, 0.0f, 1.0f); ta > 0.01f) {   // (the words wait for the card to open)
					// (Noah: "when moving from one class to another the text looks weird like it expands with more text for a split
					// second") the words are laid out once at the open card's width and never re-wrapped as it grows or shrinks -
					// only clipped to the card while it is still opening
					const float tw = cwB - 56 * k;
					dl->PushClipRect(a, b, true);
					// (Noah, 2026-11-21) every line centred on the card: words wrapped at the open card's width, each line centred
					const auto wrapC = [&](ImFont* f, float px, float lh, float y0, ImU32 col, const std::string& t, bool draw) {
						std::vector<std::string> lines;
						std::string cur, word;
						const auto flush = [&] { if (!cur.empty()) lines.push_back(cur), cur.clear(); };
						for (std::size_t q = 0; q <= t.size(); ++q) {
							if (q == t.size() || t[q] == ' ') {
								const std::string tryLine = cur.empty() ? word : cur + " " + word;
								if (!cur.empty() && Measure(f, px, tryLine).x > tw) flush(), cur = word;
								else cur = tryLine;
								word.clear();
							} else {
								word += t[q];
							}
						}
						flush();
						if (draw) for (std::size_t q = 0; q < lines.size(); ++q) TxtC(dl, f, px, cx, y0 + q * lh, col, lines[q]);
						return static_cast<float>(lines.size()) * lh;
					};
					const float hPx = 15 * k, bPx = 18 * k, bLh = 23 * k, mPx = 21 * k;
					// its height first, so the block sits on the card's foot
					float total = mPx + 22 * k;
					for (const char* t : { c.arms, c.grow, c.kit }) total += hPx + 8 * k + wrapC(g_body, bPx, bLh, 0, 0, t, false) + 14 * k;
					float y = b.y - 20 * k - total + (1.0f - ta) * 18 * k;   // (the words rise into place as they fade in)
					TxtC(dl, g_body, 17 * k, cx, a.y + 76 * k, Fade(StoneLift(c.col), ta), c.lore);
					// the motto: a short gold rule over it, the title face
					dl->AddRectFilledMultiColor({ cx - 70 * k, y - 8 * k }, { cx, y - 6.8f * k }, Fade(c.col, 0), Fade(c.col, ta), Fade(c.col, ta), Fade(c.col, 0));
					dl->AddRectFilledMultiColor({ cx, y - 8 * k }, { cx + 70 * k, y - 6.8f * k }, Fade(c.col, ta), Fade(c.col, 0), Fade(c.col, 0), Fade(c.col, ta));
					TxtC(dl, g_title, mPx, cx, y, Fade(kParch, ta), c.tag, 1.5f * k * ta, Fade(c.col, 0.5f * ta));
					y += mPx + 22 * k;
					const auto sec = [&](const char* h, const char* t) {
						// the heading in the title face, gold, with a fine rule either side
						const float hw = Measure(g_title, hPx, h).x;
						const float ry = y + hPx * 0.55f;
						dl->AddRectFilledMultiColor({ cx - hw * 0.5f - 46 * k, ry }, { cx - hw * 0.5f - 8 * k, ry + 1.0f * k }, Fade(c.col, 0), Fade(c.col, 0.8f * ta), Fade(c.col, 0.8f * ta), Fade(c.col, 0));
						dl->AddRectFilledMultiColor({ cx + hw * 0.5f + 8 * k, ry }, { cx + hw * 0.5f + 46 * k, ry + 1.0f * k }, Fade(c.col, 0.8f * ta), Fade(c.col, 0), Fade(c.col, 0), Fade(c.col, 0.8f * ta));
						TxtC(dl, g_title, hPx, cx, y, Fade(kParch, ta), h);
						y += hPx + 8 * k;
						y += wrapC(g_body, bPx, bLh, y, Fade(IM_COL32(210, 217, 225, 250), ta), t, true) + 14 * k;
					};
					sec("FIGHTS WITH", c.arms);
					sec("GROWS BY", c.grow);
					sec("STARTS WITH", c.kit);
					dl->PopClipRect();
				}
				if (i == cur) TxtC(dl, g_title, 13 * k, cx, a.y + 74 * k + (eo > 0.35f ? 28 * k : 0.0f), IM_COL32(230, 235, 240, 255), "YOUR CLASS");
			}
			if (!g_padLast && m.x >= 0) DrawPingCursor(dl, m, k, now, false);
			// (Noah: "remove the control directions under the classes") no key hints under the cards
		}


		// (Noah, 2026-11-23: "the option to choose who my companion is and survival mode yes or no after Helgen when a new player
		// loads in") a new character's setup, after the creator at Riverwood: two cards a step, like the class picker's - who
		// brought you out of Helgen (Ralof and the Stormcloaks, or Hadvar and the Imperial Legion), then Skyrim's Survival Mode
		void DrawSetup(ImDrawList* dl, ImVec2 size, float k, float now)
		{
			k = std::min(k, size.x / 1620.0f);   // (a narrower screen: every card still on it)
			LoadStone();
			ImFont* const g_title = StoneUi::T();   // (Dec 24: the altar's stone look, as the class picker)
			constexpr ImU32 kParch = IM_COL32(230, 235, 240, 255), kGold = IM_COL32(92, 240, 128, 255);
			struct Card { const char* name; const char* side; ImU32 col; const char* line; const wchar_t* pic; float fx; };
			static const Card kCards[2][2] = {
				{ { "RALOF", "THE STORMCLOAKS", IM_COL32(110, 150, 235, 255), "His sister Gerdur takes you in at Riverwood's lumber mill.",
					L"Data\\Interface\\CurseOfAlduin\\setup_stormcloak.jpg", 0.44f },
				  { "HADVAR", "THE IMPERIAL LEGION", IM_COL32(220, 80, 64, 255), "His uncle Alvor, Riverwood's smith, takes you in.",
					L"Data\\Interface\\CurseOfAlduin\\setup_legion.jpg", 0.56f } },
				{ { "YES", "SURVIVAL MODE", IM_COL32(150, 205, 235, 255), "Hunger, cold and fatigue. No fast travel, a lighter pack, and you sleep to level up.",
					L"Data\\Interface\\CurseOfAlduin\\setup_survival.jpg", 0.34f },
				  { "NO", "SKYRIM AS USUAL", IM_COL32(222, 190, 120, 255), "No hunger, cold or fatigue. Fast travel and your full carry weight.",
					L"Data\\Interface\\CurseOfAlduin\\setup_riverwood.jpg", 0.50f } } };
			static ID3D11ShaderResourceView* pic[2][2]{};
			static bool tried = false;
			if (!tried && g_device) {
				tried = true;
				for (int st = 0; st < 2; ++st)
					for (int i = 0; i < 2; ++i)
						if (FAILED(DirectX::CreateWICTextureFromFile(g_device, g_context, kCards[st][i].pic, nullptr, &pic[st][i]))) pic[st][i] = nullptr;
			}
			const int   step = std::clamp(Intro::SetupStep(), 0, 1);
			static int   lastStep = -1;
			static float shownAt = -100.0f, stepAt = 0.0f, ease[2] = { 0, 0 };
			if (now - shownAt > 0.5f) stepAt = now, lastStep = -1;   // (just opened)
			shownAt = now;
			if (step != lastStep) {
				lastStep = step, stepAt = now;
				for (int i = 0; i < 2; ++i) ease[i] = i == Intro::SetupSel() ? 1.0f : 0.0f;
			}
			const float in = EaseOut(std::clamp((now - stepAt) / 0.45f, 0.0f, 1.0f));
			// (Skyrim's own quest line - "Talk to the Jarl of Whiterun" - showed through the veil: a little deeper)
			dl->AddRectFilled({ 0, 0 }, size, IM_COL32(4, 4, 8, static_cast<int>(244 * (step == 0 ? in : 1.0f))));
			TxtC(dl, g_body, 15 * k, size.x * 0.5f, size.y * 0.12f - 34 * k, Fade(kGold, 0.8f * in), step == 0 ? "1  /  2" : "2  /  2");
			TxtC(dl, g_title, 42 * k, size.x * 0.5f, size.y * 0.12f, Fade(kParch, in), step == 0 ? "WHO BROUGHT YOU OUT OF HELGEN?" : "SURVIVAL MODE", 3 * k, Fade(kGold, 0.6f * in));
			TxtC(dl, g_body, 20 * k, size.x * 0.5f, size.y * 0.12f + 58 * k, Fade(IM_COL32(196, 203, 212, 240), in),
				step == 0 ? "Your friend from the escape waits in Riverwood. Either side can still be joined later."
				          : "Skyrim's own Survival Mode. You can switch it on or off any time in Settings.");
			const float cwS = 660 * k, cwB = 790 * k, gap = 56 * k, chS = 480 * k, chB = 570 * k;
			const float x0 = size.x * 0.5f - (cwS + cwB + gap) * 0.5f, cy0 = size.y * 0.5f + 60 * k + (1.0f - in) * 20 * k;
			const ImVec2 m = Cursor(size);
			static ImVec2 lastMouse{ -1, -1 };
			const bool moved = lastMouse.x >= 0 && m.x >= 0 && std::abs(m.x - lastMouse.x) + std::abs(m.y - lastMouse.y) > 0.5f;
			lastMouse = m;
			const float dt = std::clamp(ImGui::GetIO().DeltaTime, 0.0f, 0.1f);
			float xs[3];
			xs[0] = x0;
			for (int i = 0; i < 2; ++i) xs[i + 1] = xs[i] + cwS + (cwB - cwS) * ease[i] + gap;
			int over = -1;
			if (!g_padLast && m.x >= 0) {
				for (int i = 0; i < 2; ++i) {
					const float h = chS + (chB - chS) * ease[i];
					if (m.x >= xs[i] && m.x <= xs[i + 1] - gap && m.y >= cy0 - h * 0.5f && m.y <= cy0 + h * 0.5f) over = i;
				}
			}
			Intro::SetupHover(over, moved && !g_padLast);
			const int   sel = Intro::SetupSel();
			const float rate = 1.0f - std::exp(-dt * 11.0f);
			for (int i = 0; i < 2; ++i) ease[i] += ((i == sel ? 1.0f : 0.0f) - ease[i]) * rate;
			for (int i = 0; i < 2; ++i) {
				const Card&  c = kCards[step][i];
				const float  e = std::clamp(ease[i], 0.0f, 1.0f), eo = EaseOut(e);
				const float  w = xs[i + 1] - xs[i] - gap, ch = chS + (chB - chS) * e;
				const ImVec2 a{ xs[i], cy0 - ch * 0.5f }, b{ a.x + w, a.y + ch };
				StoneCard(dl, { a.x - 14 * k, a.y - 14 * k }, { b.x + 14 * k, b.y + 14 * k }, k, e > 0.5f, in, c.col, 34.0f);
				if (auto* tex = pic[step][i]) {   // (Dec 20: his own 16:9 pictures, references/cards/setup_*.png - cropped round its figure)
					const float v0 = 0.0f, v1 = 1.0f, picAsp = 16.0f / 9.0f, asp = w / ch;
					const float uw = std::min(1.0f, asp / picAsp);
					const float u0 = std::clamp(c.fx - uw * 0.5f, 0.0f, 1.0f - uw);
					const int   lit = static_cast<int>(120 + 135 * eo);
					dl->AddImage(ImTextureID(reinterpret_cast<std::uintptr_t>(tex)), a, b, { u0, v0 }, { u0 + uw, v1 }, IM_COL32(lit, lit, lit, static_cast<int>(255 * in)));
				}
				// the foot darkened under the words, the top shaded for the name
				dl->AddRectFilledMultiColor({ a.x, a.y + ch * 0.42f }, { b.x, a.y + ch * 0.70f }, IM_COL32(6, 5, 5, 0), IM_COL32(6, 5, 5, 0), Fade(IM_COL32(6, 5, 5, 225), in), Fade(IM_COL32(6, 5, 5, 225), in));
				dl->AddRectFilled({ a.x, a.y + ch * 0.70f }, b, Fade(IM_COL32(6, 5, 5, 225), in));
				StoneRim(dl, a, b, k, c.col, e, in);
				const float cx = (a.x + b.x) * 0.5f;
				StoneTag(dl, { cx, a.y - 7 * k }, k, std::to_string(i + 1), c.col, e, in);
				// the line, wrapped and centred on the card's foot
				{
					const float tw = w - 60 * k, px = 20 * k, lh = 26 * k;
					std::vector<std::string> lines;
					std::string cur, word;
					const std::string t = c.line;
					for (std::size_t q = 0; q <= t.size(); ++q) {
						if (q == t.size() || t[q] == ' ') {
							const std::string tryLine = cur.empty() ? word : cur + " " + word;
							if (!cur.empty() && Measure(g_body, px, tryLine).x > tw) lines.push_back(cur), cur = word;
							else cur = tryLine;
							word.clear();
						} else {
							word += t[q];
						}
					}
					if (!cur.empty()) lines.push_back(cur);
					float y = b.y - 30 * k - lh * static_cast<float>(lines.size());
					// (Dec 24: the name and its side stand over the line, so no name lies across a face)
					TxtC(dl, g_title, (34 + 4 * eo) * k, cx, y - 100 * k, Fade(kParch, in), c.name, 2.5f * k * eo, Fade(c.col, 0.8f * in));
					TxtC(dl, g_title, 16 * k, cx, y - 50 * k, Fade(StoneLift(c.col), (0.75f + 0.25f * eo) * in), c.side);
					dl->AddRectFilledMultiColor({ cx - 70 * k, y - 16 * k }, { cx, y - 14.8f * k }, Fade(c.col, 0), Fade(c.col, (0.4f + 0.6f * eo) * in), Fade(c.col, (0.4f + 0.6f * eo) * in), Fade(c.col, 0));
					dl->AddRectFilledMultiColor({ cx, y - 16 * k }, { cx + 70 * k, y - 14.8f * k }, Fade(c.col, (0.4f + 0.6f * eo) * in), Fade(c.col, 0), Fade(c.col, 0), Fade(c.col, (0.4f + 0.6f * eo) * in));
					for (const auto& l : lines) {
						TxtC(dl, g_body, px, cx, y, Fade(IM_COL32(210, 217, 225, 250), (0.7f + 0.3f * eo) * in), l);
						y += lh;
					}
				}
			}
			if (!g_padLast && m.x >= 0) DrawPingCursor(dl, m, k, now, false);
		}

#include "IntroReveal.inl"

		// (Noah, Nov 29: the co-op bleed-out bar - "the same fill bar as the death screen but reversed so it would start full and slowly
		// drain starting green then yellow halfway through and red at the end") a_left 1 full .. 0 empty
		ImU32 BleedCol(float a_left)
		{
			const float f = std::clamp(a_left, 0.0f, 1.0f);
			const auto mix = [](ImU32 a, ImU32 b, float t) {
				const auto ch = [&](int sh) { return static_cast<ImU32>(((a >> sh) & 255) + (static_cast<float>((b >> sh) & 255) - static_cast<float>((a >> sh) & 255)) * t) << sh; };
				return ch(0) | ch(8) | ch(16) | (255u << 24);
			};
			const ImU32 G = IM_COL32(70, 205, 90, 255), Y = IM_COL32(240, 205, 60, 255), R = IM_COL32(220, 45, 35, 255);
			return f > 0.5f ? mix(Y, G, (f - 0.5f) * 2.0f) : mix(R, Y, f * 2.0f);
		}
		void BleedBar(ImDrawList* dl, ImVec2 a_center, float a_w, float a_h, float a_left, float a_alpha = 1.0f)
		{
			const ImVec2 a{ a_center.x - a_w * 0.5f, a_center.y - a_h * 0.5f };
			TBar(dl, a, a_w, a_h, a_left, Fade(BleedCol(a_left), a_alpha), IM_COL32(255, 255, 255, static_cast<int>(38 * a_alpha)), true);
		}
		void ReviveBar(ImDrawList* dl, ImVec2 a_center, float a_w, float a_h, float a_frac, float a_alpha = 1.0f)
		{
			const ImVec2 a{ a_center.x - a_w * 0.5f, a_center.y - a_h * 0.5f };
			TBar(dl, a, a_w, a_h, a_frac, Fade(IM_COL32(120, 235, 255, 255), a_alpha), IM_COL32(255, 255, 255, static_cast<int>(38 * a_alpha)), true);
		}

		// (Noah: "BO3 death style instead of reloading a save - high quality, Edge's UI") you fell: the world darkens and
		// drains of colour, the night's tally rises out of it in Edge's smoked pane, and a ring fills toward rising again
		void DrawDeath(ImDrawList* dl, const Hud::State& s, ImVec2 size, float k, float now)
		{
			const float t = s.deathT;
			const float veil = std::clamp(t / 1.4f, 0.0f, 1.0f);
			if (Hud::kTally) {   // (Noah, Nov 27: Ember Tally - "the grey drains in over a second, the words rise in, and fade away again")
				const float g = std::clamp(t / 1.0f, 0.0f, 1.0f);
				dl->AddRectFilled({ 0, 0 }, size, IM_COL32(52, 52, 54, static_cast<int>(130 * g)));
				const float e = size.y * 0.35f;
				const ImU32 edge = IM_COL32(0, 0, 0, static_cast<int>(170 * g)), clr = IM_COL32(0, 0, 0, 0);
				dl->AddRectFilledMultiColor({ 0, 0 }, { size.x, e }, edge, edge, clr, clr);
				dl->AddRectFilledMultiColor({ 0, size.y - e }, size, clr, clr, edge, edge);
				TallyDeath(dl, s, size, EaseOut(std::clamp((t - 0.3f) / 2.2f, 0.0f, 1.0f)));   // (Nov 29: fading in slowly)
				return;
			}
			// the dark: deep at the edges, a little lighter at the heart, and a slow blood bloom from below
			dl->AddRectFilled({ 0, 0 }, size, IM_COL32(0, 0, 0, static_cast<int>(150 * veil)));
			const float e = size.y * 0.42f;
			const ImU32 edge = IM_COL32(0, 0, 0, static_cast<int>(200 * veil)), clr = IM_COL32(0, 0, 0, 0);
			dl->AddRectFilledMultiColor({ 0, 0 }, { size.x, e }, edge, edge, clr, clr);
			dl->AddRectFilledMultiColor({ 0, size.y - e }, size, clr, clr, edge, edge);
			dl->AddRectFilledMultiColor({ 0, size.y * 0.55f }, size, IM_COL32(90, 8, 8, 0), IM_COL32(90, 8, 8, 0), IM_COL32(90, 8, 8, static_cast<int>(70 * veil)), IM_COL32(90, 8, 8, static_cast<int>(70 * veil)));
			const float in = EaseOut(std::clamp((t - 0.6f) / 0.9f, 0.0f, 1.0f));
			if (in <= 0.0f) return;
			// the words
			const float ty = size.y * 0.36f - (1.0f - in) * 24 * k;
			TxtC(dl, g_title, 70 * k, size.x * 0.5f, ty, Fade(kParch, in), "YOU HAVE FALLEN", 4 * k, Fade(kBlood, 0.85f * in));
			const float rw = 260 * k;
			dl->AddRectFilledMultiColor({ size.x * 0.5f - rw, ty + 92 * k }, { size.x * 0.5f, ty + 93.4f * k }, Fade(kGold, 0), Fade(kGold, in), Fade(kGold, in), Fade(kGold, 0));
			dl->AddRectFilledMultiColor({ size.x * 0.5f, ty + 92 * k }, { size.x * 0.5f + rw, ty + 93.4f * k }, Fade(kGold, in), Fade(kGold, 0), Fade(kGold, 0), Fade(kGold, in));
			// (Noah: "remove the stats that pop up on the You Have Fallen screen ... just a simple UI and visual. Only for the skip
			// and the You Have Fallen with the screen getting darker") no night, no tally, no words under it: only the ring
			const float ni = std::clamp((t - 1.2f) / 0.8f, 0.0f, 1.0f);
			const float py = ty + 60 * k, ph = 0.0f;
			// rising: a ring that fills on its own; once it may, a press rises at once
			const ImVec2 rc{ size.x * 0.5f, py + ph + 118 * k };
			const float  R = 26 * k;
			dl->AddCircle(rc, R, Fade(kRuneDim, ni), 128, 2.0f * k);
			// (Noah: "the loading circle on the you have fallen screen should be smoother and fill up as the load is finishing") one
			// ring, drawn fine and filled smoothly clockwise with a soft glow and a bright head: while you wait, how near rising is;
			// once the save is being loaded, it fills the rest of the way in the moment before the load (Party: 1.2 s), full as
			// the loading screen comes
			static float loadFrom = -1.0f, loadAt = 0.0f, shown = 0.0f;
			if (s.deathLoading && loadFrom < 0.0f) loadFrom = std::clamp(s.deathRise, 0.0f, 1.0f), loadAt = now;
			if (!s.deathLoading) loadFrom = -1.0f;
			float want = std::clamp(s.deathRise, 0.0f, 1.0f);
			if (loadFrom >= 0.0f) {
				const float u = std::clamp((now - loadAt) / 1.1f, 0.0f, 1.0f);
				want = loadFrom + (1.0f - loadFrom) * (u * u * (3.0f - 2.0f * u));
			}
			if (std::abs(want - shown) > 0.5f || want < shown - 0.001f) shown = want;   // (a fresh fall: from where it is)
			shown += (want - shown) * std::min(1.0f, ImGui::GetIO().DeltaTime * 14.0f);
			if (shown > 0.002f) {
				const float a1 = -1.5708f + 6.2832f * shown;
				dl->PathArcTo(rc, R, -1.5708f, a1, 160);
				dl->PathStroke(Fade(kGold, 0.22f * ni), 0, 8.0f * k);   // (its glow)
				dl->PathArcTo(rc, R, -1.5708f, a1, 160);
				dl->PathStroke(Fade(kGold, ni), 0, 3.0f * k);
				const ImVec2 head{ rc.x + std::cos(a1) * R, rc.y + std::sin(a1) * R };
				dl->AddCircleFilled(head, 4.5f * k, Fade(kGold, 0.35f * ni), 24);
				dl->AddCircleFilled(head, 2.4f * k, Fade(kParch, ni), 16);
			}
			const float pulse = 0.75f + 0.25f * std::sin(now * 4.0f);
			if (s.deathLoading) {
				// (full: it breathes until the loading screen takes over)
				if (shown > 0.995f) dl->AddCircle(rc, R + 3.0f * k, Fade(kGold, 0.25f * ni * pulse), 128, 2.0f * k);
			} else if (s.deathReady) {
				if (g_padLast) {
					PadGlyph(dl, rc, 13 * k, "A", ni);
				} else {
					TxtC(dl, g_num, 18 * k, rc.x, rc.y - 12 * k, Fade(kParch, ni), "E");
				}
				TxtC(dl, g_title, 22 * k, size.x * 0.5f, rc.y + R + 14 * k, Fade(kParch, ni * pulse), "CONTINUE", 2 * k, Fade(kGold, 0.5f * ni));
			}
		}


		// 12-hour time: 8:24 PM
		std::string Clock12(float a_hour)
		{
			float h = std::fmod(a_hour + 24.0f, 24.0f);
			int   mins = static_cast<int>(std::round(h * 60.0f)) % (24 * 60);
			const int hh = mins / 60, mm = mins % 60;
			const int h12 = hh % 12 == 0 ? 12 : hh % 12;
			return fmt::format("{}:{:02d} {}", h12, mm, hh < 12 ? "AM" : "PM");
		}
		// (Noah) the Curse's rest screen, in place of Skyrim's wait menu: Wait by day, Skip the Night once the dead have risen
		// (Noah, 2026-11-22: "redesign the Clock/Wait UI look to be more simple and match the rest of the mod's UI" - the preview
		// approved) one small panel in the mod's Edge look, as the class cards and the altar have it: the smoked pane with its
		// bronze hairlines, the title over a divider, the time large, the day as one slim bar from midnight to midnight (the day
		// bronze, the Curse's countdown amber, the dead's hours red, the wait ahead bright over it, dusk and dawn under it), the
		// hours under that, and the keys beneath the panel
		void DrawRest(ImDrawList* dl, const Director::RestView& v, ImVec2 size, float k, float now)
		{
			const ImU32 kHead = IM_COL32(232, 214, 176, 255), kSoft = IM_COL32(196, 182, 160, 235);
			const ImU32 kWake = IM_COL32(222, 150, 70, 255), kRise = IM_COL32(205, 70, 58, 255), kDiamond = IM_COL32(222, 196, 132, 255);
			// letters spaced out, centred on cx, their middle on y
			const auto tracked = [&](ImFont* f, float px, float cx, float y, ImU32 col, const std::string& str, float track) {
				float w = 0;
				for (const char ch : str) w += Measure(f, px, std::string(1, ch)).x;
				w += track * static_cast<float>(std::max<std::size_t>(1, str.size()) - 1);
				float x = cx - w * 0.5f;
				const float top = y - Measure(f, px, str).y * 0.5f;
				for (const char ch : str) {
					const std::string c1(1, ch);
					dl->AddText(f, px, { x, top }, col, c1.c_str());
					x += Measure(f, px, c1).x + track;
				}
				return w;
			};
			const auto mid = [&](ImFont* f, float px, float cx, float y, ImU32 col, const std::string& str) { TxtC(dl, f, px, cx, y - Measure(f, px, str).y * 0.5f, col, str); };
			dl->AddRectFilled({ 0, 0 }, size, IM_COL32(0, 0, 0, 70));   // (the world dims a little behind it)
			const float pw = 620 * k, ph = 370 * k, cx = size.x * 0.5f;
			const ImVec2 a{ cx - pw * 0.5f, size.y * 0.5f - ph * 0.5f }, b{ cx + pw * 0.5f, size.y * 0.5f + ph * 0.5f };
			Panel(dl, a, b, k);
			const float y0 = a.y;
			tracked(g_title, 30 * k, cx, y0 + 40 * k, kHead, v.night ? fmt::format("NIGHT {}", v.nightNo) : std::string("WAIT"), 4 * k);
			Divider(dl, cx, y0 + 68 * k, 140 * k, k);
			mid(g_body, 17 * k, cx, y0 + 92 * k, kSoft, v.night ? std::string("The dead walk until dawn") : fmt::format("Night {} begins at dusk", v.nightNo));
			mid(g_num, 62 * k, cx, y0 + 146 * k, kParch, Clock12(v.now));
			// the day's bar
			const float L0 = a.x + 60 * k, R0 = b.x - 60 * k, by = y0 + 212 * k;
			const auto X = [&](float h) { return L0 + std::fmod(h + 24.0f, 24.0f) / 24.0f * (R0 - L0); };
			const auto seg = [&](float h0, float h1, ImU32 col, float th) {
				const auto one = [&](float x0, float x1) { if (x1 > x0) dl->AddRectFilled({ x0, by - th }, { x1, by + th }, col); };
				h0 = std::fmod(h0 + 24.0f, 24.0f), h1 = std::fmod(h1 + 24.0f, 24.0f);
				if (h1 < h0) one(X(h0), R0), one(L0, X(h1));
				else one(X(h0), X(h1));
			};
			seg(v.dawn, v.dusk, Fade(kGold, 0.43f), 2 * k);
			seg(v.dusk, v.rise, Fade(kWake, 0.9f), 2 * k);
			seg(v.rise, v.dawn, Fade(kRise, 0.9f), 2 * k);
			const bool ahead = !v.night && std::fmod(v.target - v.now + 24.0f, 24.0f) > 0.01f;
			if (ahead) seg(v.now, v.target, Fade(kParch, 0.92f), 3 * k);   // (the wait ahead)
			dl->AddCircleFilled({ X(v.now), by }, 7.5f * k, IM_COL32(12, 12, 12, 255), 20);
			dl->AddCircleFilled({ X(v.now), by }, 5.5f * k, kParch, 20);
			if (ahead) {
				const float tx = X(v.target), d = 7 * k;
				dl->AddQuadFilled({ tx, by - d }, { tx + d, by }, { tx, by + d }, { tx - d, by }, kDiamond);
			}
			struct Mark { float h; const char* name; ImU32 col; };
			for (const Mark& m : { Mark{ v.dusk, "DUSK", kWake }, Mark{ v.dawn, "DAWN", kGold } }) {
				tracked(g_num, 13 * k, X(m.h), by + 22 * k, Fade(m.col, 0.9f), fmt::format("{}  {}", m.name, Clock12(m.h)), 1 * k);
			}
			// what Enter does
			const float sy = y0 + 278 * k;
			if (v.night) {
				tracked(g_title, 24 * k, cx, sy, v.armed ? IM_COL32(240, 120, 100, 255) : (v.canSkip ? kHead : Fade(kHead, 0.45f)), v.armed ? "PRESS AGAIN TO SKIP" : "SKIP THE NIGHT", 3 * k);
				mid(g_body, 16 * k, cx, sy + 30 * k, kSoft, fmt::format("Passes to dawn. Night {} comes again next dusk.", v.nightNo));
			} else if (v.waiting) {
				tracked(g_title, 24 * k, cx, sy, Fade(kGold, 0.75f + 0.25f * std::sin(now * 4.0f)), "WAITING", 3 * k);
				mid(g_body, 16 * k, cx, sy + 30 * k, kSoft, "until " + Clock12(v.target));
			} else {
				const float w = tracked(g_title, 24 * k, cx, sy, kHead, fmt::format("{} HOUR{}", v.hours, v.hours == 1 ? "" : "S"), 3 * k);
				for (const bool lt : { true, false }) {
					const float sx = lt ? cx - w * 0.5f - 26 * k : cx + w * 0.5f + 26 * k, s5 = (lt ? 5.0f : -5.0f) * k;
					dl->AddTriangleFilled({ sx + s5, sy - 7 * k }, { sx + s5, sy + 7 * k }, { sx - s5, sy }, Fade(kGold, 0.9f));
				}
				mid(g_body, 16 * k, cx, sy + 30 * k, kSoft, "until " + Clock12(v.target) + (v.stopsAtDusk ? "  \xC2\xB7  stops at dusk" : ""));
			}
			// the keys, under the panel
			struct Key { const char* pad; const char* kb; const char* label; bool on; };
			std::vector<Key> keys;
			if (v.night) keys.push_back({ "A", "Enter", "SKIP", v.canSkip });
			else if (!v.waiting) keys.push_back({ "<>", "A / D", "HOURS", true }), keys.push_back({ "A", "Enter", "WAIT", true });
			keys.push_back({ "B", "Esc", v.waiting ? "STOP" : "BACK", true });
			std::vector<float> ws;
			float total = 0;
			for (const auto& kk : keys) {
				const float lw = Measure(g_title, 17 * k, kk.label).x + 1.5f * k * static_cast<float>(std::strlen(kk.label) - 1);
				const float w = (g_padLast ? (std::string_view(kk.pad) == "<>" ? 66 * k : 32 * k) : Measure(g_num, 15 * k, kk.kb).x + 26 * k) + lw;
				ws.push_back(w), total += w + 36 * k;
			}
			float x = cx - (total - 36 * k) * 0.5f;
			const float ky = b.y + 34 * k;
			for (std::size_t i = 0; i < keys.size(); ++i) {
				const auto& kk = keys[i];
				const float al = kk.on ? 1.0f : 0.35f;
				float gx = x;
				if (g_padLast) {
					if (std::string_view(kk.pad) == "<>") {
						Txt(dl, g_num, 14 * k, { gx, ky - 9 * k }, Fade(kParch, al), "D-PAD");
						gx += 66 * k;
					} else {
						PadGlyph(dl, { gx + 11 * k, ky }, 11 * k, kk.pad, al);
						gx += 32 * k;
					}
				} else {
					const ImVec2 tsz = Measure(g_num, 15 * k, kk.kb);
					dl->AddRect({ gx, ky - 13 * k }, { gx + tsz.x + 16 * k, ky + 13 * k }, Fade(kGold, 0.7f * al), 4 * k, 0, 1.0f * k);
					Txt(dl, g_num, 15 * k, { gx + 8 * k, ky - tsz.y * 0.5f }, Fade(kParch, al), kk.kb);
					gx += tsz.x + 26 * k;
				}
				const float lw = ws[i] - (gx - x);
				tracked(g_title, 17 * k, gx + lw * 0.5f, ky, Fade(kHead, al), kk.label, 1.5f * k);
				x += ws[i] + 36 * k;
			}
		}
		// (the UI audit: the Echo Altar's panel was drawn over the Banner, a long Banner ran off the screen, and the Lore cards -
		// a relic claimed, a wonder won, the Greybeards' call, the dragons' words - were never drawn at all) the Banner wraps to
		// two or three lines, and the Lore card shows under it; both last, over every panel
		void DrawMessages(const Hud::State& s, ImVec2 size)
		{
			auto*       dl = ImGui::GetForegroundDrawList();
			const float k = size.y / 1080.0f;
			float       below = size.y * 0.27f;
			if (Hud::kTally) {   // (Noah, Nov 27: Ember Tally - "Pop-ups and words", every box fading in and out)
				if (s.bannerTime > 0 && !s.banner.empty()) TallyBanner(dl, size, s.banner, TFade(s.bannerTime, s.bannerTotal, 0.3f, 0.5f));
				if (s.slainTime > 0 && !s.slainTitle.empty()) TallyCard(dl, size, "DRAGON PRIEST SLAIN", s.slainTitle, s.slainLine, TFade(s.slainTime, s.slainTotal, 0.4f, 0.8f));
				if (s.loreTime > 0 && !s.loreText.empty() && !s.perkMenu) {
					const float u = TU(size), a = TFade(s.loreTime, s.loreTotal, 0.5f, 0.6f);
					const float w = std::min(size.x * 0.6f, 34.0f * u), x0 = size.x * 0.5f - w * 0.5f, y0 = size.y * 0.62f, px = 0.9f * u;
					std::vector<std::string> rows(1);
					{
						std::istringstream in(s.loreText);
						std::string wd;
						while (in >> wd) {
							if (!rows.back().empty() && Measure(Inter(), px, rows.back() + " " + wd).x > w && rows.size() < 7) rows.emplace_back();
							rows.back() += (rows.back().empty() ? "" : " ") + wd;
						}
					}
					const bool titled = !s.loreTitle.empty();
					const float top = y0 + (titled ? 1.6f * u : 0.0f), bot = top + rows.size() * 1.35f * u;
					TShade(dl, { x0, y0 - 0.4f * u }, { x0 + w, bot }, 3.0f * u, 0.55f * a);
					if (titled) TTextC(dl, HF(), 0.9f * u, size.x * 0.5f, y0, Fade(kTAcc, a), Upper(s.loreTitle), 0.26f);
					for (std::size_t i = 0; i < rows.size(); ++i) TTextC(dl, Inter(), px, size.x * 0.5f, top + i * 1.35f * u, Fade(kTTxt, a), rows[i]);
				}
				return;
			}
			if (s.bannerTime > 0 && !s.banner.empty()) {
				const float a = std::min(1.0f, s.bannerTime * 2), y = size.y * 0.27f + (1.0f - a) * 10 * k;
				const float px = 26 * k, maxW = std::min(size.x * 0.8f, 1400 * k);
				std::vector<std::string> ls;
				{
					std::istringstream in(Upper(s.banner));
					std::string        wd, ln;
					while (in >> wd) {
						const std::string t = ln.empty() ? wd : ln + " " + wd;
						if (!ln.empty() && Measure(g_title, px, t).x > maxW) ls.push_back(ln), ln = wd;
						else ln = t;
					}
					if (!ln.empty()) ls.push_back(ln);
					if (ls.size() > 3) ls.resize(3);
				}
				float tw = 0;
				for (const auto& x : ls) tw = std::max(tw, Measure(g_title, px, x).x);
				const float lh = px * 1.25f, half = std::min(size.x * 0.48f, tw * 0.5f + 140 * k), cx = size.x * 0.5f;
				const float top = y - 12 * k, bot = y + lh * static_cast<float>(ls.size()) + 8 * k;
				dl->AddRectFilledMultiColor({ cx - half, top }, { cx, bot }, IM_COL32(8, 8, 8, 0), Fade(IM_COL32(8, 8, 8, 200), a), Fade(IM_COL32(8, 8, 8, 200), a), IM_COL32(8, 8, 8, 0));
				dl->AddRectFilledMultiColor({ cx, top }, { cx + half, bot }, Fade(IM_COL32(8, 8, 8, 200), a), IM_COL32(8, 8, 8, 0), IM_COL32(8, 8, 8, 0), Fade(IM_COL32(8, 8, 8, 200), a));
				Divider(dl, cx, top, half * 0.8f, k, a);
				Divider(dl, cx, bot, half * 0.8f, k, a);
				for (std::size_t i = 0; i < ls.size(); ++i) TxtC(dl, g_title, px, cx, y + static_cast<float>(i) * lh, Fade(kParch, a), ls[i], 0.0f, 0);
				below = bot + 14 * k;
			}
			// (Noah: "a text pop up in the same design ... (\"The Priest's Name\" has been slain. Then under it \"weapon name\"
			// received.)") the slain priest in gold over a divider, the weapon received under it, on the HUD's own dark panel
			if (s.slainTime > 0 && !s.slainTitle.empty()) {
				const float a = std::min({ 1.0f, s.slainTime / 0.8f, std::max(0.0f, s.slainTotal - s.slainTime) / 0.35f });
				const float pop = 1.0f + 0.06f * std::max(0.0f, 1.0f - (s.slainTotal - s.slainTime) / 0.35f);
				const float t1 = 30 * k * pop, t2 = 21 * k;
				const std::string head = Upper(s.slainTitle);
				const float tw = std::max(Measure(g_title, t1, head).x, Measure(g_title, t2, s.slainLine).x);
				const float w = std::min(size.x * 0.92f, tw + 120 * k), cx = size.x * 0.5f, y0 = size.y * 0.24f;
				const ImVec2 A{ cx - w * 0.5f, y0 }, B{ cx + w * 0.5f, y0 + 112 * k };
				Panel(dl, A, B, k, 0.9f * a);
				TxtC(dl, g_title, t1, cx, A.y + 16 * k, Fade(kGold, a), head, 2 * k, Fade(IM_COL32(0, 0, 0, 255), a));
				Divider(dl, cx, A.y + 60 * k, w * 0.32f, k, a);
				TxtC(dl, g_title, t2, cx, A.y + 72 * k, Fade(kParch, a), s.slainLine, 1.5f * k, Fade(IM_COL32(0, 0, 0, 255), a));
			}
			if (s.loreTime > 0 && !s.loreText.empty() && !s.perkMenu) {
				const float a = std::min({ 1.0f, s.loreTime / 0.6f, std::max(0.0f, s.loreTotal - s.loreTime) / 0.4f });
				const float w = std::min(size.x * 0.9f, 760 * k), x0 = size.x * 0.5f - w * 0.5f, px = 18 * k;
				int n = 0;
				{
					std::istringstream in(s.loreText);
					std::string        wd, ln;
					while (in >> wd) {
						const std::string t = ln.empty() ? wd : ln + " " + wd;
						if (!ln.empty() && Measure(g_body, px, t).x > w - 48 * k) ++n, ln = wd;
						else ln = t;
					}
					n = std::min(n + 1, 7);
				}
				const bool   titled = !s.loreTitle.empty();
				const float  head = titled ? 60 * k : 18 * k;
				// (the review: over the crosshair it hid the foe in front of you) in the lower third, clear of the HUD's bottom row
				(void)below;
				const ImVec2 A{ x0, size.y * 0.60f }, B{ x0 + w, A.y + head + static_cast<float>(n) * px * 1.25f + 16 * k };
				Panel(dl, A, B, k, 0.88f * a);
				if (titled) {
					TxtC(dl, g_title, 22 * k, size.x * 0.5f, A.y + 14 * k, Fade(kGold, a), Upper(s.loreTitle), 0.0f, 0);
					Divider(dl, size.x * 0.5f, A.y + 46 * k, w * 0.3f, k, a);
				}
				TxtWrap(dl, g_body, px, { x0 + 24 * k, A.y + head }, Fade(kParch, a), s.loreText, w - 48 * k, 7);
			}
		}
		// one blood stroke of the night tallies from a to b (t: how much of it is cut so far) - thick in the middle and
		// tapering at the ends, wet: a dull glow round it, a sheen sliding along it, a drop gathering at its foot and falling
		void BloodStroke(ImDrawList* dl, ImVec2 a, ImVec2 b, float w, float t, int i, bool fresh, float k, float now)
		{
			const ImVec2 e{ a.x + (b.x - a.x) * t, a.y + (b.y - a.y) * t };
			const float  dx = e.x - a.x, dy = e.y - a.y, len = std::max(1.0f, std::sqrt(dx * dx + dy * dy));
			const ImVec2 nrm{ -dy / len, dx / len };
			constexpr int N = 10;
			ImVec2        pts[2 * N + 2];
			const auto shape = [&](float wmul, ImU32 col) {
				for (int q = 0; q <= N; ++q) {
					const float u = static_cast<float>(q) / N, ww = w * wmul * (0.18f + 0.82f * std::pow(std::sin(3.1416f * u), 0.55f));
					const ImVec2 c{ a.x + dx * u, a.y + dy * u };
					pts[q] = { c.x + nrm.x * ww, c.y + nrm.y * ww };
					pts[2 * N + 1 - q] = { c.x - nrm.x * ww, c.y - nrm.y * ww };
				}
				float area = 0;
				for (int q = 0; q < 2 * N + 2; ++q) {
					const ImVec2& p0 = pts[q];
					const ImVec2& p1 = pts[(q + 1) % (2 * N + 2)];
					area += p0.x * p1.y - p1.x * p0.y;
				}
				if (area < 0) {
					std::reverse(pts, pts + 2 * N + 2);  // (ImGui fills clockwise shapes: the other way round they draw hollow)
				}
				dl->AddConvexPolyFilled(pts, 2 * N + 2, col);
			};
			const float glow = 0.55f + 0.45f * std::sin(now * 1.7f + i * 0.9f);
			shape(1.9f, IM_COL32(150, 0, 0, static_cast<int>((fresh ? 110 : 40) * glow)));   // a dull glow round it
			shape(1.0f, fresh ? IM_COL32(255, 70, 40, 255) : IM_COL32(150, 12, 14, 255));     // the blood
			shape(0.45f, fresh ? IM_COL32(255, 170, 120, 255) : IM_COL32(200, 40, 34, 255));   // its wet core
			// the sheen sliding along it
			const float sp = std::fmod(now * 0.35f + i * 0.37f, 1.0f);
			if (t >= 1.0f) {
				const ImVec2 sc{ a.x + dx * sp, a.y + dy * sp };
				dl->AddCircleFilled(sc, w * 0.35f, IM_COL32(255, 210, 190, static_cast<int>(90 * std::sin(3.1416f * sp))), 10);
			}
			// a drop gathering at its foot and falling
			if (t >= 1.0f && dy > 0) {
				const float cyc = std::fmod(now * 0.28f + i * 0.61f, 1.0f), fall = cyc < 0.7f ? 0.0f : (cyc - 0.7f) / 0.3f;
				const float grow = std::min(1.0f, cyc / 0.7f);
				const ImVec2 foot{ e.x, e.y };
				dl->AddLine(foot, { foot.x, foot.y + 6 * k * grow }, IM_COL32(150, 12, 14, 255), w * 0.5f);
				dl->AddCircleFilled({ foot.x, foot.y + 6 * k * grow + 30 * k * fall * fall }, w * 0.42f * (0.6f + 0.4f * grow), IM_COL32(170, 16, 16, static_cast<int>(255 * (1.0f - fall))), 10);
			}
		}
		// (Noah: "Where it says the night number on the top left, can you change that to tally marks? Really high quality ones
		// that match the UI and the night design" - "Tallies to 10, then numbers", "Blood brush strokes") the nights cut in
		// blood: four strokes and the fifth struck through them, the newest cut in with a flare as its night begins. Its
		// width (to lay what comes after it); a_draw false only measures
		float BloodTallies(ImDrawList* dl, ImVec2 a_at, float a_h, float a_step, float a_gap, float a_w, int a_count, float a_cut, bool a_fresh, float k, float now, bool a_draw = true)
		{
			auto  jit = [](int i, int j) { return static_cast<float>(((i * 73 + j * 151) % 17) - 8) / 8.0f; };
			float x = a_at.x, adv = 0;
			for (int i = 0; i < a_count; ++i) {
				const int   inGroup = i % 5;
				const bool  newest = i == a_count - 1;
				const float t = newest ? a_cut : 1.0f;
				const bool  fresh = newest && a_fresh;
				const float j = a_h / 64.0f;   // (the jitter scaled to the marks' height)
				if (inGroup < 4) {
					if (a_draw) BloodStroke(dl, { x + jit(i, 1) * 2 * k * j, a_at.y + jit(i, 2) * 3 * k * j }, { x + jit(i, 3) * 3 * k * j, a_at.y + a_h + jit(i, 4) * 3 * k * j }, a_w, t, i, fresh, k * j, now);
					x += adv = a_step;
				} else {  // the fifth strikes through the four
					if (a_draw) BloodStroke(dl, { x - 4 * a_step - a_step * 0.35f, a_at.y + a_h * 0.80f }, { x + a_step * 0.12f, a_at.y + a_h * 0.16f }, a_w * 1.1f, t, i, fresh, k * j, now);
					x += adv = a_gap;
				}
			}
			return a_count > 0 ? x - a_at.x - adv + a_w * 2.0f : 0.0f;
		}
		void DrawBody(const Hud::State& s, ImVec2 size);
		void Draw(const Hud::State& s, ImVec2 size)
		{
			DrawBody(s, size);
			if (!Classes::Open() && !Intro::SetupOpen()) DrawMessages(s, size);
			if (!Classes::Open() && !Intro::SetupOpen() && !s.perkMenu && s.deathT < 0.0f) { BoxFade bf(ImGui::GetForegroundDrawList(), "weaponcard"); Hud::DrawWeaponCard(ImGui::GetForegroundDrawList(), size, size.y / 1080.0f); }
		}
		void DrawBody(const Hud::State& s, ImVec2 size)
		{
			auto*       dl = ImGui::GetForegroundDrawList();
			const float k = size.y / 1080.0f;
			const float now = static_cast<float>(ImGui::GetTime());
			static int   shownRound = 0;
			static float roundFlash = 0;
			static float hpGhost = 1, mpGhost = 1, spGhost = 1;
			if (s.round != shownRound) {
				shownRound = s.round, roundFlash = 2.5f;
			}
			const float dt = ImGui::GetIO().DeltaTime;
			roundFlash = std::max(0.0f, roundFlash - dt);
			if (Classes::Open()) {  // (the class picker takes the whole screen)
				DrawClassPicker(dl, size, k, now);
				return;
			}
			if (Intro::SetupOpen()) {  // (a new character's setup: the side, then survival)
				DrawSetup(dl, size, k, now);
				return;
			}
			if (const auto rest = Director::RestNow(); rest.open) {  // (the rest screen, in place of Skyrim's wait menu)
				DrawRest(dl, rest, size, k, now);
				return;
			}
			if (s.deathT < 0.0f && s.dread > 0.01f) {
				// (Noah: "really subtle") surrounded: the screen's edges darken a little, breathing slowly
				const float d = std::clamp(s.dread, 0.0f, 1.0f) * (0.85f + 0.15f * std::sin(now * 2.2f));
				const ImU32 e = IM_COL32(8, 0, 2, static_cast<int>(120 * d)), z = IM_COL32(8, 0, 2, 0);
				const float w = size.y * 0.30f;
				dl->AddRectFilledMultiColor({ 0, 0 }, { size.x, w }, e, e, z, z);
				dl->AddRectFilledMultiColor({ 0, size.y - w }, size, z, z, e, e);
				dl->AddRectFilledMultiColor({ 0, 0 }, { w, size.y }, e, z, z, e);
				dl->AddRectFilledMultiColor({ size.x - w, 0 }, size, z, e, e, z);
			}
			if (s.deathT < 0.0f && s.sayTime > 0 && !s.sayLine.empty()) {  // (the townsfolk's words, as Skyrim's subtitles)
				const float a = std::clamp(s.sayTime / 0.5f, 0.0f, 1.0f);
				const std::string t = s.sayWho.empty() ? s.sayLine : s.sayWho + ":  " + s.sayLine;
				TxtC(dl, g_body, 22 * k, size.x * 0.5f, size.y * 0.78f, Fade(IM_COL32(240, 236, 226, 255), a), t, 1.5f * k, Fade(IM_COL32(0, 0, 0, 255), 0.6f * a));
			}
			if (s.deathT >= 0.0f) {  // (you fell: the fall's screen over everything)
				DrawDeath(dl, s, size, k, now);
				return;
			}

			// The shrine's orb in the crosshair: what Activate does (its aura of cold flame is 3D now, in crystal.nif)
			if (s.orbOn && s.orbAim && s.orbFade > 0.01f && !s.perkMenu) {
				if (g_padLast) {  // the controller's button beside the name
					const float w = Measure(g_title, 20 * k, "Echo Altar").x;
					PadGlyph(dl, { size.x * 0.5f - w * 0.5f - 6 * k, size.y * 0.5f + 52 * k }, 12 * k, "A");
					TxtC(dl, g_title, 20 * k, size.x * 0.5f + 12 * k, size.y * 0.5f + 40 * k, kParch, "Echo Altar", 2 * k, IM_COL32(60, 120, 255, 255));
				} else {
					TxtC(dl, g_title, 20 * k, size.x * 0.5f, size.y * 0.5f + 40 * k, kParch, "E   Echo Altar", 2 * k, IM_COL32(60, 120, 255, 255));
				}
			}

			// (Noah: the wonders and Alduin's Bane float in High Hrothgar's hall - "press X on PS5, A on Xbox, or left click") the
			// thing in your sights and what taking it does
			if (!s.hallAim.empty() && !s.hallMenu && !s.perkMenu) {
				const float ty = size.y * 0.5f + 40 * k;
				if (g_padLast) {
					const float w = Measure(g_title, 20 * k, s.hallAim).x;
					PadGlyph(dl, { size.x * 0.5f - w * 0.5f - 6 * k, ty + 12 * k }, 12 * k, "A");
					TxtC(dl, g_title, 20 * k, size.x * 0.5f + 12 * k, ty, kParch, s.hallAim, 2 * k, IM_COL32(255, 170, 60, 255));
				} else {
					TxtC(dl, g_title, 20 * k, size.x * 0.5f, ty, kParch, "E / Click   " + s.hallAim, 2 * k, IM_COL32(255, 170, 60, 255));
				}
			}
			// the fiery pillar's menu: the Hall of the Awakened's rewards, each row its state; the Echo Altar's look
			if (s.hallMenu && !s.hallRows.empty()) {
				const float w = 470 * k, rowH = 70 * k;
				const float picH = (w - 40 * k) * 0.42f;   // (Dec 19, his pictures) the focused row's painting under the title
				const float h = 96 * k + picH + 14 * k + rowH * s.hallRows.size() + 20 * k;
				const ImVec2 a{ size.x * 0.5f - w * 0.5f, std::max(24 * k, size.y * 0.5f - h * 0.5f - 10 * k) }, b{ a.x + w, a.y + h };
				{
					const float  pad = 150 * k;
					const ImVec2 A{ a.x - pad, a.y }, B{ b.x + pad, b.y };
					const float  x1 = a.x + 30 * k, x2 = b.x - 30 * k;
					const ImU32  clear = IM_COL32(6, 6, 7, 0), dark = IM_COL32(6, 6, 7, 158);
					dl->AddRectFilledMultiColor(A, { x1, B.y }, clear, dark, dark, clear);
					dl->AddRectFilled({ x1, A.y }, { x2, B.y }, dark);
					dl->AddRectFilledMultiColor({ x2, A.y }, B, dark, clear, clear, dark);
					for (const float hy : { a.y, b.y }) {
						const float hw = (B.x - A.x) * 0.5f, hx = (A.x + B.x) * 0.5f;
						dl->AddRectFilledMultiColor({ hx - hw, hy - 0.6f * k }, { hx, hy + 0.6f * k }, IM_COL32(196, 170, 112, 0), IM_COL32(196, 170, 112, 170), IM_COL32(196, 170, 112, 170), IM_COL32(196, 170, 112, 0));
						dl->AddRectFilledMultiColor({ hx, hy - 0.6f * k }, { hx + hw, hy + 0.6f * k }, IM_COL32(196, 170, 112, 170), IM_COL32(196, 170, 112, 0), IM_COL32(196, 170, 112, 0), IM_COL32(196, 170, 112, 170));
					}
				}
				const float cx = (a.x + b.x) * 0.5f, L = a.x + 20 * k, Rr = b.x - 20 * k;
				TxtC(dl, g_title, 27 * k, cx, a.y + 16 * k, IM_COL32(232, 214, 176, 255), s.hallTitle, 0.0f, 0);
				Divider(dl, cx, a.y + 54 * k, w * 0.38f, k);
				float y = a.y + 72 * k;
				{   // the focused reward's picture (the last one kept while LEAVE is focused), a band across its middle, faded at the foot
					static int shown = 0;
					if (s.hallFocus >= 0 && s.hallFocus < static_cast<int>(s.hallRows.size()) && s.hallRows[s.hallFocus].pic >= 0) shown = s.hallRows[s.hallFocus].pic;
					if (shown >= 0 && shown < 5 && g_pillarCards[shown]) {
						const ImVec2 p0{ L, y }, p1{ Rr, y + picH };
						const float vis = (picH / (Rr - L)) * (16.0f / 9.0f), v0 = 0.5f - vis * 0.5f;
						dl->AddImageRounded(ImTextureID(reinterpret_cast<std::uintptr_t>(g_pillarCards[shown])), p0, p1, { 0.0f, v0 }, { 1.0f, v0 + vis }, IM_COL32(255, 255, 255, 240), 4 * k);
						dl->AddRectFilledMultiColor({ L, p1.y - picH * 0.3f }, p1, IM_COL32(6, 6, 7, 0), IM_COL32(6, 6, 7, 0), IM_COL32(6, 6, 7, 150), IM_COL32(6, 6, 7, 150));
						dl->AddRect(p0, p1, IM_COL32(196, 170, 112, 90), 4 * k, 0, 1.0f * k);
					}
					y += picH + 14 * k;
				}
				for (int i = 0; i < static_cast<int>(s.hallRows.size()); ++i) {
					const auto& r = s.hallRows[i];
					const bool  on = s.hallFocus == i;
					const bool  leave = i + 1 == static_cast<int>(s.hallRows.size());
					if (on) {
						dl->AddRectFilledMultiColor({ L - 8 * k, y - 6 * k }, { Rr + 8 * k, y + (leave ? 34 : 58) * k }, IM_COL32(196, 170, 112, 46), IM_COL32(196, 170, 112, 8), IM_COL32(196, 170, 112, 8), IM_COL32(196, 170, 112, 46));
						dl->AddLine({ L - 8 * k, y - 6 * k }, { L - 8 * k, y + (leave ? 34 : 58) * k }, kGold, 2.0f * k);
					}
					const ImVec2 d{ L + 8 * k, y + 13 * k };
					dl->AddQuadFilled({ d.x, d.y - 6 * k }, { d.x + 6 * k, d.y }, { d.x, d.y + 6 * k }, { d.x - 6 * k, d.y }, on ? kGold : IM_COL32(120, 104, 80, 200));
					const ImU32 tc = !r.live ? IM_COL32(140, 130, 116, 220) : on ? kGold : kParch;
					Txt(dl, g_title, 20 * k, { L + 36 * k, y + 3 * k }, tc, r.title);
					if (!r.state.empty()) Txt(dl, g_body, 15 * k, { Rr - Measure(g_body, 15 * k, r.state).x, y + 7 * k }, r.live ? kGold : IM_COL32(150, 136, 120, 230), r.state);
					if (!leave) TxtWrap(dl, g_body, 16 * k, { L + 36 * k, y + 31 * k }, IM_COL32(196, 182, 160, 235), r.desc, Rr - L - 40 * k, 1);
					y += leave ? 44 * k : rowH;
					if (i + 2 == static_cast<int>(s.hallRows.size())) Divider(dl, cx, y - 6 * k, w * 0.30f, k, 0.6f), y += 8 * k;
				}
			}

			// (Noah, Dec 5: "I want to remove the blade swing trails and just use the Skyrim ones") ours gone - Precision draws its own
			// (Noah, Dec 5: "The xp pop up is overlapping the quest UI so put that in the middle of the screen all the way to the right") the
			// experience you gain - Experience's own message turned off (its ini) - shown here instead, middle right: "+40 XP", the gains of a
			// moment added up, rising a little and fading
			{
				static float lastXp = -1.0f, lastThr = 0.0f, shownGain = 0.0f, gainT = 99.0f;
				static std::uint16_t lastLvl = 0;
				auto* pl = RE::PlayerCharacter::GetSingleton();
				auto* sk = pl ? pl->GetInfoRuntimeData().skills : nullptr;
				const float dt = ImGui::GetIO().DeltaTime;
				gainT += dt;
				if (sk && sk->data) {
					const float xp = sk->data->xp, thr = sk->data->levelThreshold;
					const auto  lvl = pl->GetLevel();
					if (lastXp >= 0.0f) {
						float got = 0.0f;
						if (lvl > lastLvl) got = std::max(0.0f, lastThr - lastXp) + xp;
						else if (lvl == lastLvl && xp > lastXp) got = xp - lastXp;
						if (got >= 0.5f && got < 100000.0f && !Events::OurKillXpWindow()) {
							if (static int told = 0; told++ < 12) logger::info("hud: +{:.0f} XP (level {}, {:.0f} of {:.0f})", got, lvl, xp, thr);
							if (gainT > 1.6f) shownGain = 0.0f;
							shownGain += got, gainT = 0.0f;
						}
					}
					lastXp = xp, lastThr = thr, lastLvl = lvl;
				}
				if (gainT < 2.6f && shownGain >= 0.5f && !s.perkMenu) {
					const float a = gainT < 0.15f ? gainT / 0.15f : gainT > 1.8f ? std::max(0.0f, 1.0f - (gainT - 1.8f) / 0.8f) : 1.0f;
					const std::string t = fmt::format("+{} XP", static_cast<int>(std::lround(shownGain)));
					const float px = 30.0f * k, rx = size.x - 36.0f * k, y = size.y * 0.5f - 18.0f * k - std::min(gainT, 1.0f) * 10.0f * k;
					const float tw = Measure(g_title, px, t).x;
					Txt(dl, g_title, px, { rx - tw, y }, Fade(IM_COL32(245, 222, 160, 255), a), t, 3.0f * k, IM_COL32(232, 140, 60, 255));
				}
			}
			if (s.compassOn && !s.perkMenu && s.bossName.empty()) {  // (a boss's bar takes the top of the screen while it lives)
				if (Hud::kTally) TallyCompass(dl, s, size);
				else if (!Hud::kEdgeHud) DrawCompass(dl, s, size, k, now);
			}

			// The crosshair: a small white dot (Skyrim's own is hidden), and while you sneak a small clean eye just over
			// it - a thin almond that opens as the most watchful one grows suspicious, white while hidden, amber when
			// they wonder, red when you are seen
			// (Noah, Dec 3 - his pick of the workshop's eight: "Ember dot") a single small dot in the Curse's ember gold with a thin dark
			// edge, so it reads on snow and on night sky (before: none - "it looks cleaner without it")
			// (Noah, Dec 3 20:13: "remove the dot crosshair that we added ... the combat mod has its own crosshair, so we'll just use
			// that instead") off: SmoothCam's world crosshair in third person, Skyrim's own in first person (his pick)
			// (Noah, Dec 5 - the flasks: "hold for an aimed arc") while a flask is held back, its arc in dots of its element's colour, and a
			// ring on the ground where it will break, as wide as its burst
			if (!s.perkMenu) {
				static std::vector<RE::NiPoint3> arc;
				if (Classes::FlaskAimPath(arc) && !arc.empty()) {
					static constexpr ImU32 kEl[6] = { IM_COL32(255, 128, 40, 255), IM_COL32(120, 200, 255, 255), IM_COL32(170, 140, 255, 255), IM_COL32(120, 240, 60, 255), IM_COL32(255, 210, 90, 255), IM_COL32(180, 90, 255, 255) };
					const int   el = std::clamp(Classes::FlaskAimElement(), 0, 5);
					const ImU32 col = kEl[el];
					auto* cam = RE::Main::WorldRootCamera();
					auto  scr = [&](const RE::NiPoint3& w, ImVec2& o) {
						float x = 0, y = 0, z = 0;
						if (!cam || !cam->WorldPtToScreenPt3(w, x, y, z, 1e-5f) || z < 0) return false;
						o = { x * size.x, (1.0f - y) * size.y };
						return true;
					};
					for (std::size_t i = 0; i < arc.size(); ++i) {
						ImVec2 o;
						if (!scr(arc[i], o)) continue;
						const float f = static_cast<float>(i) / static_cast<float>(arc.size());
						dl->AddCircleFilled(o, (2.0f + 1.6f * f) * k, Fade(col, 0.35f + 0.5f * f), 12);
					}
					const auto  at = arc.back();
					const float r = std::max(60.0f, Classes::FlaskAimRadius());
					ImVec2      ring[40];
					int         n = 0;
					for (int i = 0; i < 40; ++i) {
						const float a = static_cast<float>(i) / 40.0f * 6.2831853f;
						if (scr(at + RE::NiPoint3{ std::cos(a) * r, std::sin(a) * r, 6.0f }, ring[n])) ++n;
					}
					if (n == 40) {
						dl->AddPolyline(ring, n, Fade(col, 0.75f), ImDrawFlags_Closed, 2.2f * k);
						dl->AddConvexPolyFilled(ring, n, Fade(col, 0.10f));
					}
				}
			}
			constexpr bool kCrosshairDot = false;
			if (kCrosshairDot && !s.perkMenu && !s.lootOn) {
				const ImVec2 cc{ std::floor(size.x * 0.5f) + 0.5f, std::floor(size.y * 0.5f) + 0.5f };
				dl->AddCircleFilled(cc, 3.0f * k, IM_COL32(10, 6, 3, 200), 20);
				dl->AddCircleFilled(cc, 2.1f * k, IM_COL32(246, 223, 168, 245), 20);
			}
			constexpr bool kOwnSneakEye = false;  // (Noah: back to Skyrim's own sneak symbol)
			if (kOwnSneakEye && s.sneaking && !s.perkMenu) {
				static float open = 0.15f;
				open += (std::max(0.15f, s.aware) - open) * std::min(1.0f, dt * 8);
				const ImVec2 c{ size.x * 0.5f, size.y * 0.5f - 26 * k };
				const float  w = 15 * k, h = 7 * k;
				const ImU32  col = s.seen ? IM_COL32(240, 70, 55, 255) : s.aware > 0.15f ? IM_COL32(240, 180, 80, 255) : IM_COL32(240, 240, 240, 255);
				ImVec2 up[17], lo[17];
				for (int q = 0; q <= 16; ++q) {
					const float t = q / 8.0f - 1.0f, cv = 1 - t * t;
					up[q] = { c.x + t * w, c.y - h * cv };
					lo[q] = { c.x + t * w, c.y + h * cv };
				}
				ImVec2 lens[32];
				int    m = 0;
				for (int q = 0; q <= 16; ++q) { const float t = q / 8.0f - 1.0f; lens[m++] = { c.x + t * w, c.y - h * (1 - t * t) * open }; }
				for (int q = 15; q >= 1; --q) { const float t = q / 8.0f - 1.0f; lens[m++] = { c.x + t * w, c.y + h * (1 - t * t) * open }; }
				dl->AddConcavePolyFilled(lens, m, Fade(col, 0.30f));
				dl->AddPolyline(up, 17, Fade(col, 0.9f), 0, 1.4f * k);
				dl->AddPolyline(lo, 17, Fade(col, 0.9f), 0, 1.4f * k);
				dl->AddCircleFilled(c, std::max(1.2f * k, h * 0.55f * open), Fade(col, 0.95f), 16);
			}

			// The quests chosen in the journal, top left (under Skyrim's notices): name in gold, open goals beneath
			if (!Hud::kEdgeHud && !s.tracked.empty() && !s.perkMenu) {
				float y = size.y * 0.24f;
				const float x = 34 * k;
				for (const auto& t : s.tracked) {
					float w = Measure(g_title, 20 * k, t.title.c_str()).x;
					for (const auto& g : t.goals) {
						w = std::max(w, Measure(g_body, 16 * k, g.c_str()).x + 18 * k);
					}
					w = std::min(w, size.x * 0.28f);
					const float h = 30 * k + t.goals.size() * 22 * k;
					dl->AddRectFilledMultiColor({ x - 14 * k, y - 6 * k }, { x + w + 40 * k, y + h }, IM_COL32(8, 7, 10, 150), IM_COL32(8, 7, 10, 0), IM_COL32(8, 7, 10, 0), IM_COL32(8, 7, 10, 150));
					dl->AddLine({ x - 14 * k, y - 6 * k }, { x - 14 * k, y + h }, Fade(kGold, 0.8f), 2 * k);
					Txt(dl, g_title, 20 * k, { x, y }, Fade(kGold, 0.95f), t.title, 1.5f * k, IM_COL32(0, 0, 0, 200));
					float gy = y + 28 * k;
					for (const auto& g : t.goals) {
						const ImVec2 c{ x + 5 * k, gy + 9 * k };
						const ImVec2 d[4] = { { c.x, c.y - 4 * k }, { c.x + 4 * k, c.y }, { c.x, c.y + 4 * k }, { c.x - 4 * k, c.y } };
						dl->AddConvexPolyFilled(d, 4, Fade(kGold, 0.8f));
						Txt(dl, g_body, 16 * k, { x + 18 * k, gy }, IM_COL32(222, 214, 196, 240), g, 1.2f * k, IM_COL32(0, 0, 0, 200));
						gy += 22 * k;
					}
					y += h + 14 * k;
				}
			}

			// Quick loot (src/Loot.cpp): what a body or a chest holds, beside the crosshair, in the shrine menu's style
			if (s.lootOn && !s.perkMenu) {
				const float w = 400 * k, rowH = 34 * k;
				const bool  listed = s.lootNote.empty() || s.lootNote.rfind("Owned", 0) == 0;  // (owned: its things are shown, in red)
				const bool  owned = !s.lootNote.empty() && listed;
				const int   rows = listed ? static_cast<int>(s.loot.size()) : 0, shown = std::min(rows, 7);
				const float h = 64 * k + std::max(1, shown) * rowH + (owned ? rowH : 0.0f) + 46 * k;
				const ImVec2 a{ size.x * 0.5f + 90 * k, size.y * 0.5f - h * 0.45f }, b{ a.x + w, a.y + h };
				Panel(dl, a, b, k, 0.90f);
				const float cx = (a.x + b.x) * 0.5f;
				TxtC(dl, g_title, 22 * k, cx, a.y + 12 * k, IM_COL32(232, 214, 176, 255), s.lootTitle.empty() ? std::string("Remains") : s.lootTitle, 2.0f * k, IM_COL32(150, 70, 255, 255));
				Divider(dl, cx, a.y + 46 * k, w * 0.36f, k);
				float y = a.y + 58 * k;
				if (!s.lootNote.empty()) {
					TxtC(dl, g_body, 17 * k, cx, y + 6 * k, s.lootNote == "Empty" ? IM_COL32(170, 160, 140, 230) : IM_COL32(230, 110, 90, 240), s.lootNote);
					if (owned) {
						y += rowH;
					}
				}
				const int first = std::clamp(s.lootSel - 3, 0, std::max(0, rows - shown));
				auto icon = [&](int kind, ImVec2 c, float r, ImU32 col) {  // a small sigil per kind of thing
					switch (kind) {
					case 1: dl->AddCircleFilled(c, r * 0.8f, IM_COL32(230, 180, 70, 255), 16); dl->AddCircle(c, r * 0.55f, IM_COL32(120, 80, 20, 255), 16, 1.2f * k); break;   // gold
					case 2: dl->AddLine({ c.x - r, c.y + r }, { c.x + r, c.y - r }, col, 2.4f * k); dl->AddLine({ c.x - r * 0.5f, c.y + r * 0.1f }, { c.x - r * 0.1f, c.y + r * 0.5f }, col, 2.4f * k); break;  // a blade
					case 3: dl->AddQuadFilled({ c.x - r, c.y - r * 0.8f }, { c.x + r, c.y - r * 0.8f }, { c.x + r * 0.7f, c.y + r * 0.4f }, { c.x - r * 0.7f, c.y + r * 0.4f }, Fade(col, 0.8f)); dl->AddTriangleFilled({ c.x - r * 0.7f, c.y + r * 0.4f }, { c.x + r * 0.7f, c.y + r * 0.4f }, { c.x, c.y + r }, Fade(col, 0.8f)); break;  // a shield
					case 4: dl->AddCircleFilled({ c.x, c.y + r * 0.25f }, r * 0.65f, IM_COL32(200, 60, 80, 255), 12); dl->AddRectFilled({ c.x - r * 0.2f, c.y - r }, { c.x + r * 0.2f, c.y - r * 0.3f }, col); break;  // a flask
					case 5: dl->AddCircleFilled(c, r * 0.6f, IM_COL32(110, 170, 80, 255), 8); break;  // a herb
					case 6: case 7: dl->AddRect({ c.x - r * 0.8f, c.y - r }, { c.x + r * 0.8f, c.y + r }, col, 1.5f * k, 0, 1.6f * k); dl->AddLine({ c.x, c.y - r }, { c.x, c.y + r }, col, 1.2f * k); break;  // a book
					case 8: dl->AddLine({ c.x - r, c.y + r }, { c.x + r, c.y - r }, col, 1.6f * k); dl->AddTriangleFilled({ c.x + r, c.y - r }, { c.x + r * 0.2f, c.y - r * 0.6f }, { c.x + r * 0.6f, c.y - r * 0.2f }, col); break;  // an arrow
					case 9: dl->AddQuadFilled({ c.x, c.y - r }, { c.x + r * 0.7f, c.y }, { c.x, c.y + r }, { c.x - r * 0.7f, c.y }, IM_COL32(170, 110, 255, 255)); break;  // a soul gem
					case 10: dl->AddCircle({ c.x - r * 0.4f, c.y }, r * 0.45f, col, 12, 1.6f * k); dl->AddLine({ c.x, c.y }, { c.x + r, c.y }, col, 1.6f * k); break;  // a key
					default: dl->AddCircle(c, r * 0.6f, col, 6, 1.4f * k); break;
					}
				};
				for (int i = first; i < first + shown; ++i) {
					const auto& it = s.loot[i];
					const bool  sel = i == s.lootSel;
					const ImVec2 r0{ a.x + 12 * k, y }, r1{ b.x - 12 * k, y + rowH - 4 * k };
					if (sel) {
						const float pl = 0.75f + 0.25f * std::sin(now * 4.0f);
						dl->AddRectFilledMultiColor(r0, r1, IM_COL32(120, 60, 220, static_cast<int>(120 * pl)), IM_COL32(60, 30, 120, 30), IM_COL32(60, 30, 120, 30), IM_COL32(120, 60, 220, static_cast<int>(120 * pl)));
						dl->AddRect(r0, r1, Fade(kGold, 0.7f), 2 * k, 0, 1.2f * k);
					}
					icon(it.kind, { r0.x + 16 * k, y + rowH * 0.45f }, 9 * k, sel ? kParch : IM_COL32(200, 186, 160, 230));
					std::string nm = it.name;
					if (nm.size() > 30) nm = nm.substr(0, 28) + "..";
					if (it.count > 1) nm += "  (" + std::to_string(it.count) + ")";
					Txt(dl, g_body, 18 * k, { r0.x + 36 * k, y + 5 * k }, owned ? IM_COL32(230, 120, 100, 235) : sel ? kParch : IM_COL32(214, 204, 182, 235), nm);
					if (it.kind != 1) {
						const std::string val = std::to_string(it.value);
						Txt(dl, g_num, 15 * k, { r1.x - 96 * k, y + 7 * k }, IM_COL32(220, 180, 90, 220), val);
						char wt[16];
						std::snprintf(wt, sizeof(wt), "%.1f", it.weight);
						Txt(dl, g_num, 15 * k, { r1.x - 46 * k, y + 7 * k }, IM_COL32(170, 162, 145, 210), wt);
					}
					y += rowH;
				}
				if (rows > shown) {  // more below / above
					TxtC(dl, g_num, 13 * k, b.x - 26 * k, a.y + 52 * k, kGoldDim, std::to_string(s.lootSel + 1) + "/" + std::to_string(rows));
				}
				// the keys
				const float fy = b.y - 34 * k;
				auto cap = [&](float x, const std::string& key, const std::string& what) {
					if (g_padLast && key.size() == 1) {  // a controller in hand: its button
						PadGlyph(dl, { x + 12 * k, fy + 12 * k }, 12 * k, key);
						Txt(dl, g_body, 15 * k, { x + 30 * k, fy + 3 * k }, IM_COL32(214, 204, 182, 230), what);
						return;
					}
					dl->AddRectFilled({ x, fy }, { x + 24 * k, fy + 24 * k }, IM_COL32(60, 30, 18, 230), 3 * k);
					dl->AddRect({ x, fy }, { x + 24 * k, fy + 24 * k }, kGold, 3 * k, 0, 1.2f * k);
					TxtC(dl, g_num, 15 * k, x + 12 * k, fy + 3 * k, kParch, key);
					Txt(dl, g_body, 15 * k, { x + 30 * k, fy + 3 * k }, IM_COL32(214, 204, 182, 230), what);
				};
				if (s.lootNote.empty() || owned) {
					cap(a.x + 16 * k, g_padLast ? "A" : "E", owned ? "Steal" : "Take");
					cap(a.x + 126 * k, g_padLast ? "X" : "R", owned ? "Steal all" : "Take all");
				} else if (s.lootNote == "Locked") {
					cap(a.x + 16 * k, g_padLast ? "A" : "E", "Pick the lock");
				}
			}

			// The quests' targets in the world (Skyrim's floating quest markers, which are turned off, in our style): a
			// small burning diamond over each, its distance under it, the quest's name when you look right at it
			if (!Hud::kEdgeHud && !s.perkMenu) {
				const ImU32 col = IM_COL32(236, 168, 72, 255), dark = IM_COL32(20, 12, 8, 230);
				const float pulse = 0.75f + 0.25f * std::sin(now * 3.0f);
				for (const auto& q : s.qmarks) {
					const ImVec2 p{ q.x * size.x, q.y * size.y };
					if (!q.front || p.x < 40 * k || p.x > size.x - 40 * k || p.y < 60 * k || p.y > size.y - 40 * k) {
						continue;
					}
					const float r = std::clamp(15.0f * 2500.0f / std::max(800.0f, q.dist), 9.0f, 15.0f) * k;
					for (int i = 3; i >= 1; --i) {
						const float g = r * (1.0f + 0.45f * i);
						dl->AddQuadFilled({ p.x, p.y - g }, { p.x + g * 0.7f, p.y }, { p.x, p.y + g }, { p.x - g * 0.7f, p.y }, Fade(col, 0.07f * pulse));
					}
					dl->AddQuadFilled({ p.x, p.y - r }, { p.x + r * 0.7f, p.y }, { p.x, p.y + r }, { p.x - r * 0.7f, p.y }, dark);
					dl->AddQuad({ p.x, p.y - r }, { p.x + r * 0.7f, p.y }, { p.x, p.y + r }, { p.x - r * 0.7f, p.y }, col, 2.0f * k);
					const float c = r * 0.42f;
					dl->AddQuadFilled({ p.x, p.y - c }, { p.x + c * 0.7f, p.y }, { p.x, p.y + c }, { p.x - c * 0.7f, p.y }, Fade(IM_COL32(255, 210, 120, 255), pulse));
					TxtC(dl, g_num, 14 * k, p.x, p.y + r + 6 * k, IM_COL32(220, 196, 150, 210), std::to_string(static_cast<int>(q.dist * 0.01428f)) + " m");
					if (std::abs(q.x - 0.5f) < 0.10f && std::abs(q.y - 0.5f) < 0.12f && !q.label.empty()) {
						TxtC(dl, g_title, 17 * k, p.x, p.y - r - 30 * k, IM_COL32(236, 222, 190, 235), q.label, 1.5f * k, col);
					}
				}
			}

			// (Dec 22, Nightfall) inside your own shadow the world goes dim and cold at its edges - never the middle
			if (const float sh = g_shade.load(); sh > 0.01f) {
				const ImU32 r = IM_COL32(4, 7, 13, static_cast<int>(205 * sh)), z = IM_COL32(4, 7, 13, 0);
				dl->AddRectFilledMultiColor({ 0, 0 }, { size.x, size.y * 0.34f }, r, r, z, z);
				dl->AddRectFilledMultiColor({ 0, size.y * 0.66f }, size, z, z, r, r);
				dl->AddRectFilledMultiColor({ 0, 0 }, { size.x * 0.28f, size.y }, r, z, z, r);
				dl->AddRectFilledMultiColor({ size.x * 0.72f, 0 }, size, z, r, r, z);
			}
			// Damage vignette. (Noah: "make that more subtle - a light red border around the screen, not covering the whole
			// screen") a thin soft red edge when hurt (a little deeper when low), never reaching in past 7% of the screen
			const float hpFrac = s.hpMax > 0 ? s.hp / s.hpMax : 1.0f;
			const float hurt = std::max(std::clamp(s.hurtTime, 0.0f, 1.0f) * 0.7f + std::clamp(s.kickT / 0.35f, 0.0f, 1.0f) * 0.5f, std::clamp((0.35f - hpFrac) / 0.35f, 0.0f, 1.0f) * (0.45f + 0.15f * std::sin(now * 4)));  // (a big blow: a moment deeper)
			if (hurt > 0.01f) {
				const ImU32 r = IM_COL32(210, 30, 30, static_cast<int>(105 * hurt)), z = IM_COL32(210, 30, 30, 0);
				const float e = size.y * (0.045f + 0.025f * hurt);
				dl->AddRectFilledMultiColor({ 0, 0 }, { size.x, e }, r, r, z, z);
				dl->AddRectFilledMultiColor({ 0, size.y - e }, size, z, z, r, r);
				dl->AddRectFilledMultiColor({ 0, 0 }, { e, size.y }, r, z, z, r);
				dl->AddRectFilledMultiColor({ size.x - e, 0 }, size, z, r, r, z);
			}

			if (g_edge > 0.01f && std::chrono::steady_clock::now() - g_edgeAt < std::chrono::milliseconds(200)) {   // (the crushed rune's light, drawn into you)
				const int cr = (g_edgeRgb >> 16) & 255, cg = (g_edgeRgb >> 8) & 255, cb = g_edgeRgb & 255;
				const ImU32 r = IM_COL32(cr, cg, cb, static_cast<int>(150 * std::min(1.0f, g_edge.load()))), z = IM_COL32(cr, cg, cb, 0);
				const float e = size.y * 0.20f;
				dl->AddRectFilledMultiColor({ 0, 0 }, { size.x, e }, r, r, z, z);
				dl->AddRectFilledMultiColor({ 0, size.y - e }, size, z, z, r, r);
				dl->AddRectFilledMultiColor({ 0, 0 }, { e, size.y }, r, z, z, r);
				dl->AddRectFilledMultiColor({ size.x - e, 0 }, size, z, r, r, z);
			}

			// Co-op: down (a bleed-out ring and the seconds left), dead (whom you watch), a friend to revive, friends down
			// (Noah, Dec 5: Quick Revive downs you as co-op does, alone too: the same screen - the drain, then its revive bar)
			const bool soloQuick = !Net::InLobby() && Party::QuickReviving();
			if (Net::InLobby() || soloQuick) {
				const auto pv = Party::Now();
				// where each friend is: a marker over them (their name, the distance), or at the screen's edge
				for (const auto& m : pv.marks) {
					const ImU32 col = m.life == Party::Life::Down ? IM_COL32(240, 70, 60, 255) : m.life == Party::Life::Dead ? IM_COL32(150, 150, 150, 220) : IM_COL32(110, 220, 255, 255);
					ImVec2      p{ m.x * size.x, m.y * size.y };
					const bool  on = m.front && p.x > 40 * k && p.x < size.x - 40 * k && p.y > 60 * k && p.y < size.y - 60 * k;
					if (!on) {  // off screen or behind: pinned to the edge, pointing the way
						ImVec2 d{ p.x - size.x / 2, p.y - size.y / 2 };
						if (!m.front) d = { -d.x, -d.y };
						const float len = std::max(1.0f, std::sqrt(d.x * d.x + d.y * d.y));
						d = { d.x / len, d.y / len };
						const float sx = (size.x / 2 - 50 * k) / std::max(0.001f, std::abs(d.x)), sy = (size.y / 2 - 70 * k) / std::max(0.001f, std::abs(d.y));
						const float t = std::min(sx, sy);
						p = { size.x / 2 + d.x * t, size.y / 2 + d.y * t };
					}
					// a player icon: a round badge with a figure in it, a soft pulse round it, the name and distance under it
					const float r = 17 * k, pulse = 0.5f + 0.5f * std::sin(static_cast<float>(ImGui::GetTime()) * 3.0f);
					const ImU32 colA = (col & 0x00FFFFFF) | (static_cast<ImU32>(70 + 60 * pulse) << 24);
					dl->AddCircleFilled(p, r + 7 * k * pulse, (col & 0x00FFFFFF) | (static_cast<ImU32>(40 * (1 - pulse)) << 24), 32);
					dl->AddCircleFilled(p, r, IM_COL32(12, 12, 18, 225), 32);
					dl->AddCircle(p, r, col, 32, 2.5f * k);
					dl->AddCircle(p, r + 3 * k, colA, 32, 1.5f * k);
					dl->AddCircleFilled({ p.x, p.y - r * 0.32f }, r * 0.26f, col, 16);  // head
					dl->PathArcTo({ p.x, p.y + r * 0.62f }, r * 0.52f, 3.1416f, 6.2832f, 16);  // shoulders
					dl->PathFillConvex(col);
					const std::string label = m.name + (m.cls >= 0 ? "  -  " + std::string(Classes::Name(m.cls)) : std::string()) + "   " + std::to_string(static_cast<int>(m.dist / 70.0f)) + " m";  // (their class)
					TxtC(dl, g_title, 18 * k, p.x, p.y + r + 6 * k, col, label);
					if (m.life == Party::Life::Down) {   // (Nov 29: "Other players should be able to see a downed players bar as it drains from any range with their name above the bar")
						const float bw = 150 * k, by = p.y - r - 18 * k;
						TxtC(dl, g_title, 17 * k, p.x, by - 26 * k, IM_COL32(245, 236, 222, 255), Upper(m.name), 1 * k, IM_COL32(0, 0, 0, 200));
						BleedBar(dl, { p.x, by }, bw, 7 * k, m.left / Party::kDownSeconds);
						if (m.help >= 0.0f) ReviveBar(dl, { p.x, by + 11 * k }, bw, 4 * k, m.help);
					}
				}
				if (pv.life == Party::Life::Down) {
					// (Noah, Nov 29) the death screen's bar, reversed: full, draining green - yellow - red over 45 s; held still while a friend
					// revives you, with their revive filling under it
					dl->AddRectFilled({ 0, 0 }, size, IM_COL32(60, 0, 0, 70));
					const ImVec2 c{ size.x / 2, size.y * 0.40f };
					const float  f = std::clamp(pv.left / Party::kDownSeconds, 0.0f, 1.0f);
					TxtC(dl, g_title, 44 * k, c.x, c.y - 70 * k, IM_COL32(230, 60, 50, 255), "YOU ARE DOWN", 3 * k, IM_COL32(120, 0, 0, 255));
					BleedBar(dl, { c.x, c.y }, 420 * k, 10 * k, f);
					TxtC(dl, g_num, 18 * k, c.x, c.y + 14 * k, IM_COL32(236, 226, 210, 235), std::to_string(static_cast<int>(std::ceil(pv.left))) + "s");
					if (pv.helpFrac >= 0.0f) {
						TxtC(dl, g_title, 24 * k, c.x, c.y + 50 * k, IM_COL32(150, 235, 255, 255), Upper(pv.helpName) + " IS REVIVING YOU", 1 * k, IM_COL32(0, 30, 50, 200));
						ReviveBar(dl, { c.x, c.y + 92 * k }, 320 * k, 8 * k, pv.helpFrac);
						TxtC(dl, g_num, 16 * k, c.x, c.y + 104 * k, IM_COL32(200, 230, 240, 220), std::to_string(static_cast<int>(std::ceil((1.0f - pv.helpFrac) * pv.helpSeconds))) + "s");
					} else if (soloQuick) {
						TxtC(dl, g_body, 20 * k, c.x, c.y + 50 * k, IM_COL32(220, 210, 196, 230), "Your Quick Revive Draught takes hold...");
					} else {
						TxtC(dl, g_body, 20 * k, c.x, c.y + 50 * k, IM_COL32(220, 210, 196, 230), "A friend can revive you: they stand by you and hold E (A on a controller)");
					}
				} else if (pv.life == Party::Life::Dead) {
					TxtC(dl, g_title, 34 * k, size.x / 2, size.y * 0.10f, IM_COL32(230, 60, 50, 255), "YOU DIED", 3 * k, IM_COL32(120, 0, 0, 255));
					TxtC(dl, g_body, 24 * k, size.x / 2, size.y * 0.10f + 46 * k, IM_COL32(230, 220, 205, 240),
						pv.watching.empty() ? std::string("No one left standing...") : "Watching " + pv.watching + "   \xE2\x97\x80 \xE2\x96\xB6 to switch");
					TxtC(dl, g_body, 20 * k, size.x / 2, size.y * 0.10f + 80 * k, IM_COL32(190, 180, 165, 220), "You rise again when a trial is complete, or at dawn");
				}
				// the party, left side under the night: each friend's badge, name, health and state (Edge: in the pause menu's Party page)
				if (!Hud::kEdgeHud && !soloQuick) {
					float py = (s.round > 0 ? (s.nightActive && s.nightEvent >= 0 ? 200.0f : 172.0f) : 60.0f) * k;  // (under the night's plaque)
					for (const auto& m : pv.marks) {
						const bool  down = m.life == Party::Life::Down, dead = m.life == Party::Life::Dead;
						const ImU32 col = down ? IM_COL32(240, 70, 60, 255) : dead ? IM_COL32(140, 140, 140, 230) : IM_COL32(110, 220, 255, 255);
						const ImVec2 a{ 34 * k, py }, b{ 300 * k, py + 44 * k };
						Panel(dl, a, b, k * 0.6f, 0.85f);
						const ImVec2 bc{ a.x + 22 * k, py + 22 * k };
						const float  br = 14 * k;
						dl->AddCircleFilled(bc, br, IM_COL32(12, 12, 18, 235), 28);
						dl->AddCircle(bc, br, col, 28, 2.0f * k);
						dl->AddCircleFilled({ bc.x, bc.y - br * 0.32f }, br * 0.27f, col, 14);
						dl->PathArcTo({ bc.x, bc.y + br * 0.64f }, br * 0.52f, 3.1416f, 6.2832f, 14);
						dl->PathFillConvex(col);
						Txt(dl, g_title, 17 * k, { a.x + 44 * k, py + 4 * k }, kParch, m.name);
						if (m.cls >= 0) {  // (the party sees each other's class)
							Txt(dl, g_body, 13 * k, { a.x + 44 * k + Measure(g_title, 17 * k, m.name).x + 8 * k, py + 7 * k }, kGoldDim, std::string(Classes::Name(m.cls)));
						}
						const std::string st = down ? "DOWN" : dead ? "FALLEN" : std::to_string(static_cast<int>(m.dist / 70.0f)) + " m";
						Txt(dl, g_num, 13 * k, { b.x - 12 * k - Measure(g_num, 13 * k, st).x, py + 6 * k }, col, st);
						const float bx0 = a.x + 44 * k, bx1 = b.x - 12 * k, by = py + 28 * k;
						dl->AddRectFilled({ bx0, by }, { bx1, by + 6 * k }, IM_COL32(30, 10, 10, 230), 1 * k);
						const float f = dead ? 0.0f : down ? 0.08f : std::clamp(m.hp, 0.0f, 1.0f);
						dl->AddRectFilledMultiColor({ bx0, by }, { bx0 + (bx1 - bx0) * f, by + 6 * k }, IM_COL32(220, 42, 36, 255), IM_COL32(220, 42, 36, 255), IM_COL32(110, 8, 10, 255), IM_COL32(110, 8, 10, 255));
						dl->AddRect({ bx0 - 1 * k, by - 1 * k }, { bx1 + 1 * k, by + 7 * k }, Fade(kGoldDim, 0.8f), 1 * k, 0, 1.0f * k);
						py += 52 * k;
					}
				}
				if (pv.life == Party::Life::Alive) {
					// a friend down: a blood-red alert under the compass, the seconds they have left draining, where they are
					float y = size.y * 0.14f;
					for (const auto& f : pv.fallen) {
						const float pulse = 0.5f + 0.5f * std::sin(now * 6.0f);
						const std::string head = Upper(f.name) + " IS DOWN";
						const float w = std::max(360 * k, Measure(g_title, 30 * k, head).x + 120 * k);
						const ImVec2 a{ size.x / 2 - w / 2, y }, b{ size.x / 2 + w / 2, y + 76 * k };
						dl->AddRectFilled({ a.x - 6 * k, a.y - 6 * k }, { b.x + 6 * k, b.y + 6 * k }, IM_COL32(200, 20, 20, static_cast<int>(40 + 60 * pulse)), 10 * k);
						Panel(dl, a, b, k);
						dl->AddRectFilled(a, { a.x + 5 * k, b.y }, IM_COL32(230, 50, 40, 255));
						// a skull
						const ImVec2 sc{ a.x + 38 * k, y + 38 * k };
						dl->AddCircleFilled({ sc.x, sc.y - 4 * k }, 15 * k, IM_COL32(236, 220, 200, 255), 24);
						dl->AddRectFilled({ sc.x - 8 * k, sc.y + 6 * k }, { sc.x + 8 * k, sc.y + 15 * k }, IM_COL32(236, 220, 200, 255), 2 * k);
						dl->AddCircleFilled({ sc.x - 5.5f * k, sc.y - 4 * k }, 4 * k, IM_COL32(120, 10, 10, 255), 12);
						dl->AddCircleFilled({ sc.x + 5.5f * k, sc.y - 4 * k }, 4 * k, IM_COL32(120, 10, 10, 255), 12);
						TxtC(dl, g_title, 30 * k, size.x / 2 + 20 * k, y + 8 * k, IM_COL32(245, 90, 70, 255), head, 2 * k, IM_COL32(100, 0, 0, 255));
						const float fl = std::clamp(f.left / Party::kDownSeconds, 0.0f, 1.0f);
						const float bx0 = a.x + 70 * k, bx1 = b.x - 20 * k, by = y + 50 * k;
						BleedBar(dl, { (bx0 + bx1) * 0.5f, by + 3 * k }, bx1 - bx0, 6 * k, fl);
						const std::string sub = std::to_string(static_cast<int>(std::ceil(f.left))) + "s to save them   -   " + std::to_string(static_cast<int>(f.dist / 70.0f)) + " m";
						TxtC(dl, g_body, 15 * k, size.x / 2 + 20 * k, by + 8 * k, IM_COL32(230, 214, 196, 230), sub);
						y += 92 * k;
					}
					if (pv.reviveFrac >= 0 && !pv.reviveName.empty()) {
						// (Nov 29: "both players should get a pop up that shows the revive 10s duration. like the bar fills up")
						const ImVec2 c{ size.x / 2, size.y * 0.62f };
						if (pv.reviveFrac > 0) {
							TxtC(dl, g_title, 24 * k, c.x, c.y - 40 * k, IM_COL32(150, 235, 255, 255), "REVIVING " + Upper(pv.reviveName), 1 * k, IM_COL32(0, 30, 50, 200));
							ReviveBar(dl, { c.x, c.y }, 320 * k, 8 * k, pv.reviveFrac);
							TxtC(dl, g_num, 16 * k, c.x, c.y + 12 * k, IM_COL32(200, 230, 240, 220), std::to_string(static_cast<int>(std::ceil((1.0f - pv.reviveFrac) * Party::kReviveSeconds))) + "s");
						}
						if (pv.reviveFrac <= 0) {
						const std::string tail = "to revive " + pv.reviveName;
						const float       tw = Measure(g_title, 24 * k, tail).x, gw = 34 * k;
						const float       x0 = c.x - (tw + gw + 60 * k) / 2;
						TxtC(dl, g_title, 24 * k, x0 + 22 * k, c.y + 42 * k, IM_COL32(230, 240, 230, 255), "Hold");
						if (g_padLast) {
							PadGlyph(dl, { x0 + 52 * k + gw / 2, c.y + 56 * k }, 14 * k, "A");
						} else {
							dl->AddRect({ x0 + 52 * k, c.y + 42 * k }, { x0 + 52 * k + gw - 6 * k, c.y + 70 * k }, kGold, 3 * k, 0, 1.4f * k);
							TxtC(dl, g_num, 18 * k, x0 + 52 * k + (gw - 6 * k) / 2, c.y + 45 * k, kParch, "E");
						}
						Txt(dl, g_title, 24 * k, { x0 + 60 * k + gw, c.y + 42 * k }, IM_COL32(230, 240, 230, 255), tail);
						}
					}
				}
			}

			// (Noah: night atmosphere) the sky reddens toward the night's last wave - a blood haze gathering at the top of
			// the screen, the moon's colour - and the lightning's flash at a wave's start
			if (s.nightActive && s.nightProgress > 0) {
				const float pr = s.nightProgress, pulse = 0.9f + 0.1f * std::sin(now * 0.6f);
				const ImU32 top = IM_COL32(150, 10, 18, static_cast<int>(70 * pr * pulse)), z = IM_COL32(150, 10, 18, 0);
				dl->AddRectFilledMultiColor({ 0, 0 }, { size.x, size.y * 0.42f }, top, top, z, z);
			}
			if (s.eggDark) {  // a hidden quest's dark: the world shrinks to a ring of sight
				const ImU32 e = IM_COL32(0, 0, 0, 225), z = IM_COL32(0, 0, 0, 0);
				const float w = size.y * 0.42f;
				dl->AddRectFilledMultiColor({ 0, 0 }, { size.x, w }, e, e, z, z);
				dl->AddRectFilledMultiColor({ 0, size.y - w }, size, z, z, e, e);
				dl->AddRectFilledMultiColor({ 0, 0 }, { w, size.y }, e, z, z, e);
				dl->AddRectFilledMultiColor({ size.x - w, 0 }, size, z, e, e, z);
			}
			if (false && s.lightningT > 0) {  // (Noah: "remove the white flash when a new wave starts") the thunder stays, the flash is gone
				const float t = 0.45f - s.lightningT;  // (a double flicker: a bright stroke, a gap, a weaker one)
				const float f = t < 0.06f ? 1.0f : t < 0.12f ? 0.2f : t < 0.2f ? 0.7f : std::max(0.0f, 0.7f * (0.45f - t) / 0.25f);
				const float soft = Settings::ReduceFlashes() ? 0.25f : 1.0f;
				dl->AddRectFilled({ 0, 0 }, size, IM_COL32(200, 220, 255, static_cast<int>(110 * f * s.lightningI * soft)));
			}

			// Event nights colour the screen: a red haze under the Blood Moon, grey murk on a Fog Night, ash, iron.
			// (Fog Night has no screen tint: its fog is real ground mist in the world, Director::TickMist.)
			if (s.nightActive && s.nightEvent >= 0 && s.nightEvent < static_cast<int>(gen::kEvents.size())) {
				const auto  t = gen::kEvents[s.nightEvent].tint;
				const int   r = (t >> 24) & 0xFF, g = (t >> 16) & 0xFF, b = (t >> 8) & 0xFF, a = t & 0xFF;
				const bool  fog = s.nightEvent == gen::kEvent_bloodfog;
				const float pulse = 0.85f + 0.15f * std::sin(now * 0.8f);
				// (Noah: the blood fog was overwhelming) no wash over the whole screen - only a light gradient in from the borders
				const ImU32 e = IM_COL32(r, g, b, std::min(255, static_cast<int>(a * (fog ? 1.6f : 1.3f) * pulse))), z = IM_COL32(r, g, b, 0);
				const float w = size.y * (fog ? 0.26f : 0.22f);
				dl->AddRectFilledMultiColor({ 0, 0 }, { size.x, w }, e, e, z, z);
				dl->AddRectFilledMultiColor({ 0, size.y - w }, size, z, z, e, e);
				dl->AddRectFilledMultiColor({ 0, 0 }, { w, size.y }, e, z, z, e);
				dl->AddRectFilledMultiColor({ size.x - w, 0 }, size, z, e, e, z);
			}

			// A freed shrine's wave: golden rings rolling out from it across the screen, a soft gold wash as it passes.
			if (s.pulseOn && s.pulseT > 0) {
				const ImVec2 c{ s.pulseX * size.x, s.pulseY * size.y };
				const float  el = 9.0f - 3.6f - s.pulseT;  // (Shops kPulseSeconds, kPulseCharge: shown from the burst)
				(void)c;  // (Noah: no gold rings any more - the wash, the sound and the music stay)
				const float wash = std::clamp(1.0f - el / 1.2f, 0.0f, 1.0f);
				dl->AddRectFilled({ 0, 0 }, size, IM_COL32(255, 220, 150, static_cast<int>(70 * wash)));
			}

			// (Noah: a wave counter) the rune dial under the compass: one rune per wave round a ring (the cleared ones lit,
			// the one being fought pulsing), the wave's number in the middle, "WAVE 4 / 9" and the dead still to fall beside
			// it, a themed wave's name over it. It flares as a wave begins; as one is cleared its ring cracks and fades.
			{
				static int   lastWave = 0;
				static float startT = 0, clearT = 0;
				static bool  wasRest = false;
				const float  dtw = ImGui::GetIO().DeltaTime;
				const bool   on = s.nightActive && s.waves > 0 && s.sanctuary.empty();  // (a sanctuary: nothing rises here)
				if (on && s.wave != lastWave) startT = 1.0f, lastWave = s.wave;
				if (on && s.waveRest > 0 && !wasRest) clearT = 1.0f;
				wasRest = on && s.waveRest > 0;
				if (!on) lastWave = 0;
				startT = std::max(0.0f, startT - dtw * 1.2f);
				clearT = std::max(0.0f, clearT - dtw * 0.9f);
				if (on && !Hud::kEdgeHud) {  // (Edge UI: the wave sits in the night's box, top-left - below)
					const ImVec2 c{ size.x * 0.5f - 92 * k, (s.questTitle.empty() || s.perkMenu ? 128 : (Hud::kEdgeHud ? 250 : 192)) * k };  // (below a trial's line)
					const float  R = 26 * k, flare = startT * startT;
					Panel(dl, { c.x - R - 14 * k, c.y - R - 10 * k }, { c.x + R + 196 * k, c.y + R + 10 * k }, k * 0.6f, 0.85f);
					dl->AddCircleFilled(c, R + 4 * k, kNavy, 40);
					const int   n = std::clamp(s.waves, 1, 40);
					const float crack = clearT;
					for (int i = 0; i < n; ++i) {
						const float a0 = -1.5708f + 6.2832f * i / n + 0.05f, a1 = -1.5708f + 6.2832f * (i + 1) / n - 0.05f;
						const bool  done = i + 1 < s.wave || (i + 1 == s.wave && s.waveRest > 0);
						const bool  cur = i + 1 == s.wave && s.waveRest <= 0;
						float       alpha = done ? 0.95f : cur ? 0.55f + 0.45f * std::sin(now * 5.0f) : 0.22f;
						if (i + 1 == s.wave && crack > 0) alpha *= 0.4f + 0.6f * (1.0f - crack);  // (cleared: the ring cracks)
						const float rr = R + (i + 1 == s.wave ? (crack * 5 + flare * 6) * k : 0.0f);
						dl->PathArcTo(c, rr, a0, a1, 6);
						dl->PathStroke(Fade(cur || done ? kRune : kIce, alpha), 0, (cur ? 4.0f : 3.0f) * k);
					}
					if (flare > 0) {
						dl->AddCircle(c, R + (10 + 30 * (1 - startT)) * k, IM_COL32(196, 170, 112, static_cast<int>(200 * flare)), 48, 3.0f * k);
					}
					TxtC(dl, g_num, 26 * k, c.x, c.y - 15 * k, kIce, std::to_string(s.wave), 2 * k, kRune);
					const float tx = c.x + R + 16 * k;
					const bool  themed = !s.waveTheme.empty();
					if (themed) {
						Txt(dl, g_title, 15 * k, { tx, c.y - R - 2 * k }, s.waveThemeColor ? s.waveThemeColor : IM_COL32(255, 90, 60, 255), s.waveTheme, 1.5f * k, IM_COL32(0, 0, 0, 255));
					}
					Txt(dl, g_title, 20 * k, { tx, c.y - (themed ? 8 : 16) * k }, kIce, fmt::format("WAVE {} / {}", s.wave, s.waves), 1.5f * k, kRune);
					const std::string sub = s.waveRest > 0 ? fmt::format("NEXT WAVE IN {:.0f}", std::ceil(s.waveRest)) : fmt::format("{} LEFT", std::max(0, s.waveLeft));
					Txt(dl, g_body, 15 * k, { tx, c.y + (themed ? 14 : 8) * k }, Fade(kRune, 0.95f), sub);
				}
			}

			// Night counter, top-left: the nights cut into a dark plaque in blood - each mark a brush stroke, thick in the
			// middle and tapering at the ends, wet (a sheen runs along it, a drop gathers and falls from its foot), groups of
			// five struck through. The newest is cut in with a flare when its night begins. From night 11, the numeral.
			// (Noah: "the wave marker overlaps the compass - one box on the top left, to match the new UI") Edge UI: the night
			// and its wave in one panel - NIGHT n over a hairline, the night's kind at its right; the wave's rune ring with its
			// number, WAVE x / y and the dead still to fall (or the breath before the next) under it
			// (Noah: hidden until a class is chosen - the essence, the perks and the night's box)
			const bool classChosen = Classes::Get() >= 0;
			static float leftFoot = 0;   // (the quests stack under the night's box, top-left)
			leftFoot = 0;
			// (Noah, Dec 5: "I'm pretty sure the night counter is invisible" - it waited for the first night) from the moment a class is chosen
			if (Hud::kTally && s.round >= 0 && classChosen) {
				leftFoot = TallyNight(dl, s, size, roundFlash);
			} else if (Hud::kEdgeHud && s.round > 0 && classChosen) {
				// (Noah, Nov 26 doc: his Plain number - "smaller text and make it cleaner and more centered in the top left corner")
				// NIGHT in small spaced capitals, the number under it, the wave and the dead still to fall under that; the night's
				// kind beside the number in its tint. No moon, no frame: a soft shadow behind
				const bool   waveOn = s.nightActive && s.waves > 0 && s.sanctuary.empty();
				const bool   ev = s.nightActive && s.nightEvent >= 0 && s.nightEvent < static_cast<int>(gen::kEvents.size());
				const float  flash = std::clamp(roundFlash, 0.0f, 1.0f);
				const ImVec2 p{ 40 * k, 32 * k };   // (Nov 26 night: "make it larger as well as the quests under it")
				const std::string lab = s.nightActive ? "N I G H T" : "N I G H T S   S U R V I V E D";
				const std::string num = std::to_string(s.round);
				const std::string sub = waveOn && s.waveRest <= 0 ? fmt::format("Wave {} / {}  \xC2\xB7  {} left", s.wave, s.waves, std::max(0, s.waveLeft)) : waveOn ? fmt::format("Wave {} / {}", std::min(s.wave + 1, s.waves), s.waves) : std::string();
				const std::string evLab = ev ? Upper(std::string(gen::kEvents[s.nightEvent].label)) : std::string();
				const float numPx = 42 * k, numW = Measure(g_num, numPx, num).x;
				const float w = std::max({ Measure(g_body, 12 * k, lab).x, numW + (ev ? 12 * k + Measure(g_body, 12 * k, evLab).x : 0.0f), Measure(g_body, 15 * k, sub).x });
				const float foot = p.y + 16 * k + numPx + (sub.empty() ? 4 : 24) * k + (s.waveTheme.empty() || !waveOn ? 0 : 20) * k;
				leftFoot = foot;
				dl->AddRectFilledMultiColor({ 0, 0 }, { p.x + w + 60 * k, foot + 10 * k }, IM_COL32(0, 0, 0, 80), IM_COL32(0, 0, 0, 0), IM_COL32(0, 0, 0, 0), IM_COL32(0, 0, 0, 50));
				Txt(dl, g_body, 12 * k, p, IM_COL32(184, 180, 168, 230), lab, 1 * k, IM_COL32(0, 0, 0, 200));
				const ImU32 nc = flash > 0 ? IM_COL32(255, static_cast<int>(235 - 60 * flash), static_cast<int>(225 - 120 * flash), 255) : IM_COL32(236, 235, 230, 255);
				Txt(dl, g_num, numPx, { p.x - 1 * k, p.y + 15 * k }, nc, num, 1.2f * k, IM_COL32(0, 0, 0, 200));
				if (ev) {
					const auto  t = gen::kEvents[s.nightEvent].tint;
					const ImU32 c = IM_COL32(std::min(255, static_cast<int>(((t >> 24) & 0xFF) * 1.6f) + 60), std::min(255, static_cast<int>(((t >> 16) & 0xFF) * 1.6f) + 60), std::min(255, static_cast<int>(((t >> 8) & 0xFF) * 1.6f) + 60), 255);
					Txt(dl, g_body, 12 * k, { p.x + numW + 14 * k, p.y + 15 * k + numPx * 0.42f }, c, evLab, 1 * k, IM_COL32(0, 0, 0, 200));
				}
				if (!sub.empty()) Txt(dl, g_body, 15 * k, { p.x, p.y + 18 * k + numPx }, IM_COL32(201, 197, 186, 235), sub, 1 * k, IM_COL32(0, 0, 0, 200));
				if (waveOn && !s.waveTheme.empty()) Txt(dl, g_body, 13 * k, { p.x, p.y + 40 * k + numPx }, s.waveThemeColor ? s.waveThemeColor : IM_COL32(255, 90, 60, 255), Upper(s.waveTheme), 1 * k, IM_COL32(0, 0, 0, 200));
			}
			if (!Hud::kEdgeHud && s.round > 0) {
				const ImVec2 p{ 40 * k, 20 * k };
				const int    shown = s.round <= 10 ? s.round : 0;
				const float  h = 64 * k, step = 17 * k, gap = 24 * k, top = p.y + 34 * k;
				const int    groups = (shown + 4) / 5;
				const float  plateW = shown > 0 ? std::max(150 * k, 16 * k + (shown - groups) * step + groups * gap + 18 * k) : 150 * k;
				Panel(dl, { p.x - 10 * k, p.y - 6 * k }, { p.x + plateW, top + h + (s.nightActive && s.nightEvent >= 0 ? 44 : 16) * k }, k * 0.7f, 0.8f);  // (the wave itself: the rune dial under the compass)
				Txt(dl, g_title, 19 * k, { p.x + 4 * k, p.y + 2 * k }, Fade(kGold, 0.9f), s.nightActive ? "NIGHT" : "NIGHTS SURVIVED");
				dl->AddLine({ p.x + 4 * k, p.y + 27 * k }, { p.x + plateW - 14 * k, p.y + 27 * k }, Fade(kGoldDim, 0.7f), 1.0f * k);
				const float draw = std::clamp(1.0f - (roundFlash - 1.5f), 0.0f, 1.0f);  // the newest is cut in
				BloodTallies(dl, { p.x + 12 * k, top }, h, step, gap, 4.2f * k, shown, std::clamp(1.0f - (roundFlash - 1.5f), 0.0f, 1.0f), roundFlash > 0, k, now);
				if (s.round > 10) {  // from night 11: the count in blood-red numerals, breathing
					const float  br = 0.75f + 0.25f * std::sin(now * 1.6f);
					const ImU32  col = roundFlash > 0 ? IM_COL32(255, 60, 40, 255) : IM_COL32(170, 18, 18, 255);
					Txt(dl, g_title, 68 * k, { p.x + 6 * k, top - 8 * k }, Fade(col, std::max(0.35f, draw) * br), std::to_string(s.round), 4 * k * br, IM_COL32(255, 40, 20, 255));
				}
				if (s.nightActive && s.nightEvent >= 0 && s.nightEvent < static_cast<int>(gen::kEvents.size())) {
					const auto  t = gen::kEvents[s.nightEvent].tint;
					const ImU32 c = IM_COL32(std::min(255, static_cast<int>(((t >> 24) & 0xFF) * 1.6f) + 60), std::min(255, static_cast<int>(((t >> 16) & 0xFF) * 1.6f) + 60), std::min(255, static_cast<int>(((t >> 8) & 0xFF) * 1.6f) + 60), 255);
					Txt(dl, g_title, 22 * k, { p.x + 4 * k, top + h + 12 * k }, c, std::string(gen::kEvents[s.nightEvent].label), 2 * k, c);
				}
			}

			// Points: small and clean in the very bottom-left corner - a gold septim and the count, on a shadow that
			// fades out to the right (no frame)
			if (classChosen) {
				static float shownPts = 0;
				shownPts += (s.points - shownPts) * std::min(1.0f, dt * 9.0f);
				if (std::abs(s.points - shownPts) < 1.0f) shownPts = static_cast<float>(s.points);
				const bool        rising = shownPts < s.points - 0.5f;
				// (Noah, Nov 28, the workshop's Cursed Essence: "use the current Cursed essence UI our old blue look and kill pops") the
				// blue soul in its turning dragon-script, the number beside it and each kill's essence flying in - with Ember Tally
				// too, in its bottom-right corner (the brews keep the left); the kill pops stay, each kill's essence rising where it fell
				if (Hud::kTally) TallyKillPops(dl, s, size);
				const std::string num = std::to_string(static_cast<int>(std::lround(shownPts)));
				const float       numW = Measure(g_num, 26 * k, num).x;
				const float       foot = size.y;  // (Noah: "move the cursed essence box down to the bottom corner" - Edge UI's shout meter is gone from it)
				const bool        onRight = Hud::kTally;
				const ImVec2      coin{ onRight ? size.x - 40 * k : 40 * k, foot - 36 * k };
				const float       w = 70 * k + std::max(numW, Measure(g_body, 11 * k, "CURSED ESSENCE").x);
				{
				if (!Hud::kTally) dl->AddRectFilledMultiColor({ 0, foot - 76 * k }, { w + 70 * k, foot }, IM_COL32(0, 0, 0, Hud::kEdgeHud ? 60 : 90), IM_COL32(0, 0, 0, 0), IM_COL32(0, 0, 0, 0), IM_COL32(0, 0, 0, Hud::kEdgeHud ? 90 : 140));
				// (Noah: their own essence, not septims - "Cursed Essence", animated) a soul burning in Alduin's curse,
				// ringed by turning dragon-script (Dec 11, 12:01: his own video, "make this the new cursed essence visual" - the dark-blue
				// vortex in its ring of runes, tools/essence_video.py: an 11x10 flipbook, 109 frames at 24 a second, looping)
				const float cr = 15 * k;
				if (g_essence) {
					const int   fr = static_cast<int>(now * 24.0f) % 109;
					const float uu = (fr % 11) / 11.0f, vv = (fr / 11) / 10.0f;
					const float hh = cr * (rising ? 2.45f : 2.2f);
					dl->AddCircleFilled(coin, hh * 0.9f, IM_COL32(0, 0, 0, 110), 40);
					dl->AddImage(ImTextureID(reinterpret_cast<std::uintptr_t>(g_essence)), { coin.x - hh, coin.y - hh }, { coin.x + hh, coin.y + hh }, { uu, vv }, { uu + 1.0f / 11.0f, vv + 1.0f / 10.0f });
					if (rising) {
						dl->AddCircleFilled(coin, hh * 1.05f, IM_COL32(70, 140, 255, 40), 40);
					}
				} else {  // (the texture missing: the old mote)
					dl->AddCircleFilled(coin, cr * (rising ? 2.1f : 1.6f), IM_COL32(140, 90, 255, rising ? 70 : 36), 32);
					dl->AddCircleFilled(coin, cr * 0.82f, IM_COL32(150, 110, 255, 255), 40);
					dl->AddCircleFilled({ coin.x, coin.y + cr * 0.05f }, cr * 0.55f, IM_COL32(230, 215, 255, 255), 32);
				}
				const float tx = onRight ? coin.x - cr - 22 * k - numW : coin.x + cr + 22 * k;
				const float lx = onRight ? coin.x - cr - 23 * k - Measure(g_body, 11 * k, "CURSED ESSENCE").x : coin.x + cr + 23 * k;
				Txt(dl, g_num, 26 * k, { tx, coin.y - 9 * k }, rising ? IM_COL32(200, 228, 255, 255) : kParch, num, rising ? 2 * k : 1.2f * k, rising ? IM_COL32(90, 150, 255, 255) : IM_COL32(0, 0, 0, 220));
				Txt(dl, g_body, 11 * k, { lx, coin.y - 23 * k }, IM_COL32(150, 195, 255, 230), "CURSED ESSENCE", 1 * k, IM_COL32(0, 0, 0, 200));
				for (const auto& m : s.motes) {  // the kills' essence, flying in
					if (m[2] >= 0.75f) continue;
					const float u = std::clamp(m[2] / 0.75f, 0.0f, 1.0f), e = u * u * (3 - 2 * u);
					const ImVec2 from{ m[0] * size.x, m[1] * size.y };
					const ImVec2 mid{ (from.x + coin.x) * 0.5f, std::min(from.y, coin.y) - 120 * k };
					const float  iu = 1 - e;
					const ImVec2 p{ iu * iu * from.x + 2 * iu * e * mid.x + e * e * coin.x, iu * iu * from.y + 2 * iu * e * mid.y + e * e * coin.y };
					const float  r = (5.5f - 2.5f * e) * k;
					dl->AddCircleFilled(p, r * 2.6f, IM_COL32(80, 150, 255, 60), 16);   // (Noah, Nov 28: blue, as the essence is)
					dl->AddCircleFilled(p, r, IM_COL32(170, 210, 255, 235), 16);
					dl->AddCircleFilled(p, r * 0.45f, IM_COL32(245, 250, 255, 255), 10);
				}
				if (s.gainTime > 0) {
					const std::string g = (s.lastGain > 0 ? "+" : "") + std::to_string(s.lastGain);
					const float       rise = (1.0f - s.gainTime) * 22 * k;
					Txt(dl, g_num, 20 * k, { onRight ? coin.x - cr - 9 * k - Measure(g_num, 20 * k, g).x : coin.x + cr + 9 * k, coin.y - 52 * k - rise }, Fade(s.lastGain < 0 ? IM_COL32(230, 60, 50, 255) : IM_COL32(170, 210, 255, 255), s.gainTime), g, 1.2f * k, IM_COL32(0, 0, 0, 200));
				}
				if (s.styleTime > 0 && !s.styleTag.empty()) {  // (Noah: points for style) its tag over the septims
					const float a = std::min(1.0f, s.styleTime / 0.4f), pop = 1.0f + 0.25f * std::max(0.0f, s.styleTime - 1.5f) / 0.3f;
					Txt(dl, g_title, 18 * k * pop, { onRight ? coin.x - cr - 9 * k - Measure(g_title, 18 * k * pop, s.styleTag).x : coin.x + cr + 9 * k, coin.y - 84 * k }, Fade(kRune, a), s.styleTag, 2.0f * k, IM_COL32(20, 60, 140, 255));
				}
				}   // (the old essence corner: not with Ember Tally)
			}

			// Health / magicka / stamina: one forged plate, bottom centre - health the long blood bar in the middle (tenths
			// notched in, its number on it, a pale wound trailing each hit, a red pulse when it runs low), magicka on the
			// left and stamina on the right, all three draining from the left, each with its sigil; the perks sit above in sockets
			// and a new draught bursts in (its name rising over the row).
			if ((!Hud::kEdgeHud || Hud::kOwnBars) && s.hpMax > 0) {
				auto ease = [&](float& g, float v) { g = v > g ? v : std::max(v, g - dt * 0.35f); };
				ease(hpGhost, hpFrac);
				const float mpF = s.mpMax > 0 ? std::clamp(s.mp / s.mpMax, 0.0f, 1.0f) : 0, spF = s.spMax > 0 ? std::clamp(s.sp / s.spMax, 0.0f, 1.0f) : 0;
				ease(mpGhost, mpF), ease(spGhost, spF);
				const float cx = size.x * 0.5f, y = size.y - 64 * k, hw = 360 * k, sw = 220 * k, h = 16 * k, sh = 10 * k, gap = 30 * k;
				const float L = cx - hw / 2 - gap - sw - 26 * k, R = cx + hw / 2 + gap + sw + 26 * k;
				const float low = hpFrac < 0.3f ? (0.5f + 0.5f * std::sin(now * 7.0f)) * (1.0f - hpFrac / 0.3f) : 0.0f;
				// (Noah, Nov 27 workshop - the bars: "Hide when full, keep the current health magicka and stamina bars look") the plate
				// as it is, faded out once all three bars have stood full for two seconds (and the shout is ready); back the moment
				// any of them drops or a shout is spoken
				static float barsA = 1.0f, fullFor = 0.0f;
				{
					const bool full = s.hp >= s.hpMax - 0.5f && (s.mpMax <= 0 || s.mp >= s.mpMax - 0.5f) && (s.spMax <= 0 || s.sp >= s.spMax - 0.5f) && ShoutCdShown(s.shoutCd) <= 0.001f;
					fullFor = full ? fullFor + dt : 0.0f;
					const float want = fullFor > 2.0f ? 0.0f : 1.0f;
					barsA += (want - barsA) * std::min(1.0f, dt * (want > barsA ? 10.0f : 2.5f));
				}
				const int barsV0 = dl->VtxBuffer.Size;
				// the plate: black iron with a bronze rim, points at both ends
				// (Noah's pick, Nov 29 afternoon: the stat bars "A, Tempered" - his own, finished more finely: the iron shaded top to
				// bottom with a fine inner rim; a glow, a bevel and a bright leading edge on every bar; magicka and stamina's numbers
				// while they're down; bronze diamonds where the bars meet; a keystone in the rim, frost-bright when the shout is ready)
				{
					const float t = y - 13 * k, b = y + h + 13 * k, m = (t + b) * 0.5f;
					const ImVec2 plate[6] = { { L - 18 * k, m }, { L, t }, { R, t }, { R + 18 * k, m }, { R, b }, { L, b } };
					dl->AddConvexPolyFilled(plate, 6, IM_COL32(8, 7, 9, 200));
					dl->AddRectFilledMultiColor({ L, t + 1 * k }, { R, m }, IM_COL32(26, 23, 28, 120), IM_COL32(26, 23, 28, 120), IM_COL32(26, 23, 28, 0), IM_COL32(26, 23, 28, 0));
					dl->AddPolyline(plate, 6, Fade(kGold, 0.75f), ImDrawFlags_Closed, 1.4f * k);
					const ImVec2 inner[6] = { { L - 13 * k, m }, { L + 3 * k, t + 3 * k }, { R - 3 * k, t + 3 * k }, { R + 13 * k, m }, { R - 3 * k, b - 3 * k }, { L + 3 * k, b - 3 * k } };
					dl->AddPolyline(inner, 6, IM_COL32(255, 226, 170, 40), ImDrawFlags_Closed, 1.0f * k);
				}
				// one bar: its trough, the trailing wound, the fill (lit top, deep bottom), a sheen, notches
				const auto bar = [&](float x0, float w, float top, float bh, float f, float ghost, ImU32 lit, ImU32 deep, bool fromRight, int notches) {
					const float x1 = x0 + w;
					dl->AddRectFilled({ x0 - 2 * k, top - 2 * k }, { x1 + 2 * k, top + bh + 2 * k }, IM_COL32(0, 0, 0, 200), 2 * k);
					dl->AddRectFilled({ x0, top }, { x1, top + bh }, IM_COL32(28, 12, 12, 230), 1 * k);
					const auto span = [&](float v) { return fromRight ? std::pair{ x1 - w * v, x1 } : std::pair{ x0, x0 + w * v }; };
					auto [g0, g1] = span(std::clamp(ghost, 0.0f, 1.0f));
					dl->AddRectFilled({ g0, top }, { g1, top + bh }, IM_COL32(236, 214, 178, 120));
					auto [f0, f1] = span(std::clamp(f, 0.0f, 1.0f));
					for (int gI = 3; gI >= 1; --gI) {   // (Tempered: a soft glow off the fill)
						const float gx = gI * 1.6f * k;
						dl->AddRectFilled({ f0 - (fromRight ? gx : 0), top - gx }, { f1 + (fromRight ? 0 : gx), top + bh + gx }, (lit & 0x00FFFFFF) | (static_cast<ImU32>(14) << 24), 3 * k);
					}
					dl->AddRectFilledMultiColor({ f0, top }, { f1, top + bh }, lit, lit, deep, deep);
					dl->AddRectFilled({ f0, top + 1 * k }, { f1, top + bh * 0.38f }, IM_COL32(255, 255, 255, 34));
					dl->AddRectFilled({ f0, top + bh - 1.2f * k }, { f1, top + bh }, IM_COL32(0, 0, 0, 90));   // (the bevel's dark foot)
					if (f > 0.001f && f < 0.999f) {   // (the bright leading edge where it's draining)
						const float lx = fromRight ? f0 : f1;
						const ImU32 hot = (lit & 0x00FFFFFF) | 0xFF000000;
						dl->AddRectFilledMultiColor({ lx - 6 * k, top }, { lx, top + bh }, hot & 0x00FFFFFF, (hot & 0x00FFFFFF) | (140u << 24), (hot & 0x00FFFFFF) | (140u << 24), hot & 0x00FFFFFF);
						dl->AddRectFilled({ lx - 1.2f * k, top }, { lx, top + bh }, IM_COL32(255, 245, 230, 235));
					}
					for (int n = 1; n < notches; ++n) {
						const float nx = x0 + w * n / notches;
						dl->AddLine({ nx, top + 1 * k }, { nx, top + bh - 1 * k }, IM_COL32(0, 0, 0, 120), 1.0f * k);
					}
					dl->AddRect({ x0 - 2 * k, top - 2 * k }, { x1 + 2 * k, top + bh + 2 * k }, Fade(kGoldDim, 0.8f), 2 * k, 0, 1.0f * k);
				};
				// (Noah: all three drain from the right - full from the left end)
				bar(cx - hw / 2, hw, y, h, hpFrac, hpGhost, IM_COL32(220, 42, 36, 255), IM_COL32(110, 8, 10, 255), false, 10);  // 
				bar(cx - hw / 2 - gap - sw, sw, y + (h - sh) / 2, sh, mpF, mpGhost, IM_COL32(80, 150, 255, 255), IM_COL32(24, 52, 140, 255), false, 5);
				bar(cx + hw / 2 + gap, sw, y + (h - sh) / 2, sh, spF, spGhost, IM_COL32(110, 210, 90, 255), IM_COL32(30, 100, 30, 255), false, 5);
				if (low > 0) {  // running low: the health bar itself pulses red (Noah: just the bar - not a box round the plate)
					dl->AddRectFilled({ cx - hw / 2 - 2 * k, y - 2 * k }, { cx + hw / 2 + 2 * k, y + h + 2 * k }, IM_COL32(255, 40, 30, static_cast<int>(70 * low)), 2 * k);
					dl->AddRect({ cx - hw / 2 - 2 * k, y - 2 * k }, { cx + hw / 2 + 2 * k, y + h + 2 * k }, IM_COL32(255, 70, 50, static_cast<int>(220 * low)), 2 * k, 0, 1.6f * k);
				}
				{
					const std::string hpS = std::to_string(std::max(0, static_cast<int>(std::ceil(s.hp)))) + " / " + std::to_string(static_cast<int>(s.hpMax));
					TxtC(dl, g_num, 13 * k, cx + 1 * k, y + 1.5f * k, IM_COL32(0, 0, 0, 170), hpS);   // (Tempered: a shadow under it)
					TxtC(dl, g_num, 13 * k, cx, y + 0.5f * k, IM_COL32(255, 238, 220, 240), hpS);
					// magicka and stamina's own numbers, only while they're down
					const auto smallNum = [&](float bx, float cur, float mx) {
						if (mx <= 0 || cur >= mx - 0.5f) return;
						const std::string t2 = std::to_string(std::max(0, static_cast<int>(std::ceil(cur)))) + " / " + std::to_string(static_cast<int>(mx));
						const float ty2 = y + (h - sh) / 2 - 1.5f * k;
						TxtC(dl, g_num, 10 * k, bx + 0.8f * k, ty2 + 0.8f * k, IM_COL32(0, 0, 0, 190), t2);
						TxtC(dl, g_num, 10 * k, bx, ty2, IM_COL32(255, 244, 230, 235), t2);
					};
					smallNum(cx - hw / 2 - gap - sw / 2, s.mp, s.mpMax);
					smallNum(cx + hw / 2 + gap + sw / 2, s.sp, s.spMax);
					for (const float sx : { -1.0f, 1.0f }) {   // the bronze diamonds where the bars meet
						const ImVec2 dc{ cx + sx * (hw / 2 + gap / 2), y + h * 0.5f };
						const float r4 = 4 * k;
						const ImVec2 dm[4] = { { dc.x, dc.y - r4 * 1.4f }, { dc.x + r4, dc.y }, { dc.x, dc.y + r4 * 1.4f }, { dc.x - r4, dc.y } };
						dl->AddConvexPolyFilled(dm, 4, IM_COL32(40, 32, 22, 255));
						dl->AddPolyline(dm, 4, kGold, ImDrawFlags_Closed, 1.0f * k);
					}
				}
				// the sigils at the outer ends: an arcane seal for magicka, a whirlwind for stamina
				{
					const ImVec2 mc{ cx - hw / 2 - gap - sw - 14 * k, y + h * 0.5f }, sc{ cx + hw / 2 + gap + sw + 14 * k, y + h * 0.5f };
					const float  r = 9 * k;
					for (auto [c, col] : { std::pair{ mc, IM_COL32(90, 160, 255, 255) }, std::pair{ sc, IM_COL32(120, 220, 100, 255) } }) {
						dl->AddCircleFilled(c, r, IM_COL32(14, 12, 14, 255), 20);
						dl->AddCircle(c, r, kGold, 20, 1.3f * k);
						if (c.x < cx) {  // magicka: an arcane seal - a ring, a slowly turning star of two triangles, a bright eye
							const float rr = r * 0.66f, rot = now * 0.35f;
							dl->AddCircleFilled(c, r * 0.8f, IM_COL32(40, 80, 200, static_cast<int>(60 + 30 * std::sin(now * 2.0f))), 20);
							dl->AddCircle(c, rr, col, 20, 1.1f * k);
							for (int t = 0; t < 2; ++t) {
								ImVec2 tri[3];
								for (int v = 0; v < 3; ++v) {
									const float an = rot + t * 3.14159f + v * 2.0944f - 1.5708f;
									tri[v] = { c.x + std::cos(an) * rr, c.y + std::sin(an) * rr };
								}
								dl->AddPolyline(tri, 3, IM_COL32(170, 210, 255, 255), ImDrawFlags_Closed, 1.1f * k);
							}
							for (int q = 0; q < 4; ++q) {  // four rune ticks on the rim
								const float an = -rot * 1.5f + q * 1.5708f;
								dl->AddLine({ c.x + std::cos(an) * r * 0.74f, c.y + std::sin(an) * r * 0.74f }, { c.x + std::cos(an) * r * 0.9f, c.y + std::sin(an) * r * 0.9f }, col, 1.2f * k);
							}
							dl->AddCircleFilled(c, r * 0.17f, IM_COL32(230, 245, 255, 255), 10);
						} else {  // stamina: a whirlwind - two arms spiralling in to the eye, turning, with a wisp flung off each
							const float spin = now * 1.4f;
							for (int arm = 0; arm < 2; ++arm) {
								const float a0 = spin + arm * 3.1416f;
								constexpr int kN = 28;
								for (int q = 0; q < kN; ++q) {
									const float t0 = static_cast<float>(q) / kN, t1 = static_cast<float>(q + 1) / kN;
									const float ra = r * (0.12f + 0.7f * t0), rb = r * (0.12f + 0.7f * t1);   // the radius opens out along the arm
									const float aa = a0 + t0 * 4.4f, ab = a0 + t1 * 4.4f;                     // ~1.4 turns
									const int   al = static_cast<int>(255 * (0.35f + 0.65f * t0));
									dl->AddLine({ c.x + std::cos(aa) * ra, c.y + std::sin(aa) * ra * 0.92f }, { c.x + std::cos(ab) * rb, c.y + std::sin(ab) * rb * 0.92f },
										(col & 0x00FFFFFF) | (static_cast<ImU32>(al) << 24), (0.9f + 1.1f * t0) * k);
								}
								const float wa = a0 + 4.4f + 0.35f;  // the wisp at the arm's end
								dl->AddCircleFilled({ c.x + std::cos(wa) * r * 0.86f, c.y + std::sin(wa) * r * 0.8f }, 1.1f * k, col, 8);
							}
							dl->AddCircleFilled(c, r * 0.12f, IM_COL32(220, 255, 210, 255), 10);  // the eye
						}
					}
				}
				// (Noah: "the border should only turn blue after using a shout, and then it will fade away, starting from the center
				// of the bar to the tips of the edges. That blue border fading is the cooldown for the shout") the plate's rim is
				// the shout's cooldown: dark while the shout is ready; spoken, the whole rim lights blue, and as the cooldown runs
				// the blue goes out from the middle towards both points - the last of it at the tips is the last of the wait
				if (!s.shoutName.empty()) {
					const float t = y - 13 * k, b = y + h + 13 * k, m = (t + b) * 0.5f;
					// the four runs, each from the middle of an edge out to a point: top right, bottom right, top left, bottom left
					const ImVec2 runs[4][3] = { { { cx, t }, { R, t }, { R + 18 * k, m } }, { { cx, b }, { R, b }, { R + 18 * k, m } },
						{ { cx, t }, { L, t }, { L - 18 * k, m } }, { { cx, b }, { L, b }, { L - 18 * k, m } } };
					const auto seg = [&](const ImVec2* r, float s0, float s1, ImU32 col, float th) {
						if (s1 <= s0 + 0.001f) return;
						const float l0 = std::hypot(r[1].x - r[0].x, r[1].y - r[0].y), l1 = std::hypot(r[2].x - r[1].x, r[2].y - r[1].y), L01 = l0 + l1;
						const auto at = [&](float u) {
							const float d = u * L01;
							if (d <= l0) { const float q = l0 > 0 ? d / l0 : 0; return ImVec2{ r[0].x + (r[1].x - r[0].x) * q, r[0].y + (r[1].y - r[0].y) * q }; }
							const float q = l1 > 0 ? (d - l0) / l1 : 0;
							return ImVec2{ r[1].x + (r[2].x - r[1].x) * q, r[1].y + (r[2].y - r[1].y) * q };
						};
						ImVec2 pts[4];
						int n = 0;
						pts[n++] = at(s0);
						if (s0 * L01 < l0 && s1 * L01 > l0) pts[n++] = r[1];
						pts[n++] = at(s1);
						dl->AddPolyline(pts, n, col, 0, th);
					};
					const auto run = [&](float s0, float s1, float a) {  // a soft blue glow under a bright core, on all four runs
						for (const auto& r : runs) {
							seg(r, s0, s1, IM_COL32(60, 150, 255, static_cast<int>(70 * a)), 5.0f * k);
							seg(r, s0, s1, IM_COL32(150, 205, 255, static_cast<int>(235 * a)), 1.8f * k);
						}
					};
					// what is left of the cooldown is what is still lit, from the tips in: s in [1 - cd, 1] of each run
					if (ShoutCdShown(s.shoutCd) > 0.001f) run(std::clamp(1.0f - ShoutCdShown(s.shoutCd), 0.0f, 1.0f), 1.0f, 0.9f);
					// (Tempered) the shout's keystone at the top of the rim: dark while it comes back, frost-bright when it's ready
					const bool ready = ShoutCdShown(s.shoutCd) <= 0.001f;
					const ImVec2 kc{ cx, t };
					const float r2 = 9 * k;
					const ImVec2 ko[4] = { { kc.x, kc.y - r2 * 1.25f }, { kc.x + r2, kc.y }, { kc.x, kc.y + r2 * 1.25f }, { kc.x - r2, kc.y } };
					const ImVec2 ki[4] = { { kc.x, kc.y - r2 * 0.7f }, { kc.x + r2 * 0.55f, kc.y }, { kc.x, kc.y + r2 * 0.7f }, { kc.x - r2 * 0.55f, kc.y } };
					dl->AddConvexPolyFilled(ko, 4, IM_COL32(20, 18, 22, 255));
					dl->AddPolyline(ko, 4, kGold, ImDrawFlags_Closed, 1.3f * k);
					if (ready) {
						const float pulse = 0.75f + 0.25f * std::sin(now * 2.6f);
						dl->AddCircleFilled(kc, r2 * 1.3f, IM_COL32(120, 190, 255, static_cast<int>(50 * pulse)), 20);
					}
					dl->AddConvexPolyFilled(ki, 4, ready ? IM_COL32(160, 212, 255, 255) : IM_COL32(40, 46, 60, 255));
				}
				if (barsA < 0.999f) {   // (everything the plate drew, faded together)
					for (int i = barsV0; i < dl->VtxBuffer.Size; ++i) {
						auto& c = dl->VtxBuffer[i].col;
						const auto al = static_cast<ImU32>(static_cast<float>((c >> IM_COL32_A_SHIFT) & 0xFF) * barsA);
						c = (c & ~IM_COL32_A_MASK) | (al << IM_COL32_A_SHIFT);
					}
				}
				if (Hud::kTally && classChosen) TallyBrews(dl, s, size, g_perkIcons.data(), g_perkIcons.size());   // (Ember Tally: bottom left)
				if (!Hud::kTally) {  // (Noah: "move the perk icons to above my health bar, centered")
				// perk row: sockets, the draughts in them; a new draught bursts in
				static std::array<int, 32>   lastStacks{};
				static std::array<float, 32> burst{};
				static bool                  seeded = false;
				for (int i = 0; i < static_cast<int>(gen::kPerks.size()) && i < 32; ++i) {
					if (seeded && s.perkStacks[i] > lastStacks[i]) {
						burst[i] = 1.4f;
					}
					lastStacks[i] = s.perkStacks[i];
					burst[i] = std::max(0.0f, burst[i] - dt);
				}
				seeded = true;
				int n = 0;
				for (int i = 0; i < static_cast<int>(gen::kPerks.size()); ++i) {
					n += (s.perks >> i) & 1;
				}
				const float r = 19 * k, pg = 48 * k;
				// (Noah: "the perk slots should be visible somewhere like maybe an outline of the perk icons greyed out and barely
				// visible centered above the health bar") all four slots in the row: the held brews first, then the open slots as a
				// faint outline, the locked ones fainter still
				const int   slotsAll = gen::kMaxPerks, slotsOpen = std::clamp(s.perkSlots, 0, slotsAll);
				{
					const float py = y - 46 * k;
					float       sx = cx - (std::max(n, slotsAll) - 1) * pg * 0.5f + n * pg;
					for (int q = n; q < slotsAll; ++q, sx += pg) {
						const bool open = q < slotsOpen;
						dl->AddCircleFilled({ sx, py }, r + 5 * k, IM_COL32(8, 7, 9, open ? 70 : 35), 40);
						dl->AddCircle({ sx, py }, r + 5 * k, Fade(kGoldDim, open ? 0.35f : 0.14f), 40, 1.2f * k);
						dl->AddCircle({ sx, py }, r * 0.72f, Fade(kGoldDim, open ? 0.22f : 0.08f), 32, 1.0f * k);
					}
				}
				float       x = cx - (std::max(n, slotsAll) - 1) * pg * 0.5f;
				for (int i = 0; i < static_cast<int>(gen::kPerks.size()); ++i) {
					if (!((s.perks >> i) & 1)) {
						continue;
					}
					const float py = y - 46 * k;
					const auto  c = gen::kPerkColor[i];
					const int   cr = (c >> 24) & 0xFF, cg = (c >> 16) & 0xFF, cb = (c >> 8) & 0xFF;
					const float bt = i < 32 ? burst[i] / 1.4f : 0.0f;                // 1 at the moment it's bought, down to 0
					const float pop = 1.0f + 0.9f * bt * bt;
					dl->AddCircleFilled({ x, py }, r + 5 * k, IM_COL32(8, 7, 9, 210), 40);       // the socket
					dl->AddCircle({ x, py }, r + 5 * k, Fade(kGoldDim, 0.9f), 40, 1.2f * k);
					if (bt > 0) {  // the burst: a ring flung outward, rays turning, a flash
						const float e = 1.0f - bt;
						dl->AddCircle({ x, py }, r * (1.2f + 3.2f * e), IM_COL32(cr, cg, cb, static_cast<int>(230 * bt)), 48, 3.0f * k * bt + 1.0f);
						dl->AddCircleFilled({ x, py }, r * 1.6f * pop, IM_COL32(std::min(255, cr + 80), std::min(255, cg + 80), std::min(255, cb + 80), static_cast<int>(90 * bt)), 40);
						for (int ray = 0; ray < 10; ++ray) {
							const float a = ray * 0.6283f + now * 1.5f, r0 = r * (1.3f + 1.4f * e), r1 = r0 + r * 0.9f * bt;
							dl->AddLine({ x + std::cos(a) * r0, py + std::sin(a) * r0 }, { x + std::cos(a) * r1, py + std::sin(a) * r1 }, IM_COL32(255, 236, 190, static_cast<int>(220 * bt)), 2.0f * k);
						}
						const std::string nm = Upper(std::string(gen::kPerks[i].label));
						TxtC(dl, g_title, 22 * k, x, py - r * 2.6f - 26 * k * e, IM_COL32(255, 230, 190, static_cast<int>(255 * std::min(1.0f, bt * 2.0f))), nm, 2 * k, IM_COL32(cr / 2, cg / 2, cb / 2, static_cast<int>(200 * bt)));
					}
					const float rr = r * pop;
					if (auto* icon = g_perkIcons[i]) {
						dl->AddImage(ImTextureID(reinterpret_cast<std::uintptr_t>(icon)), { x - rr, py - rr }, { x + rr, py + rr });
					} else {
						dl->AddCircleFilled({ x, py }, rr, Col(c));
					}
					{  // the trim: breathing softly in the brew's colour
						const float br = 0.6f + 0.4f * std::sin(now * 2.2f + i);
						dl->AddCircle({ x, py }, rr + 2.6f * k, IM_COL32(cr, cg, cb, static_cast<int>(60 * br)), 48, 5.0f * k);
						dl->AddCircle({ x, py }, rr + 1.2f * k, IM_COL32(std::min(255, cr + 60), std::min(255, cg + 60), std::min(255, cb + 60), static_cast<int>(200 * br)), 48, 1.6f * k);
					}
					if (s.perkStacks[i] > 1) {  // taken more than once: how many
						const std::string cnt = "x" + std::to_string(s.perkStacks[i]);
						const ImVec2 bc{ x + r * 0.82f, py + r * 0.66f };
						dl->AddCircleFilled(bc, 9 * k, IM_COL32(20, 14, 10, 235), 20);
						dl->AddCircle(bc, 9 * k, kGold, 20, 1.2f * k);
						TxtC(dl, g_num, 12 * k, bc.x, bc.y - 7 * k, kParch, cnt);
					}
					x += pg;
				}
				}
			}

			// Spell dock, bottom-right, when the hands hold the Coffer's spells: the right hand's spell as a large card
			// (its element's emblem aflame, its name, element and magicka cost), the left hand's small above it.
			const bool spellHands = s.handSpell[0] >= 0 || s.handSpell[1] >= 0;
			if (!Hud::kEdgeHud && spellHands) {
				static float shownS = 0;
				shownS += (0.6f - shownS) * std::min(1.0f, dt * 8);
				const float al = shownS;
				// (Noah: cleaner and simpler) one slim card per hand: the element's emblem at the left, the spell's name,
				// and its real magicka cost as a pip - nothing else
				const auto card = [&](int idx, int cost, ImVec2 a, ImVec2 b, bool big, const char* hand) {
					const int           el = Arcana::ElementOf(idx);
					const std::uint32_t ec = Arcana::ElementColor(el);
					const ImU32         ecol = IM_COL32((ec >> 16) & 0xFF, (ec >> 8) & 0xFF, ec & 0xFF, 255);
					const float         h = b.y - a.y, rr = h * 0.5f;
					dl->AddRectFilled(a, b, IM_COL32(8, 8, 10, static_cast<int>((big ? 175 : 140) * al)), rr);
					dl->AddRect(a, b, Fade(ecol, (big ? 0.55f : 0.35f) * al), rr, 0, 1.2f * k);
					const float er = rr - 6 * k;
					DrawEmblem(dl, Arcana::kIdBase + idx, { a.x + rr, (a.y + b.y) * 0.5f }, er, al, now, big ? 0.9f : 0.6f);
					// the cost, right: a small rounded pip, red when you cannot pay it
					const bool        can = s.mp >= cost;
					const std::string cs = std::to_string(cost) + (Arcana::Concentration(idx) ? "/s" : "");
					const float       cz = (big ? 20 : 15) * k;
					const auto        cm = Measure(g_num, cz, cs);
					const ImVec2      p1{ b.x - 10 * k, (a.y + b.y) * 0.5f + cm.y * 0.5f + 3 * k }, p0{ p1.x - cm.x - 16 * k, p1.y - cm.y - 6 * k };
					dl->AddRectFilled(p0, p1, can ? IM_COL32(40, 70, 130, static_cast<int>(200 * al)) : IM_COL32(120, 30, 26, static_cast<int>(210 * al)), (p1.y - p0.y) * 0.5f);
					Txt(dl, g_num, cz, { p0.x + 8 * k, p0.y + 3 * k }, Fade(IM_COL32(236, 242, 255, 255), al), cs);
					// the name between, shrinking to fit; the hand above it, small
					const float x0 = a.x + rr * 2 + 6 * k, textR = p0.x - 10 * k;
					dl->PushClipRect(a, { textR, b.y }, true);
					float             nameSize = (big ? 22 : 16) * k;
					const std::string nm(Arcana::Name(idx));
					while (nameSize > 11 * k && x0 + Measure(g_title, nameSize, nm).x > textR) {
						nameSize -= 1 * k;
					}
					const bool legend = Arcana::TierOf(idx) >= 3;
					if (big) {
						std::string top = legend ? std::string(hand) + "  -  LEGENDARY" : std::string(hand);
						if (Arcana::NextRung(idx) >= 0) top += "  -  " + std::to_string(std::min(Classes::Mastery(idx), Classes::MasteryNeed(idx))) + "/" + std::to_string(Classes::MasteryNeed(idx)) + " to climb";
						Txt(dl, g_body, 12 * k, { x0, a.y + 7 * k }, legend ? Fade(IM_COL32(255, 200, 90, 255), 0.95f * al) : Fade(ecol, 0.9f * al), top);
						if (legend) TxtGold(dl, g_title, nameSize, { x0, a.y + 22 * k }, nm, al);
						else Txt(dl, g_title, nameSize, { x0, a.y + 22 * k }, Fade(kParch, al), nm);
					} else if (legend) {
						TxtGold(dl, g_title, nameSize, { x0, (a.y + b.y) * 0.5f - nameSize * 0.55f }, nm, 0.9f * al);
					} else {
						Txt(dl, g_title, nameSize, { x0, (a.y + b.y) * 0.5f - nameSize * 0.55f }, Fade(kParch, 0.9f * al), nm);
					}
					dl->PopClipRect();
				};
				// (Noah: both hands' cards the same size, and the shout's under them too - one column of equal cards)
				const ImVec2 a{ size.x - 400 * k, size.y - 158 * k }, b{ size.x - 40 * k, size.y - 106 * k };
				const int    mainHand = s.handSpell[1] >= 0 ? 1 : 0;
				card(s.handSpell[mainHand], s.handCost[mainHand], a, b, true, mainHand == 1 ? "RIGHT HAND" : "LEFT HAND");
				if (s.handSpell[1] >= 0 && s.handSpell[0] >= 0) {
					card(s.handSpell[0], s.handCost[0], { a.x, a.y - 60 * k }, { b.x, b.y - 60 * k }, true, "LEFT HAND");
				}
			}
			// Shout card, bottom-right under the spell / weapon dock (Noah: Nordic) - a carved iron plate cut at the corners
			// like a Nord shield-band, bronze-rimmed with knotwork studs; at its left a round iron shield bearing the three
			// claw-strokes of a Word Wall (the Thu'um), its bronze rim draining as the shout recovers; the shout's name in
			// the title face and the seconds left on a bronze rune-stone (READY when it can be spoken again)
			if (!Hud::kEdgeHud && !s.shoutName.empty()) {
				static float shownSh = 0;
				shownSh += (1.0f - shownSh) * std::min(1.0f, dt * 6);
				const float  al = shownSh;
				const bool   cooling = ShoutCdShown(s.shoutCd) > 0.001f;
				const ImVec2 a{ size.x - 400 * k, size.y - 98 * k }, b{ size.x - 40 * k, size.y - 46 * k };  // (the spell cards' size)
				const float  h = b.y - a.y, cy = (a.y + b.y) * 0.5f, cut = 9 * k;
				const ImU32  bronze = Fade(kGold, al), bronzeDim = Fade(kGoldDim, al);
				const ImU32  frost = IM_COL32(170, 215, 255, 255);
				// the plate: cut corners, dark iron, a band of lighter iron along its top, a bronze rim with an inner line
				const ImVec2 plate[8] = { { a.x + cut, a.y }, { b.x - cut, a.y }, { b.x, a.y + cut }, { b.x, b.y - cut }, { b.x - cut, b.y }, { a.x + cut, b.y }, { a.x, b.y - cut }, { a.x, a.y + cut } };
				dl->AddConvexPolyFilled(plate, 8, IM_COL32(14, 13, 12, static_cast<int>(215 * al)));
				dl->AddRectFilledMultiColor({ a.x + cut, a.y + 1 * k }, { b.x - cut, cy }, IM_COL32(60, 54, 46, static_cast<int>(70 * al)), IM_COL32(60, 54, 46, static_cast<int>(70 * al)), IM_COL32(0, 0, 0, 0), IM_COL32(0, 0, 0, 0));
				dl->AddPolyline(plate, 8, bronze, ImDrawFlags_Closed, 1.6f * k);
				{
					const float  in = 3.5f * k;
					const ImVec2 inner[8] = { { a.x + cut + in * 0.4f, a.y + in }, { b.x - cut - in * 0.4f, a.y + in }, { b.x - in, a.y + cut + in * 0.4f }, { b.x - in, b.y - cut - in * 0.4f },
						{ b.x - cut - in * 0.4f, b.y - in }, { a.x + cut + in * 0.4f, b.y - in }, { a.x + in, b.y - cut - in * 0.4f }, { a.x + in, a.y + cut + in * 0.4f } };
					dl->AddPolyline(inner, 8, bronzeDim, ImDrawFlags_Closed, 0.8f * k);
				}
				// knot-studs: a small bronze diamond at each cut corner and at the middle of the top and bottom edges
				auto stud = [&](ImVec2 c, float r) {
					const ImVec2 d[4] = { { c.x, c.y - r }, { c.x + r, c.y }, { c.x, c.y + r }, { c.x - r, c.y } };
					dl->AddConvexPolyFilled(d, 4, bronze);
					dl->AddPolyline(d, 4, IM_COL32(40, 30, 18, static_cast<int>(200 * al)), ImDrawFlags_Closed, 0.8f * k);
				};
				stud({ b.x - cut * 0.5f, a.y + cut * 0.5f }, 2.6f * k);
				stud({ b.x - cut * 0.5f, b.y - cut * 0.5f }, 2.6f * k);
				// the shield
				const float  er = h * 0.5f + 3 * k;
				const ImVec2 c{ a.x + er - 6 * k, cy };
				dl->AddCircleFilled(c, er + 2 * k, IM_COL32(10, 9, 8, static_cast<int>(235 * al)), 40);
				dl->AddCircleFilled(c, er - 3 * k, IM_COL32(42, 38, 34, static_cast<int>(245 * al)), 40);
				for (int i = 0; i < 4; ++i) {  // its planks
					const float x = c.x - er * 0.6f + er * 0.4f * i;
					const float hh = std::sqrt(std::max(0.0f, (er - 3 * k) * (er - 3 * k) - (x - c.x) * (x - c.x)));
					dl->AddLine({ x, c.y - hh }, { x, c.y + hh }, IM_COL32(20, 18, 16, static_cast<int>(200 * al)), 1.0f * k);
				}
				dl->AddCircle(c, er - 3 * k, bronzeDim, 40, 2.4f * k);  // the rim, worn
				for (int i = 0; i < 8; ++i) {  // its rivets
					const float t = i * RE::NI_PI / 4 + RE::NI_PI / 8;
					dl->AddCircleFilled({ c.x + std::cos(t) * (er - 3 * k), c.y + std::sin(t) * (er - 3 * k) }, 1.5f * k, bronze, 8);
				}
				// the Word Wall's three claw-strokes: slanting, tapered, cut into the shield - frost-pale when it can be spoken
				{
					const ImU32 gl = cooling ? IM_COL32(120, 112, 100, static_cast<int>(230 * al)) : Fade(frost, al);
					for (int i = 0; i < 3; ++i) {
						const float  ox = (i - 1) * er * 0.36f;
						const ImVec2 top{ c.x + ox + er * 0.2f, c.y - er * 0.55f }, bot{ c.x + ox - er * 0.2f, c.y + er * 0.55f };
						const float  w = er * 0.11f;
						const ImVec2 q[4] = { top, { (top.x + bot.x) * 0.5f + w, (top.y + bot.y) * 0.5f }, bot, { (top.x + bot.x) * 0.5f - w, (top.y + bot.y) * 0.5f } };
						dl->AddConvexPolyFilled(q, 4, gl);
					}
					if (!cooling) {
						dl->AddCircle(c, er * 0.62f, Fade(frost, 0.18f * al * (0.6f + 0.4f * std::sin(now * 2.4f))), 32, 5.0f * k);
					}
				}
				if (cooling) {  // what is left of the cooldown: the rim's bronze, bright, from the top round
					const float a0 = -RE::NI_PI * 0.5f, a1 = a0 + 2 * RE::NI_PI * ShoutCdShown(s.shoutCd);
					dl->PathArcTo(c, er - 3 * k, a0, a1, 48);
					dl->PathStroke(Fade(IM_COL32(255, 200, 120, 255), 0.35f * al), ImDrawFlags_None, 6.0f * k);
					dl->PathArcTo(c, er - 3 * k, a0, a1, 48);
					dl->PathStroke(Fade(IM_COL32(240, 200, 130, 255), al), ImDrawFlags_None, 2.4f * k);
				}
				if (s.shoutReady > 0.001f) {  // ready again: the shield flares frost
					dl->AddCircle(c, er + 2 * k + 6 * k * (1 - s.shoutReady), Fade(frost, s.shoutReady * al), 40, 2.5f * k);
					dl->AddPolyline(plate, 8, Fade(frost, 0.8f * s.shoutReady * al), ImDrawFlags_Closed, 2.2f * k);
				}
				// right: a bronze rune-stone with the seconds left, or READY
				const std::string rs = cooling ? std::to_string(static_cast<int>(std::ceil(s.shoutLeft))) + "s" : std::string("READY");
				const float       cz = 14 * k;
				const auto        cm = Measure(g_num, cz, rs);
				const ImVec2      p1{ b.x - 12 * k, cy + cm.y * 0.5f + 3 * k }, p0{ p1.x - cm.x - 14 * k, p1.y - cm.y - 6 * k };
				{
					const float  cc = 4 * k;
					const ImVec2 st[6] = { { p0.x + cc, p0.y }, { p1.x - cc, p0.y }, { p1.x, cy }, { p1.x - cc, p1.y }, { p0.x + cc, p1.y }, { p0.x, cy } };
					dl->AddConvexPolyFilled(st, 6, cooling ? IM_COL32(30, 27, 24, static_cast<int>(230 * al)) : IM_COL32(70, 52, 28, static_cast<int>(235 * al)));
					dl->AddPolyline(st, 6, cooling ? bronzeDim : bronze, ImDrawFlags_Closed, 1.0f * k);
				}
				Txt(dl, g_num, cz, { p0.x + 7 * k, p0.y + 3 * k }, cooling ? Fade(IM_COL32(220, 205, 180, 255), al) : Fade(IM_COL32(255, 236, 196, 255), al), rs);
				// the name, with THU'UM above it in small spaced capitals
				const float x0 = c.x + er + 8 * k, textR = p0.x - 8 * k;
				dl->PushClipRect(a, { textR, b.y }, true);
				float nameSize = 21 * k;
				std::string nm = s.shoutName;
				for (auto& ch : nm) ch = static_cast<char>(std::toupper(static_cast<unsigned char>(ch)));
				while (nameSize > 10 * k && x0 + Measure(g_title, nameSize, nm).x > textR) {
					nameSize -= 1 * k;
				}
				Txt(dl, g_body, 11 * k, { x0, a.y + 7 * k }, Fade(kGold, 0.8f * al), "T H U ' U M");
				Txt(dl, g_title, nameSize, { x0, a.y + 22 * k }, Fade(kParch, (cooling ? 0.65f : 1.0f) * al), nm, 1.5f * k, IM_COL32(0, 0, 0, static_cast<int>(160 * al)));
				dl->PopClipRect();
			}
			// (Noah: Skyrim's own and other mods' weapons and spells too) what is in your hands when it is not the altar's: a
			// slim card per hand in the same style - a drawn glyph of its kind, the hand, its name, and its damage (gold),
			// armour (grey) or magicka cost (blue)
			const bool skyHands = !spellHands && (s.skyKind[0] > 0 || s.skyKind[1] > 0);
			if (!Hud::kEdgeHud && skyHands) {
				const auto card = [&](int i, ImVec2 a, ImVec2 b) {
					const std::uint32_t c = s.skyColor[i];
					const ImU32 ecol = IM_COL32((c >> 16) & 0xFF, (c >> 8) & 0xFF, c & 0xFF, 255);
					const float h = b.y - a.y, rr = h * 0.5f;
					dl->AddRectFilled(a, b, IM_COL32(8, 8, 10, 175), rr);
					dl->AddRect(a, b, Fade(ecol, 0.5f), rr, 0, 1.2f * k);
					const ImVec2 gc{ a.x + rr, (a.y + b.y) * 0.5f };
					const float  gr = rr - 8 * k;
					dl->AddCircleFilled(gc, gr + 3 * k, IM_COL32(20, 16, 12, 230), 32);
					dl->AddCircle(gc, gr + 3 * k, Fade(ecol, 0.8f), 32, 1.4f * k);
					switch (s.skyKind[i]) {
					case 1:  // a blade
						dl->AddLine({ gc.x - gr * 0.6f, gc.y + gr * 0.6f }, { gc.x + gr * 0.6f, gc.y - gr * 0.6f }, ecol, 3.0f * k);
						dl->AddLine({ gc.x - gr * 0.55f, gc.y + gr * 0.05f }, { gc.x - gr * 0.05f, gc.y + gr * 0.55f }, ecol, 2.4f * k);
						break;
					case 2:  // a bow
						dl->PathArcTo({ gc.x + gr * 0.5f, gc.y }, gr * 0.85f, 2.2f, 4.08f, 16);
						dl->PathStroke(ecol, 0, 2.6f * k);
						dl->AddLine({ gc.x - gr * 0.05f, gc.y - gr * 0.7f }, { gc.x - gr * 0.05f, gc.y + gr * 0.7f }, Fade(ecol, 0.7f), 1.2f * k);
						break;
					case 3:  // a spell: a four-pointed star
						for (int q = 0; q < 4; ++q) {
							const float an = q * 1.5708f;
							const ImVec2 d{ std::cos(an), std::sin(an) }, n{ -d.y, d.x };
							dl->AddTriangleFilled({ gc.x + n.x * gr * 0.18f, gc.y + n.y * gr * 0.18f }, { gc.x - n.x * gr * 0.18f, gc.y - n.y * gr * 0.18f }, { gc.x + d.x * gr * 0.8f, gc.y + d.y * gr * 0.8f }, ecol);
						}
						break;
					case 4:  // a shield
						dl->AddQuadFilled({ gc.x - gr * 0.55f, gc.y - gr * 0.6f }, { gc.x + gr * 0.55f, gc.y - gr * 0.6f }, { gc.x + gr * 0.45f, gc.y + gr * 0.1f }, { gc.x, gc.y + gr * 0.7f }, Fade(ecol, 0.85f));
						dl->AddTriangleFilled({ gc.x - gr * 0.55f, gc.y - gr * 0.6f }, { gc.x + gr * 0.45f, gc.y + gr * 0.1f }, { gc.x, gc.y + gr * 0.7f }, Fade(ecol, 0.85f));
						break;
					case 5:  // a staff
						dl->AddLine({ gc.x - gr * 0.5f, gc.y + gr * 0.7f }, { gc.x + gr * 0.35f, gc.y - gr * 0.45f }, ecol, 2.6f * k);
						dl->AddCircleFilled({ gc.x + gr * 0.42f, gc.y - gr * 0.52f }, gr * 0.22f, ecol, 12);
						break;
					default:  // a torch, or anything else held
						dl->AddCircleFilled(gc, gr * 0.35f, ecol, 16);
					}
					const bool  spell = s.skyKind[i] == 3;
					std::string vs = s.skyValue[i] > 0 ? std::to_string(s.skyValue[i]) : std::string();
					float       textR = b.x - 14 * k;
					if (!vs.empty()) {
						const float  cz = 18 * k;
						const auto   cm = Measure(g_num, cz, vs);
						const ImVec2 p1{ b.x - 10 * k, (a.y + b.y) * 0.5f + cm.y * 0.5f + 3 * k }, p0{ p1.x - cm.x - 16 * k, p1.y - cm.y - 6 * k };
						const ImU32  pc = spell ? (s.mp >= s.skyValue[i] ? IM_COL32(40, 70, 130, 200) : IM_COL32(120, 30, 26, 210)) : s.skyKind[i] == 4 ? IM_COL32(70, 70, 76, 210) : IM_COL32(120, 88, 36, 210);
						dl->AddRectFilled(p0, p1, pc, (p1.y - p0.y) * 0.5f);
						Txt(dl, g_num, cz, { p0.x + 8 * k, p0.y + 3 * k }, IM_COL32(240, 236, 226, 255), vs);
						textR = p0.x - 10 * k;
					}
					const float x0 = a.x + rr * 2 + 6 * k;
					dl->PushClipRect(a, { textR, b.y }, true);
					float nameSize = 22 * k;
					while (nameSize > 11 * k && x0 + Measure(g_title, nameSize, s.skyName[i]).x > textR) {
						nameSize -= 1 * k;
					}
					const bool both = i == 1 && s.skyKind[0] == 0 && (s.skyKind[1] == 2 || s.skyKind[1] == 5);
					Txt(dl, g_body, 12 * k, { x0, a.y + 7 * k }, Fade(ecol, 0.9f), both ? "BOTH HANDS" : i == 1 ? "RIGHT HAND" : "LEFT HAND");
					Txt(dl, g_title, nameSize, { x0, a.y + 22 * k }, kParch, s.skyName[i]);
					dl->PopClipRect();
				};
				const ImVec2 a{ size.x - 400 * k, size.y - 158 * k }, b{ size.x - 40 * k, size.y - 106 * k };
				const int    main = s.skyKind[1] > 0 ? 1 : 0;
				card(main, a, b);
				if (main == 1 && s.skyKind[0] > 0) {
					card(0, { a.x, a.y - 60 * k }, { b.x, b.y - 60 * k });
				}
			}
			// (Noah: "displayed as item durability like in Minecraft") the Tablet's donated weapon: its uses left as a bar
			// under the hand cards - green, yellow as it wears, red near the end - blinking in its last tenth
			if (Hud::kTally && !s.perkMenu) { BoxFade bf(dl, "uses"); TallyUses(dl, s, size); }   // (Noah: "beside the stamina and stat bar box on the right side")
			if (!Hud::kEdgeHud && s.tabletWear >= 0.0f) {
				const float  f = std::clamp(s.tabletWear, 0.0f, 1.0f);
				const ImVec2 a{ size.x - 400 * k, size.y - 98 * k }, b{ size.x - 40 * k, size.y - 88 * k };
				const ImU32  col = f > 0.5f ? IM_COL32(static_cast<int>(255 * (1.0f - f) * 2), 220, 60, 255) : IM_COL32(235, static_cast<int>(220 * f * 2), 40, 255);
				const float  blink = f < 0.1f ? 0.55f + 0.45f * std::sin(static_cast<float>(ImGui::GetTime()) * 9.0f) : 1.0f;
				dl->AddRectFilled({ a.x - 2 * k, a.y - 2 * k }, { b.x + 2 * k, b.y + 2 * k }, IM_COL32(0, 0, 0, 200));
				dl->AddRectFilled(a, b, IM_COL32(40, 30, 24, 220));
				dl->AddRectFilled(a, { a.x + (b.x - a.x) * f, b.y }, Fade(col, blink));
				for (int seg = 1; seg < 13; ++seg) {   // (its blocky notches)
					const float x = a.x + (b.x - a.x) * seg / 13.0f;
					dl->AddLine({ x, a.y }, { x, b.y }, IM_COL32(0, 0, 0, 150), 1.5f * k);
				}
				Txt(dl, g_body, 12 * k, { a.x, b.y + 3 * k }, Fade(kParch, 0.8f), (s.tabletName + "  -  " + std::to_string(static_cast<int>(std::ceil(f * 100))) + "%").c_str());
			}
			// (Noah: "Holding the action key on the tablet should start the roll") the Tablet's hold: a gold ring filling under
			// the crosshair, "Hold [E] to roll"
			if (Hud::kTally) { BoxFade bf(dl, "hold"); TallyHold(dl, s, size, g_padLast); }
			if (!Hud::kTally && s.holdFrac >= 0.0f && !s.holdText.empty()) {
				const ImVec2 c{ size.x / 2, size.y * 0.6f };
				dl->AddCircle(c, 26 * k, IM_COL32(20, 16, 10, 200), 48, 6 * k);
				if (s.holdFrac > 0) {
					dl->PathArcTo(c, 26 * k, -1.5708f, -1.5708f + 6.2832f * s.holdFrac, 48);
					dl->PathStroke(kGold, 0, 6 * k);
				}
				const float tw = Measure(g_title, 22 * k, s.holdText).x, gw = 34 * k;
				const float x0 = c.x - (tw + gw + 60 * k) / 2;
				TxtC(dl, g_title, 22 * k, x0 + 22 * k, c.y + 38 * k, kParch, "Hold");
				if (g_padLast) {
					PadGlyph(dl, { x0 + 52 * k + gw / 2, c.y + 52 * k }, 14 * k, "A");
				} else {
					dl->AddRect({ x0 + 52 * k, c.y + 38 * k }, { x0 + 52 * k + gw - 6 * k, c.y + 66 * k }, kGold, 3 * k, 0, 1.4f * k);
					TxtC(dl, g_num, 18 * k, x0 + 52 * k + (gw - 6 * k) / 2, c.y + 41 * k, kParch, "E");
				}
				Txt(dl, g_title, 22 * k, { x0 + 60 * k + gw, c.y + 38 * k }, kParch, s.holdText);
			}
			// (Noah: "There should be some sort of indication how many souls are collected and the max amount") the Soulcaller's
			// souls: a ring of pale flames under the crosshair, lit one by one, and the count
			if (s.souls >= 0) {
				const ImVec2 c{ size.x * 0.5f, size.y * 0.5f + 70 * k };
				const int    mx = std::max(1, s.soulsMax);
				const float  R = 26 * k, t = static_cast<float>(ImGui::GetTime());
				for (int i = 0; i < mx; ++i) {
					const float  a = -1.5708f + 6.2832f * i / mx;
					const ImVec2 q{ c.x + std::cos(a) * R, c.y + std::sin(a) * R };
					const bool   lit = i < s.souls;
					if (lit) {
						const float br = 0.75f + 0.25f * std::sin(t * 5.0f + i);
						dl->AddCircleFilled(q, 7.0f * k, IM_COL32(120, 255, 210, static_cast<int>(70 * br)), 20);
						dl->AddCircleFilled(q, 3.6f * k, IM_COL32(200, 255, 236, static_cast<int>(255 * br)), 16);
					} else {
						dl->AddCircle(q, 3.6f * k, IM_COL32(150, 190, 180, 110), 16, 1.2f * k);
					}
				}
				TxtC(dl, g_num, 15 * k, c.x, c.y - 9 * k, s.souls >= mx ? IM_COL32(200, 255, 236, 255) : Fade(kParch, 0.9f), fmt::format("{}/{}", s.souls, mx));
				TxtC(dl, g_body, 12 * k, c.x, c.y + R + 10 * k, Fade(kParch, 0.75f), s.souls >= mx ? "SOULS FULL - LET GO" : "SOULS");
			}
			if (s.hitTime > 0) {
				const ImVec2 c{ size.x * 0.5f, size.y * 0.5f };
				const float  a = 6 * k, b = (14 + 6 * (0.2f - s.hitTime) * 5) * k;
				// (Noah: "better feedback when I hit enemies") a hit white, a headshot gold, a kill red and bigger; a kill's
				// marker pops outward and lingers a moment longer
				const ImU32  col = s.hitKill ? IM_COL32(235, 50, 40, 255) : s.hitHead ? IM_COL32(255, 200, 80, 255) : IM_COL32(255, 245, 225, 240);
				const float  grow = s.hitKill ? 1.35f : s.hitHead ? 1.15f : 1.0f;
				for (int sx : { -1, 1 }) {
					for (int sy : { -1, 1 }) {
						dl->AddLine({ c.x + sx * a * grow, c.y + sy * a * grow }, { c.x + sx * b * grow, c.y + sy * b * grow }, col, (s.hitKill ? 3.2f : 2.5f) * k);
					}
				}
			}

			if (s.headBurstT > 0) {  // a headshot kill: a quick white flare round the crosshair
				const ImVec2 c{ size.x * 0.5f, size.y * 0.5f };
				const float  f = s.headBurstT / 0.18f, soft = Settings::ReduceFlashes() ? 0.35f : 1.0f;
				dl->AddCircleFilled(c, (10 + 26 * (1 - f)) * k, IM_COL32(255, 255, 255, static_cast<int>(120 * f * soft)), 24);
				dl->AddCircle(c, (16 + 30 * (1 - f)) * k, IM_COL32(255, 235, 220, static_cast<int>(220 * f * soft)), 32, 2.0f * k);
			}

			// (Noah: "smoother round flow") the last three seconds before a wave: the numeral, beating once a second
			// (Noah, Nov 26 doc: "dont show the nights countdown in between waves only at the start of a night") off
			if (false && s.nightActive && s.waveRest > 0.02f && s.waveRest <= 3.0f) {
				const int   n = static_cast<int>(std::ceil(s.waveRest));
				const float f = s.waveRest - std::floor(s.waveRest);  // (1 just ticked .. 0)
				const float pop = 1.0f + 0.35f * f * f;
				const float al = std::clamp(0.35f + f * 1.2f, 0.0f, 1.0f);
				TxtC(dl, g_title, 84 * k * pop, size.x * 0.5f, size.y * 0.30f - 42 * k * pop, Fade(kParch, al), std::to_string(n), 4 * k, Fade(kBlood, 0.8f * al));
				TxtC(dl, g_num, 18 * k, size.x * 0.5f, size.y * 0.30f + 54 * k, Fade(kGold, 0.9f), fmt::format("WAVE {} RISES", s.wave));
			}
			// (the round flow) a wave's last three: each one marked, through walls, with its distance; off screen, at the edge
			for (const auto& m : s.lastDead) {
				ImVec2 p{ m[0] * size.x, m[1] * size.y };
				const bool on = m[2] > 0.5f && p.x > 30 * k && p.x < size.x - 30 * k && p.y > 40 * k && p.y < size.y - 40 * k;
				if (!on) {
					ImVec2 d{ p.x - size.x / 2, p.y - size.y / 2 };
					if (m[2] < 0.5f) d = { -d.x, -d.y };
					const float len = std::max(1.0f, std::sqrt(d.x * d.x + d.y * d.y));
					d = { d.x / len, d.y / len };
					const float sx = (size.x / 2 - 40 * k) / std::max(0.001f, std::abs(d.x)), sy = (size.y / 2 - 60 * k) / std::max(0.001f, std::abs(d.y));
					const float tt = std::min(sx, sy);
					p = { size.x / 2 + d.x * tt, size.y / 2 + d.y * tt };
				}
				const float r = 9 * k, pulse = 0.7f + 0.3f * std::sin(now * 5.0f);
				dl->AddQuadFilled({ p.x, p.y - r }, { p.x + r, p.y }, { p.x, p.y + r }, { p.x - r, p.y }, IM_COL32(200, 30, 25, static_cast<int>(230 * pulse)));
				dl->AddQuad({ p.x, p.y - r - 3 * k }, { p.x + r + 3 * k, p.y }, { p.x, p.y + r + 3 * k }, { p.x - r - 3 * k, p.y }, IM_COL32(255, 210, 190, 160), 1.2f * k);
				TxtC(dl, g_num, 14 * k, p.x, p.y + r + 4 * k, IM_COL32(240, 220, 210, 230), std::to_string(static_cast<int>(m[3] * 0.01428f)) + " m");
			}
			// (hit feedback) a blow from where you weren't looking: a red arc on that side of the crosshair
			if (s.hurtDirT > 0.0f) {
				const ImVec2 c{ size.x * 0.5f, size.y * 0.5f };
				const float  R = size.y * 0.08f, al = std::clamp(s.hurtDirT / 0.4f, 0.0f, 1.0f);   // (Noah, Nov 26 doc: "make the arc about half size")
				const float  mid = s.hurtDir - 1.5708f;  // (0 = straight ahead: the arc's top)
				dl->PathArcTo(c, R, mid - 0.45f, mid + 0.45f, 24);
				dl->PathStroke(IM_COL32(220, 40, 30, static_cast<int>(210 * al)), 0, 5.0f * k);
				dl->PathArcTo(c, R + 7 * k, mid - 0.3f, mid + 0.3f, 18);
				dl->PathStroke(IM_COL32(255, 120, 90, static_cast<int>(120 * al)), 0, 2.0f * k);
			}

			// Countdown between nights: the Blood Moon rising. A ring of the Curse's runes round it, one going dark for
			// each second spent; the moon's face fills with blood as the night comes on; cold-blue fire licks round the
			// ring, turning red and climbing higher in the last seconds, when the numeral beats like a heart.
			if (Hud::kTally) { BoxFade bf(dl, "countdown"); TallyCountdown(dl, s, size); }
			if (!Hud::kTally && s.countdown > 0.05f) {
				const ImVec2 c{ size.x * 0.5f, size.y * 0.21f };
				const float  R = 52 * k, total = std::max(1.0f, gen::kRounds.breakSeconds);
				const float  frac = std::clamp(s.countdown / total, 0.0f, 1.0f), dread = 1.0f - frac;
				const bool   last = s.countdown <= 5.0f;
				const float  beat = last ? std::pow(std::max(0.0f, std::sin((s.countdown - std::floor(s.countdown)) * RE::NI_PI)), 6.0f) : 0.0f;
				// the fire round it (the emblems' flame ring): blue, warming to red as the night nears
				if (g_flame) {
					const auto  tx = ImTextureID(reinterpret_cast<std::uintptr_t>(g_flame));
					// (Noah: slower - it raced) a slow burn, each frame melting into the next
					const float fps = 6.0f + 4.0f * dread;
					for (int pass = 0; pass < 2; ++pass) {
						const float ft = (now + pass * 1.3f) * fps, blend = ft - std::floor(ft);
						const float hh = R * (1.55f + 0.25f * dread + 0.08f * beat) * (pass ? 0.9f : 1.0f);
						const int   rr = static_cast<int>(70 + 185 * dread), gg = static_cast<int>(140 - 100 * dread), bb = static_cast<int>(255 - 225 * dread);
						const float al = (pass ? 120.0f : 190.0f) * (0.6f + 0.4f * dread);
						for (int q = 0; q < 2; ++q) {
							const int   f = (static_cast<int>(ft) + q) % 16;
							const float u = (f % 4) * 0.25f, v = (f / 4) * 0.25f, w = q ? blend : 1.0f - blend;
							dl->AddImage(tx, { c.x - hh, c.y - hh }, { c.x + hh, c.y + hh }, { u, v }, { u + 0.25f, v + 0.25f }, IM_COL32(rr, gg, bb, static_cast<int>(al * w)));
						}
					}
				}
				// the moon: dark stone, filling with blood from below as time runs out
				dl->AddCircleFilled(c, R * 1.02f, IM_COL32(6, 5, 8, 235), 64);
				dl->AddCircleFilled(c, R * 0.86f, IM_COL32(28, 24, 30, 255), 64);
				{
					const float lvl = c.y + R * 0.86f - 2 * R * 0.86f * dread;  // the blood's surface
					// fill the blood in thin rows (the disc below the wavy surface)
					for (float y = std::max(lvl, c.y - R * 0.86f); y < c.y + R * 0.86f; y += 1.5f * k) {
						const float half = std::sqrt(std::max(0.0f, R * R * 0.7396f - (y - c.y) * (y - c.y)));
						const float wave = std::sin(now * 2.0f + y * 0.05f) * 1.5f * k;
						if (y < lvl + 3 * k + wave) {
							continue;
						}
						const int depth = static_cast<int>(std::clamp((y - lvl) / (R * 1.72f), 0.0f, 1.0f) * 70);
						dl->AddLine({ c.x - half, y }, { c.x + half, y }, IM_COL32(150 - depth, 14, 12, 235), 1.6f * k);
					}
					dl->AddCircle(c, R * 0.86f, IM_COL32(120, 30, 24, 200), 64, 1.5f * k);
				}
				// the runes round the rim: one goes dark for every second spent (the last ones burn brightest)
				{
					constexpr int kRunes = 24;
					const int lit = static_cast<int>(std::ceil(frac * kRunes));
					for (int i = 0; i < kRunes; ++i) {
						const float ang = -RE::NI_PI / 2 + i * 2 * RE::NI_PI / kRunes;
						const ImVec2 p{ c.x + std::cos(ang) * R * 1.18f, c.y + std::sin(ang) * R * 1.18f };
						const bool  on = i < lit;
						const ImU32 col = on ? (last ? IM_COL32(255, 90, 60, 255) : IM_COL32(150, 205, 255, 255)) : IM_COL32(60, 52, 48, 200);
						const float rr = 4.2f * k;
						if (on) {
							dl->AddCircleFilled(p, rr * 2.0f, last ? IM_COL32(255, 60, 30, 60) : IM_COL32(90, 160, 255, 50), 12);
						}
						switch (i % 4) {  // four rune shapes, turned with the ring
						case 0: dl->AddLine({ p.x, p.y - rr }, { p.x, p.y + rr }, col, 1.6f * k); dl->AddLine({ p.x, p.y - rr * 0.2f }, { p.x + rr * 0.7f, p.y - rr }, col, 1.4f * k); break;
						case 1: dl->AddLine({ p.x - rr * 0.6f, p.y + rr }, { p.x, p.y - rr }, col, 1.5f * k); dl->AddLine({ p.x + rr * 0.6f, p.y + rr }, { p.x, p.y - rr }, col, 1.5f * k); break;
						case 2: dl->AddLine({ p.x - rr * 0.6f, p.y - rr }, { p.x + rr * 0.6f, p.y + rr }, col, 1.5f * k); dl->AddLine({ p.x + rr * 0.6f, p.y - rr }, { p.x - rr * 0.6f, p.y + rr }, col, 1.5f * k); break;
						default: dl->AddQuad({ p.x, p.y - rr }, { p.x + rr * 0.7f, p.y }, { p.x, p.y + rr }, { p.x - rr * 0.7f, p.y }, col, 1.4f * k); break;
						}
					}
					dl->AddCircle(c, R * 1.02f, Fade(kGold, 0.9f), 64, 1.8f * k);
					dl->AddCircle(c, R * 1.34f, Fade(kGold, 0.55f), 64, 1.2f * k);
				}
				// the numeral, beating in the last seconds
				const std::string n = std::to_string(static_cast<int>(std::ceil(s.countdown)));
				const float  fs = std::round((46 + 10 * beat) * k);
				const ImU32  nc = last ? IM_COL32(255, 220, 200, 255) : kParch;
				TxtC(dl, g_num, fs, std::round(c.x), std::round(c.y - fs * 0.53f), nc, n, (2 + 6 * beat) * k, last ? IM_COL32(255, 40, 20, 255) : IM_COL32(60, 120, 255, 255));
				// the title on a plate under it
				const std::string t = "NIGHT " + std::to_string(s.round + 1) + (last ? "  -  THE DEAD RISE" : "  APPROACHES");
				const ImVec2 ts = Measure(g_title, 22 * k, t);
				const float  py = c.y + R * 1.5f + 6 * k;
				const ImVec2 pa{ c.x - ts.x / 2 - 22 * k, py }, pb{ c.x + ts.x / 2 + 22 * k, py + ts.y + 12 * k };
				const float  pe = (pb.y - pa.y) * 0.5f;
				const ImVec2 plate[6] = { { pa.x - pe, (pa.y + pb.y) / 2 }, { pa.x, pa.y }, { pb.x, pa.y }, { pb.x + pe, (pa.y + pb.y) / 2 }, { pb.x, pb.y }, { pa.x, pb.y } };
				dl->AddConvexPolyFilled(plate, 6, IM_COL32(10, 9, 12, 215));
				dl->AddPolyline(plate, 6, last ? IM_COL32(220, 70, 50, 255) : Fade(kGold, 0.9f), ImDrawFlags_Closed, 1.4f * k);
				TxtC(dl, g_title, 22 * k, c.x, py + 6 * k, last ? IM_COL32(255, 150, 120, 255) : Fade(kGold, 0.95f), t, last ? 2 * k : 0, IM_COL32(255, 40, 20, 255));
			}

			// Boss bar: name over a long ornate bar at the top.
			if (false && Hud::kTally && !s.bossName.empty() && !s.perkMenu) {   // (Noah, Dec 14: "remove the boss heath bar on the top of the screen only keep it above the enemies head")
				static float tallyGhost = 1;
				tallyGhost = s.bossHp > tallyGhost ? s.bossHp : std::max(s.bossHp, tallyGhost - dt * 0.25f);
				TallyBoss(dl, s, size, tallyGhost);
			}
			if (false && !Hud::kEdgeHud && !s.bossName.empty()) {
				const float w = size.x * 0.42f, h = 14 * k, x = size.x * 0.5f - w / 2, y = 74 * k;  // (where the compass was: it steps aside for the fight)
				TxtC(dl, g_title, 26 * k, size.x * 0.5f, y - 36 * k, s.bossEnraged ? IM_COL32(255, 120, 60, 255) : kParch, s.bossName, s.bossEnraged ? 3 * k : 0, IM_COL32(255, 60, 20, 255));
				static float bossGhost = 1;
				bossGhost = s.bossHp > bossGhost ? s.bossHp : std::max(s.bossHp, bossGhost - dt * 0.25f);
				FlameBorder(dl, { x - 3 * k, y - 3 * k }, { x + w + 3 * k, y + h + 3 * k }, 4, now, 1.0f, k);
				Bar(dl, { x, y }, w, h, s.bossHp, bossGhost, s.bossEnraged ? IM_COL32(205, 28, 20, 255) : IM_COL32(170, 22, 20, 255), k);
				Divider(dl, size.x * 0.5f, y + h + 12 * k, w * 0.3f, k);
			}

			// The city's curse quest, top-right (off: the rites are Skyrim quests now, in the journal with their own markers)
			constexpr bool kOwnQuestUi = false;
			if (kOwnQuestUi && (!s.questTitle.empty() || s.questNoteTime > 0)) {
				const float w = 400 * k;
				const bool  note = s.questNoteTime > 0 && !s.questNote.empty();
				const ImVec2 a{ size.x - w - 40 * k, 88 * k }, b{ size.x - 40 * k, 88 * k + (note ? 128 : 104) * k };  // under Skyrim's place name (top right)
				Panel(dl, a, b, k, 0.92f);
				Txt(dl, g_body, 14 * k, { a.x + 14 * k, a.y + 8 * k }, Fade(kGold, 0.85f), s.questCity + "  -  TRIALS  " + std::to_string(s.questStep) + "/3");
				Txt(dl, g_title, 22 * k, { a.x + 14 * k, a.y + 28 * k }, kParch, s.questTitle);
				Txt(dl, g_body, 16 * k, { a.x + 14 * k, a.y + 58 * k }, IM_COL32(205, 200, 185, 240), s.questGoal);
				static float qGhost = 0;
				qGhost = s.questFrac < qGhost ? s.questFrac : qGhost + (s.questFrac - qGhost) * std::min(1.0f, dt * 4);
				Bar(dl, { a.x + 14 * k, a.y + 88 * k }, w - 28 * k, 5 * k, qGhost, s.questFrac, IM_COL32(214, 178, 96, 255), k);
				if (note) {
					Txt(dl, g_body, 15 * k, { a.x + 14 * k, a.y + 100 * k }, Fade(IM_COL32(255, 200, 110, 255), std::min(1.0f, s.questNoteTime)), s.questNote);
				}
			}
			// (Noah, 2026-11-26: "the Echo Altars Trials UI right under my compass, instead of it being there, it should be where other
			// selected quests are ... on the top left of my screen under the Night Counter UI box. And that should be where all quests
			// go. For normal Skyrim and our mod") one stack, top-left under the night's box: the trial under way (its name, what to do,
			// its clock, a thin bar, the riddle), then each quest chosen in the journal with its open goals - Skyrim's and ours alike
			if (Hud::kTally && !s.perkMenu && (!s.tracked.empty() || !s.questTitle.empty())) {
				TallyQuests(dl, s, size, leftFoot);
			} else if (Hud::kEdgeHud && !s.perkMenu && (!s.questTitle.empty() || !s.tracked.empty())) {
				// (Noah, Nov 26 doc: "make the box smaller to match the night adjustment") smaller type, narrower
				const float x = 40 * k, maxW = std::min(430 * k, size.x * 0.28f), Q = 1.0f;   // (Nov 26 night: larger again, easier to read)
				float y = std::max(leftFoot + 12 * k, 30 * k);
				auto wrap = [&](ImFont* f, float px, const std::string& str, float w) {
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
				auto block = [&](const std::string& title, const std::vector<std::string>& goals, const std::string& sub, float frac, bool warn) {
					std::vector<std::vector<std::string>> gl;
					float h = 26 * Q * k;
					for (const auto& g : goals) { gl.push_back(wrap(g_body, 16 * Q * k, g, maxW - 18 * k)); h += 21 * Q * k * gl.back().size(); }
					const auto sl = sub.empty() ? std::vector<std::string>{} : wrap(g_body, 15 * Q * k, sub, maxW - 18 * k);
					h += 19 * Q * k * sl.size() + (frac >= 0 ? 10 * k : 0.0f);
					dl->AddRectFilledMultiColor({ 0, y - 6 * k }, { x + maxW + 50 * k, y + h + 4 * k }, IM_COL32(0, 0, 0, 95), IM_COL32(0, 0, 0, 0), IM_COL32(0, 0, 0, 0), IM_COL32(0, 0, 0, 95));
					dl->AddLine({ x - 12 * k, y - 4 * k }, { x - 12 * k, y + h + 2 * k }, Fade(kGold, 0.75f), 2 * k);
					Txt(dl, g_title, 18 * Q * k, { x, y }, Fade(kGold, 0.95f), Upper(title), 1.5f * k, IM_COL32(0, 0, 0, 200));
					float gy = y + 26 * Q * k;
					const bool blink = warn && std::fmod(now, 0.8f) < 0.4f;
					for (const auto& rows : gl) {
						const ImVec2 c{ x + 4 * k, gy + 7 * k };
						const ImVec2 d[4] = { { c.x, c.y - 2.8f * k }, { c.x + 2.8f * k, c.y }, { c.x, c.y + 2.8f * k }, { c.x - 2.8f * k, c.y } };
						dl->AddConvexPolyFilled(d, 4, Fade(kGold, 0.8f));
						for (const auto& r : rows) {
							Txt(dl, g_body, 16 * Q * k, { x + 14 * k, gy }, blink ? IM_COL32(255, 96, 70, 255) : IM_COL32(225, 216, 196, 240), r, 1.2f * k, IM_COL32(0, 0, 0, 200));
							gy += 21 * Q * k;
						}
					}
					if (frac >= 0) {
						const float bw = std::min(maxW - 16 * k, 260 * k);
						dl->AddRectFilled({ x + 16 * k, gy + 2 * k }, { x + 16 * k + bw, gy + 5 * k }, IM_COL32(20, 16, 12, 170));
						dl->AddRectFilled({ x + 16 * k, gy + 2 * k }, { x + 16 * k + bw * std::clamp(frac, 0.0f, 1.0f), gy + 5 * k }, IM_COL32(214, 178, 96, 255));
						gy += 10 * k;
					}
					for (const auto& r : sl) {
						Txt(dl, g_body, 15 * Q * k, { x + 14 * k, gy }, IM_COL32(190, 205, 235, 235), r, 1.2f * k, IM_COL32(0, 0, 0, 220));
						gy += 19 * Q * k;
					}
					y += h + 12 * k;
				};
				if (!s.questTitle.empty()) {
					std::string line = s.questGoal;
					if (s.questTimer >= 0) {
						const int t = std::max(0, static_cast<int>(std::ceil(s.questTimer)));
						line += "   " + std::to_string(t / 60) + ":" + (t % 60 < 10 ? "0" : "") + std::to_string(t % 60);
					}
					block(s.questTitle, { line }, s.questSub, s.questFrac, s.questWarn);
				}
				for (const auto& t : s.tracked) {
					if (t.title == s.questTitle) continue;
					block(t.title, t.goals, std::string(), -1.0f, false);
					if (y > size.y * 0.62f) break;
				}
			}
			// the trial under way at night: a slim line under the compass - its name, its count, its clock
			if (!Hud::kEdgeHud && !s.questTitle.empty() && !s.perkMenu) {
				// (Noah: "the box displaying the current trial" sat over Edge UI's compass) below it
				const float y0 = (Hud::kEdgeHud ? 158 : 100) * k, cxs = size.x * 0.5f;
				const ImU32 warn = IM_COL32(255, 96, 70, 255);
				const bool  blink = s.questWarn && std::fmod(now, 0.8f) < 0.4f;
				TxtC(dl, g_title, 20 * k, cxs, y0, Fade(kGold, 0.95f), s.questTitle, 2 * k, IM_COL32(150, 70, 255, 200));
				std::string line = s.questGoal;
				if (s.questTimer >= 0) {
					const int t = std::max(0, static_cast<int>(std::ceil(s.questTimer)));
					line += "     " + std::to_string(t / 60) + ":" + (t % 60 < 10 ? "0" : "") + std::to_string(t % 60);
				}
				TxtC(dl, g_body, 17 * k, cxs, y0 + 27 * k, blink ? warn : IM_COL32(225, 216, 196, 235), line, 1.2f * k, IM_COL32(0, 0, 0, 220));
				if (!s.questSub.empty()) {  // (the trials remade) the altar voice's riddle, in two lines at most, under the bar
					std::vector<std::string> rows(1), words;
					for (std::size_t p0 = 0, p1; p0 < s.questSub.size(); p0 = p1 + 1) {
						p1 = s.questSub.find(' ', p0);
						if (p1 == std::string::npos) p1 = s.questSub.size();
						if (p1 > p0) words.push_back(s.questSub.substr(p0, p1 - p0));
					}
					for (const auto& w : words) {
						if (!rows.back().empty() && Measure(g_body, 16 * k, rows.back() + " " + w).x > 640 * k && rows.size() < 3) rows.emplace_back();
						rows.back() += (rows.back().empty() ? "" : " ") + w;
					}
					for (std::size_t r = 0; r < rows.size(); ++r) TxtC(dl, g_body, 16 * k, cxs, y0 + (62 + 20 * static_cast<float>(r)) * k, IM_COL32(190, 205, 235, 235), rows[r], 1.2f * k, IM_COL32(0, 0, 0, 220));
				}
				const float bw = 220 * k;
				const float fr = std::clamp(s.questFrac, 0.0f, 1.0f);
				dl->AddRectFilled({ cxs - bw * 0.5f, y0 + 52 * k }, { cxs + bw * 0.5f, y0 + 55 * k }, IM_COL32(20, 16, 12, 170));
				dl->AddRectFilled({ cxs - bw * 0.5f, y0 + 52 * k }, { cxs - bw * 0.5f + bw * fr, y0 + 55 * k }, IM_COL32(214, 178, 96, 255));
			}
			// (Noah: the Helgen skip never showed) its standing line at the foot of the screen, a gold bar filling as it is held
			if (s.skipHint) {
				const std::string t = g_padLast ? "Hold " + Hud::PadWord("A") + " to skip Helgen" : std::string("Hold H to skip Helgen");
				const float cy = size.y - 92 * k, w = Measure(g_body, 20 * k, t).x + 60 * k;
				Panel(dl, { size.x * 0.5f - w * 0.5f, cy - 8 * k }, { size.x * 0.5f + w * 0.5f, cy + 34 * k }, k, 0.85f);
				TxtC(dl, g_body, 20 * k, size.x * 0.5f, cy, IM_COL32(232, 226, 214, 240), t);
				if (s.skipFrac > 0) dl->AddRectFilled({ size.x * 0.5f - w * 0.5f, cy + 31 * k }, { size.x * 0.5f - w * 0.5f + w * s.skipFrac, cy + 34 * k }, kGold);
			}
			// the heart-stone's runes become words: each one burns out of the rock in turn (a second apart), glows, and
			// settles into its meaning; the shout's name comes last
			if (s.revealTime > 0) {
				const float t = 8.0f - s.revealTime, out = std::clamp(s.revealTime / 1.2f, 0.0f, 1.0f);
				const ImU32 col = IM_COL32((s.revealColor >> 16) & 0xFF, (s.revealColor >> 8) & 0xFF, s.revealColor & 0xFF, 255);
				const float cy = size.y * 0.34f, gap = 230 * k;
				for (int i = 0; i < 3; ++i) {
					const float ti = t - 0.4f - 1.1f * i;
					if (ti <= 0 || s.revealW[i].empty()) continue;
					const float in = std::clamp(ti / 0.6f, 0.0f, 1.0f), burn = std::max(0.0f, 1.0f - ti / 1.4f);
					const float x = size.x * 0.5f + (i - 1) * gap, rise = (1.0f - in) * 26 * k;
					TxtC(dl, g_title, (46 + 14 * burn) * k, x, cy + rise, Fade(burn > 0.05f ? IM_COL32(255, 244, 220, 255) : kIce, in * out), s.revealW[i], (3 + 8 * burn) * k, Fade(col, (0.55f + 0.45f * burn) * in * out));
					if (ti > 0.8f && !s.revealT[i].empty()) {
						TxtC(dl, g_body, 19 * k, x, cy + 66 * k, Fade(IM_COL32(220, 210, 190, 235), std::clamp((ti - 0.8f) / 0.6f, 0.0f, 1.0f) * out), s.revealT[i], 1.2f * k, IM_COL32(0, 0, 0, 200));
					}
				}
				if (t > 4.2f) {
					const float a = std::clamp((t - 4.2f) / 0.8f, 0.0f, 1.0f) * out;
					Divider(dl, size.x * 0.5f, cy + 104 * k, 260 * k, k, a);
					TxtC(dl, g_title, 24 * k, size.x * 0.5f, cy + 122 * k, Fade(kGold, a), "THU'UM LEARNED: " + s.revealName, 2 * k, Fade(col, 0.6f * a));
				}
			}
			// (Noah, 2026-11-24: "the pop up where it says Sanctuary of X city on the top of my screen should be removed since it
			// overlaps with my compass") no longer drawn: the compass's own "Curse Lifted" says it
			// Kindling a ward-fire: a glowing gold ring round the crosshair that fills smoothly (the game sends the
			// progress a few times a second; the ring runs on between, at the kindling's own pace)
			{
				static float shown = 0;
				if (s.wardFrac > 0.001f) {
					const float pace = dt / 5.0f;
					shown = s.wardFrac > shown ? std::min(s.wardFrac + pace * 3, shown + std::max(pace, (s.wardFrac - shown) * std::min(1.0f, dt * 10))) : s.wardFrac;
					shown = std::clamp(shown, 0.0f, 1.0f);
				} else {
					shown = 0;
				}
				if (shown > 0.001f) {
					const ImVec2 cc{ size.x * 0.5f, size.y * 0.5f };
					const float  R = 46 * k, a0 = -RE::NI_PI / 2, a1 = a0 + 2 * RE::NI_PI * shown;
					const int    segs = std::max(8, static_cast<int>(256 * shown));
					dl->AddCircle(cc, R, IM_COL32(20, 16, 12, 170), 256, 7 * k);       // the dark track
					dl->AddCircle(cc, R, Fade(kGold, 0.18f), 256, 1.2f * k);           // its faint gold edge
					for (const auto [w, al] : { std::pair{ 16.0f, 0.06f }, { 11.0f, 0.10f }, { 7.0f, 0.22f } }) {  // the glow
						dl->PathArcTo(cc, R, a0, a1, segs);
						dl->PathStroke(Fade(IM_COL32(255, 190, 80, 255), al * (0.85f + 0.15f * std::sin(now * 5))), 0, w * k);
					}
					dl->PathArcTo(cc, R, a0, a1, segs);
					dl->PathStroke(IM_COL32(255, 214, 120, 255), 0, 3.6f * k);             // the gold itself
					dl->PathArcTo(cc, R, a0, a1, segs);
					dl->PathStroke(IM_COL32(255, 248, 220, 210), 0, 1.2f * k);             // its bright core
					const ImVec2 head{ cc.x + std::cos(a1) * R, cc.y + std::sin(a1) * R };  // the spark at its tip
					dl->AddCircleFilled(head, 9 * k, IM_COL32(255, 200, 90, 50), 24);
					dl->AddCircleFilled(head, 4.5f * k, IM_COL32(255, 230, 160, 160), 24);
					dl->AddCircleFilled(head, 2.2f * k, IM_COL32(255, 255, 240, 255), 16);
					TxtC(dl, g_title, 20 * k, cc.x, cc.y + R + 14 * k, IM_COL32(255, 214, 140, 255), "KINDLING THE WARD-FIRE", 2 * k, IM_COL32(255, 140, 30, 255));
				}
			}
			// (the Banner and the Lore card: drawn last, over every panel - DrawMessages)

			// health bars over the wounded: black iron plates with chamfered ends and bronze caps, the blood (always red)
			// draining from the right with a pale wound that follows it down; the tougher the foe, the hotter the red fire
			// round its plate (FlameBorder: specials smoulder, elites blaze, champions roar); other foes' names in iron (these replace Skyrim's bar under the compass)
			// (Noah: "bring back the health bars above enemies - super simplistic and high quality, to match Edge UI") with
			// Edge UI: a slim bar over each wounded foe - a dark smoked trough, a thin bronze hairline round it, the blood
			// draining from the right with a pale wound following; elites and bosses a little longer, their names above
			if (Hud::kEdgeHud && !s.perkMenu) {
				static std::unordered_map<std::uint32_t, std::pair<float, float>> edgeWound;  // id -> (pale wound, fade in)
				static float edgeSweep = 0;
				if ((edgeSweep += dt) > 5.0f) {
					edgeSweep = 0;
					std::erase_if(edgeWound, [&](const auto& e) { return std::none_of(s.enemyBars.begin(), s.enemyBars.end(), [&](const auto& b) { return b.id == e.first; }); });
				}
				for (const auto& b : s.enemyBars) {
					auto& [pale, in] = edgeWound.try_emplace(b.id, b.frac, 0.0f).first->second;
					pale = b.frac > pale ? b.frac : std::max(b.frac, pale - dt * 0.5f);
					in = std::min(1.0f, in + dt * 6.0f);
					const float  sc = std::clamp(b.scale, 0.6f, 1.4f);
					const float  w = std::round((b.rank == 2 ? 120.0f : b.rank == 1 || b.rank == 4 ? 96.0f : 72.0f) * k * sc), h = std::max(2.0f, std::round((b.rank >= 1 && b.rank <= 2 ? 5.0f : 4.0f) * k * sc));
					const ImVec2 c{ std::round(b.x * size.x), std::round(b.y * size.y) };
					const ImVec2 a{ c.x - w * 0.5f, c.y - h * 0.5f }, z{ c.x + w * 0.5f, c.y + h * 0.5f };
					const float  al = in;
					dl->AddRectFilled({ a.x - 2 * k, a.y - 2 * k }, { z.x + 2 * k, z.y + 2 * k }, Fade(IM_COL32(6, 6, 8, 170), al));  // the smoked plate
					if (!Hud::kTally) dl->AddRect({ a.x - 2 * k, a.y - 2 * k }, { z.x + 2 * k, z.y + 2 * k }, Fade(kGoldDim, al), 0.0f, 0, 1.0f);       // the bronze hairline (Ember Tally: none)
					dl->AddRectFilled(a, z, Fade(IM_COL32(40, 14, 14, 200), al));                                                   // the trough
					if (pale > b.frac) dl->AddRectFilled({ a.x + w * b.frac, a.y }, { a.x + w * pale, z.y }, Fade(IM_COL32(232, 214, 186, 170), al));
					// (Dec 16, his: "display the summon's name and their health above their head") your own (rank 4) in the Necromancer's violet
					const ImU32 lit = b.rank == 4 ? IM_COL32(176, 112, 255, 255) : b.rank == 2 ? IM_COL32(214, 72, 46, 255) : IM_COL32(186, 34, 30, 255), deep = b.rank == 4 ? IM_COL32(60, 20, 110, 255) : IM_COL32(110, 16, 16, 255);
					dl->AddRectFilledMultiColor(a, { a.x + w * b.frac, z.y }, Fade(lit, al), Fade(lit, al), Fade(deep, al), Fade(deep, al));
					// (Noah, Dec 12, 19:26: "Showing debuffs above the enemy health bar like a small circle of the debuffs element ... make them
					// centered and if there are multiple it stacks next to the other ones shown. Don't make them too large either") a small
					// coin for each debuff on it, in its element's colour, side by side, centred over the bar (and over its name)
					if (b.debuffs) {
						static constexpr ImU32 kPip[Gun::kDebuffKinds][2] = {   // (lit middle, deep rim) fire, frost, shock (lightning yellow - filmed: a violet one read as the weakened), poison, weakened, drained, acid
							{ IM_COL32(255, 168, 70, 255), IM_COL32(170, 52, 10, 255) },  { IM_COL32(200, 236, 255, 255), IM_COL32(60, 130, 200, 255) },
							{ IM_COL32(255, 246, 170, 255), IM_COL32(190, 150, 20, 255) }, { IM_COL32(120, 210, 110, 255), IM_COL32(30, 100, 40, 255) },
							{ IM_COL32(206, 140, 255, 255), IM_COL32(96, 30, 150, 255) }, { IM_COL32(255, 110, 120, 255), IM_COL32(130, 10, 24, 255) },
							{ IM_COL32(220, 255, 90, 255), IM_COL32(100, 150, 10, 255) }, { IM_COL32(168, 96, 255, 255), IM_COL32(40, 8, 70, 255) },   // (+ Dec 14: Shadowflame)
							// (Dec 18: bleed, paralysis, frenzy, Death Mark, frozen solid - until his emblems come)
							{ IM_COL32(230, 50, 50, 255), IM_COL32(110, 0, 10, 255) }, { IM_COL32(170, 245, 255, 255), IM_COL32(40, 140, 170, 255) },
							{ IM_COL32(255, 90, 210, 255), IM_COL32(130, 10, 100, 255) }, { IM_COL32(150, 80, 220, 255), IM_COL32(30, 6, 60, 255) },
							{ IM_COL32(245, 252, 255, 255), IM_COL32(120, 180, 230, 255) },
							{ IM_COL32(255, 226, 110, 255), IM_COL32(170, 110, 10, 255) } };   // (Dec 20: the Golden Fire)
						int n = 0;
						for (int d = 0; d < Gun::kDebuffKinds; ++d) if (b.debuffs & (1u << d)) ++n;
						const float r = std::round((g_debuffIcons ? 7.0f : 4.0f) * k * sc), gap = std::round(3.0f * k * sc);   // (Dec 18: his emblems, read at a glance)
						float nameH = 0;
						if ((b.rank == 1 || b.rank == 2 || b.rank == 4) && !b.name.empty()) nameH = std::max(10.0f * k, 12.0f * k * sc) * 1.2f + 3 * k;
						const float cy = a.y - 2 * k - nameH - r - 3 * k;
						float x = c.x - (n * 2 * r + (n - 1) * gap) * 0.5f + r;
						for (int d = 0; d < Gun::kDebuffKinds; ++d) {
							if (!(b.debuffs & (1u << d))) continue;
							dl->AddCircleFilled({ x, cy }, r + 1.2f * k, Fade(IM_COL32(6, 6, 8, 200), al), 16);   // (a dark edge, so it reads on any sky)
							if (g_debuffIcons) {   // (Dec 18: his rune-coin for it)
								const float u = static_cast<float>(d % 4) * 0.25f, v = static_cast<float>(d / 4) * 0.25f;
								dl->AddImage(ImTextureID(reinterpret_cast<std::uintptr_t>(g_debuffIcons)), { x - r, cy - r }, { x + r, cy + r }, { u, v }, { u + 0.25f, v + 0.25f }, Fade(IM_COL32(255, 255, 255, 255), al));
							} else {
								dl->AddCircleFilled({ x, cy }, r, Fade(kPip[d][1], al), 16);
								dl->AddCircleFilled({ x - r * 0.15f, cy - r * 0.2f }, r * 0.58f, Fade(kPip[d][0], al), 14);
							}
							// (Noah, Dec 12, 19:41: "make a thin white outline around the debuff emblem that drains smoothly for as long as the
							// debuff lasts") a thin white ring, from the top round clockwise, as much of it as the debuff has left
							if (const float left = b.debuffLeft[d]; left > 0.01f) {
								constexpr float kTop = -1.5707963f;
								dl->PathArcTo({ x, cy }, r + 0.6f * k, kTop, kTop + left * 6.2831853f, std::max(8, static_cast<int>(28 * left)));
								dl->PathStroke(Fade(IM_COL32(245, 245, 250, 235), al), 0, std::max(1.0f, 1.1f * k));
							}
							x += 2 * r + gap;
						}
					}
					if (b.rank == 1 || b.rank == 2 || b.rank == 4) {  // a small diamond at each end, as Edge's dividers
						if (!Hud::kTally) for (float x : { a.x - 6 * k, z.x + 6 * k }) {
							dl->AddQuadFilled({ x, c.y - 3 * k }, { x + 3 * k, c.y }, { x, c.y + 3 * k }, { x - 3 * k, c.y }, Fade(kGold, al));
						}
						if (!b.name.empty()) {
							const float  fs = std::max(10.0f * k, 12.0f * k * sc);
							if (Hud::kTally) {
								const ImVec2 ts = TMeasure(HF(), fs * 1.1f, b.name, 0.06f);
								TText(dl, HF(), fs * 1.1f, { std::round(c.x - ts.x * 0.5f), std::round(a.y - 3 * k - ts.y) }, Fade(kTInk, al), b.name, 0.06f);
							} else {
							const ImVec2 ts = Measure(g_body, fs, b.name);
							Txt(dl, g_body, fs, { std::round(c.x - ts.x * 0.5f), std::round(a.y - 4 * k - ts.y) }, Fade(IM_COL32(228, 216, 190, 235), al), b.name, 1.0f * k, IM_COL32(0, 0, 0, 220));
							}
						}
					}
				}
			}
			if (!Hud::kEdgeHud && !s.perkMenu) {
				static std::unordered_map<std::uint32_t, std::pair<float, float>> wound;  // id -> (pale wound, fade in)
				static float sweep = 0;
				if ((sweep += dt) > 5.0f) {
					sweep = 0;
					std::erase_if(wound, [&](const auto& e) { return std::none_of(s.enemyBars.begin(), s.enemyBars.end(), [&](const auto& b) { return b.id == e.first; }); });
				}
				// bars that would overlap (foes standing together) are stacked: the nearer (larger) keeps its place, the
				// others step up above it, name and all
				auto bars = s.enemyBars;
				{
					std::vector<std::size_t> order(bars.size());
					for (std::size_t i = 0; i < order.size(); ++i) order[i] = i;
					std::sort(order.begin(), order.end(), [&](auto x, auto y) { return bars[x].scale > bars[y].scale; });
					std::vector<ImVec4> placed;  // x0, y0, x1, y1 in pixels
					for (auto i : order) {
						auto&       b = bars[i];
						const float w = ((b.rank == 2 ? 150 : b.rank == 1 ? 124 : 100) * k * b.scale) + 24 * k * b.scale;
						const float h = (b.rank >= 1 && b.rank <= 2 ? 9 : 7) * k * b.scale, top = h / 2 + 22 * k * b.scale, bot = h / 2 + 5 * k;
						const float cx = b.x * size.x;
						float       cy = b.y * size.y;
						for (int guard = 0; guard < 8; ++guard) {
							bool moved = false;
							for (const auto& r : placed) {
								if (cx + w / 2 > r.x && cx - w / 2 < r.z && cy + bot > r.y && cy - top < r.w) {
									cy = r.y - bot - 2 * k;
									moved = true;
								}
							}
							if (!moved) break;
						}
						placed.push_back({ cx - w / 2, cy - top, cx + w / 2, cy + bot });
						b.y = cy / size.y;
					}
				}
				for (const auto& b : bars) {
					auto& [pale, in] = wound.try_emplace(b.id, b.frac, 0.0f).first->second;
					pale = b.frac > pale ? b.frac : std::max(b.frac, pale - dt * 0.35f);
					in = std::min(1.0f, in + dt * 5.0f);
					const float sc = b.scale * (0.85f + 0.15f * EaseOut(in));
					const float w = (b.rank == 2 ? 150 : b.rank == 1 ? 124 : 100) * k * sc, h = (b.rank >= 1 && b.rank <= 2 ? 9 : 7) * k * sc;
					const ImVec2 c{ b.x * size.x, b.y * size.y };
					const ImVec2 a{ c.x - w / 2, c.y - h / 2 }, z{ c.x + w / 2, c.y + h / 2 };
					const float  al = in;
					const ImU32  col = IM_COL32((b.color >> 16) & 0xFF, (b.color >> 8) & 0xFF, b.color & 0xFF, 255);
					const ImU32  deep = IM_COL32(((b.color >> 16) & 0xFF) * 4 / 10, ((b.color >> 8) & 0xFF) * 4 / 10, (b.color & 0xFF) * 4 / 10, 255);
					const ImU32  trim = b.fury >= 2 ? IM_COL32(200, 64, 40, 255) : b.fury == 1 ? IM_COL32(150, 70, 52, 255) : IM_COL32(118, 104, 86, 255);
					const float  p = 3.0f * k * sc, e = h * 0.5f + p + 4.0f * k * sc;  // plate margin, chamfer reach
					const ImVec2 plate[6] = { { a.x - e, c.y }, { a.x - p, a.y - p }, { z.x + p, a.y - p }, { z.x + e, c.y }, { z.x + p, z.y + p }, { a.x - p, z.y + p } };
					FlameBorder(dl, { a.x - p, a.y - p }, { z.x + p, z.y + p }, b.fury, now + (b.id % 97) * 0.37f, al, k * sc);
					dl->AddConvexPolyFilled(plate, 6, Fade(IM_COL32(9, 8, 10, 225), al));
					dl->AddPolyline(plate, 6, Fade(trim, 0.85f * al), ImDrawFlags_Closed, 1.2f * k);
					dl->AddRectFilled(a, z, Fade(IM_COL32(28, 8, 8, 235), al));                                       // the empty trough
					if (pale > b.frac) {
						dl->AddRectFilled({ a.x + w * b.frac, a.y }, { a.x + w * pale, z.y }, Fade(IM_COL32(222, 196, 160, 150), al));  // the fresh wound
					}
					dl->AddRectFilledMultiColor(a, { a.x + w * b.frac, z.y }, Fade(col, al), Fade(col, al), Fade(deep, al), Fade(deep, al));
					dl->AddLine({ a.x, a.y + 0.5f * k }, { a.x + w * b.frac, a.y + 0.5f * k }, Fade(IM_COL32(255, 210, 190, 120), al), 1.0f * k);  // wet sheen
					if (b.rank == 1 || b.rank == 2) {  // quarters, notched into the iron
						for (int q = 1; q < 4; ++q) {
							const float x = a.x + w * q / 4.0f;
							dl->AddLine({ x, a.y }, { x, z.y }, Fade(IM_COL32(0, 0, 0, 200), al), 1.2f * k);
						}
					}
					if (!b.name.empty()) {
						const float fs = std::max(9.0f * k, (b.rank == 2 ? 12.5f : b.rank == 1 ? 11.5f : 11.0f) * k * sc);
						const ImU32 nc = b.rank == 2 ? IM_COL32(255, 196, 150, 255) : b.rank == 1 ? IM_COL32(255, 176, 150, 255) : IM_COL32(222, 212, 192, 255);
						std::string up = b.name;
						if (b.rank == 2 || b.rank == 1) {
							std::transform(up.begin(), up.end(), up.begin(), [](unsigned char ch) { return static_cast<char>(std::toupper(ch)); });
						}
						ImFont*      nf = b.rank == 3 ? g_body : g_title;
						const ImVec2 ts = Measure(nf, fs, up);
						const ImVec2 tp{ std::round(c.x - ts.x * 0.5f), std::round(a.y - p - 3.0f * k - ts.y) };  // centred on the bar, just above it
						Txt(dl, nf, fs, tp, Fade(nc, al), up, 1.0f * k, IM_COL32(0, 0, 0, 255));
					}
				}
			}

			// The ritual circle's words over the altar (the ring itself and the souls are in the world: src/Curse.cpp RingWorld,
			// tools/trialfx.py - the screen-drawn ring, runes and wisps cut 2026-11-24)
			if (Hud::kTally && !s.perkMenu) { BoxFade bf(dl, "altarquest"); TallyAltarQuest(dl, s, size); }
			if (!Hud::kTally && s.ringOn && !s.perkMenu) {
				const float fl = std::clamp(s.ringFlash, 0.0f, 1.0f);
				const ImU32 cold = IM_COL32(120, 170, 255, 255);
				if (s.ringLabelOn && !s.ringHead.empty()) {  // (the trials remade: a count, not seconds)
					const ImVec2 c{ s.ringLabelX * size.x, s.ringLabelY * size.y };
					TxtC(dl, g_title, 20 * k, c.x, c.y, fl > 0.01f ? IM_COL32(255, 120, 100, 255) : kParch, s.ringHead, 2 * k, cold);
					if (!s.ringSub.empty()) TxtC(dl, g_num, 26 * k, c.x, c.y + 26 * k, IM_COL32(230, 238, 255, 240), s.ringSub, 1.5f * k, cold);
				} else if (s.ringLabelOn) {
					const ImVec2 c{ s.ringLabelX * size.x, s.ringLabelY * size.y };
					const std::string head = s.ringHold ? (s.ringInside ? "STAND IN THE CIRCLE" : "HOLD THE CIRCLE") : (s.ringInside ? "THE DEAD ARE IN THE CIRCLE" : "KEEP THE DEAD OUT");
					TxtC(dl, g_title, 20 * k, c.x, c.y, fl > 0.01f || s.ringInside ? IM_COL32(255, 120, 100, 255) : kParch, head, 2 * k, cold);
					TxtC(dl, g_num, 26 * k, c.x, c.y + 26 * k, IM_COL32(230, 238, 255, 240), std::to_string(std::max(0, s.ringSeconds)) + "s", 1.5f * k, cold);
				}
			}

			// The quest's way-mark: a burning diamond over the objective, or at the screen's edge pointing the way.
			if (kOwnQuestUi && s.objOn && !s.perkMenu) {
				const ImU32 col = IM_COL32(236, 168, 72, 255), dark = IM_COL32(20, 12, 8, 230);
				const float m = 70 * k;
				ImVec2      p{ s.objX * size.x, s.objY * size.y };
				const bool  onScreen = s.objFront && p.x > m && p.x < size.x - m && p.y > m && p.y < size.y - m;
				const int   meters = static_cast<int>(s.objDist * 0.01428f);
				const std::string dist = std::to_string(meters) + " m";
				const float pulse = 0.75f + 0.25f * std::sin(now * 3.0f);
				(void)dark;
				auto diamond = [&](ImVec2 c, float r) { TQuestMark(dl, c, r, 1.0f); };   // (Dec 6: Skyrim's own quest mark)
				if (onScreen) {
					diamond(p, 15 * k);
					TxtC(dl, g_title, 17 * k, p.x, p.y - 46 * k, IM_COL32(236, 222, 190, 235), s.objLabel, 1.5f * k, col);
					TxtC(dl, g_num, 15 * k, p.x, p.y + 20 * k, IM_COL32(220, 196, 150, 220), dist);
				} else {
					ImVec2 d{ p.x - size.x * 0.5f, p.y - size.y * 0.5f };
					if (!s.objFront) {
						d = { -d.x, -d.y };
						if (std::abs(d.y) < 1.0f) d.y = 1.0f;
						d.y = std::abs(d.y) * 0.25f + size.y * 0.2f;  // behind you: shown low on the screen, turned the right way
					}
					const float len = std::max(1.0f, std::sqrt(d.x * d.x + d.y * d.y));
					const ImVec2 u{ d.x / len, d.y / len };
					const float  hx = size.x * 0.5f - m, hy = size.y * 0.5f - m;
					const float  t = std::min(std::abs(u.x) > 1e-4f ? hx / std::abs(u.x) : 1e9f, std::abs(u.y) > 1e-4f ? hy / std::abs(u.y) : 1e9f);
					const ImVec2 c{ size.x * 0.5f + u.x * t, size.y * 0.5f + u.y * t };
					diamond(c, 13 * k);
					const ImVec2 tip{ c.x + u.x * 34 * k, c.y + u.y * 34 * k }, n{ -u.y, u.x };
					const ImVec2 b0{ c.x + u.x * 20 * k + n.x * 9 * k, c.y + u.y * 20 * k + n.y * 9 * k }, b1{ c.x + u.x * 20 * k - n.x * 9 * k, c.y + u.y * 20 * k - n.y * 9 * k };
					dl->AddTriangleFilled(tip, b0, b1, Fade(col, pulse));
					TxtC(dl, g_num, 14 * k, c.x - u.x * 34 * k, c.y - u.y * 34 * k - 8 * k, IM_COL32(220, 196, 150, 220), dist);
				}
			}

			// The shrine's menu: docked at the right edge and see-through (the dead keep coming while it is open),
			// every choice one key away. Its roll is drawn here too, and a small strip under the crosshair while the
			// menu is closed.
			const auto spellCol = [](int g, float a) {
				const std::uint32_t c = ArmsColor(g);
				return IM_COL32((c >> 16) & 0xFF, (c >> 8) & 0xFF, c & 0xFF, static_cast<int>(255 * std::clamp(a, 0.0f, 1.0f)));
			};
			const auto keyCap = [&](ImVec2 at, const std::string& key, bool live) {
				if (g_padLast) {  // the controller's own button, not a letter
					const std::string_view g = key == "\xE2\x86\x91" ? "DU" : key == "\xE2\x86\x93" ? "DD" : key == "\xE2\x86\x90" ? "DL" : key == "\xE2\x86\x92" ? "DR" : std::string_view(key);
					PadGlyph(dl, { at.x + 13 * k, at.y + 13 * k }, 13 * k, g, live ? 1.0f : 0.45f);
					return;
				}
				const ImVec2 kb{ at.x + 26 * k, at.y + 26 * k };
				dl->AddRectFilled(at, kb, live ? IM_COL32(60, 30, 18, 230) : IM_COL32(26, 22, 20, 210), 3 * k);
				dl->AddRect(at, kb, live ? kGold : kGoldDim, 3 * k, 0, 1.2f * k);
				TxtC(dl, g_num, 17 * k, at.x + 13 * k, at.y + 3 * k, live ? kParch : IM_COL32(150, 140, 125, 255), key);
			};
			(void)keyCap;  // (the altar is driven by its focus now: Shops Row)
			if (s.perkMenu && Hud::kTally) {
				StoneAltar(dl, s, size, now);   // (Noah, Dec 24: the altar's menu in its own stone - HudAltar.inl; TallyAltar is the one before it)
			} else if (s.perkMenu) {
				const float w = 470 * k;
				const bool  shout = s.shrineShout >= 0 && s.shrineShout < static_cast<int>(gen::kShouts.size());
				// (Noah: scroll down to the altar's trials) one panel, its trials below the rest; as tall as the screen allows,
				// the rows sliding to keep the one in focus in view
				const float trialsH = (s.trialsOn ? 112 * k + 5 * 70 * k + 104 * k : 0.0f) + (s.whispers.empty() ? 0.0f : 56 * k + 5 * 40 * k + 50 * k * s.whispers.size());
				static float measuredH = 0;  // (Noah: "five white dots under Leave the Altar" - the tops of the lines below it, cut by a short guess) the panel's real height, from the last frame
				const float guessH = (shout ? 610 : 532) * k + 86 * k + 78 * k + 56 * k + trialsH;
				const float contentH = measuredH > 0 ? measuredH + 40 * k : guessH;
				const float h = std::min(contentH, size.y - 60 * k);
				const ImVec2 a{ size.x * 0.5f - w * 0.5f, std::max(24 * k, size.y * 0.5f - h * 0.5f - 10 * k) }, b{ a.x + w, a.y + h };  // (Noah: centred, clear of the HUD)
				// (Noah: "make the box a transparent gradient for the background and match Edge's UI style") no box: a smoked band
				// that is darkest behind the rows and fades to nothing at both sides, a gold hairline over and under it that fades too
				{
					const float  pad = 150 * k, mid = 0.62f;
					const ImVec2 A{ a.x - pad, a.y }, B{ b.x + pad, b.y };
					const float  x1 = a.x + 30 * k, x2 = b.x - 30 * k;
					const ImU32  clear = IM_COL32(6, 6, 7, 0), dark = IM_COL32(6, 6, 7, static_cast<int>(255 * mid));
					dl->AddRectFilledMultiColor(A, { x1, B.y }, clear, dark, dark, clear);
					dl->AddRectFilled({ x1, A.y }, { x2, B.y }, dark);
					dl->AddRectFilledMultiColor({ x2, A.y }, B, dark, clear, clear, dark);
					for (const float hy : { a.y, b.y }) {
						const float hw = (B.x - A.x) * 0.5f, hx = (A.x + B.x) * 0.5f;
						dl->AddRectFilledMultiColor({ hx - hw, hy - 0.6f * k }, { hx, hy + 0.6f * k }, IM_COL32(196, 170, 112, 0), IM_COL32(196, 170, 112, 170), IM_COL32(196, 170, 112, 170), IM_COL32(196, 170, 112, 0));
						dl->AddRectFilledMultiColor({ hx, hy - 0.6f * k }, { hx + hw, hy + 0.6f * k }, IM_COL32(196, 170, 112, 170), IM_COL32(196, 170, 112, 0), IM_COL32(196, 170, 112, 0), IM_COL32(196, 170, 112, 170));
					}
				}
				static float scroll = 0, scrollGoal = 0;
				static float focusY0 = 0, focusY1 = 0;
				scrollGoal = std::clamp(scrollGoal, 0.0f, std::max(0.0f, contentH - h));
				scroll += (scrollGoal - scroll) * std::min(1.0f, dt * 10.0f);
				const float cx = (a.x + b.x) * 0.5f;
				dl->PushClipRect({ a.x, a.y + 6 * k }, { b.x, b.y - 16 * k }, true);  // (no key line under it now)
				// (Noah: "a complete rework of the echo altar UI so it changes depending on which class the player is using")
				// the class's own colour runs through it - its name under the title, its rows' marks, its progress bars
				const int   altarCls = Classes::Get();
				static constexpr ImU32 kClassTint[4] = { IM_COL32(178, 132, 255, 255), IM_COL32(255, 138, 70, 255), IM_COL32(74, 168, 92, 255) /* (Dec 5: the Alchemist's deep forest green) */, IM_COL32(120, 182, 255, 255) };
				const ImU32 tint = altarCls >= 0 && altarCls < 4 ? kClassTint[altarCls] : kGold;
				TxtC(dl, g_title, 27 * k, cx, a.y + 16 * k - scroll, IM_COL32(232, 214, 176, 255), "THE ECHO ALTAR", Hud::kEdgeHud ? 0.0f : 2.5f * k, IM_COL32(70, 140, 255, 255));
				Divider(dl, cx, a.y + 54 * k - scroll, w * 0.38f, k);
				float y = a.y + 68 * k - scroll;
				if (altarCls >= 0) {
					static constexpr const char* kCalling[4] = { "THE SUMMONER'S ALTAR", "THE DESTRUCTION MAGE'S ALTAR", "THE ALCHEMIST'S ALTAR", "THE DOOMCALLER'S ALTAR" };
					TxtC(dl, g_body, 15 * k, cx, y - 8 * k, Fade(tint, 0.95f), kCalling[altarCls], 0.0f, 0);
					y += 18 * k;
				}
				if (s.altarFreed) {  // (Noah: "something to show it's freed - Curse Lifted") a gold seal under the title
					const float sy = y + 2 * k, tw = Measure(g_title, 17 * k, "CURSE LIFTED").x;
					for (const float sx : { cx - tw * 0.5f - 22 * k, cx + tw * 0.5f + 22 * k }) {
						dl->AddQuadFilled({ sx, sy + 3 * k }, { sx + 5 * k, sy + 9 * k }, { sx, sy + 15 * k }, { sx - 5 * k, sy + 9 * k }, kGold);
					}
					TxtGoldC(dl, g_title, 17 * k, cx, sy, "CURSE LIFTED", 1.0f);
					y += 26 * k;
				}
				const float L = a.x + 20 * k, Rr = b.x - 20 * k;
				// (Noah: one way through the altar) the row in focus - D-pad / W S to move, A / Enter to take it
				const auto focusRow = [&](int row, float y0, float y1) {
					if (s.altarFocus != row) return;
					focusY0 = y0 + scroll, focusY1 = y1 + scroll;  // (in the content's own space)
					const ImVec2 ra{ a.x + 10 * k, y0 }, rb{ b.x - 10 * k, y1 };
					if (Hud::kEdgeHud) {  // (Edge UI) a soft gold wash fading to the right, a thin gold bar at its left
						dl->AddRectFilledMultiColor(ra, rb, IM_COL32(196, 170, 112, 52), IM_COL32(196, 170, 112, 0), IM_COL32(196, 170, 112, 0), IM_COL32(196, 170, 112, 52));
						dl->AddRectFilled(ra, { ra.x + 2.5f * k, rb.y }, tint);  // (in the class's colour)
						return;
					}
					dl->AddRectFilled(ra, rb, IM_COL32(196, 170, 112, 18 + static_cast<int>(10 * std::sin(now * 4.0f))), 4 * k);
					dl->AddRect(ra, rb, kGold, 4 * k, 0, 1.5f * k);
					const float my = (y0 + y1) * 0.5f;
					dl->AddTriangleFilled({ ra.x - 2 * k, my - 8 * k }, { ra.x - 2 * k, my + 8 * k }, { ra.x + 7 * k, my }, kGold);
				};
				const auto bullet = [&](ImVec2 at, int row, bool live) {  // where each row's key once was: a rune-diamond, lit in focus
					const ImVec2 c{ at.x + 13 * k, at.y + 13 * k };
					const bool   on = s.altarFocus == row;
					const float  r = (on ? 8.0f : 6.0f) * k;
					dl->AddQuadFilled({ c.x, c.y - r }, { c.x + r, c.y }, { c.x, c.y + r }, { c.x - r, c.y }, on ? kGold : live ? (Hud::kEdgeHud ? IM_COL32(170, 160, 140, 200) : IM_COL32(80, 130, 190, 230)) : IM_COL32(50, 55, 65, 200));
				};
				auto price = [&](float py, int cost, bool can) {
					const std::string pr = Num(cost);
					const float pw = Measure(g_num, 21 * k, pr).x;
					const ImU32 pc = can ? IM_COL32(170, 210, 255, 255) : IM_COL32(190, 70, 56, 255);
					Txt(dl, g_num, 21 * k, { Rr - pw, py }, pc, pr);
					const ImVec2 coin{ Rr - pw - 13 * k, py + 13 * k };  // (an essence mote)
					dl->AddCircleFilled(coin, 9 * k, IM_COL32(90, 150, 255, can ? 50 : 20), 20);
					dl->AddTriangleFilled({ coin.x - 5 * k, coin.y - 1 * k }, { coin.x + 5 * k, coin.y - 1 * k }, { coin.x, coin.y - 12 * k }, Fade(IM_COL32(120, 180, 255, 255), can ? 0.85f : 0.4f));
					dl->AddCircleFilled(coin, 5.5f * k, Fade(IM_COL32(150, 200, 255, 255), can ? 1.0f : 0.5f), 16);
					dl->AddCircleFilled(coin, 3 * k, Fade(IM_COL32(230, 242, 255, 255), can ? 1.0f : 0.5f), 12);
				};
				// (Noah: "make different sections that show a drop down of what's in that section, then you can select what's in it after
				// expanding it") a section's header: a chevron, its name, one line of what's in it; open, its rows below it
				// (Noah: "make the tabs have a drop down animation when you expand the tab, so it's not instant") each section eases
				// open over a quarter second: its rows slide down from under the header and fade in, the ones below it pushed down
				// as it grows; shutting runs the same in reverse. The rows' height comes from the last frame they were drawn.
				static float openT[8] = { 1, 0, 0, 0, 0, 0, 0, 0 }, bodyH[8] = {};
				struct Body { int i = -1; float y0 = 0, top = 0, e = 1; int vtx = 0; } body;
				const auto ease = [](float t) { t = std::clamp(t, 0.0f, 1.0f); return 1.0f - (1.0f - t) * (1.0f - t) * (1.0f - t); };  // (out-cubic)
				const auto section = [&](int id, const std::string& title, const std::string& summary, bool hot) {
					const bool open = s.altarOpen == id;
					const int  i = std::clamp(id - 210, 0, 7);
					openT[i] = std::clamp(openT[i] + (open ? 1.0f : -1.0f) * std::min(dt, 0.05f) / 0.26f, 0.0f, 1.0f);
					const float e = ease(openT[i]);
					focusRow(id, y - 6 * k, y + 38 * k);
					const ImVec2 c{ L + 13 * k, y + 14 * k };
					const ImU32  cc = s.altarFocus == id ? kGold : hot ? tint : IM_COL32(170, 160, 140, 220);
					{  // the chevron turns from pointing right (shut) to pointing down (open) as the section opens
						const float th = e * 1.5707963f, cs = std::cos(th), sn = std::sin(th);
						const auto  rot = [&](float px, float py) { return ImVec2{ c.x + (px * cs - py * sn) * k, c.y + (px * sn + py * cs) * k }; };
						dl->AddTriangleFilled(rot(-4, -7), rot(-4, 7), rot(5, 0), cc);
					}
					Txt(dl, g_title, 20 * k, { L + 36 * k, y + 3 * k }, open ? kParch : IM_COL32(222, 210, 186, 245), title);
					if (!summary.empty()) Txt(dl, g_body, 15 * k, { Rr - Measure(g_body, 15 * k, summary).x, y + 7 * k }, hot ? Fade(tint, 0.95f) : IM_COL32(170, 156, 132, 220), summary);
					y += 42 * k;
					if (openT[i] <= 0.0f) {
						dl->AddLine({ L, y - 4 * k }, { Rr, y - 4 * k }, IM_COL32(120, 104, 80, 70), 1.0f * k);
						y += 4 * k;
						return false;
					}
					// the rows: drawn whole, but clipped to the part that has dropped down so far, and slid up under the header
					body.i = i, body.y0 = y, body.e = e, body.vtx = dl->VtxBuffer.Size;
					dl->PushClipRect({ a.x, y - 2 * k }, { b.x, e >= 0.999f ? y + 100000.0f : y + e * bodyH[i] + 2 * k }, true);  // (fully open: no cut, the rows may grow)
					y -= (1.0f - e) * bodyH[i] * 0.45f;
					body.top = y;
					return true;
				};
				const auto endSection = [&]() {
					if (body.i < 0) return;
					bodyH[body.i] = std::max(0.0f, y - body.top);
					if (body.e < 0.999f) {  // the rows fade in behind the drop
						const float f = std::clamp(body.e * 1.15f, 0.0f, 1.0f);
						for (int v = body.vtx; v < dl->VtxBuffer.Size; ++v) {
							ImU32& col = dl->VtxBuffer[v].col;
							const ImU32 al = (col >> IM_COL32_A_SHIFT) & 0xFF;
							col = (col & ~IM_COL32_A_MASK) | (static_cast<ImU32>(al * f) << IM_COL32_A_SHIFT);
						}
					}
					dl->PopClipRect();
					y = body.y0 + body.e * bodyH[body.i];
					if (body.e < 0.999f) {  // the shut section's rule, fading out as it opens
						dl->AddLine({ L, y - 4 * k }, { Rr, y - 4 * k }, IM_COL32(120, 104, 80, static_cast<int>(70 * (1.0f - body.e))), 1.0f * k);
						y += 4 * k * (1.0f - body.e);
					}
					body.i = -1;
				};
				// [0] (Noah: "the class chooser built into the Echo Altar") your class - chosen here the first time, changed here after
				{
					const int  cls = Classes::Get();
					focusRow(30, y - 6 * k, y + 58 * k);
					bullet({ L, y + 2 * k }, 30, true);
					const ImU32 cc = cls < 0 ? IM_COL32(255, 210, 120, 255) : kParch;
					Txt(dl, g_title, 21 * k, { L + 36 * k, y + 3 * k }, cc, cls < 0 ? std::string("CHOOSE YOUR CLASS") : "CLASS: " + Upper(std::string(Classes::Name(cls))));
					Txt(dl, g_body, 17 * k, { L + 36 * k, y + 32 * k }, IM_COL32(196, 182, 160, 235),
						cls < 0 ? std::string("Necromancer, Battle-mage, Alchemist or Doomcaller - free, your first path") : std::string("Change class - 10,000 Cursed Essence; your gear and spells stay with you"));
					if (cls >= 0) price(y + 2 * k, Classes::SwitchCost(), s.points >= Classes::SwitchCost());
					y += 64 * k;
					Divider(dl, cx, y, w * 0.30f, k, 0.6f);
					y += 14 * k;
				}
				// (Noah, the altar rework) your kit - each item, its tier stars, its next upgrade and price - then the Armory
				if (altarCls >= 0) {
					auto stars = [&](float sx, float sy, int a_tier, int a_asc, ImU32 col) {
						for (int q = 0; q < 3; ++q) {
							const ImVec2 pc{ sx + q * 15 * k, sy };
							dl->AddQuadFilled({ pc.x, pc.y - 6 * k }, { pc.x + 5 * k, pc.y }, { pc.x, pc.y + 6 * k }, { pc.x - 5 * k, pc.y }, q < a_tier ? col : IM_COL32(60, 52, 46, 220));
						}
						if (a_asc > 0) Txt(dl, g_body, 14 * k, { sx + 48 * k, sy - 9 * k }, kGold, "+" + std::to_string(a_asc));
					};
					auto rgb = [](std::uint32_t c, int a) { return IM_COL32((c >> 16) & 255, (c >> 8) & 255, c & 255, a); };
					int ready = 0, toClaim = 0, items = 0;
					for (const auto& l : s.kitLines) {
						if (l.tier < 0) continue;   // (the Claim all row)
						++items;
						if (!l.carried) ++toClaim;
						else ready += l.can ? 1 : 0;
					}
					std::string kitSum = fmt::format("{} items", items) + (toClaim ? fmt::format("  -  {} to claim", toClaim) : std::string()) + (ready ? fmt::format("  -  {} to upgrade", ready) : std::string());
					if (s.armorBonus > 0.001f) kitSum += fmt::format("  -  armor {:.0f}%", s.armorBonus * 100.0f);
					if (section(210, "YOUR KIT", kitSum, ready > 0 || toClaim > 0)) {
						for (const auto& l : s.kitLines) {
							focusRow(l.id, y - 6 * k, y + 52 * k);
							bullet({ L, y + 2 * k }, l.id, l.can);
							const ImU32 col = rgb(l.color, 255);
							const bool all = l.tier < 0;   // (the Claim all row)
							Txt(dl, g_title, 19 * k, { L + 36 * k, y + 3 * k }, all ? kGold : l.carried ? kParch : IM_COL32(236, 226, 206, 245), Upper(l.name));
							if (!all) stars(L + 36 * k + Measure(g_title, 19 * k, Upper(l.name)).x + 16 * k, y + 14 * k, l.tier, l.asc, col);
							Txt(dl, g_body, 15 * k, { L + 36 * k, y + 29 * k }, IM_COL32(196, 182, 160, 235), l.info);
							if (l.cost > 0) price(y + 2 * k, l.cost, l.can);
							// (Noah, 2026-11-21: "saying Claim on each") an unclaimed thing: CLAIM where its price would be, gold, breathing
							if (!l.carried) {
								const float pulse = 0.75f + 0.25f * std::sin(static_cast<float>(ImGui::GetTime()) * 3.0f);
								const std::string cl = all ? "CLAIM ALL" : "CLAIM";
								const ImVec2 csz = Measure(g_title, 18 * k, cl);
								const ImVec2 c0{ Rr - csz.x - 14 * k, y + 1 * k }, c1{ Rr + 2 * k, y + csz.y + 9 * k };
								dl->AddRectFilled(c0, c1, IM_COL32(60, 44, 16, static_cast<int>(150 * pulse)), 4 * k);
								dl->AddRect(c0, c1, Fade(kGold, 0.85f * pulse), 4 * k, 0, 1.4f * k);
								Txt(dl, g_title, 18 * k, { c0.x + 8 * k, c0.y + 4 * k }, Fade(kGold, 0.95f), cl);
							}
							y += 56 * k;
						}
						y += 6 * k;
						endSection();
					}
					if (!s.armoryLines.empty()) {
						int openN = 0, canN = 0;
						for (const auto& l : s.armoryLines) openN += l.cost > 0 ? 1 : 0, canN += l.can ? 1 : 0;
						const std::string armSum = fmt::format("{} to unlock", s.armoryLines.size()) + (openN ? fmt::format("  -  {} open now", openN) : std::string());
						if (section(211, "THE ARMORY", armSum, canN > 0)) {
							for (const auto& l : s.armoryLines) {
								const bool open = l.cost > 0;
								focusRow(l.id, y - 6 * k, y + 46 * k);
								bullet({ L, y + 2 * k }, l.id, l.can);
								Txt(dl, g_title, 18 * k, { L + 36 * k, y + 3 * k }, open ? kParch : kLockedCol, Upper(l.name));
								Txt(dl, g_body, 15 * k, { L + 36 * k, y + 27 * k }, open ? IM_COL32(196, 182, 160, 235) : kLockedCol, l.info);
								if (open) price(y + 2 * k, l.cost, l.can);
								y += 50 * k;
							}
							y += 6 * k;
							endSection();
						}
					}
					// (Noah: "the glider should have its own tab in the kit ... viewable after selecting a class, locked until [Whiterun's]
					// altar is freed - that way players can see the current level of the dragon glider")
					const int  bondNow = std::clamp(s.dragonBond, 0, 3);
					const bool bondCan = !s.bondLocked && bondNow < 3 && s.points >= Movement::kBondCost[std::min(bondNow, 2)];
					if (section(216, "DRAGON GLIDER", s.bondLocked ? std::string("locked - free Whiterun's Echo Altar") : fmt::format("bond {} of 3", bondNow), bondCan)) {
					static constexpr const char* kBond[4] = { "", "WIND-RIDER", "TALON STRIKE", "ALDUIN'S THRALL" };
					static constexpr const char* kWhat[4] = { "",
						"Jump mid-glide: two quick wing-beats and a great one to climb - its fire turns blue",
						"Shout Dragon's Updraft: a whirlwind lifts you, then glide - attack looking down to dive-bomb",
						"Turned black, eyes like embers - its fire burns hotter, and green" };
					static constexpr ImU32 kCol[4] = { IM_COL32(220, 214, 200, 255), IM_COL32(170, 225, 255, 255), IM_COL32(120, 190, 255, 255), IM_COL32(255, 92, 48, 255) };
					const int  have = std::clamp(s.dragonBond, 0, 3), next = have + 1;
					const bool maxed = have >= 3;
					const bool can = !maxed && !s.bondLocked && s.points >= Movement::kBondCost[std::min(have, 2)];
					focusRow(5, y - 6 * k, y + 66 * k);
					bullet({ L, y + 2 * k }, 5, can);
					const ImU32 tc = kCol[maxed ? 3 : next];
					static constexpr const char* kNum[4] = { "", "I", "II", "III" };
					Txt(dl, g_title, 19 * k, { L + 36 * k, y + 4 * k }, s.bondLocked ? kLockedCol : tc, (s.bondLocked ? std::string("LOCKED  -  ") : std::string()) + "DRAGON BOND " + std::string(kNum[maxed ? 3 : next]) + ": " + kBond[maxed ? 3 : next], 1.5f * k, s.bondLocked ? kLockedCol : tc);
					for (int q = 0; q < 3; ++q) {  // the bonds: three scales, lit by those made
						const ImVec2 pc{ L + 12 * k + q * 16 * k, y + 50 * k };
						dl->AddTriangleFilled({ pc.x - 6 * k, pc.y - 5 * k }, { pc.x + 6 * k, pc.y - 5 * k }, { pc.x, pc.y + 7 * k }, q < have ? kCol[q + 1] : IM_COL32(60, 52, 46, 220));
					}
					const std::string what = maxed ? std::string("Every bond made - it is yours to the end") : s.bondLocked ? fmt::format("Free Whiterun's Echo Altar to unlock the dragon glider  -  bond {} of 3 now", have) : std::string(kWhat[next]);
					TxtWrap(dl, g_body, 16 * k, { L + 60 * k, y + 32 * k }, IM_COL32(196, 182, 160, 235), what, Rr - L - 60 * k, 2);
					if (!maxed && !s.bondLocked) {
						price(y + 2 * k, Movement::kBondCost[have], s.points >= Movement::kBondCost[have]);
					}
					y += 72 * k;
						endSection();
					}
				}
				// [3] brews: a row of medallions, the chosen one described under it
				const auto perkMenu = Perks::Menu();
				int perksOwned = 0;
				for (int q = 0; q < static_cast<int>(gen::kPerks.size()) && q < static_cast<int>(s.perkStacks.size()); ++q) perksOwned += s.perkStacks[q] > 0 ? 1 : 0;  // (every brew you own takes a slot, another class's too)
				if (section(212, "PERKS", fmt::format("{} of {} held", perksOwned, s.perkSlots), false)) {
					const auto& menu = perkMenu;  // (Noah: each class its own perks) the shared draughts, then your class's
					const int  n = std::max(1, static_cast<int>(menu.size()));
					const int  owned = perksOwned;
					const int  sel = menu.empty() ? 0 : menu[std::clamp(s.perkSel, 0, n - 1)];
					const auto& p = gen::kPerks[sel];
					const int  have = s.perkStacks[sel];
					focusRow(3, y - 6 * k, y + 36 * k + std::min(44 * k, (Rr - L) / n - 4 * k) + 12 * k + 72 * k);
					bullet({ L, y + 2 * k }, 3, have > 0 || (s.points >= p.cost && owned < s.perkSlots));
					Txt(dl, g_title, 19 * k, { L + 36 * k, y + 3 * k }, kParch, "TAKE A PERK");
					const std::string rule = owned >= s.perkSlots ? (s.perkSlots < gen::kMaxPerks ? "all open slots full - more open with the nights" : "all slots full - refund one to take another") : "kept through death - refund for half";
					Txt(dl, g_body, 16 * k, { Rr - Measure(g_body, 16 * k, rule).x, y + 6 * k }, IM_COL32(170, 156, 132, 220), rule);
					y += 36 * k;
					const float d = std::min(44 * k, (Rr - L) / n - 4 * k), gap = ((Rr - L) - d * n) / std::max(1, n - 1);
					for (int j = 0; j < static_cast<int>(menu.size()); ++j) {
						const int    q = menu[j];
						const ImVec2 c{ L + d * 0.5f + j * (d + gap), y + d * 0.5f };
						const bool   on = q == sel, drunk = s.perkStacks[q] > 0;
						if (gen::kPerkClass[q] >= 0) {  // your class's own: a thin ring of its colour
							dl->AddCircle(c, d * 0.56f, Fade(tint, 0.8f), 32, 1.4f * k);
						}
						if (on) {
							dl->AddCircleFilled(c, d * 0.62f, IM_COL32(200, 80, 30, 90), 32);
							dl->AddCircle(c, d * 0.62f, kGold, 32, 2.0f * k);
						}
						if (auto* icon = g_perkIcons[q]) {
							const float r = d * 0.5f * (on ? 1.08f : 1.0f);
							dl->AddImage(ImTextureID(reinterpret_cast<std::uintptr_t>(icon)), { c.x - r, c.y - r }, { c.x + r, c.y + r }, { 0, 0 }, { 1, 1 }, IM_COL32(255, 255, 255, on ? 255 : 200));
							if (drunk) {  // taken: a gold tick on its rim
								const ImVec2 t{ c.x + r * 0.72f, c.y + r * 0.62f };
								dl->AddCircleFilled(t, 6.5f * k, IM_COL32(20, 14, 8, 230), 16);
								dl->AddCircle(t, 6.5f * k, kGold, 16, 1.2f * k);
								dl->AddLine({ t.x - 3 * k, t.y }, { t.x - 0.8f * k, t.y + 2.6f * k }, kGold, 1.6f * k);
								dl->AddLine({ t.x - 0.8f * k, t.y + 2.6f * k }, { t.x + 3.4f * k, t.y - 2.6f * k }, kGold, 1.6f * k);
							}
						}
					}
					y += d + 12 * k;
					Txt(dl, g_title, 19 * k, { L, y }, IM_COL32(250, 236, 205, 255), std::string(p.label) + (gen::kPerkClass[sel] >= 0 ? "   (" + std::string(Classes::Name(gen::kPerkClass[sel])) + ")" : "") + (have > 0 ? "   - taken" : ""));
					if (have > 0) Txt(dl, g_body, 16 * k, { Rr - Measure(g_body, 16 * k, "select to refund  +" + Num(p.cost / 2)).x, y + 4 * k }, kGold, "select to refund  +" + Num(p.cost / 2));
					if (have == 0) {
						price(y, p.cost, s.points >= p.cost);
					}
					TxtWrap(dl, g_body, 16 * k, { L, y + 28 * k }, IM_COL32(190, 178, 156, 230), std::string(gen::kPerkDesc[sel]), Rr - L, 2);
					y += 78 * k;
					endSection();
				}
				// [4]-[5] the freed city's Thu'um and the dragon: one section
				const bool voiceOpen = shout && section(213, "THU'UM", std::string("a Thu'um to learn"), shout);  // (the dragon glider has its own section now, under the kit)
				if (shout && voiceOpen) {
					const auto& sh = gen::kShouts[s.shrineShout];
					const ImU32 scol = IM_COL32((sh.color >> 16) & 0xFF, (sh.color >> 8) & 0xFF, sh.color & 0xFF, 255);
					focusRow(4, y - 6 * k, y + 58 * k);
					bullet({ L, y + 2 * k }, 4, true);
					Txt(dl, g_title, 21 * k, { L + 36 * k, y + 3 * k }, scol, "LEARN THE THU'UM: " + std::string(sh.label), 1.5f * k, scol);
					Txt(dl, g_body, 17 * k, { L + 36 * k, y + 32 * k }, IM_COL32(210, 196, 170, 235), std::string(sh.w1) + "  " + std::string(sh.w2) + "  " + std::string(sh.w3) + "  -  freely given");
					y += 64 * k;
				}
				if (voiceOpen) endSection();
				// [5b] the city's trials: four, one after another, then its Dragon Priest (Noah, 2026-11-23: the trials remade)
				int trialsDone = 0;
				for (int q = 0; q < 4; ++q) trialsDone += (s.trialDone >> q) & 1;
				if (s.trialsOn && section(214, "TRIALS OF " + Upper(s.trialCity), !s.trialLock.empty() ? std::string("LOCKED") : s.trialActive == 6 ? std::string("the Dragon Priest walks") : fmt::format("{} of 4 done", std::min(trialsDone, 4)), s.trialActive > 0)) {
					const float TL = L, TR = Rr, tcx = cx;
					const int doneCount = trialsDone;
					const bool party = Party::FriendCount() > 0;  // (in a party: every trial shared)
					const bool full = doneCount >= 4 || s.trialActive == 6;
					y -= 34 * k;  // (the section's header names the city)
					if (!s.trialLock.empty()) TxtC(dl, g_body, 16 * k, tcx, y + 34 * k, kLockedCol, "LOCKED  -  " + s.trialLock);
					else TxtC(dl, g_body, 16 * k, tcx, y + 34 * k, IM_COL32(196, 182, 160, 235), std::string(party ? "Three trials, shared with your party, one after another, at night" : "Three trials, one after another, at night") + "  -  " + std::to_string(std::min(doneCount, 4)) + " of 4 done");
					float ty = y + 66 * k;
					static constexpr const char* kRoman[4] = { "I", "II", "III", "IV" };
					for (int qi = 0; qi < 4; ++qi) {
						const int  q = qi;
						const bool done = (s.trialDone >> q) & 1, active = s.trialActive == q + 1, open = !done && !active && !full && q == s.trialNext;
						if (active) {
							dl->AddRectFilled({ a.x + 10 * k, ty - 6 * k }, { b.x - 10 * k, ty + 62 * k }, IM_COL32(120, 60, 20, static_cast<int>(70 + 40 * std::sin(now * 3.0f))), 3 * k);
						}
						focusRow(10 + q, ty - 6 * k, ty + 62 * k);
						const bool sel = s.altarFocus == 10 + q;
						TxtC(dl, g_title, 18 * k, TL + 13 * k, ty + 4 * k, sel || done ? kGold : IM_COL32(170, 156, 132, 220), kRoman[qi]);
						const ImU32 tc = done ? kGold : active ? IM_COL32(255, 196, 120, 255) : open ? kParch : IM_COL32(140, 130, 116, 220);
						Txt(dl, g_title, 20 * k, { TL + 38 * k, ty + 2 * k }, tc, s.trialTitle[q]);
						TxtWrap(dl, g_body, 16 * k, { TL + 38 * k, ty + 30 * k }, done || open || active ? IM_COL32(196, 182, 160, 235) : IM_COL32(130, 120, 108, 210), s.trialDesc[q], TR - TL - 40 * k, q == 1 && (open || active) ? 2 : 1);
						const char* state = done ? "DONE" : active ? "UNDER WAY" : "";
						if (*state) {
							Txt(dl, g_body, 15 * k, { TR - Measure(g_body, 15 * k, state).x, ty + 6 * k }, done ? kGold : IM_COL32(255, 176, 90, 255), state);
						}
						if (done) {  // a gold tick
							const ImVec2 t{ TR - Measure(g_body, 15 * k, "DONE").x - 14 * k, ty + 15 * k };
							dl->AddLine({ t.x - 4 * k, t.y }, { t.x - 1 * k, t.y + 4 * k }, kGold, 2.0f * k);
							dl->AddLine({ t.x - 1 * k, t.y + 4 * k }, { t.x + 5 * k, t.y - 4 * k }, kGold, 2.0f * k);
						}
						ty += (q == 1 && (open || active) ? 88 : 70) * k;
					}
					Divider(dl, tcx, ty + 2 * k, w * 0.30f, k, 0.6f);
					ty += 16 * k;
					const bool  bossUp = s.trialActive == 6;
					const ImU32 bc = bossUp ? IM_COL32(255, 92, 60, 255) : IM_COL32(170, 120, 104, 230);
					Txt(dl, g_title, 20 * k, { TL, ty }, bc, "THE DRAGON PRIEST: " + s.trialBoss, bossUp ? 1.5f * k : 0.0f, bc);
					TxtWrap(dl, g_body, 16 * k, { TL, ty + 30 * k }, IM_COL32(196, 182, 160, 235), s.trialBossLine, TR - TL, 2);
					y = ty + 88 * k;
					endSection();
				}
				// [5b] (Noah, 2026-11-24: "talking with npcs, having a list of things to say that changes as the mod's story progresses")
				// speak with the voice: four topics, each opening to what you can ask now - a dot by the ones not yet asked, the one being
				// answered lit with a speaker
				if (s.talkOn) {
					int newAll = 0;
					for (int g = 1; g <= 4; ++g) newAll += s.talkNew[g];
					if (section(217, s.whisperNamed ? "SPEAK WITH FELLDIR" : "SPEAK WITH THE VOICE", newAll ? fmt::format("{} new", newAll) : std::string("nothing new"), newAll > 0)) {
						static constexpr const char* kTopic[5] = { "", "THE STORY SO FAR", "THIS CITY", "YOUR PATH AND WONDER", "WHO THE VOICE IS" };
						constexpr int kTopics = static_cast<int>(gen::kTalkTopics.size()) - 1;   // (Dec 6: one short list - no topic row then)
						for (int g = 1; g <= std::min(kTopics, 4); ++g) {
							const int  grow = 500 + g;
							const bool any = s.talkAny[g], open = s.talkTopic == g && any;
							if (kTopics == 1) {
								if (!open) continue;
							} else {
							focusRow(grow, y - 6 * k, y + 34 * k);
							{  // a small chevron: right shut, down open
								const ImVec2 c{ L + 13 * k, y + 13 * k };
								const ImU32  cc = !any ? kLockedCol : s.altarFocus == grow ? kGold : IM_COL32(190, 180, 160, 230);
								if (open) dl->AddTriangleFilled({ c.x - 6 * k, c.y - 3 * k }, { c.x + 6 * k, c.y - 3 * k }, { c.x, c.y + 5 * k }, cc);
								else dl->AddTriangleFilled({ c.x - 3 * k, c.y - 6 * k }, { c.x - 3 * k, c.y + 6 * k }, { c.x + 5 * k, c.y }, cc);
							}
							const std::string tname = g == 4 && s.whisperNamed ? std::string("WHO FELLDIR IS") : std::string(kTopic[g]);
							Txt(dl, g_title, 18 * k, { L + 36 * k, y + 3 * k }, !any ? kLockedCol : open ? kParch : IM_COL32(222, 210, 186, 245), tname);
							const std::string sum = !any ? std::string("nothing to ask yet") : s.talkNew[g] ? fmt::format("{} new", s.talkNew[g]) : std::string("all asked");
							Txt(dl, g_body, 15 * k, { Rr - Measure(g_body, 15 * k, sum).x, y + 6 * k }, s.talkNew[g] ? Fade(tint, 0.95f) : IM_COL32(170, 156, 132, 220), sum);
							y += 40 * k;
							if (!open) continue;
							}
							for (int q = 0; q < static_cast<int>(s.talkRows.size()); ++q) {
								const auto& tr = s.talkRows[q];
								const int   row = 600 + q;
								const float X = L + 24 * k;
								const bool  saying = s.talkSaying == tr.prompt;
								const ImU32 wc = IM_COL32(170, 200, 245, 255);
								focusRow(row, y - 6 * k, y + 30 * k);
								bullet({ X, y - 1 * k }, row, true);
								const float tw = Rr - (X + 36 * k) - 40 * k;
								const bool two = TxtWrap(dl, g_body, 17 * k, { X + 36 * k, y + 1 * k }, saying ? wc : tr.heard ? IM_COL32(176, 164, 144, 225) : kParch, "\"" + tr.ask + "\"", tw, 2) > 1;
								if (saying) {  // a small speaker at the right, its waves pulsing, while Felldir answers
									const ImVec2 c{ Rr - 22 * k, y + 11 * k };
									dl->AddRectFilled({ c.x - 9 * k, c.y - 4 * k }, { c.x - 4 * k, c.y + 4 * k }, wc);
									dl->AddTriangleFilled({ c.x - 4 * k, c.y - 4 * k }, { c.x + 3 * k, c.y - 10 * k }, { c.x + 3 * k, c.y + 10 * k }, wc);
									dl->AddTriangleFilled({ c.x - 4 * k, c.y - 4 * k }, { c.x + 3 * k, c.y + 10 * k }, { c.x - 4 * k, c.y + 4 * k }, wc);
									const float pulse = 0.5f + 0.5f * std::sin(now * 6.0f);
									for (int w2 = 1; w2 <= 2; ++w2) {
										dl->PathArcTo({ c.x + 3 * k, c.y }, (4.0f + 5.0f * w2) * k, -0.7f, 0.7f, 10);
										dl->PathStroke(Fade(wc, w2 == 2 ? pulse : 1.0f), 0, 1.6f * k);
									}
								} else if (!tr.heard) {  // not yet asked: a small gold dot
									dl->AddCircleFilled({ Rr - 18 * k, y + 11 * k }, 4 * k, kGold, 12);
								}
								y += (two ? 52 : 32) * k;
							}
							y += 4 * k;
						}
						y += 6 * k;
						endSection();
					}
				}
				// [5c] (Noah) the hidden quest's whispers: never told outright - a line more for each step found
				// (Noah: "cards like the armory with the title of each whisper ... clicked it plays the whisper") a card a whisper: its
				// title and a short note, never the words; select one and Felldir says it again
				if (!s.whispers.empty() && section(215, "WHISPERS", fmt::format("{} heard", s.whispers.size()), false)) {
					// (Noah: "Whispers tab -> sub tabs with the wonders names -> whispers for that wonder when discovered") the voice, then
					// the four wonders (one with nothing heard yet greyed); the open one shows its cards
					for (int g = 0; g < 5; ++g) {
						int n = 0;
						for (const auto& w : s.whispers) n += w.group == g ? 1 : 0;
						const int  grow = 400 + g;
						const bool open = s.whisperGroup == g && n > 0;
						focusRow(grow, y - 6 * k, y + 34 * k);
						{  // a small chevron: right shut, down open
							const ImVec2 c{ L + 13 * k, y + 13 * k };
							const ImU32  cc = n == 0 ? kLockedCol : s.altarFocus == grow ? kGold : IM_COL32(190, 180, 160, 230);
							if (open) dl->AddTriangleFilled({ c.x - 6 * k, c.y - 3 * k }, { c.x + 6 * k, c.y - 3 * k }, { c.x, c.y + 5 * k }, cc);
							else dl->AddTriangleFilled({ c.x - 3 * k, c.y - 6 * k }, { c.x - 3 * k, c.y + 6 * k }, { c.x + 5 * k, c.y }, cc);
						}
						const std::string gname = Upper(Eggs::GroupName(g));
						Txt(dl, g_title, 18 * k, { L + 36 * k, y + 3 * k }, n == 0 ? kLockedCol : open ? kParch : IM_COL32(222, 210, 186, 245), gname);
						const std::string sum = n == 0 ? std::string("not yet heard") : fmt::format("{} heard", n);
						Txt(dl, g_body, 15 * k, { Rr - Measure(g_body, 15 * k, sum).x, y + 6 * k }, n == 0 ? kLockedCol : IM_COL32(170, 156, 132, 220), sum);
						y += 40 * k;
						if (!open) continue;
						for (int wi = 0; wi < static_cast<int>(s.whispers.size()); ++wi) {
							const auto& wsp = s.whispers[wi];
							if (wsp.group != g) continue;
							const int   row = 300 + wi;
							const float X = L + 24 * k;
							const bool  saying = s.whisperSpeaking == wsp.id;
							const ImU32 wc = IM_COL32(170, 200, 245, 255);
							focusRow(row, y - 6 * k, y + 46 * k);
							bullet({ X, y + 2 * k }, row, true);
							Txt(dl, g_title, 17 * k, { X + 36 * k, y + 3 * k }, saying ? wc : kParch, Upper(wsp.title));
							Txt(dl, g_body, 15 * k, { X + 36 * k, y + 26 * k }, IM_COL32(196, 182, 160, 235), saying ? std::string(s.whisperNamed ? "Felldir speaks..." : "The voice speaks...") : wsp.info);
							{  // a small speaker at the right: lit, with its waves pulsing, while this one is being said
								const ImVec2 c{ Rr - 22 * k, y + 20 * k };
								const ImU32  ic = saying ? wc : s.altarFocus == row ? kGold : IM_COL32(150, 140, 124, 220);
								dl->AddRectFilled({ c.x - 9 * k, c.y - 4 * k }, { c.x - 4 * k, c.y + 4 * k }, ic);
								dl->AddTriangleFilled({ c.x - 4 * k, c.y - 4 * k }, { c.x + 3 * k, c.y - 10 * k }, { c.x + 3 * k, c.y + 10 * k }, ic);
								dl->AddTriangleFilled({ c.x - 4 * k, c.y - 4 * k }, { c.x + 3 * k, c.y + 10 * k }, { c.x - 4 * k, c.y + 4 * k }, ic);
								const float pulse = saying ? 0.5f + 0.5f * std::sin(now * 6.0f) : 1.0f;
								for (int q = 1; q <= 2; ++q) {
									dl->PathArcTo({ c.x + 3 * k, c.y }, (4.0f + 5.0f * q) * k, -0.7f, 0.7f, 10);
									dl->PathStroke(Fade(ic, q == 2 ? pulse : 1.0f), 0, 1.6f * k);
								}
							}
							y += 50 * k;
						}
						y += 4 * k;
					}
					y += 6 * k;
					endSection();
				}
				// [6] leave
				{
					Divider(dl, cx, y, w * 0.30f, k, 0.6f);
					y += 14 * k;
					focusRow(20, y - 6 * k, y + 34 * k);
					bullet({ L, y + 2 * k }, 20, true);
					Txt(dl, g_title, 20 * k, { L + 36 * k, y + 4 * k }, IM_COL32(210, 196, 170, 255), "LEAVE THE ALTAR");
					y += 44 * k;
					// (Noah: "the Easter egg clues should be in the Whispers tab") no secret's line under Leave
				}
				measuredH = y + scroll - a.y;
				dl->PopClipRect();
				if (s.altarFocus == 20) scrollGoal = std::max(0.0f, contentH - h);  // (Leave in focus: all the way down, the lines under it in view)
				// keep the row in focus in view (next frame)
				// (focusY0/1: the focused row in the content's own space; on screen it stands at focusY - scroll)
				if (focusY1 - scrollGoal > b.y - 30 * k) scrollGoal = focusY1 - (b.y - 30 * k);
				if (focusY0 - scrollGoal < a.y + 20 * k) scrollGoal = focusY0 - (a.y + 20 * k);
				// (Noah: "the D-pad doesn't scroll all the way to the top or the bottom - it stops just short and cuts off words")
				// the first rows in focus show the panel from its very top (the title too); the last ones, to its very end
				if (focusY0 - a.y < 240 * k) scrollGoal = 0;
				if (contentH - (focusY1 - a.y) < 260 * k) scrollGoal = std::max(0.0f, contentH - h);
				if (contentH - h > 1.0f) {  // a thin bar: how far down you are
					const float track = h - 90 * k, frac = std::clamp(scroll / (contentH - h), 0.0f, 1.0f);
					const float bh = std::max(30 * k, track * h / contentH);
					dl->AddRectFilled({ b.x - 9 * k, a.y + 20 * k + (track - bh) * frac }, { b.x - 5 * k, a.y + 20 * k + (track - bh) * frac + bh }, Fade(kGold, 0.6f), 2 * k);
				}
				// (Noah: "remove the controls on the bottom - it should be self-explanatory") no key line: the D-pad or W S moves, A / X,
				// Enter or a left click selects
			}
		}

		// ---- main menu and party panel ----
		// The menu cursor: Skyrim's own, and when Skyrim stops moving it (a controller was used, so it thinks the pad
		// has the menu) the mouse's own movement carries it on, so the mouse is never stuck
		std::atomic<float> g_mouseDX{ 0 }, g_mouseDY{ 0 };
		ImVec2             g_cursor{ -1, -1 };
		std::atomic<float> g_lsX{ 0 }, g_lsY{ 0 };  // the left stick (the world map's cursor)
		std::atomic<bool>  g_partyOpen{ false };  // the Party window over the Esc journal
		std::atomic<int>   g_sysAccept{ 0 };      // Enter / E / A pressed in the Esc journal (the Party entry checks it on the next frame)

		// (Noah: the party under Settings, in Edge UI's own list) "PARTY" joins the pause menu's system list - Skyrim's own
		// list as Edge UI draws it, so it looks like every other entry. The list is found by its entries (the one holding
		// Settings), our entry is added at its end so Skyrim's own entries keep their places, and taking it opens the party
		// window. Logged once: the list's path and entries.
		struct SysList
		{
			RE::GFxValue list;
			std::string  path;  // (found once; looked up again from the movie each time - a held value dies with the page)
			bool         found{ false }, logged{ false };
			int          ours{ -1 }, frame{ 0 };
		} g_sys;
		bool FindSystemList(RE::GFxValue a_obj, int a_depth, RE::GFxValue& a_out, std::string& a_path, const std::string& a_here)
		{
			if (a_depth > 10 || !a_obj.IsObject()) return false;
			RE::GFxValue entries;
			if (a_obj.GetMember("entryList", &entries) && entries.IsArray()) {  // (Edge UI: a getter, which HasMember doesn't see)
				for (std::uint32_t i = 0; i < entries.GetArraySize(); ++i) {
					RE::GFxValue e, t;
					if (entries.GetElement(i, &e) && e.IsObject() && e.GetMember("text", &t) && t.IsString()) {
						std::string up = t.GetString();
						std::transform(up.begin(), up.end(), up.begin(), [](unsigned char c) { return static_cast<char>(std::toupper(c)); });
						if (up.find("SETTING") != std::string::npos) {
							a_out = a_obj, a_path = a_here;
							return true;
						}
					}
				}
			}
			bool found = false;
			a_obj.VisitMembers([&](const char* a_name, const RE::GFxValue& a_v) {
				if (!found && a_v.IsDisplayObject()) {
					found = FindSystemList(a_v, a_depth + 1, a_out, a_path, a_here + "." + (a_name ? a_name : "?"));
				}
			});
			return found;
		}
		bool PartyTab(ImDrawList* a_dl, float a_kk, int a_clicks, const char* a_name, float a_screenW = 0);
		// each frame while the Esc journal is up: our entry in place; taken (A / Enter / a click while it is selected) -> the party
		void PartyInSystemList(RE::GFxMovieView* a_mv, int a_clicks)
		{
			if (!a_mv) return;
			const int pressedNow = g_sysAccept.load();
			if (++g_sys.frame % 6 != 0 && pressedNow == 0 && a_clicks == 0) return;  // (a few times a second is plenty)
			// (Noah: the game crashed changing the field of view in the Mod Configuration menu, twice) while a mod's settings
			// page is up, the pause menu's list is left alone - the Bestiary's own hook was working the same movie
			{
				RE::GFxValue vis, alpha, fvis;
				const bool panelUp = a_mv->GetVariable(&vis, "_root.ConfigPanelFader.configPanel._visible") && vis.IsBool() && vis.GetBool() &&
				                     a_mv->GetVariable(&alpha, "_root.ConfigPanelFader._alpha") && alpha.IsNumber() && alpha.GetNumber() > 1.0 &&
				                     !(a_mv->GetVariable(&fvis, "_root.ConfigPanelFader._visible") && fvis.IsBool() && !fvis.GetBool());
				static int was = -1;
				if (was != static_cast<int>(panelUp)) {
					was = panelUp;
					logger::info("party: mod settings page {}", panelUp ? "up - the pause list left alone" : "closed");
				}
				if (panelUp) return;
			}
			if (!g_sys.found) {
				RE::GFxValue root;
				std::string  path;
				// (the system page's list where Skyrim keeps it, else searched for)
				for (const char* known : { "_root.QuestJournalFader.Menu_mc.SystemFader.Page_mc.CategoryList", "_root.QuestJournalFader.Menu_mc.SystemFader.Page_mc.CategoryList_mc" }) {
					RE::GFxValue l, e;
					if (path.empty() && a_mv->GetVariable(&l, known) && l.IsObject() && l.GetMember("entryList", &e) && e.IsArray() && e.GetArraySize() > 2) path = known, g_sys.list = l;
				}
				if (path.empty() && (!a_mv->GetVariable(&root, "_root") || !FindSystemList(root, 0, g_sys.list, path, "_root"))) {
					static int told = 0;
					if (told++ < 2) logger::info("party: the pause menu's system list was not found - the PARTY tab is drawn instead");
					return;
				}
				g_sys.found = true;
				g_sys.path = path;
				g_sysPath = path;
				logger::info("party: the system list is {}", path);
			}
			g_sys.list = RE::GFxValue();
			if (g_sys.path.empty() || !a_mv->GetVariable(&g_sys.list, g_sys.path.c_str()) || !g_sys.list.IsObject()) {
				g_sys.found = false;
				return;
			}
			RE::GFxValue entries;
			if (!g_sys.list.GetMember("entryList", &entries) || !entries.IsArray()) {
				g_sys.found = false;
				return;
			}
			const std::uint32_t n = entries.GetArraySize();
			int                 ours = -1;
			std::string         settingsText;
			for (std::uint32_t i = 0; i < n; ++i) {
				RE::GFxValue e, t, mark;
				if (!entries.GetElement(i, &e) || !e.IsObject()) continue;
				if (e.GetMember("curseParty", &mark) && mark.IsBool()) ours = static_cast<int>(i);
				if (e.GetMember("text", &t) && t.IsString()) {
					std::string up = t.GetString();
					std::transform(up.begin(), up.end(), up.begin(), [](unsigned char c) { return static_cast<char>(std::toupper(c)); });
					if (up.find("SETTING") != std::string::npos && up.find("MOD") == std::string::npos) settingsText = t.GetString(), g_sysSettings = static_cast<int>(i);
					if (!g_sys.logged) logger::info("party: system entry {} '{}'", i, t.GetString());
				}
			}
			g_sys.logged = true;
			if (ours < 0) {  // (the page rebuilds its list each time it opens: ours goes back on)
				RE::GFxValue e;
				a_mv->CreateObject(&e);
				const bool caps = !settingsText.empty() && settingsText.find_first_of("abcdefghijklmnopqrstuvwxyz") == std::string::npos;
				e.SetMember("text", RE::GFxValue(caps ? "PARTY" : "Party"));
				e.SetMember("curseParty", RE::GFxValue(true));
				entries.PushBack(e);
				ours = static_cast<int>(n);
				if (g_sys.list.HasMember("InvalidateData")) g_sys.list.Invoke("InvalidateData");
				else if (g_sys.list.HasMember("UpdateList")) g_sys.list.Invoke("UpdateList");
			}
			g_sys.ours = ours;
			const int pressed = g_sysAccept.exchange(0) + a_clicks;
			RE::GFxValue sel;
			if (pressed > 0 && g_sys.list.GetMember("selectedIndex", &sel) && sel.IsNumber() && static_cast<int>(sel.GetNumber()) == ours) {
				g_partyOpen = !g_partyOpen;
			}
		}
		std::atomic<int>   g_partyFocus{ 0 }, g_partyPress{ 0 };  // (Noah: the party window by D-pad / arrows) the button in focus, and A / Enter pressed
		ImVec2             g_skCursor{ -1, -1 };  // exactly where Skyrim's own menu cursor is (its menus take the clicks there)
		void UpdateCursor(ImVec2 a_size)
		{
			auto* mc = RE::MenuCursor::GetSingleton();
			const float dx = g_mouseDX.exchange(0), dy = g_mouseDY.exchange(0);
			if (!mc) {
				g_cursor = { -1, -1 };
				return;
			}
			const auto& r = mc->GetRuntimeData();
			const float sx = r.screenWidthX > 1 ? a_size.x / r.screenWidthX : 1.0f, sy = r.screenWidthY > 1 ? a_size.y / r.screenWidthY : 1.0f;
			const ImVec2 sk{ r.cursorPosX * sx, r.cursorPosY * sy };
			static ImVec2 lastSk{ -1, -1 };
			// (Noah, Nov 28: Skyrim's "Activate now?" box over the main menu - "my mouse cant select the options") while Skyrim's
			// own cursor is up, it is the cursor: ours is drawn exactly there, where its boxes take the clicks
			auto* ui = RE::UI::GetSingleton();
			if (ui && ui->IsMenuOpen(RE::CursorMenu::MENU_NAME)) {
				g_cursor = sk, lastSk = sk, g_skCursor = sk;
				return;
			}
			if (std::abs(sk.x - lastSk.x) + std::abs(sk.y - lastSk.y) > 0.5f || g_cursor.x < 0) {
				g_cursor = sk;  // Skyrim moved it: follow
			} else if (dx != 0 || dy != 0) {
				g_cursor.x = std::clamp(g_cursor.x + dx * a_size.y / 1080.0f, 0.0f, a_size.x);
				g_cursor.y = std::clamp(g_cursor.y + dy * a_size.y / 1080.0f, 0.0f, a_size.y);
			}
			lastSk = sk;
			g_skCursor = sk;
		}
		ImVec2 Cursor(ImVec2) { return g_cursor; }

		// Our cursor, in the quest ping's style (the burning diamond over quest targets): a tall diamond tipped up and
		// to the left so its point is the hotspot, a dark heart, an amber rim, a soft glow round it and a hot core near
		// the tip that breathes - on the main menu and in every Skyrim menu with a cursor.
		// (Noah: "make the map Echo Altar icons gold when freed") on the world map a freed city's Echo Altar icon is drawn over
		// in gold, a soft gold glow round it. Its place on screen: the map's own camera (under MapMenu's camera root),
		// the icon at the height Flat Map Markers lifts every map icon to on the flat paper map (180000; the true height
		// without that plugin)
		// (Noah, Dec 3 pick: "Map B, with the cities" - and "keep the 3D map as it looks now ... I like the paper map high quality
		// look") Skyrim's paper map stays exactly as it is; over it, in our look: where you are and when the next night falls at the
		// top, a carved compass rose, every found city's Echo Altar marked (freed in gold - his earlier ask - cursed in red), your
		// quest's mark in ember, a legend along the bottom, and at the left the ten cities, each freed or cursed with its trials
		// done: a freed one picked there is travelled to as Skyrim's fast travel would (his pick: not at night, in a fight or with
		// enemies near - Shops.cpp)
		std::atomic<int> g_mapTravel{ -1 };
		void DrawMapChrome(ImDrawList* a_dl, const Hud::State& a_s, ImVec2 a_size, float k, float a_now, ImVec2 a_cur, bool a_click)
		{
			auto* ui = RE::UI::GetSingleton();
			// (Noah, 2026-11-21: "the tablet icon on the map overlaps some UI") never drawn over a box or menu opened on top of the map
			// (the "You have not discovered this location yet" question, the journal, the console)
			if (ui && (ui->IsMenuOpen(RE::MessageBoxMenu::MENU_NAME) || ui->IsMenuOpen(RE::JournalMenu::MENU_NAME) || ui->IsMenuOpen(RE::Console::MENU_NAME) || ui->IsMenuOpen(RE::TweenMenu::MENU_NAME))) return;
			auto  menu = ui ? ui->GetMenu<RE::MapMenu>() : RE::GPtr<RE::MapMenu>{};
			auto* d2 = menu ? menu->GetRuntimeData2() : nullptr;
			if (!d2 || !d2->worldSpace) return;
			RE::NiCamera* cam = nullptr;
			if (auto* root = d2->camera.cameraRoot.get()) {
				for (auto& ch : root->GetChildren()) {
					if (auto* c = ch ? netimmerse_cast<RE::NiCamera*>(ch.get()) : nullptr) { cam = c; break; }
				}
			}
			if (!cam) cam = RE::Main::WorldRootCamera();
			if (!cam) return;
			// (the icon at the height Flat Map Markers lifts every map icon to on the flat paper map (180000; the true height without it)
			static const bool flat = ::GetModuleHandleW(L"FlatMapMarkersSSE.dll") != nullptr;
			auto proj = [&](const std::array<float, 3>& p, ImVec2& out) {
				float x = 0, y = 0, z = 0;
				if (!cam->WorldPtToScreenPt3(RE::NiPoint3{ p[0], p[1], flat ? 180000.0f : p[2] }, x, y, z, 1e-5f) || z < 0) return false;
				if (x < -0.05f || x > 1.05f || y < -0.05f || y > 1.05f) return false;
				out = { x * a_size.x, (1.0f - y) * a_size.y };
				return true;
			};
			const float pulse = 0.85f + 0.15f * std::sin(a_now * 2.4f);
			// (Noah, Dec 16: the map's Echo Altars in the altar's own colours - freed a deep blue, cursed a dark green)
			constexpr ImU32 kFreedC = IM_COL32(80, 140, 255, 255), kCursedC = IM_COL32(60, 180, 90, 255), kEmber = IM_COL32(232, 112, 63, 255);
			constexpr ImU32 kInkC = IM_COL32(245, 226, 184, 255), kMutedC = IM_COL32(201, 180, 138, 255);
			const float panelW = std::min(a_size.x * 0.15f, a_size.y * 0.25f);   // (the dark beside the paper map's frame)
			// ---- the cities' Echo Altars on the map (freed: gold, a soft glow; cursed: a red ring)
			for (const auto& c : a_s.mapCities) {
				ImVec2 at;
				if (!c.placed || !proj(c.at, at) || at.x < panelW) continue;
				const float  r = 17.0f * k;
				const ImU32  col = c.freed ? kFreedC : kCursedC;
				for (int i = 4; i >= 1; --i) a_dl->AddCircleFilled(at, r * (1.0f + 0.32f * i), Fade(col, (c.freed ? 0.09f : 0.06f) * pulse), 32);
				// (Noah, Dec 6: "one fast-travel icon, red while cursed and gold when freed, not a second icon over it") ours drawn
				// wholly over Skyrim's own Echo Altar icon (which stays under it to be clicked for fast travel): an opaque disc a little
				// wider than Skyrim's icon, so only one icon is ever seen
				a_dl->AddCircleFilled(at, r * 1.08f, IM_COL32(34, 22, 8, 255), 40);
				a_dl->AddCircle(at, r * 1.12f, Fade(col, 0.9f * pulse), 32, 1.8f * k);
				if (g_mapIcons) {
					constexpr int kShrine = 34;  // (RE::MARKER_TYPE::kShrine: the Echo Altars' icon)
					const ImVec2 uv0{ (kShrine % 8) / 8.0f, (kShrine / 8) / 8.0f }, uv1{ uv0.x + 0.125f, uv0.y + 0.125f };
					const float  ir = r * 0.82f;
					a_dl->AddImage(ImTextureID(reinterpret_cast<std::uintptr_t>(g_mapIcons)), { at.x - ir, at.y - ir }, { at.x + ir, at.y + ir }, uv0, uv1, c.freed ? kFreedC : IM_COL32(110, 215, 130, 255));
				}
			}
			// ---- your quest's mark: an ember diamond
			if (a_s.objWorldOn) {
				ImVec2 at;
				if (proj(a_s.objWorld, at) && at.x > panelW) {
					const float r = 9.0f * k * (0.9f + 0.1f * pulse);
					TQuestMark(a_dl, at, r * 1.3f, 1.0f);   // (Dec 6: Skyrim's own quest mark)
				}
			}
			// (Noah, Dec 3, 20:09: "my UI is overlapping the map UI. And remove the compass because the map already has a compass built
			// into it") no compass rose, and nothing over the map or its bar of buttons: where you are, when the next night falls and
			// the legend sit in the panel at the left with the cities, in the dark beside the map's frame
			// ---- the ten cities, at the left
			{
				const ImVec2 a{ 0, 0 }, b{ panelW, a_size.y };
				a_dl->AddRectFilledMultiColor(a, b, IM_COL32(8, 6, 4, 235), IM_COL32(8, 6, 4, 180), IM_COL32(8, 6, 4, 180), IM_COL32(8, 6, 4, 235));
				a_dl->AddLine({ b.x, 0 }, { b.x, a_size.y }, Fade(kEmber, 0.35f), 1.0f * k);   // (the Ember Tally's edge)
				float y = a_size.y * 0.05f;
				const float x = panelW * 0.09f, rw = panelW * 0.86f;
				{   // where you are, and when the next night falls
					std::string place = a_s.mapPlace, hold = a_s.mapHold == a_s.mapPlace ? std::string() : a_s.mapHold;
					std::transform(place.begin(), place.end(), place.begin(), [](unsigned char ch) { return static_cast<char>(std::toupper(ch)); });
					std::transform(hold.begin(), hold.end(), hold.begin(), [](unsigned char ch) { return static_cast<char>(std::toupper(ch)); });
					if (!place.empty()) TText(a_dl, HF(), 20 * k, { x, y }, kInkC, place, 0.25f), y += 26 * k;   // (Dec 6, the UI pass: the Ember Tally's spaced capitals)
					if (!hold.empty()) TText(a_dl, HF(), 13 * k, { x, y }, kMutedC, hold, 0.3f), y += 22 * k;
					if (!a_s.mapNight.empty()) TText(a_dl, HF(), 13 * k, { x, y }, IM_COL32(232, 162, 74, 255), a_s.mapNight, 0.2f), y += 22 * k;
					y += 14 * k;
					a_dl->AddLine({ x, y }, { x + rw, y }, Fade(kMutedC, 0.25f), 1.0f * k);
					y += 18 * k;
				}
				TText(a_dl, HF(), 14 * k, { x, y }, kMutedC, "THE CITIES", 0.4f);
				a_dl->AddRectFilled({ x, y + 21 * k }, { x + TMeasure(HF(), 14 * k, "THE CITIES", 0.4f).x, y + 22.6f * k }, kEmber);   // (the tabs' ember underline)
				y += 32 * k;
				for (int i = 0; i < static_cast<int>(a_s.mapCities.size()); ++i) {
					const auto& c = a_s.mapCities[i];
					const ImVec2 ra{ x - 10 * k, y - 6 * k }, rb{ x - 10 * k + rw, y + 44 * k };
					const bool   hover = a_cur.x >= ra.x && a_cur.x <= rb.x && a_cur.y >= ra.y && a_cur.y <= rb.y;
					const bool   can = c.freed && c.found;
					if (hover) {
						a_dl->AddRectFilled(ra, rb, can ? IM_COL32(232, 112, 63, 36) : IM_COL32(255, 255, 255, 10));
						a_dl->AddRectFilled(ra, { ra.x + 3 * k, rb.y }, can ? kEmber : Fade(kMutedC, 0.4f));
					}
					Txt(a_dl, g_title, 19 * k, { x, y }, c.found ? kInkC : Fade(kInkC, 0.45f), c.name);
					std::string st;
					ImU32       sc = kCursedC;
					if (!c.found) st = "Not yet found", sc = Fade(kMutedC, 0.6f);
					else if (c.freed) st = hover ? "Freed  \xC2\xB7  travel there" : "Freed", sc = kFreedC;
					else if (c.steps >= 3) st = "Cursed  \xC2\xB7  its Priest waits";
					else if (c.steps > 0) st = fmt::format("Cursed  \xC2\xB7  {} of 3 trials", c.steps);
					else st = "Cursed";
					Txt(a_dl, g_body, 13 * k, { x, y + 23 * k }, sc, st);
					if (hover && can && a_click) {
						g_mapTravel = i;
						logger::info("map: {} picked in the cities panel", c.name);
					}
					y += 52 * k;
				}
				if (g_body) a_dl->AddText(g_body, 13 * k, { x, y + 6 * k }, kMutedC, "Select a freed city to travel to its Echo Altar.", nullptr, rw);
				// the legend, at the panel's foot
				{
					struct L { ImU32 c; const char* t; int shape; };
					const L items[] = { { kFreedC, "Echo Altar, freed", 0 }, { kCursedC, "Echo Altar, cursed", 0 }, { IM_COL32(232, 162, 74, 255), "Tablet of Mysteries", 1 }, { kEmber, "Your quest", 0 } };
					float ly = a_size.y * 0.95f - 4 * 22 * k;
					for (const auto& it : items) {
						const ImVec2 c{ x + 7 * k, ly + 8 * k };
						if (it.shape) a_dl->AddCircleFilled(c, 5 * k, it.c, 16);
						else a_dl->AddQuadFilled({ c.x, c.y - 6 * k }, { c.x + 6 * k, c.y }, { c.x, c.y + 6 * k }, { c.x - 6 * k, c.y }, it.c);
						Txt(a_dl, g_body, 13 * k, { x + 20 * k, ly }, IM_COL32(220, 207, 185, 255), it.t);
						ly += 22 * k;
					}
				}
			}
		}
		// (Noah, Dec 3 pick: "Skills: A, the stars kept" - and Skyrim's own perk stars and lines, his answer) Skyrim's skills sky
		// and constellations stay exactly as they are; its own words over them (the ring of skill names, the perk card, the bottom
		// bar) are hidden and ours drawn in their place: the skill and your level with the perks to spend at the top, each skill a
		// carved tablet along the bottom (the chosen one in the middle, its level and a thin ember bar), the perk you point at in a
		// card at the right. The card's words are Skyrim's own (read from its card before it is hidden); a level-up's choice keeps
		// Skyrim's bottom bar. The first time it opens, the menu's tree is written to SKSE/CurseOfAlduin-statstree.txt
		std::string GfxText(RE::GFxMovieView* a_mv, const std::string& a_path)
		{
			RE::GFxValue v;
			if (!a_mv || !a_mv->GetVariable(&v, (a_path + ".text").c_str()) || !v.IsString()) return {};
			std::string t = v.GetString();
			std::string out;
			bool tag = false;
			for (char ch : t) {   // (any markup out, line breaks to spaces)
				if (ch == '<') tag = true;
				else if (ch == '>') tag = false;
				else if (!tag) out += (ch == '\r' || ch == '\n') ? ' ' : ch;
			}
			while (!out.empty() && out.back() == ' ') out.pop_back();
			return out;
		}
		void DrawSkillsChrome(ImDrawList* a_dl, ImVec2 a_size, float k, float a_now)
		{
			auto* ui = RE::UI::GetSingleton();
			auto  menu = ui ? ui->GetMenu<RE::StatsMenu>() : RE::GPtr<RE::StatsMenu>{};
			auto* mv = menu ? menu->uiMovie.get() : nullptr;
			auto* pl = RE::PlayerCharacter::GetSingleton();
			if (!menu || !mv || !pl) return;
			if (ui->IsMenuOpen(RE::MessageBoxMenu::MENU_NAME) || ui->IsMenuOpen(RE::Console::MENU_NAME)) return;
			static const char* const kBase[] = { "_root.StatsMenuBaseInstance.", "_root." };
			auto findClip = [&](const char* a_name) -> std::string {
				for (auto* b : kBase) {
					RE::GFxValue v;
					const std::string path = std::string(b) + a_name;
					if (mv->GetVariable(&v, path.c_str()) && v.IsDisplayObject()) return path;
				}
				return {};
			};
			static bool dumped = false;
			if (!dumped) {   // (once: the menu's clips, so what is hidden can be checked against Skyrim's own)
				dumped = true;
				RE::GFxValue root;
				if (mv->GetVariable(&root, "_root")) {
					auto dir = SKSE::log::log_directory();
					std::ofstream out(dir ? *dir / "CurseOfAlduin-statstree.txt" : std::filesystem::path("CurseOfAlduin-statstree.txt"), std::ios::trunc);
					int lines = 0;
					std::function<void(const RE::GFxValue&, const std::string&, int)> walk = [&](const RE::GFxValue& v, const std::string& path, int d) {
						if (lines > 4000 || d > 5) return;
						v.VisitMembers([&](const char* name, const RE::GFxValue& c) {
							if (!name || lines > 4000) return;
							if (c.IsDisplayObject()) out << std::string(d * 2, ' ') << path << "." << name << "\n", ++lines, walk(c, path + "." + name, d + 1);
						});
					};
					walk(root, "_root", 0);
					logger::info("skills: the menu's tree written ({} clips)", lines);
				}
			}
			const bool levelUp = [&] { auto* sk = pl->GetInfoRuntimeData().skills; return sk && sk->data && sk->data->levelThreshold > 0 && sk->data->xp >= sk->data->levelThreshold; }();
			// Skyrim's own words hidden (the card's words read first)
			const std::string card = findClip("DescriptionCardInstance");
			std::string cName, cDesc, cReq;
			if (!card.empty()) {
				cName = GfxText(mv, card + ".CardNameTextInstance");
				cDesc = GfxText(mv, card + ".CardDescriptionTextInstance");
				cReq = GfxText(mv, card + ".SkillRequirementText");
			}
			for (const char* n : { "AnimatingSkillTextInstance", "DescriptionCardInstance" }) {
				if (auto path = findClip(n); !path.empty()) mv->SetVariable((path + "._visible").c_str(), RE::GFxValue(false));
			}
			if (auto path = findClip("BottomBarInstance"); !path.empty()) mv->SetVariable((path + "._visible").c_str(), RE::GFxValue(levelUp));
			auto& rd = menu->GetRuntimeData();
			const bool zoomed = rd.menuState.get() == RE::StatsMenu::MenuState::kZoomed;
			constexpr ImU32 kInkC = IM_COL32(245, 226, 184, 255), kMutedC = IM_COL32(201, 180, 138, 255), kEmber = IM_COL32(232, 112, 63, 255), kBar = IM_COL32(232, 162, 74, 255);
			auto* sk = pl->GetInfoRuntimeData().skills;
			auto  skillOf = [&](RE::ActorValue av, float& a_level, float& a_frac) {
				a_level = pl->AsActorValueOwner()->GetBaseActorValue(av), a_frac = 0;
				const int i = static_cast<int>(av) - static_cast<int>(RE::ActorValue::kOneHanded);
				if (sk && sk->data && i >= 0 && i < 18 && sk->data->skills[i].levelThreshold > 0) a_frac = std::clamp(sk->data->skills[i].xp / sk->data->skills[i].levelThreshold, 0.0f, 1.0f);
			};
			auto avName = [](RE::ActorValue av) -> std::string {   // (its name as the game shows it: One-Handed, Light Armor)
				if (auto* inf = RE::ActorValueList::GetActorValueInfo(av); inf && inf->GetFullName() && *inf->GetFullName()) return inf->GetFullName();
				const char* n = RE::ActorValueList::GetActorValueName(av);
				return n ? n : "";
			};
			auto upper = [](std::string t) { std::transform(t.begin(), t.end(), t.begin(), [](unsigned char ch) { return static_cast<char>(std::toupper(ch)); }); return t; };
			const int n = static_cast<int>(rd.skillTrees.size());
			const int sel = n > 0 ? static_cast<int>(rd.selectedTree % static_cast<std::uint32_t>(n)) : -1;
			// ---- the top: the skill, your level and the perks to spend, the level's bar
			{
				const std::string nm = sel >= 0 ? avName(rd.skillTrees[sel]) : std::string{};
				const std::string head = upper(nm.empty() ? "Skills" : nm);
				const int perks = pl->GetGameStatsData().perkCount;
				const std::string sub = fmt::format("LEVEL {}  \xC2\xB7  {} PERK{} TO SPEND", pl->GetLevel(), perks, perks == 1 ? "" : "S");
				const float cx = a_size.x * 0.5f, y0 = a_size.y * 0.06f;
				const auto  t1 = Measure(g_title, 38 * k, head), t2 = Measure(g_title, 16 * k, sub);
				TxtGoldC(a_dl, g_title, 38 * k, cx, y0, head);
				TxtC(a_dl, g_title, 16 * k, cx, y0 + 48 * k, kMutedC, sub);
				float lf = 0;
				if (sk && sk->data && sk->data->levelThreshold > 0) lf = std::clamp(sk->data->xp / sk->data->levelThreshold, 0.0f, 1.0f);
				const float bw = 300 * k, by = y0 + 76 * k;
				a_dl->AddRectFilled({ cx - bw / 2, by }, { cx + bw / 2, by + 2 * k }, IM_COL32(220, 207, 185, 38));
				a_dl->AddRectFilled({ cx - bw / 2, by }, { cx - bw / 2 + bw * lf, by + 2 * k }, kBar);
				(void)t1, (void)t2;
			}
			// ---- the skills along the bottom: seven carved tablets, the chosen one in the middle
			if (n > 0 && !levelUp) {
				const int   show = std::min(7, n);
				const float gap = 14 * k, w = std::min(190 * k, (a_size.x * 0.88f - gap * (show - 1)) / show), h = 92 * k;
				const float x0 = a_size.x * 0.5f - (w * show + gap * (show - 1)) / 2, y = a_size.y * 0.93f - h;
				for (int j = 0; j < show; ++j) {
					const int  t = ((sel - show / 2 + j) % n + n) % n;
					const bool on = t == sel;
					const ImVec2 a{ x0 + j * (w + gap), y }, b{ a.x + w, y + h };
					const float  c = 10 * k;   // (the tablet's cut corners)
					const ImVec2 poly[6] = { { a.x + c, a.y }, { b.x - c, a.y }, { b.x, a.y + c }, { b.x, b.y }, { a.x, b.y }, { a.x, a.y + c } };
					a_dl->AddConvexPolyFilled(poly, 6, IM_COL32(14, 10, 7, on ? 225 : 175));
					a_dl->AddPolyline(poly, 6, on ? kBar : IM_COL32(220, 207, 185, 36), ImDrawFlags_Closed, (on ? 1.6f : 1.0f) * k);
					if (on) for (int g = 3; g >= 1; --g) a_dl->AddRect({ a.x - g * 3 * k, a.y - g * 3 * k }, { b.x + g * 3 * k, b.y + g * 3 * k }, Fade(kEmber, 0.08f * (0.8f + 0.2f * std::sin(a_now * 2.0f))), 6 * k, 0, 2 * k);
					float lv = 0, fr = 0;
					skillOf(rd.skillTrees[t], lv, fr);
					const std::string nm = avName(rd.skillTrees[t]);
					TxtC(a_dl, g_title, 30 * k, (a.x + b.x) / 2, a.y + 10 * k, on ? kInkC : Fade(kInkC, 0.75f), std::to_string(static_cast<int>(lv)));
					TxtC(a_dl, g_body, 14 * k, (a.x + b.x) / 2, a.y + 48 * k, on ? kInkC : kMutedC, upper(nm));
					const float bw = w * 0.8f, bx = (a.x + b.x) / 2 - bw / 2, bby = a.y + 72 * k;
					a_dl->AddRectFilled({ bx, bby }, { bx + bw, bby + 2 * k }, IM_COL32(220, 207, 185, 38));
					a_dl->AddRectFilled({ bx, bby }, { bx + bw * fr, bby + 2 * k }, kBar);
				}
			}
			// ---- the card at the right: the perk you point at (in a skill), or the skill itself
			if (!cName.empty() && (zoomed || !cDesc.empty())) {
				const float w = a_size.x * 0.2f, x = a_size.x * 0.95f - w, y = a_size.y * 0.3f;
				const float wrap = w - 36 * k;
				const ImVec2 ds = g_body ? g_body->CalcTextSizeA(17 * k, FLT_MAX, wrap, cDesc.c_str()) : ImVec2{ wrap, 60 * k };
				const float h = 30 * k + (cReq.empty() ? 0 : 24 * k) + 34 * k + ds.y + 24 * k;
				a_dl->AddRectFilled({ x, y }, { x + w, y + h }, IM_COL32(12, 8, 6, 210));
				a_dl->AddRectFilled({ x, y }, { x + w, y + 2 * k }, kEmber);
				float cy = y + 16 * k;
				if (!cReq.empty()) Txt(a_dl, g_body, 13 * k, { x + 18 * k, cy }, kMutedC, upper(cReq)), cy += 24 * k;
				Txt(a_dl, g_title, 24 * k, { x + 18 * k, cy }, kInkC, cName), cy += 34 * k;
				if (g_body && !cDesc.empty()) a_dl->AddText(g_body, 17 * k, { x + 18 * k, cy }, IM_COL32(220, 207, 185, 255), cDesc.c_str(), nullptr, wrap);
			}
		}
		void DrawPingCursor(ImDrawList* a_dl, ImVec2 a_tip, float k, float a_now, bool a_always = false)
		{
			if (g_padLast && !a_always) return;  // (Noah: "hide the mouse cursor when I'm using a controller") it shows again with the mouse or keyboard
			// (Noah, Dec 4: "the cursor used in the dear diary mod should be the cursor for every part of the game including the main
			// menu") Dear Diary's own cursor, drawn as its cursor menu draws it: the bronze arrow, its point at the mouse, and the red gem
			// over it fading up and down - 169 frames at 60 a second: up over 64, down over 63, then faint for 41 - at the size it has
			// on a 640x480 stage shown whole (its picture x0.4578, then x0.619 wide and x0.634 tall: 37 x 42.5 at 1080 lines)
			if (g_ddCursorTex) {
				const float w = 58.0f * 0.4578f * 0.6190f * 2.25f * k, h = 65.0f * 0.4578f * 0.6342f * 2.25f * k;
				const int   f = static_cast<int>(a_now * 60.0f) % 169;
				const float gem = f <= 64 ? f / 64.0f : (f < 128 ? (128 - f) / 64.0f : 1.0f / 64.0f);
				const auto  tex = ImTextureID(reinterpret_cast<std::uintptr_t>(g_ddCursorTex));
				const ImVec2 b{ a_tip.x + w, a_tip.y + h };
				a_dl->AddImage(tex, a_tip, b, { 0.0f, 0.0f }, { 0.5f, 1.0f });
				a_dl->AddImage(tex, a_tip, b, { 0.5f, 0.0f }, { 1.0f, 1.0f }, IM_COL32(255, 255, 255, static_cast<int>(255.0f * gem)));
				return;
			}
			// (Noah, Nov 27 workshop - the cursor: his pick, the Rune Arrow) a Nordic arrowhead in dark iron with a gold edge and one rune
			// cut in it, glowing - in every menu (Skyrim's own cursor stays hidden: this is drawn in its place)
			{
				const float S = 30.0f * k / 32.0f;   // (drawn from a 32-unit design, its point the hotspot)
				auto P = [&](float x, float y) { return ImVec2{ a_tip.x + (x - 2.0f) * S, a_tip.y + (y - 2.0f) * S }; };
				const ImVec2 head[4] = { P(2, 2), P(24, 12), P(14, 14.5f), P(11.5f, 25) };
				const float  glow = 0.6f + 0.4f * std::sin(a_now * 2.4f);
				// a soft shadow under it, the iron, its gold edge
				ImVec2 sh[4];
				for (int i = 0; i < 4; ++i) sh[i] = { head[i].x + 1.6f * k, head[i].y + 2.0f * k };
				a_dl->AddConvexPolyFilled(sh, 4, IM_COL32(0, 0, 0, 110));
				a_dl->AddConvexPolyFilled(head, 4, IM_COL32(43, 38, 32, 245));
				a_dl->AddPolyline(head, 4, IM_COL32(232, 181, 74, 255), ImDrawFlags_Closed, 1.6f * k);
				a_dl->AddLine(P(2, 2), P(14, 14.5f), IM_COL32(255, 230, 170, 90), 1.0f * k);   // (a lit ridge down its middle)
				// the rune, glowing
				const ImU32 rune = IM_COL32(255, 211, 110, static_cast<int>(255 * glow));
				a_dl->AddLine(P(9, 8), P(12.5f, 15), Fade(rune, 0.35f), 4.0f * k);
				a_dl->AddLine(P(10.8f, 11.4f), P(14, 9.6f), Fade(rune, 0.35f), 4.0f * k);
				a_dl->AddLine(P(9, 8), P(12.5f, 15), rune, 1.5f * k);
				a_dl->AddLine(P(10.8f, 11.4f), P(14, 9.6f), rune, 1.5f * k);
				return;
			}
			if (g_cursorTex) {  // the Moonlit Spirit cursor (an animated Windows cursor: 8 frames played 0..7..0, 9/60 s each)
				static constexpr int kSeq[16] = { 0, 1, 2, 3, 4, 5, 6, 7, 7, 6, 5, 4, 3, 2, 1, 0 };
				const int   f = kSeq[static_cast<int>(a_now * 60.0f / 9.0f) % 16];
				const float S = 56.0f * k;                              // drawn size (the art is 128 px)
				const ImVec2 at{ a_tip.x - 44.0f / 128.0f * S, a_tip.y - 30.0f / 128.0f * S };  // its hotspot on the point
				a_dl->AddImage(ImTextureID(reinterpret_cast<std::uintptr_t>(g_cursorTex)), at, { at.x + S, at.y + S }, { f / 8.0f, 0.0f }, { (f + 1) / 8.0f, 1.0f });
				return;
			}
			const ImU32 col = IM_COL32(236, 168, 72, 255), dark = IM_COL32(20, 12, 8, 235);
			const float pulse = 0.75f + 0.25f * std::sin(a_now * 3.0f);
			const float R = 12.0f * k, ca = std::cos(-0.55f), sa = std::sin(-0.55f);
			const ImVec2 mid{ a_tip.x - sa * R, a_tip.y + ca * R };  // the diamond's centre, one half-height down its axis
			auto at = [&](float x, float y) { return ImVec2{ mid.x + x * ca - y * sa, mid.y + x * sa + y * ca }; };
			auto diamond = [&](float r, float w, ImU32 c, bool fill, float th) {
				const ImVec2 a = at(0, -r), b = at(w * r, 0), cc = at(0, r), d = at(-w * r, 0);
				if (fill) a_dl->AddQuadFilled(a, b, cc, d, c);
				else a_dl->AddQuad(a, b, cc, d, c, th);
			};
			for (int i = 3; i >= 1; --i) {
				diamond(R * (1.0f + 0.35f * i), 0.62f, Fade(col, 0.07f * pulse), true, 0);
			}
			diamond(R, 0.62f, dark, true, 0);
			diamond(R, 0.62f, col, false, 2.0f * k);
			const float c = R * 0.38f;
			const ImVec2 hc = at(0, -R * 0.42f);  // the hot core, up toward the point
			a_dl->AddQuadFilled({ hc.x - sa * -c, hc.y + ca * -c }, { hc.x + ca * c * 0.62f, hc.y + sa * c * 0.62f }, { hc.x - sa * c, hc.y + ca * c }, { hc.x - ca * c * 0.62f, hc.y - sa * c * 0.62f }, Fade(IM_COL32(255, 210, 120, 255), pulse));
			a_dl->AddCircleFilled(a_tip, 1.6f * k, IM_COL32(255, 236, 190, 255), 8);  // the exact point
		}

		bool Button(ImDrawList* dl, ImVec2 a, ImVec2 b, const std::string& label, ImVec2 cur, bool click, float k, ImU32 accent = kGold)
		{
			const bool hover = cur.x >= a.x && cur.x <= b.x && cur.y >= a.y && cur.y <= b.y;
			dl->AddRectFilledMultiColor(a, b, IM_COL32(20, 16, 14, hover ? 235 : 200), IM_COL32(20, 16, 14, hover ? 235 : 200), IM_COL32(8, 6, 6, 235), IM_COL32(8, 6, 6, 235));
			dl->AddRect(a, b, hover ? accent : Fade(accent, 0.45f), 2 * k, 0, (hover ? 2.0f : 1.2f) * k);
			if (hover) {
				dl->AddRectFilled({ a.x, a.y }, { a.x + 4 * k, b.y }, accent);
			}
			const auto ts = Measure(g_title, 20 * k, label);
			Txt(dl, g_title, 20 * k, { a.x + (b.x - a.x - ts.x) / 2, a.y + (b.y - a.y - ts.y) / 2 }, hover ? kParch : IM_COL32(220, 210, 190, 235), label);
			return hover && click;
		}

		// (Noah) the Party tab, in the Tab menu's empty top-left corner: host a Steam party and invite, or join a friend's;
		// who is in the lobby with each one's night (kills, headshots, best streak, septims, revives); last night's score
		// with the party's MVP; and your character's records. Alone (or without Steam) it shows just you.
		// a: the panel's top-left corner
		// (Noah: "make access to the party one of the buttons under Load on the main menu, in Edge UI's style") CO-OP PARTY
		// is put into the main menu's own list just under LOAD - Edge UI draws it like the rest - and taking it (A / Enter /
		// a click while it is the one selected) opens the party window. False while the list can't be found.
		std::atomic<int> g_mainAccept{ 0 };
		std::chrono::steady_clock::time_point g_menuNewAt{};   // when NEW was last the main list's choice
		std::chrono::steady_clock::time_point g_menuNewPressed{};   // when NEW was pressed (the menu may take a while to close after)
		bool PartyInMainList(int a_clicks)
		{
			// (Noah: "when I'm at the main menu, I can't select continue, new, or any of the buttons with my mouse") a test
			// switch: SKSE/CurseOfAlduin-noparty.flag leaves Edge UI's list alone
			static const bool off = [] {
				auto d = SKSE::log::log_directory();
				const bool f = d && std::filesystem::exists(*d / "CurseOfAlduin-noparty.flag");
				if (f) logger::info("party: CurseOfAlduin-noparty.flag - the main menu's list left alone");
				return f;
			}();
			if (off) return true;
			auto* ui = RE::UI::GetSingleton();
			auto  menu = ui ? ui->GetMenu(RE::MainMenu::MENU_NAME) : nullptr;
			RE::GFxMovieView* mv = menu ? menu->uiMovie.get() : nullptr;
			RE::GFxValue      list, entries;
			if (!mv || !mv->GetVariable(&list, "_root.MenuHolder.Menu_mc.MainList") || !list.IsDisplayObject() || !list.GetMember("entryList", &entries) || !entries.IsArray()) {
				return false;
			}
			const std::uint32_t n = entries.GetArraySize();
			int ours = -1, load = -1;
			for (std::uint32_t i = 0; i < n; ++i) {
				RE::GFxValue e, t, mark;
				if (!entries.GetElement(i, &e) || !e.IsObject()) continue;
				if (e.GetMember("curseParty", &mark) && mark.IsBool()) ours = static_cast<int>(i);
				if (e.GetMember("text", &t) && t.IsString()) {
					std::string up = t.GetString();
					std::transform(up.begin(), up.end(), up.begin(), [](unsigned char c) { return static_cast<char>(std::toupper(c)); });
					if (up == "LOAD" || up == "$LOAD") load = static_cast<int>(i);
				}
			}
			if (ours < 0) {
				if (load < 0) return false;
				RE::GFxValue e, t;
				mv->CreateObject(&e);
				if (entries.GetElement(static_cast<std::uint32_t>(load), &t) && t.IsObject()) {
					RE::GFxValue txt;
					t.GetMember("text", &txt);
					const std::string lt = txt.IsString() ? txt.GetString() : "LOAD";
					const bool caps = lt.find_first_of("abcdefghijklmnopqrstuvwxyz") == std::string::npos;
					e.SetMember("text", RE::GFxValue(caps ? "CO-OP PARTY" : "Co-op Party"));
				}
				e.SetMember("index", RE::GFxValue(999));
				e.SetMember("disabled", RE::GFxValue(false));
				e.SetMember("curseParty", RE::GFxValue(true));
				entries.PushBack(e);
				for (int i = static_cast<int>(n); i > load + 1; --i) {  // (moved up to just under LOAD)
					RE::GFxValue prev;
					entries.GetElement(static_cast<std::uint32_t>(i - 1), &prev);
					entries.SetElement(static_cast<std::uint32_t>(i), prev);
				}
				entries.SetElement(static_cast<std::uint32_t>(load + 1), e);
				ours = load + 1;
				// (Noah: "the quit button is gone now") the list draws its words in a fixed set of slots (Entry0, Entry1, ...):
				// one more word needs one more slot, so the last slot is copied below itself - handlers and all
				int clips = 0;
				for (RE::GFxValue c; list.GetMember(("Entry" + std::to_string(clips)).c_str(), &c) && c.IsDisplayObject();) ++clips;
				RE::GFxValue shownV;
				list.GetMember("iMaxItemsShown", &shownV);
				const int shown = shownV.IsNumber() ? static_cast<int>(shownV.GetNumber()) : clips;
				std::string texts;
				for (std::uint32_t i = 0; i < entries.GetArraySize(); ++i) {
					RE::GFxValue e2, t2;
					if (entries.GetElement(i, &e2) && e2.IsObject() && e2.GetMember("text", &t2) && t2.IsString()) texts += std::string(t2.GetString()) + " | ";
				}
				if (clips >= 2 && shown < static_cast<int>(n) + 1) {
					RE::GFxValue last, prev, nc;
					list.GetMember(("Entry" + std::to_string(clips - 1)).c_str(), &last);
					list.GetMember(("Entry" + std::to_string(clips - 2)).c_str(), &prev);
					const std::string name = "Entry" + std::to_string(clips);
					RE::GFxValue args[2]{ RE::GFxValue(name.c_str()), RE::GFxValue(static_cast<double>(16000 + clips)) };
					last.Invoke("duplicateMovieClip", &nc, args, 2);
					if (!nc.IsDisplayObject()) list.GetMember(name.c_str(), &nc);
					if (nc.IsDisplayObject()) {
						RE::GFxValue::DisplayInfo li, pi, ni;
						last.GetDisplayInfo(&li), prev.GetDisplayInfo(&pi), nc.GetDisplayInfo(&ni);
						ni.SetPosition(li.GetX() + (li.GetX() - pi.GetX()), li.GetY() + (li.GetY() - pi.GetY()));
						nc.SetDisplayInfo(ni);
						for (const char* h : { "onRollOver", "onRollOut", "onPress", "onPressAux", "onRelease", "onReleaseOutside", "onDragOver", "onDragOut", "onMouseDown" }) {
							RE::GFxValue fn;
							if (last.GetMember(h, &fn) && !fn.IsUndefined()) nc.SetMember(h, fn);
						}
						nc.SetMember("clipIndex", RE::GFxValue(static_cast<double>(clips)));
						if (RE::GFxValue arr; list.GetMember("EntriesA", &arr) && arr.IsArray()) arr.PushBack(nc);
						list.SetMember("iMaxItemsShown", RE::GFxValue(static_cast<double>(shown + 1)));
					}
					logger::info("party: the main menu list had {} slots for {} words - one more slot {}", clips, n + 1, nc.IsDisplayObject() ? "made" : "could not be made");
				}
				if (list.HasMember("InvalidateData")) list.Invoke("InvalidateData");
				else if (list.HasMember("UpdateList")) list.Invoke("UpdateList");
				static int told = 0;
				if (told++ < 3) logger::info("party: CO-OP PARTY put in the main menu's list (entry {} of {}; slots {}, shown {}): {}", ours, n + 1, clips, shown, texts);
			}
			// (Noah, Dec 2: "every button I press at the main menu ... they all open the co-op party UI") a mouse click was read here in
			// the same frame it happened - before the list had moved its selection to what was clicked - so after CO-OP PARTY had
			// once been the selected one, every click anywhere took it. Clicks now wait two frames for the list to take them, and
			// only then is the selection read
			static int clickWait = 0, clicksHeld = 0;
			if (a_clicks > 0) clicksHeld += a_clicks, clickWait = 2;
			int clicksNow = 0;
			if (clicksHeld > 0 && --clickWait <= 0) clicksNow = clicksHeld, clicksHeld = 0;
			const int pressed = g_mainAccept.exchange(0) + clicksNow;
			RE::GFxValue sel;
			// (Noah, 2026-11-23: the new game's loading screen still never came up - Edge UI's own list was pressed, by pad or keys,
			// and our drawn list never saw it) the entry under the press: NEW starts the cover
			if (pressed > 0 && !g_partyOpen && list.GetMember("selectedIndex", &sel) && sel.IsNumber()) {
				RE::GFxValue entries, e, t;
				list.GetMember("entryList", &entries);
				const int si = static_cast<int>(sel.GetNumber());
				if (entries.IsArray() && si >= 0 && static_cast<std::uint32_t>(si) < entries.GetArraySize() && entries.GetElement(si, &e) && e.GetMember("text", &t) && t.IsString()) {
					std::string lo = t.GetString();
					if (!lo.empty() && lo[0] == '$') lo = lo.substr(1);
					std::transform(lo.begin(), lo.end(), lo.begin(), [](unsigned char c) { return static_cast<char>(std::tolower(c)); });
					if (lo == "new" || lo.rfind("new ", 0) == 0) g_menuNewAt = g_menuNewPressed = std::chrono::steady_clock::now();
					else g_menuNewAt = g_menuNewPressed = {};   // (Noah, Nov 27: Continue after a NEW let go showed the new game's "ROAD TO RIVERWOOD")
					logger::info("menu: '{}' pressed (Skyrim's list)", t.GetString());
				}
			}
			// (a click opens the party only when it landed on CO-OP PARTY's own line - not anywhere while it is the one selected)
			bool clickOnOurs = false, slotsKnown = false;
			if (clicksNow > 0) {
				RE::GFxValue mx, my;
				mv->GetVariable(&mx, "_root._xmouse"), mv->GetVariable(&my, "_root._ymouse");
				for (int c = 0; mx.IsNumber() && my.IsNumber(); ++c) {
					RE::GFxValue slot, idx, hit;
					if (!list.GetMember(("Entry" + std::to_string(c)).c_str(), &slot) || !slot.IsDisplayObject()) break;
					if (!slot.GetMember("itemIndex", &idx) || !idx.IsNumber() || static_cast<int>(idx.GetNumber()) != ours) continue;
					RE::GFxValue args[3]{ mx, my, RE::GFxValue(true) };
					if (slot.Invoke("hitTest", &hit, args, 3) && hit.IsBool()) slotsKnown = true, clickOnOurs = clickOnOurs || hit.GetBool();
				}
			}
			const bool keyed = pressed > clicksNow;
			// (Noah, Dec 3, 18:57: "I opened the co-op party tab from the main menu and then tried the other tabs and it still opens the
			// co-op party tab only" - the log: every press "CO-OP PARTY pressed (Skyrim's list)", never one of ours) a click also counts
			// as Skyrim's accept, read here in the same frame - while Skyrim's hidden list still held CO-OP PARTY, before our menu had
			// moved it to the word clicked - so this opened the party and our menu never saw the click. With our Ember Tally menu up it
			// alone opens the party (from its own CO-OP PARTY word); this is for Skyrim's own menu only
			if (pressed > 0 && !g_partyOpen && !(Hud::kTally && g_menuOwn) && (clickOnOurs || ((keyed || (clicksNow > 0 && !slotsKnown)) && list.GetMember("selectedIndex", &sel) && sel.IsNumber() && static_cast<int>(sel.GetNumber()) == ours))) {
				g_partyOpen = true;
				g_partyFocus = 0;
			}
			return true;
		}
		// the PARTY tab at the top left (the Esc journal, the main menu): click it, or P / Triangle-Y
		bool PartyTab(ImDrawList* a_dl, float a_kk, int a_clicks, const char* a_name, float a_screenW)
		{
			const ImVec2 cur = g_cursor;
			const float  x0 = a_screenW > 0 ? a_screenW - 336 * a_kk : 36 * a_kk;  // (in game: the top right, clear of Edge UI's tabs)
			const ImVec2 ta{ x0, 30 * a_kk }, tb{ x0 + 300 * a_kk, 76 * a_kk };
			const bool   over = cur.x >= ta.x && cur.x <= tb.x && cur.y >= ta.y && cur.y <= tb.y;
			if (over && a_clicks > 0) g_partyOpen = !g_partyOpen;
			Panel(a_dl, ta, tb, a_kk, 0.95f);
			const std::string lab = std::string(g_partyOpen ? "CLOSE" : a_name) + "   P / " + (Settings::PlayStationIcons() ? "Triangle" : "Y");
			TxtC(a_dl, g_title, 18 * a_kk, (ta.x + tb.x) * 0.5f, ta.y + 12 * a_kk, over || g_partyOpen ? kIce : IM_COL32(200, 214, 235, 235), lab, over ? 1.5f * a_kk : 0.0f, kRune);
			return over;
		}
		void PartyPanel(ImDrawList* dl, ImVec2 size, ImVec2 a, float k, bool click)
		{
			const ImVec2 cur = Cursor(size);
			const bool   net = Net::Available();
			click = click && (!net || !Net::OverlayBusy());
			static std::vector<Net::FriendGame> friends;
			static float refresh = 0;
			if (net && (refresh -= ImGui::GetIO().DeltaTime) <= 0) {
				refresh = 2.0f;
				friends = Net::InLobby() ? std::vector<Net::FriendGame>{} : Net::FriendsInParties();
			}
			const auto  me = Stats::Tonight();
			const auto  last = Stats::LastNight();
			const auto  rec = Stats::Lifetime();
			const auto  party = Stats::Party();
			const float w = 600 * k, rowH = 40 * k;
			const int   buttons = !net ? 0 : Net::InLobby() ? (Net::IsHost() ? 2 : 1) : 1 + static_cast<int>(std::min<std::size_t>(friends.size(), 3));
			const int   lines = 1 + static_cast<int>(party.size());
			const float h = 70 * k + buttons * (rowH + 6 * k) + 40 * k + lines * 26 * k + 30 * k + 64 * k + 30 * k + 82 * k + 20 * k + 56 * k;
			if (a.x < 0) a = { (size.x - w) * 0.5f, std::max(10 * k, (size.y - h) * 0.5f) };  // (Noah: "the party pop-up centered with the screen")
			const ImVec2 b{ a.x + w, std::min(a.y + h, size.y - 10 * k) };
			Panel(dl, a, b, k, 0.95f);
			float y = a.y + 14 * k;
			const float L = a.x + 20 * k;
			Txt(dl, g_title, 26 * k, { L, y }, kIce, "PARTY", 2 * k, kRune);
			y += 34 * k;
			const std::string st = !net ? "Solo" : Net::Status() + (Net::InLobby() ? "   (" + std::to_string(Net::Members() + 1) + " in party)" : "");
			Txt(dl, g_body, 15 * k, { L, y }, IM_COL32(200, 214, 235, 235), st);
			y += 26 * k;
			// (Noah: by controller) D-pad up / down (or the arrow keys) moves the focus through the buttons, A / Enter presses it
			const int focus = buttons > 0 ? std::clamp(g_partyFocus.load(), 0, buttons - 1) : 0;
			g_partyFocus = focus;
			const bool press = g_partyPress.exchange(0) > 0;
			int        rowIdx = 0;
			auto row = [&](const std::string& label, ImU32 accent = kGold) {
				const ImVec2 ra{ L, y }, rb{ b.x - 20 * k, y + rowH };
				bool hit = Button(dl, ra, rb, label, cur, click, k, accent);
				if (rowIdx == focus) {
					dl->AddRect({ ra.x - 3 * k, ra.y - 3 * k }, { rb.x + 3 * k, rb.y + 3 * k }, kRune, 4 * k, 0, 2.0f * k);
					dl->AddTriangleFilled({ ra.x - 12 * k, (ra.y + rb.y) * 0.5f - 7 * k }, { ra.x - 12 * k, (ra.y + rb.y) * 0.5f + 7 * k }, { ra.x - 5 * k, (ra.y + rb.y) * 0.5f }, kRune);
					hit = hit || press;
				}
				++rowIdx;
				y += rowH + 6 * k;
				return hit;
			};
			if (net) {
				if (!Net::InLobby()) {
					if (row("HOST A PARTY  -  INVITE FRIENDS")) Net::HostLobby();
					for (std::size_t i = 0; i < friends.size() && i < 3; ++i) {
						if (row("JOIN " + friends[i].name, IM_COL32(120, 200, 255, 255))) Net::JoinLobby(friends[i].lobby);
					}
				} else if (Net::IsHost()) {
					if (row("INVITE FRIENDS (STEAM)")) Net::InviteFriends();
					if (row("CLOSE THE PARTY", IM_COL32(220, 90, 70, 255))) Net::LeaveLobby();
				} else if (row("LEAVE " + Net::HostName() + "'S PARTY", IM_COL32(220, 90, 70, 255))) {
					Net::LeaveLobby();
				}
			}
			// the lobby, each with their night
			y += 6 * k;
			const float cols[6] = { L, L + 170 * k, L + 235 * k, L + 300 * k, L + 365 * k, L + 495 * k };  // (room for CURSED ESSENCE)
			const char* heads[6] = { me.night > 0 ? "TONIGHT" : "PLAYER", "KILLS", "HEADS", "STREAK", "CURSED ESSENCE", "REVIVES" };
			for (int c = 0; c < 6; ++c) Txt(dl, g_title, 13 * k, { cols[c], y }, Fade(kRune, 0.9f), heads[c]);
			y += 22 * k;
			dl->AddLine({ L, y - 3 * k }, { b.x - 20 * k, y - 3 * k }, kRuneDim, 1.0f * k);
			auto line = [&](const std::string& who, const Stats::Line& v, ImU32 col) {
				const std::string vals[6] = { who, std::to_string(v.kills), std::to_string(v.heads), std::to_string(v.best), std::to_string(v.septims), std::to_string(v.revives) };
				for (int c = 0; c < 6; ++c) Txt(dl, g_body, 16 * k, { cols[c], y }, col, vals[c]);
				y += 26 * k;
			};
			auto* pl = RE::PlayerCharacter::GetSingleton();
			line(pl && pl->GetName() ? std::string(pl->GetName()) + " (you)" : "You", me, kIce);
			for (const auto& f : party) line(f.name, f.line, IM_COL32(200, 214, 235, 235));
			// last night
			y += 10 * k;
			Txt(dl, g_title, 15 * k, { L, y }, Fade(kRune, 0.95f), last.night > 0 ? fmt::format("LAST NIGHT - NIGHT {}", last.night) : std::string("LAST NIGHT"));
			y += 22 * k;
			if (last.night > 0) {
				Txt(dl, g_body, 15 * k, { L, y }, IM_COL32(220, 230, 245, 235), fmt::format("{} kills   {} headshots   best streak {}   {} Cursed Essence", last.kills, last.heads, last.best, last.septims));
				y += 22 * k;
				std::string mvp = pl && pl->GetName() ? pl->GetName() : "You";
				int         best = last.kills * 2 + last.heads + last.style / 50;
				for (const auto& f : party) {
					const int sc = f.line.kills * 2 + f.line.heads + f.line.style / 50;
					if (sc > best) best = sc, mvp = f.name;
				}
				Txt(dl, g_body, 15 * k, { L, y }, IM_COL32(220, 230, 245, 235), fmt::format("style {}   waves {}   mini-bosses {}{}", last.style, last.waves, last.minis, party.empty() ? std::string() : "   MVP: " + mvp));
				y += 22 * k;
			} else {
				Txt(dl, g_body, 15 * k, { L, y }, IM_COL32(170, 185, 210, 220), "Survive a night and its score shows here.");
				y += 44 * k;
			}
			// records
			y += 8 * k;
			Txt(dl, g_title, 15 * k, { L, y }, Fade(kRune, 0.95f), "RECORDS");
			y += 22 * k;
			Txt(dl, g_body, 15 * k, { L, y }, IM_COL32(220, 230, 245, 235), fmt::format("best night {}   nights survived {}   kills {}   headshots {}", rec.bestNight, rec.nights, rec.kills, rec.heads));
			y += 22 * k;
			Txt(dl, g_body, 15 * k, { L, y }, IM_COL32(220, 230, 245, 235), fmt::format("best streak {}   mini-bosses {}   wonders won {}   path secrets {}", rec.bestStreak, rec.minis, rec.wonders, rec.quests));
			// the keys, both ways
			y += 30 * k;
			dl->AddLine({ L, y - 6 * k }, { b.x - 20 * k, y - 6 * k }, kRuneDim, 1.0f * k);
			const bool ps = Settings::PlayStationIcons();
			Txt(dl, g_body, 14 * k, { L, y }, IM_COL32(170, 190, 220, 230), "Keyboard:  P  open / close     Up / Down  move     Enter  select");
			Txt(dl, g_body, 14 * k, { L, y + 20 * k }, IM_COL32(170, 190, 220, 230), std::string("Controller:  ") + (ps ? "Triangle" : "Y") + "  open / close     D-pad  move     " + (ps ? "X" : "A") + "  select");
		}

		// The player's settings, in the System menu's corner: the field of view, first and third person. Click on a
		// bar to set it there, or the - / + either side to step it.
		// The settings strip: bottom-left, under the frames of the Tab menu and the Esc journal (System), two sliders
		// side by side so it never covers their lists.
		void SettingsPanel(ImDrawList* dl, ImVec2 size, float k, bool click)
		{
			const ImVec2 cur = Cursor(size);
			const float  w = 560 * k, h = 318 * k;  // narrow enough to stay left of Skyrim's level bar
			const ImVec2 a{ 48 * k, size.y - 14 * k - h }, b{ a.x + w, a.y + h };
			Panel(dl, a, b, k, 0.95f);
			Txt(dl, g_title, 21 * k, { a.x + 18 * k, a.y + 12 * k }, kGold, "THE CURSE OF ALDUIN - VIEW", 2 * k, IM_COL32(255, 160, 60, 255));
			const float colW = (w - 54 * k) / 2;
			for (int i = 0; i < 2; ++i) {
				const bool  first = i == 0;
				const float x0 = a.x + 18 * k + i * (colW + 18 * k), x1 = x0 + colW;
				const float y = a.y + 54 * k;
				const float v = first ? Settings::FovFirst() : Settings::FovThird();
				const std::string label = std::string(first ? "First person" : "Third person") + "   " + std::to_string(static_cast<int>(v));
				Txt(dl, g_body, 16 * k, { x0, y }, IM_COL32(220, 210, 190, 240), label);
				const float  bx0 = x0 + 32 * k, bx1 = x1 - 32 * k, by = y + 46 * k;
				const ImVec2 m0{ x0, by - 12 * k }, m1{ x0 + 22 * k, by + 12 * k }, p0{ x1 - 22 * k, by - 12 * k }, p1{ x1, by + 12 * k };
				dl->AddRectFilled({ bx0, by - 4 * k }, { bx1, by + 4 * k }, IM_COL32(30, 26, 22, 230), 4 * k);
				const float t = (v - Settings::kFovMin) / (Settings::kFovMax - Settings::kFovMin);
				dl->AddRectFilled({ bx0, by - 4 * k }, { bx0 + (bx1 - bx0) * t, by + 4 * k }, kGold, 4 * k);
				dl->AddCircleFilled({ bx0 + (bx1 - bx0) * t, by }, 9 * k, IM_COL32(250, 236, 200, 255));
				for (auto [q0, q1, sign] : { std::tuple{ m0, m1, -1.0f }, std::tuple{ p0, p1, 1.0f } }) {
					const bool hov = cur.x >= q0.x && cur.x <= q1.x && cur.y >= q0.y && cur.y <= q1.y;
					dl->AddRect(q0, q1, hov ? kGold : kGoldDim, 3 * k, 0, 1.5f * k);
					TxtC(dl, g_title, 18 * k, (q0.x + q1.x) / 2, q0.y + 1 * k, kParch, sign < 0 ? "-" : "+");
					if (hov && click) {
						Settings::SetFov(first, v + sign * 5.0f);
					}
				}
				if (click && cur.x >= bx0 - 6 * k && cur.x <= bx1 + 6 * k && std::abs(cur.y - by) < 14 * k) {
					Settings::SetFov(first, Settings::kFovMin + (Settings::kFovMax - Settings::kFovMin) * std::clamp((cur.x - bx0) / (bx1 - bx0), 0.0f, 1.0f));
				}
			}
			{  // (Noah) brightness, right under the field of view
				const float x0 = a.x + 18 * k, x1 = b.x - 18 * k, y = a.y + 140 * k;
				const float v = Settings::Brightness();
				char lab[48];
				std::snprintf(lab, sizeof(lab), "Brightness   %.2f", v);
				Txt(dl, g_body, 16 * k, { x0, y }, IM_COL32(220, 210, 190, 240), lab);
				const float  bx0 = x0 + 32 * k, bx1 = x1 - 32 * k, by = y + 46 * k;
				const ImVec2 m0{ x0, by - 12 * k }, m1{ x0 + 22 * k, by + 12 * k }, p0{ x1 - 22 * k, by - 12 * k }, p1{ x1, by + 12 * k };
				dl->AddRectFilled({ bx0, by - 4 * k }, { bx1, by + 4 * k }, IM_COL32(30, 26, 22, 230), 4 * k);
				const float t = (v - Settings::kBrightMin) / (Settings::kBrightMax - Settings::kBrightMin);
				dl->AddRectFilled({ bx0, by - 4 * k }, { bx0 + (bx1 - bx0) * t, by + 4 * k }, kGold, 4 * k);
				dl->AddCircleFilled({ bx0 + (bx1 - bx0) * t, by }, 9 * k, IM_COL32(250, 236, 200, 255));
				for (auto [q0, q1, sign] : { std::tuple{ m0, m1, -1.0f }, std::tuple{ p0, p1, 1.0f } }) {
					const bool hov = cur.x >= q0.x && cur.x <= q1.x && cur.y >= q0.y && cur.y <= q1.y;
					dl->AddRect(q0, q1, hov ? kGold : kGoldDim, 3 * k, 0, 1.5f * k);
					TxtC(dl, g_title, 18 * k, (q0.x + q1.x) / 2, q0.y + 1 * k, kParch, sign < 0 ? "-" : "+");
					if (hov && click) {
						Settings::SetBrightness(v + sign * 0.05f);
					}
				}
				if (click && cur.x >= bx0 - 6 * k && cur.x <= bx1 + 6 * k && std::abs(cur.y - by) < 14 * k) {
					Settings::SetBrightness(Settings::kBrightMin + (Settings::kBrightMax - Settings::kBrightMin) * std::clamp((cur.x - bx0) / (bx1 - bx0), 0.0f, 1.0f));
				}
			}
			{  // (Noah: "an ADS sensitivity slider") under the brightness: the look's speed while aiming, against Skyrim's own
				const float x0 = a.x + 18 * k, x1 = b.x - 18 * k, y = a.y + 226 * k;
				const float v = Settings::AdsSensitivity();
				char lab[48];
				std::snprintf(lab, sizeof(lab), "ADS sensitivity   %.2fx", v);
				Txt(dl, g_body, 16 * k, { x0, y }, IM_COL32(220, 210, 190, 240), lab);
				const float  bx0 = x0 + 32 * k, bx1 = x1 - 32 * k, by = y + 46 * k;
				const ImVec2 m0{ x0, by - 12 * k }, m1{ x0 + 22 * k, by + 12 * k }, p0{ x1 - 22 * k, by - 12 * k }, p1{ x1, by + 12 * k };
				dl->AddRectFilled({ bx0, by - 4 * k }, { bx1, by + 4 * k }, IM_COL32(30, 26, 22, 230), 4 * k);
				const float t = (v - Settings::kAdsSensMin) / (Settings::kAdsSensMax - Settings::kAdsSensMin);
				dl->AddRectFilled({ bx0, by - 4 * k }, { bx0 + (bx1 - bx0) * t, by + 4 * k }, kGold, 4 * k);
				dl->AddCircleFilled({ bx0 + (bx1 - bx0) * t, by }, 9 * k, IM_COL32(250, 236, 200, 255));
				for (auto [q0, q1, sign] : { std::tuple{ m0, m1, -1.0f }, std::tuple{ p0, p1, 1.0f } }) {
					const bool hov = cur.x >= q0.x && cur.x <= q1.x && cur.y >= q0.y && cur.y <= q1.y;
					dl->AddRect(q0, q1, hov ? kGold : kGoldDim, 3 * k, 0, 1.5f * k);
					TxtC(dl, g_title, 18 * k, (q0.x + q1.x) / 2, q0.y + 1 * k, kParch, sign < 0 ? "-" : "+");
					if (hov && click) {
						Settings::SetAdsSensitivity(v + sign * 0.05f);
					}
				}
				if (click && cur.x >= bx0 - 6 * k && cur.x <= bx1 + 6 * k && std::abs(cur.y - by) < 14 * k) {
					Settings::SetAdsSensitivity(Settings::kAdsSensMin + (Settings::kAdsSensMax - Settings::kAdsSensMin) * std::clamp((cur.x - bx0) / (bx1 - bx0), 0.0f, 1.0f));
				}
			}
		}

		// ---- the main menu (Spec 13): the Curse of Alduin entrance
		// Layered art (tools/menuart.py) with parallax that follows the cursor and drifts slowly, fog in two depths,
		// the rune-stone's soul-fire and the ground ring pulsing, braziers flickering, embers and ash rising, now and
		// then a cold lightning flash; the title; Skyrim's own menu entries redrawn as our buttons (Skyrim keeps
		// doing the work: mouse, keyboard and pad act on its real list, we only draw over it).
		struct MenuEntry { std::string text; int index; bool sel, disabled; };
		// Skyrim's main list as it stands (its entries and which is selected); empty if it isn't up. Its own list is
		// moved off the screen while ours shows (the keys still drive it; our buttons drive it by mouse).
		// once each: the members of a menu's clip in the log (names, shown or not, where) - and on the main menu, any
		// stray badge of Skyrim's (a logo, an icon, a spinner) is hidden: ours is the whole menu
		void DumpMembers(RE::GFxMovieView* a_mv, const char* a_path, bool a_hideBadges)
		{
			RE::GFxValue obj;
			if (!a_mv || !a_mv->GetVariable(&obj, a_path) || !obj.IsObject()) {
				return;
			}
			obj.VisitMembers([&](const char* a_name, const RE::GFxValue& a_v) {
				if (!a_v.IsDisplayObject()) {
					return;
				}
				RE::GFxValue::DisplayInfo di;
				const_cast<RE::GFxValue&>(a_v).GetDisplayInfo(&di);
				std::string n = a_name ? a_name : "";
				std::string low = n;
				std::transform(low.begin(), low.end(), low.begin(), [](unsigned char c) { return static_cast<char>(std::tolower(c)); });
				const bool badge = a_hideBadges && (low.find("logo") != std::string::npos || low.find("icon") != std::string::npos || low.find("spinner") != std::string::npos ||
				                                    low.find("busy") != std::string::npos || low.find("bethesda") != std::string::npos || low.find("marketplace") != std::string::npos);
				logger::info("ui: {}.{} visible {} alpha {:.0f} at {:.0f},{:.0f}{}", a_path, n, di.GetVisible(), di.GetAlpha(), di.GetX(), di.GetY(), badge ? " (hidden)" : "");
				if (badge) {
					RE::GFxValue::DisplayInfo off;
					off.SetVisible(false);
					const_cast<RE::GFxValue&>(a_v).SetDisplayInfo(off);
				}
			});
		}

		std::vector<MenuEntry> ReadMainList(RE::GFxMovieView** a_movie = nullptr)
		{
			std::vector<MenuEntry> out;
			auto* ui = RE::UI::GetSingleton();
			auto  menu = ui ? ui->GetMenu(RE::MainMenu::MENU_NAME) : nullptr;
			RE::GFxMovieView* mv = menu ? menu->uiMovie.get() : nullptr;
			if (!mv) {
				return out;
			}
			RE::GFxValue holder;
			if (!mv->GetVariable(&holder, "_root.MenuHolder.Menu_mc.MainListHolder") || !holder.IsDisplayObject()) {
				return out;
			}
			if (static bool dumped = false; !dumped) {
				dumped = true;
				// (with Edge UI's menu: listed only - its own marks and busy spinner are left as Edge draws them)
				DumpMembers(mv, "_root.MenuHolder.Menu_mc", !kEdgeMenu);
				DumpMembers(mv, "_root.MenuHolder", !kEdgeMenu);
				DumpMembers(mv, "_root", !kEdgeMenu);
			}
			RE::GFxValue::DisplayInfo hi;
			holder.GetDisplayInfo(&hi);
			if (!hi.GetVisible() || hi.GetAlpha() < 20.0) {
				return out;  // a sub-panel (Load, Creations, a question) has the screen
			}
			if (RE::GFxValue conf; mv->GetVariable(&conf, "_root.MenuHolder.Menu_mc.ConfirmPanel_mc") && conf.IsDisplayObject()) {
				RE::GFxValue::DisplayInfo ci;
				conf.GetDisplayInfo(&ci);
				if (ci.GetVisible() && ci.GetAlpha() > 20.0) {
					return out;  // a question is asked (Continue? New game?): it speaks alone
				}
			}
			RE::GFxValue list, entries, selV;
			if (!mv->GetVariable(&list, "_root.MenuHolder.Menu_mc.MainList") || !list.IsDisplayObject()) {
				return out;
			}
			list.GetMember("entryList", &entries);
			list.GetMember("selectedIndex", &selV);
			if (!entries.IsArray()) {
				return out;
			}
			const int sel = selV.IsNumber() ? static_cast<int>(selV.GetNumber()) : -1;
			for (std::uint32_t i = 0; i < entries.GetArraySize(); ++i) {
				RE::GFxValue e, t, dis;
				entries.GetElement(i, &e);
				e.GetMember("text", &t);
				if (!t.IsString()) {
					continue;
				}
				e.GetMember("disabled", &dis);
				std::string txt = t.GetString();
				if (!txt.empty() && txt[0] == '$') {  // a translation key ($CONTINUE): our own words for it
					txt = txt.substr(1);
				}
				out.push_back({ txt, static_cast<int>(i), static_cast<int>(i) == sel, dis.IsBool() && dis.GetBool() });
				if (static_cast<int>(i) == sel) {   // (the new game's loading screen starts when the menu closes on NEW)
					std::string lo = txt;
					std::transform(lo.begin(), lo.end(), lo.begin(), [](unsigned char c) { return static_cast<char>(std::tolower(c)); });
					if (lo == "new" || lo.rfind("new ", 0) == 0) g_menuNewAt = std::chrono::steady_clock::now();
					// (Noah, Nov 27: Continue showed "THE ROAD TO RIVERWOOD" - NEW had been the choice a moment before) another word chosen
					// after it: NEW no longer counts
					else g_menuNewAt = {};
				}
			}
			// Skyrim's own list leaves the screen (it keeps working for keys and pad)
			RE::GFxValue::DisplayInfo li;
			list.GetDisplayInfo(&li);
			// (Noah, Dec 20: "I still have to double click all of the menu buttons") moved off to the side only, the list still took the
			// mouse's height: a click on our QUIT read LOAD in it (the line at that height), and pressed that first. Off below too now, so
			// no line of it is ever under the mouse at any height
			if (li.GetX() < 5000.0 || li.GetY() < 5000.0) {
				if (li.GetX() < 5000.0) li.SetX(li.GetX() + 10000.0);
				if (li.GetY() < 5000.0) li.SetY(li.GetY() + 10000.0);
				list.SetDisplayInfo(li);
			}
			if (a_movie) {
				*a_movie = mv;
			}
			return out;
		}
		// (Noah, Dec 20: "when I click the menu buttons I have to click it twice") the list's choice set through its own setter (as the
		// journal's list is, HudMenus.inl) - a plain write of selectedIndex had not taken by the time the press was read, so the press
		// went to the word chosen before (CO-OP PARTY) and only a second click found the new one
		void SetMainListSel(RE::GFxValue& a_list, int a_index)
		{
			if (a_list.HasMember("doSetSelectedIndex")) {
				RE::GFxValue args[2] = { RE::GFxValue(static_cast<double>(a_index)), RE::GFxValue(1.0) };
				a_list.Invoke("doSetSelectedIndex", nullptr, args, 2);
			}
			RE::GFxValue cur;
			if (!a_list.GetMember("selectedIndex", &cur) || !cur.IsNumber() || static_cast<int>(cur.GetNumber()) != a_index)
				a_list.SetMember("selectedIndex", RE::GFxValue(static_cast<double>(a_index)));
		}
		// the list's choice as it reads now (-1: none or no list)
		int MainListSel(RE::GFxMovieView* a_mv)
		{
			RE::GFxValue list, cur;
			if (!a_mv || !a_mv->GetVariable(&list, "_root.MenuHolder.Menu_mc.MainList") || !list.IsDisplayObject() || !list.GetMember("selectedIndex", &cur) || !cur.IsNumber()) return -1;
			return static_cast<int>(cur.GetNumber());
		}
		void PressMainList(RE::GFxMovieView* a_mv, int a_index, bool a_press)
		{
			RE::GFxValue list;
			if (!a_mv || !a_mv->GetVariable(&list, "_root.MenuHolder.Menu_mc.MainList") || !list.IsDisplayObject()) {
				return;
			}
			RE::GFxValue cur;
			list.GetMember("selectedIndex", &cur);
			if (!cur.IsNumber() || static_cast<int>(cur.GetNumber()) != a_index) {
				SetMainListSel(list, a_index);
			}
			if (a_press) {
				// (Noah, 2026-11-23: the new game's loading screen never came up - NEW was clicked, and the menu closed before
				// the list was read again with it chosen) the entry pressed is looked at here too
				RE::GFxValue entries, e, t;
				list.GetMember("entryList", &entries);
				if (entries.IsArray() && a_index >= 0 && static_cast<std::uint32_t>(a_index) < entries.GetArraySize() && entries.GetElement(a_index, &e) &&
					e.GetMember("text", &t) && t.IsString()) {
					std::string lo = t.GetString();
					if (!lo.empty() && lo[0] == '$') lo = lo.substr(1);
					std::transform(lo.begin(), lo.end(), lo.begin(), [](unsigned char c) { return static_cast<char>(std::tolower(c)); });
					if (lo == "new" || lo.rfind("new ", 0) == 0) g_menuNewAt = g_menuNewPressed = std::chrono::steady_clock::now();
					else g_menuNewAt = g_menuNewPressed = {};   // (Noah, Nov 27: Continue after a NEW let go showed the new game's "ROAD TO RIVERWOOD")
					logger::info("menu: '{}' pressed", t.GetString());
				}
				RE::GFxValue arg(0.0);
				list.Invoke("onItemPress", nullptr, &arg, 1);
			}
		}

		// the main menu's painting (tools/menuscene.py): sky, cloud veil, aurora, far range, the barrow ridge, the front
		ID3D11ShaderResourceView* g_mSky = nullptr;
		ID3D11ShaderResourceView* g_mClouds = nullptr;
		ID3D11ShaderResourceView* g_mAurora = nullptr;
		ID3D11ShaderResourceView* g_mFar = nullptr;
		ID3D11ShaderResourceView* g_mMid = nullptr;
		ID3D11ShaderResourceView* g_mNear = nullptr;
		// the shrine (tools/menushrine.py): the floor, its light, the crystal turning (24 frames), the floating rocks
		ID3D11ShaderResourceView* g_sGround = nullptr;
		ID3D11ShaderResourceView* g_sGlow = nullptr;
		ID3D11ShaderResourceView* g_sCrystal = nullptr;
		ID3D11ShaderResourceView* g_sSoft = nullptr;
		std::array<ID3D11ShaderResourceView*, 4> g_sCrystalSheet{};  // 384 frames on four 12 x 8 sheets (menu_crystal.png, menu_crystal2..4.png)
		OrbTex MenuOrbTextures() { return { { g_sCrystalSheet[0] ? g_sCrystalSheet[0] : g_sCrystal, g_sCrystalSheet[1], g_sCrystalSheet[2], g_sCrystalSheet[3] }, g_sSoft }; }
		ID3D11ShaderResourceView* g_sMtn = nullptr;      // the shrine scene's mountains across the lake (tools/menulake.py)
		ID3D11ShaderResourceView* g_sRefl = nullptr;     // the mountains upside down in the lake
		ID3D11ShaderResourceView* g_sLake = nullptr;     // the water itself: the sky mirrored through its ripples, Fresnel-dark toward us (tools/menuwater.py)
		ID3D11ShaderResourceView* g_sAurora = nullptr;   // the northern lights
		ID3D11ShaderResourceView* g_sLife = nullptr;     // lily pads on the lake, reeds and bushes in the near corners
		ID3D11ShaderResourceView* g_sMotes = nullptr;    // motes rising from the shrine's pool: 16x8 flipbook (tools/orbfx.py)
		std::array<ID3D11ShaderResourceView*, 9> g_sShard{}, g_sShardR{};  // the rocks, and their runes' light (pulsing)
		ID3D11ShaderResourceView* g_sRockTurn = nullptr, * g_sRockTurnR = nullptr;
		std::array<ID3D11ShaderResourceView*, 3> g_sRockSheet{}, g_sRockSheetR{};  // (Noah: no after-images) 144 frames on three 8 x 6 sheets  // one rock turning (48 frames, 8 x 6) and its runes' light
		ID3D11ShaderResourceView* g_sRuneCircle = nullptr;  // the freed altar's golden rune circle (no longer drawn: Noah)
		ID3D11ShaderResourceView* g_mGroundFog = nullptr;
		ID3D11ShaderResourceView* g_mClouds2 = nullptr;    // drifting night clouds that tile left-right (tools/menuscene.py drift_clouds)  // fog wisps that tile left-right (tools/menuscene.py ground_fog)
		constexpr float kMenuRune[2] = { 1812.0f, 992.0f };  // the middle of the rune-stone's face in the painting
		constexpr float kMenuArch[2] = { 1176.0f, 455.0f };  // the barrow door
		ID3D11ShaderResourceView* g_mTitle = nullptr;
		ID3D11ShaderResourceView* g_mTitleShine = nullptr;  // the title's lit faces, swept across it (tools/menutitle.py)

		float g_pressT = -10, g_pressY = 0;  // the main menu entry last pressed (its flare)
		// Skyrim's question box on the main menu (Start a new game?): where it sits on screen, from its own bounds
		bool MenuQuestionBounds(ImVec2 a_size, ImVec4& a_out)
		{
			auto* ui = RE::UI::GetSingleton();
			auto  menu = ui ? ui->GetMenu(RE::MainMenu::MENU_NAME) : nullptr;
			RE::GFxMovieView* mv = menu ? menu->uiMovie.get() : nullptr;
			RE::GFxValue      conf, root;
			if (!mv || !mv->GetVariable(&conf, "_root.MenuHolder.Menu_mc.ConfirmPanel_mc") || !conf.IsDisplayObject() || !mv->GetVariable(&root, "_root")) {
				return false;
			}
			RE::GFxValue::DisplayInfo ci;
			conf.GetDisplayInfo(&ci);
			if (!ci.GetVisible() || ci.GetAlpha() <= 20.0) {
				return false;
			}
			// the union of its visible parts (the panel itself also holds a full-height backdrop we don't want)
			float x0 = 1e9f, y0 = 1e9f, x1 = -1e9f, y1 = -1e9f;
			static bool listed = false;
			conf.VisitMembers([&](const char* a_name, const RE::GFxValue& a_val) {
				if (!a_val.IsDisplayObject()) {
					return;
				}
				RE::GFxValue::DisplayInfo di;
				const_cast<RE::GFxValue&>(a_val).GetDisplayInfo(&di);
				RE::GFxValue b;
				if (!di.GetVisible() || di.GetAlpha() < 10.0 || !const_cast<RE::GFxValue&>(a_val).Invoke("getBounds", &b, &root, 1) || !b.IsObject()) {
					return;
				}
				auto num = [&](const char* n) { RE::GFxValue v; return b.GetMember(n, &v) && v.IsNumber() ? static_cast<float>(v.GetNumber()) : 0.0f; };
				const float bx0 = num("xMin"), bx1 = num("xMax"), by0 = num("yMin"), by1 = num("yMax");
				if (!listed) {
					logger::info("menu: question part '{}' ({:.0f},{:.0f})-({:.0f},{:.0f})", a_name, bx0, by0, bx1, by1);
				}
				if (by1 - by0 > 400 || bx1 <= bx0) {
					return;  // the full-height backdrop
				}
				x0 = std::min(x0, bx0), y0 = std::min(y0, by0), x1 = std::max(x1, bx1), y1 = std::max(y1, by1);
			});
			listed = true;
			const auto vis = mv->GetVisibleFrameRect();
			RE::GViewport vp;
			mv->GetViewport(&vp);
			const float vw = vp.width > 0 ? static_cast<float>(vp.width) : a_size.x, vh = vp.height > 0 ? static_cast<float>(vp.height) : a_size.y;
			const float sx = vw / std::max(1.0f, vis.right - vis.left), sy = vh / std::max(1.0f, vis.bottom - vis.top);
			a_out = { vp.left + (x0 - vis.left) * sx, vp.top + (y0 - vis.top) * sy, vp.left + (x1 - vis.left) * sx, vp.top + (y1 - vis.top) * sy };
			static int said = 0;
			if (said++ < 2) {
				logger::info("menu: question box bounds ({:.0f},{:.0f})-({:.0f},{:.0f}) stage, ({:.0f},{:.0f})-({:.0f},{:.0f}) screen", x0, y0, x1, y1, a_out.x, a_out.y, a_out.z, a_out.w);
			}
			return x1 > x0 && y1 > y0;
		}

		// Skyrim's own question box on the main menu (Continue? Start a new game?) is up
		bool MenuQuestionUp()
		{
			auto* ui = RE::UI::GetSingleton();
			auto  menu = ui ? ui->GetMenu(RE::MainMenu::MENU_NAME) : nullptr;
			RE::GFxMovieView* mv = menu ? menu->uiMovie.get() : nullptr;
			RE::GFxValue      conf;
			if (!mv || !mv->GetVariable(&conf, "_root.MenuHolder.Menu_mc.ConfirmPanel_mc") || !conf.IsDisplayObject()) {
				return false;
			}
			RE::GFxValue::DisplayInfo ci;
			conf.GetDisplayInfo(&ci);
			return ci.GetVisible() && ci.GetAlpha() > 20.0;
		}

		// ---- the main menu's Load (Noah: Skyrim's own list was cut off - ours shows every save, in our style)
		struct SaveRow
		{
			std::string   file, name, place, played, date, race;
			int           level = 0;
			bool          autosave = false;
			std::uint64_t when = 0;
		};
		std::mutex           g_saveLock;
		std::vector<SaveRow> g_saves;
		std::atomic<bool>    g_savesReady{ false };
		void RequestSaves()
		{
			g_savesReady = false;
			Tasks::Add([] {
				std::vector<SaveRow> out;
				if (auto* sl = RE::BGSSaveLoadManager::GetSingleton()) {
					sl->PopulateSaveList();
					for (auto* e : sl->saveGameList) {
						if (!e) continue;
						if (!e->loaded) e->PopulateFileEntryData();
						SaveRow r;
						r.file = e->fileName.c_str() ? e->fileName.c_str() : "";
						if (r.file.empty()) continue;
						r.name = e->characterName.c_str() ? e->characterName.c_str() : "";
						r.place = e->currentLocation.c_str() ? e->currentLocation.c_str() : "";
						r.played = e->playTime.c_str() ? e->playTime.c_str() : "";
						r.level = static_cast<int>(e->characterLevel);
						r.race = e->characterRace.c_str() ? e->characterRace.c_str() : "";
						r.autosave = e->saveType.any(RE::BGSSaveLoadFileEntry::SaveType::kAutosave, RE::BGSSaveLoadFileEntry::SaveType::kQuicksave) ||
						             r.file.rfind("Autosave", 0) == 0 || r.file.rfind("Quicksave", 0) == 0;
						const auto& ft = e->fileTime;
						r.when = (static_cast<std::uint64_t>(ft.hi) << 32) | ft.lo;
						if (r.when > 116444736000000000ull) {
							const std::time_t t = static_cast<std::time_t>((r.when - 116444736000000000ull) / 10000000ull);
							std::tm lt{};
							localtime_s(&lt, &t);
							char buf[64];
							std::strftime(buf, sizeof(buf), "%b %d, %Y  %I:%M %p", &lt);
							r.date = buf;
						}
						out.push_back(std::move(r));
					}
				}
				std::sort(out.begin(), out.end(), [](const SaveRow& a, const SaveRow& b) { return a.when > b.when; });
				logger::info("menu: {} saves listed for our Load", out.size());
				std::scoped_lock l(g_saveLock);
				g_saves = std::move(out);
				g_savesReady = true;
			});
		}
		void LoadSave(const std::string& a_file)
		{
			Audio::Ui(gen::Sound::sx_menu_save_load);   // (his Sounds tab: a save loading)
			logger::info("menu: loading '{}'", a_file);
			Tasks::Add([a_file] {
				if (auto* sl = RE::BGSSaveLoadManager::GetSingleton()) sl->Load(a_file.c_str(), false);   // (no missing-content box: it would sit under our menu)
			});
		}
		// the panel: every save, newest first - its character, level, where, when and how long played; scrolls with the
		// wheel, the d-pad / arrows; click or A / Enter loads it, B / Esc (or Back) returns. Returns false to go back.
		bool LoadPanel(ImDrawList* fg, ImVec2 size, float k, float now, ImVec2 cur, bool click, int moves, int accepts, int backs, int wheel, float dt)
		{
			static int   sel = 0;
			static float scroll = 0;
			static bool  loading = false;
			static ImVec2 lastCur{ -1, -1 };
			static bool  mouseOn = true;
			const float right = size.x - 90 * k, left = right - 760 * k;
			const float top = size.y * 0.17f, bottom = size.y * 0.86f;
			Txt(fg, g_title, 26 * k, { right - Measure(g_title, 26 * k, "LOAD").x, top - 56 * k }, kGold, "LOAD", 2 * k, IM_COL32(255, 160, 60, 255));
			// the panel
			Panel(fg, { left, top }, { right, bottom }, k, 0.92f);
			if (!g_savesReady) {
				TxtC(fg, g_body, 20 * k, (left + right) * 0.5f, (top + bottom) * 0.5f - 10 * k, IM_COL32(200, 194, 180, 220), "Reading your saves...");
			}
			std::vector<SaveRow> saves;
			{
				std::scoped_lock l(g_saveLock);
				saves = g_saves;
			}
			const int   n = g_savesReady ? static_cast<int>(saves.size()) : 0;
			const float rowH = 74 * k, listTop = top + 18 * k, listBot = bottom - 70 * k;
			const int   fits = std::max(1, static_cast<int>((listBot - listTop) / rowH));
			if (std::abs(cur.x - lastCur.x) + std::abs(cur.y - lastCur.y) > 3.0f) mouseOn = true;
			lastCur = cur;
			if (moves || accepts) mouseOn = moves ? false : mouseOn;
			if (n > 0) {
				sel = std::clamp(sel + moves + wheel, 0, n - 1);
			}
			if (g_savesReady && n == 0) {
				TxtC(fg, g_body, 20 * k, (left + right) * 0.5f, (top + bottom) * 0.5f - 10 * k, IM_COL32(200, 194, 180, 220), "No saves yet - start a New game");
			}
			// keep the chosen one in view (eased)
			const float maxScroll = std::max(0.0f, static_cast<float>(n - fits));
			float want = std::clamp(scroll, static_cast<float>(sel - fits + 1), static_cast<float>(sel));
			want = std::clamp(want, 0.0f, maxScroll);
			scroll += (want - scroll) * std::min(1.0f, dt * 14.0f);
			int hovered = -1;
			fg->PushClipRect({ left, listTop - 2 * k }, { right, listBot + 2 * k }, true);
			for (int i = std::max(0, static_cast<int>(scroll) - 1); i < std::min(n, static_cast<int>(scroll) + fits + 2); ++i) {
				const auto&  r = saves[i];
				const float  y = listTop + (i - scroll) * rowH;
				const ImVec2 a{ left + 14 * k, y + 3 * k }, b{ right - 22 * k, y + rowH - 3 * k };
				const bool   over = cur.x >= a.x && cur.x <= b.x && cur.y >= a.y && cur.y <= b.y && cur.y >= listTop && cur.y <= listBot;
				if (over && mouseOn) hovered = i;
				const bool lit = i == sel;
				if (lit) {
					const float pl = 0.75f + 0.25f * std::sin(now * 3.0f);
					fg->AddRectFilledMultiColor(a, b, IM_COL32(255, 160, 60, static_cast<int>(70 * pl)), IM_COL32(120, 60, 20, 10), IM_COL32(120, 60, 20, 10), IM_COL32(255, 160, 60, static_cast<int>(70 * pl)));
					fg->AddRect(a, b, Fade(kGold, 0.8f), 2 * k, 0, 1.3f * k);
				} else {
					fg->AddLine({ a.x + 10 * k, b.y + 2 * k }, { b.x - 10 * k, b.y + 2 * k }, IM_COL32(200, 160, 92, 40), 1.0f * k);
				}
				const std::string nm = r.name.empty() ? std::string("Unknown") : r.name;
				Txt(fg, g_title, 22 * k, { a.x + 14 * k, a.y + 8 * k }, lit ? kParch : IM_COL32(220, 210, 190, 235), nm);
				std::string line = "Level " + std::to_string(r.level) + (r.place.empty() ? "" : "   -   " + r.place);
				Txt(fg, g_body, 16 * k, { a.x + 14 * k, a.y + 38 * k }, IM_COL32(190, 180, 160, 220), line);
				// right: when, how long played, and the kind of save
				const std::string tag = r.autosave ? "AUTOSAVE" : "SAVE";
				Txt(fg, g_body, 11 * k, { b.x - 12 * k - Measure(g_body, 11 * k, tag).x, a.y + 8 * k }, r.autosave ? IM_COL32(150, 170, 200, 200) : Fade(kGold, 0.8f), tag);
				Txt(fg, g_num, 15 * k, { b.x - 12 * k - Measure(g_num, 15 * k, r.date).x, a.y + 24 * k }, IM_COL32(220, 200, 160, 230), r.date);
				if (!r.played.empty()) {
					const std::string pt = "Played " + r.played;
					Txt(fg, g_body, 14 * k, { b.x - 12 * k - Measure(g_body, 14 * k, pt).x, a.y + 44 * k }, IM_COL32(170, 162, 145, 210), pt);
				}
			}
			fg->PopClipRect();
			if (hovered >= 0) sel = hovered;
			// the scroll bar
			if (n > fits) {
				const float th = (listBot - listTop) * fits / n, ty = listTop + (listBot - listTop - th) * (scroll / std::max(1.0f, maxScroll));
				fg->AddRectFilled({ right - 14 * k, listTop }, { right - 9 * k, listBot }, IM_COL32(40, 34, 28, 160), 3 * k);
				fg->AddRectFilled({ right - 14 * k, ty }, { right - 9 * k, ty + th }, Fade(kGold, 0.8f), 3 * k);
				const std::string cnt = std::to_string(sel + 1) + " / " + std::to_string(n);
				Txt(fg, g_num, 14 * k, { left + 18 * k, bottom - 54 * k }, kGoldDim, cnt);
			}
			// the keys, and Back
			const std::string hint = g_padLast ? "A  Load      B  Back      D-pad  Choose" : "Click or Enter to load      Esc to go back      Wheel / arrows to choose";
			Txt(fg, g_body, 15 * k, { left + 18 * k + (n > fits ? 90 * k : 0.0f), bottom - 50 * k }, IM_COL32(190, 182, 166, 220), hint);
			const bool back = Button(fg, { right - 170 * k, bottom - 60 * k }, { right - 22 * k, bottom - 18 * k }, "Back", cur, click, k);
			if (back || backs > 0) {
				return false;
			}
			if (!loading && n > 0 && ((click && hovered >= 0) || accepts > 0)) {
				loading = true;
				LoadSave(saves[sel].file);
			}
			if (loading) {
				TxtC(fg, g_title, 22 * k, (left + right) * 0.5f, bottom + 14 * k, kGold, "Loading...");
			}
			return true;
		}

		// (Noah, Nov 27 test: "it goes to our old menu instead of the new one we built, for the new menu I want to add an embers particle
		// effect so it's not just a plain picture") the Ember Tally main menu as the workshop shows it: the Alduin painting (the launch's own)
		// over the whole screen, breathing in slowly; embers rising off the bottom on the night's wind - glowing, flickering, cooling as they
		// climb; the title in spaced capitals with its ember glow and the thin orange line under it. Skyrim's own words (Edge UI's) stand
		// over it as before.
		// (Noah, Dec 3: "add a zoom in and zoom out effect that moves slowly on the loading screen when first launching the game and on
		// the menu screen, as well as when loading into a new game or loading a save ... I just want a little bit more movement in the
		// background") the Alduin painting's one slow movement, shared by the launch's screen, the main menu and the loading screens,
		// on one clock so it carries on unbroken from one to the next: it breathes in and out (about 4% to 13% in, once every 36 s)
		// and drifts a little across and up and down on slower, different beats, never showing past its edges
		void PaintingWindow(float& a_u0, float& a_u1, float& a_v0, float& a_v1)
		{
			static const auto t0 = std::chrono::steady_clock::now();
			const float t = std::chrono::duration<float>(std::chrono::steady_clock::now() - t0).count();
			constexpr float kTau = 6.2831853f;
			const float z = 0.085f + 0.045f * std::sin(t * kTau / 36.0f - 1.5708f);   // (starts at its widest, then in)
			const float w = a_u1 - a_u0, h = a_v1 - a_v0, du = w * z * 0.5f, dv = h * z * 0.5f;
			const float px = du * 0.7f * std::sin(t * kTau / 53.0f), py = dv * 0.6f * std::sin(t * kTau / 67.0f + 1.1f);
			a_u0 += du + px, a_u1 -= du - px, a_v0 += dv + py, a_v1 -= dv - py;
		}
		// (Noah, Dec 19: "Splitting it into different layers with animations sounds awesome" - his ElevenLabs picture of our cursed Echo
		// Altar on its rise, the Throat and the dragon's echo behind; his picks: "Aurora + dragon, Fog + snow, Altar alive", "Title top,
		// words left") the new main menu: the picture drawn as a mesh bent by its own depth (tools/menuscene2.py) so the near rocks and dead
		// lean further than the mountains as the cursor moves; the aurora's folds ripple and breathe, the dragon in the clouds drifts and
		// swells, the six rune stones bob, sway and turn, the altar's runes pulse, fog rolls along the slope and snow falls.
		bool g_menu2 = false;
		void MenuScene2(ImDrawList* fg, ImVec2 size, float now, float dt, float fade)
		{
			static ID3D11ShaderResourceView *base = nullptr, *aur = nullptr, *rune = nullptr, *stone = nullptr, *fogTex = nullptr, *runeGlow = nullptr, *stoneGlow = nullptr;
			static bool tried = false;
			if (!tried && g_device) {
				tried = true;
				for (auto [f, t] : { std::pair{ L"menu2_base.jpg", &base }, { L"menu2_aurora.png", &aur }, { L"menu2_runes.png", &rune }, { L"menu2_stones.png", &stone }, { L"menu2_fog.png", &fogTex }, { L"menu2_title2.png", &g_m2Title }, { L"menu2_title2_glow.png", &g_m2TitleGlow }, { L"menu2_plaque.png", &g_m2Plaque }, { L"menu2_plaque_glow.png", &g_m2PlaqueGlow }, { L"menu2_logo.png", &g_m2Logo }, { L"menu2_logo_glow.png", &g_m2LogoGlow }, { L"menu2_logo_runes.png", &g_m2LogoRunes }, { L"menu2_logo_eyes.png", &g_m2LogoEyes }, { L"menu2_plate.png", &g_m2Plate }, { L"menu2_plate_glow.png", &g_m2PlateGlow }, { L"menu2_panel.png", &g_m2Panel }, { L"menu2_panel_glow.png", &g_m2PanelGlow }, { L"menu2_runes_glow.png", &runeGlow }, { L"menu2_stones_glow.png", &stoneGlow } })
					DirectX::CreateWICTextureFromFile(g_device, g_context, (std::wstring(L"Data\\Interface\\CurseOfAlduin\\") + f).c_str(), nullptr, t);
				g_m2Fog = fogTex;   // (the title's mist shares the ground fog's wisps)
				logger::info("hud: the new main menu (his altar picture) - base {} aurora {} runes {} stones {}", base != nullptr, aur != nullptr, rune != nullptr, stone != nullptr);
			}
			g_menu2 = base != nullptr;
			if (!g_menu2) return;
			const float W = size.x, H = size.y;
			constexpr float kPW = 2560.0f, kPH = 1440.0f, kTau = 6.2831853f;
			// the cursor leans the scene a little; it drifts on its own too
			static ImVec2 lean{ 0, 0 };
			const ImVec2 cur = Cursor(size);
			const ImVec2 want = cur.x >= 0 ? ImVec2{ std::clamp(cur.x / W - 0.5f, -0.5f, 0.5f), std::clamp(cur.y / H - 0.5f, -0.5f, 0.5f) } : ImVec2{ 0, 0 };
			lean.x += (want.x - lean.x) * std::min(1.0f, dt * 1.2f), lean.y += (want.y - lean.y) * std::min(1.0f, dt * 1.2f);
			const ImVec2 drift{ std::sin(now * kTau / 53.0f) * 0.35f, std::sin(now * kTau / 67.0f + 1.1f) * 0.3f };
			const float S = std::max(W / kPW, H / kPH) * (1.06f + 0.02f * std::sin(now * kTau / 36.0f - 1.5708f));   // (covers the screen; breathes in and out)
			auto depthAt = [&](float px, float py) {
				const float gx = std::clamp(px / kPW * menu2::kGW, 0.0f, static_cast<float>(menu2::kGW)), gy = std::clamp(py / kPH * menu2::kGH, 0.0f, static_cast<float>(menu2::kGH));
				return menu2::kDepth[static_cast<int>(gy + 0.5f) * (menu2::kGW + 1) + static_cast<int>(gx + 0.5f)] / 255.0f;
			};
			auto map = [&](float px, float py, float d) {
				const float k = 0.12f + 0.88f * d;
				return ImVec2{ W * 0.5f + (px - kPW * 0.5f) * S - (lean.x * 0.9f + drift.x) * W * 0.011f * k, H * 0.5f + (py - kPH * 0.5f) * S - (lean.y * 0.9f + drift.y) * H * 0.008f * k };
			};
			constexpr int GW = menu2::kGW, GH = menu2::kGH;
			static std::vector<ImVec2> P((GW + 1) * (GH + 1));
			const float dcx = menu2::kDragon[0], dcy = menu2::kDragon[1], drx = menu2::kDragon[2], dry = menu2::kDragon[3];
			for (int j = 0; j <= GH; ++j)
				for (int i = 0; i <= GW; ++i) {
					const int   n = j * (GW + 1) + i;
					float px = kPW * i / GW, py = kPH * j / GH;
					const float d = menu2::kDepth[n] / 255.0f, w = menu2::kAurora[n] / 255.0f;
					// the aurora's folds lifted on slow waves along its length
					py += (std::sin(now * 0.31f + px * 0.0042f) * 8.0f + std::sin(now * 0.73f - px * 0.011f) * 3.5f) * w;
					px += std::sin(now * 0.17f + py * 0.01f) * 3.0f * w;
					// the dragon in the clouds: drifting and swelling as if it breathed
					if (const float e = 1.0f - ((px - dcx) / drx) * ((px - dcx) / drx) - ((py - dcy) / dry) * ((py - dcy) / dry); e > 0.0f) {
						const float sm = e * e * (3.0f - 2.0f * e), br = 0.016f * std::sin(now * 0.42f);
						px += ((px - dcx) * br + std::sin(now * 0.13f) * 9.0f) * sm;
						py += ((py - dcy) * br + std::sin(now * 0.21f + 0.6f) * 5.0f) * sm;
					}
					P[n] = map(px, py, d);
				}
			auto mesh = [&](ID3D11ShaderResourceView* t, int j0, int j1, int i0, int i1, auto&& alphaAt) {
				const auto tex = ImTextureID(reinterpret_cast<std::uintptr_t>(t));
				for (int j = std::max(0, j0); j < std::min(GH, j1); ++j)
					for (int i = std::max(0, i0); i < std::min(GW, i1); ++i) {
						const int a = j * (GW + 1) + i, b = a + 1, c = a + GW + 2, e = a + GW + 1;
						const float al[4] = { alphaAt(i, j), alphaAt(i + 1, j), alphaAt(i + 1, j + 1), alphaAt(i, j + 1) };
						if (al[0] + al[1] + al[2] + al[3] <= 0.004f) continue;
						const int v0 = fg->VtxBuffer.Size;
						fg->AddImageQuad(tex, P[a], P[b], P[c], P[e], { static_cast<float>(i) / GW, static_cast<float>(j) / GH }, { static_cast<float>(i + 1) / GW, static_cast<float>(j) / GH },
							{ static_cast<float>(i + 1) / GW, static_cast<float>(j + 1) / GH }, { static_cast<float>(i) / GW, static_cast<float>(j + 1) / GH }, IM_COL32_WHITE);
						for (int q = 0; q < 4 && v0 + q < fg->VtxBuffer.Size; ++q)
							fg->VtxBuffer[v0 + q].col = IM_COL32(255, 255, 255, static_cast<int>(std::clamp(al[q], 0.0f, 1.0f) * 255.0f));
					}
			};
			mesh(base, 0, GH, 0, GW, [&](int, int) { return fade; });
			// the aurora's own light again on top: its folds brightening and dimming along their length
			if (aur) mesh(aur, 0, GH * 6 / 10, 0, GW, [&](int i, int) {
				const float x = kPW * i / GW;
				return fade * (0.25f + 0.55f * (0.5f + 0.5f * std::sin(now * 0.45f + x * 0.0027f) * std::sin(now * 0.19f - x * 0.0013f + 1.0f)));
			});
			// the altar's runes: a slow pulse, a brighter wave running round the circle now and then
			if (rune) {
				const int i0 = static_cast<int>(menu2::kAltar[0] / kPW * GW) - 1, i1 = static_cast<int>(menu2::kAltar[2] / kPW * GW) + 2;
				const int j0 = static_cast<int>(menu2::kAltar[1] / kPH * GH) - 1, j1 = static_cast<int>(menu2::kAltar[3] / kPH * GH) + 2;
				const float pulse = 0.5f + 0.5f * std::sin(now * 2.4f);   // (Noah, Dec 19: "make the green on the alter in the background pulse and glow a little bit")
				mesh(rune, j0, j1, i0, i1, [&](int i, int) {
					const float x = kPW * i / GW;
					return fade * (0.25f + 0.55f * pulse + 0.25f * std::max(0.0f, std::sin(now * 0.8f - x * 0.012f)));
				});
				// its light spilling round the runes, laid on as light and breathing with them
				if (runeGlow) {
					fg->AddCallback(AddOn, nullptr);
					mesh(runeGlow, j0 - 2, j1 + 2, i0 - 2, i1 + 2, [&](int, int) { return fade * (0.15f + 0.6f * pulse * pulse); });
					fg->AddCallback(ImDrawCallback_ResetRenderState, nullptr);
				}
			}
			// the six rune stones: each bobbing, swaying and slowly turning (narrowing and widening as it spins)
			if (stone) {
				const auto tex = ImTextureID(reinterpret_cast<std::uintptr_t>(stone));
				int idx = 0;
				for (const auto& st : menu2::kStones) {
					if (!st.moves) { ++idx; continue; }
					const float ph = idx * 1.7f;
					const float hw = st.hw + 24.0f, hh = st.hh + 24.0f;
					// (Noah, Dec 20: "All 5 move, I fix smearing") each lifts up to 7 px off its pillar and settles back - never sinks into it
					const float bob = -3.5f * (1.0f - std::cos(now * 0.9f + ph)), rot = 0.05f * std::sin(now * 0.55f + ph), turn = 0.88f + 0.12f * std::cos(now * 0.6f + ph);
					const float d = depthAt(st.cx, st.cy + st.hh);
					const ImVec2 c = map(st.cx, st.cy + bob, d);
					const float cs = std::cos(rot), sn = std::sin(rot);
					auto Q = [&](float x, float y) { x *= turn * S, y *= S; return ImVec2{ c.x + x * cs - y * sn, c.y + x * sn + y * cs }; };
					const ImVec2 u0{ (st.cx - hw) / kPW, (st.cy - hh) / kPH }, u1{ (st.cx + hw) / kPW, (st.cy + hh) / kPH };
					fg->AddImageQuad(tex, Q(-hw, -hh), Q(hw, -hh), Q(hw, hh), Q(-hw, hh), u0, { u1.x, u0.y }, u1, { u0.x, u1.y }, IM_COL32(255, 255, 255, static_cast<int>(255 * fade)));
					if (stoneGlow) {   // (its runes pulse with the altar's, carried with the stone)
						const float pl = 0.5f + 0.5f * std::sin(now * 2.4f);
						fg->AddCallback(AddOn, nullptr);
						fg->AddImageQuad(ImTextureID(reinterpret_cast<std::uintptr_t>(stoneGlow)), Q(-hw, -hh), Q(hw, -hh), Q(hw, hh), Q(-hw, hh), u0, { u1.x, u0.y }, u1, { u0.x, u1.y }, IM_COL32(255, 255, 255, static_cast<int>(255 * fade * (0.15f + 0.6f * pl * pl))));
						fg->AddCallback(ImDrawCallback_ResetRenderState, nullptr);
					}
					++idx;
				}
			}
			// (Noah, Dec 19: "The fog layers need to blend to the landscape and the dark area on the left side better so it doesn't just look like
			// 3 lines of fog") the fog is one sheet laid over the picture's own grid (it leans with the ground), two seamless layers of flat
			// wisps drifting opposite ways; how thick it lies is a field - a thin veil over the far valleys thickening into the banks below
			// the altar, its top edge rolling along the land, thinner over the altar's platform - so there is no band and no edge anywhere
			if (fogTex) {
				const auto tex = ImTextureID(reinterpret_cast<std::uintptr_t>(fogTex));
				auto sstep = [](float e0, float e1, float x) { const float t = std::clamp((x - e0) / (e1 - e0), 0.0f, 1.0f); return t * t * (3.0f - 2.0f * t); };
				auto thick = [&](float px, float py) {
					const float top = 900.0f + 70.0f * std::sin(px * 0.0021f + now * 0.05f) + 45.0f * std::sin(px * 0.0057f - now * 0.08f + 1.3f);
					float d = (0.25f * sstep(620.0f, 880.0f, py) + 0.75f * sstep(top, top + 300.0f, py)) * (1.0f - 0.7f * sstep(1060.0f, 1380.0f, py));   // (Dec 20 picture: the near ground and its draugr left clear)
					const float ax = std::max(sstep(menu2::kAltar[0] - 120.0f, menu2::kAltar[0] + 120.0f, px) * (1.0f - sstep(menu2::kAltar[2] - 120.0f, menu2::kAltar[2] + 120.0f, px)), 0.0f);
					const float ay = 1.0f - sstep(menu2::kAltar[3] - 60.0f, menu2::kAltar[3] + 140.0f, py);
					return d * (1.0f - 0.55f * ax * ay);
				};
				const int j0 = static_cast<int>(600.0f / kPH * GH);
				for (int k = 0; k < 2; ++k) {
					const float tw = k ? 900.0f : 1400.0f, th = tw * 0.5f, al = k ? 0.34f : 0.46f;
					const float u0 = k ? 0.37f - now * 0.0045f : now * 0.006f, v0 = k ? 0.2f + 0.02f * std::sin(now * 0.07f) : 0.01f * std::sin(now * 0.05f);
					for (int j = j0; j < GH; ++j)
						for (int i = 0; i < GW; ++i) {
							const int a = j * (GW + 1) + i, b = a + 1, c = a + GW + 2, e = a + GW + 1;
							const int ii[4] = { i, i + 1, i + 1, i }, jj[4] = { j, j, j + 1, j + 1 };
							float av[4]; ImVec2 uv[4]; float sum = 0;
							for (int q = 0; q < 4; ++q) {
								const float px = kPW * ii[q] / GW, py = kPH * jj[q] / GH;
								av[q] = thick(px, py) * al * fade, sum += av[q];
								uv[q] = { px / tw + u0, py / th + v0 };
							}
							if (sum <= 0.004f) continue;
							const int vb = fg->VtxBuffer.Size;
							fg->AddImageQuad(tex, P[a], P[b], P[c], P[e], uv[0], uv[1], uv[2], uv[3], IM_COL32_WHITE);
							for (int q = 0; q < 4 && vb + q < fg->VtxBuffer.Size; ++q) {
								const float py = kPH * jj[q] / GH, f = std::clamp((py - 700.0f) / 740.0f, 0.0f, 1.0f);   // (paler far off, cooler and darker near)
								fg->VtxBuffer[vb + q].col = IM_COL32(static_cast<int>(165 - 40 * f), static_cast<int>(178 - 40 * f), static_cast<int>(190 - 36 * f), static_cast<int>(std::clamp(av[q], 0.0f, 1.0f) * 255.0f));
							}
						}
				}
			}
			// snow: fine flakes falling at three depths, swaying on the wind - (Noah, Dec 19: "make the snow flakes falling more fine particles instead
			// of a blur") each a tiny soft dot with a faint halo, twinkling a little as it turns, no streak
			{
				struct Flake { float x, y, vx, vy, ph, depth; };
				static std::vector<Flake> fl;
				static std::mt19937 rng{ 1219 };
				std::uniform_real_distribution<float> U(0, 1);
				auto born = [&](Flake& f, bool a_first) {
					const float r = U(rng);
					f.depth = r < 0.55f ? 0.0f : r < 0.88f ? 0.5f : 1.0f;
					f.x = U(rng) * 1.2f - 0.1f, f.y = a_first ? U(rng) : -0.03f - 0.05f * U(rng);
					f.vy = (0.025f + 0.03f * U(rng)) * (0.6f + 0.9f * f.depth), f.vx = 0.006f + 0.01f * U(rng), f.ph = U(rng) * 6.2832f;
				};
				if (fl.empty()) { fl.resize(500); for (auto& f : fl) born(f, true); }
				const float step = std::min(dt, 0.05f), u = std::min(W, H * 16.0f / 9.0f) / 1920.0f;
				for (auto& f : fl) {
					f.x += (f.vx + std::sin(now * 0.7f + f.ph + f.y * 6.0f) * 0.012f) * step, f.y += f.vy * step;
					if (f.y > 1.04f || f.x > 1.12f || f.x < -0.12f) { born(f, false); continue; }
					const float a = fade * (0.35f + 0.5f * f.depth) * std::clamp(f.y * 20.0f, 0.0f, 1.0f);
					const ImVec2 p{ f.x * W, f.y * H };
					const float r = (0.55f + 0.9f * f.depth) * u, tw = 0.8f + 0.2f * std::sin(now * 3.0f + f.ph * 7.0f);
					fg->AddCircleFilled(p, r * 2.4f, IM_COL32(225, 235, 245, static_cast<int>(40 * a * tw)), 8);
					fg->AddCircleFilled(p, r, IM_COL32(240, 245, 250, static_cast<int>(235 * a * tw)), 8);
				}
			}
			// the edges darkened (cool night), the left deeper behind the menu's words, the sky under the title a little darker
			const ImU32 clr = IM_COL32(4, 7, 10, 0), dk = IM_COL32(4, 7, 10, 150), dkL = IM_COL32(4, 7, 10, 205);
			fg->AddRectFilledMultiColor({ 0, 0 }, { W * 0.42f, H }, dkL, clr, clr, dkL);
			fg->AddRectFilledMultiColor({ W * 0.85f, 0 }, size, clr, dk, dk, clr);
			fg->AddRectFilledMultiColor({ 0, 0 }, { W, H * 0.22f }, dk, dk, clr, clr);
			fg->AddRectFilledMultiColor({ 0, H * 0.82f }, size, clr, clr, dk, dk);
		}
		float g_tmPageA = 0.0f;   // a page over the menu's words (Load, Settings): the title gives way to it
		constexpr float kTallyTitleGap = 3.45f;   // (the title's orange line, in u under its top: clear of the letters)
		void TallyMenuScene(ImDrawList* fg, ImVec2 size, float now, float dt, float fade, float openT)
		{
			static ID3D11ShaderResourceView* pic = nullptr;
			static ImVec2 picSize{ 2048, 2048 };
			static bool tried = false;
			if (!tried && g_device) {
				tried = true;
				ID3D11Resource* res = nullptr;
				if (SUCCEEDED(DirectX::CreateWICTextureFromFile(g_device, g_context, L"Data\\Interface\\CurseOfAlduin\\menu2_base.jpg", &res, &pic)) && res) {   // (Dec 20: the new menu picture, not Lore-Based's)
					if (ID3D11Texture2D* tex = nullptr; SUCCEEDED(res->QueryInterface(__uuidof(ID3D11Texture2D), reinterpret_cast<void**>(&tex))) && tex) {
						D3D11_TEXTURE2D_DESC td{};
						tex->GetDesc(&td);
						picSize = { static_cast<float>(td.Width), static_cast<float>(td.Height) };
						tex->Release();
					}
				}
				if (res) res->Release();
				logger::info("hud: the Ember Tally main menu - painting {}", pic != nullptr);
			}
			const float W = size.x, H = size.y, u = TU(size);
			fg->AddRectFilled({ 0, 0 }, size, IM_COL32(0, 0, 0, 255));
			MenuScene2(fg, size, now, dt, fade);
			if (!g_menu2 && pic) {   // (the painting is the middle 2048 x 1152 of its texture, cropped to the screen's shape - never letterboxed)
				const float v0 = 0.0f, v1 = 1.0f, picAsp = picSize.x / (picSize.y * (v1 - v0)), asp = W / H;
				float u0 = 0, u1 = 1, a0 = v0, a1 = v1;
				if (asp > picAsp) { const float keep = (v1 - v0) * picAsp / asp; a0 = (v0 + v1 - keep) * 0.5f, a1 = a0 + keep; }
				else { const float keep = asp / picAsp; u0 = (1 - keep) * 0.5f, u1 = u0 + keep; }
				PaintingWindow(u0, u1, a0, a1);
				fg->AddImage(ImTextureID(reinterpret_cast<std::uintptr_t>(pic)), { 0, 0 }, size, { u0, a0 }, { u1, a1 }, IM_COL32(255, 255, 255, static_cast<int>(255 * fade)));
			}
			// the warm dark at the foot the embers rise out of, and the vignette (the old painting's; the new scene has its own)
			if (!g_menu2) {
			const ImU32 clear = IM_COL32(6, 3, 2, 0), dark = IM_COL32(6, 3, 2, 160), deep = IM_COL32(10, 4, 2, 215);
			fg->AddRectFilledMultiColor({ 0, 0 }, { W * 0.2f, H }, dark, clear, clear, dark);
			fg->AddRectFilledMultiColor({ W * 0.8f, 0 }, size, clear, dark, dark, clear);
			fg->AddRectFilledMultiColor({ 0, 0 }, { W, H * 0.2f }, dark, dark, clear, clear);
			fg->AddRectFilledMultiColor({ 0, H * 0.6f }, size, clear, clear, deep, deep);
			{   // a low ember glow along the ground, breathing
				const float br = 0.75f + 0.25f * std::sin(now * 0.9f);
				fg->AddRectFilledMultiColor({ 0, H * 0.82f }, size, IM_COL32(255, 96, 30, 0), IM_COL32(255, 96, 30, 0), IM_COL32(255, 90, 28, static_cast<int>(46 * br * fade)), IM_COL32(255, 90, 28, static_cast<int>(46 * br * fade)));
			}
			// (Noah, Nov 27: "I want the particle effects to be more dense realistic embers not blinking circles in different sizes") sparks
			// off a fire: each a short bright streak drawn along its flight (its motion blur), hot white-gold when born and cooling through
			// orange to a dull red as it climbs; carried up on the heat and slowing as it cools, pushed about by a turbulent wind - no
			// circles, no blinking (only the slight shimmer of a cooling spark). Three depths: far ones small, dim and slow; near ones
			// longer, quicker and a little softer.
			{
				struct Ember { float x, y, vx, vy, ph, depth, heat, life, age; };
				static std::vector<Ember> em;
				static std::mt19937 rng{ 1127 };
				std::uniform_real_distribution<float> U(0, 1);
				auto born = [&](Ember& e, bool a_first) {
					const float d = U(rng);
					e.depth = d < 0.55f ? 0.0f : d < 0.88f ? 0.5f : 1.0f;
					e.x = U(rng) * 1.2f - 0.1f, e.y = a_first ? U(rng) * 1.15f : 1.02f + 0.08f * U(rng);
					e.vy = (0.06f + 0.11f * U(rng)) * (0.7f + 0.6f * e.depth), e.vx = 0.01f + 0.035f * U(rng);
					e.ph = U(rng) * 6.2832f, e.heat = 0.65f + 0.35f * U(rng);
					e.life = 3.5f + 6.0f * U(rng), e.age = a_first ? U(rng) * e.life : 0.0f;
				};
				if (em.empty()) { em.resize(560); for (auto& e : em) born(e, true); }
				const float step = std::min(dt, 0.05f);
				for (auto& e : em) {
					e.age += step;
					// the wind: a slow gust from the left, and turbulence that curls each spark's path
					const float tx = std::sin(e.y * 9.0f + now * 1.3f + e.ph) * 0.06f + std::sin(e.x * 13.0f - now * 0.8f + e.ph * 2.0f) * 0.035f;
					const float ty = std::cos(e.x * 7.0f + now * 1.1f + e.ph) * 0.02f;
					e.vx += (tx + (0.02f + 0.012f * std::sin(now * 0.25f)) * 0.5f - e.vx * 0.5f) * step;
					e.vy = std::max(0.015f, e.vy * (1.0f - 0.07f * step) + ty * step);
					e.x += e.vx * step, e.y -= e.vy * step;
					if (e.age > e.life || e.y < -0.06f || e.x > 1.12f || e.x < -0.12f) { born(e, false); continue; }
					const float k = e.age / e.life;   // (0 born, 1 gone)
					const float in = std::clamp(e.age / 0.35f, 0.0f, 1.0f), out = 1.0f - std::clamp((k - 0.62f) / 0.38f, 0.0f, 1.0f);
					const float shimmer = 0.88f + 0.12f * std::sin(now * (11.0f + 6.0f * std::fmod(e.ph, 1.0f)) + e.ph * 7.0f);
					const float a = in * out * shimmer * fade * (0.55f + 0.45f * e.depth);
					if (a <= 0.01f) continue;
					// its colour: white-gold, orange, red as it cools
					const float t = std::clamp(e.heat * (1.0f - 0.8f * k), 0.0f, 1.0f);
					auto lerp = [](float p, float q, float f) { return p + (q - p) * f; };
					float R, G, B;
					if (t > 0.6f) { const float f = (t - 0.6f) / 0.4f; R = 255, G = lerp(150, 236, f), B = lerp(50, 190, f); }
					else if (t > 0.3f) { const float f = (t - 0.3f) / 0.3f; R = lerp(220, 255, f), G = lerp(70, 150, f), B = lerp(18, 50, f); }
					else { const float f = t / 0.3f; R = lerp(140, 220, f), G = lerp(28, 70, f), B = lerp(10, 18, f); }
					// the streak: along its flight, as long as it travels in ~1/25 s (the eye's blur), the head the brightest
					const ImVec2 head{ e.x * W, e.y * H };
					ImVec2 v{ e.vx * W, -e.vy * H };
					const float sp = std::sqrt(v.x * v.x + v.y * v.y);
					const float len = std::clamp(sp * 0.04f, 1.5f, 34.0f) * (0.6f + 0.6f * e.depth) * (u / 25.6f);
					if (sp > 0.01f) v = { v.x / sp, v.y / sp };
					const ImVec2 tail{ head.x - v.x * len, head.y - v.y * len };
					const float th = (0.55f + 0.9f * e.depth) * (u / 25.6f) * (1.0f - 0.35f * k) + 0.6f;
					fg->AddLine(tail, head, IM_COL32(static_cast<int>(R), static_cast<int>(G * 0.7f), static_cast<int>(B * 0.5f), static_cast<int>(40 * a)), th * 3.2f);
					fg->AddLine(tail, head, IM_COL32(static_cast<int>(R), static_cast<int>(G), static_cast<int>(B), static_cast<int>(170 * a)), th);
					fg->AddLine({ head.x - v.x * len * 0.3f, head.y - v.y * len * 0.3f }, head, IM_COL32(255, static_cast<int>(std::min(255.0f, G + 40)), static_cast<int>(std::min(255.0f, B + 60)), static_cast<int>(235 * a * t)), th * 0.8f);
				}
			}
			}   // (!g_menu2: the old painting's vignette, glow and embers)
			// the title: spaced capitals, ember-glowing, settling in; the thin orange line under it
			{
				const float in = std::clamp(openT / 1.6f, 0.0f, 1.0f) * (1.0f - g_tmPageA), ease = 1.0f - (1.0f - std::clamp(openT / 1.6f, 0.0f, 1.0f)) * (1.0f - std::clamp(openT / 1.6f, 0.0f, 1.0f));
				const float y = (g_menu2 ? H * 0.105f : H * 0.30f) + (1.0f - ease) * 1.2f * u;   // (Dec 19, "Title top, words left": the title in the sky)
				// (Dec 19, his picks "Cinzel", "Pale silver + curse green") the new scene's title: carved capitals in pale silver, a green glow
				ImFont* const tf = g_menu2 && g_cinzelB ? g_cinzelB : HFB();
				const ImU32 tInk = g_menu2 ? IM_COL32(214, 236, 222, 255) : kTInk, tAcc = g_menu2 ? IM_COL32(110, 240, 150, 255) : kTAcc;
				const int gr = g_menu2 ? 60 : 232, gg = g_menu2 ? 210 : 90, gb = g_menu2 ? 120 : 40;
				const float br = 0.85f + 0.15f * std::sin(now * 1.2f);
				// (Noah, Nov 27: "behind the curse of alduin text it looks blocky") its glow is a soft warm haze behind the words and a
				// thin halo close round them - no longer eight wide copies of the title
				if (!(g_menu2 && (g_m2Title || g_m2Logo))) {
					const float tw = TMeasure(tf, 3.4f * u, "THE CURSE OF ALDUIN", 0.28f).x;
					const float cy = y + 1.7f * u, hx = tw * 0.62f, hy = 3.2f * u;
					const ImU32 hz = IM_COL32(gr, gg, gb, static_cast<int>(52 * br * in)), clr = IM_COL32(gr, gg, gb, 0);
					fg->AddRectFilledMultiColor({ W * 0.5f - hx, cy - hy }, { W * 0.5f, cy }, clr, clr, hz, clr);
					fg->AddRectFilledMultiColor({ W * 0.5f, cy - hy }, { W * 0.5f + hx, cy }, clr, clr, clr, hz);
					fg->AddRectFilledMultiColor({ W * 0.5f - hx, cy }, { W * 0.5f, cy + hy }, clr, hz, clr, clr);
					fg->AddRectFilledMultiColor({ W * 0.5f, cy }, { W * 0.5f + hx, cy + hy }, hz, clr, clr, clr);
				}
				// (Noah, Dec 19: "make 'The Curse Of Alduin' text 3D that look like stone with cracks and a green pulsing glow in the cracks") the
				// title carved in stone (tools/titlestone.py: Cinzel Bold, bevelled, cut deep, cracked), its letters' ink the width the words
				// would have; the green light in its cracks laid on as light, pulsing slowly
				if (g_menu2 && g_m2Logo) {
					// (Noah, Dec 19: "a logo above the menu selections on the top left could look good", then "Make this my mods logo") his logo
					// (tools/menulogo.py: the stone dragon skull in its rune ring, stone wings) over the words at the top left, the green of its
					// cracks, runes and eyes laid on as light, pulsing with the altar's slow breath
					// (Dec 19: "make the logo smaller and centered with the menu buttons ... Also make the green eyes pulse green") centred over the
					// words' column (as wide as CO-OP PARTY); the cracks and runes breathe slowly, the eyes pulse on their own, quicker and brighter
					const float colW = g_cinzel ? TMeasure(g_cinzel, 1.3f * u, "CO-OP PARTY", 0.42f).x : W * 0.13f;
					const float lw = std::min(W * 0.19f, H * 0.34f), lh = lw * (933.0f / 1600.0f);
					const float lcx = W * 0.075f + colW * 0.5f;
					const ImVec2 l0{ lcx - lw * 0.5f, H * 0.36f - lh - H * 0.04f + (1.0f - ease) * 0.6f * u }, l1{ l0.x + lw, l0.y + lh };
					const float pulse = 0.5f + 0.5f * std::sin(now * 6.2831853f / 3.2f), g = (0.35f + 0.65f * pulse * pulse) * in;
					const float ep = 0.5f + 0.5f * std::sin(now * 6.2831853f / 1.6f), ge = (0.25f + 0.95f * ep * ep) * in;
					auto img = [&](ID3D11ShaderResourceView* t, float al) { if (t) fg->AddImage(ImTextureID(reinterpret_cast<std::uintptr_t>(t)), l0, l1, { 0, 0 }, { 1, 1 }, IM_COL32(255, 255, 255, static_cast<int>(255 * std::clamp(al, 0.0f, 1.0f)))); };
					img(g_m2Logo, in);
					fg->AddCallback(AddOn, nullptr);
					img(g_m2LogoGlow, g); img(g_m2LogoRunes, g); img(g_m2LogoEyes, ge);
					fg->AddCallback(ImDrawCallback_ResetRenderState, nullptr);
				} else if (g_menu2 && g_m2Title) {
					// (Noah, Dec 19: "I also want ... a background behind the text that matches my mods theme", his picks "B: two lines", "Smaller") his
					// stone plaque (tools/titleplaque.py: dragons at its ends, green-lit cracks) about 3/5 of the screen wide, and in its smooth band
					// the carved title on two lines - THE CURSE OF over a large ALDUIN (tools/titlestone.py TITLE_LAYOUT=two)
					constexpr float kPW_ = 3072, kPH_ = 840, kBx0 = 744, kBy0 = 276, kBx1 = 2328, kBy1 = 588;     // (the plaque and its band)
					constexpr float kIx0 = 92, kIx1 = 1800, kIy0 = 94, kIy1 = 557, kIW = 1899, kIH = 700;         // (the two-line title and its ink)
					const float pw = std::min(W * 0.60f, H * 1.07f), ps = pw / kPW_;
					const ImVec2 q0{ W * 0.5f - pw * 0.5f, y - H * 0.055f }, q1{ q0.x + pw, q0.y + kPH_ * ps };
					const float bx0 = q0.x + kBx0 * ps, by0 = q0.y + kBy0 * ps, bw = (kBx1 - kBx0) * ps, bh = (kBy1 - kBy0) * ps;
					const float sc = 0.86f * bh / (kIy1 - kIy0), tw = (kIx1 - kIx0) * sc;
					const ImVec2 p0{ bx0 + (bw - tw) * 0.5f - kIx0 * sc, by0 + (bh - (kIy1 - kIy0) * sc) * 0.5f - kIy0 * sc }, p1{ p0.x + kIW * sc, p0.y + kIH * sc };
					// (Noah, Dec 19, his picks "Darken the sky a little bit", "Mist round the letters") the sky behind the words a little darker, and
					// thin curse-green mist drifting slowly through them - a sheet behind the stone and a fainter one in front, fading out at its edges
					const float cx = W * 0.5f, cy = (q0.y + q1.y) * 0.5f, rx = pw * 0.62f, ry = (q1.y - q0.y) * 0.85f;
					{
						const ImU32 dk = IM_COL32(3, 6, 8, static_cast<int>(120 * in)), cl = IM_COL32(3, 6, 8, 0);
						fg->AddRectFilledMultiColor({ cx - rx, cy - ry }, { cx, cy }, cl, cl, dk, cl);
						fg->AddRectFilledMultiColor({ cx, cy - ry }, { cx + rx, cy }, cl, cl, cl, dk);
						fg->AddRectFilledMultiColor({ cx - rx, cy }, { cx, cy + ry }, cl, dk, cl, cl);
						fg->AddRectFilledMultiColor({ cx, cy }, { cx + rx, cy + ry }, dk, cl, cl, cl);
					}
					auto mist = [&](float a_alpha, float a_speed, float a_ph, float a_scale) {
						if (!g_m2Fog) return;
						const auto ft = ImTextureID(reinterpret_cast<std::uintptr_t>(g_m2Fog));
						constexpr int NX = 24, NY = 6;
						const float mw = rx * 1.05f, mh = ry * 0.85f;
						const float u0 = std::fmod(now * a_speed + a_ph, 1.0f), v0 = 0.25f * std::sin(now * 0.05f + a_ph);
						for (int j = 0; j < NY; ++j)
							for (int i = 0; i < NX; ++i) {
								ImVec2 P[4]; ImVec2 UV[4]; float A[4];
								const int ii[4] = { i, i + 1, i + 1, i }, jj[4] = { j, j, j + 1, j + 1 };
								for (int q = 0; q < 4; ++q) {
									const float fx = static_cast<float>(ii[q]) / NX * 2 - 1, fy = static_cast<float>(jj[q]) / NY * 2 - 1;
									P[q] = { cx + fx * mw, cy + fy * mh + std::sin(now * 0.4f + fx * 3.0f + a_ph) * 0.06f * mh };
									UV[q] = { (fx * mw) / (900.0f * ps * 1.4f * a_scale) + u0, (fy * mh) / (450.0f * ps * 1.4f * a_scale) + v0 };
									const float e = std::clamp(1.0f - (fx * fx + fy * fy * 1.6f), 0.0f, 1.0f);
									A[q] = e * e * a_alpha * in;
								}
								if (A[0] + A[1] + A[2] + A[3] < 0.003f) continue;
								const int vb = fg->VtxBuffer.Size;
								fg->AddImageQuad(ft, P[0], P[1], P[2], P[3], UV[0], UV[1], UV[2], UV[3], IM_COL32_WHITE);
								for (int q = 0; q < 4 && vb + q < fg->VtxBuffer.Size; ++q) fg->VtxBuffer[vb + q].col = IM_COL32(80, 190, 120, static_cast<int>(std::clamp(A[q], 0.0f, 1.0f) * 255));
							}
					};
					mist(0.42f, 0.006f, 0.0f, 1.0f);
					const float pulse = 0.5f + 0.5f * std::sin(now * 6.2831853f / 3.2f);
					const float g = (0.35f + 0.65f * pulse * pulse) * in;
					auto img = [&](ID3D11ShaderResourceView* t, ImVec2 a, ImVec2 b, float al) { if (t) fg->AddImage(ImTextureID(reinterpret_cast<std::uintptr_t>(t)), a, b, { 0, 0 }, { 1, 1 }, IM_COL32(255, 255, 255, static_cast<int>(255 * std::clamp(al, 0.0f, 1.0f)))); };
					img(g_m2Plaque, q0, q1, in);
					img(g_m2Title, p0, p1, in);
					fg->AddCallback(AddOn, nullptr);
					img(g_m2PlaqueGlow, q0, q1, g * 0.85f);
					img(g_m2TitleGlow, p0, p1, g);
					fg->AddCallback(ImDrawCallback_ResetRenderState, nullptr);
					mist(0.07f, -0.004f, 0.47f, 0.7f);
				} else
					TTextC(fg, tf, 3.4f * u, W * 0.5f, y, Fade(tInk, in), "THE CURSE OF ALDUIN", 0.28f, IM_COL32(gr, gg, gb, static_cast<int>(110 * br * in)), 0.09f * u);
				// (Noah: "the bar under 'The Curse Of Alduin' should be gapped a little bit so the orange bar isnt touching the letters")
				const float ly = y + kTallyTitleGap * u, hw = g_menu2 ? 0.0f : 11.0f * u * ease;   // (Noah, Dec 19: the line under the new menu's title removed)
				fg->AddRectFilledMultiColor({ W * 0.5f - hw, ly }, { W * 0.5f, ly + 0.1f * u + 1.0f }, tAcc & 0x00FFFFFF, Fade(tAcc, in), Fade(tAcc, in), tAcc & 0x00FFFFFF);
				fg->AddRectFilledMultiColor({ W * 0.5f, ly }, { W * 0.5f + hw, ly + 0.1f * u + 1.0f }, Fade(tAcc, in), tAcc & 0x00FFFFFF, tAcc & 0x00FFFFFF, Fade(tAcc, in));
			}
		}
		// (Noah, Nov 27 decision on the main menu's words: "Our centred words") Skyrim's own entries (Edge UI's list, CO-OP PARTY in it)
		// drawn by us under the title as the workshop shows them: spaced capitals in the words' parchment, the chosen one ember orange
		// with a soft glow, each fading in after the one above. Edge's list is moved off the screen (ReadMainList) and keeps working
		// for the keys and the pad - ours follows its choice; the mouse picks a word by hovering it, a click presses it. While a
		// panel of Edge's has the screen (Load, a question) or its list can't be read, nothing is drawn here and Edge's words stand.
		constexpr bool kTallyWords = true;
		bool TallyMenuWords(ImDrawList* fg, ImVec2 size, float now, float dt, float openT, ImVec2 cur, bool click)
		{
			RE::GFxMovieView* mv = nullptr;
			const auto entries = ReadMainList(&mv);
			static int said = 0;
			if (entries.empty()) {
				if (said == 0 && openT > 4.0f && !MenuQuestionUp()) said = 1, logger::info("menu: Skyrim's list can't be read here - Edge UI's own words stand");
				return false;
			}
			if (said < 2) {
				said = 2;
				std::string all;
				for (const auto& e : entries) all += e.text + " | ";
				logger::info("menu: our words under the title: {}", all);
			}
			const float W = size.x, H = size.y, u = TU(size);
			// (Noah, Nov 27: "the selection options in the menu should be larger")
			const float fs = 1.3f * u, track = 0.42f, rowH = 2.15f * u;
			ImFont* const wf = g_menu2 && g_cinzel ? g_cinzel : HF();   // (Dec 19: the new scene's words in Cinzel, pale silver, the chosen one curse green)
			// (Noah, Dec 19: "the menu selection look needs some elevation so it matches my mod better" - his picks: Stone plate, Silver lit green,
			// Slides to the word, Word steps right, Sound on move) the chosen word bright silver with a green rim, standing on a carved stone plate
			const ImU32 wTxt = g_menu2 ? IM_COL32(205, 214, 220, 235) : kTTxt, wAcc = g_menu2 ? IM_COL32(242, 246, 250, 255) : kTAcc;
			const int wr = g_menu2 ? 90 : 232, wg = g_menu2 ? 255 : 90, wb = g_menu2 ? 120 : 40;
			const float top = g_menu2 ? H * 0.36f : H * 0.30f + kTallyTitleGap * u + 1.5f * u;   // (under the title's orange line; Dec 19: the new scene's words down the left)
			const float lx = W * 0.075f;   // (the new scene: the words' left edge)
			static std::vector<float> glow;
			glow.resize(entries.size(), 0.0f);
			if (g_menu2) {
				// the stone plate (tools/menuplate.py: his stone, chamfered ends, a lit groove and two rune notches) behind the chosen word, as
				// wide as the words' column; it glides to each new word and its cracks breathe with the logo; a stone scrape on each move
				int selI = -1;
				for (std::size_t i = 0; i < entries.size(); ++i) if (entries[i].sel) selI = static_cast<int>(i);
				static float plateY = -1.0f;
				static int lastSel = -1;
				if (selI >= 0 && selI != lastSel && lastSel >= 0 && openT > 0.7f) Audio::Ui(gen::Sound::sx_menu_move, 0.7f);
				lastSel = selI;
				if (selI >= 0 && g_m2Plate) {
					float capMid = fs * 0.55f;
					if (auto* bk = wf->GetFontBaked(fs)) if (auto* gl = bk->FindGlyph('O')) capMid = (gl->Y0 + gl->Y1) * 0.5f;
					const float want = top + rowH * static_cast<float>(selI) + capMid;
					if (plateY < 0.0f || openT < 0.7f) plateY = want;
					else plateY += (want - plateY) * std::min(1.0f, dt * 14.0f);
					const float colW = TMeasure(wf, fs, "CO-OP PARTY", track).x;
					const float s = (colW + 6.0f * u) / 1480.0f;                       // (the bar 1480 x 210 in its 1600 x 320 picture)
					const ImVec2 p0{ lx - 2.8f * u - 60.0f * s, plateY - 163.0f * s }, p1{ p0.x + 1600.0f * s, p0.y + 320.0f * s };
					const float pin = std::clamp((openT - 0.6f) / 0.45f, 0.0f, 1.0f);
					const float pulse = 0.5f + 0.5f * std::sin(now * 6.2831853f / 3.2f), gp = (0.45f + 0.55f * pulse * pulse) * pin;
					fg->AddImage(ImTextureID(reinterpret_cast<std::uintptr_t>(g_m2Plate)), p0, p1, { 0, 0 }, { 1, 1 }, IM_COL32(255, 255, 255, static_cast<int>(255 * pin)));
					if (g_m2PlateGlow) {
						fg->AddCallback(AddOn, nullptr);
						fg->AddImage(ImTextureID(reinterpret_cast<std::uintptr_t>(g_m2PlateGlow)), p0, p1, { 0, 0 }, { 1, 1 }, IM_COL32(255, 255, 255, static_cast<int>(255 * std::clamp(gp, 0.0f, 1.0f))));
						fg->AddCallback(ImDrawCallback_ResetRenderState, nullptr);
					}
				}
			}
			static int lastHover = -1;
			int hovered = -1;
			for (std::size_t i = 0; i < entries.size(); ++i) {
				const auto& e = entries[i];
				std::string up = e.text;
				std::transform(up.begin(), up.end(), up.begin(), [](unsigned char ch) { return static_cast<char>(std::toupper(ch)); });
				const float y = top + rowH * static_cast<float>(i);
				const float tw = TMeasure(wf, fs, up, track).x;
				const float hw = std::max(tw * 0.5f + 1.2f * u, 6.0f * u);
				const float hx0 = g_menu2 ? lx - 1.2f * u : W * 0.5f - hw, hx1 = g_menu2 ? lx + tw + 1.2f * u : W * 0.5f + hw;
				if (!e.disabled && cur.x >= hx0 && cur.x <= hx1 && cur.y >= y - 0.25f * u && cur.y < y + rowH - 0.25f * u) hovered = static_cast<int>(i);
				glow[i] += ((e.sel ? 1.0f : 0.0f) - glow[i]) * std::min(1.0f, dt * 10.0f);
				const float in = std::clamp((openT - 0.6f - 0.08f * static_cast<float>(i)) / 0.45f, 0.0f, 1.0f);
				const float ease = 1.0f - (1.0f - in) * (1.0f - in);
				const ImU32 base = e.disabled ? IM_COL32(150, 140, 125, 150) : wTxt;
				auto mix = [&](int sh) { const float a = static_cast<float>((base >> sh) & 0xFF), b = static_cast<float>((wAcc >> sh) & 0xFF); return static_cast<ImU32>(a + (b - a) * glow[i]) << sh; };
				const ImU32 col = Fade(mix(IM_COL32_R_SHIFT) | mix(IM_COL32_G_SHIFT) | mix(IM_COL32_B_SHIFT) | mix(IM_COL32_A_SHIFT), in);
				const float br = 0.8f + 0.2f * std::sin(now * 3.0f);
				if (g_menu2) TText(fg, wf, fs, { lx + (1.0f - ease) * -0.8f * u + glow[i] * 0.9f * u, y }, col, up, track, glow[i] > 0.02f ? IM_COL32(wr, wg, wb, static_cast<int>((g_menu2 ? 255 : 200) * glow[i] * br * in)) : 0, 0.8f * u * glow[i]);
				else TTextC(fg, wf, fs, W * 0.5f, y + (1.0f - ease) * 0.6f * u, col, up, track, glow[i] > 0.02f ? IM_COL32(wr, wg, wb, static_cast<int>((g_menu2 ? 255 : 200) * glow[i] * br * in)) : 0, 0.5f * u * glow[i]);
			}
			if (hovered >= 0 && hovered != lastHover && !entries[hovered].sel) PressMainList(mv, entries[hovered].index, false);
			lastHover = hovered;
			if (click && hovered >= 0 && !Net::OverlayBusy()) {
				std::string up = entries[hovered].text;
				std::transform(up.begin(), up.end(), up.begin(), [](unsigned char ch) { return static_cast<char>(std::toupper(ch)); });
				if (up == "CO-OP PARTY") PressMainList(mv, entries[hovered].index, false);   // (chosen; the party opens from its own press - PartyInMainList)
				else PressMainList(mv, entries[hovered].index, true);
			}
			return true;
		}
#include "HudTallyMenu.inl"
		void DrawMenu(ImVec2 size, float now, bool click)
		{
			auto*       fg = ImGui::GetForegroundDrawList();
			const float k = size.y / 1080.0f;
			const float dt = ImGui::GetIO().DeltaTime;
			// opening: the scene fades up from black and the title settles in (a moment, never a wait)
			static float lastSeen = -10.0f, openT = 0.0f;
			if (now - lastSeen > 0.5f) {
				openT = 0.0f;
			}
			lastSeen = now;
			openT += dt;
			const float fade = std::clamp(openT / 1.1f, 0.0f, 1.0f);
			// parallax: the cursor leans the world a little, and it breathes on its own; near layers move more
			const ImVec2 cur = Cursor(size);
			static ImVec2 lean{ 0, 0 };
			const ImVec2 want = cur.x >= 0 ? ImVec2{ std::clamp(cur.x / size.x - 0.5f, -0.5f, 0.5f), std::clamp(cur.y / size.y - 0.5f, -0.5f, 0.5f) } : ImVec2{ 0, 0 };
			lean.x += (want.x - lean.x) * std::min(1.0f, dt * 1.5f);
			lean.y += (want.y - lean.y) * std::min(1.0f, dt * 1.5f);
			const ImVec2 drift{ std::sin(now * 0.05f) * 0.5f, std::cos(now * 0.037f) * 0.5f };
			float cw = size.x, ch = size.x * 9.0f / 16.0f;  // the painting covers the screen (16:9)
			if (ch < size.y) {
				ch = size.y, cw = size.y * 16.0f / 9.0f;
			}
			const float push = 1.0f + 0.01f * (0.5f + 0.5f * std::sin(now * 0.035f));  // a very slow breath in and out
			fg->AddRectFilled({ 0, 0 }, size, IM_COL32(0, 0, 0, 255));
			// one layer of the painting: its own depth decides how far it leans with the cursor
			auto layer = [&](ID3D11ShaderResourceView* t, float depth, ImU32 tint, ImVec2 uvShift = { 0, 0 }) -> ImVec2 {
				const float over = 1.04f + 0.03f * depth;
				const float w = cw * over * push, h = ch * over * push;
				const ImVec2 o{ (size.x - w) / 2 - (lean.x + drift.x * 0.6f) * w * 0.012f * depth, (size.y - h) / 2 - (lean.y + drift.y * 0.6f) * h * 0.008f * depth };
				if (t) {
					fg->AddImage(ImTextureID(reinterpret_cast<std::uintptr_t>(t)), o, { o.x + w, o.y + h }, uvShift, { 1 + uvShift.x, 1 + uvShift.y }, tint);
				}
				return o;
			};
			auto toScreen = [&](float depth, float px, float py) {  // a point of the 2560x1440 painting in a layer of that depth
				const float over = 1.04f + 0.03f * depth;
				const float w = cw * over * push, h = ch * over * push;
				const ImVec2 o{ (size.x - w) / 2 - (lean.x + drift.x * 0.6f) * w * 0.012f * depth, (size.y - h) / 2 - (lean.y + drift.y * 0.6f) * h * 0.008f * depth };
				return ImVec2{ o.x + px / 2560.0f * w, o.y + py / 1440.0f * h };
			};
			const ImU32 white = IM_COL32(255, 255, 255, static_cast<int>(255 * fade));
			if (Hud::kTally) TallyMenuScene(fg, size, now, dt, fade, openT);
			else {   // (the older menu's own painted scene, kept for the other UI directions)
			if (!g_mSky && g_menuBg) {  // (the painting is missing: the old single picture)
				fg->AddImage(ImTextureID(reinterpret_cast<std::uintptr_t>(g_menuBg)), { (size.x - cw) / 2, (size.y - ch) / 2 }, { (size.x + cw) / 2, (size.y + ch) / 2 });
			}
			// the sky: stars and the Blood Moon, its glow breathing; the aurora shimmering; a cloud veil sliding past
			layer(g_mSky, 0.2f, white);
			{
				const ImVec2 m = toScreen(0.2f, 0.255f * 2560, 0.315f * 1440);
				const float  br = 0.5f + 0.5f * std::sin(now * 0.6f);
				fg->AddCircleFilled(m, 62 * k, IM_COL32(255, 110, 80, static_cast<int>((3 + 3 * br) * fade)), 48);  // (a faint breath only)
			}
			// the brightest stars twinkle, and now and then a shooting star crosses the sky
			struct Star { float x, y, ph, sp, sz; };
			static std::vector<Star> stars;  // (the lake shows them again, upside down)
			{
				static std::mt19937 sr{ 23 };
				std::uniform_real_distribution<float> U(0, 1);
				if (stars.empty()) {
					while (stars.size() < 46) {
						const float x = U(sr), y = 0.02f + 0.40f * U(sr) * U(sr);
						if (std::hypot((x - 0.255f) * 16.0f / 9.0f, y - 0.315f) < 0.16f || (x > 0.2f && x < 0.8f && y < 0.2f)) {
							continue;  // clear of the moon and the title
						}
						stars.push_back({ x, y, U(sr) * 6.28f, 0.8f + 2.6f * U(sr), 0.7f + 1.3f * U(sr) * U(sr) });
					}
				}
				for (const auto& st : stars) {
					const ImVec2 p = toScreen(0.2f, st.x * 2560, st.y * 1440);
					const float  tw = std::pow(0.5f + 0.5f * std::sin(now * st.sp + st.ph), 3.0f);
					const float  r = (1.2f + 2.6f * st.sz * tw) * k;
					const int    al = static_cast<int>((60 + 170 * tw) * fade);
					fg->AddLine({ p.x - r * 2.2f, p.y }, { p.x + r * 2.2f, p.y }, IM_COL32(205, 220, 255, al / 2), 1.0f * k);
					fg->AddLine({ p.x, p.y - r * 2.2f }, { p.x, p.y + r * 2.2f }, IM_COL32(205, 220, 255, al / 2), 1.0f * k);
					fg->AddCircleFilled(p, std::max(0.8f * k, r * 0.45f), IM_COL32(235, 240, 255, al), 8);
				}
				// now and then a shooting star: a long, slightly curving streak - a white-hot head in a blue bloom, a tail
				// that tapers and cools behind it, a few sparks shed along the way
				static float  nextShoot = 5.0f, shootT = -1.0f, life = 1.2f;
				static ImVec2 s0{}, sd{};
				static float  bend = 0;
				if (shootT < 0 && now > nextShoot) {
					shootT = 0;
					const float dir = U(sr) < 0.5f ? 1.0f : -1.0f;
					s0 = { size.x * (dir > 0 ? 0.08f + 0.35f * U(sr) : 0.55f + 0.35f * U(sr)), size.y * (0.03f + 0.14f * U(sr)) };
					sd = { dir * size.x * (0.30f + 0.15f * U(sr)), size.y * (0.12f + 0.08f * U(sr)) };
					bend = (U(sr) - 0.5f) * 0.12f;
					life = 1.1f + 0.5f * U(sr);
					nextShoot = now + 8.0f + 9.0f * U(sr);
				}
				if (shootT >= 0) {
					shootT += dt;
					const float t = shootT / life;
					if (t >= 1.0f) {
						shootT = -1;
					} else {
						auto path = [&](float f) {  // along the streak, 0..1, bowing a little
							return ImVec2{ s0.x + sd.x * f - sd.y * bend * std::sin(f * 3.1416f), s0.y + sd.y * f + sd.x * bend * std::sin(f * 3.1416f) * 0.3f };
						};
						const float head = 1.0f - (1.0f - t) * (1.0f - t);                    // fast in, easing out
						const float bright = std::min(1.0f, t * 6.0f) * std::min(1.0f, (1.0f - t) * 2.5f) * fade;
						const float tail = 0.28f * std::min(1.0f, t * 3.0f);                 // the tail grows out behind
						constexpr int kSeg = 48;
						for (int i = 0; i < kSeg; ++i) {
							const float f0 = head - tail * i / kSeg, f1 = head - tail * (i + 1) / kSeg;
							if (f1 < 0) {
								break;
							}
							const float w = 1.0f - static_cast<float>(i) / kSeg, w2 = w * w;
							const ImVec2 p0 = path(f0), p1 = path(f1);
							fg->AddLine(p0, p1, IM_COL32(90, 140, 255, static_cast<int>(45 * w2 * bright)), (9.0f * w + 2) * k);     // the blue glow
							fg->AddLine(p0, p1, IM_COL32(170, 205, 255, static_cast<int>(120 * w2 * bright)), (3.4f * w + 0.8f) * k);
							fg->AddLine(p0, p1, IM_COL32(255, 250, 240, static_cast<int>(255 * w2 * w * bright)), (1.6f * w + 0.4f) * k);  // the hot core
						}
						const ImVec2 h = path(head);
						if (g_sSoft) {
							const auto st = ImTextureID(reinterpret_cast<std::uintptr_t>(g_sSoft));
							const float r1 = 26 * k, r2 = 9 * k;
							fg->AddImage(st, { h.x - r1, h.y - r1 }, { h.x + r1, h.y + r1 }, { 0, 0 }, { 1, 1 }, IM_COL32(120, 170, 255, static_cast<int>(110 * bright)));
							fg->AddImage(st, { h.x - r2, h.y - r2 }, { h.x + r2, h.y + r2 }, { 0, 0 }, { 1, 1 }, IM_COL32(255, 255, 255, static_cast<int>(255 * bright)));
						}
						fg->AddCircleFilled(h, 2.0f * k, IM_COL32(255, 255, 255, static_cast<int>(255 * bright)), 10);
						for (int j = 0; j < 6; ++j) {  // sparks falling away behind the head
							const float f = head - tail * (0.15f + 0.13f * j);
							if (f < 0) {
								break;
							}
							const ImVec2 p = path(f);
							const float  fl = 0.5f + 0.5f * std::sin(now * 40.0f + j * 2.3f);
							fg->AddCircleFilled({ p.x + std::sin(j * 7.1f) * 6 * k, p.y + (j + 1) * 2.2f * k }, 1.1f * k, IM_COL32(220, 235, 255, static_cast<int>(160 * fl * bright * (1 - j / 6.0f))), 6);
						}
					}
				}
			}
			const bool lakeScene = g_sGround && g_sMtn && g_sRefl;
			// the northern lights over the lake: the curtains drawn in narrow columns, each lifted and brightened on its
			// own slow wave, so the folds ripple along them and the light breathes
			auto auroraStrips = [&](bool mirrored, float alpha) {
				if (!g_sAurora) {
					return;
				}
				const auto  tx = ImTextureID(reinterpret_cast<std::uintptr_t>(g_sAurora));
				constexpr int kN = 96;
				for (int i = 0; i < kN; ++i) {
					const float x0 = 2560.0f * i / kN, x1 = 2560.0f * (i + 1) / kN, xm = (x0 + x1) * 0.5f;
					const float lift = 26.0f * std::sin(now * 0.31f + xm * 0.0042f) + 12.0f * std::sin(now * 0.73f - xm * 0.011f);
					const float glow = 0.62f + 0.38f * std::sin(now * 0.45f + xm * 0.0027f) * std::sin(now * 0.19f - xm * 0.0013f + 1.0f);
					const int   al = static_cast<int>(std::clamp(alpha * glow, 0.0f, 1.0f) * 255 * fade);
					const float sway = std::sin(now * 0.12f) * 0.004f;
					if (!mirrored) {
						const ImVec2 a = toScreen(0.2f, x0, 0 - lift), b = toScreen(0.2f, x1, 1440 - lift);
						fg->AddImage(tx, a, b, { x0 / 2560 + sway, 0 }, { x1 / 2560 + sway, 1 }, IM_COL32(255, 255, 255, al));
					} else {  // the lake's copy: sky rows 160..800 mirrored into 800..1440
						const ImVec2 a = toScreen(0.4f, x0, 800 + lift * 0.6f), b = toScreen(0.4f, x1, 1440 + lift * 0.6f);
						fg->AddImage(tx, a, b, { x0 / 2560 + sway, 800.0f / 1440 }, { x1 / 2560 + sway, 160.0f / 1440 }, IM_COL32(200, 225, 255, al));
					}
				}
			};
			if (lakeScene) {
				auroraStrips(false, 0.95f);
			} else if (g_mAurora) {
				for (int band = 0; band < 2; ++band) {
					const float w8 = 0.5f + 0.5f * std::sin(now * (0.21f + 0.07f * band) + band * 2.1f);
					layer(g_mAurora, 0.2f, IM_COL32(150, 255, 210, static_cast<int>((14 + 30 * w8) * fade)), { std::sin(now * (0.05f + 0.02f * band) + band) * 0.006f, 0 });
				}
			}
			const float cloudK = lakeScene ? 0.45f : 1.0f;  // (thin over the lake: the aurora shows through)
			layer(g_mClouds, 0.25f, IM_COL32(255, 255, 255, static_cast<int>(200 * fade * cloudK)), { std::fmod(now * 0.0035f, 1.0f), 0 });
			// clouds drifting across the night: two banks at their own speeds (the near one faster), passing over the moon
			if (g_mClouds2) {
				const auto tex = ImTextureID(reinterpret_cast<std::uintptr_t>(g_mClouds2));
				const float u0 = std::fmod(now * 0.0045f, 1.0f), u1 = std::fmod(now * 0.0075f + 0.4f, 1.0f);
				fg->AddImage(tex, { 0, 0 }, { size.x, size.y * 0.40f }, { u0, 0 }, { u0 + 1.0f, 1 }, IM_COL32(255, 255, 255, static_cast<int>(150 * fade * cloudK)));
				fg->AddImage(tex, { 0, size.y * 0.06f }, { size.x, size.y * 0.46f }, { u1, 0.15f }, { u1 + 0.7f, 1 }, IM_COL32(220, 220, 235, static_cast<int>(120 * fade * cloudK)));
			}
			auto groundFog = [&](float y0, float y1, float speed, float rep, int al, ImU32 rgb) {
				ID3D11ShaderResourceView* t = g_mGroundFog ? g_mGroundFog : g_menuFog;
				if (!t) {
					return;
				}
				const auto tex = ImTextureID(reinterpret_cast<std::uintptr_t>(t));
				const float u0 = std::fmod(now * speed, 1.0f), u1 = std::fmod(-now * speed * 0.63f + 0.37f, 1.0f);
				const float bob = std::sin(now * 0.21f) * 0.012f * size.y;
				fg->AddImage(tex, { 0, y0 + bob }, { size.x, y1 + bob }, { u0, 0 }, { u0 + rep, 1 }, (rgb & 0x00FFFFFF) | (static_cast<ImU32>(std::min(255.0f, al * 0.85f * fade)) << 24));
				fg->AddImage(tex, { 0, y0 - bob * 0.6f + (y1 - y0) * 0.08f }, { size.x, y1 }, { u1, 0 }, { u1 + rep * 0.7f, 1 }, (rgb & 0x00FFFFFF) | (static_cast<ImU32>(std::min(255.0f, al * 0.7f * fade)) << 24));
			};
			// a bank of mist lying on water: densest along the line y_mid, thinning away both up and down (the fog texture's
			// soft top edge drawn twice, the lower copy flipped), so it never ends in a hard line (Noah)
			auto waterMist = [&](float y0, float yMid, float y1, float speed, float rep, int al, ImU32 rgb) {
				ID3D11ShaderResourceView* t = g_mGroundFog ? g_mGroundFog : g_menuFog;
				if (!t) {
					return;
				}
				const auto tex = ImTextureID(reinterpret_cast<std::uintptr_t>(t));
				const float bob = std::sin(now * 0.21f) * 0.006f * size.y;
				for (int k = 0; k < 2; ++k) {
					const float u = std::fmod(k == 0 ? now * speed : -now * speed * 0.63f + 0.37f, 1.0f), r = k == 0 ? rep : rep * 0.7f;
					const ImU32 c = (rgb & 0x00FFFFFF) | (static_cast<ImU32>(std::min(255.0f, al * (k == 0 ? 0.85f : 0.7f) * fade)) << 24);
					fg->AddImage(tex, { 0, y0 + bob }, { size.x, yMid + bob }, { u, 0 }, { u + r, 1 }, c);
					fg->AddImage(tex, { 0, yMid + bob }, { size.x, y1 + bob }, { u, 1 }, { u + r, 0 }, c);
				}
			};
			if (g_sGround) {
				// THE SHRINE (Noah's picture): a round rune floor on a dark plain, a blue crystal turning and pulsing over
				// it, broken rocks floating round it. All of it at one depth of the parallax, in the painting's pixels.
				constexpr float kD = 0.6f, kCX = 1160.0f, kCY = 1190.0f, kS = 3.4f, kCos = 0.9563f, kSin = 0.2924f, kCrystalZ = 76.9f;  // (tools/menualtar.py: the new altar's heart stone)
				const float u = (cw * (1.04f + 0.03f * kD) * push) / 2560.0f;  // painting pixels -> screen
				auto at = [&](float X, float Y, float Z) { return toScreen(kD, kCX + X * kS, kCY - (Z * kCos - Y * kSin) * kS); };
				auto tex = [](ID3D11ShaderResourceView* t) { return ImTextureID(reinterpret_cast<std::uintptr_t>(t)); };
				auto sprite = [&](ID3D11ShaderResourceView* t, ImVec2 c, float w, float h, float rot, ImU32 col, ImVec2 uv0 = { 0, 0 }, ImVec2 uv1 = { 1, 1 }) {
					const float cs = std::cos(rot), sn = std::sin(rot);
					auto P = [&](float x, float y) { return ImVec2{ c.x + x * cs - y * sn, c.y + x * sn + y * cs }; };
					fg->AddImageQuad(tex(t), P(-w / 2, -h / 2), P(w / 2, -h / 2), P(w / 2, h / 2), P(-w / 2, h / 2), uv0, { uv1.x, uv0.y }, uv1, { uv0.x, uv1.y }, col);
				};
				const float pulse = 0.5f + 0.5f * std::sin(now * 1.6f);            // the core's heartbeat
				const float slow = 0.5f + 0.5f * std::sin(now * 0.55f + 1.0f);
				// the far range across the lake, then the lake: deep water darkening toward us; the stars and the aurora
				// upside down in it, the mountains' reflection over them - all of it in thin rows, each row nudged
				// sideways on its own wave (bigger and slower toward us), so the reflection wavers like real water; bright
				// ripple lines run out toward the far shore
				{
					constexpr float kL = 0.4f;  // (the mountains and their reflection share one depth, so they meet at the shore)
					if (g_sMtn) {
						layer(g_sMtn, kL, white);
					}
					// the water sways in thin rows, each nudged sideways on its own wave (bigger and slower toward us); the
					// mountains' reflection below uses the same waves so the two move as one surface
					constexpr int kRows = 128;
					auto rowOff = [&](int r) {
						const float y0 = 800 + 640.0f * r / kRows, tt = (r + 0.5f) / kRows;
						return std::sin(now * (1.6f - 0.8f * tt) + y0 * (0.19f - 0.12f * tt)) * (1.5f + 16.0f * tt * tt) + std::sin(now * 0.7f + y0 * 0.031f) * 3.0f * tt;
					};
					const ImVec2 h0 = toScreen(kL, -60, 800), h1 = toScreen(kL, 2620, 1460);
					fg->AddRectFilledMultiColor(h0, h1, IM_COL32(20, 27, 52, static_cast<int>(255 * fade)), IM_COL32(20, 27, 52, static_cast<int>(255 * fade)),
						IM_COL32(6, 9, 20, static_cast<int>(255 * fade)), IM_COL32(6, 9, 20, static_cast<int>(255 * fade)));
					if (g_sLake) {
						const auto lt = ImTextureID(reinterpret_cast<std::uintptr_t>(g_sLake));
						for (int r = 0; r < kRows; ++r) {
							const float y0 = 800 + 640.0f * r / kRows, y1 = 800 + 640.0f * (r + 1) / kRows;
							const float du = rowOff(r) / 2560.0f;
							fg->AddImage(lt, toScreen(kL, 0, y0), toScreen(kL, 2560, y1 + 0.6f), { du, r / static_cast<float>(kRows) }, { 1 + du, (r + 1) / static_cast<float>(kRows) },
								IM_COL32(255, 255, 255, static_cast<int>(255 * fade)));
						}
					}
					for (const auto& st : stars) {
						const float py = 1600 - st.y * 1440;
						if (py < 806 || py > 1430) {
							continue;
						}
						const float tt = (py - 800) / 640;
						const float wob = std::sin(now * 1.3f + py * 0.08f) * (2 + 10 * tt);
						const ImVec2 p = toScreen(kL, st.x * 2560 + wob, py);
						const float  tw = std::pow(0.5f + 0.5f * std::sin(now * st.sp + st.ph), 3.0f);
						const int    al = static_cast<int>((30 + 90 * tw) * (1 - 0.6f * tt) * fade);
						fg->AddLine({ p.x, p.y - 2 * k }, { p.x, p.y + (3 + 5 * st.sz) * k }, IM_COL32(200, 215, 255, al / 2), (1.0f + st.sz) * k);
						fg->AddCircleFilled(p, (0.7f + 0.8f * st.sz * tw) * k, IM_COL32(225, 235, 255, al), 8);
					}
					auroraStrips(true, 0.42f);
					if (g_sRefl) {
						const auto rt = ImTextureID(reinterpret_cast<std::uintptr_t>(g_sRefl));
						for (int r = 0; r < kRows; ++r) {
							const float y0 = 800 + 640.0f * r / kRows, y1 = 800 + 640.0f * (r + 1) / kRows;
							const float du = rowOff(r) / 2560.0f;
							fg->AddImage(rt, toScreen(kL, 0, y0), toScreen(kL, 2560, y1 + 0.6f), { du, r / static_cast<float>(kRows) }, { 1 + du, (r + 1) / static_cast<float>(kRows) },
								IM_COL32(255, 255, 255, static_cast<int>(255 * fade)));
						}
					}
					// rings spreading out over the water from under the shrine, as if it breathed on the lake: each a bright
					// crest with a dark trough inside it, flattened by the angle we look at the water from, fading as it widens
					{
						const ImVec2 q = at(0, 0, -26.0f);
						const float  flat = 0.2924f;  // sin of the view angle: how round rings look squashed on the water
						for (int i = 0; i < 7; ++i) {
							const float ph = std::fmod(now * 0.085f + i / 7.0f, 1.0f);
							const float R = (190.0f + ph * 1500.0f) * u;
							const float life = std::sin(ph * 3.1416f) * (1.0f - ph);
							const int   hi = static_cast<int>(70 * life * fade), lo = static_cast<int>(60 * life * fade);
							const float th = (1.2f + 3.0f * ph) * k;
							fg->AddEllipse(q, { R, R * flat }, IM_COL32(160, 195, 245, hi), 0.0f, 96, th);
							fg->AddEllipse({ q.x, q.y - 1.5f * th }, { R * 0.985f, R * flat * 0.985f }, IM_COL32(2, 4, 12, lo), 0.0f, 96, th * 1.4f);
							fg->AddEllipse({ q.x, q.y + 2.0f * th }, { R * 1.02f, R * flat * 1.02f }, IM_COL32(110, 150, 220, hi / 3), 0.0f, 96, th * 2.2f);
						}
					}
					// the shrine's own light on the water under it: a wavering column of blue
					if (g_sSoft) {
						const ImVec2 q = at(0, 0, -60.0f);
						for (int j = 0; j < 10; ++j) {
							const float yy = q.y + j * 22.0f * u * kS * 0.35f;
							const float wv = std::sin(now * 2.1f + j * 0.9f) * 10.0f * u;
							sprite(g_sSoft, { q.x + wv, yy }, (260 - 14 * j) * u, 26 * u, 0, IM_COL32(90, 170, 255, static_cast<int>((34 - 3 * j + 10 * pulse) * fade)));
						}
					}
				}
				if (g_sLife) {  // lily pads riding the swell, reeds in the corners
					layer(g_sLife, 0.4f, white, { std::sin(now * 0.35f) * 0.0006f, std::sin(now * 0.9f) * 0.0009f });
				}
				waterMist(size.y * 0.47f, size.y * 0.565f, size.y * 0.68f, 0.006f, 1.6f, 70, IM_COL32(120, 135, 180, 0));  // mist on the far water, at the mountains' feet
				layer(g_sGround, kD, white);
				if (g_sGlow) {  // the runes and the pool breathe with the core
					layer(g_sGlow, kD, IM_COL32(255, 255, 255, static_cast<int>((150 + 105 * pulse) * fade)));
				}
				// (the old motes running round the rune ring are gone: the motes flipbook below carries the light now)
				// the rune stones floating over the columns (tools/menualtar.py), bobbing and slowly turning; the ones at the back
				// (-Y: higher on the painting) behind the heart stone
				struct Rock { float x, y, z, bob, ph, rot0, spin; };
				static constexpr Rock kRocks[6] = { { 147.4f, 0.0f, 99.4f, 7, 0.0f, 0.1f, 0.10f }, { 73.3f, -127.7f, 119.9f, 8, 1.3f, -0.2f, -0.08f },
					{ -73.4f, -127.3f, 158.2f, 7, 2.1f, 0.15f, 0.12f }, { -147.0f, 0.0f, 119.9f, 8, 0.7f, -0.1f, 0.07f }, { -73.4f, 127.3f, 158.2f, 7, 2.9f, 0.2f, -0.11f },
					{ 74.2f, 127.7f, 158.2f, 8, 1.8f, -0.15f, 0.09f } };
				struct Placed { int i; ImVec2 p; float depth, scale; };
				std::array<Placed, 6> placed{};
				for (int i = 0; i < 6; ++i) {
					const auto& r = kRocks[i];
					const float z = r.z + std::sin(now * 0.8f + r.ph) * r.bob + 4.0f * pulse;  // they lift a little with each beat
					placed[i] = { i, at(r.x, r.y, z), -r.y, 1.0f };
				}
				std::sort(placed.begin(), placed.end(), [](const Placed& x, const Placed& y) { return x.depth > y.depth; });  // far first
				auto drawRock = [&](const Placed& pl) {
					if (!g_sShard[pl.i]) {
						return;
					}
					const auto& r = kRocks[pl.i];
					const float sz = 200.0f * u;
					const int   shade = static_cast<int>(std::clamp(235.0f + pl.depth * 0.25f, 170.0f, 255.0f));
					const float rot = r.rot0 + std::sin(now * r.spin * 3.0f + r.ph) * 0.06f;
					if (g_sRockTurn) {  // (Noah: as the altar's rocks do in the game) each turns slowly round its upright, its own way
						const bool  all3 = g_sRockSheet[1] && g_sRockSheet[2];
						const int   nF = all3 ? 144 : 48;
						const float fpos = std::fmod(now * r.spin * 80.0f / 360.0f * nF + r.ph * 15.0f * nF / 48.0f + 100.0f * nF, static_cast<float>(nF));  // (6-10 degrees a second, as the altar's)
						const int   f0 = static_cast<int>(fpos) % nF, f1 = (f0 + 1) % nF;
						const float fr = fpos - std::floor(fpos);
						const ImU32 tint = IM_COL32(shade, shade, std::min(255, shade + 10), 255);
						const float breath = 0.5f + 0.5f * std::sin(now * 2.4f + r.ph * 1.7f);
						for (auto [f, wgt] : { std::pair{ f0, 1.0f }, std::pair{ f1, fr } }) {
							const int    sh = f / 48, ff = f % 48;
							const ImVec2 uv0{ (ff % 8) / 8.0f, (ff / 8) / 6.0f }, uv1{ uv0.x + 0.125f, uv0.y + 1.0f / 6.0f };
							sprite(g_sRockSheet[sh], pl.p, sz, sz, rot, (tint & 0x00FFFFFF) | (static_cast<ImU32>(255 * fade * wgt) << 24), uv0, uv1);
							if (g_sRockSheetR[sh]) sprite(g_sRockSheetR[sh], pl.p, sz, sz, rot, IM_COL32(255, 255, 255, static_cast<int>((60 + 195 * breath * breath) * fade * wgt)), uv0, uv1);
						}
						return;
					}
					sprite(g_sShard[pl.i], pl.p, sz, sz, rot, IM_COL32(shade, shade, std::min(255, shade + 10), static_cast<int>(255 * fade)));
					if (g_sShardR[pl.i]) {  // the runes breathe blue light, each rock a little out of step
						const float breath = 0.5f + 0.5f * std::sin(now * 2.4f + r.ph * 1.7f);
						sprite(g_sShardR[pl.i], pl.p, sz, sz, rot, IM_COL32(255, 255, 255, static_cast<int>((60 + 195 * breath * breath) * fade)));
					}
				};
				for (const auto& pl : placed) {
					if (pl.depth > 0) drawRock(pl);
				}
				// (the pool's motes and light shaft after the far rocks: a rock swinging round the back of the orb passes behind them)
				// (Noah: realistic particles) motes of light rising out of the altar's base: each its own life - born in the pool,
				// drifting up on a slow spiral with a little turbulence, brightening, then thinning out to nothing above the
				// stone; small, soft, a few larger and dimmer (out of focus), those behind the stone drawn before it
				const ImVec2 kPool = at(0, 0, 0), kTop = at(0, 0, kCrystalZ);
				const auto motes = [&](bool a_front) {
					if (!g_sSoft) return;
					const float rise = (kPool.y - kTop.y) * 1.65f;
					for (int q = 0; q < 140; ++q) {
						const float seed = q * 0.6180339f;
						const float speed = 0.075f + 0.05f * std::fmod(seed * 7.3f, 1.0f);
						const float life = std::fmod(now * speed + seed, 1.0f);              // 0 born .. 1 gone
						const float ang = seed * 6.2832f + now * (0.35f + 0.25f * std::fmod(seed * 3.1f, 1.0f)) + life * 2.5f;
						const float rad = (18.0f + 70.0f * std::fmod(seed * 5.7f, 1.0f)) * u * (0.55f + 0.9f * life);
						const bool  front = std::cos(ang) > 0;
						if (front != a_front) continue;
						const float tx = std::sin(now * 1.3f + q) * 6.0f * u, ty = std::sin(now * 0.9f + q * 1.7f) * 4.0f * u;  // turbulence
						const ImVec2 pos{ kPool.x + std::sin(ang) * rad + tx, kPool.y - life * rise + std::cos(ang) * rad * 0.25f + ty };
						const float fadeIn = std::clamp(life / 0.12f, 0.0f, 1.0f), fadeOut = std::clamp((1.0f - life) / 0.35f, 0.0f, 1.0f);
						const bool  big = q % 9 == 0;                                             // out of focus, nearer the eye
						const float sz = (big ? 9.0f : 2.2f + 2.2f * std::fmod(seed * 11.0f, 1.0f)) * u * kS;
						const float al = fadeIn * fadeOut * (big ? 0.25f : 0.9f) * (0.6f + 0.4f * std::sin(now * 5.0f + q)) * fade;
						sprite(g_sSoft, pos, sz * 6, sz * 6, 0, IM_COL32(90, 170, 255, static_cast<int>(70 * al)));
						sprite(g_sSoft, pos, sz * 2, sz * 2, 0, IM_COL32(200, 235, 255, static_cast<int>(230 * al)));
					}
				};
				motes(false);
				// the light rising from the pool to the crystal: a soft shaft (the round light stretched tall)
				if (g_sSoft) {
					const ImVec2 pool = at(0, 0, 0), top = at(0, 0, kCrystalZ);
					const ImVec2 mid{ pool.x, (pool.y + top.y) * 0.5f };
					const float  len = (pool.y - top.y) * 1.25f, bw = (70 + 16 * pulse) * u * kS;
					sprite(g_sSoft, mid, bw * 2.0f, len, 0, IM_COL32(110, 190, 255, static_cast<int>((30 + 20 * pulse) * fade)));
					sprite(g_sSoft, mid, bw * 0.7f, len, 0, IM_COL32(170, 220, 255, static_cast<int>((25 + 20 * pulse) * fade)));
					sprite(g_sSoft, pool, bw * 3.2f, bw * 1.0f, 0, IM_COL32(120, 200, 255, static_cast<int>((90 + 60 * pulse) * fade)));  // the pool's glow on the floor
				}
				// the crystal: turning (its frames), swelling with the heartbeat, its light round it
				{
					const float  bob = std::sin(now * 0.9f) * 6 * u;  // the orb rises and falls; its light and aura go with it
					const ImVec2 c = [&] { auto p = at(0, 0, kCrystalZ); p.y += bob; return p; }();
					if (g_sSoft) {
						// (Noah: a realistic glow, no white circle) light scattering off the stone into the night air: a wide faint
						// halo and a closer one, both blue, breathing slowly - no hot core
						const float br = 0.8f + 0.2f * std::sin(now * 1.1f);
						const float g1 = 560 * u, g2 = 300 * u, g3 = 170 * u;
						sprite(g_sSoft, c, g1 * 2, g1 * 2.2f, 0, IM_COL32(40, 90, 200, static_cast<int>(38 * br * fade)));
						sprite(g_sSoft, c, g2 * 2, g2 * 2.3f, 0, IM_COL32(70, 140, 240, static_cast<int>(48 * br * fade)));
						sprite(g_sSoft, c, g3 * 2, g3 * 2.6f, 0, IM_COL32(110, 180, 255, static_cast<int>(40 * br * fade)));
					}
					// purple fire made of magic round it (the in-game orb's own flipbook: tools/magicfire.py, 16x8 frames), two
					// passes out of step and a little apart in size
					const auto aura = [&](float scale, float t0, ImU32 tint) {
						if (!g_fire) {
							return;
						}
						const int   fr = static_cast<int>((now + t0) * 24.0f) % 128;  // (slow, as the rocks drift; 24 frames a second)
						const float uu = (fr % 16) / 16.0f, vv = (fr / 16) / 8.0f;
						const float hh = 108.0f * u * scale / 0.36f, lift = 0.30f * hh;  // (the orb sits below the frame's middle)
						fg->AddImage(ImTextureID(reinterpret_cast<std::uintptr_t>(g_fire)), { c.x - hh, c.y - hh - lift }, { c.x + hh, c.y + hh - lift }, { uu, vv }, { uu + 1.0f / 16.0f, vv + 0.125f }, tint);
					};
					(void)aura;  // (the old orb's purple fire: the heart stone has its runes' own light)
					if (g_sCrystal) {
						// (Noah: smooth at 60 fps, a little faster) a turn in 18 s, cross-faded between its 96 frames
						const int   nF = g_sCrystalSheet[3] ? 384 : g_sCrystalSheet[1] ? 192 : 96;  // (a sheet missing: the frames it has)
						const float fpos = std::fmod(now * nF / 18.0f, static_cast<float>(nF));
						const int   f0 = static_cast<int>(fpos) % nF, f1 = (f0 + 1) % nF;
						const float fr = fpos - std::floor(fpos);
						const float sc = 1.0f;  // (Noah: smooth - no heartbeat swelling on the turning stone)
						const float w = 427 * u * sc, h = 640 * u * sc;  // (320 x 480 frames, square pixels)
						const ImVec2 mid{ c.x, c.y + (0.5f - 0.56f) * h };  // (the frame's origin sits at 56% of its height)
						for (auto [f, wgt] : { std::pair{ f0, 1.0f }, std::pair{ f1, fr } }) {
							const int    ff = f % 96;
							const ImVec2 uv0{ (ff % 12) / 12.0f, (ff / 12) / 8.0f }, uv1{ uv0.x + 1.0f / 12.0f, uv0.y + 0.125f };
							sprite(g_sCrystalSheet[f / 96], mid, w, h, 0, IM_COL32(255, 255, 255, static_cast<int>(255 * fade * wgt)), uv0, uv1);
						}
					}

					motes(true);  // (the motes in front of the stone; the white heart is gone)
					// (the old drawn sparks over the pool are gone too: the motes flipbook is the shrine's only particles)
				}
				// (Noah: as the altar in the game) its golden rune circle over the shrine, laid flat and turning smoothly
				if ((false) && g_sRuneCircle) {  // (Noah: the golden rune over the menu's altar removed)
					const float th = now * 10.0f * RE::NI_PI / 180.0f;
					const auto disc = [&](float R, float Z, ImU32 col) {
						ImVec2 p[4];
						const float cs = std::cos(th), sn = std::sin(th);
						const float sx[4] = { -1, 1, 1, -1 }, sy[4] = { -1, -1, 1, 1 };
						for (int q = 0; q < 4; ++q) {
							const float x = (sx[q] * cs - sy[q] * sn) * R, y = (sx[q] * sn + sy[q] * cs) * R;
							p[q] = at(x, y, Z);
						}
						fg->AddImageQuad(tex(g_sRuneCircle), p[0], p[1], p[2], p[3], { 0, 0 }, { 1, 0 }, { 1, 1 }, { 0, 1 }, col);
					};
					const float bob = std::sin(now * 0.7f) * 9.0f * 0.76f;  // (it floats, as every turning piece of the altar does)
					disc(175.0f * 0.76f, (330.0f - 6.0f - 73.8f) * 0.76f + bob, IM_COL32(255, 220, 150, static_cast<int>(70 * fade)));
					disc(150.0f * 0.76f, (330.0f - 73.8f) * 0.76f + bob, IM_COL32(255, 240, 210, static_cast<int>(235 * fade)));
				}
				for (const auto& pl : placed) {
					if (pl.depth <= 0) drawRock(pl);
				}
				groundFog(size.y * 0.86f, size.y * 1.04f, 0.011f, 0.9f, 150, IM_COL32(80, 90, 125, 0));  // a little mist at our feet
			} else {
			// the far range, then mist drifting in the valley in front of it
			layer(g_mFar, 0.45f, white);
			// fog rolling over the ground: two copies of the wisps sliding past each other at different speeds, so it
			// churns as it drifts (valley fog here, ground fog over the slope, a thick bank across the front)
			groundFog(size.y * 0.26f, size.y * 0.52f, 0.006f, 1.6f, 230, IM_COL32(150, 162, 200, 0));
			// the barrow ridge and the horde coming down it; the champions' violet light in the barrow door breathing
			layer(g_mMid, 0.8f, white);
			{
				const ImVec2 a = toScreen(0.8f, kMenuArch[0], kMenuArch[1]);
				const float  br = 0.6f + 0.4f * std::sin(now * 1.3f);
				fg->AddCircleFilled(a, 90 * k, IM_COL32(150, 80, 255, static_cast<int>(10 * br * fade)), 40);
			}
			// ground mist rolling between the horde and the front
			groundFog(size.y * 0.40f, size.y * 0.80f, 0.009f, 1.2f, 255, IM_COL32(140, 150, 188, 0));
			// the front: the rune-stone (its runes pulse, a soft violet light on the snow), the graves, the outcrop
			layer(g_mNear, 0.95f, IM_COL32(215, 215, 222, static_cast<int>(255 * fade)));  // the front sits in shadow (leans almost with the ground it stands on)
			{
				// the runes cut down its face, lit from within: each glows up in turn, the light spilling onto the snow
				const ImVec2 r = toScreen(0.95f, kMenuRune[0], kMenuRune[1]);
				const float  br = 0.55f + 0.45f * std::sin(now * 1.7f) * std::sin(now * 0.43f + 1.0f);
				const float  u = (cw * (1.04f + 0.03f * 0.95f) * push) / 2560.0f;  // painting pixels -> screen
				fg->AddCircleFilled({ r.x, r.y + 150 * u }, 120 * u, IM_COL32(150, 70, 255, static_cast<int>((8 + 10 * br) * fade)), 40);
				fg->AddCircleFilled(r, 60 * u, IM_COL32(150, 70, 255, static_cast<int>((10 + 14 * br) * fade)), 40);
				static const float kRune[6][8] = {  // each rune as up to two strokes (x0 y0 x1 y1, painting pixels from its centre)
					{ 0, -14, 0, 14, 0, -6, 9, -14 }, { -8, 12, 0, -14, 8, 12, 0, -14 }, { 0, -14, 0, 14, -9, 0, 9, 0 },
					{ -8, -14, 8, 14, 8, -14, -8, 14 }, { 0, -14, 0, 14, 0, 2, 9, 12 }, { -8, -12, 8, -12, 0, -12, 0, 14 } };
				for (int i = 0; i < 6; ++i) {
					const float ry = r.y + (i - 2.5f) * 34 * u, rx = r.x + ((i % 2) ? 2.0f : -2.0f) * u;
					const float lit = std::clamp(0.45f + 0.55f * std::sin(now * 1.4f - i * 0.9f), 0.0f, 1.0f) * fade;
					for (int sgm = 0; sgm < 2; ++sgm) {
						const float* q = kRune[i] + sgm * 4;
						const ImVec2 p0{ rx + q[0] * u, ry + q[1] * u }, p1{ rx + q[2] * u, ry + q[3] * u };
						fg->AddLine(p0, p1, IM_COL32(150, 80, 255, static_cast<int>(70 * lit)), 7.0f * u);
						fg->AddLine(p0, p1, IM_COL32(215, 170, 255, static_cast<int>(235 * lit)), 2.4f * u);
					}
				}
			}
			groundFog(size.y * 0.62f, size.y * 1.02f, 0.013f, 0.9f, 255, IM_COL32(105, 114, 148, 0));  // the thick bank across the front, darker
			}
			// snow and grave-ash drifting down on the wind, a few soul-motes rising from the rune-stone
			{
				struct Mote { float x, y, sp, sway, ph, r; int kind; };
				static std::vector<Mote> mo;
				static std::mt19937 rng{ 7 };
				std::uniform_real_distribution<float> U(0, 1);
				if (mo.empty()) {
					for (int i = 0; i < 170; ++i) {
						mo.push_back({ U(rng), U(rng), 0.02f + 0.05f * U(rng), 0.004f + 0.012f * U(rng), U(rng) * 6.28f, 0.6f + 1.6f * U(rng), i % 10 == 0 ? 1 : 0 });
					}
				}
				const ImVec2 rs = g_sGround ? toScreen(0.6f, 1060.0f, 1185.0f) : toScreen(0.95f, kMenuRune[0], kMenuRune[1]);  // the soul-motes rise from the shrine's pool
				for (auto& m : mo) {
					m.y += (m.kind == 1 ? -0.5f : 1.0f) * m.sp * dt;
					m.x += (m.kind == 1 ? 0.0f : 0.012f) * dt;  // the wind
					if (m.y > 1.03f) m.y = -0.03f, m.x = U(rng);
					if (m.y < -0.03f || (m.kind == 1 && m.y < rs.y / size.y - 0.35f)) m.y = rs.y / size.y + 0.02f * U(rng), m.x = rs.x / size.x + 0.02f * (U(rng) - 0.5f);
					if (m.x > 1.03f) m.x = -0.03f;
					const ImVec2 p{ (m.x + std::sin(now * 0.8f + m.ph) * m.sway) * size.x, m.y * size.y };
					const float  tw = 0.6f + 0.4f * std::sin(now * 3.0f + m.ph * 3);
					const ImU32  c = m.kind == 1 ? IM_COL32(190, 140, 255, static_cast<int>(170 * tw * fade)) : IM_COL32(220, 228, 240, static_cast<int>(120 * fade));
					if (m.kind == 1) fg->AddCircleFilled(p, m.r * k * 3.0f, Fade(c, 0.15f));
					fg->AddCircleFilled(p, m.r * k, c);
				}
			}
			// vignette
			fg->AddRectFilledMultiColor({ 0, 0 }, { size.x, size.y * 0.25f }, IM_COL32(0, 0, 0, 120), IM_COL32(0, 0, 0, 120), IM_COL32(0, 0, 0, 0), IM_COL32(0, 0, 0, 0));
			fg->AddRectFilledMultiColor({ 0, size.y * 0.75f }, size, IM_COL32(0, 0, 0, 0), IM_COL32(0, 0, 0, 0), IM_COL32(0, 0, 0, 150), IM_COL32(0, 0, 0, 150));
			fg->AddRectFilledMultiColor({ size.x * 0.62f, 0 }, size, IM_COL32(0, 0, 0, 0), IM_COL32(0, 0, 0, 90), IM_COL32(0, 0, 0, 90), IM_COL32(0, 0, 0, 0));  // the menu side
			// the title, settling in
			if (g_mTitle) {
				// (Noah: "remove the text under the curse of Alduin ... higher quality and slightly animated") the title alone,
				// drawn sharp (tools/menutitle.py); it breathes a little, and now and then a cold shine sweeps across it
				const float tw = size.x * 0.60f, th = tw * 430.0f / 3200.0f;
				const float in = std::clamp(openT / 1.6f, 0.0f, 1.0f);
				const float ty = size.y * 0.075f + (1.0f - EaseOut(in)) * 14 * k + std::sin(now * 0.55f) * 3.0f * k;
				const ImVec2 a{ (size.x - tw) / 2 - lean.x * 6 * k, ty };
				const float breath = 0.94f + 0.06f * std::sin(now * 1.3f);
				fg->AddImage(ImTextureID(reinterpret_cast<std::uintptr_t>(g_mTitle)), a, { a.x + tw, a.y + th }, { 0, 0 }, { 1, 1 }, IM_COL32(static_cast<int>(255 * breath), static_cast<int>(255 * breath), 255, static_cast<int>(255 * in)));
				if (g_mTitleShine && in >= 1.0f) {
					const float cyc = std::fmod(now, 7.0f), sweep = cyc / 1.8f;  // across in 1.8 s, once every 7
					if (sweep <= 1.0f) {
						const float c = -0.15f + 1.3f * sweep;
						constexpr int kSlices = 64;
						for (int i = 0; i < kSlices; ++i) {
							const float u0 = static_cast<float>(i) / kSlices, u1 = static_cast<float>(i + 1) / kSlices, um = (u0 + u1) * 0.5f;
							const float d = (um - c) / 0.07f, al = std::exp(-d * d) * 0.75f;
							if (al < 0.01f) continue;
							fg->AddImage(ImTextureID(reinterpret_cast<std::uintptr_t>(g_mTitleShine)), { a.x + tw * u0, a.y }, { a.x + tw * u1, a.y + th }, { u0, 0 }, { u1, 1 }, IM_COL32(220, 235, 255, static_cast<int>(255 * al)));
						}
					}
				}
			}

			}   // (the older scene)
			// a question (Start a new game?): the scene dims and one dark field sits exactly under Skyrim's own box, so its
			// words and frame read as one panel
			if (!kEdgeMenu) {
				static float qa = 0;
				ImVec4       qb{};
				const bool   up = MenuQuestionBounds(size, qb);
				qa = std::clamp(qa + (up ? 1.0f : -1.0f) * dt * 6.0f, 0.0f, 1.0f);
				static ImVec4 last{};
				if (up) {
					last = qb;
				}
				if (qa > 0 && last.z > last.x) {
					fg->AddRectFilled({ 0, 0 }, size, IM_COL32(0, 0, 0, static_cast<int>(90 * qa)));
					const ImVec2 a{ last.x - 34 * k, last.y - 26 * k }, z{ last.z + 34 * k, last.w + 22 * k };
					fg->AddRectFilled(a, z, IM_COL32(6, 6, 9, static_cast<int>(232 * qa)), 2 * k);
					fg->AddRect(a, z, IM_COL32(118, 104, 86, static_cast<int>(160 * qa)), 2 * k, 0, 1.2f * k);
				}
			}
			// Skyrim's questions and hints laid back over the picture: only the bright words
			// (filming mode, dev 'hud 0': the trailer's ending films the menu's picture alone - no buttons, no words)
			if (g_frameSrv && g_keyPs && !DevTools::HudOff() && !(Hud::kTally && kTallyWords)) {   // (Ember Tally: none - the menu is ours entirely)
				g_keyCursor = { -1000, -1000 };
				fg->AddCallback(KeyOn, nullptr);
				fg->AddImage(ImTextureID(reinterpret_cast<std::uintptr_t>(g_frameSrv)), { 0, 0 }, size, { 0, 0 }, { 1, 1 });
				fg->AddCallback(ImDrawCallback_ResetRenderState, nullptr);
			}
			if (std::chrono::steady_clock::now() < g_menuQuietUntil) click = false, g_padAccept = 0, g_padBack = 0, g_mainAccept = 0;   // (Skyrim's page just closed: its closing press is not ours)
			if (Hud::kTally && kTallyWords && !DevTools::HudOff()) TallyMenu(fg, size, now, dt, openT, cur, click);
			else g_menuOwn = false;
			// the menu: Skyrim's own entries as words only, the way the base game shows them (no plates, no boxes): the
			// chosen word bright with a soft cold glow, the rest dim; keys and pad move Skyrim's selection, the mouse moves
			// it by hovering a word, a click or Enter does what Skyrim would
			if (!kEdgeMenu) {
				RE::GFxMovieView* mv = nullptr;
				const auto entries = ReadMainList(&mv);
				// CO-OP PARTY is one more word in the list (under LOAD); pressed, the list turns into the party's own words
				// (host / invite / join a friend / leave, and BACK), in the same style
				static bool partyMode = false;
				static std::vector<Net::FriendGame> friends;
				static float refresh = 0;
				const bool coop = Net::Available();
				if (!coop) {
					partyMode = false;
				}
				if (partyMode && (refresh -= dt) <= 0) {
					refresh = 2.0f;
					friends = Net::InLobby() ? std::vector<Net::FriendGame>{} : Net::FriendsInParties();
				}
				struct Row { std::string text; bool sel, disabled; int kind, arg; ImU32 accent; };  // kind: 0 Skyrim's (arg = its index), 1 party, 2 host, 3 invite, 4 leave, 5 join (arg = friend), 6 back
				std::vector<Row> rows;
				static int partyHover = -1;
				static bool settingsMode = false;  // The Curse of Alduin's settings, as words here too (the pad can change them)
				static bool loadMode = false;      // our own Load (every save, in our style)
				if (loadMode) {
					// (the rows give way to the panel: drawn below)
				} else if (settingsMode) {
					rows.push_back({ "First person view   <  " + std::to_string(static_cast<int>(Settings::FovFirst())) + "  >", false, false, 8, 0, 0 });
					rows.push_back({ "Third person view   <  " + std::to_string(static_cast<int>(Settings::FovThird())) + "  >", false, false, 8, 1, 0 });
					{
						char b[48];
						std::snprintf(b, sizeof(b), "Brightness   <  %.2f  >", Settings::Brightness());
						rows.push_back({ b, false, false, 8, 2, 0 });
						std::snprintf(b, sizeof(b), "ADS sensitivity   <  %.2fx  >", Settings::AdsSensitivity());
						rows.push_back({ b, false, false, 8, 3, 0 });
					}
					rows.push_back({ "Back", false, false, 6, 0, 0 });
				} else if (!partyMode) {
					for (const auto& e : entries) {
						std::string up = e.text;
						std::transform(up.begin(), up.end(), up.begin(), [](unsigned char ch) { return static_cast<char>(std::toupper(ch)); });
						rows.push_back({ e.text, false, e.disabled, up == "LOAD" ? 9 : 0, e.index, 0 });
						if (rows.back().kind == 0) rows.back().sel = e.sel;
						if (up == "LOAD") {
							if (coop) rows.push_back({ "Co-op Party", false, false, 1, 0, 0 });
							rows.push_back({ "Settings", false, false, 7, 0, 0 });
						}
					}
					if (!entries.empty() && std::none_of(rows.begin(), rows.end(), [](const Row& r) { return r.kind == 7; })) {
						if (coop) rows.push_back({ "Co-op Party", false, false, 1, 0, 0 });
						rows.push_back({ "Settings", false, false, 7, 0, 0 });
					}
				} else {
					if (!Net::InLobby()) {
						rows.push_back({ "Host a Party", false, false, 2, 0, 0 });
						for (std::size_t i = 0; i < friends.size() && i < 4; ++i) {
							rows.push_back({ "Join " + friends[i].name, false, false, 5, static_cast<int>(i), IM_COL32(120, 200, 255, 255) });
						}
					} else if (Net::IsHost()) {
						rows.push_back({ "Invite Friends", false, false, 3, 0, 0 });
						rows.push_back({ "Close the Party", false, false, 4, 0, IM_COL32(230, 110, 90, 255) });
					} else {
						rows.push_back({ "Leave " + Net::HostName() + "'s Party", false, false, 4, 0, IM_COL32(230, 110, 90, 255) });
					}
					rows.push_back({ "Back", false, false, 6, 0, 0 });
				}
				// pad / keys: our own focus walks every word; Skyrim's list follows it (or lets go on our words, so its A
				// does nothing there); the mouse takes over again as soon as it moves
				static int  padFocus = -1;
				static bool padOn = false;
				static bool lastParty = false;
				static ImVec2 lastCur{ -1, -1 };
				const int   moves = g_padMove.exchange(0), accepts = g_padAccept.exchange(0), backs = g_padBack.exchange(0), sides = g_padSide.exchange(0), wheel = g_wheel.exchange(0);
				if (lastParty != (partyMode || settingsMode)) {
					padFocus = -1, lastParty = partyMode || settingsMode;
				}
				if (std::abs(cur.x - lastCur.x) + std::abs(cur.y - lastCur.y) > 3.0f) {
					padOn = false;
				}
				lastCur = cur;
				if (moves || accepts || backs || sides) {
					if (!padOn) {
						padFocus = -1;
						for (std::size_t i = 0; i < rows.size(); ++i) {
							if (rows[i].kind == 0 && rows[i].sel) padFocus = static_cast<int>(i);
						}
						if (padFocus < 0) padFocus = 0;
					}
					padOn = true;
				}
				if (padOn && !rows.empty()) {
					padFocus = std::clamp(padFocus, 0, static_cast<int>(rows.size()) - 1);
					for (int m = 0; m < std::abs(moves); ++m) {
						int nf = padFocus;
						do {
							nf = (nf + (moves > 0 ? 1 : -1) + static_cast<int>(rows.size())) % static_cast<int>(rows.size());
						} while (rows[nf].disabled && nf != padFocus);
						padFocus = nf;
					}
					if (mv) {  // Skyrim's own selection follows ours (none while ours is on one of our words)
						RE::GFxValue list;
						if (mv->GetVariable(&list, "_root.MenuHolder.Menu_mc.MainList") && list.IsDisplayObject()) {
							const double want = rows[padFocus].kind == 0 ? rows[padFocus].arg : -1.0;
							RE::GFxValue cv;
							list.GetMember("selectedIndex", &cv);
							if (!cv.IsNumber() || cv.GetNumber() != want) {
								list.SetMember("selectedIndex", RE::GFxValue(want));
							}
						}
					}
				}
				if (loadMode) {
					if (!LoadPanel(fg, size, k, now, cur, click, moves, accepts, backs, wheel, dt)) {
						loadMode = false;
					}
					click = false;
				}
				static int hoverIdx = -1;
				static std::vector<float> glow;
				glow.resize(rows.size(), 0.0f);
				const float rowH = 54 * k;
				const float right = size.x - 110 * k;
				const float top = size.y * 0.60f - rowH * rows.size() * 0.5f;
				int hovered = -1;
				if (settingsMode) {
					Txt(fg, g_title, 22 * k, { right - Measure(g_title, 22 * k, "SETTINGS").x, top - 78 * k }, kGold, "SETTINGS", 2 * k, IM_COL32(255, 160, 60, 255));
					const std::string hint = g_padLast ? "D-pad Left / Right to change" : "Click, or Left / Right, to change";
					Txt(fg, g_body, 18 * k, { right - Measure(g_body, 18 * k, hint).x, top - 44 * k }, IM_COL32(200, 194, 180, 230), hint);
				}
				if (partyMode) {  // the party's state over its words
					const std::string st = Net::Status() + (Net::InLobby() ? "   (" + std::to_string(Net::Members() + 1) + " in party)" : "");
					const float sfs = 18 * k;
					Txt(fg, g_title, 22 * k, { right - Measure(g_title, 22 * k, "CO-OP PARTY").x, top - 78 * k }, kGold, "CO-OP PARTY", 2 * k, IM_COL32(255, 160, 60, 255));
					Txt(fg, g_body, sfs, { right - Measure(g_body, sfs, st).x, top - 44 * k }, IM_COL32(200, 194, 180, 230), st);
					const std::string hint = "Players meet in Skyrim Together; the party shares the nights.";
					Txt(fg, g_body, 14 * k, { right - Measure(g_body, 14 * k, hint).x, top + rowH * rows.size() + 14 * k }, IM_COL32(160, 154, 140, 200), hint);
				}
				for (std::size_t i = 0; i < rows.size(); ++i) {
					const auto& e = rows[i];
					const float cy = top + rowH * (i + 0.5f);
					const float stagger = std::clamp((openT - 0.25f - 0.07f * i) / 0.4f, 0.0f, 1.0f);  // they fade in one after another
					const bool  lit = padOn ? static_cast<int>(i) == padFocus : (e.kind == 0 ? e.sel : static_cast<int>(i) == partyHover);
					glow[i] += ((lit ? 1.0f : 0.0f) - glow[i]) * std::min(1.0f, dt * 10.0f);
					std::string up = e.text;
					std::transform(up.begin(), up.end(), up.begin(), [](unsigned char ch) { return static_cast<char>(std::toupper(ch)); });
					const float  fs = (27.0f + 4.0f * glow[i]) * k;
					const ImVec2 ts = Measure(g_title, fs, up);
					const ImVec2 at{ right - ts.x - (1.0f - EaseOut(stagger)) * 30 * k, cy - ts.y * 0.5f };
					const bool over = cur.x >= at.x - 12 * k && cur.x <= right + 12 * k && cur.y >= cy - rowH * 0.5f && cur.y <= cy + rowH * 0.5f && !e.disabled;
					if (over) {
						hovered = static_cast<int>(i);
					}
					ImU32 tc = e.disabled ? IM_COL32(95, 98, 106, static_cast<int>(190 * stagger)) :
					           IM_COL32(static_cast<int>(165 + 90 * glow[i]), static_cast<int>(170 + 80 * glow[i]), static_cast<int>(178 + 62 * glow[i]), static_cast<int>((205 + 50 * glow[i]) * stagger));
					if (e.accent && !e.disabled) {
						tc = (e.accent & 0x00FFFFFF) | (static_cast<ImU32>((190 + 65 * glow[i]) * stagger) << 24);
					}
					if (glow[i] > 0.02f) {  // the chosen word: a soft glow behind its letters, breathing
						const float pulse = 0.8f + 0.2f * std::sin(now * 3.0f);
						Txt(fg, g_title, fs, at, tc, up, 3.0f * k * glow[i], IM_COL32(255, 186, 80, static_cast<int>(255 * pulse * glow[i])));
					} else {
						Txt(fg, g_title, fs, at, tc, up);
					}
				}
				{  // dev: press a word by its text
					std::scoped_lock dl_(g_devPickLock);
					if (!g_devPick.empty()) {
						for (std::size_t i = 0; i < rows.size(); ++i) {
							std::string up = rows[i].text;
							std::transform(up.begin(), up.end(), up.begin(), [](unsigned char ch) { return static_cast<char>(std::toupper(ch)); });
							if (up.rfind(g_devPick, 0) == 0) {
								hovered = static_cast<int>(i), click = true;
							}
						}
						logger::info("dev: menupick '{}' -> {}", g_devPick, hovered);
						g_devPick.clear();
					}
				}
				if (padOn && padFocus >= 0 && padFocus < static_cast<int>(rows.size())) {
					if (accepts > 0 && rows[padFocus].kind != 0) {
						hovered = padFocus, click = true;  // (Skyrim's own words take A / Enter themselves)
					}
					if (backs > 0 && (partyMode || settingsMode)) {
						partyMode = settingsMode = false;
					}
					if (sides != 0 && rows[padFocus].kind == 8) {
						if (rows[padFocus].arg == 2) {
							Settings::SetBrightness(Settings::Brightness() + 0.05f * sides);
						} else if (rows[padFocus].arg == 3) {
							Settings::SetAdsSensitivity(Settings::AdsSensitivity() + 0.05f * sides);
						} else {
							const bool first = rows[padFocus].arg == 0;
							Settings::SetFov(first, (first ? Settings::FovFirst() : Settings::FovThird()) + 5.0f * sides);
						}
					}
				}
				partyHover = hovered >= 0 && rows[hovered].kind != 0 ? hovered : -1;
				if (!rows.empty()) {
					if (hovered >= 0 && hovered != hoverIdx && rows[hovered].kind == 0 && !rows[hovered].sel) {
						PressMainList(mv, rows[hovered].arg, false);
					}
					hoverIdx = hovered;
					click = click && !Net::OverlayBusy();  // a click that closed the Steam overlay is not ours
					if (click && hovered >= 0) {
						const auto& r = rows[hovered];
						switch (r.kind) {
						case 0: PressMainList(mv, r.arg, true); break;
						case 1: partyMode = true, refresh = 0; break;
						case 2: Net::HostLobby(); break;
						case 3: Net::InviteFriends(); break;
						case 4: Net::LeaveLobby(); break;
						case 5: if (r.arg < static_cast<int>(friends.size())) Net::JoinLobby(friends[r.arg].lobby); break;
						case 6: partyMode = settingsMode = false; break;
						case 7: settingsMode = true; break;
						case 9: {  // our Load: Skyrim's list lets go of its choice (its Enter / A would press it under ours)
							loadMode = true, RequestSaves();
							RE::GFxValue list;
							if (mv && mv->GetVariable(&list, "_root.MenuHolder.Menu_mc.MainList") && list.IsDisplayObject()) {
								list.SetMember("selectedIndex", RE::GFxValue(-1.0));
							}
							break;
						}
						case 8: {  // a click steps it up (round to the start past the top)
							if (r.arg == 2) {
								const float bv = Settings::Brightness() + 0.05f;
								Settings::SetBrightness(bv > Settings::kBrightMax + 1e-3f ? Settings::kBrightMin : bv);
								break;
							}
							if (r.arg == 3) {
								const float av = Settings::AdsSensitivity() + 0.05f;
								Settings::SetAdsSensitivity(av > Settings::kAdsSensMax + 1e-3f ? Settings::kAdsSensMin : av);
								break;
							}
							const bool  first = r.arg == 0;
							const float v = (first ? Settings::FovFirst() : Settings::FovThird()) + 5.0f;
							Settings::SetFov(first, v > Settings::kFovMax ? Settings::kFovMin : v);
							break;
						}
						}
						g_pressT = now, g_pressY = top + rowH * (hovered + 0.5f);
					}
				}
			}
			// a pressed word answers: a brief cold flash on it
			if (const float pt = now - g_pressT; pt >= 0 && pt < 0.35f) {
				const float a = 1.0f - pt / 0.35f;
				fg->AddCircleFilled({ size.x - 110 * k - 80 * k, g_pressY }, 90 * k * (0.6f + 0.4f * (1 - a)), IM_COL32(255, 200, 110, static_cast<int>(40 * a)), 40);
			}
			// the curtain that lifts as the menu opens
			if (fade < 1.0f) {
				fg->AddRectFilled({ 0, 0 }, size, IM_COL32(0, 0, 0, static_cast<int>(255 * (1.0f - fade))));
			}
			// our cursor, the quest ping's diamond (not while filming)
			if (cur.x >= 0 && !DevTools::HudOff()) {
				DrawPingCursor(fg, cur, k, now);
			}
		}


		// ---- (Noah, 2026-11-19: the old intro film - its narration and woodcut legend slides - "aren't being used anymore", taken
		// out) what's left is the veil: black over everything while a new character goes from the creator into the world, so
		// the start prompts (answered for you) never flash and the world fades in only once it has settled
		std::atomic<bool>                     g_filmReq{ false };   // (no film any more: always false - kept so the veil's tests read the same)
		std::atomic<bool>                     g_filmOn{ false };
		float                                 g_veil = 0;
		bool                                  g_outro = false;
		std::chrono::steady_clock::time_point g_outroStart, g_outroBusy, g_reqSince;
		std::atomic<long long>                g_holdUntilMs{ 0 };  // a new character is on its way to Riverwood: black until it stands there
		std::atomic<bool>                     g_veilNow{ false };   // black at once (no fade in)
		std::atomic<bool>                     g_filmSkipHeld{ false };
		bool                                  g_saveAfterFilm = false;  // the new character is saved once it stands in the world


		// ---- The new-game prompts answered for you: a new character always escaped with Ralof (Stormcloaks), and
		// survival mode stays off. Their message boxes are read the moment they open and pressed before they show.
		std::string GfxText(RE::GFxMovieView* a_mv, const char* a_path)
		{
			RE::GFxValue v;
			if (a_mv && a_mv->GetVariable(&v, a_path) && v.IsString()) {
				return v.GetString();
			}
			return {};
		}
		std::vector<std::string> GfxButtons(RE::GFxMovieView* a_mv)
		{
			std::vector<std::string> out;
			RE::GFxValue arr;
			if (!a_mv || !a_mv->GetVariable(&arr, "_root.MessageMenu.MessageButtons") || !arr.IsArray()) {
				return out;
			}
			for (std::uint32_t i = 0; i < arr.GetArraySize(); ++i) {
				RE::GFxValue b, t, s;
				std::string  label;
				if (arr.GetElement(i, &b) && b.IsObject()) {
					if (b.GetMember("ButtonText", &t) && t.IsObject() && t.GetMember("text", &s) && s.IsString()) {
						label = s.GetString();
					} else if (b.GetMember("label", &s) && s.IsString()) {
						label = s.GetString();
					}
				}
				out.push_back(label);
			}
			return out;
		}
		std::string Lower(std::string a) { std::transform(a.begin(), a.end(), a.begin(), [](unsigned char c) { return static_cast<char>(std::tolower(c)); }); return a; }

		void AnswerStartPrompts(RE::UI* a_ui)
		{
			static int  tries = 0;
			static bool decided = false;
			auto        m = a_ui ? a_ui->GetMenu(RE::MessageBoxMenu::MENU_NAME) : nullptr;
			if (!m || !m->uiMovie || !a_ui->IsMenuOpen(RE::MessageBoxMenu::MENU_NAME)) {
				tries = 0, decided = false;
				return;
			}
			if (decided) {
				return;
			}
			auto* mv = m->uiMovie.get();
			const std::string text = Lower(GfxText(mv, "_root.MessageMenu.MessageText.text"));
			const auto        buttons = GfxButtons(mv);
			if (text.empty() || buttons.empty()) {
				mv->SetVisible(false);  // still filling in: unseen until we know what it asks
				if (++tries > 20) {
					mv->SetVisible(true), decided = true;
					logger::info("prompts: a message box we could not read (text '{}', {} buttons)", text, buttons.size());
				}
				return;
			}
			decided = true;
			int pick = -1;
			const bool sides = text.find("befriend") != std::string::npos || text.find("escaping from helgen") != std::string::npos;
			const bool survival = text.find("survival mode") != std::string::npos && text.find("enable") != std::string::npos;
			for (int i = 0; i < static_cast<int>(buttons.size()); ++i) {
				const std::string b = Lower(buttons[i]);
				if (sides && (b.find("ralof") != std::string::npos || b.find("stormcloak") != std::string::npos)) {
					pick = i;
				}
				if (survival && (b == "no" || b.rfind("no", 0) == 0)) {
					pick = i;
				}
			}
			if ((sides || survival) && pick >= 0 && m->fxDelegate) {
				RE::GFxValue arg(static_cast<double>(pick));
				m->fxDelegate->Callback(mv, "buttonPress", &arg, 1);
				logger::info("prompts: answered '{}' with '{}' (hidden)", sides ? "who did you befriend" : "enable survival mode", buttons[pick]);
				return;
			}
			mv->SetVisible(true);
		}

		bool Init(IDXGISwapChain* a_swap)
		{
			if (g_init || g_failed) {
				return g_init;
			}
			if (FAILED(a_swap->GetDevice(__uuidof(ID3D11Device), reinterpret_cast<void**>(&g_device)))) {
				g_failed = true;
				return false;
			}
			g_device->GetImmediateContext(&g_context);
			IMGUI_CHECKVERSION();
			ImGui::CreateContext();
			auto& io = ImGui::GetIO();
			io.IniFilename = nullptr;
			io.LogFilename = nullptr;
			static const ImWchar kRanges[] = { 0x0020, 0x00FF, 0x2010, 0x205E, 0x2190, 0x21FF, 0x2200, 0x22FF, 0x25B2, 0x25C0, 0 };  // Latin + arrows + math (the wand's infinity)
			auto font = [&](const char* a_file) -> ImFont* {
				const std::string p = std::string("C:\\Windows\\Fonts\\") + a_file;
				return ::GetFileAttributesA(p.c_str()) != INVALID_FILE_ATTRIBUTES ? io.Fonts->AddFontFromFileTTF(p.c_str(), 64.0f, nullptr, kRanges) : nullptr;
			};
			// our own type (SIL Open Font License, in Data/Interface/CurseOfAlduin/fonts): Cinzel for titles and numbers,
			// Cormorant Garamond for the words; Windows' Georgia / Segoe if they are missing
			auto own = [&](const char* a_file) -> ImFont* {
				const std::string p = std::string("Data\\Interface\\CurseOfAlduin\\fonts\\") + a_file;
				return ::GetFileAttributesA(p.c_str()) != INVALID_FILE_ATTRIBUTES ? io.Fonts->AddFontFromFileTTF(p.c_str(), 64.0f, nullptr, kRanges) : nullptr;
			};
			// (Noah: "redesign the Curse of Alduin messages and pop-ups to match the font and colour of Edge's UI") with Edge UI
			// our type is Jost - a Futura of the Open Font License, the face Edge UI's menus are set in
			if (Hud::kEdgeHud) {
				g_title = own("Jost-Medium.ttf");
				g_num = own("Jost-Medium.ttf");
				g_body = own("Jost-Regular.ttf");
			}
			if (!g_title) g_title = own("Cinzel-Bold.ttf");
			if (!g_num) g_num = own("Cinzel-Medium.ttf");
			if (!g_body) g_body = own("CormorantGaramond-SemiBold.ttf");
			g_title = g_title ? g_title : font("georgiab.ttf");
			g_num = g_num ? g_num : font("seguisb.ttf");
			g_body = g_body ? g_body : font("segoeui.ttf");
			g_font = g_title ? g_title : font("impact.ttf");
			if (!g_font) {
				g_font = io.Fonts->AddFontDefault();
			}
			g_title = g_title ? g_title : g_font;
			g_num = g_num ? g_num : g_font;
			g_body = g_body ? g_body : g_font;
			// (Noah, Nov 28: the subtitles "nordic like how Edge UI's subtitles looked ... make sure the text font is consistent among the
			// entire UI" - "Everything" in one face; his pick of the free ones, Philosopher, the nearest to Edge UI's Berserker, which
			// isn't ours to ship) every word we draw: titles, menu words, numbers, subtitles and running text (SIL Open Font License)
			// (Philosopher has no arrows, triangles or infinity: Inter's are merged in behind each face for those few)
			auto merge = [&]() {
				ImFontConfig cfg;
				cfg.MergeMode = true;
				const std::string p = "Data\\Interface\\CurseOfAlduin\\fonts\\Inter-Regular.ttf";
				if (::GetFileAttributesA(p.c_str()) != INVALID_FILE_ATTRIBUTES) io.Fonts->AddFontFromFileTTF(p.c_str(), 64.0f, &cfg, kRanges);
			};
			if (auto* ph = own("Philosopher-Regular.ttf")) {
				merge();
				auto* phb = own("Philosopher-Bold.ttf");
				if (phb) merge();
				g_hf = ph, g_inter = ph, g_body = ph;
				g_hfb = phb ? phb : ph, g_title = g_hfb, g_num = g_hfb, g_font = g_hfb;
			} else {
				g_hf = own("BarlowCondensed-SemiBold.ttf");
				g_hfb = own("BarlowCondensed-Bold.ttf");
				g_inter = own("Inter-Regular.ttf");
			}
			g_cinzel = own("Cinzel-Regular.ttf"), g_cinzelB = own("Cinzel-Bold.ttf");   // (Dec 19: the new main menu's title and words)
			logger::info("hud: the UI's type: {}", g_hf && g_hf == g_inter ? "Philosopher" : "Barlow Condensed + Inter (Philosopher missing)");
			if (!ImGui_ImplDX11_Init(g_device, g_context)) {
				g_failed = true;
				logger::error("hud: ImGui DX11 init failed");
				return false;
			}
			int icons = 0;
			for (std::size_t i = 0; i < gen::kPerks.size(); ++i) {
				const auto path = L"Data\\Interface\\CurseOfAlduin\\" + std::wstring(gen::kPerks[i].id.begin(), gen::kPerks[i].id.end()) + L".png";
				if (SUCCEEDED(DirectX::CreateWICTextureFromFile(g_device, path.c_str(), nullptr, &g_perkIcons[i]))) {
					++icons;
				}
			}
			for (int e = 0; e < 8; ++e) {
				const std::string_view n = Arcana::ElementName(e);
				const auto path = L"Data\\Interface\\CurseOfAlduin\\el_" + std::wstring(n.begin(), n.end()) + L".png";
				DirectX::CreateWICTextureFromFile(g_device, path.c_str(), nullptr, &g_elementIcons[e]);
				static constexpr const wchar_t* kSchools[5] = { L"destruction", L"conjuration", L"restoration", L"alteration", L"illusion" };
				for (int sc = 0; sc < 5; ++sc) {
					const auto sp = std::wstring(L"Data\\Interface\\CurseOfAlduin\\sc_") + kSchools[sc] + L"_" + std::wstring(n.begin(), n.end()) + L".png";
					DirectX::CreateWICTextureFromFile(g_device, sp.c_str(), nullptr, &g_schoolIcons[sc][e]);
				}
			}
			const bool bg = SUCCEEDED(DirectX::CreateWICTextureFromFile(g_device, L"Data\\Interface\\CurseOfAlduin\\menu_bg.png", nullptr, &g_menuBg));
			DirectX::CreateWICTextureFromFile(g_device, L"Data\\Interface\\CurseOfAlduin\\menu_fog.png", nullptr, &g_menuFog);
			DirectX::CreateWICTextureFromFile(g_device, L"Data\\Interface\\CurseOfAlduin\\mapicons.png", nullptr, &g_mapIcons);  // the map's marker icons (tools/mapicons.py)
			for (auto [file, tex] : { std::pair{ L"menu_sky.jpg", &g_mSky }, { L"menu_clouds.png", &g_mClouds }, { L"menu_aurora.png", &g_mAurora },
					 { L"menu_far.png", &g_mFar }, { L"menu_mid.png", &g_mMid }, { L"menu_near.png", &g_mNear }, { L"menu_groundfog.png", &g_mGroundFog }, { L"menu_clouds2.png", &g_mClouds2 } }) {
				DirectX::CreateWICTextureFromFile(g_device, (std::wstring(L"Data\\Interface\\CurseOfAlduin\\") + file).c_str(), nullptr, tex);
			}
			DirectX::CreateWICTextureFromFile(g_device, L"Data\\Interface\\CurseOfAlduin\\menu_title.png", nullptr, &g_mTitle);
			DirectX::CreateWICTextureFromFile(g_device, L"Data\\Interface\\CurseOfAlduin\\menu_title_shine.png", nullptr, &g_mTitleShine);
			for (auto [file, tex] : { std::pair{ L"menu_shrine_ground.png", &g_sGround }, { L"menu_shrine_glow.png", &g_sGlow }, { L"menu_crystal.png", &g_sCrystal }, { L"menu_softglow.png", &g_sSoft }, { L"menu_mountains.png", &g_sMtn }, { L"menu_lake_refl.png", &g_sRefl }, { L"menu_lake.png", &g_sLake }, { L"menu_aurora2.png", &g_sAurora }, { L"menu_lake_life.png", &g_sLife }, { L"menu_motes.png", &g_sMotes } }) {
				DirectX::CreateWICTextureFromFile(g_device, (std::wstring(L"Data\\Interface\\CurseOfAlduin\\") + file).c_str(), nullptr, tex);
			}
			DirectX::CreateWICTextureFromFile(g_device, L"Data\\Interface\\CurseOfAlduin\\menu_rock_turn.png", nullptr, &g_sRockTurn);
			DirectX::CreateWICTextureFromFile(g_device, L"Data\\Interface\\CurseOfAlduin\\menu_rock_turn_r.png", nullptr, &g_sRockTurnR);
			g_sRockSheet[0] = g_sRockTurn, g_sRockSheetR[0] = g_sRockTurnR, g_sCrystalSheet[0] = g_sCrystal;
			DirectX::CreateWICTextureFromFile(g_device, L"Data\\Interface\\CurseOfAlduin\\menu_rock_turn_2.png", nullptr, &g_sRockSheet[1]);
			DirectX::CreateWICTextureFromFile(g_device, L"Data\\Interface\\CurseOfAlduin\\menu_rock_turn_2_r.png", nullptr, &g_sRockSheetR[1]);
			DirectX::CreateWICTextureFromFile(g_device, L"Data\\Interface\\CurseOfAlduin\\menu_rock_turn_3.png", nullptr, &g_sRockSheet[2]);
			DirectX::CreateWICTextureFromFile(g_device, L"Data\\Interface\\CurseOfAlduin\\menu_rock_turn_3_r.png", nullptr, &g_sRockSheetR[2]);
			DirectX::CreateWICTextureFromFile(g_device, L"Data\\Interface\\CurseOfAlduin\\menu_crystal2.png", nullptr, &g_sCrystalSheet[1]);
			DirectX::CreateWICTextureFromFile(g_device, L"Data\\Interface\\CurseOfAlduin\\menu_crystal3.png", nullptr, &g_sCrystalSheet[2]);
			DirectX::CreateWICTextureFromFile(g_device, L"Data\\Interface\\CurseOfAlduin\\menu_crystal4.png", nullptr, &g_sCrystalSheet[3]);
			for (int i = 0; i < 9; ++i) {
				DirectX::CreateWICTextureFromFile(g_device, (L"Data\\Interface\\CurseOfAlduin\\menu_shard" + std::to_wstring(i) + L".png").c_str(), nullptr, &g_sShard[i]);
				DirectX::CreateWICTextureFromFile(g_device, (L"Data\\Interface\\CurseOfAlduin\\menu_shard" + std::to_wstring(i) + L"_r.png").c_str(), nullptr, &g_sShardR[i]);
			}
			DirectX::CreateWICTextureFromFile(g_device, L"Data\\Interface\\CurseOfAlduin\\frame.png", nullptr, &g_frame);
			DirectX::CreateWICTextureFromFile(g_device, L"Data\\Interface\\CurseOfAlduin\\cursor_moonlit.png", nullptr, &g_cursorTex);
			DirectX::CreateWICTextureFromFile(g_device, L"Data\\Interface\\CurseOfAlduin\\cursor_diary.png", nullptr, &g_ddCursorTex);
			logger::info("hud: cursor - {}", g_ddCursorTex ? "Dear Diary's (cursor_diary.png), on every screen" : "ours (no cursor_diary.png)");
			DirectX::CreateWICTextureFromFile(g_device, L"Data\\Interface\\CurseOfAlduin\\flame_ring.png", nullptr, &g_flame);
			DirectX::CreateWICTextureFromFile(g_device, L"Data\\Interface\\CurseOfAlduin\\menu_fire.png", nullptr, &g_fire);
			DirectX::CreateWICTextureFromFile(g_device, L"Data\\Interface\\CurseOfAlduin\\essence.png", nullptr, &g_essence);
			DirectX::CreateWICTextureFromFile(g_device, g_context, L"Data\\Interface\\CurseOfAlduin\\debuffs.png", nullptr, &g_debuffIcons);   // (Dec 18: mip-mapped, drawn small)
			DirectX::CreateWICTextureFromFile(g_device, g_context, L"Data\\Interface\\CurseOfAlduin\\tally.png", nullptr, &g_tallyTex);   // (Dec 10: mip-mapped, so its edges stay smooth drawn small)
			DirectX::CreateWICTextureFromFile(g_device, L"Data\\Interface\\CurseOfAlduin\\altaricons.png", nullptr, &g_altarIcons);
			for (std::size_t i = 0; i < gen::kTrials.size() && i < 12; ++i) {   // (Dec 19) the trial cards, mip-mapped (drawn small)
				const std::wstring tp = L"Data\\Interface\\CurseOfAlduin\\trial_" + std::wstring(gen::kTrials[i].id.begin(), gen::kTrials[i].id.end()) + L".jpg";
				DirectX::CreateWICTextureFromFile(g_device, g_context, tp.c_str(), nullptr, &g_trialCards[i]);
			}
			static constexpr const wchar_t* kPillarPic[5] = { L"bane", L"regalia", L"bones", L"endless", L"again" };
			for (int i = 0; i < 5; ++i)
				DirectX::CreateWICTextureFromFile(g_device, g_context, (std::wstring(L"Data\\Interface\\CurseOfAlduin\\pillar_") + kPillarPic[i] + L".jpg").c_str(), nullptr, &g_pillarCards[i]);
			static constexpr const wchar_t* kWhisperPic[6] = { L"altar", L"ossuary", L"spear", L"wand", L"forging", L"main" };
			for (int i = 0; i < 6; ++i)
				DirectX::CreateWICTextureFromFile(g_device, g_context, (std::wstring(L"Data\\Interface\\CurseOfAlduin\\whisper_") + kWhisperPic[i] + L".jpg").c_str(), nullptr, &g_whisperCards[i]);
			DirectX::CreateWICTextureFromFile(g_device, L"Data\\Interface\\CurseOfAlduin\\paintedicons.png", nullptr, &g_paintedIcons);
			DirectX::CreateWICTextureFromFile(g_device, L"Data\\Interface\\CurseOfAlduin\\itememblems.png", nullptr, &g_itemEmblems);
			DirectX::CreateWICTextureFromFile(g_device, L"Data\\Interface\\CurseOfAlduin\\bloodmoon.png", nullptr, &g_moon);
			DirectX::CreateWICTextureFromFile(g_device, L"Data\\Interface\\CurseOfAlduin\\divider.png", nullptr, &g_divider);
			g_init = true;
			logger::info("hud: ready ({} perk icons, menu art {})", icons, bg);
			return true;
		}


		// ---- The Codex (Noah: the lore and the guide easier to read than a book): reading one of our books opens this over
		// Skyrim's book, which is hidden. (Noah: "both of these books should have a matching UI for Edge's UI") Edge UI's
		// look: a smoked charcoal room, the books as tabs, the chapters down the left in a dark glass pane with bronze
		// hairlines, the chapter on a second pane in warm off-white, its woodcut on a small parchment plate. Two books:
		// The Curse of Alduin (0) and your class's guide (1-4), whose 'Your Progress' page is drawn live.
		// Wheel or W/S scroll, A/D or the list change chapter, Q/E or the tabs change book, Esc closes.
		int                       g_cxOpenBook = -1;  // the book being read (-1: none)
		int                       g_cxGuide = 0;      // the class guide beside the lore (1-4; 0 none yet)
		int                       g_cxCh = 0;         // its chapter (index into codex::kChapters)
		float                     g_cxY = 0, g_cxYGoal = 0, g_cxH = 0;
		std::unordered_map<std::string, std::pair<ID3D11ShaderResourceView*, ImVec2>> g_cxArt;
		std::vector<int> CodexChapters(int a_book);
		int              g_cxPage = -1;  // a freed city's page open beside the books (5+), -1 none
		int CodexBookOf(const RE::TESObjectBOOK* a_book)
		{
			if (!a_book || !a_book->GetFile(0) || a_book->GetFile(0)->GetFilename() != gen::kPlugin) {
				return -1;
			}
			const auto local = a_book->GetLocalFormID();
			if (local == gen::kDirgeBook) return 0;
			for (int c = 0; c < 4; ++c) {
				if (local == gen::kClassGuides[c]) return 1 + c;
			}
			if (local == gen::kGuideBook) return Classes::Get() >= 0 ? 1 + Classes::Get() : 0;  // (the old Survivor's Guide: your class's guide now, or the lore)
			for (int t = 0; t < static_cast<int>(gen::kEchoPages.size()); ++t) {
				if (local == gen::kEchoPages[t] && 5 + t < static_cast<int>(codex::kBooks.size()) && !CodexChapters(5 + t).empty()) return 5 + t;  // (Noah) a freed city's page
			}
			return -1;
		}
		std::vector<int> CodexChapters(int a_book)
		{
			std::vector<int> out;
			for (int i = 0; i < static_cast<int>(codex::kChapters.size()); ++i) {
				if (codex::kChapters[i].book == a_book) {
					out.push_back(i);
				}
			}
			return out;
		}

		// a paragraph with <b> and <i>, wrapped word by word; returns its height
		float RichText(ImDrawList* dl, std::string_view a_text, ImVec2 a_at, float a_width, float px, bool a_draw)
		{
			constexpr ImU32 kInk = IM_COL32(214, 220, 227, 255), kBold = IM_COL32(232, 198, 120, 255), kItal = IM_COL32(164, 172, 182, 255);  // (Dec 24: the altar's silver, its gold)
			bool  bold = false, ital = false;
			float x = 0, y = 0;
			const float lineH = px * 1.42f;
			std::string word;
			auto flush = [&](bool a_space) {
				if (word.empty()) {
					if (a_space) x += Measure(g_body, px, " ").x;
					return;
				}
				ImFont*     f = bold ? g_title : g_body;
				const float w = Measure(f, px, word).x;
				if (x > 0 && x + w > a_width) {
					x = 0, y += lineH;
				}
				if (a_draw) {
					dl->AddText(f, px, { a_at.x + x, a_at.y + y }, bold ? kBold : ital ? kItal : kInk, word.c_str());
				}
				x += w;
				if (a_space) x += Measure(g_body, px, " ").x;
				word.clear();
			};
			for (std::size_t i = 0; i < a_text.size(); ++i) {
				const char c = a_text[i];
				if (c == '<') {
					const auto end = a_text.find('>', i);
					if (end != std::string_view::npos) {
						const auto tag = a_text.substr(i, end - i + 1);
						flush(false);
						if (tag == "<b>") bold = true;
						else if (tag == "</b>") bold = false;
						else if (tag == "<i>") ital = true;
						else if (tag == "</i>") ital = false;
						i = end;
						continue;
					}
				}
				if (c == ' ') {
					flush(true);
				} else {
					word += c;
				}
			}
			flush(false);
			return y + lineH;
		}

		// ---- (Noah: "redesign the UI ... into something more simplified and interactive, similar to the Echo Altar UI, instead
		// of just a bunch of text laid out") two layouts, from the mockups he picked:
		//   the class books (A): the five books as tabs over a title row; the sections listed down the left like the Echo
		//   Altar's rows; the chosen one on the right as short bullet lines - "Your Progress" first, drawn live: your nights,
		//   cities, Essence and wonder as tiles, then your kit with its tier pips and next price
		//   the lore (C): the chapters as a timeline across the top, the chapter's painting on the left (a painting from the
		//   Lore Load Screens mod, read from its own files - "do 1"), its lines as bullets on the right
		// Each bullet is a paragraph's first sentence; Enter / A shows every paragraph whole, a click shows one.
		std::atomic<int> g_cxFull{ 0 };  // Enter / A pressed since the last frame
		bool             g_cxShowAll = false;
		std::unordered_set<std::string> g_cxOpenPara;  // (the paragraphs opened by a click: chapter + index)
		std::string Strip(std::string_view a_s)
		{
			std::string o;
			for (std::size_t i = 0; i < a_s.size(); ++i) {
				if (a_s[i] == '<') { const auto e = a_s.find('>', i); if (e != std::string_view::npos) { i = e; continue; } }
				o += a_s[i];
			}
			return o;
		}
		// a paragraph's first sentence, its tags kept balanced
		std::string ShortLine(std::string_view a_p)
		{
			std::size_t cut = std::string_view::npos;
			int         depth = 0;
			for (std::size_t i = 0; i + 1 < a_p.size(); ++i) {
				if (a_p[i] == '<') { const auto e = a_p.find('>', i); if (e == std::string_view::npos) break; depth += a_p[i + 1] == '/' ? -1 : 1; i = e; continue; }
				if ((a_p[i] == '.' || a_p[i] == '!' || a_p[i] == '?') && a_p[i + 1] == ' ' && i > 20) { cut = i + 1; break; }
				if (a_p[i] == ':' && a_p[i + 1] == ' ' && i > 60) { cut = i; break; }
			}
			std::string o(cut == std::string_view::npos ? a_p : a_p.substr(0, cut));
			if (Strip(o).size() > 170) {   // (a long first sentence: cut at a word near 160 letters)
				std::string s;
				int         n = 0;
				bool        b = false, it = false;
				for (std::size_t i = 0; i < o.size(); ++i) {
					if (o[i] == '<') { const auto e = o.find('>', i); const auto tag = o.substr(i, e - i + 1); b = tag == "<b>" ? true : tag == "</b>" ? false : b; it = tag == "<i>" ? true : tag == "</i>" ? false : it; s += tag; i = e; continue; }
					if (o[i] == ' ' && n > 150) { s += "..."; break; }
					s += o[i], ++n;
				}
				if (b) s += "</b>";
				if (it) s += "</i>";
				o = s;
			}
			if (cut != std::string_view::npos && a_p[cut] == ':') o += "...";
			// unbalanced (a cut inside bold): close it
			const auto opens = [&](std::string_view t) { std::size_t c = 0, p = 0; while ((p = o.find(t, p)) != std::string::npos) ++c, p += t.size(); return c; };
			if (opens("<b>") > opens("</b>")) o += "</b>";
			if (opens("<i>") > opens("</i>")) o += "</i>";
			return o;
		}
		bool LoreArtOwn(int) { return true; }   // (Dec 20: every chapter's picture ours, whole 16:9)
		// the lore's paintings (Lore Load Screens' own files): each chapter's, by its place in the book
		ID3D11ShaderResourceView* LoreArt(int a_index)
		{
			// (Dec 20: his ElevenLabs pictures in place of Lore-Based Loading Screens' paintings - references/cards/codex_*.png)
			static constexpr const char* kArt[8] = { "codex_account", "codex_whathappened", "codex_thedead", "codex_echoaltars", "codex_wakingaltar", "codex_dragonbornroad", "codex_holds", "codex_epilogue" };
			static std::array<ID3D11ShaderResourceView*, 8> tex{};
			static std::array<bool, 8> tried{};
			if (a_index < 0 || a_index >= 8 || !g_device) return nullptr;
			if (!tried[a_index]) {
				tried[a_index] = true;
				// (Noah, 2026-11-23: "change the images for the Echo Altars and Waking an Altar tabs" - "our own Echo Altar") those
				// two are the mod's own altar, rendered (tools/codexaltar.py): full 16:9 pictures, no bars
				// (Noah, Dec 20: "none of the images in the Curse of Alduin book are shown" - every chapter had been sent to the two old altar
				// renders' paths, moved out on Dec 13) each chapter's own picture, Interface\CurseOfAlduin\<name>.jpg
				const std::wstring path = L"Data\\Interface\\CurseOfAlduin\\" + std::wstring(kArt[a_index], kArt[a_index] + std::strlen(kArt[a_index])) + L".jpg";
				ID3D11Resource* res = nullptr;
				if (SUCCEEDED(DirectX::CreateWICTextureFromFile(g_device, g_context, path.c_str(), &res, &tex[a_index])) && res) res->Release();
				logger::info("hud: the Codex's painting for chapter {} ({}) {}", a_index, kArt[a_index], tex[a_index] ? "loaded" : "not found");
			}
			return tex[a_index];
		}

#include "DebuffInfo.inl"   // (Dec 18: the debuffs' names, what they do, and who lays them)
#include "HudMenus.inl"
#include "HudTester.inl"
		void DrawCodex(ImVec2 size, float now, int clicks)
		{
			auto*       dl = ImGui::GetForegroundDrawList();
			LoadStone();
			ImFont* const g_title = StoneUi::T();   // (Dec 24: the altar's stone look)
			constexpr ImU32 kGold = IM_COL32(120, 235, 145, 255), kParch = IM_COL32(230, 235, 240, 255), kPrice = IM_COL32(232, 198, 120, 255), kRune = IM_COL32(70, 150, 92, 255);
			const float k = size.y / 1080.0f;
			const ImVec2 cur = g_cursor;
			auto hover = [&](ImVec2 a, ImVec2 b) { return cur.x >= a.x && cur.x <= b.x && cur.y >= a.y && cur.y <= b.y; };
			bool click = clicks > 0;
			constexpr ImU32 kMuted = IM_COL32(160, 168, 178, 255), kLine = IM_COL32(70, 76, 82, 255), kCard = IM_COL32(12, 14, 15, 236), kInk2 = IM_COL32(200, 207, 215, 255);
			// the books: the lore and the four class guides as tabs (a freed city's page beside them when one was opened)
			std::vector<int> books{ 0, 1, 2, 3, 4 };
			if (g_cxPage >= 5) books.push_back(g_cxPage);
			if (const int b = g_cxBook.exchange(0); b != 0) {
				const auto it = std::find(books.begin(), books.end(), g_cxOpenBook);
				const int  i = it == books.end() ? 0 : static_cast<int>(it - books.begin());
				const int  n = static_cast<int>(books.size());
				g_cxOpenBook = books[((i + b) % n + n) % n];
				g_cxCh = -1, g_cxY = g_cxYGoal = 0;
			}
			const bool lore = g_cxOpenBook == 0 || g_cxOpenBook >= 5;
			// a class book: "Your Progress" first
			auto chs = CodexChapters(g_cxOpenBook);
			if (chs.empty()) return;
			if (!lore) {
				std::stable_partition(chs.begin(), chs.end(), [](int c) { return codex::kChapters[c].image == "@progress"; });
			}
			int at = static_cast<int>(std::find(chs.begin(), chs.end(), g_cxCh) - chs.begin());
			if (at >= static_cast<int>(chs.size())) at = 0, g_cxCh = chs[0];
			if (const int d = g_cxChapter.exchange(0); d != 0) {
				at = std::clamp(at + d, 0, static_cast<int>(chs.size()) - 1);
				g_cxCh = chs[at], g_cxY = g_cxYGoal = 0;
			}
			if (g_cxFull.exchange(0) % 2) g_cxShowAll = !g_cxShowAll;
			{   // (his Sounds tab) a page turned: another book or chapter opened in the Codex
				static int lastBook = -2, lastCh = -2;
				if ((g_cxOpenBook != lastBook || g_cxCh != lastCh) && lastBook != -2 && g_cxOpenBook >= 0) Audio::Ui(gen::Sound::sx_ui_page, 0.7f);
				lastBook = g_cxOpenBook, lastCh = g_cxCh;
			}
			g_cxYGoal += g_cxScroll.exchange(0) * 70.0f * k;

			// the room
			dl->AddRectFilled({ 0, 0 }, size, IM_COL32(3, 4, 5, 205));
			const float W = std::min(size.x - 190 * k, 1560 * k), H = 890 * k;
			const ImVec2 o{ (size.x - W) * 0.5f, (size.y - H) * 0.5f };
			{   // the slab, and the stone smoothed dark under the words
				const float gx = 88 * k, gy = 50 * k;
				StoneSlab(dl, { o.x - gx, o.y - gy }, { o.x + W + gx, o.y + H + gy }, kGold);
				const ImU32 c = IM_COL32(6, 8, 9, 176), z = IM_COL32(6, 8, 9, 0);
				const float f = 30 * k;
				const ImVec2 a{ o.x - 6 * k, o.y }, b{ o.x + W + 6 * k, o.y + H - 6 * k };
				dl->AddRectFilled(a, b, c);
				dl->AddRectFilledMultiColor({ a.x - f, a.y }, { a.x, b.y }, z, c, c, z);
				dl->AddRectFilledMultiColor({ b.x, a.y }, { b.x + f, b.y }, c, z, z, c);
				dl->AddRectFilledMultiColor({ a.x, a.y - f }, { b.x, a.y }, z, z, c, c);
				dl->AddRectFilledMultiColor({ a.x, b.y }, { b.x, b.y + f }, c, c, z, z);
			}
			auto pickChapter = [&](int j) { at = j, g_cxCh = chs[j], g_cxY = g_cxYGoal = 0; };

			// ---- row 1: the five books, evenly spaced, the open one bronze with a bar under it
			{
				const float tabH = 46 * k, gap = 8 * k;
				const int   n = static_cast<int>(books.size());
				const float tw = (W - 60 * k - gap * (n - 1)) / n;
				static constexpr const char* kTab[5] = { "CURSE OF ALDUIN", "NECROMANCER", "BATTLE-MAGE", "ALCHEMIST", "DOOMCALLER" };
				for (int i = 0; i < n; ++i) {
					const int    b = books[i];
					const ImVec2 a{ o.x + i * (tw + gap), o.y }, z{ a.x + tw, o.y + tabH };
					const bool   on = b == g_cxOpenBook, hv = hover(a, z);
					const std::string t = b < 5 ? kTab[b] : Upper(std::string(codex::kBooks[b]).substr(0, 40));
					TxtC(dl, on ? g_title : StoneUi::H(), 17 * k, (a.x + z.x) * 0.5f, a.y + 12 * k, on || hv ? kParch : kMuted, t, on ? 1.5f * k : 0.0f, Fade(kGold, 0.6f));
					dl->AddRectFilled({ a.x, z.y - 2 * k }, { z.x, z.y }, on ? kGold : kLine);
					if (hv && click && !on) g_cxOpenBook = b, g_cxCh = -1, g_cxY = g_cxYGoal = 0, click = false;
				}
				// close
				const ImVec2 c{ o.x + W - 22 * k, o.y + tabH * 0.5f };
				const bool   hv = hover({ c.x - 22 * k, c.y - 22 * k }, { c.x + 22 * k, c.y + 22 * k });
				dl->AddLine({ c.x - 10 * k, c.y - 10 * k }, { c.x + 10 * k, c.y + 10 * k }, hv ? kGold : kMuted, 1.6f * k);
				dl->AddLine({ c.x + 10 * k, c.y - 10 * k }, { c.x - 10 * k, c.y + 10 * k }, hv ? kGold : kMuted, 1.6f * k);
				if (hv && click) {
					if (auto* q = RE::UIMessageQueue::GetSingleton()) q->AddMessage(RE::BookMenu::MENU_NAME, RE::UI_MESSAGE_TYPE::kHide, nullptr);
					click = false;
				}
			}
			// ---- row 2: the book's title on the left, what it is on the right, on one line
			const float row2 = o.y + 66 * k;
			{
				static constexpr const char* kSchool[5] = { "THE GREYBEARD'S ACCOUNT", "SCHOOL: CONJURATION", "SCHOOL: DESTRUCTION", "SCHOOL: ALCHEMY", "SCHOOL: SHOUTS OF SHADOW" };
				Txt(dl, g_title, 30 * k, { o.x, row2 }, kParch, Upper(std::string(codex::kBooks[g_cxOpenBook])), 1.0f * k, IM_COL32(0, 0, 0, 255));
				const std::string r = g_cxOpenBook < 5 ? kSchool[g_cxOpenBook] : "A FREED ALTAR'S PAGE";
				const float       rw = Measure(g_title, 18 * k, r).x;
				Txt(dl, g_title, 18 * k, { o.x + W - rw, row2 + 12 * k }, kMuted, r);
				dl->AddRectFilledMultiColor({ o.x, row2 + 52 * k }, { o.x + W * 0.5f, row2 + 53.2f * k }, Fade(kGold, 0.9f), Fade(kGold, 0.4f), Fade(kGold, 0.4f), Fade(kGold, 0.9f));
				dl->AddRectFilledMultiColor({ o.x + W * 0.5f, row2 + 52 * k }, { o.x + W, row2 + 53.2f * k }, Fade(kGold, 0.4f), Fade(kGold, 0.0f), Fade(kGold, 0.0f), Fade(kGold, 0.4f));
			}
			const float top = row2 + 76 * k, bottom = o.y + H - 34 * k;

			// the chapter's bullets, from (x0, y) in a column w wide; returns the y after them
			auto bullets = [&](const codex::Chapter& ch, float x0, float y, float w, float a_room) {
				// (Dec 24: a page whose every word fits is shown whole; only a longer one opens on its first sentences)
				float all = 0;
				for (const auto& q : ch.paras) all += RichText(dl, q, { 0, 0 }, w - 26 * k, 21 * k, false) + 12 * k;
				const bool fits = all <= a_room;
				// (Noah: "the reveal ... slowly as the echo altars are freed") a line opening {freed>=N} is still blank until N altars
				// are free: one muted line says the page has more to give
				const int freedNow = Classes::Codex().freed;
				bool      blank = false;
				for (int i = 0; i < static_cast<int>(ch.paras.size()); ++i) {
					std::string_view para = ch.paras[i];
					if (para.starts_with("{freed>=")) {
						const auto close = para.find('}');
						const int  need = close != std::string_view::npos ? std::atoi(std::string(para.substr(8, close - 8)).c_str()) : 0;
						if (freedNow < need) { blank = true; continue; }
						para.remove_prefix(close + 1);
					}
					const std::string key = std::to_string(g_cxCh) + ":" + std::to_string(i);
					const bool        whole = fits || g_cxShowAll || g_cxOpenPara.contains(key);
					const std::string shortL = ShortLine(para);
					const bool        more = !fits && Strip(shortL).size() + 4 < Strip(para).size();
					const std::string text = whole || !more ? std::string(para) : shortL;
					const float       h = RichText(dl, text, { x0 + 26 * k, y }, w - 26 * k, 21 * k, false);
					const ImVec2      a{ x0, y - 4 * k }, z{ x0 + w, y + h };
					const bool        hv = more && hover(a, z);
					if (hv) dl->AddRectFilled(a, z, IM_COL32(255, 255, 255, 10));
					dl->AddRectFilled({ x0 + 4 * k, y + 9 * k }, { x0 + 12 * k, y + 17 * k }, more && !whole ? kGold : Fade(kGold, 0.55f));
					RichText(dl, text, { x0 + 26 * k, y }, w - 26 * k, 21 * k, true);
					if (hv && click) {
						if (g_cxOpenPara.contains(key)) g_cxOpenPara.erase(key); else g_cxOpenPara.insert(key);
						click = false;
					}
					y += h + 12 * k;
				}
				if (blank) {
					y += 4 * k;
					y += RichText(dl, "<i>The rest of this page is still blank. Free more Echo Altars and the ink returns.</i>", { x0 + 26 * k, y }, w - 26 * k, 19 * k, true) + 12 * k;
				}
				return y;
			};

			if (!lore) {
				// ---- (A) the sections down the left, like the Echo Altar's rows
				const float lw = 330 * k;
				float       ly = top;
				for (int j = 0; j < static_cast<int>(chs.size()); ++j) {
					const auto&  ch = codex::kChapters[chs[j]];
					const ImVec2 a{ o.x, ly }, z{ o.x + lw, ly + 48 * k };
					const bool   on = j == at, hv = hover(a, z);
					StoneCard(dl, a, z, k, on);
					if (hv && !on) dl->AddRectFilled({ a.x + 6 * k, a.y + 4 * k }, { z.x - 6 * k, z.y - 4 * k }, IM_COL32(255, 255, 255, 14));
					const std::string t = ch.image == "@progress" ? "YOUR PROGRESS" : ch.image == "@debuffs" ? "DEBUFFS" : Upper(std::string(ch.title));
					Txt(dl, on ? g_title : StoneUi::H(), 16 * k, { a.x + 18 * k, a.y + 14 * k }, on || hv ? kParch : kInk2, t);
					if (hv && click) pickChapter(j), click = false;
					ly += 54 * k;
				}
				Txt(dl, g_body, 16 * k, { o.x, bottom - 4 * k }, kMuted,
					g_padLast ? "D-pad Up/Down  section   \xC2\xB7   D-pad Left/Right  tab   \xC2\xB7   " + Hud::PadWord("A") + "  whole text   \xC2\xB7   " + Hud::PadWord("B") + "  back"
					          : std::string("W S  section   \xC2\xB7   A D  tab   \xC2\xB7   Wheel  scroll   \xC2\xB7   Enter  whole text   \xC2\xB7   Esc  back"));
				// ---- the chosen section on the right
				const ImVec2 pa{ o.x + lw + 28 * k, top }, pz{ o.x + W, bottom - 28 * k };
				const auto&  ch = codex::kChapters[g_cxCh];
				const float  viewTop = pa.y, viewBot = pz.y;
				const float  maxY = std::max(0.0f, g_cxH - (viewBot - viewTop));
				g_cxYGoal = std::clamp(g_cxYGoal, 0.0f, maxY);
				g_cxY += (g_cxYGoal - g_cxY) * std::min(1.0f, ImGui::GetIO().DeltaTime * 14.0f);
				dl->PushClipRect({ pa.x - 2 * k, viewTop - 6 * k }, { pz.x + 2 * k, viewBot }, true);
				float       y = viewTop - g_cxY;
				const float w = pz.x - pa.x;
				if (ch.image == "@debuffs") {
					// (Dec 18, his pick "A legend page") every debuff: his emblem, its name, what it does
					y += RichText(dl, "Each mark over a foe's health bar is a debuff on it; the white ring round it drains as it wears off. Your weapons' and spells' cards show which they lay and for how long.", { pa.x, y }, w, 19 * k, true) + 18 * k;
					for (int d = 0; d < Gun::kDebuffKinds; ++d) {
						const ImVec2 a{ pa.x, y }, z{ pa.x + w, y + 64 * k };
						StoneCard(dl, a, z, k, false);
						const float r = 25 * k;
						const ImVec2 c{ a.x + 18 * k + r, a.y + 32 * k };
						if (g_debuffIcons) {
							const float u0 = static_cast<float>(d % 4) * 0.25f, v0 = static_cast<float>(d / 4) * 0.25f;
							dl->AddImage(ImTextureID(reinterpret_cast<std::uintptr_t>(g_debuffIcons)), { c.x - r, c.y - r }, { c.x + r, c.y + r }, { u0, v0 }, { u0 + 0.25f, v0 + 0.25f });
						}
						Txt(dl, g_title, 20 * k, { c.x + r + 18 * k, a.y + 10 * k }, kParch, kDebuffNames[d].name);
						Txt(dl, g_body, 15 * k, { c.x + r + 18 * k, a.y + 36 * k }, kMuted, kDebuffNames[d].does);
						y += 72 * k;
					}
					g_cxH = y + g_cxY - viewTop;
				} else if (ch.image == "@progress") {
					const auto snap = Classes::Codex();
					const int  bookCls = g_cxOpenBook - 1;
					// the four tiles
					const float tw = (w - 3 * 14 * k) / 4;
					const std::string vals[4] = { std::to_string(snap.nights), fmt::format("{} / {}", snap.freed, gen::kTowns.size()), Num(snap.points), "" };
					static constexpr const char* kLab[4] = { "NIGHTS SURVIVED", "CITIES FREED", "CURSED ESSENCE", "WONDER" };
					for (int i = 0; i < 4; ++i) {
						const ImVec2 a{ pa.x + i * (tw + 14 * k), y }, z{ a.x + tw, y + 96 * k };
						StoneCard(dl, a, z, k, false);
						Txt(dl, g_body, 15 * k, { a.x + 16 * k, a.y + 13 * k }, kMuted, kLab[i]);
						if (i < 3) Txt(dl, g_title, 34 * k, { a.x + 16 * k, a.y + 38 * k }, i == 2 ? kPrice : kParch, vals[i]);
						else TxtWrap(dl, g_body, 16 * k, { a.x + 16 * k, a.y + 40 * k }, kParch, snap.wonder.empty() ? std::string("-") : snap.wonder, tw - 32 * k, 2);
					}
					y += 96 * k + 26 * k;
					if (snap.cls < 0) {
						y += RichText(dl, "You have not chosen a class yet. Choose one at an Echo Altar and this page fills in.", { pa.x, y }, w, 21 * k, true);
					} else if (snap.cls != bookCls) {
						y += RichText(dl, std::string("You walk the <b>") + std::string(Classes::Name(snap.cls)) + "'s</b> path now. This page fills in when you take this one up again at an Echo Altar - it keeps its spells and progress for you.", { pa.x, y }, w, 21 * k, true);
					} else {
						Txt(dl, g_title, 17 * k, { pa.x, y }, kParch, "YOUR KIT");
						y += 34 * k;
						for (const auto& l : snap.kit) {
							const ImVec2 a{ pa.x, y }, z{ pa.x + w, y + 54 * k };
							StoneCard(dl, a, z, k, false);
							Txt(dl, g_title, 19 * k, { a.x + 18 * k, a.y + 15 * k }, kParch, l.name);
							const float px = a.x + w * 0.30f;
							for (int t = 0; t < 3; ++t) { StoneUi g{ dl, k * 0.75f, 0, 0, 1.0f, now, kGold }; g.Gem((px + 12 * k + t * 26 * k) / g.m, (a.y + 27 * k) / g.m, 8, t < l.tier); }
							static constexpr const char* kTier[4] = { "Base", "Tier I", "Tier II", "Legendary" };
							const std::string tl = !l.carried ? std::string("In your chest") : l.asc > 0 ? fmt::format("Ascend {}", l.asc) : kTier[std::clamp(l.tier, 0, 3)];
							Txt(dl, g_body, 17 * k, { px + 150 * k, a.y + 17 * k }, kMuted, tl);
							std::string info = l.info;
							if (const auto arrow = info.find("  ->  "); arrow != std::string::npos) info = "Next: " + info.substr(arrow + 6);
							TxtWrap(dl, g_body, 17 * k, { px + 270 * k, a.y + 17 * k }, kInk2, info, w * 0.70f - 270 * k - 150 * k, 1);
							if (l.cost > 0) {
								const std::string c = Num(l.cost);
								Txt(dl, g_title, 17 * k, { z.x - 18 * k - Measure(g_title, 17 * k, c).x, a.y + 16 * k }, l.can ? kPrice : kMuted, c);
							}
							y += 62 * k;
						}
						y += 14 * k;
						// the rest of the live page (spells and their ladders, the class's own lines): short bullets
						int dummy = -1;
						const auto lines = Classes::Progress(dummy);
						Txt(dl, g_title, 17 * k, { pa.x, y }, kParch, "YOUR POWERS AND ROAD");
						y += 34 * k;
						for (const auto& para : lines) {
							dl->AddRectFilled({ pa.x + 4 * k, y + 9 * k }, { pa.x + 12 * k, y + 17 * k }, Fade(kGold, 0.7f));
							y += RichText(dl, para, { pa.x + 26 * k, y }, w - 26 * k, 19 * k, true) + 10 * k;
						}
					}
				} else {
					Txt(dl, g_title, 24 * k, { pa.x, y }, kParch, Upper(std::string(ch.title)));
					y += 46 * k;
					y = bullets(ch, pa.x, y, w, viewBot - viewTop - 60 * k);
				}
				g_cxH = y + g_cxY - viewTop + 20 * k;
				dl->PopClipRect();
				if (g_cxY < maxY - 2) dl->AddRectFilledMultiColor({ pa.x, viewBot - 44 * k }, { pz.x, viewBot }, IM_COL32(0, 0, 0, 0), IM_COL32(0, 0, 0, 0), IM_COL32(6, 8, 9, 220), IM_COL32(6, 8, 9, 220));
			} else {
				// ---- (C) the chapters as a timeline across the top
				const int   n = static_cast<int>(chs.size());
				const float tlY = top + 12 * k;
				std::vector<float> xs(n);
				for (int j = 0; j < n; ++j) xs[j] = n == 1 ? o.x + W * 0.5f : o.x + 70 * k + (W - 140 * k) * j / (n - 1);
				for (int j = 0; j + 1 < n; ++j) dl->AddRectFilled({ xs[j], tlY - 1 * k }, { xs[j + 1], tlY + 1 * k }, j < at ? kRune : kLine);
				for (int j = 0; j < n; ++j) {
					const bool   on = j == at, past = j < at;
					const float  r = (on ? 13 : 9) * k;
					std::string  t = Upper(std::string(codex::kChapters[chs[j]].title));
					if (const auto dot = t.find(". "); dot != std::string::npos && dot <= 4) t = t.substr(dot + 2);   // ("I. WHAT HAPPENED": the numeral off)
					const float  tsz = 13 * k, tw = Measure(g_title, tsz, t).x;
					const ImVec2 a{ std::min(xs[j] - r, xs[j] - tw * 0.5f) - 6 * k, tlY - r - 6 * k }, z{ std::max(xs[j] + r, xs[j] + tw * 0.5f) + 6 * k, tlY + r + 36 * k };
					const bool   hv = hover(a, z);
					{ StoneUi q{ dl, k * 0.75f, 0, 0, 1.0f, now, on ? kGold : kRune }; q.Gem(xs[j] / q.m, tlY / q.m, on ? 13.0f : hv ? 11.0f : 9.0f, on || past, on); }
					Txt(dl, g_title, tsz, { xs[j] - tw * 0.5f, tlY + r + 10 * k }, on || hv ? kParch : kMuted, t);
					if (hv && click && !on) pickChapter(j), click = false;
				}
				const float bodyTop = tlY + 74 * k;
				const auto& ch = codex::kChapters[g_cxCh];
				// the painting on the left
				const float artW = W * 0.40f, artH = artW * 9.0f / 16.0f;
				const ImVec2 aa{ o.x, bodyTop }, az{ o.x + artW, bodyTop + artH };
				const int   loreIdx = g_cxOpenBook == 0 ? at : -1;
				if (auto* t = loreIdx >= 0 ? LoreArt(loreIdx) : nullptr) {
					// (the paintings are 16:9 inside a square frame with black bars above and below)
					const bool own = LoreArtOwn(loreIdx);   // (ours: the whole picture)
					dl->AddImage(ImTextureID(reinterpret_cast<std::uintptr_t>(t)), aa, az, { 0.0f, own ? 0.0f : 0.219f }, { 1.0f, own ? 1.0f : 0.781f });
				} else {
					dl->AddRectFilled(aa, az, kCard);
					TxtC(dl, g_title, 18 * k, (aa.x + az.x) * 0.5f, (aa.y + az.y) * 0.5f - 10 * k, kMuted, Upper(std::string(ch.title)));
				}
				dl->AddRect(aa, az, Fade(kGold, 0.75f), 0, 0, 1.2f * k);
				// its lines on the right
				const ImVec2 pa{ o.x + artW + 40 * k, bodyTop }, pz{ o.x + W, bottom - 34 * k };
				const float  viewTop = pa.y, viewBot = pz.y;
				const float  maxY = std::max(0.0f, g_cxH - (viewBot - viewTop));
				g_cxYGoal = std::clamp(g_cxYGoal, 0.0f, maxY);
				g_cxY += (g_cxYGoal - g_cxY) * std::min(1.0f, ImGui::GetIO().DeltaTime * 14.0f);
				dl->PushClipRect({ pa.x - 2 * k, viewTop - 6 * k }, { pz.x + 2 * k, viewBot }, true);
				float y = viewTop - g_cxY;
				Txt(dl, g_title, 30 * k, { pa.x, y }, kParch, std::string(ch.title));
				y += 54 * k;
				y = bullets(ch, pa.x, y, pz.x - pa.x, viewBot - viewTop - 60 * k);
				g_cxH = y + g_cxY - viewTop + 20 * k;
				dl->PopClipRect();
				if (g_cxY < maxY - 2) dl->AddRectFilledMultiColor({ pa.x, viewBot - 44 * k }, { pz.x, viewBot }, IM_COL32(0, 0, 0, 0), IM_COL32(0, 0, 0, 0), IM_COL32(6, 8, 9, 220), IM_COL32(6, 8, 9, 220));
				// along the foot: the keys, and where you are
				Txt(dl, g_body, 16 * k, { o.x, bottom - 4 * k }, kMuted,
					g_padLast ? "D-pad Up/Down  chapter   \xC2\xB7   D-pad Left/Right  tab   \xC2\xB7   " + Hud::PadWord("A") + "  whole text   \xC2\xB7   " + Hud::PadWord("B") + "  back"
					          : std::string("W S  chapter   \xC2\xB7   A D  tab   \xC2\xB7   Wheel  scroll   \xC2\xB7   Enter  whole text   \xC2\xB7   Esc  back"));
				const std::string pg = fmt::format("{} / {}", at + 1, n);
				Txt(dl, g_title, 17 * k, { o.x + W - Measure(g_title, 17 * k, pg).x, bottom - 6 * k }, kGold, pg);
			}
			if (cur.x >= 0) DrawPingCursor(dl, cur, k, now);
		}

		bool CodexOpen() { return g_cxOpenBook >= 0; }
		// each frame: is one of our books open in Skyrim's book menu? then the Codex shows in its place
		bool CodexWanted(RE::UI* a_ui)
		{
			const bool book = a_ui && a_ui->IsMenuOpen(RE::BookMenu::MENU_NAME);
			const int  which = book ? CodexBookOf(RE::BookMenu::GetTargetForm()) : -1;
			if (which < 0) {
				g_cxOpenBook = -1;
				return false;
			}
			if (g_cxOpenBook < 0) {  // just opened: at the book picked, its first chapter (the scroll and keys from before forgotten)
				g_cxOpenBook = which, g_cxCh = -1, g_cxY = g_cxYGoal = 0, g_cxShowAll = false;
				g_cxGuide = which >= 1 && which <= 4 ? which : Classes::Get() >= 0 ? 1 + Classes::Get() : 0;  // (the guide beside the lore: the one opened, else your class's)
				g_cxPage = which >= 5 ? which : -1;
				g_cxScroll = 0, g_cxChapter = 0, g_cxBook = 0, g_cxFull = 0;
				logger::info("hud: the Codex opens at {}", codex::kBooks[which]);
			}
			if (auto m = a_ui->GetMenu(RE::BookMenu::MENU_NAME); m && m->uiMovie && m->uiMovie->GetVisible()) {
				m->uiMovie->SetVisible(false);  // Skyrim's book under ours never shows
			}
			// (Noah: "When I open the Curse of Alduin book, I can still see the old pages in the background") the open 3D
			// book itself - its pages drawn on the model - hidden too
			if (auto m = a_ui->GetMenu(RE::BookMenu::MENU_NAME)) {
				if (auto& model = static_cast<RE::BookMenu*>(m.get())->GetRuntimeData().bookModel; model && !model->GetFlags().any(RE::NiAVObject::Flag::kHidden)) {
					model->GetFlags().set(RE::NiAVObject::Flag::kHidden);
				}
			}
			return true;
		}

		// (Noah, 2026-11-22: "make a custom loading screen until it's ready to land on our custom menu" - "an entirely new loading
		// screen like the same art style as the loading screens mod we have like the class pictures" - "A - Alduin") from the
		// first menu Skyrim opens until ours is ready: Lore-Based Loading Screens' painting of Alduin (read from the player's own
		// install, never shipped; another of theirs if it is missing) filling the screen, darkened into a band at its foot with
		// the mod's title, a line of lore, what is loading and a slim bronze progress line - then it fades into the menu. The
		// progress is the launch so far against the last launch's length (Skyrim draws nothing while it reads the plugins)
		std::atomic<bool> g_dataReady{ false };
		bool              g_bootDone = false;
		float             g_bootFade = 0.0f;
		double LaunchSeconds()
		{
			FILETIME c{}, e{}, k{}, u{}, now{};
			if (!::GetProcessTimes(::GetCurrentProcess(), &c, &e, &k, &u)) return ImGui::GetTime();
			::GetSystemTimeAsFileTime(&now);
			const auto q = [](FILETIME f) { return (static_cast<unsigned long long>(f.dwHighDateTime) << 32) | f.dwLowDateTime; };
			return static_cast<double>(q(now) - q(c)) / 1e7;
		}
		constexpr const char* kBootFile = "Data/SKSE/Plugins/CurseOfAlduin/launch_seconds.txt";
		double LastLaunch()
		{
			static double v = [] {
				double d = 40.0;
				if (std::ifstream in(kBootFile); in) in >> d;
				return std::clamp(d, 8.0, 240.0);
			}();
			return v;
		}
		float BootProgress()
		{
			static float atReady = -1.0f;
			if (!g_dataReady.load()) {
				const double t = LaunchSeconds(), L = LastLaunch();
				const double p = t < L ? 0.9 * (t / L) : 0.9 + 0.06 * (1.0 - std::exp(-(t - L) / 12.0));
				return static_cast<float>(p);
			}
			if (atReady < 0.0f) {
				const double t = LaunchSeconds(), L = LastLaunch();
				atReady = static_cast<float>(t < L ? 0.9 * (t / L) : 0.93);
				std::error_code ec;
				std::filesystem::create_directories("Data/SKSE/Plugins/CurseOfAlduin", ec);
				if (std::ofstream out(kBootFile); out) out << static_cast<int>(t + 0.5);
				logger::info("hud: the launch took {:.0f} s to the data loaded", t);
			}
			return atReady + (1.0f - atReady) * std::clamp(g_bootFade * 1.6f, 0.0f, 1.0f);
		}
		// (a_progress, a_status, a_lore: the new game's own; a_black: the black under the painting, when it fades apart from it)
		// (Noah, Dec 19: "a loading screen with a loading circle matching our mods UI and use our mods photos for all the in game loading
		// screens", then "make a new loading circle using the logo and make the runic symbols glow green in a circle indicating a loading
		// circle. Also make the green eyes pulse green", "make the loading circle runes glow brighter") every loading screen is ours: one of
		// his pictures (Interface\CurseOfAlduin\load_NN.jpg, a new one each load) slowly pushing in, and in the lower right his logo with its
		// runes lit one after another round the ring, its eyes pulsing, LOADING under it in Cinzel. (The launch, a new game, a save loaded,
		// and every door and fast travel - the last drawn over Skyrim's own loading screen.)
		void DrawBootScreen(ImVec2 a_size, float a_alpha = 1.0f, float a_progress = -1.0f, const char* a_status = nullptr, const char* a_lore = nullptr, float a_black = -1.0f)
		{
			(void)a_progress, (void)a_status, (void)a_lore;
			struct Pic { ID3D11ShaderResourceView* srv = nullptr; ImVec2 sz{ 2560, 1440 }; };
			static std::vector<Pic> pics;
			static ID3D11ShaderResourceView *logo = nullptr, *lCracks = nullptr, *lRunes = nullptr, *lEyes = nullptr;
			static bool tried = false;
			static std::size_t which = 0;
			static auto lastDrawn = std::chrono::steady_clock::now() - std::chrono::hours(1), shownAt = lastDrawn;
			if (!tried && g_device) {
				tried = true;
				std::vector<std::filesystem::path> all;
				std::error_code ec;
				for (const auto& e : std::filesystem::directory_iterator("Data/Interface/CurseOfAlduin", ec)) {
					const auto n = e.path().filename().string();
					if (e.is_regular_file(ec) && n.rfind("load_", 0) == 0 && e.path().extension() == ".jpg") all.push_back(e.path());
				}
				std::sort(all.begin(), all.end());
				for (const auto& f : all) {
					Pic pc;
					ID3D11Resource* res = nullptr;
					if (SUCCEEDED(DirectX::CreateWICTextureFromFile(g_device, g_context, f.wstring().c_str(), &res, &pc.srv)) && pc.srv) {
						if (ID3D11Texture2D* tex = nullptr; res && SUCCEEDED(res->QueryInterface(__uuidof(ID3D11Texture2D), reinterpret_cast<void**>(&tex))) && tex) {
							D3D11_TEXTURE2D_DESC td{};
							tex->GetDesc(&td);
							pc.sz = { static_cast<float>(td.Width), static_cast<float>(td.Height) };
							tex->Release();
						}
						pics.push_back(pc);
					}
					if (res) res->Release();
				}
				for (auto [f, t] : { std::pair{ L"menu2_logo.png", &logo }, { L"menu2_logo_glow.png", &lCracks }, { L"menu2_logo_runes.png", &lRunes }, { L"menu2_logo_eyes.png", &lEyes } })
					DirectX::CreateWICTextureFromFile(g_device, g_context, (std::wstring(L"Data\\Interface\\CurseOfAlduin\\") + f).c_str(), nullptr, t);
				logger::info("hud: our loading screen - {} pictures, logo {}", pics.size(), logo != nullptr);
				which = static_cast<std::size_t>(std::chrono::steady_clock::now().time_since_epoch().count());
			}
			const auto tNow = std::chrono::steady_clock::now();
			if (std::chrono::duration<float>(tNow - lastDrawn).count() > 1.5f) {   // (a new load: a new picture, never the last one twice)
				if (pics.size() > 1) which = (which + 1 + static_cast<std::size_t>(std::rand()) % (pics.size() - 1)) % pics.size();
				shownAt = tNow;
			}
			lastDrawn = tNow;
			const float shown = std::chrono::duration<float>(tNow - shownAt).count();
			const float now = static_cast<float>(ImGui::GetTime());
			auto*       dl = ImGui::GetForegroundDrawList();
			const float al = std::clamp(a_alpha, 0.0f, 1.0f), W = a_size.x, H = a_size.y;
			dl->AddRectFilled({ 0, 0 }, a_size, Fade(IM_COL32(0, 0, 0, 255), a_black < 0.0f ? al : std::clamp(a_black, 0.0f, 1.0f)));
			if (!pics.empty()) {   // (cover-cropped to the screen, pushing in about 4.5% over 30 s)
				const Pic& pc = pics[which % pics.size()];
				const float picAsp = pc.sz.x / pc.sz.y, asp = W / H, z = 1.0f / (1.0f + 0.045f * std::min(1.0f, shown / 30.0f));
				float uw = 1.0f, vh = 1.0f;
				if (asp > picAsp) vh = picAsp / asp; else uw = asp / picAsp;
				uw *= z, vh *= z;
				dl->AddImage(ImTextureID(reinterpret_cast<std::uintptr_t>(pc.srv)), { 0, 0 }, a_size, { 0.5f - uw * 0.5f, 0.5f - vh * 0.5f }, { 0.5f + uw * 0.5f, 0.5f + vh * 0.5f }, Fade(IM_COL32(255, 255, 255, 255), al));
			}
			// the lower right darkened a little for the logo
			{
				const ImU32 clr = IM_COL32(3, 4, 6, 0), dk = Fade(IM_COL32(3, 4, 6, 150), al);
				dl->AddRectFilledMultiColor({ W * 0.45f, H * 0.72f }, { W, H }, clr, clr, dk, clr);
			}
			if (logo) {
				const float lw = W * 0.17f, lh = lw * (933.0f / 1600.0f);
				const ImVec2 l0{ W - lw - W * 0.031f, H - lh - H * 0.083f }, l1{ l0.x + lw, l0.y + lh };
				auto img = [&](ID3D11ShaderResourceView* t, float a) { if (t) dl->AddImage(ImTextureID(reinterpret_cast<std::uintptr_t>(t)), l0, l1, { 0, 0 }, { 1, 1 }, IM_COL32(255, 255, 255, static_cast<int>(255 * std::clamp(a, 0.0f, 1.0f)))); };
				img(logo, al);
				dl->AddCallback(AddOn, nullptr);
				img(lCracks, 0.35f * al);
				const float ep = 0.5f + 0.5f * std::sin(now * 6.2831853f / 1.6f);
				img(lEyes, (0.25f + 0.95f * ep * ep) * al);
				if (lRunes) {   // the runes round the ring lit one after another: a fan of thin wedges about the ring's middle, each as bright as how
					// lately the turning head passed it (a turn every 2.4 s, clockwise)
					const auto tex = ImTextureID(reinterpret_cast<std::uintptr_t>(lRunes));
					const float cu = 800.0f / 1600.0f, cv = 448.0f / 933.0f, ru = 420.0f / 1600.0f, rv = 420.0f / 933.0f;
					const ImVec2 c{ l0.x + cu * lw, l0.y + cv * lh };
					const float head = std::fmod(now * 6.2831853f / 2.4f, 6.2831853f) - 3.14159265f;
					auto chase = [&](float ang) { const float b = std::fmod(std::fmod(head - ang, 6.2831853f) + 6.2831853f, 6.2831853f); return std::clamp((0.10f + 2.6f * std::exp(-b * 1.6f)) * al, 0.0f, 1.0f); };
					constexpr int N = 96;
					auto fan = [&](float a_k) {
						for (int i = 0; i < N; ++i) {
							const float a0 = -3.14159265f + 6.2831853f * i / N, a1 = -3.14159265f + 6.2831853f * (i + 1) / N;
							const float ca = chase(a0) * a_k, cb = chase(a1) * a_k, cm = (ca + cb) * 0.5f;
							if (cm < 0.004f) continue;
							const ImVec2 ua{ cu + std::cos(a0) * ru, cv + std::sin(a0) * rv }, ub{ cu + std::cos(a1) * ru, cv + std::sin(a1) * rv };
							const int vb = dl->VtxBuffer.Size;
							dl->AddImageQuad(tex, c, { l0.x + ua.x * lw, l0.y + ua.y * lh }, { l0.x + ub.x * lw, l0.y + ub.y * lh }, c, { cu, cv }, ua, ub, { cu, cv }, IM_COL32_WHITE);
							const float av[4] = { cm, ca, cb, cm };
							for (int q = 0; q < 4 && vb + q < dl->VtxBuffer.Size; ++q) dl->VtxBuffer[vb + q].col = IM_COL32(255, 255, 255, static_cast<int>(255 * std::clamp(av[q], 0.0f, 1.0f)));
						}
					};
					fan(1.0f);
					fan(0.8f);   // (laid on twice as light: the lit runes brighter than the layer alone can be)
				}
				dl->AddCallback(ImDrawCallback_ResetRenderState, nullptr);
				const float px = lh * 0.12f;
				ImFont* const f = g_cinzel ? g_cinzel : g_title;
				const std::string st = "LOADING";
				const ImVec2 m = TMeasure(f, px, st, 0.55f);
				TText(dl, f, px, { (l0.x + l1.x) * 0.5f - m.x * 0.5f, l1.y + lh * 0.04f }, Fade(IM_COL32(205, 214, 220, 235), al), st, 0.55f);
			}
		}
		// (the launch, before Skyrim's data has loaded) the loading screen alone: nothing else of ours runs yet
		void BootFrame(IDXGISwapChain* a_swap)
		{
			if (!Init(a_swap)) return;
			DXGI_SWAP_CHAIN_DESC desc{};
			a_swap->GetDesc(&desc);
			ID3D11Texture2D* back = nullptr;
			if (FAILED(a_swap->GetBuffer(0, __uuidof(ID3D11Texture2D), reinterpret_cast<void**>(&back)))) return;
			ID3D11RenderTargetView* rtv = nullptr;
			g_device->CreateRenderTargetView(back, nullptr, &rtv);
			back->Release();
			if (!rtv) return;
			static auto last = std::chrono::steady_clock::now();
			const auto  now = std::chrono::steady_clock::now();
			auto& io = ImGui::GetIO();
			io.DisplaySize = { static_cast<float>(desc.BufferDesc.Width), static_cast<float>(desc.BufferDesc.Height) };
			io.DeltaTime = std::clamp(std::chrono::duration<float>(now - last).count(), 0.0001f, 0.25f);
			last = now;
			ImGui_ImplDX11_NewFrame();
			ImGui::NewFrame();
			DrawBootScreen(io.DisplaySize);
			ImGui::Render();
			ID3D11RenderTargetView* oldRtv = nullptr;
			ID3D11DepthStencilView* oldDsv = nullptr;
			g_context->OMGetRenderTargets(1, &oldRtv, &oldDsv);
			g_context->OMSetRenderTargets(1, &rtv, nullptr);
			ImGui_ImplDX11_RenderDrawData(ImGui::GetDrawData());
			g_context->OMSetRenderTargets(1, &oldRtv, oldDsv);
			if (oldRtv) oldRtv->Release();
			if (oldDsv) oldDsv->Release();
			rtv->Release();
		}

		bool InGame()
		{
			auto* ui = RE::UI::GetSingleton();
			auto* player = RE::PlayerCharacter::GetSingleton();
			if (!ui || !player || !player->Is3DLoaded() || ui->GameIsPaused() || ui->IsMenuOpen(RE::MainMenu::MENU_NAME) || ui->IsMenuOpen(RE::LoadingMenu::MENU_NAME)) {
				return false;
			}
			// (with Skyrim Souls the menus no longer pause the game: they still hide the HUD)
			for (auto name : { RE::InventoryMenu::MENU_NAME, RE::MagicMenu::MENU_NAME, RE::MapMenu::MENU_NAME, RE::StatsMenu::MENU_NAME, RE::TweenMenu::MENU_NAME,
					 RE::JournalMenu::MENU_NAME, RE::ContainerMenu::MENU_NAME, RE::BarterMenu::MENU_NAME, RE::GiftMenu::MENU_NAME, RE::BookMenu::MENU_NAME,
					 RE::LockpickingMenu::MENU_NAME, RE::Console::MENU_NAME, RE::MessageBoxMenu::MENU_NAME, RE::FavoritesMenu::MENU_NAME, RE::SleepWaitMenu::MENU_NAME,
					 RE::TrainingMenu::MENU_NAME, RE::CraftingMenu::MENU_NAME, RE::LevelUpMenu::MENU_NAME, RE::RaceSexMenu::MENU_NAME, RE::DialogueMenu::MENU_NAME }) {
				// (Noah: "when I tried to sleep in the bed ... it glitched my character out") a bed opens Skyrim's sleep menu; we close
				// it for our rest screen, but while it's still counted open it mustn't hide the rest screen too
				if (name == RE::SleepWaitMenu::MENU_NAME && Director::RestOpen()) continue;
				if (ui->IsMenuOpen(name)) {
					return false;
				}
			}
			return true;
		}

		// (Dec 6, the crash on loading a save: the HUD's Flash movie written to 40 ms after the world came up, while the loading screen
		// was still over it and the HUD being set up again - Scaleform fell over) Skyrim's HUD movie, only when it is safe to touch: no
		// loading screen up, and two seconds past a load
		RE::GPtr<RE::IMenu> SafeHud(RE::UI* a_ui)
		{
			if (!a_ui || a_ui->IsMenuOpen(RE::LoadingMenu::MENU_NAME) || Save::SinceWorldReady() < 2.0f) return nullptr;
			return a_ui->GetMenu(RE::HUDMenu::MENU_NAME);
		}
		void Frame(IDXGISwapChain* a_swap)
		{
			const auto  now = std::chrono::steady_clock::now();
			const float dt = std::clamp(std::chrono::duration<float>(now - g_last).count(), 0.0001f, 0.25f);
			g_last = now;

			DevTools::PollFromRender();
			DevTools::RunQueuedOnMain();  // Present runs on the main thread, also while menus pause the game
			Events::FreeCamTick();
			Classes::TickItemCard();      // (the swords' cards: their tier's line only, no charge bar)
			Classes::TickMagicCard();     // (Dec 15: no spell card reads "undefined")
			if (auto* lui = RE::UI::GetSingleton(); !lui || !lui->IsMenuOpen(RE::LoadingMenu::MENU_NAME)) Tasks::Drain();  // (the audit: kept while a loading screen tears the world down)
			Hud::State s;
			{
				std::scoped_lock l(g_lock);
				// (the UI audit: messages ran out unseen behind menus, the Wait menu or the class picker) they wait while the HUD is hidden
				// (the review: the film and the perk menu too) only the frames the messages were drawn on count
				if (g_drewHud) {
					g_state.bannerTime = std::max(0.0f, g_state.bannerTime - dt);
					if (!g_state.perkMenu) g_state.loreTime = std::max(0.0f, g_state.loreTime - dt);
					g_state.slainTime = std::max(0.0f, g_state.slainTime - dt);
				}
				g_drewHud = false;
				if (g_state.bannerTime <= 0 && !g_bannerQ.empty()) {
					g_state.banner = std::move(g_bannerQ.front().first);
					g_state.bannerTime = g_state.bannerTotal = g_bannerQ.front().second;
					g_bannerQ.pop_front();
				}
				if (g_state.loreTime <= 0 && !g_loreQ.empty()) {
					auto& q = g_loreQ.front();
					g_state.loreTitle = std::move(std::get<0>(q)), g_state.loreText = std::move(std::get<1>(q));
					g_state.loreTime = g_state.loreTotal = std::get<2>(q);
					g_loreQ.pop_front();
				}
				g_state.sayTime = std::max(0.0f, g_state.sayTime - dt);
				g_state.gainTime = std::max(0.0f, g_state.gainTime - dt);
				g_state.hitTime = std::max(0.0f, g_state.hitTime - dt);
				g_state.hurtDirT = std::max(0.0f, g_state.hurtDirT - dt);
				g_state.kickT = std::max(0.0f, g_state.kickT - dt);
				g_state.headBurstT = std::max(0.0f, g_state.headBurstT - dt);
				g_state.styleTime = std::max(0.0f, g_state.styleTime - dt);
				g_state.lightningT = std::max(0.0f, g_state.lightningT - dt);
				g_state.hurtTime = std::max(0.0f, g_state.hurtTime - dt);
				g_state.revealTime = std::max(0.0f, g_state.revealTime - dt);
				g_state.questNoteTime = std::max(0.0f, g_state.questNoteTime - dt);
				for (auto& m : g_state.motes) m[2] += dt;
				std::erase_if(g_state.motes, [](const auto& m) { return m[2] >= 1.3f; });   // (the pop over the head lives 1.3 s; the mote flies in the first 0.75)
				s = g_state;
			}
			if (!Init(a_swap)) {
				return;
			}
			auto*      uiM = RE::UI::GetSingleton();
			// our picture only while the main menu itself is up: any of Skyrim's pop-ups over it (Load, settings, a
			// question, Creations, credits) shows as Skyrim draws it
			bool popup = false;
			std::string popupName;
			if (uiM) {
				static const std::array<std::string_view, 6> kQuiet{ "Main Menu", "Cursor Menu", "Fader Menu", "Mist Menu", "HUD Menu", "Kinect Menu" };
				// (other mods' overlays - SkyParkour's prompts, a loot window, widgets - are always open or don't take
				// the game over: only a menu that pauses, is modal or brings the cursor counts as a pop-up)
				auto takesOver = [](const RE::IMenu& m) {
					using F = RE::UI_MENU_FLAGS;
					return !m.menuFlags.any(F::kAlwaysOpen) && m.menuFlags.any(F::kPausesGame, F::kModal, F::kUsesCursor);
				};
				for (auto& [name, entry] : uiM->menuMap) {
					if (entry.menu && uiM->IsMenuOpen(name) && std::find(kQuiet.begin(), kQuiet.end(), std::string_view(name.c_str())) == kQuiet.end() && takesOver(*entry.menu)) {
						popup = true;
						popupName = name.c_str();
						break;
					}
				}
			}
			// the Steam overlay (Host a Party's invite window) is not one of Skyrim's pop-ups: our main menu stays drawn under it
			const bool steamOver = Net::OverlayBusy();
			{
				static std::string lastPopup;
				if (popupName != lastPopup) {
					logger::info("hud: pop-up over the game '{}'{}", popupName, steamOver ? " (Steam overlay up)" : "");
					lastPopup = popupName;
				}
			}
			// (Noah: Edge UI's main menu now, not ours) our redrawn main menu - Skyrim's words over our own picture, the CO-OP
			// PARTY entry - is retired: Edge UI draws the main menu and the load list; the party lives in the Esc journal's tab
			constexpr bool kOwnMainMenu = true;  // (our painting stays; with kEdgeMenu, Edge UI's own words are laid over it)
			const bool onMainMenu = uiM && uiM->IsMenuOpen(RE::MainMenu::MENU_NAME);
			// (Noah, Dec 3: "the creations and credits tabs in the main menu don't do anything when I click them") they opened - Skyrim's
			// credits, and Bethesda's sign-in and Creations store - under our painting: while one is up, our menu steps aside for it
			static const std::array<const char*, 6> kSkyrimPages{ "Credits Menu", "Login Menu", "Marketplace Menu", "Creations Menu", "Mod Manager Menu", "Bethesda Net Login Menu" };
			const bool skyrimPage = uiM && std::any_of(kSkyrimPages.begin(), kSkyrimPages.end(), [&](const char* m) { return uiM->IsMenuOpen(m); });
			{
				static bool was = false;
				if (skyrimPage != was) {
					was = skyrimPage, logger::info("menu: Skyrim's own page {} (credits, sign-in or Creations)", skyrimPage ? "up - our menu steps aside" : "closed");
					// (Noah, Dec 3, 19:55: "when I open the credits tab on the main menu, it doesn't let me back out of the credits" - the
					// log: the credits closed, and in that same frame CREDITS was pressed again) the press that closed it came back to
					// our menu, still on CREDITS: what was pressed while Skyrim's page was up, and for half a second after, is let go
					if (!skyrimPage) g_menuQuietUntil = std::chrono::steady_clock::now() + std::chrono::milliseconds(500);
				}
				if (skyrimPage) g_padAccept = 0, g_padBack = 0, g_mainAccept = 0;
			}
			const bool mainMenu = kOwnMainMenu && onMainMenu && !skyrimPage && (kEdgeMenu || !popup || steamOver);  // (Edge: its pop-ups come through the key)
			const bool codex = !mainMenu && CodexWanted(uiM);
			// Skyrim's cursor never shows: ours (DrawPingCursor) is drawn in its place, on the main menu and in game
			// (the world map moves Skyrim's cursor without its cursor menu: ours is drawn there too)
			const bool cursorUp = uiM && (uiM->IsMenuOpen(RE::CursorMenu::MENU_NAME) || uiM->IsMenuOpen(RE::MapMenu::MENU_NAME));
			// (Noah: "must match FOV, not zoom/blur, not pause" - the play-test, Dec 4: the inventory still blurred the night behind it)
			// Skyrim's menu blur stopped while the inventory, magic, Tab, map, a container or a shop is up: the dead stay plain behind it
			if (uiM && !uiM->IsMenuOpen(RE::MainMenu::MENU_NAME)) {
				const bool itemMenus = uiM->IsMenuOpen(RE::InventoryMenu::MENU_NAME) || uiM->IsMenuOpen(RE::MagicMenu::MENU_NAME) || uiM->IsMenuOpen(RE::TweenMenu::MENU_NAME) ||
				                       uiM->IsMenuOpen(RE::MapMenu::MENU_NAME) || uiM->IsMenuOpen(RE::ContainerMenu::MENU_NAME) || uiM->IsMenuOpen(RE::BarterMenu::MENU_NAME) ||
				                       uiM->IsMenuOpen(RE::GiftMenu::MENU_NAME);
				if (auto* bm = RE::UIBlurManager::GetSingleton(); itemMenus && bm && bm->blurEffect && bm->blurCount > 0) {
					RE::ImageSpaceModifierInstanceForm::Stop(bm->blurEffect);
					if (static bool told = false; !told) told = true, logger::info("menus: Skyrim's menu blur stopped behind the item menus");
				}
			}
			// (Noah, Dec 3: Dear Diary's cursor, his pick) in Skyrim's own menus its cursor menu - Dear Diary's glowing cursor - shows; ours
			// stays on our own screens and on the world map where Skyrim's cursor moves without its cursor menu
			// (only one of Skyrim's own menus under it, none of ours over it: our screens keep our cursor)
			const bool ourScreen = mainMenu || codex || g_tmGame || g_partyOpen || s.perkMenu || s.hallMenu || Classes::Open() || Intro::SetupOpen() || Director::RestOpen();
			bool skyMenu = false;
			if (uiM) for (auto n : { RE::InventoryMenu::MENU_NAME, RE::MagicMenu::MENU_NAME, RE::ContainerMenu::MENU_NAME, RE::BarterMenu::MENU_NAME, RE::GiftMenu::MENU_NAME,
				              RE::CraftingMenu::MENU_NAME, RE::JournalMenu::MENU_NAME, RE::StatsMenu::MENU_NAME, RE::TweenMenu::MENU_NAME, RE::FavoritesMenu::MENU_NAME,
				              RE::BookMenu::MENU_NAME, RE::LockpickingMenu::MENU_NAME, RE::TrainingMenu::MENU_NAME, RE::LevelUpMenu::MENU_NAME, RE::MessageBoxMenu::MENU_NAME,
				              RE::DialogueMenu::MENU_NAME }) skyMenu = skyMenu || uiM->IsMenuOpen(n);
			// (Dec 4) with Dear Diary's cursor picture here ours draws it on every screen, Skyrim's menus too: its cursor menu stays hidden
			const bool skCursorMenu = Hud::kDiaryCursor && !g_ddCursorTex && uiM && uiM->IsMenuOpen(RE::CursorMenu::MENU_NAME) && skyMenu && !ourScreen;
			if (uiM && uiM->IsMenuOpen(RE::CursorMenu::MENU_NAME)) {
				if (auto cm = uiM->GetMenu(RE::CursorMenu::MENU_NAME); cm && cm->uiMovie) {
					if (skCursorMenu && !cm->uiMovie->GetVisible()) cm->uiMovie->SetVisible(true);
					else if (!skCursorMenu && cm->uiMovie->GetVisible()) cm->uiMovie->SetVisible(false);
				}
			}
			if (cursorUp || mainMenu || codex) {  // (and Windows' own pointer stays hidden over the game: ours is the only one)
				::SetCursor(nullptr);
			}
			// the Tab menu (Skills / Magic / Items / Map), on its own: the party panel sits in its empty top-left corner
			const bool journal = uiM && uiM->IsMenuOpen(RE::TweenMenu::MENU_NAME) && !uiM->IsMenuOpen(RE::MainMenu::MENU_NAME) &&
			                     !uiM->IsMenuOpen(RE::InventoryMenu::MENU_NAME) && !uiM->IsMenuOpen(RE::MagicMenu::MENU_NAME) &&
			                     !uiM->IsMenuOpen(RE::MapMenu::MENU_NAME) && !uiM->IsMenuOpen(RE::StatsMenu::MENU_NAME);

			const bool escJournal = uiM && uiM->IsMenuOpen(RE::JournalMenu::MENU_NAME) && !uiM->IsMenuOpen(RE::MainMenu::MENU_NAME);  // Esc: Quests / Stats / System
			// (Dec 4, the play-test: Mod Configuration, then Esc twice - every later Esc showed a blurred world and a cursor) the journal
			// closed: ours again next time, whichever way it closed (the reset below runs only while the Tab menu is up)
			if (static bool wasEsc = false; wasEsc != escJournal) {
				if (!escJournal && g_journalRaw) g_journalRaw = false, logger::info("journal: closed while on Mod Configuration - ours again next time");
				if (!escJournal) g_startTab = -1;
				wasEsc = escJournal;
			}
			const int  clicks = g_clicks.exchange(0);
			AnswerStartPrompts(uiM);
			RaceTidy::Tick();
			InputSwitch::Tick();
			// (Noah: "add a slow zoom in on all loading screens") the loading screen's picture drifts slowly closer while it
			// shows - about a tenth larger over twenty seconds, easing out - and its camera's view narrows with it
			{
				static RE::NiAVObject* model = nullptr;
				static float           baseScale = 1.0f, baseFov = 0.0f;
				static auto            since = std::chrono::steady_clock::now();
				auto*                  ui = RE::UI::GetSingleton();
				RE::BSFadeNode*        now = nullptr;
				RE::MistMenu*          mist = nullptr;
				if (ui && ui->IsMenuOpen(RE::LoadingMenu::MENU_NAME)) {
					if (auto m = ui->GetMenu<RE::MistMenu>(); m) {
						mist = m.get();
						now = mist->GetRuntimeData().loadScreenModel.get();
					}
				}
				if (now != model) {
					model = now;
					since = std::chrono::steady_clock::now();
					if (now) {
						baseScale = now->local.scale, baseFov = mist->GetRuntimeData().cameraFOV;
						static int told = 0;
						if (told++ < 3) logger::info("loading: zooming the loading screen in (scale {:.2f}, view {:.0f})", baseScale, baseFov);
					}
				}
				if (now && mist) {
					const float u = std::clamp(std::chrono::duration<float>(std::chrono::steady_clock::now() - since).count() / 20.0f, 0.0f, 1.0f);
					const float e = 1.0f - (1.0f - u) * (1.0f - u);  // (eases out)
					now->local.scale = baseScale * (1.0f + 0.10f * e);
					if (baseFov > 1.0f) mist->GetRuntimeData().cameraFOV = baseFov * (1.0f - 0.08f * e);
				}
			}
			{
				const auto t = std::chrono::steady_clock::now();
				auto*      ui = RE::UI::GetSingleton();
				const bool busy = ui && (ui->IsMenuOpen(RE::MessageBoxMenu::MENU_NAME) || ui->IsMenuOpen(RE::LoadingMenu::MENU_NAME) || ui->GameIsPaused());
				if (g_outro) {
					if (busy) {
						g_outroBusy = t;
					}
					const float since = std::chrono::duration<float>(t - g_outroStart).count(), quiet = std::chrono::duration<float>(t - g_outroBusy).count();
					// (Noah: "unfade black when everything's loaded in") held until the first second's pop-ups (the survival
					// question, the menu registrations) are past: at least 4.5 s, then 0.8 s quiet, never past 8 s
					if (since > 8.0f || (since > 4.5f && quiet > 0.8f)) {
						g_outro = false;
						logger::info("intro: into the game after {:.1f}s of black", since);
						if (g_saveAfterFilm) {  // the new character's first save: a death now reloads this character, never an older one
							g_saveAfterFilm = false;
							Tasks::Add([] {
								auto* pl = RE::PlayerCharacter::GetSingleton();
								auto* sl = RE::BGSSaveLoadManager::GetSingleton();
								if (pl && sl && !pl->IsDead()) {
									const std::string name = std::string("CurseOfAlduin - ") + pl->GetName() + " - Night Begins";
									sl->Save(name.c_str());
									logger::info("intro: saved the new character ('{}')", name);
								}
							});
						}
					}
				}
				if (!g_filmReq) {
					g_reqSince = t;
				}
				const long long ms = std::chrono::duration_cast<std::chrono::milliseconds>(t.time_since_epoch()).count();
			const bool want = !onMainMenu && (g_filmOn || g_outro || ms < g_holdUntilMs || (g_filmReq && t - g_reqSince < std::chrono::seconds(20)));
				if (g_veilNow.exchange(false) && !onMainMenu) {
					g_veil = 1.0f;  // a new character's arrival: black at once, never a glimpse of the road first
				}
				g_veil = onMainMenu ? 0.0f : want ? std::min(1.0f, g_veil + dt * 4.0f) : std::max(0.0f, g_veil - dt / 1.2f);
			}
			// (Noah: "when the game first launches it uses Edge UI's loading screen - make it one of the Compendium's") from the
			// start until the main menu first shows, one of Load Screen Compendium's pictures, chosen at random, fills the screen
			static bool sawMainMenu = false;
			if (onMainMenu) sawMainMenu = true;
			const bool bootScreen = !sawMainMenu && !g_filmOn;
			// (Noah, 2026-11-23: "change how a character loads in for the first time - a solid black screen with some pop ups that
			// flash for a second and the player level on the top right. Make it one loading screen with no pop ups, then it fades
			// dark and fades into the race menu") from NEW on the main menu, the launch's loading screen stands over everything -
			// Skyrim's loading, the skip past Helgen, the walk to Riverwood and its pop-ups - until the creator is up at Riverwood's
			// gate: then the painting fades to black, and the black off the creator
			static int  coverPhase = 0;   // 0 off, 1 up, 2 fading off
			static bool wasOnMain = false;
			static std::chrono::steady_clock::time_point coverStart{}, coverFade{}, creatorSince{};
			const auto  tCover = std::chrono::steady_clock::now();
			const auto  secs = [](std::chrono::steady_clock::duration d) { return std::chrono::duration<float>(d).count(); };
			const bool newPressed = g_menuNewPressed.time_since_epoch().count() && secs(tCover - g_menuNewPressed) < 60.0f;
			// (Noah, 2026-11-23: "this time I didn't see the loading screen" - chosen with the pad, NEW is pressed by Skyrim's own
			// list, and the menu only closes once the new game is loading, seconds later) NEW last chosen within 30 s counts
			const bool newChosen = g_menuNewAt.time_since_epoch().count() && secs(tCover - g_menuNewAt) < 30.0f;
			if (wasOnMain && !onMainMenu) {
				logger::info("hud: the main menu closed (NEW pressed {}, chosen {:.1f}s ago)", newPressed,
					g_menuNewAt.time_since_epoch().count() ? secs(tCover - g_menuNewAt) : -1.0f);
			}
			if (wasOnMain && !onMainMenu && (newPressed || newChosen)) {
				g_menuNewPressed = {};
				coverPhase = 1, coverStart = tCover, creatorSince = {};
				logger::info("hud: a new game - its loading screen up until the creator at Riverwood");
			}
			// (Noah, Nov 26: "When a player hits continue from the main menu, I actually want them to use the Curse of Alduin loading
			// screen that we made") leaving the main menu for a saved game (Continue, Load): our own loading screen over Skyrim's
			// until the world is in, then faded off; loading screens inside a game stay the Compendium's he picked
			static int loadCover = 0;   // 0 off, 1 up, 2 fading off
			static std::chrono::steady_clock::time_point loadStart{}, loadFade{}, loadIn{};
			// (Nov 26 night: "Loading in a save still shows the loading screens from the mod" - the main menu stays open under
			// Skyrim's loading screen until the save is in, so the cover goes up the moment loading starts with it open)
			auto* uiL = RE::UI::GetSingleton();
			const bool loadingNow = uiL && uiL->IsMenuOpen(RE::LoadingMenu::MENU_NAME);
			if (((onMainMenu && loadingNow) || (wasOnMain && !onMainMenu)) && coverPhase == 0 && loadCover == 0) {
				loadCover = 1, loadStart = tCover, loadIn = {};
				logger::info("hud: a saved game from the main menu - our loading screen up");
			}
			// (Noah, Nov 27 test: "Loading into a save just plays the randomized loading screens instead of the curse of Alduin one") a save
			// loaded in a game too - from the Esc journal's Load, or after you fall - gets ours; a door's quick load stays as it is
			{
				static std::chrono::steady_clock::time_point journalAt{};
				static bool wasLoading = false;
				if (uiL && uiL->IsMenuOpen(RE::JournalMenu::MENU_NAME)) journalAt = tCover;
				auto* pl = RE::PlayerCharacter::GetSingleton();
				const bool fromJournal = journalAt.time_since_epoch().count() && secs(tCover - journalAt) < 2.5f;
				if (loadingNow && !wasLoading && !onMainMenu && coverPhase == 0 && loadCover == 0 && (fromJournal || (pl && pl->IsDead()))) {
					loadCover = 1, loadStart = tCover, loadIn = {};
					logger::info("hud: a saved game loaded in a game ({}) - our loading screen up", fromJournal ? "the journal's Load" : "after a fall");
				}
				wasLoading = loadingNow;
			}
			wasOnMain = onMainMenu;
			if (onMainMenu && !loadingNow) coverPhase = 0, loadCover = 0;
			else if (onMainMenu) coverPhase = 0;
			if (loadCover == 1) {
				auto* ui0 = RE::UI::GetSingleton();
				const bool loading = ui0 && ui0->IsMenuOpen(RE::LoadingMenu::MENU_NAME);
				if (loading || !InGame()) loadIn = {};
				else if (!loadIn.time_since_epoch().count()) loadIn = tCover;
				if ((loadIn.time_since_epoch().count() && secs(tCover - loadIn) > 0.6f) || secs(tCover - loadStart) > 180.0f) loadCover = 2, loadFade = tCover;
			}
			// (Noah, Nov 28: "the loading bar is full from the beginning instead of filling up then when its full it loads into the game") the
			// bar fills as the load goes - quickly at first, slowing as it nears the end (a load's length can't be known) - and runs to
			// full once the world is in, before the screen fades
			{
				static bool was = false;
				const bool on = loadCover == 1;
				if (on && !was) g_loadP = 0.0f;
				was = on;
				if (on) {
					if (!loadIn.time_since_epoch().count()) g_loadP = std::max(g_loadP, 0.9f * (1.0f - std::exp(-secs(tCover - loadStart) / 6.0f)));
					else g_loadP += (1.0f - g_loadP) * std::min(1.0f, dt * 9.0f);
				} else if (loadCover == 2) g_loadP = 1.0f;
			}
			g_loadCover = loadCover == 1 ? 1.0f : loadCover == 2 ? std::max(0.0f, 1.0f - secs(tCover - loadFade) / 1.0f) : 0.0f;
			if (loadCover == 2 && g_loadCover <= 0.0f) loadCover = 0;
			// (Noah, Dec 19: "use our mods photos for all the in game loading screens") doors and fast travel too: ours up at once over
			// Skyrim's while its loading screen is open, faded off over 0.6 s once the world is back
			{
				const bool other = loadingNow && !onMainMenu && coverPhase == 0 && loadCover == 0;
				if (other) g_doorCover = std::min(1.0f, g_doorCover + dt / 0.12f);
				else g_doorCover = std::max(0.0f, g_doorCover - dt / 0.6f);
			}
			constexpr const char* kNewGameFile = "Data/SKSE/Plugins/CurseOfAlduin/newgame_seconds.txt";
			static double newGameLen = [] {
				double d = 30.0;
				if (std::ifstream in("Data/SKSE/Plugins/CurseOfAlduin/newgame_seconds.txt"); in) in >> d;
				return std::clamp(d, 8.0, 180.0);
			}();
			if (coverPhase == 1) {
				const float up = secs(tCover - coverStart);
				if (!Intro::CreatorAtRiverwood()) creatorSince = {};
				else if (!creatorSince.time_since_epoch().count()) creatorSince = tCover;
				const bool creator = creatorSince.time_since_epoch().count() && secs(tCover - creatorSince) > 0.8f;   // (its own fade in done)
				const bool oldGame = up > 3.0f && InGame() && Save::Flag(Save::kFlagStarted);   // (a save loaded after all)
				if (creator || oldGame || Classes::Open() || Intro::SetupOpen() || up > 150.0f) {
					coverPhase = 2, coverFade = tCover;
					logger::info("hud: the new game's loading screen fades off after {:.1f}s ({})", up, creator ? "the creator is up" : oldGame ? "a game already begun" : "timed out");
					if (creator) {
						newGameLen = up;
						std::error_code ec;
						std::filesystem::create_directories("Data/SKSE/Plugins/CurseOfAlduin", ec);
						if (std::ofstream out(kNewGameFile); out) out << static_cast<int>(up + 0.5f);
					}
				}
			}
			const bool coverOn = coverPhase != 0;
			{   // (Noah, 2026-11-24: "no in game audio until it fully loads then fades the audio in") the game's sound follows the black:
				// none under the new game's loading screen, back up as it fades off the creator; down with the veil after the name
				const auto sm = [](float x) { x = std::clamp(x, 0.0f, 1.0f); return x * x * (3.0f - 2.0f * x); };
				float black = coverPhase == 1 ? 1.0f : coverPhase == 2 ? 1.0f - sm((secs(tCover - coverFade) - 0.6f) / 1.0f) : 0.0f;
				black = std::max(black, g_filmOn ? 0.0f : sm(g_veil));
				Audio::GameMute(onMainMenu ? 1.0f : 1.0f - black);
			}
			// (a menu with a pointer - the world map, the inventory - still draws: our cursor is the only one there)
			// (Noah: "only hide my gameplay HUD - keep my inventory HUDs available ... also keep the Echo Altar UI") filming
			// mode hides the bars, the feed, the compass and Skyrim's own HUD - never a screen you work in: the Echo Altar, the
			// High Hrothgar menu, the rest screen, the class and crew screens
			const bool keepUi = s.perkMenu || s.hallMenu || Classes::Open() || Intro::SetupOpen() || Director::RestOpen();
			if (static bool was = false; was != DevTools::HudOff()) {
				was = DevTools::HudOff();
				if (auto hud = SafeHud(uiM); hud && hud->uiMovie) hud->uiMovie->SetVisible(!was);
			} else if (was) {   // (Skyrim shows its HUD again on a load or a menu closing: kept hidden)
				if (auto hud = SafeHud(uiM); hud && hud->uiMovie && hud->uiMovie->GetVisible()) hud->uiMovie->SetVisible(false);
			}
			// (Noah, Dec 2: "it still looks like my UI is fighting Skyrim's UI ... sometimes the Skyrim UI takes over" - his clips: Skyrim's
			// inventory and magic lists on a controller, ours only once the mouse moved) the Inventory and Magic are ours; on a controller
			// no cursor menu opens with them, so this frame was given up as "hidden" before they were drawn - they count on their own now
			const bool itemMenus = Hud::kTally && !Hud::kDiaryItems && uiM && !onMainMenu && (uiM->IsMenuOpen(RE::InventoryMenu::MENU_NAME) || uiM->IsMenuOpen(RE::MagicMenu::MENU_NAME));
			if (((!InGame() && !mainMenu && !journal && !escJournal && !cursorUp && !codex && !itemMenus) || (DevTools::HudOff() && !keepUi && !mainMenu && !codex)) && !g_filmOn && g_veil <= 0 && !bootScreen && !coverOn && g_loadCover <= 0.0f && g_doorCover <= 0.0f) {   // (Noah, Nov 28: "the curse of alduin loading screen only shows at the end of loading an existing save" - a save's own cover was skipped here, behind Skyrim's loading, until the world was in)
				if (static int m = 0; m++ % 1200 == 0) {
					auto* ui = RE::UI::GetSingleton();
					auto* pl = RE::PlayerCharacter::GetSingleton();
					// (Noah: "my character also went invisible in third person" - the HUD hid with it: which menu stood open)
					std::string open;
					if (ui) for (auto& [name, entry] : ui->menuMap) if (entry.menu && ui->IsMenuOpen(name)) open += std::string(name.c_str()) + " ";
					logger::info("hud: hidden (paused={} mainMenu={} loading={} player3D={} culled={}) menus: {}", ui && ui->GameIsPaused(), ui && ui->IsMenuOpen(RE::MainMenu::MENU_NAME),
						ui && ui->IsMenuOpen(RE::LoadingMenu::MENU_NAME), pl && pl->Is3DLoaded(), pl && pl->Get3D(false) && pl->Get3D(false)->GetAppCulled(), open);
				}
				DevTools::CaptureIfRequested(g_context, a_swap);  // menus and loading screens too
				return;
			}
			DXGI_SWAP_CHAIN_DESC desc{};
			a_swap->GetDesc(&desc);
			ID3D11Texture2D* back = nullptr;
			if (FAILED(a_swap->GetBuffer(0, __uuidof(ID3D11Texture2D), reinterpret_cast<void**>(&back)))) {
				return;
			}
			if (mainMenu) {
				MakeKeyShader();
				CopyFrame(back);
			}
			ID3D11RenderTargetView* rtv = nullptr;
			g_device->CreateRenderTargetView(back, nullptr, &rtv);
			back->Release();
			if (!rtv) {
				return;
			}
			auto& io = ImGui::GetIO();
			io.DisplaySize = { static_cast<float>(desc.BufferDesc.Width), static_cast<float>(desc.BufferDesc.Height) };
			io.DeltaTime = dt;

			UpdateCursor(io.DisplaySize);
			KbApplySaved();   // (the keys you chose, onto Skyrim's map as soon as it is loaded - not only once Keybinds is opened)
			if (!mainMenu) g_menuOwn = false, g_tmSettings = false;   // (the main menu's keys are ours only while it is up)
			ImGui_ImplDX11_NewFrame();
			ImGui::NewFrame();
			if (bootScreen) {
				DrawBootScreen(io.DisplaySize, 1.0f);
			} else if (coverPhase == 1) {
				// (the new game's loading screen alone: nothing of ours under it - no banners, no level, no pop-ups)
			} else if (codex) {
				DrawCodex(io.DisplaySize, static_cast<float>(ImGui::GetTime()), clicks);
			} else if (mainMenu) {
				// (Noah: "I don't see the party tab in game or the main menu") Edge UI draws the main menu's words, so the
				// co-op party is our own tab at the top left (click it, or P / Triangle-Y), opening the same party window
				const float kk = io.DisplaySize.y / 1080.0f;
				bool        over = false;
				static int  missing = 0;  // (frames the list could not be found: then our own tab, top left)
				if (Net::Available() && !DevTools::HudOff()) {
					if (PartyInMainList(g_partyOpen ? 0 : clicks)) missing = 0;
					else if (++missing > 90) over = PartyTab(ImGui::GetForegroundDrawList(), kk, clicks, "CO-OP PARTY");
				}
				DrawMenu(io.DisplaySize, static_cast<float>(ImGui::GetTime()), clicks > 0 && !over && (!g_partyOpen || (Hud::kTally && kTallyWords)));
				if (g_partyOpen && Net::Available() && !(Hud::kTally && kTallyWords)) {
					PartyPanel(ImGui::GetForegroundDrawList(), io.DisplaySize, { -1, -1 }, kk, clicks > 0 && !over);
				}
			} else if (Hud::kTally && !Hud::kDiaryItems && uiM && !uiM->IsMenuOpen(RE::MainMenu::MENU_NAME) && (uiM->IsMenuOpen(RE::InventoryMenu::MENU_NAME) || uiM->IsMenuOpen(RE::MagicMenu::MENU_NAME))) {
				// (Noah, Nov 27: the Inventory and Magic menus remade - its 3D model and item card kept)
				TallyItemMenu(uiM, io.DisplaySize, clicks, uiM->IsMenuOpen(RE::MagicMenu::MENU_NAME) && !uiM->IsMenuOpen(RE::InventoryMenu::MENU_NAME));
			} else if (Hud::kDiaryItems && uiM && !uiM->IsMenuOpen(RE::MainMenu::MENU_NAME) && (uiM->IsMenuOpen(RE::InventoryMenu::MENU_NAME) || uiM->IsMenuOpen(RE::MagicMenu::MENU_NAME) ||
							uiM->IsMenuOpen(RE::ContainerMenu::MENU_NAME) || uiM->IsMenuOpen(RE::BarterMenu::MENU_NAME))) {
				DiaryItemCard(uiM, io.DisplaySize);   // (Dec 16: Dear Diary's menus - the tier dots on its card, our model centred and tiered)
			} else if (journal || escJournal) {
				if (journal && Hud::kTally && !Hud::kDiaryTween) TallyTween(uiM, io.DisplaySize, s, static_cast<float>(ImGui::GetTime()), clicks);   // (Noah, Nov 27: the Tab menu remade; Nov 28: its keys ours)
				if (!journal) g_tweenOwn = false;
				// (Noah: the Party tab in Skyrim's system menu) in the Esc journal a PARTY tab at the top left (click it, or P /
				// Triangle-Y): it opens the party window - the lobby, everyone's night, last night's score and your records
				if (escJournal && g_tmGame) {   // (Noah, Nov 28) our Settings page over the Esc menu
					auto* dl = ImGui::GetForegroundDrawList();
					const float dtt = io.DeltaTime > 0 ? io.DeltaTime : 1.0f / 60.0f;
					static float ga = 0;
					ga = std::min(1.0f, ga + dtt * 5.0f);
					dl->AddRectFilled({ 0, 0 }, io.DisplaySize, IM_COL32(4, 2, 1, static_cast<int>(225 * ga)));
					TmIn tin{ g_padMove.exchange(0), g_padAccept.exchange(0), g_padBack.exchange(0), g_padSide.exchange(0), g_wheel.exchange(0), g_padTab.exchange(0), g_padDel.exchange(0) };
					TmStick(tin, dtt);
					g_tmSettings = true;
					if (!TmSettings(dl, io.DisplaySize, static_cast<float>(ImGui::GetTime()), ga, g_cursor, clicks > 0, tin, dtt)) {
						g_tmGame = false, g_tmSettings = false, ga = 0;
					}
				} else if (escJournal && Hud::kTally && Tester::UiOpen()) {   // (Noah, Nov 30) the Tester's Kit's own page, the journal held under it
					if (!TesterPage(uiM, io.DisplaySize, clicks, io.DeltaTime > 0 ? io.DeltaTime : 1.0f / 60.0f)) {
						Tester::UiClose();
						CloseJournal();
					}
				} else if (escJournal && Hud::kTally) {   // (Noah, Nov 28: "Build ours now") the Esc journal ours: QUESTS, STATS, SYSTEM
					TallyStart(uiM, io.DisplaySize, s, clicks, io.DeltaTime > 0 ? io.DeltaTime : 1.0f / 60.0f);
				} else if (escJournal) {
					const float kk = io.DisplaySize.y / 1080.0f;
					auto*       dl = ImGui::GetForegroundDrawList();
					bool over = false;
					if (Hud::kEdgeHud) {  // (Noah) PARTY as an entry of the pause menu's own list, when Edge UI's list can be found
						if (auto jm = uiM ? uiM->GetMenu(RE::JournalMenu::MENU_NAME) : nullptr; jm && jm->uiMovie) {
							PartyInSystemList(jm->uiMovie.get(), g_partyOpen ? 0 : clicks);
						}
					}
					if (!Hud::kEdgeHud || !g_sys.found) {  // (Noah: "I still don't see the party tab") otherwise our own tab, top left
						over = PartyTab(dl, kk, clicks, "PARTY", io.DisplaySize.x);
					}
					if (g_partyOpen) {
						if (Hud::kTally) TallyPartyPanel(dl, io.DisplaySize, clicks > 0 && !over);   // (Noah, Nov 27: the party in our new style)
						else PartyPanel(dl, io.DisplaySize, { -1, -1 }, kk, clicks > 0 && !over);
					}
				} else {
					g_partyOpen = false;
					g_sys = {};  // (the journal closed: its list is gone)
					if (g_tmGame) g_tmGame = false, g_tmSettings = false, g_bindWait = -1;
					g_journalRaw = false, g_startTab = -1;   // (the journal closed: ours again next time, on its own tab)
					Tester::UiClose();   // (the journal closed: the kit's page with it)
				}
			} else if (InGame() && (!DevTools::HudOff() || keepUi) && !g_revealOn) {   // (Dec 20: none of it under the intro)
				Draw(s, io.DisplaySize);
				g_drewHud = !Classes::Open() && !Intro::SetupOpen();
				// looking at the Echo Altar: Skyrim's own "Commune" prompt gives way to ours (s.orbAim), back for everything else
				// (Dec 3, 23:20: the game crashed loading a save - listing the HUD's members once, for the log, walked into one of Dear Diary's
				// SkyHUD HUD whose name Scaleform gives as nothing: the list is gone, nothing used it)
				// (Noah: only our quick loot on everything - Skyrim's "Search" prompt never shows over a body, chest or ash pile)
				// (set every frame while ours shows: Skyrim fades its prompt back in each time the crosshair finds something)
				// (Noah: looking away from the Echo Altar left Skyrim's A button and its line behind) hidden too while the
				// crosshair is on nothing - it only comes back for something of Skyrim's own to use
				bool onNothing = true;
				// (Noah, Dec 4, his photo: "this floating like with E pop up") Dear Diary's prompt shows its button and line for whatever the
				// crosshair finds - our effects' own pieces in the world (the red beams, the move effects) have no name and nothing to do:
				// on those, as on nothing, no prompt
				if (auto* pick = RE::CrosshairPickData::GetSingleton(); pick && pick->target.get()) {
					const auto  ref = pick->target.get();
					const char* nm = ref ? ref->GetDisplayFullName() : nullptr;
					onNothing = !nm || !*nm;
					// (Noah, Dec 4, his photo at night: "I also still see the E with that line when looking at the night enemies") a living
					// foe - the night's undead, or anything out to hurt you - has nothing to do: Skyrim leaves its words empty there, and
					// Dear Diary's button and line stood alone. No prompt on them either (a body, once dead, gets ours: quick loot)
					if (auto* act = ref ? ref->As<RE::Actor>() : nullptr; act && !act->IsDead() && Director::IsFoe(act)) onNothing = true;
					// (Dec 16, his photo of the Bonelord: "the line with the A still shows up when I look at my summons") your own summons and
					// risen allies: no prompt either - their name and health stand over their heads (Director's plates)
					if (auto* act = ref ? ref->As<RE::Actor>() : nullptr; act && !act->IsDead() && act->IsPlayerTeammate()) onNothing = true;
					// (Dec 16, his photo: "the UI pop up shows on dead enemies too" - "Search / Zombie / Empty") a body with nothing on it gets no
					// prompt (one with something on it gets ours: quick loot)
					if (auto* act = ref ? ref->As<RE::Actor>() : nullptr; act && act->IsDead()) {
						static RE::FormID lastBody = 0;
						static bool lastEmpty = false;
						if (act->GetFormID() != lastBody) {
							lastBody = act->GetFormID();
							lastEmpty = act->GetInventory([](RE::TESBoundObject& o) { return o.GetPlayable() && !o.Is(RE::FormType::LeveledItem); }).empty();
						}
						if (lastEmpty) onNothing = true;
					}
					// (Dec 4, the play-test: "E Search - Ash Pile" over the ashes of one of the dead the fire killed) an ash or ice pile: ours
					// shows (quick loot) when there is anything in it - an empty one, as all the night's dead are, gets no prompt
					if (auto* base = ref ? ref->GetBaseObject() : nullptr; base && base->Is(RE::FormType::Activator) && nm && *nm) {
						std::string n = nm;
						std::transform(n.begin(), n.end(), n.begin(), ::tolower);
						if (n.find("ash pile") != std::string::npos || n.find("ice pile") != std::string::npos || n.find("ectoplasm") != std::string::npos) onNothing = true;
					}
				}
				const bool hideRoll = s.orbAim || s.ownAim || s.lootOn || onNothing;
				// (Dec 14: his playtest crashed in Scaleform under these sets - ~30 path lookups a frame, 3,000 a second: now every other frame for the
				// prompt, every tenth for the rest; the count of GFx path lookups a tenth of what it was)
				static unsigned hudSetFrame = 0;
				++hudSetFrame;
				if (static int lastAim = -1; hudSetFrame % 2 == 0) {  // (every other frame: Skyrim keeps fading its own back in)
					if (auto hud = SafeHud(uiM); hud && hud->uiMovie) {
						lastAim = hideRoll ? 1 : 0;
						// its words come back when it is Skyrim's turn; its button glyph and the grey line under it never do
						// (Noah: left behind on the screen after looking away from a foe, they were all that showed)
						const RE::GFxValue a(lastAim ? 0.0 : 100.0), off(0.0);
						for (const char* v : { "_root.HUDMovieBaseInstance.RolloverText._alpha", "_root.HUDMovieBaseInstance.RolloverInfoText._alpha",
							     "_root.HUDMovieBaseInstance.RolloverInfoInstance._alpha", "_root.HUDMovieBaseInstance.RolloverNameInstance._alpha" }) {
							hud->uiMovie->SetVariable(v, a);
						}
						for (const char* v : { "_root.HUDMovieBaseInstance.RolloverButton_tf._alpha", "_root.HUDMovieBaseInstance.RolloverGrayBar_mc._alpha",
							     "_root.HUDMovieBaseInstance.RolloverButton._alpha", "_root.HUDMovieBaseInstance.RolloverButtonInstance._alpha",
							     "_root.HUDMovieBaseInstance.RolloverGrayBar._alpha", "_root.HUDMovieBaseInstance.GrayBarInstance._alpha",
							     "_root.HUDMovieBaseInstance.ActivateButton_tf._alpha", "_root.HUDMovieBaseInstance.ActivateButton._alpha" }) {
							hud->uiMovie->SetVariable(v, Hud::kDiaryPrompt ? a : off);   // (Dear Diary's look: Skyrim's whole prompt, its button and line, when it is Skyrim's turn)
						}
					}
				}
				// (Noah: "remove the shout meter from Edge's UI on the bottom left") every frame (the HUD's own script shows its
				// parts again): the shout meter's bar, its alternate bar and both warnings - the compass they share a holder
				// with stays
				if (auto hud = hudSetFrame % 10 == 1 ? SafeHud(uiM) : nullptr; hud && hud->uiMovie) {
					for (const char* v : { "_root.HUDMovieBaseInstance.CompassShoutMeterHolder.ShoutMeterInstance", "_root.HUDMovieBaseInstance.CompassShoutMeterHolder.ShoutMeterBarAlt",
						     "_root.HUDMovieBaseInstance.CompassShoutMeterHolder.ShoutWarningInstance", "_root.HUDMovieBaseInstance.CompassShoutMeterHolder.ShoutWarningInstanceAlt",
						     "_root.HUDMovieBaseInstance.ShoutMeter_mc", "_root.HUDMovieBaseInstance.ShoutMeterAlt_mc" }) {
						hud->uiMovie->SetVariable((std::string(v) + "._alpha").c_str(), RE::GFxValue(0.0));
						hud->uiMovie->SetVariable((std::string(v) + "._visible").c_str(), RE::GFxValue(false));
					}
					// (Dec 17, his game: "When I equip the [Catalyst] wand, the usage bar for it pops up in the middle of my screen ...
					// but it's unlimited") Skyrim's charge meters hidden while either hand holds one of ours (their charge never runs down)
					{
						auto ours = [](RE::TESForm* f) { return f && f->GetFile(0) && f->GetFile(0)->GetFilename() == gen::kPlugin; };
						auto* pc = RE::PlayerCharacter::GetSingleton();
						const bool hide = pc && (ours(pc->GetEquippedObject(false)) || ours(pc->GetEquippedObject(true)));
						for (const char* v : { "_root.HUDMovieBaseInstance.LeftChargeMeterAnim", "_root.HUDMovieBaseInstance.RightChargeMeterAnim",
							     "_root.HUDMovieBaseInstance.ChargeMeterBaseAlt", "_root.HUDMovieBaseInstance.ChargeMeterBase",
							     "_root.HUDMovieBaseInstance.LeftChargeMeter", "_root.HUDMovieBaseInstance.RightChargeMeter" }) {
							hud->uiMovie->SetVariable((std::string(v) + "._alpha").c_str(), RE::GFxValue(hide ? 0.0 : 100.0));
						}
					}
					if (static bool told = false; !told) {
						told = true;
						for (const char* v : { "_root.HUDMovieBaseInstance.CompassShoutMeterHolder.ShoutMeterInstance", "_root.HUDMovieBaseInstance.CompassShoutMeterHolder.ShoutMeterBarAlt" }) {
							RE::GFxValue x, yv;
							const bool ok = hud->uiMovie->GetVariable(&x, (std::string(v) + "._x").c_str()) && hud->uiMovie->GetVariable(&yv, (std::string(v) + "._y").c_str());
							logger::info("hud: Edge UI's {} {} at {:.0f},{:.0f} - hidden", v, ok ? "found" : "not found", ok && x.IsNumber() ? x.GetNumber() : 0.0, ok && yv.IsNumber() ? yv.GetNumber() : 0.0);
						}
					}
				}
				// Skyrim's enemy bar under the compass gives way to ours over each foe
				if (static int vb = 0; vb++ % 15 == 0) {
					if (auto hud = SafeHud(uiM); hud && hud->uiMovie) {
						if (!Hud::kEdgeHud) hud->uiMovie->SetVariable("_root.HUDMovieBaseInstance.EnemyHealth_mc._visible", RE::GFxValue(false));
						// (Nov 28: Edge UI out - Skyrim's own HUD under ours again) its health, magicka and stamina bars give way to our plate, its
						// enemy bar to TrueHUD's over each foe
						// (hidden every frame below, with the crosshair)
						// Skyrim's compass gives way to ours - its shout meter too (Noah: the cooldown is drawn round our compass's
						// border instead: src/Hud.cpp DrawCompass)
						if (!Hud::kEdgeHud || Hud::kTally) {   // (Ember Tally: our compass)
							hud->uiMovie->SetVariable("_root.HUDMovieBaseInstance.CompassShoutMeterHolder._alpha", RE::GFxValue(0.0));
							hud->uiMovie->SetVariable("_root.HUDMovieBaseInstance.CompassShoutMeterHolder._visible", RE::GFxValue(false));
						}
						// (Noah: the base Skyrim sneak symbol again) its sneak eye stays its own
						hud->uiMovie->SetVariable("_root.HUDMovieBaseInstance.StealthMeterInstance._alpha", RE::GFxValue(100.0));
						// (Noah: the experience notices sat behind our night plaque) Skyrim's notices top-left move down under it
						static double msgY0 = 1e9;
						if (msgY0 > 1e8) {
							RE::GFxValue y0;
							if (hud->uiMovie->GetVariable(&y0, "_root.HUDMovieBaseInstance.MessagesBlock._y") && y0.IsNumber()) msgY0 = y0.GetNumber();
						}
						if (msgY0 < 1e8) {
							hud->uiMovie->SetVariable("_root.HUDMovieBaseInstance.MessagesBlock._y", RE::GFxValue(msgY0 + 150.0));
						}
						// (Noah, 2026-11-08: "make sure the Edge UI's pop ups for discovered locations, learning shout words, and other Skyrim
						// pop ups are turned on") Skyrim's centre notices - a place discovered, a word of power learned, quests started,
						// updated and done, levels and skills - show again, in Edge UI's look (they were hidden; brought back on an old save)
						hud->uiMovie->SetVariable("_root.HUDMovieBaseInstance.QuestUpdateBaseInstance._alpha", RE::GFxValue(100.0));
						hud->uiMovie->SetVariable("_root.HUDMovieBaseInstance.QuestUpdateBaseInstance._visible", RE::GFxValue(true));
						// and its crosshair to our dot
						// (Noah: "remove the crosshair dot from the gameplay UI" - then "I can see the base Skyrim crosshair icon") gone in
						// the Edge UI too: SkyHUD's dot is off (skyhud.txt bDotCrosshair=0) and Skyrim's own reticle hidden here
						// (Dec 3: now set every frame below - Skyrim's in first person, hidden in third where SmoothCam's shows)
					}
				}
			}
			// (Noah: "I can see the old Skyrim cursor crosshair icon when I look at a certain angle on the altar" - with the HUD
			// hidden for filming, the hiding above never ran, and Skyrim shows its reticle again each time it finds something
			// to use) Skyrim's crosshair kept hidden every frame, whether our HUD is up or off
			// (2026-11-24: "this white dot that seems to stay there permanently" - Edge UI names its reticle plain "Crosshair",
			// two small ticks left off the screen's middle by the over-the-shoulder camera: hidden with the rest)
			// (2026-11-24, again: "the weird gold marks are back" - two small gold ticks hanging in the air: Skyrim's floating quest
			// marker, Edge UI's look, over the quest's target - here Before the Storm's Jarl in Whiterun, shown once Riverwood's
			// part was done) the floating markers hidden every frame; the compass still shows where a quest points
			if (static unsigned qm = 0; InGame() && qm++ % 10 == 0) {
				if (auto hud = SafeHud(uiM); hud && hud->uiMovie) {
					for (const char* v : { "_root.HUDMovieBaseInstance.FloatingQuestMarkerInstance", "_root.HUDMovieBaseInstance.FloatingQuestMarker_mc",
						     "_root.HUDMovieBaseInstance.Health", "_root.HUDMovieBaseInstance.Magica", "_root.HUDMovieBaseInstance.Stamina", "_root.HUDMovieBaseInstance.EnemyHealth_mc" }) {
						hud->uiMovie->SetVariable((std::string(v) + "._alpha").c_str(), RE::GFxValue(0.0));
						hud->uiMovie->SetVariable((std::string(v) + "._visible").c_str(), RE::GFxValue(false));
					}
					// (Noah, Dec 3 20:13: our dot gone - "Skyrim's own" in first person, where SmoothCam is off; in third person
					// SmoothCam's world crosshair stands in, so Skyrim's stays hidden there and the two never show together)
					// (Dec 4, the test list: no crosshair in either view - SmoothCam's never showed. SmoothCam's crosshair is Skyrim's own,
					// moved and sized by SmoothCam onto where you aim (its dot takes over while a bow or a spell is drawn): hiding Skyrim's
					// in third person hid SmoothCam's with it. Noah's pick: SmoothCam's) Skyrim's crosshair shown in both views, for
					// SmoothCam to place. Brought back once for each HUD (an older save kept it hidden) and then left to Skyrim and
					// SmoothCam, which hide it themselves while its dot is up - set every frame, the two would show together
					static const void* restored = nullptr;
					if (restored != hud->uiMovie.get()) {
						restored = hud->uiMovie.get();
						for (const char* v : { "_root.HUDMovieBaseInstance.CrosshairInstance", "_root.HUDMovieBaseInstance.Crosshair" }) {
							hud->uiMovie->SetVariable((std::string(v) + "._alpha").c_str(), RE::GFxValue(100.0));
							hud->uiMovie->SetVariable((std::string(v) + "._visible").c_str(), RE::GFxValue(true));
						}
						logger::info("hud: Skyrim's crosshair shown again, for SmoothCam to place");
					}
				}
			}
			// (Dec 16, his test: "the crosshair in ... first person, needs to be hidden when navigating UIs and menus") hidden while any
			// menu - Skyrim's or ours - is up, and given back once as the last one closes (left to Skyrim and SmoothCam between)
			{
				static bool hidX = false;
				const bool menuUp = ourScreen || skyMenu || (uiM && (uiM->IsMenuOpen(RE::MapMenu::MENU_NAME) || uiM->IsMenuOpen(RE::LoadingMenu::MENU_NAME)));
				if (menuUp != hidX) {
					if (auto hud = SafeHud(uiM); hud && hud->uiMovie) {
						for (const char* v : { "_root.HUDMovieBaseInstance.CrosshairInstance", "_root.HUDMovieBaseInstance.Crosshair" }) {
							hud->uiMovie->SetVariable((std::string(v) + "._alpha").c_str(), RE::GFxValue(menuUp ? 0.0 : 100.0));
							hud->uiMovie->SetVariable((std::string(v) + "._visible").c_str(), RE::GFxValue(!menuUp));
						}
						hidX = menuUp;
					}
				}
			}
			// (Noah: "my map cursor is invisible") on the world map ours always shows - with a pad too (the map is steered by
			// it: the cursor stands in the middle), and in the middle if Skyrim's cursor hasn't been placed yet
			const bool onMap = uiM && uiM->IsMenuOpen(RE::MapMenu::MENU_NAME);
			// (Dec 4, the play-test: Dear Diary's map legend - a strip of every marker - stood open across the bottom of the map each time,
			// over Cyrodiil and the cities) folded away once as the map opens, by its own key (Shift), so its own state stays right
			{
				static double mapAt = -1.0;
				static bool   folded = false;
				if (!onMap) mapAt = -1.0, folded = false;
				else if (mapAt < 0) mapAt = ImGui::GetTime();
				if (onMap && !folded && ImGui::GetTime() - mapAt > 0.4) {
					folded = true;
					if (auto mm = uiM->GetMenu(RE::MapMenu::MENU_NAME); mm && mm->uiMovie) {
						RE::GFxValue root;
						std::string  legend;
						if (mm->uiMovie->GetVariable(&root, "_root") && root.IsObject()) {
							struct V : RE::GFxValue::ObjectVisitor
							{
								std::string* out;
								void Visit(const char* a_name, const RE::GFxValue&) override { if (out->empty() && std::string_view(a_name).rfind("Legend_", 0) == 0) *out = a_name; }
							} v;
							v.out = &legend;
							root.VisitMembers(&v);
						}
						RE::GFxValue shown;
						if (!legend.empty() && mm->uiMovie->GetVariable(&shown, ("_root." + legend + ".Menu_mc.Animate_mc._visible").c_str()) && shown.IsBool() && shown.GetBool()) {
							DevTools::PressKey(RE::INPUT_DEVICE::kKeyboard, 0x2A, 0.05f);
							logger::info("map: Dear Diary's legend folded away");
						}
						// (Dec 4, the play-test: its "Shift - Toggle Legend" stood on top of our city list) the legend hidden whole - ours,
						// bottom left, names the altars, the Tablet and your quest
						if (!legend.empty()) {
							RE::GFxValue no(false);
							mm->uiMovie->SetVariable(("_root." + legend + "._visible").c_str(), no);
						}
					}
				}
			}
			// (Noah: "on controller in the map my left stick should move the cursor - it's stuck in place") the stick moves
			// Skyrim's own cursor (the one the map picks markers with), unless Skyrim is already moving it
			if (onMap && g_padLast) {
				static ImVec2 written{ -1, -1 };
				float lx = g_lsX.load(), ly = g_lsY.load();
				if (float px, py; InputSwitch::PadLeftStick(px, py)) lx = px, ly = py;
				if (auto* mc = RE::MenuCursor::GetSingleton(); mc && std::hypot(lx, ly) > 0.15f) {
					auto&       r = mc->GetRuntimeData();
					const bool  skyrimMoves = written.x >= 0 && (std::abs(r.cursorPosX - written.x) + std::abs(r.cursorPosY - written.y) > 0.5f);
					if (!skyrimMoves) {
						const float sp = 900.0f * (r.screenWidthY > 1 ? r.screenWidthY / 1080.0f : 1.0f) * std::min(io.DeltaTime, 0.05f);
						r.cursorPosX = std::clamp(r.cursorPosX + lx * sp, 0.0f, r.screenWidthX > 1 ? static_cast<float>(r.screenWidthX) : 1920.0f);
						r.cursorPosY = std::clamp(r.cursorPosY - ly * sp, 0.0f, r.screenWidthY > 1 ? static_cast<float>(r.screenWidthY) : 1080.0f);
					}
					written = { r.cursorPosX, r.cursorPosY };
				} else {
					written = { -1, -1 };
				}
			}
			if (!Hud::kDiarySkills && uiM && uiM->IsMenuOpen(RE::StatsMenu::MENU_NAME) && !mainMenu && !g_filmOn) DrawSkillsChrome(ImGui::GetForegroundDrawList(), io.DisplaySize, io.DisplaySize.y / 1080.0f, static_cast<float>(ImGui::GetTime()));
			if (onMap && !g_filmOn) DrawMapChrome(ImGui::GetForegroundDrawList(), s, io.DisplaySize, io.DisplaySize.y / 1080.0f, static_cast<float>(ImGui::GetTime()), g_skCursor.x < 0 ? ImVec2{ io.DisplaySize.x * 0.5f, io.DisplaySize.y * 0.5f } : g_skCursor, clicks > 0);
			// (Noah, Dec 6: "the cursor disappears on the Tab menu's entries") why it is or isn't drawn, once each time a menu set changes
			{
				static std::string lastWhy;
				const std::string why = fmt::format("cursorUp {} main {} codex {} film {} sk ({:.0f},{:.0f}) skMenu {} padLast {} tween {}", cursorUp, mainMenu, codex, g_filmOn.load(), g_skCursor.x, g_skCursor.y,
					skCursorMenu, static_cast<bool>(g_padLast), uiM && uiM->IsMenuOpen(RE::TweenMenu::MENU_NAME));
				if (why != lastWhy && (uiM && uiM->IsMenuOpen(RE::TweenMenu::MENU_NAME))) {
					static int told = 0;
					if (told++ < 40) logger::info("cursor: {}", why);
				}
				lastWhy = why;
			}
			if (cursorUp && !mainMenu && !codex && !g_filmOn && (g_skCursor.x >= 0 || onMap) && !skCursorMenu) {  // in Skyrim's own menus: ours, right where its cursor is (Dear Diary's where its cursor menu is up)
				const ImVec2 at = g_skCursor.x < 0 ? ImVec2{ io.DisplaySize.x * 0.5f, io.DisplaySize.y * 0.5f } : g_skCursor;  // (the map moves Skyrim's cursor by the left stick: ours follows it)
				DrawPingCursor(ImGui::GetForegroundDrawList(), at, io.DisplaySize.y / 1080.0f, static_cast<float>(ImGui::GetTime()), onMap);
			}
			if (g_veil > 0 && !g_filmOn && !mainMenu) {
				ImGui::GetForegroundDrawList()->AddRectFilled({ 0, 0 }, io.DisplaySize, IM_COL32(0, 0, 0, static_cast<int>(255 * g_veil * g_veil * (3 - 2 * g_veil))));
			}
			// (Dec 20) the new character's intro, over everything: after the survival choice, until the logo has come apart
			if (mainMenu) g_revealOn = false, g_revealReq = false;
			else TickReveal(ImGui::GetForegroundDrawList(), io.DisplaySize);
			{   // (Skyrim's own HUD stays hidden under it, back when it ends)
				static bool rvHid = false;
				if (g_revealOn != rvHid) {
					rvHid = g_revealOn;
					if (auto hud = SafeHud(uiM); hud && hud->uiMovie && !DevTools::HudOff()) hud->uiMovie->SetVisible(!rvHid);
				}
			}
			if (coverPhase) {   // the new game's loading screen: the painting to black (0.6 s), then the black off the creator (1 s)
				float paint = 1.0f, black = 1.0f, fin = 0.0f;
				if (coverPhase == 2) {
					const float u = secs(tCover - coverFade);
					const auto  sm = [](float x) { x = std::clamp(x, 0.0f, 1.0f); return x * x * (3.0f - 2.0f * x); };
					paint = 1.0f - sm(u / 0.6f), black = 1.0f - sm((u - 0.6f) / 1.0f), fin = sm(u / 0.5f);
					if (u >= 1.6f) coverPhase = 0;
				}
				const float  tUp = secs(tCover - coverStart);
				const double L = newGameLen;
				float p = static_cast<float>(tUp < L ? 0.92 * (tUp / L) : 0.92 + 0.06 * (1.0 - std::exp(-(tUp - L) / 10.0)));
				p += (1.0f - p) * fin;
				if (coverPhase) DrawBootScreen(io.DisplaySize, paint, p, "THE ROAD TO RIVERWOOD", "Every night they rise again. Every night, a few more.", black);
			}
			if (g_loadCover > 0.0f && !coverPhase) {
				const float u = g_loadCover;
				// (Noah, Nov 27: "The curse of Alduin loading screen on an existing save should say 'loading save' on the bottom right")
				DrawBootScreen(io.DisplaySize, u * u * (3.0f - 2.0f * u), std::clamp(g_loadP, 0.0f, 1.0f), "LOADING SAVE");
			}
			if (g_doorCover > 0.0f && !coverPhase && g_loadCover <= 0.0f) {
				const float u = g_doorCover;
				DrawBootScreen(io.DisplaySize, u * u * (3.0f - 2.0f * u));
			}
			// (the launch's loading screen, once Skyrim's data is in and our menu ready: faded off over it)
			if (!g_bootDone && !bootScreen) {
				g_bootFade += dt / 1.1f;
				const float u = std::clamp(g_bootFade, 0.0f, 1.0f);
				DrawBootScreen(io.DisplaySize, 1.0f - u * u * (3.0f - 2.0f * u));
				if (g_bootFade >= 1.0f) g_bootDone = true;
			}
			ImGui::Render();
			if (static int n = 0; n++ % 600 == 0) {
				auto* dd = ImGui::GetDrawData();
				D3D11_VIEWPORT vp[4]{};
				UINT           nvp = 4;
				g_context->RSGetViewports(&nvp, vp);
				UINT          sw = 0, sh = 0;
				// (Dec 7, the crash with DLSS Frame Generation on: Community Shaders' swap chain proxy answers the IDXGISwapChain2 query
				// but has no GetSourceSize - calling it crashed the game two minutes in) the source size isn't asked any more
				(void)a_swap;
				auto* win = RE::BSGraphics::Renderer::GetCurrentRenderWindow();
				auto* st = RE::BSGraphics::State::GetSingleton();
				logger::info("hud: sizes window {}x{} at {},{} | state screen {}x{} fbvp {}x{} dynres {:.2f}x{:.2f} | viewport[{}] {:.0f}x{:.0f}+{:.0f},{:.0f} | sourceSize {}x{}",
					win ? win->windowWidth : -1, win ? win->windowHeight : -1, win ? win->windowX : -1, win ? win->windowY : -1, st ? st->screenWidth : 0, st ? st->screenHeight : 0,
					st ? st->frameBufferViewport[0] : 0, st ? st->frameBufferViewport[1] : 0, st ? st->GetRuntimeData().dynamicResolutionWidthRatio : 0.0f,
					st ? st->GetRuntimeData().dynamicResolutionHeightRatio : 0.0f, nvp, vp[0].Width, vp[0].Height, vp[0].TopLeftX, vp[0].TopLeftY, sw, sh);
				logger::info("hud: frame {} display {}x{} fmt {} lists {} verts {} font {} imgui {}", n, desc.BufferDesc.Width, desc.BufferDesc.Height,
					static_cast<int>(desc.BufferDesc.Format), dd ? dd->CmdListsCount : -1, dd ? dd->TotalVtxCount : -1, g_font != nullptr, IMGUI_VERSION);
			}

			ID3D11RenderTargetView* oldRtv = nullptr;
			ID3D11DepthStencilView* oldDsv = nullptr;
			g_context->OMGetRenderTargets(1, &oldRtv, &oldDsv);
			g_context->OMSetRenderTargets(1, &rtv, nullptr);
			ImGui_ImplDX11_RenderDrawData(ImGui::GetDrawData());
			g_context->OMSetRenderTargets(1, &oldRtv, oldDsv);
			if (oldRtv) oldRtv->Release();
			if (oldDsv) oldDsv->Release();
			rtv->Release();
			DevTools::CaptureIfRequested(g_context, a_swap);
		}

		HRESULT WINAPI PresentHook(IDXGISwapChain* a_swap, UINT a_sync, UINT a_flags)
		{
			Watchdog::Beat();
			{   // (Noah, 2026-11-24) the menu music: from the launch's loading screen through the main menu, faded when a game starts
				static bool menuSeen = false;
				bool        want = !g_dataReady.load();
				if (!want) {
					auto* mu = RE::UI::GetSingleton();
					const bool menu = mu && mu->IsMenuOpen(RE::MainMenu::MENU_NAME);
					if (menu) menuSeen = true;
					want = menu || !menuSeen;   // (between the data loaded and the main menu up: still the launch)
					if (menu && mu->IsMenuOpen(RE::LoadingMenu::MENU_NAME)) want = false;   // (a save chosen: the load has begun)
				}
				try {
					Audio::MenuMusic(want);
				} catch (...) {
				}
			}
			if (!g_dataReady.load()) {   // (the launch: Skyrim still reading its data - our loading screen alone)
				try {
					BootFrame(a_swap);
				} catch (...) {
				}
				return g_present(a_swap, a_sync, a_flags);
			}
			// (Noah: "my wait timer should stop when it hits the time that the night starts") waiting runs the clock with
			// the game's own update stopped: the night's arrival is watched from here, every frame, and ends the wait
			if (auto* uiW = RE::UI::GetSingleton(); uiW && uiW->IsMenuOpen(RE::SleepWaitMenu::MENU_NAME) && Save::Flag(Save::kFlagStarted) && Director::NightNow()) {
				static auto lastClose = std::chrono::steady_clock::now() - std::chrono::seconds(5);
				if (std::chrono::steady_clock::now() - lastClose > std::chrono::milliseconds(500)) {
					lastClose = std::chrono::steady_clock::now();
					if (auto* q = RE::UIMessageQueue::GetSingleton()) q->AddMessage(RE::SleepWaitMenu::MENU_NAME, RE::UI_MESSAGE_TYPE::kHide, nullptr);
				}
			}
			try {
				static auto netLast = std::chrono::steady_clock::now();
				const auto  netNow = std::chrono::steady_clock::now();
				Net::Tick(std::clamp(std::chrono::duration<float>(netNow - netLast).count(), 0.0f, 0.25f));  // the co-op party (menus too)
				netLast = netNow;
			} catch (...) {
			}
			const auto ourT0 = std::chrono::steady_clock::now();
			try {
				Frame(a_swap);
			} catch (...) {
			}
			{   // (Dec 2: "My game was also running at 60 FPS, and before it was running at 140") every 10 s the log says the frame rate,
				// what our own drawing cost per frame, the cap in force and the screen's refresh - so a slow-down shows its cause
				static auto winT0 = std::chrono::steady_clock::now();
				static int frames = 0;
				static double ourMs = 0.0, worst = 0.0;
				const double ms = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - ourT0).count();
				++frames, ourMs += ms, worst = std::max(worst, ms);
				const double secs = std::chrono::duration<double>(std::chrono::steady_clock::now() - winT0).count();
				if (secs >= 10.0) {
					DEVMODEW dm{};
					dm.dmSize = sizeof(dm);
					const DWORD hz = ::EnumDisplaySettingsW(nullptr, ENUM_CURRENT_SETTINGS, &dm) ? dm.dmDisplayFrequency : 0;
					auto* ui = RE::UI::GetSingleton();
					logger::info("perf: {:.0f} fps | our HUD {:.2f} ms a frame (worst {:.1f}) | cap {} | vsync {} | paused {} | screen {}x{} {} Hz", frames / secs, ourMs / std::max(1, frames), worst,
						Settings::FpsCap(), Settings::VSync(), ui && ui->GameIsPaused(), dm.dmPelsWidth, dm.dmPelsHeight, hz);
					// (Dec 4: still ~59 plugged in, NVIDIA's limits off, 59 even on the main menu) where each frame's time goes: inside the
					// real Present (a hold downstream - the driver, Windows or an overlay's limiter) or in our cap's wait
					logger::info("perf: a frame {:.1f} ms - {:.1f} in Present, {:.1f} in our cap's wait", 1000.0 * secs / std::max(1, frames), g_presentMs / std::max(1, frames), g_capMs / std::max(1, frames));
					g_presentMs = 0.0, g_capMs = 0.0;
					// once: anything loaded into the game that holds frames (an overlay's limiter - RivaTuner, ReShade, Steam, Discord...)
					static bool listed = false;
					if (!listed) {
						listed = true;
						std::string hooks;
						for (const wchar_t* m : { L"RTSSHooks64.dll", L"RTSSHooks.dll", L"reshade64.dll", L"dxgi.dll", L"d3d11.dll", L"GameOverlayRenderer64.dll", L"DiscordHook64.dll",
							     L"NvCamera64.dll", L"nvspcap64.dll", L"MSIAfterburner.dll", L"SpecialK64.dll", L"sl.interposer.dll", L"igo64.dll", L"overlay64.dll" }) {
							if (HMODULE h = ::GetModuleHandleW(m)) {
								wchar_t path[MAX_PATH]{};
								::GetModuleFileNameW(h, path, MAX_PATH);
								hooks += " | " + std::filesystem::path(path).string();
							}
						}
						logger::info("perf: loaded in the game{}", hooks.empty() ? " - none of the known frame holders" : hooks);
					}
					// (Dec 3, 20:12: "My game is also still kept at 60 FPS ... I really need you to fix that") the log above reads the
					// MAIN screen, but the game's window sits at x 2560 - on the other screen. Every minute: the screen the window is
					// really on and its refresh rate, the graphics card the game draws with, and how the frames are handed over (a
					// window that can't tear is held to its screen's refresh) - so the cap's cause shows
					static int tick = 0;
					if (tick++ % 6 == 0) {
						DXGI_SWAP_CHAIN_DESC sd{};
						if (a_swap && SUCCEEDED(a_swap->GetDesc(&sd))) {
							std::string mon = "?", gpu = "?";
							DWORD       mhz = 0, mw = 0, mh = 0;
							if (HMONITOR hm = ::MonitorFromWindow(sd.OutputWindow, MONITOR_DEFAULTTONEAREST)) {
								MONITORINFOEXW mi{};
								mi.cbSize = sizeof(mi);
								if (::GetMonitorInfoW(hm, &mi)) {
									DEVMODEW md{};
									md.dmSize = sizeof(md);
									if (::EnumDisplaySettingsW(mi.szDevice, ENUM_CURRENT_SETTINGS, &md)) mhz = md.dmDisplayFrequency, mw = md.dmPelsWidth, mh = md.dmPelsHeight;
									char nm[64]{};
									::WideCharToMultiByte(CP_UTF8, 0, mi.szDevice, -1, nm, sizeof(nm) - 1, nullptr, nullptr);
									mon = fmt::format("{}{}", nm, (mi.dwFlags & MONITORINFOF_PRIMARY) ? " (main)" : "");
								}
							}
							IDXGIDevice* dev = nullptr;
							if (SUCCEEDED(a_swap->GetDevice(__uuidof(IDXGIDevice), reinterpret_cast<void**>(&dev))) && dev) {
								IDXGIAdapter* ad = nullptr;
								if (SUCCEEDED(dev->GetAdapter(&ad)) && ad) {
									DXGI_ADAPTER_DESC adesc{};
									if (SUCCEEDED(ad->GetDesc(&adesc))) {
										char nm[256]{};
										::WideCharToMultiByte(CP_UTF8, 0, adesc.Description, -1, nm, sizeof(nm) - 1, nullptr, nullptr);
										gpu = fmt::format("{} ({} MB)", nm, adesc.DedicatedVideoMemory >> 20);
									}
									ad->Release();
								}
								dev->Release();
							}
							BOOL fs = FALSE;
							a_swap->GetFullscreenState(&fs, nullptr);
							const char* fx = sd.SwapEffect == DXGI_SWAP_EFFECT_FLIP_DISCARD ? "flip-discard" : sd.SwapEffect == DXGI_SWAP_EFFECT_FLIP_SEQUENTIAL ? "flip-sequential" :
							                 sd.SwapEffect == DXGI_SWAP_EFFECT_DISCARD ? "discard (blt)" : "sequential (blt)";
							logger::info("perf: window on {} {}x{} {} Hz | gpu {} | swap {} buffers {} tearing {} exclusive {} | buffer {}x{}", mon, mw, mh, mhz, gpu, fx, sd.BufferCount,
								(sd.Flags & 0x800u) != 0 /* DXGI_SWAP_CHAIN_FLAG_ALLOW_TEARING */, fs != FALSE, sd.BufferDesc.Width, sd.BufferDesc.Height);
						}
					}
					winT0 = std::chrono::steady_clock::now(), frames = 0, ourMs = 0.0, worst = 0.0;
				}
			}
			// Frame cap (sheet: movement.fps_cap): sleep most of the gap, spin the last bit for an even pace.
			// (Noah: "make the fps cap in the menu 60fps so i dont overwork my pc with unlimited") the menus - the main menu, the
			// game paused under any menu (inventory, map, the altars) - held to 60; play itself stays unlimited
			// (Noah: "can you increase the menu FPS to 120?") held to 120 now
			float cap = Settings::FpsCap() > 0.0f ? Settings::FpsCap() : gen::kFpsCap;   // (Noah, Nov 27: his cap from the main menu's Settings)
			if (cap <= 0 || cap > 120.0f) {
				auto* ui = RE::UI::GetSingleton();
				if (ui && (ui->GameIsPaused() || ui->IsMenuOpen(RE::MainMenu::MENU_NAME) || ui->IsMenuOpen(RE::LoadingMenu::MENU_NAME))) cap = cap > 0 ? std::min(cap, 120.0f) : 120.0f;   // (loading screens too: they'd spin the GPU at full tilt)
			}
			if (cap > 0) {
				using C = std::chrono::steady_clock;
				static C::time_point next = C::now();
				static const bool fineTimer = (::timeBeginPeriod(1) == TIMERR_NOERROR);  // 1 ms sleeps
				(void)fineTimer;
				const auto frame = std::chrono::duration_cast<C::duration>(std::chrono::duration<double>(1.0 / std::max(1.0, static_cast<double>(cap))));
				auto now = C::now();
				if (next > now) {
					g_capMs += std::chrono::duration<double, std::milli>(next - now).count();
					if (next - now > 2ms) {
						std::this_thread::sleep_for(next - now - 1500us);
					}
					while (C::now() < next) {
						_mm_pause();
					}
				}
				now = C::now();
				next = (now - next > frame * 4) ? now + frame : next + frame;
			}
			// Unlimited frame rate: VSync off whatever SkyrimPrefs.ini says (the launcher keeps resetting it), and
			// Havok's step follows the real frame time so physics stays at normal speed at any frame rate.
			{
				using C = std::chrono::steady_clock;
				static C::time_point last = C::now();
				const auto  now = C::now();
				const float dt = std::chrono::duration<float>(now - last).count();
				last = now;
				static RE::Setting* maxTime = RE::INISettingCollection::GetSingleton() ? RE::INISettingCollection::GetSingleton()->GetSetting("fMaxTime:HAVOK") : nullptr;
				static RE::Setting* maxComplex = RE::INISettingCollection::GetSingleton() ? RE::INISettingCollection::GetSingleton()->GetSetting("fMaxTimeComplex:HAVOK") : nullptr;
				// smoothed: one long frame must not slow the ragdolls (a too-short step leaves bodies drifting down slowly)
				static float avg = 1.0f / 60.0f;
				if (dt > 0.0f && dt < 0.25f) {
					avg += (dt - avg) * 0.1f;
				}
				const float step = std::clamp(avg, 1.0f / 300.0f, 1.0f / 30.0f);
				if (maxTime) {
					maxTime->data.f = step;
				}
				if (maxComplex) {
					maxComplex->data.f = std::max(step, 1.0f / 60.0f);
				}
				// (Dec 4: the 60 found) Skyrim's own frame lock, bLockFramerate - on unless an INI turns it off; "90fps" (one of the
				// small extras Noah took out Nov 28) had turned it off, so the 60 came back with it gone. Off while our VSync is off.
				static RE::Setting* lockFr = RE::INISettingCollection::GetSingleton() ? RE::INISettingCollection::GetSingleton()->GetSetting("bLockFramerate:Display") : nullptr;
				if (lockFr && lockFr->data.b) {
					lockFr->data.b = false;
					logger::info("hud: Skyrim's 60 FPS lock (bLockFramerate) off");
				}
				static bool said = false;
				if (!said) {
					said = true;
					logger::info("hud: frame rate unlimited (VSync {} -> off, Havok step follows the frame){}", a_sync, maxTime ? "" : " [no fMaxTime setting found]");
				}
			}
			const auto pT0 = std::chrono::steady_clock::now();
			const HRESULT hr = g_present(a_swap, Settings::VSync() ? 1u : (gen::kFpsCap > 0 ? a_sync : 0u), a_flags);   // (VSync: his choice in Settings)
			g_presentMs += std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - pT0).count();
			return hr;
		}
	}

	namespace Hud
	{
		// (Noah: "the party UI needs to be navigable with a controller") while the party window is up over the main menu
		// or the Esc journal, the keys and buttons are the window's alone: the menu under it doesn't also move or take them
		struct MenuControlsGate
		{
			static RE::BSEventNotifyControl thunk(RE::MenuControls* a_this, RE::InputEvent* const* a_ev, RE::BSTEventSource<RE::InputEvent*>* a_src)
			{
				if (a_ev && *a_ev) RaceTidy::Keys(*a_ev);
				// (Noah, Nov 28: "a keybinds section ... in game settings" - his pick: our Settings page in game too) the Esc menu's
				// Settings opens ours: its press (Enter / E / A, or a click while it is the one chosen) never reaches Skyrim's
				if (a_ev && *a_ev && !g_tmGame && Hud::kTally && g_sysSettings.load() >= 0 && !g_sysPath.empty() && !StartOwn(RE::UI::GetSingleton())) {
					auto* ui = RE::UI::GetSingleton();
					if (ui && ui->IsMenuOpen(RE::JournalMenu::MENU_NAME) && !ui->IsMenuOpen(RE::MainMenu::MENU_NAME) && !g_partyOpen) {
						bool press = false;
						for (auto* e = *a_ev; e; e = e->next) {
							auto* b = e->AsButtonEvent();
							if (!b || !b->IsDown()) continue;
							const auto id = b->GetIDCode();
							const auto dev = b->GetDevice();
							press = press || (dev == RE::INPUT_DEVICE::kKeyboard && (id == 0x1C || id == 0x12 || id == 0x9C)) || (dev == RE::INPUT_DEVICE::kGamepad && id == 0x1000) || (dev == RE::INPUT_DEVICE::kMouse && id == 0);
						}
						auto jm = press ? ui->GetMenu(RE::JournalMenu::MENU_NAME) : nullptr;
						RE::GFxValue sel;
						if (jm && jm->uiMovie && jm->uiMovie->GetVariable(&sel, (g_sysPath + ".selectedIndex").c_str()) && sel.IsNumber() && static_cast<int>(sel.GetNumber()) == g_sysSettings.load()) {
							RE::GFxValue vis;   // (the System page, not the quests: its list is up)
							if (!jm->uiMovie->GetVariable(&vis, (g_sysPath + "._visible").c_str()) || !vis.IsBool() || vis.GetBool()) {
								g_tmGame = true;
								logger::info("settings: the Esc menu's Settings - ours opened");
							}
						}
					}
				}
				auto* gui = RE::UI::GetSingleton();
				// (Dec 16, his pick "Remove it": after the test kit the d-pad in the Inventory and Magic menus moved several rows a press and raced
				// when held - "one press moves several items, holding it speeds up a lot") the d-pad's up and down in Skyrim's item menus kept to
				// one steady pace whatever feeds them: one row a press (a second press within 0.08 s is the same one), and held, one row every
				// 0.12 s after 0.4 s - each of those passed on as a fresh press, the game's own repeat never seen
				if (a_ev && *a_ev && gui && !g_tmGame && !g_partyOpen && !g_menuOwn && !StartOwn(gui) &&
					(gui->IsMenuOpen(RE::InventoryMenu::MENU_NAME) || gui->IsMenuOpen(RE::MagicMenu::MENU_NAME) || gui->IsMenuOpen(RE::ContainerMenu::MENU_NAME) ||
						gui->IsMenuOpen(RE::BarterMenu::MENU_NAME) || gui->IsMenuOpen(RE::FavoritesMenu::MENU_NAME) || gui->IsMenuOpen(RE::GiftMenu::MENU_NAME))) {
					using clk = std::chrono::steady_clock;
					static clk::time_point lastPass[2]{};
					std::array<RE::InputEvent*, 96> all{};
					std::array<RE::InputEvent*, 96> nexts{};
					std::size_t n = 0;
					bool dropped = false;
					for (auto* e = *a_ev; e && n < all.size(); e = e->next) all[n] = e, nexts[n] = e->next, ++n;
					RE::InputEvent*  head = nullptr;
					RE::InputEvent** tail = &head;
					const auto now = clk::now();
					for (std::size_t i = 0; i < n; ++i) {
						auto* b = all[i]->GetEventType() == RE::INPUT_EVENT_TYPE::kButton ? all[i]->AsButtonEvent() : nullptr;
						const auto id = b ? b->GetIDCode() : 0u;
						if (b && b->GetDevice() == RE::INPUT_DEVICE::kGamepad && (id == 0x0001 || id == 0x0002) && b->GetRuntimeData().value > 0.0f) {
							auto& lp = lastPass[id == 0x0001 ? 0 : 1];
							const float since = std::chrono::duration<float>(now - lp).count();
							const float held = b->GetRuntimeData().heldDownSecs;
							const bool pass = held <= 0.0f ? since >= 0.08f : (held >= 0.4f && since >= 0.12f);
							if (!pass) { dropped = true; continue; }
							b->GetRuntimeData().heldDownSecs = 0.0f;   // (a fresh press to the menu)
							lp = now;
						}
						*tail = all[i], tail = &all[i]->next;
					}
					*tail = nullptr;
					if (dropped) {
						RE::BSEventNotifyControl r = RE::BSEventNotifyControl::kContinue;
						if (head) { RE::InputEvent* const kept = head; r = func(a_this, &kept, a_src); }
						for (std::size_t i = 0; i < n; ++i) all[i]->next = nexts[i];
						return r;
					}
					for (std::size_t i = 0; i < n; ++i) all[i]->next = nexts[i];
				}
				// (Noah, Dec 5: "I am unable to select my map, inventory, magic, or skills menus with controller ... It also won't let me close the
				// nav menu" - and the keyboard and clicks did nothing either) the Tab menu is Dear Diary's since his Dec 3 pick, not our ring:
				// it was still taken for ours here, so every key, button and click was kept from it. Only our own ring takes them now
				const bool oursUp = gui && (StartOwn(gui) || (Hud::kTally && !Hud::kDiaryTween && TweenOurs(gui)));   // (Noah, Nov 28: our ring and our journal take every key)
				if ((g_partyOpen || g_menuOwn || g_tmGame || oursUp) && a_ev && *a_ev) {
					auto* ui = RE::UI::GetSingleton();
					const bool main = ui && ui->IsMenuOpen(RE::MainMenu::MENU_NAME);
					if (ui && ((g_partyOpen && (ui->IsMenuOpen(RE::JournalMenu::MENU_NAME) || main)) || (g_menuOwn && main && !ui->IsMenuOpen(RE::MessageBoxMenu::MENU_NAME)) ||
							   (g_tmGame && ui->IsMenuOpen(RE::JournalMenu::MENU_NAME)) || oursUp)) {
						// (Noah, Nov 28: "the selection is not accurate to where the mouse cursor is") only the keys, the buttons and the
						// sticks are kept from the menu under ours - the mouse's movement still reaches Skyrim, so its cursor (where
						// its own boxes take clicks) and ours never part. The batch is relinked without them, then put back as it was.
						std::array<RE::InputEvent*, 96> all{};
						std::array<RE::InputEvent*, 96> nexts{};
						std::size_t n = 0;
						for (auto* e = *a_ev; e && n < all.size(); e = e->next) all[n] = e, nexts[n] = e->next, ++n;
						RE::InputEvent*  head = nullptr;
						RE::InputEvent** tail = &head;
						for (std::size_t i = 0; i < n; ++i) {
							const auto t = all[i]->GetEventType();
							// (Noah, Dec 14, A10: after the class change, the controller moved and scrolled Skyrim's menus far too fast) a release
							// kept from Skyrim left its stick or button held - its own repeat ran on in every menu after ours. The let-go of a
							// button, and a stick come back to the middle, always reach it
							if (t == RE::INPUT_EVENT_TYPE::kButton) { if (auto* b = all[i]->AsButtonEvent(); b && b->IsUp()) { *tail = all[i], tail = &all[i]->next; continue; } }
							if (t == RE::INPUT_EVENT_TYPE::kThumbstick) { if (auto* ts = static_cast<RE::ThumbstickEvent*>(all[i]); std::abs(ts->xValue) + std::abs(ts->yValue) < 0.05f) { *tail = all[i], tail = &all[i]->next; continue; } }
							if (t == RE::INPUT_EVENT_TYPE::kButton || t == RE::INPUT_EVENT_TYPE::kThumbstick || t == RE::INPUT_EVENT_TYPE::kChar) continue;
							*tail = all[i], tail = &all[i]->next;
						}
						*tail = nullptr;
						if (!head) {
							for (std::size_t i = 0; i < n; ++i) all[i]->next = nexts[i];
							return RE::BSEventNotifyControl::kContinue;
						}
						RE::InputEvent* const kept = head;
						const auto r = func(a_this, &kept, a_src);
						for (std::size_t i = 0; i < n; ++i) all[i]->next = nexts[i];
						return r;
					}
				}
				return func(a_this, a_ev, a_src);
			}
			static inline REL::Relocation<decltype(thunk)> func;
		};
		void OnLeftStick(float a_x, float a_y)
		{
			g_lsX = a_x, g_lsY = a_y;
			// (Dec 5: the d-pad moving 5 or more after the Tester's Kit) a stick held over the last frames before a menu changed - its
			// release lost with it - is let go when the menus change (src/HudTallyMenu.inl TmStick reads the controller itself too)
		}
		std::pair<float, float> LeftStick() { return { g_lsX.load(), g_lsY.load() }; }
		void InstallInputGate()
		{
			REL::Relocation<std::uintptr_t> vt{ RE::VTABLE_MenuControls[0] };
			MenuControlsGate::func = vt.write_vfunc(0x1, MenuControlsGate::thunk);
			logger::info("party: the menus give the party window their keys while it is open");
		}

		State&      Edit() { return g_state; }
		std::mutex& Lock() { return g_lock; }

		void Essence(const RE::NiPoint3& a_at)
		{
			auto* cam = RE::Main::WorldRootCamera();
			if (!cam) return;
			float x = 0, y = 0, z = 0;
			cam->WorldPtToScreenPt3(a_at, x, y, z, 1e-5f);   // (Noah, Nov 29: "pop up above the head of the night enemy killed" - the callers give the point over the head)
			if (z < 0 || x < -0.2f || x > 1.2f || y < -0.2f || y > 1.2f) { x = 0.5f, y = 0.45f; }  // (off screen: from the middle)
			else y = 1.0f - y;
			std::scoped_lock l(g_lock);
			if (g_state.motes.size() < 24) g_state.motes.push_back({ x, y, 0.0f, static_cast<float>(std::max(1, g_state.lastGain > 0 ? g_state.lastGain : 10)) });
		}
		// (Noah, 2026-11-23: "include subtitles for the echo alter and character (player) voices ... use Edge's UI for subtitles so
		// it's all consistent" - "subtitle the altar with Edge UI's subtitle design, not a pop-up card") the line goes into the HUD's
		// own subtitle line (Edge UI draws it), at the size the Mod Configuration menu sets, and is taken off again when it has
		// been said - unless someone else's words have taken the line meanwhile
		namespace
		{
			std::atomic<std::uint32_t> g_subGen{ 0 };
			std::string                g_subShown;
			struct SubBase { bool read = false; double x = 0, y = 0, w = 0, h = 0, sx = 100, sy = 100; bool vis = true, en = true; };
			SubBase g_subBase;
			constexpr const char* kSubHolder = "_root.HUDMovieBaseInstance.SubtitleTextHolder";
			RE::GFxMovieView* HudMovie()
			{
				auto* ui = RE::UI::GetSingleton();
				auto  hud = ui ? ui->GetMenu(RE::HUDMenu::MENU_NAME) : nullptr;
				return hud && hud->uiMovie ? hud->uiMovie.get() : nullptr;
			}
			double SubNum(RE::GFxMovieView* a_mv, const std::string& a_path, double a_def)
			{
				RE::GFxValue v;
				return a_mv->GetVariable(&v, a_path.c_str()) && v.IsNumber() ? v.GetNumber() : a_def;
			}
		}
		void Subtitle(std::string a_text, float a_seconds)
		{
			if (a_text.empty() || !Settings::Subtitles()) return;
			const auto  my = ++g_subGen;
			const float size = Settings::SubtitleSize();
			logger::info("subtitle: {}", a_text);
			Tasks::AddUI([t = std::move(a_text), size] {
				auto* mv = HudMovie();
				if (!mv) return;
				const std::string h = kSubHolder;
				if (!g_subBase.read) {   // (Edge UI's own place and size for the line, read once: ours scales about its centre)
					RE::GFxValue probe;
					if (!mv->GetVariable(&probe, kSubHolder) || !probe.IsDisplayObject()) {
						logger::warn("subtitle: the HUD has no subtitle line ({}) - not shown", h);
						return;
					}
					g_subBase.read = true;
					g_subBase.x = SubNum(mv, h + "._x", 0), g_subBase.y = SubNum(mv, h + "._y", 0);
					g_subBase.w = SubNum(mv, h + "._width", 0), g_subBase.h = SubNum(mv, h + "._height", 0);
					g_subBase.sx = SubNum(mv, h + "._xscale", 100), g_subBase.sy = SubNum(mv, h + "._yscale", 100);
					RE::GFxValue vis;
					g_subBase.vis = !(mv->GetVariable(&vis, (h + "._visible").c_str()) && vis.IsBool()) || vis.GetBool();
					RE::GFxValue en;   // (Skyrim's own subtitle setting: ShowSubtitle shows the field only when it is on)
					g_subBase.en = !(mv->GetVariable(&en, (h + ".textField.enabled").c_str()) && en.IsBool()) || en.GetBool();
				}
				const double k = size;
				mv->SetVariable((h + "._xscale").c_str(), RE::GFxValue(g_subBase.sx * k));
				mv->SetVariable((h + "._yscale").c_str(), RE::GFxValue(g_subBase.sy * k));
				mv->SetVariable((h + "._x").c_str(), RE::GFxValue(g_subBase.x + g_subBase.w * (1.0 - k) * 0.5));
				mv->SetVariable((h + "._y").c_str(), RE::GFxValue(g_subBase.y + g_subBase.h * (1.0 - k)));
				mv->SetVariable((h + "._visible").c_str(), RE::GFxValue(true));   // (ours show even with Skyrim's own subtitles off)
				mv->SetVariable((h + ".textField.enabled").c_str(), RE::GFxValue(true));
				RE::GFxValue arg(t.c_str());
				mv->Invoke("_root.HUDMovieBaseInstance.ShowSubtitle", nullptr, &arg, 1);
				g_subShown = t;
				// (Noah, 2026-11-24: "the subtitles from the echo altar need to be centered with the screen") the line's own box set
				// over the middle of what the screen shows (Edge UI's place for it sat off centre on the 16:10 screen, and the
				// scaling moved it further)
				// (2026-11-24, again: "the subtitles aren't centered with my screen" - Stage.visibleRect is not set in the HUD's
				// movie, so the centring above never ran) the screen's middle in the movie's own units from the movie itself
				{
					const RE::GRectF vr = mv->GetVisibleFrameRect();
					const double want = (static_cast<double>(vr.left) + vr.right) * 0.5;
					RE::GFxValue holder, root, tf, b, x0, x1;
					double mid = 0;
					bool have = false;
					if (mv->GetVariable(&holder, kSubHolder) && holder.IsDisplayObject() && mv->GetVariable(&root, "_root")) {
						RE::GFxValue target = holder.GetMember("textField", &tf) && tf.IsDisplayObject() ? tf : holder;
						if (target.Invoke("getBounds", &b, &root, 1) && b.IsObject() && b.GetMember("xMin", &x0) && b.GetMember("xMax", &x1) && x0.IsNumber() && x1.IsNumber() &&
							x1.GetNumber() > x0.GetNumber()) {
							mid = (x0.GetNumber() + x1.GetNumber()) * 0.5, have = true;
						} else {   // (no bounds: the box by its own place and width, the HUD's own clip at the movie's origin)
							const double hs = SubNum(mv, h + "._xscale", 100) / 100.0, fx = SubNum(mv, h + ".textField._x", 0), fw = SubNum(mv, h + ".textField._width", 0);
							const double bx = SubNum(mv, "_root.HUDMovieBaseInstance._x", 0);
							if (fw > 0) mid = bx + SubNum(mv, h + "._x", g_subBase.x) + (fx + fw * 0.5) * hs, have = true;
						}
					}
					static int told = 0;
					if (have && vr.right > vr.left) {
						const double hx = SubNum(mv, h + "._x", g_subBase.x);
						mv->SetVariable((h + "._x").c_str(), RE::GFxValue(hx + (want - mid)));
						if (told++ < 3) logger::info("subtitle: centred ({:.0f} -> {:.0f}, the screen {:.0f}..{:.0f} in the movie)", mid, want, vr.left, vr.right);
					} else if (told++ < 3) {
						logger::warn("subtitle: could not centre (box found {}, screen {:.0f}..{:.0f})", have, vr.left, vr.right);
					}
				}
			});
			Tasks::Later(std::max(1.5f, a_seconds), [my] {
				if (g_subGen.load() != my) return;   // (a newer line of ours is up)
				Tasks::AddUI([] {
					auto* mv = HudMovie();
					if (!mv || g_subShown.empty()) return;
					RE::GFxValue now;
					const bool read = mv->GetVariable(&now, (std::string(kSubHolder) + ".textField.text").c_str()) && now.IsString();
					if (!read || std::string(now.GetString()).find(g_subShown.substr(0, 12)) != std::string::npos) {
						mv->Invoke("_root.HUDMovieBaseInstance.HideSubtitle", nullptr, nullptr, 0);
					}
					// Edge UI's own size and place back for everyone else's words
					const std::string h = kSubHolder;
					mv->SetVariable((h + "._xscale").c_str(), RE::GFxValue(g_subBase.sx));
					mv->SetVariable((h + "._yscale").c_str(), RE::GFxValue(g_subBase.sy));
					mv->SetVariable((h + "._x").c_str(), RE::GFxValue(g_subBase.x));
					mv->SetVariable((h + "._y").c_str(), RE::GFxValue(g_subBase.y));
					mv->SetVariable((h + "._visible").c_str(), RE::GFxValue(g_subBase.vis));
					mv->SetVariable((h + ".textField.enabled").c_str(), RE::GFxValue(g_subBase.en));
					g_subShown.clear();
				});
			});
		}
		void Say(std::string a_who, std::string a_line, float a_seconds)
		{
			// (Noah, 2026-11-23: "remove 5" - the townsfolk's lines) never shown any more
			logger::info("townsfolk (not shown): {}: {}", a_who, a_line);
			(void)a_seconds;
			return;
			std::scoped_lock l(g_lock);
			g_state.sayWho = std::move(a_who), g_state.sayLine = std::move(a_line), g_state.sayTime = a_seconds;
		}
		// (the UI audit: last write won - a trial's progress, the relic's line, the curse broken were wiped by the next line a
		// moment later) a message waits its turn behind another (four at most), and a short callout never wipes a message
		// (Noah: "the in-game pop-ups ... Can you remove all of those pop-ups? ... the notifications should be just the items that
		// we receive and the objective displayed in the Echo Altar") no banner across the screen any more: the line goes to the
		// log only; what you're given shows in the HUD's item feed (Forms::Give), what you're after on the compass and at the altar
		bool g_banners = false;  // (kept for a dev who wants them back)
		void ShowBanner(std::string a_text, float a_seconds);
		int TakeMapTravel() { return g_mapTravel.exchange(-1); }
		void Banner(std::string a_text, float a_seconds)
		{
			if (!g_banners) {
				logger::info("banner (not shown): {}", a_text);
				return;
			}
			ShowBanner(std::move(a_text), a_seconds);
		}
		// (Noah: "I also want the learning a new shout pop up to appear so that players know which shout they learned ... the
		// dragon's updraft shout as well") the one message across the screen still shown: a shout learned, its name and words
		// (Noah: "I also want the quest & new shout unlocked UI to come back") the quests' own lines - a trial taken up, its
		// progress, a trial or a hidden quest done, a city freed, a relic reclaimed - cross the screen again, as the shout learned
		// does; every other banner stays in the log
		// (Noah, 2026-11-23: "remove all of these pop ups ... keep the hints for Carian Wand and Flask Lock Pistol") the quests'
		// lines go to the log only now; the two weapons' hints (Hint) are the only lines still shown across the screen
		void QuestBanner(std::string a_text, float a_seconds)
		{
			(void)a_seconds;
			logger::info("quest (not shown): {}", a_text);
		}
		// (Noah, Nov 26 doc: the hints - "dont include this only the Lore Cards") the log only
		void Edge(std::uint32_t a_rgb, float a_k) { g_edgeRgb = a_rgb, g_edge = a_k, g_edgeAt = std::chrono::steady_clock::now(); }
		void Shade(float a_k) { g_shade = std::clamp(a_k, 0.0f, 1.0f); }
		void Hint(std::string a_text, float a_seconds) { (void)a_seconds; logger::info("hint (not shown): {}", a_text); }
		namespace { std::string g_wcTitle, g_wcText; std::chrono::steady_clock::time_point g_wcAt{}; float g_wcLen = 0; }
		void WeaponCard(std::string a_title, std::string a_text, float a_seconds)
		{
			std::scoped_lock l(g_lock);
			g_wcTitle = std::move(a_title), g_wcText = std::move(a_text), g_wcLen = a_seconds, g_wcAt = std::chrono::steady_clock::now();
		}
		void DrawWeaponCard(ImDrawList* dl, ImVec2 size, float k)   // bottom right, clear of the essence (bottom left): a gold rule, the name, what it does
		{
			std::string t, x;
			float a = 0;
			{
				std::scoped_lock l(g_lock);
				const float e = std::chrono::duration<float>(std::chrono::steady_clock::now() - g_wcAt).count();
				if (g_wcText.empty() || e > g_wcLen) return;
				a = std::min({ 1.0f, e / 0.35f, (g_wcLen - e) / 0.5f });
				t = g_wcTitle, x = g_wcText;
			}
			const float w = std::min(380 * k, size.x * 0.3f), px = 13 * k, x0 = size.x - 40 * k - w;
			std::vector<std::string> rows(1);
			{
				std::istringstream in(x);
				std::string        wd;
				while (in >> wd) {
					if (!rows.back().empty() && Measure(g_body, px, rows.back() + " " + wd).x > w - 16 * k) rows.emplace_back();
					rows.back() += (rows.back().empty() ? "" : " ") + wd;
				}
			}
			const float h = 22 * k + rows.size() * px * 1.3f, y0 = size.y - 150 * k - h;
			dl->AddRectFilledMultiColor({ x0 - 20 * k, y0 - 8 * k }, { size.x, y0 + h + 8 * k }, IM_COL32(0, 0, 0, 0), IM_COL32(0, 0, 0, static_cast<int>(110 * a)), IM_COL32(0, 0, 0, static_cast<int>(110 * a)), IM_COL32(0, 0, 0, 0));
			dl->AddLine({ x0 - 8 * k, y0 }, { x0 - 8 * k, y0 + h }, Fade(kGold, 0.9f * a), 2 * k);
			Txt(dl, g_title, 15 * k, { x0, y0 }, Fade(kGold, a), Upper(t), 1 * k, Fade(IM_COL32(0, 0, 0, 200), a));
			float y = y0 + 22 * k;
			for (const auto& r : rows) { Txt(dl, g_body, px, { x0, y }, Fade(IM_COL32(220, 216, 205, 255), a), r, 1 * k, Fade(IM_COL32(0, 0, 0, 200), a)); y += px * 1.3f; }
		}
		// (Noah, 2026-11-23: "use the Edge's UI for learning the new shouts from our mod") Skyrim's own word-of-power notice -
		// the dragon words drawn letter by letter over the shout's name, as Edge UI styles it - through the HUD's own
		// ShowNotification (its kind 3, SHOUT_UPDATE); our banner only if the HUD can't be reached
		void ShoutLearned(std::string_view a_name, std::string_view a_words)
		{
			logger::info("hud: shout learned - {} ({})", a_name, a_words);
			Forms::Play(gen::Sound::shout_learned);
			Tasks::AddUI([name = std::string(a_name), words = std::string(a_words)] {
				auto* ui = RE::UI::GetSingleton();
				auto  hud = ui ? ui->GetMenu(RE::HUDMenu::MENU_NAME) : nullptr;
				bool  ok = false;
				if (hud && hud->uiMovie) {
					std::string up = name;
					std::transform(up.begin(), up.end(), up.begin(), [](unsigned char c) { return static_cast<char>(std::toupper(c)); });
					RE::GFxValue args[9] = { RE::GFxValue(up.c_str()), RE::GFxValue(""), RE::GFxValue(""), RE::GFxValue(0.0), RE::GFxValue(3.0),
						RE::GFxValue(0.0), RE::GFxValue(0.0), RE::GFxValue(0.0), RE::GFxValue(words.c_str()) };
					ok = hud->uiMovie->Invoke("_root.HUDMovieBaseInstance.QuestUpdateBaseInstance.ShowNotification", nullptr, args, 9);   // (QuestNotification: its 9th, the dragon words, drawn when the kind is 3)
				}
				if (!ok) {
					logger::warn("hud: the HUD's shout notice could not be shown - our own line instead");
					ShowBanner("SHOUT LEARNED: " + name + (words.empty() ? std::string() : "  -  " + words), 6.0f);
				}
			});
		}
		void ShowBanner(std::string a_text, float a_seconds)
		{
			std::scoped_lock l(g_lock);
			auto&      S = g_state;
			const bool busy = S.bannerTime > 0.5f;
			if (busy && S.banner == a_text) {
				S.bannerTime = std::max(S.bannerTime, a_seconds);
				return;
			}
			if (busy && S.bannerTotal >= 2.0f && a_seconds < 1.0f) return;  // (a cosmetic callout - CRUSHED, GORED - never wipes a message)
			if (busy && S.bannerTotal >= 2.0f && a_seconds < 2.0f) {
				// (the review: a boss's telegraph - "draws breath", "leaps - move!" - must be seen) it takes over for its moment, and
				// the message showing comes back after it
				if (S.bannerTime > 1.0f && g_bannerQ.size() < 6) g_bannerQ.emplace_front(S.banner, S.bannerTime);
				S.banner = std::move(a_text);
				S.bannerTime = S.bannerTotal = a_seconds;
				return;
			}
			if (busy && S.bannerTotal >= 2.0f) {
				if (std::none_of(g_bannerQ.begin(), g_bannerQ.end(), [&](const auto& q) { return q.first == a_text; }) && g_bannerQ.size() < 4) g_bannerQ.emplace_back(std::move(a_text), a_seconds);
				S.bannerTime = std::min(S.bannerTime, 2.5f);  // (and the line showing makes way soon)
				return;
			}
			S.banner = std::move(a_text);
			S.bannerTime = S.bannerTotal = a_seconds;
		}

		void OnClick() { ++g_clicks; }
		bool PadLast() { return g_padLast; }
		void NotePad() { g_padLast = true; }
		std::string PadWord(std::string_view a_x)
		{
			if (!Settings::PlayStationIcons()) return std::string(a_x == "BACK" ? "View" : a_x == "START" ? "Menu" : a_x);
			return a_x == "A" ? "X" : a_x == "B" ? "O" : a_x == "X" ? "Square" : a_x == "Y" ? "Triangle" : a_x == "LB" ? "L1" : a_x == "RB" ? "R1" :
			       a_x == "LT" ? "L2" : a_x == "RT" ? "R2" : a_x == "BACK" ? "Create" : a_x == "START" ? "Options" : std::string(a_x);
		}
		void OnMouseMove(float a_dx, float a_dy)
		{
			g_mouseDX = g_mouseDX + a_dx, g_mouseDY = g_mouseDY + a_dy;
			if (std::abs(a_dx) + std::abs(a_dy) > 3.0f) {
				g_padLast = false;
			}
		}
		// the main menu by pad or keys: up / down through every word (Skyrim's and ours), A / Enter presses ours
		void OnMenuButton(const RE::ButtonEvent* a_b)
		{
			if (a_b && a_b->IsDown()) {
				g_padLast = a_b->GetDevice() == RE::INPUT_DEVICE::kGamepad;
			}
			if (a_b && a_b->GetDevice() == RE::INPUT_DEVICE::kMouse && a_b->GetIDCode() == 0) g_mouseHeld = a_b->IsPressed();
			// (Noah, Nov 28: the Keybinds tab) a key being waited for takes the next press, and nothing else does
			if (const int w = g_bindWait.load(); w >= 0 && a_b && a_b->IsDown()) {
				const auto dev = a_b->GetDevice();
				const int  id = static_cast<int>(a_b->GetIDCode());
				if (dev == RE::INPUT_DEVICE::kKeyboard && id == 0x01) g_bindGot = -2;   // Esc: never mind
				else if (w == 0 && dev == RE::INPUT_DEVICE::kKeyboard) g_bindGot = id;
				else if (w == 0 && dev == RE::INPUT_DEVICE::kMouse) {
					g_bindGot = 0x100 | id;
					if (id == 0) g_clicks = std::max(0, g_clicks.load() - 1);   // (the click is the key, not a press on the page)
				} else if (w == 1 && dev == RE::INPUT_DEVICE::kGamepad) g_bindGot = id;
				else return;
				g_bindWait = -1;
				return;
			}
			auto* ui = RE::UI::GetSingleton();
			// the Party tab in the Esc journal: P, or Triangle / Y
			const bool partyScreen = ui && ((ui->IsMenuOpen(RE::JournalMenu::MENU_NAME) && !ui->IsMenuOpen(RE::MainMenu::MENU_NAME)) || (ui->IsMenuOpen(RE::MainMenu::MENU_NAME) && Net::Available()));
			if (a_b && a_b->IsDown() && partyScreen &&
				((a_b->GetDevice() == RE::INPUT_DEVICE::kKeyboard && static_cast<int>(a_b->GetIDCode()) == Settings::Key(Settings::kKeyParty)) ||
				 ((!Hud::kEdgeHud || !g_sys.found) && a_b->GetDevice() == RE::INPUT_DEVICE::kGamepad && static_cast<int>(a_b->GetIDCode()) == Settings::PadKey(Settings::kKeyParty)))) {
				g_partyOpen = !g_partyOpen;
				g_partyFocus = 0;
			}
			if (a_b && a_b->IsDown() && ui && ui->IsMenuOpen(RE::MainMenu::MENU_NAME)) {
				const auto id = a_b->GetIDCode();
				const auto dev = a_b->GetDevice();
				const bool accept = (dev == RE::INPUT_DEVICE::kGamepad && id == 0x1000) || (dev == RE::INPUT_DEVICE::kKeyboard && (id == 0x1C || id == 0x12 || id == 0x9C));
				const bool back = (dev == RE::INPUT_DEVICE::kGamepad && id == 0x2000) || (dev == RE::INPUT_DEVICE::kKeyboard && (id == 0x0E || id == 0x0F || id == 0x01)) || (dev == RE::INPUT_DEVICE::kMouse && id == 1);
				if (!g_partyOpen && accept) ++g_mainAccept;
				else if (g_partyOpen && back) g_partyOpen = false;
			}
			if (a_b && a_b->IsDown() && ui && ui->IsMenuOpen(RE::JournalMenu::MENU_NAME) && !ui->IsMenuOpen(RE::MainMenu::MENU_NAME)) {
				const auto id = a_b->GetIDCode();
				const auto dev = a_b->GetDevice();
				const bool accept = (dev == RE::INPUT_DEVICE::kGamepad && id == 0x1000) || (dev == RE::INPUT_DEVICE::kKeyboard && (id == 0x1C || id == 0x12 || id == 0x9C));
				const bool back = (dev == RE::INPUT_DEVICE::kGamepad && id == 0x2000) || (dev == RE::INPUT_DEVICE::kKeyboard && (id == 0x0E || id == 0x0F)) || (dev == RE::INPUT_DEVICE::kMouse && id == 1 && g_partyOpen);
				if (!g_partyOpen && accept) ++g_sysAccept;      // (the PARTY entry looks on the next frame whether it is the one selected)
				else if (g_partyOpen && back) g_partyOpen = false;  // (B / Backspace / Tab: back to the list)
			}
			if (a_b && a_b->IsDown() && ui && g_partyOpen && (ui->IsMenuOpen(RE::JournalMenu::MENU_NAME) || ui->IsMenuOpen(RE::MainMenu::MENU_NAME))) {  // (Noah) the party window by D-pad / arrows
				const auto id = a_b->GetIDCode();
				const auto dev = a_b->GetDevice();
				if ((dev == RE::INPUT_DEVICE::kGamepad && id == 0x0001) || (dev == RE::INPUT_DEVICE::kKeyboard && id == 0xC8)) g_partyFocus = g_partyFocus - 1;
				else if ((dev == RE::INPUT_DEVICE::kGamepad && id == 0x0002) || (dev == RE::INPUT_DEVICE::kKeyboard && id == 0xD0)) g_partyFocus = g_partyFocus + 1;
				else if ((dev == RE::INPUT_DEVICE::kGamepad && id == 0x1000) || (dev == RE::INPUT_DEVICE::kKeyboard && id == 0x1C)) g_partyPress = 1;
			}
			if (a_b && a_b->IsDown() && ui && g_cxOpenBook >= 0 && ui->IsMenuOpen(RE::BookMenu::MENU_NAME)) {  // the Codex
				const auto id = a_b->GetIDCode();
				const auto dev = a_b->GetDevice();
				if (dev == RE::INPUT_DEVICE::kKeyboard) {
					// (Noah: "left or right changes the category on the top and up and down control what's in that category") the
					// keys as the pad: left/right (A/D, Q/E) the tab, up/down (W/S) its sections or chapters, the wheel scrolls
					if (id == 0xC8 || id == 0x11) --g_cxChapter;                         // up, W
					else if (id == 0xD0 || id == 0x1F) ++g_cxChapter;                    // down, S
					else if (id == 0xCB || id == 0x1E || id == 0x10) --g_cxBook;         // left, A, Q
					else if (id == 0xCD || id == 0x20 || id == 0x12) ++g_cxBook;         // right, D, E
					else if (id == 0xC9) g_cxScroll -= 6;              // page up
					else if (id == 0xD1) g_cxScroll += 6;              // page down
					else if (id == 0x1C || id == 0x39) ++g_cxFull;     // Enter, Space: the whole text
				} else if (dev == RE::INPUT_DEVICE::kMouse) {
					if (id == 8) g_cxScroll -= 1;
					else if (id == 9) g_cxScroll += 1;
				} else if (dev == RE::INPUT_DEVICE::kGamepad) {
					// (Noah: "the D pad for navigation on all the tabs and categories (left or right changes the category on the top and
					// up and down control what's in that category) and A/X for select B/O for back/exit")
					if (id == 0x0001) --g_cxChapter;                       // d-pad up
					else if (id == 0x0002) ++g_cxChapter;                  // d-pad down
					else if (id == 0x0004 || id == 0x0100) --g_cxBook;     // d-pad left, LB
					else if (id == 0x0008 || id == 0x0200) ++g_cxBook;     // d-pad right, RB
					else if (id == 0x1000) ++g_cxFull;                     // A / cross: open the section's whole text
				}
				return;
			}
			// F1, in the world: the Codex, at your class's guide (the lore, before you have a class)
			if (a_b && a_b->IsDown() && InGame() && !(ui && ui->GameIsPaused()) &&
				((a_b->GetDevice() == RE::INPUT_DEVICE::kKeyboard && static_cast<int>(a_b->GetIDCode()) == Settings::Key(Settings::kKeyCodex)) ||
				 (a_b->GetDevice() == RE::INPUT_DEVICE::kGamepad && Settings::PadKey(Settings::kKeyCodex) >= 0 && static_cast<int>(a_b->GetIDCode()) == Settings::PadKey(Settings::kKeyCodex)))) {
				Tasks::AddUI([] {
					const int cls = Classes::Get();
					(void)cls;   // (Noah: one book - The Curse of Alduin, every class a tab in it)
					auto* book = RE::TESDataHandler::GetSingleton()->LookupForm<RE::TESObjectBOOK>(gen::kDirgeBook, gen::kPlugin);
					auto* pl = RE::PlayerCharacter::GetSingleton();
					auto* em = RE::ActorEquipManager::GetSingleton();
					if (book && pl && em && !RE::UI::GetSingleton()->IsMenuOpen(RE::BookMenu::MENU_NAME)) {
						if (pl->GetInventoryCounts([&](RE::TESBoundObject& o) { return &o == book; }).empty()) {
							pl->AddObjectToContainer(book, nullptr, 1, nullptr);  // (the guide was dropped: a fresh copy)
						}
						em->EquipObject(pl, book);  // (reading it from the pack: Skyrim opens its book, the Codex shows over it)
					}
				});
				return;
			}
			// (Noah, Nov 28) which key opened the journal: Esc / Start on SYSTEM, the journal key / Back on QUESTS
			if (a_b && a_b->IsDown() && ui && !ui->IsMenuOpen(RE::JournalMenu::MENU_NAME)) {
				const auto id = a_b->GetIDCode();
				const auto dev = a_b->GetDevice();
				if ((dev == RE::INPUT_DEVICE::kKeyboard && id == 0x01) || (dev == RE::INPUT_DEVICE::kGamepad && id == 0x0010)) g_startViaEsc = true;
				else if ((dev == RE::INPUT_DEVICE::kKeyboard && id == 0x24) || (dev == RE::INPUT_DEVICE::kGamepad && id == 0x0020)) g_startViaEsc = false;
			}
			const bool oursKeys = ui && (StartOwn(ui) || (Hud::kTally && !Hud::kDiaryTween && TweenOurs(ui)));
			if (!a_b || !a_b->IsDown() || !ui || (!ui->IsMenuOpen(RE::MainMenu::MENU_NAME) && !(g_tmGame && ui->IsMenuOpen(RE::JournalMenu::MENU_NAME)) && !oursKeys)) {
				return;
			}
			const auto id = a_b->GetIDCode();
			if (a_b->GetDevice() == RE::INPUT_DEVICE::kGamepad) {
				if (id == 0x0001) --g_padMove;        // d-pad up
				else if (id == 0x0002) ++g_padMove;   // d-pad down
				else if (id == 0x1000) ++g_padAccept; // A
				else if (id == 0x2000) ++g_padBack;   // B
				else if (id == 0x0004) --g_padSide;   // d-pad left
				else if (id == 0x0008) ++g_padSide;   // d-pad right
				else if (id == 0x0100) --g_padTab;    // LB
				else if (id == 0x0200) ++g_padTab;    // RB
				else if (id == 0x4000) ++g_padDel;    // X
				else if ((id == 0x0010 || id == 0x0020) && oursKeys) ++g_padBack;   // Start, Back: out of our journal
			} else if (a_b->GetDevice() == RE::INPUT_DEVICE::kKeyboard) {
				if (id == 0xC8 || id == 0x11) --g_padMove;       // up, W
				else if (id == 0xD0 || id == 0x1F) ++g_padMove; // down, S
				else if (id == 0x12 && (g_tmSettings || (StartOwn(ui) && !g_tmGame))) ++g_padTab;  // E, on the Settings page (and our journal): the next tab
				else if (id == 0x10 && (g_tmSettings || (StartOwn(ui) && !g_tmGame))) --g_padTab;  // Q ... the one before
				else if ((id == 0x0F || id == 0x24) && oursKeys) ++g_padBack;  // Tab, J: out of the ring and our journal
				else if (id == 0x1C || id == 0x12 || id == 0x39) ++g_padAccept; // Enter, E, Space
				else if (id == 0x0E || id == 0x01) ++g_padBack;   // Backspace, Esc
				else if (id == 0xCB || id == 0x1E) --g_padSide;   // left, A
				else if (id == 0xCD || id == 0x20) ++g_padSide;   // right, D
				else if (id == 0xD3 || id == 0x2D) ++g_padDel;    // Delete, X
				else if (id == 0xC9) --g_padTab;                  // Page Up
				else if (id == 0xD1) ++g_padTab;                  // Page Down
			} else if (a_b->GetDevice() == RE::INPUT_DEVICE::kMouse) {
				if (id == 8) --g_wheel;        // the wheel, up
				else if (id == 9) ++g_wheel;   // ... and down
				else if (id == 1) ++g_padBack; // (Noah, Nov 28: "Right-click backs out") a right click: back
			}
		}
		void DevMenuPick(const std::string& a_text)
		{
			std::scoped_lock l(g_devPickLock);
			g_devPick = a_text;
			std::transform(g_devPick.begin(), g_devPick.end(), g_devPick.begin(), [](unsigned char ch) { return static_cast<char>(std::toupper(ch)); });
		}
		// a new character goes from black straight into the game, and is saved there
		void IntroStart()
		{
			g_outro = true, g_veil = 1.0f;
			g_saveAfterFilm = false;  // (the race menu is still to come: the first save waits for it, AfterCharacterMade)
			g_holdUntilMs = 0;  // (the long hold was for the film: without it, black lasted 15-20 s)
			g_outroStart = g_outroBusy = std::chrono::steady_clock::now();
			Tasks::Add([] {
				if (auto* cam = RE::PlayerCamera::GetSingleton()) {
					cam->ForceFirstPerson();
				}
			});
			logger::info("intro: no film (off for now): straight into the game");
		}
		void AfterCharacterMade()
		{
			g_outro = true, g_veil = 1.0f;
			g_saveAfterFilm = true;
			g_holdUntilMs = 0;
			g_outroStart = g_outroBusy = std::chrono::steady_clock::now();
			logger::info("intro: character made: a moment of black, then the game (and its first save)");
		}
		bool IntroActive() { return g_filmOn || g_filmReq; }
		// (Dec 20) the new character's intro: begun by the survival choice (Intro::SetupChoose)
		void StartReveal() { g_revealReq = true; }
		void DevAnswer(bool a_yes) { g_devAnswer = a_yes ? 1 : 0; }
		bool RevealOn() { return g_revealOn || g_revealReq; }
		bool IntroBusy()
		{
			const long long ms = std::chrono::duration_cast<std::chrono::milliseconds>(std::chrono::steady_clock::now().time_since_epoch()).count();
			return g_filmOn || g_filmReq || g_outro || ms < g_holdUntilMs || g_revealOn || g_revealReq;   // (Dec 20: the intro too - no night, no pop-ups)
		}
		void IntroVeil(float a_seconds, bool a_instant)
		{
			if (a_instant) {
				g_veilNow = true;
			}
			g_holdUntilMs = std::chrono::duration_cast<std::chrono::milliseconds>(std::chrono::steady_clock::now().time_since_epoch()).count() + static_cast<long long>(a_seconds * 1000);
		}
		void IntroSkipHeld(bool a_held) { g_filmSkipHeld = a_held; }

		// DevTools: press an entry of Skyrim's main list (0 Continue, 1 New, ...), or drive the party panel
		void DevMain(int a_index)
		{
			auto* ui = RE::UI::GetSingleton();
			auto  menu = ui ? ui->GetMenu(RE::MainMenu::MENU_NAME) : nullptr;
			if (menu && menu->uiMovie) {
				PressMainList(menu->uiMovie.get(), a_index, true);
				logger::info("dev: main list {} pressed", a_index);
			}
		}
		void DevParty(const std::string& a_what)
		{
			if (a_what == "host") {
				Net::HostLobby();
			} else if (a_what == "invite") {
				Net::InviteFriends();
			} else if (a_what == "leave") {
				Net::LeaveLobby();
			}
			logger::info("dev: party {}", a_what);
		}

		void WordReveal(int a_shout)
		{
			if (a_shout < 0 || a_shout >= static_cast<int>(gen::kShouts.size())) return;
			const auto& sh = gen::kShouts[a_shout];
			std::scoped_lock l(g_lock);
			g_state.revealW[0] = sh.w1, g_state.revealW[1] = sh.w2, g_state.revealW[2] = sh.w3;
			g_state.revealT[0] = sh.t1, g_state.revealT[1] = sh.t2, g_state.revealT[2] = sh.t3;
			g_state.revealName = sh.label;
			g_state.revealColor = sh.color;
			g_state.revealTime = 8.0f;
		}
		void ClearMessages()
		{
			std::scoped_lock l(g_lock);
			g_bannerQ.clear(), g_loreQ.clear();
			g_state.banner.clear(), g_state.loreTitle.clear(), g_state.loreText.clear();
			g_state.slainTime = 0;
			g_state.bannerTime = g_state.bannerTotal = g_state.loreTime = g_state.loreTotal = 0;
		}
		// (Noah: "hide the one time pop ups from the Curse of Alduin") the cards can be switched off - kept off across restarts
		// by a flag file beside the log (dev: popups 0 / popups 1)
		std::filesystem::path LoreFlag()
		{
			auto dir = SKSE::log::log_directory();
			return dir ? *dir / "CurseOfAlduin-nopopups.flag" : std::filesystem::path("CurseOfAlduin-nopopups.flag");
		}
		std::atomic<int> g_loreOff{ -1 };
		bool LoreOff()
		{
			if (g_loreOff.load() < 0) {
				std::error_code ec;
				g_loreOff = std::filesystem::exists(LoreFlag(), ec) ? 1 : 0;
			}
			return g_loreOff.load() == 1;
		}
		void SetPopups(bool a_on)
		{
			std::error_code ec;
			if (a_on) std::filesystem::remove(LoreFlag(), ec);
			else std::ofstream(LoreFlag()) << "the Curse of Alduin's one-time cards are off\n";
			g_loreOff = a_on ? 0 : 1;
			if (!a_on) {
				std::scoped_lock l(g_lock);
				g_loreQ.clear();
				g_state.loreTitle.clear(), g_state.loreText.clear();
				g_state.loreTime = g_state.loreTotal = 0;
			}
			logger::info("hud: one-time cards {}", a_on ? "on" : "off");
		}
		void Slain(std::string a_title, std::string a_line, float a_seconds)
		{
			std::scoped_lock l(g_lock);
			g_state.slainTitle = std::move(a_title);
			g_state.slainLine = std::move(a_line);
			g_state.slainTime = g_state.slainTotal = std::clamp(a_seconds, 3.0f, 12.0f);
		}
		// (Dec 19) the altar's Whispers, chosen by hand: shown even with the lore cards off (the text-only hints - his Dec 16 pick - had
		// gone to the log only since the lore cards were switched off)
		void Whisper(std::string a_title, std::string a_text, float a_seconds)
		{
			std::scoped_lock l(g_lock);
			a_seconds = std::clamp(a_seconds, 5.0f, 16.0f);
			g_loreQ.clear();
			g_state.loreTitle = std::move(a_title);
			g_state.loreText = std::move(a_text);
			g_state.loreTime = g_state.loreTotal = a_seconds;
		}
		void DevInvX(float a_x) { g_invDX = a_x; logger::info("dev: invx {:.1f}", a_x); }
		void Moment(std::string a_line, std::string a_text, float a_seconds) { Whisper(std::move(a_line), a_text.empty() ? std::string(" ") : std::move(a_text), std::max(4.0f, a_seconds)); }
		void Lore(std::string a_title, std::string a_text, float a_seconds)
		{
			// (Noah, 2026-11-23: "switch off the lore cards too") never shown: the card's words go to the log
			logger::info("lore card (not shown): {} - {}", a_title, a_text);
			(void)a_seconds;
			return;
			if (LoreOff()) return;
			std::scoped_lock l(g_lock);
			a_seconds = std::clamp(a_seconds, 4.0f, 14.0f);  // (long enough to read, never in the way for long)
			if (g_state.loreTime > 1.0f) {
				if (g_loreQ.size() < 3) g_loreQ.emplace_back(std::move(a_title), std::move(a_text), a_seconds);
				return;
			}
			g_state.loreTitle = std::move(a_title);
			g_state.loreText = std::move(a_text);
			g_state.loreTime = g_state.loreTotal = a_seconds;
		}

		bool DataReady() { return g_dataReady.load(); }
		void Install(bool a_dataLoaded)
		{
			if (a_dataLoaded) g_dataReady = true, Watchdog::KeepZone(true);
			static bool hooked = false;
			if (hooked) return;
			auto* window = RE::BSGraphics::Renderer::GetCurrentRenderWindow();
			auto* swap = window ? reinterpret_cast<IDXGISwapChain*>(window->swapChain) : nullptr;
			if (!swap) {
				logger::error("hud: no swap chain yet");
				return;
			}
			auto** vtable = *reinterpret_cast<void***>(swap);
			DWORD  old = 0;
			::VirtualProtect(&vtable[8], sizeof(void*), PAGE_EXECUTE_READWRITE, &old);
			g_present = reinterpret_cast<PresentFn>(vtable[8]);
			vtable[8] = reinterpret_cast<void*>(&PresentHook);
			::VirtualProtect(&vtable[8], sizeof(void*), old, &old);
			hooked = true;
			logger::info("hud: Present hooked{}", a_dataLoaded ? "" : " (early: the launch's loading screen)");
		}
	}
}
