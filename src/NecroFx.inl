// (Noah, Dec 22, 22:09: "2. all approved ... 4. All approved") the Necromancer's scythe moves, his summons' rise, and the cursed portal the night's dead arrive by, as he
// approved them: how every piece stands, moves, grows and dies is the clips' own (tools/necrospells.py, tools/deadportal.py), number for number. What they do to the dead is
// src/ClassMoves.inl and src/NecroSummons.inl; when the dead come, src/Director.cpp. Included by Gun.cpp after MageSpells.inl.
namespace
{
	// a point on the scythe's own blade as it is held now (its space: tools/necrospells.py - the blade's middle at (-20, 60, 0))
	RE::NiPoint3 ScytheBlade()
	{
		auto*      p = RE::PlayerCharacter::GetSingleton();
		const bool fp = FirstPerson();
		auto*      root = p ? p->Get3D(fp) : nullptr;
		auto*      n = root ? root->GetObjectByName("WEAPON") : nullptr;
		if (!n) return p ? p->GetPosition() + RE::NiPoint3{ 0, 0, 95.0f } : RE::NiPoint3{};
		const RE::NiPoint3 at = n->world.translate + n->world.rotate * (RE::NiPoint3{ -20.0f, 60.0f, 0.0f } * n->world.scale);
		return fp ? ViewmodelToWorld(at) : at;
	}
	float Tallness(RE::Actor* a_a) { return a_a ? std::clamp(a_a->GetHeight() / 128.0f, 0.6f, 2.4f) : 1.0f; }

	// ---- Death Mark: three hooks of bone in its chest, bound by a thread of soul light
	struct NecroMark { RE::ActorHandle who; Piece hooks, leak; float t = 0, secs = 10, rip = -1, turn = 0; bool fallen = false; };
	std::vector<std::unique_ptr<NecroMark>> g_nMarks;
	// ---- Soul Rip: the soul itself, wrenched out and dragged to the blade
	struct NecroSoul { Piece husk, shroud, stream; RE::NiPoint3 from; std::deque<RE::NiPoint3> path; float t = 0, size = 1; bool drunk = false; };
	std::vector<std::unique_ptr<NecroSoul>> g_nSouls;
	constexpr int   kSoulLengths = 9;
	constexpr float kSoulFly = 0.62f, kSoulGap = 13.0f;
	float           g_nDrunk = 9.0f;   // (seconds since the blade last drank one)

	// a chain of lengths laid along points, the first at the head (nodes S0..), each turned to the way the line runs
	void LayShroud(Piece& a_pc, const std::vector<RE::NiPoint3>& a_q, const RE::NiPoint3& a_d, const RE::NiPoint3& a_drop, float a_k)
	{
		const RE::NiPoint3 o = a_q.front();
		const int n = static_cast<int>(a_q.size());
		for (int j = 0; j < n; ++j) {
			const RE::NiPoint3 h = a_q[std::max(0, j - 1)] - a_q[std::min(n - 1, j + 1)];
			a_pc.Set(fmt::format("S{}", j), a_q[j] - o - a_drop, Spellcraft::Facing(h.Length() > 1.5f ? h : a_d), a_k);
		}
		a_pc.Place(o, RE::NiMatrix3{}, 1.0f);
	}
	std::vector<RE::NiPoint3> AlongPath(const RE::NiPoint3& a_head, const std::deque<RE::NiPoint3>& a_path, float a_gap)
	{
		std::vector<RE::NiPoint3> q{ a_head };
		RE::NiPoint3 b = a_head;
		float have = 0, need = a_gap;
		for (const auto& z : a_path) {
			const float d = z.GetDistance(b);
			while (d > 1e-3f && have + d >= need && static_cast<int>(q.size()) < kSoulLengths) q.push_back(b + (z - b) * ((need - have) / d)), need += a_gap;
			have += d, b = z;
		}
		while (static_cast<int>(q.size()) < kSoulLengths) q.push_back(q.back() - RE::NiPoint3{ 0, 0, 0.6f });
		return q;
	}
}

void NecroMarkOn(RE::Actor* a_a, float a_secs)
{
	if (!a_a) return;
	const auto h = a_a->GetHandle();
	for (auto& m : g_nMarks) if (m->who == h && m->rip < 0) { m->t = std::max(0.2f, std::min(m->t, 0.5f)), m->secs = a_secs; return; }   // (marked again: the same hooks hold on)
	const float k = Tallness(a_a);
	const RE::NiPoint3 c = a_a->GetPosition() + RE::NiPoint3{ 0, 0, 106.0f * k };
	Burst("mark_flash", c, RE::NiMatrix3{}, 0.35f * k, 1.05f * k, 0.16f, 1.0f);
	Sfx(gen::Sound::sx_nc_mark, &c, 0.9f, 0.05f);
	FlashLight(gen::kLightVoid, c, 0.16f, 1.3f, 0.0f);
	Shake(0.10f, c, 0.12f);
	if (g_nMarks.size() >= 14) return;   // (a crowd of them: the rest wear only the emblem over their bar)
	auto m = std::make_unique<NecroMark>();
	m->who = h, m->secs = a_secs, m->hooks = Piece("mark_hooks", false), m->leak = Piece("mark_leak", false);
	auto* p = RE::PlayerCharacter::GetSingleton();
	const RE::NiPoint3 d = p->GetPosition() - a_a->GetPosition();
	m->turn = std::atan2(d.y, d.x) + a_a->GetAngleZ();   // (set in the side you struck, and turning with it)
	g_nMarks.push_back(std::move(m));
}
void NecroMarkOff(RE::Actor* a_a)
{
	if (!a_a) return;
	for (auto& m : g_nMarks) if (m->who.get().get() == a_a && m->rip < 0) m->rip = m->t;
}
// (Noah, Dec 23, his pick: Soul Rip takes the marked who have just died too) the hooks stay in the body, holding its soul, so much longer
void NecroMarkFallen(RE::Actor* a_a, float a_secs)
{
	if (!a_a) return;
	const auto h = a_a->GetHandle();
	for (auto& m : g_nMarks) if (m->who == h) { m->rip = -1, m->fallen = true, m->secs = m->t + a_secs; return; }
	NecroMarkOn(a_a, a_secs);
	if (!g_nMarks.empty() && g_nMarks.back()->who == h) g_nMarks.back()->fallen = true;
}
RE::NiPoint3 BodyAt(RE::Actor* a_a)   // (its feet - or, fallen, a little under where its chest lies)
{
	if (a_a->IsDead()) if (auto* root = a_a->Get3D()) if (auto* n = root->GetObjectByName("NPC Spine2 [Spn2]")) return n->world.translate - RE::NiPoint3{ 0, 0, 20.0f };
	return a_a->GetPosition();
}
void NecroRipSoul(RE::Actor* a_a)
{
	if (!a_a) return;
	NecroMarkOff(a_a);
	const float        k = Tallness(a_a), up = a_a->IsDead() ? 0.35f : 1.0f;
	const RE::NiPoint3 feet = BodyAt(a_a), c = feet + RE::NiPoint3{ 0, 0, 84.0f * k * up };
	Burst("soul_tear", feet + RE::NiPoint3{ 0, 0, 106.0f * k * up }, Yaw(Rnd(0, 6.28f)), 0.35f * k, 1.1f * k, 0.20f, 1.0f);
	Smoke("soul_shreds", feet, k, 2.0f);
	Sfx(gen::Sound::sx_nc_rip, &c, 1.0f, 0.06f);
	FlashLight(gen::kLightVoid, c + RE::NiPoint3{ 0, 0, 10.0f }, 0.35f, 2.0f, 0.0f);
	Shake(0.24f, c, 0.22f);
	if (g_nSouls.size() >= 10) return;
	auto s = std::make_unique<NecroSoul>();
	s->husk = Piece("soul_husk", false), s->shroud = Piece("soul_shroud", false), s->stream = Piece("soul_stream", false), s->from = c, s->size = k;
	g_nSouls.push_back(std::move(s));
}

// ---- Soul-fed Blade: ghost fire over the scythe's own blade while it burns
namespace
{
	std::array<Piece, 2> g_fedFire, g_fedEmber;
	std::vector<std::pair<Piece, float>> g_fedGather;   // (the souls it has taken, coming up off the ground and into it)
	bool  g_fedOn = false, g_fedLit = false;
	float g_fedClock = 0, g_fedEnd = -1;
	constexpr float kFedWake = 0.62f;
	constexpr std::uint64_t kFedLoop = 0x46454455ull;
}
void NecroFedOn(bool a_on)
{
	if (a_on == g_fedOn) return;
	g_fedOn = a_on;
	if (a_on) {
		g_fedClock = 0, g_fedEnd = -1, g_fedLit = false;
		for (int v = 0; v < 2; ++v) g_fedFire[v].Gone(), g_fedEmber[v].Gone(), g_fedFire[v] = Piece("fed_fire", false), g_fedEmber[v] = Piece("fed_embers", false);
		for (auto& g : g_fedGather) g.first.Gone();
		g_fedGather.clear();
		for (int k = 0; k < 7; ++k) g_fedGather.emplace_back(Piece("soul_shroud", false), 0.045f * static_cast<float>(k));
	} else g_fedEnd = 0;
}
namespace
{
	void TickFed(float a_delta)
	{
		if (!g_fedOn && g_fedEnd < 0) return;
		auto* p = RE::PlayerCharacter::GetSingleton();
		if (!p || !p->Is3DLoaded()) return;
		g_fedClock += a_delta;
		if (g_fedEnd >= 0 && (g_fedEnd += a_delta) > 0.5f) {
			for (int v = 0; v < 2; ++v) g_fedFire[v].Gone(), g_fedEmber[v].Gone(), g_fedFire[v] = Piece{}, g_fedEmber[v] = Piece{};
			g_fedEnd = -1;
			Audio::LoopStop(kFedLoop, 400);
			return;
		}
		const float a = g_fedClock - kFedWake;
		if (float& t = g_fedClock; t - a_delta < 0.33f && t >= 0.33f) Sfx(gen::Sound::sx_nc_fed, nullptr, 1.0f);   // (its own whoomp 0.29 s in: on the lighting)
		const RE::NiPoint3 tip = ScytheBlade(), you = p->GetPosition();
		const Stand        w = You(0.0f);
		for (int k = 0; k < static_cast<int>(g_fedGather.size()); ++k) {
			auto& [pc, t0] = g_fedGather[k];
			const float u = (g_fedClock - t0) / 0.55f;
			if (u >= 1.0f) { pc.Gone(); continue; }
			if (u <= 0.0f) continue;
			const float ph = static_cast<float>(k) * 0.9f;
			const RE::NiPoint3 s0 = w.At({ std::cos(ph + 0.5f) * 110.0f, 70.0f + std::sin(ph + 0.5f) * 70.0f, 6.0f });
			auto at = [&](float q) {
				const float e = std::pow(q, 1.8f), an = ph + 2.6f * q;
				return s0 * (1 - e) + tip * e + w.r * RE::NiPoint3{ std::cos(an * 2) * 26.0f, std::sin(an) * 10.0f, std::sin(an * 2) * 20.0f + 14.0f } * ((1 - e) * std::min(1.0f, q * 3));
			};
			std::vector<RE::NiPoint3> q;
			for (int j = 0; j < kSoulLengths; ++j) q.push_back(at(std::max(0.0f, u - 0.030f * (1 - 0.62f * u) * static_cast<float>(j))));
			pc.Light(std::min(1.0f, u * 5) * std::min(1.0f, (1 - u) * 8) * 1.3f);
			LayShroud(pc, q, tip - q.front(), {}, 0.55f * (1 - 0.45f * u));
		}
		const bool  out = p->AsActorState()->IsWeaponDrawn() && Classes::SwordClass(p->GetEquippedObject(false)) == 0;
		const float on = std::clamp(a / 0.16f, 0.0f, 1.0f) * (g_fedEnd >= 0 ? 1.0f - g_fedEnd / 0.5f : 1.0f);
		for (int v = 0; v < 2; ++v) {
			auto* root = p->Get3D(v == 1);
			auto* wn = root ? root->GetObjectByName("WEAPON") : nullptr;
			auto* node = wn ? wn->AsNode() : nullptr;
			for (auto* pc : { &g_fedFire[v], &g_fedEmber[v] }) {
				if (!pc->own.obj) continue;
				if (!out || !node || a < 0) { pc->own.Detach(); continue; }
				if (pc->own.obj->parent != node) pc->own.Attach(node), pc->own.obj->local = RE::NiTransform{}, StartFromNow(pc->own.obj.get());
				RE::BSVisit::TraverseScenegraphObjects(pc->own.obj.get(), [](RE::NiAVObject* x) { if (netimmerse_cast<RE::NiParticleSystem*>(x)) x->GetFlags().set(RE::NiAVObject::Flag::kAlwaysDraw); return RE::BSVisit::BSVisitControl::kContinue; });
			}
			g_fedFire[v].Light(on * (1.0f + 0.6f * std::exp(-std::max(0.0f, a) * 4)));
			if (g_fedEnd >= 0) g_fedEmber[v].Pour(false);
		}
		if (a >= 0 && !g_fedLit) {   // (it catches)
			g_fedLit = true;
			Shake(0.30f, you, 0.3f);
			auto* root = p->Get3D(FirstPerson());
			if (auto* n = root && out ? root->GetObjectByName("WEAPON") : nullptr) {
				const RE::NiPoint3 at = n->world.translate;
				if (FirstPerson()) Burst("fed_burst", ViewmodelToWorld(at), n->world.rotate, 0.85f, 1.05f, 0.30f, 0.8f); else Burst("fed_burst", at, n->world.rotate, 0.9f, 1.2f, 0.32f, 1.0f);
			}
			FlashLight(gen::kLightVoid, tip, 0.5f, 1.8f, 0.1f);
		}
		if (out && a > 0.4f && g_fedEnd < 0) { if (!Audio::Looping(kFedLoop)) Audio::LoopAt(kFedLoop, gen::Sound::sx_nc_burn_loop, you, 0.5f); Audio::LoopMove(kFedLoop, you); }
		else Audio::LoopStop(kFedLoop, 300);
	}

	void TickMarks(float a_delta)
	{
		for (auto& mp : g_nMarks) {
			auto& m = *mp;
			auto  a = m.who.get();
			m.t += a_delta;
			const float gone = m.rip >= 0 ? m.t - m.rip : -1.0f;
			if (!a || !a->Is3DLoaded() || a->IsDisabled() || gone > 0.10f) { m.secs = -1; continue; }
			if (m.rip < 0 && (m.t > m.secs || (a->IsDead() && !m.fallen))) m.rip = m.t;   // (its time out, or it fell: the hooks let go)
			const float  k = Tallness(a.get()), e = 1.0f - std::pow(1.0f - std::clamp(m.t / 0.11f, 0.0f, 1.0f), 2.0f), pull = gone >= 0 ? std::clamp(gone / 0.10f, 0.0f, 1.0f) : 0.0f;
			RE::NiPoint3 c = a->GetPosition() + RE::NiPoint3{ 0, 0, 106.0f * k };
			if (auto* root = a->Get3D()) if (auto* n = root->GetObjectByName("NPC Spine2 [Spn2]")) c = n->world.translate + RE::NiPoint3{ 0, 0, 4.0f * k };
			const float face = m.turn - a->GetAngleZ();
			constexpr float kAn[3]{ -0.80f, 0.80f, kPi }, kUp[3]{ 0.0f, -3.0f, 7.0f };
			for (int i = 0; i < 3; ++i) {
				const float an = face + kAn[i];
				m.hooks.Set(fmt::format("H{}", i), RE::NiPoint3{ std::cos(an), std::sin(an), 0 } * (4.0f + 44.0f * (1 - e) + 16.0f * pull) + RE::NiPoint3{ 0, 0, kUp[i] + 10.0f * (1 - e) }, Yaw(an), 1.0f);
			}
			m.hooks.Light(e * (1 - pull));
			m.hooks.Place(c, RE::NiMatrix3{}, k);
			if (gone >= 0) m.leak.Pour(false); else m.leak.Place(BodyAt(a.get()), RE::NiMatrix3{}, k);
		}
		for (auto& m : g_nMarks) if (m->secs < 0) m->hooks.Gone(), m->leak.Gone();
		std::erase_if(g_nMarks, [](const auto& m) { return m->secs < 0; });
	}
	void TickSouls(float a_delta)
	{
		g_nDrunk += a_delta;
		const RE::NiPoint3 to = g_nSouls.empty() ? RE::NiPoint3{} : ScytheBlade();
		for (auto& sp : g_nSouls) {
			auto& s = *sp;
			s.t += a_delta;
			const float a = s.t / kSoulFly;
			if (a >= 1.0f) {
				if (!s.drunk) s.drunk = true, g_nDrunk = 0, s.husk.Gone(), s.shroud.Gone(), s.stream.Pour(false), Sfx(gen::Sound::sx_nc_drink, &to, 0.8f, 0.05f), Shake(0.08f, to, 0.12f), FlashLight(gen::kLightVoid, to, 0.25f, 0.9f, 0.0f);
				continue;
			}
			RE::NiPoint3 d = to - s.from;
			const float  len = std::max(1.0f, d.Length()), w = std::clamp(a / 0.30f, 0.0f, 1.0f), u = std::pow(std::clamp((a - 0.30f) / 0.70f, 0.0f, 1.0f), 2.1f), k = (1.0f - 0.80f * std::pow(u, 1.3f)) * s.size;
			const RE::NiPoint3 p = s.from + d * (26.0f / len * (1.0f - std::pow(1.0f - w, 3.0f)) * (1 - u)) + d * u + RE::NiPoint3{ 0, 0, 22.0f * std::sin(kPi * std::clamp(a, 0.0f, 1.0f)) };
			s.path.push_front(p);
			while (s.path.size() > 120) s.path.pop_back();
			d = to - p;
			if (d.Length() < 0.01f) d = { 0, 1, 0 };
			d.Unitize();
			const float fade = std::clamp((1.0f - a) / 0.10f, 0.0f, 1.0f);
			s.husk.Light((a < 0.3f ? 1.25f : 1.0f) * fade);
			s.husk.Place(p, Yaw(std::atan2(-d.x, d.y)) * AboutAxis({ 1, 0, 0 }, -0.55f * w - 0.75f * u), k);
			s.shroud.Light(0.9f * fade);
			LayShroud(s.shroud, AlongPath(p, s.path, kSoulGap * k), d, RE::NiPoint3{ 0, 0, 24.0f * k * (1 - u) }, k * (0.05f + 0.95f * w));
			s.stream.Place(p, Spellcraft::Facing(d), (1 - 0.6f * u) * s.size);
		}
		for (auto& s : g_nSouls) if (s->t > kSoulFly + 0.9f) s->stream.Gone();
		std::erase_if(g_nSouls, [](const auto& s) { return s->t > kSoulFly + 0.9f; });
	}
}

// ---- one of your undead let go (its time is up, or a newer one takes its place): it comes apart into shreds of violet soul
void SummonGone(const RE::NiPoint3& a_feet)
{
	Smoke("soul_shreds", a_feet, 1.0f, 2.0f);
	Sfx(gen::Sound::sx_nc_drink, &a_feet, 0.6f, 0.08f);
	FlashLight(gen::kLightVoid, a_feet + RE::NiPoint3{ 0, 0, 80.0f }, 0.3f, 1.2f, 0.0f);
}

// ---- the summoned dead climb out of the ground: it splits and burns violet, the earth is thrown, and the body heaves itself up and out. a_who: the body, once there is one
void GraveRise(const RE::NiPoint3& a_at, float a_size, std::function<RE::Actor*()> a_who)
{
	const RE::NiPoint3 g = Floor(a_at);
	const float        yaw = Rnd(0, 6.28f);
	struct Body { float t = -1; RE::NiPoint3 at; bool over = false; };
	auto b = std::make_shared<Body>();
	const RE::NiMatrix3 lie = LandLie(g, 70.0f * a_size);
	Sfx(gen::Sound::sx_nc_grave, &g, 1.0f, 0.12f);
	Begin(-0.22f, Pieces(Piece("grave_ground", false), Piece("grave_fire", false), Piece("grave_mound", false), Piece("grave_mist", false)), [=](Show& s, float a_delta) {
		const float a = s.t, e = 1.0f - std::pow(1.0f - std::clamp((a + 0.22f) / 0.24f, 0.0f, 1.0f), 3.0f), c = std::clamp((a - 2.3f) / 0.6f, 0.0f, 1.0f);
		if (s.At(1, 0.0f)) Smoke("grave_burst", g, a_size, 2.6f), ThrowStones(g, 300.0f, a_size), Shake(0.22f, g, 0.3f), FlashLight(gen::kLightVoid, g + RE::NiPoint3{ 0, 0, 34.0f }, 0.8f, 0.7f, 1.1f);
		if (s.At(2, 0.62f)) ThrowStones(g, 170.0f, a_size), Shake(0.08f, g, 0.15f);
		if (c < 1) s.p[0].Light((0.17f * std::exp(-std::max(0.0f, a) * 1.1f) + 0.05f) * (1 - c)), s.p[0].Place(g + RE::NiPoint3{ 0, 0, 1.0f }, lie * Yaw(yaw), (0.05f + 0.95f * e) * (1 - 0.98f * c * c) * a_size);
		else if (s.At(3, 0)) s.p[0].Gone();
		if (const float f = std::clamp((a + 0.02f) / 0.2f, 0.0f, 1.0f) * std::clamp((1.9f - a) / 0.8f, 0.0f, 1.0f); f > 0) s.p[1].Light(0.36f * f), s.p[1].Place(g, lie * Tall(0.1f + 0.9f * f), a_size);
		else if (a > 1.9f && s.At(4, 0)) s.p[1].Gone();
		const float m = std::clamp(a / 0.12f, 0.0f, 1.0f), k = m * (1 - std::clamp((a - 2.2f) / 0.7f, 0.0f, 1.0f));
		if (k > 0) {
			for (int j = 0; j < 13; ++j) {
				const std::string n = fmt::format("M{}", j);
				const RE::NiPoint3 q = s.p[2].Rest(n);
				s.p[2].Set(n, { q.x * (0.55f + 0.45f * m), q.y * (0.55f + 0.45f * m), q.z - 16.0f * (1 - k) }, Yaw(static_cast<float>(j)), 0.3f + 0.7f * m);
			}
			s.p[2].Place(g, lie, a_size);
		} else if (a > 2.9f && s.At(5, 0)) s.p[2].Gone();
		if (a > 0 && a < 1.7f) s.p[3].Place(g, RE::NiMatrix3{}, a_size); else if (a >= 1.7f && s.At(6, 0)) s.p[3].Pour(false);
		// the body: it stands still, unseen under the ground, and is brought up through it in heaves; then it is let go
		if (auto* w = b->over ? nullptr : a_who ? a_who() : nullptr) {
			if (w->IsDead() || w->IsDisabled()) b->over = true;
			else if (w->Is3DLoaded()) {
				if (b->t < 0) b->t = 0, b->at = w->GetPosition(), w->EnableAI(false), w->SetCollision(false);
				b->t += a_delta;
				constexpr float T[7]{ 0, 0.16f, 0.40f, 0.52f, 0.95f, 1.10f, 1.45f }, H[7]{ 0, 0.22f, 0.40f, 0.43f, 0.86f, 0.90f, 1.0f };
				float h = 1.0f;
				for (int i = 0; i < 6; ++i) if (b->t < T[i + 1]) { h = H[i] + (H[i + 1] - H[i]) * (b->t - T[i]) / (T[i + 1] - T[i]); break; }
				if (b->t >= 1.45f) {
					w->SetPosition(b->at + RE::NiPoint3{ 0, 0, 4.0f }, true), w->SetCollision(true), w->EnableAI(true), b->over = true;
					logger::info("necromancer: {} is out of the ground at ({:.0f},{:.0f},{:.0f})", w->GetName(), b->at.x, b->at.y, b->at.z);
				} else {
					w->SetPosition(b->at - RE::NiPoint3{ 0, 0, 138.0f * a_size * (1 - h) }, true);
					if (auto* r = w->Get3D()) {   // (bent forward over its hands as it comes)
						RE::NiMatrix3 y = Yaw(-w->GetAngleZ() - 0.16f * std::sin(b->t * 8) * (1 - h));
						r->local.rotate = y * AboutAxis({ 1, 0, 0 }, -0.62f * std::sin(kPi * h) - 0.05f * std::sin(b->t * 11) * (1 - h));
						RE::NiUpdateData u;
						r->Update(u);
					}
				}
			}
		}
		if (a >= 4.0f && !b->over) {   // (never left half in the ground)
			if (auto* w = a_who ? a_who() : nullptr; w && b->t >= 0) w->SetPosition(b->at + RE::NiPoint3{ 0, 0, 4.0f }, true), w->SetCollision(true), w->EnableAI(true);
			b->over = true;
		}
		return a < 3.6f || (!b->over && a < 4.1f);
	});
}

// ---- the cursed portal (Dec 22, 19:30, his pick "Cursed portal"): a ragged tear of green opens in the air, one of the dead comes out of it, it snaps shut; an elite's or a boss's red and bigger
namespace
{
	struct CursedPortal { Piece tear, ground, vortex, deep, orbit; float heave = -9.0f; int heaves = 0; RE::NiPoint3 at; RE::NiMatrix3 r, lie; float t = 0, size = 1; bool red = false; unsigned did = 0; float hold = 1.75f, lit = 0; unsigned id = 0; };   // (hold: how long it stands open - Dec 23, as long as the dead keep coming out of it)
	unsigned g_portalIds = 0;
	std::vector<std::unique_ptr<CursedPortal>> g_portals;
	constexpr float kPortOpen = 0.34f, kPortHold = 1.75f, kPortShut = 0.13f;
	void TickPortals(float a_delta)
	{
		for (auto& pp : g_portals) {
			auto& o = *pp;
			o.t += a_delta;
			const float  q = o.t, z = o.size;
			const char*  c = o.red ? "r" : "g";
			const auto   light = o.red ? gen::kLightBlood : gen::kLightCurse;
			auto once = [&](int k, float w) { if (q < w || (o.did & (1u << k))) return false; o.did |= 1u << k; return true; };
			// (Dec 23, his game filmed from the side: the tunnel behind the mouth showed from outside, like a horn lying in the air) its mouth
			// always turns to whoever looks, so only ever the inside of it is seen; the broken ground under it stays as it lay
			if (auto* cam = RE::PlayerCamera::GetSingleton(); cam && cam->cameraRoot) {
				auto d = cam->cameraRoot->world.translate - o.at;
				d.z = 0;
				if (d.Length() > 40.0f) d.Unitize(), o.r = Spellcraft::Facing(d);
			}
			const RE::NiPoint3 fw{ o.r.entry[0][1], o.r.entry[1][1], 0.0f };
			auto* pl = RE::PlayerCharacter::GetSingleton();
			const float far_ = pl ? pl->GetPosition().GetDistance(o.at) : 0.0f, vol = std::clamp(1.15f - far_ / 2600.0f, 0.0f, 1.0f) * (o.red ? 0.95f : 0.55f);
			// (subtle, his Dec 3 "more subtle": many open in one night - the common ones never two at once)
			const float gap = o.red ? 0.0f : 0.35f;
			if (once(0, 0.0f)) {
				if (vol > 0.03f) Sfx(o.red ? gen::Sound::sx_portal_open_great : gen::Sound::sx_portal_open, &o.at, vol, gap);
				Burst(o.red ? "portal_open_r" : "portal_open_g", o.at, o.r, 0.85f * z, 1.12f * z, 0.24f, 1.0f);
				FlashLight(light, o.at + fw * 34.0f * z + RE::NiPoint3{ 0, 0, 78.0f * z }, 0.4f, 1.4f, o.hold - 0.2f), o.lit = o.hold - 0.2f;
			}
			else if (q >= o.lit && q < o.hold - 0.3f) FlashLight(light, o.at + fw * 34.0f * z + RE::NiPoint3{ 0, 0, 78.0f * z }, 0.4f, 1.0f, 0.8f), Smoke(o.red ? "portal_fog_r" : "portal_fog_g", o.at, z, 1.6f, fw), o.lit = q + 0.8f;   // (held open past what it was opened for)
			if (once(1, 0.10f)) { Smoke(o.red ? "portal_burst_r" : "portal_burst_g", o.at, z, 1.8f, fw); if (o.red) Shake(0.25f, o.at, 0.3f); if (vol > 0.03f) Sfx(gen::Sound::sx_portal_breath, &o.at, vol, gap); }
			if (once(2, 0.12f)) Smoke(o.red ? "portal_fog_r" : "portal_fog_g", o.at, z, o.hold + 0.6f, fw);
			if (once(3, o.hold - 0.1f) && vol > 0.03f) Sfx(o.red ? gen::Sound::sx_portal_snap_great : gen::Sound::sx_portal_snap, &o.at, vol, gap);
			if (once(4, o.hold + kPortShut * 0.6f)) Burst(o.red ? "portal_snap_r" : "portal_snap_g", o.at, o.r, 0.85f * z, 1.15f * z, 0.34f, 1.0f), Smoke("portal_dust", o.at, z, 1.8f);
			if (once(5, o.hold + 0.06f) && o.red) Shake(0.3f, o.at, 0.25f);
			(void)c;
			// how open it stands: a crack, thrown wide past its size, breathing, then shut to a line
			if (q < o.hold + kPortShut) {
				const float u = std::clamp((q - 0.05f) / kPortOpen, 0.0f, 1.0f), cl = std::clamp((q - o.hold) / kPortShut, 0.0f, 1.0f);
				float x = 1.0f - std::pow(1.0f - u, 3.0f) * std::cos(u * 7), h = 0.55f + 0.45f * std::clamp(q / 0.16f, 0.0f, 1.0f);
				if (u >= 1) x *= 1 + 0.035f * std::sin(q * 9);
				x = std::max(0.02f, x * (1 - cl * cl)), h *= 1 + 0.06f * cl;
				RE::NiMatrix3 m = o.r;
				const float   dp = 0.35f + 0.65f * std::min(1.0f, x);
				for (int i = 0; i < 3; ++i) m.entry[i][0] *= x, m.entry[i][1] *= dp, m.entry[i][2] *= h;
				// (Dec 23, 12:07: "some more oomf while it's sitting there open and enemies popping out of it ... look like a real portal") each one through
				// throws the mouth wider for a moment, brighter with it; inside, two wound sheets of arms turn at their own pace, made round and laid on the
				// mouth's shape; broken stone rides round it (tools/deadportal.py: the same numbers)
				const float hq = q - o.heave, hv = hq >= 0 && hq < 2 ? 0.17f * std::exp(-hq * 5.5f) * std::cos(hq * 13) : 0.0f, stir = hq > -0.2f && hq < 2 ? std::exp(-std::abs(hq) * 4) : 0.0f;
				for (int i = 0; i < 3; ++i) m.entry[i][0] *= 1 + hv, m.entry[i][2] *= 1 + hv * 0.6f;
				o.tear.Light(std::min(1.0f, q * 9) * (1 + 0.55f * stir));
				o.tear.Place(o.at, m, z);
				RE::NiMatrix3 rnd = m;   // (from round to the mouth's own oval: 44 and 86 over 60)
				for (int i = 0; i < 3; ++i) rnd.entry[i][0] *= 44.0f / 60.0f, rnd.entry[i][2] *= 86.0f / 60.0f;
				const RE::NiPoint3 mid = o.at + m * RE::NiPoint3{ 0, 0, 78.0f * z };
				auto spin = [](float a) { RE::NiMatrix3 y; const float c = std::cos(a), s = std::sin(a); y.entry[0][0] = c, y.entry[0][1] = 0, y.entry[0][2] = s, y.entry[1][0] = 0, y.entry[1][1] = 1, y.entry[1][2] = 0, y.entry[2][0] = -s, y.entry[2][1] = 0, y.entry[2][2] = c; return y; };
				const float lit = std::min(1.0f, q * 5) * (1 + 0.5f * stir);
				o.vortex.Light(lit), o.deep.Light(lit);
				o.vortex.Place(mid, rnd * spin(std::remainder(1.5f * q, 6.2831853f)), z), o.deep.Place(mid, rnd * spin(std::remainder(2.7f * q, 6.2831853f)), z);
				const float g0 = std::clamp((q - 0.25f) / 0.7f, 0.0f, 1.0f), grown = g0 * g0 * (3 - 2 * g0), end = std::clamp((q - o.hold + 0.25f) / 0.3f, 0.0f, 1.0f);
				if (grown > 0.01f) o.orbit.Light(grown), o.orbit.Place(o.at + RE::NiPoint3{ 0, 0, 78.0f * z }, o.r * spin(std::remainder(1.15f * q, 6.2831853f)), z * (0.55f + 0.45f * grown) * (1 + 0.5f * hv) * (1 - 0.8f * end * end));
			} else if (once(6, 0)) o.tear.Gone(), o.vortex.Gone(), o.deep.Gone(), o.orbit.Gone();
			if (q > 0.08f) {
				const float e = 1.0f - std::pow(1.0f - std::clamp((q - 0.08f) / 0.3f, 0.0f, 1.0f), 3.0f), g = std::clamp((q - o.hold - 1.0f) / 0.6f, 0.0f, 1.0f);
				o.ground.Light((q < o.hold ? 0.30f + 0.08f * std::sin(q * 5) + (q - o.heave < 2 && q >= o.heave ? 0.4f * std::exp(-(q - o.heave) * 4) : 0.0f) : 0.5f * std::exp(-(q - o.hold) * 1.6f)) * (1 - g));
				o.ground.Place(o.at + RE::NiPoint3{ 0, 0, 1.0f }, LandLie(o.at, 60.0f * z) * o.lie, z * (0.05f + 0.95f * e) * (1 - 0.98f * g * g));
			}
		}
		for (auto& o : g_portals) if (o->t > o->hold + 1.6f) o->tear.Gone(), o->ground.Gone(), o->vortex.Gone(), o->deep.Gone(), o->orbit.Gone();
		std::erase_if(g_portals, [](const auto& o) { return o->t > o->hold + 1.6f; });
	}
}
void HoldPortal(unsigned a_id, float a_secs)   // (kept open at least this much longer)
{
	if (!a_id) return;
	for (auto& o : g_portals) if (o->id == a_id && o->t < o->hold) o->hold = std::max(o->hold, o->t + a_secs);
}
// (Dec 23) one of them comes through: a ring of its fire thrown off the lip, sparks, a flash, a crack of it (never two sounds at once)
void HeavePortal(unsigned a_id)
{
	if (!a_id) return;
	for (auto& p : g_portals) {
		auto& o = *p;
		if (o.id != a_id || o.t >= o.hold) continue;
		o.heave = o.t, ++o.heaves;
		const char* c = o.red ? "r" : "g";
		const RE::NiPoint3 fw{ o.r.entry[0][1], o.r.entry[1][1], 0.0f };
		Burst(o.red ? "portal_surge_r" : "portal_surge_g", o.at, o.r, 0.96f * o.size, 1.2f * o.size, 0.42f, 1.0f);
		Smoke(o.red ? "portal_burst_r" : "portal_burst_g", o.at, o.size * 0.9f, 1.8f, fw);
		FlashLight(o.red ? gen::kLightBlood : gen::kLightCurse, o.at + fw * 60.0f * o.size + RE::NiPoint3{ 0, 0, 80.0f * o.size }, 0.7f, 1.4f, 0.35f);
		Shake(o.red ? 0.28f : 0.07f, o.at, 0.2f);
		auto*       pl = RE::PlayerCharacter::GetSingleton();
		const float vol = std::clamp(1.0f - (pl ? pl->GetPosition().GetDistance(o.at) : 0.0f) / 2400.0f, 0.0f, 1.0f) * (o.red ? 0.8f : 0.45f);
		if (o.heaves > 1 && vol > 0.03f) Sfx(gen::Sound::sx_portal_breath, &o.at, vol, 0.25f);
		(void)c;
	}
}
// (Dec 23, 12:15: "the necromancer summons look like they spawn floating in the air") the aim's point is the middle of a foe's body when you point at one, or
// high on a wall: the floor under it, from below any body standing there
RE::NiPoint3 SummonFloor(const RE::NiPoint3& a_aim)
{
	auto*       pl = RE::PlayerCharacter::GetSingleton();
	RE::NiPoint3 from = a_aim;
	if (auto* l = RE::ProcessLists::GetSingleton()) {
		for (auto& h : l->highActorHandles) {
			auto a = h.get();
			if (!a || !a->Is3DLoaded() || a->IsDisabled()) continue;
			const auto p = a->GetPosition();
			if (std::hypot(p.x - a_aim.x, p.y - a_aim.y) < 95.0f && a_aim.z > p.z - 40.0f && a_aim.z < p.z + 260.0f) from.z = std::min(from.z, p.z);
		}
	}
	RE::NiPoint3 g;
	if (FloorUnder(from, 35.0f, 1500.0f, g)) return g;
	if (float z = 0; pl && RE::TES::GetSingleton()->GetLandHeight(a_aim, z) && std::abs(z - pl->GetPositionZ()) < 1200.0f) return { a_aim.x, a_aim.y, z };
	return { a_aim.x, a_aim.y, pl ? pl->GetPositionZ() : a_aim.z };
}
unsigned OpenPortal(const RE::NiPoint3& a_at, const RE::NiPoint3& a_toward, bool a_great, float a_longer)
{
	auto* pl = RE::PlayerCharacter::GetSingleton();
	if (!pl || g_portals.size() >= 16 || pl->GetPosition().GetDistance(a_at) > 7000.0f) return 0;   // (a flood of them, or too far to be seen: that one only fades in)
	auto o = std::make_unique<CursedPortal>();
	const char* t = a_great ? "portal_r" : "portal_g";
	o->tear = Piece(t, false), o->ground = Piece(a_great ? "portal_ground_r" : "portal_ground_g", false), o->red = a_great, o->size = a_great ? 1.42f : 1.0f;
	if (!o->tear.own.obj) return 0;
	o->vortex = Piece(a_great ? "portal_vortex_r" : "portal_vortex_g", false), o->deep = Piece(a_great ? "portal_deep_r" : "portal_deep_g", false), o->orbit = Piece(a_great ? "portal_orbit_r" : "portal_orbit_g", false);
	RE::NiPoint3 d = a_toward - a_at;
	d.z = 0;
	if (d.Length() < 1.0f) d = { 0, 1, 0 };
	d.Unitize();
	o->r = o->lie = Spellcraft::Facing(d);
	o->at = a_at - d * (14.0f * o->size);   // (the body stands in its mouth, and walks out of it)
	if (static int n = 0; n++ < 400) logger::info("portal: {} opens at ({:.0f},{:.0f},{:.0f})", a_great ? "red" : "green", a_at.x, a_at.y, a_at.z);
	o->hold = kPortHold + a_longer, o->id = ++g_portalIds;
	const unsigned id = o->id;
	g_portals.push_back(std::move(o));
	return id;
}

void TickNecroFx(float a_delta) { TickMarks(a_delta), TickSouls(a_delta), TickFed(a_delta), TickPortals(a_delta); }
void NecroFxReset()   // (a save loading: nothing of these belongs to it)
{
	for (auto& m : g_nMarks) m->hooks.Gone(), m->leak.Gone();
	for (auto& s : g_nSouls) s->husk.Gone(), s->shroud.Gone(), s->stream.Gone();
	// (his playtest, Dec 23: "I see the summon portals floating randomly") the swirl, the tunnel and the stones round it were left hanging in the world after every load
	for (auto& o : g_portals) o->tear.Gone(), o->ground.Gone(), o->vortex.Gone(), o->deep.Gone(), o->orbit.Gone();
	for (auto& g : g_fedGather) g.first.Gone();
	for (int v = 0; v < 2; ++v) g_fedFire[v].Gone(), g_fedEmber[v].Gone(), g_fedFire[v] = Piece{}, g_fedEmber[v] = Piece{};
	g_nMarks.clear(), g_nSouls.clear(), g_portals.clear(), g_fedGather.clear();
	g_fedOn = false, g_fedEnd = -1;
	Audio::LoopStop(kFedLoop, 0);
}
