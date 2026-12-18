// headgraft <base.nif> <donor.nif> <out.nif> <donor shape> <cut> <sx> <sy> <sz> <cx> <cy> <cz> <tx> <ty> <tz> <tex0> <tex1> <tex5|-> [drop...]
// (Noah, Dec 18: the hammers "Skyrim hammer heads" - "Skyrim carving, my colours") one shape of a Skyrim weapon, cut to what stands above
// <cut> along its own length (its local y), laid into our model: each kept vertex (v - c) scaled per axis by s and moved to t, normals
// turned with it, tangents worked out again; its colour, normal and specular maps pointed at our recoloured copies; the named shapes of
// the base (our old head and its glow layers) taken out first. Only on his PC's Skyrim files, never committed.
#include "NifFile.hpp"
#include <cstdio>
#include <cstdlib>
#include <string>
#include <vector>
using namespace nifly;
int main(int argc, char** argv)
{
	if (argc < 18) { fprintf(stderr, "usage: headgraft base donor out shape cut sx sy sz cx cy cz tx ty tz tex0 tex1 tex5 [drop...]\n"); return 1; }
	NifFile base, donor;
	if (base.Load(argv[1]) || donor.Load(argv[2])) { fprintf(stderr, "load failed\n"); return 1; }
	for (int i = 18; i < argc; ++i)
		if (auto* s = base.FindBlockByName<NiShape>(argv[i])) base.DeleteShape(s), printf("dropped %s\n", argv[i]);
	NiShape* src = donor.FindBlockByName<NiShape>(argv[4]);
	if (!src) { fprintf(stderr, "no shape %s\n", argv[4]); return 1; }
	const float cut = std::stof(argv[5]);
	const Vector3 s(std::stof(argv[6]), std::stof(argv[7]), std::stof(argv[8])), c(std::stof(argv[9]), std::stof(argv[10]), std::stof(argv[11])),
		t(std::stof(argv[12]), std::stof(argv[13]), std::stof(argv[14]));
	// cut in the donor first (its own vertex order)
	std::vector<Vector3> V; donor.GetVertsForShape(src, V);
	std::vector<uint16_t> del;
	for (size_t i = 0; i < V.size(); ++i) if (V[i].y < cut) del.push_back(static_cast<uint16_t>(i));
	if (!del.empty() && donor.DeleteVertsForShape(src, del)) { fprintf(stderr, "nothing left above the cut\n"); return 1; }
	auto* sh = base.CloneShape(src, std::string("SkyHead_") + argv[4], &donor);
	if (!sh) { fprintf(stderr, "clone failed\n"); return 1; }
	std::vector<Vector3> W; base.GetVertsForShape(sh, W);
	const std::vector<Vector3>* N0 = base.GetNormalsForShape(sh);
	std::vector<Vector3> N = N0 ? *N0 : std::vector<Vector3>();
	for (auto& v : W) v = Vector3((v.x - c.x) * s.x + t.x, (v.y - c.y) * s.y + t.y, (v.z - c.z) * s.z + t.z);
	for (auto& n : N) { n = Vector3(n.x / s.x, n.y / s.y, n.z / s.z); n.Normalize(); }
	base.SetVertsForShape(sh, W);
	if (!N.empty()) base.SetNormalsForShape(sh, N);
	base.CalcTangentsForShape(sh);
	sh->SetTransformToParent(MatTransform());
	std::string t0 = argv[15], t1 = argv[16], t5 = argv[17];
	base.SetTextureSlot(sh, t0, 0); base.SetTextureSlot(sh, t1, 1);
	if (t5 != "-") base.SetTextureSlot(sh, t5, 5);
	if (const char* e = getenv("HG_TEX4")) { std::string t4 = e; base.SetTextureSlot(sh, t4, 4); }  // the env map (Dwarven's bronze one swapped for plain steel)
	// HG_GLOW="<glow map> r g b mult": his runes lit (Dec 18, "Should glow too" - as in each picture, soft and breathing:
	// tools/modelconv/fxbreathe gives every glow-mapped part its slow emissive breath)
	if (const char* e = getenv("HG_GLOW")) {
		char tex[512]; float r, g, b, m;
		if (sscanf(e, "%511s %f %f %f %f", tex, &r, &g, &b, &m) == 5) {
			auto* sp = dynamic_cast<BSLightingShaderProperty*>(base.GetShader(sh));
			if (sp) {
				sp->SetShaderType(BSLSP_GLOWMAP);
				sp->shaderFlags2 |= SLSF2_GLOW_MAP;
				sp->shaderFlags1 |= SLSF1_OWN_EMIT;
				sp->SetEmissiveColor(Color4(r, g, b, 1.0f)); sp->SetEmissiveMultiple(m);
				{ std::string ts(tex); base.SetTextureSlot(sh, ts, 2); }
				printf("glow %s\n", tex);
			}
		}
	}
	sh->UpdateBounds();
	if (base.Save(argv[3])) { fprintf(stderr, "save failed\n"); return 1; }
	printf("grafted %zu verts (cut %zu)\n", W.size(), del.size());
	return 0;
}
