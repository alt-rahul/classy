#!/bin/bash
# Pilot A/B (7 Dec 2026): stock triwalk (production args; build with a no-rng exploration probe, same trajectories) vs tw_rex
# (defaults: 6 replicas, adaptive ladder 3e-4..3e-2, plus the same rebuild args), equal CPU time (--cpu), one process at a time
# at nice 10, from the 27 Nov snapshot programs (git show 667991c:elf/store/best.json) of 6 puzzles whose frontier has dropped
# by >= 3 since. usage: run.sh BIN_DIR SECS   (BIN_DIR holds triwalk_probe and tw_rex)
cd "$(dirname "$0")"
B=${1:?bin dir}; T=${2:-150}
IDS="scored_0220 scored_0026 scored_0549 scored_0941 scored_0713 scored_0638"
for s in 1 2; do for id in $IDS; do
  nice -n 10 $B/triwalk_probe --cpu --time $T --seed $s --rb 0.85 --deep 0.4 --pu0 0.02 --pu1 0.0005 --trace 15 --verbose < in_$id.txt > tw_${id}_s$s.out 2> tw_${id}_s$s.err
  nice -n 10 $B/tw_rex --cpu --time $T --seed $s --rb 0.85 --deep 0.4 --trace 15 --verbose < in_$id.txt > rex_${id}_s$s.out 2> rex_${id}_s$s.err
done; done
echo done > DONE
