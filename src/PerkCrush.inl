// (Noah, Dec 23, 18:46: a player buying a perk "should have the perk rune in their hand and then crush it in their hand and then magic coming from the hand
// and into the player, like absorbing a dragon's soul"; Dec 24, 01:05: "2. Its perfect", and the hand holds that perk's own stone) number for number
// tools/perkcrush.py: the arm, the hand and its fingers posed over whatever Skyrim's animation has them doing, the stone in the palm, its breaking, and the
// threads of light that run out of the fist into you. Included by Gun.cpp after AltarShow.inl; run by its PoseHook, once the body's pose is made.
#include "PerkCrush.h"
namespace
{
	static_assert(std::size(crush::kRgb) == gen::kPerks.size(), "a colour for every perk (tools/perkstones.py)");
	constexpr float kCrushAt = 1.95f, kCrushEnd = 5.2f;
	struct Crush
	{
		bool                  on = false, body = false;   // (body: hung on your third-person body)
		int                   perk = 0;
		float                 t = 0;
		RE::NiColor           col;
		std::vector<Piece>    p;                           // stone, chips, burst, carry, 15 threads, 12 between the fingers
		std::array<RE::NiPoint3, 20> at{}, v{}, ax{};
		std::unordered_set<int> done;
		bool At(int a_k, float a_when) { return t >= a_when && done.insert(a_k).second; }
	};
	Crush g_crush;
	float Ss(float a, float b, float x) { return Sm((x - a) / (b - a)); }
	float Bp(float x, float w) { return std::exp(-(x / w) * (x / w)); }
	void Tint(Piece& a_p, const RE::NiColor& a_c, float a_light, float a_slide = -9.0f)
	{
		auto* o = a_p.Root();
		if (!o) return;
		o->SetAppCulled(a_light <= 0.004f);
		if (a_light <= 0.004f) return;
		RE::BSVisit::TraverseScenegraphGeometries(o, [&](RE::BSGeometry* g) {
			auto* ep = netimmerse_cast<RE::BSEffectShaderProperty*>(g->GetGeometryRuntimeData().shaderProperty.get());
			if (auto* m = ep ? static_cast<RE::BSEffectShaderMaterial*>(ep->material) : nullptr) {
				const float base = a_p.base.try_emplace(m, m->baseColorScale).first->second;
				m->baseColor = { a_c.red, a_c.green, a_c.blue, 1.0f }, m->baseColorScale = base * a_light;
				if (a_slide > -8.0f) m->texCoordOffset[0].x = m->texCoordOffset[1].x = a_slide;
			}
			return RE::BSVisit::BSVisitControl::kContinue;
		});
	}
	RE::NiMatrix3 Part(const RE::NiMatrix3& a_r, float a_w)   // (that much of a turn)
	{
		const float c = std::clamp((a_r.entry[0][0] + a_r.entry[1][1] + a_r.entry[2][2] - 1) * 0.5f, -1.0f, 1.0f), an = std::acos(c);
		const RE::NiPoint3 x{ a_r.entry[2][1] - a_r.entry[1][2], a_r.entry[0][2] - a_r.entry[2][0], a_r.entry[1][0] - a_r.entry[0][1] };
		return an < 1e-3f || x.Length() < 1e-4f ? RE::NiMatrix3{} : AboutAxis(x, an * a_w);
	}
	RE::NiMatrix3 Between(RE::NiPoint3 a, RE::NiPoint3 b, float a_w)
	{
		a.Unitize(), b.Unitize();
		const RE::NiPoint3 x = a.Cross(b);
		return x.Length() < 1e-4f ? RE::NiMatrix3{} : AboutAxis(x, std::atan2(x.Length(), a.Dot(b)) * a_w);
	}
	// your own frame: right, ahead, up, and where it stands (first person: your eye, tipped with your look as the clip's camera was; third: your feet)
	struct CrushFrame { RE::NiPoint3 r, f, u, o; float k = 1; RE::NiPoint3 V(float x, float y, float z) const { return (r * x + f * y + u * z) * k; } RE::NiPoint3 At(float x, float y, float z) const { return o + V(x, y, z); } };
	CrushFrame FrameOf(RE::PlayerCharacter* a_p, RE::NiAVObject* a_root, bool a_first)
	{
		CrushFrame F;
		const float z = a_p->GetAngleZ(), x = a_first ? a_p->GetAngleX() - 0.293f : 0.0f;
		F.r = { std::cos(z), -std::sin(z), 0 }, F.f = { std::sin(z) * std::cos(x), std::cos(z) * std::cos(x), -std::sin(x) }, F.u = F.r.Cross(F.f);
		auto* cam = a_first ? a_root->GetObjectByName("Camera1st [Cam1]") : nullptr;
		if (a_first && !cam) if (auto* c = RE::PlayerCamera::GetSingleton()) cam = c->cameraRoot.get();
		F.o = a_first && cam ? cam->world.translate : a_p->GetPosition();
		F.k = a_first ? 1.0f : a_p->GetScale();
		return F;
	}
	struct CrushHand { bool ok = false; RE::NiPoint3 palm, n, wrist; std::array<RE::NiPoint3, 5> k1, k2; };
	// the right arm: its wrist to a place (two bones), its fingers one way, its palm another, its fingers closed that far - a_w of it
	CrushHand PoseCrushArm(RE::NiAVObject* a_root, bool a_first, const CrushFrame& F, float a_w, const RE::NiPoint3& a_to, RE::NiPoint3 a_fing, RE::NiPoint3 a_palm, const RE::NiPoint3& a_bend, float a_curl, float a_thumb, float a_spread)
	{
		CrushHand H;
		g_turnFirst = a_first;
		auto B = [&](const char* n) { return a_root->GetObjectByName(n); };
		auto *up = B("NPC R UpperArm [RUar]"), *lo = B("NPC R Forearm [RLar]"), *hd = B("NPC R Hand [RHnd]");
		RE::NiAVObject* f[5][3]{};
		for (int i = 0; i < 5; ++i) for (int j = 0; j < 3; ++j) { const char id[3] = { static_cast<char>('0' + i), static_cast<char>('0' + j), 0 }; f[i][j] = B(HandBone(false, id)); }
		if (!up || !lo || !hd) return H;
		for (auto& q : f) for (auto* b : q) if (!b) return H;
		auto P = [](RE::NiAVObject* o) { return o->world.translate; };
		const RE::NiPoint3 a = P(up), at = P(hd) + (a_to - P(hd)) * a_w;
		const float l1 = (P(lo) - a).Length(), l2 = (P(hd) - P(lo)).Length();
		RE::NiPoint3 d = at - a;
		const float L = std::min(d.Length(), (l1 + l2) * .995f);
		if (L < 1.0f || l1 < 1.0f || l2 < 1.0f) return H;
		d.Unitize();
		const float x = (l1 * l1 - l2 * l2 + L * L) / (2 * L), y = std::sqrt(std::max(0.0f, l1 * l1 - x * x));
		const RE::NiPoint3 el0 = P(lo) - a;
		RE::NiPoint3 b = Unit(a_bend) * a_w + Unit(el0 - d * el0.Dot(d) + a_bend * 0.01f) * (1 - a_w);
		b = Unit(b - d * b.Dot(d));
		const RE::NiPoint3 el = a + d * x + b * y;
		TurnBone(up, Between(P(lo) - a, el - a, 1.0f));
		TurnBone(lo, Between(P(hd) - P(lo), a + d * L - P(lo), 1.0f));
		auto frame = [&] {
			const RE::NiPoint3 fd = Unit((P(f[2][0]) + P(f[3][0])) * 0.5f - P(hd)), n = Unit((P(f[1][0]) - P(f[4][0])).Cross(fd));
			return std::pair{ fd, n };
		};
		a_fing.Unitize(), a_palm = Unit(a_palm - a_fing * a_palm.Dot(a_fing));
		{
			auto [fd, n] = frame();
			// (most of the roll made by the forearm, so the wrist is never wrung round)
			const RE::NiPoint3 ax = Unit(P(hd) - P(lo));
			RE::NiPoint3 k0 = n - ax * n.Dot(ax), k1 = a_palm - ax * a_palm.Dot(ax);
			if (k0.Length() > .2f && k1.Length() > .2f) { k0.Unitize(), k1.Unitize(); TurnBone(lo, AboutAxis(ax, std::atan2(ax.Dot(k0.Cross(k1)), k0.Dot(k1)) * .6f * a_w)); }
			auto [f2, n2] = frame();
			TurnBone(hd, Part(Cols(a_fing, a_palm, a_fing.Cross(a_palm)) * Cols(f2, n2, f2.Cross(n2)).Transpose(), a_w));
		}
		auto [fd, n] = frame();
		const RE::NiPoint3 w = Unit(P(f[1][0]) - P(f[4][0]));
		constexpr float kBend[3] = { 66, 74, 48 }, kT0[3] = { 22, 14, 8 }, kT1[3] = { 16, 26, 34 }, kDeg = 0.0174533f;
		for (int i = 1; i < 5; ++i) {
			for (int j = 0; j < 3; ++j) {   // (each laid straight on its parent first: closed from open, whatever the animation held)
				const RE::NiPoint3 pd = BoneZ(j ? f[i][j - 1] : hd), sd = BoneZ(f[i][j]);
				TurnBone(f[i][j], Between(sd, pd, a_w));
			}
			TurnBone(f[i][0], AboutAxis(n, kDeg * a_spread * (2.5f - i) * a_w));
			for (int j = 0; j < 3; ++j) TurnBone(f[i][j], AboutAxis(w, kDeg * a_curl * kBend[j] * (1 + .05f * (i - 2)) * a_w));
		}
		for (int j = 0; j < 3; ++j) TurnBone(f[0][j], AboutAxis(fd, -kDeg * a_thumb * kT0[j] * a_w) * AboutAxis(n, kDeg * a_thumb * kT1[j] * a_w));
		H.ok = true, H.n = n, H.wrist = P(hd);
		H.palm = P(hd) + ((P(f[2][0]) + P(f[3][0])) * 0.5f - P(hd)) * .78f + n * (1.6f * F.k);
		for (int i = 0; i < 5; ++i) H.k1[i] = P(f[i][1]), H.k2[i] = P(f[i][2]);
		return H;
	}
	void CrushOver() { for (auto& p : g_crush.p) p.Gone(); g_crush = Crush{}; }
}
bool Crushing() { return g_crush.on; }
void CrushReset() { CrushOver(); }
void PerkCrush(int a_perk)
{
	auto* p = RE::PlayerCharacter::GetSingleton();
	if (!p || a_perk < 0 || a_perk >= static_cast<int>(gen::kPerks.size())) return;
	CrushOver();
	auto& c = g_crush;
	const auto rgb = crush::kRgb[a_perk];
	c.on = true, c.perk = a_perk, c.body = !FirstPerson();
	c.col = { ((rgb >> 16) & 255) / 255.0f, ((rgb >> 8) & 255) / 255.0f, (rgb & 255) / 255.0f };
	for (float* q : { &c.col.red, &c.col.green, &c.col.blue }) *q = std::pow(*q, 1.6f);   // (the clip's deep colours: light laid on light washes out)
	if (p->AsActorState()->IsWeaponDrawn()) p->DrawWeaponMagicHands(false), c.t = -0.8f;
	c.p.emplace_back(fmt::format("perk_{}", gen::kPerks[a_perk].id).c_str(), false);
	for (const char* n : { "perk_chips", "soul_burst", "soul_carry" }) c.p.emplace_back(n, false);
	for (int i = 0; i < 15; ++i) c.p.emplace_back(fmt::format("soul_strand{}", i % 5).c_str(), false);
	for (int j = 0; j < 4; ++j) for (int z = 0; z < 3; ++z) c.p.emplace_back(fmt::format("soul_strand{}", (j + z) % 5).c_str(), false);
	logger::info("perk: {} - its rune in your hand", gen::kPerks[a_perk].id);
}
// each frame, over the body's own pose
void PoseCrush(RE::PlayerCharacter* a_p, float a_delta)
{
	auto& c = g_crush;
	if (!c.on || !a_p) return;
	c.t += std::min(a_delta, 0.1f);
	const float t = c.t, q = t - kCrushAt;
	if (t >= kCrushEnd || a_p->IsDead()) { CrushOver(); return; }
	if (t < 0) return;
	if (c.At(1, 0)) Sfx(gen::Sound::perk_crush, nullptr, 1.0f);
	const bool first = FirstPerson();
	if (c.body == first) { for (auto& p : c.p) p.own.Detach(); c.body = !first; }   // (the view changed: what is lit hangs on the body you see)
	const float up = Ss(0, .75f, t), dn = Ss(4.15f, 4.8f, t), cl = Ss(1.45f, kCrushAt - .04f, t) * (1 - Ss(kCrushAt + .35f, kCrushAt + 1.15f, t)), hit = Bp(q, .05f), k = up * (1 - dn), w = Ss(0, .5f, t) * (1 - Ss(4.25f, 4.8f, t));
	const float trem = .30f * (t < kCrushAt ? Ss(1.55f, kCrushAt, t) : 0.0f) + .5f * hit;
	const RE::NiPoint3 jolt{ Rnd(-1, 1) * trem, Rnd(-1, 1) * trem, Rnd(-1, 1) * trem };
	const float sx = std::sin(t * 1.1f) * .25f, sz = std::sin(t * 1.7f) * .22f;
	CrushHand H;
	CrushFrame F;
	for (const bool fp : { true, false }) {
		auto* root = a_p->Get3D(fp);
		if (!root) continue;
		const auto G = FrameOf(a_p, root, fp);
		const RE::NiPoint3 to = fp ? G.At(8.5f + sx, 17.0f + 1.5f * k, -27.5f + 13.5f * k + sz) + jolt * .5f : G.At(10 + sx, 21, 70 + 25 * k + sz) + jolt * .5f;
		const auto h = PoseCrushArm(root, fp, G, w, to, fp ? G.V(-.42f, .90f, .20f) : G.V(-.45f, .85f, .20f), fp ? G.V(-.10f, -.32f, 1) : G.V(-.1f, -.25f, 1), fp ? G.V(.7f, -.2f, -1) : G.V(.55f, -.35f, -1), .13f + .87f * cl, .15f + .95f * cl, 4 * (1 - cl));
		if (fp == first) H = h, F = G;
	}
	auto* on = a_p->Get3D(first) ? a_p->Get3D(first)->AsNode() : nullptr;
	if (!H.ok || !on) return;
	auto lay = [&](Piece& a_pc, const RE::NiPoint3& a_at, const RE::NiMatrix3& a_r, float a_s) { a_pc.own.Attach(on); a_pc.Place(a_at, a_r, a_s); };
	const RE::NiMatrix3 body = Cols(F.r, F.f, F.u);
	const float z = F.k;
	const RE::NiPoint3 palm = H.palm, pu = H.n;
	auto light = [&](float a_life, float a_peak, const RE::NiPoint3& a_at) {
		const auto& l = c.col;
		const auto f = l.red > .5f && l.green > .5f && l.blue > .5f ? gen::kLightGhost : l.blue >= l.red && l.blue >= l.green ? (l.red > .3f ? gen::kLightVoid : gen::kLightShock) : l.green >= l.red ? gen::kLightCurse : l.green > .3f ? gen::kLightSun : l.green < .1f ? gen::kLightBlood : gen::kLightFire;
		FlashLight(f, a_at, a_life, a_peak, 0.05f);
	};
	// the stone over the palm, turning, its symbol toward you as it hangs; drawn down into the closing hand
	if (q < 0) {
		const float h = 5.6f * (1 - Ss(1.35f, kCrushAt - .08f, t)) + 1.7f;
		lay(c.p[0], palm + pu * (h * z) + F.u * (t < 1.3f ? .35f * std::sin(t * 2.3f) * z : 0.0f), body * Yaw((t - 1.05f) * 1.5f) * AboutAxis({ 1, 0, 0 }, .12f * std::sin(t * 1.7f)), z * (Ss(.12f, .5f, t) + .001f));
		c.p[0].Light(.7f + 2.0f * Ss(.4f, kCrushAt, t));
	}
	if (c.At(2, kCrushAt)) {
		c.p[0].Gone();
		for (int i = 0; i < 20; ++i) c.at[i] = palm + RE::NiPoint3{ Rnd(-1, 1), Rnd(-1, 1), Rnd(-1, 1) } * z, c.v[i] = RE::NiPoint3{ Rnd(-28, 28), Rnd(-28, 28), Rnd(-28, 28) } * z + pu * (13 * z), c.ax[i] = Unit({ Rnd(-1, 1), Rnd(-1, 1), Rnd(-1, 1) + .01f });
		Shake(.14f, palm, .22f), light(.45f, 1.0f, palm + pu * 3.0f);
	}
	if (q >= 0) {   // (small bits: they fall as small bits do)
		if (q < 1.1f) {
			for (int i = 0; i < 20; ++i) { c.v[i].z -= 90.0f * a_delta * z, c.at[i] += c.v[i] * a_delta; c.p[1].Set(fmt::format("C{}", i), (c.at[i] - palm) * (1 / z), AboutAxis(c.ax[i], q * (7 + i % 5)), std::clamp((1.1f - q) / .3f, .001f, 1.0f)); }
			lay(c.p[1], palm, RE::NiMatrix3{}, z);
		} else if (c.At(3, 0)) c.p[1].Gone();
		const RE::NiColor soft{ c.col.red * .8f + .2f, c.col.green * .8f + .2f, c.col.blue * .8f + .2f };
		if (q < 1.8f) lay(c.p[2], palm, Between({ 0, 0, 1 }, pu, 1.0f), z), Tint(c.p[2], soft, 1.0f);
		else if (c.At(4, 0)) c.p[2].Gone();
	}
	// the light welling out between the fingers, in fine threads
	const float fg = Ss(-.45f, 0, q) * (1 - Ss(.45f, 1.6f, q));
	for (int j = 0; j < 4; ++j) for (int i = 0; i < 3; ++i) {
		auto& pc = c.p[19 + j * 3 + i];
		const float g = q > -.45f ? .30f * fg * (.75f + .25f * std::sin(t * 27 + j * 2 + i)) : 0.0f;
		if (g > .004f) {
			const RE::NiPoint3 m = j == 3 ? ((H.k1[1] + H.k2[1]) * .5f + H.k2[0]) * .5f : (H.k1[1 + j] + H.k1[2 + j] + H.k2[1 + j] + H.k2[2 + j]) * .25f, out = Unit(m - palm);
			RE::NiMatrix3 r = Spellcraft::Facing(out + (F.r * std::sin(i * 2.1f + j) + F.f * std::cos(i * 1.7f + j) + F.u * std::sin(i * 3.3f)) * .35f);
			const float wd[3] = { .13f, .040f + .014f * i + .03f * hit, .13f };
			for (int a = 0; a < 3; ++a) for (int b = 0; b < 3; ++b) r.entry[a][b] *= wd[b];
			lay(pc, palm + out * (1.5f * z), r, z);
		}
		const float s = t * (.75f + .1f * i) + .37f * i + .21f * j;
		Tint(pc, c.col, g, .5f - (s - std::floor(s)));
	}
	// and its soul, thread after thread, out of the fist and into you
	if (q > .02f) {
		const RE::NiPoint3 src = palm + pu * z, dst = first ? F.At(0, -12, -15) : F.At(0, 7.5f, 78);
		const RE::NiPoint3 d = dst - src;
		const float L = d.Length(), wide = (first ? .36f : .80f) * z;
		const RE::NiMatrix3 R = Spellcraft::Facing(d);
		const RE::NiColor col{ c.col.red * .8f, c.col.green * .8f, c.col.blue * .8f };
		std::array<bool, 15> lit{};
		for (int j = 0; j < static_cast<int>(std::size(crush::kStrands)); ++j) {
			const auto& s = crush::kStrands[j];
			const float u = (q - s.at) / s.secs;
			const int   n = s.path + 5 * ((j / 5) % 3);
			if (u <= 0 || u >= 1 || lit[n]) continue;
			lit[n] = true;
			const float e = u * u * (3 - 2 * u) * .35f + std::pow(u, 1.25f) * .65f, cs = std::cos(s.roll + .5f * q), sn = std::sin(s.roll + .5f * q);
			RE::NiMatrix3 m = R * Cols({ cs, 0, -sn }, { 0, 1, 0 }, { sn, 0, cs });
			const RE::NiPoint3 of = RE::NiPoint3{ std::cos(s.roll * 3), .5f * std::sin(s.roll * 5), .4f * std::sin(s.roll * 3) } * (wide * 3.6f);
			for (int a = 0; a < 3; ++a) m.entry[a][0] *= wide * s.wide, m.entry[a][1] *= L / 100, m.entry[a][2] *= wide * s.wide;
			m.entry[0][1] -= of.x / 100, m.entry[1][1] -= of.y / 100, m.entry[2][1] -= of.z / 100;
			lay(c.p[4 + n], src + of, m, 1.0f);
			Tint(c.p[4 + n], col, s.light * std::min({ 1.0f, u / .12f, (1 - u) / .10f }), .5f - e);
		}
		for (int n = 0; n < 15; ++n) if (!lit[n] && c.p[4 + n].Root()) c.p[4 + n].Root()->SetAppCulled(true);
		if (q < 2.9f) lay(c.p[3], src, R, z), Tint(c.p[3], { col.red + .2f, col.green + .2f, col.blue + .2f }, 1.0f);
		for (int i = 0; i < 3; ++i) if (c.At(10 + i, kCrushAt + .45f + .62f * i)) light(.5f, .30f, H.wrist + pu * (4 * z));   // (light running up the arm)
	}
	if (first) Hud::Edge(crush::kRgb[c.perk], .55f * std::max({ Bp(q - .95f, .20f) * .5f, Bp(q - 1.5f, .20f) * .7f, Bp(q - 2.15f, .20f) }));
}
