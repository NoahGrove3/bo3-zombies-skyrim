#include "CurseOfAlduin.h"

#include "ClothSets.h"

// (Noah, Dec 24: "Build our own cloth movement like the capes robes and any hanging clothing parts" - FSMP goes) the class sets' capes, robes, shrouds and
// cuffs moved by our own cloth (ClothSim.h). The set is worn as Skyrim wears any armour (its plain mesh); here the plain hanging parts are put out and the same
// parts from the set's cloth mesh hung in their place, their body bones the wearer's own, their cloth bones ours, moved each frame after the animation. While
// FSMP is still installed it stays asleep: that one moves the same meshes.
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

		bool Asleep()
		{
			static const bool fsmp = ::GetModuleHandleW(L"hdtsmp64.dll") != nullptr;
			return fsmp;
		}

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

	void Tick(RE::Actor* a_a, float a_dt)
	{
		if (Asleep() || !a_a) return;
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
	void Clear() { Drop(); }
}
