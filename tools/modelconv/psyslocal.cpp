// psyslocal <in.nif> <out.nif>
// (Dec 21, his game: every particle system psysgraft made in world space was born at the world's origin, kilometres off - none ever showed;
// the same system in its model's own space drew where it was placed) every NiParticleSystem in the model set to its model's own space
#include "NifFile.hpp"
#include "Particles.hpp"
#include <cstdio>
using namespace nifly;
int main(int argc, char** argv)
{
	if (argc < 3) { fprintf(stderr, "usage: psyslocal in.nif out.nif\n"); return 1; }
	NifFile f;
	if (f.Load(argv[1])) { fprintf(stderr, "load %s failed\n", argv[1]); return 1; }
	auto& H = f.GetHeader();
	int n = 0;
	for (uint32_t i = 0; i < H.GetNumBlocks(); ++i)
		if (auto* p = dynamic_cast<NiParticleSystem*>(H.GetBlock<NiObject>(i)); p && p->isWorldSpace) p->isWorldSpace = false, ++n;
	if (f.Save(argv[2])) { fprintf(stderr, "save failed\n"); return 1; }
	printf("%d -> %s\n", n, argv[2]);
	return 0;
}
