// psysgraft <weapon.nif> <out.nif> <spec.txt>
// (Noah, Dec 15, his pick "Library + real spells": the weapon's effect made of real Skyrim particle systems - part of the weapon's own
// model, so the engine runs them, they come off the blade's own shape and every co-op player sees them)
// Each "sys" line copies one particle system out of one of Skyrim's own effect files (the donor: its shader, texture, modifiers and
// data, all proven in the game) into the weapon, under a node of its own (PSYS_<name>, so the game can hide it by tier or calm), and
// points its mesh emitter at an invisible emitter mesh made from the weapon's EME_ (edge) / EMC_ (glowing) points. Its controllers are
// set to run on their own, forever (the donors' sequences and blend interpolators replaced by plain constant ones).
//
// spec lines (# comments):
//   (weapon.nif NEW: a new model of its own)
//   point <edge|hot> x y z     (an emitter point the model lacks)
//   sys <name> <donor.nif> <psys index in donor> <edge|hot|all>
//   set <key> <values...>      (applies to the last sys)
//     rate <births/s>   life <s> <var>   size <radius> <var>   speed <u/s> <var>
//     c1|c2|c3 <r g b a>   fade <in%> <out%>   tex <path>   grav <strength>  (positive: rises)   scale <start> <end>
//     declination <rad> <var>   bright <emissive scale>   axis <x y z>   attract <x y z> (grav pulls toward that point)   tint <r g b> (the shader's base colour)
//     max <n>           (the most particles alive at once - the donor's own buffer may be small)
//     once <seconds>    (births only for that long after the model appears, then none: a one-shot burst)
//   set world 1                (world-space particles: a moving system leaves a trail)
//   pointn <mode> x y z nx ny nz   (an emitter point with its own direction: births fly along it - set radial 1 on the sys)
//     radial 1          (each birth flies along its point's own direction, from pointn lines)
#include "NifFile.hpp"
#include "Particles.hpp"
#include "Animation.hpp"
#include "Shaders.hpp"
#include "ExtraData.hpp"
#include <cstdio>
#include <fstream>
#include <sstream>
#include <map>
#include <functional>
using namespace nifly;
// (the particle buffer's size: NiGeometryData keeps it protected)
struct DataAcc : NiGeometryData { static uint16_t& Count(NiGeometryData* d) { return static_cast<DataAcc*>(d)->numVertices; } };

struct Sys { std::string name, donor, mode; int index = 0; std::map<std::string, std::vector<float>> num; std::map<std::string, std::string> str; };
static std::vector<std::pair<std::string, Vector3>> g_extra;
static bool g_gameCal = true;
static std::string g_emitShape;   // (Dec 21: "dyn" a BSDynamicTriShape, "tri" an NiTriShape - the game keeps their points to emit from)
static std::vector<std::pair<std::string, std::pair<Vector3, Vector3>>> g_dir;   // (pointn: a point and its direction)   // (point lines: emitter points the model itself lacks - a slash's crescent)

static std::vector<Vector3> EmitPoints(NifFile& w, const std::string& mode)
{
	std::vector<Vector3> pts;
	auto* root = w.GetRootNode();
	for (auto* n : w.GetChildren<NiNode>(root)) {
		const std::string nm = n->name.get();
		const bool edge = nm.rfind("EME_", 0) == 0, hot = nm.rfind("EMC_", 0) == 0;
		if ((edge && (mode == "edge" || mode == "all")) || (hot && (mode == "hot" || mode == "all"))) pts.push_back(n->GetTransformToParent().translation);
	}
	for (const auto& [k, p] : g_extra) if (k == mode || mode == "all") pts.push_back(p);
	return pts;
}

int main(int argc, char** argv)
{
	if (argc < 4) { fprintf(stderr, "usage: psysgraft weapon.nif out.nif spec.txt\n"); return 1; }
	NifFile w;
	if (std::string(argv[1]) == "NEW") {   // (a new effect model of its own: a root and nothing else yet)
		w.Create(NiVersion::getSSE());
		w.GetRootNode()->name.get() = "PsysFX";
	} else if (w.Load(argv[1])) { fprintf(stderr, "load %s failed\n", argv[1]); return 1; }
	std::vector<Sys> spec;
	{
		std::ifstream f(argv[3]);
		std::string line;
		while (std::getline(f, line)) {
			if (auto h = line.find('#'); h != std::string::npos) line.resize(h);
			std::istringstream s(line);
			std::string k;
			if (!(s >> k)) continue;
			if (k == "sys") { Sys y; s >> y.name >> y.donor >> y.index >> y.mode; spec.push_back(y); }
			else if (k == "pointn") { std::string m; float x, yy, zz, a, b, c; s >> m >> x >> yy >> zz >> a >> b >> c; g_dir.push_back({ m, { Vector3(x, yy, zz), Vector3(a, b, c) } }); }
			else if (k == "emitshape") { s >> g_emitShape; }
			else if (k == "gamecal") { int v = 1; s >> v; g_gameCal = v != 0; }
				else if (k == "point") { std::string m; float x, yy, zz; s >> m >> x >> yy >> zz; g_extra.push_back({ m, Vector3(x, yy, zz) }); }
			else if (k == "set" && !spec.empty()) {
				std::string key; s >> key;
				if (key == "tex") { std::string t; s >> t; spec.back().str[key] = t; continue; }
				float v; std::vector<float> vs; while (s >> v) vs.push_back(v);
				spec.back().num[key] = vs;
			}
		}
	}
	// (Dec 21, his pick "Match my previews"): the game draws our particles far smaller and dimmer than the previews' renderer. Filmed in
	// his game, the fine kinds (motes, sparks, streaks - size under 6) match the approved previews at 3.75x the size (his pick "In between": 2.5x read small at range, 5x as soft balls near the camera), 1.3x the brightness (more washed each element's colour to white - his "frost should be light blue and fire should be red/orange") and
	// 4x the count; the big soft ones (flame cores, mist, smoke) stay as written, or they swell into a glowing ball. `gamecal 0` turns it off.
	if (g_gameCal) for (auto& y : spec) {
		auto sz = y.num.find("size");
		if (sz == y.num.end() || sz->second.empty() || sz->second[0] >= 6.0f) continue;
		// (Dec 21, the sickle's tiers in his game: a strip system's trail grows with its size - at 3.75x they drew as long laser lines)
		const bool strip = y.donor.find("healmystcon") != std::string::npos || y.donor.find("paralyzetarget") != std::string::npos;
		const float ks = strip ? 1.5f : 3.75f, kc = strip ? 1.5f : 4.0f;
		for (auto& v : sz->second) v *= ks;
		if (auto r = y.num.find("rate"); r != y.num.end() && !r->second.empty()) r->second[0] *= kc;
		if (auto m = y.num.find("max"); m != y.num.end() && !m->second.empty()) m->second[0] = std::min(4000.0f, m->second[0] * kc);
		auto b = y.num.find("bright");
		if (b != y.num.end() && !b->second.empty()) b->second[0] *= 1.3f; else y.num["bright"] = {1.3f};
	}
	auto& H = w.GetHeader();
	auto* root = w.GetRootNode();
	// the root marked animated, so the game runs its controllers
	{
		bool have = false;
		for (auto& r : root->extraDataRefs) if (auto* x = H.GetBlock<BSXFlags>(r)) { x->integerData |= 1u; have = true; }
		if (!have) {
			auto b = std::make_unique<BSXFlags>();
			b->name.get() = "BSX";
			b->integerData = 1u;
			const uint32_t id = H.AddBlock(std::move(b));
			root->extraDataRefs.AddBlockRef(id);
			for (auto& r : root->extraDataRefs) if (auto* x = H.GetBlock<BSXFlags>(r)) { std::vector<NiStringRef*> ss; x->GetStringRefs(ss); for (auto* st : ss) st->SetIndex(H.AddOrFindStringId(st->get())); }
		}
	}
	int made = 0;
	for (auto& y : spec) {
		NifFile d;
		if (d.Load(y.donor)) { fprintf(stderr, "donor %s failed\n", y.donor.c_str()); return 1; }
		auto& DH = d.GetHeader();
		uint32_t psysId = NIF_NPOS;
		int seen = 0;
		for (uint32_t i = 0; i < DH.GetNumBlocks(); ++i)
			if (dynamic_cast<NiParticleSystem*>(DH.GetBlock<NiObject>(i)) && seen++ == y.index) { psysId = i; break; }
		if (psysId == NIF_NPOS) { fprintf(stderr, "%s: no particle system %d\n", y.donor.c_str(), y.index); return 1; }
		// the donor's blocks this one system needs: its own refs, followed down (never another node of the scene)
		std::vector<uint32_t> order;
		std::map<uint32_t, uint32_t> remap;
		std::function<void(uint32_t)> walk = [&](uint32_t id) {
			if (id == NIF_NPOS || remap.count(id)) return;
			auto* b = DH.GetBlock<NiObject>(id);
			if (!b) return;
			if (id != psysId && dynamic_cast<NiAVObject*>(b)) return;   // (nodes and shapes of the donor's scene stay behind)
			if (dynamic_cast<NiControllerManager*>(b) || dynamic_cast<NiControllerSequence*>(b) || dynamic_cast<NiDefaultAVObjectPalette*>(b)) return;
			remap[id] = NIF_NPOS;
			order.push_back(id);
			std::set<NiRef*> refs;
			b->GetChildRefs(refs);
			for (auto* r : refs) walk(r->index);
		};
		walk(psysId);
		for (uint32_t id : order) {
			auto c = DH.GetBlock<NiObject>(id)->Clone();
			remap[id] = H.AddBlock(std::move(c));
		}
		auto fix = [&](NiRef* r) {
			if (r->index == NIF_NPOS) return;
			auto it = remap.find(r->index);
			r->index = it != remap.end() ? it->second : NIF_NPOS;
		};
		for (uint32_t id : order) {
			auto* b = H.GetBlock<NiObject>(remap[id]);
			std::set<NiRef*> refs; b->GetChildRefs(refs); for (auto* r : refs) fix(r);
			std::set<NiPtr*> ptrs; b->GetPtrs(ptrs); for (auto* p : ptrs) fix(p);
			std::vector<NiStringRef*> ss; b->GetStringRefs(ss);
			for (auto* st : ss) st->SetIndex(H.AddOrFindStringId(st->get()));
		}
		auto* ps = H.GetBlock<NiParticleSystem>(remap[psysId]);
		ps->name.get() = y.name;
		ps->SetTransformToParent(MatTransform());
		ps->flags &= ~1u;
		// (Dec 21, filmed in his game: every system left in world space - the donors' own setting - was born at the world's origin, kilometres
		// off, and never seen; in its model's own space it draws where it stands) its model's own space unless the spec asks for a trail
		ps->isWorldSpace = y.num.count("world") > 0;
		{ std::vector<NiStringRef*> ss; ps->GetStringRefs(ss); for (auto* st : ss) st->SetIndex(H.AddOrFindStringId(st->get())); }
		// its own node under the weapon's root: PSYS_<name>
		auto nd = std::make_unique<NiNode>();
		nd->name.get() = y.name.rfind("PSYS_", 0) == 0 ? y.name : "PSYS_" + y.name;   // (Dec 21: never PSYS_PSYS_ - src/WeaponFx.cpp gates on "PSYS_t<tier>_<i|f>")
		nd->flags = 524302;
		const uint32_t ndId = H.AddBlock(std::move(nd));
		auto* node = H.GetBlock<NiNode>(ndId);
		node->name.SetIndex(H.AddOrFindStringId(node->name.get()));
		root->childRefs.AddBlockRef(ndId);
		node->childRefs.AddBlockRef(remap[psysId]);
		// the emitter mesh: a tiny triangle at each of the weapon's emitter points, never drawn
		auto pts = EmitPoints(w, y.mode);
		std::vector<Vector3> dirs(pts.size(), Vector3(0, 0, 1));
		for (const auto& [k, pd] : g_dir) if (k == y.mode) { pts.push_back(pd.first); Vector3 d = pd.second; d.Normalize(); dirs.push_back(d); }
		if (pts.empty()) { fprintf(stderr, "%s: the weapon has no %s emitter points\n", y.name.c_str(), y.mode.c_str()); return 1; }
		std::vector<Vector3> v;
		std::vector<Triangle> t;
		std::vector<Vector3> nrm;
		for (size_t pi = 0; pi < pts.size(); ++pi) {
			const auto& p = pts[pi];
			const uint16_t b0 = static_cast<uint16_t>(v.size());
			v.push_back(p + Vector3(0.15f, 0, 0)), v.push_back(p + Vector3(-0.1f, 0.12f, 0)), v.push_back(p + Vector3(-0.1f, -0.12f, 0));
			for (int k = 0; k < 3; ++k) nrm.push_back(dirs[pi]);
			t.push_back(Triangle(b0, b0 + 1, b0 + 2));
		}
		NiShape* em = nullptr;
		if (g_emitShape == "dyn" || g_emitShape == "tri") {
			// (Dec 21, his game: a plain BSTriShape's points are not kept once it is on the card - every birth came at the system's middle,
			//  one bright blob) an emitter shape whose points the game keeps
			auto ver = H.GetVersion();
			if (g_emitShape == "dyn") {
				auto ds = std::make_unique<BSDynamicTriShape>();
				ds->Create(ver, &v, &t, nullptr, &nrm);
				ds->name.get() = "Emit_" + y.name + ":0";
				em = ds.get();
				root->childRefs.AddBlockRef(H.AddBlock(std::move(ds)));
			} else {
				auto td = std::make_unique<NiTriShapeData>();
				td->Create(ver, &v, &t, nullptr, &nrm);
				auto ts = std::make_unique<NiTriShape>();
				ts->name.get() = "Emit_" + y.name + ":0";
				ts->DataRef()->index = H.AddBlock(std::move(td));
				em = ts.get();
				root->childRefs.AddBlockRef(H.AddBlock(std::move(ts)));
			}
			em->name.SetIndex(H.AddOrFindStringId(em->name.get()));
		} else em = w.CreateShapeFromData("Emit_" + y.name + ":0", &v, &t, nullptr, &nrm);
		if (!em) { fprintf(stderr, "emitter mesh failed\n"); return 1; }
		// (CreateShapeFromData hangs it on the root with a lighting shader: off the root, under our node, no shader, hidden)
		{
			const uint32_t emId = w.GetBlockID(em);
			for (auto& r : root->childRefs) if (r.index == emId) r.index = NIF_NPOS;
			root->childRefs.RemoveBlockRef(NIF_NPOS);
			auto* sh = w.GetShader(em);
			if (sh) { const uint32_t sid = w.GetBlockID(sh); em->ShaderPropertyRef()->Clear(); H.DeleteBlock(sid); }
			// (never hidden: Skyrim's own emitter meshes are left shown with no shader - a hidden one births nothing in game, Dec 21)
			em->flags &= ~1u;
			// (Dec 21, his game: births came out at the world's origin, kilometres off - the game reads a mesh emitter's points only in
			// Skyrim's own emitter format: position and normal, no UVs or tangents)
			if (auto* bs = dynamic_cast<BSTriShape*>(em); bs && !dynamic_cast<BSDynamicTriShape*>(em) && !y.num.count("rawfmt")) bs->SetUVs(false), bs->SetTangents(false);
			node->childRefs.AddBlockRef(w.GetBlockID(em));
		}
		const uint32_t emId = w.GetBlockID(em);
		const uint32_t psId = w.GetBlockID(ps);
		const uint32_t ndId2 = w.GetBlockID(node);
		// the modifiers: the emitter pointed at our mesh, the donor's numbers replaced where the spec says
		auto num = [&](const char* k, size_t i, float def) { auto it = y.num.find(k); return it != y.num.end() && it->second.size() > i ? it->second[i] : def; };
		auto has = [&](const char* k) { return y.num.count(k) > 0; };
		// a donor that births from a box, sphere or cylinder: its emitter swapped for a mesh emitter with the same numbers
		for (auto& mr : ps->modifierRefs) {
			auto* m = H.GetBlock<NiPSysModifier>(mr);
			auto* e = dynamic_cast<NiPSysEmitter*>(m);
			if (!e || dynamic_cast<NiPSysMeshEmitter*>(m)) continue;
			auto me = std::make_unique<NiPSysMeshEmitter>();
			static_cast<NiPSysEmitter&>(*me) = *e;
			me->name = e->name;
			const uint32_t meId = H.AddBlock(std::move(me));
			const uint32_t old = mr.index;
			mr.index = meId;
			(void)old;   // (left unreferenced: deleting would renumber the blocks)
			break;
		}
		for (auto& mr : ps->modifierRefs) {
			auto* m = H.GetBlock<NiPSysModifier>(mr);
			if (!m) continue;
			if (auto* e = dynamic_cast<NiPSysEmitter*>(m)) {
				if (has("life")) e->lifeSpan = num("life", 0, 1), e->lifeSpanVariation = num("life", 1, 0);
				if (has("size")) e->radius = num("size", 0, 1), e->radiusVariation = num("size", 1, 0);
				if (has("speed")) e->speed = num("speed", 0, 0), e->speedVariation = num("speed", 1, 0);
				if (has("declination")) e->declination = num("declination", 0, 0), e->declinationVariation = num("declination", 1, 0);
			}
			if (auto* me = dynamic_cast<NiPSysMeshEmitter*>(m)) {
				me->meshRefs.Clear();
				me->meshRefs.AddBlockRef(emId);
				me->emissionType = EMIT_FROM_VERTICES;
				me->velocityType = has("radial") ? VELOCITY_USE_NORMALS : has("axis") ? VELOCITY_USE_DIRECTION : VELOCITY_USE_RANDOM;
				if (has("axis")) me->emissionAxis = Vector3(num("axis", 0, 0), num("axis", 1, 0), num("axis", 2, 1));
			}
			if (auto* ve = dynamic_cast<NiPSysVolumeEmitter*>(m)) ve->emitterNodeRef.index = ndId2;
			if (auto* g = dynamic_cast<NiPSysGravityModifier*>(m)) {
				g->gravityObjRef.index = ndId2;
				g->worldAligned = true;
				g->gravityAxis = Vector3(0, 0, 1);
				if (has("grav")) g->strength = num("grav", 0, 0);
				if (has("attract")) {   // (Dec 21: drawn in toward a point of the model - the Catalyst's motes flowing into its beam)
					auto an = std::make_unique<NiNode>();
					an->name.get() = "Attract_" + y.name;
					MatTransform at; at.translation = Vector3(num("attract", 0, 0), num("attract", 1, 0), num("attract", 2, 0));
					an->SetTransformToParent(at);
					const uint32_t anId = H.AddBlock(std::move(an));
					auto* anode = H.GetBlock<NiNode>(anId);
					anode->name.SetIndex(H.AddOrFindStringId(anode->name.get()));
					if (auto* host2 = H.GetBlock<NiNode>(ndId2)) host2->childRefs.AddBlockRef(anId);
					g->gravityObjRef.index = anId;
					g->forceType = FORCE_SPHERICAL, g->worldAligned = false, g->decay = 0.0f, g->turbulence = 0.0f;
				}
			}
			if (auto* c = dynamic_cast<BSPSysSimpleColorModifier*>(m)) {
				auto col = [&](const char* k, Color4& to) { if (has(k)) to = Color4(num(k, 0, 1), num(k, 1, 1), num(k, 2, 1), num(k, 3, 1)); };
				col("c1", c->color1), col("c2", c->color2), col("c3", c->color3);
				if (has("fade")) c->fadeInPercent = num("fade", 0, 0.1f), c->fadeOutPercent = num("fade", 1, 0.6f);
			}
			if (auto* sc = dynamic_cast<BSPSysScaleModifier*>(m); sc && has("scale")) {
				const float a = num("scale", 0, 1), b = num("scale", 1, 0.2f);
				std::vector<float> f(80);
				for (int i = 0; i < 80; ++i) f[i] = a + (b - a) * i / 79.0f;
				sc->floats.clear(); for (auto& x : f) sc->floats.push_back(x);
			}
			if (auto* bomb = dynamic_cast<NiPSysBombModifier*>(m)) bomb->isActive = false;   // (the donors' bursts: off)
			// (what leaned on the donor's own scene - its colliders, the node it inherited speed from: off, never left pointing at nothing)
			if (dynamic_cast<NiPSysColliderManager*>(m) || dynamic_cast<BSPSysInheritVelocityModifier*>(m)) m->isActive = false;
			if (auto* pm = dynamic_cast<NiPSysModifier*>(m)) pm->targetRef.index = psId;
		}
		// (Dec 21, his game: the game never emitted from a mesh of ours, of any kind - every birth at the system's middle, one bright blob)
		// the default since: the mesh emitter swapped for a box emitter laid along the points' own spread (their principal axes, so a
		// blade's points give a thin box along the blade, a ring's a flat square), on a node of its own at their middle.
		// `emitshape mesh` keeps the mesh emitter.
		if (g_emitShape != "mesh" && g_emitShape != "dyn" && g_emitShape != "tri" && !pts.empty()) {
			Vector3 c(0, 0, 0);
			for (const auto& p : pts) c += p;
			c /= static_cast<float>(pts.size());
			double C[3][3] = {};
			for (const auto& p : pts) { const double d[3] = {p.x - c.x, p.y - c.y, p.z - c.z}; for (int i = 0; i < 3; ++i) for (int j = 0; j < 3; ++j) C[i][j] += d[i] * d[j]; }
			double V[3][3] = {{1, 0, 0}, {0, 1, 0}, {0, 0, 1}};
			for (int sweep = 0; sweep < 50; ++sweep) {   // (Jacobi: V's columns the axes)
				int p = 0, q = 1; double big = std::fabs(C[0][1]);
				if (std::fabs(C[0][2]) > big) p = 0, q = 2, big = std::fabs(C[0][2]);
				if (std::fabs(C[1][2]) > big) p = 1, q = 2, big = std::fabs(C[1][2]);
				if (big < 1e-9) break;
				const double th = 0.5 * std::atan2(2 * C[p][q], C[q][q] - C[p][p]), cs = std::cos(th), sn = std::sin(th);
				for (int k = 0; k < 3; ++k) { const double a = C[k][p], b = C[k][q]; C[k][p] = cs * a - sn * b, C[k][q] = sn * a + cs * b; }
				for (int k = 0; k < 3; ++k) { const double a = C[p][k], b = C[q][k]; C[p][k] = cs * a - sn * b, C[q][k] = sn * a + cs * b; }
				for (int k = 0; k < 3; ++k) { const double a = V[k][p], b = V[k][q]; V[k][p] = cs * a - sn * b, V[k][q] = sn * a + cs * b; }
			}
			const bool axisSet = has("axis");
			if (axisSet) for (int i = 0; i < 3; ++i) for (int j = 0; j < 3; ++j) V[i][j] = (i == j);   // (a set direction: the box kept square to the model)
			// right-handed
			const double det = V[0][0] * (V[1][1] * V[2][2] - V[1][2] * V[2][1]) - V[0][1] * (V[1][0] * V[2][2] - V[1][2] * V[2][0]) + V[0][2] * (V[1][0] * V[2][1] - V[1][1] * V[2][0]);
			if (det < 0) for (int k = 0; k < 3; ++k) V[k][2] = -V[k][2];
			double lo[3] = {1e9, 1e9, 1e9}, hi[3] = {-1e9, -1e9, -1e9};
			for (const auto& p : pts) { const double d[3] = {p.x - c.x, p.y - c.y, p.z - c.z}; for (int a = 0; a < 3; ++a) { const double u = d[0] * V[0][a] + d[1] * V[1][a] + d[2] * V[2][a]; lo[a] = std::min(lo[a], u), hi[a] = std::max(hi[a], u); } }
			Vector3 mid = c;
			for (int a = 0; a < 3; ++a) { const double m = (lo[a] + hi[a]) / 2; mid.x += m * V[0][a], mid.y += m * V[1][a], mid.z += m * V[2][a]; }
			auto bn = std::make_unique<NiNode>();
			bn->name.get() = "EmitBox_" + y.name;
			bn->flags = 14;
			MatTransform bt; bt.translation = mid;
			for (int i = 0; i < 3; ++i) bt.rotation[i] = Vector3(V[i][0], V[i][1], V[i][2]);
			bn->SetTransformToParent(bt);
			const uint32_t bnId = H.AddBlock(std::move(bn));
			auto* bnode = H.GetBlock<NiNode>(bnId);
			bnode->name.SetIndex(H.AddOrFindStringId(bnode->name.get()));
			H.GetBlock<NiNode>(ndId2)->childRefs.AddBlockRef(bnId);
			for (auto& mr : ps->modifierRefs) {
				auto* me = dynamic_cast<NiPSysMeshEmitter*>(H.GetBlock<NiPSysModifier>(mr));
				if (!me) continue;
				auto be = std::make_unique<NiPSysBoxEmitter>();
				static_cast<NiPSysEmitter&>(*be) = *me;
				be->name = me->name;
				be->width = std::max(2.0f, float(hi[0] - lo[0])), be->height = std::max(2.0f, float(hi[1] - lo[1])), be->depth = std::max(2.0f, float(hi[2] - lo[2]));
				be->emitterNodeRef.index = bnId;
				if (axisSet) {
					Vector3 ax = me->emissionAxis; ax.Normalize();
					be->declination = std::acos(std::clamp(ax.z, -1.0f, 1.0f)), be->planarAngle = std::atan2(ax.y, ax.x);
					be->declinationVariation = std::max(be->declinationVariation, 0.25f), be->planarAngleVariation = 3.14159f;
				} else be->declination = 0.0f, be->declinationVariation = 3.14159f, be->planarAngle = 0.0f, be->planarAngleVariation = 3.14159f;
				const uint32_t beId = H.AddBlock(std::move(be));
				if (auto* bb = H.GetBlock<NiPSysBoxEmitter>(beId)) { std::vector<NiStringRef*> ss; bb->GetStringRefs(ss); for (auto* st : ss) st->SetIndex(H.AddOrFindStringId(st->get())); }
				mr.index = beId;
				break;
			}
		}
		if (auto* pd = H.GetBlock<NiPSysData>(ps->psysDataRef)) {
			auto& n = DataAcc::Count(pd);
			printf("  %s: particle buffer %u", y.name.c_str(), n);
			if (has("max")) n = static_cast<uint16_t>(num("max", 0, n)), printf(" -> %u", n);
			printf("\n");
		}
		// its shader: the texture and brightness the spec gives
		if (auto* es = H.GetBlock<BSEffectShaderProperty>(ps->shaderPropertyRef)) {
			if (y.str.count("tex")) es->sourceTexture.get() = y.str["tex"];
			if (has("bright")) es->baseColorScale = num("bright", 0, 1);
			if (has("tint")) es->baseColor = Color4(num("tint", 0, 1), num("tint", 1, 1), num("tint", 2, 1), 1.0f);   // (Dec 21: a tint the game can swap - the sickle's coats)
			// (Dec 21, his game: a donor's palette gradient recoloured ours - the Glacier's rime mist came out vampire-red): a system we
			// colour ourselves draws its texture's grey in our colours, never through the donor's palette
			if (has("c1") && !has("keeppal")) es->greyscaleTexture.get().clear(), es->shaderFlags1 &= ~0x30u;
			es->controllerRef.Clear();   // (the donor's fades over its one burst: off - a weapon's look never ends)
		}
		// its controllers: on their own and forever - the birth rate and the emitter's on/off constants
		for (auto* c = H.GetBlock<NiTimeController>(ps->controllerRef); c; c = H.GetBlock<NiTimeController>(c->nextControllerRef)) {
			c->targetRef.index = psId;
			// (the update controller kept exactly as Skyrim has it - clamped, 0..0: looped over 0..1 its time ran backwards each second)
			if (dynamic_cast<NiPSysUpdateCtlr*>(c)) continue;
			c->flags = static_cast<uint16_t>((c->flags & ~0x6u) | 0x8u);   // (active, looping)
			c->startTime = 0.0f, c->stopTime = std::max(c->stopTime, 1.0f);
			c->phase = 0.0f;   // (Dec 21, his game: the donors' phase, ~60 s, put a one-shot's window long past before its first frame - nothing born)
			if (auto* ic = dynamic_cast<NiInterpController*>(c)) ic->managerControlled = false;
			if (auto* ec = dynamic_cast<NiPSysEmitterCtlr*>(c)) {
				auto fi = std::make_unique<NiFloatInterpolator>();
				fi->floatValue = num("rate", 0, 30.0f);
				ec->interpolatorRef.index = H.AddBlock(std::move(fi));
				auto bi = std::make_unique<NiBoolInterpolator>();
				bi->boolValue = 1;
				if (has("once")) {
					// (a one-shot: on from the start, off after the window; the controller clamps at its end instead of looping)
					auto bd = std::make_unique<NiBoolData>();
					NiAnimationKey<uint8_t> k0, k1;
					k0.type = k1.type = CONST_KEY;
					k0.time = 0.0f, k0.value = 1;
					k1.time = num("once", 0, 0.2f), k1.value = 0;
					bd->data.SetInterpolationType(CONST_KEY);
					bd->data.AddKey(k0), bd->data.AddKey(k1);
					bi->dataRef.index = H.AddBlock(std::move(bd));
					bi->boolValue = 2;   // (2: no constant - the keys decide, as vanilla effects have it)
					c->flags = static_cast<uint16_t>((c->flags & ~0x6u) | 0x4u | 0x8u);   // (clamp, active)
					c->stopTime = 60.0f;
				}
				ec->visInterpolatorRef.index = H.AddBlock(std::move(bi));
				ec->dataRef.Clear();
			} else if (auto* mc = dynamic_cast<NiPSysModifierCtlr*>(c)) {
				auto bi = std::make_unique<NiBoolInterpolator>();
				bi->boolValue = 1;
				mc->interpolatorRef.index = H.AddBlock(std::move(bi));
			}
		}
		++made;
		printf("%s: %s #%d from %zu %s points\n", y.name.c_str(), y.donor.c_str(), y.index, pts.size(), y.mode.c_str());
	}
	if (w.Save(argv[2])) { fprintf(stderr, "save failed\n"); return 1; }
	printf("%d systems -> %s\n", made, argv[2]);
	return 0;
}
