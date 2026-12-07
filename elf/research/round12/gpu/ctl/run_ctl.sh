#!/bin/bash
# usage: run_ctl.sh BIN OUTDIR SECONDS SEED [extra args...]  -- 20 Nov control, one puzzle at a time, nice 15, CPU seconds
BIN=$1; OUT=$2; T=$3; S=$4; shift 4
mkdir -p $OUT
for f in /home/user/classy/elf/research/round10/learn/in20/in_*.txt; do k=$(basename $f .txt); k=${k#in_}
  nice -n 15 $BIN --cpu --time $T --seed $S --verbose "$@" < $f > $OUT/out_${k}_s$S.txt 2> $OUT/log_${k}_s$S.txt
done
