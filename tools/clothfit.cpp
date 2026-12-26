// clothfit <in.f32> <out.f32>: src/ClothFit.h, the plugin's own file, for the previews. in: cols, grid points, balls, skin points, with bare?; then the bare reaches; then x y z each; bone x y z r; x y z bone. out: x y z each, then each ball's r
#include "../src/ClothFit.h"
#include <cstdio>
#include <cstdlib>
int main(int, char** v)
{
	FILE* f = fopen(v[1], "rb"); auto rd = [&] { float x; if (fread(&x, 4, 1, f) != 1) exit(2); return x; }; const int c = int(rd()), n = int(rd()), nb = int(rd()), ns = int(rd()), wb = int(rd()); std::vector<float> bare(wb ? nb : 0); for (auto& q : bare) q = rd(); auto v3 = [&] { Cloth::V q; q.x = rd(), q.y = rd(), q.z = rd(); return q; };
	std::vector<Cloth::V> g(n); for (auto& q : g) q = v3(); std::vector<Cloth::Ball> b(nb); for (auto& q : b) q.bone = int(rd()), q.at = v3(), q.r = rd(), q.group = 1; std::vector<Cloth::Skin> s(ns); for (auto& q : s) q.at = v3(), q.bone = int(rd());
	auto o = Cloth::Fit(g, c, s, b, bare); FILE* w = fopen(v[2], "wb"); for (auto& q : o) fwrite(&q, 4, 3, w); for (auto& q : b) fwrite(&q.r, 4, 1, w); fclose(w);
}
