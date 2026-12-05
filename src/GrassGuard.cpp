#include "CurseOfAlduin.h"
#include "Generated.h"


// (Noah, Dec 5: "Can we make our own mod that makes grass not go through or spawn in objects?" - his pick: only our mod's
// objects - the Echo Altars, the stations' stones, the Tablets' plinths) Skyrim lays a cell's grass out in patches (AddCellGrass,
// ID 15372), each patch by CreateGrassPatch (ID 15381), which writes the blades into the grass manager's shared buffer and
// returns how many. Our call in its place lets it lay them out, then takes away every blade standing inside one of our objects'
// footprints and hands back the rest. Only grass made after the game starts is touched: a cell is cleared when it next loads.
//
// A blade is 16 half floats: x and y from its 12-cell block's corner, z in the world, its shade, its turn, its size (as the
// No Grass In Objects NG sources read them). A patch whose blades don't read so is left as it is (and said so, once).
namespace coa::GrassGuard
{
	namespace
	{
		struct Zone
		{
			std::uint32_t world;
			float         x, y, z, r;
		};
		std::vector<Zone> g_zones;  // (built once, before any cell loads: read from the grass threads, never written again)

		std::atomic<std::uint32_t> g_cut{ 0 }, g_patches{ 0 };
		std::atomic<bool>          g_toldOdd{ false }, g_toldFirst{ false };

		constexpr int   kCellsPerOrigin = 12;
		constexpr float kCell = 4096.0f;
		constexpr int   kHalfwords = 16;

		float Origin(int a_cell) { return static_cast<float>(kCellsPerOrigin * (a_cell / kCellsPerOrigin)) * kCell; }
		float Half(std::uint16_t a_h)
		{
			const std::uint32_t sign = (a_h & 0x8000u) << 16, e = (a_h >> 10) & 0x1Fu, m = a_h & 0x3FFu;
			if (e == 0) {   // (zero and the tiny ones)
				const float v = std::ldexp(static_cast<float>(m), -24);
				return sign ? -v : v;
			}
			const std::uint32_t bits = e == 31 ? (sign | 0x7F800000u | (m << 13)) : (sign | ((e + 112u) << 23) | (m << 13));
			float f;
			std::memcpy(&f, &bits, 4);
			return f;
		}

		struct CreatePatch
		{
			static std::uint32_t thunk(RE::BGSGrassManager* a_mgr, RE::CreateGrassParams* a_p)
			{
				const std::uint32_t n = func(a_mgr, a_p);
				if (n == 0 || !a_mgr || !a_p || !a_p->land || !a_mgr->instanceData) return n;
				auto* cell = a_p->land->parentCell;
				auto* ws = cell ? cell->GetRuntimeData().worldSpace : nullptr;
				if (!ws) return n;
				const std::uint32_t world = ws->GetFormID();
				// the zones near this cell (a cell is 4096 across; a footprint never reaches past the next one)
				const float cx = (static_cast<float>(a_p->CellX) + 0.5f) * kCell, cy = (static_cast<float>(a_p->CellY) + 0.5f) * kCell;
				std::array<const Zone*, 8> nearZ{};
				std::size_t                k = 0;
				for (const auto& z : g_zones) {
					if (z.world == world && std::abs(z.x - cx) < kCell && std::abs(z.y - cy) < kCell && k < nearZ.size()) nearZ[k++] = &z;
				}
				if (k == 0) return n;
				g_patches.fetch_add(1, std::memory_order_relaxed);
				const float ox = Origin(a_p->CellX), oy = Origin(a_p->CellY);
				std::uint16_t* d = a_mgr->instanceData;
				// (the blades read as blades: a turn's entries within -1..1, near the patch's height)
				const float pz = a_p->grassPatchStart ? a_p->grassPatchStart->z : 0.0f;
				for (std::uint32_t i = 0; i < std::min<std::uint32_t>(n, 4); ++i) {
					const std::uint16_t* b = d + static_cast<std::size_t>(i) * kHalfwords;
					const float          r0 = Half(b[4]), r1 = Half(b[5]), z = Half(b[2]);
					if (!std::isfinite(z) || std::abs(r0) > 1.05f || std::abs(r1) > 1.05f || (a_p->grassPatchStart && std::abs(z - pz) > 6000.0f)) {
						if (!g_toldOdd.exchange(true)) logger::warn("grass guard: a patch's blades don't read as expected - left alone");
						return n;
					}
				}
				std::uint32_t kept = 0;
				for (std::uint32_t i = 0; i < n; ++i) {
					std::uint16_t* b = d + static_cast<std::size_t>(i) * kHalfwords;
					const float    x = ox + Half(b[0]), y = oy + Half(b[1]), z = Half(b[2]);
					bool           inside = false;
					for (std::size_t j = 0; j < k && !inside; ++j) {
						const auto& zn = *nearZ[j];
						const float dx = x - zn.x, dy = y - zn.y;
						inside = dx * dx + dy * dy < zn.r * zn.r && std::abs(z - zn.z) < 300.0f;
					}
					if (inside) continue;
					if (kept != i) std::memcpy(d + static_cast<std::size_t>(kept) * kHalfwords, b, kHalfwords * sizeof(std::uint16_t));
					++kept;
				}
				if (kept != n) {
					g_cut.fetch_add(n - kept, std::memory_order_relaxed);
					if (!g_toldFirst.exchange(true)) {
						logger::info("grass guard: first blades taken from a footprint - cell ({},{}) {} of {} kept", a_p->CellX, a_p->CellY, kept, n);
					}
				}
				return kept;
			}
			static inline REL::Relocation<decltype(thunk)> func;
		};

		void AddZone(std::uint32_t a_world, float a_x, float a_y, float a_z, float a_r) { g_zones.push_back({ a_world, a_x, a_y, a_z, a_r }); }
	}

	void Install()
	{
		// our objects' footprints: each Echo Altar (its platform 422 across, at full size whatever the stand's - 211 out, a little
		// more for the blades' own spread), its Echo Stone (380 behind it in the altar's frame, closed in by the stand's size), and
		// each Tablet's plinth
		for (const auto& st : gen::kStations) {
			if (!st.fixed || !st.world) continue;
			const float s = st.compact > 0 ? st.compact : 1.0f;
			AddZone(st.world, st.x, st.y, st.z, 232.0f);
			const float yaw = st.yaw * RE::NI_PI / 180.0f;
			const float ex = 0.0f, ey = -380.0f * s;
			// (a reference's turn: x' = x cos + y sin, y' = -x sin + y cos - Skyrim turns clockwise seen from above)
			AddZone(st.world, st.x + ex * std::cos(yaw) + ey * std::sin(yaw), st.y - ex * std::sin(yaw) + ey * std::cos(yaw), st.z, 75.0f);
		}
		for (const auto& l : gen::kLocations) {
			if (!l.fixed || !l.world) continue;
			AddZone(l.world, l.x, l.y, l.z, 80.0f);
		}
		// the call in AddCellGrass that lays out one patch (AE 1.6.1170: +0x4FF), checked to be the call we expect before it's taken
		const std::uintptr_t at = REL::ID(15372).address() + 0x4FF;
		const std::uintptr_t want = REL::ID(15381).address();
		const auto*          code = reinterpret_cast<const std::uint8_t*>(at);
		if (code[0] != 0xE8) {
			logger::warn("grass guard: AddCellGrass's patch call isn't where it was expected (another grass mod?) - no guard");
			return;
		}
		std::int32_t rel = 0;
		std::memcpy(&rel, code + 1, 4);
		if (at + 5 + static_cast<std::intptr_t>(rel) != want) {
			logger::warn("grass guard: the call at AddCellGrass+0x4FF isn't CreateGrassPatch - no guard");
			return;
		}
		SKSE::AllocTrampoline(512);  // (only the first call in the game sizes it: src/Events.cpp)
		CreatePatch::func = SKSE::GetTrampoline().write_call<5>(at, CreatePatch::thunk);
		logger::info("grass guard: on - {} footprints kept clear of grass", g_zones.size());
	}

	std::string Report() { return fmt::format("grass guard: {} footprints, {} patches near them, {} blades taken", g_zones.size(), g_patches.load(), g_cut.load()); }
}
