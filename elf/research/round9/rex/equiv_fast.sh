#!/bin/bash
# Equivalence check of tw_rex_fast.cpp (the tw_rex design on top of the sped-up triwalk), adapted from equiv.sh.
# Everything runs under the round-8 virtual clock (-DVIRT: every now() call advances 100 us), so builds that make the same
# clock calls do the same work and can be compared byte for byte.
#  1. One replica at a fixed pUp (--reps 1 --pmin p --pmax p --xevery 1e12, built with -DEQUIV for triwalk's rng stream and
#     start of clock) against the current kaggle/engines/tri/triwalk.cpp with --pu0 p --pu1 p (production --rb 0.85 --deep 0.4).
#     Compared: stdout byte for byte; on stderr the initial state (prog .. crit0), every counter (rebuilds .. schedT) and the
#     result (-> id n_old -> n_new). Only the per-second rates differ: tw_rex makes 3-4 extra clock calls per run, so dt does.
#  2. The production multi-replica flags against the old tw_rex.cpp (no -DEQUIV): stdout and the full stderr byte for byte.
# usage: research/round9/rex/equiv_fast.sh OUT_DIR [TIME1] [TIME2]   (binaries go to OUT_DIR, never into the repo)
set -uo pipefail
B=${1:?out dir}; T1=${2:-5}; T2=${3:-20}; R=$(cd "$(dirname "$0")/../../.." && pwd); mkdir -p "$B"; X="$R/research/round9/rex"
VP="$R/research/round8/port/virt_patch.py"
python3 -I "$VP" "$X/tw_rex_fast.cpp" "$B/rexf_v.cpp" && python3 -I "$VP" "$X/tw_rex.cpp" "$B/rex_v.cpp" && python3 -I "$VP" "$R/kaggle/engines/tri/triwalk.cpp" "$B/tw_v.cpp" || exit 1
CC="nice -n 15 g++ -std=c++17 -O3 -march=native -DVIRT"
$CC -DEQUIV -o "$B/rexf_eq" "$B/rexf_v.cpp" && $CC -o "$B/rexf_virt" "$B/rexf_v.cpp" && $CC -o "$B/rex_virt" "$B/rex_v.cpp" && $CC -o "$B/tw_virt" "$B/tw_v.cpp" || exit 1
INS="$X/pilot/in_scored_0026.txt $X/pilot/in_scored_0220.txt $X/pilot/in_scored_0549.txt $X/pilot/in_scored_0638.txt $X/pilot/in_scored_0713.txt $X/pilot/in_scored_0941.txt $R/research/round9/transfer/old_scored_0002.txt"
key() { sed -n 's/^\([^ ]* prog .* crit0 [0-9]*\) | .*\(rebuilds .*schedT [0-9.]*\).*/\1 | \2/p' "$1"; tail -n 1 "$1" | sed -n 's/.*\(-> [^ ]* [0-9]* -> [0-9]*\)$/\1/p'; }
bad=0; n=0
echo "== 1. tw_rex_fast --reps 1 vs triwalk (--time $T1)"
for in in $INS; do f=$(basename "$in" .txt); for s in 1 2 3; do for p in 0.005 0.0005; do
  nice -n 15 "$B/tw_virt" --time "$T1" --seed $s --rb 0.85 --deep 0.4 --pu0 $p --pu1 $p --verbose < "$in" > "$B/eqA.out" 2> "$B/eqA.err"
  nice -n 15 "$B/rexf_eq" --time "$T1" --seed $s --rb 0.85 --deep 0.4 --reps 1 --pmin $p --pmax $p --xevery 1000000000000 --verbose < "$in" > "$B/eqB.out" 2> "$B/eqB.err"
  a=$(key "$B/eqA.err"); b=$(key "$B/eqB.err"); n=$((n + 1))
  if cmp -s "$B/eqA.out" "$B/eqB.out" && [ $(echo "$a" | wc -l) == 2 ] && [ "$a" == "$b" ]; then echo "SAME $f seed $s pUp $p | $(echo "$a" | sed -n 's/.*\(rebuilds [0-9]* sched [0-9]* fail [0-9]*\).*/\1/p') | $(head -c 1 "$B/eqA.out")$(echo "$a" | tail -n 1)"
  else echo "DIFF $f seed $s pUp $p"; bad=$((bad + 1)); fi
done; done; done
PROD="--rb 0.85 --deep 0.4 --reps 6 --pmin 0.0003 --pmax 0.03 --xevery 4000 --chkcold 2 --adapt 1"
echo "== 2. tw_rex_fast vs tw_rex, production flags (--time $T2)"
for in in $INS; do f=$(basename "$in" .txt); for s in 1 2; do
  nice -n 15 "$B/rex_virt" --time "$T2" --seed $s $PROD --verbose < "$in" > "$B/xA.out" 2> "$B/xA.err"
  nice -n 15 "$B/rexf_virt" --time "$T2" --seed $s $PROD --verbose < "$in" > "$B/xB.out" 2> "$B/xB.err"
  n=$((n + 1))
  if cmp -s "$B/xA.out" "$B/xB.out" && cmp -s "$B/xA.err" "$B/xB.err" && [ -s "$B/xA.err" ]; then
    echo "SAME $f seed $s | $(sed -n 's/.*\(rounds [0-9]*\).*\(crossings [0-9]*\).*/\1 \2/p' "$B/xA.err") $(sed -n 's/.*\(rebuilds [0-9]* sched [0-9]* fail [0-9]*\).*/\1/p' "$B/xA.err") | $(head -c 1 "$B/xA.out")$(tail -n 1 "$B/xA.err" | sed -n 's/.*\(-> [^ ]* [0-9]* -> [0-9]*\)$/\1/p')"
  else echo "DIFF $f seed $s"; bad=$((bad + 1)); cp "$B/xA.err" "$B/diff_${f}_s${s}_old.err"; cp "$B/xB.err" "$B/diff_${f}_s${s}_fast.err"; fi
done; done
[ $bad == 0 ] && echo "ALL SAME ($n of $n)" || { echo "DIFFERENCES: $bad of $n"; exit 1; }
