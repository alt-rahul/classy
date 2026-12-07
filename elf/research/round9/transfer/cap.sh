#!/bin/bash
cd /home/user/classy/elf/research/round9/transfer
while [ ! -f hv.done ]; do sleep 5; done
for pid in scored_0002; do
nice -n 15 ./tw_cap --time 150 --seed 11 --rb 0.85 --deep 0.4 --pu0 0.02 --pu1 0.0005 --verbose < ../theory/in_$pid.txt > cap_$pid.out 2> cap_$pid.err
done
echo done > cap.done
