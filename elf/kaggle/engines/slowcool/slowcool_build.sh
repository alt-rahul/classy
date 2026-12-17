#!/bin/bash
# slowcool_build.sh (ours, not part of the upstream engine) - build fleongg's slow-cooling engine (gcg.cpp, unchanged).
# Called by kaggle/runner.py build_engines through the engine's "compile" entry:
#   bash {src}/slowcool_build.sh {exe} {src} [auto|v3|v4]
# auto (default): -march=x86-64-v4 (AVX-512 path of simd.h) only when /proc/cpuinfo lists all of avx512f, avx512dq,
# avx512bw and avx512vl (the four that simd.h tests), else -march=x86-64-v3 (AVX2 path, avx2.h). Kaggle CPU hosts seen
# by the fleet: Intel Xeon @ 2.20GHz (AVX-512) and AMD EPYC 7B12 / 7B13 (AVX2 only). The upstream notebook picks
# the same way (avx512dq). The runner smoke-tests the binary on a real puzzle and rebuilds with v3 if that fails.
# Flags as in the upstream README: g++ -O3 -march=... -std=c++20 -pthread. If g++ rejects -march=x86-64-v4 (or is
# older than 11 and knows no x86-64-v levels), it falls back to x86-64-v3, then to haswell (the same AVX2 ISA).
set -u
exec 2>&1   # one stream: the runner logs only the tail of stdout + stderr
exe=${1:-}; src=${2:-}; want=${3:-auto}
if [ -z "$exe" ] || [ -z "$src" ]; then echo "SLOWCOOL BUILD FAILED: usage slowcool_build.sh EXE SRCDIR [auto|v3|v4]"; exit 1; fi
fail() { echo "SLOWCOOL BUILD FAILED: $*"; rm -f "$exe"; exit 1; }
march=x86-64-v3
if [ "$want" = v4 ]; then
    march=x86-64-v4
elif [ "$want" = auto ]; then
    flags=" $(grep -m1 '^flags' /proc/cpuinfo 2>/dev/null | cut -d: -f2) "
    ok=1
    for f in avx512f avx512dq avx512bw avx512vl; do
        case "$flags" in *" $f "*) ;; *) ok=0 ;; esac
    done
    [ $ok = 1 ] && march=x86-64-v4
fi
command -v g++ >/dev/null 2>&1 || fail "g++ not found"
echo "slowcool: $(g++ --version | head -1); -march=$march"
build() { g++ -O3 -march=$1 -std=c++20 -pthread -I"$src" -o "$exe" "$src/gcg.cpp"; }
# an older g++ (before 11) does not know x86-64-v3/v4: fall back to the AVX2 path, then to haswell (same ISA as v3)
if ! build $march; then
    ok=0
    if [ $march = x86-64-v4 ]; then echo "slowcool: -march=x86-64-v4 failed, trying x86-64-v3"; march=x86-64-v3; build $march && ok=1; fi
    if [ $ok = 0 ]; then echo "slowcool: -march=$march failed, trying haswell"; march=haswell; build $march && ok=1; fi
    [ $ok = 1 ] || fail "g++ with -march x86-64-v4 / x86-64-v3 / haswell"
fi
echo "slowcool build ok (-march=$march)"
