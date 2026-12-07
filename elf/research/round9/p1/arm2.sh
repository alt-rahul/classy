#!/bin/bash
# One arm with a given run length and seed: BIN with the fleet args plus EXTRA, from the 27 Nov programs, one process at a time.
# usage: arm2.sh BIN OUTDIR TAG SECS SEED "EXTRA ARGS" pid [pid ...]      (files: OUTDIR/TAG_pid_0.err ...)
BIN=$1; OUT=$2; TAG=$3; SECS=$4; SEED=$5; EXTRA=$6; shift 6; P1=/home/user/classy/elf/research/round9/p1
for pid in "$@"; do
  python3 -I $P1/chain.py $BIN $P1/in/in_$pid.txt $OUT ${TAG}_$pid --runs 1 --secs $SECS --seed $SEED -- --rb 0.85 --deep 0.4 --pu0 0.02 --pu1 0.0005 --trace 20 --evdump $OUT/ev_${TAG}_$pid.jsonl $EXTRA
done
