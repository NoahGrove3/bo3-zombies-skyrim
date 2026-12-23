// (Noah, Dec 21, 22:51-23:20) the Battle-mage's last three as he approved them ("These are AMAZING ... Keep them as they are"): the Arcane serpents, the
// Void Rift's torn reality, the Spectral Javelin's ghost burst. The models are tools/voidlook.py's; how they move is the preview's own
// (tools/glpreview.py), number for number. The pieces every later effect can use: Shake, FlashLight, ThrowStones, ThrowBack, GroundUnder.
constexpr const char* kFxDir = "CurseOfAlduin\\fx\\";
std::string VoidFx(const char* a_n) { return std::string(kFxDir) + a_n + ".nif"; }

void Shake(float a_strength, const RE::NiPoint3& a_at, float a_secs)
{
	auto* p = RE::PlayerCharacter::GetSingleton();
	if (!p || !Settings::ScreenShake()) return;
	// (felt less the farther off it happens; nothing past 25 m)
	const float k = std::clamp(1.15f - p->GetPosition().GetDistance(a_at) / 1750.0f, 0.0f, 1.0f);
	if (k * a_strength > 0.03f) RE::ShakeCamera(a_strength * k, p->GetPosition(), a_secs);
}
bool GroundUnder(const RE::NiPoint3& a_at, float a_reach, RE::NiPoint3& a_out)
{
	const RE::NiPoint3 a = a_at + RE::NiPoint3{ 0, 0, 30.0f }, b = a_at - RE::NiPoint3{ 0, 0, a_reach };
	if (const float f = Spellcraft::WorldHit(a, b); f <= 1.0f) { a_out = a + (b - a) * f; return true; }
	if (float land = 0; RE::TES::GetSingleton()->GetLandHeight(a_at, land) && std::abs(land - a_at.z) < a_reach) { a_out = { a_at.x, a_at.y, land }; return true; }
	a_out = a_at;
	return false;
}

// a light of our own records set down for a moment: it flares and dies away (what's near is lit by the effect, as in the clip)
struct LiveLight { RE::ObjectRefHandle ref; float t = 0, life = 0.3f, hold = 0, base = -1.0f, peak = 1.0f; bool flicker = false; };
std::vector<LiveLight> g_lights;
void FlashLight(std::uint32_t a_ligh, const RE::NiPoint3& a_at, float a_life, float a_peak, float a_hold)
{
	if (g_lights.size() >= 5) return;
	auto* dh = RE::TESDataHandler::GetSingleton();
	auto* l = dh ? dh->LookupForm<RE::TESObjectLIGH>(a_ligh, gen::kPlugin) : nullptr;
	if (auto r = l ? PlaceAtPoint(l, a_at) : nullptr) g_lights.push_back({ r->GetHandle(), 0.0f, a_life, a_hold, -1.0f, a_peak, a_hold > 0.0f });
}
void TickLights(float a_delta)
{
	for (auto& l : g_lights) {
		l.t += a_delta;
		auto r = l.ref.get();
		if (!r) { l.t = 1.0e9f; continue; }
		if (auto* x = r->extraList.GetByType<RE::ExtraLight>(); x && x->lightData && x->lightData->light) {
			auto& d = x->lightData->light->GetLightRuntimeData();
			if (l.base < 0.0f) l.base = d.fade;
			const float out = std::clamp(1.0f - (l.t - l.hold) / std::max(0.05f, l.life), 0.0f, 1.0f);
			d.fade = l.base * l.peak * (l.t < l.hold ? std::min(1.0f, l.t * 6.0f) : out * out) * (l.flicker ? 0.82f + 0.18f * std::sin(l.t * 31.0f) * std::sin(l.t * 17.3f) : 1.0f);
		}
		if (l.t > l.hold + l.life) { r->Disable(); r->SetDelete(true); l.t = 1.0e9f; }
	}
	std::erase_if(g_lights, [](const LiveLight& l) { return l.t >= 1.0e9f; });
}

// a turn about any line
RE::NiMatrix3 AboutAxis(RE::NiPoint3 u, float a)
{
	u.Unitize();
	const float c = std::cos(a), s = std::sin(a), k = 1.0f - c;
	RE::NiMatrix3 m;
	m.entry[0][0] = c + u.x * u.x * k, m.entry[0][1] = u.x * u.y * k - u.z * s, m.entry[0][2] = u.x * u.z * k + u.y * s;
	m.entry[1][0] = u.y * u.x * k + u.z * s, m.entry[1][1] = c + u.y * u.y * k, m.entry[1][2] = u.y * u.z * k - u.x * s;
	m.entry[2][0] = u.z * u.x * k - u.y * s, m.entry[2][1] = u.z * u.y * k + u.x * s, m.entry[2][2] = c + u.z * u.z * k;
	return m;
}
RE::NiMatrix3 CloakTurn(const RE::NiPoint3& a_u, float a_a) { return AboutAxis(a_u, a_a); }
float Rnd(float a, float b) { return a + (b - a) * (static_cast<float>(std::rand() % 10001) / 10000.0f); }

// (Dec 22, his game: on a hillside the thrown stones came to rest at the blast's own height, hanging in the air, and the cracked earth lay level with half of it off the
// ground) how the land lies round a point: the turn that lays a flat thing on it. A floor that isn't land (a bridge, a room) is level.
bool OnLand(const RE::NiPoint3& a_at) { float z = 0; auto* tes = RE::TES::GetSingleton(); return tes && tes->GetLandHeight(a_at, z) && std::abs(z - a_at.z) < 45.0f; }
RE::NiMatrix3 LandLie(const RE::NiPoint3& a_at, float a_r)
{
	RE::NiMatrix3 lie{};
	if (!OnLand(a_at)) return lie;
	float q[4]{};
	for (int i = 0; i < 4; ++i) if (!RE::TES::GetSingleton()->GetLandHeight({ a_at.x + std::cos(i * 1.5708f) * a_r, a_at.y + std::sin(i * 1.5708f) * a_r, a_at.z }, q[i])) return lie;
	const float gx = (q[0] - q[2]) / (2 * a_r), gy = (q[1] - q[3]) / (2 * a_r), g = std::hypot(gx, gy);
	return g > 0.02f ? AboutAxis({ gy / g, -gx / g, 0 }, std::min(std::atan(g), 0.52f)) : lie;
}

// broken stone thrown up and out of the ground (fx/stone_burst.nif: fourteen, each on a node of its own), tumbling, bouncing once
struct StoneBit { RE::NiPoint3 p, v, ax; float w = 0; };
struct StoneThrow { WorldFx fx; RE::NiPoint3 at; float t = 0, size = 1; bool land = false; std::array<StoneBit, 14> s; };
std::vector<StoneThrow> g_stones;
void ThrowStones(const RE::NiPoint3& a_at, float a_speed, float a_size)
{
	if (g_stones.size() >= 4) return;
	StoneThrow b{ WorldFx(VoidFx("stone_burst")), a_at, 0.0f, a_size };
	if (!b.fx.ok) return;
	b.land = OnLand(a_at);
	for (auto& s : b.s) {
		const float a = Rnd(0, 6.2832f), h = Rnd(0.3f, 1.0f);
		s.p = { std::cos(a) * 14.0f, std::sin(a) * 14.0f, 4.0f }, s.v = { std::cos(a) * h * a_speed, std::sin(a) * h * a_speed, Rnd(0.6f, 1.5f) * a_speed };
		s.ax = { Rnd(-1, 1), Rnd(-1, 1), Rnd(-1, 1) + 0.01f }, s.w = Rnd(5.0f, 14.0f);
	}
	g_stones.push_back(std::move(b));
}
void TickStones(float a_delta)
{
	constexpr float kLife = 2.2f;
	for (auto& b : g_stones) {
		b.t += a_delta;
		for (auto& s : b.s) {
			s.v.z -= 980.0f * a_delta;
			s.p += s.v * a_delta;
			float floor = 4.0f;   // (the ground where it comes down, not where it was thrown from)
			if (float z = 0; b.land && s.v.z < 0.0f && RE::TES::GetSingleton()->GetLandHeight(b.at + s.p, z) && std::abs(z - b.at.z) < 500.0f) floor = z - b.at.z + 4.0f;
			if (s.p.z < floor) {
				s.p.z = floor;
				s.v = { s.v.x * 0.45f, s.v.y * 0.45f, s.v.z * -0.32f }, s.w *= 0.55f;
				if (std::abs(s.v.z) < 40.0f) s.v = {};
			}
		}
		b.fx.Each([&](RE::NiAVObject* o) {
			for (int k = 0; k < 14; ++k) if (auto* n = o->GetObjectByName(fmt::format("Deb{}", k))) {
				const auto& s = b.s[k];
				n->local.translate = s.p, n->local.rotate = AboutAxis(s.ax, s.w * std::min(b.t, 1.2f));
				n->local.scale = b.size * std::max(0.001f, std::min(1.0f, (kLife - b.t) * 3.0f));
			}
		});
		b.fx.Place(b.at, RE::NiMatrix3{}, 1.0f);
	}
	for (auto& b : g_stones) if (b.t > kLife) b.fx.Detach();
	std::erase_if(g_stones, [](const StoneThrow& b) { return b.t > kLife; });
}

// the dead thrown back from a blast. One after another a moment apart, and never one lying against another (bodies pressed together and blown
// down at once broke Havok, Dec 8-11): one too close to a body on the ground only staggers
void ThrowBack(const RE::NiPoint3& a_at, float a_radius, float a_mag)
{
	int i = 0;
	for (auto* f : Foes(a_at, a_radius)) {
		if (!f || f->IsDead() || i >= 10) continue;
		Tasks::Later(0.03f + 0.05f * static_cast<float>(i++), [h = f->GetHandle(), a_at, a_mag] {
			auto a = h.get();
			if (!a || a->IsDead() || !a->Is3DLoaded() || a->IsInRagdollState() || a->AsActorState()->GetKnockState() != RE::KNOCK_STATE_ENUM::kNormal) return;
			if (Director::IsRoundUndead(a.get()) && !NearBody(a->GetPosition(), 75.0f)) Gun::Fling(a.get(), a_at, a_mag);
			else Gun::Knock(a.get(), 0.9f);
		});
	}
}

// one model grown from a size to another and faded, as the preview's grown()
void VoidGrow(const char* a_n, const RE::NiPoint3& a_at, const RE::NiMatrix3& a_r, float a_from, float a_to, float a_life) { GrowTurned(VoidFx(a_n), a_at, a_r, a_to, a_life, 1.0f, a_from); }
// the earth split round a point for a while, then closing
void SplitGround(const char* a_n, const RE::NiPoint3& a_at, float a_size, float a_open, float a_hold, float a_fade)
{
	const auto n = g_grows.size();
	GrowEx(VoidFx(a_n), a_at + RE::NiPoint3{ 0, 0, 1.0f }, Rnd(0, 6.2832f), 0.05f * a_size, a_size, a_open, a_hold + a_fade, a_hold * 0.6f, false);
	if (g_grows.size() == n + 1) {
		auto& g = g_grows.back();
		g.shrink = a_fade;
		const float c = std::cos(g.yaw), s = std::sin(g.yaw);
		RE::NiMatrix3 y{};
		y.entry[0][0] = c, y.entry[0][1] = -s, y.entry[1][0] = s, y.entry[1][1] = c;
		g.turned = true, g.mat = LandLie(a_at, 90.0f * a_size) * y;
	}
}

// ---- Arcane Missiles: the serpents ----
void SerpentCast(const RE::NiPoint3& a_from, const RE::NiPoint3& a_dir)
{
	VoidGrow("serpent_cast", a_from, Spellcraft::Facing(a_dir), 0.5f, 1.25f, 0.17f);
	FlashLight(gen::kLightArcane, a_from, 0.2f, 1.0f, 0.0f);
	Shake(0.12f, a_from, 0.16f);
	Sfx(gen::Sound::sx_serpent_cast, nullptr, 0.9f);
	Tasks::Later(0.06f, [] { Gun::Sfx(gen::Sound::sx_serpent_fly, nullptr, 0.7f); });
}
void SerpentBite(const RE::NiPoint3& a_at, bool a_coil)
{
	const float ph = Rnd(0, 6.2832f);
	RE::NiMatrix3 y;
	y.entry[0][0] = std::cos(ph), y.entry[0][1] = -std::sin(ph), y.entry[1][0] = std::sin(ph), y.entry[1][1] = std::cos(ph);
	if (a_coil) VoidGrow("serpent_bite", a_at, y, 1.35f, 0.8f, 0.45f);
	VoidGrow("serpent_hit", a_at, y, 0.35f, 1.3f, 0.24f);
	PsysFxAt(VoidFx("serpent_sparks"), a_at, 1.0f, 0.0f, 1.8f);
	PsysFxAt(VoidFx("serpent_motes"), a_at, 1.0f, 0.0f, 1.4f);
	FlashLight(gen::kLightArcane, a_at + RE::NiPoint3{ 0, 0, 25.0f }, 0.26f, 1.3f, 0.0f);
	Shake(0.2f, a_at, 0.18f);
	Sfx(gen::Sound::sx_serpent_bite, &a_at, 0.8f, 0.04f);
}
// its body laid along the way its head has come: the head weaves side to side and up and down once it is clear of the hand and straightens as it
// strikes; each of its lengths stands on the head's own path (nodes S0..)
void SerpentPose(LiveSlash& l)
{
	const float e0 = std::clamp(l.gone / 170.0f, 0.0f, 1.0f);
	float       e = e0 * e0 * (3.0f - 2.0f * e0);
	if (auto q = l.s.seek.get(); q && !q->IsDead()) e *= std::clamp(FoeCentre(q.get()).GetDistance(l.at) / 200.0f, 0.12f, 1.0f);
	const RE::NiMatrix3 R = Spellcraft::Facing(l.s.dir);
	const RE::NiPoint3  right{ R.entry[0][0], R.entry[1][0], R.entry[2][0] }, up{ R.entry[0][2], R.entry[1][2], R.entry[2][2] };
	const RE::NiPoint3  head = l.at + right * (26.0f * e * std::sin(l.gone * 0.024f + l.s.phase)) + up * (15.0f * e * std::cos(l.gone * 0.019f + l.s.phase));
	if (l.path.empty() || head.GetDistance(l.path.front()) > 2.0f) l.path.push_front(head);
	while (l.path.size() > 90) l.path.pop_back();
	// points a length apart back along the path
	std::vector<RE::NiPoint3> q{ head };
	float       have = 0, need = l.s.segGap;
	RE::NiPoint3 a = head;
	for (auto& b : l.path) {
		float d = b.GetDistance(a);
		while (d > 1e-3f && have + d >= need && static_cast<int>(q.size()) <= l.s.segs) q.push_back(a + (b - a) * ((need - have) / d)), need += l.s.segGap;
		have += d, a = b;
	}
	const RE::NiMatrix3 T = R.Transpose();
	const float         inv = 1.0f / std::max(0.05f, l.s.scale);
	l.fx.Each([&](RE::NiAVObject* o) {
		for (int i = 0; i < l.s.segs; ++i) {
			auto* n = o->GetObjectByName(fmt::format("S{}", i));
			if (!n) continue;
			const int m = static_cast<int>(q.size()) - 1;
			if (i > m) { n->local.scale = 0.001f, n->local.translate = T * (q.back() - head) * inv; continue; }
			RE::NiPoint3 v = q[std::max(0, i - 1)] - q[std::min(m, i + 1)];
			if (v.Length() < 0.5f) v = l.s.dir;
			n->local.translate = T * (q[i] - head) * inv;
			n->local.rotate = T * Spellcraft::Facing(v);
			n->local.scale = 1.0f;
		}
	});
	l.fx.Place(head, R, l.s.scale);
}

// ---- Void Rift: the tear itself ----
struct RiftBit { float rate, ph, a0, h; RE::NiPoint3 ax; };
const std::array<RiftBit, 10>& RiftBits()
{
	static const auto b = [] { std::array<RiftBit, 10> o{}; for (auto& x : o) x = { Rnd(0.42f, 0.75f), Rnd(0, 1), Rnd(0, 6.2832f), Rnd(-1, 1), { Rnd(-1, 1), Rnd(-1, 1), Rnd(-1, 1) + 0.01f } }; return o; }();
	return b;
}
constexpr float kRiftMid = 108.0f;
void RiftOpen(const RE::NiPoint3& a_at, float a_size, float a_life)
{
	// (the crack, a breath, then it tears: the flash, the ground splitting, dust and stone thrown)
	Tasks::Later(0.06f, [a_at] { Gun::Sfx(gen::Sound::sx_rift_open, &a_at, 1.0f); });
	Tasks::Later(0.14f, [a_at, a_size, a_life] {
		VoidGrow("rift_open", a_at + RE::NiPoint3{ 0, 0, kRiftMid * a_size }, RE::NiMatrix3{}, 0.30f * a_size, 1.2f * a_size, 0.34f);
		SplitGround("rift_ground", a_at, a_size, 0.30f, a_life + 0.75f, 0.5f);
		PsysFxAt(VoidFx("rift_dust"), a_at, 0.65f * a_size, 0.0f, 2.4f);
		ThrowStones(a_at, 190.0f, 1.0f);
		FlashLight(gen::kLightVoid, a_at + RE::NiPoint3{ 0, 0, 115.0f }, 0.3f, 1.0f, a_life - 0.2f);
		Shake(0.45f, a_at, 0.4f);
	});
	Tasks::Later(std::max(0.0f, a_life - 1.0f), [a_at] { Gun::Sfx(gen::Sound::sx_rift_snap, &a_at, 1.0f); });   // (its slam falls 1.0 s in: on the blast)
}
void RiftLook(WorldFx& a_fx, const RE::NiPoint3& a_at, float t, float life, float size)
{
	const float a = std::clamp(t / 0.16f, 0.0f, 1.0f), b = std::clamp((t - 0.16f) / 0.30f, 0.0f, 1.0f), s = std::clamp((life - t) / 0.16f, 0.0f, 1.0f);
	float o = 0.05f * a + 0.95f * (1.0f - (1.0f - b) * (1.0f - b) * (1.0f - b)) * (1.0f + 0.18f * std::exp(-b * 4.0f) * std::sin(b * 14.0f));
	o *= 1.0f + 0.05f * std::sin(t * 11.0f) + 0.03f * std::sin(t * 23.7f);
	o = std::max(0.012f, o * std::pow(s, 0.7f));
	const float z = (0.35f + 0.65f * (1.0f - (1.0f - a) * (1.0f - a))) * (0.8f + 0.2f * s);
	const float hold = std::clamp(t / 0.5f, 0.0f, 1.0f) * std::clamp((life - t) / 0.3f, 0.0f, 1.0f);
	a_fx.Each([&](RE::NiAVObject* root) {
		int k = 0;
		for (auto& d : RiftBits()) {
			auto* n = root->GetObjectByName(fmt::format("Deb{}", k++));
			if (!n) continue;
			const float p = std::fmod(t * d.rate + d.ph, 1.0f), R = 190.0f * std::pow(1.0f - p, 1.25f) + 4.0f, an = d.a0 + 2.6f * std::pow(p, 1.5f);
			const RE::NiPoint3 at{ R * std::cos(an), R * std::sin(an), kRiftMid + d.h * 75.0f * (1.0f - p) - 30.0f * (1.0f - p) * (1.0f - p) };
			// (the tear is stretched open; its stones are not: the stretch taken back out)
			n->local.translate = { at.x / o, at.y / o, kRiftMid + (at.z - kRiftMid) / z };
			RE::NiMatrix3 r = AboutAxis(d.ax, t * 5.0f + static_cast<float>(k));
			for (int c = 0; c < 3; ++c) r.entry[0][c] /= o, r.entry[1][c] /= o, r.entry[2][c] /= z;
			n->local.rotate = r;
			n->local.scale = std::max(0.001f, hold * std::min(1.0f, p * 5.0f) * std::min(1.0f, (1.0f - p) * 4.0f));
		}
	});
	RE::NiMatrix3 m;
	m.entry[0][0] = m.entry[1][1] = o, m.entry[2][2] = z;
	a_fx.Place(a_at + RE::NiPoint3{ 0, 0, kRiftMid * (1.0f - z) * size }, m, size);
}
void RiftBlast(const RE::NiPoint3& a_at, float a_size, float a_reach)
{
	VoidGrow("rift_blast", a_at + RE::NiPoint3{ 0, 0, kRiftMid * a_size }, RE::NiMatrix3{}, 0.28f * a_size, 1.2f * a_size, 0.30f);
	VoidGrow("rift_snap", a_at, RE::NiMatrix3{}, 0.8f * a_size, 1.2f * a_size, 0.5f);
	PsysFxAt(VoidFx("rift_dust"), a_at, a_size, 0.0f, 2.8f);
	PsysFxAt(VoidFx("rift_snap_motes"), a_at, a_size, 0.0f, 1.8f);
	ThrowStones(a_at, 330.0f, 1.0f);
	FlashLight(gen::kLightVoid, a_at + RE::NiPoint3{ 0, 0, 100.0f }, 0.5f, 3.0f, 0.0f);
	Shake(1.0f, a_at, 0.7f);
	ThrowBack(a_at, a_reach, 14.0f);
}
void RiftFizzle(const RE::NiPoint3& a_at)
{
	VoidGrow("rift_blast", a_at + RE::NiPoint3{ 0, 0, 30.0f }, RE::NiMatrix3{}, 0.12f, 0.45f, 0.28f);
	PsysFxAt(VoidFx("rift_snap_motes"), a_at - RE::NiPoint3{ 0, 0, 40.0f }, 0.5f, 0.0f, 1.4f);
	FlashLight(gen::kLightVoid, a_at, 0.25f, 1.0f, 0.0f);
	Sfx(gen::Sound::sx_imp_void, &a_at, 0.8f, 0.05f);
	Shake(0.25f, a_at, 0.2f);
}

// ---- the Spectral Javelin where it strikes ----
void JavelinStrike(const RE::NiPoint3& a_at, float a_radius, float a_charge)
{
	const float s = std::clamp(a_radius / 300.0f, 0.6f, 1.5f);
	RE::NiPoint3 g;
	const bool ground = GroundUnder(a_at, 170.0f, g);
	VoidGrow("jav_hit", a_at, RE::NiMatrix3{}, 0.35f * s, 1.45f * s, 0.26f);
	VoidGrow("javelin_wraith", ground ? g + RE::NiPoint3{ 0, 0, 30.0f } : a_at, RE::NiMatrix3{}, 0.30f * s, 1.35f * s, 1.25f);
	PsysFxAt(VoidFx("javelin_burst"), a_at, 0.8f * s, 0.0f, 2.0f);
	if (ground) {
		RE::NiMatrix3 low;
		low.entry[2][2] = 0.75f;
		VoidGrow("javelin_veil", g, low, 0.35f * s, 2.25f * s, 1.0f);
		SplitGround("jav_ground", g, s, 0.14f, 1.2f, 0.6f);
		PsysFxAt(VoidFx("jav_dust"), g, s, 0.0f, 2.4f);
		ThrowStones(g, 260.0f * std::sqrt(s), 0.9f);
	}
	FlashLight(gen::kLightGhost, a_at + RE::NiPoint3{ 0, 0, 35.0f }, 0.6f, 2.0f, 0.0f);
	Shake(0.45f + 0.4f * a_charge, a_at, 0.5f);
	Sfx(gen::Sound::sx_jav_ghost, &a_at, 0.85f + 0.15f * a_charge, 0.1f);
	ThrowBack(a_at, a_radius * 0.85f, 7.0f + 7.0f * a_charge);
}
