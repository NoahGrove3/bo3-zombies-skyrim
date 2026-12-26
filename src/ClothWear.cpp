#include "CurseOfAlduin.h"

#include "CapeSet.h"
#include "ClothFit.h"
#include "ClothSets.h"

// (Noah, Dec 24: "Build our own cloth movement like the capes robes and any hanging clothing parts" - FSMP goes) the class sets' capes, robes, shrouds and
// cuffs moved by our own cloth (ClothSim.h). The set is worn as Skyrim wears any armour (its plain mesh); here the plain hanging parts are put out and the same
// parts from the set's cloth mesh hung in their place, their body bones the wearer's own, their cloth bones ours, moved each frame after the animation. (Dec 25, 13:34,
// his "Yes the cloth physics are perfect") the only cloth now: FSMP is out of the mod and out of his game.
namespace coa::ClothWear
{
	namespace
	{
		using Cloth::M;
		using Cloth::V;
		struct Worn
		{
			RE::NiPointer<RE::NiAVObject>              part;      // the armour as Skyrim hung it
			RE::NiPointer<RE::NiAVObject>              ours;      // the cloth mesh, our copy
			std::vector<RE::NiPointer<RE::NiAVObject>> shapes;    // its hanging parts, on the wearer
			std::vector<RE::NiPointer<RE::NiNode>>     node;      // its cloth bones (held by nothing in the scene: their places are ours)
			std::vector<RE::NiTransform>               nodeBind, kinBind;   // (bone -> the standing pose, and the other way)
			std::vector<RE::NiAVObject*>               kin;       // the body's bones that carry it
			std::vector<M>                             kinM;
			Cloth::Sim                                 sim;
			const Cloth::Set*                          set = nullptr;
			RE::NiPoint3                               origin{};
			bool                                       first = true;
		};
		Worn g_w;

		void Drop()
		{
			for (auto& s : g_w.shapes) if (s && s->parent) s->parent->DetachChild2(s.get());
			g_w = Worn{};
		}

		const Cloth::Set* SetOf(std::string a_model)
		{
			std::ranges::transform(a_model, a_model.begin(), [](unsigned char c) { return char(c == '/' ? '\\' : std::tolower(c)); });
			if (a_model.find("curseofalduin\\armour\\") == std::string::npos || a_model.find("\\cuirass_") == std::string::npos || a_model.find("_gnd") != std::string::npos) return nullptr;
			for (const auto* s : { &Cloth::kDoom, &Cloth::kMage, &Cloth::kNecro, &Cloth::kAlch }) if (a_model.find("\\" + s->dir + "\\") != std::string::npos) return s;
			return nullptr;
		}

		// "Cloak", or "CloakB" (a part cut in two for Skyrim's 80 bones)
		bool InGroup(const Cloth::Set& a_s, std::string_view a_n)
		{
			for (const auto& g : a_s.groups) if (a_n.starts_with(g) && a_n.substr(g.size()).find_first_not_of('B') == std::string_view::npos) return true;
			return false;
		}

		RE::NiSkinInstance* SkinOf(RE::BSGeometry* a_g) { return a_g ? a_g->GetGeometryRuntimeData().skinInstance.get() : nullptr; }

		bool Hang(RE::Actor* a_a, RE::NiAVObject* a_root, RE::NiAVObject* a_part, const Cloth::Set& a_set, std::string a_model)
		{
			const auto cut = a_model.find_last_of("\\/");
			if (cut == std::string::npos) return false;
			std::string file = a_model.substr(cut + 1);
			// (the two weights are two files; the nearer one)
			if (const auto us = file.rfind("_1.nif"); us != std::string::npos) if (auto* b = a_a->GetActorBase(); b && b->GetWeight() < 50.0f) file.replace(us, 6, "_0.nif");
			const std::string path = a_model.substr(0, cut) + "\\cloth\\" + file;
			RE::NiPointer<RE::NiNode> c;
			RE::BSModelDB::DBTraits::ArgsType args{};
			if (RE::BSModelDB::Demand(path.c_str(), c, args) != RE::BSResource::ErrorCode::kNone || !c) { logger::info("cloth: no mesh {}", path); return false; }
			auto* copy = c->Clone();
			if (!copy) return false;
			g_w.ours.reset(static_cast<RE::NiAVObject*>(copy));
			g_w.set = &a_set;
			// every bone's bind, off whichever part holds it
			std::map<std::string, RE::NiTransform, std::less<>> bind;
			std::map<std::string, RE::NiAVObject*, std::less<>> its;
			std::vector<RE::BSGeometry*> hang;
			RE::BSVisit::TraverseScenegraphGeometries(g_w.ours.get(), [&](RE::BSGeometry* g) {
				auto* sk = SkinOf(g);
				if (!sk || !sk->skinData || !sk->bones) return RE::BSVisit::BSVisitControl::kContinue;
				for (std::uint32_t i = 0; i < sk->skinData->GetBoneCount(); ++i) if (auto* b = sk->bones[i]) { bind.try_emplace(b->name.c_str(), sk->skinData->GetBoneDataSkinToBone(i)); its.try_emplace(b->name.c_str(), b); }
				if (InGroup(a_set, g->name.c_str())) hang.push_back(g);
				return RE::BSVisit::BSVisitControl::kContinue;
			});
			if (hang.empty()) return false;
			auto& w = g_w;
			for (const auto& n : a_set.kin) {
				auto* b = a_root->GetObjectByName(n);
				const auto it = bind.find(n);
				if (!b || it == bind.end()) { logger::info("cloth: no bone {} for {}", n, a_set.dir); return false; }
				w.kin.push_back(b), w.kinBind.push_back(it->second);
			}
			w.kinM.resize(w.kin.size());
			std::map<RE::NiAVObject*, int> mine;
			for (const auto& n : a_set.names) {
				auto* b = its.contains(n) ? its[n]->AsNode() : nullptr;
				if (!b) { w.node.push_back(nullptr), w.nodeBind.push_back({}); continue; }
				RE::NiPointer<RE::NiNode> held(b);
				w.node.push_back(held), w.nodeBind.push_back(bind[n].Invert());
				mine[b] = 1;
			}
			// (out of the copy's own tree, so nothing but us places them)
			for (auto& b : w.node) if (b && b->parent) b->parent->DetachChild2(b.get());
			auto* under = a_part->AsNode() ? a_part->AsNode() : a_part->parent;
			if (!under) return false;
			// all of a part's bones must be known before anything on the body changes
			for (auto* g : hang) {
				auto* sk = SkinOf(g);
				for (std::uint32_t i = 0; i < sk->skinData->GetBoneCount(); ++i) if (auto* b = sk->bones[i]; !b || (!mine.contains(b) && !a_root->GetObjectByName(b->name))) { logger::info("cloth: a bone of {} isn't on the body", g->name.c_str()); return false; }
			}
			RE::NiAVObject* skinRoot = a_root;
			std::vector<RE::BSGeometry*> plain;
			RE::BSVisit::TraverseScenegraphGeometries(a_part, [&](RE::BSGeometry* g) { if (InGroup(a_set, g->name.c_str())) plain.push_back(g); if (auto* sk = SkinOf(g); sk && sk->rootParent) skinRoot = sk->rootParent; return RE::BSVisit::BSVisitControl::kContinue; });
			for (auto* g : hang) {
				auto* sk = SkinOf(g);
				for (std::uint32_t i = 0; i < sk->skinData->GetBoneCount(); ++i) {
					auto* b = sk->bones[i];
					if (!mine.contains(b)) b = a_root->GetObjectByName(b->name);
					sk->bones[i] = b;
					if (sk->boneWorldTransforms) sk->boneWorldTransforms[i] = &b->world;
				}
				sk->rootParent = skinRoot;
				RE::NiPointer<RE::NiAVObject> keep(g);
				if (g->parent) g->parent->DetachChild2(g);
				w.shapes.push_back(keep);
			}
			w.sim.bone = a_set.bone, w.sim.link = a_set.link, w.sim.ball = a_set.ball;
			w.sim.Build(int(w.kin.size()));
			for (auto& s : w.shapes) under->AttachChild(s.get(), true);
			for (auto* g : plain) g->SetAppCulled(true);
			logger::info("cloth: {} on our own cloth ({} bones, {} parts, {} plain ones put out)", a_set.dir, a_set.bone.size(), w.shapes.size(), plain.size());
			return true;
		}

		// a bone's place times its bind, the wearer's size taken out: the cloth is reckoned at the size it was cut
		M Move(const RE::NiTransform& a_t, const RE::NiPoint3& a_o, float a_k)
		{
			const auto& r = a_t.rotate.entry;
			const float s = a_t.scale / a_k;
			return { { r[0][0] * s, r[0][1] * s, r[0][2] * s }, { r[1][0] * s, r[1][1] * s, r[1][2] * s }, { r[2][0] * s, r[2][1] * s, r[2][2] * s }, { (a_t.translate.x - a_o.x) / a_k, (a_t.translate.y - a_o.y) / a_k, (a_t.translate.z - a_o.z) / a_k } };
		}
	}

	namespace
	{
		// ---- the Dragonborn Cloak (Dec 25, 6:24 PM: "just make sure in game it has real physics over any armor the player has on or no armor it just needs to look real and high quality") ----
		// one mesh for everyone (tools/cloakgame.py), hung on the body itself and not on any armour: as it is put on, and again whenever what is worn under it changes, the points of what
		// is worn are read in the standing pose and the cloth is cut to stand clear of them (ClothFit.h); then it is our own cloth like the sets' capes.
		struct Cape
		{
			RE::NiPointer<RE::NiAVObject>              root, ours;
			std::vector<RE::NiPointer<RE::NiAVObject>> shapes;
			std::vector<RE::NiPointer<RE::NiNode>>     node;
			std::vector<V>                             off;       // how far each point was let out
			std::vector<RE::NiAVObject*>               kin;
			std::vector<RE::NiTransform>               kinRest;   // (each carrying bone in the standing pose)
			std::vector<M>                             kinM;
			Cloth::Sim                                 sim;
			RE::NiPoint3                               origin{};
			std::size_t                                worn = 0;  // what was under it when it was cut
			bool                                       first = true;
		};
		Cape        g_c;
		std::size_t g_cNext = 0;
		float       g_cWait = 0, g_cRest = 0;
		constexpr int kPins = Cloth::kCapeCols;                   // (the collar's row)

		void CapeDown()
		{
			for (auto& s : g_c.shapes) if (s && s->parent) s->parent->DetachChild2(s.get());
			g_c = Cape{};
		}
		// a set's own cloak gives way to this one while it is worn (two cannot lie on the same shoulders)
		void SetCloak(bool a_show) { for (auto& s : g_w.shapes) if (s && std::string_view(s->name.c_str()).starts_with("Cloak") && s->GetFlags().any(RE::NiAVObject::Flag::kHidden) == a_show) s->SetAppCulled(!a_show); }

		std::size_t WornNow(RE::Actor* a_a)
		{
			std::size_t h = 17;
			if (auto& bip = a_a->GetBiped(false)) for (int i = 0; i < 32; ++i) h = h * 1000003u ^ reinterpret_cast<std::size_t>(bip->objects[i].partClone.get());
			return h;
		}
		float HalfOf(std::uint16_t h)
		{
			const int e = (h >> 10) & 31; const float m = float(h & 1023), v = e ? std::ldexp(1024.0f + m, e - 25) : std::ldexp(m, -24);
			return h & 0x8000 ? -v : v;
		}
		RE::NiPoint3 Pt(const V& v) { return { v.x, v.y, v.z }; }

		// every few points of whatever is worn and of the skin, in the standing pose
		std::vector<Cloth::Skin> Under(RE::NiAVObject* a_root)
		{
			std::vector<Cloth::Skin> out;
			int                      read = 0, left = 0;
			RE::BSVisit::TraverseScenegraphGeometries(a_root, [&](RE::BSGeometry* g) {
				auto on = RE::BSVisit::BSVisitControl::kContinue;
				auto* sk = SkinOf(g);
				if (!sk || !sk->skinData || !sk->skinPartition || !sk->bones || g->AsDynamicTriShape() || g->GetFlags().any(RE::NiAVObject::Flag::kHidden)) return on;
				for (auto& s : g_w.shapes) if (s.get() == g) return on;                                 // (a set's own cloth moves by itself)
				auto* sp = sk->skinPartition.get();
				using Vx = RE::BSGraphics::Vertex;
				if (!sp->numPartitions || sp->numPartitions > 64 || !sp->partitions.data()) return on;
				auto* b0 = sp->partitions[0].buffData;
				if (!b0 || !b0->rawVertexData || !b0->vertexBuffer || !b0->vertexDesc.HasFlag(Vx::VF_SKINNED)) return on;
				const std::uint32_t n = sp->vertexCount, bones = sk->skinData->GetBoneCount(), at = b0->vertexDesc.GetAttributeOffset(Vx::VA_SKINNING);
				if (!n || n > 65535 || !bones || bones > 255) return on;
				D3D11_BUFFER_DESC bd{};
				reinterpret_cast<ID3D11Buffer*>(b0->vertexBuffer)->GetDesc(&bd);
				const std::uint32_t stride = bd.ByteWidth / n;
				if (bd.ByteWidth % n || stride < at + 12 || stride > 128) { ++left; return on; }
				// which of the bones that carry the cloak each of its bones is; what the head carries (hair, a helmet) is above it
				std::vector<int> as(bones, -1);
				RE::NiTransform  to;                    // (the mesh's own space to the standing pose: the bare body's lies 120 units lower than any armour's)
				bool             known = false;
				for (std::uint32_t i = 0; i < bones; ++i) {
					if (!sk->bones[i]) return on;
					const std::string_view nm = sk->bones[i]->name.c_str();
					if (nm.find("Head") != std::string_view::npos) { as[i] = -2; continue; }
					for (std::size_t k = 0; k < g_c.kin.size(); ++k) {
						if (g_c.kin[k] == sk->bones[i]) { as[i] = int(k); if (!known) to = g_c.kinRest[k] * sk->skinData->GetBoneDataSkinToBone(i), known = true; }
						// (an arm's skin is mostly carried by its twist bones)
						else if (const std::string_view kn = Cloth::kCape.kin[k]; nm.size() > 6 && kn.size() > 6 && nm.substr(0, 6) == kn.substr(0, 6) && ((nm.find("UpperarmTwist") != nm.npos && kn.find("UpperArm") != kn.npos) || (nm.find("ForearmTwist") != nm.npos && kn.find("Forearm") != kn.npos))) as[i] = int(k);
					}
				}
				if (!known) return on;                  // (hair, a tail, a thing hung on one other bone)
				std::vector<Cloth::Skin> here;
				const std::uint32_t step = std::max(1u, n / 1500u);
				for (std::uint32_t v = 0; v < n; v += step) {
					const auto* p = b0->rawVertexData + v * stride;
					const auto* q = reinterpret_cast<const float*>(p);
					const auto* w = reinterpret_cast<const std::uint16_t*>(p + at);
					int lead = 0; float best = -1;
					for (int k = 0; k < 4; ++k) if (const float x = HalfOf(w[k]); x > best) best = x, lead = (p + at)[8 + k];
					if (lead >= int(bones) || !(best > 0.05f && best < 1.5f)) { ++left; return on; }
					if (as[lead] == -2) continue;
					const RE::NiPoint3 r = to * RE::NiPoint3{ q[0], q[1], q[2] };
					if (!std::isfinite(r.x + r.y + r.z) || std::abs(r.x) > 90 || std::abs(r.y) > 90 || r.z < -30 || r.z > 170) { ++left; return on; }   // (read wrongly: none of it)
					here.push_back({ { r.x, r.y, r.z }, as[lead] });
				}
				out.insert(out.end(), here.begin(), here.end()), ++read;
				return on;
			});
			logger::info("cloak: {} pieces under it measured ({} points), {} left out", read, out.size(), left);
			return out;
		}

		bool CapeUp(RE::NiAVObject* a_root)
		{
			auto* under = a_root->AsNode();
			if (!under) return false;
			RE::NiPointer<RE::NiNode> c;
			RE::BSModelDB::DBTraits::ArgsType args{};
			if (RE::BSModelDB::Demand("CurseOfAlduin\\items\\cloak_worn.nif", c, args) != RE::BSResource::ErrorCode::kNone || !c) { logger::info("cloak: no mesh"); return false; }
			auto* copy = c->Clone();
			if (!copy) return false;
			auto&       w = g_c;
			const auto& set = Cloth::kCape;
			w.ours.reset(static_cast<RE::NiAVObject*>(copy));
			for (std::size_t k = 0; k < set.kin.size(); ++k) {
				auto* b = a_root->GetObjectByName(set.kin[k]);
				if (!b) { logger::info("cloak: no bone {}", set.kin[k]); return false; }
				RE::NiTransform t; const auto* q = Cloth::kCapeKin[k];
				for (int i = 0; i < 3; ++i) for (int j = 0; j < 3; ++j) t.rotate.entry[i][j] = q[i * 3 + j];
				t.translate = { q[9], q[10], q[11] }, t.scale = 1.0f;
				w.kin.push_back(b), w.kinRest.push_back(t);
			}
			w.kinM.resize(w.kin.size());
			std::vector<RE::BSGeometry*> hang;
			RE::NiAVObject*              skinRoot = a_root;
			RE::BSVisit::TraverseScenegraphGeometries(a_root, [&](RE::BSGeometry* g) { if (auto* sk = SkinOf(g); sk && sk->rootParent) { skinRoot = sk->rootParent; return RE::BSVisit::BSVisitControl::kStop; } return RE::BSVisit::BSVisitControl::kContinue; });
			RE::BSVisit::TraverseScenegraphGeometries(w.ours.get(), [&](RE::BSGeometry* g) { if (auto* sk = SkinOf(g); sk && sk->skinData && sk->bones) hang.push_back(g); return RE::BSVisit::BSVisitControl::kContinue; });
			if (hang.empty()) return false;
			for (const auto& n : set.names) {
				auto* b = w.ours->GetObjectByName(n);
				RE::NiPointer<RE::NiNode> held(b ? b->AsNode() : nullptr);
				if (!held) { logger::info("cloak: its mesh has no {}", n); return false; }
				w.node.push_back(held);
			}
			for (auto& b : w.node) if (b->parent) b->parent->DetachChild2(b.get());
			for (auto* g : hang) {
				auto* sk = SkinOf(g);
				for (std::uint32_t i = 0; i < sk->skinData->GetBoneCount(); ++i) if (sk->bones[i] && sk->boneWorldTransforms) sk->boneWorldTransforms[i] = &sk->bones[i]->world;
				sk->rootParent = skinRoot;
				RE::NiPointer<RE::NiAVObject> keep(g);
				if (g->parent) g->parent->DetachChild2(g);
				w.shapes.push_back(keep);
			}
			// cut to what is worn
			auto       ball = set.ball;
			const auto under_it = Under(a_root);
			w.off = Cloth::Fit(Cloth::kCapeAt, kPins, under_it, ball, Cloth::kCapeBare);
			w.off.push_back((w.off[0] + w.off[kPins - 1]) * 0.5f);     // (the clasp comes out with the two edges it holds)
			w.sim.bone = set.bone, w.sim.link = set.link, w.sim.ball = ball;
			for (std::size_t i = 0; i < w.sim.bone.size(); ++i) w.sim.bone[i].rest = w.sim.bone[i].rest + w.off[i + kPins];
			for (auto& b : w.sim.ball) b.r += 0.0f;
			w.sim.Build(int(w.kin.size()));
			w.sim.Guard(Cloth::kCapeTrunk);
			std::vector<char> arm;
			for (const auto& k : set.kin) arm.push_back(std::string_view(k).find("Forearm") != std::string_view::npos || std::string_view(k).find("Hand") != std::string_view::npos);
			w.sim.worn = Cloth::Outer(under_it, ball, arm);
			for (auto& s : w.shapes) under->AttachChild(s.get(), true);
			w.root.reset(a_root);
			float most = 0; for (auto& o : w.off) most = std::max(most, Cloth::len(o));
			logger::info("cloak: hung on the body, let out up to {:.1f} units", most);
			return true;
		}

		void CapeTick(RE::Actor* a_a, float a_dt)
		{
			auto* root = Gun::CloakWorn() ? a_a->Get3D(false) : nullptr;
			if (!root) { if (g_c.root) SetCloak(true), CapeDown(); g_cWait = 0; return; }
			// (put on, or something under it changed: cut afresh once the change has settled)
			if (const auto now = WornNow(a_a); !g_c.root || g_c.root.get() != root || now != g_c.worn) {
				if (g_c.root && g_c.root.get() != root) CapeDown();
				if (now != g_cNext) g_cNext = now, g_cWait = 0;
				if ((g_cWait += a_dt) >= 0.35f && (g_cRest -= a_dt) <= 0) {
					CapeDown();
					if (!CapeUp(root)) { CapeDown(); g_cRest = 10.0f; return; }   // (its mesh missing: not asked for every frame)
					g_c.worn = now;
				}
			}
			auto& w = g_c;
			if (!w.root) return;
			SetCloak(false);
			if (a_a->IsPlayerRef() && RE::PlayerCamera::GetSingleton() && RE::PlayerCamera::GetSingleton()->IsInFirstPerson()) { w.first = true; return; }
			const float k = std::clamp(root->world.scale, 0.2f, 5.0f);
			const auto  at = root->world.translate;
			if (w.first) w.origin = at, w.sim.Reset();
			if (at.GetDistance(w.origin) > 3000.0f) { const auto d = w.origin - at; w.sim.Shift({ d.x / k, d.y / k, d.z / k }); w.origin = at; }
			for (std::size_t i = 0; i < w.kin.size(); ++i) w.kinM[i] = Move(w.kin[i]->world * w.kinRest[i].Invert(), w.origin, k);
			V wind{};
			if (auto* sky = RE::Sky::GetSingleton(); sky && a_a->GetParentCell() && !a_a->GetParentCell()->IsInteriorCell()) {
				const float s = std::clamp(sky->windSpeed, 0.0f, 1.0f) * 55.0f;
				wind = { std::sin(sky->windAngle) * s, std::cos(sky->windAngle) * s, 0.0f };
			}
			w.sim.floor = (a_a->GetPositionZ() - w.origin.z) / k;
			// (weapons or spells out: its open front is thrown back behind the arms)
			const bool drawn = a_a->AsActorState()->IsWeaponDrawn();
			w.sim.sweep = std::clamp(w.sim.sweep + (drawn ? a_dt : -a_dt) / 0.5f, 0.0f, 1.0f);
			if (w.first) for (int i = 0; i < 40; ++i) w.sim.Step(1 / 60.0f, w.kinM.data(), wind);
			w.first = false;
			w.sim.Step(a_dt, w.kinM.data(), wind);
			for (std::size_t i = 0; i < w.node.size(); ++i) {
				const bool  held = i < kPins || i + 1 == w.node.size();
				const auto& m = held ? w.kinM[0] : w.sim.out[i - kPins];      // (the first carrying bone is the upper back)
				const V     rest = i + 1 == w.node.size() ? V{ Cloth::kCapeClasp[0], Cloth::kCapeClasp[1], Cloth::kCapeClasp[2] } : Cloth::kCapeAt[i];
				if (!std::isfinite(m.t.x + m.t.y + m.t.z + m.a.x + m.b.y + m.c.z)) { w.first = true; continue; }
				RE::NiTransform t;
				const V*        row[3] = { &m.a, &m.b, &m.c };
				for (int r = 0; r < 3; ++r) t.rotate.entry[r][0] = row[r]->x, t.rotate.entry[r][1] = row[r]->y, t.rotate.entry[r][2] = row[r]->z;
				t.translate = Pt(m.at(rest + w.off[i])) * k + w.origin;
				t.scale = k;
				w.node[i]->previousWorld = w.node[i]->world;
				w.node[i]->world = t;
			}
		}
	}

	void TickWorn(RE::Actor* a_a, float a_dt);
	void Tick(RE::Actor* a_a, float a_dt)
	{
		if (!a_a) return;
		TickWorn(a_a, a_dt);
		CapeTick(a_a, a_dt);
	}

	void TickWorn(RE::Actor* a_a, float a_dt)
	{
		auto* root = a_a->Get3D(false);
		auto& bip = a_a->GetBiped(false);
		RE::BIPOBJECT* o = root && bip ? &bip->objects[RE::BIPED_OBJECTS::kBody] : nullptr;
		if (!o || !o->partClone || !o->part) { if (g_w.part) Drop(); return; }
		static RE::NiAVObject* s_no = nullptr;      // (looked at, nothing of ours on it)
		if (g_w.part != o->partClone) {
			if (g_w.part) Drop();
			if (s_no == o->partClone.get()) return;
			const auto* model = o->part->GetModel();
			const auto* set = model ? SetOf(model) : nullptr;
			if (!set || !Hang(a_a, root, o->partClone.get(), *set, model)) { Drop(); s_no = o->partClone.get(); return; }
			s_no = nullptr;
			g_w.part = o->partClone;
		}
		auto& w = g_w;
		// first person: the body isn't drawn; it hangs afresh when it is
		if (a_a->IsPlayerRef() && RE::PlayerCamera::GetSingleton() && RE::PlayerCamera::GetSingleton()->IsInFirstPerson()) { w.first = true; return; }
		const float k = std::clamp(root->world.scale, 0.2f, 5.0f);
		const auto at = root->world.translate;
		if (w.first) w.origin = at, w.sim.Reset();
		if (at.GetDistance(w.origin) > 3000.0f) {
			const auto d = w.origin - at;
			w.sim.Shift({ d.x / k, d.y / k, d.z / k });
			w.origin = at;
		}
		for (std::size_t i = 0; i < w.kin.size(); ++i) w.kinM[i] = Move(w.kin[i]->world * w.kinBind[i], w.origin, k);
		V wind{};
		if (auto* sky = RE::Sky::GetSingleton(); sky && a_a->GetParentCell() && !a_a->GetParentCell()->IsInteriorCell()) {
			const float s = std::clamp(sky->windSpeed, 0.0f, 1.0f) * 55.0f;
			wind = { std::sin(sky->windAngle) * s, std::cos(sky->windAngle) * s, 0.0f };
		}
		w.sim.floor = (a_a->GetPositionZ() - w.origin.z) / k;
		if (w.first) for (int i = 0; i < 40; ++i) w.sim.Step(1 / 60.0f, w.kinM.data(), wind);   // (it has already settled when first seen)
		w.first = false;
		w.sim.Step(a_dt, w.kinM.data(), wind);
		for (std::size_t i = 0; i < w.node.size(); ++i) {
			auto* n = w.node[i].get();
			if (!n) continue;
			const auto& m = w.sim.out[i];
			if (!std::isfinite(m.t.x + m.t.y + m.t.z + m.a.x + m.b.y + m.c.z)) { w.first = true; continue; }
			RE::NiTransform t;
			const V* row[3] = { &m.a, &m.b, &m.c };
			for (int r = 0; r < 3; ++r) t.rotate.entry[r][0] = row[r]->x, t.rotate.entry[r][1] = row[r]->y, t.rotate.entry[r][2] = row[r]->z;
			t.translate = { m.t.x * k + w.origin.x, m.t.y * k + w.origin.y, m.t.z * k + w.origin.z };
			t.scale = k;
			n->previousWorld = n->world;
			n->world = t * w.nodeBind[i];
		}
	}

	// a load or a new body: nothing held over
	void Clear() { Drop(); CapeDown(); g_cWait = 0; }
}
