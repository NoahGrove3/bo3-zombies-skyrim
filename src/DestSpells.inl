// (Noah, Dec 11, 00:19-00:40: "Let's work on destruction class now" - his picks) the Battle-mage's six spells, each one spell growing
// Base to Legendary with a new effect at Legendary, cast with Skyrim's own casting and hand art, paid in magicka; the same spell in
// both hands cast together the stronger cast (as the Alchemist's): Fireball (tap) bursts 3 m and sets the dead alight - Legendary a
// burning patch 3 s; Ice Lance (tap) pierces a line and slows - Legendary the slowed freeze solid and the next hit shatters them;
// Chain Lightning (held) arcs to 2 more - Legendary to 4; Arcane Missiles (tap) three seeking missiles - Legendary five, and each
// kill gives a little magicka back; Sunbeam (held) a beam of sunlight through the dead - Legendary it scorches the ground where it
// ends; Void Rift (tap) drags the dead in for 3 s, then implodes - Legendary twice as big, holding them 5 s.
// Every look is Skyrim's own (the effects map's CurseOfAlduin\fx\dest_* names stand for them). Included by Classes.cpp after
// AlchSpells.inl (it shares its marks: the slowed, the patches).

enum DestKind : int { kFireball, kIceLance, kChainLightning, kArcaneMissiles, kSunbeam, kVoidRift, kDestKinds };
constexpr const char* kDestName[kDestKinds] = { "Fireball", "Ice Lance", "Chain Lightning", "Arcane Missiles", "Sunbeam", "Void Rift" };
constexpr bool kDestHeld[kDestKinds] = { false, false, true, false, true, false };

RE::SpellItem* DestSpell(int a_k)
{
	for (int j = 0; j < static_cast<int>(coffer::kSpells.size()); ++j) {
		const auto& s = coffer::kSpells[j];
		if (s.cls == coffer::kDestruction && std::string_view(s.plugin) == gen::kPlugin && std::string_view(s.name) == kDestName[a_k]) return Arcana::Spell(j);
	}
	return nullptr;
}
int DestKindOf(RE::FormID a_spell)
{
	if (!a_spell) return -1;
	for (int k = 0; k < kDestKinds; ++k) if (auto* sp = DestSpell(k); sp && sp->GetFormID() == a_spell) return k;
	return -1;
}
int DestTier(int a_k)
{
	auto* sp = DestSpell(a_k);
	const int i = sp ? Arcana::IndexOf(sp) : -1;
	return i >= 0 ? std::clamp(Arcana::Ups(i), 0, 3) : 0;
}
std::string DestFx(const char* a_part) { return fmt::format("CurseOfAlduin\\fx\\dest_{}.nif", a_part); }
void DestHurt(RE::Actor* a_f, float a_share) { if (a_f && !a_f->IsDead()) Gun::HurtOne(a_f, a_share); }

// the first of the dead along your aim (within 90 units of the line, widening a little with distance)
RE::Actor* DestFirst(const RE::NiPoint3& a_from, const RE::NiPoint3& a_dir, float a_range)
{
	RE::Actor* first = nullptr;
	float best = 1e9f;
	for (auto* f : NearFoes(a_from + a_dir * (a_range * 0.5f), a_range * 0.5f + 100.0f, 32)) {
		RE::NiPoint3 to = Gun::FoeCentre(f) - a_from;
		const float along = to.x * a_dir.x + to.y * a_dir.y + to.z * a_dir.z;
		if (along < 0 || along > a_range) continue;
		if ((to - a_dir * along).Length() > 90.0f + along * 0.04f) continue;
		if (along < best) best = along, first = f;
	}
	return first;
}

// ---- the taps ----
void Fireball(int a_t, float a_mult, float a_reach)
{
	Gun::SlashSpec sl;
	sl.model = "CurseOfAlduin\\fx\\fire_ball.nif", sl.spin = 9.0f, sl.keepRoll = true, sl.shatter = 0.0f;   // (Dec 22, approved: src/MageSpells.inl)
	sl.from = AlchFrom(), sl.dir = AlchDir(3000.0f), sl.keepFrom = true;
	sl.speed = 1500.0f, sl.range = 3000.0f, sl.radius = 45.0f, sl.scale = 1.15f;
	sl.bolt = true, sl.stopOnHit = true, sl.throughWorld = false, sl.damage = 0.0f, sl.share = 0.0f;
	sl.onBurst = [a_t, a_mult, a_reach](const RE::NiPoint3& a_at) {
		const float r = 210.0f * a_reach;
		for (auto* f : NearFoes(a_at, r, 24)) { DestHurt(f, 0.5f * AlchPow(a_t) * a_mult); SetAlight(f, a_t); }
		if (a_t >= 3) {   // (Legendary, his pick: a burning patch on the ground for 3 s)
			g_alchPatches.push_back({ a_at, 0.0f, 3.0f, 0.0f, 170.0f * a_reach, a_t, kFireSalts, a_mult });
		}
		Gun::MageFireBlast(a_at, a_reach, a_t >= 3);   // (after the harm: only those still standing are thrown)
	};
	Gun::Slash(sl);
}
void DestFreeze(RE::Actor* a)   // (Legendary) solid for 2 s: broken by the next blow (Flasks.inl DraugrHit), its ice bursts
{
	Gun::Freeze(a, 2.0f);
	const auto id = a->GetFormID();
	g_frozen[id] = { g_flaskClock + 2.0f, 0 };
	Gun::MageIceTomb(a, 2.0f, [id] { auto it = g_frozen.find(id); return it != g_frozen.end() && it->second.first > g_flaskClock; });
}
void IceLance(int a_t, float a_mult, float a_reach)
{
	Gun::SlashSpec sl;
	sl.model = "CurseOfAlduin\\fx\\ice_lance.nif", sl.spin = 7.0f, sl.keepRoll = true, sl.shatter = 0.0f;   // (Dec 22, approved: src/MageSpells.inl)
	sl.from = AlchFrom(), sl.dir = AlchDir(2400.0f), sl.keepFrom = true;
	// (Noah, Dec 11: "Skyrim's real projectiles", then "Bigger and slower") Skyrim's own ice spear, about half Ice Spike's speed and
	// half again its size, so its flight is seen; it does the piercing, the slow and the shatter
	sl.speed = 1750.0f, sl.range = 2400.0f * a_reach, sl.radius = 60.0f, sl.scale = 1.1f;   // (Dec 22: as the approved clip flies)
	sl.bolt = true, sl.stopOnHit = false, sl.throughWorld = false, sl.damage = 0.0f, sl.share = 0.0f;   // (it pierces the line)
	sl.onHit = [a_t, a_mult, dir = sl.dir](RE::Actor* a, bool) {
		if (!a || a->IsDead()) return;
		Gun::MageIceHit(a, dir);
		// the frozen shatter at its touch; at Legendary, one already slowed freezes solid 2 s - the next hit shatters it
		if (auto it = g_frozen.find(a->GetFormID()); it != g_frozen.end() && it->second.first > g_flaskClock) { Shatter(a, 0, 0); return; }
		const bool slowed = g_slowedUntil.count(a->GetFormID()) && g_slowedUntil[a->GetFormID()] > g_alchClock;
		DestHurt(a, 0.35f * AlchPow(a_t) * a_mult);
		Slow(a, 10.0f);
		if (a_t >= 3 && slowed && !a->IsDead()) DestFreeze(a);
	};
	Gun::Slash(sl);
}
void ArcaneMissiles(int a_t, float a_mult, float a_reach)
{
	// three missiles (five at Legendary), each to one of the nearest of the dead ahead of you, bending to it
	auto* p = RE::PlayerCharacter::GetSingleton();
	if (!p) return;
	const int n = a_t >= 3 ? 5 : 3;
	const RE::NiPoint3 from = AlchFrom(), dir = AlchDir(2500.0f);
	std::vector<std::pair<float, RE::Actor*>> nearby;
	for (auto* f : NearFoes(from + dir * 900.0f, 1600.0f * a_reach, 32)) nearby.push_back({ f->GetPosition().GetDistance(from), f });
	std::sort(nearby.begin(), nearby.end(), [](auto& a, auto& b) { return a.first < b.first; });
	// (Noah, Dec 12: "make them fire in a straight line then split off to home in on enemies because right now they fly off or can't
	// turn fast enough to properly hit a target") all leave the hand together straight along your aim, a tight bundle; 4 m out each
	// breaks off to its own quarry and bends hard onto it
	for (int i = 0; i < n; ++i) {
		RE::Actor* tgt = nearby.empty() ? nullptr : nearby[i % nearby.size()].second;
		// (filmed: five on one line merged into one white blaze) side by side in a short fan of parallel lines, each its own spark
		const float k = static_cast<float>(i) - (n - 1) * 0.5f;
		RE::NiPoint3 side{ dir.y, -dir.x, 0.0f };
		if (side.Length() > 1e-3f) side.Unitize();
		const RE::NiPoint3 at = from + side * (k * 16.0f) + RE::NiPoint3{ 0, 0, (i % 2 ? 7.0f : -7.0f) };
		Gun::SlashSpec sl;
		// (Noah, Dec 21, 23:20, approved as they are) the Arcane serpents: src/MageFx.inl
		sl.model = "CurseOfAlduin\\fx\\arcane_serpent.nif", sl.segs = 14, sl.segGap = 15.0f, sl.phase = static_cast<float>(i) * 2.4f, sl.keepRoll = true, sl.shatter = 0.0f;
		sl.from = at, sl.dir = dir, sl.keepFrom = true;
		sl.speed = 1150.0f, sl.range = 3000.0f, sl.radius = 50.0f, sl.scale = 1.0f;
		sl.turn = 13.0f, sl.seekAfter = 230.0f;
		if (tgt) sl.seek = tgt->GetHandle();
		sl.bolt = true, sl.stopOnHit = true, sl.throughWorld = false, sl.damage = 0.0f, sl.share = 0.0f;
		auto bitten = std::make_shared<bool>(false);
		sl.onBurst = [bitten](const RE::NiPoint3& at) { if (!*bitten) Gun::SerpentBite(at, false); };   // (on a wall, or at the end of its flight; on one of the dead onHit has it)
		sl.onHit = [a_t, a_mult, bitten](RE::Actor* a, bool) {
			*bitten = true;
			if (!a || a->IsDead()) return;
			const RE::NiPoint3 mid = Gun::FoeCentre(a);
			Gun::SerpentBite(mid, true);
			Gun::Knock(a, 0.6f);   // (as the clip: each bite knocks it back)
			DestHurt(a, 0.28f * AlchPow(a_t) * a_mult);
			LayWeak(a, 4.0f);   // (Dec 20, his pick: Arcane Missiles - Weakened 4 s)
			if (a_t >= 3 && a->IsDead())   // (Legendary, his pick: each kill gives a little magicka back)
				if (auto* pp = RE::PlayerCharacter::GetSingleton()) pp->AsActorValueOwner()->RestoreActorValue(RE::ActorValue::kMagicka, 5.0f);
		};
		// (Dec 25, the approved cast: "three flicks of the fingers, a missile off each") each off its own flick, from where the hand is then; Legendary's two
		// more go with the second and the third
		static constexpr float kFlick[3] = { 0.0f, 0.11f, 0.22f };
		const int   fl = n == 3 ? i : (i + 1) / 2;
		const float when = kFlick[fl] + (n > 3 && i > 0 && i % 2 == 0 ? 0.035f : 0.0f);
		auto loose = [sl, hand = g_castHand, off = at - from, lead = n == 3 || i == 0 || i % 2]() mutable {
			const int was = g_castHand;
			g_castHand = hand;
			const RE::NiPoint3 now = AlchFrom();
			g_castHand = was;
			sl.from = now + off;
			if (lead) Gun::SerpentCast(now, sl.dir);
			Gun::Slash(sl);
		};
		if (when <= 0) loose();
		else Tasks::Later(when, loose);
	}
}
void VoidTear(const RE::NiPoint3& a_at, int a_t, float a_mult, float a_reach);
void VoidRift(int a_t, float a_mult, float a_reach)
{
	// a bolt of the void to where you aim; there a rift opens, drags the dead within 4 m in (8 m at Legendary) for 3 s (5 s), then
	// implodes
	Gun::SlashSpec sl;
	sl.model = "CurseOfAlduin\\fx\\rift_shard.nif", sl.spin = 9.0f, sl.keepRoll = true, sl.shatter = 0.0f;   // (Dec 21: a sliver of the void, its edges burning)
	sl.from = AlchFrom(), sl.dir = AlchDir(2000.0f), sl.keepFrom = true;
	// (Dec 11: slower, to be seen; Dec 25, the approved cast: it opens as the hand wrenches it, a third of a second after the reach - so what is farther flies faster)
	sl.speed = std::clamp(Gun::CrosshairPoint(2000.0f).GetDistance(sl.from) / 0.32f, 1000.0f, 3200.0f), sl.range = 2000.0f, sl.radius = 45.0f, sl.scale = 1.0f;
	sl.bolt = true, sl.stopOnHit = true, sl.throughWorld = false, sl.damage = 0.0f, sl.share = 0.0f;
	sl.onBurst = [a_t, a_mult, a_reach](const RE::NiPoint3& a_at) { VoidTear(a_at, a_t, a_mult, a_reach); };
	Gun::Slash(sl);
}
void VoidTear(const RE::NiPoint3& a_at, int a_t, float a_mult, float a_reach)
{
	const bool legend = a_t >= 3;
	const float size = legend ? 2.0f : 1.0f;
	// (Dec 11, filmed: two rifts open at once dragged the same zombie two ways and Havok crashed) one rift at a time - while one is
	// open, another bolt only bursts in the void where it lands
	static auto openUntil = std::chrono::steady_clock::time_point{};
	const auto now = std::chrono::steady_clock::now();
	if (now < openUntil) {
		Gun::RiftFizzle(a_at);
		for (auto* f : NearFoes(a_at, 110.0f, 8)) { DestHurt(f, 0.25f * AlchPow(a_t) * a_mult); LayShadow(f, a_t); }
		return;
	}
	openUntil = now + std::chrono::milliseconds(static_cast<int>((legend ? 5.0f : 3.0f) * 1000.0f) + 300);
	Gun::CycloneSpec cs;
	cs.model = "CurseOfAlduin\\fx\\rift_tear.nif", cs.tear = true;   // (Dec 21, approved: torn reality, black and violet - src/MageFx.inl)
	RE::NiPoint3 foot;
	Gun::GroundUnder(a_at, 260.0f, foot);
	cs.from = foot, cs.fwd = { 0, 1, 0 }, cs.dist = 0.0f, cs.life = legend ? 5.0f : 3.0f;
	cs.share = 0.03f * AlchPow(a_t) * a_mult;
	cs.size = legend ? 1.4f : 1.0f, cs.fec = -1, cs.still = true, cs.pullR = 280.0f * size * a_reach;
	cs.burst = [a_t, a_mult, size, a_reach](const RE::NiPoint3& a_b) {
		for (auto* f : NearFoes(a_b, 220.0f * size * a_reach, 24)) { DestHurt(f, 0.6f * AlchPow(a_t) * a_mult); LayShadow(f, a_t); }   // (Dec 20, his pick: Void Rift lays the Shadowflame 4 s)
		Gun::RiftBlast(a_b, (size > 1.5f ? 1.75f : 1.0f) * a_reach, 240.0f * size * a_reach);   // (after the harm: only those still standing are thrown)
		logger::info("destruction: Void Rift implodes (tier {})", a_t);
	};
	Gun::ElemCyclone(std::move(cs));
}

float g_orbGone[2] = { 9.0f, 9.0f };   // (left, right) seconds since the spell left that hand (DestHands)
// ---- Overcharge: the two spells drawn together before you, thrown as one, and bursting as both (src/MageSpells.inl): each half again as strong, a
// quarter wider
constexpr int kOverEl[kDestKinds] = { 0, 1, -1, 2, -1, 3 };   // (Fireball fire, Ice Lance frost, Arcane Missiles, Void Rift)
void DestOvercharge(int a_a, int a_b)
{
	auto* p = RE::PlayerCharacter::GetSingleton();
	if (!p) return;
	auto* l = p->GetEquippedObject(true);
	const int left = l ? DestKindOf(l->GetFormID()) : a_a, right = left == a_a ? a_b : a_a;
	auto palm = [](bool a_left) { const int was = g_castHand; g_castHand = a_left ? 0 : 1; const RE::NiPoint3 at = AlchFrom(); g_castHand = was; return at; };
	// (Dec 25, the approved cast: "both hands' magic crushed together, wound back, driven out") the two are wound into one between the palms until both
	// hands are driven out, 0.98 s into the clip
	constexpr float kLoose = 0.98f;
	const float     had = std::min(Gun::CastAt(0), Gun::CastAt(1)), gather = std::clamp(kLoose - had, 0.1f, 0.85f);
	Tasks::Later(std::max(0.0f, kLoose - had - gather), [left, right, gather, palm] { Gun::MageOverGather(kOverEl[left], kOverEl[right], gather, palm); });
	Gun::CastGo(0, kCastOver, kLoose, {});
	Gun::CastGo(1, kCastOver, kLoose, [left, right, palm] {
		g_orbGone[0] = g_orbGone[1] = 0;
		const RE::NiPoint3 from = (palm(true) + palm(false)) * 0.5f + Gun::SwingDir() * 6.0f;
		RE::NiPoint3 dir = Gun::CrosshairPoint(3000.0f) - from;
		if (dir.Length() < 60.0f) dir = Gun::SwingDir();
		dir.Unitize();
		auto over = std::make_shared<bool>(false);
		Gun::MageOverFly(kOverEl[left], kOverEl[right], from, dir, 1500.0f, over);
		Gun::SlashSpec sl;
		sl.model = "effects\\fxemptyobject.nif", sl.keepRoll = true, sl.shatter = 0.0f;
		sl.from = from, sl.dir = dir, sl.keepFrom = true;
		sl.speed = 1500.0f, sl.range = 3000.0f, sl.radius = 55.0f, sl.scale = 1.0f;
		sl.bolt = true, sl.stopOnHit = true, sl.throughWorld = false, sl.damage = 0.0f, sl.share = 0.0f;
		sl.onBurst = [left, right, dir, over](const RE::NiPoint3& a_at) {
			if (*over) return;
			*over = true;
			constexpr float r = 262.0f;
			const float     m = Kit::ArmourTier(1) >= 3 ? 1.875f : 1.5f;   // (the Battle-mage Set, Legendary: a quarter harder)
			for (int k : { left, right }) {
				const int t = DestTier(k);
				auto near_ = NearFoes(a_at, r, 24);
				switch (k) {
				case kFireball:
					for (auto* f : near_) { DestHurt(f, 0.5f * AlchPow(t) * m); SetAlight(f, t); }
					if (t >= 3) g_alchPatches.push_back({ a_at, 0.0f, 3.0f, 0.0f, 212.0f, t, kFireSalts, m });
					break;
				case kIceLance:
					for (auto* f : near_) {
						if (auto it = g_frozen.find(f->GetFormID()); it != g_frozen.end() && it->second.first > g_flaskClock) { Shatter(f, 0, 0); continue; }
						const bool slowed = g_slowedUntil.count(f->GetFormID()) && g_slowedUntil[f->GetFormID()] > g_alchClock;
						DestHurt(f, 0.35f * AlchPow(t) * m);
						Slow(f, 10.0f);
						if (t >= 3 && slowed && !f->IsDead()) DestFreeze(f);
					}
					break;
				case kArcaneMissiles: {   // (its missiles' worth, shared among the nearest)
					const int n = t >= 3 ? 5 : 3;
					for (int i = 0; i < n && !near_.empty(); ++i) if (auto* f = near_[i % near_.size()]; !f->IsDead()) DestHurt(f, 0.28f * AlchPow(t) * m), LayWeak(f, 4.0f);
					break;
				}
				case kVoidRift: VoidTear(a_at, t, m, 1.25f); break;
				default: break;
				}
			}
			Gun::MageOverBlast(a_at, dir, kOverEl[left], kOverEl[right], r);
		};
		Gun::Slash(sl);
	});
}
struct DestPending { int kind = -1; float wait = 0; int casts = 0; int other = -1; };
DestPending g_destPending;
int  g_pendingHand = 1;   // (the hand it waits in)
bool g_overcharge = false;   // (the Battle-mage's Overcharge: this loose is one of two fused)
// the hand a spell is in (true: the left)
bool h_left(RE::FormID a_spell, RE::PlayerCharacter* a_p) { auto* l = a_p ? a_p->GetEquippedObject(true) : nullptr; return l && l->GetFormID() == a_spell; }
void DestLoose(int a_k, bool a_dual, bool a_twin = false)
{
	// (Dec 24: Overflow, every third spell free; Twin Cast, a spell gone twice - the second from the same hand a breath behind, for nothing)
	if (!a_twin) {
		auto* pl = RE::PlayerCharacter::GetSingleton();
		if (auto* sp = DestSpell(a_k); pl && sp && Perks::FreeCast()) pl->AsActorValueOwner()->RestoreActorValue(RE::ActorValue::kMagicka, sp->CalculateMagickaCost(pl) * (a_dual ? 2.0f : 1.0f));
		if (Perks::TwinCast()) Tasks::Later(0.18f, [a_k, a_dual, hand = g_castHand] {
			auto* p2 = RE::PlayerCharacter::GetSingleton();
			if (!p2 || p2->IsDead()) return;
			const int was = g_castHand;
			g_castHand = hand, DestLoose(a_k, a_dual, true), g_castHand = was;
		});
	}
	const int   t = DestTier(a_k);
	const float mult = a_dual ? kDualMult : (g_overcharge ? 1.5f : 1.0f), reach = a_dual ? kDualReach : (g_overcharge ? 1.25f : 1.0f);
	switch (a_k) {   // (Dec 15) each cast its own sound
	case kFireball: if (a_twin) Gun::Sfx(gen::Sound::sx_mg_fire_cast, nullptr, 0.9f); Gun::Sfx(gen::Sound::sx_mg_fire_fly, nullptr, 0.6f); break;
	case kIceLance: if (a_twin) Gun::Sfx(gen::Sound::sx_mg_ice_cast, nullptr, 0.9f); break;
	case kArcaneMissiles: break;   // (its own: Gun::SerpentCast)
	case kVoidRift: if (a_twin) Gun::Sfx(gen::Sound::sx_rift_cast, nullptr, 0.9f); break;
	default: break;
	}
	switch (a_k) {
	case kFireball: Fireball(t, mult, reach); break;
	case kIceLance: IceLance(t, mult, reach); break;
	case kArcaneMissiles: ArcaneMissiles(t, mult, reach); break;
	case kVoidRift: VoidRift(t, mult, reach); break;
	default: break;
	}
	logger::info("destruction: {} (tier {}{})", kDestName[a_k], t, a_dual ? ", both hands" : "");
}
// a spell let go: its hand's cast runs on (src/CastPlay.inl), and it leaves the hand on that cast's own beat - as the approved clips (tools/castmove.py)
void DestRelease(int a_k, bool a_dual)
{
	static constexpr float kLeaves[kDestKinds] = { 0.36f, 0.42f, 0.0f, 0.26f, 0.0f, 0.30f };   // (the rift's bolt goes with the reach, and opens at the wrench)
	switch (a_k) {   // (Dec 15) each cast its own sound - a breath before it leaves
	case kFireball: Gun::Sfx(gen::Sound::sx_mg_fire_cast, nullptr, 0.9f); break;
	case kIceLance: Gun::Sfx(gen::Sound::sx_mg_ice_cast, nullptr, 0.9f); break;
	case kVoidRift: Gun::Sfx(gen::Sound::sx_rift_cast, nullptr, 0.9f); break;
	default: break;   // (the missiles': Gun::SerpentCast)
	}
	const int hand = a_dual ? 1 : g_castHand;
	if (a_dual) Gun::CastGo(0, a_k, kLeaves[a_k], {});
	Gun::CastGo(hand, a_k, kLeaves[a_k], [a_k, a_dual, hand] {
		const int was = g_castHand;
		g_castHand = hand;
		if (a_dual) g_orbGone[0] = g_orbGone[1] = 0;
		else g_orbGone[hand] = 0;   // (the orb leaves with it: DestHands)
		DestLoose(a_k, a_dual);
		g_castHand = was;
	});
}
bool DestCast(RE::FormID a_spell)
{
	const int k = DestKindOf(a_spell);
	if (k < 0) return false;
	AlchHandFor(a_spell);
	if (kDestHeld[k]) return true;   // (the held ones: TickDestSpells, while they're held)
	auto* p = RE::PlayerCharacter::GetSingleton();
	auto* sp = DestSpell(k);
	const bool both = p && sp && p->GetEquippedObject(true) == sp && p->GetEquippedObject(false) == sp;
	// (Noah, Dec 12: the Battle-mage's signature, his pick "Overcharge" - built Dec 15) two different tap spells, one in each hand, cast
	// together: they fuse - both loose at once, each half again as strong and a quarter wider, in one flare of both
	auto* oh = p ? p->GetEquippedObject(h_left(a_spell, p) ? false : true) : nullptr;
	const int ok2 = oh ? DestKindOf(oh->GetFormID()) : -1;
	if (!both && ok2 >= 0 && ok2 != k && !kDestHeld[ok2]) {
		if (g_destPending.kind == ok2 && g_destPending.wait > 0 && g_destPending.other < 0) { g_destPending.other = k; g_destPending.wait = 0.0f; return true; }
		Gun::CastKeep(g_castHand, 0.42f), g_pendingHand = g_castHand;
		g_destPending = { k, 0.35f, 1, -1 };   // (Dec 22, his game: a fifth of a second was too tight to let both go together)
		return true;
	}
	if (!both) { DestRelease(k, false); return true; }
	Gun::CastKeep(g_castHand, 0.22f), g_pendingHand = g_castHand;
	if (g_destPending.kind == k && g_destPending.wait > 0) { ++g_destPending.casts; return true; }
	g_destPending = { k, 0.15f, 1 };
	return true;
}

// ---- the held ones ----
std::vector<std::pair<RE::ActorHandle, int>> g_chainOn;
void ChainBolt(int a_t, float a_mult, float a_reach)
{
	// Skyrim's own Lightning Bolt from your hand into the first of the dead along your aim, arcing on to 2 more (4 at Legendary)
	const RE::NiPoint3 from = AlchFrom(), dir = AlchDir(2600.0f);
	RE::Actor* first = DestFirst(from, dir, 2600.0f);
	g_chainOn.clear();   // (who it runs through, drawn every frame: Gun::MageChain)
	if (!first) return;
	g_chainOn.push_back({ first->GetHandle(), -1 });
	DestHurt(first, 0.3f * AlchPow(a_t) * a_mult);
	const int hops = a_t >= 3 ? 4 : 2;
	std::vector<RE::Actor*> hit{ first };
	RE::Actor* at = first;
	for (int n = 0; n < hops; ++n) {
		RE::Actor* next = nullptr;
		float nearest = 1e9f;
		for (auto* f : NearFoes(at->GetPosition(), 450.0f * a_reach, 12)) {
			if (std::find(hit.begin(), hit.end(), f) != hit.end()) continue;
			if (const float d = f->GetPosition().GetDistance(at->GetPosition()); d < nearest) nearest = d, next = f;
		}
		if (!next) break;
		const float delay = 0.06f * static_cast<float>(n + 1);
		g_chainOn.push_back({ next->GetHandle(), static_cast<int>(std::find(hit.begin(), hit.end(), at) - hit.begin()) });
		Tasks::Later(delay, [h = next->GetHandle(), a_t, a_mult]() { if (auto a = h.get(); a && !a->IsDead()) DestHurt(a.get(), 0.2f * AlchPow(a_t) * a_mult); });
		hit.push_back(next);
		at = next;
	}
}
void DestHeld(float a_delta)
{
	auto* p = RE::PlayerCharacter::GetSingleton();
	if (!p || !p->Is3DLoaded() || p->IsDead()) { Gun::MageChainOff(); return; }
	int pouring[2] = { -1, -1 };
	for (int h = 0; h < 2; ++h) {
		auto* c = p->GetMagicCaster(h == 0 ? RE::MagicSystem::CastingSource::kLeftHand : RE::MagicSystem::CastingSource::kRightHand);
		if (!c || !c->currentSpell || c->state.get() != RE::MagicCaster::State::kCasting) continue;
		const int k = DestKindOf(c->currentSpell->GetFormID());
		if (k >= 0 && kDestHeld[k] && Gun::CastPours(h, k)) pouring[h] = k;   // (from the clip's own beat: the claw shut on it, the palm come down)
	}
	auto hands = [&](int k) { return (pouring[0] == k ? 1 : 0) + (pouring[1] == k ? 1 : 0); };
	{   // (Overflow) a held spell counts once each time it is let go of and held again; a free one gives back what it pours
		static bool held = false, free = false;
		const int k = pouring[1] >= 0 ? pouring[1] : pouring[0];
		if (k >= 0 && !held) held = true, free = Perks::FreeCast();
		else if (k < 0) held = free = false;
		if (free) for (int h : pouring) if (auto* sp = h >= 0 ? DestSpell(h) : nullptr) p->AsActorValueOwner()->RestoreActorValue(RE::ActorValue::kMagicka, sp->CalculateMagickaCost(p) * a_delta);
	}
	// Chain Lightning: a bolt every 0.35 s while held
	static float chain = 0;
	// (Dec 15: the held spells' repeating pulse gone - "instead of the same one sound looped": their beams' own hum, BeamHum)
	if (const int n = hands(kChainLightning); n && (chain -= a_delta) <= 0) {
		g_castHand = pouring[1] == kChainLightning ? 1 : 0;   // (from the hand that holds it)
		chain = 0.35f;
		ChainBolt(DestTier(kChainLightning), n == 2 ? kDualMult : 1.0f, n == 2 ? kDualReach : 1.0f);
	} else if (!n) chain = 0;
	// (Dec 11, filmed: neither Sparks' nor Lightning Bolt's beam showed when poured) the lightning from the hand laid every frame as
	// the shock beam - to the first of the dead along your aim, or to where you aim
	// (Dec 22, approved: a bolt struck afresh twenty times a second, the struck wrapped in it, jumping on - src/MageSpells.inl)
	if (hands(kChainLightning)) {
		g_castHand = pouring[1] == kChainLightning ? 1 : 0;
		const RE::NiPoint3 from = AlchFrom();
		std::erase_if(g_chainOn, [](auto& c) { auto a = c.first.get(); return c.second < 0 && (!a || !a->Is3DLoaded()); });
		RE::NiPointer<RE::Actor> first = g_chainOn.empty() ? nullptr : g_chainOn[0].first.get();
		if (!first) g_chainOn.clear();
		Gun::MageChain(from, first ? Gun::FoeCentre(first.get()) : Gun::CrosshairPoint(2600.0f), g_chainOn, a_delta);
	} else Gun::MageChainOff(), g_chainOn.clear();
	// Sunbeam: sunlight flown from the hand in a fast unbroken stream, burning all along it; at Legendary its end scorches the ground
	static float sunHurt = 0, scorch = 0;
	static bool sunOn = false;
	// (Noah, Dec 12, 14:17: "Make it gradually grow to its full beam size then fade coming back to the hand so it's not so sudden when
	// casting and stopping casting it") the beam's reach grows from the palm to its full length over 0.35 s; let go, it draws back into
	// the palm over 0.3 s. (Filmed: Skyrim's own beam took no change of its reach once poured) so the beam is laid by us the whole time,
	// pieces of its tube from the palm (WonderProps SunBeamLay); the spell's own beam reaches only a hand's breadth (tools/gen_esp.py)
	static float sunLen = 0;
	static RE::NiPoint3 sunEnd{}, sunFrom{};
	static float sunHit = 0;
	if (const int n = hands(kSunbeam); n) {
		g_castHand = pouring[1] == kSunbeam ? 1 : 0;
		const int t = DestTier(kSunbeam);
		const float mult = n == 2 ? kDualMult : 1.0f, reach = n == 2 ? kDualReach : 1.0f;
		const RE::NiPoint3 from = AlchFrom();
		const RE::NiPoint3 aim = Gun::CrosshairPoint(2500.0f * reach);
		RE::NiPoint3 dir = aim - from;
		const float full = std::max(1.0f, dir.Length());
		dir.Unitize();
		if (!sunOn) sunLen = 0;
		sunLen = std::min(full, sunLen + full * a_delta / 0.30f);
		const RE::NiPoint3 to = from + dir * sunLen;
		sunEnd = to;
		sunFrom = from;
		sunHit = std::max(0.0f, sunHit - a_delta);
		Gun::MageSun(from, to, sunLen / full, sunHit > 0, a_delta);   // (Dec 22, approved: src/MageSpells.inl)
		sunOn = true;
		if ((sunHurt -= a_delta) <= 0) {
			sunHurt = 0.1f;
			const auto struck = Gun::LineHurt(from, to, 22.0f * reach, 0.04f * AlchPow(t) * mult);   // (40% of a zombie's health a second)
			for (auto* f : struck) LayBurn(f);   // (Dec 20, his pick: the Sunbeam burns - Burning 4 s)
			if (!struck.empty()) {
				sunHit = 0.2f;
				static std::unordered_map<RE::FormID, float> seared;
				for (auto* f : struck) if (auto& u = seared[f->GetFormID()]; u < g_alchClock) u = g_alchClock + 1.6f, Gun::MageSunSear(f);
			}
		}
		// (Dec 22, his game: while the beam still grew its end was at your feet, and the ground burned there)
		if (t >= 3 && sunLen > 0.97f * full && (scorch -= a_delta) <= 0) {   // (Legendary, his pick: it scorches the ground where it ends)
			scorch = 0.5f;
			Gun::MageSunScorch(to, 1.45f * reach);
			g_alchPatches.push_back({ to, 0.0f, 2.0f, 0.0f, 120.0f * reach, t, kFireSalts, mult });
		}
	} else {
		if (sunOn) sunOn = false, sunLen = 0, Gun::MageSunOff(sunFrom, sunEnd);
	}
}

// (once) each spell's cast sounds and hand light Skyrim's own: Firebolt's, Ice Spike's, Lightning Bolt's, Firebolt's (the missiles),
// Sun Fire's (Dawnguard), Frostbite's (the rift)
void DestPatch()
{
	static bool done = false;
	if (done || !DestSpell(0)) return;
	done = true;
	constexpr RE::FormID kSrc[kDestKinds] = { 0x00012FD0, 0x0002B96C, 0x0002DD29, 0x00012FD0, 0x00012FD0, 0x0002B96B };
	for (int k = 0; k < kDestKinds; ++k) {
		auto* sp = DestSpell(k);
		auto* me = sp && !sp->effects.empty() && sp->effects[0] ? sp->effects[0]->baseEffect : nullptr;
		auto* src = RE::TESForm::LookupByID<RE::SpellItem>(kSrc[k]);
		auto* sm = src && !src->effects.empty() && src->effects[0] ? src->effects[0]->baseEffect : nullptr;
		if (!me || !sm) continue;
		// (Dec 22: Skyrim's own sounds only as it gathers in the hand; leaving it, each spell has its own)
		me->effectSounds.clear();
		for (auto& e : sm->effectSounds) if (e.id == RE::MagicSystem::SoundID::kDrawSheatheLPM || e.id == RE::MagicSystem::SoundID::kCharge || e.id == RE::MagicSystem::SoundID::kReadyLoop) me->effectSounds.push_back(e);
		me->data.castingSoundLevel = sm->data.castingSoundLevel;
	}
	logger::info("destruction: the six spells' casts sound as Skyrim's own");
}

// (Noah, Dec 11: "Remove from Battle-mages") a Battle-mage who learned the old Destruction ladders' spells loses them: only the six stay
void DestRetire(float a_delta)
{
	static float check = 0;
	if ((check -= a_delta) > 0) return;
	check = 5.0f;
	auto* p = RE::PlayerCharacter::GetSingleton();
	if (!p || !p->Is3DLoaded()) return;
	// (Noah, Dec 15, his pick "Remove them all": the old conjure spells out of the Necromancer's hands until its six undead are built -
	// tonight's crash was one of their conjured wolves) every spell of a ladder no class offers any more is taken back
	if (Get() == coffer::kSummoner) {
		int m = 0;
		for (int j = 0; j < static_cast<int>(coffer::kSpells.size()); ++j) {
			const auto& s = coffer::kSpells[j];
			if (s.cls != coffer::kSummoner || Kit::LadderLive(static_cast<int>(s.cls), s.ladderLabel)) continue;
			if (auto* sp = Arcana::Spell(j); sp && p->HasSpell(sp)) { p->RemoveSpell(sp); ++m; }
		}
		if (m) logger::info("necromancer: {} of the old conjure spells taken back", m);
		return;
	}
	if (Get() != coffer::kDestruction) return;
	int n = 0;
	for (int j = 0; j < static_cast<int>(coffer::kSpells.size()); ++j) {
		const auto& s = coffer::kSpells[j];
		if (s.cls != coffer::kDestruction) continue;
		bool mine = false;
		for (const char* nm : kDestName) mine = mine || (std::string_view(s.ladderLabel) == nm && std::string_view(s.plugin) == gen::kPlugin);
		if (mine) continue;
		if (auto* sp = Arcana::Spell(j); sp && p->HasSpell(sp)) { p->RemoveSpell(sp); ++n; }
	}
	if (n) logger::info("destruction: {} of the old Destruction spells taken from the Battle-mage (only the six stay)", n);
}

// (Noah, Dec 22, 18:57: "a calmer orb of energy or elements around and in the hands ... match the animations I have in my mod") each spell's
// orb, cupped in the palm (tools/magehands.py, its "Orb" node): at rest it is calm; it swells as the cast charges or is held, leaves with
// the spell at the throw, and gathers again. It hangs on the hand itself, so it goes wherever the casting animations take it.
void DestHands(float a_delta)
{
	static float size[2] = { 1.0f, 1.0f };
	auto* p = RE::PlayerCharacter::GetSingleton();
	if (!p || !p->Is3DLoaded()) return;
	for (int h = 0; h < 2; ++h) {
		g_orbGone[h] += a_delta;
		auto* eq = p->GetEquippedObject(h == 0);
		if (!eq || DestKindOf(eq->GetFormID()) < 0) { size[h] = 0.2f; continue; }
		auto*       c = p->GetMagicCaster(h == 0 ? RE::MagicSystem::CastingSource::kLeftHand : RE::MagicSystem::CastingSource::kRightHand);
		const bool  busy = c && c->state.get() != RE::MagicCaster::State::kNone;
		const float want = g_orbGone[h] < 0.12f ? 0.12f : busy ? 1.45f : 1.0f, rate = g_orbGone[h] < 0.12f ? 30.0f : g_orbGone[h] < 1.2f ? 3.2f : 5.0f;
		size[h] += (want - size[h]) * std::min(1.0f, a_delta * rate);
		for (bool first : { false, true }) {
			auto* root = p->Get3D(first);
			auto* node = root ? root->GetObjectByName(h == 0 ? "NPC L MagicNode [LMag]" : "NPC R MagicNode [RMag]") : nullptr;
			if (auto* orb = node ? node->GetObjectByName("Orb") : nullptr) orb->local.scale = size[h];
		}
	}
}

// the lance growing out long through the hand as it is drawn back, its point on what you aim at, until it is thrown (Dec 25, the approved cast)
void DestLance()
{
	for (int h = 0; h < 2; ++h) {
		float t = 0;
		bool  loose = false;
		const bool on = Gun::CastWind(h, kCastLance, t, loose) && t > 0.12f && t < 0.42f;
		if (!on) { Gun::MageLanceOff(h); continue; }
		const int was = g_castHand;
		g_castHand = h;
		const float x = std::clamp((t - 0.12f) / 0.24f, 0.0f, 1.0f);
		Gun::MageLanceDrawn(h, AlchFrom(), AlchDir(2400.0f), x * x * (3 - 2 * x), t);
		g_castHand = was;
	}
}

void TickDestSpells(float a_delta)
{
	DestLance();
	DestPatch();
	DestRetire(a_delta);
	DestHands(a_delta);
	if (g_destPending.kind >= 0 && (g_destPending.wait -= a_delta) <= 0) {
		const int k = g_destPending.kind, o = g_destPending.other;
		const bool dual = g_destPending.casts >= 2;
		g_destPending = {};
		if (o >= 0) {   // (Overcharge: the two fused)
			DestOvercharge(k, o);
			Hud::Banner("OVERCHARGE", 1.0f);
			logger::info("destruction: Overcharge - {} and {} fused", kDestName[k], kDestName[o]);
		} else g_castHand = g_pendingHand, DestRelease(k, dual);
	}
	DestHeld(a_delta);
}
