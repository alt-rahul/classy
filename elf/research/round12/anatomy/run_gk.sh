#!/bin/bash
# group knock-out replay: for each sampled step, arms oracle / blob / cone / random (victim group banned + directed kicks) and stock, T CPU-s each
cd /home/user/classy/elf/research/round12/anatomy; T=${T:-8}; SEED=${SEED:-1}; mkdir -p out
for i in "$@"; do
  [ -f data/gk/g_${i}_oracle.txt ] || continue
  for a in oracle blob cone random stock; do
    o=out/gk_${i}_${a}_s$SEED
    [ -f $o.log ] && continue
    if [ $a = stock ]; then nice -n 15 bin/tw_gk --cpu --time $T --seed $SEED --rb 0.85 --deep 0.4 --pu0 0.004 --pu1 0.0003 --verbose < data/gk/in_$i.txt > $o.txt 2> $o.log
    else g=$(wc -w < data/gk/g_${i}_$a.txt); nice -n 15 bin/tw_gk --cpu --time $T --seed $SEED --rb 0.85 --deep 0.4 --pu0 0.004 --pu1 0.0003 --pkick 0.5 --kcap $((g+5)) --gfile data/gk/g_${i}_$a.txt --verbose < data/gk/in_$i.txt > $o.txt 2> $o.log; fi
  done
done
echo DONE > out/DONE_$1
