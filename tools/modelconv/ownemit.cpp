// ownemit: (Dec 20, his test: "the echo alter green particle effect in the rune symbols aren't glowing") every glow-mapped part of a model
// of ours gets SLSF1_Own_Emit - without it Skyrim's glow-map shader never adds the emissive light, so the glow maps had never lit in game.
// usage: ownemit <nif> [<nif> ...]   (each changed in place; prints how many parts it set)
#include "NifFile.hpp"
#include <cstdio>
using namespace nifly;
int main(int argc, char** argv)
{
	int total = 0;
	for (int a = 1; a < argc; ++a) {
		NifFile nif;
		if (nif.Load(argv[a]) != 0) { fprintf(stderr, "%s: can't load\n", argv[a]); continue; }
		int n = 0;
		for (auto* s : nif.GetShapes()) {
			auto* sh = dynamic_cast<BSLightingShaderProperty*>(nif.GetShader(s));
			if (!sh || !(sh->shaderFlags2 & SLSF2_GLOW_MAP) || (sh->shaderFlags1 & SLSF1_OWN_EMIT)) continue;
			sh->shaderFlags1 |= SLSF1_OWN_EMIT;
			++n;
		}
		if (n) { nif.Save(argv[a]); printf("%s: %d\n", argv[a], n); total += n; }
	}
	fprintf(stderr, "ownemit: %d parts\n", total);
	return 0;
}
