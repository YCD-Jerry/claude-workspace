#!/bin/bash
# tools/sheet.sh <name> <cols> t1 t2 ...   -> out/<name>.jpg contact sheet (half-res frames)
name=$1; cols=$2; shift 2
args="["; i=0; for t in "$@"; do args="$args{\"name\":\"$(printf %03d $i)\",\"t\":$t},"; i=$((i+1)); done; args="${args%,}]"
rm -f out/_s_*.jpg
node tools/shot.mjs ${HTML:-index.html} out/_s "$args" 0.5 | grep -v "^\[page\] t \|_s_" 
rows=$(( (i + cols - 1) / cols ))
ffmpeg -v error -y -pattern_type glob -i 'out/_s_*.jpg' -vf "scale=640:-1,tile=${cols}x${rows}" -frames:v 1 -q:v 3 out/$name.jpg && echo out/$name.jpg
