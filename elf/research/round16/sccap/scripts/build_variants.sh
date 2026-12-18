#!/bin/bash
# build_variants.sh - build the unchanged slowcool engine (kaggle/engines/slowcool/gcg.cpp) with several flag sets
# into research/round16/sccap/bin/. PGO variants are built by pgo.sh (needs a training run).
set -u
HERE=$(cd "$(dirname "$0")" && pwd); R=$(dirname "$HERE"); SRC=$(cd "$R/../../../kaggle/engines/slowcool" && pwd)
mkdir -p "$R/bin"; cd "$R/bin"
b() { name=$1; shift; t0=$(date +%s.%N); "$@" -std=c++20 -pthread -I"$SRC" -o "sc_$name" "$SRC/gcg.cpp" 2> "sc_$name.err"; rc=$?
      printf '%-14s rc %d  %.1f s  %s\n' "$name" $rc "$(echo "$(date +%s.%N) - $t0" | bc)" "$*"; }
b v3        g++ -O3 -march=x86-64-v3
b v4        g++ -O3 -march=x86-64-v4
b bdw       g++ -O3 -march=broadwell
b znver3    g++ -O3 -march=znver3
b native    g++ -O3 -march=native
b v3_O2     g++ -O2 -march=x86-64-v3
b v3_unroll g++ -O3 -march=x86-64-v3 -funroll-loops
b v3_static g++ -O3 -march=x86-64-v3 -static
b v3_clang  clang++ -O3 -march=x86-64-v3
