		// ---- (Noah, Dec 20) the new character's intro, as approved from tools/intropreview.py ("perfect its done", 02:32) ----
		// After the survival choice: the setup fades to black (0.8 s), black holds 1.5 s, then the 11.8 s reveal - stone dust spirals in
		// and lands into his logo, the cracks light outward, the runes light round the ring, eyes and title on the music's beat drop, low
		// ground fog pouring up behind it all, and the black lifting off the game before the logo and letters come apart into embers.
		// Drawn the way the preview is: the fog, stone and dust into one float target, every light and ember into a second (bloomed
		// from its own mips), and the two laid over the game through the preview's tone curve. Every number is from src/IntroReveal.h
		// (tools/introbake.py, out of the preview's own arrays).
		std::atomic<bool>                     g_revealReq{ false };
		bool                                  g_revealOn = false;
		std::chrono::steady_clock::time_point g_revealT0{};
		int                                   g_revealSnd = 0;   // (which of its three sounds have started)

		ID3D11ShaderResourceView *g_rvFog = nullptr, *g_rvWarp = nullptr, *g_rvDot = nullptr, *g_rvMask = nullptr, *g_rvTitle = nullptr, *g_rvTitleGlow = nullptr;
		ID3D11ShaderResourceView *g_rvLogo = nullptr, *g_rvGlow = nullptr, *g_rvRunes = nullptr, *g_rvEyes = nullptr;
		ID3D11Texture2D*          g_rvTex[2]{};
		ID3D11RenderTargetView*   g_rvRtv[2]{};
		ID3D11ShaderResourceView* g_rvSrv[2]{};
		UINT                      g_rvW = 0, g_rvH = 0;
		ID3D11RenderTargetView*   g_rvSaved = nullptr;
		ID3D11DepthStencilView*   g_rvSavedDs = nullptr;
		ID3D11PixelShader *       g_rvFogPs = nullptr, *g_rvGainPs = nullptr, *g_rvCompPs = nullptr;
		ID3D11Buffer*             g_rvCb = nullptr;
		ID3D11SamplerState *      g_rvWrap = nullptr, *g_rvClamp = nullptr;
		ID3D11BlendState *        g_rvPremul = nullptr;
		float                     g_rvFogK[8]{};    // (the fog's constants for this frame)
		float                     g_rvGains[64]{};  // (the additive passes' gains this frame; the callback's data is the index)
		int                       g_rvGainN = 0;
		bool                      g_rvBroken = false;

		constexpr const char* kRevealFogHlsl = R"(
cbuffer F : register(b0) { float4 a; float4 b; };
Texture2D tFog : register(t0);
Texture2D tWarp : register(t1);
SamplerState sw : register(s0);
float dens(float n, float h) { return saturate(pow(saturate((0.55 * n + 1.15 - 2.4 * h) / 1.9), 1.6) + 0.22 * exp(-5.0 * h)); }
float4 main(float4 pos : SV_POSITION, float4 col : COLOR0, float2 uv : TEXCOORD0) : SV_Target
{
	// a: T, fa, top, design px per screen px; b: x offset, -, cos, sin
	const float S = 1.3333333;
	const float2 D = float2(2560.0, 1440.0);
	float T = a.x, fa = a.y, top = a.z;
	float2 p = float2((pos.x - b.x) * a.w, pos.y * a.w);
	float4 w = tWarp.SampleLevel(sw, p / D, 0) * 8.0 - 4.0;
	float c1 = b.z, s1 = b.w;
	float2 ma = p + float2(T * 22.0 * S + (w.x * c1 + w.z * s1) * 38.0 * S, T * 9.0 * S + (w.y * c1 + w.w * s1) * 26.0 * S);
	float2 mb = p + float2(-T * 35.0 * S + (w.z * c1 - w.x * s1) * 30.0 * S, T * 16.0 * S + (w.w * c1 - w.y * s1) * 22.0 * S);
	float4 A = tFog.SampleLevel(sw, ma / D, 0) * 6.0 - 3.0;
	float4 B = tFog.SampleLevel(sw, mb / D, 0) * 6.0 - 3.0;
	float h = (1440.0 - p.y) / 1440.0 / top;
	float d = dens(0.62 * A.x + 0.48 * B.y, h) * fa;
	// its light: the blurred density here against 32 px below (the screen's last row repeated past its foot)
	float dy = min(p.y + 32.0, 1439.0) - p.y;
	float4 A2 = tFog.SampleLevel(sw, (ma + float2(0, dy)) / D, 0) * 6.0 - 3.0;
	float4 B2 = tFog.SampleLevel(sw, (mb + float2(0, dy)) / D, 0) * 6.0 - 3.0;
	float h2 = (1440.0 - p.y - dy) / 1440.0 / top;
	float lit = clamp((dens(0.62 * A.z + 0.48 * B.w, h) - dens(0.62 * A2.z + 0.48 * B2.w, h2)) * fa * 2.2, -0.3, 0.6);
	float3 c = float3(0.05, 0.115, 0.075) * (1.0 + lit) * d * 1.9;
	return float4(c, 1.0);
}
)";
		constexpr const char* kRevealGainHlsl = R"(
cbuffer G : register(b0) { float4 g; };
Texture2D t0 : register(t0);
SamplerState s0 : register(s0);
float4 main(float4 pos : SV_POSITION, float4 col : COLOR0, float2 uv : TEXCOORD0) : SV_Target
{
	float4 c = col * t0.Sample(s0, uv);
	return float4(c.rgb * g.x, c.a);
}
)";
		constexpr const char* kRevealCompHlsl = R"(
Texture2D tb : register(t0);
Texture2D tl : register(t1);
SamplerState s : register(s0);
float4 main(float4 pos : SV_POSITION, float4 col : COLOR0, float2 uv : TEXCOORD0) : SV_Target
{
	float4 b = tb.SampleLevel(s, uv, 0);
	float3 l = tl.SampleLevel(s, uv, 0).rgb;
	// the preview's bloom (two wide blurs of the light, 1.4 and 0.9) from the light's own mips
	float3 bl = 1.4 * tl.SampleLevel(s, uv, 4.5).rgb + 0.9 * tl.SampleLevel(s, uv, 6.2).rgb;
	float3 c = b.rgb + l + bl * 0.8;
	c = 1.0 - exp(-c * 1.15);   // (the preview's soft shoulder: lights roll off, never clip flat)
	return float4(c * col.a, saturate(b.a) * col.a);
}
)";

		ID3D11PixelShader* RevealPs(const char* a_src, const char* a_what)
		{
			HMODULE dc = ::LoadLibraryW(L"d3dcompiler_47.dll");
			auto*   compile = dc ? reinterpret_cast<pD3DCompile>(::GetProcAddress(dc, "D3DCompile")) : nullptr;
			if (!compile) return nullptr;
			ID3DBlob *code = nullptr, *err = nullptr;
			if (FAILED(compile(a_src, std::strlen(a_src), nullptr, nullptr, nullptr, "main", "ps_4_0", 0, 0, &code, &err)) || !code) {
				logger::warn("intro reveal: {} shader: {}", a_what, err ? static_cast<const char*>(err->GetBufferPointer()) : "?");
				if (err) err->Release();
				return nullptr;
			}
			ID3D11PixelShader* ps = nullptr;
			g_device->CreatePixelShader(code->GetBufferPointer(), code->GetBufferSize(), nullptr, &ps);
			code->Release();
			return ps;
		}

		bool RevealReady()
		{
			static bool tried = false;
			if (tried) return !g_rvBroken;
			tried = true;
			if (!g_device) return !(g_rvBroken = true);
			for (auto [f, t] : { std::pair{ L"intro_fog.png", &g_rvFog }, { L"intro_warp.png", &g_rvWarp }, { L"intro_dot.png", &g_rvDot }, { L"menu2_title_mask.png", &g_rvMask },
				     { L"menu2_title.png", &g_rvTitle }, { L"menu2_title_glow.png", &g_rvTitleGlow }, { L"menu2_logo.png", &g_rvLogo }, { L"menu2_logo_glow.png", &g_rvGlow },
				     { L"menu2_logo_runes.png", &g_rvRunes }, { L"menu2_logo_eyes.png", &g_rvEyes } })
				DirectX::CreateWICTextureFromFile(g_device, g_context, (std::wstring(L"Data\\Interface\\CurseOfAlduin\\") + f).c_str(), nullptr, t);
			g_rvFogPs = RevealPs(kRevealFogHlsl, "fog");
			g_rvGainPs = RevealPs(kRevealGainHlsl, "gain");
			g_rvCompPs = RevealPs(kRevealCompHlsl, "composite");
			D3D11_BUFFER_DESC bd{};
			bd.ByteWidth = 32, bd.Usage = D3D11_USAGE_DYNAMIC, bd.BindFlags = D3D11_BIND_CONSTANT_BUFFER, bd.CPUAccessFlags = D3D11_CPU_ACCESS_WRITE;
			g_device->CreateBuffer(&bd, nullptr, &g_rvCb);
			D3D11_SAMPLER_DESC sd{};
			sd.Filter = D3D11_FILTER_MIN_MAG_MIP_LINEAR, sd.MaxLOD = D3D11_FLOAT32_MAX, sd.ComparisonFunc = D3D11_COMPARISON_ALWAYS;
			sd.AddressU = sd.AddressV = sd.AddressW = D3D11_TEXTURE_ADDRESS_WRAP;
			g_device->CreateSamplerState(&sd, &g_rvWrap);
			sd.AddressU = sd.AddressV = sd.AddressW = D3D11_TEXTURE_ADDRESS_CLAMP;
			g_device->CreateSamplerState(&sd, &g_rvClamp);
			D3D11_BLEND_DESC bl{};
			auto& rt = bl.RenderTarget[0];
			rt.BlendEnable = TRUE, rt.SrcBlend = D3D11_BLEND_ONE, rt.DestBlend = D3D11_BLEND_INV_SRC_ALPHA, rt.BlendOp = D3D11_BLEND_OP_ADD;
			rt.SrcBlendAlpha = D3D11_BLEND_ZERO, rt.DestBlendAlpha = D3D11_BLEND_ONE, rt.BlendOpAlpha = D3D11_BLEND_OP_ADD;
			rt.RenderTargetWriteMask = D3D11_COLOR_WRITE_ENABLE_ALL;
			g_device->CreateBlendState(&bl, &g_rvPremul);
			g_rvBroken = !(g_rvFog && g_rvWarp && g_rvDot && g_rvMask && g_rvTitle && g_rvTitleGlow && g_rvLogo && g_rvGlow && g_rvRunes && g_rvEyes && g_rvFogPs && g_rvGainPs && g_rvCompPs && g_rvCb && g_rvWrap && g_rvClamp && g_rvPremul);
			logger::info("intro reveal: {}", g_rvBroken ? "something is missing - the reveal is skipped (black, then the game)" : "ready");
			return !g_rvBroken;
		}

		// the two float targets, the back buffer's size (the light one with its mips, for the bloom)
		bool RevealTargets(UINT a_w, UINT a_h)
		{
			if (g_rvTex[0] && a_w == g_rvW && a_h == g_rvH) return true;
			for (int i = 0; i < 2; ++i) {
				if (g_rvSrv[i]) g_rvSrv[i]->Release(), g_rvSrv[i] = nullptr;
				if (g_rvRtv[i]) g_rvRtv[i]->Release(), g_rvRtv[i] = nullptr;
				if (g_rvTex[i]) g_rvTex[i]->Release(), g_rvTex[i] = nullptr;
			}
			for (int i = 0; i < 2; ++i) {
				D3D11_TEXTURE2D_DESC d{};
				d.Width = a_w, d.Height = a_h, d.MipLevels = i == 1 ? 0 : 1, d.ArraySize = 1, d.Format = DXGI_FORMAT_R16G16B16A16_FLOAT;
				d.SampleDesc.Count = 1, d.Usage = D3D11_USAGE_DEFAULT, d.BindFlags = D3D11_BIND_RENDER_TARGET | D3D11_BIND_SHADER_RESOURCE;
				d.MiscFlags = i == 1 ? D3D11_RESOURCE_MISC_GENERATE_MIPS : 0;
				if (FAILED(g_device->CreateTexture2D(&d, nullptr, &g_rvTex[i]))) return false;
				D3D11_RENDER_TARGET_VIEW_DESC rv{};
				rv.Format = d.Format, rv.ViewDimension = D3D11_RTV_DIMENSION_TEXTURE2D, rv.Texture2D.MipSlice = 0;
				if (FAILED(g_device->CreateRenderTargetView(g_rvTex[i], &rv, &g_rvRtv[i]))) return false;
				if (FAILED(g_device->CreateShaderResourceView(g_rvTex[i], nullptr, &g_rvSrv[i]))) return false;
			}
			g_rvW = a_w, g_rvH = a_h;
			return true;
		}

		// the callbacks, in the order the reveal's draws use them
		void RvBegin(const ImDrawList*, const ImDrawCmd*)
		{
			ID3D11ShaderResourceView* none[2]{};
			g_context->PSSetShaderResources(0, 2, none);
			g_context->OMGetRenderTargets(1, &g_rvSaved, &g_rvSavedDs);
			UINT w = 0, h = 0;
			if (g_rvSaved) {
				ID3D11Resource* r = nullptr;
				g_rvSaved->GetResource(&r);
				if (auto* t = static_cast<ID3D11Texture2D*>(r)) {
					D3D11_TEXTURE2D_DESC d{};
					t->GetDesc(&d);
					w = d.Width, h = d.Height;
				}
				if (r) r->Release();
			}
			if (!w || !RevealTargets(w, h)) return;
			const float z[4]{ 0, 0, 0, 0 };
			g_context->ClearRenderTargetView(g_rvRtv[0], z);
			g_context->ClearRenderTargetView(g_rvRtv[1], z);
			g_context->OMSetRenderTargets(1, &g_rvRtv[0], nullptr);
		}
		void RvToLight(const ImDrawList*, const ImDrawCmd*) { if (g_rvRtv[1]) g_context->OMSetRenderTargets(1, &g_rvRtv[1], nullptr); }
		void RvEnd(const ImDrawList*, const ImDrawCmd*)
		{
			g_context->OMSetRenderTargets(1, &g_rvSaved, g_rvSavedDs);
			if (g_rvSaved) g_rvSaved->Release(), g_rvSaved = nullptr;
			if (g_rvSavedDs) g_rvSavedDs->Release(), g_rvSavedDs = nullptr;
			if (g_rvSrv[1]) g_context->GenerateMips(g_rvSrv[1]);
		}
		void RvFog(const ImDrawList*, const ImDrawCmd*)
		{
			D3D11_MAPPED_SUBRESOURCE m{};
			if (SUCCEEDED(g_context->Map(g_rvCb, 0, D3D11_MAP_WRITE_DISCARD, 0, &m))) {
				std::memcpy(m.pData, g_rvFogK, sizeof(g_rvFogK));
				g_context->Unmap(g_rvCb, 0);
			}
			AddOn(nullptr, nullptr);
			g_context->PSSetShader(g_rvFogPs, nullptr, 0);
			g_context->PSSetConstantBuffers(0, 1, &g_rvCb);
			g_context->PSSetShaderResources(1, 1, &g_rvWarp);
			g_context->PSSetSamplers(0, 1, &g_rvWrap);
		}
		void RvGain(const ImDrawList*, const ImDrawCmd* a_cmd)
		{
			const auto i = static_cast<int>(reinterpret_cast<std::intptr_t>(a_cmd->UserCallbackData));
			const float g[8]{ g_rvGains[std::clamp(i, 0, 63)], 0, 0, 0, 0, 0, 0, 0 };
			D3D11_MAPPED_SUBRESOURCE m{};
			if (SUCCEEDED(g_context->Map(g_rvCb, 0, D3D11_MAP_WRITE_DISCARD, 0, &m))) {
				std::memcpy(m.pData, g, sizeof(g));
				g_context->Unmap(g_rvCb, 0);
			}
			AddOn(nullptr, nullptr);
			g_context->PSSetShader(g_rvGainPs, nullptr, 0);
			g_context->PSSetConstantBuffers(0, 1, &g_rvCb);
		}
		void RvComp(const ImDrawList*, const ImDrawCmd*)
		{
			const float f[4]{ 0, 0, 0, 0 };
			g_context->OMSetBlendState(g_rvPremul, f, 0xffffffff);
			g_context->PSSetShader(g_rvCompPs, nullptr, 0);
			g_context->PSSetShaderResources(1, 1, &g_rvSrv[1]);
			g_context->PSSetSamplers(0, 1, &g_rvClamp);
		}
		void RvUnbind(const ImDrawList*, const ImDrawCmd*)
		{
			ID3D11ShaderResourceView* none[2]{};
			g_context->PSSetShaderResources(0, 2, none);
		}

		float RvEase(float x) { x = std::clamp(x, 0.0f, 1.0f); return x * x * (3.0f - 2.0f * x); }

		// the whole reveal, t seconds after the survival choice
		void DrawReveal(ImDrawList* dl, ImVec2 size, float t)
		{
			const float W = size.x, H = size.y;
			const float s = H / intro::kH, ox = (W - intro::kW * s) * 0.5f;
			auto scr = [&](float x, float y) { return ImVec2{ ox + x * s, y * s }; };
			const float T0 = intro::k_fadeOut + intro::k_black, T = t - T0;
			// the setup's cards fading to black, then black, lifting off the game at the end
			float black = 1.0f;
			if (t < intro::k_fadeOut) {
				DrawSetup(dl, size, H / 1080.0f, static_cast<float>(ImGui::GetTime()));
				black = RvEase(t / intro::k_fadeOut);
			} else if (T > intro::k_world0) {
				black = 1.0f - RvEase((T - intro::k_world0) / (intro::k_world1 - intro::k_world0));
			}
			dl->AddRectFilled({ 0, 0 }, size, IM_COL32(0, 0, 0, static_cast<int>(255 * black)));
			if (T < 0.0f || !RevealReady()) return;

			g_rvGainN = 0;
			auto gain = [&](float g) {
				const int i = std::min(g_rvGainN, 63);
				g_rvGains[i] = g;
				g_rvGainN = i + 1;
				dl->AddCallback(RvGain, reinterpret_cast<void*>(static_cast<std::intptr_t>(i)));
			};
			auto tex = [](ID3D11ShaderResourceView* v) { return ImTextureID(reinterpret_cast<std::uintptr_t>(v)); };
			auto c8 = [](float v) { return static_cast<int>(std::clamp(v, 0.0f, 1.0f) * 255.0f + 0.5f); };

			dl->AddCallback(RvBegin, nullptr);
			// ---- the ground fog (01:51, his pick "Low ground fog"), into the base target ----
			const float fa = RvEase((T - intro::k_dust0) / 1.2f) * (1.0f - RvEase((T - intro::k_world0) / (intro::k_world1 - intro::k_world0)));
			if (fa > 0.0f) {
				const float pour = RvEase((T - intro::k_dust0) / 4.5f);
				g_rvFogK[0] = T, g_rvFogK[1] = fa, g_rvFogK[2] = 0.05f + 0.50f * pour, g_rvFogK[3] = 1.0f / s;
				g_rvFogK[4] = ox, g_rvFogK[5] = 0, g_rvFogK[6] = std::cos(T * 0.21f), g_rvFogK[7] = std::sin(T * 0.17f);
				dl->AddCallback(RvFog, nullptr);
				dl->AddImage(tex(g_rvFog), { 0, 0 }, size);
				dl->AddCallback(ImDrawCallback_ResetRenderState, nullptr);
			}

			// the slow push shared by the logo and the title (01:25), easing up from nothing
			const float zx = std::clamp(T / intro::k_out1, 0.0f, 1.0f), Z = 1.0f + 0.09f * zx * zx * (2.0f - zx);
			// ---- the logo's grid: where each vertex is (zoomed about the logo's middle) and what its stone and light do now ----
			constexpr int LN = (intro::kLGX + 1) * (intro::kLGY + 1);
			static std::vector<ImVec2> LP(LN);
			for (int j = 0; j <= intro::kLGY; ++j)
				for (int i = 0; i <= intro::kLGX; ++i) {
					const float x = intro::kLogo[0] + intro::kLogo[2] * i / intro::kLGX, y = intro::kLogo[1] + intro::kLogo[3] * j / intro::kLGY;
					LP[j * (intro::kLGX + 1) + i] = scr(intro::kLCX + (x - intro::kLCX) * Z, intro::kLCY + (y - intro::kLCY) * Z);
				}
			auto mesh = [&](ID3D11ShaderResourceView* v, const ImVec2* P, int gx, int gy, auto&& colAt) {
				const auto id = tex(v);
				for (int j = 0; j < gy; ++j)
					for (int i = 0; i < gx; ++i) {
						const int a = j * (gx + 1) + i, b = a + 1, c = a + gx + 2, e = a + gx + 1;
						const ImU32 cl[4] = { colAt(i, j), colAt(i + 1, j), colAt(i + 1, j + 1), colAt(i, j + 1) };
						if (((cl[0] | cl[1] | cl[2] | cl[3]) >> IM_COL32_A_SHIFT) == 0) continue;
						const int v0 = dl->VtxBuffer.Size;
						dl->AddImageQuad(id, P[a], P[b], P[c], P[e], { static_cast<float>(i) / gx, static_cast<float>(j) / gy }, { static_cast<float>(i + 1) / gx, static_cast<float>(j) / gy },
							{ static_cast<float>(i + 1) / gx, static_cast<float>(j + 1) / gy }, { static_cast<float>(i) / gx, static_cast<float>(j + 1) / gy }, IM_COL32_WHITE);
						for (int q = 0; q < 4 && v0 + q < dl->VtxBuffer.Size; ++q) dl->VtxBuffer[v0 + q].col = cl[q];
					}
			};
			auto L = [&](const std::uint16_t* a, int i, int j) { return a[j * (intro::kLGX + 1) + i] / 1000.0f; };
			auto Lq = [&](const std::uint16_t* a, int i, int j) { return a[j * (intro::kLGX + 1) + i] / 65535.0f; };
			// the stone: each part there once its dust has landed, gone as it comes apart; it warms a little as the cracks light
			const float lit = 0.82f + 0.18f * RvEase((T - intro::k_cracks0) / 1.0f);
			mesh(g_rvLogo, LP.data(), intro::kLGX, intro::kLGY, [&](int i, int j) {
				const float vis = RvEase((T - L(intro::kLand, i, j)) / 0.35f) * (1.0f - RvEase((T - L(intro::kLeave, i, j)) / 0.45f));
				const int l = c8(lit);
				return IM_COL32(l, l, l, c8(vis));
			});
			// the title's stone: it slams in whole on the drop, a hair over-size for a moment, and comes apart from its ends
			constexpr int TN = (intro::kTGX + 1) * (intro::kTGY + 1);
			static std::vector<ImVec2> TP(TN);
			const float tt0 = intro::k_title0;
			const float pop = 1.0f + 0.05f * std::exp(-(T - tt0) * 9.0f), sc = Z * pop;
			for (int j = 0; j <= intro::kTGY; ++j)
				for (int i = 0; i <= intro::kTGX; ++i) {
					const float x = intro::kTitle[0] + intro::kTitle[2] * i / intro::kTGX, y = intro::kTitle[1] + intro::kTitle[3] * j / intro::kTGY;
					TP[j * (intro::kTGX + 1) + i] = scr(intro::kTCX + (x - intro::kTCX) * sc, intro::kTCY + (y - intro::kTCY) * sc);
				}
			auto ta = [&](int i, int j) { return T <= tt0 ? 0.0f : RvEase((T - tt0) / 0.08f) * (1.0f - RvEase((T - intro::kTGone[j * (intro::kTGX + 1) + i] / 1000.0f) / 0.45f)); };
			if (T > tt0) {
				mesh(g_rvTitle, TP.data(), intro::kTGX, intro::kTGY, [&](int i, int j) { return IM_COL32(255, 255, 255, c8(ta(i, j))); });
				gain(0.35f);   // (the preview's letters stand at 1.35x)
				mesh(g_rvTitle, TP.data(), intro::kTGX, intro::kTGY, [&](int i, int j) { return IM_COL32(255, 255, 255, c8(ta(i, j))); });
				dl->AddCallback(ImDrawCallback_ResetRenderState, nullptr);
			}
			// ---- the dust in flight (into the base, as the preview adds it): a spiral that tightens as it lands ----
			const auto dot = tex(g_rvDot);
			const float dr = 2.5f * s;   // (the splat: 5 px of its 20 px card across a 2 px cross)
			auto splat = [&](float x, float y, std::uint32_t rgb, float a) {
				if (a <= 0.002f) return;
				const ImVec2 p = scr(x, y);
				dl->AddImage(dot, { p.x - dr, p.y - dr }, { p.x + dr, p.y + dr }, { 0, 0 }, { 1, 1 }, IM_COL32((rgb >> 16) & 255, (rgb >> 8) & 255, rgb & 255, c8(a)));
			};
			gain(1.0f);
			for (int g = 0; g < intro::kGrains; ++g) {
				const float dur = intro::kGDur[g] / 1000.0f, p = (T - (intro::kGLand[g] / 1000.0f - dur)) / dur;
				if (p <= 0.0f || p >= 1.0f) continue;
				const float q = std::pow(RvEase(p), 0.8f), r = intro::kGR0[g] / 8.0f * std::pow(1.0f - q, 1.6f), th = intro::kGTh[g] / 4000.0f - 4.0f - 2.6f * q;
				const float gx = intro::kGX[g] / 8.0f, gy = intro::kGY[g] / 8.0f;
				splat(intro::kLCX + (gx + std::cos(th) * r - intro::kLCX) * Z, intro::kLCY + (gy + std::sin(th) * r * 0.8f - intro::kLCY) * Z, intro::kGCol[g], std::min(1.0f, p * 4.0f) * (0.35f + 0.65f * q) * 0.85f);
			}
			dl->AddCallback(ImDrawCallback_ResetRenderState, nullptr);

			// ---- the light (into the light target, bloomed): cracks, runes, eyes, the title's green ----
			dl->AddCallback(RvToLight, nullptr);
			const float c0 = intro::k_cracks0, c1 = intro::k_cracks1;
			const float breathe = 0.78f + 0.22f * std::sin((T - c1) * 6.2831853f / 3.2f);
			const float e0 = intro::k_eyes0;
			float ef = T < e0 ? 0.0f : (1.0f + 1.4f * std::exp(-(T - e0) * 5.0f)) * (0.8f + 0.2f * std::sin((T - e0) * 6.2831853f / 1.6f));
			ef *= 1.0f - RvEase((T - (intro::k_out1 - 0.35f)) / 0.35f);
			gain(2.2f * 1.0f);
			mesh(g_rvGlow, LP.data(), intro::kLGX, intro::kLGY, [&](int i, int j) {
				const float lv = L(intro::kLeave, i, j);
				const float cr = RvEase((T - (c0 + (c1 - c0) * Lq(intro::kDist, i, j))) / 0.4f) * (T > c1 ? breathe : 1.0f) * (1.0f - RvEase((T - lv) / 0.3f));
				return IM_COL32(255, 255, 255, c8(cr));
			});
			// the runes (01:43): each lights round the ring as its own stone lands, flaring as it does; on the drop they flare and pulse with the eyes
			constexpr float kRuneMax = 4.0f;
			gain(3.0f * kRuneMax);
			mesh(g_rvRunes, LP.data(), intro::kLGX, intro::kLGY, [&](int i, int j) {
				const float tl = std::max(intro::k_runes0 + (intro::k_runes1 - intro::k_runes0) * Lq(intro::kAng, i, j), L(intro::kLand, i, j) + 0.35f);
				float rl = RvEase((T - tl) / 0.2f) * (1.0f + 1.6f * std::exp(-std::max(T - tl, 0.0f) * 3.0f));
				rl *= (T >= e0 ? ef : 1.0f) * (1.0f - RvEase((T - L(intro::kLeave, i, j)) / 0.3f));
				return IM_COL32(255, 255, 255, c8(rl / kRuneMax));
			});
			if (ef > 0.0f) {
				constexpr float kEyeMax = 2.4f;
				gain(1.3f * kEyeMax);
				mesh(g_rvEyes, LP.data(), intro::kLGX, intro::kLGY, [&](int, int) { return IM_COL32(255, 255, 255, c8(ef / kEyeMax)); });
			}
			if (T > tt0) {
				// the whole letters lit green with the eyes, settling to their cracks
				const float whole = 1.3f * std::exp(-(T - tt0) * 2.2f);
				gain(0.8f * 1.3f);
				mesh(g_rvMask, TP.data(), intro::kTGX, intro::kTGY, [&](int i, int j) { return IM_COL32(89, 255, 115, c8(ta(i, j) * whole / 1.3f)); });
				const float tgv = breathe + 1.3f * std::exp(-(T - tt0) * 4.0f);
				gain(2.0f * 2.3f);
				mesh(g_rvTitleGlow, TP.data(), intro::kTGX, intro::kTGY, [&](int i, int j) { return IM_COL32(255, 255, 255, c8(ta(i, j) * tgv / 2.3f)); });
				// one slow band of pale green light across the letters, just after the drop (01:25: "only once")
				const float u = (T - (tt0 + 0.45f)) / 1.9f;
				if (u > 0.0f && u < 1.0f) {
					const float bx0 = intro::kTCX - intro::kW * 0.34f, bx1 = intro::kTCX + intro::kW * 0.34f, cx = bx0 + (bx1 - bx0) * RvEase(u), su = std::sin(3.14159265f * u);
					gain(0.9f);
					mesh(g_rvMask, TP.data(), intro::kTGX, intro::kTGY, [&](int i, int j) {
						const ImVec2 p = TP[j * (intro::kTGX + 1) + i];
						const float x = (p.x - ox) / s, y = p.y / s, d = (x - cx - (y - intro::kTCY) * 0.35f) / (intro::kW * 0.035f);
						return IM_COL32(191, 255, 204, c8(ta(i, j) * std::exp(-d * d) * su));
					});
				}
			}
			// ---- the embers (light): the opening drift, the title's burst on the drop, and the stone and letters coming apart ----
			gain(1.0f);
			constexpr std::uint32_t kGreen = (89u << 16) | (255u << 8) | 115u;
			{
				const float ein = RvEase(T / 1.8f) * (1.0f - RvEase((T - intro::k_embers1) / 1.2f)) * 0.6f;
				if (ein > 0.0f)
					for (int e = 0; e < intro::kEmb; ++e) {
						const float ph = intro::kEPh[e] / 8000.0f;
						float x = std::fmod(intro::kEX[e] / 8.0f + (intro::kEVX[e] / 200.0f - 100.0f) * T + 14.0f * intro::kS * std::sin(T * 0.9f + ph), intro::kW);
						float y = std::fmod(intro::kEY[e] / 8.0f + (intro::kEVY[e] / 200.0f - 100.0f) * T, intro::kH);
						if (x < 0) x += intro::kW;
						if (y < 0) y += intro::kH;
						splat(x, y, kGreen, ein * (0.5f + 0.5f * std::sin(T * 3.0f + ph * 2.0f)) * 0.8f);
					}
			}
			if (T > tt0) {
				const float a = T - tt0;
				for (int b = 0; b < intro::kBurst; ++b) {
					const float al = std::pow(std::clamp(1.0f - a / (intro::kBLife[b] / 1000.0f), 0.0f, 1.0f), 1.5f);
					if (al <= 0.0f) continue;
					const float vx = intro::kBVX[b] / 20.0f - 1000.0f, vy = intro::kBVY[b] / 20.0f - 1000.0f;
					splat(intro::kBX[b] / 8.0f + vx * a * (1.0f - 0.35f * a), intro::kBY[b] / 8.0f + vy * a + 120.0f * intro::kS * a * a, intro::kBCol[b], al * 0.9f);
				}
				for (int e = 0; e < intro::kTEmb; ++e) {
					const float ag = T - intro::kTGoneAt[e] / 1000.0f;
					if (ag <= 0.0f || ag >= 2.2f) continue;
					const float x = intro::kTCX + (intro::kTEX[e] / 8.0f - intro::kTCX) * Z + 18.0f * intro::kS * std::sin(ag * 1.9f + intro::kTBorn[e] / 65535.0f * 20.0f) * ag;
					const float y = intro::kTCY + (intro::kTEY[e] / 8.0f - intro::kTCY) * Z - 70.0f * intro::kS * ag;
					splat(x, y, kGreen, std::exp(-ag * 1.5f) * std::min(1.0f, ag * 6.0f) * 0.9f);
				}
			}
			if (T > intro::k_out0)
				for (int g = 0; g < intro::kGrains; g += 3) {
					const float ag = T - intro::kGLeave[g] / 1000.0f;
					if (ag <= 0.0f || ag >= 2.4f) continue;
					const float th = intro::kGTh[g] / 4000.0f - 4.0f, dur = intro::kGDur[g] / 1000.0f;
					const float x = intro::kLCX + (intro::kGX[g] / 8.0f - intro::kLCX) * Z + 22.0f * intro::kS * std::sin(ag * 1.7f + th) * ag;
					const float y = intro::kLCY + (intro::kGY[g] / 8.0f - intro::kLCY) * Z - (60.0f + 40.0f * dur) * intro::kS * ag;
					const std::uint32_t gc = intro::kGCol[g];
					const auto mix = [&](int sh, int gv) { return static_cast<std::uint32_t>(std::clamp(static_cast<int>(gv * 0.7f + ((gc >> sh) & 255) * 0.3f), 0, 255)) << sh; };
					splat(x, y, mix(16, 89) | mix(8, 255) | mix(0, 115), std::exp(-ag * 1.4f) * std::min(1.0f, ag * 6.0f) * 0.9f);
				}
			dl->AddCallback(ImDrawCallback_ResetRenderState, nullptr);
			// ---- back to the screen: the two laid over the game through the preview's tone curve ----
			dl->AddCallback(RvEnd, nullptr);
			dl->AddCallback(RvComp, nullptr);
			dl->AddImage(tex(g_rvSrv[0]), { 0, 0 }, size);
			dl->AddCallback(RvUnbind, nullptr);
			dl->AddCallback(ImDrawCallback_ResetRenderState, nullptr);
		}

		// each frame: start it when asked, play its sounds on the beats, end it when the logo is gone
		void TickReveal(ImDrawList* dl, ImVec2 size)
		{
			if (g_revealReq.exchange(false)) {
				g_revealOn = true, g_revealT0 = std::chrono::steady_clock::now(), g_revealSnd = 0;
				logger::info("intro reveal: begins (fade {:.1f} s, black {:.1f} s, reveal {:.1f} s)", intro::k_fadeOut, intro::k_black, intro::k_intro);
			}
			if (!g_revealOn) return;
			const float t = std::chrono::duration<float>(std::chrono::steady_clock::now() - g_revealT0).count();
			const float T0 = intro::k_fadeOut + intro::k_black;
			// the music's beat drop (8.19 s into it) lands on the eyes and the title; the dust as it starts; the deep whoosh on the eyes
			struct Cue { float at; gen::Sound s; };
			static const Cue kCues[3] = { { T0 + intro::k_eyes0 - 8.19f, gen::Sound::intro_music }, { T0 + intro::k_dust0, gen::Sound::intro_dust }, { T0 + intro::k_eyes0 - 0.25f, gen::Sound::intro_whoosh } };
			for (int i = 0; i < 3; ++i)
				if (!(g_revealSnd & (1 << i)) && t >= kCues[i].at) {
					g_revealSnd |= 1 << i;
					Audio::Ui(kCues[i].s, 1.0f);
				}
			if (t > T0 + intro::k_intro) {
				g_revealOn = false;
				logger::info("intro reveal: done - into the game");
				return;
			}
			DrawReveal(dl, size, t);
		}
