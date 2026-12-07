#!/bin/bash
cd /home/user/classy/elf/research/round9/transfer
for pid in scored_0001 scored_0010 scored_0002; do
  nice -n 15 ./tw_hs --time 110 --seed 11 --rb 0.85 --deep 0.4 --pu0 0.02 --pu1 0.0005 --verbose < ../theory/in_$pid.txt > ex_$pid.out 2> ex_$pid.err
done
echo done > ex.done
