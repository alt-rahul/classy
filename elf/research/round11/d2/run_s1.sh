#!/bin/bash
# stage 1: one-shot depth-2 scan of every value, one program at a time, nice 15
cd /home/user/classy/elf/research/round11/d2
for set in ${@:-cur nov28 nb11}; do
  for f in s1/$set/in_*.txt; do k=$(basename $f .txt); k=${k#in_}
    nice -n 15 ./tw_d2 --cpu --scan --seed 1 --latapply 40 < $f > s1/$set/out_$k.txt 2> s1/$set/log_$k.txt
  done
done
