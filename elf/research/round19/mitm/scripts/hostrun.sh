#!/bin/bash
# Walk oracle on a many-core host (TPU VM host or a CPU kernel). One worker per (puzzle, seed), WORKERS at a time.
# A worker = plateau walk (tw_dump: stock triwalk moves, up-move probability 2e-5, cap 0; DMAX at-record variants
# GAP accepted moves apart, at most TIME CPU-s) followed by exact rebuild of every cut of MINCUT+ of every variant
# (variants.py: depth min(|cut| - 1, 5), 2 engine threads). Finds (shorter than the record, 48 registers, referee
# checked) land in ../finds/; the per-variant log is OUTDIR/<pid>_s<seed>/variants.jsonl.
# usage: hostrun.sh OUTDIR WORKERS DMAX GAP TIME MINCUT SEEDS id [id ...]     (SEEDS e.g. "1 2 3")
# Needs: runs/mitm, runs/sched, runs/tw_dump built with g++ -O3 -march=native -std=c++17 -pthread (sources:
# src/mitm.cpp, src/sched.cpp, research/round11/xcone/src/tw_dump.cpp), and the repo's store/best.json,
# data/puzzles.csv, src/common.py, src/validate.py.
OUT=$(mkdir -p "$1" && cd "$1" && pwd); W=$2; DMAX=$3; GAP=$4; TIME=$5; MINCUT=$6; SEEDS=$7; shift 7
HERE=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$OUT"
for pid in "$@"; do for s in $SEEDS; do echo "$pid $s"; done; done | xargs -P "$W" -L 1 bash -c '
  pid=$0; s=$1; d='"$OUT"'/${pid}_s$s; mkdir -p $d
  '"$HERE"'/walkdump.sh $d '"$TIME"' '"$DMAX"' '"$GAP"' $s $pid > $d/walk.out 2>&1
  cd '"$HERE"' && MITM_ERR=$d/engine.log python3 variants.py $d --ids $pid --maxk 5 --mincut '"$MINCUT"' > $d/variants.out 2>&1
  grep -h JACKPOT $d/variants.out
'
echo HOSTRUN DONE
