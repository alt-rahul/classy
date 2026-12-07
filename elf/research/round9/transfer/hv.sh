#!/bin/bash
cd /home/user/classy/elf/research/round9/transfer
while [ ! -f ex.done ]; do sleep 5; done
nice -n 15 ./tw_hs2 --time 240 --seed 11 --rb 0.85 --deep 0.4 --pu0 0.02 --pu1 0.0005 --verbose < ../theory/in_scored_0002.txt > hv_scored_0002.out 2> hv_scored_0002.err
echo done > hv.done
