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
#include <map>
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
				if (std::fabs(ip->rotation.w) < 1e30f) ip->rotation = Slerp(ref, ip->rotation, k);   // (FLT_MAX: no rest of its own - its keys rule)
				if (auto* d = hdr.GetBlock<NiTransformData>(ip->dataRef.index)) {
					for (auto& key : d->quaternionKeys) key.value = Slerp(ref, key.value, k);
					if (d->rotationType == XYZ_ROTATION_KEY) printf("note: %s has XYZ rotation keys (left as they are)\n", node->name.get().c_str());
				}
				if (child && !(hdr.GetBlock<NiTransformData>(ip->dataRef.index) && hdr.GetBlock<NiTransformData>(ip->dataRef.index)->rotationType == XYZ_ROTATION_KEY)) {
					auto t = node->GetTransformToParent();
					t.rotation = Matrix3();   // (its rest straight too: the menu shows it before the loop's first key)
					node->SetTransformToParent(t);
				}
				++eased;
			}
			printf("straightened %d bones by %.2f\n", eased, k);
		}
	// spread <k>: (Noah, Dec 1: "like a green octopus tenticles") the tentacles' roots moved apart from their middle by k, so they
	// part like an octopus's arms instead of rising in one bundle - each root bone, its rest and every key of its loop, moved alike
	for (int i = 4; i + 1 < argc; ++i)
		if (!strcmp(argv[i], "spread")) {
			const float k = std::atof(argv[i + 1]);
			std::vector<std::pair<NiNode*, NiTransformInterpolator*>> roots;
			for (uint32_t bi = 0; bi < hdr.GetNumBlocks(); ++bi) {
				auto* node = hdr.GetBlock<NiNode>(bi);
				if (!node || node->name.get().rfind("bone", 0) != 0) continue;
				auto* par = nif.GetParentNode(node);
				if (!par || par->name.get().rfind("bone", 0) == 0) continue;
				NiTransformInterpolator* ip = nullptr;   // (its loop, if it has one)
				for (uint32_t ci = node->controllerRef.index; ci != NIF_NPOS;) {
					auto* c = hdr.GetBlock<NiTimeController>(ci); if (!c) break;
					if (auto* tc = dynamic_cast<NiTransformController*>(c)) ip = hdr.GetBlock<NiTransformInterpolator>(tc->interpolatorRef.index);
					ci = c->nextControllerRef.index;
				}
				roots.emplace_back(node, ip);
			}
			Vector3 C;
			for (auto& [n, ip] : roots) C += n->GetTransformToParent().translation;
			if (!roots.empty()) C /= float(roots.size());
			for (auto& [n, ip] : roots) {
				auto t = n->GetTransformToParent();
				Vector3 d = (t.translation - C) * (k - 1.0f); d.z = 0.0f;   // (apart across, not up)
				t.translation += d; n->SetTransformToParent(t);
				if (!ip) continue;
				ip->translation += d;
				if (auto* dat = hdr.GetBlock<NiTransformData>(ip->dataRef.index))
					for (uint32_t q = 0; q < dat->translations.GetNumKeys(); ++q) { auto key = dat->translations.GetKey(q); key.value += d; dat->translations.SetKey(q, key); }
			}
			printf("spread %zu roots by %.2f\n", roots.size(), k);
		}
	// wiggle <period> <ampDeg> <curlDeg>: (Noah, Dec 1: "make the tenticle animation like little arnies from black ops 3 zombies")
	// the tentacles' own motion replaced by a squirming octopus arm's: down each one a wave runs from root to tip - every joint
	// bending a little after the one below it, round in a loop (two ways at once, so the tip draws a circle, not a line) - each
	// tentacle in its own time, all of it curled softly inward; one loop of <period> seconds, smooth (a key every 1/30 s)
	for (int i = 4; i + 3 < argc; ++i)
		if (!strcmp(argv[i], "wiggle")) {
			const float P = std::atof(argv[i + 1]), amp = std::atof(argv[i + 2]) * 3.14159265f / 180.0f, curl = std::atof(argv[i + 3]) * 3.14159265f / 180.0f;
			float t0w = 0.0f;   // (wigglephase <t>: its rest the loop's moment t - the workshop's frames)
			for (int j = 4; j + 1 < argc; ++j) if (!strcmp(argv[j], "wigglephase")) t0w = std::atof(argv[j + 1]);
			std::map<std::string, int> arm;   // (which tentacle a bone is on: its root's order)
			int arms = 0, done = 0;
			for (uint32_t bi = 0; bi < hdr.GetNumBlocks(); ++bi) {
				auto* tc = hdr.GetBlock<NiTransformController>(bi);
				if (!tc) continue;
				auto* node = hdr.GetBlock<NiNode>(tc->targetRef.index);
				auto* ip = hdr.GetBlock<NiTransformInterpolator>(tc->interpolatorRef.index);
				if (!node || !ip) continue;
				int depth = 0; NiNode* root = node;
				for (auto* p = nif.GetParentNode(node); p && p->name.get().rfind("bone", 0) == 0; p = nif.GetParentNode(p)) { ++depth; root = p; }
				if (depth == 0) continue;
				if (!arm.count(root->name.get())) arm[root->name.get()] = arms++;
				const float ph = arm[root->name.get()] * 2.1f;
				auto* d = hdr.GetBlock<NiTransformData>(ip->dataRef.index);
				if (!d) continue;
				d->xRotations.ClearKeys(); d->yRotations.ClearKeys(); d->zRotations.ClearKeys();
				d->translations.ClearKeys(); d->scales.ClearKeys();
				d->quaternionKeys.clear();
				d->rotationType = LINEAR_KEY;
				const int n = std::max(8, int(P * 30.0f));
				auto at = [&](float t) {
					const float w = 2.0f * 3.14159265f * t / P - depth * 0.9f + ph;
					const float ax = curl * (0.6f + 0.25f * depth) + amp * std::sin(w), az = amp * 0.7f * std::cos(w + 0.5f);
					Quaternion qx; qx.w = std::cos(ax / 2); qx.x = std::sin(ax / 2); qx.y = 0; qx.z = 0;
					Quaternion qz; qz.w = std::cos(az / 2); qz.x = 0; qz.y = 0; qz.z = std::sin(az / 2);
					Quaternion q; q.w = qx.w * qz.w; q.x = qx.x * qz.w; q.y = qx.x * qz.z; q.z = qx.w * qz.z;   // (qx * qz)
					return q;
				};
				for (int k = 0; k <= n; ++k) {
					NiAnimationKey<Quaternion> key; key.type = LINEAR_KEY; key.time = P * k / n; key.value = at(key.time);
					d->quaternionKeys.push_back(key);
				}
				const auto rest = node->GetTransformToParent();
				ip->translation = rest.translation; ip->scale = 1.0f; ip->rotation = at(0.0f);
				tc->startTime = 0.0f; tc->stopTime = P; tc->frequency = 1.0f;
				// (its rest the loop's first moment, so a still picture of it - the workshop's - shows it so)
				auto t0 = rest; const auto q = at(t0w);
				const float w = q.w, x = q.x, y = q.y, z = q.z;
				t0.rotation = Matrix3(1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w),
				                      2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w),
				                      2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y));
				node->SetTransformToParent(t0);
				++done;
			}
			printf("wiggle: %d joints on %d tentacles, a %.1f s loop\n", done, arms, P);
		}
	// speed <f>: the whole loop slower (or faster) - every controller we set going runs at that frequency
	for (int i = 4; i + 1 < argc; ++i)
		if (!strcmp(argv[i], "speed")) {
			const float f = std::atof(argv[i + 1]);
			for (uint32_t bi = 0; bi < hdr.GetNumBlocks(); ++bi)
				if (auto* c = hdr.GetBlock<NiTimeController>(bi); c && c->flags == 0x48) c->frequency = f;
		}
	// aura <texture> <r> <g> <b> <scale> <grow> <vscroll>: (Noah, Dec 1: "green magical effect on the actual tenticles") a skin of
	// green light on each tentacle - a copy of it a little fatter, skinned to the same bones (so it writhes with it), unlit and
	// added, bright at its edges (rim), the texture flowing along it
	for (int i = 4; i + 7 < argc; ++i)
		if (!strcmp(argv[i], "aura")) {
			const std::string tex = argv[i + 1];
			const float r = std::atof(argv[i + 2]), g = std::atof(argv[i + 3]), b = std::atof(argv[i + 4]), sc = std::atof(argv[i + 5]), grow = std::atof(argv[i + 6]), vs = std::atof(argv[i + 7]);
			std::vector<NiShape*> src;
			for (auto* sh : nif.GetShapes()) {
				std::string t0; nif.GetTextureSlot(sh, t0, 0);
				std::string low = t0; for (auto& ch : low) ch = (char)tolower(ch);
				if (low.find("tenticle") != std::string::npos && sh->IsSkinned()) src.push_back(sh);
			}
			for (auto* sh : src) {
				auto* c = nif.CloneShape(sh, sh->name.get() + "_Aura");
				if (!c) continue;
				if (auto* V = nif.GetVertsForShape(c)) {
					std::vector<Vector3> W(*V);
					for (auto& p : W) { p.x *= grow; p.z *= grow; }
					nif.SetVertsForShape(c, W);
					nif.UpdateSkinPartitions(c);
				}
				auto fx = std::make_unique<BSEffectShaderProperty>();
				fx->sourceTexture.get() = tex;
				fx->baseColor = Color4(r, g, b, 1.0f);
				fx->baseColorScale = sc;
				fx->shaderFlags1 = 0x80000000u | 0x40u | 0x2u;   // ZBuffer test, falloff, skinned
				fx->shaderFlags2 = 0x10u;                         // double-sided
				fx->falloffStartAngle = 1.0f; fx->falloffStopAngle = 0.0f; fx->falloffStartOpacity = 0.0f; fx->falloffStopOpacity = 1.0f;   // (rim)
				const auto ref = hdr.AddBlock(std::move(fx));
				if (std::fabs(vs) > 0.01f) {
					auto data = std::make_unique<NiFloatData>();
					data->data.SetInterpolationType(LINEAR_KEY);
					NiAnimationKey<float> k0; k0.type = LINEAR_KEY; k0.time = 0.0f; k0.value = 0.0f;
					NiAnimationKey<float> k1; k1.type = LINEAR_KEY; k1.time = std::fabs(vs); k1.value = vs < 0 ? 1.0f : -1.0f;
					data->data.AddKey(k0); data->data.AddKey(k1);
					const auto dataRef = hdr.AddBlock(std::move(data));
					auto interp = std::make_unique<NiFloatInterpolator>(); interp->dataRef.index = dataRef;
					const auto interpRef = hdr.AddBlock(std::move(interp));
					auto ctrl = std::make_unique<BSEffectShaderPropertyFloatController>();
					ctrl->flags = 0x48; ctrl->frequency = 1.0f; ctrl->phase = 0.0f; ctrl->startTime = 0.0f; ctrl->stopTime = std::fabs(vs);
					ctrl->targetRef.index = ref; ctrl->interpolatorRef.index = interpRef; ctrl->typeOfControlledVariable = 8u;   // V offset
					hdr.GetBlock<BSEffectShaderProperty>(ref)->controllerRef.index = hdr.AddBlock(std::move(ctrl));
				}
				c->ShaderPropertyRef()->index = ref;
				auto alpha = std::make_unique<NiAlphaProperty>(); alpha->flags = 4109; alpha->threshold = 0;   // (added light)
				nif.AssignAlphaProperty(c, std::move(alpha));
			}
			printf("aura on %zu tentacles\n", src.size());
		}
	// controllers only run in a model flagged as animated
	if (auto* root = nif.GetRootNode())
		for (auto& er : root->extraDataRefs)
			if (auto* bx = hdr.GetBlock<BSXFlags>(er)) bx->integerData |= 1u;
	if (nif.Save(argv[2])) { fprintf(stderr, "save failed\n"); return 1; }
	printf("%s: %d transform controllers made, %d property controllers looping\n", argv[3], made, reused);
	return 0;
}
