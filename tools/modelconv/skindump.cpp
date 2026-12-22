// (Dec 22) skindump <in.nif> <out.json>: a skinned mesh's points, UVs, triangles, bones and weights, and every node's place - so tools/bodypose.py can pose the
// player's own body for a preview (a shadow, a dash) the way the game's skeleton does.
#include "NifFile.hpp"
#include <cstdio>
#include <string>
using namespace nifly;
static void mt(FILE* f, const MatTransform& t) { fprintf(f, "[%f", t.scale); for (int i = 0; i < 3; ++i) for (int k = 0; k < 3; ++k) fprintf(f, ",%f", t.rotation[i][k]); fprintf(f, ",%f,%f,%f]", t.translation.x, t.translation.y, t.translation.z); }
int main(int c, char** v) {
	NifFile n; if (c < 3 || n.Load(v[1])) return 1;
	FILE* f = fopen(v[2], "w"); fprintf(f, "{\"nodes\":{"); bool a = true;
	for (auto* nd : n.GetNodes()) { MatTransform t; n.GetNodeTransformToGlobal(nd->name.get(), t); auto* p = n.GetParentNode(nd); fprintf(f, "%s\"%s\":{\"p\":\"%s\",\"g\":", a ? "" : ",", nd->name.get().c_str(), p ? p->name.get().c_str() : ""); mt(f, t); fprintf(f, "}"); a = false; }
	fprintf(f, "},\"shapes\":["); a = true;
	for (auto* s : n.GetShapes()) {
		auto* vs = n.GetVertsForShape(s); auto* uv = n.GetUvsForShape(s); std::vector<Triangle> tr; s->GetTriangles(tr); if (!vs) continue;
		fprintf(f, "%s{\"name\":\"%s\",\"v\":[", a ? "" : ",", s->name.get().c_str()); a = false;
		for (size_t i = 0; i < vs->size(); ++i) fprintf(f, "%s[%.4f,%.4f,%.4f]", i ? "," : "", (*vs)[i].x, (*vs)[i].y, (*vs)[i].z);
		fprintf(f, "],\"uv\":["); if (uv) for (size_t i = 0; i < uv->size(); ++i) fprintf(f, "%s[%.5f,%.5f]", i ? "," : "", (*uv)[i].u, (*uv)[i].v);
		fprintf(f, "],\"t\":["); for (size_t i = 0; i < tr.size(); ++i) fprintf(f, "%s[%d,%d,%d]", i ? "," : "", tr[i].p1, tr[i].p2, tr[i].p3);
		fprintf(f, "],\"bones\":["); std::vector<std::string> bl; n.GetShapeBoneList(s, bl);
		for (size_t b = 0; b < bl.size(); ++b) {
			MatTransform t; n.GetShapeTransformSkinToBone(s, (uint32_t)b, t); fprintf(f, "%s{\"n\":\"%s\",\"m\":", b ? "," : "", bl[b].c_str()); mt(f, t);
			std::unordered_map<uint16_t, float> w; n.GetShapeBoneWeights(s, (uint32_t)b, w); fprintf(f, ",\"w\":["); bool q = true; for (auto& [i, x] : w) { fprintf(f, "%s[%d,%.4f]", q ? "" : ",", i, x); q = false; } fprintf(f, "]}");
		}
		fprintf(f, "]}");
	}
	fprintf(f, "]}"); fclose(f); return 0;
}
