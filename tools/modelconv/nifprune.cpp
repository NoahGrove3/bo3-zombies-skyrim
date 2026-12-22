// nifprune <nif> <prefix> [<prefix> ...]: every node under the root whose name starts so is taken off with all it holds (Dec 22: the greatblade's soul
// particles had stayed inside the Doomcaller's sword - nifdrop only knows shapes)
#include "NifFile.hpp"
#include <cstdio>
#include <cstring>
using namespace nifly;
int main(int argc, char** argv)
{
	NifFile nif;
	if (argc < 3 || nif.Load(argv[1])) return 1;
	auto& h = nif.GetHeader(); auto* root = nif.GetRootNode(); int n = 0;
	for (int i = int(root->childRefs.GetSize()) - 1; i >= 0; --i) {
		auto* o = h.GetBlock<NiAVObject>(root->childRefs.GetBlockRef(i));
		if (!o) continue;
		for (int a = 2; a < argc; ++a) if (!strncmp(o->name.get().c_str(), argv[a], strlen(argv[a]))) { root->childRefs.RemoveBlockRef(i); ++n; break; }
	}
	nif.DeleteUnreferencedBlocks();
	if (nif.Save(argv[1])) return 1;
	printf("%d taken off\n", n);
	return 0;
}
