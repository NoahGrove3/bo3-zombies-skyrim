#include "CurseOfAlduin.h"

#include <queue>

// (Noah, Dec 23, 14:53: "Please solve the zombies standing still bug") Riverwood by night: those that stood where they came out had no way to
// you - behind a fence, in a garden, on a bank the game's own paths do not join to where you stand. So the ways are looked up before a portal
// opens: the navmesh round you is walked outward from the triangle you stand on, and a spot is good only if it lies on what was reached.
namespace coa::NavReach
{
	namespace
	{
		struct Node
		{
			RE::NiPoint3 a, b, c, mid;
			float        dist;
			int          next = -1;   // the triangle after it on the way to you
		};
		std::vector<Node> g_nodes;       // every triangle you can be reached from, and how long the walk is
		RE::NiPoint3      g_from{};
		RE::TESObjectCELL* g_cell = nullptr;
		std::chrono::steady_clock::time_point g_at{};
		bool              g_ok = false;
		constexpr float   kFar = 4200.0f;

		float HeightAt(const RE::NiPoint3& a, const RE::NiPoint3& b, const RE::NiPoint3& c, float x, float y, bool& a_in, float a_slack)
		{
			const float d = (b.y - c.y) * (a.x - c.x) + (c.x - b.x) * (a.y - c.y);
			if (std::abs(d) < 1e-3f) { a_in = false; return 0; }
			const float u = ((b.y - c.y) * (x - c.x) + (c.x - b.x) * (y - c.y)) / d, v = ((c.y - a.y) * (x - c.x) + (a.x - c.x) * (y - c.y)) / d, w = 1.0f - u - v;
			a_in = u >= -a_slack && v >= -a_slack && w >= -a_slack;
			return u * a.z + v * b.z + w * c.z;
		}
		// (Dec 23, 16:10: the dead that still stood all stood in the next cell over, one on its very border) two navmeshes can share an edge and still not
		// be joined for Skyrim: its long ways are found on its own map of the meshes (NAVI), and where a mod's record there leaves a join out,
		// nobody can cross it. Only a join both of them know counts
		RE::NavMeshInfoMap* InfoMap() { auto* t = RE::TES::GetSingleton(); return t ? t->GetRuntimeData2().navMeshInfoMap : nullptr; }
		int  Joined(RE::NavMeshInfoMap* a_map, std::uint32_t a_from, std::uint32_t a_to)   // 1 yes, 0 no, -1 not known
		{
			auto* i = a_map ? a_map->GetNavmeshInfo(a_from) : nullptr;
			if (!i || (i->adjacentMeshCount && !i->adjacentMeshesArray)) return -1;
			for (std::uint16_t k = 0; k < i->adjacentMeshCount; ++k) if (i->adjacentMeshesArray[k] == a_to) return 1;
			return 0;
		}
		void Walk(RE::PlayerCharacter* a_player)
		{
			const auto t0 = std::chrono::steady_clock::now();
			g_nodes.clear(), g_ok = false;
			auto* pcell = a_player->GetParentCell();
			auto* tes = RE::TES::GetSingleton();
			if (!pcell || !tes) return;
			std::vector<const RE::NavMesh*> meshes;
			const auto take = [&](RE::TESObjectCELL* c) {
				if (!c || !c->IsAttached()) return;
				if (auto* arr = c->GetRuntimeData().navMeshes) for (auto& m : arr->navMeshes) if (m && !m->triangles.empty()) meshes.push_back(m.get());
			};
			if (pcell->IsInteriorCell()) take(pcell);
			else if (auto* grid = tes->gridCells) for (std::uint32_t x = 0; x < grid->length; ++x) for (std::uint32_t y = 0; y < grid->length; ++y) take(grid->GetCell(x, y));
			if (meshes.empty()) return;
			std::unordered_map<std::uint32_t, int> byId;
			std::vector<std::size_t> base;
			std::size_t total = 0;
			for (std::size_t i = 0; i < meshes.size(); ++i) byId[meshes[i]->GetFormID()] = static_cast<int>(i), base.push_back(total), total += meshes[i]->triangles.size();
			const auto at = [&](const RE::NavMesh* m, int t, int k) -> RE::NiPoint3 { const auto v = m->triangles[t].vertices[k]; return v < m->vertices.size() ? m->vertices[v].location : RE::NiPoint3{}; };
			const auto mid = [&](const RE::NavMesh* m, int t) { return (at(m, t, 0) + at(m, t, 1) + at(m, t, 2)) * (1.0f / 3.0f); };
			// where you stand: the triangle under you, else the nearest one
			const auto pp = a_player->GetPosition();
			int   sm = -1, st = -1;
			float best = 1e9f;
			for (std::size_t i = 0; i < meshes.size(); ++i) {
				const auto* m = meshes[i];
				for (int t = 0; t < static_cast<int>(m->triangles.size()); ++t) {
					if (m->triangles[t].triangleFlags.any(RE::BSNavmeshTriangle::TriangleFlag::kDeleted)) continue;
					const auto c = mid(m, t);
					if (std::abs(c.x - pp.x) > 600.0f || std::abs(c.y - pp.y) > 600.0f) continue;
					bool in = false;
					const float z = HeightAt(at(m, t, 0), at(m, t, 1), at(m, t, 2), pp.x, pp.y, in, 0.02f);
					const float d = in ? std::abs(z - pp.z) * 0.5f : 60.0f + c.GetDistance(pp);
					if (d < best) best = d, sm = static_cast<int>(i), st = t;
				}
			}
			if (sm < 0 || best > 480.0f) return;
			std::vector<float> dist(total, 1e9f);
			std::vector<int>   from(total, -1), node(total, -1);   // (the triangle it was reached from; its place among the reached)
			using Q = std::tuple<float, int, int>;
			std::priority_queue<Q, std::vector<Q>, std::greater<Q>> q;
			dist[base[sm] + st] = 0, q.push({ 0.0f, sm, st });
			int lost = 0, torn = 0;
			auto* map = InfoMap();
			std::unordered_map<std::uint64_t, int> joins;
			while (!q.empty()) {
				const auto [d, mi, t] = q.top();
				q.pop();
				if (d > dist[base[mi] + t]) continue;
				const auto* m = meshes[mi];
				const auto  c = mid(m, t);
				const int self = static_cast<int>(base[mi]) + t;
				node[self] = static_cast<int>(g_nodes.size());
				g_nodes.push_back({ at(m, t, 0), at(m, t, 1), at(m, t, 2), c, d, from[self] >= 0 ? node[from[self]] : -1 });
				const auto& tri = m->triangles[t];
				for (int e = 0; e < 3; ++e) {
					const auto n = tri.triangles[e];
					if (n == 0xFFFF) continue;
					int nm = mi, nt = n;
					if (tri.triangleFlags.underlying() & (1 << e)) {   // (it leads into another mesh: the next cell's, or an island's)
						if (n >= m->extraEdgeInfo.size()) continue;
						const auto& ex = m->extraEdgeInfo[n];
						if (ex.type.get() != RE::EDGE_EXTRA_INFO_TYPE::kPortal) continue;
						const auto it = byId.find(ex.portal.otherMeshID);
						if (it == byId.end()) { ++lost; continue; }
						const auto here = m->GetFormID(), there = static_cast<RE::FormID>(ex.portal.otherMeshID);
						auto [j, fresh] = joins.try_emplace((static_cast<std::uint64_t>(here) << 32) | there, 1);
						if (fresh) {
							j->second = Joined(map, there, here);   // (the dead come the other way: from that one into this)
							if (static int told = 0; j->second != 1 && told++ < 40) logger::info("ways: mesh {:08X} meets {:08X}, but Skyrim's own map says {} (back {})", there, here, j->second, Joined(map, here, there));
						}
						if (j->second == 0) { ++torn; continue; }
						nm = it->second, nt = ex.portal.triangle;
					}
					if (nt >= static_cast<int>(meshes[nm]->triangles.size()) || meshes[nm]->triangles[nt].triangleFlags.any(RE::BSNavmeshTriangle::TriangleFlag::kDeleted)) continue;
					const float nd = d + c.GetDistance(mid(meshes[nm], nt));
					if (nd < kFar && nd < dist[base[nm] + nt]) dist[base[nm] + nt] = nd, from[base[nm] + nt] = self, q.push({ nd, nm, nt });
				}
			}
			g_ok = g_nodes.size() > 12;   // (you stand on a scrap of it, joined to nothing: no use as a guide)
			if (static int told = 0; told++ < 30)
				logger::info("ways: {} of {} triangles lead to you ({} meshes, {} joins out of the loaded cells, {} edges Skyrim's map leaves out) in {:.1f} ms", g_nodes.size(), total, meshes.size(), lost, torn,
					std::chrono::duration<float, std::milli>(std::chrono::steady_clock::now() - t0).count());
		}
	}
	bool Ready(RE::PlayerCharacter* a_player)
	{
		const auto now = std::chrono::steady_clock::now();
		if (!a_player || !a_player->GetParentCell()) return false;
		if (g_cell != a_player->GetParentCell() || g_from.GetDistance(a_player->GetPosition()) > 350.0f || now - g_at > std::chrono::seconds(12)) {
			g_cell = a_player->GetParentCell(), g_from = a_player->GetPosition(), g_at = now;
			Walk(a_player);
		}
		return g_ok;
	}
	std::optional<float> Way(const RE::NiPoint3& a_at)
	{
		for (const auto& n : g_nodes) {
			if (std::abs(n.mid.x - a_at.x) > 700.0f || std::abs(n.mid.y - a_at.y) > 700.0f) continue;
			bool in = false;
			const float z = HeightAt(n.a, n.b, n.c, a_at.x, a_at.y, in, 0.02f);
			if (in && std::abs(z - a_at.z) < 75.0f) return n.dist;
		}
		return std::nullopt;
	}
	std::optional<RE::NiPoint3> Step(const RE::NiPoint3& a_at, float a_far)
	{
		int best = -1;
		float bd = 260.0f;
		for (int i = 0; i < static_cast<int>(g_nodes.size()); ++i) {
			const auto& n = g_nodes[i];
			if (std::abs(n.mid.x - a_at.x) > 700.0f || std::abs(n.mid.y - a_at.y) > 700.0f || std::abs(n.mid.z - a_at.z) > 160.0f) continue;
			bool in = false;
			const float z = HeightAt(n.a, n.b, n.c, a_at.x, a_at.y, in, 0.02f);
			const float d = in && std::abs(z - a_at.z) < 75.0f ? 0.0f : 20.0f + std::hypot(n.mid.x - a_at.x, n.mid.y - a_at.y);
			if (d < bd) bd = d, best = i;
		}
		if (best < 0) return std::nullopt;
		float gone = 0;
		auto  at = a_at;
		for (int k = 0; k < 40 && gone < a_far && g_nodes[best].next >= 0; ++k) {
			best = g_nodes[best].next;
			gone += at.GetDistance(g_nodes[best].mid), at = g_nodes[best].mid;
		}
		return gone > 1.0f ? std::optional(at) : std::nullopt;
	}
}
