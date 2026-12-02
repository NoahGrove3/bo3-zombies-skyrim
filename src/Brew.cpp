#include "CurseOfAlduin.h"

// (Noah, Dec 2: "are we able to add a perk drink aniamtion like bo3 zombies?" - his picks: buy a brew and its bottle is in your
// hand - "The Perk bottle model needs to look hyper realistic like a bo3 zombies perk bottle with our own custom label with the perks
// logo on it", "the liquid should hold the shape of the glass when its being drunk so it flows down the snout of the bottle" - you
// drink it, about 2.5 s, walking slowly with no attacks or casting, flick it away and it shatters; made in code (Mixamo has no
// drink); then his OK on the workshop's 3D preview) the drink, as the preview plays it:
//  - first person: the bottle (tools/perkbottles.py: the brew's own label and cap, in a gloved hand, a sleeve back out of view) held
//    before your eyes by code - each frame placed in the camera's view the way the preview's camera saw it - your own arms and weapon
//    out of view while it is; the cap thumbed off, the bottle tipped up to your mouth, the brew lying level in the glass and running
//    down the neck in three gulps (its shapes Liq_up and Liq_t0..t3, one shown at a time), then flicked away;
//  - third person: the bottle in your right hand;
//  - the flick: the empty bottle thrown ahead and to the right, tumbling (his Sounds tab: the bottle toss), smashing where it lands
//    (the glass break, the flask's glass burst);
//  - while you drink (0 to 2.75 s): walking slowly, no attacks, blocks or casting, no switching view.
namespace coa::Brew
{
	namespace
	{
		struct Drink
		{
			int perk = -1;
			float t = 0.0f;
			bool tossed = false, slowed = false;
			RE::NiPointer<RE::NiAVObject> view, arm, held;
			std::vector<RE::NiPointer<RE::NiAVObject>> hidden;   // (the first-person body's parts put out of view)
		} g;
		constexpr float kEnd = 2.75f, kToss = 2.6f, kSlow = -60.0f, kM = 70.0f;   // (kM: the preview's metres in game units)
		constexpr auto kNoFight = static_cast<RE::UserEvents::USER_EVENT_FLAG>(
			static_cast<std::uint32_t>(RE::UserEvents::USER_EVENT_FLAG::kFighting) | static_cast<std::uint32_t>(RE::UserEvents::USER_EVENT_FLAG::kPOVSwitch));

		float Ease(float x) { x = std::clamp(x, 0.0f, 1.0f); return x * x * (3.0f - 2.0f * x); }
		float Mix(float a, float b, float k) { return a + (b - a) * k; }

		using M3 = std::array<std::array<float, 3>, 3>;
		M3 Mul(const M3& a, const M3& b)
		{
			M3 r{};
			for (int i = 0; i < 3; ++i) for (int j = 0; j < 3; ++j) for (int k = 0; k < 3; ++k) r[i][j] += a[i][k] * b[k][j];
			return r;
		}
		M3 Rx(float a) { const float c = std::cos(a), s = std::sin(a); return { { { 1, 0, 0 }, { 0, c, -s }, { 0, s, c } } }; }
		M3 Ry(float a) { const float c = std::cos(a), s = std::sin(a); return { { { c, 0, s }, { 0, 1, 0 }, { -s, 0, c } } }; }
		M3 Rz(float a) { const float c = std::cos(a), s = std::sin(a); return { { { c, -s, 0 }, { s, c, 0 }, { 0, 0, 1 } } }; }
		// the preview's camera (x right, y up, z back toward you) in the game's (x right, y ahead, z up)
		const M3 kC{ { { 1, 0, 0 }, { 0, 0, -1 }, { 0, 1, 0 } } };
		RE::NiMatrix3 ToNi(const M3& m)
		{
			RE::NiMatrix3 r;
			for (int i = 0; i < 3; ++i) for (int j = 0; j < 3; ++j) r.entry[i][j] = m[i][j];
			return r;
		}
		M3 FromNi(const RE::NiMatrix3& n)
		{
			M3 r{};
			for (int i = 0; i < 3; ++i) for (int j = 0; j < 3; ++j) r[i][j] = n.entry[i][j];
			return r;
		}
		RE::NiPoint3 Apply(const M3& m, float x, float y, float z) { return { m[0][0] * x + m[0][1] * y + m[0][2] * z, m[1][0] * x + m[1][1] * y + m[1][2] * z, m[2][0] * x + m[2][1] * y + m[2][2] * z }; }

		// the bottle before you, as the preview has it: its base's place in the camera's view (metres), its tilt, how much is left
		struct Pose { float x, y, z, rx, rz, ry, left; bool show, hand; };
		Pose PoseAt(float T)
		{
			Pose q{ 0, 0, 0, 0.1f, 0.12f, -0.35f, 1.0f, true, true };
			const float held[3] = { 0.1f, -0.15f, -0.37f }, mouth[3] = { 0.02f, 0.06f, -0.24f };
			if (T < 0.3f) q.show = false;
			else if (T < 0.9f) {
				const float k = Ease((T - 0.3f) / 0.6f);
				q.x = Mix(0.24f, held[0], k), q.y = Mix(-0.62f, held[1], k), q.z = Mix(-0.5f, held[2], k), q.rx = Mix(-0.5f, -0.12f, k);
			} else if (T < kToss) {
				const float k = Ease((T - 0.9f) / 0.4f);
				const float gulp = T > 1.25f && T < 2.45f ? std::max(0.0f, std::sin((T - 1.25f) * 3.14159f / 0.4f)) : 0.0f;
				q.x = Mix(held[0], mouth[0], k), q.y = Mix(held[1], mouth[1], k) + 0.006f * gulp, q.z = Mix(held[2], mouth[2], k);
				q.rx = Mix(-0.12f, 2.2f, k) + 0.05f * gulp, q.rz = Mix(0.12f, 0.0f, k), q.ry = Mix(-0.35f, -0.1f, k);
				const float u = std::clamp((T - 1.25f) / 1.2f, 0.0f, 1.0f) * 3.0f;   // (it goes in three gulps)
				const float i = std::min(3.0f, std::floor(u));
				q.left = 1.0f - (i + Ease(std::min(1.0f, (u - i) * 1.6f))) / 3.0f;
			} else q.show = false;
			return q;
		}

		void Show(RE::NiAVObject* a_root, const char* a_name, bool a_on)
		{
			if (auto* o = a_root ? a_root->GetObjectByName(a_name) : nullptr) o->SetAppCulled(!a_on);
		}
		void Detach(RE::NiPointer<RE::NiAVObject>& a)
		{
			if (a && a->parent) a->parent->DetachChild2(a.get());
			a.reset();
		}
		void Unhide()
		{
			for (auto& o : g.hidden) if (o) o->SetAppCulled(false);
			g.hidden.clear();
		}
		void Finish(RE::PlayerCharacter* p)
		{
			Detach(g.view), Detach(g.arm), Detach(g.held);
			Unhide();
			if (auto* cm = RE::ControlMap::GetSingleton()) cm->ToggleControls(kNoFight, true, false);
			if (g.slowed && p) {
				auto* av = p->AsActorValueOwner();
				av->ModActorValue(RE::ACTOR_VALUE_MODIFIER::kTemporary, RE::ActorValue::kSpeedMult, -kSlow);
				av->ModActorValue(RE::ACTOR_VALUE_MODIFIER::kTemporary, RE::ActorValue::kCarryWeight, 0.01f);   // (so the speed takes at once)
				av->ModActorValue(RE::ACTOR_VALUE_MODIFIER::kTemporary, RE::ActorValue::kCarryWeight, -0.01f);
			}
			g.slowed = false, g.perk = -1;
		}

		// the world place of a point in the camera's view (the preview's metres)
		RE::NiPoint3 InView(const RE::NiTransform& cam, float x, float y, float z)
		{
			return cam.translate + cam.rotate * (Apply(kC, x, y, z) * kM);
		}

		void Place(RE::NiAVObject* a_obj, const RE::NiTransform& a_world)
		{
			auto* par = a_obj->parent;
			if (!par) return;
			a_obj->local = par->world.Invert() * a_world;
			RE::NiUpdateData ud;
			a_obj->Update(ud);
		}

		void Toss(RE::PlayerCharacter* p, const RE::NiTransform& cam)
		{
			g.tossed = true;
			Audio::AtPoint(gen::Sound::sx_brew_bottle_toss, cam.translate, 0.0f, 0.8f);
			// (out of your hand ahead and to the right, up and over, tumbling, to smash on the ground)
			const RE::NiPoint3 from = InView(cam, 0.12f, -0.05f, -0.3f);
			RE::NiPoint3 fwd = cam.rotate * RE::NiPoint3{ 0, 1, 0 }, right = cam.rotate * RE::NiPoint3{ 1, 0, 0 };
			fwd.z = 0, right.z = 0;
			if (fwd.Length() < 0.1f) fwd = { 0, 1, 0 };
			fwd.Unitize(), right.Unitize();
			const RE::NiPoint3 vel = fwd * 330.0f + right * 120.0f + RE::NiPoint3{ 0, 0, 260.0f };
			Gun::Lob("CurseOfAlduin\\brews\\perkbottle_glass.nif", from, vel, 1.0f, [](const RE::NiPoint3& at) {
				Audio::AtPoint(gen::Sound::sx_brew_bottle_break, at, 0.0f, 0.9f);
				Gun::QueueFx("CurseOfAlduin\\fx\\flask_glass.nif", at + RE::NiPoint3{ 0, 0, 6.0f }, 0.45f, 0.0f, 1.0f, false);
			}, 14.0f, 900.0f);
			(void)p;
		}
	}

	bool Drinking() { return g.perk >= 0; }

	void Start(int a_perk)
	{
		auto* p = RE::PlayerCharacter::GetSingleton();
		if (!p || a_perk < 0 || a_perk >= static_cast<int>(gen::kPerks.size())) return;
		if (g.perk >= 0) Finish(p);
		g = Drink{};
		g.perk = a_perk;
		const std::string id(gen::kPerks[a_perk].id);
		g.view = Gun::LoadModel("CurseOfAlduin\\brews\\perkbottle_" + id + ".nif");
		g.arm = Gun::LoadModel("CurseOfAlduin\\brews\\perkarm.nif");
		g.held = Gun::LoadModel("CurseOfAlduin\\brews\\perkbottle_" + id + "_held.nif");
		if (auto* cm = RE::ControlMap::GetSingleton()) cm->ToggleControls(kNoFight, false, false);
		auto* av = p->AsActorValueOwner();
		av->ModActorValue(RE::ACTOR_VALUE_MODIFIER::kTemporary, RE::ActorValue::kSpeedMult, kSlow);
		av->ModActorValue(RE::ACTOR_VALUE_MODIFIER::kTemporary, RE::ActorValue::kCarryWeight, 0.01f);
		av->ModActorValue(RE::ACTOR_VALUE_MODIFIER::kTemporary, RE::ActorValue::kCarryWeight, -0.01f);
		g.slowed = true;
		logger::info("brew: drinking {} (view model {})", id, g.view ? "loaded" : "missing");
	}

	void Tick(float a_delta)
	{
		if (g.perk < 0) return;
		auto* p = RE::PlayerCharacter::GetSingleton();
		auto* camS = RE::PlayerCamera::GetSingleton();
		if (!p || !camS || !camS->cameraRoot || p->IsDead()) { Finish(p); return; }
		g.t += std::clamp(a_delta, 0.0f, 0.1f);
		const float T = g.t;
		const RE::NiTransform cam = camS->cameraRoot->world;
		if (T >= kToss && !g.tossed) Toss(p, cam);
		if (T >= kEnd) { Finish(p); return; }
		const bool fp = camS->IsInFirstPerson();
		const Pose q = PoseAt(T);
		// third person: the bottle in your right hand while it's drunk
		{
			auto* root3 = p->Get3D(false);
			auto* hand = root3 ? root3->GetObjectByName("WEAPON") : nullptr;
			const bool want = !fp && q.show && hand && hand->AsNode() && g.held;
			if (want && g.held->parent != hand) {
				if (g.held->parent) g.held->parent->DetachChild2(g.held.get());
				hand->AsNode()->AttachChild(g.held.get(), true);
				g.held->local = RE::NiTransform{};
				RE::NiUpdateData ud;
				g.held->Update(ud);
			} else if (!want && g.held && g.held->parent) g.held->parent->DetachChild2(g.held.get());
		}
		// first person: before your eyes, your arms and weapon out of view
		auto* root1 = p->Get3D(true) ? p->Get3D(true)->AsNode() : nullptr;
		const bool view = fp && q.show && root1 && g.view;
		if (!view) {
			if (g.view && g.view->parent) g.view->parent->DetachChild2(g.view.get());
			if (g.arm && g.arm->parent) g.arm->parent->DetachChild2(g.arm.get());
			Unhide();
			return;
		}
		if (g.view->parent != root1) {
			root1->AttachChild(g.view.get(), true);
			if (g.arm) root1->AttachChild(g.arm.get(), true);
		}
		if (g.hidden.empty()) {
			for (auto& c : root1->GetChildren()) {
				if (!c || c.get() == g.view.get() || c.get() == g.arm.get() || c->GetAppCulled()) continue;
				c->SetAppCulled(true);
				g.hidden.emplace_back(c);
			}
		}
		// the bottle: its base where the preview's is, turned as the preview turns it
		const M3 camR = FromNi(cam.rotate);
		const M3 R = Mul(Mul(camR, kC), Mul(Mul(Rx(q.rx), Rz(q.rz)), Ry(q.ry)));
		RE::NiTransform w;
		w.rotate = ToNi(R);
		w.translate = InView(cam, q.x, q.y, q.z);
		w.scale = 1.0f;
		Place(g.view.get(), w);
		// what's left of the brew: standing, or tipped and lying down the neck - full, two thirds, a third, the last of it
		auto* v = g.view.get();
		const bool tipped = T > 1.1f;
		const int state = !tipped ? -1 : q.left > 0.84f ? 0 : q.left > 0.5f ? 1 : q.left > 0.17f ? 2 : q.left > 0.02f ? 3 : 4;
		Show(v, "Liq_up", state == -1);
		for (int i = 0; i < 4; ++i) Show(v, fmt::format("Liq_t{}", i).c_str(), state == i);
		// the cap thumbed off just before the drink: up and away to the left, spinning
		const float pop = T < 0.82f ? 0.0f : std::min(1.2f, T - 0.82f);
		for (const char* nm : { "Cap", "CapTop" }) {
			if (auto* c = v->GetObjectByName(nm)) {
				c->SetAppCulled(pop > 0.7f);
				const M3 cr = Mul(Rx(pop * 9.0f), Rz(pop * 6.0f));
				const float cy = 21.15f * 0.7f;   // (turned about its own middle, not the bottle's base)
				const RE::NiPoint3 swing = Apply(cr, 0.0f, cy, 0.0f);
				c->local.translate = RE::NiPoint3{ -pop * 10.0f * 0.7f, (pop * 60.0f - pop * pop * 30.0f) * 0.7f, pop * 6.0f * 0.7f } + RE::NiPoint3{ 0.0f, cy, 0.0f } - swing;
				c->local.rotate = ToNi(cr);
				RE::NiUpdateData ud;
				c->Update(ud);
			}
		}
		// the forearm in its sleeve, from the glove's wrist back out of view at the lower right
		if (g.arm) {
			const RE::NiPoint3 wrist = w.translate + w.rotate * (RE::NiPoint3{ 0.045f, 0.05f, 0.0f } * kM);
			const RE::NiPoint3 elbow = InView(cam, 0.32f, -0.42f, 0.02f);
			RE::NiPoint3 d = elbow - wrist;
			if (d.Length() > 1.0f) {
				d.Unitize();
				RE::NiPoint3 up = cam.rotate * RE::NiPoint3{ 0, 0, 1 };
				RE::NiPoint3 x = d.Cross(up);
				if (x.Length() < 1e-3f) x = { 1, 0, 0 };
				x.Unitize();
				const RE::NiPoint3 z = x.Cross(d);
				RE::NiTransform aw;
				for (int i = 0; i < 3; ++i) aw.rotate.entry[i][0] = (&x.x)[i], aw.rotate.entry[i][1] = (&d.x)[i], aw.rotate.entry[i][2] = (&z.x)[i];
				aw.translate = wrist;
				aw.scale = 1.0f;
				Place(g.arm.get(), aw);
			}
		}
	}

	void Reset()
	{
		if (g.perk >= 0) Finish(RE::PlayerCharacter::GetSingleton());
		g = Drink{};
	}
}
