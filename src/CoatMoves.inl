// (Noah, Dec 24, 10:51: "The alchemist class sickle needs new abilities depending on which magic oil its coated with" - "Looks great use those") what the sickle's light (from Tier II, every 2 s)
// and heavy (Legendary, every 5 s) do while a poison is on the blade, in the Acid Ball's and Acid Shockwave's places. Their looks are src/CoatFx.inl. The numbers he picked: 8 m line; every
// bleeding one within 8 m, half its health; two more; 5 m, 5 s, those inside take crits; 8 m burning line, 4 s; 5 m, 5 s; two more; 6 m, 5% each; one, 2 s; 5 m, 2 s, bosses only slowed; three,
// 5 s; 6 m, 6 s, then they explode. (Each light blow's own hurt is the Acid Ball's quarter or less, each heavy's no more than the Shockwave's half: mine, for him to overrule.)
RE::Actor* Live(const RE::ActorHandle& a_h) { auto a = a_h.get(); return a && !a->IsDead() && a->Is3DLoaded() ? a.get() : nullptr; }
void AfterOn(RE::Actor* a_f, float a_secs, std::function<void(RE::Actor*)> a_do)
{
	if (a_f) Tasks::Later(std::max(0.0f, a_secs), [h = a_f->GetHandle(), a_do] { if (auto* a = Live(h)) a_do(a); });
}
// the dead along a line ahead of you, nearest first
std::vector<std::pair<float, RE::Actor*>> InLine(const RE::NiPoint3& a_from, const RE::NiPoint3& a_dir, float a_len, float a_wide)
{
	std::vector<std::pair<float, RE::Actor*>> v;
	for (auto* f : NearFoes(a_from, a_len + 120.0f, 40)) {
		if (!f) continue;
		const RE::NiPoint3 d = Gun::FoeCentre(f) - a_from;
		const float s = d.Dot(a_dir), off = (d - a_dir * s).Length();
		if (s > -30.0f && s < a_len + 30.0f && off < a_wide) v.emplace_back(std::max(0.0f, s), f);
	}
	std::sort(v.begin(), v.end(), [](const auto& a, const auto& b) { return a.first < b.first; });
	return v;
}
void SeizeOne(RE::Actor* a_f, float a_secs)
{
	if (!a_f || a_f->IsDead()) return;
	if (Director::IsBoss(a_f)) { Slow(a_f, a_secs); return; }   // (bosses only slowed)
	Gun::Hold(a_f, a_secs);
	Gun::MarkDebuff(a_f, Gun::kDebuffParalysis, a_secs);
	Gun::CoatSeize(a_f, a_secs, 0.0f);
}
void Madden(RE::Actor* a_f, float a_secs, int a_t)
{
	if (!a_f || a_f->IsDead() || Director::IsBoss(a_f)) return;
	Director::Frenzy(a_f, a_secs);
	Gun::MarkDebuff(a_f, Gun::kDebuffFrenzy, a_secs);
	auto& m = g_frenzied[a_f->GetFormID()];
	m.until = g_alchClock + a_secs, m.tier = std::max(m.tier, a_t);
	Gun::CoatMad(a_f, a_secs);
}
void HealShare(float a_share)
{
	if (auto* p = RE::PlayerCharacter::GetSingleton()) p->AsActorValueOwner()->RestoreActorValue(RE::ActorValue::kHealth, p->AsActorValueOwner()->GetPermanentActorValue(RE::ActorValue::kHealth) * a_share);
}
// a patch of ground that goes on hurting: its shape asked of each one close, twice a second
void Ground2s(const RE::NiPoint3& a_at, float a_reach, float a_first, float a_secs, std::function<bool(const RE::NiPoint3&)> a_in, std::function<void(RE::Actor*)> a_do)
{
	for (float t = a_first; t < a_secs; t += 0.5f) Tasks::Later(t, [=] { for (auto* f : NearFoes(a_at, a_reach, 32)) if (f && !f->IsDead() && a_in(f->GetPosition())) a_do(f); });
}
void CoatLight(int k, int a_ct, float pw, const RE::NiPoint3& me)
{
	RE::NiPoint3 from = Gun::SwingFrom();
	from.z = std::max(from.z, me.z + 80.0f);
	RE::NiPoint3 dir = Gun::CrosshairPoint(2100.0f) - from;
	if (dir.Length() < 50.0f) dir = Gun::SwingDir();
	dir.Unitize();
	// the one you look at, or the nearest ahead of you
	const auto aimed = [&](float a_far) -> RE::Actor* {
		if (auto l = InLine(from, dir, a_far, 70.0f); !l.empty()) return l.front().second;
		RE::Actor* best = nullptr;
		float      b = 0.55f;
		for (auto* f : NearFoes(from, a_far, 24)) {
			if (!f || f->IsDead()) continue;
			RE::NiPoint3 d = Gun::FoeCentre(f) - from;
			d.Unitize();
			if (const float c = d.Dot(dir); c > b) b = c, best = f;
		}
		return best;
	};
	const auto andNear = [&](RE::Actor* a_first, float a_r, std::size_t a_n) {
		std::vector<RE::Actor*> v;
		if (!a_first) return v;
		v.push_back(a_first);
		for (auto* f : NearFoes(a_first->GetPosition(), a_r, 12)) if (f && f != a_first && !f->IsDead() && v.size() < a_n) v.push_back(f);
		return v;
	};
	switch (k) {
	case kBleed: {
		const float len = std::min(560.0f, Gun::ClearAhead(from, dir, 560.0f));
		Gun::CoatCrescent(from, dir, len);
		for (const auto& [away, f] : InLine(from, dir, len, 140.0f)) AfterOn(f, Gun::CoatCrescentAt(away), [pw, k, a_ct](RE::Actor* a) { Gun::CoatBloodHit(a), PoisonTouch(a, k, a_ct), Gun::Knock(a, 0.25f), Gun::HurtOne(a, 0.25f * pw); });
		break;
	}
	case kWeakness: {
		const auto v = andNear(aimed(1050.0f), 500.0f, 3);
		if (v.empty()) return;
		Gun::CoatFlies(from, v);
		for (int i = 0; i < static_cast<int>(v.size()); ++i)
			for (int n = 0; n < 3; ++n) AfterOn(v[i], Gun::CoatFliesAt(i) + 0.25f * static_cast<float>(n), [pw, k, a_ct, n](RE::Actor* a) { if (n == 0) Gun::CoatRotHit(a), PoisonTouch(a, k, a_ct), Gun::Knock(a, 0.2f); Gun::HurtOne(a, 0.08f * pw); });
		break;
	}
	case kFireOil: {
		RE::NiPoint3 fl{ dir.x, dir.y, 0 };
		fl.Unitize();
		const float len = std::max(70.0f, std::min(560.0f, Gun::ClearAhead(from, fl, 560.0f)));
		Gun::CoatOil(from, me, dir, len, 4.0f);
		for (const auto& [away, f] : InLine(me + RE::NiPoint3{ 0, 0, 70.0f }, fl, len, 85.0f)) AfterOn(f, Gun::CoatOilAt(away), [pw, a_ct](RE::Actor* a) { SetAlight(a, a_ct), Gun::Knock(a, 0.2f), Gun::HurtOne(a, 0.15f * pw); });
		Ground2s(me + fl * (len * 0.5f), len * 0.5f + 90.0f, 0.75f, 4.2f, [me, fl, len](const RE::NiPoint3& p) {
			const RE::NiPoint3 d{ p.x - me.x, p.y - me.y, 0 };
			const float s = d.Dot(fl);
			return s > 0 && s < len + 20.0f && (d - fl * s).Length() < 70.0f && std::abs(p.z - me.z) < 160.0f;
		}, [pw, a_ct](RE::Actor* a) { SetAlight(a, a_ct), Gun::HurtOne(a, 0.03f * pw); });
		break;
	}
	case kDrain: {
		const auto v = andNear(aimed(560.0f), 420.0f, 3);
		if (v.empty()) return;
		Gun::CoatLash([] { return Gun::SickleTip(); }, v);
		for (int i = 0; i < static_cast<int>(v.size()); ++i)
			for (int n = 0; n < 4; ++n) AfterOn(v[i], Gun::CoatLashAt(i) + 0.28f * static_cast<float>(n), [pw, k, a_ct, n](RE::Actor* a) { if (n < 2) PoisonTouch(a, k, a_ct); if (n == 0) Gun::Knock(a, 0.35f); Gun::HurtOne(a, 0.06f * pw); });
		break;
	}
	case kParalysis: {
		auto* f = aimed(1750.0f);
		const RE::NiPoint3 to = from + dir * std::min(1400.0f, Gun::ClearAhead(from, dir, 1400.0f));
		const bool boss = f && Director::IsBoss(f);
		Gun::CoatStinger(from, f, to, boss ? 0.6f : 2.0f, [h = f ? f->GetHandle() : RE::ActorHandle{}, pw] { if (auto* a = Live(h)) SeizeOne(a, 2.0f), Gun::HurtOne(a, 0.20f * pw); });
		break;
	}
	case kFrenzy: {
		auto* f = aimed(1400.0f);
		const RE::NiPoint3 to = f ? Gun::FoeCentre(f) : from + dir * std::min(900.0f, Gun::ClearAhead(from, dir, 900.0f));
		Gun::CoatSpore(from, to, [a_ct, pw](const RE::NiPoint3& a_at) { int n = 0; for (auto* a : NearFoes(a_at, 350.0f, 12)) if (a && !a->IsDead() && !Director::IsBoss(a) && n++ < 3) Madden(a, 5.0f, a_ct), Gun::HurtOne(a, 0.08f * pw); });
		break;
	}
	default: break;
	}
	logger::info("moves: the sickle's light, {} on the blade", kAlchName[k]);
}
void CoatHeavy(int k, int a_ct, float pw, const RE::NiPoint3& me)
{
	const float w = Perks::FlaskRadiusMult();   // (Volatile Acid: a quarter wider, seen and felt)
	const auto  away = [me](RE::Actor* a) { const auto p = a->GetPosition(); return std::hypot(p.x - me.x, p.y - me.y); };
	switch (k) {
	case kBleed:
		Gun::CoatVeins(me, w);
		for (auto* f : NearFoes(me, 560.0f * w, 40)) {
			if (!f || f->IsDead()) continue;
			auto it = g_bleeding.find(f->GetFormID());
			if (it == g_bleeding.end() || it->second.until <= g_alchClock) continue;   // (only what is already bleeding)
			AfterOn(f, Gun::CoatVeinsAt(away(f) / w), [pw](RE::Actor* a) { Gun::CoatVeinBurst(a), Gun::Knock(a, 0.4f), Gun::HurtOne(a, 0.5f * std::max(1.0f, pw)); });
		}
		break;
	case kWeakness: {
		Gun::CoatRot(me, w, 5.0f);
		const float r = 350.0f * w;
		Ground2s(me, r, 0.15f, 5.0f, [](const RE::NiPoint3&) { return true; }, [pw, a_ct](RE::Actor* a) {
			Weaken(a, a_ct);
			auto& m = g_critWeak[a->GetFormID()];   // (those inside take crits)
			m.until = std::max(m.until, g_alchClock + 0.9f), m.tier = a_ct;
			Gun::HurtOne(a, 0.04f * pw);
		});
		break;
	}
	case kFireOil: {
		Gun::CoatRing(me, w, 5.0f);
		for (auto* f : NearFoes(me, 350.0f * w, 32)) if (f) AfterOn(f, Gun::CoatRingAt(away(f) / w), [pw, a_ct](RE::Actor* a) { SetAlight(a, a_ct), Gun::Knock(a, 0.35f), Gun::HurtOne(a, 0.30f * pw); });
		Ground2s(me, 420.0f * w, 0.6f, 5.3f, [me, w](const RE::NiPoint3& p) { const float d = std::hypot(p.x - me.x, p.y - me.y); return std::abs(d - 330.0f * w) < 55.0f; }, [pw, a_ct](RE::Actor* a) { SetAlight(a, a_ct), Gun::HurtOne(a, 0.05f * pw); });
		break;
	}
	case kDrain: {
		std::vector<RE::Actor*> v;
		for (auto* f : NearFoes(me, 420.0f * w, 24)) if (f && !f->IsDead()) v.push_back(f);
		Gun::CoatFeast(me, w, v);
		for (auto* f : v) AfterOn(f, 0.15f, [pw, k, a_ct](RE::Actor* a) { PoisonTouch(a, k, a_ct), Gun::Knock(a, 0.3f), Gun::HurtOne(a, 0.35f * pw); });
		if (const int n = static_cast<int>(v.size())) Tasks::Later(Gun::CoatFeastArrive(), [n] { HealShare(0.05f * static_cast<float>(n)); });   // (5% for each)
		break;
	}
	case kParalysis:
		Gun::CoatLockdown(me, w, 2.0f);
		for (auto* f : NearFoes(me, 350.0f * w, 32)) if (f) AfterOn(f, Gun::CoatLockAt(away(f) / w), [pw](RE::Actor* a) { SeizeOne(a, 2.0f), Gun::HurtOne(a, 0.15f * pw); });
		break;
	case kFrenzy:
		Gun::CoatRiot(me, w, 6.0f);
		for (int i = 0; auto* f : NearFoes(me, 420.0f * w, 32)) {
			if (!f || f->IsDead()) continue;
			const float t = Gun::CoatRiotAt(away(f) / w);
			AfterOn(f, t, [a_ct](RE::Actor* a) { Madden(a, 6.0f, a_ct), Gun::Knock(a, 0.2f); });
			AfterOn(f, 6.0f + 0.13f * static_cast<float>(i++ % 5), [pw](RE::Actor* a) {   // (six seconds later the maddened burst)
				if (Director::IsBoss(a)) return;
				const RE::NiPoint3 at = a->GetPosition();
				Gun::CoatRiotBurst(a);
				Gun::HurtOne(a, 0.6f * std::max(1.0f, pw));
				for (auto* o : NearFoes(at, 180.0f, 8)) if (o && o != a && !o->IsDead()) Gun::HurtOne(o, 0.2f * pw);
			});
		}
		break;
	default: break;
	}
	logger::info("moves: the sickle's heavy, {} on the blade", kAlchName[k]);
}
