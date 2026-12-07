#!/bin/bash
# usage: run_ctl.sh OUTDIR SEED TIME INDIR [extra tw_acc flags...]
# One puzzle at a time, nice 15, CPU-time budget per puzzle; stock flags plus the variant's flags.
cd /home/user/classy/elf/research/round12/accept; OUT=$1; SEED=$2; TIME=$3; IN=$4; shift 4; mkdir -p $OUT
echo "$@" > $OUT/flags_s$SEED.txt
for f in $IN/in_*.txt; do k=$(basename $f .txt); k=${k#in_}
  nice -n 15 src/tw_acc --cpu --time $TIME --seed $SEED --rb 0.85 --deep 0.4 --pu0 0.02 --pu1 0.0005 --verbose "$@" < $f > $OUT/out_${k}_s$SEED.txt 2> $OUT/log_${k}_s$SEED.txt
done
echo DONE > $OUT/done_s$SEED
