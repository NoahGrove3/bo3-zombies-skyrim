// uvmap <x0> <y0> <x1> <y1> <from> <to> <nif...>: a model's paint moved to a sheet of its own - that part of the old sheet (0..1) becomes the whole of the new one, and every
// texture named <from>_... is <to>_... from now on (tools/armourfine.py: the sleeves seen in first person)
#include "NifFile.hpp"
#include <cstdio>
using namespace nifly;
int main(int c, char** v) {
	if (c < 8) return 1;
	const float x0 = std::stof(v[1]), y0 = std::stof(v[2]), x1 = std::stof(v[3]), y1 = std::stof(v[4]);
	const std::string from = std::string("\\") + v[5] + "_", to = std::string("\\") + v[6] + "_";
	for (int i = 7; i < c; ++i) {
		NifFile n;
		if (n.Load(v[i])) { fprintf(stderr, "cannot load %s\n", v[i]); return 1; }
		int moved = 0;
		for (auto* s : n.GetShapes()) {
			std::string t;
			n.GetTextureSlot(s, t, 0);
			if (t.find(from) == std::string::npos) continue;
			auto* u = n.GetUvsForShape(s);
			if (!u) continue;
			auto w = *u;
			for (auto& q : w) q.u = (q.u - x0) / (x1 - x0), q.v = (q.v - y0) / (y1 - y0);
			n.SetUvsForShape(s, w);
			for (int k = 0; k < 9; ++k) { std::string x; n.GetTextureSlot(s, x, k); if (auto p = x.find(from); p != std::string::npos) { x.replace(p, from.size(), to); n.SetTextureSlot(s, x, k); } }
			++moved;
		}
		NifSaveOptions o; o.optimize = false, o.sortBlocks = false;
		if (moved && n.Save(v[i], o)) return 1;
		printf("%s: %d\n", v[i], moved);
	}
}
