// nifplain <nif>: (Noah, Dec 16, 13:27: "common weapons from the tablet shouldn't have any visual effects only purple and legendary"; his pick
// "Nothing at all") a weapon made plain - every effect shape (outside effects, glow and flow shells), every particle system and its PSYS_
// node taken out, and its painted glow put out (the glow-map flag cleared, the breathing emissive controller removed)
#include "NifFile.hpp"
#include "Particles.hpp"
#include <cstdio>
#include <string>
using namespace nifly;
int main(int argc, char** argv) {
	if (argc < 2) { fprintf(stderr, "usage: nifplain in.nif\n"); return 1; }
	NifFile nif; if (nif.Load(argv[1])) return 1;
	auto& h = nif.GetHeader();
	int fx = 0, ps = 0, lit = 0;
	std::vector<NiShape*> gone;
	for (auto* sh : nif.GetShapes()) {
		auto* s = nif.GetShader(sh);
		if (dynamic_cast<BSEffectShaderProperty*>(s)) { gone.push_back(sh); continue; }
		if (auto* ls = dynamic_cast<BSLightingShaderProperty*>(s)) {
			if (ls->shaderFlags2 & SLSF2_GLOW_MAP) { ls->shaderFlags2 &= ~SLSF2_GLOW_MAP; ++lit; }
			ls->controllerRef.index = 0xFFFFFFFF;   // (its breathing controller let go; left unreferenced, it is cleaned away below)
		}
	}
	for (auto* sh : gone) { nif.DeleteShape(sh); ++fx; }
	for (auto* nd : nif.GetNodes()) {
		for (auto& c : nd->childRefs) {
			auto* o = h.GetBlock<NiObject>(c.index);
			if (!o) continue;
			const bool sys = dynamic_cast<NiParticleSystem*>(o) != nullptr;
			auto* n = dynamic_cast<NiNode*>(o);
			if (sys || (n && n->name.get().rfind("PSYS_", 0) == 0)) { c.index = 0xFFFFFFFF; ++ps; }
		}
	}
	nif.DeleteUnreferencedBlocks();
	nif.Save(argv[1]);
	printf("%s: %d effect shape(s), %d particle system(s) taken out, %d glow map(s) put out\n", argv[1], fx, ps, lit);
}
