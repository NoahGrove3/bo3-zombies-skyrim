// (Noah, Dec 21, 22:27: "I want to make the greatsword class a dark magic user with 6 different dark magic shouts that go together well") the
// Doomcaller, in the Spellsword's place: six shouts of living shadow on Skyrim's own shout button, each with a cooldown of its own, each growing Base to
// Legendary (his picks and numbers, Dec 22, 01:39-01:43 "All of the above looks good"). Creeping Dark, Black Wings, Raven Storm, Nightfall, Maw, Shadow
// Twin. Rising Voice, his signature: every kill of the sword takes 2 s off the shout still cooling (3 with the set at Tier II). What each looks like is
// src/DoomFx.inl. Included by Classes.cpp after DestSpells.inl.

enum ShoutKind : int { kThorns, kWings, kRavens, kNightfall, kMaw, kTwin, kShoutKinds };
constexpr const char* kShoutName[kShoutKinds] = { "Creeping Dark", "Black Wings", "Raven Storm", "Nightfall", "Maw", "Shadow Twin" };
constexpr float kShoutCd[kShoutKinds][2] = { { 15, 10 }, { 12, 8 }, { 20, 14 }, { 40, 28 }, { 45, 32 }, { 60, 42 } };   // (Base, Legendary)
float GrowT(float a_base, float a_top, int a_t) { return a_base + (a_top - a_base) * static_cast<float>(std::clamp(a_t, 0, 3)) / 3.0f; }

struct DoomState
{
	std::array<float, kShoutKinds> left{}, most{};
	float wingAgain = 0;       // (Second flight) seconds in which the wings open again for nothing
	float night = 0, twin = 0; // seconds of each still to run
	int   kills = 0;           // (Doom) toward the fifteenth
	bool  awake = false;       // (Doom) the sword woken
	bool  twinSpoke = true;    // (Twin's voice) it has copied its shout
};
DoomState g_doom;

RE::SpellItem* ShoutSpell(int a_k)
{
	for (int j = 0; j < static_cast<int>(coffer::kSpells.size()); ++j) {
		const auto& s = coffer::kSpells[j];
		if (s.cls == coffer::kSpellsword && std::string_view(s.plugin) == gen::kPlugin && std::string_view(s.name) == kShoutName[a_k]) return Arcana::Spell(j);
	}
	return nullptr;
}
int ShoutKindOf(RE::FormID a_spell)
{
	if (!a_spell) return -1;
	for (int k = 0; k < kShoutKinds; ++k) if (auto* sp = ShoutSpell(k); sp && sp->GetFormID() == a_spell) return k;
	return -1;
}
int ShoutTier(int a_k)
{
	auto* sp = ShoutSpell(a_k);
	const int i = sp ? Arcana::IndexOf(sp) : -1;
	return i >= 0 ? std::clamp(Arcana::Ups(i), 0, 3) : 0;
}
// (his numbers are shares of a zombie's health, kept exactly on every night; Spellbinder's Draught a quarter more)
float ShoutPow(int) { return Perks::BladeSpellMult(); }
// (The Forging, the Dragon Slayer's quest: which shout struck one last)
struct ShoutMark { int k; std::chrono::steady_clock::time_point at; };
std::unordered_map<RE::FormID, ShoutMark> g_shoutOn;
void NoteShout(RE::Actor* a_f, int a_k)
{
	if (g_shoutOn.size() > 300) g_shoutOn.clear();
	g_shoutOn[a_f->GetFormID()] = { a_k, std::chrono::steady_clock::now() };
}
void ShoutKill(RE::Actor* a_dying)
{
	auto it = g_shoutOn.find(a_dying->GetFormID());
	if (it == g_shoutOn.end()) return;
	if (std::chrono::steady_clock::now() - it->second.at < std::chrono::seconds(2)) Eggs::OnShoutKill(it->second.k);
	g_shoutOn.erase(it);
}
void ShoutHurt(RE::Actor* a_f, float a_share, int a_k)
{
	if (!a_f || a_f->IsDead()) return;
	g_lastHit.erase(a_f->GetFormID());   // (the shout's own kill, not the sword's)
	NoteShout(a_f, a_k);
	Gun::HurtOne(a_f, a_share);
}
bool Hittable(RE::Actor* a_f) { return a_f && !a_f->IsDead() && !a_f->IsDisabled() && a_f->Is3DLoaded(); }
bool Rooted(RE::Actor* a_f) { return Director::IsBoss(a_f) || Director::IsGreat(a_f); }
void Hurl(RE::Actor* a_f, const RE::NiPoint3& a_from, float a_mag)
{
	if (!Hittable(a_f)) return;
	if (Rooted(a_f)) Gun::Knock(a_f, 0.8f);
	else Gun::Fling(a_f, a_from, a_mag);
}
struct Facing2 { RE::NiPoint3 at, fwd; };
Facing2 Speaker()
{
	auto*       p = RE::PlayerCharacter::GetSingleton();
	const float z = p->GetAngleZ();
	return { p->GetPosition(), { std::sin(z), std::cos(z), 0.0f } };
}

void ShoutThorns(int a_t, float a_mult, const Facing2& a_w)
{
	static constexpr int kN[4] = { 8, 10, 13, 15 };   // (8 m to 14 m)
	const float share = GrowT(0.5f, 1.0f, a_t) * ShoutPow(a_t) * a_mult;
	auto hit = std::make_shared<std::unordered_set<RE::FormID>>();
	Gun::DoomThorns(a_w.at, a_w.fwd, kN[a_t], a_t >= 3 ? 3.0f : 1.25f, [=](int k, const RE::NiPoint3& at) {
		int n = 0;
		for (auto* f : NearFoes(at, 75.0f, 10)) {
			if (!hit->insert(f->GetFormID()).second) continue;
			ShoutHurt(f, share, kThorns);
			if (n++ < 2) Gun::DoomThornBite(f);
			if (a_t >= 3 && !f->IsDead()) {   // (Impaled: what still lives is pinned on them 3 s)
				Director::Web(f->GetPosition(), 45.0f, 3.0f, 97.0f, false);
				Gun::MarkDebuff(f, Gun::kDebuffParalysis, 3.0f);
			} else Hurl(f, at - RE::NiPoint3{ a_w.fwd.y, -a_w.fwd.x, 0 } * (k % 2 ? 60.0f : -60.0f), 8.0f);
		}
	});
}

constexpr std::uint32_t kGhostWings = 32;
void ShoutWings(int a_t, float a_mult)
{
	const float share = GrowT(0.4f, 0.8f, a_t) * ShoutPow(a_t) * a_mult;
	auto hit = std::make_shared<std::unordered_set<RE::FormID>>();
	Party::Ghost(kGhostWings, true);
	Tasks::Later(1.2f, [] { Party::Ghost(kGhostWings, false); });   // (whatever becomes of the flight)
	Gun::DoomWings(GrowT(560.0f, 840.0f, a_t), [=](const RE::NiPoint3& a, const RE::NiPoint3& b, const RE::NiPoint3& fwd) {
		for (auto* f : NearFoes((a + b) * 0.5f, a.GetDistance(b) * 0.5f + 150.0f, 16)) {
			const RE::NiPoint3 to = f->GetPosition() - b;
			const float side = to.x * fwd.y - to.y * fwd.x;
			if (std::abs(side) > 130.0f || !hit->insert(f->GetFormID()).second) continue;
			Gun::DoomWingBite(f, side > 0 ? 1.0f : -1.0f);
			ShoutHurt(f, share, kWings);
			Hurl(f, b - RE::NiPoint3{ fwd.y, -fwd.x, 0 } * (side > 0 ? 80.0f : -80.0f), 9.0f);
		}
	}, [] { Party::Ghost(kGhostWings, false); });
	(void)a_t;
}

void ShoutRavens(int a_t, float a_mult)
{
	static constexpr int kN[4] = { 5, 6, 8, 10 };
	auto* p = RE::PlayerCharacter::GetSingleton();
	const float share = GrowT(0.5f, 1.0f, a_t) * ShoutPow(a_t) * a_mult;
	auto foes = Gun::FoesNearest(p->GetPosition() + RE::NiPoint3{ 0, 0, 100.0f }, 2200.0f, kN[a_t]);
	std::vector<RE::ActorHandle> on;
	for (int i = 0; i < kN[a_t]; ++i) on.push_back(foes.empty() ? RE::ActorHandle{} : foes[i % foes.size()]->GetHandle());   // (one each; fewer of them than ravens, and they share)
	auto taken = std::make_shared<std::unordered_set<RE::FormID>>();
	for (auto* f : foes) taken->insert(f->GetFormID());
	Gun::DoomRavens(on, [=](RE::Actor* f, bool a_again) -> RE::ActorHandle {
		if (!Hittable(f)) return {};
		auto* me = RE::PlayerCharacter::GetSingleton();
		ShoutHurt(f, share, kRavens);
		const bool dead = f->IsDead();
		if (!dead) Gun::Knock(f, 0.6f);
		if (a_t < 3 || !dead || a_again) return {};
		for (auto* n : Gun::FoesNearest(f->GetPosition() + RE::NiPoint3{ 0, 0, 90.0f }, 1800.0f, 14)) if (n != f && Hittable(n) && n != me && taken->insert(n->GetFormID()).second) return n->GetHandle();   // (The flock returns)
		return {};
	});
}

// ---- Nightfall: the dead lose you until it runs out or you strike
void NightOff()
{
	if (g_doom.night <= 0) return;
	g_doom.night = 0;
	Director::LoseYou(false);
	if (auto* p = RE::PlayerCharacter::GetSingleton()) p->AsActorValueOwner()->SetActorValue(RE::ActorValue::kInvisibility, 0.0f);
}
void ShoutNight(int a_t, float a_mult)
{
	const bool was = g_doom.night > 0;
	g_doom.night = GrowT(5.0f, 8.0f, a_t) * a_mult + 0.85f;
	if (was) return;
	Tasks::Later(0.4f, [] {
		if (g_doom.night <= 0) return;
		Director::LoseYou(true);
		if (auto* p = RE::PlayerCharacter::GetSingleton()) p->AsActorValueOwner()->SetActorValue(RE::ActorValue::kInvisibility, 1.0f);
	});
	Gun::DoomNight([] { return g_doom.night > 0; });
}
// the first blow out of the dark: at Legendary four times the hit
void NightStrike(RE::Actor* a_f, float a_hit)
{
	if (g_doom.night <= 0 || !a_f) return;
	const bool deep = ShoutTier(kNightfall) >= 3;
	NightOff();
	NoteShout(a_f, kNightfall);
	Gun::DoomAmbush(a_f, deep);
	if (deep) { Gun::HurtOne(a_f, 3.0f * a_hit); if (!a_f->IsDead()) Gun::Knock(a_f, 1.0f); }
	logger::info("doomcaller: struck out of the dark{}", deep ? " - four times" : "");
}

void ShoutMaw(int a_t, float a_mult, const Facing2& a_w)
{
	static constexpr float kSize[4] = { 0.62f, 0.75f, 0.87f, 1.0f };
	static constexpr int   kEat[4] = { 4, 5, 6, 8 };
	constexpr float kOpen = 4.0f;
	const float k0 = kSize[a_t], lip = 175.0f * k0;
	// (where you look, from 4 to 14 m, on the ground)
	RE::NiPoint3 to = Gun::CrosshairPoint(1000.0f) - a_w.at;
	to.z = 0;
	const float d = std::clamp(to.Length(), 280.0f, 980.0f);
	if (to.Length() < 1.0f) to = a_w.fwd;
	to.Unitize();
	const RE::NiPoint3 at = Gun::DoomFloor(a_w.at + to * d);
	struct Prey { RE::ActorHandle h; RE::NiPoint3 from; float t0, eat; bool gone = false; };
	auto prey = std::make_shared<std::vector<Prey>>();
	auto gulps = std::make_shared<std::vector<float>>();
	const int most = static_cast<int>(static_cast<float>(kEat[a_t]) * a_mult + 0.5f);
	Gun::DoomMaw(at, k0, kOpen, a_t >= 3, gulps, [=](float a) {
		if (a < 0.35f) return;
		if (a < kOpen - 0.7f && static_cast<int>(prey->size()) < most) for (auto* f : NearFoes(at, lip * 2.3f + 260.0f, 24)) {
			if (static_cast<int>(prey->size()) >= most) break;
			if (!Hittable(f) || Rooted(f) || std::any_of(prey->begin(), prey->end(), [&](const Prey& x) { return x.h.get().get() == f; })) continue;
			const float away = f->GetPosition().GetDistance(at);
			prey->push_back({ f->GetHandle(), f->GetPosition(), a, std::min(kOpen - 0.45f, a + 0.45f + away / 420.0f + 0.12f * static_cast<float>(prey->size())) });
		}
		for (auto& x : *prey) {
			auto f = x.h.get();
			if (x.gone || !f || f->IsDead() || f->IsDisabled()) { x.gone = true; continue; }
			RE::NiPoint3 dir = at - x.from;
			dir.z = 0;
			const float D = dir.Length();
			if (D < 1.0f) dir = { 0, 1, 0 };
			dir.Unitize();
			const float edge = lip * 0.86f, q = std::clamp((a - x.t0) / std::max(0.1f, x.eat - x.t0), 0.0f, 1.0f), b = a - x.eat;
			float go = std::max(0.0f, D - edge) * std::pow(q, 1.9f), z = x.from.z + (at.z - x.from.z) * q;
			if (b > 0) {   // (over the lip and down its throat)
				const float u = std::clamp(b / 0.42f, 0.0f, 1.0f);
				go = std::max(0.0f, D - edge) + edge * u * u * (3 - 2 * u);
				z = at.z + 74.0f * k0 * std::sin(3.14159f * std::min(u, 0.62f)) - (u > 0.62f ? 420.0f * (u - 0.62f) + 700.0f * (u - 0.62f) * (u - 0.62f) : 0.0f);
			}
			const RE::NiPoint3 now{ x.from.x + dir.x * go, x.from.y + dir.y * go, z };
			f->SetPosition(now, true);
			if (b > 0.38f) {   // (swallowed whole)
				x.gone = true;
				gulps->push_back(a);
				g_lastHit.erase(f->GetFormID());
				NoteShout(f.get(), kMaw);
				Gun::HurtOne(f.get(), 50.0f);
				Tasks::Later(0.05f, [h = x.h] { if (auto y = h.get(); y && y->IsDead()) y->SetAlpha(0.0f); });
				Tasks::Later(0.7f, [h = x.h] { if (auto y = h.get(); y && y->IsDead()) Director::PurgeLater(y.get()); });
			}
		}
	}, [=] {
		int n = 0;
		for (auto* f : NearFoes(at, lip * 1.5f + 120.0f, 12)) {
			if (!Rooted(f)) continue;   // (one too great to swallow loses a tenth to a fifth of its life to the bite)
			const float whole = std::max(1.0f, Director::RoundHealth() * gen::kRounds.hpScale);
			ShoutHurt(f, f->AsActorValueOwner()->GetPermanentActorValue(RE::ActorValue::kHealth) * GrowT(0.10f, 0.20f, a_t) * a_mult / whole, kMaw), ++n;
		}
		if (a_t >= 3) for (auto* f : NearFoes(at, 420.0f, 24)) { ShoutHurt(f, 0.5f * ShoutPow(a_t) * a_mult, kMaw); Hurl(f, at, 11.0f); }   // (Still hungry)
		logger::info("doomcaller: the Maw shut on {} (and {} too great to swallow)", gulps->size(), n);
	});
}

void ShoutTwin(int a_t, float a_mult)
{
	const bool was = g_doom.twin > 0;
	g_doom.twin = GrowT(10.0f, 15.0f, a_t) * a_mult + 1.0f;
	g_doom.twinSpoke = a_t < 3;   // (Twin's voice, at Legendary)
	if (!was) Gun::DoomTwinStand([] { return g_doom.twin > 0; });
}

void Shout(int a_k, int a_t, float a_mult, const Facing2& a_w)
{
	switch (a_k) {
	case kThorns: ShoutThorns(a_t, a_mult, a_w); break;
	case kWings: ShoutWings(a_t, a_mult); break;
	case kRavens: ShoutRavens(a_t, a_mult); break;
	case kNightfall: ShoutNight(a_t, a_mult); break;
	case kMaw: ShoutMaw(a_t, a_mult, a_w); break;
	case kTwin: ShoutTwin(a_t, a_mult); break;
	default: break;
	}
}
// (Noah, Dec 24, 14:30: "make it more of a yell quick shout ... also give it sound effects") the yell: a snatched breath, then out of the open mouth 0.13 s after the button, held a quarter second -
// the same beats as its animation (tools/shoutcast.py pace, HIT); three of the six go out ahead, three up at the sky
constexpr float kYellAt = 0.13f;
void YellMouth()
{
	static int run = 0;
	const int me = ++run;
	const auto set = [](float a_open) {
		auto* p = RE::PlayerCharacter::GetSingleton();
		auto* f = p ? p->GetFaceGenAnimationData() : nullptr;
		if (!f) return;
		RE::BSSpinLockGuard l(f->lock);
		if (f->phenomeKeyFrame.count > 1 && f->phenomeKeyFrame.values) f->phenomeKeyFrame.values[1] = a_open, f->phenomeKeyFrame.isUpdated = false;   // (BigAah)
	};
	constexpr std::pair<float, float> keys[]{ { 0.03f, 0.20f }, { 0.08f, 0.32f }, { 0.12f, 0.60f }, { 0.14f, 1.0f }, { 0.24f, 0.95f }, { 0.36f, 0.85f }, { 0.44f, 0.5f }, { 0.50f, 0.2f }, { 0.56f, 0.0f } };
	for (const auto& [t, v] : keys) Tasks::Later(t, [=] { if (me == run) set(v); });
}
bool ShoutCast(RE::FormID a_spell)
{
	const int k = ShoutKindOf(a_spell);
	if (k < 0) return false;
	auto* p = RE::PlayerCharacter::GetSingleton();
	if (!p || p->IsDead()) return true;
	const int t = ShoutTier(k);
	const bool again = k == kWings && g_doom.wingAgain > 0;
	const bool free = g_doom.awake;   // (Doom: this one costs no cooldown and strikes twice as hard)
	if (g_doom.left[k] > 0 && !again && !free) {
		Hud::Hint(fmt::format("{} - {:.0f} s", kShoutName[k], std::ceil(g_doom.left[k])), 1.0f);
		return true;
	}
	const float mult = free ? 2.0f : 1.0f;
	if (free) g_doom.awake = false, g_doom.kills = 0, Gun::DoomAwake(false);
	else if (!again) {
		const int set = Kit::ArmourTier(3);
		g_doom.left[k] = g_doom.most[k] = GrowT(kShoutCd[k][0], kShoutCd[k][1], t) * (set >= 3 ? 0.75f : set >= 1 ? 0.9f : 1.0f) * Perks::ShoutRechargeMult();
	}
	if (k == kWings) g_doom.wingAgain = again || t < 3 ? 0.0f : 3.0f;   // (Second flight)
	YellMouth();
	Director::Noise(0.3f);
	const auto yell = k == kThorns || k == kWings || k == kRavens ? gen::Sound::sx_yell_roar : gen::Sound::sx_yell_howl;
	const bool howl = yell == gen::Sound::sx_yell_howl;
	Gun::DoomYell(howl, kYellAt, nullptr);
	Tasks::Later(kYellAt - 0.02f, [k, t, mult, yell] {
		auto* me = RE::PlayerCharacter::GetSingleton();
		if (!me || me->IsDead()) return;
		Gun::Sfx(yell, nullptr, 1.0f, 0.02f);
		Gun::Sfx(gen::Sound::sx_sh_voice, nullptr, 0.45f, 0.03f);   // (the word itself, under the yell)
		Gun::Shake(0.25f, me->GetPosition(), 0.25f);
		Shout(k, t, mult, Speaker());
	});
	if (k != kTwin && k != kNightfall && k != kWings && g_doom.twin > 0 && !g_doom.twinSpoke) {   // (Twin's voice: it says the same word a breath later, at half)
		g_doom.twinSpoke = true;
		Tasks::Later(0.45f + kYellAt, [k, t, mult, yell, howl] {
			auto* tw = Gun::DoomTwin();
			if (!tw) return;
			Gun::DoomYell(howl, 0.0f, tw);
			Facing2 s = Speaker();
			s.at = tw->GetPosition();
			Gun::Sfx(yell, &s.at, 0.6f, 0.02f);
			Gun::Sfx(gen::Sound::sx_sh_voice, &s.at, 0.4f, 0.03f);
			Shout(k, t, 0.5f * mult, s);
		});
	}
	logger::info("doomcaller: {} (tier {}{}{})", kShoutName[k], t, free ? ", doomed" : "", again ? ", second flight" : "");
	return true;
}

// ---- the sword (his pick "A, Shadow Edge") ----
float DoomHit(RE::PlayerCharacter* a_p) { auto* f = a_p ? a_p->GetEquippedObject(false) : nullptr; auto* w = f ? f->As<RE::TESObjectWEAP>() : nullptr; return w ? BladeShare(w) : 0.6f; }
// what a shadow's cut catches: the dead within its reach before it, half your hit each
void ShadowCut(const RE::NiPoint3& a_o, const RE::NiPoint3& a_fwd, const RE::NiMatrix3& a_r, float a_share, bool a_twin)
{
	auto* p = RE::PlayerCharacter::GetSingleton();
	int n = 0;
	for (auto* f : NearFoes(a_o + a_fwd * 90.0f, 170.0f, 8)) {
		RE::NiPoint3 to = f->GetPosition() - a_o;
		to.z = 0;
		const float d = to.Length();
		if (d > 60.0f && to.Dot(a_fwd) / d < 0.30f) continue;
		if (auto* w = p->GetEquippedObject(false)) g_lastHit[f->GetFormID()] = w->GetFormID();   // (the sword's kill)
		if (a_twin) NoteShout(f, kTwin);
		Gun::HurtOne(f, a_share);
		Gun::DoomBite(f, a_r, n++ == 0);
		if (!f->IsDead()) Gun::Knock(f, 0.35f);
	}
}
void DoomSwing(bool a_power, int a_t, float)
{
	auto* p = RE::PlayerCharacter::GetSingleton();
	if (g_doom.twin > 0) Gun::DoomTwinSwing(a_power, [half = 0.5f * DoomHit(p) * (a_power ? 1.8f : 1.0f)](const RE::NiPoint3& o, const RE::NiPoint3& f, const RE::NiMatrix3& r) { ShadowCut(o, f, r, half, true); });
	// Black Tide (Dec 24, his pick; Tier II): a low wave of black smoke runs 8 m ahead and takes everything off its feet, half a zombie's health to each, every 5 s
	if (!a_power || a_t < 2) return;
	static auto last = std::chrono::steady_clock::now() - std::chrono::seconds(10);
	const auto now = std::chrono::steady_clock::now();
	if (now - last < std::chrono::milliseconds(5000)) return;
	last = now;
	Gun::DoomTide([struck = std::make_shared<std::unordered_set<RE::FormID>>()](const RE::NiPoint3& o, const RE::NiPoint3& fwd, float a_was, float a_is) {
		auto* p = RE::PlayerCharacter::GetSingleton();
		auto* w = p->GetEquippedObject(false);
		for (auto* f : NearFoes(o + fwd * a_is, 260.0f, 24)) {
			RE::NiPoint3 to = f->GetPosition() - o;
			const float along = to.Dot(fwd), side = to.x * fwd.y - to.y * fwd.x;
			if (along < std::min(20.0f, a_was) || along > a_is + 34.0f || along < a_was - 60.0f || std::abs(side) > 170.0f || std::abs(to.z) > 150.0f || !struck->insert(f->GetFormID()).second) continue;
			if (w) g_lastHit[f->GetFormID()] = w->GetFormID();
			Gun::DoomTideTook(f);
			Gun::HurtOne(f, 0.5f);
			Hurl(f, f->GetPosition() - fwd * 80.0f, 9.0f);
			logger::info("doomcaller: Black Tide takes {} at {:.0f}", f->GetName(), along);
		}
	});
}
// Grasping Dead (Dec 24, his pick; Tier I): the light cut that lands calls a dead hand up round the struck one; it holds it 1.5 s. A boss is only slowed
void DoomGrab(RE::Actor* a_f)
{
	if (!a_f || a_f->IsDead()) return;
	static std::unordered_map<RE::FormID, std::chrono::steady_clock::time_point> held;   // (one just let go is not caught again at once)
	const auto now = std::chrono::steady_clock::now();
	std::erase_if(held, [&](const auto& e) { return now - e.second > std::chrono::milliseconds(3000); });
	if (Director::IsBoss(a_f) || a_f->HasKeywordString("ActorTypeDragon")) { Slow(a_f, 3.0f); return; }
	if (held.size() >= 3 || !held.emplace(a_f->GetFormID(), now).second) return;
	Gun::DoomGrasp(a_f, 1.5f);
	Tasks::Later(0.25f, [h = a_f->GetHandle()] { if (auto q = h.get(); q && !q->IsDead()) Gun::Hold(q.get(), 1.5f); });
	logger::info("doomcaller: Grasping Dead on {}", a_f->GetName());
}
// a kill of the sword's: Rising Voice, and Doom's count
void DoomKill(RE::TESForm* a_src)
{
	if (g_class.load() != coffer::kSpellsword || !a_src || (a_src != SpellswordBlade() && a_src != Slayer())) return;
	int top = -1;
	for (int k = 0; k < kShoutKinds; ++k) if (g_doom.left[k] > 0 && (top < 0 || g_doom.left[k] > g_doom.left[top])) top = k;
	// (the shout you have ready to speak first; that one not cooling, the longest still to come)
	if (auto* p = RE::PlayerCharacter::GetSingleton()) if (auto* pw = p->GetActorRuntimeData().selectedPower) if (const int k = ShoutKindOf(pw->GetFormID()); k >= 0 && g_doom.left[k] > 0) top = k;
	if (top >= 0) g_doom.left[top] = std::max(0.0f, g_doom.left[top] - (Kit::ArmourTier(3) >= 2 ? 3.0f : 2.0f));
	if (a_src == SpellswordBlade() && Kit::TierOfWeapon(a_src) >= 3 && !g_doom.awake && ++g_doom.kills >= 15) {
		g_doom.kills = 0, g_doom.awake = true;
		Gun::DoomAwake(true);
		logger::info("doomcaller: Doom - the sword wakes");
	}
}
// the selected shout's cooldown, for the shout meter (true: it is one of ours)
bool ShoutMeterOf(const RE::TESForm* a_pw, float& a_left, float& a_most)
{
	const int k = a_pw ? ShoutKindOf(a_pw->GetFormID()) : -1;
	if (k < 0) return false;
	a_left = k == kWings && g_doom.wingAgain > 0 ? 0.0f : g_doom.left[k], a_most = std::max(1.0f, g_doom.most[k]);
	return true;
}
void TickDoomcaller(float a_delta)
{
	for (auto& c : g_doom.left) c = std::max(0.0f, c - a_delta);
	g_doom.wingAgain = std::max(0.0f, g_doom.wingAgain - a_delta);
	auto* p = RE::PlayerCharacter::GetSingleton();
	static bool fresh = false;   // (a save come up: its shouts all ready, nothing of them left standing)
	if (const float up = Save::SinceWorldReady(); up < 3.0f) {
		if (!fresh && up > 1.5f) {
			fresh = true;
			g_doom = DoomState{};
			g_shoutOn.clear();
			Gun::DoomReset();
			Gun::NecroFxReset();
			Director::LoseYou(false);
			if (p) if (auto* av = p->AsActorValueOwner(); av->GetActorValue(RE::ActorValue::kInvisibility) == 1.0f) av->SetActorValue(RE::ActorValue::kInvisibility, 0.0f);
		}
		return;
	}
	fresh = false;
	if (g_doom.twin > 0) g_doom.twin = std::max(0.0f, g_doom.twin - a_delta);
	if (g_doom.night > 0 && ((g_doom.night - a_delta) <= 0 || !p || p->IsDead())) NightOff();
	else if (g_doom.night > 0) g_doom.night -= a_delta;
	if (g_class.load() != coffer::kSpellsword) {   // (another class now: nothing of it stays)
		if (g_doom.awake) g_doom.awake = false, Gun::DoomAwake(false);
		g_doom.twin = 0;
		NightOff();
	}
}
