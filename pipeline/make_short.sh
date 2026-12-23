#!/bin/bash
# make_short.sh scene audio_profile seed seconds outname
set -e; cd "$(dirname "$0")/.."; W=$(mktemp -d)
python3 pipeline/engine.py $1 1080 1920 $4 30 $W/v.mp4 17
python3 pipeline/rain_audio.py $W/a.wav $4 $3 $2
ffmpeg -y -v error -i $W/v.mp4 -i $W/a.wav -c:v copy -c:a aac -aac_coder fast -b:a 256k -t $4 -movflags +faststart shorts/$5.mp4; rm -r $W; echo "made shorts/$5.mp4"
