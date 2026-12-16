// (Dec 15) nifobj <in.nif> <out.obj>: every lit shape of a NIF as an OBJ in the NIF's own space (through its parents), with its normals,
// UVs and a "usemtl <diffuse texture path>" per shape - for tools/livepreview.py (the Tablet's, the Dragon Priests' and the Dragon
// Slayer's models) and tools/weaponlive.py (their effects laid round them). Effect shapes and particle systems are left out.
// (Dec 16: "The catalyst wand also didn't have any visual effects in that video") with a third argument the effect shapes are written to it
// as JSON - their points, UVs, alpha, textures, colour and their scroll and pulse controllers - so the preview draws what the game draws.
#include "NifFile.hpp"
#include <cstdio>
#include <string>
using namespace nifly;
static std::string js(std::string x) { for (auto& ch : x) if (ch == '\\' || ch == '"') ch = '/'; return x; }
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
	if (c > 3) {
		FILE* j = fopen(v[3], "w");
		fprintf(j, "[");
		bool first = true;
		auto& h = n.GetHeader();
		for (auto* s : n.GetShapes()) {
			auto* fx = dynamic_cast<BSEffectShaderProperty*>(n.GetShader(s));
			if (!fx) continue;
			auto* vs = n.GetVertsForShape(s); auto* uvs = n.GetUvsForShape(s);
			std::vector<Triangle> tris; s->GetTriangles(tris);
			if (!vs || !uvs || tris.empty()) continue;
			const auto* cols = n.GetColorsForShape(s);
			MatTransform t; n.GetNodeTransformToGlobal(s->name.get(), t);
			float us = 0, vsc = 0, pp = 0, plo = 1, phi = 1;
			for (uint32_t ci = fx->controllerRef.index; ci != 0xFFFFFFFF;) {
				auto* cc = h.GetBlock<BSEffectShaderPropertyFloatController>(ci);
				if (!cc) break;
				auto* ip = h.GetBlock<NiFloatInterpolator>(cc->interpolatorRef.index);
				auto* d = ip ? h.GetBlock<NiFloatData>(ip->dataRef.index) : nullptr;
				if (d && d->data.GetNumKeys() > 1) {
					const auto k0 = d->data.GetKey(0), k1 = d->data.GetKey(d->data.GetNumKeys() - 1);
					const float dt = k1.time - k0.time;
					if (cc->typeOfControlledVariable == 6 && dt > 0) us = (k1.value - k0.value) / dt;
					if (cc->typeOfControlledVariable == 8 && dt > 0) vsc = (k1.value - k0.value) / dt;
					if (cc->typeOfControlledVariable == 0) {
						pp = dt; plo = 1e9f; phi = 0;
						for (uint32_t k = 0; k < d->data.GetNumKeys(); ++k) { plo = std::min(plo, d->data.GetKey(k).value); phi = std::max(phi, d->data.GetKey(k).value); }
					}
				}
				ci = cc->nextControllerRef.index;
			}
			fprintf(j, "%s{\"name\":\"%s\",\"tex\":\"%s\",\"pal\":\"%s\",\"col\":[%f,%f,%f,%f],\"scale\":%f,\"us\":%f,\"vs\":%f,\"pulse\":[%f,%f,%f],\"hidden\":%d,\"P\":[",
				first ? "" : ",", js(s->name.get()).c_str(), js(fx->sourceTexture.get()).c_str(), js(fx->greyscaleTexture.get()).c_str(),
				fx->baseColor.r, fx->baseColor.g, fx->baseColor.b, fx->baseColor.a, fx->baseColorScale, us, vsc, pp, plo, phi, (s->flags & 1) ? 1 : 0);
			first = false;
			for (size_t i = 0; i < vs->size(); ++i) { Vector3 q = t.ApplyTransform((*vs)[i]); fprintf(j, "%s[%.3f,%.3f,%.3f]", i ? "," : "", q.x, q.y, q.z); }
			fprintf(j, "],\"UV\":[");
			for (size_t i = 0; i < uvs->size(); ++i) fprintf(j, "%s[%.4f,%.4f]", i ? "," : "", (*uvs)[i].u, (*uvs)[i].v);
			fprintf(j, "],\"A\":[");
			for (size_t i = 0; i < vs->size(); ++i) fprintf(j, "%s%.3f", i ? "," : "", cols && i < cols->size() ? (*cols)[i].a : 1.0f);
			fprintf(j, "],\"C\":[");
			for (size_t i = 0; i < vs->size(); ++i) { Color4 q = cols && i < cols->size() ? (*cols)[i] : Color4(1, 1, 1, 1); fprintf(j, "%s[%.3f,%.3f,%.3f]", i ? "," : "", q.r, q.g, q.b); }
			fprintf(j, "],\"vc\":%d,\"F\":[", (fx->shaderFlags2 & SLSF2_VERTEX_COLORS) ? 1 : 0);
			for (size_t i = 0; i < tris.size(); ++i) fprintf(j, "%s[%d,%d,%d]", i ? "," : "", tris[i].p1, tris[i].p2, tris[i].p3);
			fprintf(j, "]}");
		}
		fprintf(j, "]\n");
		fclose(j);
	}
	return 0;
}
