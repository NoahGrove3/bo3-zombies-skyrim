// (Noah, Dec 15: "Go ahead and add the 6 new spell sword touch spells" - his Dec 11 picks) the Spellsword's six touches, each one spell
// growing Base to Legendary (tools/esp_ids.py SWORD_SPELLS): Flame, Frost, Shock, Sun, Arcane and Gale Touch. "Tap for a palm strike": a
// cast strikes from the palm, a burst 2 m before you (3 m at Legendary). Imbue "Automatic while held": a touch in one hand and a blade in
// the other - each of the blade's hits carries the touch's element ("Imbue gets stronger too": more each tier). Included by Classes.cpp
// after DestSpells.inl (it shares the Alchemist's marks: alight, slowed, weakened).

enum SwordKind : int { kFlameTouch, kFrostTouch, kShockTouch, kSunTouch, kArcaneTouch, kGaleTouch, kSwordKinds };
constexpr const char* kSwordName[kSwordKinds] = { "Flame Touch", "Frost Touch", "Shock Touch", "Sun Touch", "Arcane Touch", "Gale Touch" };
constexpr int kSwordElem[kSwordKinds] = { 0, 1, 2, 4, 12, 3 };   // (Gun::ElemBurst's elements: fire, frost, shock, sun, arcane blue (Dec 17: "the attack shows up as red" - was the void's), wind)

RE::SpellItem* SwordSpell(int a_k)
{
	for (int j = 0; j < static_cast<int>(coffer::kSpells.size()); ++j) {
		const auto& s = coffer::kSpells[j];
		if (s.cls == coffer::kSpellsword && std::string_view(s.plugin) == gen::kPlugin && std::string_view(s.name) == kSwordName[a_k]) return Arcana::Spell(j);
	}
	return nullptr;
}
int SwordKindOf(RE::FormID a_spell)
{
	if (!a_spell) return -1;
	for (int k = 0; k < kSwordKinds; ++k) if (auto* sp = SwordSpell(k); sp && sp->GetFormID() == a_spell) return k;
	return -1;
}
int SwordTier(int a_k)
{
	auto* sp = SwordSpell(a_k);
	const int i = sp ? Arcana::IndexOf(sp) : -1;
	return i >= 0 ? std::clamp(Arcana::Ups(i), 0, 3) : 0;
}

// the touch's element laid on one of the dead (the palm's full share, or the blade's smaller one)
void SwordTouch(RE::Actor* a_f, int a_k, int a_t, float a_share, bool a_palm)
{
	if (!a_f || a_f->IsDead()) return;
	auto* p = RE::PlayerCharacter::GetSingleton();
	const RE::NiPoint3 at = Gun::FoeCentre(a_f);
	switch (a_k) {
	case kFlameTouch:
		SetAlight(a_f, a_t);
		Gun::Sfx(gen::Sound::sx_imp_fire, &at, 0.6f, 0.12f);
		break;
	case kFrostTouch:
		Slow(a_f, 10.0f);
		Gun::MarkDebuff(a_f, Gun::kDebuffFrost, 10.0f);
		if (a_t >= 3 && a_palm) Gun::Freeze(a_f, 2.0f);   // (Legendary: the slowed freeze solid)
		break;
	case kShockTouch:
		Gun::MarkDebuff(a_f, Gun::kDebuffShock, 1.5f);
		{   // arcs on: to one more (three at Legendary; the blade's always one)
			int hops = a_palm ? (a_t >= 3 ? 3 : 1) : 1;
			RE::Actor* from = a_f;
			std::vector<RE::Actor*> hit{ a_f };
			while (hops-- > 0) {
				RE::Actor* next = nullptr;
				float best = 1e9f;
				for (auto* f : NearFoes(from->GetPosition(), 450.0f, 10)) {
					if (std::find(hit.begin(), hit.end(), f) != hit.end() || f->IsDead()) continue;
					if (const float d = f->GetPosition().GetDistance(from->GetPosition()); d < best) best = d, next = f;
				}
				if (!next) break;
				Gun::LightningArc(Gun::FoeCentre(from), Gun::FoeCentre(next), 0.0f);
				Gun::HurtOne(next, a_share * 0.6f);
				Gun::MarkDebuff(next, Gun::kDebuffShock, 1.5f);
				hit.push_back(next), from = next;
			}
		}
		break;
	case kSunTouch:
		a_share *= 1.5f;   // (it sears the undead: all of the night's dead are)
		LayBurn(a_f);   // (Dec 20, his pick: Sun Touch burns - Burning 4 s)
		if (a_t >= 3 && a_palm && p) p->AsActorValueOwner()->RestoreActorValue(RE::ActorValue::kHealth, p->AsActorValueOwner()->GetPermanentActorValue(RE::ActorValue::kHealth) * 0.02f);
		break;
	case kArcaneTouch:
		Weaken(a_f, a_t);
		if (a_t >= 3 && a_palm && p) p->AsActorValueOwner()->RestoreActorValue(RE::ActorValue::kMagicka, 6.0f);
		break;
	case kGaleTouch:
		Gun::Knock(a_f, a_palm ? (a_t >= 3 ? 1.6f : 0.9f) : 0.45f);
		LaySlow(a_f, 3.0f);   // (Dec 20, his pick: Gale Touch - Slowed 3 s)
		break;
	default: break;
	}
	Gun::HurtOne(a_f, a_share);
}

// the palm strike: a burst 2 m before you (3 m at Legendary)
void SwordPalm(int a_k)
{
	auto* p = RE::PlayerCharacter::GetSingleton();
	if (!p) return;
	const int t = SwordTier(a_k);
	RE::NiPoint3 fwd = Gun::SwingDir();
	fwd.z = 0.0f;
	if (fwd.Length() < 0.01f) fwd = { 0, 1, 0 };
	fwd.Unitize();
	const float reach = t >= 3 ? 300.0f : 200.0f;
	const RE::NiPoint3 at = p->GetPosition() + fwd * (reach * 0.55f) + RE::NiPoint3{ 0, 0, 80.0f };
	// (Dec 16, the Spellsword polish - his pick "Touch spells' looks") the strike rolls out of the palm: a small burst at the hand, then
	// two more a beat apart along the reach, each a little wider - a wave, not one puff in the air - and its mark on each one struck
	// (Noah, Dec 16 the wind, Dec 18 the other five - his picks "Flame jet + embers", "Rime shards", "Thunderclap", "Sunflare rays",
	// "Arcane filaments": tools/touchfx.py, previewed by tools/touchpreview.py) the strike rushes out of the palm: its own gust of real
	// Skyrim particles flown forward the strike's reach, shedding its element as it goes; then its mark where the reach ends
	{
		static constexpr const char* kGust[kSwordKinds] = { "CurseOfAlduin\\fx\\flame_gust.nif", "CurseOfAlduin\\fx\\frost_gust.nif",
			"CurseOfAlduin\\fx\\shock_gust.nif", "CurseOfAlduin\\fx\\sun_gust.nif", "CurseOfAlduin\\fx\\arcane_gust.nif",
			"CurseOfAlduin\\fx\\gale_gust.nif" };
		const RE::NiPoint3 hand = AlchFrom();
		Gun::SlashSpec g;
		g.model = kGust[a_k];
		g.from = hand, g.dir = fwd, g.keepFrom = true, g.keepRoll = true;
		g.speed = reach * 2.6f, g.range = reach + 40.0f, g.radius = 1.0f, g.share = 0.0f, g.damage = 0.0f, g.scale = 1.0f + 0.15f * static_cast<float>(t);
		g.bolt = true, g.throughWorld = true;
		Gun::Slash(g);
		const RE::NiPoint3 end = p->GetPosition() + fwd * reach + RE::NiPoint3{ 0, 0, 80.0f };
		if (a_k == kGaleTouch) {
			for (int i = 0; i < 3; ++i) Gun::Motes(3, p->GetPosition() + fwd * (reach * (0.35f + 0.3f * static_cast<float>(i))), 0.5f + 0.1f * static_cast<float>(t), 0.7f);
		} else {
			if (a_k == kShockTouch) Gun::LightningArc(hand, end, 0.0f);   // (Thunderclap: one heavy bolt from the palm)
			Gun::ElemBurst(kSwordElem[a_k], end, 0.3f + 0.08f * static_cast<float>(t), 0.12f, 0.45f);   // (the scorch, the rime, the flash...)
		}
	}
	static constexpr gen::Sound kSnd[kSwordKinds] = { gen::Sound::sx_imp_fire, gen::Sound::sx_imp_frost, gen::Sound::sx_imp_shock,
		gen::Sound::sx_imp_sun, gen::Sound::sx_imp_arcane, gen::Sound::sx_imp_wind };
	Gun::Sfx(kSnd[a_k], &at, 0.85f, 0.1f);
	const float share = 0.35f * AlchPow(t);
	int n = 0;
	for (auto* f : NearFoes(p->GetPosition() + fwd * (reach * 0.5f), reach * 0.6f + 60.0f, 16)) {
		RE::NiPoint3 to = f->GetPosition() - p->GetPosition();
		to.z = 0.0f;
		const float d = to.Length();
		if (d > reach + 40.0f || (d > 60.0f && (to.x * fwd.x + to.y * fwd.y) / d < 0.35f)) continue;   // (before you: a wide cone)
		SwordTouch(f, a_k, t, share, true);
		if (a_k != kGaleTouch) Gun::ElemBurst(kSwordElem[a_k], Gun::FoeCentre(f), 0.28f + 0.04f * static_cast<float>(t), 0.08f, 0.4f);   // (the wind's mark is its gust and the throw)
		++n;
	}
	if (a_k == kFlameTouch && t >= 3) {   // (Legendary: the ground alight 3 s - the Fire Salts' own burning patch)
		const RE::NiPoint3 g = p->GetPosition() + fwd * (reach * 0.6f);
		Gun::QueueFx(AlchFx(kFireSalts, "patch"), g, 1.0f, 0.1f, 3.0f, true);
		g_alchPatches.push_back({ g, 0.0f, 3.0f, 0.0f, 170.0f, t, kFireSalts, 1.0f });
	}
	logger::info("spellsword: {} (tier {}) struck {}", kSwordName[a_k], t, n);
}
bool SwordCast(RE::FormID a_spell)
{
	const int k = SwordKindOf(a_spell);
	if (k < 0) return false;
	AlchHandFor(a_spell);
	SwordPalm(k);
	return true;
}

// (Noah, Dec 18, 18:33: the Spellsword's signature - "holding any spell in the opposite hand Imbues its power in the spellbound rapier
// sword. Only that sword.") the Spellbound Rapier is the only blade that takes the touch
bool IsSpellboundRapier(const RE::TESObjectWEAP* a_w)
{
	if (!a_w || !a_w->GetModel()) return false;
	std::string m(a_w->GetModel());
	std::transform(m.begin(), m.end(), m.begin(), ::tolower);
	return m.find("rapier") != std::string::npos;
}
// the touch held while the Rapier is in the other hand: which (-1 none)
int SwordImbued()
{
	auto* p = RE::PlayerCharacter::GetSingleton();
	if (!p) return -1;
	for (bool left : { true, false }) {
		auto* f = p->GetEquippedObject(left);
		const int k = f ? SwordKindOf(f->GetFormID()) : -1;
		if (k < 0) continue;
		auto* o = p->GetEquippedObject(!left);
		auto* w = o ? o->As<RE::TESObjectWEAP>() : nullptr;
		if (IsSpellboundRapier(w)) return k;
	}
	return -1;
}
// (the imbued blade) each of its hits carries the touch: its element and a share that grows each tier
void SwordImbueHit(RE::Actor* a_target, const RE::TESForm* a_src, bool a_power)
{
	auto* w = a_src ? a_src->As<RE::TESObjectWEAP>() : nullptr;
	if (!a_target || !IsSpellboundRapier(w)) return;
	const int k = SwordImbued();
	if (k < 0) return;
	const int t = SwordTier(k);
	SwordTouch(a_target, k, t, (a_power ? 0.12f : 0.06f) * AlchPow(t), false);
	// (Dec 16, "How imbue feels") the element answers each cut where it lands, a heavy's twice the size, and with its own sound
	if (k == kGaleTouch) Gun::Motes(3, a_target->GetPosition(), (0.3f + 0.05f * static_cast<float>(t)) * (a_power ? 1.7f : 1.0f), 0.5f);   // (wind: dust off the struck, no card)
	else Gun::ElemBurst(kSwordElem[k], Gun::FoeCentre(a_target), (0.2f + 0.05f * static_cast<float>(t)) * (a_power ? 1.7f : 1.0f), 0.0f, 0.35f);
	static constexpr gen::Sound kHitSnd[kSwordKinds] = { gen::Sound::sx_imp_fire, gen::Sound::sx_imp_frost, gen::Sound::sx_imp_shock,
		gen::Sound::sx_imp_sun, gen::Sound::sx_imp_arcane, gen::Sound::sx_imp_wind };
	const RE::NiPoint3 at = Gun::FoeCentre(a_target);
	Gun::Sfx(kHitSnd[k], &at, a_power ? 0.6f : 0.4f, 0.15f);
}

// (Noah, Dec 16, his pick "Element along the edge": any weapon carries the element on its blade, as the Spellbound Rapier does) while a
// touch is held beside a drawn blade, the touch's own effect model (tools/imbuefx.py: real Skyrim particle systems emitted along a
// line) hangs on that hand's weapon node - set at the blade's guard and stretched to its length - in first and third person alike. The
// Rapier carries its own element looks in its model (src/WeaponFx.cpp, Classes::SpellswordElement), so it gets none of these.
struct ImbueLook
{
	std::array<RE::NiPointer<RE::NiAVObject>, 2> obj{};
	int                                         k = -1, t = -1;
	std::array<float, 2>                        len{ 0.0f, 0.0f };
};
ImbueLook g_imbueLook;
void TickImbueLook()
{
	auto* p = RE::PlayerCharacter::GetSingleton();
	if (!p) return;
	int  k = -1;
	bool bladeLeft = false;
	const RE::TESObjectWEAP* blade = nullptr;
	for (bool left : { true, false }) {
		auto* f = p->GetEquippedObject(left);
		const int kk = f ? SwordKindOf(f->GetFormID()) : -1;
		if (kk < 0) continue;
		auto* o = p->GetEquippedObject(!left);
		auto* w = o ? o->As<RE::TESObjectWEAP>() : nullptr;
		if (w && !w->IsBow() && !w->IsCrossbow() && !w->IsStaff()) k = kk, bladeLeft = !left, blade = w;
		break;
	}
	if (blade) {   // (the Rapier: its own looks)
		std::string m(blade->GetModel() ? blade->GetModel() : "");
		std::transform(m.begin(), m.end(), m.begin(), ::tolower);
		if (m.find("rapier") != std::string::npos) k = -1;
		k = -1;   // (Dec 18: only the Rapier imbues now, and it carries its own looks - no other blade wears a touch)
	}
	const bool show = k >= 0 && p->AsActorState()->IsWeaponDrawn() && !p->IsDead();
	const int  t = show ? SwordTier(k) : -1;
	if (!show || k != g_imbueLook.k) {
		for (auto& o : g_imbueLook.obj) if (o && o->parent) o->parent->DetachChild2(o.get());
		if (!show) {
			if (g_imbueLook.k >= 0) logger::info("spellsword: the imbued look put out");
			g_imbueLook = {};
			return;
		}
		static constexpr const char* kKey[kSwordKinds] = { "flame", "frost", "shock", "sun", "arcane", "gale" };
		for (auto& o : g_imbueLook.obj) o = Gun::LoadModel(fmt::format("CurseOfAlduin\\fx\\imbue_{}.nif", kKey[k]));
		g_imbueLook.k = k, g_imbueLook.len = { 0.0f, 0.0f };
		// the blade takes the element: a small flare where the hand holds it, and the touch's own sound
		if (k != kGaleTouch) Gun::ElemBurst(kSwordElem[k], AlchFrom(), 0.25f, 0.0f, 0.35f);
		static constexpr gen::Sound kSnd[kSwordKinds] = { gen::Sound::sx_imp_fire, gen::Sound::sx_imp_frost, gen::Sound::sx_imp_shock,
			gen::Sound::sx_imp_sun, gen::Sound::sx_imp_arcane, gen::Sound::sx_imp_wind };
		Gun::Sfx(kSnd[k], nullptr, 0.35f, 0.1f);
		logger::info("spellsword: {} laid along the {} ({} hand)", kSwordName[k], blade->GetName(), bladeLeft ? "left" : "right");
	}
	g_imbueLook.t = t;
	for (int v = 0; v < 2; ++v) {
		auto& o = g_imbueLook.obj[v];
		auto* root = p->Get3D(v == 1);
		auto* wn = root ? root->GetObjectByName(bladeLeft ? "SHIELD" : "WEAPON") : nullptr;
		auto* node = wn ? wn->AsNode() : nullptr;
		if (!o || !node) {
			if (o && o->parent) o->parent->DetachChild2(o.get());
			continue;
		}
		// the blade's length read off the model: the far end of its parts along +Y (our own look left out)
		float tip = 0.0f;
		const auto& W = node->world;
		for (auto& ch : node->GetChildren()) {
			if (!ch || ch.get() == o.get() || ch->worldBound.radius < 3.0f || ch->worldBound.radius > 250.0f) continue;
			const RE::NiPoint3 local = (W.rotate.Transpose() * (ch->worldBound.center - W.translate)) / std::max(0.01f, W.scale);
			tip = std::max(tip, local.y + ch->worldBound.radius / std::max(0.01f, W.scale) * 0.85f);
		}
		if (tip > 15.0f && std::abs(tip - g_imbueLook.len[v]) > 2.0f) g_imbueLook.len[v] = tip;
		const float L = g_imbueLook.len[v] > 15.0f ? g_imbueLook.len[v] : 80.0f;
		if (o->parent != node) {
			if (o->parent) o->parent->DetachChild2(o.get());
			node->AttachChild(o.get(), true);
		}
		const float guard = 0.22f * L;
		o->local.rotate = RE::NiMatrix3{};
		o->local.translate = RE::NiPoint3{ 0.0f, guard, 0.0f };
		o->local.scale = std::clamp((L - guard) / 100.0f, 0.35f, 2.0f) * (0.85f + 0.08f * static_cast<float>(std::max(0, t)));   // (a little fuller each tier)
		RE::NiUpdateData u;
		u.time = 0.0f;
		o->Update(u);
	}
}

// (once) the six touches cast with Skyrim's own sounds: Flames', Frostbite's, Sparks', Sun Fire's, Firebolt's, Frostbite's
void SwordPatch()
{
	static bool done = false;
	if (done || !SwordSpell(0)) return;
	done = true;
	constexpr RE::FormID kSrc[kSwordKinds] = { 0x00012FCD, 0x0002B96B, 0x0002DD2A, 0x00012FD0, 0x00012FD0, 0x0002B96B };
	for (int k = 0; k < kSwordKinds; ++k) {
		auto* sp = SwordSpell(k);
		auto* me = sp && !sp->effects.empty() && sp->effects[0] ? sp->effects[0]->baseEffect : nullptr;
		auto* src = RE::TESForm::LookupByID<RE::SpellItem>(kSrc[k]);
		auto* sm = src && !src->effects.empty() && src->effects[0] ? src->effects[0]->baseEffect : nullptr;
		if (!me || !sm) continue;
		me->effectSounds = sm->effectSounds;
		me->data.castingSoundLevel = sm->data.castingSoundLevel;
	}
}
void TickSwordSpells(float)
{
	SwordPatch();
	TickImbueLook();
}
