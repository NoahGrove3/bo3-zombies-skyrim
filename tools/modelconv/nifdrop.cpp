// nifdrop <in.nif> <out.nif> <shape name>...: the named shapes taken out of a model (Noah, Nov 29 night: the Tablet's Rare and Epic
// weapons "should just be the model" - their built-in effect cards and sleeves removed, the weapon itself left as it was)
#include "NifFile.hpp"
#include <cstdio>
#include <set>
#include <string>
using namespace nifly;
int main(int argc, char** argv) {
	if (argc < 4) { fprintf(stderr, "usage: nifdrop in out name...\n"); return 1; }
	NifFile nif;
	if (nif.Load(argv[1])) { fprintf(stderr, "load failed\n"); return 1; }
	std::set<std::string> names(argv + 3, argv + argc);
	int n = 0;
	for (auto* shape : nif.GetShapes()) {
		if (names.count(shape->name.get())) { nif.DeleteShape(shape); ++n; }
	}
	nif.Save(argv[2]);
	printf("%d shapes dropped\n", n);
	return 0;
}
