// (Dec 15) nifobj <in.nif> <out.obj>: every lit shape of a NIF as an OBJ in the NIF's own space (through its parents), with its normals,
// UVs and a "usemtl <diffuse texture path>" per shape - for tools/livepreview.py (the Tablet's, the Dragon Priests' and the Dragon
// Slayer's models) and tools/weaponlive.py (their effects laid round them). Effect shapes and particle systems are left out.
#include "NifFile.hpp"
#include <cstdio>
using namespace nifly;
int main(int c, char** v) {
	if (c < 3) { fprintf(stderr, "usage: nifobj in.nif out.obj\n"); return 1; }
	NifFile n;
	if (n.Load(v[1])) { fprintf(stderr, "load failed\n"); return 1; }
	FILE* f = fopen(v[2], "w");
	auto* root = n.GetRootNode();
	fprintf(f, "# root %s\n", root ? root->name.get().c_str() : "?");
	for (auto* nd : n.GetNodes()) {   // the emitter points (EME_ edges, EMC_ glowing parts), for the striking part's shape
		const std::string nm = nd->name.get();
		if (nm.rfind("EME_", 0) != 0 && nm.rfind("EMC_", 0) != 0) continue;
		MatTransform t; n.GetNodeTransformToGlobal(nm, t);
		fprintf(f, "# node %s %f %f %f\n", nm.c_str(), t.translation.x, t.translation.y, t.translation.z);
	}
	int base = 1;
	for (auto* s : n.GetShapes()) {
		auto* sh = n.GetShader(s);
		if (!sh || sh->IsEmissive() == false && false) {}
		if (!dynamic_cast<BSLightingShaderProperty*>(sh)) continue;
		auto* vs = n.GetVertsForShape(s);
		auto* uvs = n.GetUvsForShape(s);
		auto* ns = n.GetNormalsForShape(s);
		std::vector<Triangle> tris;
		s->GetTriangles(tris);
		if (!vs || !uvs || tris.empty()) continue;
		MatTransform t;
		n.GetNodeTransformToGlobal(s->name.get(), t);
		std::string tex;
		n.GetTextureSlot(s, tex, 0);
		fprintf(f, "g %s\nusemtl %s\n", s->name.get().c_str(), tex.c_str());
		for (auto& p : *vs) { Vector3 q = t.ApplyTransform(p); fprintf(f, "v %f %f %f\n", q.x, q.y, q.z); }
		for (size_t i = 0; i < vs->size(); ++i) {
			Vector3 q = ns && i < ns->size() ? t.rotation * (*ns)[i] : Vector3(0, 0, 1);
			fprintf(f, "vn %f %f %f\n", q.x, q.y, q.z);
		}
		for (auto& u : *uvs) fprintf(f, "vt %f %f\n", u.u, 1.0f - u.v);
		for (auto& tr : tris) fprintf(f, "f %d/%d/%d %d/%d/%d %d/%d/%d\n", tr.p1 + base, tr.p1 + base, tr.p1 + base, tr.p2 + base, tr.p2 + base, tr.p2 + base, tr.p3 + base, tr.p3 + base, tr.p3 + base);
		base += (int)vs->size();
	}
	fclose(f);
	return 0;
}
