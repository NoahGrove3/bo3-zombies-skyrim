// invfit <nearness> [pair=<gap>] <nif...>: how an item's model stands over its inventory card (Noah, Dec 23: "the 3D model above the card should be the perfect
// size so it's centered with the card and not too small to see"). Skyrim fits every model to one size by its own bounds, then brings it nearer by its
// inventory marker: every shape's bounds measured again (the scythe's edge light said it reached 331 units, so the scythe stood small and to one side), the
// marker's nearness set, and - pair= - a pair of gloves or boots stood side by side with that gap between them instead of a body's width apart
#include "NifFile.hpp"
#include "ExtraData.hpp"
#include "Shaders.hpp"
#include <cstdio>
#include <cfloat>
#include <cmath>
using namespace nifly;
int main(int c, char** v) {
	if (c < 3) return 1;
	const float z = std::stof(v[1]);
	float gap = -1;
	for (int i = 2; i < c; ++i) {
		if (sscanf(v[i], "pair=%f", &gap) == 1) continue;
		NifFile nif;
		if (nif.Load(v[i])) { fprintf(stderr, "cannot load %s\n", v[i]); return 1; }
		if (gap >= 0) {
			float in = FLT_MAX;
			for (auto* s : nif.GetShapes()) if (auto* q = nif.GetVertsForShape(s)) for (auto& p : *q) in = std::min(in, std::abs(p.x));
			const float d = in - gap * 0.5f;
			if (d > 0.5f) for (auto* s : nif.GetShapes()) if (auto* q = nif.GetVertsForShape(s)) {
				auto w = *q; for (auto& p : w) p.x -= p.x > 0 ? d : -d;
				nif.SetVertsForShape(s, w);
			}
			printf("%s: %.1f units nearer each\n", v[i], std::max(0.0f, d));
		}
		for (auto* s : nif.GetShapes()) {
			auto* q = nif.GetVertsForShape(s);
			if (!q || q->empty()) continue;
			float lo[3]{ FLT_MAX, FLT_MAX, FLT_MAX }, hi[3]{ -FLT_MAX, -FLT_MAX, -FLT_MAX };
			for (auto& p : *q) { const float a[3]{ p.x, p.y, p.z }; for (int k = 0; k < 3; ++k) lo[k] = std::min(lo[k], a[k]), hi[k] = std::max(hi[k], a[k]); }
			BoundingSphere b; b.center = Vector3((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2); b.radius = 0;
			for (auto& p : *q) b.radius = std::max(b.radius, (p - b.center).length());
			s->SetBounds(b);
		}
		BSInvMarker* m = nullptr;
		for (auto& r : nif.GetRootNode()->extraDataRefs) if (auto* q = nif.GetHeader().GetBlock<BSInvMarker>(r.index)) m = q;
		if (!m) {
			auto nm = std::make_unique<BSInvMarker>();
			nm->name.get() = "INV", nm->rotationX = 0, nm->rotationY = 0, nm->rotationZ = 0;
			m = nm.get();
			nif.GetRootNode()->extraDataRefs.AddBlockRef(nif.GetHeader().AddBlock(std::move(nm)));
		}
		printf("%s: nearness %.2f -> %.2f\n", v[i], m->zoom, z);
		m->zoom = z;
		NifSaveOptions o; o.optimize = false, o.sortBlocks = false;
		if (nif.Save(v[i], o)) return 1;
	}
}
