#!/bin/bash
cd /home/user/classy/elf/research/round12/lineage
pid=${1:-scored_0022}; T=${2:-60}
C="--cpu --time $T --seed 1 --rb 0.85 --deep 0.4 --gen --verbose"
run() { k=$1; shift; rm -f pilot/lin${k}_$pid.txt; nice -n 15 ./tw_lin $C "$@" --lin pilot/lin${k}_$pid.txt < in/F_$pid.txt > pilot/out${k}_$pid.txt 2> pilot/log${k}_$pid.txt; }
run E --emit --ph 0.005 --caph 2 --jh 0 --theat 1e9 --jmax 0.75 --jdiv 0.85 --egap 500 --tabu 1
run F --emit --ph 0.005 --caph 2 --jh 0 --theat 1e9 --jmax 0.75 --jdiv 0.85 --egap 500 --tabu 0.5
run G --ph 0.02 --caph 99 --jh 0.45 --theat 20 --pc 0.0003 --tcool 20 --capc 99 --tquench 10 --stall 5000 --jmax 0.75
run H --ph 0.02 --caph 99 --jh 0.45 --theat 20 --pc 0.0003 --tcool 20 --capc 99 --tquench 10 --stall 5000 --jmax 0.75 --tabu 1
echo DONE
