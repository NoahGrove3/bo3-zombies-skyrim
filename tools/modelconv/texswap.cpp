// texswap <in.nif> <out.nif> <old> <new> [<old> <new> ...]: each texture path equal to an old one (case aside) set to its new one
// (Noah, Nov 29: Skyrim's own giant club with its textures at 4K under our own names - tools/skyrimmat.py)
#include "NifFile.hpp"
#include <algorithm>
#include <cstdio>
#include <string>
using namespace nifly;
static std::string low(std::string s) { std::transform(s.begin(), s.end(), s.begin(), ::tolower); return s; }
int main(int argc, char** argv)
{
	if (argc < 5 || (argc - 3) % 2) { fprintf(stderr, "usage: texswap in out old new [old new ...]\n"); return 1; }
	NifFile n;
	if (n.Load(argv[1])) { fprintf(stderr, "load failed %s\n", argv[1]); return 1; }
	int k = 0;
	for (auto* s : n.GetShapes())
		for (auto& r : n.GetTexturePathRefs(s)) {
			std::string& p = r.get();
			for (int i = 3; i + 1 < argc; i += 2)
				if (low(p) == low(argv[i])) { p = argv[i + 1]; ++k; break; }
		}
	if (n.Save(argv[2])) { fprintf(stderr, "save failed\n"); return 1; }
	printf("%s: %d paths\n", argv[2], k);
	return k ? 0 : 2;
}
