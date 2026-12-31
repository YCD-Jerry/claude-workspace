#!/usr/bin/env bash
# encode.sh framesDir out.mp4 [sound.wav] [fps=30] [megabytes=30]     Two-pass H.264 that plays everywhere, at the size asked for.
set -euo pipefail; D=$1; O=$2; S=${3:-}; F=${4:-30}; MB=${5:-30}; N=$(ls "$D" | grep -c '\.jpg$'); T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
KB=$(python3 -c "print(max(400, min(20000, int($MB*8000*.96/($N/$F))-224)))"); V=(-vf scale=out_color_matrix=bt709:in_range=pc:out_range=tv -c:v libx264 -preset slow -b:v "${KB}k" -maxrate "$((KB*5/2))k" -bufsize "$((KB*4))k" -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -passlogfile "$T/p"); I=(-framerate "$F" -i "$D/%05d.jpg")
ffmpeg -v error -y "${I[@]}" "${V[@]}" -pass 1 -an -f null /dev/null
if [ -n "$S" ]; then ffmpeg -v error -y "${I[@]}" -i "$S" "${V[@]}" -pass 2 -c:a aac -b:a 224k -movflags +faststart "$O"; else ffmpeg -v error -y "${I[@]}" "${V[@]}" -pass 2 -an -movflags +faststart "$O"; fi
ls -la "$O"; ffprobe -v error -show_entries stream=codec_name,width,height,nb_frames,duration -of csv=p=0 "$O"; [ -z "$S" ] || ffmpeg -hide_banner -i "$O" -af ebur128=peak=true -f null - 2>&1 | grep -E '^ +(I|Peak):' | tail -2
