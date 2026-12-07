#!/bin/bash
# usage: run_ctl.sh OUTDIR INDIR SECONDS SEED [extra tw_learn flags]   - one puzzle at a time, nice 15, CPU-time budget per puzzle
cd /home/user/classy/elf/research/round12/learn; O=$1; I=$2; T=$3; S=$4; shift 4; mkdir -p $O
for f in $I/in_*.txt; do k=$(basename $f .txt); k=${k#in_}
  nice -n 15 ./${TW:-tw_learn} --cpu --time $T --seed $S --rb 0.85 --deep 0.4 --pu0 0.02 --pu1 0.0005 --verbose "$@" < $f > $O/out_${k}_s$S.txt 2> $O/log_${k}_s$S.txt
done
