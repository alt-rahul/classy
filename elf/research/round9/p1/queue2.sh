#!/bin/bash
# Second measurement queue (after the 600 s step-0 arm on the six 60-bit puzzles): more step-0 samples.
#  s0s20N: 180 CPU-s runs (the fleet's tw_anneal_s length), seeds 201-203, six 60-bit puzzles
#  s0 (50-bit): 600 CPU-s, seed 101, four 50-bit independents
#  s0b: 600 CPU-s, seed 102, six 60-bit puzzles
BIN=$1; OUT=$2; P1=/home/user/classy/elf/research/round9/p1
P60="scored_0002 scored_0020 scored_0031 scored_0051 scored_0058 scored_0060"; P50="scored_0941 scored_0647 scored_0445 scored_0315"
while [ ! -f $OUT/s0.done ]; do sleep 10; done
for sd in 201 202 203; do $P1/arm2.sh $BIN $OUT s0s$sd 180 $sd "" $P60; done
$P1/arm2.sh $BIN $OUT s0 600 101 "" $P50
$P1/arm2.sh $BIN $OUT s0b 600 102 "" $P60
echo done > $OUT/queue2.done
