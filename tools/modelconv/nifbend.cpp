// nifbend <nif> <k>: every shape bent round a vertical axis, z += k x^2 (its normals turned with it) - (Dec 16) the Ward-Shield cut flat
// from his picture given a heater shield's curve, its face bowed out toward -Z like the shield it replaces
#include "NifFile.hpp"
#include <cstdio>
#include <cstdlib>
#include <cmath>
using namespace nifly;
int main(int argc, char** argv) {
	if (argc < 3) { fprintf(stderr, "usage: nifbend in.nif k\n"); return 1; }
	const float k = (float)std::atof(argv[2]);
	NifFile nif; if (nif.Load(argv[1])) return 1;
	int n = 0;
	for (auto* sh : nif.GetShapes()) {
		const auto* vp = nif.GetVertsForShape(sh); if (!vp) continue;
		std::vector<Vector3> v = *vp;
		auto t = sh->GetTransformToParent();
		for (auto& p : v) { Vector3 w = t.ApplyTransform(p); w.z += k * w.x * w.x; p = t.InverseTransform().ApplyTransform(w); }
		nif.SetVertsForShape(sh, v);
		if (const auto* np = nif.GetNormalsForShape(sh)) {
			std::vector<Vector3> nn = *np; const auto& ov = *vp;
			for (size_t i = 0; i < nn.size() && i < v.size(); ++i) {
				Vector3 w = t.ApplyTransform(v[i]);
				nn[i].x -= 2.0f * k * w.x * nn[i].z; nn[i].Normalize();
			}
			nif.SetNormalsForShape(sh, nn);
		}
		++n;
	}
	nif.Save(argv[1]);
	printf("%s: %d shape(s) bent, k %.4f\n", argv[1], n, k);
}
