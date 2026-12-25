// invcheck <nif...>: how each item model stands over its inventory card. Skyrim fits a model to the card by the sphere round everything in it (its
// particles and glows too) and then brings it nearer by its inventory marker; a sphere bigger than what is seen makes the item small, one off
// its middle stands it to one side. One tab-separated line each: nif, sphere radius, the seen model's own radius, how far its middle is off the sphere's (as a share of
// the seen radius), the marker's nearness and turn, fill = seen / sphere * nearness (tools/invsheet.py)
#include "NifFile.hpp"
#include "ExtraData.hpp"
#include "Particles.hpp"
#include "Shaders.hpp"
#include <cstdio>
#include <cmath>
#include <cfloat>
#include <algorithm>
using namespace nifly;
struct Ball { Vector3 c; float r = 0; bool any = false; };
static void merge(Ball& a, const Vector3& c, float r) {
	if (r <= 0) return;
	if (!a.any) { a.c = c, a.r = r, a.any = true; return; }
	const Vector3 d = c - a.c; const float l = d.length();
	if (l + r <= a.r) return;
	if (l + a.r <= r) { a.c = c, a.r = r; return; }
	const float R = (l + r + a.r) / 2;
	a.c = a.c + d * ((R - a.r) / std::max(l, 1e-6f)); a.r = R;
}
static MatTransform mul(const MatTransform& p, const MatTransform& c) {
	MatTransform o; o.rotation = p.rotation * c.rotation; o.scale = p.scale * c.scale; o.translation = p.translation + p.rotation * (c.translation * p.scale); return o;
}
static Vector3 at(const MatTransform& t, const Vector3& v) { return t.translation + t.rotation * (v * t.scale); }
struct Seen { float lo[3]{ FLT_MAX, FLT_MAX, FLT_MAX }, hi[3]{ -FLT_MAX, -FLT_MAX, -FLT_MAX }; std::vector<Vector3> v; };
static Ball walk(NifFile& n, NiAVObject* o, const MatTransform& up, Seen& s) {
	const MatTransform t = mul(up, o->GetTransformToParent());
	Ball b;
	if (auto* nd = dynamic_cast<NiNode*>(o)) {
		for (auto& r : nd->childRefs) if (auto* k = n.GetHeader().GetBlock<NiAVObject>(r)) { const Ball q = walk(n, k, t, s); if (q.any) merge(b, q.c, q.r); }
	} else if (auto* ps = dynamic_cast<NiParticleSystem*>(o)) {
		merge(b, at(t, ps->bounds.center), ps->bounds.radius * t.scale);
	} else if (auto* sh = dynamic_cast<NiShape*>(o)) {
		const auto q = sh->GetBounds();
		merge(b, at(t, q.center), q.radius * t.scale);
		if (dynamic_cast<BSLightingShaderProperty*>(n.GetShader(sh))) if (auto* vs = n.GetVertsForShape(sh)) for (auto& p : *vs) {
			const Vector3 w = at(t, p); const float a[3]{ w.x, w.y, w.z };
			for (int k = 0; k < 3; ++k) s.lo[k] = std::min(s.lo[k], a[k]), s.hi[k] = std::max(s.hi[k], a[k]);
			s.v.push_back(w);
		}
	}
	return b;
}
int main(int c, char** v) {
	for (int i = 1; i < c; ++i) {
		NifFile n;
		if (n.Load(v[i]) || !n.GetRootNode()) { printf("%s\tunreadable\n", v[i]); continue; }
		Seen s; const Ball b = walk(n, n.GetRootNode(), MatTransform(), s);
		float z = 1; int rx = 0, ry = 0, rz = 0, has = 0;
		for (auto& r : n.GetRootNode()->extraDataRefs) if (auto* q = n.GetHeader().GetBlock<BSInvMarker>(r)) z = q->zoom, rx = q->rotationX, ry = q->rotationY, rz = q->rotationZ, has = 1;
		const Vector3 m((s.lo[0] + s.hi[0]) / 2, (s.lo[1] + s.hi[1]) / 2, (s.lo[2] + s.hi[2]) / 2);
		float r = 0; for (auto& p : s.v) r = std::max(r, (p - m).length());
		printf("%s\t%.1f\t%.1f\t%.2f\t%.2f\t%d,%d,%d%s\t%.2f\t%.1f,%.1f,%.1f\n", v[i], b.r, r, r > 0 ? (m - b.c).length() / r : 0, z, rx, ry, rz, has ? "" : " none", b.r > 0 ? r / b.r * z : 0,
			s.hi[0] - s.lo[0], s.hi[1] - s.lo[1], s.hi[2] - s.lo[2]);
	}
}
