#include "CurseOfAlduin.h"

// (Noah, Dec 24: "model dismembering like in the Witcher 3 ... on a killing blow the sword cuts through the enemy model in the direction the blade took"; Dec 25: "make it a 50% chance and 80% chance
// with heavy weapons", each weapon its own way of breaking them; then "use the enemies from the couple mods we have them setup with and add the dismembering and death effects to all the enemies in my
// mod") Any skinned creature is cut as it stands: its own drawn triangles are shared out between the body, which keeps falling as Skyrim's ragdoll, and the pieces, each a copy of the same mesh hung on
// bones of ours that stay as they were at the blow and then fly, land and lie. The edge along the blade is moved on to the blade's own plane, and the approved insides (fx/gore_*.nif) close it.
// Nothing of Skyrim's shared meshes is ever written to: what is changed is a copy, and anything that doesn't look right to it is left whole.
namespace coa::Sever
{
	namespace
	{
		using V3 = RE::NiPoint3;
		enum class How { kCut, kCrush, kFrost, kShock, kAcid, kFire };
		constexpr const char* kHow[]{ "cut", "crushed", "shattered", "burst", "melted", "blown apart" };
		constexpr float kGrav = 686.0f;
		constexpr std::size_t kMostPieces = 36;

		std::mt19937 g_r{ std::random_device{}() };
		float Rnd(float a, float b) { return std::uniform_real_distribution<float>(a, b)(g_r); }
		V3    Unit(V3 v) { const float l = v.Length(); return l > 1e-5f ? v * (1.0f / l) : V3{ 0, 0, 1 }; }
		RE::NiMatrix3 About(V3 a_u, float a_a)
		{
			const V3 u = Unit(a_u);
			const float c = std::cos(a_a), s = std::sin(a_a), k = 1 - c;
			RE::NiMatrix3 m;
			m.entry[0][0] = c + u.x * u.x * k, m.entry[0][1] = u.x * u.y * k - u.z * s, m.entry[0][2] = u.x * u.z * k + u.y * s;
			m.entry[1][0] = u.y * u.x * k + u.z * s, m.entry[1][1] = c + u.y * u.y * k, m.entry[1][2] = u.y * u.z * k - u.x * s;
			m.entry[2][0] = u.z * u.x * k - u.y * s, m.entry[2][1] = u.z * u.y * k + u.x * s, m.entry[2][2] = c + u.z * u.z * k;
			return m;
		}
		// a place carried by a bone: rows of a 3x4
		struct Aff { float m[3][4]{}; };
		Aff Of(const RE::NiTransform& t)
		{
			Aff a;
			for (int i = 0; i < 3; ++i) for (int j = 0; j < 3; ++j) a.m[i][j] = t.rotate.entry[i][j] * t.scale;
			a.m[0][3] = t.translate.x, a.m[1][3] = t.translate.y, a.m[2][3] = t.translate.z;
			return a;
		}
		V3 Go(const Aff& a, const V3& p) { return { a.m[0][0] * p.x + a.m[0][1] * p.y + a.m[0][2] * p.z + a.m[0][3], a.m[1][0] * p.x + a.m[1][1] * p.y + a.m[1][2] * p.z + a.m[1][3], a.m[2][0] * p.x + a.m[2][1] * p.y + a.m[2][2] * p.z + a.m[2][3] }; }
		bool Back(const Aff& a, const V3& q, V3& o)
		{
			const auto& m = a.m;
			const float c0 = m[1][1] * m[2][2] - m[1][2] * m[2][1], c1 = m[1][2] * m[2][0] - m[1][0] * m[2][2], c2 = m[1][0] * m[2][1] - m[1][1] * m[2][0];
			const float d = m[0][0] * c0 + m[0][1] * c1 + m[0][2] * c2;
			if (std::abs(d) < 1e-6f) return false;
			const float i = 1 / d, x = q.x - m[0][3], y = q.y - m[1][3], z = q.z - m[2][3];
			o = { (c0 * x + (m[0][2] * m[2][1] - m[0][1] * m[2][2]) * y + (m[0][1] * m[1][2] - m[0][2] * m[1][1]) * z) * i,
				(c1 * x + (m[0][0] * m[2][2] - m[0][2] * m[2][0]) * y + (m[0][2] * m[1][0] - m[0][0] * m[1][2]) * z) * i,
				(c2 * x + (m[0][1] * m[2][0] - m[0][0] * m[2][1]) * y + (m[0][0] * m[1][1] - m[0][1] * m[1][0]) * z) * i };
			return std::isfinite(o.x + o.y + o.z);
		}
		float Half(std::uint16_t h)
		{
			const std::uint32_t s = (h & 0x8000u) << 16, e = (h >> 10) & 31, f = h & 1023;
			if (e == 0) return (s ? -1.0f : 1.0f) * static_cast<float>(f) * 5.9604645e-8f;
			return std::bit_cast<float>(s | ((e + 112) << 23) | (f << 13));
		}

		// one of the creature's skinned meshes, as it stands this moment
		struct Mesh
		{
			RE::BSGeometry*           g = nullptr;
			RE::NiSkinInstance*       sk = nullptr;
			std::uint32_t             n = 0, stride = 0, skin = 0, bones = 0;
			bool                      dyn = false;
			std::vector<Aff>          bone;    // where each bone carries the mesh
			std::vector<V3>           at;      // every vertex in the world
			std::vector<std::uint8_t> lead;    // the bone that carries most of it
			std::vector<int>          lab;     // whose piece it is (0 the body, -1 gone)
			std::vector<float>        side;    // how far from the blade's plane (a cut only)
		};
		RE::NiSkinInstance* SkinOf(RE::BSGeometry* a_g) { return a_g ? a_g->GetGeometryRuntimeData().skinInstance.get() : nullptr; }

		bool Read(RE::BSGeometry* a_g, Mesh& m, const V3& a_near)
		{
			auto* sk = SkinOf(a_g);
			if (!sk || !sk->skinData || !sk->skinPartition || !sk->bones || a_g->GetFlags().any(RE::NiAVObject::Flag::kHidden)) return false;
			auto* sp = sk->skinPartition.get();
			if (!sp->numPartitions || sp->numPartitions > 64 || !sp->partitions.data()) return false;
			auto& p0 = sp->partitions[0];
			if (!p0.buffData || !p0.buffData->rawVertexData || !p0.buffData->rawIndexData || !p0.buffData->vertexBuffer) return false;
			auto desc = p0.buffData->vertexDesc;
			using Vx = RE::BSGraphics::Vertex;
			if (!desc.HasFlag(Vx::VF_SKINNED)) return false;
			m.g = a_g, m.sk = sk, m.n = sp->vertexCount, m.bones = sk->skinData->GetBoneCount(), m.skin = desc.GetAttributeOffset(Vx::VA_SKINNING);
			if (!m.n || m.n > 65535 || !m.bones || m.bones > 255) return false;
			D3D11_BUFFER_DESC bd{};
			reinterpret_cast<ID3D11Buffer*>(p0.buffData->vertexBuffer)->GetDesc(&bd);
			m.stride = bd.ByteWidth / m.n;    // (off the buffer itself: what a flag says of a vertex's size is not always so)
			if (bd.ByteWidth % m.n || m.stride < m.skin + 12 || m.stride > 128) return false;
			auto* dt = a_g->AsDynamicTriShape();
			m.dyn = dt != nullptr;
			const std::uint8_t* pos = m.dyn ? static_cast<const std::uint8_t*>(dt->GetDynamicTrishapeRuntimeData().dynamicData) : p0.buffData->rawVertexData;
			if (!pos || (m.dyn && dt->GetDynamicTrishapeRuntimeData().dataSize < m.n * 16)) return false;
			const std::uint32_t ps = m.dyn ? 16 : m.stride;
			m.bone.resize(m.bones);
			for (std::uint32_t i = 0; i < m.bones; ++i) {
				if (!sk->bones[i]) return false;
				m.bone[i] = Of(sk->bones[i]->world * sk->skinData->GetBoneDataSkinToBone(i));
			}
			m.at.resize(m.n), m.lead.resize(m.n), m.lab.assign(m.n, 0);
			V3 mid{};
			for (std::uint32_t v = 0; v < m.n; ++v) {
				const auto* q = reinterpret_cast<const float*>(pos + v * ps);
				const V3 p{ q[0], q[1], q[2] };
				const auto* s = p0.buffData->rawVertexData + v * m.stride + m.skin;
				const auto* w = reinterpret_cast<const std::uint16_t*>(s);
				V3 o{};
				float sum = 0, best = -1;
				for (int k = 0; k < 4; ++k) {
					const float x = Half(w[k]);
					if (x <= 0.0001f) continue;
					const auto b = s[8 + k];
					if (b >= m.bones || !std::isfinite(x)) return false;
					o = o + Go(m.bone[b], p) * x, sum += x;
					if (x > best) best = x, m.lead[v] = b;
				}
				if (sum < 0.5f || sum > 1.5f) return false;
				m.at[v] = o * (1 / sum), mid = mid + m.at[v] * (1.0f / m.n);
			}
			if (!std::isfinite(mid.x + mid.y + mid.z) || mid.GetDistance(a_near) > 600.0f) return false;
			// (read wrongly, it would lie anywhere: nearly all of it must lie where Skyrim itself says the mesh is)
			const auto& wb = a_g->worldBound;
			if (wb.radius > 1.0f) {
				std::uint32_t out = 0;
				for (const auto& q : m.at) out += q.GetDistance(wb.center) > wb.radius * 1.35f + 25.0f;
				if (out * 12 > m.n) { if (static int told = 0; told++ < 8) logger::info("sever: {} reads wrong ({} of {} vertices out of its bounds)", a_g->name.c_str(), out, m.n); return false; }
			}
			return true;
		}
		Aff Blend(const Mesh& m, std::uint32_t v)
		{
			Aff a;
			const auto* s = m.sk->skinPartition->partitions[0].buffData->rawVertexData + v * m.stride + m.skin;
			const auto* w = reinterpret_cast<const std::uint16_t*>(s);
			float sum = 0;
			for (int k = 0; k < 4; ++k) if (const float x = Half(w[k]); x > 0.0001f) { sum += x; for (int i = 0; i < 3; ++i) for (int j = 0; j < 4; ++j) a.m[i][j] += m.bone[s[8 + k]].m[i][j] * x; }
			for (auto& r : a.m) for (auto& c : r) c /= sum;
			return a;
		}

		struct Rim { std::vector<V3> p; V3 out{}; };   // the open edge a cut leaves, and which way it looks

		// a copy of the mesh's skin with only `a_lab`'s triangles in it, those across the border drawn back on to it. Null: leave it be
		RE::NiPointer<RE::NiSkinPartition> Share(const Mesh& m, int a_lab, Rim& a_rim, std::size_t& a_kept)
		{
			RE::NiPointer<RE::NiObject> o;
			m.sk->skinPartition->CreateDeepCopy(o);
			auto* sp = o ? netimmerse_cast<RE::NiSkinPartition*>(o.get()) : nullptr;
			if (!sp || sp == m.sk->skinPartition.get() || sp->numPartitions != m.sk->skinPartition->numPartitions) return nullptr;
			std::vector<V3>            to(m.n);
			std::vector<std::uint16_t> hits(m.n, 0);
			std::unordered_set<void*>  seen;
			// first the triangles
			for (std::uint32_t i = 0; i < sp->numPartitions; ++i) {
				auto& p = sp->partitions[i];
				auto* b = p.buffData;
				if (!b || !b->rawIndexData || !b->rawVertexData || !b->indexBuffer || !b->vertexBuffer || b == m.sk->skinPartition->partitions[i].buffData || b->rawIndexData == m.sk->skinPartition->partitions[i].buffData->rawIndexData) return nullptr;
				if (!seen.insert(b).second || !seen.insert(b->vertexBuffer).second || !seen.insert(b->indexBuffer).second || !seen.insert(b->rawVertexData).second) return nullptr;
				for (std::uint32_t t = 0; t < p.triangles; ++t) {
					auto* x = b->rawIndexData + t * 3;
					if (x[0] >= m.n || x[1] >= m.n || x[2] >= m.n) return nullptr;
					int own = 0;
					for (int k = 0; k < 3; ++k) own += m.lab[x[k]] == a_lab;
					if (!own) { x[1] = x[2] = x[0]; continue; }
					++a_kept;
					if (own == 3) continue;
					for (int k = 0; k < 3; ++k) {
						if (m.lab[x[k]] != a_lab) continue;
						for (int j = 1; j < 3; ++j) {
							const auto a = x[k], c = x[(k + j) % 3];
							if (m.lab[c] == a_lab) continue;
							float u = 0.5f;
							if (!m.side.empty()) { const float da = std::abs(m.side[a]), dc = std::abs(m.side[c]); u = da + dc > 1e-4f ? std::clamp(da / (da + dc), 0.02f, 0.98f) : 0.5f; }
							to[c] = to[c] + m.at[a] + (m.at[c] - m.at[a]) * u, ++hits[c];
							a_rim.out = a_rim.out + Unit(m.at[c] - m.at[a]);
						}
					}
				}
			}
			// then the border itself, every copy of the vertices alike
			for (std::uint32_t v = 0; v < m.n; ++v) {
				if (!hits[v]) continue;
				const V3 q = to[v] * (1.0f / hits[v]);
				a_rim.p.push_back(q);
				if (m.dyn) continue;   // (a face's vertices are Skyrim's to write: its edge stays where the triangles end)
				V3 b;
				if (!Back(Blend(m, v), q, b)) continue;
				for (std::uint32_t i = 0; i < sp->numPartitions; ++i) { auto* f = reinterpret_cast<float*>(sp->partitions[i].buffData->rawVertexData + v * m.stride); f[0] = b.x, f[1] = b.y, f[2] = b.z; }
			}
			// and new buffers for the card to draw from
			for (std::uint32_t i = 0; i < sp->numPartitions; ++i) {
				auto& p = sp->partitions[i];
				auto* b = p.buffData;
				if (p.triList) std::memcpy(p.triList, b->rawIndexData, p.triangles * 6);
				auto swap = [](auto*& a_buf, const void* a_raw, std::size_t a_most) {
					auto* old = reinterpret_cast<ID3D11Buffer*>(a_buf);
					D3D11_BUFFER_DESC d{};
					old->GetDesc(&d);
					if (d.ByteWidth > a_most) return false;
					ID3D11Device* dev = nullptr;
					old->GetDevice(&dev);
					if (!dev) return false;
					D3D11_SUBRESOURCE_DATA s{ a_raw, 0, 0 };
					ID3D11Buffer* nb = nullptr;
					const bool ok = SUCCEEDED(dev->CreateBuffer(&d, &s, &nb)) && nb;
					dev->Release();
					if (!ok) return false;
					a_buf = reinterpret_cast<std::remove_reference_t<decltype(a_buf)>>(nb);
					old->Release();
					return true;
				};
				if (!swap(b->indexBuffer, b->rawIndexData, std::size_t(p.triangles) * 6)) return nullptr;
				if (!a_rim.p.empty() && !m.dyn && !swap(b->vertexBuffer, b->rawVertexData, std::size_t(m.n) * m.stride)) return nullptr;
			}
			return RE::NiPointer<RE::NiSkinPartition>(sp);
		}

		struct Piece
		{
			RE::NiPointer<RE::NiNode>              root;
			std::vector<RE::NiPointer<RE::NiNode>> bones;
			V3                                     at{}, v{}, w{};
			RE::NiMatrix3                          turn;
			std::array<V3, 8>                      box{};
			float                                  t = 0, floor = -1e9f, look = 0, r = 10, still = 0, bled = 0, life = 10;
			bool                                   landed = false, asleep = false, wet = true;
		};
		std::vector<Piece> g_pieces;
		struct Due { RE::ActorHandle h; float t; How how; bool heavy; V3 from; V3 sweep; float push; };
		std::deque<Due> g_due;
		// a body being eaten away: more of it gone every little while
		struct Melt { RE::ActorHandle h; float t = 0; int step = 0; };
		std::vector<Melt> g_melt;

		void Drop(Piece& p) { if (p.root && p.root->parent) p.root->parent->DetachChild2(p.root.get()); }

		RE::NiPointer<RE::NiAVObject> Load(const char* a_n)
		{
			RE::NiPointer<RE::NiNode> c;
			RE::BSModelDB::DBTraits::ArgsType args{};
			const std::string path = std::string("CurseOfAlduin\\fx\\") + a_n + ".nif";
			if (RE::BSModelDB::Demand(path.c_str(), c, args) != RE::BSResource::ErrorCode::kNone || !c) { if (static int told = 0; told++ < 6) logger::warn("sever: no {}", path); return nullptr; }
			return RE::NiPointer<RE::NiAVObject>(static_cast<RE::NiAVObject*>(c->Clone()));
		}
		RE::NiTransform Under(const RE::NiTransform& a_parent, const V3& a_at, const RE::NiMatrix3& a_r, float a_s = 1)
		{
			RE::NiTransform l;
			const auto rt = a_parent.rotate.Transpose();
			const float k = a_parent.scale > 1e-4f ? 1 / a_parent.scale : 1;
			l.rotate = rt * a_r, l.translate = rt * (a_at - a_parent.translate) * k, l.scale = a_s * k;
			return l;
		}
		// the wound closed: a plate of the insides stretched over the open edge (each separate opening its own)
		void Close(const Rim& a_rim, const V3* a_n, RE::NiNode* a_on, const char* a_kind, float a_least)
		{
			if (!a_on || a_rim.p.size() < 5) return;
			std::vector<int> of(a_rim.p.size(), -1);
			int groups = 0;
			for (std::size_t i = 0; i < of.size(); ++i) {
				if (of[i] >= 0) continue;
				std::vector<std::size_t> q{ i };
				of[i] = groups;
				while (!q.empty()) { const auto a = q.back(); q.pop_back(); for (std::size_t j = 0; j < of.size(); ++j) if (of[j] < 0 && a_rim.p[a].GetDistance(a_rim.p[j]) < 7.0f) of[j] = groups, q.push_back(j); }
				if (++groups > 12) return;
			}
			for (int g = 0; g < groups; ++g) {
				V3 c{};
				int n = 0;
				for (std::size_t i = 0; i < of.size(); ++i) if (of[i] == g) c = c + a_rim.p[i], ++n;
				if (n < 5) continue;
				c = c * (1.0f / n);
				const V3 z = Unit(a_n ? *a_n : a_rim.out);
				V3 x = std::abs(z.z) < 0.9f ? Unit(V3{ 0, 0, 1 }.Cross(z)) : V3{ 1, 0, 0 };
				x = Unit(x - z * x.Dot(z));
				V3 y = z.Cross(x);
				float a = 0, b = 0, d = 0;
				for (std::size_t i = 0; i < of.size(); ++i) if (of[i] == g) { const V3 e = a_rim.p[i] - c; const float u = e.Dot(x), v = e.Dot(y); a += u * u, b += v * v, d += u * v; }
				const float th = 0.5f * std::atan2(2 * d, a - b);
				const V3 e1 = x * std::cos(th) + y * std::sin(th), e2 = z.Cross(e1);
				float r1 = 0, r2 = 0;
				for (std::size_t i = 0; i < of.size(); ++i) if (of[i] == g) { const V3 e = a_rim.p[i] - c; r1 = std::max(r1, std::abs(e.Dot(e1))), r2 = std::max(r2, std::abs(e.Dot(e2))); }
				if (r1 < a_least || r2 < a_least * 0.5f || r1 > 90) continue;
				auto cap = Load(a_kind ? a_kind : r1 > 7.5f ? (Rnd(0, 1) < 0.5f ? "gore_belly" : "gore_chest") : r1 > 4.6f ? "gore_neck" : "gore_limb");
				if (!cap) return;
				RE::NiMatrix3 m;
				const float s1 = r1 * 0.103f, s2 = r2 * 0.103f, s3 = (s1 + s2) * 0.5f;
				const V3 cx = e1 * s1, cy = e2 * s2, cz = z * s3;
				const float* col[3]{ &cx.x, &cy.x, &cz.x };
				for (int j = 0; j < 3; ++j) for (int i = 0; i < 3; ++i) m.entry[i][j] = col[j][i];
				cap->local = Under(a_on->world, c - z * 0.15f, m);
				a_on->AttachChild(cap.get(), true);
			}
		}

		std::string Low(const RE::NiAVObject* a_o) { std::string s = a_o && a_o->name.c_str() ? a_o->name.c_str() : ""; std::ranges::transform(s, s.begin(), [](unsigned char c) { return char(std::tolower(c)); }); return s; }
		enum Part { kTrunk, kHead, kArmL, kArmR, kLegL, kLegR };
		Part PartOf(const std::string& n)
		{
			const auto has = [&](const char* s) { return n.find(s) != std::string::npos; };
			const bool left = has(" l ") || has("[l") || has("_l") || has("left"), right = has(" r ") || has("[r") || has("_r") || has("right");
			if (has("head") || has("jaw") || has("brow") || has("horn") || has("hair")) return kHead;
			if (left || right) {
				if (has("upperarm") || has("forearm") || has("hand") || has("finger") || has("thumb") || has("arm")) return left ? kArmL : kArmR;
				if (has("thigh") || has("calf") || has("foot") || has("toe") || has("leg")) return left ? kLegL : kLegR;
			}
			return kTrunk;
		}

		// the creature taken apart by the labels its vertices carry
		bool TakeApart(RE::Actor* a, std::vector<Mesh>& M, int a_pieces, const V3* a_plane, const Due& d, bool a_caps)
		{
			auto* cell = a->GetParentCell();
			auto* ld = cell ? cell->GetRuntimeData().loadedData : nullptr;
			auto* scene = ld && ld->cell3D ? ld->cell3D.get() : nullptr;
			if (!scene) return false;
			struct Made { Mesh* m; RE::NiPointer<RE::NiSkinPartition> body; Rim rim; };
			std::vector<Made> body;
			// everything is made before anything is changed: one mesh it can't share out, and the creature stays whole
			struct Bit { Mesh* m; RE::NiPointer<RE::BSGeometry> g; RE::NiPointer<RE::NiSkinPartition> sp; Rim rim; };
			std::vector<std::vector<Bit>> parts(a_pieces + 1);
			for (auto& m : M) {
				std::vector<std::size_t> of(a_pieces + 1, 0);
				std::size_t whole = 0;
				for (int l : m.lab) if (l > 0 && l <= a_pieces) ++of[l]; else if (l == 0) ++whole;
				if (whole == m.n) continue;
				Made b{ &m };
				std::size_t kept = 0;
				b.body = Share(m, 0, b.rim, kept);
				if (!b.body) { if (static int told = 0; told++ < 8) logger::info("sever: {} can't be shared out ({} vertices, {} bones)", m.g->name.c_str(), m.n, m.bones); return false; }
				body.push_back(std::move(b));
				for (int l = 1; l <= a_pieces; ++l) {
					if (of[l] < 3) continue;
					Bit h{ &m };
					kept = 0;
					h.sp = Share(m, l, h.rim, kept);
					if (!h.sp) return false;
					if (!kept) continue;
					auto* c = static_cast<RE::NiAVObject*>(m.g->Clone());
					h.g.reset(c ? c->AsGeometry() : nullptr);
					auto* ck = SkinOf(h.g.get());
					if (!ck || ck == m.sk || ck->bones == m.sk->bones || !ck->bones || ck->boneWorldTransforms == m.sk->boneWorldTransforms) return false;
					parts[l].push_back(std::move(h));
				}
			}
			if (body.empty()) return false;
			const V3 away = Unit(V3{ d.from.x, d.from.y, 0 });
			for (int l = 1; l <= a_pieces; ++l) {
				if (parts[l].empty()) continue;
				V3 lo{ 1e9f, 1e9f, 1e9f }, hi{ -1e9f, -1e9f, -1e9f }, c{};
				std::size_t n = 0;
				for (auto& h : parts[l]) for (std::uint32_t v = 0; v < h.m->n; ++v) if (h.m->lab[v] == l) {
					const auto& q = h.m->at[v];
					lo = { std::min(lo.x, q.x), std::min(lo.y, q.y), std::min(lo.z, q.z) }, hi = { std::max(hi.x, q.x), std::max(hi.y, q.y), std::max(hi.z, q.z) }, c = c + q, ++n;
				}
				if (!n) continue;
				c = c * (1.0f / n);
				Piece p;
				p.root.reset(RE::NiNode::Create(8));
				if (!p.root) continue;
				p.root->name = "COASevered";
				p.at = c;
				p.root->local = Under(scene->world, c, p.turn);
				scene->AttachChild(p.root.get(), true);
				p.root->world.rotate = p.turn, p.root->world.translate = c, p.root->world.scale = 1;
				for (int i = 0; i < 8; ++i) p.box[i] = V3{ i & 1 ? hi.x : lo.x, i & 2 ? hi.y : lo.y, i & 4 ? hi.z : lo.z } * 0.82f + c * 0.18f - c;
				p.r = std::max(3.0f, (hi - lo).Length() * 0.36f);
				std::unordered_map<RE::NiAVObject*, RE::NiNode*> twin;
				for (auto& h : parts[l]) {
					auto* ck = SkinOf(h.g.get());
					for (std::uint32_t i = 0; i < h.m->bones; ++i) {
						auto* src = h.m->sk->bones[i];
						auto& t = twin[src];
						if (!t) {
							t = RE::NiNode::Create(0);
							t->name = "COASeveredBone";
							t->local = Under(p.root->world, src->world.translate, src->world.rotate, src->world.scale);
							t->world = t->previousWorld = src->world;
							p.bones.emplace_back(t);
							p.root->AttachChild(t, true);
						}
						ck->bones[i] = t;
						ck->boneWorldTransforms[i] = &t->world;
					}
					ck->rootParent = p.root.get();
					ck->skinPartition = h.sp;
					ck->frameID = 0;
					if (h.g->parent) h.g->parent->DetachChild2(h.g.get());
					h.g->local = RE::NiTransform{};
					h.g->GetFlags().reset(RE::NiAVObject::Flag::kHidden);
					h.g->GetFlags().set(RE::NiAVObject::Flag::kAlwaysDraw);
					p.root->AttachChild(h.g.get(), true);
				}
				if (a_caps) { Rim all; for (auto& h : parts[l]) all.p.insert(all.p.end(), h.rim.p.begin(), h.rim.p.end()), all.out = all.out + h.rim.out; const V3 nn = a_plane ? (*a_plane * (all.out.Dot(*a_plane) >= 0 ? 1.0f : -1.0f)) : V3{}; Close(all, a_plane ? &nn : nullptr, p.root.get(), nullptr, 1.2f); }
				// how it leaves: with the blow, off the blade, each piece its own way
				const V3 off = Unit(V3{ c.x - a->GetPositionX(), c.y - a->GetPositionY(), 0.001f });
				switch (d.how) {
				case How::kCut:
					p.v = away * Rnd(70, 120) * d.push + d.sweep * Rnd(50, 110) * d.push + V3{ 0, 0, Rnd(110, 190) };
					p.w = Unit(V3{ -away.y, away.x, 0 } * 1.0f + V3{ 0, 0, Rnd(-0.6f, 0.6f) }) * Rnd(2.0f, 4.5f) * std::clamp(30.0f / p.r, 0.5f, 2.0f);
					break;
				case How::kFrost:
					p.v = off * Rnd(40, 130) + away * Rnd(30, 90) + V3{ 0, 0, Rnd(20, 130) }, p.w = V3{ Rnd(-1, 1), Rnd(-1, 1), Rnd(-1, 1) } * 4.0f, p.wet = false;
					break;
				default:
					p.v = off * Rnd(120, 260) + away * Rnd(60, 160) * d.push + V3{ 0, 0, Rnd(180, 340) }, p.w = V3{ Rnd(-1, 1), Rnd(-1, 1), Rnd(-1, 1) } * 8.0f;
				}
				p.life = std::max(6.0f, Settings::CorpseSeconds());
				if (d.how == How::kFrost) p.life = std::min(p.life, 7.0f);
				RE::NiUpdateData ud;
				p.root->Update(ud);
				g_pieces.push_back(std::move(p));
			}
			for (auto& b : body) b.m->sk->skinPartition = b.body;
			if (a_caps) {
				// (on the body the plate rides the bone nearest the wound)
				Rim all;
				for (auto& b : body) all.p.insert(all.p.end(), b.rim.p.begin(), b.rim.p.end()), all.out = all.out + b.rim.out;
				if (all.p.size() >= 5) {
					V3 c{};
					for (auto& q : all.p) c = c + q * (1.0f / all.p.size());
					RE::NiNode* on = nullptr;
					float best = 1e9f;
					for (auto& b : body) for (std::uint32_t v = 0; v < b.m->n; ++v) if (b.m->lab[v] == 0) if (const float q = b.m->at[v].GetDistance(c); q < best) if (auto* nd = b.m->sk->bones[b.m->lead[v]]->AsNode()) best = q, on = nd;
					const V3 nn = a_plane ? (*a_plane * (all.out.Dot(*a_plane) >= 0 ? 1.0f : -1.0f)) : V3{};
					Close(all, a_plane ? &nn : nullptr, on, nullptr, 1.2f);
				}
			}
			while (g_pieces.size() > kMostPieces) Drop(g_pieces.front()), g_pieces.erase(g_pieces.begin());
			return true;
		}

		void Do(const Due& d)
		{
			auto ap = d.h.get();
			auto* a = ap.get();
			if (!a || !a->Is3DLoaded() || a->IsDisabled() || a->IsDeleted()) return;
			auto* root = a->Get3D(false);
			if (!root || root->GetFlags().any(RE::NiAVObject::Flag::kHidden)) return;
			const V3 mid = Gun::FoeCentre(a);
			std::vector<Mesh> M;
			RE::BSVisit::TraverseScenegraphGeometries(root, [&](RE::BSGeometry* g) { Mesh m; if (M.size() < 24 && Read(g, m, mid)) M.push_back(std::move(m)); return RE::BSVisit::BSVisitControl::kContinue; });
			if (M.empty()) { if (static int told = 0; told++ < 10) logger::info("sever: nothing of {} to cut", a->GetName()); return; }
			V3 lo{ 1e9f, 1e9f, 1e9f }, hi{ -1e9f, -1e9f, -1e9f };
			for (auto& m : M) for (auto& q : m.at) lo = { std::min(lo.x, q.x), std::min(lo.y, q.y), std::min(lo.z, q.z) }, hi = { std::max(hi.x, q.x), std::max(hi.y, q.y), std::max(hi.z, q.z) };
			const float tall = hi.z - lo.z;
			if ((hi - lo).Length() > 900) return;   // (a dragon falls its own way)
			std::vector<std::vector<Part>> part(M.size());
			bool limbs = false;
			for (std::size_t i = 0; i < M.size(); ++i) for (std::uint32_t b = 0; b < M[i].bones; ++b) part[i].push_back(PartOf(Low(M[i].sk->bones[b]))), limbs |= part[i].back() == kArmL;
			auto bone = [&](std::initializer_list<const char*> a_n, V3& o) {
				for (const char* n : a_n) for (auto& m : M) for (std::uint32_t b = 0; b < m.bones; ++b) if (Low(m.sk->bones[b]).find(n) != std::string::npos) { o = m.sk->bones[b]->world.translate; return true; }
				return false;
			};
			V3 neck, waist, hip;
			const bool hasNeck = bone({ "neck", "head" }, neck);
			if (!bone({ "spine1", "spn1", "spine" }, waist)) waist = mid;
			if (!bone({ "pelvis", "com ]", "hips" }, hip)) hip = { mid.x, mid.y, lo.z + tall * 0.45f };
			int  pieces = 0;
			V3   n{};
			bool planar = false, caps = true;
			switch (d.how) {
			case How::kCut:
				{
					// the plane the blade went through: its sweep, and the line from you to it
					const V3 look = Unit(d.from);
					n = d.sweep.Cross(look);
					if (n.Length() < 0.2f) n = { 0, 0, 1 };
					n = Unit(n);
					if (n.z < 0) n = n * -1.0f;
					V3 at = waist + (mid - waist) * 0.3f;
					const bool level = n.z > 0.80f;
					const float roll = Rnd(0, 1);
					if (level && hasNeck && roll < 0.38f) at = neck + V3{ 0, 0, 1.0f };          // the head off
					else if (level && roll < 0.80f) at = waist;                                    // through the middle
					else at = waist + ((hasNeck ? neck : hi) - waist) * Rnd(0.25f, 0.55f);         // shoulder to hip, or straight down through the chest
					const bool head = hasNeck && at.GetDistance(neck) < 2.0f;
					const V3 g = n;
					float down = (hip - at).Dot(g);
					const float body = down >= 0 ? 1.0f : -1.0f;   // (the hips' side stays the body)
					for (std::size_t i = 0; i < M.size(); ++i) {
						auto& m = M[i];
						m.side.resize(m.n);
						for (std::uint32_t v = 0; v < m.n; ++v) {
							float s = (m.at[v] - at).Dot(g) * body;
							const auto pt = part[i][m.lead[v]];
							// (arms hanging past a level cut go whole with the chest they hang from, and nothing but the head goes with the head)
							if (level && !head && (pt == kArmL || pt == kArmR)) s = -60.0f;
							if (head && pt != kHead && Low(m.sk->bones[m.lead[v]]).find("neck") == std::string::npos && s < 0) s = 60.0f;
							m.side[v] = s, m.lab[v] = s < 0 ? 1 : 0;
						}
					}
					pieces = 1, planar = true;
					break;
				}
			case How::kCrush:
				{
					// the head pulped; a great blow takes the top of the chest with it and the arms fly
					if (!hasNeck) return;
					const bool big = d.heavy && limbs && Rnd(0, 1) < 0.45f;
					const float line = big ? neck.z - (neck.z - waist.z) * 0.45f : neck.z;
					for (std::size_t i = 0; i < M.size(); ++i) {
						auto& m = M[i];
						for (std::uint32_t v = 0; v < m.n; ++v) {
							const auto pt = part[i][m.lead[v]];
							const bool nk = Low(m.sk->bones[m.lead[v]]).find("neck") != std::string::npos;
							if (pt == kHead) m.lab[v] = -1;
							else if (big && pt == kArmL) m.lab[v] = 1;
							else if (big && pt == kArmR) m.lab[v] = 2;
							else if ((pt == kTrunk || nk) && m.at[v].z > line + (big ? 5.0f * std::sin(m.at[v].x * 0.6f + m.at[v].y * 0.4f) : 1.5f)) m.lab[v] = -1;
						}
					}
					pieces = big ? 2 : 0;
					break;
				}
			case How::kFrost:
				{
					// frozen through and broken like a jar: every vertex to the nearest of a handful of places spread through the body
					const auto& w = *std::ranges::max_element(M, {}, [](const Mesh& m) { return m.n; });
					std::vector<V3> s{ w.at[w.n / 2] };
					const int k = 7;
					while (static_cast<int>(s.size()) < k) { float best = -1; V3 q{}; for (std::uint32_t v = 0; v < w.n; v += 7) { float e = 1e9f; for (auto& x : s) e = std::min(e, x.GetDistance(w.at[v])); e *= Rnd(0.7f, 1.0f); if (e > best) best = e, q = w.at[v]; } s.push_back(q); }
					for (auto& m : M) for (std::uint32_t v = 0; v < m.n; ++v) { float e = 1e9f; for (int j = 0; j < k; ++j) if (const float q = s[j].GetDistance(m.at[v]); q < e) e = q, m.lab[v] = j + 1; }
					pieces = k;
					break;
				}
			case How::kShock:
			case How::kFire:
				{
					if (!limbs) return;
					// torn off at the joints: the head and one to four limbs
					std::array<bool, 6> off{ false, hasNeck && Rnd(0, 1) < 0.6f, Rnd(0, 1) < 0.7f, Rnd(0, 1) < 0.7f, Rnd(0, 1) < 0.4f, Rnd(0, 1) < 0.4f };
					if (std::ranges::none_of(off, [](bool b) { return b; })) off[kArmR] = true;
					for (std::size_t i = 0; i < M.size(); ++i) for (std::uint32_t v = 0; v < M[i].n; ++v) if (const auto pt = part[i][M[i].lead[v]]; off[pt]) M[i].lab[v] = pt;
					pieces = 5;
					break;
				}
			case How::kAcid: g_melt.push_back({ d.h }); return;
			}
			std::size_t moved = 0;
			for (auto& m : M) for (int l : m.lab) moved += l != 0;
			if (moved < 20) { logger::info("sever: the blade missed {}", a->GetName()); return; }
			if (!TakeApart(a, M, pieces, planar ? &n : nullptr, d, caps)) return;
			const V3 wound = planar ? waist : d.how == How::kCrush ? neck : mid;
			switch (d.how) {
			case How::kCut: Gun::Sfx(gen::Sound::sx_limb_cut, &wound, 1.0f); break;
			case How::kCrush: Gun::Sfx(gen::Sound::sx_limb_smash, &wound, 1.0f); Gun::PsysFxAt("CurseOfAlduin\\fx\\hv_bone_puff.nif", neck, 0.45f, 0, 1.6f); break;
			case How::kFrost: Gun::Sfx(gen::Sound::sx_limb_shatter, &wound, 1.0f); Gun::PsysFxAt("CurseOfAlduin\\fx\\ice_shatter.nif", mid, 1.0f, 0, 2.0f); break;
			case How::kShock: Gun::Sfx(gen::Sound::sx_limb_tear, &wound, 1.0f); Gun::PsysFxAt("CurseOfAlduin\\fx\\chain_spark.nif", mid, 1.2f, 0, 1.5f); break;
			default: Gun::Sfx(gen::Sound::sx_limb_blast, &wound, 1.0f); break;
			}
			if (d.how != How::kFrost) Gun::PsysFxAt("CurseOfAlduin\\fx\\pz_blood_spray.nif", wound, d.how == How::kCut ? 0.9f : 1.2f, 0, 2.0f, d.how == How::kCut && d.sweep.Length() > 0.1f ? Unit(d.sweep + V3{ 0, 0, 0.35f }) : V3{ 0, 0, 1 });
			logger::info("sever: {} {} ({} meshes, {} pieces)", a->GetName(), kHow[static_cast<int>(d.how)], M.size(), pieces);
		}

		// a piece in the air and on the ground: eight corners against the floor under it
		void Fall(Piece& p, float a_dt)
		{
			p.look -= a_dt;
			if (p.look <= 0) { p.look = p.asleep ? 1.0f : 0.12f; V3 g; p.floor = Gun::FloorUnder(p.at + V3{ 0, 0, 20 }, 1200.0f, g) ? g.z : p.floor; }
			if (p.asleep) return;
			const int   k = std::clamp(static_cast<int>(a_dt / 0.006f) + 1, 1, 8);
			const float h = a_dt / k, I = 0.42f * p.r * p.r;
			for (int s = 0; s < k; ++s) {
				p.v.z -= kGrav * h;
				p.at = p.at + p.v * h;
				if (const float w = p.w.Length(); w > 1e-3f) p.turn = About(p.w, w * h) * p.turn;
				float deep = 0;
				int   down = 0;
				for (auto& b : p.box) {
					const V3 r = p.turn * b;
					const float z = p.at.z + r.z - p.floor;
					if (z >= 0) continue;
					++down, deep = std::max(deep, -z);
					const V3 u = p.v + p.w.Cross(r);
					if (u.z < 0) {
						const V3 rn = r.Cross(V3{ 0, 0, 1 });
						const float j = -(1 + (u.z < -90 ? 0.22f : 0.0f)) * u.z / (1 + rn.Dot(rn) / I) * 0.5f;
						V3 f{ 0, 0, j };
						const float side = std::hypot(u.x, u.y);
						if (side > 1) { const float q = std::min(0.65f * j, side * 0.5f); f.x = -u.x / side * q, f.y = -u.y / side * q; }
						p.v = p.v + f, p.w = p.w + r.Cross(f) * (1 / I);
						if (!p.landed && u.z < -110) p.landed = true, Gun::Sfx(gen::Sound::sx_limb_land, &p.at, std::clamp(p.r / 26.0f, 0.35f, 1.0f), 0.05f);
					}
				}
				if (down) p.at.z += deep * 0.5f, p.w = p.w * std::exp(-h * 5.0f), p.v = p.v * std::exp(-h * 2.4f);
			}
			p.still = p.landed && p.v.Length() < 14 && p.w.Length() < 0.5f ? p.still + a_dt : 0;
			if (p.still > 0.4f) p.asleep = true;
			if (!std::isfinite(p.at.x + p.at.y + p.at.z + p.turn.entry[0][0])) p.t = p.life + 9;
		}
		void Show(Piece& p)
		{
			auto* up = p.root->parent;
			if (!up) return;
			p.root->local = Under(up->world, p.at, p.turn);
			RE::NiUpdateData ud;
			p.root->Update(ud);
		}
		// eaten away: the mesh goes in holes that open wider, from the outside of its own noise in
		void Eat(Melt& a, float a_dt)
		{
			constexpr int kSteps = 9;
			a.t += a_dt;
			auto ap = a.h.get();
			auto* act = ap.get();
			if (!act || !act->Is3DLoaded() || act->IsDisabled()) { a.step = kSteps; return; }
			if (a.t < 0.45f + a.step * 0.24f) return;
			const V3 mid = Gun::FoeCentre(act);
			if (a.step == 0) { Gun::Sfx(gen::Sound::sx_acid_break, &mid, 1.0f); Gun::GorePool("acid_pool", act->GetPosition(), 7.0f, 1.0f); }
			if (a.step % 2 == 0) Gun::PsysFxAt("CurseOfAlduin\\fx\\acid_burst.nif", mid, 0.4f, 0, 1.4f);
			++a.step;
			const float gone = static_cast<float>(a.step) / kSteps;
			auto* root = act->Get3D(false);
			if (!root) return;
			std::vector<Mesh> M;
			RE::BSVisit::TraverseScenegraphGeometries(root, [&](RE::BSGeometry* g) { Mesh m; if (M.size() < 12 && Read(g, m, mid)) M.push_back(std::move(m)); return RE::BSVisit::BSVisitControl::kContinue; });
			for (auto& m : M) {
				// (its own resting shape makes the pattern, so the holes stay where they opened as the body falls)
				const auto* raw = m.sk->skinPartition->partitions[0].buffData->rawVertexData;
				for (std::uint32_t v = 0; v < m.n; ++v) {
					const auto* q = reinterpret_cast<const float*>(raw + v * m.stride);
					const V3 p = m.dyn ? V3{ static_cast<float>(v % 97), static_cast<float>(v % 53), 0 } : V3{ q[0], q[1], q[2] };
					const float f = 0.5f + 0.22f * std::sin(p.x * 0.42f + 1.7f * std::sin(p.z * 0.23f)) + 0.18f * std::sin(p.y * 0.55f + p.z * 0.37f + 2.1f) + 0.10f * std::sin(p.x * 1.3f - p.z * 1.1f);
					m.lab[v] = f < gone * 1.05f ? -1 : 0;
				}
				Rim r;
				std::size_t kept = 0;
				m.dyn = true;   // (only holes: no edge drawn back)
				if (auto sp = Share(m, 0, r, kept)) m.sk->skinPartition = sp; else { a.step = kSteps; return; }
			}
		}
	}

	namespace { bool IsSickle(RE::TESObjectWEAP* a_w) { return std::string_view(a_w->GetName()).find("Sickle") != std::string_view::npos; } }   // (swung as a mace; it cuts)
	void OnDeath(RE::Actor* a_dead)
	{
		auto* p = RE::PlayerCharacter::GetSingleton();
		if (!a_dead || !p || g_due.size() > 24 || !Settings::Dismember()) return;
		RE::FormID src = 0;
		bool power = false;
		if (!Classes::LastBlow(a_dead->GetFormID(), src, power, 1.5f)) return;
		auto* f = RE::TESForm::LookupByID(src);
		const V3 mid = Gun::FoeCentre(a_dead);
		Due d{ a_dead->GetHandle(), 0.03f, How::kCut, false, mid - (p->GetPosition() + V3{ 0, 0, 90 }), {}, 1.0f };
		const auto on = Gun::DebuffsOf(a_dead->GetFormID());
		const auto has = [&](Gun::DebuffKind k) { return (on >> static_cast<int>(k)) & 1u; };
		auto* w = f ? f->As<RE::TESObjectWEAP>() : nullptr;
		using T = RE::WEAPON_TYPE;
		const auto type = w ? w->GetWeaponType() : T::kHandToHandMelee;
		const bool close = d.from.Length() < 330;
		bool ok = false;
		if (has(Gun::kDebuffFrozen)) d.how = How::kFrost, ok = true;
		else if (w && close && type != T::kBow && type != T::kCrossbow && type != T::kStaff) {
			d.heavy = type == T::kTwoHandSword || type == T::kTwoHandAxe;
			const bool blunt = type == T::kOneHandMace || type == T::kHandToHandMelee || w->HasKeywordString("WeapTypeWarhammer") || w->HasKeywordString("WeapTypeMace");
			d.how = blunt && !IsSickle(w) ? How::kCrush : How::kCut, d.push = (d.heavy ? 1.5f : 1.0f) * (power ? 1.35f : 1.0f), ok = true;
			d.heavy |= power && blunt;
		} else if (auto* m = f ? f->As<RE::MagicItem>() : nullptr) {
			std::string nm = m->GetName();
			std::ranges::transform(nm, nm.begin(), [](unsigned char c) { return char(std::tolower(c)); });
			const auto in = [&](const char* s) { return nm.find(s) != std::string::npos; };
			auto* e = m->GetCostliestEffectItem();
			const auto rv = e && e->baseEffect ? e->baseEffect->data.resistVariable : RE::ActorValue::kNone;
			ok = true;
			if (rv == RE::ActorValue::kResistFrost || in("ice") || in("frost")) d.how = How::kFrost;
			else if (rv == RE::ActorValue::kResistShock || in("lightning") || in("arcane") || in("void")) d.how = How::kShock;
			else if (rv == RE::ActorValue::kPoisonResist || in("acid") || in("poison")) d.how = How::kAcid;
			else if (rv == RE::ActorValue::kResistFire || in("fire") || in("sun") || in("overcharge")) d.how = How::kFire;
			else ok = false;
		}
		// an ability of the weapon's own, from farther off than its reach: what lies on the dead says what killed it
		if (!ok) {
			ok = true;
			if (has(Gun::kDebuffAcid) || has(Gun::kDebuffPoison)) d.how = How::kAcid;
			else if (has(Gun::kDebuffShock)) d.how = How::kShock;
			else if (has(Gun::kDebuffFrost)) d.how = How::kFrost;
			else if (has(Gun::kDebuffFire) || has(Gun::kDebuffGold) || has(Gun::kDebuffShadow)) d.how = How::kFire;
			else if (w && w->GetWeaponType() != T::kBow && w->GetWeaponType() != T::kCrossbow) d.how = How::kCut;
			else return;
		}
		if (Rnd(0, 1) >= (d.heavy ? 0.8f : 0.5f)) return;
		// (a few at once is plenty: a blast that fells twenty would stop the game while it cut them all up)
		if (std::ranges::count_if(g_due, [](const Due& x) { return x.t > 0; }) >= 6) return;
		d.sweep = Gun::SweepDir(Unit(d.from));
		if (d.how == How::kCut) { const V3 l = Unit(d.from); d.sweep = About(l, Rnd(-0.12f, 0.12f)) * d.sweep; }
		d.t += 0.03f * static_cast<float>(g_due.size());
		g_due.push_back(d);
	}
	void Tick(float a_dt)
	{
		for (auto& d : g_due) d.t -= a_dt;
		if (!g_due.empty() && g_due.front().t <= 0) { const auto d = g_due.front(); g_due.pop_front(); Do(d); }   // (never two in one frame)
		for (auto& m : g_melt) Eat(m, a_dt);
		std::erase_if(g_melt, [](const Melt& m) { return m.step >= 9; });
		auto* p = RE::PlayerCharacter::GetSingleton();
		for (auto& s : g_pieces) {
			s.t += a_dt;
			if (!s.root || !s.root->parent || (p && s.at.GetDistance(p->GetPosition()) > 9000)) { s.t = 1e9f; continue; }
			const bool was = s.asleep;
			Fall(s, std::min(a_dt, 0.05f));
			if (s.landed && s.wet && s.asleep && !was) Gun::GorePool("pz_blood_pool", s.at, std::max(1.0f, s.life - s.t - 0.6f), std::clamp(s.r / 40.0f, 0.18f, 0.6f));
			if (s.t > s.life - 0.8f) s.at.z -= a_dt * s.r * 1.6f;   // (it goes into the ground as the body crumbles)
			if (!was || s.t > s.life - 0.8f) Show(s);
		}
		for (auto& s : g_pieces) if (s.t > s.life) Drop(s);
		std::erase_if(g_pieces, [](const Piece& s) { return s.t > s.life; });
	}
	void Clear() { for (auto& s : g_pieces) Drop(s); g_pieces.clear(), g_due.clear(), g_melt.clear(); }
}
