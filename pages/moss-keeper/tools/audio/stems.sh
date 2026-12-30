#!/bin/sh
# Render music / sfx / ambience stems separately and print their loudness-per-second curves (mixing aid).
cd "$(dirname "$0")/../.."
for s in music sfx amb; do
  node tools/audio/render.mjs --solo $s --no-analyze | grep -E "nodes|peak"
  python3 tools/audio/analyze.py out/audio/soundtrack_$s.wav --no-png | grep -A1 -E "RMS per second|^overall"
done
