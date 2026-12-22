// rigwrite <job.txt>: write a skinned character NIF from bones (bind transforms) + weighted mesh (tools/autorig.py).
// (derived from bowconv) (template NIF keeps its Bow_* bones, behavior graph,
// collision and markers; its shapes are replaced). Python (tools/bows.py) does the placement and the weights.
// Job file:
//   template <vanilla bow nif>
//   out <nif>
//   shape <name> diffuse=<tex> normal=<tex> [glow=<tex> emit=r,g,b emitmult=<f>] [alpha=add] [spec=<f>] [gloss=<f>]
//   v x y z u v nx ny nz b0 w0 [b1 w1 [b2 w2 [b3 w3]]]      (b = index into the bone list below)
//   t a b c
// Bones (fixed order): Bow_MidBone Bow_LoBone1 Bow_LoBone2 Bow_StringBone1 Bow_UpBone1 Bow_UpBone2 Bow_StringBone2
#include "NifFile.hpp"
#include <cstdio>
#include <fstream>
#include <map>
#include <sstream>
using namespace nifly;


struct Shape
{
	std::string                            name, diffuse, normal, glow, alpha;
	Vector3                                emit{ 1, 1, 1 };
	float                                  emitMult = 1, spec = 0.4f, gloss = 60;
	std::vector<Vector3>                   v, n;
	std::vector<Vector2>                   uv;
	std::vector<Triangle>                  t;
	std::vector<std::vector<std::pair<int, float>>> w;
};

int main(int argc, char** argv)
{
	if (argc < 2) { fprintf(stderr, "usage: bowconv job.txt\n"); return 1; }
	std::ifstream in(argv[1]);
	std::string   line, tmpl, out;
	std::vector<std::string> boneNames; std::vector<MatTransform> boneXf;
	std::vector<Shape> shapes;
	std::map<int, int> boneUnder; std::vector<std::pair<std::string, std::string>> extras; bool compact = false;   // (Dec 22, cloth bones: `under <bone> <its parent>`, `extra <name>|<value>`, `compact` - each shape lists only the bones that hold it; a shape named CC_* is hidden)
	while (std::getline(in, line)) {
		std::istringstream ss(line);
		std::string k;
		ss >> k;
		if (k == "template") std::getline(ss >> std::ws, tmpl);
		else if (k == "out") std::getline(ss >> std::ws, out);
		else if (k == "bone") {
			std::string rest; std::getline(ss >> std::ws, rest);
			auto bar = rest.find('|'); boneNames.push_back(rest.substr(0, bar));
			std::istringstream vs(rest.substr(bar + 1)); MatTransform x; float r[9];
			vs >> x.translation.x >> x.translation.y >> x.translation.z;
			for (float& f : r) vs >> f;
			for (int i = 0; i < 3; ++i) for (int j = 0; j < 3; ++j) x.rotation[i][j] = r[i * 3 + j];
			boneXf.push_back(x);
		}
		else if (k == "under") { int a, b; ss >> a >> b; boneUnder[a] = b; }
		else if (k == "compact") compact = true;
		else if (k == "extra") { std::string rest; std::getline(ss >> std::ws, rest); auto bar = rest.find('|'); extras.push_back({ rest.substr(0, bar), rest.substr(bar + 1) }); }
		else if (k == "shape") {
			shapes.emplace_back();
			auto& s = shapes.back();
			ss >> s.name;
			std::string kv;
			while (ss >> kv) {
				auto eq = kv.find('=');
				if (eq == std::string::npos) continue;
				auto key = kv.substr(0, eq), val = kv.substr(eq + 1);
				if (key == "diffuse") s.diffuse = val;
				else if (key == "normal") s.normal = val;
				else if (key == "glow") s.glow = val;
				else if (key == "alpha") s.alpha = val;
				else if (key == "emit") sscanf(val.c_str(), "%f,%f,%f", &s.emit.x, &s.emit.y, &s.emit.z);
				else if (key == "emitmult") s.emitMult = std::stof(val);
				else if (key == "spec") s.spec = std::stof(val);
				else if (key == "gloss") s.gloss = std::stof(val);
			}
		} else if (k == "v" && !shapes.empty()) {
			auto& s = shapes.back();
			float x, y, z, u, vv, nx, ny, nz;
			ss >> x >> y >> z >> u >> vv >> nx >> ny >> nz;
			s.v.emplace_back(x, y, z), s.uv.emplace_back(u, vv), s.n.emplace_back(nx, ny, nz);
			std::vector<std::pair<int, float>> ws;
			int b; float wt;
			while (ss >> b >> wt) ws.push_back({ b, wt });
			s.w.push_back(ws);
		} else if (k == "t" && !shapes.empty()) {
			int a, b, c; ss >> a >> b >> c;
			shapes.back().t.emplace_back(a, b, c);
		}
	}
	NifFile nif;
	nif.Create(NiVersion::getSSE());
	nif.GetRootNode()->name.get() = "Scene Root";
	const int nb = int(boneNames.size());
	std::vector<int> boneId(nb);
	std::vector<MatTransform> boneGlobal = boneXf;
	for (int i = 0; i < nb; ++i) {   // (a bone comes after the one it hangs under)
		auto u = boneUnder.find(i);
		auto* parent = u == boneUnder.end() ? nif.GetRootNode() : nif.GetHeader().GetBlock<NiNode>(boneId[u->second]);
		boneId[i] = nif.GetBlockID(nif.AddNode(boneNames[i], u == boneUnder.end() ? boneXf[i] : boneXf[u->second].InverseTransform().ComposeTransforms(boneXf[i]), parent));
	}
	for (auto& [n, x] : extras) { auto e = std::make_unique<NiStringExtraData>(); e->name.get() = n; e->stringData.get() = x; nif.AssignExtraData(nif.GetRootNode(), std::move(e)); }
	const auto allId = boneId; const auto allGlobal = boneGlobal;
	for (auto& s : shapes) {
		if (compact) {
			std::map<int, int> re; for (auto& w : s.w) for (auto& [b, x] : w) re[b] = 0;
			boneId.clear(), boneGlobal.clear(); for (auto& [b, i] : re) i = int(boneId.size()), boneId.push_back(allId[b]), boneGlobal.push_back(allGlobal[b]);
			for (auto& w : s.w) for (auto& [b, x] : w) b = re[b];
		}
		const int nb = int(boneId.size());
		NiShape* sh = nif.CreateShapeFromData(s.name, &s.v, &s.t, &s.uv, &s.n);
		nif.CreateSkinning(sh);
		std::vector<int> ids(boneId.begin(), boneId.end());
		nif.SetShapeBoneIDList(sh, ids);
		for (int bi = 0; bi < nb; ++bi) {
			const MatTransform toBone = boneGlobal[bi].InverseTransform();
			nif.SetShapeTransformSkinToBone(sh, bi, toBone);
			std::unordered_map<uint16_t, float> wm;
			for (uint32_t v = 0; v < s.w.size(); ++v)
				for (auto& [b, x] : s.w[v]) if (b == bi && x > 0) wm[uint16_t(v)] = x;
			nif.SetShapeBoneWeights(s.name, bi, wm);
			std::vector<Vector3> pts;
			for (auto& [v, x] : wm) pts.push_back(toBone.ApplyTransform(s.v[v]));
			if (pts.empty()) pts.push_back(Vector3());
			Vector3 c; for (auto& p : pts) c += p; c /= float(pts.size());
			float r = 0; for (auto& p : pts) r = std::max(r, (p - c).length());
			BoundingSphere bs(c, r + 1.0f);
			nif.SetShapeBoneBounds(s.name, bi, bs);
		}
		for (uint32_t v = 0; v < s.w.size(); ++v) {
			std::vector<uint8_t> bids; std::vector<float> wts;
			for (auto& [b, x] : s.w[v]) if (x > 0 && bids.size() < 4) bids.push_back(uint8_t(b)), wts.push_back(x);
			nif.SetShapeVertWeights(s.name, v, bids, wts);
		}
		nif.UpdateSkinPartitions(sh);
		nif.CalcTangentsForShape(sh);
		if (!s.diffuse.empty()) nif.SetTextureSlot(sh, s.diffuse, 0);
		if (!s.normal.empty()) nif.SetTextureSlot(sh, s.normal, 1);
		if (auto* ls = dynamic_cast<BSLightingShaderProperty*>(nif.GetShader(sh))) {
			ls->shaderFlags1 = SLSF1_SPECULAR | SLSF1_SKINNED | SLSF1_RECEIVE_SHADOWS | SLSF1_CAST_SHADOWS | SLSF1_REMAPPABLE_TEXTURES | SLSF1_ZBUFFER_TEST;
			ls->shaderFlags2 = SLSF2_ZBUFFER_WRITE | SLSF2_DOUBLE_SIDED;
			ls->specularStrength = s.spec, ls->glossiness = s.gloss;
			if (!s.glow.empty()) {
				nif.SetTextureSlot(sh, s.glow, 2);
				ls->SetShaderType(BSLSP_GLOWMAP);
				ls->shaderFlags2 |= SLSF2_GLOW_MAP;
				ls->shaderFlags1 |= SLSF1_OWN_EMIT;   // (Dec 22, his game: without it the runes never lit - as Dec 20's altar)
				ls->emissiveColor = s.emit, ls->emissiveMultiple = s.emitMult;
			}
		}
		if (s.alpha == "test") {   // (cut-out cloth: a hard edge from the texture's alpha)
			auto a = std::make_unique<NiAlphaProperty>(); a->flags = 0x12EC; a->threshold = 118; nif.AssignAlphaProperty(sh, std::move(a));
		}
		if (s.alpha == "add") {
			auto a = std::make_unique<NiAlphaProperty>();
			a->flags = 0x000D;
			a->threshold = 96;
			if (auto* ls = dynamic_cast<BSLightingShaderProperty*>(nif.GetShader(sh))) ls->shaderFlags2 &= ~SLSF2_ZBUFFER_WRITE;
			nif.AssignAlphaProperty(sh, std::move(a));
		}
		if (s.name.rfind("CC_", 0) == 0) sh->flags |= 1;   // (never drawn: only for touching)
		printf("shape %s: %zu verts %zu tris\n", s.name.c_str(), s.v.size(), s.t.size());
	}
	if (nif.Save(out)) { fprintf(stderr, "save failed\n"); return 1; }
	printf("wrote %s\n", out.c_str());
}
