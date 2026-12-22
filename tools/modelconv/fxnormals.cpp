// fxnormals <nif> ...: every solid (unblended) glow shape without normals gets them (Dec 22, found in his game: without, Skyrim never draws it)
#include "NifFile.hpp"
#include <cstdio>
using namespace nifly;
int main(int argc, char** argv)
{
	for (int a = 1; a < argc; ++a) {
		NifFile nif;
		if (nif.Load(argv[a])) continue;
		int n = 0;
		for (auto* s : nif.GetShapes()) {
			if (!dynamic_cast<BSEffectShaderProperty*>(nif.GetShader(s)) || nif.GetAlphaProperty(s) || s->HasNormals() || !s->name.get().rfind("Emit_", 0)) continue;
			auto* ts = dynamic_cast<BSTriShape*>(s);
			if (!ts) continue;
			ts->SetNormals(true);
			ts->RecalcNormals(false);
			++n;
		}
		if (n) nif.Save(argv[a]), printf("%s: %d\n", argv[a], n);
	}
	return 0;
}
