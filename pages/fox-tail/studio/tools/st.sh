#!/bin/bash
# st.sh out.jpg cols width cut:frames[,frames] ...   stills of several cuts, two at a time, on one page
S=/tmp/claude-0/s/615952825799/scratchpad; cd /home/user/claude-workspace/pages/fox-tail/studio
out=$1; cols=$2; w=$3; shift 3
export NUMBA_NUM_THREADS=2 OMP_NUM_THREADS=2 THREADS=2
printf '%s\n' "$@" | xargs -P 2 -I{} bash -c 'c=${1%%:*}; fr=${1#*:}; ./py film.py still $c ${fr//,/ } > '$S'/log_$c.txt 2>&1 || echo "FAIL $c"' _ {}
L=(); for a in "$@"; do c=${a%%:*}; for f in $(echo ${a#*:} | tr , ' '); do L+=(work/look/${c}_$(printf %04d $f).png); done; done
./py $S/tile.py $out $cols $w "${L[@]}"
for a in "$@"; do c=${a%%:*}; grep -H "Error\|trial\|Traceback" $S/log_$c.txt | sed "s#$S/##" | sort | uniq -c; done
echo done $(date -u +%T)
