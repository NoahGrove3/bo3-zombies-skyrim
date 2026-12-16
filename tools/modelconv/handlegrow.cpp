// handlegrow <in.nif> <out.nif> <y_top> <y_blend> <k>: (Dec 16, his: "the wand wonder needs a larger and longer handle by 25%") every
// vertex below y_top (the model's length runs along +Y, the grip at 0) moved away from y_top k times as far and pushed out from the
// Y axis k times as far; between y_blend and y_top the change fades in, so the head above stays as it is
#include "NifFile.hpp"
#include <cstdio>
#include <cstdlib>
#include <algorithm>
using namespace nifly;
int main(int c, char** v)
{
	if (c < 6) { fprintf(stderr, "usage: handlegrow in.nif out.nif y_top y_blend k\n"); return 2; }
	NifFile n; if (n.Load(v[1])) return 1;
	const float top = (float)atof(v[3]), blend = (float)atof(v[4]), k = (float)atof(v[5]);
	int moved = 0;
	for (auto* s : n.GetShapes()) {
		auto* vs = n.GetVertsForShape(s);
		if (!vs) continue;
		std::vector<Vector3> out = *vs;
		for (auto& p : out) {
			if (p.y >= top) continue;
			const float t = p.y <= blend ? 1.0f : (top - p.y) / std::max(1e-3f, top - blend);
			const float kk = 1.0f + (k - 1.0f) * t;
			p.x *= kk, p.z *= kk;
			p.y = top - (top - p.y) * kk;
			++moved;
		}
		n.SetVertsForShape(s, out);
	}
	printf("%s: %d vertices moved\n", v[2], moved);
	return n.Save(v[2]);
}
