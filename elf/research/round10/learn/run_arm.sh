#!/bin/bash
# usage: run_arm.sh OUTDIR INDIR SECONDS SEED HUB(0|1)   -- one puzzle at a time, nice 15, CPU-time budget per puzzle
cd /home/user/classy/elf/research/round10/learn; mkdir -p $1
for f in $2/in_*.txt; do k=$(basename $f .txt); k=${k#in_}
  nice -n 15 ./tw_hub --cpu --time $3 --seed $4 --rb 0.85 --deep 0.4 --pu0 0.02 --pu1 0.0005 --verbose --hub $5 < $f > $1/out_${k}_s$4.txt 2> $1/log_${k}_s$4.txt
done
