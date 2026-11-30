// nifmove <scale> <dx> <dy> <dz> <in.nif> <out.nif>: (Noah, Nov 29: the Giant's Toe Club "should be the actual giants club from
// the Skyrim game") a model's root children scaled about the root and moved - Skyrim's giant club brought down to a player's hands
#include "NifFile.hpp"
#include <cstdio>
#include <string>
using namespace nifly;
int main(int argc, char** argv)
{
	if (argc < 7) { fprintf(stderr, "usage: nifmove <scale> <dx> <dy> <dz> <in.nif> <out.nif>\n"); return 1; }
	NifFile n;
	if (n.Load(argv[5])) { fprintf(stderr, "load failed %s\n", argv[5]); return 1; }
	auto* r = n.GetRootNode();
	if (!r) { fprintf(stderr, "no root\n"); return 1; }
	const float f = std::stof(argv[1]);
	const Vector3 d(std::stof(argv[2]), std::stof(argv[3]), std::stof(argv[4]));
	int k = 0;
	for (auto* c : n.GetChildren<NiAVObject>(r, false)) {
		c->transform.scale *= f;
		c->transform.translation = c->transform.translation * f + d;
		++k;
	}
	if (n.Save(argv[6])) { fprintf(stderr, "save failed\n"); return 1; }
	printf("%d children scaled %.3f and moved\n", k, f);
	return 0;
}
