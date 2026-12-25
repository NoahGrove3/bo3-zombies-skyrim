// (Noah, Dec 15: "add ... the necromancer's 6 undead summons. And each class's signature ability" - his picks Dec 11 and 13) the
// Necromancer's six undead, each one spell growing Base to Legendary (tools/esp_ids.py NECRO_SUMMONS): Spectral Wolves, Raise Draugr,
// Ghost Warrior, Wrathman, Bonelord and Dragon Priest. A tap calls one up where you aim for 60 s, a stronger one each tier ("Both": its
// creature or its strength), two at Legendary, as many out as you have slots (NecroSlots). Its signature, Bound Pact: each kind
// out lends you its gift (tools/esp_ids.py PACT - an ability of ours, given while one of that kind stands, taken when none does).
// Included by Classes.cpp after SwordSpells.inl.

enum NecroKind : int { kWolves, kDraugr, kGhost, kWrathman, kBonelord, kDragonPriest, kNecroKinds };
constexpr const char* kNecroName[kNecroKinds] = { "Spectral Wolves", "Raise Draugr", "Ghost Warrior", "Wrathman", "Bonelord", "Dragon Priest" };
constexpr float kNecroSecs = 60.0f;
// (Noah, Dec 23: "make the necromancer armor ability be the damage reduction like the others and +1 summon slot per upgrade starting at 1
// base and max being 4 legendary and the perk can make it 5 total" - in place of the Dec 22 bonuses: cheaper, longer, harder)
int NecroSlots() { return 1 + std::clamp(Kit::ArmourTier(coffer::kSummoner), 0, 3) + (Perks::Live(gen::kPerk_packleader) ? 1 : 0); }
bool SpellLordUp();    // (below: the spell's own Bonelord)
void EndSpellLord();

void CallCat(RE::PlayerCharacter* p, bool a_spell);   // (below: the Bonelord's rise - Mihail's Bone Colossus in violet fire)

RE::SpellItem* NecroSpell(int a_k)
{
	for (int j = 0; j < static_cast<int>(coffer::kSpells.size()); ++j) {
		const auto& s = coffer::kSpells[j];
		if (s.cls == coffer::kSummoner && std::string_view(s.plugin) == gen::kPlugin && std::string_view(s.name) == kNecroName[a_k]) return Arcana::Spell(j);
	}
	return nullptr;
}
int NecroKindOf(RE::FormID a_spell)
{
	if (!a_spell) return -1;
	for (int k = 0; k < kNecroKinds; ++k) if (auto* sp = NecroSpell(k); sp && sp->GetFormID() == a_spell) return k;
	return -1;
}
int NecroTier(int a_k)
{
	auto* sp = NecroSpell(a_k);
	const int i = sp ? Arcana::IndexOf(sp) : -1;
	return i >= 0 ? std::clamp(Arcana::Ups(i), 0, 3) : 0;
}

struct NecroUp { RE::ActorHandle who; int kind = 0; };
std::vector<NecroUp> g_necro;
float g_bonelordUntil = 0, g_necroClock2 = 0;
bool IsNecroUp(RE::Actor* a_a)
{
	return a_a && std::ranges::any_of(g_necro, [a_a](const NecroUp& u) { return u.who.get().get() == a_a; });
}

// one of the six called up where you aim (on the ground, never inside a wall), on your side for 60 s
RE::Actor* NecroRaise(RE::PlayerCharacter* p, int a_k, int a_t, const RE::NiPoint3& a_at)
{
	auto* dh = RE::TESDataHandler::GetSingleton();
	auto* npc = dh ? dh->LookupForm<RE::TESNPC>(gen::kNecroNpc[a_k][a_t], gen::kPlugin) : nullptr;
	if (!npc) return nullptr;
	auto ref = p->PlaceObjectAtMe(npc, false);
	auto* a = ref ? ref->As<RE::Actor>() : nullptr;
	if (!a) return nullptr;
	a->SetPosition(a_at, true);
	static auto* playerFaction = RE::TESForm::LookupByID<RE::TESFaction>(0x00000DB1);
	if (playerFaction) a->AddToFaction(playerFaction, 0);
	Console(a, "SetPlayerTeammate 1");
	// ("a stronger form each tier") where the creature stays the same, its strength grows: a third more health each tier
	if (a_t > 0) if (auto* av = a->AsActorValueOwner()) av->ModActorValue(RE::ACTOR_VALUE_MODIFIER::kPermanent, RE::ActorValue::kHealth, av->GetPermanentActorValue(RE::ActorValue::kHealth) * 0.33f * static_cast<float>(a_t));
	// (Dec 16, his test: "shooting a projectile with a red explosion on impact" - the dark blast at its feet is gone; and "a line and then
	// the A" over them: no activate prompt - its name and health stand over its head instead, Hud's summon plates)
	a->SetActivationBlocked(true);
	if (auto* xf = a->extraList.GetByType<RE::ExtraFlags>()) xf->flags.set(RE::ExtraFlags::Flag::kBlockActivateText);
	g_ownSummons.push_back({ a->GetHandle(), kNecroSecs });   // (its time, and its end, the Summoner's own: TickSummons, EndThrall)
	g_necro.push_back({ a->GetHandle(), a_k });
	return a;
}
void NecroCall(int k, int t);
bool NecroCast(RE::FormID a_spell)
{
	const int k = NecroKindOf(a_spell);
	if (k < 0) return false;
	auto* p = RE::PlayerCharacter::GetSingleton();
	if (!p) return true;
	// (Dec 16: the one cast came in twice - two up a millisecond apart) a repeat of the same cast within 0.3 s is the same one
	static int lastK = -1;
	static float lastAt = -10.0f;
	if (k == lastK && g_necroClock2 - lastAt < 0.3f) return true;
	lastK = k, lastAt = g_necroClock2;
	AlchHandFor(a_spell);
	const int t = NecroTier(k);
	if (k == kBonelord && g_bonelordUntil > g_necroClock2) { Hud::Banner("THE BONELORD STILL STANDS", 2.0f); return true; }
	// (Dec 25, the approved cast: "a grip taken in the earth, the dead hauled up out of it") the ground breaks as the hand closes on it
	Gun::CastGo(g_castHand, kCastRaise, k == kBonelord ? 0.48f : 0.26f, [k, t] { NecroCall(k, t); });
	return true;
}
void NecroCall(int k, int t)
{
	auto* p = RE::PlayerCharacter::GetSingleton();
	if (!p || !p->Is3DLoaded()) return;
	if (k == kBonelord) {   // (one at a time - the Greatblade's own rise)
		// (Dec 20, the full test: 5 out - the spell's Bonelord was never counted in the 4) it takes one of your places: the oldest goes
		std::erase_if(g_necro, [](const NecroUp& u) { auto a = u.who.get(); return !a || a->IsDead() || a->IsDisabled(); });
		while (!g_necro.empty() && static_cast<int>(g_necro.size()) + 1 > NecroSlots()) {
			if (auto a = g_necro.front().who.get()) EndThrall(a.get());
			g_necro.erase(g_necro.begin());
		}
		CallCat(p, true);   // (Dec 16: one of the spell's beside the greatblade's own)
		g_bonelordUntil = g_necroClock2 + 90.0f;   // (Noah, Dec 15: 90 s)
		logger::info("necromancer: the Bonelord called (tier {})", t);
		return;
	}
	const int want = std::min(t >= 3 ? 2 : 1, NecroSlots());   // (never two with one slot)
	RE::NiPoint3 at = Gun::CrosshairPoint(1500.0f);
	if (at.GetDistance(p->GetPosition()) > 1500.0f || at.GetDistance(p->GetPosition()) < 120.0f) {
		const float yaw = p->GetAngleZ();
		at = p->GetPosition() + RE::NiPoint3{ std::sin(yaw) * 250.0f, std::cos(yaw) * 250.0f, 0 };
	}
	// (Noah, Dec 21: "The necromancer should use the Skyrim conjuration look and portal") as Skyrim's own conjuring goes: the portal opens
	// first, and the undead steps out of it as it turns
	for (int i = 0; i < want; ++i) {
		const float yaw = p->GetAngleZ() + 1.5708f, s = want > 1 ? (i ? 90.0f : -90.0f) : 0.0f;
		// (Dec 23: they rose floating) on the floor there, each its own; one whose floor is far off the other's (a ledge, a wall's foot) stands by the other
		RE::NiPoint3 to = Gun::SummonFloor(at + RE::NiPoint3{ std::sin(yaw) * s, std::cos(yaw) * s, 0 });
		if (const auto mid = Gun::SummonFloor(at); std::abs(to.z - mid.z) > 90.0f) to = mid + RE::NiPoint3{ std::sin(yaw) * s * 0.35f, std::cos(yaw) * s * 0.35f, 0 };
		// (Dec 22, 22:09, approved) no portal now: the ground splits and it climbs out (src/NecroFx.inl GraveRise)
		auto who = std::make_shared<RE::ActorHandle>();
		Gun::GraveRise(to, 1.0f, [who] { return who->get().get(); });
		Tasks::Later(0.15f, [k, t, to, who, want] {
			auto* pc = RE::PlayerCharacter::GetSingleton();
			if (!pc || pc->IsDead() || !pc->Is3DLoaded() || pc->GetPosition().GetDistance(to) > 6000.0f) return;   // (gone through a door meanwhile)
			std::erase_if(g_necro, [](const NecroUp& u) { auto a = u.who.get(); return !a || a->IsDead() || a->IsDisabled(); });
			int cap = NecroSlots();
			if (g_bonelordUntil > g_necroClock2) {   // (the spell's Bonelord standing takes one place; with no other it is sent back)
				if (--cap < 1 || (cap < want && g_necro.empty())) EndSpellLord(), g_bonelordUntil = 0, ++cap;
			}
			while (!g_necro.empty() && static_cast<int>(g_necro.size()) + 1 > cap) {   // (the oldest goes)
				if (auto a = g_necro.front().who.get()) EndThrall(a.get());
				g_necro.erase(g_necro.begin());
			}
			if (auto* a = NecroRaise(pc, k, t, to)) *who = a->GetHandle();
		});
	}
	logger::info("necromancer: {} (tier {}) - {} up", kNecroName[k], t, g_necro.size());
}
int CastMoveFor(RE::FormID a_spell)
{
	if (const int k = DestKindOf(a_spell); k >= 0) return k;   // (the six in the same order: kCastFire..kCastRift)
	if (NecroKindOf(a_spell) >= 0) return kCastRaise;
	if (AlchKindOf(a_spell) >= 0) return kCastSmear;
	return -1;
}

// Bound Pact: each kind out lends you its gift
void NecroPact(RE::PlayerCharacter* p)
{
	std::array<bool, kNecroKinds> out{};
	for (auto& u : g_necro) if (auto a = u.who.get(); a && !a->IsDead() && !a->IsDisabled()) out[u.kind] = true;
	out[kBonelord] = g_bonelordUntil > g_necroClock2;
	const bool necro = false;   // (Dec 18, his pick: Bound Pact replaced by Raise the fallen - its gifts taken off any who still carry them)
	auto* dh = RE::TESDataHandler::GetSingleton();
	for (int k = 0; k < kNecroKinds; ++k) {
		auto* sp = dh ? dh->LookupForm<RE::SpellItem>(gen::kPactSpell[k], gen::kPlugin) : nullptr;
		if (!sp) continue;
		const bool want = necro && out[k], has = p->HasSpell(sp);
		if (want && !has) p->AddSpell(sp);
		else if (!want && has) p->RemoveSpell(sp);
	}
}
void TickNecro(float a_delta)
{
	g_necroClock2 += a_delta;
	static float every = 0;
	if ((every -= a_delta) > 0) return;
	every = 0.5f;
	auto* p = RE::PlayerCharacter::GetSingleton();
	if (!p || !p->Is3DLoaded()) return;
	std::erase_if(g_necro, [](const NecroUp& u) { auto a = u.who.get(); return !a || a->IsDead() || a->IsDisabled(); });
	NecroPact(p);
	// (Dec 23: its place was held its full 90 s even when it fell) the spell's Bonelord down: its slot is free again
	if (g_bonelordUntil > g_necroClock2 && g_necroClock2 > g_bonelordUntil - 87.0f && !SpellLordUp()) g_bonelordUntil = 0;
}
