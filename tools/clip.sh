#!/bin/bash
# clip.sh <name> <seconds> [fps]: record the game (half size), make it an MP4 in D:\un_tmp\clips, delete the raw frames
. ~/mnt/un_tmp/w.sh
name=$1; secs=${2:-4}; fps=${3:-30}
R=~/mnt/"My Games--Skyrim Special Edition"/SKSE/CurseOfAlduin-rec/$name
rm -rf "$R"
w "rec $name $secs $fps\n"
for i in $(seq 1 $(( (secs + 40) * 2 ))); do [ -f "$R/done.txt" ] && break; sleep 0.5; done
[ -f "$R/done.txt" ] || { echo "no done.txt"; exit 1; }
sleep 1
n=$(ls "$R"/f*.raw | wc -l); sz=$(stat -c %s "$R/f00000.raw")
# 2560x1600 halved
W=1280; H=800; [ $sz -eq $((W*H*4)) ] || { W=$(python3 -c "import math;print(int(math.sqrt($sz/4*1.6)))"); H=$((sz/4/W)); }
mkdir -p ~/mnt/un_tmp/clips
(cd "$R" && cat $(ls f*.raw | sort)) | ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgba -s ${W}x${H} -r $fps -i - -c:v libx264 -preset veryfast -crf 22 -pix_fmt yuv420p -movflags +faststart ~/mnt/un_tmp/clips/$name.mp4
rm -rf "$R"
echo "$name: $n frames ${W}x${H} -> $(stat -c %s ~/mnt/un_tmp/clips/$name.mp4) bytes"
