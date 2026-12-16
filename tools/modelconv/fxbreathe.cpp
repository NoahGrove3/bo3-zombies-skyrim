// fxbreathe <nif> [period]: (Noah, Dec 16, 02:46: "make the visual effects on the actual weapon model breathe a glowing effect slowly in
// the color of the effect ... I want the storm blades blue bolt to have a glowing pulse effect and this should apply to all of my weapons")
// the light painted on a weapon - its glowing runes, cracks, bolts, eyes - eased slowly up and down in its own colour:
//   <root>_glow effect shells (tools/outlineweapon.py live_layers): their emissive pulse slowed to <period> s (default 5) and deepened -
//     from a low ember of light up to fuller than before and back, a cosine ease
//   lit shapes with a glow map and no controller yet: an emissive-multiple controller added the same way (the glow map's own colour)
// Safe to run again: it rewrites the keys it made rather than adding a second controller.
#include "NifFile.hpp"
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <string>
using namespace nifly;

static void fill(NiFloatData* d, float P, float lo, float hi) {
	d->data.SetInterpolationType(LINEAR_KEY);
	while (d->data.GetNumKeys()) d->data.RemoveKey(0);
	for (int k = 0; k <= 48; ++k) {
		NiAnimationKey<float> a; a.type = LINEAR_KEY; a.time = P * k / 48.0f;
		a.value = lo + (hi - lo) * 0.5f * (1.0f - std::cos(6.2831853f * k / 48.0f));
		d->data.AddKey(a);
	}
}

int main(int argc, char** argv) {
	if (argc < 2) { fprintf(stderr, "usage: fxbreathe in.nif [period]\n"); return 1; }
	const float P = argc > 2 ? (float)std::atof(argv[2]) : 5.0f;
	NifFile nif;
	if (nif.Load(argv[1])) { fprintf(stderr, "load failed\n"); return 1; }
	auto& h = nif.GetHeader();
	int nfx = 0, nlit = 0;
	for (auto* sh : nif.GetShapes()) {
		const std::string nm = sh->name.get();
		auto* shader = nif.GetShader(sh);
		if (!shader) continue;
		if (auto* fx = dynamic_cast<BSEffectShaderProperty*>(shader)) {
			if (nm.size() < 5 || nm.compare(nm.size() - 5, 5, "_glow") != 0) continue;
			for (uint32_t ci = fx->controllerRef.index; ci != 0xFFFFFFFF;) {
				auto* c = h.GetBlock<BSEffectShaderPropertyFloatController>(ci);
				if (!c) break;
				if (c->typeOfControlledVariable == 0) {
					auto* ip = h.GetBlock<NiFloatInterpolator>(c->interpolatorRef.index);
					auto* d = ip ? h.GetBlock<NiFloatData>(ip->dataRef.index) : nullptr;
					if (d) {
						float hi = 0.0f;
						for (uint32_t k = 0; k < d->data.GetNumKeys(); ++k) hi = std::max(hi, d->data.GetKey(k).value);
						if (c->stopTime != P) hi *= 1.2f;   // (first pass: a little fuller at its height)
						fill(d, P, hi * 0.1f, hi);
						c->startTime = 0.0f; c->stopTime = P; c->frequency = 1.0f;
						++nfx;
					}
				}
				ci = c->nextControllerRef.index;
			}
		} else if (auto* ls = dynamic_cast<BSLightingShaderProperty*>(shader)) {
			if (!(ls->shaderFlags2 & SLSF2_GLOW_MAP)) continue;
			const float em = ls->emissiveMultiple > 0.0f ? ls->emissiveMultiple : 1.0f;
			BSLightingShaderPropertyFloatController* mine = nullptr;
			for (uint32_t ci = ls->controllerRef.index; ci != 0xFFFFFFFF;) {
				auto* c = h.GetBlock<BSLightingShaderPropertyFloatController>(ci);
				if (!c) break;
				if (c->typeOfControlledVariable == 11) mine = c;
				ci = c->nextControllerRef.index;
			}
			if (mine) {
				auto* ip = h.GetBlock<NiFloatInterpolator>(mine->interpolatorRef.index);
				if (auto* d = ip ? h.GetBlock<NiFloatData>(ip->dataRef.index) : nullptr) { fill(d, P, em * 0.3f, em * 1.7f); mine->stopTime = P; ++nlit; }
				continue;
			}
			auto data = std::make_unique<NiFloatData>();
			fill(data.get(), P, em * 0.3f, em * 1.7f);
			const auto dataRef = h.AddBlock(std::move(data));
			auto interp = std::make_unique<NiFloatInterpolator>();
			interp->dataRef.index = dataRef;
			const auto interpRef = h.AddBlock(std::move(interp));
			auto ctrl = std::make_unique<BSLightingShaderPropertyFloatController>();
			ctrl->flags = 0x48; ctrl->frequency = 1.0f; ctrl->phase = 0.0f; ctrl->startTime = 0.0f; ctrl->stopTime = P;
			ctrl->targetRef.index = h.GetBlockID(ls);
			ctrl->interpolatorRef.index = interpRef;
			ctrl->typeOfControlledVariable = 11;   // emissive multiple
			ctrl->nextControllerRef.index = ls->controllerRef.index;
			ls->controllerRef.index = h.AddBlock(std::move(ctrl));
			++nlit;
		}
	}
	nif.Save(argv[1]);
	printf("%s: %d glow shell(s), %d glow-mapped part(s) breathing over %.1f s\n", argv[1], nfx, nlit, P);
}
