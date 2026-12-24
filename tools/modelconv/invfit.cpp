// invfit <span> <nif...>: each model's inventory marker - how Skyrim turns and how near it shows it above the item card - set so its solid body (never its
// effects) spans <span> units, whatever its own size (Noah, Dec 23: "the 3D model above the card should be the perfect size ... not too small to see")
#include "NifFile.hpp"
#include "ExtraData.hpp"
#include "Shaders.hpp"
#include <cstdio>
#include <cfloat>
#include <cmath>
using namespace nifly;
int main(int c, char** v) {
	if (c < 3) return 1;
	const float span = std::stof(v[1]);
	int n = 0;
	for (int i = 2; i < c; ++i) {
		NifFile nif;
		if (nif.Load(v[i])) { fprintf(stderr, "cannot load %s\n", v[i]); return 1; }
		float lo[3]{ FLT_MAX, FLT_MAX, FLT_MAX }, hi[3]{ -FLT_MAX, -FLT_MAX, -FLT_MAX };
		for (int pass = 0; pass < 2 && lo[0] > hi[0]; ++pass)
			for (auto* s : nif.GetShapes()) {
				auto* q = nif.GetVertsForShape(s); auto* sh = nif.GetShader(s);
				if (!q || !sh || (pass == 0 && dynamic_cast<BSEffectShaderProperty*>(sh))) continue;
				for (auto& p : *q) { const float a[3]{ p.x, p.y, p.z }; for (int k = 0; k < 3; ++k) lo[k] = std::min(lo[k], a[k]), hi[k] = std::max(hi[k], a[k]); }
			}
		if (lo[0] > hi[0]) continue;
		const float len = std::max({ hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2] });
		BSInvMarker* m = nullptr;
		for (auto& r : nif.GetRootNode()->extraDataRefs) if (auto* q = nif.GetHeader().GetBlock<BSInvMarker>(r.index)) m = q;
		if (!m) {
			auto nm = std::make_unique<BSInvMarker>();
			nm->name.get() = "INV", nm->rotationX = 4712, nm->rotationY = 6283, nm->rotationZ = 0;
			m = nm.get();
			nif.GetRootNode()->extraDataRefs.AddBlockRef(nif.GetHeader().AddBlock(std::move(nm)));
		}
		const float z = std::clamp(span / len, 0.4f, 4.0f);
		if (std::abs(m->zoom - z) < 0.005f) continue;
		printf("%s: %.0f long, nearness %.2f -> %.2f\n", v[i], len, m->zoom, z);
		m->zoom = z;
		if (nif.Save(v[i])) return 1;
		++n;
	}
	printf("%d changed\n", n);
}
