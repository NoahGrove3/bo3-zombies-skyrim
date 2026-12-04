// ================================================================ the workshop's own effects, baked (Noah, Nov 27 test of 3edd0b7: "I want the
// preview effects in this workshop to be exactly how it shows in game if not better") - each one the preview plays rendered frame by
// frame into one atlas (tools/fxbake.py, src/BakedFx.h). Here each is a card hung in the scene, turned every frame to face you
// upright (seen the same from every side - never edge-on), stepped through its atlas cell by cell from its first frame, once, and
// taken away at its end. Its material is its own copy, so two of the same burst play each their own frame.
// (included in Gun.cpp's namespace, after TickEBursts)

struct BakedOne
{
	Spellcraft::Fx fx;
	const baked::Def* d = nullptr;
	RE::NiPoint3 at;
	float t = 0, delay = 0, k = 1.0f, fade = 1.0f;
	std::vector<RE::BSEffectShaderMaterial*> mats;
	bool done = false;
};
std::vector<BakedOne> g_baked;
const baked::Def* BakedDef(std::string_view a_name)
{
	for (const auto& d : baked::kDefs) if (d.name == a_name) return &d;
	return nullptr;
}
// ---- (Noah, Dec 3: the moves' effects "low quality and blurry", "most of them are invisible"; his pick, "Our own 3D effects") the
// class moves' impact, pillar and nova now real 3D models of the preview (tools/movefx.py), grown and faded by GrowEx, in place of
// their baked cards: the pieces, sizes and times are tools/movefx_check.py's MV_SEQ, which draws each beside the workshop's preview.
// The baked cards stay for what isn't remade yet (the flasks, the spikes, the mists, the drains, the wind's pillar).
std::string MvModel(const char* a_part, std::string_view a_el) { return fmt::format("CurseOfAlduin\\mv\\mv_{}_{}.nif", a_part, a_el); }
bool MvElement(std::string_view a_el)
{
	for (const char* e : { "fire", "frost", "shock", "holy", "arcane", "shadowfire", "spirit" }) if (a_el == e) return true;
	return false;
}
void MvArcs(const RE::NiPoint3& a_c, float a_r, int a_n)   // (shock's bolts, as the preview's: short arcs thrown out from the heart)
{
	std::uniform_real_distribution<float> u(-1.0f, 1.0f);
	for (int i = 0; i < a_n; ++i) {
		RE::NiPoint3 d{ u(g_rng), u(g_rng), u(g_rng) * 0.6f };
		if (d.Length() < 0.2f) d = { 1.0f, 0.0f, 0.0f };
		d.Unitize();
		LightningArc(a_c, a_c + d * a_r, 0.03f * static_cast<float>(i));
	}
}
void MvImpact(std::string_view a_el, const RE::NiPoint3& a_c, float a_m)
{
	const float yaw = std::uniform_real_distribution<float>(0.0f, 6.2832f)(g_rng);
	GrowEx(MvModel("core", a_el), a_c, yaw, 0.45f * a_m, 1.0f * a_m, 0.12f, 0.7f, 0.16f, false);
	GrowEx(MvModel("sparks", a_el), a_c, yaw, 0.4f * a_m, 4.5f * a_m, 0.5f, 0.75f, 0.22f, false);
	Tasks::Later(0.08f, [el = std::string(a_el), a_c, yaw, a_m] { GrowEx(MvModel("puff", el), a_c, yaw, 0.6f * a_m, 1.4f * a_m, 1.0f, 1.5f, 0.6f, false); });
	if (a_el == "shock") MvArcs(a_c, 150.0f * a_m, 3);
}
void MvPillar(std::string_view a_el, const RE::NiPoint3& a_at, float a_m)
{
	const float yaw = std::uniform_real_distribution<float>(0.0f, 6.2832f)(g_rng);
	GrowEx(MvModel("pillar", a_el), a_at, yaw, 0.55f * a_m, 1.0f * a_m, 0.3f, 2.4f, 1.6f, true);
	if (a_el == "shock") for (int i = 0; i < 3; ++i) LightningArc(a_at + RE::NiPoint3{ 0, 0, 1400.0f * a_m }, a_at + RE::NiPoint3{ 0, 0, 10.0f }, 0.15f + 0.35f * static_cast<float>(i));
}
void MvNova(std::string_view a_el, const RE::NiPoint3& a_at, float a_m)
{
	GrowEx(MvModel("nova", a_el), a_at, 0.0f, 0.3f * a_m, 4.0f * a_m, 0.9f, 1.1f, 0.45f, true);
	GrowEx(MvModel("core", a_el), a_at + RE::NiPoint3{ 0, 0, 60.0f * a_m }, 0.0f, 0.6f * a_m, 1.3f * a_m, 0.2f, 0.4f, 0.1f, false);
	if (a_el == "shock") MvArcs(a_at + RE::NiPoint3{ 0, 0, 30.0f }, 380.0f * a_m, 6);
}
// a baked effect's name -> its 3D model, if it has one (a_k the card's size: kBakedScale its everyday one)
bool MvFor(std::string_view a_name, const RE::NiPoint3& a_at, float a_k, float a_delay)
{
	const auto us = a_name.find('_');
	if (us == std::string_view::npos) return false;
	const std::string_view kind = a_name.substr(0, us), el = a_name.substr(us + 1);
	if (!MvElement(el) || (kind != "impact" && kind != "pillar" && kind != "nova")) return false;
	const float m = a_k / kBakedScale;
	auto go = [kind = std::string(kind), el = std::string(el), a_at, m] {
		if (kind == "impact") MvImpact(el, a_at + RE::NiPoint3{ 0, 0, 104.0f * m }, m);   // (the card's middle: its foot 10 below the feet it's set at)
		else if (kind == "pillar") MvPillar(el, a_at, m);
		else MvNova(el, a_at, m);
	};
	if (static int told = 0; told++ < 16) logger::info("movefx: {} as 3D ({} x{:.2f})", a_name, kind, m);
	if (a_delay > 0.01f) Tasks::Later(a_delay, go); else go();
	return true;
}

// a_k: the game's units for one of the workshop's (kBakedScale is its everyday size: the dead stand as tall as the preview's)
bool BakedAt(std::string_view a_name, const RE::NiPoint3& a_at, float a_k, float a_delay)
{
	if (MvFor(a_name, a_at, a_k, a_delay)) return true;
	const auto* d = BakedDef(a_name);
	if (!d) { if (static int said = 0; said++ < 8) logger::warn("baked: no effect {}", a_name); return false; }
	if (g_baked.size() > 40) return false;   // (never a screen of them)
	BakedOne b;
	b.d = d, b.at = a_at, b.k = a_k, b.delay = a_delay;
	g_baked.push_back(std::move(b));
	return true;
}
float BakedHalfWidth(std::string_view a_name) { const auto* d = BakedDef(a_name); return d ? d->w * 0.5f : 0.0f; }
void TickBaked(float a_delta)
{
	auto* cam = RE::PlayerCamera::GetSingleton();
	const RE::NiPoint3 eye = cam && cam->cameraRoot ? cam->cameraRoot->world.translate : RE::NiPoint3{};
	for (auto& b : g_baked) {
		b.t += a_delta;
		if (b.t < b.delay) continue;
		const float age = b.t - b.delay;
		if (!b.fx.obj) {
			// (Noah's pick: 4K, with a 2K option in the MCM for weaker PCs - the same cards on 2K atlases)
			b.fx = Spellcraft::Fx{ Spellcraft::LoadPath(std::string(Settings::Effects2K() ? "CurseOfAlduin\\baked2k\\" : "CurseOfAlduin\\baked\\") + std::string(b.d->name) + ".nif") };
			if (!b.fx.obj) { b.done = true; continue; }
			b.fx.Attach(Spellcraft::WorldRoot());
			// its own material (the model's is shared by every copy in the game)
			RE::BSVisit::TraverseScenegraphGeometries(b.fx.obj.get(), [&](RE::BSGeometry* g) {
				auto* ep = netimmerse_cast<RE::BSEffectShaderProperty*>(g->GetGeometryRuntimeData().shaderProperty.get());
				auto* m = ep ? static_cast<RE::BSEffectShaderMaterial*>(ep->material) : nullptr;
				if (!m) return RE::BSVisit::BSVisitControl::kContinue;
				if (auto* nm = static_cast<RE::BSEffectShaderMaterial*>(m->Create())) {
					nm->CopyMembers(m);
					ep->SetMaterial(nm, true);
					nm->~BSEffectShaderMaterial();
					RE::free(nm);
				}
				if (auto* own = static_cast<RE::BSEffectShaderMaterial*>(ep->material)) b.mats.push_back(own);
				return RE::BSVisit::BSVisitControl::kContinue;
			});
			if (static int said = 0; said++ < 30) logger::info("baked: {} at ({:.0f},{:.0f},{:.0f}) x{:.2f}, {:.1f} s", b.d->name, b.at.x, b.at.y, b.at.z, b.k, b.d->dur);
		}
		if (age >= b.d->dur) {
			b.fx.Detach();
			b.done = true;
			continue;
		}
		// the frame: its cell in the atlas
		const int f = std::clamp(static_cast<int>(age / b.d->dur * static_cast<float>(b.d->frames)), 0, b.d->frames - 1);
		const float u = static_cast<float>(f % b.d->cols) * b.d->stepU, v = static_cast<float>(f / b.d->cols) * b.d->stepV;
		for (auto* m : b.mats) m->texCoordOffset[0] = { u, v }, m->texCoordOffset[1] = { u, v };
		// a ground effect (the embers' mist) lies flat on the ground, its front (its local -Y) to the sky - seen from above as baked
		if (b.d->flat) {
			RE::NiMatrix3 fr;
			fr.entry[0][0] = 1, fr.entry[0][1] = 0, fr.entry[0][2] = 0;
			fr.entry[1][0] = 0, fr.entry[1][1] = 0, fr.entry[1][2] = 1;
			fr.entry[2][0] = 0, fr.entry[2][1] = -1, fr.entry[2][2] = 0;
			b.fx.Place(b.at + RE::NiPoint3{ 0, 0, 4.0f }, fr, b.k);
			continue;
		}
		// upright, turned to you: the card's front (its local -Y) toward the eye, about the vertical
		RE::NiPoint3 to = eye - b.at;
		to.z = 0.0f;
		const float yaw = (to.Length() > 1.0f ? std::atan2(to.x, to.y) : 0.0f) + 3.14159265f;   // (its -Y to you: seen from its front, not mirrored)
		RE::NiMatrix3 r;
		const float c = std::cos(yaw), s = std::sin(yaw);
		r.entry[0][0] = c, r.entry[0][1] = s, r.entry[0][2] = 0;
		r.entry[1][0] = -s, r.entry[1][1] = c, r.entry[1][2] = 0;
		r.entry[2][0] = 0, r.entry[2][1] = 0, r.entry[2][2] = 1;
		b.fx.Place(b.at, r, b.k);
	}
	std::erase_if(g_baked, [](const BakedOne& b) { return b.done; });
}
