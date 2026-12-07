#!/bin/bash
# Step-0 measurement: tw_p1 (heavy 8 x 1M) with the fleet args from the 27 Nov programs, 600 CPU-s per puzzle, one at a time.
# 60-bit positive-control puzzles first, then 50-bit independents.  usage: phaseA.sh BIN OUTDIR
BIN=$1; OUT=$2; P1=/home/user/classy/elf/research/round9/p1
for pid in scored_0002 scored_0020 scored_0031 scored_0051 scored_0058 scored_0060 scored_0941 scored_0647 scored_0445 scored_0315; do
  python3 -I $P1/chain.py $BIN $P1/in/in_$pid.txt $OUT s0_$pid --runs 1 --secs 600 --seed 101 -- --rb 0.85 --deep 0.4 --pu0 0.02 --pu1 0.0005 --trace 20 --evdump $OUT/ev_$pid.jsonl
done
echo done > $OUT/phaseA.done
