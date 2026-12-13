#!/bin/bash
# gpud2_build.sh - build the gpud2 engine (ours). Called by kaggle/runner.py build_engines through the engine's "compile"
# entry:  bash {src}/gpud2_build.sh gpu|cpu {exe} {src}
#   gpu: nvcc (from PATH, else /usr/local/cuda/bin, else /usr/local/cuda-*/bin), fat binary for sm_60 (P100) and sm_75 (T4)
#        plus compute_60 PTX (JIT on any newer GPU) plus the GPU found by nvidia-smi when nvcc knows it; then the binary's
#        --selftest must pass on the GPU. Any failure prints "GPUD2 BUILD FAILED: <reason>" and exits 1, so the runner
#        logs "compile gpud2 failed, engine dropped: ..." and, as gpud2 is the profile's only engine, stops with
#        "no engine could be built". It never falls back to the CPU build.
#   cpu: g++ build with the CPU stand-in for the GPU oracle (-DGPUD2_CPU_ORACLE), for local tests only.
set -u
exec 2>&1   # one stream in time order: the runner logs only the last 1500 characters of stdout + stderr
mode=${1:-}; exe=${2:-}; src=${3:-}
if [ -z "$mode" ] || [ -z "$exe" ] || [ -z "$src" ]; then echo "GPUD2 BUILD FAILED: usage gpud2_build.sh gpu|cpu EXE SRCDIR"; exit 1; fi
fail() { echo "GPUD2 BUILD FAILED: $*"; rm -f "$exe"; exit 1; }

if [ "$mode" = cpu ]; then
    g++ -std=c++17 -O3 -march=native -fopenmp -DGPUD2_CPU_ORACLE -x c++ -I"$src" -o "$exe" "$src/gpud2.cu" || fail "g++ (cpu oracle build)"
    "$exe" --selftest --horner 1 || fail "cpu self-test"
    echo "gpud2 cpu-oracle build ok"; exit 0
fi
[ "$mode" = gpu ] || fail "unknown mode $mode"

NVCC=""
if command -v nvcc >/dev/null 2>&1; then NVCC=$(command -v nvcc)
elif [ -x /usr/local/cuda/bin/nvcc ]; then NVCC=/usr/local/cuda/bin/nvcc
else for c in /usr/local/cuda-*/bin/nvcc; do [ -x "$c" ] && NVCC=$c; done
fi
[ -n "$NVCC" ] || fail "nvcc not found (PATH, /usr/local/cuda/bin, /usr/local/cuda-*/bin)"
echo "nvcc: $NVCC ($("$NVCC" --version | tail -1))"
GPU=$(nvidia-smi --query-gpu=name,compute_cap,memory.total --format=csv,noheader 2>&1 | head -1)
echo "nvidia-smi: $GPU"
GENC="-gencode arch=compute_60,code=sm_60 -gencode arch=compute_75,code=sm_75 -gencode arch=compute_60,code=compute_60"
CC=$(nvidia-smi --query-gpu=compute_cap --format=csv,noheader 2>/dev/null | head -1 | tr -d ' .')
if [[ "$CC" =~ ^[0-9]+$ ]] && [ "$CC" != 60 ] && [ "$CC" != 75 ] && "$NVCC" --list-gpu-code 2>/dev/null | grep -qx "sm_$CC"; then
    GENC="$GENC -gencode arch=compute_$CC,code=sm_$CC"
fi
echo "gencode: $GENC"
# -diag-suppress: three known unused-variable warnings (two upstream, one of ours) that would fill the logged tail
"$NVCC" -O3 -std=c++17 $GENC -Xcompiler -fopenmp -Xcompiler -O3 -diag-suppress 177,550 -I"$src" -o "$exe" "$src/gpud2.cu" -lgomp || fail "nvcc compile"
"$exe" --selftest --horner 1 || fail "GPU self-test (no usable GPU, driver too old for this nvcc, or wrong results)"
echo "gpud2 gpu build ok"
