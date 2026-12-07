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
	for (const char* e : { "fire", "frost", "shock", "holy", "arcane", "shadowfire", "spirit", "acid" }) if (a_el == e) return true;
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
// (Noah, Dec 6: "all the weapons and spells ... the same constant high quality" - his pick, one element style everywhere; seen in the
// game: our impact's core was a big glossy sphere, the weakest look of all) an element's impact: Skyrim's own spell explosion of that
// element at its heart (real fire, frost, lightning, the Thu'um's push, poison), our sparks thrown out of it and its smoke after; the
// sphere only a brief flash, small, for the elements Skyrim has no explosion of its own for (holy, arcane, shadowfire)
const char* MvSkyBlast(std::string_view a_el)
{
	if (a_el == "fire") return "fireball";
	if (a_el == "frost") return "frost";
	if (a_el == "shock") return "runeshock";
	if (a_el == "spirit") return "shoutarea";
	if (a_el == "acid") return "poisongas";
	return nullptr;
}
void MvImpact(std::string_view a_el, const RE::NiPoint3& a_c, float a_m)
{
	const float yaw = std::uniform_real_distribution<float>(0.0f, 6.2832f)(g_rng);
	if (const char* sk = MvSkyBlast(a_el)) FxBlastSized(sk, a_c, std::clamp(0.55f * a_m, 0.25f, 1.2f));
	else {   // (holy, arcane, shadowfire: our own element bursts - the shadowfire's violet fire cloud, the holy light, the void smoke - and a short flash)
		GrowEx(MvModel("core", a_el), a_c, yaw, 0.12f * a_m, 0.32f * a_m, 0.06f, 0.22f, 0.06f, false);
		ElemBurst(a_el == "holy" ? 10 : a_el == "arcane" ? 6 : 9, a_c, 0.55f * a_m, 0.0f, 0.7f);
	}
	GrowEx(MvModel("sparks", a_el), a_c, yaw, 0.4f * a_m, 4.5f * a_m, 0.5f, 0.75f, 0.22f, false);
	// (Dec 6, seen in the game again: the "puff" grew into the glossy ball - with Skyrim's blast its smoke is the blast's own; the rest
	// a small, quick one)
	if (!MvSkyBlast(a_el)) Tasks::Later(0.08f, [el = std::string(a_el), a_c, yaw, a_m] { GrowEx(MvModel("puff", el), a_c, yaw, 0.2f * a_m, 0.45f * a_m, 0.3f, 0.6f, 0.2f, false); });
	if (a_el == "shock") MvArcs(a_c, 150.0f * a_m, 3);
}
void MvPillar(std::string_view a_el, const RE::NiPoint3& a_at, float a_m)
{
	const float yaw = std::uniform_real_distribution<float>(0.0f, 6.2832f)(g_rng);
	// (Dec 6, one element style; seen in the game: the Summoner's Pillar of Dawn burned the whole screen white) shadowfire stands as the
	// Shadowflame Scythe's own columns of violet fire - three of them; the other elements' pillars a third narrower
	if (a_el == "shadowfire") {
		for (int i = 0; i < 3; ++i) {
			const float an = yaw + 2.094f * static_cast<float>(i);
			QueueFx("CurseOfAlduin\\fx\\shadowpillar.nif", a_at + RE::NiPoint3{ std::cos(an) * 28.0f * a_m, std::sin(an) * 28.0f * a_m, 0.0f }, 1.1f * a_m, 0.05f * static_cast<float>(i), 2.4f, true);
		}
		return;
	}
	GrowEx(MvModel("pillar", a_el), a_at, yaw, 0.4f * a_m, 0.7f * a_m, 0.3f, 2.4f, 1.6f, true);
	if (a_el == "shock") for (int i = 0; i < 3; ++i) LightningArc(a_at + RE::NiPoint3{ 0, 0, 1400.0f * a_m }, a_at + RE::NiPoint3{ 0, 0, 10.0f }, 0.15f + 0.35f * static_cast<float>(i));
}
void MvNova(std::string_view a_el, const RE::NiPoint3& a_at, float a_m)
{
	GrowEx(MvModel("nova", a_el), a_at, 0.0f, 0.3f * a_m, 4.0f * a_m, 0.9f, 1.1f, 0.45f, true);
	// (Dec 6: the glossy sphere at its heart gone - Skyrim's own blast of the element there, or a brief flash)
	if (const char* sk = MvSkyBlast(a_el)) FxBlastSized(sk, a_at + RE::NiPoint3{ 0, 0, 40.0f * a_m }, std::clamp(0.8f * a_m, 0.3f, 1.5f));
	else GrowEx(MvModel("core", a_el), a_at + RE::NiPoint3{ 0, 0, 60.0f * a_m }, 0.0f, 0.15f * a_m, 0.45f * a_m, 0.08f, 0.25f, 0.08f, false);
	if (a_el == "shock") MvArcs(a_at + RE::NiPoint3{ 0, 0, 30.0f }, 380.0f * a_m, 6);
}
// (Noah, Dec 5: "The flasks don't make any explosion on impact ... the other flasks do damage with no visual" - in the game the baked
// cards drew nothing at all) a flask's shatter: a bright burst of its element where it broke, its sparks thrown out, a ring of it running
// out along the ground to the edge of what it catches, and a short pool of it left lying there; a_r its reach
void MvFlask(std::string_view a_el, const RE::NiPoint3& a_at, float a_r)
{
	const float yaw = std::uniform_real_distribution<float>(0.0f, 6.2832f)(g_rng);
	const float m = std::clamp(a_r / 330.0f, 0.3f, 0.75f);
	GrowEx(MvModel("core", a_el), a_at + RE::NiPoint3{ 0, 0, 30.0f }, yaw, 0.12f * m, 0.35f * m, 0.06f, 0.22f, 0.06f, false);   // (Dec 6: a flash, not a ball)
	GrowEx(MvModel("sparks", a_el), a_at + RE::NiPoint3{ 0, 0, 25.0f }, yaw, 0.3f * m, 3.6f * m, 0.45f, 0.7f, 0.25f, false);
	const float n = a_r / 100.0f;   // (the nova: 100 across its middle at size 1)
	GrowEx(MvModel("nova", a_el), a_at, yaw, 0.25f * n, 1.0f * n, 0.35f, 0.8f, 0.4f, true);
	// the pool: low and wide, lying on where it broke a little longer, fading away
	Tasks::Later(0.25f, [el = std::string(a_el), a_at, yaw, n] { GrowEx(MvModel("nova", el), a_at, yaw + 0.7f, 0.55f * n, 0.62f * n, 0.6f, 2.6f, 1.2f, true); });
	if (!MvSkyBlast(a_el)) Tasks::Later(0.06f, [el = std::string(a_el), a_at, yaw, m] { GrowEx(MvModel("puff", el), a_at + RE::NiPoint3{ 0, 0, 20.0f }, yaw, 0.15f * m, 0.35f * m, 0.3f, 0.6f, 0.2f, false); });   // (Dec 6: not the glossy ball)
	if (a_el == "shock") MvArcs(a_at + RE::NiPoint3{ 0, 0, 30.0f }, a_r * 0.8f, 4);
}
// a baked effect's name -> our 3D effect for it (a_k the card's size: kBakedScale its everyday one). (Dec 5: the baked cards draw nothing
// in the game - every one of them is answered here now, by the nearest 3D effect of its element)
bool MvFor(std::string_view a_name, const RE::NiPoint3& a_at, float a_k, float a_delay)
{
	const auto us = a_name.find('_');
	if (us == std::string_view::npos) return false;
	std::string kind(a_name.substr(0, us)), el(a_name.substr(us + 1));
	// (the elements and kinds that have no model of their own: the nearest that has)
	if (el == "void" || el == "blood") el = "shadowfire";
	else if (el == "sun" || el == "gold") el = "holy";
	else if (el == "poison") el = "acid";
	else if (el == "wind") el = "spirit";
	if (kind == "big") kind = "nova";
	else if (kind == "drain") kind = "impact";
	else if (kind == "spikes") kind = a_k > 1.5f ? "erupt" : "spire";   // (the scythe's Black Pyre wall: spires of shadowfire; its great eruption)
	else if (kind == "mist") kind = "pool";
	if (!MvElement(el) || (kind != "impact" && kind != "pillar" && kind != "nova" && kind != "flask" && kind != "pool" && kind != "spire" && kind != "erupt")) return false;
	const float m = a_k / kBakedScale;
	auto go = [kind, el, a_at, m, a_k] {
		if (kind == "impact") MvImpact(el, a_at + RE::NiPoint3{ 0, 0, 104.0f * m }, m);   // (the card's middle: its foot 10 below the feet it's set at)
		else if (kind == "pillar") MvPillar(el, a_at, m);
		else if (kind == "flask") MvFlask(el, a_at, a_k * 125.0f);   // (the flask's own scale: its reach / 125)
		else if (kind == "pool") GrowEx(MvModel("nova", el), a_at, 0.0f, 1.2f * m, 1.6f * m, 0.8f, 3.4f, 1.8f, true);
		else if (kind == "spire") {   // (a short column of it standing out of the ground, then the flames at its foot)
			const float yaw = std::uniform_real_distribution<float>(0.0f, 6.2832f)(g_rng);
			GrowEx(MvModel("pillar", el), a_at, yaw, 0.14f * m * 3.8f, 0.22f * m * 3.8f, 0.25f, 1.4f, 0.8f, true);   // (at the wall's size: ~300 tall)
			GrowEx(MvModel("core", el), a_at + RE::NiPoint3{ 0, 0, 40.0f }, yaw, 0.25f * m * 2.1f, 0.55f * m * 2.1f, 0.15f, 0.6f, 0.2f, false);
		} else if (kind == "erupt") {   // (a great eruption round you: its nova, a burst at its heart and a ring of short columns)
			MvNova(el, a_at, m * 0.6f);
			MvImpact(el, a_at + RE::NiPoint3{ 0, 0, 80.0f }, m * 0.5f);
			for (int i = 0; i < 6; ++i) {
				const float a = static_cast<float>(i) / 6.0f * 6.2832f;
				const RE::NiPoint3 at = a_at + RE::NiPoint3{ std::cos(a) * 60.0f * m, std::sin(a) * 60.0f * m, 0.0f };
				Tasks::Later(0.05f * static_cast<float>(i), [el, at, m] { GrowEx(MvModel("pillar", el), at, 0.0f, 0.1f * m, 0.16f * m, 0.25f, 1.3f, 0.8f, true); });
			}
		}
		else MvNova(el, a_at, m);
	};
	if (static int told = 0; told++ < 24) logger::info("movefx: {} as 3D ({} {} x{:.2f})", a_name, kind, el, m);
	if (a_delay > 0.01f) Tasks::Later(a_delay, go); else go();
	return true;
}

// a_k: the game's units for one of the workshop's (kBakedScale is its everyday size: the dead stand as tall as the preview's)
bool BakedAt(std::string_view a_name, const RE::NiPoint3& a_at, float a_k, float a_delay)
{
	NoteElemAt(a_at, FecOfName(a_name));   // (a kill on it dies its element's death)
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
