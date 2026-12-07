#!/bin/bash
cd /home/user/classy/elf/research/round9/transfer
while [ ! -f relax.done ]; do sleep 5; done
for pid in scored_0002; do
for R in 48 64 200; do
  awk -v R=$R 'NR==1{ n=NF; $(n-1)=R } {print}' ../theory/in_$pid.txt > relax_${pid}_$R.in
  nice -n 15 ../../round6/triwalk --time 150 --seed 7 --rb 0.85 --deep 0.4 --pu0 0.02 --pu1 0.0005 --verbose < relax_${pid}_$R.in > relax_${pid}_$R.out 2> relax_${pid}_$R.err
done; done
echo done > relax2.done
