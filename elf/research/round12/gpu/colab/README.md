# GPU walk - self-contained test for Colab (A100 / L4 / T4) or any Linux box with an NVIDIA GPU

What it is: the triwalk value-set annealer (swap + prune + rebuild incl. the deep step, annealing acceptance,
cost = set size) with one annealing chain per warp, written in plain CUDA (`gw.h`, `gw_kern.cu`) plus a small
host driver (`gw_gpu.cpp`, CUDA driver API loaded with dlopen). Chains report value sets; the host schedules them into
48-register programs with triwalk's scheduler (`triwalk.cpp`, Apache 2.0, goodpjw2008) and every program is checked
with the project's checker (`validate.py` = a copy of src/validate.py). Nothing here is Kaggle-specific.

## Run (one Colab cell, GPU runtime)
Upload this folder as `gpu_colab/` (or clone the repo and `cd research/round12/gpu/colab`), then:

    !cd gpu_colab && python3 run_colab.py                  # ~8-10 min: build, check, benchmark, 300 s control yield
    !cd gpu_colab && python3 run_colab.py --quick          # ~3 min smoke test
    !cd gpu_colab && python3 run_colab.py --yield-secs 900 # longer yield measurement

Needs nvcc and g++ (both preinstalled on Colab). The script detects the GPU (`nvidia-smi`), compiles for its
compute capability and prints one table:
- device invariant check (exhaustive check of 64 chains copied back from the GPU: must say `0 bad`);
- proposals/s of the GPU (all resident warps) and of stock triwalk on one CPU core of the same machine;
- validated yield on the 20 Nov control (12 puzzles, 142 instructions of slack) after `--yield-secs` of GPU time,
  versus stock triwalk's 68.7 instructions per 12 CPU-minutes (60 CPU-s per puzzle; 76 / 70 / 60 over runs), and the
  GPU time needed to reach that yield (-> "x a CPU core");
- per-puzzle gains. Programs are in `work/yield.out` (R blocks: `R id old_len new_len` + `op a b dest` lines).

## Compile flags (also in build_run.sh)
    nvcc -O3 -std=c++14 --use_fast_math -arch=sm_XX -cubin -Xptxas -v -DWPB=4 -DMINB=4 -o gw_sm_XX.cubin gw_kern.cu
    g++ -O2 -std=c++17 -I. -o gw_gpu gw_gpu.cpp -ldl
sm_75 = T4, sm_80 = A100, sm_86 = A10 / RTX 30xx, sm_89 = L4 / RTX 40xx, sm_90 = H100, sm_60 = P100.
`-DHOTGLOBAL -DWPB=8` keeps the per-chain hot arrays in global memory instead of shared memory (fewer bytes of shared
memory per warp, possibly more resident warps). `--chains 0` makes the driver size the chain count from the occupancy
calculator, so the same command fills any GPU.

## Running other inputs
    ./build_run.sh front24a.txt --secs 3600 --runsecs 150 > found.txt 2> log.txt
Input = P blocks (`P id k starts... m targets... limit regs n` + n program lines), made from store/best.json by
research/round12/gpu/mk_inputs.py. `front24a.txt` / `front24b.txt` are 24 frontier "pure" puzzles each (7 Dec store).

## What has been verified where (7 Dec 2026)
- One-lane CPU reference (`gw_cpu`, the same engine with warp width 1): per proposal it matches stock triwalk on the
  20 Nov control (12 puzzles at stock's proposal budget: 63 instructions vs stock 76 / 60 for two seeds; 46 vs 43
  without the deep step), exhaustive invariant checks pass.
- 32-lane SIMT emulation (the CUDA code compiled for the CPU, 32 threads per warp, every collective a barrier, lane
  divergence and non-uniform values detected): found and fixed a lane race (missing __syncwarp before four
  phase-start writes, real on Volta+ GPUs); after the fix all emulated chains pass the invariant checks.
- Host driver and this script: run end-to-end in host emulation (`--emu`), including scheduling and validation.
- NOT verified: compilation by nvcc and any run on a real GPU (the Kaggle GPU slots were busy; no session ran).
  The first real run should be `--quick` and must show `0 bad` in the device check.
