// the casting animations (Noah, Dec 25, 13:34, the nine clips: "Casting looks good"): made in tools/castmove.py, written out for the game by tools/castbake.py (src/CastAnims.h) and laid here over
// whatever your legs are doing, in both views. The spell gathers as Skyrim charges it, is held at the wind-up, and leaves the hand on the clip's own beat: CastGo runs what is thrown exactly then.
// A left-handed cast is the clip's mirror. A hand with a weapon in it is left to its weapon (but for the blade the poison is drawn along). Included by Gun.cpp beside PoseThrow.
static_assert(static_cast<int>(castanim::kFire) == kCastFire && static_cast<int>(castanim::kLance) == kCastLance && static_cast<int>(castanim::kChain) == kCastChain && static_cast<int>(castanim::kDart) == kCastDart && static_cast<int>(castanim::kSun) == kCastSun &&
	static_cast<int>(castanim::kRift) == kCastRift && static_cast<int>(castanim::kOver) == kCastOver && static_cast<int>(castanim::kRaise) == kCastRaise && static_cast<int>(castanim::kSmear) == kCastSmear && static_cast<int>(castanim::kWand) == kCastWand);
struct CastPose
{
	Quat         q3[17]{}, q1[10]{}, qf[30]{};   // (body 0-4, the right arm, the left arm; the right arm, the left; the right fingers, the left)
	RE::NiPoint3 p1[2]{}, hip{};                 // (the hands from the eye: right, left)
};
enum CastPhase { kCastNone, kCastGather, kCastLoose, kCastHeld, kCastLeave };
struct CastHand
{
	int       move = -1;
	CastPhase phase = kCastNone;
	float     t = 0, w = 0, kept = 0, fade = 0;
	bool      back = false;   // (a held one's loop, on its way back)
	int       was = 0;        // (Skyrim's own casting state, last frame)
	CastPose  now, from;
};
CastHand g_cast[2];   // (left, right)
bool     g_castCan = false;
float    g_castHip = 0;
struct CastDue { float left; std::function<void()> fn; };
std::vector<CastDue> g_castDue;

const castanim::Clip& CastClip(int a_m) { return castanim::kClips[std::clamp(a_m, 0, static_cast<int>(castanim::kMoves) - 1)]; }
CastPose CastSample(int a_m, float a_t, bool a_mirror)
{
	const auto& c = CastClip(a_m);
	const float fr = std::clamp(a_t * 30.0f, 0.0f, static_cast<float>(c.frames - 1));
	const int   i = std::min(static_cast<int>(fr), c.frames - 2);
	const float k = fr - static_cast<float>(i);
	const float mx = a_mirror ? -1.0f : 1.0f;
	auto quat = [&](const std::int16_t* d, int cols, int col) {
		const auto at = [&](int r) { const auto* p = d + (r * cols + col) * 4; return Quat{ p[0] / 32767.0f, p[1] / 32767.0f, p[2] / 32767.0f, p[3] / 32767.0f }; };
		Quat q = Blend(at(i), at(i + 1), k);
		if (a_mirror) q.y = -q.y, q.z = -q.z;
		return q;
	};
	auto place = [&](const std::int16_t* d, int cols, int col) {
		const auto at = [&](int r) { const auto* p = d + r * cols + col * 3; return RE::NiPoint3{ p[0] / 256.0f, p[1] / 256.0f, p[2] / 256.0f }; };
		const RE::NiPoint3 a = at(i), b = at(i + 1);
		RE::NiPoint3 p = a + (b - a) * k;
		p.x *= mx;
		return p;
	};
	CastPose o;
	auto other = [&](int b, int body, int n) { return !a_mirror || b < body ? b : b < body + n ? b + n : b - n; };
	for (int b = 0; b < 17; ++b) o.q3[b] = quat(c.q3, 17, other(b, 5, 6));
	for (int b = 0; b < 10; ++b) o.q1[b] = quat(c.q1, 10, other(b, 0, 5));
	for (int b = 0; b < 30; ++b) o.qf[b] = quat(c.qf, 30, other(b, 0, 15));
	for (int b = 0; b < 2; ++b) o.p1[b] = place(c.p1, 6, a_mirror ? 1 - b : b);
	o.hip = place(c.hip, 3, 0);
	return o;
}
CastPose CastMix(const CastPose& a, const CastPose& b, float k)
{
	CastPose o;
	for (int i = 0; i < 17; ++i) o.q3[i] = Blend(a.q3[i], b.q3[i], k);
	for (int i = 0; i < 10; ++i) o.q1[i] = Blend(a.q1[i], b.q1[i], k);
	for (int i = 0; i < 30; ++i) o.qf[i] = Blend(a.qf[i], b.qf[i], k);
	for (int i = 0; i < 2; ++i) o.p1[i] = a.p1[i] + (b.p1[i] - a.p1[i]) * k;
	o.hip = a.hip + (b.hip - a.hip) * k;
	return o;
}
// the poison's clip has its casting hand on the left (the blade in the right), the others on the right
bool CastMirror(int a_m, int a_h) { return a_m == castanim::kSmear ? a_h == 1 : a_m == castanim::kOver ? false : a_h == 0; }
void CastJump(CastHand& c, float a_t)
{
	if (c.w > 0.01f) c.from = c.now, c.fade = 1.0f;   // (eased over from where the arms are)
	c.t = a_t;
}
void CastStart(CastHand& c, int a_m, float a_t, CastPhase a_p)
{
	CastJump(c, a_t);
	c.move = a_m, c.phase = a_p, c.back = false, c.kept = 0.12f;
}
void CastGoImpl(int a_h, int a_m, float a_at, std::function<void()> a_fn)
{
	auto& c = g_cast[a_h ? 1 : 0];
	const bool gathering = c.phase == kCastGather;
	const float from = gathering ? std::min(c.t, a_m == castanim::kOver ? c.t : CastClip(a_m).wait) : 0.0f;
	if (!gathering || c.move != a_m) CastStart(c, a_m, from, kCastLoose);
	c.phase = kCastLoose;
	if (a_fn) g_castDue.push_back({ std::max(0.0f, a_at - from), std::move(a_fn) });
}
void CastKeepImpl(int a_h, float a_secs) { if (auto& c = g_cast[a_h ? 1 : 0]; c.phase == kCastGather) c.kept = std::max(c.kept, a_secs); }
float CastAtImpl(int a_h) { const auto& c = g_cast[a_h ? 1 : 0]; return c.phase == kCastGather || c.phase == kCastLoose ? c.t : 0.0f; }
bool CastPoursImpl(int a_h, int a_m)
{
	if (!g_castCan) return true;   // (nothing is laid on you just now: on a horse, thrown down)
	const auto& c = g_cast[a_h ? 1 : 0];
	return c.phase == kCastHeld && c.move == a_m && c.t >= CastClip(a_m).beat;
}
bool CastWindImpl(int a_h, int a_m, float& a_t, bool& a_loose) { const auto& c = g_cast[a_h ? 1 : 0]; a_t = c.t, a_loose = c.phase == kCastLoose; return g_castCan && c.move == a_m && (c.phase == kCastGather || c.phase == kCastLoose); }
// the Catalyst Wand's hold in its hand (castbake.py kWandHeld), the left one its mirror
bool Props::WandHold(bool a_left, RE::NiMatrix3& a_turn, RE::NiPoint3& a_place)
{
	const auto& g = castanim::kWandHeld;
	a_turn = QuatM({ g[0], g[1], g[2], g[3] }), a_place = { g[4], g[5], g[6] };
	if (!a_left) return true;
	auto stand = [](int i) { const auto& s = castanim::kBones3[i].stand; return QuatM({ s[0], s[1], s[2], s[3] }); };
	const RE::NiMatrix3 back = stand(16).Transpose();   // (kBones3: 10 the right hand, 16 the left)
	RE::NiMatrix3 m = stand(10) * a_turn;
	RE::NiPoint3  q = stand(10) * a_place;
	m.entry[0][1] = -m.entry[0][1], m.entry[0][2] = -m.entry[0][2], m.entry[1][0] = -m.entry[1][0], m.entry[2][0] = -m.entry[2][0], q.x = -q.x;
	a_turn = back * m, a_place = back * q;
	return true;
}
RE::NiMatrix3 Props::TurnMix(const RE::NiMatrix3& a, const RE::NiMatrix3& b, float k) { return QuatM(Blend(MatQ(a), MatQ(b), k)); }
void CastTick(RE::PlayerCharacter* a_player, float a_delta)
{
	const float dt = std::clamp(a_delta, 0.0f, 0.1f);
	auto* st = a_player->AsActorState();
	g_castCan = st->IsWeaponDrawn() && !a_player->IsDead() && !a_player->IsInKillMove() && !a_player->IsInRagdollState() && !a_player->IsOnMount() && !g_throw.on && st->GetKnockState() == RE::KNOCK_STATE_ENUM::kNormal;
	int  state[2]{}, mv[2]{ -1, -1 };
	for (int h = 0; h < 2; ++h) {
		auto* c = a_player->GetMagicCaster(h == 0 ? RE::MagicSystem::CastingSource::kLeftHand : RE::MagicSystem::CastingSource::kRightHand);
		if (c && c->currentSpell) state[h] = static_cast<int>(c->state.get()), mv[h] = Classes::CastMoveOf(c->currentSpell->GetFormID());
		// (his Keep, Dec 25: the wand) the Catalyst Wand's beam held: its arm from the press to the letting go
		if (Props::g_gs.phase >= 1 && Props::g_gs.left == (h == 0)) state[h] = static_cast<int>(RE::MagicCaster::State::kCasting), mv[h] = castanim::kWand;
	}
	for (int h = 0; h < 2; ++h) {
		auto& c = g_cast[h];
		const int  s = state[h], casting = static_cast<int>(RE::MagicCaster::State::kCasting);
		const bool held = mv[h] >= 0 && CastClip(mv[h]).loopB > 0, charging = s > 0 && s < casting;
		if (static int said = 0; s != c.was && mv[h] >= 0 && said < 120) ++said, logger::info("cast: hand {} state {} -> {} (move {}, clip {:.2f})", h, c.was, s, mv[h], c.t);
		if (g_castCan && mv[h] >= 0) {
			if (held && s == casting && c.phase != kCastHeld) CastStart(c, mv[h], c.phase == kCastGather && c.move == mv[h] ? c.t : 0.0f, kCastHeld);
			else if (charging && (c.was == 0 || c.was >= casting)) CastStart(c, mv[h], 0.0f, kCastGather);
		}
		c.was = s;
	}
	// two different spells gathering at once, one in each hand: the two are drawn together (Overcharge)
	auto& L = g_cast[0];
	auto& R = g_cast[1];
	if (L.phase == kCastGather && R.phase == kCastGather && Classes::CastFuses(L.move, R.move)) {
		const float t = std::min(L.t, R.t);
		CastStart(L, castanim::kOver, t, kCastGather), CastStart(R, castanim::kOver, t, kCastGather);
	}
	for (int h = 0; h < 2; ++h) {
		auto& c = g_cast[h];
		if (c.phase == kCastNone) continue;
		const auto& k = CastClip(c.move);
		if (!g_castCan) c.phase = kCastLeave;
		float want = 1.0f;
		switch (c.phase) {
		case kCastGather:
			c.t = std::max(c.t, std::min(c.t + dt, k.wait));
			if (state[h] == 0 && (c.kept -= dt) <= 0) c.phase = kCastLeave;   // (let go before it was ready)
			break;
		case kCastHeld:
			if (state[h] != static_cast<int>(RE::MagicCaster::State::kCasting)) { CastJump(c, k.end), c.phase = kCastLoose; break; }
			if (c.back) { if ((c.t -= dt) <= k.loopA) c.back = false; }
			else if ((c.t += dt) >= k.loopB) c.back = true;
			break;
		case kCastLoose:
			c.t += dt;
			want = std::clamp((k.len - c.t) / 0.25f, 0.0f, 1.0f);
			if (c.t >= k.len) c.phase = kCastLeave;
			break;
		default: want = 0; break;
		}
		if (c.phase == kCastLeave) want = 0;
		c.w = want > c.w ? std::min(want, c.w + dt / 0.10f) : std::max(want, c.w - dt / 0.14f);
		c.fade = std::max(0.0f, c.fade - dt / 0.10f);
		if (c.phase == kCastLeave && c.w <= 0) { c.phase = kCastNone, c.move = -1, c.fade = 0; continue; }
		c.now = CastSample(c.move, c.t, CastMirror(c.move, h));
		if (c.fade > 0) { const float e = c.fade * c.fade * (3 - 2 * c.fade); c.now = CastMix(c.now, c.from, e); }
	}
	if (L.move == castanim::kOver && R.move == castanim::kOver) L.t = R.t;
}
// the hips' own part, the feet left where they stand (the hand taken to the earth, the throw's step into it)
void CastHips(RE::PlayerCharacter* a_player, RE::NiAVObject* a_root, const RE::NiPoint3& a_shift)
{
	auto n = [&](const char* a) { return a_root->GetObjectByName(a); };
	auto* com = n("NPC COM [COM ]");
	RE::NiAVObject* leg[2][3] = { { n("NPC L Thigh [LThg]"), n("NPC L Calf [LClf]"), n("NPC L Foot [Lft ]") }, { n("NPC R Thigh [RThg]"), n("NPC R Calf [RClf]"), n("NPC R Foot [Rft ]") } };
	if (!com || !com->parent) return;
	for (auto& l : leg) for (auto* b : l) if (!b || !b->parent) return;
	RE::NiPoint3  at[2];
	RE::NiMatrix3 turn[2];
	for (int i = 0; i < 2; ++i) at[i] = leg[i][2]->world.translate, turn[i] = leg[i][2]->world.rotate;
	RE::NiUpdateData ud;
	ud.time = 0.0f;
	KeepBone(com);
	g_keptFrame[com].moved = true;
	const auto& P = com->parent->world;
	com->local.translate = com->local.translate + (P.rotate.Transpose() * a_shift) * (1.0f / std::max(1e-4f, P.scale));
	com->UpdateDownwardPass(ud, 0);
	const float yaw = a_player->data.angle.z;
	const RE::NiPoint3 ahead{ std::sin(yaw), std::cos(yaw), 0 };
	for (int i = 0; i < 2; ++i) {
		const RE::NiPoint3 a = leg[i][0]->world.translate, b = leg[i][1]->world.translate, c = leg[i][2]->world.translate;
		const float la = a.GetDistance(b), lb = b.GetDistance(c);
		RE::NiPoint3 d = at[i] - a;
		const float dl = d.Length();
		if (la < 1.0f || lb < 1.0f || dl < 1.0f) continue;
		d = d * (1.0f / dl);
		const float r = std::clamp(dl, std::abs(la - lb) + 0.5f, (la + lb) * 0.998f);
		RE::NiPoint3 knee = (b - a) + ahead * 2.0f;   // (the knee keeps to its own side, and never folds backward)
		knee = knee - d * knee.Dot(d);
		if (knee.Length() < 0.05f) knee = ahead - d * ahead.Dot(d);
		if (knee.Length() < 1e-3f) continue;
		knee.Unitize();
		const float x = (la * la - lb * lb + r * r) / (2 * r), y = std::sqrt(std::max(0.0f, la * la - x * x));
		AimBone(leg[i][0], leg[i][1], d * x + knee * y, 1.0f);
		AimBone(leg[i][1], leg[i][2], a + d * r - leg[i][1]->world.translate, 1.0f);
		KeepBone(leg[i][2]);
		leg[i][2]->local.rotate = leg[i][2]->parent->world.rotate.Transpose() * turn[i];
		leg[i][2]->UpdateDownwardPass(ud, 0);
	}
}
void PoseCast(RE::PlayerCharacter* a_player, float a_delta)
{
	CastTick(a_player, a_delta);
	Props::g_wandGrip[0] = Props::g_wandGrip[1] = 0.0f;
	// who moves what: each arm by its own hand's cast, or by the other's where it is free; the back and the hips by both
	const bool over = g_cast[1].move == castanim::kOver && g_cast[1].w > 0;
	const float w[2] = { over ? 0.0f : g_cast[0].w, g_cast[1].w };
	if (w[0] <= 0.002f && w[1] <= 0.002f) { g_castHip = 0; return; }
	auto* cam = RE::PlayerCamera::GetSingleton();
	const bool first = cam && cam->IsInFirstPerson();
	auto* root = a_player->Get3D(first);
	if (!root) return;
	g_turnFirst = first;
	const float yaw = a_player->data.angle.z, pitch = std::clamp(a_player->data.angle.x, -1.0f, 1.0f);
	RE::NiPoint3 r{ std::cos(yaw), -std::sin(yaw), 0 }, f{ std::sin(yaw), std::cos(yaw), 0 }, u{ 0, 0, 1 }, eye{};
	if (first) {
		if (!cam->cameraRoot) return;
		const auto& e = cam->cameraRoot->world.rotate.entry;
		r = { e[0][0], e[1][0], e[2][0] }, f = { e[0][1], e[1][1], e[2][1] }, u = { e[0][2], e[1][2], e[2][2] }, eye = cam->cameraRoot->world.translate;
		if (r.Length() < 0.5f || f.Length() < 0.5f || u.Length() < 0.5f) return;
	}
	RE::NiMatrix3 F;
	F.entry[0][0] = r.x, F.entry[1][0] = r.y, F.entry[2][0] = r.z, F.entry[0][1] = f.x, F.entry[1][1] = f.y, F.entry[2][1] = f.z, F.entry[0][2] = u.x, F.entry[1][2] = u.y, F.entry[2][2] = u.z;
	RE::NiUpdateData ud;
	ud.time = 0.0f;
	auto lay = [&](const castanim::Bone& a_b, const Quat& a_d, const RE::NiMatrix3* a_tilt, float a_w) {
		auto* bone = root->GetObjectByName(a_b.name);
		if (!bone || !bone->parent || a_w <= 0.002f) return;
		KeepBone(bone);
		RE::NiMatrix3 W = F * QuatM(a_d) * QuatM({ a_b.stand[0], a_b.stand[1], a_b.stand[2], a_b.stand[3] });
		if (a_tilt) W = *a_tilt * W;
		bone->local.rotate = QuatM(Blend(MatQ(bone->local.rotate), MatQ(bone->parent->world.rotate.Transpose() * W), a_w));
		bone->UpdateDownwardPass(ud, 0);
	};
	const float both = w[0] + w[1], share = w[1] / both, most = std::max(w[0], w[1]);
	const float tiltBy = (w[0] * (w[0] > 0 ? CastClip(g_cast[0].move).tilt : 0.0f) + w[1] * (w[1] > 0 ? CastClip(g_cast[1].move).tilt : 0.0f)) / both;
	const RE::NiMatrix3 tilt = AxisAngle(r, -pitch * tiltBy);
	if (!first) {
		const bool  sneak = a_player->IsSneaking();
		const float stand = sneak || a_player->IsInMidair() ? 0.0f : a_player->IsMoving() ? 0.45f : 1.0f;
		g_castHip += (stand - g_castHip) * std::min(1.0f, std::clamp(a_delta, 0.0f, 0.1f) * 8.0f);
		const RE::NiPoint3 hip = g_cast[0].now.hip * (w[0] * (1 - share)) + g_cast[1].now.hip * (w[1] * share);
		if (g_castHip > 0.01f && hip.Length() > 0.05f) CastHips(a_player, root, (r * hip.x + f * hip.y + u * hip.z) * g_castHip);
		for (int b = 0; b < 5; ++b) lay(castanim::kBones3[b], Blend(g_cast[0].now.q3[b], g_cast[1].now.q3[b], w[0] <= 0 ? 1.0f : share), b >= 2 ? &tilt : nullptr, sneak ? most * 0.35f : most);
	}
	for (int s = 0; s < 2; ++s) {   // (0: the right arm, 1: the left)
		const int own = s == 0 ? 1 : 0;
		auto*     in = a_player->GetEquippedObject(own == 0);
		const bool  armed = in && !in->Is(RE::FormType::Spell), lent = over || (g_cast[1 - own].move == castanim::kSmear ? armed : !armed);
		const float mine = w[own], theirs = lent ? w[1 - own] : 0.0f, wa = std::max(mine, theirs);
		if (wa <= 0.002f) continue;
		// (where the other hand's cast is ending as this one's begins, one gives way to the other)
		const CastPose p = theirs <= 0 ? g_cast[own].now : mine <= 0 ? g_cast[1 - own].now : CastMix(g_cast[1 - own].now, g_cast[own].now, mine / (mine + (1 - mine) * theirs));
		auto* hand = root->GetObjectByName(s == 0 ? "NPC R Hand [RHnd]" : "NPC L Hand [LHnd]");
		if (!hand) continue;
		if (first) {
			const RE::NiPoint3 was = hand->world.translate;
			for (int b = 0; b < 5; ++b) lay(castanim::kBones1[s * 5 + b], p.q1[s * 5 + b], nullptr, wa);
			// (the arm in this view is a little shorter than the clip's: the shoulder gives what it lacks, so the hand is just where it was)
			auto* ua = root->GetObjectByName(castanim::kBones1[s * 5].name);
			if (ua && ua->parent) {
				const RE::NiPoint3 want = was + (eye + F * p.p1[s] - was) * wa, d = want - hand->world.translate;
				if (std::isfinite(d.x + d.y + d.z) && d.Length() < 45.0f) {
					const auto& pw = ua->parent->world;
					g_keptFrame[ua].moved = true;
					ua->local.translate = ua->local.translate + pw.rotate.Transpose() * d * (1.0f / std::max(1e-4f, pw.scale));
					ua->UpdateDownwardPass(ud, 0);
				}
			}
		} else for (int b = 0; b < 6; ++b) lay(castanim::kBones3[5 + s * 6 + b], p.q3[5 + s * 6 + b], &tilt, wa);
		// the fingers, from their own hand (one closed on a weapon stays closed)
		const bool wand = armed && g_cast[own].move == castanim::kWand && mine > 0;   // (but for the wand's own hand: its fingers lie round the clip's slantwise hold)
		if (armed && !wand) continue;
		const auto& hs = castanim::kBones3[5 + s * 6 + 5].stand;
		const RE::NiMatrix3 H = QuatM({ hs[0], hs[1], hs[2], hs[3] }).Transpose();
		for (int b = 0; b < 15; ++b) {
			const auto& fb = castanim::kBonesF[s * 15 + b];
			auto* bone = root->GetObjectByName(fb.name);
			if (!bone || !bone->parent) continue;
			KeepBone(bone);
			const RE::NiMatrix3 W = hand->world.rotate * H * QuatM(p.qf[s * 15 + b]) * QuatM({ fb.stand[0], fb.stand[1], fb.stand[2], fb.stand[3] });
			bone->local.rotate = QuatM(Blend(MatQ(bone->local.rotate), MatQ(bone->parent->world.rotate.Transpose() * W), wa));
			bone->UpdateDownwardPass(ud, 0);
		}
		if (wand) {   // (and the wand with them, laid from the hand as it stands now)
			const int b = first ? 1 : 0;
			Props::g_wandGrip[b] = wa;
			Props::LayWand(a_player, b);
			if (auto* st = Props::g_staff[b]) st->UpdateDownwardPass(ud, 0);
		}
	}
}
// what leaves the hand, on its beat, from the hand as it stands now
void CastFire(RE::PlayerCharacter* a_player, float a_delta)
{
	if (g_castDue.empty()) return;
	if (a_player->IsDead()) { g_castDue.clear(); return; }
	std::vector<std::function<void()>> go;
	for (auto& d : g_castDue) if ((d.left -= std::clamp(a_delta, 0.0f, 0.1f)) <= 0) go.push_back(std::move(d.fn)), d.fn = nullptr;
	std::erase_if(g_castDue, [](const CastDue& d) { return !d.fn; });
	for (auto& fn : go) fn();
}
