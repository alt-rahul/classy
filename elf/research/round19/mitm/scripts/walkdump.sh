#!/bin/bash
# plateau variants of today's records (tw_dump from research/round11/xcone, stock triwalk moves, pu 2e-5, cap 0)
# usage: walkdump.sh OUTDIR TIME DMAX GAP SEED id...
D=$1; T=$2; M=$3; G=$4; S=$5; shift 5
R=$(cd "$(dirname "$0")/.." && pwd)
for pid in "$@"; do
  [ -f $D/b_$pid.txt ] && continue
  python3 $R/scripts/mkin.py $D/in_$pid.txt $pid
  nice -n 10 $R/runs/tw_dump --cpu --time $T --seed $S --rb 0.85 --deep 0.4 --pu0 0.00002 --pu1 0.00002 --cap 0 --dump $D/b_$pid.tmp --dgap $G --dmax $M < $D/in_$pid.txt > $D/out_$pid.txt 2> $D/log_$pid.txt
  mv $D/b_$pid.tmp $D/b_$pid.txt
done
echo WALKDONE
