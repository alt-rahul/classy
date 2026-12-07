#!/bin/bash
cd /home/user/classy/elf/research/round12/lineage
pid=${1:-scored_0022}; T=${2:-60}; shift 2; KS="${@:-I J K}"
C="--cpu --time $T --seed 1 --rb 0.85 --deep 0.4 --gen --verbose --emit --jmax 0.75 --jdiv 0.85 --egap 500 --tquench 5 --stall 3000"
run() { k=$1; shift; rm -f pilot/lin${k}_$pid.txt; nice -n 15 ./tw_lin2 $C "$@" --lin pilot/lin${k}_$pid.txt < in/F_$pid.txt > pilot/out${k}_$pid.txt 2> pilot/log${k}_$pid.txt; }
for k in $KS; do case $k in
 I) run I --ph 0.02 --caph 99 --jh 0.5 --theat 10 --band 2 --pc 0.005 --tcool 30 ;;
 J) run J --ph 0.02 --caph 99 --jh 0.5 --theat 10 --band 1 --pc 0.005 --tcool 30 ;;
 K) run K --ph 0.01 --caph 6 --jh 0.55 --theat 10 --band 2 --pc 0.005 --tcool 30 ;;
 M) run M --ph 0.02 --caph 99 --jh 0.5 --theat 10 --band 2 --pc 0.002 --tcool 30 ;;
 N) run N --ph 0.02 --caph 99 --jh 0.5 --theat 10 --band 3 --pc 0.005 --tcool 30 ;;
esac; done
echo DONE
