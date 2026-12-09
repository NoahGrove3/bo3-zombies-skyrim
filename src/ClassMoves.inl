// ================================================================ each class's own moves (Noah, Nov 27 workshop: "Own moves, like the Tablet" -
// a Light, a Heavy and a Special that class alone has, the tiers making them stronger; his picks, Nov 27 final):
//   Summoner     Radiant Strike / Pillar of Dawn / Radiant Orbit             (holy)
//   Destruction  Seeker Motes (tap) / Forking Beam (hold, costs magicka) / Arcane Familiar   (arcane)
//   Alchemist    Hooking Slash + Acid Slash / Acid Storm / Melt              (acid - the Herbalist's Sickle; Dec 8 picks)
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
int g_meltHits = 0;             // (the sickle's Melt) hits left that melt the dead outright
int g_acidSlashLook = 0;        // (Noah, Dec 8: made new, his pick from clips) the acid slash's look: 0 the thin hooked cut, 1 the heavy one
const char* AcidSlashModel()
{
	// (Noah, Dec 8, 23:17: "don't use our old ones you made ... new hyper realistic magical slashes" - tools/acidslash.py, from Skyrim's
	// own effect textures)
	static constexpr const char* kM[2] = { "CurseOfAlduin\\fx\\acid_slash_edge.nif", "CurseOfAlduin\\fx\\acid_slash_heavy.nif" };
	return kM[std::clamp(g_acidSlashLook, 0, 1)];
}
// (his words: "come from the blade at the same angle the blade is being swung and have a particle effect trail as they travel and
// disappear fading away after 10m make the flashes kind of fast moving through the air so it looks like it has some power")
void AcidSlashLook(Gun::SlashSpec& sl)
{
	sl.model = AcidSlashModel();
	sl.trail = "CurseOfAlduin\\fx\\acid_slash_trail.nif";
	sl.trailEvery = 28.0f;
	sl.speed = 1500.0f;         // (about 29 m a second: 10 m in a third of a second - fast, and still seen the whole way)
	sl.range = 700.0f;          // (10 m - its light dies over the last quarter)
	sl.bolt = true;
}
// (Noah, Dec 7: the sickle's Special - "next 5 hits melt") one of the dead melted: it falls where it stands and runs into a pool of
// green acid, hissing and smoking as the acid eats it (Dec 8: "Sizzle on the zombie" - the Melt's thicker sizzle, no splash)
void MeltInto(RE::Actor* a_a)
{
	if (!a_a) return;
	const RE::NiPoint3 at = a_a->GetPosition();
	Gun::Puddle(3, at, 0.45f, 5.0f);
	AcidCloak(a_a, std::max(2.0f, Settings::CorpseSeconds() * 0.8f), true);
}
float g_familiarT = 0.0f;       // (Arcane Familiar) seconds left with the wisp beside you
struct AegisState { int took = 0; float cool = 0; };
AegisState g_aegis;             // (Spell Aegis) blows the shield has taken, and its rest after it bursts
std::unordered_map<RE::FormID, int> g_reapStacks;   // (Reaping Arc) how many sweeps have caught each one (its burn stacks)

// ---- the Spellsword's element: the spell in its other hand (0 fire 1 frost 2 shock 3 sun 4 arcane/blood), its burst and its pillar
int SsEl()
{
	switch (SpellswordElement()) {
	case coffer::kFrost: return 1;
	case coffer::kShock: return 2;
	case coffer::kSun: return 3;
	case coffer::kBlood: case coffer::kArcane: return 4;
	default: return 0;
	}
}
[[maybe_unused]] int SsBurst(int a_el) { static constexpr int k[5] = { 0, 1, 2, 4, 6 }; return k[std::clamp(a_el, 0, 4)]; }   // (Gun::ElemBurst)
RE::SpellItem* SsSpell()
{
	const int i = Arcana::Hands()[0] >= 0 ? Arcana::Hands()[0] : BladeSpell();
	return i >= 0 ? Arcana::Spell(i) : nullptr;
}
// the element laid on one of the dead: fire burns, frost slows (the spell itself), shock arcs to the next, sun burns, arcane drains
void SsTouch(RE::Actor* a_a, int a_el, float a_pw, bool a_arc)
{
	if (!a_a || a_a->IsDead()) return;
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
	if (MoveTier(a_src) < kLightTier) return;
	const float pw = MovePw(a_src);
	[[maybe_unused]] const RE::NiPoint3 at = a_target->GetPosition() + RE::NiPoint3{ 0, 0, 70.0f };
	if (cls == 2) {
		const int t = std::clamp(Kit::TierOfWeapon(a_src), 0, 3);
		if (g_meltHits > 0) {
			// Melt (Legendary): the hit melts one of the night's dead outright; a boss, a champion or a dragon takes a heavy wound
			--g_meltHits;
			if (Director::IsGreat(a_target)) {
				Gun::AreaHurt(a_target->GetPosition(), 20.0f, 2.0f, "");   // (Noah, Dec 8: "2 zombies worth of health (15% of their health)")
				Acidburn(a_target, t);
			} else {
				Gun::AreaHurt(a_target->GetPosition(), 20.0f, 50.0f, "");
				MeltInto(a_target);
			}
			logger::info("moves: Melt - {} ({} melting hits left)", a_target->GetName(), g_meltHits);
			if (g_meltHits == 0) Hud::Hint("Melt spent", 1.2f);
			return;
		}
		if (!a_power) {
			// Hooking Slash (Tier I): the blow that lands coats them in acid - its fast burn, renewed by every hit
			Acidburn(a_target, t);
			if (static int said = 0; said++ < 40) logger::info("moves: Hooking Slash - acid on {} (tier {})", a_target->GetName(), t);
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
		const int el = SsEl();
		static constexpr const char* kImp[5] = { "impact_fire", "impact_frost", "impact_shock", "impact_holy", "impact_arcane" };
		Gun::BakedAt(kImp[std::clamp(el, 0, 4)], a_target->GetPosition() + RE::NiPoint3{ 0, 0, -10.0f });
		SsTouch(a_target, el, pw, true);
	}
}

// ---- Specials that count kills
void MovesKill(RE::Actor* a_dying, RE::TESForm* a_src)
{
	auto* p = RE::PlayerCharacter::GetSingleton();
	if (!p || !a_dying || !a_src) return;
	const int cls = SwordClass(a_src);
	if (cls < 0) return;
	g_reapStacks.erase(a_dying->GetFormID());
	if (MoveTier(a_src) < kSpecialTier) return;
	const float pw = MovePw(a_src);
	const RE::NiPoint3 at = a_dying->GetPosition();
	if (cls == 2) {
		// Melt (his pick, Dec 7): every 25 kills, your next 5 hits melt the dead outright
		if (g_meltHits <= 0) {
			if (++g_moveKills[2] >= 25) {
				g_moveKills[2] = 0, g_meltHits = 5;
				Hud::Hint("Melt: your next 5 hits melt the dead", 2.5f);
				logger::info("moves: Melt - 25 kills, the next 5 hits melt");
			}
		}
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
void MovesSwing(int a_cls, bool a_power, RE::TESForm* a_w)
{
	auto* p = RE::PlayerCharacter::GetSingleton();
	if (!p || !a_w) return;
	const int t = std::clamp(Kit::TierOfWeapon(a_w), 0, 3);
	const float pw = MovePw(a_w);
	const RE::NiPoint3 me = p->GetPosition(), fwd = MoveFwd(p);
	if (a_cls == 2 && !a_power) {
		// (the sickle's Hooking Slash works on contact: MovesHit)
		// Acid Slash (Noah, Dec 8: "acid slashes as a projectile for the light attack at tier 2" - his pick: it pierces a line) from
		// Tier II every light swing looses a slash of acid that flies 10 m, cutting every one of the dead it passes and leaving the
		// acid's burn on each
		if (t < 2) return;
		Gun::SlashSpec sl;
		AcidSlashLook(sl);
		sl.from = Gun::SwingFrom();
		sl.dir = Gun::SwingDir();
		// (Dec 8-9, filmed: aimed with the view looking up it flew off into the sky; aimed a little down it struck the ground a metre
		// out and was gone in a flash) a cut flying level at the height of the dead's chests, never into the ground
		sl.dir.z = 0.0f;
		if (sl.dir.Length() > 1e-3f) sl.dir.Unitize();
		sl.from.z = std::max(sl.from.z, me.z + 80.0f);
		sl.keepFrom = true;
		sl.roll = Gun::SwingRoll(sl.dir);   // (the blade's own angle: set again as it leaves the blade - src/Gun.cpp TickSlashes)
		sl.scale = 1.5f + 0.15f * static_cast<float>(t - 2);   // (Dec 9, filmed: at 1.0 it read too faintly from behind)
		sl.share = 0.25f * pw;      // (a quarter of a zombie's health to each it cuts)
		sl.onHit = [t](RE::Actor* a, bool killed) { if (a && !killed) Acidburn(a, t); };
		Gun::Slash(sl);
		logger::info("moves: Acid Slash (tier {}, look {})", t, g_acidSlashLook);
		return;
	}
	if (!a_power) return;
	if (a_cls == 2 && t < kSpecialTier) { if (static int said = 0; said++ < 20) logger::info("moves: sickle heavy at tier {} - its heavy waits for Legendary", t); return; }
	if (t < kHeavyTier) { if (static int said = 0; said++ < 20) logger::info("moves: heavy at tier {} - its heavy waits for Tier II", t); return; }
	if (a_cls == 2) {
		// Acid Storm (Noah, Dec 8: "the heavy will be the area slashes within 8 meters of the player" - his pick: at Legendary, in
		// place of the 4 m Reaping Spin) one heavy, one storm: slashes of acid fly out all round you to 8 m, cutting every one of the
		// dead they pass - half a zombie's health - and leaving the acid's burn
		static auto lastStorm = std::chrono::steady_clock::now() - std::chrono::seconds(5);
		const auto stormNow = std::chrono::steady_clock::now();
		if (stormNow - lastStorm < std::chrono::milliseconds(1500)) return;   // (a held heavy plays two swings: one storm)
		lastStorm = stormNow;
		Gun::BlastSound("poisongas", me, 0.7f);
		const float yaw0 = p->GetAngleZ();
		for (int k = 0; k < 8; ++k) {
			const float yaw = yaw0 + 6.2832f * static_cast<float>(k) / 8.0f;
			Gun::SlashSpec sl;
			AcidSlashLook(sl);
			sl.from = me + RE::NiPoint3{ 0, 0, 80.0f };
			sl.keepFrom = true;
			sl.dir = { std::sin(yaw), std::cos(yaw), 0.0f };
			sl.roll = (k % 2 ? 0.35f : -0.35f);
			sl.range = 560.0f;      // (8 m)
			sl.scale = 1.4f;
			sl.share = 0.5f * pw;   // (half a zombie's health - as the spin did)
			sl.onHit = [t](RE::Actor* a, bool killed) { if (a && !killed) { Acidburn(a, t); Gun::Knock(a, 0.4f); } };
			Gun::Slash(sl);
		}
		logger::info("moves: Acid Storm (tier {}, look {})", t, g_acidSlashLook);
		return;
	}
	if (a_cls == 3) {
		// Spell Pillar: a pillar of your element pours down on the one you strike (the nearest just ahead)
		const int el = SsEl();
		RE::NiPoint3 at = me + fwd * 170.0f;
		float best = 1e9f;
		for (auto* f : NearFoes(me + fwd * 150.0f, 280.0f, 12)) {
			const float d = f->GetPosition().GetDistance(me);
			if (d < best) best = d, at = f->GetPosition();
		}
		// (Noah, Nov 27: the heavy "looks very poor in game but looks fantastic in the workshop preview") the preview's own pillar, baked
		static constexpr const char* kPillar[5] = { "pillar_fire", "pillar_frost", "pillar_shock", "pillar_holy", "pillar_arcane" };
		Gun::BakedAt(kPillar[el], at, Gun::kBakedScale * (1.0f + 0.1f * static_cast<float>(t - 2)));
		// (Noah, Nov 27: "casting 2 beams instead of one") the pillar alone - no bolts of our own laid down beside it
		static constexpr const char* kSnd[5] = { "fireball", "frost", "runeshock", "lightmassive", "shockmass" };
		Gun::BlastSound(kSnd[el], at, 0.9f);
		const float r = 260.0f + 40.0f * t;
		Tasks::Later(0.4f, [at, r, el, pw] {
			Gun::AreaHurt(at, r, 0.5f * pw, "");
			for (auto* f : NearFoes(at, r, 16)) { SsTouch(f, el, pw, false); Gun::Knock(f, 0.5f); }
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
void SeekerMote(const RE::NiPoint3& a_from, RE::Actor* a_to, const RE::NiPoint3& a_dir, float a_side, float a_share)
{
	RE::NiPoint3 side{ a_dir.y, -a_dir.x, 0.0f };
	if (side.Length() > 1e-3f) side.Unitize();
	// (a small loop out to its side, less than before, so it reads as flying where you aim)
	const RE::NiPoint3 vel = a_dir * 1100.0f + side * (a_side * 300.0f) + RE::NiPoint3{ 0, 0, 90.0f };
	const RE::ActorHandle q = a_to ? a_to->GetHandle() : RE::ActorHandle{};
	Gun::Lob(ArcModel(1), a_from, a_to ? vel : a_dir * 1250.0f, 0.55f, [a_share, q](const RE::NiPoint3& hit) {
		Gun::BakedAt("impact_arcane", hit, Gun::kBakedScale * 0.7f);
		WandStrike(hit, q, 70.0f, a_share);
	}, 0.0f, 0.0f);
	if (a_to) Gun::LobChaseLast(a_to);
}
void GlintBolt(RE::PlayerCharacter* a_p, RE::TESObjectWEAP* a_w)
{
	const RE::NiPoint3 from = WandTip(a_p);
	std::vector<RE::Actor*> foes;
	const RE::NiPoint3 dir = WandAim(from, foes);
	const float share = BladeShare(a_w) * (0.7f + 0.3f * Arcana::Power()) * 0.75f;
	RE::Actor* a0 = foes.size() > 0 ? foes[0] : nullptr;
	RE::Actor* a1 = foes.size() > 1 ? foes[1] : a0;
	SeekerMote(from, a0, dir, -1.0f, share);
	if (MoveTier(a_w) >= kLightTier) SeekerMote(from, a1, dir, 1.0f, share);   // (the base wand looses one; Tier I, the pair)
	if (g_familiarT > 0.0f) {
		RE::Actor* a2 = foes.size() > 2 ? foes[2] : a0;
		SeekerMote(a_p->GetPosition() + RE::NiPoint3{ 0, 0, 150.0f }, a2, dir, 0.0f, share);
	}
	WandKick(0);
	if (auto* snd = ReleaseSound(0x0002DD2A)) Audio::Game(snd->GetFormID(), a_p, 0.8f);
}
// (Noah, Dec 3 - his picks on the workshop's Carian Wand spells: Base, the Glintstone Bolt; Tier I, the Frost Lance; Tier II, the
// Comet; Tier III, Azur's Comet; Legendary, the Carian Greatsword) what a held wand looses every half second at each tier
void FrostLance(RE::PlayerCharacter* a_p, RE::TESObjectWEAP* a_w)
{
	const RE::NiPoint3 from = WandTip(a_p);
	std::vector<RE::Actor*> foes;
	const RE::NiPoint3 dir = WandAim(from, foes);
	const RE::ActorHandle q = foes.empty() ? RE::ActorHandle{} : foes[0]->GetHandle();
	const float share = BladeShare(a_w) * (0.7f + 0.3f * Arcana::Power()) * 0.8f;
	// a lance of ice, homing on its quarry: it strikes the first and goes on through to the next
	Gun::Lob(ArcModel(5), from, dir * 2800.0f, 0.75f, [share, dir, q](const RE::NiPoint3& hit) {
		WandStrike(hit, q, 70.0f, share);
		Gun::BlastSound("frost", hit, 0.45f);
		Gun::Lob(ArcModel(5), hit + dir * 70.0f, dir * 2800.0f, 0.6f, [share](const RE::NiPoint3& h2) {
			Gun::AreaHurt(h2, 70.0f, share * 0.7f, "");
		}, 0.0f, 0.0f);
	}, 0.0f, 0.0f);
	if (!foes.empty()) Gun::LobChaseLast(foes[0]);
	WandKick(0);
	if (auto* snd = ReleaseSound(0x0002B96C)) Audio::Game(snd->GetFormID(), a_p, 0.8f);   // (Ice Spike leaving the hand)
}
void WandComet(RE::PlayerCharacter* a_p, RE::TESObjectWEAP* a_w, bool a_azur)
{
	const RE::NiPoint3 from = WandTip(a_p);
	std::vector<RE::Actor*> foes;
	const RE::NiPoint3 dir = WandAim(from, foes);
	const RE::ActorHandle q = foes.empty() ? RE::ActorHandle{} : foes[0]->GetHandle();
	const float share = BladeShare(a_w) * (0.7f + 0.3f * Arcana::Power()) * (a_azur ? 1.5f : 1.7f);
	// the Comet: a slow, heavy star of magicka that homes and bursts on the first it meets; Azur's: brighter and faster, and it pierces on
	auto burst = [share, a_azur, q](const RE::NiPoint3& hit) {
		Gun::BakedAt("nova_arcane", hit, Gun::kBakedScale * (a_azur ? 0.9f : 1.15f));
		Gun::BlastSound("shockmass", hit, 0.5f);
		WandStrike(hit, q, a_azur ? 150.0f : 210.0f, share);
		for (auto* f : NearFoes(hit, a_azur ? 150.0f : 210.0f, 8)) Gun::Knock(f, 0.35f);
	};
	Gun::Lob(ArcModel(1), from, dir * (a_azur ? 2000.0f : 1150.0f), a_azur ? 1.7f : 2.3f, [burst, a_azur, dir](const RE::NiPoint3& hit) {
		burst(hit);
		if (a_azur) Gun::Lob(ArcModel(1), hit + dir * 90.0f, dir * 2000.0f, 1.4f, burst, 0.0f, 0.0f);
	}, 0.0f, 0.0f);
	if (!foes.empty()) Gun::LobChaseLast(foes[0]);
	WandKick(1);
	if (auto* snd = ReleaseSound(0x0002DD2A)) Audio::Game(snd->GetFormID(), a_p, 0.9f);
}
void CarianGreatsword(RE::PlayerCharacter* a_p, RE::TESObjectWEAP* a_w)
{
	// a great sword of blue light swung where you aim: a sweep across the front, everything in it cut and thrown back
	const RE::NiPoint3 at = a_p->GetPosition(), dir = Gun::SwingDir();
	RE::NiPoint3 side{ dir.y, -dir.x, 0.0f };
	if (side.Length() > 1e-3f) side.Unitize();
	const float share = BladeShare(a_w) * (0.7f + 0.3f * Arcana::Power()) * 2.2f;
	for (int i = 0; i < 5; ++i) {
		const float k = -1.0f + 0.5f * static_cast<float>(i);
		const RE::NiPoint3 p = at + dir * (260.0f + 60.0f * (1.0f - std::abs(k))) + side * (k * 240.0f) + RE::NiPoint3{ 0, 0, 90.0f };
		Tasks::Later(0.04f * static_cast<float>(i), [p] { Gun::BakedAt("impact_arcane", p, Gun::kBakedScale * 1.1f); });
	}
	for (auto* f : NearFoes(at + dir * 260.0f, 380.0f, 12)) {
		RE::NiPoint3 to = f->GetPosition() - at;
		to.z = 0;
		const float len = to.Length();
		if (len < 1.0f || to.Dot(dir) / len < 0.25f) continue;   // (in front, a wide arc)
		Gun::AreaHurt(f->GetPosition() + RE::NiPoint3{ 0, 0, 60.0f }, 40.0f, share, "");
		Gun::Knock(f, 0.6f);
	}
	Gun::BlastSound("shockmass", at + dir * 260.0f, 0.6f);
	WandKick(1);
}
void WandSpell(RE::PlayerCharacter* a_p, RE::TESObjectWEAP* a_w)
{
	const int t = Kit::TierOfWeapon(a_w);
	if (t >= 4) CarianGreatsword(a_p, a_w);
	else if (t == 3) WandComet(a_p, a_w, true);
	else if (t == 2) WandComet(a_p, a_w, false);
	else if (t == 1) FrostLance(a_p, a_w);
	else GlintBolt(a_p, a_w);
}
struct RayState { bool on = false; float t = 0, hurt = 0; };
RayState g_ray;
void RayStop()
{
	if (g_ray.on) Gun::GauntletBeamOff();
	g_ray = {};
}
// one frame of the held beam: wider and hotter the longer it's held; it drains magicka (and stops when there's none left)
void RayTick(RE::PlayerCharacter* a_p, RE::TESObjectWEAP* a_w, float a_dt)
{
	auto* av = a_p->AsActorValueOwner();
	const float grow = std::min(1.0f, g_ray.t / 2.0f);
	const float cost = (14.0f + 16.0f * grow) * a_dt;
	if (av->GetActorValue(RE::ActorValue::kMagicka) < cost + 0.5f) {
		RayStop();
		static auto told = std::chrono::steady_clock::now() - std::chrono::seconds(10);
		if (std::chrono::steady_clock::now() - told > std::chrono::seconds(3)) { told = std::chrono::steady_clock::now(); Hud::Hint("Out of magicka", 1.5f); logger::info("moves: Arcane Ray - out of magicka"); }
		return;
	}
	av->DamageActorValue(RE::ActorValue::kMagicka, cost);
	const RE::NiPoint3 from = WandTip(a_p);
	RE::NiPoint3 to;
	const bool drawn = Gun::StaffBeam(5, 0.55f + 0.85f * grow, from, to);
	if (!g_ray.on) {
		g_ray.on = true;
		Gun::BlastSound("shockmass", a_p->GetPosition(), 0.5f);
		// (Noah, Nov 27: "Arcane ray doesn't work" - nothing of it reached the log, so each hold says what it drew)
		logger::info("moves: Arcane Ray on - from ({:.0f},{:.0f},{:.0f}) to ({:.0f},{:.0f},{:.0f}), drawn {}, magicka {:.0f}", from.x, from.y, from.z, to.x, to.y, to.z, drawn,
			av->GetActorValue(RE::ActorValue::kMagicka));
	}
	g_ray.t += a_dt;
	if ((g_ray.hurt -= a_dt) <= 0.0f) {
		g_ray.hurt = 0.2f;
		const float pw = MovePw(a_w);
		auto struck = Gun::LineHurt(from, to, 50.0f + 40.0f * grow, (0.05f + 0.06f * grow) * pw);
		for (auto* f : struck) Gun::Knock(f, 0.15f);
		Gun::ElemBurst(6, to, 0.25f + 0.25f * grow, 0.0f, 0.3f);
		// (Forking Beam, his pick, Nov 29) where it holds, it forks to two more of the dead near that one
		const RE::NiPoint3 hub = struck.empty() ? to : struck.front()->GetPosition() + RE::NiPoint3{ 0, 0, 80.0f };
		int forks = 0;
		for (auto* f : NearFoes(hub, 420.0f, 8)) {
			if (std::find(struck.begin(), struck.end(), f) != struck.end()) continue;
			Gun::LightningArc(hub, f->GetPosition() + RE::NiPoint3{ 0, 0, 80.0f }, 0.0f);
			Gun::AreaHurt(f->GetPosition(), 40.0f, (0.035f + 0.04f * grow) * pw, "");
			if (++forks >= 2) break;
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
	if (g_familiarT > 0.0f) g_familiarT = std::max(0.0f, g_familiarT - a_dt);
	auto* p = RE::PlayerCharacter::GetSingleton();
	auto* w = p ? p->GetEquippedObject(false) : nullptr;
	const bool drawn = p && p->AsActorState()->IsWeaponDrawn();
	const int cls = w ? SwordClass(w) : -1;
	if (drawn && cls == 0 && MoveTier(w) >= kSpecialTier) {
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
