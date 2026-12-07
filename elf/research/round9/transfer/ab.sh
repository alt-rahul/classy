#!/bin/bash
cd /home/user/classy/elf/research/round9/transfer
while [ ! -f cap.done ]; do sleep 5; done
for pid in scored_0002 scored_0020 scored_0031; do for arm in base chk25; do
nice -n 15 ./tw_$arm --time 100 --seed 5 --rb 0.85 --deep 0.4 --pu0 0.02 --pu1 0.0005 --verbose < old_$pid.txt > ab_${pid}_$arm.out 2> ab_${pid}_$arm.err
done; done
echo done > ab.done
