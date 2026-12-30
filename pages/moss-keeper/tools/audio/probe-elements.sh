#!/bin/sh
# Print the raw (pre-master) level of every sound-design element in its own time window.
cd "$(dirname "$0")/../.."
E='['
add() { w0=$1; w1=$2; shift 2; for k in "$@"; do E="$E{\"name\":\"$k\",\"t0\":$w0,\"t1\":$w1,\"solo\":\"sfx\",\"raw\":true,\"lv\":{\"only\":true,\"$k\":1}},"; done; }
add 0 16 birdsNear birdsFar hero flutter
add 16 31 shimmer tick buzz hum heart eyes servo
add 30 39 rumble rattle hero flutter burstWash cries
add 38 52 rumble groan moan servo soil gravel leaves twang thud
add 52 58 groan servo
add 58 74 turbine whoomp wind roar crackle sub
add 73 82 rustle birdsNear birdsFar
E="$E{\"name\":\"amb\",\"t0\":0,\"t1\":82,\"solo\":\"amb\",\"raw\":true,\"hop\":4},{\"name\":\"music\",\"t0\":16,\"t1\":82,\"solo\":\"music\",\"raw\":true}]"
node tools/audio/probe.mjs "$E"
