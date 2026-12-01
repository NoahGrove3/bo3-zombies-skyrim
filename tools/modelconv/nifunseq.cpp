// nifunseq <in.nif> <out.nif> <sequence> [node s tx ty tz rotXdeg] [emissive r g b mult]:
// a Skyrim effect's looping animation (its controller manager's <sequence>, e.g. AutoLoop) turned into controllers of their own on
// each node and property it moves - looping by themselves wherever the model is shown (a menu's turning model has no one to start a
// sequence) - the manager taken off; optionally one node placed (scaled, moved, turned about X) and every lit shader's glow set.
// (Noah, Nov 30: the Grasp of Apocrypha's tentacles "4k 3D 360 Degrees and hyper realistic", "they need to look magical" - his pick,
// Hermaeus Mora's own from Dragonborn: tools/spellmenu.py, his PC only)
#include "NifFile.hpp"
#include <cmath>
#include <cstdio>
#include <cstring>
#include <cctype>
using namespace nifly;
// (Nov 30) slerp from a to b by k (k 0: a; 1: b)
static Quaternion Slerp(Quaternion a, Quaternion b, float k)
{
	float d = a.w * b.w + a.x * b.x + a.y * b.y + a.z * b.z;
	if (d < 0) { b.w = -b.w; b.x = -b.x; b.y = -b.y; b.z = -b.z; d = -d; }
	float wa, wb;
	if (d > 0.9995f) { wa = 1 - k; wb = k; }
	else { const float th = std::acos(d), sn = std::sin(th); wa = std::sin((1 - k) * th) / sn; wb = std::sin(k * th) / sn; }
	Quaternion q; q.w = wa * a.w + wb * b.w; q.x = wa * a.x + wb * b.x; q.y = wa * a.y + wb * b.y; q.z = wa * a.z + wb * b.z;
	const float n = std::sqrt(q.w * q.w + q.x * q.x + q.y * q.y + q.z * q.z); q.w /= n; q.x /= n; q.y /= n; q.z /= n;
	return q;
}
int main(int argc, char** argv)
{
	if (argc < 4) { fprintf(stderr, "usage: nifunseq in out sequence [node s tx ty tz rx] [emissive r g b mult]\n"); return 1; }
	NifFile nif;
	if (nif.Load(argv[1])) { fprintf(stderr, "load failed\n"); return 1; }
	auto& hdr = nif.GetHeader();
	NiControllerSequence* seq = nullptr;
	for (uint32_t i = 0; i < hdr.GetNumBlocks(); ++i)
		if (auto* s = hdr.GetBlock<NiControllerSequence>(i); s && s->name.get() == argv[3]) seq = s;
	if (!seq) { fprintf(stderr, "no sequence %s\n", argv[3]); return 1; }
	int made = 0, reused = 0;
	for (auto& cl : seq->controlledBlocks) {
		const std::string node = cl.nodeName.get(), ctype = cl.ctrlType.get(), ptype = cl.propType.get();
		if (cl.interpolatorRef.IsEmpty()) continue;
		if (ctype == "NiTransformController") {
			auto* n = nif.FindBlockByName<NiAVObject>(node);
			if (!n) continue;
			auto c = std::make_unique<NiTransformController>();
			c->flags = 0x48; c->frequency = 1.0f; c->phase = 0.0f; c->startTime = seq->startTime; c->stopTime = seq->stopTime;
			c->targetRef.index = hdr.GetBlockID(n);
			c->interpolatorRef.index = cl.interpolatorRef.index;
			c->nextControllerRef.index = n->controllerRef.index;
			n->controllerRef.index = hdr.AddBlock(std::move(c));
			++made;
			continue;
		}
		// a property's controller (its glow, its alpha cut-off): already on the property - given the loop's interpolator, freed of the manager
		auto* sh = nif.FindBlockByName<NiShape>(node);
		if (!sh) continue;
		NiObjectNET* prop = nullptr;
		if (ptype.find("Alpha") != std::string::npos) { if (auto* r = sh->AlphaPropertyRef()) prop = hdr.GetBlock<NiObjectNET>(r->index); }
		else if (auto* r = sh->ShaderPropertyRef()) prop = hdr.GetBlock<NiObjectNET>(r->index);
		if (!prop) continue;
		for (uint32_t ci = prop->controllerRef.index; ci != NIF_NPOS;) {
			auto* c = hdr.GetBlock<NiTimeController>(ci);
			if (!c) break;
			if (ctype == c->GetBlockName()) {
				if (auto* si = dynamic_cast<NiSingleInterpController*>(c)) {
					si->interpolatorRef.index = cl.interpolatorRef.index;
					c->flags = 0x48; c->frequency = 1.0f; c->startTime = seq->startTime; c->stopTime = seq->stopTime;
					++reused;
				}
				break;
			}
			ci = c->nextControllerRef.index;
		}
	}
	// the manager off the root (its sequences are left unused)
	if (auto* root = nif.GetRootNode()) {
		for (uint32_t ci = root->controllerRef.index; ci != NIF_NPOS;) {
			auto* c = hdr.GetBlock<NiTimeController>(ci);
			if (!c) break;
			const uint32_t next = c->nextControllerRef.index;
			if (!strcmp(c->GetBlockName(), "NiControllerManager") || !strcmp(c->GetBlockName(), "NiMultiTargetTransformController")) root->controllerRef.index = next;
			ci = next;
		}
	}
	int a = 4;
	if (argc >= a + 6 && strcmp(argv[a], "emissive")) {
		if (auto* n = nif.FindBlockByName<NiAVObject>(argv[a])) {
			MatTransform t;
			const float r = std::atof(argv[a + 5]) * 3.14159265f / 180.0f;
			t.rotation = Matrix3(1, 0, 0, 0, std::cos(r), -std::sin(r), 0, std::sin(r), std::cos(r));
			t.scale = std::atof(argv[a + 1]); t.translation = Vector3(std::atof(argv[a + 2]), std::atof(argv[a + 3]), std::atof(argv[a + 4]));
			n->SetTransformToParent(t);
		}
		a += 6;
	}
	if (argc >= a + 5 && !strcmp(argv[a], "emissive")) {
		for (uint32_t i = 0; i < hdr.GetNumBlocks(); ++i)
			if (auto* ls = hdr.GetBlock<BSLightingShaderProperty>(i)) {
				ls->emissiveColor = Vector3(std::atof(argv[a + 1]), std::atof(argv[a + 2]), std::atof(argv[a + 3]));
				ls->emissiveMultiple = std::atof(argv[a + 4]);
				ls->shaderFlags1 |= 0x400000;   // (its glow lit: SLSF1 Own_Emit)
			}
	}
	// glowmap <texture>: the tentacles' own skin (the shapes wearing GrowTenticle) lit from within by a glow map - Skyrim's glow shader,
	// its veins burning in the emissive colour
	for (int i = 4; i + 1 < argc; ++i)
		if (!strcmp(argv[i], "glowmap")) {
			for (auto* sh : nif.GetShapes()) {
				std::string t0; nif.GetTextureSlot(sh, t0, 0);
				std::string low = t0; for (auto& ch : low) ch = (char)tolower(ch);
				if (low.find("growtenticle") == std::string::npos) continue;
				auto* ls = dynamic_cast<BSLightingShaderProperty*>(nif.GetShader(sh));
				if (!ls) continue;
				ls->SetShaderType(BSLSP_GLOWMAP);
				std::string g = argv[i + 1]; nif.SetTextureSlot(sh, g, 2);
				std::string none; nif.SetTextureSlot(sh, none, 4);   // (no cubemap: the glow shader has none)
				ls->shaderFlags1 &= ~0x80u;   // (Environment_Mapping off)
				ls->shaderFlags2 |= 0x40u;    // (Glow_Map on)
			}
		}
	// fatten <f>: the tentacles thicker (their skin's points pushed out from their length, which runs along y in their bind space)
	for (int i = 4; i + 1 < argc; ++i)
		if (!strcmp(argv[i], "fatten")) {
			const float f = std::atof(argv[i + 1]);
			for (auto* sh : nif.GetShapes()) {
				std::string t0; nif.GetTextureSlot(sh, t0, 0);
				std::string low = t0; for (auto& ch : low) ch = (char)tolower(ch);
				if (low.find("growtenticle") == std::string::npos) continue;
				if (auto* V = nif.GetVertsForShape(sh)) {
					std::vector<Vector3> W(*V);
					for (auto& p : W) { p.x *= f; p.z *= f; }
					nif.SetVertsForShape(sh, W);
					nif.UpdateSkinPartitions(sh);   // (SE keeps a copy of a skinned shape's points in its partition: that too)
					sh->UpdateBounds();
				}
			}
		}
	// straighten <k>: the tentacles standing up - every bend along them (each bone's turn on the one below it) eased toward none by k
	// (0 straight, 1 as Skyrim has it), their roots' leans the same toward their rest; the loop's motion kept, smaller
	for (int i = 4; i + 1 < argc; ++i)
		if (!strcmp(argv[i], "straighten")) {
			const float k = std::atof(argv[i + 1]);
			Quaternion I; I.w = 1; I.x = I.y = I.z = 0;
			int eased = 0;
			for (uint32_t bi = 0; bi < hdr.GetNumBlocks(); ++bi) {
				auto* tc = hdr.GetBlock<NiTransformController>(bi);
				if (!tc) continue;
				auto* node = hdr.GetBlock<NiNode>(tc->targetRef.index);
				auto* ip = hdr.GetBlock<NiTransformInterpolator>(tc->interpolatorRef.index);
				if (!node || !ip) continue;
				auto* par = nif.GetParentNode(node);
				const bool child = par && par->name.get().rfind("bone", 0) == 0;
				const Quaternion ref = child ? I : ip->rotation;
				ip->rotation = Slerp(ref, ip->rotation, k);
				if (auto* d = hdr.GetBlock<NiTransformData>(ip->dataRef.index)) {
					for (auto& key : d->quaternionKeys) key.value = Slerp(ref, key.value, k);
					if (d->rotationType == XYZ_ROTATION_KEY) printf("note: %s has XYZ rotation keys (left as they are)\n", node->name.get().c_str());
				}
				if (child) {
					auto t = node->GetTransformToParent();
					t.rotation = Matrix3();   // (its rest straight too: the menu shows it before the loop's first key)
					node->SetTransformToParent(t);
				}
				++eased;
			}
			printf("straightened %d bones by %.2f\n", eased, k);
		}
	if (nif.Save(argv[2])) { fprintf(stderr, "save failed\n"); return 1; }
	printf("%s: %d transform controllers made, %d property controllers looping\n", argv[3], made, reused);
	return 0;
}
