// (Noah, Dec 19) The Curse of Alduin's main story egg (notes/main_story_egg.md, his picks) - included in Curse.cpp's own namespace.
//   1 Simon-says at every freed Echo Altar: strike the heart stone, its six pillar stones flash an order (3, then 5, then 7), each its own
//     note; strike them back in it (any blow, cast, arrow or throw). A wrong stone restarts the round. Won: the heart lights and the
//     city's symbol burns over the altar (Riverwood has none - his pick "Riverwood starts it": its win gives the first whisper).
//   2 Helgen's bell (all ten altars freed): a floating cursed bell over burned Helgen, struck at night - 2 minutes of dense dead, then a
//     red-beam elite. Win: the bell tolls across Skyrim and the five glyphs wake.
//   3 Five night glyphs (city symbols in the curse's green, night only): Helgen's tower, Dragonsreach's dragon trap, Sky Haven Temple,
//     the Western Watchtower, the Throat of the World. Each struck adds a whisper; four of them name a dial's city.
//   4 Four symbol dials (Bleak Falls Barrow, Dragonsreach, Sky Haven Temple, High Hrothgar): struck, a dial turns one symbol. The four
//     answers are drawn per save (COA_MainSeed). All four right (and the glyphs struck): each fires a freed-altar blue beam at the
//     Throat of the World.
//   5 Soul fill on the Throat of the World (night): the altar's seven stones in a ring on the summit; 30 of the dead slain in it each
//     send a green wisp to the next stone. Full: the Echo of Alduin is called (src/Echo.cpp) - its fall lifts the curse.
//   Alongside: three cursed skulls whisper within 10 m (Kynesgrove, Ustengrav, Ivarstead); all three woken play the secret song.
// Saved: COA_MainEgg (bits below), COA_MainDials (4 bits a dial: the symbol under its notch), COA_MainSeed.

constexpr int kMSimon = 0;            // bits 0-9: a city's Simon-says won (kTowns order)
constexpr int kMBell = 10;            // the bell's lockdown won
constexpr int kMGlyph = 11;           // bits 11-15: the five glyphs struck
constexpr int kMDials = 16;           // the four dials set (latched)
constexpr int kMSouls = 17;           // the soul fill done: the Echo is called
constexpr int kMSkull = 18;           // bits 18-20: the three skulls woken
constexpr int kMSong = 21;            // the song played
constexpr int kMHall = 22;            // the Hall of the Awakened told (first shout)

RE::TESGlobal* MGlob(std::uint32_t a_id) { return RE::TESDataHandler::GetSingleton()->LookupForm<RE::TESGlobal>(a_id, gen::kPlugin); }
int  MRead(std::uint32_t a_id) { auto* g = MGlob(a_id); return g ? static_cast<int>(std::lround(g->value)) : 0; }
void MWrite(std::uint32_t a_id, int a_v) { if (auto* g = MGlob(a_id)) g->value = static_cast<float>(a_v); }
bool MBit(int a_b) { return (MRead(gen::kMainEgg) >> a_b) & 1; }
void MSet(int a_b) { MWrite(gen::kMainEgg, MRead(gen::kMainEgg) | (1 << a_b)); }

// an altar stone's glow (only its glow-mapped runes) in a colour and strength - the soul fill's stones (as Shops' AltarTint)
void AltarTintRef(RE::TESObjectREFR* a_ref, const RE::NiColor& a_c, float a_mult)
{
	static std::unordered_map<RE::BSLightingShaderProperty*, float> base;
	auto* root = a_ref ? a_ref->Get3D() : nullptr;
	if (!root) return;
	RE::BSVisit::TraverseScenegraphGeometries(root, [&](RE::BSGeometry* g) {
		auto* lp = netimmerse_cast<RE::BSLightingShaderProperty*>(g->GetGeometryRuntimeData().shaderProperty.get());
		if (!lp || !lp->flags.any(RE::BSShaderProperty::EShaderPropertyFlag::kGlowMap) || !lp->emissiveColor) return RE::BSVisit::BSVisitControl::kContinue;
		if (base.size() > 2000) base.clear();
		auto [it, fresh] = base.try_emplace(lp, lp->emissiveMult);
		*lp->emissiveColor = a_c;
		lp->emissiveMult = it->second * a_mult;
		return RE::BSVisit::BSVisitControl::kContinue;
	});
}

constexpr RE::FormID kWTamriel = 0x3C, kWWhiterun = 0x1A26F, kWDragonsreach = 0x46033;
struct MSite { const char* name; RE::FormID world; float x, y, z; };
// (read from Skyrim.esm, Dec 19) the places: dials, glyphs, the bell, the skulls, the summit
constexpr MSite kDialSite[4] = { { "Bleak Falls Barrow", kWTamriel, -1773, -43123, 6038 }, { "Dragonsreach", kWWhiterun, 27243, 631, -1557 },
	{ "Sky Haven Temple", kWTamriel, -140100, 7000, -3749 }, { "High Hrothgar", kWTamriel, 53664, -36000, 23581 } };
constexpr MSite kGlyphSite[5] = { { "Helgen's tower", kWTamriel, 17083, -81242, 7894 }, { "Dragonsreach's dragon trap", kWDragonsreach, 30396, 3887, -208 },
	{ "Sky Haven Temple", kWTamriel, -139700, 7400, -3749 }, { "the Western Watchtower", kWTamriel, 1621, -14397, -5294 },
	{ "the Throat of the World", kWTamriel, 56650, -47500, 36055 } };
constexpr MSite kBellSite{ "Helgen", kWTamriel, 15800, -80200, 8200 };
constexpr MSite kSummit{ "the Throat of the World", kWTamriel, 56044, -47760, 36055 };
constexpr MSite kSkullSite[3] = { { "Kynesgrove", kWTamriel, 145327, 14348, -8387 }, { "Ustengrav", kWTamriel, -23099, 88520, -13619 },
	{ "Ivarstead", kWTamriel, 76128, -66813, 10773 } };
// the dial face on the dial model (tools/dialface.py FACE_AT)
constexpr float kFaceX = -1.07f, kFaceZ = 66.82f;
constexpr int   kTownsN = static_cast<int>(gen::kTowns.size());

bool InWorld(RE::PlayerCharacter* a_p, RE::FormID a_w) { auto* ws = a_p->GetWorldspace(); return ws && ws->GetFormID() == a_w; }
RE::NiPoint3 SiteAt(const MSite& a_s) { return { a_s.x, a_s.y, a_s.z }; }

// ---- the per-save draw: the four dials' answers (symbols 0-8; symbol s is city s + 1's), and the Throat glyph's decoy
std::array<int, 9> MDraw()
{
	int seed = MRead(gen::kMainSeed);
	if (seed == 0) {
		seed = 1 + static_cast<int>(std::random_device{}() % 999983u);
		MWrite(gen::kMainSeed, seed);
	}
	std::array<int, 9> s{ 0, 1, 2, 3, 4, 5, 6, 7, 8 };
	std::shuffle(s.begin(), s.end(), std::mt19937(static_cast<std::uint32_t>(seed)));
	return s;
}
int  DialAnswer(int a_d) { return MDraw()[a_d]; }
int  GlyphSymbol(int a_g) { return MDraw()[a_g]; }   // (glyphs 0-3 show their dial's answer; the summit's the decoy)
int  DialPos(int a_d) { return (MRead(gen::kMainDials) >> (a_d * 4)) & 15; }
void SetDialPos(int a_d, int a_v) { MWrite(gen::kMainDials, (MRead(gen::kMainDials) & ~(15 << (a_d * 4))) | ((a_v % 9) << (a_d * 4))); }
bool AllFreed() { for (int t = 0; t < kTownsN; ++t) if (!Get(t).freed) return false; return true; }
bool GlyphsAll() { for (int g = 0; g < 5; ++g) if (!MBit(kMGlyph + g)) return false; return true; }
std::string CityOfSymbol(int a_s) { return std::string(gen::kTowns[a_s + 1]); }

// ---- what struck: our own edge (the trials keep theirs), and the stone/piece the blow or shot is aimed at
struct MEdge { bool any = false, ranged = false; } g_medge;
void MReadEdge(RE::PlayerCharacter* a_p)
{
	using A = RE::ATTACK_STATE_ENUM;
	static bool pm = false, pb = false, pc = false, pt = false;
	const auto st = a_p->AsActorState()->GetAttackState();
	const bool melee = st == A::kSwing || st == A::kHit || st == A::kBash;
	const bool bow = st == A::kBowReleasing || st == A::kBowReleased || st == A::kFire || st == A::kFiring || st == A::kFired;
	bool cast = false;
	for (auto src : { RE::MagicSystem::CastingSource::kLeftHand, RE::MagicSystem::CastingSource::kRightHand })
		if (auto* mc = a_p->GetMagicCaster(src); mc && mc->state.get() == RE::MagicCaster::State::kCasting) cast = true;
	const bool thr = Gun::Throwing();
	g_medge.ranged = (bow && !pb) || (cast && !pc) || (thr && !pt);
	g_medge.any = g_medge.ranged || (melee && !pm);
	pm = melee, pb = bow, pc = cast, pt = thr;
}
// the one of a_at the player's blow or shot is aimed at this frame (-1 none): a blow within reach, a shot along the view
int StruckOf(RE::PlayerCharacter* a_p, const std::vector<RE::NiPoint3>& a_at, float a_reach, float a_tol, float a_range)
{
	if (!g_medge.any) return -1;
	const auto eye = a_p->GetPosition() + RE::NiPoint3{ 0, 0, 120.0f };
	const float yaw = a_p->data.angle.z, pitch = a_p->data.angle.x;
	const RE::NiPoint3 look{ std::sin(yaw) * std::cos(pitch), std::cos(yaw) * std::cos(pitch), -std::sin(pitch) };
	int best = -1;
	float bestOff = 1e9f;
	for (int i = 0; i < static_cast<int>(a_at.size()); ++i) {
		RE::NiPoint3 to = a_at[i] - eye;
		const float len = to.Length();
		if (len < 1.0f || len > (g_medge.ranged ? a_range : a_reach)) continue;
		const float along = look.Dot(to * (1.0f / len));
		if (along <= 0.2f) continue;
		const float off = len * std::sqrt(std::max(0.0f, 1.0f - along * along));
		const float tol = g_medge.ranged ? a_tol : std::max(a_tol, 140.0f);
		if (off < tol && off < bestOff) bestOff = off, best = i;
	}
	return best;
}

// ---- a placed piece: one of our models, posed each frame while near
struct MPiece { RE::ObjectRefHandle h; RE::NiPoint3 at{}; bool placed = false; };
void Unplace(MPiece& a_p) { if (a_p.h) Gun::RemoveModel(a_p.h); a_p.h = {}; }
// a clear walkable spot near a seed point (the walkway rule: nothing within 2.5 m at knee and head height, open air above)
std::optional<RE::NiPoint3> ClearNear(const RE::NiPoint3& a_seed, float a_from, float a_to)
{
	for (int ring = 0; ring < 8; ++ring) {
		const float r = ring == 0 ? 0.0f : a_from + (a_to - a_from) * ring / 7.0f;
		for (int k = 0; k < (ring == 0 ? 1 : 12); ++k) {
			const float a = k * 0.5236f + ring * 0.37f;
			RE::NiPoint3 p{ a_seed.x + std::cos(a) * r, a_seed.y + std::sin(a) * r, a_seed.z + 600.0f };
			const auto gz = Director::GroundAt(p, 1200.0f);
			if (!gz) continue;
			p.z = *gz;
			if (std::abs(p.z - a_seed.z) > 900.0f) continue;
			if (ClearSpot(RE::TES::GetSingleton()->GetCell(p), p, 180.0f, 260.0f)) return p;
		}
	}
	return std::nullopt;
}

// ================================================================== 1. Simon-says
struct Simon
{
	int   town = -1, round = 0, shown = 0, got = 0;
	std::vector<int> order;
	float t = 0, flash = 0;
	int   lit = -1;           // the stone flaring now (-1 none)
	bool  playing = false;    // the altar shows the order; strikes don't count
	float winGlow = 0;
	std::array<float, 6> hit{};   // each stone's flare from your strike
} g_simon;
constexpr int kSimonLen[3] = { 3, 5, 7 };
constexpr gen::Sound kNote[6] = { gen::Sound::sx_simon_1, gen::Sound::sx_simon_2, gen::Sound::sx_simon_3, gen::Sound::sx_simon_4, gen::Sound::sx_simon_5, gen::Sound::sx_simon_6 };
void SimonNewRound()
{
	auto& S = g_simon;
	S.order.clear();
	std::mt19937 rng(std::random_device{}());
	for (int i = 0; i < kSimonLen[S.round]; ++i) {
		int s;
		do s = static_cast<int>(rng() % 6); while (!S.order.empty() && s == S.order.back());
		S.order.push_back(s);
	}
	S.shown = 0, S.got = 0, S.t = 1.0f, S.playing = true, S.lit = -1;
	{ std::string o; for (int v : S.order) o += std::to_string(v) + " "; logger::info("main: Simon-says round {} - {}", S.round + 1, o); }   // (for testing)
}
void TickSimon(RE::PlayerCharacter* a_p, int a_z, float a_dt)
{
	auto& S = g_simon;
	S.winGlow = std::max(0.0f, S.winGlow - a_dt * 0.3f);
	for (auto& h : S.hit) h = std::max(0.0f, h - a_dt * 2.5f);
	if (a_z < 0 || !Get(a_z).freed || MBit(kMSimon + a_z)) { if (S.town >= 0) S = {}; return; }
	auto* altar = Shops::Placed(a_z, 0);
	if (!altar || a_p->GetPosition().GetDistance(altar->GetPosition()) > 3000.0f) { if (S.town >= 0) S = {}; return; }
	std::array<RE::NiPoint3, 7> at{};
	for (int q = 0; q < 7; ++q) if (!Shops::AltarStone(a_z, q, at[q])) return;
	if (S.town != a_z) {   // not begun here: strike the heart stone to begin
		const int s = StruckOf(a_p, { at[6] }, 420.0f, 110.0f, 3500.0f);
		if (s == 0) {
			S = {}, S.town = a_z, S.round = 0;
			Audio::Mine(gen::Sound::sx_simon_solved, at[6], 0.35f);
			SimonNewRound();
			logger::info("main: {} - the Simon-says begins", gen::kTowns[a_z]);
		}
		return;
	}
	if (S.playing) {   // the order shown: each stone flares with its note
		S.t -= a_dt;
		if (S.lit >= 0 && S.t < 0.25f) S.lit = -1;
		if (S.t <= 0.0f) {
			if (S.shown >= static_cast<int>(S.order.size())) { S.playing = false; S.lit = -1; return; }
			S.lit = S.order[S.shown++];
			S.t = 0.85f;
			Audio::Mine(kNote[S.lit], at[S.lit], 0.9f);
		}
		return;
	}
	std::vector<RE::NiPoint3> six(at.begin(), at.begin() + 6);
	const int s = StruckOf(a_p, six, 420.0f, 90.0f, 3500.0f);
	if (s < 0) return;
	S.hit[s] = 1.0f;
	if (s != S.order[S.got]) {   // wrong: the round again
		Audio::Mine(gen::Sound::wrong_fizzle, at[s], 0.8f);
		Hud::Moment("THE STONES FALL SILENT - AGAIN", 2.0f);
		SimonNewRound();
		S.t = 1.6f;
		return;
	}
	Audio::Mine(kNote[s], at[s], 0.9f);
	if (++S.got < static_cast<int>(S.order.size())) return;
	if (++S.round < 3) { SimonNewRound(); S.t = 1.4f; return; }
	MSet(kMSimon + a_z);
	S.winGlow = 3.0f;
	Audio::Mine(gen::Sound::sx_simon_solved, at[6], 1.0f);
	Hud::Moment(a_z == 0 ? "THE FIRST ALTAR ANSWERS" : "THE SIGN OF " + Upper(std::string(gen::kTowns[a_z])) + " BURNS", 4.0f);
	logger::info("main: {} - the Simon-says is won", gen::kTowns[a_z]);
	S.town = -1;
}

// the symbol burned over each freed altar whose Simon-says is won (posed each frame, turning slowly)
std::array<MPiece, 10> g_sym;
float g_symSpin = 0;
void TickSymbols(RE::PlayerCharacter* a_p, float a_dt)
{
	g_symSpin += a_dt * 0.35f;
	for (int t = 1; t < kTownsN && t < 10; ++t) {
		auto& P = g_sym[t];
		RE::NiPoint3 heart;
		const bool want = MBit(kMSimon + t) && Shops::AltarStone(t, 6, heart) && a_p->GetPosition().GetDistance(heart) < 6000.0f;
		if (!want) { Unplace(P); continue; }
		const RE::NiPoint3 at = heart + RE::NiPoint3{ 0, 0, 170.0f };
		if (!P.h.get()) P.h = Gun::PlaceModel(fmt::format("CurseOfAlduin\\mainegg\\sym_{}.nif", t - 1), at);
		Gun::PoseModel(P.h, at, RE::NiPoint3{ std::sin(g_symSpin), std::cos(g_symSpin), 0.0f }, 1.6f);
	}
}

// ================================================================== 2. Helgen's bell
struct Bell { MPiece bell; int stage = 0; float t = 0, spawn = 0, retry = 0, bob = 0; RE::ActorHandle elite; std::vector<RE::ActorHandle> dead; } g_bell;
constexpr float kBellSecs = 120.0f;
void BellEnd(const char* a_why)
{
	auto& B = g_bell;
	if (B.stage) logger::info("main: Helgen's bell - the lockdown ends ({})", a_why);
	B.stage = 0, B.dead.clear(), B.elite = {};
	Audio::LoopStop(0x7C000001, 800);
}
void TickBell(RE::PlayerCharacter* a_p, float a_dt)
{
	auto& B = g_bell;
	B.retry = std::max(0.0f, B.retry - a_dt);
	const bool close = InWorld(a_p, kBellSite.world) && Flat(a_p->GetPosition(), SiteAt(kBellSite)) < 7000.0f;
	if (!close || MBit(kMBell) || !AllFreed()) { if (B.stage) BellEnd("left"); Unplace(B.bell); Audio::LoopStop(0x7C000002, 600); return; }
	if (!B.bell.placed) {
		if (const auto at = ClearNear(SiteAt(kBellSite), 300.0f, 1600.0f)) {
			B.bell.at = *at, B.bell.placed = true;
			logger::info("main: Helgen's bell set at ({:.0f},{:.0f},{:.0f})", at->x, at->y, at->z);
		} else {
			if (static float said = 0; (said -= a_dt) <= 0) said = 10.0f, logger::info("main: Helgen's bell - no clear ground near its site yet");
			return;
		}
	}
	// (his pick "Floating, cursed") ~2 m up, bobbing slowly; its runes glow green, curse mist at its foot
	B.bob += a_dt;
	const RE::NiPoint3 hang = B.bell.at + RE::NiPoint3{ 0, 0, 210.0f + std::sin(B.bob * 1.25f) * 10.0f };
	if (!B.bell.h.get()) {
		B.bell.h = Gun::PlaceModel("CurseOfAlduin\\mainegg\\helgen_bell.nif", hang);
		Gun::QueueFx("CurseOfAlduin\\fx\\rotseal_ring.nif", B.bell.at, 0.45f, 0.0f, 0.0f, true);   // (the curse's green mist, low at its foot)
	}
	Gun::PoseModel(B.bell.h, hang, RE::NiPoint3{ 0, 1, 0 }, 1.0f);
	if (!Audio::Looping(0x7C000002)) Audio::LoopAt(0x7C000002, gen::Sound::sx_curse_hum_loop, hang, 0.6f);
	if (Coop::Client()) return;
	const bool night = Director::Fighting();
	const float d = Flat(a_p->GetPosition(), B.bell.at);
	if (B.stage == 0) {
		if (StruckOf(a_p, { hang + RE::NiPoint3{ 0, 0, -30.0f } }, 400.0f, 110.0f, 4000.0f) != 0) return;
		Audio::Mine(gen::Sound::sx_bell_toll, hang, 1.0f);
		if (!night) { Hud::Moment("The bell answers only at night", 3.0f); return; }
		if (B.retry > 0) { Hud::Moment("The bell is still ringing", 2.0f); return; }
		B.stage = 1, B.t = kBellSecs, B.spawn = 0;
		Hud::Moment("HELGEN IS SEALED - SURVIVE", 4.0f);
		Audio::Duck(2.0f);
		logger::info("main: Helgen's bell rung - the lockdown begins");
		return;
	}
	if (!night) { BellEnd("dawn"); B.retry = 30.0f; return; }
	if (d > 3500.0f) { BellEnd("you left Helgen"); Hud::Moment("YOU LEFT HELGEN - THE BELL FALLS SILENT", 4.0f); B.retry = 30.0f; return; }
	std::erase_if(B.dead, [](const RE::ActorHandle& h) { auto a = h.get(); return !a || a->IsDead() || a->IsDisabled(); });
	if (B.stage == 1) {
		B.t -= a_dt;
		if ((B.spawn -= a_dt) <= 0 && B.dead.size() < 14) {   // dense: a new one every half second, up to 14 at once
			B.spawn = 0.5f;
			const float a = static_cast<float>(std::rand() % 628) * 0.01f, r = 900.0f + static_cast<float>(std::rand() % 900);
			const RE::NiPoint3 at{ B.bell.at.x + std::cos(a) * r, B.bell.at.y + std::sin(a) * r, B.bell.at.z };
			if (auto h = Director::RaiseTrial(at, false); h) B.dead.push_back(h);
		}
		if (B.t <= 0) {
			if (auto h = Director::RaiseTrial(B.bell.at + RE::NiPoint3{ 600.0f, 0, 0 }, true); h) {
				B.elite = h, B.stage = 2;
				Hud::Moment("THE BELL'S WARDEN COMES", 4.0f);
			}
		}
		return;
	}
	if (B.stage == 2) {
		auto e = B.elite.get();
		if (e && !e->IsDead()) return;
		MSet(kMBell);
		BellEnd("won");
		Audio::Mine(gen::Sound::sx_bell_toll, hang, 1.0f);
		Audio::AtPoint(gen::Sound::sx_bell_toll, hang, 2.5f, 0.8f);
		Hud::Moment("THE BELL TOLLS ACROSS SKYRIM", 5.0f);
		logger::info("main: Helgen's bell - won; the glyphs wake");
	}
}

// ================================================================== 3. the night glyphs
std::array<MPiece, 5> g_glyph;
float g_glyphSpin = 0;
void TickGlyphs(RE::PlayerCharacter* a_p, float a_dt)
{
	g_glyphSpin += a_dt * 0.6f;
	const bool on = MBit(kMBell) && Director::Fighting();
	std::vector<RE::NiPoint3> live;
	std::vector<int> which;
	for (int g = 0; g < 5; ++g) {
		auto& P = g_glyph[g];
		const auto& s = kGlyphSite[g];
		const bool here = on && !MBit(kMGlyph + g) && InWorld(a_p, s.world) && Flat(a_p->GetPosition(), SiteAt(s)) < 8000.0f;
		if (!here) { Unplace(P); continue; }
		if (!P.placed) {
			if (const auto at = ClearNear(SiteAt(s), 200.0f, 1400.0f)) P.at = *at + RE::NiPoint3{ 0, 0, 260.0f }, P.placed = true, logger::info("main: the glyph at {} set at ({:.0f},{:.0f},{:.0f})", s.name, P.at.x, P.at.y, P.at.z);
			else continue;
		}
		if (!P.h.get()) {
			P.h = Gun::PlaceModel(fmt::format("CurseOfAlduin\\mainegg\\glyph_{}.nif", GlyphSymbol(g)), P.at);
			Audio::LoopAt(0x7C000010 + g, gen::Sound::sx_curse_hum_loop, P.at, 0.35f);
		}
		const float bob = std::sin(g_glyphSpin * 1.7f + g) * 8.0f;
		Gun::PoseModel(P.h, P.at + RE::NiPoint3{ 0, 0, bob }, RE::NiPoint3{ std::sin(g_glyphSpin), std::cos(g_glyphSpin), 0.0f }, 1.4f);
		live.push_back(P.at), which.push_back(g);
	}
	for (int g = 0; g < 5; ++g) if (!g_glyph[g].h.get()) Audio::LoopStop(0x7C000010 + g, 400);
	if (live.empty()) return;
	const int k = StruckOf(a_p, live, 380.0f, 80.0f, 7000.0f);
	if (k < 0) return;
	const int g = which[k];
	MSet(kMGlyph + g);
	Audio::Mine(gen::Sound::sx_glyph_shatter, g_glyph[g].at, 1.0f);
	Gun::QueueFx("CurseOfAlduin\\fx\\altar_freed.nif", g_glyph[g].at, 0.35f, 0.0f, 2.0f, false);
	Unplace(g_glyph[g]);
	Audio::LoopStop(0x7C000010 + g, 300);
	int n = 0;
	for (int i = 0; i < 5; ++i) n += MBit(kMGlyph + i) ? 1 : 0;
	Hud::Moment(fmt::format("A GLYPH SHATTERS ({} OF 5)", n), 3.5f);
	logger::info("main: the glyph at {} struck ({} of 5)", kGlyphSite[g].name, n);
}

// ================================================================== 4. the symbol dials
struct Dial { RE::ObjectRefHandle body; MPiece face; RE::NiPoint3 at{}; float yaw = 0, ang = 0; bool placed = false; MPiece beam; };
std::array<Dial, 4> g_dial;
bool DialsRight() { for (int d = 0; d < 4; ++d) if (DialPos(d) != DialAnswer(d)) return false; return true; }
void TickDials(RE::PlayerCharacter* a_p, float a_dt)
{
	std::vector<RE::NiPoint3> faces;
	std::vector<int> which;
	for (int d = 0; d < 4; ++d) {
		auto& D = g_dial[d];
		const auto& s = kDialSite[d];
		const bool here = MBit(kMBell) && InWorld(a_p, s.world) && Flat(a_p->GetPosition(), SiteAt(s)) < 7000.0f;
		if (!here) {
			if (auto r = D.body.get()) r->Disable(), r->SetDelete(true);
			D.body = {};
			Unplace(D.face), Unplace(D.beam);
			continue;
		}
		if (!D.placed) {
			const auto at = ClearNear(SiteAt(s), 350.0f, 1500.0f);
			if (!at) continue;
			D.at = *at, D.placed = true;
			const RE::NiPoint3 to = SiteAt(s) - D.at;   // (it faces back toward the place it keeps)
			D.yaw = Flat(SiteAt(s), D.at) > 50.0f ? std::atan2(to.x, to.y) : 0.0f;
		}
		const RE::NiPoint3 fwd{ std::sin(D.yaw), std::cos(D.yaw), 0.0f }, right{ std::cos(D.yaw), -std::sin(D.yaw), 0.0f };
		if (!D.body.get()) {
			if (auto* base = Forms::Ours(gen::kMainDial)) {
				if (auto ref = a_p->PlaceObjectAtMe(base, false)) {
					ref->SetPosition(D.at);
					ref->SetAngle(RE::NiPoint3{ 0, 0, D.yaw });
					D.body = ref->CreateRefHandle();
				}
			}
		}
		// the face turns about its middle: symbol p under the notch at the top (segment k's middle at 20 + 40k degrees clockwise)
		const float want = -(20.0f + 40.0f * static_cast<float>(DialPos(d))) * 0.0174533f;
		D.ang += (want - D.ang) * std::min(1.0f, a_dt * 6.0f);
		const RE::NiPoint3 mid = D.at + right * kFaceX + RE::NiPoint3{ 0, 0, kFaceZ };
		if (!D.face.h.get()) D.face.h = Gun::PlaceModel("CurseOfAlduin\\mainegg\\dial_face.nif", mid);
		const RE::NiPoint3 up{ right.x * std::sin(D.ang), right.y * std::sin(D.ang), std::cos(D.ang) };
		Gun::PoseModelFacing(D.face.h, mid, fwd, mid + up, 1.0f);
		if (MBit(kMDials)) {   // set: a freed-altar blue beam toward the Throat of the World
			if (!D.beam.h.get()) D.beam.h = Gun::PlaceModel("CurseOfAlduin\\mainegg\\dial_beam.nif", mid);
			RE::NiPoint3 to = SiteAt(kSummit) - mid;
			to.Unitize();
			const RE::NiPoint3 side{ -to.y, to.x, 0.0f };
			Gun::PoseModelFacing(D.beam.h, mid + fwd * 14.0f, side, mid + to * 100.0f, 1.0f);
			continue;
		}
		faces.push_back(mid), which.push_back(d);
	}
	if (faces.empty() || MBit(kMDials)) return;
	const int k = StruckOf(a_p, faces, 380.0f, 70.0f, 3500.0f);
	if (k < 0) return;
	const int d = which[k];
	SetDialPos(d, (DialPos(d) + 1) % 9);
	Audio::Mine(gen::Sound::sx_dial_turn, faces[k], 1.0f);
	if (GlyphsAll() && DialsRight()) {
		MSet(kMDials);
		Audio::Mine(gen::Sound::sx_dial_beam, faces[k], 1.0f);
		Hud::Moment("FOUR SIGNS ANSWER - THE SUMMIT WAKES", 5.0f);
		logger::info("main: the four dials are set");
	}
}

// ================================================================== 5. the soul fill on the Throat of the World
struct Fill { std::array<MPiece, 7> stone; int souls = 0; bool told = false; float spin = 0; std::array<float, 7> glow{}; } g_fill;
constexpr int kFillSouls = 30;
RE::NiPoint3 FillStoneAt(int a_q, float a_spin)
{
	const float a = a_spin + a_q * 6.2832f / 7.0f;
	return SiteAt(kSummit) + RE::NiPoint3{ std::cos(a) * 520.0f, std::sin(a) * 520.0f, 150.0f };
}
void TickFill(RE::PlayerCharacter* a_p, float a_dt)
{
	auto& F = g_fill;
	const bool here = MBit(kMDials) && !MBit(kMSouls) && Director::Fighting() && InWorld(a_p, kSummit.world) && Flat(a_p->GetPosition(), SiteAt(kSummit)) < 5000.0f;
	if (!here) { for (auto& s : F.stone) Unplace(s); F.told = false; return; }
	if (!F.told) { F.told = true; Hud::Moment("THE SEVEN STONES HUNGER - SLAY THE DEAD AMONG THEM", 5.0f); }
	F.spin += a_dt * 0.05f;
	for (int q = 0; q < 7; ++q) {
		auto& S = F.stone[q];
		const auto at = FillStoneAt(q, F.spin);
		if (!S.h.get()) S.h = Gun::PlaceModel(q == 6 ? "CurseOfAlduin\\shrine\\heartstone.nif" : fmt::format("CurseOfAlduin\\shrine\\runestone{}.nif", q + 1), at);
		Gun::PoseModel(S.h, at + RE::NiPoint3{ 0, 0, std::sin(F.spin * 20.0f + q) * 8.0f }, RE::NiPoint3{ -std::sin(F.spin * 3 + q), std::cos(F.spin * 3 + q), 0.0f }, q == 6 ? 0.8f : 1.0f);
		// a stone lit as the souls reach it: dark green while it waits, the altar's blue once full
		const int need = (q + 1) * kFillSouls / 7;
		const float full = std::clamp(static_cast<float>(F.souls - q * kFillSouls / 7) / static_cast<float>(need - q * kFillSouls / 7), 0.0f, 1.0f);
		F.glow[q] = full;
		if (auto r = S.h.get()) {
			const RE::NiColor c{ 0.16f + (0.10f - 0.16f) * full, 0.80f + (0.36f - 0.80f) * full, 0.26f + (1.0f - 0.26f) * full };
			AltarTintRef(r.get(), c, 0.4f + 1.2f * full);
		}
	}
}
void FillDeath(RE::Actor* a_a)
{
	auto& F = g_fill;
	if (!a_a || F.stone[0].h.get() == nullptr || MBit(kMSouls)) return;
	if (Flat(a_a->GetPosition(), SiteAt(kSummit)) > 900.0f) return;
	const int q = std::min(6, F.souls * 7 / kFillSouls);
	SendSoul(a_a->GetPosition(), FillStoneAt(q, F.spin), true);
	Audio::AtPoint(gen::Sound::sx_soul_in, FillStoneAt(q, F.spin), 1.2f, 0.9f);
	if (++F.souls < kFillSouls) return;
	MSet(kMSouls);
	Hud::Moment("THE STONES ARE FULL - THE ECHO OF ALDUIN COMES", 6.0f);
	Audio::Mine(gen::Sound::sx_simon_solved, SiteAt(kSummit), 1.0f);
	logger::info("main: the soul fill is done - the Echo of Alduin is called");
}

// ================================================================== the secret song: three cursed skulls
std::array<MPiece, 3> g_skull;
void TickSkulls(RE::PlayerCharacter* a_p)
{
	for (int s = 0; s < 3; ++s) {
		auto& P = g_skull[s];
		const auto& site = kSkullSite[s];
		const bool here = !MBit(kMSkull + s) && InWorld(a_p, site.world) && Flat(a_p->GetPosition(), SiteAt(site)) < 5000.0f;
		if (!here) { Unplace(P); Audio::LoopStop(0x7C000020 + s, 400); continue; }
		if (!P.placed) {
			if (const auto at = ClearNear(SiteAt(site), 400.0f, 1500.0f)) P.at = *at, P.placed = true;
			else continue;
		}
		if (!P.h.get()) P.h = Gun::PlaceModel("CurseOfAlduin\\mainegg\\cursed_skull.nif", P.at);
		Gun::PoseModel(P.h, P.at, RE::NiPoint3{ 0.6f, 0.8f, 0.0f }, 1.0f);
		// (his pick "Whisper when near") within 10 m
		const float d = a_p->GetPosition().GetDistance(P.at);
		if (d < 700.0f && !Audio::Looping(0x7C000020 + s)) Audio::LoopAt(0x7C000020 + s, gen::Sound::sx_skull_whisper_loop, P.at, 0.7f);
		if (d > 800.0f) Audio::LoopStop(0x7C000020 + s, 600);
		if (StruckOf(a_p, { P.at + RE::NiPoint3{ 0, 0, 7.0f } }, 220.0f, 40.0f, 1500.0f) == 0) {
			MSet(kMSkull + s);
			Audio::LoopStop(0x7C000020 + s, 200);
			Audio::Mine(gen::Sound::sx_skull_wake, P.at, 1.0f);
			Unplace(P);
			int n = 0;
			for (int i = 0; i < 3; ++i) n += MBit(kMSkull + i) ? 1 : 0;
			logger::info("main: a cursed skull woken at {} ({} of 3)", site.name, n);
			if (n == 3 && !MBit(kMSong)) {
				MSet(kMSong);
				Audio::Ui(gen::Sound::mus_secret, 0.9f);
				logger::info("main: the secret song plays");
			}
		}
	}
}

// ================================================================== the 12 lore shards (Dec 19, his pictures)
// An Echo Shard hovers and turns at each of the twelve places (sheet: lore); walk into it and its book is yours - his painting at the top
// of the page, the shard's words under it. Found shards are bits in COA_MainLore. Each sits a little way off its seed, on a clear spot.
std::array<MPiece, gen::kLoreShards.size()> g_lore;
void TickLore(RE::PlayerCharacter* a_p, float a_dt)
{
	static float spin = 0;
	spin += a_dt * 0.9f;
	const int found = MRead(gen::kMainLore);
	for (std::size_t i = 0; i < g_lore.size(); ++i) {
		auto& P = g_lore[i];
		const auto& L = gen::kLoreShards[i];
		const RE::NiPoint3 seed{ L.x + 450.0f, L.y + 350.0f, L.z };   // (off the seed: never on another piece's spot)
		const bool here = !((found >> i) & 1) && InWorld(a_p, L.whiterun ? kWWhiterun : kWTamriel) && Flat(a_p->GetPosition(), seed) < 5000.0f;
		if (!here) { Unplace(P); continue; }
		if (!P.placed) {
			if (const auto at = ClearNear(seed, 250.0f, 1400.0f)) P.at = *at, P.placed = true;
			else continue;
		}
		const RE::NiPoint3 hover = P.at + RE::NiPoint3{ 0, 0, 70.0f + 8.0f * std::sin(spin * 1.3f + i) };
		if (!P.h.get()) P.h = Gun::PlaceModel("CurseOfAlduin\\trial\\echoshard.nif", hover);
		Gun::PoseModel(P.h, hover, RE::NiPoint3{ std::cos(spin + i), std::sin(spin + i), 0.0f }, 0.6f);
		const auto me = a_p->GetPosition();
		if (Flat(me, P.at) < 130.0f && std::abs(me.z - P.at.z) < 220.0f) {
			MWrite(gen::kMainLore, MRead(gen::kMainLore) | (1 << i));
			if (auto* book = RE::TESDataHandler::GetSingleton()->LookupForm<RE::TESObjectBOOK>(L.book, gen::kPlugin)) a_p->AddObjectToContainer(book, nullptr, 1, nullptr);
			Audio::Mine(gen::Sound::echoshard_drop, P.at, 1.0f);
			Unplace(P);
			int n = 0;
			for (std::size_t k = 0; k < g_lore.size(); ++k) n += (MRead(gen::kMainLore) >> k) & 1;
			Hud::Moment(fmt::format("ECHO SHARD: {}  -  {} of 12  (read it in your books)", Upper(std::string(L.title)), n), 5.0f);
			logger::info("main: lore shard {} found ({} of 12)", L.title, n);
		}
	}
}

// ================================================================== the whispers (the altar's Whispers, its first group)
std::vector<std::pair<std::string, std::string>> MainWhisperCards()
{
	std::vector<std::pair<std::string, std::string>> w;
	if (MBit(kMSimon + 0) || [] { for (int t = 1; t < kTownsN; ++t) if (MBit(kMSimon + t)) return true; return false; }())
		w.push_back({ "The Stones Remember", "Strike a freed altar's heart stone and its six stones will sing an order back to you. Sing it back with your blows. "
		                                     "Every city but Riverwood keeps a sign; when the stones are answered, the sign burns over its altar." });
	if (AllFreed()) w.push_back({ "Helgen", MBit(kMBell) ? "The bell has tolled. Five glyphs burn at night where the dragon's story was written." :
	                                                       "Every altar is awake, yet the curse still lives. In burned Helgen a bell hangs in the air. Ring it at night - and survive what answers." });
	for (int g = 0; g < 5; ++g) {
		if (!MBit(kMGlyph + g)) continue;
		if (g < 4) w.push_back({ "The Glyph at " + std::string(kGlyphSite[g].name),
			"It burned with the sign of " + CityOfSymbol(GlyphSymbol(g)) + ". The dial at " + std::string(kDialSite[g].name) + " remembers it." });
		else w.push_back({ "The Glyph on the Summit", "Four dials. Four cities. Turn them to the signs the glyphs burned with, and the mountain will open its hunger." });
	}
	if (MBit(kMDials)) w.push_back({ "The Seven Stones", MBit(kMSouls) ? "The stones are full. The Echo of Alduin waits on the summit." :
	                                                                     "On the Throat of the World, at night, the altar's seven stones wait. Feed them the dead." });
	return w;
}

// ================================================================== the Hall's door (his Dec 19 pick: open at your first shout, the
// Greybeards' call - the end of Dragon Rising, MQ104)
bool HallCalled()
{
	if (MBit(kMHall)) return true;
	static RE::TESQuest* mq104 = RE::TESForm::LookupByEditorID<RE::TESQuest>("MQ104");
	if (!mq104) mq104 = RE::TESForm::LookupByID<RE::TESQuest>(0x0002610C);
	if (mq104 && mq104->IsCompleted()) {
		MSet(kMHall);
		logger::info("main: the Greybeards have called - the Hall of the Awakened opens");
		return true;
	}
	return false;
}

void TickMain(RE::PlayerCharacter* a_p, int a_z, float a_dt)
{
	if (!MGlob(gen::kMainEgg)) return;
	MReadEdge(a_p);
	static float slow = 0;
	if ((slow -= a_dt) <= 0) slow = 2.0f, HallCalled();
	TickSimon(a_p, a_z, a_dt);
	TickSymbols(a_p, a_dt);
	TickBell(a_p, a_dt);
	TickGlyphs(a_p, a_dt);
	TickDials(a_p, a_dt);
	TickFill(a_p, a_dt);
	TickSkulls(a_p);
	TickLore(a_p, a_dt);
}
