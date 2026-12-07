#!/bin/bash
cd /home/user/classy/elf/research/round12/think/e3
T=${1:-120}; SEED=${2:-1}
for f in in_*_r48.txt; do k=${f%_r48.txt}; k=${k#in_}
  F="--cpu --time $T --seed $SEED --rb 0.85 --deep 0.4 --pu0 0.02 --pu1 0.0005 --verbose"
  nice -n 15 ../e2/tw_chk $F < in_${k}_r48.txt > out_${k}_A_s$SEED.txt 2> log_${k}_A_s$SEED.txt
  nice -n 15 ../e2/tw_chk $F --chk 0 --hv 4 < in_${k}_r48.txt > out_${k}_B_s$SEED.txt 2> log_${k}_B_s$SEED.txt
  nice -n 15 ../e2/tw_chk $F < in_${k}_r64.txt > out_${k}_C_s$SEED.txt 2> log_${k}_C_s$SEED.txt
done
echo done > DONE_s$SEED
