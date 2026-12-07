#!/bin/bash
cd /home/user/classy/elf/research/round12/think/e4
while [ ! -f ../e3/DONE_s1 ]; do sleep 10; done
for f in ../../../round10/learn/in20/in_*.txt; do k=$(basename $f .txt); k=${k#in_}
  nice -n 15 ./tw_tr --cpu --time 50 --seed 1 --rb 0.85 --deep 0.4 --pu0 0.02 --pu1 0.0005 --verbose --dump tr --dgap 200 < $f > out_$k.txt 2> log_$k.txt
done
echo done > DONE
