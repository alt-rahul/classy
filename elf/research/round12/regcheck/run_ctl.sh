#!/bin/bash
# 20 Nov control (research/round10/learn/in20, 12 pure puzzles): BIN at 60 CPU-s per puzzle, seeds given, 2 workers, nice 15
cd /home/user/classy/elf/research/round12/regcheck
arm=$1; bin=$2; secs=$3; shift 3; mkdir -p ctl/$arm
jobs=(); for s in "$@"; do for f in ../../round10/learn/in20/in_*.txt; do k=$(basename $f .txt); jobs+=("$s ${k#in_}"); done; done
one() { s=$1; k=$2; nice -n 15 ./$bin --cpu --time $secs --seed $s --rb 0.85 --deep 0.4 --pu0 0.02 --pu1 0.0005 --verbose < ../../round10/learn/in20/in_$k.txt > ctl/$arm/out_${k}_s$s.txt 2> ctl/$arm/log_${k}_s$s.txt; }
export -f one; export arm bin secs
printf '%s\n' "${jobs[@]}" | xargs -P 2 -L 1 bash -c 'one $0 $1'
