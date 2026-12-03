#include "CurseOfAlduin.h"

// (Noah, Dec 2, after his playtest: "I also want to completely remove the perk drinking a bottle animation and model and come up with
// a better idea for equipping perks that can be integrated in Skyrim easier" - his pick: the altar's blessing) a brew bought at the
// Echo Altar is a blessing, as Skyrim's shrines give theirs: no bottle, no drink, nothing in your hands and nothing to wait for -
//  - the altar's blessing sound (Skyrim's own, MAGAltarsBlessingFire) as it's bought,
//  - a rising light in the brew's own colour round you: a burst at your feet and motes climbing you for a few seconds,
//  - its own kick-in sound (his Sounds tab) a moment after; its sign joins your row of brews on the HUD.
// Nothing is placed in the world and nothing changes your controls or speed.
namespace coa::Brew
{
	namespace
	{
		// the brew's colour to the nearest of the burst colours the effects have (0 fire, 1 frost, 2 shock, 4 sun, 5 blood, 6 void)
		int ElemOf(std::uint32_t a_rgb)
		{
			const float r = ((a_rgb >> 16) & 0xFF) / 255.0f, g = ((a_rgb >> 8) & 0xFF) / 255.0f, b = (a_rgb & 0xFF) / 255.0f;
			struct C { int el; float r, g, b; };
			static constexpr C kC[] = { { 0, 1.0f, 0.45f, 0.1f }, { 1, 0.55f, 0.8f, 1.0f }, { 2, 0.6f, 0.4f, 1.0f }, { 4, 1.0f, 0.85f, 0.35f }, { 5, 0.85f, 0.1f, 0.1f }, { 6, 0.35f, 0.25f, 0.9f } };
			int best = 4;
			float bd = 1e9f;
			for (const auto& c : kC) {
				const float d = (r - c.r) * (r - c.r) + (g - c.g) * (g - c.g) + (b - c.b) * (b - c.b);
				if (d < bd) bd = d, best = c.el;
			}
			return best;
		}
	}

	void Start(int a_perk)
	{
		auto* p = RE::PlayerCharacter::GetSingleton();
		if (!p || a_perk < 0 || a_perk >= static_cast<int>(gen::kPerks.size())) return;
		Audio::Game(0x01702C, p, 0.9f);   // (Skyrim.esm MAGAltarsBlessingFireA2D: the altars' blessing)
		static constexpr std::uint32_t kColour[] = { 0xD02020, 0x3A6BFF, 0x8FE0FF, 0xE0B040, 0xA01818, 0xFFD24A, 0xC04020, 0x9A6BFF, 0x7A4BDF, 0xD8D0C0, 0xFF8A30, 0xFF5A20, 0x4A8BFF, 0x7CFF3C, 0xB0FF70, 0x50D0A0, 0xB4C8FF, 0x6080FF, 0xC0C8D8, 0x6EC8FF };   // (sheets/perks.json, each brew's colour, in its order)
		static_assert(std::size(kColour) == gen::kPerks.size(), "a colour for every brew");
		const int el = ElemOf(kColour[a_perk]);
		const RE::NiPoint3 at = p->GetPosition();
		Gun::ElemBurst(el, at + RE::NiPoint3{ 0, 0, 10.0f }, 0.55f, 0.0f, 1.2f);
		Gun::Motes(el, at, 0.6f, 3.0f);
		logger::info("brew: {} - the altar's blessing", gen::kPerks[a_perk].id);
	}
	void Tick(float) {}
	void Reset() {}
	bool Drinking() { return false; }
}
