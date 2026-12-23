#!/bin/bash
# make_long.sh scene audio_profile seed minutes outname   (60 s picture loop, 20 min unique audio loop)
set -e; cd "$(dirname "$0")/.."; W=$(mktemp -d); M=$4
python3 pipeline/engine.py $1 1920 1080 60 24 $W/v.mp4 21
python3 pipeline/rain_audio.py $W/a.wav 1200 $3 $2
ffmpeg -y -v error -stream_loop $((M-1)) -i $W/v.mp4 -stream_loop $(((M+19)/20-1)) -i $W/a.wav -map 0:v -map 1:a -c:v copy -af volume=-2.5dB -c:a aac -aac_coder fast -b:a 192k -t $((M*60)) -movflags +faststart longform/$5.mp4; rm -r $W; echo "made longform/$5.mp4"
