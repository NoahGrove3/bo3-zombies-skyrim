// coatshell <sickle.nif> <out.nif> <diffuse> <glow> <r g b> <emissiveMult>
// (Noah, Dec 18: the sickle's poison coats - his pick "Takes the coat's colour": the edge's green glass turns the coat's colour, back to
// green on the acid) the sickle's own blade (its two faces and side walls, M0/M2/M3) kept alone, pointed at a recoloured copy of its
// diffuse and glow map, its glow lit in the coat's colour. src/AlchSpells.inl hangs it on the sickle's hand node with the coat's
// particles, and src/WeaponFx.cpp hides the sickle's own blade meanwhile, so the coat's blade is what shows (no texture swap at runtime).
#include "NifFile.hpp"
#include "Particles.hpp"
#include <cstdio>
#include <cstdlib>
#include <string>
using namespace nifly;
int main(int argc, char** argv) {
	if (argc < 9) { fprintf(stderr, "usage: coatshell in.nif out.nif diffuse glow r g b mult\n"); return 1; }
	NifFile nif; if (nif.Load(argv[1])) { fprintf(stderr, "load failed\n"); return 1; }
	auto& h = nif.GetHeader();
	std::vector<NiShape*> gone;
	int kept = 0;
	for (auto* sh : nif.GetShapes()) {
		const std::string n = sh->name.get();
		const bool blade = n == "M0:0" || n == "M2:1" || n == "M3:2";
		auto* ls = dynamic_cast<BSLightingShaderProperty*>(nif.GetShader(sh));
		if (!blade || !ls) { gone.push_back(sh); continue; }
		std::string d = argv[3], g = argv[4];
		nif.SetTextureSlot(sh, d, 0);
		nif.SetTextureSlot(sh, g, 2);
		ls->shaderFlags2 |= SLSF2_GLOW_MAP;
		ls->emissiveColor = Vector3(atof(argv[5]), atof(argv[6]), atof(argv[7]));
		ls->emissiveMultiple = static_cast<float>(atof(argv[8]));
		ls->controllerRef.index = 0xFFFFFFFF;   // (no breathing: the coat's glow holds steady)
		sh->name.get() = "Coat_" + n.substr(0, 2);
		++kept;
	}
	for (auto* sh : gone) nif.DeleteShape(sh);
	for (auto* nd : nif.GetNodes()) {
		for (auto& c : nd->childRefs) {
			auto* o = h.GetBlock<NiObject>(c.index);
			if (!o) continue;
			auto* n = dynamic_cast<NiNode*>(o);
			if (dynamic_cast<NiParticleSystem*>(o) || (n && n->name.get().rfind("PSYS_", 0) == 0)) c.index = 0xFFFFFFFF;
		}
	}
	nif.DeleteUnreferencedBlocks();
	if (nif.Save(argv[2])) { fprintf(stderr, "save failed\n"); return 1; }
	printf("%d blade shape(s) -> %s\n", kept, argv[2]);
}
