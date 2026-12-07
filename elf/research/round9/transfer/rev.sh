#!/bin/bash
cd /home/user/classy/elf/research/round9/transfer
while [ ! -f ab.done ]; do sleep 5; done
for pid in scored_0010 scored_0002; do
nice -n 15 ./tw_rev --time 70 --seed 3 --rb 0.85 --deep 0.4 --pu0 0.02 --pu1 0.0005 --verbose < ../theory/in_$pid.txt > rev_$pid.out 2> rev_$pid.err
nice -n 15 ./tw_rev --time 70 --seed 3 --verbose < ../theory/in_$pid.txt > rev0_$pid.out 2> rev0_$pid.err
done
echo done > rev.done
