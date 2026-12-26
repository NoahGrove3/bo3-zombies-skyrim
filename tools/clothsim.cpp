// clothsim <in.f32> <out.f32>: our own cloth (src/ClothSim.h, the very file the plugin runs) on a body moved by the preview. in: nk nb nl ns nf dt, bones, links, balls, frames of moves
#include "../src/ClothFit.h"
#include <cstdio>
#include <chrono>
#include <cstdlib>
#include <utility>
int main(int, char** v)
{
	float sweepk = -1;
	FILE* f = fopen(v[1], "rb"); auto rd = [&] { float x; if (fread(&x, 4, 1, f) != 1) exit(2); return x; }; const int nk = int(rd()), nb = int(rd()), nl = int(rd()), ns = int(rd()), nf = int(rd()); const float dt = rd(); Cloth::Sim s; auto v3 = [&] { Cloth::V q; q.x = rd(), q.y = rd(), q.z = rd(); return q; };
	for (int i = 0; i < nb; ++i) { Cloth::Bone b; b.rest = v3(); b.parent = int(rd()), b.group = int(rd()); s.bone.push_back(b); }
	for (int i = 0; i < nl; ++i) { Cloth::Link l; l.a = int(rd()), l.b = int(rd()), l.lo = rd(), l.hi = rd(); s.link.push_back(l); }
	for (int i = 0; i < ns; ++i) { Cloth::Ball b; b.bone = int(rd()); b.at = v3(); b.r = rd(); b.group = int(rd()); s.ball.push_back(b); }
	for (auto [n, q] : { std::pair{ "AIR", &s.feel.air }, { "SKIN", &s.feel.skin }, { "INNER", &s.feel.inner }, { "MEM", &s.feel.memory }, { "FLUT", &s.feel.flutter } }) if (auto* e = getenv(n)) *q = float(atof(e)); if (auto* e = getenv("SWP")) sweepk = float(atof(e)); if (auto* e = getenv("SUB")) s.feel.substeps = atoi(e); if (auto* e = getenv("RND")) s.feel.rounds = atoi(e);
	s.floor = 0; s.Build(nk); if (auto* e = getenv("TRUNK")) s.Guard(atoi(e)); if (auto* e = getenv("SWEEP")) s.sweep = sweepk >= 0 ? sweepk : float(atof(e)); if (auto* e = getenv("WORN")) { if (FILE* w = fopen(e, "rb")) { float h; if (fread(&h, 4, 1, w) == 1) { std::vector<char> no(nk); for (auto& c : no) { float q; if (fread(&q, 4, 1, w) != 1) exit(3); c = q > 0; } std::vector<Cloth::Skin> all(static_cast<std::size_t>(h)); for (auto& p : all) { float q[4]; if (fread(q, 4, 4, w) != 4) exit(3); p = { { q[0], q[1], q[2] }, int(q[3]) }; } s.worn = Cloth::Outer(all, s.ball, no); } fclose(w); } }
	FILE* o = fopen(v[2], "wb"); std::vector<Cloth::M> k(nk); double us = 0;
	for (int i = 0; i < nf; ++i) {
		for (auto& m : k) { float q[12]; for (float& y : q) y = rd(); m.a = { q[0], q[1], q[2] }, m.b = { q[4], q[5], q[6] }, m.c = { q[8], q[9], q[10] }, m.t = { q[3], q[7], q[11] }; } const Cloth::V w = v3();
		const auto t0 = std::chrono::steady_clock::now(); s.Step(dt, k.data(), w); us += std::chrono::duration<double, std::micro>(std::chrono::steady_clock::now() - t0).count();
		for (auto& m : s.out) { const float q[12] = { m.a.x, m.a.y, m.a.z, m.t.x, m.b.x, m.b.y, m.b.z, m.t.y, m.c.x, m.c.y, m.c.z, m.t.z }; fwrite(q, 4, 12, o); }
	}
	fclose(o); printf("%d bones, %.0f us a frame\n", nb, us / nf);
}
