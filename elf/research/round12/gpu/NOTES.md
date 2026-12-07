# round12/gpu - GPU annealer (triwalk swap + rebuild, one chain per warp)

Status: in progress (this file is updated as results come in).

## Design (gw.h)
- One chain per warp; the same source compiles as CUDA (warp width 32) and as plain C++ with warp width 1 (the CPU
  reference `gw_cpu`, exactly the GPU algorithm, single chain). All lanes hold the same RNG state, so control flow is
  warp-uniform; inner loops over the value set / triple list / candidate lists are split over lanes with
  ballot + popc compaction.
- State per chain (struct Chain, 35 KB, global memory) plus a hot part in shared memory (bloom bitmap, packed
  degree counters, support partners, flags, scratch: 4 KB per warp). Pair table (value -> number of one-op
  derivations from pairs of V) per chain in global memory: open addressing with atomicCAS insert, counts with an
  "in candidate list" flag bit, a lazily cleaned candidate list (values with count >= 2), rebuilt at 0.6 load.
- Moves (as triwalk): swap = sample w with >= 2 derivations, add, try to remove one removable partner of the supports
  of the values w helps (filtered by "critical" partners), prune cascade, pruneAll every 64 accepted swaps; anneal
  acceptance pUp = pu0 * (pu1/pu0)^f (0.02 -> 0.0005 over a run); rebuild every 16 iterations (phase 1: up to 6
  tentative removals with x free; phase 2 when f >= 2 or (f == 1 and an up-move is allowed, 1 in 4)): g = 1 one new
  value w in S1(K) with x = w op a; g = 2 two new values x = w2 op a, w2 = w1 op b, w1 in S1(K).
  S1(K) membership is counted exactly from the pair table minus the relations through D = V \ K (no S1 build);
  checked against brute force (`dbg_rb.cpp`, 0 mismatches).
- Not ported: the deep step (product near-misses, 3-4 new values) and the rare "two values of S1(K)" rebuild offers.
- The 48-register schedule stays on the host: chains report their best set; the host driver schedules it with
  triwalk's scheduler and checks it with the rules of src/validate.py; the Kaggle script re-validates every program.

## Files
- `gw.h` engine; `gwhost.h` host side (chain setup, scheduling, referee, exhaustive invariant check).
- `gw_cpu.cpp` CPU reference driver (`--propmap` gives each puzzle the same proposal budget as stock).
- `gw_kern.cu` device kernels; `gw_gpu.cpp` host driver (CUDA driver API through dlopen, no toolkit needed on the
  host; `--emu K` runs the chains on the host to test the driver without a GPU).
- `kernel_tmpl.py` Kaggle script template (builds with nvcc, NVRTC fallback; runs a plan; validates; results.json,
  found.json); `mk_kernel.py PLAN OUT` embeds sources + inputs + plan.
- `inputs/`: `ctl20.txt` (20 Nov control, 12 puzzles), `front24a.txt`, `front24b.txt`, `front48c.txt` (frontier pure
  programs from store/best.json, made by `mk_inputs.py`).
- `ctl/`: CPU control runs (stock variants `tw_var*`, results per arm).
- `tools/fake_cuda.h`: lets g++ syntax-check the CUDA path.

## Licences / sources
- triwalk: goodpjw2008, Apache 2.0 (via kaggle/engines/tri/triwalk.cpp, which is embedded in the Kaggle script for
  the host scheduler and the CPU baseline). No downloads were used.

## Portable build (Kaggle, Colab, any Linux + NVIDIA driver + CUDA toolkit)
- `build_run.sh INPUT [driver args]`: nvcc for the detected (or $ARCH) compute capability, g++ host driver, run.
  Flags: `nvcc -O3 -std=c++14 --use_fast_math -arch=sm_XX -cubin -DWPB=4 -DMINB=4 gw_kern.cu` with sm_60 (P100),
  sm_70 (V100), sm_75 (T4), sm_80 (A100), sm_86 (A10), sm_89 (L4), sm_90 (H100); host:
  `g++ -O2 -std=c++17 -I. -I<dir of triwalk.cpp> -o gw_gpu gw_gpu.cpp -ldl`. The host driver uses the CUDA driver
  API through dlopen (libcuda.so.1 only, no toolkit at run time) and loads the cubin named after the device's sm_XX
  (or a .ptx). `--chains 0` sizes the chain count from the occupancy calculator (resident warps), so the same
  command fills a T4, an L4 or an A100. kernel_tmpl.py is only the Kaggle wrapper (paths /kaggle/working).

## Results so far
- 20 Nov control, 60 CPU-s per puzzle, seed 1 (stock = 76 and 70, seed 2 = 60):
  stock without rebuild 18; stock with one-new-value rebuild only 15; stock without the deep step (`--deep 0`) 43.
  So the deep step is worth ~40% of stock's yield here -> ported (deepStep in gw.h).
- CPU reference (gw_cpu, no deep) at stock's proposal budget per puzzle (ctl/propmap60.txt, seed 1), first 6 puzzles:
  0071 4, 0101 1, 0385 4, 0467 6, 0686 3, 0749 2 = 20; stock-without-deep on the same 6: 17; stock: 26 / 23.
  -> the port is faithful per proposal (parity with stock-without-deep). gw_cpu runs 20-55k proposals/s on one core
  (stock 85-90k/s): the warp-oriented layout costs ~2-3x on a CPU, as expected.
- Deep port check: gw_cpu with deep and invariant checks every 400 iterations: no violations; deep hit rate 39-44%
  (stock ~60%: our S1 list is S1(V) instead of S1(K), and the w1 scan is capped); the deep step costs ~27% of the
  CPU reference's time on 0385 (pair-table scan + 11-pass radix sort per call).
- Kaggle GPU: blocked on 7 Dec 16:00-16:25 UTC ("Maximum batch GPU session count of 2 reached": two GPU sessions of
  another project; quota 17.3 h used + 11.9 h reserved of 30 h, refresh 12 Dec).
