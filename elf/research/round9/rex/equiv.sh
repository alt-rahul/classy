#!/bin/bash
# Refactor check: tw_rex with one replica at a fixed pUp (one step covering the whole run) must reproduce stock triwalk with
# --pu0 p --pu1 p byte for byte (stdout and every counter of --verbose) under the round-8 virtual clock (-DVIRT: every now()
# call advances 100 us). -DEQUIV only gives replica 0 triwalk's rng stream and starts the budget where run() starts its clock.
# usage: research/round9/rex/equiv.sh OUT_DIR      (binaries go to OUT_DIR, never into the repo)
set -uo pipefail
B=${1:?out dir}; R=$(cd "$(dirname "$0")/../../.." && pwd); mkdir -p "$B"
python3 -I "$R/research/round8/port/virt_patch.py" "$R/research/round9/rex/tw_rex.cpp" "$B/rex_v.cpp" || exit 1
python3 -I "$R/research/round8/port/virt_patch.py" "$R/kaggle/engines/tri/triwalk.cpp" "$B/tw_v.cpp" || exit 1
g++ -std=c++17 -O3 -march=native -DVIRT -DEQUIV -o "$B/rex_eq" "$B/rex_v.cpp" && g++ -std=c++17 -O3 -march=native -DVIRT -o "$B/tw_virt" "$B/tw_v.cpp" || exit 1
bad=0
for f in 0001 0670 0879; do for s in 1 2; do for p in 0.005 0.0005; do
  in="$R/research/round8/in_scored_$f.txt"
  nice -n 10 "$B/tw_virt" --time 3 --seed $s --rb 0.85 --deep 0.4 --pu0 $p --pu1 $p --verbose < "$in" > "$B/eqA.out" 2> "$B/eqA.err"
  nice -n 10 "$B/rex_eq" --time 3 --seed $s --rb 0.85 --deep 0.4 --reps 1 --pmin $p --pmax $p --xevery 1000000000000 --verbose < "$in" > "$B/eqB.out" 2> "$B/eqB.err"
  a=$(sed -n 's/.*\(rebuilds .*schedT [0-9.]*\).*/\1/p' "$B/eqA.err"); b=$(sed -n 's/.*\(rebuilds .*schedT [0-9.]*\).*/\1/p' "$B/eqB.err")
  if cmp -s "$B/eqA.out" "$B/eqB.out" && [ -n "$a" ] && [ "$a" == "$b" ]; then echo "SAME $f seed $s pUp $p | $a"; else echo "DIFF $f seed $s pUp $p"; bad=1; fi
done; done; done
[ $bad == 0 ] && echo "ALL SAME" || { echo "DIFFERENCES"; exit 1; }
