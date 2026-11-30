// nifgraft <base.nif> <donor.nif> <out.nif> <scale> <rotX deg> <tx> <ty> <tz> [drop shape names...]: the donor's shapes cloned into the base
// (under its root), each scaled, turned about X and moved; the named shapes of the base taken out first.
// (Noah, Nov 30: "Can you make the model for this the Actual Skyrim sweet roll with our fuse built into it?" - Skyrim's sweet roll and
// frostbite spider egg from his install, our fuse and sparks kept; tools/skyrimmat.py, his PC only)
#include "NifFile.hpp"
#include <cmath>
#include <cstdio>
#include <string>
using namespace nifly;
int main(int argc, char** argv)
{
	if (argc < 9) { fprintf(stderr, "usage: nifgraft base donor out scale rotx tx ty tz [drop...]\n"); return 1; }
	NifFile base, donor;
	if (base.Load(argv[1]) || donor.Load(argv[2])) { fprintf(stderr, "load failed\n"); return 1; }
	for (int i = 9; i < argc; ++i)
		if (auto* s = base.FindBlockByName<NiShape>(argv[i])) base.DeleteShape(s), printf("dropped %s\n", argv[i]);
	const float sc = std::stof(argv[4]), rx = std::stof(argv[5]) * 3.14159265f / 180.0f;
	const Vector3 t(std::stof(argv[6]), std::stof(argv[7]), std::stof(argv[8]));
	Matrix3 R;   // (about X)
	R[0][0] = 1; R[0][1] = 0; R[0][2] = 0;
	R[1][0] = 0; R[1][1] = std::cos(rx); R[1][2] = -std::sin(rx);
	R[2][0] = 0; R[2][1] = std::sin(rx); R[2][2] = std::cos(rx);
	int k = 0;
	for (auto* s : donor.GetShapes()) {
		auto* c = base.CloneShape(s, "Skyrim_" + s->name.get(), &donor);
		if (!c) continue;
		MatTransform m = s->GetTransformToParent();
		MatTransform o;
		o.rotation = R * m.rotation;
		o.translation = R * (m.translation * sc) + t;
		o.scale = m.scale * sc;
		c->SetTransformToParent(o);
		++k;
	}
	if (base.Save(argv[3])) { fprintf(stderr, "save failed\n"); return 1; }
	printf("%d shapes grafted\n", k);
	return 0;
}
