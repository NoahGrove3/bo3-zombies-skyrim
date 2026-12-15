#include "NifFile.hpp"
#include <cstdio>
using namespace nifly;
int main(int c, char** v){ NifFile n; if(n.Load(v[1])) return 1; auto* root=n.GetRootNode(); printf("root %s\n", root?root->name.get().c_str():"?");
 for(auto* s: n.GetShapes()){ if(s->name.get()!=v[2]) continue; auto* vs=n.GetVertsForShape(s); if(!vs) continue; for(auto& p:*vs) printf("%f %f %f\n",p.x,p.y,p.z);} }
