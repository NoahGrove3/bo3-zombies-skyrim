// nifcollide <in.nif> <out.nif> <x0 y0 z0 x1 y1 z1>...: solid stone boxes added to a finished model (each on its own node under the
// root, fixed, on the static layer) and the havok flag set, so the player can't walk through it.
// (Noah, Dec 4: "give the echo alter and table physical models so players can't just walk through them" - the altar's floating heart
// stone and the Tablet of Mysteries had none; tools/echoaltar.py and tools/tablet.py run it on their finished models)
#include "NifFile.hpp"
#include "bhk.hpp"
#include <cstdio>
#include <cstdlib>
#include <string>
using namespace nifly;
int main(int argc, char** argv)
{
	if (argc < 9 || (argc - 3) % 6) { fprintf(stderr, "usage: nifcollide in out x0 y0 z0 x1 y1 z1 [...]\n"); return 1; }
	NifFile nif;
	if (nif.Load(argv[1])) { fprintf(stderr, "load failed\n"); return 1; }
	auto* root = nif.GetRootNode();
	auto& h = nif.GetHeader();
	// boxes from an earlier run taken off first (the tool can be run again on its own output)
	for (uint32_t i = 0; i < h.GetNumBlocks(); ++i) {
		if (auto* n = h.GetBlock<NiNode>(i); n && n->name.get().rfind("COACollide", 0) == 0) { root->childRefs.RemoveBlockRef(i); }
	}
	constexpr float kHavok = 69.99124f;
	int k = 0;
	for (int a = 3; a + 5 < argc; a += 6, ++k) {
		const Vector3 lo(std::atof(argv[a]), std::atof(argv[a + 1]), std::atof(argv[a + 2])), hi(std::atof(argv[a + 3]), std::atof(argv[a + 4]), std::atof(argv[a + 5]));
		auto node = std::make_unique<NiNode>();
		node->name.get() = "COACollide" + std::to_string(k);
		const uint32_t nodeId = h.AddBlock(std::move(node));
		root->childRefs.AddBlockRef(nodeId);
		auto box = std::make_unique<bhkBoxShape>();
		box->SetMaterial(131151687);  // SKY_HAV_MAT_STONE
		box->radius = 0.01f;
		box->dimensions = Vector3((hi.x - lo.x) / 2 / kHavok, (hi.y - lo.y) / 2 / kHavok, (hi.z - lo.z) / 2 / kHavok);
		const uint32_t boxId = h.AddBlock(std::move(box));
		auto body = std::make_unique<bhkRigidBodyT>();
		body->shapeRef.index = boxId;
		body->collisionFilter.layer = 1;  // SKYL_STATIC
		body->collisionFilterCopy = body->collisionFilter;
		body->broadPhaseType = 1;
		body->collisionResponse = RESPONSE_SIMPLE_CONTACT;
		body->translation = Vector4((lo.x + hi.x) / 2 / kHavok, (lo.y + hi.y) / 2 / kHavok, (lo.z + hi.z) / 2 / kHavok, 0);
		body->rotation = QuaternionXYZW{ 0, 0, 0, 1 };
		body->mass = 0;
		body->motionSystem = 7;     // MO_SYS_FIXED
		body->deactivatorType = 1;
		body->solverDeactivation = 1;
		body->qualityType = 1;      // MO_QUAL_FIXED
		const uint32_t bodyId = h.AddBlock(std::move(body));
		auto col = std::make_unique<bhkCollisionObject>();
		col->flags = 1;
		col->targetRef.index = nodeId;
		col->bodyRef.index = bodyId;
		h.GetBlock<NiNode>(nodeId)->collisionRef.index = h.AddBlock(std::move(col));
	}
	// the havok flag: without it the game loads no collision from the model
	BSXFlags* bsx = nullptr;
	for (auto ref : root->extraDataRefs) if (auto* x = h.GetBlock<BSXFlags>(ref)) bsx = x;
	if (bsx) bsx->integerData |= 2;
	else { auto x = std::make_unique<BSXFlags>(); x->name.get() = "BSX"; x->integerData = 2; nif.AssignExtraData(root, std::move(x)); }
	if (nif.Save(argv[2])) { fprintf(stderr, "save failed\n"); return 1; }
	printf("wrote %s: %d collision boxes\n", argv[2], k);
}
