// (Noah, Dec 22, 01:36 "Those moves are approved", 08:52 "I approve all of it really well done") the Doomcaller's sword moves and six shouts as he
// approved them: how every piece stands, moves, grows and dies is the clips' own (tools/doommoves.py, tools/doomshouts.py), number for number; the
// solid pieces are tools/doomexport.py's. What they do to the dead is src/DoomShouts.inl. Included by Gun.cpp after MageFx.inl.
#include "DoomShapes.h"

namespace
{
	constexpr float kPi = 3.14159265f;
	float Sm(float u) { u = std::clamp(u, 0.0f, 1.0f); return u * u * (3.0f - 2.0f * u); }
	RE::NiMatrix3 Cols(const RE::NiPoint3& x, const RE::NiPoint3& y, const RE::NiPoint3& z)
	{
		RE::NiMatrix3 m;
		m.entry[0][0] = x.x, m.entry[1][0] = x.y, m.entry[2][0] = x.z, m.entry[0][1] = y.x, m.entry[1][1] = y.y, m.entry[2][1] = y.z, m.entry[0][2] = z.x, m.entry[1][2] = z.y, m.entry[2][2] = z.z;
		return m;
	}
	// a blade held out along an axis, its edge leading one way
	RE::NiMatrix3 PoseR(RE::NiPoint3 a_axis, RE::NiPoint3 a_lead)
	{
		a_axis.Unitize();
		RE::NiPoint3 l = a_lead - a_axis * a_lead.Dot(a_axis);
		l.Unitize();
		return Cols(l, a_axis, l.Cross(a_axis));
	}
	// where a scene stands: its own right, ahead and up, and its middle
	struct Stand { RE::NiPoint3 o; RE::NiMatrix3 r; RE::NiPoint3 At(const RE::NiPoint3& a) const { return o + r * a; } };
	Stand Before(const RE::NiPoint3& a_at, RE::NiPoint3 a_fwd) { a_fwd.z = 0; if (a_fwd.Length() < 0.01f) a_fwd = { 0, 1, 0 }; return { a_at, Spellcraft::Facing(a_fwd) }; }
	Stand You(float a_ahead)
	{
		auto*       p = RE::PlayerCharacter::GetSingleton();
		const float z = p->GetAngleZ();
		const RE::NiPoint3 f{ std::sin(z), std::cos(z), 0.0f };
		return Before(p->GetPosition() + f * a_ahead, f);
	}
	bool FirstPerson() { auto* c = RE::PlayerCamera::GetSingleton(); return c && c->IsInFirstPerson(); }

	// the first wall, ground or rock along a line - never a body, living or dead (>1: nothing)
	float SolidHit(const RE::NiPoint3& a_a, const RE::NiPoint3& a_b)
	{
		auto* p = RE::PlayerCharacter::GetSingleton();
		auto* world = p && p->GetParentCell() ? p->GetParentCell()->GetbhkWorld() : nullptr;
		if (!world) return 2.0f;
		const float s = RE::bhkWorld::GetWorldScale(), whole = a_a.GetDistance(a_b);
		if (whole < 1.0f) return 2.0f;
		const RE::NiPoint3 d = (a_b - a_a) * (1.0f / whole);
		RE::CFilter self{};
		p->GetCollisionFilterInfo(self);
		float gone = 0;
		for (int i = 0; i < 14 && gone < whole - 1.0f; ++i) {
			RE::bhkPickData pick;
			pick.rayInput.from = RE::hkVector4((a_a + d * gone) * s);
			pick.rayInput.to = RE::hkVector4(a_b * s);
			pick.rayInput.filterInfo.SetSystemGroup(self.GetSystemGroup());
			pick.rayInput.filterInfo.SetCollisionLayer(RE::COL_LAYER::kLOS);
			RE::TESObjectREFR* ref = nullptr;
			{
				RE::BSReadLockGuard lock(world->worldLock);
				world->PickObject(pick);
				if (!pick.rayOutput.HasHit()) return 2.0f;
				if (pick.rayOutput.rootCollidable) ref = RE::TESHavokUtilities::FindCollidableRef(*pick.rayOutput.rootCollidable);
			}
			const float at = gone + pick.rayOutput.hitFraction * (whole - gone);
			if (!ref || !ref->As<RE::Actor>()) return at / whole;
			gone = at + 35.0f;   // (through the body, and on)
		}
		return 2.0f;
	}
	bool FloorUnder(const RE::NiPoint3& a_at, float a_above, float a_below, RE::NiPoint3& a_out)
	{
		const RE::NiPoint3 a = a_at + RE::NiPoint3{ 0, 0, a_above }, b = a_at - RE::NiPoint3{ 0, 0, a_below };
		if (const float f = SolidHit(a, b); f <= 1.0f) { a_out = a + (b - a) * f; return true; }
		if (float land = 0; RE::TES::GetSingleton()->GetLandHeight(a_at, land) && land < a.z && land > b.z) { a_out = { a_at.x, a_at.y, land }; return true; }
		a_out = a_at;
		return false;
	}

	// one model of a scene. A model of light alone is hung on the cell's own scene (placed as a reference such a one never drew, Dec 4), a solid one is
	// placed (hung, a lit one never drew, Dec 13); its light can be turned down, its nodes stood where the scene wants them
	struct Piece
	{
		WorldFx                                                fx;
		Spellcraft::Fx                                         own;
		std::unordered_map<RE::BSEffectShaderMaterial*, float> base;
		std::unordered_map<std::string, RE::NiPoint3>          rest;
		bool                                                   solid = false, started = false;
		Piece() = default;
		Piece(const char* a_n, bool a_solid) : solid(a_solid)
		{
			if (solid) { fx = WorldFx(VoidFx(a_n)); return; }
			own = Spellcraft::Fx{ Spellcraft::LoadPath(VoidFx(a_n)) };
			if (!own.obj) { logger::warn("doom: {} is missing", a_n); return; }
			RE::BSVisit::TraverseScenegraphGeometries(own.obj.get(), [](RE::BSGeometry* g) {   // (its own materials: two of them fade apart)
				auto* ep = netimmerse_cast<RE::BSEffectShaderProperty*>(g->GetGeometryRuntimeData().shaderProperty.get());
				auto* m = ep ? static_cast<RE::BSEffectShaderMaterial*>(ep->material) : nullptr;
				if (!m) return RE::BSVisit::BSVisitControl::kContinue;
				if (auto* nm = static_cast<RE::BSEffectShaderMaterial*>(m->Create())) {
					nm->CopyMembers(m);
					ep->SetMaterial(nm, true);
					nm->~BSEffectShaderMaterial();
					RE::free(nm);
				}
				return RE::BSVisit::BSVisitControl::kContinue;
			});
		}
		RE::NiAVObject* Root() const { return solid ? fx.Obj() : own.obj.get(); }
		RE::NiAVObject* Node(const std::string& a_n)
		{
			auto* o = Root();
			auto* n = o ? o->GetObjectByName(a_n) : nullptr;
			if (n) rest.try_emplace(a_n, n->local.translate);
			return n;
		}
		RE::NiPoint3 Rest(const std::string& a_n) { return Node(a_n) ? rest[a_n] : RE::NiPoint3{}; }
		void Set(const std::string& a_n, const RE::NiPoint3& a_at, const RE::NiMatrix3& a_r, float a_s)
		{
			if (auto* n = Node(a_n)) n->local.translate = a_at, n->local.rotate = a_r, n->local.scale = std::max(0.001f, a_s);
		}
		void Light(float k)
		{
			auto* o = Root();
			if (!o) return;
			RE::BSVisit::TraverseScenegraphGeometries(o, [&](RE::BSGeometry* geo) {
				if (auto* ep = netimmerse_cast<RE::BSEffectShaderProperty*>(geo->GetGeometryRuntimeData().shaderProperty.get()))
					if (auto* m = static_cast<RE::BSEffectShaderMaterial*>(ep->material)) {
						auto [it, fresh] = base.try_emplace(m, m->baseColorScale);
						m->baseColorScale = it->second * std::max(0.0f, k);
					}
				return RE::BSVisit::BSVisitControl::kContinue;
			});
		}
		void Place(const RE::NiPoint3& a_at, const RE::NiMatrix3& a_r, float a_s)
		{
			if (solid) fx.Place(a_at, a_r, std::max(0.001f, a_s));
			else if (own.obj) {
				if (!own.obj->parent) own.Attach(SceneFor(a_at));
				own.Place(a_at, a_r, std::max(0.001f, a_s));
			}
			if (!started && Root()) {   // (its smoke begins now, and is always drawn: Dec 21)
				started = true;
				StartFromNow(Root());
				RE::BSVisit::TraverseScenegraphObjects(Root(), [](RE::NiAVObject* x) {
					if (netimmerse_cast<RE::NiParticleSystem*>(x)) x->GetFlags().set(RE::NiAVObject::Flag::kAlwaysDraw);
					return RE::BSVisit::BSVisitControl::kContinue;
				});
			}
		}
		void Pour(bool a_on)   // (its smoke let go or stopped; what is in the air lives out its life)
		{
			if (auto* o = Root()) RE::BSVisit::TraverseScenegraphObjects(o, [&](RE::NiAVObject* x) {
				if (netimmerse_cast<RE::NiParticleSystem*>(x)) for (auto* c = x->GetControllers(); c; c = c->next.get())
					if (auto* rt = c->GetRTTI(); rt && std::string_view(rt->GetName()).find("Emitter") != std::string_view::npos) { if (a_on) c->Start(0.0f); else c->Stop(); }
				return RE::BSVisit::BSVisitControl::kContinue;
			});
		}
		void Gone() { fx.Detach(), own.Detach(); }
	};
	struct Show
	{
		std::vector<Piece>              p;
		float                           t = 0;
		std::function<bool(Show&, float)> run;   // (false: over)
		std::unordered_set<int>         done;
		bool At(int a_k, float a_when) { return t >= a_when && done.insert(a_k).second; }
	};
	std::vector<std::unique_ptr<Show>> g_shows;
	void Begin(float a_t0, std::vector<Piece> a_p, std::function<bool(Show&, float)> a_run)
	{
		if (g_shows.size() > 72) return;   // (Dec 24: a poison burst on a whole crowd; the altar's surge alone is nine)
		auto s = std::make_unique<Show>();
		s->t = a_t0, s->p = std::move(a_p), s->run = std::move(a_run);
		g_shows.push_back(std::move(s));
	}
	std::vector<Piece> Pieces() { return {}; }
	template <class... A> std::vector<Piece> Pieces(A&&... a) { std::vector<Piece> v; v.reserve(sizeof...(a)); (v.push_back(std::forward<A>(a)), ...); return v; }

	// one model grown from a size to another over its life, at a share of its light (the clips' grown())
	void Burst(const char* a_n, const RE::NiPoint3& a_at, const RE::NiMatrix3& a_r, float a_from, float a_to, float a_life, float a_light)
	{
		GrowTurned(VoidFx(a_n), a_at, a_r, a_to, a_life, a_light, a_from);
	}
	void Smoke(const char* a_n, const RE::NiPoint3& a_at, float a_scale, float a_life, const RE::NiPoint3& a_dir = { 0, 1, 0 }) { PsysFxAt(VoidFx(a_n), a_at, a_scale, 0.0f, a_life, a_dir); }
	RE::NiMatrix3 Yaw(float a) { return AboutAxis({ 0, 0, 1 }, a); }
	RE::NiPoint3 Floor(const RE::NiPoint3& a_at) { RE::NiPoint3 g; return FloorUnder(a_at, 120.0f, 330.0f, g) ? g : a_at; }

	// ---- the sword's own cut, as the shadow makes it
	const float kTau = 0.34907f;   // (20 degrees)
	const RE::NiPoint3 kSide{ std::cos(kTau), 0.0f, std::sin(kTau) }, kFwd{ 0, 1, 0 }, kSwp{ 6.0f, 9.0f, 87.0f };
	float CutAngle(float t)
	{
		if (t < 0.30f) return 0.62f + 0.78f * Sm(t / 0.30f);
		if (t < 0.50f) { const float u = (t - 0.30f) / 0.20f; return 1.40f - 2.85f * (u * u * (1.9f - 0.9f * u)); }
		return -1.45f - 0.12f * Sm((t - 0.50f) / 0.2f);
	}
	void CutPose(const Stand& w, Piece& a_pc, float a_phi, float a_reach, float a_scale)
	{
		const RE::NiPoint3 ax = kFwd * std::cos(a_phi) + kSide * std::sin(a_phi);
		a_pc.Place(w.At(kSwp + ax * a_reach), w.r * PoseR(ax, kFwd * std::sin(a_phi) - kSide * std::cos(a_phi)), a_scale);
	}
	// the cut it leaves in the air: opened length by length as the blade passes, then broken into shards that turn and go to smoke
	void WakePose(const Stand& w, Piece& a_pc, const RE::NiPoint3& a_off, float a_scale, float f, float cl)
	{
		constexpr int NW = 16;
		for (int k = 0; k < NW; ++k) {
			const float q = (k + 0.5f) / NW, a = std::clamp((f - q) * NW * 0.8f + 0.8f, 0.0f, 1.0f), c = std::clamp(cl * 1.6f - 0.6f * static_cast<float>((k * 7) % 5) / 5.0f, 0.0f, 1.0f);
			const std::string nm = fmt::format("S{}", k);
			const RE::NiPoint3 n = a_pc.Rest(nm);
			RE::NiPoint3 d = n;
			if (d.Length() > 0.01f) d.Unitize();
			a_pc.Set(nm, n + d * (26.0f * c) + RE::NiPoint3{ 0, 0, 5.0f * std::sin(k * 4.0f) * c }, AboutAxis({ std::sin(k * 2.1f), std::cos(k * 1.3f), std::sin(k * 3.7f + 1.0f) }, 1.5f * c * (1 + k % 3)), a * std::pow(1.0f - c, 0.8f));
		}
		a_pc.Light(std::pow(1.0f - cl, 1.2f));
		a_pc.Place(w.At(kSwp + a_off), w.r * Cols(kSide, kFwd, kSide.Cross(kFwd)), a_scale);
	}
	void ShadeBite(RE::Actor* a_f, const RE::NiMatrix3& a_r, float a_light)
	{
		const RE::NiPoint3 c = FoeCentre(a_f);
		Burst("shade_hit", c, a_r, 0.55f, 1.10f, 0.24f, a_light);
		Smoke("shade_smoke", c, 0.9f, 1.8f);
		FlashLight(gen::kLightGhost, c + RE::NiPoint3{ 0, 0, 20.0f }, 0.24f, 0.8f, 0.0f);
	}
}

RE::NiPoint3 DoomFloor(const RE::NiPoint3& a_at) { return Floor(a_at); }

// ---- the yell (Noah, Dec 24, 16:42: "make the sound rings more realistic instead of just shooting rings from the players mouth", 18:00 "New shout look is
// perfect!"): a torn front of air out of the open mouth, clear, only bending what is behind it (Skyrim's own refraction shader), the air left boiling behind it, a
// breath of cold white where it is squeezed, and fine dust jumping off the ground as it passes. The numbers are the clip's (tools/shoutcastview.py Yell).
namespace
{
	void YellAir(Piece& a_front, float t, float f, float k)   // (how hard it bends what is behind it: the front, and the air left boiling after it)
	{
		const float front = k * std::pow(std::max(0.0f, 1.0f - f), 0.8f), boil = 0.75f * k * std::pow(std::max(0.0f, 1.0f - f / 1.35f), 1.2f);
		if (auto* o = a_front.Root()) RE::BSVisit::TraverseScenegraphGeometries(o, [&](RE::BSGeometry* g) {
			auto* lp = netimmerse_cast<RE::BSLightingShaderProperty*>(g->GetGeometryRuntimeData().shaderProperty.get());
			auto* m = lp ? static_cast<RE::BSLightingShaderMaterialBase*>(lp->material) : nullptr;
			if (!m) return RE::BSVisit::BSVisitControl::kContinue;
			const bool lead = std::string_view(g->name.c_str()) == "Air0";
			m->refractionPower = lead ? front : boil;
			const float v = t * (lead ? 0.5f : 1.3f);   // (the air turning over in itself)
			m->texCoordOffset[0].x = m->texCoordOffset[1].x = v * 0.6f, m->texCoordOffset[0].y = m->texCoordOffset[1].y = -v;
			return RE::BSVisit::BSVisitControl::kContinue;
		});
	}
}
void DoomYell(bool a_howl, float a_in, RE::Actor* a_who)
{
	struct Air { RE::NiPoint3 m; RE::NiMatrix3 r; bool first = false; };
	auto at = std::make_shared<Air>();
	const auto who = a_who ? a_who->GetHandle() : RE::ActorHandle{};
	Begin(-a_in, Pieces(Piece("yell_front", true), Piece("yell_veil", false)), [at, who, a_howl](Show& s, float) {
		constexpr float LIFE = 0.46f;
		if (s.t < 0.0f || s.At(1, 0.0f)) {   // (where the mouth is: it leaves from there and stays its own way)
			RE::Actor* w = who ? who.get().get() : RE::PlayerCharacter::GetSingleton();
			auto* cam = RE::PlayerCamera::GetSingleton();
			if (!w || !w->Is3DLoaded()) return false;
			at->first = !who && FirstPerson() && cam && cam->cameraRoot;
			const float z = w->GetAngleZ();
			RE::NiPoint3 f{ std::sin(z), std::cos(z), 0.07f };
			if (at->first) {
				const auto& c = cam->cameraRoot->world;
				f = { c.rotate.entry[0][1], c.rotate.entry[1][1], c.rotate.entry[2][1] };
				at->m = c.translate + f * 7.0f - RE::NiPoint3{ c.rotate.entry[0][2], c.rotate.entry[1][2], c.rotate.entry[2][2] } * 9.0f;
			} else {
				auto* o = w->Get3D(false);
				auto* h = o ? o->GetObjectByName("NPC Head [Head]") : nullptr;
				at->m = (h ? h->world.translate : w->GetPosition() + RE::NiPoint3{ 0, 0, 112.0f }) + RE::NiPoint3{ f.x, f.y, 0 } * 11.0f;
			}
			f.Unitize();
			at->r = Spellcraft::Facing(f);
		}
		const float f = std::max(0.0f, s.t) / LIFE, R = 10.0f + 270.0f * (1.0f - std::pow(1.0f - std::min(1.0f, f), 1.55f)), in = std::clamp(s.t / 0.015f, 0.0f, 1.0f);
		if (f > 1.35f) return false;
		s.p[0].Place(at->m, at->r, R / 100.0f);
		s.p[1].Place(at->m, at->r, R / 100.0f);
		s.p[1].Light(0.30f * std::pow(std::max(0.0f, 1.0f - f), 1.1f) * std::clamp(s.t / 0.02f, 0.0f, 1.0f));
		YellAir(s.p[0], s.t, f, (at->first ? 0.41f : 0.60f) * in);
		// (the dust: where the front has just met the ground - ahead of a roar, all round a howl)
		const auto when = [&](float r) { return LIFE * (1.0f - std::pow(std::max(0.0f, 1.0f - (r - 10.0f) / 270.0f), 1.0f / 1.55f)); };
		const RE::NiPoint3 fwd = at->r * RE::NiPoint3{ 0, 1, 0 };
		const float yaw = std::atan2(fwd.x, fwd.y);
		if (!a_howl) {
			int i = 10;
			for (const float g : { 55.0f, 125.0f, 200.0f }) if (s.At(i++, when(std::sqrt(g * g + 112.0f * 112.0f)))) { const RE::NiPoint3 d{ std::sin(yaw), std::cos(yaw), 0 }; Smoke("yell_dust", Floor(at->m + d * g), 0.8f + g / 250.0f, 1.0f, d); }
		} else for (int q = 0; q < 10; ++q) if (const float g = q < 5 ? 55.0f : 105.0f; s.At(10 + q, when(g / 0.55f))) {
			const float a = yaw + q * 1.2566f + (q < 5 ? 0.0f : 0.6283f);
			const RE::NiPoint3 d{ std::sin(a), std::cos(a), 0 };
			Smoke("yell_dust", Floor(at->m + d * g), 0.8f, 1.0f, d);
		}
		return true;
	});
}

// ---- the same front for Voice of the Mountain's heavy (his Keep, Dec 25, 18:24: the clip of tools/heaviesreel.py fus): from the chest, ahead of you, as wide and as far as what it hurts -
// FUS 5 m, FUS RO DAH 12 m (70 units to the metre) - and dust off the ground all over where it runs
namespace
{
	struct YellSize { float reach, life; int puffs; float puff; const char *front, *veil; };
	constexpr YellSize kYellSize[2]{ { 350.0f, 0.46f, 18, 1.0f, "yell_front_fus", "yell_veil_fus" }, { 840.0f, 0.56f, 32, 1.3f, "yell_front_roar", "yell_veil_roar" } };
}
float YellReaches(bool a_big, float a_dist)
{
	const auto& z = kYellSize[a_big ? 1 : 0];
	return z.life * (1.0f - std::pow(std::max(0.0f, 1.0f - std::max(0.0f, a_dist - 10.0f) / (z.reach - 10.0f)), 1.0f / 1.55f));
}
void YellBlast(bool a_big, const RE::NiPoint3& a_ground, const RE::NiPoint3& a_fwd)
{
	const YellSize* z = &kYellSize[a_big ? 1 : 0];
	const RE::NiPoint3 m = a_ground + a_fwd * 40.0f + RE::NiPoint3{ 0, 0, 92.0f };
	RE::NiPoint3 f = a_fwd + RE::NiPoint3{ 0, 0, 0.03f };
	f.Unitize();
	const RE::NiMatrix3 r = Spellcraft::Facing(f);
	struct Puff { float when; RE::NiPoint3 at, dir; float scale; };
	auto dust = std::make_shared<std::vector<Puff>>();
	const float yaw = std::atan2(a_fwd.x, a_fwd.y), half = a_big ? 1.0472f : 0.9250f;
	for (int i = 0; i < z->puffs; ++i) {
		const float g = std::sqrt(0.012f + 0.938f * (static_cast<float>(i) + Rnd(0.0f, 1.0f)) / static_cast<float>(z->puffs)) * z->reach, a = yaw + half * Rnd(-0.92f, 0.92f);
		const RE::NiPoint3 d{ std::sin(a), std::cos(a), 0 };
		dust->push_back({ YellReaches(a_big, std::sqrt(g * g + 92.0f * 92.0f)), RE::NiPoint3{ m.x, m.y, a_ground.z } + d * g, d, (0.55f + g / 900.0f) * z->puff });
	}
	Begin(0.0f, Pieces(Piece(z->front, true), Piece(z->veil, false)), [z, m, r, dust](Show& s, float) {
		const float f = std::max(0.0f, s.t) / z->life, R = 10.0f + (z->reach - 10.0f) * (1.0f - std::pow(1.0f - std::min(1.0f, f), 1.55f)), in = std::clamp(s.t / 0.015f, 0.0f, 1.0f);
		if (f > 1.35f) return false;
		for (auto& p : s.p) p.Place(m, r, R / 100.0f);
		s.p[1].Light(0.30f * std::pow(std::max(0.0f, 1.0f - f), 1.1f) * std::clamp(s.t / 0.02f, 0.0f, 1.0f));
		YellAir(s.p[0], s.t, f, (FirstPerson() ? 0.41f : 0.60f) * in);
		for (auto& d : *dust) if (d.when >= 0.0f && s.t >= d.when) d.when = -1.0f, Smoke("yell_puff", Floor(d.at), d.scale, 1.2f, d.dir);
		return true;
	});
}

// ---- Tier I, Afterimage: half a second behind you, your sword's shadow makes the same cut
void DoomAfterimage(std::function<void(const RE::NiPoint3&, const RE::NiPoint3&, const RE::NiMatrix3&)> a_hit)
{
	constexpr float LAG = 0.50f, HIT = 0.405f, k = 1.32f;
	Begin(0.0f, Pieces(Piece("shade_blade", false), Piece("shade_wake", false)), [a_hit](Show& s, float) {
		const Stand w = You(20.0f);
		const float ts = s.t - LAG;
		if (ts < 0.08f) return true;
		const float a = std::clamp((ts - 0.08f) / 0.10f, 0.0f, 1.0f), b = std::clamp((0.70f - ts) / 0.12f, 0.0f, 1.0f);
		if (s.At(1, 0.24f + LAG)) Sfx(gen::Sound::sx_shade_swing, nullptr, 0.95f, 0.05f);
		if (b > 0) CutPose(w, s.p[0], CutAngle(ts), 25.0f * k, k * std::max(0.02f, a * b)), s.p[0].Light(a * b);
		else if (s.At(2, 0)) s.p[0].Gone();
		const float cl = std::clamp((ts - 0.52f) / 0.40f, 0.0f, 1.0f), f = std::clamp((1.22f - CutAngle(ts)) / 2.5f, 0.0f, 1.0f);
		if (ts > 0.30f && cl < 1) WakePose(w, s.p[1], {}, 1.0f, f, cl);
		for (int i = 0; i < 5; ++i) if (f > 0.1f + 0.2f * i && s.At(10 + i, 0)) {   // (the smoke the cut leaves)
			const float an = 1.22f - 2.5f * (0.1f + 0.2f * i);
			Smoke("shade_trail", w.At(kSwp + kSide * (std::sin(an) * 108.0f) + kFwd * (std::cos(an) * 108.0f)), 1.0f, 1.6f, w.r * (kFwd * std::cos(an) + kSide * std::sin(an)));
		}
		if (s.At(3, HIT + LAG) && a_hit) a_hit(w.o, w.r * kFwd, w.r);
		return cl < 1.0f;
	});
}
void DoomBite(RE::Actor* a_f, const RE::NiMatrix3& a_r, bool a_first)
{
	ShadeBite(a_f, a_r, 1.0f);
	const RE::NiPoint3 c = FoeCentre(a_f);
	Sfx(gen::Sound::sx_shade_cut, &c, a_first ? 1.0f : 0.6f, 0.06f);
	if (a_first) Shake(0.45f, c, 0.25f);
}

// ---- (Noah, Dec 24, 01:05: "4. looks great approved. 5. also approved good work") the sword's two moves, number for number tools/doomgrasp.py
// Tier I, Grasping Dead: a hand of black stone up out of the ground behind the struck one, forearm first, closing round it as a fist does on a staff
namespace
{
	constexpr const char* kHandKeys[] = { "A0", "A1", "M0", "M1", "M2", "M3", "F00", "F01", "F02", "F10", "F11", "F12", "F20", "F21", "F22", "F30", "F31", "F32", "T0", "T1", "T2" };
	using Joint = std::pair<RE::NiPoint3, RE::NiPoint3>;
	RE::NiPoint3 Unit(RE::NiPoint3 v) { v.Unitize(); return v; }
	// every bone from its joint to the next, about the struck one's feet (y+ behind it); a_o 1 open .. 0 closed
	std::array<Joint, 21> HandJoints(float a_o)
	{
		std::array<Joint, 21> o;
		const RE::NiPoint3 W0{ 3, 40, 47 }, E{ -6, 92, -46 };
		o[0] = { E + RE::NiPoint3{ 7, 0, 0 }, W0 + RE::NiPoint3{ 4, 3, -2 } }, o[1] = { E + RE::NiPoint3{ -8, 4, 2 }, W0 + RE::NiPoint3{ -5, 4, -2 } };
		static const RE::NiPoint3 cd[3] = { Unit({ .10f, -1, .02f }), Unit({ -.93f, -.42f, -.03f }), Unit({ -.62f, .78f, -.05f }) };
		constexpr float LF[3] = { 35, 29, 24 }, kf[4] = { .90f, 1.0f, 1.05f, .98f };
		for (int f = 0; f < 4; ++f) {
			const RE::NiPoint3 K0{ 25, 17 - 1.5f * std::abs(f - 1.6f), 42 + 13.2f * f };
			const RE::NiPoint3 od[3] = { Unit({ .95f, .05f, .55f + .12f * f }), Unit({ .80f, -.10f, .85f }), Unit({ .55f, -.20f, 1 }) };
			o[2 + f] = { W0 + RE::NiPoint3{ 1 + f * .6f, -1, -5.0f + 4 * f }, K0 };
			RE::NiPoint3 p = K0;
			for (int q = 0; q < 3; ++q) {
				const float lag = std::clamp(a_o * (1 + .35f * q) + (a_o > 0 && a_o < 1 ? .10f * std::sin(f * 2.1f + q) : 0.0f), 0.0f, 1.0f);
				const RE::NiPoint3 n = p + Unit(cd[q] * (1 - lag) + od[q] * lag) * (LF[q] * kf[f]);
				o[6 + f * 3 + q] = { p, n }, p = n;
			}
		}
		static const RE::NiPoint3 ct[3] = { Unit({ -.72f, -.66f, .28f }), Unit({ .18f, -.97f, .16f }), Unit({ .92f, -.36f, -.02f }) }, ot[3] = { Unit({ -1, .1f, .55f }), Unit({ -.8f, -.2f, .9f }), Unit({ -.5f, -.4f, 1 }) };
		constexpr float LT[3] = { 30, 28, 25 };
		RE::NiPoint3 p = W0 + RE::NiPoint3{ -9, -8, 10 };
		for (int q = 0; q < 3; ++q) {
			const float lag = std::clamp(a_o * (1 + .3f * q), 0.0f, 1.0f);
			const RE::NiPoint3 n = p + Unit(ct[q] * (1 - lag) + ot[q] * lag) * LT[q];
			o[18 + q] = { p, n }, p = n;
		}
		return o;
	}
	void HandPose(Piece& a_pc, float a_open, float a_up, float a_sq, float t)
	{
		const auto J = HandJoints(a_open);
		const RE::NiPoint3 off = RE::NiPoint3{ 0, .40f, -.92f } * (165.0f * (1 - a_up));
		for (int i = 0; i < 21; ++i) {
			const auto& [a, b] = J[i];
			const RE::NiPoint3 z = Unit(b - a), m = (a + b) * 0.5f;
			RE::NiPoint3 c = RE::NiPoint3{ 0, i < 2 ? 40.0f : 2.0f, m.z } - m;
			if (c.Length() <= 1) c = { 0, -1, 0 };
			RE::NiPoint3 x = Unit(c - z * c.Dot(z));
			x += z.Cross(x) * (.02f * a_sq * std::sin(t * 29 + i));
			a_pc.Set(kHandKeys[i], a + off + RE::NiPoint3{ 0, .5f * a_sq * std::sin(t * 33 + i * 1.3f), 0 }, Cols(x, z.Cross(x), z), 1.0f);
		}
	}
}
void DoomGrasp(RE::Actor* a_f, float a_hold)
{
	if (!a_f) return;
	constexpr float SH = 0.19f;
	auto* pl = RE::PlayerCharacter::GetSingleton();
	const RE::NiPoint3 k = Floor(a_f->GetPosition());
	const Stand w = Before(k, k - pl->GetPosition());
	const float kz = std::clamp(a_f->GetScale() * std::max(60.0f, a_f->GetHeight()) / 128.0f, 0.7f, 1.8f);   // (as big as the one it holds)
	auto h = a_f->GetHandle();
	Begin(-0.065f, Pieces(Piece("grasp_hand", true), Piece("grasp_glow", false), Piece("grasp_crack", false), Piece("grasp_wisps", false)), [w, h, kz, k, rel = SH + a_hold](Show& s, float) mutable {
		const float a = s.t;
		if (a <= 0) return true;
		if (auto q = h.get(); a < rel && (!q || q->IsDead())) rel = std::min(rel, a);   // (it died in its grip: the hand has nothing left to hold)
		const float up = 1 - std::pow(1 - std::clamp(a / .13f, 0.0f, 1.0f), 3.0f), cl = std::pow(std::clamp((a - .09f) / (SH - .09f), 0.0f, 1.0f), 2.2f), dn = std::clamp((a - rel) / .50f, 0.0f, 1.0f);
		const float sq = a > SH ? (.6f + .4f * std::sin(a * 5)) * (1 - dn) : 0.0f;
		const RE::NiPoint3 root = w.At({ 0, 62 * kz, 0 }), chest = k + RE::NiPoint3{ 0, 0, 60 * kz };
		if (s.At(1, 0)) {
			Sfx(gen::Sound::sx_gr_burst, &k, 1.0f, 0.05f);
			Shake(0.40f, k, 0.3f);
			Smoke("grasp_dust", k, kz, 2.4f, w.r * kFwd);
			ThrowStones(root, 260.0f, 0.7f);
		}
		if (s.At(2, SH)) Sfx(gen::Sound::sx_gr_clench, &k, 1.0f, 0.05f), Shake(0.55f, k, 0.3f), FlashLight(gen::kLightGhost, chest, 0.35f, 1.1f, 0.2f);
		if (s.At(3, rel)) Sfx(gen::Sound::sx_gr_crumble, &k, 0.9f, 0.05f), Smoke("grasp_crumble", k, kz, 2.4f, w.r * kFwd), s.p[3].Pour(false);
		const RE::NiMatrix3 r = w.r * Yaw(-.18f);
		if (dn < 1) {
			const float open = 1 - cl + .7f * std::pow(dn, .7f), u = up * (1 - std::pow(dn, 1.6f));
			for (int i = 0; i < 2; ++i) HandPose(s.p[i], open, u, sq, a), s.p[i].Place(k, r, kz);
			s.p[1].Light((.55f + (a > SH ? .7f * std::exp(-(a - SH) * 5) : 0.0f)) * (1 - dn));
		} else if (s.At(4, 0)) s.p[0].Gone(), s.p[1].Gone();
		s.p[2].Light((.07f * std::exp(-a * 2.2f) + .02f) * (1 - dn));
		s.p[2].Place(root + RE::NiPoint3{ 0, 0, 1.5f }, LandLie(root, 60.0f) * w.r * Yaw(.7f), .8f * kz * std::min(1.0f, a * 12));
		if (a > .06f) s.p[3].Place(k, w.r, kz);
		return a < rel + 1.6f;
	});
}

// ---- Tier II, Black Tide: a low breaking wave of black smoke, run eight metres ahead of the blade
void DoomTideTook(RE::Actor* a_f)
{
	const RE::NiPoint3 c = FoeCentre(a_f);
	Smoke("shade_smoke", c - RE::NiPoint3{ 0, 0, 25 }, 0.5f, 1.4f);
	Shake(0.22f, c, 0.15f);
}
void DoomTide(std::function<void(const RE::NiPoint3&, const RE::NiPoint3&, float, float)> a_over)
{
	constexpr float T0 = 0.52f, RUN = 0.92f, D0 = 70.0f, D1 = 610.0f;
	const Stand w = You(0.0f);
	const float wall = SolidHit(w.At({ 0, 0, 50 }), w.At({ 0, D1 + 60, 50 })), reach = wall <= 1.0f ? std::max(D0 + 30.0f, wall * (D1 + 60) - 45.0f) : D1;
	auto yAt = [](float a) { return D0 + (D1 - D0) * (1 - std::pow(1 - std::clamp(a / RUN, 0.0f, 1.0f), 1.55f)); };
	const float run = reach >= D1 ? RUN : RUN * (1 - std::pow(1 - (reach - D0) / (D1 - D0), 1 / 1.55f));   // (a wall in the way: it breaks there)
	Begin(0.15f, Pieces(Piece("tide_wave", false), Piece("tide_smoke", false)), [w, yAt, run, a_over, was = 0.0f](Show& s, float) mutable {
		constexpr int NT = 11;
		const float a = s.t - T0;
		if (s.At(1, T0)) {
			Sfx(gen::Sound::sx_td_slam, nullptr, 0.95f, 0.03f), Sfx(gen::Sound::sx_td_wave, nullptr, 1.0f, 0.03f);
			Shake(0.85f, w.o, 0.5f);
			const RE::NiPoint3 g = Floor(w.At({ 0, D0 - 10, 0 }));
			Smoke("tide_slam", g, 1.0f, 2.6f, w.r * kFwd);
			ThrowStones(g, 280.0f, 0.9f);
			FlashLight(gen::kLightGhost, g + RE::NiPoint3{ 0, 0, 50 }, 0.4f, 1.4f, 0.2f);
		}
		if (a <= 0) return true;
		const float y = yAt(std::min(a, run)), dn = std::clamp((a - run + .06f) / .42f, 0.0f, 1.0f), wd = .42f + .58f * Sm(a / .45f), g = Sm(a / .16f);
		for (auto [i, d, x] : { std::tuple{ 0, 230.0f, -60.0f }, { 1, 400.0f, 70.0f }, { 2, 540.0f, -20.0f } }) if (y >= d && s.At(10 + i, 0)) ThrowStones(Floor(w.At({ x, d, 0 })), 190.0f, 0.55f);
		const RE::NiPoint3 at = Floor(w.At({ 0, y, 0 }));
		const RE::NiMatrix3 lie = LandLie(at, 110.0f) * w.r;
		RE::NiMatrix3 wide = lie;
		for (int i = 0; i < 3; ++i) wide.entry[i][0] *= wd;
		if (dn < 1) {
			for (int k = 0; k < NT; ++k) {
				const float ph = k * 1.7f, h = g * (1 - std::pow(dn, 1.3f)) * (1 + .15f * std::sin(a * 13 + ph) + .08f * std::sin(a * 23 + 2 * ph));
				const std::string nm = fmt::format("T{}", k);
				RE::NiMatrix3 m;
				m.entry[1][1] = 1 + .5f * dn, m.entry[2][2] = std::max(.01f, h);
				s.p[0].Set(nm, s.p[0].Rest(nm) + RE::NiPoint3{ 0, 8 * std::sin(a * 9 + ph) + 14 * dn, 0 }, m, 1.0f);
			}
			s.p[0].Light(1 - dn);
			s.p[0].Place(at + lie * RE::NiPoint3{ 0, 46 * dn, -1 }, wide, 1.0f);
		} else if (s.At(2, 0)) s.p[0].Gone();
		s.p[1].Place(at, wide, 1.0f);
		if (s.At(3, T0 + std::max(0.05f, run - 0.05f))) s.p[1].Pour(false);
		if (s.At(4, T0 + run)) Smoke("tide_fall", at, 1.0f, 2.8f, w.r * kFwd);
		if (a_over && y > was) a_over(w.o, w.r * kFwd, was, y), was = y;
		return a < run + 1.4f;
	});
}

// ---- Tier II, Long Cut: a blade of shadow nine metres long gathers over your shoulder, hangs, and comes down through everything ahead
void DoomLongCut(std::function<void(const RE::NiPoint3&, const RE::NiPoint3&)> a_slam)
{
	constexpr float T1 = 0.79f;
	const Stand w = You(0.0f);
	auto fall = [](float t) { if (t < 0.62f) return 1.46f + 0.20f * Sm(t / 0.62f); const float u = std::clamp((t - 0.62f) / 0.17f, 0.0f, 1.0f); return 1.66f - 1.675f * std::pow(u, 2.1f); };
	Begin(0.15f, Pieces(Piece("long_blade", false), Piece("long_split", false)), [w, fall, a_slam](Show& s, float) {
		constexpr int NB = 12, NC = 12;
		const float t = s.t, a = t - T1, ang = fall(t), form = Sm((t - 0.22f) / 0.36f), cr = std::clamp((a - 0.42f) / 0.55f, 0.0f, 1.0f), dn = std::clamp((t - 0.62f) / 0.17f, 0.0f, 1.0f);
		if (s.At(1, 0.20f)) Sfx(gen::Sound::sx_long_fall, nullptr, 1.0f);
		if (form > 0 && cr < 1) {
			const RE::NiPoint3 ax{ 0, std::cos(ang), std::sin(ang) }, lead{ 0, std::sin(ang), -std::cos(ang) };
			const RE::NiPoint3 piv = RE::NiPoint3{ 0, 130, 60 } * (1 - dn) + RE::NiPoint3{ 0, 40, 16 } * dn + RE::NiPoint3{ 0, 0, a > 0 ? 1.3f * std::sin(a * 90) * std::exp(-a * 14) : 0.0f };
			for (int k = 0; k < NB; ++k) {
				const float q = (k + 0.5f) / NB, g = std::clamp(form * 1.5f - q * 0.5f, 0.0f, 1.0f), d = std::clamp(cr * 1.8f - 0.8f * (1 - q) - 0.15f * ((k * 5) % 3), 0.0f, 1.0f);
				const std::string nm = fmt::format("B{}", k);
				s.p[0].Set(nm, s.p[0].Rest(nm) + RE::NiPoint3{ std::sin(k * 2.7f) * 26 * d, 0, std::cos(k * 1.9f) * 20 * d }, AboutAxis({ std::sin(k * 2.1f), 0.4f, std::cos(k * 1.7f) }, 0.8f * d), std::sqrt(g) * std::pow(1 - d, 0.8f));
			}
			s.p[0].Light(form * (1 - cr) * (1 + (a > 0 ? 1.2f * std::exp(-a * 7) : 0.0f)));
			s.p[0].Place(w.At(piv), w.r * PoseR(ax, lead), 1.0f);
			if (a > 0.40f && s.At(2, 0)) s.p[0].Pour(false);
		} else if (cr >= 1 && s.At(3, 0)) s.p[0].Gone();
		if (s.At(4, T1)) {
			Sfx(gen::Sound::sx_long_slam, nullptr, 1.0f);
			Shake(0.9f, w.o, 0.55f);
			Smoke("long_dust", w.At({ 0, 40, 0 }), 0.8f, 2.8f, w.r * kFwd);
			for (auto [y, v] : { std::pair{ 170.0f, 300.0f }, { 360.0f, 340.0f }, { 560.0f, 300.0f } }) ThrowStones(Floor(w.At({ 0, y, 0 })), v, 1.0f);
			for (auto [y, z] : { std::pair{ 230.0f, 1.0f }, { 520.0f, 0.8f } }) Burst("long_hit", Floor(w.At({ 0, y, 0 })) + RE::NiPoint3{ 0, 0, 20 }, w.r * Yaw(y), 0.45f * z, 1.2f * z, 0.22f, 1.0f), FlashLight(gen::kLightGhost, w.At({ 0, y - 40, 60 }), 0.5f, 1.8f, 0.2f);
			if (a_slam) a_slam(w.o, w.r * kFwd);
		}
		if (s.At(5, T1 + 0.46f)) Smoke("long_crumble", w.At({ 0, 40, 0 }), 0.8f, 2.6f, w.r * kFwd);
		if (a >= 0) {
			const float e = std::clamp(a / 0.13f, 0.0f, 1.0f), cl = std::clamp((a - 1.45f) / 0.55f, 0.0f, 1.0f);
			for (int k = 0; k < NC; ++k) {
				const float q = static_cast<float>(k) / NC;
				const std::string nm = fmt::format("C{}", k);
				s.p[1].Set(nm, s.p[1].Rest(nm) - RE::NiPoint3{ 0, 0, 4.0f * std::clamp(cl * 1.5f - 0.5f * q, 0.0f, 1.0f) }, RE::NiMatrix3{}, std::max(0.002f, std::clamp((e - q) * NC * 0.8f, 0.0f, 1.0f)));
			}
			s.p[1].Light((1.25f * std::exp(-a * 2.2f) + 0.5f) * (1 - cl));
			// (laid along the ground: tipped to the slope between your feet and its far end)
			const RE::NiPoint3 a0 = Floor(w.At({ 0, 60, 0 })), a1 = Floor(w.At({ 0, 600, 0 }));
			s.p[1].Place(a0 + RE::NiPoint3{ 0, 0, 2.0f }, Spellcraft::Facing(a1 - a0), 1.0f);
			return cl < 1.0f;
		}
		return true;
	});
}

// ---- Legendary, Doom: the sword woken - lightning crawling on the blade, smoke pouring off it - for as long as it stays so
namespace { std::array<Piece, 2> g_doomWake; bool g_doomOn = false; float g_doomT = 0; }
void DoomAwake(bool a_on)
{
	if (a_on == g_doomOn) return;
	g_doomOn = a_on, g_doomT = 0;
	if (a_on) {
		for (auto& p : g_doomWake) p = Piece("doom_wake", false);
		Sfx(gen::Sound::sx_doom_toll, nullptr, 1.0f);
		auto* pl = RE::PlayerCharacter::GetSingleton();
		if (auto* root = pl->Get3D(FirstPerson())) if (auto* n = root->GetObjectByName("WEAPON")) Smoke("doom_burst", FirstPerson() ? ViewmodelToWorld(n->world.translate) : n->world.translate, 0.8f, 2.0f, { n->world.rotate.entry[0][1], n->world.rotate.entry[1][1], n->world.rotate.entry[2][1] });
		Shake(0.45f, pl->GetPosition(), 0.4f);
	} else {
		for (auto& p : g_doomWake) p.Gone(), p = Piece{};
		Audio::LoopStop(0x444F4F4Dull, 300);
	}
}
void TickDoomWake(float a_delta)
{
	if (!g_doomOn) return;
	auto* p = RE::PlayerCharacter::GetSingleton();
	if (!p || !p->Is3DLoaded()) return;
	g_doomT += a_delta;
	const bool out = p->AsActorState()->IsWeaponDrawn() && Classes::SwordClass(p->GetEquippedObject(false)) == 3;
	const float fl = std::exp(-g_doomT * 2.6f) * (0.8f + 0.2f * std::sin(g_doomT * 40));
	for (int v = 0; v < 2; ++v) {
		auto& pc = g_doomWake[v];
		auto* root = p->Get3D(v == 1);
		auto* wn = root ? root->GetObjectByName("WEAPON") : nullptr;
		auto* node = wn ? wn->AsNode() : nullptr;
		if (!pc.own.obj) continue;
		if (!out || !node) { pc.own.Detach(); continue; }
		if (pc.own.obj->parent != node) { pc.own.Attach(node), pc.own.obj->local = RE::NiTransform{}, StartFromNow(pc.own.obj.get()); }
		RE::BSVisit::TraverseScenegraphObjects(pc.own.obj.get(), [](RE::NiAVObject* x) { if (netimmerse_cast<RE::NiParticleSystem*>(x)) x->GetFlags().set(RE::NiAVObject::Flag::kAlwaysDraw); return RE::BSVisit::BSVisitControl::kContinue; });
		pc.Light(std::min(1.0f, g_doomT * 6) * (0.6f + 0.7f * fl));
	}
	if (out && g_doomT > 0.5f) { if (!Audio::Looping(0x444F4F4Dull)) Audio::LoopAt(0x444F4F4Dull, gen::Sound::sx_doom_loop, p->GetPosition(), 0.4f); Audio::LoopMove(0x444F4F4Dull, p->GetPosition()); }
	else Audio::LoopStop(0x444F4F4Dull, 300);
}

// ---- Creeping Dark: black stone thorns tearing up out of the ground, one stand after another, straight ahead
void DoomThorns(const RE::NiPoint3& a_from, const RE::NiPoint3& a_fwd, int a_n, float a_hold, std::function<void(int, const RE::NiPoint3&)> a_rise)
{
	constexpr float T0 = 0.55f;
	const Stand w = Before(a_from, a_fwd);
	const int n = std::clamp(a_n, 1, 15);
	std::vector<Piece> pc;
	std::vector<RE::NiPoint3> at;
	for (int k = 0; k < n; ++k) {
		const RE::NiPoint3 g = Floor(w.At({ doom::kThornAt[k][0], doom::kThornAt[k][1], 0 }));
		if (k && std::abs(g.z - at.back().z) > 110.0f) break;   // (a wall or a drop: the line ends there)
		pc.emplace_back(fmt::format("thorn_c{}", k).c_str(), true), at.push_back(g);
	}
	Sfx(gen::Sound::sx_sh_thorns, nullptr, 1.0f);
	Begin(T0 - 0.05f, std::move(pc), [w, n, at, a_hold, a_rise](Show& s, float) {
		bool live = false;
		for (int k = 0; k < static_cast<int>(at.size()); ++k) {
			const float born = T0 + 0.045f + k * 0.034f, a = s.t - born;
			if (a <= 0) { live = true; continue; }
			if (s.At(100 + k, 0)) {
				Smoke("thorn_dust", at[k], 0.8f, 2.0f);
				Shake(0.30f * (1.0f - k / 26.0f), at[k], 0.18f);
				if (k % 4 == 0) ThrowStones(at[k], 250.0f + 14.0f * k, 1.0f);
				if (k % 3 == 0) FlashLight(gen::kLightGhost, at[k] + RE::NiPoint3{ 0, 0, 70.0f }, 0.35f, 0.8f, 0.1f);
				const auto m = g_grows.size();
				SplitGround("thorn_crack", at[k], 1.0f, 0.07f, a_hold, 0.45f);
				if (g_grows.size() == m + 1) g_grows.back().light0 = 0.10f;
				if (a_rise) a_rise(k, at[k]);
			}
			const float end = a_hold + 0.025f * (n - k), dn = std::clamp((a - end) / 0.45f, 0.0f, 1.0f);
			if (dn > 0 && s.At(200 + k, 0)) Smoke("thorn_fall", at[k], 0.8f, 2.0f);
			for (int j = 0; j < 6; ++j) {
				const auto& th = doom::kThorns[k][j];
				const float b = a - th.dl, u = std::clamp(b / 0.075f, 0.0f, 1.0f);
				const float up = std::pow(u, 0.6f) + 0.10f * std::sin(std::clamp((b - 0.05f) / 0.16f, 0.0f, 1.0f) * kPi) - dn * dn * 1.25f;
				s.p[k].Set(fmt::format("T{}", j), RE::NiPoint3{ th.ax, th.ay, th.az } * (-th.h * 1.02f * (1.0f - up)), RE::NiMatrix3{}, b <= 0 || dn >= 1 ? 0.001f : 1.0f);
			}
			if (dn < 1) s.p[k].Place(at[k], w.r, 1.0f), live = true;
			else if (s.At(300 + k, 0)) s.p[k].Gone();
		}
		return live;
	});
}
void DoomThornBite(RE::Actor* a_f) { Burst("shade_hit", FoeCentre(a_f), Yaw(Rnd(0, 6.28f)), 0.4f, 1.0f, 0.2f, 0.55f); }

// ---- Black Wings: great wings of black feathers open behind you, beat once, and you are through them
void DoomWings(float a_dist, std::function<void(const RE::NiPoint3&, const RE::NiPoint3&, const RE::NiPoint3&)> a_pass, std::function<void()> a_end)
{
	constexpr float T0 = 0.60f, T1 = 0.94f, kGo = 0.38f;
	const Stand w = You(0.0f);
	const RE::NiPoint3 fwd = w.r * kFwd;
	// (how far the world lets you: never into a wall, felt for at the knee and the chest)
	float dist = a_dist;
	for (const float z : { 45.0f, 95.0f }) { const RE::NiPoint3 a = w.o + RE::NiPoint3{ 0, 0, z }; dist = std::min(dist, std::min(1.0f, SolidHit(a, a + fwd * (a_dist + 45.0f))) * (a_dist + 45.0f) - 45.0f); }
	dist = std::max(0.0f, dist);
	Sfx(gen::Sound::sx_sh_wings, nullptr, 1.0f);
	struct Go { float y = 0; float z = 0; bool set = false; };
	auto go = std::make_shared<Go>();
	Begin(0.38f, Pieces(Piece("wing_R", true), Piece("wing_L", true), Piece("wing_shedR", false), Piece("wing_shedL", false)), [w, fwd, dist, a_pass, a_end, go](Show& s, float) {
		auto* p = RE::PlayerCharacter::GetSingleton();
		const float t = s.t, y = dist * Sm(std::pow(std::clamp((t - T0) / kGo, 0.0f, 1.0f), 0.85f));
		if (!go->set) go->z = p->GetPosition().z, go->set = true;
		if (s.At(1, T0)) {
			Smoke("wing_burst", p->GetPosition() + RE::NiPoint3{ 0, 0, 70.0f } - fwd * 10.0f, FirstPerson() ? 0.4f : 0.8f, 2.0f, fwd);
			Shake(0.27f, p->GetPosition(), 0.3f);
			ThrowStones(w.o, 190.0f, 1.0f);
		}
		if (y > go->y + 0.5f) {
			const RE::NiPoint3 from = w.o + fwd * go->y;
			RE::NiPoint3 to = w.o + fwd * y, g;
			if (FloorUnder({ to.x, to.y, go->z }, 80.0f, 160.0f, g) && g.z < go->z + 75.0f) go->z = std::max(g.z, go->z - 40.0f);   // (over a rise, down a step)
			to.z = go->z + 2.0f;
			p->SetPosition(to, true);
			if (a_pass) a_pass({ from.x, from.y, to.z }, to, fwd);
			go->y = y;
		}
		if (s.At(2, T1 + 0.10f) && a_end) a_end();
		if (s.At(3, T1 + 0.24f)) Smoke("wing_burst", p->GetPosition() + RE::NiPoint3{ 0, 0, 84.0f } - fwd * 26.0f, FirstPerson() ? 0.22f : 0.45f, 2.0f, fwd), s.p[2].Pour(false), s.p[3].Pour(false);
		const float op = Sm((t - 0.22f) / 0.24f) * (1 - Sm((t - T1 - 0.22f) / 0.28f)), dash = std::exp(-std::pow((t - T0 - 0.17f) / 0.16f, 2.0f));
		float a = -0.75f + 0.35f * Sm((t - 0.22f) / 0.2f) - 0.55f * std::exp(-std::pow((t - T0 + 0.04f) / 0.07f, 2.0f)) + 1.5f * Sm((t - T0) / 0.12f) * (1 - Sm((t - T0 - 0.14f) / 0.22f));
		const bool fp = FirstPerson();
		if (fp) a = a * 0.60f + 0.70f;
		const float yaw = p->GetAngleZ();
		const Stand me = Before(p->GetPosition(), { std::sin(yaw), std::cos(yaw), 0 });
		if (op > 0.02f) {
			auto sw = [&](float q) { return a * (0.55f + 0.45f * q) - 0.55f * q * q * (a + 0.4f) * (t > T0 ? 1.0f : 0.3f) + 0.05f * std::sin(t * 9 - q * 4) - (1 - op) * 0.9f * q; };
			for (int side = 0; side < 2; ++side) {
				const float sg = side == 0 ? 1.0f : -1.0f;
				float was = 0;
				for (int i = 0; i < doom::kWingParts; ++i) {
					const float an = sw((i + 0.5f) / doom::kWingParts);
					const std::string nm = fmt::format("W{}", i);
					s.p[side].Set(nm, s.p[side].Rest(nm), Yaw(sg * (an - was)), 1.0f);
					was = an;
				}
				const float k = (fp ? 0.62f : 0.86f) * (0.35f + 0.65f * op);
				s.p[side].Place(me.At({ sg * (fp ? 30.0f : 5.0f), fp ? 26.0f : -13.0f, 92.0f - 10.0f * dash - (fp ? 14.0f : 0.0f) }), me.r, k);
				if (!fp || op > 0.25f) s.p[2 + side].Place(me.At({ 0, fp ? -40.0f : -10.0f, 96 }), me.r * Yaw(sg * a * 0.8f), 1.0f);
			}
		} else if (t > T1) for (int side = 0; side < 2; ++side) if (s.At(4 + side, 0)) s.p[side].Gone();
		return t < T1 + 1.6f;
	});
}
void DoomWingBite(RE::Actor* a_f, float a_side)
{
	const RE::NiPoint3 c = FoeCentre(a_f);
	Burst("wing_hit", c, Yaw(a_side * 0.3f - RE::PlayerCharacter::GetSingleton()->GetAngleZ()), 0.5f, 1.0f, 0.22f, 1.0f);
	Smoke("raven_burst", c, 0.7f, 2.0f);
	FlashLight(gen::kLightGhost, c, 0.22f, 0.8f, 0.0f);
	Sfx(gen::Sound::sx_sh_wingcut, &c, 0.65f, 0.06f);
	Shake(0.27f, c, 0.2f);
}

// ---- Raven Storm: black ravens out of the smoke at your mouth, up and round, each down on its own one
namespace
{
	// a natural cubic through its points (the clips' own paths)
	struct Spline
	{
		std::vector<float>        u;
		std::vector<RE::NiPoint3> p, m;
		Spline(std::vector<float> a_u, std::vector<RE::NiPoint3> a_p) : u(std::move(a_u)), p(std::move(a_p)), m(p.size())
		{
			const int n = static_cast<int>(p.size());
			std::vector<float> c(n, 0.0f);
			for (int i = 1; i < n - 1; ++i) {
				const float h0 = u[i] - u[i - 1], h1 = u[i + 1] - u[i], q = 2 * (h0 + h1) - h0 * c[i - 1];
				c[i] = h1 / q;
				m[i] = (((p[i + 1] - p[i]) * (1 / h1) - (p[i] - p[i - 1]) * (1 / h0)) * 6.0f - m[i - 1] * h0) * (1 / q);
			}
			for (int i = n - 2; i > 0; --i) m[i] = m[i] - m[i + 1] * c[i];
		}
		RE::NiPoint3 At(float x, int d) const
		{
			int i = 0;
			while (i + 2 < static_cast<int>(u.size()) && x > u[i + 1]) ++i;
			const float h = u[i + 1] - u[i], a = (u[i + 1] - x) / h, b = (x - u[i]) / h;
			if (d == 0) return p[i] * a + p[i + 1] * b + (m[i] * (a * a * a - a) + m[i + 1] * (b * b * b - b)) * (h * h / 6);
			if (d == 1) return (p[i + 1] - p[i]) * (1 / h) + (m[i + 1] * (3 * b * b - 1) - m[i] * (3 * a * a - 1)) * (h / 6);
			return m[i] * a + m[i + 1] * b;
		}
	};
	struct Bird { RE::ActorHandle on; RE::NiPoint3 aim, from; float t0 = 0, T = 1; bool again = false, done = false; };
}
void DoomRavens(const std::vector<RE::ActorHandle>& a_on, std::function<RE::ActorHandle(RE::Actor*, bool)> a_strike)
{
	constexpr float T0 = 0.50f;
	const Stand w = You(0.0f);
	auto birds = std::make_shared<std::vector<Bird>>();
	std::vector<Piece> pc;
	for (int k = 0; k < static_cast<int>(a_on.size()); ++k) {
		Bird b{ a_on[k] };
		b.t0 = T0 + 0.035f * k, b.T = 1.35f + 0.05f * (k % 5) + 0.03f * k;
		auto f = a_on[k].get();
		b.aim = f ? FoeCentre(f.get()) : w.At({ Rnd(-300, 300), Rnd(500, 900), 40 });
		birds->push_back(b);
		pc.emplace_back("raven_bird", true), pc.emplace_back("raven_trail", false);
	}
	Sfx(gen::Sound::sx_sh_flock, nullptr, 1.0f);
	Smoke("wing_burst", w.At({ 0, 70, 100 }), 0.42f, 2.0f, w.r * kFwd);
	Shake(0.2f, w.o, 0.3f);
	Begin(T0 - 0.02f, std::move(pc), [w, birds, a_strike](Show& s, float) {
		const RE::NiMatrix3 inv = w.r.Transpose();
		bool live = false;
		for (int k = 0; k < static_cast<int>(birds->size()); ++k) {
			auto& b = (*birds)[k];
			if (b.done) { if (s.t < b.t0 + b.T + 1.2f) live = true; else if (s.At(500 + k, 0)) s.p[2 * k + 1].Gone(); continue; }
			live = true;
			const float u = (s.t - b.t0) / b.T;
			if (u <= 0) continue;
			auto f = b.on.get();
			if (f && !f->IsDisabled()) b.aim = FoeCentre(f.get());
			const RE::NiPoint3 e = inv * (b.aim - w.o);
			std::vector<RE::NiPoint3> P;
			std::vector<float> U;
			if (!b.again) {
				const RE::NiPoint3 q{ 0, 44, 108 };
				const float sd = (k % 2 ? -1.0f : 1.0f) * (1 + 0.35f * (k / 2)), h = e.z + 108.0f + 22.0f * (k % 4);
				P = { q, q + RE::NiPoint3{ sd * 46, 60, 30 }, q + RE::NiPoint3{ sd * 120, 170, 96.0f + (8 * k) % 30 }, { e.x * 0.6f + sd * 70, e.y * 0.72f, h + 40 }, { e.x + sd * 16, e.y - 60, h - 6 }, e };
				U = { 0, 0.14f, 0.36f, 0.64f, 0.84f, 1.0f };
			} else {
				const RE::NiPoint3 q = inv * (b.from - w.o);
				P = { q, q + RE::NiPoint3{ 40, 90, 90 }, (q + e) * 0.5f + RE::NiPoint3{ 20, 60, 170 }, e };
				U = { 0, 0.25f, 0.62f, 1.0f };
			}
			const Spline cs(U, P);
			if (u < 1) {
				const RE::NiPoint3 q = cs.At(u, 0), ac = cs.At(u, 2);
				RE::NiPoint3 v = cs.At(u, 1);
				v.Unitize();
				RE::NiPoint3 sid = v.Cross({ 0, 0, 1 });
				if (sid.Length() < 0.01f) sid = { 1, 0, 0 };
				sid.Unitize();
				const float bank = std::clamp(ac.Dot(sid) / 900.0f, -1.0f, 1.0f);
				const RE::NiPoint3 up = sid.Cross(v), xr = sid * std::cos(bank) - up * std::sin(bank);
				const RE::NiMatrix3 R = w.r * Cols(xr, v, xr.Cross(v));
				const float dive = Sm((u - 0.74f) / 0.12f), fl = 0.72f * std::sin(s.t * 15 + k * 1.9f) * (1 - 0.8f * dive) + 0.12f + 0.25f * dive, a2 = fl * 0.75f - 0.075f * std::cos(fl * 2), fold = 0.85f * dive;
				auto& pc = s.p[2 * k];
				for (const float sg : { 1.0f, -1.0f }) {
					const char* c = sg > 0 ? "R" : "L";
					pc.Set(std::string("In") + c, pc.Rest(std::string("In") + c), AboutAxis({ 0, 1, 0 }, -sg * fl), 1.0f);
					pc.Set(std::string("Out") + c, pc.Rest(std::string("Out") + c), AboutAxis({ 0, 1, 0 }, -sg * a2) * Yaw(-sg * 0.95f * fold), 1.0f);
				}
				const RE::NiPoint3 at = w.At(q);
				pc.Place(at, R, b.again ? 0.92f : 0.50f + 0.42f * Sm(u * 5));
				s.p[2 * k + 1].Place(w.At(q - v * 14.0f), R, 1.0f);
				continue;
			}
			// (it is in)
			const RE::NiPoint3 at = b.aim;
			Burst("raven_hit", at, Yaw(k * 0.7f), 0.45f, 0.85f, 0.22f, 1.0f);
			Smoke("raven_burst", at, 0.9f, 2.0f);
			if (k % 2 == 0) FlashLight(gen::kLightGhost, at, 0.22f, 0.9f, 0.0f);
			Sfx(gen::Sound::sx_sh_dive, &at, 0.7f, 0.05f);
			Shake(0.15f, at, 0.2f);
			RE::ActorHandle next = a_strike ? a_strike(f.get(), b.again) : RE::ActorHandle{};
			if (next && !b.again) b.on = next, b.from = at, b.t0 = s.t + 0.02f, b.T = 0.95f, b.again = true;   // (The flock returns)
			else b.done = true, s.p[2 * k].Gone(), s.p[2 * k + 1].Pour(false), b.t0 = s.t, b.T = 0;
		}
		return live;
	});
}

// ---- a body turned to living shadow: its own shape, solid black, a cold light along its outline (Shadow Twin, Nightfall)
namespace
{
	struct Shaded { RE::NiPointer<RE::BSGeometry> g; RE::BSLightingShaderMaterialBase* was; };
	std::unordered_map<RE::FormID, std::vector<Shaded>> g_shaded;
}
void ShadeBody(RE::Actor* a_a, bool a_on)
{
	if (!a_a) return;
	auto& had = g_shaded[a_a->GetFormID()];
	if (!a_on) {
		for (auto& s : had) {
			auto* lp = netimmerse_cast<RE::BSLightingShaderProperty*>(s.g->GetGeometryRuntimeData().shaderProperty.get());
			if (lp && s.was) lp->SetMaterial(s.was, true);
			if (s.was) s.was->~BSLightingShaderMaterialBase(), RE::free(s.was);
		}
		g_shaded.erase(a_a->GetFormID());
		static auto* rim = RE::TESDataHandler::GetSingleton()->LookupForm<RE::TESEffectShader>(gen::kShadeRim, gen::kPlugin);
		if (auto* pl = RE::ProcessLists::GetSingleton()) pl->ForEachShaderEffect([a_a](RE::ShaderReferenceEffect* e) {
			if (e && e->effectData == rim && e->target.get().get() == a_a) e->finished = true;
			return RE::BSContainer::ForEachResult::kContinue;
		});
		return;
	}
	static RE::NiPointer<RE::NiTexture> black;
	if (!black) RE::BSShaderManager::GetTexture("textures\\CurseOfAlduin\\fx\\shade_black.dds", true, black, false);
	if (!black) return;
	int n = 0;
	for (const bool first : { false, true }) {
		auto* root = first && !a_a->IsPlayerRef() ? nullptr : a_a->Get3D(first);
		if (!root) continue;
		RE::BSVisit::TraverseScenegraphGeometries(root, [&](RE::BSGeometry* g) {
			auto* lp = netimmerse_cast<RE::BSLightingShaderProperty*>(g->GetGeometryRuntimeData().shaderProperty.get());
			auto* m = lp ? static_cast<RE::BSLightingShaderMaterialBase*>(lp->material) : nullptr;
			if (!m || m->diffuseTexture.get() == black.get() || g->GetAppCulled()) return RE::BSVisit::BSVisitControl::kContinue;
			for (auto& s : had) if (s.g.get() == g) return RE::BSVisit::BSVisitControl::kContinue;
			auto* keep = static_cast<RE::BSLightingShaderMaterialBase*>(m->Create());
			auto* nm = static_cast<RE::BSLightingShaderMaterialBase*>(m->Create());
			if (!keep || !nm) return RE::BSVisit::BSVisitControl::kContinue;
			keep->CopyMembers(m), nm->CopyMembers(m);
			nm->diffuseTexture = RE::NiPointer<RE::NiSourceTexture>(static_cast<RE::NiSourceTexture*>(black.get()));
			nm->specularColor = { 0.55f, 0.72f, 0.95f }, nm->specularColorScale = 0.35f;
			lp->SetMaterial(nm, true);
			nm->~BSLightingShaderMaterialBase();
			RE::free(nm);
			had.push_back({ RE::NiPointer<RE::BSGeometry>(g), keep });
			++n;
			return RE::BSVisit::BSVisitControl::kContinue;
		});
	}
	if (n) logger::info("doom: {} turned to shadow ({} shapes)", a_a->GetName(), n);
	if (auto* rim = RE::TESDataHandler::GetSingleton()->LookupForm<RE::TESEffectShader>(gen::kShadeRim, gen::kPlugin)) a_a->ApplyEffectShader(rim, 20.0f);
}

// ---- Nightfall: the dark drawn in round you, your body gone to shadow, smoke coming off it as you walk
void DoomNight(std::function<bool()> a_on)
{
	constexpr float T0 = 0.50f, TH = T0 + 0.85f;
	Sfx(gen::Sound::sx_sh_night, nullptr, 1.0f);
	Begin(T0 - 0.05f, Pieces(Piece("night_gather", false), Piece("night_shed", false), Piece("twin_shed", false)), [a_on](Show& s, float) {
		auto*        p = RE::PlayerCharacter::GetSingleton();
		const float  a = s.t - T0;
		const RE::NiPoint3 at = p->GetPosition();
		const bool   on = a_on(), fp = FirstPerson();
		if (a < 1.1f) s.p[0].Place(at, RE::NiMatrix3{}, 1.0f);
		if (s.At(1, T0 + 0.95f)) s.p[0].Pour(false);
		if (s.At(2, T0 + 2.6f)) s.p[0].Gone();
		if (s.At(3, T0 + 0.45f)) ShadeBody(p, true);
		if (s.t > TH) for (int i : { 1, 2 }) {
			if (fp || !on) { if (s.p[i].own.obj && s.p[i].own.obj->parent) s.p[i].Gone(); }
			else s.p[i].Place(at + RE::NiPoint3{ 0, 0, 4 }, RE::NiMatrix3{}, 1.0f);
		}
		Hud::Shade(on ? Sm((a - 0.15f) / 0.7f) : 0.0f);
		if (!on && s.t > T0 + 0.5f) { ShadeBody(p, false), Hud::Shade(0.0f); return false; }
		return true;
	});
}
void DoomAmbush(RE::Actor* a_f, bool a_deep)
{
	const RE::NiPoint3 c = FoeCentre(a_f);
	const float        k = FirstPerson() ? 0.4f : 0.8f;
	Sfx(gen::Sound::sx_sh_ambush, &c, a_deep ? 1.0f : 0.6f);
	Shake(a_deep ? 0.9f : 0.4f, c, 0.5f);
	Smoke("ambush_burst", c, a_deep ? k : k * 0.6f, 2.0f);
	Smoke("wing_burst", RE::PlayerCharacter::GetSingleton()->GetPosition() + RE::NiPoint3{ 0, 0, 60.0f }, FirstPerson() ? 0.12f : 0.4f, 2.0f);
	Burst("shade_hit", c, Yaw(-RE::PlayerCharacter::GetSingleton()->GetAngleZ()), 0.5f, FirstPerson() ? 0.85f : 1.15f, 0.28f, 0.9f);
	FlashLight(gen::kLightGhost, c, 0.4f, a_deep ? 2.2f : 1.0f, 0.0f);
	if (a_deep) ThrowStones(Floor(a_f->GetPosition()), 210.0f, 1.0f);
}

// ---- Maw: a mouth of black stone and fangs opens in the ground, draws them in, swallows them, and bites shut
void DoomMaw(const RE::NiPoint3& a_at, float a_size, float a_open, bool a_hungry, std::shared_ptr<std::vector<float>> a_gulps, std::function<void(float)> a_tick, std::function<void()> a_bite)
{
	constexpr float T0 = 0.55f, TU = T0 + 0.08f;
	const float TB = TU + a_open;
	Sfx(gen::Sound::sx_sh_maw_rise, &a_at, 1.0f);
	const float yaw = Rnd(0, 6.28f);
	// (Dec 22, his game: on a slope its low side stood up like a drum - the mouth now lies with the ground it opens in, 25 degrees at the most)
	const RE::NiMatrix3 lie = LandLie(a_at, doom::kMawLip * a_size * 0.85f);   // (from the land itself: a ray down could meet one of the dead standing there)
	Begin(TU - 0.10f, Pieces(Piece("maw_body", true), Piece("maw_crack", false), Piece("maw_breath", false)), [=](Show& s, float) {
		const float t = s.t, a = t - TU, k0 = a_size;
		if (s.At(1, TU - 0.02f)) {
			Shake(0.45f, a_at, 0.6f);
			Smoke("maw_dust", a_at, 0.9f * k0, 2.6f);
			for (int i = 0; i < 4; ++i) ThrowStones(a_at + RE::NiPoint3{ std::cos(i * kPi / 2), std::sin(i * kPi / 2), 0 } * (doom::kMawLip * k0 * 0.9f), 210.0f, 1.0f);
			FlashLight(gen::kLightGhost, a_at + RE::NiPoint3{ 0, 0, 60.0f * k0 }, 0.3f, 1.4f, a_open);
		}
		if (a_tick) a_tick(a);
		for (int i = 0; i < static_cast<int>(a_gulps->size()); ++i) if (s.At(100 + i, 0)) Sfx(gen::Sound::sx_sh_maw_gulp, &a_at, 0.7f, 0.06f), Shake(0.12f, a_at, 0.15f);
		if (s.At(2, TB)) Sfx(gen::Sound::sx_sh_maw_bite, &a_at, 1.0f), Shake(0.85f, a_at, 0.55f), (a_bite ? a_bite() : void());
		if (s.At(3, TB + 0.06f)) {
			Smoke(a_hungry ? "maw_blast" : "maw_dust", a_at, a_hungry ? 0.9f * k0 : 0.45f * k0, 2.8f);
			if (a_hungry) for (int i = 0; i < 2; ++i) ThrowStones(a_at + RE::NiPoint3{ 0, 0, 40.0f }, 420.0f, 1.1f);
			FlashLight(gen::kLightGhost, a_at + RE::NiPoint3{ 0, 0, 90.0f }, 0.45f, a_hungry ? 2.8f : 1.6f, 0.0f);
		}
		if (s.At(4, TB + 0.75f)) Smoke("maw_dust", a_at, 0.45f * k0, 2.2f);
		s.p[1].Light((0.20f * std::exp(-std::max(a, 0.0f) * 1.4f) + 0.06f) * (1 - Sm((t - TB - 0.7f) / 0.6f)));
		s.p[1].Place(a_at + RE::NiPoint3{ 0, 0, 1.5f }, lie, std::min(1.0f, (a + 0.10f) * 7) * k0 * (1 - Sm((t - TB - 0.55f) / 0.7f)));   // (its cracks close as it sinks: their black never fades by light alone)
		if (t > TU + 0.4f && t < TB) s.p[2].Place(a_at, lie, k0);
		else if (t >= TB && s.At(5, 0)) s.p[2].Pour(false);
		const float sink = Sm((t - TB - 0.55f) / 0.65f);
		if (a > 0 && sink < 1) {
			const float up = Sm(a / 0.42f) + 0.06f * std::sin(std::clamp((a - 0.34f) / 0.3f, 0.0f, 1.0f) * kPi), sn = std::clamp((t - TB + 0.07f) / 0.07f, 0.0f, 1.0f), op = Sm((a - 0.22f) / 0.40f);
			float br = 0.012f * std::sin(t * 5.2f);
			for (float g : *a_gulps) br += 0.03f * std::exp(-std::pow((a - g) / 0.09f, 2.0f));
			const float z = -(doom::kMawHigh + 80) * (1 - up) - (doom::kMawHigh + 110) * sink;
			auto& m = s.p[0];
			m.Set("Lip", { 0, 0, z }, RE::NiMatrix3{}, (1 + br) * (1 - 0.12f * sn));
			m.Set("Pit", { 0, 0, std::min(0.0f, z) }, RE::NiMatrix3{}, 1.0f);
			for (int i = 0; i < static_cast<int>(std::size(doom::kFangs)); ++i) {
				const auto& f = doom::kFangs[i];
				const bool  big = i < 11;
				const float lean = f.lean + (big ? 1.35f : 0.5f) * (1 - op) + (big ? 0.50f : 0.3f) * sn - (big ? 0.10f : 0.0f) * op * (1 - sn) + 0.035f * std::sin(t * 7 + i), c = std::cos(f.a), n = std::sin(f.a);
				RE::NiMatrix3 Rz;
				Rz.entry[0][0] = -c, Rz.entry[0][1] = n, Rz.entry[1][0] = -n, Rz.entry[1][1] = -c;
				m.Set(fmt::format("F{}", i), { c * f.r * (1 - 0.34f * sn), n * f.r * (1 - 0.34f * sn), f.z }, Rz * AboutAxis({ 0, 1, 0 }, lean), 1.0f);
			}
			m.Place(a_at, lie * Yaw(yaw), k0);
		} else if (sink >= 1 && s.At(6, 0)) s.p[0].Gone();
		return t < TB + 2.6f;
	});
}

// ---- Shadow Twin: your whole shadow stands up beside you and fights as you do
namespace { RE::ObjectRefHandle g_twin; }
RE::Actor* DoomTwin() { auto r = g_twin.get(); auto* a = r ? r->As<RE::Actor>() : nullptr; return a && !a->IsDisabled() ? a : nullptr; }
void DoomTwinStand(std::function<bool()> a_on)
{
	auto* p = RE::PlayerCharacter::GetSingleton();
	if (!p || DoomTwin()) return;
	const RE::NiPoint3 kOff{ -84.0f, 30.0f, 0.0f };
	const Stand w = You(0.0f);
	auto r = p->PlaceObjectAtMe(p->GetActorBase(), false);
	auto* a = r ? r->As<RE::Actor>() : nullptr;
	if (!a) { logger::warn("doom: the twin could not be raised"); return; }
	g_twin = a->GetHandle();
	a->SetActivationBlocked(true);
	a->SetPosition(w.At(kOff), true);
	Sfx(gen::Sound::sx_sh_twin, nullptr, 1.0f);
	Shake(0.18f, w.o, 0.4f);
	ThrowStones(Floor(w.At(kOff)), 150.0f, 1.0f);
	Begin(0.0f, Pieces(Piece("twin_rise", false), Piece("twin_shed", false)), [a_on, kOff](Show& s, float) {
		auto* t = DoomTwin();
		auto* p = RE::PlayerCharacter::GetSingleton();
		const bool on = a_on() && t && p && !p->IsDead();
		if (!on) {
			if (t) Smoke("wing_burst", t->GetPosition() + RE::NiPoint3{ 0, 0, 70.0f }, 0.7f, 2.0f), g_shaded.erase(t->GetFormID()), Director::PurgeLater(t);
			g_twin = {};
			return false;
		}
		const Stand w = You(0.0f);
		RE::NiPoint3 at = w.At(kOff);
		if (SolidHit(p->GetPosition() + RE::NiPoint3{ 0, 0, 80.0f }, at + RE::NiPoint3{ 0, 0, 80.0f }) < 1.0f) at = w.At({ 0, -40, 0 });   // (a wall on that side: it stands at your back)
		RE::NiPoint3 g = at;
		if (FloorUnder(at, 80.0f, 150.0f, g)) at.z = g.z;
		const float up = Sm(s.t / 1.0f);
		at.z -= 134.0f * (1 - up);
		if (t->Is3DLoaded()) {
			if (s.At(1, 0.0f)) {
				if (auto* em = RE::ActorEquipManager::GetSingleton()) {   // (what you wear and hold)
					for (auto& [item, e] : p->GetInventory([](RE::TESBoundObject& o) { return o.IsArmor() || o.IsWeapon(); })) if (item && e.second && e.second->IsWorn()) {
						t->AddObjectToContainer(item, nullptr, 1, nullptr);
						em->EquipObject(t, item, nullptr, 1, nullptr, false, true, false, true);
					}
				}
				// (no blow touches it, and its own harm nothing - its blows are ours: src/DoomShouts.inl)
				if (auto* f = RE::IFormFactory::GetConcreteFormFactoryByType<RE::Script>()) if (auto* sc = f->Create()) { sc->SetCommand("setghost 1"); sc->CompileAndRun(t); delete sc; }
				t->AsActorValueOwner()->SetActorValue(RE::ActorValue::kAttackDamageMult, 0.0f);
			}
			static float again = 0;
			if (again -= 0.016f; again <= 0) again = 0.25f, ShadeBody(t, true);   // (each new piece as it is put on)
			t->SetAlpha(s.t < 0.15f ? 0.0f : 1.0f);
			if (p->AsActorState()->IsWeaponDrawn() != t->AsActorState()->IsWeaponDrawn()) if (static float dw = 0; (dw += 0.016f) > 0.6f) dw = 0, t->DrawWeaponMagicHands(p->AsActorState()->IsWeaponDrawn());
			// (it walks and turns as you do)
			for (const char* v : { "Speed", "SpeedSampled", "Direction", "SpeedDamped" }) if (float f = 0; p->GetGraphVariableFloat(v, f)) t->SetGraphVariableFloat(v, f);
			if (float sp = 0; p->GetGraphVariableFloat("Speed", sp)) if (static bool mv = false; (sp > 20.0f) != mv) mv = sp > 20.0f, t->NotifyAnimationGraph(mv ? "moveStart" : "moveStop");
			t->SetPosition(at, true);
			t->SetHeading(p->GetAngleZ());
		}
		if (s.t < 1.0f) s.p[0].Place(Floor(w.At(kOff)), RE::NiMatrix3{}, 1.0f);
		if (s.At(2, 0.9f)) s.p[0].Pour(false);
		if (s.t > 0.5f) s.p[1].Place(at, RE::NiMatrix3{}, 1.0f);
		return true;
	});
}
// your swing, made again by the twin a breath later; a_hit where its blade passes
void DoomTwinSwing(bool a_power, std::function<void(const RE::NiPoint3&, const RE::NiPoint3&, const RE::NiMatrix3&)> a_hit)
{
	auto* t = DoomTwin();
	if (!t) return;
	Tasks::Later(0.16f, [a_power] { if (auto* x = DoomTwin()) x->NotifyAnimationGraph(a_power ? "attackPowerStartInPlace" : "attackStart"); });
	Begin(0.0f, Pieces(Piece("shade_wake", false)), [a_power, a_hit](Show& s, float) {
		auto* x = DoomTwin();
		if (!x) return false;
		const float ts = s.t - 0.16f - (a_power ? 0.25f : 0.0f), z = x->GetAngleZ();
		const Stand w = Before(x->GetPosition(), { std::sin(z), std::cos(z), 0 });
		if (s.At(1, ts >= 0.24f ? 0.0f : 9e9f)) Sfx(gen::Sound::sx_shade_swing, nullptr, 0.8f, 0.05f);
		const float cl = std::clamp((ts - 0.50f) / 0.36f, 0.0f, 1.0f), f = std::clamp((1.22f - CutAngle(ts)) / 2.5f, 0.0f, 1.0f);
		if (ts > 0.30f && cl < 1) WakePose(w, s.p[0], RE::NiPoint3{ -3, -3, -3 }, 0.92f, f, cl);
		if (ts >= 0.405f && s.At(2, 0) && a_hit) a_hit(w.o, w.r * kFwd, w.r);
		return cl < 1.0f;
	});
}

// a set's own mist about its cloak or robe (told every frame which, or none)
void SetMist(const char* a_fx)
{
	static Piece pc;
	static std::string on;
	auto* p = RE::PlayerCharacter::GetSingleton();
	const bool show = a_fx && p && p->Is3DLoaded() && !FirstPerson() && !p->IsDead();
	if (!show) { if (pc.own.obj) pc.Gone(), pc = Piece{}; return; }
	if (pc.own.obj && on != a_fx) pc.Gone(), pc = Piece{};
	if (!pc.own.obj) pc = Piece(a_fx, false), on = a_fx;
	const float z = p->GetAngleZ();
	pc.Place(p->GetPosition(), Before({}, { std::sin(z), std::cos(z), 0 }).r, p->GetScale());
}

// a save come up: nothing of a scene, a shadow or a twin from before it stays
void DoomReset()
{
	for (auto& s : g_shows) for (auto& p : s->p) p.Gone();
	g_shows.clear(), g_shaded.clear(), g_twin = {};
	CrushReset();
	DoomAwake(false);
	Hud::Shade(0.0f);
	auto* pc = RE::PlayerCharacter::GetSingleton();
	if (auto* pl = RE::ProcessLists::GetSingleton()) for (auto& h : pl->highActorHandles) if (auto a = h.get(); a && pc && a.get() != pc && a->GetActorBase() == pc->GetActorBase() && !Party::IsFriend(a.get())) {
		logger::info("doom: a twin left in the save put away");
		Director::PurgeLater(a.get());
	}
}

void TickDoom(float a_delta)
{
	for (std::size_t i = 0; i < g_shows.size(); ++i) {   // (one may begin another as it runs)
		auto* s = g_shows[i].get();
		s->t += a_delta;
		if (!s->run(*s, a_delta)) { for (auto& p : s->p) p.Gone(); s->run = nullptr; }
	}
	std::erase_if(g_shows, [](const auto& s) { return !s->run; });
	TickDoomWake(a_delta);
}
