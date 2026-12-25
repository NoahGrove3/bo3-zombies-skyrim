// itemshape <in.nif> <out.nif> <shape> [<x turn> <y turn> <z turn>] [near]: one shape of a (skinned) model lifted out as an item of its own - unskinned, its middle at the
// origin, its bounds its own, an inventory marker with the turn (degrees) and nearness given (the Dragon Harness off the dragon)
#include "NifFile.hpp"
#include "ExtraData.hpp"
#include "Shaders.hpp"
#include <cstdio>
#include <cfloat>
#include <cmath>
using namespace nifly;
int main(int c, char** v) {
	if (c < 4) return 1;
	NifFile in; if (in.Load(v[1])) { fprintf(stderr, "cannot load\n"); return 1; }
	auto* s = in.FindBlockByName<NiShape>(v[3]);
	if (!s) { fprintf(stderr, "no shape %s\n", v[3]); return 1; }
	std::vector<Vector3> P = *in.GetVertsForShape(s), N = *in.GetNormalsForShape(s);
	std::vector<Vector2> U = *in.GetUvsForShape(s);
	std::vector<Triangle> T; s->GetTriangles(T);
	float lo[3]{ FLT_MAX, FLT_MAX, FLT_MAX }, hi[3]{ -FLT_MAX, -FLT_MAX, -FLT_MAX };
	for (auto& p : P) { const float a[3]{ p.x, p.y, p.z }; for (int k = 0; k < 3; ++k) lo[k] = std::min(lo[k], a[k]), hi[k] = std::max(hi[k], a[k]); }
	const Vector3 m((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2);
	float r = 0; for (auto& p : P) p -= m, r = std::max(r, p.length());
	NifFile out; out.Create(NiVersion::getSSE());
	auto* o = out.CreateShapeFromData(v[3], &P, &T, &U, &N);
	if (!o) { fprintf(stderr, "not made\n"); return 1; }
	for (uint32_t k = 0; k < 9; ++k) { std::string t; in.GetTextureSlot(s, t, k); if (!t.empty()) out.SetTextureSlot(o, t, k); }
	auto* a = dynamic_cast<BSLightingShaderProperty*>(in.GetShader(s)); auto* b = dynamic_cast<BSLightingShaderProperty*>(out.GetShader(o));
	if (a && b) {
		b->shaderFlags1 = a->shaderFlags1 & ~0x2u;   // (no longer skinned)
		b->shaderFlags2 = a->shaderFlags2, b->glossiness = a->glossiness, b->specularColor = a->specularColor, b->specularStrength = a->specularStrength;
	}
	out.CalcTangentsForShape(o);
	BoundingSphere q; q.center = Vector3(0, 0, 0), q.radius = r; o->SetBounds(q);
	auto k = std::make_unique<BSInvMarker>();
	auto turn = [&](int i) { return static_cast<uint16_t>(c > i ? std::lround(std::fmod(std::stof(v[i]) + 360.0f, 360.0f) * 3.14159265f / 180.0f * 1000.0f) : 0); };
	k->name.get() = "INV", k->rotationX = turn(4), k->rotationY = turn(5), k->rotationZ = turn(6), k->zoom = c > 7 ? std::stof(v[7]) : 1.5f;
	out.GetRootNode()->extraDataRefs.AddBlockRef(out.GetHeader().AddBlock(std::move(k)));
	printf("%s: %zu points, %.1f across\n", v[2], P.size(), 2 * r);
	return out.Save(v[2]) ? 1 : 0;
}
