#!/bin/bash
# gpudeep_build.sh - build the gpudeep engine (ours, round 19; copy of gpud2_build.sh with the file names changed and the
# deep oracle in the self-test). Formerly: gpud2_build.sh - build the gpud2 engine (ours). Called by kaggle/runner.py build_engines through the engine's "compile"
# entry:  bash {src}/gpudeep_build.sh gpu|cpu {exe} {src}
#   gpu: nvcc (from PATH, else /usr/local/cuda/bin, else /usr/local/cuda-*/bin), fat binary for sm_60 (P100), sm_75 (T4)
#        and the GPU found by nvidia-smi, each only if this nvcc lists it (CUDA 13 has no sm_60), plus PTX for the
#        lowest of those (JIT on any newer GPU); then the binary's
#        --selftest must pass on the GPU. Any failure prints "GPUDEEP BUILD FAILED: <reason>" and exits 1, so the runner
#        logs "compile gpudeep failed, engine dropped: ..." and, as gpudeep is the profile's only engine, stops with
#        "no engine could be built". It never falls back to the CPU build.
#   cpu: g++ build with the CPU stand-in for the GPU oracle (-DGPUD2_CPU_ORACLE), for local tests only.
set -u
exec 2>&1   # one stream in time order: the runner logs only the last 1500 characters of stdout + stderr
mode=${1:-}; exe=${2:-}; src=${3:-}
if [ -z "$mode" ] || [ -z "$exe" ] || [ -z "$src" ]; then echo "GPUDEEP BUILD FAILED: usage gpudeep_build.sh gpu|cpu EXE SRCDIR"; exit 1; fi
fail() { echo "GPUDEEP BUILD FAILED: $*"; rm -f "$exe"; exit 1; }

if [ "$mode" = cpu ]; then
    g++ -std=c++17 -O3 -march=native -fopenmp -DGPUD2_CPU_ORACLE -x c++ -I"$src" -o "$exe" "$src/gpudeep.cu" || fail "g++ (cpu oracle build)"
    "$exe" --selftest --horner 1 --deep 6 || fail "cpu self-test"
    echo "gpudeep cpu-oracle build ok"; exit 0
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
CC=$(nvidia-smi --query-gpu=compute_cap --format=csv,noheader 2>/dev/null | head -1 | tr -d ' .')
# Targets: P100 (60), T4 (75) and the GPU found, each only if this nvcc supports it (14 Dec fix: CUDA 13.0 on Kaggle
# dropped Pascal, so a fixed compute_60 list was fatal even on a T4). PTX for the lowest supported target, for JIT.
CODES=$("$NVCC" --list-gpu-code 2>/dev/null); ARCHS=$("$NVCC" --list-gpu-arch 2>/dev/null)
if [ -n "$CODES" ] && [ -n "$ARCHS" ]; then
    WANT="60 75"; [[ "$CC" =~ ^[0-9]+$ ]] && WANT="$WANT $CC"
    GENC=""; PTX=""
    for a in $(printf '%s\n' $WANT | sort -un); do
        if echo "$CODES" | grep -qx "sm_$a" && echo "$ARCHS" | grep -qx "compute_$a"; then
            GENC="$GENC -gencode arch=compute_$a,code=sm_$a"; [ -z "$PTX" ] && PTX=$a
        else
            echo "gencode: skipping sm_$a (not supported by this nvcc)"
        fi
    done
    [ -n "$PTX" ] || fail "this nvcc supports none of sm_60, sm_75 or the GPU's sm_$CC"
    GENC="$GENC -gencode arch=compute_$PTX,code=compute_$PTX"
    if [[ "$CC" =~ ^[0-9]+$ ]] && ! echo "$GENC" | grep -q "sm_$CC "; then
        echo "gencode: warning, the GPU's sm_$CC is not in the build; the self-test decides"
    fi
else
    # nvcc too old for --list-gpu-code / --list-gpu-arch: the original fixed list
    GENC="-gencode arch=compute_60,code=sm_60 -gencode arch=compute_75,code=sm_75 -gencode arch=compute_60,code=compute_60"
fi
echo "gencode: $GENC"
# -diag-suppress: three known unused-variable warnings (two upstream, one of ours) that would fill the logged tail
"$NVCC" -O3 -std=c++17 $GENC -Xcompiler -fopenmp -Xcompiler -O3 -diag-suppress 177,550 -I"$src" -o "$exe" "$src/gpudeep.cu" -lgomp || fail "nvcc compile"
"$exe" --selftest --horner 1 --deep 6 || fail "GPU self-test (no usable GPU, driver too old for this nvcc, or wrong results)"
echo "gpudeep gpu build ok"
