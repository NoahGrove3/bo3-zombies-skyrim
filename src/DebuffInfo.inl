// (Noah, Dec 18, 18:42: "any weapon that causes the debuff effect should have that little icon next to what the debuff does and how long
// it lasts, as well as the name of the debuff in the weapons card in the inventory, so that players know what the icons mean" - his picks:
// on weapon cards, spell cards and a legend page; the times "your real time" - the Alchemist's +10 s shown when you are one)
// Each debuff's name and what it does, in Gun::DebuffKind order, and which of our weapons and spells lay which, for how long.
// Included by Hud.cpp before HudMenus.inl.

struct DebuffName { const char* name; const char* does; };
constexpr DebuffName kDebuffNames[Gun::kDebuffKinds] = {
	{ "Burning", "Fire burns them over time" },
	{ "Slowed", "They move at half speed" },
	{ "Shocked", "Jolted by lightning" },
	{ "Poisoned", "Poison eats at them over time" },
	{ "Weakened", "They take more damage" },
	{ "Drained", "Their life flows to you" },
	{ "Acid", "Acid eats at them over time" },
	{ "Shadowflame", "Violet fire: twice a burn's damage" },
	{ "Bleed", "They bleed over time" },
	{ "Paralysis", "They can't move or strike" },
	{ "Frenzy", "They turn on their own kind" },
	{ "Death Mark", "They take 25% more damage" },
	{ "Frozen", "Frozen solid where they stand" },
	{ "Golden Fire", "Golden flame: twice a burn's damage" },   // (Dec 20, the Dragon Slayer)
};
struct DebuffLine { int kind; float secs; };   // (secs 0: while the strike or beam holds)
// the base times, from the code that lays them (src/Gun.cpp, Classes.cpp, AlchSpells.inl, Tablet.cpp ...)
struct DebuffSource { const char* name; std::array<DebuffLine, 6> lines; int n; };
constexpr DebuffSource kDebuffSources[] = {
	{ "Necromancer's Scythe", { { { Gun::kDebuffMark, 10.0f } } }, 1 },
	{ "Bonelord's Greatblade", { { { Gun::kDebuffShadow, 4.0f } } }, 1 },
	{ "Catalyst Wand", { { { Gun::kDebuffBleed, 5.0f }, { Gun::kDebuffWeak, 5.0f }, { Gun::kDebuffFire, 4.0f }, { Gun::kDebuffDrain, 2.0f }, { Gun::kDebuffParalysis, 1.5f }, { Gun::kDebuffFrenzy, 6.0f } } }, 6 },   // (Dec 21: the six blade poisons)
	{ "Alduin's Bane", { { { Gun::kDebuffFire, 4.0f } } }, 1 },
	{ "Dragon Slayer", { { { Gun::kDebuffGold, 5.0f } } }, 1 },   // (Dec 20: the Golden Fire - and twice the damage to dragons)
	{ "Javelin", { { { Gun::kDebuffFrost, 5.0f } } }, 1 },
	{ "Carian Wand", { { { Gun::kDebuffWeak, 4.0f } } }, 1 },
	{ "Gravebell", { { { Gun::kDebuffFrozen, 1.5f } } }, 1 },
	{ "Rimewick", { { { Gun::kDebuffFrozen, 3.0f } } }, 1 },
	{ "Eclipse", { { { Gun::kDebuffFrozen, 1.2f }, { Gun::kDebuffFire, 4.0f } } }, 2 },
	{ "Wyrmtooth", { { { Gun::kDebuffBleed, 4.0f } } }, 1 },
	{ "Riverstone", { { { Gun::kDebuffFrost, 4.0f } } }, 1 },
	{ "Soulrender", { { { Gun::kDebuffDrain, 3.0f } } }, 1 },
	{ "Mace of the Bound", { { { Gun::kDebuffShadow, 4.0f } } }, 1 },
	{ "Whisper Edge", { { { Gun::kDebuffBleed, 4.0f } } }, 1 },
	{ "Voice of the Mountain", { { { Gun::kDebuffFrost, 4.0f } } }, 1 },
	{ "Giant's Toe Club", { { { Gun::kDebuffWeak, 4.0f } } }, 1 },
	{ "Ward-Shield", { { { Gun::kDebuffParalysis, 1.0f } } }, 1 },
	{ "Cinderclaws", { { { Gun::kDebuffFire, 4.0f } } }, 1 },
	{ "Piston Lance", { { { Gun::kDebuffFrozen, 4.0f } } }, 1 },
	{ "Hagraven's Fetish", { { { Gun::kDebuffFire, 4.0f } } }, 1 },
	{ "Keyhammer", { { { Gun::kDebuffParalysis, 2.0f } } }, 1 },
	{ "Mistblade", { { { Gun::kDebuffFrost, 3.0f } } }, 1 },
	{ "Glacier", { { { Gun::kDebuffFrozen, 3.0f } } }, 1 },
	{ "Storm Blade", { { { Gun::kDebuffShock, 1.5f } } }, 1 },
	{ "Sacrifice Knife", { { { Gun::kDebuffPoison, 4.0f } } }, 1 },
	{ "Grief Blade", { { { Gun::kDebuffWeak, 8.0f }, { Gun::kDebuffFrost, 8.0f } } }, 2 },
	{ "Sealbreaker", { { { Gun::kDebuffWeak, 8.0f } } }, 1 },
	{ "Nightcaller", { { { Gun::kDebuffParalysis, 1.5f }, { Gun::kDebuffFrost, 6.0f } } }, 2 },
	// spells
	{ "Fireball", { { { Gun::kDebuffFire, 4.0f } } }, 1 },
	{ "Ice Lance", { { { Gun::kDebuffFrost, 10.0f }, { Gun::kDebuffFrozen, 2.0f } } }, 2 },
	{ "Chain Lightning", { { { Gun::kDebuffShock, 0.0f } } }, 1 },
	{ "Arcane Missiles", { { { Gun::kDebuffWeak, 4.0f } } }, 1 },
	{ "Sunbeam", { { { Gun::kDebuffFire, 4.0f } } }, 1 },
	{ "Void Rift", { { { Gun::kDebuffShadow, 4.0f } } }, 1 },
	{ "Flame Touch", { { { Gun::kDebuffFire, 4.0f } } }, 1 },
	{ "Frost Touch", { { { Gun::kDebuffFrost, 10.0f }, { Gun::kDebuffFrozen, 2.0f } } }, 2 },
	{ "Shock Touch", { { { Gun::kDebuffShock, 1.5f } } }, 1 },
	{ "Arcane Touch", { { { Gun::kDebuffWeak, 5.0f } } }, 1 },
	{ "Sun Touch", { { { Gun::kDebuffFire, 4.0f } } }, 1 },
	{ "Gale Touch", { { { Gun::kDebuffFrost, 3.0f } } }, 1 },
	{ "Bleed", { { { Gun::kDebuffBleed, 5.0f } } }, 1 },
	{ "Weakness", { { { Gun::kDebuffWeak, 5.0f } } }, 1 },
	{ "Fire Oil", { { { Gun::kDebuffFire, 4.0f } } }, 1 },
	{ "Drain", { { { Gun::kDebuffDrain, 2.0f } } }, 1 },
	{ "Paralysis", { { { Gun::kDebuffParalysis, 1.5f } } }, 1 },
	{ "Frenzy", { { { Gun::kDebuffFrenzy, 6.0f } } }, 1 },
};
// what a weapon or spell of ours lays: the sickle its coat (or its acid), the Rapier the touch beside it, the rest from the table
std::vector<DebuffLine> DebuffsOfItem(RE::TESForm* a_f)
{
	std::vector<DebuffLine> out;
	if (!a_f) return out;
	const std::string_view nm = a_f->GetName() ? a_f->GetName() : "";
	if (nm.empty()) return out;
	if (a_f->IsWeapon() && Classes::SwordClass(a_f) == 2) {   // (the Herbalist's Sickle)
		static constexpr int kCoatKind[6] = { Gun::kDebuffBleed, Gun::kDebuffWeak, Gun::kDebuffFire, Gun::kDebuffDrain, Gun::kDebuffParalysis, Gun::kDebuffFrenzy };
		static constexpr float kCoatSecs[6] = { 5.0f, 5.0f, 4.0f, 2.0f, 1.5f, 6.0f };
		const int c = Classes::SickleCoat();
		if (c >= 0 && c < 6) out.push_back({ kCoatKind[c], kCoatSecs[c] });
		else out.push_back({ Gun::kDebuffAcid, 5.0f });
		return out;
	}
	for (const auto& s : kDebuffSources)
		if (nm.find(s.name) != std::string_view::npos) {
			for (int i = 0; i < s.n; ++i) out.push_back(s.lines[i]);
			break;
		}
	return out;
}
// "Burning 14 s (+10 Alchemist)" / "Paralysis 1.5 s"
std::string DebuffTime(const DebuffLine& a_l)
{
	if (a_l.secs <= 0.0f) return "while it holds";
	const float extra = Gun::DebuffExtra(a_l.kind);
	const auto fmtS = [](float s) { return std::abs(s - std::round(s)) < 0.05f ? fmt::format("{:.0f} s", s) : fmt::format("{:.1f} s", s); };
	return extra > 0 ? fmt::format("{} (+{:.0f} Alchemist)", fmtS(a_l.secs + extra), extra) : fmtS(a_l.secs);
}
// the rows on a card: his emblem, the debuff's name, what it does, and how long - from a_top down; the height used
float DrawDebuffRows(ImDrawList* dl, const std::vector<DebuffLine>& a_lines, float a_x0, float a_x1, float a_top, float u)
{
	if (a_lines.empty()) return 0.0f;
	const float rh = 1.75f * u, r = 0.7f * u;
	if (a_lines.size() > 2) {   // (Dec 23, seen in game: six rows of them covered the Catalyst Wand's own model) more than two: their emblems in one line, each its time under it
		const float step = (a_x1 - a_x0) * 1.35f / static_cast<float>(a_lines.size()), hh = 2.8f * u, mid = (a_x0 + a_x1) * 0.5f;
		dl->AddRectFilledMultiColor({ a_x0, a_top }, { mid, a_top + hh }, IM_COL32(12, 7, 4, 0), IM_COL32(12, 7, 4, 200), IM_COL32(12, 7, 4, 200), IM_COL32(12, 7, 4, 0));
		dl->AddRectFilledMultiColor({ mid, a_top }, { a_x1, a_top + hh }, IM_COL32(12, 7, 4, 200), IM_COL32(12, 7, 4, 0), IM_COL32(12, 7, 4, 0), IM_COL32(12, 7, 4, 200));
		for (std::size_t i = 0; i < a_lines.size(); ++i) {
			const auto& l = a_lines[i];
			if (l.kind < 0 || l.kind >= Gun::kDebuffKinds) continue;
			const ImVec2 c{ mid + (static_cast<float>(i) - (static_cast<float>(a_lines.size()) - 1) * 0.5f) * step, a_top + 1.0f * u };
			if (g_debuffIcons) {
				const float u0 = static_cast<float>(l.kind % 4) * 0.25f, v0 = static_cast<float>(l.kind / 4) * 0.25f, q = 0.82f * u;
				dl->AddImage(ImTextureID(reinterpret_cast<std::uintptr_t>(g_debuffIcons)), { c.x - q, c.y - q }, { c.x + q, c.y + q }, { u0, v0 }, { u0 + 0.25f, v0 + 0.25f });
			}
			const float x = Gun::DebuffExtra(l.kind) + l.secs;
			TTextC(dl, HF(), 0.62f * u, c.x, a_top + 1.95f * u, kTGold, l.secs <= 0 ? std::string("held") : fmt::format("{:g} s", std::round(x * 10) / 10));
		}
		return hh;
	}
	const float h = rh * static_cast<float>(a_lines.size()) + 0.4f * u;
	dl->AddRectFilledMultiColor({ a_x0, a_top }, { a_x1, a_top + h }, IM_COL32(12, 7, 4, 0), IM_COL32(12, 7, 4, 200), IM_COL32(12, 7, 4, 200), IM_COL32(12, 7, 4, 0));
	float y = a_top + 0.2f * u;
	for (const auto& l : a_lines) {
		if (l.kind < 0 || l.kind >= Gun::kDebuffKinds) continue;
		const ImVec2 c{ a_x0 + 1.0f * u + r, y + rh * 0.5f };
		if (g_debuffIcons) {
			const float u0 = static_cast<float>(l.kind % 4) * 0.25f, v0 = static_cast<float>(l.kind / 4) * 0.25f;
			dl->AddImage(ImTextureID(reinterpret_cast<std::uintptr_t>(g_debuffIcons)), { c.x - r, c.y - r }, { c.x + r, c.y + r }, { u0, v0 }, { u0 + 0.25f, v0 + 0.25f });
		}
		const float tx = c.x + r + 0.6f * u;
		TText(dl, HFB(), 0.78f * u, { tx, y + 0.12f * u }, kTInk, kDebuffNames[l.kind].name);
		TText(dl, Inter(), 0.58f * u, { tx, y + 0.95f * u }, kTTxt, kDebuffNames[l.kind].does);
		TTextR(dl, HF(), 0.7f * u, a_x1 - 1.0f * u, y + 0.5f * u, kTGold, DebuffTime(l));
		y += rh;
	}
	return h;
}
