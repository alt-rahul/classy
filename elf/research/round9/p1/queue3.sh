#!/bin/bash
# Third queue (after the s0s201 pass): step 0 on six more 60-bit puzzles (the most improved since 27 Nov; scored_0638 is
# where research/round9/rex saw 59-105 failed record schedules per 150 s), the four 50-bit puzzles, then a second 180 s pass.
BIN=$1; OUT=$2; P1=/home/user/classy/elf/research/round9/p1
while pgrep -f "^/bin/bash $P1/arm2.sh" > /dev/null; do sleep 10; done
P60B="scored_0638 scored_0982 scored_0808 scored_0728 scored_0610 scored_0762"; P50="scored_0941 scored_0647 scored_0445 scored_0315"
P60="scored_0002 scored_0020 scored_0031 scored_0051 scored_0058 scored_0060"
$P1/arm2.sh $BIN $OUT s0 600 101 "" $P60B
$P1/arm2.sh $BIN $OUT s0 600 101 "" $P50
$P1/arm2.sh $BIN $OUT s0s202 180 202 "" $P60B $P60
echo done > $OUT/queue3.done
