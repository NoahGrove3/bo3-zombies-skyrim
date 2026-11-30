// nifaddmesh <in.nif> <out.nif> <likeShape> <newName> <mesh.txt>: a new lit shape added beside <likeShape>, wearing its shader and
// textures (a clone of it with new geometry), its points given in the root's space. mesh.txt: "v x y z nx ny nz u v" and "t a b c".
// (Noah, Nov 30: "Can you cover the hole in the middle of the cake under the fuse?" - his pick: a dollop of the roll's own icing
// round the fuse; tools/skyrimmat.py, his PC only)
#include "NifFile.hpp"
#include <cstdio>
#include <fstream>
#include <sstream>
using namespace nifly;
int main(int argc, char** argv)
{
	if (argc < 6) { fprintf(stderr, "usage: nifaddmesh in out likeShape newName mesh.txt\n"); return 1; }
	NifFile nif;
	if (nif.Load(argv[1])) { fprintf(stderr, "load failed\n"); return 1; }
	auto* like = nif.FindBlockByName<NiShape>(argv[3]);
	if (!like) { fprintf(stderr, "no shape %s\n", argv[3]); return 1; }
	std::vector<Vector3> V, N; std::vector<Vector2> UV; std::vector<Triangle> T;
	std::ifstream in(argv[5]); std::string line;
	while (std::getline(in, line)) {
		std::istringstream ss(line); std::string k; ss >> k;
		if (k == "v") { float x, y, z, nx, ny, nz, u, v; ss >> x >> y >> z >> nx >> ny >> nz >> u >> v; V.emplace_back(x, y, z); N.emplace_back(nx, ny, nz); UV.emplace_back(u, v); }
		else if (k == "t") { int a, b, c; ss >> a >> b >> c; T.emplace_back(a, b, c); }
	}
	auto* c = nif.CloneShape(like, argv[4]);
	if (!c) { fprintf(stderr, "clone failed\n"); return 1; }
	c->SetTransformToParent(MatTransform());
	nif.SetVertsForShape(c, V);
	c->SetTriangles(T);
	nif.SetUvsForShape(c, UV);
	nif.SetNormalsForShape(c, N);
	if (c->HasVertexColors()) nif.SetColorsForShape(c, std::vector<Color4>(V.size(), Color4(1, 1, 1, 1)));
	nif.CalcTangentsForShape(c);
	if (auto* sh = nif.GetShader(c)) if (auto* ls = dynamic_cast<BSLightingShaderProperty*>(sh)) ls->shaderFlags2 |= 0x10;   // (both its sides drawn)
	c->UpdateBounds();
	if (nif.Save(argv[2])) { fprintf(stderr, "save failed\n"); return 1; }
	printf("%s: %zu verts %zu tris\n", argv[4], V.size(), T.size());
	return 0;
}
