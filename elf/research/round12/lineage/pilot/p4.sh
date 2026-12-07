#!/bin/bash
cd /home/user/classy/elf/research/round12/lineage
T=60
C="--cpu --time $T --seed 1 --rb 0.85 --deep 0.4 --gen --verbose --emit --jmax 0.75 --jdiv 0.85 --egap 500"
run() { k=$1; pid=$2; shift 2; rm -f pilot/lin${k}_$pid.txt; nice -n 15 ./tw_lin2 $C "$@" --lin pilot/lin${k}_$pid.txt < in/F_$pid.txt > pilot/out${k}_$pid.txt 2> pilot/log${k}_$pid.txt; }
for pid in scored_0302 scored_0643 scored_0967; do
  run B $pid --ph 0.005 --caph 2 --jh 0 --theat 1e9
  run P $pid --ph 0.01 --caph 5 --jh 0.6 --theat 5 --pc 0.0005 --tcool 10 --capc 3 --tquench 3 --stall 2000
done
echo DONE
