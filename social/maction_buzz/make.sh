#!/usr/bin/env bash
# Usage: ./make.sh <reel-id>   (after say.py has written timing.json and vo/)
set -e
n=$1; mkdir -p out
python3 mix.py "$n"
node render.js video "$n"
ffmpeg -y -loglevel error -framerate 30 -i "frames_$n/%05d.jpg" -i "vo/$n.mix.wav" -af loudnorm=I=-14:TP=-1.5:LRA=11 -ar 48000 -c:v libx264 -preset veryfast -crf 19 -pix_fmt yuv420p -c:a aac -b:a 192k -shortest -movflags +faststart "out/$n.mp4"
