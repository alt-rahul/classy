#!/bin/bash
# knock-out of the exact essential removed group (CP-SAT optimal hybrid) vs a random group of the same size, T CPU-s, seeds 1-2
cd /home/user/classy/elf/research/round12/anatomy; T=${T:-8}
for SEED in 1 2; do for i in "$@"; do for a in ess essrand; do
  o=out/gk_${i}_${a}_s$SEED; [ -f $o.log ] && continue; g=$(wc -w < data/gk/g_${i}_$a.txt)
  nice -n 15 bin/tw_gk --cpu --time $T --seed $SEED --rb 0.85 --deep 0.4 --pu0 0.004 --pu1 0.0003 --pkick 0.5 --kcap $((g+5)) --gfile data/gk/g_${i}_$a.txt --verbose < data/gk/in_$i.txt > $o.txt 2> $o.log
done; done; done; echo DONE > out/DONE2
