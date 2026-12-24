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
	// (Dec 24, 01:05: "Its perfect") now its rune, crushed in your hand (src/PerkCrush.inl)
	void Start(int a_perk) { Gun::PerkCrush(a_perk); }
	void Tick(float) {}
	void Reset() { Gun::CrushReset(); }
	bool Drinking() { return Gun::Crushing(); }
}
