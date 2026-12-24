// (Noah, Dec 16: the Echo Altar trials redesigned - his picks) the pool of twelve: each altar draws four (Curse.cpp DrawFor), one after
// another, all at night; a failed one begins again 30 s later; the Dragon Priest comes after the fourth. Included in src/Curse.cpp's
// own namespace: what runs while a trial is under way in the city you stand in, its line under the compass, where it points you, and
// what a death, a kill's kind or a wound means to it.
//   hold       Hold the Light: kills inside the floating ring of runes (tools/runering.py) fill it
//   rot        Purge the Rot: n rot-seals out in the city (the old Priest's seal, trial/seal.nif) raise the dead; strike each to break it
//   defend     Defend the Altar: the dead are sent for the altar, not you; keep it standing for the seconds
//   stones     Capture the Stones: three runestones (shrine/pillarrock.nif) woken one after another by standing at them
//   totems     Shoot the Totems: n small dragon skulls on roofs and ledges, struck with any blow, cast, shot or throw
//   bloodmoon  Blood Moon: the sky red, the dead twice as many, no wound closing on its own, for the seconds
//   ravens     Spirit Ravens: n spectral ravens (tools/ravenfx.py) circling over the city, brought down with shots, casts or throws
//   wraiths    The Wraiths: elites in violet that heal whole outside the altar's light
//   marked     The Marked One: an elite carrying an altar stone runs for the city's edge
//   challenge  The Altar's Challenge: n kills by a rule (steel only, magic only, untouched)
//   carry      Carry the Souls: souls left by the dead, carried to the altar; a wound drops them
//   shards     Echo Shards: shards left by the dead, fading in 10 s

float g_wispT = 0;   // (the souls' rising sound: not more than one at a time)

struct TrialPiece
{
	RE::ObjectRefHandle          ref;
	RE::ObjectRefHandle          ref2;   // (a second model with it: the totem's dragon skull)
	RE::NiPoint3                 at{};
	int                          hits = 0;
	float                        cool = 0, ang = 0, spawnT = 0, r = 0, h = 0, w = 0, ph = 0;
	bool                         gone = false;
	std::vector<RE::ActorHandle> foes;
};
struct TrialDrop
{
	RE::ObjectRefHandle ref;
	RE::NiPoint3        at{};
	float               age = 0, life = 20, ang = 0;
	bool                carried = false;
};
struct TrialRun
{
	int                          town = -1, kind = -1, tries = 0;
	bool                         placed = false, begun = false;
	float                        t = 0, spawnT = 0, aux = 0, hp = 100, callT = 0, hitT = 0, pathT = 0, warnT = 0, lastHealth = -1;
	std::vector<TrialPiece>      pieces;
	std::vector<RE::ActorHandle> foes;
	RE::ActorHandle              target;
	RE::ObjectRefHandle          mark, stone;
	RE::NiPoint3                 goal{};
	std::vector<TrialDrop>       drops;
} g_run;

// (Dec 19: his trial pieces' own sounds, ElevenLabs - notes/sfx_needed.md) each piece's idle loop rides on its model, keyed by
// the piece; all of them stopped whenever the run is cleared
std::set<std::uint64_t> g_trialLoops;
std::uint64_t TKey(int a_slot, int a_i) { return 0x7A000000ull + static_cast<std::uint64_t>(a_slot) * 64ull + static_cast<std::uint64_t>(a_i); }
void TLoop(int a_slot, int a_i, gen::Sound a_s, RE::ObjectRefHandle a_on)
{
	const auto k = TKey(a_slot, a_i);
	if (Audio::Looping(k)) return;
	auto r = a_on.get();
	if (!r || !r->Get3D()) return;
	Audio::LoopStart(k, a_s, r.get());
	g_trialLoops.insert(k);
}
void TLoopActor(int a_slot, int a_i, gen::Sound a_s, RE::Actor* a_on)
{
	const auto k = TKey(a_slot, a_i);
	if (Audio::Looping(k) || !a_on) return;
	Audio::LoopStart(k, a_s, a_on);
	g_trialLoops.insert(k);
}
void TLoopStop(int a_slot, int a_i, int a_fade = 400)
{
	const auto k = TKey(a_slot, a_i);
	Audio::LoopStop(k, a_fade);
	g_trialLoops.erase(k);
}
void TLoopStopAll()
{
	for (const auto k : g_trialLoops) Audio::LoopStop(k, 600);
	g_trialLoops.clear();
}

void ClearTrialRun()
{
	TLoopStopAll();
	auto& R = g_run;
	for (auto& p : R.pieces) Gun::RemoveModel(p.ref), Gun::RemoveModel(p.ref2);
	for (auto& d : R.drops) Gun::RemoveModel(d.ref);
	Gun::RemoveModel(R.stone);
	Gone(R.mark);
	if (R.kind == gen::kTrial_bloodmoon) Director::TrialBloodSky(false);
	if (R.kind == gen::kTrial_marked) {   // (the Marked One left behind: let go, its stone with it)
		if (auto a = R.target.get(); a && !a->IsDead()) a->Disable();
	}
	if (R.kind == gen::kTrial_wraiths) {   // (Dec 24: those of last night stayed on after dawn, hunting you and counting for nothing)
		for (auto& h : R.foes) if (auto a = h.get(); a && !a->IsDead()) a->Disable();
	}
	R = {};
}
bool TrialOwns(RE::TESObjectREFR* a_r)
{
	for (auto& p : g_run.pieces) if (p.ref.get().get() == a_r) return true;
	return false;
}
float TrialSpawnBoost() { return g_run.kind == gen::kTrial_bloodmoon && g_run.begun ? 2.2f : 1.0f; }

// ---- the pieces every trial uses
RE::NiPoint3 AltarStone(int a_z, const RE::NiPoint3& a_c)
{
	if (auto* alt = Shops::Placed(a_z, 0)) return alt->GetPosition() + RE::NiPoint3{ 0, 0, 170.0f };
	return a_c + RE::NiPoint3{ 0, 0, 170.0f };
}
void SetRing(const RE::NiPoint3& a_c, float a_r, float a_frac, std::string a_head, std::string a_sub, int a_model, bool a_inside = false)
{
	g_ring.on = true, g_ring.center = a_c, g_ring.radius = a_r, g_ring.frac = std::clamp(a_frac, 0.0f, 1.0f);
	g_ring.seconds = 0, g_ring.inside = a_inside ? 1 : 0, g_ring.hold = false, g_ring.runes = true, g_ring.model = a_model;
	g_ring.head = std::move(a_head), g_ring.sub = std::move(a_sub);
}
float Flat(const RE::NiPoint3& a, const RE::NiPoint3& b) { return std::hypot(a.x - b.x, a.y - b.y); }
// open, walkable ground round a point, a_apart from those taken (a few tries a frame)
std::optional<RE::NiPoint3> TrialSpot(RE::PlayerCharacter* a_p, const RE::NiPoint3& a_c, float a_min, float a_max, const std::vector<TrialPiece>& a_taken, float a_apart, float a_clear = 0.0f)
{
	auto* cell = a_p->GetParentCell();
	// (Dec 17, 18:23: on open, level walkways with room round them - a_clear > 0 - many tries; if none passes, the old open-ground pick)
	// (Dec 20, the test at Riverwood: Purge the Rot placed 1-2 of its 5 seals and Capture the Stones none of its 3 in 30 s, and the 40
	// tries a frame cost 6% of the frame - an open spot that failed the strict walkway test was thrown away, since "the nearest open
	// ground" gives nothing back for a spot already open) 12 tries a frame; failing the walkway test, the open spot itself is kept, and
	// failing that any walkable spot that keeps its distance from the others - a piece is always placed
	const int tries = a_clear > 0.0f ? 12 : 6;
	std::optional<RE::NiPoint3> fallback, anyOk;
	for (int k = 0; k < tries; ++k) {
		const float a = Rand01() * 6.2832f, r = a_min + (a_max - a_min) * Rand01();
		const RE::NiPoint3 q = a_c + RE::NiPoint3{ std::cos(a) * r, std::sin(a) * r, 0.0f };
		auto w = Walkable(a_p, q, 350.0f);
		if (!w || std::abs(w->z - a_c.z) > 900.0f) continue;
		bool ok = true;
		for (const auto& t : a_taken) ok &= Flat(t.at, *w) >= a_apart;
		if (!ok) continue;
		if (a_clear > 0.0f) {
			if (ClearSpot(cell, *w, a_clear, 420.0f)) return w;
			if (!anyOk) anyOk = *w;
			if (!fallback && cell) {
				if (const auto open = OpenGroundNear(cell, *w)) fallback = *open;
				else if (const auto room = RoomAt(cell, *w); room && Roomy(*room)) fallback = room->floor;   // (open already: it is the spot)
			}
			continue;
		}
		if (cell) if (const auto open = OpenGroundNear(cell, *w)) *w = *open;
		return w;
	}
	if (fallback) { if (static int said = 0; said++ < 6) logger::info("curse: no clear walkway found - a piece on the best open ground near one"); return fallback; }
	if (anyOk) { if (static int said = 0; said++ < 6) logger::info("curse: no open ground either - a piece on walkable ground"); return anyOk; }
	return std::nullopt;
}
void Alive(std::vector<RE::ActorHandle>& a_v) { std::erase_if(a_v, [](const RE::ActorHandle& h) { auto a = h.get(); return !a || a->IsDead() || a->IsDisabled(); }); }
void RiseNear(RE::PlayerCharacter* a_p, const RE::NiPoint3& a_at, float a_min, float a_max, bool a_elite, std::vector<RE::ActorHandle>& a_into, bool a_quiet = false, int a_n = 1)
{
	const float a = Rand01() * 6.2832f, r = a_min + (a_max - a_min) * Rand01();
	const auto w = Walkable(a_p, a_at + RE::NiPoint3{ std::cos(a) * r, std::sin(a) * r, 0.0f }, 500.0f);
	if (!w) return;
	for (int i = 0; i < a_n; ++i) {   // (Dec 23: more than one come together, by one portal)
		if (auto h = Director::RaiseTrial(*w + RE::NiPoint3{ i * 24.0f, (i % 2) * 40.0f, 40.0f }, a_elite, 0, a_quiet); h) a_into.push_back(h);
	}
}
RE::TESEffectShader* Violet() { return RE::TESDataHandler::GetSingleton()->LookupForm<RE::TESEffectShader>(gen::kSoulPurple, gen::kPlugin); }
RE::ObjectRefHandle MarkerAt(RE::PlayerCharacter* a_p, const RE::NiPoint3& a_at)
{
	auto* xm = RE::TESForm::LookupByID<RE::TESBoundObject>(0x3B);
	auto  ref = xm ? a_p->PlaceObjectAtMe(xm, false) : nullptr;
	if (!ref) return {};
	ref->SetPosition(a_at);
	return ref->CreateRefHandle();
}
// one of the dead told to go somewhere on its own feet (the game's pathing, round walls)
void PathTo(RE::Actor* a_a, RE::TESObjectREFR* a_goal)
{
	auto* vm = RE::BSScript::Internal::VirtualMachine::GetSingleton();
	if (!vm || !a_a || !a_goal) return;
	const auto hd = vm->GetObjectHandlePolicy()->GetHandleForObject(a_a->GetFormType(), a_a);
	RE::BSTSmartPointer<RE::BSScript::IStackCallbackFunctor> none;
	vm->DispatchMethodCall(hd, "Actor", "PathToReference", RE::MakeFunctionArguments(static_cast<RE::TESObjectREFR*>(a_goal), 1.0f), none);
}
void TrialPose(RE::ObjectRefHandle& a_h, const RE::NiPoint3& a_at, float a_yaw, float a_scale)
{
	Gun::PoseModel(a_h, a_at, RE::NiPoint3{ std::cos(a_yaw), std::sin(a_yaw), 0.0f }, a_scale);
}

// ---- what struck: a swing landing, a bow or crossbow let go, a spell cast, a throw - each counted once, as it begins (Noah, Dec 14:
// "all magic and physical weapons including throwables")
struct StrikeEdge { bool any = false, ranged = false; } g_edge;
void ReadEdge(RE::PlayerCharacter* a_p)
{
	using A = RE::ATTACK_STATE_ENUM;
	static bool pm = false, pb = false, pc = false, pt = false;
	const auto st = a_p->AsActorState()->GetAttackState();
	const bool melee = st == A::kSwing || st == A::kHit || st == A::kBash;
	const bool bow = st == A::kBowReleasing || st == A::kBowReleased || st == A::kFire || st == A::kFiring || st == A::kFired;
	bool cast = false;
	for (auto src : { RE::MagicSystem::CastingSource::kLeftHand, RE::MagicSystem::CastingSource::kRightHand }) {
		if (auto* mc = a_p->GetMagicCaster(src); mc && mc->state.get() == RE::MagicCaster::State::kCasting) cast = true;
	}
	const bool thr = Gun::Throwing();
	const bool ranged = (bow && !pb) || (cast && !pc) || (thr && !pt);
	g_edge.ranged = ranged;
	g_edge.any = ranged || (melee && !pm);
	pm = melee, pb = bow, pc = cast, pt = thr;
}
// struck this frame: a blow within a_close, or a shot, cast or throw aimed within a_tol of it from up to a_range
bool Struck(RE::PlayerCharacter* a_p, const RE::NiPoint3& a_at, float a_close, float a_tol, float a_range)
{
	if (!g_edge.any) return false;
	const auto pp = a_p->GetPosition();
	if (a_close > 0.0f && Flat(pp, a_at) < a_close && std::abs(pp.z - a_at.z) < 400.0f) return true;
	if (!g_edge.ranged) return false;
	const float yaw = a_p->data.angle.z, pitch = a_p->data.angle.x;
	const RE::NiPoint3 look{ std::sin(yaw) * std::cos(pitch), std::cos(yaw) * std::cos(pitch), -std::sin(pitch) };
	RE::NiPoint3 to = a_at - (pp + RE::NiPoint3{ 0, 0, 120.0f });
	const float len = to.Length();
	if (len < 1.0f || len > a_range) return false;
	to = to * (1.0f / len);
	const float along = look.Dot(to);
	return along > 0.0f && len * std::sqrt(std::max(0.0f, 1.0f - along * along)) < a_tol;
}

// ---- each trial
void TickHoldRing(RE::PlayerCharacter* a_p, const St& a_s, int a_kind, const RE::NiPoint3& a_c)
{
	const int n = N(a_kind);
	const bool in = Flat(a_p->GetPosition(), a_c) < gen::kCurseLight;
	SetRing(a_c, gen::kCurseLight, static_cast<float>(a_s.prog) / std::max(1, n), in ? "SLAY THE RISEN INSIDE THE RING" : "BACK INSIDE THE RING", fmt::format("{} / {}", a_s.prog, n), -1, in);
}

void TickRot(RE::PlayerCharacter* a_p, int a_z, St a_s, int a_kind, const RE::NiPoint3& a_c, float a_dt)
{
	auto& R = g_run;
	const int n = N(a_kind), blows = std::max(2, Secs(a_kind));
	if (static_cast<int>(R.pieces.size()) < n) {
		if (const auto at = TrialSpot(a_p, a_c, 900.0f, 2800.0f, R.pieces, 900.0f, 250.0f)) {
			TrialPiece pc;
			pc.at = *at, pc.gone = (a_s.prog >> R.pieces.size()) & 1, pc.spawnT = 2.0f + Rand01() * 4.0f;
			R.pieces.push_back(pc);
			logger::info("curse: Purge the Rot - a rot-seal at ({:.0f},{:.0f},{:.0f})", at->x, at->y, at->z);
		}
		return;
	}
	const auto pp = a_p->GetPosition();
	for (int i = 0; i < n; ++i) {
		auto& pc = R.pieces[i];
		if (pc.gone) continue;
		const float d = Flat(pp, pc.at);
		// (Dec 17, batch A: his rot-seal picture - tools/trialpieces.py) its face turned toward the altar
		if (!pc.ref.get() && d < 9000.0f) pc.ref = Gun::PlaceModel("CurseOfAlduin\\trial\\rotseal.nif", pc.at);
		pc.ang += 22.0f * RE::NI_PI / 180.0f * a_dt;
		// (Dec 17, his pick "Band of mist") its ring 5 m out: a low band of green mist and motes, turning slowly
		if (!pc.ref2.get() && d < 9000.0f) pc.ref2 = Gun::PlaceModel("CurseOfAlduin\\fx\\rotseal_ring.nif", pc.at);
		if (d < 4500.0f) TLoop(0, i, gen::Sound::seal_hum_loop, pc.ref), TLoop(1, i, gen::Sound::mist_whisper_loop, pc.ref2);
		else TLoopStop(0, i), TLoopStop(1, i);
		{
			const float ra = pc.ang * 0.26f;
			Gun::PoseModel(pc.ref2, pc.at, RE::NiPoint3{ std::cos(ra), std::sin(ra), 0.0f }, 1.0f);
		}
		{
			RE::NiPoint3 away{ pc.at.x - a_c.x, pc.at.y - a_c.y, 0.0f };
			const float l = std::max(1.0f, std::hypot(away.x, away.y));
			// (Dec 17, 18:22, his ask: "make the seal bob up and down slowly while it's floating") held off the ground and drifting up and
			// down 10 units over about 5 s (its old SEAL-node bob found nothing in the new model)
			const float bob = 40.0f + 10.0f * std::sin(pc.ang * 3.28f);
			Gun::PoseModel(pc.ref, pc.at + RE::NiPoint3{ 0.0f, 0.0f, bob }, RE::NiPoint3{ away.x / l, away.y / l, 0.0f }, 1.0f);
		}
		if (auto sr = pc.ref.get(); sr && sr->Get3D()) {
			auto* o = sr->Get3D();
			if (auto* disc = o->GetObjectByName("SEAL")) {
				disc->local.rotate.SetEulerAnglesXYZ(0.0f, 0.0f, pc.ang);
				disc->local.translate.z = 140.0f + std::sin(pc.ang * 1.7f) * 6.0f;
			}
			for (int k = 1; k <= 2; ++k) if (auto* cr = o->GetObjectByName(k == 1 ? "K1" : "K2")) cr->SetAppCulled(pc.hits * 3 < blows * k);
			RE::NiUpdateData ud;
			o->Update(ud);
		}
		// the dead crawl out of it while you are near
		if (d < 4500.0f && (pc.spawnT -= a_dt) <= 0.0f) {
			pc.spawnT = 6.0f;
			Alive(pc.foes);
			if (pc.foes.size() < 3) {
				// (Dec 17, his picks: "in addition" to the waves, "only from the seal", inside a ring 5 m round it)
				RiseNear(a_p, pc.at, 150.0f, 320.0f, false, pc.foes, true);
				Gun::FxBlastSized("dark", pc.at + RE::NiPoint3{ 0, 0, 120.0f }, 0.7f);
				Audio::Mine(gen::Sound::seal_emerge, pc.at, 0.8f);
			}
		}
		pc.cool = std::max(0.0f, pc.cool - a_dt);
		if (pc.cool <= 0.0f && Struck(a_p, pc.at + RE::NiPoint3{ 0, 0, 150.0f }, 280.0f, 170.0f, 3500.0f)) {
			pc.cool = 0.35f;
			if (++pc.hits < blows) {
				Audio::Mine(gen::Sound::sx_sealbreaker_hit, pc.at + RE::NiPoint3{ 0, 0, 140.0f }, 0.8f);
				Gun::FxBlastSized("light", pc.at + RE::NiPoint3{ 0, 0, 140.0f }, 0.5f);
			} else {
				pc.gone = true;
				a_s.prog |= 1 << i;
				Put(a_z, a_s);
				Gun::FxBlastSized("lightmassive", pc.at + RE::NiPoint3{ 0, 0, 150.0f }, 0.8f);
				Forms::Play(gen::Sound::shout_shatter);
				Gun::RemoveModel(pc.ref), Gun::RemoveModel(pc.ref2);
				TLoopStop(0, i, 150), TLoopStop(1, i, 800);
				const int left = n - std::popcount(static_cast<unsigned>(a_s.prog & ((1 << n) - 1)));
				logger::info("curse: Purge the Rot - a rot-seal broken ({} left)", left);
				if (left <= 0) { CompleteTrial(a_z); return; }
				Hud::Banner(fmt::format("A rot-seal breaks - {} left", left), 2.5f);
			}
		}
	}
}

void TickDefend(RE::PlayerCharacter* a_p, int a_z, int a_kind, const RE::NiPoint3& a_c, float a_dt)
{
	auto& R = g_run;
	const float T = static_cast<float>(std::max(20, Secs(a_kind)));
	const auto pp = a_p->GetPosition();
	if (!R.begun) {
		SetRing(a_c, 320.0f, 1.0f, "DEFEND THE ALTAR", "come to the altar", 650);
		if (Flat(pp, a_c) < 2600.0f) {
			R.begun = true, R.hp = 100.0f, R.t = 0, R.spawnT = 1.0f;
			R.mark = MarkerAt(a_p, a_c);
			Forms::Play(gen::Sound::echo_sing);
			Hud::QuestBanner("THE ALTAR GATHERS ITS LIGHT - KEEP THE DEAD OFF IT", 4.0f);
			logger::info("curse: Defend the Altar - begun ({:.0f} s)", T);
		}
		return;
	}
	R.t += a_dt;
	Alive(R.foes);
	if ((R.spawnT -= a_dt) <= 0.0f) {
		R.spawnT = 5.4f;   // (three at a time by one portal: as many a minute as one each 1.8 s)
		if (R.foes.size() < 10) RiseNear(a_p, a_c, 1500.0f, 2300.0f, false, R.foes, false, std::min(3, 10 - static_cast<int>(R.foes.size())));
	}
	// the dead sent for the stone - not for you, unless you stand in their way
	if ((R.pathT -= a_dt) <= 0.0f) {
		R.pathT = 2.5f;
		auto goal = R.mark.get();
		for (auto& h : R.foes) {
			auto a = h.get();
			if (!a || !goal) continue;
			const auto ap = a->GetPosition();
			if (Flat(ap, a_c) > 260.0f && ap.GetDistance(pp) > 320.0f) {
				if (a->IsInCombat()) EndCombat(a);
				PathTo(a.get(), goal.get());
			}
		}
	}
	int atStone = 0;   // (not 'near': a Windows macro)
	for (auto& h : R.foes) if (auto a = h.get(); a && Flat(a->GetPosition(), a_c) < 300.0f) ++atStone;
	R.hp -= static_cast<float>(atStone) * 2.0f * a_dt;
	if (atStone > 0 && (R.hitT -= a_dt) <= 0.0f) {
		R.hitT = 1.0f;
		Gun::FxBlastSized("dark", a_c + RE::NiPoint3{ 0, 0, 170.0f }, 0.5f);
		Audio::Mine(gen::Sound::sx_sealbreaker_hit, a_c + RE::NiPoint3{ 0, 0, 140.0f }, 0.5f);
	}
	if ((R.callT -= a_dt) <= 0.0f) R.callT = 3.0f, Director::Noise(4.0f);
	if (R.hp <= 0.0f) { FailTrial(a_z, "the altar broke"); return; }
	if (R.t >= T) {
		Gun::FxBlastSized("lightmassive", a_c + RE::NiPoint3{ 0, 0, 200.0f }, 1.2f);
		CompleteTrial(a_z);
		return;
	}
	SetRing(a_c, 320.0f, R.hp / 100.0f, "DEFEND THE ALTAR", fmt::format("{}s", static_cast<int>(std::ceil(T - R.t))), 650);
}

void TickStones(RE::PlayerCharacter* a_p, int a_z, St a_s, int a_kind, const RE::NiPoint3& a_c, float a_dt)
{
	auto& R = g_run;
	const float T = static_cast<float>(std::max(8, Secs(a_kind)));
	if (R.pieces.size() < 3) {
		if (const auto at = TrialSpot(a_p, a_c, 700.0f, 1900.0f, R.pieces, 700.0f, 220.0f)) {
			TrialPiece pc;
			pc.at = *at, pc.gone = (a_s.prog >> R.pieces.size()) & 1, pc.ang = Rand01() * 6.2832f;
			R.pieces.push_back(pc);
		}
		return;
	}
	int act = -1;
	for (int i = 0; i < 3; ++i) if (!R.pieces[i].gone) { act = i; break; }
	if (act < 0) { CompleteTrial(a_z); return; }
	for (int i = 0; i < 3; ++i) {
		auto& pc = R.pieces[i];
		if (!pc.ref.get()) pc.ref = Gun::PlaceModel("CurseOfAlduin\\trial\\runestone.nif", pc.at);
		TrialPose(pc.ref, pc.at, pc.ang, 1.0f);   // (Dec 17: his runestone picture, a man's height and more)
	}
	auto& pc = R.pieces[act];
	const bool in = Flat(a_p->GetPosition(), pc.at) < 260.0f;
	TLoop(2, act, gen::Sound::bluefire_loop, pc.ref);
	// (Dec 19) stepping in: the stone's charge rises; stepping out with some charge held: it drains
	if (in && !pc.cool) Audio::Mine(gen::Sound::stone_charge, pc.at, 0.8f);
	if (!in && pc.cool && R.aux > 0.5f) Audio::Mine(gen::Sound::stone_drain, pc.at, 0.8f);
	pc.cool = in ? 1.0f : 0.0f;
	R.aux = in ? R.aux + a_dt : std::max(0.0f, R.aux - 0.66f * a_dt);
	if ((pc.spawnT -= a_dt) <= 0.0f) {
		pc.spawnT = 7.5f;   // (three at a time)
		Alive(R.foes);
		if (R.foes.size() < 8) RiseNear(a_p, pc.at, 800.0f, 1300.0f, false, R.foes, false, std::min(3, 8 - static_cast<int>(R.foes.size())));
		Gun::FxBlastSized("light", pc.at + RE::NiPoint3{ 0, 0, 200.0f }, 0.5f);
	}
	if (in && (R.callT -= a_dt) <= 0.0f) R.callT = 3.0f, Director::Noise(3.0f);
	if (R.aux >= T) {
		pc.gone = true, R.aux = 0;
		a_s.prog |= 1 << act;
		Put(a_z, a_s);
		TLoopStop(2, act, 800);
		Audio::Mine(gen::Sound::runestone_captured, pc.at, 1.0f);
		Gun::FxBlastSized("lightmassive", pc.at + RE::NiPoint3{ 0, 0, 150.0f }, 0.8f);
		SendSoul(pc.at + RE::NiPoint3{ 0, 0, 120.0f }, AltarStone(a_z, a_c));
		const int left = 3 - std::popcount(static_cast<unsigned>(a_s.prog & 7));
		logger::info("curse: Capture the Stones - a stone woken ({} left)", left);
		if (left <= 0) { CompleteTrial(a_z); return; }
		Hud::Banner(fmt::format("The stone wakes - {} left", left), 2.5f);
		return;
	}
	SetRing(pc.at, 260.0f, R.aux / T, in ? "HOLD THE STONE" : "STAND AT THE LIT STONE", fmt::format("{}s", static_cast<int>(std::ceil(T - R.aux))), 650, in);
}

void TickTotems(RE::PlayerCharacter* a_p, int a_z, St a_s, int a_kind, const RE::NiPoint3& a_c, float a_dt)
{
	auto& R = g_run;
	const int n = std::min(16, N(a_kind));
	auto* cell = a_p->GetParentCell();
	// on roofs, walls' tops and ledges round the altar: the first thing a ray down meets, well over the land under it (after many
	// tries, on the ground and hung a little over it)
	for (int k = 0; k < 8 && static_cast<int>(R.pieces.size()) < n && cell; ++k) {
		++R.tries;
		const float a = Rand01() * 6.2832f, r = 500.0f + 2500.0f * Rand01();
		const RE::NiPoint3 q = a_c + RE::NiPoint3{ std::cos(a) * r, std::sin(a) * r, 0.0f };
		const auto hit = RayHit(cell, q + RE::NiPoint3{ 0, 0, 3000.0f }, q - RE::NiPoint3{ 0, 0, 800.0f });
		float land = a_c.z;
		if (!hit || !RE::TES::GetSingleton()->GetLandHeight(q, land)) continue;
		RE::NiPoint3 at = q;
		at.z = q.z + 3000.0f - *hit;
		const float up = at.z - land;
		const bool roof = up > 180.0f && up < 1500.0f;
		if (!roof && R.tries < 250) continue;
		if (!roof) at.z += 110.0f;
		bool ok = std::abs(at.z - a_c.z) < 1800.0f;
		for (const auto& t : R.pieces) ok &= Flat(t.at, at) >= 600.0f;
		if (!ok) continue;
		TrialPiece pc;
		pc.at = at, pc.gone = (a_s.prog >> R.pieces.size()) & 1, pc.ang = Rand01() * 6.2832f;
		R.pieces.push_back(pc);
		logger::info("curse: Shoot the Totems - a totem on {} at ({:.0f},{:.0f},{:.0f})", roof ? "high" : "the ground", at.x, at.y, at.z);
	}
	if (static_cast<int>(R.pieces.size()) < n) return;
	for (int i = 0; i < n; ++i) {
		auto& pc = R.pieces[i];
		if (pc.gone) continue;
		if (!pc.ref.get()) {
			pc.ref = Gun::PlaceModel("CurseOfAlduin\\trial\\totem.nif", pc.at);   // (Dec 17: his totem picture - its eye and runes lit)
		}
		TrialPose(pc.ref, pc.at, pc.ang, 1.3f);
		if (Flat(a_p->GetPosition(), pc.at) < 2200.0f) TLoop(3, i, gen::Sound::eyefire_loop, pc.ref);   // (only the near ones: up to 16 stand)
		else TLoopStop(3, i);
		{   // (Dec 17, round 3, his pick "Skyrim's dragon skull": the game's own skull on our stand, pitched and turned as
			// tools/trialpieces.py SKULL sets it - build/trialpieces/totem_skull.txt; its runes and eye-fire are in totem.nif)
			constexpr float kS = 1.3f;
			const RE::NiPoint3 off{ -4.33f, 2.50f, 42.98f }, dir{ 0.7344f, -0.4240f, 0.5299f };   // (round 3c: his approved skull, jaw on the drum)
			const float c = std::cos(pc.ang - 1.5708f), sn = std::sin(pc.ang - 1.5708f);
			auto turn = [&](const RE::NiPoint3& v) { return RE::NiPoint3{ v.x * c - v.y * sn, v.x * sn + v.y * c, v.z }; };
			const RE::NiPoint3 at = pc.at + turn(off) * kS;
			if (!pc.ref2.get()) pc.ref2 = Gun::PlaceModel("Clutter\\DeadAnimals\\DragonBonesSkull01.nif", at);
			Gun::PoseModel(pc.ref2, at, turn(dir), 0.46f * kS);
		}
		if (Struck(a_p, pc.at + RE::NiPoint3{ 0, 0, 55.0f }, 220.0f, 110.0f, 6000.0f)) {
			pc.gone = true;
			a_s.prog |= 1 << i;
			Put(a_z, a_s);
			Gun::FxBlastSized("light", pc.at + RE::NiPoint3{ 0, 0, 40.0f }, 0.7f);
			Audio::Mine(gen::Sound::totem_shatter, pc.at, 1.0f);
			TLoopStop(3, i, 100);
			Gun::RemoveModel(pc.ref);
			Gun::RemoveModel(pc.ref2);
			SendSoul(pc.at, AltarStone(a_z, a_c));
			const int left = n - std::popcount(static_cast<unsigned>(a_s.prog & ((1 << n) - 1)));
			logger::info("curse: Shoot the Totems - a totem struck ({} left)", left);
			if (left <= 0) { CompleteTrial(a_z); return; }
			Hud::Banner(fmt::format("A totem shatters - {} left", left), 2.5f);
		}
	}
}

void TickBloodMoon(RE::PlayerCharacter* a_p, int a_z, int a_kind, const RE::NiPoint3& a_c, float a_dt)
{
	auto& R = g_run;
	const float T = static_cast<float>(std::max(20, Secs(a_kind)));
	auto* av = a_p->AsActorValueOwner();
	if (!R.begun) {
		if (Flat(a_p->GetPosition(), a_c) < 3500.0f) {
			R.begun = true, R.t = 0, R.lastHealth = av->GetActorValue(RE::ActorValue::kHealth);
			Director::TrialBloodSky(true);
			Forms::Play(gen::Sound::bloodmoon_rise);
			Audio::LoopStart(TKey(4, 0), gen::Sound::bloodmoon_loop), g_trialLoops.insert(TKey(4, 0));
			Hud::QuestBanner("THE BLOOD MOON RISES - SURVIVE", 4.0f);
			logger::info("curse: Blood Moon - begun ({:.0f} s)", T);
		}
		return;
	}
	R.t += a_dt;
	// no wound closes on its own: a little health back is taken back (a potion's or a spell's healing is more than a breath's worth)
	const float h = av->GetActorValue(RE::ActorValue::kHealth), mx = std::max(1.0f, av->GetPermanentActorValue(RE::ActorValue::kHealth));
	if (R.lastHealth >= 0.0f && h > R.lastHealth && h - R.lastHealth < mx * 0.02f) av->DamageActorValue(RE::ActorValue::kHealth, h - R.lastHealth);
	R.lastHealth = av->GetActorValue(RE::ActorValue::kHealth);
	if ((R.callT -= a_dt) <= 0.0f) R.callT = 3.0f, Director::Noise(5.0f);
	if (R.t >= T) {
		Director::TrialBloodSky(false);
		TLoopStop(4, 0, 2500);
		CompleteTrial(a_z);
	}
}

void TickRavens(RE::PlayerCharacter* a_p, int a_z, St a_s, int a_kind, const RE::NiPoint3& a_c, float a_dt)
{
	auto& R = g_run;
	const int n = N(a_kind), left = std::max(0, n - a_s.prog);
	auto* cam = RE::Main::WorldRootCamera();
	if (!R.placed) {
		R.placed = true;
		for (int i = 0; i < left; ++i) {
			TrialPiece pc;
			pc.r = 900.0f + 1300.0f * Rand01(), pc.h = 700.0f + 450.0f * Rand01();
			pc.w = (Rand01() < 0.5f ? -1.0f : 1.0f) * (0.16f + 0.12f * Rand01());
			pc.ang = Rand01() * 6.2832f, pc.ph = Rand01() * 6.2832f;
			R.pieces.push_back(pc);
		}
	}
	R.t += a_dt;
	for (auto& pc : R.pieces) {
		if (pc.gone) continue;
		pc.ang += pc.w * a_dt;
		const float bob = std::sin(R.t * 0.7f + pc.ph) * 60.0f;
		pc.at = a_c + RE::NiPoint3{ std::cos(pc.ang) * pc.r, std::sin(pc.ang) * pc.r, pc.h + bob };
		const RE::NiPoint3 dir{ -std::sin(pc.ang) * pc.w, std::cos(pc.ang) * pc.w, 0.0f };
		if (!pc.ref.get()) pc.ref = Gun::PlaceModel("CurseOfAlduin\\trial\\raven.nif", pc.at);
		Gun::PoseModel(pc.ref, pc.at, dir, 1.3f);
		{   // (Dec 19) its wings while near; a caw now and then
			const int i = static_cast<int>(&pc - R.pieces.data());
			if (pc.at.GetDistance(a_p->GetPosition()) < 3500.0f) TLoop(5, i, gen::Sound::raven_wings_loop, pc.ref);
			else TLoopStop(5, i);
			if ((pc.spawnT -= a_dt) <= 0.0f) {
				pc.spawnT = 7.0f + 9.0f * Rand01();
				Audio::Mine(gen::Sound::raven_caw, pc.at, 0.7f);
			}
		}
		if (auto r = pc.ref.get(); r && r->Get3D()) {   // the wings beat (and glide a moment now and then)
			auto* o = r->Get3D();
			const float amp = 0.5f + 0.25f * std::max(0.0f, std::sin(R.t * 0.4f + pc.ph));   // (round 3: "Wings too stiff / flat" - a deeper stroke)
			const float beat = std::sin(R.t * 5.5f + pc.ph) * amp;
			if (auto* wr = o->GetObjectByName("WR")) wr->local.rotate.SetEulerAnglesXYZ(0.0f, beat, 0.0f);
			if (auto* wl = o->GetObjectByName("WL")) wl->local.rotate.SetEulerAnglesXYZ(0.0f, -beat, 0.0f);
			// (Dec 17, round 2: the jointed wing - the hand folds a beat behind the shoulder, so each stroke bends through the wing)
			const float fold = std::sin(R.t * 5.5f + pc.ph - 0.9f) * 0.8f * amp / 0.75f;
			if (auto* wr2 = o->GetObjectByName("WR2")) wr2->local.rotate.SetEulerAnglesXYZ(0.0f, fold, 0.0f);
			if (auto* wl2 = o->GetObjectByName("WL2")) wl2->local.rotate.SetEulerAnglesXYZ(0.0f, -fold, 0.0f);
			RE::NiUpdateData ud;
			o->Update(ud);
		}
		if (Struck(a_p, pc.at, 0.0f, 140.0f, 7000.0f)) {
			pc.gone = true;
			TLoopStop(5, static_cast<int>(&pc - R.pieces.data()), 100);
			Audio::Mine(gen::Sound::raven_shot, pc.at, 1.0f);
			Gun::RemoveModel(pc.ref);
			Gun::QueueFx("CurseOfAlduin\\trial\\soul_take.nif", pc.at, 1.0f, 0.0f, 0.8f, false);
			SendSoul(pc.at, AltarStone(a_z, a_c));
			a_s.prog = std::min(n, a_s.prog + 1);
			Put(a_z, a_s);
			logger::info("curse: Spirit Ravens - one down ({} left)", n - a_s.prog);
			if (a_s.prog >= n) { CompleteTrial(a_z); return; }
			Hud::Banner(fmt::format("A spirit raven falls - {} left", n - a_s.prog), 2.5f);
		}
	}
	(void)cam;
}

void TickWraiths(RE::PlayerCharacter* a_p, int a_z, St a_s, int a_kind, const RE::NiPoint3& a_c, float a_dt)
{
	auto& R = g_run;
	const int n = N(a_kind);
	// (Noah, Dec 24: "I got stuck on my trials after not completing them in one night") the fallen are counted here, from the wraiths
	// themselves: the kill was told a moment later, when the list below had already dropped the dead one - six fell and two counted
	for (auto& pc : R.pieces) {
		if (pc.gone || pc.foes.empty()) continue;
		auto a = pc.foes[0].get();
		if (!a || !a->IsDead()) continue;
		const auto at = a->GetPosition();
		pc.gone = true;
		Gun::RemoveModel(pc.ref);
		TLoopStop(6, static_cast<int>(&pc - R.pieces.data()), 800);
		Gun::FxBlastSized("lightmassive", at + RE::NiPoint3{ 0, 0, 120.0f }, 0.7f);
		SendSoul(at, AltarStone(a_z, a_c));
		a_s.prog = std::min(n, a_s.prog + 1);
		Put(a_z, a_s);
		logger::info("curse: The Wraiths - one falls ({} of {})", a_s.prog, n);
		if (a_s.prog >= n) { CompleteTrial(a_z); return; }
		Hud::Banner(fmt::format("A wraith falls - {} left", n - a_s.prog), 2.5f);
	}
	const int left = std::max(0, n - a_s.prog);
	Alive(R.foes);
	if ((R.spawnT -= a_dt) <= 0.0f) {
		R.spawnT = static_cast<int>(R.foes.size()) < std::min(2, left) ? 1.0f : 5.0f;   // (no ground found, or no room yet: tried again at once)
		if (static_cast<int>(R.foes.size()) < std::min(2, left)) {
			if (const auto at = TrialSpot(a_p, a_c, 1800.0f, 2600.0f, {}, 0.0f)) {
				// (Dec 17, 16:51, his pick "Wispmother": Skyrim's own floating spectre - EncWispMother - made violet, our mist and motes
				// riding on it - trial/wraith.nif)
				if (auto h = Director::RaiseTrial(*at + RE::NiPoint3{ 0, 0, 40.0f }, true, 0x00023ABD); h) {
					R.foes.push_back(h);
					Tasks::Later(0.8f, [h] {
						if (auto a = h.get(); a && a->Get3D()) {
							if (auto* fx = Violet()) a->ApplyEffectShader(fx, -1.0f);
						}
					});
					TrialPiece mist;
					mist.foes.push_back(h);
					mist.ref = Gun::PlaceModel("CurseOfAlduin\\trial\\wraith.nif", *at);
					R.pieces.push_back(mist);
					R.spawnT = 5.0f;
				}
			}
		}
	}
	// (each wraith's mist follows it; gone with it)
	for (auto& pc : R.pieces) {
		if (pc.gone || pc.foes.empty()) continue;
		auto a = pc.foes[0].get();
		const int wi = static_cast<int>(&pc - R.pieces.data());
		if (!a || a->IsDead() || a->IsDisabled()) { pc.gone = true; Gun::RemoveModel(pc.ref); TLoopStop(6, wi, 800); continue; }
		TLoopActor(6, wi, gen::Sound::wraith_whisper_loop, a.get());
		pc.ang += a_dt;
		const float yaw = a->GetAngleZ();
		Gun::PoseModel(pc.ref, a->GetPosition(), RE::NiPoint3{ std::sin(yaw), std::cos(yaw), 0.0f }, 1.0f);
	}
	// outside the light nothing hurts them: whatever was taken comes back at once, with a dark flicker
	R.hitT = std::max(0.0f, R.hitT - a_dt);
	for (auto& h : R.foes) {
		auto a = h.get();
		if (!a) continue;
		if (Flat(a->GetPosition(), a_c) > gen::kCurseLight) {
			auto* av = a->AsActorValueOwner();
			const float mx = av->GetPermanentActorValue(RE::ActorValue::kHealth), hv = av->GetActorValue(RE::ActorValue::kHealth);
			if (hv < mx * 0.995f) {
				av->RestoreActorValue(RE::ActorValue::kHealth, mx - hv + 1.0f);
				if (R.hitT <= 0.0f) {
					R.hitT = 0.6f;
					Gun::FxBlastSized("dark", a->GetPosition() + RE::NiPoint3{ 0, 0, 110.0f }, 0.4f);
					Audio::Mine(gen::Sound::wraith_ward, a->GetPosition() + RE::NiPoint3{ 0, 0, 110.0f }, 0.9f);
					if ((R.warnT -= 0.6f) <= 0.0f) R.warnT = 8.0f, Hud::Banner("It heals in the dark - lure it into the altar's light", 3.0f);
				}
			}
		}
	}
	const bool in = Flat(a_p->GetPosition(), a_c) < gen::kCurseLight;
	SetRing(a_c, gen::kCurseLight, static_cast<float>(a_s.prog) / std::max(1, n), "LURE THE WRAITHS INTO THE LIGHT", fmt::format("{} / {}", a_s.prog, n), 0, in);
}

void TickMarked(RE::PlayerCharacter* a_p, int a_z, int a_kind, const RE::NiPoint3& a_c, float a_dt)
{
	auto& R = g_run;
	const float T = static_cast<float>(std::max(20, Secs(a_kind)));
	const auto pp = a_p->GetPosition();
	if (!R.begun) {
		if (Flat(pp, a_c) > 3000.0f) return;
		const auto at = TrialSpot(a_p, a_c, 600.0f, 1000.0f, {}, 0.0f);
		auto goal = TrialSpot(a_p, a_c, 5000.0f, 6500.0f, {}, 0.0f);
		if (!at) return;
		if (!goal) goal = *at + (*at - a_c) * 5.0f;
		auto h = Director::RaiseTrial(*at + RE::NiPoint3{ 0, 0, 40.0f }, true);
		if (!h) return;
		R.begun = true, R.t = 0, R.target = h, R.goal = *goal, R.pathT = 1.0f;
		R.mark = MarkerAt(a_p, *goal);
		if (auto a = h.get()) a->AsActorValueOwner()->SetActorValue(RE::ActorValue::kSpeedMult, 150.0f);
		Tasks::Later(0.8f, [h] { if (auto a = h.get(); a && a->Get3D()) if (auto* fx = Violet()) a->ApplyEffectShader(fx, -1.0f); });
		R.stone = Gun::PlaceModel("CurseOfAlduin\\trial\\markedstone.nif", *at);   // (Dec 17: his marked-stone picture)
		Forms::Play(gen::Sound::rite_fail);
		Hud::QuestBanner("ONE OF THE DEAD HAS TORN A STONE FROM THE ALTAR - KILL IT BEFORE IT ESCAPES", 4.0f);
		logger::info("curse: The Marked One - it runs for ({:.0f},{:.0f}), {:.0f} away", goal->x, goal->y, Flat(*at, *goal));
		return;
	}
	auto a = R.target.get();
	if (!a || a->IsDisabled()) { R.begun = false; Gun::RemoveModel(R.stone); Gone(R.mark); return; }   // (lost: it runs again)
	if (a->IsDead()) return;   // (its death: TrialDeath)
	R.t += a_dt;
	const auto ap = a->GetPosition();
	R.aux += a_dt * 2.4f;
	TrialPose(R.stone, ap + RE::NiPoint3{ 0, 0, 175.0f + std::sin(R.aux) * 8.0f }, R.aux, 1.6f);
	TLoopActor(7, 0, gen::Sound::relic_glint_loop, a.get());
	if ((R.pathT -= a_dt) <= 0.0f) {
		R.pathT = 2.5f;
		if (ap.GetDistance(pp) > 260.0f) {
			if (a->IsInCombat()) EndCombat(a);
			if (auto g = R.mark.get()) PathTo(a.get(), g.get());
		}
	}
	if (Flat(ap, R.goal) < 300.0f || R.t >= T) {
		a->Disable();
		FailTrial(a_z, "the Marked One escaped");
	}
}

void TickChallenge(int a_z, St a_s)
{
	if (a_s.prog < 1000) {   // (the rule drawn the first time)
		const int rule = std::clamp(static_cast<int>(Rand01() * 3.0f), 0, 2);
		a_s.prog = (rule + 1) * 1000;
		Put(a_z, a_s);
		static constexpr const char* kRule[3] = { "STEEL ONLY - slay them with your weapons, no magic", "MAGIC ONLY - slay them with your spells and summons, no steel", "UNTOUCHED - slay them without taking a wound" };
		Hud::QuestBanner(std::string("THE ALTAR'S RULE: ") + kRule[rule], 6.0f);
		logger::info("curse: The Altar's Challenge - rule {}", rule);
	}
}
const char* ChallengeRule(int a_prog)
{
	switch (a_prog / 1000 - 1) {
	case 0: return "Steel only";
	case 1: return "Magic only";
	case 2: return "Untouched";
	default: return "The altar's rule";
	}
}
void ChallengeKill(int a_z, int a_how)
{
	St s = Get(a_z);
	if (s.prog < 1000) return;
	const int rule = s.prog / 1000 - 1, count = s.prog % 1000, n = N(gen::kTrial_challenge);
	const bool ok = rule == 0 ? a_how == 3 : rule == 1 ? (a_how >= 0 && a_how <= 2) : true;
	if (ok) {
		s.prog = (rule + 1) * 1000 + count + 1;
		Put(a_z, s);
		if (count + 1 >= n) CompleteTrial(a_z);
	} else if (count > 0) {
		s.prog = (rule + 1) * 1000;
		Put(a_z, s);
		Forms::Play(gen::Sound::echo_wrong);
		Hud::Banner(std::string("You broke the rule (") + ChallengeRule(s.prog) + ") - the count starts over", 3.0f);
	}
}

void TickDrops(RE::PlayerCharacter* a_p, int a_z, St a_s, int a_kind, const RE::NiPoint3& a_c, float a_dt)
{
	auto& R = g_run;
	const int n = N(a_kind);
	const auto pp = a_p->GetPosition();
	auto* cam = RE::Main::WorldRootCamera();
	const RE::NiPoint3 eye = cam ? cam->world.translate : pp + RE::NiPoint3{ 0, -100.0f, 120.0f };
	R.t += a_dt;
	int carried = 0;
	for (auto& d : R.drops) carried += d.carried ? 1 : 0;
	for (auto it = R.drops.begin(); it != R.drops.end();) {
		auto& d = *it;
		if (d.carried) {   // round you, close
			d.ang += a_dt * 2.2f;
			d.at = pp + RE::NiPoint3{ std::cos(d.ang) * 70.0f, std::sin(d.ang) * 70.0f, 150.0f + std::sin(d.ang * 1.3f) * 10.0f };
			Gun::PoseModelFacing(d.ref, d.at, RE::NiPoint3{ -std::sin(d.ang), std::cos(d.ang), 0.0f }, eye, 0.7f);
			++it;
			continue;
		}
		d.age += a_dt;
		if (d.age >= d.life) {
			if (a_kind == gen::kTrial_shards) Audio::Mine(gen::Sound::shard_fade, d.at, 0.7f);
			Gun::RemoveModel(d.ref);
			Gun::QueueFx("CurseOfAlduin\\trial\\soul_take.nif", d.at, 0.6f, 0.0f, 0.8f, false);
			it = R.drops.erase(it);
			continue;
		}
		const RE::NiPoint3 at = d.at + RE::NiPoint3{ 0, 0, std::sin(d.age * 2.0f + d.ang) * 8.0f };
		if (a_kind == gen::kTrial_carry) {
			Gun::PoseModelFacing(d.ref, at, RE::NiPoint3{ 0, 0, 1.0f }, eye, 0.8f);
		} else {
			TrialPose(d.ref, at, d.age * 2.5f + d.ang, 1.3f);   // (a cut shard turning in the air)
			if (auto r = d.ref.get(); r && r->Get3D()) r->Get3D()->SetAppCulled(d.life - d.age < 3.0f && static_cast<int>(d.age * 8.0f) % 2);   // (it blinks before it fades)
		}
		const bool take = Flat(pp, d.at) < 130.0f && std::abs(pp.z + 80.0f - d.at.z) < 220.0f;
		if (take && a_kind == gen::kTrial_carry && carried < 5) {
			d.carried = true, ++carried;
			Audio::Mine(gen::Sound::wisp_rise, d.at, 0.6f);
		} else if (take && a_kind == gen::kTrial_shards) {
			Gun::RemoveModel(d.ref);
			Gun::QueueFx("CurseOfAlduin\\trial\\soul_take.nif", d.at, 0.7f, 0.0f, 0.8f, false);
			Audio::Mine(gen::Sound::relic_pickup, d.at, 0.8f);   // (Dec 19: his shards' own pickup)
			it = R.drops.erase(it);
			a_s.prog = std::min(n, a_s.prog + 1);
			Put(a_z, a_s);
			if (a_s.prog >= n) { CompleteTrial(a_z); return; }
			continue;
		}
		++it;
	}
	if (a_kind == gen::kTrial_carry) {
		// brought to the altar: each soul carried flies into the stone
		const bool home = Flat(pp, a_c) < 420.0f;
		if (home && carried > 0) {
			for (auto it = R.drops.begin(); it != R.drops.end();) {
				if (!it->carried) { ++it; continue; }
				SendSoul(it->at, AltarStone(a_z, a_c));
				Gun::RemoveModel(it->ref);
				it = R.drops.erase(it);
				a_s.prog = std::min(n, a_s.prog + 1);
			}
			Put(a_z, a_s);
			logger::info("curse: Carry the Souls - {} of {}", a_s.prog, n);
			if (a_s.prog >= n) { CompleteTrial(a_z); return; }
			carried = 0;
		}
		SetRing(a_c, 420.0f, static_cast<float>(a_s.prog) / std::max(1, n), carried > 0 ? "BRING THE SOULS TO THE ALTAR" : "CARRY THE SOULS OF THE SLAIN", fmt::format("{} / {}", a_s.prog, n), 650, home);
	}
}

// ---- each frame, in the city whose trial is under way
void TickTrial(RE::PlayerCharacter* a_p, int a_z, const St& a_s, int a_kind, const RE::NiPoint3& a_c, bool a_fighting, float a_dt)
{
	auto& R = g_run;
	g_wispT = std::max(0.0f, g_wispT - a_dt);
	Picks::TrialLoop(false);
	if (a_kind < 0 || !a_fighting) {   // (all at night: by day, or anywhere else, nothing of it stands)
		if (R.kind >= 0 || !R.pieces.empty() || !R.drops.empty()) ClearTrialRun();
		Audio::LoopStop(Audio::kLoopRite, 800);
		return;
	}
	if (R.town != a_z || R.kind != a_kind) {
		ClearTrialRun();
		R.town = a_z, R.kind = a_kind;
	}
	if (a_kind == gen::kTrial_hold) Audio::LoopStart(Audio::kLoopRite, gen::Sound::rite_hum, Shops::Placed(a_z, 0));
	else Audio::LoopStop(Audio::kLoopRite, 800);
	ReadEdge(a_p);
	switch (a_kind) {
	case gen::kTrial_hold: TickHoldRing(a_p, a_s, a_kind, a_c); break;
	case gen::kTrial_rot: TickRot(a_p, a_z, a_s, a_kind, a_c, a_dt); break;
	case gen::kTrial_defend: TickDefend(a_p, a_z, a_kind, a_c, a_dt); break;
	case gen::kTrial_stones: TickStones(a_p, a_z, a_s, a_kind, a_c, a_dt); break;
	case gen::kTrial_totems: TickTotems(a_p, a_z, a_s, a_kind, a_c, a_dt); break;
	case gen::kTrial_bloodmoon: TickBloodMoon(a_p, a_z, a_kind, a_c, a_dt); break;
	case gen::kTrial_ravens: TickRavens(a_p, a_z, a_s, a_kind, a_c, a_dt); break;
	case gen::kTrial_wraiths: TickWraiths(a_p, a_z, a_s, a_kind, a_c, a_dt); break;
	case gen::kTrial_marked: TickMarked(a_p, a_z, a_kind, a_c, a_dt); break;
	case gen::kTrial_challenge: TickChallenge(a_z, a_s); break;
	case gen::kTrial_carry:
	case gen::kTrial_shards: TickDrops(a_p, a_z, a_s, a_kind, a_c, a_dt); break;
	default: break;
	}
}

// one of the dead fell in the city at night, a trial under way
void TrialDeath(int a_z, int a_kind, RE::Actor* a_actor)
{
	auto& R = g_run;
	auto* p = RE::PlayerCharacter::GetSingleton();
	RE::NiPoint3 c{};
	float yaw = 0;
	RE::TESWorldSpace* ws = nullptr;
	if (!p || !Shops::StandFrame(a_z, c, yaw, ws) || ws != p->GetWorldspace()) return;
	St s = Get(a_z);
	const auto at = a_actor->GetPosition();
	const int n = N(a_kind);
	switch (a_kind) {
	case gen::kTrial_hold:
		if (Flat(at, c) > gen::kCurseLight) return;
		// the soul goes home: out of the body and across into the altar's centre stone; the ring fills
		SendSoul(at, AltarStone(a_z, c));
		if (g_wispT <= 0) {
			if (!Picks::Trial("rise", &at)) Audio::Mine(gen::Sound::wisp_rise, at, 0.6f);
			g_wispT = 0.7f;
		}
		g_ring.flash = 0;
		if (++s.prog >= n) CompleteTrial(a_z);
		else Put(a_z, s);
		break;
	case gen::kTrial_marked:
		if (R.target.get().get() == a_actor) {
			Gun::FxBlastSized("lightmassive", at + RE::NiPoint3{ 0, 0, 150.0f }, 0.8f);
			SendSoul(at + RE::NiPoint3{ 0, 0, 100.0f }, AltarStone(a_z, c));
			Gun::RemoveModel(R.stone);
			TLoopStop(7, 0, 100);
			Audio::Mine(gen::Sound::relic_recovered, at, 1.0f);
			CompleteTrial(a_z);
		}
		break;
	case gen::kTrial_carry:
	case gen::kTrial_shards:
		{
			const bool carry = a_kind == gen::kTrial_carry;
			int ground = 0;
			for (auto& d : R.drops) ground += d.carried ? 0 : 1;
			if (Flat(at, c) > 6000.0f || ground >= (carry ? 10 : 6) || Rand01() > (carry ? 0.55f : 0.35f)) return;
			TrialDrop d;
			d.at = at + RE::NiPoint3{ 0, 0, carry ? 90.0f : 60.0f }, d.life = carry ? 20.0f : 10.0f, d.ang = Rand01() * 6.2832f;
			d.ref = Gun::PlaceModel(carry ? "CurseOfAlduin\\trial\\soul.nif" : "CurseOfAlduin\\trial\\echoshard.nif", d.at);   // (Dec 17: his echo-shard picture)
			if (!carry) Audio::Mine(gen::Sound::echoshard_drop, d.at, 0.8f);
			R.drops.push_back(d);
		}
		break;
	default: break;
	}
}

// you took a wound
void TrialHurt()
{
	auto& R = g_run;
	if (R.kind == gen::kTrial_carry) {   // the souls you carry fall where you stand
		auto* p = RE::PlayerCharacter::GetSingleton();
		int dropped = 0;
		for (auto& d : R.drops) {
			if (!d.carried || !p) continue;
			d.carried = false, d.age = d.life - 12.0f, ++dropped;
			d.at = p->GetPosition() + RE::NiPoint3{ std::cos(d.ang) * 90.0f, std::sin(d.ang) * 90.0f, 90.0f };
		}
		if (dropped > 0) Hud::Banner(fmt::format("Wounded - you dropped {} soul{}", dropped, dropped > 1 ? "s" : ""), 2.5f);
	} else if (R.kind == gen::kTrial_challenge && R.town >= 0) {
		St s = Get(R.town);
		if (s.prog / 1000 - 1 == 2 && s.prog % 1000 > 0) {   // (Untouched)
			s.prog = 3000;
			Put(R.town, s);
			Forms::Play(gen::Sound::echo_wrong);
			Hud::Banner("Wounded - the count starts over", 2.5f);
		}
	}
}

// the trial's line under the compass at night
void PublishTrial(Hud::State& h, int a_zone, const St& s, int a_kind, bool a_here, const RE::NiPoint3& a_c, RE::PlayerCharacter* a_p)
{
	const auto& R = g_run;
	const int n = a_kind >= 0 ? N(a_kind) : 1;
	const float T = a_kind >= 0 ? static_cast<float>(std::max(1, Secs(a_kind))) : 1.0f;
	const auto pp = a_p ? a_p->GetPosition() : a_c;
	const bool live = R.town == a_zone && R.kind == a_kind;
	auto bits = [&](int a_n) { return std::popcount(static_cast<unsigned>(s.prog & ((1 << a_n) - 1))); };
	switch (a_kind) {
	case gen::kTrial_hold:
		{
			const bool in = a_here && Flat(pp, a_c) < gen::kCurseLight;
			h.questGoal = fmt::format("{}  {} / {}", in ? "Slay the risen inside the ring" : "Go back inside the ring", s.prog, n);
			h.questFrac = static_cast<float>(s.prog) / std::max(1, n), h.questWarn = !in;
		}
		break;
	case gen::kTrial_rot:
		h.questGoal = fmt::format("Destroy the rot-seals  {} / {}", bits(n), n);
		h.questFrac = static_cast<float>(bits(n)) / std::max(1, n);
		break;
	case gen::kTrial_defend:
		if (!live || !R.begun) h.questGoal = "Go to the altar - the dead will come for it";
		else h.questGoal = fmt::format("The altar {}%  -  hold {}s", static_cast<int>(std::ceil(std::max(0.0f, R.hp))), static_cast<int>(std::ceil(T - R.t))), h.questFrac = R.hp / 100.0f, h.questWarn = R.hp < 35.0f;
		break;
	case gen::kTrial_stones:
		h.questGoal = fmt::format("Stand at the lit runestone  {} / 3", bits(3));
		h.questFrac = static_cast<float>(bits(3)) / 3.0f;
		break;
	case gen::kTrial_totems:
		{
			h.questGoal = fmt::format("Strike the hidden totems  {} / {}", bits(n), n);
			float best = FLT_MAX;
			for (const auto& pc : R.pieces) if (!pc.gone) best = std::min(best, pc.at.GetDistance(pp));
			if (live && best < 2500.0f) h.questGoal += fmt::format("  - one is near ({} m)", static_cast<int>(best / 70.0f));
			h.questFrac = static_cast<float>(bits(n)) / std::max(1, n);
		}
		break;
	case gen::kTrial_bloodmoon:
		if (!live || !R.begun) h.questGoal = "Go to the altar - the Blood Moon rises";
		else h.questGoal = fmt::format("Survive the Blood Moon  {}s", static_cast<int>(std::ceil(T - R.t))), h.questFrac = R.t / T;
		break;
	case gen::kTrial_ravens:
		h.questGoal = fmt::format("Shoot down the spirit ravens  {} / {}", s.prog, n);
		h.questFrac = static_cast<float>(s.prog) / std::max(1, n);
		break;
	case gen::kTrial_wraiths:
		h.questGoal = fmt::format("Lure the wraiths into the altar's light  {} / {}", s.prog, n);
		h.questFrac = static_cast<float>(s.prog) / std::max(1, n);
		break;
	case gen::kTrial_marked:
		if (!live || !R.begun) h.questGoal = "Go to the altar";
		else h.questGoal = fmt::format("Kill the Marked One before it escapes  {}s", static_cast<int>(std::ceil(std::max(0.0f, T - R.t)))), h.questFrac = 1.0f - R.t / T, h.questWarn = T - R.t < 15.0f;
		break;
	case gen::kTrial_challenge:
		h.questGoal = fmt::format("{}: slay the risen  {} / {}", ChallengeRule(s.prog), s.prog % 1000, n);
		h.questFrac = static_cast<float>(s.prog % 1000) / std::max(1, n);
		break;
	case gen::kTrial_carry:
		{
			int c = 0;
			for (const auto& d : R.drops) c += d.carried ? 1 : 0;
			h.questGoal = fmt::format("Carry the souls to the altar  {} / {}", s.prog, n) + (c > 0 ? fmt::format("  ({} carried)", c) : std::string());
			h.questFrac = static_cast<float>(s.prog) / std::max(1, n);
		}
		break;
	case gen::kTrial_shards:
		h.questGoal = fmt::format("Grab the Echo Shards before they fade  {} / {}", s.prog, n);
		h.questFrac = static_cast<float>(s.prog) / std::max(1, n);
		break;
	default: break;
	}
}

// where the trial wants you (the compass and the marker), when not the altar
RE::NiPoint3 TrialTargetAt(int a_town, int a_kind, RE::PlayerCharacter* a_p, std::string& a_label, bool& a_has)
{
	const auto& R = g_run;
	a_has = false;
	if (R.town != a_town || R.kind != a_kind || !a_p) return {};
	const auto pp = a_p->GetPosition();
	auto nearest = [&](float a_within, const char* a_label2) -> RE::NiPoint3 {
		float best = a_within;
		RE::NiPoint3 at{};
		for (const auto& pc : R.pieces) {
			if (pc.gone) continue;
			if (const float d = pc.at.GetDistance(pp); d < best) best = d, at = pc.at, a_has = true;
		}
		if (a_has) a_label = a_label2;
		return at + RE::NiPoint3{ 0, 0, 220.0f };
	};
	switch (a_kind) {
	case gen::kTrial_rot: return nearest(FLT_MAX, "Break the rot-seal");
	case gen::kTrial_stones:
		for (const auto& pc : R.pieces) if (!pc.gone) { a_has = true, a_label = "Hold the stone"; return pc.at + RE::NiPoint3{ 0, 0, 260.0f }; }
		break;
	case gen::kTrial_totems: return nearest(2500.0f, "A totem is near");
	case gen::kTrial_marked:
		if (auto a = R.target.get(); a && !a->IsDead()) { a_has = true, a_label = "The Marked One"; return a->GetPosition() + RE::NiPoint3{ 0, 0, 220.0f }; }
		break;
	default: break;
	}
	return {};
}
