import re
s=open('/home/claude/bo3-zombies-skyrim/src/Hud.cpp').read()
def cut(a,b): i=s.index(a); return s[i:s.index(b,i)]
o=cut('		// Text with a soft dark shadow','		std::string Upper(')+cut('		void TxtC(ImDrawList','		// (Noah: Legendary spells')
o+=cut('		void DrawClassPicker(','		// (Noah, 2026-11-23: "the option to choose who')+cut('		void DrawSetup(','			if (!g_padLast && m.x >= 0) DrawPingCursor(dl, m, k, now, false);')+'}\n'
o+=cut('		int                       g_cxOpenBook','		int CodexBookOf(')+cut('		std::vector<int> CodexChapters(int a_book)\n','#include "DebuffInfo.inl"')
d=open('/home/claude/bo3-zombies-skyrim/src/DebuffInfo.inl').read(); i=d.index('struct DebuffName'); o+=d[i:d.index('struct DebuffLine')]
o+=cut('		void DrawCodex(ImVec2 size','		bool CodexOpen()')
open('/tmp/im/pages.inc','w').write(o.replace('static_cast<float>(ImGui::GetTime())','10.0f'))
