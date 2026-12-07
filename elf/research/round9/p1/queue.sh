#!/bin/bash
# Full measurement queue, one engine process at a time (nice 15), 600 CPU-s per run, seed 101, from the 27 Nov programs:
#  1. step 0 (tw_p1 defaults: heavy 8 x 1M) on the six 60-bit positive-control puzzles  (tag s0)
#  2. per puzzle: production (--heavy 0 --evlog, = triwalk.cpp plus the event log)       (tag prod)
#                 step 4 quick variant (--chk 1 --chkit 2000 --warm --chkrb, heavy on)   (tag chk)
#                 steps 1-3 live schedule (--live --reff 47, heavy on)                   (tag live)
#  3. step 0 on four 50-bit independents                                                 (tag s0)
# usage: queue.sh BIN OUTDIR
BIN=$1; OUT=$2; P1=/home/user/classy/elf/research/round9/p1
P60="scored_0002 scored_0020 scored_0031 scored_0051 scored_0058 scored_0060"; P50="scored_0941 scored_0647 scored_0445 scored_0315"
$P1/arm.sh $BIN $OUT s0 "" $P60
for pid in $P60; do
  $P1/arm.sh $BIN $OUT prod "--heavy 0 --evlog" $pid
  $P1/arm.sh $BIN $OUT chk "--chk 1 --chkit 2000 --warm --chkrb" $pid
  $P1/arm.sh $BIN $OUT live "--live --reff 47" $pid
done
$P1/arm.sh $BIN $OUT s0 "" $P50
echo done > $OUT/queue.done
