// ================================================================ each class's own moves (Noah, Nov 27 workshop: "Own moves, like the Tablet" -
// a Light, a Heavy and a Special that class alone has, the tiers making them stronger; his picks, Nov 27 final):
//   Summoner     Radiant Strike / Pillar of Dawn / Radiant Orbit             (holy)
//   Destruction  Seeker Motes (tap) / Forking Beam (hold, costs magicka) / Arcane Familiar   (arcane)
//   Alchemist    Hooking Slash (I), Acid Slash (II) / no heavy / Melt (Leg.) (acid - the Herbalist's Sickle; Dec 9 picks)
//   Spellsword   Spellthrust / Spell Pillar / Spell Aegis                     (the spell in the other hand)
// (his picks of Nov 29, from six designs per tier, each in the weapon's own element; Seeker Motes "cast time .75" - one tap every
// 0.75 s, two homing bolts)
// (included in Classes.cpp's unnamed namespace, after the Soulcaller's: it uses its spectral look)
// (Noah, Nov 27 test of 3edd0b7: "it all works from base tier when it should be unlocked as it's fully upgraded" - his pick, "Light I,
// Heavy II, Special III") each move waits for its tier: the base weapon is plain, Tier I adds the Light, Tier II the Heavy, Tier III the
// Special. (The wand's tap is always its Glintstone Bolt - his pick, "Glintstone Bolt from base"; only the Ray and Starfall wait.)
constexpr int kLightTier = 1, kHeavyTier = 2, kSpecialTier = 3;
int MoveTier(const RE::TESForm* a_w) { return std::max(0, Kit::TierOfWeapon(a_w)); }

float MovePw(const RE::TESForm* a_w)
{
	const int t = std::clamp(Kit::TierOfWeapon(a_w), 0, 3);
	return UpgradeMult(t) * (0.7f + 0.3f * Arcana::Power()) * AscDmg(AscOf(a_w));
}
float MoveWhole() { return Director::RoundHealth() * gen::kRounds.hpScale; }
RE::NiPoint3 MoveFwd(RE::PlayerCharacter* a_p)
{
	const float z = a_p->GetAngleZ();
	return { std::sin(z), std::cos(z), 0.0f };
}
int g_moveKills[4]{};          // kills toward each class's Special
constexpr float kAcidBallR = 350.0f;   // (5 m: the acid ball's burst)
constexpr float kAcidWaveR = 350.0f;   // (5 m: the acid shockwave)
int g_acidSlashLook = 0;        // (Noah, Dec 8: made new, his pick from clips) the acid slash's look: 0 the thin hooked cut, 1 the heavy one
float g_familiarT = 0.0f;       // (Arcane Familiar) seconds left with the wisp beside you
struct AegisState { int took = 0; float cool = 0; };
AegisState g_aegis;             // (Spell Aegis) blows the shield has taken, and its rest after it bursts
std::unordered_map<RE::FormID, int> g_reapStacks;   // (Reaping Arc) how many sweeps have caught each one (its burn stacks)

// ---- the Necromancer's scythe (Noah, Dec 13 - his picks: "Do soul but a different tier 3 ability", "Soul-fed blade"; the tiers making sense
// together): Tier I Death Mark - light blows mark the struck (they take more); Tier II Soul Rip - the heavy tears the soul from every marked
// one within 8 m as a shadow wisp that heals you; Legendary Soul-fed Blade - every soul ripped feeds the scythe; at 10 it ignites in shadow
// for 8 s and every hit marks and rips at once. (Small calls, in the workshop: the mark 8 s and +25% taken; a rip a quarter of a zombie's
// health and 3% of your health back.)
constexpr float kMarkSecs = 10.0f, kMarkTaken = 1.25f, kRipR = 560.0f, kRipShare = 0.25f, kRipHeal = 0.03f, kFedSecs = 8.0f;   // (kRipR: 8 m)
constexpr int kFedSouls = 10;
float g_necroClock = 0.0f;
std::unordered_map<RE::FormID, float> g_deathMark;   // (Death Mark) each marked one: until when (g_necroClock)
int g_fedSouls = 0;          // (Soul-fed Blade) souls ripped toward the next ignition
float g_fedT = 0.0f;         // (Soul-fed Blade) seconds of the ignition left
bool Marked(RE::Actor* a_a) { auto it = a_a ? g_deathMark.find(a_a->GetFormID()) : g_deathMark.end(); return it != g_deathMark.end() && it->second > g_necroClock; }
void DeathMark(RE::Actor* a_a)
{
	if (!a_a || a_a->IsDead()) return;
	g_deathMark[a_a->GetFormID()] = g_necroClock + kMarkSecs;
	{ const RE::NiPoint3 at = a_a->GetPosition() + RE::NiPoint3{ 0, 0, 80.0f }; Gun::Sfx(gen::Sound::sx_death_mark, &at, 0.7f, 0.2f); }   // (Dec 15)
	Gun::MarkDebuff(a_a, Gun::kDebuffMark, kMarkSecs);   // (Dec 18: its own emblem, not the weakened)
	// (Dec 13 on film: the Soulcaller's soulpurple lit the whole body bright pink-violet - a glowing figure) a thin dark-violet film with a
	// cold rim, Skyrim's enchantment membrane (tools/gen_esp.py deathmark)
	static auto* mark = RE::TESDataHandler::GetSingleton()->LookupForm<RE::TESEffectShader>(gen::kDeathMarkShader, gen::kPlugin);
	if (mark) a_a->ApplyEffectShader(mark, kMarkSecs);
}
// one marked soul torn out: the blow, the shadow wisp flying to you, your health back - and at Legendary a soul for the blade
void SoulRip(RE::PlayerCharacter* a_p, RE::Actor* a_a, float a_pw, int a_t)
{
	if (!a_p || !a_a) return;
	Eggs::OnSoulRip(a_a);   // (Dec 16: the Ossuary's soul harvest)
	g_deathMark.erase(a_a->GetFormID());
	{ const RE::NiPoint3 at = a_a->GetPosition() + RE::NiPoint3{ 0, 0, 80.0f }; Gun::Sfx(gen::Sound::sx_soul_rip, &at, 0.85f, 0.12f); }   // (Dec 15)
	// (its mark's film taken off with the soul)
	static auto* mark = RE::TESDataHandler::GetSingleton()->LookupForm<RE::TESEffectShader>(gen::kDeathMarkShader, gen::kPlugin);
	if (mark)
		if (auto* pl = RE::ProcessLists::GetSingleton()) pl->ForEachShaderEffect([&](RE::ShaderReferenceEffect* e) {
			if (e && !e->finished && e->effectData == mark && e->target.get().get() == a_a) e->finished = true, e->lifetime = 0.0f;
			return RE::BSContainer::ForEachResult::kContinue;
		});
	const RE::NiPoint3 from = Gun::FoeCentre(a_a);
	Gun::HurtOne(a_a, kRipShare * a_pw);
	Gun::Motes(6, a_a->GetPosition(), 0.35f, 0.8f);   // (fine void motes where the soul left it)
	RE::NiPoint3 to = a_p->GetPosition() + RE::NiPoint3{ 0, 0, 95.0f };
	RE::NiPoint3 d = to - from;
	const float dist = d.Length();
	if (dist > 30.0f) {
		d.Unitize();
		Gun::SlashSpec sl;
		sl.model = "CurseOfAlduin\\fx\\necro_wisp.nif";
		sl.trail = "CurseOfAlduin\\fx\\necro_wisptrail.nif", sl.trailEvery = 26.0f, sl.trailScale = 1.0f;
		sl.from = from, sl.dir = d, sl.keepFrom = true, sl.roll = 0.0f;
		sl.speed = 650.0f, sl.range = std::max(60.0f, dist - 20.0f), sl.radius = 1.0f;   // (Dec 13 on film: at 1100 it was gone in a tenth of a second)
		sl.bolt = true, sl.stopOnHit = false, sl.throughWorld = true;
		sl.scale = 1.0f, sl.damage = 0.0f, sl.share = 0.0f, sl.shatter = 0.0f;
		Gun::Slash(sl);
	}
	if (auto* av = a_p->AsActorValueOwner()) {
		const float maxHp = av->GetPermanentActorValue(RE::ActorValue::kHealth);
		const float missing = std::max(0.0f, maxHp - av->GetActorValue(RE::ActorValue::kHealth));
		av->RestoreActorValue(RE::ActorValue::kHealth, std::min(maxHp * kRipHeal, missing));
	}
	if (a_t >= 3 && g_fedT <= 0.0f && ++g_fedSouls >= kFedSouls) {
		g_fedSouls = 0, g_fedT = kFedSecs;
		Hud::Hint("Soul-fed Blade", 1.5f);
		logger::info("moves: Soul-fed Blade - the scythe ignites for {:.0f} s", kFedSecs);
	}
}

// ---- the Bonelord's Greatblade (Noah, Dec 13 - the Necromancer's wonder; his pick "Every swing": its swings throw bone spikes up from
// the ground ahead, small on the lights, a bigger line on the heavies) spikes of the blade's own bone (tools/bonespike.py) driven up out
// of the ground as the blade comes down, held a moment and drawn back in; each that comes up under one of the dead hurts it and
// throws it up off its feet. (Small calls, listed in the workshop: a light 3 spikes 1.6 m ahead, a quarter of a zombie's health to
// each within 1.2 m of them; a heavy a line of 6 clusters from 1.2 m to 6 m, half a zombie's health to each within 1.4 m of a cluster.)
constexpr float kSpikeLightAt = 110.0f, kSpikeLightR = 85.0f, kSpikeLightShare = 0.25f;
constexpr float kSpikeLineFrom = 85.0f, kSpikeLineTo = 420.0f, kSpikeLineR = 100.0f, kSpikeHeavyShare = 0.5f;
void SpikeCluster(const RE::NiPoint3& a_at, int a_n, float a_scale, float a_spread, std::uint32_t a_seed)
{
	std::uint32_t z = a_seed * 2654435761u + 17u;
	auto rnd = [&z] { z ^= z << 13; z ^= z >> 17; z ^= z << 5; return (z & 0xFFFF) / 65535.0f; };
	for (int i = 0; i < a_n; ++i) {
		const float a = rnd() * 6.2832f, d = a_spread * std::sqrt(rnd());
		const RE::NiPoint3 at = a_at + RE::NiPoint3{ std::cos(a) * d, std::sin(a) * d, 0.0f };
		RE::NiMatrix3 turn;   // (leaning out from the cluster's middle, a little, each its own way round)
		turn.SetEulerAnglesXYZ((rnd() - 0.5f) * 0.55f, (rnd() - 0.5f) * 0.55f, rnd() * 6.2832f);
		Gun::GrowSink("CurseOfAlduin\\fx\\bonespike.nif", at, turn, a_scale * (0.75f + 0.45f * rnd()), 0.12f, 1.1f + 0.2f * rnd(), 75.0f * a_scale);
	}
}
// (Noah, Dec 13, 19:08: "change the scythe and summoner wonder abilities to something that involves shadow or dark purple magic and is
// easier to make" - his pick "Shadow Cleave": heavies fling a big violet crescent of shadow that cuts through a line 10 m; the bone
// spikes above are no longer thrown) the heavy flings it from the blade at the swing's own angle; it passes through every one of the
// dead in its path (half a zombie's health to each, and Shadowburn's 2 s violet burn), leaving a streak of shadow behind it
// (tools/shadowcleave.py). Lights are plain blows.
void GreatbladeSwing(bool a_power)
{
	if (!a_power) return;
	auto* p = RE::PlayerCharacter::GetSingleton();
	if (!p) return;
	Tasks::Later(0.15f, [] {   // (Dec 13 on film: at 0.3 s it left after the blade had landed)
		Gun::SlashSpec sl;
		sl.model = "CurseOfAlduin\\fx\\shadow_cleave.nif";
		// (Noah, Dec 13, 21:12: "a dark purple mist trail") lengths of violet mist the wave's own shape, laid close so they run together
		sl.trail = "CurseOfAlduin\\fx\\shadow_cleave_trail.nif", sl.trailEvery = 14.0f, sl.trailScale = 1.0f;
		sl.dir = Gun::SwingDir();
		// (Noah, Dec 13, 21:10: "looks like ')' flying ... not facing the right way" - his pick "Flat wave, curve forward") the wave flies
		// level, never rolled to the blade's angle; it sets off 2 m out, so its swept-back tips (6.4 m across) never close round the view
		sl.from = Gun::SwingFrom() + sl.dir * 120.0f, sl.keepFrom = true;
		sl.roll = 0.0f, sl.keepRoll = true;   // (Dec 13 on film: turned to the blade's sweep in flight, it stood on end)
		sl.speed = 1500.0f, sl.range = 700.0f, sl.radius = 220.0f;   // (it cuts as wide as it's drawn)
		sl.stopOnHit = false, sl.throughWorld = true, sl.scale = 1.0f;
		// (Dec 13 on film: full size from the first frame, 6.4 m across 2 m out, it swept across the whole view) it leaves the blade a
		// third of its size and swells as it flies (its reach, 220 wide, still takes the dead beside you)
		sl.bolt = false;
		sl.damage = 0.0f, sl.share = 0.5f;
		sl.onHit = [](RE::Actor* a_f, bool) { if (a_f) Shadowburn(a_f, 3); };
		Gun::Slash(sl);
	});
	{ const RE::NiPoint3 at = p->GetPosition() + RE::NiPoint3{ 0, 0, 90.0f }; Gun::Sfx(gen::Sound::sx_shadow_cleave, &at, 0.9f); }   // (Dec 15)
	logger::info("greatblade: Shadow Cleave");
}

// ---- the Spellsword's element: the spell in its other hand (0 fire 1 frost 2 shock 3 sun 4 arcane/blood), its burst and its pillar
int SsEl()
{
	// (Dec 16, the Spellsword polish - "Rapier moves": the six touches) a touch in the other hand gives the moves its element; Gale Touch
	// wears the arcane look (the pale one)
	if (const int k = SwordImbued(); k >= 0) { static constexpr int kEl[kSwordKinds] = { 0, 1, 2, 3, 4, 4 }; return kEl[k]; }
	switch (SpellswordElement()) {
	case coffer::kFrost: return 1;
	case coffer::kShock: return 2;
	case coffer::kSun: return 3;
	case coffer::kBlood: case coffer::kArcane: return 4;
	default: return 0;
	}
}
[[maybe_unused]] int SsBurst(int a_el) { static constexpr int k[5] = { 0, 1, 2, 4, 6 }; return k[std::clamp(a_el, 0, 4)]; }   // (Gun::ElemBurst)
// (Dec 17) the Rapier's spell: does it fly (aimed, cast once), and its element's burst
bool RapierFlies(RE::SpellItem* a_sp)
{
	return a_sp && a_sp->GetDelivery() == RE::MagicSystem::Delivery::kAimed && a_sp->GetCastingType() == RE::MagicSystem::CastingType::kFireAndForget;
}
int RapierBurstEl(int a_el) { static constexpr int k[6] = { 0, 1, 2, 4, 12, 3 }; return k[std::clamp(a_el, 0, 5)]; }   // (Gun::ElemBurst's)
RE::SpellItem* SsSpell()
{
	const int i = Arcana::Hands()[0] >= 0 ? Arcana::Hands()[0] : BladeSpell();
	return i >= 0 ? Arcana::Spell(i) : nullptr;
}
// the element laid on one of the dead: fire burns, frost slows (the spell itself), shock arcs to the next, sun burns, arcane drains
void SsTouch(RE::Actor* a_a, int a_el, float a_pw, bool a_arc)
{
	if (!a_a || a_a->IsDead()) return;
	// (Dec 16) with one of the six touches in the other hand, the moves lay the touch itself (its own debuff, its arcs, its knock-back;
	// the move's own blow does the hurt) - the old casts of the spell at the struck were made for the Coffer's spells
	if (const int k = SwordImbued(); k >= 0) {
		SwordTouch(a_a, k, SwordTier(k), 0.02f * a_pw, a_arc);
		return;
	}
	auto* p = RE::PlayerCharacter::GetSingleton();
	const float whole = MoveWhole();
	switch (a_el) {
	case 0: case 3: Gun::Burn(a_a, whole * 0.04f * a_pw, 3.0f, a_el == 0 ? 0 : -1); break;
	case 1: if (auto* sp = SsSpell(); sp && p) CastFrom(p, sp, a_a); break;
	case 2:
		if (a_arc) {
			for (auto* f : NearFoes(a_a->GetPosition(), 420.0f, 4)) {
				if (f == a_a || f->IsDead()) continue;
				Gun::LightningArc(a_a->GetPosition() + RE::NiPoint3{ 0, 0, 70.0f }, f->GetPosition() + RE::NiPoint3{ 0, 0, 70.0f }, 0.0f);
				Gun::AreaHurt(f->GetPosition(), 40.0f, 0.12f * a_pw, "");
				break;
			}
		}
		break;
	default: if (auto* sp = SsSpell(); sp && p) CastFrom(p, sp, a_a); break;
	}
}

// ---- a blow landed with a class weapon (Light moves that work on contact)
void MovesHit(RE::Actor* a_target, RE::TESForm* a_src, bool a_power)
{
	auto* p = RE::PlayerCharacter::GetSingleton();
	if (!p || !a_target || a_target->IsDead() || !a_src) return;
	const int cls = SwordClass(a_src);
	if (cls < 0 || cls == 1) return;
	// (Noah, Dec 18: "base sickle should be the acid debuff. And then the blade poisons would replace the debuff that the sickle does") every
	// blow the sickle lands, from Base, carries its acid - or the poison coating it
	if (cls == 2) {
		const int t = std::clamp(Kit::TierOfWeapon(a_src), 0, 3);
		SickleTouch(a_target, t);
		if (static int said = 0; said++ < 40) logger::info("moves: sickle blow - {} on {} (tier {})", CoatNow() >= 0 ? kAlchName[CoatNow()] : "acid", a_target->GetName(), t);
		return;
	}
	if (MoveTier(a_src) < kLightTier) return;
	const float pw = MovePw(a_src);
	[[maybe_unused]] const RE::NiPoint3 at = a_target->GetPosition() + RE::NiPoint3{ 0, 0, 70.0f };
	if (cls == 2) {
		const int t = std::clamp(Kit::TierOfWeapon(a_src), 0, 3);
		if (!a_power) {
			// Hooking Slash (Tier I): the blow that lands coats them in acid - its fast burn, renewed by every hit
			SickleTouch(a_target, t);
			if (static int said = 0; said++ < 40) logger::info("moves: Hooking Slash - acid on {} (tier {})", a_target->GetName(), t);
		}
		return;
	}
	if (cls == 0) {
		// Death Mark (Tier I): a light blow that lands marks the struck; while the scythe is Soul-fed (Legendary) every blow marks and rips at once
		const int t = std::clamp(Kit::TierOfWeapon(a_src), 0, 3);
		if (t >= 3 && g_fedT > 0.0f) { DeathMark(a_target); SoulRip(p, a_target, pw, t); return; }
		// (Dec 13 on film: the heavy's own blow killed the marked one before the sweep below came - its soul is torn out as it's struck)
		if (a_power && t >= kHeavyTier && Marked(a_target)) { SoulRip(p, a_target, pw, t); logger::info("moves: Soul Rip on the struck {}", a_target->GetName()); return; }
		if (!a_power) {
			DeathMark(a_target);
			if (static int said = 0; said++ < 40) logger::info("moves: Death Mark on {} (tier {})", a_target->GetName(), t);
		}
		return;
	}
	if (cls == 0 && !a_power) {
		// Radiant Strike: each strike flares with sunlight that sears the dead and blinds them for a moment
		// (Noah, Nov 27: "I want the preview effects in this workshop to be exactly how it shows in game") the preview's own impact,
		// baked (tools/fxbake.py): holy, impact core
		Gun::BakedAt("impact_void", a_target->GetPosition() + RE::NiPoint3{ 0, 0, -10.0f });   // (Noah, Dec 5: dark purple)
		Gun::Burn(a_target, MoveWhole() * 0.035f * pw, 3.0f, -1);
		Gun::Knock(a_target, 0.25f);
	} else if (cls == 3 && !a_power) {
		// Spellthrust: each thrust carries the spell in your other hand - fire burns, frost slows, shock arcs to one more
		// (Dec 17, his picks) the spell beside the blade: a touch lays itself; a spell that flies has flown from the swing (RapierLight);
		// any other bursts on the one cut, in its element; no spell - a plain cut
		const int el = Classes::SpellswordElement();
		auto* sp = Classes::BesideBlade();
		if (el >= 0 && (SwordImbued() >= 0 || (sp && !RapierFlies(sp)))) {
			Gun::ElemBurst(RapierBurstEl(el), Gun::FoeCentre(a_target), 0.35f, 0.0f, 0.4f);
			if (SwordImbued() >= 0) SsTouch(a_target, SsEl(), pw, true);
			else if (auto* pl = RE::PlayerCharacter::GetSingleton()) CastFrom(pl, sp, a_target);
		}
	}
}

// ---- Specials that count kills
// ---- (Noah, Dec 10: the Alchemist's wonder, the Shadowflame Scythe - his picks "Shadowflame", "Two hands, battleaxe swings"; then at
// 15:48: "The abilites for the shadow flame scythe should be the purple fireball on light attack and purple hyper realistic tornado that
// sucks zombies and lasts for 10s roaming towards the nearest zombie. Make sure the tornado can't go through objects" - his picks: the
// tornado on the heavy with a 15 s cooldown, the Reaper's Sweep removed, the fireball bursting in a small area) every blow of its moves
// leaves the Shadowflame burn (2 s, twice the fire's - Shadowburn):
//   Light   a fireball of shadowflame (Skyrim's own fireball, violet) where you look; it bursts on the first it meets, 3 m round
//   Heavy   a tornado of shadowflame (the Cyclone shout's own, violet) that roams 10 s toward the nearest of the dead, dragging them in -
//           never through walls or objects (src/Gun.cpp PathClear); 15 s between tornadoes, a plain heavy blow between
constexpr float kReaperBallR = 210.0f;   // (3 m)
float ReaperPw() { return UpgradeMult(kWonderUps) * (0.7f + 0.3f * Arcana::Power()); }
void ReaperSwing(bool a_power)
{
	auto* p = RE::PlayerCharacter::GetSingleton();
	if (!p) return;
	const float pw = ReaperPw();
	const RE::NiPoint3 me = p->GetPosition();
	if (!a_power) {
		Gun::SlashSpec sl;
		sl.model = "CurseOfAlduin\\fx\\reaper_fireball.nif";
		sl.speed = 1700.0f, sl.range = 2400.0f, sl.radius = 45.0f;
		sl.bolt = true, sl.stopOnHit = true, sl.throughWorld = false;
		sl.from = Gun::SwingFrom();
		sl.from.z = std::max(sl.from.z, me.z + 80.0f);
		sl.dir = Gun::CrosshairPoint(2400.0f) - sl.from;
		if (sl.dir.Length() < 50.0f) sl.dir = Gun::SwingDir();
		if (sl.dir.Length() > 1e-3f) sl.dir.Unitize();
		sl.keepFrom = true, sl.roll = 0.0f, sl.scale = 1.0f;
		sl.damage = 0.0f, sl.share = 0.0f;   // (its burst does the harm)
		sl.shatterFx = "CurseOfAlduin\\fx\\reaper_burst.nif";
		const float share = 0.4f * pw;
		sl.onBurst = [share](const RE::NiPoint3& a_at) {
			const int was = Gun::FecElem(-1);   // (its dead burn down in violet - Shadowburn's - never the fire death's orange)
			Gun::AreaHurt(a_at, kReaperBallR, share, "");
			Gun::FecElem(was);
			for (auto* f : NearFoes(a_at, kReaperBallR, 16)) Shadowburn(f, 3);
		};
		Gun::Slash(sl);
		logger::info("moves: Shadowflame Scythe - a fireball");
		return;
	}
	// (Noah, Dec 10, 17:33: the tornado "looks bad" - his pick "Reaper's rift", its cooldown 5 s) the heavy tears a rift in the air
	// (tools/reaperrift.py): the dead within 10 m dragged into it for 5 s - never through a wall (the cyclones' own pull), burned
	// as they reach it - then it snaps shut in a violet burst, 3 m round it
	static auto last = std::chrono::steady_clock::now() - std::chrono::seconds(60);
	const auto now = std::chrono::steady_clock::now();
	if (now - last < std::chrono::seconds(5)) return;   // (within its 5 s a heavy is a plain heavy blow)
	last = now;
	// (Noah, Dec 10, 17:50: cast from the blade; then 20:07: "Instead of making it the angle of the blade make it vertical and visibly
	// sucking in particles and enemies within 10m of the rift") the blade flings an upright cut of shadowflame; where it stops, 6.5 m
	// out, the air tears open upright, embers streaming into it, the dead within 10 m drawn in
	const RE::NiPoint3 dir = Gun::SwingDir();
	const float roll = -1.5708f;   // (upright)
	const float share = 0.05f * pw, shut = 0.5f * pw;
	Gun::SlashSpec sl;
	sl.model = "CurseOfAlduin\\fx\\reaper_cut.nif";
	sl.from = Gun::SwingFrom(), sl.dir = dir, sl.roll = roll;
	sl.speed = 2400.0f, sl.range = 450.0f, sl.radius = 90.0f, sl.share = 0.15f * pw, sl.throughWorld = true, sl.fec = -1;
	sl.onHit = [](RE::Actor* a_a, bool) { if (a_a) Shadowburn(a_a, 3); };
	sl.onBurst = [dir, share, shut](const RE::NiPoint3& a_at) {
		Gun::CycloneSpec cs;
		cs.model = "CurseOfAlduin\\fx\\reaper_rift.nif";
		cs.from = a_at, cs.fwd = dir, cs.dist = 0.0f, cs.life = 5.0f;
		cs.share = share;   // (each third of a second, to all at its heart)
		cs.size = 0.85f, cs.fec = -1, cs.still = true, cs.pullR = 700.0f;   // (its pull 10 m)
		cs.touch = [](RE::Actor* a_a) { if (a_a && !(Gun::g_riftTest & 4)) Shadowburn(a_a, 3); };
		cs.burst = [shut](const RE::NiPoint3& a_b) {
			const int was = Gun::FecElem(-1);
			// (Noah, Dec 10, 21:23: "a black hole of shadow flame that sucks in all enemies within 10m then explodes with shadow flame")
			// it bursts in shadowflame 4 m round it
			constexpr float kHoleBurst = 280.0f;
			Gun::AreaHurt(a_b, kHoleBurst, shut, "");
			Gun::FecElem(was);
			for (auto* f : NearFoes(a_b, kHoleBurst, 16)) Shadowburn(f, 3);
			Gun::QueueFx("CurseOfAlduin\\fx\\reaper_burst.nif", a_b + RE::NiPoint3{ 0, 0, 170.0f }, 1.25f, 0.0f, 1.5f, false);
			Gun::BlastSound("fireball", a_b, 0.8f);
		};
		Gun::ElemCyclone(std::move(cs));
	};
	Gun::Slash(sl);
	Gun::BlastSound("fireball", me, 0.6f);
	logger::info("moves: Shadowflame Scythe - the Reaper's rift");
}

void MovesKill(RE::Actor* a_dying, RE::TESForm* a_src)
{
	auto* p = RE::PlayerCharacter::GetSingleton();
	if (!p || !a_dying || !a_src) return;
	if (a_src == FlaskItem(6)) { CorpseBurn(a_dying); return; }   // (the Shadowflame Scythe's dead burn down in violet fire)
	const int cls = SwordClass(a_src);
	if (cls < 0) return;
	g_reapStacks.erase(a_dying->GetFormID());
	if (MoveTier(a_src) < kSpecialTier) return;
	const float pw = MovePw(a_src);
	const RE::NiPoint3 at = a_dying->GetPosition();
	if (cls == 2) {
		// (Noah, Dec 9, 21:51: "remove the sickle special attack" - Melt is gone; its Legendary move is the Acid Shockwave, MovesSwing)
	} else if (cls == 1) {
		// Arcane Familiar (his pick, Nov 29): every 25 kills an arcane wisp joins you for 15 s and looses a mote with every tap of yours
		if (g_familiarT <= 0.0f && ++g_moveKills[1] >= 25) {
			g_moveKills[1] = 0, g_familiarT = 15.0f;
			Hud::Hint("Arcane Familiar", 1.5f);
			Gun::BakedAt("impact_arcane", p->GetPosition() + RE::NiPoint3{ 0, 0, 90.0f });
			logger::info("moves: Arcane Familiar - a wisp joins you for 15 s");
		}
	}
	(void)pw;
}

// ---- a swing (hit or miss): the Alchemist's sweep, and each class's Heavy
// ---- (Dec 17, his game, his picks) the Spellbound Rapier and any spell beside it: "the light attack should do the [spell] ... whichever is
// in the left hand. And it should be a normal sword if there's not another spell in the other hand. It should be able to do any spell" -
// his pick "Both, by spell type": a spell that flies (aimed, cast once) flies from the blade on each light swing, paid in its magicka;
// any other (a touch, a stream, a ward, one on yourself) bursts on what the blade cuts. The heavy: his pick "Elemental wave" - a sweeping
// slash throws a wave of the held element in a line ahead.
void RapierLight(RE::PlayerCharacter* a_p)
{
	auto* sp = Classes::BesideBlade();
	if (!sp || SwordKindOf(sp->GetFormID()) >= 0 || !RapierFlies(sp)) return;
	auto* av = a_p->AsActorValueOwner();
	const float cost = sp->CalculateMagickaCost(a_p);
	if (av->GetActorValue(RE::ActorValue::kMagicka) < cost) return;   // (out of magicka: a plain cut)
	auto* mc = a_p->GetMagicCaster(RE::MagicSystem::CastingSource::kRightHand);
	if (!mc) return;
	av->DamageActorValue(RE::ActorValue::kMagicka, cost);
	// (cast from the blade's hand, at the blade's swing - Skyrim's own projectile, its own hit and its own numbers)
	Tasks::Later(0.12f, [sp] {
		auto* pl = RE::PlayerCharacter::GetSingleton();
		if (auto* c = pl ? pl->GetMagicCaster(RE::MagicSystem::CastingSource::kRightHand) : nullptr) c->CastSpellImmediate(sp, false, nullptr, 1.0f, false, 0.0f, pl);
	});
	if (static int said = 0; said++ < 20) logger::info("rapier: {} flown from the blade ({:.0f} magicka)", sp->GetName(), cost);
}
void RapierWave(RE::PlayerCharacter* a_p, float a_pw, int a_t)
{
	auto* sp = Classes::BesideBlade();
	const int el = Classes::SpellswordElement();
	if (el < 0) return;   // (no spell: a plain heavy blow)
	const RE::NiPoint3 me = a_p->GetPosition(), fwd = MoveFwd(a_p);
	const int be = RapierBurstEl(el);
	const float reach = 700.0f + 70.0f * static_cast<float>(a_t);   // (10 m and more each tier)
	const int steps = 7;
	for (int i = 0; i < steps; ++i) {
		const float d = reach * (0.18f + 0.82f * static_cast<float>(i) / static_cast<float>(steps - 1));
		const RE::NiPoint3 at = me + fwd * d + RE::NiPoint3{ 0, 0, 60.0f };
		const float delay = 0.1f + 0.05f * static_cast<float>(i);
		Gun::ElemBurst(be, at, 0.45f + 0.05f * static_cast<float>(i), delay, 0.5f);
		Tasks::Later(delay, [at, a_pw, el, sp] {
			Gun::AreaHurt(at, 120.0f, 0.12f * a_pw, "");
			auto* pl = RE::PlayerCharacter::GetSingleton();
			for (auto* f : NearFoes(at, 130.0f, 6)) {
				if (const int k = SwordImbued(); k >= 0) SwordTouch(f, k, SwordTier(k), 0.02f * a_pw, false);
				else if (sp && pl) CastFrom(pl, sp, f);
				Gun::Knock(f, 0.35f);
			}
			(void)el;
		});
	}
	static constexpr gen::Sound kSnd[kSwordKinds] = { gen::Sound::sx_imp_fire, gen::Sound::sx_imp_frost, gen::Sound::sx_imp_shock,
		gen::Sound::sx_imp_sun, gen::Sound::sx_imp_arcane, gen::Sound::sx_imp_wind };
	const RE::NiPoint3 at = me + fwd * 200.0f;
	Gun::Sfx(kSnd[std::clamp(el, 0, 5)], &at, 0.9f, 0.1f);
	logger::info("rapier: Elemental wave (element {}, tier {})", el, a_t);
}
void MovesSwing(int a_cls, bool a_power, RE::TESForm* a_w)
{
	auto* p = RE::PlayerCharacter::GetSingleton();
	if (!p || !a_w) return;
	const int t = std::clamp(Kit::TierOfWeapon(a_w), 0, 3);
	const float pw = MovePw(a_w);
	const RE::NiPoint3 me = p->GetPosition(), fwd = MoveFwd(p);
	if (a_cls == 3 && !a_power) { if (t >= 1) RapierLight(p); return; }
	if (a_cls == 2 && !a_power) {
		// (the sickle's Hooking Slash works on contact: MovesHit)
		// Acid Ball (Noah, Dec 9, 21:51: "shoot acid balls that explode on impact and give the acid debuff to enemies within 5m of the
		// explosion make this acid ball a 2s cooldown" - his picks: the light attack from Tier II, a glob of liquid acid, a quarter of a
		// zombie's health and the burn) from Tier II a light swing throws a glob of acid straight where you look; it bursts on the first
		// thing it strikes (or at the end of its flight) into a splash and acid mist, hurting all within 5 m and leaving the burn on each.
		// Within its 2 s cooldown a light swing is a plain cut.
		if (t < 2) return;
		static auto last = std::chrono::steady_clock::now() - std::chrono::seconds(10);
		const auto now = std::chrono::steady_clock::now();
		if (now - last < std::chrono::milliseconds(2000)) return;
		last = now;
		Gun::SlashSpec sl;
		sl.model = "CurseOfAlduin\\fx\\acid_glob.nif";
		sl.speed = 1300.0f;         // (about 25 m a second)
		sl.range = 2100.0f;         // (30 m)
		sl.radius = 40.0f;
		sl.bolt = true, sl.stopOnHit = true, sl.throughWorld = false;
		sl.from = Gun::SwingFrom();
		sl.from.z = std::max(sl.from.z, me.z + 80.0f);
		sl.dir = Gun::CrosshairPoint(2100.0f) - sl.from;   // (Noah, Dec 9, 19:47: "fly in the direction the player is looking")
		if (sl.dir.Length() < 50.0f) sl.dir = Gun::SwingDir();
		if (sl.dir.Length() > 1e-3f) sl.dir.Unitize();
		sl.keepFrom = true;
		sl.roll = 0.0f;
		sl.scale = 1.8f;           // (a fist-sized glob: at 1.0 it was too small to see in flight)
		sl.damage = 0.0f, sl.share = 0.0f;   // (the burst does the harm, not the glob's own touch)
		sl.shatterFx = "CurseOfAlduin\\fx\\acid_ball_burst.nif";
		const float share = 0.25f * pw;
		sl.onBurst = [t, share](const RE::NiPoint3& a_at) {
			Gun::Sfx(gen::Sound::sx_sickle_acidball, &a_at, 0.9f);   // (Dec 15)
			Gun::AreaHurt(a_at, kAcidBallR, share, "");
			for (auto* f : NearFoes(a_at, kAcidBallR, 24)) SickleTouch(f, t);
			logger::info("moves: Acid Ball bursts ({:.0f},{:.0f},{:.0f})", a_at.x, a_at.y, a_at.z);
		};
		Gun::Slash(sl);
		return;
	}
	if (!a_power) return;
	// (Noah, Dec 9: "Remove the acid storm so it's just the light attack acid effect from tier 1 then the slash at tier 2 and tier 3 will
	// be the special") the sickle's heavy is a plain heavy blow at every tier
	if (a_cls == 2) {
		// Acid Shockwave (Noah, Dec 9, 21:51: "replace it with a heavy attack ability that creates an acid shockwave with a 5s cooldown" -
		// his picks: at Legendary, 5 m, half a zombie's health and the burn to each) a heavy blow at Legendary sends a ring of acid out
		// 5 m round you; within its 5 s cooldown a heavy is a plain heavy blow
		if (t < 3) return;
		static auto last = std::chrono::steady_clock::now() - std::chrono::seconds(10);
		const auto now = std::chrono::steady_clock::now();
		if (now - last < std::chrono::milliseconds(5000)) return;
		last = now;
		// (the first film: one big cloud on you filled the first-person view and hid the reach) (Dec 11, filmed: the green band read as a
		// flat dome over the bottom of the view - his pick "Fix it") a low ring of fine acid droplets and spray rolling out along the
		// ground to 5 m: three rings of small bursts, the inner first, no band and no gas puffs
		for (int ring = 0; ring < 3; ++ring) {
			const float r = kAcidWaveR * (0.4f + 0.3f * static_cast<float>(ring));
			const int n = 8 + ring * 4;
			for (int k = 0; k < n; ++k) {
				const float a = static_cast<float>(k) * 6.2832f / static_cast<float>(n) + 0.2f * static_cast<float>(ring);
				const RE::NiPoint3 d{ std::sin(a), std::cos(a), 0.0f };
				Gun::QueueFx("CurseOfAlduin\\fx\\acid_shockwave.nif", me + d * r, 1.0f, 0.06f + 0.09f * static_cast<float>(ring), 0.8f, false);
			}
		}
		const float share = 0.5f * pw;
		Tasks::Later(0.12f, [me, t, share] {
			Gun::AreaHurt(me, kAcidWaveR, share, "");
			for (auto* f : NearFoes(me, kAcidWaveR, 24)) { SickleTouch(f, t); Gun::Knock(f, 0.3f); }
		});
		{ const RE::NiPoint3 at = me; Gun::Sfx(gen::Sound::sx_sickle_shockwave, &at, 0.9f); }   // (Dec 15)
		logger::info("moves: Acid Shockwave (tier {})", t);
		return;
	}
	if (t < kHeavyTier) { if (static int said = 0; said++ < 20) logger::info("moves: heavy at tier {} - its heavy waits for Tier II", t); return; }
	if (a_cls == 3) {
		// (Dec 17, his pick "Elemental wave" - in the Spell Pillar's place) a wave of the held element through a line ahead
		RapierWave(p, pw, t);
		return;
	}
	if (a_cls == 0) {
		// Soul Rip (Tier II): the heavy tears the soul from every marked one within 8 m
		if (!a_power || t < kHeavyTier) return;
		// (Dec 13 on film: torn out as the swing began, before the blade had moved) as the blade comes down
		Tasks::Later(0.42f, [pw, t] {
			auto* pl = RE::PlayerCharacter::GetSingleton();
			if (!pl) return;
			int n = 0;
			for (auto* f : NearFoes(pl->GetPosition(), kRipR, 24)) if (f && !f->IsDead() && Marked(f)) { SoulRip(pl, f, pw, t); ++n; }
			logger::info("moves: Soul Rip - {} soul(s) torn out (tier {}, {} toward the Soul-fed Blade)", n, t, g_fedSouls);
		});
		return;
	}
	if (a_cls == 0) {
		// Pillar of Dawn: both heads driven down - a pillar of sunlight pours onto the one ahead (Noah, Nov 27: "the Summoner class is still
		// using the old ... attacks" - the preview's own holy pillar, baked, in place of the old sunbeam)
		RE::NiPoint3 at = me + fwd * 170.0f;
		float best = 1e9f;
		for (auto* f : NearFoes(me + fwd * 150.0f, 280.0f, 12)) {
			const float d = f->GetPosition().GetDistance(me);
			if (d < best) best = d, at = f->GetPosition();
		}
		Gun::BakedAt("pillar_void", at, Gun::kBakedScale * (1.0f + 0.1f * static_cast<float>(t - 2)));
		Gun::BlastSound("lightmassive", at, 0.9f);
		const float r = 280.0f + 40.0f * static_cast<float>(t - 2);
		Tasks::Later(0.35f, [at, r, pw] {
			Gun::AreaHurt(at, r, 0.45f * pw, "");
			for (auto* f : NearFoes(at, r, 20)) { Gun::Burn(f, MoveWhole() * 0.04f * pw, 3.0f, -1); Gun::Knock(f, 0.6f); }
		});
	}
}

// ---- Destruction's wand: a tap looses its Seeker Motes (0.75 s between), a hold channels the Forking Beam (it costs magicka)
// (Starfall: no longer picked)
[[maybe_unused]] void Starfall(RE::PlayerCharacter* a_p, float a_pw)
{
	const RE::NiPoint3 c = a_p->GetPosition() + MoveFwd(a_p) * 650.0f;
	static std::mt19937 rng{ std::random_device{}() };
	std::uniform_real_distribution<float> u(0.0f, 1.0f);
	Hud::Hint("Starfall", 1.5f);
	for (int i = 0; i < 12; ++i) {
		const float an = u(rng) * 6.2832f, rr = std::sqrt(u(rng)) * 320.0f;
		const RE::NiPoint3 at = c + RE::NiPoint3{ std::cos(an) * rr, std::sin(an) * rr, 0.0f };
		Tasks::Later(0.12f * static_cast<float>(i), [at, a_pw] {
			Gun::Lob(ArcModel(1), at + RE::NiPoint3{ 120.0f, -160.0f, 1600.0f }, RE::NiPoint3{ -300.0f, 400.0f, -3600.0f }, 2.2f, [a_pw](const RE::NiPoint3& hit) {
				Gun::BakedAt("impact_arcane", hit, Gun::kBakedScale * 1.6f);
				Gun::BlastSound("shockmass", hit, 0.5f);
				Gun::AreaHurt(hit, 190.0f, 0.35f * a_pw, "");
				for (auto* f : NearFoes(hit, 190.0f, 8)) Gun::Knock(f, 0.4f);
			}, 0.0f, 0.0f);
		});
	}
}
// (Seeker Motes, his pick, Nov 29) a tap looses two small motes of magicka that loop out and each seek a different one of the dead
// (one tap every 0.75 s); the Arcane Familiar, beside you, looses a third
// (Noah, Dec 3: "the carian wand when casting is shooting to the left instead of where my cursor is pointing. The orbs should be
// auto-tracking, so it should look for the nearest enemy every time it's casted, so that the magic bolts are homing. Only on
// enemies that are in combat with you, though. So the night enemies and any enemies in the sky") each cast: the nearest of those
// fighting you, in sight of the tip - the night's dead, anyone whose target you are, a dragon on the wing - nearest first; the
// bolt sets off toward the first and homes on it. With none about, it flies from the tip to the very point under the crosshair
// (before: along the view from your chest - over the shoulder that passed left of the crosshair)
RE::NiPoint3 WandAim(const RE::NiPoint3& a_from, std::vector<RE::Actor*>& a_foes)
{
	a_foes = Gun::FoesNearest(a_from, 3000.0f, 3);
	RE::NiPoint3 d = (a_foes.empty() ? Gun::CrosshairPoint(4000.0f) : Gun::FoeCentre(a_foes[0])) - a_from;
	if (d.Length() < 1.0f) d = Gun::SwingDir();
	d.Unitize();
	if (static int told = 0; told++ < 12)
		logger::info("classes: wand cast {}", a_foes.empty() ? std::string("at the crosshair") : fmt::format("homing on {} ({:.0f} away)", a_foes[0]->GetName(), Gun::FoeCentre(a_foes[0]).GetDistance(a_from)));
	return d;
}
// (its quarry struck at its body - a dragon in the sky stands far from its feet - else the blow where it lands)
void WandStrike(const RE::NiPoint3& a_hit, RE::ActorHandle a_q, float a_r, float a_share)
{
	auto q = a_q.get();
	if (q && !q->IsDead() && Gun::FoeCentre(q.get()).GetDistance(a_hit) < a_r + 120.0f && q->GetPosition().GetDistance(a_hit) > a_r) Gun::HurtOne(q.get(), a_share);
	Gun::AreaHurt(a_hit, a_r, a_share, "");
}
// ---- (Noah, Dec 12: "I want to go over the powers of the carian wand ... the explosions look pretty bad" - his picks: all four
// powers replaced; Base "Magic pebble", Tier I "Moon slash", Tier II "Spectral greatsword but make the cast speed on it 1/s instead of
// every 0.5s since it's stronger", Legendary "Star swarm"; the hits "Tight burst of fine sparks", only as big as the area they hurt)
// Each lands in fine blue sparks and Absorb's small blue impact, only as big as the area it hurts (fxmap carian_burst).
void CarianBurst(const RE::NiPoint3& a_at, float a_r)
{
	// (Noah, Dec 20, the debuff audit - his pick "Carian Wand: Weakened 4 s") every one its starlight strikes is weakened
	for (auto* f : NearFoes(a_at, std::max(a_r, 60.0f), 12)) if (Gun::DebuffLeft(f->GetFormID(), Gun::kDebuffWeak) < 0.5f) LayWeak(f, 4.0f);
	Gun::QueueFx("CurseOfAlduin\\fx\\carian_burst.nif", a_at, a_r / 60.0f, 0.0f, 1.2f, false);   // (fxmap: scale 1 is the pebble's burst, 60 units round)
	Gun::Sfx(gen::Sound::sx_imp_arcane, &a_at, 0.85f, 0.05f);   // (Noah, Dec 15: "there is no sound for projectile impacts")
}
// Base, the Magic pebble (tools/carianpebble.py): one fast, small crystal of starlight loosed straight where you aim - no homing - that
// strikes hard, the first it meets
void MagicPebble(RE::PlayerCharacter* a_p, RE::TESObjectWEAP* a_w)
{
	const RE::NiPoint3 from = WandTip(a_p);
	RE::NiPoint3 dir = Gun::CrosshairPoint(4000.0f) - from;
	if (dir.Length() < 50.0f) dir = Gun::SwingDir();
	dir.Unitize();
	const float share = BladeShare(a_w) * (0.7f + 0.3f * Arcana::Power()) * 1.6f;   // (Dec 14, C5: more)
	Gun::SlashSpec sl;
	sl.model = "CurseOfAlduin\\fx\\carian_pebble.nif";
	sl.from = from, sl.dir = dir, sl.keepFrom = true, sl.roll = 0.0f;
	sl.speed = 3600.0f, sl.range = 4000.0f, sl.radius = 40.0f, sl.scale = 1.0f;
	sl.bolt = true, sl.stopOnHit = true, sl.throughWorld = false, sl.damage = 0.0f, sl.share = 0.0f;
	sl.shatterFx = "CurseOfAlduin\\fx\\carian_nohit.nif";
	sl.onBurst = [share](const RE::NiPoint3& a_at) {
		Gun::AreaHurt(a_at, 60.0f, share, "");
		CarianBurst(a_at, 60.0f);
	};
	Gun::Slash(sl);
	WandKick(0);
	if (auto* snd = ReleaseSound(0x0002DD2A)) Audio::Game(snd->GetFormID(), a_p, 0.8f);
}
void GlintBolt(RE::PlayerCharacter* a_p, RE::TESObjectWEAP* a_w) { MagicPebble(a_p, a_w); }
// (Noah, Dec 12, 19:26: "Keep the carian wand pebble that looks great ... I want to give tier 1-3 for the carian wand different
// abilities that make more sense with a wand weapon" - his picks: Tier I "Ricochet pebble", Tier II "Storm of pebbles", Legendary "Arcane
// ray"; the Moon slash, the Spectral greatsword and the Star swarm are gone - their files only in the repo history)
// Tier I, the Ricochet pebble: the pebble bounces from the one it strikes to the nearest other within 6 m, twice
void PebbleFrom(const RE::NiPoint3& a_from, const RE::NiPoint3& a_dir, RE::Actor* a_seek, float a_share, int a_bounces, std::vector<RE::FormID> a_hit)
{
	Gun::SlashSpec sl;
	sl.model = "CurseOfAlduin\\fx\\carian_pebble.nif";
	sl.from = a_from, sl.dir = a_dir, sl.keepFrom = true, sl.roll = 0.0f;
	// (Noah, Dec 12, 22:09: "It's very hard to see the tier 1 and 2 carian wand projectiles can you make them larger") the Ricochet's and
	// the Storm's pebble larger than the Base pebble (his approved one, unchanged) and a third slower, so the eye can follow it. Filmed: at
	// 1.8x it read as a few white pixels a few metres out; at 3.5x its streak flared into a white laser at the tip. So it leaves the tip at
	// 1.6x and swells as it flies - about 3.5x by 10 m - the same size to the eye near and far
	sl.speed = 2400.0f, sl.range = a_seek ? 900.0f : 4000.0f, sl.radius = 40.0f, sl.scale = 1.6f, sl.farGrow = 1.2f;
	if (a_seek) sl.seek = a_seek->GetHandle(), sl.turn = 12.0f;
	sl.bolt = true, sl.stopOnHit = true, sl.throughWorld = false, sl.damage = 0.0f, sl.share = 0.0f;
	sl.shatterFx = "CurseOfAlduin\\fx\\carian_nohit.nif";
	auto struck = std::make_shared<RE::FormID>(0);
	sl.onHit = [struck](RE::Actor* a_a, bool) { if (a_a) *struck = a_a->GetFormID(); };
	sl.onBurst = [a_share, a_bounces, a_hit, struck](const RE::NiPoint3& a_at) {
		Gun::AreaHurt(a_at, 60.0f, a_share, "");
		CarianBurst(a_at, 60.0f);
		if (a_bounces <= 0 || *struck == 0) return;
		auto hit = a_hit;
		hit.push_back(*struck);
		RE::Actor* next = nullptr;
		float best = 600.0f;
		for (auto* f : NearFoes(a_at, 600.0f, 16)) {
			if (std::find(hit.begin(), hit.end(), f->GetFormID()) != hit.end()) continue;
			const float d = Gun::FoeCentre(f).GetDistance(a_at);
			if (d < best) best = d, next = f;
		}
		if (!next) return;
		RE::NiPoint3 d = Gun::FoeCentre(next) - a_at;
		if (d.Length() < 1.0f) return;
		d.Unitize();
		PebbleFrom(a_at + d * 50.0f, d, next, a_share * 0.85f, a_bounces - 1, hit);
	};
	Gun::Slash(sl);
}
void RicochetPebble(RE::PlayerCharacter* a_p, RE::TESObjectWEAP* a_w)
{
	const RE::NiPoint3 from = WandTip(a_p);
	RE::NiPoint3 dir = Gun::CrosshairPoint(4000.0f) - from;
	if (dir.Length() < 50.0f) dir = Gun::SwingDir();
	dir.Unitize();
	const float share = BladeShare(a_w) * (0.7f + 0.3f * Arcana::Power()) * 1.5f;
	PebbleFrom(from, dir, nullptr, share, 2, {});
	WandKick(0);
	if (auto* snd = ReleaseSound(0x0002DD2A)) Audio::Game(snd->GetFormID(), a_p, 0.8f);
}
// Tier II, the Storm of pebbles: a rapid stream of magic pebbles, four a second while held, each a little lighter, each bouncing once
void PebbleStorm(RE::PlayerCharacter* a_p, RE::TESObjectWEAP* a_w)
{
	const RE::NiPoint3 from = WandTip(a_p);
	RE::NiPoint3 dir = Gun::CrosshairPoint(4000.0f) - from;
	if (dir.Length() < 50.0f) dir = Gun::SwingDir();
	dir.Unitize();
	static int n = 0;
	RE::NiPoint3 side{ dir.y, -dir.x, 0.0f };
	if (side.Length() > 1e-3f) side.Unitize();
	RE::NiPoint3 d = dir + side * (0.025f * static_cast<float>((n++ % 3) - 1));   // (a slight scatter, so the stream reads as a stream)
	d.Unitize();
	const float share = BladeShare(a_w) * (0.7f + 0.3f * Arcana::Power()) * 1.0f;
	PebbleFrom(from, d, nullptr, share, 1, {});
	WandKick(0);
	if (auto* snd = ReleaseSound(0x0002DD2A)) Audio::Game(snd->GetFormID(), a_p, 0.5f);   // (Dec 21: every shot its own, not every other)
}
void WandSpell(RE::PlayerCharacter* a_p, RE::TESObjectWEAP* a_w)
{
	const int t = Kit::TierOfWeapon(a_w);
	if (t >= 3) return;   // (the Legendary ray pours every frame while held: RayTick)
	if (t == 2) PebbleStorm(a_p, a_w);
	else if (t == 1) RicochetPebble(a_p, a_w);
	else MagicPebble(a_p, a_w);
}
// (how long a held wand waits between casts at its tier: the storm four a second, the others twice)
float WandEvery(RE::TESObjectWEAP* a_w) { return Kit::TierOfWeapon(a_w) == 2 ? 0.25f : 0.5f; }
bool WandRays(RE::TESObjectWEAP* a_w) { return Kit::TierOfWeapon(a_w) >= 3; }
// Legendary, the Arcane ray (tools/arcaneray.py): held, a thin steady ray of blue light from the wand's tip to where you aim (the first
// wall, ground or body), burning through every one of the dead along it - growing out of the tip over a moment, drawn back after
struct RayState { bool on = false; float t = 0, hurt = 0, len = 0, back = 0, spark = 0; RE::NiPoint3 dir{ 0, 1, 0 }, lastEnd{}; };
// (Noah, Dec 15: "the beam is also still drawn on and isnt attached to the weapon ... I also want all the visuals in my mod to show up for
// other players" - his pick "Library + real spells") a held cast's carrier swapped for a real beam Skyrim pours itself from the wand's tip
// (tools/beamproj.py) - 0: back to its own carrier
void SetBeamCarrier(std::uint32_t a_mgef, std::uint32_t a_proj)
{
	static std::unordered_map<std::uint32_t, RE::BGSProjectile*> own;
	auto* dh = RE::TESDataHandler::GetSingleton();
	auto* m = dh ? dh->LookupForm<RE::EffectSetting>(a_mgef, gen::kPlugin) : nullptr;
	if (!m) return;
	if (!own.contains(a_mgef)) own[a_mgef] = m->data.projectileBase;
	auto* want = a_proj ? dh->LookupForm<RE::BGSProjectile>(a_proj, gen::kPlugin) : own[a_mgef];
	if (want && m->data.projectileBase != want) {
		m->data.projectileBase = want;
		logger::info("beams: {:03X} now pours {}", a_mgef, a_proj ? "its real beam" : "its own carrier");
	}
}
RayState g_ray;
bool RayPouring() { return g_ray.on; }   // (the crystal's flare held while it pours)
void RayStop()
{
	if (g_ray.on) g_ray.back = g_ray.len;
	g_ray.on = false, g_ray.t = 0, g_ray.len = 0;
}
void RayTick(RE::PlayerCharacter* a_p, RE::TESObjectWEAP* a_w, float a_dt)
{
	const RE::NiPoint3 from = WandTip(a_p);
	if (!a_w) {   // (let go: the ray leaves the tip and runs out to where it last struck - Noah, Dec 15: "reverse the way it currently disappears")
		if (g_ray.back > 0) {
			g_ray.back -= a_dt * std::max(g_ray.back, 400.0f) / 0.25f;
			if (g_ray.back > 8.0f) Gun::ArcaneRayLay(g_ray.lastEnd - g_ray.dir * g_ray.back, g_ray.lastEnd);
			else g_ray.back = 0, Gun::ArcaneRayOff();
		}
		return;
	}
	RE::NiPoint3 to = Gun::CrosshairPoint(2600.0f);
	RE::NiPoint3 d = to - from;
	const float full = d.Length();
	if (full < 20.0f) return;
	d.Unitize();
	if (!g_ray.on) {
		g_ray.on = true, g_ray.back = 0;
		Gun::BlastSound("shockmass", a_p->GetPosition(), 0.4f);
		logger::info("moves: Arcane Ray on - {:.0f} long", full);
	}
	g_ray.t += a_dt;
	g_ray.dir = d;
	g_ray.len = std::min(full, g_ray.len + full * a_dt / 0.2f);   // (it grows out of the tip over a fifth of a second)
	const RE::NiPoint3 end = from + d * g_ray.len;
	g_ray.lastEnd = end;
	Gun::ArcaneRayOff();   // (while held the ray is Skyrim's own, poured from the tip: SetBeamCarrier)
	Gun::BeamHum(3);
	if ((g_ray.hurt -= a_dt) <= 0.0f) {
		g_ray.hurt = 0.1f;
		const float share = BladeShare(a_w) * (0.7f + 0.3f * Arcana::Power()) * 0.4f;   // (a tenth of a second's worth - Dec 14, C5: 2.5x)
		auto struck = Gun::LineHurt(from, end, 45.0f, share);
		if ((g_ray.spark -= 0.1f) <= 0.0f && !struck.empty()) {
			g_ray.spark = 0.3f;
			for (auto* f : struck) CarianBurst(Gun::FoeCentre(f), 35.0f);
		}
	}
}
// ---- the Flask Lock Pistol's strike (Noah's pick, Nov 29: "Acid splash", in place of Nov 27's Mutating Strike): each strike splashes
// acid off the staff's head over the dead in front of you - the Acid Flask's burst there, and its burning on each one it catches
void MutagenStrike(RE::Actor* a_target, RE::TESForm* a_src, bool a_power)
{
	if (a_power || !a_target || a_target->IsDead() || !a_src || a_src != FlaskItem(6)) return;
	auto* p = RE::PlayerCharacter::GetSingleton();
	if (!p) return;
	static float last = -10.0f;
	const float now = static_cast<float>(RE::GetDurationOfApplicationRunTime()) / 1000.0f;
	if (now - last < 0.4f) return;   // (one splash a swing, however many it strikes)
	last = now;
	const RE::NiPoint3 me = p->GetPosition(), at = me + MoveFwd(p) * 170.0f;
	const float share = 0.25f * UpgradeMult(kWonderUps) * (0.7f + 0.3f * Arcana::Power());
	FlaskBlast(3, kWonderUps, at, 0.6f, share, 260.0f);   // (the acid burst, its ring, sound and blow)
	Gun::Puddle(3, at, 0.6f, 3.0f);
	for (auto* f : NearFoes(at, 260.0f, 10)) Gun::Burn(f, share * 0.12f, 3.0f, 3);
}

// ---- (Spell Aegis, his pick, Nov 29) block with the rapier and your element forms a shield: it takes the blows from the front, and
// at the 4th it breaks, bursting outward - your element on every one of the dead round you - then rests 6 s. Returns how much of the
// blow gets through (-1: not the aegis's)
float AegisBlock(RE::Actor* a_by)
{
	auto* p = RE::PlayerCharacter::GetSingleton();
	auto* w = p ? p->GetEquippedObject(false) : nullptr;
	if (!p || !w || SwordClass(w) != 3 || MoveTier(w) < kSpecialTier || g_aegis.cool > 0.0f) return -1.0f;
	const int el = SsEl();
	static constexpr const char* kImp[5] = { "impact_fire", "impact_frost", "impact_shock", "impact_holy", "impact_arcane" };
	const RE::NiPoint3 me = p->GetPosition();
	Gun::BakedAt(kImp[el], me + MoveFwd(p) * 50.0f + RE::NiPoint3{ 0, 0, 30.0f }, Gun::kBakedScale * 0.8f);
	if (++g_aegis.took >= 4) {
		g_aegis = {}, g_aegis.cool = 6.0f;
		static constexpr const char* kNova[5] = { "nova_fire", "nova_frost", "nova_shock", "nova_holy", "nova_arcane" };
		Gun::BakedAt(kNova[el], me);
		static constexpr const char* kSnd[5] = { "fireball", "frost", "runeshock", "lightmassive", "shockmass" };
		Gun::BlastSound(kSnd[el], me, 0.9f);
		const float pw = MovePw(w);
		Gun::AreaHurt(me, 320.0f, 0.35f * pw, "");
		for (auto* f : NearFoes(me, 320.0f, 16)) { SsTouch(f, el, pw, false); Gun::Knock(f, 0.7f); }
		logger::info("moves: Spell Aegis - broke, burst");
	}
	(void)a_by;
	return 0.0f;
}
// each frame: the Aegis's rest, the Familiar's time and wisp, and the Summoner's Radiant Orbit (his pick, Nov 29: three orbs of light
// circle you and strike the dead that come close - the staff drawn, from Tier III)
void MovesTick(float a_dt)
{
	g_aegis.cool = std::max(0.0f, g_aegis.cool - a_dt);
	g_necroClock += a_dt;
	if (g_fedT > 0.0f) g_fedT = std::max(0.0f, g_fedT - a_dt);
	if (static float sweep = 0; (sweep += a_dt) > 2.0f) { sweep = 0; std::erase_if(g_deathMark, [](const auto& e) { return e.second <= g_necroClock; }); }
	if (g_familiarT > 0.0f) g_familiarT = std::max(0.0f, g_familiarT - a_dt);
	auto* p = RE::PlayerCharacter::GetSingleton();
	auto* w = p ? p->GetEquippedObject(false) : nullptr;
	const bool drawn = p && p->AsActorState()->IsWeaponDrawn();
	const int cls = w ? SwordClass(w) : -1;
	if (false && drawn && cls == 0 && MoveTier(w) >= kSpecialTier) {   // (Dec 13: the Radiant Orbit off with the quarterstaff)
		const float pw = MovePw(w);
		Gun::Halo(3, "CurseOfAlduin\\fx\\lightorb_void.nif", 0.32f, 2.4f, [pw](RE::Actor* a) {
			if (!a || a->IsDead()) return;
			Gun::BakedAt("impact_void", a->GetPosition() + RE::NiPoint3{ 0, 0, -10.0f }, Gun::kBakedScale * 0.8f);
			Gun::Burn(a, MoveWhole() * 0.03f * pw, 3.0f, -1);
			Gun::Knock(a, 0.2f);
		});
	} else if (drawn && cls == 1 && g_familiarT > 0.0f) {
		Gun::Halo(1, ArcModel(1), 0.7f, 99.0f, nullptr);   // (the wisp circles you; its motes go with your taps)
	} else Gun::Halo(0, "", 1.0f, 1.0f, nullptr);
}
