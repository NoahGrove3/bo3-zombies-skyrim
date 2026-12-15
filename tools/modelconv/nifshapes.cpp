// (Dec 15) every shape of a NIF: its name, vertex count, its world-space bounds (through its parents' transforms) - for tools/addemitters.py
#include "NifFile.hpp"
#include <cstdio>
#include <cfloat>
using namespace nifly;
int main(int c, char** v){ NifFile n; if(n.Load(v[1])) return 1; auto* root=n.GetRootNode(); printf("root %s\n", root?root->name.get().c_str():"?");
 for(auto* s: n.GetShapes()){ auto* vs=n.GetVertsForShape(s); if(!vs) continue; MatTransform t; n.GetNodeTransformToGlobal(s->name.get(), t);
  float lo[3]={FLT_MAX,FLT_MAX,FLT_MAX}, hi[3]={-FLT_MAX,-FLT_MAX,-FLT_MAX};
  bool world = c>2;
  for(auto& p:*vs){ Vector3 q = t.ApplyTransform(p); if(world) printf("%s %f %f %f\n", s->name.get().c_str(), q.x,q.y,q.z);
   float a[3]={q.x,q.y,q.z}; for(int i=0;i<3;i++){ if(a[i]<lo[i])lo[i]=a[i]; if(a[i]>hi[i])hi[i]=a[i]; } }
  if(!world) printf("shape %s %zu  x %.1f..%.1f  y %.1f..%.1f  z %.1f..%.1f\n", s->name.get().c_str(), vs->size(), lo[0],hi[0],lo[1],hi[1],lo[2],hi[2]); } }
