// ================================================================ the cities' puzzles (Noah, Nov 29: a BO3-style puzzle for each city, his
// picks in the workshop's Lore > Puzzles; his answers: each optional - not needed to free the city - and solving one pays "like 10k
// cursed essence"). Each is laid round its city's Echo Altar once you've found the city, wakes when you come near, and is solved
// once per game (kept in the co-save, 'PUZL'). Its pieces are our own models standing in the world (Gun::PlaceModel): the altars'
// stones, crystals, pedestals, flames and orbs of light. What each asks:
//   Riverwood  - The Soul Chests: three soul vessels round the village; each eats the souls of the dead killed near it (15 each)
//   Whiterun   - The Gildergreen's Sap: carry three lights of sap from the tree to the altar; a blow from the dead and it goes back
//   Solitude   - The Hidden Ravens: seven glowing ravens perched round the city; shoot each (arrow or spell)
//   Windhelm   - Hold Ysgramor's Flame: light the brazier, carry its flame to the altar, hold the altar 60 s while they pour in
//   Markarth   - The Dwemer Pylons: shock three pylons with lightning, then stand on each lift in order before they power down
//   Riften     - The Skeever Skulls: five skulls that glow only when you aim at them; shoot all five in one night
//   Falkreath  - The Graveyard's Names: the four graves' names light in turn; stand at each in that order
//   Morthal    - The Swamp Lights: wisps blink over lily pads in a pattern; step on the pads in the same pattern
//   Dawnstar   - The Nightmare's Candles: six candles go out in an order; snuff them in that order (stand at each, strike)
//   Winterhold - The College's Lens: three crystals; turn each (strike it) until all three face the altar
// (Not yet seen in the game: the pieces stand at set places round each altar; their places may want moving once Noah has walked them.)
#include "CurseOfAlduin.h"

namespace coa::Puzzles
{
	namespace
	{
		constexpr int   kReward = 10000;   // (Noah: "Make it like 10k cursed essence")
		// (Noah, Dec 3: "I think I want to remove the bonus quests for now") the ten optional puzzles are off: nothing wakes, nothing
		// stands round the altars, nothing in the tracker - kept whole here, to be turned back on
		constexpr bool  kPuzzlesOn = false;
		constexpr float kWake = 6000.0f;   // (how near the altar the puzzle wakes)
		std::uint32_t   g_solved = 0;      // a bit a city

		struct Piece
		{
			RE::ObjectRefHandle ref;
			RE::NiPoint3        at;
			std::string         model;
			float               scale = 1.0f;
			int                 state = 0;
			float               t = 0;
		};
		struct City
		{
			bool               laid = false;
			std::vector<Piece> p;
			int                step = 0, count = 0;
			float              t = 0, hold = 0, told = -100.0f;
			std::vector<int>   order;
			RE::ObjectRefHandle carry;   // (a light / a flame carried)
		};
		std::array<City, 10> g_city;
		std::string Upper(std::string a_s)
		{
			for (auto& ch : a_s) ch = static_cast<char>(std::toupper(static_cast<unsigned char>(ch)));
			return a_s;
		}

		RE::NiPoint3 Ground(RE::NiPoint3 a_at, float a_ref)
		{
			if (float land = 0; RE::TES::GetSingleton()->GetLandHeight(a_at, land) && std::abs(land - a_ref) < 600.0f) a_at.z = land;
			else a_at.z = a_ref;
			return a_at;
		}
		// a piece's place: round the altar, at its angle and distance (the pieces of one puzzle spread round it)
		RE::NiPoint3 Around(const RE::NiPoint3& a_c, float a_deg, float a_dist, float a_up = 0.0f)
		{
			const float r = a_deg * 0.0174533f;
			auto at = Ground({ a_c.x + std::cos(r) * a_dist, a_c.y + std::sin(r) * a_dist, a_c.z }, a_c.z);
			at.z += a_up;
			return at;
		}
		void Show(Piece& a_p)
		{
			if (!a_p.ref.get()) a_p.ref = Gun::PlaceModel(a_p.model, a_p.at);
			Gun::PoseModel(a_p.ref, a_p.at, {}, a_p.scale);
		}
		void Clear(City& a_c)
		{
			for (auto& pc : a_c.p) if (pc.ref) Gun::RemoveModel(pc.ref);
			if (a_c.carry) Gun::RemoveModel(a_c.carry);
			a_c = City{};
		}
		std::string g_trackTitle, g_trackGoal;
		int         g_trackTown = -1;
		void Say(int a_town, const std::string& a_text, float a_secs = 4.0f)
		{
			(void)a_secs;
			auto& c = g_city[a_town];
			c.told = c.t;
			g_trackTown = a_town, g_trackGoal = a_text;   // (the tracker's line: his "no pop ups" - not across the screen)
			logger::info("puzzles: {} - {}", gen::kTowns[a_town], a_text);
		}
		void Solve(int a_town, const RE::NiPoint3& a_at)
		{
			g_solved |= 1u << a_town;
			Points::Add(kReward);
			Gun::BakedAt("nova_holy", a_at, Gun::kBakedScale * 1.6f);
			Gun::BlastSound("lightmassive", a_at, 1.0f);
			Say(a_town, Upper(std::string(gen::kTowns[a_town])) + "'S PUZZLE SOLVED  -  10,000 CURSED ESSENCE", 6.0f);
			Clear(g_city[a_town]);
		}
		// the player's aim: is a point under the crosshair (within a_r of the line of sight)?
		bool Aimed(const RE::NiPoint3& a_at, float a_r)
		{
			auto* cam = RE::PlayerCamera::GetSingleton();
			if (!cam || !cam->cameraRoot) return false;
			const auto& w = cam->cameraRoot->world;
			const RE::NiPoint3 eye = w.translate, fwd{ w.rotate.entry[0][1], w.rotate.entry[1][1], w.rotate.entry[2][1] };
			const RE::NiPoint3 d = a_at - eye;
			const float along = d.x * fwd.x + d.y * fwd.y + d.z * fwd.z;
			if (along < 50.0f || along > 9000.0f) return false;
			const RE::NiPoint3 off = d - fwd * along;
			return off.Length() < a_r + along * 0.01f;
		}
		// a shot just loosed: an arrow away, or a spell cast from either hand (the moment it starts)
		bool g_shot = false;
		void ReadShot(RE::PlayerCharacter* a_p)
		{
			static bool was = false;
			bool now = false;
			if (const auto st = a_p->AsActorState()->GetAttackState(); st == RE::ATTACK_STATE_ENUM::kBowReleasing || st == RE::ATTACK_STATE_ENUM::kBowReleased || st == RE::ATTACK_STATE_ENUM::kFire || st == RE::ATTACK_STATE_ENUM::kFiring) now = true;
			for (auto src : { RE::MagicSystem::CastingSource::kLeftHand, RE::MagicSystem::CastingSource::kRightHand }) {
				if (auto* mc = a_p->GetMagicCaster(src); mc && mc->state.get() == RE::MagicCaster::State::kCasting) now = true;
			}
			g_shot = now && !was;
			was = now;
		}
		// a swing or a shot just made (a strike at a piece in reach)
		bool g_strike = false;
		void ReadStrike(RE::PlayerCharacter* a_p)
		{
			static bool was = false;
			const auto st = a_p->AsActorState()->GetAttackState();
			const bool now = st == RE::ATTACK_STATE_ENUM::kSwing || st == RE::ATTACK_STATE_ENUM::kHit || g_shot;
			g_strike = now && !was;
			was = now;
		}
		bool ShockInHand(RE::PlayerCharacter* a_p)
		{
			for (bool left : { true, false }) {
				auto* f = a_p->GetEquippedObject(left);
				auto* sp = f ? f->As<RE::SpellItem>() : nullptr;
				if (!sp) continue;
				for (auto* e : sp->effects) {
					if (e && e->baseEffect && e->baseEffect->data.resistVariable == RE::ActorValue::kResistShock) return true;
				}
			}
			return false;
		}
		float g_lastHp = -1.0f;
		bool  g_hurt = false;

		// ---- each city's own
		void Lay(int a_town, const RE::NiPoint3& a_c)
		{
			auto& c = g_city[a_town];
			c.laid = true;
			const auto add = [&](const char* a_model, float a_deg, float a_dist, float a_up, float a_scale) {
				Piece pc;
				pc.model = a_model, pc.at = Around(a_c, a_deg, a_dist, a_up), pc.scale = a_scale;
				c.p.push_back(pc);
			};
			switch (a_town) {
			case 0:   // Riverwood: three soul vessels
				for (int i = 0; i < 3; ++i) add("CurseOfAlduin\\shrine\\heartstone.nif", 40.0f + i * 120.0f, 1100.0f, 0.0f, 0.9f);
				break;
			case 1:   // Whiterun: the sap at the Gildergreen's side of the altar, the altar takes it
				add("CurseOfAlduin\\fx\\lightorb.nif", 90.0f, 1600.0f, 90.0f, 0.8f);
				break;
			case 2:   // Solitude: seven ravens, high
				for (int i = 0; i < 7; ++i) add("CurseOfAlduin\\fx\\lightorb.nif", i * 51.4f + 12.0f, 900.0f + (i % 3) * 500.0f, 420.0f + (i % 2) * 260.0f, 0.45f);
				break;
			case 3:   // Windhelm: the brazier
				add("CurseOfAlduin\\reliquary\\tonguefire.nif", 200.0f, 1400.0f, 0.0f, 1.2f);
				break;
			case 4:   // Markarth: three pylons and their lifts
				for (int i = 0; i < 3; ++i) add("CurseOfAlduin\\shrine\\pillarrock.nif", 30.0f + i * 120.0f, 1200.0f, 0.0f, 0.8f);
				for (int i = 0; i < 3; ++i) add("CurseOfAlduin\\shrine\\runecircle.nif", 30.0f + i * 120.0f, 950.0f, 2.0f, 0.22f);
				break;
			case 5:   // Riften: five skulls round the canals and the rooftops
				for (int i = 0; i < 5; ++i) add("CurseOfAlduin\\shrine\\crystal.nif", i * 72.0f + 20.0f, 1000.0f + (i % 2) * 900.0f, 150.0f + (i % 3) * 220.0f, 0.35f);
				break;
			case 6:   // Falkreath: four graves
				for (int i = 0; i < 4; ++i) add("CurseOfAlduin\\reliquary\\pedestal.nif", 250.0f + i * 22.0f, 1300.0f, 0.0f, 0.7f);
				c.order = { 2, 0, 3, 1 };
				break;
			case 7:   // Morthal: five lily pads, wisps over them
				for (int i = 0; i < 5; ++i) add("CurseOfAlduin\\shrine\\runecircle.nif", 150.0f + i * 18.0f, 1100.0f + (i % 2) * 220.0f, 2.0f, 0.18f);
				c.order = { 0, 3, 1, 4, 2 };
				break;
			case 8:   // Dawnstar: six candles round the altar
				for (int i = 0; i < 6; ++i) add("CurseOfAlduin\\reliquary\\tonguefire.nif", i * 60.0f, 420.0f, 0.0f, 0.45f);
				c.order = { 3, 0, 5, 1, 4, 2 };
				break;
			default:   // Winterhold: three crystals on the cliff
				for (int i = 0; i < 3; ++i) {
					add("CurseOfAlduin\\shrine\\crystal.nif", 120.0f + i * 40.0f, 1500.0f + i * 300.0f, 60.0f, 0.7f);
					c.p.back().state = (i + 1) % 4;   // (each turned away to start: a strike turns it a quarter)
				}
				break;
			}
			for (auto& pc : c.p) Show(pc);
			static constexpr const char* kName[10] = { "THE SOUL CHESTS", "THE GILDERGREEN'S SAP", "THE HIDDEN RAVENS", "HOLD YSGRAMOR'S FLAME", "THE DWEMER PYLONS",
				"THE SKEEVER SKULLS", "THE GRAVEYARD'S NAMES", "THE SWAMP LIGHTS", "THE NIGHTMARE'S CANDLES", "THE COLLEGE'S LENS" };
			static constexpr const char* kAsk[10] = { "Kill the dead near the three soul chests until each has eaten 15 souls",
				"Carry the Gildergreen's sap to the altar, three times - a blow from the dead and it goes back",
				"Find and shoot the seven glowing ravens perched round the city", "Light Ysgramor's brazier, carry its flame to the altar, hold it 60 s",
				"Shock the three Dwemer pylons with lightning, then stand on their lifts in order", "Five skeever skulls glow only under your aim - shoot all five",
				"Watch the four graves' names light in turn, then stand at each in that order", "Watch the wisps over the lily pads, then step on the pads in their order",
				"Watch the candles go out in the dream, then snuff them in that order", "Strike the three crystals to turn them until all face the altar" };
			g_trackTitle = std::string(kName[a_town]) + "  (" + std::string(gen::kTowns[a_town]) + ", optional)";
			Say(a_town, kAsk[a_town], 5.0f);
		}

		void Run(int a_town, City& c, const RE::NiPoint3& a_altar, RE::PlayerCharacter* a_p, float dt)
		{
			const RE::NiPoint3 me = a_p->GetPosition();
			const auto closeTo = [&](const Piece& pc, float r) { return std::hypot(me.x - pc.at.x, me.y - pc.at.y) < r && std::abs(me.z - pc.at.z) < 300.0f; };
			switch (a_town) {
			case 0: {   // the soul chests: Puzzles::OnKill counts the souls; full: lit
				int full = 0;
				for (auto& pc : c.p) {
					if (pc.state >= 15 && pc.model.find("_lit") == std::string::npos) {
						if (pc.ref) Gun::RemoveModel(pc.ref);
						pc.model = "CurseOfAlduin\\shrine\\heartstone_lit.nif";
						Show(pc);
						Gun::BlastSound("frost", pc.at, 0.8f);
						Say(a_town, fmt::format("A SOUL CHEST SNAPS SHUT  ({}/3)", [&] { int n = 0; for (auto& q : c.p) n += q.state >= 15; return n; }()));
					}
					full += pc.state >= 15;
				}
				if (full >= 3) Solve(a_town, a_altar);
				break;
			}
			case 1: {   // the sap: take it at the tree, bring it to the altar; hurt, and it goes back
				auto& sap = c.p[0];
				if (!c.carry && closeTo(sap, 160.0f)) {
					c.carry = Gun::PlaceModel("CurseOfAlduin\\fx\\lightorb.nif", me);
					Say(a_town, "YOU CARRY A LIGHT OF SAP  -  BRING IT TO THE ALTAR UNHARMED", 3.0f);
				}
				if (c.carry) {
					Gun::PoseModel(c.carry, me + RE::NiPoint3{ 0, 0, 150.0f }, {}, 0.5f);
					if (g_hurt) {
						Gun::RemoveModel(c.carry);
						Say(a_town, "THE SAP'S LIGHT GOES BACK TO THE TREE", 3.0f);
					} else if (std::hypot(me.x - a_altar.x, me.y - a_altar.y) < 260.0f) {
						Gun::RemoveModel(c.carry);
						++c.count;
						Gun::BakedAt("nova_holy", a_altar, Gun::kBakedScale);
						if (c.count >= 3) Solve(a_town, a_altar);
						else Say(a_town, fmt::format("THE ALTAR DRINKS THE SAP  ({}/3)", c.count), 3.0f);
					}
				}
				break;
			}
			case 2:     // the ravens: shoot each
			case 5: {   // the skulls: glow only when aimed at; shoot each, all within the night
				int left = 0;
				for (auto& pc : c.p) {
					if (pc.state) continue;
					++left;
					const bool aim = Aimed(pc.at, a_town == 2 ? 70.0f : 45.0f);
					if (a_town == 5) Gun::PoseModel(pc.ref, pc.at, {}, aim ? pc.scale : 0.01f);   // (seen only under your aim)
					if (aim && g_shot) {
						pc.state = 1, --left;
						Gun::BakedAt(a_town == 2 ? "nova_arcane" : "nova_frost", pc.at, Gun::kBakedScale * 0.6f);
						if (pc.ref) Gun::RemoveModel(pc.ref);
						Say(a_town, a_town == 2 ? fmt::format("A RAVEN FALLS, A FEATHER DROPS  ({}/7)", 7 - left) : fmt::format("A SKULL SHATTERS  ({}/5)", 5 - left), 3.0f);
					}
				}
				if (left == 0) Solve(a_town, a_altar);
				break;
			}
			case 3: {   // the flame: light it, carry it, hold the altar 60 s
				auto& br = c.p[0];
				if (c.step == 0 && closeTo(br, 200.0f)) {
					c.step = 1, c.carry = Gun::PlaceModel("CurseOfAlduin\\reliquary\\tonguefire.nif", me);
					Say(a_town, "YSGRAMOR'S FLAME IS YOURS  -  CARRY IT TO THE ALTAR, LET NONE OF THE DEAD TOUCH IT", 4.0f);
				}
				if (c.step == 1) {
					Gun::PoseModel(c.carry, me + RE::NiPoint3{ 0, 0, 140.0f }, {}, 0.35f);
					if (g_hurt) {
						Gun::RemoveModel(c.carry), c.step = 0;
						Say(a_town, "THE FLAME GOES OUT  -  LIGHT IT AGAIN AT THE BRAZIER", 3.0f);
					} else if (std::hypot(me.x - a_altar.x, me.y - a_altar.y) < 260.0f) {
						Gun::RemoveModel(c.carry);
						c.carry = Gun::PlaceModel("CurseOfAlduin\\reliquary\\tonguefire.nif", a_altar);
						Gun::PoseModel(c.carry, a_altar + RE::NiPoint3{ 0, 0, 120.0f }, {}, 0.8f);
						c.step = 2, c.hold = 0;
						Director::Noise(100.0f);   // (the night hears it: they pour in)
						Say(a_town, "HOLD THE ALTAR  -  60 SECONDS", 3.0f);
					}
				}
				if (c.step == 2) {
					if (std::hypot(me.x - a_altar.x, me.y - a_altar.y) < 700.0f) c.hold += dt;
					if (static_cast<int>(c.hold) % 15 == 14 && c.t - c.told > 5.0f) Say(a_town, fmt::format("HOLD  -  {} SECONDS LEFT", 60 - static_cast<int>(c.hold) - 1), 2.0f);
					if (c.hold >= 60.0f) Solve(a_town, a_altar);
				}
				break;
			}
			case 4: {   // the pylons: shock each, then their lifts in order before they power down
				int lit = 0;
				for (int i = 0; i < 3; ++i) {
					auto& py = c.p[i];
					if (!py.state && g_shot && ShockInHand(a_p) && Aimed(py.at + RE::NiPoint3{ 0, 0, 120.0f }, 140.0f)) {
						py.state = 1, py.t = 0;
						Gun::BakedAt("nova_shock", py.at + RE::NiPoint3{ 0, 0, 120.0f }, Gun::kBakedScale * 0.7f);
						Say(a_town, "A PYLON HUMS WITH POWER", 2.5f);
					}
					if (py.state) py.t += dt, ++lit;
					if (py.state && py.t > 45.0f && c.step < 3) {   // (it powers down)
						py.state = 0, c.step = 0;
						Say(a_town, "A PYLON POWERS DOWN", 2.5f);
					}
				}
				if (lit == 3 && c.step < 3) {
					auto& lift = c.p[3 + c.step];
					if (closeTo(lift, 110.0f)) {
						Gun::BakedAt("nova_shock", lift.at, Gun::kBakedScale * 0.6f);
						if (++c.step >= 3) Solve(a_town, a_altar);
						else Say(a_town, fmt::format("THE LIFT RISES  ({}/3)", c.step), 2.5f);
					} else {
						for (int k = c.step + 1; k < 3; ++k) {
							if (closeTo(c.p[3 + k], 110.0f) && c.t - c.told > 3.0f) Say(a_town, "THE WRONG LIFT  -  IN ORDER", 2.0f);
						}
					}
				}
				break;
			}
			case 6:     // the graves: in the word's order
			case 7: {   // the lily pads: the wisps' pattern, then step on them in it
				const int n = static_cast<int>(c.p.size());
				{   // the pattern shown, again and again until you start: the wisps over the pads, the graves' names lit in turn
					const int k = static_cast<int>(c.t * 1.2f) % (n + 2);
					const float lo = a_town == 7 ? 0.18f : 0.7f, hi = a_town == 7 ? 0.3f : 0.9f;
					for (int i = 0; i < n; ++i) Gun::PoseModel(c.p[i].ref, c.p[i].at, {}, (c.step == 0 && k < n && c.order[k] == i) ? hi : lo);
				}
				for (int i = 0; i < n; ++i) {
					auto& pc = c.p[i];
					const bool on = closeTo(pc, a_town == 7 ? 90.0f : 130.0f);
					if (on && !pc.state) {
						pc.state = 1;
						if (i == c.order[c.step]) {
							Gun::BakedAt(a_town == 7 ? "nova_frost" : "nova_holy", pc.at, Gun::kBakedScale * 0.5f);
							if (++c.step >= n) { Solve(a_town, a_altar); return; }
						} else {
							c.step = 0;
							Say(a_town, a_town == 7 ? "YOU SINK TO YOUR KNEES  -  START AGAIN" : "THE NAMES FALL SILENT  -  START AGAIN", 2.5f);
						}
					}
					if (!on) pc.state = 0;
				}
				break;
			}
			case 8: {   // the candles: the dream shows the order (they go out one by one), then snuff them in it
				const int n = 6;
				if (c.step == 0 && c.hold < 1.0f) {   // the dream: each goes out in turn, then all light again
					const int k = static_cast<int>(c.t * 0.8f) % (n + 2);
					for (int i = 0; i < n; ++i) {
						bool out = false;
						for (int j = 0; j < std::min(k, n); ++j) out |= c.order[j] == i;
						Gun::PoseModel(c.p[i].ref, c.p[i].at, {}, out ? 0.01f : 0.45f);
					}
				}
				for (int i = 0; i < n; ++i) {
					auto& pc = c.p[i];
					if (pc.state || !g_strike || !closeTo(pc, 150.0f)) continue;
					c.hold = 1.0f;   // (you've begun: the dream stops)
					if (i == c.order[c.step]) {
						pc.state = 1;
						Gun::PoseModel(pc.ref, pc.at, {}, 0.01f);
						if (++c.step >= n) { Solve(a_town, a_altar); return; }
					} else {
						c.step = 0, c.hold = 0;
						for (auto& q : c.p) q.state = 0, Gun::PoseModel(q.ref, q.at, {}, 0.45f);
						Say(a_town, "THE CANDLES ALL LIGHT AGAIN", 2.5f);
					}
				}
				break;
			}
			default: {   // the lens: strike a crystal to turn it a quarter; all three facing the altar
				int ok = 0;
				for (auto& pc : c.p) {
					if (g_strike && closeTo(pc, 170.0f)) {
						pc.state = (pc.state + 1) % 4;
						Gun::BlastSound("frost", pc.at, 0.5f);
					}
					RE::NiPoint3 face = a_altar - pc.at;
					face.z = 0;
					const float a = std::atan2(face.y, face.x) + pc.state * 1.5708f;
					Gun::PoseModel(pc.ref, pc.at, RE::NiPoint3{ std::cos(a), std::sin(a), 0.0f }, pc.scale);
					ok += pc.state == 0;
				}
				if (ok == 3) Solve(a_town, a_altar);
				break;
			}
			}
		}
	}

	std::pair<std::string, std::string> Tracker()
	{
		if (g_trackTown < 0 || !g_city[g_trackTown].laid) return {};
		return { g_trackTitle, g_trackGoal };
	}
	std::uint32_t Bits() { return g_solved; }
	void SetBits(std::uint32_t a_bits)
	{
		g_solved = a_bits;
		for (auto& c : g_city) Clear(c);
	}
	bool Solved(int a_town) { return a_town >= 0 && a_town < 10 && (g_solved >> a_town) & 1u; }

	void OnKill(RE::Actor* a_dying)
	{
		if (!kPuzzlesOn || !a_dying) return;
		auto& c = g_city[0];   // (Riverwood's soul chests eat the souls of the dead killed within 600 of them)
		if (!c.laid) return;
		const auto at = a_dying->GetPosition();
		for (auto& pc : c.p) {
			if (pc.state < 15 && at.GetDistance(pc.at) < 600.0f) {
				++pc.state;
				Gun::BakedAt("nova_arcane", pc.at + RE::NiPoint3{ 0, 0, 60.0f }, Gun::kBakedScale * 0.35f);
				break;
			}
		}
	}

	void Tick(float a_delta)
	{
		if (!kPuzzlesOn) {   // (off: any pieces an older build laid in this save are taken away)
			for (auto& c : g_city) if (c.laid || c.carry) Clear(c);
			g_trackTown = -1;
			return;
		}
		auto* p = RE::PlayerCharacter::GetSingleton();
		if (!p || !p->Is3DLoaded()) return;
		if (auto* ui = RE::UI::GetSingleton(); ui && ui->GameIsPaused()) return;
		ReadShot(p);
		ReadStrike(p);
		{
			const float hp = p->AsActorValueOwner()->GetActorValue(RE::ActorValue::kHealth);
			g_hurt = g_lastHp > 0 && hp < g_lastHp - 1.0f;
			g_lastHp = hp;
		}
		const auto me = p->GetPosition();
		for (int t = 0; t < 10; ++t) {
			auto& c = g_city[t];
			auto* altar = Shops::Placed(t, 0);
			const bool live = altar && !Solved(t) && Shops::Discovered(t) && altar->GetWorldspace() == p->GetWorldspace() && altar->GetPosition().GetDistance(me) < kWake;
			if (!live) {
				if (c.laid && (!altar || altar->GetPosition().GetDistance(me) > kWake * 1.4f || Solved(t))) Clear(c);
				continue;
			}
			c.t += a_delta;
			if (!c.laid) Lay(t, altar->GetPosition());
			Run(t, c, altar->GetPosition(), p, a_delta);
		}
	}
}
