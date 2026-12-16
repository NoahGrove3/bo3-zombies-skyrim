// setverts <in.nif> <out.nif> <shape> <verts.txt>: a shape's vertex positions replaced by the file's (one "x y z" a line, in its order) -
// (Dec 16) for tools/edgegrind.py, which reshapes a model's own vertices (its UVs, normals and everything else left as they are)
#include "NifFile.hpp"
#include <cstdio>
#include <fstream>
using namespace nifly;
int main(int c, char** v)
{
	if (c < 5) return 2;
	NifFile n; if (n.Load(v[1])) return 1;
	std::ifstream f(v[4]); std::vector<Vector3> P; float x, y, z;
	while (f >> x >> y >> z) P.emplace_back(x, y, z);
	int done = 0;
	for (auto* s : n.GetShapes()) {
		if (s->name.get() != v[3]) continue;
		auto* vs = n.GetVertsForShape(s);
		if (!vs || vs->size() != P.size()) { fprintf(stderr, "%s: %zu verts, file %zu\n", v[3], vs ? vs->size() : 0, P.size()); return 3; }
		n.SetVertsForShape(s, P); ++done;
	}
	if (!done) return 4;
	return n.Save(v[2]);
}
