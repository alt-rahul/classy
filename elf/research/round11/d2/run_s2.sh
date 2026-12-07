#!/bin/bash
# stage 2: usage run_s2.sh OUTDIR INDIR SECONDS SEED D2MODE [extra tw_d2 flags]  -- one puzzle at a time, nice 15, CPU-time budget per puzzle
# stock search flags as research/round10/learn/run_stock.sh; D2MODE 0 = stock, 1 = d2 counted in the budget, 2 = free oracle (GPU emulation)
cd /home/user/classy/elf/research/round11/d2; mkdir -p $1
out=$1; in=$2; sec=$3; seed=$4; mode=$5; shift 5
for f in $in/in_*.txt; do k=$(basename $f .txt); k=${k#in_}
  nice -n 15 ./tw_d2 --cpu --time $sec --seed $seed --rb 0.85 --deep 0.4 --pu0 0.02 --pu1 0.0005 --verbose --d2 $mode --d2log "$@" < $f > $out/out_${k}_s$seed.txt 2> $out/log_${k}_s$seed.txt
done
