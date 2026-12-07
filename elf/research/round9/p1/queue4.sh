#!/bin/bash
# Fourth queue: after the step-0 runs on the six most-improved 60-bit puzzles, an A/B of the walk variants (all with
# --heavy 0 --evlog, so only the walk differs) on scored_0638 (105 lost sets per 600 s) and scored_0060 (97% failed checks),
# seeds 101 and 102, 600 CPU-s each; then step 0 on the four 50-bit puzzles (heavy capped at 30% of the run).
BIN=$1; OUT=$2; P1=/home/user/classy/elf/research/round9/p1
while pgrep -f "^/bin/bash $P1/arm2.sh" > /dev/null; do sleep 10; done
X=scored_0060   # register-bound walk in production: 68 of 69 periodic checks failed in s0_scored_0060_0 (no lost sets there)
echo "second A/B puzzle: $X"
for pid in scored_0638 $X; do for sd in 101 102; do
  $P1/arm2.sh $BIN $OUT ab_prod_$sd 600 $sd "--heavy 0 --evlog" $pid
  $P1/arm2.sh $BIN $OUT ab_chk_$sd 600 $sd "--heavy 0 --evlog --chk 1 --chkit 2000 --warm --chkrb" $pid
  $P1/arm2.sh $BIN $OUT ab_live_$sd 600 $sd "--heavy 0 --evlog --live --reff 47" $pid
done; done
$P1/arm2.sh $BIN $OUT s0 600 101 "--hfrac 0.3" scored_0941 scored_0647 scored_0445 scored_0315
echo done > $OUT/queue4.done
