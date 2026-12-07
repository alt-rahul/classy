#!/bin/bash
cd /home/user/classy/elf/research/round12/think/e1
for f in in_*_r64.txt in_*_r48.txt; do k=${f%.txt}; k=${k#in_}
  nice -n 15 ../../../round10/learn/tw_inst --cpu --time 240 --seed 1 --rb 0.85 --deep 0.4 --pu0 0.02 --pu1 0.0005 --verbose < $f > out_$k.txt 2> log_$k.txt
done
echo done > DONE
