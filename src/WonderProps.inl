// The wonders' looks and blows (Included by Gun.cpp inside its anonymous namespace, after Spellcraft): the Mutagen
// Staff's vials, orb and beam; Alduin's Bane and Fang; the Dragon Slayer's slash; the sky's fireballs.
namespace Props
{
	// (Noah: the Mutagen Gauntlet - "Alchemist's glove ... very very high quality ... with passive animations around the
	// gauntlet") the glove (tools/gauntlet.py) worn on the hand that holds the wonder - drawn or not - in both bodies: hung on
	// that hand's own bone (the model is in its frame; the left hand's is the mirror)
	Gun::GauntletState g_gs;   // (Classes::TickGauntlet sets it: Gun::SetGauntlet)
	// the parts of a glove the beam's state shows and hides (by name: tools/gauntlet.py)
	struct GloveParts
	{
		RE::NiAVObject* root = nullptr;
		RE::NiAVObject* top[6]{};       // Liq<e>_T: the liquid's surface (its column skinned to it)
		float           zB[6]{}, zT[6]{};   // its foot's and full surface's heights
		RE::NiAVObject* body[6]{};
		RE::NiAVObject* glow[6]{};
		float           shown[6]{ 1, 1, 1, 1, 1, 1 };   // the level shown (easing after the real one, as liquid settles)
		RE::NiAVObject* tube[6]{};
		RE::NiAVObject* bub[6]{};
		RE::NiAVObject* vglow[6]{};
		RE::NiAVObject* tint[6]{};
		RE::NiAVObject* flare[6]{};
		RE::NiAVObject* core = nullptr;
	};
	[[maybe_unused]] void FindParts(GloveParts& a_p, RE::NiAVObject* a_root)
	{
		a_p = GloveParts{};
		a_p.root = a_root;
		std::function<void(RE::NiAVObject*)> walk = [&](RE::NiAVObject* o) {
			if (!o) return;
			const std::string_view n = o->name.c_str();
			auto el = [&](std::string_view pre) { return n.size() > pre.size() && n.substr(0, pre.size()) == pre ? n[pre.size()] - '0' : -1; };
			if (int e = el("Liq"); e >= 0 && e < 6 && n.size() == 6 && n[4] == '_') {
				if (n[5] == 'T') a_p.top[e] = o, a_p.zT[e] = o->local.translate.z;
				else if (n[5] == 'B') a_p.zB[e] = o->local.translate.z;
			}
			else if (int eb = el("LiqBody"); eb >= 0 && eb < 6) a_p.body[eb] = o;
			else if (int eg = el("LiqGlow"); eg >= 0 && eg < 6) a_p.glow[eg] = o;
			else if (int e1 = el("TubeLight"); e1 >= 0 && e1 < 6) a_p.tube[e1] = o;
			else if (int e2 = el("VialBubbles"); e2 >= 0 && e2 < 6) a_p.bub[e2] = o;
			else if (int e3 = el("VialGlow"); e3 >= 0 && e3 < 6 && n.find("_bb") == std::string_view::npos) a_p.vglow[e3] = o;
			else if (int e4 = el("OrbTint"); e4 >= 0 && e4 < 6) a_p.tint[e4] = o;
			else if (int e5 = el("OrbFlare"); e5 >= 0 && e5 < 6 && n.find("_bb") == std::string_view::npos) a_p.flare[e5] = o;
			else if (n == "OrbCore_bb") a_p.core = o;
			if (auto* nd = o->AsNode()) for (auto& c : nd->GetChildren()) walk(c.get());
		};
		walk(a_root);
	}
	[[maybe_unused]] void ShowParts(GloveParts& a_p, float a_delta)
	{
		const auto& s = g_gs;
		for (int e = 0; e < 6; ++e) {
			// the surface eased after the true level (liquid settling, never stepping), a faint ripple while it moves
			float& d = a_p.shown[e];
			const float want = std::clamp(s.fill[e], 0.0f, 1.0f);
			d += (want - d) * std::min(1.0f, a_delta * 5.0f);
			const float f = d;
			if (a_p.top[e]) {
				const float moving = std::min(1.0f, std::abs(want - d) * 40.0f) + (s.active == e && s.phase == 2 ? 1.0f : 0.0f);
				const float ripple = 0.03f * std::min(1.0f, moving) * std::sin(static_cast<float>(Spellcraft::g_time) * 9.0f + e);
				a_p.top[e]->local.translate.z = a_p.zB[e] + (a_p.zT[e] - a_p.zB[e]) * std::max(0.03f, f) + ripple * (f > 0.05f ? 1.0f : 0.0f);
				RE::NiUpdateData ud;
				ud.time = 0.0f;
				a_p.top[e]->Update(ud);
			}
			if (a_p.body[e]) a_p.body[e]->SetAppCulled(f < 0.015f);
			if (a_p.glow[e]) a_p.glow[e]->SetAppCulled(f < 0.015f);
			const bool pour = s.phase == 2 && s.active == e;
			const bool next = s.phase == 1 && s.active == e;
			if (a_p.tube[e]) a_p.tube[e]->SetAppCulled(!pour);
			if (a_p.bub[e]) a_p.bub[e]->SetAppCulled(f < 0.05f);
			if (a_p.vglow[e]) a_p.vglow[e]->SetAppCulled(f < 0.05f);
			if (a_p.tint[e]) a_p.tint[e]->SetAppCulled(!(pour || next));
			if (a_p.flare[e]) a_p.flare[e]->SetAppCulled(!pour);
		}
	}
	GloveParts g_parts[2][2];
	float g_glDelta = 0.016f;
	// (Noah, Dec 10: the Flask Lock Pistol - "Pistol of the six spells", "The glass globe") its model (tools/pistol.py, root
	// FlaskLockPistol) is the weapon itself, drawn by Skyrim in either body: found there each frame; the flask in its globe (the shape
	// "Liquid") glows in the element the beam pours, dim and still when it rests; the beam leaves its barrel's mouth
	RE::NiAVObject* g_staff[2]{};   // [body: third, first]
	RE::NiAVObject* g_liquid[2]{};
	float           g_pistolPose[6]{ 0, 0, 0, 0, 0, 0 };   // (its turn in the hand, degrees x y z, and its offset: dev pistolpose)
	constexpr RE::NiPoint3 kMuzzle{ 0.0f, 17.3f, 0.0f };   // (the Catalyst Wand's ball, upper half, in the model's own frame - Dec 15, his picture #2: its ball's middle at 15.8)
	// poison, fire, frost, shock, deathbell, drain (the six spells' own colours)
	constexpr float kGlobeCol[6][3] = { { 0.35f, 1.0f, 0.25f }, { 1.0f, 0.42f, 0.08f }, { 0.45f, 0.8f, 1.0f }, { 0.55f, 0.65f, 1.0f }, { 0.6f, 0.28f, 1.0f }, { 1.0f, 0.12f, 0.12f } };
	// (Noah, Dec 14, C6/C7: "Every beam ability needs sound") each held beam its own loop while it pours - the Arcane Ray and the Catalyst
	// beam arcane, the Sunbeam holy, Chain Lightning's shock, the others their element's - faded out a moment after it was last laid
	struct BeamSnd { std::uint64_t key; float since = 9.0f; bool on = false; gen::Sound s = gen::Sound::sx_arcane_travel_loop; };
	BeamSnd g_bsnd[4]{ { 7130 }, { 7131 }, { 7132 }, { 7133 } };   // gauntlet/chain, sun, catalyst, arcane ray
	void BeamSound(int a_i, gen::Sound a_s)
	{
		auto& b = g_bsnd[a_i];
		b.since = 0.0f;
		if (b.on && b.s == a_s) return;
		if (b.on) Audio::LoopStop(b.key, 120);
		b.on = true, b.s = a_s;
		Audio::LoopStart(b.key, a_s, RE::PlayerCharacter::GetSingleton());
		Audio::LoopVolume(b.key, 0.55f);
	}
	// (Noah, Dec 15: "The beam attack sound need to sound more like a magical laser of flowing power instead of the same one sound looped")
	// every held beam: a surge as it leaves the weapon, one flowing hum while it pours, and a release as it runs out (ElevenLabs, his pick)
	void BeamHum(int a_i)
	{
		if (!g_bsnd[a_i].on) Gun::Sfx(gen::Sound::sx_beam_start, nullptr, 0.8f, 0.3f);
		BeamSound(a_i, gen::Sound::sx_beam_loop);
	}
	void TickBeamSounds(float a_delta)
	{
		for (auto& b : g_bsnd) {
			if (!b.on) continue;
			if ((b.since += a_delta) > 0.15f) {
				b.on = false, Audio::LoopStop(b.key, 250);
				if (b.s == gen::Sound::sx_beam_loop) Gun::Sfx(gen::Sound::sx_beam_end, nullptr, 0.8f, 0.3f);
			}
		}
	}
	void TickGauntlet(float a_delta)
	{
		TickBeamSounds(a_delta);
		auto* p = RE::PlayerCharacter::GetSingleton();
		g_glDelta = a_delta;
		const bool held = p && (Classes::FlaskElementInHand(false) == 6 || Classes::FlaskElementInHand(true) == 6);
		const auto& s = g_gs;
		// the element shown: the one pouring; at rest the next to pour (or the first), dim
		int el = s.phase >= 1 && s.active >= 0 ? s.active : 0;
		if (s.phase == 0 && s.active >= 0) el = s.active;   // (the Catalyst Wand: at rest, the next bolt's brew)
		const float pulse = 0.5f + 0.5f * std::sin(static_cast<float>(Spellcraft::g_time) * 7.0f);
		const float bright = s.phase == 2 ? 1.9f + 0.5f * pulse : (s.phase == 1 ? 1.4f : 0.9f);   // (Dec 10, 23:14: "glowing" - lit at rest too)
		for (int b = 0; b < 2; ++b) {
			// (seen in game: the weapon's root takes the game's own name, "Weapon (<id>)") found by its globe's liquid, a shape named for it
			auto* root = held ? p->Get3D(b == 1) : nullptr;
			auto* lq = root ? root->GetObjectByName("Flpliquid") : nullptr;
			auto* st = lq ? lq->parent : nullptr;
			if (st != g_staff[b]) {
				g_staff[b] = st, g_liquid[b] = lq;
				if (st) logger::info("flask lock pistol: found in the {} body ({})", b == 1 ? "first-person" : "third-person", st->name.c_str());
			}
			if (st) {
				st->local.rotate.SetEulerAnglesXYZ(g_pistolPose[0] * 0.0174533f, g_pistolPose[1] * 0.0174533f, g_pistolPose[2] * 0.0174533f);
				st->local.translate = { g_pistolPose[3], g_pistolPose[4], g_pistolPose[5] };
				// (Noah, Dec 11: "the wand casting looks completely wrong it should be pointing the wand forward while it casts not the hand
				// casting with the wand stuck to the hand") while it pours, the wand turns in the hand to point where you aim (its ball's
				// axis, +Y, along the aim), eased in and out
				static float aimBlend[2]{};
				const float want = s.phase >= 1 ? 1.0f : 0.0f;
				aimBlend[b] += std::clamp(want - aimBlend[b], -a_delta * 8.0f, a_delta * 8.0f);
				if (aimBlend[b] > 0.001f && st->parent) {
					// (Dec 12, a crash in the stability pass: UpdateWorldData(nullptr) reads the update data's flags - a null read the first
					// frame the wand poured) the hand's world from this frame's animation is already laid; read it as it is
					const auto& pw = st->parent->world;
					const RE::NiPoint3 from = pw.translate;
					RE::NiPoint3 y = Gun::CrosshairPoint(3000.0f) - from;
					if (y.Length() > 1.0f) {
						y.Unitize();
						// (Dec 16, his: "the wand also jitters a little bit when im casting the beam") the way it points eased toward the aim
						// rather than snapped to it every frame (the crosshair's point leaps as it crosses near and far things)
						static RE::NiPoint3 ys[2]{};
						if (ys[b].Length() < 0.5f || aimBlend[b] < 0.05f) ys[b] = y;
						ys[b] += (y - ys[b]) * std::clamp(a_delta * 9.0f, 0.0f, 1.0f);
						if (ys[b].Length() > 1e-3f) ys[b].Unitize();
						y = ys[b];
						if (b == 1) {   // (Dec 23) leaning out to the side, so its beam is seen running in to where you aim and not from straight behind
							RE::NiPoint3 r = y.Cross(RE::NiPoint3{ 0, 0, 1 });
							if (r.Length() > 1e-3f) r.Unitize(), y += r * 0.40f + RE::NiPoint3{ 0, 0, 0.08f }, y.Unitize();
						}
						RE::NiPoint3 x = y.Cross(RE::NiPoint3{ 0, 0, 1 });
						if (x.Length() < 1e-3f) x = { 1, 0, 0 };
						x.Unitize();
						const RE::NiPoint3 z = x.Cross(y);
						RE::NiMatrix3 want3;
						want3.entry[0][0] = x.x, want3.entry[1][0] = x.y, want3.entry[2][0] = x.z;
						want3.entry[0][1] = y.x, want3.entry[1][1] = y.y, want3.entry[2][1] = y.z;
						want3.entry[0][2] = z.x, want3.entry[1][2] = z.y, want3.entry[2][2] = z.z;
						const RE::NiMatrix3 aimLocal = pw.rotate.Transpose() * want3;
						const float t = aimBlend[b] * aimBlend[b] * (3.0f - 2.0f * aimBlend[b]);
						RE::NiMatrix3 m;
						for (int r = 0; r < 3; ++r) for (int c = 0; c < 3; ++c) m.entry[r][c] = st->local.rotate.entry[r][c] * (1.0f - t) + aimLocal.entry[r][c] * t;
						st->local.rotate = m;
					}
				}
			}
			auto* g = g_liquid[b] ? g_liquid[b]->AsGeometry() : nullptr;
			auto* lp = g ? netimmerse_cast<RE::BSLightingShaderProperty*>(g->GetGeometryRuntimeData().shaderProperty.get()) : nullptr;
			if (lp && lp->emissiveColor) {
				lp->emissiveColor->red = kGlobeCol[el][0], lp->emissiveColor->green = kGlobeCol[el][1], lp->emissiveColor->blue = kGlobeCol[el][2];
				lp->emissiveMult = bright;
			}
			// (Noah, Dec 10, 23:14: "make the liquid swirling around and glowing with a casting animation visual") the swirl inside the
			// ball (tools/catalystwand.py Flpswirl0/1) in the brew's colour, brighter while it pours; the sparks racing round the ball
			// (Flpcast) only while it casts
			// (Noah, Dec 21, 16:48: "the 6 poison liquids mixing together, and they should mix faster and bubble when it's being casted")
			// three shells of the six poisons' liquids turning against each other (tools/catalystlook.py), turning faster while it pours,
			// and fine bubbles rising inside the ball only then (PSYS_cast_bubbles)
			static float pourK[2]{};
			pourK[b] = std::clamp(pourK[b] + (s.phase == 2 ? g_glDelta / 0.4f : -g_glDelta / 0.8f), 0.0f, 1.0f);
			const float pk = pourK[b] * pourK[b] * (3.0f - 2.0f * pourK[b]);
			// (and Dec 21: the six colours' motes drawn in to where the beam leaves the ball, PSYS_cast_in_* - the same fade)
			std::vector<RE::NiAVObject*> castPsys;
			if (root) RE::BSVisit::TraverseScenegraphObjects(root, [&](RE::NiAVObject* o) {
				if (o->name.c_str() && std::string_view(o->name.c_str()).starts_with("PSYS_cast_")) { castPsys.push_back(o); return RE::BSVisit::BSVisitControl::kContinue; }
				return RE::BSVisit::BSVisitControl::kContinue;
			});
			for (auto* bub : castPsys) {
				RE::BSVisit::TraverseScenegraphGeometries(bub, [&](RE::BSGeometry* g) {
					if (auto* ep = netimmerse_cast<RE::BSEffectShaderProperty*>(g->GetGeometryRuntimeData().shaderProperty.get()))
						if (auto* m = static_cast<RE::BSEffectShaderMaterial*>(ep->material)) {
							static std::unordered_map<RE::BSEffectShaderMaterial*, float> base;
							m->baseColorScale = base.try_emplace(m, m->baseColorScale).first->second * pk;
						}
					return RE::BSVisit::BSVisitControl::kContinue;
				});
				if (bub->GetAppCulled() != (pk <= 0.0f)) bub->SetAppCulled(pk <= 0.0f);
			}
			for (const char* nm : { "Flpswirl0", "Flpswirl1", "Flpswirl2", "Flpcast" }) {
				auto* o = root ? root->GetObjectByName(nm) : nullptr;
				auto* sg = o ? o->AsGeometry() : nullptr;
				if (!sg) continue;
				const bool cast = nm[3] == 'c';
				// (Noah, Dec 15, 20:12: fade in and out smooth) the casting sparks ease in over 0.3 s and out over 0.5 s
				static float castFade[2]{};
				if (cast) castFade[b] = std::clamp(castFade[b] + (s.phase >= 1 ? g_glDelta / 0.6f : -g_glDelta / 0.9f), 0.0f, 1.0f);   // (Dec 15, 20:57: "so its not so sudden")
				const float cf = castFade[b] * castFade[b] * (3.0f - 2.0f * castFade[b]);
				sg->SetAppCulled(cast && cf <= 0.0f);
				if (auto* ep = netimmerse_cast<RE::BSEffectShaderProperty*>(sg->GetGeometryRuntimeData().shaderProperty.get())) {
					if (auto* m = static_cast<RE::BSEffectShaderMaterial*>(ep->material)) {
						// (Noah, Dec 15, 19:40: all six brews swirl at once - the beam pours them all; their colours are the spheres' own)
						m->baseColor = { 1.0f, 1.0f, 1.0f, m->baseColor.alpha };
						static std::unordered_map<RE::BSEffectShaderMaterial*, float> base;
						const float b0 = base.try_emplace(m, m->baseColorScale).first->second;
						static float lvl[2][2]{ { 0.85f, 0.85f }, { 0.85f, 0.85f } };   // (the swirl eases between rest and pouring, never jumps)
						float swirl = 0.0f;
						if (!cast) {
							float& l = lvl[b][nm[8] == '0' ? 0 : 1];
							const float want = s.phase == 2 ? 1.6f + 0.4f * pulse : 0.85f;
							l += (want - l) * std::clamp(g_glDelta * 6.0f, 0.0f, 1.0f);
							swirl = l;
						}
						m->baseColorScale = b0 * (cast ? (0.8f + 0.4f * pulse) * cf : swirl);
						if (!cast) for (auto* c = ep->GetControllers(); c; c = c->next.get()) c->frequency = 1.0f + 2.2f * pk;   // (the liquids mix faster as it pours)
					}
				}
			}
		}
	}

	// the barrel's mouth in the world: the pistol in the body you are seeing
	// (Dec 12, seen in game: the Catalyst beam began in mid-air, well ahead of the glass ball) the first-person arms are drawn at their own
	// narrower field of view (gen::kViewmodelFov, Gun's camera) than the world: a point on them shows on screen where, in the world's view, a
	// point farther out to the side lies. Moved there (its depth kept), what leaves it starts where the eye sees the hand.
	RE::NiPoint3 ViewmodelToWorld(const RE::NiPoint3& a_at)
	{
		auto* cam = RE::PlayerCamera::GetSingleton();
		if (!cam || !cam->cameraRoot || !cam->IsInFirstPerson()) return a_at;
		const auto& rd = cam->GetRuntimeData2();
		const float fw = rd.worldFOV, fv = rd.firstPersonFOV;
		const float k = (fw < 1.0f || fv < 1.0f || std::abs(fw - fv) < 0.5f) ? 1.0f : std::tan(fw * 0.5f * 0.0174533f) / std::tan(fv * 0.5f * 0.0174533f);
		const auto& cw = cam->cameraRoot->world;
		const RE::NiPoint3 rt{ cw.rotate.entry[0][0], cw.rotate.entry[1][0], cw.rotate.entry[2][0] };
		const RE::NiPoint3 fw3{ cw.rotate.entry[0][1], cw.rotate.entry[1][1], cw.rotate.entry[2][1] };
		const RE::NiPoint3 up{ cw.rotate.entry[0][2], cw.rotate.entry[1][2], cw.rotate.entry[2][2] };
		const RE::NiPoint3 d = a_at - cw.translate;
		const RE::NiPoint3 local = rt * (d.Dot(rt) * k) + up * (d.Dot(up) * k) + fw3 * d.Dot(fw3);
		// (Noah, Dec 14, C8: "where it joins the weapon/hand it drifts off when you move the stick") the hands and the camera are posed from
		// last frame's look when our frame runs - turning, everything leaving a hand trailed behind it. Turned on by the look's change since
		// then (yaw and pitch), and moved on by your own step since, it lands where the hand is drawn this frame
		auto* pc = RE::PlayerCharacter::GetSingleton();
		if (!pc) return cw.translate + local;
		struct Snap { float x = 0, z = 0; RE::NiPoint3 pos; std::uint32_t frame = 0; bool ok = false; };
		static Snap cur, prev;
		const auto frame = static_cast<std::uint32_t>(RE::GetDurationOfApplicationRunTime());
		if (!cur.ok || frame != cur.frame) { prev = cur; cur = { pc->data.angle.x, pc->data.angle.z, pc->GetPosition(), frame, true }; }
		if (!prev.ok || frame - prev.frame > 100) return cw.translate + local;
		auto basis = [](float ax, float az, RE::NiPoint3& r, RE::NiPoint3& f, RE::NiPoint3& u) {
			f = { std::sin(az) * std::cos(ax), std::cos(az) * std::cos(ax), -std::sin(ax) };
			r = { std::cos(az), -std::sin(az), 0.0f };
			u = r.Cross(f);
		};
		RE::NiPoint3 r0, f0, u0, r1, f1, u1;
		basis(prev.x, prev.z, r0, f0, u0);
		basis(cur.x, cur.z, r1, f1, u1);
		const RE::NiPoint3 turned = r1 * local.Dot(r0) + f1 * local.Dot(f0) + u1 * local.Dot(u0);
		return cw.translate + (cur.pos - prev.pos) + turned;
	}
	// (Noah, Dec 15: "The beam still disconnects from the weapon it's being casted from when moving") a beam's start is read from
	// the hand's place as the last frame left it, and its pieces are set down a frame after that: led on by where you are going, two
	// frames of your own speed, so the beam stays on the wand or palm while you run
	RE::NiPoint3 LeadOn(const RE::NiPoint3& a_at)
	{
		auto* p = RE::PlayerCharacter::GetSingleton();
		if (!p) return a_at;
		RE::NiPoint3 v;
		p->GetLinearVelocity(v);
		const float dt = std::clamp(RE::GetSecondsSinceLastFrame(), 0.0f, 0.05f);
		return a_at + v * (2.0f * dt);
	}
	bool PalmOrb(RE::NiPoint3& a_at)
	{
		auto* cam = RE::PlayerCamera::GetSingleton();
		const int b = cam && cam->IsInFirstPerson() ? 1 : 0;
		auto* st = g_staff[b];
		if (!st) return false;
		const auto& w = st->world;
		a_at = w.translate + (w.rotate * kMuzzle) * w.scale;
		if (b == 1) a_at = ViewmodelToWorld(a_at);
		a_at = LeadOn(a_at);
		return true;
	}
	// (Dec 20, his: "Please test the catalyst beam and I think all of the beams are still broken in that way (disconnecting from the
	// weapon when looking around)") every beam's pieces had been placed objects the game moves a frame or more after the hand, so turning
	// pulled the start off the wand or palm. Now they hang on the hand itself - the wand's tip (its staff node) or the casting hand's magic
	// node - under a node set each frame to undo that hand's last pose: whatever the hand does this frame, the beam goes with it
	constexpr float kGSeg = 256.0f;   // (tools/gauntlet.py: a beam segment's length along +Y)
	struct HBeam
	{
		RE::NiPointer<RE::NiNode> root;
		std::vector<std::string> names;
		std::vector<std::pair<RE::NiPointer<RE::NiAVObject>, RE::NiTransform>> segs;
	};
	void HBeamOff(HBeam& h)
	{
		if (h.root && h.root->parent) h.root->parent->DetachChild2(h.root.get());
		h.root.reset();
		h.segs.clear();
		h.names.clear();
	}
	// the hand nearest a beam's start: the held wand's tip, or a casting hand's magic node (none within 1.5 m: false)
	bool HBeamAnchor(const RE::NiPoint3& a_near, RE::NiNode*& a_host, RE::NiPoint3& a_local, float a_reach = 140.0f)
	{
		auto* pc = RE::PlayerCharacter::GetSingleton();
		auto* cam = RE::PlayerCamera::GetSingleton();
		if (!pc || !cam) return false;
		const bool first = cam->IsInFirstPerson();
		auto* root = pc->Get3D(first);
		if (!root) return false;
		struct C { RE::NiAVObject* n; RE::NiPoint3 l; };
		std::vector<C> cs;
		if (auto* st = g_staff[first ? 1 : 0]) cs.push_back({ st, kMuzzle });
		for (const char* nm : { "NPC R MagicNode [RMag]", "NPC L MagicNode [LMag]" })
			if (auto* n = root->GetObjectByName(nm)) cs.push_back({ n, {} });
		float best = a_reach; // (a beam drawing back runs out from the hand: past this it isn't on the hand. Dec 20: 80 missed Chain Lightning -
		                      //  its start, the third-person palm, sat 94 from the first-person magic node, so it was never hung on the hand)
		bool found = false;
		for (auto& c : cs) {
			const RE::NiPoint3 w = c.n->world * c.l;
			const float d = std::min(w.GetDistance(a_near), (first ? ViewmodelToWorld(w) : w).GetDistance(a_near));
			if (d < best) {
				auto* host = c.n->AsNode() ? c.n->AsNode() : c.n->parent;
				if (!host) continue;
				best = d, found = true, a_host = host;
				a_local = host == c.n ? c.l : host->world.Invert() * (c.n->world * c.l);
			}
		}
		if (!found) {   // (Dec 20: Chain Lightning's beam found no hand - what was near, and how far)
			static float said = 0;
			if (const float now = static_cast<float>(RE::GetDurationOfApplicationRunTime()) * 0.001f; now - said > 2.0f) {
				said = now;
				std::string ln;
				for (auto& c : cs) { const RE::NiPoint3 w = c.n->world * c.l; ln += fmt::format(" {} {:.0f}/{:.0f}", c.n->name.c_str(), w.GetDistance(a_near), (first ? ViewmodelToWorld(w) : w).GetDistance(a_near)); }
				logger::info("beam: no hand near its start ({:.0f} {:.0f} {:.0f}, {} view):{}", a_near.x, a_near.y, a_near.z, first ? "first" : "third", ln);
			}
		}
		return found;
	}
	// lays the pieces (one model each) from the hand to b; false when no hand holds it (the caller lays it the old way)
	bool HBeamLay(HBeam& h, const std::vector<std::string>& a_models, const RE::NiPoint3& a_near, const RE::NiPoint3& b, const RE::NiMatrix3& a_roll, float a_reach = 140.0f)
	{
		RE::NiNode* host = nullptr;
		RE::NiPoint3 l;
		if (a_models.empty() || !HBeamAnchor(a_near, host, l, a_reach)) { HBeamOff(h); return false; }
		if (!h.root) { h.root.reset(RE::NiNode::Create(0)); h.root->name = "COA_HandBeam"; }
		if (h.root->parent != host) {
			if (h.root->parent) h.root->parent->DetachChild2(h.root.get());
			host->AttachChild(h.root.get(), true);
		}
		if (h.names != a_models) {
			for (auto& s : h.segs) if (s.first) h.root->DetachChild2(s.first.get());
			h.segs.clear();
			h.names = a_models;
			for (auto& m : a_models) {
				auto o = Gun::FxClone(m);
				if (o) {
					h.root->AttachChild(o.get(), true);
					// (Dec 21: a beam's own particle systems - the Catalyst's motes peeling off - started and always drawn: a hung system starts
					// empty, its bound nothing, and the engine would never draw it or run it)
					Gun::StartFromNow(o.get());
					RE::BSVisit::TraverseScenegraphObjects(o.get(), [](RE::NiAVObject* x) {
						x->GetFlags().set(RE::NiAVObject::Flag::kAlwaysDraw);
						return RE::BSVisit::BSVisitControl::kContinue;
					});
				}
				h.segs.push_back({ o, o ? o->local : RE::NiTransform{} });
			}
		}
		const RE::NiPoint3 a = host->world * l;
		h.root->local = host->world.Invert();   // (so the pieces below are set in the world's terms, carried on by the hand's move)
		const RE::NiPoint3 d = b - a;
		const int n = static_cast<int>(h.segs.size());
		RE::NiPoint3 prev = a;
		for (int i = 0; i < n; ++i) {
			const RE::NiPoint3 next = a + d * (static_cast<float>(i + 1) / n);
			auto& [o, own] = h.segs[i];
			if (!o) { prev = next; continue; }
			RE::NiTransform t;
			t.translate = prev;
			t.rotate = Spellcraft::FacingCam(next - prev, (prev + next) * 0.5f) * a_roll;
			t.scale = std::max(0.01f, (next - prev).Length() / kGSeg);
			o->local = t * own;
			prev = next;
		}
		RE::NiUpdateData ud;
		h.root->Update(ud);
		if (static int said = 0; said++ < 6) logger::info("beam: {} pieces hung on {} (the hand)", n, host->name.c_str());
		return true;
	}
	RE::NiMatrix3 NoRoll() { RE::NiMatrix3 m; m.entry[0][0] = m.entry[1][1] = m.entry[2][2] = 1.0f; return m; }
	std::vector<std::string> PieceNames(const char* a_dir, const char* a_prefix, int n)
	{
		std::vector<std::string> v;
		for (int i = 0; i < n; ++i) v.push_back(fmt::format("CurseOfAlduin\\{}\\{}_{}.nif", a_dir, a_prefix, n == 1 ? "one" : i == 0 ? "head" : i == n - 1 ? "tip" : "mid"));
		return v;
	}

	// the beam: segments of the element's beam (tools/gauntlet.py gauntlet_beam_<el>.nif, 64 units along +Y) laid end to
	// end from the palm to where it strikes, each face-on to the camera; a flare at each end
	// (seen in game: models hung on the scene's root were never drawn - the renderer drops them) each piece of the beam is a
	// placed object wearing its model (WorldFx), posed every frame
	struct GBeam { std::vector<WorldFx> segs; int el = -1; WorldFx f0, f1; bool f0on = false; };
	GBeam g_gbeam;
	HBeam g_hgbeam;
	void GBeamOff()
	{
		for (auto& f : g_gbeam.segs) f.Detach();
		g_gbeam.segs.clear();
		g_gbeam.f0.Detach(), g_gbeam.f1.Detach();
		g_gbeam.f0 = WorldFx{}, g_gbeam.f1 = WorldFx{};
		g_gbeam.el = -1;
		HBeamOff(g_hgbeam);
	}
	void GBeamLay(int a_el, const RE::NiPoint3& a, const RE::NiPoint3& b, float w)
	{
		static constexpr const char* kName[6] = { "fire", "frost", "shock", "acid", "holy", "void" };
		a_el = std::clamp(a_el, 0, 5);
		static constexpr gen::Sound kSnd[6] = { gen::Sound::sx_fire_travel_loop, gen::Sound::sx_frost_travel_loop, gen::Sound::sx_shock_travel_loop,
			gen::Sound::sx_poison_travel_loop, gen::Sound::sx_holy_travel_loop, gen::Sound::sx_shadowfire_travel_loop };
		const std::string seg = std::string("CurseOfAlduin\\alchemist\\gauntlet_beam_") + kName[a_el] + ".nif";
		if (a_el != g_gbeam.el) {
			GBeamOff();
			g_gbeam.el = a_el;
			g_gbeam.f0 = WorldFx{ std::string("CurseOfAlduin\\alchemist\\gauntlet_flare_") + kName[a_el] + ".nif" };
			g_gbeam.f1 = WorldFx{ std::string("CurseOfAlduin\\alchemist\\gauntlet_flare_") + kName[a_el] + ".nif" };
		}
		const RE::NiPoint3 d = b - a;
		const float len = d.Length();
		const float step = kGSeg * w;
		const int n = std::clamp(static_cast<int>(std::ceil(len / std::max(1.0f, step))), 1, 40);
		const float pulse = 1.0f + 0.12f * std::sin(static_cast<float>(Spellcraft::g_time) * 23.0f);
		// (Dec 20, his test then mine: Chain Lightning's start, the spell's own palm point, sat 1-2 m off the first-person hand it showed in, so
		// it was never hung on it) a casting hand's beam takes the nearest hand within 4 m
		if (HBeamLay(g_hgbeam, std::vector<std::string>(n, seg), a, b, NoRoll(), 400.0f)) {   // (hung on the hand: Dec 20)
			for (auto& f : g_gbeam.segs) f.Detach();
			g_gbeam.segs.clear();
			g_gbeam.f0.Detach();
		} else {
			while (static_cast<int>(g_gbeam.segs.size()) > n) { g_gbeam.segs.back().Detach(); g_gbeam.segs.pop_back(); }
			while (static_cast<int>(g_gbeam.segs.size()) < n) g_gbeam.segs.emplace_back(seg);
			RE::NiPoint3 prev = a;
			for (int i = 0; i < n; ++i) {
				const RE::NiPoint3 next = a + d * (static_cast<float>(i + 1) / n);
				g_gbeam.segs[i].Place(prev, Spellcraft::FacingCam(next - prev, (prev + next) * 0.5f), std::max(0.01f, (next - prev).Length() / kGSeg));
				prev = next;
			}
			g_gbeam.f0.Place(a, Spellcraft::FaceView(), 0.32f * w * pulse);
		}
		g_gbeam.f1.Place(b, Spellcraft::FaceView(), 1.4f * w * pulse);
		if (static float said = 0; (said -= 0.016f) <= 0) {
			said = 1.0f;
			logger::info("gauntlet beam: {} segments, {:.0f} long, on the hand {}", n, len, g_hgbeam.root != nullptr);
		}
	}

	// (Noah, Dec 11: "Sunbeam should be the normal Skyrim sun beam ... there is a hard cut on the visuals in between the hand and the
	// beam" - his pick "Dawnguard light beam") the Sunbeam's shaft of the Dawnguard light beam's own light (tools/sunbeam.py), thin, laid
	// end to end from the hand - the first segment fading in from nothing at the palm, so it never starts on a hard edge
	struct SBeam { std::vector<WorldFx> segs; };
	SBeam g_sbeam;
	HBeam g_hsbeam, g_hcbeam, g_haray;
	void SunBeamOff()
	{
		for (auto& f : g_sbeam.segs) f.Detach();
		g_sbeam.segs.clear();
		HBeamOff(g_hsbeam);
	}
	void SunBeamLay(const RE::NiPoint3& a, const RE::NiPoint3& b, float w)
	{
		// (Noah, Dec 12, 14:17: "fade coming back to the hand") the Sunbeam as it draws back into the palm after the cast ends: pieces of
		// its own tube (tools/sunbeam_beam.py) end to end - the palm's fading in, the far end's fading out, a lone one when short
		(void)w;
		const RE::NiPoint3 d = b - a;
		const float len = d.Length();
		const int n = std::clamp(static_cast<int>(std::ceil(len / kGSeg)), 1, 40);
		auto model = [n](int i) {
			if (n == 1) return "CurseOfAlduin\\fx\\sunbeam_piece_one.nif";
			return i == 0 ? "CurseOfAlduin\\fx\\sunbeam_piece_head.nif" : (i == n - 1 ? "CurseOfAlduin\\fx\\sunbeam_piece_tip.nif" : "CurseOfAlduin\\fx\\sunbeam_piece_mid.nif");
		};
		{
			std::vector<std::string> names;
			for (int i = 0; i < n; ++i) names.emplace_back(model(i));
			if (HBeamLay(g_hsbeam, names, a, b, NoRoll())) {   // (hung on the hand: Dec 20)
				for (auto& f : g_sbeam.segs) f.Detach();
				g_sbeam.segs.clear();
				return;
			}
		}
		// (pieces keep their place in the line: when the count changes they are laid afresh, each in its own model)
		if (static_cast<int>(g_sbeam.segs.size()) != n) {
			SunBeamOff();
			for (int i = 0; i < n; ++i) g_sbeam.segs.emplace_back(model(i));
		}
		RE::NiPoint3 prev = a;
		for (int i = 0; i < n; ++i) {
			const RE::NiPoint3 next = a + d * (static_cast<float>(i + 1) / n);
			g_sbeam.segs[i].Place(prev, Spellcraft::FacingCam(next - prev, (prev + next) * 0.5f), std::max(0.01f, (next - prev).Length() / kGSeg));
			prev = next;
		}
	}

	// (Noah, Dec 12, 14:38: "make the Catalyst Wand a beam of energy combining the element effects from alchemist classes spells" - his
	// pick "All six braided") the Catalyst Wand's beam: six strands of the Alchemist's six spells twisted round one another
	// (tools/catalystbeam.py), laid in pieces end to end from the glass ball - its own piece fading in, the far end's fading out
	SBeam g_cbeam;
	void CatBeamOff()
	{
		for (auto& f : g_cbeam.segs) f.Detach();
		g_cbeam.segs.clear();
		HBeamOff(g_hcbeam);
	}
	// a beam laid in 256-unit pieces from a to b (its <prefix>_head/_mid/_tip/_one models), every piece turned a_spin round the line
	void PieceBeamLay(SBeam& a_beam, const char* a_prefix, const RE::NiPoint3& a, const RE::NiPoint3& b, float a_spin, HBeam* a_hung = nullptr)
	{
		const RE::NiPoint3 d = b - a;
		const float len = d.Length();
		const int n = std::clamp(static_cast<int>(std::ceil(len / kGSeg)), 1, 40);
		auto model = [n, a_prefix](int i) {
			return fmt::format("CurseOfAlduin\\fx\\{}_{}.nif", a_prefix, n == 1 ? "one" : i == 0 ? "head" : i == n - 1 ? "tip" : "mid");
		};
		RE::NiMatrix3 roll;
		roll.entry[0][0] = std::cos(a_spin), roll.entry[0][1] = 0.0f, roll.entry[0][2] = std::sin(a_spin);
		roll.entry[1][0] = 0.0f, roll.entry[1][1] = 1.0f, roll.entry[1][2] = 0.0f;
		roll.entry[2][0] = -std::sin(a_spin), roll.entry[2][1] = 0.0f, roll.entry[2][2] = std::cos(a_spin);
		if (a_hung) {
			std::vector<std::string> names;
			for (int i = 0; i < n; ++i) names.emplace_back(model(i));
			if (HBeamLay(*a_hung, names, a, b, roll)) {   // (hung on the hand: Dec 20)
				for (auto& f : a_beam.segs) f.Detach();
				a_beam.segs.clear();
				return;
			}
		}
		if (static_cast<int>(a_beam.segs.size()) != n) {
			for (auto& f : a_beam.segs) f.Detach();
			a_beam.segs.clear();
			for (int i = 0; i < n; ++i) a_beam.segs.emplace_back(model(i));
		}
		RE::NiPoint3 prev = a;
		for (int i = 0; i < n; ++i) {
			const RE::NiPoint3 next = a + d * (static_cast<float>(i + 1) / n);
			a_beam.segs[i].Place(prev, Spellcraft::FacingCam(next - prev, (prev + next) * 0.5f) * roll, std::max(0.01f, (next - prev).Length() / kGSeg));
			prev = next;
		}
	}
	// (Noah, Dec 12, 19:26: the Carian Wand's Legendary - his pick "Arcane ray": held, a thin steady blue ray from the wand's tip that
	// burns through a line of the dead; tools/arcaneray.py)
	SBeam g_aray;
	void ArcaneRayOff()
	{
		for (auto& f : g_aray.segs) f.Detach();
		g_aray.segs.clear();
		HBeamOff(g_haray);
	}
	void ArcaneRayLay(const RE::NiPoint3& a, const RE::NiPoint3& b) { PieceBeamLay(g_aray, "arcane_ray", a, b, 0.0f, &g_haray); }   // (Dec 15: its sound BeamHum while held)
	void CatBeamLay(const RE::NiPoint3& a, const RE::NiPoint3& b)
	{
		const RE::NiPoint3 d = b - a;
		const float len = d.Length();
		const int n = std::clamp(static_cast<int>(std::ceil(len / kGSeg)), 1, 40);
		auto model = [n](int i) {
			if (n == 1) return "CurseOfAlduin\\fx\\catalyst_beam_one.nif";
			return i == 0 ? "CurseOfAlduin\\fx\\catalyst_beam_head.nif" : (i == n - 1 ? "CurseOfAlduin\\fx\\catalyst_beam_tip.nif" : "CurseOfAlduin\\fx\\catalyst_beam_mid.nif");
		};
		bool hungOk = false;
		RE::NiMatrix3 rollH;
		// (each piece one whole turn of the braid, so the strands run on unbroken) (Noah, Dec 12: "The catalyst beam doesn't look like it's
		// twisting the smaller beams together they look stationary") the whole braid turns round its own line, 1.5 turns a second, so the
		// strands wind round one another as it pours - every piece the same turn, so they stay joined
		static const auto t0 = std::chrono::steady_clock::now();
		const float spin = std::fmod(std::chrono::duration<float>(std::chrono::steady_clock::now() - t0).count() * 1.5f, 1.0f) * 6.2831853f;
		RE::NiMatrix3 roll;
		roll.entry[0][0] = std::cos(spin), roll.entry[0][1] = 0.0f, roll.entry[0][2] = std::sin(spin);
		roll.entry[1][0] = 0.0f, roll.entry[1][1] = 1.0f, roll.entry[1][2] = 0.0f;
		roll.entry[2][0] = -std::sin(spin), roll.entry[2][1] = 0.0f, roll.entry[2][2] = std::cos(spin);
		{
			std::vector<std::string> names;
			for (int i = 0; i < n; ++i) names.emplace_back(model(i));
			hungOk = HBeamLay(g_hcbeam, names, a, b, roll);   // (hung on the hand: Dec 20)
		}
		(void)rollH;
		if (hungOk) {
			for (auto& f : g_cbeam.segs) f.Detach();
			g_cbeam.segs.clear();
			return;
		}
		if (static_cast<int>(g_cbeam.segs.size()) != n) {
			for (auto& f : g_cbeam.segs) f.Detach();
			g_cbeam.segs.clear();
			for (int i = 0; i < n; ++i) g_cbeam.segs.emplace_back(model(i));
		}
		RE::NiPoint3 prev = a;
		for (int i = 0; i < n; ++i) {
			const RE::NiPoint3 next = a + d * (static_cast<float>(i + 1) / n);
			g_cbeam.segs[i].Place(prev, Spellcraft::FacingCam(next - prev, (prev + next) * 0.5f) * roll, std::max(0.01f, (next - prev).Length() / kGSeg));
			prev = next;
		}
		if (static float said = 0; (said -= 0.016f) <= 0) {
			said = 1.0f;
			logger::info("catalyst beam: {} pieces, {:.0f} long, from ({:.0f} {:.0f} {:.0f}), drawn {}", n, len, a.x, a.y, a.z, g_cbeam.segs[0].drawn);
		}
	}

	void Gone(RE::ObjectRefHandle& a_h)
	{
		if (auto r = a_h.get()) {
			r->Disable();
			r->SetDelete(true);
		}
		a_h = {};
	}

	// ---- Alduin's Fang (Stage 5): the strongest weapon in the game -----------------------------------------------------
	// every blow burns the dead it strikes and the fire leaps to those beside them; a charged (power) swing looses a
	// tornado of fire that walks forward through the dead (Elemental Mastery Magic's tornado)
	RE::TESObjectWEAP* FangForm() { return RE::TESDataHandler::GetSingleton()->LookupForm<RE::TESObjectWEAP>(gen::kFangWeap, gen::kPlugin); }
	bool FangInHand(RE::PlayerCharacter* p)
	{
		auto* f = FangForm();
		return p && f && (p->GetEquippedObject(false) == f || p->GetEquippedObject(true) == f);
	}
	// a tornado (Elemental Mastery Magic's, recoloured per element: fire, frost, shock, wind, sun, blood) that walks the
	// ground for a while, hurting what it passes through - slow, and (a_chase) turning after the nearest of the dead
	struct Twister
	{
		RE::ObjectRefHandle ref;
		RE::NiPoint3        at, dir;
		float               left, tick, dmg, speed;
		bool                chase;
		int                 row, kind;
		std::unordered_map<RE::FormID, float> cd;  // (each body pulled or thrown once in a while)
	};
	std::vector<Twister> g_twisters;
	float FangBase() { return Director::RoundHealth() * gen::kRounds.hpScale; }  // a zombie's whole night health, in BO3 units
	// (the class audit: a flat one zombie a hit - weaker than an ascended Madness Sword by the end) the endgame's blade stands
	// above every kit's best: a fully ascended item's curve, with the night's power
	float BaneMult() { return 0.3f * UpgradeMult(14) * (0.7f + 0.3f * Arcana::Power()); }
	void Tornado(int a_kind, const RE::NiPoint3& a_at, RE::NiPoint3 a_dir, float a_seconds, float a_damage, bool a_chase, int a_row)
	{
		auto* p = RE::PlayerCharacter::GetSingleton();
		const auto     id = gen::kTornado[std::clamp(a_kind, 0, 5)];
		RE::TESForm*   raw = p ? RE::TESDataHandler::GetSingleton()->LookupForm(id, gen::kPlugin) : nullptr;
		if (!raw) raw = Forms::Ours(id);
		auto* base = raw && raw->IsBoundObject() ? static_cast<RE::TESBoundObject*>(raw) : nullptr;
		auto  ref = base ? p->PlaceObjectAtMe(base, false) : nullptr;
		if (!ref) {
			logger::warn("tornado: kind {} ({:03X}) could not be placed ({}, form type {})", a_kind, id, base ? "placing failed" : "its form is missing",
				raw ? static_cast<int>(raw->GetFormType()) : -1);
			return;
		}
		RE::NiPoint3 at = a_at;
		if (float land = 0; RE::TES::GetSingleton()->GetLandHeight(at, land) && std::abs(land - at.z) < 400.0f) {
			at.z = land;
		}
		ref->SetPosition(at);
		a_dir.z = 0;
		if (a_dir.Length() < 0.01f) {
			a_dir = { 0, 1, 0 };
		}
		a_dir.Unitize();
		g_twisters.push_back({ ref->CreateRefHandle(), at, a_dir, a_seconds, 0.0f, a_damage, a_chase ? 230.0f : 480.0f, a_chase, a_row, a_kind, {} });
		Audio::AtPoint(gen::Sound::unleash_hearth, at);
		logger::info("tornado: kind {} for {:.0f} s{}", a_kind, a_seconds, a_chase ? ", hunting the dead" : "");
	}
	// ---- Alduin's Bane (the story's last weapon, in the Fang's slot) -------------------------------------------------
	// its magic is your path's (below); kills fill its soul meter (20) and heal you a little; a full meter calls Alduin's
	// shade - meteors fall on the dead round you for 10 s; while it is in your hands your shouts return twice as fast
	int   g_baneSouls = 0;
	float g_baneStorm = 0, g_baneMeteor = 0;
	void BaneKilled(RE::PlayerCharacter* p)
	{
		auto* av = p->AsActorValueOwner();
		av->RestoreActorValue(RE::ActorValue::kHealth, av->GetPermanentActorValue(RE::ActorValue::kHealth) * 0.04f);
		if (g_baneStorm > 0) return;
		if (++g_baneSouls >= 20) {
			g_baneSouls = 0, g_baneStorm = 8.0f, g_baneMeteor = 0;   // (Dec 15, World-Eater: a meteor storm round you for 8 s)
			Forms::Play(gen::Sound::champ_arrive);
			Hud::Banner("WORLD-EATER'S END - Alduin's shade answers", 3.0f);
		} else if (g_baneSouls == 10 || g_baneSouls == 15) {
			Hud::Banner(fmt::format("Alduin's Bane - {} of 20 souls", g_baneSouls), 1.5f);
		}
	}
	// (Noah: "One fixed weapon ... I want the magic abilities to depend on which class is selected while holding it") the
	// Bane's magic answers your path. Summoner: the strongest necromancy - what it kills rises as a Draugr Death Overlord
	// to fight for you (three at most, 40 s each), and every blow drinks a little life. Battle-mage: every blow looses a
	// master Destruction spell on what it struck (Immolate, Throat of the World, Finger of the Mountain, Daybreak in turn).
	// Spellsword: every blow carries a master Grasp (Fiery, Freezing, Thundering, Searing, Touch of Death, Viper's - in
	// turn). These strike on contact only; the Ranger's needs none: every swing sends a wind slash down the line that hurls
	// the dead VERY far (a power attack: a wider, longer one).
	RE::SpellItem* CofferSpell(std::string_view a_name)
	{
		for (int i = 0; i < static_cast<int>(coffer::kSpells.size()); ++i) {
			if (a_name == coffer::kSpells[i].name) return Arcana::Spell(i);
		}
		return nullptr;
	}
	RE::TESNPC* OverlordNpc()
	{
		static RE::TESNPC* npc = nullptr;
		if (npc) return npc;
		npc = [] {
			auto* sp = CofferSpell("Conjure Draugr Death Overlord");
			if (sp) {
				for (auto* e : sp->effects) {
					if (auto* m = e ? e->baseEffect : nullptr; m && m->data.associatedForm) {
						if (auto* n = m->data.associatedForm->As<RE::TESNPC>()) return n;
					}
				}
			}
			return static_cast<RE::TESNPC*>(nullptr);
		}();
		return npc;
	}
	float g_baneCast = 0;  // (one master spell a third of a second at most: the screen never drowns)
	int   g_baneTurn = 0;
	void BaneCast(RE::PlayerCharacter* p, RE::Actor* a_z, std::initializer_list<std::string_view> a_names, int a_n)
	{
		if (g_baneCast > 0) return;
		g_baneCast = 0.33f;
		std::vector<RE::SpellItem*> pool;
		for (auto nm : a_names) if (auto* sp = CofferSpell(nm)) pool.push_back(sp);
		if (pool.empty()) return;
		auto* mc = p->GetMagicCaster(RE::MagicSystem::CastingSource::kInstant);
		for (int k = 0; mc && k < a_n; ++k) {
			mc->CastSpellImmediate(pool[static_cast<std::size_t>(g_baneTurn++) % pool.size()], false, a_z, 1.0f, false, 0.0f, p);
		}
	}
	void FangHit(RE::Actor* a_z, bool a_power)
	{
		if (!a_z || a_z->IsDead()) {
			return;
		}
		auto*       p = RE::PlayerCharacter::GetSingleton();
		const float base = FangBase();
		const int   cls = Classes::Get();
		const auto  at = a_z->GetPosition();
		const bool  killed = Damage(a_z, base * BaneMult() * (a_power ? 2.0f : 1.0f), false, true);
		if (killed && p) BaneKilled(p);
		if (!p) return;
		(void)cls, (void)at;
		// (Noah: "Each light attack hit landed on an enemy should call a meteor from the sky and land on where the enemy was
		// struck" - "Meteor only", "Large") every light blow that lands calls one of the great meteors (the 20 souls' rain's size)
		// down on the one struck, chasing it; where it lands the dead round it are struck hard (the heavy: BaneWind's tornado)
		// (Noah, Nov 27 final - Alduin's Bane, Light: "Ash of Helgen") hits burn the dead to ash: the one struck catches fire, a
		// patch of embers smoulders under it, and a moment later the fire spreads to those next to it (the meteors are gone)
		// (Noah, Dec 15, his pick "World-Eater": the light's ember slash and the heavy's breath do the work) a blow that lands sets the
		// struck alight
		if (!killed) Gun::Burn(a_z, FangBase() * BaneMult() * 0.3f, 4.0f, 0);
	}
	// the Ranger's wind slash: a crescent of wind down the line from every swing - hit or not - that hurls the dead far away
	// (Noah: "for Alduin's Bane and the Dragon Slayer, their light attacks should be a close-range area of damage, and the
	// charged attack longer range") a light swing: a burst of wind round the blade's arc that throws back all near you; a
	// power attack: the long crescent down the line
	void BaneClose(RE::PlayerCharacter* p)
	{
		const Aim aim = AimAt(400.0f);
		RE::NiPoint3 dir = aim.dir; dir.z = 0;
		if (dir.Length() < 0.01f) dir = { 0, 1, 0 };
		dir.Unitize();
		const RE::NiPoint3 at = p->GetPosition() + dir * 150.0f + RE::NiPoint3{ 0, 0, 80.0f };
		Blast(BlastIndex("shoutarea"), at, 0.0f, 0.45f);
		Blast(BlastIndex("shoutarea"), at + dir * 120.0f, 0.05f, 0.35f);
		Audio::AtPoint(gen::Sound::unleash_hearth, at);
		for (auto* f : Foes(p->GetPosition() + dir * 120.0f, 380.0f)) {
			if (Damage(f, FangBase() * BaneMult() * 0.9f, false, false, true)) BaneKilled(p);
			Spellcraft::Fling(f, p->GetPosition() - RE::NiPoint3{ 0, 0, 80.0f }, 10.0f);
		}
	}
	// (Noah: "I want alduins bane's light attack to send the slashes like we are talking about and heavy attacks send a medium
	// size meteor in 5m in front of the player and every 20 kills rains meteors on enemies for 10 seconds") a light swing: a
	// long blade of pale light down the line through every one of the dead in its path, throwing them back; a heavy one: a
	// meteor out of the sky 5 m before you, the dead round it struck hard and hurled away (the 20 souls' rain: TickBane)
	// (Noah, Dec 15: "Alduin's bane needs its abilities remade" - his pick "World-Eater") Light: every swing, hit or not, flings a fast
	// slash of embers and flame 8 m down the line, cutting every one of the dead it passes. Heavy: Alduin's own fire breath, an 8 m cone
	// of real dragonfire poured from the blade for a second, burning all inside. Every 20 kills: a meteor storm round you for 8 s
	// (TickBane). Its fire is our blade particles (src/WeaponFx.cpp EmberSlash, FireBreath) - flames, embers, sparks - never a card.
	struct BaneSlash { RE::NiPoint3 at, dir, right; float gone = 0; std::unordered_set<RE::FormID> cut; };
	std::vector<BaneSlash> g_baneSlash;
	float g_baneBreath = 0, g_baneBreathTick = 0;
	RE::NiPoint3 g_baneBreathDir{ 0, 1, 0 };
	constexpr float kBaneSlashReach = 560.0f, kBaneSlashSpeed = 2600.0f, kBaneBreathReach = 560.0f, kBaneBreathSecs = 1.0f;
	void BaneWind(RE::PlayerCharacter* p, bool a_power)
	{
		static auto last = std::chrono::steady_clock::now() - std::chrono::seconds(5);
		const auto now = std::chrono::steady_clock::now();
		if (now - last < std::chrono::milliseconds(200)) return;   // (one swing heard from both bodies)
		last = now;
		const Aim aim = AimAt(400.0f);
		RE::NiPoint3 dir = aim.dir;
		if (dir.Length() < 0.01f) dir = { 0, 1, 0 };
		dir.Unitize();
		RE::NiPoint3 flat{ dir.x, dir.y, 0 };
		if (flat.Length() < 0.01f) flat = { 0, 1, 0 };
		flat.Unitize();
		const RE::NiPoint3 right{ flat.y, -flat.x, 0 };
		if (!a_power) {
			g_baneSlash.push_back({ p->GetPosition() + RE::NiPoint3{ 0, 0, 95.0f } + flat * 60.0f, dir, right, 0.0f, {} });
			{ const RE::NiPoint3 at = p->GetPosition() + flat * 120.0f; Gun::Sfx(gen::Sound::sx_bane_slash, &at, 0.9f); }   // (Dec 15)
			// (Noah, Dec 15: "alduins banes attack abilities were invisible" - our cards never drew; his pick "Library + real spells") the
			// slash the game itself flies down the same line: a crescent of Skyrim's own fire and embers (tools/fxlib.py,
			// fx\bane_emberslash.nif), harmless in itself - the cut is ours (TickBaneMoves) - and seen by every co-op player
			// (Dec 16, his: "The light attack is invisible" - that missile never showed) a wave of ember flown by us along the same line, the
			// Shadow Cleave's way (fx\ember_cleave.nif, tools/shadowcleave.py ember) - a sight only: the cut is TickBaneMoves'
			{
				Gun::SlashSpec sl;
				sl.model = "CurseOfAlduin\\fx\\ember_cleave.nif";
				sl.trail = "CurseOfAlduin\\fx\\ember_cleave_trail.nif", sl.trailEvery = 14.0f, sl.trailScale = 1.0f;
				sl.dir = dir;
				sl.from = p->GetPosition() + RE::NiPoint3{ 0, 0, 95.0f } + flat * 90.0f, sl.keepFrom = true;
				sl.roll = 0.0f, sl.keepRoll = true;
				sl.speed = kBaneSlashSpeed, sl.range = kBaneSlashReach, sl.radius = 1.0f;
				sl.stopOnHit = false, sl.throughWorld = true, sl.scale = 1.0f, sl.bolt = false;
				sl.damage = 0.0f, sl.share = 0.0f;
				Gun::Slash(sl);
			}
			logger::info("bane: an ember slash");
			return;
		}
		g_baneBreath = kBaneBreathSecs, g_baneBreathTick = 0, g_baneBreathDir = dir;
		// (Dec 15, the same) Skyrim's own dragon fire breath (VoiceDragonFire01) poured for the second - the real dragonfire, seen by all
		// (Dec 16, his: "the heavy attack should be like the fire shout") the Dragonborn's own Fire Breath at its full three words
		// (VoiceFireBreath3), as the shout breathes it
		if (auto* br = RE::TESForm::LookupByID<RE::SpellItem>(0x0003F9ED)) {
			if (auto* c = p->GetMagicCaster(RE::MagicSystem::CastingSource::kInstant)) {
				c->CastSpellImmediate(br, false, nullptr, 1.0f, false, 0.0f, p);
				Tasks::Later(kBaneBreathSecs, [] {
					if (auto* pl = RE::PlayerCharacter::GetSingleton()) if (auto* mc = pl->GetMagicCaster(RE::MagicSystem::CastingSource::kInstant)) mc->InterruptCast(false);
				});
			}
		}
		{ const RE::NiPoint3 at = p->GetPosition() + flat * 150.0f; Gun::Sfx(gen::Sound::sx_bane_breath, &at, 1.0f); }   // (Dec 15)
		logger::info("bane: Alduin's breath");
	}
	void TickBaneMoves(RE::PlayerCharacter* p, float a_delta)
	{
		for (auto& s : g_baneSlash) {
			const float step = kBaneSlashSpeed * a_delta;
			s.at += s.dir * step, s.gone += step;
			WeaponFx::EmberSlash(s.at, s.dir, s.right, 95.0f, a_delta);
			for (auto* f : Foes(s.at, 160.0f)) {
				if (!f || f->IsDead() || !s.cut.insert(f->GetFormID()).second) continue;
				if (Damage(f, FangBase() * BaneMult() * 1.0f, false, false, true)) BaneKilled(p);
				else Gun::Burn(f, FangBase() * BaneMult() * 0.3f, 4.0f, 0);
			}
		}
		std::erase_if(g_baneSlash, [](const BaneSlash& s) { return s.gone >= kBaneSlashReach; });
		if (g_baneBreath > 0) {
			g_baneBreath -= a_delta;
			// (it follows where you look while you pour it)
			const Aim aim = AimAt(400.0f);
			if (aim.dir.Length() > 0.01f) g_baneBreathDir = aim.dir;
			RE::NiPoint3 from = Gun::SwingFrom();
			WeaponFx::FireBreath(Gun::LeadOn(from), g_baneBreathDir, a_delta);
			if ((g_baneBreathTick -= a_delta) <= 0) {
				g_baneBreathTick = 0.2f;
				for (auto* f : Foes(from + g_baneBreathDir * (kBaneBreathReach * 0.5f), kBaneBreathReach * 0.6f)) {
					if (!f || f->IsDead()) continue;
					RE::NiPoint3 to = f->GetPosition() + RE::NiPoint3{ 0, 0, 60.0f } - from;
					const float d = to.Length();
					if (d > kBaneBreathReach || d < 1.0f) continue;
					to *= 1.0f / d;
					if (to.Dot(g_baneBreathDir) < 0.82f) continue;   // (a cone of about 35 degrees either side)
					if (Damage(f, FangBase() * BaneMult() * 0.4f, false, false, true)) BaneKilled(p);
					else Gun::Burn(f, FangBase() * BaneMult() * 0.25f, 4.0f, 0);
				}
			}
		}
	}
	// (Noah: "the dragon slayer sword ... is supposed to send lightning slashes similar to Alduin's Bane but not as strong in
	// damage") the Spellsword's wonder: every swing looses a crescent of lightning down the line - a power attack a wider,
	// longer one - at about two fifths of the Bane's wind, and it knocks the dead back rather than hurling them away
	RE::TESObjectWEAP* SlayerForm()
	{
		static RE::TESObjectWEAP* w = nullptr;
		if (!w) if (auto* dh = RE::TESDataHandler::GetSingleton()) w = dh->LookupForm<RE::TESObjectWEAP>(gen::kSlayerWeap, gen::kPlugin);
		return w;
	}
	bool SlayerInHand(RE::PlayerCharacter* p)
	{
		auto* w = SlayerForm();
		return p && w && (p->GetEquippedObject(false) == w || p->GetEquippedObject(true) == w);
	}
	void SlayerSlash(RE::PlayerCharacter* p, bool a_power)
	{
		if (!a_power) {  // a light swing: a crack of lightning round the blade's arc, close in
			const Aim aim0 = AimAt(400.0f);
			RE::NiPoint3 dir0 = aim0.dir; dir0.z = 0;
			if (dir0.Length() < 0.01f) dir0 = { 0, 1, 0 };
			dir0.Unitize();
			const RE::NiPoint3 c = p->GetPosition() + dir0 * 140.0f + RE::NiPoint3{ 0, 0, 80.0f };
			Blast(BlastIndex("shockmass"), c, 0.0f, 0.4f);
			Blast(BlastIndex("runeshock"), c + dir0 * 110.0f, 0.04f, 0.3f);
			Audio::AtPoint(gen::Sound::unleash_stormcaller, c);
			for (auto* f : Foes(p->GetPosition() + dir0 * 110.0f, 340.0f)) {
				Damage(f, FangBase() * BaneMult() * 0.4f, false, false, true);
				Spellcraft::Fling(f, p->GetPosition() - RE::NiPoint3{ 0, 0, 80.0f }, 4.0f);
			}
			return;
		}
		const float range = 2600.0f, width = 230.0f;
		const Aim aim = AimAt(range);
		RE::NiPoint3 dir = aim.dir; dir.z = 0;
		if (dir.Length() < 0.01f) dir = { 0, 1, 0 };
		dir.Unitize();
		const RE::NiPoint3 side{ -dir.y, dir.x, 0 };
		const RE::NiPoint3 at0 = p->GetPosition() + RE::NiPoint3{ 0, 0, 90.0f };
		const int steps = a_power ? 5 : 4;
		for (int k = 1; k <= steps; ++k) {  // (the crescent races out: a crack of lightning a step further each beat)
			const float dd = range / steps * k;
			Blast(BlastIndex("shockmass"), at0 + dir * dd, 0.04f * k, a_power ? 0.45f : 0.32f);
			if (a_power || (k & 1)) Blast(BlastIndex("runeshock"), at0 + dir * (dd - 50.0f) + side * 110.0f * ((k & 1) ? 1.0f : -1.0f), 0.04f * k + 0.02f, 0.28f);
		}
		Audio::AtPoint(gen::Sound::unleash_stormcaller, at0 + dir * 200.0f);
		for (auto* f : InLine(aim, range, width)) {
			Damage(f, FangBase() * BaneMult() * (a_power ? 0.65f : 0.32f), false, false, true);
			Spellcraft::Fling(f, f->GetPosition() - dir * 120.0f - RE::NiPoint3{ 0, 0, 80.0f }, a_power ? 7.0f : 4.0f);
		}
	}
	RE::ObjectRefHandle g_skyMark;
	void SkyFireball(const RE::NiPoint3& a_at)
	{
		auto* p = RE::PlayerCharacter::GetSingleton();
		static auto* ball = RE::TESForm::LookupByID<RE::SpellItem>(0x0001C789);  // Fireball
		auto* xm = RE::TESForm::LookupByID<RE::TESBoundObject>(0x0000003B);
		if (!p || !ball || !xm) return;
		auto m = g_skyMark.get();
		if (!m || m->IsDeleted() || m->IsDisabled() || !m->GetParentCell() || !m->GetParentCell()->IsAttached() || m->GetParentCell() != p->GetParentCell()) {
			auto ref = p->PlaceObjectAtMe(xm, false);
			if (!ref) return;
			g_skyMark = ref->CreateRefHandle();
			m = ref;
		}
		// a target to fall on: the nearest of the dead there, else a marker on the ground
		RE::Actor* tgt = nullptr;
		for (auto* f : Foes(a_at, 120.0f)) { tgt = f; break; }
		m->SetPosition(a_at + RE::NiPoint3{ Rand(-250.0f, 250.0f), Rand(-250.0f, 250.0f), 1800.0f });
		m->SetAngle({ 1.45f, 0.0f, Rand(0.0f, 6.28f) });  // (facing down, a little slanted: with no one there it falls on the spot)
		// (Noah: a crash some way into Alduin's shade) never a fireball loosed at one of the dead that is dying, gone or
		// unloaded - it falls on the spot instead
		if (tgt && (tgt->IsDead() || tgt->IsDisabled() || !tgt->Is3DLoaded())) tgt = nullptr;
		if (auto* c = m->GetMagicCaster(RE::MagicSystem::CastingSource::kInstant)) {
			c->CastSpellImmediate(ball, false, tgt, 1.0f, false, 0.0f, p);
		}
	}
	void TickBane(RE::PlayerCharacter* p, float a_delta)
	{
		g_baneCast = std::max(0.0f, g_baneCast - a_delta);
		// your shouts return twice as fast while you hold it: the shout's cooldown runs down a second time each frame
		// (the audit: halving ShoutRecoveryMult was saved with the game and halved again on every load - a lasting change)
		if (FangInHand(p)) {
			auto& vt = p->GetActorRuntimeData().voiceTimer;
			if (vt > 0) vt = std::max(0.0f, vt - a_delta);
		}
		TickBaneMoves(p, a_delta);
		if (g_baneStorm > 0) {  // Alduin's shade: meteors on the dead round you
			g_baneStorm -= a_delta;
			if ((g_baneMeteor -= a_delta) <= 0) {
				g_baneMeteor = 0.6f;  // (fewer in the air at once)
				auto foes = Foes(p->GetPosition(), 1400.0f);
				const RE::NiPoint3 at = foes.empty() ? p->GetPosition() + RE::NiPoint3{ Rand(-600, 600), Rand(-600, 600), 0 } : foes[static_cast<std::size_t>(Rand(0, static_cast<float>(foes.size()) - 0.01f))]->GetPosition();
				// (Noah: the meteors themselves should be seen falling) Skyrim's fireball loosed from high above, falling on
				// the spot; the strike (ours) lands as it does
				// (Noah: "every 20 kills rains meteors on enemies for 10 seconds") ours, its fire tail seen the whole way down; its
				// strike where it lands
				Gun::Meteor(at, false, 1.2f, [](const RE::NiPoint3& hit) {
					Gun::MeteorImpact(hit, false, 0.9f);
					g_zones.push_back({ 4, hit, 240.0f, 0.15f, 0.0f, FangBase() * 2.0f, 0, false, 0 });   // (struck at once: it has landed)
					// (Noah, Dec 20: "Alduins bane should do normal fire debuff damage from all of its attacks (light, heavy, special)") the
					// storm's meteors set alight the dead they land among, as the light's slash and the heavy's breath do
					for (auto* f : Foes(hit, 240.0f)) Gun::Burn(f, FangBase() * BaneMult() * 0.3f, 4.0f, 0);
				});
			}
		}
	}
	void TickFang(float a_delta)
	{
		auto* p = RE::PlayerCharacter::GetSingleton();
		if (p) TickBane(p, a_delta);
		// (Dec 9, the sickle swung as a one-handed sword: its animations sent no "weaponSwing" tag, so none of its moves went off) a swing
		// is also the attack state turning to the swing itself - whichever comes first (MaceSwing hears one swing once)
		if (p) {
			static RE::ATTACK_STATE_ENUM prevAs = RE::ATTACK_STATE_ENUM::kNone;
			const auto as = p->AsActorState()->GetAttackState();
			if (as != prevAs) { if (static int said = 0; said++ < 200) logger::info("swing: attack state {} -> {}", static_cast<int>(prevAs), static_cast<int>(as)); }
			if (as == RE::ATTACK_STATE_ENUM::kSwing && prevAs != RE::ATTACK_STATE_ENUM::kSwing) g_weaponSwing = true;
			prevAs = as;
		}
		const int dev = g_devSwing.exchange(0);
		if ((g_weaponSwing.exchange(false) || dev) && p) {
			auto* proc = p->GetActorRuntimeData().currentProcess;
			auto* high = proc ? proc->high : nullptr;
			const bool power = dev ? dev == 2 : high && high->attackData && high->attackData->data.flags.any(RE::AttackData::AttackFlag::kPowerAttack);
			if (static int said = 0; said++ < 300) {   // (Dec 8, Noah: "fix it first" - real swings didn't set off the sickle's moves in a test: every swing logged)
				auto* w = p->GetEquippedObject(false);
				logger::info("swing: {} with {} (dev {}, attack data {})", power ? "heavy" : "light", w ? w->GetName() : "nothing", dev, high && high->attackData ? "yes" : "no");
			}
			Picks::WeaponSwing(power);   // (its own swing or heavy sound, the workshop's)
			Tablet::OnSwing(power);      // (Nov 27: the Tablet weapons' heavies, hit or miss)
			if (FangInHand(p)) BaneWind(p, power);  // (Noah: every class's every swing - wind slashes down the line that blow the dead FAR away)
			else if (SlayerInHand(p)) Classes::SlayerSwing(power);  // (Dragonbreaker: its embers spent on a charged swing)
			else if (Classes::ScytheInHand()) Classes::ScytheSwing(power);  // (Dec 10: the Alchemist's wonder, the Shadowflame Scythe)
			else Classes::MaceSwing(power);  // (the Alchemist's Shadowflame mace: its flames go out with every swing)
		}
		for (auto& t : g_twisters) {
			if (t.chase) {  // turn, slowly, toward the nearest of the dead
				RE::Actor* best = nullptr;
				float      bd = 1600.0f;
				for (auto* f : Foes(t.at, 1600.0f)) {
					if (const float d = f->GetPosition().GetDistance(t.at); d < bd) {
						bd = d, best = f;
					}
				}
				if (best && bd > 60.0f) {
					RE::NiPoint3 want = best->GetPosition() - t.at;
					want.z = 0;
					want.Unitize();
					t.dir = t.dir + (want - t.dir) * std::min(1.0f, a_delta * 2.5f);
					t.dir.z = 0;
					if (t.dir.Length() > 0.01f) {
						t.dir.Unitize();
					}
				}
			}
			t.at += t.dir * (t.speed * a_delta);
			if (float land = 0; RE::TES::GetSingleton()->GetLandHeight(t.at, land) && std::abs(land - t.at.z) < 300.0f) {
				t.at.z = land;
			}
			if (auto r = t.ref.get()) {
				r->SetPosition(t.at);
			}
			for (auto it = t.cd.begin(); it != t.cd.end();) {
				it = (it->second -= a_delta) <= 0 ? t.cd.erase(it) : std::next(it);
			}
			// (Noah: the bows' tornadoes drag in the dead close by and throw them up through the funnel, out of its top)
			if (t.chase) {
				auto* proc = RE::PlayerCharacter::GetSingleton()->GetActorRuntimeData().currentProcess;
				for (auto* f : Foes(t.at, 700.0f)) {
					if (f->IsDead() || t.cd.contains(f->GetFormID()) || !proc) {
						continue;
					}
					RE::NiPoint3 off = f->GetPosition() - t.at;
					off.z = 0;
					const float d = off.Length();
					if (d > 150.0f) {
						Spellcraft::Fling(f, t.at, -(1.6f + 1.4f * (1.0f - d / 700.0f)));  // drawn in
						t.cd[f->GetFormID()] = 0.45f;
					} else {
						// up through the middle: thrown from beneath, straight up
						proc->KnockExplosion(f, f->GetPosition() - RE::NiPoint3{ off.x * 0.3f, off.y * 0.3f, 220.0f }, 7.5f);
						if (t.row >= 0) {
							Spellcraft::BurstAt(t.row, t.at + RE::NiPoint3{ 0, 0, 300.0f }, 70.0f, 0.4f);
						}
						t.cd[f->GetFormID()] = 1.6f;
					}
				}
			}
			if ((t.tick -= a_delta) <= 0) {
				t.tick = 0.25f;
				for (auto* f : Foes(t.at, 230.0f)) {
					Damage(f, t.dmg, false, false, true);
					if (t.kind == 0) {
						g_dots.push_back({ f->GetHandle(), t.dmg * 0.5f, 3.0f, 0 });  // (fire: it burns on)
					}
					if (!f->IsDead() && !t.chase) {
						Stagger(f, 0.4f);
					}
				}
				if (t.row >= 0) {
					Spellcraft::BurstAt(t.row, t.at + RE::NiPoint3{ 0, 0, 90.0f }, 60.0f, 0.3f);
				}
			}
			if ((t.left -= a_delta) <= 0) {
				Gone(t.ref);
			}
		}
		std::erase_if(g_twisters, [](const Twister& t) { return t.left <= 0; });
	}
}
