// (Noah, Dec 9, 23:16: "For the alchemist kit I think I want to have the sickle as the class weapon that can be upgraded and 6 new
// alchemist style hand spells. The sickle and the spells should be able to be wielded on left or right hand." - the flasks removed)
// His picks (23:47): each cast its own way - Nightshade Spray held (a poison stream), Fire Salts a tap (a thrown burning splash),
// Frost Salts held (a freezing mist that slows), Void Salts a tap (a bolt arcing on to the dead nearby), Deathbell Cloud a tap (a
// lobbed cloud that lingers 4 s and weakens: they take more damage), Vampire Dust held (drains life to you); each one spell growing
// Base to Legendary with a new layer at Legendary; Skyrim's own spell hands (tools/gen_esp.py: each casting hand's art Skyrim's own);
// the same spell in both hands cast together stronger; paid in magicka (Arcana sets the cost), no cooldowns.
//
// The spells only play Skyrim's cast (a held one pours Skyrim's own spray - harmless, tools/gen_esp.py alchstream_*); what they do is
// here. Every look is Skyrim's own (the effects map's CurseOfAlduin\fx\alch_* names stand for them).

enum AlchKind : int { kNightshade, kFireSalts, kFrostSalts, kVoidSalts, kDeathbell, kVampireDust, kAlchKinds };
constexpr const char* kAlchKey[kAlchKinds] = { "nightshade", "firesalts", "frostsalts", "voidsalts", "deathbell", "vampiredust" };
// (Noah, Dec 18, 18:20-18:40: "I need Alchemist to be more like of a melee support class. It's like a rogue." - the six spells removed
// from the Alchemist; in their places, slot for slot (the saves' places and the cities that open them kept), six blade poisons cast onto
// the sickle: Bleed, Weakness, Fire oil, Drain, Paralysis, Frenzy. The old spells' code below stays unreached.)
enum PoisonKind : int { kBleed = kNightshade, kWeakness = kFireSalts, kFireOil = kFrostSalts, kDrain = kVoidSalts, kParalysis = kDeathbell, kFrenzy = kVampireDust };
constexpr const char* kAlchName[kAlchKinds] = { "Bleed", "Weakness", "Fire Oil", "Drain", "Paralysis", "Frenzy" };
constexpr const char* kPoisonKey[kAlchKinds] = { "bleed", "weakness", "fireoil", "drain", "paralysis", "frenzy" };
constexpr bool kAlchHeld[kAlchKinds] = { false, false, false, false, false, false };

float g_alchClock = 0;
// which of the six a spell is (-1: none of them)
RE::SpellItem* AlchSpell(int a_k)
{
	for (int j = 0; j < static_cast<int>(coffer::kSpells.size()); ++j)
		if (coffer::kSpells[j].cls == coffer::kAlchemist && std::string_view(coffer::kSpells[j].name) == kAlchName[a_k]) return Arcana::Spell(j);
	return nullptr;
}
int AlchKindOf(RE::FormID a_spell)
{
	if (!a_spell) return -1;
	for (int k = 0; k < kAlchKinds; ++k) if (auto* sp = AlchSpell(k); sp && sp->GetFormID() == a_spell) return k;
	return -1;
}
// its tier (0 Base .. 3 Legendary): its own level
int AlchTier(int a_k)
{
	auto* sp = AlchSpell(a_k);
	const int i = sp ? Arcana::IndexOf(sp) : -1;
	return i >= 0 ? std::clamp(Arcana::Ups(i), 0, 3) : 0;
}
// how hard it lands: the one damage curve (TierPace: the night its tier opens) and the night's power, a quarter more each tier
float AlchPow(int a_t) { return TierPace(a_t) * (0.7f + 0.3f * Arcana::Power()) * (1.0f + 0.25f * static_cast<float>(std::clamp(a_t, 0, 3))); }
std::string AlchFx(int a_k, const char* a_part) { return fmt::format("CurseOfAlduin\\fx\\alch_{}_{}.nif", kAlchKey[a_k], a_part); }
constexpr float kDualMult = 1.8f, kDualReach = 1.25f;
// (Noah, Dec 10: the set and brews carried over from the flasks - his pick) the Alchemist Set's Tier II and Volatile Tincture: farther
float AlchReach() { return (Kit::ArmourTier(coffer::kAlchemist) >= 2 ? 1.2f : 1.0f) * Perks::FlaskRadiusMult(); }
std::vector<RE::ActorHandle> g_alchStruck;   // (the Set's Tier III: an alchemy kill heals you 2%)
// one of the dead struck by an alchemy spell: an alchemy kill if it falls (the class's quests count it as the flasks' were),
// Catalyst Philter's mark
void Acidburn(RE::Actor* a_f, int a_t);   // (Classes.cpp, the sickle's acid burn)
// (Noah, Dec 12: the Alchemist's signature, his pick "Acid catalyst" - built Dec 15) any of your spells striking one of the dead who
// carries the sickle's acid burn bursts the acid out onto the dead round it (3 m): each burns too, and takes a little; once a second
// for each one burst
void AcidCatalyst(RE::Actor* a_f)
{
	if (!a_f || Get() != coffer::kAlchemist || Gun::DebuffLeft(a_f->GetFormID(), Gun::kDebuffAcid) <= 0.0f) return;
	static std::unordered_map<RE::FormID, std::chrono::steady_clock::time_point> last;
	const auto now = std::chrono::steady_clock::now();
	auto& l = last[a_f->GetFormID()];
	if (now - l < std::chrono::seconds(1)) return;
	l = now;
	if (last.size() > 300) last.clear();
	const RE::NiPoint3 at = Gun::FoeCentre(a_f);
	Gun::QueueFx("CurseOfAlduin\\fx\\acid_ball_burst.nif", at, 0.8f, 0.0f, 0.9f, false);
	Gun::Sfx(gen::Sound::sx_sickle_acidball, &at, 0.7f, 0.2f);
	const int t = std::max(1, Kit::TierOfWeapon(nullptr));
	for (auto* f : NearFoes(a_f->GetPosition(), 300.0f, 12)) {
		if (f == a_f || f->IsDead()) continue;
		Acidburn(f, t);
		Gun::HurtOne(f, 0.08f);
	}
	if (static int said = 0; said++ < 8) logger::info("alchemist: Acid Catalyst - the acid bursts out of {}", a_f->GetName());
}
void AlchHurt(RE::Actor* a_f, float a_share)
{
	if (!a_f || a_f->IsDead()) return;   // (Dec 18: Acid Catalyst replaced by the +10 s signature)
	if (g_flaskMark.size() > 400) g_flaskMark.clear();
	g_flaskMark[a_f->GetFormID()] = std::chrono::steady_clock::now();
	if (g_alchStruck.size() < 64) g_alchStruck.push_back(a_f->GetHandle());
	Gun::HurtOne(a_f, a_share);
}
void AlchArea(const RE::NiPoint3& a_at, float a_r, float a_share)
{
	for (auto* f : NearFoes(a_at, a_r, 24)) AlchHurt(f, a_share);
}   // (both hands together: his pick "Skyrim dual-cast")

// where a cast leaves from and which way it goes: the casting hand (first person: ahead of your eyes) toward the crosshair
// (Noah, Dec 11, 12:07: "The spells are being casted from my players mouth instead of the hand") every spell of ours leaves the hand
// that cast it - its magic node, where Skyrim's own spells leave from (in first person, the first-person hand's)
int g_castHand = 1;   // (0 the left hand, 1 the right: the hand casting now)
void AlchHandFor(RE::FormID a_spell)
{
	auto* p = RE::PlayerCharacter::GetSingleton();
	if (!p) return;
	for (int h : { 1, 0 }) {
		auto* c = p->GetMagicCaster(h == 0 ? RE::MagicSystem::CastingSource::kLeftHand : RE::MagicSystem::CastingSource::kRightHand);
		if (c && c->currentSpell && c->currentSpell->GetFormID() == a_spell) { g_castHand = h; return; }
	}
	auto* r = p->GetEquippedObject(false);
	g_castHand = r && r->GetFormID() == a_spell ? 1 : 0;
}
RE::NiPoint3 AlchFrom()
{
	auto* p = RE::PlayerCharacter::GetSingleton();
	auto* cam = RE::PlayerCamera::GetSingleton();
	const bool first = cam && cam->IsInFirstPerson();
	if (auto* root = p ? p->Get3D(first) : nullptr) {
		if (auto* node = root->GetObjectByName(g_castHand == 0 ? "NPC L MagicNode [LMag]" : "NPC R MagicNode [RMag]")) return Gun::LeadOn(first ? Gun::ViewmodelToWorld(node->world.translate) : node->world.translate);   // (Dec 12: where the palm shows)
	}
	return Gun::SwingFrom();
}
RE::NiPoint3 AlchDir(float a_range)
{
	RE::NiPoint3 d = Gun::CrosshairPoint(a_range) - AlchFrom();
	if (d.Length() < 50.0f) d = Gun::SwingDir();
	if (d.Length() > 1e-3f) d.Unitize();
	return d;
}
// the dead inside a cone ahead of you (the held streams)
std::vector<RE::Actor*> AlchCone(float a_range, float a_halfDeg)
{
	const RE::NiPoint3 from = AlchFrom(), dir = AlchDir(a_range);
	const float cosHalf = std::cos(a_halfDeg * 0.0174533f);
	std::vector<RE::Actor*> out;
	for (auto* f : NearFoes(from + dir * (a_range * 0.5f), a_range * 0.5f + 120.0f, 24)) {
		RE::NiPoint3 to = Gun::FoeCentre(f) - from;
		const float d = to.Length();
		if (d > a_range + 60.0f) continue;
		if (d > 80.0f) {
			to.Unitize();
			if (to.x * dir.x + to.y * dir.y + to.z * dir.z < cosHalf) continue;
		}
		out.push_back(f);
	}
	return out;
}

// ---- the lasting marks: poisoned (Nightshade), weakened (Deathbell), in the frost (Frost Salts) ----
struct AlchMark { float until = 0; int tier = 0; bool spread = false; };
std::unordered_map<RE::FormID, AlchMark> g_poisoned, g_weakened;
std::unordered_map<RE::FormID, std::pair<float, float>> g_frostTime;   // (seconds in the mist, last seen)
std::unordered_map<RE::FormID, float> g_slowedUntil;
constexpr float kPoisonSecs = 4.0f, kWeakSecs = 5.0f, kWeakTaken = 1.35f;

void Poison(RE::Actor* a_f, int a_t, float a_mult = 1.0f)
{
	if (!a_f || a_f->IsDead()) return;
	auto& m = g_poisoned[a_f->GetFormID()];
	// the poison: 6% of one of the dead a second for 4 s, renewed by the stream, never stacked
	if (m.until < g_alchClock + 0.5f) Gun::Burn(a_f, WholeHealth() * 0.06f * AlchPow(a_t) * a_mult, kPoisonSecs, 3);
	m.until = g_alchClock + kPoisonSecs + Gun::DebuffExtra(Gun::kDebuffPoison), m.tier = std::max(m.tier, a_t);
	Gun::MarkDebuff(a_f, Gun::kDebuffPoison, kPoisonSecs);
}
void Weaken(RE::Actor* a_f, int a_t)
{
	if (!a_f || a_f->IsDead()) return;
	auto& m = g_weakened[a_f->GetFormID()];
	m.until = g_alchClock + kWeakSecs + Gun::DebuffExtra(Gun::kDebuffWeak), m.tier = std::max(m.tier, a_t);
	Gun::MarkDebuff(a_f, Gun::kDebuffWeak, kWeakSecs);
}
void Slow(RE::Actor* a_f, float a_secs)
{
	if (!a_f || a_f->IsDead()) return;
	auto& until = g_slowedUntil[a_f->GetFormID()];
	Gun::MarkDebuff(a_f, Gun::kDebuffFrost, a_secs);
	if (until <= g_alchClock) {   // (half their speed while the mist is on them, given back a moment after)
		a_f->AsActorValueOwner()->ModActorValue(RE::ACTOR_VALUE_MODIFIER::kTemporary, RE::ActorValue::kSpeedMult, -50.0f);
		const float back = a_secs + Gun::DebuffExtra(Gun::kDebuffFrost);   // (Dec 18: the Alchemist's +10 s)
		Tasks::Later(back, [h = a_f->GetHandle()]() { if (auto a = h.get()) a->AsActorValueOwner()->ModActorValue(RE::ACTOR_VALUE_MODIFIER::kTemporary, RE::ActorValue::kSpeedMult, 50.0f); });
		until = g_alchClock + back;
	}
}

// ---- Fire Salts' burning patches (Legendary: "the splash leaves a burning patch") and Deathbell's clouds ----
struct AlchPool { RE::NiPoint3 at; float t = 0, life = 3.0f, tick = 0, r = 180.0f; int tier = 0; int kind = 0; float mult = 1.0f; };
std::vector<AlchPool> g_alchPatches;
float g_ward = 0, g_wardUntil = 0;   // (Vampire Dust at Legendary: the overflow of its healing held as a ward)

void FireSalts(int a_t, float a_mult, float a_reach)
{
	Gun::SlashSpec sl;
	sl.model = AlchFx(kFireSalts, "bolt");
	sl.from = AlchFrom(), sl.dir = AlchDir(2400.0f), sl.keepFrom = true;
	sl.speed = 1600.0f, sl.range = 2400.0f, sl.radius = 40.0f, sl.scale = 1.0f;
	sl.bolt = true, sl.stopOnHit = true, sl.throughWorld = false;
	sl.damage = 0.0f, sl.share = 0.0f;
	sl.shatterFx = AlchFx(kFireSalts, "burst");
	sl.onBurst = [a_t, a_mult, a_reach](const RE::NiPoint3& a_at) {
		const float r = 220.0f * a_reach;
		Eggs::OnFlask(kFireSalts, a_at);   // (Dec 16: the Alchemist's wonder quest hears its brews)
		Gun::BlastSound("fire", a_at, 0.8f);
		AlchArea(a_at, r, 0.45f * AlchPow(a_t) * a_mult);
		for (auto* f : NearFoes(a_at, r, 20)) SetAlight(f, a_t);
		if (a_t >= 3) {
			Gun::QueueFx(AlchFx(kFireSalts, "patch"), a_at, a_reach, 0.1f, 3.0f, true);
			g_alchPatches.push_back({ a_at, 0.0f, 3.0f, 0.0f, 170.0f * a_reach, a_t, kFireSalts, a_mult });
		}
		logger::info("alchemy: Fire Salts burst (tier {}{})", a_t, a_mult > 1.0f ? ", both hands" : "");
	};
	Gun::Slash(sl);
}
void VoidSalts(int a_t, float a_mult, float a_reach)
{
	// a bolt of void salts straight to the first of the dead along your aim, then arcing on: 2 more (3 from Tier II), twice as far
	// at Legendary (his pick: "the arcs chain twice as far")
	const RE::NiPoint3 from = AlchFrom(), dir = AlchDir(2600.0f);
	RE::Actor* first = nullptr;
	float best = 1e9f;
	for (auto* f : NearFoes(from + dir * 1300.0f, 1400.0f, 32)) {
		RE::NiPoint3 to = Gun::FoeCentre(f) - from;
		const float along = to.x * dir.x + to.y * dir.y + to.z * dir.z;
		if (along < 0 || along > 2600.0f) continue;
		const RE::NiPoint3 off = to - dir * along;
		if (off.Length() > 90.0f + along * 0.04f) continue;
		if (along < best) best = along, first = f;
	}
	const RE::NiPoint3 end = first ? Gun::FoeCentre(first) : Gun::CrosshairPoint(2600.0f);
	// (Dec 10, seen in game: our drawn arc didn't show) the bolt is Skyrim's own Lightning Bolt, cast from your hand at the first, and
	// from each struck one at the next (its own damage a quarter; ours does the rest)
	auto* lb = RE::TESForm::LookupByID<RE::SpellItem>(0x0002DD29);
	auto* pc = RE::PlayerCharacter::GetSingleton();
	auto bolt = [lb, pc](RE::Actor* a_from, RE::Actor* a_to) {
		if (!lb || !a_from) return;
		if (auto* c = a_from->GetMagicCaster(RE::MagicSystem::CastingSource::kInstant)) c->CastSpellImmediate(lb, false, a_to, 0.25f, false, 0.0f, pc);
	};
	bolt(pc, first);
	Gun::QueueFx(AlchFx(kVoidSalts, "hit"), end, a_reach, 0.0f, 0.6f, false);
	Gun::BlastSound("shock", end, 0.7f);
	Eggs::OnFlask(kVoidSalts, end);
	if (!first) return;
	AlchHurt(first, 0.45f * AlchPow(a_t) * a_mult);
	Gun::MarkDebuff(first, Gun::kDebuffShock, 1.5f);
	const int    hops = a_t >= 2 ? 3 : 2;
	const float  reach = (a_t >= 3 ? 900.0f : 450.0f) * a_reach;
	std::vector<RE::Actor*> hit{ first };
	RE::Actor* at = first;
	for (int n = 0; n < hops; ++n) {
		RE::Actor* next = nullptr;
		float nearest = 1e9f;
		for (auto* f : NearFoes(at->GetPosition(), reach, 12)) {
			if (std::find(hit.begin(), hit.end(), f) != hit.end()) continue;
			const float d = f->GetPosition().GetDistance(at->GetPosition());
			if (d < nearest) nearest = d, next = f;
		}
		if (!next) break;
		const float delay = 0.07f * static_cast<float>(n + 1);
		Tasks::Later(delay, [bolt, h0 = at->GetHandle(), h1 = next->GetHandle()]() { auto a0 = h0.get(); auto a1 = h1.get(); if (a0 && a1) bolt(a0.get(), a1.get()); });
		Gun::QueueFx(AlchFx(kVoidSalts, "hit"), Gun::FoeCentre(next), 0.8f * a_reach, delay, 0.6f, false);
		Tasks::Later(delay, [h = next->GetHandle(), a_t, a_mult]() { if (auto a = h.get(); a && !a->IsDead()) { Eggs::OnFlask(kVoidSalts, a->GetPosition()); AlchHurt(a.get(), 0.3f * AlchPow(a_t) * a_mult); Gun::MarkDebuff(a.get(), Gun::kDebuffShock, 1.5f); } });
		hit.push_back(next);
		at = next;
	}
	logger::info("alchemy: Void Salts - {} struck (tier {}{})", hit.size(), a_t, a_mult > 1.0f ? ", both hands" : "");
}
void DeathbellCloud(int a_t, float a_mult, float a_reach)
{
	// lobbed: where it comes down, a cloud of deathbell spores lingers 4 s; the dead in it are weakened (35% more taken) while in it
	// and 3 s after
	// (Dec 10, seen in game: aimed along the view it came down at your feet) it arcs onto where the crosshair lands, 2.5 m to 18 m off
	const RE::NiPoint3 from = AlchFrom();
	RE::NiPoint3 to = Gun::CrosshairPoint(1800.0f);
	RE::NiPoint3 flat = to - from; flat.z = 0;
	float dist = flat.Length();
	if (dist < 250.0f) {   // (looking down at your feet: 2.5 m ahead along your facing)
		RE::NiPoint3 f = Gun::SwingDir(); f.z = 0;
		if (f.Length() < 1e-3f) f = { 0, 1, 0 };
		f.Unitize();
		to = from + f * 250.0f, to.z = from.z - 120.0f, flat = to - from, flat.z = 0, dist = 250.0f;
	}
	constexpr float kGrav = 900.0f;
	const float T = std::clamp(dist / 1100.0f, 0.35f, 1.6f);
	const RE::NiPoint3 vel{ flat.x / T, flat.y / T, ((to.z - from.z) + 0.5f * kGrav * T * T) / T };
	// (Noah, Dec 11, his pick "Our own spore puff": no hand art - a small dark puff of spores leaves the hand as it is thrown)
	Gun::QueueFx(AlchFx(kDeathbell, "handpuff"), from, 1.0f, 0.0f, 0.9f, false);
	Gun::Lob(AlchFx(kDeathbell, "lob"), from, vel, 1.0f, [a_t, a_mult, a_reach](const RE::NiPoint3& a_at) {
		Gun::QueueFx(AlchFx(kDeathbell, "burst"), a_at, a_reach, 0.0f, 1.0f, false);

		Gun::BlastSound("poison", a_at, 0.6f);
		Eggs::OnFlask(kDeathbell, a_at);
		g_alchPatches.push_back({ a_at, 0.0f, 4.0f, 0.0f, 260.0f * a_reach, a_t, kDeathbell, a_mult });
		logger::info("alchemy: Deathbell Cloud set down (tier {}{})", a_t, a_mult > 1.0f ? ", both hands" : "");
	}, 6.0f, kGrav);
}

// a tap of one of them (fire-and-forget): both hands together (the other hand's cast of the same spell within a moment) is the
// stronger cast, once
struct AlchPending { int kind = -1; float wait = 0; int casts = 0; };
AlchPending g_alchPending;
void AlchLoose(int a_k, bool a_dual)
{
	const int   t = AlchTier(a_k);
	const float mult = a_dual ? kDualMult : 1.0f, reach = (a_dual ? kDualReach : 1.0f) * AlchReach();
	switch (a_k) {   // (Dec 15) each cast its own sound
	case kFireSalts: Gun::Sfx(gen::Sound::sx_firesalts_cast, nullptr, 0.8f); break;
	case kVoidSalts: Gun::Sfx(gen::Sound::sx_voidsalts_cast, nullptr, 0.8f); break;
	case kDeathbell: Gun::Sfx(gen::Sound::sx_deathbell_cast, nullptr, 0.8f); break;
	default: break;
	}
	switch (a_k) {
	case kFireSalts: FireSalts(t, mult, reach); break;
	case kVoidSalts: VoidSalts(t, mult, reach); break;
	case kDeathbell: DeathbellCloud(t, mult, reach); break;
	default: break;
	}
}
void CoatSickle(int a_k);   // (below: the blade poisons)
bool AlchCast(RE::FormID a_spell)
{
	const int k = AlchKindOf(a_spell);
	if (k < 0) return false;
	AlchHandFor(a_spell);
	// (Dec 18: the six are blade poisons now; Dec 25, the approved cast) two fingers drawn along the blade: the coat runs up it under them
	Gun::CastGo(g_castHand, kCastSmear, 0.44f, [k] { if (auto* pl = RE::PlayerCharacter::GetSingleton(); pl && pl->Is3DLoaded()) CoatSickle(k); });
	return true;
	if (kAlchHeld[k]) return true;   // (the streams: TickAlchSpells, while they're held)
	auto* p = RE::PlayerCharacter::GetSingleton();
	auto* sp = AlchSpell(k);
	const bool both = p && sp && p->GetEquippedObject(true) == sp && p->GetEquippedObject(false) == sp;
	if (!both) { AlchLoose(k, false); return true; }
	if (g_alchPending.kind == k && g_alchPending.wait > 0) { ++g_alchPending.casts; return true; }   // (the other hand's: one stronger cast)
	g_alchPending = { k, 0.15f, 1 };
	return true;
}

// ---- the held streams: while a hand pours one, its cone is struck every tenth of a second ----
void AlchStreams(float a_delta)
{
	auto* p = RE::PlayerCharacter::GetSingleton();
	if (!p || !p->Is3DLoaded() || p->IsDead()) return;
	int pouring[2] = { -1, -1 };
	for (int h = 0; h < 2; ++h) {
		auto* c = p->GetMagicCaster(h == 0 ? RE::MagicSystem::CastingSource::kLeftHand : RE::MagicSystem::CastingSource::kRightHand);
		if (!c || !c->currentSpell || c->state.get() != RE::MagicCaster::State::kCasting) continue;
		const int k = AlchKindOf(c->currentSpell->GetFormID());
		if (k >= 0 && kAlchHeld[k]) pouring[h] = k;
	}
	// (Dec 10, seen in game: Skyrim's poison spray drew nothing as a stream) Nightshade's stream: fine puffs of Skyrim's own poison spray
	// flown out of the hand one after another, a little spread, faded at the stream's end
	// (Noah, Dec 10: Frost Salts "stronger" - Frostbite's cone showed faint) Frost Salts pours the same way: fine puffs of Skyrim's own
	// frost spray flown one after another
	static float puffs[2] = { 0, 0 };
	for (int pk : { static_cast<int>(kNightshade), static_cast<int>(kFrostSalts) }) {
	float& puff = puffs[pk == kNightshade ? 0 : 1];
	if ((pouring[0] == pk || pouring[1] == pk) && (puff -= a_delta) <= 0) {
		g_castHand = pouring[1] == pk ? 1 : 0;   // (from the hand that pours it)
		puff = pk == kNightshade ? 0.06f : 0.05f;
		static std::mt19937 rr{ 77u };
		std::uniform_real_distribution<float> j(-0.06f, 0.06f);
		Gun::SlashSpec sl;
		sl.model = AlchFx(pk, "spray");
		sl.from = AlchFrom(), sl.keepFrom = true;
		RE::NiPoint3 d = AlchDir(520.0f) + RE::NiPoint3{ j(rr), j(rr), j(rr) * 0.6f };
		d.Unitize();
		sl.dir = d;
		sl.speed = 1100.0f, sl.range = 520.0f * AlchReach(), sl.radius = 1.0f, sl.scale = 1.0f;
		sl.bolt = true, sl.throughWorld = true, sl.damage = 0.0f, sl.share = 0.0f;
		Gun::Slash(sl);
	}
	}
	static float tick = 0;
	if ((tick -= a_delta) > 0) return;
	tick = 0.1f;
	for (int k : { static_cast<int>(kNightshade), static_cast<int>(kFrostSalts), static_cast<int>(kVampireDust) }) {
		const int hands = (pouring[0] == k ? 1 : 0) + (pouring[1] == k ? 1 : 0);
		if (!hands) continue;
		Gun::Sfx(k == kNightshade ? gen::Sound::sx_nightshade : k == kFrostSalts ? gen::Sound::sx_frostsalts : gen::Sound::sx_vampiredust, nullptr, 0.45f, 1.3f);   // (Dec 15) the stream's pulse
		g_castHand = pouring[1] == k ? 1 : 0;
		const bool  dual = hands == 2;
		const int   t = AlchTier(k);
		const float mult = (dual ? kDualMult : 1.0f) * 0.1f, reach = (dual ? kDualReach : 1.0f) * AlchReach();   // (a tenth of a second's worth)
		const auto  foes = AlchCone(520.0f * reach, 20.0f);
		// (Dec 16: the Alchemist's wonder quest hears the streams too - on each one struck, and where the stream meets what you aim at)
		for (auto* f : foes) Eggs::OnFlask(k, f->GetPosition());
		if (foes.empty()) Eggs::OnFlask(k, Gun::CrosshairPoint(520.0f * reach));
		switch (k) {
		case kNightshade:   // a stream of nightshade poison: 30% of one of the dead a second, and the poison after
			for (auto* f : foes) { AlchHurt(f, 0.30f * AlchPow(t) * mult); Poison(f, t, dual ? kDualMult : 1.0f); }
			break;
		case kFrostSalts: { // freezing mist: 18% a second, half their speed; at Legendary 1.5 s in the mist freezes them solid 2 s
			for (auto* f : foes) {
				AlchHurt(f, 0.18f * AlchPow(t) * mult);
				Slow(f, 10.0f);
				auto& ft = g_frostTime[f->GetFormID()];
				ft.first = g_alchClock - ft.second > 0.4f ? 0.1f : ft.first + 0.1f, ft.second = g_alchClock;
				if (t >= 3 && ft.first >= 1.5f) { Gun::Freeze(f, 2.0f); ft.first = -2.0f; }
			}
			break;
		}
		case kVampireDust: {   // drains: 22% a second, and your life back - 6% of your health a second for each it drains (two at most)
			int n = 0;
			for (auto* f : foes) {
				AlchHurt(f, 0.22f * AlchPow(t) * mult);
				Gun::MarkDebuff(f, Gun::kDebuffDrain, 0.6f);
				if (n++ < 2 && (static_cast<int>(g_alchClock * 10.0f) % 4 == 0)) Gun::QueueFx(AlchFx(kVampireDust, "hit"), Gun::FoeCentre(f), 0.6f, 0.0f, 0.6f, false);
			}
			if (n > 0) {
				auto* av = p->AsActorValueOwner();
				const float maxHp = av->GetPermanentActorValue(RE::ActorValue::kHealth);
				const float heal = maxHp * 0.06f * static_cast<float>(std::min(n, 2)) * (dual ? kDualMult : 1.0f) * 0.1f;
				const float missing = std::max(0.0f, maxHp - av->GetActorValue(RE::ActorValue::kHealth));
				av->RestoreActorValue(RE::ActorValue::kHealth, std::min(heal, missing));
				// (Legendary, his pick: "overflow healing becomes a short ward") what your health had no room for, held as a ward 5 s
				if (t >= 3 && heal > missing) {
					g_ward = std::min(g_ward + (heal - missing), maxHp * 0.4f);
					if (g_wardUntil < g_alchClock + 0.5f) {
						if (auto* art = RE::TESDataHandler::GetSingleton()->LookupForm<RE::BGSArtObject>(gen::kAlchWardArt, gen::kPlugin)) p->ApplyArtObject(art, 5.0f);
					}
					g_wardUntil = g_alchClock + 5.0f;
				}
			}
			break;
		}
		default: break;
		}
	}
}

// (once) each spell's cast sounds and hand light Skyrim's own: Frostbite's hiss for the sprays, Firebolt's for the salts and the lob,
// Lightning Bolt's for the void salts
void AlchPatch()
{
	static bool done = false;
	if (done || !AlchSpell(0)) return;
	done = true;
	constexpr RE::FormID kFrostbite = 0x0002B96B, kFirebolt = 0x00012FD0, kLightning = 0x0002DD29;
	constexpr RE::FormID kSrc[kAlchKinds] = { kFrostbite, kFirebolt, kFrostbite, kLightning, kFirebolt, kFrostbite };
	constexpr bool kLight[kAlchKinds] = { false, true, true, false, false, false };   // (seen in game: Lightning Bolt's light made a glowing ball of the hand)
	for (int k = 0; k < kAlchKinds; ++k) {
		auto* sp = AlchSpell(k);
		auto* me = sp && !sp->effects.empty() && sp->effects[0] ? sp->effects[0]->baseEffect : nullptr;
		auto* src = RE::TESForm::LookupByID<RE::SpellItem>(kSrc[k]);
		auto* sm = src && !src->effects.empty() && src->effects[0] ? src->effects[0]->baseEffect : nullptr;
		if (!me || !sm) continue;
		me->effectSounds = sm->effectSounds;
		if (k == kFrostSalts && sm->data.projectileBase) me->data.projectileBase = sm->data.projectileBase;   // (seen in game: Frostbite's own cone, not a faint copy)
		me->data.castingSoundLevel = sm->data.castingSoundLevel;
		if (kLight[k]) me->data.light = sm->data.light;
	}
	logger::info("alchemy: the six spells' casts sound as Skyrim's own");
}

// (Dec 11, the stability pass: the frame rate halved over one night - every spell of ours cast through a modelless carrier left
// its carrier behind, enabled, for good: 169 after a night, saved with the game) the carriers (tools/gen_esp.py castbolt, castheld,
// castflame) taken away once they have flown their moment - and any an older save still holds
void CarrierSweep(float a_delta)
{
	static float every = 0;
	if ((every -= a_delta) > 0) return;
	every = 1.0f;
	auto* p = RE::PlayerCharacter::GetSingleton();
	auto* dh = RE::TESDataHandler::GetSingleton();
	if (!p || !dh || !p->Is3DLoaded()) return;
	static RE::TESForm* carriers[3]{};
	if (!carriers[0]) {
		carriers[0] = dh->LookupForm(0x675, gen::kPlugin), carriers[1] = dh->LookupForm(0x676, gen::kPlugin), carriers[2] = dh->LookupForm(0x908, gen::kPlugin);
	}
	// (a held spell's stream carrier lives as long as the hand pours: left alone while either hand casts)
	bool pouring = false;
	for (auto src : { RE::MagicSystem::CastingSource::kLeftHand, RE::MagicSystem::CastingSource::kRightHand })
		if (auto* c = p->GetMagicCaster(src); c && c->state.get() != RE::MagicCaster::State::kNone) pouring = true;
	int n = 0;
	static std::unordered_map<RE::FormID, float> seen;
	if (seen.size() > 4000) seen.clear();
	std::vector<RE::ObjectRefHandle> gone;
	RE::TES::GetSingleton()->ForEachReferenceInRange(p, 30000.0f, [&](RE::TESObjectREFR* r) {
		if (!r || r->IsMarkedForDeletion()) return RE::BSContainer::ForEachResult::kContinue;
		auto* b = r->GetBaseObject();
		if (b && (b == carriers[0] || (!pouring && (b == carriers[1] || b == carriers[2])))) {
			// (a moment old: a carrier still under way this instant is left to finish - the cast's own animation rides on it; a carrier
			// with no model never moves on, so its own living time stays nought - its age is counted here, from when it was first seen)
			auto [it, fresh] = seen.try_emplace(r->GetFormID(), g_alchClock);
			if (!fresh && g_alchClock - it->second > 0.8f) gone.push_back(r->GetHandle());
		}
		return RE::BSContainer::ForEachResult::kContinue;
	});
	// (Dec 14: his game crashed in Havok a second after "carriers: 1 spent spell carriers taken away" - a projectile disabled and deleted from
	// outside while the physics still held it) a projectile carrier now ends its own flight - the game lets it go itself, its way
	for (auto& h : gone) if (auto r = h.get()) {
		if (auto* pr = r->As<RE::Projectile>()) {
			auto& rd = pr->GetProjectileRuntimeData();
			rd.explosion = nullptr;
			rd.range = std::max(1.0f, rd.distanceMoved);
			if (auto* r3 = pr->Get3D()) r3->SetAppCulled(true);
		} else { r->Disable(); r->SetDelete(true); }
		++n;
	}
	if (n > 0) if (static int said = 0; said++ < 20) logger::info("carriers: {} spent spell carriers taken away", n);
}

void TickPoisons(float a_delta);   // (below, Dec 18)
void TickCoatLook();
void TickAlchSpells(float a_delta)
{
	CarrierSweep(a_delta);
	g_alchClock += a_delta;
	TickPoisons(a_delta);
	TickCoatLook();
	AlchPatch();
	if (g_alchPending.kind >= 0 && (g_alchPending.wait -= a_delta) <= 0) {
		const int k = g_alchPending.kind;
		const bool dual = g_alchPending.casts >= 2;
		g_alchPending = {};
		AlchLoose(k, dual);
	}
	AlchStreams(a_delta);
	// the patches and clouds
	for (auto& c : g_alchPatches) {
		c.t += a_delta;
		if ((c.tick -= a_delta) > 0 || c.t > c.life) continue;
		c.tick = 0.25f;
		for (auto* f : NearFoes(c.at, c.r, 24)) {
			if (c.kind == kFireSalts) { AlchHurt(f, 0.12f * AlchPow(c.tier) * c.mult * 0.25f); SetAlight(f, c.tier); }
			else if (c.kind == kDeathbell) { AlchHurt(f, 0.04f * AlchPow(c.tier) * c.mult * 0.25f); Weaken(f, c.tier); }
		}
		// (Dec 10, seen in game: the gas trap's cloud drew nothing set down) the cloud is puffs of spores breaking over its ground one
		// after another, its whole life
		if (c.kind == kDeathbell) {
			static std::mt19937 rr{ 91u };
			std::uniform_real_distribution<float> u(-1.0f, 1.0f);
			for (int n = 0; n < 1; ++n) {
				const RE::NiPoint3 p = c.at + RE::NiPoint3{ u(rr) * c.r * 0.7f, u(rr) * c.r * 0.7f, 30.0f };
				Gun::QueueFx(AlchFx(kDeathbell, "cloud"), p, 1.0f, 0.12f * n, 1.2f, false);
			}
		}
	}
	std::erase_if(g_alchPatches, [](const AlchPool& c) { return c.t > c.life; });
	// the dead that fall marked: Nightshade's poison jumps on (Legendary), Deathbell's weakened burst into spores (Legendary)
	static float look = 0;
	if ((look -= a_delta) <= 0) {
		look = 0.2f;
		auto fall = [](std::unordered_map<RE::FormID, AlchMark>& a_marks, int a_kind) {
			for (auto it = a_marks.begin(); it != a_marks.end();) {
				auto* a = RE::TESForm::LookupByID<RE::Actor>(it->first);
				const bool gone = !a || a->IsDisabled() || a->IsDeleted();
				if (gone || it->second.until < g_alchClock - 0.3f) { it = a_marks.erase(it); continue; }
				if (a->IsDead()) {
					const int t = it->second.tier;
					const RE::NiPoint3 at = a->GetPosition();
					it = a_marks.erase(it);
					if (t < 3) continue;
					if (a_kind == kNightshade) {   // (his pick: "the poison jumps to neighbours when one dies")
						Gun::QueueFx(AlchFx(kNightshade, "spread"), at + RE::NiPoint3{ 0, 0, 60.0f }, 1.0f, 0.0f, 0.8f, false);
						for (auto* f : NearFoes(at, 300.0f, 6)) if (!f->IsDead()) Poison(f, t);
					} else {   // (his pick: "the weakened burst into spores when they die")
						Gun::QueueFx(AlchFx(kDeathbell, "spores"), at + RE::NiPoint3{ 0, 0, 50.0f }, 1.0f, 0.0f, 1.0f, false);
						AlchArea(at, 220.0f, 0.25f * AlchPow(t));
						for (auto* f : NearFoes(at, 220.0f, 12)) Weaken(f, t);
					}
					continue;
				}
				++it;
			}
		};
		fall(g_poisoned, kNightshade);
		fall(g_weakened, kDeathbell);
		if (g_frostTime.size() > 200) g_frostTime.clear();
		if (g_slowedUntil.size() > 200) std::erase_if(g_slowedUntil, [](const auto& e) { return e.second < g_alchClock; });
	}
	if (g_wardUntil < g_alchClock) g_ward = 0;
	// (the Alchemist Set, Tier III: "each spell kill heals you 2%") a moment after a strike, the struck that fell heal you
	static float heal = 0;
	if ((heal -= a_delta) <= 0) {
		heal = 0.5f;
		int dead = 0;
		for (auto& h : g_alchStruck) if (auto a = h.get(); a && a->IsDead()) ++dead;
		g_alchStruck.clear();
		auto* p = RE::PlayerCharacter::GetSingleton();
		if (dead && p && Kit::ArmourTier(coffer::kAlchemist) >= 3)
			p->AsActorValueOwner()->RestoreActorValue(RE::ActorValue::kHealth, p->AsActorValueOwner()->GetPermanentActorValue(RE::ActorValue::kHealth) * std::min(0.1f, 0.02f * static_cast<float>(dead)));
	}
}


// ======================================================================================================================================
// (Noah, Dec 18, 18:20-18:50) the Alchemist's six blade poisons. His picks: "the debuff spells should last 60 seconds on the weapon before
// it dissipates, and then it goes back to the acid until the spell is reapplied"; "there can only be one debuff applied on the sickle at
// one time"; "Cast it like a spell"; "Magicka, low" (about 30 a coat); "Stronger + new layer at Legendary" ("These"): Bleed - a bleeding one
// that dies sprays blood that bleeds those near; Weakness - the weakened take crits; Fire oil - a burning patch; Drain - healing past full
// becomes a short ward; Paralysis - those near the struck freeze too; Frenzy - the frenzied explode when killed. Each poison's numbers are
// small calls (listed in notes/alchemist_poisons.md for him to overrule).
struct SickleCoat { int k = -1, t = 0; float until = 0, secs = 60.0f; };
SickleCoat g_coat;
float CoatSecs() { return Perks::CoatSecs(60.0f); }   // (Long Coat: 120)
int CoatNow() { return g_coat.k >= 0 && g_coat.until > g_alchClock ? g_coat.k : -1; }
float CoatLeft() { return CoatNow() >= 0 ? (g_coat.until - g_alchClock) / g_coat.secs : 0.0f; }
std::string PoisonFx(int a_k, const char* a_part) { return fmt::format("CurseOfAlduin\\fx\\poison_{}_{}.nif", kPoisonKey[a_k], a_part); }
void CoatSickle(int a_k)
{
	if (a_k < 0 || a_k >= kAlchKinds) return;
	g_coat = { a_k, AlchTier(a_k), g_alchClock + CoatSecs(), CoatSecs() };
	if (auto* pl = RE::PlayerCharacter::GetSingleton()) Eggs::OnFlask(a_k, pl->GetPosition());   // (a coat cast at a brazier feeds it - Craft the Wand)
	// (Dec 21, his pick A) the hand casts it as Skyrim casts on yourself; on the release the coat runs up the blade, guard to tip
	bool sickleLeft = false;
	if (auto* pl = RE::PlayerCharacter::GetSingleton()) {
		for (bool l : { false, true }) if (auto* f = pl->GetEquippedObject(l); f && SwordClass(f) == 2) { sickleLeft = l; break; }
	}
	Movement::CoatSweep(sickleLeft);
	Gun::Sfx(gen::Sound::sx_imp_poison, nullptr, 0.6f, 0.2f);
	Hud::Banner(fmt::format("SICKLE COATED: {}", kAlchName[a_k]), 1.6f);
	logger::info("alchemist: the sickle coated in {} (tier {}) for {:.0f} s", kAlchName[a_k], g_coat.t, g_coat.secs);
}
// the lasting marks the Legendary layers need (a bleeding or frenzied one's fall), and each one's own cooldown for the crowd control
std::unordered_map<RE::FormID, AlchMark> g_bleeding, g_frenzied, g_critWeak;
std::unordered_map<RE::FormID, float>    g_ccNext;
constexpr float kBleedSecs = 5.0f, kParaSecs = 1.5f, kFrenzySecs = 6.0f, kCcGap = 6.0f;
void Bleed(RE::Actor* a_f, int a_t)
{
	if (!a_f || a_f->IsDead()) return;
	Gun::Burn(a_f, WholeHealth() * 0.07f * AlchPow(a_t), kBleedSecs, -1);
	Gun::MarkDebuff(a_f, Gun::kDebuffBleed, kBleedSecs);
	auto& m = g_bleeding[a_f->GetFormID()];
	m.until = g_alchClock + kBleedSecs + Gun::DebuffExtra(Gun::kDebuffBleed), m.tier = std::max(m.tier, a_t);
	Gun::QueueFx(PoisonFx(kBleed, "hit"), Gun::FoeCentre(a_f), 0.7f, 0.0f, 0.6f, false);
}
bool CcReady(RE::Actor* a_f)
{
	auto& n = g_ccNext[a_f->GetFormID()];
	if (n > g_alchClock) return false;
	n = g_alchClock + kCcGap;
	if (g_ccNext.size() > 300) std::erase_if(g_ccNext, [](const auto& e) { return e.second < g_alchClock; });
	return true;
}
void Paralyse(RE::Actor* a_f, int a_t)
{
	if (!a_f || a_f->IsDead() || Director::IsBoss(a_f) || !CcReady(a_f)) return;
	const float secs = kParaSecs + 0.25f * static_cast<float>(a_t);
	Gun::Hold(a_f, secs);
	Gun::MarkDebuff(a_f, Gun::kDebuffParalysis, secs);
	Gun::QueueFx(PoisonFx(kParalysis, "hit"), Gun::FoeCentre(a_f), 0.7f, 0.0f, secs, false);
}
void Enrage(RE::Actor* a_f, int a_t)
{
	if (!a_f || a_f->IsDead() || Director::IsBoss(a_f) || !CcReady(a_f)) return;
	const float secs = kFrenzySecs + 1.0f * static_cast<float>(a_t);
	Director::Frenzy(a_f, secs);
	Gun::MarkDebuff(a_f, Gun::kDebuffFrenzy, secs);
	auto& m = g_frenzied[a_f->GetFormID()];
	m.until = g_alchClock + secs, m.tier = std::max(m.tier, a_t);
	Gun::QueueFx(PoisonFx(kFrenzy, "hit"), Gun::FoeCentre(a_f), 0.7f, 0.0f, 0.8f, false);
}
void DrainHit(RE::Actor* a_f, int a_t)
{
	auto* p = RE::PlayerCharacter::GetSingleton();
	if (!a_f || !p) return;
	Gun::HurtOne(a_f, 0.06f * AlchPow(a_t));
	Gun::MarkDebuff(a_f, Gun::kDebuffDrain, 2.0f);
	Gun::QueueFx(PoisonFx(kDrain, "hit"), Gun::FoeCentre(a_f), 0.7f, 0.0f, 0.7f, false);
	auto* av = p->AsActorValueOwner();
	const float maxHp = av->GetPermanentActorValue(RE::ActorValue::kHealth);
	const float heal = maxHp * (0.02f + 0.005f * static_cast<float>(a_t));
	const float missing = std::max(0.0f, maxHp - av->GetActorValue(RE::ActorValue::kHealth));
	av->RestoreActorValue(RE::ActorValue::kHealth, std::min(heal, missing));
	if (a_t >= 3 && heal > missing) {   // (Legendary: "overflow healing becomes a short ward")
		g_ward = std::min(g_ward + (heal - missing), maxHp * 0.4f);
		if (g_wardUntil < g_alchClock + 0.5f) {
			if (auto* art = RE::TESDataHandler::GetSingleton()->LookupForm<RE::BGSArtObject>(gen::kAlchWardArt, gen::kPlugin)) p->ApplyArtObject(art, 5.0f);
		}
		g_wardUntil = g_alchClock + 5.0f;
	}
}
void PoisonTouch(RE::Actor* a_f, int k, int t);
// the sickle's blow that lands (Hooking Slash, the Acid Ball, the Acid Shockwave): the coat on the blade if there is one, else its acid
void SickleTouch(RE::Actor* a_f, int a_weaponTier)
{
	if (!a_f || a_f->IsDead()) return;
	const int k = CoatNow();
	if (k < 0) { Acidburn(a_f, a_weaponTier); return; }
	Eggs::OnFlask(k, a_f->GetPosition());   // (the Alchemist's wonder quest hears its poisons - Craft the Wand)
	PoisonTouch(a_f, k, g_coat.t);
}
// one of the six blade poisons landing on one of the dead at a tier (the sickle's coat, and the Catalyst Wand's beam - all six at once)
void PoisonTouch(RE::Actor* a_f, int k, int t)
{
	if (!a_f || a_f->IsDead()) return;
	switch (k) {
	case kBleed: Bleed(a_f, t); break;
	case kWeakness:
		Weaken(a_f, t);
		if (t >= 3) g_critWeak[a_f->GetFormID()] = { g_alchClock + kWeakSecs + Gun::DebuffExtra(Gun::kDebuffWeak), t, false };
		Gun::QueueFx(PoisonFx(kWeakness, "hit"), Gun::FoeCentre(a_f), 0.7f, 0.0f, 0.7f, false);
		break;
	case kFireOil: {
		SetAlight(a_f, t);
		static std::unordered_map<RE::FormID, float> patchNext;
		if (t >= 3 && patchNext[a_f->GetFormID()] <= g_alchClock) {   // (Legendary: "leaves a burning patch")
			patchNext[a_f->GetFormID()] = g_alchClock + 2.0f;
			if (patchNext.size() > 200) patchNext.clear();
			const RE::NiPoint3 at = a_f->GetPosition();
			Gun::MageFirePatch(at, 0.8f);   // (Dec 24: the approved burning ground, as wide as it burns)
			g_alchPatches.push_back({ at, 0.0f, 3.0f, 0.0f, 150.0f, t, kFireSalts, 1.0f });
		}
		break;
	}
	case kDrain: DrainHit(a_f, t); break;
	case kParalysis:
		Paralyse(a_f, t);
		if (t >= 3) for (auto* f : NearFoes(a_f->GetPosition(), 200.0f, 6)) if (f != a_f) Paralyse(f, t);   // (Legendary: those near freeze too)
		break;
	case kFrenzy: Enrage(a_f, t); break;
	default: break;
	}
}
// (Weakness at Legendary: "the weakened take crits") a blow on one of them lands half again as hard
float PoisonCritMult(RE::Actor* a_a)
{
	if (!a_a) return 1.0f;
	auto it = g_critWeak.find(a_a->GetFormID());
	return it != g_critWeak.end() && it->second.until > g_alchClock ? 1.5f : 1.0f;
}
// the Legendary falls: a bleeding one sprays blood that bleeds those near; a frenzied one explodes
void TickPoisons(float a_delta)
{
	static float look = 0;
	if ((look -= a_delta) > 0) return;
	look = 0.2f;
	// (Dec 18, his pick "Matching fine particles") a poisoned one wears its poison while it lasts: a few of the poison's own fine particles
	// on its body every 0.4 s (bleeding, weakened, drained, paralysed, frenzied; fire keeps its own burning look)
	static float body = 0;
	if ((body -= 0.2f) <= 0) {
		body = 0.4f;
		static constexpr std::pair<int, int> kOn[] = { { Gun::kDebuffBleed, kBleed }, { Gun::kDebuffWeak, kWeakness }, { Gun::kDebuffDrain, kDrain },
			{ Gun::kDebuffParalysis, kParalysis }, { Gun::kDebuffFrenzy, kFrenzy } };
		if (auto* pl = RE::PlayerCharacter::GetSingleton()) {
			int shown = 0;
			for (auto* f : NearFoes(pl->GetPosition(), 3000.0f, 24)) {
				const std::uint32_t d = Gun::DebuffsOf(f->GetFormID());
				for (const auto& [kind, pk] : kOn) {
					if (!(d & (1u << kind)) || pk >= kAlchKinds) continue;
					Gun::QueueFx(PoisonFx(pk, "body"), Gun::FoeCentre(f), 1.0f, 0.0f, 0.5f, false);
					if (++shown >= 10) break;   // (never more than ten at once)
				}
				if (shown >= 10) break;
			}
		}
	}
	auto fall = [](std::unordered_map<RE::FormID, AlchMark>& a_marks, int a_k) {
		for (auto it = a_marks.begin(); it != a_marks.end();) {
			auto* a = RE::TESForm::LookupByID<RE::Actor>(it->first);
			if (!a || a->IsDisabled() || a->IsDeleted() || it->second.until < g_alchClock - 0.3f) { it = a_marks.erase(it); continue; }
			if (!a->IsDead()) { ++it; continue; }
			const int t = it->second.tier;
			const RE::NiPoint3 at = a->GetPosition();
			it = a_marks.erase(it);
			if (t < 3) continue;
			if (a_k == kBleed) {
				Gun::CoatVeinBurst(a);   // (Dec 24: the old spray reached 40 units and bled the dead 300 off - the approved burst of blood, and its own reach)
				for (auto* f : NearFoes(at, 200.0f, 6)) if (!f->IsDead()) Bleed(f, t);
			} else {
				Gun::CoatRiotBurst(a);   // (Dec 24: the same - the maddened burst as the Riot's do, and as wide)
				AlchArea(at, 180.0f, 0.4f * AlchPow(t));
			}
		}
	};
	fall(g_bleeding, kBleed);
	fall(g_frenzied, kFrenzy);
	if (g_critWeak.size() > 200) std::erase_if(g_critWeak, [](const auto& e) { return e.second.until < g_alchClock; });
	if (g_coat.k >= 0 && g_coat.until <= g_alchClock) {   // (worn off: back to the acid)
		logger::info("alchemist: the {} coat wore off - the sickle's acid again", kAlchName[g_coat.k]);
		g_coat = {};
	}
}

// (Dec 18, his pick "my suggested set": each coat its own colour and particles on the blade - tools/coatfx.py fx/coat_<poison>.nif, real
// Skyrim particle systems born on the sickle's own edge points, so it is hung on the sickle's hand node as the sickle itself is (same frame))
struct CoatLook { std::array<RE::NiPointer<RE::NiAVObject>, 2> obj{}; int k = -1; };
CoatLook g_coatLook;
void TickCoatLook()
{
	auto* p = RE::PlayerCharacter::GetSingleton();
	if (!p) return;
	// (Dec 21, 16:48, his words: a coat "Should change the color of these effects. But keep the same visual effects.") the coat's own
	// blade and particles are no longer hung beside the sickle: its own looks take the coat's colour (src/WeaponFx.cpp); the hand's
	// sweep still lays the coat's sparks along the blade as it is cast
	int  k = CoatNow();
	constexpr bool kOwnLook = false;
	bool left = false, found = false;
	for (bool l : { false, true }) if (auto* f = p->GetEquippedObject(l); f && SwordClass(f) == 2) { left = l, found = true; break; }
	if (!found || !p->AsActorState()->IsWeaponDrawn() || p->IsDead()) k = -1;
	// (round 2) while the hand sweeps the poison on: its particles laid along the blade under the hand, the coat's whole look only at the end
	if (const float sw = Movement::CoatSweepDone(); sw >= 0.0f && k >= 0) {
		static float trail = 0;
		RE::NiPoint3 at;
		if (g_alchClock >= trail && Movement::CoatSweepAt(at)) {
			trail = g_alchClock + 0.035f;
			Gun::QueueFx(PoisonFx(k, "coat"), at, 0.7f, 0.0f, 0.6f, false);
		}
		if (sw < 1.0f) k = -1;
	}
	if (!kOwnLook) k = -1;
	if (k != g_coatLook.k) {
		for (auto& o : g_coatLook.obj) if (o && o->parent) o->parent->DetachChild2(o.get());
		g_coatLook = {};
		g_coatLook.k = k;
		if (k >= 0) for (auto& o : g_coatLook.obj) {
			o = Gun::LoadModel(fmt::format("CurseOfAlduin\\fx\\coat_{}.nif", kPoisonKey[k]));
			if (o) o->name = "CoatLook";   // (src/WeaponFx.cpp hides the sickle's own blade while this one is beside it)
		}
	}
	if (k < 0) return;
	for (int v = 0; v < 2; ++v) {
		auto& o = g_coatLook.obj[v];
		auto* root = p->Get3D(v == 1);
		auto* wn = root ? root->GetObjectByName(left ? "SHIELD" : "WEAPON") : nullptr;
		auto* node = wn ? wn->AsNode() : nullptr;
		if (!o || !node) { if (o && o->parent) o->parent->DetachChild2(o.get()); continue; }
		if (o->parent != node) {
			if (o->parent) o->parent->DetachChild2(o.get());
			node->AttachChild(o.get(), true);
			o->local = RE::NiTransform{};
			RE::NiUpdateData u;
			o->Update(u);
		}
	}
}
