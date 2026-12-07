#!/bin/bash
# register-relaxation curve: public triwalk on frontier programs with the register count raised
cd /home/user/classy/elf/research/round9/transfer
for pid in scored_0001 scored_0010; do
for R in 48 50 52 56 64; do
  awk -v R=$R 'NR==1{ n=NF; $(n-1)=R } {print}' ../theory/in_$pid.txt > relax_${pid}_$R.in
  nice -n 15 ../../round6/triwalk --time 75 --seed 7 --rb 0.85 --deep 0.4 --pu0 0.02 --pu1 0.0005 --verbose < relax_${pid}_$R.in > relax_${pid}_$R.out 2> relax_${pid}_$R.err
done; done
echo done > relax.done
