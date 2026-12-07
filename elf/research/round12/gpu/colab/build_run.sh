#!/bin/bash
# build_run.sh - portable build + run of the GPU walk on any Linux machine with an NVIDIA GPU and the CUDA toolkit
# (Kaggle, Colab, a workstation). No Kaggle paths. Needs: nvcc, g++, the files gw.h gw_kern.cu gwhost.h gw_gpu.cpp
# and triwalk.cpp (kaggle/engines/tri/triwalk.cpp) in SRC (default: this script's directory, triwalk from the repo).
#
# usage: build_run.sh INPUT.txt [driver args...]      e.g.  build_run.sh inputs/front24a.txt --secs 3600 --runsecs 150
#   INPUT: P blocks (triwalk format, see mk_inputs.py). Output: R blocks (validated, strictly shorter) on stdout,
#   GPU / STAT / EVENT / FINAL lines on stderr.
# env: ARCH=sm_75|sm_80|sm_86|sm_89|sm_90 (default: detected), WPB (warps per block, default 4), MINB (default 4),
#      DEFS (extra -D flags, e.g. -DHOTGLOBAL), SRC, TRI, BLD (build dir, default ./build)
# Compile flags per GPU (all: -O3 -std=c++14 --use_fast_math -cubin -Xptxas -v -DWPB=4 -DMINB=4):
#   T4 sm_75, P100 sm_60, V100 sm_70, A100 sm_80, A10/RTX30 sm_86, L4/RTX40 sm_89, H100 sm_90.
# The driver loads the cubin whose file name contains the device's sm_XX (else any .ptx, JIT-compiled by the driver).
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
SRC=${SRC:-$HERE}
TRI=${TRI:-$([ -f $HERE/triwalk.cpp ] && echo $HERE || echo $HERE/../../../kaggle/engines/tri)}
BLD=${BLD:-$PWD/build}
WPB=${WPB:-4}; MINB=${MINB:-4}
INPUT=$1; shift
mkdir -p "$BLD"
if [ -z "$ARCH" ]; then
  cc=$(nvidia-smi --query-gpu=compute_cap --format=csv,noheader | head -1 | tr -d ' .')
  ARCH=sm_$cc
fi
MOD=$BLD/gw_${ARCH}_w${WPB}.cubin
if [ ! -f "$MOD" ]; then
  nvcc -O3 -std=c++14 --use_fast_math -arch=$ARCH -cubin -Xptxas -v -DWPB=$WPB -DMINB=$MINB $DEFS \
       -I"$SRC" -o "$MOD" "$SRC/gw_kern.cu" 2>&1 | grep -E "kRun|registers|spill|error" || true
fi
if [ ! -x "$BLD/gw_gpu" ]; then
  g++ -O2 -std=c++17 -w -I"$SRC" -I"$TRI" -o "$BLD/gw_gpu" "$SRC/gw_gpu.cpp" -ldl
fi
exec "$BLD/gw_gpu" --mod "$MOD" --wpb "$WPB" --chains 0 "$@" < "$INPUT"
