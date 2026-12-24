cd /home/claude/bo3-zombies-skyrim; [ -f /tmp/im/im.a ] || (cd /tmp/im && for f in imgui imgui_draw imgui_tables imgui_widgets; do g++ -O2 -c -Iimgui imgui/$f.cpp -o $f.o; done; ar rcs im.a *.o)
g++ -std=c++20 -O2 -Wall -Wno-unused -I/tmp/im/imgui -Itools/uitest tools/uitest/main.cpp /tmp/im/im.a -o /tmp/im/ui 2>&1 | grep -E "error|HudAltar" | head -20
for p in $@; do /tmp/im/ui $p; python3 -c "from PIL import Image; Image.open('/tmp/im/$p.ppm').save('/tmp/im/$p.png')"; rm /tmp/im/$p.ppm; done
