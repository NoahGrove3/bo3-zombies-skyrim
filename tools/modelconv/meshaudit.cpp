// meshaudit <nif...>: every shape whose geometry the game can't draw right - 65535 vertices (cut off at Skyrim's 16-bit limit), a textured shader with no
// texture coordinates, a triangle pointing past the last vertex, a position not a number (Dec 23: the sickle's rune glow drew as green beams over the whole screen)
#include "NifFile.hpp"
#include "Shaders.hpp"
#include <cstdio>
#include <cmath>
using namespace nifly;
int main(int c, char** v) {
	int bad = 0, n = 0;
	for (int i = 1; i < c; ++i) {
		NifFile nif;
		if (nif.Load(v[i])) { printf("CAN'T READ %s\n", v[i]); ++bad; continue; }
		for (auto* s : nif.GetShapes()) {
			++n;
			const auto nv = s->GetNumVertices();
			std::vector<Triangle> t; s->GetTriangles(t);
			unsigned over = 0; for (auto& q : t) if (q.p1 >= nv || q.p2 >= nv || q.p3 >= nv) ++over;
			unsigned nan = 0; if (auto* p = nif.GetVertsForShape(s)) for (auto& q : *p) if (!std::isfinite(q.x + q.y + q.z) || std::abs(q.x) + std::abs(q.y) + std::abs(q.z) > 1e6f) ++nan;
			const bool tex = nif.GetShader(s) != nullptr, uv = s->HasUVs();
			std::string why;
			if (nv >= 65535) why += " full(" + std::to_string(nv) + ")";
			if (t.size() >= 65535) why += " tris(" + std::to_string(t.size()) + ")";
			if (tex && !uv) why += " no-uv";
			if (over) why += " past-the-end(" + std::to_string(over) + ")";
			if (nan) why += " not-numbers(" + std::to_string(nan) + ")";
			if (!why.empty()) printf("%s | %s | v %u t %zu |%s\n", v[i], s->name.get().c_str(), (unsigned)nv, t.size(), why.c_str()), ++bad;
		}
	}
	printf("%d shapes, %d bad\n", n, bad);
	return bad != 0;
}
