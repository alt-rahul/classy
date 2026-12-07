#!/bin/bash
cd /home/user/classy/elf/research/round12/think/e5
T=${1:-60}
for k in 0167 0612 0729 0258 0771 0690; do
  for arm in "S0 0.02 0.0005" "S1 0.005 0.0001" "S2 0.001 0.00005"; do set -- $arm
    nice -n 15 ../e2/tw_chk --cpu --time $T --seed 1 --rb 0.85 --deep 0.4 --pu0 $2 --pu1 $3 --verbose --trace 12 < ../e3/in_${k}_r48.txt > out_${k}_$1.txt 2> log_${k}_$1.txt
  done
done
echo done > DONE; echo done > ../e3/DONE_s1
