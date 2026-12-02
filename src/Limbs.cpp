#include "CurseOfAlduin.h"

// (Noah, Dec 1: "are we able to make it so all enemy limbs are able to fall off like enemy body damage from spells bows or melee
// weapons" - his picks: during the fight and on the killing blow, every weapon its own way, all the dead - the requirement mods'
// enemies too - bosses and champions only as they die, an MCM setting off / kills only / full; Dec 2: "Fast version first") an
// arm or a leg comes off where the blow lands:
//  - the limb folds away at its joint (its bone scaled to nothing, held so while the body lives or lies there), so it works on any
//    body that has the joint - ours, Skyrim's and the other mods' alike - with no cut meshes;
//  - how it comes off is the blow's: a blade cuts it, a blunt weapon smashes it, an arrow or bolt tears it, fire burns it to ash,
//    frost shatters it, shock blasts it apart - each with its own sound (his Sounds tab) and look (blood, the element's burst);
//    cut, smashed and torn ones fall as a bloody limb (bone for a skeleton), tumbling, and thud as they land;
//  - legless while still alive, a body that can crawl (the human skeleton: Mixamo's Zombie Crawl, baked) drops and crawls at you,
//    biting at your ankles; one that can't loses its legs only as it dies. One-armed ones keep coming.
namespace coa::Limbs
{
	namespace
	{
		enum Part { kArmL, kArmR, kLegL, kLegR, kParts };
		enum How { kCut, kSmash, kTear, kAsh, kShatter, kBlast };
		struct Cut
		{
			RE::ActorHandle h;
			std::array<std::string, kParts> bone{};   // the joint folded away (empty: still there)
			bool crawling = false;
		};
		std::unordered_map<RE::FormID, Cut> g_cut;
		std::mt19937 g_rng{ std::random_device{}() };
		float Roll() { return std::uniform_real_distribution<float>(0.0f, 1.0f)(g_rng); }

		// the joint for each part, by the names the skeletons use (Skyrim's character and draugr skeletons, the creature packs')
		RE::NiAVObject* Joint(RE::NiAVObject* a_root, Part a_p)
		{
			static const std::array<std::vector<const char*>, kParts> kNames{ {
				{ "NPC L Forearm [LLar]", "NPC L ForeArm [LLar]", "NPC L Forearm", "L Forearm", "LForearm", "Bip01 L Forearm" },
				{ "NPC R Forearm [RLar]", "NPC R ForeArm [RLar]", "NPC R Forearm", "R Forearm", "RForearm", "Bip01 R Forearm" },
				{ "NPC L Calf [LClf]", "NPC L Calf", "L Calf", "LCalf", "Bip01 L Calf" },
				{ "NPC R Calf [RClf]", "NPC R Calf", "R Calf", "RCalf", "Bip01 R Calf" } } };
			if (!a_root) return nullptr;
			for (const char* n : kNames[a_p]) {
				if (auto* o = a_root->GetObjectByName(n)) return o;
			}
			return nullptr;
		}
		void Fold(RE::NiAVObject* a_bone)
		{
			if (!a_bone || a_bone->local.scale < 0.01f) return;
			a_bone->local.scale = 0.001f;
			RE::NiUpdateData ud;
			ud.time = 0.0f;
			a_bone->Update(ud);
		}

		// how the blow takes it: the weapon's kind, or the spell's element
		How HowOf(RE::TESForm* a_src, bool a_projectile)
		{
			if (auto* w = a_src ? a_src->As<RE::TESObjectWEAP>() : nullptr) {
				if (w->IsBow() || w->IsCrossbow()) return kTear;
				switch (w->GetWeaponType()) {
				case RE::WEAPON_TYPE::kOneHandMace:
				case RE::WEAPON_TYPE::kHandToHandMelee:
				case RE::WEAPON_TYPE::kStaff:
					return kSmash;
				default:
					break;
				}
				// (a warhammer is a two-handed "axe" by its type: told apart by its keyword)
				if (w->HasKeywordString("WeapTypeWarhammer")) return kSmash;
				return kCut;
			}
			if (auto* m = a_src ? a_src->As<RE::MagicItem>() : nullptr) {
				for (auto* e : m->effects) {
					auto* mg = e ? e->baseEffect : nullptr;
					if (!mg) continue;
					switch (mg->data.resistVariable) {
					case RE::ActorValue::kResistFire: return kAsh;
					case RE::ActorValue::kResistFrost: return kShatter;
					case RE::ActorValue::kResistShock: return kBlast;
					default: break;
					}
				}
				return kBlast;
			}
			return a_projectile ? kTear : kCut;
		}

		bool IsSkeleton(RE::Actor* a)
		{
			const int row = Director::EnemyRow(a);
			return row >= 0 && std::string_view(gen::kEnemies[row].id).rfind("sk_", 0) == 0;
		}

		// it comes off: folded at the joint, the blow's own sound and look, and the piece that falls
		void TakeOff(RE::Actor* a, Cut& c, Part p, How how, const RE::NiPoint3& a_from)
		{
			auto* root = a->Get3D();
			auto* bone = Joint(root, p);
			if (!bone) return;
			const RE::NiPoint3 at = bone->world.translate;
			c.bone[p] = bone->name.c_str();
			Fold(bone);
			using S = gen::Sound;
			static constexpr S kSound[] = { S::sx_limb_cut, S::sx_limb_smash, S::sx_limb_tear, S::sx_limb_ash, S::sx_limb_shatter, S::sx_limb_blast };
			Audio::AtPoint(kSound[how], at, 0.0f, 0.9f);
			// the look: blood where it was torn away, or its element's burst
			if (how == kAsh) Gun::ElemBurst(0, at, 0.45f, 0.0f, 0.7f);
			else if (how == kShatter) Gun::ElemBurst(1, at, 0.45f, 0.0f, 0.7f);
			else if (how == kBlast) Gun::ElemBurst(2, at, 0.45f, 0.0f, 0.6f);
			if (Settings::Blood() && how != kAsh && how != kShatter && !IsSkeleton(a)) {
				static auto* spray = RE::TESForm::LookupByID<RE::BGSImpactDataSet>(0x01F82A);  // BloodSprayImpactSetRed
				if (auto* im = RE::BGSImpactManager::GetSingleton(); im && spray) {
					for (int i = 0; i < 3; ++i) {
						const float ang = Roll() * 6.283f;
						RE::NiPoint3 dir{ std::cos(ang), std::sin(ang), 0.3f };
						im->PlayImpactEffect(a, spray, c.bone[p].c_str(), dir, 80.0f, false, false);
					}
				}
			}
			// the piece: a bloody arm or leg (a bare bone off a skeleton), tumbling off away from the blow - not when burnt or shattered
			if (how == kCut || how == kSmash || how == kTear) {
				const bool arm = p == kArmL || p == kArmR;
				const bool bony = IsSkeleton(a);
				const std::uint32_t id = bony ? (arm ? (p == kArmL ? 0x0AF5F2u : 0x0AF5F3u) : (p == kLegL ? 0x0AF5F8u : 0x0AF5F9u)) : (arm ? 0x03E6A0u : 0x03E69Eu);
				if (auto* base = RE::TESForm::LookupByID<RE::TESBoundObject>(id)) {
					if (auto piece = a->PlaceObjectAtMe(base, false)) {
						piece->SetPosition(at);
						RE::NiPoint3 away = at - a_from;
						away.z = 0;
						if (away.Length() < 1.0f) away = { 0, 1, 0 };
						away.Unitize();
						const float push = how == kSmash ? 14.0f : how == kTear ? 10.0f : 6.0f;
						Tasks::Later(0.05f, [h = piece->CreateRefHandle(), away, push] {
							auto r = h.get();
							auto* vm = RE::BSScript::Internal::VirtualMachine::GetSingleton();
							if (!r || !vm) return;
							// (Papyrus' ApplyHavokImpulse: the piece flung off, tumbling)
							const auto hd = vm->GetObjectHandlePolicy()->GetHandleForObject(r->GetFormType(), r.get());
							RE::BSTSmartPointer<RE::BSScript::IStackCallbackFunctor> none;
							vm->DispatchMethodCall(hd, "ObjectReference", "ApplyHavokImpulse", RE::MakeFunctionArguments(static_cast<float>(away.x), static_cast<float>(away.y), 0.6f, static_cast<float>(push)), none);
						});
						Audio::AtPoint(S::sx_limb_land, at - RE::NiPoint3{ 0, 0, 60.0f }, 0.6f, 0.7f);
						// (gone with the body: a minute on the ground at most)
						Tasks::Later(60.0f, [h = piece->CreateRefHandle()] { if (auto r = h.get()) r->Disable(), r->SetDelete(true); });
					}
				}
			}
		}
	}

	void OnHit(RE::Actor* a_target, RE::TESForm* a_source, bool a_power, bool a_projectile, const RE::NiPoint3& a_from)
	{
		const int mode = Settings::Limbs();
		if (mode == 0 || !a_target || !Director::IsRoundUndead(a_target) || !a_target->Is3DLoaded()) return;
		const bool dying = a_target->IsDead() || a_target->AsActorValueOwner()->GetActorValue(RE::ActorValue::kHealth) <= 0.0f;
		if (!dying && (mode < 2 || Director::IsBoss(a_target))) return;   // (bosses and champions: only as they die)
		const float chance = dying ? (a_power ? 0.75f : 0.5f) : a_power ? 0.22f : a_projectile ? 0.12f : 0.07f;
		if (Roll() > chance) return;
		auto& c = g_cut[a_target->GetFormID()];
		c.h = a_target->GetHandle();
		// which: the side the blow came from, an arm or a leg (the arms more often; never a third while it lives)
		const int gone = static_cast<int>(std::count_if(c.bone.begin(), c.bone.end(), [](const std::string& s) { return !s.empty(); }));
		if (!dying && gone >= 2) return;
		std::vector<Part> can;
		for (int p = 0; p < kParts; ++p) {
			if (!c.bone[p].empty() || !Joint(a_target->Get3D(), static_cast<Part>(p))) continue;
			const bool leg = p == kLegL || p == kLegR;
			if (leg && !dying && !Undead::CanCrawl(a_target)) continue;   // (it can't crawl: its legs only as it dies)
			can.push_back(static_cast<Part>(p));
			if (!leg) can.push_back(static_cast<Part>(p));   // (an arm twice as likely)
		}
		if (can.empty()) return;
		const Part p = can[std::uniform_int_distribution<std::size_t>(0, can.size() - 1)(g_rng)];
		TakeOff(a_target, c, p, HowOf(a_source, a_projectile), a_from);
		// legless while it lives: it drops and crawls
		if (!dying && !c.crawling && (p == kLegL || p == kLegR)) {
			c.crawling = Undead::Crawl(a_target);
			if (c.crawling) Audio::At(gen::Sound::sx_legless_fall, a_target, 0.85f);
		}
	}

	// every frame: the folded joints kept folded (the animation would set them back), a crawler's bites heard, the gone forgotten
	void Tick()
	{
		if (g_cut.empty()) return;
		for (auto it = g_cut.begin(); it != g_cut.end();) {
			auto a = it->second.h.get();
			if (!a || a->IsDeleted() || a->IsDisabled()) { it = g_cut.erase(it); continue; }
			if (auto* root = a->Get3D()) {
				for (const auto& b : it->second.bone) {
					if (!b.empty()) Fold(root->GetObjectByName(b));
				}
			}
			if (it->second.crawling && !a->IsDead() && Undead::TakeBite(a.get())) Audio::At(gen::Sound::sx_crawl_bite, a.get(), 0.85f);
			++it;
		}
	}
	void Reset() { g_cut.clear(); }
}
