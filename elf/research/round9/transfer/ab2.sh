#!/bin/bash
cd /home/user/classy/elf/research/round9/transfer
for pid in $(cat ab2.ids); do for b in 0 0.7 -0.7; do
nice -n 15 ./tw_beta --beta $b --time 95 --seed 5 --rb 0.85 --deep 0.4 --pu0 0.02 --pu1 0.0005 --verbose < old_$pid.txt > ab2_${pid}_$b.out 2> ab2_${pid}_$b.err
done; done
echo done > ab2.done
