#!/bin/bash
# One A/B arm: BIN with the fleet args plus EXTRA, 600 CPU-s per puzzle from the 27 Nov programs, seed 101, one at a time.
# usage: arm.sh BIN OUTDIR TAG "EXTRA ARGS" pid [pid ...]
BIN=$1; OUT=$2; TAG=$3; EXTRA=$4; shift 4; P1=/home/user/classy/elf/research/round9/p1
for pid in "$@"; do
  python3 -I $P1/chain.py $BIN $P1/in/in_$pid.txt $OUT ${TAG}_$pid --runs 1 --secs 600 --seed 101 -- --rb 0.85 --deep 0.4 --pu0 0.02 --pu1 0.0005 --trace 20 --evdump $OUT/ev_${TAG}_$pid.jsonl $EXTRA
done
echo done > $OUT/$TAG.done
