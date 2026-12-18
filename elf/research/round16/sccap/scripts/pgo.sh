#!/bin/bash
# pgo.sh - profile-guided build of the unchanged engine. Training: one 90 s production-style cooling (anneal.cfg, --rb 0.5)
# on a training puzzle (scored_0809 by default, different from the bench puzzles). Usage: pgo.sh [march] [train job]
set -u
HERE=$(cd "$(dirname "$0")" && pwd); R=$(dirname "$HERE"); ROOT=$(cd "$R/../../.." && pwd); SRC=$ROOT/kaggle/engines/slowcool
M=${1:-x86-64-v3}; JOB=${2:-$R/bench/jobs/scored_0809.job}; N=$(echo $M | tr -d '-'); W=$R/bin/pgo_$N; mkdir -p "$W"; cd "$W"
t0=$(date +%s.%N)
g++ -O3 -march=$M -std=c++20 -pthread -fprofile-generate -fprofile-update=atomic -I"$SRC" -o gen "$SRC/gcg.cpp" || exit 1
t1=$(date +%s.%N)
./gen --puzzles "$ROOT/data/puzzles.csv" --best /dev/null --jobs "$JOB" --threads 1 --secs 90 --cyc 90 --rb 0.5 --cfg "$SRC/anneal.cfg" --out train.out --repair 10 | grep CFG | cut -c1-200
t2=$(date +%s.%N)
g++ -O3 -march=$M -std=c++20 -pthread -fprofile-use -fprofile-correction -Wno-missing-profile -I"$SRC" -o "$R/bin/sc_pgo_$N" "$SRC/gcg.cpp" || exit 1
t3=$(date +%s.%N)
echo "pgo $M: instrumented build $(echo "$t1 - $t0" | bc) s, training $(echo "$t2 - $t1" | bc) s, final build $(echo "$t3 - $t2" | bc) s"
